"""Hình đọc được bằng mắt (25/12/2026).

Nhìn từng hình của 60 bài giả lập ra 14 loại lỗi mà quét chữ không thấy: nhãn trục mất hai đầu trong tệp ảnh, nhãn vạch
dính nhau, chú giải và ô chữ nằm trên đường, hai tiêu đề cột đè nhau, HR của hình phân nhóm ngược chiều hình chính. Tệp
này đo trên hình đã dựng: từng phép sửa của `bieu_do_hinh_hoc`, rồi MỌI loại hình trong danh mục vẽ với nhãn tiếng Việt
dài ở hai phông (máy có và không có Times New Roman).
"""
from __future__ import annotations

import json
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

import bieu_do_ban_do as BBD  # noqa: E402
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
import bieu_do_n_cua_1 as BN1  # noqa: E402
import bieu_do_song_con as SC  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import mo_hinh_ban_do as MBD  # noqa: E402
import mo_hinh_delphi as MDP  # noqa: E402
import mo_hinh_gop_mang_luoi as MNM  # noqa: E402
import mo_hinh_mo_ta_ca as MTC  # noqa: E402
import mo_hinh_mr as MMR  # noqa: E402
import mo_hinh_n_cua_1 as MN1  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

FX = ROOT / "tests" / "fixtures" / "bieu_do"
PHONG = ["", "DejaVu Serif"]  # DejaVu Serif: máy không có Times New Roman (Linux, GitHub)


def _dat_phong(monkeypatch, phong: str) -> None:
    if phong:
        chuan = BC.plt_chuan

        def _thay():
            plt = chuan()
            plt.rcParams.update({"font.family": [phong], "font.serif": [phong]})
            return plt

        monkeypatch.setattr(BC, "plt_chuan", _thay)


@pytest.fixture(params=PHONG)
def plt(request, monkeypatch):
    _dat_phong(monkeypatch, request.param)
    p = BC.plt_chuan()
    yield p
    p.close("all")


@pytest.fixture
def do_hinh(monkeypatch):
    """Đo hình ở đúng bước cửa lưu chung gọi, không ghi ảnh: {tên tệp: (hình, các chỗ còn đè nhau)}."""
    import matplotlib.pyplot as p

    ra: dict = {}

    def _luu(fig, dich, dinh_dang=("png",), so_lieu=None):
        BC._dat_nhan_len_hinh(fig)
        ra[Path(dich).name] = (fig, HH.hoan_thien(fig))
        return []

    monkeypatch.setattr(BC, "luu", _luu)
    monkeypatch.setattr(p, "close", lambda *_a: None)
    yield ra
    monkeypatch.undo()
    p.close("all")


# ══════════════════════════════ 1. Từng phép sửa và phép đo ══════════════════════════════
CHU_DAI = "Tỷ lệ người bệnh đạt kiểm soát huyết áp trong tháng theo sổ khám ngoại trú của bệnh viện (%)"


def test_nhan_truc_dai_hon_truc_thi_ngat_dong_va_khong_mat_chu(plt):
    fig, ax = plt.subplots(figsize=(5.0, 2.6))
    ax.plot([0, 1], [0, 1])
    ax.set_ylabel(CHU_DAI)
    ax.set_xlabel(CHU_DAI + " và " + CHU_DAI)
    assert HH.hoan_thien(fig) == []
    khung = ax.get_window_extent()
    assert "\n" in ax.get_ylabel() and ax.get_ylabel().replace("\n", " ") == CHU_DAI
    assert ax.get_xlabel().replace("\n", " ") == CHU_DAI + " và " + CHU_DAI
    assert ax.yaxis.label.get_window_extent().height <= khung.height + 1
    assert ax.xaxis.label.get_window_extent().width <= khung.width + 1
    assert HH.khung_anh(fig) == "tight"


def test_nhan_truc_ngan_giu_nguyen(plt):
    fig, ax = plt.subplots(figsize=(5.0, 3.6))
    ax.plot([0, 1], [0, 1])
    ax.set_xlabel("Tuổi (năm)")
    HH.hoan_thien(fig)
    assert ax.get_xlabel() == "Tuổi (năm)"


def test_mot_tu_qua_dai_thi_tep_anh_noi_ra_du_chu(plt, tmp_path):
    from PIL import Image

    fig, ax = plt.subplots(figsize=(3.0, 2.0))
    ax.plot([0, 1], [0, 1])
    ax.set_ylabel("chỉ_số_không_có_khoảng_trắng_nào_để_ngắt_dòng_nên_dài_hơn_hẳn_chiều_cao_của_hình")
    dai = ax.yaxis.label.get_window_extent().height / fig.dpi
    assert dai > 2.2
    BC.luu(fig, tmp_path / "h", dinh_dang=("png",))
    with Image.open(tmp_path / "h.png") as anh:
        assert anh.height / BC.DPI >= dai


def test_vach_so_dinh_nhau_thi_bot_vach(plt):
    from matplotlib.ticker import FuncFormatter

    fig, ax = plt.subplots(figsize=(3.2, 2.4))
    ax.plot([0, 14_000_000], [0, 1])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: BC.so_nghin(v) + " đồng"))
    assert HH.hoan_thien(fig) == []
    hop = [t.get_window_extent() for t in HH._nhan_vach(ax.xaxis)]
    assert len(hop) >= 2 and all(b.x0 - a.x1 >= 3 for a, b in zip(hop, hop[1:], strict=False))


@pytest.mark.parametrize("nhan", [
    ["Chưa từng hút thuốc lá", "Đã bỏ thuốc lá trên năm năm", "Đang hút thuốc lá hằng ngày"],
    ["Mức_độ_nhẹ_không_ngắt_được", "Mức_độ_vừa_không_ngắt_được", "Mức_độ_nặng_không_ngắt_được"]])
def test_nhan_nhom_dinh_nhau_thi_ngat_dong_hoac_xoay(plt, nhan):
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    ax.bar(range(3), [1, 2, 3])
    ax.set_xticks(range(3), labels=nhan)
    assert HH.hoan_thien(fig) == []
    chu = [t.get_text().replace("\n", " ") for t in ax.get_xticklabels()]
    assert chu == nhan
    xoay = {t.get_rotation() for t in ax.get_xticklabels()}
    assert xoay == ({0.0} if " " in nhan[0] else {30.0})


