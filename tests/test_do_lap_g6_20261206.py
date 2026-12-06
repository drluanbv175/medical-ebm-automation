# -*- coding: utf-8 -*-
"""ĐO LẶP ở G6 (06/12/2026, phần B M1 đánh giá cổng G6): loại phân tích `do_lap` của phan_tich_thiet_ke_dac_thu.

Bộ máy `mo_hinh_do_lap.py`: mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên theo người (Laird & Ware 1982, PMID
7168798), REML dạng đóng, bậc tự do Satterthwaite giải tích (Luke 2017, PMID 27620283); hoặc GEE tương quan trao đổi
được, sai số chuẩn vững (Zeger & Liang 1986, PMID 3719049), liên tục hoặc nhị phân–logit. Số tham chiếu dưới đây đo
06/12/2026 trên dữ liệu sinh xác định (60 người × 4 lần đo, đủ và thiếu ~18% lần đo sau nền): LMM khớp SPSS MIXED tới
1e-12 và pbkrtest::SATmodcomp tới 1e-8; GEE khớp geepack::geeglm và SPSS GENLIN ADJUSTCORR=NO tới 1e-13.
Nối: chay_sap_g6 (tham số, chỉ mục), hợp đồng SAP (họ «do_lap» độc quyền), cổng G6 (G6-AUTO-09 + G6-AUTO-15).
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
import mo_hinh_do_lap as MDL  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "do_lap"
TS = {"outcome": "y", "ma_nguoi": "ma", "thoi_diem": "thoi_diem"}
TS_NHOM = {**TS, "nhom": "nhom"}
TS_GEE = {**TS_NHOM, "mo_hinh_do_lap": "gee"}
TS_GEE_NP = {**TS_GEE, "outcome": "yb", "kieu_ket_cuc": "nhi_phan"}
RTOL = 1e-7


def _dai(thieu: bool = False):
    """60 người × 4 lần đo, hai nhóm xen kẽ, hệ số chặn ngẫu nhiên N(0; 1,2²), nhiễu N(0; 0,6²); độ dốc −0,10/lần đo
    và hiệu độ dốc nhóm −0,25. `thieu`: bỏ ngẫu nhiên ~18% lần đo SAU nền (209 dòng). Dữ liệu GIẢ LẬP — không PII."""
    import numpy as np

    rng = np.random.default_rng(20261206)
    hang = []
    for i in range(60):
        nhom, b = i % 2, rng.normal(0, 1.2)
        for t in range(4):
            y = 7.5 + b - 0.10 * t - 0.25 * nhom * t + rng.normal(0, 0.6)
            hang.append({"ma": f"N{i:03d}", "nhom": nhom, "thoi_diem": t, "y": round(y, 3), "yb": int(y > 7.3)})
    if not thieu:
        return hang
    r = np.random.default_rng(7).random(len(hang))
    return [h for h, u in zip(hang, r) if not (h["thoi_diem"] > 0 and u < 0.18)]


def _bien():
    """Dữ liệu ép phương sai giữa người về 0 (trừ 90% độ lệch trung bình người) ⇒ nghiệm biên REML."""
    import random

    rd = random.Random(3)
    hang = [{"ma": f"B{i:02d}", "thoi_diem": t, "nhom": i % 2, "y": round(5 + 0.2 * t + rd.gauss(0, 1), 4)}
            for i in range(30) for t in range(4)]
    tb = {}
    for r in hang:
        tb.setdefault(r["ma"], []).append(r["y"])
    for r in hang:
        r["y"] = round(r["y"] - 0.9 * (sum(tb[r["ma"]]) / 4 - 5.3), 4)
    return hang


# ─────────────────────────────── số tham chiếu ───────────────────────────────
def test_lmm_khop_so_tham_chieu_spss_pbkrtest():
    kq = P.tinh(L, _dai(True), TS_NHOM)
    assert (kq["n_nguoi"], kq["n_quan_sat"], kq["mo_hinh"], kq["uoc_luong_chinh"]) == (60, 209, "lmm", "nhom_thoi_diem")
    h = kq["he_so"]
    assert h["nhom_thoi_diem"]["uoc"] == pytest.approx(-0.3160263925171, rel=RTOL)
    assert h["nhom_thoi_diem"]["se"] == pytest.approx(0.0715214185877, rel=RTOL)
    assert h["nhom_thoi_diem"]["df"] == pytest.approx(148.6000611318, rel=1e-6)
    assert h["chan"]["df"] == pytest.approx(68.4250575839, rel=1e-6)
    assert h["nhom"]["df"] == pytest.approx(68.4594062302, rel=1e-6)
    assert h["thoi_diem"]["df"] == pytest.approx(149.1455628573, rel=1e-6)
    assert kq["sigma2_u"] == pytest.approx(1.58241012637, rel=RTOL)
    assert kq["sigma2_e"] == pytest.approx(0.32681395352, rel=RTOL)
    assert kq["icc"] == pytest.approx(1.58241012637 / (1.58241012637 + 0.32681395352), rel=RTOL)
    assert kq["nghiem_bien"] is False and kq["canh_bao"] == [] and kq["se_sigma2"]["u"] > 0
    from scipy import stats

    x = h["nhom_thoi_diem"]
    q = stats.t.ppf(0.975, x["df"])
    assert x["ci_95"] == pytest.approx([x["uoc"] - q * x["se"], x["uoc"] + q * x["se"]])
    assert x["p"] == pytest.approx(2 * stats.t.sf(abs(x["uoc"] / x["se"]), x["df"]))


def test_lmm_can_bang_bac_tu_do_trong_nguoi_bang_178():
    """Thiết kế cân bằng: hệ số trong người (thời điểm, nhóm × thời điểm) có df = N − n_người − 2 = 240 − 60 − 2 = 178
    — đúng bậc tự do «trong người» cổ điển (SPSS MIXED in đúng 178,0)."""
    kq = P.tinh(L, _dai(), TS_NHOM)
    assert kq["he_so"]["thoi_diem"]["df"] == pytest.approx(178.0, rel=1e-7)
    assert kq["he_so"]["nhom_thoi_diem"]["df"] == pytest.approx(178.0, rel=1e-7)
    assert kq["so_lan_do"] == {"it_nhat": 4, "trung_vi": 4.0, "nhieu_nhat": 4, "so_nguoi_mot_lan": 0}


def test_lmm_mot_nhom_uoc_luong_chinh_la_do_doc():
    kq = P.tinh(L, _dai(True), TS)
    assert kq["uoc_luong_chinh"] == "thoi_diem" and set(kq["he_so"]) == {"chan", "thoi_diem"}
    assert kq["n_nguoi_nhom"] is None and kq["cot"]["nhom"] is None


def test_gee_lien_tuc_va_nhi_phan_khop_so_tham_chieu():
    kq = P.tinh(L, _dai(True), TS_GEE)
    x = kq["he_so"]["nhom_thoi_diem"]
    assert x["uoc"] == pytest.approx(-0.31474503804361, rel=RTOL)
    assert x["se"] == pytest.approx(0.06538250673935889, rel=RTOL)
    assert kq["alpha"] == pytest.approx(0.8558796533832269, rel=RTOL)
    assert kq["scale"] == pytest.approx(1.9033899961805836, rel=RTOL)
    assert x["df"] is None
    assert x["ci_95"] == pytest.approx([x["uoc"] - MDL.Z975 * x["se"], x["uoc"] + MDL.Z975 * x["se"]])
    assert "or" not in x and kq["canh_bao"] == []  # 60 người > 40
    kq = P.tinh(L, _dai(True), TS_GEE_NP)
    x = kq["he_so"]["nhom_thoi_diem"]
    assert x["uoc"] == pytest.approx(-0.29847169142851515, rel=RTOL)
    assert x["se"] == pytest.approx(0.17343529689379103, rel=RTOL)
    assert kq["alpha"] == pytest.approx(0.5389612785087501, rel=RTOL)
    assert kq["scale"] is None and x["or"] == pytest.approx(2.718281828459045 ** x["uoc"])
    assert x["or_ci_95"][0] < x["or"] < x["or_ci_95"][1]


def test_gee_it_nguoi_canh_bao_mancl_derouen():
    hang = [h for h in _dai() if int(h["ma"][1:]) < 30]
    kq = P.tinh(L, hang, TS_GEE)
    assert kq["n_nguoi"] == 30 and any("11252587" in c and "≤ 40" in c for c in kq["canh_bao"])


def test_nghiem_bien_reml_df_hoi_quy_thuong_va_khong_doi_chieu_p():
    kq = P.tinh(L, _bien(), TS_NHOM)
    assert kq["nghiem_bien"] is True and kq["sigma2_u"] == 0.0 and kq["icc"] == 0.0 and kq["se_sigma2"] is None
    assert {h["df"] for h in kq["he_so"].values()} == {116.0}  # 120 lần đo − 4 hệ số
    assert any("nghiệm biên" in c for c in kq["canh_bao"])
    so = P.cac_so_doi_chieu(L, kq)
    assert not [k for k in so if k.endswith(("_p", "_ci_duoi", "_ci_tren")) or k.startswith("df_")], so
    assert {"nhom_thoi_diem_uoc", "nhom_thoi_diem_se", "sigma2_u", "sigma2_e", "icc"} <= set(so)


def test_dai_luong_doi_chieu_bon_cau_hinh():
    so = P.cac_so_doi_chieu(L, P.tinh(L, _dai(True), TS_NHOM))
    he = {f"{k}_{x}" for k in MDL.HE_SO for x in ("uoc", "se", "p", "ci_duoi", "ci_tren")} | {
        f"df_{k}" for k in MDL.HE_SO}
    assert set(so) == he | {"n_nguoi", "n_quan_sat", "sigma2_u", "sigma2_e", "icc"}
    so = P.cac_so_doi_chieu(L, P.tinh(L, _dai(True), TS_GEE))
    he = {f"{k}_{x}" for k in MDL.HE_SO for x in ("uoc", "se", "p", "ci_duoi", "ci_tren")}
    assert set(so) == he | {"n_nguoi", "n_quan_sat", "alpha", "scale"}
    assert "scale" not in P.cac_so_doi_chieu(L, P.tinh(L, _dai(True), TS_GEE_NP))
    so = P.cac_so_doi_chieu(L, P.tinh(L, _dai(True), TS))
    assert not [k for k in so if k.startswith(("nhom", "df_nhom"))]


# ─────────────────────────────── từ chối, không đoán ───────────────────────────────
def _h(*dong):
    return [dict(zip(("ma", "thoi_diem", "y", "nhom"), d)) for d in dong]


@pytest.mark.parametrize("hang, ts, mau", [
    (_h(("a", 0, 1.0, 0), ("a", 1, 2.0, 1), ("b", 0, 1.0, 0), ("b", 1, 3.0, 0)), TS_NHOM, "khác nhau giữa các lần đo"),
    (_h(("a", 0, 1.0, 0), ("a", 0, 2.0, 0), ("b", 0, 1.0, 1), ("b", 1, 3.0, 1)), TS_NHOM,
     "cùng người và cùng thời điểm"),
    (_h(("a", 0, 1.0, 0), ("a", 1, 2.0, 0), ("b", 0, 1.0, 1), ("c", 1, 3.0, 1)), TS, "chỉ 1 người có ≥ 2 lần đo"),
    (_h(("a", 0, "x", 0), ("a", 1, 2.0, 0)), TS, "phải là số"),
    (_h(("a", 0, 1.0, 2), ("a", 1, 2.0, 2)), TS_NHOM, "phải là 0 hoặc 1"),
    (_h(("a", 0, 1.0, 0), ("a", 0.0, 2.0, 0)), TS, "cùng người và cùng thời điểm"),
    (_h(("a", 1, 1.0, 0), ("a", 2, 2.0, 0), ("b", 1, 1.5, 0), ("b", 2, 2.5, 0)), TS_NHOM, "suy biến"),  # một nhóm
    (_dai()[:8], {**TS, "kieu_ket_cuc": "nhi_phan", "mo_hinh_do_lap": "lmm"}, "GLMM"),
    (_dai()[:8], {**TS, "mo_hinh_do_lap": "glmm"}, "mo_hinh_do_lap phải thuộc"),
    (_dai()[:8], {**TS, "kieu_ket_cuc": "dem"}, "kieu_ket_cuc phải thuộc"),
    (_dai()[:8], {**TS, "kieu_ket_cuc": "nhi_phan", "mo_hinh_do_lap": "gee"}, "phải là 0 hoặc 1"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau):
        P.tinh(L, hang, ts)


def test_ma_nguoi_so_thuc_va_chuoi_la_cung_mot_nguoi():
    hang = [{"ma": 1.0, "thoi_diem": 0, "y": 1.0}, {"ma": "1", "thoi_diem": 0, "y": 2.0}]
    with pytest.raises(P.TuChoi, match="cùng người"):
        P.tinh(L, hang + _dai()[:8], TS)


# ─────────────────────────────── giả định: xu hướng tuyến tính ───────────────────────────────
def test_phi_tuyen_bat_duoc_xu_huong_bac_hai_ca_lmm_lan_gee():
    hang = [dict(h, y=round(h["y"] + 0.4 * h["thoi_diem"] ** 2, 3)) for h in _dai()]
    for ts in (TS_NHOM, TS_GEE):
        pt = P.tinh(L, hang, ts)["phi_tuyen"]
        assert pt["df"] == 2 and pt["p"] < 1e-6 and "nhóm × t²" in pt["phep"], (ts, pt)
    pt = P.tinh(L, hang, TS)["phi_tuyen"]
    assert pt["df"] == 1 and pt["p"] < 1e-6


def test_phi_tuyen_hai_thoi_diem_khong_ap_dung():
    hang = [h for h in _dai() if h["thoi_diem"] in (0, 3)]
    pt = P.tinh(L, hang, TS_NHOM)["phi_tuyen"]
    assert "chỉ 2 thời điểm" in pt["ly_do"] and "p" not in pt


def test_gia_dinh_g6_auto_15_bon_nhanh():
    kq = P.tinh(L, _dai(True), TS_NHOM)
    tom = {"loai_dac_thu": L, "dac_thu": kq}
    k = {x["kiem"]: x for x in GD.chan_doan(tom)}
    assert k["hoi_tu"]["ket_qua"] == "dat"
    assert k["tuyen_tinh_thoi_gian"]["ket_qua"] == ("dat" if kq["phi_tuyen"]["p"] >= 0.05 else "vi_pham")
    # phi tuyến có ý nghĩa ⇒ vi phạm KHÔNG có cách xử lý định trước ⇒ phán quyết đỏ
    dt = dict(kq, phi_tuyen={"thong_ke": 30.0, "df": 2, "p": 1e-7, "phep": "Wald"})
    k = {x["kiem"]: x for x in GD._dac_thu(L, dt, {})}
    assert k["tuyen_tinh_thoi_gian"]["ket_qua"] == "vi_pham" and k["tuyen_tinh_thoi_gian"]["xu_ly_can"] is None
    dat, loi = GD.phan_quyet(list(k.values()), {"co_truong": True, "xu_ly": [], "o_trong": False})
    assert dat is False and loi
    # hai thời điểm ⇒ không áp dụng; tóm tắt cũ không có phi_tuyen ⇒ chưa đo
    k = {x["kiem"]: x for x in GD._dac_thu(L, dict(kq, phi_tuyen={"ly_do": "chỉ 2 thời điểm"}), {})}
    assert k["tuyen_tinh_thoi_gian"]["ket_qua"] == "khong_ap_dung"
    k = {x["kiem"]: x for x in GD._dac_thu(L, {k_: v for k_, v in kq.items() if k_ != "phi_tuyen"}, {})}
    assert k["tuyen_tinh_thoi_gian"]["ket_qua"] == "chua_do"
    # nghiệm biên ⇒ thông tin (không đỏ, không chặn)
    k = {x["kiem"]: x for x in GD._dac_thu(L, P.tinh(L, _bien(), TS_NHOM), {})}
    assert k["hoi_tu"]["ket_qua"] == "thong_tin"
    # GEE: > 40 người đạt; ≤ 40 vi phạm không có xử lý định trước
    k = {x["kiem"]: x for x in GD._dac_thu(L, {"mo_hinh": "gee", "n_nguoi": 60, "phi_tuyen": {"ly_do": "x"}}, {})}
    assert k["so_nguoi_gee"]["ket_qua"] == "dat"
    k = {x["kiem"]: x for x in GD._dac_thu(L, {"mo_hinh": "gee", "n_nguoi": 40, "phi_tuyen": {"ly_do": "x"}}, {})}
    assert k["so_nguoi_gee"]["ket_qua"] == "vi_pham" and k["so_nguoi_gee"]["xu_ly_can"] is None
    k = {x["kiem"]: x for x in GD._dac_thu(L, {"phi_tuyen": {"ly_do": "x"}}, {})}
    assert k["mo_hinh"]["ket_qua"] == "chua_do"


# ─────────────────────────────── trình bày ───────────────────────────────
def test_trinh_bay_ket_qua_lmm_va_gee_logit():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _dai(True), TS_NHOM), None)
    assert "60 người, 209 lần đo" in md and "ICC" in md and "Bậc tự do" in md
    assert "Khác biệt độ dốc giữa hai nhóm (nhóm 1 − nhóm 0) **(ước lượng chính)**" in md
    assert "7168798" in md and "27620283" in md
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _dai(True), TS_GEE_NP), None)
    assert "OR (KTC 95%)" in md and "(logit)" in md and "α =" in md and "Bậc tự do" not in md and "3719049" in md


# ─────────────────────────────── kiểm chéo R + SPSS ───────────────────────────────
def test_cu_phap_r_va_spss_dung_mo_hinh(tmp_path):
    r = P.kich_ban_r(L, TS_NHOM, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("lmer(", "(1 | dl_ma)", "REML = TRUE", "SATmodcomp(", "isSingular(m)", "dl_t:dl_g"):
        assert x in r, x
    r = P.kich_ban_r(L, TS_GEE_NP, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("geeglm(", 'corstr = "exchangeable"', "family = binomial", "epsilon = 1e-10"):
        assert x in r, x
    assert 'ghi("scale"' not in r and 'ghi("scale"' in P.kich_ban_r(L, TS_GEE, tmp_path / "d.csv", tmp_path / "r.txt")
    sps = P.kich_ban_spss(L, TS_NHOM, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("SET OLANG=ENGLISH.", "MIXED dl_y WITH dl_t dl_g dl_gt", "/RANDOM=INTERCEPT | SUBJECT(ma) COVTYPE(VC)",
              "/METHOD=REML", "SORT CASES BY ma (A) dl_t (A)."):
        assert x in sps, x
    sps = P.kich_ban_spss(L, TS_GEE_NP, tmp_path / "d.csv", tmp_path / "kq.xml")
    for x in ("GENLIN dl_y (REFERENCE=FIRST) WITH", "DISTRIBUTION=BINOMIAL LINK=LOGIT", "CORRTYPE=EXCHANGEABLE",
              "ADJUSTCORR=NO", "COVB=ROBUST"):
        assert x in sps, x
    assert "SCALE=MLE" in P.kich_ban_spss(L, TS_GEE, tmp_path / "d.csv", tmp_path / "kq.xml")


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        ok = subprocess.run([str(CR.tim_r()), "-e", "suppressMessages({library(lme4); library(pbkrtest); "
                             "library(geepack)})"], capture_output=True, timeout=120).returncode == 0
        return ok
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R (lme4 + pbkrtest + geepack)")
@pytest.mark.parametrize("ten, hang, ts", [
    ("lmm_nhom", _dai(True), TS_NHOM),
    ("lmm_mot_nhom", _dai(True), TS),
    ("gee_lien_tuc", _dai(True), TS_GEE),
    ("gee_nhi_phan", _dai(True), TS_GEE_NP),
    ("lmm_nghiem_bien", _bien(), TS_NHOM),
])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang, ts):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    kc = P.kiem_cheo(L, ts, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert (tmp_path / "r" / "G6_do_lap.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch hiệu độ dốc ⇒ LECH."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _dai(True)
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS_NHOM))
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
    kc = P.kiem_cheo(L, TS_NHOM, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
    assert kc["phan_mem"]["spss"]["trang_thai"] == "KHONG_DO_DUOC" and kc["trang_thai"] == "KHONG_DO_DUOC"
    lech["nhom_thoi_diem_uoc"] = py["nhom_thoi_diem_uoc"] + 0.001
    kc = P.kiem_cheo(L, TS_NHOM, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"


def test_spss_khong_so_so_nguoi_so_lan_do():
    py = P.cac_so_doi_chieu(L, P.tinh(L, _dai(True), TS_NHOM))
    ds = P.dai_luong_spss(L, py)
    assert "n_nguoi" not in ds and "n_quan_sat" not in ds and "nhom_thoi_diem_uoc" in ds


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI)
    assert CS.THAM_SO["ma_nguoi"][0] == "--ma-nguoi" and CS.THAM_SO["mo_hinh_do_lap"][0] == "--mo-hinh-do-lap"
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "đo lặp",
                         "tham_so": {"loai_dac_thu": L, "outcome": "hba1c", "ma_nguoi": "ma_bn"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: thoi_diem" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"thoi_diem": "thang", "mo_hinh_do_lap": "glmm"}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("mo_hinh_do_lap phải thuộc" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"mo_hinh_do_lap": "gee", "nhom": "nhom_can_thiep"}
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--ma-nguoi") + 1] == "ma_bn"
    assert ds[ds.index("--mo-hinh-do-lap") + 1] == "gee" and ds[ds.index("--thoi-diem") + 1] == "thang"


def test_chi_muc_g6_doc_nhanh_lmm_va_gee_logit():
    kq = P.tinh(L, _dai(True), TS_NHOM)
    u = CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq})
    x = kq["he_so"]["nhom_thoi_diem"]
    assert u["do_lap"]["uoc_luong"] == x["uoc"] and u["do_lap"]["df"] == x["df"] and u["do_lap"]["icc"] == kq["icc"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("Hiệu độ dốc nhóm × thời điểm -0,32") and "mô hình hỗn hợp, 60 người, 209 lần đo" in s
    assert "ICC" in s
    kq = P.tinh(L, _dai(True), TS_GEE_NP)
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq}))
    assert s.startswith("Hiệu độ dốc nhóm × thời điểm OR 0,74") and "GEE" in s and "α" in s
    kq = P.tinh(L, _dai(True), TS)
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq}))
    assert s.startswith("Độ dốc theo thời điểm")


def test_cli_tu_choi_khi_thieu_tham_so(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--outcome", "y", "--ma-nguoi", "ma"]) == 2
    assert "thiếu tham số: thoi_diem" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        P.main(["--study", "khong-co", "--loai", L, "--outcome", "y", "--ma-nguoi", "ma", "--thoi-diem", "t",
                "--mo-hinh-do-lap", "glmm"])


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_do_lap_doc_quyen_va_khong_nuot_ho_cu():
    assert HD.ho_mo_hinh("Mô hình hỗn hợp tuyến tính, hệ số chặn ngẫu nhiên theo người; REML; bậc tự do "
                         "Satterthwaite") == {"do_lap"}
    assert HD.ho_mo_hinh("GEE nhị thức–logit, tương quan làm việc trao đổi được, sai số chuẩn vững (odds ratio)") == {
        "do_lap"}
    assert HD.ho_mo_hinh("Generalized estimating equations with exchangeable correlation") == {"do_lap"}
    # khung thử nghiệm cụm: ô [CẦN …] và dòng «Hiệu chỉnh cụm» không phải phương pháp đã khai ⇒ giữ họ của kết cục
    assert HD.ho_mo_hinh("Hồi quy logistic, odds ratio\nHiệu chỉnh cụm: mô hình hiệu ứng hỗn hợp hoặc GEE") == {
        "logistic"}
    assert HD.ho_mo_hinh("Hồi quy logistic, odds ratio; [CẦN THỐNG KÊ VIÊN: vd mô hình hiệu ứng hỗn hợp hoặc GEE]") == {
        "logistic"}
    # meta-regression hiệu ứng hỗn hợp (metafor) là phân tích gộp; Cox/ROC giữ họ chính
    assert "do_lap" not in HD.ho_mo_hinh("Phân tích gộp random-effects; meta-regression mixed-effects model")
    assert HD.ho_mo_hinh("Hồi quy Cox; hazard ratio; mixed model cho độ nhạy") >= {"cox"}
    assert "do_lap" not in HD.ho_mo_hinh("Hồi quy Cox; hazard ratio; mixed model cho độ nhạy")
    assert HD.ho_mo_hinh("Phép thử t ghép cặp; chênh lệch trung bình") == {"paired"}


def test_cong_g6_doi_chieu_do_lap():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _dai(True), TS_NHOM)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"do_lap"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["do_lap"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["linear"]}}, tom)
    assert dat is False and "do_lap" in ct


def test_cong_g6_ho_script_mo_hinh_do_lap():
    for s in ("m <- lmer(y ~ t * g + (1 | id), data = d)", "m <- lme(y ~ t, random = ~ 1 | id, data = d)",
              "g <- geeglm(y ~ t, id = id, corstr = 'exchangeable')", "sm.MixedLM.from_formula; mixedlm('y ~ t', d)",
              "kq = do_lap(hang, 'y', 'ma', 't')"):
        assert G6Q._ho_mo_hinh_script(s)[0] == "do_lap", s
    # lm()/glm() bỏ qua tương quan trong người — không thuộc SAP đo lặp (họ độc quyền)
    ho_sap = HD.ho_mo_hinh("Mô hình hỗn hợp tuyến tính, hệ số chặn ngẫu nhiên theo người")
    assert G6Q._ho_mo_hinh_script("m <- lm(y ~ t * g, data = d)")[0] not in ho_sap
    assert G6Q._ho_mo_hinh_script("m <- glm(yb ~ t, family = binomial, data = d)")[0] not in ho_sap


def test_bang1_do_lap_bo_cot_do_lap_va_mot_dong_moi_nguoi(tmp_path, monkeypatch):
    import pandas as pd

    df = pd.DataFrame({"ma": ["a", "a", "b", "b", "c"], "thoi_diem": [2, 0, 1, 3, 0], "y": [5.0, 4.0, 6.0, 7.0, None],
                       "nhom": [1, 1, 0, 0, 0], "tuoi": [70, 99, 50, 51, 40], "gioi": [0, 0, 1, 1, 1]})
    ds = P._bien_bang1(df, L, TS_NHOM, "nhom")
    assert {"ma", "thoi_diem", "y", "nhom"}.isdisjoint(ds) and {"tuoi", "gioi"} <= set(ds)
    thay = {}

    def bang(d, nhom, bien, **kw):
        thay["df"] = d.copy()
        return {"rows": []}

    import run_stats_analysis as RSA

    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (df.copy(), tmp_path / "x.csv", {}))
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path / "dt")
    monkeypatch.setattr(RSA, "table1_descriptive", bang)
    assert P.bang1_dac_thu("X", L, TS_NHOM) == {"rows": []}
    d = thay["df"].set_index("ma")
    # a: lần đo sớm nhất là t = 0 (tuổi 99); b: t = 1; c: dòng thiếu kết cục bị loại ⇒ không vào Bảng 1
    assert sorted(d.index) == ["a", "b"] and int(d.loc["a", "tuoi"]) == 99 and int(d.loc["b", "tuoi"]) == 50
