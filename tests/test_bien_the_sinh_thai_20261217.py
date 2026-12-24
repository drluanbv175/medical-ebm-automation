"""Biến thể NGHIÊN CỨU SINH THÁI — ecological (17/12/2026, phạm vi mọi loại nghiên cứu, loại 11/23).

Sổ phạm vi (`config/pham_vi_loai_nghien_cuu.json`) ghi «nghiên cứu sinh thái» là loại chưa có đường trong chuỗi G0–G10,
mã chuỗi dự kiến cắt ngang. Đơn vị phân tích là KHU VỰC (dữ liệu gộp): số ca quan sát của khu vực so với số ca KỲ VỌNG
chuẩn hoá gián tiếp theo tuổi–giới, liên quan với mức phơi nhiễm của khu vực (Morgenstern 1995, PMID 7639884) ⇒ bộ máy
RIÊNG `mo_hinh_sinh_thai.py` (nhị thức âm NB2, offset log số ca kỳ vọng), họ SAP «sinh_thai». Mỗi test khoá một hành vi:

  · mục sổ: mã chuỗi cắt ngang, cỡ mẫu RIÊNG có bộ tính, 6 mục, nguồn đã tra; bí danh; KHÔNG vào tập ICMJE;
  · bộ tính: thông tin Fisher khớp dạng đóng (Poisson) và tích phân số ĐỘC LẬP (quá phân tán); lực khớp mô phỏng độc
    lập; số khu vực là số nhỏ nhất đạt lực; n khai thiếu lực ⇒ lỗi;
  · bộ máy: khớp số tham chiếu R `MASS::glm.nb` + glm Poisson/quasipoisson + VIF + SMR theo quantile(type = 7) — tính
    độc lập, không cần Rscript; hàm R của G6 khớp Python (khi có Rscript); từ chối dữ liệu sai;
  · G6: cổng nhận họ «sinh_thai» trên dòng thi hành; G6 DỪNG khi thiếu vai ma trận hay Δ ở G1; kiểm giả định;
  · hợp đồng SAP: §4 của biến thể chỉ ra họ «sinh_thai»; ba phương pháp ngoài phạm vi được nhận diện;
  · G7: khối kết quả có SMR theo tam phân vị, phân tích bổ sung, lưu ý ngụy biện sinh thái;
  · bộ sinh giả lập tìm lại tỷ số tỷ suất; kịch bản kế thừa cắt ngang mô tả không đổi gốc; sổ phạm vi đo trọn vòng.
"""
from __future__ import annotations

import csv
import math
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CM  # noqa: E402
import g6_quality_gate as Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_sinh_thai as M  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402
import run_g6_auto as G6  # noqa: E402

ST = "ecological"
_KB = BTK.kich_ban_kho()
KB_ST = _KB["cat_ngang_sinh_thai"]
RIENG = ["don_vi_khu_vuc", "phoi_nhiem_khu_vuc", "ket_cuc_ky_vong", "hiep_bien_khu_vuc", "nguy_bien_sinh_thai",
         "phan_tich_sinh_thai"]


def _goc() -> dict:
    import gia_lap_dinh_ky as GLD  # noqa: PLC0415

    return GLD.KICH_BAN["cat_ngang_mo_ta"]


def _meta(kb: dict) -> dict:
    return {"gate_params": {"G1": {"design": "cross_sectional", BT.KHOA_G1: kb["pi"]["G1"]["bien_the_thiet_ke"]}}}


def _mau_tham_chieu() -> list:
    """120 khu vực sinh tất định bằng random.Random(17): số ca kỳ vọng = dân số × 3 năm × 0,0133; phơi nhiễm ~ N(20,
    12²) cắt [1; 60]; một hiệp biến tương quan nhẹ với phơi nhiễm; tỷ số tỷ suất sinh 1,3 mỗi 10 đơn vị; quá phân tán
    gamma (α = 0,05); số ca rút theo Poisson bằng phép nghịch đảo."""
    rd = random.Random(17)
    b1 = math.log(1.3) / 10
    hang = []
    for _ in range(120):
        e = round(rd.randint(800, 2500) * 3 * 0.0133, 2)
        x = round(min(60.0, max(1.0, rd.gauss(20, 12))), 1)
        h = round(rd.gauss(5 + 0.05 * (x - 20), 2), 1)
        lam = e * math.exp(b1 * (x - 20) + 0.03 * (h - 5)) * rd.gammavariate(1 / 0.05, 0.05)
        k, p = 0, math.exp(-lam)
        s, u = p, rd.random()
        while u > s:
            k += 1
            p *= lam / k
            s += p
        hang.append({"so_ca": k, "ky_vong": e, "pt": x, "hb": h})
    return hang


