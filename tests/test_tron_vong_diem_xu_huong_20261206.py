"""Trọn vòng thuần tập phân tích bằng điểm xu hướng IPTW (06/12/2026 — phần B M3 của
`audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md`, bác sĩ duyệt phương án (b)).

Kiểm các khoảng hở đã vá tại nguồn:
- G3: bộ tính cỡ mẫu IPTW (Austin 2021, PMID 34510501) — VIF giải tích kiểm ĐỘC LẬP bằng mô phỏng (cỡ mẫu hiệu dụng Kish
  của chính trọng số), VIF Bảng 1 khớp ca minh hoạ của bài, N là số NHỎ NHẤT đạt lực, N_RCT khớp công thức hai tỷ lệ của
  G3 khi π = 0,5;
- biến thể `propensity_weighting` của `bien_the_thiet_ke` + hợp đồng SAP nhận họ «diem_xu_huong»;
- bộ sinh dữ liệu `_sinh_diem_xu_huong` tạo nhiễu do chỉ định thật và IPTW kéo RR về giá trị sinh;
- khoá diễn giải `dx_rd`/`dx_rr` + khoá lời văn IPTW của G6.5.
Mọi số liệu là mô phỏng. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as C  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g3_auto as G3  # noqa: E402

KICH_BAN = {"ket_cuc": "nhi_phan", "p0": 0.08, "p1": 0.1064, "ty_le_dieu_tri": 0.3, "c_statistic": 0.70,
            "trong_so": "ATE", "alpha": 0.05, "luc": 0.80}


# ───────────────────────────── VIF ─────────────────────────────
@pytest.mark.parametrize("trong_so", ["ATE", "ATT"])
@pytest.mark.parametrize("pi", [0.1, 0.3, 0.5, 0.8])
def test_vif_bang_1_khi_khong_nhieu(trong_so, pi):
    """c = 0,5 ⇒ điểm xu hướng hằng = π ⇒ trọng số hằng trong mỗi nhóm ⇒ VIF giải tích = 1."""
    v = C.vif_iptw(pi, 0.5, trong_so)
    assert v["vif_giai_tich"] == pytest.approx(1.0, abs=1e-6)
    assert v["he_so_doc"] == 0.0


def _mo_phong_vif(pi: float, c: float, trong_so: str, n: int = 300_000, hat: int = 20261206):
    """Mô phỏng ĐỘC LẬP với lưới hình thang: X ~ N(0, 1), logit e = a₀ + a₁X (a₁ lấy từ bộ tính; a₀ tự giải Newton trên
    mẫu), T ~ Bernoulli(e). VIF = (1/ESS₁ + 1/ESS₀)/(1/(nπ) + 1/(n(1 − π))) với ESS Kish của chính trọng số — phương sai
    hiệu trung bình có trọng số so với RCT cùng π. Trả (VIF, c-statistic mẫu, tỷ lệ điều trị mẫu)."""
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(hat)
    a1 = C.vif_iptw(pi, c, trong_so)["he_so_doc"]
    x = rng.standard_normal(n)
    a0 = math.log(pi / (1 - pi))
    for _ in range(100):
        e = 1 / (1 + np.exp(-(a0 + a1 * x)))
        buoc = (e.mean() - pi) / (e * (1 - e)).mean()
        a0 -= buoc
        if abs(buoc) < 1e-12:
            break
    t = rng.random(n) < e
    w = np.where(t, 1 / e, 1 / (1 - e)) if trong_so == "ATE" else np.where(t, 1.0, e / (1 - e))

    def ess(m):
        return w[m].sum() ** 2 / (w[m] ** 2).sum()

    vif = (1 / ess(t) + 1 / ess(~t)) / (1 / (n * pi) + 1 / (n * (1 - pi)))
    # c-statistic (AUC) của e theo T — Mann–Whitney qua hạng
    from scipy.stats import rankdata  # noqa: PLC0415

    h = rankdata(e)
    n1 = int(t.sum())
    auc = (h[t].sum() - n1 * (n1 + 1) / 2) / (n1 * (n - n1))
    return float(vif), float(auc), float(t.mean())


@pytest.mark.parametrize("trong_so,pi,c", [("ATE", 0.3, 0.70), ("ATE", 0.2, 0.80), ("ATT", 0.3, 0.75),
                                            ("ATT", 0.5, 0.65)])
def test_vif_giai_tich_khop_mo_phong_kish(trong_so, pi, c):
    """Hệ số dốc a₁ của bộ tính cho đúng c-statistic THẬT và VIF giải tích khớp VIF mô phỏng (sai số ≤ 3%)."""
    vif_mp, auc, ty_le = _mo_phong_vif(pi, c, trong_so)
    assert auc == pytest.approx(c, abs=0.005)
    assert ty_le == pytest.approx(pi, abs=0.005)
    assert C.vif_iptw(pi, c, trong_so)["vif_giai_tich"] == pytest.approx(vif_mp, rel=0.03)


def test_vif_bang_1_khop_ca_minh_hoa_cua_bai():
    """Ca minh hoạ của Austin 2021 (π 0,67 — bài làm tròn 0,7; c 0,83): VIF Bảng 1 khoảng 3,75 (ATE) và 4,46 (ATT).
    Hai phương trình hồi quy độc lập cùng cho đúng ca này ⇒ chép hệ số không sai."""
    assert C.vif_iptw_bang_1(0.67, 0.83, "ATE") == pytest.approx(3.75, abs=0.05)
    assert C.vif_iptw_bang_1(0.67, 0.83, "ATT") == pytest.approx(4.46, abs=0.05)


@pytest.mark.parametrize("pi,c", [(0.3, 0.97), (0.3, 0.52), (0.04, 0.7), (0.3, 0.7)])
def test_vif_bang_1_ngoai_mien_tra_none(pi, c):
    v = C.vif_iptw_bang_1(pi, c, "ATE")
    if (pi, c) == (0.3, 0.7):
        assert v is not None
    else:
        assert v is None


def test_vif_lay_gia_tri_lon_hon():
    for trong_so in ("ATE", "ATT"):
        for pi in (0.2, 0.5):
            for c in (0.6, 0.8, 0.9):
                v = C.vif_iptw(pi, c, trong_so)
                assert v["vif"] == pytest.approx(max(v["vif_giai_tich"], v["vif_bang_1"] or 0.0))


@pytest.mark.parametrize("kw,loi", [({"ty_le_dieu_tri": 0.02}, "ty_le_dieu_tri"),
                                    ({"c_statistic": 0.97}, "c_statistic"),
                                    ({"trong_so": "ATO"}, "trong_so")])
def test_vif_tu_choi_ngoai_mien(kw, loi):
    ts = {"ty_le_dieu_tri": 0.3, "c_statistic": 0.7, "trong_so": "ATE", **kw}
    with pytest.raises(ValueError, match=loi):
        C.vif_iptw(ts["ty_le_dieu_tri"], ts["c_statistic"], ts["trong_so"])


# ───────────────────────────── cỡ mẫu ─────────────────────────────
def test_n_rct_pi_05_bang_hai_lan_n_two_proportion():
    """π = 0,5 ⇒ N_RCT (tổng) = 2 × cỡ mẫu mỗi nhóm của công thức hai tỷ lệ G3 (không hiệu chỉnh liên tục)."""
    n_rct = C.n_rct_iptw("nhi_phan", {"p0": 0.08, "p1": 0.1064}, 0.5)
    assert math.ceil(n_rct / 2) == G3.n_two_proportion(0.08, 0.1064)


def test_n_rct_lien_tuc_dong_kin():
    z = 1.959963984540054 + 0.8416212335729143
    ky_vong = z ** 2 * 10 ** 2 * (1 / 0.3 + 1 / 0.7) / 3 ** 2
    assert C.n_rct_iptw("lien_tuc", {"sd": 10, "hieu_ung": 3}, 0.3) == pytest.approx(ky_vong, rel=1e-9)


def test_co_mau_kich_ban_va_n_nho_nhat_dat_luc():
    """Kịch bản trọn vòng: 5653 người (VIF 1,275 giải tích; Bảng 1 1,214) — N là số NHỎ NHẤT có lực ≥ 80% theo N hiệu
    dụng, kiểm bằng Φ trực tiếp, không qua công thức N."""
    from statistics import NormalDist  # noqa: PLC0415

    ts = {"p0": 0.08, "p1": 0.1064}
    kq = C.co_mau_iptw("nhi_phan", ts, 0.3, 0.70, "ATE")
    assert kq["n"] == 5653
    assert kq["vif"] == pytest.approx(1.2748, abs=5e-4)
    assert kq["vif_bang_1"] == pytest.approx(1.2137, abs=5e-4)
    nd = NormalDist()

    def luc(n):
        neff, pi, p0, p1 = n / kq["vif"], 0.3, 0.08, 0.1064
        pb = pi * p1 + (1 - pi) * p0
        se0 = math.sqrt(pb * (1 - pb) * (1 / pi + 1 / (1 - pi)) / neff)
        se1 = math.sqrt((p1 * (1 - p1) / pi + p0 * (1 - p0) / (1 - pi)) / neff)
        return nd.cdf(((p1 - p0) - nd.inv_cdf(0.975) * se0) / se1)

    assert luc(kq["n"]) >= 0.80 > luc(kq["n"] - 1)
    # lực BÁO RA là lực theo cỡ mẫu HIỆU DỤNG N/VIF (Austin 2021 bước 4) — không phải lực của N thô
    assert kq["luc"] == pytest.approx(luc(kq["n"]), rel=1e-9) and 0.80 <= kq["luc"] < 0.81


def test_tinh_nhan_rr_va_bao_thieu_luc_khi_n_khai_nho():
    kq = C.tinh("propensity_weighting", {k: v for k, v in KICH_BAN.items() if k != "p1"} | {"rr": 1.33})
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == 5653
    assert "Austin 2021" in kq["mo_ta"] and "1,214" in kq["mo_ta"]
    thieu = C.tinh("propensity_weighting", {**KICH_BAN, "n": 5000})
    assert thieu["loi"] and "5653" in thieu["loi"][0]
    du = C.tinh("propensity_weighting", {**KICH_BAN, "n": 5653})
    assert du["loi"] == [] and du["ket_qua"]["n"] == 5653


@pytest.mark.parametrize("bo", ["ty_le_dieu_tri", "c_statistic", "p0"])
def test_tinh_thieu_tham_so_bao_loi(bo):
    kq = C.tinh("propensity_weighting", {k: v for k, v in KICH_BAN.items() if k != bo})
    assert kq["ket_qua"] is None and any(bo in x for x in kq["loi"])


def test_tinh_ket_cuc_la_bao_loi_dung_khoa():
    """ket_cuc ngoài «nhi_phan»/«lien_tuc» phải báo đúng khoá ket_cuc (không âm thầm suy kiểu rồi báo thiếu khoá
    khác) — khoá số vẫn kiểm theo kiểu suy từ khoá đã khai nên một lượt sửa thấy hết lỗi."""
    kq = C.tinh("propensity_weighting", {**KICH_BAN, "ket_cuc": "nhi-phan"})
    assert kq["ket_qua"] is None and len(kq["loi"]) == 1 and "ket_cuc" in kq["loi"][0]
    lt = C.tinh("propensity_weighting", {"ket_cuc": "dem", "sd": 10, "ty_le_dieu_tri": 0.3, "c_statistic": 0.7})
    assert lt["ket_qua"] is None and "ket_cuc" in lt["loi"][0] and any("hieu_ung" in x for x in lt["loi"])


def test_dang_ky_bo_tinh():
    assert "propensity_weighting" in C.BIEN_THE_CO_BO_TINH
    assert "34510501" in C.NGUON_BO_TINH["propensity_weighting"]
    assert "26625475" in C.NGUON_BO_TINH["propensity_weighting"]


# ───────────────────────────── biến thể + hợp đồng SAP ─────────────────────────────
def test_bien_the_propensity_weighting():
    bt = BT.BIEN_THE["propensity_weighting"]
    assert bt["ma_chuoi"] == ("cohort",) and bt["co_mau"] == "rieng"
    assert {k for k, _n in bt["muc"]} == {"uoc_luong", "mo_hinh_diem_xu_huong", "can_bang", "chong_lan"}
    assert {x[2] for x in bt["nguon_co_mau"]} == {"34510501", "26625475"}
    for bd in ("iptw", "diem_xu_huong", "propensity_weighting", "trong_so_diem_xu_huong"):
        assert BT.BI_DANH[bd] == "propensity_weighting"


def test_cau_sap4_cua_bien_the_vao_dung_ho_diem_xu_huong():
    """§4 của biến thể phải được hợp đồng SAP nhận là họ «diem_xu_huong» và KHÔNG bị coi là IPTW sống còn (ngoài phạm
    vi) hay họ Cox/logistic."""
    sap4 = BT.BIEN_THE["propensity_weighting"]["phuong_phap_sap4"]
    assert HD._co_diem_xu_huong(sap4)
    assert not [x for x in HD.phuong_phap_ngoai_pham_vi(sap4) if "song" in str(x).lower() or "cox" in str(x).lower()]
    assert not HD._co_canh_tranh(sap4) and not HD._co_nhi_thuc_am(sap4)


# ───────────────────────────── bộ sinh dữ liệu ─────────────────────────────
def _hang(n: int, hat: int):
    rng = random.Random(hat)
    return [{"tuoi": rng.uniform(60, 90), "corticoid": int(rng.random() < 0.15),
             "loang_xuong": int(rng.random() < 0.25)} for _ in range(n)], rng


DX = {"nhom": "ppi_dai_han", "ket_cuc": "gay_xuong_3nam", "ty_le_dieu_tri": 0.3,
      "he_so_xu_huong": {"tuoi": 0.04, "corticoid": 0.9, "loang_xuong": 0.7},
      "he_so_ket_cuc": {"tuoi": 0.02, "corticoid": 0.5, "loang_xuong": 0.6}, "p0": 0.08, "rr": 1.33}


def test_bo_sinh_tao_nhieu_do_chi_dinh_va_iptw_keo_ve_rr_sinh():
    """Tỷ lệ điều trị đúng 0,3; RR thô lệch LÊN do nhiễu; IPTW (bộ máy G6) cho RR có trọng số chứa 1,33 trong KTC 95% và
    cân bằng đạt."""
    import gia_lap_tron_vong as GT  # noqa: PLC0415
    import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

    rows, rng = _hang(30_000, 7)
    GT._sinh_diem_xu_huong(rows, DX, rng)
    t = [r["ppi_dai_han"] for r in rows]
    assert sum(t) / len(t) == pytest.approx(0.3, abs=0.01)

    def ty_le(g):
        x = [r["gay_xuong_3nam"] for r in rows if r["ppi_dai_han"] == g]
        return sum(x) / len(x)

    rr_tho = ty_le(1) / ty_le(0)
    kq = MDX.phan_tich(rows, "gay_xuong_3nam", "ppi_dai_han", ["tuoi", "corticoid", "loang_xuong"], "nhi_phan", "ATE")
    rr = kq["hieu_qua"]["rr"]
    assert rr["ty_so_ci_95"][0] <= 1.33 <= rr["ty_so_ci_95"][1]
    assert rr_tho > rr["ty_so"] + 0.05, "nhiễu cùng chiều phải làm RR thô lệch lên so với RR có trọng số"
    assert kq["smd_max_sau"] < kq["smd_nguong"]


def test_bo_sinh_tat_dinh_theo_hat():
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    a, ra = _hang(2000, 11)
    b, rb = _hang(2000, 11)
    GT._sinh_diem_xu_huong(a, DX, ra)
    GT._sinh_diem_xu_huong(b, DX, rb)
    assert a == b


# ───────────────────────────── khoá diễn giải G6.5 ─────────────────────────────
def test_khoa_dx_rd_dx_rr_trong_thuoc_do():
    import gia_lap_tron_vong as GT  # noqa: PLC0415

    lop = next(v for v in vars(GT).values() if isinstance(v, type) and hasattr(v, "THUOC_DO")
               and "dx_rd" in getattr(v, "THUOC_DO"))
    assert {"dx_rd", "dx_rr"} <= set(lop.THUOC_DO)


def test_kich_ban_kho_dang_ky_iptw_khong_lam_ban_goc():
    import gia_lap_bien_the_kho as K  # noqa: PLC0415
    import gia_lap_dinh_ky as GL  # noqa: PLC0415

    kb = K.kich_ban_kho()["thuan_tap_diem_xu_huong"]
    assert kb["id_test"] == "cohort_iptw"
    g1 = kb["pi"]["G1"]["bien_the_thiet_ke"]
    assert g1["ma"] == "propensity_weighting"
    kq = C.tinh("propensity_weighting", g1["co_mau"]["tham_so"])
    assert kq["loi"] == [] and kq["ket_qua"]["n"] == g1["co_mau"]["tham_so"]["n"]
    # bù 10% hồ sơ thiếu: ⌈5653 / 0,9⌉
    assert kb["pi"]["G3"]["confirmed_n"] == math.ceil(5653 / 0.9)
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["vai"] == "chinh")
    assert chinh["tham_so"]["loai_dac_thu"] == "diem_xu_huong" and chinh["tham_so"]["uoc_luong"] == "ATE"
    goc = GL.KICH_BAN["thuan_tap_phoi_nhiem"]
    assert "bien_the_thiet_ke" not in goc["pi"]["G1"]
    assert not any((a.get("tham_so") or {}).get("loai_dac_thu") for a in goc["ho_so_tron_vong"]["g6"])


# ───────────────────────────────── run_g6_auto: nhánh IPTW (khuôn R + điều kiện DỪNG) ─────────────────────────────────
def _v_iptw(**them):
    v = {"outcome": "kc", "exposure": "ppi", "covariates": ["tuoi", "cort"], "all_vars": ["kc", "ppi", "tuoi", "cort"],
         "lua_chon_bien": {"ppi": "0, Không | 1, Có"}}
    v.update(them)
    return v


def _meta(tmp_path, uoc_luong):
    import json  # noqa: PLC0415

    (tmp_path / "study_meta.json").write_text(json.dumps(
        {"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "propensity_weighting", "uoc_luong": uoc_luong}}}},
        ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path


@pytest.mark.parametrize("uoc,mong", [("ATE — hiệu nguy cơ cả quần thể; ATT báo ở độ nhạy", "ATE"),
                                      ("ATT — người được điều trị", "ATT"), ("", "ATE")])
def test_ap_diem_xu_huong_lay_uoc_luong_dich_tu_g1(tmp_path, uoc, mong):
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_iptw()
    assert RG6.ap_diem_xu_huong(v, _meta(tmp_path, uoc), "RR") is None
    assert (v["iptw_kieu"], v["iptw_uoc_luong"]) == ("nhi_phan", mong)
    v2 = _v_iptw()
    assert RG6.ap_diem_xu_huong(v2, _meta(tmp_path, uoc), "MD") is None and v2["iptw_kieu"] == "lien_tuc"


@pytest.mark.parametrize("sua,chu", [({"exposure": None}, "biến nhóm"), ({"covariates": []}, "mô hình điểm xu hướng"),
                                     ({"all_vars": ["kc", "ppi"]}, "KHÔNG có trong từ điển G5"),
                                     ({"lua_chon_bien": {"ppi": "1, Có | 2, Không"}}, "mã 1, 2")])
def test_ap_diem_xu_huong_dung_khi_sai(tmp_path, sua, chu):
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_iptw(**sua)
    ly_do = RG6.ap_diem_xu_huong(v, _meta(tmp_path, "ATE"), "RR")
    assert ly_do and chu in ly_do and "iptw_kieu" not in v


def test_ap_diem_xu_huong_dung_khi_hieu_ung_khong_ho_tro(tmp_path):
    import run_g6_auto as RG6  # noqa: PLC0415

    ly_do = RG6.ap_diem_xu_huong(_v_iptw(), _meta(tmp_path, "ATE"), "HR")
    assert ly_do and "«HR»" in ly_do


def test_khuon_r_iptw_dong_thi_hanh_la_loi_goi_ham_va_cong_g6_nhan_ho():
    """Dòng ◆ của 03_analysis.R là lời gọi `diem_xu_huong(` (glm logistic nằm trong thân hàm ở 00_setup.R); sau khi bỏ
    dấu # của dòng ◆, cổng G6 nhận họ «diem_xu_huong» là phân tích chính — trước bản vá khuôn thuần tập sinh Poisson."""
    import g6_quality_gate as G6Q  # noqa: PLC0415
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_iptw(iptw_kieu="nhi_phan", iptw_uoc_luong="ATT")
    r = RG6._r03_diem_xu_huong_with_vars(v)
    assert r.count("# ◆ MÔ HÌNH CHÍNH") == 1 and 'uoc = "ATT"' in r and 'hb = c("tuoi", "cort")' in r
    thi_hanh = RG6.bat_dong_thi_hanh(r)
    assert G6Q._ho_mo_hinh_script(thi_hanh)[0] == "diem_xu_huong"
    assert "poisson" not in G6Q._ho_mo_hinh_script(thi_hanh)


