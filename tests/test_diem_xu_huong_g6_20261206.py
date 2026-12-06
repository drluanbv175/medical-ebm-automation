# -*- coding: utf-8 -*-
"""ĐIỂM XU HƯỚNG (IPTW) ở G6 (06/12/2026, phần B M3 đánh giá cổng G6): loại phân tích `diem_xu_huong` của
phan_tich_thiet_ke_dac_thu.

Bộ máy `mo_hinh_diem_xu_huong.py`: điểm xu hướng bằng hồi quy logistic, trọng số ATE/ATT, hiệu ứng là hệ số nhóm của
GLM có trọng số (hiệu trung bình; nhị phân: hiệu nguy cơ — chính —, tỷ số nguy cơ, tỷ số chênh) với sai số chuẩn
sandwich HC0, hiệu chuẩn hoá trước/sau trọng số, chồng lấn và cỡ mẫu hiệu dụng (Austin & Stuart 2015, PMID 26238958;
Austin 2009, PMID 19757444; Lunceford & Davidian 2004, PMID 15351954). Số tham chiếu dưới đây đo 06/12/2026 bằng một
kịch bản R ĐỘC LẬP với bộ máy (glm binomial + glm có trọng số gaussian/quasipoisson/quasibinomial + sandwich::sandwich)
trên dữ liệu sinh xác định; SPSS LOGISTIC REGRESSION + GENLIN SCALEWEIGHT COVB=ROBUST khớp hệ số điểm xu hướng và hiệu
ứng.
Nối: chay_sap_g6 (tham số, chỉ mục), hợp đồng SAP (họ «diem_xu_huong» độc quyền), cổng G6 (G6-AUTO-09 + G6-AUTO-15),
Bảng 1.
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

import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_diem_xu_huong as MDX  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "diem_xu_huong"
TS = {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2", "x3"]}
TS_NP_ATT = {**TS, "kieu_ket_cuc": "nhi_phan", "uoc_luong": "ATT"}
TS_C = {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2"], "kieu_ket_cuc": "nhi_phan"}
TOL = 1e-8  # lệch tương đối (chia max(1, |x|)) cho phép so với R


def _sinh(n: int, hat: int, nhi_phan: bool = False, hb: int = 3):
    """Nhiễu do chỉ định: x1 ~ N(60, 10), x2 ~ Bernoulli(0,4), x3 ~ N(0, 1) cùng tác động lên nhóm (logit) và kết cục.
    Liên tục: y = 5 + 1,2·t + …; nhị phân: logit P(y) = −1 + 0,5·t + …. `hb` = 2 ⇒ bỏ x3. Dữ liệu GIẢ LẬP — không
    PII."""
    import numpy as np

    rng = np.random.default_rng(hat)
    x1 = rng.normal(60, 10, n)
    x2 = (rng.random(n) < 0.4).astype(float)
    x3 = rng.normal(0, 1, n)
    lp = -0.5 + 0.04 * (x1 - 60) + 0.8 * x2 - (0.5 * x3 if hb == 3 else 0)
    t = (rng.random(n) < 1 / (1 + np.exp(-lp))).astype(int)
    if nhi_phan:
        py = 1 / (1 + np.exp(-(-1.0 + 0.5 * t + 0.03 * (x1 - 60) + 0.6 * x2 + 0.3 * x3)))
        y = (rng.random(n) < py).astype(int)
    else:
        y = 5 + 1.2 * t + 0.05 * (x1 - 60) + 0.7 * x2 + 0.4 * x3 + rng.normal(0, 1.5, n)
    return [{"t": int(t[i]), "y": (int(y[i]) if nhi_phan else float(y[i])), "x1": float(x1[i]), "x2": int(x2[i]),
             **({"x3": float(x3[i])} if hb == 3 else {})} for i in range(n)]


R_A = {  # _sinh(400, 1), liên tục, ATE
    "ps_hang_so_uoc": -3.32886841590838, "ps_hang_so_se": 0.752189401032883, "ps_x1_uoc": 0.0472061119707964,
    "ps_x1_se": 0.0123451689191784, "ps_x2_uoc": 0.861462213806659, "ps_x2_se": 0.219917347180876,
    "ps_x3_uoc": -0.483243804297752, "ps_x3_se": 0.112800969837553, "md_uoc": 0.881211096707548,
    "md_se": 0.187077602872553, "smd_truoc_x1": 0.39001954621131, "smd_sau_x1": 0.00816527628557197,
    "smd_truoc_x2": 0.460478954475096, "smd_sau_x2": 0.0123458088040028, "smd_truoc_x3": -0.498617139954488,
    "smd_sau_x3": -0.0160750778929856, "ess_0": 187.539315295303, "ess_1": 152.199817030647, "n": 400}
R_B = {  # _sinh(400, 2, nhi_phan=True), ATT
    "ps_hang_so_uoc": -2.5363455945029, "ps_hang_so_se": 0.661094885913548, "ps_x1_uoc": 0.0360993534769682,
    "ps_x1_se": 0.0106801471466143, "ps_x2_uoc": 0.714384358575987, "ps_x2_se": 0.213977402753511,
    "ps_x3_uoc": -0.303172120843932, "ps_x3_se": 0.104721257190292, "rd_uoc": 0.0788641690347101,
    "rd_se": 0.0527661852223606, "rr_uoc": 0.209825143463173, "rr_se": 0.143518911039682,
    "or_uoc": 0.336630218601309, "or_se": 0.227535864896147, "smd_truoc_x1": 0.322110621881826,
    "smd_sau_x1": 0.0313079554168328, "smd_truoc_x2": 0.314004405105597, "smd_sau_x2": 0.00382103663823772,
    "smd_truoc_x3": -0.267199607516393, "smd_sau_x3": -0.0381354235463599, "ess_0": 155.688466924737, "ess_1": 192,
    "n": 400}
R_C = {  # _sinh(250, 7, nhi_phan=True, hb=2), ATE
    "ps_hang_so_uoc": -2.24775549358839, "ps_hang_so_se": 0.874803343223868, "ps_x1_uoc": 0.0323923175809548,
    "ps_x1_se": 0.0145873535731215, "ps_x2_uoc": 0.685227482768973, "ps_x2_se": 0.268055466259939,
    "rd_uoc": -0.0164618302690351, "rd_se": 0.0625971699028717, "rr_uoc": -0.0439412691680682,
    "rr_se": 0.167226496219777, "or_uoc": -0.0702687801459556, "or_se": 0.267304771152987,
    "smd_truoc_x1": 0.282041205269852, "smd_sau_x1": 0.00355936708244183, "smd_truoc_x2": 0.326518683406919,
    "smd_sau_x2": 0.000925247117567221, "ess_0": 125.279739935316, "ess_1": 112.851082779369, "n": 250}


def _lech(py: dict, r: dict) -> float:
    assert set(r) <= set(py), set(r) - set(py)
    return max(abs(py[k] - v) / max(1.0, abs(v)) for k, v in r.items())


@pytest.mark.parametrize("ten, hang, ts, r", [
    ("lien_tuc_ate", _sinh(400, 1), TS, R_A),
    ("nhi_phan_att", _sinh(400, 2, nhi_phan=True), TS_NP_ATT, R_B),
    ("nhi_phan_ate_hai_hiep_bien", _sinh(250, 7, nhi_phan=True, hb=2), TS_C, R_C),
])
def test_khop_so_tham_chieu_r(ten, hang, ts, r):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    assert _lech(py, r) < TOL, ten


def test_ket_qua_day_du_va_uoc_luong_chinh():
    kq = P.tinh(L, _sinh(400, 1), TS)
    assert kq["uoc_luong"] == "ATE" and kq["kieu_ket_cuc"] == "lien_tuc" and kq["uoc_luong_chinh"] == "md"
    assert set(kq["hieu_qua"]) == {"md"} and kq["n"] == 400 and sum(kq["n_nhom"].values()) == 400
    md = kq["hieu_qua"]["md"]
    assert md["ci_95"][0] < md["uoc"] < md["ci_95"][1] and 0 < md["p"] < 1 and "ty_so" not in md
    assert set(kq["mo_hinh_ps"]) == {"hang_so", "x1", "x2", "x3"}
    assert [x["bien"] for x in kq["can_bang"]] == ["x1", "x2", "x3"]
    assert [x["nhi_phan"] for x in kq["can_bang"]] == [False, True, False]
    assert kq["smd_max_sau"] == max(abs(x["smd_sau"]) for x in kq["can_bang"]) < MDX.SMD_NGUONG
    assert all(abs(x["smd_sau"]) < abs(x["smd_truoc"]) for x in kq["can_bang"])  # trọng số làm giảm mất cân bằng
    kq = P.tinh(L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT)
    assert kq["uoc_luong_chinh"] == "rd" and list(kq["hieu_qua"]) == ["rd", "rr", "or"]
    for k in ("rr", "or"):  # thang log ⇒ tỷ số = exp(hệ số), KTC đối xứng trên thang log
        h = kq["hieu_qua"][k]
        assert h["ty_so"] == pytest.approx(2.718281828459045 ** h["uoc"])
        assert h["ty_so_ci_95"][0] < h["ty_so"] < h["ty_so_ci_95"][1]
    assert 0 < kq["ket_cuc_co_trong_so"]["0"] < 1 and 0 < kq["ket_cuc_co_trong_so"]["1"] < 1
    # rd = hiệu hai tỷ lệ có trọng số (GLM identity chỉ có nhóm = ước lượng biên)
    assert kq["hieu_qua"]["rd"]["uoc"] == pytest.approx(kq["ket_cuc_co_trong_so"]["1"] - kq["ket_cuc_co_trong_so"]["0"])


def test_trong_so_ate_att():
    import numpy as np

    t, ps = np.array([1, 1, 0, 0]), np.array([0.8, 0.25, 0.8, 0.25])
    assert MDX.trong_so(t, ps, "ATE").tolist() == pytest.approx([1.25, 4.0, 5.0, 4 / 3])
    assert MDX.trong_so(t, ps, "ATT").tolist() == pytest.approx([1.0, 1.0, 4.0, 1 / 3])
    # ATT: nhóm được điều trị trọng số 1 ⇒ cỡ mẫu hiệu dụng của nhóm 1 = đúng số người nhóm 1
    kq = P.tinh(L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT)
    assert kq["trong_so"]["ess"]["1"] == pytest.approx(kq["n_nhom"]["1"])


def test_smd_bien_nhi_phan_va_lien_tuc():
    import numpy as np

    t = np.array([1, 1, 1, 0, 0, 0])
    x = np.array([1, 1, 0, 1, 0, 0])
    # nhị phân: (2/3 − 1/3) / √((2/9 + 2/9)/2) — mẫu số p(1 − p), không phải phương sai mẫu n − 1
    assert MDX.smd(x, t, np.ones(6)) == pytest.approx((1 / 3) / (2 / 9) ** 0.5)
    z = np.array([1.0, 2.0, 4.0, 1.0, 1.0, 2.0])
    w = np.array([1.0, 2.0, 1.0, 1.0, 3.0, 1.0])

    def tb_pv(m):
        xx, ww = z[m], w[m]
        mu = (ww * xx).sum() / ww.sum()
        return mu, ww.sum() / (ww.sum() ** 2 - (ww ** 2).sum()) * (ww * (xx - mu) ** 2).sum()

    (m1, v1), (m0, v0) = tb_pv(t == 1), tb_pv(t == 0)
    assert MDX.smd(z, t, w) == pytest.approx((m1 - m0) / ((v1 + v0) / 2) ** 0.5)
    assert MDX.smd(np.ones(6), t, w) == 0.0  # hằng ⇒ 0, không chia cho 0


def test_canh_bao_chong_lan_va_mat_can_bang():
    kq = P.tinh(L, _sinh(40, 6), TS)
    assert kq["diem_xu_huong"]["ngoai_khoang"] == 10 and kq["smd_max_sau"] >= MDX.SMD_NGUONG
    cb = " | ".join(kq["canh_bao"])
    assert "10 người có điểm xu hướng ngoài khoảng chung" in cb and "tính dương" in cb
    assert "còn 1 hiệp biến chưa cân bằng (|SMD| ≥ 0,1): x3" in cb and "không tự đổi mô hình" in cb
    lo, hi = kq["diem_xu_huong"]["khoang_chung"]
    assert f"[{lo:.3f}; {hi:.3f}]".replace(".", ",") in cb  # dấu phẩy thập phân
    assert not P.tinh(L, _sinh(400, 1), TS)["canh_bao"][1:]  # mẫu lớn cân bằng: chỉ có cảnh báo chồng lấn


def test_ty_so_khong_uoc_luong_khi_mot_nhom_toan_0():
    h = [dict(r, y=0) if r["t"] == 0 else r for r in _sinh(200, 4, nhi_phan=True)]
    kq = P.tinh(L, h, {**TS, "kieu_ket_cuc": "nhi_phan"})
    assert kq["hieu_qua"]["rr"] is None and kq["hieu_qua"]["or"] is None and kq["hieu_qua"]["rd"] is not None
    assert kq["ly_do_khong_uoc_luong"] == {"rr": "một nhóm có tỷ lệ có trọng số bằng 0",
                                           "or": "một nhóm có tỷ lệ có trọng số bằng 0"}
    assert any("tỷ số nguy cơ không ước lượng được" in c for c in kq["canh_bao"])
    py = P.cac_so_doi_chieu(L, kq)
    assert "rd_uoc" in py and not [k for k in py if k.startswith(("rr_", "or_"))]
    assert "không ước lượng (một nhóm có tỷ lệ có trọng số bằng 0)" in P.md_ket_qua("S", "G6", L, kq, None)


def _h(*dong):
    return [dict(zip(("t", "y", "x1", "x2"), d)) for d in dong]


_DU = _h((1, 1.0, 50, 0), (0, 2.0, 60, 1), (1, 3.0, 55, 1), (0, 1.5, 70, 0), (1, 2.5, 65, 0), (0, 1.0, 52, 1))


@pytest.mark.parametrize("hang, ts, mau", [
    (_DU, {"outcome": "y", "nhom": "t", "covariates": []}, "cần ít nhất một hiệp biến"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1", "t"]}, "«t» vừa là nhóm vừa là hiệp biến"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1", "y"]}, "«y» vừa là kết cục vừa là hiệp biến"),
    (_DU, {"outcome": "t", "nhom": "t", "covariates": ["x1"]}, "vừa là nhóm vừa là kết cục"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1", "x1"]}, "hiệp biến khai trùng"),
    ([dict(r, t=2) if i == 0 else r for i, r in enumerate(_DU)], {"outcome": "y", "nhom": "t", "covariates": ["x1"]},
     "phải là 0 hoặc 1; dòng 1 = 2"),
    ([dict(r, t=1) for r in _DU], {"outcome": "y", "nhom": "t", "covariates": ["x1"]}, "chỉ có một nhóm"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1"], "kieu_ket_cuc": "nhi_phan"},
     "kết cục nhị phân «y» phải là 0 hoặc 1"),
    ([dict(r, x1="abc") if i == 2 else r for i, r in enumerate(_DU)],
     {"outcome": "y", "nhom": "t", "covariates": ["x1"]}, "dòng 3: «x1» phải là số"),
    ([dict(r, x1=float("inf")) if i == 2 else r for i, r in enumerate(_DU)],
     {"outcome": "y", "nhom": "t", "covariates": ["x1"]}, "không hữu hạn"),
    ([dict(r, x2=1) for r in _DU], {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2"]}, "suy biến"),
    ([dict(r, x2=2 * r["x1"]) for r in _DU], {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2"]}, "suy biến"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1"], "kieu_ket_cuc": "dem"}, "kieu_ket_cuc phải thuộc"),
    (_DU, {"outcome": "y", "nhom": "t", "covariates": ["x1"], "uoc_luong": "ATC"}, "uoc_luong phải thuộc"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau.replace("(", r"\(").replace(")", r"\)").replace("|", r"\|")):
        P.tinh(L, hang, ts)


def test_tach_hoan_toan_tu_choi_vi_pham_tinh_duong():
    h = [{"t": int(x > 60), "y": float(i % 3), "x1": float(x)} for i, x in enumerate(range(40, 81))]
    with pytest.raises(P.TuChoi, match="tách hoàn toàn|phân kỳ"):
        P.tinh(L, h, {"outcome": "y", "nhom": "t", "covariates": ["x1"]})


# ─────────────────────────────── giả định (G6-AUTO-15) ───────────────────────────────
def test_gia_dinh_can_bang_va_chong_lan():
    kq = P.tinh(L, _sinh(400, 1), TS)
    k = GD._dac_thu(L, kq, {})
    assert [(x["kiem"], x["ket_qua"]) for x in k] == [("can_bang", "dat"), ("chong_lan", "thong_tin")]
    assert "trên 3 hiệp biến" in k[0]["gia_tri"] and "người ngoài khoảng chung" in k[1]["gia_tri"]
    assert GD.phan_quyet(k, None) == (True, [])
    kq = P.tinh(L, _sinh(40, 6), TS)  # x3 còn lệch sau trọng số ⇒ vi phạm, không có cách xử lý tự động ⇒ chặn
    k = GD._dac_thu(L, kq, {})
    assert k[0]["ket_qua"] == "vi_pham" and k[0]["xu_ly_can"] is None and "còn lệch: x3" in k[0]["ghi_chu"]
    dat, loi = GD.phan_quyet(k, None)
    assert dat is False and "chưa có cách xử lý định trước" in loi[0]
    k = GD._dac_thu(L, {k_: v for k_, v in kq.items() if k_ not in ("smd_max_sau", "can_bang")}, {})
    assert k[0]["ket_qua"] == "chua_do"
    # cổng gọi qua chan_doan(tom) — nhận họ từ tóm tắt rồi rẽ vào đúng bộ kiểm
    ra = GD.chan_doan({"loai_dac_thu": L, "dac_thu": P.tinh(L, _sinh(400, 1), TS)})
    assert [x["ho"] for x in ra] == ["diem_xu_huong", "diem_xu_huong"]


# ─────────────────────────────── trình bày + kiểm chéo ───────────────────────────────
def test_trinh_bay_ket_qua():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT), None)
    for x in ("ước lượng ATT (trên nhóm được điều trị)", "Mô hình điểm xu hướng", "| Hằng số |",
              "Cân bằng hiệp biến — hiệu chuẩn hoá (ngưỡng |SMD| < 0,1)", "| x2 | 0/1 |", "| đạt |",
              "cỡ mẫu hiệu dụng (Kish)", "Hiệu nguy cơ **(ước lượng chính)**", "| Tỷ số nguy cơ |", "| Tỷ số chênh |",
              "Kết cục có trọng số: nhóm 0 ", "26238958", "19757444", "15351954", "Cần bác sĩ kiểm chứng"):
        assert x in md, x
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(40, 6), TS), None)
    assert "| x3 | liên tục |" in md and "| CHƯA |" in md and "Hiệu trung bình **(ước lượng chính)**" in md


def test_cu_phap_r_va_spss(tmp_path):
    r = P.kich_ban_r(L, TS_NP_ATT, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("library(sandwich)", 'ps_h0 = as.numeric(df[["x1"]])', 'ten <- c("x1", "x2", "x3")', 'uoc <- "ATT"',
              "family = binomial()", "weights = w", "sandwich(f)",
              "list(rd = gaussian(), rr = quasipoisson(), or = quasibinomial())", 'ghi(sprintf("ess_%d", g)'):
        assert x in r, x
    r = P.kich_ban_r(L, TS, tmp_path / "d.csv", tmp_path / "r.txt")
    assert "list(md = gaussian())" in r and 'uoc <- "ATE"' in r
    sps = P.kich_ban_spss(L, TS_NP_ATT, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "COMPUTE ps_t = t.", "LOGISTIC REGRESSION VARIABLES ps_t /METHOD=ENTER x1 x2 x3",
              "/SAVE=PRED(ps_e)", "COMPUTE ps_w = ps_t + (1 - ps_t) * ps_e / (1 - ps_e).",
              "SCALEWEIGHT=ps_w DISTRIBUTION=NORMAL LINK=IDENTITY", "DISTRIBUTION=POISSON LINK=LOG",
              "GENLIN ps_y (REFERENCE=FIRST) WITH ps_t", "DISTRIBUTION=BINOMIAL LINK=LOGIT", "COVB=ROBUST",
              "SCALE=1", "OMSEND."):
        assert x in sps, x
    sps = P.kich_ban_spss(L, TS, tmp_path / "d.csv", tmp_path / "kq.xml")
    assert "COMPUTE ps_w = ps_t / ps_e + (1 - ps_t) / (1 - ps_e)." in sps and sps.count("GENLIN ") == 1
    assert L in P.LOAI_OXML


def test_so_doi_chieu_la_so_python_thuan():
    kq = P.tinh(L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT)
    assert all(type(v) in (int, float) for v in P.cac_so_doi_chieu(L, kq).values())


def test_spss_chi_doi_chieu_diem_xu_huong_va_hieu_ung():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT))
    ds = P.dai_luong_spss(L, py)
    assert ds and all(k.startswith(("ps_", "rd_", "rr_", "or_")) for k in ds) and {"ps_x3_se", "or_se"} <= set(ds)
    assert not [k for k in ds if k.startswith(("smd_", "ess_")) or k == "n"]


_OXML = """<?xml version="1.0" encoding="UTF-8"?>
<outputTree xmlns="http://www.ibm.com/software/analytics/spss/xml/oms">
<command command="Logistic Regression" text="Logistic Regression">
 <pivotTable subType="Variables in the Equation" text="Variables in the Equation">
  <category text="Constant"><cell number="-0.02"/><cell number="0.1"/></category></pivotTable>
 <pivotTable subType="Variables in the Equation" text="Variables in the Equation">
  <category text="x1"><cell number="0.04"/><cell number="0.01"/><cell number="14"/></category>
  <category text="Constant"><cell number="-2.7"/><cell number="0.67"/></category></pivotTable>