# ═══════════════════════════════════ sổ biến thể
def test_sinh_thai_ma_chuoi_cat_ngang_co_bo_tinh_va_sau_muc():
    st = BT.BIEN_THE[ST]
    assert st["ma_chuoi"] == ("cross_sectional",) and st["co_mau"] == "rieng"
    assert ST in CM.BIEN_THE_CO_BO_TINH
    assert [k for k, _ in st["muc"]] == RIENG
    assert {c[2] for c in st["nguon_co_mau"]} == {"16817148", "9699234"}
    assert {c[2] for c in st["nguon_phuong_phap"]} == {"7639884", "8178788", "21940800", "7501743"}
    assert st["danh_gia_sai_lech"][0].startswith("ROBINS-E (PMID 38555664)")
    assert st["thiet_ke_hinh"] == st["mau_so_do_luong"] == "sinh_thai"
    assert st["chuan_bao_cao"] == ()  # báo cáo theo STROBE 2007 của mã chuỗi — không có chuẩn riêng (Dufault 2011)


@pytest.mark.parametrize("pin", ["ecological", "sinh_thai", "nghien_cuu_sinh_thai", "ecologic", "ecological_study",
                                 "ecologic_study", "cat_ngang_sinh_thai"])
def test_bi_danh_sinh_thai(pin):
    assert BT.goi_y_tu_pin(pin) == (ST, "cross_sectional")


def test_sinh_thai_khong_vao_tap_icmje():
    """Quan sát trên dữ liệu gộp: không phân bổ can thiệp ⇒ không phải thử nghiệm lâm sàng theo ICMJE."""
    assert ST not in BT.BIEN_THE_CAN_KHAI_ICMJE and ST not in BT.BIEN_THE_THU_NGHIEM_ICMJE


def test_khoi_kich_ban_dat_va_thieu_muc_thi_bao():
    assert BT.kiem(_meta(KB_ST)) == []
    k = dict(KB_ST["pi"]["G1"]["bien_the_thiet_ke"])
    for khoa in ("ket_cuc_ky_vong", "nguy_bien_sinh_thai"):
        k2 = {x: v for x, v in k.items() if x != khoa}
        loi = BT.kiem({"gate_params": {"G1": {"design": "cross_sectional", BT.KHOA_G1: k2}}})
        assert any(f"thiếu «{khoa}»" in x for x in loi), (khoa, loi)


# ═══════════════════════════════════ bộ tính cỡ mẫu (Lyles 2007; Hsieh 1998)
def test_thong_tin_khop_dang_dong_va_tich_phan_doc_lap():
    """α = 0: I₁₁ = E·σ²·exp(β₁²σ²/2) (dạng đóng); α > 0: khớp tích phân thích nghi scipy.integrate.quad trên mật độ
    chuẩn trên ±40σ (phần đuôi bỏ đi < 1e-300) — một cách tính KHÁC lưới hình thang của bộ tính."""
    from scipy import integrate  # noqa: PLC0415

    for rr, d, sx, e in ((1.031, 10, 12, 60), (1.5, 1, 0.8, 5), (0.7, 5, 6, 200)):
        b = math.log(rr) / d
        assert CM.thong_tin_sinh_thai(rr, d, sx, e) == pytest.approx(e * sx * sx * math.exp(b * b * sx * sx / 2),
                                                                      rel=1e-7)
        for a in (0.02, 0.5):
            def mom(k, b=b, sx=sx, e=e, a=a):
                def f(x):
                    mu = e * math.exp(b * x)
                    return x ** k * mu / (1 + a * mu) * math.exp(-x * x / (2 * sx * sx)) / (sx * math.sqrt(2 * math.pi))
                return integrate.quad(f, -40 * sx, 40 * sx, epsabs=0, epsrel=1e-10, limit=200)[0]

            i11 = mom(2) - mom(1) ** 2 / mom(0)
            assert CM.thong_tin_sinh_thai(rr, d, sx, e, a) == pytest.approx(i11, rel=1e-6)


def _luc_mo_phong(n: int, rr: float, d: float, sx: float, e: float, so_lan: int, hat: int) -> float:
    """Lực ĐỘC LẬP (α = 0): mỗi lần rút n khu vực, x ~ N(0, σ²), O ~ Poisson(E·exp(β₁x)), khớp Poisson offset log E
    bằng Newton–Raphson (vector hoá theo lần lặp) rồi kiểm định Wald hai phía trên β₁."""
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(hat)
    b = math.log(rr) / d
    x = rng.normal(0, sx, (so_lan, n))
    y = rng.poisson(e * np.exp(b * x))
    b0, b1 = np.log(y.mean(axis=1) / e), np.zeros(so_lan)
    for _ in range(30):
        mu = e * np.exp(b0[:, None] + b1[:, None] * x)
        g0, g1 = (y - mu).sum(1), ((y - mu) * x).sum(1)
        i00, i01, i11 = mu.sum(1), (mu * x).sum(1), (mu * x * x).sum(1)
        det = i00 * i11 - i01 * i01
        b0, b1 = b0 + (i11 * g0 - i01 * g1) / det, b1 + (i00 * g1 - i01 * g0) / det
    mu = e * np.exp(b0[:, None] + b1[:, None] * x)
    i00, i01, i11 = mu.sum(1), (mu * x).sum(1), (mu * x * x).sum(1)
    se = np.sqrt(i00 / (i00 * i11 - i01 * i01))
    return float(np.mean(np.abs(b1 / se) > 1.959963984540054))


