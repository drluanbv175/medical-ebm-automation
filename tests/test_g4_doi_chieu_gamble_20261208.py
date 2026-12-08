"""Test đích của tools/g4_doi_chieu_gamble.py — đối chiếu khuôn SAP + bộ chấm G4 với 55 mục Gamble 2017
(+ Hiemstra 2019).

Mỗi test nhắm đúng MỘT dòng quyết định của công cụ (sổ đột biến `G4M-GB-*` trong config/dot_bien_dinh_ky.json đỏ đúng
test khi dòng đó bị gỡ/đảo). Ngoại tuyến, không đọc exports/ thật.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import g4_doi_chieu_gamble as GB  # noqa: E402


@pytest.fixture(scope="module")
def ma_tran():
    return GB.doc_ma_tran()


def _muc(mt, ma):
    return next(m for m in mt["muc"] if m["ma"] == ma)


def _loi(mt):
    return GB.kiem_ma_tran(mt, REPO)


# ── ma trận thật ─────────────────────────────────────────────────────────────
def test_ma_tran_that_trung_thuc_voi_ma_song(ma_tran):
    assert _loi(ma_tran) == []


def test_danh_muc_gamble_du_55_muc_32_muc_danh_so():
    assert len(GB.MA_GAMBLE_2017) == 55 and len(set(GB.MA_GAMBLE_2017)) == 55
    so = {int(re.match(r"\d+", m).group()) for m in GB.MA_GAMBLE_2017}
    assert so == set(range(1, 33))


def test_tap_khong_ap_dung_theo_hiemstra():
    assert GB.KHONG_AP_DUNG_QUAN_SAT == frozenset({"10", "19a", "19b"})
    assert GB.KHONG_AP_DUNG_RCT == frozenset({"H-NHIEU"})


# ── đủ / trùng / lạ ──────────────────────────────────────────────────────────
def test_thieu_mot_muc_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    mt["muc"] = [m for m in mt["muc"] if m["ma"] != "27d"]
    assert any("thiếu mục: 27d" in x for x in _loi(mt))


def test_muc_trung_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    mt["muc"].append(copy.deepcopy(_muc(mt, "9")))
    assert any("mã trùng: 9" in x for x in _loi(mt))


def test_muc_la_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    la = copy.deepcopy(_muc(mt, "9"))
    la["ma"] = "33"
    mt["muc"].append(la)
    assert any("mục lạ" in x and "33" in x for x in _loi(mt))


def test_thieu_tom_tat_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["tom_tat"] = " "
    assert any("9: thiếu tóm tắt" in x for x in _loi(mt))


# ── tiêu chí / mốc khuôn phải có thật ────────────────────────────────────────
def test_tieu_chi_khong_co_that_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["rct"]["chot"] = ["G4-AUTO-99"]
    assert any("9/rct: tiêu chí G4-AUTO-99" in x for x in _loi(mt))


def test_tieu_chi_chi_tinh_loi_goi_criterion():
    assert GB.tieu_chi_co_that('# "G4-AUTO-05" chỉ là chú thích\nx = "G4-HUMAN-02"\n') == frozenset()
    assert GB.tieu_chi_co_that('rows.append(_criterion(\n    "G4-AUTO-05",\n    "nhãn"))') == {"G4-AUTO-05"}


def test_moc_khuon_khong_co_that_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["quan_sat"]["moc"] = [r"### §99 KHÔNG CÓ TRONG KHUÔN"]
    assert any("9/quan_sat: mốc khuôn" in x and "không có trong" in x for x in _loi(mt))


def test_moc_regex_hong_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["rct"]["moc"] = ["(chưa đóng"]
    assert any("không phải regex hợp lệ" in x for x in _loi(mt))


def test_tep_khuon_khong_doc_duoc_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["rct"]["moc_tep"] = "tools/khong_ton_tai_g4.py"
    assert any("không đọc được tệp khuôn" in x for x in _loi(mt))


# ── «không áp dụng» chỉ đúng chỗ nguồn cho phép ──────────────────────────────
def test_khong_ap_dung_quan_sat_ngoai_tap_hiemstra_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "1b")["quan_sat"] = {"trang_thai": "KHONG_AP_DUNG", "chot": [], "moc": [], "ghi_chu": "giấu khoảng trống"}
    assert any("nhóm quan sát ghi KHONG_AP_DUNG" in x for x in _loi(mt))


def test_bo_khong_ap_dung_cua_hiemstra_cung_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "10")["quan_sat"] = {"trang_thai": "CHUA_PHU", "chot": [], "moc": [], "ghi_chu": "x"}
    assert any("nhóm quan sát ghi KHONG_AP_DUNG" in x for x in _loi(mt))


def test_khong_ap_dung_rct_ngoai_muc_nhieu_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "10")["rct"] = {"trang_thai": "KHONG_AP_DUNG", "chot": [], "moc": [], "ghi_chu": "giấu khoảng trống"}
    assert any("nhóm RCT chỉ được ghi KHONG_AP_DUNG" in x for x in _loi(mt))


# ── trạng thái khớp bằng chứng ───────────────────────────────────────────────
@pytest.mark.parametrize("o, cum", [
    ({"trang_thai": "CO_CHOT", "chot": [], "moc": ["x"], "ghi_chu": ""}, "CO_CHOT phải có"),
    ({"trang_thai": "CO_CHOT", "chot": ["G4-AUTO-02"], "moc": [], "ghi_chu": ""}, "CO_CHOT phải có"),
    ({"trang_thai": "MOT_PHAN", "chot": ["G4-AUTO-02"], "moc": [], "ghi_chu": ""}, "MOT_PHAN phải có"),
    ({"trang_thai": "CO_KHUON", "chot": ["G4-AUTO-02"], "moc": [r"\| Thiết kế \|"], "ghi_chu": ""},
     "CO_KHUON phải có"),
    ({"trang_thai": "CO_KHUON", "chot": [], "moc": [], "ghi_chu": "x"}, "CO_KHUON phải có"),
    ({"trang_thai": "CHUA_PHU", "chot": [], "moc": [r"\| Thiết kế \|"], "ghi_chu": "x"}, "CHUA_PHU không được"),
    ({"trang_thai": "CHUA_PHU", "chot": [], "moc": [], "ghi_chu": ""}, "CHUA_PHU không được"),
    ({"trang_thai": "XANH", "chot": [], "moc": [], "ghi_chu": ""}, "trạng thái lạ"),
])
def test_trang_thai_phai_khop_bang_chung(ma_tran, o, cum):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["rct"] = o
    assert any(x.startswith("9/rct:") and cum in x for x in _loi(mt)), _loi(mt)


def test_khong_ap_dung_co_tieu_chi_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "10")["quan_sat"]["chot"] = ["G4-AUTO-02"]
    assert any("10/quan_sat: KHONG_AP_DUNG phải có" in x for x in _loi(mt))


def test_o_khong_phai_object_bi_bat(ma_tran):
    mt = copy.deepcopy(ma_tran)
    _muc(mt, "9")["rct"] = "CO_CHOT"
    assert any("9/rct: ô không phải object" in x for x in _loi(mt))


# ── tổng hợp: chỉ CO_CHOT tính là đạt ────────────────────────────────────────
def test_tong_hop_chi_co_chot_la_dat(ma_tran):
    th = GB.tong_hop(ma_tran)
    for nhom in GB.NHOM:
        dem = th[nhom]["dem"]
        assert sum(dem.values()) == 56
        assert th[nhom]["dat"] == dem["CO_CHOT"]
        assert th[nhom]["ap_dung"] == 56 - dem["KHONG_AP_DUNG"]
        assert len(th[nhom]["khoang_trong"]) == dem["MOT_PHAN"] + dem["CO_KHUON"] + dem["CHUA_PHU"]


def test_bieu_tuong_khong_to_xanh_khoang_trong():
    assert GB.BIEU_TUONG["CO_CHOT"] == "🟢"
    assert all(GB.BIEU_TUONG[t] != "🟢" for t in ("MOT_PHAN", "CO_KHUON", "CHUA_PHU", "KHONG_AP_DUNG"))


# ── đo SAP thật: chỉ sự CÓ MẶT của ô ─────────────────────────────────────────
def test_do_sap_de_tai_dung_moc_sap_truoc_moc():
    mt = {"muc": [
        {"ma": "A", "quan_sat": {"trang_thai": "CO_CHOT", "moc": ["KHUON-A"], "moc_sap": ["SAP-A"]}},
        {"ma": "B", "quan_sat": {"trang_thai": "CO_KHUON", "moc": ["KHUON-B"]}},
        {"ma": "C", "quan_sat": {"trang_thai": "CHUA_PHU", "moc": []}},
        {"ma": "D", "quan_sat": {"trang_thai": "MOT_PHAN", "moc": ["KHUON-D"]}},
    ]}
    r = GB.do_sap_de_tai(mt, "quan_sat", "SAP-A … KHUON-B")
    assert r == {"con": ["A", "B"], "vang": ["D"]}
    # có dấu khuôn của A mà không có moc_sap của A ⇒ A vắng (moc_sap được ưu tiên)
    assert GB.do_sap_de_tai(mt, "quan_sat", "KHUON-A KHUON-B")["vang"] == ["A", "D"]


def test_nhom_cua_thiet_ke():
    assert GB.nhom_cua_thiet_ke("RCT") == "rct"
    assert {GB.nhom_cua_thiet_ke(x) for x in ("cohort", "case_control", "cross_sectional")} == {"quan_sat"}
    assert GB.nhom_cua_thiet_ke("diagnostic") is None and GB.nhom_cua_thiet_ke(None) is None


# ── CLI ──────────────────────────────────────────────────────────────────────
def test_cli_ma_thoat(tmp_path, ma_tran, capsys):
    assert GB.main([]) == 0
    sai = copy.deepcopy(ma_tran)
    _muc(sai, "9")["rct"]["chot"] = ["G4-AUTO-99"]
    tep = tmp_path / "sai.json"
    tep.write_text(json.dumps(sai, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert GB.main(["--ma-tran", str(tep)]) == 1
    assert GB.main(["--ma-tran", str(tmp_path / "khong_co.json")]) == 2
    capsys.readouterr()
    assert GB.main(["--json"]) == 0
    ket = json.loads(capsys.readouterr().out)
    assert ket["trung_thuc"] is True and ket["tong_hop"]["rct"]["dat"] >= 1


# ── nối dây: cơ sở chuẩn của cổng trỏ tới phép đo (không tuyên bố «bám Gamble» suông) ───────────────────────────
def test_co_so_chuan_gamble_tro_toi_phep_do():
    import g4_quality_gate as G4Q

    gamble = [b for b in G4Q.STANDARDS_BASIS if b.get("pmid") == "29260229"]
    assert len(gamble) == 1 and "tools/g4_doi_chieu_gamble.py" in gamble[0]["scope"]