def test_setup_r_nap_ham_iptw_khi_co_ho():
    import run_g6_auto as RG6  # noqa: PLC0415

    co = RG6.make_r00_setup("X", ham_r=RG6.HAM_R_DIEM_XU_HUONG)
    khong = RG6.make_r00_setup("X")
    assert "diem_xu_huong <- function(df, y, g, hb" in co and "diem_xu_huong <- function" not in khong
    assert "sandwich" in RG6.HAM_R_DIEM_XU_HUONG


# ───────────────────────────────────────── hình G6: cân bằng · chồng lấn · forest ─────────────────────────────────────
def test_danh_muc_hinh_iptw_bat_buoc_can_bang_va_forest():
    import ve_bieu_do as VB  # noqa: PLC0415

    meta = {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": {"ma": "propensity_weighting"}}}}
    assert BT.thiet_ke_hinh(meta) == "diem_xu_huong"
    dm = VB.DANH_MUC["diem_xu_huong"]
    assert {"so_do_luong", "can_bang", "forest_uoc_luong"} <= set(dm["bat_buoc"]) and "26238958" in dm["chuan"]
    assert VB.mau_so_do_luong("diem_xu_huong") == VB.mau_so_do_luong("cohort")
    assert BT.hinh_2_g10(meta)[0].startswith("Biểu đồ cân bằng hiệp biến")


def test_ve_can_bang_ghi_dung_smd_va_bien_lech(tmp_path):
    import json  # noqa: PLC0415

    import bieu_do_hoi_quy as HQ  # noqa: PLC0415

    dong = [{"bien": "tuoi", "smd_truoc": 0.45, "smd_sau": 0.02},
            {"bien": "cort", "smd_truoc": "-0,50", "smd_sau": "0,12"}]
    kq = HQ.ve_can_bang(dong, tmp_path / "cb", 0.1)
    js = json.loads((tmp_path / "cb.json").read_text(encoding="utf-8"))
    assert js["loai"] == "can_bang" and js["lech_sau"] == ["cort"] == kq["lech_sau"]
    # xếp theo |SMD| trước tăng dần (không theo dấu, không theo tên)
    assert [d["bien"] for d in js["dong"]] == ["tuoi", "cort"]
    assert (tmp_path / "cb.png").exists() and (tmp_path / "cb.pdf").exists()
    with pytest.raises(HQ.LoiBieuDo):
        HQ.ve_can_bang([], tmp_path / "rong")


def test_cli_can_bang(tmp_path):
    import bieu_do_hoi_quy as HQ  # noqa: PLC0415

    csv = tmp_path / "cb.csv"
    csv.write_text("bien,smd_truoc,smd_sau\ntuoi,0.4,0.03\n", encoding="utf-8", newline="\n")
    assert HQ.main(["can-bang", "--du-lieu", str(csv), "--ra", str(tmp_path / "cb")]) == 0
    assert (tmp_path / "cb.png").exists()


def test_forest_iptw_rd_rr_tach_cot_ate_att():
    import hinh_g6 as HG6  # noqa: PLC0415

    chi_muc = {"phan_tich": [
        {"id": "MT1", "vai": "chinh", "mo_ta": "IPTW chính", "uoc_luong": {"diem_xu_huong": {
            "uoc_luong": "ATE", "kieu_ket_cuc": "nhi_phan", "hieu": 0.03, "ci_95": [0.01, 0.05], "p": 0.004,
            "rr": 1.35, "rr_ci_95": [1.1, 1.65]}}},
        {"id": "DN", "vai": "do_nhay", "mo_ta": "IPTW ATT", "uoc_luong": {"diem_xu_huong": {
            "uoc_luong": "ATT", "kieu_ket_cuc": "nhi_phan", "hieu": 0.028, "ci_95": [0.005, 0.05], "p": 0.02,
            "rr": None, "rr_ci_95": None}}},
        {"id": "LT", "vai": "chinh", "mo_ta": "IPTW liên tục", "uoc_luong": {"diem_xu_huong": {
            "uoc_luong": "ATE", "kieu_ket_cuc": "lien_tuc", "hieu": -1.2, "ci_95": [-2.0, -0.4], "p": 0.003}}}]}
    b = HG6._bang_tho_hieu_chinh(chi_muc)
    assert [r["mo_hinh"] for r in b["RD"]] == ["IPTW (ATE)", "IPTW (ATT)"]
    assert len(b["RR"]) == 1 and b["RR"][0]["p"] == "" and len(b["MD"]) == 1 and b["OR"] == []


def test_hinh_iptw_cung_quan_the_va_so_voi_g6(tmp_path):
    import json  # noqa: PLC0415

    import gia_lap_tron_vong as GT  # noqa: PLC0415
    import hinh_g6 as HG6  # noqa: PLC0415
    import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415
    pd = pytest.importorskip("pandas")

    rows, rng = _hang(3000, 11)
    GT._sinh_diem_xu_huong(rows, DX, rng)
    for r in rows[:7]:
        r["tuoi"] = None  # ca thiếu hiệp biến ⇒ ra khỏi quần thể như lượt G6
    df = pd.DataFrame(rows)
    hb = ["tuoi", "corticoid", "loang_xuong"]
    pt = {"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "diem_xu_huong", "outcome": "gay_xuong_3nam",
                                                    "nhom": "ppi_dai_han", "covariates": hb,
                                                    "kieu_ket_cuc": "nhi_phan", "uoc_luong": "ATE"}}
    thu_muc = tmp_path / "bieu-bang"
    thu_muc.mkdir()
    ra = HG6.hinh_cua_phan_tich("X", pt, thu_muc, lambda s, c, loc: df[list(dict.fromkeys(c))])
    assert [h["loai"] for h in ra] == ["can-bang", "phan-bo"] and "n = 2993" in ra[0]["mo_ta"]
    js = json.loads((thu_muc / "g6-mt1-can-bang.json").read_text(encoding="utf-8"))
    g6 = MDX.phan_tich([r for r in rows if r["tuoi"] is not None], "gay_xuong_3nam", "ppi_dai_han", hb, "nhi_phan",
                       "ATE")
    theo = {d["bien"]: d for d in js["dong"]}
    for x in g6["can_bang"]:
        assert abs(theo[x["bien"]]["smd_sau"] - x["smd_sau"]) < 1e-12


