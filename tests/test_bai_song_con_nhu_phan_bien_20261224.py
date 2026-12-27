# -*- coding: utf-8 -*-
"""Bài thuần tập sống còn đọc như phản biện (24/12/2026). Bản nháp cũ ghép «239 biến cố trong 4300 người» (239 là của
3449 người đủ dữ liệu), chỉ có HR mà không có nguy cơ tuyệt đối, hứa kiểm nguy cơ tỷ lệ rồi im lặng, không nói số
biến cố ít hơn kế hoạch, nêu kết cục phụ không phân tích hai lần, gọi một thiết kế bằng hai tên. Không cổng nào báo.
Dữ liệu tính tay và mô phỏng, không PII."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("lifelines")
pytest.importorskip("statsmodels")

import ban_nop_g7 as BN  # noqa: E402
import cau_noi_r as CNR  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_cau_noi_r_mi_20261122 import CAN_R, _khung_main  # noqa: E402
from tests.test_dien_giai_so_trang_thai_20261010 import BAN, _de_tai  # noqa: E402
from tests.test_dien_giai_so_trang_thai_20261010 import STUDY as DE_TAI_DG  # noqa: E402
from tests.test_g7_chong_spin_20261130 import META, STUDY, _ban_thao  # noqa: E402

T20 = [float(i) for i in range(1, 21)]
NHOM = {"0": (T20, [1, 1] + [0] * 18), "1": (T20, [1, 1, 1, 1] + [0] * 10 + [1] + [0] * 5)}


# ───────────────────────────── nguy cơ tuyệt đối tại một mốc ─────────────────────────────
def test_moc_la_luc_moi_nhom_con_du_nguoi():
    """20 người, thời gian 1–20: còn 10 người tới mốc 11. Thang năm (0,1–2,0) giữ một chữ số lẻ; dưới 10 người ⇒ không
    báo; 400 người thì giữ 10% (40 người) chứ không phải 10 người."""
    assert RSA.moc_nguy_co_tich_luy([T20, T20]) == 11
    assert RSA.moc_nguy_co_tich_luy([[x / 10 for x in T20], T20]) == 1.1
    assert RSA.moc_nguy_co_tich_luy([T20, T20[:9]]) is None
    assert RSA.moc_nguy_co_tich_luy([[float(i) for i in range(1, 401)]]) == 361


def test_nguy_co_tinh_tay():
    """Tới mốc 11 chưa ai bị kiểm duyệt trước biến cố: nguy cơ 2/20 và 4/20, hiệu số 0,10, sai số chuẩn √(0,1·0,9/20 +
    0,2·0,8/20). Biến cố ở mốc 15 không được đếm vào mốc 11."""
    nc = RSA.nguy_co_tai_moc(NHOM, "thang")
    g = nc["groups"]
    assert (nc["moc"], g["0"]["nguy_co"], g["1"]["nguy_co"]) == (11, 0.1, 0.2)
    assert [g[k]["n_con_theo_doi"] for k in "01"] == [10, 10] and g["0"]["tong_thoi_gian"] == 210.0
    se = (0.1 * 0.9 / 20 + 0.2 * 0.8 / 20) ** 0.5
    assert nc["hieu"]["uoc_luong"] == 0.1
    assert nc["hieu"]["CI_95"] == pytest.approx([0.1 - 1.959964 * se, 0.1 + 1.959964 * se], abs=1e-5)
    lo, hi = g["1"]["CI_95"]
    assert 0 < lo < 0.2 < hi < 1


def _bang_song_con():
    d = pd.DataFrame({"g": [0] * 20 + [1] * 20, "t": T20 * 2, "e": NHOM["0"][1] + NHOM["1"][1]})
    return RSA.kaplan_meier_summary(d, "t", "e", "g")


def test_bo_may_ghi_vao_tom_tat_va_bang():
    km = _bang_song_con()
    assert km["nguy_co_tich_luy"]["hieu"]["uoc_luong"] == 0.1
    chu = RSA.format_survival_text({"n": 40, "n_events": 7}, km)
    assert "Nguy cơ tích luỹ tới mốc 11" in chu and "Hiệu số nguy cơ: 0.1" in chu and "210.0" in chu


def test_ban_thao_in_nguy_co_va_don_vi():
    van = G7.hien_so_g6("\n".join(G7._khoi_kaplan_meier_g6(_bang_song_con())))
    assert "Nguy cơ tích luỹ tới mốc 11 (đơn vị của `t`) (95% CI)" in van and "Còn theo dõi tại mốc" in van
    assert "| `0` | 20 | 2 | 210" in van and re.search(r"\| 10(?:[.,]0)?%? \(", van)
    assert re.search(r"hiệu số nguy cơ tuyệt đối \(1 so với 0\) là 10(?:[.,]0)? điểm phần trăm "
                     r"\(95% CI [−-]11,9–31,9\)", van)
    nhan = {"t": {"nhan": "Thời gian đến gãy xương hoặc kiểm duyệt (tháng)"}}
    sach = "\n".join(x for d in van.split("\n") for x in [BN._lam_sach_dong(d, nhan, {})] if x is not None)
    assert "tới mốc 11 tháng (95% CI)" in sach and "Tổng thời gian theo dõi (tháng)" in sach
    assert "đơn vị của" not in sach
    dv = "đơn vị của biến Thời gian đến gãy xương hoặc kiểm duyệt (tháng)"
    da_doi = BN._lam_sach_dong(f"| Mốc 32 ({dv.replace('biến ', '')}) | Tổng ({dv}): 57.244,2 |", nhan, {})
    assert da_doi == "| Mốc 32 tháng | Tổng (tháng): 57.244,2 |", "bản thảo thật đã thay tên cột bằng nhãn"
    khong = "Tổng (đơn vị của biến Thời gian theo dõi): 12"
    assert BN._lam_sach_dong(khong, nhan, {}) == khong
    cu = "\n".join(G7._khoi_kaplan_meier_g6({"groups": {"0": {"n": 20, "n_events": 2, "median_survival": None}}}))
    assert "| Nhóm | n | Số biến cố | Trung vị thời gian tới biến cố |" in cu, "tóm tắt G6 cũ giữ bảng cũ"


# ───────────────────────────── phép kiểm nguy cơ tỷ lệ ─────────────────────────────
@pytest.mark.parametrize("p, chu", [(0.42, "chưa thấy bằng chứng giả định bị vi phạm"), (0.01, "giả định bị bác bỏ")])
def test_ket_qua_noi_phep_kiem_nguy_co_ty_le(p, chu):
    sv = {"crude": {"HR": 1.5}, "adjusted": {"HR": 1.4, "schoenfeld": {"p_nhom": p}}}
    van = "\n".join(G7._dong_nguy_co_ty_le_g7(sv, tren_ca_du=True))
    assert chu in van and "mô hình hiệu chỉnh, trên ca đủ dữ liệu" in van
    assert G7._dong_nguy_co_ty_le_g7({**sv, "xu_ly_ph": {"cach": "chia_khoang"}}) == [], "khối xử lý đã tự nói"
    assert G7._dong_nguy_co_ty_le_g7({"crude": {"HR": 1.5}}) == [] and G7._dong_nguy_co_ty_le_g7(None) == []


# ───────────────────────────── cặp số người – số biến cố ─────────────────────────────
def _tom_tat(d: Path) -> dict:
    tt = {"survival": {"n": 3449, "n_events": 239},
          "multiple_imputation": {"model": "cox_mi", "n_total": 4300, "n_events": 300},
          "kaplan_meier": {"groups": {"0": {"n": 2811, "n_events": 173}, "1": {"n": 1489, "n_events": 127}}}}
    d.mkdir(parents=True, exist_ok=True)
    (d / "G6_analysis_summary.json").write_text(json.dumps(tt), encoding="utf-8", newline="\n")
    return tt


@pytest.mark.parametrize("cau, sai", [
    ("với 239 biến cố trong 4300 người", True), ("Trong 4.300 người (239 biến cố; 19,8% thiếu)", True),
    ("Trong 1.489 người bệnh có 173 biến cố", True),
    ("với 300 biến cố trong 4.300 người", False), ("Trong 3449 người (239 biến cố)", False),
    ("4.300 người (1.489 người dùng thuốc, 300 biến cố)", False),
    ("12 biến cố bất lợi trong 4300 người", False), ("với 50 biến cố trong 900 người", False)])
def test_cap_so_nguoi_so_bien_co(tmp_path, cau, sai):
    _tom_tat(tmp_path)
    ra = DG.cap_nguoi_bien_co_sai(cau, DG.cap_nguoi_bien_co(tmp_path))
    assert bool(ra) is sai, ra


def test_khong_phai_song_con_thi_khong_so(tmp_path):
    (tmp_path / "G6_analysis_summary.json").write_text('{"n_total": 4300}', encoding="utf-8", newline="\n")
    (tmp_path / "G6_X_analysis_summary.json").write_text("{hỏng", encoding="utf-8", newline="\n")
    assert DG.cap_nguoi_bien_co(tmp_path) == {}
    assert DG.cap_nguoi_bien_co_sai("239 biến cố trong 4300 người", {}) == []


def test_cong_g7_chan_cap_so_sai(tmp_path):
    _tom_tat(tmp_path)
    kl = "HR 1,30 với {} biến cố trong 4300 người; kiểm soát huyết áp không khác biệt có ý nghĩa."
    sai = G7Q.cham_chong_spin(_ban_thao(ket_luan=kl.format(239)), tmp_path, STUDY, META, "cohort")
    dung = G7Q.cham_chong_spin(_ban_thao(ket_luan=kl.format(300)), tmp_path, STUDY, META, "cohort")
    assert sai["status"] == "BLOCK" and "cặp số sai" in sai["evidence"], sai
    assert "cặp số sai" not in dung["evidence"], dung


def test_ban_dien_giai_chan_cap_so_sai(tmp_path):
    muc3 = "## 3. Đối chiếu y văn"
    out = _de_tai(tmp_path, BAN.replace(muc3, f"Có 239 biến cố trong 4300 người.\n\n{muc3}", 1))
    truoc = [x for x in DG.kiem(DE_TAI_DG, out, "cohort") if "cặp số" in x]
    _tom_tat(out)
    sau = [x for x in DG.kiem(DE_TAI_DG, out, "cohort") if "cặp số" in x]
    assert truoc == [] and len(sau) == 1 and "300 biến cố theo tệp G6" in sau[0], (truoc, sau)


# ───────────────────────────── số biến cố so với kế hoạch ─────────────────────────────
CT = "Schoenfeld log-rank, hai nhóm bằng nhau: d = 4(zα/2+zβ)²/ln(HR)² = 387 biến cố → N=3870"


def test_noi_so_bien_co_it_hon_ke_hoach(tmp_path):
    tt = _tom_tat(tmp_path)
    assert G7.so_bien_co_g6(tt) == 300, "phân tích chính sau gán đa trị là cả mẫu"
    van = G7._dong_co_mau_ke_hoach(4300, "cohort", bien_co=G7._bien_co_so_ke_hoach_g7(CT, tt))
    assert "300 biến cố, ít hơn 387 biến cố" in van and "lực thống kê thấp hơn dự kiến" in van
    del tt["multiple_imputation"]
    assert G7.so_bien_co_g6(tt) == 239
    tt["survival"]["n_events"] = 400
    assert "đạt số biến cố" in G7._bien_co_so_ke_hoach_g7(CT, tt)
    ct = {"loai_dac_thu": "canh_tranh", "dac_thu": {"dem": {"tong": {"quan_tam": 88, "canh_tranh": 40}}}}
    assert G7.so_bien_co_g6(ct) == 88
    assert "đạt số biến cố phép tính cỡ mẫu cần (60)" in G7._bien_co_so_ke_hoach_g7(
        "5407 người (khoảng 60 biến cố quan tâm)", ct)
    ca = {"loai_dac_thu": "ca_thuan_tap", "dac_thu": {"dem": {"tong": {"ca": 1091}}}}
    assert "1091 biến cố, ít hơn 1120 biến cố" in G7._bien_co_so_ke_hoach_g7("(dự kiến 1.120 ca trong thuần tập)", ca)
    assert G7._bien_co_so_ke_hoach_g7("công thức so sánh hai tỷ lệ", tt) == "" and G7.so_bien_co_g6(None) is None


# ───────────────────────────── kết cục phụ, tên thiết kế, tên biến máy ─────────────────────────────
def test_ket_cuc_phu_khong_phan_tich_khong_lap_khi_con_o_cho():
    """Từ điển CRF chưa có kết cục phụ ⇒ khối là ô chờ; ô được điền sau nên bộ lọc không bỏ được tên đã có câu lý do."""
    sap = {"phu_khong_phan_tich": [("Gãy cổ xương đùi", "Bộ biến không ghi vị trí gãy")]}
    o = "[CẦN — liệt kê từ SAP §2]"

    def van(phu: list) -> str:
        return "\n".join(G7.khung_theo_thiet_ke_g7("cohort", phu, sap)["muc_ket_cuc"]("(SAP §2)", "chính", o))

    mot = van(["Gãy cổ xương đùi"])
    assert mot.count("Gãy cổ xương đùi") == 1 and "Kết cục phụ (SAP §2)" not in mot and o not in mot
    hai = van(["Gãy cổ xương đùi", "Nhập viện"])
    assert "- Nhập viện" in hai and hai.count("Gãy cổ xương đùi") == 1 and o not in hai


def test_mot_ten_cho_mot_thiet_ke():
    tl = f"\n{BN.TIEU_DE_TLTK}\n1. Nghiên cứu đoàn hệ Framingham.\n"
    van = "# Thuốc và gãy xương: nghiên cứu thuần tập\n\nĐây là nghiên cứu đoàn hệ. Đoàn hệ hồi cứu.\n" + tl
    ra = BN._mot_ten_thiet_ke(van)
    assert "nghiên cứu thuần tập. Thuần tập hồi cứu." in ra and "Nghiên cứu đoàn hệ Framingham" in ra
    assert "nghiên cứu đoàn hệ." in BN._mot_ten_thiet_ke("# Bài: nghiên cứu đoàn hệ\n\nĐây là nghiên cứu thuần tập.\n")
    for giu in ("# Thuốc và gãy xương\n\nnghiên cứu đoàn hệ, thuần tập\n", "# Thuần tập và đoàn hệ\n\nđoàn hệ\n"):
        assert BN._mot_ten_thiet_ke(giu) == giu


def test_dong_gan_da_tri_khong_con_ten_bien_may():
    tt = {"dac_ta_phan_tich": {"covariates": ["tuoi", "corticoid"]}}
    dong = G7._dong_mi_cox_g7(tt, {"model": "cox_mi", "n_events": 300})[0]
    nhan = {"tuoi": {"nhan": "Tuổi"}, "corticoid": {"nhan": "Dùng corticoid toàn thân"}}
    sach = BN._lam_sach_dong(dong, nhan, {})
    assert "hiệp biến tuổi, dùng corticoid toàn thân; 300 biến cố" in sach, sach


# ───────────────────────────── đối chiếu với R ─────────────────────────────
def test_lech_moc_hay_lech_nguy_co_thi_bao_lech():
    nc = RSA.nguy_co_tai_moc(NHOM, "t")
    r = {"moc": 11, "tai_moc": [{"gia_tri": g, "nguy_co": x["nguy_co"], "duoi": x["CI_95"][0], "tren": x["CI_95"][1],
                                 "con": x["n_con_theo_doi"], "tong": x["tong_thoi_gian"]}
                                for g, x in nc["groups"].items()],
         "hieu": {"uoc": 0.1, "duoi": nc["hieu"]["CI_95"][0], "tren": nc["hieu"]["CI_95"][1]}}
    dung = CNR._nguy_co_tich_luy(nc, r)
    assert len(dung) == 5 and all(x["trang_thai"] == "khop" for x in dung), dung
    assert [x["trang_thai"] for x in CNR._nguy_co_tich_luy(nc, {**r, "moc": 12})] == ["lech"]
    r["tai_moc"][1]["nguy_co"] = 0.21
    assert [x["trang_thai"] for x in CNR._nguy_co_tich_luy(nc, r)].count("lech") == 1
    assert CNR._nguy_co_tich_luy(None, r) == []


@CAN_R
def test_khop_r_that(tmp_path, monkeypatch):
    r = np.random.default_rng(11)
    n = 600
    g = r.integers(0, 2, n)
    den, kiem = r.exponential(20 / (1 + 0.6 * g)), r.uniform(1, 36, n)
    d = pd.DataFrame({"record_id": [f"R{i:04d}" for i in range(n)], "t": np.ceil(np.minimum(den, kiem) * 2) / 2,
                      "e": (den <= kiem).astype(int), "g": g})
    tu_dien = [["Variable / Field Name", "Field Type", "Field Label", "Identifier?"]] + [
        [c, "text", c, ""] for c in d.columns]
    _dd, dc = _khung_main(tmp_path, monkeypatch, "SONG-CON-R", d, tu_dien,
                          ["--time", "t", "--event", "e", "--group", "g"])
    dong = [x for x in dc["dong"] if re.search("nguy cơ tích luỹ|Tổng thời gian|Hiệu số nguy cơ", x["muc"])]
    assert len(dong) == 5 and all(x["trang_thai"] == "khop" for x in dong), dong
