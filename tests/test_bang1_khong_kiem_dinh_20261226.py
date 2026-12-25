# -*- coding: utf-8 -*-
"""Bảng đặc điểm nền chỉ mô tả, không kiểm định — một luật từ kế hoạch phân tích (G4) tới bài báo (G7) (26/12/2026).

Đọc 59 bài giả lập như phản biện: 17 bài in cột p ở Bảng 1. Khung bảng của đề cương cấm cột đó (K9), SAP của G4 lại định
nó cho mọi thiết kế quan sát, và G6 kiểm định cả khi SAP không định (bốn bài chẩn đoán, dự báo). STROBE, bản giải thích,
mục 14a (PMID 17941715): không kiểm định trong bảng mô tả. SAP đã khoá còn định cột p thì G6 vẫn tính."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
for _d in (GOC / "tools", GOC / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

pd = pytest.importorskip("pandas")

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_bang1_dac_thu_20261117 import _df_du_bao, gia_khoa  # noqa: E402,F401
from test_doc_bai_nhu_phan_bien_20261224 import DE_TAI, _benh_chung, _chay_g6, _ket_qua  # noqa: E402

CO_P = "**Bảng 1 — Đặc điểm nền:**\n| Biến | A | B | p |\n|---|---|---|---|\n| Tuổi | | | |\n"
KHONG_P = "**Bảng 1 — Đặc điểm nền:**\n| Biến | A | B |\n|---|---|---|\n| Tuổi | | |\n"


def _sap(ma: str, kieu_ghep: str = "tan_suat", meta: dict | None = None) -> str:
    return G4.generate("S", "Chủ đề", ma, ma, "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-26",
                       khung={"kieu_ghep": kieu_ghep} if ma == "case_control" else None, hon_hop=meta or {})


def _muc(sap: str, so: int) -> str:
    return re.search(rf"^### §{so}\b.*?(?=^### §|\Z)", sap, re.S | re.M).group(0)


def _bang_1(sap: str) -> str:
    return re.search(r"^\*\*Bảng 1\b.*?(?=^\*\*Bảng |\Z)", _muc(sap, 11), re.S | re.M).group(0)


def _ghi_sap(goc: Path, ma: str, chu: str) -> None:
    d = goc / "exports" / ma
    d.mkdir(parents=True, exist_ok=True)
    (d / f"G4_A5_SAP_FINAL_{ma}.md").write_text(chu, encoding="utf-8", newline="\n")


# ───────────────────────────── G4: kế hoạch phân tích ─────────────────────────────
@pytest.mark.parametrize("ma, kieu", [("cohort", ""), ("cross_sectional", ""), ("case_control", "tan_suat"),
                                      ("case_control", "ca_the")])
def test_sap_khong_dinh_cot_p_o_bang_dac_diem_nen(ma, kieu):
    sap = _sap(ma, kieu)
    b1, s3 = _bang_1(sap), _muc(sap, 3)
    assert "| p |" not in b1 and "Không có cột p" in b1 and "t-test" not in s3
    assert "KHÔNG kiểm định ý nghĩa" in s3
    if kieu != "ca_the":  # ghép cặp cá thể có lý do riêng: ca và chứng không độc lập với nhau
        assert "PMID 17941715" in b1 and "PMID 17941715" in s3 and "phân tích đa biến" in s3
    hang = [d for d in b1.splitlines() if d.startswith("|")]
    assert len(hang) == 5 and {d.count("|") for d in hang} == {4}, "dòng đầu, dòng kẻ và mọi hàng cùng số cột"


def test_sap_van_giu_cot_p_o_bang_ket_cuc():
    assert "| Kết cục | N (%) / Trung vị | 95%CI | p |" in _muc(_sap("cohort"), 11)


def test_khung_truoc_sau_hai_mau_khong_co_cot_p():
    khung = "\n".join(BT.BIEN_THE["before_after"]["sap_g4"]["bang_gia"]["khong_ghep_cap"])
    b1 = khung.split("**Bảng 2")[0]
    assert "| p |" not in b1 and "Không có cột p" in b1
    assert {d.count("|") for d in b1.splitlines() if d.startswith("| ")} == {4}


# ───────────────────────────── G6: theo đúng SAP đã khoá ─────────────────────────────
@pytest.mark.parametrize("chu, co", [
    (CO_P, True), (KHONG_P, False), ("", False),
    (CO_P.replace("| p |", "| Giá trị p |", 1), True), (CO_P.replace("| p |", "| P-value |", 1), True),
    (CO_P.replace(":**\n", ":**\n\n> Mô tả theo nhóm.\n\n"), True),       # có dòng chú trước bảng
    (KHONG_P + "\n**Bảng 2 — Kết cục chính:**\n| Kết cục | 95%CI | p |\n|---|---|---|\n", False),
    ("## §11\n**Bảng 1, Đặc điểm nền:** xem đề cương\n\n### §12\n| Đại lượng | p |\n|---|---|\n", False),
    (CO_P.replace("| B |", "| Nhóm p |"), True), (KHONG_P.replace("| B |", "| Nhóm p |"), False),
])
def test_doc_cot_p_cua_bang_1_trong_sap(tmp_path, monkeypatch, chu, co):
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    _ghi_sap(tmp_path, "S", chu)
    assert RSA.sap_dinh_kiem_nen("S") is co


def test_khong_co_sap_thi_khong_kiem_dinh(tmp_path, monkeypatch):
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    assert RSA.sap_dinh_kiem_nen("S") is False


@pytest.mark.parametrize("thiet_ke", ["cohort", "case_control"])
@pytest.mark.parametrize("sap, co_p", [(CO_P, True), (KHONG_P, False)])
def test_luot_g6_that_kiem_dinh_nen_theo_sap(tmp_path, monkeypatch, thiet_ke, sap, co_p):
    _ghi_sap(tmp_path, DE_TAI, sap)
    tt = _chay_g6(tmp_path, monkeypatch, thiet_ke)
    bang = [tt["table1"], *([tt["theo_benh"]["table1"]] if thiet_ke == "case_control" else [])]
    for b in bang:
        assert b["rows"] and all((r["p"] is not None) is co_p for r in b["rows"])
        assert co_p or {r["test"] for r in b["rows"]} == {RSA.KHONG_KIEM_DINH_NEN_SAP}


def test_sap_rct_co_cot_p_van_khong_kiem_dinh(tmp_path, monkeypatch):
    """Khác biệt nền giữa các nhóm đã ngẫu nhiên hoá là do may rủi: không có SAP nào bật được phép kiểm này."""
    _ghi_sap(tmp_path, DE_TAI, CO_P)
    tt = _chay_g6(tmp_path, monkeypatch, "rct")
    assert {(r["p"], r["test"]) for r in tt["table1"]["rows"]} == {(None, RSA.KHONG_KIEM_DINH_NEN_RCT)}


def test_ghep_cap_ca_the_giu_ly_do_rieng():
    tb = RSA.theo_tinh_trang_benh(_benh_chung(), "benh", "thuoc", ["tuoi"], ghep_ca_the=True, kiem_dinh_nen=True)
    assert all(r["p"] is None and "ghép cặp" in r["test"] for r in tb["table1"]["rows"])


@pytest.mark.parametrize("sap, co_p", [(CO_P, True), (KHONG_P, False)])
def test_thiet_ke_dac_thu_cung_mot_luat(gia_khoa, monkeypatch, sap, co_p):  # noqa: F811
    gia_khoa(_df_du_bao())
    monkeypatch.setattr(P, "_ma_thiet_ke_de_tai", lambda study: "prediction")
    monkeypatch.setattr(RSA, "sap_dinh_kiem_nen", lambda study: sap == CO_P)
    t1 = P.bang1_dac_thu("X", "du_bao", {"outcome": "nhap_vien_12t", "covariates": ["tuoi"]})
    assert t1["rows"] and all(("p" in r) is co_p for r in t1["rows"])
    assert co_p or {r["test"] for r in t1["rows"]} == {RSA.KHONG_KIEM_DINH_NEN_SAP}


# ───────────────────────────── G7: bài báo nói lý do một lần ─────────────────────────────
def test_ban_gui_di_bo_cot_p_va_noi_ly_do(tmp_path, monkeypatch):
    _ghi_sap(tmp_path, DE_TAI, KHONG_P)
    tt = _chay_g6(tmp_path, monkeypatch, "cohort")
    bang = [d for d in _ket_qua(tt)["s2"] if d.startswith("|")]
    gon = BN._gon_cot_kiem_dinh([*bang, ""])
    assert "kiểm định" in bang[0] and "kiểm định" not in gon[0] and gon[0].count("|") == bang[0].count("|") - 1
    assert "Không kiểm định từng biến: bảng chỉ mô tả người tham gia.  " in gon
    assert G7.cau_phep_kiem_bang1(tt["table1"]["rows"]) == "", "không có p thì không nêu phép kiểm"
    assert len(RSA.KHONG_KIEM_DINH_NEN_SAP) <= 80, "ô kiểm định của bản thảo cắt ở 80 ký tự"
