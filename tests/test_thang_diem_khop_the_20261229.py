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


# ── Chuyển chuyên khoa thận: KDIGO 2024 (điểm thực hành 5.1.1, Hình 48; thẻ EVID-2026-5513) và Bộ Y tế ─
# Bảng 9 của Quyết định 2388/QĐ-BYT, chép theo chữ ở trang 27–28: cam = G1–2 A3, G3a A2, G3b A1; đỏ = G3a–b A3,
# G3b–4 A2, G4 A1; đỏ sẫm = G4–5 A3, G5 A1–2. Đỏ và đỏ sẫm do chuyên khoa thận theo dõi; trang 28 thêm «giai đoạn 4 trở
# lên và/hoặc A3 đều cần chuyên khoa thận theo dõi».
_BANG_9 = [  # ô, eGFR và ACR đại diện, chuyên khoa thận theo dõi?
    ("G1 A1", 95, 10, False), ("G1 A2", 95, 100, False), ("G1 A3", 95, 400, True),
    ("G2 A1", 70, 10, False), ("G2 A2", 70, 100, False), ("G2 A3", 70, 400, True),
    ("G3a A1", 50, 10, False), ("G3a A2", 50, 100, False), ("G3a A3", 50, 400, True),
    ("G3b A1", 40, 10, False), ("G3b A2", 40, 100, True), ("G3b A3", 40, 400, True),
    ("G4 A1", 20, 10, True), ("G4 A2", 20, 100, True), ("G4 A3", 20, 400, True),
    ("G5 A1", 10, 10, True), ("G5 A2", 10, 100, True), ("G5 A3", 10, 400, True),
]


def _nhac_chuyen(egfr, acr):
    return any("CHUYỂN chuyên khoa thận" in x for x in RS.kdigo_stage(egfr, acr)["alerts"])


@pytest.mark.parametrize("o,egfr,acr,chuyen", _BANG_9)
def test_kdigo_nhac_chuyen_dung_18_o_cua_bo_y_te(o, egfr, acr, chuyen):
    assert RS.kdigo_stage(egfr, acr)["category"] == o
    assert _nhac_chuyen(egfr, acr) is chuyen


@pytest.mark.parametrize("egfr,acr,chuyen", [
    (29.9, None, True), (29.9, 0, True), (30, None, False), (30, 30, True), (44.9, 30, True), (44.9, 29.9, False),
    (45, 30, False), (45, 299.9, False), (45, 300, True), (95, 299.9, False), (95, 300, True), (70, 700, True),
    (70, 700.1, True),
])
def test_kdigo_mep_nguong_nhac_chuyen(egfr, acr, chuyen):
    assert _nhac_chuyen(egfr, acr) is chuyen


@pytest.mark.parametrize("egfr,acr", [(95, 400), (70, 700), (50, 300), (40, 400), (40, 100), (30, 30)])
def test_kdigo_cho_hai_nguon_lech_nhau_thi_noi_ca_hai(egfr, acr):
    """Chỉ Bộ Y tế đòi chuyển ⇒ câu nhắc phải nêu văn bản và nói KDIGO ghi gì, đừng để người đọc tưởng hai nguồn như
    nhau."""
    c = next(x for x in RS.kdigo_stage(egfr, acr)["alerts"] if "CHUYỂN" in x)
    assert "theo Bộ Y tế (Quyết định 2388/QĐ-BYT" in c and "KDIGO 2024 hẹp hơn" in c, c
    assert ("đái máu" in c) is (acr >= 300), c


@pytest.mark.parametrize("egfr,acr", [(25, 10), (70, 701), (25, 400)])
def test_kdigo_cho_hai_nguon_giong_nhau_thi_khong_noi_lech(egfr, acr):
    c = RS.kdigo_stage(egfr, acr)["alerts"]
    assert any("CHUYỂN" in x for x in c) and not any("hẹp hơn" in x for x in c), c


def test_kdigo_g3b_van_nhac_lieu_thuoc_va_nguy_co_5_nam():
    for acr in (None, 10, 100, 400):
        g3b = " ".join(RS.kdigo_stage(40, acr)["alerts"])
        assert "liều thuốc" in g3b and "5 năm" in g3b, f"ACR {acr}: rà liều thuốc, tính nguy cơ suy thận 5 năm"
    assert not RS.kdigo_stage(50, 100)["alerts"] and not RS.kdigo_stage(70, 299.9)["alerts"]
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


def test_kdigo_chua_co_acr_thi_khong_ket_luan_chua_can_chuyen():
    for e in (95, 70, 50, 40):
        assert any("Chưa có ACR" in n for n in RS.kdigo_stage(e)["notes"]), f"eGFR {e}: thiếu ACR phải nói"
        assert not any("Chưa có ACR" in n for n in RS.kdigo_stage(e, 10)["notes"])
    assert not any("Chưa có ACR" in n for n in RS.kdigo_stage(25)["notes"]), "đã phải chuyển thì không cần chờ ACR"


def test_kdigo_o_nguy_co_cao_co_lich_theo_doi_cua_bo_y_te():
    for e, a in ((50, 100), (40, 10)):
        assert any("ít nhất 2 lần mỗi năm" in n and "2388/QĐ-BYT" in n for n in RS.kdigo_stage(e, a)["notes"]), (e, a)
    g2a3 = " ".join(RS.kdigo_stage(70, 400)["notes"])
    assert "trang 28" in g2a3 and "trang 27" in g2a3, "ô G1–G2 A3: văn bản ghi hai chỗ khác nhau, phải nói ra"
    for e, a in ((95, 10), (50, 10), (40, 100), (25, 400), (70, 800)):
        assert not any("ít nhất 2 lần mỗi năm" in n for n in RS.kdigo_stage(e, a)["notes"]), (e, a)


def test_so_kdigo_noi_cung_nguong_chuyen():
    chu = SO["ckd_epi"]["action_thresholds"]
    for manh in ("eGFR <30", "≥300 mg/g kèm đái máu", ">700 mg/g", ">20%", ">3–5%", "chỉ dùng khi eGFR <60",
                 "ba lần mỗi năm", "ACR ≥300 mg/g ở mọi eGFR", "eGFR 30–44 kèm ACR ≥30 mg/g"):
        assert manh in chu, f"sổ ckd_epi thiếu «{manh}»"
    assert "G3b–G5 hoặc A3" not in chu
    assert "2388/QĐ-BYT" in SO["ckd_epi"]["guideline_reference"] and "2388/QĐ-BYT" in RS.kdigo_stage(40, 100)["source"]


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
