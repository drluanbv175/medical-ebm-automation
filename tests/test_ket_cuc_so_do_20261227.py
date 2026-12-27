# -*- coding: utf-8 -*-
"""Kết cục chính là SỐ ĐO: thử nghiệm song song và thuần tập chạy trọn vòng lần đầu (27/12/2026).

Năm mươi kịch bản diễn tập trước đó không có bài nào lấy số đo làm kết cục chính của phép so hai nhóm. Hai kịch bản mới
(`rct_so_do`, `thuan_tap_so_do`) làm lộ các lỗi có sẵn, mỗi nhóm phép thử dưới đây giữ một lỗi:

1. Bốn luật đọc chiều sai lệch không nhận «về phía 0».
2. G4 cho khoá SAP thiếu cách xử lý khi giả định bị vi phạm; G6 chặn khi dữ liệu đã khoá.
3. Hình có số trích dẫn trong tên không vào được bản Word mà cổng vẫn đạt.
4. «Khoảng tin cậy cùng phía với phân tích chính» khi không khoảng nào nằm về một phía.
5. Câu văn gọi chênh lệch trung bình là «β»; bảng có cột β mà không giải nghĩa.
6. «−10,6» đứng cạnh «−6,16»: hiệu số của hai phân nhóm in khác số chữ số lẻ.
7. Lý do dài của định nghĩa thay thế tràn vào tên bảng.
8. Thuần tập không nói cách theo dõi, cách xử lý mất theo dõi; phơi nhiễm không có định nghĩa và nhóm so sánh.
9. Phương pháp hứa kiểm giả định mà Kết quả im lặng; SAP khuôn hứa «VIF < 5» mà bộ máy chưa từng tính.

Mọi con số và câu văn ở đây do phép thử tự đặt.
"""
from __future__ import annotations

import json
import random
import re
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

import ban_nop_g7 as BN  # noqa: E402
import bieu_do_chung as BC  # noqa: E402
import bieu_do_gop as GP  # noqa: E402
import bieu_do_hoi_quy as HQ  # noqa: E402
import dau_vao_mo_hinh as DV  # noqa: E402
import dien_giai_ket_qua as DG  # noqa: E402
import du_bao_sai_lech as DBSL  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gia_lap_tron_vong as TV  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K17  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import md2docx_vn as MD  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: E402
import so_sanh_phan_nhom as SPN  # noqa: E402
import tam_nguyen_tac_de_cuong as TNT  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402
from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import SHA, _de_tai  # noqa: E402

MA = "ZZSODO"


def _tuyen_tinh(**de) -> dict:
    """Tóm tắt G6 của hồi quy tuyến tính so hai nhóm, đúng khoá mà `run_stats_analysis.py` ghi."""
    hang = [{"variable": "nhom", "beta": -5.2168, "CI_95": [-8.4402, -1.9934], "p": 0.0016},
            {"variable": "tuoi", "beta": 0.1132, "CI_95": [-0.0217, 0.2481], "p": 0.1}]
    tt = {"study": "THU", "gate": "G6", "data_lock": {"sha256": SHA}, "n_total": 240,
          "dac_ta_phan_tich": {"outcome": "ha_tt", "group": "nhom", "covariates": ["tuoi"], "so_muc_nhom": 2,
                               "outcome_type": "continuous", "don_vi_phoi_nhiem": None},
          "missing_data": {"n_total": 240, "n_complete_cases": 240, "pct_complete": 100.0},
          "primary_outcome": {"outcome_type": "continuous", "groups": ["0", "1"],
                              "group_0": {"n": 120, "mean": 146.2, "sd": 12.4},
                              "group_1": {"n": 120, "mean": 141.1, "sd": 12.9}, "md_crude": -5.1,
                              "md_crude_ci_95": [-8.321, -1.879], "p_value": 0.0021, "test": "Welch's t-test"},
          "multivariate": {"model": "linear", "n": 240, "r_squared": 0.08, "results": hang,
                           "gia_dinh": {"breusch_pagan": {"lm": 0.8, "p": 0.6703},
                                        "chuan_phan_du": {"phuong_phap": "D'Agostino–Pearson", "p": 0.4417},
                                        "dang_tuyen_tinh": {"phuong_phap": "RESET", "p": 0.2284}}},
          "da_cong_tuyen": {"n": 240, "bien": [{"bien": "tuoi", "vif": 1.04, "bac_tu_do": 1}]}}
    for k, v in de.items():
        tt[k] = {**tt[k], **v} if isinstance(v, dict) and isinstance(tt.get(k), dict) else v
    return tt


SAP_VIF = {"gia_dinh_mo_hinh": "Phần dư xấp xỉ chuẩn, VIF < 5"}


# ───────────────────────── 1. «về phía giá trị không» một mẫu cho mọi luật ─────────────────────────
@pytest.mark.parametrize("cau, la", [
    ("kéo hiệu số về phía 0", True), ("kéo tỷ số chênh về phía 1", True), ("kéo ước lượng về phía không", True),
    ("đưa kết quả về giá trị null", True), ("hướng về giá trị không", True), ("về phía giá trị không", True),
    ("đưa huyết áp về phía 10", False), ("về phía 1,5", False), ("về phía 0,8", False),
    ("kéo dài điều trị về giá trị 0", False), ("về phía người bệnh", False)])
def test_mot_mau_ve_gia_tri_khong(cau, la):
    assert bool(re.search(DBSL.VE_GIA_TRI_KHONG, cau, re.I)) is la


def test_moi_luat_doc_chieu_sai_lech_dung_chung_mau():
    cau = "Phân loại sai không phụ thuộc kết cục kéo hiệu số về phía 0"
    assert DG._HUONG_SAI_LECH.search(cau) and TNT._CHIEU_SAI_LECH_RE.search(cau)
    assert next(ma for ma, mau in DBSL._CHIEU if mau.search(cau)) == DBSL.VE_NULL
    assert any(re.search(y.mau, "kéo hiệu số về phía 0", re.I) for y in K17._STROBE_TIEU_CHI[("19", "chung")][3])


