"""Đề tài THẬT: đặc tả phân tích G6 phải đồng bộ với SAP, bộ biến và bản kế hoạch phân tích để nộp — 22/12/2026.

Bác sĩ: «đặc tả BTM lệch kế hoạch phân tích vấn đề này hay xảy ra mặc dù đã xây dựng và báo cáo tất cả vấn đề phải
đồng bộ xuyên cổng. Giải quyết đừng để các vấn đề đã sửa lại bị lặp đi lặp lại». Các test khác dựng đề tài giả; test
này chấm chính hồ sơ trong repo, nên PR nào làm SAP, bộ biến, đặc tả hay bản nộp lệch nhau thì CI đỏ ngay ở PR đó.
Chỉ đọc. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import neo_xuyen_cong as NXC  # noqa: E402

DE_TAI = NXC.de_tai_that(ROOT)


def test_co_de_tai_that_de_cham():
    """Danh sách rỗng thì phép chấm dưới không chạy gì — không được hiểu là xanh."""
    assert {"btm-dtd2-ngoai-tru-BVQY175", "hai-long-benh-nhan-C1a-BVQY175"} <= set(DE_TAI)


@pytest.mark.parametrize("study", DE_TAI)
def test_dac_ta_sap_bo_bien_va_ban_nop_dong_bo(study):
    loi = NXC.cham_de_tai(ROOT / "exports" / study, study)
    assert not loi, (f"{study}: {len(loi)} chỗ lệch — sửa cho khớp SAP rồi đóng dấu đúng mục đã soát "
                     f"(`python3 tools/neo_xuyen_cong.py ghi --study {study} --da-soat …`):\n" + "\n".join(loi[:20]))


@pytest.mark.parametrize("study", DE_TAI)
def test_moi_ban_ke_hoach_nop_deu_khai_dau_neo(study):
    d = ROOT / "exports" / study
    khai = {x["tep"] for x in (NXC._doc(d / NXC.ten_tep(study)) or {}).get("dan_xuat") or []}
    assert {p.name for p in d.glob("KE_HOACH_PHAN_TICH_THONG_KE_*.md")} <= khai
