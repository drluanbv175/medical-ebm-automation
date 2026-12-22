"""22/12/2026 — bộ hồ sơ nộp Hội đồng không có trang trắng, bìa gọn một trang, khối ký không bị cắt.

Đo trên PDF xuất từ Word thật: bìa Quyển 1 rớt dòng «TP. HỒ CHÍ MINH, 2026» sang trang hai; Mẫu 6 có ba trang trắng;
đề cương BTM có hai trang trắng trước phụ lục; đơn miễn đồng thuận rớt dòng ký; «Ngày://» không có chỗ ghi; số di động
mất số 0 đầu. Kiểm hành vi trên tệp Word dựng ra."""
from __future__ import annotations

import sys
from pathlib import Path

import docx
import pytest
from docx.enum.text import WD_BREAK, WD_COLOR_INDEX
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ho_so_nguon_chung_20261122 as TNC  # noqa: E402

HDD = TNC.HDD
CTB, M2D = HDD.CTB, HDD.M2D


def _ngat(p) -> None:
    p.add_run().add_break(WD_BREAK.PAGE)


def _so_ngat(d) -> int:
    return sum(b.get(qn("w:type")) == "page" for b in d.element.body.iter(qn("w:br")))


def test_ngat_trang_rieng_dua_vao_doan_sau_va_bo_dong_trong():
    d = docx.Document()
    d.add_paragraph("Hết phần năm")
    for _ in range(9):
        d.add_paragraph()
    _ngat(d.add_paragraph())
    d.add_paragraph("PHẦN SÁU")
    p = d.add_paragraph()
    _ngat(p)
    p.add_run("Ý KIẾN CỦA CHỦ TỊCH")
    assert CTB.ngat_trang_vao_doan(d) == 2
    assert [q.text for q in d.paragraphs] == ["Hết phần năm", "PHẦN SÁU", "Ý KIẾN CỦA CHỦ TỊCH"]
    assert [bool(q.paragraph_format.page_break_before) for q in d.paragraphs] == [False, True, True]
    assert _so_ngat(d) == 0


def test_ngat_trang_sau_chu_va_truoc_bang_giu_nguyen():
    d = docx.Document()
    p = d.add_paragraph("Chữ đứng trước")
    _ngat(p)
    d.add_paragraph("Sau")
    _ngat(d.add_paragraph())
    d.add_table(rows=1, cols=1)
    assert CTB.ngat_trang_vao_doan(d) == 0 and _so_ngat(d) == 2


def test_doan_ngat_phan_khong_bi_xoa():
    d = docx.Document()
    d.add_paragraph("Phần đầu")
    d.add_section()
    _ngat(d.add_paragraph())
    d.add_paragraph("PHỤ LỤC")
    assert CTB.ngat_trang_vao_doan(d) == 1
    assert len(list(d.element.body.iter(qn("w:sectPr")))) == 2


def test_de_cuong_khong_con_ngat_trang_rieng_truoc_phu_luc(tmp_path):
    md = "# TỔNG QUAN\n\nĐoạn văn.\n\n---\n\n# PHỤ LỤC A\n\nNội dung.\n"
    M2D.markdown_to_docx(md, tmp_path / "x.docx", khuon_bvqy175=True)
    d = docx.Document(str(tmp_path / "x.docx"))
    pl = next(p for p in d.paragraphs if p.text == "PHỤ LỤC A")
    assert pl.paragraph_format.page_break_before and _so_ngat(d) == 0


def _bia(ten: str, so_trong: int = 13):
    d = docx.Document()
    for t in ("BỆNH VIỆN QUÂN Y 175", ten, "Đơn vị chủ trì: Khoa Khám bệnh", *[""] * so_trong, "TP. HỒ CHÍ MINH, 2026"):
        d.add_paragraph(t)
    return d


