"""Hình nói đúng nội dung (25/12/2026).

Đi cùng `test_hinh_doc_duoc_20261225.py` (hình đọc được bằng mắt). Nhìn từng hình của 60 bài giả lập còn thấy hình in
rõ mà nói sai hoặc nói thiếu: HR của hình phân nhóm ngược chiều hình chính, thang màu ghi «0,8» ở vạch 0,75, cửa sổ 365
ngày ghi «364 ngày», trục thời gian và trục hiệu quả không nêu đơn vị, kiểu gen 0/1/2 vẽ đường cong chuẩn. Tệp này đọc
chữ, màu và vạch của hình đã dựng rồi so với số liệu đưa vào.
"""
from __future__ import annotations

import ast
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("matplotlib")
import matplotlib  # noqa: E402

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import bieu_do_bao_cao as BB  # noqa: E402
import bieu_do_chan_doan as CD  # noqa: E402
import bieu_do_chung as BC  # noqa: E402
import bieu_do_delphi as BDP  # noqa: E402
import bieu_do_do_luong as DL  # noqa: E402
import bieu_do_gop as GP  # noqa: E402
import bieu_do_gop_mang_luoi as BNM  # noqa: E402
import bieu_do_hinh_hoc as HH  # noqa: E402
import bieu_do_hoi_quy as HQ  # noqa: E402
import bieu_do_mo_ta as MT  # noqa: E402
import bieu_do_mo_ta_ca as BMC  # noqa: E402
import bieu_do_mr as BMR  # noqa: E402
import bieu_do_song_con as SC  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import kiem_gia_lap_16 as KG  # noqa: E402
import mo_hinh_mo_ta_ca as MTC  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

DE_TAI = "ZZNOIDUNG"


@pytest.fixture
def hinh(monkeypatch):
    """Giữ hình ở đúng bước cửa lưu chung gọi, không ghi ảnh: {tên tệp: hình đã dựng}."""
    import matplotlib.pyplot as p

    ra: dict = {}

    def _luu(fig, dich, *_a, **_k):
        fig.draw_without_rendering()
        ra[Path(dich).name] = fig
        return []

    monkeypatch.setattr(BC, "luu", _luu)
    monkeypatch.setattr(p, "close", lambda *_a: None)
    yield ra
    monkeypatch.undo()
    p.close("all")


def _mot(hinh: dict):
    """(hình, khung đầu tiên) của hình vừa vẽ."""
    fig = list(hinh.values())[-1]
    return fig, fig.axes[0]


