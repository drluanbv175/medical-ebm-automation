"""Hình tổng hợp ước lượng G6 và Tóm tắt bài hỗn hợp (24/12/2026, đọc và soi hình bài vừa dựng).

Lỗi thật: (1) tỷ số chênh của tác hại nằm trên trục ghi «PR hiệu chỉnh»; hệ số β thành một dòng trống; (2) khoảng tin
cậy 0,21–26,7 bị cắt ở mép trục mà không có dấu hiệu; (3) «So sánh thô hai nhóm» mang nhãn «PR hiệu chỉnh»; (4) Tóm tắt
kể kết quả phỏng vấn trước mục Results; (5) bản nộp còn câu «tác giả chưa đọc toàn văn bài này» mà không ai nhắc."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))
import ban_nop_g7 as BN  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402


def _muc(ma: str, vai: str, mo_ta: str, khoa: str = "poisson_pr", **x) -> dict:
    return {"id": ma, "vai": vai, "mo_ta": mo_ta, "uoc_luong": {khoa: x}}


PR = _muc("A", "chinh", "Chính", PR_adj=1.39, CI_95=[1.10, 1.75])
OR = _muc("B", "phu", "Tác hại theo nhóm", "da_bien", OR_adj=1.76, CI_95=[0.65, 4.81])
BETA = _muc("C", "phu", "Huyết áp tâm thu", "da_bien", beta=-9.27, CI_95=[-13.7, -4.8])
NHOM_NHO = _muc("D", "nhom_con", "Nhóm nhỏ tiền định: nam", PR_adj=1.49, CI_95=[1.13, 1.97])


@pytest.fixture
def bat(monkeypatch):
    """Bắt đặc tả và số liệu đưa vào khung vẽ."""
    ra: dict = {}
    monkeypatch.setattr(KBB, "ve_hinh", lambda kh, dich, du_lieu=None: ra.update(kh.dac_ta, **(du_lieu or {})))
    return ra


def test_nhieu_loai_ty_so_thi_moi_dong_neu_thuoc_do(bat, tmp_path):
    assert CS6.ve_forest_g6({"phan_tich": [PR, OR]}, tmp_path)
    assert bat["nhan"] == ["Phân tích chính [PR hiệu chỉnh]", "Phân tích phụ: Tác hại theo nhóm [OR hiệu chỉnh]"]
    assert bat["truc_x"] == "Tỷ số (KTC 95%)"


def test_cung_mot_loai_ty_so_thi_truc_mang_ten(bat, tmp_path):
    assert CS6.ve_forest_g6({"phan_tich": [PR, NHOM_NHO]}, tmp_path)
    assert bat["truc_x"] == "PR hiệu chỉnh (KTC 95%)" and bat["nhan"][0] == "Phân tích chính"


def test_he_so_beta_khong_len_truc_ty_so(bat, tmp_path):
    assert CS6.ve_forest_g6({"phan_tich": [PR, BETA, NHOM_NHO]}, tmp_path)
    assert bat["uoc_luong"] == [1.39, 1.49]
    assert CS6.ve_forest_g6({"phan_tich": [PR, BETA]}, tmp_path) is None  # còn một tỷ số thì không vẽ


def test_ten_vai_khong_lap(bat, tmp_path):
    CS6.ve_forest_g6({"phan_tich": [PR, NHOM_NHO]}, tmp_path)
    assert bat["nhan"][1] == "Nhóm nhỏ tiền định: nam"


# ─────────────────────────── nhãn thô hay hiệu chỉnh ───────────────────────────
def _tom(nhom_bien: dict) -> dict:
    return {"dac_ta_phan_tich": {"group": "nhom"}, "poisson_pr": {
        "nhom_bien": nhom_bien, "results": [{"variable": "nhom", "PR_adj": 1.387, "CI_95": [1.1, 1.749], "p": 0.006}]}}


@pytest.mark.parametrize("nhom_bien,nhan", [({"nhom": ["nhom"]}, "PR thô"),
                                            ({"nhom": ["nhom"], "tuoi": ["tuoi"]}, "PR hiệu chỉnh"),
                                            ({}, "PR hiệu chỉnh")])
def test_mo_hinh_chi_co_bien_nhom_goi_la_tho(nhom_bien, nhan):
    u = CS6._tom_tat_uoc_luong(_tom(nhom_bien), {"group": "nhom"})
    assert CS6.dinh_dang_uoc_luong(u).startswith(f"{nhan} 1,39 (KTC 95% 1,10–1,75)")


def test_beta_tho():
    assert CS6.ty_so_g6({"da_bien": {"beta": -9.2, "CI_95": [-13, -5], "chi_bien_nhom": True}})[0] == "β thô"
    assert CS6.ty_so_g6({"da_bien": {"beta": -9.2, "CI_95": [-13, -5]}})[0] == "β hiệu chỉnh"


# ─────────────────────────── phạm vi trục và mũi tên ───────────────────────────
def test_pham_vi_mac_dinh_giu_nguyen():
    assert KBB._pham_vi_forest_log({}) == (0.2, 5, [0.25, 0.5, 1, 2, 4])
    assert KBB._pham_vi_forest_log({"uoc_luong": [1.4], "duoi": [0.9], "tren": [4.9]})[:2] == (0.2, 5)


def test_pham_vi_noi_ra_khi_khoang_dai():
    assert KBB._pham_vi_forest_log({"uoc_luong": [2.4], "duoi": [0.21], "tren": [26.7]})[:2] == (0.1, 10)


def test_diem_uoc_luong_luon_nam_trong_truc():
    for v in (0.02, 0.15, 7.0, 40.0, 900.0):
        trai, phai, _ = KBB._pham_vi_forest_log({"uoc_luong": [v], "duoi": [v / 3], "tren": [v * 3]})
        assert trai < v < phai, v


def _ve(tmp_path, monkeypatch, duoi, tren):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib.figure import Figure

    dau: list = []
    luu = Figure.savefig
    monkeypatch.setattr(Figure, "savefig", lambda fig, *a, **k: (dau.extend(
        ln.get_marker() for ax in fig.axes for ln in ax.lines), luu(fig, *a, **k))[1])
    kh = KBB.Khung("bieu_do", "", dac_ta={"kieu": "forest", "nhan": ["a", "b"], "ref": 1.0, "truc_x": "OR",
                                          "log": True})
    KBB.ve_hinh(kh, tmp_path / "h.png", du_lieu={"uoc_luong": [1.2, 2.4], "duoi": duoi, "tren": tren})
    return dau


def test_khoang_vuot_mep_co_mui_ten(tmp_path, monkeypatch):
    dau = _ve(tmp_path, monkeypatch, [0.9, 0.05], [1.5, 26.7])
    assert dau.count(">") == 1 and dau.count("<") == 1


def test_khoang_trong_truc_khong_co_mui_ten(tmp_path, monkeypatch):
    dau = _ve(tmp_path, monkeypatch, [0.9, 0.3], [1.5, 4.5])
    assert ">" not in dau and "<" not in dau


# ─────────────────────────── bài hỗn hợp, bản nộp ───────────────────────────
def test_tom_tat_dinh_tinh_dung_sau_results():
    ma = (GOC / "tools" / "run_g7_auto.py").read_text(encoding="utf-8").splitlines()
    dong = [i for i, d in enumerate(ma) if d.strip().startswith('*(_kt.get("tom_tat") or [])')]
    results = [i for i, d in enumerate(ma) if d.strip().startswith('"**Results:** [CẦN KẾT QUẢ THẬT')]
    ket_luan = [i for i, d in enumerate(ma) if d.strip().startswith('"**Conclusions:** [CẦN KẾT QUẢ THẬT')]
    assert len(dong) == 1 and any(r < dong[0] < k for r in results for k in ket_luan if 0 < k - r < 12)


def test_ban_nop_nhac_nguon_chua_doc(capsys):
    van = ("Bobrow 2016 báo OR 1,42; tác giả chưa đọc toàn văn bài này. Kết quả khác.\n\n"
           "Người đọc toàn văn là hai tác giả. Nguồn hai: chưa được đọc toàn văn.\n")
    assert BN.nguon_chua_doc(van) == ["tác giả chưa đọc toàn văn bài này", "Nguồn hai: chưa được đọc toàn văn"]
    assert BN.nguon_chua_doc("Hai tác giả đọc toàn văn mọi bài.") == []
    BN.bao_ket_qua({"tep": Path("x.docx"), "tltk_khong_dan": [], "so_mat": [],
                    "nguon_chua_doc": BN.nguon_chua_doc(van)})
    assert capsys.readouterr().out.count("Đọc toàn văn nguồn này") == 2
