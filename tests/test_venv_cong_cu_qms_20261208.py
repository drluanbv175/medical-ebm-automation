"""Công cụ QMS khoá/xác nhận/CAPA phải tự chạy lại bằng ~/.ebm-venv khi Python đang chạy thiếu thư viện (08/12/2026).

Ca thật (đo sống trên Mac, `python3` = Python 3.14 hệ thống, thiếu 13 thư viện chuỗi cổng):
  - `chuan_khoa.py kiem-toan --study btm-dtd2-ngoai-tru-BVQY175` ra CHUA_DAT, venv ra DAT;
  - `so_khoa.py chup` (chạy khô) BTM thấy «đang khoá —», venv thấy «đang khoá G0, G1, G3»;
  - `xac_nhan_lai_cong.py --xac-nhan` sau DONG-Y chấm lại G0 TRONG tiến trình và GHI báo cáo với G0-AUTO-08 REVIEW
    («không nạp được từ điển VI→EN: ModuleNotFoundError») — đúng lỗi 18/11 của bộ chấm, nay ở tầng công cụ QMS.
Các công cụ này chấm sống bộ chấm cổng ngay trong tiến trình của mình, nên dây nối venv của bộ chấm (khối __main__ của
gN_quality_gate.py) không có tác dụng. Sửa tại nguồn: khai chúng là điểm vào chuỗi cổng ⇒ test dây nối chung
(`tests/test_moi_truong_venv_20261118.py`) kiểm từng tệp gọi `dam_bao_moi_truong` TRƯỚC main().
Test này ghim danh sách để gỡ một tên khỏi `DIEM_VAO_CHUOI_CONG` cũng đỏ. Ngoại tuyến, không ghi tệp.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import moi_truong_venv as MV  # noqa: E402

CONG_CU_QMS = (
    "chuan_khoa.py", "so_khoa.py", "xac_nhan_lai_cong.py", "capa.py", "governor_nghien_cuu.py", "nguyen_tac_cong.py",
    "cua_vao_cong.py", "tieu_chuan_hoan_thien.py", "trinh_ky_cong.py", "dung_goi_ky.py", "he_chat_luong.py",
)


@pytest.mark.parametrize("ten", CONG_CU_QMS)
def test_cong_cu_qms_la_diem_vao_chuoi_cong(ten):
    assert (TOOLS / ten).is_file(), f"không thấy tools/{ten}"
    assert ten in MV.DIEM_VAO_CHUOI_CONG, (
        f"tools/{ten} chấm sống bộ chấm trong tiến trình — phải là điểm vào chuỗi cổng để tự chạy lại bằng ~/.ebm-venv")


@pytest.mark.parametrize("ten", CONG_CU_QMS)
def test_thu_vien_cua_cong_cu_qms_da_khai(ten):
    """Thư viện ngoài mà công cụ cần (bắc cầu) phải nằm trong danh sách được kiểm khi quyết định chuyển venv."""
    ngoai = MV.thu_vien_cua_script(TOOLS / ten) - set(MV.THU_VIEN_CHUOI_CONG)
    assert not ngoai, f"tools/{ten} nhập thư viện chưa khai trong THU_VIEN_CHUOI_CONG: {sorted(ngoai)}"