def test_ban_do_khuon_r_chon_iptw_khi_sap_khoa_ho():
    import run_g6_auto as RG6  # noqa: PLC0415

    v = _v_iptw(diem_xu_huong=True, iptw_kieu="nhi_phan", iptw_uoc_luong="ATE")
    r = RG6.R_ANALYSIS_MAP_FUNC("cohort", v, 5653, 0.05, 0.8, 1.33, "RR")
    assert "diem_xu_huong(df, y = \"kc\", g = \"ppi\"" in r and "poisson" not in RG6.bat_dong_thi_hanh(r)
    assert RG6.ham_r_setup(v) == RG6.HAM_R_DIEM_XU_HUONG and RG6.ham_r_setup(_v_iptw()) == ""


# ─────────── K17: điều kiện không đọc tên bài trong danh mục tài liệu tham khảo (06/12/2026) ───────────
def _de_cuong_k17(phuong_phap: str, tham_khao: str) -> str:
    return ("# ĐỀ CƯƠNG NGHIÊN CỨU\n\n# 1. THÔNG TIN CHUNG\n\nThuần tập hồi cứu.\n\n"
            "# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU\n\n## 4.5. Phơi nhiễm và nhóm so sánh\n\n"
            f"{phuong_phap}\n\n# 7. TÀI LIỆU THAM KHẢO\n\n{tham_khao}\n\n"
            "# PHỤ LỤC A. TÓM TẮT KẾ HOẠCH PHÂN TÍCH THỐNG KÊ\n\nTrọng số nghịch đảo điểm xu hướng.\n")


