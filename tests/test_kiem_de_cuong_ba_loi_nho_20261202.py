"""Ba lỗi nhỏ của bộ kiểm đề cương nộp Hội đồng (K17), ghi nhận 02/12/2026 khi làm K17 cho chuẩn biến thể.

1. K17 so khớp trên DÒNG VẬT LÝ: một cụm từ khoá bị ngắt dòng cứng giữa chừng trong đoạn Markdown thì không khớp
   ⇒ báo thiếu GIẢ. Tái hiện: ba văn bản mẫu `tests/fixtures/k17_bien_the/` ngắt ở 72 ký tự ⇒ 2–3 mục thiếu giả mỗi
   văn bản; đề cương nộp C1a ngắt 72 ký tự ⇒ 1 mục. Sửa: `phang_hoa_ngat_dong` đổi ngắt dòng MỀM thành dấu cách (cùng
   độ dài) trước khi so khớp; ranh giới khối (dòng trống, danh sách, bảng, đề mục, nhãn) giữ nguyên ⇒ không nới tiêu
   chí. Đo 02/12/2026: văn bản không ngắt dòng (hai đề cương nộp thật + ba văn bản mẫu) đổi 0 mục.
2. Luật «không cung cấp thông tin» coi MỌI «công bố/báo cáo/trình bày… sau» là trì hoãn — kể cả «sau» là giới từ dẫn
   danh ngữ («nghiên cứu gốc bổ sung công bố sau tổng quan mới nhất» của PRIOR 5a, «báo cáo sau mỗi 6 tháng», «trình
   bày sau đây») ⇒ mất bằng chứng; đã phải viết lại câu mẫu để né. Sửa: chỉ «sau» trạng từ (cuối mệnh đề / trước hư
   từ dẫn vế khác) mới là trì hoãn; ca dương tính thật giữ nguyên.
3. Docstring `kiem_de_cuong_nop_hoi_dong.loi_k17` ghi «SQUIRE, CARE, TREND chưa có văn bản kiểm chứng» — SQUIRE 2.0
   và CARE 2013 đã đo từ 22/11/2026; thiếu loại cảnh báo «chuẩn có điều kiện chưa đo» (ISPOR BIA). Test khoá docstring
   theo mã sống.

Văn bản trong test là câu tổng hợp hoặc văn bản mẫu kiểm chứng của hệ — không phải dữ liệu thật, không có thông tin
người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
import sys
import textwrap
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

MAU = BASE / "tests" / "fixtures" / "k17_bien_the"
VAN_BAN_MAU = (("de_cuong_bac_thang.md", "rct", "stepped_wedge"),
               ("de_cuong_tong_quan_o.md", "sr_ma", "umbrella_review"),
               ("de_cuong_ngau_nhien_mendel.md", "cohort", "mendelian_randomization"))


def _ngat_dong_cung(md: str, rong: int = 72) -> str:
    """Ngắt dòng cứng mọi dòng văn xuôi dài như trình soạn thảo (bảng, đề mục, danh sách giữ nguyên)."""
    ra = []
    for d in md.split("\n"):
        s = d.lstrip()
        if not s or s.startswith(("|", "#", "-", "*", ">", "```")) or re.match(r"\d+[.)]\s", s) or len(d) <= rong:
            ra.append(d)
            continue
        ra.extend(textwrap.wrap(d, rong, break_long_words=False, break_on_hyphens=False))
    return "\n".join(ra)


def _ket_qua(md: str, tk: str, bt: str) -> dict:
    return {(r.chuan, r.ma): (r.trang_thai, tuple(r.thieu)) for r in K.doi_chieu(md, tk, bien_the=bt)["ket_qua"]}


# ═══════════════════════════════════ 1. ngắt dòng cứng
@pytest.mark.parametrize("ten, tk, bt", VAN_BAN_MAU)
def test_ngat_dong_cung_khong_doi_ket_qua_k17(ten, tk, bt):
    """★ Cùng nội dung, khác ngắt dòng ⇒ cùng kết quả K17 (trước vá: 2–3 mục thiếu giả mỗi văn bản)."""
    md = (MAU / ten).read_text(encoding="utf-8")
    boc = _ngat_dong_cung(md)
    assert boc.count("\n") > md.count("\n") + 10, "văn bản mẫu phải thật sự bị ngắt dòng (không thử trên chuỗi y hệt)"
    assert _ket_qua(boc, tk, bt) == _ket_qua(md, tk, bt)
    assert K.loi_k17(boc, tk, bt) == K.loi_k17(md, tk, bt)


def test_muc_prior_tung_thieu_gia_nay_dat_khi_ngat_dong():
    md = (MAU / "de_cuong_tong_quan_o.md").read_text(encoding="utf-8")
    kq = _ket_qua(_ngat_dong_cung(md), "sr_ma", "umbrella_review")
    assert kq[("PRIOR 2022", "8b")][0] == "dat" and kq[("PRIOR 2022", "9c")][0] == "dat"


def test_phang_hoa_cung_do_dai_va_giu_ranh_gioi_khoi():
    van = ("Đoạn văn được ngắt\ndòng cứng giữa câu.\n- mục một\n- mục hai nối\n  tiếp dòng\n| a | b |\n| c | d |\n"
           "*Nhãn:* nội dung\n*Nhãn khác:* nội dung\n\nNgắt cứng Markdown  \ndòng sau\n\n**Tên mục:**\nNội dung mục."
           "\n\nĐoạn mới.")
    ph = K.phang_hoa_ngat_dong(van)
    assert len(ph) == len(van)
    dong = ph.split("\n")
    assert "Đoạn văn được ngắt dòng cứng giữa câu." in dong  # ngắt mềm ⇒ một dòng logic
    assert "- mục một" in dong and "- mục hai nối   tiếp dòng" in dong  # mục danh sách tách, dòng nối vào mục
    assert "| a | b |" in dong and "| c | d |" in dong  # bảng giữ từng hàng
    assert "*Nhãn:* nội dung" in dong and "*Nhãn khác:* nội dung" in dong  # dòng mở bằng nhãn là khối riêng
    assert "Ngắt cứng Markdown  " in dong  # hai dấu cách cuối dòng = ngắt cứng
    assert "**Tên mục:**" in dong  # tên mục nhấn mạnh không nuốt dòng nội dung
    # tên mục nhấn mạnh KHÔNG có dấu câu cuối (không nhờ luật «dòng trọn câu») vẫn là khối riêng
    assert K.phang_hoa_ngat_dong("**Phân tích độ nhạy**\nLoại các ca thiếu dữ liệu") == \
        "**Phân tích độ nhạy**\nLoại các ca thiếu dữ liệu"
    assert "" in dong and dong[-1] == "Đoạn mới."  # dòng trống là ranh giới đoạn


def test_de_muc_hang_bang_duong_ke_khong_nuot_dong_sau():
    """Đề mục, hàng bảng, đường kẻ là trọn một khối: dòng văn xuôi ngay sau KHÔNG nối vào (co_dieu_kien xét cả văn bản
    gồm đề mục — «## 2.1. Thiết kế» nối với dòng sau sẽ tạo câu không có thật)."""
    for van in ("## 2.1. Thiết kế\nNghiên cứu cắt ngang.", "| Biến | Cách đo |\nVăn xuôi sau bảng.",
                "---\nVăn xuôi sau đường kẻ."):
        assert K.phang_hoa_ngat_dong(van) == van, van


def test_dong_tron_cau_lien_nhau_van_la_don_vi_rieng():
    """Quy ước bộ sinh: mỗi đoạn một dòng, có khi KHÔNG dòng trống giữa hai đoạn ⇒ dòng kết thúc trọn câu không nối
    với dòng sau (điều kiện CUM: ICC độ tin cậy không mượn chữ «cụm» của câu kế — test_k17_cum_icc_do_tin_cay)."""
    van = ("Độ tin cậy giữa hai người trích: ICC hai chiều ngẫu nhiên.\n"
           "Không có chọn mẫu cụm hay phân tầng trong đề tài này.")
    assert K.phang_hoa_ngat_dong(van) == van
    assert not K.co_dieu_kien(K.CUM, van)
    for cuoi in ("[41].", "(GRADE).", "»:", "*;*"):
        assert K.phang_hoa_ngat_dong(f"Câu trọn {cuoi}\nCâu sau") == f"Câu trọn {cuoi}\nCâu sau", cuoi


def test_van_ban_moi_doan_mot_dong_khong_doi():
    van = "Đoạn một trọn một dòng.\n\n- mục\n- mục\n\n| a | b |\n|---|---|\n| 1 | 2 |"
    assert K.phang_hoa_ngat_dong(van) == van


def test_tim_vuot_ngat_mem_bao_dung_dong_vat_ly():
    chu = "Kết cục chính được phân tích\nđộ nhạy bằng cách loại các ca thiếu dữ liệu."
    bc = K._tim(r"phân tích độ nhạy", [(40, chu)])
    assert bc and bc.startswith("dòng 40:")
    assert K._tim(r"loại các ca", [(40, chu)]).startswith("dòng 41:")  # khớp bắt đầu ở dòng vật lý thứ hai


def test_khong_noi_qua_muc_danh_sach_khong_nới_tieu_chi():
    """Hai mục danh sách liền nhau KHÔNG thành một câu: «.{0,N}» không được nối yếu tố của hai mục khác nhau."""
    chu = "- Biến phơi nhiễm là hút thuốc\n- độ nhạy của xét nghiệm lấy từ y văn"
    assert K._tim(r"hút thuốc.{0,5}độ nhạy", [(1, chu)]) is None
    assert not K.co_dieu_kien(r"hút thuốc.{0,5}độ nhạy", chu)


def test_tri_hoan_bi_ngat_dong_van_khong_la_bang_chung():
    """Chiều ngược: «báo cáo\\nsau.» trước vá chỉ xét dòng đầu ⇒ trì hoãn lọt thành bằng chứng."""
    assert K._tim(r"tuân thủ", [(1, "Tuân thủ điều trị được báo cáo\nsau.")]) is None
    assert K._tim(r"tuân thủ", [(1, "Tuân thủ điều trị đo bằng\nđếm viên thuốc còn lại.")])


def test_dieu_kien_ap_dung_vuot_ngat_mem():
    assert K.co_dieu_kien(r"phân tích tác động ngân sách", "Đề tài có phân tích tác động\nngân sách trong 5 năm.")


def test_cau_cam_bi_ngat_dong_van_bi_bat():
    bc = K._tim_cam(r"chứng minh hiệu quả", [(7, "Kết quả này chứng minh\nhiệu quả của can thiệp.")])
    assert bc and bc.startswith("dòng 7:")


# ═══════════════════════════════════ 2. luật «… sau» trì hoãn
@pytest.mark.parametrize("cau, cum, mong", [
    # «sau» là giới từ dẫn danh ngữ — thông tin có thật, KHÔNG phải trì hoãn
    ("Đề tài đưa nghiên cứu gốc bổ sung công bố sau tổng quan mới nhất.", "nghiên cứu gốc bổ sung", False),
    ("Các biến số được trình bày sau đây theo nhóm.", "biến số", False),
    ("Kết quả được công bố sau 12 tháng kể từ khi khoá dữ liệu.", "Kết quả", False),
    ("Biến cố bất lợi được báo cáo sau mỗi 6 tháng cho hội đồng giám sát.", "Biến cố bất lợi", False),
    ("Đánh giá chất lượng sống được báo cáo sau can thiệp 3 tháng.", "chất lượng sống", False),
    ("Mẫu huyết thanh được lưu ở −80 °C để sau này định lượng.", "Mẫu huyết thanh", False),
    ("Tuân thủ được cập nhật sau khi kết thúc đợt thu thập.", "Tuân thủ", False),
    # trì hoãn thật — giữ nguyên
    ("Tuân thủ được báo cáo sau.", "Tuân thủ", True),
    ("Biến cố bất lợi sẽ được công bố sau, khi đủ dữ liệu.", "Biến cố bất lợi", True),
    ("Chất lượng sống sẽ được trình bày sau; đợt này chỉ báo cáo kết cục chính.", "Chất lượng sống", True),
    ("Phân tích chi phí để sau.", "Phân tích chi phí", True),
    ("Kết cục phụ sẽ được công bố sau trong một bài khác.", "Kết cục phụ", True),
    ("Phân tích chi phí sẽ bổ sung sau do chưa có đơn giá.", "Phân tích chi phí", True),
    ("Kết cục phụ báo cáo sau ở giai đoạn 2.", "Kết cục phụ", True),
    ("| Tuân thủ | Báo cáo sau |", "Tuân thủ", True),
])
def test_tri_hoan_chi_khi_sau_la_trang_tu(cau, cum, mong):
    i = cau.index(cum)
    assert K.khong_cung_cap_thong_tin(cau, i, i + len(cum)) is mong


def test_prior_5a_nhan_cau_cong_bo_sau_tong_quan():
    """★ Ca gốc: câu «… công bố sau tổng quan mới nhất» là lý do đưa nghiên cứu gốc bổ sung (PRIOR 2022 mục 5a)."""
    md = (MAU / "de_cuong_tong_quan_o.md").read_text(encoding="utf-8")
    cu = "Đề tài chỉ gồm các tổng quan, không tìm thêm nghiên cứu gốc."
    assert cu in md
    md = md.replace(cu, "Đề tài đưa nghiên cứu gốc bổ sung vì có thử nghiệm lớn công bố sau tổng quan mới nhất; "
                        "nghiên cứu gốc bổ sung đánh giá bằng RoB 2.")
    assert "Sai lệch do báo cáo" in md
    md = md.replace("Sai lệch do báo cáo", "Nghiên cứu gốc bổ sung đánh giá bằng công cụ RoB 2. Sai lệch do báo cáo")
    kq = _ket_qua(md, "sr_ma", "umbrella_review")
    assert kq[("PRIOR 2022", "5a")][0] == "dat", kq[("PRIOR 2022", "5a")]


# ═══════════════════════════════════ 3. docstring loi_k17 khớp mã sống
_TOI_THIEU = "# ĐỀ CƯƠNG\n\n# CHƯƠNG 2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP\n\n{}\n"


def _co_so_chua_do(tk: str, van: str = "Nội dung.") -> set:
    return K.chuan_co_so_chua_do(K.doi_chieu(_TOI_THIEU.format(van), tk))


def test_docstring_neu_dung_chuan_co_so_chua_do():
    doc = KDC.loi_k17.__doc__ or ""
    assert "SQUIRE, CARE, TREND chưa" not in doc
    for ten in TC.CHUAN_CHUA_CO_VAN_BAN:  # chuẩn rời/vào tập ⇒ docstring phải theo
        assert ten in doc, f"docstring loi_k17 không nêu chuẩn cơ sở chưa đo «{ten}»"
    for ten in ("SQUIRE 2.0", "CARE 2013"):
        assert ten not in TC.CHUAN_CHUA_CO_VAN_BAN and ten in doc
    assert _co_so_chua_do("quality_improvement") == set() and _co_so_chua_do("case_report") == set()
    assert _co_so_chua_do("non_randomized") == {"TREND 2004"}


def test_docstring_hai_nhanh_ispor_bia_dung_hanh_vi():
    """ISPOR BIA thay CHEERS (chỉ BIA) ⇒ lỗi; kèm CHEERS (CEA + BIA) ⇒ chỉ cảnh báo — đúng như docstring."""
    doc = " ".join((KDC.loi_k17.__doc__ or "").split())  # docstring cũng ngắt dòng cứng giữa cụm
    assert re.search(r"ISPOR BIA GPP II 2014 khi thay CHEERS.{0,120}?là LỖI", doc), "nhánh lỗi (ISPOR thay CHEERS)"
    assert re.search(r"ISPOR BIA bên cạnh CHEERS\).{0,200}?chỉ CẢNH BÁO", doc), "nhánh cảnh báo (ISPOR kèm CHEERS)"
    chi_bia = _TOI_THIEU.format("Phân tích tác động ngân sách trong 5 năm theo góc nhìn bảo hiểm y tế.")
    co_cea = _TOI_THIEU.format("Phân tích chi phí – hiệu quả (ICER theo QALY) và phân tích tác động ngân sách 5 năm.")
    assert any("ISPOR" in x for x in K.loi_k17(chi_bia, "economic"))
    assert not any("ISPOR" in x for x in K.loi_k17(co_cea, "economic"))
    assert any("ISPOR" in x for x in K.canh_bao_k17(co_cea, "economic"))
