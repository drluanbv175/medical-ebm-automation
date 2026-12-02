# -*- coding: utf-8 -*-
"""Kiểm BỘ CHẤM ĐIỂM CHẤT LƯỢNG NGHIÊN CỨU (tools/cham_diem_nghien_cuu.py — 01/12/2026).

Hợp đồng khoá ở đây: (a) ba trục cùng nghĩa với chốt ký ba trục; (b) ⚪ KHÔNG BAO GIỜ tính đạt và không có điểm khi
độ phủ < 100%; (c) «chờ người» CHỈ theo bảng trách nhiệm — không đoán theo tên mã, không đẩy việc của hệ sang người;
(d) sổ khoá chỉ áp dụng cho cổng đã khoá; (e) công thức công khai, thang nội bộ được nói rõ.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import cham_diem_nghien_cuu as S  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402


def _tc(ma, st):
    return {"id": ma, "status": st}


def _nt(ma, mau, tieu_chi=(), ly_do=""):
    return {"ma": ma, "ten": ma, "mau": mau, "ly_do": ly_do, "tieu_chi": list(tieu_chi)}


QMS_TOT = {"vet_ok": True, "so_khoa": {"do": [], "vang": [], "xanh": ["G1"], "chua_chup": False}, "capa": []}


# ---------------------------------------------------------------- trục khoa học
def test_khoa_hoc_khong_do_duoc_la_chua_do_khong_co_ty_le():
    t = S.truc_khoa_hoc([], False)
    assert t["chua_do"] == 1 and t["ty_le_dat"] is None and t["do_phu"] == 0.0


def test_khoa_hoc_cho_nguoi_chi_theo_bang_trach_nhiem():
    hang = [_tc("G2-AUTO-01", "PASS"), _tc("G2-HUMAN-01", "REVIEW"), _tc("G2-AUTO-05", "REVIEW"),
            _tc("G2-AUTO-06", "BLOCK")]
    t = S.truc_khoa_hoc(hang, True, {"G2-HUMAN-01", "G2-AUTO-05"})
    assert (t["dat"], t["cho_nguoi"], t["chua_dat"]) == (1, 2, 1)
    assert t["ty_le_dat"] == 0.25 and t["do_phu"] == 1.0


def test_khoa_hoc_khong_co_bang_trach_nhiem_thi_khong_suy_cho_nguoi_tu_ten_ma():
    t = S.truc_khoa_hoc([_tc("G2-HUMAN-01", "REVIEW")], True, None)
    assert t["cho_nguoi"] == 0 and t["chua_dat"] == 1


# ---------------------------------------------------------------- trục nguyên tắc
def test_nguyen_tac_xam_khong_bao_gio_la_dat():
    t = S.truc_nguyen_tac([_nt("N1", NTC.XANH), _nt("N2", NTC.XAM)], [], set())
    assert (t["dat"], t["chua_do"]) == (1, 1) and t["ty_le_dat"] == 1.0 and t["do_phu"] == 0.5


def test_nguyen_tac_vang_chi_con_viec_nguoi_la_cho_nguoi_con_lai_chua_dat():
    hang = [_tc("A", "REVIEW"), _tc("B", "REVIEW"), _tc("C", "PASS")]
    mau = [_nt("N1", NTC.VANG, ["A", "C"]), _nt("N2", NTC.VANG, ["A", "B"]), _nt("N3", NTC.DO, ["A"])]
    t = S.truc_nguyen_tac(mau, hang, {"A"})
    assert (t["cho_nguoi"], t["chua_dat"]) == (2, 1)  # N1 (chỉ A) + N3 (chỉ A) chờ người; N2 còn B của hệ


# ---------------------------------------------------------------- trục chất lượng
def test_chat_luong_tot_va_so_khoa_cong_da_khoa():
    t = S.truc_chat_luong("G1", QMS_TOT, True)
    assert (t["dat"], t["tong"], t["chua_do"]) == (3, 3, 0)


def test_chat_luong_cong_chua_khoa_khong_tinh_so_khoa():
    q = dict(QMS_TOT, so_khoa={"do": [], "vang": [], "xanh": [], "chua_chup": True})
    t = S.truc_chat_luong("G5", q, False)
    assert (t["tong"], t["dat"], t["chua_do"]) == (2, 2, 0)


def test_chat_luong_cong_da_khoa_ma_so_chua_khoi_tao_la_chua_do():
    q = dict(QMS_TOT, so_khoa={"do": [], "vang": [], "xanh": [], "chua_chup": True})
    t = S.truc_chat_luong("G1", q, True)
    assert t["chua_do"] == 1 and t["do_phu"] < 1


def test_chat_luong_khong_biet_da_khoa_la_chua_do():
    assert S.truc_chat_luong("G1", QMS_TOT, None)["chua_do"] == 1


def test_chat_luong_da_khoa_ma_chua_vao_so_la_chua_do():
    q = dict(QMS_TOT, so_khoa={"do": [], "vang": [], "xanh": ["G0"], "chua_chup": False})
    assert S.truc_chat_luong("G1", q, True)["chua_do"] == 1


@pytest.mark.parametrize("so", [
    {"do": ["G1: KHOÁ BỊ PHÁ — nội dung đổi"], "vang": [], "xanh": [], "chua_chup": False},
    {"do": ["sổ khoá khác băm ghi ở vết kiểm toán — sổ bị SỬA TAY"], "vang": [], "xanh": ["G1"], "chua_chup": False},
    {"do": [], "vang": ["G1: đang MỞ CÓ KIỂM SOÁT bởi CAPA-1"], "xanh": [], "chua_chup": False},
])
def test_chat_luong_so_khoa_do_vang_la_chua_dat(so):
    assert S.truc_chat_luong("G1", dict(QMS_TOT, so_khoa=so), True)["chua_dat"] == 1


def test_chat_luong_vet_hong_va_vet_khong_doc_duoc():
    assert S.truc_chat_luong("G1", dict(QMS_TOT, vet_ok=False), True)["chua_dat"] == 1
    assert S.truc_chat_luong("G1", dict(QMS_TOT, vet_ok=None), True)["chua_do"] == 1


@pytest.mark.parametrize("capa,chua_dat", [
    ([{"ma": "C1", "trang_thai": "MO", "muc_do": "chinh", "pham_vi": {"cong": ["G1"]}}], 1),
    ([{"ma": "C1", "trang_thai": "MO", "muc_do": "nghiem_trong", "pham_vi": {"cong": ["G1", "G2"]}}], 1),
    ([{"ma": "C1", "trang_thai": "MO", "muc_do": "nhe", "pham_vi": {"cong": ["G1"]}}], 0),
    ([{"ma": "C1", "trang_thai": "DONG", "muc_do": "chinh", "pham_vi": {"cong": ["G1"]}}], 0),
    ([{"ma": "C1", "trang_thai": "MO", "muc_do": "chinh", "pham_vi": {"cong": ["G2"]}}], 0),
])
def test_chat_luong_capa(capa, chua_dat):
    assert S.truc_chat_luong("G1", dict(QMS_TOT, capa=capa), True)["chua_dat"] == chua_dat


def test_chat_luong_capa_khong_doc_duoc_la_chua_do():
    assert S.truc_chat_luong("G1", dict(QMS_TOT, capa=None), True)["chua_do"] == 1


# ---------------------------------------------------------------- trạng thái + điểm
def _truc(dat=1, cho=0, chua_dat=0, chua_do=0):
    t = S._truc_rong()
    t.update(dat=dat, cho_nguoi=cho, chua_dat=chua_dat, chua_do=chua_do, tong=dat + cho + chua_dat + chua_do)
    return S._chot(t)


def test_thu_tu_uu_tien_trang_thai():
    assert S.trang_thai_cong({"a": _truc(chua_dat=1), "b": _truc(chua_do=1), "c": _truc(cho=1)}) == "CHUA_DAT"
    assert S.trang_thai_cong({"a": _truc(), "b": _truc(chua_do=1), "c": _truc(cho=1)}) == "CHUA_DO_DU"
    assert S.trang_thai_cong({"a": _truc(), "b": _truc(), "c": _truc(cho=1)}) == "CHO_NGUOI"
    assert S.trang_thai_cong({"a": _truc(), "b": _truc(), "c": _truc()}) == "DAT"


def test_diem_chi_khi_du_do_phu_va_dung_cong_thuc():
    assert S.diem_cong({"a": _truc(dat=1), "b": _truc(dat=1, chua_dat=1), "c": _truc(dat=3, cho=1)}) == 75.0
    assert S.diem_cong({"a": _truc(), "b": _truc(chua_do=1), "c": _truc()}) is None


# ---------------------------------------------------------------- cham() đầu-cuối với bộ đo giả
def _tt(**cong):
    """{cổng: (co_tai_lieu, da_khoa)} — cổng không khai = chưa có tài liệu."""
    return lambda study, out: {g: {"co_tai_lieu": cong.get(g, (False, False))[0],
                                   "da_khoa": cong.get(g, (False, False))[1]} for g in S.CONG}


def _cc(hang, cho_nguoi=()):
    return lambda study, g, out: {"status": "READY", "hang": hang, "do_duoc": True, "cho_nguoi": list(cho_nguoi)}


def _chay(**kw):
    kw.setdefault("qms", lambda study, out: QMS_TOT)
    kw.setdefault("nguyen_tac", lambda g, hang, do: [_nt(f"N-{g}", NTC.XANH, ["X"])])
    return S.cham("ST", Path("/khong/ton/tai"), **kw)


def test_cham_cong_chua_toi_khong_cham_va_diem_de_tai_khi_du():
    kq = _chay(trang_thai=_tt(G0=(True, False)), cham_cong=_cc([_tc("X", "PASS")]))
    g0 = kq["cong"][0]
    assert g0["trang_thai"] == "DAT" and g0["diem"] == 100.0
    assert all(r["trang_thai"] == "CHUA_TOI" for r in kq["cong"][1:])
    assert kq["diem_de_tai"] == 100.0 and kq["do_phu_cong"] == "1/1" and S.ma_thoat(kq) == 0


def test_cham_mot_cong_thieu_do_thi_khong_co_diem_de_tai():
    kq = _chay(trang_thai=_tt(G0=(True, False), G1=(True, True)), cham_cong=_cc([_tc("X", "PASS")]),
               qms=lambda s, o: dict(QMS_TOT, so_khoa={"do": [], "vang": [], "xanh": [], "chua_chup": True}))
    assert kq["cong"][1]["trang_thai"] == "CHUA_DO_DU" and kq["cong"][1]["diem"] is None
    assert kq["diem_de_tai"] is None and kq["do_phu_cong"] == "1/2" and S.ma_thoat(kq) == 2


def test_cham_chua_dat_ma_1_va_cho_nguoi_ma_0():
    kq = _chay(trang_thai=_tt(G2=(True, False)), cham_cong=_cc([_tc("X", "BLOCK")]),
               nguyen_tac=lambda g, h, d: [_nt("N", NTC.DO, ["X"])])
    assert kq["cong"][2]["trang_thai"] == "CHUA_DAT" and S.ma_thoat(kq) == 1
    kq = _chay(trang_thai=_tt(G2=(True, False)), cham_cong=_cc([_tc("X", "REVIEW")], ["X"]),
               nguyen_tac=lambda g, h, d: [_nt("N", NTC.VANG, ["X"])])
    assert kq["cong"][2]["trang_thai"] == "CHO_NGUOI" and S.ma_thoat(kq) == 0


def test_cham_bo_cham_cong_loi_la_chua_do_co_ghi_loi():
    def hong(study, g, out):
        raise RuntimeError("bộ chấm sập")
    kq = _chay(trang_thai=_tt(G0=(True, False)), cham_cong=hong,
               nguyen_tac=lambda g, h, d: [_nt("N", NTC.XAM, ["X"])])
    assert kq["cong"][0]["trang_thai"] == "CHUA_DO_DU" and "bộ chấm sập" in kq["cong"][0]["ly_do"]


def test_cham_chuoi_khoa_hong_thi_chat_luong_chua_do(monkeypatch):
    def hong(study, out):
        raise OSError("không đọc được")
    monkeypatch.setattr(S, "_co_tai_lieu_that", lambda out, g: g == "G0")
    kq = _chay(trang_thai=hong, cham_cong=_cc([_tc("X", "PASS")]))
    assert kq["khong_do"] and kq["cong"][0]["trang_thai"] == "CHUA_DO_DU"
    assert kq["cong"][0]["truc"]["chat_luong"]["chua_do"] >= 1


def test_bao_cao_co_cong_thuc_thang_noi_bo_va_luu_y():
    van = S.in_bao_cao(_chay(trang_thai=_tt(G0=(True, False)), cham_cong=_cc([_tc("X", "PASS")])))
    assert "Công thức:" in van and "KHÔNG phải chuẩn quốc tế" in van and "Cần bác sĩ kiểm chứng" in van


def test_cli_tham_so_sai_tra_3():
    assert S.main(["--study", "../x"]) == 3
    assert S.main(["--study", "x", "--cong", "G11"]) == 3


def test_cong_cu_chi_doc():
    src = (ROOT / "tools" / "cham_diem_nghien_cuu.py").read_text(encoding="utf-8")
    van = "\n".join(d for d in src.splitlines() if not d.strip().startswith("#"))
    for cam in ("write_text(", "write_bytes(", "open(", "subprocess", "os.replace(", "ghi_su_kien("):
        assert cam not in van, cam
