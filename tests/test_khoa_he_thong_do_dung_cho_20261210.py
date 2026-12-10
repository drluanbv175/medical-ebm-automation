# -*- coding: utf-8 -*-
"""khoa_he_thong — đo ĐÚNG CHỖ khi --goc khác repo chứa công cụ (10/12/2026).

Đo thật `--goc <cây chính>` từ một worktree: lớp hệ và tiêu chuẩn từng import module của repo chứa công cụ ⇒ đọc
`state/` của worktree, báo «29 mục chưa đo được» trong khi cây chính vừa ghi 29/29 🟢. Chốt: --goc khác ⇒ chạy công cụ
của CHÍNH repo --goc (cwd = goc) và đọc JSON; JSON hỏng ⇒ lỗi ⇒ ⚪. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import khoa_he_thong as KH  # noqa: E402


def test_cung_repo_nhan_dung_repo_chua_cong_cu(tmp_path):
    assert KH.cung_repo(KH.BASE) is True
    assert KH.cung_repo(tmp_path) is False


def test_json_tu_repo_chay_trong_goc_va_doc_json(tmp_path):
    goi = {}

    def chay(lenh, **kw):
        goi.update(lenh=lenh, cwd=kw.get("cwd"))
        return SimpleNamespace(stdout='nhiễu đầu ra\n{"a": 1}\n', returncode=1)

    assert KH.json_tu_repo(tmp_path, ["tools/x.py", "--json"], chay=chay) == {"a": 1}
    assert goi["cwd"] == str(tmp_path) and goi["lenh"][-2:] == ["tools/x.py", "--json"]


def test_json_tu_repo_hong_thi_nem_loi(tmp_path):
    with pytest.raises(RuntimeError, match="không đọc được JSON"):
        KH.json_tu_repo(tmp_path, ["tools/x.py"], chay=lambda lenh, **kw: SimpleNamespace(stdout="lỗi", returncode=2))


def test_lop_he_goc_khac_do_bang_cong_cu_cua_goc(tmp_path, monkeypatch):
    gia = ModuleType("governor_nghien_cuu")
    gia.lop_he_song = lambda: {"nguon": "repo-chua-cong-cu"}
    monkeypatch.setitem(sys.modules, "governor_nghien_cuu", gia)
    monkeypatch.setattr(KH, "json_tu_repo", lambda goc, lenh, chay=None: {"nguon": str(goc), "lenh": lenh})
    kq = KH._lop_he_that(tmp_path)
    assert kq == {"nguon": str(tmp_path), "lenh": ["tools/governor_nghien_cuu.py", "lop-he", "--json"]}


def test_tieu_chuan_goc_khac_do_bang_cong_cu_cua_goc(tmp_path, monkeypatch):
    import tieu_chuan_hoan_thien as TC

    monkeypatch.setattr(TC, "do", lambda *a, **k: {"tong": {"nguon": "repo-chua-cong-cu"}})
    monkeypatch.setattr(TC, "dat_tron", lambda kq: True)
    monkeypatch.setattr(TC, "in_bao_cao", lambda kq, *a: "")
    monkeypatch.setattr(KH, "json_tu_repo", lambda goc, lenh, chay=None: {"tong": {"nguon": "goc"}})
    assert KH._tieu_chuan_that(tmp_path)["tong"] == {"nguon": "goc"}
