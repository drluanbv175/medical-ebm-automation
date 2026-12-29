"""Dung sai của sai số chuẩn khi so Bảng 5 (gán đa trị) giữa Python và R, trường hợp ít cụm (29/12/2026).

Bản trước chừa cố định 1 % cho dao động của phương sai trong từng bộ gán. Sai số tính theo mười hai cụm thì riêng phần
này làm sai số chuẩn gộp xê dịch khoảng 2 %, nên hai phần mềm cùng cách tính vẫn bị báo lệch. Nay hai phía ghi trung
bình và độ lệch chuẩn của phương sai trong từng bộ; dung sai lấy theo số đo ấy, phương sai trong bộ được so riêng và mỗi
phía được kiểm lại phép gộp.

Phép thử mô phỏng nhiều lượt gán trên cùng dữ liệu, khác dãy ngẫu nhiên, ở 12 và 30 cụm rồi so bằng đúng hàm của công
cụ: không dòng nào báo oan; một phía bỏ sai số theo cụm hoặc gộp sai công thức thì bị bắt. Dữ liệu bịa, không PII."""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
st = pytest.importorskip("scipy.stats")
import cau_noi_r as R  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

M = 20
BIEN = ("x1", "x2", "x3")


# ───────────────────────────── mô phỏng một lượt gán ─────────────────────────────
def _du_lieu(so_cum: int, rng, n: int = 240) -> tuple:
    """Kết cục và phơi nhiễm x3 đều có phần chung theo cụm, cỡ cụm không đều; x1 thiếu một phần tư, tuỳ kết cục."""
    cum = np.r_[np.repeat(np.arange(so_cum), 3), rng.choice(so_cum, n - 3 * so_cum, p=rng.dirichlet([3.0] * so_cum))]
    x3 = rng.normal(0, 0.8, so_cum)[cum] + rng.normal(0, 0.6, n)
    x2 = rng.normal(size=n) + 0.3 * x3
    x1 = 0.5 * x2 + rng.normal(size=n)
    y = 0.4 * x1 + 0.2 * x2 + 0.3 * x3 + rng.normal(0, 0.5, so_cum)[cum] + rng.normal(size=n)
    return y, np.column_stack([x1, x2, x3]), rng.random(n) < 1 / (1 + np.exp(1.2 - 0.4 * y)), cum


def _luot(d: tuple, rng, theo_cum: bool = True) -> tuple[list, list]:
    """(hệ số, hiệp phương sai) của `M` bộ: x1 gán bằng hồi quy tuyến tính rút lại tham số mỗi bộ, rồi hồi quy tuyến
    tính với phương sai theo cụm (CR1), hoặc `theo_cum` = False thì coi mọi người độc lập (HC0)."""
    y, X0, thieu, cum = d
    n, so_cum = len(y), cum.max() + 1
    Z = np.column_stack([np.ones(n), y, X0[:, 1:]])
    A = np.linalg.inv(Z[~thieu].T @ Z[~thieu])
    g = A @ Z[~thieu].T @ X0[~thieu, 0]
    du = X0[~thieu, 0] - Z[~thieu] @ g
    he_so, hiep_ps = [], []
    for _ in range(M):
        s2 = du @ du / rng.chisquare((~thieu).sum() - Z.shape[1])
        X = np.column_stack([np.ones(n), X0])
        X[thieu, 1] = Z[thieu] @ rng.multivariate_normal(g, s2 * A) + rng.normal(0, s2 ** 0.5, thieu.sum())
        K = np.linalg.inv(X.T @ X)
        b = K @ X.T @ y
        S = X * (y - X @ b)[:, None]
        if theo_cum:
            S = np.stack([np.bincount(cum, S[:, j], so_cum) for j in range(S.shape[1])], axis=1)
        V = K @ S.T @ S @ K * (so_cum / (so_cum - 1) * (n - 1) / (n - X.shape[1]) if theo_cum else 1)
        he_so.append(b[1:])
        hiep_ps.append(V[1:, 1:])
    return he_so, hiep_ps