def test_luc_khop_mo_phong_doc_lap():
    kq = CM.co_mau_sinh_thai(1.031, 10, 12, 60)
    assert kq["n"] == 98
    assert kq["luc"] == pytest.approx(_luc_mo_phong(98, 1.031, 10, 12, 60, 4000, 20261217), abs=0.025)
    # tỷ số tỷ suất < 1 cùng độ lớn log ⇒ lực gần bằng (thông tin chỉ phụ thuộc β₁²)
    assert CM.luc_sinh_thai(98, 1 / 1.031, 10, 12, 60) == pytest.approx(kq["luc"], abs=1e-9)


def test_so_khu_vuc_la_so_nho_nhat_dat_luc():
    kq = CM.co_mau_sinh_thai(1.031, 10, 12, 60, 0.02, 0.25)
    assert kq["n"] == 287
    assert kq["luc"] >= 0.80 > CM.luc_sinh_thai(286, 1.031, 10, 12, 60, 0.02, 0.25)
    # quá phân tán và hiệp biến đều làm cần nhiều khu vực hơn
    assert CM.co_mau_sinh_thai(1.031, 10, 12, 60, 0.02)["n"] > 98
    assert CM.co_mau_sinh_thai(1.031, 10, 12, 60, 0.0, 0.25)["n"] == math.ceil(97.40281350211359 / 0.75)
    for sai in ({"rr": 1.0}, {"sd_x": 0}, {"ky_vong": -1}, {"qua_phan_tan": -0.1}, {"r2": 1.0}):
        ts = {"rr": 1.031, "delta": 10, "sd_x": 12, "ky_vong": 60, "qua_phan_tan": 0.0, "r2": 0.0} | sai
        with pytest.raises(ValueError):
            CM.co_mau_sinh_thai(ts["rr"], ts["delta"], ts["sd_x"], ts["ky_vong"], ts["qua_phan_tan"], ts["r2"])
    cm = KB_ST["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]
    assert BT._kiem_bo_tinh(ST, cm) == []
    assert KB_ST["pi"]["G3"]["confirmed_n"] == cm["tham_so"]["n"] == 290
    ts = dict(cm["tham_so"])
    assert CM.tinh(ST, ts)["ket_qua"]["luc"] == pytest.approx(0.8054075943, abs=1e-9)
    loi = CM.tinh(ST, ts | {"n": 250})["loi"]
    assert loi and "cần ≥ 287 khu vực" in loi[0]


# ═══════════════════════════════════ bộ máy
#: Tham chiếu tính 17/12/2026 bằng R 4.6.2 (MASS) trên `_mau_tham_chieu()`: `glm.nb(so_ca ~ pt + hb +
#: offset(log(ky_vong)))`, glm poisson và quasipoisson cùng công thức (epsilon 1e-14), `diag(solve(cor(X)))`, SMR theo
#: `quantile(pt, c(1/3, 2/3), type = 7)`; mô hình thô `glm.nb(so_ca ~ pt + offset(log(ky_vong)))` (β, SE, θ — STROBE
#: 16a). Cài đặt độc lập với bộ máy Python (IRLS + θ hợp lý cực đại của `mo_hinh_nhi_thuc_am`).
THAM_CHIEU_R = {
    "beta": (-0.6942350740, 0.0247715968, 0.0430156027), "se": (0.0629868636, 0.0018104734, 0.0103439929),
    "theta": 26.7988030393, "theta_se": 4.8406203265, "ll": (-502.9347208122, -604.4379857572),
    "qp": (0.0252649511, 0.0017822072, 4.1999369517), "vif": 1.0908246099,
    "smr": (0.7843205697, 1.1645117931, 1.5782673713), "tong": (9348, 8019.47),
    "tho": (0.0266673776, 0.0018517760, 22.6720129754)}


def test_bo_may_khop_tham_chieu_r_glm_nb():
    kq = M.phan_tich(_mau_tham_chieu(), "so_ca", "ky_vong", "pt", 10, ["hb"])
    r = THAM_CHIEU_R
    assert (kq["n"], kq["so_tham_so"]) == (120, 3)
    for k, ten in enumerate(("hang_so", "phoi_nhiem", "hb")):
        assert (kq["he_so"][ten]["uoc"], kq["he_so"][ten]["se"]) == pytest.approx((r["beta"][k], r["se"][k]), abs=1e-8)
    assert kq["theta"]["uoc"] == pytest.approx(r["theta"], abs=1e-7)
    # R dừng vòng xen kẽ θ/β ở giới hạn mặc định («alternation limit reached») — SE của θ lệch ~2e-6 tương đối
    assert kq["theta"]["se"] == pytest.approx(r["theta_se"], rel=1e-5)
    q = kq["qua_phan_tan"]
    assert (q["ll_nb"], q["ll_poisson"]) == pytest.approx(r["ll"], abs=1e-7)
    assert q["lr"] == pytest.approx(2 * (r["ll"][0] - r["ll"][1]), abs=1e-6)
    # α = 0 nằm trên biên ⇒ phân phối trộn ½χ²₀ + ½χ²₁: p = ½·P(χ²₁ > LR), tính từ log hợp lý của R
    from scipy.stats import chi2  # noqa: PLC0415

    # p ở đây ~1e-46: approx mặc định có abs=1e-12 sẽ cho qua mọi p nhỏ ⇒ so TƯƠNG ĐỐI, abs=0 (đột biến ST-MH-LR-BIEN)
    assert q["p"] == pytest.approx(0.5 * chi2.sf(2 * (r["ll"][0] - r["ll"][1]), 1), rel=1e-5, abs=0)
    qp = kq["quasi_poisson"]
    assert (qp["he_so"]["phoi_nhiem"]["uoc"], qp["he_so"]["phoi_nhiem"]["se"], qp["phi"]) == pytest.approx(r["qp"],
                                                                                                         abs=1e-8)
    assert kq["vif"] == pytest.approx({"phoi_nhiem": r["vif"], "hb": r["vif"]}, abs=1e-9)
    assert [kq["tam_phan_vi"][g]["smr"] for g in "123"] == pytest.approx(list(r["smr"]), abs=1e-9)
    assert (kq["tong"]["o"], kq["tong"]["e"]) == pytest.approx(r["tong"], abs=1e-9)
    # tỷ số tỷ suất mỗi Δ = 10 đơn vị = exp(10·β₁); KTC Wald trên thang log
    rr = kq["rr"]
    assert rr["uoc"] == pytest.approx(math.exp(10 * r["beta"][1]), rel=1e-8)
    assert rr["ci_95"] == pytest.approx([math.exp(10 * (r["beta"][1] + s * 1.959963984540054 * r["se"][1]))
                                         for s in (-1, 1)], rel=1e-7)
    # ước lượng thô (STROBE 16a): chỉ phơi nhiễm, cùng offset — khớp glm.nb thô của R
    h0 = kq["tho"]["he_so"]["phoi_nhiem"]
    assert (h0["uoc"], h0["se"]) == pytest.approx(r["tho"][:2], abs=1e-8)
    assert kq["tho"]["theta"] == pytest.approx(r["tho"][2], abs=1e-6)
    assert kq["tho"]["rr"]["uoc"] == pytest.approx(math.exp(10 * r["tho"][0]), rel=1e-8)
    # không hiệp biến ⇒ ước lượng chính đã là ước lượng thô
    assert M.phan_tich(_mau_tham_chieu(), "so_ca", "ky_vong", "pt", 10)["tho"] is None
    so = M.so_doi_chieu(kq)
    assert (so["tho_b_phoi_nhiem_uoc"], so["tho_theta_uoc"]) == pytest.approx((r["tho"][0], r["tho"][2]), abs=1e-6)
    assert {"tho_b_phoi_nhiem_uoc", "tho_b_phoi_nhiem_se", "tho_theta_uoc"} <= set(
        M.ten_khoa_doi_chieu({"covariates": ["hb"]}))
    assert not any(k.startswith("tho_") for k in M.ten_khoa_doi_chieu({}))
    assert not any(k.startswith("tho_") for k in M.khoa_spss(so))  # SPSS không chạy mô hình thô — chỉ R kiểm
    assert kq["canh_bao"] == [] and "ngụy biện sinh thái" in kq["luu_y"]
    # câu phương pháp đi thẳng vào bản thảo G7 — không viết «α = …» (G7-AUTO-06)
    assert "α" not in kq["phuong_phap"]


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_kiem_cheo_r_khop_so_doi_chieu_ke_ca_uoc_luong_tho(tmp_path):
    """Kịch bản R kiểm chéo của G6 (`phan_tich_thiet_ke_dac_thu.kich_ban_r`, loại sinh_thai) chạy THẬT: mọi khoá đối
    chiếu — gồm mô hình thô (STROBE 16a) — khớp bộ máy Python."""
    import phan_tich_thiet_ke_dac_thu as PTD  # noqa: PLC0415

    mau = _mau_tham_chieu()
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ts = {"outcome": "so_ca", "ky_vong": "ky_vong", "phoi_nhiem": "pt", "delta": 10, "covariates": ["hb"]}
    (tmp_path / "r.R").write_text(PTD.kich_ban_r("sinh_thai", ts, tmp_path / "d.csv", tmp_path / "r.txt"),
                                  encoding="utf-8", newline="\n")
    subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True)
    r = dict(x.split("=", 1) for x in (tmp_path / "r.txt").read_text(encoding="utf-8").split())
    py = M.so_doi_chieu(M.phan_tich(mau, "so_ca", "ky_vong", "pt", 10, ["hb"]))
    assert set(M.ten_khoa_doi_chieu(ts)) <= set(r) and {"tho_b_phoi_nhiem_uoc", "tho_theta_uoc"} <= set(py)
    for k in M.ten_khoa_doi_chieu(ts):
        assert float(r[k]) == pytest.approx(py[k], rel=1e-5, abs=1e-8), k


