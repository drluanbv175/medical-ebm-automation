# -*- coding: utf-8 -*-
"""Xuất Word lại từ cùng một .md thì tệp giữ nguyên từng byte (kiểm toàn diện 23/12/2026).

Ca thật: hai lượt chạy tự động làm đổi băm đề cương nộp của cả hai đề tài dù mọi phần bên trong .docx y hệt.
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("docx")
TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import md2docx_vn as M  # noqa: E402

MD = "# Đề cương thử\n\nĐoạn một.\n\n| Cột | Trị |\n|---|---|\n| a | 1 |\n"


def _gia_cu(p: Path) -> bytes:
    """Đóng gói lại cùng nội dung với giờ nén khác, như tệp do một lượt chạy trước để lại; giờ tệp lùi về năm 2020."""
    with zipfile.ZipFile(p) as z:
        phan = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for ten, b in phan:
            z.writestr(zipfile.ZipInfo(ten, (2020, 1, 1, 0, 0, 0)), b)
    os.utime(p, (1577836800, 1577836800))
    return p.read_bytes()


def test_xuat_lai_cung_noi_dung_giu_nguyen_byte_va_lam_moi_gio(tmp_path):
    p = tmp_path / "a.docx"
    M.markdown_to_docx(MD, p)
    cu = _gia_cu(p)
    M.markdown_to_docx(MD, p)
    assert p.read_bytes() == cu
    assert p.stat().st_mtime > 1577836800 + 86400, "giờ tệp phải mới, nếu không bộ kiểm báo Word cũ hơn .md"


@pytest.mark.parametrize("md", [MD.replace("một", "hai"), MD + "\nThêm một câu.\n"])
def test_noi_dung_doi_thi_ghi(tmp_path, md):
    p = tmp_path / "a.docx"
    M.markdown_to_docx(MD, p)
    cu = _gia_cu(p)
    M.markdown_to_docx(md, p)
    assert p.read_bytes() != cu


def test_tep_dang_co_bi_hong_thi_ghi_de(tmp_path):
    p = tmp_path / "a.docx"
    p.write_bytes(b"khong phai zip")
    M.markdown_to_docx(MD, p)
    assert zipfile.is_zipfile(p)
