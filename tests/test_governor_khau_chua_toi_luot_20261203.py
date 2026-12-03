# -*- coding: utf-8 -*-
"""Research Governor: việc hợp đồng SAP ở khâu CHƯA ĐƯỢC LÀM TIẾP là «chưa tới lượt», không phải «hệ làm tiếp»
(03/12/2026).

Sự cố: đề tài BTM đang mở G2 (khâu cần hoàn thiện G2), G4 thuộc diện «chưa được làm tiếp — sinh lại sau khi khâu mở được
khoá» (`buoc_dang_mo`). Vậy mà lượt governor ghi «🤖 Hệ làm tiếp: SAP đã ĐỔI sau khi lập hợp đồng — chạy lại
`hop_dong_sap.py ghi`», tức giao hệ sửa khâu SAU trong khi khâu trước còn mở — trái NGUYÊN TẮC TỔNG NGHIÊN CỨU (a) «sửa
đúng khâu rồi khoá; không sửa cổng sau khâu cần hoàn thiện». Việc vẫn là việc hệ (R-14 «hợp đồng SAP lệch SAP ⇒ việc
hệ») nhưng phải ghi rõ CHƯA TỚI LƯỢT và điều kiện tới lượt — như các mục G5 «chưa tới lượt: chờ …» của C1a.
Bộ chạy lệnh giả (ngoại tuyến), không chạm đề tài thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _bdm, _j, _mo_ta  # noqa: E402

SAI = (1, _j({"hop_le": False, "loi": ["SAP đã ĐỔI sau khi lập hợp đồng — chạy lại hop_dong_sap.py ghi"]}), "")


def _bdm_btm(chua_lam_tiep=("G4", "G6")):
    """Đúng hình BTM 03/12: khoá G0, G1, G3 (G3 ngoài thứ tự) · đang mở G2 · có tài liệu G4 nhưng G4 chưa được làm
    tiếp."""
    b = _bdm(dang_mo="G2", can_ht="G2", khoa=("G0", "G1", "G3"), tai_lieu=("G0", "G1", "G2", "G3", "G4"),
             ngoai=("G3",))
    b["chua_lam_tiep"] = list(chua_lam_tiep)
    return b


def test_g4_chua_lam_tiep_thi_hop_dong_sap_la_chua_toi_luot():
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(_bdm_btm()), ""), hop_dong_sap_py__kiem=SAI), [])
    # 03/12/2026 (#486): việc chưa tới lượt vào nhóm ⏳ `cho_toi_luot`, KHÔNG ở 🤖 «hệ làm tiếp».
    he = _mo_ta(kq, "cho_toi_luot", "hop_dong_sap")
    assert len(he) == 1 and not _mo_ta(kq, "vo_khoa") and not _mo_ta(kq, "viec_he", "hop_dong_sap")
    assert "chưa tới lượt" in he[0] and "G4 chưa được làm tiếp" in he[0]
    assert "sau khi G2 khoá" in he[0]  # điều kiện tới lượt nêu đúng khâu đang mở
    assert he[0].startswith("SAP đã ĐỔI")  # lỗi gốc của công cụ vẫn đứng đầu (truy vết)


def test_g4_da_duoc_lam_tiep_thi_van_la_viec_he_lam_ngay():
    """G4 không ở diện «chưa được làm tiếp» (vd. đang là khâu mở) ⇒ việc hệ thường, không gắn «chưa tới lượt»."""
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(_bdm_btm(chua_lam_tiep=("G6",))), ""),
                                  hop_dong_sap_py__kiem=SAI), [])
    he = _mo_ta(kq, "viec_he", "hop_dong_sap")
    assert len(he) == 1 and "chưa tới lượt" not in he[0] and not _mo_ta(kq, "cho_toi_luot")


def test_g4_da_khoa_van_la_vo_khoa_du_co_trong_chua_lam_tiep():
    """Thứ tự nhóm không đổi: G4 ĐÃ KHOÁ mà hợp đồng lệch ⇒ vỡ khoá (không bị hạ thành «chưa tới lượt»)."""
    b = _bdm(dang_mo="G5", can_ht="G5", khoa=("G0", "G1", "G2", "G3", "G4"))
    b["chua_lam_tiep"] = ["G4"]  # dữ liệu mâu thuẫn có chủ ý: khoá thắng
    kq = G.do_mot_de_tai(ST, Chay(buoc_dang_mo_py=(1, _j(b), ""), hop_dong_sap_py__kiem=SAI), [])
    vo = _mo_ta(kq, "vo_khoa", "hop_dong_sap")
    assert vo and not _mo_ta(kq, "viec_he", "hop_dong_sap") and not _mo_ta(kq, "cho_toi_luot")
    assert "chưa tới lượt" not in vo[0]  # vỡ khoá không bao giờ được nói như việc «chờ tới lượt»
