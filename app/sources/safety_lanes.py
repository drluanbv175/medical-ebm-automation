"""LANE an toàn thuốc: nối thẳng dữ liệu CÓ CẤU TRÚC của cơ quan quản lý, miễn phí, không khoá (22/12/2026).

Vì sao có — ba lỗ hổng đo được 22/12/2026:
  1. EMA không được quét ở đâu cả: kho nguồn ghi «EMA + MHRA» nhưng engine chỉ có feed của MHRA.
  2. RSS thu hồi của FDA chỉ giữ 20 mục (≈ 3 tuần) trong khi engine chạy MỖI THÁNG ⇒ sót: hai thu hồi thuốc ngày
     20/11/2026 (Breckenridge — nghi lẫn kim loại; Greenwich Rx — nghi không vô khuẩn) không vào kho.
  3. RSS không mang loại sản phẩm nên hệ phải đoán bằng từ khoá: 52/96 mục FDA đang mang nhãn «An toàn thuốc» là
     thực phẩm, thiết bị, mỹ phẩm hoặc đồ thú y theo chính nhãn «Product Type» của FDA.

  * `bang_thu_hoi_fda`: tệp JSON của chính trang thu hồi FDA — MỘT lượt tải cho toàn bộ danh sách, có loại sản phẩm và
    lý do. robots.txt của www.fda.gov đòi cách 30 giây/lượt ⇒ KHÔNG đọc từng trang chi tiết.
  * `fda_dsc_lane`: trang «Drug Safety Communications» (hộp cảnh báo mới, đổi nhãn) — 1 GET, đủ nhiều năm.
  * `ema_dhpc_lane`: báo cáo JSON công khai của EMA về thư gửi nhân viên y tế (DHPC) — 1 GET, đủ nhiều năm.
  * `cgd_vn_lane`: Trung tâm DI&ADR Quốc gia (canhgiacduoc.org.vn) — nơi đăng lại thông báo thu hồi, cảnh báo của Cục
    Quản lý Dược, Bộ Y tế và điểm tin cảnh giác dược; robots.txt cho phép, 2–6 GET. Trang dav.gov.vn không mở được khi
    VPN bật (đo 22/12/2026: hết giờ kết nối) nên đây là đường tới cảnh báo thuốc của Việt Nam.

Lỗi mạng ⇒ log + trả rỗng (HttpClient đã đếm lỗi ⇒ nguồn hiện «error»). SAI KHUÔN (tải được mà không đọc ra) ⇒ NÉM
ValueError: trả rỗng im lặng thì một nguồn an toàn hỏng sẽ hiện «ok, 0 cảnh báo» — xanh giả. KHÔNG BAO GIỜ bịa.
Đây là lane PHÁT HIỆN: cảnh báo vẫn do bác sĩ đọc và quyết.
"""
from __future__ import annotations

import html as html_lib
import re
import threading
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from app.sources.guideline_lanes import sach_van_ban
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

FDA_GOC = "https://www.fda.gov"
FDA_BANG_THU_HOI = f"{FDA_GOC}/datatables-json/recalls-market-withdrawals.json"
FDA_DSC = f"{FDA_GOC}/drugs/drug-safety-and-availability/drug-safety-communications"
EMA_DHPC = "https://www.ema.europa.eu/en/documents/report/dhpc-output-json-report_en.json"

CGD_GOC = "https://canhgiacduoc.org.vn"
CGD_DIEM_TIN = f"{CGD_GOC}/CanhGiacDuoc/DiemTinCGD.aspx"          # điểm tin cảnh giác dược
CGD_TIN_TRONG_NUOC = f"{CGD_GOC}/Thongtinthuoc/ThongTinYDuoc.aspx"  # thông báo của Cục Quản lý Dược (tiền tố «DAV:»)

CUA_SO_THU_HOI = 45       # ngày: không có since_date thì nhìn lùi từng này (khớp RSSFeedClient._CUA_SO_NGAY)
DANG_MUON_TOI_DA = 60     # ngày: thu hồi được FDA đăng/sửa SAU mốc nhưng mang ngày cũ hơn mốc không quá từng này
TIEN_TO_BANG = "FDA recall — "      # tiêu đề DỰNG từ bảng; pipeline dựa vào đây để không ghi đè tiêu đề thông cáo gốc
_DUONG_THU_HOI = "/safety/recalls-market-withdrawals-safety-alerts/"
_KHOA_TAI_BANG = threading.Lock()   # hai feed FDA chạy song song: feed sau chờ rồi đọc cache, không tải lần hai


