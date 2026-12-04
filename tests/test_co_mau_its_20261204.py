"""Bộ tính cỡ mẫu chuỗi thời gian ngắt quãng (ITS) và hồi quy phân đoạn dùng chung G3/G6 (04/12/2026).

Vì sao: biến thể «interrupted_time_series» ở G1 trước đây ⚪ «chưa có bộ tính» — số điểm thời gian do người khai, máy
không kiểm. Nay `tools/hoi_quy_phan_doan.py` (REML-AR(1) + bậc tự do Satterthwaite — Turner 2021, PMID 34454418; mô hình
Bernal 2017, PMID 27283160) là MỘT nguồn cho lực mô phỏng (G1/G3) và phân tích (G6). Mỗi ca khoá một mắt xích đã đo:
khớp R `nlme::gls` + `emmeans`; lực bảo thủ không phóng đại khi kiểm định danh nghĩa phóng khoáng; số điểm lấy từ khối
G1; G3 đếm điểm thời gian, không bù bỏ cuộc. Không gọi mạng. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import bien_the_thiet_ke as BTTK  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import hoi_quy_phan_doan as H  # noqa: E402
import run_g3_auto as G3  # noqa: E402

ITS = "interrupted_time_series"
TS = {"sd": 1, "rho": 0.2, "hieu_ung": 3.5, "he_so": "muc"}

# Chuỗi 24 điểm (12 trước + 12 sau) — đầu vào ĐÚNG như tệp CSV đã chạy qua R 4 (nlme 3.1, emmeans) ngày 04/12/2026:
# gls(y ~ t + x + tx, correlation = corAR1(form = ~ t), method = "REML") + emmeans(mode = "satterthwaite").
CHUOI_R = [12.2394645679, 8.2861743391, 10.1439511484, 9.7854157384, 9.8629754294, 10.1932954657, 8.5580025106,
           9.9254683755, 9.7724274364, 13.9847277476, 12.2212049375, 11.1837306869, 12.5138317879, 12.2761031903,
           11.9786804059, 12.7148031445, 13.9693863319, 13.786262293, 15.0886373909, 14.4827890882, 14.6860962915,
           16.4296497387, 16.1130004443, 15.1286713977]
R_MUC = (0.68374346, 1.15439005, 4.89229039)  # ước lượng, sai số chuẩn, bậc tự do Satterthwaite
R_DOC = (0.21970775, 0.17663285, 2.39954090)
R_PHI = 0.19689410

# Chuỗi 7 điểm (3 trước + 4 sau): bậc tự do thô < 2 ⇒ phải thay bằng 2 (Turner 2021).
CHUOI_NGAN = [12.0409, 7.4443, 10.4181, 9.4322, 9.5474, 9.7844, 7.98]


def _meta_its(truoc: int = 12, sau: int = 12, **ts) -> dict:
    return {"gate_params": {"G1": {"design": "cohort", BTTK.KHOA_G1: {
        "ma": ITS, "so_diem_truoc": truoc, "so_diem_sau": sau, "co_mau": {"tham_so": {**TS, **ts}}}}}}


# ─────────────────────────────────────────────────────────────────────────────────────── hồi quy phân đoạn (G6)
def test_ma_tran_thiet_ke_bernal_2017():
    X = H.ma_tran_thiet_ke(3, 4)
    assert X.tolist() == [[1, 1, 0, 0], [1, 2, 0, 0], [1, 3, 0, 0], [1, 4, 1, 0], [1, 5, 1, 1], [1, 6, 1, 2],
                          [1, 7, 1, 3]]
    with pytest.raises(ValueError, match="EPOC"):
        H.ma_tran_thiet_ke(2, 5)


def test_hoi_quy_phan_doan_khop_r_nlme_emmeans():
    r = H.hoi_quy_phan_doan(CHUOI_R, 12)
    for ten, (uoc, se, df) in (("muc", R_MUC), ("doc", R_DOC)):
        assert math.isclose(r[ten]["uoc"], uoc, rel_tol=1e-6), ten
        assert math.isclose(r[ten]["se"], se, rel_tol=1e-6), ten
        # emmeans lấy Hessian số `apVar` của nlme ⇒ bậc tự do lệch nhỏ; đo được ≤ 0,3 % trên chuỗi này
        assert math.isclose(r[ten]["df_tho"], df, rel_tol=0.02), ten
    assert abs(r["rho"] - R_PHI) < 1e-6
    lo, hi = r["muc"]["CI_95"]
    assert lo < r["muc"]["uoc"] < hi and (r["n_truoc"], r["n_sau"]) == (12, 12)


def test_bac_tu_do_duoi_2_thay_bang_2():
    r = H.hoi_quy_phan_doan(CHUOI_NGAN, 3)
    for ten in ("muc", "doc"):
        assert r[ten]["df_tho"] < 2 and r[ten]["df"] == 2.0, ten


R_SCRIPT = """suppressMessages({library(nlme); library(emmeans)})
d <- read.csv(commandArgs(TRUE)[1]); n0 <- as.integer(commandArgs(TRUE)[2])
f <- gls(y ~ t + x + tx, data = d, correlation = corAR1(form = ~ t), method = "REML")
a <- as.data.frame(summary(pairs(emmeans(f, ~x, at = list(x = c(0, 1), t = n0 + 1, tx = 0), mode = "satterthwaite"),
  reverse = TRUE)))
