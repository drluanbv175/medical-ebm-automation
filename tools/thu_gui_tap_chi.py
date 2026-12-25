"""Thư gửi tạp chí dựng từ BẢN GỬI ĐI của bài báo (25/12/2026).

Vì sao: đọc thư của 59 đề tài giả lập như một biên tập viên thì thấy câu nửa Anh nửa Việt («We conducted a Thử nghiệm
Ngẫu nhiên Đối chứng…»), báo cáo ca lại ghi «following STROBE», chuẩn áp thêm không nêu, số bảng luôn là 0, lộ tên cổng
(«theo G3», «khoá G5») và cả câu truy vấn PubMed, khai báo AI khác lời khai trong bài, và lời cam đoan «mọi tác giả đã
duyệt» in sẵn dù chưa ai xác nhận.

Nay mỗi câu lấy từ đúng văn bản mà người biên tập sẽ cầm (`ban_nop_g7.ban_sach`), một ngôn ngữ theo tạp chí đích. Tạp
chí tiếng Việt dùng bản thảo tiếng Việt. Tạp chí tiếng Anh dùng bản dịch đã hiệu đính `G7_A8_MANUSCRIPT_EN_<mã>.md`;
chưa có bản đó thì để ô chờ, không chèn câu tiếng Việt. Lời cam đoan chỉ in khi tác giả đã xác nhận ở gate_params.G8.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import ban_nop_g7 as BN
import chuan_trinh_bay as CTB
import md2docx_vn as M2D
import quyet_dinh_da_chot as QD

_CHU_VIET = re.compile(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.IGNORECASE)
_TRICH = re.compile(r"\s*\[\d[\d\s,;–-]*\]")
_THANG_ANH = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December")
#: phần của bài theo ngôn ngữ: (tóm tắt, mở đầu, hết phần thân bài, tài liệu tham khảo)
_PHAN = {"vi": (r"## TÓM TẮT", r"## (?:I|1)\. ", r"## (?:LỜI CẢM ƠN|KHAI BÁO|TÀI LIỆU)", r"## TÀI LIỆU THAM KHẢO"),
         "en": (r"## (?:STRUCTURED )?ABSTRACT", r"## (?:I\. )?INTRODUCTION",
                r"## (?:ACKNOWLEDG|DECLARATION|REFERENCES)", r"## REFERENCES")}
_BO_SUNG = {"vi": r"^## (?:PHƯƠNG PHÁP|KẾT QUẢ) BỔ SUNG", "en": r"^## SUPPLEMENT"}
#: nhãn đoạn của bản thảo: khoá → (tiếng Việt, tiếng Anh)
_NHAN: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "khoang_trong": (("Khoảng trống nghiên cứu",), ("Research gap", "Knowledge gap", "Gap")),
    "muc_tieu": (("Mục tiêu",), ("Objective", "Objectives", "Aim", "Aims")),
    "thiet_ke": (("Thiết kế",), ("Design",)),
    "ket_qua": (("Kết quả",), ("Results",)),
    "ket_luan": (("Kết luận",), ("Conclusion", "Conclusions")),
    "dang_ky": (("Đăng ký",), ("Registration", "Trial registration")),
    "coi": (("Xung đột lợi ích",), ("Conflicts of interest", "Competing interests")),
    "tai_tro": (("Tài trợ",), ("Funding",)),
    "ai": (("Công cụ AI",), ("AI tools", "Use of AI", "Use of AI-assisted technologies")),
    "dao_duc": (("Đạo đức và đăng ký", "Đạo đức"), ("Ethics and registration", "Ethics", "Ethics approval")),
}
_CHU = {
    "vi": {
        "khoang_trong": "khoảng trống mà bài trả lời", "muc_tieu": "mục tiêu của bài", "thiet_ke": "tên thiết kế",
        "ket_qua": "kết quả chính kèm số", "ket_luan": "kết luận chính", "dang_ky": "nơi và số đăng ký nghiên cứu",
        "coi": "khai xung đột lợi ích", "tai_tro": "nguồn tài trợ",
        "ai": "có dùng công cụ trí tuệ nhân tạo không; có thì tên, phiên bản, dùng vào việc gì",
        "dao_duc": "chấp thuận của Hội đồng Đạo đức"},
    "en": {
        "khoang_trong": "tiếng Anh: khoảng trống mà bài trả lời", "muc_tieu": "tiếng Anh: mục tiêu của bài",
        "thiet_ke": "tiếng Anh: tên thiết kế", "ket_qua": "tiếng Anh: kết quả chính kèm số",
        "ket_luan": "tiếng Anh: kết luận chính", "dang_ky": "tiếng Anh: nơi và số đăng ký nghiên cứu",
        "coi": "tiếng Anh: khai xung đột lợi ích", "tai_tro": "tiếng Anh: nguồn tài trợ",
        "ai": "tiếng Anh: khai dùng công cụ trí tuệ nhân tạo",
        "dao_duc": "tiếng Anh: chấp thuận của Hội đồng Đạo đức"},
}


def _cho(viec: str) -> str:
    return f"[CẦN — {viec}]"


def ngon_ngu(tap_chi: str) -> str:
    """"vi" cho tạp chí xuất bản tiếng Việt (tên có dấu tiếng Việt, «tap chi …», hoặc hồ sơ tạp chí Việt Nam đã biết)
    và khi chưa chọn tạp chí; còn lại "en"."""
    ten = str(tap_chi or "").strip()
    ho_so = M2D.resolve_journal_profile(ten) or {}
    viet = not ten or _CHU_VIET.search(ten) or ten.casefold().startswith("tap chi")
    return "vi" if viet or str(ho_so.get("key", "")).startswith("tap_chi_") else "en"


def _phan(van: str, dau: str) -> str:
    """Một phần «## …» của bài, từ dòng đề mục khớp `dau` tới đề mục cùng cấp kế tiếp."""
    m = re.search(rf"^{dau}[^\n]*\n(.*?)(?=^## |\Z)", van, re.M | re.S)
    return m[1] if m else ""


