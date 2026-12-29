"""Gán dữ liệu thiếu theo loại biến (29/12/2026), phần R: hai hàm gán `logitboot` và `dadanhboot` chạy trong gói mice
là lượt gán CHÍNH, Python gán lại để so (xem `test_gan_theo_loai_bien_20261229.py` cho phần Python). Kiểm: xác suất
gán của hai bên trùng nhau trên cùng mẫu, kể cả khi phải dùng dữ liệu tăng cường; độ phủ của khoảng tin cậy 95 %; chạy
trọn từ dòng lệnh tới bảng đối chiếu. Máy không có R ⇒ bỏ qua, trừ các phép kiểm chữ của script. Dữ liệu đều mô phỏng;
không PII."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import cau_noi_r as R  # noqa: E402
import gan_theo_loai_bien as GTL  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_cau_noi_r_mi_20261122 import CAN_R, _khung_main, _mi_cua  # noqa: E402
from tests.test_gan_theo_loai_bien_20261229 import DA_DANH, LOGIT, THAT, mo_phong  # noqa: E402
from tests.test_run_stats_mi_nhanh_poisson_cum_20261122 import _ke_hoach_va_df  # noqa: E402


def _chay_ham(tmp_path: Path, bang: dict, than: str):
    """Các hàm gán của cầu nối R (`R_HAM_MO_HINH`, đúng mã mọi script sinh ra dùng) rồi `than`; `bang` = {tên: ma trận
    có cột} đọc thành khung dữ liệu cùng tên; trả đối tượng RA."""
    doc = ""
    for ten, b in bang.items():
        b.to_csv(tmp_path / f"{ten}.csv", index=False, na_rep="NA")
        doc += f'{ten} <- utils::read.csv("{ten}.csv")\n'
    (tmp_path / "t.R").write_text(R.ascii_hoa_chuoi_r(
        R.R_HAM_MO_HINH + doc + than + '\njsonlite::write_json(RA, "ra.json", auto_unbox = TRUE, digits = I(17))\n'),
        encoding="utf-8", newline="\n")
    kq = R.chay_r(R.tim_r(), [str(tmp_path / "t.R")], thu_muc=tmp_path, thoi_han=300)
    assert kq[0] == 0, kq[2]
    return json.loads((tmp_path / "ra.json").read_text(encoding="utf-8"))


# ───────────────────────────── cùng mẫu thì cùng xác suất ─────────────────────────────
def _cac_mau():
    """{tên: (biến dự báo, mức 0…k − 1, số mức, mô hình có nghiệm không)}; cột cuối là tổ hợp của hai cột đầu."""
    rng = np.random.default_rng(3)
    x = np.column_stack([rng.normal(50, 12, 500), rng.binomial(1, 0.3, 500), rng.binomial(1, 0.05, 500),
                         rng.normal(size=500)])
    x = np.column_stack([x, 2 * x[:, 0] - 3 * x[:, 1]])
    eta = np.column_stack([np.zeros(500), -1 + 0.03 * (x[:, 0] - 50), -2 + 0.8 * x[:, 3], -2.5 + 0.5 * x[:, 1]])
    p = np.exp(eta) / np.exp(eta).sum(axis=1, keepdims=True)
    z = (rng.random(500)[:, None] > p.cumsum(axis=1)[:, :-1]).sum(axis=1)
    hiem = x[:, 2] == 1
    return {"hai_muc": (x, (z > 0).astype(int), 2, True), "bon_muc": (x, z, 4, True),
            "hai_muc_tach": (x, np.where(hiem, 0, z > 0).astype(int), 2, False),
            "bon_muc_tach": (x, np.where(hiem & (z == 3), 0, z), 4, False),
            "muc_vang": (x, np.where(z == 3, 0, z), 4, False)}


@CAN_R
def test_xac_suat_gan_cua_r_trung_python(tmp_path):
    """Newton của Python và glm.fit, nnet::multinom của R: cùng kết luận có nghiệm hay không, xác suất lệch dưới
    1e-7."""
    mau = _cac_mau()
    ra = _chay_ham(tmp_path, {k: pd.DataFrame(np.column_stack([np.full(500, so), z, x])) for k, (x, z, so, _)
                              in mau.items()}, f"""
