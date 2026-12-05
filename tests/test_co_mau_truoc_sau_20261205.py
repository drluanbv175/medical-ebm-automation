#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M7 (kiểm toán hệ nghiên cứu 05/12/2026): bộ tính cỡ mẫu G3 cho biến thể TRƯỚC–SAU ghép cặp.

Trước bản này `before_after` nằm trong `BIEN_THE_CHUA_CO_BO_TINH` ⇒ con số ở `co_mau` của đề tài trước–sau không được
máy tính lại (⚪). Kiểm HÀNH VI: kết cục liên tục — t ghép cặp, lực chính xác theo t không trung tâm (Dupont & Plummer
1990, PMID 2161310), n NHỎ NHẤT đạt lực, σ_d suy từ σ và ρ đúng đẳng thức phương sai; kết cục nhị phân — McNemar theo
phương trình (3) của Connor 1987 (PMID 3567305), tương đương dạng tham số hoá theo tỷ số ô bất tương hợp; cả hai kiểm
lại bằng MÔ PHỎNG (hạt cố định); không ghép cặp ⇒ ⚪; khai sai ⇒ lỗi rõ; G1-AUTO-02f và G3 đọc đúng bộ tính."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as C  # noqa: E402

_N = NormalDist()


# ───────────────────────────────────────────────────────────────────────────── kết cục liên tục
def test_lien_tuc_n_nho_nhat_dat_luc():
    kq = C.co_mau_truoc_sau_lien_tuc(12, 5)
    assert kq["n"] == 48 and kq["luc"] >= 0.80
    assert C.luc_truoc_sau_lien_tuc(47, 12, 5) < 0.80, "n phải NHỎ NHẤT đạt lực"


def test_lien_tuc_khong_duoi_xap_xi_chuan():
    """Phép thử t cần NHIỀU hơn xấp xỉ chuẩn (đuôi t dày hơn) — n không được thấp hơn ⌈(z₁₋α/₂ + z₁₋β)²σ²/Δ²⌉."""
    for sdh, d in ((12, 5), (10, 3), (6, 4)):
        xap_xi = math.ceil(((_N.inv_cdf(0.975) + _N.inv_cdf(0.80)) * sdh / d) ** 2)
        assert C.co_mau_truoc_sau_lien_tuc(sdh, d)["n"] >= xap_xi


def test_sd_hieu_tu_tuong_quan_dung_dang_thuc_phuong_sai():
    assert C.sd_hieu_tu_tuong_quan(12, 0.5) == pytest.approx(12.0)
    assert C.sd_hieu_tu_tuong_quan(10, 0.8) == pytest.approx(10 * math.sqrt(0.4))
    a = C.tinh("before_after", {"hieu_ung": 5, "sd": 12, "tuong_quan": 0.5})
    b = C.tinh("before_after", {"hieu_ung": 5, "sd_hieu": 12})
    assert a["ket_qua"]["n"] == b["ket_qua"]["n"] == 48 and not a["loi"] and not b["loi"]
    assert "σ·√(2(1 − ρ))" in a["mo_ta"] and "σ·√" not in b["mo_ta"]


def test_lien_tuc_mo_phong_khop_luc_chinh_xac():
    np = pytest.importorskip("numpy")
    stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(20261205)
    for sdh, d in ((12, 5), (6, 4)):
        kq = C.co_mau_truoc_sau_lien_tuc(sdh, d)
        n = kq["n"]
        dd = rng.normal(d, sdh, size=(4000, n))
        t = dd.mean(1) / (dd.std(1, ddof=1) / math.sqrt(n))
        mo_phong = float(np.mean(np.abs(t) > stats.t.ppf(0.975, n - 1)))
        assert abs(mo_phong - kq["luc"]) < 0.025


# ───────────────────────────────────────────────────────────────────────────── kết cục nhị phân (Connor 1987)
def _connor_tay(ps, pt, alpha=0.05, luc=0.80):
    psi, d = ps + pt, ps - pt
    za, zb = _N.inv_cdf(1 - alpha / 2), _N.inv_cdf(luc)
    return math.ceil(((za * math.sqrt(psi) + zb * math.sqrt(psi - d * d)) / d) ** 2)


def _connor_ty_so(ps, pt, alpha=0.05, luc=0.80):
    """Dạng tham số hoá theo tỷ số hai ô bất tương hợp ψ_r = p₁₀/p₀₁ và tỷ lệ bất tương hợp π_d (SAS METHOD=CONNOR)."""
    r, pd = ps / pt, ps + pt
    za, zb = _N.inv_cdf(1 - alpha / 2), _N.inv_cdf(luc)
    return math.ceil((za * (r + 1) + zb * math.sqrt((r + 1) ** 2 - (r - 1) ** 2 * pd)) ** 2 / ((r - 1) ** 2 * pd))


