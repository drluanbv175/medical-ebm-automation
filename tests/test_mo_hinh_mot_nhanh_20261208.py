# -*- coding: utf-8 -*-
"""Chốt bộ máy THỬ NGHIỆM MỘT NHÁNH (`tools/mo_hinh_mot_nhanh.py`) và đường nối họ «mot_nhanh» (08/12/2026 — việc 3 của
bản đối chiếu yêu cầu hoàn thiện; bác sĩ 07/12/2026: «Thực hiện tất cả các vấn đề hoàn thiện cho tôi đảm bảo sự trung
thực…»).

(a) Số chuẩn có nguồn: thiết kế Simon tối ưu p0 = 0,30 · p1 = 0,50 · α = 0,05 · β = 0,20 là 5/15 → 18/46 (EN(p0) 23,6;
    PET(p0) 0,72 — Simon 1989 bảng 1, PMID 2702835); ví dụ mục 3.4 của Koyama & Chen 2008 (PMID 17960777): minimax
    n1 = 10, r1 = 1, n = 29, r = 5, X1 = 2, Xt = 6 ⇒ p quy ước 0,064 · p theo thứ tự giai đoạn 0,047 · KTC 90%
    (0,102; 0,401) · x/n 0,207.
(b) Tính chất bắt buộc: p tại biên x = r + 1 (đi hết hai giai đoạn) bằng ĐÚNG α thực của thiết kế; hai đầu KTC 90% là
    nghiệm p(π) = 0,05 và 0,95; ước lượng trung vị nằm trong KTC.
(c) Từ chối thay vì đoán: dừng/đi tiếp sai quy tắc, cỡ mẫu lệch thiết kế, thiếu cột giai đoạn, khai thiếu tham số.
(d) Đường nối: hợp đồng SAP nhận §4 của sổ biến thể là họ «mot_nhanh» ĐỘC QUYỀN; nhiều hơn hai giai đoạn ⇒ ngoài phạm
    vi; cổng G6 nhận lời gọi R; bộ sinh giả lập áp đúng quy tắc dừng.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bien_the_thiet_ke as BT  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_lap_tron_vong as GTV  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_mot_nhanh as M  # noqa: E402


def _hang(x1: int, n1: int, x2: int, n2: int) -> list[dict]:
    """Dữ liệu tối thiểu: x1/n1 đáp ứng ở giai đoạn 1, x2/n2 ở giai đoạn 2."""
    return ([{"y": 1, "gd": 1}] * x1 + [{"y": 0, "gd": 1}] * (n1 - x1)
            + [{"y": 1, "gd": 2}] * x2 + [{"y": 0, "gd": 2}] * (n2 - x2))


# ─────────────────────────────── (a) số chuẩn có nguồn ───────────────────────────────
def test_simon_toi_uu_khop_bang_simon_1989():
    kq = CMB.tinh("single_arm", {"p0": 0.30, "p1": 0.50, "alpha": 0.05, "beta": 0.20, "loai": "toi_uu"})["ket_qua"]
    assert (kq["r1"], kq["n1"], kq["r"], kq["n"]) == (5, 15, 18, 46)
    assert round(kq["en_p0"], 1) == 23.6 and round(kq["pet_p0"], 2) == 0.72


def test_vi_du_koyama_chen_muc_3_4():
    kq = M.phan_tich(_hang(2, 10, 4, 19), "y", 0.10, n1=10, r1=1, n_ke_hoach=29, r=5, giai_doan="gd")
    assert kq["thiet_ke"] == "hai_giai_doan_simon" and (kq["x1"], kq["x"], kq["n"]) == (2, 6, 29)
    assert round(kq["p_quy_uoc"], 3) == 0.064
    assert round(kq["p_thu_tu_giai_doan"], 3) == 0.047
    assert [round(v, 3) for v in kq["ci_chinh"]] == [0.102, 0.401]
    assert round(kq["ty_le"], 3) == 0.207
    assert kq["bac_bo_h0"] is True  # x = 6 > r = 5


# ─────────────────────────────── (b) tính chất ───────────────────────────────
def test_p_tai_bien_bang_alpha_thuc_cua_thiet_ke():
    tk = CMB.tinh("single_arm", {"p0": 0.30, "p1": 0.50, "alpha": 0.05, "beta": 0.20})["ket_qua"]
    # đi hết hai giai đoạn với x = r + 1: tập «cực đoan bằng hoặc hơn» chính là miền bác bỏ của thiết kế
    for x1 in range(tk["r1"] + 1, tk["n1"] + 1):
        p = M.p_thu_tu_giai_doan(x1, tk["r"] + 1, tk["n1"], tk["r1"], tk["n"], 0.30)
        assert p == pytest.approx(tk["alpha_thuc"], abs=1e-12)


def test_ktc_la_nghiem_ham_p_va_chua_uoc_luong_trung_vi():
    kq = M.phan_tich(_hang(6, 15, 19, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    lo, hi = kq["ci_chinh"]

    def f(pi: float) -> float:
        return M.p_thu_tu_giai_doan(6, 25, 15, 5, 46, pi)

    assert f(lo) == pytest.approx(0.05, abs=1e-9) and f(hi) == pytest.approx(0.95, abs=1e-9)
    assert lo < kq["uoc_luong_trung_vi"] < hi
    assert kq["bac_bo_h0"] is True and kq["p_thu_tu_giai_doan"] < 0.05


def test_dung_giai_doan_1_p_la_duoi_nhi_thuc():
    from scipy import stats

    kq = M.phan_tich(_hang(4, 15, 0, 0), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    assert kq["dung_giai_doan_1"] is True and kq["bac_bo_h0"] is False
    assert kq["p_thu_tu_giai_doan"] == pytest.approx(float(stats.binom.sf(3, 15, 0.30)), abs=1e-12)


def test_bien_quy_tac_simon_x1_bang_r1_va_x_bang_r():
    """Biên của quy tắc (2 đột biến sống sót 08/12/2026): dừng với ĐÚNG r1 người đáp ứng ⇒ p = P(X1 ≥ r1) của nhánh
    dừng; đi hết hai giai đoạn với ĐÚNG r người đáp ứng ⇒ KHÔNG bác bỏ H0 (quy tắc x > r, không phải x ≥ r)."""
    from scipy import stats

    kq = M.phan_tich(_hang(5, 15, 0, 0), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    assert kq["dung_giai_doan_1"] is True and kq["bac_bo_h0"] is False
    assert kq["p_thu_tu_giai_doan"] == pytest.approx(float(stats.binom.sf(4, 15, 0.30)), abs=1e-12)
    bang_r = M.phan_tich(_hang(6, 15, 12, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    assert bang_r["dung_giai_doan_1"] is False and bang_r["bac_bo_h0"] is False  # x = 18 = r
    hon_r = M.phan_tich(_hang(6, 15, 13, 31), "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd")
    assert hon_r["bac_bo_h0"] is True  # x = 19 > r


def test_mot_giai_doan_nhi_thuc_chinh_xac_va_clopper_pearson():
    from scipy import stats

    kq = M.phan_tich(_hang(12, 30, 0, 0), "y", 0.25)
    assert kq["thiet_ke"] == "mot_giai_doan"
    assert kq["p_mot_phia"] == pytest.approx(float(stats.binom.sf(11, 30, 0.25)), abs=1e-12)
    assert kq["ci_95_clopper_pearson"][0] == pytest.approx(float(stats.beta.ppf(0.025, 12, 19)), abs=1e-12)
    assert kq["ci_chinh"][1] == pytest.approx(float(stats.beta.ppf(0.95, 13, 18)), abs=1e-12)


# ─────────────────────────────── (c) từ chối thay vì đoán ───────────────────────────────
@pytest.mark.parametrize("hang, ts, mau", [
    (_hang(6, 15, 0, 0), {}, "phải tuyển tiếp giai đoạn 2"),           # dừng trong khi x1 > r1
    (_hang(5, 15, 10, 31), {}, "phải dừng sau giai đoạn 1"),            # đi tiếp trong khi x1 ≤ r1
    (_hang(6, 15, 10, 25), {}, "khác cả n1"),                           # cỡ mẫu thực lệch thiết kế
    (_hang(6, 14, 10, 32), {}, "giai đoạn 1 có 14 người"),
    (_hang(6, 15, 10, 31), {"giai_doan": None}, "cần cột giai đoạn"),
    (_hang(6, 15, 10, 31), {"r": None}, "khai thiếu tham số"),
    ([{"y": 2, "gd": 1}], {}, "phải là 0 hoặc 1"),
])
def test_tu_choi(hang, ts, mau):
    tham = {"n1": 15, "r1": 5, "n_ke_hoach": 46, "r": 18, "giai_doan": "gd"} | ts
    with pytest.raises(M.TuChoi, match=mau):
        M.phan_tich(hang, "y", 0.30, **tham)


def test_p0_ngoai_khoang_bi_tu_choi():
    with pytest.raises(M.TuChoi, match="p0"):
        M.phan_tich(_hang(3, 10, 0, 0), "y", 1.2)


# ─────────────────────────────── (d) đường nối ───────────────────────────────
def test_sap4_cua_so_bien_the_la_ho_mot_nhanh_doc_quyen():
    sap4 = BT.BIEN_THE["single_arm"]["phuong_phap_sap4"]
    assert HD.ho_mo_hinh(sap4) == {"mot_nhanh"}
    assert HD.phuong_phap_ngoai_pham_vi(sap4) == []
    assert "17960777" in BT.pmid_nguon({"gate_params": {"G1": {"bien_the_thiet_ke": {"ma": "single_arm"}}}})


def test_nhieu_hon_hai_giai_doan_la_ngoai_pham_vi():
    ma = [x["ma"] for x in HD.phuong_phap_ngoai_pham_vi("Thử nghiệm một nhánh ba giai đoạn so với p0 = 0,20")]
    assert ma == ["mot_nhanh_nhieu_giai_doan"]


def test_cong_g6_nhan_loi_goi_r_cua_ho():
    mau = dict(G6Q._HO_SCRIPT)["mot_nhanh"]
    assert mau.search('kq <- mot_nhanh(df, y = "dap_ung", p0 = 0.3, n1 = 15, r1 = 5, nk = 46, r = 18)')
    assert mau.search('binom.test(x, n, p = 0.3, alternative = "greater")')
    assert not mau.search('binom.test(x, n, p = 0.3)')  # hai phía — không phải kiểm định một nhánh so với p0


@pytest.mark.parametrize("seed, du_hai_giai_doan", [(20261115, True), (7, None)])
def test_bo_sinh_gia_lap_ap_dung_quy_tac_dung(seed, du_hai_giai_doan):
    mn = {"dap_ung": "y", "giai_doan": "gd", "ha_vao": "h0", "ha_sau": "h1", "theo_doi": "td", "n1": 15, "r1": 5,
          "nen": 150, "sd_nen": 8, "doi": -20, "sd_doi": 12, "nguong": 140, "khoang": [80, 220],
          "ty_le_mat_dau": 0.07}
    rows = [{} for _ in range(46)]
    GTV._sinh_mot_nhanh(rows, mn, random.Random(seed))
    x1 = sum(r["y"] for r in rows[:15])
    assert len(rows) == (46 if x1 > 5 else 15)
    if du_hai_giai_doan is not None:
        assert len(rows) == 46
    for r in rows:
        assert r["h0"] >= 140 and r["gd"] in (1, 2)
        assert r["y"] == (0 if r["td"] == 0 else int(r["h1"] < 140))  # mất dấu = không đáp ứng (ITT)


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có R — kiểm chéo R chạy ở máy có R")
def test_kiem_cheo_r_khop_python(tmp_path):
    hang = _hang(6, 15, 19, 31)
    ts = {"outcome": "y", "p0": 0.30, "giai_doan": "gd", "n1": 15, "r1": 5, "n_ke_hoach": 46, "r": 18}
    py = M.so_doi_chieu(M.phan_tich(hang, "y", 0.30, n1=15, r1=5, n_ke_hoach=46, r=18, giai_doan="gd"))
    csv = tmp_path / "d.csv"
    csv.write_text("y,gd\n" + "".join(f"{h['y']},{h['gd']}\n" for h in hang), encoding="utf-8", newline="\n")
    dau = (f'df <- read.csv("{csv.as_posix()}")\n'
           'ghi <- function(k, v) cat(k, format(v, digits = 15), "\\n", sep = "\\t")\n')
    tep = tmp_path / "k.R"
    tep.write_text(dau + M.kich_ban_r(ts) + "\n", encoding="utf-8", newline="\n")
    ra = subprocess.run(["Rscript", str(tep)], capture_output=True, text=True, timeout=120, check=True).stdout
    r_so = {d.split("\t")[0]: float(d.split("\t")[1]) for d in ra.splitlines() if "\t" in d}
    for k, v in py.items():
        assert r_so[k] == pytest.approx(v, abs=1e-6), k


def test_cong_sap_g6_p0_la_ty_le_trong_khoang_mo():
    """Tham số `--p0` của chay_sap_g6 (kiểu «ty_le_mo»): 0, 1, bool, NaN hay chuỗi đều bị chặn ngay ở đặc tả."""
    import chay_sap_g6 as CS
    for v in (0, 1, 0.0, 1.0, True, -0.1, 1.2, float("nan"), "0.3"):
        assert CS._kiem_gia_tri("p0", "ty_le_mo", v), v
    assert CS._kiem_gia_tri("p0", "ty_le_mo", 0.3) == []


def _meta_mn(ts: dict) -> dict:
    return {"gate_params": {"G1": {"bien_the_thiet_ke": {"co_mau": {"tham_so": ts}}}}}


def test_ap_mot_nhanh_khong_tu_dat_p0_va_tinh_lai_simon_bang_bo_tinh_g3():
    import run_g6_auto as R
    v = {"outcome": "dap_ung", "vai_tro_ma_tran": {"giai_doan": "giai_doan"}, "all_vars": ["dap_ung", "giai_doan"]}
    for ts in ({}, {"p0": 0}, {"p0": True}, {"p0": 1.0}):
        assert "không tự đặt ngưỡng" in R.ap_mot_nhanh(dict(v), _meta_mn(ts)), ts
    ts = {"p0": 0.30, "p1": 0.50, "alpha": 0.05, "beta": 0.20, "loai": "toi_uu"}
    vv = dict(v)
    assert R.ap_mot_nhanh(vv, _meta_mn(ts)) is None
    assert vv["mn_thiet_ke"] == {"n1": 15, "r1": 5, "n_ke_hoach": 46, "r": 18} and vv["mn_giai_doan"] == "giai_doan"
    assert vv["mn_p0"] == 0.30 and vv["exposure"] is None and vv["covariates"] == []
    assert "không đoán theo tên biến" in R.ap_mot_nhanh(dict(v, vai_tro_ma_tran={}), _meta_mn(ts))
    assert "KHÔNG có trong từ điển G5" in R.ap_mot_nhanh(dict(v, all_vars=["dap_ung"]), _meta_mn(ts))
    mot = dict(v)
    assert R.ap_mot_nhanh(mot, _meta_mn({"p0": 0.30, "hai_giai_doan": False})) is None
    assert mot["mn_thiet_ke"] is None and mot["mn_giai_doan"] is None  # một giai đoạn: không cần cột giai đoạn
