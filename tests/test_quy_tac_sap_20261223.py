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
import re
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
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import tai_chay_g6 as TC  # noqa: E402
from test_bien_phai_sinh_20261114 import _kq, _ps, _td  # noqa: E402
from test_cau_noi_r_mi_20261122 import CAN_R, _khung_main, _mi_cua  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import COT_TD, _dac_ta, _de_tai, _vao_tien_trinh  # noqa: E402

CUM = {"kieu": "luon_theo_cum", "thieu_ma": "cum_mot_nguoi", "g_toi_thieu_dien_giai": 10, "ty_le_lon_nhat": 0.5,
       "bien_gan_cum": ["pk"]}


# ─────────────────────────── (1) chọn mô hình: bốn điều kiện định trước ───────────────────────────
def _df_chon(n: int = 400, it: int = 100) -> "pd.DataFrame":
    """400 người, 100 người có kết cục; `k3` ba mức, `k2` là bản gộp hai mức; `sc` là biến liên tục."""
    r = np.random.default_rng(7)
    y = np.r_[np.ones(it), np.zeros(n - it)].astype(int)
    k3 = np.tile([1, 2, 3], n)[:n]
    return pd.DataFrame({"y": y, "g": r.integers(0, 2, n), "k3": k3, "k2": np.where(k3 == 3, 2, k3),
                         "np": np.tile([0, 1], n)[:n], "sc": r.normal(0, 1, n), "du": 1})


TS = {"outcome": "y", "group": "g", "covariates": ["k3", "np", "sc"], "hiep_bien_phan_loai": ["k3"],
      "n_imputations": 20}
Q = {"nguong": 10, "buoc": [{"thay": {"k3": "k2"}}, {"bo": ["sc"]}], "san_it_hon": 60, "thieu_toi_da": 0.5,
     "muc_it_nguoi": 10, "xet_muc": ["k3", "np"]}


@pytest.mark.parametrize("it, chay", [(60, True), (59, False), (341, False)])
def test_a_san_nguoi_o_nhom_it_hon_xet_ca_hai_phia(it, chay):
    """Nhóm ÍT NGƯỜI HƠN, dù là nhóm có hay không có kết cục: 59 người ⇒ không chạy, 60 ⇒ chạy; 341/400 ⇒ còn 59."""
    _ts, nk = P.quy_tac_epv(_df_chon(it=it), TS, Q)
    assert ("khong_chay" not in nk) is chay and nk["dieu_kien"]["a"]["dat"] is chay
    if not chay:
        assert nk["khong_chay"]["ma"] == "khong_du_nguoi" and "59 người, dưới mức 60" in nk["khong_chay"]["ly_do"]


def test_a_xet_tren_quan_the_cua_chinh_phan_tich_con_chon_tren_toan_bo():
    day = _df_chon()
    hep = pd.concat([day[day.y == 1].head(30), day[day.y == 0]])
    ts, nk = P.quy_tac_epv(day, TS, Q, hep)
    assert nk["khong_chay"]["ma"] == "khong_du_nguoi" and nk["dieu_kien"]["a"]["so_nguoi_nhom_it_hon"] == 30
    assert ts["covariates"] == ["k3", "np", "sc"] and nk["epv_cuoi"] == 20.0  # chọn trên 100 người, không phải 30


@pytest.mark.parametrize("so_thieu, con", [(200, True), (201, False)])
def test_b_bien_thieu_qua_nua_so_nguoi_roi_mo_hinh(so_thieu, con):
    df = _df_chon()
    df.loc[df.index[:so_thieu], "sc"] = np.nan
    ts, nk = P.quy_tac_epv(df, TS, Q)
    assert ("sc" in ts["covariates"]) is con and nk["dieu_kien"]["b"]["bo"] == ({} if con else {"sc": 201})
    assert "sc" not in (ts.get("bien_phu_tro_gan") or [])  # biến bỏ vì thiếu không quay lại làm biến phụ trợ


def test_b_bien_phoi_nhiem_thieu_qua_nua_thi_dung_khong_tu_thay():
    df = _df_chon().assign(g=np.nan)
    with pytest.raises(P.TuChoi, match="phơi nhiễm"):
        P.quy_tac_epv(df, TS, Q)


def test_b_do_nhay_them_lai_bien_thieu_va_khong_co_bien_nao_thi_khong_ap_dung():
    q = {**Q, "them_lai_bien_thieu": True}
    df = _df_chon()
    _ts, nk = P.quy_tac_epv(df, TS, q)
    assert nk["khong_chay"]["ma"] == "khong_ap_dung" and "50%" in nk["khong_chay"]["ly_do"]
    df.loc[np.arange(len(df)) % 8 < 5, "k3"] = np.nan  # 62,5% thiếu, cả hai nhóm kết cục còn đủ mức
    ts, nk = P.quy_tac_epv(df, TS, q)
    assert "khong_chay" not in nk and nk["dieu_kien"]["them_lai"] == ["k3"]
    assert ts["covariates"] == ["np", "sc", "k3"] and ts["hiep_bien_phan_loai"] == ["k3"]


def _dat_muc(df, cot: str, muc: int, n: int, n1: int) -> "pd.DataFrame":
    """Đặt đúng `n` người ở mức `muc` của cột, trong đó `n1` người có kết cục; người khác về mức 1."""
    df = df.copy()
    df.loc[df[cot] == muc, cot] = 1
    df.loc[[*df.index[df.y == 1][:n1], *df.index[df.y == 0][: n - n1]], cot] = muc
    return df


