"""Mốc TĂNG CƯỜNG thứ hai của LH-01 (16/12/2026) — chốt NỘI DUNG G0 (`doi_chieu_nguon_g0.muc_chan`).

Sự cố: C1a G0/G1 mở lại 14/12/2026 23:10:45–23:10:47Z (CAPA-20261214-02, LH-01) SAU mốc tăng cường 14:26:53Z:
kiểm máy một lượt không đo hết nhãn sàng lọc — PMID 10948789 ở `sang_loc_khong_loc` mang nhãn «khong» trái thang 21/11
(3) mà không phép đo tất định nào bắt. `so_khoa.py hieu-luc` báo 🔴 «CHƯA hiệu lực — tăng cường biện pháp». Biện pháp
tăng cường: chuẩn khoá G0 đối chiếu MỌI nhóm của bảng G0 với bản ghi nguồn có câu neo và SUY nhãn tất định theo thang
(bắt đúng 10948789 trên bản lưu v5 — tests/test_doi_chieu_nguon_g0_20261216.py). Luật đóng vòng: THÊM mốc, không sửa
mốc cũ; tái diễn sau mốc mới thì lại đỏ.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import doi_chieu_nguon_g0 as DCN  # noqa: E402
import so_khoa as K  # noqa: E402

LAN_MO_CUOI = "2026-12-14T23:10:47Z"   # lần mở cuối của đợt tái diễn (C1a G1, sổ vết thật)
CHOT = "tests/test_doi_chieu_nguon_g0_20261216.py"


def _lan(luc: str) -> dict:
    return {"luc": luc, "nguyen_nhan": {"loai": "loi_he_thong", "ma_loi": "LH-01"}, "gan_co_che": None}


def test_moc_cu_giu_nguyen_moc_moi_noi_duoi_sau_tai_dien():
    moc = K.BIEN_PHAP_TU["LH-01"]
    assert moc[:2] == [K.MOC_BIEN_PHAP, "2026-12-14T14:26:53Z"]  # không sửa mốc cũ
    assert len(moc) >= 3 and K._sau_hon(moc[2], LAN_MO_CUOI) is True
    assert all(K._sau_hon(b, a) is True for a, b in zip(moc, moc[1:]))


def test_tai_dien_23h10_dong_vong_nho_moc_moi():
    dv = K.danh_gia_dong_vong(_lan(LAN_MO_CUOI))
    assert dv["dong_vong"] is True and dv["bien_phap_sau"] == K.BIEN_PHAP_TU["LH-01"][2:]


def test_tai_dien_sau_moc_moi_lai_do():
    dv = K.danh_gia_dong_vong(_lan("2026-12-30T00:00:00Z"))
    assert dv["dong_vong"] is False and K.BIEN_PHAP_TU["LH-01"][2] in dv["bien_phap_truoc"]


def test_mo_ta_bien_phap_tro_dung_chot_that():
    mo_ta = K.LOI_HE_THONG["LH-01"][1]
    assert "doi_chieu_nguon_g0.muc_chan" in mo_ta and "sang_loc_khong_loc" in mo_ta
    assert callable(DCN.muc_chan) and (ROOT / CHOT).is_file()