@pytest.mark.parametrize("loai", ["o_chu", "chu_giai"])
def test_chu_dat_theo_khung_doi_sang_goc_trong(plt, loai):
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    ax.plot([0, 1], [0, 1], label="Đường quan sát")
    ax.set(xlim=(0, 1), ylim=(0, 1))
    if loai == "o_chu":
        t = HH.o_chu(ax, "Log-rank: p = 0,012", "upper right")
    else:
        ax.legend(loc="upper right", frameon=False)
    assert HH.hoan_thien(fig) == []
    hop, khung = (t if loai == "o_chu" else ax.get_legend()).get_window_extent(), ax.get_window_extent()
    assert hop.x1 < khung.x0 + 0.6 * khung.width and hop.y0 > khung.y0 + 0.4 * khung.height  # góc trên trái còn trống
    assert khung.x0 <= hop.x0 and hop.y1 <= khung.y1


def test_khung_kin_du_lieu_thi_chu_dua_len_tren_khung_va_khong_de_tieu_de(plt):
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    for y in np.linspace(0, 1, 41):
        ax.plot([0, 1], [y, y], color="#777777", lw=0.6, label="Từng người" if y == 0 else None)
    ax.set(xlim=(0, 1), ylim=(0, 1), title="Diễn tiến của từng người")
    t = HH.o_chu(ax, "Log-rank: p = 0,012")
    ax.legend(frameon=False)
    assert HH.hoan_thien(fig) == []
    tren = ax.get_window_extent().y1
    assert t.get_window_extent().y0 >= tren and ax.get_legend().get_window_extent().y0 >= tren
    assert ax.title.get_window_extent().y0 > max(t.get_window_extent().y1, ax.get_legend().get_window_extent().y1) - 2


def test_chu_lot_giua_hai_hang_diem_van_la_de_len_du_lieu(plt):
    """25/12/2026: phép đo từng chỉ tính tâm điểm, nên dời dòng «Chệch tỷ lệ» vào giữa đám điểm mà vẫn báo sạch."""
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    t = ax.text(0.5, 0.5, "Chệch tỷ lệ", transform=ax.transAxes, ha="center", va="center", fontsize=8)
    fig.draw_without_rendering()
    h, x = t.get_window_extent(), np.linspace(0, 1, 60)
    duoi, tren = (ax.transData.inverted().transform((0, y))[1] for y in (h.y0 - 1, h.y1 + 1))
    ax.scatter(np.r_[x, x], np.r_[np.full(60, duoi), np.full(60, tren)], s=70)
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == ["chữ «Chệch tỷ lệ» nằm trên dữ liệu"]


def test_chu_dung_cho_thi_khong_bao_gia(plt):
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    ax.bar([0, 1], [0.6, 0.8], width=0.7)
    ax.set(xlim=(-0.5, 2.6), ylim=(0, 1))
    ax.text(0, 0.3, "60%", ha="center", va="center")  # số của cột nằm trong cột
    ax.axhline(0.5, color="#a23b2a")
    ax.text(2.0, 0.5, "Ngưỡng 50%", va="bottom", ha="center")  # nhãn của đường đứng sát trên đường
    ax.text(2.0, 0.5, "0,50", va="center", ha="left", bbox={"fc": "white", "ec": "none"})  # chữ có nền trắng
    ax.fill_between([1.4, 2.6], 0.7, 0.9, alpha=0.2)
    ax.text(2.0, 0.8, "KTC 95%", ha="center", va="center")  # dải tô nhạt không phải vật cản
    fig.draw_without_rendering()
    assert [x for x in HH.loi_hinh_hoc(fig) if "dữ liệu" in x] == []


def test_net_di_qua_giua_dong_chu_la_loi(plt):
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    ax.axhline(0.5)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.text(0.5, 0.5, "Trung vị", va="center")
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == ["chữ «Trung vị» nằm trên dữ liệu"]


def test_hai_chu_de_nhau_o_hai_khung_khac_nhau_cung_bi_bat(plt):
    fig, (a, b) = plt.subplots(1, 2, figsize=(4.0, 2.0), gridspec_kw={"wspace": 0.0})
    a.axis("off")
    b.axis("off")
    a.text(0.55, 0.5, "Hiệu chỉnh (ca–thuần tập, Prentice)")
    b.text(0.02, 0.5, "Hiệu chỉnh (ca–thuần tập, Barlow)")
    fig.draw_without_rendering()
    loi = HH.loi_hinh_hoc(fig)
    assert len(loi) == 1 and "đè chữ" in loi[0] and "Prentice" in loi[0] and "Barlow" in loi[0]


def test_ghi_diem_tranh_diem_ben_tren_va_gian_deu_giu_khoang_cach(plt):
    fig, ax = plt.subplots(figsize=(4.0, 3.0))
    ax.plot([1, 1], [1.0, 1.13], "o", ms=7)
    ax.set(xlim=(0, 2), ylim=(0, 2))
    t = HH.ghi_diem(ax, 1, 1.0, "12,5", fontsize=8)
    assert t.get_position() != (0, 4)  # phía trên đã có điểm khác
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == []
    assert HH.gian_deu([1.0, 1.5, 9.0], 2.0) == [1.0, 3.0, 9.0]
    assert HH.gian_deu([97.0, 98.0, 99.0], 4.0, 103.0) == [95.0, 99.0, 103.0]


def _mot_khung(plt, chu, x=0.5, y=0.5, rong=4.6, cao=3.4, **kieu):
    """(hình, khung 0–1, chữ căn giữa tại (x, y) theo dữ liệu); nhãn vạch trục tung chỉ ở hai đầu."""
    fig, ax = plt.subplots(figsize=(rong, cao))
    ax.set(xlim=(0, 1), ylim=(0, 1), yticks=[0, 1])
    return fig, ax, ax.text(x, y, chu, **{"ha": "center", "va": "center", **kieu})


def test_net_khuat_sau_cot_dac_khong_tinh_con_net_ve_len_tren_thi_tinh(plt):
    fig, ax, _t = _mot_khung(plt, "45%", zorder=4)
    cot, = ax.bar([0.5], [1.0], width=0.6, zorder=2)
    net = ax.axvline(0.5, zorder=1)
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == []
    net.set_zorder(3)
    assert HH.loi_hinh_hoc(fig) == ["chữ «45%» nằm trên dữ liệu"]
    net.set_zorder(1)
    cot.set_alpha(0.4)  # cột trong suốt không che được nét phía sau
    assert HH.loi_hinh_hoc(fig) == ["chữ «45%» nằm trên dữ liệu"]


def test_chu_nen_trang_chi_bi_che_boi_net_ve_sau_no(plt):
    fig, ax, t = _mot_khung(plt, "0,50", zorder=3, bbox={"fc": "white", "ec": "none"})
    net = ax.axvline(0.5, zorder=2)
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == []
    net.set_zorder(4)
    assert HH.loi_hinh_hoc(fig) == ["chữ «0,50» nằm trên dữ liệu"]
    net.set_zorder(3)  # cùng lớp: đường thêm vào khung sau chữ nên vẽ sau
    assert HH.loi_hinh_hoc(fig) == ["chữ «0,50» nằm trên dữ liệu"]
    t.set_zorder(5)
    assert HH.loi_hinh_hoc(fig) == []