@pytest.mark.parametrize("n, n1, vuong", [(10, 3, None), (9, 3, "có 9 người, dưới 10"), (40, 0, "không có người nào"),
                                          (40, 40, "không có người nào")])
def test_c_muc_it_nguoi_hay_o_bang_khong_thi_dung_dang_gop(n, n1, vuong):
    ts, nk = P.quy_tac_epv(_dat_muc(_df_chon(), "k3", 3, n, n1), TS, Q)
    assert ts["covariates"][0] == ("k3" if vuong is None else "k2")
    if vuong:
        x = nk["dieu_kien"]["c"]["bien"]["k3"]
        assert vuong in " ".join(x["vuong"]) and x["thanh"] == "k2" and nk["dieu_kien"]["c"]["bo"] == []
        assert ts["hiep_bien_phan_loai"] == ["k2"]


def test_c_dang_gop_van_vuong_hoac_khong_co_dang_gop_thi_bo_bien():
    df = _dat_muc(_df_chon(), "k3", 3, 4, 2)
    df["k2"] = np.where(df.k3 == 3, 2, 1)  # bản gộp cũng chỉ còn 4 người ở mức 2
    ts, nk = P.quy_tac_epv(df, TS, Q)
    assert ts["covariates"] == ["np", "sc"] and nk["dieu_kien"]["c"]["bo"] == ["k3"]
    assert nk["dieu_kien"]["c"]["bien"]["k3"]["vuong_dang_gop"]
    ts, nk = P.quy_tac_epv(_dat_muc(_df_chon(), "np", 0, 5, 2), TS, Q)  # biến nhị phân cũng phải xét
    assert "np" not in ts["covariates"] and nk["dieu_kien"]["c"]["bien"]["np"]["thanh"] is None


def test_c_muc_khong_ai_mang_khong_tinh_la_muc_con_mot_muc_thi_bo():
    df = _df_chon()
    df["k3"] = df["k3"].replace({3: 1})  # mức 3 không còn ai
    assert "k3" in P.quy_tac_epv(df, TS, Q)[0]["covariates"]
    ts, nk = P.quy_tac_epv(df.assign(np=1), TS, Q)
    assert "np" not in ts["covariates"] and nk["dieu_kien"]["c"]["bien"]["np"]["vuong"] == ["chỉ còn một mức có người"]


def test_d_buoc_da_ap_o_c_khong_ap_lai_va_bien_bo_vi_epv_o_lai_mo_hinh_gan():
    df = _dat_muc(_df_chon(), "k3", 3, 4, 2)
    ts, nk = P.quy_tac_epv(df, TS, {**Q, "nguong": 30, "giu_trong_mo_hinh_gan": True})
    assert nk["cac_buoc"][1]["da_ap_truoc"] is True and nk["buoc_ap"] == 2  # [0] là mô hình khởi đầu
    assert ts["covariates"] == ["k2", "np"] and ts["bien_phu_tro_gan"] == ["sc"]
    assert nk["dieu_kien"]["giu_trong_mo_hinh_gan"] == ["sc"]
    assert "bien_phu_tro_gan" not in P.quy_tac_epv(df, TS, {**Q, "nguong": 30})[0]


def test_do_nhay_bo_sau_chon_giu_bien_trong_mo_hinh_gan_dung_kieu():
    q = {**Q, "bo_sau_chon": ["k3"], "giu_trong_mo_hinh_gan": True}
    ts, nk = P.quy_tac_epv(_df_chon(), TS, q)
    assert ts["covariates"] == ["np", "sc"] and ts["bien_phu_tro_gan"] == ts["bien_phu_tro_phan_loai"] == ["k3"]
    df = _dat_muc(_df_chon(), "k3", 3, 4, 2)
    df["k2"] = np.where(df.k3 == 3, 2, 1)  # điều kiện (c) đã bỏ k3 ⇒ không còn gì để bỏ
    assert P.quy_tac_epv(df, TS, q)[1]["khong_chay"]["ma"] == "khong_ap_dung"
    assert nk["dieu_kien"]["bo_sau_chon"] == ["k3"]


# ── phân tích chạy trên tập người hẹp hơn quần thể chọn mô hình ──
@pytest.mark.parametrize("so_thieu, chay", [(40, True), (41, False)])
def test_ca_du_xet_lai_san_nguoi_tren_nguoi_du_bien(so_thieu, chay):
    """100 người có kết cục, `so_thieu` người trong đó thiếu biến `sc`: phân tích ca đủ dữ liệu còn 60 ⇒ chạy, 59 ⇒
    không; gán đa trị (không `ca_du`) giữ đủ 100 người nên luôn chạy."""
    df = _df_chon()
    df.loc[df.index[:so_thieu], "sc"] = np.nan
    _ts, nk = P.quy_tac_epv(df, TS, Q, ca_du=True)
    a = nk["dieu_kien"]["a"]
    assert (a["so_nguoi_nhom_it_hon"], a["tren_ca_du"], a["dat"]) == (100 - so_thieu, True, chay)
    assert ("khong_chay" not in nk) is chay
    if not chay:
        assert "trên ca đủ dữ liệu, nhóm kết cục ít người hơn có 59 người, dưới mức 60" in nk["khong_chay"]["ly_do"]
    assert "khong_chay" not in P.quy_tac_epv(df, TS, Q)[1]


