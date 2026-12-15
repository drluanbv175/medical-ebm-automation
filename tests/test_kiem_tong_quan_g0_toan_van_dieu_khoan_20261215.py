"""Chốt 15/12/2026 — công cụ kiểm tổng quan G0 bằng API (`tools/kiem_tong_quan_g0_api.py`) sửa theo các kiểu «máy sai»
lặp lại trong phân xử lượt API 15/12/2026, KHÔNG vượt điều khoản NXB.

1. Toàn văn trong kho không được đưa cho máy: kho `toan_van_trong_nuoc/` không được quét (BTM mục 44–46), bản Unpaywall
   hậu tố «_UPW» không khớp tên, bài G0 chỉ có PMID không ghép được PDF đặt theo DOI (BTM mục 28, 41).
   Ranh giới (bác sĩ duyệt 15/12 «Duyệt a,b và c»): chỉ gửi bản có giấy phép mở hoặc bài tạp chí trong nước; bản
   thuê bao chép từ EndNote ⇒ KHÔNG gửi Claude API, chỉ nêu «có trong kho, không gửi» (`KTV.duoc_gui_api`).
2. «4.0» trong «CC BY 4.0» bị coi là số liệu của ô tóm tắt (C1a mục 27).
3. Đồng trích dẫn «PMID a, b» chỉ đánh số PMID đầu (BTM mục 47).
4. Bản ghi abstract PubMed mang DOI của chính bài (đầu vào của mục 1).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import kiem_tong_quan_g0_api as K  # noqa: E402

TIEU_DE = "Kidney care gaps among adults with type two diabetes in primary care clinics"
VAN_TOAN_VAN = (TIEU_DE + "\n" + "Abstract text here. " * 40 + "\nMethods\n"
                + "We studied 1200 adults with repeated eGFR measurements at least three months apart. " * 3
                + "\nResults\nMost had gaps.\n" + "x " * 1200)  # ≥ KTV.CHU_TOI_THIEU chữ


def _tep(p: Path) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF-1.4 gia")
    return p


# ── 1. tìm tệp toàn văn ────────────────────────────────────────────────────────────────────────────────────────────
def test_tep_toan_van_quet_kho_trong_nuoc_va_hau_to_upw(tmp_path):
    a = _tep(tmp_path / "toan_van_trong_nuoc" / "DOI-10.51298_vmj.v545i1.12165.pdf")
    b = _tep(tmp_path / "toan_van_tltk" / "DOI-10.54436_jns.2024.03.766_UPW.pdf")
    assert K.tep_toan_van(tmp_path, None, "10.51298/vmj.v545i1.12165") == [a]
    assert K.tep_toan_van(tmp_path, None, "10.54436/JNS.2024.03.766") == [b]


DOI_PCD = "10.1016/j.pcd.2026.02.007"


def test_chia_dieu_khoan_ban_thue_bao_khong_gui(tmp_path, monkeypatch):
    monkeypatch.setattr(K.KTV, "giay_phep_mo", lambda doi: None)  # Crossref không ghi giấy phép mở (Elsevier)
    thue_bao = _tep(tmp_path / "toan_van_tltk" / "DOI-10.1016_j.pcd.2026.02.007.pdf")
    duoc, khong = K.chia_dieu_khoan(K.tep_toan_van(tmp_path, None, DOI_PCD), DOI_PCD)
    assert duoc == [] and len(khong) == 1 and khong[0].startswith(thue_bao.name)
    assert "không gửi Claude API" in khong[0]
    upw = _tep(tmp_path / "toan_van_tltk" / "DOI-10.1016_j.pcd.2026.02.007_UPW.pdf")
    duoc, khong = K.chia_dieu_khoan(K.tep_toan_van(tmp_path, None, DOI_PCD), DOI_PCD)
    assert duoc == [upw] and len(khong) == 1
    tn = _tep(tmp_path / "toan_van_tltk" / "DOI-10.51298_vmj.v540i1.10302.pdf")  # tạp chí trong nước chép từ EndNote
    assert K.chia_dieu_khoan([tn], "10.51298/vmj.v540i1.10302") == ([tn], [])
    pm = _tep(tmp_path / "toan_van_tltk" / "PMID-27094345.pdf")  # PDF đặt theo PMID, không DOI ⇒ không gửi
    duoc, khong = K.chia_dieu_khoan(K.tep_toan_van(tmp_path, "27094345", None), None)
    assert duoc == [] and khong[0].startswith(pm.name)


def _nap(tmp_path, monkeypatch, ten_tep):
    _tep(tmp_path / "toan_van_tltk" / ten_tep)
    monkeypatch.setattr(K, "_doc_toan_van", lambda p: VAN_TOAN_VAN)
    monkeypatch.setattr(K.KTV, "giay_phep_mo", lambda doi: None)  # bài thuê bao (Crossref không ghi giấy phép CC)
    bai = [{"id": "B001", "nhom": "sang_loc", "pmid": "41741270", "doi": None}]
    tai_lieu = {"PMID 41741270": {"status": "resolved", "title": TIEU_DE, "abstract": "a",
                                  "doi": "10.1016/j.pcd.2026.02.007"}}
    return K.nap_toan_van(tmp_path, bai, tai_lieu), tai_lieu["PMID 41741270"]


def test_nap_toan_van_khong_gui_pdf_thue_bao_va_neu_ly_do(tmp_path, monkeypatch):
    khong, r = _nap(tmp_path, monkeypatch, "DOI-10.1016_j.pcd.2026.02.007.pdf")
    assert "toan_van_doan" not in r
    assert "không gửi Claude API" in khong["PMID 41741270"]


def test_nap_toan_van_ghep_ban_upw_theo_doi_pubmed(tmp_path, monkeypatch):
    khong, r = _nap(tmp_path, monkeypatch, "DOI-10.1016_j.pcd.2026.02.007_UPW.pdf")
    assert r.get("toan_van_nguon") == "DOI-10.1016_j.pcd.2026.02.007_UPW.pdf"
    assert "repeated eGFR" in r["toan_van_doan"]
    assert khong == {}


# ── 2. ký hiệu giấy phép không phải số liệu ─────────────────────────────────────────────────────────────────────────
def test_bo_giay_phep_truoc_khi_tach_so():
    assert K.KND.so_lieu("(toàn văn CC BY 4.0)") == ["4.0"]  # trước khi bỏ: số giả của giấy phép
    o = "Thời gian chờ trung bình 32,58 phút (toàn văn CC BY 4.0, CC BY-NC-ND 4.0, CC0 1.0); tỷ lệ 12,5%."
    assert K.KND.so_lieu(K.bo_giay_phep(o)) == ["32.58", "12.5"]


# ── 3. đồng trích dẫn được đánh số đủ ──────────────────────────────────────────────────────────────────────────────
def test_mo_rong_ds_pmid_giu_dau_noi_va_so_khac():
    assert K.mo_rong_ds_pmid("PMID 38958872, 37712156 → gián tiếp; PMIDs 1234567 và 2345678; PMID 41916900, 2026") == (
        "PMID 38958872, PMID 37712156 → gián tiếp; PMID 1234567 và PMID 2345678; PMID 41916900, 2026")


def test_doan_tong_hop_danh_so_moi_pmid_dong_trich():
    van, so = K.doan_tong_hop({"tong_hop": "Thái Lan và Kenya (PMID 39507052, 32111192)."})
    assert so == {"PMID 39507052": 1, "PMID 32111192": 2}
    assert "([1, 2])" in van


# ── 4. bản ghi abstract PubMed có DOI của chính bài ────────────────────────────────────────────────────────────────
def test_fetch_abstracts_tra_doi_cua_chinh_bai():
    from app.sources.pubmed import PubMedClient

    xml = ("<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>41741270</PMID><Article>"
           "<ArticleTitle>Tieu de</ArticleTitle><Abstract><AbstractText>Noi dung</AbstractText></Abstract>"
           "<PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>"
           "</Article></MedlineCitation><PubmedData><ArticleIdList>"
           "<ArticleId IdType=\"pubmed\">41741270</ArticleId>"
           "<ArticleId IdType=\"doi\">10.1016/j.pcd.2026.02.007</ArticleId>"
           "</ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>")
    r = PubMedClient._parse_abstract_xml(xml, ["41741270"])["41741270"]
    assert r["status"] == "resolved" and r["doi"] == "10.1016/j.pcd.2026.02.007"
