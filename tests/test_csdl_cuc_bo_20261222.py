"""Lượt quét trực tuyến ghi CSDL trên đĩa máy rồi trả về OneDrive (22/12/2026) — app/utils/csdl_cuc_bo.py."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from app import database
from app.utils import csdl_cuc_bo as cb


def _tao(p, n):
    p.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(p))) as c:
        c.execute("CREATE TABLE IF NOT EXISTS t(x)")
        c.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(n)])
        c.commit()


def _them(p, n=1):
    with closing(sqlite3.connect(str(p))) as c:
        c.executemany("INSERT INTO t VALUES (?)", [(99,)] * n)
        c.commit()


def _dem(p):
    with closing(sqlite3.connect(str(p))) as c:
        return c.execute("SELECT count(*) FROM t").fetchone()[0]


class _CaiDat(SimpleNamespace):
    def resolved_database_url(self):
        return self.database_url


@pytest.fixture
def san(tmp_path, monkeypatch):
    goc = tmp_path / "Library" / "CloudStorage" / "OneDrive-Personal" / "data" / "medical_ebm.db"
    _tao(goc, 3)
    monkeypatch.setenv("EBM_CSDL_CUC_BO_DIR", str(tmp_path / "cuc-bo"))
    monkeypatch.delenv("EBM_CSDL_CUC_BO", raising=False)
    return SimpleNamespace(goc=goc, dir=tmp_path / "cuc-bo", cd=_CaiDat(database_url=f"sqlite:///{goc.as_posix()}"))


def _im(_):
    return None


def _so(san):
    return json.loads(next(san.dir.glob("*.json")).read_text(encoding="utf-8"))


def test_ghi_tren_dia_may_roi_tra_ve(san):
    cu = san.cd.database_url
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
        assert tep.parent == san.dir and san.cd.database_url.endswith(tep.name)
        _them(tep, 2)
        assert _dem(san.goc) == 3                       # trong lượt, OneDrive không bị ghi
    assert _dem(san.goc) == 5 and san.cd.database_url == cu
    assert _so(san)["cho_tra"] is False
    assert _dem(next(san.dir.glob("truoc-*.db"))) == 3  # còn bản trước khi trả


@pytest.mark.parametrize("url", ["postgresql://x/y", "sqlite:///tuong-doi/a.db"])
def test_khong_can_thiep_ngoai_pham_vi(san, url):
    san.cd.database_url = url
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im) as tep:
        assert tep is None and san.cd.database_url == url
    assert not san.dir.exists()


def test_ngoai_onedrive_tat_hoac_chua_co_thi_chay_thang(san, tmp_path, monkeypatch):
    khac = tmp_path / "o-may" / "a.db"
    _tao(khac, 1)
    assert cb.tep_can_lay_ra(f"sqlite:///{khac.as_posix()}") is None
    assert cb.tep_can_lay_ra(f"sqlite:///{san.goc.with_name('chua-co.db').as_posix()}") is None
    assert cb.tep_can_lay_ra(san.cd.database_url) == san.goc
    monkeypatch.setenv("EBM_CSDL_CUC_BO", "0")
    assert cb.tep_can_lay_ra(san.cd.database_url) is None


def test_nhan_ra_thu_muc_onedrive_ca_hai_may():
    from pathlib import PurePosixPath, PureWindowsPath
    assert cb.trong_onedrive(PurePosixPath("/Users/a/Library/CloudStorage/X/data/m.db"))
    assert cb.trong_onedrive(PureWindowsPath(r"C:\Users\a\OneDrive - Benh vien\data\m.db"))
    assert not cb.trong_onedrive(PurePosixPath("/Users/a/.ebm-csdl/m.db"))


def test_goc_doi_giua_luot_thi_khong_ghi_de(san):
    with pytest.raises(cb.LoiCsdlCucBo, match="KHÔNG ghi đè"):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
            _them(tep, 5)
            _them(san.goc, 1)
    assert _dem(san.goc) == 4                                 # phần của máy khác còn nguyên
    assert _dem(next(san.dir.glob("giu-*xung-dot*.db"))) == 8   # phần của lượt này được giữ
    assert _so(san)["cho_tra"] is False


def test_tra_khong_duoc_thi_giu_ban_cuc_bo_va_luot_sau_dung_tiep(san, monkeypatch):
    that = cb._chep_csdl

    def hong_khi_tra(nguon, dich):
        if dich == san.goc:
            raise sqlite3.OperationalError("attempt to write a readonly database")
        that(nguon, dich)

    monkeypatch.setattr(cb, "_chep_csdl", hong_khi_tra)
    nghi = []
    with pytest.raises(cb.LoiCsdlCucBo, match="readonly"):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=nghi.append) as tep:
            _them(tep, 4)
    assert nghi == [c for c in cb.CHO_THU_LAI if c] and _dem(san.goc) == 3
    monkeypatch.setattr(cb, "_chep_csdl", that)
    loi_bao = []
    with cb.phien_ghi_cuc_bo(san.cd, bao=loi_bao.append, ngu=_im) as tep:
        assert _dem(tep) == 7
    assert "dùng tiếp" in loi_bao[0] and _dem(san.goc) == 7


def test_tra_thu_lai_bang_ket_noi_moi(san, monkeypatch):
    that, lan = cb._chep_csdl, []

    def hong_hai_lan(nguon, dich):
        if dich == san.goc:
            lan.append(1)
            if len(lan) < 3:
                raise sqlite3.OperationalError("attempt to write a readonly database")
        that(nguon, dich)

    monkeypatch.setattr(cb, "_chep_csdl", hong_hai_lan)
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
        _them(tep)
    assert len(lan) == 3 and _dem(san.goc) == 4


def test_ban_vua_ghi_khong_khop_thi_khong_coi_la_xong(san, monkeypatch):
    monkeypatch.setattr(cb, "_chep_csdl", lambda n, d, that=cb._chep_csdl: None if d == san.goc else that(n, d))
    with pytest.raises(cb.LoiCsdlCucBo, match="không khớp"):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
            _them(tep)
    assert _so(san)["cho_tra"] is True


def test_ban_cuc_bo_hong_thi_khong_tra(san):
    with pytest.raises(cb.LoiCsdlCucBo, match="quick_check"):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
            tep.write_bytes(b"khong phai sqlite" * 100)
    assert _dem(san.goc) == 3


def test_khoi_nem_loi_van_tra_va_nem_dung_loi(san):
    with pytest.raises(ZeroDivisionError):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
            _them(tep)
            1 / 0
    assert _dem(san.goc) == 4


def test_hai_luot_cung_luc_thi_luot_sau_bi_tu_choi(san):
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
        khac = _CaiDat(database_url=f"sqlite:///{san.goc.as_posix()}")
        with pytest.raises(cb.LoiCsdlCucBo, match="không chạy chồng"):
            with cb.phien_ghi_cuc_bo(khac, bao=_im, ngu=_im):
                pass
        _them(tep)
    assert _dem(san.goc) == 4
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im):   # khoá đã nhả
        pass


def _bi_cat_khi_dang_tra(san, sau_khi_ghi):
    """Dựng lại trạng thái đĩa của một lượt chết đúng lúc đang trả."""
    ban = cb.BanCucBo(san.goc, ngu=_im)
    ban.dir.mkdir(parents=True, exist_ok=True)
    ban.lay()
    _them(ban.tep, 6)
    ban._ghi_so({**ban._doc_so(), "dang_ghi": True})
    sau_khi_ghi(ban)
    return ban


def _dut_giua_giao_dich(goc):
    """Để lại đúng dấu vết của tiến trình bị giết giữa lúc ghi: tệp ghi dở + nhật ký hoàn tác còn nóng."""
    nk = goc.with_name(goc.name + "-journal")
    with closing(sqlite3.connect(str(goc), isolation_level=None)) as c:
        c.execute("PRAGMA cache_size=1")
        c.execute("BEGIN")
        c.executemany("INSERT INTO t VALUES (?)", [("x" * 500,)] * 400)
        do_dang, nhat_ky = goc.read_bytes(), nk.read_bytes()
        c.execute("ROLLBACK")
    goc.write_bytes(do_dang)
    nk.write_bytes(nhat_ky)


def test_chet_giua_luc_tra_thi_ban_cuc_bo_cuu_lai(san):
    ban = _bi_cat_khi_dang_tra(san, lambda b: _dut_giua_giao_dich(san.goc))
    truoc = ban.dir / f"truoc-{ban.tep.name}"
    _tao(truoc, 3)
    ban_tot = truoc.read_bytes()
    assert not cb._nguyen_ven(san.goc)
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
        assert _dem(tep) == 9
        _them(tep)
    assert _dem(san.goc) == 10 and truoc.read_bytes() == ban_tot   # bản dở không đè bản tốt


def test_chet_ngay_sau_khi_tra_xong_thi_khong_bao_xung_dot(san):
    _bi_cat_khi_dang_tra(san, lambda b: cb._chep_csdl(b.tep, san.goc))
    loi_bao = []
    with cb.phien_ghi_cuc_bo(san.cd, bao=loi_bao.append, ngu=_im) as tep:
        assert _dem(tep) == 9
    assert "đã chụp" in loi_bao[0] and not list(san.dir.glob("giu-*"))


def test_chua_tra_ma_goc_da_doi_thi_giu_rieng_va_chup_moi(san):
    ban = cb.BanCucBo(san.goc, ngu=_im)
    ban.dir.mkdir(parents=True, exist_ok=True)
    ban.lay()
    _them(ban.tep, 6)
    _them(san.goc, 1)
    with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im) as tep:
        assert _dem(tep) == 4
    assert _dem(next(san.dir.glob("giu-*"))) == 9 and _dem(san.goc) == 4


def _het_gio(_nguon, _dich):
    raise OSError(60, "Operation timed out")


def _chup_ra_rac(_nguon, dich):
    dich.write_bytes(b"khong phai sqlite" * 100)


@pytest.mark.parametrize("chep", [_het_gio, _chup_ra_rac])
def test_khong_lay_duoc_thi_noi_ro_va_khong_dung_goc(san, monkeypatch, chep):
    monkeypatch.setattr(cb, "_chep_csdl", chep)
    with pytest.raises(cb.LoiCsdlCucBo, match="không lấy được"):
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im):
            raise AssertionError("không được chạy lượt khi chưa có CSDL")
    assert _dem(san.goc) == 3


def test_engine_that_ghi_vao_ban_cuc_bo(san, monkeypatch):
    """Dây thật: engine SQLAlchemy của app phải đổi theo, kể cả khi đã mở sẵn trước đó."""
    from sqlalchemy import text

    monkeypatch.setattr(database, "settings", san.cd)
    database.dat_lai_engine()
    try:
        with database.get_engine().connect() as c:
            assert c.execute(text("SELECT count(*) FROM t")).scalar() == 3
        with cb.phien_ghi_cuc_bo(san.cd, bao=_im, ngu=_im):
            with database.get_engine().begin() as c:
                c.execute(text("INSERT INTO t VALUES (1)"))
            assert _dem(san.goc) == 3
        assert _dem(san.goc) == 4
        assert san.goc.name in str(database.get_engine().url)
    finally:
        database.dat_lai_engine()


@pytest.mark.parametrize("hong,ma", [(False, 0), (True, 4)])
def test_run_py_live_update_di_qua_ban_cuc_bo(monkeypatch, capsys, hong, ma):
    from contextlib import contextmanager

    import app.main as m
    import run

    thu_tu = []

    @contextmanager
    def gia(_settings, **_kw):
        thu_tu.append("mở")
        yield None
        thu_tu.append("trả")
        if hong:
            raise cb.LoiCsdlCucBo("chưa trả được")

    monkeypatch.setattr(cb, "phien_ghi_cuc_bo", gia)
    monkeypatch.setattr(m, "cmd_live_update", lambda **k: thu_tu.append("quét") or {"deployment_status": "PASS"})
    monkeypatch.setattr("sys.argv", ["run.py", "live-update"])
    assert (run.main() or 0) == ma
    assert thu_tu == ["mở", "quét", "trả"]
    assert ("chưa trả được" in capsys.readouterr().out) is hong
