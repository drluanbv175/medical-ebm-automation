"""Số mũ, số chú thích và bộ kiểm trình bày của hệ nghiên cứu (27/12/2026).

Lời bác sĩ 27/12/2026: «số chú thích hoặc số mũ đôi phải đúng chuẩn định dạng»; «Tất cả vấn đề chỉnh bày phải đúng chuẩn
định dạng,đúng chuẩn tất cả cho cả hệ nghiên cứu y khoa và chứng cứ y khoa cho thực hành lâm sàng».

Ba phần: (1) đọc bài giữ số mũ («10⁹/L», không phải «109/L»); (2) cửa ra viết đúng số mũ và không sửa số mục; (3) bộ
kiểm bắt đúng lỗi, không báo nhầm. Lúc đo hai đề tài thật, 962 lỗi thì quá nửa là báo nhầm: cột vị trí «2.2», gói câu
hỏi nội bộ, phụ lục của Thông tư. Mỗi luật có mẫu phải bắt và mẫu không được bắt.

Phép thử đầy đủ của `tools/so_mu.py` ở repo gốc: `tools/test_so_mu_20261227.py`.
"""
from __future__ import annotations

import html
import io
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import chuan_trinh_bay as C  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as K  # noqa: E402
import kiem_trinh_bay_nghien_cuu as TB  # noqa: E402
import md2docx_vn as MD  # noqa: E402
import quet_dien_sai_kieu as Q  # noqa: E402
import so_mu as SM  # noqa: E402


# ─────────────────────────────── 1. Đọc bài ───────────────────────────────
def _pdf(lenh: str) -> bytes:
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    w = pypdf.PdfWriter()
    trang = w.add_blank_page(width=612, height=792)
    phong = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                              NameObject("/BaseFont"): NameObject("/Helvetica")})
    trang[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): phong})})
    st = DecodedStreamObject()
    st.set_data(lenh.encode("latin-1"))
    trang[NameObject("/Contents")] = w._add_object(st)
    bo = io.BytesIO()
    w.write(bo)
    return bo.getvalue()


LENH = ("BT /F1 10 Tf 72 700 Td (Platelets below 50 x 10) Tj /F1 6.5 Tf 4 Ts (9) Tj 0 Ts /F1 10 Tf "
        "(/L were eligible.) Tj /F1 6.5 Tf 4 Ts (12) Tj 0 Ts /F1 10 Tf ( Patients gave consent.) Tj ET")
XML = ("<article><body><p>Platelets below 50 × 10<sup>9</sup>/L were eligible.<sup>12</sup> Patients gave consent."
       "</p></body></article>")


def test_doc_pdf_xml_giu_so_mu(tmp_path):
    import chep_toan_van_tltk as CT
    import doc_toan_van as DT
    import kiem_so_lieu_toan_van as KS
    (tmp_path / "a.pdf").write_bytes(_pdf(LENH))
    (tmp_path / "a.xml").write_text(XML, encoding="utf-8", newline="\n")
    chu = {"kiem_so_lieu_toan_van (PDF)": KS._van_pdf(tmp_path / "a.pdf"),
           "kiem_so_lieu_toan_van (XML)": KS._van_xml(tmp_path / "a.xml"),
           "chep_toan_van_tltk": CT.doc_pdf(tmp_path / "a.pdf")[1], "doc_toan_van": DT._van_ban(tmp_path / "a.xml")}
    for ten, s in chu.items():
        assert re.search(r"50 [x×] 10⁹/L were eligible\.¹² Patients", re.sub(r"\s+", " ", s)), ten


def test_doc_tung_doan_theo_kieu_trich_dan_cua_ca_bai(tmp_path):
    """Số cách chữ một khoảng trắng («in RA 22. We») chỉ là số chú thích khi cả bài trích dẫn bằng số mũ: xét riêng
    từng đoạn thì không biết được, nên ba nơi đọc từng đoạn phải tính kiểu trích dẫn trên cả bài."""
    import doi_chieu_nguon_g0 as DC
    import kiem_so_lieu_toan_van as KS
    import kiem_trich_dan_toan_van as KT
    p = tmp_path / "PMID-1_PMC1.xml"
    p.write_text('<article><body><p>fell.<xref ref-type="bibr">1</xref></p><p>in RA <xref ref-type="bibr">22</xref>. '
                 'We</p></body></article>', encoding="utf-8", newline="\n")
    for ten, van in (("kiem_trich_dan_toan_van", KT.van_pmc_xml(p)), ("doi_chieu_nguon_g0", DC._van_pmc_xml(p)),
                     ("kiem_so_lieu_toan_van", KS._van_xml(p))):
        assert "fell.¹" in van and "in RA²². We" in van, f"{ten}: {van}"


