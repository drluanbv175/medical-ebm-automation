"""Biến nhóm mã số từ ba mức ở bộ máy G6 (23/12/2026): từng họ mô hình khai phân loại thì ra đúng số của R, không khai
thì dừng, đã khai đơn vị phơi nhiễm thì giữ nguyên số cũ.

Vì sao: nhóm mã 0/1/2 không khai gì từng vào mô hình như MỘT cột số ⇒ tỷ số ≈ 1 dù nhóm 1 có nguy cơ gấp ba, không cảnh
báo, ở cả 12 đường mô hình. Số tham chiếu dưới đây do R 4 tính trên ĐÚNG dữ liệu `_du_lieu_ba_nhom.tao()` (glm, lm, clm,
coxph, clogit exact, logistf, sandwich, mitml::testModels D1). Kiểm chéo R chạy thật ở test_nhom_ba_muc_r_20261223.py;
luật khai báo không cần bộ máy ở test_nhom_ba_muc_quy_tac_20261223.py. Dữ liệu giả, không PII."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pytest.importorskip("lifelines")

import run_stats_analysis as RSA  # noqa: E402

from tests._du_lieu_ba_nhom import tao  # noqa: E402
from tests.test_cau_noi_r_ty_le_20261122 import _khung  # noqa: E402

X = ["x"]


def _du_lieu():
    df, bg = RSA.mo_rong_bien_gia(tao(), ["nhom"])
    return df, bg, bg["nhom"]


#: họ mô hình ⇒ (cách gọi, thước đo, [nhóm 1, nhóm 2] so nhóm 0 theo R, (thống kê, giá trị, bậc tự do mẫu) của kiểm
#: định chung theo R)
HO = {
    "logistic": (lambda d, bg, g: RSA.multivariate_model(d, "y", "nhom", X, "binary", nhom_gia=g),
                 "OR_adj", [6.4219, 0.9157], ("chi2", 96.3025, None)),
    "logistic_cum": (lambda d, bg, g: RSA.multivariate_model(d, "y", "nhom", X, "binary", "cum", nhom_gia=g),
                     "OR_adj", [6.4219, 0.9157], ("F", 43.3003, 19)),
    "tuyen_tinh": (lambda d, bg, g: RSA.multivariate_model(d, "lt", "nhom", X, "continuous", nhom_gia=g),
                   "beta", [2.8248, -0.2407], ("F", 531.6197, 596)),
    "tuyen_tinh_cum": (lambda d, bg, g: RSA.multivariate_model(d, "lt", "nhom", X, "continuous", "cum", nhom_gia=g),
                       "beta", [2.8248, -0.2407], ("F", 629.4366, 19)),
    "firth": (lambda d, bg, g: RSA.firth_logistic_model(d, "y", "nhom", X, nhom_gia=g),
              "OR_adj", [6.3199, 0.9168], ("chi2", 103.3165, None)),
    "logistic_dk": (lambda d, bg, g: RSA.conditional_logit_model(d, "y", "nhom", X, "bo", nhom_gia=g),
                    "OR_adj", [6.8543, 0.9030], ("chi2", 89.4349, None)),
    "poisson": (lambda d, bg, g: RSA.poisson_pr_model(d, "y", "nhom", X, bg),
                "PR_adj", [3.1632, 0.9278], ("chi2", 97.0441, None)),
    "poisson_cum": (lambda d, bg, g: RSA.poisson_pr_model(d, "y", "nhom", X, bg, "cum"),
                    "PR_adj", [3.1632, 0.9278], ("F", 45.5337, 19)),
    "thu_tu": (lambda d, bg, g: RSA.ordinal_model(d, "tt", "nhom", X, nhom_gia=g),
               "OR_adj", [4.2485, 1.2068], ("chi2", 69.3406, None)),
    "ols_hc3": (lambda d, bg, g: RSA.linear_hc3(d, "tt", "nhom", X, nhom_gia=g),
                "beta", [1.0693, 0.1417], ("chi2", 75.5987, None)),
}


@pytest.mark.parametrize("ho", HO)
def test_tung_ho_mo_hinh_bao_tung_cap_va_kiem_dinh_chung_dung_so_r(ho):
    goi, do, tung_cap, (tk, gia_tri, btd_mau) = HO[ho]
    df, bg, gia = _du_lieu()
    kq = goi(df, bg, gia)
    khoi = kq["nhom_phan_loai"]
    assert [(c["nhom"], c["chuan"]) for c in khoi["cap"]] == [("1", "0"), ("2", "0")]
    assert [c[do] for c in khoi["cap"]] == pytest.approx(tung_cap, abs=6e-4)
    kd = khoi["kiem_dinh_chung"]
    assert (kd["thong_ke"], kd["bac_tu_do"], kd.get("bac_tu_do_mau")) == (tk, 2, btd_mau)
    assert kd["gia_tri"] == pytest.approx(gia_tri, abs=4e-3) and kd["p"] < 0.001
    ten = [r["variable"] for r in kq["results"]]
    assert "nhom" not in ten and {"nhom_1", "nhom_2", "x"} <= set(ten)  # không còn cột mã nhóm dạng số


def test_mo_hinh_tho_cung_co_kiem_dinh_chung():
    df, bg, gia = _du_lieu()
    dk = RSA.conditional_logit_model(df, "y", "nhom", X, "bo", nhom_gia=gia)["nhom_phan_loai_tho"]
    pr = RSA.poisson_pr_model(df, "y", "nhom", X, bg)["nhom_phan_loai_tho"]
    assert dk["kiem_dinh_chung"]["gia_tri"] == pytest.approx(89.9540, abs=4e-3)
    assert pr["kiem_dinh_chung"]["gia_tri"] == pytest.approx(97.4620, abs=4e-3)


def test_firth_co_dieu_kien_kiem_dinh_chung_ty_so_hop_ly_phat():
    """R trên máy không có coxphf ⇒ đối chiếu với phép tính thứ hai theo định nghĩa: ℓ* = ℓ có điều kiện + ½·ln|I|, tối
    ưu bằng scipy khi thả hết hệ số và khi cả hai hệ số nhóm bằng 0; thống kê = 2·(ℓ* − ℓ*₀)."""
    from scipy.optimize import minimize  # noqa: PLC0415
    from statsmodels.discrete.conditional_models import ConditionalLogit  # noqa: PLC0415

    df, bg = RSA.mo_rong_bien_gia(tao(120), ["nhom"])
    m = ConditionalLogit(df["y"], df[["nhom_1", "nhom_2", "x"]].astype(float), groups=df["bo"])

    def am_l_phat(b):
        return -(m.loglike(b) + 0.5 * np.linalg.slogdet(-m.hessian(b))[1])

    day_du = minimize(am_l_phat, np.zeros(3), method="Nelder-Mead", options={"xatol": 1e-7, "fatol": 1e-9}).fun
    rut = minimize(lambda b: am_l_phat(np.array([0.0, 0.0, b[0]])), [0.0], method="Nelder-Mead",
                   options={"xatol": 1e-7, "fatol": 1e-9}).fun
    kq = RSA.firth_conditional_logit_model(df, "y", "nhom", X, "bo", nhom_gia=bg["nhom"])
    kd = kq["nhom_phan_loai"]["kiem_dinh_chung"]
    assert (kd["thong_ke"], kd["bac_tu_do"]) == ("chi2", 2)
    assert kd["gia_tri"] == pytest.approx(2 * (rut - day_du), abs=2e-3) and kd["gia_tri"] > 10


def test_firth_bootstrap_cum_kiem_dinh_chung():
    df, bg, gia = _du_lieu()
    khoi = RSA.firth_bootstrap_cum_model(df, "y", "nhom", X, "cum", so_lap=200, nhom_gia=gia)["nhom_phan_loai"]
    assert [c["OR_adj"] for c in khoi["cap"]] == pytest.approx([6.3199, 0.9168], abs=6e-4)
    # p nhỏ nhất đạt được với 200 lần lặp là 1/201 ⇒ không mẫu lặp nào vượt T
    assert khoi["kiem_dinh_chung"]["p"] == 0.005 and khoi["kiem_dinh_chung"]["bac_tu_do"] == 2


def test_cox_khai_phan_loai_la_mot_mo_hinh_chung():
    df, _, _ = _du_lieu()
    s = RSA.survival_model(df, "tg", "bc", "nhom", X, nhom_phan_loai=True)
    assert [(c["nhom"], c["chuan"], c["HR"], *c["CI_95"]) for c in s["adjusted"]["cap"][:2]] == [
        ("1", "0", 3.108, 2.455, 3.934), ("2", "0", 1.031, 0.815, 1.303)]
    assert s["adjusted"]["wald_chung"]["chi2"] == pytest.approx(115.3659, abs=2e-3)
    assert s["crude"]["wald_chung"]["chi2"] == pytest.approx(115.5158, abs=2e-3)
    chung = RSA.survival_model(df, "tg", "bc", "nhom", X, cox_nhieu_nhanh="chung")
    assert chung["adjusted"]["cap"] == s["adjusted"]["cap"]  # hai cách khai, một mô hình


#: F (D1) và bậc tự do mẫu do mitml::testModels tính trên ĐÚNG các bộ đã gán của lượt này
MI = {"binary": ("y", None, 32.9975, 271.060), "continuous": ("lt", None, 200.7646, 21.587),
      "poisson_pr": ("y", None, 34.1293, 279.404), "binary_cum": ("y", "cum", 32.0808, 19.0)}


@pytest.mark.parametrize("ho", MI)
def test_gan_da_tri_kiem_dinh_chung_d1_dung_so_r(ho):
    y, cum, f, nu = MI[ho]
    df, bg, _ = _du_lieu()
    r = np.random.default_rng(1)
    df.loc[r.choice(len(df), 90, replace=False), "x"] = np.nan
    df.loc[r.choice(len(df), 60, replace=False), "nhom"] = np.nan
    kq = RSA.multiple_imputation_model(df, y, "nhom", X, ho.removesuffix("_cum"), 5, cum, bg)
    kd = kq["nhom_phan_loai"]["kiem_dinh_chung"]
    assert kd["phuong_phap"].startswith("D1") and kd["bac_tu_do"] == 2
    assert kd["gia_tri"] == pytest.approx(f, abs=2e-3) and kd["bac_tu_do_mau"] == pytest.approx(nu, abs=0.06)


# ───────────────────────── dòng lệnh: chưa khai thì dừng, đã khai thì giữ nguyên số ─────────────────────────
KET_CUC = {"logistic": ["--outcome", "y", "--outcome-type", "binary"],
           "poisson": ["--outcome", "y", "--outcome-type", "poisson_pr"],
           "tuyen_tinh": ["--outcome", "lt", "--outcome-type", "continuous"],
           "thu_tu": ["--outcome", "tt", "--outcome-type", "ordinal"],
           "logistic_dk": ["--outcome", "y", "--outcome-type", "binary", "--bo-ghep", "bo"],
           "firth": ["--outcome", "y", "--outcome-type", "binary", "--bien-co-hiem", "firth"],
           "cox": ["--time", "tg", "--event", "bc"],
           "gan_da_tri": ["--outcome", "y", "--outcome-type", "binary", "--n-imputations", "5"]}


BIEN = ["--group", "nhom", "--covariates", "x"]


def _tham_so(ho: str, *them: str) -> list[str]:
    ts = [*KET_CUC[ho], *them]
    return ts if "--n-imputations" in ts else [*ts, "--n-imputations", "0"]


@pytest.mark.parametrize("ho", KET_CUC)
@pytest.mark.parametrize("vai", ["nhom", "hiep_bien"])
def test_chay_truc_tiep_ma_so_ba_muc_chua_khai_thi_dung(ho, vai, tmp_path, monkeypatch, capsys):
    """Dừng mã 1 với câu nêu cách khai, trước mọi mô hình: không có tóm tắt nào được ghi."""
    df = tao()
    df["phoi"] = np.random.default_rng(3).integers(0, 2, len(df))
    bien = BIEN if vai == "nhom" else ["--group", "phoi", "--covariates", "nhom"]
    in_ra: list[str] = []
    monkeypatch.setattr("builtins.print", lambda *a, **k: in_ra.append(" ".join(map(str, a))))
    with pytest.raises(SystemExit) as dung:
        _khung(tmp_path, monkeypatch, "CHUA-KHAI", df, _tham_so(ho, *bien))
    assert dung.value.code == 1
    dong = [x for x in in_ra if x.startswith("✗ DỪNG:")]
    assert len(dong) == 1 and "«nhom»" in dong[0] and "3 mức" in dong[0]
    can = ("--kieu-nhom phan_loai", "--don-vi-phoi-nhiem") if vai == "nhom" else ("--hiep-bien-phan-loai",
                                                                                  "--hiep-bien-so")
    assert all(c in dong[0] for c in can)
    assert not list((tmp_path / "exports" / "CHUA-KHAI").glob("G6_*"))


def _tom(tmp_path, monkeypatch, ts: list[str], df=None) -> dict:
    d = _khung(tmp_path, monkeypatch, "BA-NHOM", tao() if df is None else df, ts)
    return json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))


#: số của bộ máy TRƯỚC bản vá (commit a456268b) trên cùng dữ liệu, đơn vị phơi nhiễm 1 — không được đổi chữ số nào:
#: họ ⇒ (khối tóm tắt, thước đo, số người, [biến, ước lượng, KTC 95 %, p]). Firth: 30 người để rào EPV chặn logistic.
SO_CU = {
    "logistic": ("multivariate", "OR_adj", 600,
        [["nhom", 0.974, [0.789, 1.202], 0.8041], ["x", 1.077, [0.906, 1.281], 0.4004]]),
    "poisson": ("poisson_pr", "PR_adj", 600,
        [["nhom", 0.9821, [0.866, 1.1137], 0.7781], ["x", 1.0517, [0.9342, 1.1839], 0.4043]]),
    "tuyen_tinh": ("multivariate", "beta", 600,
        [["nhom", -0.1163, [-0.2877, 0.0552], 0.1835], ["x", 0.988, [0.8473, 1.1287], 0.0]]),
    "thu_tu": ("ordinal", "OR_adj", 600,
        [["nhom", 1.092, [0.919, 1.296], 0.3165], ["x", 0.999, [0.867, 1.151], 0.9869]]),
    "logistic_dk": ("multivariate", "OR_adj", 600,
        [["nhom", 0.972, [0.788, 1.199], 0.7904], ["x", 1.062, [0.88, 1.282], 0.5303]]),
    "firth": ("bien_co_hiem", "OR_adj", 30,
        [["nhom", 0.835, [0.336, 2.027], 0.6876], ["x", 0.57, [0.221, 1.288], 0.18]]),
    "cox": ("survival", "HR", 600,
        [["nhom", 1.014, [0.915, 1.123], 0.7901]]),
    "gan_da_tri": ("multiple_imputation", "OR_adj", 600,
        [["nhom", 0.972, [0.787, 1.201], 0.7924], ["x", 1.054, [0.86, 1.292], 0.6132]]),
}


@pytest.mark.parametrize("ho", SO_CU)
def test_da_khai_don_vi_phoi_nhiem_thi_giu_nguyen_tung_con_so(ho, tmp_path, monkeypatch):
    khoi, do, n, dong = SO_CU[ho]
    df = tao(n)
    if ho == "gan_da_tri":
        df.loc[np.random.default_rng(5).random(n) < 0.15, "x"] = np.nan
    tom = _tom(tmp_path, monkeypatch, _tham_so(ho, *BIEN, "--don-vi-phoi-nhiem", "1"), df)
    kq = tom[khoi]
    ds = [{"variable": "nhom", **kq["adjusted"]}] if khoi == "survival" else kq["results"]
    assert [[r["variable"], r[do], r["CI_95"], r["p"]] for r in ds] == dong
    assert "nhom_phan_loai" not in kq and tom["dac_ta_phan_tich"]["so_muc_nhom"] == 3


def test_nhom_hai_muc_khong_phai_khai_va_giu_nguyen_ket_qua(tmp_path, monkeypatch):
    df = tao()
    tom = _tom(tmp_path, monkeypatch, _tham_so("logistic", *BIEN), df[df["nhom"] < 2])
    assert [r["variable"] for r in tom["multivariate"]["results"]][-2:] == ["nhom", "x"]
    assert tom["dac_ta_phan_tich"]["so_muc_nhom"] == 2 and "kieu_nhom" not in tom["dac_ta_phan_tich"]


def test_khai_phan_loai_qua_dong_lenh_vao_tom_tat_bang_in_va_script_r(tmp_path, monkeypatch):
    d = _khung(tmp_path, monkeypatch, "BA-NHOM", tao(), _tham_so(
        "logistic", *BIEN, "--kieu-nhom", "phan_loai", "--time", "tg", "--event", "bc"))
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    dt = tom["dac_ta_phan_tich"]
    assert (dt["so_muc_nhom"], dt["kieu_nhom"]) == (3, "phan_loai")
    assert dt["nhom_phan_loai"] == {"tham_chieu": "0", "muc": ["1", "2"], "ten": ["nhom_1", "nhom_2"]}
    assert tom["multivariate"]["nhom_phan_loai"]["cap"][0]["OR_adj"] == pytest.approx(6.4219, abs=6e-4)
    assert tom["survival"]["adjusted"]["cap"][0]["HR"] == 3.108
    bang = (d / "G6_table4_multivariate.txt").read_text(encoding="utf-8")
    assert "1, 2 so với nhóm tham chiếu 0" in bang and "Wald χ²): χ²(2) = 96.302" in bang
    ma_r = "\n".join(p.read_text(encoding="utf-8") for p in d.glob("*.R"))
    assert "factor(nhom)" in ma_r and "~ nhom +" not in ma_r


@pytest.mark.parametrize("khoi, n, them", [
    ("multivariate", 600, KET_CUC["tuyen_tinh"]), ("multivariate", 600, KET_CUC["logistic_dk"]),
    ("poisson_pr", 600, KET_CUC["poisson"]), ("ordinal", 600, KET_CUC["thu_tu"]),
    ("sensitivity_linear", 600, KET_CUC["thu_tu"]), ("multiple_imputation", 600, KET_CUC["gan_da_tri"]),
    ("bien_co_hiem", 60, KET_CUC["firth"]),
    ("bien_co_hiem", 60, [*KET_CUC["logistic_dk"], "--bien-co-hiem", "firth_dk"]),
    ("bien_co_hiem", 60, [*KET_CUC["logistic"], "--bien-co-hiem", "firth_bootstrap_cum", "--cot-cum", "cum",
                          "--so-lap-bootstrap", "200"])])
def test_dong_lenh_dua_khai_bao_phan_loai_toi_moi_ho_mo_hinh(khoi, n, them, tmp_path, monkeypatch):
    df = tao(n)
    if khoi == "multiple_imputation":
        df.loc[::7, "x"] = np.nan
    ts = [*BIEN, "--kieu-nhom", "phan_loai", *them]
    tom = _tom(tmp_path, monkeypatch, ts if "--n-imputations" in ts else [*ts, "--n-imputations", "0"], df)
    k = tom[khoi]["nhom_phan_loai"]
    assert [c["nhom"] for c in k["cap"]] == ["1", "2"] and k["kiem_dinh_chung"]["bac_tu_do"] == 2


def test_xu_huong_la_mot_cot_so_nhu_don_vi_mot(tmp_path, monkeypatch):
    tom = _tom(tmp_path, monkeypatch, _tham_so("logistic", *BIEN, "--kieu-nhom", "xu_huong"))
    assert [[r["variable"], r["OR_adj"], r["CI_95"], r["p"]] for r in tom["multivariate"]["results"]] == \
        SO_CU["logistic"][3]
    assert tom["dac_ta_phan_tich"]["kieu_nhom"] == "xu_huong"


@pytest.mark.parametrize("khai, ten", [("--hiep-bien-phan-loai", {"nhom_1", "nhom_2"}), ("--hiep-bien-so", {"nhom"})])
def test_hiep_bien_khai_mot_trong_hai_thi_chay(khai, ten, tmp_path, monkeypatch):
    df = tao()
    df["phoi"] = np.random.default_rng(3).integers(0, 2, len(df))
    tom = _tom(tmp_path, monkeypatch, _tham_so("poisson", "--group", "phoi", "--covariates", "nhom", khai, "nhom"), df)
    assert ten <= {r["variable"] for r in tom["poisson_pr"]["results"]}
    assert tom["dac_ta_phan_tich"].get("hiep_bien_so", []) == (["nhom"] if khai == "--hiep-bien-so" else [])