def test_ca_du_dem_tren_bien_cua_mo_hinh_da_chon_khong_phai_mo_hinh_day_du():
    """`sc` bị bỏ ở bước EPV thì người thiếu `sc` vẫn là ca đủ của mô hình đã chọn."""
    df = _df_chon()
    df.loc[df.index[:60], "sc"] = np.nan
    ts, nk = P.quy_tac_epv(df, TS, {**Q, "nguong": 30}, ca_du=True)
    assert "sc" not in ts["covariates"] and nk["dieu_kien"]["a"]["so_nguoi_nhom_it_hon"] == 100


def test_poisson_chia_nhom_dem_lai_tren_ca_du():
    """Mô hình chia tứ phân vị luôn chạy trên ca đủ dữ liệu ⇒ 100 người có kết cục nhưng còn 59 ca đủ thì không chạy."""
    df = _df_chon()
    df.loc[df.index[:41], "sc"] = np.nan
    ch = {"outcome": "y", "group": "g", "covariates": TS["covariates"], "hiep_bien_phan_loai": ["k3"],
          "chia_nhom": ["sc"], "quy_tac_epv": Q}
    kq = P.poisson_chia_nhom(df, ch)
    assert kq["khong_chay"]["ma"] == "khong_du_nguoi" and "có 59 người" in kq["khong_chay"]["ly_do"]
    assert P.poisson_chia_nhom(df.fillna({"sc": 0.1}), ch)["n_ca_du"] == 400


@pytest.mark.parametrize("so_bo_gan, chay", [(20, True), (0, False)])
def test_luot_chay_sap_bao_dung_phan_tich_nao_dung_ca_du(monkeypatch, so_bo_gan, chay):
    """Cùng dữ liệu, cùng quy tắc: gán đa trị đếm mọi người, không gán thì đếm lại trên ca đủ dữ liệu."""
    df = _df_chon()
    df.loc[df.index[:41], "sc"] = np.nan
    monkeypatch.setattr(P, "doc_df", lambda study, can, loc=None: (df, None, {}))
    ts = {k: v for k, v in TS.items() if k != "n_imputations" or so_bo_gan} | {"quy_tac_epv": Q}
    _pt, nk = CS.ap_quy_tac_epv_dac_ta("X", {"id": "a", "tham_so": ts})
    assert ("khong_chay" not in nk) is chay


def _df_hep(cot: str, muc: int) -> tuple:
    """Quần thể đủ có người ở mọi ô; tập hẹp mất mọi người có kết cục ở mức `muc` của `cot` (ô bằng 0)."""
    day = _df_chon(n=600, it=200)
    return day, day[~((day.y == 1) & (day[cot] == muc))]


def test_o_bang_khong_chi_o_tap_hep_thi_gop_hoac_bo_rieng_o_phan_tich_do():
    day, hep = _df_hep("k3", 3)
    ts, nk = P.quy_tac_epv(day, TS, Q, hep)
    assert ts["covariates"][0] == "k2" and ts["hiep_bien_phan_loai"] == ["k2"]
    th = nk["dieu_kien"]["tap_hep"]
    assert th["bo"] == [] and th["bien"]["k3"]["thanh"] == "k2" and nk["dieu_kien"]["c"]["bien"] == {}
    assert "không có người nào" in " ".join(th["bien"]["k3"]["vuong"])
    day, hep = _df_hep("np", 1)  # biến không có dạng gộp ⇒ bỏ
    ts, nk = P.quy_tac_epv(day, TS, Q, hep)
    assert "np" not in ts["covariates"] and nk["dieu_kien"]["tap_hep"]["bo"] == ["np"]
    ts, nk = P.quy_tac_epv(day, TS, Q)  # cùng quần thể đủ, không tập hẹp ⇒ giữ nguyên
    assert ts["covariates"] == TS["covariates"] and "tap_hep" not in nk["dieu_kien"]


def test_tap_hep_chi_xu_ly_o_bang_khong_khong_ap_lai_muc_it_nguoi():
    day = _df_chon(n=600, it=200)
    ba = day[(day.y == 1) & (day.k3 == 3)].index
    hep = day.drop(ba[2:])  # mức 3 còn 2 người có kết cục: ít người nhưng không phải ô bằng 0
    assert "tap_hep" not in P.quy_tac_epv(day, TS, Q, hep)[1]["dieu_kien"]


def test_dang_gop_cung_co_o_bang_khong_o_tap_hep_thi_bo_bien():
    day = _df_chon(n=600, it=200)
    hep = day[~((day.y == 1) & (day.k3 >= 2))]
    ts, nk = P.quy_tac_epv(day, TS, Q, hep)
    assert ts["covariates"] == ["np", "sc"] and nk["dieu_kien"]["tap_hep"]["bien"]["k3"]["thanh"] is None


def test_ban_thao_noi_ro_tap_hep_va_ca_du():
    day, hep = _df_hep("k3", 3)
    chu = " ".join(G7._dong_dieu_kien_mo_hinh(P.quy_tac_epv(day, TS, Q, hep, ca_du=True)[1]["dieu_kien"]))
    assert "người trên ca đủ dữ liệu (mức tối thiểu 60)" in chu.replace("  ", " ")
    assert "riêng ở tập người của phân tích này, `k3`" in chu and "dùng dạng gộp mức `k2`" in chu
    chu = " ".join(G7._dong_dieu_kien_mo_hinh(P.quy_tac_epv(day, TS, Q)[1]["dieu_kien"]))
    assert "trên ca đủ dữ liệu" not in chu and "riêng ở tập người" not in chu


