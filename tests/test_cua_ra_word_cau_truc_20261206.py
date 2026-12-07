"""Chốt hồi quy CẤU TRÚC của cửa ra Word chung (06/12/2026).

Bác sĩ 06/12/2026: «Các tài liệu thuộc cổng đã khoá đã đạt chuẩn thì giữ lại còn nữa chưa chuẩn hãy theo luật trình
bày qua phiên bản mới». Dựng lại Word artifact của hai đề tài thật lộ bốn lỗi mà bộ đo chữ không thấy (xanh giả):
đề mục không mang cấp (Mục lục `TOC \\o \\u` của đề cương nộp hội đồng cập nhật ra RỖNG), dòng ghi chú «>» trần,
dấu «`» của mã, ô «[ ]/[x]», khung vẽ bằng ký tự thành «------»; và nguyên nhân gốc: mỗi cổng G0–G9 có bộ dựng Word
RIÊNG in nguyên ký hiệu Markdown. Kiểm:
  · `md2docx_vn` — đề mục mang cấp; mã in phông mã, không «`» (kể cả mã lồng trong đậm/nhãn, dấu lẻ); ghi chú trống;
    nối dòng ngắt cứng giữa câu; ô việc; khối rào ```bash / khối chữ có khung; đường kẻ dài;
  · `chuan_trinh_bay` — đoạn có run mã vẫn được chuẩn chữ trên CẢ đoạn, chữ trong mã giữ nguyên;
  · `kiem_trinh_bay_nghien_cuu.loi_cau_truc_word` — W1 (đề mục mang cấp, Mục lục rỗng) + W2 (dấu vết Markdown);
  · mọi bộ sinh cổng G0–G9 ra Word qua MỘT cửa ra `xuat_docx_chuan.xuat_word` và đạt W1/W2.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

docx = pytest.importorskip("docx")

import chuan_trinh_bay as CTB  # noqa: E402
import kiem_trinh_bay_nghien_cuu as KTB  # noqa: E402
import md2docx_vn as M2D  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402


def _dung(tmp_path: Path, md: str, khuon: bool = False):
    out = tmp_path / "x.docx"
    M2D.markdown_to_docx(md, out, khuon_bvqy175=khuon)
    return docx.Document(str(out))


def _cap(p) -> str | None:
    ppr = p._p.pPr
    el = ppr.find(qn("w:outlineLvl")) if ppr is not None else None
    return el.get(qn("w:val")) if el is not None else None


def _doan(d, chua: str):
    return [p for p in d.paragraphs if chua in p.text]


# ─────────────────────────────── md2docx_vn ───────────────────────────────
def test_de_muc_mang_cap_muc_luc_thay_duoc(tmp_path):
    d = _dung(tmp_path, "# Tiêu đề chính\n\n## Mục một\n\n### Tiểu mục\n\nĐoạn thân bài.\n")
    assert [_cap(_doan(d, t)[0]) for t in ("Tiêu đề chính", "Mục một", "Tiểu mục")] == ["0", "1", "2"]
    assert _cap(_doan(d, "Đoạn thân bài")[0]) is None
    assert KTB.loi_cau_truc_word(d) == []


def test_ky_hieu_canh_bao_va_dat_theo_nguon_chuan(tmp_path):
    """⚠/✅ trong Word theo MỘT nguồn chuẩn `chuan_trinh_bay._THAY_KY_HIEU` («[Lưu ý]», «[Đạt]») — trước đây
    md2docx tự thay bằng ký hiệu riêng, lệch với Markdown/HTML của cùng tài liệu."""
    d = _dung(tmp_path, "# Kết quả\n\n⚠️ Thận trọng khi suy thận.\n\n✅ Đã đối chiếu nguồn.\n")
    van = "\n".join(p.text for p in d.paragraphs)
    assert "[Lưu ý]" in van and "[Đạt]" in van, van
    assert "⚠" not in van and "✅" not in van


def test_khuon_tieu_de_muc_luc_khong_tu_liet_ke(tmp_path):
    md = ("BỆNH VIỆN QUÂN Y 175\n\n# MỤC LỤC\n\n- 1. Đặt vấn đề\n\n---\n\n# CHƯƠNG 1. ĐẶT VẤN ĐỀ\n\n"
          "## 1.1. Lý do\n\nĐoạn.\n")
    d = _dung(tmp_path, md, khuon=True)
    assert "TOC \\o" in d.element.body.xml
    assert _cap(_doan(d, "MỤC LỤC")[0]) is None
    assert _cap(_doan(d, "CHƯƠNG 1")[0]) == "0" and _cap(_doan(d, "1.1. Lý do")[0]) == "1"
    assert not [x for x in KTB.loi_cau_truc_word(d) if x.startswith("W1")]


def test_ma_noi_dong_phong_ma_khong_dau_va_chuan_chu_ca_doan(tmp_path):
    md = ('Bệnh nhân KHÔNG ghi vào `study_meta.json → gate_params` mà "đúng chỗ"; **đã ghi `ma_hai`** và '
          "lọc khung bằng `[─-╿]`; [CẦN XÁC NHẬN `MASS::polr`] còn dấu ` lẻ.\n")
    d = _dung(tmp_path, md)
    runs = [r for p in d.paragraphs for r in p.runs]
    assert not any("`" in r.text for r in runs), [r.text for r in runs]
    ma = {r.text: r for r in runs if r.font.name == M2D.FONT_MA}
    # Chữ trong mã giữ NGUYÊN VĂN (regex «[─-╿]» không bị gỡ ký tự khung) — TRỪ mũi tên: luật chung «→» thành «đến»
    # của bác sĩ (17/10/2026) áp cho mọi Word cổng, kể cả trong mã (07/12/2026; bản 06/12 lỡ giữ «→»).
    assert set(ma) == {"study_meta.json đến gate_params", "ma_hai", "MASS::polr", "[─-╿]"}, set(ma)
    assert ma["ma_hai"].font.bold and not ma["study_meta.json đến gate_params"].font.italic
    chu = d.paragraphs[0].text
    assert "không ghi" in chu and "“đúng chỗ”" in chu                         # chuẩn chữ vẫn chạy trên cả đoạn
    assert KTB.loi_cau_truc_word(d) == []



def test_ma_co_chi_so_dung_san_tach_run_chi_so_that(tmp_path):
    d = _dung(tmp_path, "Mô hình `postStratify(nₕ, x²)` trong R.\n")
    ma = [(r.text, bool(r.font.subscript), bool(r.font.superscript)) for p in d.paragraphs for r in p.runs
          if r.font.name == M2D.FONT_MA]
    assert ma == [("postStratify(n", False, False), ("h", True, False), (", x", False, False), ("2", False, True),
                  (")", False, False)], ma

def test_ghi_chu_trong_khong_in_va_noi_dong_ngat_cung(tmp_path):
    md = ("> Dòng đầu của ghi chú để bác sĩ\n> viết tiếp câu.\n>\n> Đoạn hai `a →\n> b` xong.\n\n"
          "Câu thường bị ngắt\nở giữa dòng.\n\nDòng riêng\nViết hoa là dòng riêng.\n")
    d = _dung(tmp_path, md)
    chu = [p.text for p in d.paragraphs if p.text.strip()]
    assert ">" not in [c.strip() for c in chu]
    assert any("để bác sĩ viết tiếp câu." in c for c in chu)
    assert any(r.text == "a đến b" and r.font.name == M2D.FONT_MA for p in d.paragraphs for r in p.runs)
    assert "Câu thường bị ngắt ở giữa dòng." in chu
    assert "Dòng riêng" in chu and "Viết hoa là dòng riêng." in chu            # dòng mở bằng chữ hoa không nối
    assert KTB.loi_cau_truc_word(d) == []


def test_o_viec_khoi_rao_va_duong_ke(tmp_path):
    md = ("- [x] Đã xong\n- [ ] Chưa xong\n[ ] Ô trần\n\n```\n┌──────────┐\n│ Ưu tiên 1 │\n├──────────┤\n"
          "│ Lý do: x │\n└──────────┘\n☐ Tài liệu 1\n---\n```\n\n```bash\npython tools/x.py --study \"a\"\n```\n\n"
          + "-" * 40 + "\n\nHết.\n")
    d = _dung(tmp_path, md)
    chu = [p.text.strip() for p in d.paragraphs if p.text.strip()]
    assert {"■ Đã xong", "□ Chưa xong", "□ Ô trần", "Ưu tiên 1", "Lý do: x", "□ Tài liệu 1"} <= set(chu), chu
    assert not [c for c in chu if "```" in c or "┌" in c or "│" in c or c.startswith("---")]
    lenh = [r for p in d.paragraphs for r in p.runs if r.font.name == M2D.FONT_MA]
    assert [r.text for r in lenh] == ['python tools/x.py --study "a"']          # lệnh nguyên văn, ngoặc thẳng
    assert KTB.loi_cau_truc_word(d) == []


def test_chuan_bi_dong_khong_noi_trong_rao_va_sau_dong_rao():
    vao = ["```", "dòng một", "dòng hai", "```", "tiếp sau rào", "# Đề", "chữ thường sau đề"]
    assert M2D.chuan_bi_dong(vao) == vao


# ─────────────────────────────── chuan_trinh_bay ───────────────────────────────
def test_doan_co_run_ma_van_chuan_chu_ca_doan_giu_nguyen_ma():
    d = docx.Document()
    p = d.add_paragraph()
    p.add_run('Bệnh nhân KHÔNG dùng "thuốc" theo ')
    r = p.add_run('a → "b"')
    r.font.name = "Consolas"
    p.add_run(" như đã ghi.")
    CTB.ap_chuan_chu_vn_tai_lieu(d)
    assert p.runs[0].text == "Bệnh nhân không dùng “thuốc” theo "
    assert p.runs[1].text == 'a → "b"'


# ─────────────────────────────── bộ đo W1/W2 ───────────────────────────────
def test_w1_w2_bat_word_dung_tho():
    from docx.shared import Pt

    d = docx.Document()
    r = d.add_paragraph().add_run("TIÊU ĐỀ KHÔNG CẤP")
    r.font.bold, r.font.size = True, Pt(16)
    for t in ("> ghi chú", "xem `x`", "chữ **đậm**", "[ ] việc", "# đề mục", "─" * 20):
        d.add_paragraph(t)
    loi = KTB.loi_cau_truc_word(d)
    assert [x for x in loi if x.startswith("W1")], loi
    w2 = " ".join(x for x in loi if x.startswith("W2"))
    for ten in ("«>»", "«`»", "«**»", "«[ ]»", "«#»", "khung vẽ"):
        assert ten in w2, (ten, loi)


def test_w1_muc_luc_rong_va_run_ma_khong_bi_bat(tmp_path):
    d = _dung(tmp_path, "BÌA\n\n# MỤC LỤC\n\n- x\n\n---\n\n# CHƯƠNG 1. ĐẶT VẤN ĐỀ\n\nĐoạn `ma`.\n", khuon=True)
    assert KTB.loi_cau_truc_word(d) == []
    for p in d.paragraphs:                                                       # gỡ cấp ⇒ Mục lục rỗng
        ppr = p._p.pPr
        if ppr is not None and ppr.find(qn("w:outlineLvl")) is not None:
            ppr.remove(ppr.find(qn("w:outlineLvl")))
    assert any("Mục lục RỖNG" in x for x in KTB.loi_cau_truc_word(d))


def test_do_tep_ap_w_cho_ban_he_dung_khong_ap_mau_chinh_thuc(tmp_path):
    d = docx.Document()
    d.add_paragraph("> dấu vết")
    q = tmp_path / "G0_A1_X.docx"
    d.save(str(q))
    assert any(x.startswith("W2") for x in KTB.do_tep(q, "G0_A1_X.docx")["loi"])          # làm việc
    assert any(x.startswith("W2") for x in KTB.do_tep(q, "DE_CUONG_NOP_X.docx")["loi"])    # nộp
    assert KTB.lop_tai_lieu("ho_so_hdd/MAU.docx") == "mau_chinh_thuc"
    assert not any(x.startswith("W") for x in KTB.do_tep(q, "ho_so_hdd/MAU.docx")["loi"])  # mẫu cơ quan giữ nguyên



def test_bo_do_bo_qua_chu_trong_run_ma(tmp_path):
    """Run mã không mang «`» trong Word ⇒ bộ đo bọc lại «`…`» để luật K bỏ qua như khi đo bản Markdown."""
    out = tmp_path / "G4_A5_X.docx"
    M2D.markdown_to_docx("Đặt ngưỡng `alpha = 0.05` và hằng `KHONG_DOI` trong mã.\n", out)
    assert KTB.do_tep(out, out.name)["loi"] == []

# ─────────────────────── mọi cổng qua MỘT cửa ra Word ───────────────────────
_MD_CONG = ("# A — TIÊU ĐỀ ARTIFACT\n> Ghi chú `ma` để bác sĩ\n> đọc tiếp.\n>\n> Cần bác sĩ kiểm chứng.\n\n"
            "## Mục\n- [x] việc xong\n\n| Cột | Giá trị |\n|---|---|\n| a | 1 |\n")
_CONG = [  # (mô-đun, hàm, kiểu gọi)
    ("run_g0_auto", "export_docx", "thu_muc"), ("run_g1_auto", "export_docx_g1", "thu_muc"),
    ("run_g2_auto", "export_docx_g2", "thu_muc"), ("run_g3_auto", "write_docx", "tep"),
    ("run_g4_auto", "write_docx", "tep"), ("run_g5_auto", "write_docx", "tep"),
    ("run_g6_auto", "write_docx", "tep"), ("run_g8_auto", "export_docx", "thu_muc"),
    ("run_g9_auto", "export_docx_g9", "thu_muc"),
]


@pytest.mark.parametrize("mo_dun, ham, kieu", _CONG)
def test_moi_cong_ra_word_qua_cua_ra_chung(tmp_path, monkeypatch, mo_dun, ham, kieu):
    m = importlib.import_module(mo_dun)
    import xuat_docx_chuan as XDC

    goi = []
    goc = XDC.xuat_word
    monkeypatch.setattr(XDC, "xuat_word", lambda md, duong: goi.append(duong) or goc(md, duong))
    if kieu == "thu_muc":
        ra = getattr(m, ham)(_MD_CONG, "PYTEST-CUA-RA", tmp_path)
    else:
        ra = getattr(m, ham)(_MD_CONG, tmp_path / "PYTEST-CUA-RA.docx")
    assert ra and len(goi) == 1, f"{mo_dun}.{ham} không đi qua xuat_docx_chuan.xuat_word"
    d = docx.Document(str(goi[0]))
    assert KTB.loi_cau_truc_word(d) == []
    assert len(d.tables) == 1 and any(_cap(p) == "0" for p in d.paragraphs)


def test_w3_bo_do_bat_mui_ten_con_trong_ma(tmp_path):
    """W3 (07/12/2026): Word có «→» trong run phông mã ⇒ bộ đo báo — luật chung «→» thành «đến» (bác sĩ 17/10/2026) áp
    cho mọi Word cổng, kể cả trong mã; luật K bỏ qua run mã nên trước đây «→» trong mã xanh giả."""
    from docx import Document
    d = Document()
    p = d.add_paragraph("Đã ghi trong ")
    r = p.add_run("study_meta.json → gate_params.G0")
    r.font.name = M2D.FONT_MA
    w3 = [x for x in KTB.loi_cau_truc_word(d) if x.startswith("W3")]
    assert len(w3) == 1 and "study_meta.json" in w3[0], w3
    r.text = "study_meta.json đến gate_params.G0"
    assert not [x for x in KTB.loi_cau_truc_word(d) if x.startswith("W3")]
