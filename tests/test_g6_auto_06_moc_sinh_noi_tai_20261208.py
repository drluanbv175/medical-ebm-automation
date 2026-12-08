"""08/12/2026 — G6-AUTO-06 v2 (G6 phương án b): thứ tự «kết quả SAU khoá dữ liệu» đo bằng mốc sinh GHI TRONG tệp.

Bản cũ so mtime từng tệp với `locked_at`. mtime không phải bằng chứng: bản clone/giải nén/OneDrive gán mtime MỚI cho
mọi tệp ⇒ một tóm tắt sinh TRƯỚC khoá (chạy phân tích trước khi khoá — đúng kịch bản cổng sinh ra để bắt) trông như
sinh sau khoá và cổng ĐẠT. Nay tệp mang mốc sinh trong nội dung (`generated` của tóm tắt JSON) so CHÍNH mốc đó; tệp
không có mốc nội tại vẫn so mtime như cũ (không mượn mốc của tệp khác — tệp cũ không bị ghi đè sẽ bị che).
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for _p in (str(ROOT), str(TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g6_quality_gate as G6Q  # noqa: E402
import pytest  # noqa: E402

from tests.test_g6_hoan_thien_20261004 import _R_DUOC, _ck, _de_tai_tay, _ghi, g4_khoa_gia  # noqa: E402,F401

pytestmark = pytest.mark.usefixtures("g4_khoa_gia")   # fixture G4 đã khoá giả lập của bộ test G6 sẵn có
KHOA = datetime.now() - timedelta(days=2)


def _de_tai(tmp_path, monkeypatch):
    d = _de_tai_tay(tmp_path, {"01.R": _R_DUOC})
    _ghi(d / "DATA_LOCK_manifest.json", json.dumps({"status": "LOCKED_FOR_ANALYSIS",
                                                   "locked_at": KHOA.isoformat(timespec="seconds")}))
    monkeypatch.setattr(G6Q, "_g5_da_khoa", lambda s, t, r: (True, json.loads(
        (t / "DATA_LOCK_manifest.json").read_text(encoding="utf-8"))))
    return d


def _tom_tat(d: Path, sinh: datetime, ten: str = "G6_analysis_summary.json", mtime: datetime | None = None) -> Path:
    p = _ghi(d / ten, json.dumps({"generated": sinh.isoformat(), "n_total": 10}))
    if mtime is not None:
        os.utime(p, (mtime.timestamp(), mtime.timestamp()))
    return p


def _06(d: Path) -> dict:
    return _ck(G6Q.evaluate_study("TAY", d, write=False), "G6-AUTO-06")


def test_tom_tat_sinh_truoc_khoa_bi_chan_du_mtime_moi(tmp_path, monkeypatch):
    """Kịch bản clone: mtime MỚI (sau khoá) nhưng nội dung ghi sinh TRƯỚC khoá ⇒ vi phạm DATA LOCK."""
    d = _de_tai(tmp_path, monkeypatch)
    p = _tom_tat(d, KHOA - timedelta(hours=3))   # mtime = bây giờ (sau khoá)
    c = _06(d)
    assert c["pass"] is False and c["blocking"] is True and p.name in c["detail"], c
    assert "1 theo mốc sinh ghi trong tệp" in c["detail"]


def test_tom_tat_sinh_sau_khoa_dat_ke_ca_mtime_cu(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch)
    _tom_tat(d, KHOA + timedelta(hours=1), mtime=KHOA - timedelta(days=1))
    c = _06(d)
    assert c["pass"] is True, c


def test_mtime_khong_tin_duoc_nhung_moi_tep_co_moc_noi_tai_thi_ket_luan_duoc(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch)
    _tom_tat(d, KHOA + timedelta(hours=1))
    import pipeline_freshness as PF
    monkeypatch.setattr(PF, "mtime_khong_tin_duoc", lambda out_dir: "mtime dàn phẳng (giả lập)")
    assert _06(d)["pass"] is True


def test_mtime_khong_tin_duoc_va_con_tep_chi_co_mtime_thi_chua_do_duoc(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch)
    _tom_tat(d, KHOA + timedelta(hours=1))
    _ghi(d / "G6_table1_descriptive.txt", "bảng")
    import pipeline_freshness as PF
    monkeypatch.setattr(PF, "mtime_khong_tin_duoc", lambda out_dir: "mtime dàn phẳng (giả lập)")
    bao = G6Q.evaluate_study("TAY", d, write=False)
    c = _ck(bao, "G6-AUTO-06")
    assert c["pass"] is None and "G6_table1_descriptive.txt" in c["detail"], c
    assert bao["status"] != "READY_FOR_STATISTICIAN_REVIEW"   # «chưa đo được» không bao giờ thành đạt


def test_tep_khong_moc_noi_tai_khong_muon_moc_cua_tom_tat(tmp_path, monkeypatch):
    """Bảng cũ (mtime trước khoá) không được che bởi tóm tắt cùng tiền tố sinh sau khoá."""
    d = _de_tai(tmp_path, monkeypatch)
    _tom_tat(d, KHOA + timedelta(hours=1))
    cu = _ghi(d / "G6_table3_survival.txt", "bảng cũ")
    os.utime(cu, ((KHOA - timedelta(days=1)).timestamp(),) * 2)
    c = _06(d)
    assert c["pass"] is False and cu.name in c["detail"], c


def test_moc_sinh_co_mui_gio(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch)
    sinh = (KHOA - timedelta(hours=1)).astimezone()   # có múi giờ, trước khoá
    _ghi(d / "G6_analysis_summary.json", json.dumps({"generated": sinh.isoformat(), "n_total": 10}))
    assert _06(d)["pass"] is False


def test_moc_sinh_trong_tep_doc_dung():
    assert G6Q._moc_sinh_trong_tep(Path("khong_ton_tai.json")) is None
    assert G6Q._moc_sinh_trong_tep(Path("bang.txt")) is None


def test_moc_sinh_hong_hoac_vang_dung_mtime(tmp_path, monkeypatch):
    d = _de_tai(tmp_path, monkeypatch)
    _ghi(d / "G6_analysis_summary.json", json.dumps({"generated": "không phải ngày", "n_total": 10}))
    assert G6Q._moc_sinh_trong_tep(d / "G6_analysis_summary.json") is None
    c = _06(d)                       # mtime = bây giờ (sau khoá) ⇒ đạt theo mtime
    assert c["pass"] is True and "0 theo mốc sinh ghi trong tệp, 1 theo mtime" in c["detail"], c
