# -*- coding: utf-8 -*-
"""F7 (đánh giá khoá cổng 21/12/2026) — thư mục test sót trong exports/: nhận diện, bộ quét cổng bỏ qua, công cụ dời
ra ngoài OneDrive có chạy thử/từ chối, và chốt conftest (canh ghi vào đề tài thật + thư mục test mới cuối phiên).

Mọi tệp test tự dựng trong tmp_path; không ghi vào exports/ thật."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import thu_muc_test_exports as TMTE  # noqa: E402

DENYLIST = 'REAL_STUDY_DENYLIST: frozenset = frozenset({\n    "de-tai-that-A",\n    "TEST-THAT-BI-DANH",\n})\n'


def _goc(tmp_path: Path, denylist: str | None = DENYLIST) -> Path:
    """Cây giả: <tmp>/Claude AI/medical/{tools/gate_contract.py, exports/}."""
    goc = tmp_path / "Claude AI" / "medical"
    (goc / "tools").mkdir(parents=True)
    (goc / "exports").mkdir()
    if denylist is not None:
        (goc / "tools" / "gate_contract.py").write_text(denylist, encoding="utf-8", newline="\n")
    TMTE.de_tai_that.cache_clear()
    return goc


def _de_tai(goc: Path, ten: str, so_tep: int = 2) -> Path:
    d = goc / "exports" / ten
    d.mkdir()
    (d / "study_meta.json").write_text(json.dumps({"study": ten}), encoding="utf-8", newline="\n")
    for i in range(so_tep - 1):
        (d / f"G0_{i}.md").write_text(f"nội dung {i}\n", encoding="utf-8", newline="\n")
    return d


@pytest.fixture(autouse=True)
def _xoa_bo_nho_dem():
    TMTE.de_tai_that.cache_clear()
    yield
    TMTE.de_tai_that.cache_clear()


# ── nhận diện ────────────────────────────────────────────────────────────────────────────────────────────────────


def test_la_ma_test_theo_tien_to_va_tru_de_tai_that(tmp_path):
    goc = _goc(tmp_path)
    assert TMTE.la_ma_test("PYTEST-G2-QUALITY-CLI", goc)
    assert TMTE.la_ma_test("TEST-VONG15-NI-CLI", goc)
    assert not TMTE.la_ma_test("pytest-chu-thuong", goc)
    assert not TMTE.la_ma_test("hai-long-benh-nhan-C1a-BVQY175", goc)
    assert not TMTE.la_ma_test("", goc)
    # bí danh đề tài thật mang tiền tố test vẫn là ĐỀ TÀI THẬT (so NFC + casefold)
    assert not TMTE.la_ma_test("TEST-THAT-BI-DANH", goc)
    assert not TMTE.la_ma_test("test-that-bi-danh".upper(), goc)


def test_danh_sach_de_tai_that_doc_tu_gate_contract_that():
    ds = TMTE.de_tai_that(ROOT)
    assert ds is not None and "hai-long-benh-nhan-c1a-bvqy175" in ds and "btm-dtd2-ngoai-tru-bvqy175" in ds


def test_khong_doc_duoc_denylist_thi_none(tmp_path):
    goc = _goc(tmp_path, denylist=None)
    assert TMTE.de_tai_that(goc) is None
    goc2 = _goc(tmp_path / "x", denylist="REAL_STUDY_DENYLIST = frozenset({ham()})\n")
    assert TMTE.de_tai_that(goc2) is None


def test_liet_ke_chi_lay_thu_muc_test(tmp_path):
    goc = _goc(tmp_path)
    _de_tai(goc, "PYTEST-A", 3)
    _de_tai(goc, "TEST-B", 1)
    _de_tai(goc, "de-tai-that-A")
    _de_tai(goc, "gia-lap-C1a")
    (goc / "exports" / "PYTEST-tep-khong-phai-thu-muc").write_text("x", encoding="utf-8", newline="\n")
    ds = TMTE.liet_ke(goc / "exports", goc)
    assert [x["ten"] for x in ds] == ["PYTEST-A", "TEST-B"]
    assert [x["so_tep"] for x in ds] == [3, 1]
    assert TMTE.ten_thu_muc_test(goc / "exports", goc) == ["PYTEST-A", "TEST-B"]
    assert [d.name for d in TMTE.thu_muc_de_tai_that(goc / "exports", goc)] == ["de-tai-that-A"]


# ── dời ra ngoài OneDrive ────────────────────────────────────────────────────────────────────────────────────────


def _sync(muc):
    return lambda: {"muc": muc, "chi_tiet": [f"đo giả {muc}"]}


def test_don_doi_thu_muc_test_kem_manifest_va_giu_nguyen_phan_khac(tmp_path):
    goc = _goc(tmp_path)
    a = _de_tai(goc, "PYTEST-A", 3)
    noi_dung_a = sorted(p.relative_to(a).as_posix() for p in a.rglob("*") if p.is_file())
    _de_tai(goc, "de-tai-that-A")
    _de_tai(goc, "gia-lap-C1a")
    dich = tmp_path / "rac"
    kq = TMTE.don(goc / "exports", dich_goc=dich, goc=goc, do_sync=_sync("vang"),
                  bay_gio=datetime(2026, 12, 21, 12, 0, 0))
    assert kq["ket"] == "da_doi" and kq["da_doi"] == ["PYTEST-A"] and kq["sync_safety"] == "vang"
    assert not a.exists()
    assert (goc / "exports" / "de-tai-that-A").is_dir() and (goc / "exports" / "gia-lap-C1a").is_dir()
    moi = dich / "20261221-120000" / "PYTEST-A"
    assert sorted(p.relative_to(moi).as_posix() for p in moi.rglob("*") if p.is_file()) == noi_dung_a
    mf = json.loads((dich / "20261221-120000" / "MANIFEST.json").read_text(encoding="utf-8"))
    muc = mf["thu_muc"][0]
    assert muc["ten"] == "PYTEST-A" and muc["so_tep"] == 3 and muc["goc"] == str(a)
    assert muc["bam_cay"] == TMTE._bam_cay(moi)["bam_cay"]


@pytest.mark.parametrize("muc", ["do", "chua_do"])
def test_don_tu_choi_khi_onedrive_chua_an_toan(tmp_path, muc):
    goc = _goc(tmp_path)
    a = _de_tai(goc, "PYTEST-A")
    kq = TMTE.don(goc / "exports", dich_goc=tmp_path / "rac", goc=goc, do_sync=_sync(muc))
    assert kq["ket"] == "tu_choi" and a.is_dir() and not (tmp_path / "rac").exists()


def test_don_tu_choi_khi_khong_doc_duoc_de_tai_that(tmp_path):
    goc = _goc(tmp_path, denylist=None)
    a = _de_tai(goc, "PYTEST-A")
    kq = TMTE.don(goc / "exports", dich_goc=tmp_path / "rac", goc=goc, do_sync=_sync("xanh"))
    assert kq["ket"] == "tu_choi" and "REAL_STUDY_DENYLIST" in kq["ly_do"][0] and a.is_dir()


@pytest.mark.parametrize("dich_tuong_doi", ["Claude AI/_rac", "Library/CloudStorage/OneDrive-Personal/rac"])
def test_don_tu_choi_dich_trong_cay_hoac_onedrive(tmp_path, dich_tuong_doi):
    goc = _goc(tmp_path)
    a = _de_tai(goc, "PYTEST-A")
    kq = TMTE.don(goc / "exports", dich_goc=tmp_path / dich_tuong_doi, goc=goc, do_sync=_sync("xanh"))
    assert kq["ket"] == "tu_choi" and a.is_dir()


def test_don_sach_khi_khong_co_gi(tmp_path):
    goc = _goc(tmp_path)
    _de_tai(goc, "de-tai-that-A")
    assert TMTE.don(goc / "exports", dich_goc=tmp_path / "rac", goc=goc, do_sync=_sync("xanh"))["ket"] == "sach"


def test_cli_chay_thu_ma_thoat_va_json(tmp_path):
    goc = _goc(tmp_path)
    _de_tai(goc, "PYTEST-A")
    cmd = [sys.executable, "-B", str(ROOT / "tools" / "thu_muc_test_exports.py"), "--exports", str(goc / "exports")]
    r = subprocess.run(cmd + ["--json"], capture_output=True, text=True, encoding="utf-8")
    # cây giả không có gate_contract ở BASE của công cụ ⇒ dùng denylist thật của repo: PYTEST-A vẫn là thư mục test
    assert r.returncode == TMTE.MA_THOAT_CO_SOT, r.stderr
    assert json.loads(r.stdout)["so"] == 1
    shutil.rmtree(goc / "exports" / "PYTEST-A")
    r2 = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    assert r2.returncode == 0 and "không còn thư mục test sót" in r2.stdout


# ── bộ quét cổng bỏ thư mục test ────────────────────────────────────────────────────────────────────────────────


def test_nguyen_tac_cong_thong_bao_bo_thu_muc_test(tmp_path, monkeypatch, capsys):
    import nguyen_tac_cong as NTC
    import qms_chung as Q

    goc = _goc(tmp_path)
    for ten in ("PYTEST-A", "TEST-B", "de-tai-that-A", "khac-1"):
        _de_tai(goc, ten)
    da_quet = []
    monkeypatch.setattr(Q, "BASE", goc)
    monkeypatch.setattr(NTC, "thong_bao", lambda st, d: da_quet.append(st) or [])
    assert NTC.main(["thong-bao", "--json"]) == 0
    assert da_quet == ["de-tai-that-A", "khac-1"]
    # gọi đích danh vẫn báo được
    da_quet.clear()
    NTC.main(["thong-bao", "--json", "--study", "PYTEST-A"])
    assert da_quet == ["PYTEST-A"]
    capsys.readouterr()


# ── chốt conftest ───────────────────────────────────────────────────────────────────────────────────────────────


def test_conftest_bao_thu_muc_test_moi_so_voi_dau_phien(tmp_path, monkeypatch):
    from tests import conftest as C

    goc = _goc(tmp_path)
    _de_tai(goc, "PYTEST-CU")
    monkeypatch.setattr(C, "_EXPORTS_THAT", goc / "exports")
    monkeypatch.setattr(C, "_THU_MUC_TEST_DAU", frozenset({"PYTEST-CU"}))
    assert C.thu_muc_test_moi() == []
    _de_tai(goc, "PYTEST-MOI")
    _de_tai(goc, "de-tai-that-A")
    assert C.thu_muc_test_moi() == ["PYTEST-MOI"]


def test_thu_muc_de_tai_that_ca_chua_co(tmp_path):
    goc = _goc(tmp_path)
    co = _de_tai(goc, "DE-TAI-THAT-A")  # khác hoa thường với tên đã khai: vẫn là đề tài đó, không thêm bản thứ hai
    ds = TMTE.thu_muc_de_tai_that(goc / "exports", goc, ca_chua_co=True)
    assert co in ds and {TMTE._chuan(d.name) for d in ds} == set(TMTE.de_tai_that(goc)) and len(ds) > 1
    assert len(ds) == len(TMTE.de_tai_that(goc))
    assert TMTE.thu_muc_de_tai_that(goc / "exports", goc) == [co]
    assert TMTE.thu_muc_de_tai_that(goc / "khong-co", goc) == []


@pytest.mark.parametrize("ma", ["hai-long-benh-nhan-C1a-BVQY175", "btm-dtd2-ngoai-tru-BVQY175"])
def test_conftest_canh_ghi_moi_de_tai_that_da_khai(ma):
    """Canh cả khi cây không có hồ sơ (CI): phép thử tạo ra thư mục đó thì ở máy bác sĩ là ghi đè hồ sơ thật."""
    from tests import conftest as C

    canh = [c for c in C._CANH_DE_TAI_THAT if c.goc.name == ma]
    assert len(canh) == 1 and canh[0] in C.cac_canh()
    assert canh[0].tuong_doi(ROOT / "exports" / ma / "study_meta.json") == "study_meta.json"


def _unlink_kieu_windows(monkeypatch):
    """Mô phỏng Windows: tệp chỉ-đọc không unlink được (POSIX cho xoá nên Mac/Linux không tái hiện lỗi CI 21/12)."""
    import os
    import stat

    that = os.unlink

    def gia(path, *, dir_fd=None):
        if not os.stat(path, dir_fd=dir_fd, follow_symlinks=False).st_mode & stat.S_IWUSR:
            raise PermissionError(13, "Access is denied (mô phỏng Windows)", str(path))
        return that(path, dir_fd=dir_fd)

    monkeypatch.setattr(os, "unlink", gia)
    monkeypatch.setattr(os, "remove", gia)


def _cay_co_tep_chi_doc(tmp_path):
    import os
    import stat

    d = tmp_path / "PYTEST-CHI-DOC"
    (d / "02_raw_readonly").mkdir(parents=True)
    tep = d / "02_raw_readonly" / "x.csv"
    tep.write_text("a\n", encoding="utf-8", newline="\n")
    os.chmod(tep, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return d


def test_xoa_cay_go_duoc_tep_chi_doc_kieu_windows(tmp_path, monkeypatch):
    """Nguyên nhân gốc lỗi CI windows 21/12: `rmtree(ignore_errors=True)` bỏ qua tệp chỉ-đọc ⇒ sót exports/PYTEST-*."""
    import shutil

    from tests.xoa_cay_test import xoa_cay_ke_ca_chi_doc

    _unlink_kieu_windows(monkeypatch)
    cu = _cay_co_tep_chi_doc(tmp_path / "cu")
    shutil.rmtree(cu, ignore_errors=True)
    assert cu.exists()   # mô phỏng đúng: cách dọn cũ để sót
    moi = _cay_co_tep_chi_doc(tmp_path / "moi")
    xoa_cay_ke_ca_chi_doc(moi)
    assert not moi.exists()
    xoa_cay_ke_ca_chi_doc(moi)   # không có ⇒ không lỗi


def test_hai_ham_don_cua_test_ghi_exports_dung_xoa_cay_ke_ca_chi_doc(tmp_path, monkeypatch):
    from tests import test_g6_design_code_gate_and_specialist_modules as G6T
    from tests import test_run_stats_data_lock_gate as DLT

    _unlink_kieu_windows(monkeypatch)
    for ham in (DLT._rmtree_retry, G6T._rmtree_retry):
        d = _cay_co_tep_chi_doc(tmp_path / ham.__module__.rsplit(".", 1)[-1])
        ham(d, attempts=1, delay_s=0)
        assert not d.exists(), ham.__module__
