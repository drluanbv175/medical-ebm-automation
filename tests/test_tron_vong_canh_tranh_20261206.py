# -*- coding: utf-8 -*-
"""Kịch bản trọn vòng NGUY CƠ CẠNH TRANH `thuan_tap_canh_tranh` (id test `cohort_canh_tranh`) — 06/12/2026, phần B M2
đánh giá cổng G6 (phương án b bác sĩ duyệt 05/12/2026: «Mỗi họ là một PR: hàm phân tích + họ trong HO_SAP/_HO_SCRIPT +
kịch bản giả lập trọn vòng + kiểm chéo R»).

Vì sao có tệp này: kịch bản thuần tập PPI–gãy xương có tử vong là biến cố CẠNH TRANH (mã 0/1/2), phân tích chính Fine–
Gray. Các chỗ nối mới phải khớp nhau, nếu không G6 phân tích một mô hình khác SAP (Cox coi tử vong là kiểm duyệt — đúng
sai lệch 1 − Kaplan–Meier mà SAP định tránh, Austin 2016, PMID 26858290):
(1) bộ tính G3 Latouche 2004 (PMID 15490425) — kiểm ĐỘC LẬP bằng nghịch đảo hàm lực + hằng số tính tay;
(2) hợp đồng SAP: «Fine–Gray» viết gạch nối en/em vẫn nhận họ canh_tranh; trọng số nghịch đảo xác suất KIỂM DUYỆT
    (IPCW — cơ chế của Fine–Gray) không bị nhận nhầm là IPTW (điểm xu hướng) ⇒ không báo «ngoài phạm vi» giả;
(3) biến thể competing_risks: SAP §4 quần thể ca đủ, §6 complete case + tên giả định (G4-AUTO-05), danh mục hình CIF;
(4) G6: thời gian + mã sự kiện theo ma trận (ap_canh_tranh), không đoán theo tên; `covariates: []` hợp lệ cho SHR thô;
(5) G7: khối kết quả đọc loại canh_tranh, chép số NGUYÊN VĂN (bộ tự kiểm), STROBE 14c thời gian theo dõi;
(6) hình: SHR thô/hiệu chỉnh trên trục riêng, CIF Aalen–Johansen cùng quần thể G6;
(7) K8 đề cương: «(SHR = 1)» của giả thuyết H0 là ký hiệu thống kê, không phải mã biến;
(8) bộ sinh dữ liệu: đúng mô hình hazard dưới phân phối tỷ lệ của Fine & Gray 1999 (F₁(τ | 0) ≈ cif0).
Dữ liệu GIẢ LẬP — không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from statistics import NormalDist
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bien_the_thiet_ke as BT  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import co_mau_bien_the as CMB  # noqa: E402
import gia_lap_bien_the_kho as BTK  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hinh_g6 as HG6  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KDC  # noqa: E402
import mo_hinh_canh_tranh as MCT  # noqa: E402
import run_g6_auto as RG6  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import ve_bieu_do as VBD  # noqa: E402

_N = NormalDist()
KB = BTK.kich_ban_kho()["thuan_tap_canh_tranh"]
G1BT = KB["pi"]["G1"]["bien_the_thiet_ke"]


def _meta(ma_chuoi: str = "cohort", bt: dict | None = None) -> dict:
    return {"gate_params": {"G1": {"design": ma_chuoi, "bien_the_thiet_ke": G1BT if bt is None else bt}}}


# ───────────────────────────────────────────── (1) cỡ mẫu Latouche 2004 ─────────────────────────────────────────────
def test_co_mau_latouche_hang_so_tinh_tay():
    """SHR 1,33 · ψ 0,07 · p 0,5 · α 0,05 · lực 80%: (1,959964 + 0,841621)² / (ln²1,33 · 0,07 · 0,25) tính tay."""
    z = 1.959963984540054 + 0.8416212335729143
    thuc = z * z / (math.log(1.33) ** 2 * 0.07 * 0.25)
    kq = CMB.co_mau_canh_tranh(1.33, 0.07, 0.5)
    assert kq["n"] == math.ceil(thuc) and abs(kq["n_thuc"] - thuc) < 1e-9
    assert kq["bien_co"] == math.ceil(kq["n"] * 0.07)


# (1,5 · 0,1 · 0,3) và (1,25 · 0,12 · 0,4): N thực có phần lẻ < 0,5 (2273,43; 5473,27) — làm tròn THƯỜNG cho N thiếu lực
@pytest.mark.parametrize("shr,psi,p,luc", [(1.33, 0.085, 0.34, 0.80), (0.7, 0.2, 0.5, 0.9), (2.0, 0.05, 0.25, 0.8),
                                           (1.5, 0.1, 0.3, 0.8), (1.25, 0.12, 0.4, 0.8)])
def test_co_mau_la_n_nho_nhat_dat_luc(shr, psi, p, luc):
    """Kiểm ĐỘC LẬP: N trả về là số nguyên NHỎ NHẤT có lực ≥ mục tiêu (lực tính lại bằng Φ trực tiếp, không qua hàm)."""
    def luc_tay(n):
        return _N.cdf(abs(math.log(shr)) * math.sqrt(n * psi * p * (1 - p)) - _N.inv_cdf(0.975))

    n = CMB.co_mau_canh_tranh(shr, psi, p, 0.05, luc)["n"]
    assert luc_tay(n) >= luc > luc_tay(n - 1)
    assert abs(CMB.luc_canh_tranh(n, shr, psi, p) - luc_tay(n)) < 1e-12


def test_tinh_competing_risks_thieu_tham_so_va_n_khai_thieu_luc():
    r = CMB.tinh("competing_risks", {"shr": 1.33})
    assert r["ket_qua"] is None and any("psi" in x for x in r["loi"])
    r = CMB.tinh("competing_risks", {"shr": 1.33, "psi": 0.085, "ty_le_nhom": 0.34, "n": 1000})
    assert r["loi"] and "Latouche 2004" in r["loi"][0] and r["ket_qua"]["n"] == 1000
    with pytest.raises(ValueError):
        CMB.co_mau_canh_tranh(1.0, 0.1)


def test_kich_ban_g3_du_luc_va_nguon():
    ts = G1BT["co_mau"]["tham_so"]
    r = CMB.tinh("competing_risks", ts)
    assert r["loi"] == [] and r["ket_qua"]["luc"] >= 0.80
    assert "PMID 15490425" in CMB.NGUON_BO_TINH["competing_risks"]
    # tỷ lệ nhóm phơi nhiễm = tỷ lệ bộ sinh dữ liệu gán (Bernoulli 0,3), KHÔNG phải 0,5 (giả định cho N nhỏ nhất):
    # N = (1,96 + 0,8416)² / (ln²1,33 · 0,085 · 0,3 · 0,7) = 7,8489 / 0,0014517 = 5406,8 ⇒ 5407 người
    assert ts["ty_le_nhom"] == 0.3 and ts["n"] == 5407 == CMB.co_mau_canh_tranh(1.33, 0.085, 0.3)["n"]
    assert "giả định" in G1BT["co_mau"]["nguon"] and "0,3" in G1BT["co_mau"]["nguon"]


# ─────────────────────────────────────────────── (2) hợp đồng SAP ─────────────────────────────────────────────────
@pytest.mark.parametrize("cau", ["Mô hình Fine–Gray cho biến cố quan tâm", "Mô hình Fine—Gray", "Fine-Gray model",
                                 "tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm", "phân tích nguy cơ cạnh tranh"])
def test_ho_canh_tranh_nhan_moi_kieu_gach(cau):
    assert "canh_tranh" in HD.ho_mo_hinh(cau)


def test_ipcw_cua_fine_gray_khong_phai_iptw():
    cau = ("Mô hình hazard dưới phân phối Fine–Gray, biến cố cạnh tranh giữ người trong tập nguy cơ với trọng số "
           "nghịch đảo xác suất kiểm duyệt")
    assert HD.ho_mo_hinh(cau) == {"canh_tranh"}
    assert HD.phuong_phap_ngoai_pham_vi(cau) == []
    cau2 = "IPTW (trọng số nghịch đảo xác suất điều trị) rồi Fine–Gray có trọng số"
    assert [x["ma"] for x in HD.phuong_phap_ngoai_pham_vi(cau2)] == ["iptw_song_con"]


def test_cau_sap4_bien_the_la_ho_canh_tranh_doc_quyen():
    assert HD.ho_mo_hinh(BT.BIEN_THE["competing_risks"]["phuong_phap_sap4"]) == {"canh_tranh"}


# ─────────────────────────────────────────────── (3) biến thể ─────────────────────────────────────────────────────
def test_sap_g4_quan_the_chi_cho_thuan_tap_du_lieu_thieu_ca_hai():
    assert "ca đầy đủ" in BT.sap_g4(_meta("cohort"), "quan_the")
    assert BT.sap_g4(_meta("rct"), "quan_the") is None  # RCT giữ ITT của mã chuỗi
    for mc in ("cohort", "rct"):
        cl, gd = BT.sap_g4(_meta(mc), "du_lieu_thieu")
        dt = HD._du_lieu_thieu({"Chiến lược": cl}, cl)
        assert dt["phuong_phap"] == "complete_case" and dt["phan_tich_chinh"] == "complete_case"
        assert "dữ liệu thiếu" in cl and "MAR" in gd and "MNAR" in gd


def test_hinh_va_ban_thao_theo_ma_chuoi():
    assert BT.thiet_ke_hinh(_meta("cohort")) == "canh_tranh_thuan_tap"
    assert BT.thiet_ke_hinh(_meta("rct")) == "canh_tranh"
    for tk in ("canh_tranh_thuan_tap", "canh_tranh"):
        dm = VBD.DANH_MUC[tk]
        assert "cif" in dm["bat_buoc"] and "km" not in dm["bat_buoc"] and tk in VBD.MAU_SO_DO_LUONG
    assert "forest_uoc_luong" in VBD.DANH_MUC["canh_tranh_thuan_tap"]["bat_buoc"]
    assert "forest_uoc_luong" not in VBD.DANH_MUC["canh_tranh"]["bat_buoc"]
    assert "kiểm duyệt (mã 0)" in BT.ban_thao_g7(_meta(), "mat_theo_doi")
    assert BT.ban_thao_g7(_meta(), "theo_doi")


# ─────────────────────────────────────── (4) G6: biến theo ma trận, hiệp biến rỗng ─────────────────────────────────
def _v(**them):
    v = {"outcome": "tg", "exposure": "ppi", "covariates": ["tuoi"], "all_vars": ["tg", "sk", "ppi", "tuoi"],
         "lua_chon_bien": {"sk": "0, Kiểm duyệt | 1, Gãy xương | 2, Tử vong"},
         "vai_tro_ma_tran": {"ket_cuc": "tg", "ket_cuc_kieu": "thoi_gian_den_su_kien", "su_kien": "sk"}}
    v.update(them)
    return v


def test_ap_canh_tranh_theo_ma_tran():
    v = _v()
    assert RG6.ap_canh_tranh(v) is None and (v["time_col"], v["su_kien_col"]) == ("tg", "sk")


def test_ap_canh_tranh_thoi_gian_tu_vai_khi_ket_cuc_khong_phai_thoi_gian():
    # kết cục chính KHÁC biến thời gian (outcome «x») ⇒ thời gian lấy từ vai «thoi_gian», không lấy kết cục chính
    v = _v(outcome="x", all_vars=["x", "tg", "sk", "ppi", "tuoi"],
           vai_tro_ma_tran={"ket_cuc": "x", "ket_cuc_kieu": "nhi_phan", "su_kien": "sk", "thoi_gian": "tg"})
    assert RG6.ap_canh_tranh(v) is None and (v["time_col"], v["su_kien_col"]) == ("tg", "sk")


@pytest.mark.parametrize("sua,chu", [({"vai_tro_ma_tran": {"ket_cuc": "tg", "ket_cuc_kieu": "thoi_gian_den_su_kien"}},
                                      "su_kien"),
                                     ({"lua_chon_bien": {"sk": "0, Không | 1, Có | 9, Không rõ"}}, "mã 0, 1, 9"),
                                     ({"lua_chon_bien": {"sk": "0, Kiểm duyệt | 2, Tử vong"}}, "mã 0, 2"),
                                     ({"all_vars": ["tg", "ppi"]}, "KHÔNG có trong từ điển")])
def test_ap_canh_tranh_dung_khi_sai(sua, chu):
    v = _v(**sua)
    ly_do = RG6.ap_canh_tranh(v)
    assert ly_do and chu in ly_do and "su_kien_col" not in v


def test_script_r_fine_gray_co_dong_thi_hanh_va_ktc():
    r = RG6._r03_canh_tranh_with_vars({"time_col": "tg", "su_kien_col": "sk", "exposure": "ppi",
                                       "covariates": ["tuoi"]})
    assert r.count("# ◆ MÔ HÌNH CHÍNH") == 2 and "finegray(Surv(tg, su_kien)" in r
    assert "weights = fgwt, cluster = ma_id" in r and "fit_cs2" in r and r.count("95%CI") >= 3
    assert "c(12, 24, 36)" not in r and "tham_so$moc_cif" in r  # mốc CIF từ đặc tả SAP, không viết cứng


@pytest.mark.parametrize("loai,hop_le", [("canh_tranh", True), ("nhi_thuc_am", True), ("diem_xu_huong", False),
                                         (None, False)])
def test_hiep_bien_rong_chi_hop_le_khi_tuy_chon(loai, hop_le):
    ts = {"loai_dac_thu": loai} if loai else {}
    assert CS._hiep_bien_rong_hop_le("covariates", [], ts) is hop_le
    assert CS._hiep_bien_rong_hop_le("covariates", ["tuoi"], ts) is False


# ─────────────────────────────────────── bộ máy: thời gian theo dõi (STROBE 14c) ───────────────────────────────────
def _hang_mo_phong(n: int = 400, hat: int = 7) -> list:
    rng = random.Random(hat)
    hang = []
    for _ in range(n):
        g = rng.random() < 0.4
        t = round(rng.uniform(0.5, 36), 1)
        e = rng.choices((0, 1, 2), (0.6, 0.2 + 0.05 * g, 0.2))[0]
        hang.append({"tg": t, "sk": e, "ppi": int(g), "tuoi": rng.randint(60, 90)})
    return hang


def test_theo_doi_tong_va_trung_vi_theo_nhom():
    hang = _hang_mo_phong()
    kq = MCT.phan_tich(hang, "tg", "sk", "ppi", ["tuoi"], [12, 24])
    for g, loc in (("0", lambda r: r["ppi"] == 0), ("1", lambda r: r["ppi"] == 1), ("tong", lambda r: True)):
        t = sorted(r["tg"] for r in hang if loc(r))
        trung_vi = t[len(t) // 2] if len(t) % 2 else (t[len(t) // 2 - 1] + t[len(t) // 2]) / 2
        assert abs(kq["theo_doi"][g]["tong"] - sum(t)) < 1e-6 and abs(kq["theo_doi"][g]["trung_vi"] - trung_vi) < 1e-9


# ─────────────────────────────────────────────── (5) G7 ───────────────────────────────────────────────────────────
def _tom_tat_g6(hang: list, hb: list) -> dict:
    kq = MCT.phan_tich(hang, "tg", "sk", "ppi", hb, [12, 24])
    return {"loai_dac_thu": "canh_tranh", "dac_thu": kq, "n_total": kq["n"]}


def test_khoi_g7_chep_nguyen_van_va_qua_tu_kiem():
    tt = _tom_tat_g6(_hang_mo_phong(), ["tuoi"])
    dong = G7._khoi_dac_thu_g6("canh_tranh", tt["dac_thu"], "G6_analysis_summary.json", chinh="canh_tranh")
    van = "\n".join(dong)
    fg = tt["dac_thu"]["fine_gray"]["nhom"]
    assert G7._so_g6(fg["hr"]) in van and G7._ci_g6(fg["hr_ci_95"]) in van
    assert "Ước lượng chính — phân tích chính theo SAP: tỷ số hazard dưới phân phối (SHR)" in van
    assert "Thời gian theo dõi" in van and G7._so_g6(tt["dac_thu"]["theo_doi"]["tong"]["tong"]) in van
    assert "HR theo nguyên nhân — biến cố cạnh tranh" in van and "Aalen–Johansen" in van
    assert "(mã 2)" not in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []


def test_khoi_g7_neu_ro_bien_hieu_chinh_strobe_16a():
    """Lượt 4 trọn vòng (06/12) trượt G10 vì K18 STROBE 16a thiếu «biến được hiệu chỉnh»: nhãn cũ «Fine–Gray theo các
    hiệp biến …» không nói là HIỆU CHỈNH theo. Đo bằng CHÍNH mẫu của tiêu chí K18, không chép regex."""
    import re  # noqa: PLC0415

    import tieu_chi_ban_thao as K18  # noqa: PLC0415

    yt = {y.ten: y.mau for y in K18._GHI_DE[("STROBE 2007", "16a")]["yeu_to"]}
    tt = _tom_tat_g6(_hang_mo_phong(), ["tuoi"])
    van = "\n".join(G7._khoi_dac_thu_g6("canh_tranh", tt["dac_thu"], "G6_analysis_summary.json", chinh="canh_tranh"))
    for ten in ("ước lượng hiệu chỉnh", "khoảng tin cậy", "biến được hiệu chỉnh"):
        assert re.search(yt[ten], van, re.I), ten
    assert "hiệu chỉnh theo các hiệp biến định trước `tuoi`" in van and "SAP đã khoá" in van
    assert G7.kiem_so_trich_g6(van, json.dumps(tt, ensure_ascii=False)) == []


def test_khoi_g7_khong_gan_nhan_chinh_cho_luot_khac():
    tt = _tom_tat_g6(_hang_mo_phong(), [])
    van = "\n".join(G7._khoi_dac_thu_g6("canh_tranh", tt["dac_thu"], "x.json", chinh=None))
    assert "phân tích chính theo SAP" not in van and "(không hiệu chỉnh hiệp biến)" in van


def test_phan_tich_chinh_g6_doi_ca_bo_ba_bien_va_hiep_bien():
    tt = _tom_tat_g6(_hang_mo_phong(), ["tuoi"])
    dac_ta = {"loai_dac_thu": "canh_tranh", "thoi_gian": "tg", "su_kien": "sk", "nhom": "ppi", "covariates": ["tuoi"]}
    assert G7._phan_tich_chinh_g6(tt, dac_ta) == "canh_tranh"
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "covariates": []}) is None  # lượt hiệu chỉnh ≠ đặc tả thô
    assert G7._phan_tich_chinh_g6(tt, {**dac_ta, "su_kien": "khac"}) is None


# ─────────────────────────────────────────────── (6) hình ─────────────────────────────────────────────────────────
def test_forest_shr_tach_tho_hieu_chinh_truc_rieng():
    chi_muc = {"phan_tich": [
        {"id": "MT1", "vai": "chinh", "mo_ta": "SHR hiệu chỉnh", "uoc_luong": {"canh_tranh": {
            "shr": 1.33, "shr_ci_95": [1.08, 1.63], "p": 0.006, "hiep_bien": ["tuoi"]}}},
        {"id": "DN", "vai": "do_nhay", "mo_ta": "SHR thô", "uoc_luong": {"canh_tranh": {
            "shr": 1.34, "shr_ci_95": [1.09, 1.64], "p": 0.005, "hiep_bien": []}}}]}
    b = HG6._bang_tho_hieu_chinh(chi_muc)
    assert [r["mo_hinh"] for r in b["SHR"]] == ["Hiệu chỉnh (Fine–Gray)", "Thô (Fine–Gray)"] and b["HR"] == []


def test_hinh_cif_cung_quan_the_va_so_voi_g6(tmp_path):
    import pandas as pd

    hang = _hang_mo_phong()
    for r in hang[:5]:
        r["tuoi"] = None  # ca thiếu hiệp biến ⇒ ra khỏi quần thể như lượt G6
    df = pd.DataFrame(hang)
    pt = {"id": "MT1", "vai": "chinh", "tham_so": {"loai_dac_thu": "canh_tranh", "thoi_gian": "tg", "su_kien": "sk",
                                                    "nhom": "ppi", "covariates": ["tuoi"], "moc_cif": [12, 24]}}
    thu_muc = tmp_path / "bieu-bang"
    thu_muc.mkdir()
    ra = HG6.hinh_cua_phan_tich("X", pt, thu_muc, lambda s, c, loc: df[list(dict.fromkeys(c))])
    assert [h["loai"] for h in ra] == ["cif"] and "n = 395" in ra[0]["mo_ta"]
    js = json.loads((thu_muc / "g6-mt1-cif.json").read_text(encoding="utf-8"))
    g6 = MCT.phan_tich([r for r in hang if r["tuoi"] is not None], "tg", "sk", "ppi", ["tuoi"], [12, 24])
    nhom0 = next(v for k, v in js["nhom"].items() if k.endswith(": 0"))
    assert abs(nhom0["tai_moc"][0]["cif_1"] - g6["cif"]["nhom"]["0"][0]["quan_tam"]["uoc"]) < 1e-9


def test_hinh_cif_khong_hiep_bien_van_bo_nguoi_thieu_nhom(tmp_path):
    # 23/12/2026: lượt thô không đi qua chỗ mở biến phân loại, nên hình phải tự bỏ người thiếu biến nhóm
    import pandas as pd

    hang = _hang_mo_phong()
    for r in hang[:5]:
        r["ppi"] = None
    df = pd.DataFrame(hang)
    pt = {"id": "DN1", "vai": "do_nhay", "tham_so": {"loai_dac_thu": "canh_tranh", "thoi_gian": "tg", "su_kien": "sk",
                                                      "nhom": "ppi", "covariates": [], "moc_cif": [12, 24]}}
    thu_muc = tmp_path / "bieu-bang"
    thu_muc.mkdir()
    ra = HG6.hinh_cua_phan_tich("X", pt, thu_muc, lambda s, c, loc: df[list(dict.fromkeys(c))])
    assert [h["loai"] for h in ra] == ["cif"] and "n = 395" in ra[0]["mo_ta"]


# ─────────────────────────────────────────────── (7) K8 đề cương ──────────────────────────────────────────────────
@pytest.mark.parametrize("dong", ["Giả thuyết không (H0): hazard dưới phân phối bằng nhau giữa hai nhóm (SHR = 1).",
                                  "Không khác biệt (IRR = 1).", "tỷ số csHR = 1 theo nguyên nhân"])
def test_k8_khong_bao_ty_so_hieu_ung(dong):
    assert KDC.loi_k8(dong) == []


@pytest.mark.parametrize("dong", ["trừ … ACEi/ARB = 1 (báo cáo riêng).", "người có giới = 1", "theo xét nghiệm = 2."])
def test_k8_van_bat_ma_bien(dong):
    assert len(KDC.loi_k8(dong)) == 1


# ─────────────────────────────────────────────── (8) bộ sinh dữ liệu ──────────────────────────────────────────────
def test_sinh_canh_tranh_dung_mo_hinh_fine_gray():
    """F₁(τ | 0) của dữ liệu sinh ≈ cif0 (không kiểm duyệt nào trước τ ⇒ tỷ lệ thô là ước lượng không lệch)."""
    ct = {"shr": 1.5, "cif0": 0.10, "chet": 0.15, "toi_da": 36, "mat_dau": 0.0, "thoi_gian": "t", "su_kien": "e"}
    rows = [{"pn": i % 2} for i in range(40000)]
    TV._sinh_canh_tranh(rows, ct, "pn", random.Random(3))
    assert {r["e"] for r in rows} == {0, 1, 2} and all(0.1 <= r["t"] <= 36 for r in rows)
    k0 = [r for r in rows if r["pn"] == 0]
    f1_0 = sum(r["e"] == 1 for r in k0) / len(k0)
    assert abs(f1_0 - 0.10) < 0.01
    # nhóm phơi nhiễm: F₁(τ | 1) = 1 − (1 − F₁(τ | 0))^SHR
    k1 = [r for r in rows if r["pn"] == 1]
    assert abs(sum(r["e"] == 1 for r in k1) / len(k1) - (1 - 0.9 ** 1.5)) < 0.012


# ─────────────────────────────── (8) đề cương nộp: thứ tự Vancouver của đoạn cỡ mẫu ───────────────────────────────
def _n_de_cuong(g3: dict, g3cp: dict, td) -> SimpleNamespace:
    return SimpleNamespace(meta={}, thiet_ke="cohort", g1={}, g3=g3, g3cp=g3cp, td=td, s=lambda *a: "")


def _td(*pmid: str):
    return SDC.TrichDan({p: {"status": "resolved"} for p in pmid}, list(pmid))


def test_doan_co_mau_bien_the_khong_danh_so_nguon_hieu_ung_khong_in():
    """Lượt 5 trọn vòng (06/12): nguồn hiệu ứng G3 (Zhou 2016 + Tanaka 2024) được đánh số ngay đầu `doan_co_mau` dù
    nhánh biến thể không in câu đó ⇒ câu phương pháp in «[15, 14]» (Tanaka nhận số trước Latouche), trục
    trich_dan_tong_quan LỆCH MỀM, G10-AUTO-11 REVIEW. Số chỉ được cấp đúng lúc câu chứa nguồn được dựng."""
    td = _td("26462494", "15490425", "38910129")
    g3 = {"effect_source": "PMID: 26462494 (Zhou 2016) — RR 1,33; dùng làm SHR (Tanaka 2024, PMID 38910129)"}
    cp = {"confirmed_n": 6008, "bien_the_co_mau": {"ma": "competing_risks", "n": 5407, "mo_ta": "5407 người",
                                                   "nguon": "Latouche 2004, PMID 15490425; Tanaka 2024, PMID 38910129"}}
    van = " ".join(SDC.doan_co_mau(_n_de_cuong(g3, cp, td)))
    assert "[1, 2]" in van and "PMID" not in van
    assert td.thu_tu == ["15490425", "38910129"]  # Zhou 2016 không in ở nhánh này ⇒ không nhận số


def test_doan_co_mau_rr_danh_so_p0_truoc_hieu_ung_theo_thu_tu_doc():
    """Nhánh RR/OR in nguồn p0 TRƯỚC nguồn hiệu ứng — bản cũ đánh số hiệu ứng trước (đầu hàm) ⇒ «theo [2] … dựa trên
    [1]», lệch Vancouver."""
    td = _td("11111111", "22222222")
    g3 = {"effect_source": "PMID: 22222222 (Tác giả B 2020) — RR 1,5", "p0_source": "PMID: 11111111 (Tác giả A 2019)"}
    cp = {"effect_type": "RR", "p0": 0.2, "effect_val": 1.5, "n_per_group": 100, "n_total": 200}
    van = " ".join(SDC.doan_co_mau(_n_de_cuong(g3, cp, td)))
    assert van.index("[1]") < van.index("[2]") and td.thu_tu == ["11111111", "22222222"]
