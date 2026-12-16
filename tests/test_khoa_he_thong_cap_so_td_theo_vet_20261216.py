"""Cấp số mục kiểm soát thay đổi (TD) theo số lớn nhất trên sổ + vết kiểm toán — 16/12/2026.

Sự cố thật (15–16/12/2026): `them-thay-doi` cấp số = ĐẾM mục trên nhánh + 1. Tám phiên song song, mỗi phiên một nhánh
chưa gộp, cùng đếm ra một số ⇒ TD-20261215-v1-33, -35, -39 mỗi mã có hai sự kiện THAY_DOI_HE_THONG ở vết; hai PR mang
cùng mã v1-39 không gộp chung được (đối chiếu mục ↔ vết đòi đúng một sự kiện mỗi mã). Vết là hồ sơ chung mọi phiên cùng
ghi ⇒ số phải lấy từ vết. Ngoại tuyến; chỉ dùng tmp_path.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import khoa_he_thong as KH  # noqa: E402

from tests.test_khoa_he_thong_toan_dien_20261211 import TN, Gia, _khoa, _td  # noqa: E402 — dùng lại đồ gá

CC = [{"loai": "pr", "gia_tri": "x#1"}]


@pytest.fixture()
def goc(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "config").mkdir()
    return tmp_path


def _so(ma: str) -> int:
    return int(ma.rsplit("-", 1)[1])


def test_hai_nhanh_song_song_khong_con_trung_ma(goc):
    # Nhánh A ghi mục; nhánh B đứng trên sổ CHƯA có mục A (trả tệp về trước A) ⇒ vẫn ra số kế tiếp, không trùng.
    g = Gia()
    _khoa(goc, g)
    g.bk["tools/a.py"] = "9" * 40
    tep = goc / KH.TEP_KHOA
    truoc = tep.read_bytes()
    a = KH.them_thay_doi(goc, "mục A của nhánh thứ nhất", ["tools/a.py"], CC, TN)
    sau_a = json.loads(tep.read_text(encoding="utf-8"))
    tep.write_bytes(truoc)
    b = KH.them_thay_doi(goc, "mục B của nhánh thứ hai", ["tools/*"], CC, TN)
    assert a["ma"] != b["ma"] and _so(b["ma"]) == _so(a["ma"]) + 1
    # Gộp hai nhánh: sổ có cả hai mục ⇒ mỗi mã đúng một sự kiện ⇒ đối chiếu sạch.
    bk = json.loads(tep.read_text(encoding="utf-8"))
    bk["thay_doi"] = [m for m in sau_a["thay_doi"] if m["ma"] == a["ma"]] + bk["thay_doi"]
    tep.write_text(json.dumps(bk, ensure_ascii=False), encoding="utf-8", newline="\n")
    td = _td(goc, g)
    assert td["trang_thai"] == "CO_KIEM_SOAT", td["chi_tiet"]


def test_so_la_lon_nhat_cong_mot_khong_phai_dem(goc):
    # Sổ của nhánh thiếu mục giữa (01, 03 — mục 02 nằm ở PR khác) ⇒ số kế tiếp là 04, không phải 03.
    g = Gia()
    _khoa(goc, g)
    bk = json.loads((goc / KH.TEP_KHOA).read_text(encoding="utf-8"))
    bk["thay_doi"] = [{"ma": "TD-20261215-v1-01", "phien_ban": 1}, {"ma": "TD-20261215-v1-03", "phien_ban": 1}]
    assert _so(KH.ma_thay_doi_moi(goc / "khong-co-vet", bk, 1)) == 4


def test_khong_co_vet_thi_lay_theo_so(goc):
    g = Gia()
    _khoa(goc, g)
    bk = {"thay_doi": [{"ma": "TD-20261215-v1-07", "phien_ban": 1}, {"ma": "TD-20261215-v2-09", "phien_ban": 2}]}
    assert _so(KH.ma_thay_doi_moi(goc / "khong-co-vet", bk, 1)) == 8


def test_vet_co_so_lon_hon_so_cua_nhanh(goc):
    # Vết đã có số 05 của phiên khác (sổ nhánh này chỉ tới 01) ⇒ số kế tiếp 06.
    g = Gia()
    _khoa(goc, g)
    for i in range(5):
        KH.them_thay_doi(goc, f"mục số {i + 1} của các phiên khác", ["tools/a.py"], CC, TN)
    bk = {"thay_doi": [{"ma": "TD-20261215-v1-01", "phien_ban": 1}]}
    assert _so(KH.ma_thay_doi_moi(goc, bk, 1)) == 6
