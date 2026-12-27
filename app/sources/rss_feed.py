"""Connector RSS/Atom tổng quát cho feed an toàn thuốc & guideline chính thống.

Parse cả RSS 2.0 (<item>) và Atom (<entry>) bằng thư viện chuẩn (không thêm dependency).
Áp dụng lọc theo since_date (chỉ mục MỚI). Fallback mock khi offline/USE_MOCK_SOURCES.

An toàn thuốc: gắn source_type='drug_safety', study_type='regulatory_alert', và đưa nội
dung vào safety_signal. Guideline: suy study_type từ tiêu đề (classify_meta).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional

from defusedxml.ElementTree import fromstring as _safe_fromstring  # chống XXE/billion-laughs

from app.config import settings
from app.sources._fixtures import MOCK_FEED_ITEMS
from app.sources.base import RawRecord, SourceClient
from app.sources.classify_meta import infer_study_type
from app.sources.feeds import FeedConfig
from app.sources.guideline_lanes import (
    CROSSREF_WORKS,
    EUROPEPMC,
    KCB_PHAC_DO,
    WHO_DON_API,
    WHO_HUB_API,
    WHO_IRIS_OAI,
    bao_bi_cat,
    bo_loc_crossref_moi_xuat_hien,
    byt_lvn_lane,
    crossref_title_lane,
    europepmc_lane,
    kcb_vn_lane,
    ngay_crossref,
    who_don_lane,
    who_hub_lane,
    who_iris_lane,
)
from app.sources.safety_lanes import (
    bang_thu_hoi_fda,
    cgd_vn_lane,
    ema_dhpc_lane,
    fda_dsc_lane,
    ma_thu_hoi,
    thu_hoi_trong_cua_so,
)
from app.utils.http import HttpClient
from app.utils.logging_config import get_logger
from app.utils.so_mu import doi_sup_html

logger = get_logger(__name__)


def _bo_the(chu: str) -> str:
    """Bỏ thẻ HTML/JATS trong tên bài, tóm tắt của Crossref; `<sup>` thành ký tự mũ («10⁹/L»)."""
    return re.sub(r"\s+", " ", re.sub(r"</?[A-Za-z!?][^>]*>", " ", doi_sup_html(chu))).strip()


# --------------------------------------------------------------------------
# Phân loại cảnh báo cơ quan quản lý — vá 13/08/2026
#
# VÌ SAO CÓ: feed `fda_recalls` là "FDA Recalls, Market Withdrawals & Safety
# Alerts" — nó trả TOÀN BỘ thu hồi của FDA: thực phẩm, thiết bị y tế và thuốc.
# Nhưng `_to_record()` gắn `clinical_area="An toàn thuốc"` cho CẢ FEED, nên báo
# cáo An toàn thuốc hằng tuần bị lấp đầy bởi thu hồi salsa, phô mai chay, ớt
# jalapeño, bột rau.
#
# Đo thật trên bản tin 13/08/2026: trong 40 mục "cảnh báo an toàn thuốc CHÍNH
# THỨC mới" chỉ có 8 mục liên quan thuốc; 22 là thực phẩm, 12 là thiết bị. Cảnh
# báo THẬT đáng đọc — "Domperidone: chống chỉ định mới ở u tuỷ thượng thận"
# (MHRA) — bị chôn giữa các vụ thu hồi thực phẩm.
#
# Đây đúng lớp lỗi đã ghi thành bài học trong dự án: nhiễu làm người ta quen bỏ
# qua, rồi bỏ sót cảnh báo thật.
#
# NGUYÊN TẮC AN TOÀN: khi KHÔNG CHẮC thì giữ là "thuoc". Bỏ sót một cảnh báo
# thuốc nguy hiểm hơn nhiều so với để lọt một mục nhiễu — nên bộ lọc này cố ý
# thiên về giữ lại, chỉ loại khi có dấu hiệu RÕ RÀNG là thực phẩm/thiết bị.
#
# Thiết bị và thực phẩm KHÔNG bị vứt bỏ: chúng vẫn được nạp và tra cứu được,
# chỉ tách khỏi báo cáo An toàn thuốc. Bơm insulin rò rỉ vẫn liên quan trực
# tiếp tới bệnh nhân đái tháo đường.
# --------------------------------------------------------------------------

NHAN_CANH_BAO = {
    "thuoc": "An toàn thuốc",
    "thiet_bi": "An toàn thiết bị y tế",
    "thuc_pham": "Thu hồi thực phẩm",
    # 22/12/2026: chỉ gắn khi chính FDA ghi loại sản phẩm (safety_lanes.loai_tu_nhan_fda), không đoán bằng từ khoá.
    "thu_y": "Sản phẩm thú y",
    "my_pham": "Thu hồi mỹ phẩm",
}

# Đường dẫn là tín hiệu ĐÁNG TIN NHẤT — FDA tách sẵn theo mục.
_URL_THIET_BI = re.compile(r"/medical-devices?/", re.I)
_URL_THUOC = re.compile(r"/drug-safety-update/|/drugs/|/vaccines", re.I)

# Chỉ những dấu hiệu RÕ RÀNG là thực phẩm. Cố ý KHÔNG bắt "recall" trần —
# thuốc cũng bị thu hồi (vd Gas-X softgels).
# SỬA 2026-09-05 (Workflow đối kháng đa-agent, vòng 20) — bỏ 4 từ khóa "produce"
# /"juice"/"beverage"/"frozen": chúng KHÔNG phải dấu hiệu RÕ RÀNG là thực phẩm
# như đúng nguyên tắc của bộ lọc này đòi hỏi — cả bốn đều là từ/thuật ngữ dùng
# thường xuyên trong chính văn phong cảnh báo AN TOÀN THUỐC: "produce" là ĐỘNG
# TỪ phổ biến ("can produce severe hypoglycaemia"), "juice" xuất hiện trong
# cảnh báo tương tác kinh điển "grapefruit juice" (statin/thuốc chẹn kênh
# canxi), "beverage" là từ chung cho "tránh đồ uống có cồn/caffein khi dùng
# thuốc X", "frozen" trùng thuật ngữ lâm sàng "frozen shoulder" (đông cứng
# khớp vai/viêm dính bao khớp — tác dụng phụ đã ghi nhận của một số thuốc).
# Xác nhận sống: phan_loai_canh_bao("FDA MedWatch: Insulin glargine dosing
# errors", url_thuoc, "Errors in dose selection can produce severe
# hypoglycaemia...") trả "thuc_pham" trước khi vá — cảnh báo hạ đường huyết
# do insulin bị dán nhãn "Thu hồi thực phẩm" và biến mất khỏi mục an toàn
# thuốc của báo cáo tuần. Các tín hiệu thực phẩm CÒN LẠI (listeria,
# salmonella, undeclared milk/egg..., salsa, cheese, jalapeno, ice cream...)
# đã đủ đặc hiệu để bắt các cảnh báo thu hồi thực phẩm thật — một bản tin thu
# hồi nước trái cây/đồ uống thật hầu như luôn kèm một trong các tín hiệu đó
# (vd "listeria", "undeclared allergen") nên không mất độ phủ thực chất.
_TP = re.compile(
    r"\b(undeclared (milk|egg|soy|peanut|wheat|allergen)|allergy alert|listeria|"
    r"salmonella|e\.? ?coli|salsa|guacamole|pico de gallo|cheese|cheddar|yogurt|"
    r"jalapeno|pepper[s]? because|green powder|seafood|shellfish|"
    r"ice cream|snack|cereal|infant formula|baby food|"
    # Thức ăn thú cưng và mỹ phẩm — FDA quản cả hai, nên chúng lọt vào feed
    # recalls chung. Phát hiện thêm khi rà bản tin 13/08 (Oma's Pride Woof
    # Complete = thức ăn chó; Schwarzkopf = thuốc nhuộm tóc).
    r"pet food|dog food|cat food|treats for (dogs|cats)|raw pet|kibble|"
    r"canine|feline|equine|veterinary|"
    r"shampoo|conditioner|hair (color|dye|care)|cosmetic|lotion|deodorant|"
    r"sunscreen|toothpaste|body wash)\b", re.I)

_TB = re.compile(
    r"\b(device|resuscitation system|anesthesia (delivery|kit)|breathing circuit|"
    r"ankle replacement|catheter|convenience kit|carestation|ventilator|"
    r"infusion (set|pump)|spinal tray|insulin pump|glucose monitor|pacemaker|"
    r"stent|implant|surgical|endoscope|dialysis machine)\b", re.I)


def phan_loai_canh_bao(tieu_de: str, url: str, tom_tat: str = "", loai_fda: Optional[str] = None) -> str:
    """Trả một khoá của NHAN_CANH_BAO cho một mục cảnh báo.

    Thứ tự: loại sản phẩm do chính FDA ghi (`loai_fda`, 22/12/2026) → đường dẫn → từ khoá tiêu đề → mặc định 'thuoc'.
    """
    if loai_fda in NHAN_CANH_BAO:
        return loai_fda
    if _URL_THUOC.search(url):
        return "thuoc"
    if _URL_THIET_BI.search(url):
        return "thiet_bi"
    van_ban = f"{tieu_de} {tom_tat[:400]}"
    if _TB.search(van_ban):
        return "thiet_bi"
    if _TP.search(van_ban):
        return "thuc_pham"
    return "thuoc"          # fail-safe: không chắc thì giữ trong nhóm thuốc


def so_muc_theo_cua_so(max_results: int, since_date: Optional[str]) -> int:
    """Trần số mục mỗi feed NỞ theo độ dài cửa sổ: `max_results` là trần cho MỘT TUẦN (22/12/2026).

    Trần 8 mục/feed đặt khi engine chạy hằng tuần. Đo lượt 21/12/2026 (cửa sổ 9–11 ngày): 22 feed (JAMA, NEJM, Lancet,
    Circulation, JACC…) đã chạm trần; từ khi chạy MỖI THÁNG thì ba phần tư cửa sổ bị cắt im lặng. Số lượt gọi mạng
    không đổi (vẫn một request mỗi feed). Trần cứng 100 = tối đa một trang Crossref."""
    try:
        so_ngay = (date.today() - date.fromisoformat(str(since_date)[:10])).days if since_date else 0
    except ValueError:
        so_ngay = 0
    return max(int(max_results), min(100, int(max_results) * max(1, -(-so_ngay // 7))))


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _find_text(el: ET.Element, *names: str) -> Optional[str]:
    for child in el:
        if _localname(child.tag) in names and (child.text or "").strip():
            return child.text.strip()
    return None


def _find_link(el: ET.Element) -> Optional[str]:
    # RSS: <link>text</link>; Atom: <link href="..."/>
    for child in el:
        if _localname(child.tag) == "link":
            if child.get("href"):
                return child.get("href")
            if (child.text or "").strip():
                return child.text.strip()
    return None


def _parse_date(raw: Optional[str]) -> Optional[str]:
    """Trả về YYYY-MM-DD từ RFC822 (RSS) hoặc ISO8601 (Atom)."""
    if not raw:
        return None
    raw = raw.strip()
    # Thử RFC822
    try:
        return parsedate_to_datetime(raw).date().isoformat()
    except (TypeError, ValueError, IndexError):
        pass
    # Thử ISO8601
    try:
        iso = raw.replace("Z", "+00:00")
        return datetime.fromisoformat(iso).date().isoformat()
    except ValueError:
        return None


class RSSFeedClient(SourceClient):
    """Một connector cho MỘT feed cụ thể (truyền FeedConfig vào)."""

    def __init__(self, feed: FeedConfig) -> None:
        super().__init__()
        self.feed = feed
        self.name = f"feed_{feed.id}"
        self.endpoint = feed.url
        # Nhật ký nguồn (SourceLog) phải ghi ĐÚNG nơi đã gọi, không phải URL RSS cũ không còn dùng.
        if feed.mode == "crossref" and feed.issn:
            self.endpoint = f"{CROSSREF_WORKS}?filter=issn:{feed.issn}"
        elif feed.mode == "crossref_title" and feed.issn:
            self.endpoint = f"{CROSSREF_WORKS}?filter=issn:{feed.issn.split('|')[0]}&query.title=…"
        elif feed.mode == "europepmc":
            self.endpoint = EUROPEPMC
        elif feed.mode == "who_iris":
            self.endpoint = WHO_IRIS_OAI
        elif feed.mode == "who_hub":
            self.endpoint = WHO_HUB_API
        elif feed.mode == "who_don":
            self.endpoint = WHO_DON_API
        elif feed.mode == "kcb_vn":
            self.endpoint = KCB_PHAC_DO
        # Một số CDN (vd FDA/Akamai) chặn User-Agent không giống trình duyệt -> 403.
        # Dùng UA giống trình duyệt để đọc RSS công khai hợp lệ.
        ua = ("Mozilla/5.0 (compatible; medical-ebm-automation/0.1; "
              "RSS reader; +https://example.org/bot)")
        dau = {"User-Agent": ua, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"}
        if feed.mode == "kcb_vn":
            dau["Connection"] = "close"     # mỗi lượt tải một kết nối mới — xem `KCB_SO_TRANG_TIN`
        self.http = HttpClient(default_headers=dau, cache_ttl=3600)
        # 22/12/2026: HttpClient RIÊNG cho bảng thu hồi FDA — lỗi của nguồn BỔ SUNG không được cộng vào bộ đếm lỗi của
        # feed chính (nếu không, RSS đọc tốt vẫn bị ghi «error»); lỗi ấy hiện qua `ghi_chu_suy_giam`. Xem `_bang_fda`.
        self._ua = ua
        self.http_bang: Optional[HttpClient] = None
        self.ghi_chu_suy_giam: Optional[str] = None

    def search(self, query: str = "", clinical_area: Optional[str] = None,
               max_results: int = 20, since_date: Optional[str] = None) -> List[RawRecord]:
        # Đặt lại mỗi lượt gọi — client dùng lại cho nhiều truy vấn (xem `_du_phong_openfda_thu_hoi`).
        self.du_phong_tra_loi_rong = None
        self.ghi_chu_suy_giam = None
        if self.use_mock:
            return self._mock(max_results)
        max_results = so_muc_theo_cua_so(max_results, since_date)
        if self.feed.mode == "crossref":
            return self._search_crossref(max_results, since_date)
        if self.feed.mode in ("crossref_title", "europepmc", "who_iris", "who_hub", "who_don", "kcb_vn", "byt_lvn",
                              "ema_dhpc", "fda_dsc", "cgd_vn"):
            return self._search_lane(max_results, since_date)
        n = max(int(max_results), int(self.feed.cap_results or 0))
        try:
            xml_text = self.http.get_text(self.feed.url, use_cache=True)
            self.save_raw(self.feed.id, xml_text)
            records = self._parse(xml_text, n, since_date)
        except Exception as exc:  # pragma: no cover - lỗi mạng thực tế
            logger.warning("[%s] lỗi đọc feed %s — BỎ QUA, KHÔNG bịa mock: %s",
                           self.name, self.feed.url, exc)
            if self.feed.id in self._DU_PHONG_OPENFDA:
                tu_bang = self._du_phong_bang_thu_hoi(n, since_date)
                return tu_bang if tu_bang is not None else self._du_phong_openfda_thu_hoi(max_results, since_date)
            return []
        return self._doi_chieu_bang_thu_hoi(records, n, since_date)

    # -- Bảng thu hồi có cấu trúc của FDA (22/12/2026, xem app/sources/safety_lanes.py) ---------
    # Hai việc: (1) loại sản phẩm do CHÍNH FDA ghi thay cho đoán bằng từ khoá — cho cả feed thu hồi lẫn MedWatch;
    # (2) riêng feed thu hồi: bù mục nằm trong cửa sổ mà RSS (chỉ 20 mục ≈ 3 tuần) đã đẩy ra.
    _FEED_DOI_CHIEU_BANG = {"fda_recalls", "fda_medwatch"}
    _VIA_BANG = "fda_bang_thu_hoi"

    def _bang_fda(self) -> Optional[Dict[str, Dict[str, Any]]]:
        """Bảng thu hồi, hoặc None kèm `ghi_chu_suy_giam`. `self.http` là bản tiêm để kiểm offline ⇒ dùng chính nó."""
        if not isinstance(self.http, HttpClient):
            http = self.http
        else:
            self.http_bang = self.http_bang or HttpClient(
                default_headers={"User-Agent": self._ua, "Accept": "application/json"}, cache_ttl=3600)
            http = self.http_bang
        try:
            return bang_thu_hoi_fda(http)
        except Exception as exc:
            logger.warning("[%s] không đọc được bảng thu hồi FDA — phân loại lùi về từ khoá, KHÔNG bù mục cũ: %s",
                           self.name, exc)
            self.ghi_chu_suy_giam = f"thieu_bang_thu_hoi_fda: {exc}"[:300]
            return None

    def _ban_ghi_tu_bang(self, m: Dict[str, Any]) -> RawRecord:
        rec = self._to_record(m["title"], m["url"], m["date"], m["summary"], loai_fda=m["loai"])
        rec.raw.update({"_via": self._VIA_BANG, "_loai_san_pham_fda": m["loai_san_pham"]})
        return rec

    def _du_phong_bang_thu_hoi(self, max_results: int, since_date: Optional[str]) -> Optional[List[RawRecord]]:
        """RSS bị chặn: lấy trọn cửa sổ từ bảng. None = bảng cũng không đọc được (nơi gọi lùi tiếp sang openFDA)."""
        bang = self._bang_fda()
        if bang is None:
            return None
        muc = thu_hoi_trong_cua_so(bang, since_date)
        if not muc:
            self.du_phong_tra_loi_rong = self._VIA_BANG
        bao_bi_cat(self.name, "bảng thu hồi FDA", len(muc), min(len(muc), max_results), since_date or "")
        return [self._ban_ghi_tu_bang(m) for m in muc[:max_results]]

    def _doi_chieu_bang_thu_hoi(self, records: List[RawRecord], max_results: int,
                                since_date: Optional[str]) -> List[RawRecord]:
        if self.feed.id not in self._FEED_DOI_CHIEU_BANG:
            return records
        theo_ma = {ma: r for r in records if (ma := ma_thu_hoi(r.url))}
        bu_muc_cu = self.feed.id == "fda_recalls"
        if not theo_ma and not bu_muc_cu:
            return records                       # MedWatch không có mục thu hồi nào ⇒ khỏi tải bảng
        bang = self._bang_fda()
        if bang is None:
            return records
        for ma, r in theo_ma.items():
            m = bang.get(ma)
            if not m:
                continue
            r.raw["_loai_san_pham_fda"] = m["loai_san_pham"]
            if m["loai"]:
                self._gan_loai(r, m["loai"])
        if bu_muc_cu:
            thieu = [m for m in thu_hoi_trong_cua_so(bang, since_date) if m["ma"] not in theo_ma]
            con_cho = max(0, max_results - len(records))
            if thieu:
                logger.info("[%s] bù %d thu hồi trong cửa sổ mà RSS không còn giữ", self.name, len(thieu))
                bao_bi_cat(self.name, "bảng thu hồi FDA", len(thieu), min(len(thieu), con_cho), since_date or "")
            records = records + [self._ban_ghi_tu_bang(m) for m in thieu[:con_cho]]
        return records

    @staticmethod
    def _gan_loai(rec: RawRecord, loai: str) -> None:
        rec.source_type = "drug_safety" if loai == "thuoc" else "safety_other"
        rec.clinical_area = NHAN_CANH_BAO[loai]
        rec.raw["_phan_loai"] = loai

    # -- Dự phòng openFDA cho feed thu hồi thuốc của FDA (25/09/2026) ------------------------
    # Trang www.fda.gov chặn truy cập tự động CHẬP CHỜN (đo 24–25/09: cùng feed lúc 401 lúc 200).
    # Không giả dạng trình duyệt để lách (luật dự án) — thay vào đó dùng API CHÍNH THỨC tương đương
    # của FDA: openFDA `drug/enforcement` (thu hồi thuốc, cùng dữ liệu Enforcement Report). Chỉ áp cho
    # `fda_recalls`; MedWatch không có API tương đương nên lỗi vẫn là lỗi (ingestion ghi «error»).
    # Bản ghi dự phòng mang raw["_via"]="openfda_enforcement" để người đọc biết đường đi.
    _DU_PHONG_OPENFDA = {"fda_recalls"}
    _OPENFDA_ENFORCEMENT = "https://api.fda.gov/drug/enforcement.json"
    # Dự phòng TRẢ LỜI HỢP LỆ nhưng rỗng (20/10/2026): openFDA trả 404 + {"error":{"code":"NOT_FOUND"}} khi cửa sổ
    # ngày không có bản ghi nào — đo thật: cửa sổ từ 10/10/2026 ⇒ 404 «No matches found!», báo cáo mới nhất 07/10/2026
    # (FDA công bố Enforcement Report theo tuần). Trước đây nhánh này bị ghi «error» ⇒ feed_fda_recalls «unavailable» ⇒
    # nguồn an toàn BẮT BUỘC suy giảm ⇒ lượt tuần 19/10 PARTIAL ⇒ cầu nối Hub bị chặn oan. Nay `_fetch` đọc cờ này: dự
    # phòng chính thức đã phục vụ (0 mục), ghi chú `FEED_FDA_RECALLS_SERVED_BY_OFFICIAL_FALLBACK`. Lỗi khác vẫn là lỗi.
    du_phong_tra_loi_rong: Optional[str] = None

    def _du_phong_openfda_thu_hoi(self, max_results: int, since_date: Optional[str]) -> List[RawRecord]:
        from app.sources.openfda import get_json_openfda, la_404_khong_khop
        tu = (since_date or (date.today() - timedelta(days=self._CUA_SO_NGAY)).isoformat()).replace("-", "")
        params = {"search": f"report_date:[{tu} TO 99991231]", "sort": "report_date:desc",
                  "limit": max(1, min(int(max_results), 100))}
        try:
            data = get_json_openfda(self.http, self._OPENFDA_ENFORCEMENT, params)
        except Exception as exc:  # lỗi mạng thực tế — trừ «0 kết quả» hợp lệ của openFDA
            if la_404_khong_khop(exc):
                self.du_phong_tra_loi_rong = "openfda_enforcement"
                logger.info("[%s] RSS FDA bị chặn — openFDA enforcement trả lời: 0 thu hồi trong cửa sổ từ %s "
                            "(404 NOT_FOUND, không phải lỗi).", self.name, tu)
                return []
            logger.warning("[%s] dự phòng openFDA enforcement cũng lỗi — KHÔNG bịa: %s", self.name, exc)
            return []
        out: List[RawRecord] = []
        for it in (data or {}).get("results") or []:
            if not isinstance(it, dict):
                continue
            ly_do = str(it.get("reason_for_recall") or "").strip()
            san_pham = str(it.get("product_description") or "").strip()
            if not (ly_do or san_pham):
                continue
            ngay = str(it.get("report_date") or "")
            ngay = f"{ngay[:4]}-{ngay[4:6]}-{ngay[6:8]}" if len(ngay) == 8 and ngay.isdigit() else None
            tieu_de = f"Drug recall ({it.get('classification') or 'unclassified'}): {san_pham[:160]}"
            rec = self._to_record(tieu_de, None, ngay, f"{ly_do} — {san_pham}".strip(" —"))
            rec.api_endpoint = self._OPENFDA_ENFORCEMENT
            rec.raw["_via"] = "openfda_enforcement"
            rec.raw["recall_number"] = it.get("recall_number")
            out.append(rec)
        logger.warning("[%s] RSS FDA bị chặn — lấy %d mục thu hồi từ openFDA enforcement (API chính thức)",
                       self.name, len(out))
        return out

    # -- Chế độ Crossref (RSS của nhà xuất bản không đọc được) ------------------------------
    _CROSSREF_WORKS = "https://api.crossref.org/works"
    _CUA_SO_NGAY = 45   # không có since_date thì lấy bài của 45 ngày gần nhất

    def _search_crossref(self, max_results: int, since_date: Optional[str]) -> List[RawRecord]:
        """Bài MỚI XUẤT HIỆN của tạp chí `feed.issn` qua Crossref (không khoá). Lỗi ⇒ log + [] (KHÔNG bịa mock).

        Mốc và thứ tự đều theo ngày Crossref nhận DOI lần đầu (`created`), KHÔNG theo ngày công bố — lý do và số đo
        30/09/2026 ở `guideline_lanes.bo_loc_crossref_moi_xuat_hien`. Sắp theo `created` giảm dần để N chỗ của lượt
        thuộc về bài vừa xuất hiện, không thuộc về bài mang ngày số phát hành xa nhất trong tương lai."""
        issn = (self.feed.issn or "").strip()
        if not issn:
            logger.warning("[%s] feed mode=crossref nhưng thiếu ISSN — BỎ QUA", self.name)
            return []
        bo_loc_moi = bo_loc_crossref_moi_xuat_hien(since_date, self._CUA_SO_NGAY)
        params = {
            "filter": ",".join([f"issn:{issn}", *bo_loc_moi, "type:journal-article"]),
            "sort": "created", "order": "desc", "rows": max(1, min(int(max_results), 100)),
            "select": "DOI,title,issued,published-online,published-print,created,URL,abstract",
        }
        email = getattr(settings, "openalex_email", "") or getattr(settings, "ncbi_email", "")
        if email:
            params["mailto"] = email   # polite pool của Crossref
        try:
            data = self.http.get_json(self._CROSSREF_WORKS, params=params)
            items = (data.get("message") or {}).get("items") or []
        except Exception as exc:  # pragma: no cover - lỗi mạng thực tế
            logger.warning("[%s] lỗi lấy Crossref ISSN %s — BỎ QUA, KHÔNG bịa mock: %s", self.name, issn, exc)
            return []
        bao_bi_cat(self.name, f"ISSN {issn}", (data.get("message") or {}).get("total-results"), len(items),
                   bo_loc_moi[0].split(":", 1)[1])
        out: List[RawRecord] = []
        for it in items:
            if not isinstance(it, dict):
                continue
            tieu_de = _bo_the(str((it.get("title") or [""])[0] or ""))
            if not tieu_de:
                continue
            ngay = self._ngay_crossref(it)
            tom_tat = _bo_the(str(it.get("abstract") or ""))
            doi = str(it.get("DOI") or "").strip().lower() or None
            rec = self._to_record(tieu_de, str(it.get("URL") or "") or None, ngay or None, tom_tat)
            rec.doi = doi
            rec.api_endpoint = f"{self._CROSSREF_WORKS}?filter=issn:{issn}"
            rec.raw["_via"] = "crossref_issn"
            out.append(rec)
        logger.info("[%s] %d bài từ Crossref (ISSN %s, %s)", self.name, len(out), issn, self.feed.org)
        return out

    @staticmethod
    def _ngay_crossref(it: dict) -> Optional[str]:
        """Uỷ quyền cho `guideline_lanes.ngay_crossref` (ngày tương lai của số phát hành: dùng `created`)."""
        return ngay_crossref(it)

    # -- LANE guideline (Europe PMC, WHO IRIS, kcb.vn, Crossref theo tiêu đề): xem app/sources/guideline_lanes.py --
    def _search_lane(self, max_results: int, since_date: Optional[str]) -> List[RawRecord]:
        f = self.feed
        n = max(int(max_results), int(f.cap_results or 0))
        email = getattr(settings, "openalex_email", "") or getattr(settings, "ncbi_email", "")
        if f.mode == "europepmc":
            muc = europepmc_lane(self.http, f.epmc_query or "", n, since_date, guideline=f.is_guideline,
                                 so_ngay=f.window_days or 60)
        elif f.mode == "who_iris":
            muc = who_iris_lane(self.http, n, since_date, oai_set=f.oai_set or "com_10665_8",
                                so_ngay=f.window_days or 60)
        elif f.mode == "who_hub":
            muc = who_hub_lane(self.http, n, since_date, so_ngay=f.window_days or 60)
        elif f.mode == "who_don":
            muc = who_don_lane(self.http, n, since_date, so_ngay=f.window_days or 60)
        elif f.mode in ("kcb_vn", "byt_lvn"):
            ghi_chu: List[str] = []
            muc = (kcb_vn_lane(self.http, n, since_date, ghi_chu=ghi_chu) if f.mode == "kcb_vn" else
                   byt_lvn_lane(self.http, n, since_date, so_ngay=f.window_days or 120, ghi_chu=ghi_chu))
            self.ghi_chu_suy_giam = " · ".join(ghi_chu)[:300] or None
        elif f.mode == "ema_dhpc":
            muc = ema_dhpc_lane(self.http, n, since_date, so_ngay=f.window_days or 180)
        elif f.mode == "fda_dsc":
            muc = fda_dsc_lane(self.http, n, since_date, so_ngay=f.window_days or 120)
        elif f.mode == "cgd_vn":
            muc = cgd_vn_lane(self.http, n, since_date, so_ngay=f.window_days or 120)
        else:
            muc = crossref_title_lane(self.http, (f.issn or "").split("|"), f.title_query or "", f.title_regex, n,
                                      since_date, so_ngay=f.window_days or 365, mailto=email)
        out: List[RawRecord] = []
        for m in muc:
            rec = self._to_record(m["title"], m.get("url"), m.get("date"), m.get("summary") or "")
            rec.doi = m.get("doi")
            rec.pmid = m.get("pmid")
            rec.api_endpoint = self.endpoint
            rec.raw["_via"] = f.mode
            if m.get("guideline") and f.kind == "guideline" and (f.is_guideline
                                                                  or f.mode in ("who_iris", "who_hub", "kcb_vn",
                                                                                "byt_lvn")):
                rec.study_type, rec.source_type = "guideline", "guideline"
            out.append(rec)
        logger.info("[%s] %d mục từ lane %s (%s)", self.name, len(out), f.mode, f.org)
        return out

    # -- Parse -----------------------------------------------------------
    def _parse(self, xml_text: str, max_results: int,
               since_date: Optional[str]) -> List[RawRecord]:
        try:
            root = _safe_fromstring(xml_text)
        except (ET.ParseError, ValueError) as exc:
            logger.warning("[%s] parse XML lỗi/không an toàn: %s", self.name, exc)
            return []
        # Thu thập cả <item> (RSS) và <entry> (Atom)
        entries = [e for e in root.iter() if _localname(e.tag) in ("item", "entry")]
        out: List[RawRecord] = []
        for e in entries:
            title = _find_text(e, "title") or ""
            link = _find_link(e)
            date_raw = _find_text(e, "pubDate", "published", "updated", "date")
            pub_date = _parse_date(date_raw)
            summary = _find_text(e, "description", "summary", "content") or ""

            # Lọc theo since_date (chỉ mục mới)
            if since_date and pub_date and pub_date < since_date:
                continue

            out.append(self._to_record(title, link, pub_date, summary))
        bao_bi_cat(self.name, self.feed.url, len(out), min(len(out), max_results), since_date or "")
        out = out[:max_results]
        logger.info("[%s] %d mục từ feed %s", self.name, len(out), self.feed.org)
        return out

    def _to_record(self, title: str, url: Optional[str], pub_date: Optional[str],
                   summary: str, loai_fda: Optional[str] = None) -> RawRecord:
        if self.feed.kind == "drug_safety":
            # Phân loại TỪNG MỤC, không gắn nhãn cả feed (vá 13/08/2026). Lane DHPC/DSC/DI&ADR chỉ có thuốc người.
            loai = ("thuoc" if self.feed.mode in ("ema_dhpc", "fda_dsc", "cgd_vn")
                    else phan_loai_canh_bao(title, url or "", summary, loai_fda))
            return RawRecord(
                source=self.name,
                source_type="drug_safety" if loai == "thuoc" else "safety_other",
                title=title,
                journal_or_organization=self.feed.org, publication_date=pub_date,
                url=url, document_type="regulatory safety communication",
                study_type="regulatory_alert", clinical_area=NHAN_CANH_BAO[loai],
                safety_signal=(summary[:300] or title),
                abstract=summary or None,
                raw={"_feed": self.feed.id, "_org": self.feed.org,
                     "_phan_loai": loai},
                ingest_query=f"feed:{self.feed.id}", api_endpoint=self.feed.url,
            )
        # guideline / nguồn chất lượng cao
        study_type = infer_study_type(title, None, self.feed.org) or None
        return RawRecord(
            source=self.name,
            source_type="guideline" if study_type == "guideline" else "article",
            title=title, journal_or_organization=self.feed.org,
            publication_date=pub_date, url=url, abstract=summary or None,
            document_type="feed item", study_type=study_type,
            clinical_area=self.feed.clinical_area,
            raw={"_feed": self.feed.id, "_org": self.feed.org},
            ingest_query=f"feed:{self.feed.id}", api_endpoint=self.feed.url,
        )

    def _mock(self, max_results: int) -> List[RawRecord]:
        pool = [m for m in MOCK_FEED_ITEMS if m.get("_kind") == self.feed.kind]
        out: List[RawRecord] = []
        for m in pool[:max_results]:
            out.append(self._to_record(m["title"], m.get("url"),
                                       m.get("publication_date"), m.get("summary", "")))
            out[-1].journal_or_organization = m.get("org", self.feed.org)
            # Vá 26/09/2026 (synthesis #6): gắn cờ truy vết mock như _fixtures.py đang làm —
            # trước đây thiếu nên mục mock của feed (vd «FDA MedWatch: Updated warning…» bịa)
            # vào DB với is_mock=0, lọt bản tin/email như cảnh báo cơ quan quản lý THẬT.
            out[-1].raw = {**(out[-1].raw or {}), "_mock": True}
        return out


def get_feed_clients(drug_safety: bool, guideline: bool) -> List["RSSFeedClient"]:
    from app.sources.feeds import DRUG_SAFETY_FEEDS, GUIDELINE_FEEDS
    clients: List[RSSFeedClient] = []
    if drug_safety:
        clients += [RSSFeedClient(f) for f in DRUG_SAFETY_FEEDS]
    if guideline:
        clients += [RSSFeedClient(f) for f in GUIDELINE_FEEDS]
    return clients
