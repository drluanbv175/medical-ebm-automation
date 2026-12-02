"""PM-12 — SmartPLS: không nối, không khẳng định «ngang SmartPLS»; mốc chuẩn là sách Hair 2021 (01/12/2026).

Bác sĩ 23/11/2026: «PLS-SEM tốt nhất, tương tự SPSS/R» — không có bản quyền SmartPLS, SmartPLS 4 không có CLI/API
công khai.
PLS-SEM của hệ chạy bằng R seminr, kiểm chéo cSEM; mốc chuẩn `tools/pls_sem.py chuan` tái lập số in trong sách Hair và
cộng sự 2021 (tính bằng SEMinR). Trước ngày 01/12 lệnh `chuan` KHÔNG có chốt nào chạy nó — một công cụ không ai gọi thì
với dây chuyền là không tồn tại. Chốt ở đây:
  1. không tệp mã/tài liệu/agent nào khẳng định «ngang/tương đương SmartPLS» (dòng nhắc phải là câu phủ định);
  2. máy có R + gói đủ phiên bản ⇒ chạy trọn `chuan` (1000 lượt bootstrap như sách) và đòi 0 số LỆCH.
     Máy không có R (CI kín) ⇒ bỏ qua CÓ KHAI BÁO — ⚪, không phải đạt."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import pls_sem as PLS  # noqa: E402

_KHANG_DINH = re.compile(r"(ngang|tương đương|giống|như)\s+(với\s+)?SmartPLS", re.IGNORECASE)
_PHU_DINH = re.compile(r"\bkhông\b|\bKHÔNG\b|\bchưa\b", re.IGNORECASE)


def _tep_can_soi() -> list[Path]:
    ra = sorted((ROOT / "tools").glob("*.py")) + sorted((ROOT / "docs").glob("*.md"))
    ra += sorted((ROOT / ".claude" / "agents").glob("*.md"))
    return [p for p in ra if p.is_file()]


def test_khong_noi_nao_khang_dinh_ngang_smartpls():
    sai = []
    for p in _tep_can_soi():
        for i, dong in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if _KHANG_DINH.search(dong) and not _PHU_DINH.search(dong):
                sai.append(f"{p.relative_to(ROOT).as_posix()}:{i}: {dong.strip()[:120]}")
    assert not sai, "khẳng định «ngang SmartPLS» khi hệ không nối SmartPLS (PM-12):\n" + "\n".join(sai)


def test_bo_soi_bat_duoc_khang_dinh_va_tha_cau_phu_dinh():
    # chốt của chính bộ soi: khẳng định ⇒ bắt; câu phủ định ⇒ tha
    assert _KHANG_DINH.search("Kết quả ngang SmartPLS 4.") and not _PHU_DINH.search("Kết quả ngang SmartPLS 4.")
    assert _PHU_DINH.search("Không viết «ngang SmartPLS».")


def test_tai_lap_so_in_sach_hair_khi_co_r():
    rs, ma, ly_do = PLS._r_san_sang()
    if rs is None:
        pytest.skip(f"⚪ không đo được mốc chuẩn Hair (không phải đạt): {ly_do}")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "pls_sem.py"), "chuan"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1800, check=False, cwd=str(ROOT))
    ket = [d for d in r.stdout.splitlines() if d.startswith("KẾT:")]
    assert r.returncode == 0, (r.stdout[-2000:], r.stderr[-1000:])
    assert ket and "LECH" not in ket[-1], ket
