"""Chốt 15/12/2026 — điều khoản gửi TOÀN VĂN sang Claude API (`kiem_trich_dan_toan_van.duoc_gui_api`).

Lời bác sĩ 15/12/2026 «Duyệt a,b và c», câu hỏi (c): chỉ gửi API bản có giấy phép mở hoặc bài tạp chí trong nước; bản
thuê bao chỉ ghi «có trong kho, không gửi». Trước đó A12 toàn văn và công cụ kiểm G0 gửi cả PDF thuê bao chép từ
EndNote (J Clin Epidemiol, Elsevier; Wiley; SAGE…) — uỷ quyền NXB của bác sĩ chỉ cho đọc QUA CHROME.
Ngoại tuyến: Crossref là hàm giả.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
for _d in (ROOT, ROOT / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import kiem_trich_dan_toan_van as K  # noqa: E402

CC_BY = "https://creativecommons.org/licenses/by/4.0/"
HOM_NAY = dt.date(2026, 12, 15)


def _tep(p: Path) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF gia")
    return p


def _lp(url, ver="vor", ngay=(2024, 5, 4)):
    return {"URL": url, "content-version": ver, "start": {"date-parts": [list(ngay)]}}


# ── giấy phép Crossref ─────────────────────────────────────────────────────────────────────────────────────────────
def test_chon_giay_phep_cc_chi_nhan_cc_cua_ban_cong_bo_da_hieu_luc():
    tdm = _lp("https://www.elsevier.com/tdm/userlicense/1.0/")
    assert K.chon_giay_phep_cc({"license": [tdm]}, HOM_NAY) is None  # giấy phép TDM của NXB không phải giấy phép mở
    assert K.chon_giay_phep_cc({"license": [_lp(CC_BY, ver="am")]}, HOM_NAY) is None  # chỉ bản thảo chấp nhận
    assert K.chon_giay_phep_cc({"license": [_lp(CC_BY, ngay=(2027, 6, 1))]}, HOM_NAY) is None  # còn cấm vận
    assert K.chon_giay_phep_cc({"license": [tdm, _lp(CC_BY)]}, HOM_NAY) == CC_BY
    assert K.chon_giay_phep_cc({"license": [_lp(CC_BY, ver="unspecified", ngay=(2026,))]}, HOM_NAY) == CC_BY
    assert K.chon_giay_phep_cc({}, HOM_NAY) is None


def test_giay_phep_mo_doi_khong_khop_hoac_loi_mang_thi_khong_gui(monkeypatch):
    import toan_van_trich_dan as TVT

    monkeypatch.setattr(K, "_GIAY_PHEP_DA_TRA", {})
    goi = []

    def tra(doi):
        goi.append(doi)
        if doi == "10.1/loi":
            raise OSError("mạng")
        return {"DOI": "10.1/khac" if doi == "10.1/lech" else doi, "license": [_lp(CC_BY)]}

    monkeypatch.setattr(TVT, "tra_crossref", tra)
    assert K.giay_phep_mo("10.1/LECH") is None
    assert K.giay_phep_mo("10.1/loi") is None
    assert K.giay_phep_mo("10.1/mo") == CC_BY and K.giay_phep_mo("10.1/MO") == CC_BY
    assert goi.count("10.1/mo") == 1  # nhớ trong lượt chạy
    assert K.giay_phep_mo(None) is None and K.giay_phep_mo("") is None


# ── quyết định gửi theo tệp ────────────────────────────────────────────────────────────────────────────────────────
def test_duoc_gui_api_theo_tung_loai_tep(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "giay_phep_mo", lambda doi: CC_BY if doi == "10.1371/journal.pone.1" else None)
    tv = tmp_path / "toan_van_tltk"
    assert K.duoc_gui_api(tmp_path / "toan_van_oa" / "PMID-1_PMC2.xml", None)[0]
    assert K.duoc_gui_api(tv / "DOI-10.1016_j.x.1_UPW.pdf", "10.1016/j.x.1")[0]
    assert K.duoc_gui_api(tmp_path / "toan_van_trong_nuoc" / "DOI-10.9999_x.pdf", None)[0]
    ok, ly = K.duoc_gui_api(tv / "DOI-10.51298_vmj.v540i1.10302.pdf", None)  # tiền tố trong nước lấy từ tên tệp
    assert ok and "Tạp chí Y học Việt Nam" in ly
    assert K.duoc_gui_api(tv / "TLTK-3.pdf", "10.52163/yhc.v64i1.573")[0]  # tiền tố trong nước theo DOI của TLTK
    ok, ly = K.duoc_gui_api(tv / "DOI-10.1371_journal.pone.1.pdf", "10.1371/journal.pone.1")
    assert ok and CC_BY in ly
    ok, ly = K.duoc_gui_api(tv / "DOI-10.1016_j.jclinepi.2003.12.013.pdf", "10.1016/j.jclinepi.2003.12.013")
    assert not ok and "qua Chrome" in ly
    ok, ly = K.duoc_gui_api(tv / "PMID-27094345.pdf", None)
    assert not ok and "không có DOI" in ly
    assert not K.duoc_gui_api(Path("/EndNote.Data/PDF/abc/bai.pdf"), "10.1002/nur.20199")[0]
    assert K.ly_do_khong_gui(tv / "a.pdf", "x") == "a.pdf: có trong kho nhưng không gửi Claude API (x) ⇒ máy chỉ đối " \
                                                  "chiếu abstract"


def test_danh_muc_tap_chi_trong_nuoc_hop_le():
    d = json.loads(K.TEP_TAP_CHI_TRONG_NUOC.read_text(encoding="utf-8"))
    tt = d["tien_to"]
    assert {"10.51298", "10.52389", "10.52163", "10.54436", "10.34071"} <= set(tt)
    for k, v in tt.items():
        assert K.tien_to_doi(v["doi_mau"]) == k and v["tap_chi"] and v["publisher_crossref"]
    assert "10.1016" not in tt and "10.1002" not in tt


def test_danh_muc_hong_thi_khong_gui_bai_trong_nuoc(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "TEP_TAP_CHI_TRONG_NUOC", tmp_path / "khong_co.json")
    monkeypatch.setattr(K, "giay_phep_mo", lambda doi: None)
    assert not K.duoc_gui_api(tmp_path / "toan_van_tltk" / "DOI-10.51298_vmj.x.pdf", "10.51298/vmj.x")[0]


# ── A12: đường tìm toàn văn ────────────────────────────────────────────────────────────────────────────────────────
DAI = ("Is the CVI an acceptable indicator of content validity Polit Beck Research Nursing Health. "
       + "Background text about questionnaires and nursing methods. " * 60)


def test_a12_khong_gui_pdf_thue_bao_nhung_dung_ban_upw_va_kho_trong_nuoc(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "giay_phep_mo", lambda doi: None)
    monkeypatch.setattr(K, "van_pdf", lambda b: DAI)
    tl = SimpleNamespace(pmid="", doi="10.1002/nur.20199", van="Polit Beck Is the CVI an acceptable indicator")
    _tep(tmp_path / "toan_van_tltk" / "DOI-10.1002_nur.20199.pdf")
    chu, ly = K.tim_toan_van(1, tl, tmp_path, None, None)
    assert chu == "" and "DOI-10.1002_nur.20199.pdf: có trong kho nhưng không gửi Claude API" in ly
    _tep(tmp_path / "toan_van_tltk" / "DOI-10.1002_nur.20199_UPW.pdf")
    assert K.tim_toan_van(1, tl, tmp_path, None, None)[1] == "PDF đặt tay DOI-10.1002_nur.20199_UPW.pdf"
    tl_vn = SimpleNamespace(pmid="", doi="10.52389/ydls.v0i0.879", van=tl.van)
    _tep(tmp_path / "toan_van_trong_nuoc" / "DOI-10.52389_ydls.v0i0.879.pdf")
    assert K.tim_toan_van(2, tl_vn, tmp_path, None, None)[1] == "PDF đặt tay DOI-10.52389_ydls.v0i0.879.pdf"


def test_a12_pdf_endnote_thue_bao_khong_gui(tmp_path, monkeypatch):
    pdf = _tep(tmp_path / "Thu vien.Data" / "PDF" / "1" / "bai.pdf")
    monkeypatch.setattr(K, "pdf_endnote", lambda tl, tv, es: (pdf, "EndNote rec 7"))
    monkeypatch.setattr(K, "van_pdf", lambda b: DAI)
    monkeypatch.setattr(K, "giay_phep_mo", lambda doi: None)
    tl = SimpleNamespace(pmid="17654487", doi="10.1002/nur.20199", van="Polit Beck Is the CVI acceptable")
    chu, ly = K.tim_toan_van(1, tl, tmp_path / "ex", tmp_path / "tv.enl", object())
    assert chu == "" and ly.startswith("EndNote rec 7 — bai.pdf: có trong kho nhưng không gửi Claude API")
    monkeypatch.setattr(K, "giay_phep_mo", lambda doi: CC_BY)
    assert K.tim_toan_van(1, tl, tmp_path / "ex", tmp_path / "tv.enl", object())[1] == "EndNote rec 7"
