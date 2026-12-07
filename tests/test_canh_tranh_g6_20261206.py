# -*- coding: utf-8 -*-
"""NGUY CƠ CẠNH TRANH ở G6 (06/12/2026, phần B M2 đánh giá cổng G6): loại phân tích `canh_tranh` của
phan_tich_thiet_ke_dac_thu.

Bộ máy `mo_hinh_canh_tranh.py`: Fine–Gray (HR dưới phân phối, trọng số IPCW, sai số chuẩn vững theo người; Fine & Gray
1999, doi:10.1080/01621459.1999.10474144), Cox theo nguyên nhân cho từng loại biến cố, tỷ lệ mắc tích luỹ
Aalen–Johansen (Austin, Lee & Fine 2016, PMID 26858290; Latouche và cs. 2013, PMID 23415868), kiểm định hazard dưới
phân phối tỷ lệ (nhóm × log t). Số tham chiếu dưới đây đo 06/12/2026 bằng R survival (finegray + coxph cluster,
ties = "breslow", timefix = FALSE; survfit đa trạng thái; coxph tt()) trên dữ liệu sinh xác định — lệch tương đối
≤ 1,8e-9 trên 5 cấu hình; SPSS COXREG (Breslow) khớp HR theo nguyên nhân.
Nối: chay_sap_g6 (tham số, mốc CIF, chỉ mục), hợp đồng SAP (họ «canh_tranh» độc quyền), cổng G6 (G6-AUTO-09 +
G6-AUTO-15), Bảng 1.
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
import mo_hinh_canh_tranh as MCT  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "canh_tranh"
TS = {"thoi_gian": "t", "su_kien": "ev", "nhom": "g"}
TS_HB = {**TS, "covariates": ["x0", "x1"], "moc_cif": [2.0, 5.0, 8.5]}
TOL = 1e-7  # lệch tương đối (chia max(1, |x|)) cho phép so với R


def _sinh(n: int, hat: int, lam=None, hb: int = 0, khong_ct: bool = False):
    """Hai nhóm xen kẽ; hazard biến cố quan tâm 0,10·exp(0,5·nhóm + 0,3·Σx), cạnh tranh 0,08·exp(−0,3·nhóm); kiểm
    duyệt đều 2–15. `lam`: làm tròn thời gian tới `lam` chữ số thập phân (tạo trùng thời điểm). Dữ liệu GIẢ LẬP — không
    PII."""
    import numpy as np

    rng = np.random.default_rng(hat)
    g = (np.arange(n) % 2).astype(float)
    X = rng.normal(0, 1, (n, hb))
    h1 = 0.10 * np.exp(0.5 * g + (X @ np.full(hb, 0.3) if hb else 0))
    h2 = 0.08 * np.exp(-0.3 * g)
    t1, t2, c = rng.exponential(1 / h1), rng.exponential(1 / h2), rng.uniform(2, 15, n)
    if khong_ct:
        t2 = np.full(n, 1e9)
    t = np.minimum.reduce([t1, t2, c])
    ev = np.where(t == t1, 1, np.where(t == t2, 2, 0))
    if lam is not None:
        t = np.maximum(np.round(t, lam), 10.0 ** -lam)
    return [{"t": float(t[i]), "ev": int(ev[i]), "g": int(g[i]), **{f"x{k}": float(X[i, k]) for k in range(hb)}}
            for i in range(n)]


# Số R đo 06/12/2026 (kb.R: finegray + coxph(cluster, breslow, timefix = FALSE) · coxph theo nguyên nhân · survfit
# đa trạng thái tại mốc · coxph tt(x · log t)).
R_TRUNG_0 = {  # _sinh(300, 1, lam=0): trùng thời điểm ở số nguyên, mốc mặc định = hết theo dõi chung (15)
    "n": 300, "fg_nhom_uoc": 0.181909165801078, "fg_nhom_se": 0.155750333549108,
    "cs1_nhom_uoc": 0.187177822412719, "cs1_nhom_se": 0.167880157618738,
    "cs2_nhom_uoc": -0.202985738535859, "cs2_nhom_se": 0.217349251797961,
    "cif_0_1_0_uoc": 0.535569361208454, "cif_0_1_0_se": 0.0461530523774884,
    "cif_0_2_0_uoc": 0.384987260987512, "cif_0_2_0_se": 0.0438042909995106,
    "cif_1_1_0_uoc": 0.613888858823475, "cif_1_1_0_se": 0.055366980988985,
    "cif_1_2_0_uoc": 0.337848990192639, "cif_1_2_0_se": 0.056239272516439,
    "tt_uoc": -0.0945965915533262, "tt_se": 0.195087829224087}
R_HB2 = {  # _sinh(400, 5, lam=1, hb=2), hiệp biến x0 + x1, mốc 2 · 5 · 8,5
    "n": 400, "fg_nhom_uoc": 0.665692896655086, "fg_nhom_se": 0.140300797781304,
    "fg_x0_uoc": 0.180836401639879, "fg_x0_se": 0.0707677320116885,
    "fg_x1_uoc": 0.178604565021488, "fg_x1_se": 0.0694123331543388,
    "cs1_nhom_uoc": 0.648636664611955, "cs1_nhom_se": 0.143424122699507,
    "cs1_x0_uoc": 0.215122153173346, "cs1_x0_se": 0.0712511405818673,
    "cs1_x1_uoc": 0.203748082164353, "cs1_x1_se": 0.0702205479377199,
    "cs2_nhom_uoc": -0.308698372536352, "cs2_nhom_se": 0.219672054597967,
    "cs2_x0_uoc": 0.159937601289259, "cs2_x0_se": 0.111497491181225,
    "cs2_x1_uoc": -0.0380240958612181, "cs2_x1_se": 0.107981799996837,
    "cif_0_1_0_uoc": 0.175, "cif_0_1_0_se": 0.0268677315752559,
    "cif_0_2_0_uoc": 0.105, "cif_0_2_0_se": 0.0216766002869453,
    "cif_0_1_1_uoc": 0.344342419198593, "cif_0_1_1_se": 0.0352896722813933,
    "cif_0_2_1_uoc": 0.27137889561043, "cif_0_2_1_se": 0.0330829686485995,
    "cif_0_1_2_uoc": 0.446176667046561, "cif_0_1_2_se": 0.0394563655394505,
    "cif_0_2_2_uoc": 0.296184056179853, "cif_0_2_2_se": 0.0349318709838654,
    "cif_1_1_0_uoc": 0.34, "cif_1_1_0_se": 0.0334962684488884,
    "cif_1_2_0_uoc": 0.08, "cif_1_2_0_se": 0.0191833260932509,
    "cif_1_1_1_uoc": 0.56885937546205, "cif_1_1_1_se": 0.0367118244052607,
    "cif_1_2_1_uoc": 0.14527727805089, "cif_1_2_1_se": 0.0254558167367245,
    "cif_1_1_2_uoc": 0.658664181795412, "cif_1_1_2_se": 0.0367847419180873,
    "cif_1_2_2_uoc": 0.175262442713848, "cif_1_2_2_se": 0.0285720820265553,
    "tt_uoc": 0.0286022451324276, "tt_se": 0.120492623924908}
R_KHONG_CT = {  # _sinh(200, 3, khong_ct=True): không có biến cố cạnh tranh ⇒ Fine–Gray trùng Cox thường
    "n": 200, "fg_nhom_uoc": 0.606738721099412, "fg_nhom_se": 0.196805610210193,
    "cs1_nhom_uoc": 0.606738721099412, "cs1_nhom_se": 0.198065223022814,
    "cif_0_1_0_uoc": 0.589902592734673, "cif_0_1_0_se": 0.0681820609400133, "cif_0_2_0_uoc": 0, "cif_0_2_0_se": 0,
    "cif_1_1_0_uoc": 0.841815289789427, "cif_1_1_0_se": 0.0543510168640211, "cif_1_2_0_uoc": 0, "cif_1_2_0_se": 0,
    "tt_uoc": 0.18620962635741, "tt_se": 0.158656548151154}


def _lech(py: dict, r: dict) -> float:
    assert set(py) == set(r), sorted(set(py) ^ set(r))
    return max(abs(py[k] - r[k]) / max(1.0, abs(r[k])) for k in r)


# ─────────────────────────────── số tham chiếu ───────────────────────────────
@pytest.mark.parametrize("ten, hang, ts, r", [
    ("trung_0", _sinh(300, 1, lam=0), TS, R_TRUNG_0),
    ("hai_hiep_bien_ba_moc", _sinh(400, 5, lam=1, hb=2), TS_HB, R_HB2),
    ("khong_canh_tranh", _sinh(200, 3, khong_ct=True), TS, R_KHONG_CT),
])
def test_khop_so_tham_chieu_r(ten, hang, ts, r):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    assert _lech(py, r) < TOL, ten


def test_ket_qua_day_du_va_uoc_luong_chinh_la_fine_gray():
    kq = P.tinh(L, _sinh(300, 1, lam=0), TS)
    assert kq["uoc_luong_chinh"] == "fine_gray.nhom" and kq["he_so"] == ["nhom"]
    assert kq["dem"]["tong"] == {"kiem_duyet": 70, "quan_tam": 143, "canh_tranh": 87} and kq["n_nhom"] == {
        "0": 150, "1": 150}
    fg = kq["fine_gray"]["nhom"]
    assert fg["hr_ci_95"][0] < fg["hr"] < fg["hr_ci_95"][1] and 0 < fg["p"] < 1
    # CIF: KTC thang log, cận trên ≤ 1; quan_tam + canh_tranh ≤ 1 tại mọi mốc
    for gg in ("0", "1"):
        for m in kq["cif"]["nhom"][gg]:
            for k in ("quan_tam", "canh_tranh"):
                lo, hi = m[k]["ci_95"]
                assert 0 <= lo <= m[k]["uoc"] <= hi <= 1
            assert m["quan_tam"]["uoc"] + m["canh_tranh"]["uoc"] <= 1 + 1e-12
    assert kq["cif"]["moc_mac_dinh"] is True and any("không định trước mốc" in c for c in kq["canh_bao"])
    assert "26858290" in " ".join(kq["nguon"]) and "8543964" in " ".join(kq["nguon"])


def test_khong_canh_tranh_fine_gray_trung_cox_thuong_va_canh_bao():
    kq = P.tinh(L, _sinh(200, 3, khong_ct=True), TS)
    assert abs(kq["fine_gray"]["nhom"]["uoc"] - kq["nguyen_nhan"]["quan_tam"]["nhom"]["uoc"]) < 1e-12
    assert kq["nguyen_nhan"]["canh_tranh"] is None and "không có biến cố cạnh tranh" in kq["nguyen_nhan"][
        "ly_do_canh_tranh"]
    assert any("Fine–Gray trùng Cox thường" in c for c in kq["canh_bao"])
    assert not [k for k in P.cac_so_doi_chieu(L, kq) if k.startswith("cs2_")]


def test_epv_thap_canh_bao_peduzzi():
    kq = P.tinh(L, _sinh(60, 9, lam=0, hb=4), {**TS, "covariates": ["x0", "x1", "x2", "x3"]})
    assert kq["epv"] == 6.0 and any("EPV = 6.0" in c and "8543964" in c for c in kq["canh_bao"])


def test_cif_can_tren_ktc_chan_o_1_va_cif_0_khong_co_ktc():
    """KTC thang log exp(log p ± z·se/p) có thể vượt 1 khi p gần 1 với mẫu nhỏ — cận trên phải chặn ở 1 (xác suất);
    p = 0 thì log không xác định ⇒ không báo KTC (không bịa)."""
    hang = ([{"t": float(i), "ev": 1 if i < 10 else 0, "g": 1} for i in range(1, 11)]
            + [{"t": float(i), "ev": [1, 2, 0][i % 3], "g": 0} for i in range(1, 11)])
    m = P.tinh(L, hang, {**TS, "moc_cif": [9.0]})["cif"]["nhom"]["1"][0]
    assert abs(m["quan_tam"]["uoc"] - 0.9) < 1e-12 and m["quan_tam"]["ci_95"][1] == 1.0
    assert m["canh_tranh"]["uoc"] == 0.0 and m["canh_tranh"]["ci_95"] is None


def test_moc_cif_dinh_truoc_khong_canh_bao_va_sap_xep():
    kq = P.tinh(L, _sinh(400, 5, lam=1, hb=2), {**TS_HB, "moc_cif": [8.5, 2.0, 5.0, 5.0]})
    assert [m["moc"] for m in kq["cif"]["nhom"]["0"]] == [2.0, 5.0, 8.5]
    assert kq["cif"]["moc_mac_dinh"] is False and not any("không định trước mốc" in c for c in kq["canh_bao"])


# ─────────────────────────────── từ chối, không đoán ───────────────────────────────
def _h(*dong):
    return [dict(zip(("t", "ev", "g"), d)) for d in dong]


_DU = _sinh(60, 9, lam=0)


@pytest.mark.parametrize("hang, ts, mau", [
    (_h((0, 1, 0), (2, 1, 1)), TS, r"thời gian phải > 0"),
    (_h((1, 3, 0), (2, 1, 1)), TS, r"mã phải là 0 \(kiểm duyệt\), 1"),
    (_h((1, 1, 2), (2, 1, 1)), TS, r"phải là 0 hoặc 1"),
    (_h((1, "x", 0), (2, 1, 1)), TS, r"phải là số"),
    (_h((1, 1, 0), (2, 1, 0)), TS, r"chỉ có một nhóm"),
    (_h((1, 1, 0), (2, 2, 1), (3, 0, 1)), TS, r"nhóm 1 không có biến cố quan tâm"),
    ([], TS, r"không có dòng dữ liệu"),
    (_DU, {**TS, "covariates": ["g"]}, r"vừa là nhóm vừa là hiệp biến"),
    ([dict(h, hang_so=1.0) for h in _DU], {**TS, "covariates": ["hang_so"]}, r"suy biến"),
    (_DU, {**TS, "moc_cif": [0.0]}, r"mốc CIF 0 phải > 0"),
    (_DU, {**TS, "moc_cif": [500.0]}, r"vượt thời gian theo dõi tối đa"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau):
        P.tinh(L, hang, ts)


def test_tach_hoan_toan_tu_choi_khong_bao_he_so_vo_han():
    # nhóm 1 có biến cố quan tâm rất sớm, nhóm 0 rất muộn ⇒ hệ số phân kỳ
    hang = ([{"t": 0.1 + 0.01 * i, "ev": 1, "g": 1} for i in range(30)]
            + [{"t": 50.0 + i, "ev": 1 if i % 3 else 2, "g": 0} for i in range(30)])
    with pytest.raises(P.TuChoi, match="phân kỳ|suy biến|không hội tụ"):
        P.tinh(L, hang, TS)


# ─────────────────────────────── giả định G6-AUTO-15 ───────────────────────────────
def test_gia_dinh_ti_le_epv_va_khong_canh_tranh():
    kq = P.tinh(L, _sinh(300, 1, lam=0), TS)
    k = {x["kiem"]: x for x in GD.chan_doan({"loai_dac_thu": L, "dac_thu": kq})}
    assert k["ti_le_duoi_phan_phoi"]["ket_qua"] == "dat" and k["epv"]["ket_qua"] == "dat" and "co_canh_tranh" not in k
    # vi phạm tỷ lệ ⇒ cần xử lý định trước «cox_thoi_gian» (bộ máy chưa chạy) ⇒ đỏ nếu SAP không khai
    k = {x["kiem"]: x for x in GD._dac_thu(L, dict(kq, ti_le={"uoc": 0.4, "se": 0.1, "p": 1e-4}), {})}
    assert k["ti_le_duoi_phan_phoi"]["ket_qua"] == "vi_pham" and k["ti_le_duoi_phan_phoi"]["xu_ly_can"] == \
        "cox_thoi_gian"
    # EPV < 10 ⇒ vi phạm không có xử lý định trước
    k = {x["kiem"]: x for x in GD._dac_thu(L, dict(kq, epv=6.0), {})}
    assert k["epv"]["ket_qua"] == "vi_pham" and k["epv"]["xu_ly_can"] is None
    dat, loi = GD.phan_quyet(list(k.values()), {"co_truong": True, "xu_ly": [], "o_trong": False})
    assert dat is False and loi
    # kiểm định không khớp được / tóm tắt cũ ⇒ chưa đo (không bao giờ xanh)
    k = {x["kiem"]: x for x in GD._dac_thu(L, dict(kq, ti_le={"ly_do": "không khớp được"}), {})}
    assert k["ti_le_duoi_phan_phoi"]["ket_qua"] == "chua_do"
    k = {x["kiem"]: x for x in GD._dac_thu(L, {k_: v for k_, v in kq.items() if k_ not in ("ti_le", "epv")}, {})}
    assert k["ti_le_duoi_phan_phoi"]["ket_qua"] == "chua_do" and k["epv"]["ket_qua"] == "chua_do"
    # không có biến cố cạnh tranh ⇒ thông tin (không đỏ)
    k = {x["kiem"]: x for x in GD._dac_thu(L, P.tinh(L, _sinh(200, 3, khong_ct=True), TS), {})}
    assert k["co_canh_tranh"]["ket_qua"] == "thong_tin"


# ─────────────────────────────── trình bày ───────────────────────────────
def test_trinh_bay_ket_qua():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(300, 1, lam=0), TS), None)
    for x in ("| Tổng | 300 | 143 | 87 | 70 |", "Fine–Gray — HR dưới phân phối", "**(ước lượng chính)**",
              "Cox theo nguyên nhân — biến cố cạnh tranh", "Tỷ lệ mắc tích luỹ (Aalen–Johansen)",
              "mốc mặc định: hết theo dõi chung", "nhóm × log t", "26858290", "23415868", "Cần bác sĩ kiểm chứng"):
        assert x in md, x
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _sinh(200, 3, khong_ct=True), TS), None)
    assert "HR theo nguyên nhân của biến cố cạnh tranh: không ước lượng" in md


def test_cu_phap_r_va_spss(tmp_path):
    r = P.kich_ban_r(L, TS_HB, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("finegray(Surv(cr_t, cr_ev) ~ .", 'etype = "qt"', "weights = fgwt", "cluster = cr_id",
              'ties = "breslow"', "timefix = FALSE", "Surv(cr_t, cr_e == 1)", "Surv(cr_t, cr_e == 2)",
              "survfit(Surv(cr_t, cr_ev) ~ 1", "tt = function(x, t, ...) x * log(t)", "moc <- c(2.0, 5.0, 8.5)",
              'cr_h0 = as.numeric(df[["x0"]])'):
        assert x in r, x
    assert "min(tapply(d$cr_t, d$cr_g, max))" in P.kich_ban_r(L, TS, tmp_path / "d.csv", tmp_path / "r.txt")
    sps = P.kich_ban_spss(L, TS_HB, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "COMPUTE cr_e1 = (ev = 1).", "COMPUTE cr_e2 = (ev = 2).",
              "COXREG cr_t /STATUS=cr_e1(1) /METHOD=ENTER cr_g x0 x1", "COXREG cr_t /STATUS=cr_e2(1)",
              "'Variables in the Equation'"):
        assert x in sps, x


def test_so_doi_chieu_la_so_python_thuan():
    """repr của np.float64 là «np.float64(…)» — kịch bản đọc/ghi văn bản (Rscript giả, nhật ký) cần số Python thuần."""
    kq = P.tinh(L, _sinh(400, 5, lam=1, hb=2), TS_HB)
    assert all(type(v) in (int, float) for v in P.cac_so_doi_chieu(L, kq).values())
    assert all(type(m[k]["uoc"]) is float and type(m["moc"]) is float for gg in ("0", "1")
               for m in kq["cif"]["nhom"][gg] for k in ("quan_tam", "canh_tranh"))


def test_spss_chi_doi_chieu_hr_theo_nguyen_nhan():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _sinh(400, 5, lam=1, hb=2), TS_HB))
    ds = P.dai_luong_spss(L, py)
    assert ds and all(k.startswith(("cs1_", "cs2_")) for k in ds) and "cs2_x1_se" in ds
    assert not [k for k in ds if k.startswith(("fg_", "cif_", "tt_"))]


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "suppressMessages(library(survival)); "
                               "stopifnot(exists('finegray'))"], capture_output=True, timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R (survival)")
@pytest.mark.parametrize("ten, hang, ts", [
    ("trung_0", _sinh(300, 1, lam=0), TS),
    ("hai_hiep_bien_ba_moc", _sinh(400, 5, lam=1, hb=2), TS_HB),
    ("khong_canh_tranh", _sinh(200, 3, khong_ct=True), TS),
])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang, ts):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    kc = P.kiem_cheo(L, ts, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert (tmp_path / "r" / "G6_canh_tranh.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch sHR ⇒ LECH."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _sinh(300, 1, lam=0)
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
    lech["fg_nhom_uoc"] = py["fg_nhom_uoc"] + 0.001
    kc = P.kiem_cheo(L, TS, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_tham_so_va_moc_cif(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI)
    assert CS.THAM_SO["thoi_gian"][0] == "--thoi-gian" and CS.THAM_SO["su_kien"][0] == "--su-kien"
    assert CS.THAM_SO["moc_cif"] == ("--moc-cif", "ds_so")
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "nguy cơ cạnh tranh",
                         "tham_so": {"loai_dac_thu": L, "thoi_gian": "thang_theo_doi", "nhom": "nhom_can_thiep"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: su_kien" in x for x in loi), loi
    for xau in ([], [12, -1], [True], ["12"], [float("inf")], 12):
        dt["phan_tich"][0]["tham_so"] |= {"su_kien": "ma_su_kien", "moc_cif": xau}
        loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
        assert any("moc_cif: cần danh sách số dương" in x for x in loi), (xau, loi)
    dt["phan_tich"][0]["tham_so"] |= {"moc_cif": [12, 365.2425], "covariates": ["tuoi", "egfr"]}
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--thoi-gian") + 1] == "thang_theo_doi"
    assert ds[ds.index("--su-kien") + 1] == "ma_su_kien" and ds[ds.index("--nhom") + 1] == "nhom_can_thiep"
    # repr giữ đủ chữ số (format "g" làm tròn 365.2425 thành 365.242 — lệch mốc SAP)
    assert ds[ds.index("--moc-cif") + 1] == "12.0,365.2425" and ds[ds.index("--covariates") + 1] == "tuoi,egfr"
    # tham số của loại khác ⇒ lỗi «không áp dụng»
    dt["phan_tich"][0]["tham_so"] |= {"ma_nguoi": "ma_bn"}
    assert any("không áp dụng" in x and "ma_nguoi" in x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [])


def test_chi_muc_g6_doc_nhanh():
    kq = P.tinh(L, _sinh(400, 5, lam=1, hb=2), TS_HB)
    u = CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq})
    x = u["canh_tranh"]
    assert x["shr"] == kq["fine_gray"]["nhom"]["hr"] and x["hr_quan_tam"] == kq["nguyen_nhan"]["quan_tam"]["nhom"]["hr"]
    assert x["bien_co"] == kq["dem"]["tong"] and [m["moc"] for m in x["cif"]["1"]] == [2.0, 5.0, 8.5]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("sHR Fine–Gray nhóm 1,95 (KTC 95% 1,48–2,56); p < 0,001") and "CIF tại 8,50" in s
    assert "biến cố cạnh tranh 0,73" in s and "n = 400, 210 biến cố quan tâm, 89 cạnh tranh" in s
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L,
                                                       "dac_thu": P.tinh(L, _sinh(200, 3, khong_ct=True), TS)}))
    assert "biến cố cạnh tranh" not in s.split("CIF")[0] and "0 cạnh tranh" in s


def test_cli_tu_choi_khi_thieu_tham_so_va_moc_sai(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--thoi-gian", "t", "--nhom", "g"]) == 2
    assert "thiếu tham số: su_kien" in capsys.readouterr().out
    assert P.main(["--study", "khong-co", "--loai", L, "--thoi-gian", "t", "--su-kien", "ev", "--nhom", "g",
                   "--moc-cif", "12,mot-nam"]) == 2
    assert "--moc-cif phải là các số" in capsys.readouterr().out


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_canh_tranh_doc_quyen_va_khong_nuot_ho_cu():
    for s in ("Mô hình Fine–Gray; HR dưới phân phối (subdistribution hazard ratio)",
              "Fine and Gray model for competing risks",
              "Hồi quy Cox; hazard ratio; tử vong do nguyên nhân khác là biến cố cạnh tranh",
              "Tỷ lệ mắc tích luỹ Aalen-Johansen; cumulative incidence function"):
        assert HD.ho_mo_hinh(s) == {"canh_tranh"}, s
    # ô [CẦN …] chưa điền không phải phương pháp đã khai; Cox/KM thường giữ họ cox; ROC phụ thuộc thời gian giữ roc
    assert HD.ho_mo_hinh("Hồi quy Cox; hazard ratio; [CẦN THỐNG KÊ VIÊN: vd Fine–Gray nếu có nguy cơ cạnh tranh]") == {
        "cox"}
    assert HD.ho_mo_hinh("Kaplan–Meier; log-rank; hồi quy Cox") == {"cox"}
    assert HD.ho_mo_hinh("AUC ROC; competing risk time-dependent ROC") == {"roc"}
    # đo lặp không nuốt nguy cơ cạnh tranh (luật canh_tranh đứng trước)
    assert HD.ho_mo_hinh("Fine-Gray; mô hình hỗn hợp cho độ nhạy") == {"canh_tranh"}


def test_cong_g6_doi_chieu_canh_tranh():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _sinh(300, 1, lam=0), TS)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"canh_tranh"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["canh_tranh"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["cox"]}}, tom)
    assert dat is False and "canh_tranh" in ct


def test_cong_g6_ho_script_canh_tranh():
    for s in ("fg <- finegray(Surv(t, ev) ~ ., data = d)", "crr(ftime, fstatus, cov1)", "ci <- cuminc(t, ev, g)",
              "FGR(Hist(t, ev) ~ g, data = d, cause = 1)", "ajf = AalenJohansenFitter(); ajf.fit(t, ev)",
              "kq = canh_tranh(hang, 't', 'ev', 'g')"):
        assert G6Q._ho_mo_hinh_script(s)[0] == "canh_tranh", s
    # Cox coi biến cố cạnh tranh là kiểm duyệt ⇒ họ cox, KHÔNG thuộc SAP nguy cơ cạnh tranh (họ độc quyền)
    ho_sap = HD.ho_mo_hinh("Mô hình Fine–Gray; HR dưới phân phối")
    assert G6Q._ho_mo_hinh_script("m <- coxph(Surv(t, ev == 1) ~ g, data = d)")[0] not in ho_sap


def test_bang1_canh_tranh_nhom_va_bo_cot_thoi_gian_su_kien(tmp_path, monkeypatch):
    import pandas as pd

    df = pd.DataFrame({"t": [1.0, 2.0, 3.0, 4.0], "ev": [1, 2, 0, 1], "g": [0, 1, 0, 1], "tuoi": [70, 60, 50, 40],
                       "egfr": [55.0, 60.0, 80.0, 90.0]})
    ts = {**TS, "covariates": ["egfr"]}
    ds = P._bien_bang1(df, L, ts, "g")
    assert {"t", "ev", "g"}.isdisjoint(ds) and {"tuoi", "egfr"} <= set(ds)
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
    # quần thể Bảng 1 = quần thể phân tích: đủ thời gian, sự kiện, nhóm VÀ hiệp biến; chia cột theo nhóm
    assert set(thay["can"]) == {"t", "ev", "g", "egfr"} and thay["nhom"] == "g"


def test_hang_so_bo_may_on_dinh():
    assert MCT.MA_SU_KIEN == {0: "kiem_duyet", 1: "quan_tam", 2: "canh_tranh"} and MCT.EPV_TOI_THIEU == 10