# ───────────────────────── 2. giả định phải có cách xử lý trước khi khoá SAP ─────────────────────────
MD_CAU = "Hồi quy tuyến tính, ước lượng hiệu số trung bình giữa hai nhóm đã hiệu chỉnh các hiệp biến"


@pytest.mark.parametrize("tk, sap4, ho", [
    ("rct", MD_CAU, "linear"), ("cohort", MD_CAU, "linear"), ("cohort", "Cox proportional hazards → HR", "cox"),
    ("cross_sectional", "Hồi quy logistic thứ bậc (tỷ lệ odds)", "ordinal"),
    ("rct", "Hồi quy logistic → OR", None), ("case_control", MD_CAU, None), ("sr_ma", MD_CAU, None),
    (None, MD_CAU, None), ("rct", "", None)])
def test_ho_mo_hinh_can_khai_cach_xu_ly(tk, sap4, ho):
    assert G4Q.ho_can_xu_ly_gia_dinh(tk, sap4) == ho


@pytest.mark.parametrize("ho, body, thieu", [
    ("linear", "- **Giả định:** Phần dư xấp xỉ chuẩn; phương sai không đều thì dùng sai số chuẩn vững HC3", False),
    ("linear", "- **Giả định:** Phần dư xấp xỉ chuẩn, VIF < 5", True),
    ("linear", "- **Giả định:** [CẦN nêu giả định được kiểm]", True),
    ("cox", "- **Giả định:** nguy cơ không tỷ lệ thì báo hệ số thay đổi theo thời gian và RMST", False),
    ("cox", "- **Giả định:** nguy cơ không tỷ lệ thì phân tầng theo trung tâm", True),
    ("ordinal", "- **Giả định:** tỷ lệ odds không giữ (Brant) thì dùng mô hình tỷ lệ odds từng phần", False),
    (None, "", False)])
def test_thieu_cach_xu_ly_gia_dinh(ho, body, thieu):
    ly = G4Q.thieu_xu_ly_gia_dinh(ho, body)
    assert bool(ly) is thieu, ly
    if thieu:
        assert "G6 chặn sau khi dữ liệu đã khoá" in ly and G4Q.GIA_DINH_THEO_HO[ho][1] in ly


def test_loi_goi_y_cua_khuon_tu_no_dat_luat():
    """Người điền chép đúng lời gợi ý của ô thì cổng phải nhận: lời gợi ý và luật không được lệch nhau."""
    for ho, (_nhan, goi_y) in G4Q.GIA_DINH_THEO_HO.items():
        assert G4Q.thieu_xu_ly_gia_dinh(ho, f"- **Giả định:** {goi_y}") == "", ho
    assert "HC3" in G4Q.dong_khuon_gia_dinh("rct", MD_CAU) and "[CẦN" in G4Q.dong_khuon_gia_dinh("rct", MD_CAU)
    assert "[CẦN kiểm tra PH" in G4Q.dong_khuon_gia_dinh("case_control", "Hồi quy logistic → OR")


def test_chung_chi_khoa_chep_quan_the_phan_tich_da_chot():
    o = "║ Phân tích : [CẦN BÁC SĨ ĐIỀN — quần thể phân tích]        ║"
    sap = f"- **Quần thể phân tích CHÍNH:** Phân tích theo ý định điều trị (ITT)  \n{o}\n"
    ra = G4._dong_bo_chung_chi(sap)
    assert "[CẦN" not in ra and "ý định điều trị" in ra.split("║ Phân tích :")[1]
    # thiết kế khác không có dòng «Quần thể phân tích CHÍNH» ⇒ ô vẫn chờ người
    assert o in G4._dong_bo_chung_chi(f"- **Phân tích đầy đủ:** mọi người có số đo  \n{o}\n")


# ───────────────────────── 3. hình có số trích dẫn trong tên ─────────────────────────
def test_moi_bo_doc_nhan_hinh_co_ngoac_vuong_trong_ten():
    import goi_bao_ve_hoi_dong as GBV  # noqa: PLC0415
    import so_doc_de_cuong as SDD  # noqa: PLC0415

    dong = "![Hình 2. Mức lọc cầu thận theo phương trình CKD-EPI 2021 [14]](bieu-bang/hinh_2.png)"
    assert MD._ANH_RE.match(dong)[2] == "bieu-bang/hinh_2.png" and MD._ANH_RE.match(dong)[1].endswith("[14]")
    assert GBV._HINH_RE.match(dong)[1] == "bieu-bang/hinh_2.png"
    assert SDD._ANH.match(dong)[2] == "bieu-bang/hinh_2.png"


