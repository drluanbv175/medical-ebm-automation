# -*- coding: utf-8 -*-
"""Cổng triển khai giám sát chứng cứ theo ĐÚNG lịch bác sĩ đã chốt — gộp về MỘT tác vụ tháng (13/11/2026).

Đo 30/11/2026 (`verify_evidence_surveillance_deployment.py`):
- ESD09 FAIL «weekly:status=PASS,age=9.6d … weekly:not_pass_or_stale». Hợp đồng vẫn đòi lượt «weekly» ≤ 8 ngày,
  trong khi `weekly_safety.sh` từ 13/11 chỉ chạy MỖI THÁNG trong tác vụ `cap-nhat-thang-ebm`. Đây là báo động giả sinh
  ra từ một chỗ bị sót khi đổi lịch: nhật ký quyết định đã liệt kê các chỗ phải đổi theo nhịp tháng nhưng thiếu hợp
  đồng này.
- ESD05 PASS nhờ thư mục runtime SÓT của tác vụ tuần `thu-thap-tuan-an-toan-thuoc`. Tác vụ đó đã bị xoá khỏi app, chỉ
  còn thư mục trên đĩa — PASS này là xanh giả.
Không gọi mạng; HOME và REPO trỏ thư mục tạm.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import verify_evidence_surveillance_deployment as V  # noqa: E402

HOP_DONG = json.loads((REPO_ROOT / "deployment" / "evidence_surveillance" / "DEPLOYMENT_CONTRACT.json")
                      .read_text(encoding="utf-8"))


def _trang_thai(repo: Path, nhip: str, tuoi_ngay: float) -> None:
    thu_muc = repo / "data" / "archive"
    thu_muc.mkdir(parents=True, exist_ok=True)
    xong = datetime.now(timezone.utc) - timedelta(days=tuoi_ngay)
    (thu_muc / f"evidence_surveillance_{nhip}_status.json").write_text(json.dumps({
        "status": V.PASS, "release_to_hub_allowed": True, "finished_at": xong.isoformat()}),
        encoding="utf-8", newline="\n")


@pytest.mark.parametrize("tuoi,ky_vong", [(10, V.PASS), (20, V.PASS), (34, V.PASS), (36, V.FAIL)])
def test_esd09_luot_weekly_theo_nhip_thang(tmp_path, monkeypatch, tuoi, ky_vong):
    """Hai lượt cùng chạy trong tác vụ tháng ⇒ cùng hạn. 10 ngày (đúng số đo 30/11) không còn bị gọi là «cũ»."""
    monkeypatch.setattr(V, "REPO", tmp_path)
    _trang_thai(tmp_path, "weekly", tuoi)
    _trang_thai(tmp_path, "monthly", tuoi)
    c = V._check_runtime_history(HOP_DONG)
    assert c.status == ky_vong, c.evidence


def test_esd09_van_chan_luot_khong_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "REPO", tmp_path)
    _trang_thai(tmp_path, "monthly", 3)
    _trang_thai(tmp_path, "weekly", 3)
    p = tmp_path / "data" / "archive" / "evidence_surveillance_weekly_status.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["status"] = "PARTIAL"
    p.write_text(json.dumps(d), encoding="utf-8", newline="\n")
    assert V._check_runtime_history(HOP_DONG).status == V.FAIL


def test_hop_dong_ghi_ro_can_cu_doi_han():
    assert HOP_DONG["runtime_freshness_days"]["weekly"] == HOP_DONG["runtime_freshness_days"]["monthly"]
    assert "2026-11-13-gop-lich-nen-mot-tac-vu-thang" in HOP_DONG.get("runtime_freshness_note", "")


def _home(tmp: Path, *tac_vu: str) -> Path:
    for ten in tac_vu:
        d = tmp / ".claude" / "scheduled-tasks" / ten
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8", newline="\n")
    return tmp


@pytest.fixture
def mac(monkeypatch):
    monkeypatch.setattr(V.sys, "platform", "darwin")


def test_esd05_thu_muc_tac_vu_tuan_sot_khong_phai_lich(tmp_path, monkeypatch, mac):
    """Chỉ còn thư mục SÓT của tác vụ tuần đã xoá, không có tác vụ tháng ⇒ KHÔNG có lịch ⇒ FAIL."""
    home = _home(tmp_path, "thu-thap-tuan-an-toan-thuoc")
    monkeypatch.setattr(Path, "home", lambda: home)
    c = V._check_scheduler_loaded()
    assert c.status == V.FAIL, c.evidence
    assert "thu-thap-tuan-an-toan-thuoc" not in c.evidence


def test_esd05_tac_vu_thang_la_du(tmp_path, monkeypatch, mac):
    home = _home(tmp_path, "cap-nhat-thang-ebm")
    monkeypatch.setattr(Path, "home", lambda: home)
    c = V._check_scheduler_loaded()
    assert c.status == V.PASS, c.evidence
    assert "claude_task:cap-nhat-thang-ebm" in c.evidence and "legacy_retired" in c.evidence
