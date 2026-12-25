"""Nhãn biến đứng giữa câu hạ chữ đầu, đứng đầu dòng hay đầu ô bảng thì giữ (25/12/2026).

Đọc bài giai thừa và bài sống còn như phản biện: «hiệu chỉnh theo các hiệp biến định trước Tuổi (năm), Giới», «yếu tố
kia và Huyết áp tâm thu…», chú thích hình «Tỷ lệ Kiểm soát huyết áp tháng 6 theo Nhóm phân bổ». Ba nơi chèn nhãn (bản
nháp G7, bản nộp, chú thích hình) nay dùng một luật."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_g7_auto as G7  # noqa: E402

NHAN = {
    "tuoi": {"nhan": "Tuổi (năm)"}, "gioi": {"nhan": "Giới", "ma": {"0": "Nam", "1": "Nữ"}},
    "ha_vao": {"nhan": "Huyết áp tâm thu lúc vào (mmHg)"}, "hba1c": {"nhan": "HbA1c (%)"},
    "nhom": {"nhan": "Nhóm phân bổ", "ma": {"0": "Chăm sóc thường quy", "1": "Tin nhắn"}},
    "dat_t6": {"nhan": "Kiểm soát huyết áp tháng 6"},
}


@pytest.mark.parametrize("truoc, nhan, dung", [
    ("hiệu chỉnh theo ", "Tuổi (năm)", "tuổi (năm)"),
    ("theo tuổi, ", "Giới", "giới"),
    ("tương tác ", "Tuổi (năm) × Giới", "tuổi (năm) × giới"),
    ("kết cục chính (", "Kiểm soát huyết áp", "kiểm soát huyết áp"),
    ("dữ liệu ở ", "HbA1c (%)", "HbA1c (%)"),                               # chữ viết tắt giữ nguyên
    ("các hiệp biến định trước: ", "Tuổi", "tuổi"), ("hiệu chỉnh cho: ", "Giới", "giới"),
    ("Kết cục chính: ", "Kiểm soát huyết áp", "Kiểm soát huyết áp"),
    ("| ", "Tuổi (năm)", "Tuổi (năm)"), ("", "Tuổi (năm)", "Tuổi (năm)"),
    ("Đã phân tích. ", "Tuổi (năm)", "Tuổi (năm)"), ("«", "Tuổi (năm)", "Tuổi (năm)"),
])
def test_luat_ha_chu_dau_theo_vi_tri(truoc, nhan, dung):
    assert QD.nhan_giua_cau(nhan, truoc) == dung


@pytest.mark.parametrize("nhan", [
    "Morisky (điểm)", "Charlson", "Barthel", "Rankin sửa đổi", "Bristol", "Helicobacter pylori", "Doppler động mạch",
    "Cox có trọng số", "Poisson vững", "«Charlson»", "Việt Nam", "Hoa Kỳ", "Nhật Bản", "Hà Nội", "pH máu", "K+ máu"])
def test_ten_rieng_giua_cau_giu_chu_hoa(nhan):
    """Bản sửa sáng 25/12 hạ chữ đầu của mọi nhãn giữa câu, nên tên người, tên loài sẽ in «charlson», «helicobacter»."""
    assert QD.ha_chu_dau(nhan) == nhan and QD.nhan_giua_cau(nhan, "hiệu chỉnh theo ") == nhan


@pytest.mark.parametrize("nhan", [
    "Natri máu", "Kali máu", "Hemoglobin (g/dL)", "Cholesterol toàn phần", "Metformin", "Statin", "Empagliflozin",
    "Alen còn lại", "Vắc-xin cúm", "Logistic đa biến", "Bootstrap 1000 lần",  # từ mượn, tên chất
    "Odds dùng thuốc", "Hazard tỷ lệ", "Log-odds tuyến tính", "Palindrome không xác định được", "Lipoprotein(a)",
    # danh từ đứng trước tên riêng
    "Miền Bắc", "Người Kinh", "Thứ Hai", "Bệnh Parkinson", "Thang Morisky", "Điểm Apgar", "Nhóm A",
    # âm tiết nhiều nguyên âm
    "Khuỷu tay", "Nghiêng trái", "Xoáy", "Quyết định", "Giết mổ", "Ý định bỏ thuốc", "Ưu tiên",
    "Tuổi ≥ 18; Đái tháo đường típ 2"])
def test_danh_tu_chung_giua_cau_viet_thuong(nhan):
    assert QD.ha_chu_dau(nhan) == nhan[:1].lower() + nhan[1:]


def test_ho_so_hoi_dong_ha_chu_bang_ham_chung():
    """Hai bộ sinh hồ sơ Hội đồng từng tự hạ chữ cái đầu: «BVQY175 cấp» thành «bVQY175 cấp»."""
    for tep in ("ho_so_hdd_bvqy175.py", "ho_so_dtcs_bvqy175.py"):
        van = (ROOT / "tools" / tep).read_text(encoding="utf-8")
        assert "[0].lower() +" not in van and "QD.ha_chu_dau(" in van, tep


def test_ban_nhap_g7_ha_nhan_giua_cau_va_giu_o_dau_o_bang():
    ra = G7.gan_ten_bien(["Mô hình hiệu chỉnh theo `tuoi`, `gioi` và `ha_vao`.", "| `tuoi` | 1,03 |",
                          "`tuoi` là yếu tố tiên lượng."], NHAN)
    assert ra == ["Mô hình hiệu chỉnh theo tuổi (năm), giới và huyết áp tâm thu lúc vào (mmHg).",
                  "| Tuổi (năm) | 1,03 |", "Tuổi (năm) là yếu tố tiên lượng."]


@pytest.mark.parametrize("dong, dung", [
    ("Hiệu số hiệu chỉnh yếu tố kia và `ha_vao`: −3,1.",
     "Hiệu số hiệu chỉnh yếu tố kia và huyết áp tâm thu lúc vào (mmHg): −3,1."),
    # danh sách hiệp biến định trước: bỏ đơn vị như trước nay
    ("Mô hình Cox hiệu chỉnh theo các hiệp biến `tuoi`, `hba1c`; 300 biến cố.",
     "Mô hình Cox hiệu chỉnh theo các hiệp biến tuổi, HbA1c; 300 biến cố."),
    ("Mô hình gồm các biến định trước: tuoi (Tuổi), ha_vao (Huyết áp tâm thu), gioi (Giới).",
     "Mô hình gồm các biến định trước: tuổi, huyết áp tâm thu, giới."),
    ("Định nghĩa thay thế của kết cục chính dat_t6 giữ nguyên.",
     "Định nghĩa thay thế của kết cục chính kiểm soát huyết áp tháng 6 giữ nguyên."),
    ("| Nhóm phơi nhiễm `nhom` | 1,2 |", "| Nhóm phân bổ | 1,2 |"),
    ("Tỷ số tỷ suất của nhóm `nhom` là 0,9.", "Tỷ số tỷ suất của nhóm phân bổ là 0,9."),
])
def test_ban_nop_ha_nhan_giua_cau(dong, dung):
    assert BN._doi_khoi_ten_may(dong, NHAN, {}) == dung


def test_ghi_chu_bang_goi_ten_hang_trong_ngoac_kep():
    tt = {"primary_outcome": {"groups": ["1", "0"]}, "dac_ta_phan_tich": {"group": "nhom"}}
    dong = G7._ghi_chu_hang_nhom_g6(tt, {"results": [{"variable": "nhom"}]})[0]
    assert dong.startswith("*Hàng «`nhom`»: nhóm ")
    assert G7.gan_ten_bien([dong], NHAN)[0].startswith("*Hàng «Nhóm phân bổ»: nhóm ")
    mo_ta = G7._ghi_chu_bang_mo_hinh_g6([{"variable": "tuoi", "chi_mo_ta": "chỉ 3 cụm"}])[0]
    assert G7.gan_ten_bien([mo_ta], NHAN)[0].startswith("*Hàng «Tuổi (năm)»: chỉ mô tả, không diễn giải")


def test_chu_thich_hinh_ha_nhan_giua_cau(tmp_path, monkeypatch):
    pd = pytest.importorskip("pandas")
    pytest.importorskip("matplotlib")
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda d, study: NHAN)
    df = pd.DataFrame({"nhom": [0, 1] * 20, "dat_t6": [0, 1, 1, 1] * 10, "ha_vao": [130.0 + i for i in range(40)],
                       "gioi": [0, 0, 1, 1] * 10, "tuoi": [40.0 + i for i in range(40)]})
    pt = {"id": "P", "vai": "phu", "tham_so": {"outcome": "dat_t6", "group": "nhom", "outcome_type": "binary"}}
    ra = HG.hinh_cua_phan_tich("X", pt, tmp_path, lambda _s, cot, _l: df[list(cot)])
    assert [h["mo_ta"] for h in ra] == ["Tỷ lệ kiểm soát huyết áp tháng 6 theo nhóm phân bổ"]
    pt["tham_so"] = {"outcome": "ha_vao", "group": "nhom", "outcome_type": "continuous"}
    ra = HG.hinh_cua_phan_tich("X", pt, tmp_path, lambda _s, cot, _l: df[list(cot)])
    assert [h["mo_ta"] for h in ra] == ["Phân bố huyết áp tâm thu lúc vào (mmHg) theo nhóm phân bổ"]