def test_bo_may_tu_choi_du_lieu_sai():
    mau = _mau_tham_chieu()
    ph = ("so_ca", "ky_vong", "pt", 10, ["hb"])
    for sai, khop in (({"so_ca": -1}, "số nguyên ≥ 0"), ({"so_ca": 2.5}, "số nguyên ≥ 0"),
                      ({"ky_vong": 0}, "phải > 0"), ({"pt": "abc"}, "không phải số")):
        with pytest.raises(M.TuChoi, match=khop):
            M.phan_tich([*mau[:-1], {**mau[-1], **sai}], *ph)
    with pytest.raises(M.TuChoi, match="Δ"):
        M.phan_tich(mau, "so_ca", "ky_vong", "pt", 0, ["hb"])
    with pytest.raises(M.TuChoi, match="không đổi giữa các khu vực"):
        M.phan_tich([{**r, "pt": 5} for r in mau], *ph)
    with pytest.raises(M.TuChoi, match="vai trùng"):
        M.phan_tich(mau, "so_ca", "ky_vong", "pt", 10, ["pt"])
    with pytest.raises(M.TuChoi, match="khoá dành riêng"):
        M.phan_tich([{**r, "phoi_nhiem": r["hb"]} for r in mau], "so_ca", "ky_vong", "pt", 10, ["phoi_nhiem"])
    with pytest.raises(M.TuChoi, match="khu vực cho"):
        M.phan_tich(mau[:4], *ph)


