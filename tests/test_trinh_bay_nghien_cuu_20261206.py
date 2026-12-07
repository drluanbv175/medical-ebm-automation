"""Chốt hồi quy CHUẨN TRÌNH BÀY của hệ nghiên cứu (06/12/2026).

Bác sĩ 06/12/2026: «…hãy kiểm tra toàn bộ vấn đề trình bày của cả hệ thống, đảm bảo đã được xây dựng đúng chuẩn chứ
không thể đi tìm và sửa từng vấn đề nhỏ nhặt được». Kiểm:
  · lõi chuẩn chữ tiếng Việt K11 ở cửa ra (`chuan_trinh_bay.chuan_hoa_chu_vn`): đúng chuẩn, luỹ đẳng, bảo toàn chữ,
    không đụng vùng bảo vệ, không đọc nhầm nhóm nghìn;
  · cửa ra Word (`ap_dinh_dang_tai_lieu` / `lam_sach_tai_lieu`) và trình chiếu (`ap_chuan_chu_vn_pptx`);
  · cửa ra hình `bieu_do_chung.luu` không đặt lại rcParams của bộ gọi;
  · bộ kiểm `kiem_trinh_bay_nghien_cuu`: dò AST bắt điểm lưu đi vòng (kể cả khuôn script dạng chuỗi), repo thật 0 vi
    phạm, phân lớp tài liệu, trích Word theo cấu trúc, bộ đo cùng quy tắc với cửa ra;
  · bộ chấm không báo giả trên số định danh (điện thoại, CCCD) và cột «PMID/DOI».
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import chuan_trinh_bay as CTB  # noqa: E402
import kiem_trinh_bay_nghien_cuu as KTB  # noqa: E402

docx = pytest.importorskip("docx")


def _khung(s: str) -> Counter:
    return Counter(c.lower() for c in s if c.isalnum())


# ─────────────────────────────── lõi chuẩn chữ ───────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ('Bệnh nhân "đủ tiêu chuẩn" được mời.', "Bệnh nhân “đủ tiêu chuẩn” được mời."),
    ("Nhóm can thiệp vs nhóm chứng tại 2026-12-04.", "Nhóm can thiệp so với nhóm chứng tại 04/12/2026."),
    ("Tỷ lệ là 0.45 và p<0.05.", "Tỷ lệ là 0,45 và p < 0,05."),
    ("Người bệnh ≥18 tuổi, BMI ≥25kg/m2, liều 100mg.", "Người bệnh ≥ 18 tuổi, BMI ≥ 25 kg/m², liều 100 mg."),
    ("Kết quả OR=3.41 (1.20–9.70), aHR 1.25.", "Kết quả OR=3,41 (1,20–9,70), aHR 1,25."),
    ("Bệnh nhân KHÔNG được dùng thuốc này.", "Bệnh nhân không được dùng thuốc này."),
])
def test_loi_chuan_chu_dung_chuan(vao, ra):
    assert CTB.chuan_hoa_chu_vn(vao) == ra


@pytest.mark.parametrize("giu", [
    "Cỡ mẫu n=1.000 người (1.000–2.000 lượt).",              # nhóm nghìn — không phải thập phân
    "Xem `cov=0.5` và https://doi.org/10.1000/x.2026-12-04.",   # mã, URL/DOI
    "PMID 36828607, 35014147 là nguồn.",                        # định danh
    "Hướng dẫn ghi “HR 0.85 vs 0.70” nguyên văn.",              # lời trích “…”
    "Bảo hiểm y tế chi trả theo quy định hiện hành.",           # không có gì để đổi
])
def test_loi_khong_dung_vung_bao_ve(giu):
    assert CTB.chuan_hoa_chu_vn(giu) == giu


def test_loi_luy_dang_va_bao_toan_chu():
    goc = ("Nghiên cứu 2026-12-04T05:56:42Z: nhóm A vs B, OR = 2.783 (95% CI 1.53–5.04), p<0.001, ≥18 tuổi, "
           'liều 5mg, "đúng" và KHÔNG PHẢI bỏ qua.')
    mot = CTB.chuan_hoa_chu_vn(goc)
    assert CTB.chuan_hoa_chu_vn(mot) == mot
    assert "(giờ Việt Nam)" in mot and "04/12/2026 12:56" in mot
    assert "OR = 2,783 (95% CI 1,53–5,04)" in mot and "p < 0,001" in mot
    assert not CTB.CANH_BAO_BAO_TOAN


@pytest.mark.parametrize("vao,ra", [
    # số ngay sau nhãn ước lượng (TB-SO-NHAN) — kể cả dạng giống nhóm nghìn «2.783»
    ("OR = 2.783 (95% CI 1.53–5.04)", "OR = 2,783 (95% CI 1,53–5,04)"),
    ("HR 1.25", "HR 1,25"),
    ("aOR=3.41", "aOR=3,41"),
    # khoảng tin cậy trong ngoặc (TB-KHOANG-KTC), có và không có nhãn «95% CI/KTC»
    ("(1.20–9.70)", "(1,20–9,70)"),
    ("(95% KTC 1.2–3.4)", "(95% KTC 1,2–3,4)"),
    # khoảng giống nhóm nghìn (phần lẻ đúng 3 chữ số) không bị đọc nhầm là thập phân
    ("(1.000–2.000)", "(1.000–2.000)"),
])
def test_luot_cuc_bo_doi_so_khi_khong_co_bo_nhan_dien_chung(vao, ra, monkeypatch):
    """Lượt cục bộ (`doi_cuc_bo_an_toan`) là lớp đỡ khi bộ nhận diện chung `quet_dien_sai_kieu` không nạp được
    (`_qdsk()` trả None ⇒ `sua_so_theo_bo_do` trả nguyên dòng). 06/12/2026: test đầu–cuối cũ đi qua lượt số chung nên
    bỏ bước số-sau-nhãn hay bước khoảng-tin-cậy vẫn xanh (đột biến TB-SO-NHAN, TB-KHOANG-KTC sống sót trên CI) — chốt
    này tắt lượt chung để đo đúng hai bước đó, cả trên lượt cục bộ trần lẫn qua cửa ra văn bản."""
    assert CTB.doi_cuc_bo_an_toan(vao) == ra
    monkeypatch.setattr(CTB, "_qdsk", lambda: None)
    cau = f"Kết quả chính: {vao} ở nhóm can thiệp."
    assert CTB.chuan_hoa_chu_vn(cau) == f"Kết quả chính: {ra} ở nhóm can thiệp."


def test_loi_bo_qua_tltk_doan_tieng_anh_va_cot_nguyen_van():
    md = "\n".join([
        "# Đặt vấn đề", "So sánh A vs B tại 2026-01-02.",
        "| Tên bài (nguyên văn) | Ghi chú |", "|---|---|", "| Drug A vs placebo 0.5 mg | nhóm A vs B |",
        "This trial compared drug A vs placebo in adults aged 18 years or older with 0.5 mg daily.",
        "# TÀI LIỆU THAM KHẢO", "1. Smith J. Drug A vs placebo. 2026-01-02.",
    ])
    ra = CTB.chuan_hoa_chu_vn(md).split("\n")
    assert ra[1] == "So sánh A so với B tại 02/01/2026."
    assert ra[4] == "| Drug A vs placebo 0.5 mg | nhóm A so với B |"      # cột nguyên văn giữ, cột khác đổi
    assert ra[5].startswith("This trial compared drug A vs placebo")       # đoạn tiếng Anh giữ quy ước tiếng Anh
    assert ra[7] == "1. Smith J. Drug A vs placebo. 2026-01-02."           # tài liệu tham khảo nguyên văn


def test_van_ban_khong_phai_tieng_viet_giu_nguyen():
    en = "Results: OR 0.85 vs 0.70, p<0.05, enrolled 2026-12-04."
    assert CTB.chuan_hoa_chu_vn(en) == en


# ─────────────────────────────── cửa ra Word ───────────────────────────────
def _tai_lieu():
    d = docx.Document()
    d.add_heading("PHẦN 1. MỤC TIÊU", level=1)
    p = d.add_paragraph()
    p.add_run("Tỷ lệ ").bold = True
    p.add_run('là 0.45 vs nhóm chứng, "đạt" tại 2026-12-04.')
    d.add_paragraph("Tôi KHÔNG đồng ý tham gia.")
    t = d.add_table(rows=2, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Chỉ số", "Trích từ nguồn"
    t.rows[1].cells[0].text, t.rows[1].cells[1].text = "p<0.05", "HR 0.85 vs 0.70 in the trial arm of adults"
    return d


def test_cua_ra_word_doi_chu_giu_dinh_dang_run():
    d = CTB.ap_dinh_dang_tai_lieu(_tai_lieu())
    p = d.paragraphs[1]
    assert p.text == "Tỷ lệ là 0,45 so với nhóm chứng, “đạt” tại 04/12/2026."
    assert p.runs[0].bold and p.runs[0].text == "Tỷ lệ "                 # ranh giới run và định dạng còn nguyên
    assert d.paragraphs[2].text == "Tôi không đồng ý tham gia."
    assert d.tables[0].rows[1].cells[0].text == "p < 0,05"
    assert d.tables[0].rows[1].cells[1].text == "HR 0.85 vs 0.70 in the trial arm of adults"  # cột trích nguồn


def test_cua_ra_word_mau_chinh_thuc_giu_chu_hoa():
    d = CTB.lam_sach_tai_lieu(_tai_lieu(), giu_hoa=True)
    assert d.paragraphs[2].text == "Tôi KHÔNG đồng ý tham gia."              # lời văn của mẫu chính thức
    assert "0,45 so với" in d.paragraphs[1].text                             # vẫn chuẩn hoá số, «vs»


def test_cua_ra_word_luy_dang():
    d = CTB.ap_dinh_dang_tai_lieu(_tai_lieu())
    mot = KTB.chu_docx(d)
    CTB.ap_dinh_dang_tai_lieu(d)
    assert KTB.chu_docx(d) == mot


# ─────────────────────────────── cửa ra trình chiếu ───────────────────────────────
def test_cua_ra_trinh_chieu():
    pptx = pytest.importorskip("pptx")
    from pptx.util import Inches

    prs = pptx.Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[5])
    sl.shapes.title.text = "KHÔNG CÓ XUNG ĐỘT LỢI ÍCH"
    hop = sl.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(1))
    hop.text_frame.text = "Nhóm A vs nhóm B, p<0.05, ngày 2026-12-04, bệnh nhân KHÔNG phải trả phí."
    bang = sl.shapes.add_table(1, 1, Inches(1), Inches(4), Inches(4), Inches(1)).table
    bang.cell(0, 0).text = "OR=3.41"
    CTB.ap_chuan_chu_vn_pptx(prs)
    assert sl.shapes.title.text == "KHÔNG CÓ XUNG ĐỘT LỢI ÍCH"                # tiêu đề viết hoa toàn bộ giữ
    assert hop.text_frame.text == ("Nhóm A so với nhóm B, p < 0,05, ngày 04/12/2026, bệnh nhân không phải trả phí.")
    assert bang.cell(0, 0).text == "OR=3,41"


# ─────────────────────────────── cửa ra hình ───────────────────────────────
def test_luu_hinh_khong_dat_lai_rcparams_cua_bo_goi(tmp_path):
    pytest.importorskip("matplotlib")
    import bieu_do_chung as BDC

    plt = BDC.plt_chuan()
    plt.rcParams["lines.linewidth"] = 2.5
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    ra = BDC.luu(fig, tmp_path / "h.png", dinh_dang=("png",))
    assert ra == [tmp_path / "h.png"] and (tmp_path / "h.png").stat().st_size > 0
    assert plt.rcParams["lines.linewidth"] == 2.5


def test_luu_hinh_ten_nhieu_dau_cham_khong_ghi_de_anh_that(tmp_path):
    """Tên tạm «x.tam-ve-lai.png» (khung_bieu_bang vẽ lại để so) phải ghi ĐÚNG tên đó — không được rơi về «x.png»."""
    pytest.importorskip("matplotlib")
    import bieu_do_chung as BDC

    that = tmp_path / "bieu-do-5-1.png"
    that.write_bytes(b"anh-cu")
    plt = BDC.plt_chuan()
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    tam = tmp_path / "bieu-do-5-1.tam-ve-lai.png"
    ra = BDC.luu(fig, tam, dinh_dang=("png", "pdf"), so_lieu={"n": 1})
    assert ra == [tam, tmp_path / "bieu-do-5-1.tam-ve-lai.pdf", tmp_path / "bieu-do-5-1.tam-ve-lai.json"]
    assert that.read_bytes() == b"anh-cu" and tam.stat().st_size > 0
    # tên không có đuôi ảnh: giữ nguyên phần sau dấu chấm cuối (số hiệu hình «5.1»)
    fig2, ax2 = plt.subplots()
    ax2.plot([0, 1], [1, 0])
    assert BDC.luu(fig2, tmp_path / "hinh-5.1", dinh_dang=("png",)) == [tmp_path / "hinh-5.1.png"]


# ─────────────────────────────── bộ kiểm: phủ mã ───────────────────────────────
_MA_KHONG_CUA = """
import docx
def dung(out):
    doc = docx.Document()
    doc.add_paragraph("x")
    doc.save(out)
