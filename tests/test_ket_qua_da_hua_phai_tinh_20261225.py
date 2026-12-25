# -*- coding: utf-8 -*-
"""25/12/2026 — điều kế hoạch phân tích đã hứa thì đặc tả phải tính và bài phải in.

Đọc bài thử nghiệm thí điểm giả lập như người phản biện: SAP hứa báo biến cố bất lợi và huyết áp trung bình của từng
nhóm, đặc tả không có phân tích nào, bài không có con số nào mà mọi cổng vẫn qua; «đủ dữ liệu mọi biến 25/60» trong khi
mỗi tỷ lệ có mẫu số riêng. Số dựng tay, không PII."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chay_sap_g6 as CS  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KC  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import test_hop_dong_sap_20261123 as HDT  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

KHAI = {"nhom", "dat_t6", "ha_tt_t6", "bien_co_bat_loi", "tuoi"}


def _hd(**muc) -> dict:
    """Hợp đồng SAP tối thiểu: {số mục: các dòng} ⇒ khuôn `noi_dung.muc` mà mọi hàm đọc."""
    than = "\n\n".join(f"## §{so[1:]}. Mục {so[1:]}\n" + "\n".join(d) for so, d in muc.items())
    return {"noi_dung": HD.rut_noi_dung(than)}


SAP15 = _hd(m15=["- **Biến tổn hại theo dõi:** `bien_co_bat_loi` (số và tỷ lệ theo nhóm); `statsmodels`"])
CHINH = {"id": "KC", "vai": "chinh", "tham_so": {"outcome": "dat_t6", "group": "nhom", "covariates": ["tuoi"]}}


def test_ton_hai_da_hua_ma_khong_phan_tich_thi_loi():
    loi = HD.kiem_ton_hai_sap([CHINH], SAP15, KHAI)
    assert len(loi) == 1 and "SAP §15" in loi[0] and "bien_co_bat_loi" in loi[0], loi


@pytest.mark.parametrize("them", [
    {"id": "TH", "vai": "phu", "tham_so": {"ty_le": ["bien_co_bat_loi"], "loc": "nhom == 1"}},
    {"id": "TH", "vai": "phu", "chua_tu_dong": "tác hại hiếm, thống kê viên đếm tay biến bien_co_bat_loi"}])
def test_ton_hai_co_phan_tich_hoac_khai_lam_tay_thi_qua(them):
    assert HD.kiem_ton_hai_sap([CHINH, them], SAP15, KHAI) == []


def test_ton_hai_chi_dung_lam_hiep_bien_thi_van_loi():
    ds = [{**CHINH, "tham_so": {**CHINH["tham_so"], "covariates": ["tuoi", "bien_co_bat_loi"]}}]
    assert len(HD.kiem_ton_hai_sap(ds, SAP15, KHAI)) == 1


def test_ton_hai_nhac_o_hai_muc_chi_bao_mot_lan():
    hd = _hd(m3=["- **Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu):** `bien_co_bat_loi`"],
             m15=["- **Biến tổn hại theo dõi:** `bien_co_bat_loi`"])
    assert len(HD.kiem_ton_hai_sap([CHINH], hd, KHAI)) == 1
    chi3 = _hd(m3=["- **Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu):** `bien_co_bat_loi`"])
    assert "SAP §3" in HD.kiem_ton_hai_sap([CHINH], chi3, KHAI)[0]


def test_cua_kiem_dac_ta_hoi_ca_ton_hai(tmp_path, monkeypatch):
    """Đi qua đúng cửa `chay_sap_g6 kiem`: luật viết đúng mà không nối vào cửa thì đặc tả thiếu tác hại vẫn qua."""
    sap = HDT._sap().replace("### §4 PHÂN TÍCH CHÍNH", "- **Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu):** "
                             "`bien_co_bat_loi`\n\n### §4 PHÂN TÍCH CHÍNH")
    d = HDT._thu_muc(tmp_path, sap)
    assert HD.ghi(HDT.MA, d)[0] == 0
    monkeypatch.setattr(CS, "_bien_da_khai", lambda _d: {"bien_co_bat_loi", "nhom_ca", "nsaid_30", "tuoi", "gioi"})
    loi = CS.kiem_dac_ta(d, HDT._dac_ta(d, HDT._CHINH))["loi"]
    assert any("hứa báo tác hại (biến bien_co_bat_loi)" in x for x in loi), loi


def test_ket_cuc_phu_da_roi_bang_mot_thi_phai_co_phan_tich():
    """Kết cục không còn đứng ở Bảng 1, nên đề tài mô tả không khai `vars` không còn «tự có» kết cục phụ ở đó."""
    hd = _hd(m2=["- **Kết cục phụ 1:** Huyết áp tâm thu tháng 6. Biến `ha_tt_t6`; phân tích: trung bình"])
    ds = [{"id": "KC", "vai": "chinh", "tham_so": {"ty_le": ["dat_t6"]}}]
    assert HD.kiem_ket_cuc_phu_sap(ds, hd, KHAI) == []
    loi = HD.kiem_ket_cuc_phu_sap(ds, hd, KHAI, ngoai_bang1={"ha_tt_t6"})
    assert len(loi) == 1 and "ha_tt_t6" in loi[0]
    mo_ta = {"id": "MT", "vai": "phu", "tham_so": {"ty_le": ["dat_t6"], "vars": ["ha_tt_t6"]}}
    assert HD.kiem_ket_cuc_phu_sap([*ds, mo_ta], hd, KHAI, ngoai_bang1={"ha_tt_t6"}) == []


def test_ai_giu_trinh_tu_phai_khai_truoc_ket_qua():
    assert {"allocation_access_control", "allocation_access"} <= set(G7.KHOA_DAC_TA_BAN_THAO)


@pytest.mark.parametrize("loai", ["truoc_sau", "nhi_thuc_am", "giai_thua"])
def test_thiet_ke_dac_thu_ke_nguoi_thieu_theo_tung_bien(loai):
    tt = {"loai_dac_thu": loai, "n_total": 120, "n_loai_thieu": 22, "thieu_theo_bien": {"truoc": 0, "sau": 22}}
    cau = G7._dong_thieu_dac_thu(tt, {})[0]
    assert "vì thiếu dữ liệu: 22; biến thiếu: `sau` (22 người); `truoc` không thiếu" in cau
    assert KC._tim(TB.THIEU_TUNG_BIEN, [(1, cau)]) is not None, "K18 phải đọc được câu này (STROBE 14b)"
    assert G7._dong_thieu_dac_thu({**tt, "n_loai_thieu": 0}, {})[0].startswith("Không người nào thiếu dữ liệu")
    nhieu = G7._dong_thieu_dac_thu({**tt, "thieu_theo_bien": {"sau": 22, "a": 0, "b": 0, "c": 0, "d": 0}}, {})[0]
    assert "(22 người); các biến còn lại không thiếu" in nhieu


def _tom_pls(**tk):
    return {"n_total": 203, "loai_phan_tich": "pls_sem", "table1": {}, "pls_sem": {"trinh_bay_md": [], "thong_ke_tap": {
        "n_sau_loc": 219, "n_phan_tich": 203, "cach_xu_ly_thieu": "listwise",
        "thieu_theo_chi_bao": {"gt_1": 0, "gt_3": 8, "tt_3": 6}, **tk}}}


def test_pls_sem_ke_so_nguoi_thieu_tung_chi_bao():
    """25/12/2026 (lượt có R): bài PLS-SEM chỉ có «loại khỏi phân tích 16 người» ở sơ đồ luồng, STROBE 14b trống."""
    tt = _tom_pls()
    kq = G7.dung_ket_qua_tu_g6({"hop_le": True, "tom_tat": tt, "nguon": "x", "van_ban": json.dumps(tt)})
    cau = next((x for x in kq.get("s1") or [] if "chỉ báo" in x), "")
    assert "`gt_3` (8 người) · `tt_3` (6 người); các chỉ báo còn lại không thiếu; 203/219 người đủ mọi" in cau, kq
    assert KC._tim(TB.THIEU_TUNG_BIEN, [(1, cau)]) is not None, "K18 phải đọc được câu này (STROBE 14b)"
    gan = G7._dong_thieu_pls(_tom_pls(cach_xu_ly_thieu="trung_binh", n_phan_tich=219))[0]
    assert "thay bằng trung bình của chỉ báo nên không ai bị loại" in gan and "219/219" not in gan
    du = G7._dong_thieu_pls(_tom_pls(thieu_theo_chi_bao={"gt_1": 0}, n_phan_tich=219))[0]
    assert du.startswith("Không người nào thiếu chỉ báo nào của mô hình trong số 219 người")
    assert KC._tim(TB.THIEU_TUNG_BIEN, [(1, du)]) is not None
    assert G7._dong_thieu_pls({"n_total": 5}) == []


TY_LE = {"n_total": 60, "ty_le": [{"cot": "tuan_thu", "n": 30, "co": 25}, {"cot": "con_theo_doi", "n": 60, "co": 52}],
         "dac_ta_phan_tich": {"ty_le": ["tuan_thu", "con_theo_doi"]},
         "missing_data": {"n_total": 60, "bien_phan_tich": {"n_complete_cases": 25, "pct_complete": 41.7}}}


def test_moi_ty_le_noi_mau_so_rieng():
    assert G7._mau_so_tung_ty_le_g6(TY_LE) == [("tuan_thu", 30), ("con_theo_doi", 60)]
    assert G7._thieu_du_lieu_g6(TY_LE) is None, "một con số chung cho mọi biến không nói đúng điều gì"


def test_ban_thao_in_cau_mau_so_thay_cau_du_du_lieu():
    tt = {**TY_LE, "ty_le": [{**r, "so_su_kien": r["co"], "ty_le": r["co"] / r["n"], "CI_95": [0.5, 0.95]}
                             for r in TY_LE["ty_le"]]}
    kq = G7.dung_ket_qua_tu_g6({"hop_le": True, "nguon": "G6_analysis_summary.json", "tom_tat": tt,
                                "van_ban": json.dumps(tt)}, sap={"du_lieu_thieu": "Gán đa trị m = 20"})
    s1 = "\n".join(kq["s1"])
    assert ("Số người có dữ liệu của từng chỉ số: `tuan_thu` 30/60; `con_theo_doi` 60/60; mỗi tỷ lệ tính trên đúng số "
            "người có dữ liệu, không dùng giá trị gán") in s1
    assert "Đủ dữ liệu mọi biến phân tích" not in s1


def test_cung_mau_so_hoac_co_ket_cuc_thi_giu_cau_chung():
    cung = {**TY_LE, "ty_le": [{**r, "n": 60} for r in TY_LE["ty_le"]]}
    assert G7._mau_so_tung_ty_le_g6(cung) == [] and G7._thieu_du_lieu_g6(cung)["n_complete_cases"] == 25
    mo_hinh = {**TY_LE, "dac_ta_phan_tich": {"outcome": "dat_t6", "ty_le": ["tuan_thu"]}}
    assert G7._mau_so_tung_ty_le_g6(mo_hinh) == []


def _tt_mo_ta(**doi) -> dict:
    return {"ty_le": [{"cot": "dat_t6", "n": 30, "co": 12}], "dac_ta_phan_tich": {"ty_le": ["dat_t6"], "vars": ["ha"]},
            "table1": {"tu_khai": True, "n_per_group": {"Tổng": 30}, "rows": [
                {"variable": "ha", "type": "continuous", "gia_tri": {"Tổng": "134.90 ± 12.30"}, "n_thieu": 6}]}, **doi}


def test_so_do_cua_tung_nhom_duoc_in():
    cau = G7._dong_mo_ta_bien_g6(_tt_mo_ta())
    assert len(cau) == 1 and "Mô tả `ha`: 134.90 ± 12.30 (trung bình ± độ lệch chuẩn; n = 30" in cau[0]
    assert "trong đó 6 người thiếu số đo" in cau[0]


@pytest.mark.parametrize("doi", [{"ty_le": []}, {"dac_ta_phan_tich": {"group": "nhom"}},
                                 {"table1": {**_tt_mo_ta()["table1"], "tu_khai": False}}])
def test_bang_dac_diem_luc_vao_khong_bi_in_lai_thanh_ket_qua(doi):
    assert G7._dong_mo_ta_bien_g6(_tt_mo_ta(**doi)) == []


def test_tom_tat_ghi_bien_cua_bang_do_dac_ta_khai():
    """Bản thảo chỉ in lại số đo khi biến của bảng do đặc tả khai; dấu ấy phải theo bảng vào tóm tắt G6."""
    t1 = {"groups": ["Tổng"], "n_per_group": {"Tổng": 30}, "rows": []}
    assert RSA.bang1_cho_tom_tat({**t1, "tu_khai": True})["tu_khai"] is True
    assert "tu_khai" not in RSA.bang1_cho_tom_tat(t1)


def test_cau_trinh_bay_cua_ke_hoach_toi_ban_thao(tmp_path, monkeypatch):
    """PRISMA 2020 mục 13c: cách trình bày kết quả từng nghiên cứu khoá ở SAP §4, bản thảo chỉ đọc §3."""
    hd = _hd(m3=["- **Biến mô tả:** `nam`, `co_mau`", "- Bảng đặc điểm từng nghiên cứu, PRISMA 2020"],
             m4=["- **Trình bày:** biểu đồ rừng + bảng ước lượng, 95%CI và p-value"])
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda _od, _ma: hd)
    trinh_bay = G7._du_kien_tong_quan_g7(tmp_path, "ZZTHU")["trinh_bay"]
    assert trinh_bay[0] == "biểu đồ rừng kèm bảng ước lượng, KTC 95% và giá trị p"
    assert "Bảng đặc điểm từng nghiên cứu" in trinh_bay and not any("co_mau" in x for x in trinh_bay)


def test_mot_ty_le_o_phan_tich_phu_khong_can_hinh(tmp_path):
    def nap(*_a, **_k):
        raise AssertionError("không cần đọc dữ liệu")

    pt = {"id": "TH", "vai": "phu", "tham_so": {"ty_le": ["bien_co_bat_loi"]}}
    ra = HG.hinh_cua_phan_tich("ZZTHU", pt, tmp_path, nap)
    assert [x["trang_thai"] for x in ra] == ["KHONG_CAN"] and "câu văn đã nêu" in ra[0]["ly_do"]
