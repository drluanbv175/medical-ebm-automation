"""K17 — chuẩn báo cáo của BIẾN THỂ THIẾT KẾ (02/12/2026).

Bác sĩ giao «Viết tiêu chí K17 cho 6 chuẩn báo cáo biến thể thiết kế … nối dây theo bien_the_thiet_ke … chạy trên văn
bản mẫu … không bịa mục từ trí nhớ». Mỗi test khoá một hành vi:

  · ba chuẩn có tiêu chí theo mục (CONSORT-SW 2018, PRIOR 2022 — kèm nguyên văn CC; STROBE-MR 2021 — chỉ mã + chủ đề
    vì giấy phép bản in E&E không nhất quán) đạt trên văn bản mẫu kiểm chứng; bỏ một yếu tố ⇒ mục thiếu;
  · chuẩn của biến thể chưa có tiêu chí (cơ chế kiểm bằng một chuẩn giả gắn tạm vào biến thể — từ 11/12/2026 mọi
    chuẩn thật của biến thể đã có tiêu chí: CENT 2015, SPENT 2019, PRISMA-ScR 2018, PRISMA-NMA 2015 theo TQ-10 «A»,
    kiểm ở `test_k17_bang_kiem_tq10_20261211.py`) ⇒ ⚪ «chưa đo được» kèm lý do, là chuẩn CƠ SỞ nên `loi_k17` báo lỗi —
    không bao giờ đạt;
  · nối dây: chuẩn của biến thể cộng vào chuẩn của mã chuỗi; stepped-wedge THAY CONSORT Cluster; biến thể ngoài sổ ⇒
    fail-closed; không khai biến thể ⇒ hành vi cũ;
  · bộ sinh nguyên văn: tách bảng, nhận phần/nhãn nhóm, từ chối giấy phép CC không nhất quán.

Văn bản mẫu ở `tests/fixtures/k17_bien_the/` là đề cương do hệ viết để kiểm chứng tiêu chí (số liệu là ví dụ, không
phải dữ liệu thật, không có thông tin người bệnh); mỗi đoạn một dòng như đầu ra của bộ sinh đề cương.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import chuan_bien_the_items as CBT  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import sinh_chuan_bien_the_items as G  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

MAU = BASE / "tests" / "fixtures" / "k17_bien_the"
SW = (MAU / "de_cuong_bac_thang.md").read_text(encoding="utf-8")
TQO = (MAU / "de_cuong_tong_quan_o.md").read_text(encoding="utf-8")
MR = (MAU / "de_cuong_ngau_nhien_mendel.md").read_text(encoding="utf-8")
BC = (MAU / "de_cuong_bat_cheo.md").read_text(encoding="utf-8")


def _muc(md: str, tk: str, bt: str, chuan: str) -> dict:
    return {r.ma: r for r in K.doi_chieu(md, tk, bien_the=bt)["ket_qua"] if r.chuan == chuan}


def _chua_dat(kq: dict) -> dict:
    return {ma: r.thieu for ma, r in kq.items()
            if r.muc_do != "bao_cao" and r.trang_thai not in ("dat", "khong_ap_dung")}


def _sua(md: str, cu: str, moi: str) -> str:
    assert cu in md, cu  # câu bị đột biến phải có thật trong văn bản mẫu (không thử trên chuỗi vắng)
    return md.replace(cu, moi)


# ═══════════════════════════════════ văn bản mẫu kiểm chứng — ba chuẩn có tiêu chí
def test_consort_sw_dat_tren_de_cuong_bac_thang_mau():
    kq = _muc(SW, "rct", "stepped_wedge", "CONSORT-SW 2018")
    assert len(kq) == 23
    assert not _chua_dat(kq), _chua_dat(kq)
    assert all(r.nguyen_van for r in kq.values())  # CC BY-NC: mỗi mục mang nguyên văn bảng gốc
    assert not [x for x in K.loi_k17(SW, "rct", "stepped_wedge") if x.startswith("K17 CONSORT-SW")]


@pytest.mark.parametrize("ma, cu, moi", [
    ("1a", "CỤM BẬC THANG:", "CỤM:"),
    ("2a", " Thiết kế bậc thang được chọn vì bệnh viện đã quyết định mọi phòng khám đều sẽ nhận can thiệp và không "
           "thể triển khai đồng loạt do giới hạn nhân lực tập huấn.", ""),
    ("2a", " nên phải phân bổ theo cụm để tránh nhiễm chéo giữa các bác sĩ cùng phòng khám", ""),
    ("3a", "Có 4 trình tự, 2 phòng khám mỗi trình tự", "Có nhiều trình tự"),
    ("3a", "Sơ đồ bậc thang ở Hình 1 trình bày trình tự chuyển của từng phòng khám qua các giai đoạn.", ""),
    ("5", "Giai đoạn chứng là chăm sóc thường quy trước khi chuyển sang can thiệp. ", ""),
    ("7a", "ICC giả định 0,05 lấy từ y văn [2]", "giả định lấy từ y văn [2]"),
    ("9", "Thứ tự chuyển được giấu với phòng khám cho đến khi tuyển xong toàn bộ phòng khám. ", ""),
    ("10a", "Thống kê viên độc lập sinh lịch ngẫu nhiên; ", ""),
    ("10c", "Xin đồng ý của lãnh đạo mỗi phòng khám trước khi ngẫu nhiên hoá; ", ""),
    ("12a", "và hiệu ứng cố định của giai đoạn để điều chỉnh xu hướng thời gian", ""),
    ("13b", ", kèm lý do", ""),
    ("14a", ", kèm mọi sai lệch so với lịch dự kiến", ""),
    ("17a", "ICC ước tính và hiệu ứng thời gian ước tính được báo cáo kèm khoảng tin cậy.", ""),
])
def test_consort_sw_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _muc(_sua(SW, cu, moi), "rct", "stepped_wedge", "CONSORT-SW 2018")[ma].trang_thai == "thieu"


def test_consort_sw_13b_nhan_ca_hai_thu_tu_hai_muc():
    """«số phòng khám rút … và số cá nhân mất» (cụm trước) cũng đủ hai mức; thiếu mức cá nhân ⇒ thiếu."""
    assert _muc(SW, "rct", "stepped_wedge", "CONSORT-SW 2018")["13b"].trang_thai == "dat"
    md = _sua(SW, "Báo cáo số phòng khám rút khỏi nghiên cứu và số cá nhân mất theo dõi, kèm lý do.",
              "Báo cáo số phòng khám rút khỏi nghiên cứu, kèm lý do.")
    assert _muc(md, "rct", "stepped_wedge", "CONSORT-SW 2018")["13b"].trang_thai == "thieu"


# ── CONSORT crossover 2019 (04/12/2026 — biến thể crossover, việc (b) của đề xuất nâng cấp)
def test_consort_bat_cheo_dat_tren_de_cuong_mau():
    kq = _muc(BC, "rct", "crossover", "CONSORT crossover 2019")
    assert list(kq) == ["1a", "1b", "3a", "5", "7a", "10", "12a", "13a", "13b", "15", "16", "17a", "19", "20"]
    assert not _chua_dat(kq), _chua_dat(kq)
    assert all(r.nguyen_van for r in kq.values())  # CC BY-NC: mỗi mục mang nguyên văn Bảng 1 của Dwan 2019
    assert not [x for x in K.loi_k17(BC, "rct", "crossover") if x.startswith("K17 CONSORT crossover")]


@pytest.mark.parametrize("ma, cu, moi", [
    ("1a", "NGẪU NHIÊN BẮT CHÉO:", "NGẪU NHIÊN:"),
    ("3a", " Thiết kế bắt chéo được chọn vì tăng huyết áp là bệnh mạn ổn định và tác dụng của việc đổi giờ uống thuốc "
           "hồi phục sau khi trở lại cách uống cũ, nên mỗi người là đối chứng của chính mình.", ""),
    ("3a", " theo tỷ lệ 1:1", ""),
    ("3a", "hai giai đoạn", "các giai đoạn"),
    ("3a", "Mỗi giai đoạn kéo dài 8 tuần; giữa", "Giữa"),
    ("3a", "thời gian rửa thải 2 tuần", "thời gian rửa thải"),
    ("3a", " Hiệu ứng mang sang được hạn chế bằng thời gian rửa thải dài hơn năm lần thời gian bán thải của thuốc; "
           "không dùng kiểm định mang sang để chọn mô hình.", ""),
    ("5", "Mỗi người tham gia nhận lần lượt cả hai cách dùng theo trình tự được phân bổ. ", ""),
    ("5", "vào buổi tối trước khi ngủ; điều kiện chứng: uống cùng liều vào buổi sáng sau khi thức dậy",
          "; điều kiện chứng: uống cùng liều theo thói quen"),
    ("7a", "Julious 2004 cho thiết kế bắt chéo 2×2", "công thức chuẩn"),
    ("7a", "độ lệch chuẩn trong người", "độ lệch chuẩn"),
    ("10", "Thống kê viên độc lập sinh trình tự ngẫu nhiên theo khối bằng phần mềm; ", ""),
    ("10", "điều dưỡng nghiên cứu tuyển người tham gia; ", ""),
    ("10", " và gán người tham gia vào trình tự AB hoặc BA", ""),
    ("12a", "Mô hình hồi quy tuyến tính so sánh trong người: huyết áp tâm trương theo can thiệp, có hiệu ứng cố định "
            "của giai đoạn, sai số chuẩn vững theo cụm người tham gia.",
            "Mô hình hồi quy tuyến tính: huyết áp tâm trương theo can thiệp, có hiệu ứng cố định của giai đoạn."),
    ("12a", "có hiệu ứng cố định của giai đoạn, ", ""),
    ("13a", "được phân tích kết cục chính theo từng trình tự và từng giai đoạn", "được phân tích kết cục chính"),
    ("13b", "theo từng trình tự và từng giai đoạn được báo cáo kèm lý do", "được báo cáo kèm lý do"),
    ("13b", " kèm lý do", ""),
    ("15", "Bảng đặc điểm nền trình bày theo trình tự và giai đoạn.", "Bảng đặc điểm nền được trình bày."),
    ("16", "Số người trong từng phân tích được báo cáo. ", ""),
    ("16", " Phân tích theo trình tự đã được phân bổ (ý định điều trị).", ""),
    ("17a", "từ so sánh trong người kèm khoảng tin cậy 95%", "kèm khoảng tin cậy 95%"),
    ("17a", "; trung bình huyết áp của từng can thiệp ở từng giai đoạn được trình bày", ""),
    ("19", " và quy về can thiệp của giai đoạn đang dùng; biến cố trong thời gian rửa thải được báo cáo riêng", ""),
    ("20", "Hiệu ứng mang sang có thể còn nếu thời gian rửa thải chưa đủ; kết quả", "Kết quả"),
])
def test_consort_bat_cheo_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _muc(_sua(BC, cu, moi), "rct", "crossover", "CONSORT crossover 2019")[ma].trang_thai == "thieu"


def test_consort_bat_cheo_13a_13b_15_khong_muon_cau_cua_nhau():
    """«theo trình tự và giai đoạn» phải nằm trong câu của CHÍNH mục — một câu 13a đủ ý không làm 13b/15 đạt."""
    md = _sua(BC, "Số người bỏ cuộc hoặc bị loại theo từng trình tự và từng giai đoạn được báo cáo kèm lý do. Bảng đặc "
                  "điểm nền trình bày theo trình tự và giai đoạn.",
              "Số người bỏ cuộc hoặc bị loại được báo cáo kèm lý do. Bảng đặc điểm nền được trình bày.")
    kq = _muc(md, "rct", "crossover", "CONSORT crossover 2019")
    assert (kq["13a"].trang_thai, kq["13b"].trang_thai, kq["15"].trang_thai) == ("dat", "thieu", "thieu")


def test_prior_dat_tren_de_cuong_tong_quan_o_mau():
    kq = _muc(TQO, "sr_ma", "umbrella_review", "PRIOR 2022")
    assert len(kq) == 18
    assert not _chua_dat(kq), _chua_dat(kq)
    assert all(r.nguyen_van for r in kq.values())
    # «chỉ gồm các tổng quan, không tìm thêm nghiên cứu gốc» ⇒ mục 11c (nghiên cứu gốc bổ sung) không áp dụng
    assert kq["11c"].trang_thai == "khong_ap_dung"
    assert not [x for x in K.loi_k17(TQO, "sr_ma", "umbrella_review") if x.startswith("K17 PRIOR")]


@pytest.mark.parametrize("ma, cu, moi", [
    ("3", "nhưng kết luận khác nhau về độ lớn hiệu quả [1]. Tổng quan ô được chọn để tổng hợp có hệ thống các tổng "
          "quan này", "[1]. Đề tài tổng hợp các tổng quan này"),
    ("5a", "Đề tài chỉ gồm các tổng quan, không tìm thêm nghiên cứu gốc.", ""),
    ("5b", " Một bài được xem là tổng quan hệ thống khi có câu hỏi rõ, tìm kiếm ít nhất hai cơ sở dữ liệu và đánh giá "
           "nguy cơ sai lệch của nghiên cứu gốc.", ""),
    ("9b", " được minh hoạ bằng ma trận trích dẫn và định lượng bằng CCA", " được ghi nhận"),
    ("11a", "bằng AMSTAR 2; bất đồng", "; bất đồng"),
    ("11b", "; nhóm chỉ đánh giá lại khi tổng quan thiếu đánh giá này", ""),
    ("13", " ở mức tổng quan và ở mức nghiên cứu gốc", ""),
    # 18a: «đánh giá độc lập từng tổng quan bằng AMSTAR 2» ở phương pháp KHÔNG là kế hoạch trình bày
    ("18a", "Bảng trình bày kết quả AMSTAR 2 của từng tổng quan. ", ""),
    ("27", " Biểu mẫu trích xuất và dữ liệu đã trích được chia sẻ theo yêu cầu.", ""),
])
def test_prior_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _muc(_sua(TQO, cu, moi), "sr_ma", "umbrella_review", "PRIOR 2022")[ma].trang_thai == "thieu"


def test_prior_14_nguon_do_chac_chan_phai_cung_doan_grade():
    """Câu nguồn của nguy cơ sai lệch («được lấy từ các tổng quan») không được mượn cho độ chắc chắn GRADE."""
    md = _sua(TQO, "Độ chắc chắn của bằng chứng theo GRADE được lấy từ các tổng quan; nhóm đánh giá lại khi tổng quan "
                 "không báo cáo GRADE.", "Độ chắc chắn của bằng chứng theo GRADE.")
    assert _muc(md, "sr_ma", "umbrella_review", "PRIOR 2022")["14"].trang_thai == "thieu"


def test_prior_co_nghien_cuu_goc_bo_sung_thi_doi_ly_do_va_cong_cu():
    md = _sua(TQO, "Đề tài chỉ gồm các tổng quan, không tìm thêm nghiên cứu gốc.",
              "Đề tài đưa nghiên cứu gốc bổ sung là thử nghiệm ra đời sau tổng quan mới nhất.")
    kq = _muc(md, "sr_ma", "umbrella_review", "PRIOR 2022")
    assert kq["11c"].trang_thai == "thieu"  # chưa nêu công cụ đánh giá nghiên cứu gốc bổ sung
    assert kq["5a"].trang_thai == "thieu" and "lý do đưa nghiên cứu gốc bổ sung" in kq["5a"].thieu
    # «công cụ» chung chung, hay RoB 2 nói ở đoạn KHÔNG về nghiên cứu gốc bổ sung ⇒ vẫn thiếu
    md_long = _sua(md, "Sai lệch do báo cáo", "AMSTAR 2 là công cụ chuẩn.\n\nRoB 2 dùng cho thử nghiệm.\n\n"
                                              "Sai lệch do báo cáo")
    assert _muc(md_long, "sr_ma", "umbrella_review", "PRIOR 2022")["11c"].trang_thai == "thieu"
    # (câu mẫu viết «ra đời sau» từ trước bản vá luật trì hoãn 02/12/2026; nay «công bố sau tổng quan» cũng là bằng
    # chứng — xem test_kiem_de_cuong_ba_loi_nho_20261202.test_prior_5a_nhan_cau_cong_bo_sau_tong_quan)
    md2 = _sua(md, "Đề tài đưa nghiên cứu gốc bổ sung là thử nghiệm ra đời sau tổng quan mới nhất.",
               "Đề tài đưa nghiên cứu gốc bổ sung vì có thử nghiệm lớn ra đời sau tổng quan mới nhất.")
    md2 = _sua(md2, "Sai lệch do báo cáo", "Nghiên cứu gốc bổ sung đánh giá bằng công cụ RoB 2. Sai lệch do báo cáo")
    kq2 = _muc(md2, "sr_ma", "umbrella_review", "PRIOR 2022")
    assert kq2["5a"].trang_thai == "dat" and kq2["11c"].trang_thai == "dat"


def test_tieu_de_cap_1_chua_tong_quan_van_la_khoi_tieu_de():
    """«# ĐỀ CƯƠNG TỔNG QUAN Ô…» từng bị coi là chương «Tổng quan tài liệu» ⇒ mục tiêu đề báo thiếu (02/12/2026)."""
    assert _muc(TQO, "sr_ma", "umbrella_review", "PRIOR 2022")["1"].trang_thai == "dat"
    md = "# ĐỀ CƯƠNG TỔNG QUAN HỆ THỐNG VÀ PHÂN TÍCH GỘP: THỬ\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    p = {r.ma: r for r in K.doi_chieu(md, "sr_ma")["ket_qua"] if r.chuan == "PRISMA-P 2015"}
    assert p["1a"].trang_thai == "dat", p["1a"].thieu