def test_kich_ban_r_mo_hinh_tho_dung_cong_thuc_khong_can_rscript():
    """Máy CI không có Rscript ⇒ test chạy R thật bị bỏ qua. Chốt này soi THẲNG dòng thi hành của kịch bản R: mô hình
    thô (STROBE 16a) giữ phơi nhiễm và offset, đọc hàng 2 (phơi nhiễm); không hiệp biến thì không chạy mô hình thô."""
    ts = {"outcome": "so_ca", "ky_vong": "ky_vong", "phoi_nhiem": "pt", "delta": 10, "covariates": ["hb"]}
    dong = [x for x in M.kich_ban_r(ts).splitlines() if x.startswith("m0 <- glm.nb(")]
    assert len(dong) == 1
    assert dong[0].split("glm.nb(", 1)[1].split(", data", 1)[0] == "st_y ~ st_x + offset(log(st_E))"
    assert 'ghi("tho_b_phoi_nhiem_uoc", s0[2, 1])' in M.kich_ban_r(ts)
    assert not [x for x in M.kich_ban_r({**ts, "covariates": []}).splitlines() if x.startswith("m0 <- ")]


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="cần Rscript")
def test_ham_r_g6_khop_python(tmp_path):
    """Hàm R G6 chép vào 00_setup.R (`sinh_thai_nb`) cho tỷ số tỷ suất, KTC, quasi-Poisson, θ, LR và SMR như bộ máy."""
    mau = _mau_tham_chieu()
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mau[0]))
        w.writeheader()
        w.writerows(mau)
    ma_r = G6.HAM_R_SINH_THAI + (
        f'df <- read.csv("{(tmp_path / "d.csv").as_posix()}")\n'
        'k <- suppressWarnings(sinh_thai_nb(df, "so_ca", "ky_vong", "pt", 10, c("hb")))\n'
        'cat(k$n, sprintf("%.10f", c(k$rr, k$ci, k$rr_qp, k$ci_qp, k$theta, k$lr, k$smr)), "\\n")\n')
    (tmp_path / "r.R").write_text(ma_r, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "r.R")], capture_output=True, text=True, check=True).stdout.split()
    py = M.phan_tich(mau, "so_ca", "ky_vong", "pt", 10, ["hb"])
    assert int(ra[0]) == py["n"]
    mong = [py["rr"]["uoc"], *py["rr"]["ci_95"], py["quasi_poisson"]["rr"]["uoc"], *py["quasi_poisson"]["rr"]["ci_95"],
            py["theta"]["uoc"], py["qua_phan_tan"]["lr"], py["tong"]["smr"]]
    assert [float(x) for x in ra[1:]] == pytest.approx(mong, rel=1e-6)


# ═══════════════════════════════════ G6
def _v(**ghi_de) -> dict:
    v = {"outcome": "so_ca_gay_xuong", "exposure": "pt_ppi_keo_dai", "covariates": ["pt_corticoid", "pt_ho_ngheo"],
         "vai_tro_ma_tran": {"ket_cuc": "so_ca_gay_xuong", "thoi_gian": "so_ca_ky_vong",
                             "phoi_nhiem": "pt_ppi_keo_dai"},
         "all_vars": ["so_ca_gay_xuong", "so_ca_ky_vong", "pt_ppi_keo_dai", "pt_corticoid", "pt_ho_ngheo"],
         "sinh_thai": True}
    v.update(ghi_de)
    return v


def test_cong_g6_nhan_ho_sinh_thai_tren_dong_thi_hanh():
    v = _v(st_ky_vong="so_ca_ky_vong", st_delta=10.0)
    s03 = G6.bat_dong_thi_hanh(G6._r03_sinh_thai_with_vars(v))
    assert Q._ho_mo_hinh_script("\n".join(Q._dong_thi_hanh(s03))) == ["sinh_thai"]
    assert G6.ham_r_setup(v) is G6.HAM_R_SINH_THAI
    assert "sinh_thai" in Q._HO_DAC_THU["sinh_thai"]
    # glm.nb trần trên dữ liệu từng người không được nhận là họ «sinh_thai»
    assert "sinh_thai" not in Q._ho_mo_hinh_script("m <- MASS::glm.nb(y ~ x + offset(log(t)), data = df)")