def _word(tep: Path, *doan: str) -> None:
    than = "".join(f'<w:p><w:r><w:t xml:space="preserve">{d}</w:t></w:r></w:p>' for d in doan)
    with zipfile.ZipFile(tep, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:body>{than}</w:body></w:document>")


def test_cong_g7_thay_hinh_con_la_chu_trong_word(tmp_path):
    chinh = BN.tep_word(tmp_path, MA)
    chinh.parent.mkdir(parents=True, exist_ok=True)
    _word(chinh, "Kết quả ở Hình 1.", "![Hình 1. Sơ đồ [3]](bieu-bang/hinh_1.png)", "Bảng 1 [2] (xem phụ lục)")
    assert BN.hinh_khong_vao_word(tmp_path, MA) == ["![Hình 1. Sơ đồ [3]](bieu-bang/hinh_1.png)"]
    _word(BN.tep_word_bo_sung(tmp_path, MA), "[Thiếu tệp hình: bieu-bang/hinh_s1.png]")
    assert len(BN.hinh_khong_vao_word(tmp_path, MA)) == 2
    _word(chinh, "Kết quả ở Hình 1.")
    _word(BN.tep_word_bo_sung(tmp_path, MA), "Hình S1.")
    assert BN.hinh_khong_vao_word(tmp_path, MA) == []
    chinh.write_bytes(b"khong phai zip")
    assert "không đọc được tệp Word" in BN.hinh_khong_vao_word(tmp_path, MA)[0]


# ───────────────────────── 4. độ nhạy khi mọi khoảng tin cậy chứa giá trị không ─────────────────────────
def _pt(ma: str, vai: str, b: tuple, **de) -> dict:
    return {"id": ma, "vai": vai, "trang_thai": "DA_CHAY", "mo_ta": f"Phân tích {ma}", "gate": f"G6_{ma}",
            "uoc_luong": {"n_total": 200, "da_bien": {"variable": "nhom", "beta": b[0], "CI_95": [b[1], b[2]],
                                                      "p": 0.4}}, **de}


def test_deu_chua_chi_khi_moi_khoang_chua_gia_tri_khong():
    chua, chua2, am = (-0.4, -1.6, 0.8), (-0.3, -1.7, 1.1), (-2.1, -3.4, -0.8)
    d = lambda *b: SPN.doi_chieu_do_nhay([], [_pt("C", "chinh", b[0]), *(  # noqa: E731
        _pt(f"D{i}", "do_nhay", x) for i, x in enumerate(b[1:]))])
    assert d(chua, chua2) == {"tong": 1, "khac": [], "deu_chua": True}
    assert d(am, (-2.0, -3.3, -0.7)) == {"tong": 1, "khac": []}
    lech = d(am, chua)
    assert "deu_chua" not in lech and len(lech["khac"]) == 1
    assert "deu_chua" not in SPN.doi_chieu_do_nhay([], [_pt("C", "chinh", chua)])  # không có gì để so


def _chi_muc(out: Path, monkeypatch, *pt: dict, **khoi) -> Path:
    (out / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps(
        {"du_lieu_khoa": {"sha256": SHA}, "phan_tich": list(pt), **khoi}, ensure_ascii=False), encoding="utf-8",
        newline="\n")
    monkeypatch.setattr(G7, "_phan_tich_dac_ta_g7", lambda d: [])
    monkeypatch.setattr(G7, "_sap_tom_tat", lambda d, s: {})
    return out


def _ghi_tt(out: Path, gate: str, tt: dict) -> None:
    (out / f"{gate}_analysis_summary.json").write_text(json.dumps(tt, ensure_ascii=False), encoding="utf-8",
                                                       newline="\n")


def test_cau_do_nhay_noi_dung_nghia(tmp_path, monkeypatch):
    chinh, dn = _pt("C", "chinh", (-0.4, -1.6, 0.8)), _pt("D", "do_nhay", (-0.3, -1.7, 1.1))
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(_chi_muc(tmp_path, monkeypatch, chinh, dn), MA, {}))
    assert "chứa giá trị không có liên quan, như phân tích chính" in cau and "cùng phía" not in cau
    chinh, dn = _pt("C", "chinh", (-2.1, -3.4, -0.8)), _pt("D", "do_nhay", (-2.0, -3.3, -0.7))
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(_chi_muc(tmp_path, monkeypatch, chinh, dn), MA, {}))
    assert "cùng phía với phân tích chính so với giá trị không có liên quan" in cau


# ───────────────────────── 5. tên của β trong câu văn và trong bảng ─────────────────────────
@pytest.mark.parametrize("dt, hai", [
    ({"so_muc_nhom": 2}, True), ({"kieu_nhom": "phan_loai", "so_muc_nhom": 3}, True), ({"so_muc_nhom": 8}, False),
    ({"so_muc_nhom": 2, "don_vi_phoi_nhiem": 6.9}, False), ({}, False)])
def test_so_sanh_hai_nhom_hay_do_doc(dt, hai):
    tt = {"dac_ta_phan_tich": {"covariates": ["tuoi"], **dt}}
    assert G7.so_sanh_hai_nhom_g7(tt) is hai
    assert G7.ten_he_so_g7(tt) == ("hiệu số trung bình hiệu chỉnh" if hai else "hệ số hồi quy (β) hiệu chỉnh")
    assert G7.ten_he_so_g7({"dac_ta_phan_tich": {"covariates": [], **dt}}).endswith("chỉnh") is False
    assert G7.ten_he_so_g7(tt, False).endswith("chỉnh") is False


def test_bang_phan_tich_chinh_goi_hieu_so_trung_binh():
    hang = G7.hang_uoc_luong_chinh_g7(_tuyen_tinh(), "multivariate")
    assert hang[0].startswith("| Biến | hiệu số trung bình hiệu chỉnh |") and "tuoi" not in "".join(hang)
    lien_tuc = _tuyen_tinh(dac_ta_phan_tich={"so_muc_nhom": 9, "don_vi_phoi_nhiem": 6.9})
    assert G7.hang_uoc_luong_chinh_g7(lien_tuc, "multivariate")[0].startswith("| Biến | hệ số hồi quy (β) hiệu chỉnh |")
    assert G7._BANG_HE_SO_RE.match(hang[0]) and G7._BANG_HE_SO_RE.match("| Biến | β | 95% CI | p |")


def test_do_nhay_va_phan_nhom_goi_dung_ten(tmp_path, monkeypatch):
    chinh = _pt("C", "chinh", (-5.2, -8.4, -2.0))
    dn = _pt("D", "do_nhay", (-3.1, -6.6, 0.4))
    out = _chi_muc(tmp_path, monkeypatch, chinh, dn)
    _ghi_tt(out, "G6_C", _tuyen_tinh())
    _ghi_tt(out, "G6_D", _tuyen_tinh(dac_ta_phan_tich={"covariates": []}))
    cau = "".join(G7.cau_doi_chieu_do_nhay_g7(out, MA, {}))
    assert cau.count("hiệu số trung bình") == 2 and "β" not in cau, cau
    ket = [chinh, _pt("NC_nam", "nhom_con", (-4.1, -8.2, 0.0)), _pt("NC_nu", "nhom_con", (-6.0, -10.1, -1.9))]
    for x in ket[1:]:
        x["uoc_luong"]["n_total"] = 100  # hai phân nhóm cộng lại đúng bằng số người của phân tích chính
    ts = {"outcome": "ha_tt", "group": "nhom", "covariates": ["tuoi", "gioi"]}
    ds = [{"id": "C", "vai": "chinh", "mo_ta": "Chính", "tham_so": ts},
          *({"id": ma, "vai": "nhom_con", "mo_ta": f"Nhóm nhỏ tiền định: {ten}",
             "tham_so": {**ts, "loc": f"gioi == {i}", "covariates": ["tuoi"]}} for ma, i, ten in (
              ("NC_nam", 1, "nam"), ("NC_nu", 2, "nữ")))]
    out = _chi_muc(tmp_path, monkeypatch, *ket, phan_nhom=SPN.khoi(SPN.CACH_SO_SANH, ds, ket))
    (out / "DATA_LOCK_manifest.json").write_text(json.dumps({"status": "LOCKED_FOR_ANALYSIS", "sha256": SHA}),
                                                 encoding="utf-8", newline="\n")
    khong = "\n".join(G7.khoi_so_sanh_phan_nhom_g7(out))  # chưa có tóm tắt ⇒ không đoán là so hai nhóm
    assert "Theo `gioi`: hệ số hồi quy (β) hiệu chỉnh" in khong
    for ma in ("NC_nam", "NC_nu"):
        _ghi_tt(out, f"G6_{ma}", _tuyen_tinh())
    van = "\n".join(G7.khoi_so_sanh_phan_nhom_g7(out))
    assert "Theo `gioi`: hiệu số trung bình hiệu chỉnh" in van and "β" not in van, van


