# -*- coding: utf-8 -*-
"""Bộ đệm đọc tệp có phạm vi của `hoi_dong_cong` — 12/12/2026 (YC-21: hòm việc quá giờ).

Đo `study_readiness.py --study hai-long-benh-nhan-C1a-BVQY175`: 31 giây, ~25 giây trong `hoi_dong_cong.tom_tat` vì đọc
lại CÙNG tệp hàng chục nghìn lần (30 984 lần đếm dòng tệp căn cứ, 18 455 lần đọc biên bản). Bản vá nhớ nội dung tệp
CHỈ trong một phép đo chỉ đọc. Test chốt HÀNH VI:
① ngoài phạm vi: mọi lần đọc đi đĩa (không nhớ gì); ② trong phạm vi: cùng tệp đọc đĩa MỘT lần; ③ tệp đổi giữa chừng
(cỡ khác, hoặc cùng cỡ mà mtime khác) ⇒ đọc lại; ④ lồng nhau dùng chung bộ đệm ngoài cùng, ra khỏi phạm vi thì bộ đệm
hết; ⑤ lỗi giải mã không bị nhớ; ⑥ đếm dòng giữ `errors="replace"` như cũ; ⑦ luồng khác không thừa hưởng bộ đệm;
⑧ `tom_tat` · `tom_tat_cong` · `trach_nhiem` chạy trong MỘT bộ đệm; ⑨ kết quả có đệm == không đệm, mỗi biên bản
đọc đĩa đúng một lần (đề tài giả có biên bản xử lý — đường đọc lại bậc hai khi không đệm).
Ngoại tuyến, đề tài giả, không PII.
"""
from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hoi_dong_cong as HD  # noqa: E402
from test_hoi_dong_tiet_kiem_20261010 import SAP, STUDY, _ghi, _song, _tranh_bien  # noqa: E402
from test_hoi_dong_xu_ly_viec_sua_20261017 import _dg_co_luu_y, _sua_sap, _xl  # noqa: E402

_READ_TEXT_GOC = Path.read_text


