"""Hồi quy 16/12/2026 — G0-AUTO-09: «tong_hop» được dẫn nguồn liên quan TRỰC TIẾP bằng DOI.

Bác sĩ duyệt nguyên văn «Duyệt cả hai» (16/12/2026, đợt DC-20261216-G0-DOI-TRUC-TIEP). Đo thật trên đề tài BTM sau
CAPA-20261216-01: hai nguồn trực tiếp là bài tạp chí trong nước chỉ có DOI (doi:10.34071/jmp.2026.5.914,
doi:10.32895/hcjm.m.2025.11.21); luật cũ chỉ đếm PMID nên tóm lược dẫn đúng hai bài đó vẫn bị chặn. Luật mới nhận DOI
có tiền tố «doi:»/«DOI»/doi.org, so không phân biệt hoa thường; DOI của bài KHÔNG trực tiếp vẫn không đủ. Kiểm HÀNH VI,
không gọi mạng.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import g0_tong_hop as GT  # noqa: E402

PMIDS = ["34445940", "36439278"]
DOI_TT = "10.34071/jmp.2026.5.914"
DOI_GT = "10.52389/ydls.v0i0.879"


def _du_lieu(tong_hop: str) -> dict:
    return {
        "schema": GT.SCHEMA_TONG_HOP, "nguoi_soan": "tong-quan-y-van", "ngay_soan": "2026-12-16",
        "sang_loc": [
            {"pmid": "34445940", "thiet_ke_that": "cắt ngang", "lien_quan": "gian_tiep", "tom_tat": "Bối cảnh khác"},
            {"pmid": "36439278", "thiet_ke_that": "cắt ngang", "lien_quan": "khong", "tom_tat": "Khác chủ đề",
             "ly_do": "Đo kết cục khác (tuân thủ thuốc), không đo tỷ lệ xét nghiệm"},
        ],
        "nguon_bo_sung": [
            {"doi": DOI_TT, "tieu_de": "Bài trong nước", "thiet_ke_that": "cắt ngang", "lien_quan": "truc_tiep",
             "tom_tat": "Tỷ lệ BTM ở ĐTĐ típ 2 ngoại trú", "cach_tim": "Crossref · tên bài · 2026-12-16"},
            {"doi": DOI_GT, "tieu_de": "Bài gián tiếp", "thiet_ke_that": "cắt ngang", "lien_quan": "gian_tiep",
             "tom_tat": "Quần thể rộng hơn", "cach_tim": "Crossref · tên bài · 2026-12-16"},
        ],
        "tong_hop": tong_hop,
        "muc_bang_chung_sau_sang_loc": "Sau sàng lọc: một nghiên cứu cắt ngang trong nước trực tiếp (doi:" + DOI_TT
                                       + ").",
        "rut_bai": {"ngay": "2026-12-16", "cong_cu": "check_citation_retraction.py", "ket_qua": "0 rút",
                    "pmid_da_kiem": ["34445940"]},
    }


def _loi_t3(tong_hop: str) -> list:
    return [x for x in GT.kiem_tong_hop(_du_lieu(tong_hop), PMIDS) if "«tong_hop»" in x]


def test_dan_doi_truc_tiep_thi_dat():
    assert _loi_t3(f"Tỷ lệ BTM 31,1% (doi:{DOI_TT}).") == []


def test_doi_khong_phan_biet_hoa_thuong_va_dang_url():
    assert _loi_t3(f"Tỷ lệ BTM (DOI {DOI_TT.upper()}).") == []
    assert _loi_t3(f"Tỷ lệ BTM (https://doi.org/{DOI_TT}).") == []
    assert _loi_t3(f"Tỷ lệ BTM (doi: {DOI_TT}).") == []


def test_chi_dan_doi_gian_tiep_van_chan():
    loi = _loi_t3(f"Quần thể rộng hơn (doi:{DOI_GT}).")
    assert loi and "TRỰC TIẾP" in loi[0]


def test_chuoi_doi_tran_khong_tien_to_khong_duoc_tinh():
    # Chuỗi 10.x trần (không «doi:») không được nhận — tránh bắt nhầm số liệu/mã khác thành trích dẫn.
    assert _loi_t3(f"Tỷ lệ BTM ({DOI_TT}).")


def test_doi_trung_tien_to_nhung_khac_duoi_van_chan():
    assert _loi_t3(f"Tỷ lệ BTM (doi:{DOI_TT}9).")


def test_pmid_truc_tiep_van_dat_nhu_cu():
    d = _du_lieu("Hài lòng thấp (PMID 34445940).")
    d["sang_loc"][0]["lien_quan"] = "truc_tiep"
    assert [x for x in GT.kiem_tong_hop(d, PMIDS) if "«tong_hop»" in x] == []


def test_doi_cua_bai_sang_loc_truc_tiep_cung_duoc_tinh():
    d = _du_lieu("Hài lòng thấp (doi:10.1000/abc.123).")
    d["sang_loc"][0].update(lien_quan="truc_tiep", doi="10.1000/ABC.123")
    assert [x for x in GT.kiem_tong_hop(d, PMIDS) if "«tong_hop»" in x] == []


def test_tep_btm_sau_capa_mau_that():
    """Hình dạng thật của BTM: nguồn trực tiếp chỉ-DOI ở «nguon_bo_sung», tóm lược dẫn «doi:…» kèm dấu chấm câu."""
    assert _loi_t3(f"Ở Việt Nam, tỷ lệ BTM 31,1% (doi:{DOI_TT}; PMID 34445940).") == []
    assert _loi_t3(f"Ở Việt Nam, tỷ lệ BTM 31,1% doi:{DOI_TT}.") == []


def test_phep_do_tac_dong_doc_ban_luu(tmp_path):
    import json

    luu = tmp_path / "qms" / "luu_tru" / "G0" / "v3"
    luu.mkdir(parents=True)
    tep = luu / GT.TEP_TONG_HOP.format(study="S-X")
    tep.write_text(json.dumps(_du_lieu(f"Tỷ lệ BTM (doi:{DOI_TT})."), ensure_ascii=False),
                   encoding="utf-8", newline="\n")
    assert GT.do_tac_dong_doi_truc_tiep("S-X", "G0", tmp_path, "v3")["ket"] == "DAT"
    tep.write_text(json.dumps(_du_lieu(f"Rộng hơn (doi:{DOI_GT})."), ensure_ascii=False),
                   encoding="utf-8", newline="\n")
    assert GT.do_tac_dong_doi_truc_tiep("S-X", "G0", tmp_path, "v3")["ket"] == "KHONG_DAT"
    assert GT.do_tac_dong_doi_truc_tiep("S-X", "G0", tmp_path, "v9")["ket"] == "CHUA_DO"
    assert GT.do_tac_dong_doi_truc_tiep("S-X", "G1", tmp_path, "v3")["ket"] == "CHUA_DO"
