"""Ràng buộc KIỂM SOÁT THAY ĐỔI sau khoá hệ thống nghiên cứu — chạy trên repo THẬT trong CI (10/12/2026).

Khi `config/khoa_he_thong.json` đã có phiên bản khoá, mọi tệp thêm/sửa/xoá trong vùng khoá (tools · config · scripts ·
.claude/agents · runtime · tests · .github/workflows · .githooks · requirements*.txt · pytest.ini · ruff.toml + bao đóng
import app/ — `khoa_he_thong.vung_khoa`, 11/12/2026) phải được phủ bởi một mục `thay_doi` của đúng phiên bản đó.
Chưa khoá ⇒ không có gì để ràng buộc (kiểm vẫn chạy để bắt bản khoá hỏng). Đọc `git ls-files -s` — chạy được trên
bản checkout nông của CI.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import khoa_he_thong as KH  # noqa: E402


@pytest.mark.skipif(shutil.which("git") is None or not (BASE / ".git").exists(),
                    reason="không có git/kho git — ràng buộc chỉ đo được trên bản checkout git")
def test_khong_co_thay_doi_ngoai_kiem_soat_sau_khoa_he_thong():
    td = KH.kiem_thay_doi(BASE)
    assert td["trang_thai"] in ("CHUA_KHOA", "SACH", "CO_KIEM_SOAT"), (
        f"{td['trang_thai']}: " + " | ".join(td.get("chi_tiet") or []))