@pytest.mark.parametrize("sua, mau", [
    ({"san_it_hon": 0}, "san_it_hon"), ({"thieu_toi_da": 1.0}, "thieu_toi_da"), ({"xet_muc": []}, "xet_muc"),
    ({"xet_muc": None}, "xet_muc"), ({"giu_trong_mo_hinh_gan": 1}, "true/false"), ({"la": 1}, "thêm được"),
    ({"chon_tren": "import os"}, "chon_tren")])
def test_khai_sai_quy_tac_chon_mo_hinh_bi_bat(sua, mau):
    q = {**Q, **sua}
    assert P.kiem_quy_tac_epv(Q) == [] and any(mau in x for x in P.kiem_quy_tac_epv(q)), P.kiem_quy_tac_epv(q)


def test_khai_thieu_cap_va_bo_sot_bien_phan_loai_bi_bat():
    q = {k: v for k, v in Q.items() if k != "xet_muc"}
    assert any("phải khai cùng nhau" in x for x in P.kiem_quy_tac_epv(q))
    q = {k: v for k, v in {**Q, "them_lai_bien_thieu": True}.items() if k != "thieu_toi_da"}
    assert any("chỉ dùng kèm thieu_toi_da" in x for x in P.kiem_quy_tac_epv(q))
    loi = P.kiem_quy_tac_epv_theo_mo_hinh({**Q, "xet_muc": ["np"], "bo_sau_chon": ["la"]}, TS["covariates"], ["k3"])
    assert any("bỏ sót biến phân loại của mô hình: k3" in x for x in loi) and any("bo_sau_chon" in x for x in loi)
    assert P.kiem_quy_tac_epv_theo_mo_hinh(Q, TS["covariates"], ["k3"]) == []


# ─────────────────────────── (2) sai số theo cụm ở mọi số cụm ───────────────────────────
def _df_cum(n_cum: int, moi: int = 40, thieu: int = 0, seed: int = 4, gan_thieu: float = 0.0) -> "pd.DataFrame":
    r = np.random.default_rng(seed)
    n = n_cum * moi + thieu
    c = np.r_[np.repeat(np.arange(n_cum), moi), np.full(thieu, -1)].astype(int)
    lech = r.normal(0, 0.5, max(n_cum, 1))[np.maximum(c, 0)]
    x1 = r.normal(0, 1, n)
    pk = np.where(c < 0, r.integers(0, 2, n), c % 2)
    y = r.binomial(1, np.clip(0.25 * np.exp(0.3 * x1 + lech), 0, 0.95))
    df = pd.DataFrame({"record_id": [f"R{i}" for i in range(n)], "y": y, "x1": x1, "pk": pk,
                       "bs": [f"BS{i:02d}" if i >= 0 else None for i in c]})
    if gan_thieu:
        df.loc[r.random(n) < gan_thieu, "x1"] = np.nan
    return df


@pytest.mark.parametrize("n_cum, thieu, chi_mo_ta", [(12, 0, []), (10, 45, []), (9, 45, ["pk"])])
def test_cum_moi_so_cum_g_chi_dem_bac_si_co_ma(n_cum, thieu, chi_mo_ta):
    df, cot, nk = P.ap_quy_tac_cum(_df_cum(n_cum, thieu=thieu), "bs", CUM)
    assert cot == "bs" and nk["kich_hoat"] is False and nk["so_cum"] == n_cum and nk["so_thieu_ma"] == thieu
    assert nk["so_cum_phuong_sai"] == n_cum + thieu == df["bs"].nunique() and nk["bien_chi_mo_ta"] == chi_mo_ta
    cau = P.dong_quy_tac_cum(nk)
    assert f"{n_cum} cụm có mã" in cau and f"với {n_cum - 1} bậc tự do" in cau
    assert ("chỉ mô tả" in cau) is bool(chi_mo_ta) and "hạn chế" not in cau


@pytest.mark.parametrize("lon, mo_ta", [(200, False), (201, True)])
def test_cum_mot_bac_si_hon_nua_mau_thi_bien_phong_kham_chi_mo_ta(lon, mo_ta):
    ma = ["BS00"] * lon + [f"BS{1 + i % 15:02d}" for i in range(400 - lon)]
    nk = P.ap_quy_tac_cum(pd.DataFrame({"bs": ma}), "bs", CUM)[2]
    assert bool(nk["bien_chi_mo_ta"]) is mo_ta and nk["so_cum"] == 16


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


def test_ma_that_trung_tien_to_nguoi_thieu_ma_thi_tu_choi():
    with pytest.raises(P.TuChoi, match="trùng mã dành cho người thiếu mã"):
        P.ap_quy_tac_cum(pd.DataFrame({"bs": ["thieu_ma_1", "BS1"]}), "bs", CUM)


@pytest.mark.parametrize("sua, mau", [({"kieu": "khac"}, "cần đúng các khoá"), ({"thieu_ma": "cum_rieng"}, "thieu_ma"),
                                      ({"bien_gan_cum": "pk"}, "bien_gan_cum"),
                                      ({"g_toi_thieu_dien_giai": 1}, "g_toi_thieu_dien_giai")])
