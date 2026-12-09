"""Bộ tính cỡ mẫu CHUỖI CA theo độ chính xác (việc 3 — 08/12/2026).

Chuỗi ca không có nhóm so sánh, không kiểm định giả thuyết ⇒ cỡ mẫu theo ĐỘ CHÍNH XÁC của ước lượng tỷ lệ kết cục
chính (Rothman & Greenland 2018, PMID 29912015) với KTC score Wilson (Newcombe 1998, PMID 9595616) — đúng khoảng G6
báo. Trước bộ tính này `co_mau` của chuỗi ca là ⚪ (thống kê viên tự tính, máy không đo lại được).

Đối chiếu ngoài: `statsmodels.stats.proportion.proportion_confint(method="wilson")` — thư viện độc lập với công thức
viết tay của mô-đun.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402

from tests.test_bien_the_thiet_ke_20261201 import THAM_SO_HOP_LE, _khoi, _meta  # noqa: E402

THAM_SO = THAM_SO_HOP_LE["case_series"]["tham_so"]


# ═══════════════════════════════ công thức Wilson ═══════════════════════════════

@pytest.mark.parametrize("n, p", [(10, 0.1), (30, 0.5), (78, 0.3), (77, 0.3), (200, 0.05), (1000, 0.92)])
def test_wilson_khop_statsmodels_tung_chu_so(n, p):
    """KTC Wilson của mô-đun = statsmodels khi số đáp ứng đúng bằng n·p (chọn n, p cho n·p nguyên)."""
    sm = pytest.importorskip("statsmodels.stats.proportion")
    k = round(n * p)
    p_that = k / n
    duoi, tren = sm.proportion_confint(k, n, alpha=0.05, method="wilson")
    d_mo, t_mo = CMB.khoang_wilson(n, p_that, 0.05)
    assert d_mo == pytest.approx(duoi, abs=1e-12) and t_mo == pytest.approx(tren, abs=1e-12)
    assert CMB.nua_do_rong_wilson(n, p_that, 0.05) == pytest.approx((tren - duoi) / 2, abs=1e-12)


def test_wilson_cong_thuc_tuong_minh():
    """Nửa độ rộng = z/(1 + z²/n) · √(p(1 − p)/n + z²/(4n²)) — tính tay với z = 1,959963984540054."""
    z, n, p = 1.959963984540054, 50, 0.2
    tay = z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    assert CMB.nua_do_rong_wilson(n, p) == pytest.approx(tay, rel=1e-12)


# ═══════════════════════════════ N nhỏ nhất ═══════════════════════════════

def test_ca_chuan_p03_d01_ra_78_ca():
    kq = CMB.co_mau_chuoi_ca(0.3, 0.1)
    assert kq["n"] == 78
    assert CMB.nua_do_rong_wilson(77, 0.3) > 0.1 >= CMB.nua_do_rong_wilson(78, 0.3)
    assert kq["nua_do_rong"] == pytest.approx(CMB.nua_do_rong_wilson(78, 0.3))
    duoi, tren = kq["khoang"]
    assert 0.20 < duoi < 0.22 and 0.40 < tren < 0.42


@pytest.mark.parametrize("p, d", [(0.3, 0.1), (0.5, 0.05), (0.1, 0.15), (0.05, 0.03), (0.8, 0.08), (0.02, 0.2)])
def test_n_la_nho_nhat_va_moi_n_lon_hon_deu_dat(p, d):
    """Tính chất định nghĩa: N đạt, N − 1 không đạt, và mọi n trong (N, N + 50] cũng đạt."""
    n = CMB.co_mau_chuoi_ca(p, d)["n"]
    assert CMB.nua_do_rong_wilson(n, p) <= d
    assert n == 2 or any(CMB.nua_do_rong_wilson(m, p) > d for m in range(n - 1, n + 50))
    assert all(CMB.nua_do_rong_wilson(m, p) <= d for m in range(n, n + 51))


@pytest.mark.parametrize("alpha", [0.05, 0.01, 0.10])
def test_nua_do_rong_giam_ngat_theo_n(alpha):
    """Cơ sở của phép quét «n đầu tiên đạt là nhỏ nhất»: h(n) giảm ngặt với mọi p trong (0, 1) — dấu h′(n) là dấu của
    p(1 − p)(z² − n) − z²/2 < 0. Kiểm trên lưới p 0,01…0,99 và n 2…2000."""
    for pi in range(1, 100):
        p = pi / 100
        h = [CMB.nua_do_rong_wilson(n, p, alpha) for n in range(2, 2001)]
        assert all(b < a for a, b in zip(h, h[1:])), p


def test_kct_hep_hon_thi_n_lon_hon_va_alpha_nho_hon_thi_n_lon_hon():
    assert CMB.co_mau_chuoi_ca(0.3, 0.08)["n"] > CMB.co_mau_chuoi_ca(0.3, 0.1)["n"]
    assert CMB.co_mau_chuoi_ca(0.3, 0.1, alpha=0.01)["n"] > CMB.co_mau_chuoi_ca(0.3, 0.1)["n"]


@pytest.mark.parametrize("p, d, a", [(0, 0.1, 0.05), (1, 0.1, 0.05), (0.3, 0, 0.05), (0.3, 0.5, 0.05),
                                     (0.3, 0.1, 0), (0.3, 0.1, 1)])
def test_tham_so_ngoai_mien_bi_tu_choi(p, d, a):
    with pytest.raises(ValueError):
        CMB.co_mau_chuoi_ca(p, d, a)


# ═══════════════════════════════ nhánh `tinh` ═══════════════════════════════

def test_tinh_mo_ta_va_can_co():
    r = CMB.tinh("case_series", THAM_SO)
    assert r["loi"] == [] and r["can_co"] == ["78 ca"]
    # K17 STROBE 10 đọc «công thức/lực mẫu» để nhận phương pháp tính cỡ mẫu — câu phải nói rõ thay cho lực
    assert "công thức độ chính xác (Rothman & Greenland 2018) thay cho lực mẫu" in r["mo_ta"]
    assert "score Wilson (Newcombe 1998)" in r["mo_ta"] and "±9,97%" in r["mo_ta"]


def test_tinh_n_khai_thieu_thi_loi_co_hai_chu_so_thap_phan():
    r = CMB.tinh("case_series", {**THAM_SO, "n": 77})
    assert r["loi"] == ["n=77 ca chỉ cho nửa độ rộng KTC 95% ±10,03% > ±10,00% (Wilson) — cần ≥ 78 ca"]
    assert r["ket_qua"]["n"] == 77 and r["can_co"] == ["77 ca"]
    assert CMB.tinh("case_series", {**THAM_SO, "n": 60})["loi"][0].endswith("cần ≥ 78 ca")


def test_tinh_n_khai_du_thi_bao_dung_n_khai():
    r = CMB.tinh("case_series", {**THAM_SO, "n": 120})
    assert r["loi"] == [] and r["can_co"] == ["120 ca"]
    assert r["ket_qua"]["nua_do_rong"] == pytest.approx(CMB.nua_do_rong_wilson(120, 0.3))


@pytest.mark.parametrize("ts, chuoi", [
    ({"nua_do_rong": 0.1}, "«ty_le_ky_vong»"),
    ({"ty_le_ky_vong": 0.3}, "«nua_do_rong»"),
    ({"ty_le_ky_vong": "ba mươi phần trăm", "nua_do_rong": 0.1}, "«ty_le_ky_vong»"),
    ({"ty_le_ky_vong": 1.3, "nua_do_rong": 0.1}, "bộ tính không chạy được"),
    ({"ty_le_ky_vong": 0.3, "nua_do_rong": 0.1, "n": 50.5}, "số nguyên ≥ 2"),
    ({"ty_le_ky_vong": 0.3, "nua_do_rong": 0.1, "n": 1}, "số nguyên ≥ 2"),
])
def test_tinh_tham_so_loi(ts, chuoi):
    r = CMB.tinh("case_series", ts)
    assert r["ket_qua"] is None and any(chuoi in x for x in r["loi"]), r["loi"]


# ═══════════════════════════════ G3 (n_toi_thieu) ═══════════════════════════════

def test_n_toi_thieu_bo_so_khai_va_bo_qua_luc():
    """N tối thiểu bỏ n đã khai; lực do G3 truyền không có nghĩa với cỡ mẫu theo độ chính xác ⇒ không đổi N."""
    a = CMB.n_toi_thieu("case_series", {**THAM_SO, "n": 500})
    assert a["n"] == 78 and a["loi"] == [] and not a["chua_do"] and a["so_nhom"] == 1
    assert "Rothman & Greenland 2018, PMID 29912015" in a["nguon"] and "PMID 9595616" in a["nguon"]
    assert CMB.n_toi_thieu("case_series", THAM_SO, luc=0.9)["n"] == 78


def test_n_toi_thieu_he_so_do_nhay_thu_hep_kct():
    """Hệ số độ nhạy nhân nửa độ rộng: 0,8 ⇒ d 0,08 ⇒ N lớn hơn (cùng chiều «hiệu ứng nhỏ hơn» của bộ tính theo lực)."""
    assert CMB.n_toi_thieu("case_series", THAM_SO, he_so=0.8)["n"] == CMB.co_mau_chuoi_ca(0.3, 0.08)["n"]


def test_chuoi_ca_khong_con_trong_danh_sach_chua_co_bo_tinh():
    assert "case_series" in CMB.BIEN_THE_CO_BO_TINH and "case_series" not in CMB.BIEN_THE_CHUA_CO_BO_TINH
    assert BT.BIEN_THE["case_series"]["co_mau"] == "rieng"


# ═══════════════════════════════ G1-AUTO-02f tính lại ═══════════════════════════════

def test_khoi_chuoi_ca_hop_le_va_ket_qua_lech_bi_bat():
    assert BT.kiem(_meta(_khoi("case_series"))) == []
    k = _khoi("case_series")
    k["co_mau"]["ket_qua"] = "60 ca liên tiếp"
    assert any("78 ca" in x for x in BT.kiem(_meta(k))), BT.kiem(_meta(k))
    k = _khoi("case_series")
    del k["co_mau"]["tham_so"]
    assert any("«tham_so»" in x for x in BT.kiem(_meta(k)))
