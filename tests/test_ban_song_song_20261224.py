"""Kiểm rút bài phải thấy tín hiệu gắn ở BẢN ĐĂNG SONG SONG (24/12/2026).

Ca thật: hướng dẫn cơ tim phì đại 2026 đăng ở Circulation (43186068) và J Am Coll Cardiol (43191139); thông báo
quan ngại 43233291 chỉ gắn vào bản Circulation, nên bản JACC từng ra «✅ OK». Ngoại tuyến: client giả, không gọi mạng.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO_ROOT), str(REPO_ROOT / "tools")]

import check_citation_retraction as CCR  # noqa: E402
import check_citations as CC  # noqa: E402

from app.config import settings  # noqa: E402
from app.sources import ban_song_song as B  # noqa: E402
from app.sources.pubmed import PubMedClient  # noqa: E402
from app.sources.retraction_chain import RetractionChain  # noqa: E402

JACC, CIRC, TB = "43191139", "43186068", "43233291"
TD = (
    "2026 AHA/ACC/AMSSM/HRS/PACES/SCMR Guideline for the Management of Hypertrophic Cardiomyopathy: A Report of the "
    "American Heart Association/American College of Cardiology Joint Committee on Clinical Practice Guidelines."
)
TD_DAO = TD.replace("AHA/ACC/", "ACC/AHA/").replace(
    "American Heart Association/American College of Cardiology",
    "American College of Cardiology/American Heart Association",
)
EOC = {
    "status": "expression_of_concern",
    "expression_of_concern_notice": {"pmid": TB, "citation": "Circulation. 2026 Dec 23."},
}


def _md(tieu_de=TD, nam="2026", tac_gia=("Ommen SR",), **them):
    return {
        "status": "resolved",
        "title": tieu_de,
        "year": nam,
        "authors_6": list(tac_gia),
        "journal": "Tạp chí",
        "doi": "10.1/x",
        **them,
    }


class _Rw:
    def __init__(self, ly_do=None):
        self.ly_do = ly_do or {}

    def san_sang(self):
        return bool(self.ly_do)

    def tra(self, pmid):
        return {"reason": self.ly_do[pmid], "status": "retracted"} if pmid in self.ly_do else None


class _PubMed:
    """PubMed giả: `md` metadata, `tt` trạng thái, `ids` bản đang mang tín hiệu (None = không trả lời)."""

    def __init__(self, md, tt, ids):
        self.md, self.tt, self.ids, self.cau = md, tt, ids, []

    def fetch_metadata(self, pmids):
        return {p: self.md.get(p, {"status": "unresolved"}) for p in pmids}

    def check_retraction_status(self, pmids):
        return {p: dict(self.tt.get(p, {"status": "ok"})) for p in pmids}

    def tim_ban_co_tin_hieu(self, cau):
        self.cau.append(cau)
        return self.ids


class _Ep:
    def check_retraction_status(self, pmids):
        return {}

    def fetch_notice_titles(self, pmids):
        return {}


def _hoi(pm, pmids=(JACC,), rw=None):
    return RetractionChain(rw=rw or _Rw(), pubmed=pm, europepmc=_Ep()).check(list(pmids))


XML_RUT_DANG_LAI = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>41911553</PMID>
<Article><PublicationTypeList>
<PublicationType>Retracted Publication</PublicationType></PublicationTypeList></Article><CommentsCorrectionsList>
<CommentsCorrections RefType="RetractedandRepublishedIn"><RefSource>Ann Intern Med. 2026 Nov</RefSource>
<PMID>42832803</PMID></CommentsCorrections>
<CommentsCorrections RefType="RetractionIn"><RefSource>Ann Intern Med. 2026 Nov</RefSource>
<PMID>42832813</PMID></CommentsCorrections>
</CommentsCorrectionsList></MedlineCitation></PubmedArticle></PubmedArticleSet>"""


