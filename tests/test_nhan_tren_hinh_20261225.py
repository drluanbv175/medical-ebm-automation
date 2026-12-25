"""Chữ trên hình dùng nhãn của biến, không dùng tên cột (25/12/2026). Đọc hình của 60 bài giả lập: khoảng 45 hình in
«thang_thu», «diem_xu_huong», «loang_xuong», «ha_tt» trên trục và trong chú thích, vì hàm vẽ lấy thẳng tên cột."""
from __future__ import annotations

import copy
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
        assert BC.thay_ten_cot("ha_tt-t6 và ha_tt") == "Huyết áp tháng 6 và huyết áp"


def test_nhan_dat_giua_cau_thi_ha_chu_dau():
    """25/12/2026 (đọc 125 chú thích hình của 59 bài): «Phân bố Số liều thuốc hạ áp bỏ lỡ…»."""
    with BC.dung_nhan_bien({"ha_tt": "Huyết áp tâm thu", "hba1c_vao": "HbA1c lúc vào (%)"}):
        assert BC.thay_ten_cot("Phân bố ha_tt theo nhóm") == "Phân bố huyết áp tâm thu theo nhóm"
        assert BC.thay_ten_cot("Trung bình (ha_tt)") == "Trung bình (huyết áp tâm thu)"
        assert BC.thay_ten_cot("Phân bố hba1c_vao") == "Phân bố HbA1c lúc vào (%)"  # chữ viết tắt giữ nguyên
        for dau in ("", "1. ", "Nhóm nam — ", "Nhóm nam\n"):  # đầu dòng, sau dấu chấm, sau gạch ngang: giữ chữ hoa
            assert BC.thay_ten_cot(f"{dau}ha_tt") == f"{dau}Huyết áp tâm thu"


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


# ───────────────────────────── chú thích gọi tên biến giữa câu ─────────────────────────────
TU_DIEN_CT = {
    "ket_cuc": {"nhan": "Kết cục khi kết thúc theo dõi (BIẾN CỐ — mã nguy cơ cạnh tranh)",
                "ma": {"0": "Kiểm duyệt", "1": "Gãy xương mới", "2": "Tử vong trước khi gãy xương"}},
    "thoi_gian": {"nhan": "Thời gian theo dõi (tháng)", "ma": {}},
    "nhom": {"nhan": "Dùng thuốc kéo dài", "ma": {"0": "Không", "1": "Có"}},
    "solieu": {"nhan": "Số liều thuốc bỏ lỡ", "ma": {}}, "giaidoan": {"nhan": "Giai đoạn tuyển", "ma": {}},
    "dapung": {"nhan": "Đáp ứng huyết áp ở tháng 6", "ma": {}}, "khoi": {"nhan": "Khỏi bệnh ở tuần 8", "ma": {}},
    "may_a": {"nhan": "Huyết áp máy cổ tay (mmHg)", "ma": {}},
    "may_b": {"nhan": "Huyết áp máy bắp tay (mmHg)", "ma": {}},
}


def _chu_thich(monkeypatch, tmp_path, ts, df, nhan=None, ngon_ngu="vi", bo=()):
    """Chú thích của các hình một phân tích, không vẽ hình: `bo` là (mô-đun, hàm vẽ) được thay bằng hàm rỗng. Từ điển
    trả bản sao mỗi lần gọi như bộ đọc tệp thật: `_nhan_de_tai` ghi thêm biến phái sinh vào từ điển nhận được."""
    monkeypatch.setattr(HG, "_nhan_tu_dien", lambda d, study: copy.deepcopy(nhan or TU_DIEN_CT))
    da_goi = []
    for mo_dun, ham in bo:
        monkeypatch.setattr(mo_dun, ham, lambda *a, **k: da_goi.append((a, k)))
    ra = HG.hinh_cua_phan_tich(DE_TAI, {"id": "MT1", "vai": "chinh", "tham_so": ts}, tmp_path / "bieu-bang",
                               lambda _s, cot, _l: df[cot].copy(), ngon_ngu)
    return [h["mo_ta"] for h in ra], da_goi


