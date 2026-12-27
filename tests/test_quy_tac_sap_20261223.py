"""Các quy tắc thống kê SAP định trước mà bộ máy G3/G6 phải THỰC HIỆN chứ không chỉ mô tả — 23/12/2026.

Bác sĩ duyệt sáu điểm của lượt rà kế hoạch phân tích (23/12/2026). Mỗi quy tắc dưới đây trước đó chỉ là câu chữ, hoặc bộ
máy làm khác: chọn mô hình khi nhóm kết cục nhỏ, sai số theo cụm ở mọi số cụm, gán thụ động ngay trong vòng gán, số bộ
gán theo tỷ lệ thiếu, dịch giá trị gán (thiếu không ngẫu nhiên), mẫu số nhỏ chỉ báo n/N, quần thể hữu hạn ước tính, hai
kết quả cùng ngày, trạng thái «không chạy theo SAP» và so độ nhạy với phân tích gốc. Dữ liệu GIẢ, không PII. Cần bác sĩ
kiểm chứng.
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
sps = pytest.importorskip("scipy.stats")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import _so_cai_g4_thu  # noqa: E402
import bien_phai_sinh as BPS  # noqa: E402
import cau_noi_r as CNR  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import tai_chay_g6 as TC  # noqa: E402
from test_bien_phai_sinh_20261114 import _kq, _ps, _td  # noqa: E402
from test_cau_noi_r_mi_20261122 import CAN_R, _khung_main, _mi_cua  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import COT_TD, _dac_ta, _de_tai, _vao_tien_trinh  # noqa: E402
from test_quy_tac_sap_nhe_20261223 import CUM, MO_HINH, P5, P6, SAP, _df_chon, _df_cum  # noqa: E402


# ─────────────────────────── (2) sai số theo cụm ở mọi số cụm ───────────────────────────
def test_poisson_cum_dem_g_theo_ma_cung_uoc_luong_diem_ktc_rong_hon():
    """10 bác sĩ + 45 người thiếu mã: đếm 55 cụm cho khoảng tin cậy hẹp giả; đếm 10 ⇒ t(9) và hệ số 10/9."""
    from scipy import stats as st

    df, cot, _nk = P.ap_quy_tac_cum(_df_cum(10, thieu=45), "bs", CUM)
    sai = RSA.poisson_pr_model(df, "y", "pk", ["x1"], {}, cot)
    dung = RSA.poisson_pr_model(df, "y", "pk", ["x1"], {}, cot, dem_cum_co_ma=True)
    assert sai["cluster"]["so_cum"] == 55 and dung["cluster"] == {"cot": "bs", "so_cum": 10, "so_cum_phuong_sai": 55}
    for a, b in zip(sai["results"], dung["results"], strict=True):
        assert a["PR_adj"] == b["PR_adj"]
        rong_a, rong_b = (np.log(x["CI_95"][1] / x["CI_95"][0]) for x in (a, b))
        mong = np.sqrt((10 / 9) / (55 / 54)) * st.t.ppf(0.975, 9) / st.t.ppf(0.975, 54)
        assert rong_b / rong_a == pytest.approx(mong, abs=0.004)


@pytest.mark.parametrize("n_cum, thieu", [(1, 30), (0, 80)])
def test_cum_duoi_hai_bac_si_co_ma_chi_bao_pr_khong_ktc_khong_p(n_cum, thieu):
    df, cot, nk = P.ap_quy_tac_cum(_df_cum(n_cum, moi=120, thieu=thieu, gan_thieu=0.2), "bs", CUM)
    assert nk["khong_ktc"] is True and "không báo khoảng tin cậy" in P.dong_quy_tac_cum(nk)
    mv = RSA.poisson_pr_model(df, "y", "pk", ["x1"], {}, cot, dem_cum_co_ma=True)
    mi = RSA.multiple_imputation_model(df, "y", "pk", ["x1"], "poisson_pr", 5, cot, {}, dem_cum_co_ma=True)
    for b in (mv, mi):
        for r in [*b["tho"], *b["results"]]:
            assert r["CI_95"] == [None, None] and r["p"] is None and "cụm có mã" in r["khong_ktc"], r
        assert all(r["PR_adj"] > 0 for r in b["results"])
    assert "không báo KTC" in RSA.format_mi_text(mi)


def test_or_rd_tho_theo_cum_dem_g_nhu_mo_hinh():
    """Đối chiếu R bắt được 23/12/2026: 10 bác sĩ + 45 người thiếu mã, OR/RD thô dùng t(54) thay vì t(9)."""
    df, cum, _nk = P.ap_quy_tac_cum(_df_cum(10, 40, 45), "bs", CUM)
    cu, moi = (RSA.compare_primary_outcome(df, "y", "pk", "binary", cum, dem_cum_co_ma=x)["cum"] for x in (False, True))
    assert (cu["so_cum"], moi["so_cum"], moi["so_cum_phuong_sai"]) == (55, 10, 55)
    assert (cu["or_cum"], cu["risk_diff_cum"]) == (moi["or_cum"], moi["risk_diff_cum"])
    rong = [x["risk_diff_ci_95_cum"][1] - x["risk_diff_ci_95_cum"][0] for x in (cu, moi)]
    he_so = (sps.t.ppf(0.975, 9) / sps.t.ppf(0.975, 54)) * ((10 / 9) / (55 / 54)) ** 0.5
    assert rong[1] / rong[0] == pytest.approx(he_so, abs=2e-3)


@pytest.mark.parametrize("n_cum, thieu", [(1, 60), (0, 80)])
def test_or_rd_tho_duoi_hai_bac_si_co_ma_khong_ktc_khong_lui_ve_doc_lap(n_cum, thieu):
    df, cum, _nk = P.ap_quy_tac_cum(_df_cum(n_cum, 200, thieu), "bs", CUM)
    r = RSA.compare_primary_outcome(df, "y", "pk", "binary", cum, dem_cum_co_ma=True)
    c = r["cum"]
    assert c["or_cum"] and c["risk_diff_cum"] is not None and c["khong_ktc"]
    assert [c[k] for k in ("ci_95_cum", "p_cum", "risk_diff_ci_95_cum", "p_rd_cum")] == [None] * 4
    n = RSA.them_nnt(r)
    assert "nnt" not in n and "có mã" in n["nnt_ghi_chu"]  # hiệu số giả định độc lập không được thế chỗ
    for chu in ("\n".join(RSA._dong_bang2_cum(c)), "\n".join(G7._khoi_cum_g6(c, "0", "1", True))):
        assert "không báo KTC, p" in chu and "None" not in chu


# ─────────────────────────── (3) gán đa trị ───────────────────────────
@pytest.mark.parametrize("ty_le, khai, m", [(0.15, 20, 20), (0.35, 20, 35), (0.351, 20, 36)])
def test_so_bo_gan_theo_ty_le_nguoi_thieu_lam_tron_len(ty_le, khai, m, monkeypatch):
    df = _df_cum(20, moi=50)
    df.loc[df.index[: round(ty_le * 1000)], "x1"] = np.nan
    thay = []
    monkeypatch.setattr(RSA, "_mi_tu_lap", lambda *a, **k: thay.append((a, k)) or {"results": []})
    kq = RSA.multiple_imputation_model(df, "y", "pk", ["x1"], "poisson_pr", khai, None, {}, theo_ty_le_thieu=True)
    assert kq["n_imputations"] == m and kq["n_imputations_khai"] == khai and thay
    kq = RSA.multiple_imputation_model(df, "y", "pk", ["x1"], "poisson_pr", khai, None, {})
    assert kq["n_imputations"] == khai and "n_imputations_theo_thieu" not in kq


def test_dich_gia_tri_gan_chi_dich_o_thieu_dung_chieu_va_khong_ap_dung_khi_khong_thieu(monkeypatch):
    import statsmodels.formula.api as smf

    df = _df_cum(20, moi=50, gan_thieu=0.4).assign(x1=lambda d: d.x1 + 5)
    ts = ("y", "pk", ["x1"], "poisson_pr", 10, None, {})
    khung: list = []
    glm = smf.glm
    monkeypatch.setattr(smf, "glm", lambda ct, d, **k: khung.append(d.copy()) or glm(ct, d, **k))
    bo: dict = {}

    def chay(luong=None):
        khung.clear()
        ra = RSA.multiple_imputation_model(df, *ts, **({"dich_mnar": {"cot": "x1", "luong": luong}} if luong else {}))
        bo[luong] = [d.astype(float).to_numpy() for d in khung]
        return ra

    goc, kq = chay(), {d: chay(d) for d in (-2, 2)}
    assert kq[2]["dich_mnar"]["so_o_dich"] == int(df.x1.isna().sum())
    # từng ô của từng bộ: ô thiếu của x1 dịch đúng lượng, ô đo thật và mọi biến khác giữ nguyên (cùng hạt giống)
    thieu = df.x1.isna().to_numpy()
    for luong in (-2, 2):
        assert len(bo[luong]) == len(bo[None]) >= 10
        for a, b0 in zip(bo[luong], bo[None]):
            lech = a - b0
            assert np.allclose(lech[~thieu], 0) and np.allclose(np.sort(lech[thieu], axis=1).sum(axis=1), luong)
            assert (np.abs(lech[thieu]) > 1e-9).sum(axis=1).max() == 1

    def b(k):
        return next(r["b"] for r in k["results"] if r["variable"] == "x1")

    assert b(goc) > 0 and b(kq[2]) < 0.75 * b(goc) and b(kq[-2]) < 0.75 * b(goc)  # dịch ô gán làm nhạt liên quan
    san = RSA.multiple_imputation_model(df, *ts, dich_mnar={"cot": "x1", "luong": -2, "toi_thieu": 100})
    assert b(san) != b(kq[-2])  # sàn có tác dụng
    day = df.assign(x1=df.x1.fillna(5.0))
    for d, dich in ((day.assign(pk=lambda x: x.pk.where(x.index > 50)), "x1"), (df, "la")):
        kad = RSA.multiple_imputation_model(d, *ts, dich_mnar={"cot": dich, "luong": 1})
        assert kad["khong_ap_dung"] is True and "không áp dụng" in kad["reason"]


def test_gan_thu_dong_tinh_lai_trong_vong_va_la_bien_du_bao_cua_bien_khac():
    """`k` (phái sinh từ `gt`) quyết định `z`. Bản cũ chỉ tính lại `k` sau khi gán xong ⇒ `z` gán không theo `k`."""
    r = np.random.default_rng(2)
    n = 600
    gt = r.normal(7, 1.2, n)
    k = (gt >= 7).astype(float)
    z = 10 * k + r.normal(0, 0.3, n)
    khung = pd.DataFrame({"gt": gt, "k": k, "z": z})
    khung.loc[r.random(n) < 0.3, ["gt", "k"]] = np.nan
    khung.loc[r.random(n) < 0.3, "z"] = np.nan

    def tinh_lai(hien, v):
        assert v == "k"
        return (hien["gt"] >= 7).to_numpy(dtype=float)

    imp = RSA.BoGanPMM(khung, None, ["k"], rng=np.random.default_rng(1), thu_dong={"k": ["gt"]}, tinh_lai=tinh_lai)
    bo = imp.mot_bo()
    assert ((bo["gt"] >= 7) == (bo["k"] == 1)).all()  # nhất quán nội bộ ở mọi hàng
    assert "k" in imp.du_bao["z"] and "k" not in imp.du_bao["gt"]
    o = khung["z"].isna()
    assert (bo.loc[o & (bo.k == 1), "z"] > 5).mean() > 0.97 and (bo.loc[o & (bo.k == 0), "z"] < 5).mean() > 0.97


def test_uoc_luong_tho_cung_bo_gan_va_cung_nguoi_voi_uoc_luong_hieu_chinh():
    df = _df_cum(20, moi=50, gan_thieu=0.3)
    mi = RSA.multiple_imputation_model(df, "y", "pk", ["x1"], "poisson_pr", 10, None, {})
    assert mi["n_total"] == len(df) and {r["variable"] for r in mi["tho"]} == {"pk", "x1"}
    pk = next(r for r in mi["tho"] if r["variable"] == "pk")
    tho = df.groupby("pk")["y"].mean()  # pk không thiếu ở ai ⇒ PR thô là tỷ số hai tỷ lệ trên TOÀN BỘ người
    assert pk["PR"] == pytest.approx(tho[1] / tho[0], abs=2e-3)


# ─────────────────────────── lệnh thật: Python khớp R ───────────────────────────
def _tu_dien(df) -> list[list[str]]:
    return [["Variable / Field Name", "Field Type", "Field Label", "Identifier?"]] + [
        [c, "text", c, ""] for c in df.columns]


@CAN_R
@pytest.mark.parametrize("n_cum, moi, thieu", [(10, 60, 45), (1, 400, 60)])
def test_that_cum_moi_so_cum_python_khop_r(tmp_path, monkeypatch, n_cum, moi, thieu):
    df = _df_cum(n_cum, moi=moi, thieu=thieu, gan_thieu=0.25)
    d, dc = _khung_main(tmp_path, monkeypatch, "CUM-G", df, _tu_dien(df), [
        "--outcome", "y", "--group", "pk", "--covariates", "x1", "--outcome-type", "poisson_pr", "--cot-cum", "bs",
        "--quy-tac-cum", json.dumps(CUM), "--n-imputations-theo-thieu"])
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["quy_tac_cum"]["so_cum"] == n_cum and tom["quy_tac_cum"]["so_cum_phuong_sai"] == n_cum + thieu
    assert tom["multiple_imputation"]["n_imputations"] >= 20
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, [x for x in dc["dong"]
                                                                       if x["trang_thai"] != "khop"]
    assert {"x1", "pk"} <= set(_mi_cua(dc))


@CAN_R
def test_that_dich_mnar_va_bien_phu_tro_phan_loai_python_khop_r(tmp_path, monkeypatch):
    df = _df_cum(20, moi=60, gan_thieu=0.3).assign(nhom=lambda d: np.arange(len(d)) % 4)
    d, dc = _khung_main(tmp_path, monkeypatch, "MNAR", df, _tu_dien(df), [
        "--outcome", "y", "--group", "pk", "--covariates", "x1", "--outcome-type", "poisson_pr",
        "--bien-phu-tro-gan", "nhom", "--bien-phu-tro-phan-loai", "nhom",
        "--dich-mnar", json.dumps({"cot": "x1", "luong": 1.5})])
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["multiple_imputation"]["dich_mnar"]["so_o_dich"] == int(df.x1.isna().sum())
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, dc["dem"]


# ─────────────────────────── (4) mẫu số nhỏ, quần thể hữu hạn ───────────────────────────
@pytest.mark.parametrize("n, chi_dem, mo_ta", [(9, True, False), (10, False, True), (29, False, True),
                                               (30, False, False)])
def test_mau_so_nho_chi_bao_so_nguoi(n, chi_dem, mo_ta):
    df = pd.DataFrame({"y": [1.0] * 4 + [0.0] * (n - 4) + [np.nan] * 3})
    kq = RSA.ty_le_wilson_cum(df, "y", mau_so_toi_thieu=10, mau_so_mo_ta=30)
    khau = P.ty_le_khau(df.dropna(), [{"nhan": "k", "su_kien": "y == 1", "mau_so": "du == 1"},
                                      {"nhan": "ngoai", "su_kien": "y == 1", "mau_so": "tat_ca", "ap_nguong": False}],
                        lambda b: df.dropna()["y"].eq(1) if b == "y == 1" else pd.Series(True, index=df.dropna().index),
                        10, 30)
    for x in (kq, khau[0]):
        assert bool(x.get("chi_dem")) is chi_dem and bool(x.get("chi_mo_ta")) is mo_ta
        assert (x["ty_le"] is None) is chi_dem
    assert "chi_dem" not in khau[1] and khau[1]["ty_le"] == pytest.approx(4 / n)  # khâu ngoài phạm vi ngưỡng
    chu = RSA.format_ty_le_text([kq])
    assert ("4/9" in chu and "%" not in chu.split("4/9")[1]) if chi_dem else "%" in chu


# ─────────────────────────── (5) hai kết quả cùng ngày ───────────────────────────
#: hàng 1: hai kết quả cùng ngày muộn nhất (55 và 58); hàng 2: khác ngày; hàng 3: ngày muộn hơn thiếu giá trị;
#: hàng 4: cùng ngày, giá trị nhỏ nhập sau
CUNG_NGAY = {"g_1": ["55", "60", "40", "58"], "g_2": ["58", "70", "", "55"],
             "n_1": ["2026-05-02", "2026-05-03", "2026-05-01", "2026-05-02"],
             "n_2": ["2026-05-02", "2026-05-01", "2026-05-09", "2026-05-02"]}


def _kq_cung_ngay(d: Path):
    _td(d, [("g_1", "text", "", "number"), ("g_2", "text", "", "number"), ("n_1", "text", "", "date_ymd"),
            ("n_2", "text", "", "date_ymd")])
    ct = "gt_moi_nhat([g_1, g_2], [n_1, n_2]"
    _ps(d, [("nho", ct + ', trung_ngay="nho_nhat")'), ("lon", ct + ', trung_ngay="lon_nhat")'), ("cu", ct + ")")])
    p = d / "k.csv"
    pd.DataFrame(CUNG_NGAY).to_csv(p, index=False)
    return p, *_kq(d)


MONG = {"nho": [55, 60, 40, 55], "lon": [58, 60, 40, 58], "cu": [58, 60, 40, 55]}


def test_hai_ket_qua_cung_ngay_lay_theo_sap_khong_theo_thu_tu_nhap(tmp_path):
    p, kq, dm = _kq_cung_ngay(tmp_path)
    assert not kq.loi, kq.loi
    py = BPS.tinh_df(BPS._doc_csv_chu(p), kq, dm, None)
    assert {c: py[c].tolist() for c in MONG} == MONG
    ma = BPS.cu_phap_spss(kq, None, ten_spss=None, ngay=dm.ngay)[0]
    dieu_kien = [x.strip() for x in ma.splitlines() if x.strip().startswith("DO IF (SYSMIS(") and " >" in x]
    assert sum(" < " in x and " OR (" in x for x in dieu_kien) == 2 and sum(">= " in x for x in dieu_kien) == 2
    with pytest.raises(BPS.LoiCongThuc, match="trung_ngay"):
        BPS.phan_tich('gt_moi_nhat([g_1, g_2], [n_1, n_2], trung_ngay="bat_ky")')


@pytest.mark.skipif(not CNR.ung_vien_rscript(), reason="máy không có Rscript")
def test_that_hai_ket_qua_cung_ngay_python_khop_r(tmp_path):
    p, kq, dm = _kq_cung_ngay(tmp_path)
    rk = BPS.chay_r(kq, list(MONG), p, dm, tmp_path)
    assert {c: [float(x) for x in rk[c]] for c in MONG} == MONG


# ─────────────────────────── (6) đặc tả phải khớp câu chữ SAP ───────────────────────────
# ── trình bày biến liên tục theo độ lệch, không theo kiểm định chuẩn ──
def test_gan_chuan_theo_do_lech_khac_kiem_dinh_chuan():
    """400 người, phân phối lệch nhẹ: kiểm định chuẩn bác bỏ, độ lệch dưới 1 ⇒ SAP cho trình bày trung bình ± SD."""
    v = pd.Series(np.random.default_rng(3).gamma(8, 1, 400))
    g1 = P.do_lech(v)
    assert 0.3 < g1 < 1 and abs(g1 - sps.skew(v, bias=False)) < 1e-12
    assert RSA.gan_chuan(v) is False and RSA.gan_chuan(v, 1.0) is True and RSA.gan_chuan(v, g1) is False
    assert RSA.gan_chuan(-v, 1.0) is True and RSA.gan_chuan(-v, abs(g1) / 2) is False  # trị tuyệt đối
    lech = pd.Series(np.random.default_rng(3).exponential(1, 400))
    assert RSA.gan_chuan(lech, 1.0) is False
    assert P.do_lech(pd.Series([1.0, 2.0])) is None and P.do_lech(pd.Series([3.0] * 9)) is None
    assert RSA.gan_chuan(pd.Series([3.0] * 9), 1.0) is False


def test_bang_1_doi_cach_trinh_bay_theo_nguong_do_lech():
    df = pd.DataFrame({"v": np.random.default_rng(3).gamma(8, 1, 400), "n": "mọi người"})
    o = {k: RSA.table1_descriptive(df, "n", ["v"], nguong_do_lech=k)["rows"][0]["grp_mọi người"] for k in (None, 1.0)}
    assert "±" in o[1.0] and "[" in o[None] and "±" not in o[None]


def test_so_sanh_hai_nhom_ghi_do_lech_de_chon_cach_trinh_bay():
    x = P._mo_ta_lien_tuc(pd.Series([1, 2, 3, 10, None]))
    assert x["do_lech"] == pytest.approx(sps.skew([1, 2, 3, 10], bias=False)) and x["n"] == 4


# ─────────────────────────── (8) chạy trọn một đề tài giả: G6 → cổng → tái chạy → bản thảo ───────────────────────────
QM = {"nguong": 10, "buoc": [{"thay": {"k3": "k2"}}, {"bo": ["sc"]}], "san_it_hon": 60, "thieu_toi_da": 0.5,
      "muc_it_nguoi": 10, "xet_muc": ["k3"], "chon_tren": "du == 1", "giu_trong_mo_hinh_gan": True}
KHAU = {"loai_bo_sung": "ty_le_khau", "cau_hinh": {
    "khau": [{"nhan": "trong nhóm nhỏ", "su_kien": "y == 1", "mau_so": "it == 1"},
             {"nhan": "toàn bộ", "su_kien": "y == 1", "mau_so": "du == 1"}],
    "mau_so_toi_thieu": 10, "mau_so_mo_ta": 30}}


def _phan_tich() -> list[dict]:
    mh = {**MO_HINH, "n_imputations": 5, "n_imputations_theo_thieu": False, "loc": "du == 1"}
    mh = {k: v for k, v in mh.items() if v is not False}

    def mot(pid, vai, muc, ts, **them):
        return {"id": pid, "vai": vai, "sap_muc": muc, "mo_ta": pid, "tham_so": ts, **them}

    return [mot("chinh", "chinh", "§4", {"ty_le": ["y"], "mau_so_toi_thieu": 10, "mau_so_mo_ta": 30}),
            mot("khau", "phu", "§3", KHAU),
            mot("mh", "phu", "§5", {**mh, "quy_tac_epv": QM}),
            mot("dn1", "do_nhay", "§9", {"ty_le": ["y"], "loc": "it == 1", "mau_so_toi_thieu": 10}, so_voi="chinh",
                sap_neo="ĐN1"),
            mot("dn2", "do_nhay", "§9", {**mh, "quy_tac_epv": {**QM, "bo_sau_chon": ["sc"]}}, so_voi="mh",
                sap_neo="ĐN2"),
            mot("dn3", "do_nhay", "§9", {**mh, "quy_tac_epv": QM, "dich_mnar": {"cot": "sc", "luong": 2}}, so_voi="mh",
                sap_neo="ĐN3")]


P5_TRON = P5 + """
- Chạy mô hình khi nhóm kết cục ít người hơn có từ 60 người. Với EPV < 10 thì bớt dần tham số.
- Biến thiếu trên 50% không vào mô hình. Mức có dưới 10 người được gộp.
- Mẫu số dưới 10 người thì chỉ báo n/N; từ 10 đến dưới 30 người thì chỉ diễn giải mô tả."""


def _de_tai_tron(goc: Path, so_kc: int) -> Path:
    d = _de_tai(goc)
    df = _df_chon(it=so_kc).drop(columns=["g", "np"])
    r = np.random.default_rng(5)
    df["pk"], df["bs"] = np.arange(400) % 2, [f"BS{i % 12:02d}" for i in range(400)]
    df["it"] = (np.arange(400) % 50 == 0).astype(int)  # 8 người
    df.loc[r.random(400) < 0.15, "sc"] = np.nan
    k = d / "05_clean_locked" / "k.csv"
    df.to_csv(k, index=False)
    p = d / "DATA_LOCK_manifest.json"
    man = json.loads(p.read_text(encoding="utf-8")) | {
        "sha256": hashlib.sha256(k.read_bytes()).hexdigest(), "locked_at": "2026-11-22T00:00:00+00:00"}
    p.write_text(json.dumps(man), encoding="utf-8", newline="\n")
    with open(d / "G5_REDCap_dictionary_BS.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_TD)
        w.writerows([c, "f", "text", c, "", "", "", ""] for c in df.columns)
    (d / "G4_A5_SAP_FINAL_BS.md").write_text(
        SAP.replace(P5, P5_TRON).replace(P6, "- **Chiến lược:** gán đa trị, m = 5."), encoding="utf-8", newline="\n")
    _so_cai_g4_thu.ghi(d)
    _dac_ta(d, _phan_tich())
    return d


def _chay_tron(goc: Path, monkeypatch, so_kc: int) -> tuple[Path, dict]:
    d = _de_tai_tron(goc, so_kc)
    k = CS.kiem_dac_ta(d, CS.doc_dac_ta(d))
    assert k["loi"] == [], k["loi"]
    _vao_tien_trinh(monkeypatch, goc, d)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ma = CS.main(["chay", "--study", "BS", "--khong-ve"])
    cm = json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))
    assert ma == 0, out.getvalue()[-3000:]
    return d, {x["id"]: x for x in cm["phan_tich"]}


def _13(d: Path) -> dict:
    ket: list[dict] = []
    G6Q._cham_chay_tron_sap(d, lambda ma, dat, ct, chan=False: ket.append({"id": ma, "pass": dat, "ct": ct}),
                            "READY_FOR_STATISTICIAN_REVIEW", co_ket_qua=True)
    return next(x for x in ket if x["id"] == "G6-AUTO-13")


def test_tron_du_nguoi_thi_chay_het_va_do_nhay_duoc_so_voi_goc(tmp_path, monkeypatch):
    d, x = _chay_tron(tmp_path, monkeypatch, 130)
    assert {k: v["trang_thai"] for k, v in x.items()} == dict.fromkeys(x, "DA_CHAY")
    khau = json.loads((d / "G6_khau_analysis_summary.json").read_text(encoding="utf-8"))["bo_sung"]["khau"]
    assert khau[0]["chi_dem"] is True and khau[0]["N"] == 8 and khau[1]["ty_le"] == 130 / 400
    sv = x["dn1"]["so_voi_goc"]  # 8 người ⇒ chỉ n/N: chính SAP định thế, không phải việc chờ thống kê viên
    assert sv["id"] == "chinh" and sv["theo_sap"] is True and "độ nhạy này có" in sv["khong_so_duoc"]
    assert {h["ten"] for h in x["dn3"]["so_voi_goc"]["hang"]} >= {"pk", "sc"}
    assert "sc" in x["dn2"]["so_voi_goc"]["chi_mot_ben"]
    dn2 = json.loads((d / "G6_dn2_analysis_summary.json").read_text(encoding="utf-8"))
    assert dn2["dac_ta_phan_tich"]["bien_phu_tro_gan"] == ["sc"] and "sc" not in dn2["dac_ta_phan_tich"]["covariates"]
    md = (d / CS.TEP_KQ_MD).read_text(encoding="utf-8")
    assert "## Độ nhạy so với phân tích gốc (SAP §9)" in md and "chỉ báo n/N" in md
    assert "## Không chạy theo SAP" not in md and _13(d)["pass"] is True


def test_tron_thieu_nguoi_thi_khong_chay_theo_sap_qua_cong_tai_chay_va_ban_thao(tmp_path, monkeypatch):
    d, x = _chay_tron(tmp_path, monkeypatch, 59)
    assert [i for i, v in x.items() if v["trang_thai"] == CS.KHONG_CHAY_THEO_SAP] == ["mh", "dn2", "dn3"]
    assert x["mh"]["ma_khong_chay"] == "khong_du_nguoi" and "dưới mức 60" in x["mh"]["ly_do"]
    md = (d / CS.TEP_KQ_MD).read_text(encoding="utf-8")
    assert "## Không chạy theo SAP (điều kiện định trước)" in md
    m = _13(d)
    assert m["pass"] is True and "3 phân tích không chạy theo điều kiện SAP định trước: mh, dn2, dn3" in m["ct"], m
    # bản thảo nói không chạy vì điều kiện SAP, không để ô chờ người
    chu = "\n".join(G7.dung_ket_cuc_phu_g6(d) or [])
    assert "không chạy, theo điều kiện SAP định trước" in chu and "dưới mức 60" in chu
    # tái chạy trên bản sao: cùng quyết định, cùng lý do ⇒ khớp; lý do đổi ⇒ lệch
    ban_sao = tmp_path / "ban_sao"
    shutil.copytree(d, ban_sao)
    goc = json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))
    ket = {k["id"]: k for k in TC.doi_chieu_luot(d, ban_sao, goc, goc)["phan_tich"]}
    assert ket["mh"]["trang_thai"] == "KHOP" and ket["mh"]["tom_tat"]["sha256"]
    moi = json.loads(json.dumps(goc, ensure_ascii=False).replace("59 người, dưới mức 60", "58 người, dưới mức 60"))
    ket = {k["id"]: k for k in TC.doi_chieu_luot(d, ban_sao, goc, moi)["phan_tich"]}
    assert ket["mh"]["trang_thai"] == "LECH" and ket["mh"]["lech"][0]["duong_dan"] == "ly_do"


def test_khong_chay_ma_khong_co_can_cu_thi_cong_khong_nhan(tmp_path, monkeypatch):
    """Bộ máy (hay người sửa tệp) không tự miễn cho mình một phân tích: phải có quy tắc trong đặc tả, đúng vai, và tóm
    tắt của lượt ghi cùng lý do."""
    d, x = _chay_tron(tmp_path, monkeypatch, 59)
    pt = {p["id"]: p for p in _phan_tich()}
    assert CS.khong_chay_co_can_cu(d, pt["mh"], x["mh"]) is None
    assert CS.khong_chay_co_can_cu(d, {**pt["mh"], "vai": "chinh"}, x["mh"]) == "phân tích chính"
    assert "không có quy tắc" in CS.khong_chay_co_can_cu(d, pt["khau"], x["mh"])
    assert "thiếu mã" in CS.khong_chay_co_can_cu(d, pt["mh"], {**x["mh"], "ma_khong_chay": "la"})
    assert "không ghi cùng lý do" in CS.khong_chay_co_can_cu(d, pt["mh"], {**x["mh"], "ly_do": "khác"})
    p = d / CS.TEP_KQ_JSON
    cm = json.loads(p.read_text(encoding="utf-8"))
    next(v for v in cm["phan_tich"] if v["id"] == "mh")["ly_do"] = "tôi không muốn chạy"
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m = _13(d)
    assert m["pass"] is False and "không đủ căn cứ" in m["ct"] and "mh" in m["ct"]


def test_phan_tich_chinh_khong_duoc_mang_dieu_kien_khong_chay(tmp_path):
    d = _de_tai_tron(tmp_path, 130)
    ps = _phan_tich()
    ps[0]["vai"], ps[2]["vai"] = "phu", "chinh"
    assert any("phân tích CHÍNH không được mang điều kiện" in x for x in CS.kiem_dac_ta(d, _dac_ta(d, ps))["loi"])
