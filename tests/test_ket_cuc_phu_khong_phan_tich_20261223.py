# -*- coding: utf-8 -*-
"""Kết cục phụ SAP khai không phân tích phải được bản thảo nói rõ (23/12/2026).

Đọc bản thảo thử nghiệm giả lập như một phản biện: Tóm tắt và Phương pháp liệt kê hai kết cục phụ, Kết quả chỉ có một,
và không câu nào cho biết kết cục kia không được phân tích vì phiếu không hỏi. SAP đã ghi điều đó; mọi cổng vẫn xanh.
Cùng lượt đọc: phần tác hại của bản nộp hứa «bảng ngay dưới» trong khi bản nộp đã bỏ bảng mô hình của tác hại.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7  # noqa: E402

PHU = ["Huyết áp tâm thu tại tháng 6", "Tuân thủ dùng thuốc tại tháng 6"]
SAP2 = ("- **Kết cục phụ 1:** Huyết áp tâm thu tại tháng 6. Biến `ha_tt_t6`; phân tích: hiệu số trung bình\n"
        "- **Kết cục phụ 2:** Tuân thủ dùng thuốc tại tháng 6. KHÔNG phân tích trong đề tài này: Phiếu không hỏi "
        "tuân thủ (PI chốt ở G3) *(điền sẵn từ quyết định đã chốt)*  \n")
BO = [("Tuân thủ dùng thuốc tại tháng 6", "Phiếu không hỏi tuân thủ")]


def test_doc_ten_va_ly_do_tu_sap():
    assert HD.ket_cuc_phu_khong_phan_tich(SAP2) == BO
    assert HD.ket_cuc_phu_khong_phan_tich(SAP2.replace(". KHÔNG phân tích", " — KHÔNG phân tích")) == BO
    assert HD.ket_cuc_phu_khong_phan_tich(SAP2.splitlines()[0]) == []


def test_tom_tat_g7_mang_danh_sach_nay():
    hd = {"noi_dung": {"muc": {"2": {"dong": SAP2.splitlines()}}}}
    assert HD.tom_tat_g7(hd)["phu_khong_phan_tich"] == BO
    hd["noi_dung"]["muc"]["2"]["dong"] = SAP2.splitlines()[:1]
    assert "phu_khong_phan_tich" not in HD.tom_tat_g7(hd)


def test_tom_tat_chi_neu_ket_cuc_co_phan_tich_con_phuong_phap_va_ket_qua_noi_ly_do():
    k = G7.khung_theo_thiet_ke_g7("rct", PHU, {"phu_khong_phan_tich": BO})
    assert k["tom_tat_ket_cuc"]("A", "[CẦN]")[1] == "Kết cục phụ: Huyết áp tâm thu tại tháng 6  "
    pp = "\n".join(k["muc_ket_cuc"]("(SAP §2)", "- A", "; ".join(PHU)))
    assert ("Tuân thủ dùng thuốc tại tháng 6 — định trước trong đề cương nhưng không được phân tích trong nghiên cứu "
            "này: phiếu không hỏi tuân thủ.") in pp
    assert k["dong_phu_bo"] == [
        "Kết cục phụ không được phân tích: Tuân thủ dùng thuốc tại tháng 6 (Phiếu không hỏi tuân thủ).  "]
    assert k["co_phu_phan_tich"] is True


def test_moi_ket_cuc_phu_deu_khong_phan_tich():
    k = G7.khung_theo_thiet_ke_g7("rct", PHU[1:], {"phu_khong_phan_tich": BO})
    assert k["tom_tat_ket_cuc"]("A", "[CẦN]") == ["**Outcomes:** Kết cục chính: A  "]
    assert k["co_phu_phan_tich"] is False and k["co_ket_cuc_phu"] is True


def test_khong_co_khai_bao_thi_nhu_cu():
    k = G7.khung_theo_thiet_ke_g7("rct", PHU, {})
    assert k["tom_tat_ket_cuc"]("A", "[CẦN]")[1] == f"Kết cục phụ: {'; '.join(PHU)}  "
    assert k["dong_phu_bo"] == [] and k["co_phu_phan_tich"] is True
    assert not any("không được phân tích" in x for x in k["muc_ket_cuc"]("(SAP §2)", "- A", "B"))
    # định tính không có kết cục phụ định lượng
    assert G7.khung_theo_thiet_ke_g7("qualitative", PHU, {"phu_khong_phan_tich": BO})["dong_phu_bo"] == []


@pytest.mark.parametrize("van, trang_thai", [
    ("Kết cục phụ: Huyết áp tâm thu tại tháng 6; Tuân thủ dùng thuốc tại tháng 6.", "REVIEW"),
    ("Bài không nhắc tới kết cục nào khác.", "REVIEW"),
    ("Tuân thủ dùng thuốc tại tháng 6 — định trước nhưng không được phân tích: phiếu không hỏi.", "PASS"),
    ("Kết cục phụ không được phân tích: Tuân thủ dùng thuốc tại tháng 6 (phiếu không hỏi).", "PASS"),
])
def test_cong_g7_hoi_ket_cuc_phu_bi_bo(tmp_path, monkeypatch, van, trang_thai):
    hd = {"noi_dung": {"muc": {"2": {"dong": SAP2.splitlines()}}}}
    monkeypatch.setattr(HD, "doc", lambda *_a: (hd, []))
    kq = G7Q.doi_chieu_ket_cuc_phu_bo(tmp_path, van)
    assert kq["status"] == trang_thai
    assert G7Q.doi_chieu_phan_tich_sap_g6(tmp_path, van)["status"] == trang_thai


def test_cong_g7_im_khi_sap_khong_khai(tmp_path, monkeypatch):
    hd = {"noi_dung": {"muc": {"2": {"dong": SAP2.splitlines()[:1]}}}}
    monkeypatch.setattr(HD, "doc", lambda *_a: (hd, []))
    assert G7Q.doi_chieu_ket_cuc_phu_bo(tmp_path, "x") is None


def test_ban_nop_khong_hua_bang_o_phan_tac_hai():
    dong = ["**Tác hại: biến cố bất lợi nghiêm trọng, theo nhóm**", "",
            "Nhóm chăm sóc thường quy: 1/118 (0,8%); nhóm tin nhắn: 2/100 (2,0%)  ",
            "Hiệu số nguy cơ thô (nhóm tin nhắn − nhóm chăm sóc thường quy): RD = 0,0115 (KTC 95% -0,02–0,04)  ",
            "Mô hình đa biến: không chạy hồi quy (rào EPV) — theo SAP thay bằng phương pháp biến cố hiếm định trước "
            "(bảng ngay dưới).  ", "*Firth*", "| Biến | OR |", "|---|---|", "| Nhóm | 1,988 |"]
    ra = "\n".join(BN._gon_so_sanh_tho(dong, True))
    assert "bảng ngay dưới" not in ra and "1,988" not in ra and "2/100" in ra and "RD = 0,0115" in ra