def test_strobe_mr_dat_tren_de_cuong_ngau_nhien_mendel_mau():
    kq = _muc(MR, "cohort", "mendelian_randomization", "STROBE-MR 2021")
    assert len(kq) == 26
    assert not _chua_dat(kq), _chua_dat(kq)
    # bản in E&E: khối giấy phép «CC BY» đi kèm «No commercial re-use» — không nhất quán ⇒ KHÔNG lưu nguyên văn
    assert all(r.nguyen_van is None for r in kq.values())
    assert {kq["6e"].trang_thai, kq["10c"].trang_thai} == {"khong_ap_dung"}
    assert kq["10d"].trang_thai == "dat"  # hai mẫu ⇒ đòi tương đồng hai mẫu + chồng lấn mẫu
    assert not [x for x in K.loi_k17(MR, "cohort", "mendelian_randomization") if x.startswith("K17 STROBE-MR")]


@pytest.mark.parametrize("ma, cu, moi", [
    ("1", "NGẪU NHIÊN MENDEL HAI MẪU:", ""),
    ("2", " Thiết kế ngẫu nhiên Mendel được dùng vì biến thể di truyền phân bố ngẫu nhiên khi thụ thai, giúp hạn chế "
          "nhiễu và nhân quả ngược.", ""),
    ("3", " dưới ba giả định của biến công cụ", ""),
    ("4b", " Lực thống kê được tính bằng công cụ mRnd.", ""),
    ("5", " và giả định loại trừ (biến thể chỉ tác động lên kết cục qua phơi nhiễm)", ""),
    ("6c", "Hai mẫu dùng cùng bộ đồng biến (tuổi, giới, thành phần chính). ", "Hiệu chỉnh theo tuổi. "),
    ("7", "Độ mạnh công cụ đánh giá bằng thống kê F; đa hiệu đánh giá bằng hệ số chặn MR-Egger. ", ""),
    ("9a", ", giữ thiết lập mặc định của gói", ""),
    ("9a", " phiên bản 0.6.8 trên R 4.4.1", " trên 163.835 người bằng gói R"),  # dấu nghìn ≠ phiên bản
    ("10d", "; mức chồng lấn mẫu giữa hai nguồn được ước tính", ""),
    ("19", "; mã phân tích được chia sẻ trên kho lưu trữ công khai", ""),
])
def test_strobe_mr_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _muc(_sua(MR, cu, moi), "cohort", "mendelian_randomization", "STROBE-MR 2021")[ma].trang_thai == "thieu"