def _iso(chuoi: object, khuon: str) -> Optional[str]:
    try:
        return datetime.strptime(str(chuoi or "").strip(), khuon).date().isoformat()
    except ValueError:
        return None


def _van_ban(v: object) -> str:
    return sach_van_ban(html_lib.unescape(str(v or "")))


def ma_thu_hoi(url: object) -> Optional[str]:
    """Đoạn cuối của đường dẫn thu hồi FDA — khoá khớp giữa RSS (http://) và bảng JSON; URL khác ⇒ None."""
    s = str(url or "")
    if _DUONG_THU_HOI not in s:
        return None
    return s.split(_DUONG_THU_HOI, 1)[1].split("?")[0].split("#")[0].strip("/").lower() or None


# ─────────────────────────────── Loại sản phẩm theo FDA ───────────────────────────────
# Hoạt chất THUỐC không khai trong thực phẩm/thực phẩm bổ sung: với bác sĩ đó là vấn đề an toàn thuốc (sildenafil gặp
# nitrat, DMAA gây tăng huyết áp…) nên thắng mọi nhãn loại sản phẩm, trừ đồ thú y.
_HOAT_CHAT_AN = re.compile(
    r"\w*(?:sildenafil|tadalafil|vardenafil)|dapoxetine|flibanserin|yohimbine|sibutramine|phenolphthalein|"
    r"dimethylamylamine|\bdmaa\b|\bdmha\b|dinitrophenol|\bdnp\b|fluoxetine|diclofenac|dexamethasone|meloxicam|"
    r"ibuprofen|naproxen|acetaminophen|chlorpheniramine|mitragynine|kratom|tianeptine|\bsteroids?\b|"
    r"un(?:approved|declared) (?:new )?(?:prescription )?drug|drug ingredient", re.IGNORECASE)
# Thực phẩm bổ sung bị thu hồi THUẦN vì dị nguyên/vi sinh thực phẩm — cùng bản chất với thu hồi thực phẩm.
_LY_DO_THUC_PHAM = re.compile(
    r"undeclared (?:\w+[ ,]+){0,6}?(?:milk|eggs?|soy|peanuts?|wheat|sesame|sulfites?|(?:tree )?nuts?|"
    r"hazelnuts?|almonds?|fish|shellfish|shrimp|allergens?)\b|salmonella|listeria|e\. ?coli|escherichia", re.IGNORECASE)


def loai_tu_nhan_fda(loai_san_pham: object, ly_do: object = "") -> Optional[str]:
    """'thuoc' | 'thiet_bi' | 'thuc_pham' | 'thu_y' | 'my_pham' theo «Product Type» của FDA; None = không đủ căn cứ.

    KHÔNG CHẮC ⇒ None để nơi gọi giữ nguyên nguyên tắc cũ (không chắc thì coi là thuốc)."""
    loai = _van_ban(loai_san_pham).lower()
    if not loai:
        return None
    co = {ten: ten in loai for ten in ("drugs", "biologics", "vaccines", "medical devices", "dietary supplements",
                                       "food & beverages", "cosmetics", "animal & veterinary")}
    thuoc_nguoi = co["drugs"] or co["biologics"] or co["vaccines"]
    san_pham_nguoi_khac = co["medical devices"] or co["dietary supplements"] or co["cosmetics"]
    if co["animal & veterinary"] and not san_pham_nguoi_khac:
        return "thu_y"        # gồm cả «Animal & Veterinary, Drugs» (thuốc thú y) và thức ăn chăn nuôi/thú cưng
    if thuoc_nguoi or _HOAT_CHAT_AN.search(_van_ban(ly_do)):
        return "thuoc"
    if co["medical devices"]:
        return "thiet_bi"
    if co["dietary supplements"]:
        return "thuc_pham" if _LY_DO_THUC_PHAM.search(_van_ban(ly_do)) else "thuoc"
    if co["food & beverages"]:
        return "thuc_pham"
    if co["cosmetics"]:
        return "my_pham"
    return None


# ─────────────────────────────── Bảng thu hồi của FDA ───────────────────────────────

