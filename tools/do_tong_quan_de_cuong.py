"""Đo phần Đặt vấn đề và Tổng quan của bản đề cương nộp Hội đồng đã ĐỦ chưa (K23, 30/12/2026).

Vì sao có: ba bản đề cương dựng thử qua hết các cổng, gói quyết định ghi «24/24 thành phần đủ dữ liệu dự thảo», trong
khi đặt vấn đề ba câu, tổng quan kể một nghiên cứu, bản cắt ngang khai «PubMed không có nghiên cứu trong nước» dù danh
sách tìm được của chính đề tài có bài làm ở Việt Nam. Các phép đo khác chỉ hỏi «có mục này không».

Năm điều được đo, mỗi điều nói rõ THIẾU GÌ và lấy từ đâu:
  TQ-1 độ dài văn xuôi thật (không tính bảng, chú thích, câu tìm kiếm);
  TQ-2 số liệu trong nước, hoặc lời khai không có mà không trái với bài Việt Nam đã nằm trong G0;
  TQ-3 bằng chứng trái chiều hoặc không thấy hiệu quả, khi G0 có;
  TQ-4 mỗi nghiên cứu được dẫn có nêu thiết kế, cỡ mẫu và kết quả;
  TQ-5 hướng dẫn chuyên môn trong nước.

Đọc câu chữ thì chỉ được NHẮC: kết quả là cảnh báo, không giữ cổng nào. Máy không viết hộ văn tổng quan; người soạn là
agent `tong-quan-y-van`, chủ nhiệm duyệt. Ngưỡng độ dài là ngưỡng nhắc của hệ, không phải quy định của hướng dẫn chung.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

MA = "K23"
NGUOI_SOAN = "agent tong-quan-y-van soạn, chủ nhiệm đề tài duyệt"
#: ký tự văn xuôi mỗi trang Word của khuôn đề cương (hiệu chuẩn ở `kiem_de_cuong_nop_hoi_dong`)
KY_TU_MOI_TRANG = 1450
TRANG_DAT_VAN_DE = 0.75
TRANG_TONG_QUAN = 4.0

_VIET_NAM = re.compile(r"việt nam|viet\s?nam|vietnamese|hà nội|hanoi|ha noi|hồ chí minh|ho chi minh|đà nẵng|da nang|"
                       r"cần thơ|can tho|thừa thiên|thua thien", re.I)
_KHAI_KHONG_CO = re.compile(
    r"(?:chưa|không) (?:có|thấy|tìm thấy|tìm được|ghi nhận)[^.;\n]{0,90}?(?:trong nước|(?:ở|tại|của) việt nam)|"
    r"(?:trong nước|việt nam)[^.;\n]{0,60}?(?:chưa|không) (?:có|thấy|tìm thấy|tìm được)[^.;\n]{0,40}?"
    r"(?:nghiên cứu|số liệu|bài|công bố|báo cáo)", re.I)
_TRAI_CHIEU = re.compile(
    r"(?:không|chưa) (?:thấy|có|làm|cho thấy|ghi nhận|tìm thấy)?\s*(?:sự )?(?:khác biệt|cải thiện|liên quan|hiệu quả|"
    r"tăng|giảm|lợi ích|mối liên quan)|trái chiều|không (?:nhất quán|thống nhất|đồng nhất)|mâu thuẫn|"
    r"không có ý nghĩa thống kê|ngược lại|chưa thống nhất", re.I)
_KHONG_HIEU_QUA_EN = re.compile(
    r"\bno (?:significant |clear |meaningful )?(?:effect|difference|improvement|association|benefit|evidence of)|"
    r"\b(?:did|does|do) not (?:improve|reduce|increase|differ|lower|change|result|affect)|\bnot (?:significantly )?"
    r"(?:associated|superior|effective|improve)|\bineffective\b|"
    r"\bfail(?:s|ed)? to\b|\black of (?:effect|benefit)", re.I)
_THIET_KE = re.compile(
    r"cắt ngang|thuần tập|đoàn hệ|bệnh[\s–-]chứng|ngẫu nhiên|thử nghiệm|tổng quan hệ thống|phân tích gộp|quan sát|"
    r"hồi cứu|tiến cứu|theo dõi dọc|định tính|khảo sát|ước tính toàn cầu|can thiệp trước[\s–-]sau", re.I)
_CO_MAU = re.compile(
    r"(?<![\d.,])\d[\d.]*\s*(?:người|bệnh nhân|ca\b|trường hợp|hồ sơ|đối tượng|nghiên cứu|thử nghiệm|triệu|nghìn|"
    r"phụ nữ|nam giới|trẻ|(?:bộ )?công cụ|mô hình|bài\b)|\bn\s*=\s*\d", re.I)  # tổng quan đếm bằng bài, công cụ
_KET_QUA = re.compile(
    r"\d(?:[.,]\d+)?\s*%|\b(?:OR|RR|HR|aOR|aHR|aRR|MD|SMD|PR|IRR|AUC)\b[^.;\n]{0,12}\d|khoảng tin cậy|\bKTC\b|"
    r"\d(?:[.,]\d+)?\s*mm\s?Hg|(?:cao|thấp) hơn[^.;\n]{0,30}\d|\b\d+ trong (?:số )?\d+\b", re.I)
#: câu nêu khái niệm, định nghĩa hay lời hướng dẫn: nguồn đứng ở đó không có cỡ mẫu để nêu
_KHAI_NIEM = re.compile(
    r"hướng dẫn|khuyến cáo|tuyên bố|báo cáo theo|định nghĩa|được hiểu là|"
    r"là (?:thể bệnh|tình trạng|hội chứng|khái niệm)|phân biệt|tiêu chuẩn chẩn đoán|"
    r"phân (?:loại|độ|giai đoạn|tầng)|công thức|phương trình", re.I)
#: câu kể một nghiên cứu cụ thể, dù chưa ghi thiết kế hay cỡ mẫu
_KE_NGHIEN_CUU = re.compile(
    r"nghiên cứu (?:của|tại|ở|trên|này|cho|đo|mô tả)|\bmột nghiên cứu|khảo sát|tác giả|cộng sự|cho thấy|ghi nhận|"
    r"báo cáo rằng", re.I)
_HUONG_DAN_TRONG_NUOC = re.compile(
    r"bộ y tế|quyết định số \d+[^.\n]{0,20}/qđ-byt|\d+/qđ-byt|hội [^.;\n]{2,40}? việt nam|phân hội [^.;\n]{2,40}? "
    r"việt nam", re.I)


def _chuan(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or ""))


def _phan(md: str, mau: str) -> Optional[str]:
    """Thân của đề mục cấp 1 khớp `mau` (tới đề mục cấp 1 kế tiếp); không có ⇒ None."""
    m = re.search(rf"^# +(?:\d+\.\s*|CHƯƠNG \d+\.\s*)?{mau}[^\n]*\n(.*?)(?=^# |\Z)", md, re.M | re.S)
    return m.group(1) if m else None


def _van_xuoi(than: str) -> List[str]:
    """Đoạn văn xuôi: bỏ bảng, đề mục, tên bảng và hình, ghi chú, đường kẻ, khối ảnh."""
    return [d.strip() for d in than.splitlines()
            if d.strip() and not re.match(r"\s*(?:\||#|!\[|-{3,}\s*$|\*\*(?:Bảng|Hình|Biểu đồ|Sơ đồ) |\*Ghi chú)", d)]


def _bo_muc(than: str, mau: str) -> str:
    """Bỏ mục cấp 2 có tên khớp `mau` (chiến lược tìm kiếm là phương pháp, không phải nội dung tổng quan)."""
    return re.sub(rf"^## [^\n]*(?:{mau})[^\n]*\n.*?(?=^## |\Z)", "", than, flags=re.M | re.S | re.I)


def _so_ky_tu(doan: Iterable[str]) -> int:
    return len(re.sub(r"\s+", " ", re.sub(r"[*#]", "", " ".join(doan))).strip())


def bai_g0(out_dir: Path, study: str) -> Dict[str, Dict[str, str]]:
    """{PMID: tên bài, tạp chí, tóm tắt, mức liên quan} của mọi bài G0 đã giữ. Bài đã sàng là «không liên quan» bị bỏ:
    nêu nó ra để đòi viết vào tổng quan là đòi sai."""
    def _doc(ten: str) -> Any:
        try:
            return json.loads((Path(out_dir) / ten).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    ra: Dict[str, Dict[str, str]] = {}
    raw, th = _doc("G0_pubmed_raw.json"), _doc(f"G0_TONG_HOP_BANG_CHUNG_{study}.json")
    for nguon in (raw if isinstance(raw, dict) else {}, th if isinstance(th, dict) else {}):
        for ds in nguon.values():
            for x in ds if isinstance(ds, list) else ():
                if not isinstance(x, Mapping) or not re.fullmatch(r"\d{5,9}", str(x.get("pmid") or "")):
                    continue
                o = ra.setdefault(str(x["pmid"]), {"ten": "", "tap_chi": "", "tom_tat": "", "lien_quan": ""})
                for khoa, cac in (("ten", ("title", "tieu_de")), ("tap_chi", ("journal",)),
                                  ("tom_tat", ("abstract", "tom_tat", "ly_do")), ("lien_quan", ("lien_quan",))):
                    v = next((_chuan(x[c]) for c in cac if x.get(c)), "")
                    if v and len(v) > len(o[khoa]):
                        o[khoa] = v
    for o in ra.values():
        if not o["ten"] and (m := re.search(r"«([^»]+)»", o["tom_tat"])):
            o["ten"] = m.group(1)
    return {p: o for p, o in ra.items() if o["lien_quan"] != "khong"}


def _trich(cac: List[Tuple[str, Dict[str, str]]], toi_da: int = 3) -> str:
    ra = "; ".join(f"PMID {p} ({o['ten'].rstrip('.')[:110]})" for p, o in cac[:toi_da])
    return ra + (f"; và {len(cac) - toi_da} bài khác" if len(cac) > toi_da else "")


def _so_cua_pmid(md: str) -> Dict[str, str]:
    """{số thứ tự trong danh mục tài liệu tham khảo: PMID}."""
    return dict(re.findall(r"^(\d+)\. [^\n]*?PMID:\s*(\d{5,9})", md, re.M))


def _cum_trich(s: str) -> List[str]:
    so: List[str] = []
    for m in re.finditer(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", s):
        for x in re.split(r"\s*,\s*", m.group(1)):
            a, _, b = re.sub(r"\s*[–-]\s*", "-", x).partition("-")
            so += [str(i) for i in range(int(a), int(b) + 1)] if b and int(b) - int(a) < 60 else [a]
    return so


def _tach_cau(doan: str) -> List[str]:
    """Tách câu ở dấu chấm có chữ hoa đứng sau (chữ hoa tiếng Việt như «Đ», «Ở» nằm ngoài khoảng A–Z)."""
    ra, dau = [], 0
    for m in re.finditer(r"[.!?]\s+", doan):
        ke = doan[m.end():m.end() + 1]
        if ke.isupper() or ke in ("*", "«"):
            ra.append(doan[dau:m.start() + 1])
            dau = m.end()
    return ra + [doan[dau:]]


def _nghien_cuu_neu_thieu(tq: str) -> Tuple[int, List[Tuple[str, List[str]]]]:
    """(số nguồn được dẫn trong văn xuôi tổng quan, [(số trích dẫn, điều còn thiếu)]). Đọc cả ĐOẠN chứa trích dẫn: câu
    sau thường nói tiếp kết quả của nghiên cứu ở câu trước. Nguồn chỉ là hướng dẫn thì không đòi cỡ mẫu. 31/12/2026:
    nguồn của câu định nghĩa cũng vậy; đoạn ấy có số liệu của nghiên cứu KHÁC nên lời nhắc từng đổ lên hướng dẫn, vì thế
    xét riêng những CÂU chứa chính trích dẫn đó."""
    o: Dict[str, List[str]] = {}
    cau_rieng: Dict[str, List[str]] = {}
    for doan in _van_xuoi(tq):
        for so in _cum_trich(doan):
            o.setdefault(so, []).append(doan)
        for cau in _tach_cau(doan):
            for so in _cum_trich(cau):
                cau_rieng.setdefault(so, []).append(cau)
    ra = []
    for so, cac in o.items():
        van, rieng = " ".join(cac), " ".join(cau_rieng.get(so) or cac)
        if re.search(r"hướng dẫn|khuyến cáo|tuyên bố|báo cáo theo", van, re.I) and not _KET_QUA.search(van):
            continue
        if _KHAI_NIEM.search(rieng) and not any(
                m.search(rieng) for m in (_KET_QUA, _CO_MAU, _THIET_KE, _KE_NGHIEN_CUU)):
            continue
        thieu = [ten for ten, mau in (("thiết kế", _THIET_KE), ("cỡ mẫu", _CO_MAU), ("kết quả bằng số", _KET_QUA))
                 if not mau.search(van)]
        if thieu:
            ra.append((so, thieu))
    return len(o), ra


def do(md: str, bai: Mapping[str, Mapping[str, str]], *, cach_doc: str = "") -> Dict[str, Any]:
    """Đo trên chữ của bản đề cương nộp. Trả {dat, so_do, thieu: [{ma, thieu}]}."""
    md = _chuan(md)
    dvd, tq = _phan(md, "ĐẶT VẤN ĐỀ"), _phan(md, "TỔNG QUAN")
    if dvd is None or tq is None:
        return {"dat": None, "so_do": {}, "thieu": [], "ly_do": "không tìm thấy phần Đặt vấn đề hoặc Tổng quan"}
    dvd = re.split(r"^## +(?:\d[\d.]*\s*)?MỤC TIÊU", dvd, maxsplit=1, flags=re.M)[0]
    tq = _bo_muc(tq, "chiến lược tìm kiếm|khung lý thuyết")
    van_dvd, van_tq = _van_xuoi(dvd), _van_xuoi(tq)
    ca_hai = "\n".join(van_dvd + van_tq)
    so_dvd, so_tq = _so_ky_tu(van_dvd), _so_ky_tu(van_tq)
    thieu: List[Dict[str, str]] = []

    def _them(ma: str, chu: str) -> None:
        thieu.append({"ma": ma, "thieu": chu})

    ngan = [f"{ten} mới khoảng {so / KY_TU_MOI_TRANG:.1f} trang văn xuôi, dưới mức nhắc "
            f"{nguong:.2g} trang".replace(".", ",") for ten, so, nguong in (
                ("đặt vấn đề", so_dvd, TRANG_DAT_VAN_DE), ("tổng quan", so_tq, TRANG_TONG_QUAN))
            if so < nguong * KY_TU_MOI_TRANG]
    if ngan:
        _them("TQ-1", "; ".join(ngan) + " (không tính bảng, chú thích và chiến lược tìm kiếm)")

    # TQ-2 số liệu trong nước
    so_pmid = _so_cua_pmid(md)
    viet = [(p, dict(o)) for p, o in bai.items() if _VIET_NAM.search(o.get("ten", ""))]
    khai = _KHAI_KHONG_CO.search(ca_hai)
    pmid_viet = {p for p, _o in viet}
    dan_viet = {so for so, p in so_pmid.items() if p in pmid_viet}
    co_so_lieu = any(re.search(r"\d", d) and (dan_viet & set(_cum_trich(d)) or (
        _VIET_NAM.search(d) and _cum_trich(d) and _KET_QUA.search(d))) for d in van_dvd + van_tq)
    if khai and viet and not re.search(r"cập nhật|tại cơ sở|tại đơn vị|cùng (?:quần thể|thiết kế|câu hỏi)",
                                       khai.group(0), re.I):
        _them("TQ-2", f"đề cương ghi «{khai.group(0).strip()[:140]}» nhưng G0 của chính đề tài có bài làm ở Việt Nam: "
                      f"{_trich(viet)}; đọc các bài này rồi viết lại câu đó cho đúng")
    elif not co_so_lieu and viet:
        _them("TQ-2", f"chưa nêu số liệu trong nước; G0 có bài làm ở Việt Nam chưa được dùng: {_trich(viet)}")
    elif not co_so_lieu and not khai:
        _them("TQ-2", "chưa nêu số liệu trong nước, cũng chưa ghi đã tìm ở đâu mà không thấy (PubMed ít đánh chỉ mục "
                      "tạp chí trong nước: tìm thêm trên trang tạp chí, thư viện trường và bệnh viện)")

    # TQ-3 bằng chứng trái chiều
    khong_hq = [(p, dict(o)) for p, o in bai.items()
                if _KHONG_HIEU_QUA_EN.search(o.get("ten", "") + " " + o.get("tom_tat", ""))]
    co_trai = any(_TRAI_CHIEU.search(d) and _cum_trich(d) for d in van_dvd + van_tq)
    if not co_trai:
        if khong_hq:
            _them("TQ-3", f"chưa nêu bằng chứng trái chiều hoặc không thấy hiệu quả; G0 có: {_trich(khong_hq)}")
        elif re.search(r"tiêu đề", cach_doc, re.I) and not re.search(r"tóm tắt|toàn văn", cach_doc, re.I):
            _them("TQ-3", "chưa nêu bằng chứng trái chiều; G0 mới sàng theo tiêu đề nên chưa biết bài nào không thấy "
                          "hiệu quả, cần đọc tóm tắt các bài liên quan trực tiếp")

    # TQ-4 từng nghiên cứu
    so_nc, kem = _nghien_cuu_neu_thieu(tq)
    if so_nc == 0:
        _them("TQ-4", "phần tổng quan chưa dẫn nghiên cứu nào trong lời văn")
    elif kem:
        _them("TQ-4", f"{len(kem)}/{so_nc} nguồn được dẫn chưa nêu đủ: " + "; ".join(
            f"[{so}] thiếu {', '.join(t)}" for so, t in kem[:6]) + ("; …" if len(kem) > 6 else ""))

    # TQ-5 hướng dẫn trong nước (đọc cả bảng: tên hướng dẫn hay nằm ở bảng tài liệu)
    if not _HUONG_DAN_TRONG_NUOC.search(dvd + "\n" + tq):
        _them("TQ-5", "chưa nêu hướng dẫn chuyên môn trong nước (Bộ Y tế hoặc hội chuyên khoa Việt Nam) về vấn đề của "
                      "đề tài, cũng chưa ghi là đã tìm mà không có")
    return {"dat": not thieu, "thieu": thieu, "ly_do": "",
            "so_do": {"ky_tu_dat_van_de": so_dvd, "ky_tu_tong_quan": so_tq, "nguon_dan_trong_tong_quan": so_nc,
                      "nguon_neu_thieu": len(kem), "bai_viet_nam_g0": sorted(pmid_viet)}}


def do_de_tai(out_dir: Path, study: str, md: Optional[str] = None) -> Dict[str, Any]:
    """Đo trên tệp đã ghi (hoặc `md` vừa dựng). Chưa có bản đề cương nộp ⇒ dat=None: chưa đo KHÔNG phải là đạt."""
    out_dir = Path(out_dir)
    if md is None:
        try:
            md = (out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md").read_text(encoding="utf-8")
        except OSError:
            return {"dat": None, "so_do": {}, "thieu": [], "ly_do": "chưa dựng bản đề cương nộp Hội đồng"}
    try:
        th = json.loads((out_dir / f"G0_TONG_HOP_BANG_CHUNG_{study}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        th = {}
    return do(md, bai_g0(out_dir, study), cach_doc=str(th.get("cach_doc") or "") if isinstance(th, dict) else "")


def lech_khai_trong_nuoc(out_dir: Path, study: str, loi_khai: Any) -> str:
    """Hồ sơ khai «không áp dụng tài liệu tiếng Việt vì PubMed không có nghiên cứu trong nước» mà G0 của đề tài giữ
    bài làm ở Việt Nam ⇒ một câu nêu đúng các bài đó; không lệch ⇒ rỗng. Chỉ nhắc: bài có cùng câu hỏi hay không phải do
    người đọc xác nhận."""
    if not isinstance(loi_khai, str) or not _KHAI_KHONG_CO.search(_chuan(loi_khai)):
        return ""
    viet = [(p, dict(o)) for p, o in bai_g0(out_dir, study).items() if _VIET_NAM.search(o.get("ten", ""))]
    if not viet:
        return ""
    return (f"hồ sơ khai không có nghiên cứu trong nước, nhưng danh sách G0 của đề tài có bài làm ở Việt Nam: "
            f"{_trich(viet)}. Đọc các bài này, rồi dẫn vào tổng quan hoặc ghi rõ vì sao không dùng")


def canh_bao(kq: Mapping[str, Any]) -> List[str]:
    """Các câu nhắc K23 (rỗng khi đạt hoặc chưa đo)."""
    return [f"{MA} {x['ma']} Đặt vấn đề và Tổng quan: {x['thieu']}. Cần {NGUOI_SOAN}; máy không viết hộ."
            for x in kq.get("thieu") or []]


def dong_trang_thai(kq: Mapping[str, Any]) -> str:
    """Một câu trạng thái cho gói quyết định và bảng bao phủ."""
    if kq.get("dat") is None:
        return f"CHƯA ĐO ({kq.get('ly_do') or 'chưa có văn bản'}); chưa đo không phải là đủ"
    if kq["dat"]:
        return "đạt mức nhắc của máy; chất lượng lập luận vẫn do người đọc đánh giá"
    return f"CHƯA ĐỦ: còn {len(kq['thieu'])} điểm ({', '.join(x['ma'] for x in kq['thieu'])}); {NGUOI_SOAN}"
