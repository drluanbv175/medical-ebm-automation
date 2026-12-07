# -*- coding: utf-8 -*-
"""RESEARCH GOVERNOR — lệnh `lop-he`: đo SỐNG riêng ba lớp hệ thống (05/12/2026, kiểm toán — việc N1).

Sự cố: hòm việc ở repo gốc chép `khong_do_chung`/`viec_he_chung` của LƯỢT TUẦN đã lưu (04/12 08:54 — «Kiểm chứng hệ
thống: 16 mục chưa đo được») trong khi `kiem_chung_he_thong.py kiem --json` sống chỉ còn 4 mục chờ đo lại (24 đạt): lượt
nền `lam-moi-nen` (M5) đã làm tươi bản ghi kiểm chứng nhưng ảnh chụp tuần không biết. Vá: `lop-he --json` đo riêng ba
lớp bằng ĐÚNG `do_lop_he` của lượt tuần (phân loại một chỗ) — hòm việc gọi lệnh này thay cho phần ba lớp của ảnh chụp.

Test khoá:
  • khuôn JSON (schema là HỢP ĐỒNG với hòm việc ở repo gốc) · mã thoát 2 > 1 > 0 như lượt tuần;
  • chỉ gọi ba lệnh `kiem --json` — không đo đề tài, không cờ ghi;
  • cùng phân loại với lượt tuần (mục nào, mô tả nào, lệnh nào);
  • không đòi `cryptography` (ba lớp không kiểm chữ ký sổ cái) — lượt tuần thiếu nó thì không đo, `lop-he` vẫn đo;
  • CLI `lop-he --json` in đúng JSON và trả đúng mã; bản chữ có tóm tắt từng lớp.
Ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import governor_nghien_cuu as G  # noqa: E402
from test_governor_nghien_cuu_20261201 import ST, Chay, _j  # noqa: E402

LUC = dt.datetime(2026, 12, 5, 8, 0, tzinfo=dt.timezone.utc)
# 07/12/2026: lớp thứ tư — sổ yêu cầu hoàn thiện của bác sĩ (R-29) — đo cùng một đường với ba lớp cũ.
BA_LOP = ("kiem_chung_he_thong.py", "giam_sat_agent.py", "lop_quy_chuan.py", "yeu_cau_hoan_thien.py")


def _muc(khoa, muc, ma_thoat):
    return (ma_thoat, _j({khoa: muc, "ma_thoat": ma_thoat}), "")


CHUA_DO = {"kiem_chung_he_thong_py__kiem": _muc("yeu_cau", [{"ma": "R-02", "trang_thai": "CAN_KIEM_LAI"},
                                                            {"ma": "R-01", "trang_thai": "DAT"}], 2)}
CAN_SUA = {"lop_quy_chuan_py__kiem": _muc("phep_do", [{"ma": "Q5", "trang_thai": "CAN_RA_SOAT",
                                                      "chi_tiet": ["COPE: chưa rà soát"], "lenh": "x q5"}], 1)}


def test_sach_dung_khuon_ma_0_va_tom_tat_ba_lop():
    kq = G.lop_he_song(Chay(), bay_gio=LUC)
    assert kq["schema"] == "ebm.governor_lop_he/1"  # hợp đồng với hòm việc repo gốc — không đổi lén
    assert kq["luc"] == "2026-12-05T08:00:00+00:00"
    assert kq["khong_do"] == [] and kq["viec_he"] == [] and kq["ma_thoat"] == 0
    assert set(kq["tom_tat"]) == {"kiem_chung_he_thong", "giam_sat_agent", "lop_quy_chuan", "yeu_cau_hoan_thien"}
    assert kq["viec_nguoi"] == []
    assert [v["lenh"] for v in kq["vet"]] == [f"python3 tools/{t} kiem --json" for t in BA_LOP]


def test_chi_goi_ba_lenh_kiem_json_khong_do_de_tai():
    chay = Chay()
    G.lop_he_song(chay, bay_gio=LUC)
    assert chay.goi == [[t, "kiem", "--json"] for t in BA_LOP]


def test_ma_thoat_2_khi_con_muc_chua_do_ke_ca_co_viec_he():
    assert G.lop_he_song(Chay(**CHUA_DO), bay_gio=LUC)["ma_thoat"] == 2
    assert G.lop_he_song(Chay(**CAN_SUA), bay_gio=LUC)["ma_thoat"] == 1
    kq = G.lop_he_song(Chay(**CHUA_DO, **CAN_SUA), bay_gio=LUC)
    assert kq["ma_thoat"] == 2 and kq["khong_do"] and kq["viec_he"]


def test_cung_phan_loai_voi_luot_tuan():
    thay = {**CHUA_DO, **CAN_SUA}
    song = G.lop_he_song(Chay(**thay), bay_gio=LUC)
    tuan = G.luot([ST], Chay(**thay), bay_gio=LUC, co_crypto=lambda: True)
    nguon = {"kiem_chung_he_thong", "giam_sat_agent", "lop_quy_chuan"}
    assert song["khong_do"] == [x for x in tuan["khong_do_chung"] if x.get("nguon") in nguon]
    assert song["viec_he"] == [x for x in tuan["viec_he_chung"] if x.get("nguon") in nguon]
    assert song["tom_tat"] == tuan["lop_he"]
    assert "1 mục chưa đo được (R-02)" in song["khong_do"][0]["mo_ta"]
    assert song["viec_he"][0]["lenh"] == "x q5"


def test_khong_doi_cryptography(monkeypatch):
    monkeypatch.setattr(G, "co_cryptography", lambda: False)
    assert G.luot([ST], Chay(), bay_gio=LUC)["ma_thoat"] == 2  # lượt tuần không đo khi thiếu
    kq = G.lop_he_song(Chay(), bay_gio=LUC)
    assert kq["ma_thoat"] == 0 and kq["khong_do"] == []


def test_cli_lop_he_json_in_dung_va_tra_dung_ma(monkeypatch, capsys):
    monkeypatch.setattr(G, "_chay_that", Chay(**CHUA_DO))
    assert G.main(["lop-he", "--json"]) == 2
    kq = json.loads(capsys.readouterr().out)
    assert kq["schema"] == "ebm.governor_lop_he/1" and kq["ma_thoat"] == 2
    assert "R-02" in kq["khong_do"][0]["mo_ta"]


def test_cli_lop_he_ban_chu_co_tom_tat(monkeypatch, capsys):
    monkeypatch.setattr(G, "_chay_that", Chay(**CAN_SUA))
    assert G.main(["lop-he"]) == 1
    ra = capsys.readouterr().out
    assert "Lớp quy chuẩn: 🟢 0 đạt · 🤖 1 cần sửa · ⚪ 0 chưa đo được" in ra
    assert "🤖 Lớp quy chuẩn: 1 mục cần sửa (Q5)" in ra and "Cần bác sĩ kiểm chứng." in ra
