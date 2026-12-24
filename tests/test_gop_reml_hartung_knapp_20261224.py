"""24/12/2026 — gộp nghiên cứu bằng REML và khoảng tin cậy Hartung–Knapp khi SAP định trước.

Trước đó bộ máy chỉ có DerSimonian–Laird với khoảng tin cậy theo phân phối chuẩn; SAP viết theo khuyến nghị hiện hành
(Langan 2019, PMID 30067315: REML thay DerSimonian–Laird; IntHout 2014, PMID 24548571: Hartung–Knapp khi ít nghiên cứu)
thì đề tài phải dừng. Số tham chiếu của hai bộ dữ liệu tổng hợp dưới đây lấy từ metafor 4.x trong R (`rma(method =
"REML")`, `update(test = "knha")`, ngưỡng hội tụ 1e-12), không lấy từ chính bộ máy.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import bieu_do_gop as GP  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402

TS = {"nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1", "su_kien_chung": "c", "n_chung": "n0"}
#: các nghiên cứu gần nhau (τ² = 0) và khác nhau rõ
GAN = ((12, 100, 20, 100), (8, 80, 10, 85), (15, 120, 14, 118), (3, 60, 9, 62), (20, 150, 35, 148))
XA = ((12, 100, 30, 100), (8, 80, 10, 85), (15, 120, 9, 118), (3, 60, 9, 62), (20, 150, 35, 148))


def hang(x) -> list[dict]:
    return [{"s": f"NC{i + 1}", "a": a, "n1": n1, "c": c, "n0": n0, "g": "xxyyy"[i % 5]}
            for i, (a, n1, c, n0) in enumerate(x)]


def tinh(x, cach: str, **them) -> dict:
    return P.tinh("gop", hang(x), {**TS, "cach_gop": cach, **them})


@pytest.mark.parametrize("x, cach, rr, ktc, tau2, i2", [
    (XA, "reml_hk", 0.650945623043466, (0.308023154924605, 1.37564399748831), 0.200559644544177, 59.1180117652961),
    (XA, "reml", 0.650945623043466, (0.385663638198703, 1.09870405760455), 0.200559644544177, 59.1180117652961),
    (GAN, "dl_hk", 0.664619908634629, (0.437617424897618, 1.00937393673674), 0.0, 0.0),
])
def test_trung_metafor(x, cach, rr, ktc, tau2, i2):
    kq = tinh(x, cach)
    assert (kq["rr_gop_ngau_nhien"], *kq["ci_95"], kq["tau2"], kq["i2_pct"]) == pytest.approx(
        (rr, *ktc, tau2, i2), rel=1e-7, abs=1e-9)


def test_khoang_du_bao_va_khoang_thuong_di_kem():
    kq = tinh(XA, "reml_hk")
    assert kq["khoang_du_bao_95"] == pytest.approx((0.123351649247094, 3.4351401602312), rel=1e-7)
    assert kq["ci_95_thuong"] == pytest.approx(tinh(XA, "reml")["ci_95"]) and kq["hk_df"] == 4
    assert "ci_95_thuong" not in tinh(XA, "reml") and "ci_95_thuong" not in tinh(XA, "nghich_dao")


def test_phan_nhom_gop_rieng_cung_cach():
    pn = tinh(XA, "reml_hk", phan_nhom="g")["phan_nhom"]
    assert "REML" in pn["phuong_phap"] and "Hartung–Knapp" in pn["phuong_phap"]
    assert {n["ma"]: n["rr"] for n in pn["nhom"]} == pytest.approx({"x": 0.544200926947175, "y": 0.725401141332475})
    assert (pn["q_giua_nhom"], pn["p_giua_nhom"]) == pytest.approx((0.25526316276537, 0.613393263799685))


@pytest.mark.parametrize("cach, phep, hk", [("reml_hk", "REML", True), ("reml", "REML", False), ("dl_hk", "DL", True)])
def test_hinh_mang_dung_so_cua_bang(cach, phep, hk):
    assert HG.CACH_GOP_HINH[cach][:2] == (phep, hk)
    kq = tinh(XA, cach)
    ds = [{"nghien_cuu": t["nghien_cuu"], "yi": t["log_rr"], "vi": t["var"]} for t in kq["tung_nghien_cuu"]]
    g = GP.gop_ds(ds, phep, hk)
    assert [math.exp(v) for v in g["ktc"]] == pytest.approx(kq["ci_95"], rel=1e-9)
    assert g["I2"] == pytest.approx(kq["i2_pct"], abs=1e-7)


def test_moi_cach_gop_co_hinh_va_ten():
    assert set(HG.CACH_GOP_HINH) == set(HD.CACH_TINH["cach_gop"]) == set(P.CACH_GOP) == set(P.PHUONG_PHAP_GOP)
    assert set(HD.TEN_CACH_TINH["cach_gop"]) == set(P.CACH_GOP)


def test_phan_nhom_mot_nghien_cuu_giu_khoang_thuong():
    """Một nghiên cứu thì không có bậc tự do cho phân phối t: khoảng của phân nhóm là khoảng của chính nghiên cứu đó."""
    mot = [{**h, "g": "x" if i == 0 else "y"} for i, h in enumerate(hang(XA))]
    kq = P.tinh("gop", mot, {**TS, "cach_gop": "reml_hk", "phan_nhom": "g"})
    nhom_x = next(n for n in kq["phan_nhom"]["nhom"] if n["ma"] == "x")
    assert nhom_x["k"] == 1 and nhom_x["ci_95"] == pytest.approx(kq["tung_nghien_cuu"][0]["ci_95"])


def test_hep_hon_khoang_thuong_thi_ghi_ra():
    """Ba nghiên cứu gần như trùng nhau: hệ số Hartung–Knapp nhỏ hơn 1 nhiều (Jackson 2017, PMID 28748567)."""
    kq = tinh(((20, 100, 30, 100), (41, 200, 60, 200), (61, 300, 90, 300)), "reml_hk")
    assert kq["hk_hep_hon"] is True and kq["ci_95"][0] > kq["ci_95_thuong"][0]
    khoi = "\n".join(G7._khoi_dac_thu_g6("gop", kq, "G6_analysis_summary.json"))
    assert G7.CAU_HK_HEP_HON in khoi and "khoảng không hiệu chỉnh" in khoi
    assert G7.CAU_HK_HEP_HON not in "\n".join(G7._khoi_dac_thu_g6("gop", tinh(XA, "reml_hk"), "x.json"))


@pytest.mark.parametrize("x", [XA, GAN])
@pytest.mark.parametrize("cach", ["nghich_dao", "mantel_haenszel", "reml", "reml_hk", "dl_hk"])
def test_moi_so_cua_khoi_ket_qua_qua_duoc_tu_kiem(x, cach):
    """24/12/2026: chạy trọn vòng mới lộ — câu Hartung–Knapp viết «tin cậy 95%» làm G7 bỏ cả bản nháp Kết quả."""
    kq = tinh(x, cach)
    khoi = "\n".join(G7._khoi_dac_thu_g6("gop", kq, "x.json"))
    assert G7.kiem_so_trich_g6(khoi, json.dumps(kq, ensure_ascii=False)) == []



# ── SAP → cách gộp ───────────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("sap5, chinh", [
    ("Mô hình gộp: hiệu ứng ngẫu nhiên, REML, khoảng tin cậy Hartung–Knapp là chính", "reml_hk"),
    ("Mô hình gộp: hiệu ứng ngẫu nhiên (REML) là chính", "reml"),
    ("Mô hình gộp: DerSimonian–Laird với hiệu chỉnh Hartung-Knapp-Sidik-Jonkman", "dl_hk"),
    ("Mô hình gộp: hiệu ứng ngẫu nhiên DerSimonian–Laird là chính", None),
])
def test_doc_cach_gop_tu_sap(sap5, chinh):
    ct = HD.cach_tinh_sap("Phân tích gộp", sap5, "")
    assert ct["chinh"].get("cach_gop") == chinh and "cach_gop" not in (ct.get("mo_ho") or [])


@pytest.mark.parametrize("sap5", ["Mô hình gộp: hiệu ứng ngẫu nhiên (REML hoặc DerSimonian–Laird) là chính",
                                  "Mô hình gộp: Mantel–Haenszel kiểu RevMan, khoảng tin cậy Hartung–Knapp"])
def test_hai_cach_khong_di_cung_nhau_la_chua_dinh_truoc(sap5):
    assert "cach_gop" in HD.cach_tinh_sap("Phân tích gộp", sap5, "")["mo_ho"]


def test_do_nhay_chi_neu_phan_no_doi():
    chinh = "Mô hình gộp: hiệu ứng ngẫu nhiên REML, khoảng tin cậy Hartung–Knapp là chính"
    ct = HD.cach_tinh_sap("Phân tích gộp", chinh, "- Độ nhạy: τ² theo DerSimonian–Laird thay cho REML")
    assert ct["chinh"]["cach_gop"] == "reml_hk" and ct["do_nhay"]["cach_gop"] == ["dl_hk"]


def test_reml_cua_mo_hinh_hon_hop_khong_phai_cach_gop():
    ct = HD.cach_tinh_sap("Mô hình hỗn hợp tuyến tính, ước lượng REML", "Hiệp biến: tuổi, giới", "")
    assert ct["chinh"].get("cach_gop") is None and not ct.get("mo_ho")


def _sap(mo_hinh: str) -> dict:
    return {"noi_dung": {"muc": {"4": {"nhan": {"Phương pháp": "Phân tích gộp"}},
                                 "5": {"nhan": {"Mô hình gộp": mo_hinh}}},
                         "cach_tinh": HD.cach_tinh_sap("Phân tích gộp", f"Mô hình gộp: {mo_hinh}", "")}}


@pytest.mark.parametrize("cach, sach", [("reml_hk", True), ("reml", False), (None, False)])
def test_dac_ta_phai_dung_cach_sap_dinh_truoc(cach, sach):
    ts = {"loai_dac_thu": "gop", **({"cach_gop": cach} if cach else {})}
    loi = CS6.kiem_cach_tinh_sap([{"id": "MT1", "vai": "chinh", "tham_so": ts}],
                                 _sap("hiệu ứng ngẫu nhiên REML, khoảng tin cậy Hartung–Knapp"))
    assert (loi == []) is sach, loi


def _sap_tong_quan(cach) -> str:
    meta = {"gate_params": {"G4": {"cach_gop": cach} if cach else {}}}
    sap = G4.generate("thu-gop", "Thuốc A và nhập viện", "sr_ma", "SR", "PRISMA 2020", 2, 0.05, 0.8, 0.7, "RR",
                      "2026-12-24", hon_hop=meta)
    return sap[sap.index("### §5"):sap.index("### §6")]


@pytest.mark.parametrize("cach", [None, *HD.CACH_TINH["cach_gop"]])
def test_sap_in_dung_mo_hinh_thong_ke_vien_chon_va_doc_lai_dung(cach):
    """Lựa chọn khai ở G4 → câu §5 → bộ đọc SAP phải ra lại đúng lựa chọn đó, nếu không G6 chạy mô hình khác."""
    muc5 = _sap_tong_quan(cach)
    assert "[CẦN THỐNG KÊ VIÊN — gate_params" not in muc5
    doc = HD.cach_tinh_sap("", muc5, "- Hiệu ứng cố định so với hiệu ứng ngẫu nhiên")
    assert doc["mo_ho"] == [] and doc["do_nhay"]["cach_gop"] == []
    assert (doc["chinh"]["cach_gop"] or "nghich_dao") == (cach or "nghich_dao")


def test_sap_khong_lang_le_ve_mac_dinh_khi_khai_cach_la():
    assert "[CẦN THỐNG KÊ VIÊN — gate_params.G4.cach_gop ghi «paule_mandel»" in _sap_tong_quan("paule_mandel")