def _phia(luot: tuple, so_cum: int, sua=None) -> dict:
    """{biến: số gộp} qua đúng hàm gộp và hàm ghi của công cụ. `sua(Ū, B)`: phương sai gộp theo một công thức sai."""
    q, se, lam = RSA._gop_rubin(*luot)
    u, B, t = RSA._ps_trong_bo(luot[1]), np.var(luot[0], axis=0, ddof=1), st.t.ppf(0.975, so_cum - 1)
    ra = {}
    for j, ten in enumerate(BIEN):
        x = RSA.thang_mo_hinh(q[j], se[j], lam[j], u[j], M)
        if sua:
            x["se"] = round(float(sua(u[j][0], B[j]) ** 0.5), 6)
        ra[ten] = {**x, "beta": round(x["b"], 4), "CI_95": [round(x["b"] + d * t * x["se"], 4) for d in (-1, 1)],
                   "p": 0.5}
    return ra


def _so(py: dict, r: dict, so_cum: int) -> list[dict]:
    """Các dòng đối chiếu của Bảng 5, đúng hàm mà lệnh `doi-chieu` gọi."""
    tom = {"model": "linear_mi", "n_imputations": M, "n_total": 240, "cluster": {"cot": "c", "so_cum": so_cum},
           "results": [{"variable": v, **x} for v, x in py.items()]}
    he_so = {v: {"uoc_luong": x["b"], "ci": x["CI_95"], **x} for v, x in r.items()}
    ds = R._mi({"multiple_imputation": tom}, {"mi": {"m": M, "n": 240, "suy_luan": "t(G-1)", "he_so": he_so}}, {})
    assert len(ds) == len(BIEN)
    return ds


def _cap(so_cum: int, so_bang: int, giong: int = 29, **phia_r):
    """`so_bang` cặp (Python, R): cùng dữ liệu, mỗi phía một dãy ngẫu nhiên riêng."""
    rng = np.random.default_rng([giong, so_cum])
    for _ in range(so_bang):
        d = _du_lieu(so_cum, rng)
        yield _luot(d, rng), _luot(d, rng, **phia_r)


# ───────────────────────────── cùng cách tính thì không báo lệch ─────────────────────────────
def _vuot_dung_sai_cu(x: dict, y: dict) -> bool:
    """Bản trước 29/12/2026: phần của B cộng 1 % cố định."""
    c, B = st.t.ppf(1 - R.MI_ALPHA / 2, M - 1), M * max(x["mcse"], y["mcse"]) ** 2
    lam = min(1, max((1 + 1 / M) * B / z["se"] ** 2 for z in (x, y)))
    return abs(y["se"] / x["se"] - 1) > c * 2 ** 0.5 * 0.5 * lam * (2 / (M - 1)) ** 0.5 + 0.01


@pytest.mark.parametrize("so_cum, cu_bao_oan", [(12, 5), (30, 0)])
def test_cung_cach_tinh_khac_day_ngau_nhien_thi_khong_bao_lech(so_cum, cu_bao_oan):
    """200 bảng, 600 dòng mỗi cỡ cụm. Phép mô phỏng phải tái hiện được lỗi cũ thì kết quả «không báo lệch» mới có
    nghĩa."""
    cu, lech, ty_le = 0, [], {"se": 0.0, "ps_trong": 0.0}
    for py, r in _cap(so_cum, 200):
        a, b = _phia(py, so_cum), _phia(r, so_cum)
        cu += sum(_vuot_dung_sai_cu(a[v], b[v]) for v in BIEN)
        for v, d in zip(BIEN, _so(a, b, so_cum), strict=True):
            for k in ty_le:
                ty_le[k] = max(ty_le[k], abs(b[v][k] / a[v][k] - 1) / d["dung_sai"][f"tol_{k}_tuong_doi"])
            if d["trang_thai"] != "khop":
                lech.append(d["ghi_chu"])
    assert not lech, lech
    assert cu >= cu_bao_oan, cu
    assert all(0.5 < x < 1 for x in ty_le.values()), ty_le  # không quá chặt, cũng không rộng tới mức chẳng bắt được gì