def bang_thu_hoi_fda(http: Any) -> Dict[str, Dict[str, Any]]:
    """{mã thu hồi: mục} của TOÀN BỘ danh sách thu hồi FDA. Lỗi mạng/sai khuôn ⇒ NÉM lỗi (nơi gọi quyết định lùi)."""
    with _KHOA_TAI_BANG:
        du_lieu = http.get_json(FDA_BANG_THU_HOI)
    if not isinstance(du_lieu, list) or not du_lieu:
        raise ValueError("bảng thu hồi FDA sai khuôn (không phải danh sách có mục)")
    out: Dict[str, Dict[str, Any]] = {}
    for x in du_lieu:
        if not isinstance(x, dict):
            continue
        ma, ngay = ma_thu_hoi(x.get("path")), _iso(x.get("field_change_date_2"), "%m/%d/%Y")
        if not ma or not ngay:
            continue
        ly_do, nhom_ly_do = _van_ban(x.get("field_recall_reason_description")), _van_ban(x.get("field_recall_reason"))
        nhan_hang, san_pham = _van_ban(x.get("field_brand_name")), _van_ban(x.get("field_product_description"))
        cong_ty, loai = _van_ban(x.get("field_company_name")), _van_ban(x.get("field_regulated_product_field"))
        moc_sua = re.search(r'datetime="(\d{4}-\d{2}-\d{2})', str(x.get("changed") or ""))
        ten = " — ".join(p for p in (nhan_hang, san_pham) if p) or ma.replace("-", " ")
        out[ma] = {
            "ma": ma, "url": FDA_GOC + _DUONG_THU_HOI + ma, "date": ngay,
            "ngay_sua": moc_sua.group(1) if moc_sua else None, "loai_san_pham": loai, "ly_do": ly_do,
            "loai": loai_tu_nhan_fda(loai, f"{ly_do} {nhom_ly_do}"),
            "title": f"{TIEN_TO_BANG}{cong_ty + ': ' if cong_ty else ''}{ten[:200]}"
                     f"{' (' + (ly_do or nhom_ly_do)[:160] + ')' if ly_do or nhom_ly_do else ''}",
            "summary": f"{ly_do or nhom_ly_do}. Product: {ten}. Company: {cong_ty}. FDA product type: {loai}.",
        }
    if not out:
        raise ValueError("bảng thu hồi FDA sai khuôn (không đọc được mục nào)")
    return out


def thu_hoi_trong_cua_so(bang: Dict[str, Dict[str, Any]], since_date: Optional[str]) -> List[Dict[str, Any]]:
    """Mục từ mốc trở đi, mới trước. FDA đăng muộn ⇒ nhận thêm mục mang ngày cũ (≤ DANG_MUON_TOI_DA) mà sửa sau mốc."""
    tu = str(since_date)[:10] if since_date else (date.today() - timedelta(days=CUA_SO_THU_HOI)).isoformat()
    san = (date.fromisoformat(tu) - timedelta(days=DANG_MUON_TOI_DA)).isoformat()
    chon = [m for m in bang.values()
            if m["date"] >= tu or (m["date"] >= san and (m["ngay_sua"] or "") >= tu)]
    return sorted(chon, key=lambda m: (m["date"], m["ma"]), reverse=True)