def test_g6_ap_sinh_thai_doc_delta_g1_va_dung_khi_thieu():
    meta = {"gate_params": {"G1": {"bien_the_thiet_ke": KB_ST["pi"]["G1"]["bien_the_thiet_ke"]}}}
    v = _v()
    assert G6.ap_sinh_thai(v, meta) is None
    assert (v["st_ky_vong"], v["st_delta"]) == ("so_ca_ky_vong", 10.0)
    vt = {k: x for k, x in _v()["vai_tro_ma_tran"].items() if k != "thoi_gian"}
    assert "vai «thoi_gian»" in G6.ap_sinh_thai(_v(vai_tro_ma_tran=vt), meta)
    assert "KHÔNG có trong từ điển G5" in G6.ap_sinh_thai(_v(all_vars=["so_ca_gay_xuong"]), meta)
    assert "Δ của tỷ số tỷ suất định trước ở G1" in G6.ap_sinh_thai(_v(), {"gate_params": {"G1": {}}})
    bt0 = dict(meta["gate_params"]["G1"]["bien_the_thiet_ke"])
    bt0["co_mau"] = {**bt0["co_mau"], "tham_so": {**bt0["co_mau"]["tham_so"], "delta": 0}}
    assert "Δ" in G6.ap_sinh_thai(_v(), {"gate_params": {"G1": {"bien_the_thiet_ke": bt0}}})


def _kiem_gd(dt: dict) -> dict:
    return {x["kiem"]: x for x in GD._sinh_thai(dt)}


def test_gia_dinh_qua_phan_tan_vif_va_khu_vuc_moi_tham_so():
    k = _kiem_gd({"qua_phan_tan": {"lr": 203.0, "p": 1e-46}, "theta": {"uoc": 26.8},
                  "vif": {"phoi_nhiem": 1.09, "hb": 1.09}, "n": 120, "so_tham_so": 3})
    assert (k["qua_phan_tan"]["ket_qua"], k["vif"]["ket_qua"]) == ("dat", "dat")
    assert "θ = 26,8" in k["qua_phan_tan"]["gia_tri"] and k["khu_vuc_moi_tham_so"]["ket_qua"] == "thong_tin"
    k = _kiem_gd({"qua_phan_tan": {"lr": 0.4, "p": 0.26}, "vif": {"phoi_nhiem": 6.2, "hb": 6.2}})
    assert (k["qua_phan_tan"]["ket_qua"], k["vif"]["ket_qua"]) == ("thong_tin", "vi_pham")
    k = _kiem_gd({"vif": {"phoi_nhiem": 1.0}})
    assert k["qua_phan_tan"]["ket_qua"] == "chua_do" and k["vif"]["ket_qua"] == "dat"
    assert _kiem_gd({})["vif"]["ket_qua"] == "thong_tin"  # không hiệp biến ⇒ mô hình một biến phơi nhiễm


# ═══════════════════════════════════ hợp đồng SAP
def test_sap4_bien_the_chi_ra_ho_sinh_thai_va_ngoai_pham_vi():
    sap4 = BT.BIEN_THE[ST]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"sinh_thai"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    ma = {x["ma"] for x in HD.phuong_phap_ngoai_pham_vi(
        sap4 + ". Mô hình không gian BYM cho tự tương quan giữa khu vực kề nhau; mô hình đa mức với hiệu ứng ngữ "
        "cảnh; chuỗi thời gian theo ngày với trễ phân phối")}
    assert ma == {"sinh_thai_khong_gian", "sinh_thai_da_muc", "sinh_thai_chuoi_thoi_gian"}
    # «phân tích bổ sung quasi-Poisson» của §4 là phân tích phụ viết trong câu — kịch bản phải có mục neo đúng mệnh đề
    menh_de = HD.menh_de_phan_tich_phu("### §4 Phương pháp\n" + sap4 + "\n")
    assert [m for _s, m in menh_de if "quasi-Poisson" in m]
    neo = {x["id"]: x.get("sap_neo") for x in KB_ST["ho_so_tron_vong"]["g6"]}
    assert neo["PP_quasi_poisson"] == "phân tích bổ sung quasi-Poisson" and neo["PP_quasi_poisson"] in sap4