def test_chu_cat_duong_truc_la_loi(plt):
    """25/12/2026: «0,65» của biểu đồ lốc xoáy nằm vắt qua trục tung mà phép đo chỉ nhìn đường của dữ liệu."""
    fig, ax, _t = _mot_khung(plt, "0,65", x=0.0)
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == ["chữ «0,65» nằm trên dữ liệu"]
    ax.spines["left"].set_visible(False)
    assert HH.loi_hinh_hoc(fig) == []


def test_chu_cua_cot_ten_lan_sang_khung_ve_ben_canh_la_loi(plt):
    fig, (a, b) = plt.subplots(1, 2, figsize=(5, 2), gridspec_kw={"wspace": 0})
    a.axis("off")
    b.set(xlim=(0, 1), ylim=(0, 1), yticks=[])
    b.axvline(0.1)
    t = a.text(0.6, 0.5, "Dòng thống kê dài hơn cột tên", transform=a.transAxes)
    fig.draw_without_rendering()
    assert HH.loi_hinh_hoc(fig) == ["chữ «Dòng thống kê dài hơn cột tên» nằm trên dữ liệu"]
    t.set_bbox({"fc": "white", "ec": "none"})  # nền trắng, vẽ sau khung bên cạnh
    assert HH.loi_hinh_hoc(fig) == []


@pytest.mark.parametrize("ho,la_loi", [(1.0, True), (4.0, False)])
def test_hai_chu_cung_dong_sat_nhau_doc_lien_thanh_mot(plt, ho, la_loi):
    """«Hart 1991» và «16» cách nhau một điểm ảnh đọc thành «199116»."""
    fig = plt.figure(figsize=(4, 2))
    a = fig.text(0.1, 0.5, "Hart 1991")
    fig.draw_without_rendering()
    fig.text((a.get_window_extent().x1 + ho) / fig.bbox.width, 0.5, "16")
    fig.draw_without_rendering()
    assert bool(HH.loi_hinh_hoc(fig)) is la_loi


@pytest.mark.parametrize("ho,la_loi", [(0.55, True), (0.85, False)])
def test_hai_chu_viet_doc_canh_nhau_do_theo_chieu_cua_dong(plt, ho, la_loi):
    """Chữ dọc: khoảng trống của dòng nằm ở hai bên, hộp chồng nhau một phần nhỏ bề ngang vẫn đọc được."""
    fig = plt.figure(figsize=(3, 4))
    a = fig.text(0.4, 0.1, "Huyết áp tâm thu", rotation=90)
    fig.draw_without_rendering()
    h = a.get_window_extent()
    fig.text((h.x0 + ho * h.width) / fig.bbox.width, 0.1, "Creatinin huyết thanh", rotation=90)
    fig.draw_without_rendering()
    assert bool(HH.loi_hinh_hoc(fig)) is la_loi


@pytest.mark.parametrize("rong,la_loi", [(2.4, True), (7.0, False)])
def test_nhan_xien_hai_dong_chong_nhau_la_loi(plt, rong, la_loi):
    """Hộp bao của chữ xiên không so được, nên hai nhãn xiên đo theo khoảng cách giữa hai dòng song song."""
    fig, ax = plt.subplots(figsize=(rong, 3.6))
    ax.set_xlim(-0.5, 9.5)
    ax.set_xticks(range(10), labels=[f"Tỷ số albumin/creatinin\nniệu lần {i}" for i in range(10)], rotation=60,
                  ha="right", rotation_mode="anchor", fontsize=7.5)
    fig.draw_without_rendering()
    assert any("đè chữ" in x for x in HH.loi_hinh_hoc(fig)) is la_loi


@pytest.mark.parametrize("so_nhom,goc", [(8, 30), (14, 45), (20, 60), (22, 90)])
def test_nhom_cang_day_nhan_cang_dung(plt, so_nhom, goc):
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    ax.bar(range(so_nhom), range(1, so_nhom + 1))
    ax.set_xticks(range(so_nhom), labels=[f"Mức_độ_không_ngắt_được_{i}" for i in range(so_nhom)])
    loi = HH.hoan_thien(fig)
    assert {t.get_rotation() for t in ax.get_xticklabels()} == {float(goc)}
    assert loi == [] or goc == 90  # quá dày thì dựng đứng vẫn chạm nhau: báo lỗi để đổi cách trình bày


def test_ngat_dong_khong_tach_cum_so_va_khong_mat_chu():
    """Dòng bắt đầu bằng «95%» hoặc «12 tháng» làm người đọc mất «KTC» và «≥» của dòng trên."""
    chu = "Theo dõi ≥ 12 tháng, hiệu số −2,5 (KTC 95% −4,1 đến −0,9), PMID 12345678, p < 0,001, đủ mẫu"
    for rong in range(6, len(chu) + 2):
        for ra in (BC.xuong_dong(chu, rong), HH._dong_can(chu, rong)):
            assert ra.replace("\n", " ") == chu
            assert all(c in ra for c in ("≥ 12", "KTC 95%", "PMID 12345678", "< 0,001")), ra
    assert "\u00a0" in BC.xuong_dong("n\u00a0= 12 người", 8)  # khoảng trắng không ngắt có sẵn thì giữ


def test_nhan_truc_ngat_thanh_cac_dong_gan_bang_nhau():
    chu = "Huyết áp tâm thu trung bình hai lần đo lúc vào nghiên cứu (mmHg)"
    assert BC.xuong_dong(chu, 60).split("\n")[1] == "(mmHg)"
    dong = HH._dong_can(chu, 60).split("\n")
    assert len(dong) == 2 and min(map(len, dong)) > 0.8 * max(map(len, dong)) and " ".join(dong) == chu


def test_vach_o_vi_tri_le_thi_nhan_du_chu_so(plt):
    """25/12/2026: thang màu tương quan có vạch ở 0,75 và 0,25 mà in «0,8» và «0,2»."""
    fig, ax = plt.subplots()
    ax.set_ylim(0, 1)
    BC.dinh_dang_truc(ax, "vi", "y", nd=1)
    for vach, chu in (([0, 0.25, 0.75, 1], ["0,00", "0,25", "0,75", "1,00"]), ([0, 0.5, 1], ["0,0", "0,5", "1,0"])):
        ax.set_yticks(vach)
        fig.draw_without_rendering()
        assert [t.get_text() for t in ax.get_yticklabels()] == chu


