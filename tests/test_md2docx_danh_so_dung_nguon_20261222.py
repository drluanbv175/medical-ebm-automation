"""22/12/2026 — số thứ tự trong Word phải trùng số ghi ở Markdown (tài liệu tham khảo C1a lệch 5, BTM lệch 3)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import docx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import md2docx_vn as M  # noqa: E402


def so_hien_thi(duong: Path) -> list[tuple[int, str]]:
    """Số Word SẼ in ra cho từng mục đánh số: số ghi thẳng trong chữ, hoặc (kiểu «List Number») mỗi `numId` đếm riêng từ
    `startOverride`; mục không gắn `numId` riêng thì đếm theo danh sách của kiểu (đúng hành vi cũ gây lỗi)."""
    d = docx.Document(str(duong))
    dem: dict[int, int] = {}
    ra = []
    for p in d.paragraphs:
        if p.style.name != "List Number":
            if m := re.match(r"(\d+)\. (.*)", p.text):
                ra.append((int(m[1]), m[2]))
            continue
        ppr = p._p.pPr
        num_pr = ppr.numPr if ppr is not None else None
        nid = num_pr.numId.val if num_pr is not None and num_pr.numId is not None \
            else p.style.element.pPr.numPr.numId.val
        if nid not in dem:
            ghi_de = d.part.numbering_part.element.num_having_numId(nid).lvlOverride_lst
            dem[nid] = ghi_de[0].startOverride.val if ghi_de else 1
        else:
            dem[nid] += 1
        ra.append((dem[nid], p.text))
    return ra


def _xuat(tmp_path: Path, md: str, **kw) -> list[tuple[int, str]]:
    ra = tmp_path / "x.docx"
    M.markdown_to_docx(md, ra, **kw)
    return so_hien_thi(ra)


def test_danh_sach_sau_dem_lai_tu_mot(tmp_path):
    md = "## Mục tiêu\n\n1. A\n2. B\n3. C\n\n## Tài liệu tham khảo\n\n1. Nguồn một.\n2. Nguồn hai.\n"
    assert _xuat(tmp_path, md) == [(1, "A"), (2, "B"), (3, "C"), (1, "Nguồn một."), (2, "Nguồn hai.")]


def test_hai_danh_sach_lien_nhau_khong_co_tieu_de_van_tach(tmp_path):
    assert [n for n, _ in _xuat(tmp_path, "1. A\n2. B\n\n1. C\n2. D\n")] == [1, 2, 1, 2]


def test_doan_chen_giua_khong_lam_dut_so(tmp_path):
    assert [n for n, _ in _xuat(tmp_path, "1. A\n\nGiải thích thêm.\n\n2. B\n\n- gạch\n\n3. C\n")] == [1, 2, 3]


def test_bat_dau_tu_so_khac_mot_giu_dung_so(tmp_path):
    assert [n for n, _ in _xuat(tmp_path, "7. A\n8. B\n\n12. C\n")] == [7, 8, 12]


@pytest.mark.parametrize("khoi", [1, 5])
def test_tai_lieu_tham_khao_trung_so_trich_dan(tmp_path, khoi):
    truoc = "".join(f"{i}. mục {i}\n" for i in range(1, khoi + 1))
    tltk = "".join(f"{i}. Tác giả {i}. Tên bài.\n" for i in range(1, 41))
    ra = _xuat(tmp_path, f"# ĐỀ CƯƠNG\n\n{truoc}\n## Tài liệu tham khảo\n\n{tltk}")
    assert ra[khoi:] == [(i, f"Tác giả {i}. Tên bài.") for i in range(1, 41)]
