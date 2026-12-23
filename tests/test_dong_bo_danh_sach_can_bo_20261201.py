"""Danh sách cán bộ đầu đề cương phải có MỌI vai của bảng nhân lực — 01/12/2026.

Lỗi thật (phân xử phản biện máy C1a, phiếu #31): danh sách dựng MỘT lần lúc chuyển khuôn, văn bản đã theo khuôn không
chuyển lại ⇒ Bảng F.1 có 14 vai, danh sách chỉ 12 (thiếu «Người chuyên trách chọn mẫu», «Điều tra viên ở pha phát
triển bộ câu hỏi»). `sua_ban_da_theo_khuon` nay gọi `dong_bo_danh_sach_can_bo`: chỉ THÊM vai thiếu, giữ mọi dòng đã có.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import khuon_de_cuong_bvqy175 as K  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

CHAM = K.CHAM


def _van(*hang: str) -> list:
    return ["**BÌA**", "", "# DANH SÁCH CÁC CÁN BỘ THAM GIA THỰC HIỆN ĐỀ TÀI", "",
            "| STT | Chức danh, họ và tên | Đơn vị công tác | Nhiệm vụ trong đề tài |", "|---|---|---|---|",
            *hang, "", f"Chủ nhiệm đề tài (ký và ghi rõ họ tên): {CHAM}"]


def _bang(dong: list) -> list:
    i = dong.index("|---|---|---|---|")
    ra = []
    for d in dong[i + 1:]:
        if not d.startswith("|"):
            break
        ra.append([x.strip() for x in d.strip("|").split("|")])
    return ra


VAI = ["Chủ nhiệm đề tài", "Thư ký đề tài", "Điều tra viên", "Người chuyên trách chọn mẫu", "Người nhập liệu"]


def test_them_vai_thieu_theo_thu_tu_bang_giu_ten_da_dien():
    dong = _van("| 1 | BS. Người Thử | Khoa Mẫu | Chủ nhiệm đề tài |", "| 2 | Ys. A | Khoa Mẫu | Thư ký đề tài |",
                f"| 3 | {CHAM} | {CHAM} | Điều tra viên |", f"| 4 | {CHAM} | {CHAM} | Người nhập liệu |")
    bao, canh = K.dong_bo_danh_sach_can_bo(dong, VAI)
    assert _bang(dong) == [["1", "BS. Người Thử", "Khoa Mẫu", "Chủ nhiệm đề tài"],
                           ["2", "Ys. A", "Khoa Mẫu", "Thư ký đề tài"],
                           ["3", CHAM, CHAM, "Điều tra viên"],
                           ["4", CHAM, CHAM, "Người chuyên trách chọn mẫu"],
                           ["5", CHAM, CHAM, "Người nhập liệu"]]
    assert len(bao) == 1 and "thêm 1 vai" in bao[0] and "Người chuyên trách chọn mẫu" in bao[0] and canh == []
    assert dong[-1] == f"Chủ nhiệm đề tài (ký và ghi rõ họ tên): {CHAM}"   # phần sau bảng giữ nguyên


def test_du_vai_thi_khong_doi_gi():
    dong = _van(*[f"| {k} | {CHAM} | {CHAM} | {v} |" for k, v in enumerate(VAI, 1)])
    truoc = list(dong)
    assert K.dong_bo_danh_sach_can_bo(dong, VAI) == ([], [])
    assert dong == truoc


def test_nhieu_nguoi_cung_mot_vai_giu_du():
    dong = _van("| 1 | BS. Người Thử | Khoa Mẫu | Chủ nhiệm đề tài |", "| 2 | ĐD. B | Khoa Mẫu | Điều tra viên |",
                "| 3 | ĐD. C | Khoa Mẫu | Điều tra viên |")
    K.dong_bo_danh_sach_can_bo(dong, VAI)
    vai = [x[3] for x in _bang(dong)]
    assert vai == ["Chủ nhiệm đề tài", "Thư ký đề tài", "Điều tra viên", "Điều tra viên",
                   "Người chuyên trách chọn mẫu", "Người nhập liệu"]
    assert [x[1] for x in _bang(dong)][2:4] == ["ĐD. B", "ĐD. C"]
    assert [x[0] for x in _bang(dong)] == [str(k) for k in range(1, 7)]


def test_vai_la_giu_o_cuoi_va_canh_bao():
    dong = _van("| 1 | BS. Người Thử | Khoa Mẫu | Chủ nhiệm đề tài |", f"| 2 | {CHAM} | {CHAM} | Cố vấn khoa học |")
    bao, canh = K.dong_bo_danh_sach_can_bo(dong, VAI)
    assert _bang(dong)[-1][3] == "Cố vấn khoa học" and len(_bang(dong)) == 6
    assert any("Cố vấn khoa học" in x and "không thấy ở bảng nhân lực" in x for x in canh)
    assert bao



def test_thanh_vien_cua_vai_nhom_va_chu_thich_dem_la_da_co_vai():
    """02/12/2026 (K21 B4 BTM): «Thành viên hội đồng chuyên gia (5 người)» là người của vai «Hội đồng chuyên gia» —
    không thêm dòng trùng; vai trong bảng nhân lực có chú thích «(…)» cũng khớp."""
    vai = ["Chủ nhiệm đề tài", "Hội đồng chuyên gia", "Người nhập liệu (2 người)"]
    dong = _van("| 1 | BS. Người Thử | Khoa Mẫu | Chủ nhiệm đề tài |",
                f"| 2 | {CHAM} | {CHAM} | Thành viên hội đồng chuyên gia (5 người) |",
                f"| 3 | {CHAM} | {CHAM} | Người nhập liệu |")
    truoc = list(dong)
    assert K.dong_bo_danh_sach_can_bo(dong, vai) == ([], [])
    assert dong == truoc


def test_thanh_vien_khong_khop_vai_khac():
    """Tiền tố «Thành viên» chỉ được bỏ để so ĐÚNG tên vai còn lại — «Thành viên nhóm khác» không lấp vai nào."""
    dong = _van("| 1 | BS. Người Thử | Khoa Mẫu | Chủ nhiệm đề tài |",
                f"| 2 | {CHAM} | {CHAM} | Thành viên nhóm khác |")
    bao, canh = K.dong_bo_danh_sach_can_bo(dong, ["Chủ nhiệm đề tài", "Hội đồng chuyên gia"])
    assert [x[3] for x in _bang(dong)] == ["Chủ nhiệm đề tài", "Hội đồng chuyên gia", "Thành viên nhóm khác"]
    assert bao and any("Thành viên nhóm khác" in x for x in canh)

def test_khong_co_bang_nhan_luc_thi_khong_dung():
    dong = _van(f"| 1 | {CHAM} | {CHAM} | Chủ nhiệm đề tài |")
    truoc = list(dong)
    assert K.dong_bo_danh_sach_can_bo(dong, []) == ([], [])
    assert dong == truoc


def _that(ma: str) -> str:
    ten = f"DE_CUONG_NOP_HOI_DONG_{ma}.md"
    return (DTM.ho_so_that(ma, ten) / ten).read_text(encoding="utf-8")


def test_de_cuong_that_c1a_du_13_vai_giu_chu_nhiem_va_lan_hai_khong_doi():
    goc = _that(DTM.C1A)
    md, bao, _ = K.sua_ban_da_theo_khuon(goc)
    bang = _bang(md.splitlines())
    vai = [x[3] for x in bang]
    # 22/12/2026: bác sĩ yêu cầu bỏ dòng «Nhà thống kê (kiêm nhiệm)» — chủ nhiệm trực tiếp phân tích ⇒ 13 vai
    assert len(bang) == 13 and vai[3] == "Người chuyên trách chọn mẫu"
    assert not [x for x in vai if "thống kê" in x.lower()]
    assert vai[5].startswith("Điều tra viên ở pha phát triển bộ câu hỏi")
    chu_nhiem = _bang(goc.splitlines())[0]
    assert bang[0][1] == chu_nhiem[1] and CHAM not in bang[0][1] and bang[0][3] == "Chủ nhiệm đề tài"
    assert "Người giữ dữ liệu độc lập" in vai and "Người giám sát độc lập" in vai
    lai, bao2, _ = K.sua_ban_da_theo_khuon(md)
    assert lai == md and not [x for x in bao2 if "danh sách cán bộ" in x]


def test_de_cuong_that_btm_da_du_vai_khong_doi_danh_sach():
    goc = _that(DTM.BTM)
    md, bao, _ = K.sua_ban_da_theo_khuon(goc)
    assert _bang(md.splitlines()) == _bang(goc.splitlines())
    assert not [x for x in bao if "danh sách cán bộ" in x]
