# -*- coding: utf-8 -*-
"""ĐỒNG THUẬN hai phương pháp đo ở G6 (06/12/2026, phần B M5 đánh giá cổng G6): loại phân tích `dong_thuan` của
phan_tich_thiet_ke_dac_thu.

Bộ máy `mo_hinh_dong_thuan.py`: Bland–Altman — độ chệch + KTC (t, n − 1), giới hạn đồng thuận 95% = độ chệch ±
1,96·ĐLC + KTC (SE ≈ √(3s²/n)), chệch tỷ lệ (hồi quy hiệu theo trung bình), Shapiro–Wilk của hiệu (Bland & Altman
1986 PMID 2868172; 1999 PMID 10501650) — và ICC(A,1) đồng thuận tuyệt đối hai chiều ngẫu nhiên (Shrout & Fleiss 1979
PMID 18839484), xếp loại Koo & Li 2016 (PMID 27330520) theo KTC. Số tham chiếu dưới đây đo 06/12/2026 bằng một kịch
bản R ĐỘC LẬP với bộ máy (mean/sd/qt, lm(d ~ m), shapiro.test, irr::icc twoway/agreement/single) trên đúng dữ liệu
`_sinh`; SPSS 31 (DESCRIPTIVES + REGRESSION + RELIABILITY /ICC=MODEL(RANDOM) TYPE(ABSOLUTE)) khớp 8 đại lượng trên
bộ A. Dữ liệu sinh xác định — không PII.
Nối: chay_sap_g6 (tham số, chỉ mục), hợp đồng SAP (họ «dong_thuan» độc quyền), cổng G6 (G6-AUTO-09 + G6-AUTO-15),
Bảng 1, biểu đồ Bland–Altman (`bieu_do_do_luong.py` dùng chung hàm).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bieu_do_do_luong as BD  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_dong_thuan as MDT  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "dong_thuan"
TS = {"phuong_phap_a": "may_a", "phuong_phap_b": "may_b"}
TOL = 1e-10  # lệch tương đối (chia max(1, |x|)) cho phép so với R


def _sinh(n: int, hat: int, ty_le: bool = False):
    """Giá trị thật t ~ N(100, 15); máy A = t + N(0, 3); máy B = t + 1,5 + N(0, 3) — hoặc 1,15·t − 15 + N(0, 3) khi
    `ty_le` (chệch tỷ lệ). Làm tròn 6 chữ số như tệp CSV mà kịch bản R tham chiếu đã đọc. Dữ liệu GIẢ LẬP — không
    PII."""
    import numpy as np

    rng = np.random.default_rng(hat)
    t = rng.normal(100, 15, n)
    a = t + rng.normal(0, 3, n)
    b = (1.15 * t - 15 if ty_le else t + 1.5) + rng.normal(0, 3, n)
    return [{"ma": i + 1, "may_a": round(float(x), 6), "may_b": round(float(y), 6)}
            for i, (x, y) in enumerate(zip(a, b))]


R_A = {  # _sinh(80, 21)
    "bias": -1.337145387499999, "bias_ktc_duoi": -2.1150061430712035, "bias_ktc_tren": -0.5592846319287944,
    "dlc": 3.49538916883626, "loa_duoi": -8.188108158419068, "loa_duoi_ktc_duoi": -9.53540250828231,
    "loa_duoi_ktc_tren": -6.840813808555826, "loa_tren": 5.51381738341907, "loa_tren_ktc_duoi": 4.166523033555828,
    "loa_tren_ktc_tren": 6.861111733282312, "chech_do_doc": 0.00977454973545538, "chech_se": 0.029953329025843686,
    "chech_p": 0.745051689554771, "icc": 0.9611348972525651, "icc_duoi": 0.9320447062394367,
    "icc_tren": 0.9767723463572185, "sw_w": 0.986226017164901, "sw_p": 0.5489151161560208}
R_B = {  # _sinh(60, 22, ty_le=True) — chệch tỷ lệ
    "bias": 0.05840811666666727, "bias_ktc_duoi": -1.0712853318541513, "bias_ktc_tren": 1.1881015651874858,
    "dlc": 4.373107464766724, "loa_duoi": -8.51288251427611, "loa_duoi_ktc_duoi": -10.469568964091865,
    "loa_duoi_ktc_tren": -6.556196064460357, "loa_tren": 8.629698747609446, "loa_tren_ktc_duoi": 6.673012297793692,
    "loa_tren_ktc_tren": 10.5863851974252, "chech_do_doc": -0.10680594331179753, "chech_se": 0.02601822177744791,
    "chech_p": 0.00012811571095698674, "icc": 0.975384034499074, "icc_duoi": 0.9591254559720653,
    "icc_tren": 0.9852237677398752, "sw_w": 0.969002545771267, "sw_p": 0.13038572258288325}
R_C = {  # _sinh(12, 23) — mẫu nhỏ, KTC rộng
    "bias": -2.4213245, "bias_ktc_duoi": -5.818376395187979, "bias_ktc_tren": 0.9757273951879788,
    "dlc": 5.346575329175546, "loa_duoi": -12.90061214518407, "loa_duoi_ktc_duoi": -18.784478623597792,
    "loa_duoi_ktc_tren": -7.016745666770347, "loa_tren": 8.057963145184072, "loa_tren_ktc_duoi": 2.1740966667703487,
    "loa_tren_ktc_tren": 13.941829623597794, "chech_do_doc": 0.04641397010876813, "chech_se": 0.10341250941457739,
    "chech_p": 0.6631283009304338, "icc": 0.9408175276742035, "icc_duoi": 0.8076590548597867,
    "icc_tren": 0.9826170839720866, "sw_w": 0.9093303479315593, "sw_p": 0.20917044246249128}


def _gan(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


@pytest.mark.parametrize("ten, hang, r", [
    ("A", _sinh(80, 21), R_A),
    ("B_chech_ty_le", _sinh(60, 22, ty_le=True), R_B),
    ("C_mau_nho", _sinh(12, 23), R_C),
])
def test_khop_so_tham_chieu_r(ten, hang, r):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, TS))
    lech = {k: (py.get(k), v) for k, v in r.items() if k not in py or not _gan(py[k], v)}
    assert not lech, (ten, lech)
    assert py["n"] == len(hang) and set(py) == {*r, "n"}


def test_ket_qua_day_du_va_uoc_luong_chinh():
    import numpy as np

    h = _sinh(80, 21)
    kq = P.tinh(L, h, TS)
    a, b = np.array([r["may_a"] for r in h]), np.array([r["may_b"] for r in h])
    d = a - b
    assert kq["chieu_hieu"] == "may_a − may_b" and kq["cot"] == TS and kq["n"] == 80
    assert _gan(kq["mo_ta"]["a"]["tb"], a.mean(), 1e-12) and _gan(kq["mo_ta"]["b"]["dlc"], b.std(ddof=1), 1e-12)
    s = kq["dlc_hieu"]
    assert _gan(s, d.std(ddof=1), 1e-12) and _gan(kq["do_chech"]["uoc"], d.mean(), 1e-12)
    gd, gt = kq["gioi_han_dong_thuan"]["duoi"], kq["gioi_han_dong_thuan"]["tren"]
    assert _gan(gd["uoc"], d.mean() - 1.96 * s, 1e-12) and _gan(gt["uoc"], d.mean() + 1.96 * s, 1e-12)
    # KTC của giới hạn đối xứng quanh giới hạn, cùng nửa độ rộng t·√(3s²/n)
    assert _gan(gt["ci_95"][1] - gt["uoc"], gd["uoc"] - gd["ci_95"][0], 1e-12)
    ngoai = int(((d < gd["uoc"]) | (d > gt["uoc"])).sum())
    assert kq["ngoai_gioi_han"] == {"so": ngoai, "ty_le": ngoai / 80} and ngoai == 3
    assert int((d < gd["uoc"]).sum()) == 2 and int((d > gt["uoc"]).sum()) == 1  # cả hai phía đều được đếm
    from scipy import stats

    ct, t2 = kq["chech_ty_le"], float(stats.t.ppf(0.975, 78))  # KTC độ dốc: t với n − 2 bậc tự do
    assert _gan(ct["ci_95"][0], ct["do_doc"] - t2 * ct["se"], 1e-12)
    assert _gan(ct["ci_95"][1], ct["do_doc"] + t2 * ct["se"], 1e-12)
    assert kq["icc"]["xep_loai"] == {"uoc": "rất tốt", "duoi": "rất tốt", "tren": "rất tốt"}
    assert kq["icc"]["mo_hinh"] == "hai chiều ngẫu nhiên" and kq["icc"]["kieu"] == "đồng thuận tuyệt đối"
    assert kq["nguong_lam_sang"] is None and kq["chuan_hieu"]["p"] > 0.05 and not kq["canh_bao"]
    # mẫu nhỏ: cận dưới KTC của ICC rơi xuống «tốt» — xếp loại đọc theo KTC (Koo & Li 2016), không theo ước lượng điểm
    kq = P.tinh(L, _sinh(12, 23), TS)
    assert kq["icc"]["xep_loai"] == {"uoc": "rất tốt", "duoi": "tốt", "tren": "rất tốt"}


def test_lech_hang_dinh_tuong_quan_cao_nhung_khong_dong_thuan():
    """Hai máy lệch nhau ~10 đơn vị: tương quan Pearson ≈ 1 nhưng độ chệch ≈ −10 và ICC đồng thuận thấp hơn rõ — vì
    thế bộ máy không báo hệ số tương quan (Bland & Altman 1986)."""
    import numpy as np

    rng = np.random.default_rng(7)
    t = rng.normal(100, 15, 100)
    h = [{"may_a": float(x), "may_b": float(x + 10 + e)} for x, e in zip(t, rng.normal(0, 0.5, 100))]
    kq = P.tinh(L, h, TS)
    r = np.corrcoef([x["may_a"] for x in h], [x["may_b"] for x in h])[0, 1]
    assert r > 0.99 and kq["icc"]["uoc"] < 0.9 and _gan(kq["do_chech"]["uoc"], -10, 0.02)
    assert not any("tuong_quan" in k or "pearson" in k for k in kq)


def test_canh_bao_chech_ty_le_va_gia_dinh_chan():
    kq = P.tinh(L, _sinh(60, 22, ty_le=True), TS)
    assert kq["chech_ty_le"]["p"] < 0.001 and kq["chech_ty_le"]["ci_95"][1] < 0
    assert any(c.startswith("chệch tỷ lệ: độ dốc") and "bộ máy không tự đổi phương pháp" in c
               for c in kq["canh_bao"]), kq["canh_bao"]
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert kiem["chech_ty_le"]["ket_qua"] == "vi_pham" and "p = 0,0001" in kiem["chech_ty_le"]["gia_tri"]
    assert GD.phan_quyet(list(kiem.values()), None)[0] is False


def test_hieu_khong_chuan_chi_canh_bao_khong_chan():
    import numpy as np

    rng = np.random.default_rng(30)
    t = rng.normal(100, 15, 100)
    h = [{"may_a": float(x + e), "may_b": float(x + f)}
         for x, e, f in zip(t, rng.normal(0, 1, 100), rng.exponential(4, 100))]
    kq = P.tinh(L, h, TS)
    assert kq["chuan_hieu"]["p"] < 0.001 and kq["chech_ty_le"]["p"] >= 0.05
    assert any("không phân phối chuẩn" in c for c in kq["canh_bao"]), kq["canh_bao"]
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert kiem["chuan_hieu"]["ket_qua"] == "thong_tin" and "p < 0,0001" in kiem["chuan_hieu"]["gia_tri"]
    assert GD.phan_quyet(list(kiem.values()), None)[0] is True


@pytest.mark.parametrize("delta, gioi_han, ktc", [(10, True, True), (9, True, False), (6, False, False)])
def test_nguong_lam_sang_so_gioi_han_va_ktc(delta, gioi_han, ktc):
    """Bộ A: giới hạn −8,19 … 5,51; cận ngoài KTC −9,54 … 6,86."""
    kq = P.tinh(L, _sinh(80, 21), {**TS, "nguong_lam_sang": delta})
    assert kq["nguong_lam_sang"] == {"delta": float(delta), "gioi_han_trong_nguong": gioi_han, "ktc_trong_nguong": ktc}
    md = P.md_ket_qua("S", "G6", L, kq, None)
    assert f"giới hạn đồng thuận {'NẰM TRONG' if gioi_han else 'VƯỢT'} ngưỡng" in md
    assert f"cận ngoài KTC của giới hạn {'nằm trong' if ktc else 'vượt'} ngưỡng" in md


def _sua(h, i, **kw):
    h = [dict(r) for r in h]
    h[i] |= kw
    return h


_H = _sinh(30, 5)


@pytest.mark.parametrize("hang, ts, mau", [
    (_H, {**TS, "phuong_phap_b": "may_a"}, "cùng một cột"),
    (_H, {**TS, "nguong_lam_sang": 0}, "phải > 0"),
    (_H, {**TS, "nguong_lam_sang": -2}, "phải > 0"),
    (_sua(_H, 3, may_a="ba"), TS, r"dòng 4: «may_a» phải là số"),
    (_sua(_H, 3, may_b=None), TS, r"dòng 4: «may_b» phải là số"),
    (_sua(_H, 0, may_b=float("inf")), TS, r"dòng 1: «may_b» không hữu hạn"),
    (_H[:2], TS, "ít nhất 3 đối tượng"),
    ([r | {"may_b": r["may_a"] + 2} for r in _H], TS, r"không biến thiên \(ĐLC = 0\)"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau):  # P.tinh bọc lỗi của bộ máy (MDT.TuChoi) thành P.TuChoi
        P.tinh(L, hang, ts)


def test_bieu_do_bland_altman_dung_chung_bo_may_giu_giao_dien_cu():
    a, b = [r["may_a"] for r in _sinh(80, 21)], [r["may_b"] for r in _sinh(80, 21)]
    bd = BD.bland_altman(a, b)
    assert bd == MDT.bland_altman(a, b)
    assert {"n", "bias", "dlc", "bias_ktc", "loa", "loa_duoi_ktc", "loa_tren_ktc", "trung_binh", "hieu_so",
            "chech_ty_le", "ngoai_loa"} <= set(bd) and {"do_doc", "p"} <= set(bd["chech_ty_le"])
    assert _gan(bd["bias"], R_A["bias"]) and _gan(bd["loa"][1], R_A["loa_tren"])
    with pytest.raises(BD.LoiBieuDo, match="≥ 3 cặp"):
        BD.bland_altman([1.0, 2.0], [1.0, 2.5])
    with pytest.raises(BD.LoiBieuDo, match="cùng độ dài"):
        BD.bland_altman([1.0, 2.0, 3.0], [1.0, 2.5])


def test_gia_dinh_dat_thong_tin_chua_do():
    kq = P.tinh(L, _sinh(80, 21), TS)
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert set(kiem) == {"chech_ty_le", "chuan_hieu", "ngoai_gioi_han"} and {k["ho"] for k in kiem.values()} == {L}
    assert kiem["chech_ty_le"]["ket_qua"] == "dat" and kiem["chuan_hieu"]["ket_qua"] == "dat"
    assert kiem["ngoai_gioi_han"]["ket_qua"] == "thong_tin" and kiem["ngoai_gioi_han"]["gia_tri"] == "3/80"
    assert GD.phan_quyet(list(kiem.values()), None)[0] is True
    # thiếu kiểm định ⇒ chưa đo (không bao giờ đạt); Shapiro không áp dụng (n > 5000) ⇒ thông tin
    for bo in ("chech_ty_le", "chuan_hieu"):
        dt = {k: v for k, v in kq.items() if k != bo}
        assert {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": dt})}[bo]["ket_qua"] == "chua_do"
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq | {"chuan_hieu": None}})}
    assert kiem["chuan_hieu"]["ket_qua"] == "thong_tin" and "n > 5000" in kiem["chuan_hieu"]["ghi_chu"]


def test_trinh_bay_ket_qua():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(80, 21), TS), None)
    for x in ("80 đối tượng, mỗi đối tượng đo bằng cả hai phương pháp; hiệu = may_a − may_b",
              "| A — «may_a» | 100,053 | 13,383 |", "**Bland–Altman**",
              "| Độ chệch (TB hiệu) **(ước lượng chính)** | -1,337 | -2,115 đến -0,559 |",
              "| Giới hạn đồng thuận dưới (độ chệch − 1,96·ĐLC) | -8,188 | -9,535 đến -6,841 |",
              "| Giới hạn đồng thuận trên (độ chệch + 1,96·ĐLC) | 5,514 | 4,167 đến 6,861 |",
              "(p = 0,7451) |", "3/80 hiệu nằm ngoài giới hạn đồng thuận", "Shapiro–Wilk W = 0,9862, p = 0,5489",
              "ICC(A,1) đồng thuận tuyệt đối, hai chiều ngẫu nhiên, một lần đo: 0,961 (KTC 95% 0,932 đến 0,977); "
              "xếp loại Koo & Li theo KTC: rất tốt đến rất tốt",
              "2868172", "10501650", "18839484", "27330520", "Cần bác sĩ kiểm chứng"):
        assert x in md, x
    assert "Ngưỡng chấp nhận lâm sàng" not in md and "Cảnh báo" not in md
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(60, 22, ty_le=True), TS), None)
    assert "- Cảnh báo: chệch tỷ lệ: độ dốc của hiệu theo trung bình -0,107 (p < 0,001)" in md


def test_cu_phap_r_va_spss(tmp_path):
    r = P.kich_ban_r(L, TS, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ('a <- as.numeric(df[["may_a"]]); b <- as.numeric(df[["may_b"]]); d <- a - b',
              "se <- sqrt(3 * s^2 / n)", "tq <- qt(0.975, n - 1)", 'ifelse(k == "duoi", -1.96, 1.96)',
              "summary(lm(d ~ m))$coefficients", 'ghi("chech_p", f[2, 4])',
              'irr::icc(cbind(a, b), model = "twoway", type = "agreement", unit = "single")',
              "if (n <= 5000) { sw <- shapiro.test(d)"):
        assert x in r, x
    sps = P.kich_ban_spss(L, TS, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "/VARIABLES=may_a F20.10 may_b F20.10.", "COMPUTE dt_d = may_a - may_b.",
              "COMPUTE dt_m = (may_a + may_b) / 2.", "DESCRIPTIVES VARIABLES=dt_d /STATISTICS=MEAN STDDEV.",
              "REGRESSION /DEPENDENT dt_d /METHOD=ENTER dt_m.",
              "RELIABILITY /VARIABLES=may_a may_b /SCALE('dong_thuan') ALL /MODEL=ALPHA",
              "/ICC=MODEL(RANDOM) TYPE(ABSOLUTE) CIN=95 TESTVAL=0.", "'Intraclass Correlation Coefficient'",
              "OMSEND."):
        assert x in sps, x
    assert L in P.LOAI_OXML


def test_so_doi_chieu_la_so_python_thuan():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(80, 21), TS))
    assert all(type(v) in (int, float) for v in py.values())


def test_spss_chi_doi_chieu_dai_luong_spss_bao_cao():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(80, 21), TS))
    ds = set(P.dai_luong_spss(L, py))
    assert ds == {"bias", "dlc", "chech_do_doc", "chech_se", "chech_p", "icc", "icc_duoi", "icc_tren"}
    # giới hạn đồng thuận + KTC (SPSS không có thủ tục Bland–Altman gốc), Shapiro–Wilk, n — chỉ R
    assert {"loa_duoi", "loa_tren_ktc_tren", "bias_ktc_duoi", "sw_w", "sw_p", "n"} <= set(py) - ds


# Rút gọn từ OXML THẬT của SPSS 31 trên bộ A (06/12/2026) — giữ đúng lồng dimension/group/category
_OXML = """<?xml version="1.0" encoding="UTF-8"?>
<outputTree xmlns="http://www.ibm.com/software/analytics/spss/xml/oms">
<command command="Descriptives" text="Descriptives">
 <pivotTable subType="Descriptive Statistics" text="Descriptive Statistics"><dimension axis="row" text="Variables">
  <category text="dt_d" varName="dt_d" variable="true"><dimension axis="column" text="Statistics">
   <category text="N"><cell number="80" text="80"/></category>
   <category text="Mean"><cell decimals="4" number="-1.3371453875" text="-1.3371"/></category>
   <category text="Std. Deviation"><cell decimals="5" number="3.4953891688363" text="3.49539"/></category>
  </dimension></category>
  <category text="Valid N (listwise)"><dimension axis="column" text="Statistics">
   <category text="N"><cell number="80" text="80"/></category></dimension></category>
 </dimension></pivotTable>
