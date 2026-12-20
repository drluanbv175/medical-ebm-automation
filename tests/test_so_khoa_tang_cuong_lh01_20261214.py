"""Mốc TĂNG CƯỜNG biện pháp LH-01 (CAPA-20261214-02, 14/12/2026).

Sự cố: G0/G1 hai đề tài khoá (v4/v3) trong khi báo cáo kiểm máy còn mục «máy đúng — nội dung chưa sửa» ⇒ mở khoá lỗi
hệ thống LH-01 lúc 14:11:25–14:11:32Z. LH-01 đã có biện pháp từ 03/12 (chuẩn khoá bước 1+2) ⇒ đây là TÁI DIỄN: biện
pháp cũ chưa đủ. Luật đóng vòng (so_khoa.BIEN_PHAP_TU): chỉ đóng khi THÊM mốc tăng cường sau lần mở, không sửa mốc cũ.
Biện pháp tăng cường: chuan_khoa đọc sổ phân xử kiểm máy (179727e2) + chốt đọc sổ thô duyet_kiem_may_api.muc_chua_sua
(e2d99a0d). Test khoá: mốc cũ giữ nguyên, mốc mới đứng SAU lần mở cuối của sự cố, lần mở sau mốc mới thì lại đỏ.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import duyet_kiem_may_api as DK  # noqa: E402
import so_khoa as K  # noqa: E402

LAN_MO_CUOI_CAPA02 = "2026-12-14T14:11:32Z"   # lần mở cuối của sự cố (BTM G1, sổ vết thật)
CHOT = "tests/test_kiem_may_chua_sua_chan_khoa_20261214.py"


def _lan(luc: str) -> dict:
    return {"luc": luc, "nguyen_nhan": {"loai": "loi_he_thong", "ma_loi": "LH-01"}, "gan_co_che": None}


def test_moc_cu_giu_nguyen_moc_tang_cuong_them_sau_su_co():
    moc = K.BIEN_PHAP_TU["LH-01"]
    assert moc[0] == K.MOC_BIEN_PHAP  # không sửa mốc cũ
    # 16/12/2026: thêm mốc tăng cường lần 2 ⇒ ghim đúng giá trị mốc 14/12 (bỏ/đổi nó mà còn mốc sau vẫn phải đỏ)
    assert moc[1] == "2026-12-14T14:26:53Z"
    assert len(moc) >= 2
    assert K._sau_hon(moc[1], LAN_MO_CUOI_CAPA02) is True
    assert all(K._sau_hon(b, a) is True for a, b in zip(moc, moc[1:]))  # mốc nối đuôi theo thời gian


def test_lan_mo_cua_su_co_dong_vong_nho_tang_cuong():
    dv = K.danh_gia_dong_vong(_lan(LAN_MO_CUOI_CAPA02))
    assert dv["dong_vong"] is True and dv["bien_phap_sau"] == K.BIEN_PHAP_TU["LH-01"][1:]
    assert dv["bien_phap_truoc"] == [K.MOC_BIEN_PHAP]


def test_tai_dien_sau_moc_tang_cuong_lai_do():
    # 20/12/2026: thêm mốc #677 + N5 ⇒ lần tái diễn giả định phải SAU mốc cuối (khẳng định giữ nguyên)
    dv = K.danh_gia_dong_vong(_lan("2027-01-15T00:00:00Z"))
    assert dv["dong_vong"] is False and K.BIEN_PHAP_TU["LH-01"][1] in dv["bien_phap_truoc"]


def test_mo_ta_bien_phap_tro_dung_chot_that():
    mo_ta = K.LOI_HE_THONG["LH-01"][1]
    assert "CAPA-20261214-02" in mo_ta and "muc_chua_sua" in mo_ta
    assert callable(DK.muc_chua_sua) and (ROOT / CHOT).is_file()
