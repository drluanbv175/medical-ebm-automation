"""Chốt hồi quy: efetch theo danh sách PMID phải CHIA LÔ ≤ `LO_EFETCH_TOI_DA` (vá 20/12/2026).

Sự cố thật 20/12/2026: lượt `tools/so_xac_minh_nguon.py --vong 3` đưa 638 PMID vào MỘT lời gọi
`PubMedClient.check_retraction_status()` ⇒ một URL GET quá dài ⇒ NCBI trả HTTP 414 «Request-URI Too
Long» ⇒ tầng 1 (PubMed) của chuỗi kiểm rút bài câm cho cả 638 PMID («tầng 1 câm cho 638/638 PMID → hỏi
Europe PMC»). Luật gộp bất đối xứng vẫn giữ an toàn (không PMID nào thành «ok» giả), nhưng chuỗi ba tầng
mất hẳn một nguồn dương tính. Bốn hàm efetch theo danh sách PMID có cùng lỗi: check_retraction_status,
check_citations, fetch_metadata, fetch_abstracts.

Kiểm HÀNH VI qua một `get_text` giả (không gọi mạng): đếm số lời gọi, đo cỡ từng lô, xác nhận mọi PMID đều
có kết quả, và lỗi của một lô chỉ làm lô đó «unknown_*» (không lan sang lô khác, không thành «ok»).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from app.config import settings  # noqa: E402
from app.sources import pubmed as pubmed_mod  # noqa: E402
from app.sources.pubmed import LO_EFETCH_TOI_DA, PubMedClient  # noqa: E402


def _xml_cho(ids):
    """XML PubMed tối giản: mỗi PMID một bài sạch (không cờ rút bài)."""
    bai = "".join(
        f'<PubmedArticle><MedlineCitation Status="MEDLINE"><PMID Version="1">{p}</PMID>'
        f"<Article><ArticleTitle>Bai {p}</ArticleTitle>"
        f"<PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>"
        f"</Article></MedlineCitation></PubmedArticle>"
        for p in ids
    )
    return f'<?xml version="1.0" ?><PubmedArticleSet>{bai}</PubmedArticleSet>'


# Trần GIẢ LẬP của NCBI, viết CỨNG — không lấy từ hằng số của mã: đột biến đổi hằng số thì test vẫn đo
# theo giới hạn thật của máy chủ (và không sinh hàng tỉ PMID khi hằng số bị đột biến thành rất lớn).
_TRAN_NCBI = 200


def _client_gia(monkeypatch, loi_o_lo: int | None = None):
    """Client chế độ 'live' với get_text giả: ghi lại cỡ từng lô; `loi_o_lo` = lô thứ mấy (0-based) ném lỗi 414."""
    client = PubMedClient()
    monkeypatch.setattr(client, "use_mock", False)
    monkeypatch.setattr(settings, "ncbi_email", "test@example.com")
    co_lo: list[int] = []

    def _get_text(url, params=None, **kw):
        ids = params["id"].split(",")
        co_lo.append(len(ids))
        if len(ids) > _TRAN_NCBI:
            raise RuntimeError("414 Client Error: Request-URI Too Long (giả lập)")
        if loi_o_lo is not None and len(co_lo) - 1 == loi_o_lo:
            raise RuntimeError("lỗi mạng giả lập ở một lô")
        return _xml_cho(ids)

    monkeypatch.setattr(client.http, "get_text", _get_text)
    return client, co_lo


def _pmids(n):
    return [str(30000000 + i) for i in range(n)]


def test_tran_lo_la_200():
    # NCBI khuyên quá 200 UID thì không dồn vào một GET; đổi trần phải có lý do và sửa chốt này.
    assert LO_EFETCH_TOI_DA == 200
    assert pubmed_mod._chia_lo_pmid(_pmids(401)) == [_pmids(401)[:200], _pmids(401)[200:400], _pmids(401)[400:]]


def test_kiem_rut_bai_638_pmid_chia_4_lo_va_du_ket_qua(monkeypatch):
    client, co_lo = _client_gia(monkeypatch)
    ds = _pmids(638)
    kq = client.check_retraction_status(ds)
    assert co_lo == [200, 200, 200, 38]
    assert set(kq) == set(ds)
    assert {v["status"] for v in kq.values()} == {"ok"}


def test_lo_nho_van_dung_mot_loi_goi(monkeypatch):
    client, co_lo = _client_gia(monkeypatch)
    client.check_retraction_status(_pmids(_TRAN_NCBI))
    assert co_lo == [_TRAN_NCBI]


def test_loi_mot_lo_chi_lam_lo_do_chua_kiem(monkeypatch):
    client, co_lo = _client_gia(monkeypatch, loi_o_lo=1)
    ds = _pmids(450)
    kq = client.check_retraction_status(ds)
    assert co_lo == [200, 200, 50]
    lo_hong = set(ds[200:400])
    for p, v in kq.items():
        if p in lo_hong:
            # KHÔNG BAO GIỜ thành «ok» khi không tra được (luật rút bài bất đối xứng)
            assert v["status"].startswith("unknown"), (p, v)
        else:
            assert v["status"] == "ok", (p, v)


def test_check_citations_chia_lo_ca_hai_nhanh(monkeypatch):
    client, co_lo = _client_gia(monkeypatch)
    ds = _pmids(450)
    kq = client.check_citations(ds)
    assert co_lo == [200, 200, 50]  # mỗi lô vẫn MỘT efetch cho cả rút bài lẫn metadata
    assert set(kq["retraction"]) == set(ds)
    assert set(kq["metadata"]) == set(ds)
    assert {v["status"] for v in kq["metadata"].values()} == {"resolved"}


@pytest.mark.parametrize("ten_ham, trang_thai", [("fetch_metadata", "resolved"),
                                                 ("fetch_abstracts", "resolved")])
def test_fetch_metadata_va_abstracts_chia_lo(monkeypatch, ten_ham, trang_thai):
    client, co_lo = _client_gia(monkeypatch)
    ds = _pmids(201)
    kq = getattr(client, ten_ham)(ds)
    assert co_lo == [200, 1]
    assert set(kq) == set(ds)
    assert {v["status"] for v in kq.values()} == {trang_thai}
