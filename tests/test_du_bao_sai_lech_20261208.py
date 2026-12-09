# -*- coding: utf-8 -*-
"""Engine «Dự báo sai lệch» (`tools/du_bao_sai_lech.py`) — 08/12/2026. Ngoại tuyến, hồ sơ giả.

Chốt: bảy miền ROBINS-E (PMID 38555664) — áp dụng đúng theo thiết kế/mục tiêu; tín hiệu suy từ hồ sơ; KHOẢNG TRỐNG =
miền có tín hiệu mà đề cương chưa khai; chiều chỉ đọc từ lập luận PI, không tự suy (Jurek 2005, PMID 15802377);
độ lớn không dự báo bằng con số, chỉ kiểm kế hoạch định lượng (Lash 2014, PMID 25080530). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import du_bao_sai_lech as DB  # noqa: E402

G4_KHOA = {"status": "PASS_G4_SAP_LOCKED"}


def _sl(sai_lech: str, chieu: str = "", bien_phap: str = "biện pháp", trang_thai: str = "khống chế") -> dict:
    return {"sai_lech": sai_lech, "bien_phap": bien_phap, "chieu": chieu, "trang_thai": trang_thai}


def _meta(g3=None, **g1) -> dict:
    co_so = {"design": "cross_sectional",
             "association_measures": ["prevalence", "or"],
             "sampling_design": ["ngau_nhien_don"],
             "recruitment_strategy": "Lập khung mẫu là danh sách rồi chọn ngẫu nhiên đơn.",
             "data_collection_method": "Trích từ hồ sơ bệnh án điện tử có sẵn",
             "primary_outcome": {"name": "Được xét nghiệm", "measure": "trích từ hồ sơ bệnh án"},
             "inclusion_criteria": ["Từ 18 tuổi"],
             "non_response_plan": "",
             "bias_controls": [_sl("Nhiễu", "ước lượng cao hơn thực tế"), _sl("Sai lệch đo phơi nhiễm"),
                               _sl("Sai lệch chọn mẫu"), _sl("Dữ liệu thiếu"), _sl("Sai lệch phân loại kết cục"),
                               _sl("Sai lệch báo cáo có chọn lọc")]}
    co_so.update(g1)
    return {"gate_params": {"G1": co_so, "G3": g3 or {}}}


def _mien(kq: dict) -> dict:
    return {m["ma"]: m for m in kq["mien"]}


# ── phạm vi và miền áp dụng
@pytest.mark.parametrize("tk", ["rct", "diagnostic_accuracy", ""])
def test_ngoai_pham_vi_quan_sat_khong_ap_dung(tk):
    kq = DB.du_bao(_meta(design=tk), G4_KHOA)
    assert kq["ket_luan"] == DB.KHONG_AP_DUNG and kq["mien"] == []


def test_chi_mo_ta_ty_le_thi_mien_nhieu_va_phoi_nhiem_khong_ap_dung():
    m = _mien(DB.du_bao(_meta(association_measures=["prevalence"]), G4_KHOA))
    assert m["D1"]["trang_thai"] == DB.KHONG_AP_DUNG and m["D2"]["trang_thai"] == DB.KHONG_AP_DUNG


def test_cat_ngang_khong_co_mien_can_thiep_sau_phoi_nhiem_doan_he_thi_can_nguoi():
    assert _mien(DB.du_bao(_meta(), G4_KHOA))["D4"]["trang_thai"] == DB.KHONG_AP_DUNG
    assert _mien(DB.du_bao(_meta(design="cohort"), G4_KHOA))["D4"]["trang_thai"] == DB.KHONG_DO_DUOC


def test_nhieu_luon_co_tin_hieu_khi_uoc_luong_lien_quan():
    assert _mien(DB.du_bao(_meta(), G4_KHOA))["D1"]["trang_thai"] == DB.CO_TIN_HIEU


# ── khoảng trống
def test_ho_so_khai_du_cac_mien_thi_khong_co_khoang_trong():
    kq = DB.du_bao(_meta(), G4_KHOA)
    assert kq["khoang_trong"] == [] and kq["ket_luan"] == "DA_PHU_MIEN_CO_TIN_HIEU"


def test_thieu_dong_sai_lech_phoi_nhiem_la_khoang_trong_D2():
    ds = [x for x in _meta()["gate_params"]["G1"]["bias_controls"] if "phơi nhiễm" not in x["sai_lech"]]
    kq = DB.du_bao(_meta(bias_controls=ds), G4_KHOA)
    assert "D2" in kq["khoang_trong"] and kq["ket_luan"] == "CAN_BO_SUNG"


def test_du_lieu_thieu_da_xu_ly_o_ke_hoach_khong_dap_ung_khong_tinh_khoang_trong():
    ds = [x for x in _meta()["gate_params"]["G1"]["bias_controls"] if "thiếu" not in x["sai_lech"]]
    assert "D5" in DB.du_bao(_meta(bias_controls=ds), G4_KHOA)["khoang_trong"]
    kq = DB.du_bao(_meta(bias_controls=ds, non_response_plan="Báo tỷ lệ thiếu dữ liệu từng biến"), G4_KHOA)
    assert "D5" not in kq["khoang_trong"]
    assert _mien(kq)["D5"]["phu_o_noi_khac"] == ["G1.non_response_plan"]


def test_sap_chua_khoa_la_tin_hieu_mien_bao_cao_chon_loc():
    ds = [x for x in _meta()["gate_params"]["G1"]["bias_controls"] if "chọn lọc" not in x["sai_lech"]]
    assert "D7" not in DB.du_bao(_meta(bias_controls=ds), G4_KHOA)["khoang_trong"]
    kq = DB.du_bao(_meta(bias_controls=ds), {"status": "READY_FOR_SIGNATURE"})
    assert "D7" in kq["khoang_trong"]
    assert "D7" in DB.du_bao(_meta(bias_controls=ds), None)["khoang_trong"]


def test_ket_cuc_tu_bao_cao_va_tu_ho_so_la_hai_tin_hieu_khac_nhau():
    tu_bao = _meta(primary_outcome={"name": "Hài lòng", "measure": "Mục Likert trên phiếu tự điền"},
                   data_collection_method="Phiếu tự điền khuyết danh; thời gian chờ lấy từ HIS có sẵn")
    th = _mien(DB.du_bao(tu_bao, G4_KHOA))["D6"]["tin_hieu"]
    assert any("tự báo cáo" in x for x in th) and not any("từ hồ sơ" in x for x in th)
    th2 = _mien(DB.du_bao(_meta(), G4_KHOA))["D6"]["tin_hieu"]
    assert any("từ hồ sơ" in x for x in th2)


def test_chon_mau_phi_xac_suat_la_tin_hieu_chon_nguoi_tham_gia():
    th = _mien(DB.du_bao(_meta(sampling_design=["thuan_tien"]), G4_KHOA))["D3"]["tin_hieu"]
    assert any("phi xác suất" in x for x in th)


def test_tieu_chi_theo_muc_su_dung_dich_vu_la_tin_hieu_chon():
    th = _mien(DB.du_bao(_meta(inclusion_criteria=["Có ít nhất 2 lượt khám"]), G4_KHOA))["D3"]["tin_hieu"]
    assert any("mức sử dụng dịch vụ" in x for x in th)


# ── chiều: chỉ đọc từ lập luận PI (Jurek 2005)
@pytest.mark.parametrize("chieu,ky_vong", [
    ("Mẫu nghiêng về người theo dõi đều nên ước lượng CAO tỷ lệ", DB.PHONG_DAI),
    ("Ước lượng THẤP tỷ lệ đang dùng thuốc", DB.THU_NHO),
    ("Phân loại sai không khác biệt kéo về phía không", DB.VE_NULL),
    ("Người mệt đánh giá thấp hơn", DB.CHUA_RO),           # tả cơ chế, không nói ước lượng lệch về đâu
    ("Điểm dồn về mức cao", DB.PHONG_DAI),
    ("", DB.CHUA_DU_BAO),
])
def test_doc_chieu(chieu, ky_vong):
    assert DB.doc_chieu(chieu) == ky_vong


def test_engine_khong_tu_suy_chieu_khi_pi_chua_neu():
    kq = DB.du_bao(_meta(), G4_KHOA)
    d2 = _mien(kq)["D2"]
    assert d2["chieu"] == [{"sai_lech": "Sai lệch đo phơi nhiễm", "chieu": DB.CHUA_DU_BAO}]
    assert any(x.startswith("D2:") for x in kq["chua_neu_chieu"])


# ── độ lớn: chỉ kế hoạch định lượng
def test_ke_hoach_dinh_luong_tu_bang_sai_lech_hoac_e_value_trong_sap():
    ds = [_sl("Nhiễu", "chưa rõ")]
    assert _mien(DB.du_bao(_meta(bias_controls=ds), G4_KHOA))["D1"]["ke_hoach_dinh_luong"] is False
    assert _mien(DB.du_bao(_meta(bias_controls=ds), G4_KHOA, sap_text="Báo E-value cho OR chính"))["D1"][
        "ke_hoach_dinh_luong"] is True
    ds2 = [_sl("Nhiễu", trang_thai="khống chế + định lượng")]
    assert _mien(DB.du_bao(_meta(bias_controls=ds2), G4_KHOA))["D1"]["ke_hoach_dinh_luong"] is True


def test_nhac_nhieu_khong_do_o_han_che_khong_tinh_la_ke_hoach():
    ds = [_sl("Nhiễu", "chưa rõ")]
    kq = DB.du_bao(_meta(bias_controls=ds), G4_KHOA, sap_text="Hạn chế: còn nhiễu không đo được.")
    assert _mien(kq)["D1"]["ke_hoach_dinh_luong"] is False


def test_do_lon_khong_bao_gio_la_con_so():
    kq = DB.du_bao(_meta(), G4_KHOA)
    assert "không dự báo bằng con số" in kq["do_lon"] and "Lash 2014" in kq["do_lon"]


def test_khong_thay_tin_hieu_khong_phai_nguy_co_thap():
    kq = DB.du_bao(_meta(), G4_KHOA)
    m7 = _mien(kq)["D7"]
    assert m7["trang_thai"] == DB.KHONG_THAY_TIN_HIEU and "KHÔNG có nghĩa nguy cơ thấp" in m7["ly_do"]


def test_sai_lech_khong_thuoc_mien_nao_duoc_liet_ke():
    ds = _meta()["gate_params"]["G1"]["bias_controls"] + [_sl("Gom cụm theo bàn khám")]
    assert DB.du_bao(_meta(bias_controls=ds), G4_KHOA)["sai_lech_ngoai_mien"] == ["Gom cụm theo bàn khám"]


# ── CLI + sổ yêu cầu
def test_cli_doc_ho_so_va_sap(tmp_path, capsys):
    d = tmp_path / "exports" / "de-tai-gia"
    d.mkdir(parents=True)
    (d / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "G4_QUALITY_REPORT.json").write_text(json.dumps(G4_KHOA), encoding="utf-8", newline="\n")
    (d / "G4_A5_SAP_FINAL_de-tai-gia.md").write_text("E-value cho OR", encoding="utf-8", newline="\n")
    assert DB.main(["--study", "de-tai-gia", "--goc", str(tmp_path), "--json"]) == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["ket_luan"] == "DA_PHU_MIEN_CO_TIN_HIEU" and _mien(kq)["D1"]["ke_hoach_dinh_luong"] is True
    assert DB.main(["--study", "de-tai-gia", "--goc", str(tmp_path)]) == 0
    assert "Cần bác sĩ kiểm chứng." in capsys.readouterr().out
    assert DB.main(["--study", "khong-co", "--goc", str(tmp_path)]) == 2


def test_so_yeu_cau_tro_engine_du_bao_sai_lech_toi_ham_that():
    so = json.loads((REPO_ROOT / "config" / "yeu_cau_hoan_thien.json").read_text(encoding="utf-8"))
    e = next(x for x in so["engine"] if x["ten"] == "Bias Prediction")
    assert e["trang_thai"] == "CO"
    assert {"tep": "tools/du_bao_sai_lech.py", "ham": "du_bao"} in e["anh_xa"]
    assert "tests/test_du_bao_sai_lech_20261208.py" in e["test"]
