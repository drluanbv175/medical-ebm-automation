"""K14 mở rộng (13/12/2026): số mục tiêu, độ dài đặt vấn đề và số trang của đề cương nộp BVQY175.

Bác sĩ gửi lại «Hướng dẫn viết đăng ký và báo cáo đề tài KH&CN cấp bệnh viện» (hd-dang-ky-bao-cao-dtbv…); đối chiếu
thấy ba yêu cầu chưa có phép đo: mục I.5 «tối đa 2 mục tiêu», mục II «Số trang tối thiểu 25 trang, tối đa 30-35 trang»,
mục II.5 đặt vấn đề «tối đa là 2 trang». Đề cương tổng hợp ngay trong test (không đọc exports thật).
"""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import kiem_de_cuong_nop_hoi_dong as K  # noqa: E402

RONG = K.KY_TU_MOI_TRANG_RONG
CHAT = K.KY_TU_MOI_TRANG_CHAT


def _dong(so_muc_tieu: int = 2, dvd: int = 2000, chuong: int = 20000, phu_luc: int = 0) -> list[str]:
    """Đề cương khuôn tối giản: mỗi phần là một dòng chữ «x» dài đúng số ký tự yêu cầu."""
    d = ["**BỆNH VIỆN QUÂN Y 175**", "", "# ĐẶT VẤN ĐỀ", "x" * dvd, "", "## MỤC TIÊU NGHIÊN CỨU", ""]
    d += [f"{i}. ***Mục tiêu {i}***" for i in range(1, so_muc_tieu + 1)]
    d += ["", "# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", "x" * chuong,
          "", "# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", "x" * chuong,
          "", "# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN", "x" * chuong,
          "", "# TÀI LIỆU THAM KHẢO", "", "1. Tác giả A. Tên bài. Tạp chí. 2024;1(1):1-2.",
          "", "# PHỤ LỤC A. PHIẾU THU THẬP", "x" * max(phu_luc, 1)]
    return d


def _md(dong: list[str]) -> str:
    return "\n".join(dong) + "\n"


def _than(dong: list[str]) -> list[str]:
    i = dong.index("# ĐẶT VẤN ĐỀ")
    j = dong.index("# TÀI LIỆU THAM KHẢO")
    return dong[i:j]


def _dem_tang(dong: list[str], muc_tieu_ky_tu: int, vi_tri: str = "# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU",
              doan=_than) -> list[str]:
    """Chỉnh dòng chữ ngay sau đề mục `vi_tri` để số ký tự của đoạn `doan` đúng bằng `muc_tieu_ky_tu`."""
    k = dong.index(vi_tri) + 1
    hien = K._so_ky_tu(doan(dong))
    dong = list(dong)
    dong[k] = "x" * (len(dong[k]) + muc_tieu_ky_tu - hien)
    assert K._so_ky_tu(doan(dong)) == muc_tieu_ky_tu
    return dong


def _loi(dong: list[str]) -> list[str]:
    return K.loi_k14_do_dai(_md(dong))


def test_so_ky_tu_bo_dau_dinh_dang_va_gop_khoang_trang():
    assert K._so_ky_tu(["# **Tên**", "| a | b |", "|---|---|", "", "x   y"]) == len("Tên a b x y")


def test_de_cuong_cau_truc_cu_bo_qua():
    md = "# 1. ĐẶT VẤN ĐỀ\nngắn\n## MỤC TIÊU\n1. ***a***\n2. ***b***\n3. ***c***\n"
    assert K.loi_k14_do_dai(md) == []


def test_de_cuong_dung_huong_dan_khong_loi():
    assert _loi(_dong()) == []


def test_qua_hai_muc_tieu_bi_bat():
    loi = _loi(_dong(so_muc_tieu=3))
    assert len(loi) == 1 and "3 mục tiêu" in loi[0] and "G0" in loi[0]


def test_hai_muc_tieu_khong_bi_bat():
    assert not any("mục tiêu" in x for x in _loi(_dong(so_muc_tieu=2)))


def test_than_de_cuong_dung_tran_35_trang_khong_loi_vuot_mot_ky_tu_thi_loi():
    dung_tran = _dem_tang(_dong(), 35 * RONG)
    assert _loi(dung_tran) == []
    vuot = _dem_tang(_dong(), 35 * RONG + 1)
    loi = _loi(vuot)
    assert len(loi) == 1 and "thân đề cương" in loi[0] and "tối đa 30–35 trang" in loi[0]


def test_than_khong_tinh_tai_lieu_tham_khao_va_phu_luc():
    dong = _dem_tang(_dong(phu_luc=60000), 35 * RONG)
    assert _loi(dong) == []


def test_dat_van_de_dung_hai_trang_khong_loi_vuot_thi_loi():
    def dvd(d):
        i = d.index("# ĐẶT VẤN ĐỀ")
        j = d.index("# CHƯƠNG 1. TỔNG QUAN TÀI LIỆU")
        return d[i + 1:j]
    dung = _dem_tang(_dong(), 2 * RONG, vi_tri="# ĐẶT VẤN ĐỀ", doan=dvd)
    assert _loi(dung) == []
    vuot = _dem_tang(_dong(), 2 * RONG + 1, vi_tri="# ĐẶT VẤN ĐỀ", doan=dvd)
    loi = _loi(vuot)
    assert len(loi) == 1 and "đặt vấn đề" in loi[0] and "tối đa 2 trang" in loi[0]


def test_ca_quyen_duoi_25_trang_bi_bat_dung_san_thi_khong():
    def ca(d):
        return d
    dung_san = _dem_tang(_dong(chuong=12000), 25 * CHAT, doan=ca)
    assert _loi(dung_san) == []
    thieu = _dem_tang(_dong(chuong=12000), 25 * CHAT - 1, doan=ca)
    loi = _loi(thieu)
    assert len(loi) == 1 and "tối thiểu 25 trang" in loi[0]


def test_hang_so_theo_huong_dan():
    hang_so = (K.SO_MUC_TIEU_TOI_DA, K.SO_TRANG_TOI_THIEU, K.SO_TRANG_TOI_DA, K.SO_TRANG_DAT_VAN_DE_TOI_DA)
    assert hang_so == (2, 25, 35, 2)
    # Times New Roman 14, giãn 1,5, lề 3,5/2/3/3 cm ≈ 1.900–2.000 ký tự văn xuôi/trang: sàn đo bằng hằng số chặt,
    # trần bằng hằng số rộng tay — chỉ báo khi chắc chắn; đổi hằng số là đổi phép đo, phải sửa test có chủ đích.
    assert (CHAT, RONG) == (1900, 2500)


def test_kiem_goi_luat_do_dai_tren_dong_thi_hanh():
    dong_thi_hanh = [d.strip() for d in inspect.getsource(K.kiem).splitlines() if not d.strip().startswith("#")]
    assert "loi.extend(loi_k14_do_dai(md))" in dong_thi_hanh