def test_ghi_diem_khong_dat_chu_sat_duong_ke(plt):
    """Chữ cách đường kẻ một điểm ảnh in ra thành chữ gạch chân hoặc gạch đầu."""
    def dat(them):
        fig, ax = plt.subplots(figsize=(4.0, 3.0))
        ax.set(xlim=(0, 1), ylim=(0, 1))
        them(ax)
        t = HH.ghi_diem(ax, 0.5, 0.5, "0,82", fontsize=8)
        fig.draw_without_rendering()
        return ax, t

    ax, t = dat(lambda _ax: None)
    assert t.get_position() == (0, 4)
    y = ax.transData.inverted().transform((0, t.get_window_extent().y1 + 1))[1]
    assert dat(lambda ax: ax.axhline(y, lw=0.6))[1].get_position() != (0, 4)


def test_hinh_du_lieu_thieu_nhieu_cot_nhan_dai_khong_chong(do_hinh, monkeypatch, tmp_path):
    """Nhãn xiên ba, bốn dòng của hình dữ liệu thiếu chồng nhau khi cột rộng cố định 0,42 inch."""
    for phong in PHONG:
        with monkeypatch.context() as mp:
            _dat_phong(mp, phong)
            cot = [f"c{i}" for i in range(7)]
            MT.ve_thieu([{c: "" if (i + j) % 5 == 0 else "1" for j, c in enumerate(cot)} for i in range(60)],
                        tmp_path / f"t{len(phong)}", nhan={c: f"{CHU_DAI}, lần đo thứ {j + 1}" for j, c in
                                                          enumerate(cot)})
    assert len(do_hinh) == 2 and [loi for _f, loi in do_hinh.values()] == [[], []]


# ══════════════════════════════ 2. Cửa lưu chung ══════════════════════════════
def _hinh_khong_cuu_duoc(plt):
    fig = plt.figure(figsize=(3, 2))
    fig.text(0.3, 0.5, "Chữ thứ nhất")
    fig.text(0.31, 0.5, "Chữ thứ hai")
    return fig


def test_luu_bao_chu_con_de_nhau_o_tep_so_lieu_va_luong_loi(plt, tmp_path, capsys):
    BC.luu(_hinh_khong_cuu_duoc(plt), tmp_path / "a.png", dinh_dang=("png",), so_lieu={"loai": "x"})
    con = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))["hinh_hoc"]
    ra = capsys.readouterr()
    assert len(con) == 1 and f"{BC.DAU_CHU_DE}: a: {con[0]}" in ra.err and ra.out == ""
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    BC.luu(fig, tmp_path / "b.png", dinh_dang=("png",), so_lieu={"loai": "x"})
    assert "hinh_hoc" not in json.loads((tmp_path / "b.json").read_text(encoding="utf-8"))
    assert BC.DAU_CHU_DE not in capsys.readouterr().err


def test_hinh_khong_kem_so_lieu_van_bao_loi_ma_khong_tao_tep_so_lieu(plt, tmp_path, capsys):
    """G7 che ô nhỏ coi tệp `.json` cạnh ảnh là «đã đo được số trên hình»: tạo tệp chỉ có lỗi chữ sẽ làm hình chưa đo
    được đi thẳng vào bản công bố."""
    BC.luu(_hinh_khong_cuu_duoc(plt), tmp_path / "a.png", dinh_dang=("png",))
    assert BC.DAU_CHU_DE in capsys.readouterr().err
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.png"]


def test_chi_muc_hinh_g6_dem_va_neu_ten_hinh_con_chu_de(plt, tmp_path):
    (tmp_path / "bieu-bang").mkdir()
    BC.luu(_hinh_khong_cuu_duoc(plt), tmp_path / "bieu-bang" / "a.png", dinh_dang=("png",), so_lieu={"loai": "x"})
    con = HG._hinh_hoc_con_loi(tmp_path / "bieu-bang" / "a.png")
    assert len(con) == 1 and HG._hinh_hoc_con_loi(tmp_path / "bieu-bang" / "khong-co.png") == []
    kq = {"dem": {"DA_VE": 2, "LOI": 0}, "hinh": [
        {"id": "PT1", "loai": "x", "tep": "bieu-bang/a.png", "mo_ta": "A", "trang_thai": "DA_VE", "hinh_hoc": con},
        {"id": "PT2", "loai": "x", "tep": "bieu-bang/b.png", "mo_ta": "B", "trang_thai": "DA_VE"}]}
    md = HG.md_bieu_do(kq)
    assert "1 hình còn chữ đè nhau hoặc đè lên dữ liệu" in md and f"- `bieu-bang/a.png`: {con[0]}" in md
    kq["hinh"][0].pop("hinh_hoc")
    assert "chữ đè" not in HG.md_bieu_do(kq)


def test_luot_sinh_hinh_g6_ghi_ten_hinh_con_chu_de(plt, monkeypatch, tmp_path):
    def hai_hinh(_study, _pt, thu_muc, *_a):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        for ten, f in (("hong", _hinh_khong_cuu_duoc(plt)), ("tot", fig)):
            BC.luu(f, thu_muc / f"{ten}.png", dinh_dang=("png",), so_lieu={"loai": "x"})
        return [{"loai": "x", "tep": f"{HG.THU_MUC}/{ten}.png", "mo_ta": ten} for ten in ("hong", "tot")]

    monkeypatch.setattr(HG, "hinh_cua_phan_tich", hai_hinh)
    kq = HG.sinh("x", tmp_path, [{"id": "MT1", "vai": "chinh"}], None, None, nap=lambda *_a: None)
    theo_ten = {h["mo_ta"]: h for h in kq["hinh"] if h.get("mo_ta") in ("hong", "tot")}
    assert len(theo_ten["hong"]["hinh_hoc"]) == 1 and "hinh_hoc" not in theo_ten["tot"]
    assert kq["dem"]["CHU_DE_NHAU"] == 1


# ══════════════════════════════ 3. Mọi loại hình trong danh mục, nhãn tiếng Việt dài ══════════════════════════════
_RNG = np.random.default_rng(20261225)
_Y = np.repeat([1, 0], [90, 160])
_P = np.clip(_RNG.normal(np.where(_Y == 1, 0.58, 0.36), 0.17), 0.02, 0.98)
_X = _RNG.normal(62, 11, 250)
_NHOM2 = np.where(np.arange(250) % 2 == 0, "Dùng thuốc ức chế bơm proton kéo dài: Không",
                  "Dùng thuốc ức chế bơm proton kéo dài: Có")