_TLTK_MATCHED = ("16. Austin PC. Balance diagnostics for comparing the distribution of baseline covariates between "
                 "treatment groups in propensity-score matched samples. Stat Med. 2009;28(25):3083-107. "
                 "PMID: 19757444.")
_IPTW_PP = "Hai nhóm được cân bằng bằng trọng số nghịch đảo điểm xu hướng (ATE)."


def test_k17_ghep_cap_chi_trong_tltk_khong_kich_hoat_6b():
    import kiem_chuan_de_cuong_theo_muc as K

    md = _de_cuong_k17(_IPTW_PP, _TLTK_MATCHED)
    assert not K.dieu_kien(K.GHEP_CAP, md)
    kq = {r.ma: r.trang_thai for r in K.doi_chieu(md, "cohort")["ket_qua"] if r.chuan == "STROBE 2007"}
    assert kq["6b"] == "khong_ap_dung"
    # văn bản bỏ đúng khối tham khảo, giữ phương pháp và phụ lục
    con = K.van_bo_tai_lieu_tham_khao(md)
    assert "matched" not in con and _IPTW_PP in con and "PHỤ LỤC A" in con


def test_k17_ghep_cap_o_phuong_phap_van_kich_hoat_6b():
    import kiem_chuan_de_cuong_theo_muc as K

    md = _de_cuong_k17("Mỗi người phơi nhiễm được ghép cặp theo tuổi và giới với một người không phơi nhiễm.",
                       _TLTK_MATCHED)
    assert K.dieu_kien(K.GHEP_CAP, md)
    kq = {r.ma: r.trang_thai for r in K.doi_chieu(md, "cohort")["ket_qua"] if r.chuan == "STROBE 2007"}
    assert kq["6b"] != "khong_ap_dung"