def _doan(van: str, nhan: Tuple[str, ...]) -> str:
    """Chữ của đoạn «**Nhãn:** …»: phần cùng dòng, hoặc các dòng ngay dưới tới nhãn, đề mục, bảng, hình kế tiếp."""
    dong = van.split("\n")
    for i, d in enumerate(dong):
        m = re.match(r"^\*\*([^*]+?):\*\*\s*(.*)$", d)
        if not m or m[1].strip() not in nhan:
            continue
        ra = [m[2]]
        for x in dong[i + 1:]:
            if re.match(r"^(?:\*\*[^*]+:\*\*|#|\||!\[|---|\*Bảng|\*Table)", x) or (not x.strip() and any(ra)):
                break
            ra.append(x)
        return re.sub(r"\s+", " ", _TRICH.sub("", " ".join(ra))).replace("*", "").strip()
    return ""


def _cau(chu: str, so_cau: int = 0) -> str:
    """Đoạn văn khép bằng dấu chấm; `so_cau` > 0 ⇒ chỉ giữ chừng ấy câu đầu."""
    chu = chu.strip()
    if so_cau:
        chu = " ".join(re.split(r"(?<=[.!?])\s+(?=[^\W\d_])", chu)[:so_cau])
    return chu if not chu or chu[-1] in ".!?]" else chu + "."