def test_khai_sai_quy_tac_cum_bi_bat(sua, mau):
    assert P.kiem_quy_tac_cum(CUM) == [] and any(mau in x for x in P.kiem_quy_tac_cum({**CUM, **sua}))


def test_danh_dau_chi_mo_ta_chi_bien_phong_kham_ke_ca_bien_gia():
    nk = P.ap_quy_tac_cum(_df_cum(6), "bs", CUM)[2]
    b = {"results": [{"variable": "pk_2"}, {"variable": "pk"}, {"variable": "pkb"}, {"variable": "x1"}],
         "tho": [{"variable": "pk"}]}
    P.danh_dau_chi_mo_ta(nk, b, None)
    assert [("chi_mo_ta" in r) for r in b["results"]] == [True, True, False, False] and "chi_mo_ta" in b["tho"][0]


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


def test_quan_the_huu_han_dung_so_nguoi_du_tieu_chuan_uoc_tinh():
    assert P.n_du_tieu_chuan_uoc_tinh(1000, 300, 200) == 666  # làm tròn XUỐNG
    with pytest.raises(P.TuChoi):
        P.n_du_tieu_chuan_uoc_tinh(1000, 0, 0)
    ch = {"bien": "y", "tep_khung": "k.csv", "khoa_khung": "N", "mo_duoc": "mo == 1"}
    assert any("phải khai cùng nhau" in x for x in P.kiem_cau_hinh("ty_le_huu_han", ch))
    u = {"N_khung_mau": 1000, "so_ho_so_da_chon": 320, "so_mo_duoc": 300, "so_du_tieu_chuan": 200}
    b = {**P.ty_le_huu_han(50, 200, 666), "uoc_tinh_N": u}

    def chu(x):  # bỏ dấu đơn vị ⟦…⟧ mà bản thảo dùng để định dạng số sau
        return re.sub("⟦.*?⟧", "", G7._khoi_bs_huu_han(x, {}, "G6")[0])

    assert "ước tính 666 người đủ tiêu chuẩn trong khung mẫu 1000 người, theo 200 người" in chu(b)
    assert "khung mẫu 666 người" in chu(P.ty_le_huu_han(50, 200, 666))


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


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
def test_that_hai_ket_qua_cung_ngay_python_khop_r(tmp_path):
    p, kq, dm = _kq_cung_ngay(tmp_path)
    rk = BPS.chay_r(kq, list(MONG), p, dm, tmp_path)
    assert {c: [float(x) for x in rk[c]] for c in MONG} == MONG


# ─────────────────────────── (6) đặc tả phải khớp câu chữ SAP ───────────────────────────
P5 = ("- Sai số chuẩn vững theo cụm `bs`, được dùng ở mọi số cụm. Mỗi người thiếu mã bác sĩ là một cụm gồm một người "
      "khi tính phương sai.\n- Khi G dưới 10 hoặc một bác sĩ chiếm hơn một nửa mẫu, ước lượng của biến phòng khám chỉ "
      "được mô tả.")
P6 = ("- **Chiến lược:** gán đa trị, m = 20; nếu tỷ lệ người thiếu ít nhất một biến của mô hình vượt 20% thì m bằng tỷ "
      "lệ này làm tròn lên.")
P9 = ("- Kết quả được nêu là nhạy với giả định khi: tỷ lệ chênh từ 5 điểm phần trăm trở lên; PR đổi chiều (qua 1) hoặc "
      "đổi từ 10% trở lên.\n- ĐN1 — nhóm đủ.\n- ĐN2 — bỏ biến.\n- ĐN3 — dịch giá trị gán.")
SAP = f"""# SAP
### §3 MÔ TẢ
- Tỷ lệ từng khâu.
### §4 PHÂN TÍCH CHÍNH
- **Phương pháp:** tỷ lệ và hồi quy Poisson sửa đổi
### §5 HIỆU CHỈNH
{P5}
### §6 DỮ LIỆU THIẾU
{P6}
### §9 ĐỘ NHẠY
{P9}
"""


def _hd(**doi) -> dict:
    vb = SAP
    for cu, moi in doi.items():
        assert vb.count({"p5": P5, "p6": P6, "p9": P9}[cu]) == 1
        vb = vb.replace({"p5": P5, "p6": P6, "p9": P9}[cu], moi)
    return {"noi_dung": HD.rut_noi_dung(vb)}


MO_HINH = {"outcome": "y", "group": "pk", "covariates": ["k3", "sc"], "hiep_bien_phan_loai": ["k3"],
           "outcome_type": "poisson_pr", "cot_cum": "bs", "quy_tac_cum": CUM, "n_imputations": 20,
           "n_imputations_theo_thieu": True}


def test_quy_tac_cum_doc_tu_cau_sap_va_dac_ta_lech_thi_do():
    q = {k: v for k, v in CUM.items() if k != "bien_gan_cum"}
    assert CS.cum_sap(_hd()) == {"cot": "bs", "quy_tac": q}
    pt = {"id": "a", "vai": "phu", "tham_so": MO_HINH}
    assert CS.kiem_cum_sap([pt], _hd()) == []
    for sua, mau in (({"g_toi_thieu_dien_giai": 20}, "quy tắc cụm của SAP là"),
                     ({"bien_gan_cum": []}, "khai tên các biến")):
        loi = CS.kiem_cum_sap([{**pt, "tham_so": {**MO_HINH, "quy_tac_cum": {**CUM, **sua}}}], _hd())
        assert len(loi) == 1 and mau in loi[0], loi