def test_strobe_mr_mot_mau_khong_doi_muc_hai_mau():
    md = MR.replace("hai mẫu", "một mẫu").replace("HAI MẪU", "MỘT MẪU").replace("Hai mẫu", "Một mẫu")
    kq = _muc(md, "cohort", "mendelian_randomization", "STROBE-MR 2021")
    assert kq["10d"].trang_thai == "khong_ap_dung"
    assert not any("cùng bộ đồng biến" in t for t in kq["6c"].thieu)


def test_ba_chuan_da_kiem_chung_khong_nam_trong_tap_chua_co_van_ban():
    for c in ("CONSORT-SW 2018", "PRIOR 2022", "STROBE-MR 2021", "CONSORT crossover 2019", "CENT 2015", "SPENT 2019",
              "PRISMA-ScR 2018", "PRISMA-NMA 2015"):
        assert c not in TC.CHUAN_CHUA_CO_VAN_BAN
        assert TC.danh_sach_muc_them(c)


# ═══════════════════════════════════ nối dây theo biến thể thiết kế
_CUM = "# ĐỀ CƯƠNG\n\n# 3. PHƯƠNG PHÁP\n\n## 3.1. Thiết kế nghiên cứu\n\nThử nghiệm ngẫu nhiên theo cụm.\n"


