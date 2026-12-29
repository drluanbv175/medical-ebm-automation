"""Gán dữ liệu thiếu theo loại biến (29/12/2026): hồi quy logistic cho biến hai mức, hồi quy logistic đa danh cho biến
định danh từ ba mức — White, Royston & Wood 2011 (PMID 21225900) mục 2.2 và 2.3; mức quá ít người xử lý bằng dữ liệu
tăng cường (White, Daniel & Royston 2010, PMID 24748700). Tệp này kiểm phần Python: hệ số trùng statsmodels, tham số
rút lại ở mỗi lần gán, mức hiếm không cho xác suất 0 hoặc 1 giả, và độ phủ của khoảng tin cậy 95 % qua mô phỏng có hạt
giống. Phần R (lượt gán chính) ở `test_gan_theo_loai_bien_r_20261229.py`. Dữ liệu đều mô phỏng; không PII."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
sm = pytest.importorskip("statsmodels.api")
import gan_theo_loai_bien as GTL  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

LOGIT, DA_DANH = GTL.LOGISTIC, GTL.DA_DANH
#: hệ số thật trong mô hình phân tích của hai kịch bản mô phỏng; bốn mức định danh không xếp theo chiều tăng của mã số
THAT = {LOGIT: {"x": 0.8}, DA_DANH: {"x_2": 1.0, "x_3": -0.7, "x_4": 0.7}}


def mo_phong(loai: str, n: int, giong: int):
    """y (0/1) phụ thuộc x và z; x thiếu khoảng 30 %, nhiều hơn ở người có y = 1 và z cao (MAR)."""
    rng = np.random.default_rng(giong)
    z = rng.normal(size=n)
    if loai == LOGIT:
        x = (rng.random(n) < 1 / (1 + np.exp(0.5 - 0.7 * z))).astype(float)
        lp = THAT[loai]["x"] * x
    else:
        eta = np.column_stack([np.zeros(n), 0.1 + 0.5 * z, -0.1 - 0.4 * z, 0.3 * z])
        p = np.exp(eta) / np.exp(eta).sum(axis=1, keepdims=True)
        x = 1.0 + (rng.random(n)[:, None] > p.cumsum(axis=1)[:, :-1]).sum(axis=1)
        lp = sum(b * (x == int(k[-1])) for k, b in THAT[loai].items())
    y = (rng.random(n) < 1 / (1 + np.exp(0.6 - lp - 0.4 * z))).astype(float)
    x[rng.random(n) < 1 / (1 + np.exp(1.4 - 0.8 * y - 0.4 * z))] = np.nan
    return pd.DataFrame({"y": y, "z": z, "x": x})


def gan_lai(d, loai: str, m: int, giong: int, cach_gan=GTL.THEO_LOAI_BIEN) -> dict:
    """Phần Python của phép gán (không cần R), kết quả trên thang log OR."""
    d, bien_gia = RSA.mo_rong_bien_gia(d, ["x"]) if loai == DA_DANH else (d, {})
    return RSA._mi_tu_lap(d, "y", ["z", "x"], "binary", False, bien_gia, None, m, None, giong, cach_gan=cach_gan)


# ───────────────────────────── ước lượng của mô hình gán ─────────────────────────────
@pytest.mark.parametrize("so_muc", [2, 4])
def test_he_so_trung_statsmodels(so_muc):
    """Newton tự viết ra đúng hệ số của statsmodels (hai mức: Logit; bốn mức: MNLogit)."""
    rng = np.random.default_rng(1)
    X = GTL.thiet_ke(rng.normal(size=(600, 3)))
    eta = np.column_stack([np.zeros(600), X @ rng.normal(0, 0.6, (4, so_muc - 1))])
    p = np.exp(eta) / np.exp(eta).sum(axis=1, keepdims=True)
    z = (rng.random(600)[:, None] > p.cumsum(axis=1)[:, :-1]).sum(axis=1)
    mau = sm.Logit(z, X) if so_muc == 2 else sm.MNLogit(z, X)
    dung = np.asarray(mau.fit(disp=False, method="newton", maxiter=100).params).reshape(4, so_muc - 1)
    assert GTL.khop(X, z, so_muc) == pytest.approx(dung, abs=1e-7)


def test_trong_so_cua_nguoi_bang_hai_la_dem_nguoi_do_hai_lan():
    rng = np.random.default_rng(2)
    X, z = GTL.thiet_ke(rng.normal(size=(200, 2))), rng.integers(0, 3, 200)
    w = np.where(np.arange(200) < 50, 2.0, 1.0)
    hai_lan = np.r_[np.arange(200), np.arange(50)]
    assert GTL.khop(X, z, 3, w) == pytest.approx(GTL.khop(X[hai_lan], z[hai_lan], 3), abs=1e-7)


def test_ma_tran_du_bao_bo_cot_hang_va_cot_phu_thuoc():
    """Cột hằng và cột là tổ hợp tuyến tính của các cột trước không thêm thông tin và làm hệ số không xác định."""
    rng = np.random.default_rng(3)
    a, b = rng.normal(50, 9, 300), rng.binomial(1, 0.3, 300).astype(float)
    X = GTL.thiet_ke(np.column_stack([a, np.full(300, 7.0), b, 2 * a - 3 * b, a]))
    assert X.shape == (300, 3) and np.linalg.matrix_rank(X) == 3
    assert X[:, 1].mean() == pytest.approx(0, abs=1e-12) and X[:, 1].std(ddof=1) == pytest.approx(1)


# ───────────────────────────── mức quá ít người ─────────────────────────────
def _nhom_bi_tach(n: int = 400):
    """Không người nào ở nhóm g = 1 (20 người) mang mức cao nhất: hợp lý cực đại đẩy hệ số của nhóm đó ra vô cực."""
    rng = np.random.default_rng(4)
    g = (np.arange(n) < 20).astype(float)
    return np.column_stack([g, rng.normal(size=n)]), np.where(g == 1, 0, rng.integers(0, 2, n)), rng


def test_khong_co_nghiem_thi_noi_khong_co_nghiem():
    x, z, _ = _nhom_bi_tach()
    X = GTL.thiet_ke(x)
    assert GTL.khop(X, z, 2) is None  # một nhóm bị tách hẳn
    assert GTL.khop(X, z, 3) is None  # một mức không có ai
    co_nguoi = z.copy()
    co_nguoi[0] = 1  # đúng một người đủ để mô hình có nghiệm
    assert GTL.khop(X, co_nguoi, 2) is not None


def test_du_lieu_tang_cuong_theo_augment_cua_mice():
    """2 × số biến dự báo × số mức dòng, tổng trọng số = số biến dự báo + 1, mỗi dòng lệch nửa độ lệch chuẩn ở một
    biến."""
    rng = np.random.default_rng(5)
    X = GTL.thiet_ke(rng.normal(size=(100, 3)))
    Xt, zt, w = GTL.tang_cuong(X, 4)
    assert len(Xt) == 2 * 3 * 4 and w * len(Xt) == pytest.approx(4)
    assert set(np.unique(np.abs(Xt[:, 1:]))) == {0.0, 0.5} and (np.count_nonzero(Xt[:, 1:], axis=1) == 1).all()
    assert (np.bincount(zt) == 6).all() and (Xt[:, 0] == 1).all()


def test_nhom_bi_tach_van_gan_duoc_ca_hai_muc():
    """Xác suất của nhóm bị tách phải lớn hơn 0: gán 500 người của nhóm, 60 lần, phải gặp mức cao với tần suất nhỏ. Dùng
    nghiệm chạy ra vô cực thì cả nhóm luôn nhận mức 0."""
    x, z, rng = _nhom_bi_tach()
    them = np.column_stack([np.ones(500), rng.normal(size=500)])
    lan = [GTL.gan(np.vstack([x, them]), np.r_[z, np.zeros(500)], np.arange(400), np.arange(400, 900), rng)
           for _ in range(60)]
    assert all(t for _, t in lan) and 0.0005 < np.mean([v for v, _ in lan]) < 0.05


def test_muc_vang_trong_mau_bootstrap_khong_lam_sap():
    """Mức chỉ có hai người: khoảng 13 % mẫu bootstrap không có ai ở mức đó. Lượt gán vẫn chạy, và mức hiếm vẫn được
    gán với tần suất nhỏ thay vì biến mất."""
    rng = np.random.default_rng(6)
    y = np.r_[np.full(2, 3.0), rng.integers(1, 3, 198)]
    x, thieu = rng.normal(size=(300, 2)), np.arange(200, 300)
    lan = [GTL.gan(x, np.r_[y, np.zeros(100)], np.arange(200), thieu, rng) for _ in range(200)]
    assert 0.05 < np.mean([them for _, them in lan]) < 1
    assert 0.002 < np.mean([(v == 3).mean() for v, _ in lan]) < 0.05
    assert {float(a) for v, _ in lan for a in v} == {1.0, 2.0, 3.0}


# ───────────────────────────── tham số rút lại ở mỗi lần gán ─────────────────────────────
@pytest.mark.parametrize("muc", [(0.0, 1.0), (1.0, 2.0, 3.0)])
def test_moi_lan_gan_uoc_luong_tham_so_tren_mot_mau_bootstrap(muc):
    """100 người có số liệu, 2.000 người thiếu, không biến dự báo: tỷ lệ gán được dao động giữa các lần với phương sai
    p(1 − p)(1/100 + 1/2.000). Giữ nguyên tham số giữa các lần thì chỉ còn p(1 − p)/2.000, nhỏ hơn 21 lần, và khoảng tin
    cậy sau khi gộp hẹp giả."""
    rng = np.random.default_rng(7)
    y = np.r_[np.resize(np.array(muc), 100), np.zeros(2000)]
    ty_le = [(GTL.gan(np.zeros((2100, 0)), y, np.arange(100), np.arange(100, 2100), rng)[0] == muc[-1]).mean()
             for _ in range(300)]
    p = float((y[:100] == muc[-1]).mean())
    assert np.var(ty_le, ddof=1) == pytest.approx(p * (1 - p) * (1 / 100 + 1 / 2000), rel=0.3)
    assert np.mean(ty_le) == pytest.approx(p, abs=0.015)


# ───────────────────────────── độ phủ (bản nhẹ cho CI) ─────────────────────────────
@pytest.mark.parametrize("loai", [LOGIT, DA_DANH])
def test_do_phu_khoang_tin_cay_va_khong_chech(loai):
    """100 lần lặp, 300 người, x thiếu khoảng 30 %, m = 10. Độ phủ của khoảng tin cậy 95 % ≥ 0,88 ở từng hệ số (độ lệch
    chuẩn nhị thức 0,022) và trung bình ước lượng không lệch giá trị thật quá 3 lần sai số chuẩn của trung bình."""
    b, phu = [], []
    for lan in range(100):
        r = {x["variable"]: x for x in gan_lai(mo_phong(loai, 300, 1000 + lan), loai, 10, 3000 + lan)["results"]}
        b.append([r[k]["b"] for k in THAT[loai]])
        phu.append([np.log(r[k]["CI_95"][0]) <= v <= np.log(r[k]["CI_95"][1]) for k, v in THAT[loai].items()])
    b, that = np.array(b), np.array(list(THAT[loai].values()))
    assert (np.mean(phu, axis=0) >= 0.88).all(), np.mean(phu, axis=0)
    lech = np.abs(b.mean(axis=0) - that) / (b.std(axis=0, ddof=1) / 10)
    assert (lech < 3).all(), (b.mean(axis=0), that)


# ───────────────────────────── chọn cách gán, và không khai thì không đổi gì ─────────────────────────────
def test_chon_cach_gan_theo_loai_bien():
    """Hai giá trị quan sát được ⇒ logistic, kể cả khi khai là phân loại; phân loại từ ba mức ⇒ đa danh; số đo và biến
    đếm không khai phân loại ⇒ so khớp; biến phái sinh (tính lại) và biến đủ số liệu không có trong danh sách."""
    k = pd.DataFrame({"nhi": [0, 1, np.nan, 1], "pl2": [1, 2, 2, np.nan], "pl3": [1, 2, 3, np.nan],
                      "dem": [0, 1, 2, np.nan], "do": [1.5, 2.5, 3.5, np.nan], "ps": [1, 2, np.nan, 3],
                       "du": [1, 2, 3, 4]})
    assert GTL.cach_theo_loai(k, ["pl2", "pl3", "ps", "du"], bo_qua=["ps"]) == {
        "nhi": LOGIT, "pl2": LOGIT, "pl3": DA_DANH, "dem": GTL.SO_KHOP, "do": GTL.SO_KHOP}


def test_bo_gan_dung_dung_cach_da_khai_cho_tung_cot(monkeypatch):
    """`BoGanPMM` chỉ dùng mô hình phân loại cho cột ghi logistic hoặc đa danh; cột số đo vẫn đi đường so khớp."""
    goi = []
    monkeypatch.setattr(GTL, "gan", lambda x, y, qs, t, rng: (goi.append(x.shape[1]) or np.full(len(t), 1.0), True))
    d = mo_phong(DA_DANH, 80, 9).assign(z=lambda t: t["z"].where(np.arange(80) % 7 != 0))
    bo = RSA.BoGanPMM(d, None, ["x"], cach={"x": DA_DANH, "z": GTL.SO_KHOP}, so_vong=3)
    ra = bo.mot_bo()
    assert goi == [2, 2, 2] and bo.tang_cuong == {"x": 3}
    assert (ra.loc[d["x"].isna(), "x"] == 1).all() and ra.loc[d["z"].isna(), "z"].isin(d["z"].dropna()).all()


#: (biến, OR, khoảng tin cậy 95 %, p) đo bằng mã d77d8620, trước khi có cách gán theo loại biến
SO_CU = [("x_2", 2.844, [1.15, 7.031], 0.0236), ("x_3", 0.512, [0.198, 1.32], 0.1657),
         ("x_4", 4.1, [1.512, 11.12], 0.0056), ("z", 1.604, [1.234, 2.086], 0.0004)]


@pytest.mark.parametrize("cach_gan", [None, GTL.PMM])
def test_khong_khai_theo_loai_bien_thi_khong_doi_so_nao(monkeypatch, cach_gan):
    """Đặc tả không khai, hoặc khai pmm: ra y nguyên số của mã cũ (`SO_CU`), không gọi mô hình gán mới, không thêm khoá
    kết quả."""
    monkeypatch.setattr(GTL, "gan", lambda *a: pytest.fail("đã gọi mô hình gán theo loại biến"))
    d, bg = RSA.mo_rong_bien_gia(mo_phong(DA_DANH, 400, 11), ["x"])
    kw = {} if cach_gan is None else {"cach_gan": cach_gan}
    mi = RSA.multiple_imputation_model(d, "y", "x", ["z"], "binary", 5, None, bg, **kw)
    assert [(r["variable"], r["OR_adj"], r["CI_95"], r["p"]) for r in mi["results"]] == SO_CU
    assert mi["phuong_phap_gan"] == RSA.NGUON_PMM
    assert not {"cach_gan", "cach_gan_tung_bien", "tang_cuong", "gan_bang", "kiem_cheo_gan"} & set(mi)


# ───────────────────────────── nhận giá trị do lượt gán ngoài (mice) trả về ─────────────────────────────
def _bo_nhan():
    k = pd.DataFrame({"a": [0.1, 0.2, np.nan, 0.7, np.nan], "b": [1.0, np.nan, 2.0, 1.0, 2.0]})
    return RSA.BoGanPMM(k), k


def test_nhan_dung_gia_tri_quan_sat_duoc():
    """Số đọc qua tệp lệch bit cuối ⇒ lấy đúng giá trị quan sát; ô có số liệu giữ nguyên."""
    bo, k = _bo_nhan()
    ra = bo.cac_bo_tu({"a": [[0.1 + 1e-16, 0.7], [0.2, 0.2]], "b": [[2.0, 1.0]]}, 2)
    assert [list(x["a"]) for x in ra] == [[0.1, 0.2, 0.1, 0.7, 0.2], [0.1, 0.2, 0.7, 0.7, 0.2]]
    assert [x.loc[1, "b"] for x in ra] == [2.0, 1.0]


@pytest.mark.parametrize("gan, chu", [
    ({"a": [[0.1, 0.7], [0.3, 0.2]], "b": [[2.0, 1.0]]}, "chưa từng quan sát được ở «a»"),
    ({"a": [[0.1, 0.7], [np.nan, 0.2]], "b": [[2.0, 1.0]]}, "chưa từng quan sát được ở «a»"),
    ({"a": [[0.1, 0.7], [0.2, 0.2]]}, "thiếu ô của «b»"),
    ({"a": [[0.1, 0.7]], "b": [[2.0, 1.0]]}, "thiếu ô của «a»"),
])
def test_gia_tri_la_hoac_thieu_o_thi_bao_loi(gan, chu):
    with pytest.raises(RSA.LoiGanDaTri, match=chu):
        _bo_nhan()[0].cac_bo_tu(gan, 2)


def test_khong_co_r_thi_bao_loi_khong_lui_ve_python(monkeypatch):
    """SAP định trước lượt gán chính là mice: máy không có R thì không có Bảng 5, không âm thầm thay bằng lượt
    Python."""
    import cau_noi_r as CR

    def khong_co():
        raise CR.KhongDoDuoc("máy không có Rscript")

    monkeypatch.setattr(CR, "tim_r", khong_co)
    mi = RSA.multiple_imputation_model(mo_phong(LOGIT, 200, 12), "y", "x", ["z"], "binary", 5,
                                       cach_gan=GTL.THEO_LOAI_BIEN)
    assert "máy không có Rscript" in mi["error"] and "results" not in mi
    assert "máy không có Rscript" in RSA.format_mi_text(mi)
