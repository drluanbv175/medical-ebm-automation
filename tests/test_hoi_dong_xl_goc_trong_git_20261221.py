"""Chốt 21/12/2026: biên bản XỬ LÝ (XL) của hội đồng cổng đã vào git thì biên bản GỐC nó trỏ tới cũng phải vào git.

Vì sao: `exports/` bị `.gitignore` bỏ qua; commit cd83cf37 (20/11/2026) ép thêm
G1-XL-20261120T202252-c2c297e4 nhưng không thêm biên bản gốc G1-TB-20261119T200509-df49bc6d. Trên Mac
(cây OneDrive có đủ tệp) hội đồng chỉ «CŨ», còn ở mọi bản sao từ git (worktree, Cloud, CI)
`hoi_dong_cong.py kiem` báo 🔴 «bien_ban_goc … không có» ⇒ hội đồng G1 của C1a HỎNG.
Chốt đọc CHỈ các tệp git đang theo dõi, nên đỏ đúng lúc có người ép thêm XL mà quên tệp gốc.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path, PurePosixPath

GOC = Path(__file__).resolve().parents[1]


def _tep_git(pattern: str) -> set[str]:
    """Danh sách tệp git đang theo dõi khớp mẫu (đường dẫn tương đối gốc repo)."""
    kq = subprocess.run(
        ["git", "ls-files", "--", pattern], cwd=GOC, capture_output=True, text=True, check=True
    )
    return {dong.strip() for dong in kq.stdout.splitlines() if dong.strip()}


def test_bien_ban_xl_trong_git_co_bien_ban_goc_trong_git() -> None:
    tep = _tep_git("exports/*/hoi_dong/*/*.json")
    thieu = []
    for duong in sorted(tep):
        ten = Path(duong).name
        if "-XL-" not in ten:
            continue
        bb = json.loads((GOC / duong).read_text(encoding="utf-8"))
        goc_id = str(bb.get("bien_ban_goc") or "")
        if not goc_id:
            continue
        # git ls-files luôn trả «/»; Path trên Windows đổi thành «\\» ⇒ so lệch.
        goc_duong = str(PurePosixPath(duong).parent / f"{goc_id}.json")
        if goc_duong not in tep:
            thieu.append(f"{duong} → {goc_duong}")
    assert not thieu, "biên bản XL trong git trỏ tới biên bản gốc KHÔNG có trong git: " + "; ".join(thieu)