def test_ket_cuc_phu_tach_co_va_khong_hieu_chinh(tmp_path):
    from test_g7_bang1_ket_cuc_phu_tu_g6_20261115 import _chi_muc as _cm  # noqa: PLC0415

    out = _de_tai(tmp_path)
    h = {"variable": "nhom", "beta": 4.4478, "CI_95": [2.1427, 6.7529], "p": 0.0002}
    phu = {"id": "P", "vai": "phu", "sap_muc": "§8", "mo_ta": "Huyết áp tháng 6", "trang_thai": "DA_CHAY",
           "gate": "G6_P", "uoc_luong": {"da_bien": h}}
    ten = {"0": "Tái khám trực tiếp", "1": "Tái khám qua điện thoại"}
    _cm(out, [phu])
    assert "(hiệu số trung bình hiệu chỉnh của nhóm" in " ".join(G7.cau_ket_cuc_phu_g7(out, "", ten))
    _cm(out, [{**phu, "uoc_luong": {"da_bien": {**h, "chi_bien_nhom": True}}}])
    assert "(hiệu số trung bình của nhóm" in " ".join(G7.cau_ket_cuc_phu_g7(out, "", ten))


@pytest.mark.parametrize("dau, co", [
    ("| Biến | β | KTC 95% | p |", True), ("| Biến | Mức nêu trước (tử số) | Mức nêu sau | β | KTC 95% | p |", True),
    ("| Đường dẫn | β | KTC 95% |", False), ("| Biến | OR | KTC 95% | p |", False)])
def test_bang_he_so_co_chu_giai_beta(dau, co):
    n = dau.count("|") - 1
    bang = "\n".join([dau, "|" + "---|" * n, "|" + " x |" * n])
    assert (VT.GIAI_BETA in VT._dong_chu_giai(bang, {})) is co


# ───────────────────────── 6. số chữ số lẻ của hiệu số ─────────────────────────
@pytest.mark.parametrize("cau, ra", [
    ("Hiệu số trung bình hiệu chỉnh = −10,6342 (KTC 95% −16,8612 đến −4,4044).",
     "Hiệu số trung bình hiệu chỉnh = −10,63 (KTC 95% −16,86 đến −4,40)."),
    ("hiệu số trung bình là 12,3456 (KTC 95% 4,4044–20,2868)", "hiệu số trung bình là 12,35 (KTC 95% 4,40–20,29)"),
    ("OR = 12,3456 (KTC 95% 4,4044–20,2868)", "OR = 12,3 (KTC 95% 4,4–20,3)"),
    ("hiệu số trung bình nhỏ, tỷ số chênh là 12,3456 (KTC 95% 4,4044–20,2868)",
     "hiệu số trung bình nhỏ, tỷ số chênh là 12,3 (KTC 95% 4,4–20,3)")])
def test_hieu_so_giu_hai_chu_so_le_toi_mot_tram(cau, ra):
    assert BN._tron_cau(cau) == ra


def test_bang_va_hinh_cung_luat_lam_tron_hieu_so():
    assert BN._chu_so_bo_ba("−10,6342", "−16,8612", "−4,4044") == 2
    assert BN._chu_so_bo_ba("12,3456", "4,4044", "20,2868") == 1
    assert BN._chu_so_bo_ba("12,3456", "4,4044", "20,2868", hieu=True) == 2
    assert BN._chu_so_bo_ba("112,3456", "104,4044", "120,2868", hieu=True) == 1
    # hiệu số chỉ có mốc 0: cận 1,0004 không cần thêm chữ số lẻ để thấy nó khác 1
    assert BN._chu_so_bo_ba("3,4567", "1,0004", "5,9130", hieu=True) == 2
    assert BN._chu_so_bo_ba("3,4567", "1,0004", "5,9130") == 4
    hang = ["| Biến | hiệu số trung bình hiệu chỉnh | KTC 95% | p |", "|---|---|---|---|",
            "| nhom | 12,3456 | 4,4044–20,2868 | 0,002 |"]
    assert "| 12,35 | 4,40–20,29 |" in "\n".join(BN._tron_bang(hang))
    assert "| 12,3 | 4,4–20,3 |" in "\n".join(BN._tron_bang([hang[0].replace("hiệu số trung bình hiệu chỉnh", "OR"),
                                                            *hang[1:]]))
    assert BC.bo_ba(12.3456, 4.4044, 20.2868, hieu=True) == ("12,35", "4,40", "20,29")
    e = {"u": 12.3456, "lo": 4.4044, "hi": 20.2868}
    assert HQ._chu_uoc_luong(e, "vi", "B").startswith("12,35 [")
    assert HQ._chu_uoc_luong(e, "vi", "OR").startswith("12,3 [")
    assert GP._chu_ktc(12.3456, 4.4044, 20.2868, False, "vi", "MD").startswith("12,35 [")
    assert GP._chu_ktc(12.3456, 4.4044, 20.2868, False, "vi", "SMD").startswith("12,3 [")


