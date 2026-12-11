"""Ngẫu nhiên Mendel hai mẫu (10/12/2026, YC-06 «Khoá hệ thống nghiên cứu» — biến thể mendelian_randomization).

Giá trị kỳ vọng tính TAY từ công thức (IVW: Burgess 2013, PMID 24114802; MR-Egger: Bowden 2015, PMID 26050253; trung vị
có trọng số: Bowden 2016, PMID 27061298) — không chép từ chính hàm được kiểm. Hồi quy có trọng số đối chiếu với
statsmodels WLS (cài đặt độc lập); kiểm chéo R chạy THẬT kịch bản `kich_ban_r` khi máy có Rscript.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BTTK  # noqa: E402
import bieu_do_mr as BM  # noqa: E402
import cau_noi_spss as CNS  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import gia_lap_bien_the_kho as KHO  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import hop_dong_sap as HDS  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import mo_hinh_mr as MMR  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g3_auto as G3  # noqa: E402
import run_g6_auto as G6  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

COT = ("snp", "bx", "sx", "by", "sy")


def _hang(bx, by, sx=None, sy=None):
    sx = sx or [0.1] * len(bx)
    sy = sy or [1.0] * len(bx)
    return [{"snp": f"rs{i}", "bx": a, "sx": b, "by": c, "sy": d} for i, (a, b, c, d) in enumerate(zip(bx, sx, by, sy))]


def _pt(hang, **k):
    return MMR.phan_tich(hang, *COT, so_lan_bootstrap=k.pop("so_lan", 200), hat_giong=k.pop("hg", 7), **k)


# ── IVW ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_ivw_khop_tinh_tay_khong_khong_dong_nhat():
    # β = Σxy/Σx² = (2 + 8 + 18)/14 = 2; Q = 0 ⇒ sai số = sai số cố định = 1/√14
    kq = MMR.ivw([1, 2, 3], [2, 4, 6], [1, 1, 1])
    assert abs(kq["beta"] - 2) < 1e-12
    assert abs(kq["se"] - 1 / math.sqrt(14)) < 1e-12 and kq["se"] == kq["se_co_dinh"]
    assert kq["q"] < 1e-20 and kq["i2_pct"] == 0.0 and kq["df"] == 2


def test_ivw_tac_dong_ngau_nhien_nhan_tinh_khi_q_lon():
    # β = (2 + 8 + 21)/14 = 31/14; phần dư (−3, −6, 5)/14 ⇒ Q = (70/196)/0,01; φ = Q/2 > 1 ⇒ SE = SE_cố định·√φ
    kq = MMR.ivw([1, 2, 3], [2, 4, 7], [0.1] * 3)
    q = (70 / 196) / 0.01
    assert abs(kq["beta"] - 31 / 14) < 1e-12
    assert abs(kq["q"] - q) < 1e-9
    assert abs(kq["se"] - 0.1 / math.sqrt(14) * math.sqrt(q / 2)) < 1e-12
    assert abs(kq["i2_pct"] - 100 * (q - 2) / q) < 1e-9


# ── MR-Egger ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_egger_duong_thang_chinh_xac_khop_tinh_tay():
    # by = 0,5 + 2·bx, σ_Y = 1: Σw = 4, Σwx = 10, Σwx² = 30 ⇒ D = 20; phần dư 0 ⇒ σ̂ = 0, hệ số = max(1; σ̂) = 1
    kq = MMR.egger([1, 2, 3, 4], [0.1] * 4, [2.5, 4.5, 6.5, 8.5], [1.0] * 4)
    assert abs(kq["beta"] - 2) < 1e-12 and abs(kq["chan"] - 0.5) < 1e-12
    assert abs(kq["se"] - math.sqrt(4 / 20)) < 1e-12 and abs(kq["se_chan"] - math.sqrt(30 / 20)) < 1e-12
    assert kq["df"] == 2 and kq["q_rucker"] < 1e-20


def test_egger_dinh_huong_bat_bien_khi_lat_alen():
    # lật alen của một SNP (đổi dấu cả β_X lẫn β_Y) không đổi MR-Egger (định hướng β_X > 0) hay IVW
    bx, by = [0.1, 0.2, 0.15, 0.3, 0.12], [0.25, 0.38, 0.33, 0.61, 0.20]
    sx, sy = [0.01] * 5, [0.05, 0.06, 0.04, 0.08, 0.05]
    goc = _pt(_hang(bx, by, sx, sy))
    bx2, by2 = list(bx), list(by)
    bx2[1], by2[1] = -bx[1], -by[1]
    lat = _pt(_hang(bx2, by2, sx, sy))
    for pp in ("ivw", "egger"):
        for k in ("beta", "se", "p"):
            assert abs(goc[pp][k] - lat[pp][k]) < 1e-12, (pp, k)
    assert abs(goc["egger"]["chan"] - lat["egger"]["chan"]) < 1e-12
    assert abs(goc["trung_vi"]["beta"] - lat["trung_vi"]["beta"]) < 1e-12
    # đồ thị cũng định hướng: SNP lật quay về β_X > 0
    assert all(e["bx"] > 0 for e in BM.dinh_huong(lat["tung_snp"]))


def test_egger_khop_statsmodels_wls():
    sm = pytest.importorskip("statsmodels.api")
    bx, by = [0.1, 0.2, 0.15, 0.3, 0.12, 0.25], [0.31, 0.38, 0.33, 0.71, 0.20, 0.47]
    sy = [0.05, 0.06, 0.04, 0.08, 0.05, 0.07]
    kq = MMR.egger(bx, [0.01] * 6, by, sy)
    fit = sm.WLS(by, sm.add_constant(bx), weights=[1 / s ** 2 for s in sy]).fit()
    sigma = math.sqrt(fit.scale)
    assert abs(kq["chan"] - fit.params[0]) < 1e-10 and abs(kq["beta"] - fit.params[1]) < 1e-10
    # SE của TwoSampleMR = SE bình phương tối thiểu có trọng số chia min(1; σ̂)
    assert abs(kq["se"] - fit.bse[1] / min(1.0, sigma)) < 1e-10
    assert abs(kq["se_chan"] - fit.bse[0] / min(1.0, sigma)) < 1e-10
    assert abs(kq["q_rucker"] - fit.ssr) < 1e-10


# ── Trung vị có trọng số ──────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("ty, w, ky_vong", [
    # trọng số bằng nhau: s = (1/6, 1/2, 5/6) ⇒ nội suy giữa phần tử 1 và 2 tại 0,5 ⇒ 2
    ([1, 2, 3], [1, 1, 1], 2.0),
    # w = (1, 1, 4): s = (1/12, 1/4, 2/3) ⇒ 2 + (0,5 − 0,25)/(2/3 − 0,25) = 2,6
    ([3, 1, 2], [4, 1, 1], 2.6),
])
def test_trung_vi_co_trong_so_khop_tinh_tay(ty, w, ky_vong):
    assert abs(MMR.trung_vi_co_trong_so(ty, w) - ky_vong) < 1e-12


def test_trung_vi_bootstrap_tat_dinh_theo_hat_giong():
    h = _hang([0.1, 0.2, 0.15, 0.3], [0.2, 0.41, 0.3, 0.62], [0.01] * 4, [0.05] * 4)
    a, b = _pt(h, so_lan=150, hg=3), _pt(h, so_lan=150, hg=3)
    assert a["trung_vi"]["se"] == b["trung_vi"]["se"] > 0
    assert _pt(h, so_lan=150, hg=4)["trung_vi"]["se"] != a["trung_vi"]["se"]
    assert a["trung_vi"]["so_lan_bootstrap"] == 150 and a["trung_vi"]["hat_giong"] == 3


# ── Từ chối (không đoán) ─────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("hang, kw, cum", [
    (_hang([0.1, 0.2], [0.2, 0.4]), {}, "cần ≥ 3 SNP"),
    (_hang([0.1, 0.2, 0.3], [0.2, 0.4, 0.6], sy=[1, 0, 1]), {}, "sai số chuẩn phải > 0"),
    (_hang([0.1, 0.2, 0.3], [0.2, 0.4, 0.6], sx=[0.1, -0.1, 0.1]), {}, "sai số chuẩn phải > 0"),
    (_hang([0.1, 0.0, 0.3], [0.2, 0.4, 0.6]), {}, "β_X = 0"),
    ([{"snp": "rs1", "bx": 0.1, "sx": 0.1, "by": 0.2, "sy": 1}] * 3, {}, "mã SNP trùng"),
    (_hang([0.1, "a", 0.3], [0.2, 0.4, 0.6]), {}, "không phải số"),
    ([{"snp": "", "bx": 0.1, "sx": 0.1, "by": 0.2, "sy": 1}], {}, "thiếu mã SNP"),
    (_hang([0.1, 0.2, 0.3], [0.2, 0.4, 0.6]), {"so_lan": 99}, "≥ 100 lần"),
    (_hang([0.1, 0.2, 0.3], [0.2, 0.4, 0.7]), {"so_lan": "nhiều"}, "số nguyên"),
])
def test_tu_choi_du_lieu_va_dac_ta_sai(hang, kw, cum):
    with pytest.raises(MMR.TuChoi, match=cum):
        _pt(hang, **kw)
    # lối vào chung của G6 chuyển đúng loại lỗi
    ts = {"snp": "snp", "beta_x": "bx", "se_x": "sx", "beta_y": "by", "se_y": "sy",
          "so_lan_bootstrap": kw.get("so_lan")}
    with pytest.raises(P.TuChoi, match=cum):
        P.tinh("mr", hang, ts)


def test_egger_tu_choi_khi_moi_beta_x_bang_nhau():
    with pytest.raises(MMR.TuChoi, match="độ dốc không xác định"):
        MMR.egger([0.2, -0.2, 0.2], [0.1] * 3, [0.3, 0.1, 0.5], [1, 1, 1])


def test_canh_bao_cong_cu_yeu_va_i2gx_thap():
    # F = (β_X/σ_X)² = 4 < 10 ở mọi SNP; |β_X|/σ_Y gần như bằng nhau so với sai số ⇒ I²GX thấp
    kq = _pt(_hang([0.2, 0.21, 0.22, 0.23], [0.4, 0.45, 0.41, 0.5], sx=[0.1] * 4, sy=[0.1] * 4))
    assert kq["f"]["so_duoi_10"] == 4
    assert any("F < 10" in c and "Pierce & Burgess 2013" in c for c in kq["canh_bao"])
    assert any("I²GX" in c for c in kq["canh_bao"])
    assert any("23863760" in n for n in kq["nguon"])


# ── Kiểm chéo: khoá đối chiếu thống nhất Python · R · SPSS; R chạy thật ───────────────────────────────────────────────
TS = {"snp": "snp", "beta_x": "bx", "se_x": "sx", "beta_y": "by", "se_y": "sy", "so_lan_bootstrap": 200, "hat_giong": 7}


def test_khoa_doi_chieu_dong_nhat_python_r_spss():
    kq = _pt(_hang([0.1, 0.2, 0.15, 0.3], [0.2, 0.41, 0.3, 0.62], [0.01] * 4, [0.05] * 4))
    khoa = set(MMR.ten_khoa_doi_chieu(TS))
    assert set(MMR.so_doi_chieu(kq)) == khoa
    import re

    assert set(re.findall(r'ghi\("([a-z0-9_]+)"', MMR.kich_ban_r(TS))) == khoa
    spss = MMR.kich_ban_spss(TS, "/tmp/ra.csv")
    assert set(spss[-1].split("/KEEP=")[1].rstrip(".").split()) == khoa
    assert P.cac_so_doi_chieu("mr", kq) == MMR.so_doi_chieu(kq)


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
def test_r_tinh_lai_doc_lap_khop_python(tmp_path):
    bx, by = [0.1, 0.2, 0.15, 0.3, 0.12, -0.25], [0.31, 0.38, 0.33, 0.71, 0.20, -0.47]
    sx, sy = [0.012, 0.02, 0.015, 0.03, 0.01, 0.02], [0.05, 0.06, 0.04, 0.08, 0.05, 0.07]
    h = _hang(bx, by, sx, sy)
    csv = tmp_path / "snp.csv"
    csv.write_text("snp,bx,sx,by,sy\n" + "".join(f"{r['snp']},{r['bx']},{r['sx']},{r['by']},{r['sy']}\n" for r in h),
                   encoding="utf-8", newline="\n")
    dau = (f'df <- read.csv("{csv.as_posix()}")\n'
           'ghi <- function(k, v) cat(k, "=", format(v, digits = 17), "\\n")\n')
    (tmp_path / "mr.R").write_text(dau + MMR.kich_ban_r(TS), encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tmp_path / "mr.R")], capture_output=True, text=True, timeout=120, check=True)
    r = {d.split("=")[0].strip(): float(d.split("=")[1]) for d in ra.stdout.splitlines() if "=" in d and "SE" not in d}
    so = MMR.so_doi_chieu(_pt(h, so_lan=200, hg=7))
    assert set(r) == set(so)
    for k, v in so.items():
        assert abs(r[k] - v) <= 1e-8 * max(1.0, abs(v)), (k, r[k], v)


# ── Nối dây G4 · G5 · G6 ─────────────────────────────────────────────────────────────────────────────────────────────
def test_hop_dong_sap_ho_mr_doc_quyen_va_khong_bat_nham():
    sap = ("Ngẫu nhiên Mendel hai mẫu: IVW (hồi quy có trọng số, nghịch đảo phương sai) là phân tích chính; MR-Egger "
           "và trung vị có trọng số là phân tích bổ sung.")
    assert HDS.ho_mo_hinh(sap) == {"mr"}
    # ô chưa điền không tính; «biến công cụ» trần là phương pháp khác (2SLS dữ liệu quan sát)
    assert "mr" not in HDS.ho_mo_hinh("[CẦN: ngẫu nhiên Mendel] Hồi quy tuyến tính đa biến")
    assert "mr" not in HDS.ho_mo_hinh("Hồi quy biến công cụ hai giai đoạn (2SLS) trên dữ liệu cá thể")


def test_vai_ma_tran_moi_co_o_ma_tran_va_spss():
    for vai in ("ma_bien_the", "sai_so_phoi_nhiem", "sai_so_ket_cuc"):
        assert vai in MT.VAI_TRO
        assert CNS._VAI_TRO_SPSS[vai] == "NONE"  # không phải dự báo hay kết cục trong SPSS


def test_g6_ap_mr_lay_nam_cot_theo_vai_va_dung_khi_thieu():
    vt = {"ma_bien_the": "snp", "phoi_nhiem": ["beta_x"], "sai_so_phoi_nhiem": "se_x", "ket_cuc": "beta_y",
          "sai_so_ket_cuc": "se_y"}
    v = {"vai_tro_ma_tran": dict(vt), "all_vars": ["record_id", "snp", "beta_x", "se_x", "beta_y", "se_y"]}
    assert G6.ap_mr(v) is None
    assert (v["mr_snp"], v["mr_beta_x"], v["mr_se_y"]) == ("snp", "beta_x", "se_y")
    assert v["outcome"] == "beta_y" and v["exposure"] == "beta_x" and v["covariates"] == []
    thieu = {"vai_tro_ma_tran": {k: x for k, x in vt.items() if k != "sai_so_ket_cuc"}, "all_vars": []}
    assert "đang thiếu se_y" in G6.ap_mr(thieu)
    vang = {"vai_tro_ma_tran": dict(vt), "all_vars": ["snp", "beta_x", "se_x", "beta_y"]}
    assert "KHÔNG có trong từ điển G5: se_y" in G6.ap_mr(vang)


def _kq_gd(fmin, p_chan, i2gx):
    return {"f": {"min": fmin, "tb": fmin + 5, "so_duoi_10": int(fmin < 10)},
            "ivw": {"q": 30.0, "df": 20, "p_q": 0.07, "i2_pct": 33.0},
            "egger": {"chan": 0.01, "p_chan": p_chan, "i2_gx": i2gx}}


def test_gia_dinh_mr_dat_va_vi_pham():
    dat = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("mr", _kq_gd(20.0, 0.4, 0.97), {})}
    assert dat == {"lien_quan": "dat", "da_hieu": "dat", "khong_dong_nhat": "dat", "nome": "dat",
                   "doc_lap_loai_tru": "thong_tin"}
    hong = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("mr", _kq_gd(6.0, 0.01, 0.8), {})}
    assert (hong["lien_quan"], hong["da_hieu"], hong["nome"]) == ("vi_pham", "vi_pham", "vi_pham")
    chua = {k["kiem"]: k["ket_qua"] for k in GD._dac_thu("mr", {}, {})}
    assert chua["lien_quan"] == chua["da_hieu"] == chua["nome"] == "chua_do"


# ── Hình G6 ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_danh_muc_hinh_mr_noi_dung_lenh_ve():
    dm = VB.DANH_MUC["mr"]
    for k in dm["bat_buoc"] + dm["khuyen_nghi"]:
        if k == "so_do_luong":
            continue
        tep, lenh, _mo_ta = VB.HINH[k]
        assert tep == "bieu_do_mr.py" and lenh in BM.VE, k
    assert "mr" in VB.MAU_SO_DO_LUONG_BIEN_THE


def test_bon_hinh_mr_ve_duoc_va_so_tren_hinh_trung_ket_qua(tmp_path):
    pytest.importorskip("matplotlib")
    kq = _pt(_hang([0.1, 0.2, 0.15, 0.3, -0.12], [0.31, 0.38, 0.33, 0.71, -0.20], [0.01] * 5,
                   [0.05, 0.06, 0.04, 0.08, 0.05]))
    for lenh, ham in BM.VE.items():
        so = ham(kq, tmp_path / lenh, "vi")
        assert (tmp_path / f"{lenh}.png").exists() and (tmp_path / f"{lenh}.json").exists(), lenh
        if "ivw_beta" in so:
            assert so["ivw_beta"] == kq["ivw"]["beta"]
    bo = BM.bo_tung_snp(kq)
    assert [b["bo"] for b in bo] == [t["snp"] for t in kq["tung_snp"]]


# ── Bộ giả lập trọn vòng ─────────────────────────────────────────────────────────────────────────────────────────────
def test_sinh_du_lieu_snp_tat_dinh_va_ivw_gan_hieu_ung_khai():
    spec = KHO.kich_ban_kho()["cat_ngang_mr"]["bien_the"]["mr"]
    a, b = GL._sinh_mr(spec), GL._sinh_mr(spec)
    assert a == b and len(a) == spec["so_snp"] == 97
    assert a[0]["record_id"] == "R0001" and a[0]["snp"] == "SNP_GL001"
    kq = MMR.phan_tich(a, "snp", "beta_x", "se_x", "beta_y", "se_y", so_lan_bootstrap=100, hat_giong=1, eaf="eaf")
    # hiệu ứng khai 1,65 mmHg/ĐLC BMI (Lyall 2017, PMID 28678979): tất định theo hạt giống; KTC 95% IVW chứa nó
    assert abs(kq["ivw"]["beta"] - 1.4938) < 5e-4
    lo, hi = kq["ivw"]["ci_95"]
    assert lo < spec["beta_nhan_qua"] < hi
    # công cụ chọn theo β QUAN SÁT đạt ngưỡng toàn hệ gen (|z| ≥ 5,45) ⇒ F quan sát ≥ 29,7
    assert kq["f"]["min"] >= GL.Z_TOAN_HE_GEN ** 2 and kq["f"]["so_duoi_10"] == 0 and kq["n_snp"] == 97
    # dữ liệu kịch bản thoả các giả định kiểm được (bản đầu I²GX 0,875 làm G6 dừng đúng luật — 10/12/2026)
    kiem = {k["kiem"]: k["ket_qua"] for k in GD._mr(kq)}
    assert kiem == {"lien_quan": "dat", "da_hieu": "dat", "khong_dong_nhat": "dat", "nome": "dat",
                    "doc_lap_loai_tru": "thong_tin"}, kiem


def test_vi_pham_gia_dinh_mr_khong_co_xu_ly_dinh_truoc_thi_g6_dung():
    """Vi phạm giả định MR chưa có cách xử lý định trước ⇒ `xu_ly_can` None ⇒ phán quyết G6 báo lỗi (fail-closed như các
    họ khác), không sập KeyError như lượt trọn vòng 5 (10/12/2026: câu chữ lọt vào vị trí mã xử lý)."""
    kq = {"f": {"min": 4.0, "tb": 20.0, "so_duoi_10": 3}, "ivw": {"p_q": 0.5, "q": 10, "df": 9, "i2_pct": 0},
          "egger": {"p_chan": 0.001, "chan": 0.05, "i2_gx": 0.7}}
    vp = [k for k in GD._mr(kq) if k["ket_qua"] == "vi_pham"]
    assert {k["kiem"] for k in vp} == {"lien_quan", "da_hieu", "nome"}
    assert all(k["xu_ly_can"] is None or k["xu_ly_can"] in GD.XU_LY for k in vp)
    dat, loi = GD.phan_quyet(GD._mr(kq), None)
    assert not dat and len(loi) == 3 and all("chưa có cách xử lý định trước" in x for x in loi), loi


# ── Khung cỡ mẫu: bộ tính THEO LỰC trên mã chuỗi cắt ngang (G3 → SAP §12) ────────────────────────────────────────────
def _meta_bt(ma):
    return {"gate_params": {"G1": {BTTK.KHOA_G1: {"ma": ma}}}}


def test_g3_cat_ngang_giu_khung_vuot_troi_khi_bo_tinh_theo_luc():
    # lỗi đo thật ở lượt trọn vòng 10/12: G3 ép «descriptive_precision» cho cắt ngang ⇒ G0 superiority ≠ G3 ⇒ chặn ký G4
    assert G3.cat_ngang_theo_luc(_meta_bt("mendelian_randomization"), "PREVALENCE")
    assert G3.cat_ngang_theo_luc({}, "PLS_PATH")
    # đồng thuận hai phương pháp đo (Lu 2016) và cắt ngang không biến thể vẫn theo độ chính xác
    assert not G3.cat_ngang_theo_luc(_meta_bt("method_agreement"), "PREVALENCE")
    assert not G3.cat_ngang_theo_luc({}, "PREVALENCE")
    assert not G3.cat_ngang_theo_luc({"gate_params": {"G1": {BTTK.KHOA_G1: "mendelian_randomization"}}}, "PREVALENCE")


def test_sap_12_khung_power_khi_n_do_bo_tinh_theo_luc():
    bt = {"ma": "mendelian_randomization", "n": 42420, "nguon": "Brion 2013, PMID 24159078", "loi": []}
    assert G4Q.loai_muc_12("cross_sectional", {"effect_type": "PREVALENCE", "bien_the_co_mau": bt}) == "power"
    for khac in ({**bt, "ma": "method_agreement"}, {**bt, "loi": ["bộ tính không ra số"]}, {**bt, "n": None}):
        assert G4Q.loai_muc_12("cross_sectional", {"effect_type": "PREVALENCE", "bien_the_co_mau": khac}) == "chinh_xac"
    assert G4Q.loai_muc_12("cross_sectional", {"effect_type": "PREVALENCE"}) == "chinh_xac"


def test_sap_11_bang_gia_mr_theo_snp_khong_theo_nguoi():
    bang = "\n".join(BTTK.BIEN_THE["mendelian_randomization"]["sap_g4"]["bang_gia"])
    for cum in ("Hai GWAS nguồn", "IVW", "MR-Egger", "Trung vị có trọng số", "I²GX", "[CẦN KẾT QUẢ THẬT]"):
        assert cum in bang, cum
    assert "Nhóm 1" not in bang and "Tỷ lệ (%)" not in bang and "Tuổi" not in bang


def test_menh_de_phan_tich_bo_sung_sap_mr_co_neo_dac_ta_g6():
    """Lượt trọn vòng 4 (10/12/2026): SAP §4/§18 hứa «phân tích bổ sung» MR-Egger + trung vị có trọng số mà đặc tả G6
    chỉ neo «<§4>» ⇒ chay_sap_g6 từ chối. Hai ước lượng do CÙNG bộ máy MT1_chinh xuất ⇒ mệnh đề phải chứa neo của nó."""
    import chay_sap_g6 as CS6  # noqa: PLC0415

    sap4 = BTTK.BIEN_THE["mendelian_randomization"]["phuong_phap_sap4"]
    kb = KHO.kich_ban_kho()["cat_ngang_mr"]

    def tim(x):  # «phuong_phap_chinh» của bien_the_thiet_ke G1 — in nguyên văn ở SAP §18
        if isinstance(x, dict):
            bt = x.get("bien_the_thiet_ke")
            if isinstance(bt, dict) and bt.get("phuong_phap_chinh"):
                return bt["phuong_phap_chinh"]
            return next((r for v in x.values() if (r := tim(v))), None)
        return next((r for v in x if (r := tim(v))), None) if isinstance(x, list) else None

    ppc = tim(kb)
    assert ppc and "Phân tích bổ sung" in ppc
    menh_de = (HDS.menh_de_phan_tich_phu(f"### §4 Phân tích chính\n{sap4}\n")
               + HDS.menh_de_phan_tich_phu(f"### §18 Khác\n{ppc}\n"))
    assert len(menh_de) == 2, menh_de
    mt1 = next(pt for pt in kb["ho_so_tron_vong"]["g6"] if pt["id"] == "MT1_chinh")
    neo = [n for n in CS6.neo_cua(mt1) if n != "<§4>"]
    assert neo == ["MR-Egger"]
    for muc, md in menh_de:
        assert any(n.casefold() in md.casefold() for n in neo), (muc, md)


def test_g7_nhom_nghin_co_mau_tu_5_chu_so():
    """K11 (lượt trọn vòng 5, 10/12/2026): bản thảo in «Cần 42420 người» — cỡ mẫu GWAS phải nhóm nghìn kiểu Việt."""
    import run_g7_auto as G7  # noqa: PLC0415

    assert G7._n_nghin(42420) == "42.420" and G7._n_nghin(42420.0) == "42.420"
    assert G7._n_nghin(458577) == "458.577"
    assert G7._n_nghin(9999) == "9999" and G7._n_nghin(385) == "385"  # dưới 10.000 giữ như mọi bản thảo trước đó
    assert G7._n_nghin(True) == "True" and G7._n_nghin(12.5) == "12.5"
    assert isinstance(MMR.NGUONG_F, int)  # tóm tắt G6 ghi «10», không «10.0» (Q4)


def _tim_khoa(x, khoa):
    """Giá trị đầu tiên của «khoa» ở bất kỳ tầng nào của kịch bản."""
    if isinstance(x, dict):
        if khoa in x:
            return x[khoa]
        return next((r for v in x.values() if (r := _tim_khoa(v, khoa)) is not None), None)
    if isinstance(x, list):
        return next((r for v in x if (r := _tim_khoa(v, khoa)) is not None), None)
    return None


def test_bien_phap_sai_lech_mr_can_phan_tich_deu_co_neo_sap():
    """K20 DC-SAI-LECH SL-05 (lượt trọn vòng 6, 10/12/2026): biện pháp «đa hiệu ngang» và «phân tầng quần thể» là loại
    cần phân tích nhưng bộ giả lập không tìm được neo SAP ⇒ «[CẦN §]». Neo MR (MR-Egger, trung vị có trọng số, thành
    phần chính) phải có trong cả biện pháp lẫn SAP; dòng phân tầng là NHIỄU kèm biện pháp kiểm soát (STROBE 9)."""
    import doi_chieu_sai_lech_sap as DS  # noqa: PLC0415

    kb = KHO.kich_ban_kho()["cat_ngang_mr"]
    bc = _tim_khoa(kb, "bias_controls")
    sap = (BTTK.BIEN_THE["mendelian_randomization"]["phuong_phap_sap4"] + " "
           + str(_tim_khoa(kb, "tra_loi_G4")))
    can = [b for b in bc if DS._TU_PHAN_TICH.search(b["bien_phap"])]
    assert len(can) == 2
    for b in can:
        cach = [c for cum, c in GL.TronVong._NEO_PHAN_TICH if cum.casefold() in b["bien_phap"].casefold()]
        assert cach, b["sai_lech"]
        assert any(n.casefold() in sap.casefold() for c in cach for n in c), b["sai_lech"]
    pt = next(b for b in bc if "phân tầng" in b["sai_lech"])
    assert pt["sai_lech"].startswith("Nhiễu") and pt["bien_phap"].startswith("Kiểm soát")


@pytest.mark.parametrize("nap", ["bieu_do_chung", "khung_bieu_bang"])
def test_phong_hinh_du_phong_glyph_chu_mu(nap):
    """Sơ đồ luồng chọn SNP in «p < 5 × 10⁻⁸» (lượt trọn vòng 6): «font.family» là MỘT họ chung «serif» ⇒ matplotlib
    chỉ dùng Times New Roman, thiếu glyph chữ mũ ⇒ ô trống trên hình. Danh sách họ ⇒ glyph thiếu lấy từ DejaVu Serif."""
    import io  # noqa: PLC0415
    import warnings  # noqa: PLC0415

    if nap == "bieu_do_chung":
        import bieu_do_chung as BDC  # noqa: PLC0415

        plt = BDC.plt_chuan()
    else:
        import khung_bieu_bang as KBB  # noqa: PLC0415

        plt = KBB._plt()
    assert isinstance(plt.rcParams["font.family"], list) and len(plt.rcParams["font.family"]) >= 2
    fig, ax = plt.subplots()
    ax.text(0.1, 0.5, "Biến thể đạt ngưỡng toàn hệ gen (p < 5 × 10⁻⁸)")
    with warnings.catch_warnings(record=True) as ds:
        warnings.simplefilter("always")
        fig.savefig(io.BytesIO(), format="png")
    plt.close(fig)
    assert not [str(d.message) for d in ds if "missing from font" in str(d.message)]


# ── G7 + K18 bản thảo (lượt trọn vòng 7, 10/12/2026): 13 mục K18 thiếu dù G1/G6 đã đủ ───────────────────────────────
def _meta_mr_day_du(ma="mendelian_randomization"):
    khoi = {"ma": ma, "cong_cu_di_truyen": "97 SNP từ GWAS GIANT 2015",
            "nguon_du_lieu": "Hai GWAS châu Âu, không chồng lấn", "gia_dinh_iv": "Liên quan, độc lập, loại trừ",
            "phuong_phap_chinh": "IVW tác động ngẫu nhiên nhân tính"}
    return {"gate_params": {"G1": {BTTK.KHOA_G1: khoi}, "G2": {"recruitment_mode": "retrospective_records"}}}


def _ghi_meta(tmp_path, meta):
    import json  # noqa: PLC0415

    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    return tmp_path


def test_g7_khoi_mr_du_bon_phan_va_chi_cho_mr(tmp_path):
    """STROBE-MR 3 (giới thiệu: nhân quả dưới giả định), 4d/5 (§3e: mục khối G1 + đánh giá phơi nhiễm/kết cục), 10d
    (kết quả: nguồn hai mẫu), 16b (bàn luận thận trọng) và DLCN (thống kê tóm tắt đã khử định danh). Biến thể khác,
    không khai ⇒ bốn phần rỗng (không chèn câu MR vào bản thảo khác)."""
    import run_g7_auto as G7  # noqa: PLC0415

    meta = _meta_mr_day_du()
    ra = G7._khoi_mr_g7(_ghi_meta(tmp_path, meta), meta)
    gt, pp, kq, bl = ("\n".join(ra[k]) for k in ("gioi_thieu", "phuong_phap_3", "ket_qua", "ban_luan_han_che"))
    assert "dưới ba giả định biến công cụ" in gt and "ước tính hiệu ứng nhân quả" in gt
    assert "STROBE-MR 2021" in pp and "§3e" in pp
    for gia_tri in ("97 SNP từ GWAS GIANT 2015", "liên quan, độc lập, loại trừ", "IVW tác động ngẫu nhiên nhân tính"):
        assert gia_tri in pp, gia_tri
    assert "khử định danh" in pp and "không truy cập dữ liệu cá nhân" in pp
    assert "Đánh giá phơi nhiễm và kết cục" in pp and "[CẦN" in pp  # chưa có ma trận ⇒ ô [CẦN], không bịa
    assert "hai GWAS châu Âu, không chồng lấn" in kq
    assert "ba giả định" in bl and "MR-Egger" in bl
    for khac in (_meta_mr_day_du("method_agreement"), {}):
        assert not any(G7._khoi_mr_g7(tmp_path, khac).values())


def test_g7_don_vi_luong_va_ly_do_mien_theo_bien_the(tmp_path):
    """§1 Tuyển chọn đếm SNP (bản thảo cũ «152 người» cho 152 SNP); lý do miễn đồng thuận của biến thể thắng lý do theo
    tuyến mẫu (TT43-Đ7.1b — cùng lý do đề cương nộp); không khai biến thể ⇒ giữ đường cũ."""
    import run_g7_auto as G7  # noqa: PLC0415

    d = _ghi_meta(tmp_path, _meta_mr_day_du())
    assert G7._don_vi_luong_g7(d, "người") == "SNP"
    ly = G7._ly_do_mien_g7(d)
    assert ly and "thống kê tóm tắt GWAS" in ly and not ly.endswith(".")
    meta_cu = _meta_mr_day_du()
    del meta_cu["gate_params"]["G1"]
    d2 = _ghi_meta(tmp_path, meta_cu)
    assert G7._don_vi_luong_g7(d2, "người") == "người"
    assert G7._ly_do_mien_g7(d2) == G7._LY_DO_MIEN_THEO_TUYEN_MAU.get("retrospective_records")


def test_g7_khoi_mr_g6_thang_lien_quan_snp_va_thieu_theo_bien():
    """STROBE-MR 11b (thang trình bày), STROBE 15 (liên quan SNP–kết cục có số), STROBE 14b (thiếu theo biến, đơn vị
    SNP) — chép nguyên văn tóm tắt G6; tóm tắt cũ không có `thieu_theo_bien` thì không in dòng thiếu."""
    import run_g7_auto as G7  # noqa: PLC0415

    kq = {"n_snp": 97, "phuong_phap": "IVW", "ivw": {"beta": 1.2}, "egger": {}, "trung_vi": {}, "f": {}, "nguong": {}}
    tom = {"thieu_theo_bien": {"snp": 0, "beta_x": 2}, "n_loai_thieu": 2}
    ra = "\n".join(G7._khoi_mr_g6(kq, "MT1_chinh", "", tom))
    assert "Thang trình bày" in ra and "độ lệch chuẩn phơi nhiễm" in ra
    assert "Liên quan SNP–kết cục và SNP–phơi nhiễm của 97 SNP" in ra
    assert "`beta_x` thiếu ở 2 SNP" in ra and "2 SNP thiếu bị loại" in ra
    assert "thiếu ở" not in "\n".join(G7._khoi_mr_g6(kq, "MT1_chinh", "", {}))


def test_g7_khoi_mr_g6_qua_tu_kiem_so_trich():
    """Lượt trọn vòng 8 (10/12/2026): dòng thang trình bày ghi «(SAP §4)» ⇒ chữ số «4» không có trong tóm tắt G6 ⇒
    `kiem_so_trich_g6` bỏ CẢ khối kết quả MR (bản thảo in «chưa có thông tin»). Khối dựng từ một tóm tắt thật của
    `mo_hinh_mr` phải không chứa số nào ngoài tóm tắt."""
    import json  # noqa: PLC0415

    import run_g7_auto as G7  # noqa: PLC0415

    bx = [0.03 + 0.002 * i for i in range(30)]
    by = [1.5 * b + (0.01 if i % 2 else -0.01) for i, b in enumerate(bx)]
    kq = _pt(_hang(bx, by, [0.004] * 30, [0.2] * 30))
    tom = {"n_total": 30, "n_loai_thieu": 0, "thieu_theo_bien": {"snp": 0, "beta_x": 0}, "dac_thu": kq}
    van_ban = json.dumps(tom, ensure_ascii=False)
    dong = "\n".join(G7._khoi_mr_g6(kq, "MT1_chinh", "", tom))
    assert "Thang trình bày" in dong and "IVW" in dong
    assert G7.kiem_so_trich_g6(dong, van_ban) == []


_MD_MR = ("# X\n\n## TÓM TẮT CÓ CẤU TRÚC\n\nMục tiêu.\n\n## GIỚI THIỆU\n\n{gt}Nghiên cứu nhằm ước tính hiệu ứng "
          "của BMI lên huyết áp.\n\n## PHƯƠNG PHÁP\n\n{pp}\n\n## KẾT QUẢ\n\n{kq}\n\n## BÀN LUẬN\n\nx\n")


def _trang_thai(md, chuan, ma):
    import tieu_chi_ban_thao as TBT  # noqa: PLC0415

    kq = TBT.doi_chieu_ban_thao(md, "cross_sectional", bien_the="mendelian_randomization")
    return next(r.trang_thai for r in kq["ket_qua"] if (r.chuan, r.ma) == (chuan, ma))


def test_k18_strobe_mr_3_15_dlcn_dat_khi_co_va_khong_dat_khi_vang():
    """Ba luật K18 sửa ở lượt 7: STROBE-MR 3 ghi đè cho bài báo (mục tiêu văn xuôi + yếu tố «ước tính nhân quả dưới giả
    định» lấy nguyên từ tiêu chí đề cương), STROBE 15 nhận liên quan SNP–kết cục có số, DLCN nhận «khử định danh»."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    assert TC._STROBE_MR["3"][3][1].ten == "ước tính nhân quả dưới giả định"
    du = _MD_MR.format(gt="Ngẫu nhiên Mendel chỉ ước tính hiệu ứng nhân quả dưới ba giả định biến công cụ. ",
                       pp="Chỉ dùng thống kê tóm tắt đã khử định danh.",
                       kq="Liên quan SNP–kết cục của 97 SNP trình bày theo từng SNP.")
    vang = _MD_MR.format(gt="", pp="Dùng thống kê tóm tắt.", kq="Trình bày theo từng SNP.")
    for chuan, ma in (("STROBE-MR 2021", "3"), ("STROBE 2007", "15"), ("Việt Nam", "DLCN")):
        assert _trang_thai(du, chuan, ma) == "dat", (chuan, ma)
        assert _trang_thai(vang, chuan, ma) != "dat", (chuan, ma)


