"""Số người thiếu dữ liệu kể theo TÊN BIẾN GỐC, mỗi biến một lần (29/12/2026).

Bản thảo từng viết «hồ sơ thiếu dữ liệu ở `nghe` (24), `nghe_2` (24), `nghe_3` (24) và `nghe_4` (24)». Phép đếm trên cả
tệp chạy sau khi máy đã thêm biến giả của biến phân loại vào bảng dữ liệu, và biến giả trống ở đúng những người biến gốc
trống. Tệp có cột ngoài mô hình trống ở đúng những người đó thì câu ấy còn kể cả cột ngoài mô hình là «được gán đa
trị». Phép thử chạy trọn `main()` của công cụ G6 rồi đọc tóm tắt, tệp chữ và câu của bản thảo. Dữ liệu bịa, không
PII."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import cau_noi_spss as S  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

HIEP_BIEN = ["--group", "nhom", "--covariates", "tuoi,nghe", "--hiep-bien-phan-loai", "nghe"]


def _du_lieu(**them) -> "pd.DataFrame":
    rng = np.random.default_rng(5)
    n = 160
    nghe = rng.integers(1, 5, n).astype(float)
    nghe[rng.random(n) < 0.15] = np.nan
    return pd.DataFrame({"record_id": [f"R{i}" for i in range(n)], "y": rng.binomial(1, 0.4, n),
                         "nhom": rng.binomial(1, 0.5, n), "tuoi": rng.normal(60, 9, n).round(1), "nghe": nghe,
                         **{c: ham(nghe, rng) for c, ham in them.items()}})


def _chay(tmp_path: Path, monkeypatch, df, tham_so: list[str]) -> tuple[dict, str, str]:
    """`main()` trên bộ dữ liệu khoá giả ⇒ (khối dữ liệu thiếu của tóm tắt, tệp chữ, câu lọc hồ sơ của bản thảo)."""
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    monkeypatch.setattr(S, "EXPORTS", tmp_path / "exports")
    monkeypatch.setattr(RSA, "_load_checkpoint", lambda st, g: {"g2_status": "LOCKED", "g5_status": "LOCKED"})
    monkeypatch.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(RSA, "_g4_khoa_song", lambda st: (True, "giả lập"))
    monkeypatch.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: ("cross_sectional", None))
    monkeypatch.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
    d = tmp_path / "exports" / "THIEU"
    (d / "05_clean_locked").mkdir(parents=True)
    p = d / "05_clean_locked" / "k.csv"
    df.to_csv(p, index=False)
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
           "lock_date": "2026-12-01", "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True}
    (d / "DATA_LOCK_manifest.json").write_text(json.dumps(man), encoding="utf-8", newline="\n")
    monkeypatch.setattr(RSA, "_require_locked_analysis_dataset", lambda st, _d: man)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(p), "--study", "THIEU", "--gate", "G6",
                                      "--outcome", "y", "--outcome-type", "poisson_pr", "--n-imputations", "2",
                                      *tham_so])
    with contextlib.redirect_stdout(io.StringIO()):
        RSA.main()
    tt = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(G7, "doc_tom_tat_g6_hop_le", lambda _d: {"hop_le": True, "nguon": "G6", "tom_tat": tt})
    cau = next(x for x in G7._loc_du_lieu_record_g7(d, "THIEU") if "Lọc hồ sơ" in x)
    return tt["missing_data"], (d / "G6_missing_data_summary.txt").read_text(encoding="utf-8"), cau


def _so_thieu(khoi: dict) -> dict:
    return {c: v["n_missing"] for c, v in khoi["variables_with_missing"].items()}


@pytest.mark.parametrize("tham_so", [HIEP_BIEN, ["--group", "nghe", "--kieu-nhom", "phan_loai", "--covariates",
                                                 "tuoi"]], ids=["hiệp biến phân loại", "biến nhóm phân loại"])
def test_bien_phan_loai_thieu_chi_ke_mot_lan_bang_ten_goc(tmp_path, monkeypatch, tham_so):
    df = _du_lieu()
    k = int(df["nghe"].isna().sum())
    md, chu, cau = _chay(tmp_path, monkeypatch, df, tham_so)
    assert k > 10 and _so_thieu(md) == {"nghe": k}
    assert md["n_complete_cases"] == len(df) - k and md["n_total"] == len(df)  # số người đủ dữ liệu không đổi
    assert re.findall(r"^  (\S+): (\d+) thiếu", chu, re.M) == [("nghe", str(k))]
    assert f"thiếu dữ liệu ở `nghe` ({k}) được giữ lại và gán đa trị" in cau and "nghe_" not in cau


def test_cot_ngoai_mo_hinh_trong_cung_nguoi_khong_vao_cau_cua_bai(tmp_path, monkeypatch):
    """Cột `phieu_phu` trống ở đúng những người thiếu `nghe` nên số người đủ dữ liệu của tệp và của mô hình bằng nhau;
    câu của bài vẫn chỉ kể biến của phân tích."""
    df = _du_lieu(phieu_phu=lambda nghe, _r: np.where(np.isnan(nghe), np.nan, 1.0))
    k = int(df["nghe"].isna().sum())
    md, _chu, cau = _chay(tmp_path, monkeypatch, df, HIEP_BIEN)
    assert _so_thieu(md) == {"nghe": k, "phieu_phu": k}  # khối cả tệp vẫn kể mọi cột có người thiếu
    assert _so_thieu(md["bien_phan_tich"]) == {"nghe": k}
    assert md["bien_phan_tich"]["n_complete_cases"] == md["n_complete_cases"] == len(df) - k
    assert f"thiếu dữ liệu ở `nghe` ({k}) được" in cau and "phieu_phu" not in cau


def test_khong_ghi_lap_khi_hai_khoi_giong_nhau(tmp_path, monkeypatch):
    """Tệp chỉ có biến của mô hình ⇒ khối cả tệp đã đủ, tóm tắt không ghi khối thứ hai."""
    md, _chu, _cau = _chay(tmp_path, monkeypatch, _du_lieu().drop(columns="record_id"), HIEP_BIEN)
    assert "bien_phan_tich" not in md
