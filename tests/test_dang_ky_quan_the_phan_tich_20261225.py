# -*- coding: utf-8 -*-
"""25/12/2026 — câu đăng ký, người giữ trình tự và quần thể phân tích của bài báo đọc đúng nơi đã chốt.

Đọc bài thử nghiệm giả lập như người phản biện: ngày đăng ký bác sĩ khai lúc duyệt G2 không tới bản thảo; ai giữ trình
tự ngẫu nhiên chỉ có ở đề cương; câu quần thể phân tích mang cả lời dẫn nguồn của máy («suy từ chiến lược … của estimand
G1»); lý do chọn biến đọc như một biến nữa của mô hình. Đề tài dựng tay, không PII."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402

NCT = "NCT99999999"
KY = {"registry": "ClinicalTrials.gov", "registration_id": NCT, "registration_date": "2027-02-01"}


def _de_tai(tmp_path, *, ky=None, g2=None, thiet_ke="rct", g1=None, **meta):
    od = tmp_path / "ZZTHU-DANG-KY"
    od.mkdir()
    (od / "G2_checkpoint.json").write_text(json.dumps({"design_code": thiet_ke}), encoding="utf-8", newline="\n")
    (od / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"design": thiet_ke, **(g1 or {})}, "G2": g2 or {}}, **meta}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    if ky is not None:
        (od / f"G2_A3_ETHICS_PACKAGE_{od.name}.md").write_text(
            f"# Gói đạo đức\n{G2Q.ATTESTATION_BEGIN}\n```json\n{json.dumps({'registration': ky})}\n```\n"
            f"{G2Q.ATTESTATION_END}\n", encoding="utf-8", newline="\n")
    return od


def test_noi_va_ngay_dang_ky_lay_tu_khoi_nguoi_ky_khai(tmp_path):
    od = _de_tai(tmp_path, ky=KY, g2={"registration_registry": "Nơi cũ", "registration_date": "2026-01-01"})
    assert G7._dang_ky_g7(od, NCT) == (
        f"ClinicalTrials.gov {NCT}, https://clinicaltrials.gov/study/{NCT} (đăng ký ngày 01/02/2027)")


def test_khoi_ky_noi_ve_ma_khac_thi_khong_dung(tmp_path):
    """Đổi mã đăng ký sau khi ký: ngày của mã cũ không được gán cho mã mới."""
    od = _de_tai(tmp_path, ky={**KY, "registration_id": "NCT88888888"}, g2={"registration_date": "2027-03-05"})
    cau = G7._dang_ky_g7(od, NCT)
    assert "01/02/2027" not in cau and "(đăng ký ngày 05/03/2027)" in cau


def test_chua_ky_thi_dung_study_meta(tmp_path):
    od = _de_tai(tmp_path, g2={"registration_registry": "ISRCTN", "registration_date": "20 tháng 2 năm 2027"})
    assert G7._dang_ky_g7(od, "ISRCTN12345678") == (
        "ISRCTN12345678, https://www.isrctn.com/ISRCTN12345678 (đăng ký ngày 20 tháng 2 năm 2027)")


def test_thu_nghiem_khong_suy_duoc_duong_dan_thi_de_o_cho_tac_gia(tmp_path):
    od = _de_tai(tmp_path)
    assert "[CẦN" in G7._dang_ky_g7(od, "CTRI/2027/01/000001")


def test_duong_dan_pi_khai_duoc_dung(tmp_path):
    od = _de_tai(tmp_path, g2={"registration_url": "https://ctri.nic.in/x"})
    assert G7._dang_ky_g7(od, "CTRI/2027/01/000001") == "CTRI/2027/01/000001, https://ctri.nic.in/x"


def test_nghien_cuu_quan_sat_khong_bi_doi_duong_dan(tmp_path):
    od = _de_tai(tmp_path, thiet_ke="cohort")
    assert G7._dang_ky_g7(od, "OSF abcde") == "OSF abcde"


@pytest.mark.parametrize("ma", ["[CẦN — mã đăng ký]", "Không đăng ký vì là nghiên cứu quan sát", ""])
def test_o_cho_va_khong_dang_ky_giu_nguyen(tmp_path, ma):
    assert G7._dang_ky_g7(_de_tai(tmp_path, ky=KY), ma) == ma


def test_ai_giu_trinh_tu_doc_o_study_meta(tmp_path):
    """CONSORT 2025 mục 17a, 19: G1 không có trường này, PI khai ở study_meta (cùng khoá với đề cương nộp)."""
    od = _de_tai(tmp_path, g1={"randomisation": "khối hoán vị cỡ 4–6 bằng phần mềm"},
                 allocation_access_control="Thống kê viên độc lập sinh và giữ trình tự")
    van = "\n".join(G7._khoi_rct_g7(od, {}, "superiority"))
    assert "*Kiểm soát tiếp cận trình tự:* Thống kê viên độc lập sinh và giữ trình tự.  " in van
    assert van.index("Tạo trình tự ngẫu nhiên") < van.index("Kiểm soát tiếp cận trình tự")


@pytest.mark.parametrize("sap, bai", [
    ("ITT — mọi người được ngẫu nhiên hoá, phân tích theo nhóm được phân bổ (suy từ chiến lược «treatment policy» của "
     "estimand G1); per-protocol chỉ là phân tích độ nhạy.",
     "mọi người được ngẫu nhiên hoá, phân tích theo nhóm được phân bổ (ý định điều trị)"),
    ("Mọi người đủ hai lần đo (ITT).", "Mọi người đủ hai lần đo (ý định điều trị)"),
    ("Mọi người đủ tiêu chuẩn; phân tích theo đề cương là độ nhạy", "Mọi người đủ tiêu chuẩn"),
    ("[CẦN — quần thể phân tích]", ""), ("", "")])
def test_quan_the_phan_tich_viet_cho_bai_bao(sap, bai):
    assert HD._quan_the_chinh_bai_bao(sap) == bai


def test_don_vi_cua_cau_y_dinh_dieu_tri():
    cum = {"gate_params": {"G1": {"design": "rct"}, "G3": {"icc": 0.02, "cluster_size": 20}}}
    cheo = {"gate_params": {"G1": {"design": "rct", "bien_the_thiet_ke": {"ma": "crossover"}}}}
    assert "mọi cụm được ngẫu nhiên hoá" in BTTK.cau_itt(cum)
    assert "theo trình tự được phân bổ" in BTTK.cau_itt(cheo)
    assert BTTK.cau_itt({"gate_params": {"G1": {"design": "rct"}}}) == BTTK.CAU_ITT


def test_ly_do_chon_bien_thanh_cau_rieng():
    assert (G7._tach_ly_do_bien("tuổi, giới, eGFR — lý do lâm sàng/DAG cho từng biến: nhiễu theo sơ đồ nhân quả")
            == "tuổi, giới, eGFR. Lý do chọn: nhiễu theo sơ đồ nhân quả")
    assert G7._tach_ly_do_bien("tuổi, giới, eGFR") == "tuổi, giới, eGFR"


def test_khong_ai_thieu_thi_noi_vi_sao_khong_gan():
    """G6 ghi cờ `khong_co_o_thieu`: bài phải nói vì sao phép gán đã hứa không xuất hiện."""
    sap = {"du_lieu_thieu": "Gán đa trị m = 20", "do_nhay": "ca đầy đủ; bỏ biến có nhiều ô thiếu"}
    md = {"n_complete_cases": 200, "n_total": 218}
    cau = G7._cau_khong_gan({"multiple_imputation": {"khong_co_o_thieu": True}}, md, sap)
    assert len(cau) == 1 and "ở các biến của mô hình" in cau[0] and "trùng với phân tích chính" in cau[0]
    assert G7._cau_khong_gan({"multiple_imputation": {"m": 20}}, md, sap) == []
    assert G7._cau_khong_gan({"multiple_imputation": {"khong_co_o_thieu": True}}, md, {"du_lieu_thieu": "Bỏ"}) == []


@pytest.mark.parametrize("ten, la", [
    ("Rationale and design of the ABC trial", True), ("Statistical analysis plan for the XYZ trial", True),
    ("Text messaging in hypertension: study protocol", True), ("Study design of the TAMIS trial", True),
    ("Design of the PLUS Trial", True), ("Effect of text messaging on blood pressure: a randomised trial", False),
    ("Design features of electronic reminders and adherence", False)])
def test_bai_de_cuong_chua_co_ket_qua(ten, la):
    """Bài đề cương hoặc mô tả thiết kế không có kết quả để dẫn làm bằng chứng."""
    assert SDC.la_bai_de_cuong(ten) is la


@pytest.mark.parametrize("ma, duoi", [
    ("poisson_robust_hc0", ""), ("poisson_robust_cluster", " — sai số chuẩn theo cụm"),
    ("poisson_hc0_mi", " — sau gán đa trị"), ("poisson_cluster_mi", " — sai số chuẩn theo cụm, sau gán đa trị")])
def test_tieu_de_khong_lap_ten_mo_hinh(ma, duoi):
    assert BN._duoi_ten_mo_hinh("**Mô hình đa biến Poisson sai số chuẩn vững**", ma) == duoi
    assert BN._duoi_ten_mo_hinh("**Kết quả**", ma) == f" — {BN.TEN_MO_HINH[ma]}"
