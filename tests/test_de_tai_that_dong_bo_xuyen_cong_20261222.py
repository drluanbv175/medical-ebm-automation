"""Đề tài THẬT: đặc tả phân tích G6 phải đồng bộ với SAP, bộ biến và bản kế hoạch phân tích để nộp — 22/12/2026.

Bác sĩ: «đặc tả BTM lệch kế hoạch phân tích vấn đề này hay xảy ra mặc dù đã xây dựng và báo cáo tất cả vấn đề phải
đồng bộ xuyên cổng. Giải quyết đừng để các vấn đề đã sửa lại bị lặp đi lặp lại». Các test khác dựng đề tài giả; test
này chấm chính hồ sơ thật: hồ sơ ở kho riêng (23/12/2026) nên `ho_so_rieng.py chup` chạy nó trước mỗi lần commit hồ sơ,
SAP, bộ biến, đặc tả hay bản nộp lệch nhau thì không commit được. Chỉ đọc. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import neo_xuyen_cong as NXC  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

DE_TAI = [DTM.BTM, DTM.C1A]


def test_co_de_tai_that_de_cham():
    """Bộ dò đề tài thật phải thấy đủ hai đề tài — dò rỗng thì `neo_xuyen_cong.py kiem` không chấm gì."""
    for ma in DE_TAI:
        DTM.ho_so_that(ma)
    assert set(DE_TAI) <= set(NXC.de_tai_that(ROOT))


@pytest.mark.parametrize("study", DE_TAI)
def test_dac_ta_sap_bo_bien_va_ban_nop_dong_bo(study):
    loi = NXC.cham_de_tai(DTM.ho_so_that(study), study)
    assert not loi, (f"{study}: {len(loi)} chỗ lệch — sửa cho khớp SAP rồi đóng dấu đúng mục đã soát "
                     f"(`python3 tools/neo_xuyen_cong.py ghi --study {study} --da-soat …`):\n" + "\n".join(loi[:20]))


@pytest.mark.parametrize("study", DE_TAI)
def test_moi_ban_ke_hoach_nop_deu_khai_dau_neo(study):
    d = DTM.ho_so_that(study)
    khai = {x["tep"] for x in (NXC._doc(d / NXC.ten_tep(study)) or {}).get("dan_xuat") or []}
    assert {p.name for p in d.glob("KE_HOACH_PHAN_TICH_THONG_KE_*.md")} <= khai
