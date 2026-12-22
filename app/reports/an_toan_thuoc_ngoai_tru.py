"""Bộ lọc của báo cáo an toàn thuốc TUẦN: chỉ mục MỚI, chỉ THUỐC, chỉ thuốc dùng ở NGOẠI TRÚ (22/12/2026).

Bác sĩ giao: «An toàn thuốc hằng tuần: FDA, EMA, MHRA, Bộ Y tế; chỉ báo thuốc dùng ở ngoại trú.»

Vì sao có — báo cáo 21/12/2026 dài 540 dòng: 268 «cảnh báo» là TOÀN BỘ kho từ trước tới nay (máy gây mê, giường bệnh,
thanh ngũ cốc), 249 dòng FAERS là cùng vài thuốc đếm lại mỗi lượt. Một tín hiệu thật (thu hồi ibuprofen, u màng não do
progestogen) không tìm ra được trong đó.

Nguyên tắc an toàn của bộ lọc:
  * Chỉ LOẠI khi có căn cứ rõ (dạng tiêm/truyền, thuốc gây mê, hoá trị…); mục bị loại vẫn được ĐẾM và nêu tên kèm lý do.
  * KHÔNG chắc ⇒ «chưa phân loại được», in riêng cho bác sĩ đọc — không bao giờ bỏ im lặng.
  * Nguồn không quét được ⇒ nói «KHÔNG quét được», không bao giờ thành «không có cảnh báo».
Đây là bộ lọc TRÌNH BÀY: không đổi dữ liệu trong kho, không phải khuyến cáo ngừng hay đổi thuốc.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.sources.safety_lanes import _HOAT_CHAT_AN, ma_thu_hoi

TEP_DANH_MUC = Path(__file__).resolve().parents[2] / "config" / "thuoc_ngoai_tru.json"

NGOAI_TRU, BENH_VIEN, CHUA_RO, TRON_THUOC = "ngoai_tru", "benh_vien", "chua_ro", "tron_thuoc"

# Dạng bào chế người bệnh tự dùng ở nhà.
_DANG_NGOAI_TRU = re.compile(
    r"\b(?:tablets?|caplets?|capsules?|softgels?|chewables?|lozenges?|syrups?|elixirs?|"
    r"oral(?:ly)? (?:solution|suspension|drops?|powder|granules|gel|film|use|rinse)|for oral|"
    r"creams?|ointments?|lotions?|topical|eye drops?|ear drops?|ophthalmic|nasal (?:spray|drops?)|inhalers?|"
    r"inhalation (?:powder|aerosol)|metered[- ]dose|transdermal|patch(?:es)?|suppositor(?:y|ies)|"
    r"auto-?injectors?|pre-?filled pens?|pen injectors?)\b|"
    r"viên (?:nén|nang|bao|sủi|ngậm|đặt|uống)|thuốc (?:uống|cốm|bột uống|mỡ|bôi|đặt|nhỏ (?:mắt|mũi|tai)|xịt|hít)|"
    r"(?:cốm|bột|hỗn dịch|dung dịch|si ?rô)(?: \S+){0,3} uống|si ?rô|kem bôi|miếng dán", re.IGNORECASE)
# Dạng dùng tại cơ sở y tế.
_DANG_BENH_VIEN = re.compile(
    r"\b(?:for injection|injections?|injectables?|infusions?|intravenous(?:ly)?|intrathecal|epidural|IV bags?|vials?|"
    r"ampoules?|ampuls?|ampules?|parenteral|an(?:a)?esthe(?:sia|tics?))\b|"
    r"(?:thuốc|đường|dung dịch|pha|bột) tiêm\b|tiêm (?:truyền|tĩnh mạch)|dịch truyền|truyền tĩnh mạch|đường tĩnh mạch|"
    r"gây mê|gây tê|hồi sức|nguy kịch|\bICU\b|critically ill", re.IGNORECASE)
_TRON_THUOC = re.compile(r"\bundeclared\b|\btainted with\b|"
                         r"un(?:approved|declared) (?:new )?drug|chất cấm|trộn (?:trái phép|tân dược)",
                         re.IGNORECASE)
_CO_CHUA = re.compile(r"\bproducts? contains? (.{3,120})", re.IGNORECASE)   # cách FDA ghi lý do cho hàng trộn thuốc
_THU_HOI = re.compile(r"\brecall(?:s|ed|ing)?\b|thu hồi|giả mạo|thuốc giả|không rõ nguồn gốc|counterfeit|falsified|"
                      r"quality defect", re.IGNORECASE)
_ATC = re.compile(r"\bATC: ?([A-Z]\d{2}[A-Z0-9]*)")
# Mã ATC của WHO (thư DHPC của EMA ghi sẵn): nhóm chỉ dùng tại cơ sở y tế.
_ATC_BENH_VIEN = ("B02", "B05", "B06", "J06", "L01", "L03", "N01", "V")
_ATC_NGOAI_TRU = ("A", "B01", "B03", "C", "D", "G", "H", "J01", "J02", "J04", "J05", "J07", "L02", "M", "N",
                  "P", "R", "S")      # L04 (ức chế miễn dịch) lẫn thuốc uống và thuốc truyền ⇒ để «chưa phân loại được»


@lru_cache(maxsize=1)
def danh_muc() -> Dict[str, Any]:
    """Danh mục nhận diện, đã biên dịch thành biểu thức. Tệp hỏng ⇒ NÉM lỗi (không lọc bằng danh mục rỗng)."""
    d = json.loads(TEP_DANH_MUC.read_text(encoding="utf-8"))
    hoat_chat = sorted({t for nhom in d["hoat_chat"].values() for t in nhom}, key=len, reverse=True)
    if len(hoat_chat) < 100 or not d["tiem_tai_nha"] or not d["benh_vien"]:
        raise ValueError(f"{TEP_DANH_MUC.name}: danh mục thiếu — không lọc được")

    def dau_tu(ds: Iterable[str]) -> "re.Pattern[str]":
        return re.compile(r"(?<!\w)(" + "|".join(re.escape(x) for x in ds) + r")", re.IGNORECASE)

    return {"hoat_chat": dau_tu(hoat_chat), "tiem_tai_nha": dau_tu(d["tiem_tai_nha"]),
            "benh_vien": dau_tu(d["benh_vien"]),
            "hau_to": re.compile(r"(?<!\w)(?!(?:" + "|".join(d["loai_tru_hau_to"]) + r")\b)(\w{2,}(?:"
                                 + "|".join(d["nhom_hau_to"]) + r"))e?s?\b", re.IGNORECASE)}


def phan_loai(tieu_de: str, tom_tat: str = "") -> Tuple[str, str]:
    """(nhóm, căn cứ bằng lời). Tiêu đề quyết trước; tóm tắt chỉ dùng khi tiêu đề chưa đủ căn cứ."""
    ten = unicodedata.normalize("NFC", tieu_de or "")
    than = unicodedata.normalize("NFC", tom_tat or "")
    chua = _CO_CHUA.search(ten)
    if _TRON_THUOC.search(ten) or (chua and _HOAT_CHAT_AN.search(chua.group(1))):
        return TRON_THUOC, "thực phẩm bổ sung trộn hoạt chất thuốc"
    for chu in (ten, f"{ten} {than}"):
        kq = _xet(chu)
        if kq:
            return kq
    return CHUA_RO, "không nhận ra tên thuốc hay dạng bào chế"


def _xet(chu: str) -> Optional[Tuple[str, str]]:
    dm = danh_muc()
    m = dm["tiem_tai_nha"].search(chu)
    if m:
        return NGOAI_TRU, m.group(1).lower()
    dang_nha, dang_vien = _DANG_NGOAI_TRU.search(chu), _DANG_BENH_VIEN.search(chu)
    if dang_nha:
        return NGOAI_TRU, dang_nha.group(0).lower()
    m = dm["benh_vien"].search(chu)
    if m or dang_vien:
        return BENH_VIEN, (m.group(1) if m else dang_vien.group(0)).lower()
    m = dm["hoat_chat"].search(chu) or dm["hau_to"].search(chu)
    if m:
        return NGOAI_TRU, m.group(1).lower()
    m = _ATC.search(chu)
    if m and m.group(1).startswith(_ATC_BENH_VIEN):
        return BENH_VIEN, f"nhóm ATC {m.group(1)[:3]}"
    if m and m.group(1).startswith(_ATC_NGOAI_TRU):
        return NGOAI_TRU, f"nhóm ATC {m.group(1)[:3]}"
    return None


def la_thu_hoi(tieu_de: str) -> bool:
    """True = thu hồi lô, lỗi chất lượng, hàng giả (việc của kho thuốc); False = cảnh báo đổi cách dùng thuốc."""
    return bool(_THU_HOI.search(tieu_de or ""))


def khoa_trung(tieu_de: str, url: Optional[str]) -> str:
    """Một thông báo đăng ở hai feed (MedWatch và danh sách thu hồi FDA) là MỘT mục."""
    ma = ma_thu_hoi(url)
    return f"fda:{ma}" if ma else "ten:" + re.sub(r"\W+", "", (tieu_de or "").lower())[:120]


# ─────────────────────────────── Cửa sổ kỳ và trạng thái nguồn ───────────────────────────────
CUA_SO_TOI_THIEU, CUA_SO_TOI_DA = 7, 45
_TEN_BAO_CAO = re.compile(r"^Drug_Safety_Weekly_(\d{8})\.md$")

CO_QUAN: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("FDA (Mỹ)", ("feed_fda_dsc", "feed_fda_medwatch", "feed_fda_recalls")),
    ("EMA (châu Âu)", ("feed_ema_dhpc",)),
    ("MHRA (Anh)", ("feed_mhra_dsu",)),
    ("Bộ Y tế VN (qua Trung tâm DI và ADR Quốc gia)", ("feed_cgd_vn",)),
)


def cua_so_ngay(thu_muc: Path, hom_nay: Optional[date] = None) -> int:
    """Số ngày nhìn lùi: phủ trọn ngày của báo cáo trước (lượt quét chạy SAU báo cáo đó trong cùng ngày không được rơi
    giữa hai kỳ), ít nhất 7, trần 45. Mục đã nêu ở báo cáo trước thì `da_bao_truoc` loại."""
    hom_nay = hom_nay or datetime.now(timezone.utc).date()
    truoc: List[date] = []
    for f in thu_muc.glob("Drug_Safety_Weekly_*.md"):
        m = _TEN_BAO_CAO.match(f.name)
        try:
            d = datetime.strptime(m.group(1), "%Y%m%d").date() if m else None
        except ValueError:
            d = None
        if d and d < hom_nay:
            truoc.append(d)
    if not truoc:
        return CUA_SO_TOI_DA
    return min(CUA_SO_TOI_DA, max(CUA_SO_TOI_THIEU, (hom_nay - max(truoc)).days + 1))


def da_bao_truoc(tep_tom_tat: Path, hom_nay: Optional[date] = None) -> Dict[str, str]:
    """{khoá mục: ngày đã báo} từ bản tóm tắt gần nhất, chỉ các báo cáo TRƯỚC hôm nay.

    Chạy lại trong ngày không mất mục. Tệp vắng/hỏng ⇒ {} (thà nêu lại còn hơn bỏ sót)."""
    ngay = (hom_nay or datetime.now(timezone.utc).date()).isoformat()
    try:
        d = json.loads(tep_tom_tat.read_text(encoding="utf-8")).get("da_bao")
    except (OSError, ValueError, AttributeError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, str) and v < ngay} if isinstance(d, dict) else {}


def trang_thai_nguon(nhat_ky: Iterable[Any]) -> List[Dict[str, Any]]:
    """Mỗi cơ quan: lần quét gần nhất của TỪNG nguồn trong kỳ. `nhat_ky` = các dòng SourceLog."""
    moi_nhat: Dict[str, Any] = {}
    for r in nhat_ky:
        cu = moi_nhat.get(r.source)
        if cu is None or r.run_at > cu.run_at:
            moi_nhat[r.source] = r
    out = []
    for ten, nguon in CO_QUAN:
        co = [moi_nhat[n] for n in nguon if n in moi_nhat]
        doc_duoc = [r for r in co if r.status in ("ok", "degraded")]
        hong = [n for n in nguon if n not in moi_nhat or moi_nhat[n].status not in ("ok", "degraded")]
        out.append({
            "co_quan": ten, "doc_duoc": bool(doc_duoc), "du": not hong, "hong": hong,
            "luc": max((r.run_at for r in doc_duoc), default=None),
            "loi": next((str(r.error_message or r.status) for r in co if r not in doc_duoc), None)
            if hong else None, "chua_quet": not co})
    return out


def moc_ky(so_ngay: int) -> datetime:
    """Mốc đầu kỳ, giờ UTC không múi (cùng kiểu `SourceLog.run_at` đọc ra từ SQLite)."""
    return (datetime.now(timezone.utc) - timedelta(days=so_ngay)).replace(tzinfo=None)
