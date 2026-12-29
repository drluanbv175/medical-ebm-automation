"""cau_noi_r — khoảng tin cậy của gán đa trị (Bảng 5): dung sai phải gồm phần Python đã làm tròn (26/12/2026).

Kịch bản giả lập `cohort_cox` trên máy có R báo «✗ LỆCH» ở ba phân tích dù hai phần mềm ra cùng số: Python ghi HR
1,003 [0,984; 1,022], R cho 1,00267 [0,98410; 1,02160]. Mọi con số dưới đây chép từ bản ghi đối chiếu của lượt đó.
Ngoại tuyến, không cần R.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cau_noi_r as R  # noqa: E402

Z = 1.959963984540054


def _dong(khoa: str, mo_hinh: str, uoc: float, ktc: list, r_uoc: float, r_ktc: list, mcse: float = 0.0) -> dict:
    """Một dòng đối chiếu Bảng 5: Python ghi `uoc`, `ktc` đã làm tròn; b, se để nguyên như R (hai phía cùng số)."""
    log = math.log if mo_hinh != "linear_mi" else float
    b, se = log(r_uoc), (log(r_ktc[1]) - log(r_ktc[0])) / (2 * Z) if min(r_ktc) > 0 or log is float else 0.7
    do = {"p": 0.5, "b": b, "se": se, "mcse": mcse, "ps_trong": se ** 2 - 21 * mcse ** 2, "sd_ps_trong": 0.0}
    mi = {"model": mo_hinh, "n_imputations": 20, "n_total": 3355,
          "results": [{"variable": "tuoi", khoa: uoc, "CI_95": ktc, **do}]}
    r = {"mi": {"m": 20, "n": 3355, "suy_luan": "z", "he_so": {"tuoi": {"uoc_luong": r_uoc, "ci": r_ktc, **do}}}}
    ds = R._mi({"multiple_imputation": mi}, r, {})
    assert len(ds) == 1, ds
    return ds[0]


@pytest.mark.parametrize("uoc, ktc, r_uoc, r_ktc", [
    (1.015, [0.984, 1.046], 1.01484538200625, [0.984323569033933, 1.04631361249454]),
    (1.003, [0.984, 1.022], 1.00267478380657, [0.984100784081998, 1.02159935074067]),
    (0.998, [0.974, 1.022], 0.997774287519798, [0.974389880480044, 1.02171989752723]),
])
def test_hr_chi_khac_nhau_vi_lam_tron_ba_chu_so_thi_khop(uoc, ktc, r_uoc, r_ktc):
    d = _dong("HR", "cox_mi", uoc, ktc, r_uoc, r_ktc)
    assert d["trang_thai"] == "khop", d
    assert "làm tròn" in d["ghi_chu"]


def test_lech_that_vuot_phan_lam_tron_van_la_lech():
    d = _dong("HR", "cox_mi", 1.003, [0.984, 1.024], 1.00267478380657, [0.984100784081998, 1.02159935074067])
    assert d["trang_thai"] == "lech" and d["kiem"]["ci"] is False, d


def test_pr_ghi_bon_chu_so_nen_khong_duoc_huong_dung_sai_cua_hr():
    """Cùng độ chênh 0,0004 như ca HR ở trên: PR ghi bốn chữ số lẻ nên đó là lệch thật."""
    d = _dong("PR_adj", "poisson_hc0_mi", 1.0027, [0.9841, 1.0220], 1.00267478380657,
              [0.984100784081998, 1.02159935074067])
    assert d["trang_thai"] == "lech", d
    d = _dong("PR_adj", "poisson_hc0_mi", 1.0027, [0.9841, 1.0216], 1.00267478380657,
              [0.984100784081998, 1.02159935074067])
    assert d["trang_thai"] == "khop", d


def test_can_nho_thi_phan_lam_tron_chia_cho_tri_so_can():
    """HR 0,010 [0,002; 0,050]: nửa đơn vị làm tròn là 0,0005/0,002 = 25 % của cận dưới trên thang log."""
    d = _dong("HR", "cox_mi", 0.010, [0.002, 0.050], 0.0102, [0.00208, 0.05002])
    assert d["trang_thai"] == "khop", d


def test_beta_tuyen_tinh_so_tren_thang_goc():
    d = _dong("beta", "linear_mi", 0.0031, [0.0012, 0.005], 0.00312, [0.00124, 0.00500])
    assert d["trang_thai"] == "khop", d
    d = _dong("beta", "linear_mi", 0.0031, [0.0012, 0.0054], 0.00312, [0.00124, 0.00500])
    assert d["trang_thai"] == "lech", d


def test_can_duoi_lam_tron_thanh_khong_thi_van_so_duoc():
    """Python ghi cận dưới 0,000: không lấy log được, so trên thang tỷ số thay vì sập."""
    d = _dong("HR", "cox_mi", 0.01, [0.0, 0.5], 0.01, [0.0004, 0.5])
    assert d["kiem"]["ci"] is True, d
    d = _dong("HR", "cox_mi", 0.01, [0.0, 0.5], 0.01, [0.0012, 0.5])
    assert d["kiem"]["ci"] is False, d
