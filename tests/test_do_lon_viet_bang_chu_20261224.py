# -*- coding: utf-8 -*-
"""Độ lớn viết bằng CHỮ phải khớp tỷ số (24/12/2026).

Bài tổng quan gộp giả lập kể «giảm khoảng một phần ba nguy cơ tương đối» cho RR 0,75 (là một phần tư), và gọi mô hình cố
định là «trùng mô hình ngẫu nhiên do không có không đồng nhất» khi I² là 5,5%. G6.5, G7 và G8 đều xanh vì mọi chốt cũ
chỉ đối chiếu CHỮ SỐ. Ngoại tuyến, dữ liệu giả.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dien_giai_ket_qua as DG  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_bien_the_kho as BT  # noqa: E402
import gia_lap_ho_so_sau_g6 as HS  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402

from tests.test_dien_giai_so_trang_thai_20261010 import BAN, STUDY, _de_tai  # noqa: E402
from tests.test_g7_chong_spin_20261130 import KC, META, _ban_thao  # noqa: E402

O_CU = "giảm tuyệt đối 3%, dưới ngưỡng 5% đã định"


@pytest.mark.parametrize("cau, ty_so", [
    ("Giảm khoảng một phần ba nguy cơ tương đối", 0.75),
    ("Nguy cơ thấp hơn khoảng một phần tư", 0.62),
    ("giảm gần một nửa nguy cơ tương đối", 0.70),
    ("Tăng khoảng một phần ba nguy cơ tương đối", 1.75),
    ("Tăng khoảng một phần tư nguy cơ tương đối", 0.75),  # sai chiều
])
def test_sai_do_lon_hoac_sai_chieu_bi_bat(cau, ty_so):
    assert DG.do_lon_viet_sai(cau, [ty_so]), cau


@pytest.mark.parametrize("cau, ty_so", [
    ("Giảm khoảng một phần ba nguy cơ tương đối", 0.69),
    ("Giảm khoảng một phần tư nguy cơ tương đối", 0.75),
    ("mức tăng khoảng hai phần ba là đáng kể", 1.68),
    ("SGLT2i giảm nhập viện vì suy tim khoảng một phần ba", 0.66),
    ("giảm ở một nửa số người bệnh", 0.75),
    ("huyết áp giảm, một nửa người bệnh đạt đích", 0.75),
    ("giảm liều một nửa khi eGFR thấp", 0.75),
    ("giảm nguy cơ tuyệt đối một phần ba", 0.75),
    ("giảm 25% ở nhóm can thiệp, một phần ba ngừng thuốc", 0.75),
])
def test_dung_do_lon_hoac_khong_noi_ve_ty_so_thi_im(cau, ty_so):
    assert DG.do_lon_viet_sai(cau, [ty_so]) == [], cau


def _ban(o: str = O_CU, muc2: str = "") -> str:
    ban = BAN.replace(O_CU, o)
    assert O_CU in BAN
    return ban.replace("## 3. Đối chiếu y văn", f"{muc2}\n\n## 3. Đối chiếu y văn", 1) if muc2 else ban


def _loi(tmp_path, ban: str):
    return [x for x in DG.kiem(STUDY, _de_tai(tmp_path, ban), "cohort") if "viết bằng chữ" in x]


def test_bang_ket_qua_chinh_ghi_sai_phan_so(tmp_path):
    loi = _loi(tmp_path, _ban("giảm khoảng một phần ba nguy cơ tương đối"))  # RR 0,85
    assert len(loi) == 1 and "dòng 1" in loi[0] and "15%" in loi[0], loi


def test_muc_2_ghi_sai_phan_so(tmp_path):
    loi = _loi(tmp_path, _ban(muc2="Về ý nghĩa lâm sàng, mức giảm khoảng một nửa nguy cơ là đáng kể."))
    assert len(loi) == 1 and loi[0].startswith("mục 2"), loi


def test_ban_mau_dung_thi_khong_bao(tmp_path):
    assert _loi(tmp_path, BAN) == []


def test_ket_luan_ban_thao_ghi_sai_phan_so_la_block(tmp_path):
    out = _de_tai(tmp_path, BAN)
    kl = f"Can thiệp liên quan với giảm {KC.lower()} khoảng một phần ba."
    c = G7Q.cham_chong_spin(_ban_thao(ket_luan=kl), out, STUDY, META, "cohort")
    assert c["status"] == "BLOCK" and "độ lớn viết bằng chữ sai" in c["evidence"], c


@pytest.mark.parametrize("x, chu", [(0.25, "một phần tư"), (0.31, "một phần ba"), (0.21, "một phần năm"),
                                    (0.48, "một nửa"), (0.66, "hai phần ba")])
def test_phan_so_gan_nhat(x, chu):
    assert GL._phan_so_gan(x) == chu
    assert DG.do_lon_viet_sai(f"giảm khoảng {chu} nguy cơ tương đối", [1 - x]) == []


def test_kich_ban_tong_quan_gop_khong_viet_san_do_lon():
    """Lời của các tổng quan gộp giả lập lấy độ lớn và lời so hai mô hình từ kết quả lượt chạy, không viết sẵn."""
    ma_nguon = (Path(HS.__file__).read_text(encoding="utf-8"), Path(BT.__file__).read_text(encoding="utf-8"))
    for van in ma_nguon:
        assert "do không có không đồng nhất" not in van
    assert ma_nguon[0].count("{rr_gop_muc}") == 3 and ma_nguon[1].count("{rr_gop_muc}") == 3


def test_ho_so_benh_chung_khong_viet_san_do_lon_khi_or_doi_theo_kich_ban():
    """60 kịch bản, 24/12/2026: bài ghép cặp (OR 2,45) dùng lại lời của bài gốc (OR 1,68) nên kể «tăng hai phần ba»."""
    van = HS.ho_so_sau_g6()["benh_chung"]["dien_giai"]["muc_2"]
    assert "{or_hieu_chinh}" in van
    assert not DG._DO_LON_CHU.search(van)
