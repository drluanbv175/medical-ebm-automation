"""Hồi quy 22/12/2026 — an toàn thuốc: EMA chưa từng được quét, RSS FDA 20 mục làm sót theo nhịp tháng, và loại sản phẩm
đoán bằng từ khoá (52/96 mục FDA mang nhãn «An toàn thuốc» không phải thuốc). OFFLINE — mọi phản hồi là bản giả.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.config import settings  # noqa: E402
from app.reports.alert_digest import loai_canh_bao_ngoai_thuoc  # noqa: E402
from app.services.ingestion import _SAFETY_FEEDS, _fetch, summarize_source_health  # noqa: E402
from app.sources import safety_lanes as SL  # noqa: E402
from app.sources.feeds import DRUG_SAFETY_FEEDS, GUIDELINE_FEEDS  # noqa: E402
from app.sources.rss_feed import (  # noqa: E402
    NHAN_CANH_BAO,
    RSSFeedClient,
    get_feed_clients,
    so_muc_theo_cua_so,
)

GOC = "/safety/recalls-market-withdrawals-safety-alerts/"


def _ngay(truoc: int) -> str:
    return (date.today() - timedelta(days=truoc)).isoformat()


def _my(iso: str) -> str:
    n, t, d = iso.split("-")
    return f"{t}/{d}/{n}"


def _hang(ma, loai, ly_do="", ngay=None, sua=None, hang="Nhãn X", nhom=""):
    ngay = ngay or _ngay(5)
    return {"path": GOC + ma, "field_change_date_2": _my(ngay), "field_brand_name": f'<a href="{GOC}{ma}">{hang}</a>',
            "field_product_description": "Sản phẩm", "field_recall_reason_description": ly_do,
            "field_recall_reason": nhom, "field_company_name": "Công ty A", "field_regulated_product_field": loai,
            "changed": f'<time datetime="{sua or ngay}T10:00:00-05:00">x</time>'}


def _rss(*muc):
    than = "".join(f"<item><title>{t}</title><link>http://www.fda.gov{u}</link><description>{m}</description>"
                   f"<pubDate>{n}</pubDate></item>" for t, u, m, n in muc)
    return f"<rss><channel>{than}</channel></rss>"


class _Http:
    """Bản giả: `get_text` cho RSS/trang, `get_json` cho bảng thu hồi/openFDA/EMA; phần tử là Exception thì ném."""

    def __init__(self, text="", bang=None, khac=None):
        self.text, self.bang, self.khac, self.goi = text, bang, khac, []

    def _tra(self, v):
        if isinstance(v, Exception):
            raise v
        return v

    def get_text(self, url, **k):
        self.goi.append(url)
        return self._tra(self.text)

    def get_json(self, url, params=None, **k):
        self.goi.append(url)
        return self._tra(self.bang if url == SL.FDA_BANG_THU_HOI else self.khac)


@pytest.fixture(autouse=True)
def _khong_khoa(monkeypatch):
    monkeypatch.setattr(settings, "openfda_api_key", "")


def _client(fid, http, monkeypatch):
    c = RSSFeedClient(next(f for f in DRUG_SAFETY_FEEDS if f.id == fid))
    monkeypatch.setattr(c, "use_mock", False)
    monkeypatch.setattr(c, "save_raw", lambda *a, **k: None)
    c.http = http
    return c


# ───────────────────────────── loại sản phẩm do FDA ghi ─────────────────────────────

@pytest.mark.parametrize("loai, ly_do, mong", [
    ("Drugs", "Potential lack of sterility assurance", "thuoc"),
    ("Biologics", "", "thuoc"),
    ("Medical Devices", "Defect", "thiet_bi"),
    ("Food &amp; Beverages, Allergens", "Undeclared milk", "thuc_pham"),
    ("Food &amp; Beverages", "Contains undeclared sildenafil", "thuoc"),            # cà phê/mật ong trộn thuốc
    ("Dietary Supplements", "Undeclared DMAA (1,4-dimethylamylamine)", "thuoc"),
    ("Dietary Supplements", "Undeclared Chloropretadalafil", "thuoc"),
    ("Dietary Supplements", "Products contain yellow oleander", "thuoc"),           # không chắc ⇒ giữ ở thuốc
    ("Dietary Supplements", "Contain undeclared milk.", "thuc_pham"),
    ("Dietary Supplements", "Undeclared egg, hazelnut and soy", "thuc_pham"),
    ("Dietary Supplements, Drugs", "Tainted with Sildenafil and Acetaminophen", "thuoc"),
    ("Animal &amp; Veterinary, Drugs", "Particulate matter", "thu_y"),
    ("Animal &amp; Veterinary, Food &amp; Beverages", "Salmonella", "thu_y"),
    ("Animal &amp; Veterinary, Cosmetics, Dietary Supplements, Drugs, Food &amp; Beverages", "", "thuoc"),
    ("Cosmetics", "Microbial contamination", "my_pham"),
    ("", "Vials incorrectly labeled", None),
    ("Tobacco Products", "", None),
])
def test_loai_tu_nhan_fda(loai, ly_do, mong):
    assert SL.loai_tu_nhan_fda(loai, ly_do) == mong


def test_nhan_fda_thang_tu_khoa_va_khong_co_nhan_thi_van_giu_thuoc(monkeypatch):
    """Tiêu đề không có từ khoá thực phẩm nào ⇒ trước đây thành «An toàn thuốc»; mục vắng ở bảng ⇒ vẫn là thuốc."""
    ngay = "Sat, 19 Dec 2026 00:00:00 EST"
    rss = _rss(("Công ty B Recalls 16-ounce Spring Mix", GOC + "b-spring-mix", "Possible Health Risk", ngay),
               ("Công ty C Issues Voluntary Recall", GOC + "c-khong-co-trong-bang", "Out of caution", ngay))
    c = _client("fda_recalls", _Http(rss, [_hang("b-spring-mix", "Food &amp; Beverages", "Listeria")]), monkeypatch)
    theo = {r.url.rsplit("/", 1)[-1]: r for r in c.search(max_results=8)}
    b, x = theo["b-spring-mix"], theo["c-khong-co-trong-bang"]
    assert (b.clinical_area, b.source_type, b.raw["_phan_loai"]) == ("Thu hồi thực phẩm", "safety_other", "thuc_pham")
    assert b.raw["_loai_san_pham_fda"] == "Food & Beverages"
    assert (x.clinical_area, x.source_type) == ("An toàn thuốc", "drug_safety")


def test_medwatch_cung_dung_nhan_fda_va_khong_tai_bang_khi_khong_can(monkeypatch):
    ngay = "Mon, 21 Dec 2026 00:00:00 EST"
    http = _Http(_rss(("Recall X", GOC + "x", "", ngay)), [_hang("x", "Cosmetics"), _hang("cu", "Drugs")])
    c = _client("fda_medwatch", http, monkeypatch)
    ket = c.search(max_results=8)
    assert [r.clinical_area for r in ket] == [NHAN_CANH_BAO["my_pham"]]          # không bù mục cũ vào MedWatch
    c2 = _client("fda_medwatch", _Http(_rss(("Alert Y", "/medical-devices/y", "", ngay)), []), monkeypatch)
    assert len(c2.search(max_results=8)) == 1 and c2.http.goi == [c2.feed.url]


@pytest.mark.parametrize("khoa", ["thiet_bi", "thuc_pham", "thu_y", "my_pham"])
def test_ban_tin_tach_moi_nhan_ngoai_thuoc(khoa):
    muc = type("M", (), {"title": "Recall", "clinical_area": NHAN_CANH_BAO[khoa]})()
    assert loai_canh_bao_ngoai_thuoc(muc) == NHAN_CANH_BAO[khoa]


def test_ban_tin_giu_thuoc():
    assert loai_canh_bao_ngoai_thuoc(type("M", (), {"title": "Recall", "clinical_area": "An toàn thuốc"})()) is None


# ───────────────────────────── bù mục RSS đã đẩy ra ─────────────────────────────

def test_bu_thu_hoi_trong_cua_so_ma_rss_khong_con_giu(monkeypatch):
    bang = [_hang("a", "Drugs", ngay=_ngay(2)), _hang("greenwich", "Drugs", "Lack of sterility", ngay=_ngay(25)),
            _hang("dang-muon", "Drugs", ngay=_ngay(40), sua=_ngay(3)),
            _hang("cu", "Drugs", ngay=_ngay(200), sua=_ngay(1)),
            _hang("ngoai-cua-so", "Drugs", ngay=_ngay(40))]
    c = _client("fda_recalls", _Http(_rss(("Recall A", GOC + "a", "", "")), bang), monkeypatch)
    ket = c.search(max_results=8, since_date=_ngay(30))
    assert [r.url.rsplit("/", 1)[-1] for r in ket] == ["a", "greenwich", "dang-muon"]
    assert ket[0].title == "Recall A" and "_via" not in ket[0].raw               # mục RSS giữ tiêu đề thông cáo
    assert ket[1].raw["_via"] == "fda_bang_thu_hoi" and "Lack of sterility" in ket[1].title


def test_feed_an_toan_lay_tron_cua_so_khong_cat_o_8(monkeypatch):
    muc = [(f"Alert {i}", f"/medical-devices/{i}", "", "Mon, 21 Dec 2026 00:00:00 EST") for i in range(20)]
    c = _client("fda_medwatch", _Http(_rss(*muc)), monkeypatch)
    assert len(c.search(max_results=8)) == 20
    assert all((f.cap_results or 0) >= 100 for f in DRUG_SAFETY_FEEDS)


@pytest.mark.parametrize("ngay, mong", [(None, 8), (3, 8), (7, 8), (9, 16), (32, 40), (400, 100)])
def test_tran_so_muc_no_theo_cua_so(ngay, mong):
    assert so_muc_theo_cua_so(8, _ngay(ngay) if ngay else None) == mong


def test_tran_so_muc_khong_bao_gio_nho_hon_yeu_cau():
    assert so_muc_theo_cua_so(250, _ngay(60)) == 250 and so_muc_theo_cua_so(8, "không phải ngày") == 8


def test_feed_tap_chi_xin_crossref_theo_cua_so(monkeypatch):
    c = RSSFeedClient(next(f for f in GUIDELINE_FEEDS if f.mode == "crossref"))
    monkeypatch.setattr(c, "use_mock", False)
    ghi = {}
    rong = {"message": {"items": []}}
    c.http = type("H", (), {"get_json": lambda s, u, params=None, **k: ghi.update(params) or rong})()
    c.search(max_results=8, since_date=_ngay(32))
    assert ghi["rows"] == 40


def test_rss_bi_chan_thi_bang_phuc_vu_va_duoc_ghi_la_du_phong(monkeypatch):
    http = _Http(RuntimeError("401"), [_hang("a", "Drugs"), _hang("b", "Medical Devices")])
    c = _client("fda_recalls", http, monkeypatch)
    dem = iter((0, 1))
    monkeypatch.setattr("app.services.ingestion._http_snapshot",
                        lambda _c: {"failure_count": next(dem), "last_error": "401"})
    ket, log = _fetch(c, "", "An toàn thuốc", 8)
    assert len(ket) == 2 and log["status"] == "degraded"
    assert log["error_message"].startswith("du_phong:fda_bang_thu_hoi")
    assert not any("enforcement" in u for u in c.http.goi)                       # đã có bảng thì không hỏi openFDA


def test_bang_hong_thi_noi_ra_o_source_log_khong_ghi_ok(monkeypatch):
    c = _client("fda_recalls", _Http(_rss(("Recall A", GOC + "a", "", "")), {"loi": 1}), monkeypatch)
    ket, log = _fetch(c, "", "An toàn thuốc", 8)
    assert len(ket) == 1 and log["status"] == "degraded" and "thieu_bang_thu_hoi_fda" in log["error_message"]
    c.http.bang = [_hang("a", "Drugs")]
    assert _fetch(c, "", "An toàn thuốc", 8)[1]["status"] == "ok"                # cờ không lan sang lượt sau


def test_loi_bang_khong_lam_feed_chinh_thanh_error():
    """HttpClient thật ⇒ bảng đi qua client RIÊNG: bộ đếm lỗi của feed không bị cộng."""
    c = RSSFeedClient(next(f for f in DRUG_SAFETY_FEEDS if f.id == "fda_recalls"))
    goc, SL_goc = c.http, SL.bang_thu_hoi_fda
    import app.sources.rss_feed as RF
    dung = []
    RF.bang_thu_hoi_fda = lambda http: dung.append(http) or {}
    try:
        c._bang_fda()
    finally:
        RF.bang_thu_hoi_fda = SL_goc
    assert dung and dung[0] is not goc and dung[0] is c.http_bang


# ───────────────────────────── EMA DHPC · FDA DSC ─────────────────────────────

def _dhpc(ten="Ocrevus", cat="Human", dang=5, phat=20, sua=None, url="https://www.ema.europa.eu/en/medicines/dhpc/x"):
    dmy = lambda n: "/".join(reversed(_ngay(n).split("-"))) if n is not None else ""  # noqa: E731
    return {"category": cat, "name_of_medicine": ten, "active_substances": "ocrelizumab", "dhpc_type": "Adverse event",
            "regulatory_outcome": "Variation", "dissemination_date": dmy(phat), "first_published_date": dmy(dang),
            "last_updated_date": dmy(sua), "dhpc_url": url}


def test_ema_dhpc_vao_engine_nhu_canh_bao_thuoc(monkeypatch):
    ds = [_dhpc(), _dhpc("Thuốc thú y", cat="Veterinary"), _dhpc("Cũ", dang=900, phat=905),
          _dhpc("Cũ mới sửa", dang=900, phat=905, sua=4), _dhpc("Chỉ có ngày phát", dang=None, phat=30)]
    c = _client("ema_dhpc", _Http(khac={"meta": {}, "data": ds}), monkeypatch)
    ket = c.search(max_results=8, since_date=_ngay(10))
    assert [r.title.split("(")[0].strip() for r in ket] == [
        "EMA DHPC — Ocrevus", "EMA DHPC — Chỉ có ngày phát", "EMA DHPC — Cũ mới sửa"]
    r = ket[0]
    assert (r.source, r.source_type, r.clinical_area, r.study_type, r.journal_or_organization) == (
        "feed_ema_dhpc", "drug_safety", "An toàn thuốc", "regulatory_alert", "EMA")
    assert r.publication_date == _ngay(5) and "Adverse event" in r.title


def test_fda_dsc_doc_bang_html(monkeypatch):
    n = _ngay(12).split("-")
    trang = ("<table><tr><th>Date</th><th>Title</th></tr>"
             f"<tr><td>{int(n[1])}-{int(n[2])}-{n[0]}</td>"
             "<td><a href=\"/drugs/drug-safety-communications/glp1\" title=\"x\">"
             "FDA Requires Labeling Changes for GLP-1 RAs</a></td></tr>"
             "<tr><td>8-28-2019</td><td><a href=\"/drugs/cu\">Cũ</a></td></tr></table>")
    ket = _client("fda_dsc", _Http(trang), monkeypatch).search(max_results=8)
    assert [(r.title, r.url, r.publication_date, r.clinical_area) for r in ket] == [
        ("FDA Requires Labeling Changes for GLP-1 RAs", "https://www.fda.gov/drugs/drug-safety-communications/glp1",
         _ngay(12), "An toàn thuốc")]


@pytest.mark.parametrize("fid, http", [
    ("ema_dhpc", _Http(khac={"data": []})), ("ema_dhpc", _Http(khac={"data": [{"category": "Human"}]})),
    ("fda_dsc", _Http("<html>đã đổi khuôn</html>"))])
def test_sai_khuon_la_loi_khong_phai_0_canh_bao(monkeypatch, fid, http):
    ket, log = _fetch(_client(fid, http, monkeypatch), "", "An toàn thuốc", 8)
    assert ket == [] and log["status"] == "error" and "sai khuôn" in log["error_message"]


@pytest.mark.parametrize("fid", ["ema_dhpc", "fda_dsc"])
def test_loi_mang_tra_rong_khong_bia(monkeypatch, fid):
    assert _client(fid, _Http(RuntimeError("x"), RuntimeError("x"), RuntimeError("x")), monkeypatch).search() == []


# ───────────────────────────── sức khoẻ nguồn ─────────────────────────────

def test_moi_feed_an_toan_deu_duoc_tinh_la_nguon_an_toan():
    """Thêm feed mà quên `_SAFETY_FEEDS` ⇒ nguồn an toàn hỏng bị đếm như guideline lẻ (im lặng)."""
    assert {c.name for c in get_feed_clients(True, False)} == _SAFETY_FEEDS


API = ["pubmed", "europepmc", "crossref"]
LOI_CLOUDFRONT = "[cloudfront-chan] HTTPError: 403 Client Error: Forbidden for url: x"


def _tong_hop(loi_ema, hong=()):
    feeds = sorted(_SAFETY_FEEDS) + ["feed_nejm_current", "feed_bmj_ebm", "feed_cdc_mmwr"]
    logs = [{"source": s, "status": "error" if s in hong else "ok", "record_count": 3,
             "error_message": "HTTPError: 503" if s in hong else None}
            for s in [*API, "openfda", *feeds] if s != "feed_ema_dhpc"]
    logs += [{"source": "feed_ema_dhpc", "status": "error", "record_count": 0, "error_message": e} for e in loi_ema]
    return summarize_source_health(logs, expected_api_sources=API, expected_feed_sources=feeds, safety_enabled=True)


@pytest.mark.parametrize("loi", [[LOI_CLOUDFRONT], ["HTTPError: 403 Client Error: Forbidden for url: x"]])
def test_ema_bi_chan_duong_mang_chi_ghi_chu(loi):
    r = _tong_hop(loi)
    assert r["status"] == "PASS"
    assert "FEED_EMA_DHPC_BLOCKED_ON_NETWORK_PATH_COVERED_BY_MHRA_AND_OPENFDA" in r["mirror_notices"]


@pytest.mark.parametrize("loi, hong", [
    (["HTTPError: 503 Server Error"], ()), (["báo cáo DHPC của EMA sai khuôn"], ()),
    ([LOI_CLOUDFRONT, "HTTPError: 500 Server Error"], ()), ([LOI_CLOUDFRONT], ("feed_mhra_dsu",))])
def test_ema_loi_that_hoac_thieu_nguon_bu_van_partial(loi, hong):
    r = _tong_hop(loi, hong)
    assert r["status"] == "PARTIAL" and "feed_ema_dhpc" in r["degraded_required_sources"]


# ───────────────────────────── ghi CSDL: không nhân đôi, không mất tiêu đề gốc ─────────────────────────────

@pytest.fixture()
def csdl_tam(monkeypatch, tmp_path):
    import app.database as db_mod
    monkeypatch.setattr(db_mod, "_engine", None, raising=False)
    monkeypatch.setattr(db_mod, "_SessionLocal", None, raising=False)
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{tmp_path / 'an_toan.db'}")
    db_mod.init_db()
    yield db_mod.session_scope
    monkeypatch.setattr(db_mod, "_engine", None, raising=False)
    monkeypatch.setattr(db_mod, "_SessionLocal", None, raising=False)


def _muc_csdl(tieu_de, url, khu="An toàn thuốc", loai="regulatory_alert"):
    return {"source": "feed_fda_recalls", "source_type": "drug_safety", "title": tieu_de, "url": url,
            "study_type": loai, "clinical_area": khu, "abstract": f"tóm tắt {tieu_de}", "doi": None, "pmid": None,
            "nct_id": None}


def test_cung_url_khac_giao_thuc_la_mot_ban_ghi_va_giu_tieu_de_goc(csdl_tam):
    from app.services.pipeline import _upsert
    with csdl_tam() as s:
        goc, moi1 = _upsert(s, _muc_csdl("Công ty B Recalls Spring Mix", "http://www.fda.gov" + GOC + "b"), True, 1)
        tu_bang = _muc_csdl(SL.TIEN_TO_BANG + "Công ty B", "https://www.fda.gov" + GOC + "b", "Thu hồi thực phẩm")
        sau, moi2 = _upsert(s, tu_bang, True, 2)
        assert (moi1, moi2) == (True, False) and sau.id == goc.id
        assert sau.title == "Công ty B Recalls Spring Mix" and sau.abstract == "tóm tắt Công ty B Recalls Spring Mix"
        assert sau.clinical_area == "Thu hồi thực phẩm" and sau.last_run_id == 2     # nhãn loại thì cập nhật
        khac, moi3 = _upsert(s, _muc_csdl(SL.TIEN_TO_BANG + "C", "https://www.fda.gov" + GOC + "c"), True, 2)
        assert moi3 and khac.id != goc.id


def test_khop_url_chi_ap_cho_canh_bao_quan_ly(csdl_tam):
    from app.services.pipeline import _upsert
    with csdl_tam() as s:
        a, _ = _upsert(s, _muc_csdl("Bài 1", "https://x.org/so-12", loai="other"), True, 1)
        b, moi = _upsert(s, _muc_csdl("Bài 2", "https://x.org/so-12", loai="other"), True, 1)
        assert moi and a.id != b.id
