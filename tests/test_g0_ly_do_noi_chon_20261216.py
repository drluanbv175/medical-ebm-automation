"""Chốt tất định: lý do loại «không liên quan» chỉ nêu nơi chốn/quần thể (CAPA-20261214-02 C1a, 16/12/2026).

Sự cố: G0 C1a v5 khoá khi ba bài nằm ở `sang_loc_khong_loc` với lý do chỉ là nơi chốn/quần thể — thang 18/11 + nguyên
tắc 21/11 nói khác nước/khác bối cảnh vẫn là trực tiếp, quần thể con ⇒ gián tiếp. Lượt kiểm máy API 14/12 phán «hợp lý»,
15/12 phán «không hợp lý» ⇒ mở G0 v6/G1 v5 (LH-01, 23:10Z). Biện pháp tăng cường: `g0_tong_hop.kiem_tong_hop` (G0-AUTO-09)
đo quy tắc này MỖI lần chấm — không phụ thuộc lượt API. Test dùng NGUYÊN VĂN lý do cũ (git ea73e2c9…a7bf00ef) làm mẫu
phải bắt, và nguyên văn lý do hiện hành của hai đề tài thật làm mẫu phải KHÔNG bắt (bắt nhầm ⇒ vỡ khoá G0 đang hợp lệ).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import g0_tong_hop as G  # noqa: E402

#: Nguyên văn lý do đã khoá ở G0 C1a v5 (sai thang) — cụm nơi chốn/quần thể máy phải chỉ ra.
LY_DO_SAI = [
    ("người Mỹ gốc Việt/Hoa tại Hoa Kỳ (bản ghi vượt trần)", "Mỹ"),
    ("nữ cựu binh Hoa Kỳ (VHA)", "Hoa Kỳ"),
    ("hệ thống y tế Bắc California, Hoa Kỳ", "California"),
    ("cựu binh Hoa Kỳ (VHA) — khớp chữ «Vietnam»", "Hoa Kỳ"),
    ("người bệnh ngoại trú tại một bệnh viện tuyến tỉnh", "tại"),
    ("phụ nữ sau sinh", "phụ nữ"),
]

#: Nguyên văn lý do HIỆN HÀNH của hai đề tài thật (đúng thang) — có nêu nơi chốn/quần thể nhưng nêu cả khái niệm khác,
#: hoặc không nêu nơi chốn ⇒ quy tắc không bắt.
LY_DO_DUNG = [
    "cựu binh Hoa Kỳ (VHA) — khớp chữ «Vietnam»; khái niệm khác: cảm giác thuộc về và việc giữ lịch hẹn/tham gia chăm "
    "sóc, không đo hài lòng hay chất lượng chăm sóc",
    "cùng bệnh viện và quần thể, khái niệm chính là thuốc hạ glucose và kiểm soát đường huyết [phân xử 2026-11-21]",
    "quần thể con suy thận, khái niệm chính là tính phù hợp thuốc hạ glucose",
    "Khảo sát nhân viên y tế, không đo kết cục ở người bệnh; nhất quán với PMID 41512580 (21/11).",
    "Loãng xương ở nam cao tuổi — lạc đề.",
    # nêu quần thể/nơi chốn NHƯNG kèm phán «lạc đề» (khái niệm) ⇒ không bắt
    "Loãng xương ở phụ nữ Hoa Kỳ — lạc đề.",
    "Khác khái niệm chính — lựa chọn nơi khám (VHLSS 2006–2020), không đo hài lòng hay thời gian chờ",
    "Khớp chữ «Vietnam» trong truy vấn, khác hẳn chủ đề.",
    "dược lâm sàng từ xa (telepharmacy), khác chủ đề",
    "lọc máu và chất lượng dịch lọc",
    "can thiệp chăm sóc giảm nhẹ trong phòng khám HIV",
    "chương trình đào tạo sau đại học y học gia đình",
    "Chủ đề rung nhĩ/đột quỵ, không liên quan chăm sóc thận.",
]


@pytest.mark.parametrize("ly_do,cum", LY_DO_SAI)
def test_ly_do_chi_noi_chon_bi_bat(ly_do, cum):
    assert G.ly_do_chi_noi_chon(ly_do) == cum


@pytest.mark.parametrize("ly_do", LY_DO_DUNG)
def test_ly_do_neu_khai_niem_hoac_khong_noi_chon_khong_bi_bat(ly_do):
    assert G.ly_do_chi_noi_chon(ly_do) is None


def test_rong_khong_ket_luan():
    assert G.ly_do_chi_noi_chon("") is None and G.ly_do_chi_noi_chon(None) is None


def test_my_pham_viet_thuong_khong_phai_my():
    # danh từ riêng phân biệt hoa/thường: «mỹ phẩm» không phải nước Mỹ
    assert G.ly_do_chi_noi_chon("quảng cáo mỹ phẩm") is None


def _bai(pmid: str, ly_do: str, lien_quan: str = "khong") -> dict:
    return {"pmid": pmid, "lien_quan": lien_quan, "ly_do": ly_do, "thiet_ke_that": "cắt ngang", "tom_tat": "x",
            "tieu_de": "x", "cach_tim": "PubMed · truy vấn · 2026-12-16"}


def _loi_noi_chon(du_lieu: dict, khong_loc=None) -> list:
    return [x for x in G.kiem_tong_hop(du_lieu, [], khong_loc) if "chỉ nêu nơi chốn/quần thể" in x]


def test_kiem_tong_hop_bat_o_sang_loc_khong_loc():
    du = {"sang_loc_khong_loc": [_bai("10948789", LY_DO_SAI[0][0]), _bai("35880766", LY_DO_DUNG[0])]}
    loi = _loi_noi_chon(du, {"pmid_bo_loc_da_loai": ["10948789", "35880766"]})
    assert len(loi) == 1 and "sang_loc_khong_loc PMID 10948789" in loi[0] and "«Mỹ»" in loi[0]


def test_kiem_tong_hop_bat_o_sang_loc_nen():
    du = {"sang_loc": [_bai("28558740", LY_DO_SAI[1][0]), _bai("29605829", "Khác kết cục — chất lượng sống.")]}
    loi = _loi_noi_chon(du)
    assert len(loi) == 1 and "sang_loc PMID 28558740" in loi[0]


def test_kiem_tong_hop_bat_o_nguon_bo_sung():
    du = {"nguon_bo_sung": [_bai("31013464", LY_DO_SAI[2][0]),
                            _bai("31013465", LY_DO_SAI[2][0], lien_quan="gian_tiep")]}
    loi = _loi_noi_chon(du)
    # chỉ bài xếp «không liên quan» bị xét; bài gián tiếp nêu bối cảnh là đúng thang
    assert len(loi) == 1 and "nguon_bo_sung[1] 31013464" in loi[0]


def test_khong_loc_vang_van_xet_bang_khong_loc_qua_sang_loc_nen():
    # nhánh không lọc chỉ được xét khi có `khong_loc` (đúng luật 17/10); bảng nền luôn xét
    du = {"sang_loc_khong_loc": [_bai("10948789", LY_DO_SAI[0][0])]}
    assert _loi_noi_chon(du) == []
    assert len(_loi_noi_chon(du, {"pmid_bo_loc_da_loai": ["10948789"]})) == 1
