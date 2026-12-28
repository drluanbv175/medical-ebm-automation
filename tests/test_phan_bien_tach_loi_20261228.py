"""Phản biện nêu bao nhiêu lỗi thì phải xử lý đủ bấy nhiêu, và phản biện không có quyền sửa thứ mình xét (28/12/2026).

Trước đây mỗi trục RQ chỉ có một «nhan_xet»: nhiều lỗi dồn vào một ô, biên bản xử lý đóng theo «<người chấm>:<RQ>», nên
sửa một lỗi là cả ô thành «đã xử lý». Ngoại tuyến, đề tài giả, không PII."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
for _p in (str(GOC / "tools"), str(GOC / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hoi_dong_cong as HD  # noqa: E402
from test_hoi_dong_xu_ly_viec_sua_20261017 import _dg_co_luu_y, _ghi, _ghi_ok, _xl, de_tai  # noqa: E402, F401

HAI_LOI = [
    {"trich": "nhân với 1,1", "vi_sao_sai": "phải chia cho 0,9", "khau_goc": "G3"},
    {"trich": "thiếu: cách xử lý dữ liệu thiếu", "vi_sao_sai": "SAP bắt buộc có", "khau_goc": "G4"},
]


def _bien_ban(phat_hien, muc="can_sua"):
    bb = _dg_co_luu_y()
    t = next(t for t in bb["danh_gia"][1]["tieu_chi"] if t["ma"] == "RQ5")
    t.update(muc=muc, phat_hien=phat_hien)
    return bb


def test_hai_loi_cung_truc_thi_phai_dong_ca_hai(de_tai):  # noqa: F811
    goc = _ghi_ok(de_tai, _bien_ban(HAI_LOI))
    bb = next(b for b in HD.doc_bien_ban(de_tai, "G4") if b["id"] == goc)
    assert HD.viec_can_xu_ly(bb) == ["giam-khao-cong:RQ5:1", "giam-khao-cong:RQ5:2"]
    for thieu in ("giam-khao-cong:RQ5:1", "giam-khao-cong:RQ5"):
        p, kq = _ghi(de_tai, _xl(goc, thieu))
        assert p is None and any("giam-khao-cong:RQ5:2" in x for x in kq["loi"]), kq["loi"]
    assert _ghi_ok(de_tai, _xl(goc, "giam-khao-cong:RQ5:1", "giam-khao-cong:RQ5:2"))


def test_ban_doc_liet_ke_tung_loi_va_noi_phai_sua(de_tai):  # noqa: F811
    p, _ = _ghi(de_tai, _bien_ban(HAI_LOI))
    chu = p.with_suffix(".md").read_text(encoding="utf-8")
    assert "Từng lỗi phải xử lý (2)" in chu
    assert "1. 🟡 «nhân với 1,1» phải chia cho 0,9 Sửa ở G3. (`giam-khao-cong:RQ5:1`)" in chu
    assert "(`giam-khao-cong:RQ5:2`)" in chu


@pytest.mark.parametrize(
    "phat_hien, muc, can",
    [
        (None, "can_sua", "phải tách từng lỗi"),
        ([], "loi_do", "phải tách từng lỗi"),
        ("một câu dài", "can_sua", "phải là danh sách"),
        (["một câu"], "can_sua", "phải là đối tượng"),
        (HAI_LOI, "dat", "mà còn phat_hien"),
        ([{**HAI_LOI[0], "trich": " "}], "can_sua", "thiếu trich"),
        ([{**HAI_LOI[0], "vi_sao_sai": ""}], "can_sua", "thiếu vi_sao_sai"),
        ([{**HAI_LOI[0], "khau_goc": "đề cương"}], "can_sua", "khau_goc phải là cổng"),
        ([{**HAI_LOI[0], "can_cu": [{"loai": "tep", "gia_tri": "KHONG_CO.md:3"}]}], "can_sua", "không tồn tại"),
        ([{**HAI_LOI[0], "trich": "người bệnh số điện thoại 0912345678"}], "can_sua", "PII"),
        ([{**HAI_LOI[0], "de_xuat": "gọi 0912345678"}], "can_sua", "PII"),
    ],
)
def test_loi_tach_khong_du_thi_khong_ghi(de_tai, phat_hien, muc, can):  # noqa: F811
    p, kq = _ghi(de_tai, _bien_ban(phat_hien, muc))
    assert p is None and any(can in x for x in kq["loi"]), kq["loi"]


def test_bien_ban_cu_chua_tach_loi_van_hop_le_va_dong_theo_truc(de_tai, monkeypatch):  # noqa: F811
    monkeypatch.setattr(HD, "SCHEMA", "hoi_dong_cong/v2")
    goc = _ghi_ok(de_tai, _bien_ban(None))
    monkeypatch.undo()
    bb = next(b for b in HD.doc_bien_ban(de_tai, "G4") if b["id"] == goc)
    assert HD.kiem_bien_ban(bb, de_tai, de_tai.parent.parent)["hop_le"]
    assert HD.viec_can_xu_ly(bb) == ["giam-khao-cong:RQ5"]


def test_khuon_mau_va_loi_giao_deu_day_tach_loi():
    t = HD.mau_bien_ban("danh_gia_cheo", "G4")["danh_gia"][1]["tieu_chi"][0]
    assert {"trich", "vi_sao_sai", "khau_goc"} <= set(t["phat_hien"][0])
    assert "<RQ>:<n>" in json.dumps(HD.mau_bien_ban(HD.LOAI_XU_LY, "G4"), ensure_ascii=False)
    import hoi_dong_cong_batch as B

    assert "phat_hien" in B.KHUON["cham"]
    nguon = (GOC / ".claude" / "agents" / "giam-khao-cong.md").read_text(encoding="utf-8")
    assert '"phat_hien"' in nguon and "mỗi lỗi một mục" in nguon.lower()


#: Phản biện chỉ đọc và tra cứu. Không có Edit, Write, Agent, không có công cụ ngoài (thư, EndNote, SPSS…).
QUYEN_PHAN_BIEN = {"Read", "Grep", "Glob", "Bash", "WebFetch", "WebSearch"}


@pytest.mark.parametrize("ten", [HD.GIAM_KHAO, HD.PHAN_BIEN, HD.TRONG_TAI])
def test_phan_bien_khong_co_quyen_sua_tep_minh_xet(ten):
    dau = (GOC / ".claude" / "agents" / f"{ten}.md").read_text(encoding="utf-8").split("\n---", 1)[0]
    m = re.search(r"^tools:[ \t]*(\S.*)$", dau, re.M)
    assert m, f"{ten}: thiếu dòng tools ở phần đầu tệp, mặc định là được dùng MỌI công cụ"
    assert {x.strip() for x in m.group(1).split(",")} == QUYEN_PHAN_BIEN