def test_ban_da_sua_va_dang_lai_khong_bi_bao():
    """Ca thật khi đo 6.659 bài của sổ: fluvoxamin cho COVID kéo dài bị rút (41911553), rồi đăng lại (42832803).
    PMID bản đăng lại NHỎ hơn PMID thông báo rút (42832813) nên so số thứ tự báo nhầm; PubMed ghi thẳng quan hệ này."""
    tt = PubMedClient._parse_retraction_xml(XML_RUT_DANG_LAI, ["41911553"])
    assert tt["41911553"]["status"] == "retracted" and tt["41911553"]["dang_lai_o"] == ["42832803"]
    kq = _hoi(_PubMed({"42832803": _md(), "41911553": _md()}, tt, ["41911553"]), pmids=("42832803",))["42832803"]
    assert kq["status"] == "ok" and "đăng lại" in kq["ban_song_song"]["ghi_chu"]


@pytest.mark.parametrize("tieu_de_kia", [TD, TD_DAO])
def test_quan_ngai_o_ban_song_song_thi_ban_nay_khong_con_ok(tieu_de_kia):
    kq = _hoi(_PubMed({JACC: _md(), CIRC: _md(tieu_de_kia)}, {CIRC: EOC}, [TB, CIRC]))[JACC]
    assert kq["status"] == "expression_of_concern" and kq["source"] == "ban_song_song"
    assert kq["expression_of_concern_notice"]["pmid"] == TB and CIRC in kq["ghi_chu"]
    assert CCR.la_van_de(kq) and "ban_song_song" in kq["sources_tried"]


def test_ban_kia_da_rut_thi_bao_quan_ngai_khong_bao_da_rut():
    rut = {"status": "retracted", "retraction_notice": {"pmid": "43999999", "citation": "x"}, "retraction_notices": []}
    kq = _hoi(_PubMed({JACC: _md(), CIRC: _md()}, {CIRC: rut}, [CIRC]))[JACC]
    assert kq["status"] == "expression_of_concern" and "ĐÃ BỊ RÚT" in kq["ghi_chu"]


def test_rut_vi_dang_trung_va_ban_da_sua_giu_ok_kem_ghi_chu():
    rut = {"status": "retracted", "retraction_notice": {"pmid": "43999999", "citation": "x"}, "retraction_notices": []}
    kq = _hoi(_PubMed({JACC: _md(), CIRC: _md()}, {CIRC: rut}, [CIRC]), rw=_Rw({CIRC: "Duplication of Article;"}))[JACC]
    assert kq["status"] == "ok" and "đăng trùng" in kq["ban_song_song"]["ghi_chu"]
    truoc = {**rut, "retraction_notice": {"pmid": "43000000", "citation": "x"}}  # thông báo rút có TRƯỚC bản này
    kq = _hoi(_PubMed({JACC: _md(), CIRC: _md()}, {CIRC: truoc}, [CIRC]))[JACC]
    assert kq["status"] == "ok" and "bản đã sửa" in kq["ban_song_song"]["ghi_chu"]
    assert any("bản đã sửa" in d for d in CCR.dong_ban_song_song(kq))


@pytest.mark.parametrize(
    "kia",
    [
        _md("Expression of Concern: " + TD),
        _md(nam="2020"),
        _md(tac_gia=("Nguyen VA",)),
        _md("2026 AHA/ACC Guideline for the Management of Dilated Cardiomyopathy: A Report of the Joint Committee"),
    ],
)
def test_khong_phai_cung_van_ban_thi_khong_bao(kia):
    kq = _hoi(_PubMed({JACC: _md(), CIRC: kia}, {CIRC: EOC}, [CIRC]))[JACC]
    assert kq["status"] == "ok" and kq["ban_song_song"] == {"ket_luan": B.KHONG_THAY}


@pytest.mark.parametrize("nam,cung", [("2025 Dec-2026 Jan", True), ("2024", False)])
def test_nam_lech_mot_van_la_mot_van_ban(nam, cung):
    assert B.cung_van_ban(_md(), _md(nam=nam)) is cung


def test_tac_gia_tap_the_chung_hay_thieu_tac_gia_van_nhan():
    a, b = (
        _md(tac_gia=("A B",), nhom_tac_gia=["Writing Committee Members"]),
        _md(tac_gia=("C D",), nhom_tac_gia=["Writing Committee Members"]),
    )
    assert B.cung_van_ban(a, b) and B.cung_van_ban(a, _md(tac_gia=()))