_T = np.ceil(_RNG.exponential(np.where(np.arange(250) % 2 == 0, 40, 24)) + 1)
_E = (_RNG.random(250) < 0.7).astype(int)
_DONG = [{"nhom": ["Can thiệp phối hợp dược sĩ lâm sàng", "Chăm sóc thường quy tại phòng khám"][i % 2],
          "ha": repr(float(128 + _X[i] / 6)), "ngay": str([0, 30, 90, 180][i % 4]), "dat": str(int(_Y[i])),
          "kieu_gen": str(int(_RNG.integers(0, 3)))} for i in range(250)]
_HANG_MR = [{"snp": f"rs{1000 + i}", "bx": a, "sx": 0.01, "by": b, "sy": 0.05} for i, (a, b) in enumerate(
    zip(_RNG.uniform(0.08, 0.3, 14), _RNG.uniform(0.05, 0.5, 14), strict=True))]
_THUOC = ["Empagliflozin 10 mg", "Dapagliflozin 10 mg", "Canagliflozin 100 mg", "Giả dược"]
_NMA = [{"nc": f"NC{i}", "a": _THUOC[x], "b": _THUOC[y], "te": -0.22 + 0.05 * i, "se": 0.11 + 0.01 * i}
        for i, (x, y) in enumerate([(0, 3), (1, 3), (2, 3), (0, 1), (1, 2), (0, 3), (1, 3), (0, 2)])]


def _mr():
    return MMR.phan_tich(_HANG_MR, "snp", "bx", "sx", "by", "sy", so_lan_bootstrap=100, hat_giong=7)


def _nma():
    return MNM.phan_tich(_NMA, {"nhan_nghien_cuu": "nc", "can_thiep_1": "a", "can_thiep_2": "b", "hieu_ung": "te",
                                "sai_so": "se", "can_thiep_tham_chieu": "Giả dược", "huong_tot": "nho_tot",
                                "thang_hieu_ung": "log", "ten_hieu_ung": "HR"})


def _ban_do():
    hang = [{"loai": 1 + i % 5, "vung": 1 + (i * i) % 4} for i in range(60)]
    nhan = {"1": "Thử nghiệm ngẫu nhiên có đối chứng", "2": "Nghiên cứu thuần tập tiến cứu", "3": "Bệnh–chứng",
            "4": "Cắt ngang mô tả tại cộng đồng", "5": "Nghiên cứu định tính"}
    vung = {"1": "Đồng bằng sông Hồng", "2": "Bắc Trung Bộ và duyên hải miền Trung", "3": "Đông Nam Bộ",
            "4": "Đồng bằng sông Cửu Long"}
    return MBD.phan_tich(hang, "loai", "vung", nhan=nhan, nhan_cheo=vung)


def _delphi():
    muc, hang = 12, []
    for i in range(18):
        r = {}
        for m in range(muc):
            r[f"m{m + 1:02d}_v1"], r[f"m{m + 1:02d}_v2"] = 4 + (i + m) % 6, min(9, 6 + (i * (m + 1)) % 4)
        hang.append(r)
    return MDP.phan_tich(hang, [f"m{m + 1:02d}_v{v}" for m in range(muc) for v in (1, 2)], 2, 0.75, 20)


def _cong_ty_le(ten, muc, mo_hinh, u, lo, hi, p):
    return {"bien": ten, "muc": muc, "mo_hinh": mo_hinh, "uoc_luong": str(u), "duoi": str(lo), "tren": str(hi),
            "p": str(p)}


_BANG_UOC = [r for ten, muc, u in (
    ("Dùng thuốc ức chế bơm proton kéo dài trên tám tuần", "Có", 13.22), ("Tuổi (mỗi 10 năm)", "", 1.18),
    ("Tiền sử xuất huyết tiêu hoá trên có xác nhận nội soi", "Có", 2.4)) for r in (
    _cong_ty_le(ten, muc, "Hiệu chỉnh (ca–thuần tập, Prentice)", u, u / 5, u * 9.9, 0.001),
    _cong_ty_le(ten, muc, "Thô (ca–thuần tập, Prentice)", u * 1.2, u / 4, u * 8, 0.0004))]