# ═══════════════════════════════════ G7
def test_g7_khoi_ket_qua_tam_phan_vi_va_nguy_bien():
    import run_g7_auto as G7  # noqa: PLC0415

    kq = M.phan_tich(_mau_tham_chieu(), "so_ca", "ky_vong", "pt", 10, ["hb"])
    ra = "\n".join(G7._khoi_sinh_thai_g6(kq, "sap.R", ""))
    assert "120 khu vực phân tích, 3 tham số hồi quy" in ra
    # 24/12/2026: số ca kỳ vọng mang dấu in một chữ số lẻ — bảng từng trộn «2864,9» với «2499,76»
    assert "| 1 | 1.0–19.4 | 40 | 2247 | 2864.9⟦1⟧ |" in ra
    assert "| 2.911 | 2.499,8 |" in G7.hien_so_g6(ra) or "| 2911 | 2499,8 |" in G7.hien_so_g6(ra)
    assert "Phân tích bổ sung quasi-Poisson" in ra and "ngụy biện sinh thái" in ra
    assert "α" not in ra.replace("α của", "")
    # STROBE 2007 mục 16a: biến đã hiệu chỉnh nêu ở dòng ước lượng chính, ước lượng thô đặt cạnh (K18 bản thảo)
    assert "hiệu chỉnh theo hiệp biến khu vực `hb`" in ra and "Ước lượng thô (chưa hiệu chỉnh" in ra
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    for yeu_to in TCB._GHI_DE[("STROBE 2007", "16a")]["yeu_to"]:
        assert re.search(yeu_to.mau, ra, re.IGNORECASE), yeu_to.ten
    # không hiệp biến ⇒ không dòng thô, ghi rõ không hiệp biến
    ra0 = "\n".join(G7._khoi_sinh_thai_g6(M.phan_tich(_mau_tham_chieu(), "so_ca", "ky_vong", "pt", 10), "s.R", ""))
    assert "Ước lượng thô" not in ra0 and "không hiệp biến khu vực" in ra0


def test_de_cuong_nop_va_ban_thao_nhan_ten_thiet_ke_va_don_vi_khu_vuc():
    """K17 STROBE 4/10 và K18 STROBE 1a nhận tên «nghiên cứu sinh thái», cỡ mẫu cuối cùng đếm «khu vực»; đề cương nộp
    nói «khu vực» (không «người») khi G3 tính N theo bộ tính biến thể có đơn vị khu vực."""
    from types import SimpleNamespace  # noqa: PLC0415

    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415
    import sinh_de_cuong_nop_hoi_dong as SD  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    m4 = {y.ten: y.mau for y in K._STROBE_TIEU_CHI[("4", "chung")][3]}
    assert re.search(m4["tên thiết kế"], "Nghiên cứu được thiết kế theo phương pháp nghiên cứu sinh thái", re.I)
    assert re.search(TCB.THIET_KE_QS, "Mức sử dụng thuốc theo xã/phường: nghiên cứu sinh thái", re.I)
    assert not re.search(TCB.THIET_KE_QS, "hệ sinh thái vi khuẩn đường ruột", re.I)  # «sinh thái» trơn không đủ
    m10 = {y.ten: y.mau for y in K._STROBE_TIEU_CHI[("10", "chung")][3]}
    mo_ta = CM.tinh(ST, dict(KB_ST["pi"]["G1"]["bien_the_thiet_ke"]["co_mau"]["tham_so"]))["mo_ta"]
    assert re.search(m10["công thức/phương pháp"], mo_ta) and re.search(m10["cỡ mẫu cuối cùng"], "290 khu vực")
    n = SimpleNamespace(g3cp={"bien_the_co_mau": {"n": 287, "don_vi": "khu_vuc"}})
    assert SD.don_vi_khu_vuc(n)
    assert not SD.don_vi_khu_vuc(SimpleNamespace(g3cp={"bien_the_co_mau": {"n": 287, "don_vi": "nguoi"}}))
    assert not SD.don_vi_khu_vuc(SimpleNamespace(g3cp={"bien_the_co_mau": {"n": 287, "don_vi": "khu_vuc",
                                                                            "loi": ["x"]}}))


def test_g7_khoi_sinh_thai_dlcn_va_gioi_han_nhan_qua():
    """K18 Việt Nam DLCN (phương pháp) và STROBE 2007 mục 20 (giới hạn suy nhân quả, không câu khẳng định nhân quả)."""
    import run_g7_auto as G7  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    meta = {"design_code": "cross_sectional", "gate_params": {"G1": {"bien_the_thiet_ke": {"ma": ST}}}}
    k = G7._khoi_sinh_thai_g7(meta)
    pp, bl = " ".join(k["phuong_phap_3"]), " ".join(k["ban_luan_han_che"])
    assert re.search(TCB.TC.BAO_MAT, pp, re.IGNORECASE)
    assert re.search(TCB.GIOI_HAN_NHAN_QUA, bl, re.IGNORECASE) and not re.search(TCB.CAU_NHAN_QUA, bl, re.IGNORECASE)
    assert G7._khoi_sinh_thai_g7({"design_code": "cross_sectional"}) == {"phuong_phap_3": [], "ban_luan_han_che": []}


# ═══════════════════════════════════ bộ sinh giả lập + kịch bản
def test_bo_sinh_khu_vuc_hop_le_va_tim_lai_ty_so_ty_suat():
    kb = KB_ST
    st = kb["bien_the"]["sinh_thai"]
    hang = GL.sinh_du_lieu(kb["thiet_ke"], kb["bien_so"], kb["pi"]["G3"], 3000, 20261217, kb["bien_the"])
    assert len(hang) == 3000
    assert all(st["dan_min"] <= r["dan_so_60"] <= st["dan_max"] and r["so_ca_ky_vong"] > 0 for r in hang)
    assert all(st["x_min"] <= r["pt_ppi_keo_dai"] <= st["x_max"] for r in hang)
    assert all(isinstance(r["so_ca_gay_xuong"], int) and r["so_ca_gay_xuong"] >= 0 for r in hang)
    kq = M.phan_tich(hang, "so_ca_gay_xuong", "so_ca_ky_vong", "pt_ppi_keo_dai", 10, ["pt_corticoid", "pt_ho_ngheo"])
    lo, hi = kq["rr"]["ci_95"]
    assert lo < st["rr"] < hi and lo > 1.0
    assert 1 / kq["theta"]["uoc"] == pytest.approx(st["qua_phan_tan"], abs=0.01)


