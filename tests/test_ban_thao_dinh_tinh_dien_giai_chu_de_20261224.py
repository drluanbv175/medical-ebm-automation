# -*- coding: utf-8 -*-
"""24/12/2026 — đọc trọn bài định tính như một phản biện: chủ đề chỉ có tên và số đếm, câu phần mềm chép «phần
định lượng nếu kế hoạch có (vd …)» của khuôn SAP, và đề tài định tính lại nói «kế hoạch phân tích thống kê»."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import gia_lap_tron_vong as GL  # noqa: E402
import run_g7_auto as G7  # noqa: E402

KQ = {"chu_de": [("A", 8), ("B", 8)], "tong_ban": 20}


def _meta(g7: dict) -> dict:
    return {"gate_params": {"G1": {"design": "qualitative", "research_question": "Trải nghiệm ra sao?"}, "G7": g7}}


def _ket_qua(tmp_path, monkeypatch, g7: dict) -> str:
    monkeypatch.setattr(G7, "_ket_qua_dinh_tinh_de_tai", lambda _d: dict(KQ))
    return "\n".join(G7.khoi_dinh_tinh_g7(tmp_path, _meta(g7), {})["ket_qua"])


def test_chu_de_chua_dien_giai_thi_in_o_neu_ten(tmp_path, monkeypatch):
    van = _ket_qua(tmp_path, monkeypatch, {"theme_descriptions": {"A": "Người tham gia lo hai điều"}})
    assert "- «A»: Người tham gia lo hai điều.  " in van
    dong_b = next(x for x in van.split("\n") if x.startswith("- «B»"))
    assert "[CẦN" in dong_b and "chủ đề «B»" in dong_b and "theme_descriptions" in dong_b


def test_du_loi_dien_giai_thi_khong_con_o(tmp_path, monkeypatch):
    van = _ket_qua(tmp_path, monkeypatch, {"theme_descriptions": {"A": "Một.", "B": "Hai."}})
    khoi = van[van.index("*Nội dung từng chủ đề:*"):van.index("*Trích lời minh hoạ")]
    assert "[CẦN" not in khoi and "Một.." not in khoi


def test_khoa_dien_giai_chu_de_trong_hop_dong_tac_gia():
    assert "theme_descriptions" in G7.KHOA_TAC_GIA_BAN_THAO


CHU_DE_MAU = [*GL.LOI_KE_CHU_DE, *(t for ds in GL.CHU_DE_DINH_TINH_HON_HOP.values() for t, _ in ds)]


@pytest.mark.parametrize("chu_de", CHU_DE_MAU)
def test_ho_so_mau_co_loi_dien_giai_moi_chu_de(chu_de):
    assert GL.MO_TA_CHU_DE.get(chu_de)


def test_gia_lap_chi_khai_chu_de_co_trong_ket_qua(tmp_path, monkeypatch):
    ten = "Gia đình hỗ trợ học cách tiêm"
    monkeypatch.setattr(G7, "_ket_qua_dinh_tinh_de_tai", lambda _d: {"chu_de": [(ten, 3), ("Lạ", 1)], "tong_ban": 5})
    o = SimpleNamespace(out=tmp_path)
    assert set(GL.TronVong._mo_ta_chu_de_tac_gia(o, _meta({}))) == {ten}
    assert GL.TronVong._mo_ta_chu_de_tac_gia(o, {"gate_params": {"G1": {"design": "rct"}}}) == {}


PM_SAP = "NVivo 14 (mã hoá, quản lý bản gỡ băng); phần định lượng nếu kế hoạch có (vd thống kê mô tả) bằng Python"
KHOA = "kế hoạch phân tích đã khoá, ký ngày 01/01/2027"


def _muc_6(design: str, sap: dict) -> str:
    kh = G7.khung_theo_thiet_ke_g7(design, None, sap)
    return "\n".join(kh["muc_phan_tich"](KHOA, "", "", "0,05"))


def test_phan_mem_dinh_tinh_noi_dung_viec_da_lam():
    van = _muc_6("qualitative", {"phan_mem": PM_SAP, "phan_mem_da_chay": "Python 3.14"})
    assert "nếu kế hoạch có" not in van and "(vd" not in van
    assert "NVivo 14" in van
    assert "bảng mô tả người tham gia và độ thống nhất mã hoá tính bằng Python 3.14" in van


def test_phan_mem_dinh_tinh_chua_chay_thi_khong_ke_viec_chua_lam():
    van = _muc_6("qualitative", {"phan_mem": PM_SAP})
    assert "NVivo 14" in van and "nếu kế hoạch có" not in van and "độ thống nhất mã hoá tính bằng" not in van
