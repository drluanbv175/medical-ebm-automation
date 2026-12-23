# -*- coding: utf-8 -*-
"""Cách tính SAP định trước ở khâu G6 (23/12/2026): trùng thời điểm Breslow, một mô hình Cox chung cho biến nhóm từ ba
mức, và phân tích gộp Mantel–Haenszel kiểu RevMan.

Vì sao: đối chứng dữ liệu công khai thật cho thấy bộ máy thiếu hai cách tính bài báo hay dùng — bài PROSPECT (Cox chung
ba nhánh, Breslow) và bài polyphenol (RevMan, I² in 68% so với 54% của hệ). Lựa chọn do SAP §4 khai trước: hợp đồng SAP
đọc một lần, đặc tả G6 và G6-AUTO-09 đối chiếu HAI CHIỀU nên không đổi được sau khi thấy kết quả; không khai ⇒ bộ máy
chạy đúng như cũ (Efron · nghịch đảo phương sai).

Số tham chiếu: R 4.6.2, survival 3.8.12, metafor 5.0.1, meta 8.5.0; SPSS 31 (tests/fixtures/spss_oxml/cox_chung là đầu
ra OXML THẬT trên dữ liệu giả 360 hồ sơ, seed 11). Không cần R/SPSS lúc chạy test. Cần bác sĩ kiểm chứng.

Tệp này giữ phần đi qua `run_stats_analysis`. Các phần khác tách riêng cho nhanh: gộp, bộ máy Cox, R, SPSS ở
`test_cach_tinh_sap_gop_20261223.py`; đọc SAP và đối chiếu ở `test_cach_tinh_sap_doc_20261223.py`; hình ở
`test_cach_tinh_sap_hinh_20261223.py`; dòng lệnh ở `test_cach_tinh_sap_g6_cli_20261223.py`.
"""
from __future__ import annotations

import math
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

import chay_sap_g6 as CS  # noqa: E402
import cox_cach_tinh as CT  # noqa: E402
import cox_vi_pham_ph as CPH  # noqa: E402
import doi_chung_da_thiet_ke as DC  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_cach_tinh_sap_gop_20261223 import R_COX, _bang, _hang, _mh  # noqa: E402

FX = ROOT / "tests" / "fixtures"
KHONG = {"trung_thoi_diem": None, "cox_nhieu_nhanh": None, "cach_gop": None}
COX = {"time": "t", "event": "e", "group": "g"}
GOP = {"loai_dac_thu": "gop", "nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1",
       "su_kien_chung": "c", "n_chung": "n0"}


# ───────────────────────────────── bộ máy Cox ─────────────────────────────────
@pytest.fixture(scope="module")
def bang() -> pd.DataFrame:
    return _bang()


#: R trên hai nhóm đầu: coxph(Surv(t, e) ~ g + x, ties = "breslow")
R_HAI_NHOM = (0.710043157507, 0.291519258369)


def _hr(b: float, se: float) -> tuple:
    z = 1.959963984540054
    return round(math.exp(b), 3), [round(math.exp(b - z * se), 3), round(math.exp(b + z * se), 3)]


def test_survival_model_breslow_hai_nhom_va_cox_chung(bang):
    hai = bang[bang.g < 2]
    a = RSA.survival_model(hai, "t", "e", "g", ["x"], trung_thoi_diem="breslow")
    assert (a["adjusted"]["HR"], a["adjusted"]["CI_95"]) == _hr(*R_HAI_NHOM) and a["trung_thoi_diem"] == "breslow"
    sv = RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")
    r = R_COX["breslow"]
    cap = {(c["nhom"], c["chuan"]): (c["HR"], c["CI_95"]) for c in sv["adjusted"]["cap"]}
    assert cap == {("1", "0"): _hr(r["beta"][0], r["se"][0]), ("2", "0"): _hr(r["beta"][1], r["se"][1]),
                   ("2", "1"): _hr(*r["2so1"])}
    assert "HR" not in sv["adjusted"] and sv["adjusted"]["wald_chung"] == {"chi2": 9.093, "bac_tu_do": 2, "p": 0.0106}
    # Efron tự viết (mô hình chung) trùng lifelines khi chỉ có hai nhóm — cùng phép tính với đường mặc định
    md, X = RSA.survival_model(hai, "t", "e", "g", ["x"]), hai[["g", "x"]].to_numpy(float)
    k = CT.khop(hai.t, hai.e, X, "efron")
    assert (md["adjusted"]["HR"], md["adjusted"]["CI_95"]) == _hr(k["beta"][0], math.sqrt(k["V"][0, 0]))