#: loại hình trong `ve_bieu_do.HINH` ⇒ lệnh vẽ với nhãn dài kiểu đề tài thật
VE = {
    "so_do_luong": lambda d: BB.ve_so_do_luong(MT.doc_csv(FX / "so_do_luong_mau.csv"), d),
    "so_do_thiet_ke": lambda d: BB.ve_so_do_thiet_ke({
        "don_vi": "ngày", "moc_0": "ngày kê đơn thuốc đầu tiên", "cua_so": [
            {"nhan": "Không dùng thuốc trước đó", "tu": -365, "den": -1},
            {"nhan": "Đo hiệp biến", "tu": -365, "den": 0},
            {"nhan": "Theo dõi đến biến cố hoặc rời hệ thống", "tu": 1, "den": 730}]}, d),
    "forest": lambda d: GP.ve_forest(GP.chuan_bi_gop(GP.doc_csv(FX / "bcg_dat_metadat.csv"), "RR")[0], "RR", d,
                                     ten_nhanh=("Vắc-xin BCG", "Không tiêm")),
    "pheu": lambda d: GP.ve_pheu(GP.chuan_bi_gop(GP.doc_csv(FX / "bcg_dat_metadat.csv"), "RR")[0], "RR", d,
                                 duong_vien=True, co_trim_fill=True),
    "bo_tung_nc": lambda d: GP.ve_bo_tung_nc(GP.chuan_bi_gop(GP.doc_csv(FX / "bcg_dat_metadat.csv"), "RR")[0], "RR", d),
    "dta_forest": lambda d: GP.ve_dta_forest(GP.chuan_bi_dta(GP.doc_csv(FX / "kearon1998_metadat.csv")), d),
    "sroc": lambda d: GP.ve_sroc(GP.chuan_bi_dta(GP.doc_csv(FX / "kearon1998_metadat.csv")), d),
    "deeks": lambda d: GP.ve_deeks(GP.chuan_bi_dta(GP.doc_csv(FX / "kearon1998_metadat.csv")), d),
    "rob": lambda d: BB.ve_rob(MT.doc_csv(FX / "rob2_mau.csv"), d, "RoB 2"),
    "roc": lambda d: CD.ve_roc(_Y, {"Tỷ số albumin/creatinin niệu mẫu ngẫu nhiên (mg/g)": _P,
                                    "Mức lọc cầu thận ước tính theo CKD-EPI 2021": 1 - _P[::-1]}, d, diem_cat=0.5),
    "pr": lambda d: CD.ve_pr(_Y, {"Tỷ số albumin/creatinin niệu mẫu ngẫu nhiên (mg/g)": _P,
                                  "Mức lọc cầu thận ước tính theo CKD-EPI 2021": 1 - _P[::-1]}, d),
    "hieu_chuan": lambda d: CD.ve_hieu_chuan(_Y, _P, d, "Mô hình dự báo nhập viện vì suy tim"),
    "dca": lambda d: CD.ve_dca(_Y, {"Mô hình dự báo nhập viện vì suy tim trong mười hai tháng": _P},
                               np.linspace(0.05, 0.6, 40).tolist(), d),
    "fagan": lambda d: CD.ve_fagan(0.32, 6.4, 0.18, d),
    "phan_bo": lambda d: MT.ve_phan_bo(_DONG, "kieu_gen", d, "nhom", nhan_bien="Số bản sao alen nguy cơ của rs7903146",
                                       nhan_muc={"0": "0 (CC)", "1": "1 (CT)", "2": "2 (TT)"}),
    "km": lambda d: SC.ve_km(_T, _E, _NHOM2, d, don_vi="tháng"),
    "loglog": lambda d: SC.ve_loglog(_T, _E, _NHOM2, d, "tháng"),
    "cif": lambda d: SC.ve_cif(_T, np.where(_E == 1, 1 + np.arange(250) % 3 // 2, 0), _NHOM2, d, {
        1: "Xuất huyết tiêu hoá trên phải nhập viện", 2: "Tử vong do nguyên nhân khác"}, don_vi="tháng"),
    "cot_ktc": lambda d: MT.ve_cot_ktc(_DONG, "dat", d, muc="1", cot_nhom="nhom",
                                       nhan_bien="Đạt kiểm soát huyết áp dưới 140/90 mmHg"),
    "likert": lambda d: MT.ve_likert(
        MT.doc_csv(FX / "khao_sat_likert_tat_dinh.csv"), ["q1", "q2", "q3", "q4"],
        [("1", "Rất không hài lòng"), ("2", "Không hài lòng"), ("3", "Bình thường"), ("4", "Hài lòng"),
         ("5", "Rất hài lòng")], d, nhan_cot={"q1": "Thời gian chờ khám và chờ kết quả xét nghiệm",
                                              "q2": "Thái độ phục vụ của nhân viên y tế tại phòng khám",
                                              "q3": "Cơ sở vật chất, nhà vệ sinh và ghế chờ", "q4": "Chi phí"}),
    "qq": lambda d: MT.ve_qq(_X.tolist(), "Huyết áp tâm thu trung bình hai lần đo lúc vào nghiên cứu (mmHg)", d),
    "tuong_quan": lambda d: MT.ve_tuong_quan(MT.doc_csv(FX / "mtcars_r.csv"), ["mpg", "wt", "hp", "qsec"], d),
    "thieu": lambda d: MT.ve_thieu(
        [{"a": "1" if i % 3 else "", "b": "2", "c": "" if i % 5 == 0 else "1"} for i in range(80)], d,
        nhan={"a": "Tỷ số albumin/creatinin niệu lúc vào", "b": "Tuổi (năm)", "c": "Huyết áp tâm thu tháng 6 (mmHg)"}),
    "theo_thoi_gian": lambda d: MT.ve_theo_thoi_gian(_DONG, "ngay", "ha", d, "nhom", don_vi="mmHg"),
    "forest_uoc_luong": lambda d: HQ.ve_forest_uoc_luong(_BANG_UOC, "HR", d, ten_cot="Phân tích"),
    "nhom_nho": lambda d: HQ.ve_forest_uoc_luong(MT.doc_csv(FX / "bang_nhom_nho_birthwt.csv"), "OR", d, nhom_nho=True),
    "can_bang": lambda d: HQ.ve_can_bang([
        {"bien": b, "smd_truoc": tr, "smd_sau": sa} for b, tr, sa in (
            ("Tiền sử xuất huyết tiêu hoá trên có xác nhận nội soi", 0.42, 0.03), ("Tuổi (năm)", 0.21, 0.05),
            ("Giới: nữ", -0.12, 0.01))], d),
    "spline": lambda d: HQ.ve_spline(
        _X, _Y, d, "Tỷ số albumin/creatinin niệu mẫu ngẫu nhiên (mg/g)", np.column_stack([_P, _T]),
        ten_kem=["Nguy cơ dự báo", "Thời gian theo dõi (tháng)"]),
    "xac_suat_thu_tu": lambda d: HQ.ve_xac_suat_thu_tu(
        [str(int(v)) for v in np.digitize(_X + _RNG.normal(0, 9, 250), [56, 68])], _X, d,
        "Tuổi lúc vào nghiên cứu (năm)", nhan_muc={
            "0": "Không biến chứng", "1": "Biến chứng mạch máu nhỏ", "2": "Biến chứng mạch máu lớn"}),
    "chan_doan_lm": lambda d: HQ.ve_chan_doan_lm(np.column_stack([_X, _P]), _X * 0.4 + _RNG.normal(0, 4, 250), d),
    "scree": lambda d: DL.ve_scree(np.array([[float(v) for v in r.values()] for r in MT.doc_csv(FX / "attitude.csv")]),
                                   list("abcdefg"), d, lap=60),
    "he_so_tai": lambda d: DL.ve_he_so_tai([
        {"cau_hoi": c, "Thái độ phục vụ": a, "Cơ sở vật chất": b, "h2": "0.71"} for c, a, b in (
            ("Nhân viên y tế giải thích rõ ràng về bệnh và cách điều trị", "0.82", "0.11"),
            ("Phòng chờ sạch sẽ, đủ ghế ngồi", "0.14", "0.79"), ("Biển chỉ dẫn dễ hiểu", "0.31", "0.66"))], d),
    "so_do_cfa": lambda d: DL.ve_so_do_cfa(MT.doc_csv(FX / "cfa_hs1939.csv"), d,
                                           tuong_quan=MT.doc_csv(FX / "cfa_hs1939_tuong_quan.csv")),
    "bland_altman": lambda d: DL.ve_bland_altman(
        (120 + _X / 4).tolist(), (119 + _X / 4 + _RNG.normal(0, 3, 250)).tolist(), d,
        "Huyết áp máy đo cổ tay (mmHg)", "Huyết áp máy đo bắp tay (mmHg)", nguong=5.0),
    "ce_plane": lambda d: BB.ve_ce_plane((2e6 + 1.6e6 * _RNG.normal(size=400)).tolist(),
                                         (0.05 + 0.04 * _RNG.normal(size=400)).tolist(), d, 14_000_000.0, "đồng",
                                         ten_e="số năm sống điều chỉnh theo chất lượng"),
    "ceac": lambda d: BB.ve_ceac((2e6 + 1.6e6 * _RNG.normal(size=400)).tolist(),
                                 (0.05 + 0.04 * _RNG.normal(size=400)).tolist(), d, 150_000_000.0, "đồng"),
    "tornado": lambda d: BB.ve_tornado(MT.doc_csv(FX / "tornado_mau.csv"), d, 32_000_000, "ICER (đồng/QALY)"),
    "chu_de": lambda d: BB.ve_chu_de(
        [{"cd": c} for c in ("Rào cản chi phí; Quên uống thuốc", "Quên uống thuốc", "Lo ngại tác dụng phụ kéo dài; Rào "
                             "cản chi phí", "Niềm tin vào thuốc nam và lời khuyên của người thân")], "cd", d),
    "chuoi_thoi_gian": lambda d: BB.ve_chuoi_thoi_gian(
        [3 * i for i in range(1, 25)], [60 + (i > 12) * 8 + i % 5 for i in range(1, 25)], 12, [60.0, 0.05, 8.0, 0.1], d,
        CHU_DAI, "Tháng thứ của chuỗi"),
    "mr_phan_tan": lambda d: BMR.ve_phan_tan(_mr(), d), "mr_forest": lambda d: BMR.ve_forest(_mr(), d),
    "mr_pheu": lambda d: BMR.ve_pheu(_mr(), d), "mr_bo_tung": lambda d: BMR.ve_bo_tung(_mr(), d),
    "ban_do_nhom": lambda d: BBD.ve_nhom(_ban_do(), d), "ban_do_cheo": lambda d: BBD.ve_cheo(_ban_do(), d),
    "n_cua_1_forest": lambda d: BN1.ve_rung(MN1.phan_tich(
        [{"ma": f"BN{i:02d}", "d1": -2 - i, "d2": -6 + i % 3, "d3": -4 + i % 2} for i in range(1, 9)],
        ["d1", "d2", "d3"], "ma"), d,
        nhan_kq="Điểm đau trung bình bảy ngày cuối của chu kỳ"),
    "dong_thoi_gian_ca": lambda d: BMC.ve_dong_thoi_gian(MTC.phan_tich(
        [{"a0": 176, "a1": 152, "a2": 131, "b0": 88, "b1": 210, "b2": 96}], ["a0", "a1", "a2"], [0, 14, 180],
        ["b0", "b1", "b2"]), d, "vi", {"a2": "Huyết áp tâm thu, trung bình 2 lần đo (mmHg)",
                                       "b2": "Creatinin huyết thanh (µmol/L)"}),
    "delphi_phan_tram": lambda d: BDP.ve_phan_tram(_delphi(), d),
    "nma_mang_luoi": lambda d: BNM.ve_mang_luoi(_nma(), d), "nma_forest": lambda d: BNM.ve_rung(_nma(), d),
}


