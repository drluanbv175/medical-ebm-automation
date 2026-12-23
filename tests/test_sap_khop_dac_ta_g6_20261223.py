# -*- coding: utf-8 -*-
"""SAP hứa gì thì G6 phải tính đúng cái đó (23/12/2026).

Vì sao: đọc sản phẩm của ba đề tài giả lập như một phản biện thì thấy các cổng vẫn xanh trong khi (1) 48/60 kịch
bản hứa kết cục phụ mà không có biến, phương pháp hay phân tích; (2) mô hình chính ở G6 thiếu hiệp biến SAP §5 đã
khoá; (3) thước đo của estimand khác thước đo của mô hình; (4) SAP §6 chốt gán đa trị mà bản thảo trình ca đầy đủ làm
kết quả chính; (5) SAP §12 in tham số của một phép tính cỡ mẫu khác. Dữ liệu tổng hợp,
không mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CS6  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import gia_lap_bien_the_kho as K  # noqa: E402
import gia_lap_chan_thuc as C  # noqa: E402
import gia_lap_dinh_ky as GL  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import run_g4_auto as R4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import test_dong_bo_xuyen_cong_20261115 as DBX  # noqa: E402
import test_hop_dong_sap_20261123 as HDT  # noqa: E402
from test_g4_quality_gate import _ESTIMAND, _evaluate, _filled_comparative_sap, _fresh_sap, _row  # noqa: E402

_CHUNG = dict(zip(MT.COT, [""] * len(MT.COT)))


def _dong(bien: str, vai: str, kieu: str = "lien_tuc", khai_niem: str = "") -> dict:
    return {**_CHUNG, "muc_tieu": "1", "khai_niem": khai_niem or bien, "vai_tro": vai, "bien": bien, "kieu": kieu}


def _meta(*phu: str, khai: list | None = None) -> dict:
    return {"gate_params": {"G1": {"secondary_outcomes": list(phu)},
                            "G3": {MT.KHOA_KHAI_KET_CUC_PHU: khai} if khai is not None else {}}}


# ─────────────────────────── MT-15: kết cục phụ G1 ↔ biến của ma trận G3 ───────────────────────────
def test_mt15_ket_cuc_phu_khong_co_bien_la_loi_co_bien_hoac_ly_do_thi_dat():
    phu = "Huyết áp tâm thu tại tháng 6"
    thieu = [_dong("kiem_soat", "ket_cuc_chinh", "nhi_phan", "kiểm soát huyết áp")]
    assert [(x["ma"], x["muc"]) for x in MT._mt15(thieu, _meta(phu), "rct")] == [("MT-15", "loi")]
    du = [*thieu, _dong("ha_tt_t6", "ket_cuc_phu", khai_niem="huyết áp tâm thu tháng 6")]
    assert MT._mt15(du, _meta(phu), "rct") == []
    assert MT.doi_chieu_ket_cuc_phu(du, _meta(phu))[0]["bien"] == [("ha_tt_t6", "lien_tuc")]
    ly_do = [{"ket_cuc": phu, "ly_do_khong_phan_tich": "phiếu không ghi trị số huyết áp"}]
    assert MT._mt15(thieu, _meta(phu, khai=ly_do), "rct") == []
    assert MT._mt15(thieu, _meta(phu), "qualitative") == []


def test_mt15_di_qua_cua_kiem_ma_tran(tmp_path):
    d = DBX._de_tai(tmp_path)
    DBX._ghi_bo_bien(d)
    DBX._ghi_ma_tran(d)
    assert "MT-15" not in {x["ma"] for x in MT.kiem(d, DBX.STUDY)["loi"]}
    meta = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    meta["gate_params"].setdefault("G1", {})["secondary_outcomes"] = ["Điểm chất lượng sống"]
    (d / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8", newline="\n")
    kq = MT.kiem(d, DBX.STUDY)
    assert "MT-15" in {x["ma"] for x in kq["loi"]} and kq["trang_thai"] == MT.TRANG_THAI_CHUA_DAT


def test_mt15_pi_khai_bien_khong_co_trong_ma_tran_la_loi():
    khai = [{"ket_cuc": "Tuân thủ tại tháng 6", "bien": ["tuan_thu"], "cach_phan_tich": "tỷ lệ"}]
    vd = MT._mt15([_dong("ha_tt_t6", "ket_cuc_phu")], _meta("Tuân thủ tại tháng 6", khai=khai), "cohort")
    assert vd and vd[0]["muc"] == "loi" and "tuan_thu" in vd[0]["noi_dung"]


def test_bien_ket_cuc_chinh_lap_o_vai_khac_khong_ghep_nham_ket_cuc_phu():
    """Phân tích kinh tế dùng lại kết cục chính làm đơn vị hiệu quả: trùng vài chữ không có nghĩa là kết cục phụ đó."""
    dong = [_dong("kiem_soat_t6", "ket_cuc_chinh", "nhi_phan", "kiểm soát huyết áp tháng 6"),
            _dong("kiem_soat_t6", "ket_cuc_phu", "nhi_phan", "huyết áp tháng 6 (đơn vị hiệu quả)"),
            _dong("ha_tt_t6", "ket_cuc_phu", "lien_tuc", "huyết áp tâm thu tháng 6")]
    dc = MT.doi_chieu_ket_cuc_phu(dong, _meta("Huyết áp tại tháng 6"))
    assert "kiem_soat_t6" not in [b for b, _ in dc[0]["bien"]]


# ─────────────────────────── SAP §2 máy viết ───────────────────────────
def test_dong_ket_cuc_phu_cua_sap_goi_bien_va_cach_phan_tich():
    dc = {"ten": "Huyết áp tâm thu", "bien": [("ha_tt_t6", "lien_tuc")], "cach": "", "ly_do": None,
          "trang_thai": "co_bien"}
    d = R4._dong_ket_cuc_phu("Huyết áp tâm thu", dc, "rct", False)
    assert "`ha_tt_t6`" in d and "hiệu số trung bình kèm KTC 95%" in d and "thăm dò" in d
    assert "hiệu số" not in R4._dong_ket_cuc_phu("Huyết áp tâm thu", dc, "cross_sectional", False)
    khong = {**dc, "bien": [], "trang_thai": "khong_phan_tich", "ly_do": "phiếu không ghi"}
    assert HD.KHONG_PHAN_TICH_RE.search(HD.bo_dau_d(R4._dong_ket_cuc_phu("X", khong, "rct", False)))
    assert "[CẦN" in R4._dong_ket_cuc_phu("X", {**dc, "bien": [], "trang_thai": "chua_co"}, "rct", False)
    assert R4._dong_ket_cuc_phu("X", None, "rct", False) == "X"  # đề tài chưa có ma trận: giữ nguyên chữ G1


@pytest.mark.parametrize("effect, co", [("RR", False), ("MD", False), ("HR", True)])
def test_muc_12_chi_in_p_event_khi_co_mau_theo_log_rank(effect, co):
    """p_event là tham số của công thức log-rank; bộ tính luôn mang mặc định 0,25 trong checkpoint."""
    sap = _fresh_sap(effect_type=effect, sd=10, g3={"n_adjusted": 400, "effect_type": effect, "effect_size": 1.5,
                                                    "p0": 0.2, "p_event": 0.25})
    assert ("p_event" in G4Q._section_body(sap, "§12")) is co


# ─────────────────────────── cổng G4 ───────────────────────────
def test_auto11_ket_cuc_phu_chi_co_ten_thi_phai_xem_lai():
    goc = _filled_comparative_sap()
    dong = next(d for d in goc.splitlines() if d.startswith("- **Kết cục phụ 1:**"))
    assert "chưa nêu biến" not in _row(_evaluate(artifact_text=goc), "G4-AUTO-11")["evidence"]
    ten = _evaluate(artifact_text=goc.replace(dong, "- **Kết cục phụ 1:** Điểm chất lượng sống"), ledger_signed=False,
                    ledger_reason="x")
    assert _row(ten, "G4-AUTO-11")["status"] == "REVIEW"
    assert "Điểm chất lượng sống" in _row(ten, "G4-AUTO-11")["evidence"]
    du = _evaluate(artifact_text=goc.replace(dong, "- **Kết cục phụ 1:** Điểm chất lượng sống — biến `diem_cls`; phân "
                                                   "tích: trung bình từng nhóm"), ledger_signed=False,
                   ledger_reason="x")
    assert "chưa nêu biến" not in _row(du, "G4-AUTO-11")["evidence"]


@pytest.mark.parametrize("estimand, dat", [("Tỷ số nguy cơ", True), ("Hiệu số nguy cơ (risk difference)", False)])
def test_auto15_thuoc_do_estimand_phai_cung_thuoc_do_mo_hinh(estimand, dat):
    est = {**_ESTIMAND, "population_summary_measure": estimand}
    sap = _filled_comparative_sap(estimand=est)
    pp = next(d for d in sap.splitlines() if d.startswith("- **Phương pháp:**"))
    sap = sap.replace(pp, "- **Phương pháp:** Hồi quy Poisson sai số vững, ước lượng tỷ số nguy cơ (RR) kèm KTC 95%  ")
    row = _row(_evaluate(artifact_text=sap, dac_ta={"estimand": est}, ledger_signed=False, ledger_reason="x"),
               "G4-AUTO-15")
    assert (row["status"] == "PASS") is dat, row["evidence"]


@pytest.mark.parametrize("cau, do", [
    ("Hiệu số tỷ lệ (risk difference)", ["RD"]),
    ("Tỷ số nguy cơ (RR); trình bày kèm hiệu số tỷ lệ", ["RR", "RD"]),
    ("Tỷ số nguy cơ tức thời (HR) hiệu chỉnh", ["HR"]),
    ("Tỷ số chênh kèm KTC 95%", ["OR"]),
    ("Tỷ số tỷ suất liều bỏ lỡ", ["IRR"]),
    ("mean difference or median", ["MD"]),  # «or» viết thường là liên từ tiếng Anh, không phải tỷ số chênh
    ("Chỉ số C", []),
])
def test_doc_thuoc_do_hieu_ung(cau, do):
    assert HD.thuoc_do_hieu_ung(cau) == do


# ─────────────────────────── SAP ↔ đặc tả G6 ───────────────────────────
def _hd(*muc2: str, **nd) -> dict:
    return {"noi_dung": {"muc": {"2": {"tieu_de": "KẾT CỤC", "dong": list(muc2)}}, **nd}}


_PHU = "- **Kết cục phụ 1:** Huyết áp tâm thu — biến `ha_tt_t6`; phân tích: trung bình từng nhóm"
_CHINH = {"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "kiem_soat", "group": "nhom", "covariates": ["tuoi"]}}
_BIEN = ["ha_tt_t6", "kiem_soat", "nhom", "tuoi"]


@pytest.mark.parametrize("them, loi", [
    ([], True),
    ([{"id": "P", "vai": "phu", "tham_so": {"outcome": "ha_tt_t6", "group": "nhom"}}], False),
    # có mặt trong mô hình của kết cục khác, hoặc trong Bảng 1 chia nhóm, chưa phải là đã phân tích như kết cục
    ([{"id": "P", "vai": "phu",
       "tham_so": {"outcome": "kiem_soat", "group": "nhom", "covariates": ["ha_tt_t6"]}}], True),
    ([{"id": "P", "vai": "phu", "tham_so": {"outcome": "kiem_soat", "group": "nhom", "vars": ["ha_tt_t6"]}}], True),
    ([{"id": "P", "vai": "phu", "chua_tu_dong": "ha_tt_t6: thống kê viên làm tay"}], False),
])
def test_ket_cuc_phu_sap_hua_thi_dac_ta_phai_tinh(them, loi):
    assert bool(HD.kiem_ket_cuc_phu_sap([_CHINH, *them], _hd(_PHU), _BIEN)) is loi


def test_ket_cuc_phu_khong_phan_tich_co_ly_do_va_de_tai_mo_ta():
    khong = "- **Kết cục phụ 1:** `ha_tt_t6` — KHÔNG phân tích trong đề tài này: phiếu không ghi (PI chốt ở G3)"
    assert HD.kiem_ket_cuc_phu_sap([_CHINH], _hd(khong), _BIEN) == []
    mo_ta = {"id": "MT1", "vai": "chinh", "tham_so": {"ty_le": ["kiem_soat"]}}  # Bảng 1 mô tả mọi biến
    assert HD.kiem_ket_cuc_phu_sap([mo_ta], _hd(_PHU), _BIEN) == []
    chon = {"id": "MT1", "vai": "chinh", "tham_so": {"ty_le": ["kiem_soat"], "vars": ["tuoi"]}}
    assert HD.kiem_ket_cuc_phu_sap([chon], _hd(_PHU), _BIEN)


def test_mo_hinh_cau_truc_da_phan_tich_diem_thang_do_cua_ket_cuc():
    """PLS-SEM chạy trên các chỉ báo; SAP §2 gọi kết cục bằng điểm trung bình thang đo (biến tính sẵn, không nằm trong
    mô hình đo lường). Kịch bản giả lập PLS-SEM từng bị từ chối đặc tả vì điểm đó «không có mặt»."""
    dong = ("- **Kết cục chính:** Tuân thủ điều trị — biến `diem_tt`",
            "- **Kết cục phụ 1:** Hệ số đường dẫn, biến `diem_tt`, `gt_1`; phân tích: hệ số đường dẫn")
    pls = {"id": "MT1", "vai": "chinh", "tham_so": {"pls_sem": "pls_pm", "bootstrap_pls": 5000}}
    khoi = {"do_luong": {"TT": ["tt_1", "tt_2"], "GT": ["gt_1"]}}
    khai = ["diem_tt", "gt_1", "tt_1", "tt_2", "ha_tt_t6"]
    assert HD.kiem_ket_cuc_phu_sap([pls], _hd(*dong, pls_sem=khoi), khai) == []
    # biến khác không thuộc mô hình thì vẫn là chưa phân tích; phép tính khác PLS-SEM không được miễn
    assert HD.kiem_ket_cuc_phu_sap([pls], _hd(dong[0], _PHU, pls_sem=khoi), khai)
    khac = {"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "ha_tt_t6", "group": "gt_1"}}
    assert HD.kiem_ket_cuc_phu_sap([khac], _hd(*dong), khai)


def test_hiep_bien_sap_da_khoa_thieu_o_mo_hinh_chinh_la_loi_thua_la_canh_bao():
    hd = _hd(phan_tich_chinh={"bien_doc_lap": ["nhom", "tuoi", "gioi"]})
    loi, canh = HD.kiem_hiep_bien_sap([_CHINH], hd)
    assert len(loi) == 1 and "gioi" in loi[0] and canh == []
    du = {**_CHINH, "tham_so": {**_CHINH["tham_so"], "covariates": ["tuoi", "gioi", "bmi"]}}
    loi, canh = HD.kiem_hiep_bien_sap([du], hd)
    assert loi == [] and len(canh) == 1 and "bmi" in canh[0]


def test_kiem_dac_ta_chan_ca_hai_loai_lech(tmp_path, monkeypatch):
    """Đi qua đúng cửa `chay_sap_g6 kiem`: SAP khoá thêm một kết cục phụ và một hiệp biến mà đặc tả không có."""
    sap = HDT._sap().replace("- **Kết cục phụ 1:** Nhập viện do xuất huyết",
                             "- **Kết cục phụ 1:** Nhập viện — biến `nhap_vien`; phân tích: tỷ lệ từng nhóm")
    sap = sap.replace("`tuoi` (Tuổi)", "`tuoi` (Tuổi), `gioi` (Giới)")
    d = HDT._thu_muc(tmp_path, sap)
    assert HD.ghi(HDT.MA, d)[0] == 0
    monkeypatch.setattr(CS6, "_bien_da_khai", lambda _d: {"nhap_vien", "nhom_ca", "nsaid_30", "tuoi", "gioi", "bo"})
    loi = CS6.kiem_dac_ta(d, HDT._dac_ta(d, HDT._CHINH))["loi"]
    assert any("SAP §2" in x and "nhap_vien" in x for x in loi), loi
    assert any("SAP §5" in x and "gioi" in x for x in loi), loi


# ─────────────────────────── gán đa trị là kết quả chính khi SAP chốt ───────────────────────────
_SAP_MI = {"noi_dung": {"du_lieu_thieu": {"chien_luoc": "Multiple Imputation (MI, m=20)", "phuong_phap": "mi", "m": 20,
                                          "m_toi_thieu": False, "phan_tich_chinh": "mi"}}}


@pytest.mark.parametrize("ts, loi", [
    ({"outcome": "y", "group": "g"}, True),
    ({"outcome": "y", "group": "g", "n_imputations": 20}, False),
    ({"loai_dac_thu": "du_bao", "outcome": "y"}, False),
    ({"ty_le": ["y"]}, False),
])
def test_sap_chot_gan_da_tri_thi_phan_tich_chinh_phai_khai_so_bo_gan(ts, loi):
    ra = CS6.kiem_du_lieu_thieu_sap([{"id": "MT1", "vai": "chinh", "tham_so": ts}], _SAP_MI)
    assert bool(ra) is loi
    assert CS6.kiem_du_lieu_thieu_sap([{"id": "DN", "vai": "do_nhay", "tham_so": ts}], _SAP_MI) == []


def test_ban_thao_khong_co_o_thieu_thi_mo_hinh_tren_moi_quan_sat_la_ket_qua_chinh():
    dt = {"outcome": "y", "group": "g", "covariates": ["tuoi"], "n_imputations": 20, "outcome_type": "poisson_pr"}
    sap = {"phuong_phap_chinh": "Hồi quy Poisson sai số vững → RR"}
    tt = {"dac_ta_phan_tich": {"outcome": "y", "group": "g"}, "poisson_pr": {"model": "poisson_pr"},
          "multiple_imputation": {"skipped": True, "khong_co_o_thieu": True, "reason": "Không có dữ liệu thiếu"}}
    assert G7._phan_tich_chinh_g6(tt, dt, sap) == "poisson_pr"
    # bỏ qua vì lý do khác thì phân tích chính vẫn là gán đa trị: bản thảo để ô chờ, ca đầy đủ không đứng thay
    tt["multiple_imputation"] = {"skipped": True, "reason": "lý do khác"}
    assert G7._phan_tich_chinh_g6(tt, dt, sap) == "mi"


def test_gan_da_tri_khong_co_o_thieu_mang_co_may_doc():
    import pandas as pd
    import run_stats_analysis as RSA

    df = pd.DataFrame({"y": [0, 1] * 10, "g": [0, 0, 1, 1] * 5, "tuoi": range(20)})
    ra = RSA.multiple_imputation_model(df, "y", "g", ["tuoi"], "binary", 20)
    assert ra["skipped"] and ra["khong_co_o_thieu"] is True
    assert "khong_co_o_thieu" not in RSA.multiple_imputation_model(df, "y", "g", ["tuoi"], "binary", 0)


# ─────────────────────────── bộ giả lập soạn đặc tả đúng SAP ───────────────────────────
def test_gia_lap_soan_phan_tich_cho_ket_cuc_phu_theo_phep_so_sanh_chinh():
    bs = {"bo_bien": [(b,) for b in _BIEN], "ma_tran": [("1", "huyết áp", "ket_cuc_phu", "ha_tt_t6", "lien_tuc")]}
    ts = {**_CHINH["tham_so"], "loc": "du == 1", "n_imputations": 20, "bien_co_hiem": "firth"}
    ra = TV.TronVong._dac_ta_ket_cuc_phu(ts, [{**_CHINH, "tham_so": ts}], _hd(_PHU), bs)
    assert [(x["id"], x["vai"], x["sap_neo"]) for x in ra] == [("KP_ha_tt_t6", "phu", "Huyết áp tâm thu")]
    assert ra[0]["tham_so"] == {"outcome": "ha_tt_t6", "outcome_type": "continuous", "group": "nhom",
                                "covariates": ["tuoi"], "loc": "du == 1", "n_imputations": 20}
    assert TV.TronVong._dac_ta_ket_cuc_phu({"loai_dac_thu": "du_bao", "outcome": "y"}, [], _hd(_PHU), bs) == []
    assert TV.TronVong._dac_ta_ket_cuc_phu(ts, [_CHINH, *ra], _hd(_PHU), bs) == []


def _moi_kich_ban() -> dict:
    tat = {kb["thiet_ke"]: kb for kb in GL.KICH_BAN.values()}
    tat.update({i: K.kich_ban_kho()[m] for m, i in K.danh_sach()})
    tat.update({i: C.kich_ban_chan_thuc()[m] for m, i in C.danh_sach()})
    return tat


def test_moi_kich_ban_gia_lap_khai_du_ket_cuc_phu():
    loi = {}
    for ten, kb in _moi_kich_ban().items():
        kb = GL.khai_ket_cuc_phu(kb)
        dong = [dict(zip(MT.COT, [*map(str, r), *[""] * 9])) for r in (kb.get("bien_so") or {}).get("ma_tran") or ()]
        vd = MT._mt15(dong, {"gate_params": kb["pi"]}, kb["thiet_ke"]) if dong else []
        if vd:
            loi[ten] = [x["noi_dung"] for x in vd]
    assert loi == {}


def test_kich_ban_chan_thuc_dua_du_hiep_bien_sap_vao_mo_hinh():
    kb = C.kich_ban_chan_thuc()
    for ma, bien in (("rct_chan_thuc", {"ha_tt_nen", "dtd"}), ("cohort_chan_thuc", {"nga_12t"})):
        k = next(kb[m] for m, i in C.danh_sach() if i == ma)
        chinh = next(p for p in k["ho_so_tron_vong"]["g6"] if p["vai"] == "chinh")["tham_so"]
        hiep = {r[3] for r in k["bien_so"]["ma_tran"] if r[2] == "hiep_bien"}
        assert bien <= hiep <= set(chinh["covariates"]) | {chinh["group"]}


# ══════════════════════════════════════════════════════════════════ gán đa trị: biến phụ trợ và lời văn theo SAP
def _hd_gan(*dong2):
    return {"noi_dung": {"muc": {"2": {"dong": list(dong2)}, "6": {"dong": [
        "- **Biến đưa vào mô hình imputation:** `kiem_soat`, `nhom`, `tuoi`, `gioi`"]}}}}


def _pt(ma, vai, **ts):
    return {"id": ma, "vai": vai, "tham_so": {"group": "nhom", "n_imputations": 20, **ts}}


def test_dien_bien_phu_tro_gan_theo_sap():
    bien = {"kiem_soat", "nhom", "tuoi", "gioi", "ha_tt_t6"}
    ds = [_pt("C", "chinh", outcome="kiem_soat", covariates=["tuoi", "gioi"]),
          _pt("THO", "do_nhay", outcome="kiem_soat"),
          _pt("KP", "phu", outcome="ha_tt_t6", covariates=["tuoi", "gioi"]),
          _pt("NU", "nhom_con", outcome="kiem_soat", covariates=["tuoi"], loc="gioi == 0"),
          _pt("CDD", "do_nhay", outcome="kiem_soat", n_imputations=0)]
    assert CS6.kiem_bien_gan_sap(ds, _hd_gan(), bien)
    assert CS6.dien_bien_phu_tro_gan(ds, _hd_gan(), bien) == ["THO", "KP"]
    assert {pt["id"]: pt["tham_so"].get("bien_phu_tro_gan") for pt in ds} == {
        "C": None, "THO": ["tuoi", "gioi"], "KP": ["kiem_soat"], "NU": None, "CDD": None}
    assert CS6.kiem_bien_gan_sap(ds, _hd_gan(), bien) == []
    # đã khai tay thì không ghi đè
    tay = [ds[0], _pt("THO", "do_nhay", outcome="kiem_soat", bien_phu_tro_gan=["tuoi"])]
    assert CS6.dien_bien_phu_tro_gan(tay, _hd_gan(), bien) == [] and CS6.kiem_bien_gan_sap(tay, _hd_gan(), bien)


def test_loi_van_ket_cuc_phu_khong_phan_tich_chep_tu_sap(monkeypatch, tmp_path):
    tv = TV.TronVong.__new__(TV.TronVong)
    tv.out, tv.study = tmp_path, "ZZCANARY-X"
    monkeypatch.setattr(HD, "doc", lambda *_a: (_hd_gan(
        "- **Kết cục phụ 1:** Huyết áp tâm thu. Biến `ha_tt_t6`; phân tích: hiệu số trung bình",
        "- **Kết cục phụ 2:** Tuân thủ. KHÔNG phân tích trong đề tài này: phiếu không hỏi (PI chốt ở G3) *(điền sẵn)*"),
        []))
    cau = tv._kc_phu_khong_phan_tich()
    assert "Tuân thủ: phiếu không hỏi" in cau and "Huyết áp" not in cau and "PI chốt" not in cau
    monkeypatch.setattr(HD, "doc", lambda *_a: (_hd_gan("- **Kết cục phụ 1:** Biến `ha_tt_t6`; phân tích: x"), []))
    assert "Mọi kết cục phụ định trước đều đã được phân tích" in tv._kc_phu_khong_phan_tich()