# ───────────────────────── 7. tên bảng của định nghĩa thay thế ─────────────────────────
def test_ly_do_dai_khong_vao_ten_bang():
    ten = ("Định nghĩa thay thế: «Số tháng dùng thuốc» thay «Dùng kéo dài», hiệu ứng trên mỗi 1 SD — thang đo gốc thay "
           "cho ngưỡng 12 tháng")
    m = BN._LY_DO_SAU_TEN.search(ten)
    assert m[1].endswith("hiệu ứng trên mỗi 1 SD") and m[2].startswith(" — thang đo gốc")
    assert BN._LY_DO_SAU_TEN.search("Định nghĩa thay thế: «A» thay «B» — vì sao")[1].endswith("«B»")


# ───────────────────────── 8. theo dõi, mất theo dõi, phơi nhiễm ─────────────────────────
HAI_LAN = ["Tuổi ≥ 60", "Có hai lần đo mật độ xương trên cùng một máy"]
SAP_S6 = ("### §6 DỮ LIỆU THIẾU\n\n- **Chiến lược:** Gán đa trị  \n- **Biến:** `diem_sau`  \n\n"
          "### §9 PHÂN TÍCH ĐỘ NHẠY\n\n- **Kịch bản:** ca đầy đủ  \n")


def _nguon(chon: list) -> SimpleNamespace:
    return SimpleNamespace(thiet_ke="cohort", sap_text=SAP_S6, g1={"inclusion_criteria": chon}, meta={},
                           ma_tran=[{"vai_tro": "ket_cuc_chinh", "bien": "diem_sau"}])


def test_du_lan_do_la_tieu_chuan_chon_thi_khong_noi_du_lieu_thieu():
    cau = SDC.xu_ly_mat_theo_doi(_nguon(HAI_LAN))[0]
    assert "không vào mẫu" in cau and "dữ liệu thiếu" not in cau
    cau = SDC.xu_ly_mat_theo_doi(_nguon(["Tuổi ≥ 60", "Có ≥ 2 lần khám trong 12 tháng"]))[0]
    # có mặt ở lần khám chưa phải đã có số đo: kết cục thiếu vẫn theo kế hoạch gán đa trị của SAP
    assert "không vào mẫu" not in cau and "xử lý như dữ liệu thiếu theo kế hoạch ở trên (gán đa trị)" in cau


def test_bai_thuan_tap_noi_cach_xu_ly_mat_theo_doi(tmp_path):
    g1 = {"inclusion_criteria": HAI_LAN}
    cau = G7._mat_theo_doi_tu_sap_g7(tmp_path, MA, {}, g1)
    assert cau.startswith("tiêu chuẩn chọn đòi đủ các lần đo") and not cau.endswith(".")
    assert G7._mat_theo_doi_tu_sap_g7(tmp_path, MA, {}, {}) == ""  # chưa chốt ⇒ không bịa, bộ chấm vẫn báo thiếu


O_PHOI = "[CẦN mô tả chi tiết từ PICO I — chưa tìm thấy biến form 'Exposure' trong REDCap dictionary G5]"
PHOI = {"muc_tieu": "1", "khai_niem": "Dùng thuốc kéo dài", "vai_tro": "phoi_nhiem", "bien": "dung_thuoc",
        "kieu": "nhi_phan", "cong_cu": "Đơn thuốc cấp phát"}


def test_phoi_nhiem_co_dinh_nghia_va_nhom_so_sanh(tmp_path, monkeypatch):
    g1 = {"intervention_or_exposure": "Dùng thuốc liên tục ≥ 12 tháng.", "comparator": "Không có đơn thuốc nào",
          "follow_up_schedule": "Hai lần đo cách nhau 3 năm"}
    out = tmp_path
    (out / "study_meta.json").write_text(json.dumps({"study": MA, "gate_params": {"G1": g1}}, ensure_ascii=False),
                                         encoding="utf-8", newline="\n")
    monkeypatch.setattr(QD, "ma_tran", lambda *_a: [PHOI])
    monkeypatch.setattr(G7.GC, "resolve_design_code", lambda _d: ("cohort", "thử"))
    van, da = G7.lap_o_da_chot_g7(O_PHOI, out, MA)
    assert "phoi_nhiem_bien" in da
    assert van.splitlines() == ["- `dung_thuoc` — Dùng thuốc kéo dài; định nghĩa: dùng thuốc liên tục ≥ 12 tháng; "
                                "nguồn: đơn thuốc cấp phát", "- Nhóm so sánh: không có đơn thuốc nào"]
    assert "*Cách theo dõi:* hai lần đo cách nhau 3 năm." in "\n".join(G7._khoi_doi_tuong_g7(out))
    monkeypatch.setattr(G7.GC, "resolve_design_code", lambda _d: ("rct", "thử"))
    van, _ = G7.lap_o_da_chot_g7(O_PHOI, out, MA)
    assert "định nghĩa" not in van and "Nhóm so sánh" not in van  # thử nghiệm tả can thiệp ở đoạn riêng
    assert "*Cách theo dõi:*" not in "\n".join(G7._khoi_doi_tuong_g7(out))


@pytest.mark.parametrize("cau, la", [
    ("Trích toàn bộ hồ sơ đủ tiêu chuẩn từ cơ sở dữ liệu ngoại trú", True), ("Lọc hồ sơ trên phần mềm quản lý", True),
    ("Chọn người bệnh liên tiếp tại phòng khám", False), ("Trích hồ sơ giấy do điều dưỡng lưu", False)])
def test_chon_mau_tu_co_so_du_lieu(cau, la):
    assert bool(re.search(K17.CHON_TU_CSDL, cau, re.I)) is la