"""
_MA_CO_CUA = _MA_KHONG_CUA.replace("    doc.save(out)", "    CTB.ap_dinh_dang_tai_lieu(doc)\n    doc.save(out)")
_MA_CAU_NOI = """
import docx
def _luu(doc):
    CTB.lam_sach_tai_lieu(doc)
def _moi():
    return docx.Document()
def dung(out):
    tai_lieu = _moi()
    _luu(tai_lieu)
    tai_lieu.save(out)
"""


def test_phu_ma_bat_luu_word_di_vong_va_nhan_cau_noi():
    assert [x["ok"] for x in KTB.soi_ma_nguon(_MA_KHONG_CUA, "a.py")] == [False]
    assert [x["ok"] for x in KTB.soi_ma_nguon(_MA_CO_CUA, "a.py")] == [True]
    assert [x["ok"] for x in KTB.soi_ma_nguon(_MA_CAU_NOI, "a.py")] == [True]


def test_phu_ma_cua_ra_phai_dung_truoc_lenh_luu():
    sau = _MA_KHONG_CUA.replace("    doc.save(out)", "    doc.save(out)\n    CTB.ap_dinh_dang_tai_lieu(doc)")
    assert [x["ok"] for x in KTB.soi_ma_nguon(sau, "a.py")] == [False]


def test_phu_ma_bat_savefig_ngoai_cua_ra_hinh_va_pptx():
    hinh = "import matplotlib.pyplot as plt\ndef ve(p):\n    fig, ax = plt.subplots()\n    fig.savefig(p)\n"
    assert [(x["loai"], x["ok"]) for x in KTB.soi_ma_nguon(hinh, "a.py")] == [("hinh", False)]
    assert [x["ok"] for x in KTB.soi_ma_nguon(hinh, "bieu_do_chung.py", la_cua_ra_hinh=True)] == [True]
    pp = "from pptx import Presentation\ndef dung(p):\n    prs = Presentation()\n    prs.save(p)\n"
    assert [(x["loai"], x["ok"]) for x in KTB.soi_ma_nguon(pp, "a.py")] == [("pptx", False)]
    pp_ok = pp.replace("    prs.save(p)", "    CTB.ap_chuan_chu_vn_pptx(prs)\n    prs.save(p)")
    assert [x["ok"] for x in KTB.soi_ma_nguon(pp_ok, "a.py")] == [True]


def test_phu_ma_soi_khuon_script_dang_chuoi():
    khuon = "import sys\nfrom docx import Document\n" + _MA_KHONG_CUA.replace("x", "__STUDY__")
    assert [x["ok"] for x in KTB.soi_khuon(khuon, "k.py::T")] == [False]
    r = 'library(ggplot2)\nggsave("a.png")\n# ggsave("b.png")\n'
    assert [(x["loai"], x["dong"]) for x in KTB.soi_khuon(r, "k.py::R")] == [("hinh_r", 2)]


def test_phu_ma_repo_that_khong_diem_nao_di_vong():
    """Chốt CI: mọi điểm lưu Word/trình chiếu/hình trong tools/ scripts/ app/ (kể cả khuôn script dạng chuỗi) đi qua
    cửa ra chung. Không xanh rỗng: phải tìm thấy đủ các nhóm điểm lưu đã biết."""
    phu = KTB.do_phu_ma()
    assert [x for x in phu if not x["ok"]] == []
    tep = {x["tep"] for x in phu}
    for can in ("tools/ho_so_hdd_bvqy175.py", "tools/ho_so_dtcs_bvqy175.py", "tools/run_g6_auto.py::_RUN_CLI_TEMPLATE",
                "tools/run_g6_auto.py::_CASE_CONTROL_CLI_TEMPLATE", "tools/goi_bao_ve_hoi_dong.py",
                "app/reports/weekly_ebm.py", "tools/bieu_do_chung.py", "tools/md2docx_vn.py"):
        assert can in tep, can
    assert len(phu) >= 30


# ─────────────────────────────── bộ kiểm: đo tài liệu ───────────────────────────────
@pytest.mark.parametrize("rel, lop", [
    ("ho_so_hdd/MAU4_DON.docx", "mau_chinh_thuc"),
    ("DE_CUONG_NOP_HOI_DONG_x.docx", "nop"),
    ("PHAN_BIEN_DE_CUONG_NOP_20261119_x.docx", "van_hanh"),
    ("G1_A2_PROTOCOL_DESIGN_x.docx", "lam_viec"),
    ("qms/luu_tru/G1_A2_v1.docx", "luu_tru"),
    ("KE_HOACH_x.docx", "van_hanh"),
    # bản sao lưu cạnh tệp gốc là lưu trữ (06/12/2026)
    ("G0_A1_PICO_FINER_x.bak-20261120-202126.md", "luu_tru"),
    ("DE_CUONG_NOP_HOI_DONG_x.docx.bak", "luu_tru"),
    ("GOI_BAO_VE_CAU_HOI_x.bak.md", "luu_tru"),
    ("G1_A2_bakery_x.docx", "lam_viec"),
])
def test_phan_lop_tai_lieu(rel, lop):
    assert KTB.lop_tai_lieu(rel) == lop


def test_artifact_md_la_ban_may_doc_do_qua_ban_word(tmp_path):
    """06/12/2026: artifact cổng G<n>_A<m>.md là bản MÁY ĐỌC và nội dung khoá P-13 ⇒ chuẩn trình bày đo trên bản Word
    cùng tên. Hai dòng đầu canh LÝ DO: bộ chấm G3 đọc «0.50» chứ không đọc «0,50» — nếu một ngày bộ chấm nhận cả hai
    thì chốt này đỏ để xét lại ranh giới, không âm thầm giữ ngoại lệ."""
    import g3_quality_gate as G3Q  # noqa: PLC0415
    bang = ("## PHẦN 3 — PHÂN TÍCH ĐỘ NHẠY\n\n| p | d=0,05 | d=0,04 | d=0,03 |\n|---|---|---|---|\n"
            "| 0.50 (cơ sở) | 385 | 601 | 1068 |\n")
    assert G3Q.parse_sensitivity_table(bang)["found"]
    assert not G3Q.parse_sensitivity_table(bang.replace("0.50", "0,50"))["found"]
    md = tmp_path / "G3_A4_SAMPLE_SIZE_x.md"
    md.write_text(bang + "Ngày tính 2026-12-04, KHÔNG làm tròn.\n", encoding="utf-8", newline="\n")
    kq = KTB.do_tep(md, md.name)
    assert kq["khong_do_duoc"] and kq["loi"] == []          # chưa có bản Word ⇒ không đo được, không bao giờ «đạt»
    w = md.with_suffix(".docx")
    d = docx.Document()
    d.add_paragraph("Ngày tính 2026-12-04, tỷ lệ 0.50.")
    d.save(str(w))
    assert KTB.do_tep(md, md.name) is None                   # có bản Word ⇒ đo bản Word …
    assert KTB.do_tep(w, w.name)["loi"]                      # … và bản Word bị đo đủ luật của lớp làm việc
    nop = tmp_path / "DE_CUONG_NOP_HOI_DONG_x.md"
    nop.write_text("Ngày tính 2026-12-04.\n", encoding="utf-8", newline="\n")
    assert KTB.do_tep(nop, nop.name)["loi"]                  # .md lớp nộp vẫn đo trực tiếp


def test_trich_word_theo_cau_truc():
    d = docx.Document()
    d.add_heading("Chương 1", level=1)
    p = d.add_paragraph("BMI ≥ 25 kg/m")
    p.add_run("2").font.superscript = True
    d.add_paragraph("Tài liệu tham khảo")
    t = d.add_table(rows=2, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "A", "B"
    t.rows[1].cells[0].text = "x"
    t.rows[1].cells[1].paragraphs[0].text = "dòng 1"
    t.rows[1].cells[1].add_paragraph("dòng 2")
    assert KTB.chu_docx(d).split("\n") == [
        "# Chương 1", "BMI ≥ 25 kg/m²", "## Tài liệu tham khảo", "| A | B |", "|---|---|", "| x | dòng 1 |",
        "|  | dòng 2 |"]


def test_bo_do_cung_quy_tac_voi_cua_ra():
    chu = "\n".join([
        "Hội đồng chất vấn: “giữ tiêu chí ≥2 lượt khám, ước lượng CAO hơn”.",
        "Adult outpatients aged ≥18 years attending the clinic were included in the study sample.",
        'Packages: statsmodels (cov_type="HC0").',
        "Nhóm A có ≥2 lượt khám.",
    ])
    loi = KTB.ap_luat(chu, ("K11",))
    assert len(loi) == 1 and loi[0].startswith("K11 dòng 4:")   # chỉ dòng văn xuôi tiếng Việt của hệ bị báo


def test_mau_chinh_thuc_bo_luat_chu_hoa():
    chu = "Tôi KHÔNG đồng ý tham gia nghiên cứu."
    assert KTB.ap_luat(chu, ("K11",)) and not KTB.ap_luat(chu, ("K11-hoa",))


def test_do_tep_sau_cua_ra_khong_con_loi_chu(tmp_path):
    q = tmp_path / "G1_A2_x.docx"
    d = docx.Document()
    d.add_paragraph('Nhóm A vs B, tỷ lệ 0.45, "đạt" tại 2026-12-04, liều 5mg, p<0.05.')
    d.save(str(q))
    assert KTB.do_tep(q, q.name)["loi"]
    d = CTB.ap_dinh_dang_tai_lieu(docx.Document(str(q)))
    d.save(str(q))
    assert KTB.do_tep(q, q.name)["loi"] == []


# ─────────────────────────────── bộ chấm không báo giả ───────────────────────────────
def test_bo_cham_khong_bao_gia_so_dinh_danh_va_cot_pmid_doi():
    import kiem_de_cuong_nop_hoi_dong as K

    assert not [x for x in K.loi_k11("Liên hệ: điện thoại 0912345678; CCCD 001234567890.") if "5 chữ số" in x]
    bang = "| PMID/DOI | Tiêu đề |\n|---|---|\n| 42723263 | Nghiên cứu cắt ngang |"
    assert not [x for x in K.loi_k11(bang) if "5 chữ số" in x]
    assert [x for x in K.loi_k11("Có 25462 người tham gia.") if "5 chữ số" in x]   # số đếm thật vẫn bị bắt


def test_cua_ra_khong_doi_chu_so():
    """Bảo toàn: mọi chữ số giữ nguyên (chỉ đổi dấu, khoảng trắng, thứ tự ngày); chữ cái chỉ đổi đúng «vs» ⇒
    «so với»."""
    goc = "Tỷ lệ 0.45 vs 0.30, p<0.05, n=1.000, ngày 2026-12-04, OR=3.41 (1.20–9.70)."
    ra = CTB.chuan_hoa_chu_vn(goc)
    so = lambda s: Counter(c for c in s if c.isdigit())  # noqa: E731
    assert so(ra) == so(goc)
    assert _khung(ra) - _khung("so với") == _khung(goc) - _khung("vs")


# ─────────────────────────────── ngoặc lồng · cửa ra Markdown · ô kiểm mẫu chính thức ───────────────────────────────
def test_ngoac_long_ngoai_kep_trong_don():
    """«…«x»…» từng thành “…“x”…” (hai lớp một kiểu); chuẩn chính tả: lớp ngoài “…”, lớp trong ‘…’."""
    goc = "Hội đồng hỏi: «Vì sao chọn «mô tả có phân tích» mà không chọn bệnh–chứng?» rồi kết luận."
    ra = CTB.chuan_hoa_chu_vn(goc)
    assert ra == "Hội đồng hỏi: “Vì sao chọn ‘mô tả có phân tích’ mà không chọn bệnh–chứng?” rồi kết luận."
    assert CTB.chuan_hoa_chu_vn(ra) == ra
    # dấu đóng thừa ở độ sâu 0 vẫn là ngoặc đóng kép; hai cặp liền nhau không bị coi là lồng
    assert CTB.chuan_hoa_chu_vn("Mục «A» và «B» của đề cương.") == "Mục “A” và “B” của đề cương."
    assert CTB.chuan_hoa_chu_vn("Chữ thừa» ở cuối câu của đề cương.") == "Chữ thừa” ở cuối câu của đề cương."
    # bộ sinh đã tự đổi «» ⇒ “” trước cửa ra (đề cương nộp, 06/12): vẫn nhận ra lớp trong
    assert (CTB.chuan_hoa_chu_vn("Kinh phí “nguồn “tự túc” của khoa” cấp.")
            == "Kinh phí “nguồn ‘tự túc’ của khoa” cấp.")
    assert CTB.chuan_hoa_chu_vn('Câu "a" và "b" của đề cương.') == "Câu “a” và “b” của đề cương."


def test_luu_md_ghi_ban_chuan_xuong_dong_lf(tmp_path):
    p = tmp_path / "GOI_BAO_VE_CAU_HOI_x.md"
    ra = CTB.luu_md(p, "# Câu hỏi\n\nNgày 2026-12-04, tỷ lệ 0.45 vs 0.30 «đạt».\n")
    assert ra == p
    b = p.read_bytes()
    assert b"\r\n" not in b
    assert b.decode("utf-8") == "# Câu hỏi\n\nNgày 04/12/2026, tỷ lệ 0,45 so với 0,30 “đạt”.\n"


def test_cli_md_chay_kho_roi_ap_dung(tmp_path, capsys):
    p = tmp_path / "README_GOI_NOP_x.md"
    goc = "Hồ sơ nộp ngày 2026-12-04 gồm «bản thảo» và «thư gửi».\n"
    p.write_text(goc, encoding="utf-8", newline="\n")
    assert CTB.main(["--md", str(p)]) == 1          # chạy khô: báo có dòng cần đổi, không ghi
    assert p.read_text(encoding="utf-8") == goc
    assert CTB.main(["--md", str(p), "--ap-dung"]) == 0
    assert p.read_text(encoding="utf-8") == "Hồ sơ nộp ngày 04/12/2026 gồm “bản thảo” và “thư gửi”.\n"
    assert CTB.main(["--md", str(p)]) == 0          # đã đúng chuẩn ⇒ mã 0
    assert CTB.main(["--md", str(tmp_path / "khong-co.md")]) == 2
    capsys.readouterr()


def test_cua_ra_word_giu_o_kiem_bieu_mau():
    """Phiếu đăng ký BVQY175 từng ra «☒ … [ ]» (☐ bị đổi, ☒ giữ), trang ký thống kê viên gói khuôn SAP mất ô kiểm —
    cả hai cửa ra Word giữ nguyên ô kiểm biểu mẫu; văn bản thuần (Markdown) vẫn đổi như cũ."""
    assert CTB.lam_sach_van_ban("CHỦ NHIỆM: ☒  THAM GIA: ☐", giu_o_kiem=True) == "CHỦ NHIỆM: ☒  THAM GIA: ☐"
    assert CTB.lam_sach_van_ban("Việc: ☐ chưa làm") == "Việc: [ ] chưa làm"   # tài liệu hệ dựng: vẫn đổi như cũ
    d = docx.Document()
    d.add_paragraph("ĐĂNG KÝ CHỦ NHIỆM NHIỆM VỤ: ☒\t\tĐĂNG KÝ THAM GIA THỰC HIỆN NHIỆM VỤ: ☐")
    CTB.lam_sach_tai_lieu(d, giu_hoa=True)
    t = d.paragraphs[0].text
    assert t.count("☒") == 1 and t.count("☐") == 1 and "[ ]" not in t
    d2 = docx.Document()
    d2.add_paragraph("Thống kê viên: ☐ Đồng ý")
    d2.add_table(rows=1, cols=1).cell(0, 0).text = "☐ Sửa — nội dung sửa:"
    CTB.ap_dinh_dang_tai_lieu(d2)
    assert d2.paragraphs[0].text == "Thống kê viên: ☐ Đồng ý"
    assert d2.tables[0].cell(0, 0).text == "☐ Sửa — nội dung sửa:"


_GHI_MD_THO = '''
def sinh(p, van):
    p.write_text(van, encoding="utf-8")
'''
_GHI_MD_CUA_RA = '''
import json
def sinh(p, van, q):
    CTB.luu_md(p, van)
    q.write_text(json.dumps({"a": 1}), encoding="utf-8")
'''

_GHI_MD_LAN = '''
def sinh(p, van, q):
    CTB.luu_md(p, van)
    q.write_text(van + "phụ lục", encoding="utf-8")
'''


def test_phu_ma_ghi_md_nguoi_doc():
    assert KTB.soi_ghi_md(_GHI_MD_THO, "a.py", "sinh")["ok"] is False
    assert KTB.soi_ghi_md(_GHI_MD_CUA_RA, "a.py", "sinh")["ok"] is True       # JSON qua write_text vẫn được
    assert KTB.soi_ghi_md(_GHI_MD_LAN, "a.py", "sinh")["ok"] is False        # có cửa ra mà vẫn còn một lệnh ghi thô
    vang = KTB.soi_ghi_md(_GHI_MD_CUA_RA, "a.py", "ham_da_doi_ten")
    assert vang["ok"] is False and "không thấy hàm" in vang["ly_do"]           # đổi tên ⇒ không đo được ≠ đạt
    phu = KTB.do_phu_ma()
    md = {(x["tep"], x["ham"]) for x in phu if x["loai"] == "md"}
    assert md == set(KTB.BO_GHI_MD_NGUOI_DOC)


# ─────────────────── cửa ra và bộ đo dùng CHUNG bộ nhận diện số (06/12/2026) ───────────────────
# Đo Word dựng lại của C1a: cửa ra cũ (bốn mẫu số hẹp) để sót «±3.1», «1.09–1.20», «DE = 1.39», «n=137881» mà bộ đo vẫn
# bắt; bộ nhận diện thì báo giả «CC BY 4.0», «(trước ghi 2.3», dãy PMID không nhãn, «Không có (None)».
_CAM_BAT = ("dấu chấm thập phân", "nhóm nghìn", "số thập phân dùng dấu chấm", "giá trị rỗng")


def _loi_so(chu: str) -> list:
    return [x for x in KTB.ap_luat(chu, ("K11", "K22")) if any(k in x for k in _CAM_BAT)]


@pytest.mark.parametrize("vao, ra", [
    ("Sai số biên ≈ ±3.1 điểm phần trăm.", "Sai số biên ≈ ±3,1 điểm phần trăm."),
    ("OR nhỏ nhất phát hiện được 1.09–1.20 cho mỗi 15 phút.", "OR nhỏ nhất phát hiện được 1,09–1,20 cho mỗi 15 phút."),
    ("N tối thiểu 630, hệ số thiết kế 1.39.", "N tối thiểu 630, hệ số thiết kế 1,39."),
    ("Cắt ngang hồi cứu (n=137881 lượt).", "Cắt ngang hồi cứu (n=137.881 lượt)."),
    ("| 1.1 | Tỷ lệ 0.45 trong nhóm |", "| 1.1 | Tỷ lệ 0,45 trong nhóm |"),
])
def test_cua_ra_sua_dung_so_bo_do_bat(vao, ra):
    assert _loi_so(vao)                                   # bộ đo bắt bản gốc …
    assert CTB.chuan_hoa_chu_vn(vao) == ra                # … cửa ra sửa đúng chỗ đó …
    assert _loi_so(ra) == [] and CTB.chuan_hoa_chu_vn(ra) == ra   # … bộ đo hết bắt, luỹ đẳng


@pytest.mark.parametrize("giu", [
    "PMID 32244937 đọc toàn văn PMC (CC BY 4.0); mục 2.2 ngày 17/10/2026.",
    "Giả thuyết dẫn mục 2.4.2 (trước ghi 2.3 — mục thiết kế).",
    "Lấy nốt qua connector PubMed (E-utilities), 35/35 bản ghi): 16307633, 16162387, 7612579",
    "Phiên bản 1.5 của đề cương; có 1.298 người tham gia.",
    "| Phiên bản đề cương | 1.0 |",
])
def test_bo_nhan_dien_so_khong_bao_gia_nen_cua_ra_khong_doi(giu):
    assert _loi_so(giu) == []
    assert CTB.chuan_hoa_chu_vn(giu) == giu


def test_q5_cap_song_ngu_khong_phai_gia_tri_rong():
    import quet_dien_sai_kieu as QDSK  # noqa: PLC0415
    assert QDSK.quet("Trường 6, Secondary sponsor(s) (nếu có):\nKhông có (None)") == []
    assert QDSK.quet("Nhà tài trợ phụ: None")                       # rỗng máy thật vẫn bị bắt


def test_cua_ra_word_luot_so_theo_dong_bang_giu_run_ma_va_cot_dinh_danh():
    d = docx.Document()
    p = d.add_paragraph("Cỡ mẫu theo ")
    p.add_run("G3_A4").font.name = CTB.FONT_MA_NGUON
    p.add_run(" — hệ số thiết kế 1.39, n=137881 lượt.")
    t = d.add_table(rows=2, cols=3)
    for j, x in enumerate(("Mục", "PMID", "Kết quả")):
        t.rows[0].cells[j].text = x
    for j, x in enumerate(("1.1", "28690831", "tỷ lệ 0.45 (n=137881)")):
        t.rows[1].cells[j].text = x
    CTB.ap_dinh_dang_tai_lieu(d)
    assert p.text == "Cỡ mẫu theo G3_A4 — hệ số thiết kế 1,39, n=137.881 lượt."
    assert p.runs[1].text == "G3_A4"                                    # run mã giữ nguyên
    assert [c.text for c in t.rows[1].cells] == ["1.1", "28690831", "tỷ lệ 0,45 (n=137.881)"]
    CTB.ap_dinh_dang_tai_lieu(d)                                        # luỹ đẳng
    assert [c.text for c in t.rows[1].cells] == ["1.1", "28690831", "tỷ lệ 0,45 (n=137.881)"]
    assert _loi_so(KTB.chu_docx(d)) == []
