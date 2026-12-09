# -*- coding: utf-8 -*-
"""Engine «Bản đồ chứng cứ» (`tools/ban_do_chung_cu.py`) — 08/12/2026. Ngoại tuyến, hồ sơ giả.

Chốt: ma trận can thiệp/phơi nhiễm × kết cục × thiết kế dựng quanh KHUNG do người khai (Snilstveit 2016, PMID 27387966);
không có khung ⇒ CHUA_KHAI_TRUC (máy không tự đặt trục); ô trống = «trống trong tập tìm», không phải «không có chứng
cứ» (White 2020, PMID 37016607); mã hoá tường minh thắng từ khoá; bản ghi không xếp được không rơi mất. Cần bác sĩ kiểm
chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import ban_do_chung_cu as BD  # noqa: E402

KHUNG = {"truc_can_thiep": [{"ma": "E1", "nhan": "Thời gian chờ", "tu_khoa": ["thời gian chờ", "waiting time"]},
                            {"ma": "E2", "nhan": "Nhân viên y tế", "tu_khoa": ["nhân viên y tế", "staff"]}],
         "truc_ket_cuc": [{"ma": "O1", "nhan": "Hài lòng", "tu_khoa": ["hài lòng", "satisfaction"]}]}


def _t3(**them) -> dict:
    co_so = {"sang_loc": [
        {"pmid": "1", "thiet_ke_that": "Cắt ngang, 5 cơ sở", "lien_quan": "truc_tiep",
         "tom_tat": "Thời gian chờ dài gắn với mức hài lòng thấp."},
        {"pmid": "2", "thiet_ke_that": "Đoàn hệ hồi cứu", "lien_quan": "gian_tiep",
         "tom_tat": "Thái độ nhân viên y tế và mức hài lòng."},
        {"pmid": "3", "thiet_ke_that": "Cắt ngang", "lien_quan": "khong", "tom_tat": "Thời gian chờ và hài lòng."}],
        "nguon_bo_sung": [], "khung_ban_do": KHUNG}
    co_so.update(them)
    return co_so


def _o(kq: dict) -> dict:
    return {(x["can_thiep"], x["ket_cuc"]): x for x in kq["o"]}


# ── ma trận và khoảng trống
def test_ma_tran_va_trang_thai_o():
    kq = BD.lap_ban_do(_t3(), study="gia")
    o = _o(kq)
    assert o[("E1", "O1")]["trang_thai"] == BD.CO_TRUC_TIEP and o[("E1", "O1")]["ban_ghi"] == ["PMID 1"]
    assert o[("E2", "O1")]["trang_thai"] == BD.CHI_GIAN_TIEP
    assert kq["ket_luan"] == BD.CO_KHOANG_TRONG
    assert [k["o"] for k in kq["khoang_trong"]] == ["E2×O1"]
    assert o[("E1", "O1")]["thiet_ke"] == {"CAT_NGANG": 1} and o[("E2", "O1")]["thiet_ke"] == {"DOAN_HE": 1}
    assert "PMID 27387966" in " ".join(kq["can_cu"]) and kq["disclaimer"] == "Cần bác sĩ kiểm chứng."


def test_o_khong_ban_ghi_la_trong_tap_tim_khong_phai_khong_co_chung_cu():
    khung = dict(KHUNG, truc_ket_cuc=KHUNG["truc_ket_cuc"] + [{"ma": "O2", "nhan": "Tái khám",
                                                                "tu_khoa": ["tái khám"]}])
    kq = BD.lap_ban_do(_t3(), khung)
    assert _o(kq)[("E1", "O2")]["trang_thai"] == BD.TRONG_TAP_TIM
    assert "không phải «không có chứng cứ»" in kq["pham_vi"]


def test_moi_o_co_truc_tiep():
    t3 = _t3()
    t3["sang_loc"][1]["lien_quan"] = "truc_tiep"
    assert BD.lap_ban_do(t3)["ket_luan"] == BD.MOI_O_CO_TRUC_TIEP


def test_ban_ghi_lien_quan_khong_bi_loai():
    kq = BD.lap_ban_do(_t3())
    assert kq["so_ban_ghi"] == 2 and "PMID 3" not in _o(kq)[("E1", "O1")]["ban_ghi"]


def test_khu_trung_giua_cac_nhom():
    t3 = _t3(nguon_bo_sung=[{"pmid": "1", "tieu_de": "Waiting time and satisfaction", "lien_quan": "truc_tiep"}])
    kq = BD.lap_ban_do(t3)
    assert kq["so_ban_ghi"] == 2 and _o(kq)[("E1", "O1")]["so_ban_ghi"] == 1


# ── không tự đặt trục
@pytest.mark.parametrize("khung", [None, {}, {"truc_can_thiep": KHUNG["truc_can_thiep"]}])
def test_khong_khung_la_chua_khai_truc(khung):
    t3 = _t3()
    t3.pop("khung_ban_do")
    kq = BD.lap_ban_do(t3, khung)
    assert kq["ket_luan"] == BD.CHUA_KHAI_TRUC and kq["o"] == [] and "không tự đặt trục" in kq["viec_can_lam"]
    assert kq["phan_bo_thiet_ke"] == {"CAT_NGANG": 1, "DOAN_HE": 1}


# ── mã hoá tường minh, mã lạ, chưa xếp
def test_ma_hoa_tuong_minh_thang_tu_khoa():
    t3 = _t3()
    t3["sang_loc"][0]["can_thiep"] = ["E2"]
    kq = BD.lap_ban_do(t3)
    assert _o(kq)[("E2", "O1")]["ban_ghi"] == ["PMID 1", "PMID 2"] and _o(kq)[("E1", "O1")]["so_ban_ghi"] == 0
    assert kq["so_xep_tuong_minh"] == 1


def test_ma_la_duoc_bao():
    t3 = _t3()
    t3["sang_loc"][0]["ket_cuc"] = ["O9"]
    kq = BD.lap_ban_do(t3)
    assert any("O9" in x for x in kq["loi_khung"])
    assert any(c["ban_ghi"] == "PMID 1" for c in kq["chua_xep"])


def test_ban_ghi_chi_khop_mot_truc_nam_o_chua_xep():
    t3 = _t3()
    t3["sang_loc"].append({"pmid": "4", "thiet_ke_that": "Cắt ngang", "lien_quan": "truc_tiep",
                           "tom_tat": "Thời gian chờ tại khoa khám bệnh."})
    kq = BD.lap_ban_do(t3)
    assert {"ban_ghi": "PMID 4", "ly_do": "không xếp được trục kết cục"} in kq["chua_xep"]


def test_khop_nguyen_tu():
    khung = {"truc_can_thiep": [{"ma": "E1", "nhan": "ACE", "tu_khoa": ["ACE"]}],
             "truc_ket_cuc": [{"ma": "O1", "nhan": "Hài lòng", "tu_khoa": ["hài lòng"]}]}
    t3 = {"sang_loc": [{"pmid": "9", "lien_quan": "truc_tiep", "tom_tat": "Workplace hài lòng."}]}
    assert BD.lap_ban_do(t3, khung)["chua_xep"][0]["ban_ghi"] == "PMID 9"


def test_tieu_de_tu_pubmed_raw_dung_de_khop():
    khung = {"truc_can_thiep": [{"ma": "E1", "nhan": "Chờ", "tu_khoa": ["waiting time"]}],
             "truc_ket_cuc": [{"ma": "O1", "nhan": "Hài lòng", "tu_khoa": ["satisfaction"]}]}
    t3 = {"sang_loc": [{"pmid": "7", "lien_quan": "truc_tiep", "tom_tat": "Không có từ khoá tiếng Anh."}]}
    kq = BD.lap_ban_do(t3, khung, {"7": "Waiting time and patient satisfaction"})
    assert _o(kq)[("E1", "O1")]["ban_ghi"] == ["PMID 7"]


# ── chuẩn hoá thiết kế
@pytest.mark.parametrize("mo_ta,ma", [
    ("Tổng quan hệ thống và phân tích gộp 12 RCT", "SR_MA"),
    ("Scoping review", "TONG_QUAN_KHAC"),
    ("Hướng dẫn thực hành ADA 2026", "HUONG_DAN"),
    ("Thử nghiệm ngẫu nhiên cụm, 40 phòng khám", "RCT"),
    ("Cắt ngang, chọn mẫu ngẫu nhiên đơn", "CAT_NGANG"),
    ("Chọn ngẫu nhiên 300 người bệnh rồi khảo sát cắt ngang", "CAT_NGANG"),
    ("Chuỗi thời gian ngắt quãng", "CAN_THIEP_KHONG_NN"),
    ("Đoàn hệ hồi cứu, dữ liệu EHR", "DOAN_HE"),
    ("Bệnh–chứng ghép cặp", "BENH_CHUNG"),
    ("Phỏng vấn sâu 20 người bệnh", "DINH_TINH"),
    ("Cắt ngang trên số liệu nền cohort PROVALID", "CAT_NGANG"),
    ("Cắt ngang, tuân thủ khuyến cáo ADA", "CAT_NGANG"),
    ("Phương pháp hỗn hợp: phỏng vấn sâu + khảo sát người bệnh", "HON_HOP"),
    ("Tổng quan (Kidney Int Rep)", "TONG_QUAN_KHAC"),
    ("Xã luận (editorial)", "Y_KIEN_HOI_NGHI"),
    ("Hồi cứu hồ sơ bệnh án điện tử", "CHUA_RO"),
    ("Báo cáo hành chính", "CHUA_RO"),
    ("", "CHUA_RO"),
])
def test_phan_loai_thiet_ke(mo_ta, ma):
    assert BD.phan_loai_thiet_ke(mo_ta) == ma


# ── CLI + đọc hồ sơ đề tài
def test_cli_doc_ho_so_de_tai(tmp_path, capsys):
    d = tmp_path / "exports" / "de-tai-gia"
    d.mkdir(parents=True)
    (d / "G0_TONG_HOP_BANG_CHUNG_de-tai-gia.json").write_text(json.dumps(_t3(), ensure_ascii=False),
                                                              encoding="utf-8", newline="\n")
    assert BD.main(["--study", "de-tai-gia", "--goc", str(tmp_path), "--json"]) == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["ket_luan"] == BD.CO_KHOANG_TRONG and kq["study"] == "de-tai-gia"
    assert BD.main(["--study", "de-tai-gia", "--goc", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Cần bác sĩ kiểm chứng." in out and "E2×O1" in out


def test_cli_khung_tu_tep_ngoai(tmp_path, capsys):
    d = tmp_path / "exports" / "de-tai-gia"
    d.mkdir(parents=True)
    t3 = _t3()
    t3.pop("khung_ban_do")
    (d / "G0_TONG_HOP_BANG_CHUNG_de-tai-gia.json").write_text(json.dumps(t3, ensure_ascii=False),
                                                              encoding="utf-8", newline="\n")
    k = tmp_path / "khung.json"
    k.write_text(json.dumps(KHUNG, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert BD.main(["--study", "de-tai-gia", "--goc", str(tmp_path), "--khung", str(k), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["ket_luan"] == BD.CO_KHOANG_TRONG


def test_cli_thieu_ho_so_tra_ma_2(tmp_path):
    assert BD.main(["--study", "khong-co", "--goc", str(tmp_path)]) == 2


def test_so_yeu_cau_tro_engine_toi_ham_that():
    so = json.loads((REPO_ROOT / "config" / "yeu_cau_hoan_thien.json").read_text(encoding="utf-8"))
    e = next(x for x in so["engine"] if x["ten"] == "Evidence Mapping")
    assert e["trang_thai"] == "CO"
    assert {"tep": "tools/ban_do_chung_cu.py", "ham": "lap_ban_do"} in e["anh_xa"]
    assert "tests/test_ban_do_chung_cu_20261208.py" in e["test"]
