# -*- coding: utf-8 -*-
"""Bản thảo G7 nói đúng điều đề tài ĐÃ khai, không hỏi lại điều SAP đã trả lời; tái chạy G6 tách «chưa đo» khỏi «lệch»
(24/12/2026 — chạy trọn chín đề tài giả lập rồi đọc như phản biện).

Trước đợt này một bảng «Kiểm soát sai lệch» khuôn chung theo thiết kế được in vào mọi bản thảo. Bảng đó nói những việc
đề tài không làm, và làm ba mục của chuẩn báo cáo «đạt» giả: STARD 13a (che giấu kết quả khi đọc xét nghiệm), TRIPOD+AI
14 (tính công bằng), PRISMA 9 (cách trích dữ liệu). Bỏ bảng khuôn thì phải chép điều chủ nhiệm đã khai ở khoá đó."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import run_g7_auto as G7  # noqa: E402
import tai_chay_g6 as TC  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

BIEN_PHAP = "Tìm nhiều nguồn; hai người sàng lọc và trích độc lập; đánh giá nguy cơ sai lệch từng thử nghiệm"
SO_SAI_LECH = [{"sai_lech": "Sai lệch chọn mẫu", "bien_phap": "Mời liên tiếp", "chieu": "làm tỷ lệ cao hơn thật"}]


def _meta(d: Path, g1: dict, **pi) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "study_meta.json").write_text(json.dumps({"gate_params": {"G1": g1}, **pi}, ensure_ascii=False),
                                       encoding="utf-8", newline="\n")
    return d


# ── kiểm soát sai lệch: chép lời khai, không in khuôn chung ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("tk", ["sr_ma", "diagnostic", "prediction", "rct", "cohort"])
def test_bien_phap_khai_thanh_cau_thi_chep_vao_phuong_phap(tk):
    van = "\n".join(G7.muc_sai_lech_g7([("Khuôn chung", "Làm mù nếu khả thi")], tk, BIEN_PHAP))
    assert "hai người sàng lọc và trích độc lập" in van and "Làm mù nếu khả thi" not in van and "[CẦN" not in van


def test_so_tung_nguon_da_chot_thang_loi_khai_thanh_cau():
    van = "\n".join(G7.muc_sai_lech_g7(SO_SAI_LECH, "cohort", BIEN_PHAP))
    assert "| Sai lệch chọn mẫu | Mời liên tiếp |" in van and BIEN_PHAP not in van


def test_chua_khai_gi_thi_quan_sat_co_o_cho_thu_nghiem_khong_in():
    khuon = [("Selection bias", "Chọn mẫu đại diện")]
    assert "[CẦN" in "\n".join(G7.muc_sai_lech_g7(khuon, "cohort")) and G7.muc_sai_lech_g7(khuon, "rct") == []


def test_loi_khai_sai_lech_lam_prisma_9_dat_that():
    """Lời khai «hai người … trích độc lập» là điều PRISMA 2020 mục 9 hỏi; vắng lời khai ⇒ mục còn thiếu."""
    def trang_thai(bp: str) -> str:
        van = "\n".join(["# Tổng quan", "", "## PHƯƠNG PHÁP (Methods)", "",
                         *G7.muc_sai_lech_g7([], "sr_ma", bp), "Không liên hệ tác giả để xin thêm dữ liệu.  ", ""])
        return {r.ma: r.trang_thai for r in TB.doi_chieu_ban_thao(van, "sr_ma", co_so_lieu=True)["ket_qua"]
                if r.chuan == "PRISMA 2020"}["9"]

    assert trang_thai(BIEN_PHAP) == "dat" and trang_thai("") != "dat"


# ── chẩn đoán, dự báo: hai khoá đề cương nộp đã in, bản thảo phải in cùng ─────────────────────────────────────────────
def test_chan_doan_in_cach_che_giau_ket_qua(tmp_path):
    loi = "Chỉ số được tính trước khi có kết quả tiêu chuẩn tham chiếu; người đọc chuẩn tham chiếu không biết chỉ số"
    d = _meta(tmp_path / "a", {"blinding": loi})
    van = "\n".join(G7.khoi_chuan_bao_cao_g7(d, "X", "diagnostic")["phuong_phap_3"])
    assert loi in van
    trong = "\n".join(G7.khoi_chuan_bao_cao_g7(_meta(tmp_path / "b", {}), "X", "diagnostic")["phuong_phap_3"])
    assert "*Che giấu kết quả giữa xét nghiệm đánh giá và chuẩn tham chiếu:* [CẦN" in trong


def test_du_bao_in_tinh_cong_bang_cua_mo_hinh(tmp_path):
    loi = "Hiệu năng phân biệt được ước lượng riêng ở nam và nữ"
    van = "\n".join(G7.khoi_chuan_bao_cao_g7(_meta(tmp_path / "a", {}, model_fairness_approach=loi), "X",
                                             "prediction")["phuong_phap_3"])
    assert f"*Tính công bằng của mô hình:* {loi}" in van
    trong = "\n".join(G7.khoi_chuan_bao_cao_g7(_meta(tmp_path / "b", {}), "X", "prediction")["phuong_phap_3"])
    assert "*Tính công bằng của mô hình:* [CẦN" in trong


def test_hai_khoa_moi_nam_trong_danh_sach_dac_ta_ban_thao():
    assert {"bias_controls", "model_fairness_approach"} <= set(G7.KHOA_DAC_TA_BAN_THAO)


# ── nhiều phép so sánh: Hạn chế phải nói ─────────────────────────────────────────────────────────────────────────────
def _chi_muc(d: Path, tham_do: list, trang_thai: str = "THAM_DO") -> Path:
    d.mkdir(parents=True, exist_ok=True)
    pt = [{"id": "chinh", "vai": "chinh", "mo_ta": "Kết cục chính"},
          {"id": "nc", "vai": "nhom_con", "mo_ta": "Nhóm nhỏ: nữ"},
          {"id": "th", "vai": "phu", "mo_ta": "Tác hại: biến cố bất lợi"},
          {"id": "phu", "vai": "phu", "mo_ta": "Tuân thủ"}]
    (d / G7.TEP_SAP_KET_QUA_G6).write_text(json.dumps(
        {"phan_tich": pt, "da_so_sanh": {"trang_thai": trang_thai, "tham_do": tham_do}}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    return d


def test_han_che_neu_dung_loai_phan_tich_chua_hieu_chinh(tmp_path):
    cau = "".join(G7.han_che_da_so_sanh_g7(_chi_muc(tmp_path, ["nc", "th", "phu"])))
    assert cau.startswith("Phân tích phân nhóm, so sánh tác hại và phân tích kết cục phụ không được hiệu chỉnh")
    assert "chỉ để tạo giả thuyết" in cau
    cau = "".join(G7.han_che_da_so_sanh_g7(_chi_muc(tmp_path, ["nc"], "DA_HIEU_CHINH")))
    assert cau.startswith("Ngoài các phân tích đã hiệu chỉnh đa so sánh, phân tích phân nhóm không được")


def test_han_che_khong_lap_loi_tac_gia_va_khong_bia_khi_khong_tham_do(tmp_path):
    d = _chi_muc(tmp_path, ["nc"])
    assert G7.han_che_da_so_sanh_g7(d, "Chúng tôi làm nhiều phép so sánh nên cần thận trọng.") == []
    assert G7.han_che_da_so_sanh_g7(_chi_muc(tmp_path, [])) == []
    assert G7.han_che_da_so_sanh_g7(tmp_path / "khong-co") == []


# ── thiết kế cụm: phân tích phụ không hỏi lại điều SAP đã trả lời ────────────────────────────────────────────────────
def _tom_tat_cum(co_mo_hinh: bool) -> dict:
    po = {"outcome": "dat", "outcome_type": "binary", "groups": ["0", "1"],
          "group_0": {"n": 80, "events": 30, "pct": 37.5}, "group_1": {"n": 80, "events": 44, "pct": 55.0},
          "or_crude": 2.04, "ci_95": [1.09, 3.83], "p_value": 0.026, "test_used": "Chi-square", "risk_diff": 0.175,
          "risk_diff_ci_95": [0.023, 0.327],
          "cum": {"cot": "co_so", "so_cum": 12, "n": 160, "or_cum": 2.04, "ci_95_cum": [0.9, 4.6], "p_cum": 0.08,
                  "risk_diff_cum": 0.175, "risk_diff_ci_95_cum": [-0.02, 0.37], "p_rd_cum": 0.081}}
    tt = {"n_total": 160, "primary_outcome": po}
    if co_mo_hinh:
        tt["poisson_pr"] = {"model": "poisson", "n": 160, "cov_type": "cluster",
                            "results": [{"variable": "nhom", "PR_adj": 1.46, "CI_95": [0.98, 2.2], "p": 0.063}]}
    return tt


@pytest.mark.parametrize("co_mo_hinh, nhan", [(True, "Ước lượng thô có hiệu chỉnh cụm"),
                                              (False, "Ước lượng theo thiết kế cụm")])
def test_phan_tich_phu_theo_cum_chi_ghi_doi_chieu_khong_hoi(co_mo_hinh, nhan):
    van = "\n".join(G7._khoi_mac_dinh_g6(_tom_tat_cum(co_mo_hinh), "t.json", "G6_NC", {}))
    assert "[CẦN THỐNG KÊ VIÊN — các ước lượng thô" not in van and "CHÍNH theo thiết kế cụm" not in van
    assert nhan in van and "chỉ để đối chiếu, không phải ước lượng của phân tích này theo SAP" in van


def test_phan_tich_do_nhay_theo_cum_cung_khong_hoi():
    khoi, _ = G7._khoi_theo_vai_g6(_tom_tat_cum(False), "t.json", "G6_DN", None, {}, G7.NHAN_UOC_LUONG_DO_NHAY)
    van = "\n".join(khoi)
    assert "[CẦN THỐNG KÊ VIÊN — các ước lượng thô" not in van
    assert "không phải ước lượng của phân tích độ nhạy này" in van


def test_phan_tich_chinh_chua_ro_vai_van_hoi_thong_ke_vien():
    van = "\n".join(G7._khoi_uoc_luong_g6(_tom_tat_cum(False), "t.json"))
    assert "[CẦN THỐNG KÊ VIÊN — các ước lượng thô" in van and "Ước lượng CHÍNH theo thiết kế cụm" in van


# ── tái chạy G6: R không chạy xong ở một lượt là CHƯA ĐO, không phải «ra số khác» ─────────────────────────────────────
def _tom_tat_boot(r, tt_r, c: float = 0.6976) -> dict:
    return {"dac_thu": {"bootstrap": {"c_hieu_chinh": c, "r": r, "kiem_cheo_r": tt_r}}}


SO_R = {"c_hieu_chinh": 0.6989, "mcse_c": 0.0009}


def _luot(d: Path, tom: dict) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "G6_B_analysis_summary.json").write_text(json.dumps(tom), encoding="utf-8", newline="\n")
    return d


CM = {"phan_tich": [{"id": "B", "vai": "do_nhay", "gate": "G6_B", "trang_thai": "DA_CHAY", "uoc_luong": None}]}


@pytest.mark.parametrize("tt_r", ["CHUA_CHAY", None, "KHONG_DO_DUOC"])
def test_so_r_cua_kiem_cheo_khong_tinh_vao_tai_chay(tmp_path, tt_r):
    """Lượt tái chạy không gọi kiểm chéo ⇒ số của R luôn vắng; ước lượng của chính phân tích trùng khít thì là khớp."""
    dc = TC.doi_chieu_luot(_luot(tmp_path / "a", _tom_tat_boot(SO_R, "KHOP")),
                           _luot(tmp_path / "b", _tom_tat_boot(None, tt_r)), CM, CM)
    m = dc["phan_tich"][0]
    assert dc["ket"] == m["trang_thai"] == "KHOP" and m["so_lech"] == 0 and m["so_doi_chieu"] == 1, dc


def test_so_python_khac_van_la_lech(tmp_path):
    dc = TC.doi_chieu_luot(_luot(tmp_path / "a", _tom_tat_boot(SO_R, "KHOP")),
                           _luot(tmp_path / "b", _tom_tat_boot(None, "CHUA_CHAY", c=0.71)), CM, CM)
    assert dc["ket"] == "LECH"


def test_he_so_tuong_quan_ten_r_van_phai_trung(tmp_path):
    """Khoá `r` không đứng cạnh `kiem_cheo_r` là ước lượng thật (hệ số tương quan) — khác là lệch."""
    a, b = (_luot(tmp_path / t, {"tuong_quan": {"r": x, "n": 90}}) for t, x in (("a", 0.41), ("b", 0.52)))
    assert TC.doi_chieu_luot(a, b, CM, CM)["ket"] == "LECH"


def test_khoi_chi_muc_khac_khi_ban_sao_loi_khong_bi_goi_la_lech(tmp_path):
    """Bản sao không chạy được phân tích nào ⇒ khối tính từ các phân tích đương nhiên khác — vẫn là chưa đo được."""
    a, b = _luot(tmp_path / "a", _tom_tat_boot(None, None)), tmp_path / "b"
    b.mkdir()
    goc = {**CM, "gia_dinh": {"so_phep": 4}}
    loi = {**CM["phan_tich"][0], "trang_thai": "LOI", "ly_do": "SAP chưa khoá"}
    moi = {"phan_tich": [loi], "gia_dinh": {"so_phep": 0}}
    dc = TC.doi_chieu_luot(a, b, goc, moi)
    assert dc["khoi_chi_muc"]["gia_dinh"]["so_lech"] == 1 and dc["ket"] == "KHONG_DO_DUOC", dc
