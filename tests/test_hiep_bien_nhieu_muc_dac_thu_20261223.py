# -*- coding: utf-8 -*-
"""Lỗi sai ÂM THẦM ở bộ máy thiết kế đặc thù của G6 (23/12/2026), dò bằng dữ liệu giả có đáp án biết trước.

Đo trước khi vá: (1) hiệp biến mã nhiều mức (nghề 1–4) không có chỗ khai phân loại ⇒ tính như số đo, nhị thức âm cho
IRR 2,41 thay 1,49, giai thừa 3,27 thay 1,0; (2) chuẩn tham chiếu mã 1/2 ⇒ AUC đảo chiều 0,23, không báo; (3) mô hình
dự báo cộng tuyến hoàn toàn ⇒ KTC trống mà C-statistic vẫn báo. Không số nào lỗi ở mức chương trình nên không cổng nào
thấy. Dữ liệu sinh ngẫu nhiên có hạt giống, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import chay_sap_g6 as CS6  # noqa: E402
import hinh_g6 as HG6  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

GIA = ("nghe_2", "nghe_3", "nghe_4")


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    """Nghề 1–4 gây nhiễu KHÔNG theo bậc mã (mức 2 tăng, mức 3 giảm); hiệu ứng nhóm thật: +1,0 (liên tục), IRR
    exp(0,4) = 1,49 (đếm)."""
    rng = np.random.default_rng(23122026)
    n = 900
    nghe = rng.integers(1, 5, n)
    hn = np.select([nghe == 2, nghe == 3], [1.5, -1.5], 0.0)
    g = (rng.random(n) < 1 / (1 + np.exp(-hn))).astype(int)
    x1 = rng.normal(0, 1, n)
    y = 5 + 1.0 * g + 2.0 * hn + 0.5 * x1 + rng.normal(0, 1, n)
    yb = (rng.random(n) < 1 / (1 + np.exp(-(-0.5 + 0.7 * g + 0.8 * hn)))).astype(int)
    dem = rng.poisson(rng.gamma(2.0, np.exp(0.2 + 0.4 * g + 0.4 * hn) / 2.0))
    return pd.DataFrame({"g": g, "b": rng.integers(0, 2, n), "nghe": nghe, "x1": x1, "x2": 2 * x1 + 3, "y": y,
                         "yb": yb, "yb12": 2 - yb, "dem": dem})


@pytest.fixture
def de_tai(tmp_path, monkeypatch, df):
    """Đề tài giả đã khoá G4, G5; từ điển khai `nghe` 4 lựa chọn, `g` 2 lựa chọn."""
    import cau_noi_spss as S

    d = tmp_path / "dt"
    d.mkdir()
    (d / "_bo-bien-rieng.csv").write_text(
        '"Variable / Field Name","Field Type","Choices, Calculations, OR Slider Labels"\n'
        '"nghe","radio","1, Nông dân | 2, Công nhân | 3, Hưu trí | 4, Khác"\n"g","radio","0, Không | 1, Có"\n',
        encoding="utf-8", newline="\n")
    df.to_csv(tmp_path / "khoa.csv", index=False, lineterminator="\n")
    monkeypatch.setattr(P, "_g4_da_khoa", lambda study: None)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: d)
    monkeypatch.setattr(P, "bang1_dac_thu", lambda *a, **k: None)
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (
        (df.query(loc) if loc else df).copy(), tmp_path / "khoa.csv", {}))
    monkeypatch.setattr(S, "tim_du_lieu_khoa", lambda study: (tmp_path / "khoa.csv", {"sha256": "ab" * 32}))
    return d


def _tom(d: Path) -> dict:
    return json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))


NB = {"outcome": "dem", "nhom": "g", "covariates": ["nghe", "x1"]}
GT = {"outcome": "y", "yeu_to_a": "g", "yeu_to_b": "b", "covariates": ["nghe", "x1"]}


# ───────────────────────── hiệp biến phân loại ─────────────────────────
def test_moi_loai_co_hiep_bien_deu_nhan_khai_phan_loai():
    co = {x for x in P.LOAI if "covariates" in (*P.LOAI[x], *P.LOAI_TUY_CHON.get(x, ()))}
    assert co == set(P.LOAI_CO_HIEP_BIEN) and {"du_bao", "canh_tranh", "diem_xu_huong", "nhi_thuc_am", "ca_thuan_tap",
                                              "sinh_thai", "di_truyen", "giai_thua"} <= co
    for x in P.LOAI:
        assert ("hiep_bien_phan_loai" in P.LOAI_TUY_CHON.get(x, ())) == (x in co), x
    assert "hiep_bien_phan_loai" in P.THAM_SO_KHONG_PHAI_COT  # không bị đọc như tên một cột
    assert CS6.THAM_SO["hiep_bien_phan_loai"] == ("--hiep-bien-phan-loai", "ds")


@pytest.mark.parametrize("loai, ts, khoa_cov", [("nhi_thuc_am", NB, "covariates"), ("giai_thua", GT, "hiep_bien")])
def test_chay_mo_bien_gia_dung_nhu_tu_ma_hoa_tay(de_tai, df, loai, ts, khoa_cov):
    """Kết quả khi khai phân loại TRÙNG kết quả tự mã hoá biến giả, và khác hẳn khi tính mã như số."""
    tay = df.assign(**{t: (df.nghe == int(t[-1])).astype(int) for t in GIA}).to_dict("records")
    dung = P.cac_so_doi_chieu(loai, P.tinh(loai, tay, {**ts, "covariates": [*GIA, "x1"]}))
    sai = P.cac_so_doi_chieu(loai, P.tinh(loai, tay, ts))
    assert P.chay("X", "G6", loai, {**ts, "hiep_bien_phan_loai": ["nghe"]}, False) == 0
    tom = _tom(de_tai)
    ra = P.cac_so_doi_chieu(loai, tom["dac_thu"])
    assert ra.keys() == dung.keys() and all(math.isclose(ra[k], dung[k], rel_tol=1e-9, abs_tol=1e-12) for k in dung)
    assert ra.keys() != sai.keys()
    # tên cột so với đặc tả SAP ở G7 và cổng G6 là tên GỐC; tên biến giả ở khoá riêng
    assert tom["dac_thu"]["cot"][khoa_cov] == ["nghe", "x1"]
    assert tom["dac_thu"]["cot"]["hiep_bien_mo_hinh"] == [*GIA, "x1"]
    bang = tom["dac_ta_phan_tich"]["hiep_bien_phan_loai"]["nghe"]
    assert str(bang["tham_chieu"]) == "1" and list(bang["ten"]) == list(GIA)
    assert tom["dac_ta_phan_tich"]["covariates"] == ["nghe", "x1"]
    md = (de_tai / "G6_ket_qua.md").read_text(encoding="utf-8")
    assert "nghe (nghe_2, nghe_3, nghe_4; tham chiếu mã 1)" in md and "⚠️" not in md
    assert "hiep_bien_nhieu_muc_tinh_nhu_so" not in tom["dac_thu"]


def test_gan_dap_an_that_khi_khai_phan_loai(df):
    """Đáp án biết trước: IRR 1,49. Tính nghề như số đo lệch ra ngoài; khai phân loại thì KTC 95% chứa đáp án."""
    hang = df.to_dict("records")
    mh, ts, _goc, _bang, _bo = P.mo_hiep_bien(hang, {**NB, "hiep_bien_phan_loai": ["nghe"]})
    dung, sai = (P.tinh("nhi_thuc_am", h, t)["irr"] for h, t in ((mh, ts), (hang, NB)))
    lo, hi = dung["ci_95"]
    assert lo < math.exp(0.4) < hi and sai["ci_95"][0] > math.exp(0.4), (dung, sai)


def test_khong_khai_thi_neu_ra_khong_doi_mo_hinh(de_tai, df, capsys):
    """Thang thứ bậc dùng làm điểm số là quyền của SAP ⇒ máy giữ mô hình, nhưng nêu ở màn hình, tóm tắt và báo cáo."""
    assert P.chay("X", "G6", "nhi_thuc_am", dict(NB), False) == 0
    tom = _tom(de_tai)
    assert tom["dac_thu"]["hiep_bien_nhieu_muc_tinh_nhu_so"] == [{"bien": "nghe", "so_muc": 4}]  # x1 liên tục: không
    assert "nghe (4 mức)" in capsys.readouterr().out
    assert "⚠️ Hiệp biến nhiều mức đang tính như số đo" in (de_tai / "G6_ket_qua.md").read_text(encoding="utf-8")
    thang = P.cac_so_doi_chieu("nhi_thuc_am", P.tinh("nhi_thuc_am", df.to_dict("records"), NB))
    assert P.cac_so_doi_chieu("nhi_thuc_am", tom["dac_thu"]) == pytest.approx(thang)


def test_mo_hiep_bien_bo_bien_hang_sau_loc_va_tu_choi_khai_ngoai(df):
    hang = df[df.nghe == 2].to_dict("records")
    ts = {**NB, "loc": "nghe == 2", "hiep_bien_phan_loai": ["nghe"]}
    mh, ts_mh, goc, bang, bo = P.mo_hiep_bien(hang, ts)
    assert bo == ["nghe"] and bang == {} and ts_mh["covariates"] == goc["covariates"] == ["x1"] and mh is hang
    with pytest.raises(P.TuChoi, match="phải nằm trong covariates: b"):
        P.mo_hiep_bien(hang, {**NB, "hiep_bien_phan_loai": ["b"]})
    assert ts["covariates"] == ["nghe", "x1"]  # không sửa đặc tả của người gọi


def test_nhom_con_mot_muc_chay_tron_khong_dung(de_tai):
    assert P.chay("X", "G6", "nhi_thuc_am", {**NB, "loc": "nghe == 2", "hiep_bien_phan_loai": ["nghe"]}, False) == 0
    tom = _tom(de_tai)
    assert tom["hiep_bien_hang_sau_loc"] == ["nghe"] and "hiep_bien_phan_loai" not in tom["dac_ta_phan_tich"]


def test_nhom_con_ca_thuan_tap_mo_hinh_nhan_n_cua_nhom_con(de_tai, monkeypatch):
    """Tỷ lệ chọn tính từ N của NHÓM CON; đưa N chung vào bộ máy thì trọng số Barlow sai."""
    nhan = {}

    def _tinh(loai, hang, ts, *a, **k):
        nhan.update(ts=ts, n=len(hang))
        raise P.TuChoi("đủ để kiểm")

    monkeypatch.setattr(P, "tinh", _tinh)
    ts = {"thoi_gian": "y", "bien_co": "yb", "tieu_thuan_tap": "b", "nhom": "g", "n_thuan_tap": 9000,
          "loc": "nghe == 2", "covariates": ["nghe", "x1"], "hiep_bien_phan_loai": ["nghe"]}
    with pytest.raises(P.TuChoi, match="đủ để kiểm"):
        P.chay("X", "G6", "ca_thuan_tap", ts, False)
    assert nhan["ts"]["n_thuan_tap_chung"] == 9000 and nhan["ts"]["n_thuan_tap"] < 4000
    assert nhan["ts"]["covariates"] == ["x1"]


def test_kiem_cheo_nhan_dung_du_lieu_va_ten_cua_mo_hinh(de_tai, monkeypatch):
    """R/SPSS phải tính CÙNG mô hình: nhận biến giả, không nhận cột mã gốc."""
    nhan = {}
    monkeypatch.setattr(P, "kiem_cheo", lambda loai, ts, hang, *a, **k: nhan.update(ts=ts, cot=set(hang[0])) or {
        "trang_thai": "KHOP", "phan_mem": {}})
    assert P.chay("X", "G6", "nhi_thuc_am", {**NB, "hiep_bien_phan_loai": ["nghe"]}, True) == 0
    assert nhan["ts"]["covariates"] == [*GIA, "x1"] and set(GIA) <= nhan["cot"]
    assert "hiep_bien_phan_loai" not in nhan["ts"]


def test_dong_lenh_chuyen_tham_so_va_tu_choi_loai_khong_co_hiep_bien(monkeypatch, capsys):
    nhan = {}
    monkeypatch.setattr(P, "chay", lambda study, gate, loai, ts, kc, *a, **k: nhan.update(ts) or 0)
    goi = ["--study", "X", "--loai", "nhi_thuc_am", "--outcome", "dem", "--nhom", "g", "--covariates", "nghe,x1",
           "--hiep-bien-phan-loai", "nghe"]
    assert P.main(goi) == 0 and nhan["hiep_bien_phan_loai"] == ["nghe"] and nhan["covariates"] == ["nghe", "x1"]
    assert P.main(["--study", "X", "--loai", "dinh_tinh", "--chu-de", "y", "--hiep-bien-phan-loai", "nghe"]) == 2
    assert "không có hiệp biến" in capsys.readouterr().out


# ───────────────────────── mã 0/1 và cộng tuyến ─────────────────────────
def test_ma_01_nhan_so_va_chuoi_tu_choi_ma_khac():
    assert P.ma_01([0, 1.0, "1", "0.0", True], "y", "vai") == [0, 1, 1, 0, 1]
    for la, ma in (([1, 2], "2"), ([0, 1, "co"], "co"), ([0, 0.5], "0.5")):
        with pytest.raises(P.TuChoi, match=f"dữ liệu có mã {ma}"):
            P.ma_01(la, "y", "vai")


def test_chan_doan_chuan_tham_chieu_ma_1_2_bi_tu_choi(df):
    hang = df.to_dict("records")
    assert P.chan_doan(hang, "yb", "y", 5.0)["auc"]["auc"] > 0.6
    with pytest.raises(P.TuChoi, match="yb12"):
        P.chan_doan(hang, "yb12", "y", 5.0)


@pytest.mark.parametrize("ts, loi", [
    ({"outcome": "yb12", "covariates": ["x1"]}, "phải mã 0/1"),
    ({"outcome": "yb", "covariates": ["x1", "x2"]}, "suy biến"),
    ({"outcome": "mot", "covariates": ["x1"]}, "chỉ có một giá trị"),
    ({"outcome": "yb", "covariates": ["x1", "lap"]}, "không hội tụ"),
])
def test_du_bao_tu_choi_thay_vi_bao_so_hong(df, ts, loi):
    """`lap` tách hoàn toàn kết cục; trước đây cả bốn đều trả số (hoặc lỗi không đọc được)."""
    hang = df.assign(mot=1, lap=df.yb * 2 - 1).to_dict("records")
    with pytest.raises(P.TuChoi, match=loi):
        P.du_bao(hang, ts["outcome"], ts["covariates"])


@pytest.mark.parametrize("hong", ["khong_hoi_tu", "ktc_vo_han", "dong_qua_lon"])
def test_du_bao_mo_hinh_khop_xong_ma_hong_thi_tu_choi(df, monkeypatch, hong):
    """Tách hoàn toàn trên Linux ném lỗi ma trận suy biến ngay trong `fit`, trên macOS thì khớp xong với hệ số khổng lồ
    (CI 767, 23/12/2026) ⇒ phép thử bằng dữ liệu không chạm được chốt sau bước khớp trên mọi máy. Nay giả kết quả."""
    import statsmodels.api as sm

    b = np.array([0.1, 40.0 if hong == "dong_qua_lon" else 0.2])
    kq = SimpleNamespace(
        params=b, pvalues=np.array([0.5, 0.5]), mle_retvals={"converged": hong != "khong_hoi_tu"},
        predict=lambda X: 1 / (1 + np.exp(-(X @ b))),
        conf_int=lambda: np.column_stack([b - 1, b + (np.inf if hong == "ktc_vo_han" else 1)]))
    monkeypatch.setattr(sm, "Logit", lambda y, X: SimpleNamespace(fit=lambda **k: kq))
    with pytest.raises(P.TuChoi, match="không hội tụ"):
        P.du_bao(df.to_dict("records"), "yb", ["x1"])


def test_du_bao_hop_le_khong_bi_tu_choi(df):
    kq = P.du_bao(df.to_dict("records"), "yb", ["g", "x1"])
    assert all(math.isfinite(x) for h in kq["he_so"] for x in (h["or"], *h["ci_95"]))


# ───────────────────────── hình dùng cùng mô hình với G6 ─────────────────────────
def test_hinh_du_bao_dung_bien_gia_nhu_g6(df, tmp_path, monkeypatch):
    import bieu_do_chan_doan as CD

    ma_tran = []
    that = CD._hoi_quy_logistic
    monkeypatch.setattr(CD, "_hoi_quy_logistic", lambda X, y, **k: ma_tran.append(X.copy()) or that(X, y, **k))
    ts = {"loai_dac_thu": "du_bao", "outcome": "yb", "covariates": ["nghe", "x1"], "hiep_bien_phan_loai": ["nghe"]}
    ra = HG6.hinh_cua_phan_tich("X", {"id": "MT1", "vai": "chinh", "tham_so": ts}, tmp_path,
                                lambda s, cot, loc: df[list(dict.fromkeys(cot))])
    assert ra and ma_tran[0].shape == (len(df), 5)  # hằng số + 3 biến giả + x1; tính nhu số thì chỉ 3 cột
    assert np.allclose(ma_tran[0][:, 1:4].sum(axis=0), [(df.nghe == k).sum() for k in (2, 3, 4)])


@pytest.mark.parametrize("ts", [
    {"loai_dac_thu": "du_bao", "outcome": "yb12", "covariates": ["x1"]},
    {"loai_dac_thu": "chan_doan", "tham_chieu": "yb12", "chi_so": "y", "nguong": 5.0},
])
def test_hinh_khong_ve_tu_ket_cuc_ma_1_2(df, tmp_path, ts):
    with pytest.raises(P.TuChoi, match="yb12"):
        HG6.hinh_cua_phan_tich("X", {"id": "MT1", "vai": "chinh", "tham_so": ts}, tmp_path,
                               lambda s, cot, loc: df[list(dict.fromkeys(cot))])


# ───────────────────────── R thật ─────────────────────────
def _co_r_mass() -> bool:
    import subprocess

    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "stopifnot(requireNamespace('MASS', quietly = TRUE))"],
                              capture_output=True, timeout=60, check=False).returncode == 0
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r_mass(), reason="máy không có R + MASS")
def test_r_that_khop_mo_hinh_co_bien_gia(de_tai):
    assert P.chay("X", "G6", "nhi_thuc_am", {**NB, "hiep_bien_phan_loai": ["nghe"]}, True) == 0
    kc = json.loads((de_tai / "G6_kiem_cheo.json").read_text(encoding="utf-8"))
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
