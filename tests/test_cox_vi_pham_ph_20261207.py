"""Xử lý vi phạm nguy cơ tỷ lệ của biến nhóm — Cox hệ số theo log t + RMST (07/12/2026, G6 phương án (b)).

Bác sĩ duyệt phương án (b) của đánh giá cổng G6 (05/12/2026). Test khoá:
  • bộ máy KHỚP R (`survival::coxph(... + tt(g), tt = function(x, t, ...) x * log(t))` Efron; `print(survfit, rmean=τ)`)
    — tham chiếu ghim, sinh bằng `Rscript` 4.x trên cùng dữ liệu tất định dưới đây;
  • τ vượt thời gian theo dõi / ≠ 2 nhóm / thời gian ≤ 0 ⇒ lỗi (không báo ước lượng);
  • nối dây run_stats → khối `survival.xu_ly_ph` → G6-AUTO-15: chỉ nhận cách con SAP định trước; SAP chỉ khai phân tầng
    ⇒ chặn kèm lý do (phân tầng không xử lý được vi phạm của chính biến nhóm); Schoenfeld giữ ⇒ «không cần»;
  • hợp đồng SAP: `cach_cox_sap` tách đúng ba nhánh của mẫu `cox_thoi_gian` (không thêm nghĩa), có phủ định;
  • chay_sap_g6 đòi phân tích sống còn khai `cox_thoi_gian` khi SAP định trước; `rmst_tau` > 0 và chỉ đi cùng mã đó;
  • G7 §3 chép HR theo thời điểm + hiệu RMST; CLI thật qua cổng khoá dữ liệu ghi khối.
Dữ liệu tổng hợp, không PII. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import chay_sap_g6 as CS  # noqa: E402
import cox_vi_pham_ph as C  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.de_tai_tam import ten_tam  # noqa: E402

# R 4.x survival: coxph(Surv(t, e) ~ g + tuoi + tt(g), tt = function(x, t, ...) x * log(t)) — ties Efron (mặc định)
R_HE_SO = {"g": 1.060983, "tuoi": 0.021331}
R_SE = {"g": 0.215683, "tuoi": 0.006316}
R_GAMMA, R_SE_GAMMA, R_LL = -0.824113, 0.129729, -1354.538867
# print(summary(survfit(Surv(t, e) ~ g), rmean = τ)$table[, c("rmean", "se(rmean)")])
R_TAU_MAC_DINH = 24.42
R_RMST = {None: {"0": (9.645469060, 0.5896377603), "1": (9.225226602, 0.7133048600)},
          10.0: {"0": (6.892504099, 0.2334798825), "1": (5.404442566, 0.2896197808)}}


def _du_lieu(vi_pham: bool = True, n: int = 400, hat: int = 20261207) -> pd.DataFrame:
    """Nhóm 1 Weibull hình dạng 0,6 (nguy cơ giảm dần) so với 1,4 ⇒ vi phạm PH; `vi_pham=False` ⇒ cùng hình dạng.
    Làm tròn 2 chữ số ⇒ có thời điểm trùng (thử Efron)."""
    rng = np.random.default_rng(hat)
    g = rng.integers(0, 2, n)
    tuoi = rng.normal(60, 10, n)
    k = np.where(g == 1, 0.6, 1.4) if vi_pham else np.full(n, 1.0)
    lam = 10 * np.exp(-0.02 * (tuoi - 60)) * (np.where(g == 1, 0.7, 1.0) if not vi_pham else 1.0)
    t = lam * (-np.log(rng.uniform(size=n))) ** (1 / k)
    c = rng.uniform(2, 25, n)
    return pd.DataFrame({"t": np.round(np.minimum(t, c), 2) + 0.01, "e": (t <= c).astype(int), "g": g,
                         "tuoi": np.round(tuoi, 1)})


@pytest.fixture(scope="module")
def d() -> pd.DataFrame:
    return _du_lieu()


# ───────────────────────────────────────────────────────────────────────────── KHỚP R
def test_cox_theo_log_t_khop_r_efron(d):
    r = C.cox_he_so_theo_thoi_gian(d.t, d.e, d[["g", "tuoi"]].to_numpy(float), ["g", "tuoi"])
    assert r["hoi_tu"] and r["gradient_max"] <= C.NGUONG_GRADIENT
    for ten in R_HE_SO:
        assert r["he_so"][ten]["he_so"] == pytest.approx(R_HE_SO[ten], abs=2e-6)
        assert r["he_so"][ten]["se"] == pytest.approx(R_SE[ten], abs=2e-6)
    assert r["tuong_tac_log_t"]["he_so"] == pytest.approx(R_GAMMA, abs=2e-6)
    assert r["tuong_tac_log_t"]["se"] == pytest.approx(R_SE_GAMMA, abs=2e-6)
    assert r["log_likelihood"] == pytest.approx(R_LL, abs=1e-3)
    # HR(t) = exp(β + γ log t): γ < 0 ⇒ HR giảm dần theo thời gian
    hr = [h["HR"] for h in r["HR_theo_thoi_diem"]]
    assert hr == sorted(hr, reverse=True)


@pytest.mark.parametrize("tau", [None, 10.0])
def test_rmst_khop_r_survfit_rmean(d, tau):
    m = C.rmst_hai_nhom(d.t, d.e, d.g, tau)
    assert m["tau"] == pytest.approx(R_TAU_MAC_DINH if tau is None else tau)
    for nhom, (rm, se) in R_RMST[tau].items():
        assert m["nhom"][nhom]["rmst"] == pytest.approx(rm, abs=1e-6)
        assert m["nhom"][nhom]["se"] == pytest.approx(se, abs=1e-6)
    hieu = R_RMST[tau]["1"][0] - R_RMST[tau]["0"][0]
    assert m["hieu"]["uoc_luong"] == pytest.approx(hieu, abs=1e-4) and m["so_sanh"] == "1 − 0"
    assert ("mặc định" in m["nguon_tau"]) is (tau is None)


def test_rmst_va_cox_tu_choi_dau_vao_sai(d):
    with pytest.raises(ValueError, match="vượt"):
        C.rmst_hai_nhom(d.t, d.e, d.g, 30.0)
    with pytest.raises(ValueError, match="2 nhóm"):
        C.rmst_hai_nhom(d.t, d.e, d.g.where(d.index % 3 != 0, 2))
    with pytest.raises(ValueError, match="≤ 0"):
        C.cox_he_so_theo_thoi_gian(d.t - 0.01 * (d.index == d.t.idxmin()) * 1e6, d.e,
                                   d[["g"]].to_numpy(float), ["g"])


def test_rao_tau_o_ca_hai_tang_va_khong_hoi_tu(d, monkeypatch):
    with pytest.raises(ValueError, match="ngoài"):
        C.rmst_hai_nhom(d.t, d.e, d.g, -1.0)
    with pytest.raises(ValueError, match="vượt"):  # hàm một nhóm tự rào, không dựa vào hàm gọi
        C.rmst_mot_nhom([1, 2, 3], [1, 0, 1], 3.5)
    monkeypatch.setattr(C, "SO_VONG_TOI_DA", 1)  # một vòng Newton không đủ ⇒ gradient còn lớn ⇒ không báo ước lượng
    r = C.cox_he_so_theo_thoi_gian(d.t, d.e, d[["g", "tuoi"]].to_numpy(float), ["g", "tuoi"])
    assert r.get("khong_hoi_tu") is True and "he_so" not in r


def test_rmst_tay_mot_nhom_khong_kiem_duyet():
    # KM không kiểm duyệt: S bậc thang 1 → 2/3 → 1/3 → 0 tại 1, 2, 3 ⇒ RMST(τ=3) = 1 + 2/3 + 1/3 = 2
    r = C.rmst_mot_nhom([1, 2, 3], [1, 1, 1], 3.0)
    assert r["rmst"] == pytest.approx(2.0)


# ───────────────────────────────────────────────────────────────────────────── run_stats → G6-AUTO-15
def _sap(cach, xu_ly=("cox_thoi_gian",)):
    return {"co_truong": True, "xu_ly": list(xu_ly), "o_trong": False, "bien_co_hiem": None, "cach_cox": list(cach)}


@pytest.fixture(scope="module")
def sv(d):
    return RSA.survival_model(d, "t", "e", "g", ["tuoi"], xu_ly_ph=True)


def test_survival_model_chay_ca_hai_cach_khi_schoenfeld_bac_bo(sv):
    assert sv["adjusted"]["schoenfeld"]["p_nhom"] < 0.05
    xl = sv["xu_ly_ph"]
    assert xl["mo_hinh"] == "hiệu chỉnh" and xl["tt"]["hoi_tu"] and "hieu" in xl["rmst"]
    assert xl["tt"]["he_so"]["tuoi"]["he_so"] == pytest.approx(R_HE_SO["tuoi"], abs=2e-6)  # cùng hiệp biến mô hình xét
    assert "Cox hệ số theo log t" in RSA.format_survival_text(sv)


@pytest.mark.parametrize("cach, dat", [(["tt"], True), (["rmst"], True), (["phan_tang", "rmst"], True),
                                       (["phan_tang"], False), ([], False)])
def test_g6_auto_15_chi_nhan_cach_sap_dinh_truoc(sv, cach, dat):
    k = GD.khoi_tu_sap({"survival": sv}, _sap(cach))
    (b,) = [x for x in k["kiem"] if x["kiem"] == "nguy_co_ty_le"]
    assert b["ket_qua"] == "vi_pham" and b["xu_ly_da_chay"] == "cox_thoi_gian" and b["cach_da_chay"] == ["rmst", "tt"]
    assert k["dat"] is dat, k["loi"]
    if cach == ["phan_tang"]:
        assert "phân tầng KHÔNG xử lý được" in k["loi"][0]


def test_g6_auto_15_khoi_vang_loi_hoac_mot_cach_loi(sv):
    sv2 = {kk: v for kk, v in sv.items() if kk != "xu_ly_ph"}
    assert GD.khoi_tu_sap({"survival": sv2}, _sap(["tt"]))["dat"] is False
    loi = {**sv, "xu_ly_ph": {"error": "Hessian suy biến"}}
    (b,) = GD.chan_doan({"survival": loi})
    assert b["xu_ly_da_chay"] is None and "Hessian suy biến" in b["ghi_chu"]
    mot = {**sv, "xu_ly_ph": {**sv["xu_ly_ph"], "tt": {"error": "x"}}}
    k = GD.khoi_tu_sap({"survival": mot}, _sap(["tt"]))
    assert k["dat"] is False and "chỉ có ['rmst']" in k["loi"][0]
    assert GD.khoi_tu_sap({"survival": mot}, _sap(["rmst"]))["dat"] is True
    kc = {**sv, "xu_ly_ph": {"khong_can": True, "ly_do": "x"}}
    (b,) = GD.chan_doan({"survival": kc})
    assert b["xu_ly_da_chay"] is None and "không cùng mô hình" in b["ghi_chu"]


def test_sap_khong_dinh_truoc_thi_chan_du_bo_may_da_chay(sv):
    assert GD.khoi_tu_sap({"survival": sv}, _sap(["tt"], xu_ly=()))["dat"] is False


def test_schoenfeld_giu_thi_khong_can():
    s = RSA.survival_model(_du_lieu(vi_pham=False, hat=11), "t", "e", "g", ["tuoi"], xu_ly_ph=True)
    assert s["adjusted"]["schoenfeld"]["p_nhom"] >= 0.05 and s["xu_ly_ph"]["khong_can"] is True
    assert G7._khoi_xu_ly_ph_g7(s["xu_ly_ph"], "[N]") == []


# ───────────────────────────────────────────────────────────────────────────── hợp đồng SAP
@pytest.mark.parametrize("van, ky_vong", [
    ("Schoenfeld; vi phạm ⇒ báo RMST tới 24 tháng", ["rmst"]),
    ("Kiểm Schoenfeld; vi phạm ⇒ Cox phân tầng theo trung tâm", ["phan_tang"]),
    ("vi phạm ⇒ hệ số thay đổi theo thời gian (time-varying) và RMST", ["rmst", "tt"]),
    ("vi phạm ⇒ tương tác với log thời gian; không dùng RMST", ["tt"]),
    ("Brant; vi phạm ⇒ partial proportional odds", []),
])
def test_cach_cox_sap_tach_dung_ba_nhanh(van, ky_vong):
    assert HD.cach_cox_sap(van) == ky_vong
    cf = van.casefold()
    co_ma = any(not HD.bi_phu_dinh(cf, m.start()) for m in HD.XU_LY_GIA_DINH["cox_thoi_gian"].finditer(cf))
    assert bool(ky_vong) is co_ma, "ba cách con phải phủ ĐÚNG mẫu cox_thoi_gian (không thêm, không bớt nghĩa)"


def test_sap_tu_hop_dong_mang_cach_cox():
    hd = {"noi_dung": {"gia_dinh": {"xu_ly": ["cox_thoi_gian"], "o_trong": False,
                                    "nguyen_van": "Schoenfeld; vi phạm ⇒ RMST"}}}
    assert GD.sap_tu_hop_dong(hd)["cach_cox"] == ["rmst"]


# ───────────────────────────────────────────────────────────────────────────── chay_sap_g6 ↔ SAP
def _ds(xu_ly=None, tau=None):
    ts = {"time": "t", "event": "e", "group": "g"}
    if xu_ly is not None:
        ts["xu_ly_gia_dinh"] = xu_ly
    if tau is not None:
        ts["rmst_tau"] = tau
    return [{"id": "chinh", "vai": "chinh", "tham_so": ts}]


def test_kiem_dac_ta_song_con_hai_chieu_voi_sap():
    sap = {"noi_dung": {"gia_dinh": {"xu_ly": ["cox_thoi_gian"], "o_trong": False}}}
    sap_khong = {"noi_dung": {"gia_dinh": {"xu_ly": [], "o_trong": False}}}
    assert "không khai xu_ly_gia_dinh [\"cox_thoi_gian\"]" in CS.kiem_xu_ly_gia_dinh_sap(_ds(), sap)[0]
    assert CS.kiem_xu_ly_gia_dinh_sap(_ds(["cox_thoi_gian"], 12.0), sap) == []
    assert "không định trước" in CS.kiem_xu_ly_gia_dinh_sap(_ds(["cox_thoi_gian"]), sap_khong)[0]
    assert "rmst_tau chỉ có nghĩa" in CS.kiem_xu_ly_gia_dinh_sap(_ds(None, 12.0), sap_khong)[0]
    assert CS._kiem_gia_tri("xu_ly_gia_dinh", "xu_ly_gd", ["cox_thoi_gian"]) == []
    for sai in (0, -1.0, float("inf")):
        assert CS._kiem_gia_tri("rmst_tau", "so", sai), sai
    assert CS.doi_so_run_stats({"tham_so": {"rmst_tau": 12.0}}) == ["--rmst-tau", "12"]


# ───────────────────────────────────────────────────────────────────────────── G7
def test_g7_chep_hr_theo_thoi_diem_va_rmst(sv):
    s3 = "\n".join(G7._khoi_uoc_luong_g6({"survival": sv}, "G6_analysis_summary.json"))
    assert "HR tại từng thời điểm và RMST" in s3 and "| Phần biến cố đã xảy ra | HR | 95% CI |" in s3
    assert f"γ = {sv['xu_ly_ph']['tt']['tuong_tac_log_t']['he_so']!r}" in s3 and "RMST tới mốc 24.42⟦2⟧ (" in s3
    assert G7.kiem_so_trich_g6(s3, json.dumps({"survival": sv})) == [], "mọi số của khối là số nguyên văn của G6"
    loi = G7._khoi_xu_ly_ph_g7({"mo_hinh": "thô", "tt": {"error": "suy biến"}, "rmst": {"error": "τ vượt"}}, "[N]")
    assert sum("[CẦN THỐNG KÊ VIÊN — G6 báo lỗi" in x for x in loi) == 2


# ───────────────────────────────────────────────────────────────────────────── CLI thật qua cổng khoá dữ liệu
def test_cli_qua_cong_khoa_du_lieu_ghi_khoi_xu_ly_ph(tmp_path, monkeypatch, d):
    from tests.g5_test_helpers import prepare_locked_g5_study  # noqa: PLC0415
    from tests.test_run_stats_data_lock_gate import _configure_test_signing_key, _csv, _rmtree_retry  # noqa: PLC0415

    study = ten_tam("PYTEST-COX-PH-0712")
    study_dir = ROOT / "exports" / study
    _rmtree_retry(study_dir)
    try:
        _configure_test_signing_key(tmp_path, monkeypatch)
        bang = d.rename(columns={"t": "follow_time", "e": "event_flag", "g": "exposure_var", "tuoi": "age"})
        bang.insert(0, "record_id", [f"S{i:03d}" for i in range(len(bang))])  # cột khoá của từ điển G5 thử
        clean = _csv(tmp_path / f"{study}_df_clean.csv", bang.to_csv(index=False))
        locked, _ = prepare_locked_g5_study(study, clean, exports_root=ROOT / "exports", repo_root=ROOT)
        res = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "run_stats_analysis.py"), "--study", study, "--data", str(locked),
             "--time", "follow_time", "--event", "event_flag", "--group", "exposure_var", "--covariates", "age",
             "--xu-ly-gia-dinh", "cox_thoi_gian", "--rmst-tau", "10",
             "--i-confirm-sap-locked", "--i-confirm-irb-approved"],
            cwd=ROOT, capture_output=True, text=True, timeout=300)
        assert res.returncode == 0, res.stdout + res.stderr
        tom = json.loads((study_dir / "G6_analysis_summary.json").read_text(encoding="utf-8"))
        xl = tom["survival"]["xu_ly_ph"]
        assert xl["rmst"]["tau"] == 10.0 and xl["tt"]["hoi_tu"]
        assert tom["dac_ta_phan_tich"]["xu_ly_gia_dinh"] == ["cox_thoi_gian"]
        assert "RMST tới τ = 10" in (study_dir / "G6_table3_survival.txt").read_text(encoding="utf-8")
    finally:
        _rmtree_retry(study_dir)