def test_abstract_pubmed_va_ten_bai_crossref_giu_so_mu():
    from app.sources.pubmed import _full_text
    from app.sources.rss_feed import _bo_the
    the = "<AbstractText>eGFR below 60 mL/min/1.73 m<sup>2</sup>, 10<sup>9</sup>/L, <i>P</i> = 0.03</AbstractText>"
    assert _full_text(ET.fromstring(the)) == "eGFR below 60 mL/min/1.73 m², 10⁹/L, P = 0.03"
    assert _full_text(None) == ""
    assert _bo_the("Platelets &lt;50 × 10<sup>9</sup>/L").startswith("Platelets &lt;50 × 10⁹/L")


@pytest.mark.parametrize("vao,ra", [
    ("<p>Below 50 × 10<sup>9</sup>/L, HbA<sub>1c</sub> 7%, HR 0.85<sup>20</sup></p>",
     "Below 50 × 10⁹/L, HbA1c 7%, HR 0.85²⁰"),
    # Europe PMC mã hoá thẻ hai lần trong tên bài
    ("Value of &lt;sup&gt;18&lt;/sup&gt;F-FDG in <i>H. pylori</i>", "Value of ¹⁸F-FDG in H. pylori"),
    ("eGFR &lt;60 mL/min/1.73 m2, I2 = 45%", "eGFR <60 mL/min/1.73 m², I² = 45%"),
    ("the 1<sup>st</sup> visit, BioFire<sup>®</sup>", "the 1st visit, BioFire®"),
    ("eGFR <90 and >30 mL/min, IL-1 and I2 groups", "eGFR <90 and >30 mL/min, IL-1 and I2 groups"),
])
def test_ban_ghi_tu_moi_nguon_giu_so_mu(vao, ra):
    """Trước 27/12/2026 kho ứng viên có 561 tóm tắt bài mất số mũ và 24 tên bài hiện thẻ «<sup>» thô."""
    import kiem_noi_dung_trich_dan as KN

    from app.social.content import _clean
    from app.sources.guideline_lanes import sach_van_ban
    from app.utils.text import clean_text
    assert clean_text(vao) == clean_text(vao, structured=False) == _clean(vao) == ra
    assert clean_text(ra) == ra, "làm sạch lần nữa phải không đổi gì thêm"
    assert sach_van_ban(html.unescape(vao)) == ra
    if "<sup>st" not in vao and "&lt;sup" not in vao:
        assert KN._bo_the(vao) == ra


def test_ten_bai_co_so_mu_van_la_mot_bai():
    from app.services.normalization import normalized_title_key
    khoa = normalized_title_key
    assert khoa("Obesity (BMI ≥30 kg/m²) and ¹⁸F-FDG") == khoa("Obesity (BMI ≥30 kg/m2) and 18F-FDG")


def test_tach_cau_tieu_chuan_khi_so_chu_thich_dung_sau_dau_cham():
    import doi_chieu_nguon_g0 as DC
    van = ("Methods. Adults aged 18 years or older with type 2 diabetes for at least 12 months were eligible for the "
           "study.¹² We recorded blood pressure at every visit.")
    cau = DC.cau_tieu_chuan(van)
    assert any("eligible" in x for x in cau) and not any("blood pressure" in x for x in cau)


def test_tu_khoa_khong_dinh_so_chu_thich():
    import kiem_trich_dan_toan_van as KT
    assert KT._tu_dai("metformin¹² reduced mortality") == {"metformin", "reduced", "mortality"}


def test_moi_noi_doc_bai_deu_qua_bo_doc_giu_so_mu():
    """`extract_text()` của PDF và `itertext()` của XML làm phẳng số mũ. Chỗ nào thật sự không cần số mũ thì ghi
    «bh215-mien: lý do» ở chính dòng đó hoặc dòng ngay trên."""
    sai = []
    for p in sorted([*(ROOT / "tools").glob("*.py"), *(ROOT / "app").rglob("*.py"), *(ROOT / "scripts").glob("*.py")]):
        if p.name == "so_mu.py" or p.name.startswith("test_"):
            continue
        dong = p.read_text(encoding="utf-8").split("\n")
        for i, d in enumerate(dong):
            if re.search(r"\.(?:extract_text|itertext)\(", d.split("#")[0]) and "`" not in d:
                if "bh215-mien:" not in d and "bh215-mien:" not in dong[i - 1]:
                    sai.append(f"{p.relative_to(ROOT).as_posix()}:{i + 1}")
    assert not sai, "đọc bài mà làm mất số mũ, dùng so_mu.chu_trang / so_mu.chu_xml: " + ", ".join(sai)


