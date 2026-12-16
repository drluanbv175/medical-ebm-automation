"""CONSORT-Outcomes 2022 (JAMA 2022;328:2252-64, PMID 36511921) — chỉ số phân tích + cách tổng hợp của kết cục chính.

Thêm 15/12/2026.

Trước đó K18 mục 14 CONSORT 2025 ghi tiêu chí «biến đo, thước đo, cách tổng hợp, thời điểm» mà yếu tố chỉ đo kết cục
chính/phụ và thời điểm; G1 không chốt chỉ số phân tích (giá trị cuối/thay đổi/thời gian đến biến cố) và cách tổng hợp
(trung bình/trung vị/tỷ lệ) ⇒ cửa cho báo cáo chọn lọc kết cục.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC / "tests"))

import g1_quality_gate as G1Q  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import ket_cuc_consort as KCC  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
from test_g1_quality_gate import _build_case, _chot_g1, _confirmed_meta, _design, _evaluate  # noqa: E402

KC_LIEN_TUC = {"name": "Huyết áp tâm thu", "measure": "Trung bình 2 lần đo (mmHg)", "timepoint": "Tháng 6",
               "type": "liên tục"}


def _m(po: dict) -> dict:
    return {"gate_params": {"G1": {"primary_outcome": po}}}


def test_chi_ap_dung_chuoi_rct():
    assert KCC.ap_dung("rct") and not KCC.ap_dung("cohort") and not KCC.ap_dung(None)
    assert KCC.kiem(_m(KC_LIEN_TUC), "cohort") == []


def test_nhi_phan_co_san_theo_dinh_nghia():
    m = _m(dict(KC_LIEN_TUC, type="nhị phân"))
    assert KCC.kiem(m, "rct") == []
    assert KCC.thanh_phan(m) == (KCC.NHI_PHAN["analysis_metric"], KCC.NHI_PHAN["aggregation"])


def test_lien_tuc_chua_khai_bi_bat_ca_hai():
    loi = KCC.kiem(_m(KC_LIEN_TUC), "rct")
    assert len(loi) == 2 and any("analysis_metric" in x for x in loi) and any("aggregation" in x for x in loi)


def test_khai_du_thi_dat_va_chep_dung():
    m = _m(dict(KC_LIEN_TUC, analysis_metric="thay đổi so với ban đầu", aggregation="trung bình"))
    assert KCC.kiem(m, "rct") == []
    assert KCC.dong_ban_thao(m, "rct") == "chỉ số phân tích: thay đổi so với ban đầu; cách tổng hợp: trung bình"


def test_o_can_dien_bi_bat():
    m = _m(dict(KC_LIEN_TUC, analysis_metric="[CẦN — PI chốt]", aggregation="trung vị"))
    loi = KCC.kiem(m, "rct")
    assert len(loi) == 1 and "còn ô trống" in loi[0]


def test_khai_o_cap_goc_meta_cung_doc_duoc():
    m = {"primary_outcome": dict(KC_LIEN_TUC, analysis_metric="giá trị cuối", aggregation="trung bình")}
    assert KCC.kiem(m, "rct") == []


def test_chua_du_thi_khong_viet_dong_ban_thao():
    assert KCC.dong_ban_thao(_m(KC_LIEN_TUC), "rct") == ""
    assert KCC.dong_ban_thao(_m(dict(KC_LIEN_TUC, type="nhị phân")), "cohort") == ""


# ── G1-HUMAN-02 ────────────────────────────────────────────────────────────────────────────────────────────────────
def _g1_human_02(tmp_path, meta):
    r = _evaluate(_build_case(tmp_path, meta=_chot_g1(meta, _design())))
    return next(k for k in r["human_criteria"] if k["id"] == "G1-HUMAN-02")


def test_g1_thu_nghiem_chua_khai_la_review(tmp_path):
    meta = _confirmed_meta()
    po = meta["gate_params"]["G1"]["primary_outcome"]
    po.pop("analysis_metric"), po.pop("aggregation")
    k = _g1_human_02(tmp_path, meta)
    assert k["status"] == "REVIEW" and "analysis_metric" in k["evidence"] and "CONSORT-Outcomes" in k["action"]


def test_g1_thu_nghiem_khai_du_la_pass(tmp_path):
    assert _g1_human_02(tmp_path, _confirmed_meta())["status"] == "PASS"


def test_co_so_chuan_g1_g7():
    for basis in (G1Q._STANDARDS_BASIS, G7Q._STANDARDS_BASIS):
        assert any(c.get("standard") == KCC.VERSION and c.get("pmid") == KCC.PMID for c in basis)


# ── K18 CONSORT 2025 mục 14 + G7 ───────────────────────────────────────────────────────────────────────────────────
def _yeu_to_muc_14() -> list:
    muc = TB._CONSORT["14"]
    return [y for y in muc[2]]


def test_k18_muc_14_do_chi_so_phan_tich_va_cach_tong_hop():
    import re

    ten = {y.ten: y for y in _yeu_to_muc_14()}
    assert "chỉ số phân tích" in ten and "cách tổng hợp" in ten
    dong = "Kết cục chính định trước — " + KCC.dong_ban_thao(
        _m(dict(KC_LIEN_TUC, analysis_metric="giá trị cuối", aggregation="trung bình")), "rct")
    for nhan in ("chỉ số phân tích", "cách tổng hợp"):
        assert re.search(ten[nhan].mau, dong, re.IGNORECASE), nhan


def test_g7_bo_sinh_chen_dong_vao_khoi_ket_cuc():
    src = (GOC / "tools" / "run_g7_auto.py").read_text(encoding="utf-8")
    dong = [d.strip() for d in src.splitlines() if not d.strip().startswith("#")]
    assert "ket_cuc_consort=KCC.dong_ban_thao(_doc_meta_g7(out_dir), design_code)," in dong
    assert ('f"\\n*Kết cục chính định trước — {ket_cuc_consort}.*" if ket_cuc_consort else ""), '
            'outcome_secondary_block),') in dong


def test_gia_lap_rct_khong_nhi_phan_da_khai():
    import gia_lap_bien_the_kho as K

    for ma, kb in K.kich_ban_kho().items():
        if kb.get("thiet_ke") == "rct":
            assert KCC.kiem({"gate_params": {"G1": kb["pi"]["G1"]}}, "rct") == [], ma


def test_so_quy_chuan_va_so_pham_vi():
    so = json.loads((GOC / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))
    muc = next(m for m in so["chuan"] if m.get("ma") == "CONSORT-OUTCOMES-2022")
    assert muc["pmid"] == [KCC.PMID] and muc["ap_dung_cong"] == ["G1", "G7"]
    assert muc["phien_ban_trong_ma"] == [{"tep": "tools/ket_cuc_consort.py", "chuoi": KCC.VERSION}]
    pv = (GOC / "config" / "pham_vi_loai_nghien_cuu.json").read_text(encoding="utf-8")
    assert '{"ma_so": "CONSORT-OUTCOMES-2022", "cong": ["G1", "G7"]}' in pv
