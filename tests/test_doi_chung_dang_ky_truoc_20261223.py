"""Đăng ký trước các bộ đối chứng công khai (23/12/2026) — tệp khai phải tự nhất quán với số đếm của CHÍNH bài báo.

Phép kiểm chạy ngoại tuyến, không cần dữ liệu gốc: số nào suy ra được từ tử/mẫu số in trong bài thì tính lại; chỗ bài tự
mâu thuẫn phải nằm trong ``nguyen_nhan_khai_truoc``. Nhờ vậy nguyên nhân lệch được khoá TRƯỚC khi mở dữ liệu.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
DANG_KY = json.loads((GOC / "config" / "doi_chung_cong_khai_dang_ky.json").read_text(encoding="utf-8"))
BO = DANG_KY["bo"]


def _uoc(bo: str) -> dict:
    return {u["ma"]: u for u in BO[bo]["uoc_luong"]}


def _khai_truoc(bo: str) -> set:
    return {(m, n["phan"]) for n in BO[bo]["nguyen_nhan_khai_truoc"] for m in n["ma"]}


def _khop(he: float, bai: float, so_le: int) -> bool:
    return abs(he - bai) <= 0.5 * 10 ** -so_le + 1e-9


def test_du_sau_thiet_ke_va_co_mo_hinh_chinh_bat_buoc():
    assert {b["thiet_ke"] for b in BO.values()} == {
        "RCT", "COHORT", "CASE_CONTROL", "DIAGNOSTIC", "PREDICTION", "META"}
    for ma, b in BO.items():
        chinh = [u for u in b["uoc_luong"] if u["mo_hinh_chinh"] and u["vai_tro"] == "bat_buoc"]
        assert chinh, f"{ma}: thiếu ước lượng mô hình chính bắt buộc trùng"


@pytest.mark.parametrize("ma", sorted(BO))
def test_nguon_giay_phep_va_ma_dinh_danh(ma):
    n = BO[ma]["nguon"]
    assert n["giay_phep_du_lieu"] in ("CC0-1.0", "CC BY 4.0")
    assert n["pmid"].isdigit() and n["doi_du_lieu"].startswith("10.")
    assert all(t["byte"] > 0 for t in n["tep"])


@pytest.mark.parametrize("ma", sorted(BO))
def test_nguyen_nhan_khai_truoc_tro_dung_uoc_luong(ma):
    cac_ma = [u["ma"] for u in BO[ma]["uoc_luong"]]
    assert len(cac_ma) == len(set(cac_ma))
    for n in BO[ma]["nguyen_nhan_khai_truoc"]:
        assert set(n["ma"]) <= set(cac_ma) and n["ly_do"] and n["can_cu"]


def test_rapit_tinh_lai_tu_so_dem_cua_bai():
    d, uoc, khai = BO["rct_rapit"]["so_dem_bai"], _uoc("rct_rapit"), _khai_truoc("rct_rapit")
    for khoa, duoi in (("ket_cuc_chinh", "ket_cuc_chinh"), ("khoi_tri_90", "khoi_tri_90"),
                       ("giu_chan_10_thang", "giu_chan")):
        a, b = d[khoa]
        p, q = a / d["chuan"], b / d["nhanh"]
        rr, se = q / p, math.sqrt((1 - p) / a + (1 - q) / b)
        u = uoc[f"rr_{duoi}"]
        can = [rr * math.exp(dau * 1.959964 * se) for dau in (-1, 1)]
        for he, bai in zip([rr, *can], [u["gia_tri"], *u["ktc"]]):
            assert _khop(he, bai, 2), (khoa, he, bai)
        rd, se_rd = 100 * (q - p), 100 * math.sqrt(p * (1 - p) / d["chuan"] + q * (1 - q) / d["nhanh"])
        u = uoc[f"rd_{duoi}"]
        assert _khop(rd, u["gia_tri"], 0) != ((u["ma"], "gia_tri") in khai)
        ktc = _khop(rd - 1.96 * se_rd, u["ktc"][0], 0) and _khop(rd + 1.96 * se_rd, u["ktc"][1], 0)
        assert ktc != ((u["ma"], "ktc") in khai)


def test_dengue_tinh_lai_tu_so_dem_cua_bai():
    b, uoc, khai = BO["chan_doan_dengue"], _uoc("chan_doan_dengue"), _khai_truoc("chan_doan_dengue")
    nang = b["so_dem_bai"]["nang"]
    khong = b["so_dem_bai"]["n"] - nang
    for k, (tp, tn) in b["so_dem_bai"]["duong_tinh_that_am_tinh_that"].items():
        tinh = {"se": tp / nang, "sp": tn / khong, "npv": tn / (tn + nang - tp), "ppv": tp / (tp + khong - tn)}
        for ten, v in tinh.items():
            u = uoc[f"{ten}_{k}"]
            khop = _khop(100 * v, u["gia_tri"], u["so_le"])
            assert khop != ((u["ma"], "gia_tri") in khai), (u["ma"], 100 * v, u["gia_tri"])


def test_ai_viem_phoi_mo_hinh_bat_buoc_viet_duoc_thanh_phan_so_212():
    for u in BO["chan_doan_ai_viem_phoi"]["uoc_luong"]:
        if u["dai_luong"] in ("Se", "Sp") and u["vai_tro"] == "bat_buoc":
            assert _khop(round(u["gia_tri"] * 212) / 212, u["gia_tri"], 3), u["ma"]
