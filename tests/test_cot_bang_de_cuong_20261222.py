"""Chốt bề rộng cột bảng trong đề cương nộp (22/12/2026).

Đo trên Word thật: mọi bảng của hai đề cương nộp Hội đồng có cột bằng nhau, cột STT rộng như cột nội dung, đề cương
dài thêm 16 trang; hàng của khối ký phiếu đồng ý bị cắt đôi giữa hai trang. Kiểm hành vi trên tệp Word dựng ra.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

docx = pytest.importorskip("docx")

import md2docx_vn as M2D  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH as A  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

TONG = M2D.CONTENT_WIDTH_TWIPS
DAI = "Nội dung công việc được mô tả đủ dài để chiếm phần lớn bề ngang của trang giấy khổ A4. "


def _bang(tmp_path: Path, rows, khuon: bool = True):
    hang = ["| " + " | ".join(r) + " |" for r in rows]
    md = "# Đề cương\n\n" + "\n".join([hang[0], "|" + "---|" * len(rows[0]), *hang[1:]])
    M2D.markdown_to_docx(md + "\n", tmp_path / "x.docx", khuon_bvqy175=khuon)
    return docx.Document(str(tmp_path / "x.docx")).tables[-1]


def _du_cho(chu: str, rong: int) -> bool:
    return max(map(M2D._rong_chu, chu.split())) + M2D._LE_O_TWIPS <= rong


def test_cot_so_thu_tu_hep_cot_noi_dung_rong():
    than = [[str(i), DAI * 2, "Thư ký đề tài"] for i in range(9)]
    r = M2D.do_rong_cot_de_cuong([["STT", "Nội dung", "Người làm"], *than], 3)
    assert sum(r) == TONG
    # «STT» Times New Roman đậm cỡ 13 rộng 491 twips, lề ô 216: hẹp hơn 707 là Word bẻ thành «ST / T».
    assert 707 <= r[0] < 1000
    assert r[1] > TONG // 2 and _du_cho("Người", r[2])


def test_o_cho_ghi_so_du_bay_ky_tu():
    r = M2D.do_rong_cot_de_cuong([["Yếu tố", "n/N", "p"]] + [[DAI, "…/…", "…"]] * 5, 3)
    assert sum(r) == TONG and all(_du_cho("0000000", w) for w in r[1:])


def test_day_cham_de_ky_khong_chiem_het_be_ngang():
    r = M2D.do_rong_cot_de_cuong([["Mục", "Số tiền"], [DAI, "…" * 60]], 2)
    assert sum(r) == TONG and r[0] >= TONG // 3


def test_cot_trong_giu_cho_viet_tay():
    r = M2D.do_rong_cot_de_cuong([["Vai", "Họ và tên", "Ký"], ["Người tham gia nghiên cứu ký", "", ""],
                                  ["Người giải thích nghiên cứu", "", ""]], 3)
    assert sum(r) == TONG and min(r[1:]) > 2000


def test_o_danh_dau_khong_hep_hon_hai_chu_so():
    r = M2D.do_rong_cot_de_cuong([["Mã", "Nội dung", "1", "2"]] + [["A1", DAI, "i", "l"]] * 4, 4)
    assert sum(r) == TONG and min(r) >= M2D._LE_O_TWIPS + M2D._rong_chu("00")


def test_ma_qua_dai_chi_thu_hep_cot_rong_nhat():
    r = M2D.do_rong_cot_de_cuong([["Mã biến", "Loại", "Giá trị", "Nguồn"],
                                  ["m" * 40, "Định lượng", "kyvong_thoigiancho", "Phiếu"]], 4)
    assert sum(r) == TONG
    assert all(_du_cho(x, w) for x, w in zip(("Định lượng", "kyvong_thoigiancho", "Nguồn"), r[1:]))


def test_khoang_ngay_duoc_xuong_dong_o_gach_ngang():
    ngay = "14/12/2026–31/12/2027–14/12/2028–31/12/2029"
    r = M2D.do_rong_cot_de_cuong([["Biến", "Miền giá trị"], [DAI * 3, ngay]], 2)
    assert r[1] < TONG // 2


def test_word_dat_ca_luoi_cot_va_o(tmp_path):
    t = _bang(tmp_path, [["STT", "Nội dung"]] + [[str(i), DAI * 3] for i in range(8)])
    luoi = [int(g.get(qn("w:w"))) for g in t._tbl.tblGrid.findall(qn("w:gridCol"))]
    o = [int(c._tc.tcPr.find(qn("w:tcW")).get(qn("w:w"))) for c in t.rows[1].cells]
    assert luoi == o and luoi[0] < 1000 and sum(luoi) == TONG
    assert all(h._tr.trPr.find(qn("w:cantSplit")) is not None for h in t.rows)  # hàng không bị cắt đôi giữa hai trang
    giu = [bool(h.cells[0].paragraphs[0].paragraph_format.keep_with_next) for h in t.rows]
    assert giu == [True] + [False] * 8  # bảng dài vẫn sang trang; riêng hàng tiêu đề đi cùng hàng dữ liệu đầu
    assert t.rows[1].cells[1].paragraphs[0].alignment == A.JUSTIFY
    assert t.rows[1].cells[0].paragraphs[0].alignment == A.LEFT  # cột hẹp căn trái, chữ không bị giãn


def test_khoi_ky_di_tron_mot_trang(tmp_path):
    t = _bang(tmp_path, [["Vai", "Họ và tên", "Chữ ký"], ["Người tham gia", "", ""], ["Người giải thích", "", ""]])
    giu = [bool(h.cells[0].paragraphs[0].paragraph_format.keep_with_next) for h in t.rows]
    assert giu == [True, True, False]


def test_ngoai_khuon_de_cuong_khong_doi(tmp_path):
    t = _bang(tmp_path, [["STT", "Nội dung"], ["1", DAI]], khuon=False)
    o = [int(c._tc.tcPr.find(qn("w:tcW")).get(qn("w:w"))) for c in t.rows[1].cells]
    assert o[0] == o[1] and t.rows[1]._tr.trPr is None


def test_bang_dai_khong_duyet_lai_ca_bang_cho_moi_o(monkeypatch, tmp_path):
    """`table.cell(r, c)` dựng lại danh sách mọi ô mỗi lần gọi: bảng bằng chứng 1.500 ô mất hơn 40 giây."""
    from docx.table import Table
    lan = []
    goc = Table._cells.fget
    monkeypatch.setattr(Table, "_cells", property(lambda t: lan.append(1) or goc(t)))
    bang = ["| A | B | C |", "|---|---|---|", *(f"| {i} | b{i} | c{i} |" for i in range(60))]
    out = tmp_path / "dai.docx"
    M2D.markdown_to_docx("\n".join(bang), out, khuon_bvqy175=True)
    assert len(lan) <= 1
    monkeypatch.undo()
    t = Document(out).tables[0]
    assert [c.text for c in t.rows[60].cells] == ["59", "b59", "c59"] and len(t.rows) == 61
