"""23/12/2026 — ba lỗi âm thầm của phân tích bổ sung ở G6, tìm thấy khi rà kế hoạch phân tích của một đề tài thật:

1. Biến có/không mã 1 = Có, 2 = Không: bộ máy lấy mã nhỏ nhất làm tham chiếu nên báo «Không» so với «Có», ngược chiều đề
   cương mà không dấu hiệu nào. Nay khai `tham_chieu`; không khai ⇒ `kiem` báo lỗi.
2. Người thiếu mã cụm rơi khỏi mô hình gán đa trị (và khỏi cả tỷ lệ mô tả) mà không báo số. Nay khai `quy_tac_cum`
   {"thieu_ma": "cum_rieng"} thì được giữ; không khai thì số người bị loại được ghi ra.
3. Biến phân loại nhiều mức vào mô hình GÁN như một con số.

Dữ liệu sinh ngẫu nhiên, không có dữ liệu người bệnh.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cau_noi_r as CNR  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402

CO_R = shutil.which("Rscript") is not None
can_r = pytest.mark.skipif(not CO_R, reason="máy không có Rscript")


def _bo(n=700, seed=3) -> pd.DataFrame:
    r = np.random.default_rng(seed)
    bh = r.choice([1, 2], n, p=[0.7, 0.3])  # 1 = Có, 2 = Không
    ly_do = r.choice([1, 2, 3, 4], n)
    x = r.normal(40, 12, n) + 25 * (ly_do == 2)
    ban = r.integers(1, 21, n)
    lat = 0.9 * (bh == 1) - 0.03 * x + 0.8 * (ly_do == 2) + r.logistic(size=n)
    y = np.digitize(lat, [-3, -1.6, -0.4, 1.2]) + 1
    return pd.DataFrame({"g1": y.astype(float), "bhyt": bh.astype(float), "ly_do": ly_do.astype(float), "cho": x,
                         "ban": [f"B{b:02d}" for b in ban]})


def _r(loai, ch, df, tmp_path):
    ch_r, df_r, cot, nk = P.chuan_bi_r(loai, ch, df)
    (tmp_path / "s.R").write_text(CNR.kich_ban_bo_sung(loai), encoding="utf-8", newline="\n")
    df_r[cot].to_csv(tmp_path / "d.csv", index=False)
    (tmp_path / "c.json").write_text(json.dumps(dict(ch_r, goi_can=list(CNR.GOI_CAN_BO_SUNG[loai]))), encoding="utf-8",
                                     newline="\n")
    kq = subprocess.run(["Rscript", "--vanilla", *(str(tmp_path / t) for t in ("s.R", "d.csv", "k.json", "c.json"))],
                        capture_output=True, text=True)
    if kq.returncode != 0 and P.goi_r_thieu(kq.stderr):
        pytest.skip(f"R thiếu gói {P.goi_r_thieu(kq.stderr)} — không đo được")
    assert kq.returncode == 0, kq.stderr[-1500:]
    return json.loads((tmp_path / "k.json").read_text(encoding="utf-8")), nk


YEU_TO = {"outcome": "g1", "x": "bhyt", "x_phan_loai": True, "covariates": ["ly_do"], "phan_loai": ["ly_do"],
          "cum": "ban", "bien_the": "yeu_to"}
DON = {"ket_cuc": "g1", "kieu_ket_cuc": "thu_tu", "yeu_to_phan_loai": ["bhyt", "ly_do"], "cum": "ban",
       "nguong_hai_long": 4, "so_lap": 50}


# ─────────────────────────────── kiểm cấu hình ───────────────────────────────
@pytest.mark.parametrize("ch,mau", [
    (dict(YEU_TO, tham_chieu={"cho": 1}), "không phải biến phân loại"),
    (dict(YEU_TO, tham_chieu={"bhyt": "2"}), "mã nguyên"),
    (dict(YEU_TO, tham_chieu={"bhyt": True}), "mã nguyên"),
    (dict(YEU_TO, tham_chieu={}), "cần {tên biến"),
    (dict(YEU_TO, quy_tac_cum={"toi_thieu": 20}), "chỉ thực hiện được"),
])
def test_cau_hinh_sai_bi_tu_choi(ch, mau):
    assert any(mau in x for x in P.kiem_cau_hinh("thu_tu", ch))


@pytest.mark.parametrize("quy_tac", [{"thieu_ma": "cum_rieng"},
                                     {"thieu_ma": "cum_rieng", "toi_thieu": 20, "ty_le_lon_nhat": 0.5}])
@pytest.mark.parametrize("loai", sorted(x for x in P.LOAI if "quy_tac_cum" in P.LOAI[x][1]))
def test_chot_doi_chieu_sap_va_chot_dac_ta_cung_mot_cau_tra_loi(loai, quy_tac):
    """Chốt đối chiếu SAP khuyên «khai đúng SAP» thì chốt đặc tả phải nhận; đặc tả từ chối thì chốt đối chiếu phải nói
    loại này chưa làm được."""
    nhan = not any("chỉ thực hiện được" in x for x in P.kiem_cau_hinh(loai, {"cum": "ban", "quy_tac_cum": quy_tac}))
    # mốc độc lập với mã: chỉ ba loại này có phép tính cho ngưỡng ít cụm (26/12/2026 thêm hai loại sau; số tính khi quy
    # tắc chuyển về cấp người bệnh được đo ở test_tuong_quan_theo_cum_chan_doan_logistic_20261226)
    assert nhan is (len(quy_tac) == 1 or loai in ("poisson_chia_nhom", "tuong_quan", "chan_doan_logistic"))
    assert P.lam_duoc_quy_tac_cum(loai, quy_tac) is nhan
    pt = {"id": "a", "tham_so": {"loai_bo_sung": loai, "cau_hinh": {"cum": "ban"}}}
    sap = {"cot": "ban", "quy_tac": quy_tac}
    goc = CS6.cum_sap
    try:
        CS6.cum_sap = lambda _sap: sap
        loi = CS6.kiem_cum_sap([pt], None) if loai in CS6.MO_HINH_BO_SUNG else []
    finally:
        CS6.cum_sap = goc
    assert all(("khai quy_tac_cum đúng SAP" in x) is nhan for x in loi)


def test_cau_hinh_dung_duoc_nhan_o_moi_loai_mo_hinh():
    q = {"tham_chieu": {"bhyt": 2, "ly_do": 3}, "quy_tac_cum": {"thieu_ma": "cum_rieng"}}
    assert P.kiem_cau_hinh("thu_tu", dict(YEU_TO, **q)) == []
    assert P.kiem_cau_hinh("don_bien", dict(DON, **q)) == []
    for loai in P.LOAI_R:
        assert {"tham_chieu", "quy_tac_cum"} <= set(P.LOAI[loai][1])


# ─────────────────────────────── nhóm tham chiếu ───────────────────────────────
def test_don_bien_doi_nhom_tham_chieu_thi_ty_so_nghich_dao():
    df = _bo()
    goc, moi = (P.don_bien(df, c)["yeu_to"]["bhyt"] for c in (DON, dict(DON, tham_chieu={"bhyt": 2})))
    a, b = goc["cor_tho"]["bhyt_2"], moi["cor_tho"]["bhyt_1"]
    # bộ máy ghi tỷ số ba chữ số thập phân ⇒ nghịch đảo của 0,35 chỉ chắc tới 0,0005/0,35 ≈ 0,14 %
    assert b["uoc_luong"] == pytest.approx(1 / a["uoc_luong"], rel=2e-3) and b["uoc_luong"] > 1.5
    assert b["ci_95"] == pytest.approx([1 / a["ci_95"][1], 1 / a["ci_95"][0]], rel=2e-3)
    assert list(moi["theo_muc"]) == list(moi["hai_long_theo_muc"]) == ["2", "1"]  # nhóm tham chiếu đứng đầu
    assert moi["hieu_ung"]["ten"] == "xác suất trội của mức 1 (AUC)" and moi["hieu_ung"]["uoc_luong"] > 0.5
    assert moi["hai_long_theo_muc"]["1"] == goc["hai_long_theo_muc"]["1"]  # số đếm không đổi theo nhóm tham chiếu


def test_don_bien_nhieu_muc_giu_dung_ten_muc():
    """Tham chiếu là mức giữa: mỗi tỷ số phải gắn đúng mã gốc của nó."""
    df = _bo()
    goc = P.don_bien(df, DON)["yeu_to"]["ly_do"]["cor_tho"]
    moi = P.don_bien(df, dict(DON, tham_chieu={"ly_do": 3}))["yeu_to"]["ly_do"]["cor_tho"]
    assert set(moi) == {"ly_do_1", "ly_do_2", "ly_do_4"}
    assert moi["ly_do_1"]["uoc_luong"] == pytest.approx(1 / goc["ly_do_3"]["uoc_luong"], rel=1e-2)
    for m in ("2", "4"):
        assert moi[f"ly_do_{m}"]["uoc_luong"] == pytest.approx(
            goc[f"ly_do_{m}"]["uoc_luong"] / goc["ly_do_3"]["uoc_luong"], rel=1e-2)


def test_don_bien_nhi_phan_ty_so_theo_nhom_tham_chieu():
    df = _bo().assign(tot=lambda d: (d.g1 >= 4).astype(float))
    ch = {"ket_cuc": "tot", "kieu_ket_cuc": "nhi_phan", "yeu_to_phan_loai": ["bhyt"], "so_lap": 50}
    moi = P.don_bien(df, dict(ch, tham_chieu={"bhyt": 2}))["yeu_to"]["bhyt"]
    b = pd.crosstab(df.bhyt, df.tot)
    dung = (b.loc[1, 1] * b.loc[2, 0]) / (b.loc[1, 0] * b.loc[2, 1])
    assert moi["hieu_ung"]["ten"] == "OR (mức 1 so với 2)"
    assert moi["hieu_ung"]["uoc_luong"] == pytest.approx(dung, rel=1e-9)


def test_ma_tham_chieu_khong_co_nguoi_thi_dung():
    with pytest.raises(P.TuChoi, match="không có người nào mang mã 9"):
        P.don_bien(_bo(), dict(DON, tham_chieu={"ly_do": 9}))
    with pytest.raises(P.TuChoi, match="không có người nào mang mã 9"):
        P.chuan_bi_r("thu_tu", dict(YEU_TO, tham_chieu={"bhyt": 9}), _bo())


@pytest.mark.parametrize("ma,tham_chieu,dau", [([1, 2, 3], 2, 0), ([0, 1, 2], 1, -1), ([1, 2, 10], 10, 0)])
def test_ap_tham_chieu_dua_ve_ma_nho_nhat_va_giu_ma_khac(ma, tham_chieu, dau):
    df = pd.DataFrame({"b": [float(m) for m in ma] + [np.nan]})
    ra = P.ap_tham_chieu(df, {"b": tham_chieu})["b"]
    assert ra.min() == dau and set(ra.dropna()) == ({float(m) for m in ma} - {tham_chieu}) | {dau}
    assert ra.isna().sum() == 1 and df["b"].max() == max(ma)  # ô trống giữ trống, không sửa bảng gốc


@can_r
def test_r_yeu_to_theo_nhom_tham_chieu_da_khai(tmp_path):
    df = _bo()
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    goc, nk0 = _r("thu_tu", YEU_TO, df, tmp_path / "a")
    moi, nk1 = _r("thu_tu", dict(YEU_TO, tham_chieu={"bhyt": 2, "ly_do": 3}), df, tmp_path / "b")
    assert set(goc["x"]) == {"bhyt_2"} and set(moi["x"]) == {"bhyt_1"}
    assert moi["x"]["bhyt_1"]["uoc_luong"] == pytest.approx(1 / goc["x"]["bhyt_2"]["uoc_luong"], rel=1e-4)
    assert moi["x"]["bhyt_1"]["uoc_luong"] > 1.5
    assert nk0["tham_chieu"] == {"bhyt": 1}  # theo mặc định cũng phải ghi rõ so với nhóm nào
    assert nk1["tham_chieu"] == {"bhyt": 2, "ly_do": 3}


@can_r
def test_r_ma_nhieu_chu_so_tham_chieu_theo_so_khong_theo_chu(tmp_path):
    """Mã 2, 3, 10: xếp theo chữ thì «10» đứng đầu và thành nhóm tham chiếu — khác Python."""
    df = _bo().assign(vung=lambda d: d.ly_do.map({1: 2, 2: 3, 3: 10, 4: 10}).astype(float))
    kq, nk = _r("thu_tu", dict(YEU_TO, x="vung", covariates=["cho"], phan_loai=[]), df, tmp_path)
    assert set(kq["x"]) == {"vung_3", "vung_10"} and nk["tham_chieu"] == {"vung": 2}


# ── chốt thuần Python: máy chạy sổ đột biến của CI không có R nên các phép thử hành vi ở trên bị bỏ qua ở đó ──
def _ma_r(khoi: str) -> list[str]:
    return [d for d in (x.split("  #", 1)[0].strip() for x in khoi.splitlines()) if d and not d.startswith("#")]


def test_du_lieu_giao_cho_r_da_doi_nhom_tham_chieu_va_giu_nguoi_thieu_cum():
    ch, df, _cot, nk = P.chuan_bi_r("thu_tu", dict(YEU_TO, tham_chieu={"bhyt": 2, "ly_do": 3},
                                                   quy_tac_cum={"thieu_ma": "cum_rieng"}), _thieu_cum())
    assert set(df.bhyt) == {0.0, 1.0} and set(df.ly_do) == {0.0, 1.0, 2.0, 4.0}
    assert df.ban.notna().all() and df.ban.nunique() == 90  # 20 cụm thật và 70 người thiếu mã
    assert not {"tham_chieu", "quy_tac_cum"} & set(ch) and nk["tham_chieu"] == {"bhyt": 2, "ly_do": 3}


def test_bien_bi_bo_vi_thua_thi_khong_con_doi_nhom_tham_chieu():
    df = _bo()
    df["hiem"] = [1.0] * 3 + [2.0] * 697
    ch = dict(YEU_TO, covariates=["ly_do", "hiem"], phan_loai=["ly_do", "hiem"], tham_chieu={"hiem": 2, "bhyt": 2},
              bien_thua={"bien": ["hiem"], "toi_thieu": 10})
    ch_r, _df, _cot, nk = P.chuan_bi_r("thu_tu", ch, df)
    assert ch_r["covariates"] == ["ly_do"] and nk["tham_chieu"] == {"bhyt": 2}


def test_ma_r_tham_chieu_theo_so_bien_gia_o_mo_hinh_gan_va_dem_cum_co_ma():
    ma = _ma_r(CNR.R_KHUNG_BO_SUNG)
    assert "v <- if (anyNA(so)) as.character(d[[b]]) else so" in ma
    ma = _ma_r(CNR.R_THU_TU)
    muc = ma.index(".MI_MUC <- lapply(stats::setNames(intersect(pl, cot_gan), intersect(pl, cot_gan)),")
    assert muc < next(i for i, d in enumerate(ma) if d.startswith("gan <- mice::mice("))
    assert "loai_thieu_ma_cum = sum(!is.na(D[[CH$outcome]]) & is.na(D[[CH$cum]]))," in ma
    assert 'K <- so_cum_ma(dm[[CH$cum]])[["co_ma"]]' in _ma_r(CNR.R_HON_HOP)
    assert 'kq$so_cum <- so_cum_ma(dm[[CH$cum]])[["co_ma"]]' in _ma_r(CNR.R_FIRTH)


# ─────────────────────────────── người thiếu mã cụm ───────────────────────────────
def _thieu_cum(n_thieu=70):
    df = _bo()
    df.loc[: n_thieu - 1, "ban"] = None
    df.loc[: n_thieu - 1, "cho"] = np.nan  # như phiếu không ghép được với dữ liệu bệnh viện
    return df


def test_ty_le_mo_ta_khong_mat_nguoi_thieu_ma_cum():
    kq = P.don_bien(_thieu_cum(), DON)["yeu_to"]["bhyt"]
    assert sum(x["N"] for x in kq["hai_long_theo_muc"].values()) == kq["n"] == 700
    assert kq["cor_tho_loai_thieu_ma_cum"] == 70  # mô hình cần cụm: nói rõ bao nhiêu người không vào


def test_don_bien_cum_rieng_giu_du_nguoi():
    kq = P.don_bien(_thieu_cum(), dict(DON, quy_tac_cum={"thieu_ma": "cum_rieng"}))
    assert "cor_tho_loai_thieu_ma_cum" not in kq["yeu_to"]["bhyt"]
    assert kq["quy_tac_cum"]["so_thieu_ma"] == 70


@can_r
def test_r_gan_da_tri_giu_hoac_bao_nguoi_thieu_ma_cum(tmp_path):
    df = _thieu_cum()
    ch = {"outcome": "g1", "x": "cho", "x_don_vi": 15, "covariates": ["bhyt", "ly_do"], "phan_loai": ["bhyt", "ly_do"],
          "cum": "ban", "bien_the": "thuong", "mi": 3, "hat_giong": 7}
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    bo, _ = _r("thu_tu", ch, df, tmp_path / "a")
    giu, nk = _r("thu_tu", dict(ch, quy_tac_cum={"thieu_ma": "cum_rieng"}), df, tmp_path / "b")
    assert (bo["mi"]["n"], bo["mi"]["loai_thieu_ma_cum"]) == (630, 70)
    assert (giu["mi"]["n"], giu["mi"]["loai_thieu_ma_cum"], giu["mi"]["so_dong_co_thieu"]) == (700, 0, 70)
    assert giu["n"] == bo["n"] == 630  # mô hình ca đủ dữ liệu không đổi: phiếu này vẫn thiếu phơi nhiễm
    assert nk["quy_tac_cum"]["so_thieu_ma"] == 70


@can_r
@pytest.mark.parametrize("loai,them", [("hon_hop", {"nguong_cum": 15}),
                                       ("firth", {"muc_bien_co_epv": 0, "nguong_cum": 15, "so_lap": 200})])
def test_r_nguong_it_cum_chi_dem_cum_co_ma(tmp_path, loai, them):
    """12 cụm thật và 40 người thiếu mã: vẫn là «ít cụm» dù mỗi người thiếu mã nhận một cụm riêng."""
    df = _bo().assign(ban=lambda d: [f"B{i % 12}" for i in range(len(d))], tot=lambda d: (d.g1 >= 4).astype(float))
    df.loc[:39, "ban"] = None
    ch = {"outcome": "g1" if loai == "hon_hop" else "tot", "x": "cho", "x_don_vi": 15, "covariates": ["bhyt"],
          "phan_loai": ["bhyt"], "cum": "ban", "quy_tac_cum": {"thieu_ma": "cum_rieng"}, **them}
    kq, _ = _r(loai, ch, df, tmp_path)
    assert kq["so_cum"] == 12 and kq["n"] == 700
    assert kq["la_phan_tich_chinh" if loai == "hon_hop" else "tham_do"] is True


# ─────────────────────────────── biến nhiều mức trong mô hình gán ───────────────────────────────
@can_r
def test_r_mo_hinh_gan_dung_bien_gia_cho_bien_nhieu_muc(tmp_path):
    """Phơi nhiễm phụ thuộc biến danh nghĩa theo dạng KHÔNG đơn điệu theo mã (chỉ mức 2 cao). Đưa mã vào mô hình gán
    như con số thì giá trị gán ở mức 2 kéo về trung bình chung, tỷ số lệch; dùng biến giả thì gần mô hình đủ dữ liệu."""
    r = np.random.default_rng(11)
    n = 3000
    ld = r.choice([1, 2, 3], n)
    x = r.normal(0, 1, n) + 4.0 * (ld == 2)
    y = np.digitize(-0.8 * x + 3.2 * (ld == 2) + r.logistic(size=n), [-1.5, 0, 1.5]) + 1
    df = pd.DataFrame({"g1": y.astype(float), "x": x, "ld": ld.astype(float),
                       "ban": [f"B{i % 40}" for i in range(n)]})
    ch = {"outcome": "g1", "x": "x", "covariates": ["ld"], "phan_loai": ["ld"], "cum": "ban", "bien_the": "thuong"}
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    day_du, _ = _r("thu_tu", ch, df, tmp_path / "a")
    df2 = df.assign(x=df.x.where(r.random(n) > 0.4))
    kq, _ = _r("thu_tu", dict(ch, mi=10, hat_giong=5), df2, tmp_path / "b")
    lech = abs(math.log(kq["mi"]["x"]["x"]["uoc_luong"]) - math.log(day_du["x"]["x"]["uoc_luong"]))
    assert lech < 0.12, f"hệ số sau gán lệch {lech:.3f} so với bộ đủ dữ liệu"
    assert "biến giả" in kq["mi"]["cach"]


# ─────────────────────────────── chốt biến có/không ở đặc tả ───────────────────────────────
@pytest.fixture
def de_tai(tmp_path):
    d = tmp_path / "gia-lap-tham-chieu"
    d.mkdir()
    dau = '"Variable / Field Name","Form Name","Field Type","Field Label","Choices, Calculations, OR Slider Labels"\n'
    dong = [("bhyt", "radio", "1, Có | 2, Không"), ("hen", "radio", "0, Không | 1, Có"),
            ("nho", "radio", "1, Có nhớ | 2, Không nhớ"), ("ly_do", "radio", "1, Khám mới | 2, Tái khám")]
    (d / f"G5_REDCap_dictionary_{d.name}.csv").write_text(
        dau + "".join(f'"{t}","f","{k}","{t}","{c}"\n' for t, k, c in dong), encoding="utf-8", newline="\n")
    return d


def _pt(i, **ts):
    return {"id": i, "tham_so": ts}


def test_bien_co_khong_chua_khai_tham_chieu_bi_bat(de_tai):
    don = {"loai_bo_sung": "don_bien", "cau_hinh": dict(DON, yeu_to_phan_loai=["bhyt", "hen", "nho", "ly_do"])}
    loi = P.kiem_tham_chieu_co_khong(de_tai, de_tai.name, [
        _pt("DB", **don), _pt("YT", loai_bo_sung="thu_tu", cau_hinh=YEU_TO), _pt("CH", outcome="g1", group="bhyt")])
    assert [x.split(":")[0] for x in loi] == ["DB", "YT", "CH"]
    assert all("«bhyt»" in x and "«Không» so với «Có»" in x for x in loi)
    assert '{"bhyt": 2}' in loi[0] and "biến phái sinh" in loi[2]


def test_da_khai_tham_chieu_thi_dat_ke_ca_giu_nhom_co(de_tai):
    for ma in (1, 2):
        assert P.kiem_tham_chieu_co_khong(de_tai, de_tai.name, [
            _pt("YT", loai_bo_sung="thu_tu", cau_hinh=dict(YEU_TO, tham_chieu={"bhyt": ma}))]) == []


def test_tu_dien_hong_thi_noi_chua_doc_duoc(de_tai, monkeypatch):
    monkeypatch.setattr(P, "_nhan_muc_tu_dien", lambda *_: (_ for _ in ()).throw(ValueError("hỏng")))
    ra = P.kiem_tham_chieu_co_khong(de_tai, de_tai.name, [_pt("CH", outcome="g1", group="bhyt")])
    assert len(ra) == 1 and "không đọc được từ điển" in ra[0]


def test_kiem_dac_ta_goi_chot_bien_co_khong(de_tai):
    """Dây nối thật: `chay_sap_g6 kiem` phải mang lỗi này, không chỉ hàm lẻ."""
    import chay_sap_g6 as CSG  # noqa: PLC0415

    dt = {"nguon_sap": "x.md", "sha256_sap": "0" * 64, "phan_tich": [
        dict(_pt("CH", outcome="g1", group="bhyt", outcome_type="binary"), vai="chinh")]}
    assert any("«Không» so với «Có»" in x for x in CSG.kiem_dac_ta(de_tai, dt, xet_neo=False)["loi"])


# ─────────────────────────────── bản thảo G7 ───────────────────────────────
def test_g7_noi_ro_nhom_tham_chieu_va_so_nguoi_bi_loai():
    ul = {"uoc_luong": 2.1, "ci_95": [1.4, 3.1], "p": 0.001}
    b = {"bien_the": "yeu_to", "n": 630, "so_cum": 20, "x": {"bhyt_1": ul}, "tham_chieu": {"bhyt": 2},
         "mi": {"so_lan_gan": 20, "n": 630, "so_dong_co_thieu": 5, "loai_thieu_ma_cum": 70, "x": {"bhyt_1": ul}}}
    tt = {"dac_ta_phan_tich": {"cau_hinh": dict(YEU_TO, tham_chieu={"bhyt": 2})}}
    van = "\n".join(G7._khoi_bs_thu_tu(b, tt, "G6"))
    assert "Nhóm tham chiếu của các tỷ số trên: `bhyt=2`" in van and "thiếu mã cụm" in van and "70" in van
    b["mi"]["loai_thieu_ma_cum"] = 0
    assert "thiếu mã cụm" not in "\n".join(G7._khoi_bs_thu_tu(b, tt, "G6"))


def test_g7_bang_don_bien_ghi_so_nguoi_khong_vao_mo_hinh():
    b = P.don_bien(_thieu_cum(), dict(DON, tham_chieu={"bhyt": 2}))
    van = "\n".join(G7._khoi_bs_don_bien(b, {}, "G6"))
    assert "Số người thiếu mã cụm không vào mô hình của OR thô" in van
    dong = [x for x in van.splitlines() if x.startswith("| `bhyt=")]
    assert "tham chiếu" in dong[0] and dong[0].startswith("| `bhyt=2`")
