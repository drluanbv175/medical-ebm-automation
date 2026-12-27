"""Hồ sơ đề tài cho phép thử (23/12/2026).

Hồ sơ hai đề tài thật ở kho riêng tư (`tools/ho_so_rieng.py`), repo công khai và CI không có. Vì vậy:
  • phép thử HÀNH VI của công cụ dùng đề tài mẫu giả lập — chạy ở mọi máy;
  • phép thử chấm CHÍNH hồ sơ thật gọi `ho_so_that()` — chạy ở máy có hồ sơ và ở mỗi lần `ho_so_rieng.py chup`; máy
    không có thì bỏ qua với đúng một lý do. Chỉ phép thử có tên trong `CHI_CHAY_KHI_CO_HO_SO` được bỏ qua; phép thử
    khác mà gọi vào thì HỎNG, để không ai lặng lẽ biến một phép thử chung thành phép thử chỉ chạy ở một máy.
Hai đề tài mẫu, nguồn và cách sinh lại: `tests/fixtures/de_tai_mau/README.md`.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "exports"
MAU = "ZZCANARY-CAT-NGANG-MO-TA"
MAU_BANG_HOI = "ZZCANARY-BANG-HOI"
GOC_MAU = ROOT / "tests" / "fixtures" / "de_tai_mau"
THU_MUC_MAU = GOC_MAU / MAU
C1A = "hai-long-benh-nhan-C1a-BVQY175"
BTM = "btm-dtd2-ngoai-tru-BVQY175"
#: `ho_so_rieng.py chup` đặt biến này = 1: thiếu hồ sơ là HỎNG, không phải bỏ qua.
BIEN_DOI = "EBM_DOI_HO_SO_THAT"
LY_DO = "hồ sơ đề tài thật ở kho riêng — cây này không có"

#: Phép thử chấm chính hồ sơ thật («tệp::hàm»). `ho_so_rieng.py chup` chạy đúng danh sách này trước khi commit hồ sơ.
CHI_CHAY_KHI_CO_HO_SO = frozenset({
    "test_bo_bien_rieng_20260901.py::TestG1CoCli::test_c1a_in_trang_thai_da_luu",
    "test_bo_bien_rieng_20260901.py::TestC1aTronLane::test_forced_in_khop_sap_5",
    "test_bo_bien_rieng_20260901.py::TestC1aTronLane::test_script_thu_bac_mang_ten_that",
    "test_chuan_bao_cao_mo_rong_dieu_kien_20261213.py::test_van_ban_that_khong_kich_hoat",
    "test_de_tai_that_dong_bo_xuyen_cong_20261222.py::test_co_de_tai_that_de_cham",
    "test_de_tai_that_dong_bo_xuyen_cong_20261222.py::test_dac_ta_sap_bo_bien_va_ban_nop_dong_bo",
    "test_de_tai_that_dong_bo_xuyen_cong_20261222.py::test_moi_ban_ke_hoach_nop_deu_khai_dau_neo",
    "test_doi_chieu_nguon_g0_20261216.py::test_ban_luu_that_khi_co_du_lieu",
    "test_dong_bo_danh_sach_can_bo_20261201.py::test_de_cuong_that_btm_da_du_vai_khong_doi_danh_sach",
    "test_dong_bo_danh_sach_can_bo_20261201.py::test_de_cuong_that_c1a_du_13_vai_giu_chu_nhiem_va_lan_hai_khong_doi",
    "test_dq_so_sanh_ngay_t0_20261202.py::test_luat_that_btm_chan_ngay_trich_truoc_t0",
    "test_g2_ghep_he_thong_ngoai_20261013.py::test_ho_so_c1a_that_neu_du_viec_ghep_his",
    "test_g6_ordinal_20260901.py::TestArtifactHaiLopKhop::test_sap_that_c1a_kich_hoat_co",
    "test_g7_ordinal_hint_20260901.py::TestGoiYThuBac::test_sap_that_c1a_kich_hoat",
    "test_hop_dong_sap_20261123.py::test_hop_dong_that_btm_c1a_hop_le_va_c1a_ky_duoc",
    "test_k17_k18_chuan_mo_rong_ai_cong_bang_20261208.py::test_van_ban_that_khong_kich_hoat_duoi_moi_thiet_ke",
    "test_kiem_ban_thao_de_muc_cap_chuong_20261122.py::test_bai_bao_giao_thuc_c1a_that_doc_dung_cap_chuong",
    "test_kiem_cheo_phan_mem_de_cuong_20261202.py::test_du_lieu_that_hai_phep_do_xanh",
    "test_phan_tich_nhan_to_r_20261121.py::test_ho_so_that_c1a_sap_va_tu_dien",
    "test_placeholder_g2_20261004.py::test_c1a_that_khong_it_hon_bo_cu_va_o_sau_phe_duyet_duoc_tach",
    "test_placeholder_tieu_thu_20261004.py::test_dem_o_chua_dien_tren_c1a_that_khong_nho_hon",
    "test_sinh_bo_bien_xlsx_20261202.py::test_xlsx_bo_bien_that_khop_nguon_tung_o",
    "test_so_do_luong_tu_dong_20261222.py::test_ban_khai_hai_de_tai_that_khop_so_do_va_tu_dien",
    "test_strobe_epic_luat54_nd330_20261222.py::test_van_ban_that_btm_kich_hoat_c1a_khong",
})


def dang_chay() -> str:
    """«tệp::hàm» của phép thử đang chạy, bỏ tham số."""
    nut = os.environ.get("PYTEST_CURRENT_TEST", "").rsplit(" (", 1)[0].split("[", 1)[0]
    return nut.replace("\\", "/").rsplit("/", 1)[-1]


def ho_so_that(ma: str, *tep: str) -> Path:
    """Thư mục hồ sơ thật của đề tài `ma`, có đủ `tep`. Không có ⇒ bỏ qua có khai báo; tệp lẻ thiếu ⇒ hỏng."""
    assert dang_chay() in CHI_CHAY_KHI_CO_HO_SO, (
        f"{dang_chay()} đọc hồ sơ đề tài thật mà chưa khai trong tests/de_tai_mau.py::CHI_CHAY_KHI_CO_HO_SO")
    d = EXPORTS / ma
    if not (d / "study_meta.json").is_file():
        if os.environ.get(BIEN_DOI) == "1":
            pytest.fail(f"{ma}: {LY_DO}")
        pytest.skip(LY_DO)
    thieu = [x for x in tep if not (d / x).is_file()]
    assert not thieu, f"{ma}: hồ sơ có mà thiếu {thieu}"
    return d


def chep_mau(exports: Path, ma: str = MAU, mau_ten: str = "*") -> Path:
    """Chép đề tài mẫu vào `exports/<ma>/`; đổi mã trong tên tệp và nội dung khi `ma` khác mã mẫu."""
    dich = Path(exports) / ma
    if ma == MAU and mau_ten == "*":
        shutil.copytree(THU_MUC_MAU, dich)
        return dich
    dich.mkdir(parents=True, exist_ok=True)
    for p in sorted(THU_MUC_MAU.glob(mau_ten)):
        (dich / p.name.replace(MAU, ma)).write_bytes(p.read_bytes().replace(MAU.encode(), ma.encode()))
    return dich
