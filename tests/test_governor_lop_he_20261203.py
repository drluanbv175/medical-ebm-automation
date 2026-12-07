# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR ⑬ — ba lớp hệ thống trong MỖI lượt (03/12/2026).

Bác sĩ 03/12/2026: «Hãy tiếp tục hoàn thiện cho hệ thống giúp tôi với các vấn đề Validation Framework (kiểm chứng hệ
thống), Meta-Governance (giám sát Agent), và Regulatory Layer (gắn chặt với các chuẩn quốc tế).»

Lượt governor gọi `kiem_chung_he_thong.py kiem` · `giam_sat_agent.py kiem` · `lop_quy_chuan.py kiem` (chỉ đọc) và gom
kết quả vào `viec_he_chung` (🤖) / `khong_do_chung` (⚪) — hai khoá mà hòm việc và trang Obsidian ở repo gốc đã đọc sẵn.

Test khoá:
  • sạch ⇒ không thêm dòng nào; mục cần sửa ⇒ MỘT dòng 🤖 mỗi lớp kèm lệnh của mục; mục chưa đo được ⇒ MỘT dòng ⚪;
  • mã thoát con lệch `ma_thoat` JSON, kết quả tự mâu thuẫn, trạng thái lạ, danh sách rỗng, đầu ra hỏng ⇒ ⚪
    (không bao giờ xanh, không đoán chiều);
  • rào: ba lệnh đều `kiem --json`, không cờ ghi; `kiem_chung_he_thong.py chay` (chạy đột biến) bị từ chối;
  • HỢP ĐỒNG THẬT: đưa (mã, stdout) của `main()` thật ba công cụ vào governor ⇒ không có dòng «lệch»/«mâu thuẫn»;
  • báo cáo một trang có mục «Các lớp hệ thống» (07/12/2026: thêm lớp thứ tư — yêu cầu hoàn thiện của bác sĩ).
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import giam_sat_agent as GS  # noqa: E402
import governor_nghien_cuu as G  # noqa: E402
import kiem_chung_he_thong as KC  # noqa: E402
import lop_quy_chuan as LQ  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j, _lop  # noqa: E402

LUC = dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc)


def _luot(**thay):
    return G.luot([ST], Chay(**thay), bay_gio=LUC)


def _cua(ds, nguon):
    return [x for x in ds if x.get("nguon") == nguon]


def _muc(khoa, muc, ma_thoat):
    return (ma_thoat, _j({khoa: muc, "ma_thoat": ma_thoat}), "")


# ───────────────────────────────────────────────────────────────────────────── sạch
def test_sach_khong_them_dong_nao_va_co_tom_tat():
    kq = _luot()
    for n in ("kiem_chung_he_thong", "giam_sat_agent", "lop_quy_chuan"):
        assert not _cua(kq["khong_do_chung"], n) and not _cua(kq["viec_he_chung"], n)
        assert kq["lop_he"][n]["doc_duoc"] and kq["lop_he"][n]["dat"] == 2


def test_ba_lenh_deu_kiem_json_khong_co_ghi():
    chay = Chay()
    G.luot([ST], chay, bay_gio=LUC)
    for t in ("kiem_chung_he_thong.py", "giam_sat_agent.py", "lop_quy_chuan.py"):
        assert chay.da_goi(t) == [[t, "kiem", "--json"]]
    with pytest.raises(PermissionError):
        G._goi(chay, ["kiem_chung_he_thong.py", "chay", "--ghi"], 10, [])
    with pytest.raises(PermissionError):
        G._goi(chay, ["kiem_chung_he_thong.py", "kiem", "--ghi"], 10, [])


# ───────────────────────────────────────────────────────────────────────────── việc hệ / chưa đo
def test_muc_can_sua_thanh_mot_dong_viec_he_moi_lop():
    muc = [{"ma": "R-05", "trang_thai": "HONG", "ly_do": ["đột biến SỐNG SÓT: KC-R05-CHAN-GHI"],
            "lenh": KC.LENH_CHAY},
           {"ma": "R-09", "trang_thai": "THIEU_PHEP_KIEM", "ly_do": ["không có test"], "lenh": "x"},
           {"ma": "R-01", "trang_thai": "DAT"}]
    kq = _luot(kiem_chung_he_thong_py__kiem=_muc("yeu_cau", muc, 1))
    vh = _cua(kq["viec_he_chung"], "kiem_chung_he_thong")
    assert len(vh) == 1 and "2 mục cần sửa (R-05, R-09)" in vh[0]["mo_ta"]
    assert "SỐNG SÓT" in vh[0]["mo_ta"] and vh[0]["lenh"] == KC.LENH_CHAY
    assert kq["lop_he"]["kiem_chung_he_thong"]["can_sua"] == 2
    assert kq["ma_thoat"] in (1, 2) and kq["tong"]["viec_he"] >= 1


def test_muc_chua_do_thanh_mot_dong_khong_do_ma_2():
    muc = [{"ma": "GS-05", "trang_thai": "KHONG_DO_DUOC", "chi_tiet": ["chưa có lượt governor"]},
           {"ma": "GS-01", "trang_thai": "DAT"}]
    kq = _luot(giam_sat_agent_py__kiem=_muc("phep_giam_sat", muc, 2))
    kd = _cua(kq["khong_do_chung"], "giam_sat_agent")
    assert len(kd) == 1 and "1 mục chưa đo được (GS-05)" in kd[0]["mo_ta"]
    assert kq["ma_thoat"] == 2


