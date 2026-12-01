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
