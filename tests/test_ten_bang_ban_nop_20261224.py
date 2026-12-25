"""Tên bảng và số của bản nộp (24/12/2026, đọc bài PLS-SEM và bài thử nghiệm theo cụm như một phản biện).

Ba lỗi đã gặp: bảng của phân nhóm nằm lẫn trong phần chính và nhiều bảng cùng một tên; mô hình chỉ có biến nhóm bị gọi
là «đa biến, đã hiệu chỉnh»; khối đã có ước lượng tính cụm vẫn in thêm số giả định quan sát độc lập."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import pls_sem as PLS  # noqa: E402
import run_g7_auto as G7  # noqa: E402

BANG = ["| Biến | β |", "|---|---|", "| A | 0,1 |", ""]


def test_tieu_de_con_o_lai_trong_phan_nhom_dang_mo():
    dong = ["**Kết cục chính:**", "Ước lượng chính 0,5", "", "**Mô hình cấu trúc**", "", *BANG,
            "**Phân nhóm tiền định:**", "", "**Nhóm nhỏ tiền định: nam** (n = 240)", "", "**Mô hình cấu trúc**", "",
            *BANG]
    chinh, bo_sung = BN._rut_ket_qua(dong, ["| Phân tích | β |", "|---|---|", "| Nam | 0,2 |"])
    assert "\n".join(chinh).count("| A | 0,1 |") == 1 and "| Nam | 0,2 |" in chinh
    phu = "\n".join(bo_sung)
    assert "Nhóm nhỏ tiền định: nam" in phu and phu.count("| A | 0,1 |") == 1


def test_bang_cua_phan_tich_phu_mang_ten_phan_tich():
    dong = ["## KẾT QUẢ BỔ SUNG", "", "**Huyết áp tâm thu tại tháng 6.** (n = 240)", "", "*Mô hình đa biến*", "", *BANG,
            "**So sánh thô hai nhóm** (n = 320)", "", "*Ước lượng của phân tích độ nhạy này — Mô hình Poisson*", "",
            *BANG, "**Cảnh báo:**", "", "*Mô hình đa biến*", "", *BANG]
    ten = [d for d in BN._danh_so_bang(dong) if d.startswith("*Bảng")]
    assert ten[0].startswith("*Bảng") and "Huyết áp tâm thu tại tháng 6 — Mô hình đa biến*" in ten[0]
    assert "So sánh thô hai nhóm — Mô hình Poisson*" in ten[1] and "độ nhạy này" not in ten[1]
    assert "So sánh thô" not in ten[2]  # tiêu đề có dấu hai chấm khép phân tích đang mở


def _tom(covariates, **khac) -> dict:
    mh = {"model": "poisson_robust", "n": 320, "n_bien_co": 185,
          "results": [{"variable": "nhom", "PR_adj": 1.4667, "CI_95": [1.19, 1.8], "p": 0.0006}]}
    da = {"model": "logistic", "n": 320,
          "results": [{"variable": "nhom", "OR_adj": 2.4, "CI_95": [1.5, 3.9], "p": 0.001}]}
    return {"dac_ta_phan_tich": {"group": "nhom", "covariates": covariates, **khac},
            "poisson_pr": mh, "multivariate": da}


@pytest.mark.parametrize("khoi", [G7._khoi_poisson_g6, lambda t: G7._bang_da_bien_g6(t, "G6")])
def test_mo_hinh_chi_co_bien_nhom_khong_goi_la_da_hieu_chinh(khoi):
    tho = "\n".join(khoi(_tom([])))
    assert "chỉ có biến nhóm" in tho and "chưa hiệu chỉnh hiệp biến" in tho
    assert "đa biến" not in tho and "| Biến | PR hiệu chỉnh |" not in tho and "| Biến | OR hiệu chỉnh |" not in tho
    for t in (_tom(["tuoi"]), _tom([], bo_ghep="cap"), {**_tom([]), "dac_ta_phan_tich": {}}):
        du = "\n".join(khoi(t))
        assert "Mô hình đa biến" in du and "hiệu chỉnh | 95% CI" in du


def test_gan_da_tri_khong_hiep_bien_cot_khong_ghi_hieu_chinh():
    mi = {"n_imputations": 20, "n_missing_rows": 28, "n_total": 320,
          "results": [{"variable": "nhom", "PR_adj": 1.46, "CI_95": [1.19, 1.8], "p": 0.0006}]}
    t = {**_tom([]), "multiple_imputation": mi}
    assert "| Biến | PR | 95% CI | p |" in G7._khoi_mi_g6(t)
    t["dac_ta_phan_tich"]["covariates"] = ["tuoi"]
    assert "| Biến | PR hiệu chỉnh | 95% CI | p |" in G7._khoi_mi_g6(t)


KHOI_CUM = """**Kết cục chính:**
Nhóm chăm sóc thường quy: 75/160 (46,9%); nhóm tin nhắn: 110/160 (68,8%)
Hiệu chỉnh cụm (nhóm tin nhắn so với nhóm chăm sóc thường quy): OR = 2,493 (KTC 95% 1,576–3,944), p = 0,0003
Hiệu chỉnh cụm (nhóm tin nhắn − nhóm chăm sóc thường quy): RD = 0,2187 (KTC 95% 0,1109–0,3266), p = 0,0002
Các ước lượng thô và p dưới đây giả định quan sát độc lập (không tính cấu trúc cụm) — chỉ để đối chiếu.
Hiệu số nguy cơ thô — giả định quan sát ĐỘC LẬP (nhóm tin nhắn − nhóm thường quy): RD = 0,2188 (KTC 95% 0,1132–0,3243)
p = 0,0001 (kiểm định χ² có hiệu chỉnh liên tục Yates) — giả định quan sát ĐỘC LẬP""".splitlines()


def test_khoi_co_uoc_luong_cum_khong_in_so_gia_dinh_doc_lap():
    ra = "\n".join(BN._gon_so_sanh_tho(KHOI_CUM, True))
    assert ("Hiệu số nguy cơ, sai số chuẩn theo cụm (nhóm tin nhắn − nhóm chăm sóc thường quy): RD = 0,2187 (KTC 95% "
            "0,1109–0,3266), p = 0,0002") in ra
    assert "110/160 (68,8%)" in ra
    assert "độc lập" not in ra.lower() and "0,2188" not in ra and "OR = " not in ra
    # ước lượng chính không phải tỷ số nguy cơ ⇒ tỷ số chênh đã tính cụm ở lại
    assert "Tỷ số chênh, sai số chuẩn theo cụm (" in "\n".join(BN._gon_so_sanh_tho(KHOI_CUM, False))
    # không có ước lượng theo cụm thì không bỏ dòng nào
    con = [d for d in KHOI_CUM if not d.startswith("Hiệu chỉnh cụm")]
    assert BN._gon_so_sanh_tho(con, True) == con


def test_o_cho_thong_ke_vien_o_lai_du_noi_ve_quan_sat_doc_lap():
    o = "[CẦN THỐNG KÊ VIÊN — các ước lượng thô dưới đây GIẢ ĐỊNH QUAN SÁT ĐỘC LẬP — giữ làm phụ hay bỏ theo SAP]"
    assert o in BN._gon_so_sanh_tho([*KHOI_CUM, o], True)


def test_bang_pls_co_chu_giai_viet_tat_va_ten_rieng():
    dg = {"do_luong_ket_qua": [], "cau_truc": [], "htmt": [], "do_luong_cau_tao": []}
    ra = PLS.trinh_bay_ket_qua(dg, None, {}, [{"ma": "GT", "ten": "Giao tiếp"}, {"ma": "HL", "ten": "Hài lòng"}])
    van = "\n".join(ra)
    assert "Chữ viết tắt trong các bảng: GT: Giao tiếp; HL: Hài lòng; f²: cỡ ảnh hưởng của cấu trúc tiền tố." in van
    assert "*Hệ số đường dẫn của mô hình cấu trúc*" in ra
    assert "*Phần phương sai được giải thích (R²) của các cấu trúc nội sinh*" in ra


def test_so_tien_neu_don_vi_va_nam_gia(monkeypatch, tmp_path):
    kq = {"delta_c": 649953.0, "delta_e": 0.2, "icer": 3249763.0, "goc_phan_tu": "Đông Bắc (tốn hơn)"}
    cau = G7._cau_kinh_te_g6({"loai_dac_thu": "kinh_te", "dac_thu": kq})
    bang = G7._khoi_kinh_te_g6(kq, "t.json")
    dong = ["Dòng khác", cau, *bang]
    sap = {"Đơn vị tiền tệ và năm giá": "VND, giá năm 2026"}
    monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study: sap)
    ra = G7._ghi_tien_te_g7(dong, tmp_path, "S")
    assert "đi kèm thử nghiệm (số tiền tính bằng VND, giá năm 2026): chi phí gia tăng ΔC 649.953" in ra[1]
    ten = [d for d in ra if d.startswith("*Tham số đầu vào")]
    assert ten == ["*Tham số đầu vào và kết quả của phân tích chi phí–hiệu quả — giá trị, bất định và nguồn (số tiền "
                   "tính bằng VND, giá năm 2026)*  "]
    assert ra[0] == "Dòng khác" and dong[1] == cau
    monkeypatch.setattr(G7, "_dong_g6_da_kiem", lambda *a: cau)
    assert "số tiền tính bằng VND" in G7._tom_tat_kinh_te_g7(tmp_path, "S")[0]
    for chua in ({}, None, {"Đơn vị tiền tệ và năm giá": "[CẦN — đơn vị tiền tệ]"}):
        monkeypatch.setattr(G7, "_sap_muc_16_g7", lambda out_dir, study, _c=chua: _c)
        assert G7._ghi_tien_te_g7(dong, tmp_path, "S") == dong
