# -*- coding: utf-8 -*-
"""25/12/2026 — bài sống còn phải nói người tham gia được theo dõi bao lâu (STROBE 2007 mục 14c).

Bảng Kaplan–Meier chỉ có tổng thời gian theo nhóm, nên bài sống còn giả lập không có câu nào nêu trung vị và khoảng theo
dõi. Số dựng tay, không PII."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cau_noi_r as CNR  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

HAI_NHOM = {"0": ([1.0, 2.0, 9.0], [1, 0, 1]), "1": ([4.0, 6.0], [0, 1])}
TD = {"cot": "tg", "tong": 22.0, "trung_vi": 4.0, "khoang": [1.0, 9.0],
      "nhom": {"0": {"tong": 12.0, "trung_vi": 2.0}, "1": {"tong": 10.0, "trung_vi": 5.0}}}


def test_tong_trung_vi_khoang_toan_mau_va_theo_nhom():
    assert RSA.thoi_gian_theo_doi(HAI_NHOM, "tg") == TD
    assert RSA.thoi_gian_theo_doi({"": ([3.0, 5.0],)}, "tg", tach_nhom=False) == {
        "cot": "tg", "tong": 8.0, "trung_vi": 4.0, "khoang": [3.0, 5.0]}
    assert RSA.thoi_gian_theo_doi({}, "tg") == {} == RSA.thoi_gian_theo_doi({"0": ([], [])}, "tg")


def test_kaplan_meier_ghi_khoi_theo_doi():
    pytest.importorskip("lifelines")
    import pandas as pd

    df = pd.DataFrame([{"nhom": int(g), "tg": t, "bc": b} for g, (ts, bs) in HAI_NHOM.items()
                       for t, b in zip(ts, bs, strict=True)])
    kq = RSA.kaplan_meier_summary(df, "tg", "bc", "nhom")
    assert kq["theo_doi"]["tong"] == 22.0 and kq["theo_doi"]["trung_vi"] == 4.0
    assert {g: x["trung_vi"] for g, x in kq["theo_doi"]["nhom"].items()} == {"0": 2.0, "1": 5.0}


def test_phoi_nhiem_dinh_luong_van_noi_thoi_gian_theo_doi_chung():
    """Phơi nhiễm là số đo nhiều giá trị ⇒ không có Kaplan–Meier theo nhóm, nhưng câu theo dõi vẫn phải có."""
    pytest.importorskip("lifelines")
    import pandas as pd

    n = RSA.KM_SO_NHOM_TOI_DA + 5
    df = pd.DataFrame({"lieu": range(n), "tg": [float(i + 1) for i in range(n)], "bc": [i % 2 for i in range(n)]})
    kq = RSA.kaplan_meier_summary(df, "tg", "bc", "lieu")
    assert kq["groups"] == {} and kq["theo_doi"]["khoang"] == [1.0, float(n)] and "nhom" not in kq["theo_doi"]
    assert "Tổng thời gian theo dõi" in "\n".join(G7._khoi_kaplan_meier_g6(kq))


def test_cau_cua_ban_thao_co_tong_trung_vi_khoang_va_tung_nhom():
    cau = G7._cau_theo_doi_g6(TD)[0]
    assert "Tổng thời gian theo dõi là 22" in cau and "kiểm duyệt là 4" in cau
    assert cau.count("(đơn vị của `tg`)") == 2, "tổng và trung vị đều kèm đơn vị"
    assert "nhóm 0: 2" in cau and "nhóm 1: 5" in cau and "khoảng 1" in cau and "đến 9" in cau
    assert G7._cau_theo_doi_g6(None) == [] == G7._cau_theo_doi_g6({"tong": None})


def test_cau_chi_in_o_phan_tich_chinh():
    """Phân tích phụ dùng cùng người và cùng thời gian: lặp lại câu này ở mỗi phân tích làm bài dài mà không thêm gì."""
    km = {"groups": {}, "theo_doi": TD}
    assert "Tổng thời gian theo dõi" in "\n".join(G7._khoi_kaplan_meier_g6(km))
    assert G7._khoi_kaplan_meier_g6(km, "G6_KC1") == []


def test_doi_chieu_voi_r_tung_nhom_va_bat_lech():
    rk = {"tong": 22.0, "trung_vi": 4.0, "nhom": [{"gia_tri": "0", "tong": 12.0, "trung_vi": 2.0},
                                                  {"gia_tri": "1", "tong": 10.0, "trung_vi": 5.0}]}
    dong = CNR._thoi_gian_theo_doi(TD, rk)
    assert len(dong) == 6 and {d["trang_thai"] for d in dong} == {"khop"}, dong
    lech = CNR._thoi_gian_theo_doi(TD, {**rk, "trung_vi": 4.5})
    assert [d["trang_thai"] for d in lech].count("lech") == 1
    assert CNR._thoi_gian_theo_doi(None, rk) == []
    assert len(CNR._thoi_gian_theo_doi(TD, None)) == 1