def test_so_bo_gan_theo_ty_le_thieu_phai_khop_cau_sap():
    pt = {"id": "a", "vai": "phu", "tham_so": MO_HINH}
    khong = {**pt, "tham_so": {k: v for k, v in MO_HINH.items() if k != "n_imputations_theo_thieu"}}
    co_dinh = _hd(p6="- **Chiến lược:** gán đa trị, m = 20.")
    assert CS.kiem_du_lieu_thieu_sap([pt], _hd()) == CS.kiem_du_lieu_thieu_sap([khong], co_dinh) == []
    assert "chưa khai n_imputations_theo_thieu" in CS.kiem_du_lieu_thieu_sap([khong], _hd())[0]
    assert "không định m theo tỷ lệ thiếu" in CS.kiem_du_lieu_thieu_sap([pt], co_dinh)[0]


P5_NGUONG = P5 + """
- Mô hình chỉ được chạy khi nhóm kết cục ít người hơn có từ 40 người.
- Biến thiếu trên 60% không vào mô hình. Mức có dưới 8 người được gộp.
- Nếu EPV < 12, giảm tham số theo thứ tự.
- Mẫu số dưới 7 người thì chỉ báo n/N; từ 7 đến dưới 25 người thì chỉ diễn giải mô tả."""
NGUONG_DUNG = {"quy_tac_epv": {"nguong": 12, "buoc": [{"bo": ["sc"]}], "san_it_hon": 40, "thieu_toi_da": 0.6,
                               "muc_it_nguoi": 8, "xet_muc": ["k3"]}}
TY_LE_DUNG = {"ty_le": ["y"], "mau_so_toi_thieu": 7, "mau_so_mo_ta": 25}


def _ds_nguong(**sua) -> list[dict]:
    epv = {**NGUONG_DUNG["quy_tac_epv"], **{k: v for k, v in sua.items() if k in NGUONG_DUNG["quy_tac_epv"]}}
    tl = {**TY_LE_DUNG, **{k: v for k, v in sua.items() if k in TY_LE_DUNG}}
    return [{"id": "mh", "vai": "phu", "tham_so": {**MO_HINH, "quy_tac_epv": epv}},
            {"id": "tl", "vai": "phu", "tham_so": tl}]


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


def test_so_sanh_hai_nhom_chi_gom_bien_lien_tuc():
    """23/12/2026: mô tả biến liên tục theo hai nhóm kết cục không cần kèm biến phân loại nào."""
    df = pd.DataFrame({"y": [1, 1, 0, 0, 0], "tuoi": [60, 70, 50, 52, 54]})
    ch = {k: {"nhan": k, "dieu_kien": f"y == {v}", "bien": {"tuoi": "tuoi"}} for k, v in (("nhom_a", 1), ("nhom_b", 0))}
    ch["bien_lien_tuc"] = ["tuoi"]
    assert P.kiem_cau_hinh("so_sanh_hai_nhom", ch) == []
    assert P.kiem_cau_hinh("so_sanh_hai_nhom", {**ch, "bien_phan_loai": []}) == []
    kq = P.so_sanh_hai_nhom(df, ch, lambda bt: P.danh_gia(df, bt))["nhom"]
    assert [kq[k]["bien"]["tuoi"]["tb"] for k in ("nhom_a", "nhom_b")] == [65, 52]
    khong_bien = {k: {**ch[k], "bien": {}} for k in ("nhom_a", "nhom_b")}
    assert any("ít nhất một biến" in x for x in P.kiem_cau_hinh("so_sanh_hai_nhom", khong_bien))


def test_nguong_do_lech_hai_chieu_voi_sap():
    hd = _hd(p5=P5 + "\n- Biến liên tục gần chuẩn khi trị tuyệt đối của độ lệch (skewness) dưới 1 thì báo trung bình.")
    pt = lambda **k: [{"id": "b1", "vai": "phu", "tham_so": {"vars": "auto", **k}}]  # noqa: E731
    assert {k: v for k, v in CS.nguong_sap(hd).items() if v} == {"nguong_do_lech": {1.0}}
    assert CS.kiem_nguong_sap(pt(nguong_do_lech=1), hd) == []
    assert len(CS.kiem_nguong_sap(pt(nguong_do_lech=2), hd)) == 2
    assert "không phân tích nào của đặc tả mang con số đó" in CS.kiem_nguong_sap(pt(), hd)[0]


def test_nguong_dac_ta_phai_la_con_so_sap_viet():
    """23/12/2026: cụm neo chỉ báo SAP đổi câu, không báo đặc tả khai sai con số ngay từ đầu."""
    hd = _hd(p5=P5_NGUONG)
    assert CS.nguong_sap(hd) == {"quy_tac_epv.nguong": {12.0}, "quy_tac_epv.san_it_hon": {40.0},
                                 "quy_tac_epv.thieu_toi_da": {0.6}, "quy_tac_epv.muc_it_nguoi": {8.0},
                                 "mau_so_toi_thieu": {7.0}, "mau_so_mo_ta": {25.0}, "nguong_do_lech": set()}
    assert CS.kiem_nguong_sap(_ds_nguong(), hd) == []
    trong_cau_hinh = [{"id": "vif", "tham_so": {"loai_bo_sung": "vif", "cau_hinh": NGUONG_DUNG}}, _ds_nguong()[1]]
    assert CS.kiem_nguong_sap(trong_cau_hinh, hd) == []


