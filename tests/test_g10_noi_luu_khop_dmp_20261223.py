# -*- coding: utf-8 -*-
"""G10-HUMAN-04: nơi lưu trữ của gói cuối phải là nơi lưu đã khai với Hội đồng Đạo đức (kiểm toàn diện 23/12/2026).

Ca thật C1a: hội đồng khoa học nêu dữ liệu nằm tại chính khoa được đánh giá; đề cương đã dời ra ngoài khoa, còn
G10_RELEASE_READINESS.json vẫn ghi «tại Khoa» mà cổng PASS vì chỉ hỏi «có điền chưa». Ngoại tuyến.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
for _p in (GOC / "tools", GOC / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g10_quality_gate as G10Q  # noqa: E402
from test_g10_quality_gate import _complete_readiness  # noqa: E402

NGOAI = "ngoài Khoa C1a — máy chủ của Bệnh viện do Phòng CNTT quản lý; ổ đĩa mã hóa AES-256"


def _xet(ref, da_khai):
    ho_so = _complete_readiness("S")
    ho_so["archive_and_reproducibility"]["archive_location_ref"] = ref
    return G10Q._archive_ok(ho_so, "ETHICS_SUBMISSION", da_khai)


def test_noi_luu_khac_noi_da_khai_thi_khong_dat():
    dat, chung = _xet("Ổ đĩa mã hoá AES-256 tại Khoa C1a (DMP §4)", NGOAI)
    assert not dat and "KHÁC nơi đã khai" in chung


@pytest.mark.parametrize("ref", [
    NGOAI + " (kế hoạch quản lý dữ liệu, hồ sơ G2 Tài liệu 6)",
    "Nơi lưu: Ngoài khoa C1a - máy chủ của Bệnh viện do phòng CNTT quản lý, ổ đĩa mã hoá AES-256"])
def test_cung_noi_luu_thi_dat_du_khac_cach_viet(ref):
    assert _xet(ref, NGOAI) == (True, "missing_flags=[]; missing_refs=[]")


@pytest.mark.parametrize("ref,da_khai", [("ARCHIVE-REF-01", NGOAI), ("Tủ hồ sơ của Phòng KHQS", "")])
def test_khong_so_duoc_thi_khong_ket_luan_lech(ref, da_khai):
    assert _xet(ref, da_khai)[0]


@pytest.mark.parametrize("meta,mong", [
    ({"data_governance": {"storage_location": NGOAI}}, NGOAI),
    ({"data_governance": {"storage_location": "[CẦN nơi lưu]"}}, ""),
    ({"data_governance": {"storage_location": 5}}, ""),
    ({"data_governance": "x"}, ""), ({}, ""), (None, "")])
def test_doc_noi_da_khai_tu_mot_nguon(tmp_path, meta, mong):
    if meta is not None:
        (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert G10Q.noi_luu_da_khai(tmp_path) == mong


@pytest.mark.parametrize("ref,trang_thai", [("Ổ đĩa tại Khoa C1a", "REVIEW"), (NGOAI, "PASS")])
def test_cong_g10_dung_phep_so_nay_va_chi_cach_sua(tmp_path, ref, trang_thai):
    out = tmp_path / "exports" / "S"
    out.mkdir(parents=True)
    ho_so = _complete_readiness("S")
    ho_so["archive_and_reproducibility"]["archive_location_ref"] = ref
    for ten, v in (("study_meta.json", {"data_governance": {"storage_location": NGOAI}}), (G10Q.READINESS_JSON, ho_so)):
        (out / ten).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8", newline="\n")
    bao = G10Q.evaluate_study("S", out, write=False, repo_root=tmp_path)
    muc = next(r for r in bao["automatic_criteria"] if r["id"] == "G10-HUMAN-04")
    assert muc["status"] == trang_thai
    if trang_thai == "REVIEW":
        assert NGOAI in muc["action"] and "storage_location" in muc["action"]