_BANG_DAI = [_cong_ty_le(ten, muc, mh, u, u / 1.6, u * 1.7, 0.02) | {"p_tuong_tac": "0.031"} for ten, muc, u in (
    ("Giới", "Nam", 1.31), ("Giới", "Nữ", 0.92),
    ("Tiền sử xuất huyết tiêu hoá trên có xác nhận nội soi trong mười hai tháng trước khi vào nghiên cứu",
     "Có, đang dùng đồng thời thuốc chống kết tập tiểu cầu và thuốc chống viêm không steroid", 1.12)) for mh in (
    "Hiệu chỉnh theo trọng số nghịch đảo xác suất điều trị, gán đa trị 20 bộ, sai số chuẩn theo cụm phòng khám",
    "Thô, sai số chuẩn theo cụm phòng khám")]

#: ca khó của loại hình đã có: chỗ quen đặt chữ lại đang có đường hoặc chữ khác
VE_KHO = {
    "km_it_bien_co": lambda d: SC.ve_km(  # hai đường nằm sát mép trên tới hết kỳ theo dõi
        np.where(np.arange(250) % 11 == 0, 3 + np.arange(250) % 50, 60.0), (np.arange(250) % 11 == 0).astype(int),
        _NHOM2, d, don_vi="tháng"),
    "ce_plane_nguong_qua_goc": lambda d: BB.ve_ce_plane(
        (2e6 + 1.6e6 * np.sin(np.arange(400))).tolist(), (0.05 + 0.04 * np.cos(1.7 * np.arange(400))).tolist(), d,
        150_000_000.0, "đồng"),
    "uoc_luong_ten_dai": lambda d: HQ.ve_forest_uoc_luong(_BANG_DAI, "OR", d, nhom_nho=True),
}


def _dong_cham_nhau(fig) -> list:
    """Hai dòng liền nhau trong MỘT ô chữ mà mực gần như chạm nhau. Phép đo hộp chữ không thấy lỗi này: cả ô là một hộp.
    25/12/2026: tiêu đề cột đặt giãn dòng 1,05 nên dấu của «số» chạm dấu nặng của «bộ» ở dòng trên."""
    from matplotlib.text import Text
    from matplotlib.textpath import TextPath

    sai, r = [], fig.canvas.get_renderer()
    for t in (t for t in fig.findobj(Text) if "\n" in t.get_text() and t.get_visible() and not t.get_rotation() % 360):
        co, em, muc = t.get_fontsize(), t.get_fontsize() * fig.dpi / 72, []
        for dong, *_giua, o in t._get_layout(r)[1]:
            y = o[1] if isinstance(o, tuple) else o
            e = TextPath((0, 0), dong, size=co, prop=t.get_fontproperties()).get_extents() if dong.strip() else None
            muc.append((dong, y / em + e.y0 / co, y / em + e.y1 / co) if e is not None else None)
        sai += [(a[0], b[0]) for a, b in zip(muc, muc[1:]) if a and b and a[1] - b[2] < 0.05]
    return sai


def test_phep_do_thay_hai_dong_cua_mot_o_chu_cham_nhau(plt):
    fig, ax = plt.subplots()
    t = ax.text(0.5, 0.5, "Hiệu chỉnh 20 bộ\nsai số chuẩn", linespacing=1.0)
    fig.canvas.draw()
    assert _dong_cham_nhau(fig) == [("Hiệu chỉnh 20 bộ", "sai số chuẩn")]
    t.set_linespacing(1.2)
    fig.canvas.draw()
    assert _dong_cham_nhau(fig) == []


def test_moi_loai_hinh_trong_danh_muc_deu_co_mau_do():
    """Thêm loại hình mà không thêm mẫu ở đây thì hình đó chưa ai đo ⇒ đỏ."""
    assert set(VE) == set(VB.HINH)