@pytest.fixture()
def dem_doc(monkeypatch) -> dict:
    """Đếm số lần ĐỌC ĐĨA theo đường dẫn (bọc `Path.read_text`)."""
    so: dict = {}

    def doc(self, *a, **k):
        so[str(self)] = so.get(str(self), 0) + 1
        return _READ_TEXT_GOC(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", doc)
    return so


def _viet(p: Path, s: str) -> None:
    p.write_text(s, encoding="utf-8", newline="\n")


def test_ngoai_pham_vi_moi_lan_doc_di_dia(tmp_path, dem_doc):
    p = tmp_path / "a.txt"
    _viet(p, "một\nhai\n")
    assert HD._BO_DEM_TEP.get() is None
    assert HD._doc_tep(p) == HD._doc_tep(p) == "một\nhai\n"
    assert HD._so_dong(p) == 2
    assert dem_doc[str(p)] == 3


def test_trong_pham_vi_cung_tep_doc_dia_mot_lan(tmp_path, dem_doc):
    p = tmp_path / "a.txt"
    _viet(p, "một\nhai\nba\n")
    with HD._bo_dem_doc_tep():
        for _ in range(5):
            assert HD._doc_tep(p) == "một\nhai\nba\n"
            assert HD._so_dong(p) == 3
    assert dem_doc[str(p)] == 2  # một lần strict (văn bản) + một lần replace (đếm dòng)


def test_tep_doi_co_giua_chung_thi_doc_lai(tmp_path, dem_doc):
    p = tmp_path / "a.txt"
    _viet(p, "cũ\n")
    with HD._bo_dem_doc_tep():
        assert HD._doc_tep(p) == "cũ\n" and HD._so_dong(p) == 1
        _viet(p, "mới\nthêm dòng\n")
        assert HD._doc_tep(p) == "mới\nthêm dòng\n" and HD._so_dong(p) == 2


def test_tep_doi_cung_co_khac_mtime_thi_doc_lai(tmp_path):
    p = tmp_path / "a.txt"
    _viet(p, "AAAA\n")
    os.utime(p, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
    with HD._bo_dem_doc_tep():
        assert HD._doc_tep(p) == "AAAA\n"
        _viet(p, "BBBB\n")  # cùng cỡ byte
        os.utime(p, ns=(1_700_000_001_000_000_000, 1_700_000_001_000_000_000))
        assert HD._doc_tep(p) == "BBBB\n"


def test_long_nhau_dung_chung_va_ra_khoi_pham_vi_thi_het(tmp_path, dem_doc):
    p = tmp_path / "a.txt"
    _viet(p, "x\n")
    with HD._bo_dem_doc_tep():
        ngoai = HD._BO_DEM_TEP.get()
        HD._doc_tep(p)
        with HD._bo_dem_doc_tep():
            assert HD._BO_DEM_TEP.get() is ngoai
            HD._doc_tep(p)
        assert HD._BO_DEM_TEP.get() is ngoai
        HD._doc_tep(p)
    assert dem_doc[str(p)] == 1
    assert HD._BO_DEM_TEP.get() is None


def test_ra_khoi_pham_vi_khi_co_ngoai_le_thi_van_het_bo_dem(tmp_path):
    with pytest.raises(RuntimeError):
        with HD._bo_dem_doc_tep():
            raise RuntimeError("lỗi giữa chừng")
    assert HD._BO_DEM_TEP.get() is None


def test_loi_giai_ma_khong_bi_nho_va_dem_dong_van_thay_ky_tu_hong(tmp_path, dem_doc):
    p = tmp_path / "hong.txt"
    p.write_bytes(b"dong 1\n\xff\xfe hong\n")
    with HD._bo_dem_doc_tep():
        for _ in range(2):
            with pytest.raises(UnicodeDecodeError):
                HD._doc_tep(p)
        assert HD._so_dong(p) == 2  # errors="replace" như dòng cũ của `_kiem_can_cu`
    assert dem_doc[str(p)] == 3  # hai lần strict (lỗi, không nhớ) + một lần replace


def test_luong_khac_khong_thua_huong_bo_dem(tmp_path):
    thay: list = []
    with HD._bo_dem_doc_tep():
        assert HD._BO_DEM_TEP.get() is not None
        t = threading.Thread(target=lambda: thay.append(HD._BO_DEM_TEP.get()))
        t.start()
        t.join()
    assert thay == [None]


@pytest.fixture()
def de_tai(tmp_path: Path, monkeypatch) -> Path:
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    _viet(out / SAP, "\n".join(f"Dòng {i} của SAP" for i in range(1, 21)) + "\n")
    _viet(out / "G4_checkpoint.json", '{"gate": "G4"}\n')
    monkeypatch.setattr(HD, "KIEM_NHIEM_VU", {"G4-T1": ("kiểm giả", lambda _o, _s: [])})
    _song(monkeypatch)
    goc = _ghi(out, _dg_co_luu_y())
    _sua_sap(out, "\n".join(f"Dòng {i} của SAP đã sửa theo biên bản" for i in range(1, 21)) + "\n")
    _ghi(out, _xl(goc, "giam-khao-cong:RQ5:1"))  # biên bản xử lý ⇒ đường đọc lại biên bản (bậc hai) khi không đệm
    _ghi(out, _tranh_bien())
    _ghi(out, _tranh_bien("DP-G4-2"))
    return out


@pytest.mark.parametrize("ten", ["tom_tat", "tom_tat_cong", "trach_nhiem"])
def test_phep_do_chay_trong_mot_bo_dem(de_tai, monkeypatch, ten):
    thay: list = []
    goc = HD.doc_bien_ban

    def ghi_lai(*a, **k):
        thay.append(HD._BO_DEM_TEP.get())
        return goc(*a, **k)
    monkeypatch.setattr(HD, "doc_bien_ban", ghi_lai)
    if ten == "tom_tat":
        HD.tom_tat(de_tai)
    elif ten == "tom_tat_cong":
        HD.tom_tat_cong("G4", de_tai)
    else:
        HD.trach_nhiem(STUDY, "G4", de_tai)
    assert thay, f"{ten} không đọc biên bản — phép thử sai nhánh"
    assert all(d is not None for d in thay), f"{ten} đọc biên bản NGOÀI bộ đệm"
    assert all(d is thay[0] for d in thay), f"{ten} không dùng chung MỘT bộ đệm cho cả lượt"
    assert HD._BO_DEM_TEP.get() is None


@pytest.mark.parametrize("ten", ["tom_tat_cong", "trach_nhiem"])
def test_co_dem_bang_khong_dem_va_moi_bien_ban_doc_dia_mot_lan(de_tai, dem_doc, ten):
    goi = ((lambda f: f("G4", de_tai)) if ten == "tom_tat_cong" else (lambda f: f(STUDY, "G4", de_tai)))
    ham = getattr(HD, ten)
    bien_ban = {str(p) for p in (HD.thu_muc_bien_ban(de_tai) / "G4").glob("*.json")}
    khong_dem = goi(ham.__wrapped__)
    so_khong_dem = sum(dem_doc.values())
    assert max(dem_doc[b] for b in bien_ban) >= 2, "phép thử phải đi qua đường đọc lại biên bản khi không đệm"
    dem_doc.clear()
    co_dem = goi(ham)
    assert co_dem == khong_dem
    assert sum(dem_doc.values()) < so_khong_dem
    assert {b: dem_doc.get(b, 0) for b in bien_ban} == {b: 1 for b in bien_ban}
    if ten == "tom_tat_cong":  # trach_nhiem còn đọc tệp ngoài hoi_dong_cong (chấm sống) — không thuộc bộ đệm này
        assert max(dem_doc.values()) <= 2  # mỗi tệp tối đa hai lần (văn bản strict + đếm dòng replace)
        assert co_dem["so_bien_ban_hieu_luc"] >= 3, "đề tài giả phải có biên bản hiệu lực thật để so"
