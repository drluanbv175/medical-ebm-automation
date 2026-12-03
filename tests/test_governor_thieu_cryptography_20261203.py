# -*- coding: utf-8 -*-
"""Lượt governor chạy bằng trình thông dịch THIẾU `cryptography`: không đo nửa vời, không đè lượt đã lưu (03/12/2026).

Sự cố: chạy `python3 medical-ebm-automation/tools/governor_nghien_cuu.py luot --ghi` (lệnh gợi ý của hòm việc) bằng
Python hệ thống không có `cryptography` ⇒ chữ ký sổ cái không kiểm được ở mọi công cụ con (cùng `sys.executable`)
⇒ C1a bảng điểm 74,7 thay vì 83,3, 2 «cổng chặn» giả, 28 ô ⚪ thay vì 17, tổng vẫn «chưa đo được 0», và `--ghi` đè
lượt đúng đã lưu. Kiểm HÀNH VI bằng hàm `chay` giả — không chạy công cụ thật, ngoại tuyến.
"""
from __future__ import annotations

import builtins
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import governor_nghien_cuu as G  # noqa: E402

ST = "de-tai-a"


class _ChayGhiLai:
    """Hàm chạy lệnh giả: ghi lại mọi lệnh, trả «không đọc được» cho mọi thứ."""

    def __init__(self):
        self.lenh = []

    def __call__(self, lenh, giay):
        self.lenh.append(list(lenh))
        return 1, "", ""


# ─────────────────────────────────────────────────────────── lượt
def test_thieu_cryptography_thi_khong_do_va_khong_goi_cong_cu_con():
    chay = _ChayGhiLai()
    kq = G.luot([ST], chay, co_crypto=lambda: False)
    assert chay.lenh == []                                    # không đo nửa vời
    assert kq["de_tai"] == [] and kq["ma_thoat"] == 2 and kq["thieu_cryptography"] is True
    assert kq["tong"]["khong_do"] == 1
    assert sum(v for k, v in kq["tong"].items() if k != "khong_do") == 0
    (v,) = kq["khong_do_chung"]
    assert v["nguon"] == "cryptography"
    assert "THIẾU thư viện cryptography" in v["mo_ta"] and "~/.ebm-venv/bin/python" in v["mo_ta"]
    assert v["lenh"].startswith("~/.ebm-venv/bin/python ")
    assert kq["schema"] == G.SCHEMA_LUOT


def test_co_cryptography_thi_do_binh_thuong():
    chay = _ChayGhiLai()
    kq = G.luot([ST], chay, co_crypto=lambda: True)
    assert chay.lenh and "thieu_cryptography" not in kq
    assert [d["study"] for d in kq["de_tai"]] == [ST]


def test_mac_dinh_dung_phep_thu_cua_mo_dun(monkeypatch):
    """Không truyền `co_crypto` ⇒ dùng `co_cryptography` của mô-đun (tra lúc gọi, không đóng băng lúc định nghĩa)."""
    monkeypatch.setattr(G, "co_cryptography", lambda: False)
    chay = _ChayGhiLai()
    assert G.luot([ST], chay)["thieu_cryptography"] is True and chay.lenh == []


def test_bao_cao_noi_ro_ly_do():
    md = G.bao_cao_md(G.luot([ST], _ChayGhiLai(), co_crypto=lambda: False))
    assert "THIẾU thư viện cryptography" in md and "⚪" in md


# ─────────────────────────────────────────────────────────── phép thử thư viện
def test_phep_thu_that_tren_moi_truong_kiem():
    assert G.co_cryptography() is True                        # CI + venv cài requirements.lock.txt (cryptography)


def _chan_import(monkeypatch, loi):
    goc = builtins.__import__

    def _imp(ten, *a, **k):
        if ten.startswith("cryptography"):
            raise loi
        return goc(ten, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _imp)


class _PanicGia(BaseException):
    """Giống pyo3 `PanicException` (BaseException) khi thư viện nhị phân hỏng."""


@pytest.mark.parametrize("loi", [ImportError("không có"), _PanicGia("hỏng")])
def test_thieu_hoac_hong_thu_vien_la_khong_kiem_duoc(monkeypatch, loi):
    _chan_import(monkeypatch, loi)
    assert G.co_cryptography() is False


@pytest.mark.parametrize("loi", [KeyboardInterrupt(), SystemExit(1)])
def test_ngat_va_thoat_luon_nem_lai(monkeypatch, loi):
    _chan_import(monkeypatch, loi)
    with pytest.raises(type(loi)):
        G.co_cryptography()


# ─────────────────────────────────────────────────────────── --ghi không đè lượt đã lưu
def _main_luot(monkeypatch, kq):
    ghi = []
    monkeypatch.setattr(G, "luot", lambda studies=None, *a, **k: kq)
    monkeypatch.setattr(G, "ghi_luot", lambda x, *a, **k: ghi.append(x))
    return ghi, G.main(["luot", "--ghi"])


def test_ghi_bo_qua_khi_thieu_cryptography(monkeypatch, capsys):
    kq = G.luot([ST], _ChayGhiLai(), co_crypto=lambda: False)
    ghi, ma = _main_luot(monkeypatch, kq)
    assert ghi == [] and ma == 2
    assert "KHÔNG ghi lượt" in capsys.readouterr().err


def test_ghi_binh_thuong_khi_du_thu_vien(monkeypatch):
    kq = G.luot([ST], _ChayGhiLai(), co_crypto=lambda: True)
    ghi, _ = _main_luot(monkeypatch, kq)
    assert ghi == [kq]


def test_goi_y_lenh_dung_venv():
    """Gợi ý chạy lượt phải trỏ venv (python3 hệ thống thiếu cryptography) — khớp DÒNG THI HÀNH."""
    dong = [x.strip() for x in (TOOLS / "governor_nghien_cuu.py").read_text(encoding="utf-8").splitlines()]
    assert not any("python3 tools/governor_nghien_cuu.py luot" in x and not x.startswith("#") for x in dong)
    cap = list(zip(dong, dong[1:]))
    assert any(a.startswith('print(f"⚪ chưa có lượt governor đọc được') and
               b == '"`~/.ebm-venv/bin/python tools/governor_nghien_cuu.py luot --ghi`")' for a, b in cap)
