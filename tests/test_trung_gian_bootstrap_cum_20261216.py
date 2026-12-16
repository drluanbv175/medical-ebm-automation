"""Phân tích trung gian: KTC bằng bootstrap phi tham số lấy mẫu lại theo cụm (16/12/2026).

Bác sĩ duyệt Q5 = A ngày 14/12/2026 (gói `audit/GOI-QUYET-DINH-LOI-RA-KHOA_20261214.md`): SAP C1a §5 tính KTC phân tích
trung gian bằng bootstrap phi tham số lấy mẫu lại theo cụm bàn khám (Tingley 2014, doi:10.18637/jss.v059.i05, Bảng 1 —
trung gian và kết cục cùng là `polr` thì gói `mediation` chỉ ước lượng được bằng bootstrap phi tham số). Bộ máy trước đó
chỉ có mô phỏng quasi-Bayes (không tính cụm). Test giữ: cấu hình sai bị chặn; mặc định vẫn quasi-Bayes; nhánh bootstrap
lấy mẫu theo CỤM, ước lượng điểm từ toàn bộ dữ liệu (không đổi theo hạt giống), độ nhạy áp ở từng lần lặp, và KTC rộng
hơn quasi-Bayes khi dữ liệu có gom cụm thật.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
sys.path.insert(0, str(GOC))

import phan_tich_sap_bo_sung as P  # noqa: E402

from tests.test_phan_tich_sap_bo_sung_20261122 import CO_R, CO_SO, _chay_r, _gia_lap  # noqa: E402

TG = dict(CO_SO, m="m", nguong_hai_long=4)


@pytest.mark.parametrize("ch", [
    dict(TG, phuong_phap="bootstrap_cum", so_lap=200, hat_giong=3),
    dict(TG, phuong_phap="bootstrap_cum"),  # vắng so_lap ⇒ mặc định 1000
    dict(TG, phuong_phap="quasi_bayes", so_mo_phong=500),
])
def test_cau_hinh_trung_gian_hop_le(ch):
    assert P.kiem_cau_hinh("trung_gian", ch) == []


@pytest.mark.parametrize("ch,mau", [
    ({k: v for k, v in dict(TG, phuong_phap="bootstrap_cum").items() if k != "cum"}, "cần cột cụm"),
    (dict(TG, phuong_phap="bootstrap_cum", so_lap=100), "ít nhất 200 lần lặp"),
    (dict(TG, phuong_phap="bootstrap"), "chỉ nhận quasi_bayes, bootstrap_cum"),
])
def test_cau_hinh_trung_gian_sai_bi_bat(ch, mau):
    loi = P.kiem_cau_hinh("trung_gian", ch)
    assert any(mau in x for x in loi), loi


def test_mac_dinh_van_la_quasi_bayes_va_bootstrap_mac_dinh_1000_lan():
    df = _gia_lap(n=60, K=5)
    ch, _, _, _ = P.chuan_bi_r("trung_gian", dict(TG), df)
    assert ch["phuong_phap"] == "quasi_bayes" and "so_lap" not in ch
    ch, _, cot, _ = P.chuan_bi_r("trung_gian", dict(TG, phuong_phap="bootstrap_cum"), df)
    assert ch["so_lap"] == 1000 and "ban" in cot


@pytest.fixture(scope="module")
def ket_qua(tmp_path_factory):
    if not CO_R:
        pytest.skip("máy không có Rscript")
    df = _gia_lap(x_m=-0.04)
    ra = {}
    for ten, ch in (("qb", dict(TG, so_mo_phong=1000, hat_giong=1)),
                    ("b1", dict(TG, phuong_phap="bootstrap_cum", so_lap=200, hat_giong=1)),
                    ("b2", dict(TG, phuong_phap="bootstrap_cum", so_lap=200, hat_giong=2))):
        ra[ten], _ = _chay_r("trung_gian", ch, df, tmp_path_factory.mktemp(ten))
    return ra


def _rong(u):
    return u["ci_95"][1] - u["ci_95"][0]


def test_bootstrap_lay_mau_theo_cum_va_dem_lan_lap(ket_qua):
    b = ket_qua["b1"]
    assert b["phuong_phap"] == "bootstrap_cum" and ket_qua["qb"]["phuong_phap"] == "quasi_bayes"
    bs = b["bootstrap"]
    assert bs["cum"] == "ban" and bs["so_cum"] == 25 and bs["so_lap"] == 200
    assert bs["dung"] + bs["hong"] == 200 and bs["dung"] >= 200 - 10


def test_bootstrap_uoc_luong_dung_chieu_va_cong_don(ket_qua):
    u = ket_qua["b1"]["uoc_luong"]
    assert u["acme_dieu_kien_x0"]["uoc_luong"] < 0 and u["acme_dieu_kien_x1"]["uoc_luong"] < 0
    for k in ("acme", "ade", "tong"):
        lo, hi = u[k]["ci_95"]
        assert lo <= u[k]["uoc_luong"] <= hi
    # ước lượng điểm từ CÙNG một bộ tham số toàn dữ liệu ⇒ tổng = gián tiếp + trực tiếp đúng tuyệt đối
    assert u["tong"]["uoc_luong"] == pytest.approx(u["acme"]["uoc_luong"] + u["ade"]["uoc_luong"], abs=1e-12)


def test_bootstrap_uoc_luong_diem_tu_toan_du_lieu_khong_doi_theo_hat_giong(ket_qua):
    u1, u2 = ket_qua["b1"]["uoc_luong"], ket_qua["b2"]["uoc_luong"]
    for k in ("acme", "ade", "tong", "ty_le_trung_gian"):
        assert u1[k]["uoc_luong"] == pytest.approx(u2[k]["uoc_luong"], abs=1e-12)
    assert u1["acme"]["ci_95"] != u2["acme"]["ci_95"]


def test_bootstrap_do_nhay_ap_o_tung_lan_lap(ket_qua):
    dn = ket_qua["b1"]["do_nhay"]
    assert list(dn) == ["25%", "50%", "75%", "100%"]
    het = dn["100%"]["acme"]
    assert het["uoc_luong"] == pytest.approx(0, abs=1e-12)
    assert het["ci_95"][0] == pytest.approx(0, abs=1e-12) and het["ci_95"][1] == pytest.approx(0, abs=1e-12)
    a = [abs(dn[k]["acme"]["uoc_luong"]) for k in ("25%", "50%", "75%")]
    assert a[0] > a[1] > a[2] > 0


def test_bootstrap_cum_ktc_rong_hon_quasi_bayes_khi_co_gom_cum(ket_qua):
    # dữ liệu giả lập có hiệu ứng cụm ở cả phơi nhiễm và kết cục ⇒ KTC tính cụm phải rộng hơn KTC bỏ qua cụm
    qb, b = ket_qua["qb"]["uoc_luong"], ket_qua["b1"]["uoc_luong"]
    assert _rong(b["tong"]) > 1.15 * _rong(qb["tong"])


# ── Chốt thuần Python trên DÒNG THI HÀNH của khối R (16/12/2026) ──────────────────────────────────────────────────────
# Sổ đột biến định kỳ chạy trên CI không có R (hợp đồng `.github/workflows/dot-bien-dinh-ky.yml`: «test trong sổ là test
# thuần Python»). Các test hành vi ở trên cần Rscript nên bị bỏ qua trên CI ⇒ bốn đột biến TGB-R-* «sống sót» ở tàu gộp
# #682 dù trên máy có R đều bị bắt. Các chốt dưới đây đọc mã R của nhánh bootstrap_cum (bỏ dòng chú thích) và đòi đúng
# bốn bất biến: lấy mẫu theo CỤM, ước lượng điểm từ mô hình toàn dữ liệu, độ nhạy áp ở từng lần lặp, đếm đủ lần hỏng.
import re  # noqa: E402

import cau_noi_r as CR  # noqa: E402


def _ma_r_nhanh_bootstrap() -> list[str]:
    """Các dòng mã R thi hành (đã bỏ chú thích) của khối `if (la_boot) { … } else {` trong R_TRUNG_GIAN."""
    dong = [d.split("#", 1)[0].rstrip() for d in CR.R_TRUNG_GIAN.splitlines()]
    dau = dong.index("if (la_boot) {")
    cuoi = dong.index("} else {", dau)
    return [d.strip() for d in dong[dau + 1:cuoi] if d.strip()]


def test_r_bootstrap_lay_mau_lai_theo_cum_khong_theo_dong():
    ma = _ma_r_nhanh_bootstrap()
    assert "chon <- sample(ds_cum, length(ds_cum), replace = TRUE)" in ma
    idx = [d for d in ma if d.startswith("idx <- ")]
    assert idx == ["idx <- unlist(lapply(chon, function(cc) which(cum == cc)), use.names = FALSE)"], idx


def test_r_bootstrap_uoc_luong_diem_tu_mo_hinh_toan_du_lieu():
    ma = " ".join(_ma_r_nhanh_bootstrap())
    assert re.search(r"uoc_luong = tom\(mau\[\[1\]\], mle\(K0, 1\)\)", ma), "ước lượng điểm phải là mle(K0, 1)"
    assert re.search(r"acme = tom\(mau\[\[i \+ 1\]\], mle\(K0, HE_SO_NHAY\[i\]\)\)\$acme", ma)


def test_r_bootstrap_do_nhay_ap_o_tung_lan_lap():
    ma = _ma_r_nhanh_bootstrap()
    assert "for (i in seq_along(he_so)) mau[[i]] <- rbind(mau[[i]], mle(K, he_so[i]))" in ma


def test_r_bootstrap_dem_du_lan_lap_hong():
    ma = _ma_r_nhanh_bootstrap()
    assert "if (is.null(K)) { hong <- hong + 1L; next }" in ma
    assert [d for d in ma if d.startswith("dung <- ")] == ["dung <- CH$so_lap - hong"]
