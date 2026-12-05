"""Năm xuất bản dạng `MedlineDate` không được rơi thành «None» trong bản thảo — vá 05/12/2026.

LỖI CÓ THẬT, ĐO ĐƯỢC (lượt giả lập trọn vòng trước–sau ts4): số phát hành theo quý/mùa chỉ có
`PubDate/MedlineDate` («2024 Jan-Mar 01»), không có `PubDate/Year`. Đối chiếu PubMed 05/12/2026:
PMID 37267122 (J Nurs Care Qual, DOI 10.1097/NCQ.0000000000000726) và PMID 42265816 (J Ambul Care Manage,
DOI 10.1097/JAC.0000000000000556). Chuỗi lỗi:

1. `PubMedClient._parse_efetch` chỉ đọc `PubDate/Year` ⇒ `publication_date=None` (hai bộ phân tích khác của cùng
   tệp đã lùi về `MedlineDate` từ trước) ⇒ nền G0 ghi `"year": null`.
2. `run_g7_auto.build_pmid_meta` làm `str(None)` ⇒ chuỗi «None».
3. G7 §2 Bàn luận in «So với [3] (PMID:37267122, năm None)» ⇒ bộ kiểm ô lỗi máy (Q5) bắt ⇒ G7 BLOCKED.

Test chạy NGOẠI TUYẾN (XML tự dựng theo đúng cấu trúc efetch, không gọi mạng).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import run_g7_auto as G7  # noqa: E402

from app.sources.pubmed import PubMedClient, _nam_tu_medline_date  # noqa: E402


def _xml(pub_date: str) -> str:
    return ("<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>37267122</PMID><Article>"
            "<Journal><JournalIssue><PubDate>" + pub_date + "</PubDate></JournalIssue>"
            "<Title>Journal of nursing care quality</Title></Journal>"
            "<ArticleTitle>Team-Based Approach in Hypertension Management: A Quality Improvement Project."
            "</ArticleTitle></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>")


def test_nam_tu_medline_date_lay_nam_dau_khong_doan():
    assert _nam_tu_medline_date("2024 Jan-Mar 01") == "2024"
    assert _nam_tu_medline_date("1998 Dec-1999 Jan") == "1998"
    assert _nam_tu_medline_date("Spring 2019") == "2019"
    for khong in ("", None, "Jan-Mar", "12345", "Summer"):
        assert _nam_tu_medline_date(khong) is None, khong


def test_parse_efetch_lui_ve_medline_date_khi_khong_co_year():
    ban = PubMedClient()._parse_efetch(_xml("<MedlineDate>2024 Jan-Mar 01</MedlineDate>"), None, "q")
    assert [b.publication_date for b in ban] == ["2024"]
    # có `Year` thì `Year` thắng (hành vi cũ giữ nguyên)
    ban = PubMedClient()._parse_efetch(_xml("<Year>2023</Year><Month>Jun</Month>"), None, "q")
    assert [b.publication_date for b in ban] == ["2023"]
    # không có ngày nào ⇒ None, không đoán
    assert PubMedClient()._parse_efetch(_xml(""), None, "q")[0].publication_date is None


def test_build_pmid_meta_khong_bien_none_thanh_chuoi():
    meta = G7.build_pmid_meta({"khong_loc": [{"pmid": "37267122", "title": None, "year": None, "journal": None}],
                               "sr_ma": [{"pmid": "16799359", "title": "QI", "year": "2006", "journal": "Med Care"}]})
    assert meta["37267122"]["year"] == "" and meta["37267122"]["title"] == "" and meta["37267122"]["journal"] == ""
    assert meta["16799359"]["year"] == "2006"


def test_ban_thao_khong_in_nam_none_cho_bai_thieu_nam():
    meta = G7.build_pmid_meta({"khong_loc": [
        {"pmid": "11111111", "title": "Bài một", "year": "2009", "journal": "J A"},
        {"pmid": "22222222", "title": "Bài hai", "year": None, "journal": None}]})
    md = G7.generate_manuscript(
        study="ZZCANARY-NAM", topic="Chủ đề thử", n_sr=1, n_rct=0, n_guideline=0, research_gaps=["còn thiếu"],
        pmids=["11111111", "22222222"], pmid_meta=meta, design_code="cohort",
        design_primary="Nghiên cứu Đoàn hệ (Cohort)", reporting_std="STROBE", irb_number="GL-1/2026",
        icf_version="1.0", registration="Không đăng ký — không bắt buộc", n_total=100, n_adjusted=110, alpha=0.05,
        power=0.8, effect_val=None, effect_type="OR", formula_used="", g4_status="LOCKED", g4_lock_date="2026-11-01",
        target_journal="Tạp chí Y học Việt Nam", word_limit=3500, run_date="2026-12-05")
    assert "None" not in md
    assert "So với [1] (PMID:11111111, năm 2009)" in md
    assert "So với [2] (PMID:22222222, năm [CẦN năm xuất bản — tra PubMed])" in md
    # danh mục tham khảo: năm/tạp chí rỗng ⇒ ô chờ, không phải chuỗi rỗng hay «None»
    assert "[2] [Tác giả] et al. Bài hai [Tạp chí]. [Năm]; PMID:22222222" in md