def test_k17_chuan_dieu_kien_khong_doc_tltk():
    import kiem_chuan_de_cuong_theo_muc as K

    tltk = "3. Nguyễn A. Chất lượng hồ sơ bệnh án tại bệnh viện tuyến tỉnh. Tạp chí Y học. 2020."
    chi_tltk = {c for c, _ in K.chuan_ap_dung("cohort", _de_cuong_k17(_IPTW_PP, tltk))}
    assert "RECORD 2015" not in chi_tltk
    o_pp = {c for c, _ in K.chuan_ap_dung("cohort", _de_cuong_k17(_IPTW_PP + " Dữ liệu trích xuất từ hồ sơ bệnh án.",
                                                                     tltk))}
    assert "RECORD 2015" in o_pp


def test_k17_dieu_kien_ham_khong_doc_tltk(monkeypatch):
    import kiem_chuan_de_cuong_theo_muc as K

    monkeypatch.setitem(K.DIEU_KIEN_HAM, "thu_tltk", lambda v: "matched samples" in v)
    assert not K.dieu_kien("§thu_tltk", _de_cuong_k17(_IPTW_PP, _TLTK_MATCHED))
    assert K.dieu_kien("§thu_tltk", _de_cuong_k17(_IPTW_PP + " Có matched samples.", _TLTK_MATCHED))


