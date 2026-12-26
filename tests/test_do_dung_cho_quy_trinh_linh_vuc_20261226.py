"""Hai phép đo tìm sai chỗ nên báo thiếu điều đề cương đã viết (26/12/2026). Ngoại tuyến, chỉ dữ liệu giả.

  • TN-KQ-08 «khoá dữ liệu trước khi phân tích»: đề cương nêu hai việc đó thành hai bước liền nhau của một
    quy trình đánh số, còn máy chỉ tìm câu chữ ở phần quản trị dữ liệu ⇒ ⚪ dù đã nêu đủ.
  • MT-15 «kết cục phụ chưa có biến»: G1 viết «theo 6 lĩnh vực A-F», bộ biến số có đủ sáu biến điểm lĩnh vực A tới F
    ⇒ vẫn cảnh báo.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import tam_nguyen_tac_de_cuong as T  # noqa: E402

BUOC = """### Các bước làm (đề cương giả lập)

4. **Rà bảng nhập:** hai người đọc lại, ghi chỗ khác nhau.
5. **Khóa dữ liệu** khi hết chỗ khác nhau.
6. **Phân tích số liệu** đúng bản kế hoạch định trước.
"""


# ───────────────────────────────────────── TN-KQ-08: thứ tự bước
def test_buoc_khoa_dung_truoc_buoc_phan_tich_thi_co_bang_chung():
    trich = T._khoa_truoc_phan_tich_theo_buoc(BUOC)
    assert trich.startswith("5. Khóa dữ liệu") and "6. Phân tích số liệu" in trich


@pytest.mark.parametrize("van", [
    BUOC.replace("5. **Khóa dữ liệu** khi", "5. **Lưu dữ liệu** khi"),
    # phân tích đứng trước khoá
    "1. Phân tích số liệu\n2. Khóa cơ sở dữ liệu\n3. Phân tích số liệu bổ sung\n",
    # hai danh sách khác nhau không cộng lại thành một thứ tự
    "1. Thu phiếu\n2. Khóa cơ sở dữ liệu\n\n1. Phân tích số liệu\n",
    "1. Thu phiếu\n2. Khóa cơ sở dữ liệu\n\n## 2.7\n\n3. Phân tích số liệu\n",
    # «khoá dữ liệu» chỉ được nhắc ở thân câu của bước khác
    "1. Nhật ký chỉnh sửa sau khi khóa cơ sở dữ liệu\n2. Phân tích số liệu\n",
    "",
])
def test_khong_du_can_cu_thi_van_chua_do(van):
    assert T._khoa_truoc_phan_tich_theo_buoc(van) == ""


# ───────────────────────────────────────── MT-15: «theo 6 lĩnh vực A-F»
def _dong(chu: str, danh_tu: str = "lĩnh vực", vai: str = "mo_ta") -> list[dict]:
    return [{"bien": f"{c}_Mean", "kieu": "lien_tuc", "vai_tro": vai, "khai_niem": f"điểm {danh_tu} {c} — mô tả {c}"}
            for c in chu]


def _phu(ten: str, dong: list[dict]) -> dict:
    return MT.doi_chieu_ket_cuc_phu(dong, {"gate_params": {"G1": {"secondary_outcomes": [ten]}}})[0]


@pytest.mark.parametrize("ten, danh_tu", [
    ("Điểm kiến thức theo 6 lĩnh vực A-F (bộ câu hỏi giả lập)", "lĩnh vực"),
    ("Điểm theo 6 khía cạnh A–F", "khía cạnh"),
])
def test_ca_nhom_linh_vuc_co_du_bien_thi_ghep(ten, danh_tu):
    o = _phu(ten, _dong("ABCDEF", danh_tu))
    assert o["trang_thai"] == "co_bien"
    assert [b for b, _ in o["bien"]] == [f"{c}_Mean" for c in "ABCDEF"]


@pytest.mark.parametrize("ten, chu", [
    ("Điểm kiến thức theo 6 lĩnh vực A-F", "ABCDE"),      # thiếu một biến
    ("Điểm kiến thức theo 5 lĩnh vực A-F", "ABCDEF"),     # số nêu không bằng số chữ
])
def test_nhom_khong_du_thi_de_nguoi_doi_chieu(ten, chu):
    assert _phu(ten, _dong(chu))["trang_thai"] == "chua_co"


def test_bien_ket_cuc_chinh_khong_bi_dem_thanh_ket_cuc_phu():
    dong = _dong("ABCDE") + _dong("F", vai="ket_cuc_chinh")
    assert _phu("Điểm kiến thức theo 6 lĩnh vực A-F", dong)["trang_thai"] == "chua_co"


def test_chu_cai_phai_dung_rieng_khong_la_dau_cua_mot_tu():
    dong = _dong("ABCDE") + [{"bien": "x", "kieu": "lien_tuc", "vai_tro": "mo_ta", "khai_niem": "lĩnh vực Folic"}]
    assert _phu("Điểm kiến thức theo 6 lĩnh vực A-F", dong)["trang_thai"] == "chua_co"
