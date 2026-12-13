"""Bộ bóc số của đối chiếu biến (V5) không coi số mục «§3» và số đếm «3 tiêu chí» là ngưỡng — 12/12/2026.

Ca thật: BTM G3 v2 (CAPA-20261212-01). Bảng bộ biến máy soạn chép định nghĩa của `_bien-phai-sinh.csv`, trong đó có
«Bản công thức của trường calc bmi (bộ biến G3 §3)» và «đủ 3 tiêu chí nhận và không vướng 4 tiêu chí loại». Bộ đối chiếu
báo hai mục CAN_XEM ⇒ chốt DC-BIEN ⚪ ⇒ `so_khoa chup` từ chối khoá G3. «§3» là số mục, «3 tiêu chí» là số đếm.
Ngưỡng thật («≥ 2 tiêu chí», «≥ 60») vẫn phải có trong công thức. Dữ liệu giả, không PII.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import doi_chieu_bien_de_cuong as D  # noqa: E402

S = "DE-TAI-SO-MUC"
COT_TD = [
    "Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
    "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
    "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
]
COT_PS = [
    "ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o", "nguon",
    "cong_thuc", "lap_k", "nhan_gia_tri", "nguoi_duyet",
]
DE_CUONG = """# PHỤ LỤC E. BẢNG BIẾN SỐ VÀ MÃ HÓA

| Mã biến | Nội dung | Loại biến | Mã hóa / đơn vị | Nguồn |
|---|---|---|---|---|
| ID | Mã nghiên cứu | Danh định | Mã ngẫu nhiên | Phiếu |
| can_nang | Cân nặng | Định lượng | kg | Phiếu |
| chieu_cao | Chiều cao | Định lượng | cm | Phiếu |
| tc_a | Tiêu chí nhận A | Nhị phân | 1 = có; 0 = không | Phiếu |
| tc_b | Tiêu chí nhận B | Nhị phân | 1 = có; 0 = không | Phiếu |
| tc_c | Tiêu chí nhận C | Nhị phân | 1 = có; 0 = không | Phiếu |
| lt_a | Tiêu chí loại A | Nhị phân | 1 = có; 0 = không | Phiếu |
| lt_b | Tiêu chí loại B | Nhị phân | 1 = có; 0 = không | Phiếu |
| lt_c | Tiêu chí loại C | Nhị phân | 1 = có; 0 = không | Phiếu |
| lt_d | Tiêu chí loại D | Nhị phân | 1 = có; 0 = không | Phiếu |
| bmi | BMI | Định lượng (tính toán) | {bmi} | Tính toán |
| du_tc | Đủ tiêu chuẩn | Nhị phân (tính toán) | {du_tc} | Tính toán |
| nhieu_tc | Nhiều tiêu chí | Nhị phân (tính toán) | {nhieu_tc} | Tính toán |
"""
TRUONG = ["record_id", "can_nang", "chieu_cao", "tc_a", "tc_b", "tc_c", "lt_a", "lt_b", "lt_c", "lt_d"]
CT = {
    "bmi": "can_nang / ((chieu_cao / 100) * (chieu_cao / 100))",
    "du_tc": ("neu(trong(tc_a, [1]) and trong(tc_b, [1]) and trong(tc_c, [1]) and trong(lt_a, [0]) "
              "and trong(lt_b, [0]) and trong(lt_c, [0]) and trong(lt_d, [0]), 1, 0)"),
    "nhieu_tc": "neu((tc_a + tc_b + tc_c) >= 3, 1, 0)",
}
DN_DUNG = {
    "bmi": "Bản công thức của trường calc bmi (bộ biến G3 §3): cân nặng ÷ (chiều cao/100)²",
    "du_tc": "Bản công thức (bộ biến G3 §3): 1 khi đủ 3 tiêu chí nhận và không vướng 4 tiêu chí loại",
    "nhieu_tc": "1 khi có ≥ 3 tiêu chí nhận",
}


def _de_tai(tmp_path: Path, dinh_nghia: dict, cong_thuc: dict) -> Path:
    d = tmp_path / S
    d.mkdir()
    (d / f"DE_CUONG_NOP_HOI_DONG_{S}.md").write_text(DE_CUONG.format(**dinh_nghia), encoding="utf-8", newline="\n")
    for ten in ("_bo-bien-rieng.csv", f"G5_REDCap_dictionary_{S}.csv"):
        with open(d / ten, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(COT_TD)
            for t in TRUONG:
                w.writerow([t, "f", "", "text", t, "", "", "number" if t != "record_id" else "", "", "", "", ""])
    with open(d / "_bien-phai-sinh.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT_PS)
        for t, ct in cong_thuc.items():
            w.writerow([t, t, "", "", "", "", "", "", ct, "", "", ""])
    return d


def _xem(kq) -> dict:
    return {p.bien: p.chi_tiet for p in kq.phat_hien if p.muc == D.XEM and p.luat == "V5"}


@pytest.mark.parametrize(
    "chu, ky_vong",
    [
        ("Bản công thức của trường calc bmi (bộ biến G3 §3): cân nặng ÷ (chiều cao/100)²", [(100.0, False)]),
        ("theo § 4.2 của SAP", []),
        ("1 khi đủ 3 tiêu chí nhận và không vướng 4 tiêu chí loại", []),
        ("1 khi có ≥ 2 tiêu chí", [(2.0, True)]),
        ("1 khi có ≥2 tiêu chí", [(2.0, True)]),
        ("1 khi có > 12 tiêu chí", [(12.0, True)]),
        ("eGFR < 60 ở mục 4.3", [(60.0, True)]),
    ],
)
def test_so_trong_bo_so_muc_va_so_dem_tieu_chi(chu, ky_vong):
    assert D._so_trong(chu) == ky_vong


def test_dinh_nghia_co_so_muc_va_so_dem_khong_con_can_xem(tmp_path):
    d = _de_tai(tmp_path, DN_DUNG, CT)
    kq = D.doi_chieu(d, S)
    assert {"bmi", "du_tc", "nhieu_tc"} <= {x["bien"] for x in kq.dat_canh}  # đã đi tới luật V5
    xem = _xem(kq)
    assert "bmi" not in xem and "du_tc" not in xem and "nhieu_tc" not in xem, xem
    assert not [p for p in kq.phat_hien if p.muc == D.LECH], kq.phat_hien


def test_nguong_tieu_chi_van_phai_co_trong_cong_thuc(tmp_path):
    ct = dict(CT, nhieu_tc="neu((tc_a + tc_b + tc_c) >= 2, 1, 0)")
    kq = D.doi_chieu(_de_tai(tmp_path, DN_DUNG, ct), S)
    assert "3" in _xem(kq).get("nhieu_tc", ""), kq.phat_hien
