# -*- coding: utf-8 -*-
"""Bộ tính cỡ mẫu riêng của biến thể thiết kế (tools/co_mau_bien_the.py) — 01/12/2026.

Phép đo ĐỘC LẬP với mã đang kiểm:
  • Simon 1989 (PMID 2702835), bảng gốc — p0 = 0,10; p1 = 0,30; α = 0,05; β = 0,20: tối ưu 1/10 → 5/29 (EN(p0) 15,0;
    PET(p0) 0,74), minimax 1/15 → 5/25 (EN(p0) 19,5; PET(p0) 0,55) — đối chiếu bản chép bảng, 01/12/2026.
  • Simon: liệt kê VÉT CẠN ngây thơ (mọi n1, r1, r) — không có thiết kế khả thi nào nhỏ hơn minimax, không thiết kế nào
    có EN(p0) nhỏ hơn tối ưu.
  • Hussey & Hughes 2007 (PMID 16829207): công thức dạng đóng = phương sai GLS tính bằng MA TRẬN (hiệu ứng giai đoạn cố
    định + hiệu ứng cụm ngẫu nhiên) trên cùng thiết kế.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402

from tests.test_bien_the_thiet_ke_20261201 import THAM_SO_HOP_LE, _khoi, _meta  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────────────── Simon 1989
def test_simon_khop_bang_goc_p0_010_p1_030():
    kq = CMB.simon_hai_giai_doan(0.10, 0.30, 0.05, 0.20)
    tu, mm = kq["toi_uu"], kq["minimax"]
    assert (tu["r1"], tu["n1"], tu["r"], tu["n"]) == (1, 10, 5, 29)
    assert round(tu["en_p0"], 1) == 15.0 and round(tu["pet_p0"], 2) == 0.74
    assert (mm["r1"], mm["n1"], mm["r"], mm["n"]) == (1, 15, 5, 25)
    assert round(mm["en_p0"], 1) == 19.5 and round(mm["pet_p0"], 2) == 0.55
    for tk in (tu, mm):
        assert tk["alpha_thuc"] <= 0.05 and tk["luc_thuc"] >= 0.80


def _vet_can(p0, p1, alpha, beta, n_max):
    """Liệt kê ngây thơ mọi (n1, r1, n, r) — độc lập với tìm nhị phân/cắt tỉa của mã."""
    def b(k, n, p):
        return math.comb(n, k) * p ** k * (1 - p) ** (n - k)

    def di_tiep(n1, r1, n, r, p):
        n2 = n - n1
        return sum(b(x1, n1, p) * sum(b(x2, n2, p) for x2 in range(n2 + 1) if x1 + x2 > r)
                   for x1 in range(r1 + 1, n1 + 1))

    kha_thi = []
    for n in range(2, n_max + 1):
        for n1 in range(1, n):
            for r1 in range(n1):
                for r in range(r1, n):
                    if di_tiep(n1, r1, n, r, p0) <= alpha and di_tiep(n1, r1, n, r, p1) >= 1 - beta:
                        pet = sum(b(k, n1, p0) for k in range(r1 + 1))
                        kha_thi.append((n, n1 + (1 - pet) * (n - n1)))
                        break  # r nhỏ nhất khả thi — r lớn hơn chỉ giảm lực
    return kha_thi


def test_simon_vet_can_khong_co_thiet_ke_tot_hon():
    kq = CMB.simon_hai_giai_doan(0.10, 0.30, 0.05, 0.20)
    kha_thi = _vet_can(0.10, 0.30, 0.05, 0.20, 29)
    assert kha_thi, "vét cạn phải thấy thiết kế khả thi"
    assert min(n for n, _ in kha_thi) == kq["minimax"]["n"]
    assert min(en for _, en in kha_thi) == pytest.approx(kq["toi_uu"]["en_p0"])


@pytest.mark.parametrize("p0,p1", [(0.05, 0.25), (0.20, 0.40), (0.30, 0.50), (0.20, 0.35)])
def test_simon_rang_buoc_va_thu_tu(p0, p1):
    kq = CMB.simon_hai_giai_doan(p0, p1)
    for tk in kq.values():
        assert tk["alpha_thuc"] <= 0.05 + 1e-12 and tk["luc_thuc"] >= 0.80 - 1e-12
        assert 0 <= tk["r1"] < tk["n1"] < tk["n"] and tk["r1"] <= tk["r"] < tk["n"]
    assert kq["minimax"]["n"] <= kq["toi_uu"]["n"]
    assert kq["toi_uu"]["en_p0"] <= kq["minimax"]["en_p0"]


@pytest.mark.parametrize("p0,p1", [(0.3, 0.3), (0.5, 0.2), (0, 0.2), (0.2, 1)])
def test_simon_tham_so_sai(p0, p1):
    with pytest.raises(ValueError):
        CMB.simon_hai_giai_doan(p0, p1)


# ─────────────────────────────────────────────────────────────────────────────────────── stepped-wedge
def _var_gls(so_cum, so_buoc, n, icc, sd):
    """Phương sai θ̂ bằng GLS ma trận: β = (Σ Zᵢᵀ V⁻¹ Zᵢ)⁻¹, V = σ²I + τ²J (mô hình Hussey & Hughes)."""
    np = pytest.importorskip("numpy")
    t = so_buoc + 1
    sigma2, tau2 = (1 - icc) * sd * sd / n, icc * sd * sd
    v_inv = np.linalg.inv(sigma2 * np.eye(t) + tau2 * np.ones((t, t)))
    moi = so_cum // so_buoc
    a = np.zeros((t + 1, t + 1))
    for i in range(so_cum):
        nhom = 1 + i // moi
        z = np.hstack([np.eye(t), np.array([[1.0 if j >= nhom else 0.0] for j in range(t)])])
        a += z.T @ v_inv @ z
    return float(np.linalg.inv(a)[t, t])


@pytest.mark.parametrize("cfg", [(8, 4, 20, 0.05, 10), (12, 3, 5, 0.2, 1), (6, 6, 50, 0.01, 2), (10, 5, 1, 0.5, 3),
                                 (4, 4, 30, 0.0, 5)])
def test_hussey_hughes_dang_dong_bang_gls_ma_tran(cfg):
    assert CMB.phuong_sai_stepped_wedge(*cfg) == pytest.approx(_var_gls(*cfg), rel=1e-9)


def test_ma_tran_thiet_ke_bac_thang_chuan():
    """Giai đoạn 0 mọi cụm là chứng, giai đoạn cuối mọi cụm đã can thiệp, nhóm g chuyển đúng ở giai đoạn g, không quay
    lại (thiết kế lệch một giai đoạn có thể cho CÙNG phương sai — đo 01/12/2026 — nên phải kiểm cấu trúc trực tiếp)."""
    x = CMB._ma_tran_x(8, 4)
    assert all(h[0] == 0 for h in x) and all(h[-1] == 1 for h in x)
    for i, h in enumerate(x):
        assert h == [1 if j >= 1 + i // 2 else 0 for j in range(5)]
        assert all(a <= b for a, b in zip(h, h[1:]))


@pytest.mark.parametrize("cfg,hieu_ung", [((8, 4, 20, 0.05, 10), 4), ((12, 3, 5, 0.2, 1), 0.5)])
def test_luc_hai_phia_tinh_doc_lap(cfg, hieu_ung):
    from statistics import NormalDist

    nd = NormalDist()
    mong_doi = nd.cdf(hieu_ung / math.sqrt(_var_gls(*cfg)) - nd.inv_cdf(0.975))
    assert CMB.luc_stepped_wedge(*cfg, hieu_ung) == pytest.approx(mong_doi, rel=1e-9)
    assert CMB.luc_stepped_wedge(*cfg, -hieu_ung) == pytest.approx(mong_doi, rel=1e-9)


def test_so_cum_nho_nhat_dat_luc():
    kq = CMB.so_cum_stepped_wedge(4, 20, 0.05, 10, 4)
    assert kq["so_cum"] % 4 == 0 and kq["luc"] >= 0.80 and kq["so_giai_doan"] == 5
    assert CMB.luc_stepped_wedge(kq["so_cum"] - 4, 4, 20, 0.05, 10, 4) < 0.80 if kq["so_cum"] > 4 else True
    assert kq["tong_nguoi"] == kq["so_cum"] * 5 * 20
    assert CMB.luc_stepped_wedge(16, 4, 20, 0.05, 10, 2) < CMB.luc_stepped_wedge(16, 4, 20, 0.05, 10, 3)


def test_stepped_wedge_tham_so_sai():
    with pytest.raises(ValueError):
        CMB.phuong_sai_stepped_wedge(10, 4, 20, 0.05, 10)  # 10 cụm không chia đều 4 bước
    with pytest.raises(ValueError):
        CMB.phuong_sai_stepped_wedge(8, 4, 20, 1.0, 10)
    with pytest.raises(ValueError):
        CMB.so_cum_stepped_wedge(4, 1, 0.5, 10, 0.001)  # hiệu ứng quá nhỏ ⇒ không đạt trong trần


# ─────────────────────────────────────────────────────────────────────────────────────── tinh() + nối dây kiem
def test_tinh_thieu_tham_so_va_chuoi_phai_co():
    assert any("«icc»" in x for x in CMB.tinh("stepped_wedge", {"so_buoc": 4, "n_moi_cum_ky": 20, "sd": 1,
                                                               "hieu_ung": 1})["loi"])
    assert any("«p1»" in x for x in CMB.tinh("single_arm", {"p0": 0.1, "p1": "cao"})["loi"])
    assert CMB.tinh("single_arm", {"p0": 0.1, "p1": 0.3})["can_co"] == ["1/10", "5/29"]
    assert CMB.tinh("single_arm", {"p0": 0.1, "p1": 0.3, "loai": "minimax"})["can_co"] == ["1/15", "5/25"]
    assert CMB.tinh("single_arm", {"p0": 0.1, "p1": 0.3, "loai": "nhanh"})["loi"]
    sw = CMB.tinh("stepped_wedge", THAM_SO_HOP_LE["stepped_wedge"]["tham_so"])
    assert sw["loi"] == [] and sw["can_co"] == ["8 cụm"]
    thieu_luc = CMB.tinh("stepped_wedge", {**THAM_SO_HOP_LE["stepped_wedge"]["tham_so"], "so_cum": 4})
    assert any("chỉ đạt lực" in x and "≥ 8 cụm" in x for x in thieu_luc["loi"])
    assert CMB.tinh("stepped_wedge", {**THAM_SO_HOP_LE["stepped_wedge"]["tham_so"], "so_buoc": 2.5})["loi"]


@pytest.mark.parametrize("ma", sorted(THAM_SO_HOP_LE))
def test_kiem_tinh_lai_tu_tham_so(ma):
    k = _khoi(ma)
    assert BT.kiem(_meta(k)) == []
    k["co_mau"]["ket_qua"] = "99 cụm, 3/40 → 9/77"
    assert any("không khớp bộ tính" in x for x in BT.kiem(_meta(k)))
    k = _khoi(ma)
    k["co_mau"].pop("tham_so")
    assert any("«tham_so»" in x for x in BT.kiem(_meta(k)))
    k = _khoi(ma)
    k["co_mau"]["tham_so"] = {key: "chưa biết" for key in k["co_mau"]["tham_so"]}
    assert any("không phải số" in x for x in BT.kiem(_meta(k)))
    dong = "\n".join(BT.muc_sap(_meta(_khoi(ma))))
    assert "**Bộ tính của hệ tính lại (tools/co_mau_bien_the.py):**" in dong
    assert all(x in dong for x in CMB.tinh(ma, THAM_SO_HOP_LE[ma]["tham_so"])["can_co"])
    assert BT.kiem_sap(_meta(_khoi(ma)), "## §1 X\n" + dong) == []


def test_bien_the_chua_co_bo_tinh_khong_doi_tham_so():
    for ma in CMB.BIEN_THE_CHUA_CO_BO_TINH:
        assert BT.BIEN_THE[ma]["co_mau"] == "rieng", ma
        assert BT.kiem(_meta(_khoi(ma))) == [] and BT.mo_ta_bo_tinh(_meta(_khoi(ma))) == ""
    rieng = {m for m, bt in BT.BIEN_THE.items() if bt["co_mau"] == "rieng"}
    assert rieng == set(CMB.BIEN_THE_CO_BO_TINH) | set(CMB.BIEN_THE_CHUA_CO_BO_TINH)


def test_cli(capsys):
    assert CMB.main(["simon", "--p0", "0.10", "--p1", "0.30"]) == 0
    out = capsys.readouterr().out
    assert "1/10 → 5/29" in out and "1/15 → 5/25" in out and "PMID 2702835" in out
    assert CMB.main(["stepped-wedge", "--buoc", "4", "--n", "20", "--icc", "0.05", "--sd", "10",
                     "--hieu-ung", "4"]) == 0
    assert re.search(r"8 cụm × 4 bước", capsys.readouterr().out)
    assert CMB.main(["simon", "--p0", "0.4", "--p1", "0.2"]) == 1


# ─────────────────────────────────────────────────────────────────────────── ngẫu nhiên Mendel (Brion 2013)
#: Bảng 1 của Brion 2013 (PMC3807619), cột «Theoretical» — lực theo phân phối chuẩn thay thế (một đuôi của kiểm định
#: hai phía α = 0,05), không nhiễu XY. Hàng: n × ρ² (0,005 · 0,01 · 0,05 · 0,10); cột: β_yx = 0,0 · 0,1 · 0,3 · 0,5.
#: Tham số mô phỏng Pierce 2011 tương ứng: phương sai phần dư của X và của Y đều bằng 1 ⇒ σx² = 1/(1 − ρ²),
#: σy² = 1 + β²·σx² (64/64 ô khớp tới 2 chữ số thập phân — đo 01/12/2026).
_BRION_BANG_1 = {
    500: [[.025, .04, .07, .12], [.025, .04, .10, .20], [.025, .07, .34, .73], [.025, .11, .61, .96]],
    1000: [[.025, .04, .10, .20], [.025, .05, .16, .36], [.025, .11, .59, .95], [.025, .18, .89, 1.00]],
    5000: [[.025, .07, .32, .71], [.025, .11, .57, .94], [.025, .37, 1.00, 1.00], [.025, .65, 1.00, 1.00]],
    10000: [[.025, .11, .57, .94], [.025, .17, .85, 1.00], [.025, .63, 1.00, 1.00], [.025, .92, 1.00, 1.00]],
}


def test_brion_tai_lap_bang_1_ca_64_o():
    z = CMB._N.inv_cdf(0.975)
    lech = []
    for n, hang in _BRION_BANG_1.items():
        for r2, dong in zip((0.005, 0.01, 0.05, 0.10), hang):
            for beta, mong in zip((0.0, 0.1, 0.3, 0.5), dong):
                vx = 1 / (1 - r2)
                ncp = CMB.ncp_mr(n, r2, beta, var_x=vx, var_y=1 + beta * beta * vx)
                luc = CMB._N.cdf(math.sqrt(ncp) - z)
                ok = abs(luc - 0.025) < 1e-12 if mong == .025 else round(luc, 2) == mong
                if not ok:
                    lech.append((n, r2, beta, round(luc, 4), mong))
    assert lech == []


def test_brion_luc_hai_phia_khop_chi_binh_phuong_khong_trung_tam():
    stats = pytest.importorskip("scipy.stats")
    for n, r2, beta, bo in ((500, 0.05, 0.3, None), (20000, 0.01, 0.05, None), (3000, 0.03, 0.1, 0.25),
                            (800, 0.10, -0.2, -0.1)):
        ncp = CMB.ncp_mr(n, r2, beta, beta_ols=bo)
        for alpha in (0.05, 0.01):
            mong = stats.ncx2.sf(stats.chi2.ppf(1 - alpha, 1), 1, ncp)
            assert CMB.luc_mr(n, r2, beta, alpha, beta_ols=bo) == pytest.approx(mong, abs=1e-9)
    assert CMB.luc_mr(1000, 0.02, 0.0) == pytest.approx(0.05, abs=1e-12)


def test_brion_ncp_chuan_hoa_va_nhieu_xy():
    assert CMB.ncp_mr(1000, 0.02, 0.1) == pytest.approx(1000 * 0.02 * 0.01 / 0.99, rel=1e-12)
    # Có nhiễu XY: chép đúng phương trình (3) — kiểm từng hạng tử bằng số tay.
    n, r2, b, bo, vx, vy = 2000, 0.04, 0.2, 0.35, 1.5, 2.0
    tu = (n * r2 * vx) * (b + (bo - b) * vx / (n * r2)) ** 2
    mau = vy - vx * b * (2 * bo - b)
    assert CMB.ncp_mr(n, r2, b, vx, vy, bo) == pytest.approx(tu / mau, rel=1e-12)
    assert CMB.ncp_mr(n, r2, b, vx, vy, bo) != pytest.approx(CMB.ncp_mr(n, r2, b, vx, vy), rel=1e-3)
    for sai in ((0, 0.02, 0.1), (100, 0.0, 0.1), (100, 1.0, 0.1)):
        with pytest.raises(ValueError):
            CMB.ncp_mr(*sai)
    with pytest.raises(ValueError, match="không nhất quán"):
        CMB.ncp_mr(100, 0.02, 1.2)


def test_brion_co_mau_nho_nhat():
    kq = CMB.co_mau_mr(0.02, 0.1)
    assert kq["n"] == 38852 and kq["luc"] >= 0.80 > CMB.luc_mr(kq["n"] - 1, 0.02, 0.1)
    kq = CMB.co_mau_mr(0.05, 0.2, alpha=0.01, luc=0.90, var_x=2.0, var_y=3.0, beta_ols=0.3)
    assert kq["n"] >= kq["n_don_dieu"] and kq["luc"] >= 0.90
    assert CMB.luc_mr(kq["n"] - 1, 0.05, 0.2, 0.01, 2.0, 3.0, 0.3) < 0.90
    # Công cụ rất yếu + nhiễu XY mạnh: ở n nhỏ «lực» gần 1 chỉ vì 2SLS chệch về OLS — không được nhận n đó.
    assert CMB.luc_mr(2, 0.001, 0.05, beta_ols=0.5) > 0.99
    kq = CMB.co_mau_mr(0.001, 0.05, beta_ols=0.5)
    assert kq["n_don_dieu"] == 9000 and kq["n"] >= 9000 and kq["luc"] >= 0.80
    with pytest.raises(ValueError, match="không có hiệu ứng"):
        CMB.co_mau_mr(0.02, 0.0)
    with pytest.raises(ValueError, match="người"):
        CMB.co_mau_mr(1e-9, 1e-4)


def test_tinh_mr():
    kq = CMB.tinh("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1})
    assert kq["loi"] == [] and kq["can_co"] == ["38852 người"]
    thieu = CMB.tinh("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1, "n": 3000})
    assert any("chỉ đạt lực" in x and "≥ 38852 người" in x for x in thieu["loi"])
    chech = CMB.tinh("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1, "beta_ols": 0.5, "n": 10})
    assert any("độ chệch 2SLS" in x for x in chech["loi"])
    nhi = CMB.tinh("mendelian_randomization", {"ket_cuc": "nhi_phan"})
    assert nhi["loi"] == [] and nhi["can_co"] == [] and nhi["chua_do"] and nhi["mo_ta"].startswith("⚪")
    assert CMB.tinh("mendelian_randomization", {"ket_cuc": "dem", "r2_xz": 0.02, "beta_yx": 0.1})["loi"]
    assert CMB.tinh("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1, "var_x": "x"})["loi"]
    assert CMB.tinh("mendelian_randomization", {"r2_xz": 0.02, "beta_yx": 0.1, "n": 2.5})["loi"]


def test_mr_nhi_phan_la_cho_trong_khong_chan_khong_xanh():
    k = _khoi("mendelian_randomization")
    k["co_mau"]["tham_so"] = {"ket_cuc": "nhi_phan"}
    k["co_mau"]["ket_qua"] = "Burgess 2014: 12 000 ca bệnh"
    assert BT.kiem(_meta(k)) == []
    assert BT.mo_ta_bo_tinh(_meta(k)).startswith("⚪")
    assert "⚪" in "\n".join(BT.muc_sap(_meta(k)))


def test_cli_mr(capsys):
    assert CMB.main(["mr", "--r2", "0.02", "--beta", "0.1"]) == 0
    out = capsys.readouterr().out
    assert "38852 người" in out and "PMID 24159078" in out
    assert CMB.main(["mr", "--r2", "0.02", "--beta", "0"]) == 1


# ─────────────────────────────────────────────────────────────────────────── bắt chéo 2×2 (Julious 2004)
#: 04/12/2026 — việc (b) của đề xuất nâng cấp. n chẵn nhỏ nhất đạt lực 80 %, α hai phía 0,05, t không trung tâm bậc tự
#: do n − 2 (đo bằng bộ tính, đối chiếu mô phỏng dưới đây): σw = 10/Δ = 5 và σw = 8/Δ = 4 cùng tỷ lệ ⇒ cùng n.
@pytest.mark.parametrize("sd, d, n", [(10, 5, 66), (8, 4, 66), (12, 5, 94), (8, 3.5, 84)])
def test_bat_cheo_co_mau_nho_nhat(sd, d, n):
    from statistics import NormalDist

    pytest.importorskip("scipy")
    kq = CMB.co_mau_bat_cheo(sd, d)
    assert (kq["n"], kq["moi_trinh_tu"]) == (n, n // 2)
    assert kq["luc"] >= 0.80 > CMB.luc_bat_cheo(n - 2, sd, d)  # n chẵn NHỎ NHẤT
    z = NormalDist().inv_cdf
    assert n >= 2 * (z(0.975) + z(0.80)) ** 2 * sd ** 2 / d ** 2  # t không trung tâm ≥ xấp xỉ chuẩn của cùng bài
    assert CMB.luc_bat_cheo(n, sd, -d) == pytest.approx(kq["luc"])  # hai phía: dấu hiệu ứng không đổi lực


def test_bat_cheo_luc_khop_mo_phong_phan_tich_hieu_giai_doan():
    """Mô phỏng độc lập: hiệu ứng ngẫu nhiên của người (σb = 15, triệt tiêu trong so sánh trong người), hiệu ứng giai
    đoạn 3, σw = 10, Δ = 5, n = 66 (33 AB + 33 BA); phân tích chuẩn của bắt chéo 2×2 = kiểm định t hai mẫu trên hiệu
    (giai đoạn 1 − giai đoạn 2) giữa hai trình tự. Lực mô phỏng phải khớp bộ tính (sai số chuẩn ≈ 0,006 với 4000
    lượt)."""
    np = pytest.importorskip("numpy")
    stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(20261204)
    lan, m, sw, d, pi = 4000, 33, 10.0, 5.0, 3.0
    b_ab, b_ba = rng.normal(0, 15, (lan, m)), rng.normal(0, 15, (lan, m))
    y1_ab = b_ab + d + rng.normal(0, sw, (lan, m))           # AB: giai đoạn 1 nhận A (hiệu Δ so với B)
    y2_ab = b_ab + pi + rng.normal(0, sw, (lan, m))          #     giai đoạn 2 nhận B
    y1_ba = b_ba + rng.normal(0, sw, (lan, m))               # BA: giai đoạn 1 nhận B
    y2_ba = b_ba + pi + d + rng.normal(0, sw, (lan, m))      #     giai đoạn 2 nhận A
    p = stats.ttest_ind(y1_ab - y2_ab, y1_ba - y2_ba, axis=1).pvalue
    assert float(np.mean(p < 0.05)) == pytest.approx(CMB.luc_bat_cheo(66, sw, d), abs=0.025)


def test_tinh_bat_cheo():
    pytest.importorskip("scipy")
    kq = CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4})
    assert kq["loi"] == [] and kq["can_co"] == ["66 người"] and "33 mỗi trình tự" in kq["mo_ta"]
    thieu = CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 60})
    assert any("chỉ đạt lực" in x and "≥ 66 người" in x for x in thieu["loi"]) and thieu["can_co"] == ["60 người"]
    du = CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 70})
    assert du["loi"] == [] and du["ket_qua"]["n"] == 70 and du["ket_qua"]["luc"] > 0.80
    assert CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 61})["loi"]  # lẻ: hai trình tự không cân bằng
    # lẻ nhưng ĐỦ lực (≥ 66): lỗi phải đến từ luật «n chẵn», không mượn lỗi thiếu lực (61 thiếu lực nên che mất luật)
    le = CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 67})
    assert any("chẵn" in x for x in le["loi"]) and le["ket_qua"] is None
    with pytest.raises(ValueError, match="chẵn"):
        CMB.luc_bat_cheo(67, 8, 4)
    assert CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 60.5})["loi"]
    assert CMB.tinh("crossover", {"sd_trong": 8})["loi"]
    assert CMB.tinh("crossover", {"sd_trong": 0, "hieu_ung": 4})["loi"]
    assert CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 0})["loi"]
    nt = CMB.n_toi_thieu("crossover", {"sd_trong": 8, "hieu_ung": 4, "n": 70})
    assert (nt["n"], nt["so_nhom"], nt["loi"]) == (66, 2, [])  # n khai bị bỏ: đây là mức TỐI THIỂU
    assert CMB.n_toi_thieu("crossover", {"sd_trong": 8, "hieu_ung": 4}, he_so=0.8)["n"] == 102


def test_bat_cheo_thieu_scipy_la_cho_trong(monkeypatch):
    """Thiếu scipy ⇒ ⚪ «chưa đo được» (không chặn, không xanh) — không bao giờ nuốt thành con số."""
    import builtins

    goc = builtins.__import__

    def gia(name, *a, **k):
        if name == "scipy" or name.startswith("scipy."):
            raise ImportError("giả lập thiếu scipy")
        return goc(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", gia)
    kq = CMB.tinh("crossover", {"sd_trong": 8, "hieu_ung": 4})
    assert kq["loi"] == [] and kq["ket_qua"] is None and kq["chua_do"] and kq["mo_ta"].startswith("⚪")
    k = _khoi("crossover")
    assert BT.kiem(_meta(k)) == [] and BT.mo_ta_bo_tinh(_meta(k)).startswith("⚪")


def test_cli_bat_cheo(capsys):
    pytest.importorskip("scipy")
    assert CMB.main(["bat-cheo", "--sd-trong", "10", "--hieu-ung", "5"]) == 0
    out = capsys.readouterr().out
    assert "66 người (33 mỗi trình tự)" in out and "PMID 15195324" in out
    assert CMB.main(["bat-cheo", "--sd-trong", "10", "--hieu-ung", "0"]) == 1