</command>
<command command="Regression" text="Regression">
 <pivotTable subType="Coefficients" text="Coefficients"><dimension axis="row" text="Model">
 <category number="1" text="1">
  <dimension axis="row" text="Variables">
   <category text="(Constant)"><dimension axis="column" text="Statistics"><group text="Unstandardized Coefficients">
    <category text="B"><cell number="-2.321654700202"/></category>
    <category text="Std. Error"><cell number="3.0424428336052"/></category></group>
    <category text="Sig."><cell number="0.4477121214414"/></category></dimension></category>
   <category text="dt_m" varName="dt_m" variable="true"><dimension axis="column" text="Statistics">
    <group text="Unstandardized Coefficients">
     <category text="B"><cell number="0.0097745497354553"/></category>
     <category text="Std. Error"><cell number="0.029953329025844"/></category></group>
    <group text="Standardized Coefficients"><category text="Beta"><cell number="0.036923945953228"/></category></group>
    <category text="t"><cell number="0.32632598957605"/></category>
    <category text="Sig."><cell number="0.74505168955477"/></category></dimension></category>
  </dimension></category></dimension></pivotTable>
</command>
<command command="Reliability" text="Reliability"><heading text="Scale: dong_thuan">
 <pivotTable subType="Intraclass Correlation Coefficient" text="Intraclass Correlation Coefficient">
  <dimension axis="row" text="Measures">
   <category text="Single Measures"><dimension axis="column" text="Statistics">
    <category text="Intraclass Correlation"><footnote><note text="Type A"/></footnote>
     <cell number="0.96113489725259"><footnote><note text="estimator"/></footnote></cell></category>
    <group text="95% Confidence Interval">
     <category text="Lower Bound"><cell number="0.93204470623952"/></category>
     <category text="Upper Bound"><cell number="0.9767723463531"/></category></group>
    <group text="F Test with True Value 0"><category text="Value"><cell number="57.079831581259"/></category>
     <category text="Sig"><cell number="2.9511111484378e-48"/></category></group></dimension></category>
   <category text="Average Measures"><dimension axis="column" text="Statistics">
    <category text="Intraclass Correlation"><cell number="0.98018234094867"/></category>
    <group text="95% Confidence Interval">
     <category text="Lower Bound"><cell number="0.9648272663976"/></category>
     <category text="Upper Bound"><cell number="0.98824970731215"/></category></group></dimension></category>
  </dimension></pivotTable>
