"""Chữ trên hình dùng nhãn của biến, không dùng tên cột (25/12/2026). Đọc hình của 60 bài giả lập: khoảng 45 hình in
«thang_thu», «diem_xu_huong», «loang_xuong», «ha_tt» trên trục và trong chú thích, vì hàm vẽ lấy thẳng tên cột."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import bieu_do_chung as BC  # noqa: E402
import hinh_g6 as HG  # noqa: E402

DE_TAI = "ZZNHAN"
TU_DIEN = {
    "ty_le_kiem_soat": {"nhan": "Tỷ lệ người bệnh đạt kiểm soát huyết áp trong tháng (%)", "ma": {}},
    "thang_thu": {"nhan": "Tháng thứ của chuỗi", "ma": {}},
    "sau_can_thiep": {"nhan": "Sau can thiệp", "ma": {"0": "Trước", "1": "Sau"}},
    "tuoi": {"nhan": "Tuổi (năm)", "ma": {}}, "loang_xuong": {"nhan": "Chẩn đoán loãng xương", "ma": {}},
    "bac": {"nhan": "Bậc bệnh", "ma": {"1": "Nhẹ", "2": "Nặng"}},
    "ha_truoc": {"nhan": "Huyết áp tâm thu lúc vào (mmHg)", "ma": {}},
    "ha_sau": {"nhan": "Huyết áp tâm thu tháng 6 (mmHg)", "ma": {}},
    "ha_t0": {"nhan": "Huyết áp tâm thu lúc vào — tháng 0 (mmHg)", "ma": {}},
    "ha_t3": {"nhan": "Huyết áp tâm thu tháng 3 (mmHg)", "ma": {}},
    "nhom": {"nhan": "Nhóm phân bổ", "ma": {"0": "Chứng", "1": "Can thiệp"}},
}


@pytest.fixture
def hinh_da_luu(monkeypatch):
    """Giữ lại hình ngay trước khi ghi để đọc chữ trên hình (tệp PNG không đọc được chữ)."""
    chu: list = []
    goc = plt.Figure.savefig

    def _giu(self, *a, **k):
        if str(a[0]).endswith(".png"):
            chu.append({
                "truc": [t for ax in self.axes for t in (ax.get_xlabel(), ax.get_ylabel(), ax.get_title())],
                "vach": [t.get_text() for ax in self.axes for t in (*ax.get_xticklabels(), *ax.get_yticklabels())],
                "chu_giai": [t.get_text() for ax in self.axes if ax.get_legend() for t in ax.get_legend().get_texts()],
                "chu": [t.get_text() for ax in self.axes for t in ax.texts]})
        return goc(self, *a, **k)

    monkeypatch.setattr(plt.Figure, "savefig", _giu)
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda d, study: TU_DIEN)
    monkeypatch.setattr(HG, "_nhan_tu_dien", lambda d, study: TU_DIEN)
    return chu


def _tat_ca(x: dict) -> str:
    return " | ".join(t.replace("\n", " ") for v in x.values() for t in v)


# ───────────────────────────── luật thay tên ─────────────────────────────
def test_ten_co_gach_duoi_thay_moi_cho_ten_mot_tu_chi_thay_khi_dung_rieng():
    with BC.dung_nhan_bien({"ha_tt": "Huyết áp tâm thu", "tuoi": "Tuổi (năm)", "thang": "Thời điểm đo"}):
        assert BC.thay_ten_cot("Nhóm nam — ha_tt theo thời điểm đo") == "Nhóm nam — Huyết áp tâm thu theo thời điểm đo"
        assert BC.thay_ten_cot("tuoi") == "Tuổi (năm)"
        assert BC.thay_ten_cot("tuoi (n = 5)") == "Tuổi (năm) (n = 5)"
        assert BC.thay_ten_cot("Phân bố «tuoi» theo nhóm") == "Phân bố «Tuổi (năm)» theo nhóm"
        # chữ thường trùng tên cột, và tên dài hơn chứa tên cột: giữ nguyên
        assert BC.thay_ten_cot("theo thang điểm") == "theo thang điểm"
        assert BC.thay_ten_cot("thang điểm đau") == "thang điểm đau"
        assert BC.thay_ten_cot("ha_tt_khac") == "ha_tt_khac"
    assert BC.thay_ten_cot("ha_tt") == "ha_tt"  # ngoài khối: không còn nhãn của đề tài trước


def test_ten_dai_hon_duoc_thay_truoc():
    with BC.dung_nhan_bien({"ha_tt": "Huyết áp", "ha_tt-t6": "Huyết áp tháng 6"}):
        assert BC.thay_ten_cot("ha_tt-t6 và ha_tt") == "Huyết áp tháng 6 và Huyết áp"


def test_thanh_sai_so_cua_nhom_khong_hoac_mot_tram_phan_tram():
    """Cận trùng điểm ước lượng, lệch do làm tròn thì vẽ được; điểm nằm ngoài khoảng tin cậy thật thì báo lỗi."""
    assert BC.do_dai_ktc([100.0, 0.0], [88.6, 1e-15], [100.0 - 1e-13, 11.4]) == [[pytest.approx(11.4), 0.0],
                                                                                 [0.0, pytest.approx(11.4)]]
    with pytest.raises(BC.LoiBieuDo, match="ngoài khoảng tin cậy"):
        BC.do_dai_ktc([1.0], [1.2], [1.5])


def test_chu_thich_hinh_cung_thay_ten_cot(tmp_path, monkeypatch):
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda d, study: TU_DIEN)
    monkeypatch.setattr(HG, "_ve_phan_tich", lambda *a: [{"tep": "a", "loai": "x", "mo_ta": "loang_xuong theo «tuoi»"},
                                                         {"tep": "b", "loai": "y"}])
    ra = HG.hinh_cua_phan_tich(DE_TAI, {"tham_so": {}}, tmp_path / "bieu-bang", lambda *a: None)
    assert ra[0]["mo_ta"] == "Chẩn đoán loãng xương theo «Tuổi (năm)»" and ra[1] == {"tep": "b", "loai": "y"}


def test_luu_thay_o_truc_vach_chu_giai_va_chu_trong_hinh(tmp_path, hinh_da_luu):
    fig, ax = plt.subplots()
    ax.barh([0, 1], [1, 2], label="loang_xuong")
    ax.set_yticks([0, 1], labels=["tuoi", "loang_xuong"])
    ax.set_xlabel("ty_le_kiem_soat")
    ax.set_title("bac = 1")
    ax.text(0.5, 0.5, "thang_thu")
    ax.legend()
    with BC.dung_nhan_bien({k: v["nhan"] for k, v in TU_DIEN.items()}):
        BC.luu(fig, tmp_path / "a", ("png",), so_lieu={"bien": "tuoi"})
    x = hinh_da_luu[0]
    assert x["vach"][-2:] == ["Tuổi (năm)", "Chẩn đoán loãng xương"] and x["chu_giai"] == ["Chẩn đoán loãng xương"]
    assert x["truc"][0].replace("\n", " ") == TU_DIEN["ty_le_kiem_soat"]["nhan"] and x["truc"][2] == "Bậc bệnh = 1"
    assert x["chu"] == ["Tháng thứ của chuỗi"]
    assert '"tuoi"' in (tmp_path / "a.json").read_text(encoding="utf-8")  # số liệu kèm hình giữ tên cột cho máy đọc


def test_khong_co_nhan_thi_hinh_giu_nguyen_tung_chu(tmp_path, hinh_da_luu):
    fig, ax = plt.subplots()
    ax.plot([1, 2], [3, 4])
    ax.set_xlabel("ten_cot_la")
    BC.luu(fig, tmp_path / "b", ("png",))
    assert hinh_da_luu[0]["truc"][0] == "ten_cot_la"


# ───────────────────────────── hình của một phân tích ─────────────────────────────
def _chuoi():
    import pandas as pd

    n = 24
    return pd.DataFrame({"thang_thu": range(1, n + 1), "sau_can_thiep": [int(i > 12) for i in range(1, n + 1)],
                         "ty_le_kiem_soat": [40 + (i % 5) + (15 if i > 12 else 0) for i in range(1, n + 1)]})


def test_hinh_chuoi_thoi_gian_ghi_nhan_cua_bien(tmp_path, hinh_da_luu):
    pt = {"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "chuoi_thoi_gian", "thoi_diem": "thang_thu",
                                                   "outcome": "ty_le_kiem_soat", "sau_can_thiep": "sau_can_thiep"}}
    HG.hinh_cua_phan_tich(DE_TAI, pt, tmp_path / "bieu-bang", lambda _s, cot, _l: _chuoi()[cot].copy())
    van = _tat_ca(hinh_da_luu[0])
    assert "Tháng thứ của chuỗi" in van and "đạt kiểm soát huyết áp" in van and "_" not in van


def _do_lap():
    import pandas as pd

    return pd.DataFrame([{"ma": i, "nhom": i % 2, "ha_t0": 150 + i % 7, "ha_t3": 145 - (i % 2) * 5 + i % 5}
                         for i in range(40)])


def test_hinh_do_lap_goi_ten_dai_luong_va_don_vi_thoi_gian(tmp_path, hinh_da_luu):
    ts = {"loai_dac_thu": "do_lap", "ma_nguoi": "ma", "nhom": "nhom", "outcome": "ha", "thoi_diem": "thang",
          "cot_lan_do": ["ha_t0", "ha_t3"], "moc_lan_do": [0, 3]}
    ra = HG.hinh_cua_phan_tich(DE_TAI, {"id": "MT1", "vai": "chinh", "tham_so": ts}, tmp_path / "bieu-bang",
                               lambda _s, cot, _l: _do_lap()[cot].copy())
    x = hinh_da_luu[0]
    assert x["truc"][0] == "Thời điểm đo (tháng)"
    assert x["truc"][1].replace("\n", " ").startswith("Huyết áp tâm thu (mmHg)")
    assert ra[0]["mo_ta"].startswith("ha theo") is False and "Huyết áp tâm thu (mmHg)" in ra[0]["mo_ta"]


@pytest.mark.parametrize("kieu", ["lien_tuc", "nhi_phan"])
def test_hinh_truoc_sau_goi_ten_dai_luong_khong_lap_chu_trung_binh(tmp_path, hinh_da_luu, kieu):
    import pandas as pd

    df = pd.DataFrame({"ha_truoc": [150 + i % 9 for i in range(30)], "ha_sau": [140 + i % 8 for i in range(30)]})
    if kieu == "nhi_phan":
        df = (df > 144).astype(int)
    pt = {"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "truoc_sau", "truoc": "ha_truoc", "sau": "ha_sau",
                                                   "kieu_ket_cuc": kieu}}
    ra = HG.hinh_cua_phan_tich(DE_TAI, pt, tmp_path / "bieu-bang", lambda _s, cot, _l: df[cot].copy())
    truc = hinh_da_luu[0]["truc"][1].replace("\n", " ")
    if kieu == "lien_tuc":
        assert truc.startswith("Huyết áp tâm thu (mmHg)") and truc.lower().count("trung bình") == 1
    assert ra[0]["mo_ta"].startswith("Huyết áp tâm thu (mmHg) ở hai lần đo")


def test_ten_chung_cua_cac_lan_do():
    assert HG.ten_chung_lan_do(["Huyết áp lúc vào (mmHg)", "Huyết áp tháng 6 (mmHg)"]) == "Huyết áp (mmHg)"
    assert HG.ten_chung_lan_do(["Huyết áp tại tháng 3 (mmHg)", "Huyết áp tại tháng 6 (mmHg)"]) == "Huyết áp (mmHg)"
    # đơn vị khác nhau thì không ghi đơn vị của một bên; không có phần chung thì để nơi gọi chọn tên
    assert HG.ten_chung_lan_do(["Đường huyết lúc vào (mmol/L)", "Đường huyết tháng 3 (mg/dL)"]) == "Đường huyết"
    assert HG.ten_chung_lan_do(["Cân nặng (kg)", "Huyết áp (mmHg)"]) == "" == HG.ten_chung_lan_do([])


def test_bien_gia_va_dai_luong_tu_tinh_co_nhan(monkeypatch):
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda d, study: TU_DIEN)
    ra = HG.nhan_tren_hinh(DE_TAI, Path("."), {"hiep_bien_phan_loai": ["bac"]})
    assert ra["bac_2"] == "Bậc bệnh: Nặng" and ra["tuoi"] == "Tuổi (năm)"
    for cot in ("diem_xu_huong", "ngay_bien_co_tu_phoi_nhiem", "smr_khu_vuc"):
        assert "_" not in ra[cot] and HG.nhan_tren_hinh(DE_TAI, Path("."), {}, "en")[cot].isascii()
