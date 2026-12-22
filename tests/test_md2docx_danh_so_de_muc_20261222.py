# -*- coding: utf-8 -*-
"""Chốt 22/12/2026 — md2docx_vn: danh sách đánh số KHÔNG nối số giữa các danh sách; đề mục «####» không in dấu thăng.

Lỗi gốc (luồng hồ sơ G2, đo trên bản Word đề cương C1a/BTM): kiểu «List Number» của Word dùng MỘT chuỗi đánh số cho
cả tài liệu ⇒ danh mục tài liệu tham khảo bắt đầu từ 6 (C1a) / 4 (BTM), lệch với trích dẫn [n]; đề mục cấp 4 «#### …»
rơi xuống nhánh đoạn thường ⇒ Word in nguyên «####».
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

docx = pytest.importorskip("docx", reason="python-docx chưa cài — bỏ qua test sinh .docx thật")

import md2docx_vn  # noqa: E402

MD = """# TIÊU ĐỀ

## 1. Mục tiêu

1. Mục tiêu thứ nhất.
2. Mục tiêu thứ hai.
3. Mục tiêu thứ ba.

#### 1.1.1.1. Đề mục cấp bốn

Đoạn thân bài.

##### Đề mục cấp năm

## TÀI LIỆU THAM KHẢO

1. Tác giả A. Bài một. 2024.
2. Tác giả B. Bài hai. 2025.
"""


def _doan(tmp_path: Path):
    ra = md2docx_vn.markdown_to_docx(MD, tmp_path / "t.docx")
    return docx.Document(str(ra)).paragraphs


def _cap(p):
    from docx.oxml.ns import qn

    ppr = p._element.pPr
    el = None if ppr is None else ppr.find(qn("w:outlineLvl"))
    return None if el is None else int(el.get(qn("w:val")))


def test_danh_sach_sau_bat_dau_lai_tu_mot(tmp_path):
    chu = [p.text for p in _doan(tmp_path)]
    assert "1. Tác giả A. Bài một. 2024." in chu
    assert "2. Tác giả B. Bài hai. 2025." in chu
    assert "1. Mục tiêu thứ nhất." in chu
    assert "3. Mục tiêu thứ ba." in chu


def test_khong_dung_tu_dong_danh_so_cua_word(tmp_path):
    for p in _doan(tmp_path):
        assert p.style.name != "List Number", p.text
        assert p._element.find(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}numPr") is None or \
            not p.text[:1].isdigit(), p.text


def test_muc_danh_so_co_thut_treo(tmp_path):
    from docx.oxml.ns import qn

    p = next(x for x in _doan(tmp_path) if x.text.startswith("1. Tác giả A"))
    ind = p._element.pPr.find(qn("w:ind"))
    assert ind is not None and ind.get(qn("w:hanging")) == "567" and ind.get(qn("w:left")) == "567"


def test_de_muc_cap_bon_nam_khong_in_dau_thang(tmp_path):
    ds = _doan(tmp_path)
    assert not any("#" in p.text for p in ds), [p.text for p in ds if "#" in p.text]
    p4 = next(p for p in ds if p.text == "1.1.1.1. Đề mục cấp bốn")
    p5 = next(p for p in ds if p.text == "Đề mục cấp năm")
    assert _cap(p4) == 3 and _cap(p5) == 4
    assert all(r.italic for r in p4.runs if r.text.strip())