# ───────────────────────────── lỗi thật vẫn bị bắt ─────────────────────────────
@pytest.mark.parametrize("so_cum", [12, 30])
def test_mot_phia_bo_sai_so_theo_cum_thi_bi_bat_khong_kem_ban_truoc(so_cum):
    """100 bảng chỉ có ba hệ số (bảng mười ba hệ số thì bắt được ở mọi bảng). Bảng lọt là bảng mà bỏ cụm gần như không
    làm đổi sai số chuẩn. So thẳng phương sai trong bộ phải bắt được nhiều dòng hơn so sai số chuẩn gộp."""
    bang = {"moi": 0, "cu": 0}
    dong = {"se": 0, "ps_trong": 0}
    for py, r in _cap(so_cum, 100, theo_cum=False):
        a, b = _phia(py, so_cum), _phia(r, so_cum)
        ds = _so(a, b, so_cum)
        assert all(d["kiem"]["gop"] for d in ds)  # phép gộp của phía sai vẫn đúng
        bang["moi"] += any(d["trang_thai"] == "lech" for d in ds)
        bang["cu"] += any(_vuot_dung_sai_cu(a[v], b[v]) for v in BIEN)
        for k in dong:
            dong[k] += sum(d["kiem"][k] is False for d in ds)
    assert bang["moi"] >= max(90, bang["cu"]), bang
    assert dong["ps_trong"] > 1.2 * dong["se"] > 60, dong


CONG_THUC_SAI = {"quên phần chênh giữa các bộ": lambda u, b: u, "chia nhầm phần chênh cho m": lambda u, b: u + b / M,
                 "quên hệ số 1/m": lambda u, b: u + b, "quên phần trong bộ": lambda u, b: (1 + 1 / M) * b}


@pytest.mark.parametrize("phia", ["Python", "R"])
@pytest.mark.parametrize("sai", CONG_THUC_SAI)
def test_mot_phia_gop_sai_cong_thuc_thi_moi_dong_deu_lech_va_noi_ro_phia_nao(phia, sai):
    """So sai số chuẩn giữa hai phía không thấy được các lỗi này (phần lớn nằm trong dao động ngẫu nhiên), nên mỗi phía
    được tính lại từ Ū và B của chính nó."""
    kia = {"Python": "R", "R": "Python"}[phia]
    for py, r in _cap(12, 5):
        a = _phia(py, 12, CONG_THUC_SAI[sai] if phia == "Python" else None)
        b = _phia(r, 12, CONG_THUC_SAI[sai] if phia == "R" else None)
        for d in _so(a, b, 12):
            assert d["trang_thai"] == "lech" and d["kiem"]["gop"] is False, d["ghi_chu"]
            assert f"PHÉP GỘP SAI ở {phia}" in d["ghi_chu"] and f"SAI ở {kia}" not in d["ghi_chu"]


def test_phep_gop_chi_chua_phan_lam_tron():
    """SE ghi sáu chữ số lẻ: lệch nửa đơn vị ở cả SE lẫn mcse thì đạt, lệch năm đơn vị thì không. Hệ số có SE rất nhỏ
    (biến đo bằng đơn vị lớn) làm tròn mất gần hết chữ số vẫn không bị báo sai."""
    u, mc = 0.0100001, 0.0043214
    se = (u + (M + 1) * mc ** 2) ** 0.5
    x = {"se": round(se, 6), "mcse": round(mc, 6), "ps_trong": u}
    assert R.phep_gop_mi(x, M)[0] and R.phep_gop_mi(x, M)[1] == pytest.approx(se, abs=1e-5)
    assert not R.phep_gop_mi({**x, "se": x["se"] + 5e-6}, M)[0] and not R.phep_gop_mi({**x, "se": x["se"] - 5e-6}, M)[0]
    for u, mc in ((1.3e-10, 4.6e-7), (9e-12, 1.4e-6), (2.4e-9, 5.4e-6)):
        se = (u + (M + 1) * mc ** 2) ** 0.5
        assert R.phep_gop_mi({"se": round(se, 6), "mcse": round(mc, 6), "ps_trong": u}, M)[0], (u, mc)