def dem(van: str, nn: str = "vi") -> Dict[str, int]:
    """Số từ thân bài (không tính tóm tắt, bảng, hình, tài liệu tham khảo), số bảng, hình, tài liệu, và phần bổ sung."""
    _tt, mo_dau, het, tl = _PHAN[nn]
    m = re.search(rf"^{mo_dau}", van, re.M)
    than = van[m.start():] if m else van
    k = re.search(rf"^{het}", than, re.M)
    than = than[:k.start()] if k else than
    chu = [d for d in than.split("\n") if d.strip()
           and not re.match(r"^(?:#|\||!\[|---|\*(?:Bảng|Table|Chữ viết tắt|Số ở mỗi hàng)\b)", d)]
    m = re.search(_BO_SUNG[nn], van, re.M)
    chinh, bo_sung = (van[:m.start()], van[m.start():]) if m else (van, "")
    bo_sung = re.split(r"^## (?:PHỤ LỤC|APPENDIX)", bo_sung, flags=re.M)[0]
    return {"tu": sum(len(re.findall(r"\S*\w\S*", d)) for d in chu),
            "bang": len(re.findall(r"^\*(?:Bảng|Table) \d+\.", chinh, re.M)),
            "hinh": len(re.findall(r"^!\[(?:Hình|Figure) \d+\.", chinh, re.M)),
            "tai_lieu": len(re.findall(r"^\[\d+\] ", _phan(van, tl), re.M)),
            "bang_bo_sung": len(re.findall(r"^\*(?:Bảng|Table) S\d+\.", bo_sung, re.M)),
            "hinh_bo_sung": len(re.findall(r"^!\[(?:Hình|Figure) S?\d+\.", bo_sung, re.M))}


def _ly_do(chu: str) -> str:
    """Khoảng trống mà bài trả lời: một câu; thêm câu hai khi cả hai còn gọn (thư vừa một trang)."""
    hai = _cau(chu, 2)
    return hai if len(hai) <= 260 else _cau(chu, 1)


def _ket_luan_khong_lap(ket_qua: str, ket_luan: str) -> str:
    """Các câu kết luận chưa nói ở kết quả: bỏ câu lặp lại số đã nêu, và câu kết trùng câu cuối của kết quả (bài không
    kém hơn, tương đương). "" khi không còn câu nào mới."""
    if ket_luan.startswith("[CẦN"):
        return f" {ket_luan}"
    if ket_qua.rstrip(". ")[-40:] in ket_luan:
        return ""
    so_co = set(re.findall(r"\d+[.,]\d+", ket_qua))
    ra = [c for c in re.split(r"(?<=[.!?])\s+(?=[^\W\d_])", ket_luan.strip())
          if not (so := set(re.findall(r"\d+[.,]\d+", c))) or not so <= so_co]
    return f" {_cau(' '.join(ra))}" if ra else ""


def _noi_dung(van: str, nn: str) -> Dict[str, str]:
    """Các đoạn của bài dùng trong thư; đoạn không có trong bài ⇒ ô chờ nêu đúng việc phải viết."""
    tom_tat, mo_dau = _phan(van, _PHAN[nn][0]), _phan(van, _PHAN[nn][1])
    i = 0 if nn == "vi" else 1
    khai = _phan(van, r"## KHAI BÁO" if nn == "vi" else r"## DECLARATION")
    noi = {"khoang_trong": mo_dau, "dao_duc": van,
           **{k: tom_tat for k in ("muc_tieu", "thiet_ke", "ket_qua", "ket_luan", "dang_ky")}}
    return {k: _doan(noi.get(k, khai), nhan[i]) or _cho(_CHU[nn][k]) for k, nhan in _NHAN.items()}


def _khai_ai(nd: str, g8: Mapping[str, Any], rs: Mapping[str, Any], nn: str) -> str:
    """Lời khai AI: đúng câu của bài (thư và bài phải nói một điều — ICMJE 1/2026, Mục V); bài chưa có thì theo
    phiếu."""
    if not nd.startswith("[CẦN"):
        return nd
    ai = rs.get("ai_disclosure") if isinstance(rs.get("ai_disclosure"), Mapping) else {}
    cong_cu = "; ".join(ai.get("tools") or []) or str(g8.get("ai_tools") or "")
    viec = "; ".join(ai.get("purposes") or []) or str(g8.get("ai_purpose") or "")
    if g8.get("ai_use_declared") is False or ai.get("ai_used") is False:
        return "Không dùng công cụ trí tuệ nhân tạo khi soạn bài." if nn == "vi" else "No AI tools were used."
    if nn == "vi" and QD.co_noi_dung(cong_cu) and QD.co_noi_dung(viec):
        return f"Có dùng {cong_cu}; việc đã dùng: {viec}."
    return nd