def _so_tren_vach(chu: str):
    """Số mà một nhãn vạch in ra (dấu phẩy thập phân, dấu chấm tách nghìn); nhãn chữ ⇒ None."""
    chu = chu.replace(BC.TRU, "-").rstrip("%")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", chu):
        return float(chu.replace(".", ""))
    return float(chu.replace(",", ".")) if re.fullmatch(r"-?\d+(,\d+)?", chu) else None


def _vach_in_sai(fig, doi_xung: bool) -> list:
    """Nhãn vạch là số mà khác vị trí của vạch. `doi_xung`: thang hai phía ghi trị tuyệt đối (Likert)."""
    sai = []
    for truc in (tr for ax in fig.axes if ax.axison and ax.get_visible() for tr in (ax.xaxis, ax.yaxis)):
        for v in truc.get_major_ticks():
            in_ra, o = _so_tren_vach(v.label1.get_text()), float(v.get_loc())
            if v.label1 in HH._nhan_vach(truc) and in_ra is not None and abs(
                    in_ra - (abs(o) if doi_xung else o)) > 1e-6 * max(1.0, abs(o)):
                sai.append((o, v.label1.get_text()))
    return sai


@pytest.mark.parametrize("phong", PHONG)
@pytest.mark.parametrize("loai", sorted(VE))
def test_hinh_khong_con_chu_de_nhau_voi_nhan_dai(do_hinh, monkeypatch, tmp_path, loai, phong):
    _dat_phong(monkeypatch, phong)
    VE[loai](tmp_path / loai)
    assert do_hinh and {k: loi for k, (_f, loi) in do_hinh.items() if loi} == {}
    assert {k: s for k, (f, _loi) in do_hinh.items() if (s := _vach_in_sai(f, loai == "likert"))} == {}
    assert {k: s for k, (f, _loi) in do_hinh.items() if (s := _dong_cham_nhau(f))} == {}


@pytest.mark.parametrize("phong", PHONG)
@pytest.mark.parametrize("ten", sorted(VE_KHO))
def test_ca_kho_cung_khong_con_chu_de_nhau(do_hinh, monkeypatch, tmp_path, ten, phong):
    _dat_phong(monkeypatch, phong)
    VE_KHO[ten](tmp_path / ten)
    assert do_hinh and {k: loi for k, (_f, loi) in do_hinh.items() if loi} == {}
    assert {k: s for k, (f, _loi) in do_hinh.items() if (s := _dong_cham_nhau(f))} == {}


# ══════════════════════════════ 4. Hình khung trong đề cương ══════════════════════════════
_BUOC = [("Người bệnh đăng ký khám ngoại trú trong thời gian nghiên cứu\n(n = …)",
          "Không đủ tiêu chuẩn (n = …)\n- Dưới 18 tuổi\n- Không ký phiếu đồng thuận\n- Đã tham gia nghiên cứu khác"),
         ("Người bệnh đủ tiêu chuẩn và đồng ý tham gia\n(n = …)", "Thiếu dữ liệu kết cục chính (n = …)"),
         ("Đưa vào phân tích chính (n = …)", None)]
_TACH = [["Nhóm can thiệp phối hợp dược sĩ lâm sàng (n = …)", "Theo dõi đủ 12 tháng (n = …)"],
         ["Nhóm chăm sóc thường quy (n = …)", "Theo dõi đủ 12 tháng (n = …)"]]
KHUNG = {
    "mang_luoi": {"kieu": "mang_luoi", "nhan": ["Empagliflozin 10 mg", "Dapagliflozin 10 mg", "Canagliflozin 100 mg",
                                                "Giả dược"]},
    "so_do": {"kieu": "so_do", "buoc": _BUOC}, "so_do_tach": {"kieu": "so_do", "buoc": _BUOC, "tach": _TACH},
    "so_do_chu_de": {"kieu": "so_do_chu_de", "goc": "Mô tả trải nghiệm và rào cản tuân thủ điều trị của người bệnh "
                                                    "tăng huyết áp mới được kê insulin tại phòng khám ngoại trú"},
}


@pytest.fixture
def ve_khung(do_hinh, monkeypatch, tmp_path):
    def ve(ten: str, phong: str):
        _dat_phong(monkeypatch, phong)
        monkeypatch.setattr(KBB, "_plt", BC.plt_chuan)
        KBB.ve_hinh(KBB.Khung("hinh", ten, dac_ta=KHUNG[ten]), tmp_path / f"{ten}.png")
        return do_hinh.pop(f"{ten}.png")

    return ve


def _o_chua(ax, t):
    """Ô chữ nhật có tâm trùng tâm của chữ."""
    x, y = t.get_position()
    return next(p for p in ax.patches if hasattr(p, "get_boxstyle") and abs(p.get_x() + p.get_width() / 2 - x) < 1e-6
                and abs(p.get_y() + p.get_height() / 2 - y) < 1e-6)


@pytest.mark.parametrize("ten", sorted(KHUNG))
def test_hinh_khung_de_cuong_chu_nam_gon_trong_o(ve_khung, ten):
    """25/12/2026: ô tính theo số ký tự của phông Times New Roman, máy khác vẽ bằng phông rộng hơn nên chữ tràn viền ở
    46 sơ đồ; tên can thiệp của sơ đồ mạng lưới đè lên vòng tròn ở mọi phông."""
    for phong in PHONG:
        fig, loi = ve_khung(ten, phong)
        assert loi == [] and _dong_cham_nhau(fig) == [], phong
        if ten == "mang_luoi":
            continue
        ax = fig.axes[0]
        for t in (t for t in ax.texts if t.get_text()):
            o, h = _o_chua(ax, t).get_window_extent(), t.get_window_extent()
            assert o.x0 - 1 <= h.x0 and h.x1 <= o.x1 + 1 and h.height <= 1.15 * o.height, (phong, t.get_text())


def test_chu_vua_o_thi_giu_co_chu(ve_khung):
    """Thu cỡ chữ chỉ khi chữ rộng hơn ô: ảnh đã có trong đề cương vẽ lại không đổi."""
    fig, _loi = ve_khung("so_do", PHONG[0])
    co = {t.get_fontsize() for t in fig.axes[0].texts if t.get_text()}
    from matplotlib import font_manager
    if any(f.name == "Times New Roman" for f in font_manager.fontManager.ttflist):
        assert co == {8.0}
    fig, _loi = ve_khung("so_do", PHONG[1])
    assert min(t.get_fontsize() for t in fig.axes[0].texts if t.get_text()) < 8.0
    ax = BC.plt_chuan().figure(figsize=(7, 5)).add_subplot()  # vẫn phông thay thế: chữ ngắn vừa ô thì không đổi cỡ
    ax.axis((0, 1, 0, 1))
    KBB._hop(ax, 0.5, 0.5, "Phân tích")
    assert ax.texts[0].get_fontsize() == 8.0
