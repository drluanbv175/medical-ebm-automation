# -*- coding: utf-8 -*-
"""Phân nhóm quá nhỏ để chạy mô hình: bài viết rõ lý do, không để ô trống (24/12/2026, kịch bản rct_bat_cheo).

Phân nhóm nữ của bài bắt chéo có 18 người, G6 không chạy mô hình hai biến. Bản thảo từng để ô chờ ở đó; người điền không
có gì để điền nên ô thành «chưa có thông tin», và câu so sánh giữa các phân nhóm nhắc mã phân tích «NC_nu».
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_g7_du_phan_tich_sap_20261222 import _da_chay, _de_tai, _tt  # noqa: E402
from test_so_sanh_phan_nhom_20261223 import KET, _khoi  # noqa: E402

RAO = {"warning": "Cỡ mẫu 18 có thể không đủ cho 2 biến dự báo."}
DT = [{"id": "NC_nu", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "Nhóm nhỏ tiền định: nữ", "tham_so": {}},
      {"id": "DN_1", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "độ nhạy", "tham_so": {}}]


def _bai(tmp_path):
    out = _de_tai(tmp_path, DT)
    _da_chay(out, DT, {i: _tt() | {"multivariate": RAO, "n_total": 18} for i in ("NC_nu", "DN_1")})
    return out


def test_phan_nhom_nho_viet_ro_ly_do_khong_de_o_trong(tmp_path):
    van = "\n".join(G7.dung_phan_nhom_g6(_bai(tmp_path)))
    assert ("Mô hình đa biến (G6, `G6_NC_nu_table4_multivariate.txt`): không ước lượng ở phân nhóm này, vì cỡ mẫu "
            "18 có thể không đủ cho 2 biến dự báo.") in van, van
    assert "THỐNG KÊ VIÊN" not in van and G7Q.nhan_chua_co_thong_tin(van) == []


def test_do_nhay_bi_rao_van_la_o_cho_thong_ke_vien(tmp_path):
    van = "\n".join(G7.dung_do_nhay_g6(_bai(tmp_path)))
    assert "[CẦN THỐNG KÊ VIÊN — G6 không chạy mô hình: Cỡ mẫu 18" in van, van


def test_ly_do_khong_so_duoc_goi_ten_phan_nhom():
    ket = copy.deepcopy(KET)
    ket[2]["uoc_luong"].pop("poisson_pr")
    k = _khoi(ket=ket)["khong_so"][0]
    assert k["do"] == "du_lieu" and k["ly_do"] == "không có ước lượng PR hiệu chỉnh ở phân nhóm nữ", k
    ket = copy.deepcopy(KET)
    ket[2]["trang_thai"] = "KHONG_CHAY_THEO_SAP"
    ly = _khoi(ket=ket)["khong_so"][0]["ly_do"]
    assert ly.startswith("không có kết quả của phân nhóm nữ") and "NC_" not in ly, ly
