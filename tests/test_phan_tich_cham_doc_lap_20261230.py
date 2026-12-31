"""Sửa phần phân tích G6 theo báo cáo người chấm độc lập (30/12/2026). Mỗi lỗi một nhóm kiểm thử; số đối chiếu tính lại
trong bài bằng công thức riêng (numpy, scipy, statsmodels gọi thẳng), không lấy từ bộ máy."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import bieu_do_bao_cao as BB  # noqa: E402
import bieu_do_mo_ta as MT  # noqa: E402
import chay_sap_g6 as CSG  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import kiem_them_g6 as KTG  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402

NHAN = {"y": "Gãy xương mới trong 3 năm (KẾT CỤC CHÍNH)", "g": "Dùng thuốc", "t": "Thời gian theo dõi (tháng)"}


@pytest.fixture(scope="module")
def thuan_tap() -> pd.DataFrame:
    r = np.random.default_rng(20261230)
    n = 900
    g, tuoi = r.integers(0, 2, n), r.normal(70, 8, n)
    bc = r.exponential(1 / (0.05 * np.exp(0.4 * g) / 12))
    kt = r.uniform(3, 60, n)
    t = np.minimum(np.minimum(bc, kt), 36.0)
    return pd.DataFrame({"y": ((bc <= kt) & (bc <= 36)).astype(int), "g": g, "tuoi": tuoi, "t": np.round(t, 3)})


# ───────────────────────── 1. theo dõi chưa tới mốc
def test_dem_nguoi_chua_toi_moc_va_ty_suat(thuan_tap):
    d = thuan_tap
    k = KTG.theo_doi_toi_moc(d, "y", "g", ["tuoi"], NHAN)
    chua = (d.y == 0) & (d.t < 36)
    assert (k["khong_bien_co_chua_toi_moc"], k["so_bien_co"], k["n"]) == (int(chua.sum()), int(d.y.sum()), len(d))
    assert k["pct_chua_toi_moc"] == round(100 * chua.mean(), 1) and k["du_moc"] is False
    for g in (0, 1):
        x = d[d.g == g]
        nam, bc = x.t.sum() / 12, int(x.y.sum())
        o = k["ty_suat"]["nhom"][str(g)]
        assert o["so_bien_co"] == bc and o["ty_suat"] == pytest.approx(100 * bc / nam, abs=0.006)
        assert o["CI_95"][0] == pytest.approx(100 * stats.chi2.ppf(0.025, 2 * bc) / 2 / nam, abs=0.01)
    assert f"{int(chua.sum())}/{len(d)}" in k["canh_bao"] and "3 năm" in k["canh_bao"]


def test_mo_hinh_bu_dan_nhan_ngoai_ke_hoach_va_dung_so(thuan_tap):
    import statsmodels.api as sm
    d = thuan_tap
    v = KTG.theo_doi_toi_moc(d, "y", "g", ["tuoi"], NHAN)["do_vung"]
    m = sm.GLM(d.y, sm.add_constant(d[["g", "tuoi"]]), family=sm.families.Poisson(),
               offset=np.log(d.t)).fit(cov_type="HC0")
    assert v["IRR"] == pytest.approx(math.exp(m.params["g"]), abs=1e-4)
    assert v["CI_95"] == pytest.approx(np.exp(m.conf_int().loc["g"]).tolist(), abs=1e-4)
    assert "ngoài kế hoạch" in v["nhan"]


@pytest.mark.parametrize("doi", ["khong_moc", "khong_bien_theo_doi", "du_moc"])
def test_khong_canh_bao_khi_khong_co_van_de(thuan_tap, doi):
    d, nhan = thuan_tap.copy(), dict(NHAN)
    if doi == "khong_moc":
        nhan["y"] = "Gãy xương mới"
    elif doi == "khong_bien_theo_doi":
        nhan["t"] = "Số tháng dùng thuốc"
    else:
        d.loc[d.y == 0, "t"] = 36.0
    k = KTG.theo_doi_toi_moc(d, "y", "g", [], nhan)
    assert k is None or (doi == "du_moc" and k["du_moc"] is True and "canh_bao" not in k)


def test_moc_qua_khu_khong_phai_thoi_han_ket_cuc():
    assert KTG.moc_ket_cuc("Nhập viện trong 12 tháng qua") is None
    assert KTG.moc_ket_cuc("Tử vong trong vòng 30 ngày") == (30.0, "ngày")


def test_bo_nnt_khi_theo_doi_chua_du(thuan_tap):
    k = KTG.theo_doi_toi_moc(thuan_tap, "y", "g", [], NHAN)
    res = {"outcome_type": "binary", "risk_diff": 0.1, "nnt": 10, "nnt_chinh_xac": 10.0, "nnt_ci_95": [5, 20],
           "nnt_tu": "tho"}
    ra = KTG.bo_nnt(res, k)
    assert not {"nnt", "nnt_chinh_xac", "nnt_ci_95", "nnt_tu"} & set(ra) and "3 năm" in ra["nnt_ghi_chu"]
    assert ra["risk_diff"] == 0.1 and KTG.bo_nnt(res, None) is res and KTG.bo_nnt(res, {"du_moc": True}) is res


# ───────────────────────── 2. dạng tuyến tính
def _cong(cong: float, n: int = 1500) -> pd.DataFrame:
    r = np.random.default_rng(7)
    g, x = r.integers(0, 2, n), r.normal(0, 1, n)
    return pd.DataFrame({"y": (r.random(n) < np.clip(0.25 * np.exp(0.2 * g + cong * (x ** 2 - 1)), 0, 1)).astype(int),
                         "g": g, "x": 50 + 10 * x})


@pytest.mark.parametrize("ho", ["poisson", "logistic"])
def test_tuyen_tinh_phat_hien_lech_va_dung_p(ho):
    import statsmodels.api as sm
    d = _cong(0.35)
    k = KTG.tuyen_tinh(d, "y", ["g"], ["x"], ho)
    X = sm.add_constant(d[["g", "x"]].assign(x2=(d.x - 50) ** 2))
    m = sm.GLM(d.y, X, family=sm.families.Poisson()).fit(cov_type="HC0") if ho == "poisson" else \
        sm.Logit(d.y, X).fit(disp=False)
    assert k["bien"] == [{"bien": "x", "p": pytest.approx(m.pvalues["x2"], abs=2e-4), "ket_qua": "lech"}]
    assert k["do_vung"]["uoc_luong"] == pytest.approx(math.exp(m.params["g"]), rel=2e-3)
    assert "ngoài kế hoạch" in k["do_vung"]["nhan"]


def test_tuyen_tinh_khong_lech_va_chua_do():
    d = _cong(0.0)
    assert KTG.tuyen_tinh(d, "y", ["g"], ["x"], "poisson")["bien"][0]["ket_qua"] == "khong_thay_lech"
    d["x"] = np.arange(len(d)) % 3
    k = KTG.tuyen_tinh(d, "y", ["g"], ["x"], "poisson")
    assert "chưa đo" in k["bien"][0]["ly_do"] and "ket_qua" not in k["bien"][0]
    assert KTG.tuyen_tinh(d, "y", ["g"], [], "poisson") is None


def test_dong_gia_dinh_theo_ket_qua_tuyen_tinh():
    pr = {"model": "poisson_robust_hc0", "results": [{}]}
    cu = GD._poisson(pr)
    assert not [x for x in cu if x["kiem"] == "tuyen_tinh"]  # tóm tắt cũ: không thêm dòng, chỉ mục cũ tính lại vẫn khớp

    def dong(bien, **them):
        return next(x for x in GD._poisson({**pr, "tuyen_tinh": {"bien": bien, **them}}) if x["kiem"] == "tuyen_tinh")
    assert dong([{"bien": "tuoi", "p": 0.4, "ket_qua": "khong_thay_lech"}])["ket_qua"] == "dat"
    chua = dong([{"bien": "tuoi", "ly_do": "chưa đo: không hội tụ"}])
    assert chua["ket_qua"] == "thong_tin" and "CHƯA ĐO" in chua["gia_tri"]
    nua = dong([{"bien": "a", "p": 0.4, "ket_qua": "khong_thay_lech"}, {"bien": "b", "ly_do": "chưa đo"}])
    assert nua["ket_qua"] != "dat"
    lech = dong([{"bien": "tuoi", "p": 0.004, "ket_qua": "lech"}], do_vung={
        "bien": "nhom", "uoc_luong": 1.409, "CI_95": [1.1, 1.8], "them": ["tuoi²"], "nhan": KTG.NHAN_NGOAI_KE_HOACH})
    assert "LỆCH ở tuoi" in lech["ghi_chu"] and "1.409" in lech["ghi_chu"] and "ngoài kế hoạch" in lech["ghi_chu"]
    dat, loi = GD.phan_quyet([lech], None)
    assert (dat, loi) == (True, []) and "LỆCH ở tuoi" in GD.tom_tat([lech], dat, loi)


# ───────────────────────── 3. kiểm chéo có đo được không
@pytest.mark.parametrize("tt,trang_thai,chu", [
    (["KHONG_DO_DUOC", "KHONG_DO_DUOC"], "chua_do_duoc", "CHƯA ĐO ĐƯỢC phân tích nào"),
    (["KHOP", "KHONG_DO_DUOC"], "mot_phan", "1/2"), (["KHOP", "LECH"], "da_do", "có, đo được cả 2")])
def test_kiem_cheo_noi_dung_su_that(tt, trang_thai, chu):
    ket = [{"trang_thai": "DA_CHAY", "kiem_cheo": x} for x in tt]
    assert CSG.tom_kiem_cheo(True, ket)["trang_thai"] == trang_thai
    assert chu in CSG._chu_kiem_cheo({"kiem_cheo": True, "phan_tich": ket})
    assert CSG._chu_kiem_cheo({"kiem_cheo": False, "phan_tich": ket}) == "không"


# ───────────────────────── 4. số đếm ít mức, kết cục phụ mô tả
def test_so_dem_it_muc_co_trung_vi_tu_phan_vi(tmp_path):
    r = np.random.default_rng(3)
    d = pd.DataFrame({"so_thuoc": r.integers(1, 5, 300), "ma": r.integers(1, 5, 300), "_n": "Toàn bộ"})
    with open(tmp_path / "G5_REDCap_dictionary_A.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Variable / Field Name", "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
                    "Text Validation Type OR Show Slider Number"])
        w.writerow(["so_thuoc", "text", "Số thuốc", "", "integer"])
        w.writerow(["ma", "radio", "Nơi ở (PHƠI NHIỄM)", "1, Tỉnh A | 2, Tỉnh B", ""])
    dem = KTG.bien_so_dem(tmp_path, "A")
    assert dem == {"so_thuoc"}
    b = RSA.table1_descriptive(d, "_n", ["so_thuoc", "ma"], kiem_dinh_nen=False, bien_dem=dem)
    hang = {x["variable"]: x for x in b["rows"]}
    q1, q2, q3 = np.percentile(d.so_thuoc, [25, 50, 75])
    assert hang["so_thuoc"]["trung_vi"] == {"Toàn bộ": f"{q2:.2f} [{q1:.2f}–{q3:.2f}]"}
    assert not hang["ma"].get("trung_vi")  # mã lựa chọn không phải số đếm
    assert KTG.nhan_nhom(tmp_path, "A", "ma") == {"bien": "ma", "nhan": "Nơi ở", "muc": {"1": "Tỉnh A", "2": "Tỉnh B"}}
    assert KTG.nhan_nhom(tmp_path, "A", "so_thuoc") is None


def test_ket_cuc_phu_mo_ta_duoc_chi_ra():
    hua = [{"noi_dung": "Kết cục phụ 1", "bien": ["so_thuoc"]}, {"noi_dung": "Kết cục phụ 2", "bien": ["ldl"]}]
    b1 = {"rows": [{"variable": "so_thuoc", "gia_tri": {"Toàn bộ": "1: 5(50%)"}}, {"variable": "ldl", "gia_tri": {}}]}
    ra = CSG.ket_cuc_phu_o_bang1(hua, [{"tham_so": {"ty_le": ["y"]}}, {"tham_so": {"outcome": "ldl"}}], b1)
    assert [x["bien"] for x in ra] == ["so_thuoc"]


# ───────────────────────── 5, 6, 7, 21. số đầy đủ, làm tròn một lần
def test_day_du_hieu_so_va_nnt_tinh_tu_so_day_du():
    # 51/109 và 71/109: hiệu số 20/109 = 0,18348…; làm tròn bốn lẻ rồi nghịch đảo cho 5,4496 thay vì 5,45
    d = pd.DataFrame({"y": [1] * 51 + [0] * 58 + [1] * 71 + [0] * 38, "g": [0] * 109 + [1] * 109})
    r = RSA.them_nnt(RSA.compare_primary_outcome(d, "y", "g"))
    p0, p1 = 51 / 109, 71 / 109
    se = math.sqrt(p0 * (1 - p0) / 109 + p1 * (1 - p1) / 109)
    assert r["risk_diff"] == 0.1835 and r["day_du"]["risk_diff"] == pytest.approx(20 / 109, abs=1e-9)
    z = stats.norm.ppf(0.975)
    assert r["day_du"]["risk_diff_ci_95"] == pytest.approx([p1 - p0 - z * se, p1 - p0 + z * se], abs=1e-9)
    assert r["nnt_chinh_xac"] == pytest.approx(5.45, abs=1e-9) and r["nnt"] == 6
    assert r["nnt_ci_95"][1] == round(1 / (p1 - p0 - z * se), 1)


def test_day_du_trung_binh_va_mo_hinh():
    r = np.random.default_rng(11)
    d = pd.DataFrame({"y": r.normal(140, 12, 200), "g": np.repeat([0, 1], 100), "x": r.normal(0, 1, 200)})
    k = RSA.compare_primary_outcome(d, "y", "g")
    assert k["group_0"]["day_du"]["mean"] == pytest.approx(d.y[:100].mean(), rel=1e-9)
    assert k["day_du"]["md_crude"] == pytest.approx(d.y[100:].mean() - d.y[:100].mean(), rel=1e-8)
    d["b"] = (d.y > 140).astype(int)
    for h in RSA.poisson_pr_model(d, "b", "g", ["x"])["results"]:
        assert h["PR_adj"] == round(h["day_du"]["PR_adj"], 4)
        assert h["CI_95"] == [round(v, 4) for v in h["day_du"]["CI_95"]]


def test_doi_chieu_so_ban_thao_doc_ca_so_tron_va_so_day_du(tmp_path):
    """Bản thảo đã in số bốn lẻ và bản nộp làm tròn từ số đầy đủ: cả hai bộ ba đều là một bản ghi của kết quả G6."""
    import khop_so_ban_thao as KS
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"poisson_pr": {"results": [{
        "variable": "g", "PR_adj": 1.2345, "CI_95": [1.085, 1.4005], "p": 0.01,
        "day_du": {"PR_adj": 1.23446, "CI_95": [1.08496, 1.40049], "p": 0.0101}}]}}), encoding="utf-8", newline="\n")
    khoang = {c for b in KS.ban_ghi_g6(tmp_path) for c in b.khoang}
    assert {(1.085, 1.4005), (1.08496, 1.40049)} <= khoang


# ───────────────────────── 18. ít biến cố
def test_it_bien_co_dung_fisher_kem_khoang_newcombe():
    d = pd.DataFrame({"y": [1] * 2 + [0] * 107 + [1] + [0] * 108, "g": [0] * 109 + [1] * 109})
    r = RSA.compare_primary_outcome(d, "y", "g")
    assert "Fisher" in r["test"]
    assert r["p_value"] == pytest.approx(stats.fisher_exact([[2, 107], [1, 108]])[1], abs=1e-4)
    assert r["p_chi2_yates"] == pytest.approx(stats.chi2_contingency([[2, 107], [1, 108]])[1], abs=1e-4)

    def wilson(k, n, z=stats.norm.ppf(0.975)):
        p = k / n
        t, h = p + z * z / 2 / n, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
        return (t - h) / (1 + z * z / n), (t + h) / (1 + z * z / n)
    (l0, u0), (l1, u1), p0, p1 = wilson(2, 109), wilson(1, 109), 2 / 109, 1 / 109
    dd = p1 - p0
    can = [dd - math.hypot(p1 - l1, u0 - p0), dd + math.hypot(u1 - p1, p0 - l0)]
    assert r["risk_diff_it_bien_co"]["newcombe_ci_95"] == pytest.approx(can, abs=1e-4)


def test_du_bien_co_van_dung_chi_binh_phuong():
    d = pd.DataFrame({"y": [1] * 40 + [0] * 60 + [1] * 55 + [0] * 45, "g": [0] * 100 + [1] * 100})
    r = RSA.compare_primary_outcome(d, "y", "g")
    assert r["test"] == "Chi-square" and "risk_diff_it_bien_co" not in r and "p_chi2_yates" not in r


# ───────────────────────── 27. hạt giống của script R
def test_script_r_dung_hat_giong_cua_sap():
    r = RSA.generate_r_script("A", "G6", "y", "g", ["x"], "binary", hat_giong=20261115)
    assert "set.seed(20261115)" in r and "seed = 20261115" in r and "seed(42)" not in r and "seed = 42" not in r
    s = RSA._generate_r_script_survival("A", "G6", "t", "e", "g", ["x"], hat_giong=20261115)
    assert "set.seed(20261115)" in s and "(42)" not in s


# ───────────────────────── 10, 12. biểu đồ cột
def test_bieu_do_cot_co_ten_truc_va_noi_thanh_sai_so(tmp_path, monkeypatch):
    chu = {}
    goc = MT.BC.luu
    monkeypatch.setattr(MT.BC, "luu", lambda fig, dich, **k: (chu.update(x=fig.axes[0].get_xlabel()),
                                                             goc(fig, dich, **k))[1])
    dong = [{"y": str(int(i % 3 == 0)), "g": str(i % 2)} for i in range(60)]
    kq = MT.ve_cot_ktc(dong, "y", tmp_path / "a", muc="1", cot_nhom="g", ktc="wilson", truc_x="Dùng PPI ≥ 12 tháng")
    assert "Dùng PPI ≥ 12 tháng" in chu["x"] and "khoảng tin cậy 95% (Wilson)" in " ".join(chu["x"].split())
    k, n = kq["nhom"]["0"]["k"], kq["nhom"]["0"]["n"]
    ci = stats.binomtest(k, n).proportion_ci(method="wilson")
    assert (kq["nhom"]["0"]["duoi"], kq["nhom"]["0"]["tren"]) == pytest.approx((ci.low, ci.high), abs=1e-9)
    assert "Wilson" in kq["thanh_sai_so"]


# ───────────────────────── 11. sơ đồ luồng thử nghiệm
def _luong(khong=3, phan_tich=109, loai="ghi_nhan"):
    ra = [("Đánh giá đủ tiêu chuẩn", 279, "chinh", "", ""), ("Loại trừ", 61, "loai", "", "Từ chối: 61"),
          ("Phân bổ ngẫu nhiên", 218, "chinh", "", "")]
    for nh in ("Can thiệp", "Chứng"):
        ra += [(f"Được phân bổ nhóm {nh.lower()}", 109, "chinh", nh, ""),
               ("Không nhận can thiệp theo phân bổ", khong, loai, nh, f"Từ chối can thiệp: {khong}; Lý do khác: 0"),
               ("Nhận can thiệp theo phân bổ", 109 - khong, "ghi_nhan", nh, ""),
               ("Đưa vào phân tích", phan_tich, "chinh", nh, "")]
    return [dict(zip(("buoc", "n", "loai", "nhanh", "ly_do"), map(str, x))) for x in ra]


def test_so_do_luong_gop_nhan_can_thiep_vao_hop_phan_bo():
    dt = BB.dan_trang_luong(BB.kiem_so_hoc_luong(_luong()))
    chu = [" ".join(h["chu"].split()) for h in dt["hop"]]
    hop = [c for c in chu if c.startswith("Được phân bổ")]
    assert len(hop) == 2 and all("Nhận can thiệp theo phân bổ (n = 106)" in c and
                                 "Không nhận can thiệp theo phân bổ (n = 3)" in c for c in hop)
    assert not [c for c in chu if c.startswith(("Nhận can thiệp", "Không nhận"))]
    assert all("kể cả người không nhận can thiệp" in c for c in chu if c.startswith("Đưa vào phân tích"))
    assert "Lý do khác (n = 0)" not in hop[0] and "từ chối can thiệp (n = 3)" in hop[0]


def test_mui_ten_vuong_goc_khong_cham_ten_nhanh():
    dt = BB.dan_trang_luong(BB.kiem_so_hoc_luong(_luong()))
    for (x0, y0), (x1, y1) in [*dt["mui"], *dt["noi"]]:
        assert x0 == x1 or y0 == y1  # không còn đường chéo
    for t in dt["ten_nhanh"]:
        trai, phai, day, dinh = t["x"] - 0.045 * len(t["chu"]), t["x"] + 0.045 * len(t["chu"]), t["y"], t["y"] + 0.12
        for (x0, y0), (x1, y1) in [*dt["mui"], *dt["noi"]]:
            cat = min(x0, x1) < phai and max(x0, x1) > trai and min(y0, y1) < dinh and max(y0, y1) > day
            assert not cat, (t, (x0, y0), (x1, y1))


def test_so_do_luong_khong_noi_itt_khi_da_loai_nguoi():
    # người không nhận can thiệp bị trừ khỏi phân tích ⇒ vẫn là hộp riêng, không ghi «kể cả người không nhận»
    dt = BB.dan_trang_luong(BB.kiem_so_hoc_luong(_luong(phan_tich=106, loai="loai")))
    chu = " | ".join(" ".join(h["chu"].split()) for h in dt["hop"])
    assert "kể cả người không nhận" not in chu and "| Không nhận can thiệp theo phân bổ" in chu


# ───────────────────────── 17. đường cong ngoài kế hoạch
@pytest.mark.parametrize("nd,mong", [("Hồi quy Poisson", False), ("spline bậc ba của liều", True), (None, None)])
def test_nhan_dien_sap_hua_duong_cong(tmp_path, nd, mong):
    if nd is not None:
        (tmp_path / "G4_SAP_CONTRACT_A.json").write_text(json.dumps({"noi_dung": {"muc": {"4": {"dong": [nd]}}}}),
                                                         encoding="utf-8", newline="\n")
    assert HG._sap_hua_duong_cong(tmp_path) is mong


# ───────────────────────── 24. hình trùng
def test_bo_hinh_trung_giu_hinh_phan_tich_chinh(tmp_path):
    for t, b in (("a", b"1"), ("b", b"1"), ("c", b"1")):
        (tmp_path / f"{t}.png").write_bytes(b)
        (tmp_path / f"{t}.json").write_text("{}", encoding="utf-8", newline="\n")
    ket = [{"id": "DN", "vai": "do_nhay", "trang_thai": "DA_VE", "tep": "a.png", "mo_ta": "x"},
           {"id": "MT1", "vai": "chinh", "trang_thai": "DA_VE", "tep": "b.png"},
           {"id": "NC", "vai": "nhom_con", "trang_thai": "DA_VE", "tep": "c.png"}]
    HG._bo_hinh_trung(tmp_path, ket)
    assert ket[0]["trang_thai"] == "KHONG_CAN" and ket[0]["trung_voi"] == "MT1" and "tep" not in ket[0]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["b.json", "b.png", "c.json", "c.png"]


# ───────────────────────── 25. hình rừng · 26. tên tỷ số
def _pt(ma, vai, mo_ta, rr, tho, **them):
    return {"id": ma, "vai": vai, "mo_ta": mo_ta, "trang_thai": "DA_CHAY", "uoc_luong": {
        "n_total": 100, "poisson_pr": {"variable": "g", "PR_adj": rr, "CI_95": [rr * 0.8, rr * 1.25], "p": 0.04,
                                       "ten_ty_so": "RR"},
        "ty_so_tho": {"ten": "RR", "uoc_luong": tho, "CI_95": [tho * 0.8, tho * 1.25], "p": 0.05}}, **them}


def test_hinh_rung_co_so_tho_va_ten_khong_lap():
    cm = {"phan_tich": [_pt("M", "chinh", "Nguy cơ", 1.29, 1.31),
                        _pt("N1", "nhom_con", "Nhóm nhỏ tiền định: nam", 1.19, 1.2),
                        _pt("N2", "nhom_con", "Nhóm nhỏ tiền định: nữ", 1.33, 1.34)]}
    bang = HG._bang_tho_hieu_chinh(cm)["PR"]
    assert [(d["mo_hinh"], d["uoc_luong"]) for d in bang[:2]] == [("Thô", "1.31"), ("Hiệu chỉnh", "1.29")]
    xep = HG._xep_theo_vai(bang)
    assert list(dict.fromkeys((d["bien"], d["muc"]) for d in xep)) == [
        ("Phân tích chính", "Nguy cơ"), ("Nhóm nhỏ", "Nam"), ("Nhóm nhỏ", "Nữ")]


def test_ty_so_tho_chi_lay_tu_luot_chay_moi():
    tom = {"poisson_pr": {"ten_ty_so": "RR", "tho": [{"variable": "g", "PR": 1.3, "CI_95": [1.1, 1.5], "p": 0.01,
                                                      "day_du": {}}]}}
    ra = {"poisson_pr": {"variable": "g", "PR_adj": 1.2}}
    assert CSG._ty_so_tho(tom, ra)["uoc_luong"] == 1.3
    del tom["poisson_pr"]["tho"][0]["day_du"]  # tóm tắt cũ ⇒ chỉ mục cũ tính lại vẫn y nguyên
    assert CSG._ty_so_tho(tom, ra) is None


def test_so_sanh_phan_nhom_goi_dung_ten_rr():
    ts = {"outcome": "y", "group": "g", "covariates": []}
    ds = [{"id": "M", "vai": "chinh", "tham_so": ts},
          {"id": "N1", "vai": "nhom_con", "mo_ta": "Nhóm nhỏ: nam", "tham_so": {**ts, "loc": "gioi == 1"}},
          {"id": "N2", "vai": "nhom_con", "mo_ta": "Nhóm nhỏ: nữ", "tham_so": {**ts, "loc": "gioi == 2"}}]
    ket = [_pt("N1", "nhom_con", "", 1.2, 1.2), _pt("N2", "nhom_con", "", 1.5, 1.5)]
    kh = SPN.khoi("so_sanh", ds, ket)
    assert [s["thuoc_do"] for s in kh["so_sanh"]] == ["RR"]
    q = (math.log(1.5) - math.log(1.2)) ** 2 / (2 * (math.log(1.25 / 0.8) / 2 / 1.959964) ** 2)
    assert kh["so_sanh"][0]["q"] == pytest.approx(q, abs=1e-5)
