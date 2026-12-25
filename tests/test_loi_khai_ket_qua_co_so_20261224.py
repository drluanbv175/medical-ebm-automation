"""24/12/2026 — lời khai kết quả riêng của biến thể phải kèm số; Tóm tắt chỉ một dòng nguồn dữ liệu.

Đọc bài mô phỏng thử nghiệm đích như phản biện: câu «người kết thúc theo dõi trước 3 năm chủ yếu do mất dấu, tỷ lệ
tương tự giữa hai nhóm» không có con số nào mà TARGET 2025 mục 10 vẫn chấm đạt; câu dữ liệu thiếu nói «người thiếu kết
cục … loại khỏi phân tích» trong khi không ai thiếu; Tóm tắt có hai dòng «Nguồn dữ liệu». Bài triển khai: StaRI mục 18
đạt với câu «tăng dần trong sáu tháng đầu» không kèm tỷ lệ.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import types
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import gia_lap_tron_vong as GL  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KC  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402

TTE, TK = "target_trial_emulation", "implementation"
CAU_CU = ("*Thời gian theo dõi và số người kết thúc theo dõi theo từng lý do:* thời gian theo dõi tính từ mốc 0 ở cả "
          "hai chiến lược; người kết thúc theo dõi trước 3 năm chủ yếu do mất dấu (không còn lần khám), tỷ lệ tương tự "
          "giữa hai nhóm; tử vong trước gãy xương được ghi nhận riêng theo từng chiến lược.")
CAU_MOI = ("*Thời gian theo dõi và số người kết thúc theo dõi theo từng lý do:* thời gian theo dõi tính từ mốc 0; nhóm "
           "khởi trị PPI (1847 người) có trung vị 21 tháng (tứ phân vị 14–29), 245 người dừng theo dõi vì gãy xương, "
           "16 người đủ 3 năm và 1586 người không còn lần khám trước thời hạn đó.")


def _dat(chuan: str, muc: str, dong: str) -> bool:
    return all(KC._tim(y.mau, [(1, dong)], y.nhan) for y in TB._GHI_DE[(chuan, muc)]["yeu_to"])


# ═══════════════════════════════════ K18
@pytest.mark.parametrize("dong, dat", [
    (CAU_MOI, True), (CAU_CU, False),
    # chỉ có cỡ nhóm và một lý do có số ⇒ chưa phải «số người theo từng lý do»
    ("Theo dõi trung vị 21 tháng ở nhóm khởi trị (1870 người): chủ yếu do mất dấu.", False),
    ("Theo dõi trung vị 21 tháng; mất dấu 1613 người ở nhóm khởi trị.", False),
    ("Theo dõi trung vị 21 tháng; nhóm khởi trị mất dấu 1613 người, tử vong 21/1870; nhóm kia mất dấu 4042 người.",
     True)])
def test_target_10_doi_so_nguoi_theo_tung_ly_do(dong, dat):
    assert _dat("TARGET 2025", "10", dong) is dat


@pytest.mark.parametrize("dong, dat", [
    ("Tuổi và đơn thuốc đủ ở mọi người; người thiếu kết cục 3 năm được mô tả theo từng chiến lược và loại khỏi phân "
     "tích.", False),
    ("Số người thiếu dữ liệu ở các biến (tuổi, giới): nhóm khởi trị: không người nào trong 1847 người.", True),
    ("Thiếu mã chẩn đoán ở 12/1847 người nhóm khởi trị và 30/4435 người nhóm kia.", True)])
def test_target_11_doi_tan_suat_thieu(dong, dat):
    assert _dat("TARGET 2025", "11", dong) is dat


@pytest.mark.parametrize("dong, dat", [
    ("*Kết cục triển khai quan sát được:* tỷ lệ lần khám được đo lại tăng dần trong sáu tháng đầu rồi giữ ở mức mục "
     "tiêu; kết cục triển khai báo cáo tách khỏi kết cục sức khoẻ.", False),
    ("Kết cục chính: tỷ lệ kiểm soát huyết áp thay đổi 16,2 điểm % (KTC 95% 11,5 đến 20,8).", False),
    ("*Kết cục triển khai quan sát được:* tỷ lệ lần khám được đo lại tăng từ 41% lên 82% ở tháng thứ sáu.", True)])
def test_stari_18_doi_ty_le_cua_chien_luoc_trien_khai(dong, dat):
    assert _dat("StaRI 2017", "18", dong) is dat


# ═══════════════════════════════════ bản thảo G7
def _meta(ma: str, loi: dict, **khoi) -> dict:
    return {"gate_params": {"G1": {BT.KHOA_G1: {"ma": ma, **khoi}}, "G7": {"bien_the_bao_cao": loi}}}


def _dong_co(ra: dict, nhan: str) -> str:
    return next(x for ds in ra.values() for x in ds if nhan in x)


def test_ban_thao_them_o_cho_khi_loi_khai_khong_kem_so():
    ra = G7._khoi_bien_the_ke_thua_g7(_meta(TTE, {
        "theo_doi_thuc_te": "Người kết thúc theo dõi trước 3 năm chủ yếu do mất dấu, tỷ lệ tương tự giữa hai nhóm",
        "du_lieu_thieu_thuc_te": "Không người nào trong 6282 người thiếu biến nào",
        "khac_biet_dich_mo_phong": "Thuốc mua ngoài không ghi trong hồ sơ"}), "cohort")
    thieu_so = _dong_co(ra, "Thời gian theo dõi và số người")
    assert "chủ yếu do mất dấu" in thieu_so and "[CẦN" in thieu_so and "theo từng nhóm" in thieu_so
    assert "[CẦN" not in _dong_co(ra, "Tần suất dữ liệu thiếu")  # có số
    assert "[CẦN" not in _dong_co(ra, "Khác biệt giữa thử nghiệm đích")  # chuẩn không đòi số ở mục này


def test_muc_can_so_deu_co_trong_so_bien_the():
    for ma, bt in BT.BIEN_THE.items():
        assert set(bt.get("bao_cao_can_so", ())) <= {k for k, _n, _c in bt.get("bao_cao_tac_gia", ())}, ma
    assert BT.BIEN_THE[TTE]["bao_cao_can_so"] and BT.BIEN_THE[TK]["bao_cao_can_so"]


@pytest.mark.parametrize("khoi, so_dong_record", [
    ({"nguon_du_lieu": "hồ sơ bệnh án điện tử ngoại trú của một bệnh viện"}, 0), ({}, 1)])
def test_tom_tat_chi_mot_dong_nguon_du_lieu(tmp_path, khoi, so_dong_record):
    """Biến thể đã nêu nguồn ở Tóm tắt ⇒ khối RECORD không in dòng thứ hai; chưa khai nguồn ⇒ giữ dòng RECORD."""
    meta = _meta(TTE, {}, **khoi)
    meta["gate_params"]["G1"]["data_collection_method"] = "Trích hồ sơ bệnh án điện tử"
    ra = G7._khoi_record_g7(tmp_path, meta, meta["gate_params"]["G1"], {}, "ZZ")
    assert sum("Data source" in x for x in ra["tom_tat"]) == so_dong_record
    thuong = {"gate_params": {"G1": {"data_collection_method": "Trích hồ sơ bệnh án điện tử"}}}
    assert "Data source" in G7._khoi_record_g7(tmp_path, thuong, thuong["gate_params"]["G1"], {}, "ZZ")["tom_tat"][0]


# ═══════════════════════════════════ bộ giả lập đếm từ dữ liệu đã khoá
KH = {"nhom": "nhom", "ten_nhom": {"1": "khởi trị", "0": "không khởi trị"}, "thoi_gian": "t", "don_vi": "tháng",
      "han": 36, "ten_han": "đủ 3 năm", "bien_co": "kc", "ten_bien_co": "gãy xương",
      "bien": {"tuoi": "tuổi", "kc": "kết cục"}}
LOI = {"theo_doi_thuc_te": "Từ mốc 0; {THEO_DOI}", "du_lieu_thieu_thuc_te": "{THIEU}",
       "khac_biet_dich_mo_phong": "Giữ nguyên"}


def _tv(tmp_path: Path, hang: list) -> types.SimpleNamespace:
    if hang:
        with (tmp_path / "khoa.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(hang[0]))
            w.writeheader()
            w.writerows(hang)
        (tmp_path / "DATA_LOCK_manifest.json").write_text(json.dumps({"locked_dataset_path": "khoa.csv"}),
                                                          encoding="utf-8", newline="\n")
    return types.SimpleNamespace(out=tmp_path)


def test_dem_theo_doi_tu_du_lieu_khoa_cong_dung_co_nhom(tmp_path):
    hang = [{"nhom": g, "tuoi": "" if i == 0 and g == "1" else "60", "t": str(t), "kc": k}
            for g, ds in (("1", [(12, "1"), (36, "1"), (36, "0"), (20, "0"), (24, "0.0")]),
                          ("0", [(36, "0"), (36, "0"), (10, "0")])) for i, (t, k) in enumerate(ds)]
    ra = GL.TronVong._dem_theo_doi(_tv(tmp_path, hang), KH, LOI)
    # người có biến cố đúng lúc đủ 36 tháng tính vào «gãy xương», không tính hai lần
    assert "nhóm khởi trị (5 người) có trung vị 24 tháng (tứ phân vị 20–36), 2 người dừng theo dõi vì gãy xương, " \
           "1 người đủ 3 năm và 2 người không còn lần khám" in ra["theo_doi_thuc_te"]
    assert "nhóm không khởi trị (3 người) có trung vị 36 tháng" in ra["theo_doi_thuc_te"]
    assert "2 người đủ 3 năm và 1 người không còn lần khám" in ra["theo_doi_thuc_te"]
    assert "nhóm khởi trị: tuổi 1 người" in ra["du_lieu_thieu_thuc_te"]
    assert "nhóm không khởi trị: không người nào trong 3 người" in ra["du_lieu_thieu_thuc_te"]
    assert ra["khac_biet_dich_mo_phong"] == "Giữ nguyên" and "{" not in "".join(ra.values())


def test_chua_co_du_lieu_khoa_thi_bo_loi_khai_con_cho_trong(tmp_path):
    assert GL.TronVong._dem_theo_doi(_tv(tmp_path, []), KH, LOI) == {"khac_biet_dich_mo_phong": "Giữ nguyên"}


def test_kich_ban_khong_con_cau_ket_qua_khong_so():
    kho = GL._kich_ban_kho()
    tte = kho["thuan_tap_mo_phong_tn_dich"]["ho_so_tron_vong"]
    assert tte["tac_gia_G7"]["bien_the_bao_cao"]["du_lieu_thieu_thuc_te"] == "{THIEU}" and tte["dem_tu_du_lieu_khoa"]
    tk = kho["thuan_tap_trien_khai"]["ho_so_tron_vong"]["tac_gia_G7"]["bien_the_bao_cao"]
    assert re.search(TB.SO_DEM_KET_QUA_BT, tk["ket_qua_trien_khai"], re.IGNORECASE)
