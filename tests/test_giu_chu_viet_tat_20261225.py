"""Hạ chữ in hoa nhấn mạnh mà không làm hỏng chữ viết tắt (25/12/2026).

Trước đó mỗi chỗ một luật: đề cương nộp hạ mọi từ có chữ ngoài ASCII («ĐMV» thành «đmv», «BVĐK» thành «bvđk»), bảng đầu
đề cương viết «mô hình fine–gray», «phân tích bằng iptw», cửa ra chung viết «ai không được liệt kê là tác giả», cả hai
bộ sinh đổi «HAI» (nhiễm khuẩn liên quan chăm sóc y tế) thành số hai và «bệnh viện TƯ» thành bệnh viện tư; công thức
kinh tế y tế «ICER = ΔC/ΔE» của đề cương thành «δc/δe».

Chiều ngược lại, hơn 50 chỗ tự viết hoa chữ đầu: đề cương có «Β SNP–huyết áp» (chữ Hy Lạp hoa), «EGFR (mL/phút)»."""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BTTK  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402


@pytest.mark.parametrize("vao, ra", [
    ("AI KHÔNG được liệt kê là tác giả.", "AI không được liệt kê là tác giả."),
    ("Kết quả KHÔNG AI ngoài thống kê viên được xem.", "Kết quả không ai ngoài thống kê viên được xem."),
    ("Người bệnh THA KHÔNG kiểm soát được mời.", "Người bệnh THA không kiểm soát được mời."),
    ("Tỷ lệ SSI KHÔNG giảm ở nhóm can thiệp.", "Tỷ lệ SSI không giảm ở nhóm can thiệp."),
    ("Tỷ lệ HAI KHÔNG giảm ở nhóm can thiệp.", "Tỷ lệ HAI không giảm ở nhóm can thiệp."),
    ("Nhóm ĐTĐ KHÔNG dùng insulin.", "Nhóm ĐTĐ không dùng insulin."),
    ("Bệnh viện TƯ KHÔNG tham gia.", "Bệnh viện TƯ không tham gia."),
    ("KHÔNG PII trong tệp của đề tài.", "Không PII trong tệp của đề tài."),
    ("Đề tài KHÔNG KHẢ THI ở phòng khám.", "Đề tài không khả thi ở phòng khám."),
    ("BS. TRẦN VĂN CAO (chủ nhiệm) đã ký.", "BS. TRẦN VĂN CAO (chủ nhiệm) đã ký."),
])
def test_cua_ra_chung_giu_chu_viet_tat(vao, ra):
    assert CTB.chuan_hoa_chu_vn(vao) == ra
    assert CTB.chuan_hoa_chu_vn(ra) == ra


@pytest.mark.parametrize("vao, ra", [
    ("tỷ lệ HAI và SSI ở khoa hồi sức", "tỷ lệ HAI và SSI ở khoa hồi sức"),
    ("nhiễm khuẩn bệnh viện (HAI), HAI đường tiết niệu", "nhiễm khuẩn bệnh viện (HAI), HAI đường tiết niệu"),
    ("cho HAI can thiệp, CẢ HAI loại, cả HAI nhóm", "cho hai can thiệp, cả hai loại, cả hai nhóm"),
    ("khoảng tin cậy HAI phía, so HAI TRUNG BÌNH", "khoảng tin cậy hai phía, so hai trung bình"),
    ("Bệnh viện TƯ Quân đội, lần THỨ TƯ", "Bệnh viện TƯ Quân đội, lần thứ tư"),
    ("BVĐK tỉnh, ĐMV hẹp, ĐLC 5,2, HĐĐĐ, KHÔNG dùng", "BVĐK tỉnh, ĐMV hẹp, ĐLC 5,2, HĐĐĐ, không dùng"),
    ("ICER = ΔC/ΔE; NMB = WTP × ΔE − ΔC", "ICER = ΔC/ΔE; NMB = WTP × ΔE − ΔC"),
])
def test_hai_bo_sinh_giu_chu_viet_tat(vao, ra):
    assert G7.ha_chu_nhan_manh_g7("Xét " + vao) == "Xét " + ra
    assert SDC._ha_hoa_nhan_manh(vao) == ra