def _ky_ten(van: str, nn: str) -> List[str]:
    """Khối ký: tác giả liên lạc, đơn vị, danh sách tác giả — lấy từ trang tên tác giả của bài."""
    phan = _phan(van, r"## TÁC GIẢ" if nn == "vi" else r"## AUTHORS")
    lien_lac = _doan(phan, ("Tác giả liên lạc",) if nn == "vi" else ("Corresponding author", "Correspondence"))
    dong = [d.strip() for d in phan.split("\n") if d.strip() and not d.startswith(("**", "---"))]
    ten, _gach, lien_he = lien_lac.partition(" — ")
    # khối ký không đánh số đơn vị: chỉ nêu đơn vị của tác giả liên lạc, tên các tác giả không mang số
    mu = f"[{BN.SO_DON_VI}]"
    cua_ten = next((x for x in re.split(r" · |, ", dong[0] if dong else "")
                    if ten and re.search(rf"{re.escape(ten)}(?!(?!{mu})[^\W\d_])", x)), "")
    so = re.findall(mu, cua_ten)
    don_vi = [re.sub(rf"^(?:{mu}|\d)+\s*", "", d) for d in dong[1:] if not so or d[0] in so]
    tac_gia = re.sub(rf"{mu}(?:[,\s]*{mu})*", "", dong[0]) if dong else ""
    ra = [f"{ten or _cho('tên tác giả liên lạc')}  "]
    ra += [f"{CTB.hoa_dau(lien_he) or _cho('điện thoại, thư điện tử, ORCID của tác giả liên lạc')}  "]
    ra += [f"{d}  " for d in don_vi] or [f"{_cho('đơn vị của tác giả liên lạc')}  "]
    thay_mat = "Thay mặt các tác giả" if nn == "vi" else "On behalf of all authors"
    return [*ra, "", f"{thay_mat}: {tac_gia.replace(' · ', ', ') or _cho('tên các tác giả')}"]


def _chuan(thiet_ke: str, nn: str) -> Tuple[str, str]:
    """(tên thiết kế, chuẩn báo cáo) tách từ câu «<thiết kế>. Báo cáo theo chuẩn <chuẩn>.» của tóm tắt."""
    m = re.search(r"\s*(?:Báo cáo theo chuẩn|Reported (?:according to|following)(?: the)?)\s+(.+?)\.?\s*$", thiet_ke)
    ten = (thiet_ke[:m.start()] if m else thiet_ke).strip().rstrip(".")
    return ten, m[1] if m else _cho("chuẩn báo cáo đã dùng" if nn == "vi" else "tiếng Anh: chuẩn báo cáo đã dùng")


def _cong(so: int, ten_vi: str, ten_en: str, nn: str) -> str:
    return f"{so} {ten_vi}" if nn == "vi" else f"{so} {ten_en}{'' if so == 1 else 's'}"


def _noi_va(ds: List[str], nn: str) -> str:
    return ds[0] if len(ds) == 1 else f"{', '.join(ds[:-1])} {'và' if nn == 'vi' else 'and'} {ds[-1]}"


