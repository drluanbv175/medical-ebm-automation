# -*- coding: utf-8 -*-
"""Hồi quy Cox theo cụm (24/12/2026). Trước ngày này cột cụm khai kèm mô hình Cox bị bỏ qua (nay đã chặn) rồi bộ máy
dừng, nên đề tài sống còn lấy mẫu theo khoa hay cơ sở không chạy được. Khoá: phương sai sandwich Lin–Wei theo cụm (Lin &
Wei 1989, doi 10.1080/01621459.1989.10478874) và sai số Kaplan–Meier theo cụm khớp số của R `survival` ghim sẵn; hệ số
không đổi; ít cụm thì cảnh báo hoặc báo lỗi; không tính log-rank; hình, đặc tả SAP, SPSS và bản thảo nói cùng một cách
tính. Số R lấy từ `coxph(…, cluster = )`, `survfit(…, cluster = )` trên cùng dữ liệu giả. Không PII."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pytest.importorskip("pandas")
pytest.importorskip("lifelines")

import bieu_do_song_con as SC  # noqa: E402
import cau_noi_spss as SP  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import cox_cach_tinh as CT  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests._du_lieu_ba_nhom import tao  # noqa: E402


def _bang(ba_nhom: bool = False):
    df = tao()
    df["tg"] = np.ceil(df["tg"])  # nhiều người có biến cố cùng lúc
    return df if ba_nhom else df[df["nhom"] != 2].reset_index(drop=True)


def _khop(df, cach: str = "efron", cum=None, cot=("nhom", "x")):
    return CT.khop(df["tg"].to_numpy(), df["bc"].to_numpy(), df[list(cot)].to_numpy(float), cach, cum=cum)


def _se(kq):
    return np.sqrt(np.diag(kq["V"]))


# ───────────────────────────── phương sai: số của R ─────────────────────────────
@pytest.mark.parametrize("cach,he_so,se,se_mo_hinh", [
    ("efron", [1.1741144503, 0.0439687324], [0.1039148052, 0.0484771985], [0.1258777205, 0.0563795532]),
    ("breslow", [1.0758846119, 0.0354955394], [0.0961873993, 0.0454915727], [0.1254600420, 0.0561175946])])
def test_sai_so_theo_cum_khop_r(cach, he_so, se, se_mo_hinh):
    df = _bang()
    kq, thuong = _khop(df, cach, df["cum"]), _khop(df, cach)
    assert kq["so_cum"] == 20
    assert kq["beta"] == pytest.approx(he_so, abs=1e-8) and thuong["beta"] == pytest.approx(kq["beta"], abs=1e-12)
    assert _se(kq) == pytest.approx(se, abs=1e-8)
    assert np.sqrt(np.diag(kq["V_mo_hinh"])) == pytest.approx(se_mo_hinh, abs=1e-8) == _se(thuong)


def test_sai_so_cap_nguoi_benh_khop_r():
    df = _bang()
    assert _se(_khop(df, cum=np.arange(len(df)))) == pytest.approx([0.1225018685, 0.0557611808], abs=1e-8)


def test_phan_du_diem_cong_lai_bang_khong():
    """Tại nghiệm, tổng phần dư điểm của mọi người bằng đạo hàm của log hợp lý, tức bằng 0."""
    df = _bang()
    for cach in ("efron", "breslow"):
        d = CT._DuLieu(df["tg"].to_numpy(), df["bc"].to_numpy(), df[["nhom", "x"]].to_numpy(float), cach)
        b = _khop(df, cach)["beta"] * d.thang
        assert np.abs(d.phan_du_diem(b).sum(axis=0)).max() < 1e-8


def test_so_cum_khong_nhieu_hon_so_he_so_thi_bao_loi():
    df = _bang()
    with pytest.raises(CT.KhongHoiTu, match="2 cụm cho 2 hệ số"):
        _khop(df, cum=np.arange(len(df)) % 2)
    with pytest.raises(ValueError, match="số mã cụm"):
        _khop(df, cum=[1, 2, 3])


# ───────────────────────────── Kaplan–Meier theo cụm ─────────────────────────────
KM_R = {0: {5: (0.6299729404, 0.0301658060, 0.0360458948), 10: (0.4092773126, 0.0357987299, 0.0394020133),
            20: (0.1485818462, 0.0267652915, 0.0315135223)},
        1: {5: (0.2026411812, 0.0269573557, 0.0306678598), 10: (0.0695279126, 0.0158590101, 0.0205984632)}}


def _tai(km: dict, moc: float) -> tuple:
    i = int(np.searchsorted(np.asarray(km["t"]), moc, side="right")) - 1
    return float(km["S"][i]), float(km["S"][i] * np.sqrt(km["V_log_S"][i]))


@pytest.mark.parametrize("nhom", [0, 1])
def test_kaplan_meier_theo_cum_khop_r(nhom):
    d = _bang().query(f"nhom == {nhom}")
    t, e = d["tg"].to_numpy(float), d["bc"].to_numpy(int)
    theo_cum, thuong = SC.kaplan_meier(t, e, cum=d["cum"].to_numpy()), SC.kaplan_meier(t, e)
    tung_nguoi = SC.kaplan_meier(t, e, cum=np.arange(len(d)))
    for moc, (s, se_cum, se) in KM_R[nhom].items():
        assert _tai(theo_cum, moc) == pytest.approx((s, se_cum), abs=1e-8)
        assert _tai(thuong, moc) == pytest.approx((s, se), abs=1e-8)
        assert _tai(tung_nguoi, moc) == pytest.approx((s, se), abs=1e-8), "mỗi người một cụm phải ra đúng Greenwood"


# ───────────────────────────── bảng G6 ─────────────────────────────
def _sv(df, **them):
    return RSA.survival_model(df, "tg", "bc", "nhom", ["x"], **them)


def test_bang_cox_theo_cum():
    df = _bang()
    cum, thuong = _sv(df, cluster_col="cum"), _sv(df)
    assert cum["adjusted"]["HR"] == thuong["adjusted"]["HR"] == 3.235
    assert cum["adjusted"]["CI_95"] == pytest.approx([3.235 * np.exp(-1.96 * 0.10391), 3.235 * np.exp(1.96 * 0.10391)],
                                                     abs=2e-3)
    assert {k: cum["cum"][k] for k in ("cot", "so_cum")} == {"cot": "cum", "so_cum": 20} and "cum" not in thuong
    assert cum["cum"]["co_nho_nhat"] == df["cum"].value_counts().min()
    assert "sandwich theo cụm" in cum["cach_tinh"] and "chỉ có 20 cụm" in cum["canh_bao_cum"]
    nguoi = _sv(df, vung_ca_nhan=True)
    assert "cấp người bệnh" in nguoi["cach_tinh"] and "canh_bao_cum" not in nguoi


def test_ba_nhom_wald_chung_theo_cum():
    """Kiểm định chung và HR từng cặp cùng dùng ma trận phương sai theo cụm (R: vcov(coxph(…, cluster = )))."""
    df = _bang(ba_nhom=True)
    V = np.array([[0.00780095721, 0.003922139388], [0.003922139388, 0.006890926121]])
    b = np.array([1.1290658658, 0.0273330456])
    kq = _sv(df, cluster_col="cum", nhom_phan_loai=True)["adjusted"]
    assert kq["wald_chung"]["chi2"] == pytest.approx(float(b @ np.linalg.solve(V, b)), abs=0.01)
    hr = {(str(c["nhom"]), str(c["chuan"])): c for c in kq["cap"]}
    c = next(v for k, v in hr.items() if k[0].startswith("1") and k[1].startswith("0"))
    assert c["HR"] == pytest.approx(3.093, abs=1e-3) and c["CI_95"] == pytest.approx([2.6012, 3.677], abs=1e-3)


def test_nhieu_cum_thi_khong_canh_bao():
    df = _bang().assign(cum=lambda x: np.arange(len(x)) % 80)
    assert "canh_bao_cum" not in _sv(df, cluster_col="cum")


def test_kaplan_meier_cua_bang_theo_cum_khong_co_log_rank():
    df = _bang()
    km = RSA.kaplan_meier_summary(df, "tg", "bc", "nhom", cluster_col="cum")
    thuong = RSA.kaplan_meier_summary(df, "tg", "bc", "nhom")
    assert "logrank_p" not in km and "độc lập" in km["logrank_khong_tinh"] and "logrank_p" in thuong
    a, b = km["nguy_co_tich_luy"], thuong["nguy_co_tich_luy"]
    assert a["hieu"]["uoc_luong"] == b["hieu"]["uoc_luong"] and a["hieu"]["CI_95"] != b["hieu"]["CI_95"]


# ───────────────────────────── hình ─────────────────────────────
def test_hinh_cung_khoang_tin_cay_voi_bang():
    """Hình in HR kèm KTC: phải là số theo cụm của bảng G6, không phải số của mô hình coi mọi người độc lập."""
    df = _bang()
    tho = _sv(df, cluster_col="cum")["crude"]
    ra = SC.cox_nhom(df["tg"].to_numpy(float), df["bc"].to_numpy(int), df["nhom"].astype(str).to_numpy(dtype=object),
                     cum=df["cum"].to_numpy())
    assert [round(float(v), 3) for v in ra["hr"]["1"]["ktc"]] == tho["CI_95"], (ra, tho)


@pytest.mark.parametrize("quy_tac,so_nguoi,so_cum", [(None, 390, 20), ({"toi_thieu": 500}, 400, 400),
                                                       ({"thieu_ma": "cum_rieng"}, 400, 30)])
def test_hinh_dung_cot_cum_hieu_luc_nhu_bang(tmp_path, monkeypatch, quy_tac, so_nguoi, so_cum):
    """Mười người thiếu mã cụm. Không quy tắc ⇒ họ không vào phân tích theo cụm; quy tắc ít cụm chuyển về cấp người
    bệnh ⇒ họ vẫn ở trong hình (từng bị bỏ khỏi hình mà không bị bỏ khỏi bảng); cụm riêng ⇒ mỗi người một cụm."""
    import hinh_g6 as HG  # noqa: PLC0415

    df, goi = _bang(), []
    df["cum"] = df["cum"].astype(object)
    df.loc[df.index[:10], "cum"] = None
    monkeypatch.setattr(SC, "ve_km", lambda t, e, g, dich, **kw: goi.append((len(t), len(set(kw["cum"])))))
    ts = {"time": "tg", "event": "bc", "group": "nhom", "cot_cum": "cum"}
    if quy_tac:
        ts["quy_tac_cum"] = quy_tac
    HG.hinh_cua_phan_tich("ST", {"id": "P1", "vai": "phu", "tham_so": ts}, tmp_path, lambda _s, cot, _l: df[cot].copy())
    assert goi == [(so_nguoi, so_cum)]


# ───────────────────────────── đặc tả SAP ─────────────────────────────
@pytest.mark.parametrize("quy_tac,chan", [(None, False), ({"toi_thieu": 10}, False), ("luon", True)])
def test_dac_ta_cox_co_cum_duoc_chay(tmp_path, quy_tac, chan):
    luon = {"kieu": "luon_theo_cum", "thieu_ma": "cum_mot_nguoi", "g_toi_thieu_dien_giai": 10, "ty_le_lon_nhat": 0.5,
            "bien_gan_cum": []}
    ts = {"time": "tg", "event": "bc", "group": "nhom", "covariates": ["x"], "cot_cum": "cum"}
    if quy_tac:
        ts["quy_tac_cum"] = luon if quy_tac == "luon" else quy_tac
    loi = CS6.kiem_dac_ta(tmp_path, {"phan_tich": [{"id": "P1", "vai": "chinh", "tham_so": ts}]}, xet_neo=False)["loi"]
    assert any(CS6.COX_LUON_THEO_CUM in x for x in loi) is chan, loi


# ───────────────────────────── SPSS ─────────────────────────────
def test_spss_chi_so_ty_so_nguy_co_khi_theo_cum():
    """COXREG không có phương sai theo cụm: HR giống mà KTC khác thì không phải «lệch», và phép so phải nói rõ."""
    he_so = {"nhom": {"uoc_luong": 3.235, "ci": [2.53, 4.14], "p": 0.0}}
    tom = {"dac_ta_phan_tich": {"group": "nhom"}, "survival": {
        "cum": {"cot": "cum", "so_cum": 20}, "adjusted": {"HR": 3.235, "CI_95": [2.639, 3.966], "p": 0.0}}}
    dong = [x for x in SP.doi_chieu(tom, {"song_con_hieu_chinh": {"he_so": he_so}}) if "hiệu chỉnh" in x["muc"]]
    assert dong and dong[0]["trang_thai"] == "khop" and "chỉ so HR" in dong[0]["ghi_chu"]
    tom["survival"].pop("cum")
    dong = [x for x in SP.doi_chieu(tom, {"song_con_hieu_chinh": {"he_so": he_so}}) if "hiệu chỉnh" in x["muc"]]
    assert dong[0]["trang_thai"] != "khop", "không khai cụm mà KTC khác thì phải báo"


# ───────────────────────────── bản thảo ─────────────────────────────
def test_ban_thao_noi_so_cum_va_vi_sao_khong_co_log_rank():
    df = _bang()
    sv = _sv(df, cluster_col="cum")
    chu = "\n".join(G7._khoi_cox_g6(sv))
    assert "tính theo cụm `cum`: 20 cụm" in chu and "cụm nhỏ nhất" in chu
    assert "THỐNG KÊ VIÊN — G6 cảnh báo số cụm" in chu
    km = RSA.kaplan_meier_summary(df, "tg", "bc", "nhom", cluster_col="cum")
    chu = "\n".join(G7._khoi_kaplan_meier_g6(km))
    assert "Không tính phép kiểm log-rank" in chu and "Log-rank: p" not in chu
    thuong = "\n".join(G7._khoi_cox_g6(_sv(df)))
    assert "cụm" not in thuong
    nguoi = "\n".join(G7._khoi_cox_g6(_sv(df, vung_ca_nhan=True)))
    assert "sai số chuẩn sandwich cấp người bệnh" in nguoi and "tính theo cụm" not in nguoi


def test_ban_thao_gan_da_tri_noi_so_cum():
    mi = {"model": "cox_mi", "n_imputations": 20, "n_events": 90, "cluster": {"cot": "khoa", "so_cum": 24}}
    assert "theo cụm `khoa` (24 cụm)" in "\n".join(G7._dong_mi_cox_g7({}, mi))
    assert "cụm" not in "\n".join(G7._dong_mi_cox_g7({}, {k: v for k, v in mi.items() if k != "cluster"}))


# ───────────────────────────── script R tái lập ─────────────────────────────
@pytest.mark.parametrize("kw,co,khong", [
    ({"cot_cum": "khoa"}, ["cluster = cum_pt", "data <- data[!is.na(data$cum_pt), ]"], ["survdiff", "thieu_"]),
    ({"cot_cum": "khoa", "cum_rieng": True}, ["cluster = cum_pt", "thieu_"], ["survdiff", "data <- data[!is.na"]),
    ({"cap_nguoi": True}, ["robust = TRUE", "survdiff"], ["cum_pt <-", "cluster ="]),
    ({}, ["survdiff"], ["robust", "cum_pt <-", "cluster ="])])
def test_script_r_tai_lap_cung_cach_tinh(kw, co, khong):
    """Script đưa cho người đọc tái lập phải tính đúng phương sai đã báo, không phải mô hình coi mọi người độc lập."""
    r = RSA._generate_r_script_survival("ST", "G6", "tg", "bc", "nhom", ["x"], **kw)
    assert all(x in r for x in co) and not [x for x in khong if x in r], r
    # dòng Kaplan–Meier cũng có «cluster = cum_pt» nên phải xét từng lời gọi: mô hình nào cũng mang đúng phương sai
    can = "cluster = cum_pt" if kw.get("cot_cum") else "robust = TRUE" if kw.get("cap_nguoi") else ""
    dong_cox = [d for d in r.splitlines() if "coxph(" in d and not d.lstrip().startswith("#")]
    assert len(dong_cox) >= 2 and not [d for d in dong_cox if can not in d], dong_cox


@pytest.mark.parametrize("quy_tac,co_dong", [(None, False), ('{"thieu_ma": "cum_rieng"}', True)])
def test_cli_script_r_giu_nguoi_thieu_ma_khi_ke_hoach_cho_ho_thanh_cum_rieng(tmp_path, monkeypatch, quy_tac, co_dong):
    """Đi qua dòng lệnh thật: SAP cho mỗi người thiếu mã thành một cụm thì script tái lập cũng phải giữ họ."""
    from tests.test_gan_da_tri_cox_20261224 import _chay  # noqa: PLC0415

    df = _bang().rename(columns={"nhom": "g"})
    df["x2"], df["x3"] = np.random.default_rng(1).normal(size=len(df)), np.random.default_rng(2).normal(size=len(df))
    df["cum"] = df["cum"].astype(object)
    df.loc[df.index[:10], "cum"] = None
    kq, _d, chu = _chay(tmp_path, monkeypatch, df, "--time", "tg", "--event", "bc", "--n-imputations", "0", "--cot-cum",
                     "cum", *(["--quy-tac-cum", quy_tac] if quy_tac else []))
    assert "ma" not in kq, chu
    r = next(tmp_path.rglob("G6_survival_syntax.R")).read_text(encoding="utf-8")
    assert ("thieu_" in r) is co_dong and ("data <- data[!is.na(data$cum_pt), ]" in r) is not co_dong
    assert kq["survival"]["n"] == (400 if co_dong else 390)