# ─────────────────────────────── 2. Cửa ra ───────────────────────────────
@pytest.mark.parametrize("vao, ra", [
    ("Chỉ số khối cơ thể từ 30 kg/m2 trở lên", "Chỉ số khối cơ thể từ 30 kg/m² trở lên"),
    ("Tiểu cầu dưới 50 × 109/L", "Tiểu cầu dưới 50 × 10⁹/L"),
    ("Mức dị biệt I2 = 45%", "Mức dị biệt I² = 45%"),
    ("eGFR dưới 60 mL/phút/1,73 m2", "eGFR dưới 60 mL/phút/1,73 m²"),
])
def test_cua_ra_viet_dung_so_mu(vao, ra):
    assert C.chuan_hoa_chu_vn(vao) == ra
    assert C.chuan_hoa_chu_vn(ra) == ra, "chạy lại phải không đổi gì thêm"


def _chi_so_tren(doc) -> list:
    return [r.text for p in doc.paragraphs for r in p.runs if r.font.superscript]


def test_word_in_so_mu_bang_chi_so_tren_that(tmp_path):
    docx = pytest.importorskip("docx")
    (tmp_path / "a.md").write_text("# Tiêu chuẩn\n\nTiểu cầu dưới 50 × 10^9/L, BMI 30 kg/m2.\n\n① Bước một\n",
                                   encoding="utf-8", newline="\n")
    MD.convert_markdown_file(tmp_path / "a.md", tmp_path / "a.docx")
    doc = docx.Document(str(tmp_path / "a.docx"))
    van = "\n".join(p.text for p in doc.paragraphs)
    assert _chi_so_tren(doc) == ["9", "2"] and "109/L" in van and "^" not in van
    assert "(1) Bước một" in van, "Times New Roman không có số khoanh tròn"


BANG_VI_TRI = ("| Mục STROBE | Nội dung | Vị trí trong bản thảo |\n|---|---|---|\n"
               "| 4 | Thiết kế, tỷ lệ 2.5% | 2.2 |\n| 5 | Bối cảnh | 4.1–4.3 |\n")


def test_cot_vi_tri_la_so_muc_khong_phai_so_thap_phan():
    """«2.2» ở cột vị trí là số mục của bài: bộ kiểm không báo, cửa ra không đổi thành «2,2»; cột khác vẫn đổi."""
    ra = C.chuan_hoa_chu_vn(BANG_VI_TRI)
    assert "| 2.2 |" in ra and "| 4.1–4.3 |" in ra and "2,5%" in ra
    loi = Q.quet(BANG_VI_TRI)
    assert len([x for x in loi if x.startswith("Q4")]) == 1 and "2.5" in "".join(loi) and "2.2" not in "".join(loi)
    assert not Q.quet(ra)


def test_cot_vi_tri_trong_word_cung_giu_so_muc(tmp_path):
    docx = pytest.importorskip("docx")
    (tmp_path / "a.md").write_text("# Bảng kiểm\n\n" + BANG_VI_TRI, encoding="utf-8", newline="\n")
    MD.convert_markdown_file(tmp_path / "a.md", tmp_path / "a.docx")
    o = [c.text for b in docx.Document(str(tmp_path / "a.docx")).tables for h in b.rows for c in h.cells]
    assert "2.2" in o and "4.1–4.3" in o and any("2,5%" in x for x in o)


BANG_ACCORD = ("| Mục | Nội dung yêu cầu | Trạng thái |\n|---|---|---|\n| I1 | Introduction | đã báo cáo |\n"
               "| I2 | Introduction | đã báo cáo |\n| I3 | Introduction | không áp dụng |\n")


@pytest.mark.parametrize("vao, ra", [
    (BANG_ACCORD, BANG_ACCORD), ("mục I2 của ACCORD", "mục I2 của ACCORD"),
    ("ACCORD I2: mục đích", "ACCORD I2: mục đích"),
    ("| Kết cục | I2 | I2 |", "| Kết cục | I² | I² |"), ("|  | I2 | p |", "|  | I² | p |"),
    ("| I2 | 45% |", "| I² | 45% |"), ("giá trị I2 của phân tích gộp", "giá trị I² của phân tích gộp")])