@pytest.mark.parametrize(
    "pm,ly_do",
    [
        (_PubMed({JACC: _md()}, {}, None), "không trả lời câu tìm"),
        (_PubMed({}, {}, []), "không lấy được tiêu đề"),
        (_PubMed({JACC: _md("Heart failure")}, {}, []), "quá ngắn"),
        (_PubMed({JACC: _md()}, {CIRC: EOC}, [CIRC]), "không đọc được 1 bản"),
    ],
)
def test_khong_do_duoc_thi_noi_ra_khong_im_lang(pm, ly_do):
    kq = _hoi(pm)[JACC]
    assert ly_do in kq["ban_song_song"]["ly_do"]
    assert kq["status"] == "ok" and kq["ban_song_song"]["ket_luan"] == B.CHUA_DO_DUOC
    assert "ban_song_song" not in kq["sources_tried"]
    assert CCR.dong_ban_song_song(kq)[0].startswith("⚪")


def test_loi_bat_ngo_khong_lam_mat_phan_quyet_da_co():
    pm = _PubMed({JACC: _md()}, {}, [])
    pm.tim_ban_co_tin_hieu = lambda cau: 1 / 0
    kq = _hoi(pm)[JACC]
    assert kq["status"] == "ok" and "ZeroDivisionError" in kq["ban_song_song"]["ly_do"]


def test_chi_hoi_cho_pmid_da_ok_va_gop_theo_lo():
    md = {str(i): _md(f"{TD} part{chr(97 + i % 26)}{chr(97 + i // 26)}xyz") for i in range(1, 32)}
    pm = _PubMed({**md, CIRC: _md()}, {CIRC: EOC}, [])
    ra = _hoi(pm, [*md, CIRC])
    assert len(pm.cau) == 3 and "ban_song_song" not in ra[CIRC]  # 31 PMID ok ⇒ 3 câu; PMID đã có tín hiệu không hỏi lại
    assert all(B.LOC_TIN_HIEU in c for c in pm.cau)


def test_cau_tim_bo_tu_de_hong_ca_cau():
    c = B.cau_tim_tieu_de("Crohn's disease in Sjögren patients: evidence-based β-blocker recommendations")
    assert "crohn" not in c and "sjogren[ti]" in c and "evidence[ti]" in c and "based[ti]" in c
    assert B.cau_tim_tieu_de("Reply to Smith") == ""


@pytest.mark.parametrize(
    "tra,mong",
    [
        ({"esearchresult": {"count": "2", "idlist": [TB, CIRC]}}, [TB, CIRC]),
        ({"esearchresult": {"count": "0", "idlist": []}}, []),
        ({"esearchresult": {"count": "900", "idlist": [CIRC]}}, None),
        ({"esearchresult": {"ERROR": "x", "count": "0", "idlist": []}}, None),
        ({}, None),
    ],
)
def test_phep_tim_khong_tra_loi_hay_bi_cat_la_none(monkeypatch, tra, mong):
    monkeypatch.setattr(settings, "ncbi_email", "a@example.org")
    c = PubMedClient()
    monkeypatch.setattr(c, "use_mock", False)
    goi = {}
    monkeypatch.setattr(c.http, "get_json", lambda url, params=None, **kw: goi.update(kw) or tra)
    assert c.tim_ban_co_tin_hieu("x") == mong
    assert goi.get("use_cache") is False


def test_lenh_gop_hoi_that_trang_thai_cua_ban_song_song():
    """`check_citations` dùng lại kết quả đã gộp; bản song song nằm ngoài lô phải được hỏi thật."""
    that = _PubMed({JACC: _md(), CIRC: _md()}, {CIRC: EOC}, [CIRC])
    kq = _hoi(CC._TangNcbiDungLai(that, {JACC: {"status": "ok"}}))[JACC]
    assert kq["status"] == "expression_of_concern"
    assert "PMID " + CIRC in CCR.dong_ban_song_song(kq)[0]
