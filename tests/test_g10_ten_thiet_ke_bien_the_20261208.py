"""08/12/2026 — đề cương G10 (lượt trọn vòng mn10 của thử nghiệm một nhánh) khai SAI thiết kế và mức KTC:

(1) G1 chép nhãn của mã chuỗi «Nghiên cứu Đoàn hệ (Cohort)» cho `single_arm` và `quasi_experimental` (hai biến thể
    CAN THIỆP chưa có `nhan_thiet_ke`) ⇒ G3/G7/G8/G10 khai một thử nghiệm can thiệp là thuần tập quan sát. Sửa tại
    nguồn: sổ biến thể khai nhãn riêng (như trước–sau/ITS), G1 `_ap_chuan_bao_cao_de_tai` chép, cổng sau chép G1.
(2) Ma trận truy xuất G10 ghi cứng «95% CI/KTC 95%» trong khi KTC chính của Simon là 90% (SAP §4 «Trình bày»).
    `quyet_dinh_da_chot` rút «estimate_presentation» khi SAP §4 nêu mức KTC khác 95%; G10 dùng câu đó.

Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import quyet_dinh_da_chot as QD  # noqa: E402
import run_g1_auto as G1A  # noqa: E402
import run_g10_assemble as G10  # noqa: E402

_NHAN_COHORT = "Nghiên cứu Đoàn hệ (Cohort)"


def _meta(ma):
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": ma}}}}


# ── (1) nhãn thiết kế G1 của biến thể can thiệp
@pytest.mark.parametrize("ma, cum", [
    ("single_arm", "Thử nghiệm can thiệp một nhánh"),
    ("quasi_experimental", "Nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên"),
])
def test_g1_nhan_thiet_ke_bien_the_can_thiep(ma, cum):
    d = {"primary": _NHAN_COHORT}
    G1A._ap_chuan_bao_cao_de_tai(d, "cohort", _meta(ma))
    assert d["primary"].startswith(cum) and "Cohort" not in d["primary"], d


@pytest.mark.parametrize("ma", ["competing_risks", "propensity_weighting"])
def test_bien_the_phan_tich_tren_thuan_tap_giu_nhan_chuoi(ma):
    # biến thể PHÂN TÍCH trên đúng thiết kế thuần tập — nhãn mã chuỗi vẫn đúng sự thật, không đổi
    d = {"primary": _NHAN_COHORT}
    G1A._ap_chuan_bao_cao_de_tai(d, "cohort", _meta(ma))
    assert d["primary"] == _NHAN_COHORT


# ── (2) cách trình bày KTC của SAP §4 sang ma trận truy xuất G10
def _hd_trinh_bay(tb):
    return {"muc": {"4": {"nhan": {"Trình bày": tb}}}}


@pytest.mark.parametrize("tb, rut", [
    ("ước lượng không chệch trung vị kèm KTC 90% hai phía; tỷ lệ thô kèm KTC 95% Clopper–Pearson", True),
    ("ước lượng + 95%CI; không báo p-value đơn độc", False),
    ("ước lượng kèm KTC 95%", False),
])
def test_rut_cach_trinh_bay_chi_khi_ktc_khac_95(tb, rut, monkeypatch, tmp_path):
    monkeypatch.setattr(QD.HD, "nhan", lambda hd, so, ten: tb if (so, ten) == (4, "Trình bày") else "")
    monkeypatch.setattr(QD.HD, "doc_hop_le", lambda out_dir, study: {"gia": True})
    ra = QD.rut(tmp_path, "ZZ", {"gate_params": {}})
    assert ("estimate_presentation" in ra) is rut, ra.get("estimate_presentation")
    if rut:
        assert ra["estimate_presentation"][0] == tb


def _dong_ma_tran(meta):
    van = G10.build_traceability_matrix({"G1": {"design": {"primary": "Thử nghiệm can thiệp một nhánh"}}}, meta)
    return next(x for x in van.splitlines() if x.startswith("| Mục tiêu chung"))


def test_ma_tran_g10_dung_cach_trinh_bay_sap_khi_ktc_90():
    dong = _dong_ma_tran({"estimate_presentation": "ước lượng kèm KTC 90% hai phía | p một phía."})
    assert "ước lượng chính trình bày theo SAP §4: ước lượng kèm KTC 90% hai phía / p một phía," in dong
    assert "95% CI/KTC 95%" not in dong
    assert dong.count("|") == 7  # «|» của câu SAP không làm vỡ bảng (6 cột ⇒ 7 vạch)


def test_ma_tran_g10_mac_dinh_95_khi_sap_khong_khai():
    assert "mô tả + ước lượng chính kèm 95% CI/KTC 95%, không p-value đơn độc" in _dong_ma_tran({})