RA <- lapply(list({', '.join(f'{k} = {k}' for k in mau)}), function(v) {{
  k <- v[1, 1]; x <- .mi_thiet_ke(v[, -(1:2)]); z <- v[, 2] + 1; w <- rep(1, nrow(x))
  B <- .mi_khop_muc(x, z, w, k); co <- !is.null(B)
  if (!co) {{
    t <- .mi_tang_cuong(x, k)
    B <- .mi_khop_muc(rbind(x, t$x), c(z, t$z), c(w, rep(t$w, length(t$z))), k)
  }}
  list(co = co, p = .mi_xac_suat(x, B))
}})""")
    for ten, (x, z, so, co_nghiem) in mau.items():
        X = GTL.thiet_ke(x)
        B = GTL.khop(X, z, so)
        assert (B is not None) == ra[ten]["co"] == co_nghiem, ten
        if B is None:
            Xt, zt, w = GTL.tang_cuong(X, so)
            B = GTL.khop(np.vstack([X, Xt]), np.r_[z, zt], so, np.r_[np.ones(500), np.full(len(zt), w)])
        p = np.array(ra[ten]["p"])
        assert GTL.xac_suat(X, B) == pytest.approx(p, abs=1e-7), ten
        assert p.min() > 1e-6, (ten, p.min())  # nhóm bị tách không nhận xác suất 0 giả


@CAN_R
def test_du_lieu_tang_cuong_trung_ham_augment_cua_mice(tmp_path):
    ra = _chay_ham(tmp_path, {"D": pd.DataFrame(_cac_mau()["bon_muc"][0][:60, :4])}, """
x <- .mi_thiet_ke(D); y <- rep(1:3, length.out = nrow(x)); n <- nrow(x)
g <- mice:::augment(y, rep(c(TRUE, FALSE), n / 2), x[, -1], rep(c(FALSE, TRUE), n / 2)); m <- .mi_tang_cuong(x, 3)
RA <- list(lech_x = max(abs(as.matrix(g$x[-seq_len(n), ]) - m$x[, -1])), lech_w = max(abs(g$w[-seq_len(n)] - m$w)),
           cung_muc = identical(as.integer(g$y[-seq_len(n)]), as.integer(m$z)), so_dong = nrow(m$x))""")
    assert ra["so_dong"] == 2 * 4 * 3 and ra["cung_muc"] is True and max(ra["lech_x"], ra["lech_w"]) < 1e-12


@CAN_R
def test_r_rut_lai_tham_so_o_moi_lan_gan(tmp_path):
    """Như phép kiểm phía Python: 100 người có số liệu, 2.000 người thiếu, cột dự báo hằng (bị bỏ khỏi mô hình) ⇒ tỷ
    lệ gán được dao động giữa các lần với phương sai p(1 − p)(1/100 + 1/2.000), không phải p(1 − p)/2.000."""
    ra = _chay_ham(tmp_path, {}, """
set.seed(7)
lan <- function(muc, ham) replicate(300, mean(ham(rep(muc, length.out = 2100), rep(c(TRUE, FALSE), c(100, 2000)),
                                                  matrix(1, 2100, 1)) == max(muc)))
RA <- list(hai = lan(0:1, mice.impute.logitboot), ba = lan(1:3, mice.impute.dadanhboot))""")
    for ten, p in (("hai", 0.5), ("ba", 0.33)):
        assert np.var(ra[ten], ddof=1) == pytest.approx(p * (1 - p) * (1 / 100 + 1 / 2000), rel=0.3), ten
        assert np.mean(ra[ten]) == pytest.approx(p, abs=0.015), ten


# ───────────────────────────── độ phủ khi chạy trong mice ─────────────────────────────
@CAN_R
@pytest.mark.parametrize("loai", [LOGIT, DA_DANH])
def test_do_phu_khoang_tin_cay_khi_gan_bang_mice(tmp_path, loai):
    """Cùng kịch bản, cùng tiêu chí với phần Python: 100 lần lặp, 300 người, m = 10."""
    ham = "logitboot" if loai == LOGIT else "dadanhboot"
    bien = "x" if loai == LOGIT else "factor(x)"
    ra = _chay_ham(tmp_path, {"D": pd.concat([mo_phong(loai, 300, 1000 + i) for i in range(100)])}, f"""