def test_ma_muc_i2_cua_bang_kiem_khong_phai_thong_ke(vao, ra):
    """27/12/2026: bảng kiểm ACCORD có mục I1, I2, I3; bộ kiểm báo «I2» viết dính nên kịch bản đồng thuận Delphi đỏ."""
    assert SM.chuan_ky_hieu(vao) == ra
    assert (ra != vao) == any("số mũ viết dính" in (K.loi_so_do(d) or "") for d in vao.splitlines())


def test_ma_muc_i2_trong_ban_word_giu_nguyen(tmp_path):
    docx = pytest.importorskip("docx")
    (tmp_path / "a.md").write_text("# Bảng kiểm ACCORD\n\n" + BANG_ACCORD, encoding="utf-8", newline="\n")
    MD.convert_markdown_file(tmp_path / "a.md", tmp_path / "a.docx")
    doc = docx.Document(str(tmp_path / "a.docx"))
    assert "I2" in [c.text for b in doc.tables for h in b.rows for c in h.cells]
    assert not [r.text for b in doc.tables for h in b.rows for c in h.cells for q in c.paragraphs for r in q.runs
                if r.font.superscript], "mã mục I2 không được thành chữ I kèm số mũ 2"


@pytest.mark.parametrize("ten, la", [
    ("Vị trí", True), ("Vị trí trong bản thảo", True), ("**Vị trí (mục, trang)**", True),
    ("Vị trí gãy xương", False), ("Vị trí 95% CI", False), ("Giá trị", False)])
def test_ten_cot_vi_tri(ten, la):
    assert Q.la_cot_vi_tri(ten) is la


def test_loi_trich_dai_giu_nguyen_tung_chu():
    """Lời trích biên bản dài hơn 400 ký tự từng mất vùng bảo vệ: chữ và số trong lời trích bị sửa."""
    trich = "“Hội đồng KHÔNG yêu cầu bổ sung; tỷ lệ 12.5% là phù hợp" + ", ghi vào biên bản" * 30 + " ngày 2026-11-15”"
    assert len(trich) > 450
    assert trich in C.chuan_hoa_chu_vn(f"Thư ký ghi {trich} và tỷ lệ 3.5%.")
    assert "3,5%" in C.chuan_hoa_chu_vn(f"Thư ký ghi {trich} và tỷ lệ 3.5%.")


# ─────────────────────────────── 3. Bộ kiểm ───────────────────────────────
@pytest.mark.parametrize("dong, bat", [
    ("| 1.5–2.5 | Mô tả |", True), ("| 4.1–4.3 | Mô tả |", False), ("| 2.6.1, 2.6.4 | Mô tả |", False),
    ("| 1.1 — Tiêu đề | Mô tả |", False), ("| Tỷ lệ | 4.2% |", True),
])
def test_day_so_muc_o_dau_o_khac_khoang_so_do(dong, bat):
    loi = [x for x in Q.quet(f"| Mục | Nội dung |\n|---|---|\n{dong}\n") if x.startswith("Q4")]
    assert bool(loi) is bat, loi


def test_khoang_so_do_doi_ca_hai_dau():
    van = "| Khoảng | Mức |\n|---|---|\n| 1.5–2.5 | vừa |\n"
    assert "| 1,5–2,5 |" in C.chuan_hoa_chu_vn(van)


@pytest.mark.parametrize("cau, bat", [
    ("Danh mục thuốc nêu ở Phụ lục I.", True),
    ("Danh mục theo Thông tư số 43/2024/TT-BYT, Phụ lục I, mục 2.", False),
    ("Mẫu theo Nghị định 13/2023/NĐ-CP, Phụ lục II.", False),
])
def test_phu_luc_cua_van_ban_phap_quy_khong_phai_phu_luc_cua_bai(cau, bat):
    van = f"# BÀI\n\n## 2. PHƯƠNG PHÁP\n\n{cau}\n\n## 4. BÀN LUẬN\n\nCâu bàn luận.\n"
    assert bool([x for x in Q._q6_ban_thao(van) if "phụ lục" in x[1].lower()]) is bat


