"""A12 (kiểm nội dung trích dẫn từ abstract) — ba kiểu báo động giả có luật máy, từ phân xử toàn văn 01/12/2026.

Phân xử 61 mục kiểm máy C1a + btm (agent phân xử theo luật bác sĩ 21/11): 56 «máy sai». Ba kiểu sửa được bằng luật
tất định, kiểm offline, không gọi API:

1. `API.co_nguyen_van` — abstract Crossref của bài tiếng Việt mất dấu cách ở chỗ xuống dòng («khácbiệt», «thuộcmức»,
   «bệnhviện») ⇒ 7 cặp [10] của C1a trích ĐÚNG nguyên văn mà vẫn bị cờ «can_cu_khong_khop». Tầng toàn văn đã có luật
   so bỏ khoảng trắng từ 21/11; nay tầng abstract dùng chung.
2. «1,73 m²» trong đơn vị eGFR không phải số liệu quy cho tài liệu (4 cặp btm).
3. «p < 0,05» là ngưỡng đề cương đặt, không phải kết quả của tài liệu (1 cặp C1a).

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import api_claude_nc as API  # noqa: E402
import kiem_noi_dung_trich_dan as K  # noqa: E402
import kiem_trich_dan_toan_van as TV  # noqa: E402

# Nguyên dạng Crossref trả về cho doi:10.52163/yhc.v64i1.573 (đo 01/12/2026): dấu cách ở chỗ xuống dòng bị nuốt.
ABSTRACT_MAT_CACH = ("Kết quả nghiên cứu: Điểm trung bình hài lòng chung của người bệnh (NB) là 3,54 ± 0,54, thuộcmức "
                     "hài lòng. Trong 9 nội dung về đặc điểm đối tượng nghiên cứu, điểm số hài lòng trung bình "
                     "khácbiệt "
                     "có ý nghĩa thống kê giữa các nhóm có trình độ học vấn, nghề nghiệp và khoảng cách tới bệnhviện "
                     "khác nhau (p < 0.05).")
TRICH_DUNG = ("khác biệt có ý nghĩa thống kê giữa các nhóm có trình độ học vấn, nghề nghiệp và khoảng cách tới bệnh "
              "viện khác nhau")


# ── 1. So trích nguyên văn khi nguồn mất dấu cách ─────────────────────────────────────────────────────────────────
def test_trich_dung_khop_du_nguon_mat_dau_cach():
    assert API.co_nguyen_van(TRICH_DUNG, ABSTRACT_MAT_CACH)
    assert API.co_nguyen_van("Điểm trung bình hài lòng chung của người bệnh (NB) là 3,54 ± 0,54, thuộc mức hài lòng",
                             ABSTRACT_MAT_CACH)


def test_dien_dat_lai_van_bi_loai():
    assert not API.co_nguyen_van("hài lòng khác nhau theo học vấn, nghề nghiệp và khoảng cách tới bệnh viện",
                                 ABSTRACT_MAT_CACH)
    assert not API.co_nguyen_van("điểm hài lòng chung là 3,64 ± 0,54", ABSTRACT_MAT_CACH)  # sai một chữ số


def test_trich_ngan_khong_so_bo_khoang_trang():
    """«có ý» bỏ khoảng trắng còn 4 ký tự — dưới ngưỡng, không được so lần hai (nguồn có «cóý» giả định)."""
    assert not API.co_nguyen_van("có ý", "điểm cóý nghĩa")
    assert len("cóý") < API.DO_DAI_TOI_THIEU_BO_KHOANG_TRANG


def test_gach_noi_cuoi_dong():
    """Chữ bị ngắt dòng bằng gạch nối «high- est»: bỏ khoảng trắng còn «high-est» ≠ «highest» ⇒ cần bản bỏ gạch nối."""
    assert API.co_nguyen_van("achieved the lowest or highest possible score",
                             "achieved the lowest or high- est possible score")


def test_tang_toan_van_dung_chung_mot_luat():
    assert TV.co_nguyen_van_toan_van(TRICH_DUNG, ABSTRACT_MAT_CACH) == API.co_nguyen_van(TRICH_DUNG, ABSTRACT_MAT_CACH)


def test_kiem_tra_tra_loi_khong_ha_cap_dung_xuong_can_xem():
    """Đầu cuối: model trả «ho_tro» kèm câu trích đúng ⇒ giữ «ho_tro», không cờ «can_cu_khong_khop»."""
    cau = K.Cau(id="C047", vi_tri="dòng 1", cau="…", doan="… mức hài lòng khác biệt theo học vấn [10]", so=[10])
    tai_lieu = {10: {"title": "Sự hài lòng của người bệnh…", "abstract": ABSTRACT_MAT_CACH}}
    dl = {"ket_qua": [{"id": "C047", "tham_chieu": [{"so": 10, "muc": "ho_tro", "ly_do": "khớp",
                                                      "trich": TRICH_DUNG}]}]}
    kq = K.kiem_tra_tra_loi([cau], dl, tai_lieu)
    assert [(k.muc, k.co) for k in kq] == [("ho_tro", [])]


def test_kiem_tra_tra_loi_van_bat_trich_tu_viet():
    cau = K.Cau(id="C001", vi_tri="dòng 1", cau="…", doan="… [10]", so=[10])
    tai_lieu = {10: {"title": "", "abstract": ABSTRACT_MAT_CACH}}
    dl = {"ket_qua": [{"id": "C001", "tham_chieu": [{"so": 10, "muc": "ho_tro", "ly_do": "",
                                                      "trich": "người bệnh rất hài lòng với thời gian chờ khám"}]}]}
    kq = K.kiem_tra_tra_loi([cau], dl, tai_lieu)
    assert kq[0].muc == "can_xem" and "can_cu_khong_khop" in kq[0].co


# ── 2. «1,73 m²» là đơn vị eGFR ───────────────────────────────────────────────────────────────────────────────────
def test_dien_tich_da_chuan_trong_don_vi_egfr_khong_la_so_lieu():
    assert K.so_lieu("theo KDIGO (UACR ≥ 3 mg/mmol hoặc eGFR ≤ 60 mL/phút/1,73 m² ở hai lần), "
                     "19,2% trong 791 người [7]") == ["19.2"]
    assert K.so_lieu("eGFR < 60 ml/min/1.73m2 ở 34,8% người bệnh [28]") == ["34.8"]
    assert K.so_lieu("eGFR < 60 mL/phút/1,73 m^2 [4]") == []


def test_1_73_khong_kem_m2_van_la_so_lieu():
    assert K.so_lieu("chiều cao trung bình 1,73 m ở nam [5]") == ["1.73"]
    assert K.so_lieu("tỷ số 1,73 (KTC 95%: 1,2–2,5) [5]") == ["1.73", "1.2", "2.5"]


# ── 3. Ngưỡng p quy ước ─────────────────────────────────────────────────────────────────────────────────────────
def test_nguong_p_quy_uoc_khong_la_so_lieu():
    assert K.so_lieu("nếu vi phạm (kiểm định Brant cho biến đó có p < 0,05), dùng mô hình khác [16]") == []
    assert K.so_lieu("mức ý nghĩa α = 0,05, p ≤ 0,01 hoặc p<0,001 [3]") == []


def test_gia_tri_p_cu_the_van_la_so_lieu():
    assert K.so_lieu("khác biệt có ý nghĩa (p = 0,05) [3]") == ["0.05"]
    assert K.so_lieu("liên quan có ý nghĩa (p < 0,02) [3]") == ["0.02"]
    assert K.so_lieu("tỷ lệ 0,05 ở nhóm chứng [3]") == ["0.05"]
    assert K.so_lieu("chỉ số stop < 0,05 [3]") == ["0.05"]   # «p» cuối một từ không phải ký hiệu p


def test_doan_that_c1a_c105_va_btm_c019_het_co_gia():
    c105 = ("Giả định tỷ số chênh tương xứng được kiểm định (kiểm định Brant hoặc so sánh log-likelihood) trước khi "
            "diễn giải; nếu vi phạm (kiểm định Brant cho biến đó có p < 0,05), dùng mô hình tỷ số chênh tương xứng "
            "từng phần [16].")
    c019 = ("Bệnh thận mạn là biến chứng thường gặp: trong mẫu người ĐTĐ típ 2 ở tuyến chăm sóc ban đầu của năm nước "
            "châu Âu, 34,8% có bằng chứng bệnh thận do ĐTĐ ở một lần đánh giá lúc tuyển (eGFR ≤ 60 mL/phút/1,73 m² "
            "và/hoặc albumin niệu) [28].")
    assert "0.05" not in K.so_lieu(K.phan_cua_tai_lieu(c105))
    assert K.so_lieu(K.phan_cua_tai_lieu(c019)) == ["34.8"]
