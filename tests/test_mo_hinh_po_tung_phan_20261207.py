"""Tỷ lệ odds TỪNG PHẦN — cách xử lý SAP §5 định trước khi Brant bác bỏ (07/12/2026, việc 2 — G6 phương án (b)).

Bác sĩ duyệt nguyên văn 05/12/2026: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị …».
Trước bản này `gia_dinh_mo_hinh.XU_LY["partial_po"]` = chưa chạy được ⇒ vi phạm Brant trên dữ liệu thật bị CHẶN dù
SAP định trước.

Test khoá:
  • ĐÚNG SỐ: khớp R `ordinal::clm(y ~ tuoi, nominal = ~ g)` (giá trị ghim, chạy R 07/12/2026 — kịch bản ở
    `_R_THAM_CHIEU`) tới 1e-4; không thả biến ⇒ trùng khít statsmodels OrderedModel (độc lập lẫn sandwich theo cụm);
  • LUẬT định trước: thả biến có Brant riêng p < 0,05; không xác định được ⇒ lỗi (không tự thả hết);
  • RÀO: xác suất không đơn điệu ⇒ lỗi, không báo ước lượng; mã cờ lạ ⇒ dừng;
  • NỐI DÂY: ordinal_model → tóm tắt → G6-AUTO-15 (đã xử lý ⇔ khối hợp lệ) → chay_sap_g6 kiem hai chiều với SAP → G7 in
    OR theo ngưỡng (lỗi ⇒ ô [CẦN THỐNG KÊ VIÊN]).
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import chay_sap_g6 as CS  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import mo_hinh_po_tung_phan as M  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

_R_THAM_CHIEU = """suppressMessages(library(ordinal)); d <- read.csv("d.csv"); d$y <- factor(d$y, ordered=TRUE)
f <- clm(y ~ tuoi, nominal = ~ g, data = d); logLik(f); coef(f); sqrt(diag(vcov(f)))"""
#: R 4.x + ordinal (07/12/2026) trên dữ liệu `_du_lieu()` — γ_j của bộ máy = −τ_j (hệ số nominal của clm)
R_LL = -752.492569
R_THETA = (0.644601, 2.163063, 3.205168)
R_GAMMA = (0.146230, 1.057050, 1.628897)
R_SE_GAMMA = (0.187593, 0.170665, 0.192685)
R_TUOI, R_SE_TUOI = 0.032603, 0.007928


def _du_lieu(vi_pham: bool = True, n: int = 600, hat: int = 20261207) -> pd.DataFrame:
    """Dữ liệu thứ bậc 4 mức; vi_pham ⇒ tác động của g khác nhau theo ngưỡng (vi phạm tỷ lệ odds)."""
    rng = np.random.default_rng(hat)
    g = rng.integers(0, 2, n)
    tuoi = rng.normal(50, 10, n)
    cum = rng.integers(0, 30, n)
    theta = np.array([-1.0, 0.3, 1.5])
    tac = [0.2, 0.9, 1.6] if vi_pham else [0.9, 0.9, 0.9]
    eta = theta[None, :] - 0.03 * (tuoi - 50)[:, None] - np.outer(g, tac)
    F = 1 / (1 + np.exp(-eta))
    p = np.diff(np.hstack([np.zeros((n, 1)), F, np.ones((n, 1))]), axis=1)
    y = 1 + (rng.random(n)[:, None] > np.cumsum(p, axis=1)[:, :-1]).sum(axis=1)
    return pd.DataFrame({"y": y, "g": g, "tuoi": tuoi, "cum": cum})


@pytest.fixture(scope="module")
def d():
    return _du_lieu()


# ───────────────────────────────────────────────────────────────────────────── ĐÚNG SỐ
def test_khop_r_clm_nominal(d):
    k = M.phan_tich(d["y"], d[["g", "tuoi"]].astype(float), ["g"])
    assert k["log_likelihood"] == pytest.approx(R_LL, abs=1e-3) and k["hoi_tu"] is True and "khong_hoi_tu" not in k
    assert [x["theta"] for x in k["nguong"]] == pytest.approx(R_THETA, abs=1e-4)
    chung, (tha,) = [r for r in k["results"] if r["ty_le_odds_chung"]], [r for r in k["results"]
                                                                        if not r["ty_le_odds_chung"]]
    assert tha["variable"] == "g" and [t["nguong"] for t in tha["theo_nguong"]] == ["Y > 1", "Y > 2", "Y > 3"]
    assert [t["he_so"] for t in tha["theo_nguong"]] == pytest.approx(R_GAMMA, abs=1e-4)
    assert [t["se"] for t in tha["theo_nguong"]] == pytest.approx(R_SE_GAMMA, abs=1e-4)
    assert chung[0]["he_so"] == pytest.approx(R_TUOI, abs=1e-5) and chung[0]["se"] == pytest.approx(R_SE_TUOI, abs=1e-5)
    assert tha["wald_bang_nhau"]["df"] == 2 and tha["wald_bang_nhau"]["p"] < 0.001


@pytest.mark.parametrize("co_cum", [False, True])
def test_khong_tha_bien_trung_khit_ordered_model(d, co_cum):
    from statsmodels.miscmodels.ordinal_model import OrderedModel
    X = d[["g", "tuoi"]].astype(float)
    kw = ({"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(d["cum"])[0]}, "use_t": True} if co_cum else {})
    om = OrderedModel(pd.Series(pd.Categorical(d["y"], ordered=True)), X, distr="logit").fit(
        method="bfgs", disp=False, maxiter=2000, **kw)
    k = M.phan_tich(d["y"], X, [], cum=d["cum"] if co_cum else None)
    assert k["log_likelihood"] == pytest.approx(om.llf, abs=1e-3)
    assert [r["he_so"] for r in k["results"]] == pytest.approx(list(om.params[:2]), abs=1e-4)
    assert [r["se"] for r in k["results"]] == pytest.approx(list(om.bse[:2]), abs=1e-4)
    assert k["cov_type"] == ("cluster" if co_cum else "nonrobust")


# ───────────────────────────────────────────────────────────────────────────── LUẬT + RÀO
def test_luat_tha_bien_theo_brant_rieng():
    br = {"tong": {"p": 0.001}, "theo_bien": {"g": {"p": 0.0001}, "tuoi": {"p": 0.5}}}
    assert M.bien_tha_theo_brant(br, ["g", "tuoi"]) == {"bien": ["g"], "loi": None}
    khong = M.bien_tha_theo_brant({"tong": {"p": 0.01}, "theo_bien": {"g": {"p": 0.2}}}, ["g"])
    assert khong["bien"] == [] and "không tự thả" in khong["loi"]
    assert M.bien_tha_theo_brant({"loi": "x"}, ["g"])["loi"]


def test_xac_suat_khong_don_dieu_thi_loi_khong_bao_uoc_luong(d, monkeypatch):
    monkeypatch.setattr(M, "XS_TOI_THIEU", 0.5)  # mọi quan sát có mức xác suất ≤ 0,5 ⇒ coi như không hợp lệ
    k = M.phan_tich(d["y"], d[["g", "tuoi"]].astype(float), ["g"])
    assert "error" in k and "không đơn điệu" in k["error"] and "results" not in k


def test_co_la_thi_dung():
    with pytest.raises(SystemExit):
        RSA.xu_ly_gia_dinh_cli("partial_po,nhi_thuc_am")  # nhị thức âm: SAP đọc được, cờ bộ máy chưa nhận
    assert RSA.xu_ly_gia_dinh_cli("partial_po") == {"partial_po"} and RSA.xu_ly_gia_dinh_cli(None) == set()
    assert RSA.xu_ly_gia_dinh_cli("partial_po,cox_thoi_gian") == {"partial_po", "cox_thoi_gian"}


# ───────────────────────────────────────────────────────────────────────────── NỐI DÂY G6 → G6-AUTO-15
def _sap(xu_ly):
    return {"co_truong": True, "xu_ly": xu_ly, "o_trong": False, "bien_co_hiem": None}


def test_ordinal_model_chay_po_tung_phan_va_g6_auto_15_dat(d):
    od = RSA.ordinal_model(d, "y", "g", ["tuoi"], po_tung_phan=True)
    pp = od["po_tung_phan"]
    assert pp["bien_tha"] == ["g"] and pp["results"]
    k = GD.khoi_tu_sap({"ordinal": od}, _sap(["partial_po"]))
    (b,) = [x for x in k["kiem"] if x["kiem"] == "ty_le_odds"]
    assert (b["ket_qua"], b["xu_ly_da_chay"]) == ("vi_pham", "partial_po") and k["dat"] is True
    assert "Tỷ lệ odds từng phần" in RSA.format_ordinal_text(od)
    # gỡ khối ⇒ vi phạm chưa được xử lý ⇒ chặn
    od2 = {k_: v for k_, v in od.items() if k_ != "po_tung_phan"}
    assert GD.khoi_tu_sap({"ordinal": od2}, _sap(["partial_po"]))["dat"] is False
    # SAP không định trước ⇒ chặn dù bộ máy đã chạy
    assert GD.khoi_tu_sap({"ordinal": od}, _sap([]))["dat"] is False


def test_brant_giu_thi_khong_can_mo_hinh_tung_phan():
    od = RSA.ordinal_model(_du_lieu(vi_pham=False, hat=7), "y", "g", ["tuoi"], po_tung_phan=True)
    assert od["brant"]["tong"]["p"] >= 0.05 and od["po_tung_phan"]["khong_can"] is True
    assert G7._khoi_po_tung_phan_g7(od["po_tung_phan"], "[N]") == []


def test_khoi_loi_khong_duoc_coi_la_da_xu_ly():
    od = {"model": "ordinal_logit_po", "brant": {"tong": {"p": 0.001}}, "po_tung_phan": {"error": "Hessian suy biến"}}
    (b,) = GD.chan_doan({"ordinal": od})[:1]
    assert b["xu_ly_da_chay"] is None and "Hessian suy biến" in b["ghi_chu"]


@pytest.mark.parametrize("pp", [{"khong_hoi_tu": True, "results": {"g": {}}}, {"results": {}}, {"khong_can": True}])
def test_khoi_khong_hoi_tu_rong_hoac_khong_can_khong_duoc_coi_la_da_xu_ly(pp):
    # Brant bác bỏ mà khối không có kết quả hội tụ ⇒ vi phạm CHƯA được xử lý (không tin khối rỗng/không hội tụ).
    od = {"model": "ordinal_logit_po", "brant": {"tong": {"p": 0.001}}, "po_tung_phan": pp}
    (b,) = GD.chan_doan({"ordinal": od})[:1]
    assert b["xu_ly_da_chay"] is None and "không có kết quả hội tụ" in b["ghi_chu"]


# ───────────────────────────────────────────────────────────────────────────── chay_sap_g6 ↔ SAP
def _ds(xu_ly=None):
    ts = {"outcome": "y", "group": "g", "outcome_type": "ordinal"}
    if xu_ly is not None:
        ts["xu_ly_gia_dinh"] = xu_ly
    return [{"id": "chinh", "vai": "chinh", "tham_so": ts}]


def test_kiem_dac_ta_hai_chieu_voi_sap():
    sap_po = {"noi_dung": {"gia_dinh": {"xu_ly": ["partial_po"], "o_trong": False}}}
    sap_khong = {"noi_dung": {"gia_dinh": {"xu_ly": [], "o_trong": False}}}
    assert "không khai xu_ly_gia_dinh" in CS.kiem_xu_ly_gia_dinh_sap(_ds(), sap_po)[0]
    assert "không định trước" in CS.kiem_xu_ly_gia_dinh_sap(_ds(["partial_po"]), sap_khong)[0]
    assert CS.kiem_xu_ly_gia_dinh_sap(_ds(["partial_po"]), sap_po) == []
    assert CS._kiem_gia_tri("xu_ly_gia_dinh", "xu_ly_gd", ["partial_po"]) == []
    for sai in (["nhi_thuc_am"], ["hc3"], [], "partial_po", ["partial_po", "partial_po"]):
        assert CS._kiem_gia_tri("xu_ly_gia_dinh", "xu_ly_gd", sai), sai
    assert CS.doi_so_run_stats({"tham_so": {"xu_ly_gia_dinh": ["partial_po"]}}) == ["--xu-ly-gia-dinh", "partial_po"]


# ───────────────────────────────────────────────────────────────────────────── G7
def test_g7_in_or_theo_nguong_va_o_can_khi_loi(d):
    pp = M.phan_tich(d["y"], d[["g", "tuoi"]].astype(float), ["g"])
    dong = "\n".join(G7._khoi_po_tung_phan_g7(pp, "[N]"))
    assert "tỷ lệ odds từng phần" in dong and "| `g` | Y > 1 |" in dong and "| `tuoi` | chung |" in dong
    loi = G7._khoi_po_tung_phan_g7({"error": "không đơn điệu"}, "[N]")
    assert "[CẦN THỐNG KÊ VIÊN — G6 báo lỗi" in loi[0]


def test_g7_khoi_uoc_luong_chep_bang_tung_phan_tu_tom_tat(d):
    # Nối dây thật: §3 của nháp G7 đọc `ordinal.po_tung_phan` của tóm tắt G6 (không chỉ hàm dựng khối đứng riêng).
    od = RSA.ordinal_model(d, "y", "g", ["tuoi"], po_tung_phan=True)
    s3 = "\n".join(G7._khoi_uoc_luong_g6({"ordinal": od}, "G6_analysis_summary.json"))
    assert "tỷ lệ odds từng phần" in s3 and "| `g` | Y > 1 |" in s3
