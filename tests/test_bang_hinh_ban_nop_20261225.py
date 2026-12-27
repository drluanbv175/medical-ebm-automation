# -*- coding: utf-8 -*-
"""Bảng và hình của bản gửi tạp chí: tên gọi, chỗ đặt, câu dẫn, cột trống (25/12/2026).

Đọc 59 bài giả lập như một phản biện: 519 bảng và 472 hình không câu nào trong bài nhắc tới; sơ đồ luồng đứng sau tất cả
các bảng; hình vẽ tỷ lệ thô mang tên «(RR hiệu chỉnh)»; 17 bài in cột p mà không nói dùng phép kiểm nào.

Dữ liệu tổng hợp, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
for _p in (str(REPO / "tools"), str(REPO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ban_nop_g7 as BN  # noqa: E402
import bang_hinh_ban_nop as BH  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402


# ═════════════════════════════════ 1. Tên hình ═════════════════════════════════
@pytest.mark.parametrize("ten, so_doan, ra", [
    # cụm đầu là tên phân tích của đặc tả: hình vẽ tỷ lệ thô không mang «RR hiệu chỉnh»
    ("Kiểm soát huyết áp: RR hiệu chỉnh theo tuổi — Tỷ lệ theo nhóm và khoảng tin cậy 95%", 1,
     "Tỷ lệ theo nhóm và khoảng tin cậy 95%"),
    ("Gãy xương hông: HR hiệu chỉnh — Kaplan–Meier (có bảng số người còn nguy cơ)", 1,
     "Đường Kaplan–Meier của gãy xương hông (có bảng số người còn nguy cơ)"),
    ("Gãy xương hông: HR hiệu chỉnh — Kaplan–Meier", 1, "Đường Kaplan–Meier của gãy xương hông theo nhóm"),
    ("Tái nhập viện: mô hình dự báo — Đường hiệu chuẩn", 1, "Đường hiệu chuẩn của tái nhập viện"),
    ("Tử vong: RR gộp — Bỏ từng nghiên cứu", 1, "Tử vong khi bỏ lần lượt từng nghiên cứu"),
    ("Tỷ lệ hài lòng + KTC 95% — Tỷ lệ các chỉ số", 1, "Tỷ lệ hài lòng và khoảng tin cậy 95%"),
    # không phải hình của phân tích chính: giữ tên, chỉ bỏ phần không thuộc tên hình
    ("Dòng thời gian của ca (CARE 2013 mục 7)", 0, "Dòng thời gian của ca"),
    ("Bland–Altman: hai người đo", 0, "Biểu đồ Bland–Altman: hai người đo"),
    ("Biểu đồ rừng; số liệu ở bảng kết quả.", 0, "Biểu đồ rừng"),
])
def test_ten_hinh_noi_noi_dung_khong_chep_ten_phan_tich(ten, so_doan, ra):
    assert BH.ten_hinh(ten, so_doan) == ra


def test_doi_ten_hinh_o_ca_dong_anh_va_dong_ten(tmp_path):
    (tmp_path / "G6_SAP_ket_qua.json").write_text(json.dumps({"phan_tich": [
        {"id": "MT1_chinh", "mo_ta": "Gãy xương hông: HR hiệu chỉnh"}]}), encoding="utf-8", newline="\n")
    van = ("![Hình 1. Gãy xương hông: HR hiệu chỉnh — Kaplan–Meier](hinh/g6-mt1-chinh-km.png)\n\n"
           "**Hình 1. Gãy xương hông: HR hiệu chỉnh — Kaplan–Meier**\n\n"
           "![Hình 2. Phụ — Kaplan–Meier](hinh/g6-kcp-1-km.png)")
    ra = BH.doi_ten_hinh(van, tmp_path)
    ten = "Đường Kaplan–Meier của gãy xương hông theo nhóm"
    assert f"![Hình 1. {ten}](hinh/g6-mt1-chinh-km.png)" in ra and f"**Hình 1. {ten}**" in ra
    assert "![Hình 2. Phụ — Kaplan–Meier](hinh/g6-kcp-1-km.png)" in ra, "hình của phân tích khác giữ tên"
    assert BH.doi_ten_hinh(van, tmp_path / "khong-co").count("HR hiệu chỉnh") == 2, "không có đặc tả thì không đoán"


# ═════════════════════════════════ 2. Chỗ đặt hình ═════════════════════════════════
KET_QUA = """## II. PHƯƠNG PHÁP