# ─────────── dữ liệu giả lập IPTW cho các ca G6.5/G7 dưới (cùng mô hình với bộ test bộ máy) ───────────
_TS_IPTW = {"outcome": "y", "nhom": "t", "covariates": ["x1", "x2", "x3"]}
_TS_IPTW_NP_ATT = {**_TS_IPTW, "kieu_ket_cuc": "nhi_phan", "uoc_luong": "ATT"}


def _sinh_iptw(n: int, hat: int, nhi_phan: bool = False) -> list:
    """Nhiễu do chỉ định: x1 ~ N(60, 10), x2 ~ Bernoulli(0,4), x3 ~ N(0, 1) cùng tác động lên nhóm và kết cục. Dữ liệu
    GIẢ LẬP — không PII."""
    import numpy as np

    rng = np.random.default_rng(hat)
    x1, x2, x3 = rng.normal(60, 10, n), (rng.random(n) < 0.4).astype(float), rng.normal(0, 1, n)
    t = (rng.random(n) < 1 / (1 + np.exp(-(-0.5 + 0.04 * (x1 - 60) + 0.8 * x2 - 0.5 * x3)))).astype(int)
    if nhi_phan:
        y = (rng.random(n) < 1 / (1 + np.exp(-(-1.0 + 0.5 * t + 0.03 * (x1 - 60) + 0.6 * x2 + 0.3 * x3)))).astype(int)
    else:
        y = 5 + 1.2 * t + 0.05 * (x1 - 60) + 0.7 * x2 + 0.4 * x3 + rng.normal(0, 1.5, n)
    return [{"t": int(t[i]), "y": (int(y[i]) if nhi_phan else float(y[i])), "x1": float(x1[i]), "x2": int(x2[i]),
             "x3": float(x3[i])} for i in range(n)]


