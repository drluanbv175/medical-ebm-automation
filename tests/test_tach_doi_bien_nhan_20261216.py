"""Hồi quy 16/12/2026 — hai lỗi bộ đọc phát hiện khi neo nguồn BTM (CAPA-20261216-01).

(1) `g1_quality_gate.collect_evidence_identifiers` tách DOI trong A1 G0 kèm dấu «):» (câu
«… doi:10.59354/ydth175.2023.227): …») ⇒ sổ chứng cứ A2b sinh một dòng «DOI:…):» thừa, không trùng dòng thật.
(2) `doi_chieu_nguon_g0._tep_toan_van` với nguồn khoá theo PMID không thấy PDF mà `chep_toan_van_tltk.py` đã chép từ
EndNote dưới tên DOI (BTM PMID 41358900 → `DOI-10.2337_dc26-s009.pdf`) ⇒ câu neo toàn văn bị báo «kho không có tệp».
Nối qua biên nhận `CHEP_TU_ENDNOTE.jsonl`, chỉ khi băm tệp còn khớp. Kiểm HÀNH VI, không gọi mạng.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import doi_chieu_nguon_g0 as D  # noqa: E402
import g1_quality_gate as G1  # noqa: E402


def test_tach_doi_bo_dau_hai_cham_va_ngoac_cuoi(tmp_path):
    (tmp_path / "G0_A1_PICO_FINER_S.md").write_text(
        "Bổ sung (CAPA-20261216-01, đọc toàn văn doi:10.59354/ydth175.2023.227): bài cùng bệnh viện. "
        "Trực tiếp: doi:10.34071/jmp.2026.5.914; doi:10.1016/0895-4356(90)90158-l.\n", encoding="utf-8", newline="\n")
    dois = G1.collect_evidence_identifiers(tmp_path, {}, [])["dois"]
    assert "10.59354/ydth175.2023.227" in dois
    assert not any(d.endswith((":", ")", ";")) for d in dois), dois
    assert "10.1016/0895-4356(90)90158-l" in dois


def _bien_nhan(thu_muc: Path, pmid: str, tep: str, bam: str) -> None:
    (thu_muc / "CHEP_TU_ENDNOTE.jsonl").write_text(json.dumps(
        {"schema": "de_tai/chep_toan_van_tltk/v1", "pmid": pmid, "doi": "10.2337/dc26-s009", "tep": tep, "sha256": bam},
        ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def test_khoa_pmid_thay_tep_doi_qua_bien_nhan(tmp_path):
    tv = tmp_path / "toan_van_tltk"
    tv.mkdir()
    pdf = tv / "DOI-10.2337_dc26-s009.pdf"
    pdf.write_bytes(b"%PDF-1.4 noi dung gia")
    _bien_nhan(tv, "41358900", pdf.name, hashlib.sha256(pdf.read_bytes()).hexdigest())
    assert D._tep_toan_van(tmp_path, "PMID 41358900") == [pdf]
    assert D._tep_toan_van(tmp_path, "PMID 11111111") == []


def test_bam_lech_bien_nhan_thi_khong_nhan(tmp_path):
    tv = tmp_path / "toan_van_tltk"
    tv.mkdir()
    pdf = tv / "DOI-10.2337_dc26-s009.pdf"
    pdf.write_bytes(b"%PDF-1.4 ban da bi thay")
    _bien_nhan(tv, "41358900", pdf.name, "0" * 64)
    assert D._tep_toan_van(tmp_path, "PMID 41358900") == []


def test_khong_co_bien_nhan_van_chay(tmp_path):
    assert D._tep_toan_van(tmp_path, "PMID 41358900") == []
