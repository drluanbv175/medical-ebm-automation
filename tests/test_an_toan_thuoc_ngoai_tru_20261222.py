"""Hồi quy 22/12/2026 — báo cáo an toàn thuốc TUẦN chỉ nêu mục MỚI về thuốc ngoại trú, đủ bốn cơ quan.

Trước đó báo cáo in lại TOÀN BỘ kho mỗi lượt (540 dòng, lẫn máy thở và thanh ngũ cốc) và không có nguồn Việt Nam nào.
OFFLINE — trang Trung tâm DI&ADR Quốc gia là bản giả đúng khuôn HTML thật.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.config import settings
from app.database import session_scope
from app.models import EvidenceItem, SourceLog
from app.reports import an_toan_thuoc_ngoai_tru as loc
from app.reports import safety_reports as sr
from app.services.ingestion import _SAFETY_FEEDS, _fetch, summarize_source_health
from app.sources import safety_lanes as SL
from app.sources.feeds import DRUG_SAFETY_FEEDS
from app.sources.rss_feed import NHAN_CANH_BAO, RSSFeedClient

NT, BV, CR, TT = loc.NGOAI_TRU, loc.BENH_VIEN, loc.CHUA_RO, loc.TRON_THUOC


# ───────────────────────────── phân loại ─────────────────────────────

@pytest.mark.parametrize("ten, tom_tat, mong", [
    ("Progestogen containing medicines: small increased risk of meningioma", "", NT),
    ("FDA recall — GSMS — Ibuprofen 800 mg Tablets (Potential contamination)", "", NT),
    ("FDA Requires Safety Labeling Changes for Glucagon-Like Peptide-1 Receptor Agonists", "", NT),
    ("DAV: Thông báo thu hồi trên toàn quốc lô thuốc Aceclofenac Stella 100mg", "", NT),
    ("DAV: Thông báo thu hồi toàn quốc một lô thuốc bột uống Padobaby", "", NT),
    ("Yếu tố nguy cơ không về di truyền của SCAR khi sử dụng allopurinol", "", NT),       # «di truyền» ≠ truyền dịch
    ("Insulin glargine injection: medication errors", "", NT),                                # tiêm nhưng tự dùng ở nhà
    ("FDA recall — Eugia — Vancomycin Hydrochloride for Injection USP", "", BV),
    ("Gland Pharma recall: Phytonadione Injectable Emulsion", "", BV),
    ("Thu hồi dịch truyền natri clorid 0,9%", "", BV),
    ("EMA DHPC — Caelyx (doxorubicin): Quality defect", "ATC: L01DB01", BV),
    ("EMA DHPC — Tenmoi (abcxyz): Adverse event", "ATC: L01XX99", BV),
    ("EMA DHPC — Tenmoi (abcxyz): Adverse event", "ATC: C10AA99", NT),
    ("EMA DHPC — Ocrevus (ocrelizumab): Adverse event", "ATC: L04AG08", CR),                  # L04 lẫn uống và truyền
    ("FDA recall — Candy Power For Man — Honey (Product contains Sildenafil)", "", TT),
    ("FDA recall — Natural Fuel For Men Capsules (Undeclared tadalafil)", "", TT),
    ("FDA recall — 10 Day Forecast Capsules (Tainted with Sildenafil)", "", TT),
    ("JAMA: Tổn thương gan đặc ứng do thuốc (iDILI)", "", CR),
])
def test_phan_loai(ten, tom_tat, mong):
    assert loc.phan_loai(ten, tom_tat)[0] == mong


def test_tieu_de_thang_tom_tat():
    """Tóm tắt nhắc «tiêm truyền» không được đẩy một thuốc uống đã rõ ở tiêu đề sang nhóm bệnh viện."""
    assert loc.phan_loai("Colchicine 1 mg viên nén", "so với thuốc tiêm tĩnh mạch")[0] == NT
    assert loc.phan_loai("Metformin: new contraindication", "before intravenous contrast infusion")[0] == NT


def test_san_pham_noi_chua_thuoc_that_khong_bi_coi_la_tron_thuoc():
    assert loc.phan_loai("Progestogen containing products: Product contains desogestrel tablets")[0] == NT


def test_danh_muc_thieu_thi_nem_loi(monkeypatch, tmp_path):
    """Danh mục rỗng sẽ đẩy mọi thuốc sang «chưa phân loại» mà không ai biết ⇒ phải ném."""
    tep = tmp_path / "x.json"
    tep.write_text(json.dumps({"hoat_chat": {"a": ["b"]}, "tiem_tai_nha": ["insulin"], "benh_vien": ["x"],
                               "loai_tru_hau_to": ["y"], "nhom_hau_to": ["z"]}), encoding="utf-8", newline="\n")
    monkeypatch.setattr(loc, "TEP_DANH_MUC", tep)
    loc.danh_muc.cache_clear()
    try:
        with pytest.raises(ValueError):
            loc.phan_loai("Ibuprofen")
    finally:
        monkeypatch.undo()
        loc.danh_muc.cache_clear()


@pytest.mark.parametrize("ten, mong", [
    ("Voluntary Nationwide Recall of Ibuprofen", True), ("DAV: Cảnh báo về thuốc Clorocid giả mạo", True),
    ("EMA DHPC — Jentadueto: Quality defect", True), ("Metformin: new contraindication", False),
])
def test_la_thu_hoi(ten, mong):
    assert loc.la_thu_hoi(ten) is mong


# ───────────────────────────── cửa sổ kỳ ─────────────────────────────

@pytest.mark.parametrize("truoc, mong", [
    ([], 45), ([1], 7), ([7], 8), ([20], 21), ([90], 45), ([0], 45), ([0, 7], 8),
])
def test_cua_so_phu_tron_ngay_cua_bao_cao_truoc(tmp_path, truoc, mong):
    nay = date(2026, 12, 22)
    for n in truoc:
        _ghi(tmp_path / f"Drug_Safety_Weekly_{(nay - timedelta(days=n)):%Y%m%d}.md", "x")
    _ghi(tmp_path / "Drug_Safety_Weekly_20269999.md", "x")
    assert loc.cua_so_ngay(tmp_path, nay) == mong


def test_da_bao_truoc_bo_qua_bao_cao_cung_ngay_va_tep_hong(tmp_path):
    tep, nay = tmp_path / "t.json", date(2026, 12, 22)
    assert loc.da_bao_truoc(tep, nay) == {}
    _ghi(tep, json.dumps({"da_bao": {"a": "2026-12-15", "b": "2026-12-22", "c": 5}}))
    assert loc.da_bao_truoc(tep, nay) == {"a": "2026-12-15"}
    for hong in ("{", "[]", '{"da_bao": [1]}'):
        _ghi(tep, hong)
        assert loc.da_bao_truoc(tep, nay) == {}


# ───────────────────────────── trạng thái nguồn ─────────────────────────────

def _log(nguon, status, gio, loi=None):
    return SimpleNamespace(source=nguon, status=status, run_at=datetime(2026, 12, 22, gio), error_message=loi)


def test_trang_thai_lay_lan_quet_moi_nhat_va_noi_ra_nguon_hong():
    tt = {n["co_quan"].split()[0]: n for n in loc.trang_thai_nguon([
        _log("feed_ema_dhpc", "ok", 1), _log("feed_ema_dhpc", "error", 2, "403 cloudfront"),
        _log("feed_mhra_dsu", "error", 1), _log("feed_mhra_dsu", "degraded", 2),
        _log("feed_fda_dsc", "ok", 1), _log("feed_fda_recalls", "error", 1, "x")])}
    assert not tt["EMA"]["doc_duoc"] and "403" in tt["EMA"]["loi"]
    assert tt["MHRA"]["doc_duoc"] and tt["MHRA"]["du"]
    assert tt["FDA"]["doc_duoc"] and not tt["FDA"]["du"]
    assert set(tt["FDA"]["hong"]) == {"feed_fda_medwatch", "feed_fda_recalls"}
    assert tt["Bộ"]["chua_quet"] and not tt["Bộ"]["doc_duoc"]


def test_moi_nguon_an_toan_deu_thuoc_mot_co_quan():
    """Thêm feed an toàn mà quên bảng cơ quan ⇒ báo cáo không nói được nguồn đó sống hay chết."""
    assert {n for _, ds in loc.CO_QUAN for n in ds} == _SAFETY_FEEDS


# ───────────────────────────── báo cáo ─────────────────────────────

def _ghi(tep, chu):
    tep.write_text(chu, encoding="utf-8", newline="\n")


def _muc(ten, url="", tom="", nguon="feed_x", loai="regulatory_alert", nhan="An toàn thuốc", **k):
    return SimpleNamespace(title=ten, url=url, abstract=tom, safety_signal=nhan, source=nguon, study_type=loai,
                           doi=None, pmid=None, reliability_tier=1, source_type="drug_safety",
                           publication_date="2026-12-20",
                           journal_or_organization="FDA", reasons=None, clinical_area=nhan, **k)


@pytest.fixture
def bao_cao(monkeypatch, tmp_path):
    from app.reports import alert_digest
    monkeypatch.setattr(type(settings), "reports_dir", property(lambda self: tmp_path), raising=False)
    kho = {"muc": [], "live": {1}, "goi": []}

    def moi(days, chi_live):
        kho["goi"].append((days, chi_live))
        return kho["muc"]
    monkeypatch.setattr(alert_digest, "get_new_items", moi)
    monkeypatch.setattr(sr.run_state, "recent_run_ids", lambda days, mode=None: kho["live"])
    kho["thu_muc"] = tmp_path
    return kho


GOC_FDA = "https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts/"


def test_gop_mot_thu_hoi_dang_o_hai_feed_va_uu_tien_ten_thong_cao(bao_cao):
    bao_cao["muc"] = [_muc(sr.TIEN_TO_BANG + "GSMS — Ibuprofen 800 mg Tablets", GOC_FDA + "gsms-ibuprofen"),
                      _muc("GSMS Issues Voluntary Recall of Ibuprofen Tablets", GOC_FDA + "gsms-ibuprofen")]
    d = sr.build_drug_safety_data()
    assert [r["title"] for r in d["regulatory"]] == ["GSMS Issues Voluntary Recall of Ibuprofen Tablets"]


def test_ngoai_thuoc_chi_dem_va_benh_vien_van_neu_ten(bao_cao):
    may = _muc("Ventilator recall", "u1", nhan=NHAN_CANH_BAO["thiet_bi"])
    bao_cao["muc"] = [may, _muc("Vancomycin for Injection recall", "u2"), _muc("Metformin: new contraindication", "u3"),
                      _muc("FAERS signal: warfarin – Dyspnoea (8945 reports)", "u4", loai="signal", nguon="openfda"),
                      _muc("Thuốc lạ không tên", "u5")]
    d = sr.build_drug_safety_data()
    md = sr.render_drug_safety_md(d)
    chinh, loai_ra = md.split("## 5. Đã loại khỏi phần chính")
    assert "Metformin" in chinh and "Vancomycin" not in chinh and "Ventilator" not in md
    assert "Vancomycin" in loai_ra and "1 mục" in loai_ra
    assert "warfarin: dyspnoea (8945)" in loai_ra
    assert "Thuốc lạ không tên" in chinh and "## 3. Chưa phân loại được" in chinh
    assert "Cần bác sĩ kiểm chứng" in md


def test_khong_co_luot_that_thi_noi_ro(bao_cao):
    bao_cao["live"] = set()
    d = sr.build_drug_safety_data()
    assert bao_cao["goi"][-1][1] is False and d["co_live"] is False
    assert "KHÔNG có lượt quét thật" in sr.render_drug_safety_md(d)
    bao_cao["live"] = {1}
    d = sr.build_drug_safety_data()
    assert bao_cao["goi"][-1][1] is True
    assert "KHÔNG có lượt quét thật" not in sr.render_drug_safety_md(d)


def test_nguon_khong_quet_duoc_khong_thanh_khong_co_canh_bao(bao_cao):
    """Chỉ dòng nhật ký LIVE trong kỳ mới được tính; EMA lỗi, Bộ Y tế không có dòng nào."""
    from app.database import init_db
    init_db()
    nay = datetime.now(timezone.utc).replace(tzinfo=None)
    with session_scope() as s:
        s.query(SourceLog).delete()
        s.add_all([
            SourceLog(source="feed_mhra_dsu", status="ok", mode="live", run_at=nay),
            SourceLog(source="feed_ema_dhpc", status="error", mode="live", run_at=nay,
                      error_message="[cloudfront-chan]"),
            SourceLog(source="feed_cgd_vn", status="ok", mode="live", run_at=nay - timedelta(days=60)),
            SourceLog(source="feed_cgd_vn", status="ok", mode="mock", run_at=nay)])
    try:
        md = sr.render_drug_safety_md(sr.build_drug_safety_data())
    finally:
        with session_scope() as s:
            s.query(SourceLog).delete()
    canh_bao = next(d for d in md.splitlines() if "Chưa quét được" in d)
    assert "EMA" in canh_bao and "Bộ Y tế" in canh_bao and "MHRA" not in canh_bao
    assert "KHÔNG quét được: [cloudfront-chan]" in md and "chưa quét lần nào trong kỳ" in md


def test_xuat_ghi_tom_tat_va_ky_sau_khong_neu_lai(bao_cao, monkeypatch):
    monkeypatch.setattr(sr, "_export", lambda md, t, ten: {"markdown": bao_cao["thu_muc"] / f"{ten}.md"})
    bao_cao["muc"] = [_muc("Metformin: new contraindication", "u3"), _muc("Vancomycin for Injection", "u2")]
    sr.export_drug_safety_report()
    tep = bao_cao["thu_muc"] / sr.TEP_TOM_TAT
    d = json.loads(tep.read_text(encoding="utf-8"))
    assert [m["tieu_de"] for m in d["ngoai_tru"]] == ["Metformin: new contraindication"]
    assert len(d["da_bao"]) == 2 and d["so_benh_vien"] == 1 and "Bộ Y tế" in " ".join(d["nguon_hong"])
    sr.export_drug_safety_report()                                   # chạy lại trong ngày: không mất mục
    assert len(json.loads(tep.read_text(encoding="utf-8"))["ngoai_tru"]) == 1
    hom_qua = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
    d["da_bao"] = {k: hom_qua for k in d["da_bao"]}
    d["da_bao"]["cũ quá hạn"] = "2020-01-01"
    _ghi(tep, json.dumps(d))
    bao_cao["muc"].append(_muc("Warfarin: interaction", "u9"))
    sr.export_drug_safety_report()                                   # kỳ sau: chỉ nêu mục mới, sổ giữ mục cũ
    d2 = json.loads(tep.read_text(encoding="utf-8"))
    assert [m["tieu_de"] for m in d2["ngoai_tru"]] == ["Warfarin: interaction"] and d2["so_benh_vien"] == 0
    assert len(d2["da_bao"]) == 3 and "cũ quá hạn" not in d2["da_bao"]


# ───────────────────────────── nguồn Việt Nam ─────────────────────────────

def _trang(*tin):
    return "<html>" + "".join(
        f'<li><h3><a href="http://canhgiacduoc.org.vn/{duong}">{ten}</a></h3><p>{doan}</p></li>'
        for duong, ten, doan in tin) + "</html>"


def _vn(truoc):
    return (date.today() - timedelta(days=truoc)).strftime("%d/%m/%Y")


def _iso(truoc):
    return (date.today() - timedelta(days=truoc)).isoformat()


class _Http:
    """get_text(url, params) theo bảng {(url, trang): nội dung | Exception}; đếm như HttpClient."""

    def __init__(self, bang):
        self.bang, self.goi, self.success_count, self.failure_count, self.last_error = bang, [], 0, 0, None

    def get_text(self, url, params=None, **k):
        khoa = (url, (params or {}).get("page", 1))
        self.goi.append(khoa)
        v = self.bang.get(khoa, "<html></html>")
        if isinstance(v, Exception):
            self.failure_count += 1
            self.last_error = str(v)
            raise v
        self.success_count += 1
        return v


TN, DT = SL.CGD_TIN_TRONG_NUOC, SL.CGD_DIEM_TIN
THU_HOI = ("Thongtinthuoc/TinYDuoc/1/thu-hoi.htm", "DAV: Thông báo thu hồi lô thuốc Colchicine")


def test_lane_viet_nam_chi_lay_thu_hoi_canh_bao_va_diem_tin():
    http = _Http({
        (TN, 1): _trang((*THU_HOI, f"{_vn(3)} 12:00:00 SA: Cục có công văn."),
                        ("Thongtinthuoc/TinYDuoc/2/cam-on.htm", "Thư cảm ơn hội viên", f"{_vn(2)} 12:00:00 SA"),
                        ("Thongtinthuoc/TinYDuoc/3/cu.htm", "DAV: Cảnh báo thuốc giả mạo", f"{_vn(400)} 12:00:00 SA")),
        (DT, 1): _trang(("CanhGiacDuoc/DiemTin/9/ppi.htm", "PMDA: PPI và hạ magie", f"{_vn(1)} 12:00:00 SA: tóm tắt"),
                        ("CanhGiacDuoc/DiemTin/8/cu.htm", "Tin cũ", f"{_vn(300)} 12:00:00 SA"))})
    muc = SL.cgd_vn_lane(http, 50)
    assert [m["title"] for m in muc] == ["PMDA: PPI và hạ magie", "DAV: Thông báo thu hồi lô thuốc Colchicine"]
    assert muc[1]["date"] == _iso(3) and muc[1]["summary"] == "Cục có công văn"
    assert muc[1]["url"] == "https://canhgiacduoc.org.vn/" + THU_HOI[0]


def test_tin_noi_bat_lay_ngay_o_trang_chi_tiet():
    chi_tiet = "https://canhgiacduoc.org.vn/CanhGiacDuoc/DiemTin/7/x.htm"
    trang = _trang(("CanhGiacDuoc/DiemTin/7/x.htm", "TGA: Xuyên tâm liên", ""))

    def ngay(n):
        return f'<div class="content_date" id="date"> <span>{_vn(n)} 12:00:00 SA</span></div> 31/10/2018'

    co = {(TN, 1): _trang((*THU_HOI, f"{_vn(400)} 1:00:00 SA")), (DT, 1): trang}
    assert SL.cgd_vn_lane(_Http({**co, (chi_tiet, 1): ngay(4)}), 9)[0]["date"] == _iso(4)
    assert SL.cgd_vn_lane(_Http({**co, (chi_tiet, 1): ngay(300)}), 9) == []          # tin cũ không lọt vì thiếu ngày
    giu = SL.cgd_vn_lane(_Http({**co, (chi_tiet, 1): RuntimeError("hết giờ")}), 9)
    assert [m["date"] for m in giu] == [None]                                          # không đọc được ngày ⇒ vẫn giữ


def test_doc_tiep_trang_sau_khi_chua_phu_toi_moc():
    http = _Http({(TN, 1): _trang((*THU_HOI, f"{_vn(5)} 1:00:00 SA")),
                  (TN, 2): _trang(("Thongtinthuoc/TinYDuoc/4/b.htm", "DAV: Thu hồi thuốc B", f"{_vn(50)} 1:00:00 SA")),
                  (TN, 3): _trang(("Thongtinthuoc/TinYDuoc/5/c.htm", "DAV: Thu hồi thuốc C", f"{_vn(200)} 1:00:00 SA")),
                  (DT, 1): _trang(("CanhGiacDuoc/DiemTin/8/cu.htm", "Tin cũ", f"{_vn(300)} 1:00:00 SA"))})
    assert len(SL.cgd_vn_lane(http, 50)) == 2
    assert [k for k in http.goi if k[0] == DT] == [(DT, 1)]                            # đã phủ mốc thì dừng


def test_trang_doi_khuon_thi_nem_loi_con_mang_hong_mot_trang_van_tra_phan_doc_duoc():
    with pytest.raises(ValueError):
        SL.cgd_vn_lane(_Http({(TN, 1): "<html>khuôn mới</html>"}), 9)
    http = _Http({(TN, 1): RuntimeError("hết giờ"), (DT, 1): _trang(("CanhGiacDuoc/DiemTin/9/p.htm", "Tin", _vn(1)))})
    assert len(SL.cgd_vn_lane(http, 9)) == 1
    assert SL.cgd_vn_lane(_Http({(TN, 1): RuntimeError("x"), (DT, 1): RuntimeError("x")}), 9) == []


def test_feed_viet_nam_qua_ingestion_gan_nhan_thuoc_va_lo_loi(monkeypatch):
    c = RSSFeedClient(next(f for f in DRUG_SAFETY_FEEDS if f.id == "cgd_vn"))
    monkeypatch.setattr(c, "use_mock", False)
    monkeypatch.setattr(c, "save_raw", lambda *a, **k: None)
    c.http = _Http({(TN, 1): _trang((*THU_HOI, f"{_vn(3)} 1:00:00 SA")),
                    (DT, 1): _trang(("CanhGiacDuoc/DiemTin/8/cu.htm", "Tin cũ", f"{_vn(300)} 1:00:00 SA"))})
    ds, log = _fetch(c, "", "An toàn thuốc", 8, None)
    assert log["status"] == "ok" and [r.journal_or_organization for r in ds] == ["Bộ Y tế VN"]
    assert ds[0].clinical_area == "An toàn thuốc" and ds[0].study_type == "regulatory_alert"
    c.http = _Http({(TN, 1): "<html>khuôn mới</html>"})
    assert _fetch(c, "", "An toàn thuốc", 8, None)[1]["status"] == "error"


def test_viet_nam_bi_chan_mang_thi_ghi_chu_noi_khong_co_nguon_bu():
    api = ["pubmed", "europepmc", "crossref"]
    feeds = sorted(_SAFETY_FEEDS) + ["feed_nejm_current", "feed_bmj_ebm", "feed_cdc_mmwr"]

    def chay(loi):
        logs = [{"source": s, "status": "ok", "record_count": 3, "error_message": None}
                for s in [*api, "openfda", *feeds] if s != "feed_cgd_vn"]
        logs.append({"source": "feed_cgd_vn", "status": "error", "record_count": 0, "error_message": loi})
        return summarize_source_health(logs, expected_api_sources=api, expected_feed_sources=feeds, safety_enabled=True)
    r = chay("[ket-noi-het-gio] ConnectTimeout")
    if r["status"] == "PASS":
        assert "FEED_CGD_VN_BLOCKED_ON_NETWORK_PATH_NOT_COVERED_ELSEWHERE" in r["mirror_notices"]
    assert chay("ValueError: trang đổi khuôn")["status"] != "PASS"
    r = chay("HTTPError: 403 Client Error: Forbidden for url: x")
    assert r["status"] == "PASS"
    assert "FEED_CGD_VN_BLOCKED_ON_NETWORK_PATH_NOT_COVERED_ELSEWHERE" in r["mirror_notices"]


def test_mo_hinh_kho_co_du_truong_bao_cao_doc():
    """`_muc` ở trên là bản giả ⇒ khoá lại rằng mô hình thật có đúng các trường đó."""
    assert {"title", "url", "abstract", "safety_signal", "study_type", "publication_date", "clinical_area"} <= set(
        EvidenceItem.__table__.columns.keys())
