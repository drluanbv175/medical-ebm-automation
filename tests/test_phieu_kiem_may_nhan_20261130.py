# -*- coding: utf-8 -*-
"""Phiếu duyệt kiểm máy phải mang nhãn trạng thái (30/11/2026) — `tools/duyet_kiem_may_api.py::dung_phieu`.

Đo trên C1a ngày 30/11: `verify_exports_integrity --path exports/<C1a>` báo EXP-NO-DISCLAIMER cho
`kiem_may_api/PHIEU_DUYET_KIEM_MAY_<mã>.md`. Phiếu là đầu ra máy nằm trong exports/ nhưng không có «Cần bác sĩ kiểm
chứng» hay nhãn trạng thái nào — trái bất biến «mỗi đầu ra kèm Cần bác sĩ kiểm chứng».
Fixture tự soạn, ngoại tuyến, không dùng nội dung đề tài thật.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT / "tools", REPO_ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import duyet_kiem_may_api as DKM  # noqa: E402
import verify_exports_integrity as VEI  # noqa: E402
from test_phan_xu_kiem_may_20261121 import goc  # noqa: E402,F401  (fixture đề tài S1 có báo cáo A12)


def _canh_bao_nhan(md: Path) -> list:
    rep = VEI.Report()
    VEI._check_disclaimer(md, md.read_text(encoding="utf-8"), rep)
    return [f for f in rep.findings if f.code == "EXP-NO-DISCLAIMER"]


def test_phieu_co_nhan_qua_luat_disclaimer(goc):  # noqa: F811
    md, _, n = DKM.dung_phieu("S1", goc)
    assert n == 3
    assert not _canh_bao_nhan(md)
    assert "Cần bác sĩ kiểm chứng" in md.read_text(encoding="utf-8")


def test_phieu_khong_co_bao_cao_van_co_nhan(tmp_path):
    (tmp_path / "exports" / "S2" / "kiem_may_api").mkdir(parents=True)
    md, _, n = DKM.dung_phieu("S2", tmp_path)
    assert n == 0 and not _canh_bao_nhan(md)


def test_nhan_o_cuoi_khong_doi_so_muc_va_ghi_nguyen_tu(goc):  # noqa: F811
    md, tep_so, _ = DKM.dung_phieu("S1", goc)
    van = md.read_text(encoding="utf-8")
    dong = van.splitlines()
    assert dong[-1].startswith("Cần bác sĩ kiểm chứng") and van.endswith("\n")
    so_khoa = json.loads(tep_so.read_text(encoding="utf-8"))["so_khoa"]
    for so in so_khoa:
        assert f"**{so}.**" in van
    assert not list(md.parent.glob("*.tam")), "tệp tạm phải được đổi tên vào chỗ, không để sót"