**Thiết kế nghiên cứu:**

*Sơ đồ thiết kế:* Mốc thời gian của từng cửa sổ.

## III. KẾT QUẢ

**Tuyển chọn người tham gia:**

Sàng lọc 300 người.

**Kết cục chính:**

*Bảng 2. Kết cục chính*

| Nhóm | Tỷ lệ |
|---|---|
| A | 61,5% |

**Kết cục phụ:**

Không có.

**Hình kết quả:**

![Hình 1. Sơ đồ luồng người tham gia](hinh/g6-so-do-luong.png)

**Hình 1. Sơ đồ luồng người tham gia**

![Hình 2. Tỷ lệ theo nhóm](hinh/g6-mt1-chinh-ty-le.png)

**Hình 2. Tỷ lệ theo nhóm**

![Hình 3. Cửa sổ thời gian](hinh/g6-so-do-thiet-ke.png)

**Hình 3. Cửa sổ thời gian**

![Hình 4. Phân bố tuổi](hinh/g6-mo-ta-tuoi.png)

**Hình 4. Phân bố tuổi**

---

## IV. BÀN LUẬN

Bàn."""


def _thu_tu(van: str, *chu: str) -> list:
    return [van.index(x) for x in chu]


def test_hinh_dung_canh_loi_noi_toi_no():
    ra = BH.dat_hinh(KET_QUA)
    vi = _thu_tu(ra, "*Sơ đồ thiết kế:*", "![Hình 3.", "## III. KẾT QUẢ", "Sàng lọc 300 người", "![Hình 1.",
                 "**Kết cục chính:**", "| A | 61,5% |", "![Hình 2.", "**Kết cục phụ:**", "**Hình kết quả:**",
                 "![Hình 4.", "## IV. BÀN LUẬN")
    assert vi == sorted(vi)
    assert ra.count("![Hình ") == ra.count("**Hình ") - 1 == 4, "mỗi hình đi cùng dòng tên của nó, không mất hình nào"
    assert "\n---\n" in ra[ra.index("![Hình 4."):], "đường kẻ cuối chương còn nguyên"


def test_khong_con_hinh_nao_thi_bo_khoi_hinh_rieng():
    chi_luong = re.sub(r"!\[Hình [234]\.[^!]*?\*\*Hình [234]\. [^*]*\*\*\n\n", "", KET_QUA)
    assert chi_luong.count("![Hình ") == 1
    ra = BH.dat_hinh(chi_luong)
    assert "**Hình kết quả:**" not in ra and ra.count("![Hình 1.") == 1


def test_khong_co_khoi_nhan_hinh_thi_hinh_o_nguyen_cho():
    khong_khoi = KET_QUA.replace("**Tuyển chọn người tham gia:**", "**Người tham gia:**")
    ra = BH.dat_hinh(khong_khoi)
    assert ra.index("**Hình kết quả:**") < ra.index("![Hình 1.")
    assert BH.dat_hinh("## I. ĐẶT VẤN ĐỀ\n\nChữ.") == "## I. ĐẶT VẤN ĐỀ\n\nChữ."


# ═════════════════════════════════ 3. Tên bảng, cột trống ═════════════════════════════════
@pytest.mark.parametrize("ten, cot_dau, ra", [
    ("Kết cục chính", "Nhóm", "Kết quả phân tích chính theo từng nhóm"),
    ("Kết cục chính", "Ước lượng", "Kết quả phân tích chính"),
    ("Nhóm nhỏ tiền định: nam", "", "Nhóm nhỏ nam: kết quả phân tích"),
    ("Gãy xương — Mô hình đa biến — hồi quy Cox — phân tích chính theo SAP", "",
     "Gãy xương: hồi quy Cox đa biến"),
    ("Bảng 2a. Tái khám — Kaplan–Meier", "", "Tái khám: ước lượng Kaplan–Meier theo nhóm"),
    ("Dòng thời gian (CARE 2013 mục 7)", "", "Dòng thời gian"),
])
def test_ten_bang_noi_noi_dung_roi_phuong_phap(ten, cot_dau, ra):
    assert BH.ten_bang(ten, cot_dau) == ra


def test_bo_cot_chi_toan_dau_gach():
    bang = ["| Biến | Tỷ lệ | p |", "|---|---|---|", "| Nam | 40% | — |", "| Nữ | 60% | — |"]
    assert BH.bo_cot_trong(bang) == ["| Biến | Tỷ lệ |", "|---|---|", "| Nam | 40% |", "| Nữ | 60% |"]
    co_so = [*bang[:3], "| Nữ | 60% | 0,04 |"]
    assert BH.bo_cot_trong(co_so) == co_so, "cột còn một số thì giữ"
    hai_cot = ["| Biến | p |", "|---|---|", "| Nam | — |"]
    assert BH.bo_cot_trong(hai_cot) == hai_cot, "không để bảng một cột"
    lech = ["| Biến | Tỷ lệ | p |", "|---|---|---|", "| Nam | — |"]
    assert BH.bo_cot_trong(lech) == lech, "hàng lệch số cột thì không đụng"


def test_bang_o_phuong_phap_mang_so_va_cac_bang_sau_danh_so_lai():
    van = ("## II. PHƯƠNG PHÁP\n\nLịch ở sơ đồ thiết kế dưới đây ghi từng bước.\n\n**Lịch chuyển cụm theo bước**\n\n"
           "| Cụm | Bước 1 |\n|---|---|\n| A | C |\n\n## III. KẾT QUẢ\n\nXem Bảng 1.\n\n*Bảng 1. Đặc điểm*\n\n"
           "| Biến | n |\n|---|---|\n| Tuổi | 5 |\n\n## PHỤ LỤC — BẢNG KIỂM\n\nBảng 1 của chuẩn.")
    ra = BH.so_bang_phuong_phap(van)
    assert "*Bảng 1. Lịch chuyển cụm theo bước*" in ra and "Lịch ở Bảng 1 ghi từng bước." in ra
    assert "Xem Bảng 2." in ra and "*Bảng 2. Đặc điểm*" in ra
    assert ra.endswith("Bảng 1 của chuẩn."), "phụ lục không đánh số lại"


# ═════════════════════════════════ 4. Câu dẫn ═════════════════════════════════
@pytest.mark.parametrize("chu, ra", [
    ("Xem Bảng 2 và Hình 1.", {"Bảng 2", "Hình 1"}),
    ("(Bảng S1 đến Bảng S3)", {"Bảng S1", "Bảng S2", "Bảng S3"}),
    ("Bảng 2–4", {"Bảng 2", "Bảng 3", "Bảng 4"}),
    ("Bảng 2, 4", {"Bảng 2", "Bảng 4"}),
])
def test_doc_loi_nhac_bang_hinh(chu, ra):
    assert BH.duoc_nhac(chu) == ra


def test_ten_bang_khong_phai_loi_nhac():
    assert BH.nhac_ngoai_ten("*Bảng 1. Đặc điểm*\n*Bảng 1: một dòng mỗi nghiên cứu*\n**Hình 2. X**") == set()
    assert BH.nhac_ngoai_ten("Biến kết cục không nằm trong Bảng 1.") == set()
    assert BH.nhac_ngoai_ten("Đặc điểm nền trình bày ở Bảng 1.") == {"Bảng 1"}
    # 26/12/2026: bảng, hình của tài liệu được dẫn không phải bảng của bài này; ba bài điểm xu hướng vì thế không nhắc
    # Bảng 1 của chính mình
    assert BH.nhac_ngoai_ten("giải tích 1,275; Bảng 1 của bài cho 1,214") == set()
    assert BH.nhac_ngoai_ten("còn dưới một nửa (Austin 2021 Hình 2)") == set()
    assert BH.nhac_ngoai_ten("từ năm 2021 trình bày ở Bảng 2") == {"Bảng 2"}


BAI = """## III. KẾT QUẢ

