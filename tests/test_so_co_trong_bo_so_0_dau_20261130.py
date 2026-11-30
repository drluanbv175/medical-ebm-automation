"""Chốt `kiem_noi_dung_trich_dan.so_co_trong` nhận số bỏ số 0 đứng đầu («.90») — 30/11/2026.

Phân xử A12 đề tài C1a từ toàn văn: đề cương ghi «S-CVI/Ave ≥ 0,90» dẫn Polit, Beck & Owen 2007; toàn văn ghi
«an S-CVI/Ave of .90 or higher» ⇒ bộ nạp `nap-ket-qua` từ chối phán «ủng hộ» đúng vì «số 0.90 không có trong toàn văn».
Luật mới giống `kiem_so_lieu_toan_van.mau_so`: «0.dd» ↔ «.dd», nhưng KHÔNG nhận «1.90», «p.90», «vol.90», «.900».
Không mạng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import kiem_noi_dung_trich_dan as KND  # noqa: E402


@pytest.mark.parametrize("so,van", [
    ("0.90", "I-CVIs of .78 or higher and an S-CVI/Ave of .90 or higher"),  # nguyên văn Polit 2007 (C087 [41])
    ("0.78", "I-CVIs of .78 or higher"),
    ("0.90", "S-CVI/Ave ¼ .90"),  # pypdf dịch «=» của PDF Wiley thành «¼»
    ("0.90", "experts¼.90"),
    ("0.90", "(.90)"),
    ("0.90", "r=.90"),
    ("0.90", "0,90 hoặc cao hơn"),  # dạng có số 0 vẫn nhận như cũ
    ("0.90", "0·90"),
])
def test_nhan_so_bo_so_0_dau(so, van):
    assert KND.so_co_trong(so, van) is True


@pytest.mark.parametrize("so,van", [
    ("0.90", "value 1.90"),   # số khác
    ("0.90", "10.90 mmol"),
    ("0.90", "see p.90"),     # trang 90
    ("0.90", "vol.90"),
    ("0.90", "of .900"),      # số 0 ở CUỐI đổi độ chính xác — không làm tròn
    ("0.9", "of .90"),
    ("0.90", "of .9"),
    ("1.90", "of .90"),       # chỉ số dạng «0.dd» mới được bỏ số 0 đầu
    ("0.90", "of 2.90"),
])
def test_khong_nhan_so_khac(so, van):
    assert KND.so_co_trong(so, van) is False


def test_cung_luat_voi_doi_chieu_so_lieu_toan_van():
    """Hằng chặn đứng trước phải TRÙNG `kiem_so_lieu_toan_van` — một luật cho hai phép đối chiếu."""
    import kiem_so_lieu_toan_van as KSL  # noqa: PLC0415

    assert KND._TRUOC_THAP_PHAN_KHONG_0 == KSL._TRUOC_THAP_PHAN_KHONG_0