@pytest.mark.parametrize("dong, bat", [
    ("Theo phiếu đề xuất của hệ thống", True), ("Phiếu đề xuất nhiệm vụ khoa học", False),
    ("Phiếu đề xuất được trình bày không quá 04 trang", False),
    ("Kết quả ở G0_KHOANG_TRONG", True), ("Tệp gửi kèm: MAU_TRICH_SO_LIEU.csv", False),
    ("So sánh với; sau đó phân tích", True), ("theo yêu cầu của (thay cho) người tài trợ", False),
    ("Đoạn này do AI soạn", True),
])
def test_dau_vet_soan_thao(dong, bat):
    assert bool(K.loi_k8(dong)) is bat


def test_khai_bao_dung_tri_tue_nhan_tao_theo_icmje_khong_phai_loi():
    noi = "phần tổng quan do AI soạn, tác giả đã đọc và sửa toàn bộ."
    assert not K.loi_k8("Khai báo sử dụng trí tuệ nhân tạo: " + noi) and K.loi_k8("Ghi chú: " + noi)


def test_ngay_trong_ma_xac_nhan_khong_phai_ngay_iso():
    assert not K._NGAY_ISO_RE.search("PI:PI-VIDU-01:2026-01-15:0123456789ab")
    assert K._NGAY_ISO_RE.search("Duyệt ngày 2026-11-15: đạt") and K._NGAY_ISO_RE.search("ngày 2026-11-15.")


@pytest.mark.parametrize("cau, bat", [
    ("mức dị biệt I2 = 45%", True), ("tiểu cầu 50 × 109/L", True), ("chỉ số 30 kg/m²", False),
    ("vitamin B2 và nhánh I2", False)])
def test_bo_kiem_bao_so_mu_viet_dinh(cau, bat):
    loi = K.loi_so_do(cau) or ""
    assert loi.startswith("số mũ viết dính") is bat, loi
    assert not bat or K.la_loi_so_do(f"K11 dòng 3: {loi}")


@pytest.mark.parametrize("rel, lop", [
    ("tap_chi/README_NOP.md", "noi_bo"), ("tap_chi/Bai-bao.md", "nop"), ("SOP_DO_HUYET_AP.md", "nop"),
    ("SOP_X_QUYET_DINH_20260101.md", "luu_tru"), ("_sao_luu/x/Bai-bao.md", "luu_tru"),
    ("ho_so_hdd/MAU_01.docx", "mau_chinh_thuc"), ("G3_A4_x.docx", "lam_viec"),
])
def test_lop_theo_ten(rel, lop):
    assert TB.lop_tai_lieu(rel) == lop


@pytest.mark.parametrize("dau, lop", [
    ("# Bộ câu hỏi bảo vệ\n\nTài liệu nội bộ của nhóm tác giả.", "noi_bo"),
    ("# Hướng dẫn\n\nBản này KHÔNG nộp.", "noi_bo"), ("# Hướng dẫn\n\nkhông nộp Hội đồng", "noi_bo"),
    ("**BẢN CŨ — ĐÃ THAY BẰNG DE_CUONG_NOP_X.md**", "luu_tru"),
    ("# Đề cương\n\nNgười bệnh không nộp phí nghiên cứu.", "nop"),
    ("# Đề cương\n" + "\n".join(f"dòng {i}" for i in range(20)) + "\nTài liệu nội bộ", "nop"),
])
def test_lop_theo_loi_tu_khai(dau, lop):
    assert TB.lop_theo_chu("nop", dau) == lop


def test_noi_bo_van_do_chu_va_so_chi_mien_dau_vet_may():
    assert "K11" in TB.LUAT_THEO_LOP["noi_bo"] and "K8" not in TB.LUAT_THEO_LOP["noi_bo"]


def test_dong_gach_dien_tay_khong_phai_khung_ve():
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("________________")
    assert not [x for x in TB.loi_cau_truc_word(doc) if "khung vẽ" in x]
    doc.add_paragraph("══════════════")
    assert [x for x in TB.loi_cau_truc_word(doc) if "khung vẽ" in x]


def test_ma_dien_phieu_chi_mien_o_phieu_thu_thap(tmp_path):
    for ten in ("PHIEU_THU_THAP_X.md", "SOP_X.md"):
        (tmp_path / ten).write_text("# Phiếu\n\nGhi nhom_tuoi = 1 khi đủ tiêu chuẩn.\n", encoding="utf-8", newline="\n")
    loi = {ten: TB.do_tep(tmp_path / ten, ten)["loi"] for ten in ("PHIEU_THU_THAP_X.md", "SOP_X.md")}
    assert not loi["PHIEU_THU_THAP_X.md"]
    assert [x for x in loi["SOP_X.md"] if "mã biến trong văn xuôi" in x]