**Đặc điểm nền:**

Đặc điểm nền ở Bảng 1.

*Bảng 1. Đặc điểm nền người tham gia (N = 200)*

| Biến | A |
|---|---|
| Tuổi | 60 |

**Kết cục chính:**

*Bảng 2. Kết quả phân tích chính*

| Nhóm | Tỷ lệ |
|---|---|
| A | 61,5% |

*Bảng 3. Kiểm soát huyết áp: hồi quy logistic đa biến*

| Biến | OR |
|---|---|
| Nhóm | 1,8 |

![Hình 1. Sơ đồ luồng chọn người tham gia](a.png)

**Hình 1. Sơ đồ luồng chọn người tham gia**

---

## IV. BÀN LUẬN

Bàn.

## KẾT QUẢ BỔ SUNG

*Bảng S1. Nhóm nhỏ nam: kết quả phân tích*

| Biến | OR |
|---|---|
| Nhóm | 1,7 |

*Bảng S2. Nhóm nhỏ nữ: kết quả phân tích*

| Biến | OR |
|---|---|
| Nhóm | 1,9 |
"""


def test_bang_hinh_chua_duoc_nhac_thi_co_mot_cau_dan_ngay_truoc():
    ra = BH.cau_dan(BAI)
    assert "Kết quả phân tích chính trình bày ở Bảng 2.  \n\n*Bảng 2." in ra
    assert "Kết quả phân tích kiểm soát huyết áp trình bày ở Bảng 3.  \n\n*Bảng 3." in ra
    assert "Quá trình chọn người tham gia trình bày ở Hình 1.  \n\n![Hình 1." in ra
    assert ra.count("Bảng 1") == BAI.count("Bảng 1"), "bảng đã được nhắc thì không thêm câu"
    assert "Các bảng và hình khác ở phần Kết quả bổ sung (Bảng S1 và Bảng S2)." in ra
    assert ra.index("Các bảng và hình khác") < ra.index("## IV. BÀN LUẬN")
    assert BH.loi_bang_hinh(ra) == []
    assert BH.cau_dan(ra) == ra, "chạy lại không thêm câu lần hai"


def test_hai_mo_hinh_cua_cung_phan_tich_khong_dan_hai_cau_giong_nhau():
    dem, da = {"Gãy xương": 2}, set()
    mot = BH._cau_bang("4", "Gãy xương: hồi quy Cox đa biến", "", dem, da)
    hai = BH._cau_bang("5", "Gãy xương: hồi quy Cox đa biến, ca đầy đủ (không gán giá trị thiếu)", "", dem, da)
    ba = BH._cau_bang("6", "Gãy xương: hồi quy Cox sau gán đa trị", "", dem, da)
    assert mot == "Kết quả phân tích gãy xương trình bày ở Bảng 4."
    assert hai == "Phân tích ca đầy đủ với gãy xương trình bày ở Bảng 5."
    assert ba == "Kết quả sau gán đa trị với gãy xương trình bày ở Bảng 6."


def test_loi_chi_sang_bang_hinh_mang_dung_so():
    van = ("## III. KẾT QUẢ\n\nChi tiết xem bảng đặc điểm từng nghiên cứu.\n\n*Bảng 1. Đặc điểm các nghiên cứu được "
           "đưa vào*\n\n| Nghiên cứu | n |\n|---|---|\n| A | 5 |\n\nBiến kết cục không nằm trong bảng trên.\n\n"
           "Diễn tiến ở bảng dòng thời gian.\n")
    ra = BH.so_cho_loi_chi(van)
    assert "Chi tiết xem Bảng 1." in ra and "không nằm trong Bảng 1." in ra
    assert "Diễn tiến ở bảng dòng thời gian." in ra, "không có bảng nào mang tên ấy thì giữ nguyên chữ"


def test_tu_kiem_bao_bang_khong_duoc_nhac_va_bang_khong_ten():
    loi = BH.loi_bang_hinh(BAI + "\n| Cột | Số |\n|---|---|\n| x | 1 |\n")
    assert loi[0] == "bảng, hình chưa được nhắc trong bài: Bảng 2, Bảng 3, Hình 1, Bảng S1, Bảng S2"
    phu_luc = "Chữ.\n\n## PHỤ LỤC — BẢNG KIỂM\n\n| Mục | Nơi |\n|---|---|\n| 1 | Tóm tắt |\n"
    assert BH.loi_bang_hinh(phu_luc) == [], "bảng kiểm không phải bảng của bài"
    khong_ten = "## II. PHƯƠNG PHÁP\n\n| Bước | Việc |\n|---|---|\n| 1 | Hỏi |\n"
    assert BH.loi_bang_hinh(khong_ten) == ["bảng không có số và tên ở II. PHƯƠNG PHÁP"]


def test_hinh_cua_phan_bo_sung_danh_so_rieng():
    van = ("Xem Hình 2 và Hình 7.\n\n![Hình 2. A](a.png)\n\n**Hình 2. A**\n\n## KẾT QUẢ BỔ SUNG\n\n"
           "![Hình 7. B](b.png)\n\n**Hình 7. B**\n")
    ra = BN._danh_so_hinh(van)
    assert "Xem Hình 1 và Hình S1." in ra and "**Hình 1. A**" in ra and "**Hình S1. B**" in ra


# ═════════════════════════════════ 5. Cột p của Bảng 1 ═════════════════════════════════
def _hang(test, p=0.03, loai="binary", o="5 (10.0%)"):
    return {"variable": "x", "type": loai, "gia_tri": {"0": o, "1": o}, "p": p, "test": test}


NHIEU_MUC = "I: 5(20%); II: 10(40%); III: 10(40%)"


@pytest.mark.parametrize("hang, ra", [
    ([_hang("Chi-square")], "biến phân loại dùng kiểm định χ² có hiệu chỉnh liên tục Yates"),
    ([_hang("Chi-square", loai="categorical", o=NHIEU_MUC)], "biến phân loại dùng kiểm định χ²"),
    ([_hang("Chi-square", loai="categorical", o="A: 5(20%); B: 20(80%)")],
     "biến phân loại dùng kiểm định χ² có hiệu chỉnh liên tục Yates"),
    ([_hang("Chi-square"), _hang("Chi-square", loai="categorical", o=NHIEU_MUC), _hang("Fisher exact")],
     "biến phân loại dùng kiểm định χ² (hiệu chỉnh liên tục Yates ở biến hai mức), phép kiểm chính xác Fisher khi biến "
     "hai mức có ô dưới 5 người"),
    ([_hang("Fisher exact")], "biến phân loại dùng phép kiểm chính xác Fisher"),
    ([_hang("Welch's t-test", loai="continuous")], "biến định lượng dùng kiểm định t Welch"),
    ([_hang("Mann-Whitney", loai="continuous"), _hang("Fisher exact")],
     "biến phân loại dùng phép kiểm chính xác Fisher; biến định lượng dùng kiểm định Mann–Whitney"),
    ([_hang("Mann-Whitney", loai="continuous"), _hang("Welch's t-test", loai="continuous")],
     "biến định lượng dùng kiểm định t Welch khi cả hai nhóm gần phân bố chuẩn, kiểm định Mann–Whitney ở các biến còn "
     "lại"),
])
def test_duoi_bang_1_neu_dung_phep_kiem_da_chay(hang, ra):
    assert G7.cau_phep_kiem_bang1(hang) == f"*Giá trị p: {ra}; không hiệu chỉnh cho nhiều phép so sánh.*  "


def test_khong_kiem_dinh_thi_khong_co_cau_ve_gia_tri_p():
    khong = [_hang("không kiểm định (RCT — CONSORT 2025 mục 25)", p=None)]
    assert G7.cau_phep_kiem_bang1(khong) == G7.cau_phep_kiem_bang1(None) == ""
    assert "Giá trị p" not in G7.chu_giai_bang1_g6([], ["x"], hang=khong)
    assert "*Giá trị p: biến phân loại" in G7.chu_giai_bang1_g6([], ["x"], theo_benh=True, hang=[_hang("Chi-square")])


def test_bien_moi_nguoi_cung_mot_muc_khong_co_gia_tri_p():
    d = pd.DataFrame({"nhom": [0, 0, 0, 1, 1, 1], "gioi": [1] * 6, "hut": [0, 1, 0, 1, 1, 0]})
    mot = RSA._compare_categorical(d["gioi"], d["nhom"])
    assert mot["p"] is None and mot["test"] == RSA.KHONG_KIEM_DINH_MOT_MUC
    assert RSA._compare_categorical(d["hut"], d["nhom"])["p"] is not None


def _bang_p(*o):
    return ["| Biến | Nhóm A (N=5) | Nhóm B (N=5) | p / kiểm định |", "|---|---|---|---|",
            *(f"| Hàng {i} | 1 | 2 | {x} |" for i, x in enumerate(o)), "", "*Số ở mỗi hàng: …*"]


def test_cot_p_mang_ten_p_va_hang_khong_kiem_la_dau_gach():
    ra = BN._gon_cot_kiem_dinh(_bang_p("0.0227", "< 0.001"))
    assert ra[0] == "| Biến | Nhóm A (N=5) | Nhóm B (N=5) | p |" and ra[2].endswith("| 0.0227 |")
    assert "«—»" not in "\n".join(ra)
    bang = _bang_p("0,02", "không kiểm định (biến chỉ ghi nhận ở một nhóm)")
    bang[3] = bang[3].replace("| 2 |", "| N/A (0 quan sát) |")
    ra = BN._gon_cot_kiem_dinh(bang)
    assert ra[3] == "| Hàng 1 | 1 | — | — |"
    assert ra[4:6] == ["", "*«—»: biến chỉ ghi nhận ở một nhóm, không kiểm định.*  "]
    la = _bang_p("0,02", "[CẦN THỐNG KÊ VIÊN]")
    assert BN._gon_cot_kiem_dinh(la) == la, "ô lạ thì giữ nguyên bảng"


# ═════════════════════════════════ 6. Chữ của phần Phương pháp và khối tác giả ═════════════════════════════════
def test_bang_nguon_sai_lech_thanh_van_xuoi():
    van = ("| Nguồn sai lệch | Biện pháp kiểm soát | Chiều tác động có thể có |\n|---|---|---|\n"
           "| Sai lệch chọn: người bỏ khám | gọi nhắc ba lần. | làm tăng tỷ lệ đạt |\n"
           "| Nhớ lại | hỏi 30 ngày gần nhất | về phía không khác biệt |\n\nĐoạn sau.")
    ra = BN._van_xuoi_phuong_phap(van)
    assert ra == ("*Sai lệch chọn (người bỏ khám):* Gọi nhắc ba lần. Làm tăng tỷ lệ đạt.  \n"
                  "*Nhớ lại:* Hỏi 30 ngày gần nhất. Về phía không khác biệt.  \n\nĐoạn sau.")
    thieu_cot = van.replace("| Nhớ lại | hỏi 30 ngày gần nhất | về phía không khác biệt |", "| Nhớ lại | hỏi |")
    assert BN._van_xuoi_phuong_phap(thieu_cot) == thieu_cot, "bảng lệch cột thì giữ nguyên, không rơi chữ"


def test_khoi_khong_ap_dung_bo_va_rct_giai_nghia_mot_lan():
    van = ("## TÓM TẮT\n\nThử nghiệm (RCT).\n\n## I. ĐẶT VẤN ĐỀ\n\nThử nghiệm ngẫu nhiên (RCT) trước đây.\n\n"
           "**Can thiệp:**\n*Mô tả can thiệp:*\n- Không áp dụng — nghiên cứu quan sát.\n\n"
           "**Cỡ mẫu:**\nThử nghiệm (RCT) này cần 200 người.")
    ra = BN._van_xuoi_phuong_phap(van)
    assert "Không áp dụng" not in ra and "**Cỡ mẫu:**" in ra
    assert ra.count("(RCT)") == 2 and "Thử nghiệm này cần 200 người." in ra


def test_mot_don_vi_cong_tac_thi_khong_danh_so():
    mot = "## TÁC GIẢ\n\nNguyễn Văn A¹ · Trần Thị B¹\n¹Khoa Khám bệnh\n\n---\n\nm² và 10⁹/L."
    assert BN._mot_don_vi(mot) == "## TÁC GIẢ\n\nNguyễn Văn A · Trần Thị B\nKhoa Khám bệnh\n\n---\n\nm² và 10⁹/L."
    hai = mot.replace("¹Khoa Khám bệnh", "¹Khoa Khám bệnh\n²Khoa Dược")
    assert BN._mot_don_vi(hai) == hai


@pytest.mark.parametrize("vao, ra", [
    ("**Phân tích nhạy cảm:** ba phân tích.", "**Phân tích độ nhạy:** ba phân tích."),
    ("dữ liệu cá nhân nhạy cảm", "dữ liệu cá nhân nhạy cảm"),
    ("*Bảng nguy cơ sai lệch của các nghiên cứu gốc (PRISMA 2020):* có.",
     "*Báo cáo nguy cơ sai lệch của các nghiên cứu gốc (PRISMA 2020):* có."),
    ("theo TT43/2024/TT-BYT", "theo Thông tư 43/2024/TT-BYT"),
    ("Tỷ lệ «Đạt đích: Có»: 61/100 = 61,0% (KTC 95% 51,2–70,0; Wilson score)",
     "Đạt đích: 61/100 (61,0%; KTC 95% 51,2–70,0, phương pháp Wilson)"),
    ("nghiên cứu thử nghiệm ngẫu nhiên đối chứng", "thử nghiệm ngẫu nhiên có đối chứng"),
])
def test_chu_cua_de_cuong_thanh_chu_cua_bai(vao, ra):
    assert BN._chuan_thuat_ngu(vao, "rct").strip() == ra


# ═════════════════════════════════ 7. Nơi báo cáo trong bảng kiểm ═════════════════════════════════
def test_noi_bao_cao_uu_tien_chuong_ma_chuan_xep_muc_do():
    """STROBE 12e hỏi phương pháp phân tích độ nhạy; phần Kết quả cũng nói tới độ nhạy và đứng sau."""
    md = ("## II. PHƯƠNG PHÁP\n\n**Phân tích thống kê:**\n\nPhân tích độ nhạy định trước: loại người bỏ thuốc.\n\n"
          "## III. KẾT QUẢ\n\n**Phân tích độ nhạy:**\n\nPhân tích độ nhạy cho OR = 1,7 (KTC 95% 1,1–2,6).\n")
    muc = next(m for m in TB.danh_sach_muc_ban_thao("STROBE 2007", "cohort", None) if m.ma == "12e")
    assert muc.phan[0] == "phuong_phap"
    assert TB.noi_bao_cao(TB.tach_ban_thao(md), muc).startswith("Phương pháp (Phân tích thống kê)")
    # đoạn ở Phương pháp có tên không nói gì về mục, đoạn ở Kết quả lại trùng tên: chương của mục vẫn quyết định
    khac = md.replace("**Phân tích thống kê:**", "**Kế hoạch:**")
    assert TB.noi_bao_cao(TB.tach_ban_thao(khac), muc).startswith("Phương pháp (Kế hoạch)")


# ═════════════════════════════════ 8. Hình và số giữa phần chính với phần bổ sung ═════════════════════════════════
def _hinh(so, ten):
    return [f"![Hình {so}. {ten}](hinh/g6-{so}.png)", "", f"**Hình {so}. {ten}**", ""]


def test_so_do_thiet_ke_khong_chiem_cho_hinh_cua_phan_tich_chinh():
    con_lai = [*_hinh(3, "Kaplan–Meier"), *_hinh(4, "Biểu đồ rừng")]
    chinh, phu = BN._rut_ket_qua(["**Hình kết quả:**", "", *_hinh(1, "Sơ đồ luồng"), *_hinh(2, "Sơ đồ thiết kế"),
                                  *con_lai], [])
    assert [x for x in range(1, 5) if any(f"![Hình {x}." in d for d in chinh)] == [1, 2, 3]
    assert any("![Hình 4." in d for d in phu)
    chinh, phu = BN._rut_ket_qua(["**Hình kết quả:**", "", *_hinh(1, "Sơ đồ luồng"), *con_lai], [])
    assert [x for x in range(1, 5) if any(f"![Hình {x}." in d for d in chinh)] == [1, 3]


def test_tom_tat_lam_tron_nhu_phan_ket_qua():
    cau = "OR = 0,200 (KTC 95% 0,079–0,329)."
    ra = BN._tron_so(["## TÓM TẮT", "", cau, "", "## IV. BÀN LUẬN", "", cau])
    assert ra[2] == "OR = 0,20 (KTC 95% 0,08–0,33)." and ra[6] == cau, "Bàn luận còn trích số của bài khác nên giữ"


def test_nhan_khoi_dac_diem_khong_kem_so_bang_cua_khung():
    assert BN._lam_sach_dong("**Đặc điểm các nghiên cứu được đưa vào — Bảng 1:**", {}, {}) == \
        "**Đặc điểm các nghiên cứu được đưa vào:**"