b <- as.data.frame(summary(pairs(emmeans(f, ~tx, at = list(x = 1, t = n0 + 1, tx = c(0, 1)), mode = "satterthwaite"),
  reverse = TRUE)))
cat(sprintf("%.10f %.10f %.10f %.10f %.10f\\n", a$estimate, a$SE, b$estimate, b$SE,
  coef(f$modelStruct$corStruct, unconstrained = FALSE)))
"""


def _co_r() -> bool:
    if not shutil.which("Rscript"):
        return False
    kq = subprocess.run(["Rscript", "-e", "suppressMessages({library(nlme); library(emmeans)})"],
                        capture_output=True, timeout=120)
    return kq.returncode == 0


@pytest.mark.skipif(not _co_r(), reason="máy không có Rscript + nlme + emmeans")
@pytest.mark.parametrize("n_truoc,n_sau,rho,hat", [(8, 10, 0.5, 1), (20, 16, -0.2, 2), (30, 30, 0.7, 3)])
def test_hoi_quy_phan_doan_khop_r_song(tmp_path, n_truoc, n_sau, rho, hat):
    import numpy as np

    rng = np.random.default_rng(hat)
    n = n_truoc + n_sau
    e = np.zeros(n)
    e[0] = rng.normal() / math.sqrt(1 - rho ** 2)
    for i in range(1, n):
        e[i] = rho * e[i - 1] + rng.normal()
    X = H.ma_tran_thiet_ke(n_truoc, n_sau)
    y = [round(float(v), 8) for v in X @ np.array([10.0, 0.1, 1.5, 0.2]) + e]
    csv = tmp_path / "chuoi.csv"
    csv.write_text("t,x,tx,y\n" + "".join(f"{int(a[1])},{int(a[2])},{int(a[3])},{v!r}\n" for a, v in zip(X, y)),
                   encoding="utf-8", newline="\n")
    rs = tmp_path / "kiem.R"
    rs.write_text(R_SCRIPT, encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(rs), str(csv), str(n_truoc)], capture_output=True, text=True, timeout=120)
    assert ra.returncode == 0, ra.stderr
    muc_r, se_muc_r, doc_r, se_doc_r, phi_r = map(float, ra.stdout.split())
    r = H.hoi_quy_phan_doan(y, n_truoc)
    for py, rv in ((r["muc"]["uoc"], muc_r), (r["muc"]["se"], se_muc_r), (r["doc"]["uoc"], doc_r),
                   (r["doc"]["se"], se_doc_r)):
        assert math.isclose(py, rv, rel_tol=1e-5, abs_tol=1e-7)
    assert abs(r["rho"] - phi_r) < 1e-5


# ─────────────────────────────────────────────────────────────────────────────────────── lực mô phỏng
def test_luc_mo_phong_tat_dinh_va_khong_vuot_luc_danh_nghia():
    a = H.luc_mo_phong.__wrapped__(12, 12, 1.0, 0.2, 3.5, 0.0, "muc", 0.05, 500, H.HAT_MAC_DINH)
    b = H.luc_mo_phong.__wrapped__(12, 12, 1.0, 0.2, 3.5, 0.0, "muc", 0.05, 500, H.HAT_MAC_DINH)
    assert a == b
    assert a["luc"] <= a["luc_danh_nghia"]
    c = H.luc_mo_phong.__wrapped__(12, 24, 1.0, 0.2, 0.0, 0.35, "doc", 0.05, 500, H.HAT_MAC_DINH)
    assert c["alpha_thuc"] <= 0.05 and not c["hieu_chinh_kich_thuoc"] and c["luc"] == c["luc_danh_nghia"]


def test_luc_bao_thu_khi_kiem_dinh_danh_nghia_phong_khoang():
    """Đo 04/12/2026: 12 điểm trước + 3 điểm sau, thay đổi mức 3,5σ — lực danh nghĩa 80,35 % «đạt» nhưng sai lầm loại I
    thực nghiệm 7,45 % (2000 chuỗi) ⇒ lực bảo thủ 73,1 % — KHÔNG đạt (Turner 2021: độ phủ dưới danh nghĩa làm lực gây
    hiểu lầm)."""
    kq = H.luc_mo_phong(12, 3, 1.0, 0.2, 3.5, 0.0, "muc", 0.05, 2000, H.HAT_MAC_DINH)
    assert (kq["luc_danh_nghia"], kq["alpha_thuc"], kq["luc"]) == (0.8035, 0.0745, 0.731)
    assert kq["hieu_chinh_kich_thuoc"] is True
    ly_do = H.ly_do_chua_dat(kq, 0.80, 0.05)
    assert ly_do and "73,1%" in ly_do[0] and "hiệu chỉnh kích thước" in ly_do[0] and "80,3%" in ly_do[0]
    assert H.ly_do_chua_dat(kq, 0.70, 0.05) == []


def test_so_diem_sau_toi_thieu_va_tran_luc():
    kq = H.so_diem_sau_toi_thieu(12, 1.0, 0.2, doc=0.35, he_so="doc", so_lan=500)
    assert (kq["n_sau"], kq["luc"]) == (24, 0.804)
    truoc = H.luc_mo_phong(12, 23, 1.0, 0.2, 0.0, 0.35, "doc", 0.05, 500, H.HAT_MAC_DINH)
    assert truoc["luc"] < 0.80  # đúng là số NHỎ NHẤT
    with pytest.raises(ValueError, match="cần thêm điểm TRƯỚC can thiệp.*MỖI giai đoạn"):
        H.so_diem_sau_toi_thieu(4, 1.0, 0.5, muc=0.8, he_so="muc", so_lan=200)
    with pytest.raises(ValueError, match="≠ 0"):
        H.so_diem_sau_toi_thieu(12, 1.0, 0.2, muc=0.0)


def test_canh_bao_chuoi_ngan_va_dinh_dang_viet():
    kq = {"n_truoc": 4, "n_sau": 5, "alpha_thuc": 0.08, "luc": 0.9, "luc_danh_nghia": 0.95}
    cb = H._canh_bao(kq, 0.05)
    assert any("< 12" in x and "OLS" in x for x in cb)
    assert any("8,0%" in x for x in cb) and not any("0.08" in x for x in cb)


# ─────────────────────────────────────────────────────────────────────────────────────── bộ tính G1
def test_tinh_its_so_diem_sau_khai_va_n_toi_thieu():
    kq = CMB.tinh(ITS, {**TS, "n_truoc": 12, "n_sau": 12})
    assert kq["loi"] == [] and kq["can_co"] == ["12 điểm sau can thiệp"]
    assert "24 điểm thời gian" in kq["mo_ta"] and "86,8%" in kq["mo_ta"] and "Turner 2021" in kq["mo_ta"]
    thieu = CMB.tinh(ITS, {**TS, "n_truoc": 12, "n_sau": 3})
    assert any("n_sau=3 chưa đạt chuẩn" in x and "cần ≥ 9 điểm sau can thiệp" in x for x in thieu["loi"])
    nt = CMB.n_toi_thieu(ITS, {**TS, "n_truoc": 12, "n_sau": 40})
    assert (nt["n"], nt["n_truoc"], nt["n_sau"], nt["don_vi"], nt["so_nhom"]) == (21, 12, 9, "diem_thoi_gian", 1)
    assert "34454418" in nt["nguon"] and "27283160" in nt["nguon"]
    assert CMB.tinh(ITS, {**TS, "n_truoc": 12, "he_so": "ca_hai"})["loi"]
    assert any("«rho»" in x for x in CMB.tinh(ITS, {"n_truoc": 12, "sd": 1, "hieu_ung": 1})["loi"])


def test_khoi_bien_the_cap_so_diem_cho_bo_tinh():
    meta = _meta_its()
    meta["gate_params"]["G1"][BTTK.KHOA_G1].update(
        {"co_mau": {**meta["gate_params"]["G1"][BTTK.KHOA_G1]["co_mau"],
                    "ket_qua": "12 điểm trước + 12 điểm sau can thiệp; lực 86,8%"}})
    k = BTTK.khoi(meta)
    assert BTTK._kiem_bo_tinh(ITS, k["co_mau"], k) == []
    # tham_so khai số điểm khác khối ⇒ lỗi lệch (không chứng lực cho một chuỗi khác)
    lech = {**k["co_mau"], "tham_so": {**TS, "n_truoc": 24}}
    assert any("n_truoc = 24 lệch «so_diem_truoc» = 12" in x for x in BTTK._kiem_bo_tinh(ITS, lech, k))
    # khối chỉ có 3 điểm sau ⇒ bộ tính chặn
    k3 = {**k, "so_diem_sau": 3}
    assert any("chưa đạt chuẩn" in x for x in BTTK._kiem_bo_tinh(ITS, {**k["co_mau"], "ket_qua": "3 điểm sau can "
                                                                         "thiệp"}, k3))
    assert "12 điểm sau can thiệp" in BTTK.mo_ta_bo_tinh(meta)


def test_nguon_turner_2021_trong_so_bien_the():
    bt = BTTK.BIEN_THE[ITS]
    assert "34454418" in {c[2] for c in bt["nguon_co_mau"]} and "34454418" in {c[2] for c in bt["nguon_phuong_phap"]}
    assert "34454418" in BTTK.pmid_nguon(_meta_its()) and "27283160" in BTTK.pmid_nguon(_meta_its())
    assert ITS in CMB.BIEN_THE_CO_BO_TINH and ITS not in CMB.BIEN_THE_CHUA_CO_BO_TINH


# ─────────────────────────────────────────────────────────────────────────────────────── G3: điểm thời gian
def test_g3_its_dem_diem_thoi_gian_khong_bu_bo_cuoc():
    kq = G3.ap_co_mau_bien_the(_meta_its(), "cohort", 0.05, 0.80, 0.20, None)
    assert (kq["n_total"], kq["n_adjusted"], kq["n_per_group"]) == (21, 21, 21)
    assert "21 điểm thời gian" in kq["formula"] and "không bù bỏ cuộc" in kq["formula"]
    assert "người (trước bù bỏ cuộc)" not in kq["formula"]
    assert (kq["ket_qua"]["don_vi"], kq["ket_qua"]["n_truoc"], kq["ket_qua"]["n_sau"]) == ("diem_thoi_gian", 12, 9)
    cp = {"bien_the_co_mau": kq["ket_qua"]}
    van_de, bang_chung, theo_bo_tinh = G3Q.kiem_bien_the_co_mau(_meta_its(), cp, 21, 21, 0.20, 0.05, 0.80)
    assert van_de is None and theo_bo_tinh and "21 điểm thời gian" in bang_chung and "không bù" in bang_chung
    # checkpoint bù bỏ cuộc như người (21 / 0,8 = 27) ⇒ lệch
    van_de, _, _ = G3Q.kiem_bien_the_co_mau(_meta_its(), cp, 21, 27, 0.20, 0.05, 0.80)
    assert van_de and "27" in van_de


def test_cli_its(capsys):
    assert CMB.main(["its", "--truoc", "12", "--sd", "1", "--rho", "0.2", "--hieu-ung", "3.5"]) == 0
    out = capsys.readouterr().out
    assert "9 điểm sau can thiệp" in out and "σ/ρ của chuỗi" in out
    assert CMB.main(["its", "--truoc", "4", "--sd", "1", "--rho", "0.5", "--hieu-ung", "0.01"]) == 1
    assert "cần thêm điểm TRƯỚC" in capsys.readouterr().out