# ───────────────────────────── dung sai của hệ số không đổi ─────────────────────────────
def test_dung_sai_cua_he_so_giu_nguyen_va_khong_phu_thuoc_phuong_sai_trong_bo():
    x = {"b": 0, "se": 0.1, "mcse": 0.012, "ps_trong": 0.007, "sd_ps_trong": 0.001}
    y = {"b": 0, "se": 0.2, "mcse": 0.02, "ps_trong": 0.02, "sd_ps_trong": 0}
    B = 50 * 0.02 ** 2
    mong = st.t.ppf(1 - 1e-4 / 2, 19) * (B / 20 + B / 50) ** 0.5 + 1e-6
    assert R.dung_sai_mi(x, y, 20, 50)["tol_b"] == R.dung_sai_mi_diem(x, y, 20, 50) == pytest.approx(mong, rel=1e-12)
    assert R.dung_sai_mi({**x, "sd_ps_trong": 0.01}, y, 20, 50)["tol_b"] == pytest.approx(mong, rel=1e-12)


def test_so_khong_co_dao_dong_gan_thi_chi_chua_phan_so_hoc():
    """Mô hình thô của biến không ai thiếu: mọi bộ gán cho cùng một số ⇒ dung sai chỉ còn sàn số học 0,01 % và phần
    làm tròn; lệch 1 % ở đó là lỗi thật, bản trước bỏ qua."""
    x = {"b": 0.3, "se": 0.1, "mcse": 0.0, "ps_trong": 0.01, "sd_ps_trong": 0.0}
    ds = R.dung_sai_mi(x, x, M, M)
    assert ds["tol_se_tuong_doi"] == pytest.approx(1e-4 + 2 * 0.5e-6 / 0.1, rel=1e-9)
    assert ds["tol_ps_trong_tuong_doi"] == pytest.approx(1e-4, rel=1e-9)