RA <- lapply(1:100, function(i) {{
  d <- D[(i - 1) * 300 + 1:300, ]
  g <- mice::mice(d, m = 10, maxit = 1, method = c(y = "", z = "", x = "{ham}"), seed = i, printFlag = FALSE)
  q <- sapply(1:10, function(j) {{
    f <- glm(y ~ z + {bien}, family = binomial, data = mice::complete(g, j)); c(coef(f)[-(1:2)], diag(vcov(f))[-(1:2)])
  }})
  k <- nrow(q) / 2; b <- q[1:k, , drop = FALSE]; u <- q[k + 1:k, , drop = FALSE]
  list(b = I(rowMeans(b)), se = I(sqrt(rowMeans(u) + 1.1 * apply(b, 1, var))))
}})""")
    b, se = (np.array([x[k] for x in ra]) for k in ("b", "se"))
    that = np.array(list(THAT[loai].values()))
    phu = (np.abs(b - that) <= 1.96 * se).mean(axis=0)
    assert (phu >= 0.88).all(), phu
    assert (np.abs(b.mean(axis=0) - that) / (b.std(axis=0, ddof=1) / 10) < 3).all(), (b.mean(axis=0), that)


# ───────────────────────────── chạy trọn ─────────────────────────────
def _du_lieu(n: int = 900) -> "pd.DataFrame":
    """Kết cục theo cụm; phơi nhiễm hai mức, hiệp biến ba mức, tuổi và chỉ số bệnh kèm đều thiếu; `thang` là tuổi tính
    theo tháng, gần trùng tuổi (mice mặc định bỏ khỏi mô hình gán)."""
    rng = np.random.default_rng(5)
    tuoi, gioi, cum = rng.normal(60, 10, n), rng.binomial(1, 0.45, n), np.repeat(np.arange(30), n // 30)
    eta = np.column_stack([np.zeros(n), -0.4 + 0.03 * (tuoi - 60), -1 + 0.5 * gioi])
    p = np.exp(eta) / np.exp(eta).sum(axis=1, keepdims=True)
    k = 1 + (rng.random(n)[:, None] > p.cumsum(axis=1)[:, :-1]).sum(axis=1)
    b = rng.binomial(1, 1 / (1 + np.exp(1.2 - 0.04 * (tuoi - 60) - 0.5 * (k == 2))))
    y = rng.binomial(1, np.clip(0.2 * np.exp(0.35 * b + 0.3 * (k == 3) + 0.01 * (tuoi - 60)), 0, 0.95))
    d = pd.DataFrame({"record_id": [f"R{i}" for i in range(n)], "y": y, "b": b, "k": k, "tuoi": np.round(tuoi, 1),
                      "gioi": gioi, "thang": np.round(12 * tuoi + rng.normal(0, 2, n)), "cum": cum})
    for c, ty in (("b", 0.2), ("k", 0.15), ("tuoi", 0.1)):
        d.loc[rng.random(n) < ty * (0.6 + 0.8 * y), c] = np.nan
    return d


@pytest.fixture(scope="module")
def tron(tmp_path_factory):
    """Một lượt chạy trọn từ dòng lệnh (run_stats_analysis.py rồi cầu nối R), dùng chung cho các phép kiểm dưới."""
    d = _du_lieu()
    tu_dien = [["Variable / Field Name", "Field Type", "Field Label", "Identifier?"], *[[c, "text", c, ""] for c in d]]
    mp = pytest.MonkeyPatch()
    try:
        thu_muc, dc = _khung_main(
            tmp_path_factory.mktemp("tron"), mp, "GAN-LOAI", d, tu_dien,
            ["--outcome", "y", "--group", "b", "--covariates", "k,tuoi,gioi", "--outcome-type", "poisson_pr",
             "--hiep-bien-phan-loai", "k", "--cot-cum", "cum", "--bien-phu-tro-gan", "thang",
             "--cach-gan", "theo_loai_bien"])
    finally:
        mp.undo()
    return thu_muc, dc, json.loads((thu_muc / "G6_analysis_summary.json").read_text(encoding="utf-8"))


@CAN_R
def test_that_moi_dong_khop_ca_phan_tich_lan_phan_gan(tron):
    """Bảng đối chiếu có hai lớp: R chạy lại cả Bảng 5, và Python gán lại đúng phần gán mà lượt chính giao cho mice."""
    _d, dc, tom = tron
    mi = tom["multiple_imputation"]
    assert dc["dem"]["lech"] == dc["dem"]["khong_so_duoc"] == 0, dc["dem"]
    assert mi["cach_gan_tung_bien"] == {"b": LOGIT, "k": DA_DANH, "tuoi": GTL.SO_KHOP}
    assert set(_mi_cua(dc)) == {"b", "k_2", "k_3", "tuoi", "gioi"}
    gan = [x for x in dc["dong"] if x["muc"].startswith("Phần gán")]
    assert len(gan) == 10 and all("Python gán lại" in x["muc"] and x["trang_thai"] == "khop" for x in gan)
    assert gan == mi["kiem_cheo_gan"]["dong"] and not dc.get("canh_bao")  # `thang` ở lại mô hình gán, không cảnh báo
    assert tom["dac_ta_phan_tich"]["cach_gan"] == "theo_loai_bien"


@CAN_R
def test_that_bang_5_noi_dung_cach_da_chay(tron):
    d, _dc, tom = tron
    mi, bang = tom["multiple_imputation"], (d / "G6_table5_multiple_imputation.txt").read_text(encoding="utf-8")
    assert f"gói mice {mi['gan_bang']['mice']} của R {mi['gan_bang']['r']}" in bang
    for dong in ("hồi quy logistic: b\n", "hồi quy logistic đa danh: k\n", "so khớp trung bình dự đoán: tuoi\n",
                 "Python gán lại cùng cách: 10/10 hệ số khớp", "PMID 21225900", "PMID 24903709"):
        assert dong in bang, dong
    assert "PMM kiểu 1" not in bang and "CHƯA KHỚP" not in bang


@CAN_R
def test_that_script_gan_da_luu_chay_lai_ra_dung_bang_5(tron, tmp_path, monkeypatch):
    """Script lưu cạnh kết quả là đúng script đã chạy: chạy lại trên cùng khung biến, phân tích lại từng bộ và gộp ⇒
    trùng từng số của Bảng 5. Script không mang dữ liệu."""
    d, _dc, tom = tron
    mi = tom["multiple_imputation"]
    script = d / mi["gan_bang"]["script"]
    assert script.name == "G6_gan_da_tri.R" and "R17" not in script.read_text(encoding="utf-8")
    khung = _du_lieu().drop(columns="record_id").astype(float)
    khung[["y", "b", "k", "tuoi", "gioi", "thang"]].to_csv(tmp_path / "k.csv", index=False, na_rep="NA")
    kq = R.chay_r(R.tim_r(), [str(script), (tmp_path / "k.csv").as_posix(), (tmp_path / "ra.json").as_posix()],
                  thu_muc=tmp_path, thoi_han=300)
    assert kq[0] == 0, kq[2]
    ra = json.loads((tmp_path / "ra.json").read_text(encoding="utf-8"))
    assert ra["cach"] == {"b": "logitboot", "k": "dadanhboot", "tuoi": "pmmboot"}
    assert {v for hang in ra["gan"]["k"] for v in hang} == {1, 2, 3}
    monkeypatch.setattr(R, "gan_bang_mice", lambda *a, **k: {**ra, "cach": mi["cach_gan_tung_bien"]})
    monkeypatch.setattr(RSA, "_kem_gan_lai", lambda mi_, chay: mi_)
    khung, bg = RSA.mo_rong_bien_gia(khung, ["k"])
    lai = RSA.multiple_imputation_model(khung, "y", "b", ["k", "tuoi", "gioi"], "poisson_pr", 20, "cum", bg,
                                        bien_phu_tro=["thang"], cach_gan=GTL.THEO_LOAI_BIEN)
    assert json.loads(json.dumps(lai["results"])) == mi["results"]


@CAN_R
def test_that_bien_phai_sinh_duoc_tinh_lai_trong_vong_gan(tmp_path):
    """Biến phái sinh có cột nguồn chỉ áp cho một nhóm con: mice gán cột nguồn trong đúng nhóm rồi tính lại; mã 3
    («không làm») không bao giờ gán cho người đã làm. Biến hai mức thiếu kèm theo đi bằng logistic."""
    kh, d = _ke_hoach_va_df(tmp_path)
    d["thuoc"] = np.random.default_rng(1).binomial(1, 0.3, len(d)).astype(float)
    d.loc[np.random.default_rng(2).random(len(d)) < 0.1, "thuoc"] = np.nan
    d, bg = RSA.mo_rong_bien_gia(d, ["hba1c_3muc"])
    mi = RSA.multiple_imputation_model(d, "y", "tuoi", ["hba1c_3muc", "thuoc"], "poisson_pr", 10, None, bg, kh,
                                       cach_gan=GTL.THEO_LOAI_BIEN)
    assert mi["cach_gan_tung_bien"] == {"hba1c_gt": GTL.SO_KHOP, "thuoc": LOGIT}, mi.get("error")
    assert set(mi["gan_theo_nhanh"]["bien"]["hba1c_3muc"]["ma_da_gan"]) <= {"1", "2"}
    assert {x["trang_thai"] for x in mi["kiem_cheo_gan"]["dong"]} == {"khop"}


@CAN_R
def test_that_muc_hiem_dung_du_lieu_tang_cuong_va_van_khop(tmp_path):
    """Mức 3 chỉ có mười hai người, có lần gán không người nào của mức đó mang một giá trị hiệp biến. Lượt chạy không
    sập, bảng nói rõ số lần dùng dữ liệu tăng cường, hai phần mềm vẫn khớp trong sai số Monte Carlo."""
    d = _du_lieu(600)
    d["k"] = d["k"].where(d["k"] != 3, 1)
    d.loc[np.flatnonzero(d["k"].notna())[:12], "k"] = 3.0
    d, bg = RSA.mo_rong_bien_gia(d.drop(columns=["record_id", "thang"]).astype(float), ["k"])
    mi = RSA.multiple_imputation_model(d, "tuoi", "b", ["k", "gioi"], "continuous", 10, None, bg,
                                       cach_gan=GTL.THEO_LOAI_BIEN)
    assert not mi.get("error"), mi
    so_lan = mi["tang_cuong"]["k"]
    assert 0 < so_lan < 100 and f"k {so_lan}/100 lần gán" in RSA.format_mi_text(mi)
    assert {x["trang_thai"] for x in mi["kiem_cheo_gan"]["dong"]} == {"khop"}, mi["kiem_cheo_gan"]


# ───────────────────────────── hồi quy thứ tự ─────────────────────────────
@CAN_R
def test_that_hoi_quy_thu_tu_gan_theo_loai_bien(tmp_path):
    """Phân tích bổ sung hồi quy thứ tự: khai cách gán ⇒ từng cột đi đúng mô hình; ước lượng khớp phép tính độc lập bằng
    Python (gán lại, khớp mô hình thứ tự, gộp) trong sai số Monte Carlo của hai bên."""
    from tests import test_phan_tich_sap_bo_sung_20261122 as T

    d, rng = T._gia_lap(n=700), np.random.default_rng(4)
    d["kenh"] = rng.integers(1, 5, len(d)).astype(float)
    for c in ("cho", "gioi", "kenh", "tuoi"):
        d.loc[rng.random(len(d)) < 0.12, c] = np.nan
    ch = dict(T.CO_SO, bien_the="thuong", covariates=["tuoi", "gioi", "kenh"], phan_loai=["gioi", "kenh"], mi=10,
              hat_giong=11, cach_gan="theo_loai_bien")
    kq, _ = T._chay_r("thu_tu", ch, d, tmp_path)
    assert kq["mi"]["cach_gan_tung_bien"] == {"cho": GTL.SO_KHOP, "tuoi": GTL.SO_KHOP, "gioi": LOGIT, "kenh": DA_DANH}
    assert "hồi quy logistic đa danh" in kq["mi"]["cach"] and "mice pmmboot" not in kq["mi"]["cach"]
    k = d[["g1", "cho", "tuoi", "gioi", "kenh"]].assign(cho=d["cho"] / 15)
    bo = RSA.BoGanPMM(k, None, ["gioi", "kenh"], rng=np.random.default_rng(3),
                      cach=GTL.cach_theo_loai(k, ["gioi", "kenh"]))
    b = []
    for _ in range(10):
        x, bg = RSA.mo_rong_bien_gia(bo.mot_bo().assign(ban=d["ban"].to_numpy()), ["gioi", "kenh"])
        m = RSA.ordinal_model(x, "g1", "cho", RSA.mo_rong_hiep_bien(["tuoi", "gioi", "kenh"], bg), cluster_col="ban")
        b.append(np.log(next(r["OR_adj"] for r in m["results"] if r["variable"] == "cho")))
    lech = abs(kq["mi"]["x"]["cho"]["b"] - np.mean(b))
    assert lech <= 5 * np.std(b, ddof=1) * np.sqrt(2 / 10) + 1e-3, (lech, np.std(b, ddof=1))


# ───────────────────────────── script tái lặp ─────────────────────────────
def _mi_gia(**them) -> dict:
    return {"n_imputations": 10, "gan_bang": {"script": "G6_gan_da_tri.R"},
            "cach_gan_tung_bien": {"b": LOGIT, "k": DA_DANH, "tuoi": GTL.SO_KHOP, "la": LOGIT}, **them}


@CAN_R
@pytest.mark.parametrize("cum", [None, "cum"])
def test_that_script_tai_lap_gan_theo_loai_bien(tmp_path, cum):
    """Khối gán của script tái lặp chạy được bằng hàm dựng sẵn của mice và chọn đúng logreg, polyreg, pmm; cột không có
    trong khung (`la`) không làm script dừng."""
    d = _du_lieu().drop(columns=["record_id", "thang"])
    d.to_csv(tmp_path / "data.csv", index=False)
    kb = RSA.generate_r_script("S", "G6", "y", "b", ["k", "tuoi", "gioi"], "binary", cum, ["k"], _mi_gia())
    khoi = kb[kb.index("# 3d."):kb.index("# 4. Kiểm tra giả định")]
    (tmp_path / "t.R").write_text(R.ascii_hoa_chuoi_r(
        'library(sandwich)\ndata <- read.csv("data.csv")\n' + khoi
        + 'jsonlite::write_json(list(cach = as.list(imp$method), '
        'm = imp$m), "ra.json", auto_unbox = TRUE)\n'), encoding="utf-8", newline="\n")
    kq = R.chay_r(R.tim_r(), [str(tmp_path / "t.R")], thu_muc=tmp_path, thoi_han=300)
    assert kq[0] == 0, kq[2]
    ra = json.loads((tmp_path / "ra.json").read_text(encoding="utf-8"))
    cach = {k: v for k, v in ra["cach"].items() if v}
    assert ra["m"] == 10 and cach == {"b": "logreg", "k": "polyreg", "tuoi": "pmm"}


def test_script_tai_lap_khong_khai_thi_giu_nguyen_tung_chu():
    """Kết quả gán không có cách gán theo loại biến (hay lượt cũ, hay không gán) ⇒ script y như trước."""
    goi = ("S", "G6", "y", "b", ["k", "tuoi"], "binary", None, ["k"])
    for mi in (None, {"skipped": True}, {"n_imputations": 40, "phuong_phap_gan": "PMM"}):
        kb = RSA.generate_r_script(*goi, mi)
        assert 'imp <- mice(data[, vars_mi], m = 20, method = "pmm", seed = 42, printFlag = FALSE)' in kb
        assert "d_mi" not in kb and "theo loại biến" not in kb
    sc = RSA._generate_r_script_survival("S", "G6", "t", "e", "b", ["k"],
                                         gan_da_tri={"results": [1], "n_imputations": 20})
    assert 'mice(d_mi, m = 20, method = "pmm", predictorMatrix = pred_mi' in sc and "factor(d_mi" not in sc


def test_script_tai_lap_song_con_theo_loai_bien():
    sc = RSA._generate_r_script_survival("S", "G6", "t", "e", "b", ["k", "tuoi"], gan_da_tri=_mi_gia(results=[1]))
    doi = sc.index('for (v in intersect(c("b", "k", "la"), names(d_mi)))')
    khung = sc.index("make.predictorMatrix(d_mi)")
    assert doi < khung and 'm = 10, defaultMethod = c("pmm", "logreg", "polyreg", "polr"), predictorMatrix' in sc
    assert 'method = "pmm"' not in sc and "G6_gan_da_tri.R" in sc


# ───────────────────────────── nối hai lượt gán (không cần R) ─────────────────────────────
def _mice_gia(doi=None):
    """Thay lượt gán của R bằng một lượt Python khác hạt giống; `doi`: hàm sửa giá trị gán, để giả một lượt gán sai."""
    def gan(khung, *, m, hat_giong, bien, phan_loai, **_):
        cach = GTL.cach_theo_loai(khung[bien], phan_loai)
        bo = RSA.BoGanPMM(khung[bien], None, phan_loai, rng=np.random.default_rng(hat_giong + 1), cach=cach)
        ds = [bo.mot_bo() for _ in range(m)]
        gia = {c: np.column_stack([b.loc[khung[c].isna().to_numpy(), c] for b in ds]) for c in cach}
        return {"gan": doi(gia) if doi else gia, "cach": cach, "tang_cuong": {c: int(c == "k") * 3 for c in cach},
                "r": "4.6.2", "phien_ban": {"mice": "3.19.0", "nnet": "7.3.21"}}
    return gan


def _chay_gia(monkeypatch, doi=None, m: int = 10) -> dict:
    monkeypatch.setattr(R, "gan_bang_mice", _mice_gia(doi))
    d, bg = RSA.mo_rong_bien_gia(_du_lieu(600).drop(columns=["record_id", "thang"]).astype(float), ["k"])
    return RSA.multiple_imputation_model(d, "y", "b", ["k", "tuoi", "gioi"], "poisson_pr", m, "cum", bg,
                                         cach_gan=GTL.THEO_LOAI_BIEN)


def test_hai_luot_gan_khop_thi_bang_5_va_bang_doi_chieu_deu_noi_khop(monkeypatch):
    mi = _chay_gia(monkeypatch)
    dong = mi["kiem_cheo_gan"]["dong"]
    assert len(dong) == 10 and {x["trang_thai"] for x in dong} == {"khop"}, [x["ghi_chu"] for x in dong]
    bang = RSA.format_mi_text(mi)
    for chu in ("Phép gán: gói mice 3.19.0 của R 4.6.2", "hồi quy logistic: b\n", "hồi quy logistic đa danh: k\n",
                "so khớp trung bình dự đoán: tuoi\n", "vì có mức hoặc ô quá ít người: k 3/100 lần gán",
                "Python gán lại cùng cách: 10/10 hệ số khớp"):
        assert chu in bang, chu
    assert mi["tang_cuong"] == {"b": 0, "k": 3} and "CHƯA KHỚP" not in bang and "PMM kiểu 1" not in bang


def test_luot_gan_cua_r_sai_thi_kiem_cheo_bat_duoc(monkeypatch):
    """Lượt chính gán mọi người thiếu phơi nhiễm vào nhóm có phơi nhiễm: ước lượng nhóm phải lệch quá sai số Monte
    Carlo, ở Bảng 5 lẫn ở bảng đối chiếu mà cổng G6 đọc."""
    mi = _chay_gia(monkeypatch, lambda g: {**g, "b": np.ones_like(g["b"])})
    lech = [x for x in mi["kiem_cheo_gan"]["dong"] if x["trang_thai"] == "lech"]
    assert any(x["muc"].endswith("— b") for x in lech), mi["kiem_cheo_gan"]
    assert "CHƯA KHỚP: Phần gán" in RSA.format_mi_text(mi)
    rr = {"mi": {"m": 10, "n": mi["n_total"], "suy_luan": "t(G-1)", "he_so": {}}}
    assert [x for x in R._mi({"multiple_imputation": mi}, rr, {}) if x["trang_thai"] == "lech"][:len(lech)] == lech


def test_khong_gan_lai_duoc_thi_ghi_chua_so_duoc(monkeypatch):
    """Python không gán lại được, hoặc số bộ gán quá ít để so: ghi «không so được» kèm lý do, không im lặng."""
    it = _chay_gia(monkeypatch, m=5)["kiem_cheo_gan"]["dong"]
    assert [x["trang_thai"] for x in it] == ["khong_so_duoc"] and "m = 5" in it[0]["ghi_chu"]
    monkeypatch.setattr(GTL, "gan", lambda *a: (_ for _ in ()).throw(ValueError("mô hình gán không ước lượng được")))
    mi = {"cach_gan": GTL.THEO_LOAI_BIEN, "model": "poisson_hc0_mi", "n_imputations": 10, "results": []}
    d = _du_lieu(120)[["y", "b", "tuoi"]].astype(float)
    chay = lambda **g: RSA._mi_tu_lap(d, "y", ["b", "tuoi"], "poisson_pr", True, {}, None, 10, None, **g)  # noqa: E731
    ra = RSA._kem_gan_lai(mi, chay)
    assert "không ước lượng được" in ra["kiem_cheo_gan"]["dong"][0]["ghi_chu"]
    thieu = R._mi({"multiple_imputation": {**mi, "results": [{"variable": "b"}], "n_imputations": 20}},
                  {"mi": {"m": 20, "he_so": {}}}, {})
    assert thieu[-1]["trang_thai"] == "khong_so_duoc" and "không có phần Python gán lại" in thieu[-1]["ghi_chu"]


def test_r_va_python_chon_cach_gan_khac_nhau_la_loi(monkeypatch):
    goc = _mice_gia()
    monkeypatch.setattr(R, "gan_bang_mice", lambda *a, **k: {**goc(*a, **k), "cach": {"b": GTL.SO_KHOP}})
    mi = RSA.multiple_imputation_model(_du_lieu(120)[["y", "b", "gioi"]].astype(float), "y", "b", ["gioi"], "binary", 5,
                                       cach_gan=GTL.THEO_LOAI_BIEN)
    assert "chọn cách gán khác nhau" in mi["error"]


@pytest.mark.parametrize("cox", [False, True])
def test_dong_lenh_dua_cach_gan_toi_luot_gan_o_ca_hai_nhanh(tmp_path, monkeypatch, cox):
    """`--cach-gan` tới được lượt gán ở nhánh hồi quy lẫn nhánh Cox: script gán ghi cạnh kết quả, đặc tả đã chạy và
    script tái lặp ghi lại cách gán."""
    from tests import test_gan_da_tri_cox_20261224 as TC

    noi_ghi, ham = [], _mice_gia()
    monkeypatch.setattr(R, "gan_bang_mice", lambda k, *, luu=None, **t: (noi_ghi.append(luu), ham(k, **t))[1])
    nhanh = TC.SC if cox else ("--outcome", "y", "--outcome-type", "binary")
    tom, d, chu = TC._chay(tmp_path, monkeypatch, TC._du_lieu(300).assign(y=lambda t: t["e"]), *nhanh,
                           "--n-imputations", "5", "--cach-gan", GTL.THEO_LOAI_BIEN)
    mi = tom["multiple_imputation"]
    assert mi["model"] == ("cox_mi" if cox else "logistic_mi"), chu[-600:]
    assert mi["cach_gan_tung_bien"] == {"x2": GTL.SO_KHOP, "x3": LOGIT}
    assert noi_ghi == [d / "G6_gan_da_tri.R"] and mi["gan_bang"]["script"] == "G6_gan_da_tri.R"
    assert tom["dac_ta_phan_tich"]["cach_gan"] == GTL.THEO_LOAI_BIEN
    script = (d / ("G6_survival_syntax.R" if cox else "G6_analysis_syntax.R")).read_text(encoding="utf-8")
    assert '"logreg"' in script and "G6_gan_da_tri.R" in script


def test_benh_chung_ghep_cap_cung_gan_theo_loai_bien(monkeypatch):
    from tests.test_ghep_cap_mi_hiem_co_mau_20261123 import _df_ghep_thieu

    monkeypatch.setattr(R, "gan_bang_mice", _mice_gia())
    mi = RSA.multiple_imputation_model(_df_ghep_thieu(), "y", "x", ["z", "a"], "binary", 10, bo_ghep="bo",
                                       bien_ghep=["gioi", "tuoi"], cach_gan=GTL.THEO_LOAI_BIEN)
    assert mi["model"] == "logistic_dk_mi", mi.get("error")
    assert mi["cach_gan_tung_bien"] == {"z": LOGIT} and mi["gan_bang"]["mice"] == "3.19.0"
    assert {x["trang_thai"] for x in mi["kiem_cheo_gan"]["dong"]} == {"khop"}, mi["kiem_cheo_gan"]


def test_r_nhan_du_cot_nguon_va_cong_thuc_cua_bien_phai_sinh_va_loi_cua_r_khong_bi_nuot(tmp_path, monkeypatch):
    """Biến phái sinh tính lại trong vòng gán của mice: khung gửi sang R có cột nguồn và cột điều kiện, script có công
    thức và nhánh. R dừng giữa chừng ⇒ Bảng 5 là lỗi kèm lời của R, không thay bằng lượt Python."""
    thay = {}

    def r_dung(rs, tham_so, **_):
        thay.update(ma=Path(tham_so[0]).read_text(encoding="utf-8"), khung=pd.read_csv(tham_so[1]))
        return 1, "", "Error: het bo nho"

    monkeypatch.setattr(R, "tim_r", lambda: "Rscript")
    monkeypatch.setattr(R, "chay_r", r_dung)
    kh, d = _ke_hoach_va_df(tmp_path)
    d, bg = RSA.mo_rong_bien_gia(d, ["hba1c_3muc"])
    mi = RSA.multiple_imputation_model(d, "y", "tuoi", ["hba1c_3muc"], "poisson_pr", 10, None, bg, kh,
                                       cach_gan=GTL.THEO_LOAI_BIEN)
    assert "het bo nho" in mi["error"] and "results" not in mi
    assert {"y", "tuoi", "hba1c_3muc", "hba1c_gt", "co_hba1c"} == set(thay["khung"])
    assert 'MI_THU_DONG <- c("hba1c_3muc")' in thay["ma"] and 'MI_CACH_GAN <- "theo_loai_bien"' in thay["ma"]
    assert 'MI_NHANH <- list("hba1c_gt" = function(d)' in thay["ma"] and 'di[["hba1c_3muc"]] <- ' in thay["ma"]


# ───────────────────────────── chữ của script R (chạy được cả khi máy không có R) ─────────────────────────────
def test_r_chi_doi_cach_gan_khi_dac_ta_khai():
    """Tham số mặc định của khối gán là pmm; chỉ nhánh theo_loai_bien đổi hàm gán và cờ của mice."""
    k = R.R_GAN_DA_TRI
    assert k in R.MAU_R and k in R._MAU_GAN  # lượt kiểm chéo và lượt chính dùng cùng một khối gán
    assert re.search(r'MI_CACH_GAN <- "pmm"', R.khoi_mi_r({}, Path("."), Path("k.csv")))
    dong = [x.strip() for x in k.splitlines() if "MI_CACH_GAN" in x]
    assert dong == ['if (identical(MI_CACH_GAN, "theo_loai_bien")) pp_gan[can_gan] <- .mi_cach(k[can_gan])',
                    'imp <- if (identical(MI_CACH_GAN, "theo_loai_bien")) {']
    for cu in ('pp_gan <- stats::setNames(rep("pmmboot", ncol(k)), names(k))', "seed = MI_HAT, printFlag = FALSE)\n"):
        assert cu in k