def test_khong_khai_bien_the_giu_hanh_vi_cu():
    assert K.chuan_ap_dung("rct", _CUM) == K.chuan_ap_dung("rct", _CUM, None) == K.chuan_ap_dung("rct", _CUM, "")
    ten = [c for c, _l in K.chuan_ap_dung("rct", _CUM)]
    assert "CONSORT Cluster 2012" in ten and "CONSORT-SW 2018" not in ten


def test_bat_cheo_cong_chuan_rieng_khong_keo_consort_cum():
    """Bắt chéo: CONSORT crossover 2019 là chuẩn CƠ SỞ cộng vào SPIRIT 2025; «sai số chuẩn vững theo cụm người tham gia»
    (phân tích trong người) không biến đề cương thành thử nghiệm theo cụm."""
    ap = K.chuan_ap_dung("rct", BC, "crossover")
    ten = [c for c, _l in ap]
    assert ten[:2] == ["SPIRIT 2025", "CONSORT crossover 2019"] and "CONSORT Cluster 2012" not in ten
    assert dict(ap)["CONSORT crossover 2019"] == "thiết kế rct · biến thể crossover"


def test_bac_thang_thay_consort_cum_va_la_chuan_co_so():
    ap = K.chuan_ap_dung("rct", _CUM, "stepped_wedge")
    ten = [c for c, _l in ap]
    assert "CONSORT-SW 2018" in ten and "CONSORT Cluster 2012" not in ten
    assert dict(ap)["CONSORT-SW 2018"] == "thiết kế rct · biến thể stepped_wedge"


