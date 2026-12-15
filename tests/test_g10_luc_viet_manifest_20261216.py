"""Lúc VIẾT manifest G10 (`release_manifest_written_at`) — 16/12/2026.

Vì sao: giác quan «bình duyệt độc lập ↔ gói G10» (repo gốc, `tools/tu_de_xuat_viec.py`) chết với C1a từ 03/12/2026 vì
không biết manifest G10 được viết lúc nào: `generated_at` của checkpoint là mốc LẮP và được giữ khi chấm lại
(`PF.ghi_checkpoint_giu_moc_sinh`), còn `G10_QUALITY_REPORT.json` bị git bỏ qua nên lệch checkpoint đã commit. Sửa tại
nguồn: lượt chấm có ghi manifest ghi luôn lúc viết (UTC có múi, cùng mốc với báo cáo của lượt đó). Khoá này chỉ là siêu
dữ liệu — không vào `package_sha256`, không nằm trong `release_manifest` (G10-AUTO-10 so nguyên khối đó), không đổi tiêu
chí nào. Fixture synthetic, offline, không PII.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import g10_quality_gate as G10Q  # noqa: E402

from tests.test_g10_quality_gate import _criterion, _patch_upstream, _write_ready_fixture  # noqa: E402

KHOI_MANIFEST = {"algorithm", "files", "package_sha256"}


def _ck(out: Path) -> dict:
    return json.loads((out / G10Q.CHECKPOINT_JSON).read_text(encoding="utf-8"))


def _dung(tmp_path, monkeypatch, study: str) -> dict:
    _write_ready_fixture(tmp_path, study)
    approval = {"g10": False}
    _patch_upstream(monkeypatch, approval)
    return approval


def test_luot_ghi_ghi_luc_viet_co_mui_cung_moc_bao_cao(tmp_path, monkeypatch):
    _dung(tmp_path, monkeypatch, "SYNTH-G10-LUC-VIET")
    r = G10Q.evaluate_study("SYNTH-G10-LUC-VIET", tmp_path, repo_root=tmp_path, write=True)
    ck = _ck(tmp_path)
    luc = datetime.fromisoformat(ck["release_manifest_written_at"])
    assert luc.tzinfo is not None and luc.utcoffset().total_seconds() == 0
    assert ck["release_manifest_written_at"] == r["generated_at"]
    bc = json.loads((tmp_path / G10Q.REPORT_JSON).read_text(encoding="utf-8"))
    assert bc["generated_at"] == ck["release_manifest_written_at"] and bc["package_sha256"] == r["package_sha256"]


def test_luc_viet_ngoai_khoi_manifest_khong_doi_tieu_chi_g10_auto_10(tmp_path, monkeypatch):
    _dung(tmp_path, monkeypatch, "SYNTH-G10-NGOAI-KHOI")
    G10Q.evaluate_study("SYNTH-G10-NGOAI-KHOI", tmp_path, repo_root=tmp_path, write=True)
    ck = _ck(tmp_path)
    assert set(ck["release_manifest"]) == KHOI_MANIFEST
    lai = G10Q.evaluate_study("SYNTH-G10-NGOAI-KHOI", tmp_path, repo_root=tmp_path, write=False)
    assert _criterion(lai, "G10-AUTO-10")["status"] == "PASS"
    assert "manifest_match=True" in _criterion(lai, "G10-AUTO-10")["evidence"]


def test_cham_lai_giu_moc_lap_ma_lam_moi_luc_viet(tmp_path, monkeypatch):
    study = "SYNTH-G10-CHAM-LAI"
    _dung(tmp_path, monkeypatch, study)
    G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=True)
    ck1 = _ck(tmp_path)
    (tmp_path / f"GOI_QUYET_DINH_{study}.md").write_text("Sửa trước ký.\n", encoding="utf-8", newline="\n")
    G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=True)
    ck2 = _ck(tmp_path)
    assert ck2.get("generated_at") == ck1.get("generated_at")                    # mốc LẮP giữ nguyên (đúng thiết kế)
    assert ck2["release_manifest"]["package_sha256"] != ck1["release_manifest"]["package_sha256"]
    assert datetime.fromisoformat(ck2["release_manifest_written_at"]) >= datetime.fromisoformat(
        ck1["release_manifest_written_at"])


def test_luot_chi_doc_khong_ghi_luc_viet(tmp_path, monkeypatch):
    _dung(tmp_path, monkeypatch, "SYNTH-G10-CHI-DOC")
    truoc = (tmp_path / G10Q.CHECKPOINT_JSON).read_bytes()
    G10Q.evaluate_study("SYNTH-G10-CHI-DOC", tmp_path, repo_root=tmp_path, write=False)
    assert (tmp_path / G10Q.CHECKPOINT_JSON).read_bytes() == truoc
    assert "release_manifest_written_at" not in _ck(tmp_path)


def test_da_ky_g10_khong_ghi_lai_luc_viet(tmp_path, monkeypatch):
    study = "SYNTH-G10-DA-KY"
    approval = _dung(tmp_path, monkeypatch, study)
    G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=True)
    truoc = (tmp_path / G10Q.CHECKPOINT_JSON).read_bytes()
    approval["g10"] = True
    G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=True)
    assert (tmp_path / G10Q.CHECKPOINT_JSON).read_bytes() == truoc            # checkpoint PI đã ký không đổi một byte


def test_checkpoint_cu_khong_co_luc_viet_van_khop_manifest(tmp_path, monkeypatch):
    # Tương thích ngược: checkpoint lắp/ký trước 16/12/2026 không có khoá này — G10-AUTO-10 không đổi kết quả.
    study = "SYNTH-G10-CU"
    _dung(tmp_path, monkeypatch, study)
    G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=True)
    ck = _ck(tmp_path)
    ck.pop("release_manifest_written_at")
    (tmp_path / G10Q.CHECKPOINT_JSON).write_text(json.dumps(ck, ensure_ascii=False), encoding="utf-8", newline="\n")
    lai = G10Q.evaluate_study(study, tmp_path, repo_root=tmp_path, write=False)
    assert _criterion(lai, "G10-AUTO-10")["status"] == "PASS"