def test_viec_ra_soat_quy_chuan_la_viec_he():
    muc = [{"ma": "Q5", "trang_thai": "CAN_RA_SOAT", "chi_tiet": ["COPE: chưa rà soát nguồn chính thức"],
            "lenh": "config/lop_quy_chuan.json"}]
    kq = _luot(lop_quy_chuan_py__kiem=_muc("phep_do", muc, 1))
    vh = _cua(kq["viec_he_chung"], "lop_quy_chuan")
    assert len(vh) == 1 and "COPE" in vh[0]["mo_ta"] and vh[0]["lenh"] == "config/lop_quy_chuan.json"


def test_loi_chung_cua_kiem_chung_la_viec_he():
    kq = _luot(kiem_chung_he_thong_py__kiem=(1, _j({"yeu_cau": [], "loi_chung": ["cấu hình hỏng"],
                                                     "ma_thoat": 1}), ""))
    assert any("cấu hình hỏng" in x["mo_ta"] for x in _cua(kq["viec_he_chung"], "kiem_chung_he_thong"))


# ───────────────────────────────────────────────────────────────────────────── fail-closed ⇒ ⚪
@pytest.mark.parametrize("ket,y", [
    ((0, _j({"phep_do": [{"ma": "Q1", "trang_thai": "DAT"}], "ma_thoat": 1}), ""), "lệch ma_thoat"),
    ((0, _j({"phep_do": [{"ma": "Q1", "trang_thai": "LOI"}], "ma_thoat": 0}), ""), "tự mâu thuẫn"),
    ((0, _j({"phep_do": [{"ma": "Q1", "trang_thai": "XANH_LA"}], "ma_thoat": 0}), ""), "tự mâu thuẫn"),
    ((2, _j({"phep_do": [{"ma": "Q1", "trang_thai": "XANH_LA"}], "ma_thoat": 2}), ""), "trạng thái lạ"),
    ((0, _j({"phep_do": [], "ma_thoat": 0}), ""), "tự mâu thuẫn"),
    ((0, _j({"ma_thoat": 0}), ""), "thiếu danh sách"),
    ((3, "", "Traceback: lỗi"), "không đọc được"),
    ((-9, "", "quá 600 giây"), "không đọc được"),
])
def test_ket_qua_khong_tin_duoc_la_khong_do_khong_bao_gio_xanh(ket, y):
    kq = _luot(lop_quy_chuan_py__kiem=ket)
    kd = _cua(kq["khong_do_chung"], "lop_quy_chuan")
    assert kd and y in kd[0]["mo_ta"]
    assert not _cua(kq["viec_he_chung"], "lop_quy_chuan")
    assert kq["ma_thoat"] == 2


# ───────────────────────────────────────────────────────────────────────────── báo cáo
def test_bao_cao_co_muc_ba_lop_he_thong():
    kq = _luot(giam_sat_agent_py__kiem=_lop("phep_giam_sat", ma_thoat=2, trang_thai="KHONG_DO_DUOC"),
               lop_quy_chuan_py__kiem=(3, "", "hỏng"))
    md = G.bao_cao_md(kq)
    assert "## Các lớp hệ thống (kiểm chứng · giám sát agent · quy chuẩn · yêu cầu hoàn thiện của bác sĩ)" in md
    assert "Kiểm chứng hệ thống: 🟢 2 đạt" in md
    assert "Giám sát agent: 🟢 0 đạt · 🤖 0 cần sửa · ⚪ 2 chưa đo được" in md
    assert "Lớp quy chuẩn: ⚪ chưa đọc được kết quả (mã 3)" in md


# ───────────────────────────────────────────────────────────────────────────── HỢP ĐỒNG THẬT
def _that(mod, capsys, monkeypatch, **gia):
    for ten, v in gia.items():
        monkeypatch.setattr(mod, ten, v)
    rc = mod.main(["kiem", "--json"])
    return rc, capsys.readouterr().out, ""


def test_hop_dong_that_ba_cong_cu_khop_governor(capsys, monkeypatch, tmp_path):
    kc = _that(KC, capsys, monkeypatch)
    goc_kiem = GS.kiem  # giữ hàm thật trước khi thay — GS-01 không gọi tiến trình con, GS-05 chưa có lượt (⚪)
    gs = _that(GS, capsys, monkeypatch, kiem=lambda: goc_kiem(tep_luot=tmp_path / "khong-co.json",
                                                              chay=lambda lenh, cwd: (0, "")))
    lq = _that(LQ, capsys, monkeypatch)
    for x in (kc, gs, lq):
        assert x[0] in (0, 1, 2) and json.loads(x[1])["ma_thoat"] == x[0]
    kq = G.do_lop_he(Chay(kiem_chung_he_thong_py__kiem=kc, giam_sat_agent_py__kiem=gs, lop_quy_chuan_py__kiem=lq))
    hong = [x["mo_ta"] for x in kq["khong_do"] if "lệch" in x["mo_ta"] or "mâu thuẫn" in x["mo_ta"]
            or "thiếu danh sách" in x["mo_ta"] or "không đọc được kết quả" in x["mo_ta"]]
    assert hong == []
    assert all(v["doc_duoc"] for v in kq["tom_tat"].values())
