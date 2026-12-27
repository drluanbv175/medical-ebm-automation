# -*- coding: utf-8 -*-
"""Đọc vai của chữ chỉ giới tính trong câu (27/12/2026, `tools/doc_gioi_tinh.py`).

Câu của các danh sách dưới đây do bên phản biện đọc lập đặt ra khi rà PR SAGER 2016: bản dò chữ trước đó bỏ lọt «so
sánh giữa bệnh nhân nam và bệnh nhân nữ», còn «phân tầng ngẫu nhiên theo giới» thì kéo đề tài vào chuẩn. Mỗi phép thử
khoá một hành vi:

  · đề tài nêu phân tích, so sánh theo giới tính thì nhận ra; giới tính chỉ để hiệu chỉnh, ghép cặp, phân tầng lúc phân
    bổ, mô tả mẫu, đặt ngưỡng xét nghiệm, hoặc nằm trong tên riêng thì không;
  · lời nói KHÔNG làm không thành việc sẽ làm, còn «không thấy khác biệt giữa nam và nữ» là kết quả của việc đã làm;
  · che chữ không làm lệch vị trí, nên bằng chứng bộ chấm in ra vẫn đúng dòng, đúng câu;
  · phân nhóm hẹp hơn một giới tính («nam từ 65 tuổi», «bác sĩ nam») không được coi là nam hay nữ.

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import doc_gioi_tinh as DGT  # noqa: E402

BAT = [
    # phân nhóm định trước
    "Phân tích dưới nhóm theo giới tính (nam/nữ)", "Phân tích dưới nhóm: nam và nữ",
    "Phân tích phân nhóm định trước theo tuổi, giới tính và đái tháo đường",
    "Phân nhóm định trước: tuổi (< 60 và ≥ 60), giới, BMI", "Phân tích nhóm con: giới tính, tuổi",
    "Phân tích phân nhóm: đái tháo đường (có/không), giới tính (nam/nữ)",
    "Nhóm nhỏ tiền định: suy thận (có và không có), giới", "Nhóm nhỏ tiền định: Tuổi (<60, ≥60); Giới (nam/nữ)",
    "Nhóm nhỏ tiền định: Tuổi (<60, ≥60). Giới (nam/nữ)", "| Phân nhóm | Giới (nam/nữ) |",
    "Nhóm nhỏ tiền định: Giới (nam/nữ), chỉ mô tả, không so sánh",
    # theo giới tính
    "Phân tầng kết quả theo giới", "Tính tỷ lệ hiện mắc theo tuổi và giới",
    "Tỷ lệ hiện mắc được báo cáo theo nhóm tuổi và giới tính", "Tỷ lệ không tuân thủ điều trị theo giới tính",
    "Tỷ lệ dùng thuốc chống viêm không steroid theo giới và nhóm tuổi", "Kết quả theo tuổi và giới được mô tả",
    "Kết quả theo giới tính chỉ được mô tả, không so sánh", "Đặc điểm nền được so sánh theo giới",
    "Số ca đột quỵ theo từng giới",
    "eGFR trung bình theo giới tính được so sánh", "Theo giới tính, tỷ lệ đạt đích được trình bày",
    "Phân tích theo các yếu tố sau: tuổi, giới, học vấn", "Tính tỷ lệ hiện mắc theo: tuổi, giới",
    "Điểm tuân thủ theo giới và nhóm tuổi",
    # riêng cho từng giới
    "Kết quả được phân tích riêng ở nam và nữ", "Kết quả được trình bày riêng ở từng giới",
    "Hiệu quả can thiệp được ước lượng riêng cho từng giới tính", "Ước lượng tỷ lệ riêng cho nam, riêng cho nữ",
    "Phân tích được thực hiện tách biệt cho nam và nữ", "Mô hình hồi quy được chạy riêng cho nam và nữ",
    "Mô hình hồi quy được xây dựng riêng cho hai giới",
    "Hiệu quả được hiệu chỉnh tuổi, giới và trình bày riêng cho nam và nữ",
    "mô hình hiệu chỉnh theo tuổi và giới, hiệu quả ở nam và ở nữ được ước lượng riêng",
    "Tỷ số chênh hiệu chỉnh theo tuổi được trình bày riêng cho từng giới", "Tỷ lệ mắc ở nam và ở nữ",
    "Với bệnh nhân nam và bệnh nhân nữ, liều ở nam và nữ được tính riêng",
    # so sánh nam với nữ
    "Tỷ lệ tăng huyết áp ở nam và ở nữ được so sánh bằng kiểm định χ²",
    "So sánh tỷ lệ kiểm soát huyết áp ở nam với ở nữ",
    "So sánh nam với nữ về tỷ lệ kiểm soát huyết áp", "So sánh hai giới về mức độ tuân thủ",
    "So sánh tỷ lệ tuân thủ điều trị giữa bệnh nhân nam và bệnh nhân nữ",
    "So sánh tỷ lệ tuân thủ giữa nam giới và phụ nữ",
    "So sánh tỷ lệ tuân thủ giữa nhóm nam và nhóm nữ", "Xác định sự khác biệt về giới trong tuân thủ điều trị",
    "So sánh tỷ lệ mắc bệnh không lây nhiễm giữa nam và nữ", "So sánh hiệu quả của thuốc không kê đơn giữa nam và nữ",
    "Tỷ lệ chuẩn hoá theo tuổi được so sánh giữa nam và nữ", "Mô tả sự khác nhau về triệu chứng giữa hai giới",
    "Mô tả sự khác nhau về triệu chứng ở nam và nữ", "So sánh hiệu quả của hai thuốc ở nam so với nữ",
    "Huyết áp của nam và nữ được so sánh bằng kiểm định t", "So sánh nhóm nam với nhóm nữ về tỷ lệ mất theo dõi",
    "So sánh tỷ lệ mắc của nhóm thành thị và nhóm nông thôn theo giới",
    "Kết quả chính và số người rút lui được trình bày theo giới tính",
    "Tỷ lệ mất theo dõi ở nam và ở nữ được so sánh",
    "So sánh người không trả lời phiếu với người đã trả lời theo tuổi, giới, phân tích kết quả theo giới tính",
    # «đơn biến» không tự làm mất phân tích theo giới tính: chỉ chú thích hình của từng yếu tố là không tính
    "Phân tích đơn biến theo giới", "Phân tích đơn biến tỷ lệ đạt đích theo giới — Bảng 3",
    "Phân tích đơn biến cho thấy tỷ lệ đạt đích ở nam là 46,4%, ở nữ là 54,1% (p = 0,03)",
    "**Hình 4. Phân tích đơn biến: so sánh nam với nữ — Tỷ lệ đạt đích theo giới**",
    "Phân tích đơn biến: học vấn (OR thô). Tỷ lệ đạt đích theo giới — xem Bảng 3",
    # tương tác, vai trò của giới tính
    "Đánh giá ảnh hưởng của giới tính lên hiệu quả điều trị", "Kiểm định tương tác nhóm × giới",
    "Mô hình có số hạng tương tác giới × nhóm", "Sex differences in treatment response",
    # không gọi tên phép so sánh, nhưng số của từng giới có giá trị p
    "Không có khác biệt về tỷ lệ đạt đích giữa nam và nữ (p = 0,41)", "Không thấy khác biệt giữa nam và nữ",
    "Tỷ lệ kiểm soát ở nam là 46,4%, ở nữ là 54,1% (p = 0,03)",
    "Nữ có tỷ lệ kiểm soát cao hơn nam (54,1% so với 46,4%; p = 0,03)",
]
TAT = [
    # nói rõ là không làm
    "Phân nhóm định trước: tuổi (< 60 và ≥ 60). Không phân nhóm theo giới vì chỉ có 12 nữ",
    "Phân nhóm định trước: tuổi (< 60 và ≥ 60); không phân nhóm theo giới vì mẫu nữ ít",
    "Nhóm nhỏ tiền định: tuổi (dưới 60, từ 60), không phân nhóm theo giới tính", "Không so sánh giữa nam và nữ",
    "Đề tài không thực hiện phân tích phân nhóm theo giới tính vì cỡ mẫu nhỏ",
    "Nghiên cứu không đủ mẫu để so sánh giữa nam và nữ", "Không có phân tích riêng cho nam và nữ",
    "Phân tích theo giới tính không được thực hiện", "Phân nhóm theo tuổi, không theo giới", "Phân nhóm (nếu có): giới",
    "Phân tích theo giới tính: không thực hiện", "| Phân nhóm không làm | Giới (nam/nữ) |",
    "Phân tích theo giới tính: ………",                                                            # còn ô trống
    # hiệu chỉnh, ghép cặp, phân tầng lúc phân bổ, chuẩn hoá
    "Phân tích hồi quy đa biến hiệu chỉnh theo giới", "Phân tích hồi quy logistic có điều chỉnh theo tuổi, giới tính",
    "Kết quả phân tích theo đề cương, mô hình gồm nhóm, tuổi, giới",
    "Nhiễu tồn dư do tuổi, giới có thể ảnh hưởng tới ước lượng",
    "Sau khi hiệu chỉnh tuổi và giới, hiệu quả của tin nhắn vẫn có ý nghĩa thống kê",
    "Kết luận chính không đổi khi thêm giới vào mô hình", "Phân nhóm theo tuổi. Giới tính chỉ dùng để hiệu chỉnh",
    "Phân nhóm theo mức độ bệnh; giới và tuổi được đưa vào mô hình hiệu chỉnh",
    "Phân nhóm theo BMI: gầy, bình thường, thừa cân; ghép cặp theo tuổi, giới",
    "Phân tầng ngẫu nhiên theo giới và trung tâm", "Ngẫu nhiên hoá phân tầng theo trung tâm và giới tính",
    "Chọn mẫu phân tầng theo giới", "Tỷ số nguy cơ được ước lượng bằng mô hình phân tầng theo giới và trung tâm",
    "Tuổi chuẩn hoá: tỷ lệ được chuẩn hoá theo giới và tuổi",
    # biến của mô hình kê sau căn cứ chọn biến: «theo» dẫn tới căn cứ, không dẫn tới giới
    "Phân tích đa biến: theo đúng bài gốc (PMID 36972254): tuổi, giới, học vấn",
    "Phân tích đa biến theo kinh nghiệm lâm sàng: tuổi, giới, học vấn",
    "Hồi quy logistic đa biến theo bài gốc, tuổi, giới, học vấn",
    # chú thích hình của một yếu tố trong loạt phân tích đơn biến
    "**Hình 3. Mục tiêu 2 — phân tích đơn biến: giới nam (OR thô) — Tỷ lệ xét nghiệm dương tính theo giới**",
    "**Hình 4. Phân tích đơn biến — giới tính — Tỷ lệ đạt đích theo giới tính**",
    # đặc điểm nền, cơ cấu mẫu, quần thể
    "Hai nhóm được so sánh về tuổi, giới, BMI ở Bảng 1", "So sánh đặc điểm nền giữa hai nhóm: tuổi, giới, BMI",
    "Hai nhóm tương đồng về phân bố theo giới", "Phân nhóm bệnh theo giai đoạn; tuổi, giới, BMI là đặc điểm nền",
    "Nhóm nhỏ tiền định: không có; giới chỉ mô tả ở Bảng 1",
    "Phân bố nhóm tuổi theo giới tính được trình bày ở Bảng 1", "Đặc điểm theo nhóm giới",
    "Không có khác biệt giữa hai nhóm về tuổi và giới tính (p > 0,05)",
    "So sánh giới tính giữa hai nhóm bằng kiểm định χ²",
    "Tỷ lệ nam là 55,0% ở nhóm can thiệp và 52,1% ở nhóm chứng, nữ là 45,0% và 47,9% (p = 0,71)",
    "So sánh hiệu quả của hai thuốc ở nam và nữ", "So sánh hiệu quả của hai thuốc ở nam và nữ từ 18 tuổi",
    # sai lệch chọn mẫu: người không đồng ý, mất theo dõi so với người đã tham gia; mẫu so với quần thể
    "So sánh người không đồng ý phỏng vấn với người đã phỏng vấn theo tuổi, giới, nghề nghiệp",
    "So sánh người đã phỏng vấn với người không đồng ý phỏng vấn theo tuổi, giới",
    "Người mất theo dõi được so sánh với người hoàn thành theo tuổi, giới",
    "Người bị loại được so sánh với người được phân tích theo tuổi, giới",
    "So sánh mẫu với quần thể đích theo tuổi, giới",
    # dòng người tham gia: đếm người rút lui, từ chối theo giới tính chưa phải phân tích
    "Số người rút lui được báo cáo theo nhóm và theo giới tính", "So sánh tỷ lệ bỏ cuộc theo giới tính",
    "Số người không trả lời phiếu được ghi theo giới và nghề nghiệp",
    "Trong 200 người, có 120 nam (60,0%) và 80 nữ (40,0%), tuổi trung bình 60 (95% CI 58–62)",
    # ngưỡng, công thức, tên riêng, chữ khác nghĩa
    "So sánh giá trị creatinin với khoảng tham chiếu theo giới", "Phân tích eGFR tính theo giới, tuổi và creatinin",
    "eGFR được tính theo công thức CKD-EPI 2021 từ creatinin, tuổi và giới tính", "Vòng eo ≥ 90 cm ở nam, ≥ 80 cm ở nữ",
    "Thiếu máu là hemoglobin dưới 13 g/dL ở nam và dưới 12 g/dL ở nữ", "Phân tích gộp theo giới hạn tin cậy",
    "Phân tích theo ý định điều trị ở cả hai giới",
    "Trong một nghiên cứu trước, tỷ lệ kiểm soát ở nam là 46,4%, ở nữ là 54,1% (p = 0,03) [5]",
    "Khu vực phía Nam và phía Bắc được so sánh; nữ hộ sinh ghi phiếu",
    "So sánh giữa các bệnh viện phía Nam và phía Bắc",
    "Tương tác thuốc được tra ở cả nam và nữ", "Kết quả được trình bày theo giới tính của bác sĩ điều trị",
]


def _cau(c: str) -> str:
    return c if c.startswith("|") else f"{c}."


@pytest.mark.parametrize("cau, co", [(c, True) for c in BAT] + [(c, False) for c in TAT])
def test_cau_nao_neu_phan_tich_theo_gioi(cau, co):
    assert DGT.phan_tich_theo_gioi(_cau(cau)) is co, DGT.che_phu_dinh(cau)


def test_che_chu_khong_lam_lech_vi_tri():
    van = "\n".join(map(_cau, BAT + TAT))
    for ten, che in DGT.CHE.items():
        ra = che(van)
        assert len(ra) == len(van) and ra.count("\n") == van.count("\n"), ten
        assert all(a == b or b == "·" for a, b in zip(van, ra)), f"{ten}: chỉ được thay bằng dấu che"


@pytest.mark.parametrize("cau, con", [
    ("Người bệnh sống ở phía Nam, Quảng Nam, Nam Định và Đông Nam Á", ""), ("BS. Nam và nữ hộ sinh thu thập", ""),
    ("Bệnh viện Phụ nữ, Hội Liên hiệp Phụ nữ, nam khoa", ""), ("Người phỏng vấn gồm cả nam và nữ", ""),
    ("Giới tính của người thu thập số liệu được ghi cho mỗi ca trực", ""),
    ("Người bỏ cuộc được thay bằng người cùng giới", ""),
    ("| Nhóm Nam | 12 |", "Nam"), ("Giới Nam chiếm đa số", "Giới Nam"), ("Nữ sinh viên và nam sinh viên", "Nữ nam"),
    ("bệnh nhân nam ở Hà Nam", "nam"),
])
def test_ten_rieng_va_nguoi_khong_tham_gia_bi_che(cau, con):
    ra = DGT.che_ten_rieng(cau)
    assert " ".join(m[0] for m in DGT._CHU.finditer(ra)) == con, ra


@pytest.mark.parametrize("cau, con", [(c, "") for c in (
    "Hiệp biến định trước gồm tuổi, giới", "Các yếu tố gây nhiễu tiềm tàng: tuổi, giới, hút thuốc",
    "Mô hình gồm nhóm can thiệp, tuổi, giới", "Kết luận không đổi khi đưa tuổi và giới vào cùng mô hình",
    "Kết luận không đổi khi loại giới khỏi mô hình", "Phân tích độ nhạy bỏ biến giới",
    "Ghép cặp 1:1 theo tuổi và giới", "Mẫu được phân tầng theo giới",
    "Thiếu máu: Hb dưới 13 g/dL ở nam và dưới 12 g/dL ở nữ", "Béo bụng: nam ≥ 90 cm, nữ ≥ 80 cm",
    "Khoảng tham chiếu theo giới", "eGFR tính theo tuổi và giới", "Phân bố theo tuổi và giới",
    "Mô tả đặc điểm người bệnh theo tuổi và giới", "Số người bệnh theo giới được ghi ở Bảng 1",
    "Tỷ lệ nữ là 57%, tỷ số nam/nữ là 0,75", "Nam chiếm 53,7%, nữ chiếm 46,3%", "120 nam (60,0%) và 80 nữ (40,0%)",
    "Đặc điểm nền gồm tuổi, giới, BMI", "Hai nhóm tương đồng về tuổi và giới", "So sánh tuổi và giới giữa hai nhóm",
    "Nghiên cứu tuyển nam và nữ từ 18 tuổi", "Giới, tuổi và BMI là đặc điểm nền", "![Hình 1. Kết quả theo giới](a.png)",
)] + [
    ("Hiệu chỉnh tác động theo giới", "giới"), ("Không hiệu chỉnh đa so sánh cho phân tích theo giới", "giới"),
    ("Ngẫu nhiên hai nhóm; kết quả phân tầng theo giới", "giới"), ("Tỷ lệ nữ đạt đích là 54,1%", "nữ"),
    ("Có 51 nam (46,8%) và 59 nữ (54,1%) đạt đích", "nam nữ"), ("eGFR của nam cao hơn của nữ", "nam nữ"),  # kết quả
    ("So sánh hiệu quả giữa nam và nữ trong hai nhóm", "nam nữ"), ("Tỷ lệ đạt đích là 12/40 ở nam", "nam"),
    ("Kết quả theo tuổi và giới được đưa vào Bảng 3", "giới"), ("Tỷ lệ dưới 140 mmHg ở nam là 46,4%", "nam"),
])
def test_vai_khac_bi_che_con_vai_phan_tich_thi_giu(cau, con):
    ra = DGT.che_vai_khac(cau)
    assert " ".join(m[0] for m in DGT._CHU.finditer(ra)) == con, ra


@pytest.mark.parametrize("cau, con", [
    ("Không trình bày riêng cho nam và cho nữ", ""), ("Phân nhóm theo tuổi, không theo giới tính", ""),
    ("Báo cáo dù có hay không khác biệt giữa nam và nữ", "nam nữ"),
    ("Không có khác biệt giữa nam và nữ (p = 0,41)", "nam nữ"), ("Chưa thấy khác biệt giữa nam và nữ", "nam nữ"),
    ("Không có phân tích phân nhóm, kết quả theo giới tính ở Bảng 3", "giới tính"),
    ("Tỷ lệ không tuân thủ theo giới tính", "giới tính"),
    ("Không thấy giới tính làm thay đổi hiệu quả", "giới tính"),
    ("Hiệu quả không phụ thuộc giới tính (p = 0,41)", "giới tính"),
])
def test_loi_noi_khong_lam_khac_voi_khong_thay_khac_biet(cau, con):
    ra = DGT.che_phu_dinh(cau)
    assert " ".join(m[0] for m in DGT._CHU.finditer(ra)) == con, ra


def test_vai_chi_phu_toi_het_danh_sach_cua_no():
    cau = "Mô hình hiệu chỉnh theo tuổi và giới, hiệu quả ở nam và ở nữ được ước lượng riêng"
    ra = DGT.che_vai_khac(cau)
    assert "giới" not in ra and "ở nam và ở nữ" in ra
    assert DGT.che_vai_khac("Biến nền: tuổi. Kết quả theo giới tính").endswith("theo giới tính")


@pytest.mark.parametrize("dong, ve", [
    ("- **Nhóm nhỏ tiền định:** Giới (nam/nữ)", ["Giới (nam/nữ)"]),
    ("- **Nhóm nhỏ tiền định:** Giới — phân tích xác nhận; tuổi — thăm dò", ["Giới — phân tích xác nhận"]),
    ("- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60). Giới (nam/nữ).", ["Giới (nam/nữ)."]),
    ("Phân nhóm theo giới tính: nam và nữ", ["nam và nữ"]),
    ("Nhóm nhỏ tiền định gồm nam và nữ, tuổi trên 60", ["Nhóm nhỏ tiền định gồm nam và nữ, tuổi trên 60"]),
    ("- **Subgroup:** giới (nam/nữ)", ["giới (nam/nữ)"]), ("| Phân nhóm | Giới (nam/nữ) |", ["Giới (nam/nữ) "]),
    ("- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60); không phân nhóm theo giới tính vì chỉ có khoảng 30 nữ", []),
    ("- **Nhóm nhỏ tiền định:** Tuổi (<60, ≥60). Kết quả chính theo giới được mô tả", []),       # việc khác, câu khác
    ("- **Nhóm nhỏ tiền định:** Đái tháo đường (có/không), mô hình hiệu chỉnh tuổi và giới", []),
    ("- **Phân nhóm không làm:** giới, vì số nữ quá ít", []), ("- **Hiệp biến:** tuổi, giới", []),
    ("- **Nhóm nhỏ tiền định:** Chưa định trước phân nhóm theo giới", []),
    ("- **Nhóm nhỏ tiền định:** Giới tính của bác sĩ điều trị (nam/nữ)", []),
    ("- **Nhóm nhỏ tiền định:** Khu vực (phía Nam/phía Bắc), nữ hộ sinh có/không", []),
])
def test_ve_nao_dinh_truoc_phan_nhom_theo_gioi(dong, ve):
    assert DGT.ve_phan_nhom_gioi(dong) == ve


@pytest.mark.parametrize("ten, doc", [
    ("nam", ("nam", "")), ("Nữ giới", ("nữ", "")), ("Phụ nữ (n = 43)", ("nữ", "")), ("1 = Nam", ("nam", "")),
    ("người bệnh nam — nhập viện", ("nam", "nhập viện")), ("nữ: biến cố bất lợi", ("nữ", "biến cố bất lợi")),
    ("nam từ 65 tuổi", ("", "")), ("nữ sau mãn kinh", ("", "")), ("bác sĩ nam", ("", "")), ("nam và nữ", ("", "")),
    ("bệnh viện phía Nam", ("", "")), ("dưới 60 tuổi", ("", "")), (None, ("", "")),
])
def test_ten_phan_nhom_mot_gioi(ten, doc):
    assert DGT.doc_ten_nhom(ten) == doc
