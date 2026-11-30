# -*- coding: utf-8 -*-
"""Gói dàn slide bảo vệ không được cắt đôi cụm in đậm (30/11/2026) — `tools/goi_bao_ve_hoi_dong.py`.

Đo trên C1a ngày 30/11: `verify_exports_integrity` báo EXP-MD-BOLD-UNBALANCED cho
`GOI_BAO_VE_DAN_SLIDE_<mã>.md`. Slide «Kế hoạch thực hiện» in ra hai dòng «- **Bảng F.2.» và «- Tiến độ dự kiến (…)**»,
và một dòng «- **Bảng F.1.». Có hai nguyên nhân:
1. `_CHU_THICH_BANG_RE` chỉ nhận chữ số ngay sau «Bảng». Chú thích «**Bảng F.2. …**» (số bảng mang tiền tố chữ của phụ
   lục) vì thế không bị bỏ qua như một chú thích bảng.
2. `tach_cau` cắt ở «F.2.» vì chữ sau đó viết HOA. Kết quả là hai nửa câu, mỗi nửa mang một dấu `**` lẻ.

Fixture tự soạn, ngoại tuyến, không dùng nội dung đề tài thật.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import goi_bao_ve_hoi_dong as G  # noqa: E402
import verify_exports_integrity as VEI  # noqa: E402
from test_goi_bao_ve_hoi_dong_20261121 import DC, DE_CUONG, MA, _dung  # noqa: E402

CHU_THICH_TIEN_DO = "**Bảng F.2. Tiến độ dự kiến (các mốc điều chỉnh theo ngày phê duyệt thực tế)**"
CHU_THICH_NHAN_LUC = "**Bảng F.1. Phân công nhiệm vụ**"


def _de_cuong_co_chu_thich_chu() -> str:
    """Đề cương mẫu có mục Nhân lực và Tiến độ mở đầu bằng chú thích bảng kiểu phụ lục, giống đề cương thật."""
    dc = DE_CUONG.replace("## 6.1. Nhân lực và phân công nhiệm vụ\n\n",
                          f"## 6.1. Nhân lực và phân công nhiệm vụ\n\n{CHU_THICH_NHAN_LUC}\n\n"
                          "| Vai trò | Nhiệm vụ |\n|---|---|\n| Chủ nhiệm | Điều phối |\n\n", 1)
    dc = dc.replace("## 6.2. Tiến độ thực hiện\n\n",
                    f"## 6.2. Tiến độ thực hiện\n\n{CHU_THICH_TIEN_DO}\n\n"
                    "| # | Việc | Thời gian |\n|---|---|---|\n| 1 | Nộp hồ sơ | 12/2026 |\n\n", 1)
    assert CHU_THICH_TIEN_DO in dc and CHU_THICH_NHAN_LUC in dc
    return dc


@pytest.mark.parametrize("dong", [
    CHU_THICH_TIEN_DO, CHU_THICH_NHAN_LUC, "**Bảng 3.1. Biến số**", "Bảng F2: tóm tắt", "**Hình B1.** Sơ đồ chọn mẫu",
])
def test_chu_thich_bang_co_tien_to_chu_duoc_nhan_ra(dong):
    assert G._CHU_THICH_BANG_RE.match(dong), dong


@pytest.mark.parametrize("dong", ["Bảng do 2 người lập độc lập.", "Bảng so sánh các nhóm.", "Hình ảnh 3 nhóm."])
def test_cau_van_xuoi_mo_dau_bang_chu_bang_khong_bi_bo(dong):
    assert not G._CHU_THICH_BANG_RE.match(dong), dong


@pytest.mark.parametrize("van,ky_vong", [
    (CHU_THICH_TIEN_DO, [CHU_THICH_TIEN_DO]),
    ("Câu một. **Lưu ý. Mọi mốc có thể đổi** theo phê duyệt. Câu ba.",
     ["Câu một.", "**Lưu ý. Mọi mốc có thể đổi** theo phê duyệt.", "Câu ba."]),
    ("Câu một. Câu hai.", ["Câu một.", "Câu hai."]),
    ("**Mở mà không đóng. Câu sau.", ["**Mở mà không đóng. Câu sau."]),
])
def test_tach_cau_khong_cat_trong_cum_dam(van, ky_vong):
    ra = G.tach_cau(van)
    assert ra == ky_vong
    assert all(c in van for c in ra), "câu phải là đoạn NGUYÊN VĂN của nguồn"


def test_moi_cau_tach_ra_deu_chan_dau_dam_khi_nguon_chan():
    van = "Mở đầu. **A. B. C.** Giữa câu **D. E** tiếp. Cuối câu."
    assert van.count("**") % 2 == 0
    for c in G.tach_cau(van):
        assert c.count("**") % 2 == 0, c


def test_slide_ke_hoach_khong_con_dau_dam_le_va_qua_cong_toan_ven(tmp_path: Path):
    """Từ đầu đến cuối: slide Kế hoạch không chứa mảnh chú thích bảng, tệp dàn slide qua chốt Markdown của cổng."""
    dc = _de_cuong_co_chu_thich_chu()
    goc = _dung(tmp_path / "exports", de_cuong=dc)
    dong = dc.splitlines()
    slides, ten = G.dung_slide(dong, goc / MA)
    ke_hoach = next(s for s in slides if s.khoa == "ke_hoach")
    van = [c.van for _n, ds in ke_hoach.khoi for c in ds]
    assert not any("Bảng F." in v for v in van), van
    assert "Không thu thập số liệu trước khi được phê duyệt." in van
    assert "Chủ nhiệm điều phối nhóm nghiên cứu." in van
    md = G.render_slide(slides, ten, DC, len(dong), "a" * 64)
    assert md.count("**") % 2 == 0
    tep = tmp_path / "GOI_BAO_VE_DAN_SLIDE_thu.md"
    tep.write_text(md, encoding="utf-8", newline="\n")
    rep = VEI.Report()
    VEI._check_markdown_balance(tep, md, rep)
    assert not [f for f in rep.findings if f.code == "EXP-MD-BOLD-UNBALANCED"], rep.findings


@pytest.mark.parametrize("co_word", [True, False])
def test_tom_tat_chi_hua_docx_khi_xuat_word(tmp_path: Path, capsys, monkeypatch, co_word):
    """`--khong-word` thì dòng «Đã ghi» không được nhắc tệp .docx không có (đo C1a 30/11: vẫn in «(+ .docx)»)."""
    goc = _dung(tmp_path / "exports")
    monkeypatch.setattr(G, "xuat_word", lambda p: (True, "giả"))
    ra = tmp_path / "ra"
    argv = ["--study", MA, "--exports-root", str(goc), "--ghi", "--thu-muc-ra", str(ra), "--khong-pptx"]
    G.main(argv + ([] if co_word else ["--khong-word"]))
    dong = next(x for x in capsys.readouterr().out.splitlines() if "Đã ghi:" in x)
    assert ("(+ .docx)" in dong) is co_word, dong
