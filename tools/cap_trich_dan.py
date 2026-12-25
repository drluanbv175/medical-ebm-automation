#!/usr/bin/env python3
"""Cặp câu khẳng định–trích dẫn và sổ kiểm nội dung trích dẫn — phần THUẦN, không gọi API, không mạng.

VÌ SAO TÁCH (01/12/2026): ma trận 8 nguyên tắc (`tam_nguyen_tac_de_cuong.py`, phép đo TN-KQ-10) đọc sổ
`SO_KIEM_NOI_DUNG_TRICH_DAN_<mã>.json` trên đúng bản đề cương hiện hành. Ma trận nằm trong CHUỖI CỔNG (K20). Nạp cả
`kiem_noi_dung_trich_dan` thì cây import của chuỗi cổng kéo theo `api_claude_nc` ⇒ thư viện `anthropic` — thư viện
không có trong requirements, mà `moi_truong_venv.dam_bao_moi_truong` CHẶN cổng khi script cần thư viện thiếu. Đo được
bằng `tests/test_moi_truong_venv_20261118.py` (đỏ «['anthropic']»). Cổng không được phụ thuộc thư viện API.

Cách tách: CHUYỂN NGUYÊN VĂN (không sửa một ký tự mã) các hằng, lớp dữ liệu và hàm tách cặp/đọc sổ từ
`kiem_noi_dung_trich_dan.py` sang đây; tệp đó nhập lại đúng các tên cũ ⇒ mọi nơi gọi `KND.<tên>` giữ nguyên, một nguồn
sự thật. Lời giải thích lịch sử của từng luật đi cùng mã. Ranh giới như cũ: TƯ VẤN — không ghi A12 receipt, không
mở/chặn cổng, không sửa đề cương. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

_TOOLS = Path(__file__).resolve().parent
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

_DAU = re.compile(r"\[(\d+(?:\s*[-–]\s*\d+)?(?:\s*[,;]\s*\d+(?:\s*[-–]\s*\d+)?)*)\]")
# 24/12/2026 (đọc bài bệnh–chứng như phản biện): «6,90 [6,50–7,10]» là trung vị kèm khoảng tứ phân vị, khớp luôn mẫu số
# trích dẫn. Bản sạch của G7 đã đổi ô đó thành «6,90 [3, 4]» — số liệu biến thành trích dẫn mà không báo.
_SO_THUC = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
_KHOANG_SO = re.compile(rf"\s*({_SO_THUC})\s*[–-]\s*({_SO_THUC})\s*")
_SO_DUNG_TRUOC = re.compile(rf"(?<![\w.,])({_SO_THUC})\s*%?\s*$")
_LE_HAI_CHU_SO = re.compile(r"\s*\d+[.,]\d{2,}\s*[–-]\s*\d+[.,]\d{2,}\s*")
_HAI_DAU_LE = re.compile(r"\s*\d+,\d+\s*[–-]\s*\d+,\d+\s*")
#: chỗ một số nguyên đứng trước «[a–b]» là trung vị: đầu ô bảng, hoặc ngay sau chữ «trung vị»
_CHO_TRUNG_VI = re.compile(r"(?:\|[\s*]*|(?:trung vị|tứ phân vị|median|IQR)[^.;|\[\]]{0,60})$", re.I)


def _ra_so(x: str) -> float:
    return float(x.replace(".", "").replace(",", ".") if "," in x or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else x)


def la_khoang_so(truoc: str, trong: str) -> bool:
    """«[a–b]» là khoảng giá trị (tứ phân vị, khoảng tin cậy), không phải trích dẫn. Hai đầu từ hai chữ số lẻ ⇒ khoảng.
    Còn lại phải đứng ngay sau một số nằm trong khoảng, và hai đầu có phần lẻ hoặc số đó ở đầu ô bảng hay sau chữ «trung
    vị» — «bệnh thận giai đoạn 3 [1–5]» là trích dẫn. `truoc` là chữ trước ngoặc, `trong` là chữ trong ngoặc."""
    if _LE_HAI_CHU_SO.fullmatch(trong):
        return True
    truoc = truoc[-120:]
    m, t = _KHOANG_SO.fullmatch(trong), _SO_DUNG_TRUOC.search(truoc)
    if not (m and t and _ra_so(m[1]) <= _ra_so(t[1]) <= _ra_so(m[2])):
        return False
    return bool(_HAI_DAU_LE.fullmatch(trong) or _CHO_TRUNG_VI.search(truoc[:t.start()]))


def tim_dau_trich(mau: "re.Pattern[str]", van: str) -> List["re.Match[str]"]:
    """Các chỗ khớp mẫu «[n]» mà thật sự là số trích dẫn (bỏ khoảng giá trị)."""
    return [m for m in mau.finditer(van) if not la_khoang_so(van[:m.start()], m[0].strip("[]"))]


# ─── tên tác giả và năm nêu trong câu ⇒ dòng tài liệu tham khảo ───
# 26/12/2026 (đọc bài ngẫu nhiên Mendel): «(Pierce & Burgess 2013)» đứng trong bài không kèm số dù nguồn có trong danh
# mục; 8/41 bản gửi đi như vậy, 4 bài khác nêu nguồn không có trong danh mục.
_NAM = r"(?:19|20)\d\d"
#: chữ hoa Latin kể cả có dấu; khoảng «À-Ỹ» của biểu thức chính quy gồm cả chữ thường nên không dùng được
_HOA = "".join(c for c in map(chr, [*range(0x41, 0x5B), *range(0xC0, 0x250), *range(0x1E00, 0x1F00)]) if c.isupper())
_TEN = rf"[{_HOA}][\w'’]+(?:[ -][{_HOA}][\w'’]+)*"
_NOI_TEN = r"(?:, | & | và | and |[–-])"
_VA_CS = r"(?: và (?:cộng sự|cs)\b\.?|,? et al\b\.?)?"
_HO_VA_CHU_TAT = re.compile(rf"(\S.*?) (?:[{_HOA}][-–]?){{1,4}}(?: (?:Jr|Sr|2nd|3rd|II|III))?")
_HET_TAC_GIA = re.compile(rf"\. |; |,? et al\b|,? và cs\b| \({_NAM}\)")
#: {tên: dòng tài liệu} của chuẩn báo cáo và công cụ đánh giá mà bài nêu tên (26/12/2026: 50/50 bài ghi «theo chuẩn
#: STROBE 2007» không kèm số tham khảo)
_SO_CHUAN = json.loads((_TOOLS.parent / "config" / "trich_dan_chuan.json").read_text(encoding="utf-8"))
CHUAN_BAO_CAO: Dict[str, str] = _SO_CHUAN["chuan"]
CONG_CU_DANH_GIA: Dict[str, str] = _SO_CHUAN["cong_cu"]
#: tên chuẩn viết trong câu, kể cả tên tiếng Việt («CONSORT giai thừa 2023»), → dòng tài liệu
NGUON_THEO_TEN: Dict[str, str] = {**CHUAN_BAO_CAO, **{v: CHUAN_BAO_CAO[c] for v, c in _SO_CHUAN["ten_viet"].items()}}
_NAM_XUAT_BAN = (re.compile(rf"^[^()]{{3,400}}? \(({_NAM})\)\. "),
                 re.compile(rf"\b({_NAM})(?: [A-Z][a-z]{{2}}[^;.]{{0,8}})?;|; ({_NAM})\b"),
                 re.compile(rf"\b({_NAM})(?=[^\d]*$)"))
_DANG_KE_TEN = re.compile(rf"(?<!\w)[{_HOA}][\w'’-]*(?:,| &| và| and)$")


def ho_va_nam(dong: str) -> Tuple[Tuple[str, ...], str]:
    """«Bland JM, Altman DG. Measuring agreement … 1999;8(2):135-60.» ⇒ (("Bland", "Altman"), "1999"). Tác giả đầu là tổ
    chức hoặc không đọc được năm ⇒ ((), "")."""
    ten = [_HO_VA_CHU_TAT.fullmatch(x.strip()) for x in _HET_TAC_GIA.split(dong, maxsplit=1)[0].split(", ")]
    than = re.split(r"\bdoi:|\bPMID\b|https?://", dong)[0]
    nam = next((m for mau in _NAM_XUAT_BAN for m in [mau.search(than)] if m), None)
    if not (ten and ten[0] and nam):
        return (), ""
    return tuple(m[1] for m in ten if m), next(x for x in nam.groups() if x)


def khoa_ten_bai(dong: str) -> str:
    """Tác giả đầu và tên bài của một dòng Vancouver, bỏ hoa thường và dấu câu; không tách được ⇒ "". Tuyên bố đăng cùng
    lúc ở hai tạp chí (TARGET 2025 ở BMJ và JAMA) có cùng khoá."""
    m = re.match(r"([^\s,.]+)[^.]*?\. (.{25,}?)[.?!] ", dong)
    return f"{m[1].lower()}|{re.sub(r'[^a-z0-9]', '', m[2].lower())}" if m else ""


def bo_tim_ten_nam(*tang: Mapping[Any, str]) -> Callable[[str], List[Tuple["re.Match[str]", Any]]]:
    """Hàm trả [(chỗ khớp, khoá)] của «Lu 2016», «Bland & Altman 1999», «Masclee và cộng sự (2014)» trong một đoạn chữ.
    Mỗi tầng là {khoá: dòng tài liệu}, tầng trước thắng. Phải khớp họ tác giả đầu, năm, mọi tên kèm theo. Trong một tầng
    có hai nguồn cùng khớp thì bỏ qua chỗ đó, không đoán."""
    bo = []
    for nguon in tang:
        theo: Dict[Tuple[str, str], List[Tuple[Any, set]]] = {}
        for k, d in nguon.items():
            ho, nam = ho_va_nam(d)
            if ho:
                theo.setdefault((ho[0], nam), []).append((k, set(ho[1:])))
        ten = "|".join(re.escape(h) for h in sorted({h for h, _nam in theo}, key=len, reverse=True)) or r"(?!)"
        bo.append((theo, re.compile(rf"(?<![\w–-])(?P<ho>{ten})(?P<kem>(?:{_NOI_TEN}{_TEN})*){_VA_CS},? "
                                    rf"(?:\((?P<a>{_NAM})\)|(?P<b>{_NAM}))(?![\w–-])")))

    def tim(van: str) -> List[Tuple["re.Match[str]", Any]]:
        ra: Dict[int, Tuple["re.Match[str]", Any]] = {}
        for theo, mau in bo:
            for m in mau.finditer(van):
                if _DANG_KE_TEN.search(van[max(0, m.start() - 40):m.start()].rstrip()):  # «Rücker & Schwarzer 2015»
                    continue
                kem = {x for x in re.split(_NOI_TEN, m["kem"]) if x}
                hop = [k for k, ho in theo.get((m["ho"], m["a"] or m["b"]), ()) if kem <= ho]
                if hop:
                    ra.setdefault(m.start(), (m, hop[0] if len(hop) == 1 else None))
        return [ra[k] for k in sorted(ra) if ra[k][1] is not None]

    return tim


_CHUAN_NEU_TEN = "|".join(re.escape(x) for x in sorted(NGUON_THEO_TEN, key=len, reverse=True))
_CO_SO = r"(?: ?\[\d[\d, –-]*\])+"
#: một nguồn nêu trong ngoặc: «Therneau & Li 1999», «STREGA 2009», có thể đã kèm số
MOT_NGUON = re.compile(rf"(?P<ten>(?P<chuan>{_CHUAN_NEU_TEN})|{_TEN}(?:{_NOI_TEN}{_TEN})*{_VA_CS},? {_NAM})"
                       rf"(?P<so>{_CO_SO})?")
_MOT = re.sub(r"\?P<\w+>", "?:", MOT_NGUON.pattern)
#: «(Barlow 1994; Therneau & Li 1999)»: ngoặc chỉ gồm nguồn · cùng dạng đó khi nguồn nào cũng đã có số
NGOAC_NGUON = re.compile(rf" ?\(({_MOT}(?:[;,] {_MOT})*)\)")
_MOT_CO_SO = _MOT[:-1]
NGOAC_CO_SO = re.compile(rf" ?\({_MOT_CO_SO}(?:[;,] {_MOT_CO_SO})*\)")
#: nơi chốn, văn kiện viết kèm năm trong ngoặc, không phải tác giả
_KHONG_PHAI_TAC_GIA = re.compile(r"Helsinki|Fortaleza|Edinburgh|Oviedo|.*[ăâđêôơưẠ-ỹ]", re.I)


def ten_nam_thieu_nguon(van: str) -> List[str]:
    """«Barlow 1994» của ngoặc chỉ gồm nguồn mà không có số tham khảo: bài nêu nguồn không có trong danh mục. Tên viết
    hoa toàn bộ là chuẩn báo cáo hoặc công cụ, không phải tác giả."""
    ra = [m["ten"] for g in NGOAC_NGUON.finditer(van) for m in MOT_NGUON.finditer(g[1])
          if not m["so"] and not m["ten"].split(" ")[0].isupper() and not _KHONG_PHAI_TAC_GIA.match(m["ten"])]
    return list(dict.fromkeys(ra))


_TLTK = re.compile(r"^#{1,3}\s*(?:\d+\.?\s*)?(TÀI LIỆU THAM KHẢO|REFERENCES)\b", re.I)
_SO_LIEU = re.compile(r"(?<![\w.,])(\d{1,3}(?:[.,]\d+)?)\s*%|(?<![\w.,])(\d+[,.]\d+)(?![\w.,])")
_SO_MUC_TRUOC = re.compile(r"(?:\b(?:[Mm]ục|[Pp]hụ lục|[Bb]ảng|[Hh]ình|[Ss]ơ đồ|[Cc]hương)|§)\s*$")
# 21/11/2026 (phân xử BTM mục 9–12): «KTC 95%», «giới hạn đồng thuận 95%» là MỨC TIN CẬY đề cương chọn, không phải số
# liệu quy cho tài liệu ⇒ trước đây mọi câu phương pháp đều bị cờ «so_khong_thay:95» giả.
_MUC_TIN_CAY_TRUOC = re.compile(
    r"(?:KTC|CI|CrI|khoảng tin cậy|khoảng tín nhiệm|giới hạn đồng thuận|confidence interval|limits? of agreement)\s*$",
    re.I)
_MUC_TIN_CAY_SAU = re.compile(r"^\s*(?:KTC|CI|CrI|khoảng tin cậy|confidence)", re.I)
# 01/12/2026 (phân xử A12 BTM, 4 cặp C019/C085/C088/C089): «eGFR < 60 mL/phút/1,73 m²» — 1,73 m² là diện tích da chuẩn
# trong ĐƠN VỊ eGFR, không phải số liệu quy cho tài liệu; abstract thường viết «ml/min/1.73m2» hoặc bỏ đơn vị ⇒ cờ
# «so_khong_thay:1.73» giả.
_DIEN_TICH_DA_CHUAN_SAU = re.compile(r"^\s*m\s*(?:²|2|\^2)(?![\d])")
# 01/12/2026 (phân xử A12 C1a, C105 [16]): «nếu vi phạm (kiểm định Brant có p < 0,05)» — NGƯỠNG ý nghĩa đề cương đặt,
# không phải kết quả của tài liệu ⇒ cờ «so_khong_thay:0.05» giả. Chỉ bỏ đúng ba ngưỡng quy ước đứng sau «p <», «p ≤»,
# «α =»; «p = 0,03» hay «p < 0,02» vẫn là số liệu phải đối chiếu.
_NGUONG_P_TRUOC = re.compile(r"(?:(?<![\w])p\s*(?:<|≤|<=)|(?:α|alpha)\s*(?:=|<|≤))\s*$", re.I)
NGUONG_P_QUY_UOC = ("0.05", "0.01", "0.001")


@dataclass
class TaiLieu:
    so: int
    van: str
    pmid: Optional[str] = None
    doi: Optional[str] = None


@dataclass
class Cau:
    id: str
    vi_tri: str
    cau: str
    doan: str
    so: List[int]


def _bo_dinh_dang(s: str) -> str:
    return re.sub(r"\*\*|__|`", "", s).strip()


def mo_rong_dau(chuoi: str) -> List[int]:
    """«5–7, 9» ⇒ [5, 6, 7, 9]. Khoảng ngược hoặc quá 30 số ⇒ chỉ lấy hai đầu (không bịa dải)."""
    ra: List[int] = []
    for phan in re.split(r"\s*[,;]\s*", chuoi.strip()):
        m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", phan)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            ra.extend(range(a, b + 1) if a <= b and b - a <= 30 else [a, b])
        elif phan.isdigit():
            ra.append(int(phan))
    return list(dict.fromkeys(ra))


def tach_tltk(van: str) -> Dict[int, TaiLieu]:
    """Mục «TÀI LIỆU THAM KHẢO»: dòng «n. …», lấy PMID/DOI ghi trong dòng."""
    ds: Dict[int, TaiLieu] = {}
    trong = False
    for dong in van.splitlines():
        if _TLTK.match(dong.strip()):
            trong = True
            continue
        if trong and re.match(r"^#{1,2}\s", dong):
            break
        m = re.match(r"^\s*(\d{1,3})\.\s+(.+)$", dong) if trong else None
        if m:
            n = int(m.group(1))
            pm = re.search(r"PMID:?\s*(\d{4,9})", m.group(2))
            do = re.search(r"doi:\s*(10\.\S+?)\.?(?:\s|$)", m.group(2), re.I)
            ds[n] = TaiLieu(
                so=n, van=m.group(2).strip(), pmid=pm.group(1) if pm else None, doi=do.group(1) if do else None
            )
    return ds


def _tach_cau(dong: str) -> List[str]:
    manh = re.split(r"(?<=[.!?])\s+", dong.strip())
    ra: List[str] = []
    for m in manh:
        if ra and m and (m[0].islower() or m[0].isdigit()):
            ra[-1] = f"{ra[-1]} {m}"  # «et al. 2020», «vs. 2» — không phải đầu câu mới
        elif m:
            ra.append(m)
    return ra


def tach_cau_khang_dinh(van: str) -> List[Cau]:
    """Mọi đoạn có dấu [n] ngoài mục TLTK. Mỗi nhóm dấu là MỘT đơn vị kiểm, với đoạn đứng ngay trước nó (để số liệu
    của [5] không bị so với abstract của [6] khi một câu trích hai bài)."""
    ra: List[Cau] = []
    vi_tri = ""
    trong_tltk = False
    for dong in van.splitlines():
        s = dong.strip()
        if re.match(r"^#{1,4}\s", s):
            trong_tltk = bool(_TLTK.match(s))
            vi_tri = _bo_dinh_dang(s.lstrip("#").strip())[:90]
            continue
        if trong_tltk or not tim_dau_trich(_DAU, s):
            continue
        if s.startswith("|"):
            o = [c.strip() for c in s.strip("|").split("|") if c.strip() and not re.fullmatch(r"[-: ]+", c.strip())]
            cau_ds = [" | ".join(o)]
        else:
            cau_ds = _tach_cau(s)
        for cau in cau_ds:
            cau = _bo_dinh_dang(cau)
            dau = tim_dau_trich(_DAU, cau)
            truoc = 0
            for m in dau:
                doan = cau[truoc : m.end()].lstrip(" ;,.:").strip()
                truoc = m.end()
                so = mo_rong_dau(m.group(1))
                if so:
                    ra.append(
                        Cau(id=f"C{len(ra) + 1:03d}", vi_tri=vi_tri, cau=cau, doan=doan if len(dau) > 1 else cau, so=so)
                    )
    return ra


def so_lieu(doan: str) -> List[str]:
    """Số cần đối chiếu trong một đoạn: % và số thập phân (bỏ dấu [n]); «24,9» chuẩn thành «24.9»."""
    sach = _DAU.sub(lambda m: m[0] if la_khoang_so(doan[:m.start()], m[1]) else " ", doan)
    ra = []
    for m in _SO_LIEU.finditer(sach):
        if m.group(2) and _SO_MUC_TRUOC.search(sach[:m.start()]):
            # 18/11/2026: «mục 4.9», «Bảng 5.2» là số đề mục, không phải số liệu (trước đây bị gắn «số không thấy»).
            continue
        if m.group(1) in ("90", "95", "99") and (_MUC_TIN_CAY_TRUOC.search(sach[max(0, m.start() - 40):m.start()])
                                                  or _MUC_TIN_CAY_SAU.match(sach[m.end():m.end() + 25])):
            continue
        so = (m.group(1) or m.group(2)).replace(",", ".")
        if m.group(2) and so == "1.73" and _DIEN_TICH_DA_CHUAN_SAU.match(sach[m.end():m.end() + 8]):
            continue
        if m.group(2) and so in NGUONG_P_QUY_UOC and _NGUONG_P_TRUOC.search(sach[max(0, m.start() - 12):m.start()]):
            continue
        ra.append(so)
    return list(dict.fromkeys(ra))


def phan_cua_tai_lieu(doan: str) -> str:
    """Phần đoạn khẳng định QUY CHO số trích dẫn cuối của nó: cắt sau dấu [n] cuối, rồi lấy mệnh đề cuối tách bằng «;»
    ở ngoài ngoặc. 21/11/2026 (phân xử BTM mục 60): «… (15,32% đến 31,1%) hoặc …; trong phạm vi đã tra … (34,3%, [4])»
    — hai số đầu thuộc mệnh đề khác, trước đây bị bắt «so_khong_thay» cho tài liệu [4]."""
    ds = tim_dau_trich(_DAU, doan or "")
    s = (doan or "")[: ds[-1].end()] if ds else (doan or "")
    muc_ngoac = 0
    dau_menh_de = 0
    for i, ch in enumerate(s):
        if ch in "([":
            muc_ngoac += 1
        elif ch in ")]":
            muc_ngoac = max(0, muc_ngoac - 1)
        elif ch == ";" and muc_ngoac == 0:
            dau_menh_de = i + 1
    return s[dau_menh_de:].strip()


SCHEMA_SO = "kiem_noi_dung_trich_dan/so/v1"
PHAN_QUYET = ("ung_ho", "ung_ho_mot_phan", "khong_ung_ho", "khong_doc_duoc")


TEP_SO = "SO_KIEM_NOI_DUNG_TRICH_DAN_{study}.json"


def bam_don_vi(*phan: str) -> str:
    """Băm 16 ký tự hex của một đơn vị — gọi THẲNG `so_doc_de_cuong._bam` (sổ đọc K21), một thuật toán duy nhất.

    Hai sổ (đọc từng đơn vị đề cương và kiểm nội dung trích dẫn) cùng khuôn băm, nên sửa đoạn nào thì cả hai cùng đòi
    đọc lại; phần rỗng/None coi là chuỗi rỗng.
    """
    import so_doc_de_cuong as SDC  # noqa: PLC0415

    return SDC._bam(*(str(x or "") for x in phan))


def cap_kiem(van: str) -> List[Dict[str, Any]]:
    """Mọi cặp (đoạn khẳng định, tài liệu [n]) của văn bản, mã ổn định theo NỘI DUNG đoạn, băm gồm đoạn + dòng TLTK."""
    tltk = tach_tltk(van)
    ra: List[Dict[str, Any]] = []
    dem: Dict[str, int] = {}
    for c in tach_cau_khang_dinh(van):
        for n in c.so:
            t = tltk.get(n)
            goc = f"trich:{bam_don_vi(c.doan)[:10]}:{n}"
            dem[goc] = dem.get(goc, 0) + 1
            ma = goc if dem[goc] == 1 else f"{goc}~{dem[goc]}"
            ra.append({"ma": ma, "bam": bam_don_vi("trich", c.doan, t.van if t else ""), "id": c.id,
                       "vi_tri": c.vi_tri, "doan": c.doan, "cau": c.cau if c.cau != c.doan else None, "so": n,
                       "tai_lieu": t.van if t else None, "pmid": t.pmid if t else None, "doi": t.doi if t else None,
                       "so_lieu": so_lieu(phan_cua_tai_lieu(c.doan))})
    return ra


def doc_so(out_dir: Path, study: str) -> Dict[str, Any]:
    try:
        v = json.loads((Path(out_dir) / TEP_SO.format(study=study)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        v = None
    if not isinstance(v, dict) or not isinstance(v.get("ban_ghi"), dict):
        return {"schema": SCHEMA_SO, "study": study, "ban_ghi": {}, "lich_su": []}
    return v


def trang_thai_so(out_dir: Path, study: str, tep: Path) -> Dict[str, Any]:
    """Phủ của sổ trên bản HIỆN HÀNH: cặp đã phán (bản ghi đúng băm), chưa đọc, đổi sau khi đọc, theo phán quyết."""
    hien = cap_kiem(tep.read_text(encoding="utf-8"))
    so = doc_so(out_dir, study)["ban_ghi"]
    theo = {k: [] for k in PHAN_QUYET}
    chua, doi = [], []
    for c in hien:
        bg = so.get(c["ma"])
        if isinstance(bg, dict) and bg.get("bam") == c["bam"] and bg.get("ket_qua") in PHAN_QUYET:
            theo[bg["ket_qua"]].append({**c, **{k: bg.get(k) for k in ("vi_tri", "trich", "ly_do")}})
        else:
            chua.append(c)
            if isinstance(bg, dict):
                doi.append(c["ma"])
    da = sum(len(v) for v in theo.values())
    return {"tong": len(hien), "da_phan": da, "chua_doc": len(chua), "doi_sau_doc": doi,
            "ty_le_phu": (da / len(hien)) if hien else 0.0, "theo_phan_quyet": {k: len(v) for k, v in theo.items()},
            "khong_ung_ho": theo["khong_ung_ho"], "ung_ho_mot_phan": theo["ung_ho_mot_phan"],
            "khong_doc_duoc": theo["khong_doc_duoc"]}
