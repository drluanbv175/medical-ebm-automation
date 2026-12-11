"""K17 — tiêu chí theo mục của CENT 2015 · SPENT 2019 · PRISMA-ScR 2018 · PRISMA-NMA 2015 (11/12/2026).

Bác sĩ quyết TQ-10 «A» (11/12/2026): Claude mở bảng mục GỐC trên trang nhà xuất bản bằng Chrome của bác sĩ (uỷ quyền
đọc qua Chrome cho BMJ Publishing Group và American College of Physicians ghi sổ 03/10/2026), máy đọc bảng, chỉ lưu
mã mục + tên phần tiếng Anh + tiêu chí do hệ viết (không nguyên văn — cách của STROBE-MR), viết tiêu chí K17 cho ba
biến thể n_of_1, scoping_review, network_meta_analysis. Mỗi test khoá một hành vi:

  · bốn chuẩn đạt trên văn bản mẫu kiểm chứng; bỏ MỘT yếu tố ⇒ đúng mục đó thiếu (không mục nào xanh nhờ câu khác);
  · mục có điều kiện: «For series» của CENT/SPENT chỉ áp cho chuỗi thử nghiệm N-of-1; tiên nghiệm chỉ đòi khi Bayes;
  · trình tự đầy đủ (CENT 8c) phải là chính trình tự viết bằng mã can thiệp — «ba chu kỳ» (tiếng Việt) hay câu chung
    «trình tự đầy đủ» không đạt;
  · mục kết quả NMA chỉ chấm ở chương dự kiến kết quả (phần tổng hợp của Phương pháp không thay được kế hoạch báo cáo);
  · sổ: bốn chuẩn ra khỏi `CHUAN_CHUA_CO_NGUON`, có nguồn PMID trong `NGUON_CHUAN_THEM`; JBI là nguồn PHƯƠNG PHÁP của
    tổng quan phạm vi, không phải chuẩn báo cáo; K18 bài báo N-of-1 chấm CENT 2015 đúng một lần.

Văn bản mẫu ở `tests/fixtures/k17_bien_the/` là đề cương do hệ viết để kiểm chứng tiêu chí (số liệu là ví dụ, không
phải dữ liệu thật, không có thông tin người bệnh); mỗi đoạn một dòng như đầu ra của bộ sinh đề cương.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import tieu_chi_ban_thao as TBT  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

MAU = BASE / "tests" / "fixtures" / "k17_bien_the"
N1 = (MAU / "de_cuong_n_of_1.md").read_text(encoding="utf-8")
SCR = (MAU / "de_cuong_tong_quan_pham_vi.md").read_text(encoding="utf-8")
NMA = (MAU / "de_cuong_gop_mang_luoi.md").read_text(encoding="utf-8")

BON = {"CENT 2015": 21, "SPENT 2019": 11, "PRISMA-ScR 2018": 11, "PRISMA-NMA 2015": 15}
PMID = {"CENT 2015": "25976398", "SPENT 2019": "32107202", "PRISMA-ScR 2018": "30178033",
        "PRISMA-NMA 2015": "26030634"}


def _muc(md: str, tk: str, bt: str, chuan: str) -> dict:
    return {r.ma: r for r in K.doi_chieu(md, tk, bien_the=bt)["ket_qua"] if r.chuan == chuan}


def _chua_dat(kq: dict) -> dict:
    return {ma: r.thieu for ma, r in kq.items()
            if r.muc_do != "bao_cao" and r.trang_thai not in ("dat", "khong_ap_dung")}


def _sua(md: str, cu, moi):
    """Đột biến văn bản mẫu; `cu`/`moi` là chuỗi hoặc bộ cùng độ dài (một yếu tố nói ở hai câu thì bỏ cả hai)."""
    for c, m in (zip(cu, moi) if isinstance(cu, tuple) else ((cu, moi),)):
        assert md.count(c) == 1, c  # câu bị đột biến phải có thật và duy nhất trong văn bản mẫu
        md = md.replace(c, m)
    return md


def _cent(md: str) -> dict:
    return _muc(md, "rct", "n_of_1", "CENT 2015")


def _spent(md: str) -> dict:
    return _muc(md, "rct", "n_of_1", "SPENT 2019")


def _scr(md: str) -> dict:
    return _muc(md, "sr_ma", "scoping_review", "PRISMA-ScR 2018")


def _nma(md: str) -> dict:
    return _muc(md, "sr_ma", "network_meta_analysis", "PRISMA-NMA 2015")


# ═══════════════════════════════════ sổ chuẩn
def test_bon_chuan_co_tieu_chi_nguon_va_khong_con_chua_do():
    for chuan, so in BON.items():
        assert chuan not in TC.CHUAN_CHUA_CO_NGUON and chuan not in TC.CHUAN_CHUA_CO_VAN_BAN
        muc = TC.danh_sach_muc_them(chuan)
        assert muc and len(muc) == so, chuan
        assert PMID[chuan] in TC.NGUON_CHUAN_THEM[chuan]
        # bản quyền nhà xuất bản ⇒ không mục nào mang nguyên văn bảng gốc
        assert all(not m.nguyen_van for m in muc), chuan


def test_bien_the_khai_chuan_va_nguon_phuong_phap():
    assert [c[0] for c in BT.BIEN_THE["n_of_1"]["chuan_bao_cao"]] == ["CENT 2015", "SPENT 2019"]
    assert [c[0] for c in BT.BIEN_THE["scoping_review"]["chuan_bao_cao"]] == ["PRISMA-ScR 2018"]
    assert [c[0] for c in BT.BIEN_THE["network_meta_analysis"]["chuan_bao_cao"]] == ["PRISMA-NMA 2015"]
    # JBI là hướng dẫn PHƯƠNG PHÁP (không có bảng mục báo cáo) ⇒ không bị K17 đòi như chuẩn báo cáo
    jbi = BT.BIEN_THE["scoping_review"]["nguon_phuong_phap"]
    assert jbi and all("JBI" in c[0] for c in jbi)
    for bt in ("n_of_1", "scoping_review", "network_meta_analysis"):
        for ten, _trich, pmid in BT.BIEN_THE[bt]["chuan_bao_cao"]:
            assert pmid == PMID[ten]


def test_k18_ban_thao_n_of_1_cham_cent_mot_lan():
    """Đề cương N-of-1 khai CENT 2015 lẫn SPENT 2019; bài báo của SPENT là CENT ⇒ K18 bài báo chấm CENT đúng một lần,
    không chuẩn nào «chưa đo»."""
    bt = TBT.doi_chieu_ban_thao(N1, "rct", bien_the="n_of_1")
    ten = [c for c, _l in bt["chuan"]]
    assert ten.count("CENT 2015") == 1 and "SPENT 2019" not in ten and not dict(bt["chua_do"])
    assert TBT.CHUAN_BAN_THAO["SPENT 2019"] == "CENT 2015"
    gt = TBT.doi_chieu_giao_thuc(N1, "rct", bien_the="n_of_1")
    assert {"CENT 2015", "SPENT 2019"} <= {c for c, _l in gt["chuan"]} and not dict(gt["chua_do"])


# ═══════════════════════════════════ N-of-1: CENT 2015 + SPENT 2019
def test_cent_va_spent_dat_tren_de_cuong_n_of_1_mau():
    for chuan, kq in (("CENT 2015", _cent(N1)), ("SPENT 2019", _spent(N1))):
        assert len(kq) == BON[chuan]
        assert not _chua_dat(kq), (chuan, _chua_dat(kq))
        assert all(r.nguyen_van is None for r in kq.values())
        assert not [x for x in K.loi_k17(N1, "rct", "n_of_1") if x.startswith(f"K17 {chuan}")]
    assert _cent(N1)["12b"].trang_thai == "dat" and _cent(N1)["13c"].trang_thai == "dat"  # chuỗi ⇒ mục chuỗi áp


@pytest.mark.parametrize("ma, cu, moi", [
    ("1a", "CHUỖI THỬ NGHIỆM N-OF-1:", "THỬ NGHIỆM:"),
    ("2a.2", " Thiết kế chuỗi thử nghiệm N-of-1 được chọn vì cho phép xác định đáp ứng của từng người tham gia, đồng "
             "thời gộp các thử nghiệm để ước lượng hiệu quả trung bình.", ""),
    ("3a", ("ba chu kỳ cho mỗi người; mỗi chu kỳ gồm hai giai đoạn", "giữa hai giai đoạn liền kề"),
     ("nhiều chu kỳ cho mỗi người; mỗi chu kỳ gồm các giai đoạn", "giữa các giai đoạn liền kề")),
    ("3a", "Mỗi giai đoạn kéo dài 2 tuần; ", ""),
    ("3a", "trước chu kỳ đầu có 1 tuần chạy vào không dùng thuốc và giữa hai giai đoạn liền kề có 3 ngày rửa thải",
     "chu kỳ nối tiếp nhau"),
    ("3a", " Mọi người tham gia theo cùng một thiết kế, không điều chỉnh riêng.", ""),
    ("4a", "chẩn đoán theo tiêu chuẩn của Hội Thấp khớp học Hoa Kỳ", "đã được xác định"),
    ("4a", "Ghi nhận bệnh kèm (tăng huyết áp, đái tháo đường) và thuốc đang dùng đồng thời", "Ghi nhận tiền sử"),
    ("4c", "Hội đồng Đạo đức của bệnh viện phê duyệt", "lãnh đạo khoa xem"),
    ("5", "Trong mỗi giai đoạn người tham gia uống", "Người tham gia được cấp"),
    ("5", ", 3 lần/ngày sau ăn", ""),
    ("6a.2", ", dùng thang số 0–10 để đo cường độ đau", ""),
    ("6a.2", ", thang đã được kiểm định độ tin cậy ở người thoái hoá khớp [2]", ""),
    ("8a", "Thứ tự hai giai đoạn trong mỗi chu kỳ được ngẫu nhiên hoá nhằm kiểm soát xu hướng thời gian và kỳ vọng "
           "của người tham gia. ", ""),
    ("8a", " nhằm kiểm soát xu hướng thời gian và kỳ vọng của người tham gia", ""),
    ("8a", "Thống kê viên độc lập sinh thứ tự bằng phần mềm", "Thống kê viên độc lập sinh thứ tự"),
    ("8b", ", ngẫu nhiên theo cặp giai đoạn trong mỗi chu kỳ", ""),
    ("8c", "Trình tự dự kiến của một người có dạng AB-BA-AB hoặc BA-AB-BA.", "Trình tự đầy đủ được lập trước."),
    ("12a", "so sánh kết cục chính và phụ giữa", "so sánh giữa"),
    ("12b", "Kết quả các thử nghiệm N-of-1 được gộp bằng mô hình hỗn hợp Bayes phân tầng, ước lượng hiệu trung bình "
            "của chuỗi và khác biệt giữa các người tham gia.", ""),
    ("12b", " và khác biệt giữa các người tham gia", ""),
    ("12c", "; hiệu ứng mang sang được hạn chế bằng thời gian rửa thải và bỏ hai ngày đầu mỗi giai đoạn khỏi phân "
            "tích", ""),
    ("12c", "Mô hình có hiệu ứng của giai đoạn và tự tương quan", "Mô hình có tự tương quan"),
    ("12c", " và tự tương quan giữa các lần đo lặp", ""),
    ("13a.1", "Báo cáo số và trình tự giai đoạn đã hoàn thành của từng người, ", "Báo cáo "),
    ("13a.1", ", mọi thay đổi so với kế hoạch kèm lý do", ""),
    ("13c", " kèm lý do và giai đoạn xảy ra", ""),
    ("13c", " và giai đoạn xảy ra", ""),
    ("14b", "Nếu một giai đoạn hoặc một thử nghiệm phải dừng sớm, báo cáo lý do dừng sớm. ", ""),
    ("16", "Báo cáo số giai đoạn được phân tích của mỗi can thiệp và số thử nghiệm được gộp. ", ""),
    ("16", " và số thử nghiệm được gộp", ""),
    ("17a.1", "Kết quả từng giai đoạn của mỗi kết cục được trình bày bằng hình. ", ""),
    ("18", "Kết quả phân tích hiệu ứng mang sang, hiệu ứng của giai đoạn và tự tương quan được báo cáo. ", ""),
    # câu Giám sát an toàn («quy về can thiệp của giai đoạn đang dùng») cũng là kế hoạch quy tác hại về can thiệp
    ("19", (" Tác dụng không mong muốn được báo cáo theo từng can thiệp.",
            " và quy về can thiệp của giai đoạn đang dùng"), ("", "")),
])
def test_cent_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _cent(_sua(N1, cu, moi))[ma].trang_thai == "thieu"


@pytest.mark.parametrize("ma, cu, moi", [
    ("1a", "# ĐỀ CƯƠNG CHUỖI THỬ NGHIỆM N-OF-1:", "# ĐỀ CƯƠNG THỬ NGHIỆM:"),
    ("6a", " Thiết kế chuỗi thử nghiệm N-of-1 được chọn vì cho phép xác định đáp ứng của từng người tham gia, đồng "
           "thời gộp các thử nghiệm để ước lượng hiệu quả trung bình.", ""),
    ("8", "Chuỗi các thử nghiệm N-of-1 mù đôi", "Các giai đoạn mù đôi"),
    ("8", ", tỷ lệ phân bổ 1:1", ""),
    ("8", ", khung giả thuyết vượt trội", ""),
    ("8", " Mọi người tham gia theo cùng một thiết kế, không điều chỉnh riêng.", ""),
    ("10", "Ghi nhận bệnh kèm (tăng huyết áp, đái tháo đường) và thuốc đang dùng đồng thời", "Ghi nhận tiền sử"),
    ("11a", ", 3 lần/ngày sau ăn", ""),
    ("11a", "Mỗi giai đoạn kéo dài 2 tuần; ", ""),
    ("14", "Mỗi giai đoạn có 7 ngày đo điểm đau. ", ""),
    ("14", "; chuỗi cần 30 người", ""),
    ("14", "Với giả định độ lệch chuẩn trong người 1,5 điểm và hệ số tương quan giữa các lần đo 0,4, chênh lệch tối "
           "thiểu có ý nghĩa lâm sàng 1 điểm, ba", "Ba"),
    ("16a", "Thống kê viên độc lập sinh thứ tự bằng phần mềm", "Thống kê viên độc lập sinh thứ tự"),
    ("16a", " Chi tiết ràng buộc được giữ trong tài liệu riêng mà người tuyển không xem được.", ""),
    ("16a", ", phân tầng theo mức đau ban đầu", ""),
    ("20a1", "Với từng người tham gia, so sánh", "So sánh"),
    ("20a1", " và khác biệt giữa các người tham gia", ""),
    ("20a2", " và tự tương quan giữa các lần đo lặp", ""),
    ("20a2", "; hiệu ứng mang sang được hạn chế bằng thời gian rửa thải và bỏ hai ngày đầu mỗi giai đoạn khỏi phân "
             "tích", ""),
    ("20c", "Dữ liệu thiếu của nhật ký được quy nạp trong mô hình Bayes; ", ""),
    ("20c", "; phân tích theo trình tự đã được phân bổ (ý định điều trị)", ""),
])
def test_spent_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _spent(_sua(N1, cu, moi))[ma].trang_thai == "thieu"


def _mot_thu_nghiem(md: str) -> str:
    """Đề cương MỘT thử nghiệm N-of-1 (không phải chuỗi): bỏ mọi câu nói chuỗi/gộp."""
    md = _sua(md, "CHUỖI THỬ NGHIỆM N-OF-1:", "THỬ NGHIỆM N-OF-1:")
    md = _sua(md, "Thiết kế chuỗi thử nghiệm N-of-1 được chọn vì cho phép xác định đáp ứng của từng người tham gia, "
                  "đồng thời gộp các thử nghiệm để ước lượng hiệu quả trung bình.",
              "Thiết kế thử nghiệm N-of-1 được chọn vì cho phép xác định đáp ứng của từng người tham gia.")
    md = _sua(md, "Chuỗi các thử nghiệm N-of-1 mù đôi", "Một thử nghiệm N-of-1 riêng mù đôi")
    md = _sua(md, " Kết quả các thử nghiệm N-of-1 được gộp bằng mô hình hỗn hợp Bayes phân tầng, ước lượng hiệu trung "
                  "bình của chuỗi và khác biệt giữa các người tham gia.", "")
    return md


def test_mot_thu_nghiem_n_of_1_khong_doi_muc_cua_chuoi():
    md = _mot_thu_nghiem(N1)
    assert not re.search(TC.CHUOI_N1, md, re.I | re.M)
    cent, spent = _cent(md), _spent(md)
    assert {cent["12b"].trang_thai, cent["13c"].trang_thai} == {"khong_ap_dung"}
    assert not _chua_dat(cent), _chua_dat(cent)
    assert not _chua_dat(spent), _chua_dat(spent)
    # bỏ yếu tố «chuỗi» (cá thể hoá, số người, phân tầng) ở đề cương một thử nghiệm ⇒ không bị đòi
    md2 = _sua(md, " Mọi người tham gia theo cùng một thiết kế, không điều chỉnh riêng.", "")
    md2 = _sua(md2, ", phân tầng theo mức đau ban đầu", "")
    assert not _chua_dat(_cent(md2)) and not _chua_dat(_spent(md2))


def test_trinh_tu_day_du_phan_biet_hoa_thuong_va_doi_trinh_tu_cu_the():
    """«ba» là chữ tiếng Việt: «lần lượt hai, ba, ba tuần» KHÔNG phải trình tự B-A/B-A (bộ chấm bật IGNORECASE nên mẫu
    phải tự phân biệt hoa thường); câu «trình tự đầy đủ … lập trước» không nêu chính trình tự ⇒ thiếu."""
    md = _sua(N1, "Trình tự dự kiến của một người có dạng AB-BA-AB hoặc BA-AB-BA.",
              "Trình tự đầy đủ dự kiến được lập trước; độ dài các giai đoạn lần lượt là hai, ba, ba tuần.")
    assert _cent(md)["8c"].trang_thai == "thieu"
    for trinh_tu in ("ABBAAB", "AB/BA/AB", "AB, BA, AB", "AB hoặc BA"):
        md = _sua(N1, "AB-BA-AB hoặc BA-AB-BA", trinh_tu)
        assert _cent(md)["8c"].trang_thai == "dat", trinh_tu


# ═══════════════════════════════════ tổng quan phạm vi: PRISMA-ScR 2018
def test_prisma_scr_dat_tren_de_cuong_tong_quan_pham_vi_mau():
    kq = _scr(SCR)
    assert len(kq) == BON["PRISMA-ScR 2018"]
    assert not _chua_dat(kq), _chua_dat(kq)
    assert kq["2"].muc_do == "bao_cao"
    assert not [x for x in K.loi_k17(SCR, "sr_ma", "scoping_review") if x.startswith("K17 PRISMA-ScR")]
    assert not dict(K.doi_chieu(SCR, "sr_ma", bien_the="scoping_review")["chua_do"])


@pytest.mark.parametrize("ma, cu, moi", [
    ("1", "TỔNG QUAN PHẠM VI:", "TỔNG QUAN:"),
    ("3", " Tổng quan phạm vi được chọn vì mục đích là lập bản đồ các loại can thiệp và khái niệm đã dùng, nhận diện "
          "khoảng trống nghiên cứu, không phải ước lượng hiệu quả gộp.", ""),
    ("4", "Dân số (Population) là người lớn", "Nhóm quan tâm gồm người lớn"),
    ("4", "Khái niệm (Concept) là can thiệp", "Trọng tâm gồm can thiệp"),
    ("4", "Bối cảnh (Context) là chăm sóc", "Phạm vi gồm chăm sóc"),
    ("10", "Biểu mẫu lập bản đồ dữ liệu được thử trên năm nghiên cứu đầu tiên rồi chỉnh sửa. ", ""),
    ("10", "Hai nghiên cứu viên trích xuất độc lập; khi", "Khi"),
    ("10", "khi thiếu thông tin, nhóm liên hệ tác giả để xác nhận", "thông tin thiếu được ghi nhận"),
    ("12", " vì mục tiêu là lập bản đồ phạm vi bằng chứng, không đánh giá hiệu quả", ""),
    ("14", "Dữ liệu đã lập bản đồ được tóm tắt bằng đếm tần suất và phân nhóm",
     "Kết quả được trình bày"),
    ("17", "Báo cáo số nguồn được sàng lọc, đánh giá toàn văn và đưa vào, kèm lý do loại ở mỗi bước bằng sơ đồ luồng. ",
     ""),
    ("17", ", kèm lý do loại ở mỗi bước", ""),
    ("18", "Bảng trình bày đặc điểm của từng nguồn kèm trích dẫn. ", ""),
    ("18", " kèm trích dẫn", ""),
    ("21", " theo câu hỏi và mục tiêu của tổng quan", ""),
    ("27", " Bảng ghi tài trợ của các nguồn bằng chứng được đưa vào.", ""),
])
def test_prisma_scr_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    md = _sua(SCR, cu, moi)
    if ma == "27":  # câu Phương pháp cũng ghi tài trợ — bỏ cả hai mới thiếu (mục ke_hoach đọc cả trích xuất)
        md = _sua(md, " Biểu mẫu ghi cả nguồn tài trợ của các nghiên cứu được đưa vào.", "")
    assert _scr(md)[ma].trang_thai == "thieu"


# ═══════════════════════════════════ phân tích gộp mạng lưới: PRISMA-NMA 2015
def test_prisma_nma_dat_tren_de_cuong_gop_mang_luoi_mau():
    kq = _nma(NMA)
    assert len(kq) == BON["PRISMA-NMA 2015"]
    assert not _chua_dat(kq), _chua_dat(kq)
    assert not [x for x in K.loi_k17(NMA, "sr_ma", "network_meta_analysis") if x.startswith("K17 PRISMA-NMA")]


@pytest.mark.parametrize("ma, cu, moi", [
    ("1", "VÀ PHÂN TÍCH GỘP MẠNG LƯỚI:", ":"),
    ("3", " Phân tích gộp mạng lưới được chọn vì nhiều cặp thuốc chưa được so sánh trực tiếp, cần so sánh gián tiếp "
          "và xếp hạng đồng thời các nhóm thuốc.", ""),
    ("6", " Mỗi nhóm thuốc là một nút của mạng lưới.", ""),
    ("6", " Các thuốc cùng nhóm được gộp vào cùng một nút vì cơ chế và hiệu quả tim mạch tương tự.", ""),
    ("13", "Thước đo hiệu ứng chính là tỷ số nguy cơ kèm", "Kết quả trình bày kèm"),
    ("13", "; xếp hạng điều trị bằng SUCRA", ""),
    ("14", "; thử nghiệm nhiều nhánh được xử lý bằng tương quan giữa các so sánh trong cùng thử nghiệm", ""),
    ("14", " với phương sai giữa các nghiên cứu chung cho mọi so sánh", ""),
    ("14", " Phân phối tiên nghiệm không mang thông tin cho hiệu ứng điều trị.", ""),
    ("14", " Độ phù hợp mô hình đánh giá bằng độ lệch phần dư và DIC.", ""),
    ("S1", "Hình học của mạng lưới được khảo sát bằng đồ thị; ", ""),
    ("S1", "; sai lệch liên quan tới cấu trúc mạng lưới được xem xét khi một nút chỉ có thử nghiệm nhỏ", ""),
    ("S1", " Tập chứng cứ được mô tả bằng số thử nghiệm và số người theo từng can thiệp.", ""),
    ("S2", " Tính không nhất quán giữa chứng cứ trực tiếp và gián tiếp được đánh giá bằng tách nút và mô hình thiết "
           "kế × điều trị.", ""),
    ("S2", " Khi phát hiện không nhất quán, nhóm kiểm tra đặc điểm của các thử nghiệm trong vòng và chạy hồi quy mạng "
           "lưới.", ""),
    ("16", "cấu hình mạng lưới thay thế coi từng thuốc là một nút và ", ""),
    ("16", " và tiên nghiệm thay thế cho phương sai giữa các nghiên cứu", ""),
    ("S3", "Đồ thị mạng lưới các nghiên cứu được đưa vào được trình bày. ", ""),
    ("S4", "Bảng tóm tắt số thử nghiệm và số người theo từng can thiệp, cùng khoảng trống",
     "Bảng tóm tắt khoảng trống"),
    ("S4", ", cùng khoảng trống chứng cứ ở các cặp chưa có so sánh trực tiếp", ""),
    ("21", " kèm khoảng khả tín 95% bằng bảng đấu cặp và biểu đồ rừng", " bằng bảng đấu cặp và biểu đồ rừng"),
    ("21", " bằng bảng đấu cặp và biểu đồ rừng", ""),
    ("S5", "Kết quả khảo sát không nhất quán được báo cáo. ", ""),
    ("23", " Kết quả phân tích với cấu hình mạng lưới thay thế được trình bày.", ""),
    ("25", "Bàn tính hợp lệ của giả định bắc cầu và giả định nhất quán", "Bàn tính hợp lệ của giả định nhất quán"),
    ("25", " và giả định nhất quán", ""),
])
def test_prisma_nma_bo_yeu_to_thi_muc_thieu(ma, cu, moi):
    assert _nma(_sua(NMA, cu, moi))[ma].trang_thai == "thieu"


def test_nma_khong_bayes_khong_doi_tien_nghiem():
    md = _sua(NMA, "theo cách tiếp cận Bayes", "theo cách tiếp cận tần suất")
    md = _sua(md, " Phân phối tiên nghiệm không mang thông tin cho hiệu ứng điều trị.", "")
    md = _sua(md, " và tiên nghiệm thay thế cho phương sai giữa các nghiên cứu", "")
    md = _sua(md, "khoảng khả tín 95%; xếp hạng", "khoảng tin cậy 95%; xếp hạng")
    assert "Bayes" not in md
    kq = _nma(md)
    assert kq["14"].trang_thai == "dat" and kq["16"].trang_thai == "dat", (kq["14"].thieu, kq["16"].thieu)


def test_nma_muc_ket_qua_khong_muon_cau_phuong_phap():
    """Mục kết quả (21, S5) chỉ chấm ở chương dự kiến kết quả: cùng câu chuyển lên phần Tổng hợp của Phương pháp thì
    không còn là kế hoạch báo cáo ⇒ thiếu."""
    cau = " Kết quả mỗi phân tích trình bày kèm khoảng khả tín 95% bằng bảng đấu cặp và biểu đồ rừng."
    cau2 = " Kết quả khảo sát không nhất quán được báo cáo."
    md = _sua(NMA, (cau, cau2), ("", ""))
    md = _sua(md, " Phân tích bổ sung gồm", cau + cau2 + " Phân tích bổ sung gồm")
    kq = _nma(md)
    assert kq["21"].trang_thai == "thieu" and kq["S5"].trang_thai == "thieu"


def test_nma_bat_nhat_quan_phu_dinh_khong_tinh_la_gia_dinh_nhat_quan():
    md = _sua(NMA, "Bàn tính hợp lệ của giả định bắc cầu và giả định nhất quán",
              "Bàn tính hợp lệ của giả định bắc cầu và nguy cơ không nhất quán")
    assert _nma(md)["25"].trang_thai == "thieu"


# ═══════════════════════════════════ K18: mục tóm tắt (mức «bao_cao» ở đề cương) có tiêu chí bài báo
_DUOI = "## PHƯƠNG PHÁP\n\nMô tả.\n\n## KẾT QUẢ\n\nSố liệu.\n\n## BÀN LUẬN\n\nBàn luận.\n\n## KẾT LUẬN\n\nKết luận.\n"
_TT = {
    ("CENT 2015", "1b", "rct"): ("**Thiết kế:** Chuỗi thử nghiệm N-of-1, ba chu kỳ mỗi người.\n**Phương pháp:** Mù đôi."
                                 "\n**Kết quả:** Hiệu trung bình −1,2 điểm (khoảng khả tín 95% −1,8 đến −0,6).\n"),
    ("SPENT 2019", "1b", "rct"): "**Phương pháp:** Chuỗi thử nghiệm N-of-1, ba chu kỳ mỗi người, mù đôi.\n",
    ("PRISMA-ScR 2018", "2", "sr_ma"): (
        "**Mục tiêu:** Lập bản đồ can thiệp tự quản lý trong tổng quan phạm vi.\n**Tiêu chuẩn chọn:** Mọi thiết kế."
        "\n**Nguồn bằng chứng:** PubMed, Embase.\n**Lập bản đồ dữ liệu:** Biểu mẫu thử trước.\n"
        "**Kết quả:** 42 nguồn.\n**Kết luận:** Còn khoảng trống.\n"),
    ("PRISMA-NMA 2015", "2", "sr_ma"): (
        "**Phương pháp:** Phân tích gộp mạng lưới Bayes.\n**Kết quả:** Tỷ số nguy cơ 0,86 (khoảng khả tín 95% 0,78 "
        "đến 0,95).\n"),
}


def _cham_tt(tom_tat: str, chuan: str, ma: str, tk: str):
    md = f"# Tên bài\n\n## TÓM TẮT\n\n{tom_tat}\n" + _DUOI
    bt = TBT.tach_ban_thao(md, nghiem=True)
    muc = next(m for m in TBT.danh_sach_muc_ban_thao(chuan, tk) or [] if m.ma == ma)
    assert muc.yeu_to  # không còn mục rỗng luôn «chưa đo»
    return K.cham_muc(muc, bt.md_sach, bt.cac_phan, khoi_fn=bt.khoi, co_so_lieu=True)


@pytest.mark.parametrize("chuan, ma, tk", list(_TT))
def test_k18_tom_tat_bon_chuan_dat_va_thieu_khi_bo_nhan_dien_bien_the(chuan, ma, tk):
    tt = _TT[(chuan, ma, tk)]
    r = _cham_tt(tt, chuan, ma, tk)
    assert r.trang_thai == "dat", (r.thieu, r.bang_chung)
    # tóm tắt không nêu biến thể (N-of-1 / tổng quan phạm vi / mạng lưới) ⇒ thiếu
    bo = (tt.replace("Chuỗi thử nghiệm N-of-1", "Thử nghiệm").replace(" trong tổng quan phạm vi", "")
          .replace("Phân tích gộp mạng lưới", "Phân tích gộp"))
    assert bo != tt
    assert _cham_tt(bo, chuan, ma, tk).trang_thai == "thieu"
