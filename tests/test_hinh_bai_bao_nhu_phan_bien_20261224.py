"""Hình của bài báo, soi như một phản biện (24/12/2026).

Các lượt đọc trước chỉ đọc CHỮ bản thảo; soi hình của 11 loại đề tài giả lập mới thấy: đường ROC của xét nghiệm nhị phân
vẽ bậc thang (độ nhạy 76% ngay ở dương tính giả 0%, trái với AUC in trên hình); điểm cắt định trước bị thay bằng điểm
Youden chọn từ dữ liệu; sơ đồ luồng in ghi chú nội bộ; tên biến máy, «OR thô» đứng cạnh RR, nhãn bị cắt, chú giải đè tên
trục, vạch «6 × 10⁰», hình dữ liệu thiếu trống trơn. Đo trên hình thật vừa vẽ, không đo trên mã.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bieu_do_bao_cao as BB  # noqa: E402
import bieu_do_chan_doan as CD  # noqa: E402
import bieu_do_chung as BC  # noqa: E402
import bieu_do_gop as GP  # noqa: E402
import bieu_do_hoi_quy as HQ  # noqa: E402
import bieu_do_mo_ta as MT  # noqa: E402
import hinh_g6 as HG  # noqa: E402

from tests.test_bieu_do_do_luong_bao_cao_20261121 import FX  # noqa: E402
from tests.test_bieu_do_gop_20261121 import _bcg_ds  # noqa: E402
from tests.test_hinh_g6_20261121 import CHI_MUC, PHAN_TICH, _nap, du_lieu  # noqa: E402, F401


@pytest.fixture()
def hinh(monkeypatch):
    """Giữ lại Figure vừa vẽ thay vì ghi tệp, để đo chữ và đường trên chính hình đó."""
    import matplotlib.pyplot as plt

    ra: list = []
    monkeypatch.setattr(BC, "luu", lambda fig, *_a, **_k: ra.append(fig) or [])
    monkeypatch.setattr(plt, "close", lambda *_a: None)
    yield ra
    monkeypatch.undo()
    for f in ra:
        plt.close(f)


def _chu(fig) -> str:
    from matplotlib.text import Text

    fig.canvas.draw()
    return "\n".join(t.get_text() for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip())


# ───────────────────────────── ROC ─────────────────────────────
@pytest.mark.parametrize("muc", [2, 4, 60])
def test_dien_tich_duoi_duong_roc_da_ve_bang_auc_in_tren_hinh(hinh, tmp_path, muc):
    rng = np.random.default_rng(3)
    y = np.repeat([1, 0], [70, 90])
    x = np.clip(np.round(rng.normal(np.where(y == 1, 0.62, 0.40), 0.2) * (muc - 1)), 0, muc - 1)
    kq = CD.ve_roc(y, {"XN": x}, tmp_path / "r")
    duong = max(hinh[0].axes[0].lines, key=lambda d: len(d.get_xdata()) if d.get_color() != "#999999" else 0)
    assert duong.get_drawstyle() == "default"
    x_v, y_v = np.asarray(duong.get_xdata(), dtype=float), np.asarray(duong.get_ydata(), dtype=float)
    dt = abs(float(np.sum(np.diff(x_v) * (y_v[1:] + y_v[:-1]) / 2)))
    r = next(v for v in _tim(kq, "auc") if isinstance(v, float))
    assert dt == pytest.approx(r, abs=1e-9)


def _tim(x, khoa):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == khoa:
                yield v
            yield from _tim(v, khoa)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _tim(v, khoa)


def test_roc_danh_dau_diem_cat_dinh_truoc_khong_phai_youden(hinh, tmp_path):
    y = np.array([1] * 6 + [0] * 6)
    x = np.array([9, 8, 7, 6, 3, 2, 5, 4, 3, 2, 1, 1], dtype=float)
    kq = CD.ve_roc(y, {"XN": x}, tmp_path / "r", diem_cat=3.0)
    dc = next(_tim(kq, "diem_cat_dinh_truoc"))
    assert dc == {"nguong": 3.0, "do_nhay": 5 / 6, "do_dac_hieu": 3 / 6}
    diem = [d for d in hinh[0].axes[0].lines if d.get_marker() == "o"]
    assert [(round(float(d.get_xdata()[0]), 6), round(float(d.get_ydata()[0]), 6)) for d in diem] == [
        (0.5, round(5 / 6, 6))]
    chu = _chu(hinh[0])
    assert "Điểm cắt định trước" in chu and "Youden" not in chu and "3 (83%; 50%)" in chu


def test_roc_xet_nghiem_nhi_phan_khong_in_nguong_gia(hinh, tmp_path):
    y = np.array([1] * 10 + [0] * 10)
    x = np.array([1] * 8 + [0] * 2 + [1] * 3 + [0] * 7, dtype=float)
    CD.ve_roc(y, {"Test nhanh": x}, tmp_path / "r", diem_cat=1.0)
    chu = _chu(hinh[0])
    assert "(80%; 70%)" in chu and "1,000" not in chu and "1 (80%" not in chu


# ───────────────────────────── Sơ đồ luồng, RoB, kinh tế ─────────────────────────────
def test_so_do_luong_khong_in_ghi_chu_noi_bo_nhung_van_ghi_o_tep_so_lieu(hinh, tmp_path):
    dong = MT.doc_csv(FX / "so_do_luong_mau.csv")
    kq = BB.ve_so_do_luong(dong, tmp_path / "l", "CONSORT 2025 — hệ đặt sơ đồ bắt buộc vì…")
    assert "hệ đặt" not in _chu(hinh[0]) and "CONSORT" not in _chu(hinh[0])
    assert kq["chuan"].startswith("CONSORT 2025")


def test_rob_mot_mien_chu_giai_khong_de_ten_truc_va_khong_lap_ten_cong_cu(hinh, tmp_path):
    muc = ["Low", "High", "Some concerns", "Low"]
    dong = [{"nghien_cuu": f"NC {i}", "RoB 2 — tổng thể": m} for i, m in enumerate(muc)]
    BB.ve_rob(dong, tmp_path / "r", "RoB 2")
    fig = hinh[0]
    fig.canvas.draw()
    axt = fig.axes[-1]
    ten_truc, chu_giai = axt.xaxis.label.get_window_extent(), axt.get_legend().get_window_extent()
    assert not ten_truc.overlaps(chu_giai)
    assert all(a.get_title(loc="left") != "RoB 2" for a in fig.axes)


def test_so_tien_co_dau_tach_nghin(hinh, tmp_path):
    assert BC.so_nghin(3247421.4) == "3.247.421" and BC.so_nghin(-14e6) == "−14.000.000"
    assert BC.so_nghin(3247421.4, "en") == "3,247,421"
    dc, de = [2e6, 3e6, 4e6], [0.1, 0.2, 0.3]
    BB.ve_ce_plane(dc, de, tmp_path / "c", 14_000_000.0, don_vi_c="đồng")
    chu = _chu(hinh[0])
    assert "ICER = 15.000.000" in chu and "λ = 14.000.000" in chu and "14000000" not in chu
    assert "4000000" not in chu  # nhãn trục tung cũng tách nghìn


def test_so_gon_bo_so_0_thua():
    assert [BC.so_gon(v, 3) for v in (2.67, 3.0, 0.125, 100.0)] == ["2,67", "3", "0,125", "100"]
    assert BC.so_gon(100, 0) == "100"


# ───────────────────────────── Forest ước lượng, spline ─────────────────────────────
@pytest.mark.parametrize("phong", ["", "DejaVu Serif"])  # DejaVu Serif: máy không có Times New Roman (Linux, GitHub)
def test_ten_phan_tich_dai_khong_bi_cat_va_khong_lan_sang_khung_hinh(hinh, tmp_path, monkeypatch, phong):
    if phong:
        chuan = BC.plt_chuan

        def _thay_phong():
            plt = chuan()
            plt.rcParams.update({"font.family": [phong], "font.serif": [phong]})
            return plt

        monkeypatch.setattr(BC, "plt_chuan", _thay_phong)
    dai = "Phân tích theo đúng đề cương trong nhóm người dùng đủ thuốc và tái khám đúng hẹn ở tháng thứ sáu"
    bang = [{"bien": dai, "muc": "Phân tích chính", "mo_hinh": "Hiệu chỉnh (SAP)", "uoc_luong": "1.4",
             "duoi": "1.1", "tren": "1.8", "p": "0.01"},
            {"bien": "Ca đầy đủ", "muc": "Độ nhạy", "mo_hinh": "Hiệu chỉnh (SAP)", "uoc_luong": "1.3",
             "duoi": "1.0", "tren": "1.7", "p": "0.04"}]
    HQ.ve_forest_uoc_luong(bang, "SHR", tmp_path / "f", ten_cot="Phân tích")
    fig = hinh[0]
    chu = _chu(fig)
    assert "Phân tích\n" in chu + "\n" and "Biến / mức" not in chu and (
        "Tỷ số nguy cơ tức thời dưới phân phối" in chu)
    phai = fig.axes[0].get_window_extent().x1
    for t in fig.axes[0].texts:
        assert t.get_window_extent().x1 <= phai + 1, t.get_text()


def test_spline_vach_truc_khong_in_luy_thua_va_chu_thich_nam_tren_khung(hinh, tmp_path):
    rng = np.random.default_rng(5)
    x = rng.normal(50, 12, 400)
    y = (rng.random(400) < 1 / (1 + np.exp(-(0.09 * (x - 50))))).astype(int)
    HQ.ve_spline(x, y, tmp_path / "s", "Tuổi (năm)")
    fig = hinh[0]
    fig.canvas.draw()
    ax = fig.axes[0]
    nhan = [t.get_text() for t in [*ax.get_yticklabels(), *ax.get_yticklabels(minor=True)] if t.get_text()]
    assert nhan and not [n for n in nhan if "10^" in n or "times" in n or "×" in n], nhan
    ghi = next(t for t in ax.texts if "Tham chiếu" in t.get_text())
    assert ghi.get_window_extent().y0 >= ax.get_window_extent().y1 - 1


# ───────────────────────────── Mô tả, dữ liệu thiếu, gộp ─────────────────────────────
def test_cot_ktc_bien_nhi_phan_da_co_nhan_khong_in_bang_1(hinh, tmp_path):
    dong = [{"dat": str(i % 2), "nhom": "A" if i < 20 else "B"} for i in range(40)]
    MT.ve_cot_ktc(dong, "dat", tmp_path / "a", muc="1", cot_nhom="nhom", nhan_bien="Đạt kiểm soát huyết áp")
    MT.ve_cot_ktc(dong, "dat", tmp_path / "b", muc="1", cot_nhom="nhom")
    assert "= 1" not in hinh[0].axes[0].get_ylabel() and "dat = 1" in hinh[1].axes[0].get_ylabel()


def test_hinh_thieu_in_nhan_va_khong_lap_cot(hinh, tmp_path):
    dong = [{"ha_t6": "" if i % 5 == 0 else "1", "tuoi": "" if i % 7 == 0 else "50"} for i in range(40)]
    kq = MT.ve_thieu(dong, tmp_path / "t", ["ha_t6", "tuoi", "ha_t6"], nhan={"ha_t6": "Huyết áp tháng 6"})
    chu = _chu(hinh[0])
    assert "Huyết áp tháng 6" in chu and "ha_t6" not in chu and "tuoi" in chu
    assert "ha_t6" in str(kq)  # tệp số liệu cạnh hình giữ tên cột để truy ngược


def test_forest_gop_ghi_ten_hai_nhanh(hinh, tmp_path):
    GP.ve_forest(_bcg_ds(), "RR", tmp_path / "f", ten_nhanh=("Can thiệp", "Đối chứng"))
    chu = _chu(hinh[-1])
    assert "Can thiệp\nn/N" in chu and "Đối chứng\nn/N" in chu and "n/N (1)" not in chu


def test_hieu_chuan_goi_ten_ket_cuc_khong_in_ma(hinh, tmp_path):
    rng = np.random.default_rng(9)
    p = rng.uniform(0.05, 0.9, 300)
    CD.ve_hieu_chuan((rng.random(300) < p).astype(int), p, tmp_path / "h")
    chu = _chu(hinh[0])
    assert "có kết cục (n = " in chu and "kết cục = 1" not in chu


# ───────────────────────────── hinh_g6: tên, chú thích, hình không cần vẽ ─────────────────────────────
def test_ten_phan_tich_doi_ten_cot_va_bo_ly_do_dai():
    nhan = {"kiem_soat_t6_130": {"nhan": "Đạt dưới 130/80 mmHg"}, "kiem_soat_t6": {"nhan": "Đạt dưới 140/90 mmHg"}}
    s = HG._ten_phan_tich("Định nghĩa thay thế: kiem_soat_t6_130 thay kiem_soat_t6 — Đích huyết áp theo hướng dẫn mới",
                          nhan)
    assert s == "Định nghĩa thay thế: «Đạt dưới 130/80 mmHg» thay «Đạt dưới 140/90 mmHg»", s
    assert HG._ten_phan_tich("Phân tích chính — theo phân bổ ban đầu", nhan) == "Phân tích chính — theo phân bổ ban đầu"


def test_or_tho_bi_bo_khi_cung_phan_tich_da_co_rr():
    def d(bien, mh):
        return {"bien": bien, "muc": "Phân tích chính", "mo_hinh": mh}

    bang = {"OR": [d("A", "Thô"), d("B", "Thô"), d("A", "Hiệu chỉnh (SAP)")], "PR": [d("A", "Hiệu chỉnh (SAP)")]}
    ra = HG._bo_or_tho_thua(bang)
    assert ra["OR"] == [d("B", "Thô"), d("A", "Hiệu chỉnh (SAP)")] and ra["PR"] == bang["PR"]


def test_chu_thich_noi_ro_thuoc_do_va_vai_phan_tich():
    bang = [{"muc": m, "mo_hinh": h} for m, h in (("Phân tích chính", "Thô"), ("Phân tích chính", "Hiệu chỉnh (SAP)"),
                                                  ("Độ nhạy", "Hiệu chỉnh (SAP)"))]
    assert HG._chu_thich_uoc_luong("OR", bang) == (
        "Tỷ số chênh (OR) thô và hiệu chỉnh, khoảng tin cậy 95%: phân tích chính và phân tích độ nhạy")


def test_sinh_hinh_dua_diem_cat_cua_sap_va_ten_nhanh_vao_ham_ve(du_lieu, tmp_path, monkeypatch):  # noqa: F811
    thay: dict = {}
    roc, rung = CD.ve_roc, GP.ve_forest
    monkeypatch.setattr(CD, "ve_roc", lambda *a, **k: thay.setdefault("roc", []).append(k.get("diem_cat")) or roc(
        *a, **k))
    monkeypatch.setattr(GP, "ve_forest", lambda *a, **k: thay.setdefault("rung", []).append(k.get("ten_nhanh")) or rung(
        *a, **k))
    HG.sinh("gia_lap_test", tmp_path, [p for p in PHAN_TICH if p["id"] in ("CD", "GOP")], CHI_MUC, "diagnostic",
            nap=_nap(du_lieu))
    assert 0.5 in thay["roc"] and ("Can thiệp", "Đối chứng") in thay["rung"]


def test_khong_o_nao_thieu_thi_khong_ve_hinh_trong(du_lieu, tmp_path):  # noqa: F811
    du = {**du_lieu, "ca": du_lieu["ca"].assign(tuoi=du_lieu["ca"]["tuoi"].fillna(50))}
    chinh = [p for p in PHAN_TICH if p["id"] == "MT1_chinh"]
    kq = HG.sinh("gia_lap_test", tmp_path, chinh, CHI_MUC, "cross_sectional", nap=_nap(du))
    thieu = [h for h in kq["hinh"] if h["loai"] == "thieu"]
    assert [h["trang_thai"] for h in thieu] == ["KHONG_CAN"] and not list(tmp_path.rglob("g6-du-lieu-thieu*"))
