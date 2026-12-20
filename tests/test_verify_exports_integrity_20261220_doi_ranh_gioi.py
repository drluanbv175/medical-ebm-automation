"""«…_DOI:» giữa một mã định danh không phải trích dẫn DOI — vá 20/12/2026.

Ca thật: mã lý do «NOI_DUNG_DA_DOI: G4_A5_SAP_FINAL_….md đã sửa sau khi ký» («nội dung đã đổi») trong
GIAI_TRINH_SO_CAI_hai-long-benh-nhan-C1a-BVQY175.md bị báo EXP-DOI-FORMAT (LỖI CHẶN) ⇒ chốt exports đỏ giả
(2 lỗi chặn, mã thoát 1). Luật vẫn phải bắt trích dẫn DOI sai định dạng thật và để yên DOI đúng.
Gọi thẳng check_file() thật trên tệp thật.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import verify_exports_integrity as VEI  # noqa: E402


def _loi_doi(tmp_path, dong: str) -> list:
    f = tmp_path / "PYTEST-tai-lieu.md"
    f.write_text(dong + "\n", encoding="utf-8", newline="\n")
    rep = VEI.Report()
    VEI.check_file(f, rep)
    return [x for x in rep.findings if x.code == "EXP-DOI-FORMAT"]


def test_ma_ly_do_noi_dung_da_doi_khong_bi_bao_oan(tmp_path):
    # Nguyên văn dạng dòng sổ giải trình C1a (dòng 25) — mã lý do, không phải trích dẫn DOI.
    dong = (
        "| 11 | `a54738d78940a5e0` | G4 | APPROVED | 19/11/2026 04:08 | STATISTICIAN | hết hiệu lực | "
        "NOI_DUNG_DA_DOI: G4_A5_SAP_FINAL_hai-long-benh-nhan-C1a-BVQY175.md đã sửa sau khi ký | **CÓ** |"
    )
    assert not _loi_doi(tmp_path, dong)
    assert not _loi_doi(tmp_path, "NOI_DUNG_DA_DOI: G10_checkpoint.json đã sửa sau khi ký")
    assert not _loi_doi(tmp_path, "MA2DOI: abc")


def test_doi_trich_dan_sai_dinh_dang_van_bi_bat(tmp_path):
    assert _loi_doi(tmp_path, "Nguồn: doi: abc"), "luật phải vẫn bắt DOI sai định dạng thật"
    assert _loi_doi(tmp_path, "Theo nghiên cứu A (doi:xyz.123)")
    assert _loi_doi(tmp_path, "DOI: chua-co")
    assert _loi_doi(tmp_path, "- doi: 11.1000/abc")


def test_doi_dung_dinh_dang_khong_bi_bao(tmp_path):
    assert not _loi_doi(tmp_path, "Theo nghiên cứu A (doi:10.1056/NEJMoa2034577)")
    assert not _loi_doi(tmp_path, "DOI: 10.1016/S0140-6736(21)00001-1")