def test_mac_dinh_khong_doi_va_bang_in_cach_tinh(bang):
    hai = bang[bang.g < 2]
    md = RSA.survival_model(hai, "t", "e", "g", ["x"])
    assert md == RSA.survival_model(hai, "t", "e", "g", ["x"], trung_thoi_diem="efron", cox_nhieu_nhanh=None)
    assert md["crude"]["HR"] == 2.177 and not {"cach_tinh", "trung_thoi_diem", "cox_nhieu_nhanh"} & set(md)
    assert "Cách tính: Cox, trùng thời điểm theo Efron (mặc định của bộ máy)" in RSA.format_survival_text(md)
    br = RSA.format_survival_text(RSA.survival_model(hai, "t", "e", "g", [], trung_thoi_diem="breslow"))
    assert "Cách tính: Cox, trùng thời điểm theo Breslow (SAP định trước)" in br
    ch = RSA.format_survival_text(RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow",
                                                     cox_nhieu_nhanh="chung"))
    assert "một mô hình Cox chung cho mọi nhóm" in ch and "Nhóm 2 so với nhóm 1: HR = 1.089 (95%CI 0.647–1.833)" in ch


def test_cox_chung_can_ba_muc_va_vi_pham_ph_khong_im_lang(bang, monkeypatch):
    sv = RSA.survival_model(bang[bang.g < 2], "t", "e", "g", [], cox_nhieu_nhanh="chung")
    assert "chỉ có 2 mức" in sv["error"] and "crude" not in sv
    with pytest.raises(ValueError, match="không hợp lệ"):
        RSA.survival_model(bang, "t", "e", "g", [], trung_thoi_diem="exact")
    # Schoenfeld đỏ ở mô hình chung: bộ máy nói rõ chưa xử lý được, không trả khối rỗng
    monkeypatch.setattr(CT, "kiem_schoenfeld", lambda k, cot: {"chi2": 12.0, "p": 0.002, "bac_tu_do": len(cot)})
    xl = RSA.survival_model(bang, "t", "e", "g", [], True, None, "breslow", "chung")["xu_ly_ph"]
    assert "chưa có cách xử lý vi phạm nguy cơ tỷ lệ cho biến nhóm từ ba mức" in xl["error"]


def test_cox_theo_thoi_gian_dung_cung_cach_trung_thoi_diem(bang, monkeypatch):
    hai = bang[bang.g < 2]
    goi = []
    goc = CPH.cox_he_so_theo_thoi_gian
    monkeypatch.setattr(CPH, "cox_he_so_theo_thoi_gian",
                        lambda *a, **k: goi.append(k["trung_thoi_diem"]) or goc(*a, **k))
    monkeypatch.setattr(CT, "kiem_schoenfeld", lambda k, cot: {"chi2": 9.0, "p": 0.003, "bac_tu_do": len(cot)})
    xl = RSA.survival_model(hai, "t", "e", "g", [], True, None, "breslow")["xu_ly_ph"]
    assert goi == ["breslow"] and "error" not in xl["tt"]
    # R: coxph(Surv(t, e) ~ g + x + tt(g), tt = function(x, t, ...) x * log(t), ties = …)
    for cach, g, gam in (("breslow", (1.61754, 1.211144), (-0.373985, 0.480029)),
                         ("efron", (1.527124, 1.203035), (-0.324241, 0.47822))):
        k = goc(hai.t, hai.e, hai[["g", "x"]].to_numpy(float), ["g", "x"], gcot=0, trung_thoi_diem=cach)
        assert (k["he_so"]["g"]["he_so"], k["he_so"]["g"]["se"]) == pytest.approx(g, abs=2e-6), cach
        assert (k["tuong_tac_log_t"]["he_so"], k["tuong_tac_log_t"]["se"]) == pytest.approx(gam, abs=2e-6), cach
        assert cach.capitalize() in k["phuong_phap"]


