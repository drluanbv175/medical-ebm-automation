"""K18 — mục «chỉ áp khi viết bài báo» có tiêu chí bản thảo; mục «chưa đo» cấp từng mục làm kịch bản trượt (06/12/2026).

Trước ngày này 35 mục bài báo của 9 chuẩn (STARD 1–2, TRIPOD+AI 1–2, COREQ 30–32, SRQR S1–S2, SQUIRE 2.0 14 mục,
CHEERS 1, 2, 25, CARE 1–3c, PRIOR 2, STROBE-MR 16b) không có tiêu chí K18 nên luôn «chưa đo»; `kiem_gia_lap_16` chỉ
trượt khi có mục «thiếu» hay CHUẨN chưa đo, nên các mục này lặng lẽ qua CI như đạt (phát hiện ở TREND 1, 20, 22 của
kịch bản trước–sau, PR #534). Tiêu chí viết theo nguyên văn bảng gốc (`chuan_bao_cao_items`, `chuan_bien_the_items`,
Bảng 3 «TRIPOD+AI for Abstracts» của Collins 2024 — PMC11019967)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_tron_vong as GL  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_gia_lap_16 as KGL  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

_DUOI = "## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\nSố liệu.\n\n## BÀN LUẬN\n\nBàn luận.\n\n## KẾT LUẬN\n\nKết luận.\n"


def _cham(md: str, chuan: str, ma: str, thiet_ke: str):
    """Chấm MỘT mục bản thảo (bỏ qua bước chọn chuẩn áp dụng) — bản thảo coi là đã có số liệu."""
    bt = TBT.tach_ban_thao(md, nghiem=True)
    muc = next(m for m in TBT.danh_sach_muc_ban_thao(chuan, thiet_ke) or [] if m.ma == ma)
    return K.cham_muc(muc, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=True)


def _doi(md: str, cu: str, moi: str) -> str:
    assert md.count(cu) == 1, cu
    return md.replace(cu, moi)


def _dat(md: str, chuan: str, cac_ma: list, thiet_ke: str) -> None:
    for ma in cac_ma:
        r = _cham(md, chuan, ma, thiet_ke)
        assert r.trang_thai == "dat", (chuan, ma, r.thieu, r.bang_chung)


def _thieu(md: str, chuan: str, ma: str, thiet_ke: str, ten: list, trang_thai: str = "thieu") -> None:
    r = _cham(md, chuan, ma, thiet_ke)
    assert r.trang_thai == trang_thai and r.thieu == ten, (chuan, ma, r.trang_thai, r.thieu)


# ═════════════════ (1) chốt tĩnh: không mục bài báo nào còn thiếu tiêu chí ═════════════════
def test_moi_muc_ban_thao_deu_co_yeu_to():
    """Mọi mục bản thảo của mọi chuẩn có tiêu chí × mọi thiết kế × biến thể có yếu tố để đo — mục «chỉ áp khi viết bài
    báo» không có tiêu chí `_GHI_DE` sẽ thành mục rỗng (luôn «chưa đo»)."""
    tks = ["rct", "cohort", "case_control", "cross_sectional", "diagnostic", "prediction", "qualitative",
           "systematic_review", "case_report", "economic", "quality_improvement", "mixed_methods",
           "mendelian_randomization", "umbrella_review", "scoping_review", "network_meta_analysis"]
    chuan = list(TC.BANG) + ["STROBE 2007", "RECORD 2015", "CROSS 2021", "Việt Nam", "CONSORT 2025", "PRISMA 2020"]
    rong = sorted({(c, m.ma) for tk in tks for c in chuan for bt in (None, "crossover", "stepped_wedge")
                   for m in TBT.danh_sach_muc_ban_thao(c, tk, bt) or [] if not m.yeu_to})
    assert rong == [], rong


# ═════════════════ (2) tiêu chí theo gạch đầu dòng bảng gốc, từng chuẩn ═════════════════
_STARD = ("# Độ chính xác chẩn đoán của xét nghiệm nhanh troponin ở người lớn đau ngực\n\n## TÓM TẮT\n\n"
          "**Thiết kế:** Nghiên cứu cắt ngang tiến cứu tại một bệnh viện.\n"
          "**Phương pháp:** 412 người lớn đau ngực được làm cả xét nghiệm nhanh lẫn tiêu chuẩn tham chiếu.\n"
          "**Kết quả:** Độ nhạy 91,2% (KTC 95% 85,0–95,1), độ đặc hiệu 88,0% (KTC 95% 84,1–91,2).\n"
          "**Kết luận:** Xét nghiệm nhanh đủ tin cậy để loại trừ tại phòng khám.\n\n" + _DUOI)


def test_stard_1_2():
    """STARD 1: tiêu đề/tóm tắt nêu nghiên cứu độ chính xác + ≥ 1 thước đo; STARD 2: tóm tắt có cấu trúc kèm ước lượng
    có số."""
    _dat(_STARD, "STARD 2015", ["1", "2"], "diagnostic")
    _thieu(_doi(_STARD, "# Độ chính xác chẩn đoán của xét nghiệm", "# Xét nghiệm"), "STARD 2015", "1", "diagnostic",
           ["nêu là nghiên cứu độ chính xác chẩn đoán"])
    md = _doi(_STARD, "Độ nhạy 91,2% (KTC 95% 85,0–95,1), độ đặc hiệu 88,0% (KTC 95% 84,1–91,2)",
              "xét nghiệm phân loại đúng phần lớn người bệnh")
    _thieu(md, "STARD 2015", "1", "diagnostic", ["ít nhất một thước đo độ chính xác"])
    _thieu(md, "STARD 2015", "2", "diagnostic", ["ước lượng độ chính xác có số"])
    _thieu(_doi(_STARD, "**Kết luận:** ", ""), "STARD 2015", "2", "diagnostic", ["phần kết luận"])


_TRIPOD = ("# Xây dựng và kiểm định mô hình dự báo nguy cơ tái nhập viện 30 ngày ở bệnh nhân suy tim\n\n## TÓM TẮT\n\n"
           "**Bối cảnh:** Tái nhập viện sau suy tim thường gặp và tốn kém.\n"
           "**Mục tiêu:** Xây dựng và kiểm định nội mô hình dự báo tái nhập viện 30 ngày.\n"
           "**Phương pháp:** Dữ liệu từ sổ đăng ký suy tim của một bệnh viện tỉnh 2020–2024; tiêu chuẩn chọn: người "
           "lớn nhập viện vì suy tim. Kết cục là tái nhập viện trong 30 ngày. Mô hình hồi quy logistic có phạt LASSO, "
           "kiểm định nội bằng bootstrap 500 lần. Hiệu năng đánh giá bằng phân biệt (chỉ số C) và hiệu chuẩn.\n"
           "**Kết quả:** 1.204 bệnh nhân, 187 (15,5%) tái nhập viện. Mô hình cuối gồm 6 yếu tố dự báo. Chỉ số C "
           "0,74 (KTC 95% 0,70–0,78); độ dốc hiệu chuẩn 0,96.\n"
           "**Kết luận:** Mô hình có khả năng phân biệt khá, cần kiểm định ngoài.\n"
           "**Đăng ký:** Đề cương lưu tại kho lưu trữ OSF.\n\n" + _DUOI)


def test_tripod_ai_1_2():
    """TRIPOD+AI 1: tiêu đề nêu xây dựng/đánh giá mô hình dự báo, quần thể, kết cục; mục 2 theo Bảng 3 «for Abstracts»
    T2–T13 — T7/T10 (dấu †) chỉ đòi khi XÂY DỰNG mô hình; hiệu năng phải kèm KTC có số."""
    _dat(_TRIPOD, "TRIPOD+AI 2024", ["1", "2"], "prediction")
    _thieu(_doi(_TRIPOD, " ở bệnh nhân suy tim\n", "\n"), "TRIPOD+AI 2024", "1", "prediction", ["quần thể đích"])
    _thieu(_doi(_TRIPOD, " Mô hình cuối gồm 6 yếu tố dự báo.", ""), "TRIPOD+AI 2024", "2", "prediction",
           ["yếu tố dự báo của mô hình cuối (T10†)"])
    _thieu(_doi(_TRIPOD, " (KTC 95% 0,70–0,78)", ""), "TRIPOD+AI 2024", "2", "prediction",
           ["hiệu năng kèm KTC (T11)"])
    # nghiên cứu chỉ ĐÁNH GIÁ mô hình có sẵn: không đòi T7†/T10†
    kd = _doi(_TRIPOD, "Xây dựng và kiểm định nội mô hình", "Kiểm định ngoài mô hình HOSPITAL")
    kd = _doi(kd, " Mô hình hồi quy logistic có phạt LASSO, kiểm định nội bằng bootstrap 500 lần.", "")
    kd = _doi(kd, " Mô hình cuối gồm 6 yếu tố dự báo.", "")
    _dat(kd, "TRIPOD+AI 2024", ["2"], "prediction")


_DINH_TINH = ("# Trải nghiệm tự theo dõi đường huyết của người bệnh đái tháo đường: nghiên cứu định tính\n\n"
              "## TÓM TẮT\n\n**Mục tiêu:** Tìm hiểu trải nghiệm tự theo dõi đường huyết tại nhà.\n"
              "**Phương pháp:** Phỏng vấn sâu 18 người bệnh; phân tích theo chủ đề.\n"
              "**Kết quả:** Ba chủ đề chính nổi lên.\n"
              "**Kết luận:** Hỗ trợ của gia đình quyết định việc duy trì tự theo dõi.\n\n"
              "## PHƯƠNG PHÁP\n\nPhỏng vấn bán cấu trúc.\n\n## KẾT QUẢ\n\n"
              "**Chủ đề 1 — Gánh nặng chi phí que thử.** Nhiều người giảm số lần thử vì giá que: «Mỗi tháng tôi chỉ "
              "dám thử hai lần thôi» (P03).\n\n"
              "**Chủ đề 2 — Vai trò gia đình.** «Con gái tôi nhắc tôi thử mỗi sáng» (P11).\n\n"
              "Trường hợp khác biệt: một người bệnh trẻ không thấy chi phí là rào cản.\n\n"
              "## BÀN LUẬN\n\nBàn luận.\n\n## KẾT LUẬN\n\nKết luận.\n")


def test_coreq_30_32_srqr_s1_s2():
    """COREQ 30: chủ đề và trích lời có mã người tham gia CÙNG đoạn; 31: chủ đề chính; 32: trường hợp khác biệt/chủ đề
    phụ. SRQR S1 «is recommended» ⇒ thiếu chỉ cảnh báo; S2: mục đích + PP/KQ/KL."""
    _dat(_DINH_TINH, "COREQ 2007", ["30", "31", "32"], "qualitative")
    _dat(_DINH_TINH, "SRQR 2014", ["S1", "S2"], "qualitative")
    md = _doi(_doi(_DINH_TINH, "thôi» (P03).", "thôi»."), "sáng» (P11).", "sáng».")
    _thieu(md, "COREQ 2007", "30", "qualitative",
           ["trích lời người tham gia kèm mã (phải cùng đoạn/dòng bảng với các yếu tố còn lại)"])
    # 06/12/2026 (trọn vòng định tính): mã là mã BẢN GỠ BĂNG («GB04») — trước đây chỉ nhận P/NTG/ID/PV/TL/N nên bản
    # thảo có đủ trích lời kèm mã vẫn bị báo thiếu; chữ thường + số («năm 2024») không phải mã
    _dat(_doi(_doi(md, "thôi».", "thôi» (GB04)."), "sáng».", "sáng» (GB11)."), "COREQ 2007", ["30"], "qualitative")
    _thieu(_doi(_doi(md, "thôi».", "thôi» (năm 2024)."), "sáng».", "sáng» (tuổi 54)."), "COREQ 2007", "30",
           "qualitative", ["trích lời người tham gia kèm mã (phải cùng đoạn/dòng bảng với các yếu tố còn lại)"])
    md = _doi(_doi(_DINH_TINH, "**Chủ đề 1 — ", "**"), "**Chủ đề 2 — ", "**")
    _thieu(md, "COREQ 2007", "31", "qualitative", ["chủ đề chính"])
    _thieu(_doi(_DINH_TINH, "Trường hợp khác biệt: một người bệnh trẻ không thấy chi phí là rào cản.\n\n", ""),
           "COREQ 2007", "32", "qualitative", ["trường hợp khác biệt hoặc chủ đề phụ"])
    _thieu(_doi(_DINH_TINH, ": nghiên cứu định tính\n", "\n"), "SRQR 2014", "S1", "qualitative",
           ["nêu định tính hoặc cách tiếp cận/phương pháp thu thập"], trang_thai="canh_bao")
    _thieu(_doi(_DINH_TINH, "**Mục tiêu:** Tìm hiểu trải nghiệm tự theo dõi đường huyết tại nhà.\n", ""),
           "SRQR 2014", "S2", "qualitative", ["mục đích"])


_SQUIRE = ("# Sáng kiến cải tiến chất lượng giảm thời gian chờ khám tại phòng khám nội tiết\n\n## TÓM TẮT\n\n"
           "**Bối cảnh:** Thời gian chờ khám kéo dài.\n"
           "**Phương pháp:** Dự án cải tiến chất lượng theo chu trình PDSA 6 tháng; can thiệp là đặt lịch hẹn theo "
           "khung giờ.\n"
           "**Kết quả:** Thời gian chờ trung vị giảm từ 95 xuống 40 phút.\n"
           "**Kết luận:** Đặt lịch theo khung giờ khả thi.\n"
           "**Từ khóa:** cải tiến chất lượng, thời gian chờ, phòng khám ngoại trú\n\n"
           "## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\n"
           "Yếu tố bối cảnh ảnh hưởng tới can thiệp: thiếu điều dưỡng vào tháng 3 làm chậm việc gọi bệnh.\n\n"
           "Thời gian chờ giảm có liên quan với tỷ lệ bệnh nhân đến đúng khung giờ hẹn; kết cục cải thiện rõ nhất ở "
           "ca sáng.\n\n## BÀN LUẬN\n\n"
           "Phát hiện chính là thời gian chờ giảm hơn một nửa, đáp ứng mục tiêu đề ra.\n\n"
           "Điểm mạnh của dự án là dữ liệu thời gian ghi tự động.\n\n"
           "Can thiệp đặt lịch làm thay đổi luồng bệnh nhân.\n\n"
           "Tác động lên nhân viên: điều dưỡng tiếp đón giảm tải giờ cao điểm.\n\n"
           "Mức giảm thấp hơn dự kiến ở ca chiều, có thể do bối cảnh thiếu bác sĩ ca chiều.\n\n"
           "Công trình hữu ích cho các phòng khám có cùng mô hình.\n\n"
           "Mô hình có thể nhân rộng sang các phòng khám khác của bệnh viện.\n\n"
           "Hàm ý cho thực hành: nên đặt lịch theo khung giờ; cần nghiên cứu tiếp về sự hài lòng.\n\n"
           "Bước tiếp theo là mở rộng sang khoa khám bệnh.\n\n## KẾT LUẬN\n\nKết luận.\n")
_SQUIRE_MA = ["1", "2a", "2b", "13c", "13d", "14a", "14b", "15a", "15c", "15d", "17a", "17c", "17d", "17e"]


def test_squire_14_muc_bai_bao():
    """SQUIRE 2.0 — 14 mục bài báo theo nguyên văn `CBC.SQUIRE_2_0_ITEMS`; «Từ khóa» viết kiểu dấu nào cũng nhận."""
    _dat(_SQUIRE, "SQUIRE 2.0", _SQUIRE_MA, "quality_improvement")
    _dat(_doi(_SQUIRE, "Từ khóa", "Từ khoá"), "SQUIRE 2.0", ["2a"], "quality_improvement")
    _thieu(_doi(_SQUIRE, "**Từ khóa:** cải tiến chất lượng, thời gian chờ, phòng khám ngoại trú\n", ""),
           "SQUIRE 2.0", "2a", "quality_improvement", ["từ khoá"])
    _thieu(_doi(_SQUIRE, "Điểm mạnh của dự án là dữ liệu thời gian ghi tự động.\n\n", ""), "SQUIRE 2.0", "14b",
           "quality_improvement", ["điểm mạnh"])
    _thieu(_doi(_SQUIRE, "Mức giảm thấp hơn dự kiến ở ca chiều", "Mức giảm ở ca chiều nhỏ"), "SQUIRE 2.0", "15d",
           "quality_improvement", ["khác biệt so với dự kiến"])
    _thieu(_doi(_SQUIRE, "Bước tiếp theo là mở rộng sang khoa khám bệnh.\n\n", ""), "SQUIRE 2.0", "17e",
           "quality_improvement", ["bước tiếp theo"])


_CHEERS = ("# Phân tích chi phí–hiệu quả của empagliflozin so với chăm sóc thường quy ở bệnh nhân suy tim\n\n"
           "## TÓM TẮT\n\n**Bối cảnh:** Quan điểm cơ quan chi trả bảo hiểm y tế.\n"
           "**Phương pháp:** Mô hình Markov chu kỳ 1 tháng, khung thời gian suốt đời.\n"
           "**Kết quả:** ICER 45.000.000 đồng/QALY.\n"
           "**Phân tích độ nhạy:** Phân tích xác suất cho xác suất chi phí–hiệu quả 78% ở ngưỡng 1 GDP/người.\n"
           "**Kết luận:** Empagliflozin có chi phí–hiệu quả ở ngưỡng chi trả hiện hành.\n\n"
           "## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\n"
           "Sự tham gia của người bệnh: đại diện hội người bệnh suy tim góp ý về các trạng thái sức khoẻ của mô hình; "
           "góp ý này làm điều chỉnh cách tiếp cận đo chất lượng sống.\n\n"
           "## BÀN LUẬN\n\nBàn luận.\n\n## KẾT LUẬN\n\nKết luận.\n")


def test_cheers_1_2_25():
    """CHEERS 1: đánh giá kinh tế + can thiệp so sánh; 2: bối cảnh, phương pháp, kết quả có số, phân tích thay thế; 25:
    khác biệt mà sự tham gia của người bệnh/cộng đồng tạo ra — kể cả khi không có tham gia thì phải nói không có khác
    biệt."""
    _dat(_CHEERS, "CHEERS 2022", ["1", "2", "25"], "economic")
    _thieu(_doi(_CHEERS, " so với chăm sóc thường quy", ""), "CHEERS 2022", "1", "economic",
           ["các can thiệp được so sánh"])
    _thieu(_doi(_CHEERS, "**Phân tích độ nhạy:** Phân tích xác suất cho xác suất chi phí–hiệu quả 78% ở ngưỡng 1 "
                         "GDP/người.\n", ""), "CHEERS 2022", "2", "economic",
           ["phân tích thay thế (độ nhạy/bất định)"])
    # 06/12/2026 (trọn vòng kinh tế): «chi phí … 6 tháng» của dòng mục tiêu không phải kết quả kinh tế có số
    _thieu(_doi(_CHEERS, "**Kết quả:** ICER 45.000.000 đồng/QALY.\n",
                "**Mục tiêu:** Đánh giá chi phí–hiệu quả của empagliflozin trong 12 tháng (ICER: chi phí cho một QALY "
                "tăng thêm).\n"), "CHEERS 2022", "2", "economic", ["kết quả kinh tế có số"])
    _dat(_doi(_CHEERS, "**Kết quả:** ICER 45.000.000 đồng/QALY.\n",
              "**Economic evaluation:** chi phí gia tăng ΔC 649.953 (KTC 95% 542.092 đến 760.654).\n"),
         "CHEERS 2022", ["2"], "economic")
    _thieu(_doi(_CHEERS, "; góp ý này làm điều chỉnh cách tiếp cận đo chất lượng sống", ""), "CHEERS 2022", "25",
           "economic", ["khác biệt do sự tham gia tạo ra"])
    khong = _doi(_CHEERS, "Sự tham gia của người bệnh: đại diện hội người bệnh suy tim góp ý về các trạng thái sức "
                          "khoẻ của mô hình; góp ý này làm điều chỉnh cách tiếp cận đo chất lượng sống.",
                 "Nghiên cứu không có sự tham gia của người bệnh hay cộng đồng nên không có khác biệt nào cho cách "
                 "tiếp cận hay phát hiện.")
    _dat(khong, "CHEERS 2022", ["25"], "economic")


_CARE = ("# Nhiễm toan ceton euglycemic do empagliflozin: báo cáo ca\n\n## TÓM TẮT\n\n"
         "**Giới thiệu:** Ca hiếm gặp, bổ sung dữ kiện về nhiễm toan ceton khi glucose máu bình thường.\n"
         "**Trình bày ca:** Nam 58 tuổi vào viện vì buồn nôn, đau bụng; khám thấy thở nhanh, xét nghiệm pH 7,12. "
         "Chẩn đoán nhiễm toan ceton euglycemic; điều trị truyền dịch và insulin; bệnh nhân hồi phục, xuất viện ngày "
         "5.\n"
         "**Kết luận:** Bài học: cần nghĩ đến nhiễm toan ceton ở người dùng thuốc ức chế SGLT2 dù glucose không "
         "cao.\n"
         "**Từ khoá:** nhiễm toan ceton; empagliflozin; ức chế SGLT2; báo cáo ca\n\n"
         "## GIỚI THIỆU\n\nMô tả.\n\n## TRÌNH BÀY CA\n\nMô tả.\n\n## BÀN LUẬN\n\nBàn luận.\n\n"
         "## KẾT LUẬN\n\nKết luận.\n")


def test_care_1_3c():
    """CARE 1: «báo cáo ca» + hiện tượng quan tâm; 2: 2–5 từ khoá; 3a–3c: tóm tắt giới thiệu/trình bày ca/kết luận."""
    _dat(_CARE, "CARE 2013", ["1", "2", "3a", "3b", "3c"], "case_report")
    _thieu(_doi(_CARE, ": báo cáo ca\n", "\n"), "CARE 2013", "1", "case_report", ["«báo cáo ca» trong tiêu đề"])
    _thieu(_doi(_CARE, "# Nhiễm toan ceton euglycemic do empagliflozin: báo cáo ca", "# Báo cáo một ca"),
           "CARE 2013", "1", "case_report", ["hiện tượng quan tâm"])
    _thieu(_doi(_CARE, "SGLT2; báo cáo ca\n", "SGLT2; báo cáo ca; nội tiết; cấp cứu\n"), "CARE 2013", "2",
           "case_report", ["2–5 từ khoá"])
    _thieu(_doi(_CARE, "Bài học: cần nghĩ đến nhiễm toan ceton", "Nhiễm toan ceton có thể gặp"), "CARE 2013", "3c",
           "case_report", ["bài học chính"])


def test_prior_2_strobe_mr_16b():
    """PRIOR 2: tóm tắt tổng quan các tổng quan có số tổng quan được đưa vào; STROBE-MR 16b: cơ chế sinh học + ngôn
    ngữ nhân quả thận trọng (Bảng 3 bản E&E — PMC8546498)."""
    prior = ("# Tập luyện phòng té ngã ở người cao tuổi: tổng quan các tổng quan\n\n## TÓM TẮT\n\n"
             "**Mục tiêu:** Tổng hợp chứng cứ từ các tổng quan hệ thống về tập luyện phòng té ngã.\n"
             "**Phương pháp:** Tìm PubMed, Embase, Cochrane tới 06/2026; đánh giá chất lượng bằng AMSTAR 2.\n"
             "**Kết quả:** 24 tổng quan hệ thống được đưa vào; tập luyện giảm tỷ lệ té ngã.\n"
             "**Kết luận:** Tập luyện thăng bằng nên là can thiệp nền.\n\n" + _DUOI)
    _dat(prior, "PRIOR 2022", ["2"], "umbrella_review")
    _thieu(_doi(prior, "24 tổng quan hệ thống được đưa vào; t", "T"), "PRIOR 2022", "2", "umbrella_review",
           ["số tổng quan được đưa vào"])
    bl = ("Về cơ chế, LDL-C có thể gây xơ vữa qua con đường tích tụ lipid ở thành mạch. Kết quả gợi ý quan hệ nhân "
          "quả nhưng cần diễn giải thận trọng vì dựa trên các giả định của ngẫu nhiên hoá Mendel.\n")
    mr = ("# LDL-C và bệnh mạch vành: ngẫu nhiên hoá Mendel\n\n## TÓM TẮT\n\nTóm tắt.\n\n"
          + _DUOI.replace("Bàn luận.\n", bl))
    _dat(mr, "STROBE-MR 2021", ["16b"], "mendelian_randomization")
    _thieu(_doi(mr, " nhưng cần diễn giải thận trọng vì dựa trên các giả định của ngẫu nhiên hoá Mendel", ""),
           "STROBE-MR 2021", "16b", "mendelian_randomization", ["ngôn ngữ nhân quả thận trọng"])


# ═════════════════ (3) bộ giả lập ghi mục «chưa đo» và kiem_gia_lap_16 coi là trượt ═════════════════
def _tron_vong(tmp_path: Path, md: str, thiet_ke: str) -> SimpleNamespace:
    (tmp_path / "G7_A8_MANUSCRIPT_THU.md").write_text(md, encoding="utf-8", newline="\n")
    (tmp_path / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": {"design": thiet_ke}}}),
                                              encoding="utf-8", newline="\n")
    o = SimpleNamespace(out=tmp_path, study="THU", thiet_ke=thiet_ke, _bao_cao_tong_hop_van=lambda: md)
    o._meta = lambda: json.loads((tmp_path / "study_meta.json").read_text(encoding="utf-8"))
    return o


def test_gia_lap_ghi_muc_chua_do_cap_tung_muc(tmp_path):
    """Bản thảo còn ô [CẦN…] ⇒ mục phần Kết quả «chưa đo» — `_chuan_bao_cao` ghi chúng ở `chua_do_muc` (trước đây chỉ
    đếm «thiếu» nên lọt); bản thảo đã đủ số liệu thì không còn mục chưa đo của chuẩn đã chấm."""
    md = _STARD.replace("Số liệu.", "[CẦN — bảng 2×2 của xét nghiệm nhanh so với tiêu chuẩn tham chiếu]")
    cb = GL.TronVong._chuan_bao_cao(_tron_vong(tmp_path, md, "diagnostic"))
    assert not cb.get("loi"), cb
    assert cb["chua_do_muc"]["ban_thao"] and cb["chua_do_muc"]["bao_cao"], cb["chua_do_muc"]
    # mục Kết quả (STARD 23) chưa đo vì còn ô trống; mục tiêu đề/tóm tắt đã có tiêu chí (STARD 1) thì được đo
    assert "STARD 2015 23" in cb["chua_do_muc"]["ban_thao"], cb["chua_do_muc"]
    assert "STARD 2015 1" not in cb["chua_do_muc"]["ban_thao"], cb["chua_do_muc"]
    loi = KGL.kiem_chuan_bao_cao({"chuan_bao_cao": cb})
    assert any(x.startswith("bản thảo: mục chuẩn báo cáo CHƯA ĐO ĐƯỢC") for x in loi), loi


def test_kiem_gia_lap_16_muc_chua_do_la_truot():
    """Mục chưa đo cấp từng mục ⇒ trượt, nêu đủ mã mục; danh sách rỗng ⇒ không trượt; báo cáo cũ không có khoá
    `chua_do_muc` ⇒ không suy diễn."""
    cb = {"ban_thao_thieu": [], "bao_cao_thieu": [], "bao_cao_cau_truc": [],
          "chua_do_chuan": {"ban_thao": [], "bao_cao": []}}
    assert KGL.kiem_chuan_bao_cao({"chuan_bao_cao": cb}) == []
    assert KGL.kiem_chuan_bao_cao({"chuan_bao_cao": dict(cb, chua_do_muc={"ban_thao": [], "bao_cao": []})}) == []
    loi = KGL.kiem_chuan_bao_cao({"chuan_bao_cao": dict(
        cb, chua_do_muc={"ban_thao": ["TREND 2004 22", "TREND 2004 1"], "bao_cao": ["TREND 2004 1"]})})
    assert loi == ["bản thảo: mục chuẩn báo cáo CHƯA ĐO ĐƯỢC (không tính là đạt): TREND 2004 1, TREND 2004 22",
                   "báo cáo tổng hợp: mục chuẩn báo cáo CHƯA ĐO ĐƯỢC (không tính là đạt): TREND 2004 1"], loi
