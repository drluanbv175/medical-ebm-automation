#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ĐIỀU ĐÃ TRÌNH HỘI ĐỒNG ĐẠO ĐỨC ↔ CÁC CỔNG SAU (30/12/2026).

Mười hai agent thi trên hồ sơ cài lỗi tìm ra các chỗ mà không cổng nào so:
  HD-01  định nghĩa tổn hại ở SAP §15 hẹp hơn mục 1 của kế hoạch an toàn G2;
  HD-02  số phê duyệt đạo đức in ở phiếu đồng ý, đề cương hay SAP khác số ở phụ lục phê duyệt;
  HD-03  thời gian nghiên cứu ở G1 bắt đầu trước ngày phê duyệt;
  HD-04  lịch theo dõi G1 hứa một mốc đo mà bộ biến không có biến nào ở mốc đó.
CHỈ ĐỌC. Máy không chọn bên nào đúng.

NGUYÊN TẮC MỨC (sửa sau hai lượt chấm độc lập cùng ngày). Bốn phép này đọc CÂU CHỮ, và lượt chấm bằng câu mới cho thấy
đọc câu chữ thì vẫn hiểu nhầm. Nên chúng chỉ đặt hai chỗ cạnh nhau cho người xem (CẦN XEM), không giữ hồ sơ; chỗ nào
không đọc được thì nói là chưa so được, không nói là khớp.

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple

import placeholder_contract as PC


