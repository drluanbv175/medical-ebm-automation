"""Từng họ mô hình G6 trên đầu vào trái luật (23/12/2026): mã khác 0/1, hiệp biến gõ sai, hai biến cộng tuyến, cột hằng.

Vì sao: trên dữ liệu giả 600 người, Cox có cột biến cố mã 1/2 ra HR 2,40 thay vì 3,06 và đếm 1061 biến cố; mã 0/1/2 đếm
611 thay vì 461; `x2 = 2·x` ở mô hình tuyến tính ra hai hệ số cùng khoảng tin cậy hẹp như thật; hiệp biến gõ sai bị bỏ
khỏi mô hình — tất cả mã thoát 0, không một dòng báo. Phép thử này gọi THẲNG từng hàm mô hình, rồi chạy trọn `main()`
cho bốn họ tiêu biểu. Luật riêng lẻ ở test_dau_vao_mo_hinh_quy_tac_20261223.py. Dữ liệu giả, không PII."""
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

import dau_vao_mo_hinh as DV  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests._du_lieu_ba_nhom import tao  # noqa: E402
from tests.test_cau_noi_r_ty_le_20261122 import _khung  # noqa: E402

COV = ["x", "z"]


def _du_lieu(n: int = 180, thieu: bool = False):
    d = tao(n)
    d = d[d.nhom < 2].reset_index(drop=True)  # hai nhóm: nhóm 1 nguy cơ gấp ba
    r = np.random.default_rng(3)
    d["bo"], d["z"] = np.arange(len(d)) % (len(d) // 4), r.normal(size=len(d)).round(4)
    d["gio"] = d["bo"] % 2
    if thieu:
        d.loc[r.random(len(d)) < 0.15, "x"] = np.nan
    return d


def _mi(d, c, kc="y", loai="binary", **k):
    return RSA.multiple_imputation_model(d, kc, "nhom", c, loai, 3, **k)


#: họ mô hình ⇒ (cách gọi, cột phải mã 0/1 (None = kết cục không nhị phân), dữ liệu có thiếu)
HO = {
    "logistic": (lambda d, c: RSA.multivariate_model(d, "y", "nhom", c, "binary"), "y", False),
    "logistic_cum": (lambda d, c: RSA.multivariate_model(d, "y", "nhom", c, "binary", "cum"), "y", False),
    "tuyen_tinh": (lambda d, c: RSA.multivariate_model(d, "lt", "nhom", c, "continuous"), None, False),
    "tuyen_tinh_cum": (lambda d, c: RSA.multivariate_model(d, "lt", "nhom", c, "continuous", "cum"), None, False),
    "firth": (lambda d, c: RSA.firth_logistic_model(d, "y", "nhom", c), "y", False),
    "firth_cum": (lambda d, c: RSA.firth_bootstrap_cum_model(d, "y", "nhom", c, "cum", so_lap=200), "y", False),
    "firth_dk": (lambda d, c: RSA.firth_conditional_logit_model(d, "y", "nhom", c, "bo"), "y", False),
    "logistic_dk": (lambda d, c: RSA.conditional_logit_model(d, "y", "nhom", c, "bo"), "y", False),
    "poisson": (lambda d, c: RSA.poisson_pr_model(d, "y", "nhom", c), "y", False),
    "poisson_cum": (lambda d, c: RSA.poisson_pr_model(d, "y", "nhom", c, None, "cum"), "y", False),
    "thu_tu": (lambda d, c: RSA.ordinal_model(d, "tt", "nhom", c), None, False),
    "hc3": (lambda d, c: RSA.linear_hc3(d, "tt", "nhom", c), None, False),
    "cox": (lambda d, c: RSA.survival_model(d, "tg", "bc", "nhom", c), "bc", False),
    "cox_breslow": (lambda d, c: RSA.survival_model(d, "tg", "bc", "nhom", c, trung_thoi_diem="breslow"), "bc", False),
    "rmst": (lambda d, c: RSA.survival_model(d, "tg", "bc", "nhom", c, xu_ly_ph=True), "bc", False),
    "mi_logistic": (_mi, "y", True),
    "mi_poisson": (lambda d, c: _mi(d, c, loai="poisson_pr"), "y", True),
    "mi_tuyen_tinh": (lambda d, c: _mi(d, c, "lt", "continuous"), None, True),
    "mi_ghep": (lambda d, c: _mi(d, c, bo_ghep="bo", bien_ghep=["gio"]), "y", True),
    # 24/12/2026: nhánh Cox của gán đa trị có lời gọi kiểm mã 0/1 riêng
    "mi_cox": (lambda d, c: _mi(d, c, "bc", "cox", cox={"thoi_gian": "tg", "trung_thoi_diem": "efron"}), "bc", True),
}
NHI_PHAN = [h for h, (_g, cot, _t) in HO.items() if cot]
SONG_CON = ("cox", "cox_breslow", "rmst")


def _uoc_luong(kq: dict) -> list:
    if "adjusted" in kq:
        return [(kq[k]["HR"], *kq[k]["CI_95"]) for k in ("crude", "adjusted")]
    return [(r["variable"], *(r.get(k) for k in ("OR_adj", "PR_adj", "beta", "CI_95", "p"))) for r in kq["results"]]


def _loi(kq: dict) -> list[str]:
    return [kq[k] for k in ("error", "crude_error", "adjusted_error") if kq.get(k)]


@pytest.mark.parametrize("ho", NHI_PHAN)
def test_ma_khac_0_1_thi_dung_o_moi_ho(ho):
    goi, cot, thieu = HO[ho]
    for sua, ma in ((lambda s: s + 1, "2"), (lambda s: s.where(s.index % 5 != 0, 2), "2"),
                    (lambda s: s.map({0: "Khong", 1: "Co"}), "Co, Khong")):
        d = _du_lieu(thieu=thieu)
        d[cot] = sua(d[cot])
        with pytest.raises(DV.LoiDauVao, match=f"«{cot}» phải mã 0/1 .*dữ liệu có mã {ma} — "):
            goi(d, COV)


@pytest.mark.parametrize("ho", ["logistic", "firth", "logistic_dk", "poisson", "cox", "cox_breslow", "mi_logistic"])
def test_true_false_cho_dung_so_cua_ma_0_1(ho):
    goi, cot, thieu = HO[ho]
    d = _du_lieu(thieu=thieu)
    chuan = _uoc_luong(goi(d, COV))
    assert len(chuan) >= 2 and _uoc_luong(goi(d.assign(**{cot: d[cot].astype(bool)}), COV)) == chuan


@pytest.mark.parametrize("ho", HO)
def test_hiep_bien_go_sai_ten_thi_dung_o_moi_ho(ho):
    goi, _cot, thieu = HO[ho]
    with pytest.raises(DV.LoiDauVao, match="hiệp biến không có trong dữ liệu: zz — "):
        goi(_du_lieu(thieu=thieu), ["x", "zz"])


@pytest.mark.parametrize("ho", HO)
def test_bien_phu_thuoc_nhau_va_cot_hang_thi_loi_co_ten_khong_ra_so(ho):
    goi, _cot, thieu = HO[ho]
    for them, mau in ((lambda d: 2 * d["x"], "«moi» là tổ hợp tuyến tính của «x»"),
                      (lambda d: d["x"] + d["z"], "«moi» là tổ hợp tuyến tính của «x», «z»"),
                      (lambda d: 1 - d["nhom"], "«moi» là tổ hợp tuyến tính của «nhom»"),
                      (lambda d: 0 * d["z"] + 1, "moi")):
        d = _du_lieu(thieu=thieu)
        d["moi"] = them(d)
        kq = goi(d, [*COV, "moi"])
        assert any(mau in x for x in _loi(kq)), (mau, _loi(kq))
        assert not kq.get("results") and "adjusted" not in kq


@pytest.mark.parametrize("ho", ["logistic_dk", "firth_dk", "mi_ghep"])
def test_ghep_cap_bien_chi_lech_nhau_mot_hang_so_cua_bo_thi_dung(ho):
    """`moi` = x + hằng số riêng của từng bộ: ma trận chung đủ hạng, trong bộ thì hai biến là một."""
    goi, _cot, thieu = HO[ho]
    d = _du_lieu(thieu=thieu)
    d["moi"] = d["x"] + d["bo"] * d["bo"]
    assert any("«moi» là tổ hợp tuyến tính của «x»" in x for x in _loi(goi(d, [*COV, "moi"])))


def test_kaplan_meier_ma_1_2_thi_dung_true_false_thi_dung_so():
    d = _du_lieu()
    chuan = RSA.kaplan_meier_summary(d, "tg", "bc", "nhom")
    assert RSA.kaplan_meier_summary(d.assign(bc=d["bc"].astype(bool)), "tg", "bc", "nhom")["groups"] == chuan["groups"]
    with pytest.raises(DV.LoiDauVao, match="Kaplan–Meier — biến cố «bc» phải mã 0/1"):
        RSA.kaplan_meier_summary(d.assign(bc=d["bc"] + 1), "tg", "bc", "nhom")


def test_mo_ta_bien_co_hiem_ma_1_2_thi_dung():
    d = _du_lieu(60)
    assert "error" not in RSA.mo_ta_bien_co_hiem(d, "y", "nhom")
    with pytest.raises(DV.LoiDauVao, match="mô tả biến cố hiếm — kết cục «y» phải mã 0/1"):
        RSA.mo_ta_bien_co_hiem(d.assign(y=d["y"] + 1), "y", "nhom")


# ───────────────────────── trọn đường main() ─────────────────────────
MAIN = {
    "logistic": (["--outcome", "y", "--outcome-type", "binary", "--n-imputations", "0"], "y", "multivariate"),
    "tuyen_tinh": (["--outcome", "lt", "--outcome-type", "continuous", "--n-imputations", "0"], None, "multivariate"),
    "poisson": (["--outcome", "y", "--outcome-type", "poisson_pr", "--n-imputations", "0"], "y", "poisson_pr"),
    "cox": (["--time", "tg", "--event", "bc"], "bc", "survival"),
}


def _chay_main(tmp_path, monkeypatch, df, cov: str, *ts):
    """(mã thoát, các dòng ✗ in ra, thư mục đề tài giả)."""
    dong, ma = [], 0
    monkeypatch.setattr("builtins.print", lambda *a, **k: dong.append(" ".join(map(str, a))))
    try:
        _khung(tmp_path, monkeypatch, "DV", df, ["--group", "nhom", "--covariates", cov, *ts])
    except SystemExit as e:
        ma = e.code
    return ma, [x for x in dong if x.startswith("✗")], tmp_path / "exports" / "DV"


@pytest.mark.parametrize("ho", MAIN)
def test_main_dung_truoc_khi_ghi_ket_qua(ho, tmp_path, monkeypatch):
    ts, cot, _khoi = MAIN[ho]
    d = _du_lieu()
    kich_ban = [(d.assign(x2=2 * d["x"]), "x,z,x2", "ma trận dự báo suy biến"),
                (d, "x,zz", "hiệp biến không có trong dữ liệu: zz")]
    if cot:
        kich_ban.append((d.assign(**{cot: d[cot] + 1}), "x,z", "phải mã 0/1 (1 = có); dữ liệu có mã 2"))
    for i, (df, cov, mau) in enumerate(kich_ban):
        ma, loi, thu_muc = _chay_main(tmp_path / str(i), monkeypatch, df, cov, *ts)
        assert ma == 1 and len(loi) == 1 and loi[0].startswith("✗ DỪNG: ") and mau in loi[0]
        assert not (thu_muc / "G6_analysis_summary.json").exists()


def test_main_goi_y_nguy_co_canh_tranh_khi_bien_co_mang_ma_2(tmp_path, monkeypatch):
    d = _du_lieu()
    d["bc"] = d["bc"].where(d.index % 5 != 0, 2)
    ma, loi, _ = _chay_main(tmp_path, monkeypatch, d, "x,z", *MAIN["cox"][0])
    assert ma == 1 and 'loai_dac_thu: "canh_tranh"' in loi[0]


@pytest.mark.parametrize("ts, mau", [
    (["--outcome", "yy", "--outcome-type", "binary"], "kết cục «yy»"),
    (["--outcome", "y", "--outcome-type", "binary", "--group", "nhomm"], "biến nhóm «nhomm»")])
def test_main_ket_cuc_hay_bien_nhom_go_sai_thi_dung(ts, mau, tmp_path, monkeypatch):
    ma, loi, _ = _chay_main(tmp_path, monkeypatch, _du_lieu(), "x", *ts)
    assert ma == 1 and loi == [f"✗ DỪNG: thiếu cột trong dữ liệu — {mau}."]


@pytest.mark.parametrize("ho", MAIN)
def test_main_dau_vao_dung_luat_thi_chay_va_p_nho_in_be_hon_0_001(ho, tmp_path, monkeypatch):
    ts, _cot, khoi = MAIN[ho]
    ma, loi, thu_muc = _chay_main(tmp_path, monkeypatch, _du_lieu(600), "x,z", *ts)
    tom = json.loads((thu_muc / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    kq = tom[khoi]
    p = kq["adjusted"]["p"] if ho == "cox" else next(r["p"] for r in kq["results"] if r["variable"] == "nhom")
    chu = "\n".join(t.read_text(encoding="utf-8") for t in sorted(thu_muc.glob("G6_*.txt")))
    assert ma == 0 and loi == [] and 0 <= p < 0.001 and isinstance(p, float)  # JSON giữ số, chỉ chữ in đổi
    assert "< 0,001" in chu and " p = 0.0\n" not in chu and "p = 0.0," not in chu


def test_main_hiep_bien_hang_sau_loc_nhom_con_van_chay(tmp_path, monkeypatch):
    """Phân tích nhóm con lọc theo `gio`: biến đó hằng trong quần thể đã lọc ⇒ quy tắc có sẵn bỏ nó khỏi mô hình, không
    bị luật ma trận thiếu hạng chặn nhầm."""
    ts = [*MAIN["logistic"][0], "--loc", "gio == 1"]
    ma, loi, thu_muc = _chay_main(tmp_path, monkeypatch, _du_lieu(600), "x,gio", *ts)
    tom = json.loads((thu_muc / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert ma == 0 and loi == [] and {r["variable"] for r in tom["multivariate"]["results"]} == {"nhom", "x"}
