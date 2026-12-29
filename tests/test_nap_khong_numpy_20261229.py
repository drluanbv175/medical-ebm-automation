"""Canary chuỗi cổng và tên các cách gán phải dùng được trên máy không có numpy (29/12/2026).

`gan_theo_loai_bien.py` từng nhập numpy ở đầu tệp. `run_g4_auto` nạp `cau_noi_r`, `cau_noi_r` nạp mô-đun đó, nên canary
chuỗi cổng chết trước khi thử cổng nào khi kho gốc chạy nó bằng Python hệ thống. CI cài sẵn numpy nên không thấy lỗi.
Mỗi phép thử ở đây chạy một tiến trình con với cờ -S: Python không thấy thư viện cài thêm nào."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]


def chay_python_tran(*tham_so: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "-S", *tham_so], cwd=GOC, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


@pytest.fixture(scope="module", autouse=True)
def _that_su_khong_co_numpy():
    assert "No module named 'numpy'" in chay_python_tran("-c", "import numpy").stderr, "cờ -S vẫn thấy numpy"


def test_doc_duoc_ten_cac_cach_gan():
    r = chay_python_tran("-c", "import sys; sys.path.insert(0, 'tools'); import gan_theo_loai_bien as G; "
                               "print(*G.CACH_GAN, *G.TEN_CACH)")
    assert r.stdout.split() == ["pmm", "theo_loai_bien", "logistic", "da_danh", "so_khop"], r.stderr[-600:]


def test_canary_chuoi_cong_chay_tron():
    r = chay_python_tran("tools/thu_dau_cuoi_cong_nghien_cuu.py")
    assert r.returncode == 0 and "[✅ BẮT ĐƯỢC]" in r.stdout, (r.stdout + r.stderr)[-900:]
