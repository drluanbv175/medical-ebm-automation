# -*- coding: utf-8 -*-
"""Bộ cắt «đoạn khẳng định» phần B của kiểm tổng quan G0 bằng API — dấu [n] ĐỨNG ĐẦU mệnh đề (15/12/2026).

Phân xử kiểm máy 14/12/2026: `tach_cau_khang_dinh` gán cho mỗi dấu phần chữ đứng TRƯỚC nó, nên đoạn bổ sung CAPA của
`tong_hop` G0 viết «PMID n — mệnh đề; PMID m — mệnh đề» bị chấm lệch (BTM mục 55–58 máy sai giả, mục 56
«khong_ho_tro» giả). `kiem_tong_quan_g0_api.cat_doan_dau_dan` gán lại đoạn cho dấu dẫn; dấu theo sau mệnh đề giữ
nguyên. Ngoại tuyến, văn bản giả, không gọi API.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _d in (ROOT, ROOT / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import kiem_noi_dung_trich_dan as KND  # noqa: E402
import kiem_tong_quan_g0_api as K  # noqa: E402


def _doan(van: str):
    tho = KND.tach_cau_khang_dinh(van)
    return [c.doan for c in tho], [c.doan for c in K.cat_doan_dau_dan(tho)]


def test_dau_dan_gach_noi_moi_dau_nhan_dung_menh_de_cua_minh():
    tho, moi = _doan("Bổ sung (CAPA, đọc toàn văn): [1] — 66,7% dùng thuốc X trên toàn bộ người bệnh; "
                     "[2] — 30 nghiên cứu nhưng chỉ 6 được gộp.")
    assert "66,7%" in tho[1]  # lỗi gốc: mệnh đề của [1] bị gán cho [2]
    assert moi == ["66,7% dùng thuốc X trên toàn bộ người bệnh [1]", "30 nghiên cứu nhưng chỉ 6 được gộp. [2]"]
    assert KND.so_lieu(KND.phan_cua_tai_lieu(moi[0])) == ["66.7"]
    assert "66" not in moi[1]


def test_dau_dan_dung_o_cham_phay_khi_menh_de_sau_khong_dan():
    tho, moi = _doan("Bổ sung: [1] — 66,7% dùng X; còn lại 20% không rõ [2].")
    assert moi[0] == "66,7% dùng X [1]"
    assert moi[1] == tho[1]  # dấu theo sau mệnh đề: giữ đoạn của A12 (phan_cua_tai_lieu lấy mệnh đề cuối)


def test_nhom_dau_dan_noi_bang_lien_tu_chung_mot_menh_de():
    _, moi = _doan("Xếp lại: [1] và [2] chuyển sang «không liên quan».")
    assert moi == ["chuyển sang «không liên quan». [1]", "chuyển sang «không liên quan». [2]"]


def test_dau_kep_doi_trong_ngoac_vuong():
    _, moi = _doan("Bổ sung: [[3]] lấy thời gian chờ từ bệnh án; [4] chuyển gián tiếp.")
    assert moi == ["lấy thời gian chờ từ bệnh án [3]", "chuyển gián tiếp. [4]"]
    tho, moi = _doan("Bằng chứng: A tăng 20% ([1]), và [[2]] lấy thời gian chờ từ bệnh án.")
    assert moi == [tho[0], "lấy thời gian chờ từ bệnh án. [2]"]


def test_dau_dan_sau_dau_phay_va_lien_tu():
    tho, moi = _doan("Bằng chứng là khảo sát cắt ngang ([1, 2]) — [2] ở người bệnh tim mạch, gồm cả nội trú, "
                     "và [3] ở người bệnh HIV.")
    assert moi[0] == tho[0]
    assert moi[1:] == ["ở người bệnh tim mạch, gồm cả nội trú [2]", "ở người bệnh HIV. [3]"]


def test_dau_theo_sau_menh_de_giu_nguyen():
    for van in ("A tăng 20% [1]; B giảm 10% [2].",
                "Chiều liên quan không nhất quán giữa các nghiên cứu ([1] và [2] ngược với [3]).",
                "Ghi nhận: 54% chưa chẩn đoán ([5]); chẩn đoán chỉ ở 46,9% ([6]).",
                "A tăng 20% [1], [2], B giảm 10% [3].",
                "Hai nguồn đều cùng chiều: [1], [2].",
                "Chỉ một dấu: [1] — với một mệnh đề.",
                "Kết luận — ([1]) hai nguồn đồng thuận; B giảm 10% [2]."):
        tho, moi = _doan(van)
        assert moi == tho, van


def test_chay_b_dung_bo_cat_dau_dan(monkeypatch):
    bat = {}

    def _gia(cau, tai_lieu, **_):
        bat["doan"] = {c.so[0]: c.doan for c in cau}
        return [], {"so_lo": 0, "token_vao": 0, "token_ra": 0, "lo_loi": 0, "loi": []}

    monkeypatch.setattr(K.KND, "chay", _gia)
    th = {"tong_hop": "Bổ sung: PMID 11111111 — 66,7% dùng X; PMID 22222222 — 30 nghiên cứu được gộp."}
    tai_lieu = {"PMID 11111111": {"title": "a", "abstract": "b"}, "PMID 22222222": {"title": "c", "abstract": "d"}}
    K.chay_b(th, tai_lieu, model="gia")
    assert bat["doan"] == {1: "66,7% dùng X [1]", 2: "30 nghiên cứu được gộp. [2]"}
