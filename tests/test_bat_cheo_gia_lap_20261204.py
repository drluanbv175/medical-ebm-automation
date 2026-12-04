"""Kịch bản trọn vòng RCT BẮT CHÉO 2 × 2 (04/12/2026): bộ sinh dữ liệu, thước đo «md_hieu_chinh», độ khớp kịch bản.

Vì sao có tệp này: kịch bản `rct_bat_cheo` (gia_lap_bien_the_kho) là kịch bản trọn vòng đầu tiên cho thử nghiệm bắt
chéo. Nếu bộ sinh `_sinh_bat_cheo` sinh sai mô hình (vd hiệu ứng điều kiện không đổi chiều theo trình tự, hiệu ứng
người tách theo giai đoạn) thì G6 vẫn chạy ra một số β — nhưng số đó không còn là hiệu ứng điều trị τ mà bộ tính
Julious 2004 (PMID 15195324) đã dùng để tính cỡ mẫu, và mọi chốt sau G6 đo trên dữ liệu sai mô hình. Các ca dưới đây
khoá: (1) phân tích Hills–Armitage (hồi quy nửa hiệu số theo trình tự) khôi phục đúng τ và hiệu ứng giai đoạn π; (2)
biến thiên trong người của nửa hiệu số đúng σw/√2 (giả định của bộ tính); (3) cột calc để trống cho G6; (4) thước đo
«md_hieu_chinh» chỉ đọc hệ số β của mô hình TUYẾN TÍNH; (5) tham số kịch bản khớp nhau giữa G1, G3 và bộ sinh.
"""

from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import run_g3_auto as G3  # noqa: E402

KB = BTK.kich_ban_kho()["rct_bat_cheo"]
BC = KB["bien_the"]["bat_cheo"]


def _sinh(n: int, hat: int = 20261204) -> list:
    rows = [{} for _ in range(n)]
    TV._sinh_bat_cheo(rows, BC, "trinh_tu", random.Random(hat))
    return rows


def _nua_hieu(rows: list, k: str) -> tuple:
    c1, c2 = BC["cot"][k]
    d = {t: [(r[c1] - r[c2]) / 2 for r in rows if r["trinh_tu"] == t] for t in (0, 1)}
    return d[0], d[1]


@pytest.fixture(scope="module")
def lon() -> list:
    return _sinh(4000)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_hills_armitage_khoi_phuc_hieu_ung_dieu_tri(lon, k):
    """β của trình tự trong hồi quy nửa hiệu số = hiệu trung bình nửa hiệu số giữa hai trình tự = τ (tối − sáng)."""
    d0, d1 = _nua_hieu(lon, k)
    beta = statistics.fmean(d1) - statistics.fmean(d0)
    tau = float(BC["hieu_ung"][k])
    # SE ≈ (σw/√2)·√(1/2000 + 1/2000): 0,18 (tâm trương) · 0,27 (tâm thu) ⇒ ngưỡng ≈ 3,5 SE
    assert abs(beta - tau) < (0.65 if k == "ha_ttr" else 0.95), (k, beta, tau)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_hieu_ung_giai_doan_tach_khoi_dieu_tri(lon, k):
    """Trung bình (gđ 2 − gđ 1) gộp hai trình tự = π: hiệu ứng điều trị triệt tiêu vì hai trình tự cân bằng."""
    c1, c2 = BC["cot"][k]
    pi = statistics.fmean(r[c2] - r[c1] for r in lon)
    assert abs(pi - float(BC["giai_doan"][k])) < 0.5, (k, pi)


@pytest.mark.parametrize("k", ["ha_ttr", "ha_tt"])
def test_bien_thien_trong_nguoi_dung_gia_dinh_julious(lon, k):
    """SD nửa hiệu số trong mỗi trình tự = σw/√2 — hiệu ứng người (σb) triệt tiêu trong hiệu hai giai đoạn. Đột biến
    tách hiệu ứng người theo từng giai đoạn làm SD tăng lên √((2σw² + 2σb²)/4)."""
    d0, d1 = _nua_hieu(lon, k)
    mong = float(BC["sd_trong"][k]) / 2 ** 0.5
    for d in (d0, d1):
        assert abs(statistics.stdev(d) - mong) < 0.45, (k, statistics.stdev(d), mong)


