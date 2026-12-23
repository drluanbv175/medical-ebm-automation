# -*- coding: utf-8 -*-
"""Kiểm toàn diện 23/12/2026 — hai lỗi đo được khi chạy trên đề tài thật.

(1) app.log nằm trong OneDrive: bản sao xung đột chồng chất; OneDrive bận thì mỗi dòng nhật ký in một vết lỗi dài.
(2) Thước đo Word đếm ô kiểm ☐/☑/☒ là ký tự trang trí trong khi cửa ra Word cố ý giữ chúng ⇒ đỏ không sửa được.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import chuan_trinh_bay as CTB  # noqa: E402
import kiem_chi_tiet_he_nghien_cuu as KC  # noqa: E402
import xuat_docx_chuan as XDC  # noqa: E402

from app.utils import logging_config as LC  # noqa: E402


@pytest.fixture
def dat_kho(monkeypatch):
    monkeypatch.delenv("EBM_LOG_DIR", raising=False)

    def _dat(duong: Path) -> None:
        monkeypatch.setattr(LC, "settings", SimpleNamespace(archive_dir=duong))
    return _dat


@pytest.mark.parametrize("goc", ["OneDrive-Personal", "OneDrive", "Dropbox", "CloudStorage"])
def test_repo_trong_thu_muc_dong_bo_thi_nhat_ky_ra_ngoai(dat_kho, tmp_path, goc):
    dat_kho(tmp_path / goc / "repo" / "data" / "archive")
    ra = LC.thu_muc_nhat_ky()
    assert ra == Path.home() / ".ebm-logs" / "medical-ebm-automation"
    assert goc not in ra.parts


def test_repo_ngoai_thu_muc_dong_bo_giu_nguyen_cho_cu(dat_kho, tmp_path):
    kho = tmp_path / "repo" / "data" / "archive"
    dat_kho(kho)
    assert LC.thu_muc_nhat_ky() == kho


def test_bien_moi_truong_thang_moi_mac_dinh(dat_kho, tmp_path, monkeypatch):
    dat_kho(tmp_path / "OneDrive" / "repo" / "data" / "archive")
    monkeypatch.setenv("EBM_LOG_DIR", str(tmp_path / "rieng"))
    assert LC.thu_muc_nhat_ky() == tmp_path / "rieng"


def test_setup_logging_dung_dung_thu_muc_va_lop(tmp_path, monkeypatch):
    monkeypatch.setenv("EBM_LOG_DIR", str(tmp_path / "rieng"))
    goc = logging.getLogger()
    cu_tay, cu_muc = list(goc.handlers), goc.level
    monkeypatch.setattr(LC, "_CONFIGURED", False)
    try:
        LC.setup_logging()
        moi = [h for h in goc.handlers if h not in cu_tay]
        tep = [h for h in moi if isinstance(h, LC.TepNhatKy)]
        assert [Path(h.baseFilename) for h in tep] == [(tmp_path / "rieng" / "app.log")]
        for h in moi:
            goc.removeHandler(h)
            h.close()
    finally:
        goc.handlers[:] = cu_tay
        goc.setLevel(cu_muc)


class _Treo:
    """Luồng ghi của đĩa mạng treo: mọi lần ghi đều hết giờ."""

    def write(self, _):
        raise TimeoutError(60, "Operation timed out")

    def flush(self):
        return None

    def tell(self):
        return 0

    def seek(self, *_):
        return 0


def test_ghi_hong_chi_bao_mot_dong_roi_thoi(tmp_path, capsys):
    tay = LC.TepNhatKy(tmp_path / "app.log", encoding="utf-8")
    tay.setFormatter(logging.Formatter("%(message)s"))
    so = logging.Logger("thu")
    so.addHandler(tay)
    so.info("dòng một")
    dong_that, tay.stream = tay.stream, _Treo()
    for i in range(5):
        so.info("dòng hỏng %s", i)
    err = capsys.readouterr().err
    tay.stream = dong_that
    tay.close()
    assert err.count("ngừng ghi tệp nhật ký") == 1, err
    assert "Traceback" not in err and "Logging error" not in err
    assert (tmp_path / "app.log").read_text(encoding="utf-8") == "dòng một\n"


def test_o_kiem_cua_bieu_mau_khong_phai_ky_tu_trang_tri():
    assert CTB.dem_ky_tu_trang_tri("Có vì lý do chi phí không? ☐ 1. Có ☑ 2. Không ☒ Không nhớ") == 0


def test_ky_tu_trang_tri_that_van_bi_dem():
    assert CTB.dem_ky_tu_trang_tri("🔴 ✅ ║ ☐") == 3


@pytest.mark.parametrize("nhom", ["_THAY_KY_HIEU", "_BO_HAN"])
def test_moi_ky_tu_cua_hai_bang_thay_va_bo_deu_bi_dem_tru_o_kiem(nhom):
    for ch in getattr(CTB, nhom):
        assert CTB.dem_ky_tu_trang_tri(ch) == (0 if ch in CTB.O_KIEM_MAU else len(ch)), repr(ch)


@pytest.mark.parametrize("chu,so", [("Phiếu: ☐ Có ☐ Không", 0), ("Phiếu: 🔴 Có", 1)])
def test_hai_bo_do_word_cung_mot_ket_qua(tmp_path, chu, so):
    from docx import Document

    doc = Document()
    doc.add_paragraph().add_run(chu).font.name = CTB.FONT_CHUAN
    p = tmp_path / "phieu.docx"
    doc.save(p)
    assert KC.kiem_docx(p)["ky_tu_la"] == so
    assert XDC.do_ky_tu_la(p) == so
