# -*- coding: utf-8 -*-
"""Bản thảo G7 có ĐỦ và ĐÚNG mọi phân tích mà SAP cam kết, G6 đã chạy (22/12/2026).

Diễn tập hai đề tài cắt ngang bằng dữ liệu tổng hợp tới G7 lộ một họ lỗi: G6 có số thật mà bản thảo bỏ trống, bỏ im
hoặc in khác nghĩa. Mỗi test dưới đây khoá một lỗi đã gặp, đi qua đường sinh thật (tệp G6 trên đĩa ⇒ bộ dựng ⇒ cổng):
  • 19 loại phân tích bổ sung và phân tích nhân tố in «chưa có thông tin» ⇒ mỗi loại một khối, bảng khối phủ đúng danh
    sách loại của G6;
  • phân tích mô tả và phân nhóm (không phải gộp) không có chỗ trong bản thảo ⇒ có mục, và G7-AUTO-08 chặn khi
    thiếu/thừa/lặp;
  • phân tích phụ khai gán đa trị chỉ in ca đầy đủ ⇒ bảng gán đa trị là ước lượng, ca đầy đủ đi kèm;
  • quy tắc giảm tham số khi ít biến cố (EPV) chỉ nằm ở chỉ mục ⇒ câu báo cáo đi vào bản thảo;
  • SAP cấm trình bày hệ số biến điều chỉnh ⇒ bảng chỉ còn phơi nhiễm và câu nêu tập biến;
  • tên biến máy ⇒ nhãn từ điển; Bảng 1 nói mức nào được đếm, đếm trên cả cột;
  • «0 tổng quan hệ thống», «đủ dữ liệu 0/385», bù thất lạc 0 % bị hỏi lại, dấu vết sổ nội bộ.

Mẫu G6 ở `fixtures/g7_khoi_bo_sung/` sinh bằng bộ máy thật trên DỮ LIỆU TỔNG HỢP — không phải kết quả nghiên cứu,
không PII.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g7_quality_gate as G7Q  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import phan_tich_sap_bo_sung as PSB  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_g7_tu_dien_ket_qua_g6_20261115 import SHA, _ghi, _ghi_tom_tat, _manifest, _tom_tat_nhi_phan  # noqa: E402

from tests import _so_cai_g4_thu as _SC4  # noqa: E402

MAU = json.loads((ROOT / "tests/fixtures/g7_khoi_bo_sung/mau_g6_tong_hop.json").read_text(encoding="utf-8"))
PP = {"model": "poisson_robust_hc0", "n": 287, "n_bien_co": 110, "results": [
    {"variable": "nhom", "PR_adj": 1.1046, "CI_95": [1.0211, 1.1949], "p": 0.0132},
    {"variable": "tuoi", "PR_adj": 1.0213, "CI_95": [0.9871, 1.0567], "p": 0.2251}]}
MI = {"model": "poisson_hc0_mi", "n_imputations": 20, "n_total": 385, "n_missing_rows": 98, "results": [
    {"variable": "nhom", "PR_adj": 1.1312, "CI_95": [1.0721, 1.1998], "p": 0.0004},
    {"variable": "tuoi", "PR_adj": 1.0342, "CI_95": [0.9911, 1.0791], "p": 0.1217}]}


def _de_tai(tmp_path: Path, dac_ta: list, sap: str = "# SAP\n") -> Path:
    out = tmp_path / "exports" / "THU"
    _manifest(out)
    _ghi_tom_tat(out, _tom_tat_nhi_phan())
    p = _ghi(out / "G4_A5_SAP_FINAL_THU.md", sap)
    _SC4.ghi(out)
    _ghi(out / "G6_DAC_TA_SAP.json", json.dumps(
        {"nguon_sap": p.name, "sha256_sap": hashlib.sha256(p.read_bytes()).hexdigest(), "phan_tich": dac_ta},
        ensure_ascii=False))
    return out


def _da_chay(out: Path, dac_ta: list, tom_tat: dict, **them) -> None:
    """Tóm tắt riêng của từng phân tích + chỉ mục «đã chạy» như chay_sap_g6 ghi."""
    for ma, tt in tom_tat.items():
        _ghi_tom_tat(out, tt, f"G6_{ma}_analysis_summary.json")
    _ghi(out / G7.TEP_SAP_KET_QUA_G6, json.dumps(
        {"study": "THU", "du_lieu_khoa": {"tep": "x.csv", "sha256": SHA}, "phan_tich": [
            {**{k: x[k] for k in ("id", "vai", "sap_muc", "mo_ta") if k in x}, "trang_thai": "DA_CHAY",
             "gate": f"G6_{x['id']}", **them.get(x["id"], {})} for x in dac_ta if x["id"] in tom_tat]},
        ensure_ascii=False))


def _tt(**de) -> dict:
    return _tom_tat_nhi_phan(primary_outcome=None, multivariate=None, multiple_imputation=None, table1=None, **de)


# ───────────────────────────────── 19 loại phân tích bổ sung + phân tích nhân tố ─────────────────────────────────
def test_moi_loai_phan_tich_g6_deu_co_khoi_ban_thao():
    """Thêm một loại ở G6 mà quên khối ở G7 ⇒ đỏ ngay ở đây, không đợi tới lúc đọc bản thảo."""
    assert set(G7.KHOI_BO_SUNG_G7) == set(PSB.LOAI)
    assert {re.sub(r"_\d$", "", k) for k in MAU} == set(PSB.LOAI) | {"efa_cfa"}


@pytest.mark.parametrize("ma", sorted(MAU))
def test_khoi_moi_loai_co_so_that_va_tu_kiem_sach(tmp_path, ma):
    dt = [{"id": "X", "vai": "phu", "sap_muc": "§5", "mo_ta": "mục thử", "tham_so": {}}]
    out = _de_tai(tmp_path, dt)
    _da_chay(out, dt, {"X": _tt(**MAU[ma])})
    text = "\n".join(G7.dung_ket_cuc_phu_g6(out))
    assert f"`G6_X_analysis_summary.json`, n = {G7.hien_so_g6(G7._so_g6(MAU[ma]['n_total']))}" in text
    assert re.search(r"\d+,\d+", text.split("n = ", 1)[1]), "khối phải mang số của G6"
    assert "⟦" not in text and "tự kiểm" not in text and "None" not in text
    assert "[CẦN" not in text.replace(G7.NHAN_DOI_CHIEU_G6, ""), text


def test_canh_bao_cua_r_thanh_o_cho_thong_ke_vien(tmp_path):
    dt = [{"id": "X", "vai": "phu", "sap_muc": "§5", "tham_so": {}}]
    out = _de_tai(tmp_path, dt)
    mau = json.loads(json.dumps(MAU["efa_cfa"]))
    mau["nhan_to"]["canh_bao_r"] = [{"khoi": "efa", "thong_diep": "An ultra-Heywood case was detected."}]
    _da_chay(out, dt, {"X": _tt(**mau)})
    text = "\n".join(G7.dung_ket_cuc_phu_g6(out))
    assert "[CẦN THỐNG KÊ VIÊN — phần mềm R cảnh báo: efa: An ultra-Heywood case was detected." in text


def test_khoi_sai_mot_so_thi_bo_ca_khoi(tmp_path, monkeypatch):
    """Tự kiểm vẫn bắt số bịa trong khối mới, kể cả tỷ lệ in phần trăm."""
    dt = [{"id": "X", "vai": "phu", "sap_muc": "§5", "tham_so": {}}]
    out = _de_tai(tmp_path, dt)
    _da_chay(out, dt, {"X": _tt(**MAU["ty_le_khau"])})
    monkeypatch.setattr(G7, "_pt_g6", lambda v: "0.123456⟦%⟧")
    text = "\n".join(G7.dung_ket_cuc_phu_g6(out))
    assert "tự kiểm" in text and "12,3%" not in text


@pytest.mark.parametrize("nguyen_van, in_ra", [
    ("0.38961⟦%⟧", "39,0%"), ("0.342⟦p⟧–0.4391⟦%⟧", "34,2–43,9%"), ("0.0002⟦%⟧", "< 0,1%"), ("0.91234⟦3⟧", "0,912"),
    ("0.0⟦%⟧", "0,0%"), ("15.0⟦0⟧", "15"), ("1.0⟦%⟧", "100,0%")])
def test_dau_in(nguyen_van, in_ra):
    assert G7.hien_so_g6(nguyen_van) == in_ra


def test_tu_kiem_phan_tram_chi_nhan_dung_ty_le_cua_g6():
    vb = json.dumps({"ty_le": 0.38961, "ci": [0.3421, 0.4391]})
    assert G7.kiem_so_trich_g6("39,0% (95% CI 34,2–43,9%)", vb) == []
    assert G7.kiem_so_trich_g6("39,4% (95% CI 34,2–43,9%)", vb) != []


# ───────────────────────────────── vai mô tả, phân nhóm và cổng G7-AUTO-08 ─────────────────────────────────
DT_VAI = [{"id": "MT1_chinh", "vai": "chinh", "sap_muc": "§4", "tham_so": {}},
          {"id": "MO_1", "vai": "mo_ta", "sap_muc": "§3", "mo_ta": "chuỗi phát hiện", "tham_so": {}},
          {"id": "NC_1", "vai": "nhom_con", "sap_muc": "§7", "mo_ta": "nội tiết", "tham_so": {}},
          {"id": "PH_1", "vai": "phu", "sap_muc": "§5", "mo_ta": "phụ", "tham_so": {}}]


def _ban_thao(out: Path) -> str:
    kq = [*(G7.dung_mo_ta_g6(out) or []), *(G7.dung_phan_nhom_g6(out) or []), *(G7.dung_ket_cuc_phu_g6(out) or [])]
    return "## III. KẾT QUẢ\n\n" + "\n".join(kq) + "\n\n## IV. BÀN LUẬN\n\n"


def test_mo_ta_va_phan_nhom_vao_ban_thao_va_cong_dem_du(tmp_path):
    out = _de_tai(tmp_path, DT_VAI)
    _da_chay(out, DT_VAI, {i: _tt(**MAU["ty_le_khau"]) for i in ("MO_1", "NC_1", "PH_1")})
    bt = _ban_thao(out)
    assert "**§2b Kết quả mô tả theo SAP:**" in bt and "**§3b Phân nhóm tiền định (SAP):**" in bt
    r = G7Q.doi_chieu_phan_tich_khac_g6(out, bt)
    assert r["status"] == "PASS" and "3/3" in r["evidence"]
    dong = next(d for d in bt.splitlines() if d.startswith("**`NC_1`**"))
    thieu = G7Q.doi_chieu_phan_tich_khac_g6(out, bt.replace(dong, ""))
    assert thieu["status"] == "BLOCK" and "thiếu: NC_1" in thieu["evidence"]
    thua = G7Q.doi_chieu_phan_tich_khac_g6(out, bt.replace("**`NC_1`**", "**`NC_9`**"))
    assert thua["status"] == "BLOCK" and "NC_9" in thua["evidence"]
    lap = G7Q.doi_chieu_phan_tich_khac_g6(out, bt.replace(dong, f"{dong}\n{dong}"))
    assert lap["status"] == "BLOCK" and "lặp: NC_1" in lap["evidence"]
    # cổng dùng bản GỘP của độ nhạy và các vai còn lại: trạng thái xấu hơn thắng
    assert G7Q.doi_chieu_phan_tich_sap_g6(out, bt.replace(dong, ""))["status"] == "BLOCK"


def test_phan_tich_chua_co_ket_qua_thi_cong_xem_lai_khong_xanh(tmp_path):
    out = _de_tai(tmp_path, DT_VAI)
    _da_chay(out, DT_VAI, {i: _tt(**MAU["ty_le_khau"]) for i in ("MO_1", "PH_1")})
    r = G7Q.doi_chieu_phan_tich_khac_g6(out, _ban_thao(out))
    assert r["status"] == "REVIEW" and "NC_1" in r["evidence"]


def test_chua_chay_sap_g6_thi_khong_ap_dung(tmp_path):
    out = _de_tai(tmp_path, DT_VAI)
    assert G7Q.doi_chieu_phan_tich_khac_g6(out, "## III. KẾT QUẢ\n") is None


def test_cong_g7_noi_phep_doi_chieu_moi_vao_tieu_chi_08():
    import inspect

    assert "do_nhay_g6=doi_chieu_phan_tich_sap_g6(" in inspect.getsource(G7Q).replace("\n", "").replace("  ", "")


# ───────────────────────────────── gán đa trị và quy tắc EPV ở phân tích phụ ─────────────────────────────────
PHU = {"id": "PH", "vai": "phu", "sap_muc": "§6"}
CHUNG = {"n_total": 385, "primary_outcome": None, "multivariate": None, "table1": None, "poisson_pr": PP,
         "dac_ta_phan_tich": {"outcome": "kq", "group": "nhom", "covariates": ["tuoi"]}}


def _phu(tmp_path, tham_so: dict, chi_muc: dict | None = None, sap: str = "# SAP\n", **tt) -> str:
    dt = [{**PHU, "tham_so": {"outcome": "kq", "group": "nhom", **tham_so}}]
    out = _de_tai(tmp_path, dt, sap)
    _da_chay(out, dt, {"PH": _tom_tat_nhi_phan(**{**CHUNG, **tt})}, PH=chi_muc or {})
    return "\n".join(G7.dung_ket_cuc_phu_g6(out))


def test_phu_khai_gan_da_tri_thi_bang_gan_da_tri_la_uoc_luong(tmp_path):
    text = _phu(tmp_path, {"outcome_type": "poisson_pr", "n_imputations": 20}, multiple_imputation=MI)
    assert text.index("1,1312") < text.index("1,1046"), "bảng gán đa trị đứng trước, ca đầy đủ đi kèm để đối chiếu"
    assert "ước lượng của phân tích này theo sap" in text.lower() and "phân tích chính theo sap" not in text.lower()


def test_phu_khong_khai_gan_da_tri_bo_may_bo_qua_thi_khong_sinh_o_cho(tmp_path):
    text = _phu(tmp_path, {}, multiple_imputation={"skipped": "mô hình thứ tự chưa hỗ trợ"})
    assert "1,1046" in text and "[CẦN" not in text.replace(G7.NHAN_DOI_CHIEU_G6, "")


def test_phu_khong_khai_gan_da_tri_ma_g6_co_chay_thi_in_de_doi_chieu(tmp_path):
    text = _phu(tmp_path, {}, multiple_imputation=MI)
    assert text.index("1,1046") < text.index("1,1312") and "để đối chiếu với phân tích ca đầy đủ" in text


EPV = {"so_bien_co_nhom_it_hon": 150, "nguong": 10, "buoc_ap": 1, "epv_cuoi": 10.714285714285714, "dat_nguong": True,
       "cac_buoc": [{"buoc": 0, "so_tham_so": 16, "epv": 9.375},
                    {"buoc": 1, "so_tham_so": 14, "epv": 10.714285714285714, "thay": {"doi_tuong": "doi_tuong_2"},
                     "bo": ["trinh_do"]}]}


def test_quy_tac_epv_chi_co_o_chi_muc_van_vao_ban_thao(tmp_path):
    text = _phu(tmp_path, {}, {"quy_tac_epv": EPV}, multiple_imputation=None)
    assert ("Quy tắc số biến cố trên một tham số (ngưỡng 10): ban đầu 9,4, mô hình dùng 10,7; giảm tham số theo thứ tự "
            "SAP: thay `doi_tuong` bằng `doi_tuong_2`; bỏ `trinh_do`") in text


# ───────────────────────────────── SAP cấm trình bày hệ số biến điều chỉnh ─────────────────────────────────
def test_loc_phoi_nhiem_giu_du_muc_cua_phoi_nhiem_bo_hiep_bien():
    tt = {"dac_ta_phan_tich": {"group": "nhom", "covariates": ["tuoi"]}, "poisson_pr": {"results": [
        {"variable": "nhom_2"}, {"variable": "nhom_3"}, {"variable": "tuoi"}]}}
    kq = G7.loc_phoi_nhiem_g6(tt)
    assert [r["variable"] for r in kq["poisson_pr"]["results"]] == ["nhom_2", "nhom_3"]
    assert kq["bien_dieu_chinh"] == ["tuoi"] and len(tt["poisson_pr"]["results"]) == 3, "không sửa tóm tắt gốc"


def test_loc_phoi_nhiem_khong_thay_phoi_nhiem_thi_giu_nguyen():
    tt = {"dac_ta_phan_tich": {"group": "khac", "covariates": ["tuoi"]}, "poisson_pr": PP}
    assert G7.loc_phoi_nhiem_g6(tt)["poisson_pr"]["results"] == PP["results"]
    khong_hiep_bien = {"dac_ta_phan_tich": {"group": "nhom"}, "poisson_pr": PP}
    assert G7.loc_phoi_nhiem_g6(khong_hiep_bien) is khong_hiep_bien


def test_sap_cam_trinh_bay_bien_dieu_chinh_thi_bang_chi_con_phoi_nhiem(tmp_path, monkeypatch):
    cau = "Chỉ trình bày cOR của phơi nhiễm; KHÔNG trình bày cOR của các biến điều chỉnh"
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda _o, _s: {"noi_dung": {"trinh_bay": [cau]}})
    text = _phu(tmp_path, {}, multiple_imputation=None)
    assert "1,1046" in text and "1,0213" not in text
    assert "Theo SAP bảng chỉ trình bày phơi nhiễm; mô hình hiệu chỉnh theo: `tuoi`" in text


def test_sap_cam_thi_phan_tich_chinh_cung_chi_con_phoi_nhiem(tmp_path):
    tt = _tt(poisson_pr=PP)
    tt["dac_ta_phan_tich"] = {**(tt.get("dac_ta_phan_tich") or {}), "group": "nhom", "covariates": ["tuoi"]}
    out = _de_tai(tmp_path, [])
    _ghi_tom_tat(out, tt)
    g6 = G7.doc_tom_tat_g6_hop_le(out)
    kq = [G7.dung_ket_qua_tu_g6(g6, chi_phoi_nhiem=c) for c in (False, True)]
    assert all(x["da_dung"] for x in kq), kq
    du, gon = ("\n".join(map(str, x["s3"])) for x in kq)
    assert "`tuoi` |" in du and "`tuoi` |" not in gon and "`nhom` |" in gon and "mô hình hiệu chỉnh theo: `tuoi`" in gon


def test_sap_khong_cam_thi_bang_du_bien(tmp_path, monkeypatch):
    monkeypatch.setattr(G7, "_hop_dong_sap", lambda _o, _s: {"noi_dung": {"trinh_bay": ["Trình bày đủ mô hình"]}})
    text = _phu(tmp_path, {}, multiple_imputation=None)
    assert "1,1046" in text and "1,0213" in text and "chỉ trình bày phơi nhiễm" not in text


# ───────────────────────────────── tên biến máy ⇒ nhãn từ điển ─────────────────────────────────
NHAN = {"gioi": {"nhan": "Giới tính", "ma": {"1": "Nam", "2": "Nữ"}}, "tuoi": {"nhan": "Tuổi (năm)", "ma": {}},
        "pk": {"nhan": "Phòng khám", "ma": {"1": "Nội tiết", "2": "Nội chung"}},
        "kq": {"nhan": "Xét nghiệm đủ", "ma": {}}}


@pytest.mark.parametrize("ten, nhan", [
    ("tuoi", "Tuổi (năm)"), ("gioi=2", "Giới tính: Nữ"), ("gioi_2", "Giới tính: Nữ"), ("gioi=2.0", "Giới tính: Nữ"),
    ("tuoi_q_3", "Tuổi (năm), nhóm phân vị thứ 3"), ("tuoi:gioi_2", "Tuổi (năm) × Giới tính: Nữ"),
    ("kq=1", "Xét nghiệm đủ: mức 1"), ("tuoi ≥ 60", "Tuổi (năm) ≥ 60"),
    ("khong_co", None), ("G6_table1.txt", None), ("gioi_9", None), ("12,5", None)])
def test_ten_bien_doc_duoc(ten, nhan):
    assert G7._ten_bien_doc_duoc(ten, NHAN) == nhan


def test_gan_ten_bien_giu_ma_phan_tich_va_ten_tep():
    dong = ["**`kq`** (SAP §3): `G6_X_analysis_summary.json`", "| `gioi_2` | 1,13 |", "Hiệu chỉnh theo `tuoi`, `la`"]
    assert G7.gan_ten_bien(dong, NHAN) == [dong[0], "| Giới tính: Nữ | 1,13 |", "Hiệu chỉnh theo Tuổi (năm), `la`"]
    assert G7.gan_ten_bien(dong, {}) == dong


def test_gan_ten_bien_bang_1_noi_ro_muc_duoc_dem_va_so_thieu():
    bang = ["| `gioi` | 120 (31%) |", "| `pk` | 2,0: 202(52%); 1,0: 183(48%) |", "| `tuoi` | 61,2 ± 9,8 |"]
    ra = G7.gan_ten_bien(bang, NHAN, {"gioi": ("2", 0), "pk": (None, 0), "tuoi": (None, 7)})
    assert ra == ["| Giới tính: Nữ | 120 (31%) |", "| Phòng khám | Nội tiết: 183 (48%); Nội chung: 202 (52%) |",
                  "| Tuổi (năm) (thiếu 7) | 61,2 ± 9,8 |"]


# ───────────────────────────────── câu văn từ dữ kiện đã chốt ─────────────────────────────────
def test_cau_so_nguon_khong_noi_co_khong_tong_quan():
    assert G7.cau_so_nguon_g7(0, 1) == (
        "Lượt tìm tài liệu của nghiên cứu này ghi nhận 1 thử nghiệm ngẫu nhiên có đối chứng về chủ đề, chưa ghi nhận "
        "tổng quan hệ thống hoặc phân tích gộp")
    assert "chưa ghi nhận" in G7.cau_so_nguon_g7(0, 0) and "0" not in G7.cau_so_nguon_g7(0, 0)
    assert "chưa ghi nhận" not in G7.cau_so_nguon_g7(2, 3)


def test_thieu_du_lieu_dem_tren_bien_phan_tich():
    md = {"n_total": 385, "n_complete_cases": 0, "pct_complete": 0.0}
    assert G7._thieu_du_lieu_g6({"missing_data": md}) is None, "0/385 đếm trên mọi cột của tệp là câu sai"
    co = G7._thieu_du_lieu_g6({"missing_data": {**md, "bien_phan_tich": {
        "n_total": 385, "n_complete_cases": 287, "pct_complete": 74.5}}})
    assert (co["n_complete_cases"], co["n_total"]) == (287, 385)


@pytest.mark.parametrize("truoc, sau", [
    ("Đối tượng theo G1_THIET_KE.md (12/10/2026): người lớn", "Đối tượng người lớn"),
    ("Cỡ mẫu 385 — đã chốt ở gate_params.G3", "Cỡ mẫu 385"),
    ("Có 0,5 (đối chiếu — theo Lu 2016 (PMID 27838682) khai ở gate_params.G1.bien_the_thiet_ke.co_mau).",
     "Có 0,5 (đối chiếu — theo Lu 2016 (PMID 27838682))."),
    ("Theo Turner 2021 (khai ở gate_params.G1.bien_the_thiet_ke.co_mau); 24 mốc", "Theo Turner 2021; 24 mốc"),
    ("KTC Wilson — khai ở gate_params.G1.bien_the_thiet_ke.co_mau), bù 5%", "KTC Wilson), bù 5%"),
    ("So trước và sau khi triển khai (`gate_params.G1.moc`).", "So trước và sau khi triển khai."),
    ("Tính bằng công thức một tỷ lệ (tools/run_g3_auto.py).", "Tính bằng công thức một tỷ lệ."),
    ("Tiêu chí nhận: từ 18 tuổi (mục 2.1 đề cương).", "Tiêu chí nhận: từ 18 tuổi.")])
def test_bo_dau_vet_noi_bo(truoc, sau):
    assert G7.bo_dau_vet_noi_bo_g7(truoc) == sau


def test_dau_vet_noi_bo_con_sot_thi_g8_bao_chua_soan():
    sach = "## II. PHƯƠNG PHÁP\n\nCỡ mẫu 385 người bệnh.\n"
    assert G8Q.manuscript_residues(sach) == []
    for sot in ("Chủ đề đã chốt ở gate_params.G0.intervention.", "Theo G0_KHOANG_TRONG (25/10/2026): còn thiếu."):
        assert len(G8Q.manuscript_residues(sach + sot + "\n")) == 1, sot


@pytest.mark.parametrize("g3, mong", [
    ({"dropout": 0, "dropout_source": "Hồi cứu trên hồ sơ có sẵn, không theo dõi nên không thất lạc"}, True),
    ({"dropout": 0}, False), ({"dropout": 0.1, "dropout_source": "PMID 12345678"}, False), ({}, False)])
def test_khong_bu_that_lac_chi_khi_da_neu_ly_do(tmp_path, g3, mong):
    _ghi(tmp_path / "study_meta.json", json.dumps({"gate_params": {"G3": g3}}, ensure_ascii=False))
    assert G7.khong_bu_that_lac_g3(tmp_path) is mong


# ───────────────────────────────── G6: Bảng 1 và kiểm định Brant ─────────────────────────────────
def test_bang_1_dem_cung_mot_muc_o_moi_nhom():
    """Nhóm toàn mức 0 từng lấy chính 0 làm «mức được đếm» ⇒ in 100 % thay vì 0 %."""
    df = pd.DataFrame({"nhom": [0] * 40 + [1] * 40, "hut": [0] * 40 + [1] * 10 + [0] * 30})
    t1 = RSA.table1_descriptive(df, "nhom", ["hut"], kiem_dinh_nen=False)
    h = RSA.bang1_cho_tom_tat(t1)["rows"][0]
    assert h["gia_tri"]["0"].startswith("0") and h["gia_tri"]["1"].startswith("10"), h
    assert str(h["muc_dem"]) == "1" and h["n_thieu"] == 0


def test_bang_1_ghi_so_nguoi_thieu():
    df = pd.DataFrame({"nhom": [0, 0, 1, 1] * 10, "tuoi": [50.0, np.nan, 61.0, 58.0] * 10})
    h = RSA.bang1_cho_tom_tat(RSA.table1_descriptive(df, "nhom", ["tuoi"], kiem_dinh_nen=False))["rows"][0]
    assert h["n_thieu"] == 10


def _thu_tu(hat: int, n: int = 600) -> pd.DataFrame:
    rng = np.random.default_rng(hat)
    x, tuoi = rng.normal(size=n), rng.normal(size=n)
    hiem = (rng.random(n) < 0.03).astype(float)
    y = pd.cut(-0.4 * x + 0.3 * tuoi + rng.logistic(size=n), [-np.inf, -2.2, -0.8, 0.8, np.inf], labels=False) + 1
    df = pd.DataFrame({"y": y.astype(int), "x": x, "tuoi": tuoi, "hiem": hiem})
    df.loc[(df["hiem"] == 1) & (df["y"] == 1), "y"] = 2  # mức hiếm không ai ở mức thấp nhất ⇒ tách biệt tại Y > 1
    return df


def test_brant_muc_hiem_tach_biet_van_do_duoc_va_noi_ro():
    df = _thu_tu(7)
    muc = sorted(df["y"].unique())
    br = RSA.kiem_dinh_brant(df["y"], df[["x", "tuoi", "hiem"]], muc, bien_chinh="x")
    assert br["tach_biet"] == {"1": ["hiem"]}
    # hai hệ số so ở đủ ba ngưỡng (df = 2 mỗi biến), mức hiếm chỉ so được hai ngưỡng còn lại (df = 1)
    assert [br["theo_bien"][v]["df"] for v in ("x", "tuoi", "hiem")] == [2, 2, 1] and br["tong"]["df"] == 5
    assert br["tong_goi_r"]["df"] == 6
    # mức hiếm ở ngưỡng tách biệt không có thông tin: hai biến còn lại gần như không đổi so với mô hình bỏ mức hiếm
    bo = RSA.kiem_dinh_brant(df["y"], df[["x", "tuoi"]], muc, bien_chinh="x")
    assert br["theo_bien"]["x"]["chi2"] == pytest.approx(bo["theo_bien"]["x"]["chi2"], abs=0.8)
    # giữ đủ bậc tự do như gói R thì p lớn hơn p của phép so trên các hệ số có thông tin
    assert br["tong_goi_r"]["p"] >= br["tong"]["p"]


def test_brant_chinh_phoi_nhiem_tach_biet_thi_bao_loi():
    df = _thu_tu(7)
    br = RSA.kiem_dinh_brant(df["y"], df[["x", "tuoi", "hiem"]], sorted(df["y"].unique()), bien_chinh="hiem")
    assert "tong" not in br and "không hội tụ/tách hoàn toàn" in br["loi"]


def test_mo_hinh_thu_tu_truyen_phoi_nhiem_vao_brant():
    """Đi qua đường thật: phơi nhiễm là mức hiếm tách biệt ⇒ mô hình thứ tự báo lỗi Brant, không trả p yên tâm giả."""
    df = _thu_tu(7)
    od = RSA.ordinal_model(df, "y", "hiem", ["x", "tuoi"])
    assert "loi" in od["brant"] and "tong" not in od["brant"]
    assert "tong" in RSA.ordinal_model(df, "y", "x", ["tuoi", "hiem"])["brant"]