def test_hieu_ung_nguoi_co_that_va_tuong_quan_giua_hai_chi_so(lon):
    """Mỗi người mang một hiệu ứng riêng (σb) — tương quan hai giai đoạn của cùng chỉ số dương rõ; tâm thu và tâm
    trương cùng người tương quan (cùng nhân tố chung)."""
    def r(x, y):
        return statistics.correlation(x, y)

    t1 = [x["ha_ttr_gd1"] for x in lon]
    assert r(t1, [x["ha_ttr_gd2"] for x in lon]) > 0.25
    assert r(t1, [x["ha_tt_gd1"] for x in lon]) > 0.15


def test_trinh_tu_can_bang_cot_calc_trong_bien_co_nhi_phan():
    for n in (74, 75):
        rows = _sinh(n, hat=7)
        assert sum(r["trinh_tu"] for r in rows) == n // 2
    rows = _sinh(400, hat=11)
    for r in rows:
        for k, cot in BC["cot"].items():
            lo, hi = BC["khoang"][k]
            assert all(isinstance(r[c], int) and lo <= r[c] <= hi for c in cot)
        assert all(r[c] is None for c in BC["calc"])  # nửa hiệu số tính SAU khoá ở G6 (bien_phai_sinh)
        assert all(r[c] in (0, 1) for c in BC["bien_co"])
    for cot, p in BC["bien_co"].items():
        assert abs(statistics.fmean(r[cot] for r in rows) - p) < 0.06


def test_cung_hat_cung_du_lieu():
    assert _sinh(50, hat=3) == _sinh(50, hat=3)


def test_ap_bien_the_goi_bo_sinh_bat_cheo():
    """Đường thật của trọn vòng: `_ap_bien_the` đọc khối «bat_cheo» của kịch bản và gọi bộ sinh — thiếu nhánh này thì
    cột giai đoạn giữ dữ liệu sinh chung (không có hiệu ứng điều kiện đổi chiều theo trình tự)."""
    rows = [{} for _ in range(40)]
    TV._ap_bien_the(rows, KB["bien_the"], None, "trinh_tu", KB["pi"]["G3"], random.Random(5))
    assert sum(r["trinh_tu"] for r in rows) == 20
    assert all(isinstance(r[c], int) for r in rows for cot in BC["cot"].values() for c in cot)
    assert all(r[c] is None for r in rows for c in BC["calc"])


# ── thước đo «md_hieu_chinh»
def _tom(tmp_path: Path, mv: dict) -> SimpleNamespace:
    (tmp_path / "G6_analysis_summary.json").write_text(
        json.dumps({"dac_ta_phan_tich": {"group": "trinh_tu"}, "multivariate": mv}), encoding="utf-8", newline="\n")
    return SimpleNamespace(out=tmp_path, kb=KB)


def test_md_hieu_chinh_doc_beta_cua_bien_nhom_mo_hinh_tuyen_tinh(tmp_path):
    assert "md_hieu_chinh" in TV.TronVong.THUOC_DO
    kq = [{"variable": "tuoi", "beta": 0.1, "CI_95": [0.0, 0.2], "p": 0.04},
          {"variable": "trinh_tu", "beta": -4.27, "CI_95": [-6.1, -2.4], "p": 0.0001}]
    u = TV.TronVong._uoc_luong(_tom(tmp_path, {"model": "linear", "results": kq}), "md_hieu_chinh", "G6")
    assert u == {"uoc": -4.27, "ci": [-6.1, -2.4], "p": 0.0001, "nguon": "G6_table4_multivariate.txt", "so_le": 2}