def test_kich_ban_ke_thua_cat_ngang_khong_doi_goc():
    goc = _goc()
    assert KB_ST["goc"] == "cat_ngang_mo_ta" and KB_ST["nen_g0_tu"] == "thuan_tap_phoi_nhiem"
    assert KB_ST["id_test"] == "cross_sectional_sinh_thai" and "nghiên cứu sinh thái" in KB_ST["tieu_de"]
    assert KB_ST["thiet_ke"] == KB_ST["pi"]["G1"]["design"] == "cross_sectional"
    assert KB_ST["pi"]["G1"][BT.KHOA_G1]["ma"] == ST
    assert goc["thiet_ke"] == goc["pi"]["G1"]["design"] == "cross_sectional" and BT.KHOA_G1 not in goc["pi"]["G1"]
    assert "confirmed_n" not in goc["pi"]["G3"] or goc["pi"]["G3"]["confirmed_n"] != 290
    assert {b[0] for b in goc["bien_so"]["bo_bien"]}.isdisjoint({"so_ca_gay_xuong", "so_ca_ky_vong", "pt_ppi_keo_dai"})
    hs = KB_ST["ho_so_tron_vong"]
    assert hs["g6"][0]["tham_so"]["loai_dac_thu"] == "sinh_thai"
    assert hs["G2"]["recruitment_mode"] == "RETROSPECTIVE_SECONDARY_DATA" and "registration_registry" not in hs["G2"]
    dg = hs["dien_giai"]
    assert "ý nghĩa thống kê không đồng nghĩa với độ lớn lâm sàng" in dg["muc_2"]
    assert "không suy ra được người dùng PPI có nguy cơ cao hơn" in dg["muc_2"]
    assert "có thể lệch theo cả hai hướng" in dg["muc_4"] and "chỉ khái quát cho" in dg["muc_5"]
    # tiêu chuẩn loại có tuổi phải có ngưỡng số (K20 TN-HL-07); cách chọn khu vực nêu «toàn bộ» (K17 STROBE 6a)
    g1 = KB_ST["pi"]["G1"]
    assert all(re.search(r"\d", t) for t in g1["exclusion_criteria"] if "tuổi" in t)
    assert "toàn bộ xã/phường" in g1["recruitment_strategy"]


def test_doi_chieu_sai_lech_neo_duoc_vao_sap4():
    """Biện pháp «cần phân tích» của mỗi sai lệch G1 có cụm phương pháp của `_NEO_PHAN_TICH` mà SAP §4 của biến thể
    chứa NGUYÊN VĂN — thống kê viên nối được dòng đối chiếu (DC-SAI-LECH SL-05), không «[CẦN §]»."""
    sap4 = BT.BIEN_THE[ST]["phuong_phap_sap4"].casefold()
    bp = next(b["bien_phap"] for b in KB_ST["pi"]["G1"]["bias_controls"] if b["sai_lech"] == "Nhiễu cấp khu vực")
    neo = [c for cum, cach in GL.TronVong._NEO_PHAN_TICH if cum.casefold() in bp.casefold() for c in cach
           if c.casefold() in sap4]
    assert "hiệp biến cấp khu vực định trước" in neo and "hệ số phóng đại phương sai" in neo


def test_so_do_luong_va_nhieu_g10():
    import ve_bieu_do as VB  # noqa: PLC0415

    hop = VB.MAU_SO_DO_LUONG["sinh_thai"]
    assert [h[1] for h in hop] == ["chinh", "loai", "chinh"] and hop[1][0] == "Bị loại khỏi phân tích"
    assert VB.MAU_SO_DO_LUONG_HOI_CUU["sinh_thai"] is VB.MAU_SO_DO_LUONG_BIEN_THE["sinh_thai"] is hop
    meta = {"gate_params": {"G1": {"design": "cross_sectional", BT.KHOA_G1: {"ma": ST}}}}
    assert BT.nhieu_g10(meta).startswith("Hiệp biến cấp khu vực định trước đưa vào mô hình nhị thức âm")
    # SAP §7: «Không áp dụng — …» mở đầu để K17 đọc là phủ định (STROBE 7 không đòi biến điều chỉnh tác động)
    assert BT.tuong_tac_sap7(meta).startswith("Không áp dụng — ")


def test_so_pham_vi_do_sinh_thai_tron_vong():
    x = {r["ma"]: r for r in PV.do(BASE)["loai"]}[ST]
    assert x["trang_thai"] == PV.TRON_VONG, x["ly_do"]
    assert x["kich_ban_dat"] == ["cross_sectional_sinh_thai"]