@pytest.mark.parametrize("khoa,sai", [("nguong", 10), ("san_it_hon", 30), ("thieu_toi_da", 0.5), ("muc_it_nguoi", 5),
                                      ("mau_so_toi_thieu", 10), ("mau_so_mo_ta", 30)])
def test_nguong_dac_ta_khac_con_so_sap_thi_loi(khoa, sai):
    loi = CS.kiem_nguong_sap(_ds_nguong(**{khoa: sai}), _hd(p5=P5_NGUONG))
    assert f"{khoa} = {sai:g} (" in loi[0] and "không phải ngưỡng SAP viết" in loi[0]
    # con số SAP viết không còn phân tích nào mang ⇒ lỗi chiều ngược (trừ EPV: nhiều SAP chỉ nêu làm mức tham khảo)
    assert len(loi) == (1 if khoa == "nguong" else 2), loi
    assert khoa == "nguong" or "không phân tích nào của đặc tả mang con số đó" in loi[1]


def test_sap_khong_viet_nguong_ma_dac_ta_tu_dat_thi_loi():
    loi = CS.kiem_nguong_sap(_ds_nguong(), _hd())
    assert len(loi) == 6 and all("(SAP: không có câu nào)" in x for x in loi), loi


def test_hai_muc_cua_sap_neu_hai_nguong_khac_nhau_thi_loi():
    hd = _hd(p5=P5_NGUONG, p9=P9 + "\n- ĐN4 — nhóm kết cục ít người hơn dưới 50 người thì không chạy.")
    assert CS.kiem_nguong_sap(_ds_nguong(), hd) == [
        "SAP định ngưỡng 50 cho quy_tac_epv.san_it_hon nhưng không phân tích nào của đặc tả mang con số đó"]


def test_lenh_kiem_goi_chot_nguong(tmp_path):
    """Chốt phải nằm trên đường `kiem` thật, không chỉ là hàm rời."""
    d = tmp_path / "exports" / "zz-nguong"
    d.mkdir(parents=True)
    sap = d / "G4_A5_SAP_FINAL_zz-nguong.md"
    sap.write_text(SAP.replace(P5, P5_NGUONG), encoding="utf-8", newline="\n")
    for sua, mong in (({}, 0), ({"san_it_hon": 30}, 2)):
        kq = CS.kiem_dac_ta(d, {"nguon_sap": sap.name, "phan_tich": _ds_nguong(**sua)}, tmp_path / "exports")
        assert len([x for x in kq["loi"] if "san_it_hon" in x]) == mong, kq["loi"]


def test_cau_moc_o_muc_9_khong_bi_tinh_la_mot_phan_tich():
    """23/12/2026: câu mốc viết dạng gạch đầu dòng từng bị đòi có một phân tích trong đặc tả."""
    dong = [x["dong"] for x in _hd()["noi_dung"]["phan_tich_bat_buoc"] if x["muc"] == "§9"]
    assert dong and all("ĐN" in x for x in dong) and "nhạy với giả định khi" in P9
    them = _hd(p9=P9 + "\n- **ĐN9 — lạ:** kết quả nhạy với giả định khi bỏ người cao tuổi.")
    assert any("ĐN9" in x["dong"] for x in them["noi_dung"]["phan_tich_bat_buoc"])


def test_moc_nhay_voi_gia_dinh_lay_tu_sap_khong_tu_dat():
    assert CS.moc_do_nhay_sap(_hd()) == {"ty_le": 5.0, "ty_so": 10.0}
    khong = _hd(p9="- ĐN1 — nhóm đủ.")
    ds = [{"id": "g", "vai": "phu", "tham_so": MO_HINH},
          {"id": "n", "vai": "do_nhay", "so_voi": "g", "tham_so": MO_HINH}]
    assert CS.moc_do_nhay_sap(khong) is None and "không nêu mốc" in CS.kiem_moc_do_nhay_sap(ds, khong)[0][0]
    assert CS.kiem_moc_do_nhay_sap(ds, _hd()) == ([], [])
    del ds[1]["so_voi"]
    assert "chưa khai so_voi: n" in CS.kiem_moc_do_nhay_sap(ds, _hd())[1][0]


@pytest.mark.parametrize("sua, mau", [
    ({"vai": "do_nhay", "so_voi": "la"}, "không trỏ tới"), ({"vai": "phu", "so_voi": "g"}, "chỉ dùng cho"),
    ({"vai": "do_nhay", "so_voi": "n2"}, "cũng là độ nhạy"), ({"vai": "do_nhay", "so_voi": "n"}, "không trỏ tới")])
def test_so_voi_khai_sai_bi_bat(sua, mau):
    ds = [{"id": "g", "vai": "phu", "tham_so": MO_HINH}, {"id": "n2", "vai": "do_nhay", "tham_so": MO_HINH},
          {"id": "n", **sua, "tham_so": MO_HINH}]
    loi = CS.kiem_so_voi(ds)
    assert len(loi) == 1 and mau in loi[0], loi


@pytest.mark.parametrize("ts, mau", [
    ({"bien_phu_tro_phan_loai": ["la"]}, "không có trong bien_phu_tro_gan"),
    ({"n_imputations": 0}, "chỉ dùng kèm n_imputations > 0"),
    ({"dich_mnar": {"cot": "la", "luong": 1}}, "không phải biến của mô hình"),
    ({"mau_so_toi_thieu": 10}, "chỉ dùng kèm ty_le"), ({"nguong_do_lech": 1}, "chỉ dùng kèm vars"),
    ({"quy_tac_cum": {**CUM, "bien_gan_cum": ["la"]}}, "không có trong mô hình: la"),
    ({"outcome_type": "binary"}, "chỉ áp cho outcome_type poisson_pr")])