# ───────────────────────── 9. kiểm giả định và đa cộng tuyến ─────────────────────────
def test_ket_qua_noi_ket_qua_kiem_gia_dinh():
    van = "".join(G7._dong_kiem_gia_dinh_g7(_tuyen_tinh(), "multivariate", SAP_VIF))
    for cum in ("chưa thấy phương sai phần dư thay đổi (kiểm định Breusch–Pagan", "D'Agostino–Pearson",
                "chưa thấy sai dạng tuyến tính (kiểm định RESET", "phương sai lớn nhất là 1.04",
                "dưới ngưỡng định trước"):
        assert cum in van, (cum, van)
    assert "trên ca đủ dữ liệu" in "".join(G7._dong_kiem_gia_dinh_g7(_tuyen_tinh(), "mi", SAP_VIF))
    assert "phóng đại" not in "".join(G7._dong_kiem_gia_dinh_g7(_tuyen_tinh(), "multivariate", {}))  # SAP không hứa
    assert G7._dong_kiem_gia_dinh_g7({"multivariate": {"model": "logistic"}}, "multivariate", SAP_VIF) == []


def test_ket_qua_noi_ca_khi_gia_dinh_bi_vi_pham():
    gd = {"breusch_pagan": {"p": 0.0004}, "chuan_phan_du": {"phuong_phap": "D'Agostino–Pearson", "p": 0.0},
          "dang_tuyen_tinh": {"phuong_phap": "RESET", "p": 0.01},
          "hc3": [{"variable": "nhom", "beta": -5.2, "CI_95": [-8.9, -1.5], "p": 0.006},
                  {"variable": "tuoi", "beta": 0.1, "CI_95": [-0.1, 0.3], "p": 0.2}]}
    tt = _tuyen_tinh(multivariate={"gia_dinh": gd},
                     da_cong_tuyen={"bien": [{"bien": "tuoi", "vif": 7.31, "bac_tu_do": 1}]})
    van = "".join(G7._dong_kiem_gia_dinh_g7(tt, "multivariate", {"gia_dinh_mo_hinh": "hệ số phóng đại (VIF) dưới 5"}))
    for cum in ("phương sai phần dư thay đổi", "sai số chuẩn vững HC3: `nhom` 95% CI",
                "phần dư lệch khỏi phân phối chuẩn", "không hoàn toàn tuyến tính", "từ ngưỡng định trước trở lên"):
        assert cum in van, (cum, van)
    assert "`tuoi` 95% CI" not in van  # chỉ khoảng tin cậy của biến nhóm


def test_ket_qua_dung_tu_g6_co_cau_kiem_gia_dinh(tmp_path):
    out = _de_tai(tmp_path)
    _ghi_tt(out, "G6", _tuyen_tinh())
    kq = G7.dung_ket_qua_tu_g6(G7.doc_tom_tat_g6_hop_le(out), None, None, SAP_VIF)
    assert kq["da_dung"], kq.get("ly_do")
    assert "Kiểm giả định của mô hình chính" in "\n".join(kq["s3"])
    tom = G7.ket_qua_tom_tat_g7({**kq, "bang_chinh": G7.hang_uoc_luong_chinh_g7(_tuyen_tinh(), "multivariate")})
    assert "hiệu số trung bình hiệu chỉnh" in tom and "β" not in tom, tom


