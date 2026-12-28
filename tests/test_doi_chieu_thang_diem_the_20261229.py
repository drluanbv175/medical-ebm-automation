"""Chốt «thẻ đổi điểm cắt mà bộ tính chưa đổi thì đỏ» — `tools/doi_chieu_thang_diem_the.py` (29/12/2026).

Sổ cái thật nằm ngoài git nên ở đây dùng sổ cái MẪU: câu tự đặt, cùng lối viết với thẻ thật. Trên máy có sổ cái, chốt
BH218 của repo gốc chạy đúng công cụ này trên thẻ thật.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import doi_chieu_thang_diem_the as D  # noqa: E402


def _the(ma: str, chu: str, quyet: str = "apply") -> dict:
    return {"id": ma, "decision": quyet, "topic": "", "recommendation": chu, "critical_appraisal": {}, "practice": {}}


MAU = [
    _the("EVID-2026-0080", "Nhóm B: mMRC từ 2 hoặc CAAT từ 10. Nhóm E: từ 1 đợt cấp trung bình hoặc nặng trong năm."),
    _the("EVID-2026-5513", "Chuyển khi: mức lọc dưới 30 ml/phút; albumin niệu từ 300 mg/g kèm đái máu.\n"
                           "Chuyển thêm khi: nghi bệnh di truyền, albumin niệu trên 700 mg/g."),
    _the("EVID-2026-4765", "Giữ lại khi FIB-4 dưới 1,3 (trên 65 tuổi: dưới 2,0). Chuyển khi FIB-4 trên 2,67."),
    _the("EVID-2026-0549", "Điều trị khi APRI > 0,5."),
    _the("EVID-2026-5317", "Coi là xơ gan khi APRI từ 1 trở lên."),
    _the("EVID-2026-5076", "Tính PREVENT rồi xếp: dưới 3% thấp; 3 đến dưới 5% ranh giới; 5 đến dưới 10% trung bình; "
                           "từ 10% cao."),
    _the("EVID-2026-2593", "Kháng đông khi CHA₂DS₂-VA từ 2 điểm."),
    _the("EVID-2026-4652", "Chân sưng: chấm Wells cải tiến, từ 2 điểm là có khả năng."),
    _the("EVID-2026-5319", "Chuyển khi Child–Pugh từ 7 điểm."),
    _the("EVID-2026-2977", "Sàng lọc lo âu bằng GAD-7 ngưỡng 10."),
]


def _doi(ma: str, cu: str, moi: str) -> list:
    ds = copy.deepcopy(MAU)
    the = next(t for t in ds if t["id"] == ma)
    assert cu in the["recommendation"], f"sổ cái mẫu không có «{cu}»"
    the["recommendation"] = the["recommendation"].replace(cu, moi)
    return ds


def _khoa(ma: str) -> D.Khoa:
    return next(k for k in D.KHOA if k.ma == ma)


# ───────────── bộ tính và sổ: chạy trên mã đang sống, cả ở CI ─────────────

def test_bo_tinh_va_so_noi_cung_diem_cat_va_vang_so_cai_khong_thanh_xanh():
    kq = D.doi_chieu(None)
    assert kq["do"] == [], kq["do"]
    assert kq["ma"] == 2, "không có sổ cái thì chưa biết gì về thẻ, không được trả mã 0"


def test_moi_thang_trong_so_nam_o_dung_mot_bang():
    so = D.doc_so_thang()
    da_khai = {k.score_id for k in D.KHOA}
    assert not da_khai & set(D.KHONG_SO)
    assert da_khai | set(D.KHONG_SO) == set(so)
    assert len({k.ma for k in D.KHOA}) == len(D.KHOA)
    kq = D.doi_chieu(MAU, so={**so, "thang_moi": "≥5: cao"})
    assert kq["ma"] == 1 and any("thang_moi" in x for x in kq["do"]), "thang mới chưa khai mà chốt im"


def test_doc_so_thang_bang_ast_giong_ban_nap_that():
    from app.clinical_scores.verified import VERIFIED_SCORES
    assert D.doc_so_thang() == {s["score_id"]: "\n".join(str(s.get(k) or "") for k in
                                                         ("interpretation", "action_thresholds"))
                                for s in VERIFIED_SCORES}


# ───────────── thẻ đổi thì đỏ, khớp thì xanh ─────────────

def test_so_cai_mau_khop_thi_xanh_va_du_the_xac_nhan():
    kq = D.doi_chieu(MAU)
    assert kq["ma"] == 0, kq["do"]
    for k, b in zip(D.KHOA, kq["bang"]):
        assert {f"{c:g}" for c in k.xac_nhan} <= set(b["the_xac_nhan"]), k.ma


@pytest.mark.parametrize("ma,cu,moi,nghia", [
    ("EVID-2026-0080", "từ 1 đợt", "từ 2 đợt", "xếp nhóm E"),
    ("EVID-2026-0080", "từ 1 đợt", "từ hai đợt", "xếp nhóm E"),
    ("EVID-2026-0080", "mMRC từ 2", "mMRC từ 3", "mMRC"),
    ("EVID-2026-0080", "CAAT từ 10", "CAAT từ 12", "CAAT"),
    ("EVID-2026-5513", "dưới 30", "dưới 25", "eGFR"),
    ("EVID-2026-5513", "từ 300", "từ 200", "albumin niệu"),
    ("EVID-2026-5513", "trên 700", "trên 500", "albumin niệu"),
    ("EVID-2026-4765", "dưới 1,3", "dưới 1,0", "FIB-4"),
    ("EVID-2026-4765", "dưới 2,0", "dưới 2,2", "FIB-4"),
    ("EVID-2026-4765", "trên 2,67", "trên 3,0", "FIB-4"),
    ("EVID-2026-0549", "> 0,5", "> 0,7", "APRI"),
    ("EVID-2026-5317", "từ 1 trở lên", "từ 1,5 trở lên", "APRI"),
    ("EVID-2026-5076", "dưới 3% thấp", "dưới 4% thấp", "PREVENT"),
    ("EVID-2026-5076", "đến dưới 10% trung bình; từ 10% cao", "đến dưới 12% trung bình; từ 12% cao", "PREVENT"),
    ("EVID-2026-2593", "từ 2 điểm", "từ 3 điểm", "CHA₂DS₂"),
    ("EVID-2026-4652", "từ 2 điểm", "từ 3 điểm", "tĩnh mạch sâu"),
    ("EVID-2026-5319", "từ 7 điểm", "từ 8 điểm", "Child-Pugh"),
    ("EVID-2026-2977", "ngưỡng 10", "ngưỡng 8", "GAD-7"),
])
def test_the_doi_nguong_ma_bo_tinh_chua_doi_thi_do(ma, cu, moi, nghia):
    kq = D.doi_chieu(_doi(ma, cu, moi))
    assert kq["ma"] == 1
    assert any(nghia in x and ma in x for x in kq["do"]), f"phải nêu đúng thang và đúng thẻ: {kq['do']}"


def test_the_bi_ha_hay_doi_cau_toi_muc_khong_doc_duoc_thi_khong_xanh():
    ha = copy.deepcopy(MAU)
    ha[0]["decision"] = "consider"
    for ds in (ha, [t for t in MAU if t["id"] != "EVID-2026-0080"],
               _doi("EVID-2026-0080", "từ 1 đợt cấp trung bình hoặc nặng trong năm", "khi hay có đợt cấp")):
        kq = D.doi_chieu(ds)
        assert kq["ma"] == 1
        assert any("xếp nhóm E" in x and "không còn thẻ" in x and "EVID-2026-0080" in x for x in kq["do"]), kq["do"]


def test_cau_trong_so_doi_toi_muc_khong_doc_duoc_thi_neu_mot_dong_khong_do_loi_cho_the():
    kq = D.doi_chieu(MAU, so={**D.doc_so_thang(), "gad7": "câu ngưỡng viết lại kiểu khác"})
    assert kq["ma"] == 1 and len(kq["do"]) == 1 and "không đọc được ngưỡng trong sổ (gad7)" in kq["do"][0], kq["do"]


def test_the_khac_cung_noi_dung_thay_duoc_the_cu():
    ds = [t for t in MAU if t["id"] != "EVID-2026-2977"] + [_the("EVID-2028-0001", "Dùng GAD-7 từ 10 điểm.")]
    assert D.doi_chieu(ds)["ma"] == 0, "thẻ mới nói cùng ngưỡng thì không bắt khai lại mã thẻ"


# ───────────── bộ tính bản cũ thì đỏ (đúng ca ngày 29/12/2026) ─────────────

def _gold_cu(mod, nang, mmrc=None, cat=None):
    return {"group": "E" if mod >= 2 or nang >= 1 else "B" if (mmrc or 0) >= 2 or (cat or 0) >= 10 else "A"}


def _kdigo_cu(egfr, acr=None):
    return {"alerts": ["G3b–G5 hoặc A3: CHUYỂN chuyên khoa thận"] if egfr < 45 or (acr or 0) > 300 else []}


def _apri_cu(ast, uln, plt):
    v = round(ast / uln * 100 / plt, 2)
    return {"score": v, "category": "xơ gan" if v > 1.0 else "đáng kể" if v > 0.5 else "không"}


def _fib4_cu(tuoi, ast, alt, plt, boi_canh="masld"):
    v = round(tuoi * ast / (plt * alt ** 0.5), 2)
    if boi_canh == "hcv":
        return {"score": v, "category": "thấp" if v < 1.45 else "cao" if v > 3.25 else "giữa"}
    thap = v <= 2.0 if tuoi > 65 else v < 1.3
    return {"score": v, "category": "cao" if v > 2.67 else "THẤP" if thap else "bước 2"}


@pytest.mark.parametrize("ham,cu,nghia,the", [
    ("gold_abe", _gold_cu, "xếp nhóm E", "EVID-2026-0080"), ("kdigo_stage", _kdigo_cu, "eGFR", "EVID-2026-5513"),
    ("kdigo_stage", _kdigo_cu, "albumin niệu", "EVID-2026-5513"), ("apri", _apri_cu, "APRI", "EVID-2026-5317"),
    ("fib4", _fib4_cu, "FIB-4", "EVID-2026-4765"),
])
def test_bo_tinh_ban_cu_bi_bat_ca_voi_so_va_voi_the(monkeypatch, ham, cu, nghia, the):
    monkeypatch.setattr(D.RS, ham, cu)
    do = [x for x in D.doi_chieu(MAU)["do"] if nghia in x]
    assert any("sổ ghi" in x and "thẻ" not in x for x in do), f"bộ tính lệch sổ mà không nêu: {do}"
    assert any(the in x for x in do), f"bộ tính lệch thẻ mà không nêu: {do}"


# ───────────── không báo đỏ giả ─────────────

@pytest.mark.parametrize("cau", [
    "GAD-7 đi cùng nguy cơ cao hơn, HR 1,15 (1,06–1,25).", "Suy gan nặng Child-Pugh C: tối đa 20 mg mỗi ngày.",
    "PREVENT xây trên 3.281.919 người.", "FIB-4 ở cộng đồng chỉ đạt diện tích dưới đường cong 0,55–0,70.",
    "Điểm CHA2DS2-VA cao, huyết áp đã dưới 130 chưa.", "Suy gan nhẹ (Child-Pugh 5–6): liều bằng một nửa.",
    "APRI 1,61 (1,17–2,21) lần.", "Đo lại GAD-7 sau 4–6 tuần.", "GAD-7 giảm từ 20% là có đáp ứng.",
    "Nghi thuyên tắc phổi: Wells trên 4 thì chụp mạch phổi.", "Wells và cộng sự 2025: nguy cơ từ 3 năm.",
    "Nhóm E của COPD: hẹn sớm.", "Chuyển sang thuốc khác khi eGFR dưới 45.", "Đo lại GAD-7 ở tuần 4–6.",
    "Hỏi PHQ-9 (PHQ-2 ≥2 mới hỏi tiếp).", "Người có PHQ-9 cao và BMI dưới 23.", "Tính APRI, FIB-4 và Child-Pugh từ 7.",
])
def test_so_cua_viec_khac_khong_thanh_diem_cat(cau):
    kq = D.doi_chieu([*MAU, _the("EVID-2028-0002", cau)])
    assert kq["ma"] == 0, kq["do"]


def test_wells_phoi_sai_nguong_van_do():
    assert D.doi_chieu([*MAU, _the("EVID-2028-0003", "Nghi thuyên tắc phổi: Wells trên 5 thì chụp.")])["ma"] == 1


def test_the_can_nhac_ghi_khac_chi_duoc_liet_ke():
    kq = D.doi_chieu([*MAU, _the("EVID-2028-0004", "Ở nhóm này GAD-7 ≥3 là đủ.", "consider")])
    assert kq["ma"] == 0 and len(kq["can_nhac_khac"]) == 1 and "EVID-2028-0004" in kq["can_nhac_khac"][0]


def test_muc_dang_lech_khong_bi_ke_la_chua_co_the():
    kq = D.doi_chieu(_doi("EVID-2026-0080", "từ 1 đợt", "từ 2 đợt"))
    b = next(b for b in kq["bang"] if b["ma"] == "copd-nhom-e")
    assert b["co_the_ghi"] and not b["the_xac_nhan"]


def test_ngoai_le_chi_dung_cho_dung_the_va_dung_so():
    cau = "Khởi thuốc huyết áp khi PREVENT ≥{}%."
    assert D.doi_chieu([*MAU, _the("EVID-2026-1713", cau.format("7,5"))])["ma"] == 0
    assert D.doi_chieu([*MAU, _the("EVID-2026-1713", cau.format("8"))])["ma"] == 1
    assert D.doi_chieu([*MAU, _the("EVID-2028-0005", cau.format("7,5"))])["ma"] == 1
    assert all(ly_do.strip() for k in D.KHOA for ly_do in k.ngoai_le.values())


# ───────────── cách quy một câu về điểm cắt ─────────────

@pytest.mark.parametrize("ma,cau,cat", [
    ("gad7", "GAD-7 từ 10 điểm", {10}), ("gad7", "GAD-7 ≥10", {10}), ("gad7", "GAD-7 dưới 10", {10}),
    ("gad7", "GAD-7 trên 9", {10}), ("gad7", "GAD-7 từ 9 điểm trở xuống", {10}), ("gad7", "GAD-7 5–9", {5, 10}),
    ("fib4-den-65", "FIB-4 trên 2,67", {2.68}), ("fib4-den-65", "FIB-4 1,3–2,67", {1.3, 2.68}),
    ("prevent", "PREVENT 5 đến dưới 10%", {5, 10}), ("prevent", "PREVENT-ASCVD 5% đến <10%", {5, 10}),
    ("copd-mmrc", "mMRC 0–1", {2}), ("cha2ds2-va", "CHA₂DS₂-VASc ≥ 2", {2}),
    ("child-pugh", "Child–Pugh trên 6 điểm", {7}), ("copd-nhom-e", "Nhóm E: từ hai đợt trong năm", {2}),
    ("copd-nhom-e", "từ 1 đợt cấp trung bình hoặc nặng là nhóm E", {1}),
])
def test_quy_ve_diem_nho_nhat_thuoc_nhom_tren(ma, cau, cat):
    assert set(D.cat_trong_the(_khoa(ma), cau)) == cat


def test_mot_diem_ma_hai_nhan_thi_bao_loi_khong_doan():
    with pytest.raises(ValueError):
        D._doi_nhan([(1, "thấp"), (1, "cao")])


# ───────────── dòng lệnh ─────────────

def _chay(*tham_so: str, hub: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "doi_chieu_thang_diem_the.py"), *tham_so],
                          capture_output=True, text=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "EBM_MASTER_HUB_DIR": str(hub)})


def test_dong_lenh_ma_thoat_va_loi_noi(tmp_path):
    vang = _chay(hub=tmp_path)
    assert vang.returncode == 2 and "CHƯA so với thẻ" in vang.stdout and "🟢" not in vang.stdout
    tep = tmp_path / "EBM_MASTER.json"
    tep.write_text(json.dumps({"evidence_cards": MAU}, ensure_ascii=False), encoding="utf-8", newline="\n")
    khop = _chay(hub=tmp_path)
    assert khop.returncode == 0 and "🟢" in khop.stdout and "chưa có thẻ" in khop.stdout, khop.stdout + khop.stderr
    the_cu = {"evidence_cards": _doi("EVID-2026-0080", "từ 1 đợt", "từ 2 đợt")}
    tep.write_text(json.dumps(the_cu), encoding="utf-8", newline="\n")
    lech = _chay("--json", hub=tmp_path)
    assert lech.returncode == 1 and any("EVID-2026-0080" in x for x in json.loads(lech.stdout)["do"])
    tep.write_text("{hỏng", encoding="utf-8", newline="\n")
    assert _chay(hub=tmp_path).returncode not in (0, 2), "sổ cái hỏng không được coi là khớp hay là vắng"
    assert _chay("--so-cai", str(tmp_path / "khong-co.json"), hub=tmp_path).returncode == 2