# ───────────────────────────── công cụ ghi đủ số đo ở mọi loại mô hình ─────────────────────────────
def _bang(n: int = 200):
    r = np.random.default_rng(3)
    z, g, cum = r.normal(size=n), r.binomial(1, 0.5, n), np.repeat(np.arange(10), n // 10)
    lp = 0.4 * g + 0.4 * z + r.normal(0, 0.3, 10)[cum]
    den, kiem = r.exponential(np.exp(-lp) / 0.05), r.uniform(5, 30, n)
    d = pd.DataFrame({"y": r.binomial(1, np.clip(0.25 * np.exp(lp), 0, 0.95)), "lt": lp + r.normal(size=n), "g": g,
                      "z": z, "cum": cum, "t": np.minimum(den, kiem).round(2) + 0.01, "e": (den <= kiem).astype(int)})
    d.loc[r.random(n) < 0.25, "z"] = np.nan
    return d


def _ghep_cap():
    r = np.random.default_rng(4)
    n, bo = 80, np.repeat(np.arange(80), 2)
    tuoi, y = r.normal(size=n)[bo], np.tile([1, 0], n)
    x = r.binomial(1, 1 / (1 + np.exp(0.6 - 0.8 * y - 0.3 * tuoi)))
    d = pd.DataFrame({"y": y, "x": x, "z": r.normal(size=2 * n) + 0.4 * y, "tuoi": tuoi, "bo": bo}).astype(float)
    d.loc[r.random(2 * n) < 0.2, "z"] = np.nan
    return d


COX = {"thoi_gian": "t", "trung_thoi_diem": "efron"}
MO_HINH = {
    "poisson theo cụm": lambda: RSA.multiple_imputation_model(_bang(), "y", "g", ["z"], "poisson_pr", 10, "cum", {}),
    "poisson HC0": lambda: RSA.multiple_imputation_model(_bang(), "y", "g", ["z"], "poisson_pr", 10),
    "logistic": lambda: RSA.multiple_imputation_model(_bang(), "y", "g", ["z"], "binary", 10),
    "tuyến tính": lambda: RSA.multiple_imputation_model(_bang(), "lt", "g", ["z"], "continuous", 10),
    "Cox": lambda: RSA.multiple_imputation_model(_bang(), "e", "g", ["z"], "binary", 10, cox=COX),
    "ghép cặp": lambda: RSA.multiple_imputation_model(_ghep_cap(), "y", "x", ["z"], "binary", 10, bo_ghep="bo",
                                                      bien_ghep=["tuoi"]),
}


@pytest.mark.parametrize("ten", MO_HINH)
def test_moi_loai_mo_hinh_ghi_du_so_do_va_gop_dung(ten, monkeypatch):
    """Mỗi dòng của Bảng 5 (cả mô hình thô) mang trung bình và độ lệch chuẩn THẬT của phương sai trong từng bộ, và SE
    đã ghi đúng luật Rubin."""
    da_gop, goc = [], RSA._gop_rubin

    def ghi_lai(he_so, hiep_ps):
        da_gop.extend(np.array([np.diag(np.asarray(v, float)) for v in hiep_ps]).T)
        return goc(he_so, hiep_ps)

    monkeypatch.setattr(RSA, "_gop_rubin", ghi_lai)
    mi = MO_HINH[ten]()
    assert not mi.get("error"), mi
    dong = [*mi["results"], *(mi.get("tho") or [])]
    assert len(mi["results"]) == 2 and len(dong) == (4 if ten.startswith("poisson") or ten == "Cox" else 2)
    for x in dong:
        assert R.phep_gop_mi(x, 10)[0], x
        assert any(math.isclose(x["ps_trong"], u.mean(), rel_tol=1e-6)
                   and math.isclose(x["sd_ps_trong"], u.std(ddof=1), rel_tol=1e-6, abs_tol=1e-12) for u in da_gop), x
    assert all(x["sd_ps_trong"] > 0 for x in mi["results"])


def test_mot_bo_gan_thi_do_lech_chuan_de_trong():
    """Một bộ gán thì không có độ lệch chuẩn giữa các bộ: ghi trống, không ghi NaN (NaN không phải JSON hợp lệ)."""
    x = RSA.thang_mo_hinh(0.1, 0.2, 0.0, RSA._ps_trong_bo([np.eye(2) * 0.04])[0], 1)
    assert x == {"b": 0.1, "se": 0.2, "mcse": 0.0, "ps_trong": 0.04, "sd_ps_trong": None}


def test_duoi_hai_cum_co_ma_thi_khong_ghi_so_nao_ve_phuong_sai():
    """SAP: dưới hai cụm có mã thì chỉ báo ước lượng điểm. Hai số đo mới cũng là phương sai theo cụm nên để trống."""
    import phan_tich_sap_bo_sung as P

    from tests.test_quy_tac_sap_nhe_20261223 import CUM, _df_cum

    df, cot, _nk = P.ap_quy_tac_cum(_df_cum(1, moi=120, thieu=30, gan_thieu=0.2), "bs", CUM)
    mi = RSA.multiple_imputation_model(df, "y", "pk", ["x1"], "poisson_pr", 10, cot, {}, dem_cum_co_ma=True)
    for x in [*mi["results"], *mi["tho"]]:
        assert {k for k, v in x.items() if isinstance(v, float)} <= {"PR", "PR_adj", "b", "mcse"} and x["khong_ktc"], x


# ───────────────────────────── phía R ─────────────────────────────
def test_script_r_ghi_du_so_do_ma_phep_so_can():
    dong = re.search(r"he\[\[ten\[\[vk\]\]\]\] <- list\((.*?)\n      \}", R.MAU_R, re.S).group(1)
    assert R.MI_KHOA == RSA.KHOA_THANG_MO_HINH
    for khoa in R.MI_KHOA:
        assert f"{khoa} = g${khoa}[[vk]]" in dong, khoa
    ham = R.MAU_R[R.MAU_R.index("gop_rubin <- function"):]
    ham = ham[:ham.index("\n}\n")]
    assert "ps_trong = rowMeans(u), sd_ps_trong = apply(u, 1, stats::sd)" in ham