#: chuẩn GIẢ gắn tạm vào một biến thể để kiểm cơ chế «chuẩn của biến thể chưa có tiêu chí ⇒ ⚪, không bao giờ đạt»
#: (11/12/2026: không còn chuẩn thật nào của biến thể thiếu tiêu chí — TQ-10 «A»)
CHUAN_GIA = "CHUẨN THỬ CHƯA ĐO 2099"
LY_DO_GIA = "chưa đọc được bảng mục gốc qua kênh được phép (chuẩn giả kiểm cơ chế) — KHÔNG ĐO ĐƯỢC, không tính là đạt"


def gan_chuan_gia(monkeypatch, bt: str) -> None:
    import bien_the_thiet_ke as BT

    monkeypatch.setitem(BT.BIEN_THE[bt], "chuan_bao_cao",
                        tuple(BT.BIEN_THE[bt].get("chuan_bao_cao") or ()) + ((CHUAN_GIA, "nguồn giả", "0"),))
    monkeypatch.setitem(TC.CHUAN_CHUA_CO_NGUON, CHUAN_GIA, LY_DO_GIA)


@pytest.mark.parametrize("tk, bt", [("sr_ma", "scoping_review"), ("sr_ma", "network_meta_analysis"), ("rct", "n_of_1")])
def test_chuan_chua_co_nguon_chua_do_va_loi_k17(monkeypatch, tk, bt):
    gan_chuan_gia(monkeypatch, bt)
    chuan, ly_do = CHUAN_GIA, "chưa đọc được"
    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    kq = K.doi_chieu(md, tk, bien_the=bt)
    cd = dict(kq["chua_do"])
    assert chuan in cd and ly_do in cd[chuan] and "không tính là đạt" in cd[chuan]
    assert not [r for r in kq["ket_qua"] if r.chuan == chuan]  # không có mục nào được chấm (càng không «đạt»)
    assert any(x.startswith(f"K17 {chuan} CHƯA ĐO ĐƯỢC") for x in K.loi_k17(md, tk, bt))