@pytest.mark.parametrize("ps,pt", [(0.25, 0.10), (0.15, 0.05), (0.30, 0.20), (0.05, 0.20)])
def test_nhi_phan_dung_cong_thuc_connor_va_dang_ty_so(ps, pt):
    n = C.co_mau_truoc_sau_nhi_phan(ps, pt)["n"]
    assert n == _connor_tay(ps, pt) == _connor_ty_so(ps, pt)
    assert C.luc_truoc_sau_nhi_phan(n, ps, pt) >= 0.80 > C.luc_truoc_sau_nhi_phan(n - 1, ps, pt)


def test_nhi_phan_mo_phong_mcnemar_bao_thu():
    np = pytest.importorskip("numpy")
    stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(20261205)
    for ps, pt in ((0.25, 0.10), (0.15, 0.05)):
        n = C.co_mau_truoc_sau_nhi_phan(ps, pt)["n"]
        x = rng.multinomial(n, [ps, pt, 1 - ps - pt], size=4000)
        b, c = x[:, 0], x[:, 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            z2 = np.where(b + c > 0, (b - c) ** 2 / (b + c), 0.0)
        assert float(np.mean(z2 > stats.chi2.ppf(0.95, 1))) >= 0.78  # Connor bảo thủ: lực thực ≈ hoặc > 80 %


def test_nhi_phan_tinh_qua_cua_chung():
    kq = C.tinh("before_after", {"ket_cuc": "nhi_phan", "p_chi_sau": 0.25, "p_chi_truoc": 0.10})
    assert not kq["loi"] and kq["ket_qua"]["n"] == 120 and kq["can_co"] == ["120 người"]
    assert "McNemar — Connor 1987" in kq["mo_ta"] and "35,0%" in kq["mo_ta"]


@pytest.mark.parametrize("ts,manh", [
    ({"ket_cuc": "nhi_phan", "p_chi_sau": 0.2, "p_chi_truoc": 0.2}, "không có thay đổi"),
    ({"ket_cuc": "nhi_phan", "p_chi_sau": 0.8, "p_chi_truoc": 0.4}, "tổng"),
    ({"ket_cuc": "nhi_phan", "p_chi_sau": 1.0, "p_chi_truoc": 0.0}, "ψ − δ²"),
    ({"ket_cuc": "nhi_phan", "p_chi_sau": 0.2}, "«p_chi_truoc»"),
])
def test_nhi_phan_tham_so_sai_bao_ro(ts, manh):
    kq = C.tinh("before_after", ts)
    assert kq["ket_qua"] is None and any(manh in x for x in kq["loi"])


# ───────────────────────────────────────────────────────────────────────────── cổng chung của `tinh`
def test_khong_ghep_cap_la_chua_do_khong_loi():
    for v in (False, "khong", "false"):
        kq = C.tinh("before_after", {"ghep_cap": v, "hieu_ung": 5, "sd_hieu": 12})
        assert kq.get("chua_do") is True and kq["loi"] == [] and kq["ket_qua"] is None
        assert "không ghép cặp" in kq["mo_ta"]


@pytest.mark.parametrize("ts,manh", [
    ({"sd_hieu": 12}, "«hieu_ung»"),
    ({"hieu_ung": 5}, "«sd_hieu»"),
    ({"hieu_ung": 5, "sd": 12}, "«tuong_quan»"),
    ({"hieu_ung": 5, "sd_hieu": 12, "sd": 12, "tuong_quan": 0.5}, "CẢ «sd_hieu»"),
    ({"hieu_ung": 5, "sd_hieu": 12, "ket_cuc": "thu_tu"}, "«lien_tuc» hoặc «nhi_phan»"),
    ({"hieu_ung": 5, "sd": 12, "tuong_quan": 1.0}, "tuong_quan"),
    ({"hieu_ung": 5, "sd_hieu": 12, "n": 10.5}, "n phải là số nguyên"),
])
def test_lien_tuc_khai_sai_bao_ro(ts, manh):
    kq = C.tinh("before_after", ts)
    assert kq["ket_qua"] is None and any(manh in x for x in kq["loi"]), kq


def test_n_khai_thieu_luc_bi_bao_du_luc_thi_khong():
    thieu = C.tinh("before_after", {"hieu_ung": 5, "sd_hieu": 12, "n": 40})
    assert any("n=40 chỉ đạt lực" in x and "cần ≥ 48 người" in x for x in thieu["loi"])
    du = C.tinh("before_after", {"hieu_ung": 5, "sd_hieu": 12, "n": 60})
    assert du["loi"] == [] and du["ket_qua"]["n"] == 60 and du["can_co"] == ["60 người"]
    nhi = C.tinh("before_after", {"ket_cuc": "nhi_phan", "p_chi_sau": 0.25, "p_chi_truoc": 0.10, "n": 100})
    assert any("n=100 chỉ đạt lực" in x and "cần ≥ 120 người" in x for x in nhi["loi"])


def test_thieu_scipy_lien_tuc_la_chua_do(monkeypatch):
    monkeypatch.setitem(sys.modules, "scipy", None)
    kq = C.tinh("before_after", {"hieu_ung": 5, "sd_hieu": 12})
    assert kq.get("chua_do") is True and kq["loi"] == [] and "scipy" in kq["mo_ta"]


# ───────────────────────────────────────────────────────────────────────────── G3 (n_toi_thieu) và G1 (khối biến thể)
def test_n_toi_thieu_nguon_theo_loai_ket_cuc_va_bo_n_da_khai():
    lt = C.n_toi_thieu("before_after", {"hieu_ung": 5, "sd_hieu": 12, "n": 500})
    assert lt["n"] == 48 and lt["so_nhom"] == 1 and lt["don_vi"] == "nguoi"
    assert lt["nguon"] == "Dupont & Plummer 1990, PMID 2161310"
    nhi = C.n_toi_thieu("before_after", {"ket_cuc": "nhi_phan", "p_chi_sau": 0.25, "p_chi_truoc": 0.10})
    assert nhi["n"] == 120 and nhi["nguon"] == "Connor 1987, PMID 3567305"


def test_n_toi_thieu_he_so_do_nhay():
    assert C.n_toi_thieu("before_after", {"hieu_ung": 5, "sd_hieu": 12}, he_so=0.5)["n"] == \
        C.co_mau_truoc_sau_lien_tuc(12, 2.5)["n"]
    # nhị phân: giữ ψ = 0,35, nhân δ = 0,15 × 0,5 ⇒ p₁₀ = 0,2125, p₀₁ = 0,1375
    assert C.n_toi_thieu("before_after", {"ket_cuc": "nhi_phan", "p_chi_sau": 0.25, "p_chi_truoc": 0.10},
                         he_so=0.5)["n"] == _connor_tay(0.2125, 0.1375)


def _meta(co_mau):
    bt = BT.BIEN_THE["before_after"]
    k = {"ma": "before_after", "ly_do": "câu hỏi thay đổi trong cùng người sau can thiệp"}
    k.update({khoa: f"{nhan}: nội dung thật" for khoa, nhan in bt["muc"]})
    k["co_mau"] = co_mau
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k}}}


