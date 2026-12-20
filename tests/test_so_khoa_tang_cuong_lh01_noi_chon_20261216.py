"""Mốc TĂNG CƯỜNG lần 2 biện pháp LH-01 (CAPA-20261214-02 C1a, 16/12/2026).

Sự cố: G0 C1a v5 khoá khi lý do loại chỉ theo nơi chốn lọt qua (một lượt kiểm máy API không đo hết nhãn) ⇒ mở G0 v6 ·
G1 v5 do LH-01 lúc 23:10:45–23:10:47Z 14/12 — SAU mốc tăng cường 14:26:53Z ⇒ biện pháp lần 1 chưa đủ (hieu_luc 🔴).
Biện pháp lần 2: G0-AUTO-09 đo tất định lý do loại «không liên quan» chỉ nêu nơi chốn/quần thể
(`g0_tong_hop.ly_do_chi_noi_chon`, commit 71cee3b1). Luật đóng vòng: THÊM mốc sau lần mở, không sửa mốc cũ; lần mở sau
mốc mới thì lại đỏ.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import g0_tong_hop as G  # noqa: E402
import so_khoa as K  # noqa: E402

LAN_MO_CUOI = "2026-12-14T23:10:47Z"   # lần mở cuối của sự cố (C1a G1, sổ vết thật stt 104)
MOC_LAN_2 = "2026-12-15T21:52:52Z"     # giờ commit biện pháp 71cee3b1
CHOT = "tests/test_g0_ly_do_noi_chon_20261216.py"


def _lan(luc: str) -> dict:
    return {"luc": luc, "nguyen_nhan": {"loai": "loi_he_thong", "ma_loi": "LH-01"}, "gan_co_che": None}


def test_moc_lan_2_noi_duoi_khong_sua_moc_cu():
    # 20/12/2026: mốc #677 (gộp 08:56:12Z 16/12) + N5 nối đuôi ⇒ ghim ba mốc đầu, không sửa mốc cũ
    assert K.BIEN_PHAP_TU["LH-01"][:3] == [K.MOC_BIEN_PHAP, "2026-12-14T14:26:53Z", MOC_LAN_2]
    assert K._sau_hon(MOC_LAN_2, LAN_MO_CUOI) is True


def test_lan_mo_23h10_dong_vong_nho_moc_lan_2():
    for luc in ("2026-12-14T23:10:45Z", LAN_MO_CUOI):
        dv = K.danh_gia_dong_vong(_lan(luc))
        assert dv["dong_vong"] is True and dv["bien_phap_sau"][0] == MOC_LAN_2
        assert dv["bien_phap_truoc"] == [K.MOC_BIEN_PHAP, "2026-12-14T14:26:53Z"]


def test_tai_dien_sau_moc_lan_2_lai_do():
    dv = K.danh_gia_dong_vong(_lan("2027-01-15T00:00:00Z"))  # sau mốc cuối (20/12: thêm mốc #677 + N5)
    assert dv["dong_vong"] is False and MOC_LAN_2 in dv["bien_phap_truoc"]


def test_mo_ta_bien_phap_tro_dung_chot_that():
    mo_ta = K.LOI_HE_THONG["LH-01"][1]
    assert "ly_do_chi_noi_chon" in mo_ta and "G0-AUTO-09" in mo_ta
    assert callable(G.ly_do_chi_noi_chon) and (ROOT / CHOT).is_file()