# ─────────────────────────────── 4. Chuẩn hoá cả đề tài ───────────────────────────────
SAI = "# Quy trình đo\n\nChỉ số khối cơ thể từ 30 kg/m2, tỷ lệ 12.5%, đo ngày 2026-11-15.\n"


@pytest.fixture()
def de_tai(tmp_path):
    pytest.importorskip("docx")
    goc = tmp_path / "exports" / "DT"
    (goc / "_sao_luu").mkdir(parents=True)
    for ten in ("SOP_DO.md", "G3_A4_CO_MAU.md", "_sao_luu/SOP_DO.md"):
        (goc / ten).write_text(SAI, encoding="utf-8", newline="\n")
    import docx
    doc = docx.Document()
    doc.add_heading("Quy trình đo", 1)
    doc.add_paragraph("Chỉ số khối cơ thể từ 30 kg/m2, tỷ lệ 12.5%, đo ngày 2026-11-15.")
    doc.save(str(goc / "SOP_DO.docx"))
    doc.save(str(goc / "G3_A4_CO_MAU.docx"))
    doc.add_paragraph("Câu bác sĩ thêm thẳng trong Word.")
    (goc / "SOP_TAY.md").write_text(SAI, encoding="utf-8", newline="\n")
    doc.save(str(goc / "SOP_TAY.docx"))
    return goc


def _anh(goc: Path) -> dict:
    return {p.relative_to(goc).as_posix(): p.read_bytes() for p in sorted(goc.rglob("*")) if p.is_file()}


def test_chay_kho_khong_ghi_gi(de_tai, capsys):
    truoc = _anh(de_tai)
    assert C.main(["--study", "DT", "--exports-root", str(de_tai.parent)]) == 1
    assert _anh(de_tai) == truoc and "chưa ghi gì" in capsys.readouterr().out


def test_ap_dung_co_sao_luu_va_chi_dung_tep_viet_tay(de_tai):
    truoc = _anh(de_tai)
    assert TB.do_tep(de_tai / "G3_A4_CO_MAU.docx", "G3_A4_CO_MAU.docx")["loi"], "mẫu thử phải có lỗi để đo"
    kq = {x[0]: x for x in C.ap_de_tai(de_tai, ap_dung=True)}
    sau = _anh(de_tai)
    assert set(kq) == {"SOP_DO.md", "SOP_DO.docx", "SOP_TAY.md", "SOP_TAY.docx"}
    assert "30 kg/m², tỷ lệ 12,5%, đo ngày 15/11/2026" in sau["SOP_DO.md"].decode("utf-8")
    assert kq["SOP_DO.md"][2] == 0 and kq["SOP_DO.docx"][2] == 0
    for ten in ("G3_A4_CO_MAU.md", "G3_A4_CO_MAU.docx", "_sao_luu/SOP_DO.md"):
        assert sau[ten] == truoc[ten], "artifact cổng và bản lưu không thuộc diện sửa"
    luu = {ten.split("/", 2)[2]: b for ten, b in sau.items() if ten.startswith("_sao_luu/trinh_bay_")}
    assert luu == {t: truoc[t] for t in ("SOP_DO.md", "SOP_DO.docx", "SOP_TAY.md")}


def test_khong_de_ban_word_da_sua_tay(de_tai):
    truoc = (de_tai / "SOP_TAY.docx").read_bytes()
    kq = {x[0]: x for x in C.ap_de_tai(de_tai, ap_dung=True)}
    assert (de_tai / "SOP_TAY.docx").read_bytes() == truoc
    assert "bản Word có chữ mà .md không có" in kq["SOP_TAY.docx"][3] and "thẳng" in kq["SOP_TAY.docx"][3]


def test_chay_lai_khong_con_gi_de_sua(de_tai):
    C.ap_de_tai(de_tai, ap_dung=True)
    truoc = _anh(de_tai)
    con = [x for x in C.ap_de_tai(de_tai, ap_dung=True) if not x[3]]
    assert not con and _anh(de_tai) == truoc


def test_ma_de_tai_sai_bao_loi(de_tai):
    assert C.main(["--study", "KHONG_CO", "--exports-root", str(de_tai.parent)]) == 2


def test_bang_ky_hieu_dung_chung():
    assert C._SM is SM and MD.so_mu is SM and K.so_mu is SM
