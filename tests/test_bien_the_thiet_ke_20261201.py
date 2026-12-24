# -*- coding: utf-8 -*-
"""Biến thể thiết kế ngoài 8 mã chuỗi (01/12/2026) — `tools/bien_the_thiet_ke.py`.

Khoảng trống đo được: bác sĩ ghim stepped-wedge/ITS/tổng quan phạm vi/NMA/MR… ⇒ G1-AUTO-02c CHẶN, không có đường
nào chạy tiếp. Nay: ghim mã chuỗi + khai gate_params.G1.bien_the_thiet_ke ⇒ G1-AUTO-02f kiểm khối, SAP §18 khoá yếu tố
riêng, G4-AUTO-16 kiểm §18. Không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bien_the_thiet_ke as BT  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import hoi_dong_cong as HD  # noqa: E402
import nguyen_tac_cong as N  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import skill_standards as S  # noqa: E402

NOI_DUNG = "Nội dung thật do chủ nhiệm chốt khi thiết kế, có căn cứ và nguồn rõ ràng"


def _khoi(ma: str) -> dict:
    """Khối ĐỦ cho một biến thể — dựng từ chính sổ (mỗi mục một câu thật)."""
    bt = BT.BIEN_THE[ma]
    k = {"ma": ma, "ly_do": NOI_DUNG}
    k.update({khoa: f"{nhan}: {NOI_DUNG}" for khoa, nhan in bt["muc"]})
    if bt.get("so_diem"):
        k.update({"so_diem_truoc": 12, "so_diem_sau": 12})
    if "so_do_thiet_ke" in {khoa for khoa, _nhan in bt["muc"]}:  # 24/12/2026: sơ đồ thiết kế vẽ từ mốc khai ở G1
        k[BT.KHOA_MOC_SO_DO] = {"don_vi": "tháng", "moc_0": "ngày cấp thuốc đầu tiên",
                                "cua_so": [{"nhan": "Khoảng rửa thuốc", "tu": -12, "den": 0},
                                           {"nhan": "Theo dõi kết cục", "tu": 0, "den": 36}]}
    if bt["co_mau"] == "rieng":
        k["co_mau"] = {"phuong_phap": "phương pháp riêng của thiết kế", "nguon": "PMID 16829207; ICC từ nghiên cứu "
                       "thử", "ket_qua": "12 cụm × 4 bước, lực 82%"}
        # 01/12/2026: biến thể có bộ tính của hệ ⇒ khai tham số; kết quả khai = đúng số bộ tính ra (fixture hợp lệ).
        if ma in THAM_SO_HOP_LE:
            k["co_mau"].update(THAM_SO_HOP_LE[ma])
    return k


THAM_SO_HOP_LE = {
    "stepped_wedge": {"tham_so": {"so_buoc": 4, "n_moi_cum_ky": 20, "icc": 0.05, "sd": 10, "hieu_ung": 4},
                      "ket_qua": "8 cụm × 4 bước (5 giai đoạn), 800 người; lực 91,7%"},
    "single_arm": {"tham_so": {"p0": 0.10, "p1": 0.30}, "ket_qua": "Simon tối ưu 1/10 → 5/29"},
    "mendelian_randomization": {"tham_so": {"r2_xz": 0.02, "beta_yx": 0.1},
                                "ket_qua": "38852 người; lực 80,0% (Brion 2013)"},
    # 04/12/2026 — bắt chéo 2×2 (Julious 2004): σw = 8, Δ = 4 ⇒ 66 người, lực 80,8 %
    "crossover": {"tham_so": {"sd_trong": 8, "hieu_ung": 4},
                  "ket_qua": "66 người (33 mỗi trình tự AB/BA); lực 80,8% (Julious 2004)"},
    # 04/12/2026 — chuỗi thời gian ngắt quãng (Turner 2021): số điểm LẤY TỪ so_diem_truoc/so_diem_sau = 12/12 của khối;
    # thay đổi mức 3,5σ, ρ = 0,2 ⇒ lực bảo thủ 86,8 % (2000 chuỗi mô phỏng, hạt cố định)
    "interrupted_time_series": {"tham_so": {"sd": 1, "rho": 0.2, "hieu_ung": 3.5, "he_so": "muc"},
                                "ket_qua": "12 điểm trước + 12 điểm sau can thiệp; lực 86,8% (Turner 2021)"},
    # 05/12/2026 — trước–sau ghép cặp, t ghép cặp (Dupont & Plummer 1990): Δ = 5, σ = 12, ρ = 0,5 ⇒ σ_d = 12 ⇒ 48 người
    "before_after": {"tham_so": {"hieu_ung": 5, "sd": 12, "tuong_quan": 0.5},
                     "ket_qua": "48 người, mỗi người đo hai lần; lực 80,7% (t ghép cặp)"},
    # 06/12/2026 — đo lặp hai nhóm, hiệu độ dốc (Heo & Leon 2010): σ = 20, ρ = 0,5, δ = 1, lịch 0/2/4/6 (S_tt = 20) ⇒
    # n_g = 2·(1,96 + 0,8416)²·0,5·400/(20·1) = 156,98 ⇒ 157 mỗi nhóm, 314 người, lực 80,0 %
    "repeated_measures": {"tham_so": {"sd": 20, "tuong_quan": 0.5, "hieu_ung": 1, "thoi_diem": [0, 2, 4, 6]},
                          "ket_qua": "314 người (157 mỗi nhóm), mỗi người đo 4 lần; lực 80,0% (Heo & Leon 2010)"},
    # 06/12/2026 — nguy cơ cạnh tranh, Fine–Gray (Latouche 2004): SHR 1,33, ψ = 0,085, p = 0,34 ⇒ N = (1,96 + 0,8416)² /
    # (ln²1,33 · 0,085 · 0,34 · 0,66) = 7,8489 / 0,0015512 = 5059,8 ⇒ 5060 người (431 biến cố quan tâm), lực 80,0 %
    "competing_risks": {"tham_so": {"shr": 1.33, "psi": 0.085, "ty_le_nhom": 0.34},
                        "ket_qua": "5.060 người (khoảng 431 biến cố quan tâm); lực 80,0% (Latouche 2004)"},
    # 06/12/2026 — điểm xu hướng IPTW (Austin 2021): p0 0,08, p1 0,1064, π 0,3, c 0,70, ATE ⇒ N_RCT 4434 × VIF 1,275 ⇒
    # 5653 người, lực 80,0 % theo cỡ mẫu hiệu dụng
    "propensity_weighting": {"tham_so": {"ket_cuc": "nhi_phan", "p0": 0.08, "p1": 0.1064, "ty_le_dieu_tri": 0.3,
                                         "c_statistic": 0.70, "trong_so": "ATE"},
                             "ket_qua": "5653 người (khoảng 1696 người điều trị); lực 80,0% (Austin 2021)"},
    # 06/12/2026 — kết cục đếm, nhị thức âm (Zhu & Lakkis 2014, phương pháp 3): r0 0,10/ngày, IRR 0,80, k 1,0, μt 170
    # ngày ⇒ n₀ = (1,96·√V₀ + 0,8416·√V₁)² / ln²0,8 = 335,9 ⇒ 336 mỗi nhóm, 672 người, lực 80,0 %
    "count_outcome": {"tham_so": {"r0": 0.10, "irr": 0.80, "k": 1.0, "mu_t": 170},
                      "ket_qua": "672 người phân tích được (336 mỗi nhóm); lực 80,0% (Zhu & Lakkis 2014)"},
    # 06/12/2026 — đồng thuận hai phương pháp đo, Bland–Altman có ngưỡng định trước (quy tắc Lu 2016, lực chính xác,
    # KTC giới hạn √(3s²/n)): Δ 10, σ 3,8, μ 1 ⇒ 148 người (lực 80,2 %; 147 người chỉ 79,97 %)
    "method_agreement": {"tham_so": {"nguong_lam_sang": 10, "sd_hieu": 3.8, "chech": 1.0},
                         "ket_qua": "148 người phân tích được, mỗi người đo bằng cả hai phương pháp; lực 80,2% (Lu "
                                    "2016)"},
    # 08/12/2026 (việc 3) — chuỗi ca, cỡ mẫu theo độ chính xác (Rothman & Greenland 2018): p 0,3 · d 0,1 ⇒ 78 ca
    "case_series": {"tham_so": {"ty_le_ky_vong": 0.3, "nua_do_rong": 0.1},
                    "ket_qua": "78 ca liên tiếp; nửa độ rộng KTC 95% Wilson ±9,97% (Rothman & Greenland 2018)"},
    # 11/12/2026 (YC-06) — loạt N-of-1 (Jiang 2025 + Senn 2019): σ 8, ψ 4, k 3, Δ 4 ⇒ Var = 16 + 128/3 ⇒ 31 người,
    # lực 80,3 % (khớp statsmodels TTestPower)
    "n_of_1": {"tham_so": {"sd_trong": 8, "sd_tuong_tac": 4, "so_chu_ky": 3, "hieu_ung": 4},
               "ket_qua": "31 người, mỗi người 3 chu kỳ; lực 80,3% (Jiang 2025; Senn 2019)"},
    # 15/12/2026 — thử nghiệm ngẫu nhiên thí điểm/khả thi, cỡ mẫu theo khoảng tin cậy (Cocks & Torgerson 2013,
    # PMID 23195919): tỷ lệ khả thi 0,8 · nửa độ rộng 0,1 ⇒ 60 người (30 mỗi nhóm), ±9,98%
    "pilot_feasibility": {"tham_so": {"ty_le_ky_vong": 0.8, "nua_do_rong": 0.1},
                          "ket_qua": "60 người ngẫu nhiên hoá (30 mỗi nhóm); nửa độ rộng KTC 95% Wilson ±9,98%"},
}
#: 16/12/2026 — cải tiến chất lượng kế thừa bộ máy ITS (`bien_the_thiet_ke.bo_may`) ⇒ cùng tham số, cùng số bộ tính ra
THAM_SO_HOP_LE["quality_improvement"] = THAM_SO_HOP_LE["interrupted_time_series"]
#: 16/12/2026 — nghiên cứu triển khai (StaRI 2017) cũng kế thừa bộ máy ITS
THAM_SO_HOP_LE["implementation"] = THAM_SO_HOP_LE["interrupted_time_series"]
#: 16/12/2026 — báo cáo ca (CARE 2013): một người bệnh, lịch mốc theo dõi định trước
THAM_SO_HOP_LE["case_report"] = {"tham_so": {"n": 1, "thoi_diem": [0, 14, 90, 180]},
                                 "ket_qua": "1 người bệnh, 4 mốc theo dõi định trước"}
#: 16/12/2026 — đồng thuận Delphi (ACCORD 2024): 23 người phản hồi vòng cuối (Akins 2005), 3 vòng, phản hồi vòng 1
#: 80 %, giữ lại 90 % mỗi vòng ⇒ mời 36 chuyên gia (khớp bộ tính `co_mau_bien_the._tinh_delphi`)
THAM_SO_HOP_LE["consensus_delphi"] = {
    "tham_so": {"n_toi_thieu": 23, "so_vong": 3, "p_phan_hoi": 0.8, "ty_le_giu": 0.9, "nguong_dong_thuan": 0.75},
    "ket_qua": "36 chuyên gia được mời; 23 người phản hồi ở vòng cuối là mức tối thiểu"}
#: 16/12/2026 — mô phỏng thử nghiệm đích (TARGET 2025) kế thừa bộ máy IPTW ⇒ cùng tham số, cùng số bộ tính ra
THAM_SO_HOP_LE["target_trial_emulation"] = THAM_SO_HOP_LE["propensity_weighting"]
#: 17/12/2026 — dược dịch tễ học (RECORD-PE 2018) kế thừa bộ máy IPTW ⇒ cùng tham số, cùng số bộ tính ra
THAM_SO_HOP_LE["pharmacoepi_rwd"] = THAM_SO_HOP_LE["propensity_weighting"]
#: 17/12/2026 — ca–thuần tập (Hu 2014, PMID 24889145): thuần tập 14.000 người, p_D 0,08, γ 0,3, HR 1,33, lực 80 % ⇒
#: 1827 người đo phơi nhiễm (tiểu thuần tập 768 + khoảng 1059 ca ngoài), khớp `co_mau_bien_the._tinh_ca_thuan_tap`
THAM_SO_HOP_LE["case_cohort"] = {
    "tham_so": {"n_thuan_tap": 14000, "p_d": 0.08, "ty_le_nhom": 0.3, "hr": 1.33, "n": 1827, "alpha": 0.05,
                "luc": 0.8},
    "ket_qua": "1827 người đo phơi nhiễm — tiểu thuần tập 768 người cùng khoảng 1059 ca ngoài tiểu thuần tập"}
#: 17/12/2026 — chuỗi ca tự đối chứng (Farrington 1995, PMID 7766778): IRR 1,84, cửa sổ nguy cơ 30 ngày trong giai đoạn
#: quan sát 365 ngày, lực 80 % ⇒ 188 ca có phơi nhiễm, khớp `co_mau_bien_the._tinh_sccs`
THAM_SO_HOP_LE["self_controlled_case_series"] = {
    "tham_so": {"irr": 1.84, "cua_so": 30, "quan_sat": 365, "n": 188, "alpha": 0.05, "luc": 0.8},
    "ket_qua": "188 ca có bắt đầu đợt NSAID trong giai đoạn quan sát, khoảng 27 biến cố trong cửa sổ nguy cơ"}
#: 17/12/2026 — nghiên cứu sinh thái (Lyles 2007, PMID 16817148; Hsieh 1998, PMID 9699234): tỷ số tỷ suất 1,031 mỗi 10
#: điểm %, độ lệch chuẩn phơi nhiễm 12, 60 ca kỳ vọng mỗi khu vực, α quá phân tán 0,02, R² hiệp biến 0,25, lực 80 % ⇒
#: 290 khu vực (tối thiểu 287), khớp `co_mau_bien_the._tinh_sinh_thai`
THAM_SO_HOP_LE["ecological"] = {
    "tham_so": {"rr": 1.031, "delta": 10, "sd_x": 12, "ky_vong": 60, "qua_phan_tan": 0.02, "r2_hiep_bien": 0.25,
                "n": 290, "alpha": 0.05, "luc": 0.8},
    "ket_qua": "290 khu vực có đủ số liệu; lực 80,5%"}
#: 17/12/2026 — liên quan di truyền (Slager & Schaid 2001, PMID 11588398): tỷ số chênh 1,74 cho mỗi bản sao alen thứ
#: yếu, tần số alen thứ yếu 0,068 ở nhóm chứng, 2 chứng mỗi ca, cân bằng Hardy–Weinberg (F = 0), lực 90 % ⇒ 320 ca và
#: 640 chứng (960 người), khớp `co_mau_bien_the._tinh_di_truyen`
THAM_SO_HOP_LE["genetic_association"] = {
    "tham_so": {"or_moi_alen": 1.74, "maf_chung": 0.068, "ty_le_chung": 2, "hwe_f": 0.0, "n": 960, "alpha": 0.05,
                "luc": 0.9},
    "ket_qua": "320 ca và 640 chứng có kiểu gen đọc được; lực 90,0%"}
#: 17/12/2026 — thử nghiệm giai thừa 2 × 2 (Montgomery 2003, PMID 14633287; CONSORT giai thừa 2023, PMID 38051324):
#: hiệu số cần phát hiện 5 mmHg cho cả hai yếu tố, σ 22, ρ 0, lực 80 % ⇒ 608 người (152 mỗi nhóm điều trị), khớp
#: `co_mau_bien_the._tinh_giai_thua`
THAM_SO_HOP_LE["factorial_rct"] = {
    "tham_so": {"delta_a": 5, "delta_b": 5, "sd": 22, "n": 608, "alpha": 0.05, "luc": 0.8},
    "ket_qua": "608 người (152 mỗi nhóm điều trị trong bốn nhóm); lực 80,0%"}


def _meta(khoi=None, design=None):
    ma = (khoi or {}).get("ma")
    g1 = {"design": design or (BT.BIEN_THE[ma]["ma_chuoi"][0] if ma in BT.BIEN_THE else "rct")}
    if khoi is not None:
        g1["bien_the_thiet_ke"] = khoi
    return {"gate_params": {"G1": g1}}


# ─────────────────────────────────────────────────────────────────────────────────────── sổ biến thể
def test_so_bien_the_hop_le():
    # 06/12/2026: + repeated_measures (M1), + competing_risks (nguy cơ cạnh tranh, M2),
    # + propensity_weighting (IPTW, M3), + count_outcome (kết cục đếm nhị thức âm, M4),
    # + method_agreement (đồng thuận hai phương pháp đo, M5); 15/12/2026: + pilot_feasibility (CONSORT Pilot 2016);
    # 16/12/2026: + quality_improvement (SQUIRE 2.0, kế thừa bộ máy ITS), + implementation (StaRI 2017, kế thừa ITS),
    # + case_report (CARE 2013, một người bệnh), + consensus_delphi (ACCORD 2024),
    # + target_trial_emulation (TARGET 2025, kế thừa IPTW); 17/12/2026: + pharmacoepi_rwd (RECORD-PE 2018, kế thừa
    # IPTW), + nested_case_control (bệnh–chứng lồng trong thuần tập, cỡ mẫu theo mã chuỗi),
    # + case_cohort (ca–thuần tập, Cox có trọng số Prentice/Barlow, cỡ mẫu Hu 2014),
    # + case_crossover (ca bắt chéo, mỗi ca tự đối chứng qua cửa sổ thời gian, cỡ mẫu theo mã chuỗi),
    # + self_controlled_case_series (chuỗi ca tự đối chứng, Poisson có điều kiện theo người, cỡ mẫu Farrington),
    # + ecological (nghiên cứu sinh thái, nhị thức âm offset log số ca kỳ vọng, cỡ mẫu Lyles 2007 + Hsieh 1998),
    # + genetic_association (liên quan di truyền, logistic cộng tính theo số bản sao alen, cỡ mẫu Slager & Schaid 2001),
    # + factorial_rct (thử nghiệm giai thừa 2×2, OLS hai hiệu ứng chính «at the margins», CONSORT giai thừa 2023)
    assert len(BT.BIEN_THE) == 31
    for ma, bt in BT.BIEN_THE.items():
        assert set(bt["ma_chuoi"]) <= S.MA_THIET_KE_CHUOI, ma
        assert S.ma_thiet_ke_chuoi(ma) is None, f"{ma} trùng mã chuỗi — pin không bị G1-AUTO-02c chặn"
        assert len(bt["muc"]) >= 4, ma
        assert len({k for k, _ in bt["muc"]}) == len(bt["muc"]), ma
        assert bt["co_mau"] in ("rieng", "chuoi", "khong_ap_dung"), ma
        assert bt["danh_gia_sai_lech"], ma
        assert bt["chuan_bao_cao"] or bt.get("ghi_chu_chuan"), ma
        for nhom in ("chuan_bao_cao", "nguon_phuong_phap", "nguon_co_mau"):
            for ten, dan, pmid in bt.get(nhom, ()):
                assert ten and dan and re.fullmatch(r"\d{6,8}", pmid), (ma, ten)


def test_bi_danh_tro_toi_bien_the_co_that_va_khong_trung_ma_chuoi():
    for bd, ma in BT.BI_DANH.items():
        assert ma in BT.BIEN_THE
        assert S.ma_thiet_ke_chuoi(bd) is None, f"bí danh «{bd}» đã là mã chuỗi — 02c không bao giờ thấy nó"


@pytest.mark.parametrize("pin,ky_vong", [
    ("Stepped-wedge", ("stepped_wedge", "rct")), ("Chuỗi ca", ("case_series", "cross_sectional")),
    ("NMA", ("network_meta_analysis", "sr_ma")), ("Interrupted time series", ("interrupted_time_series", "cohort")),
    ("rct", None), ("", None), (None, None)])
def test_goi_y_tu_pin(pin, ky_vong):
    assert BT.goi_y_tu_pin(pin) == ky_vong


# ─────────────────────────────────────────────────────────────────────────────────────── kiểm khối
@pytest.mark.parametrize("ma", sorted(BT.BIEN_THE))
def test_khoi_du_moi_bien_the_dat_va_sap_18_khong_o_trong(ma):
    meta = _meta(_khoi(ma))
    assert BT.kiem(meta) == []
    dong = "\n".join(BT.muc_sap(meta))
    assert dong.lstrip().startswith("### §18 ")
    for _, nhan in BT.BIEN_THE[ma]["muc"]:
        assert f"**{nhan}:**" in dong
    assert "[CẦN" not in dong
    assert BT.kiem_sap(meta, dong) == []
    for c in BT.BIEN_THE[ma]["chuan_bao_cao"]:
        assert c[2] in dong and c[2] in BT.pmid_nguon(meta)


def test_de_tai_khong_khai_khong_bi_kiem():
    assert BT.kiem(_meta()) == [] and BT.muc_sap(_meta()) == [] and BT.kiem_sap(_meta(), "") == []
    assert BT.kiem({}) == [] and BT.kiem(None) == []


def test_ma_la_bi_bao():
    assert "không thuộc sổ" in BT.kiem(_meta({"ma": "dien_toan"}, design="rct"))[0]


def test_ma_chuoi_khong_khop_bi_bao():
    loi = BT.kiem(_meta(_khoi("stepped_wedge"), design="cohort"))
    assert any("chạy trên mã chuỗi ['rct']" in x for x in loi)
    assert BT.kiem(_meta(_khoi("stepped_wedge"), design="cohort"), ma_chuoi="rct") == []


@pytest.mark.parametrize("ma", sorted(BT.BIEN_THE))
def test_thieu_tung_muc_bi_bao(ma):
    for khoa, _ in (("ly_do", ""),) + tuple(BT.BIEN_THE[ma]["muc"]):
        k = _khoi(ma)
        k.pop(khoa)
        assert any(f"«{khoa}»" in x for x in BT.kiem(_meta(k))), (ma, khoa)


@pytest.mark.parametrize("gia_tri", ["[CẦN BÁC SĨ — số cụm]", "[CAN BS]", "  ", "<CẦN điền>", "[TBD]"])
def test_o_trong_khong_tinh_la_da_khai(gia_tri):
    k = _khoi("stepped_wedge")
    k["so_cum"] = gia_tri
    assert any("«so_cum»" in x for x in BT.kiem(_meta(k)))


@pytest.mark.parametrize("sua", [{"so_diem_truoc": 2}, {"so_diem_sau": "12"}, {"so_diem_truoc": True},
                                 {"so_diem_sau": None}])
def test_its_can_it_nhat_ba_diem_truoc_va_sau(sua):
    k = _khoi("interrupted_time_series")
    k.update(sua)
    assert any("Cochrane EPOC" in x for x in BT.kiem(_meta(k)))
    k.update({"so_diem_truoc": 3, "so_diem_sau": 3})
    loi = BT.kiem(_meta(k))
    assert not any("Cochrane EPOC" in x for x in loi)  # 3/3 đạt sàn EPOC…
    # …nhưng từ 04/12/2026 bộ tính ITS chấm lực: 3 điểm trước thì thay đổi mức 3,5σ có TRẦN lực (≈ 62 % khi biết ρ) dù
    # thêm bao nhiêu điểm sau ⇒ bộ tính chặn, chỉ ra phải thêm điểm TRƯỚC can thiệp
    assert any("bộ tính" in x and "cần thêm điểm TRƯỚC can thiệp" in x for x in loi)


@pytest.mark.parametrize("ma", [m for m, bt in BT.BIEN_THE.items() if bt["co_mau"] == "rieng"])
def test_co_mau_rieng_bat_buoc_khi_cong_thuc_chuoi_khong_dai_dien(ma):
    for khoa in ("phuong_phap", "nguon", "ket_qua"):
        k = _khoi(ma)
        k["co_mau"].pop(khoa)
        assert any(f"co_mau thiếu «{khoa}»" in x for x in BT.kiem(_meta(k))), (ma, khoa)
    k = _khoi(ma)
    k.pop("co_mau")
    loi = BT.kiem(_meta(k))
    assert len([x for x in loi if re.match(r"co_mau thiếu «(phuong_phap|nguon|ket_qua)»", x)]) == 3
    # Biến thể có bộ tính của hệ còn đòi tham_so (máy tính lại); biến thể chưa có bộ tính thì không.
    assert any("co_mau thiếu «tham_so»" in x for x in loi) == (ma in THAM_SO_HOP_LE)


@pytest.mark.parametrize("ma", [m for m, bt in BT.BIEN_THE.items() if bt["co_mau"] != "rieng"])
def test_co_mau_khong_doi_khi_khong_ap_dung_hoac_theo_chuoi(ma):
    k = _khoi(ma)
    assert "co_mau" not in k and BT.kiem(_meta(k)) == []
    dong = "\n".join(BT.muc_sap(_meta(k)))
    assert ("không áp dụng" if BT.BIEN_THE[ma]["co_mau"] == "khong_ap_dung" else "theo công thức của mã chuỗi") in dong


# ─────────────────────────────────────────────────────────────────────────────────────── SAP §18
def test_sap_18_o_vang_thanh_o_trong_va_kiem_sap_bat():
    k = _khoi("network_meta_analysis")
    k.pop("bac_cau")
    meta = _meta(k)
    dong = "\n".join(BT.muc_sap(meta))
    assert "[CẦN BÁC SĨ — Đánh giá giả định bắc cầu" in dong
    assert any("ô trống" in x for x in BT.kiem_sap(meta, dong))


def test_kiem_sap_bat_muc_vang_dong_bi_xoa_va_ranh_gioi_phan():
    meta = _meta(_khoi("stepped_wedge"))
    dong = "\n".join(BT.muc_sap(meta))
    assert "không có §18" in BT.kiem_sap(meta, "### §17 X\n- a\n")[0]
    bo_dong = "\n".join(x for x in dong.splitlines() if "**Số cụm và cách chọn cụm:**" not in x)
    assert any("thiếu dòng «Số cụm và cách chọn cụm»" in x for x in BT.kiem_sap(meta, bo_dong))
    bo_co_mau = "\n".join(x for x in dong.splitlines() if "Cỡ mẫu theo thiết kế biến thể" not in x)
    assert any("cỡ mẫu" in x for x in BT.kiem_sap(meta, bo_co_mau))
    # ô trống NẰM SAU ranh giới «## PHẦN» không thuộc §18
    assert BT.kiem_sap(meta, dong + "\n## PHẦN 4 — THAY ĐỔI SAU KHI KHÓA\n[CẦN PI KÝ]\n") == []


def test_sap_sinh_boi_run_g4_auto_co_muc_18_sau_cung_phan_3():
    meta = _meta(_khoi("interrupted_time_series"))
    sap = G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-01",
                      hon_hop=meta)
    assert "### §18 YẾU TỐ RIÊNG CỦA BIẾN THỂ THIẾT KẾ" in sap
    assert sap.index("### §18 ") < sap.index("## PHẦN 4")
    assert BT.kiem_sap(meta, sap) == []
    assert "### §18 " not in G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR",
                                          "2026-12-01", hon_hop=_meta())


# ─────────────────────────────────────────────────────────────────────────────────────── cổng
def _g1(meta, design=None):
    return G1Q.evaluate_g1_quality(design=design or {"internal_code": "rct"}, artifact_texts={}, artifact_paths={},
                                   g0_checkpoint={}, meta=meta, evidence_identifiers={})


def _hang(bao, ma):
    return next((c for c in bao["automatic_criteria"] if c["id"] == ma), None)


def test_g1_auto_02f_chan_khi_thieu_dat_khi_du_va_vang_khi_khong_khai():
    k = _khoi("stepped_wedge")
    k.pop("tuong_quan")
    row = _hang(_g1(_meta(k)), "G1-AUTO-02f")
    assert row["status"] == "BLOCK" and "tuong_quan" in row["evidence"]
    row = _hang(_g1(_meta(_khoi("stepped_wedge"))), "G1-AUTO-02f")
    assert row["status"] == "PASS" and "CONSORT-SW 2018" in row["evidence"]
    assert _hang(_g1(_meta()), "G1-AUTO-02f") is None


def test_g1_auto_02f_dung_ma_chuoi_cua_g1_khong_phai_ma_khai_trong_meta():
    row = _hang(_g1(_meta(_khoi("scoping_review")), design={"internal_code": "cross_sectional"}), "G1-AUTO-02f")
    assert row["status"] == "BLOCK" and "['sr_ma']" in row["evidence"]


def test_g1_auto_02c_chi_dung_duong_cho_pin_la_bien_the():
    r = _g1({}, design={"internal_code": "cohort", "pin_bi_tu_choi": "stepped-wedge"})
    row = _hang(r, "G1-AUTO-02c")
    assert row["status"] == "BLOCK"
    assert "ghim «rct» và khai bien_the_thiet_ke.ma = «stepped_wedge»" in row["action"]
    row = _hang(_g1({}, design={"internal_code": "cohort", "pin_bi_tu_choi": "thiet_ke_la"}), "G1-AUTO-02c")
    assert "tools/bien_the_thiet_ke.py --danh-sach" in row["action"] and "ghim «" not in row["action"]


def _g4(meta, text):
    return G4Q.evaluate_g4_quality(study="S", checkpoint={"design_code": "cohort"}, artifact_text=text,
                                   g3_checkpoint={"design_code": "cohort"}, g1_checkpoint={}, meta=meta,
                                   ledger_signed=False, ledger_reason="", signature_scope=None,
                                   role_key_available=False, cross_gate_refs={})


def test_g4_auto_16_review_khi_sap_thieu_muc_18_pass_khi_du_va_vang_khi_khong_khai():
    meta = _meta(_khoi("before_after"))
    nen = "### §4 PHÂN TÍCH CHÍNH\n- **Phương pháp:** t ghép cặp\n"
    bao = _g4(meta, nen)
    assert _hang(bao, "G4-AUTO-16")["status"] == "REVIEW"
    assert bao["status"] in (G4Q.STATUS_DRAFT, G4Q.STATUS_BLOCKED), "REVIEW phải chặn ký (approve_gate từ chối DRAFT)"
    assert _hang(_g4(meta, nen + "\n".join(BT.muc_sap(meta))), "G4-AUTO-16")["status"] == "PASS"
    assert _hang(_g4(_meta(), nen), "G4-AUTO-16") is None


def test_tieu_chi_moi_co_chu_va_thuoc_nguyen_tac():
    assert HD.PHAN_CONG["G1"]["G1-AUTO-02f"] == "G1-T1"
    assert HD.PHAN_CONG["G4"]["G4-AUTO-16"] == "G4-T1"
    assert {"G1-AUTO-02f", "G4-AUTO-16"} <= set(N.TIEU_CHI_CO_DIEU_KIEN)
    assert N.kiem_phu() == []
    d = N.doc()
    assert "G1-AUTO-02f" in N.tra("NTC-G1-4", d)["tieu_chi"]
    assert "G4-AUTO-16" in N.tra("NTC-G4-2", d)["tieu_chi"]


def test_nguyen_tac_khong_ap_dung_khi_de_tai_khong_khai_bien_the():
    nt = [{"ma": "NTC-G1-4", "ten": "x", "tieu_chi": ["G1-AUTO-03", "G1-AUTO-02f"]}]
    kq = N.cham_nguyen_tac(nt, [{"id": "G1-AUTO-03", "status": "PASS"}], True)
    assert kq[0]["mau"] == N.XANH and "không áp dụng: G1-AUTO-02f" in kq[0]["ly_do"]
    kq = N.cham_nguyen_tac(nt, [{"id": "G1-AUTO-03", "status": "PASS"}, {"id": "G1-AUTO-02f", "status": "BLOCK"}],
                           True)
    assert kq[0]["mau"] == N.DO


def test_cli(capsys, tmp_path, monkeypatch):
    assert BT.main(["--danh-sach"]) == 0
    out = capsys.readouterr().out
    assert all(ma in out for ma in BT.BIEN_THE)
    # 11/12/2026 (YC-06): n_of_1 có bộ tính ⇒ không còn biến thể «rieng» nào thiếu bộ tính — dòng ⚪ chỉ in khi còn
    assert ("⚪ chưa có bộ tính riêng" in out) == any(bt["co_mau"] == "rieng" and ma not in THAM_SO_HOP_LE
                                                     for ma, bt in BT.BIEN_THE.items())
    assert out.count("bộ tính của hệ (tools/co_mau_bien_the.py)") == len(THAM_SO_HOP_LE)
    (tmp_path / "exports" / "S").mkdir(parents=True)
    monkeypatch.setattr(BT, "BASE", tmp_path)
    import json
    tep = tmp_path / "exports" / "S" / "study_meta.json"
    tep.write_text(json.dumps(_meta()), encoding="utf-8", newline="\n")
    assert BT.main(["--study", "S"]) == 2
    k = copy.deepcopy(_khoi("mendelian_randomization"))
    tep.write_text(json.dumps(_meta(k)), encoding="utf-8", newline="\n")
    assert BT.main(["--study", "S"]) == 0
    k.pop("gia_dinh_iv")
    tep.write_text(json.dumps(_meta(k)), encoding="utf-8", newline="\n")
    assert BT.main(["--study", "S"]) == 1


# ─────────────────────────────────────────────────────────────────────────────────────── đề cương nộp hội đồng
def _de_cuong(tmp_path, ma):
    import json

    import sinh_de_cuong_nop_hoi_dong as SDC
    sys.path.insert(0, str(ROOT / "tests"))
    from test_sinh_de_cuong_nop_hoi_dong_20261116 import MA, _de_tai

    d = _de_tai(tmp_path)
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    meta["gate_params"]["G1"]["bien_the_thiet_ke"] = _khoi(ma)
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    sap = d / f"G4_A5_SAP_FINAL_{MA}.md"
    sap.write_text(sap.read_text(encoding="utf-8") + "\n" + "\n".join(BT.muc_sap(meta)) + "\n", encoding="utf-8",
                   newline="\n")
    kq = SDC.sinh(d, MA, ghi=True)
    return kq, (d / f"DE_CUONG_NOP_HOI_DONG_{MA}.md").read_text(encoding="utf-8")


def test_de_cuong_nop_chep_muc_18_cua_sap_vao_phan_tich(tmp_path):
    kq, van = _de_cuong(tmp_path, "n_of_1")
    assert "**Yếu tố riêng của biến thể thiết kế — thử nghiệm n-of-1.**" in van
    assert "- Số chu kỳ (cặp giai đoạn) và độ dài mỗi giai đoạn: " in van and "CENT 2015" in van
    # 02/12/2026 (K17 nối biến thể): CENT 2015 + SPENT 2019 là chuẩn CƠ SỞ của biến thể ⇒ đề cương mẫu (RCT song song
    # thêm khối §18) bị chặn ĐÚNG bởi hai chuẩn đó — trước đây báo đạt là xanh giả. 11/12/2026 (TQ-10 «A»): hai chuẩn có
    # tiêu chí theo mục ⇒ chặn bằng MỤC thiếu của chính chúng (không còn dòng «CHƯA ĐO ĐƯỢC»), không chuẩn nào khác
    assert kq["ma"] == 1 and kq["loi"]
    assert {x.split(" mục ")[0] for x in kq["loi"]} == {"K17 CENT 2015", "K17 SPENT 2019"}, kq["loi"]
    assert not [x for x in kq["loi"] if "CHƯA ĐO ĐƯỢC" in x]


def test_stepped_wedge_trong_de_cuong_kich_hoat_k17_consort_cum(tmp_path):
    """Stepped-wedge là thử nghiệm ngẫu nhiên THEO CỤM: §18 vào đề cương ⇒ K17 đòi đủ mục chuẩn báo cáo cụm (đề cương
    mẫu không phải đề cương cụm nên bị chặn — đúng hành vi, không nới). 02/12/2026: biến thể khai ở G1 ⇒ chuẩn là
    CONSORT-SW 2018 (phần mở rộng riêng cho cụm bậc thang, Hemming 2018) THAY CONSORT Cluster 2012 — không đòi đồng
    thời hai bộ mục cụm khác nhau."""
    kq, van = _de_cuong(tmp_path, "stepped_wedge")
    assert "thử nghiệm ngẫu nhiên theo cụm bậc thang" in van
    assert kq["ma"] == 1 and any(x.startswith("K17 CONSORT-SW 2018 mục") for x in kq["loi"])
    assert not any("CONSORT Cluster 2012" in x for x in kq["loi"])