def test_tham_so_di_cung_nhau(ts, mau):
    assert CS._kiem_tham_so_di_cung(MO_HINH) == []
    assert any(mau in x for x in CS._kiem_tham_so_di_cung({**MO_HINH, **ts}))


# ─────────────────────────── (7) so độ nhạy với phân tích gốc ───────────────────────────
@pytest.mark.parametrize("goc, moi, nhay", [(1.20, 1.32, True), (1.20, 1.31, False), (1.02, 0.99, True),
                                            (0.50, 0.45, True), (0.50, 0.46, False)])
def test_ty_so_doi_chieu_hoac_doi_tu_10_phan_tram_la_nhay(goc, moi, nhay):
    moc = {"ty_le": 5.0, "ty_so": 10.0}

    def tom(v):
        return {"poisson_pr": {"results": [{"variable": "x", "PR_adj": v}]}}

    sv = CS.so_voi_goc(tom(moi), {}, tom(goc), {}, "goc", moc)
    assert (sv["nhay"] == ["x"]) is nhay and ("NHẠY" in CS.dong_so_voi_goc(sv)) is nhay


@pytest.mark.parametrize("goc, moi, nhay", [(0.30, 0.35, True), (0.30, 0.349, False), (0.30, 0.25, True)])
def test_ty_le_chenh_tu_5_diem_la_nhay_va_bien_mot_ben_duoc_neu(goc, moi, nhay):
    moc = {"ty_le": 5.0, "ty_so": 10.0}
    a, b = {"ty_le": [{"cot": "a", "ty_le": goc}]}, {"ty_le": [{"cot": "b", "ty_le": moi}]}
    sv = CS.so_voi_goc(b, {}, a, {}, "g", moc)
    assert bool(sv["nhay"]) is nhay and sv["chi_mot_ben"] == []
    kh = CS.so_voi_goc({"poisson_pr": {"results": [{"variable": "x", "PR_adj": 1.5}]}}, {}, {}, {}, "g", moc)
    assert kh["khong_so_duoc"] and kh["chi_mot_ben"] == ["x"] and "chưa so được" in CS.dong_so_voi_goc(kh)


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
- Mô hình chỉ được chạy khi nhóm kết cục ít người hơn có từ 60 người. Nếu EPV < 10, giảm tham số theo thứ tự.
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
    assert x["dn1"]["so_voi_goc"]["id"] == "chinh" and x["dn1"]["so_voi_goc"]["khong_so_duoc"]  # 8 người ⇒ chỉ n/N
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


# ─────────────────────────── (9) G3: số người dự kiến của mục tiêu phụ ───────────────────────────
def _kb(**doi) -> dict:
    mx = {"ten": "tỷ lệ mắc", "ty_le": 0.3, "nguon": "PMID 1"}
    nhanh = [[mx, {**mx, "ten": "có xét nghiệm", "ty_le": 0.5}], [{**mx, "ty_le": 0.1, **doi}]]
    return {"hang": [{"muc_tieu": "Phụ 1", "kich_ban": "giữa", "nhanh": nhanh}]}


def test_kich_ban_muc_tieu_phu_nhan_chuoi_va_hop_cac_nhanh():
    kq = G3.tinh_kich_ban_muc_tieu_phu(_kb(), 400)
    assert (kq["hang"][0]["thap"], kq["hang"][0]["cao"]) == (60, 100)  # 400×0,3×0,5 = 60 ; cộng 40
    chu = "\n".join(G3._phan_kich_ban_muc_tieu_phu(kq))
    assert "| 60–100 |" in chu and "không đổi N" in chu and "PMID 1" in chu
    n10 = next(x for x in kq["do_chinh_xac"] if x["n"] == 10)
    assert n10["nua_do_rong"] == pytest.approx(26.3, abs=0.1)  # Wilson 5/10: 23,7–76,3 %


@pytest.mark.parametrize("doi, mau", [({"nguon": ""}, "nguon"), ({"ty_le": 1.2}, "(0; 1]"), ({"ten": ""}, "ten")])
def test_kich_ban_thieu_nguon_hay_ty_le_sai_thi_in_cho_can_sua(doi, mau):
    kq = G3.tinh_kich_ban_muc_tieu_phu(_kb(**doi), 400)
    assert mau in kq["loi"] and "[CẦN SỬA" in "\n".join(G3._phan_kich_ban_muc_tieu_phu(kq))


def test_xac_nhan_g3_chi_thuat_lai_khi_du_dau_vet():
    g3 = {"assumptions_confirmed": True, "effect_source_confirmed": True, "reviewed_at": "2026-10-28T09:00:00",
          "dau_van_tay_chot": "x", "reviewed_by_role": "Chủ nhiệm", "dropout_source": "PMID 2"}
    assert G3.xac_nhan_g3(g3) == {"ngay": "28/10/2026", "vai": "Chủ nhiệm", "dropout_source": "PMID 2"}
    for k in ("assumptions_confirmed", "effect_source_confirmed", "reviewed_at", "dau_van_tay_chot"):
        assert G3.xac_nhan_g3({**g3, k: None}) is None