def dung_thu(out_dir: Path, study: str, tap_chi: str = "", ngay: Optional[date] = None) -> str:
    """Thư gửi tạp chí dạng Markdown; phần chưa có dữ kiện là ô «[CẦN — …]» nêu đúng việc phải viết."""
    out_dir = Path(out_dir)
    nn, ngay = ngon_ngu(tap_chi), ngay or date.today()
    meta = QD._json(out_dir / "study_meta.json")
    g7, g8 = QD._gp(meta, "G7"), QD._gp(meta, "G8")
    rs = QD._json(out_dir / "G9_PUBLICATION_READINESS.json")
    goc = QD._doc(out_dir / f"G7_A8_MANUSCRIPT_{study}.md")
    van = gui = goc
    if goc and "[CẦN" not in goc:  # số từ, bảng, hình đếm trên đúng bài sẽ gửi, không trên bản chưa áp thể lệ
        van, gui = (BN.ban_sach(goc, out_dir, study, the_le=x)[0] for x in (False, True))
    if nn == "en":
        van = gui = QD._doc(out_dir / f"G7_A8_MANUSCRIPT_EN_{study}.md")
    nd, so = _noi_dung(van, nn), dem(gui, nn)
    for khoa, tham_so in (("coi", "coi_declared"), ("tai_tro", "funding_declared")):
        if nn == "vi" and nd[khoa].startswith("[CẦN") and QD.co_noi_dung(g7.get(tham_so)):
            nd[khoa] = str(g7[tham_so])
    nd["ai"] = _khai_ai(nd["ai"], g8, rs, nn)
    if nd["dang_ky"].startswith("[CẦN") and QD._gp(meta, "G2").get("registration_required") is False:
        nd["dang_ky"] = ("không bắt buộc với nghiên cứu này" if nn == "vi" else "not required for this study")
    ten = next((d[2:].strip() for d in van.split("\n") if d.startswith("# ")), "")
    if nn == "vi" and (not ten or "[" in ten):
        ten = str(meta.get("title") or "")
    ten = ten if QD.co_noi_dung(ten) else _cho("tên bài" if nn == "vi" else "tiếng Anh: tên bài")
    irb = QD._json(out_dir / "G2_checkpoint.json").get("g2_irb_number")
    if nn == "vi" and nd["dao_duc"].startswith("[CẦN") and QD.co_noi_dung(irb):
        nd["dao_duc"] = f"Nghiên cứu được Hội đồng Đạo đức phê duyệt (số: {irb}{QD.phe_duyet_kem(out_dir)})."
    nd["dao_duc"] = re.sub(r"; (?:ICF|phiếu đồng thuận) phiên bản:? [^)]*", "", _cau(nd["dao_duc"], 1))
    ket_luan = _ket_luan_khong_lap(nd["ket_qua"], nd["ket_luan"])
    thiet_ke, chuan = _chuan(nd["thiet_ke"], nn)
    noi = tap_chi or _cho("tên tạp chí")
    ha = QD.ha_chu_dau

    def xac_nhan(khoa: str, cau: str, viec: str) -> str:
        return cau if g8.get(khoa) is True else _cho(viec)

    truoc = str(g8.get("preprint_statement") or "")
    truoc = truoc if QD.co_noi_dung(truoc) else _cho("bài đã đăng ở kho bản thảo trước công bố (preprint) chưa; có thì "
                                                     "tên kho và DOI")
    dem_chinh = _noi_va([_cong(so["bang"], "bảng", "table", nn), _cong(so["hinh"], "hình", "figure", nn),
                         _cong(so["tai_lieu"], "tài liệu tham khảo", "reference", nn)], nn)
    phu = [_cong(so[k], a, b, nn) for k, a, b in (("bang_bo_sung", "bảng", "table"),
                                                  ("hinh_bo_sung", "hình", "figure")) if so[k]]
    dem_phu = _noi_va(phu, nn) if phu else ""
    if nn == "vi":
        so_tu = f"{so['tu']:,}".replace(",", ".") if so["tu"] >= 10000 else str(so["tu"])  # K11: từ 5 chữ số
        ra = [f"Ngày {ngay.day} tháng {ngay.month} năm {ngay.year}", "", f"Kính gửi Ban Biên tập {noi},", "",
              f"Chúng tôi xin gửi bản thảo «{ten}» để quý Tạp chí xem xét đăng.", "",
              f"**Lý do thực hiện.** {_ly_do(nd['khoang_trong'])} Mục tiêu của bài là "
              f"{ha(_cau(nd['muc_tieu'], 1))}", "",
              f"**Thiết kế và kết quả chính.** Đây là {ha(thiet_ke)}. {_cau(nd['ket_qua'])}{ket_luan}", "",
              f"**Chuẩn báo cáo và đạo đức.** Bài được báo cáo theo chuẩn {chuan}; bảng kiểm từng mục gửi kèm. "
              f"{nd['dao_duc']} Đăng ký nghiên cứu: {ha(_cau(nd['dang_ky']))}", "",
              "**Cam đoan của các tác giả**", "",
              "- " + xac_nhan("cover_letter_no_duplicate_submission",
                              "Bài chưa đăng ở nơi khác và không gửi đồng thời cho tạp chí khác.",
                              "tác giả xác nhận bài chưa đăng và không gửi đồng thời cho tạp chí khác"),
              "- " + xac_nhan("cover_letter_all_authors_approved", "Mọi tác giả đã đọc và đồng ý bản gửi đi.",
                              "từng tác giả xác nhận đã đọc và đồng ý bản gửi đi"),
              f"- Bản thảo trước công bố: {ha(_cau(truoc))}",
              f"- Xung đột lợi ích: {ha(_cau(nd['coi']))} Tài trợ: {ha(_cau(nd['tai_tro']))}",
              f"- Công cụ trí tuệ nhân tạo: {ha(_cau(nd['ai']))}", "",
              (f"Thân bài khoảng {so_tu} từ; bài có {dem_chinh}" + (f"; phần bổ sung có {dem_phu}" if dem_phu else "")
               + ".") if so["tu"] else _cho("số từ, số bảng, hình và tài liệu tham khảo khi bài đã viết xong"),
              "", "Trân trọng,", ""]
    else:
        ra = [f"{ngay.day} {_THANG_ANH[ngay.month - 1]} {ngay.year}", "", f"Dear Editors of {noi},", "",
              f"Please consider our manuscript, “{ten}”, for publication in {noi}.", "",
              f"**Why we did this study.** {_ly_do(nd['khoang_trong'])} Objective: {_cau(nd['muc_tieu'], 1)}", "",
              f"**Design and main findings.** Design: {thiet_ke}. {_cau(nd['ket_qua'])}{ket_luan}", "",
              f"**Reporting and ethics.** We followed {chuan}; the completed checklist is attached. {nd['dao_duc']} "
              f"Registration: {_cau(nd['dang_ky'])}", "",
              "**Statements by the authors**", "",
              "- " + xac_nhan("cover_letter_no_duplicate_submission",
                              "The manuscript has not been published and is not under consideration elsewhere.",
                              "tác giả xác nhận bài chưa đăng và không gửi đồng thời cho tạp chí khác"),
              "- " + xac_nhan("cover_letter_all_authors_approved",
                              "All authors have read and approved the submitted version.",
                              "từng tác giả xác nhận đã đọc và đồng ý bản gửi đi"),
              f"- Preprint: {_cau(truoc) if not _CHU_VIET.search(truoc) else _cho('tiếng Anh: tình trạng preprint')}",
              f"- Conflicts of interest: {_cau(nd['coi'])} Funding: {_cau(nd['tai_tro'])}",
              f"- Use of AI tools: {_cau(nd['ai'])}", "",
              (f"The main text has about {so['tu']:,} words; the paper has {dem_chinh}"
               + (f"; the supplement has {dem_phu}" if dem_phu else "") + ".") if so["tu"]
              else _cho("tiếng Anh: số từ, số bảng, hình và tài liệu tham khảo khi bản tiếng Anh đã xong"),
              "", "Yours sincerely,", ""]
    return "\n".join([*ra, *_ky_ten(van, nn)]) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    import argparse  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="In thư gửi tạp chí dựng từ bản gửi đi (chỉ đọc; run_g9_auto.py mới ghi)")
    ap.add_argument("--study", required=True)
    ap.add_argument("--target-journal", default="")
    a = ap.parse_args(argv)
    out = Path(__file__).resolve().parent.parent / "exports" / re.sub(r"[^\w\-]", "_", a.study.strip())
    if not out.is_dir():
        print(json.dumps({"loi": f"không có {out.name}"}, ensure_ascii=False))
        return 2
    print(dung_thu(out, out.name, a.target_journal))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
