"""22/12/2026 — biểu mẫu Word nộp Hội đồng Đạo đức phải mở được bằng Word và đúng dạng mẫu gốc của bệnh viện.

Mẫu 4–7 được đổi từ .doc sang .docx bằng `textutil` của macOS: thuộc tính ngày thiếu `xsi:type` nên Word báo «Word found
unreadable content»; tên thẻ có gạch nối làm mất thụt dòng; bảng chữ ký hai cột bị rơi. Bộ kiểm cũ chỉ đọc bằng
python-docx nên vẫn báo «Sạch». Đo bằng Word 16.118 thật: chỉ thiếu `xsi:type` là đủ để không mở được."""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import docx
import pytest
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Twips

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ho_so_nguon_chung_20261122 as TNC  # noqa: E402

HDD, STUDY = TNC.HDD, TNC.STUDY
CTB = HDD.CTB
de_tai = TNC.de_tai  # dùng lại đề tài giả đủ nguồn

TRAI = ("Thủ trưởng đơn vị chủ trì", "(Ký tên, đóng dấu)", "(CB, VC, NV")
PHAI = ("TP.HCM, ngày", "Chủ nhiệm đề tài", "(Ký và ghi rõ họ tên)")
DON = ["BỘ QUỐC PHÒNG\tCỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", "BỆNH VIỆN QUÂN Y 175\tĐộc lập – Tự do – Hạnh phúc",
       "ĐƠN XIN ĐÁNH GIÁ ĐẠO ĐỨC", "Hồ sơ gửi kèm", "", "Thay mặt nhóm nghiên cứu, tôi xin cam kết.", "",
       "Thủ trưởng đơn vị chủ trì", "(Ký tên, đóng dấu)", "(CB, VC, NV BVQY 175 miễn xác nhận cơ quan)", "",
       "TP.HCM, ngày  tháng  năm 20…", "Chủ nhiệm đề tài", "(Ký và ghi rõ họ tên)", "", "", "Qui chế tổ chức"]