</command>
<command command="Generalized Linear Models" text="Generalized Linear Models">
 <pivotTable subType="ParameterEstimates" text="Parameter Estimates">
  <category text="(Intercept)"><cell number="0.4"/><cell number="0.03"/></category>
  <category text="ps_t"><cell number="0.02"/><cell number="0.05"/></category></pivotTable>
</command>
<command command="Generalized Linear Models" text="Generalized Linear Models">
 <pivotTable subType="Warnings" text="Warnings"/>
</command>
<command command="Generalized Linear Models" text="Generalized Linear Models">
 <pivotTable subType="ParameterEstimates" text="Parameter Estimates">
  <category text="ps_t"><cell number="0.08"/><cell number="0.2"/></category></pivotTable>
</command>
</outputTree>
"""


def test_doc_oxml_khoi_1_va_genlin_theo_thu_tu(tmp_path):
    """Bảng «Variables in the Equation» CUỐI (khối 1) là hệ số; 3 lệnh GENLIN ⇒ rd, rr, or theo thứ tự; lệnh không có
    hàng ps_t (không hội tụ) ⇒ không có khoá, không gán 0; 1 lệnh GENLIN ⇒ md."""
    p = tmp_path / "kq.xml"
    p.write_text(_OXML, encoding="utf-8", newline="\n")
    ra = P._doc_kq_spss(p, L)
    assert ra == {"ps_x1_uoc": 0.04, "ps_x1_se": 0.01, "ps_hang_so_uoc": -2.7, "ps_hang_so_se": 0.67,
                  "rd_uoc": 0.02, "rd_se": 0.05, "or_uoc": 0.08, "or_se": 0.2}
    mot = _OXML.split("<command command=\"Generalized Linear Models\"")
    p.write_text(mot[0] + "<command command=\"Generalized Linear Models\"" + mot[1] + "</outputTree>\n",
                 encoding="utf-8", newline="\n")
    assert {k for k in P._doc_kq_spss(p, L) if not k.startswith("ps_")} == {"md_uoc", "md_se"}


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "suppressMessages(library(sandwich)); "
                               "stopifnot(exists('sandwich'))"], capture_output=True, timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R (sandwich)")
@pytest.mark.parametrize("ten, hang, ts", [
    ("lien_tuc_ate", _sinh(400, 1), TS),
    ("nhi_phan_att", _sinh(400, 2, nhi_phan=True), TS_NP_ATT),
])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang, ts):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    kc = P.kiem_cheo(L, ts, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert kc["phan_mem"]["r"]["so_dai_luong"] == len(py)
    assert (tmp_path / "r" / "G6_diem_xu_huong.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])
        assert (tmp_path / "spss" / "G6_diem_xu_huong.sps").is_file()


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch hiệu ứng ⇒ LECH."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _sinh(400, 1)
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS))
    lech = {}

    def r_gia(cmd, **kw):
        so = {**py, **lech}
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
    lech["md_uoc"] = py["md_uoc"] + 0.001
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI) and L in CS.DAC_THU
    assert CS.THAM_SO["uoc_luong"] == ("--uoc-luong", "s")
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "IPTW",
                         "tham_so": {"loai_dac_thu": L, "outcome": "ket_cuc", "nhom": "nhom_dieu_tri"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: covariates" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"covariates": ["tuoi", "egfr"], "uoc_luong": "ATC"}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("uoc_luong phải thuộc" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"uoc_luong": "ATT", "kieu_ket_cuc": "nhi_phan"}
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--uoc-luong") + 1] == "ATT"
    assert ds[ds.index("--covariates") + 1] == "tuoi,egfr" and ds[ds.index("--kieu-ket-cuc") + 1] == "nhi_phan"
    dt["phan_tich"][0]["tham_so"] |= {"thoi_gian": "thang"}  # tham số của loại khác ⇒ «không áp dụng»
    assert any("không áp dụng" in x and "thoi_gian" in x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [])


def test_chi_muc_g6_doc_nhanh():
    kq = P.tinh(L, _sinh(400, 1), TS)
    u = CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq})
    x = u[L]
    assert x["hieu"] == kq["hieu_qua"]["md"]["uoc"] and x["rr"] is None and x["smd_max_sau"] == kq["smd_max_sau"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("Hiệu trung bình IPTW (ATE) 0,88 (KTC 95% 0,51–1,25); p < 0,001"), s
    assert "|SMD| lớn nhất sau trọng số 0,016 (ngưỡng 0,1)" in s, s
    assert "n = 400 (nhóm 1: 184, nhóm 0: 216), cỡ mẫu hiệu dụng 152,2/187,5" in s, s
    assert "8 người ngoài vùng chồng lấn" in s and "RR" not in s
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": P.tinh(
        L, _sinh(400, 2, nhi_phan=True), TS_NP_ATT)}))
    assert s.startswith("Hiệu nguy cơ IPTW (ATT) 7,9 điểm % (KTC 95% -2,5–18,2); p = 0,135"), s
    assert " · RR 1,23 (KTC 95% 0,93–1,63) · OR 1,40 (KTC 95% 0,90–2,19)" in s and "nhóm 1: 192" in s, s


def test_cli_tu_choi_khi_thieu_hiep_bien_va_uoc_luong_sai(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--outcome", "y", "--nhom", "t"]) == 2
    assert "thiếu tham số: covariates" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        P.main(["--study", "khong-co", "--loai", L, "--outcome", "y", "--nhom", "t", "--covariates", "x1",
                "--uoc-luong", "ATC"])


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_diem_xu_huong_doc_quyen_va_khong_nuot_ho_cu():
    for s in ("Trọng số nghịch đảo xác suất điều trị (IPTW) từ điểm xu hướng ước lượng bằng hồi quy logistic; hiệu "
              "nguy cơ và tỷ số chênh với KTC 95%",
              "Inverse probability of treatment weighting with propensity scores; mean difference",
              "Propensity score weighting (ATT); risk difference"):
        assert HD.ho_mo_hinh(s) == {"diem_xu_huong"}, s
    # ghép cặp điểm xu hướng là phương pháp KHÁC (ngoài phạm vi) — không quy về IPTW; điểm xu hướng làm hiệp biến,
    # ô [CẦN …] chưa điền, IPTW cho sống còn (Cox) giữ tập họ cũ
    assert HD.ho_mo_hinh("Ghép cặp điểm xu hướng 1:1 (PSM) rồi hồi quy logistic; IPTW độ nhạy") == {"logistic"}
    assert HD.ho_mo_hinh("Hồi quy logistic hiệu chỉnh điểm xu hướng như hiệp biến; tỷ số chênh") == {"logistic"}
    assert HD.ho_mo_hinh("[CẦN THỐNG KÊ VIÊN: IPTW hoặc ghép cặp] hồi quy logistic; tỷ số chênh") == {"logistic"}
    assert HD.ho_mo_hinh("IPTW rồi mô hình Cox có trọng số; hazard ratio") == {"cox"}
    assert HD.ho_mo_hinh("IPTW; mô hình hỗn hợp cho đo lặp") == {"do_lap"}


def test_cong_g6_doi_chieu_diem_xu_huong():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _sinh(400, 1), TS)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"diem_xu_huong"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["diem_xu_huong"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["logistic"]}}, tom)
    assert dat is False and "diem_xu_huong" in ct


def test_cong_g6_ho_script_diem_xu_huong():
    for s in ("w <- weightit(t ~ x1 + x2, data = d, method = 'glm', estimand = 'ATE')",
              "ipw <- ipwpoint(exposure = t, family = 'binomial', link = 'logit', denominator = ~ x1, data = d)",
              "fit <- PSweight(ps.formula = t ~ x1, yname = 'y', data = d)",
              "kq = diem_xu_huong(hang, 'y', 't', ['x1'])"):
        assert G6Q._ho_mo_hinh_script(s)[0] == "diem_xu_huong", s
    # hồi quy logistic KHÔNG trọng số (bỏ qua nhiễu do chỉ định SAP định xử lý) ⇒ họ logistic, không thuộc SAP IPTW
    ho_sap = HD.ho_mo_hinh("Trọng số nghịch đảo xác suất điều trị (IPTW); tỷ số chênh")
    assert G6Q._ho_mo_hinh_script("m <- glm(y ~ t + x1, family = binomial, data = d)")[0] not in ho_sap


def test_bang1_diem_xu_huong_nhom_va_bo_ket_cuc(tmp_path, monkeypatch):
    import pandas as pd

    df = pd.DataFrame({"y": [1.0, 2.0, 3.0, 4.0], "t": [0, 1, 0, 1], "tuoi": [70, 60, 50, 40],
                       "egfr": [55.0, 60.0, 80.0, 90.0]})
    ts = {"outcome": "y", "nhom": "t", "covariates": ["egfr"]}
    ds = P._bien_bang1(df, L, ts, "t")
    assert {"y", "t"}.isdisjoint(ds) and {"tuoi", "egfr"} <= set(ds)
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
    assert P.bang1_dac_thu("X", L, ts) == {"rows": []}
    # quần thể Bảng 1 = quần thể phân tích: đủ kết cục, nhóm VÀ hiệp biến; chia cột theo nhóm điều trị
    assert set(thay["can"]) == {"y", "t", "egfr"} and thay["nhom"] == "t"


def test_hang_so_bo_may_on_dinh():
    assert MDX.UOC_LUONG == ("ATE", "ATT") and MDX.KIEU_KET_CUC == ("lien_tuc", "nhi_phan")
    assert MDX.SMD_NGUONG == 0.1 and [k for k, _l, _n in MDX.HIEU_UNG["nhi_phan"]] == ["rd", "rr", "or"]
    assert all(any(p in n for n in MDX.NGUON) for p in ("26238958", "19757444", "15351954"))
