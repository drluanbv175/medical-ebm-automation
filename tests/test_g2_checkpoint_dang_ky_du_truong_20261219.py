"""Bảng prior art ClinicalTrials.gov khi sinh lại G2 ngoại tuyến (`--skip-registry`) giữ cỡ mẫu · năm · pha (19/12).

Sự cố 19/12/2026 (đề tài C1a): `run_g2_auto.py --skip-registry` dựng lại kết quả tra từ `G2_checkpoint.json`, nhưng
`trial_registry.checkpoint_block` chỉ lưu NCT/tên/trạng thái/URL ⇒ bảng prior art của hồ sơ nộp Hội đồng thành
«? | ? | —» ở cả năm dòng, trong khi lượt tra thật có số (115 | 2026 | NA…). Sửa tại nguồn:
1. checkpoint lưu đủ `enrollment`, `start_date`, `phases` (và đủ số dòng bảng in ra);
2. checkpoint cũ thiếu trường ⇒ lấy lại từ dòng cùng NCT của bản hồ sơ G2 hiện có; không được thì ô ghi «chưa lưu»
   kèm cảnh báo — KHÔNG lặng lẽ thành «?» (nghĩa khác: sổ đăng ký không ghi);
3. dấu nguồn gốc ô đi qua checkpoint để lượt sinh lại thứ hai vẫn nói đúng.

Fixture tự soạn, ngoại tuyến, không dữ liệu thật, không gọi mạng."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ho_so_g2_da_soan as HSG  # noqa: E402
import trial_registry as TR  # noqa: E402

# Năm hồ sơ mẫu dạng lượt tra thật (nội dung tự soạn, NCT giả).
TRA_THAT = [
    {"nct_id": "NCT09000001", "title": "Thu nghiem A", "status": "RECRUITING", "start_date": "2026-03-01",
     "phases": ["NA"], "study_type": "INTERVENTIONAL", "conditions": "x", "enrollment": 115,
     "url": "https://clinicaltrials.gov/study/NCT09000001"},
    {"nct_id": "NCT09000002", "title": "Thu nghiem B", "status": "COMPLETED", "start_date": "2010-05",
     "phases": ["PHASE2", "PHASE3"], "study_type": "INTERVENTIONAL", "conditions": "y", "enrollment": 150,
     "url": "https://clinicaltrials.gov/study/NCT09000002"},
    # Sổ đăng ký KHÔNG ghi cỡ mẫu/ngày/pha ⇒ lượt tra thật in «? | ? | —»; giữ đúng như vậy, không thành «chưa lưu».
    {"nct_id": "NCT09000003", "title": "Nghien cuu quan sat C", "status": "UNKNOWN", "start_date": None,
     "phases": None, "study_type": "OBSERVATIONAL", "conditions": "z", "enrollment": None,
     "url": "https://clinicaltrials.gov/study/NCT09000003"},
]
DONG_A = "| NCT09000001 | Thu nghiem A | RECRUITING | 115 | 2026 | NA |"
DONG_B = "| NCT09000002 | Thu nghiem B | COMPLETED | 150 | 2010 | PHASE2, PHASE3 |"
DONG_C = "| NCT09000003 | Nghien cuu quan sat C | UNKNOWN | ? | ? | — |"


def _dang_ky(trials=TRA_THAT) -> dict:
    return {"registry": "ClinicalTrials.gov", "checked": True, "query": "satisfaction outpatient",
            "n_trials": len(trials),
            "n_active": 1, "error": None, "checked_at": "2026-12-03T19:30:44", "trials": [dict(t) for t in trials]}


def _cp_cu() -> dict:
    """Checkpoint G2 dạng ghi TRƯỚC 19/12/2026: mẫu chỉ có NCT/tên/trạng thái/URL."""
    return {"clinicaltrials": {
        "registry": "ClinicalTrials.gov", "checked": True, "query": "satisfaction outpatient", "n_trials": 3,
        "n_active": 1, "error": None, "checked_at": "2026-12-03T19:30:44",
        "samples": [{"nct_id": t["nct_id"], "title": t["title"], "status": t["status"], "url": t["url"]}
                    for t in TRA_THAT]}}


# ── 1. checkpoint mới lưu đủ trường ────────────────────────────────────────────────────────────────────────────────

def test_checkpoint_luu_du_truong_bang_prior_art():
    mau = TR.checkpoint_block(_dang_ky())["samples"]
    assert [m["enrollment"] for m in mau] == [115, 150, None]
    assert [m["start_date"] for m in mau] == ["2026-03-01", "2010-05", None]
    assert mau[1]["phases"] == ["PHASE2", "PHASE3"]
    assert all(set(TR.TRUONG_BANG_PRIOR_ART) <= set(m) for m in mau)
    assert not any("truong_chua_luu" in m or "truong_tu_ho_so_cu" in m for m in mau)  # tra thật: không dấu


def test_checkpoint_luu_du_so_dong_bang():
    nhieu = [dict(TRA_THAT[0], nct_id=f"NCT0900010{i}") for i in range(10)]
    assert len(TR.checkpoint_block(_dang_ky(nhieu))["samples"]) == TR.SO_DONG_BANG_PRIOR_ART


def test_dung_lai_checkpoint_moi_giong_het_luot_tra_that():
    bang_that = TR.format_prior_art_table(_dang_ky())
    dung_lai = TR.format_prior_art_table(HSG.dang_ky_tu_checkpoint({"clinicaltrials": TR.checkpoint_block(_dang_ky())}))
    assert DONG_A in dung_lai and DONG_B in dung_lai and DONG_C in dung_lai
    assert dung_lai == bang_that
    assert TR.CHUA_LUU_LABEL not in dung_lai


# ── 2. checkpoint cũ: lấy lại từ hồ sơ hiện có, hoặc ghi rõ «chưa lưu» ───────────────────────────────────────────────

def test_checkpoint_cu_lay_lai_tu_ho_so_hien_co():
    ho_so = "## Prior art\n\n| NCT ID | Tên | Trạng thái | Cỡ mẫu | Năm | Phase |\n|--|--|--|--|--|--|\n" \
            + "\n".join([DONG_A, DONG_B]) + "\n"
    reg = HSG.dang_ky_tu_checkpoint(_cp_cu(), ho_so)
    bang = TR.format_prior_art_table(reg)
    assert DONG_A in bang and DONG_B in bang
    assert reg["trials"][0]["truong_tu_ho_so_cu"] == sorted(TR.TRUONG_BANG_PRIOR_ART)
    # NCT09000003 có «? | ? | —» ở hồ sơ cũ — không phân biệt được với lỗi cũ ⇒ «chưa lưu», không đoán.
    assert "| NCT09000003 | Nghien cuu quan sat C | UNKNOWN | chưa lưu | chưa lưu | chưa lưu |" in bang


def test_checkpoint_cu_khong_ho_so_ghi_ro_chua_luu():
    bang = TR.format_prior_art_table(HSG.dang_ky_tu_checkpoint(_cp_cu()))
    assert "| ? | ? | — |" not in bang  # lỗi cũ: hạ cấp lặng lẽ
    assert bang.count("| chưa lưu | chưa lưu | chưa lưu |") == 3
    assert "⚠️ Ô «chưa lưu» (3 hồ sơ)" in bang


def test_chua_luu_ben_qua_luot_sinh_lai_thu_hai():
    """Lượt 1 ghi checkpoint mới từ bản dựng lại; lượt 2 đọc checkpoint đó — ô vẫn «chưa lưu», không thành «?»."""
    cp2 = {"clinicaltrials": TR.checkpoint_block(HSG.dang_ky_tu_checkpoint(_cp_cu()))}
    bang2 = TR.format_prior_art_table(HSG.dang_ky_tu_checkpoint(cp2))
    assert bang2.count("| chưa lưu | chưa lưu | chưa lưu |") == 3 and "| ? | ? | — |" not in bang2


def test_null_trong_checkpoint_moi_van_la_dau_hoi():
    """Khoá có mặt với null = sổ đăng ký không ghi ⇒ giữ «?/—» như lượt tra thật, không gắn «chưa lưu»."""
    bang = TR.format_prior_art_table(HSG.dang_ky_tu_checkpoint({"clinicaltrials": TR.checkpoint_block(_dang_ky())}))
    assert DONG_C in bang and "⚠️ Ô «chưa lưu»" not in bang


def test_console_bao_nguon_goc_o():
    dong = TR.console_summary(HSG.dang_ky_tu_checkpoint(_cp_cu(), DONG_A + "\n"))
    assert any("↺ 1 hồ sơ" in x for x in dong) and any("⚠ 2 hồ sơ" in x for x in dong)


# ── 3. đầu–cuối main(): `--skip-registry` trên bản sao fixture ────────────────────────────────────────────────────────

def _chay_g2(tmp_path: Path, study: str) -> str:
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "run_g2_auto.py"), "--study", study,
                        "--design", "cross_sectional", "--skip-registry", "--regenerate",
                        "--repo-root", str(tmp_path)], cwd=ROOT, capture_output=True, text=True, timeout=240)
    assert r.returncode in (0, 2), r.stdout[-1500:] + r.stderr[-800:]
    return (tmp_path / "exports" / study / f"G2_A3_ETHICS_PACKAGE_{study}.md").read_text(encoding="utf-8")


def _dung_de_tai(tmp_path: Path, study: str) -> Path:
    sys.path.insert(0, str(ROOT / "tests"))
    from _chuoi_da_chot import dung_g0_g1_da_chot  # noqa: PLC0415

    d = tmp_path / "exports" / study
    dung_g0_g1_da_chot(d, study, thiet_ke="cross_sectional")
    return d


def test_main_skip_registry_giu_co_mau_nam_pha(tmp_path):
    study = "PYTEST-G2-CTGOV-DU-TRUONG-20261219"
    d = _dung_de_tai(tmp_path, study)
    (d / "G2_checkpoint.json").write_text(json.dumps({"clinicaltrials": TR.checkpoint_block(_dang_ky())},
                                                     ensure_ascii=False), encoding="utf-8", newline="\n")
    lan1 = _chay_g2(tmp_path, study)
    assert DONG_A in lan1 and DONG_B in lan1 and DONG_C in lan1, "bảng prior art mất cỡ mẫu/năm/pha khi sinh lại"
    lan2 = _chay_g2(tmp_path, study)  # đọc lại checkpoint lượt 1 vừa ghi
    assert DONG_A in lan2 and DONG_B in lan2 and DONG_C in lan2


def test_main_skip_registry_checkpoint_cu_giu_dong_ho_so_hien_co(tmp_path):
    study = "PYTEST-G2-CTGOV-CP-CU-20261219"
    d = _dung_de_tai(tmp_path, study)
    (d / "G2_checkpoint.json").write_text(json.dumps(_cp_cu(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"G2_A3_ETHICS_PACKAGE_{study}.md").write_text(
        "| NCT ID | Tên | Trạng thái | Cỡ mẫu | Năm | Phase |\n|--|--|--|--|--|--|\n" + DONG_A + "\n" + DONG_B + "\n",
        encoding="utf-8", newline="\n")
    lan1 = _chay_g2(tmp_path, study)
    assert DONG_A in lan1 and DONG_B in lan1
    assert "| NCT09000003 | Nghien cuu quan sat C | UNKNOWN | chưa lưu | chưa lưu | chưa lưu |" in lan1
    mau = json.loads((d / "G2_checkpoint.json").read_text(encoding="utf-8"))["clinicaltrials"]["samples"]
    assert mau[0]["enrollment"] == 115 and mau[0]["truong_tu_ho_so_cu"] and mau[2]["truong_chua_luu"]
    lan2 = _chay_g2(tmp_path, study)
    bo_gio = (lambda v: "\n".join(x for x in v.split("\n") if not x.startswith("> Tạo tự động:")))  # noqa: E731
    assert bo_gio(lan1) == bo_gio(lan2)  # tái lập: dấu nguồn gốc ô đi qua checkpoint