def _lam_hong(tep: Path) -> None:
    """Đưa tệp về đúng dạng `textutil` ghi ra: thiếu xsi:type, thẻ `w:sz-cs`, thuộc tính `w:first-line`."""
    with zipfile.ZipFile(tep) as z:
        phan = {n: z.read(n) for n in z.namelist()}
    cot = phan["docProps/core.xml"].replace(b' xsi:type="dcterms:W3CDTF"', b"")
    assert cot != phan["docProps/core.xml"]
    than = phan["word/document.xml"].replace(b"<w:szCs ", b"<w:sz-cs ").replace(b'w:hanging="360"',
                                                                                 b'w:first-line="-360"')
    than = than.replace(b'w:firstLine="300"', b'w:first-line="300"')
    phan.update({"docProps/core.xml": cot, "word/document.xml": than})
    with zipfile.ZipFile(tep, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in phan.items():
            z.writestr(n, b)


@pytest.fixture()
def tep_hong(tmp_path: Path) -> Path:
    d = docx.Document()
    for lui in (-360, 300):
        p = d.add_paragraph()
        p.paragraph_format.first_line_indent = Twips(lui)
        r = p.add_run("Dòng của mẫu")
        r._r.get_or_add_rPr().append(HDD.OxmlElement("w:szCs"))
        r._r.rPr.find(qn("w:szCs")).set(qn("w:val"), "26")
    tep = tmp_path / "mau.docx"
    d.save(str(tep))
    _lam_hong(tep)
    return tep


def test_nhan_ra_goi_word_khong_mo_duoc(tep_hong: Path, tmp_path: Path) -> None:
    loi = " · ".join(CTB.loi_goi_word(tep_hong))
    assert "xsi:type" in loi and "'created', 'modified'" in loi
    assert "['first-line', 'sz-cs']" in loi
    rac = tmp_path / "rac.docx"
    rac.write_bytes(b"khong phai zip")
    assert CTB.loi_goi_word(rac) == ["không đọc được gói Word (BadZipFile)"]


def test_cua_ra_chung_va_goi_word_va_giu_thut_dong(tep_hong: Path) -> None:
    d = docx.Document(str(tep_hong))
    CTB.lam_sach_tai_lieu(d, giu_hoa=True)
    d.save(str(tep_hong))
    assert CTB.loi_goi_word(tep_hong) == []
    sau = docx.Document(str(tep_hong))
    treo, thut = (p._p.pPr.find(qn("w:ind")) for p in sau.paragraphs)
    assert (treo.get(qn("w:hanging")), treo.get(qn("w:firstLine"))) == ("360", None), "thụt âm phải thành dòng treo"
    assert (thut.get(qn("w:firstLine")), thut.get(qn("w:hanging"))) == ("300", None)
    assert sau.element.body.findall(f".//{qn('w:szCs')}"), "cỡ chữ của mẫu phải còn"
    assert CTB.va_goi_word(sau) == 0, "tệp đúng chuẩn thì không đụng"


def _don(dong: list[str]):
    d = docx.Document()
    for t in dong:
        d.add_paragraph(t)
    return d


def test_khoi_ky_hai_cot_nhu_mau_goc_va_khong_le_trang() -> None:
    d = _don(DON)
    for p in d.paragraphs[7:14]:
        p.paragraph_format.left_indent = Twips(354)
    assert HDD.dan_khoi_ky(d, TRAI, PHAI) is True
    (bang,) = d.tables
    trai, phai = bang.rows[0].cells
    assert [p.text for p in trai.paragraphs] == DON[7:10]
    assert [p.text for p in phai.paragraphs] == DON[11:14] + [""] * 4, "phải chừa chỗ ký tên"
    assert all(p.paragraph_format.left_indent is None for p in trai.paragraphs)
    assert bang.rows[0]._tr.trPr.find(qn("w:cantSplit")) is not None
    than = d.paragraphs
    assert [p.text for p in than] == DON[:7] + ["Qui chế tổ chức"], "đoạn trống quanh khối ký phải bỏ"
    assert [p.paragraph_format.keep_with_next for p in than[:7]] == [None] * 3 + [True] * 4
    assert bang._tbl.getprevious() is than[6]._p


def test_thieu_nhan_ky_thi_khong_dung_gi() -> None:
    d = _don([t for t in DON if not t.startswith("Chủ nhiệm đề tài")])
    truoc = [p.text for p in d.paragraphs]
    assert HDD.dan_khoi_ky(d, TRAI, PHAI) is False
    assert not d.tables and [p.text for p in d.paragraphs] == truoc


def test_tieu_ngu_tach_hai_ve_bang_moc_can_giua() -> None:
    d = _don(DON)
    assert HDD.dan_tieu_ngu(d) == 2
    for p in d.paragraphs[:2]:
        moc = list(p.paragraph_format.tab_stops)
        assert [m.alignment for m in moc] == [WD_TAB_ALIGNMENT.CENTER] * 2 and moc[0].position < moc[1].position
        assert p.text.startswith("\tB") and p.text.count("\t") == 2
    assert HDD.dan_tieu_ngu(d) == 0, "chạy lại không thêm mốc"


def test_de_muc_va_dong_ky_khong_le_cuoi_trang() -> None:
    d = docx.Document()
    for t, dam in (("4(m) Qui trình báo cáo", True), ("", False), ("Trả lời.", False), ("4(n) không đậm", False),
                   ("Bộ môn ______  Ngày __", True), ("(Ký và ghi rõ họ tên)", False)):
        d.add_paragraph().add_run(t).bold = dam or None
    assert HDD.giu_de_muc_cung_trang(d) == 2
    assert [p.paragraph_format.keep_with_next for p in d.paragraphs] == [True, True, None, None, True, None]


def test_cau_tra_loi_khong_mang_thut_treo_cua_mau() -> None:
    p = docx.Document().add_paragraph("chỗ trống")
    p.paragraph_format.first_line_indent = Twips(-1000)
    HDD.ghi_nhieu_dong(p, "Câu trả lời dài.")
    assert p.text == "Câu trả lời dài." and p.paragraph_format.first_line_indent is None


def test_mau_4_va_5_dung_khoi_ky_tu_mau_that_dang_textutil(tmp_path: Path) -> None:
    mau, ra = tmp_path / "m4.docx", tmp_path / "r4.docx"
    _don(DON[:4] + [" FORMCHECKBOX \tCác tài liệu, văn bản có giá trị về mặt khoa học", "\t"] + DON[4:]).save(str(mau))
    nk = HDD._NhatKyMau("don")
    HDD.dung_don_mau4(mau, ra, {"don_mau4": {"ho_so_kem_theo": {"tai_lieu_khac": ["Tài liệu A", "Tài liệu B"]}}},
                      "day_du", nk)
    d = docx.Document(str(ra))
    assert len(d.tables) == 1 and d.paragraphs[0].text.startswith("\tBỘ")
    assert not [p for p in d.paragraphs if p.text and not p.text.strip()], "dòng kẻ viết tay phải bỏ khi đã ghi tên"
    assert sum("Tài liệu " in p.text for p in d.paragraphs) == 2
    mau5, ra5 = tmp_path / "m5.docx", tmp_path / "r5.docx"
    _don(["1. Họ và tên:", "Năm bắt đầu - kết thúc", "TP.Hồ Chí Minh, ngày", "CƠ QUAN - NƠI  LÀM VIỆC CỦA",
          "(Xác nhận và đóng dấu)", "(CBVC, SV, HV Bệnh viện", "CHỦ NHIỆM,", "(Họ tên và chữ ký)", ""]).save(str(mau5))
    HDD.dung_ly_lich(mau5, ra5, {"ho_ten": "Người Giả"}, HDD._NhatKyMau("ly_lich"))
    (bang,) = docx.Document(str(ra5)).tables
    assert [c.paragraphs[0].text for c in bang.rows[0].cells] == ["CƠ QUAN - NƠI  LÀM VIỆC CỦA", "CHỦ NHIỆM,"]


def test_kiem_ho_so_do_khi_word_khong_mo_duoc(de_tai, capsys) -> None:
    goc = de_tai()
    assert TNC._chay_hdd(goc, "trich", "--ghi", "--ghi-de") == 0
    assert TNC._chay_hdd(goc, "dung", "--quy-trinh", "day_du", "--ghi") == 0
    capsys.readouterr()
    TNC._chay_hdd(goc, "kiem")
    assert "xsi:type" not in capsys.readouterr().out
    tep = next((goc / STUDY / "ho_so_hdd").glob("MAU4_*.docx"))
    _lam_hong(tep)
    assert TNC._chay_hdd(goc, "kiem") == 1
    out = capsys.readouterr().out
    assert f"✗ {tep.name}: thuộc tính ngày" in out
