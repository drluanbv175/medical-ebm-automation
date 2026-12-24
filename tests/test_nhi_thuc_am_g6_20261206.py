# -*- coding: utf-8 -*-
"""NHỊ THỨC ÂM cho kết cục ĐẾM ở G6 (06/12/2026, phần B M4 đánh giá cổng G6): loại phân tích `nhi_thuc_am` của
phan_tich_thiet_ke_dac_thu.

Bộ máy `mo_hinh_nhi_thuc_am.py`: NB2 liên kết log, β bằng IRLS khi θ cố định, θ hợp lý cực đại (như MASS::glm.nb),
offset log(thời gian phơi nhiễm); tỷ số tỷ suất (IRR) của nhóm là ước lượng chính; kiểm định tỷ số hợp lý so với
Poisson (biên, ½χ²₁); số 0 quan sát/kỳ vọng (Gardner 1995, PMID 7501743; Keene 2007, PMID 17230434; Keene 2008,
PMID 18591336). Số tham chiếu dưới đây đo 06/12/2026: β, SE, θ, log hợp lý bằng một kịch bản R ĐỘC LẬP với bộ máy
(MASS::glm.nb + glm Poisson); sai số chuẩn theo thông tin QUAN SÁT đồng thời (β, α) — công thức SPSS — bằng SPSS 31
GENLIN NEGBIN(MLE) METHOD=NEWTON. Dữ liệu sinh xác định (Poisson–gamma) — không PII.
Nối: chay_sap_g6 (tham số, chỉ mục), hợp đồng SAP (họ «nhi_thuc_am» độc quyền), cổng G6 (G6-AUTO-09 + G6-AUTO-15),
Bảng 1.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_nhi_thuc_am as MNA  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "nhi_thuc_am"
TS = {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2"]}
TS_OFF = {**TS, "thoi_gian_phoi_nhiem": "tg"}
TS_NHOM = {"outcome": "y", "nhom": "t"}
TOL = 1e-8  # lệch tương đối (chia max(1, |x|)) cho phép so với R/SPSS


def _sinh(n: int, hat: int, offset: bool = False, hb: bool = True, theta: float = 1.5):
    """Poisson–gamma (nhị thức âm θ): log μ = log tg + 0,2 − 0,5·t + 0,3·x1 + 0,4·x2; t, x2 ~ Bernoulli, x1 ~ N(0, 1),
    tg ~ U(0,5; 2) khi có offset. `hb` = False ⇒ μ chỉ theo nhóm. Dữ liệu GIẢ LẬP — không PII."""
    import numpy as np

    rng = np.random.default_rng(hat)
    t = (rng.random(n) < 0.5).astype(int)
    x1 = rng.normal(0, 1, n)
    x2 = (rng.random(n) < 0.4).astype(int)
    tg = rng.uniform(0.5, 2.0, n) if offset else np.ones(n)
    mu = tg * np.exp(0.2 - 0.5 * t + (0.3 * x1 + 0.4 * x2 if hb else 0))
    y = rng.poisson(rng.gamma(theta, mu / theta))
    return [{"y": int(y[i]), "t": int(t[i]), "x1": float(x1[i]), "x2": int(x2[i]),
             **({"tg": float(tg[i])} if offset else {})} for i in range(n)]


R_A = {  # _sinh(300, 11), hiệp biến x1 x2, không offset — R glm.nb + glm Poisson; *_se_qs: SPSS GENLIN NEWTON
    "b_hang_so_uoc": 0.182307844004013, "b_hang_so_se": 0.114935884747966,
    "b_nhom_uoc": -0.607696391763498, "b_nhom_se": 0.137724864211668,
    "b_x1_uoc": 0.223568617532998, "b_x1_se": 0.0680071795787154,
    "b_x2_uoc": 0.417171059275626, "b_x2_se": 0.136441371737046,
    "theta_uoc": 2.22012169369784, "alpha_uoc": 0.450425759470149, "ll_nb": -422.478348942359,
    "ll_poisson": -440.573604221692,
    "b_hang_so_se_qs": 0.11419322278498, "b_nhom_se_qs": 0.13774346086286, "b_x1_se_qs": 0.066630180119923,
    "b_x2_se_qs": 0.13601725809475}
R_B = {  # _sinh(300, 12, offset=True), offset log(tg)
    "b_hang_so_uoc": 0.151830737468168, "b_hang_so_se": 0.118679612833222,
    "b_nhom_uoc": -0.355104446343855, "b_nhom_se": 0.148140943824521,
    "b_x1_uoc": 0.392772559158583, "b_x1_se": 0.0763649895339835,
    "b_x2_uoc": 0.294861714511762, "b_x2_se": 0.149351175869487,
    "theta_uoc": 1.17473047894048, "alpha_uoc": 0.851259091278472, "ll_nb": -480.17676390716,
    "ll_poisson": -551.734363312243,
    "b_hang_so_se_qs": 0.11658363862224, "b_nhom_se_qs": 0.14786277801779, "b_x1_se_qs": 0.078852582230128,
    "b_x2_se_qs": 0.14876922780481}
R_C = {  # _sinh(150, 13, hb=False), chỉ biến nhóm (μ = trung bình nhóm ⇒ phần chéo β–α = 0 ⇒ se_qs = se)
    "b_hang_so_uoc": 0.0246926125903721, "b_hang_so_se": 0.131353848397168,
    "b_nhom_uoc": -0.48899822072147, "b_nhom_se": 0.213921693220522,
    "theta_uoc": 2.47098493505155, "alpha_uoc": 0.404696923002138, "ll_nb": -185.587691610719,
    "ll_poisson": -189.497843932685,
    "b_hang_so_se_qs": 0.13135384839717, "b_nhom_se_qs": 0.21392169322052}


def _gan(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


@pytest.mark.parametrize("ten, hang, ts, r", [
    ("hiep_bien", _sinh(300, 11), TS, R_A),
    ("offset", _sinh(300, 12, offset=True), TS_OFF, R_B),
    ("chi_nhom", _sinh(150, 13, hb=False), TS_NHOM, R_C),
])
def test_khop_so_tham_chieu_r_va_spss(ten, hang, ts, r):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    lech = {k: (py.get(k), v) for k, v in r.items() if k not in py or not _gan(py[k], v)}
    assert not lech, (ten, lech)
    assert py["n"] == len(hang)


def test_ket_qua_day_du_va_uoc_luong_chinh():
    h = _sinh(300, 12, offset=True)
    kq = P.tinh(L, h, TS_OFF)
    assert kq["uoc_luong_chinh"] == "irr" and kq["co_offset"] is True and kq["cot"]["thoi_gian_phoi_nhiem"] == "tg"
    hn = kq["he_so"]["nhom"]
    assert _gan(kq["irr"]["uoc"], math.exp(hn["uoc"]), 1e-12)
    assert _gan(kq["irr"]["ci_95"][0], math.exp(hn["uoc"] - MNA.Z975 * hn["se"]), 1e-12)
    assert _gan(kq["irr"]["ci_95"][1], math.exp(hn["uoc"] + MNA.Z975 * hn["se"]), 1e-12)
    assert kq["irr"]["p"] == hn["p"] and 0 < kq["irr"]["p"] < 0.05
    for g in ("0", "1"):
        nh = [r for r in h if r["t"] == int(g)]
        bc, tg = sum(r["y"] for r in nh), sum(r["tg"] for r in nh)
        assert kq["ty_suat_tho"][g]["bien_co"] == bc and _gan(kq["ty_suat_tho"][g]["ty_suat"], bc / tg, 1e-12)
    assert kq["n_nhom"] == {"0": sum(r["t"] == 0 for r in h), "1": sum(r["t"] == 1 for r in h)}
    assert kq["so_0"]["quan_sat"] == sum(r["y"] == 0 for r in h) and kq["so_0"]["ky_vong"] > 0
    assert kq["epv"] == sum(r["y"] for r in h) / 4 and _gan(kq["alpha"], 1 / kq["theta"]["uoc"], 1e-12)
    qp = kq["qua_phan_tan"]
    assert _gan(qp["lr"], 2 * (qp["ll_nb"] - qp["ll_poisson"]), 1e-12) and qp["p"] < 1e-6
    assert set(kq["se_quan_sat_dong_thoi"]) == {"hang_so", "nhom", "x1", "x2"} and not kq["canh_bao"]


def test_se_quan_sat_dong_thoi_la_cong_thuc_rieng_cua_spss():
    """SE glm.nb (θ cố định) ≠ SE thông tin quan sát đồng thời (β, α) khi có hiệp biến; chỉ có nhóm ⇒ trùng nhau
    (μ = trung bình nhóm ⇒ phần chéo β–α bằng 0). Báo cáo dùng SE glm.nb; se_qs chỉ để đối chiếu SPSS."""
    kq = P.tinh(L, _sinh(300, 11), TS)
    qs = kq["se_quan_sat_dong_thoi"]
    assert abs(qs["x1"] - kq["he_so"]["x1"]["se"]) > 1e-3  # 0,0666 vs 0,0680 — khác công thức, không phải sai số
    kq = P.tinh(L, _sinh(150, 13, hb=False), TS_NHOM)
    assert all(_gan(kq["se_quan_sat_dong_thoi"][k], kq["he_so"][k]["se"], 1e-10) for k in ("hang_so", "nhom"))


def test_canh_bao_qua_phan_tan_nho_va_epv_thap():
    kq = P.tinh(L, _sinh(200, 24, theta=1e9), TS)
    assert kq["qua_phan_tan"]["p"] >= 0.05 and math.isfinite(kq["theta"]["uoc"])
    assert any("không có ý nghĩa" in c and "nhị thức âm vẫn đúng" in c for c in kq["canh_bao"]), kq["canh_bao"]
    kq = P.tinh(L, _sinh(24, 2), TS)
    assert kq["epv"] < 10 and any("8543964" in c for c in kq["canh_bao"]), kq["canh_bao"]


def test_kiem_dinh_bien_va_so_0_ky_vong_tinh_lai_doc_lap():
    """Hai đại lượng tính lại ĐỘC LẬP từ kết quả đã khớp (chốt M4-G6-LR-BIEN, M4-G6-SO-0).

    (a) α = 0 nằm trên BIÊN không gian tham số ⇒ thống kê LR theo trộn ½χ²₀ + ½χ²₁ ⇒ p = ½·P(χ²₁ > LR): dữ liệu
        không quá phân tán (θ rất lớn) cho LR ≈ 0 ⇒ p ≈ 0,5 — dùng χ²₁ trọn (quên biên) sẽ cho p ≈ 1, gấp đôi.
    (b) số 0 kỳ vọng theo nhị thức âm Σ(θ/(θ+μᵢ))^θ với μᵢ dựng lại từ hệ số + offset; dữ liệu quá phân tán có
        nhiều số 0 hơn hẳn Poisson Σe^(−μᵢ) — lấy nhầm công thức Poisson sẽ báo thiếu số 0 giả."""
    from scipy import stats

    qp = P.tinh(L, _sinh(200, 24, theta=1e9), TS)["qua_phan_tan"]
    assert _gan(qp["p"], 0.5 * stats.chi2.sf(qp["lr"], 1), 1e-12) and qp["p"] <= 0.5, qp
    h = _sinh(300, 12, offset=True)
    kq = P.tinh(L, h, TS_OFF)
    b, th = kq["he_so"], kq["theta"]["uoc"]
    mu = [r["tg"] * math.exp(b["hang_so"]["uoc"] + b["nhom"]["uoc"] * r["t"] + b["x1"]["uoc"] * r["x1"]
                             + b["x2"]["uoc"] * r["x2"]) for r in h]
    nb0, poi0 = sum((th / (th + m)) ** th for m in mu), sum(math.exp(-m) for m in mu)
    assert _gan(kq["so_0"]["ky_vong"], nb0, 1e-9) and nb0 > 1.1 * poi0, (kq["so_0"], nb0, poi0)


def _sua(h, i, **kw):
    h = [dict(r) for r in h]
    h[i] |= kw
    return h


_H = _sinh(120, 5)


@pytest.mark.parametrize("hang, ts, mau", [
    (_sua(_H, 3, y=-1), TS, "số đếm nguyên ≥ 0"),
    (_sua(_H, 3, y=1.5), TS, "số đếm nguyên ≥ 0"),
    (_sua(_H, 3, y="ba"), TS, "phải là số"),
    (_sua(_H, 3, t=2), TS, "phải là 0 hoặc 1"),
    ([r | {"t": 0} for r in _H], TS, "chỉ có một nhóm"),
    ([r | {"y": 0} if r["t"] == 1 else r for r in _H], TS, "nhóm 1 không có biến cố nào"),
    ([r | {"tg": (0.0 if i == 0 else 1.0)} for i, r in enumerate(_H)], TS_OFF, "phải > 0"),
    (_H, {**TS, "nhom": "y"}, "một cột giữ hai vai"),
    (_H, {**TS, "covariates": ["x1", "t"]}, "vừa là nhóm vừa là hiệp biến"),
    (_H, {**TS, "covariates": ["x1", "x1"]}, "hiệp biến khai trùng"),
    ([r | {"x3": 2 * r["x1"]} for r in _H], {**TS, "covariates": ["x1", "x3"]}, "ma trận thiết kế suy biến"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau):  # P.tinh bọc lỗi của bộ máy (MNA.TuChoi) thành P.TuChoi
        P.tinh(L, hang, ts)


@pytest.mark.parametrize("hat, mau", [(20, r"θ̂ → ∞"), (25, "không hội tụ .* thoái hoá về Poisson")])
def test_khong_qua_phan_tan_tu_choi_khong_tu_doi_sang_poisson(hat, mau):
    """Dữ liệu Poisson thuần ⇒ θ̂ → ∞ hoặc Newton trên θ không dừng — từ chối, KHÔNG tự đổi sang Poisson."""
    with pytest.raises(P.TuChoi, match=mau) as e:
        P.tinh(L, _sinh(200, hat, theta=1e9), TS)
    assert "bộ máy không tự đổi mô hình" in str(e.value)


def test_gia_dinh_epv_qua_phan_tan_so_0():
    kq = P.tinh(L, _sinh(300, 12, offset=True), TS_OFF)
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert set(kiem) == {"epv", "qua_phan_tan", "so_0"} and {k["ho"] for k in kiem.values()} == {L}
    assert kiem["epv"]["ket_qua"] == "dat" and kiem["qua_phan_tan"]["ket_qua"] == "dat"
    assert "p < 0,0001" in kiem["qua_phan_tan"]["gia_tri"] and kiem["so_0"]["ket_qua"] == "thong_tin"
    dat, _loi = GD.phan_quyet(list(kiem.values()), None)
    assert dat is True
    # EPV dưới 10 ⇒ vi phạm, không có cách xử lý trong bộ máy ⇒ chặn
    kq = P.tinh(L, _sinh(24, 2), TS)
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert kiem["epv"]["ket_qua"] == "vi_pham"
    assert GD.phan_quyet(list(kiem.values()), None)[0] is False
    # quá phân tán nhỏ ⇒ thông tin (không chặn); thiếu kiểm định ⇒ chưa đo (không bao giờ đạt)
    kq = P.tinh(L, _sinh(200, 24, theta=1e9), TS)
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert kiem["qua_phan_tan"]["ket_qua"] == "thong_tin"
    kq.pop("qua_phan_tan")
    kiem = {k["kiem"]: k for k in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert kiem["qua_phan_tan"]["ket_qua"] == "chua_do"


def test_trinh_bay_ket_qua():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(300, 12, offset=True), TS_OFF), None)
    for x in ("thời gian phơi nhiễm «tg» (offset log)", "| Nhóm | Số biến cố | Tổng thời gian | Tỷ suất thô (trên một "
              "đơn vị «tg») |", "**Hồi quy nhị thức âm (NB2, liên kết log)**", "| t (1 vs 0) **(ước lượng chính)** |",
              "| Hằng số |", "Tham số quá phân tán: θ = ", "(α = 0 trên biên, ½χ²₁)", "Số người có 0 biến cố: quan sát",
              "Số biến cố mỗi hệ số: 115,2", "7501743", "17230434", "18591336", "Cần bác sĩ kiểm chứng"):
        assert x in md, x
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(150, 13, hb=False), TS_NHOM), None)
    assert "không offset" in md and "| Nhóm | Số biến cố | Số người | Tỷ suất thô (trung bình mỗi người) |" in md


def test_cu_phap_r_va_spss(tmp_path):
    r = P.kich_ban_r(L, TS_OFF, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("library(MASS)", "glm.nb(fo, data = d", "offset(log(na_T))", "family = poisson()",
              'ghi("theta_uoc", m$theta)', 'ghi("ll_poisson"', "Sj <- vapply(yy, function(v)",
              "sum(j^2 / (1 + a * j)^2)", 'ghi(sprintf("b_%s_se_qs", ten[k])'):
        assert x in r, x
    assert "offset(" not in P.kich_ban_r(L, TS, tmp_path / "d.csv", tmp_path / "r.txt")
    sps = P.kich_ban_spss(L, TS_OFF, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "COMPUTE na_y = y.", "COMPUTE na_t = t.", "COMPUTE na_lnT = LN(tg).",
              "GENLIN na_y WITH na_t x1 x2 /MODEL na_t x1 x2 INTERCEPT=YES OFFSET=na_lnT",
              "DISTRIBUTION=NEGBIN(MLE) LINK=LOG", "METHOD=NEWTON", "COVB=MODEL", "OMSEND."):
        assert x in sps, x
    assert "OFFSET" not in P.kich_ban_spss(L, TS, tmp_path / "d.csv", tmp_path / "kq.xml")
    assert L in P.LOAI_OXML and P.SPSS_NB_PHUONG_PHAP == "NEWTON"


def test_so_doi_chieu_la_so_python_thuan():
    kq = P.tinh(L, _sinh(300, 11), TS)
    assert all(type(v) in (int, float) for v in P.cac_so_doi_chieu(L, kq).values())


def test_spss_chi_doi_chieu_he_so_se_qs_va_alpha():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(300, 11), TS))
    ds = set(P.dai_luong_spss(L, py))
    assert ds == {*(f"b_{k}_{d}" for k in ("hang_so", "nhom", "x1", "x2") for d in ("uoc", "se_qs")), "alpha_uoc",
                  "theta_uoc"}
    # SE glm.nb (công thức khác SPSS), log hợp lý, n — chỉ R
    assert {"b_nhom_se", "ll_nb", "ll_poisson", "n"} <= set(py) - ds


_OXML = """<?xml version="1.0" encoding="UTF-8"?>
<outputTree xmlns="http://www.ibm.com/software/analytics/spss/xml/oms">
<command command="Generalized Linear Models" text="Generalized Linear Models">
 <pivotTable subType="ParameterEstimates" text="Parameter Estimates">
  <category text="(Intercept)"><cell number="0.18"/><cell number="0.11"/><cell number="-0.04"/></category>
  <category text="na_t"><cell number="-0.6"/><cell number="0.14"/></category>
  <category text="x1"><cell number="0.22"/><cell number="0.067"/></category>
  <category text="(Scale)"><cell number="1"/></category>
  <category text="(Negative binomial)"><cell number="0.45"/><cell number="0.09"/></category>
 </pivotTable>