def test_g1_kiem_ket_qua_khai_phai_khop_bo_tinh():
    cm = {"phuong_phap": "t ghép cặp", "nguon": "PMID 2161310; σ, ρ từ nghiên cứu thử",
          "tham_so": {"hieu_ung": 5, "sd": 12, "tuong_quan": 0.5}}
    assert BT.kiem(_meta({**cm, "ket_qua": "48 người, lực 80,7%"})) == []
    loi = BT.kiem(_meta({**cm, "ket_qua": "40 người"}))
    assert any("không khớp bộ tính — thiếu ['48 người']" in x for x in loi)
    loi = BT.kiem(_meta({k: v for k, v in cm.items() if k != "tham_so"} | {"ket_qua": "48 người"}))
    assert any("thiếu «tham_so»" in x for x in loi)


def test_g3_doc_bo_tinh_va_sap_18_in_nguon():
    meta = _meta({"phuong_phap": "t ghép cặp", "nguon": "PMID 2161310", "ket_qua": "48 người",
                  "tham_so": {"hieu_ung": 5, "sd_hieu": 12}})
    g3 = BT.co_mau_cho_g3(meta)
    assert g3["n"] == 48 and g3["nguon"] == "Dupont & Plummer 1990, PMID 2161310"
    sap = "\n".join(BT.muc_sap(meta))
    assert "PMID 2161310" in sap and "PMID 3567305" in sap and "Bộ tính của hệ tính lại" in sap
    assert {"2161310", "3567305"} <= set(BT.pmid_nguon(meta))


def test_so_bien_the_co_bo_tinh():
    assert "before_after" in C.BIEN_THE_CO_BO_TINH and "before_after" not in C.BIEN_THE_CHUA_CO_BO_TINH


def test_cli(capsys):
    assert C.main(["truoc-sau", "--hieu-ung", "5", "--sd", "12", "--tuong-quan", "0.5"]) == 0
    assert "48 người" in capsys.readouterr().out
    assert C.main(["truoc-sau", "--p-chi-sau", "0.25", "--p-chi-truoc", "0.10"]) == 0
    assert "120 người" in capsys.readouterr().out
    assert C.main(["truoc-sau", "--hieu-ung", "5"]) == 1
