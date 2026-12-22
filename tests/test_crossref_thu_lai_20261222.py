"""Bộ hỏi rút bài theo DOI phải thử lại khi Crossref bận (diễn tập C1a 22/12/2026).

Một lần HTTP 429 ở một DOI làm DOI đó mất kết luận, trục trích dẫn mở và gói G10 bị giữ lại — trong khi hỏi lại sau vài
giây là có câu trả lời. Ngoại tuyến: `urlopen` và `time.sleep` đều được thay."""
from __future__ import annotations

import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

import chay_xuyen_suot as CXS  # noqa: E402

from app.sources import crossref_retraction as CR  # noqa: E402

DOI = "10.1000/thu.lai"


def _http(ma: int, cho=None):
    return urllib.error.HTTPError("https://api.crossref.org", ma, "x", {"Retry-After": cho} if cho else {}, None)


def _dung(monkeypatch, kich_ban):
    """Thay mạng bằng danh sách câu trả lời theo thứ tự; trả (các lần gọi, các khoảng chờ)."""
    goi, cho = [], []

    def urlopen(req, timeout=None):
        x = kich_ban[len(goi)]
        goi.append(req.full_url)
        if isinstance(x, BaseException):
            raise x
        return io.BytesIO(json.dumps({"message": x}).encode("utf-8"))
    monkeypatch.setattr(CR.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(CR.time, "sleep", cho.append)
    return goi, cho


@pytest.mark.parametrize("loi", [_http(429), _http(503), urllib.error.URLError("mất mạng"), TimeoutError()])
def test_loi_tam_thoi_thi_hoi_lai(monkeypatch, loi):
    goi, cho = _dung(monkeypatch, [loi, {"title": ["Bài"]}])
    assert CR.CrossrefRetraction().check([DOI])[DOI]["status"] == "ok"
    assert len(goi) == 2 and cho == [2.0]


def test_tin_hieu_rut_bai_khong_mat_vi_mot_lan_ban(monkeypatch):
    _dung(monkeypatch, [_http(429), {"title": ["Bài"], "updated-by": [{"type": "retraction", "DOI": "10.1/tb"}]},
                        {"title": ["Retraction notice"]}])
    assert CR.CrossrefRetraction().check([DOI])[DOI]["status"] == "retracted"


def test_ban_mai_thi_dung_va_van_la_khong_biet(monkeypatch):
    goi, cho = _dung(monkeypatch, [_http(429)] * 9)
    kq = CR.CrossrefRetraction().check([DOI])[DOI]
    assert kq["status"] == "unknown_fetch_error" and "429" in kq["reason"]
    assert len(goi) == 3 and cho == [2.0, 4.0]


@pytest.mark.parametrize("ma,tt", [(404, "unresolved"), (400, "unknown_fetch_error")])
def test_cau_tra_loi_that_thi_khong_hoi_lai(monkeypatch, ma, tt):
    goi, cho = _dung(monkeypatch, [_http(ma)] * 3)
    assert CR.CrossrefRetraction().check([DOI])[DOI]["status"] == tt
    assert len(goi) == 1 and cho == []


@pytest.mark.parametrize("xin,cho_that", [("7", 7.0), ("1", 2.0), ("9999", 20.0),
                                           ("Wed, 21 Oct 2026 07:28:00 GMT", 2.0)])
def test_theo_so_giay_may_chu_xin_nhung_co_tran(monkeypatch, xin, cho_that):
    _, cho = _dung(monkeypatch, [_http(429, xin), {"title": ["Bài"]}])
    CR.CrossrefRetraction().check([DOI])
    assert cho == [cho_that]


def test_agent_duoc_bao_tra_lai_truoc_khi_sua_tai_lieu(tmp_path, monkeypatch):
    c = CXS.NguCanh("ZZ-THU-LAI", exports=tmp_path / "exports", so=CXS.SoBienNhan(tmp_path / "so.json"))
    monkeypatch.setattr(c, "rut_bai_theo_ma", lambda: ([], [], [f"doi:{DOI}"]))
    b = CXS._nhac_rut_bai(c, CXS.Buoc("G10.noi_dung", "G10", CXS.AGENT, "chưa đạt"))
    assert any(DOI in x and "kiem_rut_bai_trich_dan.py" in x and "--ghi" in x for x in b.chi_tiet)
    monkeypatch.setattr(c, "rut_bai_theo_ma", lambda: ([], [], []))
    assert not CXS._nhac_rut_bai(c, CXS.Buoc("G10.noi_dung", "G10", CXS.AGENT, "chưa đạt")).chi_tiet