# ─────────── G6.5: hiệu nguy cơ theo điểm phần trăm có mặt trong tệp kết quả (06/12/2026) ───────────
def test_ket_qua_iptw_in_hieu_nguy_co_diem_phan_tram():
    import phan_tich_thiet_ke_dac_thu as P

    kq = P.tinh("diem_xu_huong", _sinh_iptw(400, 2, nhi_phan=True), _TS_IPTW_NP_ATT)
    rd = kq["hieu_qua"]["rd"]
    md = P.md_ket_qua("S", "G6", "diem_xu_huong", kq, None)

    def so2(v):
        return f"{100 * v:.2f}".replace(".", ",")

    assert (f"- Hiệu nguy cơ theo điểm phần trăm: {so2(rd['uoc'])} (KTC 95% {so2(rd['ci_95'][0])} đến "
            f"{so2(rd['ci_95'][1])})") in md
    # bảng diễn giải làm tròn 1 chữ số lẻ theo điểm % — số đó phải nằm trong nguồn theo luật G6.5
    import dien_giai_ket_qua as DG

    assert DG._co_trong_nguon(round(100 * rd["uoc"], 1), 1, md)
    lien_tuc = P.md_ket_qua("S", "G6", "diem_xu_huong", P.tinh("diem_xu_huong", _sinh_iptw(40, 6), _TS_IPTW), None)
    assert "điểm phần trăm" not in lien_tuc


# ─────────── G7: khối kết quả IPTW của bản thảo (06/12/2026) ───────────
def _tom_tat_iptw(ts: dict) -> dict:
    import phan_tich_thiet_ke_dac_thu as P

    kq = P.tinh("diem_xu_huong", _sinh_iptw(400, 2, nhi_phan=ts.get("kieu_ket_cuc") == "nhi_phan"), ts)
    return {"loai_dac_thu": "diem_xu_huong", "dac_thu": kq, "n_total": kq["n"]}


def test_khoi_g7_iptw_chep_nguyen_van_va_qua_tu_kiem():
    import json

    import run_g7_auto as G7

    tt = _tom_tat_iptw(_TS_IPTW_NP_ATT)
    van = "\n".join(G7._khoi_dac_thu_g6("diem_xu_huong", tt["dac_thu"], "G6_analysis_summary.json",
                                         chinh="diem_xu_huong"))
    kq = tt["dac_thu"]
    rd = kq["hieu_qua"]["rd"]
    assert "hiệu ứng trung bình trên nhóm được điều trị (ATT)" in van
    assert f"Ước lượng chính — phân tích chính theo SAP: hiệu nguy cơ có trọng số (ATT) = {G7._so_g6(rd['uoc'])}" in van
    for k in ("rr", "or"):
        h = kq["hieu_qua"][k]
        assert f"| {G7._so_g6(h['ty_so'])} | {G7._ci_g6(h['ty_so_ci_95'])} |" in van
    for x in kq["can_bang"]:
        assert f"| `{x['bien']}` | {G7._so_g6(x['smd_truoc'])} | {G7._so_g6(x['smd_sau'])} |" in van
    assert "cỡ mẫu hiệu dụng (Kish)" in van and "SAP đã khoá" in van and "`x1`, `x2`, `x3`" in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []


def test_khoi_g7_iptw_lien_tuc_chi_hieu_trung_binh_va_khong_nhan_chinh_khi_khac_luot():
    import run_g7_auto as G7

    tt = _tom_tat_iptw(_TS_IPTW)
    van = "\n".join(G7._khoi_dac_thu_g6("diem_xu_huong", tt["dac_thu"], "x.json", chinh=None))
    assert "| Hiệu trung bình |" in van and "Tỷ số nguy cơ" not in van and "Trung bình kết cục có trọng số" in van
    assert "phân tích chính theo SAP" not in van


def test_khoi_g7_iptw_neu_ro_bien_hieu_chinh_strobe_16a():
    import re

    import run_g7_auto as G7
    import tieu_chi_ban_thao as K18

    yt = {y.ten: y.mau for y in K18._GHI_DE[("STROBE 2007", "16a")]["yeu_to"]}
    tt = _tom_tat_iptw(_TS_IPTW_NP_ATT)
    van = "\n".join(G7._khoi_dac_thu_g6("diem_xu_huong", tt["dac_thu"], "G6_analysis_summary.json",
                                         chinh="diem_xu_huong"))
    for ten in ("ước lượng hiệu chỉnh", "khoảng tin cậy", "biến được hiệu chỉnh"):
        assert re.search(yt[ten], van, re.I), ten


def test_phan_tich_chinh_g6_iptw_doi_bien_hiep_bien_va_uoc_luong_dich():
    import run_g7_auto as G7

    tt = _tom_tat_iptw(_TS_IPTW_NP_ATT)
    dac_ta = {"loai_dac_thu": "diem_xu_huong", "outcome": "y", "nhom": "t", "covariates": ["x1", "x2", "x3"],
              "uoc_luong": "ATT"}
    assert G7._phan_tich_chinh_g6(tt, dac_ta) == "diem_xu_huong"
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "uoc_luong": "ATE"}) is None  # lượt độ nhạy khác ước lượng đích
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "covariates": ["x1"]}) is None
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "outcome": "khac"}) is None
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "nhom": "khac"}) is None


