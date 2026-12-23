# -*- coding: utf-8 -*-
"""Cách tính SAP định trước ở khâu G6 (23/12/2026): trùng thời điểm Breslow, một mô hình Cox chung cho biến nhóm từ ba
mức, và phân tích gộp Mantel–Haenszel kiểu RevMan.

Vì sao: đối chứng dữ liệu công khai thật cho thấy bộ máy thiếu hai cách tính bài báo hay dùng — bài PROSPECT (Cox chung
ba nhánh, Breslow) và bài polyphenol (RevMan, I² in 68% so với 54% của hệ). Lựa chọn do SAP §4 khai trước: hợp đồng SAP
đọc một lần, đặc tả G6 và G6-AUTO-09 đối chiếu HAI CHIỀU nên không đổi được sau khi thấy kết quả; không khai ⇒ bộ máy
chạy đúng như cũ (Efron · nghịch đảo phương sai).

Số tham chiếu: R 4.6.2, survival 3.8.12, metafor 5.0.1, meta 8.5.0; SPSS 31 (tests/fixtures/spss_oxml/cox_chung là đầu
ra OXML THẬT trên dữ liệu giả 360 hồ sơ, seed 11). Không cần R/SPSS lúc chạy test. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("lifelines")

import bieu_do_gop as GP  # noqa: E402
import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import cox_cach_tinh as CT  # noqa: E402
import cox_vi_pham_ph as CPH  # noqa: E402
import doi_chung_da_thiet_ke as DC  # noqa: E402
import dung_goi_ky as DGK  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_hop_dong_sap_20261123 import MA, _sap, _thu_muc  # noqa: E402

FX = ROOT / "tests" / "fixtures"
KHONG = {"trung_thoi_diem": None, "cox_nhieu_nhanh": None, "cach_gop": None}
COX = {"time": "t", "event": "e", "group": "g"}
GOP = {"loai_dac_thu": "gop", "nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1",
       "su_kien_chung": "c", "n_chung": "n0"}


def _pt(ts: dict, vai: str = "chinh", ma: str = "PT") -> dict:
    return {"id": ma, "vai": vai, "tham_so": ts}


def _sap_ct(chinh: dict | None = None, do_nhay: dict | None = None, mo_ho: list | None = None) -> dict:
    return {"noi_dung": {"cach_tinh": {"chinh": {**KHONG, **(chinh or {})}, "do_nhay": do_nhay or {},
                                       "mo_ho": mo_ho or []}}}


# ───────────────────────────────── bộ đọc SAP ─────────────────────────────────
@pytest.mark.parametrize("cau, khoa, gia", [
    ("Hồi quy Cox, trùng thời điểm theo Breslow", "trung_thoi_diem", "breslow"),
    ("coxph(Surv(t, e) ~ g, ties = \"breslow\")", "trung_thoi_diem", "breslow"),
    ("Xử lý biến cố trùng kiểu Breslow thay cho Efron", "trung_thoi_diem", "breslow"),
    ("Hồi quy Cox với xấp xỉ Efron", "trung_thoi_diem", "efron"),
    ("Một mô hình Cox chung cho cả ba nhóm, báo HR từng cặp", "cox_nhieu_nhanh", "chung"),
    ("A single Cox model with treatment arm as a three-level factor", "cox_nhieu_nhanh", "chung"),
    ("Gộp RR với trọng số Mantel–Haenszel kiểu RevMan", "cach_gop", "mantel_haenszel"),
    ("Mantel-Haenszel cho hiệu ứng cố định, nghịch đảo phương sai cho ngẫu nhiên", "cach_gop", "mantel_haenszel"),
    ("Gộp nghịch đảo phương sai (DerSimonian–Laird)", "cach_gop", "nghich_dao"),
])
def test_doc_cach_tinh_sap_nhan_loi_khai(cau, khoa, gia):
    ct = HD.cach_tinh_sap(cau)
    assert ct == {"chinh": {**KHONG, khoa: gia}, "do_nhay": {k: [] for k in KHONG}, "mo_ho": []}


@pytest.mark.parametrize("cau", [
    "Kiểm đồng nhất OR giữa các tầng bằng Breslow–Day",
    "So đường sống còn bằng kiểm định Gehan–Breslow; độ dày Breslow là hiệp biến",
    "Kiểm đồng nhất OR giữa các tầng theo phương pháp Breslow–Day",
    "Hồi quy Cox, trùng thời điểm theo mặc định của phần mềm, độ dày Breslow là hiệp biến",
    "KTC bootstrap Efron–Tibshirani, 2000 lần",
    "Hồi quy Cox (Breslow 1974)",
    "Hồi quy Cox, không dùng xấp xỉ Breslow cho trùng thời điểm",
    "Mô hình Cox chung frailty cho tái phát",
    "Hồi quy Cox [CẦN THỐNG KÊ VIÊN: trùng thời điểm theo Breslow hay Efron]",
    "Hồi quy Cox; hazard ratio",
])
def test_doc_cach_tinh_sap_khong_nhan_nham(cau):
    assert HD.cach_tinh_sap(cau)["chinh"] == KHONG and HD.cach_tinh_sap(cau)["mo_ho"] == []


def test_doc_cach_tinh_sap_do_nhay_va_mo_ho():
    dn = HD.cach_tinh_sap("Cox, trùng thời điểm theo Efron", "", "- Trùng thời điểm theo Breslow")
    assert dn["chinh"]["trung_thoi_diem"] == "efron" and dn["do_nhay"]["trung_thoi_diem"] == ["breslow"]
    assert HD.cach_tinh_sap("Cox theo Efron. Độ nhạy: trùng thời điểm theo Breslow") == {
        "chinh": {**KHONG, "trung_thoi_diem": "efron"}, "mo_ho": [],
        "do_nhay": {"trung_thoi_diem": ["breslow"], "cox_nhieu_nhanh": [], "cach_gop": []}}
    mo_ho = HD.cach_tinh_sap("Trùng thời điểm theo Efron", "Trùng thời điểm theo Breslow")
    assert mo_ho["mo_ho"] == ["trung_thoi_diem"] and mo_ho["chinh"]["trung_thoi_diem"] is None


def test_hop_dong_v7_mang_cach_tinh_va_v6_van_hop_le(tmp_path):
    assert HD.SCHEMA == "ebm.g4_sap_contract/7" and HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V6] == HD.KHOA_V6
    nd = HD.rut_noi_dung(_sap(pp4="Hồi quy Cox, trùng thời điểm theo Breslow; một mô hình Cox chung cho cả ba nhóm"))
    assert nd["cach_tinh"]["chinh"] == {**KHONG, "trung_thoi_diem": "breslow", "cox_nhieu_nhanh": "chung"}
    assert HD.rut_noi_dung(_sap())["cach_tinh"]["chinh"] == KHONG  # SAP cũ không khai ⇒ mặc định của bộ máy
    assert "cach_tinh" not in HD.KHOA_V6


# ───────────────────────────────── đặc tả G6 ↔ SAP, hai chiều ─────────────────────────────────
def test_dac_ta_hai_chieu_voi_sap():
    br = _sap_ct({"trung_thoi_diem": "breslow"})
    loi = CS.kiem_cach_tinh_sap([_pt(COX)], br)
    assert len(loi) == 1 and "SAP §4 định trước trung_thoi_diem = breslow" in loi[0]
    assert CS.kiem_cach_tinh_sap([_pt({**COX, "trung_thoi_diem": "breslow"})], br) == []
    # SAP không khai ⇒ không được tự chọn sau khi thấy số
    loi = CS.kiem_cach_tinh_sap([_pt({**COX, "trung_thoi_diem": "breslow"})], _sap_ct())
    assert len(loi) == 1 and "SAP không định trước" in loi[0]
    assert CS.kiem_cach_tinh_sap([_pt(COX), _pt(GOP)], _sap_ct()) == []
    # phân tích phụ, nhóm con cũng phải đúng cách của SAP
    assert CS.kiem_cach_tinh_sap([_pt(COX, "nhom_con")], br)
    mh = _sap_ct({"cach_gop": "mantel_haenszel"})
    assert "cach_gop = mantel_haenszel" in CS.kiem_cach_tinh_sap([_pt(GOP)], mh)[0]
    assert CS.kiem_cach_tinh_sap([_pt({**GOP, "cach_gop": "mantel_haenszel"})], mh) == []
    # «Mantel–Haenszel» trong SAP của thử nghiệm (kiểm định phân tầng) không đụng tới phân tích không phải gộp
    assert CS.kiem_cach_tinh_sap([_pt(COX), _pt({"outcome": "y", "group": "g"})], mh) == []


def test_dac_ta_do_nhay_mo_ho_va_khoa_thua():
    sap = _sap_ct({"trung_thoi_diem": "efron"}, {"trung_thoi_diem": ["breslow"]})
    assert "không phân tích độ nhạy nào" in CS.kiem_cach_tinh_sap([_pt(COX)], sap)[0]
    dn = _pt({**COX, "trung_thoi_diem": "breslow"}, "do_nhay", "DN")
    assert CS.kiem_cach_tinh_sap([_pt(COX), dn], sap) == []
    assert CS.kiem_cach_tinh_sap([_pt(COX), dn], _sap_ct())  # độ nhạy cũng phải do SAP khai
    assert "hai cách trái nhau" in CS.kiem_cach_tinh_sap([_pt(COX)], _sap_ct(mo_ho=["trung_thoi_diem"]))[0]
    thua = CS.kiem_cach_tinh_sap([_pt({"outcome": "y", "group": "g", "trung_thoi_diem": "breslow"})], _sap_ct())
    assert len(thua) == 1 and "không dùng tới" in thua[0]
    loi = CS.kiem_cach_tinh_sap([_pt({**COX, "cox_nhieu_nhanh": "chung", "don_vi_phoi_nhiem": 5})],
                                _sap_ct({"cox_nhieu_nhanh": "chung"}))
    assert len(loi) == 1 and "don_vi_phoi_nhiem" in loi[0]


def test_dac_ta_gia_tri_co_va_truyen_xuong_dong_lenh(tmp_path):
    for khoa, sai in (("trung_thoi_diem", "exact"), ("cox_nhieu_nhanh", True), ("cach_gop", "peto")):
        assert CS._kiem_gia_tri(khoa, CS.THAM_SO[khoa][1], sai) and "phải thuộc" in CS._kiem_gia_tri(
            khoa, CS.THAM_SO[khoa][1], sai)[0]
        for dung in HD.CACH_TINH[khoa]:
            assert CS._kiem_gia_tri(khoa, CS.THAM_SO[khoa][1], dung) == []
    lenh = CS.doi_so_run_stats(_pt({**COX, "trung_thoi_diem": "breslow", "cox_nhieu_nhanh": "chung"}))
    assert lenh[lenh.index("--trung-thoi-diem") + 1] == "breslow"
    assert lenh[lenh.index("--cox-nhieu-nhanh") + 1] == "chung"
    lenh = CS.doi_so_run_stats(_pt({**GOP, "cach_gop": "mantel_haenszel"}))
    assert lenh[lenh.index("--cach-gop") + 1] == "mantel_haenszel"
    # qua đúng hàm `kiem` của đặc tả, SAP là tệp thật
    d = _thu_muc(tmp_path, _sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow"))
    dt = {"nguon_sap": HD.ten_sap(MA), "sha256_sap": CS.sha256_tep(d / HD.ten_sap(MA)),
          "phan_tich": [{**_pt(COX), "sap_muc": "§4", "mo_ta": "Cox"}]}
    assert [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "SAP §4 định trước trung_thoi_diem = breslow" in x]


# ───────────────────────────────── bộ máy Cox ─────────────────────────────────
@pytest.fixture(scope="module")
def bang() -> pd.DataFrame:
    """120 hồ sơ tất định, trùng thời điểm dày (85 biến cố trên 27 mốc) — Breslow và Efron khác nhau rõ."""
    n = range(120)
    return pd.DataFrame({"t": [(i * 7) % 23 + 1 + (i % 3 == 0) * 4 for i in n], "e": [int((i * 5) % 7 > 1) for i in n],
                         "g": [i % 3 for i in n], "x": [(i * 11) % 17 for i in n]})


#: R: coxph(Surv(t, e) ~ factor(g) + x, ties = …) trên đúng bảng trên — hệ số, sai số chuẩn, 2 so 1 (đổi mức chuẩn),
#: Wald
R_COX = {"breslow": {"beta": (0.73045781732, 0.815744202874, -0.00503369976561),
                     "se": (0.288921383285, 0.290778611275, 0.0225097543779),
                     "2so1": (0.0852863855534, 0.265592667573), "wald": 9.09264633881,
                     "schoenfeld": (0.155064288955, 1.69781821469)},
         "efron": {"beta": (0.764814755772, 0.853081114963, -0.00503490479704),
                   "se": (0.290366011779, 0.292189954804, 0.0225069701656),
                   "2so1": (0.0882663591912, 0.265670526234), "wald": 9.83323844465,
                   "schoenfeld": (0.0718177139871, 1.69521635109)}}
#: R trên hai nhóm đầu: coxph(Surv(t, e) ~ g + x, ties = "breslow")
R_HAI_NHOM = (0.710043157507, 0.291519258369)


@pytest.mark.parametrize("cach", ["breslow", "efron"])
def test_cox_chung_trung_r_survival(bang, cach):
    X = np.column_stack([bang.g == 1, bang.g == 2, bang.x]).astype(float)
    k, r = CT.khop(bang.t, bang.e, X, cach), R_COX[cach]
    assert np.allclose(k["beta"], r["beta"], atol=1e-9) and np.allclose(np.sqrt(np.diag(k["V"])), r["se"], atol=1e-9)
    c21 = CT.tuong_phan(k, 2, [0, 1, 2])[2]
    assert (c21["nhom"], c21["chuan"]) == ("2", "1") and np.allclose((c21["b"], c21["se"]), r["2so1"], atol=1e-9)
    assert CT.wald_chung(k, [0, 1])["chi2"] == pytest.approx(r["wald"], abs=1e-8)
    assert (CT.kiem_schoenfeld(k, [0, 1])["chi2"], CT.kiem_schoenfeld(k, [2])["chi2"]) == pytest.approx(
        r["schoenfeld"], abs=1e-7)


def _hr(b: float, se: float) -> tuple:
    z = 1.959963984540054
    return round(math.exp(b), 3), [round(math.exp(b - z * se), 3), round(math.exp(b + z * se), 3)]


def test_survival_model_breslow_hai_nhom_va_cox_chung(bang):
    hai = bang[bang.g < 2]
    a = RSA.survival_model(hai, "t", "e", "g", ["x"], trung_thoi_diem="breslow")
    assert (a["adjusted"]["HR"], a["adjusted"]["CI_95"]) == _hr(*R_HAI_NHOM) and a["trung_thoi_diem"] == "breslow"
    sv = RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")
    r = R_COX["breslow"]
    cap = {(c["nhom"], c["chuan"]): (c["HR"], c["CI_95"]) for c in sv["adjusted"]["cap"]}
    assert cap == {("1", "0"): _hr(r["beta"][0], r["se"][0]), ("2", "0"): _hr(r["beta"][1], r["se"][1]),
                   ("2", "1"): _hr(*r["2so1"])}
    assert "HR" not in sv["adjusted"] and sv["adjusted"]["wald_chung"] == {"chi2": 9.093, "bac_tu_do": 2, "p": 0.0106}
    # Efron tự viết (mô hình chung) trùng lifelines khi chỉ có hai nhóm — cùng phép tính với đường mặc định
    md, X = RSA.survival_model(hai, "t", "e", "g", ["x"]), hai[["g", "x"]].to_numpy(float)
    k = CT.khop(hai.t, hai.e, X, "efron")
    assert (md["adjusted"]["HR"], md["adjusted"]["CI_95"]) == _hr(k["beta"][0], math.sqrt(k["V"][0, 0]))


def test_mac_dinh_khong_doi_va_bang_in_cach_tinh(bang):
    hai = bang[bang.g < 2]
    md = RSA.survival_model(hai, "t", "e", "g", ["x"])
    assert md == RSA.survival_model(hai, "t", "e", "g", ["x"], trung_thoi_diem="efron", cox_nhieu_nhanh=None)
    assert md["crude"]["HR"] == 2.177 and not {"cach_tinh", "trung_thoi_diem", "cox_nhieu_nhanh"} & set(md)
    assert "Cách tính: Cox, trùng thời điểm theo Efron (mặc định của bộ máy)" in RSA.format_survival_text(md)
    br = RSA.format_survival_text(RSA.survival_model(hai, "t", "e", "g", [], trung_thoi_diem="breslow"))
    assert "Cách tính: Cox, trùng thời điểm theo Breslow (SAP định trước)" in br
    ch = RSA.format_survival_text(RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow",
                                                     cox_nhieu_nhanh="chung"))
    assert "một mô hình Cox chung cho mọi nhóm" in ch and "Nhóm 2 so với nhóm 1: HR = 1.089 (95%CI 0.647–1.833)" in ch


def test_cox_chung_can_ba_muc_va_vi_pham_ph_khong_im_lang(bang, monkeypatch):
    sv = RSA.survival_model(bang[bang.g < 2], "t", "e", "g", [], cox_nhieu_nhanh="chung")
    assert "chỉ có 2 mức" in sv["error"] and "crude" not in sv
    with pytest.raises(ValueError, match="không hợp lệ"):
        RSA.survival_model(bang, "t", "e", "g", [], trung_thoi_diem="exact")
    # Schoenfeld đỏ ở mô hình chung: bộ máy nói rõ chưa xử lý được, không trả khối rỗng
    monkeypatch.setattr(CT, "kiem_schoenfeld", lambda k, cot: {"chi2": 12.0, "p": 0.002, "bac_tu_do": len(cot)})
    xl = RSA.survival_model(bang, "t", "e", "g", [], True, None, "breslow", "chung")["xu_ly_ph"]
    assert "chưa có cách xử lý vi phạm nguy cơ tỷ lệ cho biến nhóm từ ba mức" in xl["error"]


def test_cox_theo_thoi_gian_dung_cung_cach_trung_thoi_diem(bang, monkeypatch):
    hai = bang[bang.g < 2]
    goi = []
    goc = CPH.cox_he_so_theo_thoi_gian
    monkeypatch.setattr(CPH, "cox_he_so_theo_thoi_gian",
                        lambda *a, **k: goi.append(k["trung_thoi_diem"]) or goc(*a, **k))
    monkeypatch.setattr(CT, "kiem_schoenfeld", lambda k, cot: {"chi2": 9.0, "p": 0.003, "bac_tu_do": len(cot)})
    xl = RSA.survival_model(hai, "t", "e", "g", [], True, None, "breslow")["xu_ly_ph"]
    assert goi == ["breslow"] and "error" not in xl["tt"]
    # R: coxph(Surv(t, e) ~ g + x + tt(g), tt = function(x, t, ...) x * log(t), ties = …)
    for cach, g, gam in (("breslow", (1.61754, 1.211144), (-0.373985, 0.480029)),
                         ("efron", (1.527124, 1.203035), (-0.324241, 0.47822))):
        k = goc(hai.t, hai.e, hai[["g", "x"]].to_numpy(float), ["g", "x"], gcot=0, trung_thoi_diem=cach)
        assert (k["he_so"]["g"]["he_so"], k["he_so"]["g"]["se"]) == pytest.approx(g, abs=2e-6), cach
        assert (k["tuong_tac_log_t"]["he_so"], k["tuong_tac_log_t"]["se"]) == pytest.approx(gam, abs=2e-6), cach
        assert cach.capitalize() in k["phuong_phap"]


def test_prospect_ra_dung_chin_so_cua_bai():
    """Bài PROSPECT (đối chứng công khai): một mô hình Cox chung Breslow cho ba nhánh ra đúng 9 số HR in ở Bảng 2 — nay
    bằng CHÍNH bộ máy G6, không phải phép chứng minh riêng."""
    df = pd.read_csv(FX / "doi_chung_cong_khai" / "rct_prospect.csv")
    sv = RSA.survival_model(df, "theo_doi_ngay", "khoi_tri_lao", "nhanh", [], trung_thoi_diem="breslow",
                            cox_nhieu_nhanh="chung")
    cap = {(int(c["nhom"]), int(c["chuan"])): c for c in sv["crude"]["cap"]}
    uoc = {u["ma"]: u for u in DC.dang_ky()["rct_prospect"]["uoc_luong"]}
    da_so = 0
    for ten, khoa in DC.PROSPECT_CAP.items():
        assert not DC._phan_lech(uoc[f"hr_{ten}"], {"gia_tri": cap[khoa]["HR"], "ktc": cap[khoa]["CI_95"]}), ten
        da_so += 3
    assert da_so == 9


# ───────────────────────────────── bộ máy gộp ─────────────────────────────────
A = ((12, 100, 20, 100), (8, 80, 10, 85), (15, 120, 14, 118), (3, 60, 9, 62), (20, 150, 35, 148))


def _hang(sua: dict | None = None, nhom: str = "") -> list[dict]:
    ra = []
    for i, x in enumerate(A):
        a, n1, c, n0 = (sua or {}).get(i, x)
        ra.append({"s": f"NC{i + 1}", "a": a, "n1": n1, "c": c, "n0": n0, **({"g": nhom[i]} if nhom else {})})
    return ra


def _mh(hang: list, **them) -> dict:
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    return P.tinh("gop", hang, ts | {"cach_gop": "mantel_haenszel"} | them)


def test_gop_mantel_haenszel_trung_metafor_va_meta():
    """metafor::rma.mh + meta::metabin(method = "MH", Q.Cochrane = TRUE, method.tau = "DL", settings RevMan 5)."""
    k = _mh(_hang())
    assert (k["rr_gop_co_dinh"], k["q"]) == pytest.approx((0.660182, 3.6106), abs=5e-5)
    o0 = _mh(_hang({1: (0, 80, 5, 85)}))  # có ô 0: M–H trên số đếm gốc, chỉ yᵢ, vᵢ cộng 0,5
    assert o0["rr_gop_co_dinh"] == pytest.approx(0.599480, abs=5e-7)
    assert (o0["q"], o0["tau2"]) == pytest.approx((4.970938, 0.03989875), abs=5e-7)
    assert (o0["rr_gop_ngau_nhien"], *o0["ci_95"]) == pytest.approx((0.620575, 0.419062, 0.918989), abs=5e-7)
    day = _mh(_hang({1: (80, 80, 70, 85)}))  # một nhánh mọi người có biến cố
    assert (day["rr_gop_co_dinh"], day["q"], day["tau2"]) == pytest.approx((0.905050, 39.83556, 0.5443518), abs=5e-6)


def test_gop_mantel_haenszel_khong_tu_loai_nghien_cuu():
    with pytest.raises(P.TuChoi, match=r"NC2.*SAP định trước"):
        _mh(_hang({1: (0, 80, 0, 85)}))
    with pytest.raises(P.TuChoi, match="cach_gop phải thuộc"):
        _mh(_hang(), cach_gop="peto")


def test_gop_mac_dinh_khong_doi():
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    md = P.tinh("gop", _hang(), ts)
    assert md == P.tinh("gop", _hang(), {**ts, "cach_gop": "nghich_dao"}) and "cach_gop" not in md
    assert md["rr_gop_co_dinh"] == pytest.approx(0.66461991, abs=1e-8)
    assert md["phuong_phap"] == "DerSimonian–Laird (ngẫu nhiên) + nghịch đảo phương sai (cố định); RR, log"


def test_polyphenol_ra_dung_so_revman_ca_phan_nhom():
    """Bài polyphenol (đối chứng công khai): I² bài in 68%, bộ máy mặc định 54% — cách RevMan ra đúng số bài."""
    df = pd.read_csv(FX / "doi_chung_cong_khai" / "gop_polyphenol.csv")
    k = P.gop(df.to_dict("records"), *DC.GOP_COT, phan_nhom="nhom", cach_gop="mantel_haenszel")
    r = DC.gop_revman(df)
    assert (k["rr_gop_ngau_nhien"], *k["ci_95"], k["i2_pct"]) == pytest.approx((r["rr"], *r["ktc"], r["i2"]), abs=1e-6)
    assert round(k["i2_pct"]) == 68 and round(P.gop(df.to_dict("records"), *DC.GOP_COT)["i2_pct"]) == 54
    con = {str(n["ma"]): n for n in k["phan_nhom"]["nhom"]}
    assert len(con) == 4
    for ma, g in df.groupby("nhom"):
        assert con[str(ma)]["rr"] == pytest.approx(DC.gop_revman(g)["rr"], abs=1e-6), ma


def test_bang_gop_va_kich_ban_r_spss_noi_dung_cach_tinh():
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    dl = Path("/tmp/dl.csv")
    mh, md = {**ts, "cach_gop": "mantel_haenszel"}, ts
    r_mh, r_md = (P.kich_ban_r("gop", x, dl, Path("/tmp/kq.txt")) for x in (mh, md))
    assert "rma.mh(" in r_mh and "correct = FALSE" in r_mh and "tau2 = t2" in r_mh
    assert "rma.mh(" not in r_md and 'metafor::rma(yi, vi, data = es, method = "DL")' in r_md
    sps_mh, sps_md = (P.kich_ban_spss("gop", x, dl, Path("/tmp/kq.txt")) for x in (mh, md))
    assert "LN(smhr / smhs)" in sps_mh and "smhr" not in sps_md and "COMPUTE qi = wi * (yi - swy / sw) ** 2." in sps_md
    van = P.md_ket_qua("X", "G6", "gop", P.tinh("gop", _hang(), mh), None)
    assert "- Cách tính: Mantel–Haenszel" in van and "(SAP định trước)" in van
    assert "RR cố định Mantel–Haenszel = 0,66" in van
    van = P.md_ket_qua("X", "G6", "gop", P.tinh("gop", _hang(), md), None)
    assert "- Cách tính: DerSimonian–Laird (ngẫu nhiên) + nghịch đảo phương sai" in van and "SAP định trước" not in van


# ───────────────────────────────── kiểm chéo R và SPSS ─────────────────────────────────
def _dt_cox(**them) -> dict:
    return {"outcome": None, "group": "g", "covariates": ["x"], "outcome_type": "auto", "time": "t", "event": "e",
            "cot_cum": None, "don_vi_phoi_nhiem": None, **them}


def test_script_r_khop_cach_tinh(tmp_path):
    def vb(**them) -> str:
        return R.sinh_script_r("Z", tmp_path / "k.csv", "ab" * 32, tmp_path / "r.json", _dt_cox(**them), "auto", None)

    md, br = vb(), vb(trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")
    assert md.count('ties = "efron"') == 2 and "COX_CHUNG <- FALSE" in md and "breslow" not in md
    assert br.count('ties = "breslow"') == 2 and "COX_CHUNG <- TRUE" in br and "@@" not in br
    # R chạy khác cách đã khai ⇒ báo lệch đặc tả; tóm tắt cũ không ghi ≡ Efron
    assert R._dac_ta_lech(_dt_cox(), _dt_cox(trung_thoi_diem="efron")) == []
    assert any("trung_thoi_diem" in x for x in R._dac_ta_lech(_dt_cox(trung_thoi_diem="breslow"), _dt_cox()))


def test_script_tai_lap_r_mang_ties():
    vb = RSA._generate_r_script_survival("Z", "G6", "t", "e", "g", ["x"], "breslow", "chung")
    assert vb.count('ties = "breslow"') == 3 and "factor(g)" in vb and "relevel(" in vb
    assert "ties" not in RSA._generate_r_script_survival("Z", "G6", "t", "e", "g", ["x"])


def test_spss_that_khop_tung_cap_khi_breslow():
    goc = FX / "spss_oxml" / "cox_chung"
    m = json.loads((goc / "kq.json").read_text(encoding="utf-8"))
    sv, dt = m["sv"], m["dt"]
    kq = S.doc_ket_qua(goc, dt, {"bien": [{"cot": c, "ten": c, "so": True} for c in ("nhom", "tuoi", "gioi")]})
    dong = [x for x in S.doi_chieu({"survival": sv, "dac_ta_phan_tich": dt}, kq) if "Cox" in x["muc"]]
    assert len(dong) == 6 and {x["trang_thai"] for x in dong} == {"khop"}
    assert [x["spss"]["uoc_luong"] for x in dong if "thô" in x["muc"].casefold()] == pytest.approx(
        [1.445, 1.771, 1.226], abs=5e-4)
    # một cặp lệch 5% sai số chuẩn: cùng Breslow ⇒ LỆCH thật; chỉ khi Python chạy Efron mới được ghi «khác phương pháp»
    sai = json.loads(json.dumps(sv))
    c = sai["crude"]["cap"][2]
    se = math.log(c["CI_95"][1] / c["CI_95"][0]) / (2 * 1.959964)
    c["HR"] = c["HR"] * math.exp(0.05 * se)
    for cach, can in (("breslow", "lech"), ("efron", "lech_nho")):
        sai["trung_thoi_diem"] = cach
        xau = [x for x in S.doi_chieu({"survival": sai, "dac_ta_phan_tich": dt}, kq) if "Cox" in x["muc"]]
        assert [x["trang_thai"] for x in xau].count("khop") == 5
        assert [x["trang_thai"] for x in xau if x["trang_thai"] != "khop"] == [can]
        assert ("Breslow (SPSS)" in xau[0]["ghi_chu"]) is (cach == "efron")


# ───────────────────────────────── cổng G6, chỉ mục, bản thảo, hình, gói ký ─────────────────────────────────
def test_cong_g6_auto_09_doi_chieu_cach_da_chay():
    br = _sap_ct({"trung_thoi_diem": "breslow"})["noi_dung"]
    cox = {"time": "t", "event": "e", "group": "g"}
    loi = G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": {**cox, "trung_thoi_diem": "efron"}})
    assert len(loi) == 1 and "SAP định trước trung_thoi_diem = breslow" in loi[0]
    assert G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": {**cox, "trung_thoi_diem": "breslow"}}) == []
    assert G6Q.loi_cach_tinh_da_chay(br, {"dac_ta_phan_tich": cox})  # tóm tắt không ghi ⇒ đã chạy mặc định
    trong = _sap_ct()["noi_dung"]
    assert G6Q.loi_cach_tinh_da_chay(trong, {"dac_ta_phan_tich": cox}) == []
    assert G6Q.loi_cach_tinh_da_chay(trong, {"dac_ta_phan_tich": {**GOP, "cach_gop": "mantel_haenszel"}})
    assert G6Q.loi_cach_tinh_da_chay(_sap_ct(mo_ho=["trung_thoi_diem"])["noi_dung"], {"dac_ta_phan_tich": cox})
    # nối vào đúng phép đối chiếu của G6-AUTO-09
    hd = {"phan_tich_chinh": {"ho_mo_hinh": ["cox"]}, **br}
    tom = {"survival": {"adjusted": {"HR": 2.0, "CI_95": [1.1, 3.0]}}, "dac_ta_phan_tich": cox}
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay(hd, tom)
    assert dat is False and "breslow" in ct
    tom["dac_ta_phan_tich"] = {**cox, "trung_thoi_diem": "breslow"}
    assert G6Q.doi_chieu_hop_dong_da_chay(hd, tom)[0] is True


@pytest.fixture(scope="module")
def sv_chung(bang) -> dict:
    return RSA.survival_model(bang, "t", "e", "g", ["x"], trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")


def test_chi_muc_in_tung_cap_va_p_chung(sv_chung):
    u = CS._tom_tat_uoc_luong({"survival": sv_chung})
    assert u["hr_cap"]["mo_hinh"] == "hiệu chỉnh" and len(u["hr_cap"]["cap"]) == 3
    s = CS.dinh_dang_uoc_luong(u)
    assert "nhóm 2 so với 1 1,09 (KTC 95% 0,65–1,83)" in s and "kiểm định chung p = 0,011" in s
    assert "trùng thời điểm theo Breslow" in s
    assert CS.p_chinh(u) == sv_chung["adjusted"]["wald_chung"]["p"] == 0.0106
    g = CS._tom_tat_uoc_luong({"loai_dac_thu": "gop", "dac_thu": _mh(_hang())})
    assert "Mantel–Haenszel kiểu RevMan" in CS.dinh_dang_uoc_luong(g)


def test_ban_thao_g7_in_cap_va_cach_tinh(sv_chung):
    s3 = "\n".join(G7._khoi_uoc_luong_g6({"survival": sv_chung}, "G6_analysis_summary.json"))
    assert "HR nhóm 2 so với nhóm 1 = 1.089 (95% CI" in s3 and "kiểm định chung mọi nhóm (Wald) χ² = 9.093" in s3
    assert "Cách tính (SAP định trước): một mô hình Cox chung" in s3 and "[CẦN THỐNG KÊ VIÊN — G6 báo lỗi" not in s3
    gop = "\n".join(G7._khoi_dac_thu_g6("gop", _mh(_hang()), "G6_analysis_summary.json"))
    assert "Cách tính (SAP định trước): Mantel–Haenszel" in gop


def test_hinh_dung_cung_cach_tinh(bang, tmp_path):
    ds = GP.chuan_bi_gop([{"nghien_cuu": r["s"], "su_kien_1": r["a"], "tong_1": r["n1"], "su_kien_2": r["c"],
                           "tong_2": r["n0"]} for r in _hang()], "RR")[0]
    h, k = GP.gop_ds(ds, "DL-MH"), _mh(_hang())
    assert (h["Q"], h["tau2"], h["I2"]) == pytest.approx((k["q"], k["tau2"], k["i2_pct"]), abs=1e-6)
    with pytest.raises(GP.LoiBieuDo):
        GP.gop([0.1, 0.2], [0.1, 0.1], "DL-MH")
    import bieu_do_song_con as SC

    hai = bang[bang.g < 2].sort_values("g", kind="stable")
    t, e, g = hai.t.to_numpy(float), hai.e.to_numpy(int), hai.g.astype(str).to_numpy(dtype=object)
    for cach in ("breslow", "efron"):
        tho = RSA.survival_model(hai, "t", "e", "g", [], trung_thoi_diem=cach)["crude"]
        assert round(SC.cox_nhom(t, e, g, "0", cach)["hr"]["1"]["hr"], 3) == tho["HR"], cach
    kq = SC.ve_km(t, e, g, tmp_path / "km.png", trung_thoi_diem="breslow")
    assert "HR từ Cox (Breslow)" in kq["ghi_chu"] and round(kq["cox"]["hr"]["1"]["hr"], 3) == 2.105


def test_hinh_g6_truyen_cach_tinh_tu_dac_ta():
    """Hai chỗ nối ở hinh_g6: cách trùng thời điểm vào hình KM, «DL-MH» vào hình gộp (khớp DÒNG THI HÀNH)."""
    dong = [d.split("#")[0] for d in (ROOT / "tools" / "hinh_g6.py").read_text(encoding="utf-8").splitlines()]
    ma = "\n".join(dong)
    assert re.search(r'SC\.ve_km\(t, e, nhom,[^)]*\),[^)]*trung_thoi_diem=ts\.get\("trung_thoi_diem"\)', ma)
    assert 'ts.get("cach_gop") == "mantel_haenszel"' in ma


def test_goi_ky_g4_neu_cach_tinh_va_sap_mo_ho(tmp_path):
    d = tmp_path / "a"
    d.mkdir()
    (d / f"G4_A5_SAP_FINAL_{MA}.md").write_text(_sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow"),
                                                encoding="utf-8", newline="\n")
    x = DGK.g6_chay_duoc_sap(d, MA)
    assert x["ket"] == "CHAY_DUOC" and x["cach_tinh"] == ["trùng thời điểm theo Breslow"]
    assert any("Cách tính SAP định trước: trùng thời điểm theo Breslow" in m for m in DGK._dong_g6_chay_duoc(x))
    (d / f"G4_A5_SAP_FINAL_{MA}.md").write_text(
        _sap(pp4="Hồi quy Cox (HR), trùng thời điểm theo Breslow; trùng thời điểm theo Efron"), encoding="utf-8",
        newline="\n")
    x = DGK.g6_chay_duoc_sap(d, MA)
    assert x["ket"] == "SAP_MO_HO" and x["cach_tinh_mo_ho"]
    md = DGK._dong_g6_chay_duoc(x)
    assert "`SAP_MO_HO`" in md[0] and "sửa trước khi khoá" in "\n".join(md)