def test_prospect_ra_dung_chin_so_cua_bai():
    """Bài PROSPECT (đối chứng công khai): một mô hình Cox chung Breslow cho ba nhánh ra đúng 9 số HR in ở Bảng 2 — nay
    bằng CHÍNH bộ máy G6, không phải phép chứng minh riêng."""
    df = pd.read_csv(FX / "doi_chung_cong_khai" / "rct_prospect.csv")
    sv = RSA.survival_model(df, "theo_doi_ngay", "khoi_tri_lao", "nhanh", [], trung_thoi_diem="breslow",
                            cox_nhieu_nhanh="chung")
    cap = {(int(c["nhom"]), int(c["chuan"])): c for c in sv["crude"]["cap"]}
    uoc = {u["ma"]: u for u in DC.dang_ky()["rct_prospect"]["uoc_luong"]}
    da_so = 0
    for ten, khoa in DC.PROSPECT_CAP.items():
        assert not DC._phan_lech(uoc[f"hr_{ten}"], {"gia_tri": cap[khoa]["HR"], "ktc": cap[khoa]["CI_95"]}), ten
        da_so += 3
    assert da_so == 9


def test_script_tai_lap_r_mang_ties():
    vb = RSA._generate_r_script_survival("Z", "G6", "t", "e", "g", ["x"], "breslow", "chung")
    assert vb.count('ties = "breslow"') == 3 and "factor(g)" in vb and "relevel(" in vb
    assert "ties" not in RSA._generate_r_script_survival("Z", "G6", "t", "e", "g", ["x"])


# ───────────────────────────────── cổng G6, chỉ mục, bản thảo, hình, gói ký ─────────────────────────────────
@pytest.fixture(scope="module")
def sv_chung(bang) -> dict:
    return RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")


def test_chi_muc_in_tung_cap_va_p_chung(sv_chung):
    u = CS._tom_tat_uoc_luong({"survival": sv_chung})
    assert u["hr_cap"]["mo_hinh"] == "hiệu chỉnh" and len(u["hr_cap"]["cap"]) == 3
    s = CS.dinh_dang_uoc_luong(u)
    assert "nhóm 2 so với 1 1,09 (KTC 95% 0,65–1,83)" in s and "kiểm định chung p = 0,011" in s
    assert "trùng thời điểm theo Breslow" in s
    assert CS.p_chinh(u) == sv_chung["adjusted"]["wald_chung"]["p"] == 0.0106
    g = CS._tom_tat_uoc_luong({"loai_dac_thu": "gop", "dac_thu": _mh(_hang())})
    assert "Mantel–Haenszel kiểu RevMan" in CS.dinh_dang_uoc_luong(g)


def test_ban_thao_g7_in_cap_va_cach_tinh(sv_chung):
    s3 = "\n".join(G7._khoi_uoc_luong_g6({"survival": sv_chung}, "G6_analysis_summary.json"))
    assert "HR nhóm 2 so với nhóm 1 = 1.089 (95% CI" in s3 and "kiểm định chung mọi nhóm (Wald) χ² = 9.093" in s3
    assert "Cách tính (SAP định trước): một mô hình Cox chung" in s3 and "[CẦN THỐNG KÊ VIÊN — G6 báo lỗi" not in s3
    gop = "\n".join(G7._khoi_dac_thu_g6("gop", _mh(_hang()), "G6_analysis_summary.json"))
    assert "Cách tính (SAP định trước): Mantel–Haenszel" in gop