def test_bien_the_ngoai_so_fail_closed():
    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    kq = K.doi_chieu(md, "cohort", bien_the="bien_the_bia")
    assert (K.CHUAN_BIEN_THE_LA, "thiết kế cohort · biến thể bien_the_bia") in kq["chuan"]
    assert "bien_the_bia" in dict(kq["chua_do"])[K.CHUAN_BIEN_THE_LA]
    assert any(x.startswith(f"K17 {K.CHUAN_BIEN_THE_LA} CHƯA ĐO ĐƯỢC") for x in K.loi_k17(md, "cohort", "bien_the_bia"))


def test_bien_the_khong_co_chuan_rieng_khong_them_gi():
    """ITS/chuỗi ca không có chuẩn báo cáo riêng trong sổ ⇒ chỉ chuẩn của mã chuỗi."""
    import bien_the_thiet_ke as BT

    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    for bt in ("interrupted_time_series", "case_series"):
        assert BT.BIEN_THE[bt]["chuan_bao_cao"] == ()
        tk = BT.BIEN_THE[bt]["ma_chuoi"][0]
        assert K.chuan_ap_dung(tk, md, bt) == K.chuan_ap_dung(tk, md)


def test_bien_the_trend_chua_kiem_chung_van_ban_la_loi():
    """Mã thiết kế non_randomized không khai biến thể ⇒ TREND 2004 (đã có tiêu chí nhưng chưa văn bản kiểm chứng cho
    văn bản đó) ⇒ ⚪ + lỗi. (Trước 08/12/2026 ví dụ là thử nghiệm một nhánh — nay đã kiểm chứng, xem dưới.)

    05/12/2026 (M7 bước 3): trước–sau đã kiểm chứng tiêu chí TREND trên đề cương trọn vòng `cohort_truoc_sau`
    (`TC.DA_KIEM_CHUNG_THEO_BIEN_THE`) ⇒ biến thể đó đo thật: văn bản thiếu mục là lỗi «thiếu», không còn ⚪.
    06/12/2026 (M7, trọn vòng `cohort_quasi`): can thiệp có nhóm chứng không ngẫu nhiên cũng đã kiểm chứng ⇒ đo thật.
    08/12/2026 (việc 3, trọn vòng `cohort_mot_nhanh`): thử nghiệm một nhánh cũng đã kiểm chứng ⇒ đo thật."""
    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    for bt in ("before_after", "quasi_experimental", "single_arm"):
        kq = K.doi_chieu(md, "cohort", bien_the=bt)
        assert "TREND 2004" not in dict(kq["chua_do"]), bt
        assert not any(r.trang_thai == "chua_do" for r in kq["ket_qua"] if r.chuan == "TREND 2004"), bt
        loi = K.loi_k17(md, "cohort", bt)
        assert not any(x.startswith("K17 TREND 2004 CHƯA ĐO ĐƯỢC") for x in loi), bt
        assert any(x.startswith("K17 TREND 2004 mục") for x in loi), bt  # đo thật ⇒ văn bản rỗng thiếu mục ⇒ lỗi
    kq = K.doi_chieu(md, "non_randomized")
    assert dict(kq["chua_do"])["TREND 2004"] == TC.CHUAN_CHUA_CO_VAN_BAN["TREND 2004"]
    # mục bat_buoc/ke_hoach ⇒ «chưa đo được»; mục bao_cao chỉ liệt kê — không mục nào «đạt»
    assert {r.trang_thai for r in kq["ket_qua"] if r.chuan == "TREND 2004"} <= {"chua_do", "bao_cao"}
    assert any(r.trang_thai == "chua_do" for r in kq["ket_qua"] if r.chuan == "TREND 2004")
    assert any(x.startswith("K17 TREND 2004 CHƯA ĐO ĐƯỢC") for x in K.loi_k17(md, "non_randomized"))