def test_so_do_luong_mr_nhan_loai_tru_bat_dau_bang_bi_loai():
    """STROBE 13b (lý do không tham gia ở từng bước): hai ô loại của sơ đồ chọn SNP nêu rõ «Bị loại» và lý do."""
    nhan = " ".join(str(x) for x in VB._TRUC_MR) if not isinstance(VB._TRUC_MR, dict) else " ".join(
        str(v) for v in VB._TRUC_MR.values())
    assert "Bị loại do mất cân bằng liên kết" in nhan and "Bị loại khi hài hoà với GWAS kết cục" in nhan


def test_kich_ban_mr_neu_so_nguoi_duoc_phan_tich_tung_gwas():
    """Lượt trọn vòng 8 (10/12/2026): §1 đếm SNP (đúng đơn vị) nên bản thảo hết «số người từng giai đoạn» — STROBE 2007
    13a = STROBE-MR 10a đòi số NGƯỜI ở từng nguồn. Lời khai nguồn hai mẫu của kịch bản (G7 chép vào Kết quả) phải nêu
    số người được phân tích của mỗi GWAS."""
    nguon = _tim_khoa(KHO.kich_ban_kho()["cat_ngang_mr"], "nguon_du_lieu")
    md = f"# X\n\n## KẾT QUẢ\n\n*Hai mẫu GWAS — quần thể, tổ tiên, chồng lấn mẫu:* {nguon}\n"
    assert _trang_thai(md, "STROBE 2007", "13a") == "dat"
    assert nguon.count("người tham gia được phân tích") == 2


def test_don_mien_dong_thuan_de_cuong_nop_dung_ly_do_bien_the(tmp_path):
    """Đề cương nộp (TT43 Điều 7 khoản 1 điểm b): MR chỉ dùng thống kê tóm tắt GWAS ⇒ đơn miễn đồng thuận nêu đúng lý
    do của biến thể, không câu «hồi cứu hồ sơ bệnh án» (sai sự thật); không khai biến thể ⇒ giữ câu hồi cứu."""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    n = object.__new__(SDC.Nguon)
    n.out, n.g1, n.g2 = tmp_path, {}, {"recruitment_mode": "RETROSPECTIVE_SECONDARY_DATA"}
    n.meta = _meta_mr_day_du()
    mr = " ".join(SDC.don_mien_dong_thuan(n))
    assert "thống kê tóm tắt GWAS" in mr and "hồ sơ bệnh án" not in mr.split("Căn cứ đề nghị")[0]
    n.meta = {}
    assert "hồ sơ bệnh án" in " ".join(SDC.don_mien_dong_thuan(n))
