"""Bộ tính, sổ thang điểm và thẻ chứng cứ bác sĩ đã duyệt phải nói CÙNG một ngưỡng (29/12/2026).

Ca gốc: `gold_abe` xếp nhóm E từ HAI đợt cấp trung bình (GOLD 2025) trong khi thẻ EVID-2026-0080 bác sĩ đã duyệt theo
GOLD 2027 xếp từ MỘT đợt ⇒ người bệnh COPD có đúng một đợt trung bình bị xếp nhóm A và chỉ được một thuốc giãn phế quản.
Rà 37 thang với các thẻ «áp dụng» cùng ngày thấy thêm bốn chỗ lệch: PREVENT (sổ còn ngưỡng 2018), ngưỡng chuyển chuyên
khoa thận, FIB-4 đúng 2,0 ở người trên 65 tuổi, APRI đúng 1,0.

Mỗi ngưỡng khoá bằng ca biên hai phía, để lệch một bậc là đỏ. Không gọi mạng, không cần sổ cái EBM_MASTER.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
import risk_score_calc as RS  # noqa: E402

from app.clinical_scores.verified import VERIFIED_SCORES  # noqa: E402

SO = {s["score_id"]: s for s in VERIFIED_SCORES}


def _chu(score_id: str) -> str:
    s = SO[score_id]
    return " ".join(str(s.get(k) or "") for k in ("calculation_method", "interpretation", "action_thresholds"))


# ── COPD: nhóm A, B, E (GOLD 2027 Hình 2.14; thẻ EVID-2026-0080) ──────────────────────────────────
@pytest.mark.parametrize("trung_binh,nang,mmrc,cat,nhom", [
    (0, 0, 1, 9, "A"), (0, 0, 0, None, "A"), (0, 0, None, 9, "A"),
    (0, 0, 2, 9, "B"), (0, 0, 1, 10, "B"), (0, 0, 2, None, "B"), (0, 0, None, 10, "B"),
    (1, 0, 0, 0, "E"), (0, 1, 0, 0, "E"), (1, 0, 4, 40, "E"), (2, 0, 0, 0, "E"), (1, 1, 1, 5, "E"),
])
def test_gold_abe_mot_dot_trung_binh_hoac_nang_la_nhom_e(trung_binh, nang, mmrc, cat, nhom):
    assert RS.gold_abe(trung_binh, nang, mmrc=mmrc, cat=cat)["group"] == nhom


def test_gold_abe_huong_khoi_tri_theo_gold_2027():
    a, b, e = RS.gold_abe(0, 0, mmrc=0), RS.gold_abe(0, 0, mmrc=2), RS.gold_abe(1, 0, mmrc=0)
    assert "một LAMA" in a["category"], "GOLD 2027 đổi nhóm A sang một LAMA (thẻ EVID-2026-0081)"
    assert "LABA+LAMA" in b["category"] and "bộ ba" not in b["category"]
    assert "LABA+LAMA" in e["category"] and "bộ ba" in e["category"] and "≥300" in e["category"]
    for r in (a, b, e):
        ghi = " ".join(r["notes"])
        assert "GOLD Report 2027" in r["source"] and "2025" not in r["source"]
        assert "corticoid toàn thân hoặc kháng sinh" in ghi and "cấp cứu hoặc nhập viện" in ghi, "thiếu định nghĩa"
        assert "chưa dùng thuốc duy trì" in ghi, "hình khởi trị của GOLD không dành cho người đang dùng thuốc duy trì"
        assert "LABA+ICS" in ghi and "hen" in ghi


def test_gold_abe_mot_trong_hai_thang_dat_nguong_la_nhom_b():
    for kw in (dict(mmrc=2, cat=5), dict(mmrc=0, cat=10)):
        r = RS.gold_abe(0, 0, **kw)
        assert r["group"] == "B" and any("hai thang lệch nhau" in n for n in r["notes"]), "phải báo cho bác sĩ"
    for kw in (dict(mmrc=2, cat=20), dict(mmrc=0, cat=3), dict(mmrc=2)):
        assert not any("hai thang lệch nhau" in n for n in RS.gold_abe(0, 0, **kw)["notes"])
    da_la_e = RS.gold_abe(1, 0, mmrc=0, cat=20)["notes"]
    assert not any("hai thang lệch nhau" in n for n in da_la_e), "đã là E thì lệch không đổi gì"


def test_gold_abe_dong_lenh_nhan_ten_cu_va_ten_moi():
    goc = [sys.executable, str(TOOLS / "risk_score_calc.py"), "gold-abe", "--moderate-exacerbations-12m", "0", "--json"]
    for them in (["--hospitalized-exacerbations-12m", "1", "--cat", "3"],
                 ["--severe-exacerbations-12m", "1", "--caat", "3"]):
        r = subprocess.run(goc + them, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-300:]
        d = json.loads(r.stdout)
        assert d["group"] == "E" and d["components"]["cat"] == 3


def test_so_gold_abe_noi_cung_nguong():
    chu, ca_muc = _chu("gold_abe"), json.dumps(SO["gold_abe"], ensure_ascii=False)
    for manh in ("mMRC 0–1", "CAAT <10", "mMRC ≥2", "CAAT ≥10", "≥1 đợt cấp trung bình hoặc nặng", "một LAMA", "≥300"):
        assert manh in chu, f"sổ gold_abe thiếu «{manh}»"
    for cu in ("≥2 đợt cấp", "≤1 đợt cấp", "GOLD Report 2025", "GOLD 2025"):
        assert cu not in ca_muc, f"sổ gold_abe còn câu cũ «{cu}»"
    assert "GOLD Report 2027" in SO["gold_abe"]["source"]


# ── PREVENT (thẻ EVID-2026-5076, 5083, 5556; EVID-0000-1804) ──────────────────────────────────────
def test_so_nguy_co_tim_mach_theo_prevent_2026():
    s, chu = SO["ascvd_pce"], _chu("ascvd_pce")
    for manh in ("PREVENT", "<3% thấp", "3–<5% ranh giới", "5–<10% trung bình", "≥10% cao"):
        assert manh in chu, f"sổ ascvd_pce thiếu «{manh}»"
    for cu in ("<5% thấp", "5–<7.5%", "7.5–<20%", "≥7.5%", "≥20%"):
        assert cu not in chu, f"sổ ascvd_pce còn ngưỡng cũ của PCE «{cu}»"
    assert "chưa được mandate" not in s["limitations"], "ACC/AHA 2026 đã dùng PREVENT thay PCE"
    assert "41824590" in s["source"] + s["guideline_reference"]


# ── Chuyển chuyên khoa thận (KDIGO 2024 điểm thực hành 5.1.1, Hình 48; thẻ EVID-2026-5513) ─────────
@pytest.mark.parametrize("egfr,acr,chuyen", [
    (29.9, None, True), (29.9, 10, True), (10, 10, True), (30, None, False), (44.9, 10, False), (40, 10, False),
    (70, 700, False), (70, 700.1, True), (70, 300, False), (50, 100, False), (95, 5, False),
])
def test_kdigo_chi_nhac_chuyen_khi_du_tieu_chi(egfr, acr, chuyen):
    c = RS.kdigo_stage(egfr, acr)["alerts"]
    assert any("CHUYỂN chuyên khoa thận" in x for x in c) is chuyen


def test_kdigo_vung_can_them_du_kien_van_co_canh_bao():
    g3b = " ".join(RS.kdigo_stage(40, 10)["alerts"])
    assert "liều thuốc" in g3b and "5 năm" in g3b, "G3b: rà liều thuốc, tính nguy cơ suy thận 5 năm"
    for acr in (300, 400, 700):
        assert "đái máu" in " ".join(RS.kdigo_stage(70, acr)["alerts"]), f"ACR {acr}: chuyển khi kèm đái máu"
    assert not RS.kdigo_stage(70, 299.9)["alerts"] and not RS.kdigo_stage(50, 100)["alerts"]
    ghi = " ".join(RS.kdigo_stage(95, 5)["notes"])
    assert "20%" in ghi and "30%" in ghi and "3–5%" in ghi, "tiêu chí máy không tính được phải nhắc trong ghi chú"


@pytest.mark.parametrize("egfr,tinh", [(59.9, True), (45, True), (30, True), (60, False), (95, False)])
def test_kdigo_phuong_trinh_nguy_co_chi_cho_egfr_duoi_60(egfr, tinh):
    """KDIGO 2024 điểm thực hành 2.2.4: phương trình dựng cho G3–G5 có thể không đúng ở G1–G2. Hình 13: ô G1–G2, A3 là
    điều trị và đo lại ba lần mỗi năm."""
    c = next(x for x in RS.kdigo_stage(egfr, 400)["alerts"] if x.startswith("ACR"))
    assert "đái máu" in c
    assert ("tính nguy cơ suy thận 5 năm" in c) is tinh and ("ba lần mỗi năm" in c) is not tinh, c


def test_kdigo_egfr_duoi_30_chi_mot_cau_chuyen():
    c = RS.kdigo_stage(25, 400)["alerts"]
    assert len(c) == 1 and "CHUYỂN chuyên khoa thận" in c[0], "đã phải chuyển thì không kèm câu «chuyển khi…»"


def test_so_kdigo_noi_cung_nguong_chuyen():
    chu = SO["ckd_epi"]["action_thresholds"]
    for manh in ("eGFR <30", "≥300 mg/g kèm đái máu", ">700 mg/g", ">20%", ">3–5%", "chỉ dùng khi eGFR <60",
                 "ba lần mỗi năm"):
        assert manh in chu, f"sổ ckd_epi thiếu «{manh}»"
    assert "G3b–G5 hoặc A3" not in chu


# ── FIB-4 đúng ngưỡng 2,0 ở người trên 65 tuổi (thẻ EVID-2026-4045, 4763, 4764) ───────────────────
def test_fib4_dung_2_0_o_nguoi_tren_65_tuoi_la_buoc_hai():
    r = RS.fib4(70, 40, 49, 200)
    assert r["score"] == 2.0 and "bước 2" in r["category"]
    assert RS.fib4(70, 39.8, 49, 200)["score"] == 1.99 and "THẤP" in RS.fib4(70, 39.8, 49, 200)["category"]
    assert RS.fib4(65, 28, 49, 200)["score"] == 1.3 and "bước 2" in RS.fib4(65, 28, 49, 200)["category"]
    assert "trên 65 tuổi: <2.0" in SO["fib4"]["action_thresholds"]


# ── APRI đúng ngưỡng 1,0 (thẻ EVID-2026-5317) ─────────────────────────────────────────────────────
def test_apri_dung_1_0_la_goi_y_xo_gan():
    r = RS.apri(80, 40, 200)
    assert r["score"] == 1.0 and "xơ gan" in r["category"]
    assert any("WHO" in n and "Bộ Y tế" in n for n in r["notes"]), "đúng 1,0 thì hai nguồn khác nhau, phải nêu cả hai"
    assert RS.apri(79, 40, 200)["score"] == 0.99 and "xơ hoá đáng kể" in RS.apri(79, 40, 200)["category"]
    assert "≥1.0" in SO["apri"]["action_thresholds"] and "2855/QĐ-BYT" in SO["apri"]["guideline_reference"]