def _dem(n=40):
    import pandas as pd

    return pd.DataFrame({"nhom": [i % 2 for i in range(n)], "solieu": [i % 5 for i in range(n)],
                         "thoi_gian": [1 + i % 30 for i in range(n)], "ket_cuc": [i // 2 % 3 for i in range(n)],
                         "giaidoan": [1 + (i >= 15) for i in range(n)], "dapung": [i % 2 for i in range(n)],
                         "khoi": [i % 2 for i in range(n)], "may_a": [120 + i % 11 for i in range(n)],
                         "may_b": [121 + i % 9 for i in range(n)]})


def test_chu_thich_nguy_co_canh_tranh_goi_ten_hai_loai_bien_co(tmp_path, monkeypatch):
    """«của Kết cục khi kết thúc theo dõi (biến cố — mã nguy cơ cạnh tranh) theo nhóm»: đó là nhãn của cột mã."""
    import bieu_do_song_con as SC

    ts = {"loai_dac_thu": "canh_tranh", "thoi_gian": "thoi_gian", "su_kien": "ket_cuc", "nhom": "nhom"}
    (ct,), goi = _chu_thich(monkeypatch, tmp_path, ts, _dem(), bo=[(SC, "ve_cif")])
    assert ct.startswith("Tỷ lệ mắc tích luỹ Aalen–Johansen của gãy xương mới và tử vong trước khi gãy xương theo nhóm")
    assert "mã nguy cơ" not in ct and goi[0][1]["nhan_su_kien"][1] == "Gãy xương mới"
    khong_ma = {**TU_DIEN_CT, "ket_cuc": {"nhan": "Kết cục", "ma": {}}}
    (ct,), _ = _chu_thich(monkeypatch, tmp_path, ts, _dem(), khong_ma, bo=[(SC, "ve_cif")])
    assert "của biến cố quan tâm và biến cố cạnh tranh theo nhóm" in ct


def test_chu_thich_dem_bien_co_va_mot_nhanh_dung_nhan_ha_chu_dau(tmp_path, monkeypatch):
    """Tên cột một từ («solieu», «dapung») cũng ra nhãn: chú thích lấy thẳng nhãn, không chờ bước đổi tên cột."""
    import bieu_do_mo_ta as MT

    bo = [(MT, "ve_phan_bo"), (MT, "ve_cot_ktc")]
    (ct,), _ = _chu_thich(monkeypatch, tmp_path, {"loai_dac_thu": "nhi_thuc_am", "outcome": "solieu", "nhom": "nhom"},
                          _dem(), bo=bo)
    assert ct.startswith("Phân bố số liều thuốc bỏ lỡ của mỗi người theo nhóm (n = 40;")
    mot = {"loai_dac_thu": "mot_nhanh", "giai_doan": "giaidoan", "p0": 0.3}
    (ct,), _ = _chu_thich(monkeypatch, tmp_path, {**mot, "outcome": "dapung"}, _dem(), bo=bo)
    assert ct.startswith("Tỷ lệ đáp ứng huyết áp ở tháng 6 theo giai đoạn tuyển (n = 40)")  # không lặp «đáp ứng»
    (ct,), _ = _chu_thich(monkeypatch, tmp_path, {**mot, "outcome": "khoi"}, _dem(), bo=bo)
    assert ct.startswith("Tỷ lệ đáp ứng (khỏi bệnh ở tuần 8) theo giai đoạn tuyển (n = 40)")


def test_chu_thich_bland_altman_va_mang_luoi_ha_chu_dau(tmp_path, monkeypatch):
    import bieu_do_do_luong as BL
    import bieu_do_gop_mang_luoi as BNM
    import mo_hinh_gop_mang_luoi as MNM

    ts = {"loai_dac_thu": "dong_thuan", "phuong_phap_a": "may_a", "phuong_phap_b": "may_b"}
    (ct,), _ = _chu_thich(monkeypatch, tmp_path, ts, _dem(), bo=[(BL, "ve_bland_altman")])
    assert ct.startswith("Bland–Altman: huyết áp máy cổ tay (mmHg) − huyết áp máy bắp tay (mmHg) theo trung bình")
    monkeypatch.setattr(MNM, "phan_tich", lambda *a: {"n_can_thiep": 3, "n_thiet_ke": 2, "n_nghien_cuu": 4,
                                                     "tham_chieu": "Giả dược"})
    cot = {k: k for k in MNM.COT}
    df = __import__("pandas").DataFrame([dict.fromkeys(MNM.COT, 1)])
    ct, _ = _chu_thich(monkeypatch, tmp_path, {"loai_dac_thu": "gop_mang_luoi", **cot}, df,
                       bo=[(BNM, "ve_mang_luoi"), (BNM, "ve_rung")])
    assert ct[1].startswith("So với giả dược (hiệu ứng ngẫu nhiên")


def test_chu_tren_hinh_bland_altman_mang_luoi_va_hoi_quy_ha_chu_dau_giua_cau(tmp_path, hinh_da_luu):
    import bieu_do_do_luong as BL
    import bieu_do_gop_mang_luoi as BNM
    import bieu_do_hoi_quy as HQ
    import numpy as np

    a, b = [120.0 + i % 11 for i in range(40)], [121.0 + i % 9 for i in range(40)]
    BL.ve_bland_altman(a, b, tmp_path / "ba", "Huyết áp máy cổ tay (mmHg)", "Huyết áp máy bắp tay (mmHg)")
    x_ba, y_ba = (t.replace("\n", " ") for t in hinh_da_luu[-1]["truc"][:2])
    assert x_ba == "Trung bình huyết áp máy cổ tay và huyết áp máy bắp tay (mmHg)"  # đơn vị chung ghi một lần
    assert y_ba == "Huyết áp máy cổ tay − huyết áp máy bắp tay (mmHg)"
    BNM.ve_rung({"tham_chieu": "Giả dược", "p_score": {"A": 0.9, "B": 0.4, "Giả dược": 0.1}, "thang": "log",
                 "ngau_nhien": [{"can_thiep": c, "doi_chung": "Giả dược", "te": -0.2, "ci_95": [-0.4, 0.0]}
                                for c in "AB"]}, tmp_path / "nma")
    assert "so với giả dược (mô hình hiệu ứng ngẫu nhiên" in hinh_da_luu[-1]["truc"][0].replace("\n", " ")
    rng = np.random.default_rng(20261225)
    x, kem = rng.normal(60, 9, 240), np.column_stack([rng.normal(24, 3, 240), rng.integers(0, 2, 240)])
    y = (rng.random(240) < 1 / (1 + np.exp(-(x - 60) / 9))).astype(int)
    HQ.ve_spline(x, y, tmp_path / "s", "Tuổi (năm)", kem, ten_kem=["Chỉ số khối cơ thể", "Giới"])
    assert "hiệu chỉnh: chỉ số khối cơ thể, giới" in _tat_ca(hinh_da_luu[-1])
    muc = [str(int(v)) for v in np.digitize(x + rng.normal(0, 9, 240), [55, 65])]
    HQ.ve_xac_suat_thu_tu(muc, x, tmp_path / "t", "Tuổi (năm)", kem, None, ["Chỉ số khối cơ thể", "Giới"])
    tieu_de = hinh_da_luu[-1]["truc"][2].replace("\n", " ")
    assert "mỗi đơn vị tuổi (năm) =" in tieu_de and "cố định chỉ số khối cơ thể =" in tieu_de and ", giới =" in tieu_de


def test_nhom_la_bien_phai_sinh_thi_hinh_ghi_nhan_cua_ma(tmp_path, monkeypatch):
    """Nhóm là biến phái sinh (`_bien-phai-sinh.csv`): từ điển không có nhãn mã của nó, hình từng ghi «vao_sau: 1»."""
    import bien_phai_sinh as BPS
    import bieu_do_mo_ta as MT

    (tmp_path / BPS.TEP_DAC_TA).write_text(
        "ten_bien,nhan,kieu,cong_thuc,nhan_gia_tri,don_vi,muc_tieu,vai_tro,nguon_quy_tac,lap_k,nguoi_duyet,ngay_duyet\n"
        'vao_sau,Đợt vào nghiên cứu,nhi_phan,"NEU(TUOI > 50, 1, 0)","0, Đợt đầu | 1, Đợt sau",,,,,,,\n',
        encoding="utf-8", newline="\n")
    df = _dem().rename(columns={"nhom": "vao_sau"})
    _ct, goi = _chu_thich(monkeypatch, tmp_path, {"loai_dac_thu": "nhi_thuc_am", "outcome": "solieu",
                                                  "nhom": "vao_sau"}, df, bo=[(MT, "ve_phan_bo")])
    assert {r["nhom"] for r in goi[0][0][0]} == {"Đợt vào nghiên cứu: Đợt đầu", "Đợt vào nghiên cứu: Đợt sau"}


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
