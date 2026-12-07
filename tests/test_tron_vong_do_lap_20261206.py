# -*- coding: utf-8 -*-
"""Kịch bản trọn vòng ĐO LẶP `rct_do_lap` (06/12/2026, phần B M1 đánh giá cổng G6 — phương án b bác sĩ duyệt).

Vì sao có tệp này: `rct_do_lap` là kịch bản trọn vòng đầu tiên cho kết cục đo lặp (huyết áp tâm thu tháng 0, 2, 4, 6;
mô hình hỗn hợp nhóm × thời gian). Sáu chỗ nối mới phải khớp nhau, nếu không G6 phân tích một bộ lần đo khác bộ đã thiết
kế và tính cỡ mẫu:
(1) bộ tính G3 Heo & Leon 2010 (PMID 20496206) — kiểm ĐỘC LẬP bằng phương sai GLS chính xác của hệ số tương tác;
(2) biến thể `repeated_measures`: lịch đo (`lich_do_lap`), danh mục hình và lời khai §5 theo MÃ CHUỖI;
(3) ma trận mục tiêu–biến: vai «lan_do» ghép đúng kết cục (MT-14), cột theo thứ tự lịch — G6 không đoán theo tên biến;
(4) G6: chuyển dạng rộng → dài, đối chiếu đặc tả với ma trận + lịch G1, `n_total` là SỐ NGƯỜI (không phải số lần đo);
(5) sơ đồ luồng: hộp «ghi_nhan» (bỏ cuộc giữa chừng vẫn được phân tích — CONSORT 2025 mục 22b) không trừ khỏi luồng;
(6) bộ sinh dữ liệu: nhóm cân bằng, bỏ cuộc đơn điệu đúng tỷ lệ, `theo_doi` đúng mốc cuối; GEE hội tụ ở GEE_CTOL.
Dữ liệu GIẢ LẬP — không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import json
import math
import random
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bien_the_thiet_ke as BT  # noqa: E402
import bieu_do_bao_cao as BDB  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import mo_hinh_do_lap as MDL  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g6_auto as RG6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import ve_bieu_do as VBD  # noqa: E402

KB = BTK.kich_ban_kho()["rct_do_lap"]
DL = KB["bien_the"]["do_lap"]
G1BT = KB["pi"]["G1"]["bien_the_thiet_ke"]
COT_MT = ("muc_tieu", "khai_niem", "vai_tro", "bien", "kieu")
COT = ["ha_tt_t0", "ha_tt_t2", "ha_tt_t4", "ha_tt_t6"]
TS_RONG = {"loai_dac_thu": "do_lap", "outcome": "ha_tt", "ma_nguoi": "record_id", "thoi_diem": "thang",
           "nhom": "nhom", "cot_lan_do": COT, "moc_lan_do": [0, 2, 4, 6]}


def _meta(ma_chuoi: str = "rct", bt: dict | None = None) -> dict:
    return {"gate_params": {"G1": {"design": ma_chuoi, "bien_the_thiet_ke": G1BT if bt is None else bt}}}


def _dong(ma_tran=None) -> list:
    return [dict(zip(COT_MT, r[:5])) for r in (ma_tran or KB["bien_so"]["ma_tran"])]


def _sinh(n: int = BTK.DO_LAP["n_tuyen"], hat: int = 20261206) -> list:
    rows = [{"record_id": f"R{i + 1:04d}"} for i in range(n)]
    TV._sinh_do_lap(rows, DL, "nhom", random.Random(hat))
    return rows


def _dai_tu_rong(rows: list) -> list:
    return [{"record_id": r["record_id"], "nhom": r["nhom"], "thang": t, "ha_tt": r[c]}
            for r in rows for c, t in zip(DL["cot"], DL["moc"]) if r[c] is not None]


# ───────────────────────────── (1) cỡ mẫu G3 — Heo & Leon 2010 ─────────────────────────────
def test_co_mau_kich_ban_157_moi_nhom_luc_80():
    kq = CMB.co_mau_do_lap(20, 0.5, 1, [0, 2, 4, 6])
    assert (kq["moi_nhom"], kq["n"], kq["s_tt"], kq["so_lan_do"]) == (157, 314, 20.0, 4)
    assert 0.80 <= kq["luc"] < 0.801  # 0,80006 — làm tròn LÊN mới đủ lực
    assert CMB.luc_do_lap(156, 20, 0.5, 1, [0, 2, 4, 6]) < 0.80
    # hiệu độ dốc âm (giảm nhanh hơn) cho cùng cỡ mẫu
    assert CMB.co_mau_do_lap(20, 0.5, -1, [0, 2, 4, 6])["moi_nhom"] == 157


@pytest.mark.parametrize("sd,rho,hieu_ung,lich,mong_doi", [
    (10, 0.5, 1, [0, 2, 4, 6], 40),   # thực 39,24 — làm tròn thường ra 39 (thiếu lực)
    (15, 0.5, 2, [0, 1, 3, 7], 16),   # thực 15,36
    (15, 0.0, 2, [0, 2, 4, 6], 45),   # thực 44,15
    (20, 0.8, 1, [0, 2, 4, 6], 63),   # thực 62,79 — phần lẻ ≥ 0,5: hai cách làm tròn trùng nhau
])
def test_co_mau_do_lap_la_n_nho_nhat_dat_luc(sd, rho, hieu_ung, lich, mong_doi):
    """07/12/2026 (CI #549: đột biến TV1-CM-TRON-LEN sống sót): ca kịch bản 156,98 → 157 có phần lẻ ≥ 0,5 nên làm tròn
    thường cũng ra 157. Chốt BẤT BIẾN: số người mỗi nhóm là số NHỎ NHẤT đạt lực mục tiêu — n đạt ≥ 0,80, n − 1 không
    đạt; phần thực tính lại độc lập từ công thức dạng đóng Heo & Leon 2010, gồm ca phần lẻ < 0,5."""
    from statistics import NormalDist

    z = NormalDist().inv_cdf
    thuc = 2 * (z(0.975) + z(0.80)) ** 2 * (1 - rho) * sd ** 2 / (CMB.s_tt(lich) * hieu_ung ** 2)
    assert math.ceil(thuc) == mong_doi
    n_g = CMB.co_mau_do_lap(sd, rho, hieu_ung, lich)["moi_nhom"]
    assert n_g == mong_doi
    assert CMB.luc_do_lap(n_g, sd, rho, hieu_ung, lich) >= 0.80 > CMB.luc_do_lap(n_g - 1, sd, rho, hieu_ung, lich)


@pytest.mark.parametrize("lich,rho", [([0, 2, 4, 6], 0.5), ([0, 1, 3, 7], 0.5), ([0, 2, 4, 6], 0.0),
                                      ([0, 3, 6], 0.8)])
def test_phuong_sai_heo_leon_khop_gls_chinh_xac(lich, rho):
    """Kiểm ĐỘC LẬP: Var(β̂_nhóm×thời gian) của GLS với V = σ²[(1 − ρ)I + ρJ] (dữ liệu cân bằng, đủ lần đo) phải bằng
    2(1 − ρ)σ²/(n_g·S_tt) — công thức dạng đóng bộ tính dùng (Heo & Leon 2010)."""
    import numpy as np

    sd, n_g = 20.0, 157
    t = np.array(lich, dtype=float)
    m = len(t)
    v_inv = np.linalg.inv(sd ** 2 * ((1 - rho) * np.eye(m) + rho * np.ones((m, m))))
    info = np.zeros((4, 4))
    for g in (0, 1):
        x = np.column_stack([np.ones(m), np.full(m, g), t, g * t])
        info += n_g * x.T @ v_inv @ x
    var_gls = np.linalg.inv(info)[3, 3]
    var_dong = 2 * (1 - rho) * sd ** 2 / (n_g * CMB.s_tt(lich))
    assert var_gls == pytest.approx(var_dong, rel=1e-10)


def test_tinh_repeated_measures_tham_so_va_loi():
    ts = dict(G1BT["co_mau"]["tham_so"])
    kq = CMB.tinh("repeated_measures", ts)
    assert kq["loi"] == [] and kq["can_co"] == ["314 người"]
    assert "157 mỗi nhóm" in kq["mo_ta"] and "Heo & Leon 2010" in kq["mo_ta"]
    assert "chỉ đạt lực" in " ".join(CMB.tinh("repeated_measures", {**ts, "n": 300})["loi"])
    assert "số nguyên chẵn" in " ".join(CMB.tinh("repeated_measures", {**ts, "n": 315})["loi"])
    assert "thiếu «thoi_diem»" in " ".join(CMB.tinh("repeated_measures", {k: v for k, v in ts.items()
                                                                           if k != "thoi_diem"})["loi"])
    for sai in ({"thoi_diem": [0, 4, 2]}, {"thoi_diem": [0]}, {"thoi_diem": "0 2 4"}, {"tuong_quan": 1},
                {"hieu_ung": 0}, {"sd": -1}):
        assert CMB.tinh("repeated_measures", {**ts, **sai})["loi"], sai


def test_cli_do_lap_in_co_mau():
    r = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "co_mau_bien_the.py"), "do-lap", "--sd", "20",
                        "--tuong-quan", "0.5", "--hieu-ung", "-1", "--thoi-diem", "0", "2", "4", "6"],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    assert "314 người (157 mỗi nhóm)" in r.stdout


# ───────────────────────────── (2) biến thể repeated_measures ─────────────────────────────
def test_lich_do_lap_va_bi_danh():
    assert BT.lich_do_lap(_meta()) == [0.0, 2.0, 4.0, 6.0]
    assert BT.lich_do_lap({}) is None
    sai = json.loads(json.dumps(G1BT))
    sai["co_mau"]["tham_so"]["thoi_diem"] = [0, 0, 6]
    assert BT.lich_do_lap(_meta(bt=sai)) is None
    assert BT.lich_do_lap(_meta(bt={**G1BT, "ma": "before_after"})) is None
    for b in ("do_lap", "repeated_measures", "longitudinal", "do_lap_lai"):
        assert BT.BI_DANH[b] == "repeated_measures"


def test_hinh_va_khai_da_bien_theo_ma_chuoi():
    assert BT.thiet_ke_hinh(_meta("rct")) == "do_lap"
    assert BT.thiet_ke_hinh(_meta("cohort")) == "do_lap_thuan_tap"
    khai = BT.sap_g4(_meta("rct"), "da_bien")
    assert khai and "không có mô hình đa biến hiệu chỉnh hiệp biến" in khai
    assert BT.sap_g4(_meta("cohort"), "da_bien") is None  # thuần tập CẦN hiệu chỉnh nhiễu ⇒ khuôn EPV/VIF


def test_cau_du_lieu_thieu_tu_neu_du_lieu_thieu_cung_doan():
    """SPIRIT 2025 27c chấm «dữ liệu thiếu» + cách xử lý CÙNG ĐOẠN — tiêu đề «Dữ liệu thiếu.» là đoạn riêng nên câu
    chiến lược phải tự nêu (06/12/2026, trọn vòng: đề cương nộp báo thiếu 27c)."""
    import re

    import tieu_chi_chuan_de_cuong as TC

    chien_luoc, gia_dinh = BT.sap_g4(_meta(), "du_lieu_thieu")
    assert re.search(TC.DU_LIEU_THIEU, chien_luoc, re.I) and re.search(TC.XU_LY_THIEU, chien_luoc, re.I)
    assert "MAR" in gia_dinh


def test_epv_g4_mien_khi_par5_mang_tron_loi_khai():
    khai = BT.sap_g4(_meta("rct"), "da_bien")
    co = f"## §4 Phân tích chính\nMô hình hỗn hợp.\n\n## §5 Mô hình đa biến\n{khai}.\n\n## §6 Dữ liệu thiếu\nMAR.\n"
    khong = "## §4 Phân tích chính\nMô hình hỗn hợp.\n\n## §5 Mô hình đa biến\nBiến độc lập: nhom, tuoi.\n"
    assert G4Q.epv_bien_the_khong_da_bien(_meta("rct"), co)[0] == "PASS"
    assert G4Q.epv_bien_the_khong_da_bien(_meta("rct"), khong)[0] == "REVIEW"
    assert G4Q.epv_bien_the_khong_da_bien(_meta("cohort"), co) is None


# ───────────────────────────── (3) ma trận MT-14 ─────────────────────────────
def test_cap_lan_do_va_cot_do_lap_cua_kich_ban():
    cap, loi = MT.cap_lan_do(_dong())
    assert loi == [] and cap == {"ha_tt_t6": ["ha_tt_t0", "ha_tt_t2", "ha_tt_t4"]}
    assert MT.cot_do_lap(_dong(), "ha_tt_t6") == COT
    assert MT.cot_do_lap(_dong(), "bien_co_bat_loi") == []


def test_cap_lan_do_bat_loi_ghep():
    dong = _dong()
    lech = [dict(r, khai_niem="huyết áp tâm trương") if r["bien"] == "ha_tt_t2" else r for r in dong]
    assert "ghép được 0 kết cục" in " ".join(MT.cap_lan_do(lech)[1])
    trung = dong + [dict(next(r for r in dong if r["bien"] == "ha_tt_t2"))]
    assert "khai hai lần" in " ".join(MT.cap_lan_do(trung)[1])
    tu_ghep = dong + [dict(next(r for r in dong if r["bien"] == "ha_tt_t2"), bien="ha_tt_t6")]
    assert "trùng biến kết cục" in " ".join(MT.cap_lan_do(tu_ghep)[1])


def test_mt14_du_so_cot_theo_lich_g1():
    assert MT._mt14(_dong(), _meta()) == []
    bot = [r for r in _dong() if r["bien"] != "ha_tt_t4"]
    assert "có 3 cột đo" in " ".join(v["noi_dung"] for v in MT._mt14(bot, _meta()))
    khong = [r for r in _dong() if r["vai_tro"] != "lan_do"]
    assert "chưa có dòng vai_tro=lan_do" in " ".join(v["noi_dung"] for v in MT._mt14(khong, _meta()))
    assert MT._mt14(khong, {}) == []  # không khai biến thể đo lặp ⇒ không đòi cột


def test_kiem_do_lap_thuong_nguon(monkeypatch, tmp_path):
    monkeypatch.setattr(MT, "doc_ma_tran", lambda d: (_dong(), []))
    monkeypatch.setattr(MT, "doc_meta", lambda d: _meta())
    assert CS.kiem_do_lap_thuong_nguon(tmp_path, TS_RONG) == []
    assert "lệch ma trận" in " ".join(CS.kiem_do_lap_thuong_nguon(
        tmp_path, {**TS_RONG, "cot_lan_do": ["ha_tt_t2", "ha_tt_t0", "ha_tt_t4", "ha_tt_t6"]}))
    assert "lệch lịch đo G1" in " ".join(CS.kiem_do_lap_thuong_nguon(
        tmp_path, {**TS_RONG, "moc_lan_do": [0, 1, 2, 3]}))
    monkeypatch.setattr(MT, "doc_ma_tran", lambda d: (None, []))
    assert "không đọc được ma trận" in " ".join(CS.kiem_do_lap_thuong_nguon(tmp_path, TS_RONG))
    assert CS.kiem_do_lap_thuong_nguon(tmp_path, {"outcome": "y"}) == []  # dạng dài ⇒ không đối chiếu


# ───────────────────────────── (4) G6 ─────────────────────────────
def _v(kc: str = "ha_tt_t6") -> dict:
    vt = {"lan_do": {"ha_tt_t6": ["ha_tt_t0", "ha_tt_t2", "ha_tt_t4"]}, "ket_cuc": "ha_tt_t6",
          "ket_cuc_kieu": "lien_tuc", "mo_ta": ["lan_do_cuoi", "bien_co_bat_loi"], "hiep_bien": ["tuoi", "gioi"]}
    return {"outcome": kc, "exposure": "nhom", "vai_tro_ma_tran": vt, "covariates": ["tuoi"]}


@pytest.mark.parametrize("ma_chuoi,bang1", [("rct", ["ha_tt_t0", "tuoi", "gioi"]),
                                            ("cohort", ["ha_tt_t0", "lan_do_cuoi", "bien_co_bat_loi", "tuoi",
                                                        "gioi"])])
def test_ap_do_lap_theo_ma_tran_va_lich(tmp_path, ma_chuoi, bang1):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(ma_chuoi)), encoding="utf-8", newline="\n")
    v = _v()
    assert RG6.ap_do_lap(v, tmp_path) is None
    assert (v["cot_lan_do"], v["moc_lan_do"], v["ket_cuc_dai"]) == (COT, [0.0, 2.0, 4.0, 6.0], "ha_tt")
    assert v["covariates"] == [] and v["ket_cuc_kieu"] == "lien_tuc"
    assert v["bien_bang1"] == bang1  # RCT: Bảng 1 là đặc điểm LÚC VÀO — bỏ biến đo sau phân bổ


def test_ap_do_lap_dung_khi_thieu_lan_do_hoac_lech_lich(tmp_path):
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta()), encoding="utf-8", newline="\n")
    assert "MT-14" in RG6.ap_do_lap(_v("bien_khac"), tmp_path)
    sai = json.loads(json.dumps(G1BT))
    sai["co_mau"]["tham_so"]["thoi_diem"] = [0, 3, 6]
    (tmp_path / "study_meta.json").write_text(json.dumps(_meta(bt=sai)), encoding="utf-8", newline="\n")
    assert "không khớp 4 cột đo" in RG6.ap_do_lap(_v(), tmp_path)


def test_ten_ket_cuc_dai():
    assert RG6.ten_ket_cuc_dai(COT) == "ha_tt"
    assert RG6.ten_ket_cuc_dai(["sbp_m0", "sbp_m3"]) == "sbp"
    assert RG6.ten_ket_cuc_dai(["a", "b"]) == "ket_cuc_do_lap"


def test_kiem_dang_rong_do_lap():
    assert P.kiem_dang_rong_do_lap(TS_RONG) == []
    assert P.kiem_dang_rong_do_lap({"outcome": "y"}) == []
    for sai, chu in (({"cot_lan_do": ["a"]}, "≥ 2 tên cột"), ({"cot_lan_do": ["a", "a", "b", "c"]}, "cột trùng"),
                     ({"moc_lan_do": [0, 2, 4]}, "phải bằng nhau"), ({"moc_lan_do": [0, 4, 2, 6]}, "tăng ngặt"),
                     # hai cột cùng một thời điểm (không giảm nhưng không TĂNG NGẶT) cũng bị chặn
                     ({"moc_lan_do": [0, 2, 2, 6]}, "tăng ngặt"),
                     ({"moc_lan_do": [0, 2, True, 6]}, "số hữu hạn"), ({"outcome": "ha_tt_t0"}, "trùng tên")):
        assert chu in " ".join(P.kiem_dang_rong_do_lap({**TS_RONG, **sai})), sai


def test_dai_tu_df_rong_giu_moi_lan_do_va_hang_rong_dao_lai():
    import pandas as pd

    df = pd.DataFrame([
        {"record_id": "A", "nhom": 1, "ha_tt_t0": 150, "ha_tt_t2": 148, "ha_tt_t4": "", "ha_tt_t6": ""},
        {"record_id": "B", "nhom": 0, "ha_tt_t0": 152, "ha_tt_t2": 151, "ha_tt_t4": 149, "ha_tt_t6": 150},
        {"record_id": "C", "nhom": 1, "ha_tt_t0": "", "ha_tt_t2": "", "ha_tt_t4": "", "ha_tt_t6": ""},
        {"record_id": "D", "nhom": "", "ha_tt_t0": 140, "ha_tt_t2": 139, "ha_tt_t4": 138, "ha_tt_t6": 137},
    ])
    hang, bo, tk = P.dai_tu_df_rong(df, TS_RONG)
    assert (len(hang), bo) == (6, 2)  # A: 2 lần đo · B: 4 · C không có lần đo · D thiếu nhóm
    assert tk == {"n_nguoi_rong": 4, "n_nguoi_khong_lan_do": 1, "n_theo_moc": {"0": 2, "2": 2, "4": 1, "6": 1}}
    rong = P.hang_rong_do_lap(TS_RONG, hang)
    assert rong[0] == {"record_id": "A", "nhom": 1, "ha_tt_t0": 150, "ha_tt_t2": 148}
    assert rong[1]["ha_tt_t6"] == 150
    trung = pd.concat([df.iloc[[1]], df.iloc[[1]]])
    with pytest.raises(P.TuChoi, match="trùng"):
        P.dai_tu_df_rong(trung, TS_RONG)


def test_mo_ta_theo_moc_nhan_nhom_thong_nhat():
    hang = [{"y": 10, "t": 0, "g": 1}, {"y": 12, "t": 0, "g": 1.0}, {"y": 5, "t": 0, "g": 0}, {"y": None, "t": 2,
                                                                                               "g": 0}]
    ra = P.mo_ta_theo_moc(hang, "y", "t", "g")
    assert [(r["thoi_diem"], r["nhom"], r["n"]) for r in ra] == [(0.0, "0", 1), (0.0, "1", 2)]
    assert ra[1]["tb"] == 11 and ra[1]["ci_95"][0] < 11 < ra[1]["ci_95"][1]
    assert ra[0]["sd"] is None and ra[0]["ci_95"] is None


def test_n_total_la_so_nguoi_khong_phai_so_lan_do(monkeypatch, tmp_path):
    """Lượt trọn vòng trước in «1373 người được đưa vào phân tích» với 370 người, 1373 lần đo: `n_total` (G7, cổng
    G7-AUTO-03, sơ đồ luồng, chỉ mục G6) phải là SỐ NGƯỜI; số lần đo ghi ở `n_quan_sat`."""
    import cau_noi_spss as S

    rows = _sinh(60, hat=5)
    hang = _dai_tu_rong(rows)
    tep = tmp_path / "khoa.csv"
    tep.write_text("x\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(P, "_g4_da_khoa", lambda s: None)
    monkeypatch.setattr(P, "doc_du_lieu_do_lap_rong", lambda s, ts: (hang, tep, 0, {"n_nguoi_rong": 60,
                                                                                    "n_nguoi_khong_lan_do": 0,
                                                                                    "n_theo_moc": {}}))
    monkeypatch.setattr(P, "thu_muc_de_tai", lambda s: tmp_path)
    monkeypatch.setattr(P, "bang1_dac_thu", lambda *a, **k: None)
    monkeypatch.setattr(S, "tim_du_lieu_khoa", lambda s: (None, {}))
    assert P.chay("ZZ", "G6", "do_lap", dict(TS_RONG), False) == 0
    tom = json.loads((tmp_path / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["n_total"] == 60 and tom["n_quan_sat"] == len(hang) > 60
    assert tom["dac_thu"]["dang_rong"]["cot_lan_do"] == COT


# ───────────────────────────── (5) sơ đồ luồng — hộp ghi_nhan ─────────────────────────────
@pytest.mark.parametrize("tk,hoi_cuu", [("do_lap", False), ("do_lap_thuan_tap", False), ("do_lap_thuan_tap", True)])
def test_khuon_so_do_luong_do_lap_co_hop_ghi_nhan(tk, hoi_cuu):
    hop = VBD.mau_so_do_luong(tk, hoi_cuu)
    for ten in {h["nhanh"] for h in hop if h["nhanh"]} or {""}:
        nhanh = [h for h in hop if h["nhanh"] == ten]
        loai = [h["loai"] for h in nhanh]
        assert "ghi_nhan" in loai, (tk, ten)
        i = loai.index("ghi_nhan")
        assert nhanh[i + 1]["buoc"] == VBD._KHONG_LAN_DO and nhanh[-1]["buoc"] == VBD._DUA_VAO_DO_LAP
    if not hoi_cuu:
        assert any(h["buoc"] == VBD._BO_CUOC_DO_LAP for h in hop)


def _luong(bo_cuoc: str, ly_do: str = "") -> list:
    return [{"buoc": "Phân bổ", "n": "370", "loai": "chinh", "nhanh": "", "ly_do": ""},
            {"buoc": "Được phân bổ", "n": "185", "loai": "chinh", "nhanh": "A", "ly_do": ""},
            {"buoc": "Bỏ cuộc", "n": bo_cuoc, "loai": "ghi_nhan", "nhanh": "A", "ly_do": ly_do},
            {"buoc": "Không có lần đo", "n": "0", "loai": "loai", "nhanh": "A", "ly_do": ""},
            {"buoc": "Đưa vào", "n": "185", "loai": "chinh", "nhanh": "A", "ly_do": ""},
            {"buoc": "Được phân bổ", "n": "185", "loai": "chinh", "nhanh": "B", "ly_do": ""},
            {"buoc": "Đưa vào", "n": "185", "loai": "chinh", "nhanh": "B", "ly_do": ""}]


def test_kiem_so_hoc_luong_ghi_nhan_khong_tru_khoi_luong():
    assert BDB.kiem_so_hoc_luong(_luong("28", "Mất liên lạc: 20; Rút đồng ý: 8"))["loi"] == []
    assert "không vượt số đang theo dõi" in " ".join(BDB.kiem_so_hoc_luong(_luong("200"))["loi"])
    assert "cộng 27 ≠ 28" in " ".join(BDB.kiem_so_hoc_luong(_luong("28", "Mất liên lạc: 20; Rút đồng ý: 7"))["loi"])
    sai = _luong("28")
    sai[2]["loai"] = "rut"
    with pytest.raises(BDB.LoiBieuDo, match="ghi_nhan"):
        BDB.kiem_so_hoc_luong(sai)


def test_bo_cuoc_do_lap_dem_tu_du_lieu_khoa(tmp_path):
    rows = _sinh(200, hat=11)
    (tmp_path / "05_clean_locked").mkdir()
    with open(tmp_path / "05_clean_locked" / "khoa.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "nhom", *COT, "lan_do_cuoi"])
        w.writeheader()
        w.writerows({k: ("" if r.get(k) is None else r.get(k)) for k in w.fieldnames} for r in rows)
        # người KHÔNG có lần đo nào (dòng trống mọi cột đo) không phải «bỏ cuộc giữa chừng» — không được đếm
        w.writerow({"record_id": "rong", "nhom": 1, **{c: "" for c in COT}, "lan_do_cuoi": ""})
    dt = {"phan_tich": [{"vai": "chinh", "tham_so": TS_RONG}]}
    ra = TV.TronVong._bo_cuoc_do_lap(SimpleNamespace(out=tmp_path), dt)
    mong = {g: sum(1 for r in rows if r["ha_tt_t6"] is None and r["nhom"] == g) for g in (0, 1)}
    assert ra == {"0": mong[0], "1": mong[1], "": mong[0] + mong[1]} and ra[""] == round(0.15 * 200)
    assert TV.TronVong._bo_cuoc_do_lap(SimpleNamespace(out=tmp_path), {"phan_tich": []}) == {}


# ───────────────────────────── (6) bộ sinh + GEE ─────────────────────────────
def test_sinh_do_lap_can_bang_bo_cuoc_don_dieu():
    rows = _sinh()
    n = len(rows)
    assert sum(r["nhom"] for r in rows) == n // 2
    bo = [r for r in rows if r["ha_tt_t6"] is None]
    assert len(bo) == round(DL["bo_cuoc"] * n) == 56
    lo, hi = DL["khoang"]
    for r in rows:
        co = [r[c] is not None for c in COT]
        assert co[0] and co == sorted(co, reverse=True), r  # lần đo nền luôn có; thiếu thì thiếu đến cuối
        assert r["lan_do_cuoi"] == DL["moc"][sum(co) - 1]
        assert all(lo <= r[c] <= hi for c in COT if r[c] is not None)


def test_gee_hoi_tu_o_gee_ctol_tren_du_lieu_kich_ban(monkeypatch):
    """GEE_CTOL = 1e-10: 1e-12 không hội tụ trên dữ liệu 370 người của kịch bản (đo 06/12/2026 — 12/12 hạt giống), 1e-10
    hội tụ ở cả 12 (statsmodels dừng ở chuẩn của bước cập nhật; nhiễu số học dấu phẩy động ~1e-11)."""
    hang = _dai_tu_rong(_sinh())
    ts = {"outcome": "ha_tt", "ma_nguoi": "record_id", "thoi_diem": "thang", "nhom": "nhom", "mo_hinh_do_lap": "gee"}
    assert MDL.GEE_CTOL == 1e-10
    kq = P.tinh("do_lap", hang, ts)
    assert kq["n_nguoi"] == 370 and kq["uoc_luong_chinh"] == "nhom_thoi_diem"
    monkeypatch.setattr(MDL, "GEE_CTOL", 1e-12)
    with pytest.raises(Exception):  # noqa: B017 — bộ máy từ chối kết quả không hội tụ (loại lỗi của bộ máy)
        P.tinh("do_lap", hang, ts)


# ───────────────────────────── G7 — khối kết quả đo lặp ─────────────────────────────
def _dai60(thieu=True):
    import test_do_lap_g6_20261206 as T

    return T._dai(thieu), T.TS_NHOM, T.TS_GEE_NP


def test_khoi_do_lap_g7_lmm_va_logit():
    hang, ts, ts_np = _dai60()
    kq = P.tinh("do_lap", hang, ts)
    kq["mo_ta_theo_moc"] = P.mo_ta_theo_moc(hang, ts["outcome"], ts["thoi_diem"], ts["nhom"])
    ra = "\n".join(G7._khoi_dac_thu_g6("do_lap", kq, "G6_analysis_summary.json"))
    assert "60 người, 209 lần đo" in ra and "Thời gian theo dõi" in ra and "| Thời điểm | Nhóm |" in ra
    assert "(log-odds)" not in ra
    np_kq = P.tinh("do_lap", hang, ts_np)
    ra_np = "\n".join(G7._khoi_dac_thu_g6("do_lap", np_kq, "G6_analysis_summary.json"))
    assert "(log-odds)" in ra_np and "không áp dụng (sai số chuẩn vững" in ra_np
