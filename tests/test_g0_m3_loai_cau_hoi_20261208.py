"""M3 khoá hệ G0 (08/12/2026) — ba loại câu hỏi mới của bảng dùng chung `skill_standards.QUESTION_TYPES`.

Hở (b) của báo cáo đánh giá cổng G0 08/12: bảng cũ chỉ có 7 loại, đề tài kinh tế y tế / thẩm định công cụ đo / sàng lọc
bị ép vào «treatment»/«descriptive» ⇒ G1 suy sai thiết kế và chuẩn báo cáo. Nguồn phương pháp (đã tra PubMed):
- «economic»    — CHEERS 2022 (Husereau 2022, PMID 35017145, doi:10.1136/bmj-2021-067975);
- «measurement» — COSMIN (Mokkink 2010, PMID 20494804; báo cáo Gagnier 2021, PMID 33818733);
- «screening»   — Wilson–Jungner (Andermann 2008, PMID 18438522).
Căn nguyên/yếu tố nguy cơ vẫn là bí danh của «harm» (không tách loại mới).
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import cua_vao_cong as CVC  # noqa: E402
import g0_quality_gate as G0Q  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import run_g1_auto as G1  # noqa: E402
import skill_standards as S  # noqa: E402
from test_g0_chuan_2026_2_20261208 import _cham, _g0_khung, _row  # noqa: E402
from test_g0_quality_gate_20260728 import _confirmed_g0_meta  # noqa: E402
from test_g1_quality_gate import _build_case, _chot_g1, _confirmed_meta, _design, _evaluate  # noqa: E402

MOI = ("economic", "measurement", "screening")


# ═══════════════════════════════ bảng dùng chung ═══════════════════════════════

@pytest.mark.parametrize("raw, ky_vong", [
    ("economic", "economic"), ("Kinh tế y tế", "economic"), ("cost-effectiveness", "economic"),
    ("health economic", "economic"), ("kinh_te", "economic"),
    ("measurement", "measurement"), ("psychometric", "measurement"), ("Thuộc tính đo lường", "measurement"),
    ("measurement properties", "measurement"),
    ("screening", "screening"), ("Sàng lọc", "screening"), ("tầm soát", "screening"),
    ("căn nguyên", "harm"), ("yếu tố nguy cơ", "harm"), ("etiology", "harm"),
])
def test_chuan_hoa_bi_danh_loai_moi(raw, ky_vong):
    assert S.chuan_hoa_question_type(raw) == ky_vong


def test_ba_loai_moi_co_trong_moi_bang():
    for q in MOI:
        assert q in S.QUESTION_TYPES
        assert q in G0Q._QUESTION_TYPES_CHAP_NHAN
        assert q in G1.QUESTION_TYPES  # --question-type choices + main() nhận loại G0 đã chốt
        assert G1Q.thiet_ke_hop_le_theo_cau_hoi(q)
    # Loại lạ vẫn KHÔNG được đoán.
    assert S.chuan_hoa_question_type("kinh tế vĩ mô") is None


def test_cua_vao_cong_nhan_loai_moi_va_neu_trong_thong_diep():
    truong = CVC.HOP_DONG_VAO["G0"]["question_type"]
    for q in MOI:
        assert truong.chuan_hoa(q) == q
        assert q in truong.hop_le


# ═══════════════════════════════ cổng G0 ═══════════════════════════════

@pytest.mark.parametrize("q", MOI)
def test_g0_human_04_nhan_loai_moi(q):
    g0 = _confirmed_g0_meta()
    g0["question_type"] = q
    assert _row(_cham(g0), "G0-HUMAN-04")["status"] == "PASS"


def test_g0_human_04_thong_diep_liet_ke_loai_moi():
    g0 = _confirmed_g0_meta()
    g0["question_type"] = "xyz"
    hanh_dong = _row(_cham(g0), "G0-HUMAN-04")
    assert hanh_dong["status"] == "REVIEW"
    assert all(q in hanh_dong["action"] for q in MOI), hanh_dong["action"]


def test_g0_sang_loc_mo_ta_phai_co_ly_do_kinh_te_va_do_luong_thi_khong():
    """Sàng lọc so với không sàng lọc là câu hỏi có so sánh ⇒ «descriptive» phải có lý do (G0-HUMAN-03); kinh tế
    (ước lượng ICER) và đo lường (ước lượng thuộc tính) không kiểm định giả thuyết ⇒ không đòi lý do."""
    def _mo_ta(q, ly_do):
        g0 = _confirmed_g0_meta()
        g0.update({"question_type": q, "test_type": "descriptive"})
        g0.pop("descriptive_justification", None)
        if ly_do:
            g0["descriptive_justification"] = "Pha thí điểm, chỉ ước lượng tỷ lệ tham gia sàng lọc"
        return _row(_cham(g0), "G0-HUMAN-03")
    assert _mo_ta("screening", False)["status"] == "REVIEW"
    assert "sàng lọc" in _mo_ta("screening", False)["action"]
    assert _mo_ta("screening", True)["status"] == "PASS"
    for q in ("economic", "measurement"):
        assert _mo_ta(q, False)["status"] == "PASS", q


def test_g0_sang_loc_khung_pcc_thi_review():
    """PCC/SPIDER là khung không so sánh — câu hỏi sàng lọc (có so sánh) phải dùng PICO/PECO (G0-HUMAN-01)."""
    g0 = _g0_khung("pcc", "screening", population="Người 50–74 tuổi", concept="Sàng lọc ung thư đại trực tràng",
                   context="Phòng khám ngoại trú")
    r = _row(_cham(g0), "G0-HUMAN-01")
    assert r["status"] == "REVIEW" and "screening" in r["evidence"]
    for q in ("economic", "measurement"):
        g0 = _g0_khung("pcc", q, population="Người lớn", concept="Khái niệm", context="Bối cảnh")
        assert "PICO/PECO" not in _row(_cham(g0), "G0-HUMAN-01")["evidence"], q


# ═══════════════════════════════ cổng G1 ═══════════════════════════════

def test_g1_bang_thiet_ke_hop_le_theo_loai_moi():
    assert G1Q.thiet_ke_hop_le_theo_cau_hoi("economic") == frozenset({"rct", "cohort", "sr_ma"})
    assert G1Q.thiet_ke_hop_le_theo_cau_hoi("measurement") == frozenset({"cross_sectional", "cohort"})
    assert G1Q.thiet_ke_hop_le_theo_cau_hoi("screening") == frozenset(
        {"rct", "cohort", "case_control", "diagnostic", "sr_ma"})
    # Bí danh đi qua cùng bảng chuẩn hoá.
    assert G1Q.thiet_ke_hop_le_theo_cau_hoi("Kinh tế y tế") == G1Q.thiet_ke_hop_le_theo_cau_hoi("economic")


def _meta_g1(qt, kinh_te=None):
    meta = _confirmed_meta()
    if kinh_te is not None:
        meta["gate_params"]["G1"]["economic_evaluation"] = kinh_te
    meta = _chot_g1(meta, _design())
    meta["gate_params"]["G0"] = {"question_type": qt}
    return meta


def test_g1_auto_02d_cau_hoi_kinh_te_doi_khai_economic_evaluation(tmp_path):
    thieu = _row(_evaluate(_build_case(tmp_path / "a", meta=_meta_g1("economic"))), "G1-AUTO-02d")
    assert thieu["status"] == "REVIEW"
    assert "economic_evaluation" in thieu["evidence"] and "CHEERS 2022" in thieu["evidence"]
    assert "economic_evaluation" in thieu["action"]
    rong = _row(_evaluate(_build_case(tmp_path / "b", meta=_meta_g1("economic", {}))), "G1-AUTO-02d")
    assert rong["status"] == "REVIEW"
    du = _meta_g1("economic", {"loai_phan_tich": "CUA", "quan_diem": "Hệ thống y tế", "khung_thoi_gian": "6 tháng"})
    assert _row(_evaluate(_build_case(tmp_path / "c", meta=du)), "G1-AUTO-02d")["status"] == "PASS"


def test_g1_auto_02d_sang_loc_va_do_luong_khong_doi_kinh_te(tmp_path):
    assert _row(_evaluate(_build_case(tmp_path / "s", meta=_meta_g1("screening"))), "G1-AUTO-02d")["status"] == "PASS"
    # Đo lường: thiết kế RCT nằm NGOÀI nhóm {cross_sectional, cohort}; PI đã ghim ⇒ REVIEW (giải trình).
    r = _row(_evaluate(_build_case(tmp_path / "m", meta=_meta_g1("measurement"))), "G1-AUTO-02d")
    assert r["status"] == "REVIEW" and "measurement" in r["evidence"]


# ═══════════════════════════════ run_g1_auto — suy thiết kế ═══════════════════════════════

@pytest.mark.parametrize("q, ma, mo_ho, chuan", [
    ("economic", "rct", True, "CHEERS 2022"),
    ("measurement", "cross_sectional", False, "COSMIN"),
    ("screening", "rct", True, "Wilson–Jungner"),
])
def test_suy_thiet_ke_cho_loai_moi(q, ma, mo_ho, chuan):
    d = G1.infer_study_design(q, {}, "Đề tài thử nghiệm hệ thống", loai_cau_hoi_da_chot=True)
    assert d["internal_code"] == ma
    assert d["ambiguous"] is mo_ho
    assert d["resolved_question_type"] == q
    assert chuan in d["rationale"]
    assert d["internal_code"] in G1Q.thiet_ke_hop_le_theo_cau_hoi(q)


def test_do_luong_tu_khoa_thuan_tap_tinh_chinh_trong_nhom():
    """Loại câu hỏi đã chốt «measurement» + tên đề tài khai thuần tập (đo lặp) ⇒ cohort (vẫn trong nhóm hợp lệ)."""
    d = G1.infer_study_design("measurement", {}, "Độ tin cậy test-retest bộ câu hỏi: nghiên cứu thuần tập",
                              loai_cau_hoi_da_chot=True)
    assert d["internal_code"] == "cohort"
    assert d["internal_code"] in G1Q.thiet_ke_hop_le_theo_cau_hoi("measurement")


def test_kinh_te_tu_khoa_ngoai_nhom_bi_bo_qua():
    """«tỷ lệ» gợi ý cắt ngang — ngoài nhóm thiết kế của câu hỏi kinh tế ⇒ bị bỏ qua, thiết kế vẫn theo loại câu hỏi."""
    d = G1.infer_study_design("economic", {}, "Chi phí–hiệu quả và tỷ lệ kiểm soát huyết áp", loai_cau_hoi_da_chot=True)
    assert d["internal_code"] in G1Q.thiet_ke_hop_le_theo_cau_hoi("economic")
    assert d["internal_code"] != "cross_sectional"


def test_mo_hinh_cu_khong_doi():
    """Bảy loại cũ giữ nguyên thiết kế suy (không hồi quy)."""
    cu = {q: G1.infer_study_design(q, {}, "Đề tài thử", loai_cau_hoi_da_chot=True)["internal_code"]
          for q in ("diagnosis", "harm", "qualitative", "descriptive")}
    assert cu == {"diagnosis": "diagnostic", "harm": "case_control", "qualitative": "qualitative",
                  "descriptive": "cross_sectional"}
    assert copy.deepcopy(G1Q._THIET_KE_HOP_LE_THEO_CAU_HOI["treatment"]) == frozenset(
        {"rct", "cohort", "case_control", "sr_ma"})
