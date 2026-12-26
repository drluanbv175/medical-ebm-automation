#!/usr/bin/env python3
"""CỬA VÀO CHUNG của các cổng G0–G10 — hợp đồng đầu vào `study_meta.json → gate_params` (06/12/2026).

Vì sao có tệp này (bác sĩ 06/12/2026: «chuẩn hoá từ dữ liệu đầu vào, có bộ sinh riêng và cửa ra … đúng tiêu chuẩn,
chuẩn mực quốc tế của từng cổng»): mỗi bộ sinh `run_gN_auto.py` từng tự đọc `gate_params` theo cách riêng, và một giá
trị ghi SAI KIỂU bị nuốt im lặng — đo được trên mã sống trước khi viết tệp này:
  - `gate_params.G3.alpha = "0,05"` (dấu phẩy thập phân kiểu Việt) ⇒ `float()` lỗi ⇒ run_g3 bỏ giá trị PI đã ghim, rơi
    về checkpoint lượt trước hoặc MẶC ĐỊNH MÁY (`_coerce_pinned_float`) — quyết định của người bị thay bằng số máy;
  - `gate_params.G3.icc = "0,05"` ⇒ g3_quality_gate `_as_float` trả None ⇒ coi như «chưa khai»;
  - `gate_params.G2.registration_date = "15/01/2027"` ⇒ g2_quality_gate coi là «chưa có ngày đăng ký»;
  - `gate_params.G9.n_authors = "3"` ⇒ run_g9 so sánh `"3" > 1` ⇒ TypeError;
  - `gate_params.G1.design_confirmed = "true"` (chuỗi) ⇒ mọi cổng đọc `is True` ⇒ «chưa xác nhận» mà không nói vì sao;
  - `study_meta.json` có BOM (Notepad trên Windows) hoặc lỗi cú pháp JSON ⇒ `gate_contract.load_study_meta` trả `{}`
    ⇒ bộ sinh chạy như thể PI chưa quyết định gì.

Nguyên tắc của cửa vào:
  1. MỘT cách ghi chuẩn cho mỗi kiểu (chuẩn quốc tế, máy đọc): số là số JSON (dấu chấm thập phân, không «%»); ngày là
     ISO 8601 `YYYY-MM-DD`; thời điểm là ISO 8601 có múi giờ (`2026-12-06T17:38:00+07:00`); cờ xác nhận là
     `true`/`false` JSON; từ vựng thuộc bộ mã đang có trong mã (dùng lại đúng hàm chuẩn hoá của cổng — không lập
     bảng thứ hai).
  2. Bộ đọc HIỂU quy ước Việt Nam để chỉ đúng cách ghi chuẩn («0,05» ⇒ ghi 0.05; «15/01/2027» ⇒ ghi «2027-01-15»), nhưng
     KHÔNG tự sửa `study_meta.json` và KHÔNG lặng lẽ đọc lỏng: study_meta mang dấu vân tay chốt/khoá (dau_van_tay_chot,
     sổ khoá) nên một quyết định chỉ được có MỘT cách ghi — hai cách ghi cùng nghĩa sẽ làm lệch dấu.
  3. Không chặt hơn cổng: ô trống/ô chờ («[CẦN …]», «………») bỏ qua — thiếu dữ kiện là việc của cổng, không phải của cửa
     vào; giá trị mà bộ sinh hiện vẫn dùng được (vd số viết dạng chuỗi «0.05», loại can thiệp «other») chỉ là CẢNH BÁO.
     Chỉ LỖI khi giá trị CÓ MẶT mà sai kiểu/ngoài miền/không thuộc bộ mã — đúng các ca mà cổng đang nuốt im lặng.
  4. Bộ sinh cổng N kiểm khối G0…GN (đầu vào của mọi khâu trước đi vào khâu này — Nguyên tắc tổng: chỉ chuyển bước khi
     bước hiện tại đạt chuẩn). LỖI ⇒ dừng TRƯỚC mọi bước ghi, mã thoát 2 (= `gate_contract.EXIT_BLOCKED`, chờ người sửa
     đầu vào), không ghi checkpoint. `approve_gate.py` chạy cùng phép kiểm trước khi ghi sổ cái (REJECTED không bị
     chặn).

Cửa vào CHUYÊN BIỆT (không lặp lại ở đây): dữ liệu thô G5 (nhập liệu Excel/SPSS, tiếp nhận bộ dữ liệu thật, từ điển dữ
liệu, chốt khoá dữ liệu), kế hoạch phân tích G6 (`hop_dong_sap.py` — bộ đọc SAP duy nhất), xác nhận kết cục chính G10
(`nhat_quan_xuyen_cong.py`). Xem `CUA_VAO_CHUYEN_BIET`.

Dòng lệnh:
  python tools/cua_vao_cong.py kiem --study <mã> [--den-cong G3] [--json]
  python tools/cua_vao_cong.py kiem --out-dir <thư mục đề tài> [--den-cong G3] [--json]
  python tools/cua_vao_cong.py hop-dong [--json]
Mã thoát: 0 sạch (có thể kèm cảnh báo) · 1 có lỗi đầu vào · 2 tham số sai / không tìm thấy đề tài.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

_TOOLS = Path(__file__).resolve().parent
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

#: Thứ tự chuỗi cổng.
CONG: Tuple[str, ...] = tuple(f"G{i}" for i in range(11))
#: Mã thoát khi bộ sinh dừng vì đầu vào sai — BẰNG `gate_contract.EXIT_BLOCKED` (test khoá đẳng thức), để run_pipeline
#: hiểu là «chờ người sửa đầu vào», không thử lại như crash.
MA_THOAT_CHAN = 2
#: Dấu đầu dòng tóm tắt — run_pipeline nhận ra để lấy thông điệp cửa vào thay cho needs_input cũ của checkpoint.
DAU_CUA_VAO = "⛔ CỬA VÀO"

LOI = "LOI"
CANH_BAO = "CANH_BAO"


class LoiDauVao(ValueError):
    """Giá trị có mặt nhưng không đọc được theo cách ghi chuẩn; `de_nghi` là cách ghi chuẩn khi suy ra được."""

    def __init__(self, ly_do: str, de_nghi: str = "") -> None:
        super().__init__(ly_do)
        self.ly_do = ly_do
        self.de_nghi = de_nghi


@dataclass(frozen=True)
class PhatHien:
    """Một phát hiện của cửa vào: LỖI (chặn bộ sinh) hoặc CẢNH BÁO (không chặn)."""

    muc: str
    cong: str
    truong: str
    gia_tri: Any
    ly_do: str
    de_nghi: str = ""

    def dong(self) -> str:
        dau = "✗" if self.muc == LOI else "⚠"
        de_nghi = f" ⇒ ghi: {self.de_nghi}" if self.de_nghi else ""
        return f"   {dau} {self.truong} = {self.gia_tri!r}: {self.ly_do}{de_nghi}"

    def as_dict(self) -> Dict[str, Any]:
        gia_tri = self.gia_tri if isinstance(self.gia_tri, (str, int, float, bool, type(None))) else repr(self.gia_tri)
        return {"muc": self.muc, "cong": self.cong, "truong": self.truong, "gia_tri": gia_tri,
                "ly_do": self.ly_do, "de_nghi": self.de_nghi}


# ── BỘ ĐỌC ──────────────────────────────────────────────────────────────────────────────────────────────────────────

_SO_CHUAN_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")
_PHAY_THAP_PHAN_RE = re.compile(r"^[+-]?\d+,\d+$")
_PHAY_NGHIN_MO_HO_RE = re.compile(r"^[+-]?[1-9]\d{0,2}(?:,\d{3})+$")
_CHAM_NGHIN_RE = re.compile(r"^[+-]?\d{1,3}(?:\.\d{3})+$")
_PHAN_TRAM_RE = re.compile(r"^([+-]?\d+(?:[.,]\d+)?)\s*%$")
_NGUYEN_CHUAN_RE = re.compile(r"^[+-]?\d+$")


def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s)).strip()


def _so_json(x: float) -> str:
    """Viết một số theo cách ghi JSON gọn (0.05, 1200)."""
    return str(int(x)) if float(x).is_integer() and abs(x) < 1e15 else repr(float(x))


def doc_so(v: Any) -> float:
    """Đọc một SỐ thực. Nhận số JSON và chuỗi số dạng chuẩn («0.05», «1e-3»); nhận ra mà TỪ CHỐI (kèm cách ghi chuẩn):
    dấu phẩy thập phân («0,05»), phần trăm («5%»), dấu phân cách hàng nghìn («1.000», «1,000» — mơ hồ). Cờ đúng/sai,
    NaN, vô cực không phải số."""
    if isinstance(v, bool):
        raise LoiDauVao("cờ đúng/sai không phải số")
    if isinstance(v, (int, float)):
        if not math.isfinite(float(v)):
            raise LoiDauVao("NaN/vô cực không phải số đo được")
        return float(v)
    if not isinstance(v, str):
        raise LoiDauVao(f"kiểu {type(v).__name__} không phải số")
    s = _nfc(v)
    if _SO_CHUAN_RE.match(s):
        x = float(s)
        if not math.isfinite(x):
            raise LoiDauVao("NaN/vô cực không phải số đo được")
        return x
    m = _PHAN_TRAM_RE.match(s)
    if m:
        x = float(m.group(1).replace(",", "."))
        raise LoiDauVao("phần trăm phải ghi dạng tỷ lệ thập phân", _so_json(x / 100))
    if "," in s and "." in s:
        raise LoiDauVao("vừa có dấu chấm vừa có dấu phẩy — không xác định được phần thập phân")
    if _PHAY_NGHIN_MO_HO_RE.match(s):
        raise LoiDauVao("mơ hồ: dấu phẩy có thể là phân cách hàng nghìn (kiểu Anh) hoặc thập phân (kiểu Việt) — "
                        "ghi số JSON không phân cách, dấu chấm thập phân")
    if _PHAY_THAP_PHAN_RE.match(s):
        raise LoiDauVao("dấu phẩy thập phân (kiểu Việt) — số JSON dùng dấu chấm", s.replace(",", "."))
    if _CHAM_NGHIN_RE.match(s):
        raise LoiDauVao("dấu chấm phân cách hàng nghìn kiểu Việt — số JSON không có dấu phân cách",
                        s.replace(".", ""))
    raise LoiDauVao("không phải số")


def doc_nguyen(v: Any) -> int:
    """Đọc một SỐ NGUYÊN. Số thực có phần lẻ 0 (300.0) được nhận; «1.200»/«1,200» (phân cách hàng nghìn) bị từ chối."""
    if isinstance(v, bool):
        raise LoiDauVao("cờ đúng/sai không phải số nguyên")
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if math.isfinite(v) and v.is_integer():
            return int(v)
        raise LoiDauVao("không phải số nguyên")
    if not isinstance(v, str):
        raise LoiDauVao(f"kiểu {type(v).__name__} không phải số nguyên")
    s = _nfc(v)
    if _NGUYEN_CHUAN_RE.match(s):
        return int(s)
    if _CHAM_NGHIN_RE.match(s) or _PHAY_NGHIN_MO_HO_RE.match(s):
        raise LoiDauVao("dấu phân cách hàng nghìn — số nguyên JSON không có dấu phân cách",
                        re.sub(r"[.,]", "", s))
    try:
        x = doc_so(s)
    except LoiDauVao as exc:
        raise LoiDauVao(exc.ly_do if exc.ly_do != "không phải số" else "không phải số nguyên", exc.de_nghi) from None
    if x.is_integer():
        return int(x)
    raise LoiDauVao("không phải số nguyên")


_NGAY_ISO_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_NGAY_VN_RE = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})$")
_NGAY_NAM_DAU_RE = re.compile(r"^(\d{4})[/.](\d{1,2})[/.](\d{1,2})$")


def _ngay_hop_le(y: int, m: int, d: int) -> Optional[date]:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def doc_ngay(v: Any) -> str:
    """Đọc một NGÀY theo ISO 8601 (`YYYY-MM-DD`), trả chuỗi ISO. Nhận ra mà từ chối (kèm cách ghi chuẩn): dd/mm/yyyy,
    dd-mm-yyyy, dd.mm.yyyy (thứ tự ngày–tháng kiểu Việt), yyyy/mm/dd. Ngày không có thật (30/02) bị từ chối."""
    if not isinstance(v, str):
        raise LoiDauVao(f"kiểu {type(v).__name__} không phải ngày — ghi chuỗi ISO 8601 YYYY-MM-DD")
    s = _nfc(v)
    m = _NGAY_ISO_RE.match(s)
    if m:
        if _ngay_hop_le(int(m.group(1)), int(m.group(2)), int(m.group(3))) is None:
            raise LoiDauVao("ngày không có thật trên lịch")
        return s
    m = _NGAY_VN_RE.match(s)
    if m:
        d = _ngay_hop_le(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        if d is None:
            raise LoiDauVao("ngày không có thật trên lịch (đọc theo thứ tự ngày/tháng/năm)")
        raise LoiDauVao("ngày kiểu Việt (ngày/tháng/năm) — cách ghi chuẩn là ISO 8601 năm-tháng-ngày", d.isoformat())
    m = _NGAY_NAM_DAU_RE.match(s)
    if m:
        d = _ngay_hop_le(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if d is None:
            raise LoiDauVao("ngày không có thật trên lịch")
        raise LoiDauVao("dấu phân cách ngày phải là gạch nối (ISO 8601)", d.isoformat())
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise LoiDauVao("không phải ngày ISO 8601 YYYY-MM-DD") from None
    raise LoiDauVao("trường này chỉ nhận NGÀY, không kèm giờ", dt.date().isoformat())


_THOI_DIEM_VN_RE = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})[ T,]+(\d{1,2})[:h](\d{2})(?::(\d{2}))?$")


def doc_thoi_diem(v: Any, *, bay_gio: Optional[datetime] = None) -> datetime:
    """Đọc một THỜI ĐIỂM ISO 8601 (cùng quy tắc `cong_song.iso_khong_tuong_lai`: «Z» = +00:00, không ở tương lai).

    Thời điểm kiểu Việt («06/12/2026 17:38») bị từ chối kèm cách ghi chuẩn theo giờ Việt Nam (+07:00)."""
    if not isinstance(v, str):
        raise LoiDauVao(f"kiểu {type(v).__name__} không phải thời điểm — ghi chuỗi ISO 8601")
    s = _nfc(v)
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        m = _THOI_DIEM_VN_RE.match(s)
        if m:
            d = _ngay_hop_le(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            if d is not None and int(m.group(4)) < 24 and int(m.group(5)) < 60:
                giay = int(m.group(6) or 0)
                raise LoiDauVao("thời điểm kiểu Việt — cách ghi chuẩn là ISO 8601 có múi giờ",
                                f"{d.isoformat()}T{int(m.group(4)):02d}:{int(m.group(5)):02d}:{giay:02d}+07:00 "
                                "(nếu là giờ Việt Nam)")
        raise LoiDauVao("không phải thời điểm ISO 8601") from None
    hien_tai = bay_gio or (datetime.now(tz=t.tzinfo) if t.tzinfo else datetime.now())
    if t.tzinfo and hien_tai.tzinfo is None:
        hien_tai = hien_tai.astimezone()
    if t.tzinfo is None and hien_tai.tzinfo is not None:
        hien_tai = hien_tai.replace(tzinfo=None)
    if t > hien_tai:
        raise LoiDauVao("thời điểm ở TƯƠNG LAI — cổng coi là không hợp lệ (kiểm múi giờ: giờ Việt Nam là +07:00)")
    return t


_CO_CHUOI = {"true": "true", "false": "false", "có": "true", "co": "true", "không": "false", "khong": "false",
             "yes": "true", "no": "false", "đúng": "true", "dung": "true", "sai": "false", "x": "true",
             "đã xác nhận": "true", "chưa": "false"}


def doc_co_khong(v: Any) -> bool:
    """Đọc một CỜ xác nhận. Chỉ nhận `true`/`false` JSON — mọi cổng đọc `is True`, nên chuỗi «true»/«có» hay số 1 bị
    cổng hiểu là CHƯA xác nhận mà không báo lý do; cửa vào nói thẳng."""
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        goi_y = _CO_CHUOI.get(_nfc(v).casefold())
        raise LoiDauVao("cờ xác nhận ghi dạng CHUỖI — cổng đọc `is True` nên coi là chưa xác nhận",
                        f"{goi_y} (không có ngoặc kép)" if goi_y else "true hoặc false (không có ngoặc kép)")
    if isinstance(v, (int, float)) and v in (0, 1):
        raise LoiDauVao("cờ xác nhận ghi dạng SỐ — cổng đọc `is True` nên coi là chưa xác nhận",
                        "true" if v == 1 else "false")
    raise LoiDauVao(f"kiểu {type(v).__name__} không phải cờ true/false")


# ── TỪ VỰNG — dùng lại ĐÚNG hàm/bảng chuẩn hoá của cổng (nhập lười để không kéo theo vòng nhập khi import) ───────────

def _chuan_question_type(v: Any) -> Optional[str]:
    import skill_standards as S  # noqa: PLC0415
    return S.chuan_hoa_question_type(v)


def _chuan_test_type(v: Any) -> Optional[str]:
    import g0_quality_gate as G0Q  # noqa: PLC0415 — G0-03: test_ok = test_type.strip().lower() in _TEST_TYPES
    k = str(v).strip().lower()
    return k if k in G0Q._TEST_TYPES else None


def _chuan_design(v: Any) -> Optional[str]:
    import skill_standards as S  # noqa: PLC0415 — G1-AUTO-02c chặn pin ngoài 8 mã chuỗi
    return S.ma_thiet_ke_chuoi(v)


def _chuan_matching(v: Any) -> Optional[str]:
    import khung_de_tai as KDT  # noqa: PLC0415 — khung_de_tai đọc .strip().lower() trong _KIEU_GHEP_KHAI
    return KDT._KIEU_GHEP_KHAI.get(str(v).strip().lower())


def _chuan_recruitment(v: Any) -> Optional[str]:
    # ho_so_hdd_bvqy175 so khớp ĐÚNG NGUYÊN VĂN (==), run_g2/g2_quality_gate so sau .upper() ⇒ chỉ dạng in hoa nguyên
    # văn là dạng mọi bên cùng hiểu.
    import g2_quality_gate as G2Q  # noqa: PLC0415
    s = str(v).strip()
    return s if s in G2Q._RECRUITMENT_MODES else None


def _goi_y_recruitment(v: Any) -> str:
    import g2_quality_gate as G2Q  # noqa: PLC0415
    s = str(v).strip().upper()
    return s if s in G2Q._RECRUITMENT_MODES else ""


def _chuan_effect_type(v: Any) -> Optional[str]:
    import g3_quality_gate as G3Q  # noqa: PLC0415
    import run_g3_auto as R3  # noqa: PLC0415 — _canonicalize_pinned_effect_type là bộ đọc của bộ sinh
    ma = R3._canonicalize_pinned_effect_type(v)
    hop_le = {x.upper() for tap in G3Q.EFFECT_TYPES_BY_DESIGN.values() for x in tap} | set(R3._EFFECT_TYPE_CANON)
    hop_le |= {x.upper() for x in G3Q.NI_EFFECT_TYPES}
    return ma if str(ma).upper() in hop_le else None


def _chuan_hypothesis(v: Any) -> Optional[str]:
    import skill_standards as S  # noqa: PLC0415
    return S.chuan_hoa_hypothesis_type(v)


def _chuan_outcome_direction(v: Any) -> Optional[str]:
    import run_g3_auto as R3  # noqa: PLC0415
    return R3.chuan_hoa_chieu_ket_cuc(v)


def _chuan_ty_le_nhom(v: Any) -> Optional[str]:
    import run_g3_auto as R3  # noqa: PLC0415
    try:
        w = R3.doc_ty_le_nhom(v)
    except R3.InvalidEffectSizeError:
        return None
    return None if w is None else str(w)


def _chuan_ni_framework(v: Any) -> Optional[str]:
    import g3_quality_gate as G3Q  # noqa: PLC0415 — G3 đọc .strip().upper() trong _NI_FRAMEWORKS
    k = str(v).strip().upper()
    return k if k in G3Q._NI_FRAMEWORKS else None


def _chuan_loai_can_thiep(v: Any) -> Optional[str]:
    import run_g2_auto as R2  # noqa: PLC0415 — run_g2 đọc .strip().casefold() trong _BI_DANH_LOAI_CAN_THIEP
    return R2._BI_DANH_LOAI_CAN_THIEP.get(str(v).strip().casefold())


# ── HỢP ĐỒNG ĐẦU VÀO ────────────────────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Truong:
    """Đặc tả một trường đầu vào.

    kieu: so · nguyen · ngay · thoi_diem · co_khong · lua_chon · loai_can_thiep.
    mien (so): (dưới, trên, gồm_dưới, gồm_trên) — None là không chặn phía đó. toi_thieu (nguyen): giá trị nhỏ nhất.
    chuan_hoa: hàm của cổng trả mã chuẩn hoặc None (lua_chon; ở trường `so` là hàm đọc cách ghi «2:1» của tỷ lệ hai
    nhóm). hop_le: liệt kê mã hợp lệ cho thông điệp.
    can_cu: chỗ trong mã đang đọc trường này (để người bảo trì đối chiếu khi cổng đổi luật)."""

    kieu: str
    mien: Optional[Tuple[Optional[float], Optional[float], bool, bool]] = None
    toi_thieu: Optional[int] = None
    chuan_hoa: Optional[Callable[[Any], Optional[str]]] = None
    hop_le: str = ""
    can_cu: str = ""
    goi_y: Optional[Callable[[Any], str]] = field(default=None, compare=False)


def _so(lo: Optional[float], hi: Optional[float], gom_lo: bool, gom_hi: bool, can_cu: str = "run_g3_auto") -> Truong:
    return Truong("so", mien=(lo, hi, gom_lo, gom_hi), can_cu=can_cu)


def _nguyen(toi_thieu: int, can_cu: str = "run_g3_auto") -> Truong:
    return Truong("nguyen", toi_thieu=toi_thieu, can_cu=can_cu)


_CO = Truong("co_khong", can_cu="cổng đọc `is True`")
_THOI_DIEM = Truong("thoi_diem", can_cu="cong_song.iso_khong_tuong_lai")

HOP_DONG_VAO: Dict[str, Dict[str, Truong]] = {
    "G0": {
        "question_type": Truong("lua_chon", chuan_hoa=_chuan_question_type, can_cu="skill_standards",
                                hop_le="treatment/diagnosis/prognosis/harm/descriptive/qualitative/sr/"
                                       "prediction_model/economic/measurement/screening "
                                       "(bí danh: therapy, etiology, kinh_te, psychometric, sang_loc…)"),
        "test_type": Truong("lua_chon", chuan_hoa=_chuan_test_type, can_cu="g0_quality_gate._TEST_TYPES",
                            hop_le="superiority/non_inferiority/equivalence/descriptive"),
        "pico_confirmed": _CO, "evidence_reviewed_confirmed": _CO,
        "reviewed_at": _THOI_DIEM,
    },
    "G1": {
        "design": Truong("lua_chon", chuan_hoa=_chuan_design, can_cu="skill_standards.ma_thiet_ke_chuoi (G1-AUTO-02c)",
                         hop_le="rct/cohort/case_control/cross_sectional/diagnostic/sr_ma/prediction/qualitative "
                                "(biến thể: ghim mã chuỗi + khai bien_the_thiet_ke)"),
        "matching_type": Truong("lua_chon", chuan_hoa=_chuan_matching, can_cu="khung_de_tai._KIEU_GHEP_KHAI",
                                hop_le="individual/frequency/none (hoặc ca_the/tan_suat/khong_ghep)"),
        "design_confirmed": _CO, "bias_controls_confirmed": _CO, "evidence_review_confirmed": _CO,
        "feasibility_confirmed": _CO, "protocol_core_confirmed": _CO,
        "search_last_date": Truong("ngay", can_cu="run_g7_auto (in nguyên văn vào bản thảo)"),
        "reviewed_at": _THOI_DIEM,
    },
    "G2": {
        "recruitment_mode": Truong("lua_chon", chuan_hoa=_chuan_recruitment, goi_y=_goi_y_recruitment,
                                   can_cu="g2_quality_gate._RECRUITMENT_MODES · ho_so_hdd_bvqy175 (so khớp nguyên văn)",
                                   hop_le="PROSPECTIVE_NEW_PARTICIPANTS/RETROSPECTIVE_SECONDARY_DATA/NOT_APPLICABLE "
                                          "(in hoa, đúng nguyên văn)"),
        "intervention_type": Truong("loai_can_thiep", chuan_hoa=_chuan_loai_can_thiep,
                                    can_cu="run_g2_auto._BI_DANH_LOAI_CAN_THIEP",
                                    hop_le="drug/procedure/device/behavioral (một giá trị hoặc danh sách)"),
        "registration_date": Truong("ngay", can_cu="g2_quality_gate._parse_iso_date · run_g7_auto"),
        "first_enrolment_date": Truong("ngay", can_cu="g2_quality_gate._parse_iso_date · run_g7_auto"),
        "ngay_phien_ban": Truong("ngay", can_cu="ho_so_g2_da_soan.ngay_phien_ban"),
        "registration_required": _CO, "icf_waiver_requested": _CO, "safety_plan_confirmed": _CO,
        "external_funding": _CO, "safety_plan_required": _CO,
    },
    "G3": {
        "alpha": _so(0.0, 0.5, False, True), "power": _so(0.0, 1.0, False, False),
        "dropout": _so(0.0, 1.0, True, False),
        "p0": _so(0.0, 1.0, False, False), "p_event": _so(0.0, 1.0, False, False),
        "prevalence": _so(0.0, 1.0, False, False), "precision": _so(0.0, 1.0, False, False),
        "icc": _so(0.0, 1.0, True, False), "phi": _so(-1.0, 1.0, True, True),
        "sd": _so(0.0, None, False, False), "margin": _so(None, None, False, False),
        "effect_size": _so(None, None, False, False),
        "ris_giam_nguy_co_tuong_doi": _so(0.0, 1.0, False, False), "ris_d2": _so(0.0, 1.0, True, False),
        "cluster_size_cv": _so(0.0, None, True, False, "run_g3_auto · g3_quality_gate G3-AUTO-12"),
        "design_effect": _so(1.0, None, True, False, "g3_quality_gate"),
        "cluster_size": _nguyen(2), "n_clusters": _nguyen(2), "confirmed_n": _nguyen(1),
        "so_chung_moi_ca": _nguyen(1), "population_n": _nguyen(1),
        "ty_le_nhom": Truong("so", mien=(0.0, 1.0, False, False), chuan_hoa=_chuan_ty_le_nhom,
                             can_cu="run_g3_auto.doc_ty_le_nhom",
                             hop_le="phần người thuộc nhóm phơi nhiễm hoặc can thiệp (0.35) hoặc tỷ lệ phân bổ (2:1)"),
        "effect_type": Truong("lua_chon", chuan_hoa=_chuan_effect_type,
                              can_cu="run_g3_auto._canonicalize_pinned_effect_type · g3_quality_gate",
                              hop_le="HR/OR/RR/ARR%/MD/AUC/PREVALENCE/PLS_PATH/NI_PROPORTION"),
        "hypothesis_type": Truong("lua_chon", chuan_hoa=_chuan_hypothesis, can_cu="skill_standards",
                                  hop_le="superiority/non_inferiority/equivalence/descriptive_precision"),
        "outcome_direction": Truong("lua_chon", chuan_hoa=_chuan_outcome_direction,
                                    can_cu="run_g3_auto.chuan_hoa_chieu_ket_cuc",
                                    hop_le="higher_better/lower_better (hoặc cao_la_tot/thap_la_tot)"),
        "ni_regulatory_framework": Truong("lua_chon", chuan_hoa=_chuan_ni_framework,
                                          can_cu="g3_quality_gate._NI_FRAMEWORKS", hop_le="FDA/EMA/OTHER"),
        "assumptions_confirmed": _CO, "effect_source_confirmed": _CO, "hypothesis_confirmed": _CO,
        "recruitment_feasibility_confirmed": _CO, "equal_cluster_sizes": _CO,
        "reviewed_at": _THOI_DIEM,
    },
    "G4": {
        "epv_vif_reviewed": _CO, "missing_data_mechanism_confirmed": _CO,
        "subgroup_multiplicity_predefined_confirmed": _CO,
        "reviewed_at": _THOI_DIEM,
    },
    "G5": {},
    "G6": {},
    "G7": {
        "manuscript_reviewed_confirmed": _CO,
        "reviewed_at": _THOI_DIEM,
    },
    "G8": {
        "ai_use_declared": _CO, "ai_declared_in_cover_letter": _CO, "ipd_sharing": _CO,
        "cover_letter_all_authors_approved": _CO, "cover_letter_coi_declared": _CO,
        "cover_letter_corresponding_contact": _CO, "cover_letter_no_duplicate_submission": _CO,
        "cover_letter_preprint_status": _CO,  # câu khai cụ thể ở `preprint_statement` (chữ, in vào thư gửi tạp chí)
    },
    "G9": {
        "n_authors": _nguyen(1, "run_g9_auto (so sánh n_authors > 1)"),
    },
    "G10": {},
}

#: Đầu vào của cổng KHÔNG nằm trong gate_params — đã có cửa vào chuyên biệt, cửa vào chung không lặp lại.
CUA_VAO_CHUYEN_BIET: Dict[str, str] = {
    "G5": ("dữ liệu thô: tools/nhap_lieu_excel.py (mẫu có kiểm tra nhập, nhập kép, truy vấn từng ô) · "
           "tools/import_real_dataset.py (tiếp nhận bộ dữ liệu thật) · từ điển dữ liệu G5 của run_g5_auto.py · "
           "chốt khoá dữ liệu (gate_contract.locked_analysis_dataset_blockers)"),
    "G6": "kế hoạch phân tích: tools/hop_dong_sap.py (bộ đọc SAP duy nhất) trên dữ liệu đã khoá G5",
    "G10": "gate_params.G10.xac_nhan_ket_cuc_chinh: tools/nhat_quan_xuyen_cong.py (kiểm khớp dấu vân tay kết cục)",
}

#: Khoảng hiệu ứng theo loại (G3.effect_size) — chỉ miền TOÁN HỌC: tỷ số > 0; AUC trong (0; 1].
_MIEN_HIEU_UNG: Dict[str, Tuple[Optional[float], Optional[float], bool, bool]] = {
    "HR": (0.0, None, False, False), "OR": (0.0, None, False, False), "RR": (0.0, None, False, False),
    "AUC": (0.0, 1.0, False, True),
}

_KHOI_CONG_RE = re.compile(r"^\s*[gG]\s*(\d{1,2})\s*$")


# ── KIỂM ────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _o_trong(v: Any) -> bool:
    """Ô chưa điền (None, rỗng, ô chờ «[CẦN …]», «………») — thiếu dữ kiện là việc của cổng, cửa vào bỏ qua."""
    if v is None:
        return True
    if isinstance(v, (bool, int, float)):
        return False
    import placeholder_contract as PC  # noqa: PLC0415
    return not PC.co_noi_dung_that(v)


def _mo_ta_mien(mien: Tuple[Optional[float], Optional[float], bool, bool]) -> str:
    lo, hi, gom_lo, gom_hi = mien
    phan = []
    if lo is not None:
        phan.append(f"{'≥' if gom_lo else '>'} {_so_json(lo)}")
    if hi is not None:
        phan.append(f"{'≤' if gom_hi else '<'} {_so_json(hi)}")
    return " và ".join(phan)


def _trong_mien(x: float, mien: Tuple[Optional[float], Optional[float], bool, bool]) -> bool:
    lo, hi, gom_lo, gom_hi = mien
    if lo is not None and (x < lo or (x == lo and not gom_lo)):
        return False
    return not (hi is not None and (x > hi or (x == hi and not gom_hi)))


def _kiem_truong(cong: str, ten: str, tr: Truong, v: Any, ra: List[PhatHien]) -> None:
    duong = f"gate_params.{cong}.{ten}"

    def them(muc: str, ly_do: str, de_nghi: str = "") -> None:
        ra.append(PhatHien(muc, cong, duong, v, ly_do, de_nghi))

    try:
        if tr.kieu == "so":
            if tr.chuan_hoa is not None and isinstance(v, str) and ":" in v:  # tỷ lệ hai nhóm «2:1» (26/12/2026)
                if tr.chuan_hoa(v) is None:
                    them(LOI, "không đọc được thành tỷ lệ hai nhóm", tr.hop_le)
                return
            x = doc_so(v)
            if isinstance(v, str):
                them(CANH_BAO, "số ghi dạng chuỗi — bộ sinh vẫn đọc được, cách ghi chuẩn là số JSON", _so_json(x))
            if tr.mien and any(b is not None for b in tr.mien[:2]) and not _trong_mien(x, tr.mien):
                hi = tr.mien[1]
                goi_y = _so_json(x / 100) if hi is not None and hi <= 1 and 1 < x <= 100 else ""
                them(LOI, f"ngoài miền hợp lệ ({_mo_ta_mien(tr.mien)})"
                     + (" — có vẻ ghi theo phần trăm" if goi_y else ""), goi_y)
        elif tr.kieu == "nguyen":
            n = doc_nguyen(v)
            if isinstance(v, str):
                them(CANH_BAO, "số nguyên ghi dạng chuỗi — bộ sinh vẫn đọc được, cách ghi chuẩn là số JSON", str(n))
            if tr.toi_thieu is not None and n < tr.toi_thieu:
                them(LOI, f"phải ≥ {tr.toi_thieu}")
        elif tr.kieu == "ngay":
            doc_ngay(v)
        elif tr.kieu == "thoi_diem":
            t = doc_thoi_diem(v)
            if t.tzinfo is None:
                them(CANH_BAO, "thời điểm không có múi giờ — ISO 8601 nên ghi kèm (giờ Việt Nam +07:00)")
        elif tr.kieu == "co_khong":
            doc_co_khong(v)
        elif tr.kieu == "lua_chon":
            if not isinstance(v, str):
                them(LOI, f"kiểu {type(v).__name__} — trường này nhận MỘT mã chuỗi", tr.hop_le)
            elif tr.chuan_hoa is not None and tr.chuan_hoa(v) is None:
                them(LOI, "không thuộc bộ mã của cổng — cổng sẽ không nhận ra",
                     (tr.goi_y(v) if tr.goi_y else "") or tr.hop_le)
        elif tr.kieu == "loai_can_thiep":
            ds = v if isinstance(v, list) else [v]
            la = [x for x in ds if not _o_trong(x) and (not isinstance(x, str) or _chuan_loai_can_thiep(x) is None)]
            if la:
                # run_g2_auto cũng chỉ CẢNH BÁO rồi suy loại từ PICO I — cửa vào không chặt hơn bộ sinh.
                them(CANH_BAO, f"giá trị không nhận ra {la!r} — run_g2 bỏ bản ghim và tự suy loại can thiệp từ PICO I",
                     tr.hop_le)
    except LoiDauVao as exc:
        them(LOI, exc.ly_do, exc.de_nghi)


def _kiem_nfc(cong: str, duong: str, v: Any, ra: List[PhatHien]) -> None:
    """Chuỗi tiếng Việt dạng tổ hợp (NFD, hay gặp khi chép từ macOS) làm khớp mẫu của cổng trượt — chỉ cảnh báo."""
    if isinstance(v, str):
        if v != unicodedata.normalize("NFC", v):
            ra.append(PhatHien(CANH_BAO, cong, duong, v[:60], "chuỗi Unicode dạng tổ hợp (NFD) — khớp mẫu có thể "
                               "trượt; lưu lại dạng dựng sẵn (NFC)"))
    elif isinstance(v, Mapping):
        for k, x in v.items():
            _kiem_nfc(cong, f"{duong}.{k}", x, ra)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            _kiem_nfc(cong, f"{duong}[{i}]", x, ra)


def kiem_khoi(cong: str, khoi: Any) -> List[PhatHien]:
    """Kiểm MỘT khối `gate_params.<cong>` theo hợp đồng của cổng đó."""
    ra: List[PhatHien] = []
    if khoi is None:
        return ra
    if not isinstance(khoi, Mapping):
        ra.append(PhatHien(LOI, cong, f"gate_params.{cong}", type(khoi).__name__,
                           "khối của cổng phải là đối tượng JSON {…} — cổng đang bỏ qua toàn bộ khối"))
        return ra
    hop_dong = HOP_DONG_VAO.get(cong, {})
    for ten, tr in hop_dong.items():
        if ten in khoi and not _o_trong(khoi[ten]):
            _kiem_truong(cong, ten, tr, khoi[ten], ra)
    if cong == "G3" and not _o_trong(khoi.get("effect_size")) and not _o_trong(khoi.get("effect_type")):
        _kiem_hieu_ung(khoi, ra)
    _kiem_nfc(cong, f"gate_params.{cong}", khoi, ra)
    return ra


def _kiem_hieu_ung(g3: Mapping[str, Any], ra: List[PhatHien]) -> None:
    """effect_size phải nằm trong miền toán học của loại hiệu ứng (tỷ số > 0; AUC trong (0; 1])."""
    try:
        x = doc_so(g3["effect_size"])
    except LoiDauVao:
        return  # đã báo ở _kiem_truong
    ma = _chuan_effect_type(g3["effect_type"]) if isinstance(g3["effect_type"], str) else None
    mien = _MIEN_HIEU_UNG.get(str(ma or "").upper())
    if mien and not _trong_mien(x, mien):
        ra.append(PhatHien(LOI, "G3", "gate_params.G3.effect_size", g3["effect_size"],
                           f"ngoài miền của {ma} ({_mo_ta_mien(mien)})"))


def _cong_den(den_cong: Optional[str]) -> Tuple[str, ...]:
    if den_cong is None:
        return CONG
    if den_cong not in CONG:
        return ()
    return CONG[: CONG.index(den_cong) + 1]


def kiem_meta(meta: Any, den_cong: Optional[str] = None) -> List[PhatHien]:
    """Kiểm `study_meta` (đã nạp): cấu trúc `gate_params` + khối G0…`den_cong` (mặc định cả chuỗi).

    `den_cong` ngoài chuỗi G0–G10 (GATE_A/GATE_B…) ⇒ không kiểm khối nào (cửa vào chỉ phủ chuỗi nghiên cứu)."""
    ra: List[PhatHien] = []
    if not isinstance(meta, Mapping):
        ra.append(PhatHien(LOI, "-", "study_meta", type(meta).__name__, "study_meta phải là đối tượng JSON {…}"))
        return ra
    gp = meta.get("gate_params")
    if gp is None:
        return ra
    if not isinstance(gp, Mapping):
        ra.append(PhatHien(LOI, "-", "gate_params", type(gp).__name__,
                           "gate_params phải là đối tượng JSON {…} — mọi cổng đang bỏ qua"))
        return ra
    pham_vi = _cong_den(den_cong)
    for khoa in gp:
        m = _KHOI_CONG_RE.match(str(khoa))
        if m and str(khoa) not in CONG:
            chuan = f"G{int(m.group(1))}"
            if chuan in pham_vi:
                ra.append(PhatHien(LOI, chuan, f"gate_params[{khoa!r}]", "{…}",
                                   "tên khối sai chữ hoa/khoảng trắng — mọi cổng đọc đúng tên chuẩn nên bỏ qua khối "
                                   "này", chuan))
    for cong in pham_vi:
        ra.extend(kiem_khoi(cong, gp.get(cong)))
    return ra


def doc_meta_tho(out_dir: Path) -> Tuple[Optional[Dict[str, Any]], List[PhatHien]]:
    """Nạp `study_meta.json` NGHIÊM (khác `gate_contract.load_study_meta` vốn trả {} im lặng khi tệp hỏng).

    Trả (meta hoặc None, phát hiện). Không có tệp ⇒ (None, []) — đề tài mới chưa có quyết định nào."""
    p = Path(out_dir) / "study_meta.json"
    if not p.exists():
        return None, []
    try:
        raw = p.read_bytes()
    except OSError as exc:
        return None, [PhatHien(LOI, "-", "study_meta.json", str(p.name), f"không đọc được tệp: {exc}")]
    if raw.startswith(b"\xef\xbb\xbf"):
        return None, [PhatHien(LOI, "-", "study_meta.json", "BOM",
                               "tệp có BOM UTF-8 (hay gặp khi lưu bằng Notepad trên Windows) — gate_contract đọc thất "
                               "bại và mọi cổng coi như PI chưa quyết định gì", "lưu lại dạng UTF-8 KHÔNG BOM")]
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return None, [PhatHien(LOI, "-", "study_meta.json", "mã hoá", "tệp không phải UTF-8 hợp lệ")]
    except json.JSONDecodeError as exc:
        return None, [PhatHien(LOI, "-", "study_meta.json", f"dòng {exc.lineno}, cột {exc.colno}",
                               f"lỗi cú pháp JSON ({exc.msg}) — gate_contract đọc thất bại và mọi cổng coi như PI "
                               "chưa quyết định gì")]
    return data, []


def kiem_thu_muc(out_dir: Path, den_cong: Optional[str] = None) -> List[PhatHien]:
    """Kiểm đầu vào của một thư mục đề tài (`exports/<mã>/`)."""
    meta, ra = doc_meta_tho(out_dir)
    if meta is None:
        return ra
    return ra + kiem_meta(meta, den_cong)


def co_loi(phat_hien: List[PhatHien]) -> bool:
    return any(p.muc == LOI for p in phat_hien)


def in_phat_hien(phat_hien: List[PhatHien], cong: str, *, tep=None) -> None:
    """In phát hiện theo thứ tự cảnh báo trước, lỗi sau, dòng tóm tắt CUỐI (run_pipeline giữ 6 dòng cuối stdout)."""
    tep = tep or sys.stdout
    canh_bao = [p for p in phat_hien if p.muc == CANH_BAO]
    loi = [p for p in phat_hien if p.muc == LOI]
    if canh_bao:
        print(f"⚠ Cửa vào {cong}: {len(canh_bao)} cảnh báo đầu vào (không chặn):", file=tep)
        for p in canh_bao:
            print(p.dong(), file=tep)
    if loi:
        print(f"Cửa vào {cong}: {len(loi)} lỗi đầu vào:", file=tep)
        for p in loi:
            print(p.dong(), file=tep)
        dau = loi[0]
        print(f"{DAU_CUA_VAO} {cong}: {len(loi)} lỗi đầu vào (đầu tiên: {dau.truong}) — sửa study_meta.json theo cách "
              f"ghi chuẩn rồi chạy lại; không sinh, không ghi checkpoint. Kiểm: python tools/cua_vao_cong.py kiem "
              f"--out-dir <thư mục đề tài> --den-cong {cong}", file=tep)


def chan_neu_loi(out_dir: Path, cong: str) -> List[PhatHien]:
    """Gọi ở ĐẦU `main()` của bộ sinh cổng `cong`, TRƯỚC mọi bước ghi. Có lỗi ⇒ in và thoát mã 2; chỉ cảnh báo ⇒ in
    rồi trả danh sách để bộ sinh chạy tiếp."""
    phat_hien = kiem_thu_muc(Path(out_dir), cong)
    if phat_hien:
        in_phat_hien(phat_hien, cong)
    if co_loi(phat_hien):
        raise SystemExit(MA_THOAT_CHAN)
    return phat_hien


# ── DÒNG LỆNH ───────────────────────────────────────────────────────────────────────────────────────────────────────

def _hop_dong_dang_bang() -> Dict[str, Any]:
    ra: Dict[str, Any] = {}
    for cong in CONG:
        dong = {}
        for ten, tr in HOP_DONG_VAO.get(cong, {}).items():
            mo_ta = {"kieu": tr.kieu, "can_cu": tr.can_cu}
            if tr.mien and any(b is not None for b in tr.mien[:2]):
                mo_ta["mien"] = _mo_ta_mien(tr.mien)
            if tr.toi_thieu is not None:
                mo_ta["toi_thieu"] = tr.toi_thieu
            if tr.hop_le:
                mo_ta["hop_le"] = tr.hop_le
            dong[ten] = mo_ta
        ra[cong] = {"truong": dong, "cua_vao_chuyen_biet": CUA_VAO_CHUYEN_BIET.get(cong, "")}
    return ra


def _thu_muc_de_tai(args: argparse.Namespace) -> Optional[Path]:
    if args.out_dir:
        return Path(args.out_dir)
    study = re.sub(r"[^\w\-]", "_", str(args.study or "").strip().replace(" ", "-"))
    if not study:
        return None
    return _TOOLS.parent / "exports" / study


def main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="Cửa vào chung G0–G10: kiểm gate_params của study_meta.json.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem", help="kiểm đầu vào một đề tài")
    nhom = k.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--study")
    nhom.add_argument("--out-dir")
    k.add_argument("--den-cong", choices=CONG, default=None, help="chỉ kiểm khối G0…cổng này (mặc định cả chuỗi)")
    k.add_argument("--json", action="store_true")
    h = sub.add_parser("hop-dong", help="in hợp đồng đầu vào từng cổng")
    h.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.lenh == "hop-dong":
        bang = _hop_dong_dang_bang()
        if args.json:
            print(json.dumps(bang, ensure_ascii=False, indent=2))
            return 0
        for cong, noi in bang.items():
            print(f"{cong}:")
            for ten, mo_ta in noi["truong"].items():
                them = " · ".join(str(mo_ta[x]) for x in ("mien", "toi_thieu", "hop_le") if x in mo_ta)
                print(f"   {ten:<44} {mo_ta['kieu']:<14} {them}")
            if noi["cua_vao_chuyen_biet"]:
                print(f"   (cửa vào chuyên biệt) {noi['cua_vao_chuyen_biet']}")
        return 0

    thu_muc = _thu_muc_de_tai(args)
    if thu_muc is None or not thu_muc.is_dir():
        print(f"✗ Không tìm thấy thư mục đề tài: {thu_muc}", file=sys.stderr)
        return 2
    phat_hien = kiem_thu_muc(thu_muc, args.den_cong)
    if args.json:
        print(json.dumps({"thu_muc": str(thu_muc), "den_cong": args.den_cong or "G10",
                          "co_loi": co_loi(phat_hien), "phat_hien": [p.as_dict() for p in phat_hien]},
                         ensure_ascii=False, indent=2))
    else:
        if not phat_hien:
            print(f"✓ Cửa vào {args.den_cong or 'G0–G10'}: đầu vào đúng hợp đồng ({thu_muc.name}).")
        else:
            in_phat_hien(phat_hien, args.den_cong or "G0–G10")
    return 1 if co_loi(phat_hien) else 0


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