def test_bia_bo_dung_so_dong_trong_bang_so_dong_ten_dai_them():
    mau = HDD._tong_so_dong(_bia("TÊN ĐỀ TÀI"))
    d = _bia("THỰC TRẠNG PHÁT HIỆN VÀ ĐIỀU TRỊ BẢO VỆ THẬN Ở NGƯỜI BỆNH NGOẠI TRÚ TẠI KHOA KHÁM BỆNH " * 2)
    them = HDD._tong_so_dong(d) - mau
    assert them >= 3
    assert HDD.giu_bia_mot_trang(d, mau) == them
    assert sum(not p.text for p in d.paragraphs) == 13 - them


def test_bia_luon_giu_mot_dong_trong_va_ten_ngan_khong_doi():
    d = _bia("TÊN RẤT DÀI " * 60, so_trong=3)
    HDD.giu_bia_mot_trang(d, 3)
    assert [bool(p.text) for p in d.paragraphs][-2:] == [False, True]
    assert HDD.giu_bia_mot_trang(_bia("TÊN ĐỀ TÀI"), HDD._tong_so_dong(_bia("TÊN ĐỀ TÀI"))) == 0


def test_cua_ra_bieu_mau_ap_ngat_trang_va_cho_ghi_ngay():
    d = docx.Document()
    d.add_paragraph("Ngày://")
    d.add_paragraph("Ngày: 22/12/2026")
    _ngat(d.add_paragraph())
    d.add_paragraph("Ý KIẾN CỦA TRƯỞNG KHOA").runs[0].font.highlight_color = WD_COLOR_INDEX.YELLOW
    HDD._cua_ra(d)
    assert not list(d.element.body.iter(qn("w:highlight")))  # nền vàng «điền vào đây» của mẫu
    assert d.paragraphs[0].text == "Ngày: ……/……/………" and d.paragraphs[1].text == "Ngày: 22/12/2026"
    assert d.paragraphs[2].paragraph_format.page_break_before and _so_ngat(d) == 0


def test_don_mien_dong_thuan_khoi_ky_va_de_muc_khong_tach_trang(tmp_path):
    HDD.dung_mien_icf(tmp_path / "m.docx", {"mien_icf": {"ten_de_tai": "Đề tài giả", "cam_ket": ["bảo mật"]}})
    ps = docx.Document(str(tmp_path / "m.docx")).paragraphs
    ket = next(i for i, p in enumerate(ps) if p.text.startswith("Kính đề nghị"))
    assert len(ps) - ket == 5 and all(p.paragraph_format.keep_with_next for p in ps[ket:-1])
    assert all(p.paragraph_format.keep_with_next for p in ps if p.text[:2] in {"1.", "2.", "5.", "6.", "7."})
    assert not next(p for p in ps if p.text.startswith("– bảo mật")).paragraph_format.keep_with_next


@pytest.mark.parametrize("vao,ra", [("0912000000", "0912000000"), ("0012345", "0012345"), ("385000", "385.000"),
                                    ("+84 912000000", "+84 912000000"),
                                    ("|0912000000|385000|", "|0912000000|385.000|")])
def test_so_dien_thoai_va_ma_bat_dau_bang_0_khong_bi_nhom_nghin(vao, ra):
    assert CTB.sua_so_theo_bo_do(vao) == ra
    d = docx.Document()
    d.add_paragraph("Đoạn tiếng Việt để cửa ra nhận đúng ngôn ngữ của tài liệu.")
    d.add_paragraph(vao)
    HDD._cua_ra(d)
    assert d.paragraphs[1].text == ra


def test_de_muc_in_dam_khong_nam_le_cuoi_trang(tmp_path):
    md = "# PHỤ LỤC A\n\n**PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU**\n\nTôi đã đọc.\n\n**Đậm** rồi chữ thường.\n"
    M2D.markdown_to_docx(md, tmp_path / "x.docx", khuon_bvqy175=True)
    giu = {p.text: bool(p.paragraph_format.keep_with_next) for p in docx.Document(str(tmp_path / "x.docx")).paragraphs}
    assert giu["PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU"] and not giu["Tôi đã đọc."] and not giu["Đậm rồi chữ thường."]