</heading></command>
</outputTree>
"""


def test_doc_oxml_dong_thuan(tmp_path):
    """Hàng dt_d ⇒ bias/dlc; hàng dt_m (lồng trong «Model 1») ⇒ chệch tỷ lệ — không lấy «(Constant)»; «Single
    Measures» ⇒ ICC + KTC — không lấy «Average Measures»; ô đọc theo NHÃN cột; hàng thiếu ⇒ không có khoá, không gán
    0."""
    p = tmp_path / "kq.xml"
    p.write_text(_OXML, encoding="utf-8", newline="\n")
    ra = P._doc_kq_spss(p, L)
    assert ra == {"bias": -1.3371453875, "dlc": 3.4953891688363, "chech_do_doc": 0.0097745497354553,
                  "chech_se": 0.029953329025844, "chech_p": 0.74505168955477, "icc": 0.96113489725259,
                  "icc_duoi": 0.93204470623952, "icc_tren": 0.9767723463531}
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(80, 21), TS))
    assert all(_gan(ra[k], py[k], 1e-9) for k in ra)  # SPSS thật khớp Python trên đúng dữ liệu này
    p.write_text(_OXML.replace('text="Single Measures"', 'text="Single X"'), encoding="utf-8", newline="\n")
    assert not {"icc", "icc_duoi", "icc_tren"} & set(P._doc_kq_spss(p, L))


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "suppressMessages(library(irr)); stopifnot(exists('icc'))"],
                              capture_output=True, timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R (irr)")
@pytest.mark.parametrize("ten, hang", [("A", _sinh(80, 21)), ("B_chech_ty_le", _sinh(60, 22, ty_le=True))])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, TS))
    kc = P.kiem_cheo(L, TS, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert kc["phan_mem"]["r"]["so_dai_luong"] == len(py)
    assert (tmp_path / "r" / "G6_dong_thuan.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])
        assert kc["phan_mem"]["spss"]["so_dai_luong"] == 8
        assert (tmp_path / "spss" / "G6_dong_thuan.sps").is_file()


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch ICC ⇒ LECH; thiếu cận trên KTC giới hạn đồng thuận ⇒ LECH (thiếu đại lượng)."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _sinh(80, 21)
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS))
    lech, bo = {}, set()

    def r_gia(cmd, **kw):
        so = {k: v for k, v in {**py, **lech}.items() if k not in bo}
        (Path(kw["cwd"]) / "r_kq.txt").write_text("".join(f"{k}={v!r}\n" for k, v in so.items()), encoding="utf-8",
                                               newline="\n")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def khong_spss():
        raise S.KhongDoDuoc("không có SPSS (giả lập)")

    monkeypatch.setattr(CR, "tim_r", lambda: Path("Rscript"))
    monkeypatch.setattr(P.subprocess, "run", r_gia)
    monkeypatch.setattr(S, "tim_spss", khong_spss)
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
    assert kc["phan_mem"]["spss"]["trang_thai"] == "KHONG_DO_DUOC" and kc["trang_thai"] == "KHONG_DO_DUOC"
    lech["icc"] = py["icc"] + 0.001
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"
    lech.clear()
    bo.add("loa_tren_ktc_tren")
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH"
    assert any("loa_tren_ktc_tren" in x for x in kc["phan_mem"]["r"]["lech"])


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI) and L in CS.DAC_THU
    assert CS.THAM_SO["phuong_phap_a"] == ("--phuong-phap-a", "s")
    assert CS.THAM_SO["phuong_phap_b"] == ("--phuong-phap-b", "s")
    assert CS.THAM_SO["nguong_lam_sang"] == ("--nguong-lam-sang", "so")
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "Bland–Altman",
                         "tham_so": {"loai_dac_thu": L, "phuong_phap_a": "hba1c_poc"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: phuong_phap_b" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"phuong_phap_b": "hba1c_lab", "nguong_lam_sang": 0.5}
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--phuong-phap-b") + 1] == "hba1c_lab"
    assert ds[ds.index("--nguong-lam-sang") + 1] == "0.5"
    for xau in (0, -0.5, float("inf"), True, "0,5"):  # Δ ≤ 0 / không hữu hạn / không phải số ⇒ chặn ngay ở đặc tả
        dt["phan_tich"][0]["tham_so"]["nguong_lam_sang"] = xau
        assert any(x.startswith("G6_01") and "nguong_lam_sang" in x
                   for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or []), xau
    dt["phan_tich"][0]["tham_so"] |= {"nguong_lam_sang": 0.5, "covariates": ["tuoi"]}  # tham số của loại khác
    assert any("không áp dụng" in x and "covariates" in x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [])


def test_chi_muc_g6_doc_nhanh():
    kq = P.tinh(L, _sinh(80, 21), {**TS, "nguong_lam_sang": 9})
    u = CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq})
    x = u[L]
    assert x["uoc_luong_chinh"] == "gioi_han_dong_thuan" and x["do_chech"] == kq["do_chech"]["uoc"]
    assert x["icc_ci_95"] == kq["icc"]["ci_95"] and x["chech_ty_le_p"] == kq["chech_ty_le"]["p"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s == ("Độ chệch (may_a − may_b) -1,34 (KTC 95% -2,12–-0,56); giới hạn đồng thuận 95% -8,19 đến 5,51 · "
                 "ICC(A,1) 0,961 (KTC 95% 0,932–0,977) · chệch tỷ lệ p = 0,745 · ngưỡng lâm sàng ±9,00: giới hạn "
                 "trong ngưỡng · n = 80, 3 hiệu ngoài giới hạn"), s
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": P.tinh(
        L, _sinh(60, 22, ty_le=True), TS)}))
    assert "chệch tỷ lệ p < 0,001" in s and "ngưỡng lâm sàng" not in s, s


def test_cli_tu_choi_khi_thieu_phuong_phap_b(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--phuong-phap-a", "may_a"]) == 2
    assert "thiếu tham số: phuong_phap_b" in capsys.readouterr().out


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_dong_thuan_doc_quyen_va_khong_nuot_ho_cu():
    for s in ("Đồng thuận giữa máy đo HbA1c tại chỗ và xét nghiệm phòng thí nghiệm: phân tích Bland–Altman (độ chệch, "
              "giới hạn đồng thuận 95%) và ICC đồng thuận tuyệt đối",
              "Bland-Altman analysis with 95% limits of agreement; intraclass correlation for absolute agreement",
              "Giới hạn đồng thuận 95% so với ngưỡng chấp nhận lâm sàng ±0,5%; hồi quy tuyến tính hiệu theo "
              "trung bình"):
        assert HD.ho_mo_hinh(s) == {"dong_thuan"}, s
    # ô [CẦN …] chưa điền không tính; ICC của thiết kế cụm/mô hình hỗn hợp, đồng thuận chuyên gia (Delphi) không
    # phải đồng thuận phương pháp đo; ROC + Bland–Altman, Bland–Altman có đo lặp (mô hình hỗn hợp) ⇒ giữ họ cũ
    assert "dong_thuan" not in HD.ho_mo_hinh("[CẦN THỐNG KÊ VIÊN: Bland–Altman] hồi quy logistic")
    assert "dong_thuan" not in HD.ho_mo_hinh("Hồi quy logistic có hiệu chỉnh hệ số tương quan nội lớp (ICC) của cụm")
    assert "dong_thuan" not in HD.ho_mo_hinh("Mô hình hỗn hợp tuyến tính; ICC của bệnh viện")
    assert "dong_thuan" not in HD.ho_mo_hinh("Đồng thuận chuyên gia bằng Delphi; hồi quy logistic")
    assert "dong_thuan" not in HD.ho_mo_hinh("Đường cong ROC, AUC; phân tích Bland–Altman")
    assert HD.ho_mo_hinh("Bland–Altman có đo lặp bằng mô hình hỗn hợp tuyến tính") == {"linear"}  # không quy về do_lap
    assert HD.ho_mo_hinh("Mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên") == {"do_lap"}


def test_cong_g6_doi_chieu_dong_thuan():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _sinh(80, 21), TS)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"dong_thuan"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["dong_thuan"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["linear"]}}, tom)
    assert dat is False and "dong_thuan" in ct


def test_cong_g6_ho_script_dong_thuan():
    for s in ("ba <- BlandAltmanLeh::bland.altman.stats(a, b)",
              "ba <- blandr.statistics(a, b)",
              "res <- BlandAltmanLeh::bland.altman.plot(a, b)",
              'ic <- irr::icc(cbind(a, b), model = "twoway", type = "agreement", unit = "single")',
              'ic <- icc(cbind(a, b), model = "twoway", type = "agreement")',
              "RELIABILITY /VARIABLES=a b /SCALE('x') ALL /MODEL=ALPHA /ICC=MODEL(RANDOM) TYPE(ABSOLUTE).",
              "res = pg.intraclass_corr(data=d, targets='ma', raters='may', ratings='gia_tri')",
              "kq = dong_thuan(hang, 'may_a', 'may_b')"):
        assert G6Q._ho_mo_hinh_script(s)[0] == "dong_thuan", s
    # ICC của mô hình hỗn hợp (performance::icc) là họ đo lặp; t-test ghép cặp không đo đồng thuận
    assert G6Q._ho_mo_hinh_script("m <- lmer(y ~ t + (1 | id)); performance::icc(m)")[0] != "dong_thuan"
    assert G6Q._ho_mo_hinh_script("t.test(a, b, paired = TRUE)")[0] != "dong_thuan"


def test_bang1_dong_thuan_mot_cot_bo_hai_phep_do(tmp_path, monkeypatch):
    import pandas as pd

    df = pd.DataFrame({"may_a": [5.1, 6.2, 7.3], "may_b": [5.0, 6.5, 7.1], "tuoi": [70, 60, 50],
                       "gioi": ["nam", "nu", "nam"]})
    ds = P._bien_bang1(df, L, TS, None)
    assert {"may_a", "may_b"}.isdisjoint(ds) and {"tuoi", "gioi"} <= set(ds)
    thay = {}

    def doc(study, can, loc=None):
        thay["can"] = list(can)
        return df.copy(), tmp_path / "x.csv", {}

    def bang(d, nhom, bien, **kw):
        thay["nhom"], thay["cot_nhom"] = nhom, set(d[nhom])
        return {"rows": []}

    import run_stats_analysis as RSA

    monkeypatch.setattr(P, "_doc_df_khoa", doc)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path / "dt")
    monkeypatch.setattr(RSA, "table1_descriptive", bang)
    assert P.bang1_dac_thu("X", L, {**TS, "nguong_lam_sang": 0.5}) == {"rows": []}
    # quần thể Bảng 1 = đối tượng có đủ hai phép đo; không có nhóm ⇒ một cột «Toàn bộ»
    assert thay["can"] == ["may_a", "may_b"] and thay["cot_nhom"] == {RSA.NHOM_TOAN_BO}


def test_hang_so_bo_may_on_dinh():
    assert MDT.Z_LOA == 1.96 and MDT.SW_N_TOI_DA == 5000
    assert all(any(p in n for n in MDT.NGUON) for p in ("2868172", "10501650", "18839484", "27330520"))
    assert P.LOAI[L] == ("phuong_phap_a", "phuong_phap_b") and P.LOAI_TUY_CHON[L] == ("nguong_lam_sang",)
    assert "nguong_lam_sang" in P.THAM_SO_KHONG_PHAI_COT
