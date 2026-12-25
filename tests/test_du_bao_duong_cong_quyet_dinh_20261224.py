# -*- coding: utf-8 -*-
"""Mô hình dự báo: đường cong quyết định theo dải ngưỡng của SAP và kiểm quan hệ tuyến tính bằng spline (24/12/2026).

SAP mẫu hứa «lợi ích ròng bằng đường cong quyết định» và «dạng tuyến tính kiểm bằng spline». G6 chỉ vẽ lợi ích ròng biểu
kiến trên dải ngưỡng máy tự chọn SAU khi có dữ liệu (1% tới phân vị 95 của nguy cơ), không hiệu chỉnh lạc quan, bản thảo
không có số nào, và không phép kiểm spline nào chạy; không cổng nào hỏi. Phương pháp: Vickers & Elkin 2006 (PMID
17099194); hiệu chỉnh quá khớp cho đường cong quyết định, Vickers 2008 (PMID 19036144). Dữ liệu mô phỏng, không mạng."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
np = pytest.importorskip("numpy")
pytest.importorskip("statsmodels")

import chay_sap_g6 as CS6  # noqa: E402
import dinh_nghia_thay_the as DNTT  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402

NGUONG = [0.1, 0.2, 0.3, 0.4]


def _hang(n=400, seed=3, cong=0.0) -> list:
    """Kết cục logistic theo x0, x1; `cong` ≠ 0 ⇒ x0 có số hạng bình phương (quan hệ không thẳng)."""
    rng = np.random.default_rng(seed)
    x0, x1 = rng.normal(0, 1, n), rng.normal(0, 1, n)
    y = rng.binomial(1, 1 / (1 + np.exp(-(-1 + 0.6 * x0 - 0.4 * x1 + cong * (x0**2 - 1)))))
    return [{"y": int(a), "x0": float(b), "x1": float(c), "it": float(b > 0)} for a, b, c in zip(y, x0, x1)]


# ── bộ máy ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_loi_ich_rong_dung_dinh_nghia_va_khong_doi_so_cu():
    hang = _hang()
    cu, moi = P.du_bao(hang, "y", ["x0", "x1"], 40), P.du_bao(hang, "y", ["x0", "x1"], 40, nguong=NGUONG)
    for k in ("he_so", "c_statistic", "brier", "epv"):
        assert cu[k] == moi[k]
    for k in ("c_hieu_chinh", "do_doc_hieu_chinh", "citl_hieu_chinh", "mcse"):
        assert cu["bootstrap"][k] == moi["bootstrap"][k]  # thêm lợi ích ròng không rút thêm số ngẫu nhiên nào
    assert "duong_cong_quyet_dinh" not in cu and "loi_ich_rong_hieu_chinh" not in cu["bootstrap"]
    dc, y = moi["duong_cong_quyet_dinh"], np.array([h["y"] for h in hang])
    b = [h["beta"] for h in moi["he_so"]]
    p = np.array([1 / (1 + np.exp(-(b[0] + b[1] * h["x0"] + b[2] * h["x1"]))) for h in hang])
    for t, nb, tc, sd in zip(dc["nguong"], dc["mo_hinh"], dc["can_thiep_tat_ca"], dc["so_duong_tinh"]):
        duong = p >= t
        assert sd == int(duong.sum())
        assert nb == pytest.approx((duong & (y == 1)).mean() - (duong & (y == 0)).mean() * t / (1 - t), abs=1e-9)
        assert tc == pytest.approx(y.mean() - (1 - y.mean()) * t / (1 - t), abs=1e-12)


def test_loi_ich_rong_hieu_chinh_thap_hon_khi_mo_hinh_qua_khop():
    rng = np.random.default_rng(7)
    X = rng.normal(0, 1, (150, 12))
    y = rng.binomial(1, 1 / (1 + np.exp(-(-0.8 + 0.7 * X[:, 0]))))
    hang = [{"y": int(a), **{f"x{i}": float(v) for i, v in enumerate(h)}} for a, h in zip(y, X)]
    kq = P.du_bao(hang, "y", [f"x{i}" for i in range(12)], 80, nguong=NGUONG)
    bk, hc = kq["duong_cong_quyet_dinh"]["mo_hinh"], kq["bootstrap"]["loi_ich_rong_hieu_chinh"]
    assert all(h < b for b, h in zip(bk, hc)) and all(m > 0 for m in kq["bootstrap"]["loi_ich_rong_mcse"])


def test_co_so_spline_thang_o_hai_duoi_va_theo_chuan_hoa_hmisc():
    nut = [0.0, 1.0, 2.0, 4.0]
    x = np.array([-3.0, -1.0, 0.0, 5.0, 6.0, 7.0])
    c = P.co_so_spline(x, nut)
    assert c.shape == (6, 2) and np.allclose(c[:3], 0)  # dưới nút đầu: không có phần cong
    assert np.allclose(c[5] - c[4], c[4] - c[3])  # trên nút cuối: thẳng
    # x = 2: ((2−0)³ − 0 + 0)/(4−0)² = 0,5 ; ((2−1)³)/16 = 0,0625 (Hmisc::rcspline.eval, norm = 2)
    assert np.allclose(P.co_so_spline([2.0], nut), [[0.5, 0.0625]])


def test_kiem_phi_tuyen_bat_quan_he_cong_va_de_yen_quan_he_thang():
    cong = P.du_bao(_hang(cong=0.7), "y", ["x0", "x1"], phi_tuyen=["x0", "x1"])["phi_tuyen"]
    tung = {h["bien"]: h for h in cong["tung_yeu_to"]}
    assert tung["x0"]["p"] < 0.001 < 0.05 < tung["x1"]["p"] and cong["chung"]["p"] < 0.001
    assert tung["x0"]["df"] == 2 and cong["chung"]["df"] == 4
    thang = P.du_bao(_hang(), "y", ["x0", "x1"], phi_tuyen=["x0"])["phi_tuyen"]
    assert thang["chung"] == {k: thang["tung_yeu_to"][0][k] for k in ("chi2", "df", "p")} and thang["chung"]["p"] > 0.05


def test_yeu_to_it_gia_tri_ghi_ly_do_va_bien_la_bi_tu_choi():
    pt = P.du_bao(_hang(), "y", ["x0", "it"], phi_tuyen=["it"])["phi_tuyen"]
    assert pt["tung_yeu_to"][0]["ly_do"] and "chi2" not in pt["tung_yeu_to"][0] and not pt.get("chung")
    with pytest.raises(P.TuChoi, match="kiem_phi_tuyen"):
        P.du_bao(_hang(), "y", ["x0"], phi_tuyen=["x1"])


def test_doi_chieu_python_r_gom_loi_ich_rong_va_spline():
    kq = P.du_bao(_hang(), "y", ["x0", "x1"], 40, nguong=NGUONG, phi_tuyen=["x0"])
    so = P.cac_so_doi_chieu("du_bao", kq)
    assert {"loi_ich_rong_1", "loi_ich_rong_4", "can_thiep_tat_ca_2", "phi_tuyen_chi2_x0",
            "phi_tuyen_chi2_chung"} <= set(so)
    r = {f"{k}_hieu_chinh": kq["bootstrap"][f"{k}_hieu_chinh"] for k in ("c", "do_doc", "citl")}
    r |= {f"mcse_{k}": kq["bootstrap"]["mcse"][k] for k in ("c", "do_doc", "citl")}
    r |= {"B_hop_le": 40.0, "rms_B_hop_le": 40.0, "rms_c_hieu_chinh": r["c_hieu_chinh"],
          "rms_do_doc_hieu_chinh": r["do_doc_hieu_chinh"]}
    hc, mc = kq["bootstrap"]["loi_ich_rong_hieu_chinh"], kq["bootstrap"]["loi_ich_rong_mcse"]
    r |= {f"loi_ich_rong_hieu_chinh_{i}": v for i, v in enumerate(hc, 1)}
    r |= {f"mcse_loi_ich_rong_{i}": v for i, v in enumerate(mc, 1)}
    assert P.so_khop_bootstrap(kq["bootstrap"], r)["trang_thai"] == "KHOP"
    lech = P.so_khop_bootstrap(kq["bootstrap"], {**r, "loi_ich_rong_hieu_chinh_2": hc[1] + 0.05})
    assert lech["trang_thai"] == "LECH" and any("loi_ich_rong" in x for x in lech["lech"])


# ── SAP: đọc lời hứa ─────────────────────────────────────────────────────────────────────────────────────────────────
def _hd(muc4: str = "", muc5: str = "", muc9: str = "") -> dict:
    return {"noi_dung": {"muc": {str(so): {"dong": [x for x in v.split("|") if x]}
                                 for so, v in ((4, muc4), (5, muc5), (9, muc9))}}}


DCA4 = "Hồi quy logistic; lợi ích ròng bằng đường cong quyết định (DCA)"


@pytest.mark.parametrize("cau, mong", [
    ("Dải ngưỡng quyết định (DCA): 5–20%, bước 5%", [0.05, 0.1, 0.15, 0.2]),
    ("Dải ngưỡng quyết định (DCA): từ 10% đến 40%, bước 10%", NGUONG),
    ("Ngưỡng của đường cong quyết định 0,1–0,4, bước 0,1", NGUONG),
    ("Dải ngưỡng quyết định (DCA): 5–40%", None),  # không nêu bước
    ("Dải ngưỡng quyết định (DCA): 40–5%, bước 5%", None),
    ("Dải ngưỡng quyết định (DCA): [CẦN CHỐT — ví dụ «5–40%, bước 5%»]", None),
])
def test_doc_dai_nguong_cua_sap(cau, mong):
    kq = HD.hua_du_bao(_hd(f"{DCA4}|{cau}"))
    assert kq["dca"] is True and kq["nguong"] == mong


def test_o_cho_khong_phai_loi_hua():
    kq = HD.hua_du_bao(_hd("Hồi quy logistic|[CẦN — có làm đường cong quyết định không]", "[CẦN — kiểm bằng spline]"))
    assert kq == {"dca": False, "spline": False, "nguong": None, "phan_nhom": False}


def test_chu_dai_nguong():
    assert HD.chu_dai_nguong(NGUONG) == "từ 10% đến 40%, bước 10%"
    assert HD.chu_dai_nguong([0.025, 0.05, 0.075]) == "từ 2,5% đến 7,5%, bước 2,5%"
    assert HD.chu_dai_nguong([0.05, 0.1, 0.2]) == "5%, 10%, 20%" and HD.chu_dai_nguong(None) == ""


def test_g4_in_o_dai_nguong_cho_mo_hinh_du_bao():
    assert "Dải ngưỡng quyết định (DCA)" in G4.DONG_DAI_NGUONG and "[CẦN CHỐT" in G4.DONG_DAI_NGUONG
    assert HD.hua_du_bao(_hd(G4.DONG_DAI_NGUONG))["nguong"] is None  # ví dụ trong ô chờ không bị đọc thành dải đã chốt


# ── đặc tả ↔ SAP ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _pt(vai="chinh", pid="MT1", **ts) -> dict:
    return {"id": pid, "vai": vai,
            "tham_so": {"loai_dac_thu": "du_bao", "outcome": "y", "covariates": ["x0", "x1"], **ts}}


SAP = _hd(f"{DCA4}|Dải ngưỡng quyết định (DCA): 10–40%, bước 10%", "Dạng tuyến tính kiểm bằng spline",
          "Bootstrap 500 lần")


def test_dac_ta_dung_loi_hua_thi_im():
    ds = [_pt(nguong_quyet_dinh=NGUONG, kiem_phi_tuyen=["x0"]),
          _pt("do_nhay", "DN", bootstrap=500, nguong_quyet_dinh=NGUONG), _pt("nhom_con", "NC")]
    assert CS6.kiem_du_bao_sap(ds, SAP) == []


def test_sap_hua_ma_dac_ta_thieu_thi_loi():
    loi = CS6.kiem_du_bao_sap([_pt(), _pt("do_nhay", "DN", bootstrap=500)], SAP)
    assert any(x.startswith("MT1: SAP hứa đường cong quyết định") for x in loi)
    assert any(x.startswith("DN:") and "hiệu chỉnh cả lợi ích ròng" in x for x in loi)
    assert any("kiem_phi_tuyen" in x for x in loi) and len(loi) == 3


def test_dai_nguong_khac_sap_hoac_sap_khong_neu_dai_thi_loi():
    ts = {"nguong_quyet_dinh": [0.05, 0.1], "kiem_phi_tuyen": ["x0"]}
    loi = CS6.kiem_du_bao_sap([_pt(**ts)], SAP)
    assert len(loi) == 1 and "khác dải SAP viết (0.1, 0.2, 0.3, 0.4)" in loi[0]
    khong_dai = _hd(DCA4, "kiểm bằng spline")
    loi = CS6.kiem_du_bao_sap([_pt(**ts)], khong_dai)
    assert len(loi) == 1 and "không nêu dải ngưỡng" in loi[0]


def test_dac_ta_them_phan_tich_sap_khong_hua_thi_loi():
    loi = CS6.kiem_du_bao_sap([_pt(nguong_quyet_dinh=NGUONG, kiem_phi_tuyen=["x0"])], _hd("Hồi quy logistic"))
    assert len(loi) == 2 and all("không định trước" in x for x in loi)
    assert CS6.kiem_du_bao_sap([_pt()], _hd("Hồi quy logistic")) == []
    assert CS6.kiem_du_bao_sap([{"id": "A", "vai": "chinh", "tham_so": {"outcome": "y"}}], SAP) == []


@pytest.mark.parametrize("v, sai", [(NGUONG, False), ([0.1], True), ([0.2, 0.1], True), ([0.1, 0.1], True),
                                    ([0, 0.5], True),
                                    ([0.5, 1], True), ("0.1", True), ([True, 0.5], True)])
def test_kieu_cua_nguong_quyet_dinh(v, sai):
    kieu = CS6.THAM_SO["nguong_quyet_dinh"][1]
    assert bool(CS6._kiem_gia_tri("nguong_quyet_dinh", kieu, v)) is sai


def test_kiem_phi_tuyen_chi_nhan_yeu_to_lien_tuc_trong_mo_hinh():
    loi = CS6._kiem_tham_so_di_cung({"covariates": ["x0", "it"], "hiep_bien_phan_loai": ["it"],
                                     "kiem_phi_tuyen": ["x0", "it", "la"]})
    assert any("kiem_phi_tuyen" in x and "it, la" in x for x in loi)


def test_dinh_nghia_thay_the_keo_theo_danh_sach_kiem_spline():
    d = {"bien": "x0_can2", "thay": "x0", "kieu": sorted(DNTT.LIEN_TUC)[0], "vai_thay": "hiep_bien",
         "dinh_nghia": "căn bậc hai của x0", "khai_niem": "x0"}
    ts = _pt(kiem_phi_tuyen=["x0", "x1"], nguong_quyet_dinh=NGUONG)["tham_so"]
    moi = DNTT.phan_tich_g6([d], ts)[0]["tham_so"]
    assert moi["covariates"] == ["x0_can2", "x1"] and moi["kiem_phi_tuyen"] == ["x0_can2", "x1"]
    hai_muc = DNTT.phan_tich_g6([{**d, "kieu": "nhi_phan"}], ts)[0]["tham_so"]
    assert hai_muc["kiem_phi_tuyen"] == ["x1"]


# ── giả định, hình ───────────────────────────────────────────────────────────────────────────────────────────────────
def _kiem(pt):
    return [k for k in GD._dac_thu("du_bao", {"epv": 40.0, "phi_tuyen": pt}, {}) if k["kiem"] == "tuyen_tinh_logit"]


def test_gia_dinh_tuyen_tinh_voi_logit():
    tung = [{"bien": "bnp", "chi2": 11.8, "df": 2, "p": 0.0027}, {"bien": "tuoi", "chi2": 1.0, "df": 2, "p": 0.6}]
    bac = _kiem({"tung_yeu_to": tung, "chung": {"chi2": 13.0, "df": 4, "p": 0.011}})[0]
    assert bac["ket_qua"] == "vi_pham" and "bnp" in bac["ghi_chu"] and "tuoi" not in bac["ghi_chu"]
    assert _kiem({"tung_yeu_to": tung[1:], "chung": {"chi2": 1.0, "df": 2, "p": 0.6}})[0]["ket_qua"] == "dat"
    assert _kiem({"tung_yeu_to": [{"bien": "it", "ly_do": "ít giá trị"}]})[0]["ket_qua"] == "chua_do"
    assert _kiem(None) == []


def _ve(tmp_path, hang, **ts):
    import pandas as pd

    df = pd.DataFrame(hang)
    pt = {"id": "MT1", "vai": "chinh", "tham_so": _pt(**ts)["tham_so"]}
    thu_muc = tmp_path / HG.THU_MUC
    thu_muc.mkdir(exist_ok=True)
    return HG.hinh_cua_phan_tich("gia_lap", pt, thu_muc, lambda _s, _c, _l: df.copy()), thu_muc


def test_hinh_theo_dai_nguong_sap_va_co_diem_sau_hieu_chinh(tmp_path):
    pytest.importorskip("matplotlib")
    hang = _hang()
    ra, _ = _ve(tmp_path, hang)
    assert "dca" not in {h["loai"] for h in ra}  # SAP không định trước ⇒ không vẽ
    kq = P.du_bao(hang, "y", ["x0", "x1"], 40, nguong=NGUONG)
    (tmp_path / "G6_DN_analysis_summary.json").write_text(json.dumps({"dac_thu": kq}), encoding="utf-8",
                                                       newline="\n")
    ra, thu_muc = _ve(tmp_path, hang, nguong_quyet_dinh=NGUONG)
    h = next(h for h in ra if h["loai"] == "dca")
    so = json.loads((tmp_path / h["tep"]).with_suffix(".json").read_text(encoding="utf-8"))
    assert min(so["nguong"]) == 0.1 and max(so["nguong"]) == 0.4 and set(NGUONG) <= set(so["nguong"])
    assert so["sau_hieu_chinh"]["loi_ich_rong"] == pytest.approx(kq["bootstrap"]["loi_ich_rong_hieu_chinh"])
    assert "sau hiệu chỉnh lạc quan" in h["mo_ta"]
    ra, _ = _ve(tmp_path, _hang(seed=9), nguong_quyet_dinh=NGUONG)  # mô hình khác ⇒ không mượn điểm của mô hình cũ
    assert "sau hiệu chỉnh" not in next(h for h in ra if h["loai"] == "dca")["mo_ta"]


# ── bản thảo ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _kq(mo_hinh=(0.2, 0.1, -0.01), p=0.4) -> dict:
    return {"duong_cong_quyet_dinh": {"nguong": [0.1, 0.2, 0.3], "so_duong_tinh": [90, 40, 9], "mo_hinh": list(mo_hinh),
                                      "can_thiep_tat_ca": [0.15, 0.05, -0.1]},
            "phi_tuyen": {"tung_yeu_to": [{"bien": "tuoi", "chi2": 1.5, "df": 2, "p": p}],
                          "chung": {"chi2": 1.5, "df": 2, "p": p}}}


def test_ban_thao_in_bang_loi_ich_rong_va_cau_kiem_tuyen_tinh():
    van = "\n".join(G7.hien_so_g6(G7._khoi_du_bao_them_g6(_kq())))
    assert "| 10% | 90 | 0,200 | 0,150 |" in van and "ở các ngưỡng 10%, 20%; ở 30% thì không" in van
    assert "chưa hiệu chỉnh lạc quan" in van and "χ² = 1,50 (df = 2), p = 0,4" in van and "bị bác bỏ" not in van
    bac = "\n".join(G7._khoi_du_bao_them_g6(_kq(p=0.01)))
    assert "Giả định tuyến tính bị bác bỏ ở `tuoi`" in bac and "không đổi dạng yếu tố" in bac
    assert G7._khoi_du_bao_them_g6({"n": 5}) == []


def test_cau_so_hai_cach_khong_can_mo_hinh():
    moi = G7.hien_so_g6(G7._cau_dca_g6([0.1, 0.2], [0.2, 0.1], [0.1, 0.0], "Sau hiệu chỉnh lạc quan, "))
    assert "ở mọi ngưỡng của dải định trước" in moi and "thì không" not in moi
    khong = G7._cau_dca_g6([0.1, 0.2], [0.05, -0.02], [0.1, -0.1], "Trong mẫu, ")
    assert "không có ngưỡng nào của dải định trước" in khong


def test_bang_hieu_chinh_lac_quan_co_loi_ich_rong():
    bt = {"B_hop_le": 40, "bieu_kien": {"c": 0.7, "do_doc": 1.0, "citl": 0.0}, "c_hieu_chinh": 0.68,
          "lac_quan_tb": {"c": 0.02, "do_doc": 0.05, "citl": 0.0}, "do_doc_hieu_chinh": 0.95, "citl_hieu_chinh": 0.0,
          "loi_ich_rong_hieu_chinh": [0.19, 0.04, -0.02]}
    van = "\n".join(G7.hien_so_g6(G7._bang_lac_quan_g6(bt, _kq())))
    assert "| 20% | 0,100 | 0,040 | 0,050 |" in van and "ở các ngưỡng 10%; ở 20%, 30% thì không" in van
    assert "Ngưỡng xác suất" not in "\n".join(G7._bang_lac_quan_g6(bt))  # lượt không có dải ngưỡng: bảng như trước


def test_do_nhay_bootstrap_van_la_trung_phan_tich_chinh():
    """Lượt bootstrap không mang phép kiểm spline vẫn là «trùng phân tích chính» ⇒ không in lại bảng OR."""
    chinh = {"loai_dac_thu": "du_bao", "n_total": 9, "dac_thu": {"he_so": [1], **_kq()}}
    dn = {"loai_dac_thu": "du_bao", "n_total": 9, "dac_thu": {"he_so": [1], "bootstrap": {"B": 5}, "ghi_chu": "g"}}
    assert G7._trung_phan_tich_chinh_g6(dn, chinh) is True
    assert G7._trung_phan_tich_chinh_g6({**dn, "dac_thu": {"he_so": [2]}}, chinh) is False


def test_nguong_in_phan_tram_tron_va_qua_tu_kiem_so():
    assert G7.hien_so_g6(f"{G7._nguong_g6(0.1)} · {G7._nguong_g6(0.075)}") == "10% · 7,5%"
    assert G7._so_trong_van_ban(G7._nguong_g6(0.35)) == ["0.35"]