def _chu(v: Any) -> str:
    """Chữ thường, bỏ dấu, gộp khoảng trắng — chỉ để so."""
    s = unicodedata.normalize("NFD", str(v or "").replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip().lower()


def _doc(p: Path) -> str:
    try:
        return unicodedata.normalize("NFC", PC.chu_sach(p.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return ""


# ───────────── HD-01 định nghĩa tổn hại ─────────────
_DONG_SAP = re.compile(r"^-\s*\*\*Định nghĩa tổn hại[^*]*\*\*:?\s*(.+)$", re.M)
_BIEN_CO = r"(?:cac |nhung )?(?:bien co|phan ung|su co|ae\b|sae\b)"
#: SAP nói thẳng là chỉ lấy một phần: «chỉ tính biến cố…», «giới hạn ở…»; «không chỉ» và «chỉ số» không phải
_CHI_LAY = re.compile(r"(?<!khong )\b(?:chi (?:tinh|ghi(?: nhan)?|phan tich|xet|dem|lay|gom|bao cao|theo doi) |chi )"
                      + _BIEN_CO + r"|(?<!khong )\bgioi han o " + _BIEN_CO)
#: câu mở đầu bằng một tập con («Biến cố bất lợi độ 3 trở lên…», «SAE trong 30 ngày…») mà không nói «mọi»
_DAU_LA_TAP_CON = re.compile(
    r"^(?:cac |nhung |so (?:nguoi|luot) co )?(?:(?:bien co|phan ung|su co)(?: bat loi| y khoa)*(?: \((?:ae|adr)\))?\s*"
    r"(?:co )?(?:duoc danh gia la )?(?:do thuoc|do can thiep|nghiem trong|nang\b|lien quan|do [2-5]\b|tu do [2-5]\b|"
    r"o muc (?:trung binh|nang)|khien|lam nguoi benh phai|phai nhap vien)|sae\b|adr\b|phan ung co hai cua thuoc)")
_MOI = re.compile(r"\b(?:moi|bat ky|tat ca|bat cu|toan bo)\b")
_TEAE = re.compile(r"\bteae\b|xuat hien trong (?:dieu tri|luc dieu tri)|khoi phat hoac nang len")
_KHOANG = re.compile(r"(\d+)\s*(ngay|tuan|thang|gio)(?: va (\d+) ngay)? sau (?:lieu cuoi|can thiep|khi ngung|khi dung|"
                     r"khi ket thuc|mo|phau thuat|tiem)")
_NGAY = {"gio": 1 / 24, "ngay": 1.0, "tuan": 7.0, "thang": 30.0}


def dinh_nghia_an_toan_g2(out_dir: Path, study: str) -> str:
    return muc_an_toan_g2(out_dir, study, 1)


def muc_an_toan_g2(out_dir: Path, study: str, so: int) -> str:
    """Nội dung mục `so` (1 định nghĩa · 2 mốc và quy trình báo cáo · 5 biểu mẫu…) của `G2_SAFETY_PLAN_<mã>.md` gộp một
    dòng; «» khi chưa có tệp, còn trống, còn ô [CẦN], hoặc mục viết bằng bảng hay chia mục con: gộp một dòng sẽ rơi mất
    phần chính, để người chép."""
    van = _doc(Path(out_dir) / f"G2_SAFETY_PLAN_{study}.md")
    m = re.search(rf"^##\s+{int(so)}\.[^\n]*\n(.*?)(?=^#{{1,2}}\s|\Z)", van, re.M | re.S)
    if not m or PC.co_o_trong(m[1]) or re.search(r"^\s*(?:\||#{3,})", m[1], re.M):
        return ""
    dong = [re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", d.strip()) for d in m[1].splitlines()
            if d.strip() and not d.lstrip().startswith((">", "---"))]
    return re.sub(r"([.:]);", r"\1", "; ".join(d.rstrip(" ;") for d in dong)).strip()


def dinh_nghia_ton_hai_sap(sap_text: str) -> str:
    m = _DONG_SAP.search(sap_text or "")
    v = re.sub(r"\s*\*\([^)]*\)\*\s*$", "", m[1].strip()) if m else ""
    return "" if not v or PC.co_o_trong(v) else v


def _dai_nhat(s: str) -> float:
    return max((int(n) * _NGAY[d] + int(k or 0) for n, d, k in _KHOANG.findall(s)), default=0.0)


def so_dinh_nghia_ton_hai(g2: str, sap: str) -> Tuple[str, str]:
    """(«khop» | «hep» | «khac», lý do). «khop» chỉ khi hai câu là một. «hep» là gợi ý khi SAP nói thẳng: chỉ lấy một
    nhóm, mở đầu bằng một nhóm con, hoặc theo dõi ngắn hơn; người đọc quyết."""
    a, b = _chu(g2).rstrip("."), _chu(sap).rstrip(".")
    if a and a == b:
        return "khop", "SAP mang nguyên định nghĩa của G2"
    hep = []
    if _CHI_LAY.search(b) and not _CHI_LAY.search(a):
        hep.append("chỉ lấy một phần biến cố")
    elif _DAU_LA_TAP_CON.search(b) and not _MOI.search(b) and not _DAU_LA_TAP_CON.search(a):
        hep.append("định nghĩa mở đầu bằng một nhóm con của biến cố")
    ka, kb = _dai_nhat(a), _dai_nhat(b)
    if ka and kb and kb < 0.9 * ka:  # 12 tuần với 3 tháng, 28 ngày với 1 tháng là một
        hep.append(f"theo dõi {kb:g} ngày sau can thiệp thay vì {ka:g} ngày")
    if hep and not _TEAE.search(b):
        return "hep", "SAP có vẻ hẹp hơn: " + ", ".join(hep)
    return "khac", "hai câu khác lời, máy không kết luận được là hẹp hơn hay chỉ viết khác"


# ───────────── HD-02 số phê duyệt ─────────────
#: số có đuôi hay đầu của Hội đồng Đạo đức; số trần, số thông tư, hợp đồng, biên bản không đủ căn cứ để so
_SO_HOI_DONG = re.compile(r"(?<![\w./-])(?=[\w./-]*\d)(?=[\w./-]*(?:HĐĐĐ|HDDD|HĐYĐ|IRB|IEC))[\w./-]+", re.I)
#: số của văn bản khác, đứng trước số ấy trong cùng vế
_SO_KHAC = re.compile(r"sửa đổi|bổ sung|gia hạn|thay (?:cho|thế)|hết hiệu lực|"
                      r"(?:đề tài|nghiên cứu) (?:gốc|mẹ|trước)|Sở Y tế|"
                      r"cấp cơ sở|biên bản|thành lập|mã (?:của )?(?:hội đồng|HĐĐĐ|IRB)|amendment|registr", re.I)
TEP_CO_SO_DUYET = ("G2_A3_ETHICS_PACKAGE_{}.md", "DE_CUONG_NOP_HOI_DONG_{}.md", "G4_A5_SAP_FINAL_{}.md",
                   "G5_A6_DATA_MGMT_{}.md", "G7_A8_MANUSCRIPT_{}.md")


def _bo_so(v: Any) -> Set[int]:
    """Các số của một số phê duyệt, bỏ năm và bỏ mã đơn vị dính chữ («BV175»)."""
    ds = [int(x) for x in re.findall(r"(?<![A-Za-zĐđ\d])\d+", str(v or ""))]
    return {x for x in ds if not 2000 <= x <= 2099}


def so_phe_duyet_in(out_dir: Path, study: str, chung_thuc: Mapping[str, Any], bo_chung_thuc) -> Tuple[int, List[str]]:
    """(số chỗ in đúng, [«tệp dòng N: số in»] của chỗ in số khác `approval_number`). Dòng đã có số đúng thì thôi."""
    dung = _bo_so(chung_thuc.get("approval_number"))
    khop, lech = 0, []  # type: int, List[str]
    for khuon in TEP_CO_SO_DUYET if dung else ():
        ten = khuon.format(study)
        van = _doc(Path(out_dir) / ten)
        for so, dong in enumerate((bo_chung_thuc(van) if van else "").splitlines(), 1):
            thay = []
            for ve in re.split(r"[;]|\.\s", dong):
                for m in _SO_HOI_DONG.finditer(ve):
                    co = _bo_so(m[0])
                    if co and not _SO_KHAC.search(ve[:m.start()]) and not re.search(r"^BB-|/BB-", m[0], re.I):
                        thay.append((m[0].strip("./-"), co <= dung or dung <= co))
            if any(ok for _, ok in thay):
                khop += 1
            else:
                lech += [f"{ten} dòng {so}: {x}" for x, _ in thay]
    return khop, lech


# ───────────── HD-03 ngày bắt đầu ─────────────
_THANG_ANH = {t: i for i, t in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                          "dec"), 1)}
_TA = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_QUY = {"i": 3, "1": 3, "ii": 6, "2": 6, "iii": 9, "3": 9, "iv": 12, "4": 12}
_DEN = r"\s*(?:-|–|—|den(?: het)?|toi|to|through|until)\s*"
#: mẫu ngày trên chữ đã bỏ dấu, viết thường; nhóm n, t, y; `t2` là tháng cuối của khoảng mà vế đầu không ghi năm
_MAU_NGAY = [re.compile(m) for m in (
    r"(?P<y>20\d\d)-(?P<t>\d{1,2})-(?P<n>\d{1,2})",
    r"\b(?P<n>\d{1,2})[/.-](?P<t>\d{1,2})[/.-](?P<y>20\d\d)",
    r"\bngay (?P<n>\d{1,2}) thang (?P<t>\d{1,2}) nam (?P<y>20\d\d)",
    rf"\b(?P<n>\d{{1,2}}) (?P<ta>{_TA}) (?P<y>20\d\d)", rf"\b(?P<ta>{_TA}) (?P<n>\d{{1,2}}),? (?P<y>20\d\d)",
    rf"\b(?P<ta>{_TA})(?: (?P<y>20\d\d)|{_DEN}(?P<ta2>{_TA}) (?P<y2>20\d\d))",
    r"\b(?:quy|q)\s*(?P<q>iv|i{1,3}|[1-4])(?:\s*(?:[/.-]|nam)?\s*(?P<y>20\d\d)|" + _DEN
    + r"(?:(?:quy|q)\s*)?(?P<q2>iv|i{1,3}|[1-4])\s*(?:[/.-]|nam)?\s*(?P<y2>20\d\d))",
    r"(?:\bthang\s*|\bt)?(?<![\d/.-])(?P<t>\d{1,2})(?:\s*(?:[/.-]|nam)\s*(?P<y>20\d\d)|" + _DEN
    + r"(?:thang\s*|t)?(?P<t2>\d{1,2})\s*(?:[/.-]|nam)\s*(?P<y2>20\d\d))",
    r"(?<![\d/.-])(?P<y>20\d\d)(?!\d|[/.-]\d{1,2}\b)")]
_TUYEN = re.compile(r"(?:\btuyen|thu (?:thap|nhan|dung|so lieu|du lieu)|\benrol|\brecruit)"
                    r"(?![^.;,]{0,20}(?:\bdu\b|\bxong\b|hoan))")


def _cuoi_thang(nam: int, thang: int) -> date:
    if not 1 <= thang <= 12:
        raise ValueError(thang)
    return date.fromordinal(date(nam + thang // 12, thang % 12 + 1, 1).toordinal() - 1)


def _ngay_cua(m: "re.Match[str]") -> date:
    g = {k: v for k, v in m.groupdict().items() if v}
    nam = int(g.get("y") or g["y2"])
    if "q" in g:
        thang, cuoi = _QUY[g["q"]], _QUY.get(g.get("q2", ""), 12)
    elif "ta" in g:
        thang, cuoi = _THANG_ANH[g["ta"][:3]], _THANG_ANH.get(g.get("ta2", "")[:3], 12)
    elif "t" in g:
        thang, cuoi = int(g["t"]), int(g.get("t2", 12))
    else:
        return date(nam, 12, 31)
    nam -= "y" not in g and thang > cuoi  # «11 đến 03/2026» bắt đầu từ năm trước
    return date(nam, thang, int(g["n"])) if "n" in g else _cuoi_thang(nam, thang)


def bat_dau_nghien_cuu(study_period: Any) -> Optional[date]:
    """Ngày đầu của khoảng thời gian; có chữ tuyển, thu thập, thu nhận thì lấy ngày đi sau chữ ấy. Chỉ có tháng, quý hay
    năm ⇒ ngày CUỐI của khoảng ấy (chiều không báo oan). Không đọc được ⇒ None."""
    s = _chu(study_period)
    if (m := _TUYEN.search(s)) and re.search(r"20\d\d", s[m.end():]):
        s = s[m.end():]
    ung = [(m.start(), bac, m) for bac, mau in enumerate(_MAU_NGAY) if (m := mau.search(s))]
    try:
        return _ngay_cua(min(ung, key=lambda x: x[:2])[2]) if ung else None
    except ValueError:
        return None


def ngay_iso(v: Any) -> Optional[date]:
    """Ngày của một ô: 2026-05-10 hoặc 10/05/2026."""
    s = str(v or "").strip()
    if m := re.match(r"(\d{1,2})/(\d{1,2})/(20\d\d)", s):
        s = f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def tinh_trang_bat_dau(study_period: Any, phe_duyet: Optional[date], hom_nay: date,
                       tuyen_dau: Optional[date] = None) -> Tuple[str, str]:
    """(«ok» | «truoc_duyet» | «da_qua» | «khong_doc», lời). Đã khai ngày tuyển người đầu tiên thì phép kiểm chứng
    thực của G2 đã so ngày ấy, ở đây không hỏi lại. Đã có ngày phê duyệt thì chỉ so với ngày ấy, nên đề tài đã
    ký không đổi theo thời gian trôi."""
    dau = bat_dau_nghien_cuu(study_period)
    if tuyen_dau:
        return "ok", ""
    if dau is None:
        return "khong_doc", "không đọc được ngày bắt đầu ở study_period; ghi dạng 06/2026–12/2027"
    lam = ("chưa tuyển ai thì sửa thời gian ở G1 cho rõ khoảng chuẩn bị và khoảng tuyển; đã tuyển thật thì dừng "
           "tuyển và báo Hội đồng Đạo đức, không sửa ngày")
    if phe_duyet:
        return ("truoc_duyet", f"thời gian nghiên cứu ở G1 bắt đầu trước ngày phê duyệt {phe_duyet:%d/%m/%Y}: {lam}") \
            if dau < phe_duyet else ("ok", "")
    if dau < hom_nay:
        return "da_qua", f"thời gian nghiên cứu ở G1 đã bắt đầu mà chưa có phê duyệt đạo đức: {lam}"
    return "ok", ""


# ───────────── HD-04 mốc đo ─────────────
_DV = r"(?:ngay|tuan|thang|nam)"
_CHUOI_SO = r"\d{1,3}(?:\s*(?:,|/|-|;|va|, va)\s*(?:thu\s*)?\d{1,3})*"
_KHONG_LA_MOC = re.compile(
    r"\([^)]*(?:±|\+/-|cua so|sai lech|hoac)[^)]*\)|(?:±|\+/-)\s*\d+\s*" + _DV
    + r"|[^.;,]*\b(?:goi dien|nhac (?:hen|tai))[^.;,]*|"
    r"\b(?:cach nhau|truoc hen|truoc|trong|moi|dinh ky|bieu mau|toi thieu|it nhat|duoi|tren|thoi gian theo doi|tuyen|"
    r"ket thuc)\s+(?:la |mau )?" + _CHUOI_SO + r"\s*" + _DV + r"|\d+ " + _DV + r" tuoi|\b" + _DV
    + r"\s*\d{1,2}\s*(?:/|-|nam)\s*20\d{2}|\bngay \d{1,2} (?:hang|moi) thang|"
    r"\btrong ngay \d+|\bnam 20\d{2}|\d{1,2}/20\d{2}")
_ANH = ((r"\bmonths?\b", "thang"), (r"\bweeks?\b", "tuan"), (r"\bdays?\b", "ngay"), (r"\byears?\b", "nam"),
        (r"\band\b|&", "va"))
_KHONG_THEO_DOI = re.compile(r"^\s*(?:khong (?:theo doi|ap dung)|do mot lan|mot lan)")
_MA_MOC = {"ngay": "n|d|ngay", "tuan": "t|w|tuan", "thang": "t|m|thang|th", "nam": "n|y|nam"}
_TUONG_DUONG = ({("tuan", 4), ("thang", 1)}, {("tuan", 12), ("tuan", 13), ("thang", 3)},
                {("tuan", 24), ("tuan", 26), ("thang", 6)}, {("tuan", 48), ("tuan", 52), ("thang", 12), ("nam", 1)},
                {("thang", 24), ("nam", 2)}, {("thang", 36), ("nam", 3)}, {("ngay", 30), ("thang", 1)},
                {("ngay", 90), ("thang", 3)}, {("ngay", 7), ("tuan", 1)}, {("ngay", 14), ("tuan", 2)},
                {("ngay", 28), ("tuan", 4)})


def moc_theo_doi(lich: Any) -> List[Tuple[str, int]]:
    """[(đơn vị, số)] của các mốc nêu tên trong lịch theo dõi («tháng 3 và tháng 6», «sau 3, 6 và 12 tháng», «T0, T3»).
    Mốc 0 bỏ qua vì phép đo lúc vào thường không mang tên mốc; năm, ngày trong tháng và khoảng «trong 6 tháng» không
    phải mốc."""
    s = _chu(lich)
    for anh, viet in _ANH:
        s = re.sub(anh, viet, s)
    s = _KHONG_LA_MOC.sub(" ", s)
    if _KHONG_THEO_DOI.search(s):
        return []
    ra = [(m[1], int(x)) for m in re.finditer(rf"\b({_DV})\s*(?:thu\s*)?({_CHUOI_SO})\b(?!\s*{_DV})", s)
          for x in re.findall(r"\d+", m[2])]
    ra += [(m[2], int(x)) for m in re.finditer(rf"(?<!\w)({_CHUOI_SO})\s*({_DV})\b(?!\s*\d)", s)
           for x in re.findall(r"\d+", m[1])]
    t = [int(x) for x in re.findall(r"\bt(\d{1,2})\b", s)]
    if len(t) >= 2:
        ra += [("thang", x) for x in t]
    return [m for m in dict.fromkeys(ra) if m[1]]


def moc_thieu_bien(lich: Any, bien: Iterable[Tuple[str, str]]) -> List[str]:
    """Mốc của lịch theo dõi mà không biến nào (tên hoặc nhãn) mang, kể cả viết bằng đơn vị khác (tuần 12, tháng 3). Bộ
    biến không ghi mốc ở chỗ nào cả ⇒ [] (đề tài ghi mốc bằng cách khác, máy không biết để mà báo)."""
    moc = moc_theo_doi(lich)
    ds = [(_chu(t), re.sub(rf"\btrong (?:vong )?\d+ {_DV} (?:qua|truoc)", " ", _chu(n))) for t, n in bien]

    def co_dung(dv: str, so: int) -> bool:
        ten = re.compile(rf"(?:^|_)(?:(?:{_MA_MOC[dv]})_?0*{so}|0*{so}_?(?:{_MA_MOC[dv]}))(?:_|$)")
        nhan = re.compile(rf"\b{dv} (?:thu )?0*{so}\b|\b0*{so} {dv}\b|\b[{_MA_MOC[dv][0]}m]0*{so}\b")
        return any(ten.search(t) or nhan.search(n) for t, n in ds)

    def co(dv: str, so: int) -> bool:
        cung: Set[Tuple[str, int]] = {(dv, so)}.union(*(n for n in _TUONG_DUONG if (dv, so) in n))
        return any(co_dung(*m) for m in cung)

    co_san = [m for m in moc if co(*m)]
    ten_dv: Dict[str, str] = {"ngay": "ngày", "tuan": "tuần", "thang": "tháng", "nam": "năm"}
    return [f"{ten_dv[d]} {s}" for d, s in moc if (d, s) not in co_san] if co_san else []