def _du_lieu(n: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(20261227)
    a = rng.normal(size=n)
    return pd.DataFrame({"a": a, "b": 0.9 * a + 0.4 * rng.normal(size=n), "c": rng.normal(size=n),
                         "nhom": np.where(rng.random(n) < 0.5, "x", np.where(rng.random(n) < 0.5, "y", "z")),
                         "y": a + rng.normal(size=n)})


def test_vif_khop_statsmodels_va_gvif_khong_doi_theo_muc_tham_chieu():
    from statsmodels.stats.outliers_influence import variance_inflation_factor as VIF  # noqa: PLC0415
    from statsmodels.tools import add_constant  # noqa: PLC0415

    df = _du_lieu()
    ta = {r["bien"]: r["vif"] for r in DV.he_so_vif(df[["a", "b", "c"]])}
    X = add_constant(df[["a", "b", "c"]]).to_numpy()
    assert ta == {k: round(float(VIF(X, i)), 2) for i, k in enumerate(("a", "b", "c"), 1)}
    mot = DV.da_cong_tuyen(df, ["a", "b", "nhom"], ["y"])
    hai = DV.da_cong_tuyen(df.assign(nhom=df["nhom"].map({"x": "3", "y": "1", "z": "2"})), ["a", "b", "nhom"], ["y"])
    assert mot["bien"][-1]["bien"] == "nhom" and mot["bien"][-1]["bac_tu_do"] == 2
    assert mot["bien"][-1]["vif"] == hai["bien"][-1]["vif"] and mot["n"] == 300


def test_gvif_quy_ve_cung_thang_voi_vif():
    """Biến ba mức gắn chặt với một biến số: GVIF thô bằng tích hai chiều, quy về thang của VIF thì không vượt nó."""
    rng = np.random.default_rng(5)
    a = rng.normal(size=600)
    muc = pd.cut(a + 0.25 * rng.normal(size=600), [-9, -0.5, 0.5, 9], labels=["1", "2", "3"]).astype(str)
    ket = DV.da_cong_tuyen(pd.DataFrame({"a": a, "muc": muc, "y": a}), ["a", "muc"], ["y"])
    r = {x["bien"]: x for x in ket["bien"]}
    assert r["muc"]["bac_tu_do"] == 2 and r["a"]["bac_tu_do"] == 1
    assert abs(r["muc"]["vif"] - r["a"]["vif"] ** 0.5) < 0.02 < r["a"]["vif"] - r["muc"]["vif"]


def test_vif_khong_tinh_duoc_thi_khong_ghi_so():
    df = _du_lieu().assign(d=lambda x: 2 * x["a"])
    assert DV.da_cong_tuyen(df, ["a"], ["y"]) is None and DV.da_cong_tuyen(df, ["a", "d"], ["y"]) is None
    assert DV.da_cong_tuyen(df.head(3), ["a", "b"], ["y"]) is None
    thieu = df.assign(b=df["b"].where(df.index % 2 == 0))
    assert DV.da_cong_tuyen(thieu, ["a", "b"], ["y"])["n"] == 150


def test_vif_ghep_cap_tinh_tren_khac_biet_trong_bo():
    """Trong mỗi bộ hai biến độc lập, giữa các bộ hai biến gần trùng nhau: VIF gộp cao, VIF trong bộ gần 1."""
    rng = np.random.default_rng(3)
    bo = np.repeat(np.arange(200), 2)
    chung = np.repeat(rng.normal(size=200) * 5, 2)
    df = pd.DataFrame({"bo": bo, "a": chung + rng.normal(size=400), "b": chung + rng.normal(size=400), "y": 0.0})
    assert DV.da_cong_tuyen(df, ["a", "b"], ["y"])["bien"][0]["vif"] > 5
    assert DV.da_cong_tuyen(df, ["a", "b"], ["y"], bo_ghep="bo")["bien"][0]["vif"] < 1.2


def test_reset_bat_quan_he_cong():
    import statsmodels.api as sm  # noqa: PLC0415

    rng = np.random.default_rng(11)
    x = np.linspace(-2, 2, 300)
    X = sm.add_constant(pd.DataFrame({"x": x}))
    p = {}
    for ten, y in (("thang", 2 * x), ("cong", x + x ** 2)):
        y = pd.Series(y + rng.normal(size=300) * 0.5)
        gd = RSA.chan_doan_tuyen_tinh(sm.OLS(y, X).fit(), y, X, False)
        assert gd["dang_tuyen_tinh"]["phuong_phap"] == "RESET"
        p[ten] = gd["dang_tuyen_tinh"]["p"]
    assert p["thang"] > 0.05 > p["cong"]
    # dữ liệu theo cụm: RESET coi mọi quan sát là độc lập ⇒ không tính, bài không in
    assert "dang_tuyen_tinh" not in RSA.chan_doan_tuyen_tinh(sm.OLS(y, X).fit(), y, X, True)


# ───────────────────────── bộ sinh số đo và hai kịch bản ─────────────────────────
def _sinh_so_do(n: int = 4000, **de) -> list:
    rng = random.Random(27)
    rows = [{"nhom": i % 2, "tuoi": rng.gauss(60, 8)} for i in range(n)]
    sd = {"nen": {"cot": "x0", "tb": 150, "sd": 10, "khoang": [140, 179]},
          "kq": {"cot": "x6", "tb": 145, "hieu": -5, "sd_du": 12, "khoang": [80, 220],
                 "theo": {"x0": (0.5, 150), "tuoi": (0.1, 60)}},
          "mat_dau": {"co": "do_lai", "ty_le": 0.1}, **de}
    TV._sinh_so_do(rows, sd, "nhom", rng)
    return rows


def test_bo_sinh_so_do_tra_dung_mo_hinh_da_khai():
    import statsmodels.api as sm  # noqa: PLC0415

    df = pd.DataFrame(_sinh_so_do())
    assert df["x0"].between(140, 179).all() and (df["x0"] == 140).mean() < 0.08  # rút lại, không dồn ở biên
    assert df["x6"].isna().eq(df["do_lai"] == 0).all() and abs((df["do_lai"] == 0).mean() - 0.1) < 0.02
    du = df.dropna()
    m = sm.OLS(du["x6"].astype(float), sm.add_constant(du[["nhom", "x0", "tuoi"]].astype(float))).fit()
    assert abs(m.params["nhom"] + 5) < 1.2 and abs(m.params["x0"] - 0.5) < 0.08
    kc = pd.DataFrame(_sinh_so_do(n=200, khoang_cach={"cot": "thang", "tb": 36, "sd": 3, "khoang": [30, 42]}, so_le=1))
    assert kc["thang"].between(30, 42).all() and (kc["x0"] * 10 % 1).lt(1e-6).all()


def test_hai_kich_ban_so_do_co_trong_kho_va_duoc_phan():
    kb = TV._kich_ban_kho()
    hai = {nut: ma for nut, ma in K16.NGOAI_MA_TRAN.items() if "so_do" in ma}
    assert len(hai) == 2
    for nut, ma in hai.items():
        k = kb[ma]
        assert k["id_test"] == nut and k["pi"]["G3"]["effect_type"] == "MD" and k["bien_the"]["so_do"]
        assert k["pi"]["G1"]["primary_outcome"]["type"] == "liên tục"
        gd = next(v for m, v in k["ho_so_tron_vong"]["tra_loi_G4"] if m == r"^gia dinh")
        assert G4Q.thieu_xu_ly_gia_dinh("linear", f"- **Giả định:** {gd}") == ""
        assert next(m for m, _v in k["ho_so_tron_vong"]["tra_loi_G4"]).startswith("dag")
    assert not set(K16.NGOAI_MA_TRAN) & {*K16.KICH_BAN, *K16.CHAN_THUC}


def test_so_nguyen_van_mot_dau_cham_in_dau_phay():
    assert G7.hien_so_g6("1.746") == "1,746" and G7.hien_so_g6("-7.5556") == "-7,5556"
    assert G7.hien_so_g6("Hồ sơ 2.682 người") == "Hồ sơ 2.682 người"  # trong câu chữ: có thể là dấu nhóm nghìn


def test_cong_g7_goi_phep_soat_hinh(tmp_path, monkeypatch):
    """Phép soát phải được nối vào cổng, không chỉ tồn tại."""
    monkeypatch.setattr(BN, "word_khop", lambda *_a: True)
    monkeypatch.setattr(BN, "chu_cua_he_ban_nop", lambda *_a: [])
    monkeypatch.setattr(BN, "hinh_khong_vao_word", lambda *_a: ["![Hình 1](x.png)"])
    assert "1 hình không vào được bản Word" in G7Q._word_lac_hau(tmp_path, MA, "Bài có chữ")
    monkeypatch.setattr(BN, "hinh_khong_vao_word", lambda *_a: [])
    assert "hình" not in G7Q._word_lac_hau(tmp_path, MA, "Bài có chữ")


# ─────────────────────────── lượt trọn vòng thứ hai của thuần tập có kết cục là số đo ───────────────────────
@pytest.mark.parametrize("cau, nhan", [
    ("nghiên cứu chưa thấy khác biệt về T-score giữa hai nhóm", True),
    ("Không thấy mối liên quan giữa phơi nhiễm và kết cục", True),
    ("chưa nhận thấy sự khác nhau giữa hai nhóm", True),
    ("Nghiên cứu không ghi nhận khác biệt giữa hai nhóm", True),
    ("chưa cho thấy hiệu quả của can thiệp", True),
    ("Tin nhắn cải thiện kiểm soát huyết áp; không ghi nhận biến cố bất lợi nghiêm trọng", False),
    ("Tin nhắn cải thiện kiểm soát huyết áp và chưa ghi nhận ca tử vong nào", False),
    ("Tin nhắn cải thiện kiểm soát huyết áp; người bệnh chưa thấy phiền vì tin nhắn", False),
])
def test_ket_luan_thua_nhan_khong_khac_biet(cau, nhan):
    assert bool(G7Q._THUA_NHAN_KHONG_Y_NGHIA.search(G7Q._khong_dau(cau))) is nhan


def test_nguon_so_lieu_khong_gom_quy_tac_tinh(tmp_path, monkeypatch):
    dong = [{"vai_tro": v, "bien": b, "khai_niem": b, "cong_cu": c} for v, b, c in (
        ("ket_cuc_chinh", "tscore_3nam", "Phiếu kết quả đo mật độ xương"),
        ("phoi_nhiem", "ppi", "Đơn thuốc cấp phát (mã ATC A02BC)"),
        ("ket_cuc_phu", "loang_xuong", "Tính từ T-score lần đo thứ hai, ngưỡng −2,5 cố định trước"))]
    monkeypatch.setattr(QD, "ma_tran", lambda *_a: dong)
    ra = QD.rut(tmp_path, "ZZ-THU", {"gate_params": {"G1": {"design": "cohort"}}})
    assert ra["data_source"][0].startswith("Phiếu kết quả đo mật độ xương; Đơn thuốc cấp phát (mã ATC A02BC) (")
    assert ra["instrument"][0]["source"] == "Phiếu kết quả đo mật độ xương; Đơn thuốc cấp phát (mã ATC A02BC)"
    assert not QD.nguon_la_quy_tac_tinh("Phiếu nhập trên máy tính bảng")


# ─────────────────────────── kết cục phụ: SAP hứa thước đo nào thì tính thước đo đó ───────────────────────
def _dong_phu(cach):
    return f"- **Kết cục phụ 1:** Tỷ lệ đạt đích — biến `dat_dich`; phân tích: {cach}; diễn giải thăm dò"


@pytest.mark.parametrize("cach, ten", [
    ("tỷ lệ từng nhóm, hiệu số nguy cơ thô và tỷ số nguy cơ (RR) kèm KTC 95%", "tỷ số nguy cơ (RR)"),
    ("hồi quy logistic đa biến, OR hiệu chỉnh kèm KTC 95%", "tỷ số chênh (OR)"),
    ("đường Kaplan–Meier, tỷ số nguy cơ tức thời kèm KTC 95%", ""),
    ("RR, hoặc OR khi mô hình Poisson không hội tụ", ""),
    ("trung bình từng nhóm, hiệu số trung bình kèm KTC 95%", ""),
])
def test_doc_thuoc_do_ket_cuc_phu_cua_sap(cach, ten):
    assert HD.thuoc_do_phu(_dong_phu(cach))[0] == ten


@pytest.mark.parametrize("cach, kieu, loi", [
    ("tỷ số nguy cơ (RR) kèm KTC 95%", "binary", True),
    ("tỷ số nguy cơ (RR) kèm KTC 95%", None, True),
    ("tỷ số nguy cơ (RR) kèm KTC 95%", "poisson_pr", False),
    ("tỷ số chênh (OR) kèm KTC 95%", "poisson_pr", True),
    ("tỷ số chênh (OR) kèm KTC 95%", "binary", False),
    ("tỷ lệ từng nhóm", "binary", False),
])
def test_dac_ta_phai_tinh_dung_thuoc_do_sap_da_hua(cach, kieu, loi):
    hd = {"noi_dung": {"muc": {"2": {"tieu_de": "KẾT CỤC", "dong": [_dong_phu(cach)]}}}}
    ds = [{"id": "KP", "vai": "phu", "tham_so": {"outcome": "dat_dich", "group": "nhom",
                                                 **({"outcome_type": kieu} if kieu else {})}}]
    assert bool(HD.kiem_thuoc_do_phu_sap(ds, hd, ["dat_dich", "nhom"])) is loi


def test_khuon_sap_va_bo_dung_dac_ta_cung_thuoc_do():
    """Câu khuôn của SAP, luật đọc và bộ dựng đặc tả phải khớp nhau ở cả hai loại thiết kế."""
    dc = {"ten": "Tỷ lệ đạt đích", "bien": [("dat_dich", "nhi_phan")], "trang_thai": "co", "cach": "", "ly_do": ""}
    bs = {"bo_bien": [(b,) for b in ("dat_dich", "ha", "nhom")],
          "ma_tran": [("1", "đạt đích", "ket_cuc_phu", "dat_dich", "nhi_phan")]}
    for tk, chu, kieu in (("rct", "RR hiệu chỉnh cùng hiệp biến", "poisson_pr"),
                          ("cohort", "RR hiệu chỉnh cùng hiệp biến", "poisson_pr"),
                          ("case_control", "OR hiệu chỉnh cùng hiệp biến", "binary")):
        dong = "- **Kết cục phụ 1:** " + G4._dong_ket_cuc_phu("Tỷ lệ đạt đích", dc, tk, False)
        assert chu in dong and ("hiệu số nguy cơ" in dong) is (tk != "case_control"), dong
        ra = TV.TronVong._dac_ta_ket_cuc_phu({"outcome": "ha", "group": "nhom"}, [], dong, bs)
        assert [x["tham_so"]["outcome_type"] for x in ra] == [kieu]


def test_kiem_dac_ta_goi_luat_thuoc_do_ket_cuc_phu():
    import ast  # noqa: PLC0415

    goi = {n.func.attr for n in ast.walk(ast.parse((ROOT / "tools" / "chay_sap_g6.py").read_text(encoding="utf-8")))
           if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert "kiem_thuoc_do_phu_sap" in goi