def test_bien_the_cua_doc_study_meta(tmp_path):
    assert K.bien_the_cua(tmp_path) == ""  # không có study_meta
    (tmp_path / "study_meta.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    assert K.bien_the_cua(tmp_path) == ""
    meta = {"gate_params": {"G1": {"design": "rct", "bien_the_thiet_ke": {"ma": " stepped_wedge "}}}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    assert K.bien_the_cua(tmp_path) == "stepped_wedge"
    assert K.bien_the_tu_meta(meta) == "stepped_wedge" and K.bien_the_tu_meta(None) == ""


def test_cli_bien_the_vao_json_va_ma_thoat(tmp_path, capsys, monkeypatch):
    gan_chuan_gia(monkeypatch, "scoping_review")
    tep = tmp_path / "dc.md"
    tep.write_text("# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n", encoding="utf-8", newline="\n")
    ma = K.main(["--study", "khong-co-thu-muc", "--tep", str(tep), "--thiet-ke", "sr_ma",
                 "--bien-the", "scoping_review", "--json"])
    ra = json.loads(capsys.readouterr().out)
    assert ra["bien_the"] == "scoping_review"
    assert CHUAN_GIA in dict(ra["chua_do"]) and "PRISMA-ScR 2018" not in dict(ra["chua_do"])
    assert ma == 1  # chuẩn cơ sở của biến thể chưa đo được ⇒ không báo đạt


def test_bo_kiem_de_cuong_nop_truyen_bien_the():
    md = "# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n"
    assert not [x for x in KDC.loi_k17(md, "sr_ma") if "PRISMA-ScR" in x]
    # 11/12/2026: PRISMA-ScR có tiêu chí (TQ-10 «A») ⇒ đề cương rỗng thiếu MỤC của nó, không còn dòng «CHƯA ĐO ĐƯỢC»
    loi = [x for x in KDC.loi_k17(md, "sr_ma", "scoping_review") if x.startswith("K17 PRISMA-ScR 2018")]
    assert loi and not [x for x in loi if "CHƯA ĐO ĐƯỢC" in x]


# ═══════════════════════════════════ bộ sinh nguyên văn + dữ liệu
def test_du_lieu_nguyen_van_dung_so_dong_va_giay_phep():
    assert (len(CBT.CONSORT_SW_2018_ITEMS), len(CBT.PRIOR_2022_ITEMS)) == (40, 46)
    assert len(CBT.CONSORT_CROSSOVER_2019_ITEMS) == 37
    assert len(CBT.SAGER_2016_ITEMS) == 24
    assert set(CBT.GIAY_PHEP) == {"CONSORT_SW", "PRIOR", "CONSORT_CROSSOVER", "SAGER"}
    assert all(G.la_cc_nhat_quan(v) for v in CBT.GIAY_PHEP.values())
    assert CBT.NGUON["CONSORT_CROSSOVER"][:3] == ("PMC6667942", "31366597", "10.1136/bmj.l4378")
    bc = {m: (p, c, v) for m, p, c, v in CBT.CONSORT_CROSSOVER_2019_ITEMS}
    assert bc["3a"][1:] == ("Trial design", bc["3a"][2]) and bc["3a"][2].startswith("Rationale for a crossover design")
    assert bc["2a"][:2] == ("Introduction", "Background")  # «Introduction:» bỏ dấu hai chấm; † không lọt vào chủ đề
    assert not any("†" in p or "†" in c for p, c, _v in bc.values())
    assert CBT.NGUON["CONSORT_SW"][:3] == ("PMC6225589", "30413417", "10.1136/bmj.k1614")
    assert CBT.NGUON["PRIOR"][:3] == ("PMC9361065", "35944924", "10.1136/bmj-2022-070849")
    assert CBT.NGUON["SAGER"][:3] == ("PMC5793986", "29451543", "10.1186/s41073-016-0007-6")
    sw = {m: (p, c, v) for m, p, c, v in CBT.CONSORT_SW_2018_ITEMS}
    assert sw["13b"][2].startswith("For each treatment condition or allocated sequence, losses and exclusions")
    assert sw["1a"][:2] == ("Title and abstract", "Title and abstract")  # mục con dưới phần chưa có chủ đề
    assert not hasattr(CBT, "STROBE_MR_2021_ITEMS")  # giấy phép không nhất quán ⇒ không chép


def test_tach_bang_va_muc_bang_4_cot():
    van = ("Lời dẫn\nTable 9 Thử checklist\nSection\tItem\tChecklist item\tPage\nTitle and abstract\t\t\t\n"
           "\t1a\tIdentify the design.\t\nMethods\t\t\t\nRandomisation:\t\t\t\nSequence\t8a\tMethod used.\t\n"
           "\t8b\tType of randomisation.\t\n\nHết bảng\tx\ty\tz\n")
    hang = G.tach_bang(van, "Table 9 Thử")
    assert G.muc_bang_4_cot(hang) == [("1a", "Title and abstract", "Title and abstract", "Identify the design."),
                                      ("8a", "Methods", "Sequence", "Method used."),
                                      ("8b", "Methods", "Sequence", "Type of randomisation.")]
    with pytest.raises(ValueError):
        G.tach_bang(van, "Table 10")
    with pytest.raises(ValueError):
        G.muc_bang_4_cot([["Sequence", "8a", ""]])  # có mã mà thiếu nội dung ⇒ không lặng lẽ bỏ


@pytest.mark.parametrize("phep, ky_vong", [
    ("CC BY-NC 4.0 · https://creativecommons.org/licenses/by-nc/4.0/ · No commercial re-use", True),
    ("Creative Commons · Re-use permitted under CC BY-NC. No commercial re-use.", True),
    ("CC BY 4.0 · Re-use permitted under CC BY. No commercial re-use. See rights and permissions.", False),
    ("© BMJ Publishing Group. All rights reserved.", False),
    ("", False),
])
def test_la_cc_nhat_quan(phep, ky_vong):
    assert G.la_cc_nhat_quan(phep) is ky_vong


def test_doc_tat_ca_bao_loi_khi_so_dong_lech_va_giay_phep_khong_nhat_quan(tmp_path):
    gp = {"results": [
        {"pmc_id": "PMC6225589", "license": {"type": "CC BY-NC 4.0"}, "copyright": {}, "source": "pmc"},
        {"pmc_id": "PMC9361065", "license": {"type": "CC BY 4.0"},
         "copyright": {"statement": "Re-use permitted under CC BY. No commercial re-use."}, "source": "pubmed"}]}
    (tmp_path / G.TEP_GIAY_PHEP).write_text(json.dumps(gp), encoding="utf-8", newline="\n")
    van = (G.NGUON["CONSORT_SW"][3] + "\nSection\tItem\tChecklist item\tPage\nTitle and abstract\t\t\t\n"
           "\t1a\tIdentify.\t\n")
    for pmc, t in (("PMC6225589", van), ("PMC9361065", van)):
        (tmp_path / f"mcp_{pmc}.json").write_text(json.dumps({"articles": [
            {"identifiers": {"pmcid": pmc}, "full_text": t}]}), encoding="utf-8", newline="\n")
    du, _phep, _bam, loi = G.doc_tat_ca(tmp_path)
    assert du["CONSORT_SW"] == [("1a", "Title and abstract", "Title and abstract", "Identify.")]
    assert any("CONSORT_SW: 1 dòng, kỳ vọng 40" in x for x in loi)
    assert "PRIOR" not in du and any(x.startswith("PRIOR: giấy phép không phải Creative Commons nhất quán")
                                     for x in loi)


# ═══════════════════════════════════ nơi gọi K17 đọc biến thể của đề tài (không chỉ hàm lõi)
def _de_tai_bien_the(tmp_path: Path, study: str = "thu-bien-the") -> Path:
    meta = {"gate_params": {"G1": {"design": "sr_ma", "bien_the_thiet_ke": {"ma": "scoping_review"}}}}
    (tmp_path / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    (tmp_path / f"DE_CUONG_NOP_HOI_DONG_{study}.md").write_text("# ĐỀ CƯƠNG\n\n# 1. ĐẶT VẤN ĐỀ\n\nNội dung.\n",
                                                                encoding="utf-8", newline="\n")
    return tmp_path


def _spy(monkeypatch, mod, ten: str, tra=None) -> list:
    goi: list = []
    goc = getattr(mod, ten)

    def thay(*a, **k):
        goi.append((a, k))
        return goc(*a, **k) if tra is None else tra

    monkeypatch.setattr(mod, ten, thay)
    return goi


def test_bo_kiem_nop_kiem_va_canh_bao_doc_bien_the_tu_study_meta(tmp_path, monkeypatch):
    d = _de_tai_bien_the(tmp_path)
    goi = _spy(monkeypatch, KDC, "loi_k17", tra=[])
    KDC.kiem(d, "thu-bien-the")
    assert goi and goi[0][0][2] == "scoping_review"
    goi_cb = _spy(monkeypatch, K, "canh_bao_k17", tra=[])
    KDC.canh_bao_k17(d, "thu-bien-the")
    assert goi_cb and goi_cb[0][0][2] == "scoping_review"


def test_ma_tran_tam_nguyen_tac_doc_bien_the(tmp_path, monkeypatch):
    import tam_nguyen_tac_de_cuong as TNT

    d = _de_tai_bien_the(tmp_path)
    goi = _spy(monkeypatch, K, "doi_chieu")
    kq = TNT.NguCanh(d, "thu-bien-the").k17()
    assert goi and goi[0][1].get("bien_the") == "scoping_review"
    assert any(r.chuan == "PRISMA-ScR 2018" for r in kq["ket_qua"])  # chuẩn của biến thể được chấm theo mục


def test_hoi_dong_khoa_hoc_doc_bien_the(tmp_path, monkeypatch):
    import hoi_dong_khoa_hoc as HD

    d = _de_tai_bien_the(tmp_path)
    goi = _spy(monkeypatch, K, "doi_chieu", tra={"chuan": [], "ket_qua": [], "chua_do": []})
    HD.ho_so_kiem_may("thu-bien-the", d, "# ĐỀ CƯƠNG\n\nNội dung.\n", False)
    assert [k.get("bien_the") for _a, k in goi] == ["scoping_review"]
