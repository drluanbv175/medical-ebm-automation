"""Câu «không có nhà thống kê độc lập với chủ nhiệm» là câu THEO quyết định, không phải câu trái (29/12/2026).

Ca thật: ở G4, máy báo bốn câu «trái quyết định» trong một kế hoạch phân tích, cả bốn đều nói đúng điều đã quyết (không
có vai thống kê viên độc lập), mà bốn câu ấy đủ chặn việc khoá cổng. Nới cửa sổ miễn thì bỏ sót câu trái ở câu bên
cạnh, nên luật chỉ xét chữ phủ định đứng ngay trước cụm khớp, và phần sau của CHÍNH câu đó.
Dữ liệu tổng hợp. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import lan_quyet_dinh as L  # noqa: E402

SO = L.doc_so(ROOT / "config" / "quyet_dinh_moi_de_tai.json")


@pytest.mark.parametrize("cau", [
    "Đề tài không có nhà thống kê độc lập với chủ nhiệm.",
    "Đề tài không có nhà thống kê độc lập với chủ nhiệm nên chủ nhiệm kiêm vai này.",
    "Không cần thống kê viên khác chủ nhiệm.",
    "Không mời thêm nhà thống kê khác chủ nhiệm",
    "Không nhập liệu vào REDCap",
    "không dùng dự án REDCap nào",
    "Không yêu cầu nhà phương pháp/thống kê độc lập với chủ nhiệm; chủ nhiệm kiêm vai này.",
])
def test_cau_noi_dung_dieu_da_quyet_khong_bi_bao_oan(cau):
    assert L.quet_van(cau, SO) == []


@pytest.mark.parametrize("cau", [
    "Nhà thống kê độc lập với chủ nhiệm rà kế hoạch.",
    "Không thể thiếu nhà thống kê độc lập với chủ nhiệm",
    "Không có nhà thống kê độc lập với chủ nhiệm thì chưa khoá được kế hoạch phân tích.",
    "Không có nhà thống kê độc lập với chủ nhiệm nên phải mời thêm một người.",
    "Người trích lại không đọc kết quả. Thống kê viên khác chủ nhiệm chạy phân tích.",
    "không chỉ nhập vào dự án REDCap mà còn lưu giấy",
    "Chưa có nhà thống kê độc lập với chủ nhiệm.",
    "Không được bỏ nhà thống kê khác chủ nhiệm",
    "Đề tài không có REDCap riêng, thống kê viên khác chủ nhiệm giữ số liệu",
    # chữ «không» trả lời câu của dòng trên, không phủ định cụm ở đầu dòng dưới
    "Có nhập kép hai người: không\nThống kê viên khác chủ nhiệm chạy phân tích",
])
def test_cau_trai_quyet_dinh_van_bi_bao(cau):
    assert L.quet_van(cau, SO)


def test_mot_cau_theo_va_mot_cau_trai_dung_canh_nhau_thi_van_bao():
    """Phủ định ở câu trước không xoá được câu trái đứng ngay sau."""
    van = "Đề tài không có nhà thống kê độc lập với chủ nhiệm. Thống kê viên khác chủ nhiệm sẽ chạy phân tích chính."
    trai = L.quet_van(van, SO)
    assert len(trai) == 1 and "sẽ chạy phân tích chính" in trai[0][1]