# ─────────── G7 §1 tuyển chọn: số người từ 5 chữ số nhóm nghìn theo K11 (06/12/2026) ───────────
def test_khoi_tuyen_chon_g7_nhom_nghin_k11():
    import kiem_de_cuong_nop_hoi_dong as KN
    import run_g7_auto as G7

    k = {"nhanh": {
        "": [{"buoc": "Hồ sơ trong khung chọn mẫu", "loai": "chinh", "n": 10087},
             {"buoc": "Không đủ tiêu chuẩn lựa chọn", "loai": "loai", "n": 12171,
              "ly_do": [{"ly_do": "Không đạt tiêu chuẩn lựa chọn", "n": 10876},
                        {"ly_do": "Thiếu dữ liệu", "n": 1295}]}],
        "Dùng PPI": [{"buoc": "Đưa vào phân tích", "loai": "chinh", "n": 11885}],
        "Không dùng": [{"buoc": "Đưa vào phân tích", "loai": "chinh", "n": 4397}]}}
    van = "\n".join(G7.khoi_tuyen_chon_g7(k, "cohort"))
    for x in ("Hồ sơ trong khung chọn mẫu: 10.087 người.", "Không đủ tiêu chuẩn lựa chọn: 12.171 người",
              "(10.876)", "(1295)", "16.282 người được đưa vào phân tích (11.885 người ở nhóm dùng PPI, 4397 người"):
        assert x in van, x
    assert KN.loi_k11(van) == []
    rct = "\n".join(G7.khoi_tuyen_chon_g7({"nhanh": {"": [{"buoc": "Sàng lọc", "loai": "chinh", "n": 20500}],
                                                      "A": [{"buoc": "Phân bổ", "loai": "chinh", "n": 10250}],
                                                      "B": [{"buoc": "Phân bổ", "loai": "chinh", "n": 10250}]}},
                                           "rct"))
    assert "20.500 người được phân bổ ngẫu nhiên: 10.250 người vào nhóm A và 10.250 người vào nhóm B" in rct
    tq = "\n".join(G7.khoi_tuyen_chon_g7({"nhanh": {"": [{"buoc": "Bản ghi xác định", "loai": "chinh", "n": 15320},
                                                         {"buoc": "Đưa vào", "loai": "chinh", "n": 12}]}}, "sr_ma"))
    assert "Xác định được 15.320 bản ghi qua tìm kiếm; 12 nghiên cứu được đưa vào tổng quan." in tq


# ─────────── STROBE 15: kết cục thô (chưa trọng số) theo nhóm từ bộ máy tới G7 (06/12/2026) ───────────
def test_ket_cuc_tho_iptw_dung_dem_tay_va_toi_g7_strobe_15():
    import json
    import re

    import phan_tich_thiet_ke_dac_thu as P
    import run_g7_auto as G7
    import tieu_chi_ban_thao as K18

    hang = _sinh_iptw(400, 2, nhi_phan=True)
    kq = P.tinh("diem_xu_huong", hang, _TS_IPTW_NP_ATT)
    for g in ("0", "1"):
        nhom = [r["y"] for r in hang if r["t"] == int(g)]
        th = kq["ket_cuc_tho"][g]
        assert (th["n"], th["bien_co"]) == (len(nhom), sum(nhom)) and abs(th["ty_le"] - sum(nhom) / len(nhom)) < 1e-15
    md = P.md_ket_qua("S", "G6", "diem_xu_huong", kq, None)
    t0, t1 = kq["ket_cuc_tho"]["0"], kq["ket_cuc_tho"]["1"]
    assert f"- Kết cục thô (chưa trọng số): nhóm 0 {t0['bien_co']}/{t0['n']} (" in md
    van = "\n".join(G7._khoi_dac_thu_g6("diem_xu_huong", kq, "G6_analysis_summary.json", chinh="diem_xu_huong"))
    assert (f"Số biến cố quan sát (thô, chưa trọng số): nhóm 0: {t0['bien_co']}/{t0['n']} ({G7._pt_g6(t0['ty_le'])}); "
            f"nhóm 1: {t1['bien_co']}/{t1['n']} ({G7._pt_g6(t1['ty_le'])})") in van
    yt = {y.ten: y.mau for y in K18._GHI_DE[("STROBE 2007", "15", "thuan_tap")]["yeu_to"]}
    assert re.search(yt["số biến cố/chỉ số theo thời gian"], van, re.I)
    tt = {"loai_dac_thu": "diem_xu_huong", "dac_thu": kq, "n_total": kq["n"]}
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []
    # liên tục: trung bình (độ lệch chuẩn) thô theo nhóm
    hl = _sinh_iptw(300, 4)
    kl = P.tinh("diem_xu_huong", hl, _TS_IPTW)
    import statistics as st

    y0 = [r["y"] for r in hl if r["t"] == 0]
    assert abs(kl["ket_cuc_tho"]["0"]["trung_binh"] - st.fmean(y0)) < 1e-12
    assert abs(kl["ket_cuc_tho"]["0"]["do_lech_chuan"] - st.stdev(y0)) < 1e-12
    vl = "\n".join(G7._khoi_dac_thu_g6("diem_xu_huong", kl, "x.json", chinh=None))
    assert "Kết cục thô (chưa trọng số): nhóm 0: trung bình " in vl and "độ lệch chuẩn" in vl


def test_md_iptw_tom_tat_cu_thieu_ket_cuc_tho_khong_bia():
    import phan_tich_thiet_ke_dac_thu as P

    kq = P.tinh("diem_xu_huong", _sinh_iptw(200, 3, nhi_phan=True), _TS_IPTW_NP_ATT)
    kq.pop("ket_cuc_tho")
    assert "Kết cục thô (chưa trọng số): tóm tắt G6 không có" in P.md_ket_qua("S", "G6", "diem_xu_huong", kq, None)
