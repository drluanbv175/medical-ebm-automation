# -*- coding: utf-8 -*-
"""Cách tính SAP định trước đi hết dòng lệnh G6 (23/12/2026): cờ `--trung-thoi-diem`, `--cox-nhieu-nhanh`, `--cach-gop`
phải vào bộ máy, vào `dac_ta_phan_tich` của tóm tắt (G6-AUTO-09 và cầu nối R/SPSS đọc từ đó) và vào bảng kết quả. Tách
khỏi test_cach_tinh_sap_g6_20261223.py vì chạy tiến trình thật qua cổng khoá dữ liệu. Dữ liệu giả, không PII."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
pd = pytest.importorskip("pandas")
pytest.importorskip("lifelines")

import g6_quality_gate as G6Q  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

from tests.de_tai_tam import ten_tam  # noqa: E402


def _chay(*doi_so: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "run_stats_analysis.py"), *doi_so,
                           "--i-confirm-sap-locked", "--i-confirm-irb-approved"],
                          cwd=ROOT, capture_output=True, text=True, timeout=300)


def test_cli_cox_chung_breslow_qua_cong_khoa_du_lieu(tmp_path, monkeypatch):
    from tests.g5_test_helpers import prepare_locked_g5_study  # noqa: PLC0415
    from tests.test_run_stats_data_lock_gate import _configure_test_signing_key, _csv, _rmtree_retry  # noqa: PLC0415

    study = ten_tam("PYTEST-CACH-TINH-2312")
    study_dir = ROOT / "exports" / study
    _rmtree_retry(study_dir)
    try:
        _configure_test_signing_key(tmp_path, monkeypatch)
        n = range(120)
        bang = pd.DataFrame({"record_id": [f"S{i:03d}" for i in n],
                             "follow_time": [(i * 7) % 23 + 1 + (i % 3 == 0) * 4 for i in n],
                             "event_flag": [int((i * 5) % 7 > 1) for i in n], "outcome_score": [i % 3 for i in n],
                             "age": [40 + (i * 11) % 17 for i in n]})  # tịnh tiến: HR không đổi, tuổi đúng tiêu chí
        clean = _csv(tmp_path / f"{study}_df_clean.csv", bang.to_csv(index=False))
        locked, _ = prepare_locked_g5_study(study, clean, exports_root=ROOT / "exports", repo_root=ROOT)
        cox = ["--study", study, "--data", str(locked), "--time", "follow_time", "--event", "event_flag",
               "--group", "outcome_score", "--covariates", "age"]
        res = _chay(*cox, "--trung-thoi-diem", "breslow", "--cox-nhieu-nhanh", "chung")
        assert res.returncode == 0, res.stdout + res.stderr
        tom = json.loads((study_dir / "G6_analysis_summary.json").read_text(encoding="utf-8"))
        dt = tom["dac_ta_phan_tich"]
        assert (dt["trung_thoi_diem"], dt["cox_nhieu_nhanh"]) == ("breslow", "chung")
        assert [(c["nhom"], c["chuan"], c["HR"]) for c in tom["survival"]["adjusted"]["cap"]] == [
            ("1", "0", 2.076), ("2", "0", 2.261), ("2", "1", 1.089)]
        bang_in = (study_dir / "G6_table3_survival.txt").read_text(encoding="utf-8")
        assert "một mô hình Cox chung cho mọi nhóm" in bang_in and "Breslow (SAP định trước)" in bang_in
        # cổng đọc đúng cách đã chạy từ tóm tắt do bộ máy ghi
        ct = {"chinh": {"trung_thoi_diem": "breslow", "cox_nhieu_nhanh": "chung", "cach_gop": None}, "mo_ho": []}
        assert G6Q.loi_cach_tinh_da_chay({"cach_tinh": ct}, tom) == []
        ct["chinh"]["cox_nhieu_nhanh"] = None
        assert len(G6Q.loi_cach_tinh_da_chay({"cach_tinh": ct}, tom)) == 1
    finally:
        _rmtree_retry(study_dir)


@pytest.mark.parametrize("doi_so, loi", [
    (["--outcome", "y", "--group", "g", "--trung-thoi-diem", "breslow"], "chỉ dùng cho phân tích sống còn"),
    (["--outcome", "y", "--group", "g", "--cox-nhieu-nhanh", "chung"], "chỉ dùng cho phân tích sống còn"),
    (["--time", "t", "--event", "e", "--group", "g", "--cox-nhieu-nhanh", "chung", "--don-vi-phoi-nhiem", "5"],
     "không đi cùng --don-vi-phoi-nhiem"),
])
def test_cli_cach_tinh_cox_dung_sai_cho_thi_dung(monkeypatch, capsys, doi_so, loi):
    import run_stats_analysis as RSA  # noqa: PLC0415

    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--study", "khong-co", "--data", "khong-co.csv", *doi_so,
                                      "--i-confirm-sap-locked", "--i-confirm-irb-approved"])
    with pytest.raises(SystemExit) as thoat:
        RSA.main()
    assert thoat.value.code == 1 and loi in capsys.readouterr().out


def test_gop_mantel_haenszel_ghi_tom_tat_va_bang(tmp_path, monkeypatch):
    import cau_noi_spss as S  # noqa: PLC0415

    khoa = tmp_path / "khoa.csv"
    df = pd.DataFrame({"s": [f"NC{i}" for i in range(1, 6)], "a": [12, 0, 15, 3, 20], "n1": [100, 80, 120, 60, 150],
                       "c": [20, 5, 14, 9, 35], "n0": [100, 85, 118, 62, 148]})
    df.to_csv(khoa, index=False)
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda study: tmp_path)
    monkeypatch.setattr(S, "tim_du_lieu_khoa", lambda study: (khoa, {"sha256": "ab" * 32}))
    monkeypatch.setattr(P, "_g4_da_khoa", lambda study: None)
    monkeypatch.setattr(P, "_doc_df_khoa", lambda study, can, loc=None: (df.copy(), khoa, {}))
    assert P.main(["--study", "GOP", "--loai", "gop", "--nhan-nghien-cuu", "s", "--su-kien-can-thiep", "a",
                   "--n-can-thiep", "n1", "--su-kien-chung", "c", "--n-chung", "n0",
                   "--cach-gop", "mantel_haenszel"]) == 0
    tom = json.loads((tmp_path / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["dac_ta_phan_tich"]["cach_gop"] == "mantel_haenszel" == tom["dac_thu"]["cach_gop"]
    assert tom["dac_thu"]["tau2"] == pytest.approx(0.03989875, abs=5e-7)  # meta::metabin kiểu RevMan, có ô 0
    md = (tmp_path / "G6_ket_qua.md").read_text(encoding="utf-8")
    assert "Cách tính: Mantel–Haenszel" in md and "(SAP định trước)" in md
    trong = {"cach_tinh": {"chinh": {"cach_gop": None}, "mo_ho": []}}
    assert "mantel_haenszel" in G6Q.loi_cach_tinh_da_chay(trong, tom)[0]