</command>
</outputTree>
"""


def test_doc_oxml_nhi_thuc_am(tmp_path):
    """«(Intercept)» ⇒ hằng số, «na_t» ⇒ nhóm, hiệp biến giữ tên; SE của SPSS là thông tin quan sát đồng thời ⇒ khoá
    `_se_qs`; «(Negative binomial)» ⇒ α và θ = 1/α; «(Scale)» bỏ; hàng thiếu ⇒ không có khoá, không gán 0."""
    p = tmp_path / "kq.xml"
    p.write_text(_OXML, encoding="utf-8", newline="\n")
    ra = P._doc_kq_spss(p, L)
    assert ra == {"b_hang_so_uoc": 0.18, "b_hang_so_se_qs": 0.11, "b_nhom_uoc": -0.6, "b_nhom_se_qs": 0.14,
                  "b_x1_uoc": 0.22, "b_x1_se_qs": 0.067, "alpha_uoc": 0.45, "theta_uoc": 1 / 0.45}
    p.write_text(_OXML.replace('<category text="na_t"><cell number="-0.6"/><cell number="0.14"/></category>', ""),
                 encoding="utf-8", newline="\n")
    assert not {"b_nhom_uoc", "b_nhom_se_qs"} & set(P._doc_kq_spss(p, L))


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "suppressMessages(library(MASS)); stopifnot(exists('glm.nb'))"],
                              capture_output=True, timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R (MASS)")
@pytest.mark.parametrize("ten, hang, ts", [
    ("offset", _sinh(300, 12, offset=True), TS_OFF),
    ("chi_nhom", _sinh(150, 13, hb=False), TS_NHOM),
])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang, ts):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    kc = P.kiem_cheo(L, ts, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert kc["phan_mem"]["r"]["so_dai_luong"] == len(py)
    assert (tmp_path / "r" / "G6_nhi_thuc_am.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])
        assert (tmp_path / "spss" / "G6_nhi_thuc_am.sps").is_file()


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch IRR ⇒ LECH; thiếu SE quan sát đồng thời ⇒ LECH (thiếu đại lượng)."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _sinh(300, 11)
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
    lech["b_nhom_uoc"] = py["b_nhom_uoc"] + 0.001
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"
    lech.clear()
    bo.add("b_x1_se_qs")
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and any("b_x1_se_qs" in x for x in kc["phan_mem"]["r"]["lech"])


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI) and L in CS.DAC_THU
    assert CS.THAM_SO["thoi_gian_phoi_nhiem"] == ("--thoi-gian-phoi-nhiem", "s")
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "nhị thức âm",
                         "tham_so": {"loai_dac_thu": L, "outcome": "so_dot_cap"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: nhom" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"nhom": "nhom_dieu_tri", "covariates": ["tuoi", "fev1"],
                                      "thoi_gian_phoi_nhiem": "nam_theo_doi"}
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--thoi-gian-phoi-nhiem") + 1] == "nam_theo_doi"
    assert ds[ds.index("--covariates") + 1] == "tuoi,fev1"
    dt["phan_tich"][0]["tham_so"] |= {"uoc_luong": "ATE"}  # tham số của loại khác ⇒ «không áp dụng»
    assert any("không áp dụng" in x and "uoc_luong" in x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [])


def test_chi_muc_g6_doc_nhanh():
    kq = P.tinh(L, _sinh(300, 12, offset=True), TS_OFF)
    u = CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq})
    x = u[L]
    assert x["irr"] == kq["irr"]["uoc"] and x["co_offset"] is True and x["lr_p"] == kq["qua_phan_tan"]["p"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("Tỷ số tỷ suất (IRR, nhị thức âm) nhóm 0,70 (KTC 95% 0,52–0,94); p = 0,017"), s
    assert "tỷ suất thô trên một đơn vị thời gian: nhóm 1 " in s and "quá phân tán so với Poisson p < 0,001" in s, s
    assert s.endswith(f"n = 300 (nhóm 1: {kq['n_nhom']['1']}, nhóm 0: {kq['n_nhom']['0']})"), s
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": P.tinh(
        L, _sinh(150, 13, hb=False), TS_NHOM)}))
    assert "(số biến cố trung bình mỗi người)" in s, s


def test_cli_tu_choi_khi_thieu_nhom(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--outcome", "y"]) == 2
    assert "thiếu tham số: nhom" in capsys.readouterr().out


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_nhi_thuc_am_doc_quyen_va_khong_nuot_ho_cu():
    for s in ("Hồi quy nhị thức âm (NB2, liên kết log) với offset log(thời gian theo dõi); kiểm định quá phân tán so "
              "với Poisson; tỷ số tỷ suất (IRR) và KTC 95%",
              "Negative binomial regression (MASS::glm.nb) with log follow-up time offset; incidence rate ratio",
              "Phân phối nhị thức âm cho số đợt cấp; hiệu chỉnh tuổi, giới bằng hồi quy"):
        assert HD.ho_mo_hinh(s) == {"nhi_thuc_am"}, s
    # Poisson vững (không khai nhị thức âm) giữ họ poisson; ô [CẦN …] chưa điền không tính; kết hợp ngoài phạm vi
    # (đo lặp kết cục đếm, IPTW + nhị thức âm, Cox) ⇒ không quy về họ nhị thức âm — giữ tập họ cũ
    assert HD.ho_mo_hinh("Hồi quy Poisson với sai số chuẩn vững; nguy cơ tương đối") == {"poisson"}
    assert HD.ho_mo_hinh("[CẦN THỐNG KÊ VIÊN: nhị thức âm hoặc Poisson] hồi quy logistic") == {"logistic", "poisson"}
    assert "nhi_thuc_am" not in HD.ho_mo_hinh("Mô hình hỗn hợp nhị thức âm cho số đợt cấp lặp lại")
    assert "do_lap" not in HD.ho_mo_hinh("Mô hình hỗn hợp nhị thức âm cho số đợt cấp lặp lại")
    assert not {"nhi_thuc_am", "diem_xu_huong"} & HD.ho_mo_hinh("IPTW (trọng số nghịch đảo xác suất điều trị) rồi "
                                                                 "hồi quy nhị thức âm")
    assert HD.ho_mo_hinh("Mô hình Cox; số đợt cấp theo nhị thức âm") == {"cox"}
    assert HD.ho_mo_hinh("Mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên") == {"do_lap"}


def test_cong_g6_doi_chieu_nhi_thuc_am():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _sinh(300, 11), TS)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"nhi_thuc_am"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["nhi_thuc_am"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["poisson"]}}, tom)
    assert dat is False and "nhi_thuc_am" in ct


def test_cong_g6_ho_script_nhi_thuc_am():
    for s in ("m <- glm.nb(y ~ t + x1 + offset(log(tg)), data = d)\np <- glm(y ~ t, family = poisson(), data = d)",
              "m <- glm(y ~ t, family = negative.binomial(2), data = d)",
              "m = smf.negativebinomial('y ~ t', data=d).fit()",
              "GENLIN y WITH t /MODEL t DISTRIBUTION=NEGBIN(MLE) LINK=LOG.",
              "kq = nhi_thuc_am(hang, 'y', 't', ['x1'])"):
        assert G6Q._ho_mo_hinh_script(s)[0] == "nhi_thuc_am", s
    # Poisson thường (KTC hẹp giả trên dữ liệu quá phân tán) ⇒ họ poisson, không thuộc SAP nhị thức âm
    ho_sap = HD.ho_mo_hinh("Hồi quy nhị thức âm; kiểm định quá phân tán so với Poisson; IRR")
    assert G6Q._ho_mo_hinh_script("m <- glm(y ~ t, family = poisson(link = 'log'), data = d)")[0] not in ho_sap


def test_bang1_nhi_thuc_am_nhom_bo_ket_cuc_giu_thoi_gian(tmp_path, monkeypatch):
    import pandas as pd

    df = pd.DataFrame({"y": [1, 0, 3, 2], "t": [0, 1, 0, 1], "tuoi": [70, 60, 50, 40], "tg": [1.0, 0.5, 2.0, 1.5],
                       "x1": [0.1, 0.2, 0.3, 0.4]})
    ds = P._bien_bang1(df, L, TS_OFF, "t")
    assert {"y", "t"}.isdisjoint(ds) and {"tuoi", "tg", "x1"} <= set(ds)
    thay = {}

    def doc(study, can, loc=None):
        thay["can"] = list(can)
        return df.copy(), tmp_path / "x.csv", {}

    def bang(d, nhom, bien, **kw):
        thay["nhom"] = nhom
        return {"rows": []}

    import run_stats_analysis as RSA

    monkeypatch.setattr(P, "_doc_df_khoa", doc)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path / "dt")
    monkeypatch.setattr(RSA, "table1_descriptive", bang)
    assert P.bang1_dac_thu("X", L, TS_OFF) == {"rows": []}
    # quần thể Bảng 1 = quần thể phân tích: đủ kết cục, nhóm, hiệp biến VÀ thời gian phơi nhiễm; chia cột theo nhóm
    assert set(thay["can"]) == {"y", "t", "x1", "x2", "tg"} and thay["nhom"] == "t"


def test_hang_so_bo_may_on_dinh():
    assert MNA.THETA_TRAN == 1e6 and MNA.BETA_PHAN_KY == 30.0 and _gan(MNA.Z975, 1.959963984540054, 1e-15)
    assert all(any(p in n for n in MNA.NGUON) for p in ("7501743", "17230434", "18591336"))
    # 23/12/2026: thêm `hiep_bien_phan_loai` — hiệp biến từ ba mức phải khai để vào mô hình dưới dạng biến giả
    assert P.LOAI[L] == ("outcome", "nhom")
    assert set(P.LOAI_TUY_CHON[L]) == {"covariates", "thoi_gian_phoi_nhiem", "vars", "hiep_bien_phan_loai"}