def _lien(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def _chu(ax) -> list:
    return [_lien(t.get_text()) for t in ax.texts]


def _chu_giai(ax) -> list:
    leg = ax.get_legend()
    return [_lien(t.get_text()) for t in (leg.get_title(), *leg.get_texts())]


# ══════════════════════════════ 1. Nhóm so sánh, đơn vị và tên biến ══════════════════════════════
TU_DIEN = {
    "thuoc": {"nhan": "Dùng thuốc kéo dài", "ma": {"0": "Không", "1": "Có"}},
    "thoi_gian": {"nhan": "Thời gian theo dõi (tháng)", "ma": {}},
    "bien_co": {"nhan": "Xuất huyết tiêu hoá", "ma": {"0": "Không", "1": "Có", "2": "Tử vong do nguyên nhân khác"}},
    "tieu_tt": {"nhan": "Thuộc tiểu thuần tập", "ma": {"0": "Không", "1": "Có"}},
    "yt_a": {"nhan": "Yếu tố A — thuốc hạ áp (0 = chứng, 1 = có)", "ma": {}},
    "yt_b": {"nhan": "Tập thể dục có giám sát", "ma": {}}, "diem": {"nhan": "Điểm chất lượng sống", "ma": {}},
    "chi_phi": {"nhan": "Chi phí điều trị (đồng)", "ma": {}}, "qaly": {"nhan": "Số năm sống điều chỉnh", "ma": {}},
    "nhom": {"nhan": "Nhóm phân bổ", "ma": {"0": "Chứng", "1": "Can thiệp"}},
    "gen": {"nhan": "Kiểu gen rs7903146", "ma": {"0": "CC", "1": "CT", "2": "TT"}},
}


def test_nhom_tham_chieu_la_ma_nho_nhat_du_nguoi_dau_tep_thuoc_nhom_khac():
    nhan, thu_tu = HG.nhom_theo_ma([1, 0, np.int64(1), 0.0, "1"], "thuoc", TU_DIEN)
    assert nhan.tolist() == ["Dùng thuốc kéo dài: " + m for m in ("Có", "Không", "Có", "Không", "Có")]
    assert thu_tu.tolist() == [1, 3, 0, 2, 4]  # mã 0 trước, trong nhóm giữ thứ tự của tệp
    nhan, thu_tu = HG.nhom_theo_ma([10, 9, 2], "la", {})
    assert nhan[thu_tu].tolist() == ["la: 2", "la: 9", "la: 10"]  # so theo số, không theo chữ


def _song_con(n=160):
    """Người đầu tệp thuộc nhóm mã 1; nhóm mã 1 có biến cố sớm hơn nên HR «Có» so với «Không» lớn hơn 1."""
    import pandas as pd

    rng = np.random.default_rng(20261225)
    thuoc = np.array([(i + 1) % 2 for i in range(n)])
    t = np.ceil(rng.exponential(np.where(thuoc == 1, 14, 34))) + 1
    e = (rng.random(n) < 0.75).astype(int)
    return pd.DataFrame({"thuoc": thuoc, "thoi_gian": t, "bien_co": np.where((e == 1) & (rng.random(n) < 0.2), 2, e),
                         "tieu_tt": (rng.random(n) < 0.6).astype(int)})


def _ve_phan_tich(monkeypatch, tmp_path, ts, df, vai="chinh"):
    """Vẽ mọi hình của một phân tích với từ điển TU_DIEN; trả [chú thích từng hình]."""
    monkeypatch.setattr(HG, "_nhan_tu_dien", lambda d, study: {k: dict(v) for k, v in TU_DIEN.items()})
    ra = HG.hinh_cua_phan_tich(DE_TAI, {"id": "MT1", "vai": vai, "tham_so": ts}, tmp_path / "bieu-bang",
                               lambda _s, cot, _l: df[cot].copy())
    assert ra and all(x.get("trang_thai", "DA_VE") == "DA_VE" for x in ra), ra
    return [x["mo_ta"] for x in ra]


def test_hinh_song_con_lay_ma_nho_nhat_lam_tham_chieu_va_ghi_don_vi(hinh, monkeypatch, tmp_path):
    """Hình phân nhóm từng in HR «Không» so «Có» = 0,84 trong khi hình chính và bảng G6 ghi «Có» so «Không» = 1,34."""
    df = _song_con()
    df["bc1"] = (df["bien_co"] == 1).astype(int)
    _ve_phan_tich(monkeypatch, tmp_path, {"time": "thoi_gian", "event": "bc1", "group": "thuoc"}, df)
    km, loglog = (f for ten, f in hinh.items() if "km" in ten or "loglog" in ten)
    chu = "\n".join(t.get_text() for t in km.axes[0].texts).replace("\n", " ")
    hr = float(re.search(r"HR thô \(Có so với Không\): (\d+,\d+)", chu)[1].replace(",", "."))
    assert hr == pytest.approx(SC.cox_nhom(df["thoi_gian"].to_numpy(), df["bc1"].to_numpy(),
                                           np.where(df["thuoc"] == 1, "Có", "Không"), "Không")["hr"]["Có"]["hr"],
                               abs=0.005) and hr > 1
    assert re.search(r"Trung vị \(Không\): \d+ tháng \(", chu)
    assert km.axes[0].get_xlabel() == "Thời gian (tháng)" and "(tháng" in loglog.axes[0].get_xlabel()
    tieu_de, *muc = _chu_giai(km.axes[0])
    assert tieu_de == "Dùng thuốc kéo dài" and [m.split(" (n")[0] for m in muc] == ["Không", "Có"]


@pytest.mark.parametrize("loai,ham", [("canh_tranh", "ve_cif"), ("ca_thuan_tap", "ve_km")])
def test_nguy_co_canh_tranh_va_ca_thuan_tap_cung_xep_nhom_theo_ma(monkeypatch, tmp_path, loai, ham):
    df, goi = _song_con(), []
    df["bc1"] = (df["bien_co"] == 1).astype(int)
    df.loc[0, "tieu_tt"] = 1  # người đầu tiểu thuần tập thuộc nhóm mã 1
    assert df.loc[0, "thuoc"] == 1
    for h in ("ve_cif", "ve_km", "ve_loglog"):
        monkeypatch.setattr(SC, h, lambda *a, _h=h, **k: goi.append((_h, a, k)))
    ts = {"loai_dac_thu": loai, "thoi_gian": "thoi_gian", "nhom": "thuoc"}
    ts |= {"su_kien": "bien_co"} if loai == "canh_tranh" else {"bien_co": "bc1", "tieu_thuan_tap": "tieu_tt",
                                                              "n_thuan_tap": 900}
    if loai == "ca_thuan_tap":  # mẫu ca–thuần tập: tiểu thuần tập và mọi ca
        df = df[(df["tieu_tt"] == 1) | (df["bc1"] == 1)].reset_index(drop=True)
    _ve_phan_tich(monkeypatch, tmp_path, ts, df)
    _h, a, k = next(g for g in goi if g[0] == ham)
    con = df if loai == "canh_tranh" else df[df["tieu_tt"] == 1]
    assert a[2][0] == "Dùng thuốc kéo dài: Không" and k["don_vi"] == "tháng"
    for ma, muc in ((0, "Không"), (1, "Có")):  # thời gian của mỗi người đi cùng nhóm của người đó
        assert a[0][a[2] == f"Dùng thuốc kéo dài: {muc}"].tolist() == con.loc[con["thuoc"] == ma, "thoi_gian"].tolist()


@pytest.mark.parametrize("nhan,cot,vi,en", [
    ("Thời gian theo dõi (tháng)", "t", "tháng", "months"), ("Số tháng theo dõi", "t", "tháng", "months"),
    ("Thời gian đến biến cố (tính bằng ngày)", "t", "ngày", "days"),
    ("Thời gian theo dõi", "thang_theo_doi", "tháng", "months"),
    ("Thời gian theo dõi (năm)", "ngay_vao", "năm", "years"), ("Thời gian theo dõi", "t", "", ""),
    ("Số ngàyra viện", "t", "", ""), ("", "thangdiem", "", ""), (None, "gio_nhap_vien", "giờ", "hours")])
def test_don_vi_thoi_gian_doc_o_nhan_truoc_ten_cot_sau_khong_doan(nhan, cot, vi, en):
    assert HG.don_vi_thoi_gian(nhan, cot) == vi and HG.don_vi_thoi_gian(nhan, cot, "en") == en


@pytest.mark.parametrize("vao,ra", [
    ("Biến cố (KẾT CỤC CHÍNH: xuất huyết tiêu hoá trên)", "Biến cố (xuất huyết tiêu hoá trên)"),
    ("Tỷ lệ hút thuốc của khu vực (%, PHƠI NHIỄM)", "Tỷ lệ hút thuốc của khu vực (%)"),
    ("Nhóm (PHƠI NHIỄM)", "Nhóm"), ("Đường huyết (mmol/L)", "Đường huyết (mmol/L)"),
    ("Kháng thể (ANTI HBS)", "Kháng thể (ANTI HBS)"), ("Loại mẫu (MÁU, NƯỚC TIỂU)", "Loại mẫu (MÁU)"),
    ("Tỷ số (máy tự tính)", "Tỷ số"), ("BMI (kg/m²; máy tự tính)", "BMI (kg/m²)")])
def test_bo_nhan_vai_giu_don_vi_va_ten_bien_co(vao, ra):
    assert HG.bo_nhan_vai(vao) == ra


def test_ten_chung_giu_cach_do_dung_sau_dau_phay():
    nhan = [f"Huyết áp tâm thu {m}, trung bình 2 lần đo (mmHg)" for m in ("ngày 0", "ngày 14", "ngày 180")]
    assert HG.ten_chung_lan_do(nhan) == "Huyết áp tâm thu, trung bình 2 lần đo (mmHg)"
    assert HG.ten_chung_lan_do([nhan[0], "Huyết áp tâm thu ngày 14, đo một lần (mmHg)"]) == "Huyết áp tâm thu (mmHg)"


def test_tach_ten_bien_khoi_ten_nhom():
    td = SC.tach_ten_nhom
    assert td(["Hút thuốc: Có", "Hút thuốc: Không"]) == ("Hút thuốc", {"Hút thuốc: Có": "Có",
                                                                     "Hút thuốc: Không": "Không"})
    assert td(["Bậc: Ia: nặng", "Bậc: Ia: nhẹ"])[1] == {"Bậc: Ia: nặng": "nặng", "Bậc: Ia: nhẹ": "nhẹ"}
    for nhom in (["Hút thuốc: Có"], ["Can thiệp", "Chứng"], ["Hút thuốc: ", "Hút thuốc: Có"], ["A: 1", "B: 1"]):
        assert td(nhom) == ("", {k: k for k in nhom})  # một nhóm, không cùng biến, mức rỗng: giữ nguyên


@pytest.mark.parametrize("t,nd", [([3, 12.0, 40], 0), ([3.5, 12.25], 1), ([0.25, 4.75], 2)])
def test_trung_vi_in_du_chu_so_theo_thang_thoi_gian(t, nd):
    """Theo dõi vài năm mà in «Trung vị: 3» thì mất phần lẻ."""
    assert SC._chu_so_thoi_gian(t) == nd


# ══════════════════════════════ 2. Số và vạch trên trục ══════════════════════════════
def test_so_truc_gon_va_tach_nghin():
    assert [BC.so_truc(v) for v in (32_000_000, 10_000, 9_999, 0.25, -1.5, -0.0, 7)] == [
        "32.000.000", "10.000", "9999", "0,25", f"{BC.TRU}1,5", "0", "7"]
    assert [BC.so_truc(v, "en") for v in (32_000_000, 0.25)] == ["32,000,000", "0.25"]


def test_vua_be_ngang_do_bang_phong_that_va_giu_cum():
    BC.plt_chuan()
    chu = "Hiệu chỉnh (ca–thuần tập, Prentice) [KTC\u00a095%]"
    ra = BC.vua_be_ngang(chu, 1.5, dam=True, co=8.5)
    assert "\n" in ra and "KTC 95%" in ra and _lien(ra) == chu.replace("\u00a0", " ")
    assert all(BC.rong_chu_inch(d, True, 8.5) <= 1.5 for d in ra.split("\n"))
    assert BC.vua_be_ngang(chu, 9.0) == chu.replace("\u00a0", " ")  # đủ chỗ thì một dòng


@pytest.mark.parametrize("lo,hi", [(0.72, 1.05), (0.9, 1.12), (0.4, 2.6), (0.05, 30.0), (0.95, 1.3)])
def test_vach_log_du_ba_vach_va_co_vach_1(lo, hi):
    """HR 0,72–1,05 từng chỉ có hai vạch 0,8 và 1: người đọc không ước được điểm nằm ở đâu."""
    vach = GP._vach_log(lo, hi)
    assert 3 <= len(vach) <= 7 and 1 in vach and all(lo <= v <= hi for v in vach) and vach == sorted(set(vach))


def test_nhan_cuoi_duong_gop_muc_cung_gia_tri_va_gian_ra():
    o = BDP.nhan_cuoi_duong([100.0, 97.0, 100.0, 96.0, 40.0], ["1", "2", "3", "4", "5"])
    assert [(x["y"], x["chu"]) for x in o] == [(40.0, "5"), (96.0, "4"), (97.0, "2"), (100.0, "1, 3")]
    dat = [x["y_nhan"] for x in o]
    assert dat[0] == 40.0 and dat[-1] <= 103.0 and all(b - a >= BDP.CACH_NHAN for a, b in zip(dat, dat[1:]))


def test_so_nghien_cuu_tren_hai_canh_cheo_khong_trung_cho():
    vuong = [(math.cos(g), math.sin(g)) for g in (math.pi / 2, 0, -math.pi / 2, math.pi)]
    canh = [(vuong[0], vuong[2]), (vuong[1], vuong[3]), (vuong[0], vuong[1])]
    cho = BNM.cho_dat_so(canh)
    for i, p in enumerate(cho):
        assert BNM._cach_doan(p, *canh[i]) < 1e-9  # số nằm trên cạnh của nó
        assert all(BNM._cach_doan(p, *c) >= 0.16 for j, c in enumerate(canh) if j != i)
        assert all(math.dist(p, q) >= 0.16 for q in cho[:i])
    assert BNM.cho_dat_so(canh[2:]) == [pytest.approx((0.5, 0.5))]  # không vướng thì đứng giữa cạnh


# ══════════════════════════════ 3. Từng hình ══════════════════════════════
def test_so_do_thiet_ke_ghi_hai_moc_khong_ghi_do_dai(hinh, tmp_path):
    """Cửa sổ −365 đến −1 có 365 ngày mà hình in «364 ngày» (lấy hiệu hai mốc)."""
    BB.ve_so_do_thiet_ke({"don_vi": "ngày", "moc_0": "ngày kê đơn đầu tiên", "cua_so": [
        {"nhan": "Không dùng thuốc trước đó", "tu": -365, "den": -1}, {"nhan": "Hiệp biến", "tu": -365, "den": 0},
        {"nhan": "Xét nghiệm nền", "tu": -30, "den": 0}, {"nhan": "Theo dõi", "tu": 1, "den": 730}]}, tmp_path / "s")
    _f, ax = _mot(hinh)
    t = BC.TRU
    assert _chu(ax)[:4] == [f"{t}365 đến {t}1 ngày", f"{t}365 đến 0 ngày", f"{t}30 đến 0 ngày", "1 đến 730 ngày"]
    assert not re.search(r"\b(364|729)\b", " ".join(_chu(ax)))
    assert [x.get_text() for x in ax.get_xticklabels()] == [f"{t}365", "0", "730"]  # −30, −1 và 1 sát mốc 0


def test_mat_phang_chi_phi_neu_ten_hieu_qua_don_vi_va_giu_bon_goc(hinh, tmp_path):
    rng = np.random.default_rng(7)
    dc, de = (2e6 + 3e6 * rng.normal(size=300)).tolist(), (0.05 + 0.08 * rng.normal(size=300)).tolist()
    BB.ve_ce_plane(dc, de, tmp_path / "c", 14_000_000.0, "đồng", ten_e="số năm sống điều chỉnh")
    _f, ax = _mot(hinh)
    assert _lien(ax.get_xlabel()) == "Hiệu quả tăng thêm ΔE: số năm sống điều chỉnh"
    assert _lien(ax.get_ylabel()) == "Chi phí tăng thêm ΔC (đồng)"
    icer = BC.so_nghin(sum(dc) / sum(de))
    assert _chu_giai(ax)[1:] == [f"Trung bình: ICER = {icer} đồng", "λ = 14.000.000 đồng"]
    goc = {t.get_position(): t.get_text() for t in ax.texts}
    ty = BB.goc_phan_tu(dc, de)
    assert goc == {(x, y): BC.so(ty[k], 1) + "%" for (x, y), k in {
        (0.97, 0.97): "DB_dat_hon_hieu_qua_hon", (0.97, 0.03): "TN_re_hon_hieu_qua_hon_troi",
        (0.03, 0.97): "TB_dat_hon_kem_hon_bi_troi", (0.03, 0.03): "TN_re_hon_kem_hon"}.items()}


def test_loc_xoay_in_gia_tri_co_so_tach_nghin(hinh, tmp_path):
    dong = [{"tham_so": "Giá thuốc", "ket_qua_thap": "28000000", "ket_qua_cao": "36000000", "gia_tri_thap": "0,65",
             "gia_tri_cao": "0,85"}]
    BB.ve_tornado(dong, tmp_path / "t", 32_000_000, "ICER (đồng/QALY)")
    BB.ve_tornado([{**dong[0], "ket_qua_thap": "0.12", "ket_qua_cao": "0.4"}], tmp_path / "t2", 0.25, "Xác suất")
    lon, le = (_lien(f.axes[0].get_xlabel()) for f in hinh.values())
    assert lon == "ICER (đồng/QALY); giá trị cơ sở 32.000.000" and le == "Xác suất; giá trị cơ sở 0,25"


def test_pheu_mendel_goi_ten_he_so_chan(hinh, tmp_path, monkeypatch):
    monkeypatch.setattr(BMR, "_kiem_kq", lambda kq: kq["tung"])
    monkeypatch.setattr(BMR, "dinh_huong", lambda ds: ds)
    BMR.ve_pheu({"tung": [{"r": 0.1 * i, "se_r": 0.05 + 0.01 * i} for i in range(1, 9)], "ivw": {"beta": 0.3},
                 "egger": {"beta": 0.2, "chan": 0.0123, "p_chan": 0.41}}, tmp_path / "p")
    assert "Hệ số chặn MR-Egger: 0,0123; p = 0,410" in _chu(_mot(hinh)[1])


def _nma(**them):
    return {"tham_chieu": "Giả dược", "p_score": {"A": 0.4, "B": 0.9, "Giả dược": 0.1}, "thang": "log",
            "ngau_nhien": [{"can_thiep": c, "doi_chung": "Giả dược", "te": te, "ci_95": [te - 0.2, te + 0.15]}
                           for c, te in (("A", -0.05), ("B", -0.16))], **them}


def test_rung_mang_luoi_neu_thuoc_do_tham_chieu_va_mo_hinh(hinh, tmp_path):
    """Trục từng chỉ ghi «Hiệu ứng»: người đọc không biết đó là HR hay hiệu số."""
    BNM.ve_rung(_nma(ten_hieu_ung="HR"), tmp_path / "n1")
    BNM.ve_rung(_nma(), tmp_path / "n2", nhan_kq="Tỷ số nguy cơ nhập viện")
    BNM.ve_rung(_nma(), tmp_path / "n3")
    duoi = " so với giả dược (mô hình hiệu ứng ngẫu nhiên, KTC 95%)"
    assert [_lien(f.axes[0].get_xlabel()) for f in hinh.values()] == [
        ten + duoi for ten in ("Tỷ số nguy cơ tức thời", "Tỷ số nguy cơ nhập viện", "Hiệu ứng")]
    ax = hinh["n1"].axes[0]
    assert ax.get_xscale() == "log" and all(re.fullmatch(r"\d+(,\d+)?", t.get_text()) for t in ax.get_xticklabels())
    assert [t.get_text().split("  ")[0] for t in ax.get_yticklabels()] == ["B", "A"]  # P-score cao ở trên


def _dong_gen(n=120):
    return [{"g": str(i % 3 if i % 2 else i % 2), "nhom": "Ca bệnh" if i % 2 else "Chứng"} for i in range(n)]


def test_phan_bo_gia_tri_nguyen_it_muc_ve_cot_ty_le(hinh, tmp_path):
    """Kiểu gen 0/1/2 từng vẽ histogram kèm đường cong chuẩn, và hai nhóm khác cỡ mẫu so bằng số đếm."""
    kq = MT.ve_phan_bo(_dong_gen(), "g", tmp_path / "g", "nhom", nhan_bien="Kiểu gen",
                       nhan_muc={"0": "CC", "1": "CT", "2": "TT"})
    _f, ax = _mot(hinh)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["CC", "CT", "TT"] and len(ax.lines) == 0
    assert _lien(ax.get_ylabel()) == "Tỷ lệ trong nhóm (%)" and _lien(ax.get_xlabel()) == "Kiểu gen"
    ty = kq["ty_le_muc"]
    assert all(sum(v.values()) == pytest.approx(100) for v in ty.values()) and ty["Chứng"]["0"] == 100
    cao = sorted(round(p.get_height(), 6) for p in ax.patches)
    assert cao == sorted(round(v, 6) for m in ty.values() for v in m.values())
    assert "histogram" not in kq["ghi_chu"].lower()


def test_phan_bo_khong_so_voi_chuan_thi_khong_ve_duong_cong(hinh, tmp_path):
    dong = [{"x": repr(0.4 + 0.013 * i)} for i in range(90)]
    MT.ve_phan_bo(dong, "x", tmp_path / "a", duong_chuan=False, nhan_dem="Số khu vực")
    MT.ve_phan_bo(dong, "x", tmp_path / "b")
    a, b = (f.axes[0] for f in hinh.values())
    assert len(a.lines) == 0 and a.get_ylabel() == "Số khu vực"
    assert len(b.lines) == 1 and b.get_ylabel() == "Số đối tượng"


def test_phan_bo_to_dung_khoang_nguy_co_va_moi_cot_rong_bang_khoang(hinh, tmp_path):
    """Cửa sổ nguy cơ 0–20 ngày: cột nằm trong cửa sổ đếm đúng số ca của cửa sổ, không lẫn ngày kề bên."""
    ngay = [-60, -41, -22, -1, 0, 3, 7, 11, 20, 20, 21, 25, 40, 77]
    MT.ve_phan_bo([{"d": repr(float(v))} for v in ngay], "d", tmp_path / "v", duong_chuan=False,
                  nhan_dem="Số ca mỗi 21 ngày", vung=(-0.5, 20.5, "Cửa sổ nguy cơ (ngày 0–20)"))
    _f, ax = _mot(hinh)
    from matplotlib.colors import to_hex

    to = [p for p in ax.patches if to_hex(p.get_facecolor()) == "#c9851a"]
    assert len(to) == 1 and to[0].get_height() == sum(0 <= v <= 20 for v in ngay)
    assert to[0].get_x() == pytest.approx(-0.5) and to[0].get_width() == pytest.approx(21)
    assert "Cửa sổ nguy cơ (ngày 0–20)" in _chu_giai(ax)


def test_so_tren_cot_co_nen_trang_de_luoi_ngang_khong_gach_qua(hinh, tmp_path):
    dong = [{"nhom": "AB"[i % 2], "dat": str(int(i % 5 < 2 + i % 2))} for i in range(200)]
    MT.ve_cot_ktc(dong, "dat", tmp_path / "c", muc="1", cot_nhom="nhom")
    _f, ax = _mot(hinh)
    so = [t for t in ax.texts if "%" in t.get_text() or re.search(r"\d", t.get_text())]
    assert len(so) == 2 and all(t.get_bbox_patch() is not None and t.get_bbox_patch().get_facecolor()[:3] == (1, 1, 1)
                                for t in so)


def test_dong_thoi_gian_ca_ghi_so_nhu_so_lieu(hinh, tmp_path):
    """Cùng một đường mà in «88,0», «210», «96,0»."""
    kq = MTC.phan_tich([{"a0": 88, "a1": 210, "a2": 96, "b0": 1.5, "b1": 2, "b2": 3}], ["a0", "a1", "a2"], [0, 14, 180],
                       ["b0", "b1", "b2"])
    BMC.ve_dong_thoi_gian(kq, tmp_path / "d", "vi", {"a2": "Creatinin (µmol/L)", "b2": "Albumin niệu (g/L)"})
    fig, _ax = _mot(hinh)
    assert [_chu(ax) for ax in fig.axes] == [["88", "210", "96"], ["1,5", "2,0", "3,0"]]


def test_mau_cac_muc_thu_tu_dam_dan_va_khong_gan_trang(hinh, tmp_path):
    rng = np.random.default_rng(3)
    x = rng.normal(60, 10, 240)
    muc = [str(int(v)) for v in np.digitize(x + rng.normal(0, 8, 240), [50, 58, 66])]
    HQ.ve_xac_suat_thu_tu(muc, x, tmp_path / "x", "Tuổi (năm)")
    _f, ax = _mot(hinh)
    sang = [float(np.dot(c.get_facecolor()[0][:3], (0.299, 0.587, 0.114))) for c in ax.collections]
    assert len(sang) == 4 and sang == sorted(sang, reverse=True) and sang[0] < 0.95
    assert min(a - b for a, b in zip(sang, sang[1:])) > 0.1  # hai mức kề nhau phân biệt được khi in đen trắng


@pytest.mark.parametrize("dao", [False, True])
def test_rung_uoc_luong_cot_tho_luon_dung_truoc(hinh, tmp_path, dao):
    """Bảng vào để «Hiệu chỉnh» trước thì màu và cột của hai mô hình đổi chỗ giữa các bài."""
    dong = [{"bien": "Tuổi", "muc": "", "mo_hinh": m, "uoc_luong": u, "duoi": lo, "tren": hi, "p": "0.01"}
            for m, u, lo, hi in (("Thô (Cox)", "1.5", "1.2", "1.9"), ("Hiệu chỉnh (Cox)", "1.3", "1.1", "1.6"))]
    HQ.ve_forest_uoc_luong(dong[::-1] if dao else dong, "HR", tmp_path / "f")
    fig, _ax = _mot(hinh)
    chu = [t for ax in fig.axes for t in ax.texts]
    dau = {k: next(t for t in chu if k in t.get_text() and "KTC" in t.get_text()) for k in ("Thô", "Hiệu chỉnh")}
    so = {k: next(t for t in chu if t.get_text().startswith(v)) for k, v in (("Thô", "1,50"), ("Hiệu chỉnh", "1,30"))}
    assert dau["Thô"].get_position()[0] < dau["Hiệu chỉnh"].get_position()[0]
    for k in dau:  # số đứng đúng cột và cùng màu với tiêu đề cột
        assert so[k].get_position()[0] == dau[k].get_position()[0] and so[k].get_color() == dau[k].get_color()


def test_cot_ca_thuan_tap_goi_dung_ten_rieng_cua_cach_dat_trong_so():
    """Mã «prentice», «barlow» của kế hoạch phân tích từng in nguyên lên tiêu đề cột của hình rừng."""
    cc = {"hr": 1.42, "hr_ci_95": [1.1, 1.8], "p": 0.01, "hiep_bien": ["tuoi"], "phuong_phap_chinh": "barlow",
          "hr_phu": 1.39, "hr_phu_ci_95": [1.0, 1.9], "phuong_phap_phu": "prentice"}
    for hiep_bien, kieu in ((["tuoi"], "Hiệu chỉnh"), ([], "Thô")):
        bang = HG._bang_tho_hieu_chinh({"phan_tich": [{"id": "MT1", "mo_ta": "Dùng thuốc kéo dài", "vai": "chinh",
                                                       "uoc_luong": {"ca_thuan_tap": {**cc, "hiep_bien": hiep_bien}}}]})
        assert [d["mo_hinh"] for d in bang["HR"]] == [f"{kieu} (ca–thuần tập, Barlow)",
                                                      f"{kieu} (ca–thuần tập, Prentice)"]


def test_bang_do_luong_phuong_trinh_cau_truc_khong_cat_nhan_giua_tu():
    """Nhãn chỉ báo trên 80 ký tự từng bị cắt ngang chữ ở khung bảng của đề cương."""
    vua = "Nhân viên y tế giải thích rõ ràng cách dùng thuốc, tác dụng phụ và dấu hiệu cần đi khám lại ngay"
    dai = vua + ", kể cả khi người bệnh không hỏi hoặc có người nhà đi cùng"
    bien = {m: KBB.Bien(m, nhan, "thu_tu") for m, nhan in (("c1", vua), ("c2", dai))}
    nc = KBB.NguCanh("cross_sectional", ["Mô hình hài lòng"], bien, [], [],
                     pls={"cau_truc": [{"ma": "GT", "ten": "giao tiếp", "mode": "A", "muc": ["c1", "c2"]}]})
    o1, o2 = (d[1] for d in KBB._khung_pls(nc, 1, "Mô hình hài lòng")[0].dong)
    assert 80 < len(vua) <= 110 < len(dai) and o1 == vua
    assert o2.endswith("…") and len(o2) <= 110 and dai.startswith(o2[:-1]) and not dai[len(o2) - 1].isalnum()


def test_bland_altman_ghi_don_vi_mot_lan_va_nhan_dung_duong(hinh, tmp_path):
    rng = np.random.default_rng(5)
    a = rng.normal(130, 12, 80)
    kq = DL.ve_bland_altman(a.tolist(), (a + rng.normal(1, 3, 80)).tolist(), tmp_path / "ba", "Huyết áp cổ tay (mmHg)",
                            "Huyết áp bắp tay (mmHg)", nguong=5.0)
    _f, ax = _mot(hinh)
    assert (ax.get_xlabel() + ax.get_ylabel()).count("mmHg") == 2
    le = [t for t in ax.texts if t.get_position()[0] > 1]  # nhãn ở lề phải
    assert len(le) == 5 and {t.get_text() for t in le} >= {f"+Δ định trước: {BC.so(5, 2)}",
                                                           f"{BC.TRU}Δ định trước: {BC.so(-5, 2)}"}
    so_o_le = [float(t.get_text().split(": ")[1].replace(BC.TRU, "-").replace(",", ".")) for t in le]
    assert so_o_le == sorted(so_o_le) and [t.get_position()[1] for t in le] == sorted(t.get_position()[1] for t in le)
    assert kq["n"] == 80


def test_roc_hai_xet_nghiem_dat_so_sanh_auc_trong_chu_giai(hinh, tmp_path):
    rng = np.random.default_rng(11)
    y = np.repeat([1, 0], 70)
    p = np.clip(rng.normal(np.where(y == 1, 0.6, 0.4), 0.15), 0, 1)
    CD.ve_roc(y, {"Xét nghiệm A": p, "Xét nghiệm B": rng.random(140)}, tmp_path / "r")
    tieu_de, *muc = _chu_giai(_mot(hinh)[1])
    assert "DeLong" in tieu_de and re.search(r"p [=<] 0,\d+", tieu_de) and any("Xét nghiệm A" in m for m in muc)


# ══════════════════════════════ 4. Lời gọi từ khâu G6 ══════════════════════════════
def _goi(monkeypatch, tmp_path, ts, df, mo_dun, ham):
    goi: list = []
    monkeypatch.setattr(mo_dun, ham, lambda *a, **k: goi.append((a, k)))
    return _ve_phan_tich(monkeypatch, tmp_path, ts, df), goi


def test_giai_thua_chu_thich_noi_a_va_b_la_gi(monkeypatch, tmp_path):
    import pandas as pd

    df = pd.DataFrame([{"yt_a": i % 2, "yt_b": i // 2 % 2, "diem": 50 + i % 7} for i in range(48)])
    ts = {"loai_dac_thu": "giai_thua", "outcome": "diem", "yeu_to_a": "yt_a", "yeu_to_b": "yt_b"}
    (ct,), _g = _goi(monkeypatch, tmp_path, ts, df, MT, "ve_phan_bo")
    assert "(n = 48 người; yếu tố A — thuốc hạ áp (0 = chứng, 1 = có); B: tập thể dục có giám sát)" in ct


def test_di_truyen_ghi_ten_kieu_gen_tren_vach(monkeypatch, tmp_path):
    import pandas as pd

    df = pd.DataFrame([{"nhom": i % 2, "gen": i % 3} for i in range(60)])
    _ct, goi = _goi(monkeypatch, tmp_path, {"loai_dac_thu": "di_truyen", "nhom": "nhom", "kieu_gen": "gen"}, df, MT,
                    "ve_phan_bo")
    assert goi[0][1]["nhan_muc"] == TU_DIEN["gen"]["ma"]


def test_tu_doi_chung_to_dung_cua_so_nguy_co(monkeypatch, tmp_path):
    import pandas as pd

    df = pd.DataFrame([{"qs": 365, "bc": 30 + 7 * i, "pn": 60 + i} for i in range(40)])
    ts = {"loai_dac_thu": "sccs", "quan_sat": "qs", "bien_co": "bc", "phoi_nhiem": "pn", "cua_so_dau": 1,
          "cua_so_cuoi": 21}
    _ct, goi = _goi(monkeypatch, tmp_path, ts, df, MT, "ve_phan_bo")
    k = goi[0][1]
    assert k["vung"] == (0.5, 21.5, "Cửa sổ nguy cơ (ngày 1–21)") and k["nhan_dem"] == "Số ca mỗi 21 ngày"
    assert k["duong_chuan"] is False


@pytest.mark.parametrize("ts,cot,nhan_dem", [
    ({"loai_dac_thu": "nhi_thuc_am", "outcome": "so_dot", "nhom": "nhom"}, ["so_dot", "nhom"], "Số người"),
    ({"loai_dac_thu": "sinh_thai", "outcome": "so_ca", "ky_vong": "ky_vong", "phoi_nhiem": "tuoi"},
     ["so_ca", "ky_vong", "tuoi"], "Số khu vực")])
def test_so_dem_va_ty_so_chuan_hoa_khong_ve_kem_duong_chuan(monkeypatch, tmp_path, ts, cot, nhan_dem):
    import pandas as pd

    rng = np.random.default_rng(9)
    df = pd.DataFrame({"so_dot": rng.poisson(1.4, 80), "nhom": [i % 2 for i in range(80)],
                       "tuoi": rng.normal(60, 8, 80), "ky_vong": rng.uniform(6, 14, 80),
                       "so_ca": rng.poisson(10, 80)})[cot]
    _ct, goi = _goi(monkeypatch, tmp_path, ts, df, MT, "ve_phan_bo")
    assert goi[0][1]["duong_chuan"] is False and goi[0][1]["nhan_dem"] == nhan_dem


def test_chi_phi_hieu_qua_dua_ten_hieu_qua_va_don_vi_tien_vao_hinh(monkeypatch, tmp_path):
    import pandas as pd

    rng = np.random.default_rng(2)
    df = pd.DataFrame({"nhom": [i % 2 for i in range(60)], "chi_phi": 5e6 + 1e6 * rng.random(60),
                       "qaly": 0.6 + 0.1 * rng.random(60)})
    ts = {"loai_dac_thu": "kinh_te", "nhom": "nhom", "chi_phi": "chi_phi", "hieu_qua": "qaly", "nguong_wtp": 150e6}
    monkeypatch.setattr(BB, "ve_ceac", lambda *a, **k: None)
    _ct, goi = _goi(monkeypatch, tmp_path, ts, df, BB, "ve_ce_plane")
    assert goi[0][1]["ten_e"] == "số năm sống điều chỉnh" and goi[0][1]["don_vi_c"] == "đồng"


def test_delphi_chu_thich_noi_so_o_cuoi_duong(monkeypatch, tmp_path):
    """Hình ghi «2, 4» ở cuối đường: chú thích phải nói đó là thứ tự của mục."""
    import pandas as pd

    df = pd.DataFrame([{f"m{m}_v{v}": 5 + (i + m * v) % 5 for m in (1, 2, 3) for v in (1, 2)} for i in range(12)])
    ts = {"loai_dac_thu": "delphi", "cot_muc": list(df.columns), "so_vong": 2, "nguong_dong_thuan": 0.75, "n_moi": 14}
    (ct,), goi = _goi(monkeypatch, tmp_path, ts, df, BDP, "ve_phan_tram")
    assert len(goi) == 1 and "của 3 mục qua 2 vòng Delphi" in ct and "số ở cuối đường: thứ tự của mục" in ct


def test_bieu_do_uoc_luong_khong_lap_thuoc_do_khong_in_ten_cot(monkeypatch, tmp_path):
    """«Phân tích phụ (OR thô) [OR thô]»; «Nhóm nhỏ: nữ: chỉ người có gioi = 2»."""
    bat: dict = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, d, du_lieu=None: bat.update(kh.dac_ta))

    ten_or = next(n for _k, n, u, _c in CS._THUOC_DO_G6 if u == "OR_adj")

    def pt(ma, vai, mo_ta, cot, gia, ktc):
        khoa = next(k for k, _n, u, _c in CS._THUOC_DO_G6 if u == cot)
        return {"id": ma, "vai": vai, "mo_ta": mo_ta, "trang_thai": "DA_CHAY",
                "uoc_luong": {khoa: {cot: gia, "CI_95": ktc}}}

    pr = pt("PT1", "chinh", "", "PR_adj", 1.4, [1.1, 1.8])
    phu = pt("PT2", "phu", f"Tác hại theo nhóm ({ten_or})", "OR_adj", 1.8, [1.2, 2.6])
    nho = pt("PT3", "nhom_con", "Nhóm nhỏ tiền định: nữ: chỉ người có gioi = 2", "PR_adj", 1.4, [1.1, 1.8])
    assert CS.ve_forest_g6({"phan_tich": [pr, phu, nho]}, tmp_path)
    assert bat["nhan"][1] == f"Phân tích phụ: Tác hại theo nhóm ({ten_or})"  # thước đo đã có trong tên
    assert bat["nhan"][2].startswith("Nhóm nhỏ tiền định: nữ [") and "gioi" not in " ".join(bat["nhan"])


# ══════════════════════════════ 5. Bảng ở bản thảo và khung đề cương ══════════════════════════════
def test_cau_dung_lien_sau_bang_duoc_tach_khoi_bang():
    """Không có dòng trống, trình đọc markdown lấy câu ấy làm một hàng của bảng."""
    van = "| A | B |\n|---|---|\n| 1 | 2 |\nGhi chú: x.\n\n| C |\n|---|\n| 3 |\n\nĐoạn.\n```\n| mã |\nkhông tách\n```\n"
    ra = G7.tach_cau_khoi_bang(van)
    assert ra == van.replace("| 1 | 2 |\nGhi", "| 1 | 2 |\n\nGhi") and G7.tach_cau_khoi_bang(ra) == ra


def test_ban_thao_ghi_ra_da_tach_cau_khoi_bang():
    """Mọi khối của bản thảo ghép xong mới qua bước tách, nên bước đó phải là phép gọi ngoài cùng của `artifact`."""
    cay = ast.parse((ROOT / "tools" / "run_g7_auto.py").read_text(encoding="utf-8"))
    main = next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    gan = [n.value for n in ast.walk(main) if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == "artifact" for t in n.targets)]
    assert gan and all(isinstance(v, ast.Call) and getattr(v.func, "id", "") == "tach_cau_khoi_bang" for v in gan)


def test_bang_bao_cao_ca_goi_ten_chung_cua_cac_moc_va_ngay_la_so_nguyen():
    """Cả dòng thời gian từng mang tên của mốc cuối («Huyết áp … ngày 180») và ngày in «180.0»."""
    kq = MTC.phan_tich([{"ha_0": 168, "ha_14": 150, "ha_180": 128}], ["ha_0", "ha_14", "ha_180"], [0, 14, 180])
    van = "\n".join(G7._khoi_mo_ta_ca_g6(kq, "G6_tom_tat.json", ""))
    assert "| `ha_0+ha_14+ha_180` | 168.0 (0.0⟦0⟧) | 128.0 (180.0⟦0⟧) |" in van
    assert "theo dõi 180.0⟦0⟧ ngày" in van and "| 3 | 180.0⟦0⟧ | `ha_180` | 128.0 |" in van
    nhan = {f"ha_{m}": {"nhan": f"Huyết áp tâm thu ngày {m} (mmHg)"} for m in (0, 14, 180)}
    assert G7._ten_bien_doc_duoc("ha_0+ha_14+ha_180", nhan) == "Huyết áp tâm thu (mmHg)"
    assert G7._ten_bien_doc_duoc("ha_0+la", nhan) is None  # một cột không có nhãn: giữ tên máy, không đoán
    assert G7._ngay_g6(0.5) == G7._so_g6(0.5) and "⟦" not in G7._ngay_g6("—")


def test_so_do_chu_de_khong_cat_giua_tu():
    dai = "Mô tả trải nghiệm " + "và rào cản tuân thủ điều trị của người bệnh " * 8
    ngan = "Mô tả rào cản tuân thủ điều trị của người bệnh tăng huyết áp mới được kê insulin tại phòng khám"
    goc = [KBB._khung_dinh_tinh(None, 1, t)[1].dac_ta["goc"] for t in (dai, ngan)]
    assert goc[1] == ngan and goc[0].endswith("…") and dai.startswith(goc[0][:-1] + " ")


def test_kaplan_meier_cua_khau_phan_tich_khong_de_chu_len_duong(hinh, tmp_path, monkeypatch):
    pytest.importorskip("lifelines")
    df = _song_con()
    df["bc1"] = (df["bien_co"] == 1).astype(int)
    kq = RSA.kaplan_meier_summary(df, "thoi_gian", "bc1", "thuoc", out_path=tmp_path / "km.png")
    assert "plot_error" not in kq, kq.get("plot_error")
    fig, ax = _mot(hinh)
    assert any(t.startswith("Log-rank: p") for t in _chu(ax)) and HH.hoan_thien(fig) == []


def test_kaplan_meier_cua_khuon_lenh_g6_cung_tranh_duong_cong(hinh, tmp_path):
    """Khuôn lệnh độc lập ghi vào exports/ vẽ cùng đường cong; ô Log-rank từng đặt cứng ở góc dưới phải, đúng chỗ đường
    cong đi qua khi tỷ lệ chưa có biến cố xuống thấp."""
    pytest.importorskip("lifelines")
    import chuan_trinh_bay as CTB
    import matplotlib.pyplot as p
    import run_g6_auto as G6
    from lifelines import KaplanMeierFitter
    from lifelines.statistics import logrank_test

    khoi = ast.parse(G6._RUN_CLI_TEMPLATE).body
    ham = next(n for n in khoi if isinstance(n, ast.FunctionDef) and n.name == "plot_km")
    khong_gian = {"plt": p, "Path": Path, "KaplanMeierFitter": KaplanMeierFitter, "logrank_test": logrank_test,
                  "_chuan_he": lambda: (CTB, BC)}
    exec(compile(ast.Module([ham], []), "khuon_g6", "exec"), khong_gian)
    df = _song_con()
    df["bc1"] = (df["bien_co"] == 1).astype(int)
    khong_gian["plot_km"](df, "thoi_gian", "bc1", "thuoc", tmp_path / "km.png")
    fig, ax = _mot(hinh)
    assert any(t.startswith("Log-rank: p") for t in _chu(ax)) and HH.hoan_thien(fig) == []


# ══════════════════════════════ 6. Lượt giả lập đỏ khi hình còn chữ đè ══════════════════════════════
def test_gia_lap_gom_canh_bao_hinh_va_bo_phan_cham_do(tmp_path):
    canh = f"{BC.DAU_CHU_DE}: km: chữ «Trung vị» nằm trên dữ liệu"
    tv = TV.TronVong("dinh_tinh", tmp_path, chay=lambda *_a, **_k: {"ma": 0, "ra": f"Đã vẽ 3 hình\n  {canh}\nxong"})
    tv.chay("Vẽ hình", "hinh_g6.py")
    assert tv.du_lieu["chu_de_tren_hinh"] == [canh]
    bc = tmp_path / "bc.json"
    for ds, do in (([canh, canh], True), ([], False)):
        bc.write_text(json.dumps({"ma": "x", "du_lieu": {"chu_de_tren_hinh": ds}}), encoding="utf-8", newline="\n")
        assert any(x.startswith("1 hình còn chữ đè nhau") and "Trung vị" in x for x in KG.kiem_mot(bc)) is do
