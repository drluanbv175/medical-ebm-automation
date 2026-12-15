"""Chốt 15/12/2026 — `gom_toan_van_oa.lien_ket_pmc` lấy PMCID bằng esummary (đường chính), elink chỉ dự phòng.

Sự cố đo thật 15/12/2026: elink `dbfrom=pubmed&db=pmc&retmode=json&id=36613075` trả
`{"linksets":[{"dbfrom":"pubmed","ids":["36613075"]}]}` — KHÔNG có `linksetdbs` — dù bài có PMC9819934 (32244937 có
PMC7151016). Công cụ báo «không-PMC 7/7», kho `toan_van_oa/` thiếu XML truy cập mở, nên kiểm G0/A12 bằng Claude API
chỉ đọc tóm tắt và lặp báo nhầm (cỡ mẫu 100 vs 300 của PMID 36613075). Test chạy NGOẠI TUYẾN: thay `_goi`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gom_toan_van_oa as G  # noqa: E402

#: Phản hồi elink THẬT đo 15/12/2026 (rút gọn phần header): không có linksetdbs.
ELINK_RONG = {"header": {"type": "elink", "version": "0.3"},
              "linksets": [{"dbfrom": "pubmed", "ids": ["36613075"]}, {"dbfrom": "pubmed", "ids": ["32244937"]}]}


def _esummary(ban_ghi: dict) -> dict:
    """JSON esummary db=pubmed đúng khuôn E-utilities: result.uids + một bản ghi mỗi uid có articleids."""
    kq = {"uids": list(ban_ghi)}
    for uid, ids in ban_ghi.items():
        kq[uid] = {"uid": uid, "articleids": [{"idtype": "pubmed", "idtypen": 1, "value": uid}] + ids}
    return {"header": {"type": "esummary", "version": "0.3"}, "result": kq}


def _pmc(so: str) -> list:
    return [{"idtype": "pmc", "idtypen": 8, "value": f"PMC{so}"},
            {"idtype": "pmcid", "idtypen": 5, "value": f"pmc-id: PMC{so};"}]


ESUMMARY_HAI_BAI = _esummary({"36613075": _pmc("9819934"), "32244937": _pmc("7151016"),
                              "17654487": [{"idtype": "doi", "idtypen": 3, "value": "10.1002/nur.20199"}]})


class _MangGia:
    """Thay `_goi`: trả JSON theo loại URL và ghi lại mọi URL đã gọi."""

    def __init__(self, esummary: dict, elink: dict, efetch: bytes = b"<article><body>OA</body></article>"):
        self.esummary, self.elink, self.efetch, self.url = esummary, elink, efetch, []

    def __call__(self, url: str, thu: int = 3) -> bytes:
        self.url.append(url)
        if "/esummary.fcgi" in url:
            return json.dumps(self.esummary).encode("utf-8")
        if "/elink.fcgi" in url:
            return json.dumps(self.elink).encode("utf-8")
        if "/efetch.fcgi" in url:
            return self.efetch
        raise AssertionError(f"URL lạ: {url}")

    def goi(self, loai: str) -> list:
        return [u for u in self.url if f"/{loai}.fcgi" in u]


def _gan(monkeypatch, mang: _MangGia) -> None:
    monkeypatch.setattr(G, "_goi", mang)
    monkeypatch.setattr(G.time, "sleep", lambda *_a: None)


def test_parse_esummary_lay_pmcid_so_cua_chinh_ban_ghi():
    assert G._parse_esummary_pmc(ESUMMARY_HAI_BAI) == {"36613075": "9819934", "32244937": "7151016"}


def test_parse_esummary_chi_nhan_idtype_pmc_dung_khuon():
    d = _esummary({"1111111": [{"idtype": "pmcid", "idtypen": 5, "value": "PMC555"}],
                   "2222222": [{"idtype": "pmc", "idtypen": 8, "value": "pmc-id: PMC666;"}]})
    assert G._parse_esummary_pmc(d) == {}


def test_elink_rong_esummary_van_gan_duoc_pmcid(monkeypatch):
    mang = _MangGia(ESUMMARY_HAI_BAI, ELINK_RONG)
    _gan(monkeypatch, mang)
    assert G.lien_ket_pmc(["36613075", "32244937", "17654487"]) == {"36613075": "9819934", "32244937": "7151016"}
    assert len(mang.goi("esummary")) == 1
    assert "id=36613075,32244937,17654487" in mang.goi("esummary")[0]


def test_elink_chi_goi_cho_pmid_esummary_khong_tra(monkeypatch):
    mang = _MangGia(ESUMMARY_HAI_BAI, ELINK_RONG)
    _gan(monkeypatch, mang)
    G.lien_ket_pmc(["36613075", "32244937", "17654487"])
    assert len(mang.goi("elink")) == 1
    assert "&id=17654487" in mang.goi("elink")[0]
    assert "36613075" not in mang.goi("elink")[0]


def test_khong_goi_elink_khi_esummary_du(monkeypatch):
    mang = _MangGia(ESUMMARY_HAI_BAI, ELINK_RONG)
    _gan(monkeypatch, mang)
    assert G.lien_ket_pmc(["36613075", "32244937"]) == {"36613075": "9819934", "32244937": "7151016"}
    assert mang.goi("elink") == []


def test_elink_du_phong_van_nhan_pubmed_pmc(monkeypatch):
    elink = {"linksets": [{"dbfrom": "pubmed", "ids": ["17654487"], "linksetdbs": [
        {"dbto": "pmc", "linkname": "pubmed_pmc", "links": ["1234567"]}]}]}
    mang = _MangGia(_esummary({"17654487": []}), elink)
    _gan(monkeypatch, mang)
    assert G.lien_ket_pmc(["17654487"]) == {"17654487": "1234567"}


def test_chia_lo_esummary_giu_anh_xa_tung_id(monkeypatch):
    mang = _MangGia(ESUMMARY_HAI_BAI, ELINK_RONG)
    _gan(monkeypatch, mang)
    assert G.lien_ket_pmc(["36613075", "32244937"], co_lo_esummary=1) == {"36613075": "9819934",
                                                                            "32244937": "7151016"}
    assert len(mang.goi("esummary")) == 2


def test_main_ghi_xml_oa_khi_elink_rong(monkeypatch, tmp_path, capsys):
    mang = _MangGia(ESUMMARY_HAI_BAI, ELINK_RONG)
    _gan(monkeypatch, mang)
    monkeypatch.setattr(sys, "argv", ["gom_toan_van_oa.py", "--pmids", "36613075", "32244937", "17654487",
                                      "--out", str(tmp_path)])
    assert G.main() == 0
    assert (tmp_path / "PMID-36613075_PMC9819934.xml").is_file()
    assert (tmp_path / "PMID-32244937_PMC7151016.xml").is_file()
    assert "OA 2/3" in capsys.readouterr().out
