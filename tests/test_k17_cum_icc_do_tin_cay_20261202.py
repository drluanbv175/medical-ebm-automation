"""K17 — điều kiện «chọn mẫu cụm/gom cụm» (CUM) không được kích bởi ICC ĐỘ TIN CẬY (02/12/2026).

Đo được: đề cương BTM (chọn mẫu ngẫu nhiên đơn) có «ICC hai chiều ngẫu nhiên, đồng thuận tuyệt đối, một người đo» cho
độ tin cậy giữa hai người trích ⇒ bản cũ `\\bICC\\b` coi là có chọn mẫu cụm ⇒ STROBE 12d (cắt ngang) «áp dụng» sai;
giả lập cắt ngang đỏ 12d chỉ vì câu độ tin cậy có chữ ICC. ICC chỉ là dấu hiệu cụm khi cùng đoạn có «cụm»/hiệu ứng
thiết kế/design effect/cluster.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import kiem_chuan_de_cuong_theo_muc as KC  # noqa: E402


@pytest.mark.parametrize("cau", [
    "Với biến đếm, tính ICC hai chiều ngẫu nhiên, đồng thuận tuyệt đối, một người đo [41].",
    "| ICC | Hệ số tương quan nội lớp (intraclass correlation coefficient) |",
    "Độ tin cậy lặp lại của thang đo được đánh giá bằng ICC (test–retest sau 2 tuần).",
])
def test_icc_do_tin_cay_khong_la_chon_mau_cum(cau):
    assert not KC.co_dieu_kien(KC.CUM, cau)


@pytest.mark.parametrize("cau", [
    "Cluster DE: DE=1+(m-1)×ICC = 1,38 (ICC=0,02, m=20): n 385→532 (~27 cụm).",
    "Cỡ mẫu được nhân với hiệu ứng thiết kế, với ICC = 0,02 lấy từ y văn.",
    "| ICC | Hệ số tương quan nội cụm (intraclass correlation coefficient) |",
    "ICC ước lượng cho dữ liệu gom theo bàn khám (cụm) được báo cáo.",
    "The design effect assumed ICC = 0.05.",
])
def test_icc_trong_boi_canh_cum_van_la_chon_mau_cum(cau):
    assert KC.co_dieu_kien(KC.CUM, cau)


@pytest.mark.parametrize("cau", [
    "Chọn mẫu cụm hai giai đoạn theo phường.", "Chọn mẫu phân tầng theo khoa.", "Dữ liệu gom cụm theo bác sĩ.",
])
def test_dau_hieu_cum_khac_khong_doi(cau):
    assert KC.co_dieu_kien(KC.CUM, cau)


def test_icc_do_tin_cay_va_cum_khac_doan_khong_noi_nhau():
    """Đoạn độ tin cậy và đoạn khác có chữ «cụm» nằm ở HAI dòng ⇒ ICC không mượn chữ «cụm» của dòng kia."""
    md = ("Độ tin cậy giữa hai người trích: ICC hai chiều ngẫu nhiên.\n"
          "Không có chọn mẫu cụm hay phân tầng trong đề tài này.")
    assert not KC.co_dieu_kien(KC.CUM, md)