@pytest.mark.parametrize("ma_chuoi, ma, cum", [
    ("cohort", "competing_risks", "mô hình Fine–Gray"),
    ("cross_sectional", "method_agreement", "Nghiên cứu cắt ngang đồng thuận hai phương pháp đo (Bland–Altman"),
    ("cross_sectional", "consensus_delphi", "theo kỹ thuật Delphi"),
    ("cross_sectional", "mendelian_randomization", "Ngẫu nhiên Mendel (Mendelian randomization)"),
])
def test_bang_dau_de_cuong_giu_ten_rieng_cua_thiet_ke(ma_chuoi, ma, cum):
    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma}}}}
    n = SimpleNamespace(meta=meta, thiet_ke=ma_chuoi, g1={}, g3={}, g3cp={}, td=SDC.TrichDan({}, []), s=lambda *a: "",
                        out=Path("."), study="X", ma_tran=[])
    hang = next(d for d in SDC.thong_tin_chung(n) if d.startswith("| Thiết kế |"))
    assert cum in hang


def test_tieu_de_ke_hoach_phan_tich_giu_chu_viet_tat():
    assert SDC.tieu_de_sap("### §4 PHÂN TÍCH CHÍNH THEO ITT (định trước)\n### §8 KHÔNG ÁP DỤNG\n") == {
        4: "Phân tích chính theo ITT", 8: ""}


@pytest.mark.parametrize("vao, ra", [
    ("β SNP–huyết áp tâm thu", "β SNP–huyết áp tâm thu"),
    ("χ² = 4,1", "χ² = 4,1"),
    ("µg/L", "µg/L"),
    ("eGFR (mL/phút/1,73 m²)", "eGFR (mL/phút/1,73 m²)"),
    ("pH máu", "pH máu"),
    ("hs-CRP (mg/L)", "hs-CRP (mg/L)"),
    ("f² 0,02 / 0,15 / 0,35", "f² 0,02 / 0,15 / 0,35"),
    ("n = 30 người", "n = 30 người"),
    ("tỷ lệ đạt", "Tỷ lệ đạt"),
    ("đau ngực", "Đau ngực"),
    ("ổn định", "Ổn định"),
    ("anti-HBs", "Anti-HBs"),
    ("non-HDL-C", "Non-HDL-C"),
])
def test_viet_hoa_chu_dau_khong_dung_ky_hieu(vao, ra):
    assert CTB.hoa_dau(vao) == ra
    assert KBB._hoa_dau(f"  {vao}") == ra
    assert SDC._cau(vao) == f"{ra}."


@pytest.mark.parametrize("tep", ["run_g7_auto", "ban_nop_g7", "khung_bieu_bang", "sinh_de_cuong_nop_hoi_dong"])
def test_bo_sinh_van_ban_khong_tu_viet_hoa_chu_dau(tep):
    """Bốn bộ sinh văn bản chỉ viết hoa chữ đầu qua `CTB.hoa_dau`; tự viết `x[:1].upper()` là lỗi cũ quay lại."""
    cay = ast.parse((Path(CTB.__file__).parent / f"{tep}.py").read_text(encoding="utf-8"))
    sai = [n.lineno for n in ast.walk(cay)
           if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("upper", "capitalize")
           and (n.func.attr == "capitalize" or (isinstance(n.func.value, ast.Subscript)
                                                and isinstance(n.func.value.slice, ast.Slice)))]
    assert not sai


def test_ban_nop_go_cau_doi_chieu_khi_so_co_dau_cham():
    dong = ("Cỡ mẫu là 314 người. Công thức của mã thiết kế chuỗi «rct» cho N tối thiểu 14.778 — chỉ để đối chiếu, "
            "không dùng cho thiết kế này. Dự kiến 10% mất theo dõi.")
    assert BN._lam_sach_dong(dong, {}, {}) == "Cỡ mẫu là 314 người. Dự kiến 10% mất theo dõi."
