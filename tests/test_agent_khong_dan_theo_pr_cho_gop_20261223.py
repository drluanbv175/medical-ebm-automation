# -*- coding: utf-8 -*-
"""Agent không được dặn «chờ PR … gộp» (23/12/2026).

Agent và công cụ nằm cùng một repo nên câu «PR #254 CHƯA gộp ⇒ không dùng cờ này» sai ngay khi PR đó gộp. Đã xảy ra:
PR 254 gộp 15/11/2026, tới 23/12/2026 agent phân tích vẫn bị dặn không dùng `chay_sap_g6.py`, Poisson vững và hiệp biến
phân loại. Điều kiện phải là thứ đo được tại chỗ (tệp/cờ có hay không), không phải trạng thái một PR.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

AGENTS = Path(__file__).resolve().parents[1] / ".claude" / "agents"
_CHO = r"(?:chưa|chờ|đợi|khi|được)\s+(?:\w+\s+){0,2}gộp"
#: chỉ câu nêu SỐ của một PR; quy trình gộp nói chung («PR chờ bác sĩ gộp») không phải điều kiện của công cụ
MAU = re.compile(rf"#\d{{2,5}}[^.;\n]{{0,60}}{_CHO}|{_CHO}[^.;\n]{{0,40}}#\d{{2,5}}|(?:sau )?khi #\d{{2,5}} gộp",
                 re.IGNORECASE)


def vi_pham(van_ban: str) -> list[str]:
    """Đoạn dặn theo trạng thái PR; dòng ngắt giữa câu vẫn bắt được, «đã gộp» là lịch sử nên không tính."""
    lien = re.sub(r"\n(?=\S)|\n +", " ", van_ban)
    return [m.group(0) for m in MAU.finditer(lien) if "đã gộp" not in m.group(0).lower()]


def test_agent_khong_dan_theo_trang_thai_pr():
    loi = {p.name: v for p in sorted(AGENTS.glob("*.md")) if (v := vi_pham(p.read_text(encoding="utf-8")))}
    assert not loi, loi


@pytest.mark.parametrize("cau, bat", [
    ("Phụ thuộc PR y khoa #254 — CHƯA gộp vào nền", True),
    ("chỉ có khi PR y\nkhoa #254 được gộp", True),
    ("Sau khi #254 gộp, công cụ nhận thêm", True),
    ("G4 theo trạng thái sống (y khoa #255 — đã gộp, N1)", False),
    ("KHÔNG khi chưa gộp nhóm/làm mờ", False),
    ("PR chờ bác sĩ gộp thì không tự gộp", False),
])
def test_bo_do_bat_dung_kieu_cau(cau, bat):
    assert bool(vi_pham(cau)) is bat