@pytest.mark.parametrize("mv", [
    {"model": "logistic", "results": [{"variable": "trinh_tu", "beta": -4.0, "OR_adj": 0.5, "CI_95": [0.3, 0.8]}]},
    {"results": [{"variable": "trinh_tu", "beta": -4.0, "CI_95": [-6, -2]}]},  # không khai mô hình ⇒ không đoán
    {"model": "linear", "results": [{"variable": "trinh_tu", "beta": -4.0, "CI_95": [-6, None]}]},
    {"model": "linear", "results": [{"variable": "tuoi", "beta": 0.1, "CI_95": [0, 0.2]}]},
])
def test_md_hieu_chinh_khong_xanh_gia(tmp_path, mv):
    """Logistic (β là log-odds), không khai mô hình, KTC thiếu, hay không có biến nhóm ⇒ không có thước đo."""
    assert not TV.TronVong._uoc_luong(_tom(tmp_path, mv), "md_hieu_chinh", "G6")


# ── độ khớp của kịch bản
def test_kich_ban_khop_giua_g1_g3_va_bo_sinh():
    g1 = KB["pi"]["G1"]["bien_the_thiet_ke"]
    g3 = KB["pi"]["G3"]
    ts = g1["co_mau"]["tham_so"]
    assert g1["ma"] == "crossover" and KB["thiet_ke"] == "rct"
    assert ts["sd_trong"] == g3["sd"] == BC["sd_trong"]["ha_ttr"]
    assert ts["hieu_ung"] == g3["effect_size"] == abs(BC["hieu_ung"]["ha_ttr"])
    meta = {"gate_params": {"G1": {BTTK.KHOA_G1: g1}}}
    kq = G3.ap_co_mau_bien_the(meta, "rct", g3["alpha"], g3["power"], g3["dropout"], 100)["ket_qua"]
    assert kq["n"] == BTK.BAT_CHEO["n_phan_tich"] == 66
    assert -(-kq["n"] // (1 - g3["dropout"])) == g3["confirmed_n"] == BTK.BAT_CHEO["n_tuyen"]


def test_kich_ban_khong_kich_hoat_phan_tich_ton_hai_theo_trinh_tu():
    """Biến cố bất lợi khai THEO ĐIỀU KIỆN (tối/sáng): tên không được trùng biến tổn hại mà `_dac_ta_rct` so «theo
    nhóm» — với bắt chéo, nhóm là trình tự, so sánh tổn hại theo trình tự sai đơn vị phân tích."""
    ten = {b[0] if isinstance(b, (list, tuple)) else b.get("ten") for b in KB["bien_so"]["bo_bien"]}
    ton_hai = {t for nhom, _m, _i in TV.TronVong._TON_HAI_RCT for t in nhom}
    assert not ten & ton_hai
    assert set(BC["bien_co"]) <= ten


def test_ma_tran_co_dinh_nghia_thay_the_cung_khai_niem():
    """SAP §9 đòi định nghĩa thay thế của kết cục chính — thiếu thì sinh mục làm tay. Kịch bản khai nửa hiệu số tâm
    thu (cùng khái niệm huyết áp) với căn cứ."""
    # dòng ma trận: (mục tiêu, khái niệm, vai trò, biến, kiểu, mã, cách đo/căn cứ, neo SAP)
    mt = {d[2]: d for d in KB["bien_so"]["ma_tran"]}
    chinh, thay = mt["ket_cuc_chinh"], mt["dinh_nghia_thay_the"]
    assert thay[1] == chinh[1]  # cùng khái niệm ⇒ SAP §9 nhận là định nghĩa thay thế của kết cục chính
    assert "PMID" in thay[6]
    assert {chinh[3], thay[3]} == set(BC["calc"])  # cả hai là nửa hiệu số tính sau khoá


def test_bang_chung_nen_moi_menh_de_co_so_lieu_tu_co_trich_dan():
    """K10 của đề cương nộp tách câu ở «;» ngoài ngoặc và đòi MỖI mệnh đề mang số liệu kiểu kết quả có trích dẫn — lời
    khai bằng chứng nền của kịch bản phải tự đạt (lượt trọn vòng 04/12/2026 từng trượt vì chỉ mệnh đề đầu có PMID)."""
    es = KB["pi"]["G1"]["evidence_summary"]
    so_lieu = [m for m in KDC._menh_de(es) if KDC._SO_KET_QUA_RE.search(m)]
    assert any("RR 0,89" in m for m in so_lieu)  # mệnh đề ước lượng Cochrane được K10 nhận là số liệu kết quả
    assert all("PMID 38353289" in m for m in so_lieu), so_lieu