# ─────────────────────────────── FDA Drug Safety Communications ───────────────────────────────
_RE_DSC = re.compile(r"<tr[^>]*>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)
_RE_HREF = re.compile(r'href="([^"]+)"', re.IGNORECASE)


def fda_dsc_lane(http: Any, max_results: int, since_date: Optional[str] = None,
                 so_ngay: int = 120) -> List[Dict[str, Any]]:
    """«Drug Safety Communications» của FDA: đổi nhãn, hộp cảnh báo, nguy cơ mới — vài thông báo mỗi quý."""
    try:
        trang = http.get_text(FDA_DSC)
    except Exception as exc:
        logger.warning("[fda_dsc_lane] lỗi tải %s, BỎ QUA (KHÔNG bịa dữ liệu): %s", FDA_DSC, exc)
        return []
    tu, out, so_hang = _moc_lui(since_date, so_ngay), [], 0
    for o_ngay, o_ten in _RE_DSC.findall(trang or ""):
        ngay, lien_ket = _iso(_van_ban(o_ngay), "%m-%d-%Y"), _RE_HREF.search(o_ten)
        tieu_de = _van_ban(o_ten)
        if not ngay or not lien_ket or not tieu_de:
            continue
        so_hang += 1
        if ngay < tu:
            continue
        u = html_lib.unescape(lien_ket.group(1))
        out.append(_muc(tieu_de, u if u.startswith("http") else FDA_GOC + u, ngay, ""))
    if not so_hang:
        raise ValueError("trang Drug Safety Communications sai khuôn (tải được nhưng không đọc ra hàng nào)")
    return sorted(out, key=lambda m: str(m["date"]), reverse=True)[: max(1, int(max_results))]


# ─────────────────────────────── EMA — thư gửi nhân viên y tế (DHPC) ───────────────────────────────

def ema_dhpc_lane(http: Any, max_results: int, since_date: Optional[str] = None,
                  so_ngay: int = 180) -> List[Dict[str, Any]]:
    """Thư «Direct Healthcare Professional Communication» do EMA công bố (thuốc NGƯỜI).

    Ngày của mục = ngày EMA công bố thư; thiếu thì ngày phát thư. Lọc theo mốc MỚI NHẤT (công bố/cập nhật) vì EMA đăng
    muộn vài tuần so với ngày phát thư."""
    try:
        d = http.get_json(EMA_DHPC)
    except Exception as exc:
        logger.warning("[ema_dhpc_lane] lỗi tải %s, BỎ QUA (KHÔNG bịa dữ liệu): %s", EMA_DHPC, exc)
        return []
    ds = d.get("data") if isinstance(d, dict) else None
    if not isinstance(ds, list) or not ds:
        raise ValueError("báo cáo DHPC của EMA sai khuôn (không có danh sách data)")
    tu, out, doc_duoc = _moc_lui(since_date, so_ngay), [], 0
    for x in ds:
        if not isinstance(x, dict) or str(x.get("category") or "").strip().lower() == "veterinary":
            continue
        phat, dang, sua = (_iso(x.get(k), "%d/%m/%Y")
                           for k in ("dissemination_date", "first_published_date", "last_updated_date"))
        ten, url = _van_ban(x.get("name_of_medicine")), str(x.get("dhpc_url") or "").strip()
        ngay = dang or phat
        if not ten or not url or not ngay:
            continue
        doc_duoc += 1
        if max(ngay, sua or "") < tu:
            continue
        hoat_chat, loai = _van_ban(x.get("active_substances")), _van_ban(x.get("dhpc_type"))
        kem = " · ".join(f"{nhan}: {gt}" for nhan, gt in (
            ("Type", loai), ("Active substance", hoat_chat),
            ("Regulatory outcome", _van_ban(x.get("regulatory_outcome"))),
            ("ATC", _van_ban(x.get("atc_code_human"))), ("Therapeutic area", _van_ban(x.get("therapeutic_area_mesh"))),
            ("Letter sent", phat), ("Last updated", sua)) if gt)
        out.append(_muc(f"EMA DHPC — {ten}{' (' + hoat_chat[:120] + ')' if hoat_chat else ''}"
                        f"{': ' + loai if loai else ''}", url, ngay, kem))
    if not doc_duoc:
        raise ValueError("báo cáo DHPC của EMA sai khuôn (không đọc ra thư nào)")
    return sorted(out, key=lambda m: str(m["date"]), reverse=True)[: max(1, int(max_results))]


# ─────────────────────────────── Việt Nam — Trung tâm DI&ADR Quốc gia ───────────────────────────────
CGD_SO_TRANG = 3          # mỗi trang 5–6 tin; trang đầu đủ cho nhịp tuần, đọc thêm khi chưa phủ tới mốc
_RE_CGD_TIN = re.compile(
    r'<h[23]>\s*<a\b[^>]*\bhref="(?:https?://canhgiacduoc\.org\.vn)?(/(?:CanhGiacDuoc/DiemTin|Thongtinthuoc/TinYDuoc)'
    r'/\d+/[^"]+)"[^>]*>(.*?)</a>\s*</h[23]>\s*(?:<p>(.*?)</p>)?', re.IGNORECASE | re.DOTALL)
_RE_CGD_NGAY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_RE_CGD_NGAY_CHI_TIET = re.compile(r'class="content_date"[^>]*>\s*(?:<span[^>]*>)?\s*(\d{1,2})/(\d{1,2})/(\d{4})',
                                   re.IGNORECASE)
_RE_CGD_GIO = re.compile(r"^\s*\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{2}:\d{2}\s*(?:SA|CH|AM|PM)?\s*:?\s*", re.IGNORECASE)
# Mục «trong nước» còn đăng thư cảm ơn, thông báo dịch vụ: chỉ nhận tin về thu hồi/cảnh báo thuốc.
_RE_CGD_CANH_BAO = re.compile(r"^\s*DAV\b|thu hồi|cảnh báo|giả mạo|thuốc giả|đình chỉ|rút (?:số|giấy) đăng ký",
                              re.IGNORECASE)


def _tin_cgd(trang: str) -> List[Dict[str, Any]]:
    """Tin trên một trang danh sách; ngày = ngày đăng, thiếu thì ngày công văn trong tóm tắt, thiếu nữa ⇒ None."""
    out: List[Dict[str, Any]] = []
    for duong, ten, doan in _RE_CGD_TIN.findall(trang or ""):
        tieu_de, chu = _van_ban(ten), _van_ban(doan)
        if not tieu_de:
            continue
        ngay = None
        m = _RE_CGD_NGAY.search(chu)
        if m:
            ngay = _iso("/".join(m.groups()), "%d/%m/%Y")
        out.append(_muc(tieu_de, CGD_GOC + html_lib.unescape(duong), ngay, _RE_CGD_GIO.sub("", chu).strip(" .…")))
    return out


def _ngay_chi_tiet_cgd(http: Any, url: str) -> Optional[str]:
    """Ngày đăng ở trang chi tiết của một tin; không đọc được ⇒ None (tin vẫn được giữ, ghi «chưa rõ ngày»)."""
    try:
        m = _RE_CGD_NGAY_CHI_TIET.search(http.get_text(url) or "")
    except Exception as exc:
        logger.warning("[cgd_vn_lane] không đọc được ngày đăng của %s: %s", url, exc)
        return None
    return _iso("/".join(m.groups()), "%d/%m/%Y") if m else None


def cgd_vn_lane(http: Any, max_results: int, since_date: Optional[str] = None,
                so_ngay: int = 120) -> List[Dict[str, Any]]:
    """Thu hồi, cảnh báo thuốc của Cục Quản lý Dược và điểm tin cảnh giác dược, do Trung tâm DI&ADR Quốc gia đăng.

    Một trang danh sách lỗi mạng mà trang kia đọc được ⇒ vẫn trả phần đọc được (HttpClient đã đếm lỗi)."""
    tu, theo_url, so_trang_doc = _moc_lui(since_date, so_ngay), {}, 0
    for goc, trong_nuoc in ((CGD_TIN_TRONG_NUOC, True), (CGD_DIEM_TIN, False)):
        for trang in range(1, CGD_SO_TRANG + 1):
            try:
                html = http.get_text(goc, params={"page": trang} if trang > 1 else None)
            except Exception as exc:
                logger.warning("[cgd_vn_lane] lỗi tải %s trang %d (KHÔNG bịa dữ liệu): %s", goc, trang, exc)
                break
            tin = _tin_cgd(html)
            if trang == 1 and not tin:
                raise ValueError(f"{goc}: tải được nhưng không đọc ra tin nào — trang đổi khuôn")
            so_trang_doc += 1
            for t in tin:
                if trong_nuoc and not _RE_CGD_CANH_BAO.search(t["title"]):
                    continue
                if not t["date"]:            # tin nổi bật: danh sách không ghi ngày, trang chi tiết có
                    t["date"] = _ngay_chi_tiet_cgd(http, t["url"])
                if not t["date"] or t["date"] >= tu:
                    theo_url.setdefault(t["url"], t)
            co_ngay = [t["date"] for t in tin if t["date"]]
            if not co_ngay or min(co_ngay) < tu:
                break
    if not so_trang_doc:
        return []
    return sorted(theo_url.values(), key=lambda m: str(m["date"] or ""), reverse=True)[: max(1, int(max_results))]


def _moc_lui(since_date: Optional[str], so_ngay: int) -> str:
    """Mốc lọc = SỚM HƠN giữa `since_date` và `so_ngay` ngày trước (danh sách ít mục, đăng muộn; khử trùng lo lặp)."""
    lui = (date.today() - timedelta(days=so_ngay)).isoformat()
    return min(str(since_date)[:10], lui) if since_date else lui


def _muc(tieu_de: str, url: str, ngay: Optional[str], tom_tat: str) -> Dict[str, Any]:
    return {"title": tieu_de, "url": url, "date": ngay, "summary": tom_tat, "doi": None, "pmid": None,
            "guideline": False}
