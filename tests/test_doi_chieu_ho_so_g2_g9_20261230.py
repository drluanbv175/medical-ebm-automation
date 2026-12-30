# -*- coding: utf-8 -*-
"""Tám lỗi khuôn do agent dự thi tìm ra ngày 30/12/2026: điều đã trình Hội đồng, mốc đo, thời hạn lưu, khai báo G9."""
import csv
import json
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import doi_chieu_ho_so_g2 as D  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
import khop_khai_bao_g9 as K  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import nhat_quan_xuyen_cong as NQ  # noqa: E402
import quy_trinh_du_lieu as QT  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g9_auto as G9A  # noqa: E402

KE_HOACH = """# KẾ HOẠCH AN TOÀN

> Khung do máy dựng.

## 1. Định nghĩa biến cố bất lợi (AE/SAE/SUSAR) và cách phân độ

- Mọi biến cố bất lợi trong 30 ngày sau liều cuối.
- Phân độ theo CTCAE 5.0

## 2. Mốc và quy trình báo cáo an toàn

Báo trong 24 giờ.
"""
CAU_G2 = "Mọi biến cố bất lợi trong 30 ngày sau liều cuối. Phân độ theo CTCAE 5.0"


# ───── HD-01
def test_doc_dinh_nghia_an_toan_g2(tmp_path):
    assert D.dinh_nghia_an_toan_g2(tmp_path, "X") == ""
    p = tmp_path / "G2_SAFETY_PLAN_X.md"
    p.write_text(KE_HOACH, encoding="utf-8", newline="\n")
    assert D.dinh_nghia_an_toan_g2(tmp_path, "X").split("Phân độ")[0].rstrip(" .;") == CAU_G2.split(".")[0]
    p.write_text(G2Q.khung_ke_hoach_an_toan("X"), encoding="utf-8", newline="\n")
    assert D.dinh_nghia_an_toan_g2(tmp_path, "X") == ""


@pytest.mark.parametrize("sap,kq", [
    (CAU_G2, "khop"),
    (CAU_G2.upper() + ".", "khop"),
    (CAU_G2 + ", mã hoá theo MedDRA", "khac"),
    (CAU_G2 + ", trừ biến cố nhẹ và biến cố không liên quan thuốc", "khac"),
    ("Mọi biến cố bất lợi trong 14 ngày sau liều cuối, CTCAE 5.0", "hep"),
    ("Biến cố bất lợi liên quan tới thuốc trong 30 ngày sau liều cuối", "hep"),
    ("Biến cố bất lợi nghiêm trọng trong 30 ngày", "hep"),
    ("Chỉ ghi biến cố làm người bệnh bỏ thuốc", "hep"),
    (CAU_G2 + "; chỉ tính biến cố liên quan tới thuốc", "hep"),
    ("Mọi biến cố bất lợi, không chỉ biến cố nặng, trong 30 ngày", "khac"),
    ("TEAE: biến cố nghiêm trọng khởi phát hoặc nặng lên trong 14 ngày sau liều cuối", "khac"),
    ("Mọi biến cố bất lợi trong 29 ngày sau liều cuối", "khac"),
    ("Mọi biến cố bất lợi trong 4 tuần và 2 ngày sau liều cuối", "khac"),
    ("Mọi biến cố bất lợi trong 720 giờ sau liều cuối", "khac"),
    ("Bất kỳ dấu hiệu, triệu chứng không mong muốn nào trong 30 ngày", "khac"),
    ("Mọi biến cố trong 1 tháng sau liều cuối", "khac"),
    ("Biến cố trong 3 tuần sau liều cuối", "hep"),
    ("Mọi biến cố bất lợi trong 60 ngày sau liều cuối", "khac")])
def test_so_dinh_nghia_ton_hai(sap, kq):  # xem thêm kho câu ở test_kho_cau
    assert D.so_dinh_nghia_ton_hai(CAU_G2, sap)[0] == kq


def test_g2_da_hep_thi_sap_hep_cung_chieu_khong_bao():
    g2 = "Biến cố bất lợi nghiêm trọng liên quan tới thuốc trong 30 ngày"
    assert D.so_dinh_nghia_ton_hai(g2, "Biến cố nghiêm trọng có liên quan tới thuốc, trong 30 ngày")[0] == "khac"
    assert D.so_dinh_nghia_ton_hai("Chỉ ghi biến cố nặng", "Chỉ ghi biến cố nặng hoặc phải nhập viện")[0] == "khac"
    assert D.so_dinh_nghia_ton_hai("Biến cố trong 3 tháng sau can thiệp", "Biến cố trong 12 tuần sau can thiệp")[
        0] == "khac"


def test_ke_hoach_viet_bang_bang_hoac_muc_con_thi_nguoi_chep(tmp_path):
    for than in ("| AE | Mọi biến cố |", "### 1.1. AE\n\nMọi biến cố"):
        (tmp_path / "G2_SAFETY_PLAN_X.md").write_text(
            f"## 1. Định nghĩa\n\n{than}\n\n## 2. Mốc\n", encoding="utf-8", newline="\n")
        assert D.dinh_nghia_an_toan_g2(tmp_path, "X") == ""


def test_sap_chep_dinh_nghia_g2_va_doc_lai_duoc(tmp_path):
    o = "- **Định nghĩa tổn hại (harms):** [CẦN — thang phân độ biến cố bất lợi dùng, vd CTCAE]  "
    khung = {"dinh_nghia_ton_hai_g2": CAU_G2}
    ra = G4._dien_khung(o, khung, "rct")
    assert "[CẦN" not in ra and D.dinh_nghia_ton_hai_sap(ra) == CAU_G2
    assert G4._dien_khung(o, {"dinh_nghia_ton_hai_g2": ""}, "rct") == o
    assert D.dinh_nghia_ton_hai_sap(o) == ""
    (tmp_path / "G2_SAFETY_PLAN_X.md").write_text(KE_HOACH, encoding="utf-8", newline="\n")
    ra_dir = tmp_path / "X"
    ra_dir.mkdir()
    (ra_dir / "G2_SAFETY_PLAN_X.md").write_text(KE_HOACH, encoding="utf-8", newline="\n")
    assert G4._khung_sap(ra_dir, {})["dinh_nghia_ton_hai_g2"].startswith("Mọi biến cố")


# ───── HD-02, HD-03 và trục
IN_DUNG = "Số phê duyệt: 125/HĐĐĐ"


def _goi(tmp_path, them="", duyet="125/HĐĐĐ", ngay="2026-05-10"):
    van = f"# Gói đạo đức\n\n{them}\n"
    if duyet:
        van = G2Q.append_attestation(van, {"approval_number": duyet, "approval_date": ngay,
                                           "ethics_committee_ref": "HĐĐĐ-175"})
    (tmp_path / "G2_A3_ETHICS_PACKAGE_X.md").write_text(van, encoding="utf-8", newline="\n")


def _truc(tmp_path, g1=None, sap="", g2=None, hom_nay=date(2026, 12, 30)):
    meta = {"design_code": "cohort", "gate_params": {"G1": g1 or {}, "G2": g2 or {}}}
    return NQ._truc_dieu_da_trinh(tmp_path, "X", meta, sap, hom_nay)


K_, X_, C_ = NQ.MUC_KHOP, NQ.MUC_CAN_XEM, NQ.MUC_CHUA_DU


@pytest.mark.parametrize("dong,muc", [
    ("Số phê duyệt: 152/HĐĐĐ", X_), ("**Số phê duyệt IRB:** 152/HĐĐĐ.", X_), ("Số phê duyệt: 25/HĐĐĐ", X_),
    ("Được Hội đồng Đạo đức phê duyệt theo Quyết định số 152/HĐĐĐ-BV", X_), ("| Số chấp thuận | 152/HĐĐĐ |", X_),
    ("Số phê duyệt đạo đức: 152/HĐĐĐ (bổ sung vào hồ sơ sau)", X_), ("Ethical approval (152/HDDD-BV175)", X_),
    ("Số phê duyệt: 125/HĐĐĐ", K_), ("Số phê duyệt: 0125/HĐĐĐ-175", K_), ("Số phê duyệt: 2026/125/HĐĐĐ", K_),
    ("Phê duyệt số 125/HĐĐĐ; biên bản họp số 07/BB-HĐĐĐ; quyết định thành lập số 2345/QĐ-BV", K_),
    ("Hội đồng Đạo đức chấp thuận ngày 10/05/2026", C_), ("Số phê duyệt sửa đổi của HĐĐĐ: 210/HĐĐĐ", C_),
    ("Số chấp thuận của Sở Y tế: 152/SYT", C_), ("Số phê duyệt: [CẦN]", C_), ("Số phê duyệt: ………", C_),
    ("Thay cho văn bản số 98/HĐĐĐ đã hết hiệu lực", C_), ("Biên bản số 07/BB-HĐĐĐ", C_), ("Số phê duyệt: 152", C_),
    ("Thông tư số 43/2024/TT-BYT về Hội đồng Đạo đức", C_), ("Mã Hội đồng: HĐĐĐ-175", C_)])
@pytest.mark.parametrize("tep", ["DE_CUONG_NOP_HOI_DONG_X.md", "G5_A6_DATA_MGMT_X.md", "G7_A8_MANUSCRIPT_X.md"])
def test_so_phe_duyet_moi_noi_in(tmp_path, tep, dong, muc):
    _goi(tmp_path)
    (tmp_path / tep).write_text(f"# Đề cương\n\n{dong}\n", encoding="utf-8", newline="\n")
    k = _truc(tmp_path)
    assert k["muc"] == muc, k["ghi_chu"]
    assert (f"{tep} dòng 3" in k["ghi_chu"]) is (muc == X_)
    assert ("chưa so được" in k["ghi_chu"]) is (muc == C_) and "số phê duyệt" in k["ghi_chu"]


def test_so_phe_duyet_nam_dung_truoc():
    assert D._bo_so("IRB-2026-041") == {41} == D._bo_so("41/2026/IRB") and D._bo_so("125/HĐĐĐ-BV175") == {125}


def test_so_phe_duyet_trong_phieu_dong_y_cua_goi_g2(tmp_path):
    _goi(tmp_path, them="PHIẾU ĐỒNG Ý\nSố phê duyệt: 152/HĐĐĐ")
    assert _truc(tmp_path)["muc"] == X_


def test_chua_co_phe_duyet_thi_khong_so_so(tmp_path):
    _goi(tmp_path, them="Số phê duyệt: 152/HĐĐĐ", duyet="")
    assert _truc(tmp_path) is None


@pytest.mark.parametrize("ky,muc", [
    ("06/2026–12/2027", NQ.MUC_KHOP), ("05/2026–12/2027", NQ.MUC_KHOP), ("04/2026–12/2027", NQ.MUC_CAN_XEM),
    ("Chuẩn bị 01/2026–05/2026, tuyển người 06/2026–12/2026", NQ.MUC_KHOP),
    ("từ 09/05/2026 đến 01/12/2027", NQ.MUC_CAN_XEM), ("từ 10/05/2026 đến 01/12/2027", NQ.MUC_KHOP)])
def test_bat_dau_so_voi_ngay_phe_duyet(tmp_path, ky, muc):
    _goi(tmp_path, them=IN_DUNG)
    assert _truc(tmp_path, {"study_period": ky})["muc"] == muc
    # đề tài đã ký không đổi mức khi thời gian trôi
    assert _truc(tmp_path, {"study_period": ky}, hom_nay=date(2030, 1, 1))["muc"] == muc


def test_phe_duyet_lan_dau_cua_de_tai_sua_doi(tmp_path):
    _goi(tmp_path, them=IN_DUNG)
    assert _truc(tmp_path, {"study_period": "04/2026–12/2027"},
                 g2={"ngay_chap_thuan_lan_dau": "2026-03-01"})["muc"] == NQ.MUC_KHOP


def test_da_bat_dau_ma_chua_phe_duyet(tmp_path):
    _goi(tmp_path, duyet="")
    k = _truc(tmp_path, {"study_period": "11/2026–12/2027"})
    assert k["muc"] == NQ.MUC_CAN_XEM and "dừng tuyển và báo Hội đồng" in k["ghi_chu"]
    assert _truc(tmp_path, {"study_period": "12/2026–12/2027"}) is None  # tháng này: chưa kết luận
    assert _truc(tmp_path, {"study_period": "11/2026–12/2027",
                            "data_collection_method": "trích hồ sơ có sẵn"}) is None
    meta = {"design_code": "sr_ma", "gate_params": {"G1": {"study_period": "11/2026–12/2027"}}}
    assert NQ._truc_dieu_da_trinh(tmp_path, "X", meta, "", date(2026, 12, 30)) is None
    assert _truc(tmp_path, {"study_period": "11/2026–12/2027",
                            "data_collection_method": "Trích xuất từ hồ sơ bệnh án điện tử"}) is None


def test_da_khai_ngay_tuyen_dau_thi_khong_hoi_lai(tmp_path):
    van = G2Q.append_attestation(f"# Gói\n{IN_DUNG}\n", {"approval_number": "125/HĐĐĐ", "approval_date": "2026-05-10",
                                             "first_enrolment_date": "2026-06-15"})
    (tmp_path / "G2_A3_ETHICS_PACKAGE_X.md").write_text(van, encoding="utf-8", newline="\n")
    assert _truc(tmp_path, {"study_period": "01/2026–12/2026"})["muc"] == NQ.MUC_KHOP


def test_truc_ton_hai_hai_muc(tmp_path):
    (tmp_path / "G2_SAFETY_PLAN_X.md").write_text(KE_HOACH, encoding="utf-8", newline="\n")
    sap = "- **Định nghĩa tổn hại (harms):** {}  \n"
    assert _truc(tmp_path, sap=sap.format(D.dinh_nghia_an_toan_g2(tmp_path, "X")))["muc"] == NQ.MUC_KHOP
    hep = "biến cố liên quan tới thuốc trong 14 ngày sau liều cuối"
    assert _truc(tmp_path, sap=sap.format(hep))["muc"] == NQ.MUC_CAN_XEM
    assert _truc(tmp_path, sap=sap.format("triệu chứng không mong muốn trong 30 ngày"))["muc"] == NQ.MUC_CAN_XEM
    (tmp_path / "G2_SAFETY_PLAN_X.md").write_text("## 1. Định nghĩa\n\n| AE | Mọi |\n", encoding="utf-8", newline="\n")
    k = _truc(tmp_path, sap=sap.format("Chỉ ghi SAE"))
    assert k["muc"] == NQ.MUC_CHUA_DU and "đọc hai nơi" in k["ghi_chu"]
    assert NQ.TRUC_THEO_CONG["dieu_da_trinh_hoi_dong"] == ("G2", "G4", "G10")


@pytest.mark.parametrize("s", ["", None, "18 tháng", "13/2026–01/2027", "31/02/2026"])
def test_ngay_bat_dau_khong_doc_duoc(s):
    assert D.bat_dau_nghien_cuu(s) is None
    assert D.tinh_trang_bat_dau(s, None, date(2026, 1, 1))[0] == "khong_doc"


@pytest.mark.parametrize("s,d", [
    ("Từ tháng 1 đến tháng 10 năm 2026", "2026-01-31"), ("Từ 01 đến 10/2026", "2026-01-31"),
    ("11 đến 03/2026", "2025-11-30"), ("Từ quý I đến quý III/2026", "2026-03-31"), ("Quý 2/2026", "2026-06-30"),
    ("Từ T1/2026 đến T9/2026", "2026-01-31"), ("January 2026 to December 2026", "2026-01-31"),
    ("From 15 January 2026 through 30 June 2026", "2026-01-15"), ("March to May 2026", "2026-03-31"),
    ("Năm 2025", "2025-12-31"), ("2025–2026", "2025-12-31"), ("ngày 5 tháng 3 năm 2026", "2026-03-05"),
    ("Chuẩn bị 10–12/2025, thu thập số liệu 01–09/2026", "2026-01-31"), ("2026-02-03 đến 2026-05-01", "2026-02-03"),
    ("3/2026-9/2026 (dự kiến tuyển đủ mẫu trước 08/2026)", "2026-03-31"),
    ("Đề cương xong 01/2026; bắt đầu thu nhận người bệnh 04/2026", "2026-04-30")])
def test_ngay_bat_dau_cac_cach_viet(s, d):
    assert D.bat_dau_nghien_cuu(s) == date.fromisoformat(d)


def test_ngay_phe_duyet_viet_kieu_viet():
    assert D.ngay_iso("10/05/2026") == date(2026, 5, 10) == D.ngay_iso("2026-05-10") and D.ngay_iso("[CẦN]") is None


# ───── MT-17
@pytest.mark.parametrize("lich,moc", [
    ("Ban đầu, tháng 3 và tháng 6", [("thang", 3), ("thang", 6)]),
    ("Bốn mốc: ngày 3, 7, 14 và 30", [("ngay", 3), ("ngay", 7), ("ngay", 14), ("ngay", 30)]),
    ("Đo lần 2 ở tháng 6 (± 2 tuần); gọi nhắc trước hẹn 1 tuần", [("thang", 6)]),
    ("Tháng 0 và tháng 6", [("thang", 6)]), ("Không theo dõi: khảo sát tuần 2 của tháng 3", []),
    ("Tái khám định kỳ 3 tháng trong 2 năm", []), (None, []), ("Sau 6 tháng ± 1 tháng", [("thang", 6)]),
    ("Gọi điện nhắc tái khám ở tuần 2; đo ở tháng 3", [("thang", 3)]), ("Lần 2 (tuần 6)", [("tuan", 6)]),
    ("Baseline, 3 months and 6 months", [("thang", 3), ("thang", 6)]),
    ("Trẻ dưới 24 tháng tuổi, đo ngày 7", [("ngay", 7)]),
    ("Thời gian theo dõi 12 tháng", [])])
def test_moc_theo_doi(lich, moc):
    assert D.moc_theo_doi(lich) == moc


def test_moc_thieu_bien():
    lich = "Ban đầu, tháng 3, tháng 6 và tháng 12"
    du = [("ha_t3", ""), ("ha_t6", ""), ("x", "Huyết áp tháng 12")]
    assert D.moc_thieu_bien(lich, du) == []
    assert D.moc_thieu_bien(lich, du[:2]) == ["tháng 12"]
    assert D.moc_thieu_bien(lich, [("ha_t30", ""), ("ha_t6", "")]) == ["tháng 3", "tháng 12"]
    assert D.moc_thieu_bien("Tháng 3, tháng 6", [("a_t3", ""), ("b", "Nhập viện trong 6 tháng qua")]) == ["tháng 6"]
    assert D.moc_thieu_bien(lich, [("tuoi", "Tuổi")]) == []  # bộ biến không ghi mốc ở đâu cả ⇒ không kết luận


def test_mt17_la_canh_bao():
    bb = {"ha_t3": {"Field Label": "Huyết áp"}, "tuoi": {"Field Label": "Tuổi"}}
    meta = {"gate_params": {"G1": {"follow_up_schedule": "Ban đầu, tháng 3 và tháng 6"}}}
    vd = MT._mt17(bb, {}, meta)
    assert [(x["ma"], x["muc"]) for x in vd] == [("MT-17", "canh_bao")] and "tháng 6" in vd[0]["noi_dung"]
    assert MT._mt17(bb, {"dat_dich": {"nhan": "Đạt đích ở tháng 6"}}, meta) == []


# ───── kết cục phụ không phân tích
META_PHU = {"gate_params": {"G1": {"secondary_outcomes": ["Tử vong tim mạch", "Nhập viện"]},
                            "G3": {"ket_cuc_phu_khai": [
                                {"ket_cuc": "tử vong tim mạch",
                                 "ly_do_khong_phan_tich": "phiếu không ghi nguyên nhân."},
                                {"ket_cuc": "Nhập viện", "bien": ["nhap_vien"]}]}}}


def test_ban_dang_ky_khong_hua_ket_cuc_khong_phan_tich():
    dk = MT.ket_cuc_phu_dang_ky
    assert dk(["Tử vong tim mạch", "Nhập viện"], META_PHU) == ["Nhập viện"] and dk(["A"], {}) == ["A"] == dk("A", {})
    assert dk(["Tử vong tim mạch"], META_PHU) == [MT.KHONG_CO_KET_CUC_PHU]  # bỏ hết thì nói rõ, không để trống
    thieu = {"gate_params": {"G3": {"ket_cuc_phu_khai": [{"ket_cuc": "A", "ly_do_khong_phan_tich": "[CẦN lý do]"}]}}}
    assert dk(["A"], thieu) == ["A"]
    da = json.loads(json.dumps(META_PHU))
    da["gate_params"]["G2"] = {"registration_id": "NCT01234567"}  # đã công khai: giữ tên, nêu lý do
    assert dk(["Tử vong tim mạch", "Nhập viện"], da)[0].startswith("Tử vong tim mạch (bỏ khỏi phân tích, lý do: ")


@pytest.mark.parametrize("ly_do,loi", [("phân tích thử ra p = 0,40 nên bỏ", True), ("không có ý nghĩa thống kê", True),
                                       ("phiếu không ghi được biến cố này sau khi ra viện", False)])
def test_ly_do_theo_ket_qua_la_bao_cao_chon_loc(ly_do, loi):
    m = {"gate_params": {"G1": {"secondary_outcomes": ["Nhập viện"]},
                         "G3": {"ket_cuc_phu_khai": [{"ket_cuc": "Nhập viện", "ly_do_khong_phan_tich": ly_do}]}}}
    vd = [x for x in MT._mt15([], m, "cohort") if "dựa trên kết quả" in str(x)]
    assert bool(vd) is loi


# ───── thời hạn lưu
def _quy_trinh(tmp_path, luu, g5=None):
    gt = {"thu_thap": "phiếu", "an_danh": "mã số", "nhap_lieu": "nhập kép", "luu_tru": luu, "huy_du_lieu": "xoá"}
    with (tmp_path / QT.TEP).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, QT.COT)
        w.writeheader()
        for m, v in gt.items():
            w.writerow({"muc": m, "gia_tri": v, "nguon": "PI", "neo_de_cuong": "", "neo_g2": "x", "ghi_chu": ""})
    if g5 is not None:
        (tmp_path / "G5_OPERATIONAL_READINESS.json").write_text(json.dumps(g5), encoding="utf-8", newline="\n")
    return [x["noi_dung"] for x in QT.kiem(tmp_path, "X")["mau_thuan"]]


def test_thoi_han_luu_o_ho_so_van_hanh_g5(tmp_path):
    ct = lambda s: {"retention_plan": {"retention_rule": s}}  # noqa: E731
    assert _quy_trinh(tmp_path, "lưu trữ 5 năm") == []
    assert _quy_trinh(tmp_path, "lưu trữ 5 năm", ct("5 năm sau khi kết thúc")) == []
    ds = _quy_trinh(tmp_path, "lưu trữ 5 năm", ct("10 năm sau khi kết thúc"))
    assert len(ds) == 1 and "hồ sơ vận hành G5" in ds[0] and "10 năm" in ds[0]
    assert _quy_trinh(tmp_path, "lưu trữ 5 năm", ct("5 năm [CẦN xác nhận]")) == []
    assert _quy_trinh(tmp_path, "lưu trữ 5 năm", ct("10 năm [CẦN xác nhận]")) == []
    assert _quy_trinh(tmp_path, "lưu trữ 5 năm", []) == []


# ───── G9
BAI_AI = ("Các tác giả dùng Claude để hỗ trợ tìm kiếm y văn, phân tích số liệu và soạn khung bản thảo. "
          "AI không phải tác giả.")


@pytest.mark.parametrize("g8,g9,bai,so", [
    ("soạn nháp", ["soạn nháp"], "", 0),
    ("phân tích thống kê", ["soạn nháp"], "", 1),
    ("soạn nháp", ["soạn nháp"], BAI_AI, 1), ("chỉnh ngôn ngữ, không phân tích số liệu", ["sửa câu chữ"], "", 0),
    ("", ["sửa ngôn ngữ"], "Chúng tôi dùng SPSS 26 để phân tích số liệu và ChatGPT để hiệu đính tiếng Anh.", 0),
    ("", ["sửa ngôn ngữ"], "AI hỗ trợ chẩn đoán được dùng để phân tích dữ liệu ảnh CT của người bệnh.", 0),
    ("", ["sửa ngôn ngữ"], "No generative AI tools were used.", 1), ("", ["sửa ngôn ngữ"], "Không dùng AI.", 1),
    ("soạn nháp", ["tìm y văn", "phân tích số liệu", "soạn nháp"], BAI_AI, 0),
    ("soạn nháp", ["tìm y văn", "phân tích số liệu", "soạn nháp", "phản biện trước nộp"], BAI_AI, 1),
    ("", ["việc lạ"], BAI_AI, 0),
    ("sửa chính tả", ["Language editing"], "AI tools were used for language editing.", 0)])
def test_viec_dung_ai(g8, g9, bai, so):
    assert len(K.viec_ai_lech({"ai_purpose": g8}, {"ai_used": True, "purposes": g9}, bai)) == so


def test_khong_dung_ai_thi_khong_so():
    assert K.viec_ai_lech({"ai_purpose": "phân tích số liệu"}, {"ai_used": False, "purposes": ["soạn nháp"]}, "") == []
    ra = K.viec_ai_lech({}, {"ai_used": False}, "Bài mới. Tác giả dùng ChatGPT để soạn bản nháp.")
    assert len(ra) == 1 and "«Tác giả dùng ChatGPT để soạn bản nháp.»" in ra[0]
    assert K.viec_ai_lech({}, {"ai_used": None}, BAI_AI) == []
    assert K.cau_dung_ai("AI không đứng tên tác giả.\nKhông dùng AI để phân tích số liệu.") == []


@pytest.mark.parametrize("cau,y", [
    ("Dữ liệu không được chia sẻ vì chưa có đồng ý", "khong"), ("Dữ liệu được cung cấp theo yêu cầu hợp lý", "yeu_cau"),
    ("Dữ liệu không được chia sẻ công khai", ""), ("Data are not publicly available", ""),
    ("Data are available on reasonable request", "yeu_cau"), ("Data will not be shared", "khong"),
    ("Dữ liệu có tại Zenodo", "mo"), ("Nhóm sẵn sàng chia sẻ dữ liệu", "co"),
    ("Không chia sẻ dữ liệu cá thể; đề cương có thể cung cấp", "khong"), ("", ""),
    ("Dữ liệu không thể cung cấp, kể cả theo yêu cầu, vì cam kết trong phiếu đồng ý.", "khong"),
    ("Dữ liệu không đăng lên kho mở; gửi đề nghị kèm đề cương sẽ được xét", ""),
    ("Có trên Figshare cùng mã phân tích; từ điển dữ liệu có theo yêu cầu.", ""),
    ("Dữ liệu cung cấp theo yêu cầu. Dữ liệu không được chia sẻ.", ""),
    ("Người tham gia không đồng ý cho dữ liệu được chia sẻ", "khong")])
def test_y_chia_se(cau, y):
    assert K.y_chia_se(cau) == y


def test_chia_se_lech():
    khong, mo = "NOT_SHARED_WITH_JUSTIFICATION", "OPEN"
    assert K.lua_chon_lech(khong, "### ☑ Lựa chọn C — x") == "" == K.lua_chon_lech(mo, "### ☑ Lựa chọn B — x")
    assert "Lựa chọn A" in K.lua_chon_lech(khong, "### ☑ Lựa chọn A — x")
    assert "Lựa chọn B" in K.lua_chon_lech(khong, "**Đã chọn Lựa chọn B (G8)**")
    assert K.lua_chon_lech("", "### ☑ Lựa chọn A") == "" and K.chia_se_lech("", {"x": "dữ liệu được cung cấp"}) == []
    assert K.chia_se_lech(khong, {"bản thảo": "Không chia sẻ dữ liệu"}) == []
    assert "bản thảo có vẻ nói có chia sẻ: «dữ liệu được cung cấp»" in K.chia_se_lech(
        khong, {"bản thảo": "dữ liệu được cung cấp"})[0]
    assert "không chia sẻ" in K.chia_se_lech(mo, {"tuyên bố ở G8": "dữ liệu không được chia sẻ"})[0]
    bai = "## KHAI BÁO\n\n**Tính có sẵn dữ liệu:**\nDữ liệu theo yêu cầu hợp lý.\n\n## Khác"
    assert "theo yêu cầu" in K.muc_chia_se(bai)


def test_o_tich_trai_trang_thai():
    a10 = "\n".join(["## PHẦN 8 — TIÊU CHÍ", "A3. Liêm chính", "    ☐ Chưa ký  ☑ PI đã ký", "A5. Dữ liệu",
                     "    ☑ Chưa chọn  ☑ Đã chọn Option A", "C2. PMID", "    ☑ Chưa kiểm  ☐ Đã kiểm chứng đầy đủ"])
    tt = {"G9-HUMAN-06": "REVIEW", "G9-HUMAN-05": "PASS", "G9-AUTO-04": "REVIEW"}
    assert K.muc_tich_lech(a10, tt, G9A.PHAN8_ANH_XA) == ["A5: tích cả hai ô trái nhau",
                                                         "A3: đã tích mà G9-HUMAN-06 chưa đạt"]
    assert K.muc_tich_lech(a10, dict.fromkeys(tt, "PASS"), G9A.PHAN8_ANH_XA) == ["A5: tích cả hai ô trái nhau"]
    chung = a10 + "\nC3. Similarity\n    ☑ Chưa chạy  ☐ Đã rà"  # phần treo của phép kiểm chung nằm ở C3
    assert K.muc_tich_lech(chung, tt, G9A.PHAN8_ANH_XA) == ["A5: tích cả hai ô trái nhau"]
    # chân trang của tờ thật cũng nhắc «Phần 8» và có dấu ✅
    chan = a10 + "\n\n## VIỆC KẾ TIẾP\n\n| 10 | Ký checklist G9 (Phần 8) | Phần 8 | ✅ Có |\nC2. x\n ☑ Đã kiểm"
    assert len(K.muc_tich_lech(chan, tt, G9A.PHAN8_ANH_XA)) == 2
    d3 = "## PHẦN 8\nD3. Tài trợ\n ☑ Không có tài trợ ☑ Đã được nhà tài trợ duyệt"
    assert K.muc_tich_lech(d3, {}, G9A.PHAN8_ANH_XA) == ["D3: tích cả hai ô trái nhau"]
    assert K.muc_tich_lech("không có mục", tt, G9A.PHAN8_ANH_XA) == []


# ───── qua đúng cổng và bộ sinh thật
@pytest.mark.parametrize("khai,co,khong", [
    ([], "- Kết cục phụ: thay đổi huyết áp tâm thu tại tháng 6; nhập viện.", "không đưa vào kế hoạch"),
    (["Nhập viện"], "- Kết cục phụ: thay đổi huyết áp tâm thu tại tháng 6.\n- Kết cục phụ nêu lúc thiết kế nhưng "
                    "không đưa vào kế hoạch phân tích, kèm lý do: nhập viện (phiếu không ghi).", "tháng 6; nhập viện"),
    (["Nhập viện", "Thay đổi huyết áp tâm thu tại tháng 6"], "đề tài chỉ lập kế hoạch phân tích kết cục chính",
     "- Kết cục phụ: thay")])
def test_de_cuong_nop_khong_hua_ket_cuc_bo_phan_tich(tmp_path, khai, co, khong):
    import sinh_de_cuong_nop_hoi_dong as SDC

    from tests import test_dinh_dang_so_viet_20261120 as T

    d = T._de_tai(tmp_path, "rct")
    m = json.loads((d / "study_meta.json").read_text(encoding="utf-8"))
    m["gate_params"]["G1"]["secondary_outcomes"] = ["Thay đổi huyết áp tâm thu tại tháng 6", "Nhập viện"]
    m["gate_params"]["G3"]["ket_cuc_phu_khai"] = [{"ket_cuc": x, "ly_do_khong_phan_tich": "phiếu không ghi"}
                                                  for x in khai]
    (d / "study_meta.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8", newline="\n")
    SDC.sinh(d, T.MA, ghi=True)
    van = (d / f"DE_CUONG_NOP_HOI_DONG_{T.MA}.md").read_text(encoding="utf-8")
    assert co in van and khong not in van
    muc20 = str(G2Q.who_trds_values(topic="x", design_code="rct", design_primary="RCT", n_target=100, meta=m)[20])
    assert ("Nhập viện" in muc20) is ("Nhập viện" not in khai)
    assert (MT.KHONG_CO_KET_CUC_PHU in muc20) is (len(khai) == 2)


def test_cong_g9_doc_ban_thao_phu_luc_va_o_tich(tmp_path, monkeypatch):
    from tests import test_g9_hoan_thien_20261005 as T9

    study, out, goc = T9._de_tai_g9_that(tmp_path, monkeypatch)
    p = out / "G9_PUBLICATION_READINESS.json"
    goc_rs = json.loads(p.read_text(encoding="utf-8"))
    bai = out / f"G7_A8_MANUSCRIPT_{study}.md"
    a10 = out / f"G9_A10_AUTHOR_INTEGRITY_{study}.md"
    bai_goc, a10_goc = bai.read_text(encoding="utf-8"), a10.read_text(encoding="utf-8")

    def hang(ma):
        bc = T9._cham9(study, out, goc)
        return next(r for r in bc["automatic_criteria"] if r["id"] == ma)

    assert "LỆCH" not in hang("G9-HUMAN-04")["evidence"] and "LỆCH" not in hang("G9-HUMAN-05")["evidence"]
    rs = json.loads(json.dumps(goc_rs))
    rs["ai_disclosure"].update(ai_used=True, tools=["Claude"], purposes=["sửa ngôn ngữ"])
    p.write_text(json.dumps(rs, ensure_ascii=False), encoding="utf-8", newline="\n")
    bai.write_text(bai_goc + "\n\nCác tác giả dùng Claude để hỗ trợ phân tích số liệu.\n",
                   encoding="utf-8", newline="\n")
    r = hang("G9-HUMAN-04")
    assert r["status"] == "PASS" and "ĐỌC LẠI TRƯỚC KHI KÝ" in r["evidence"]  # đọc câu chữ thì chỉ nhắc, không giữ
    assert "bản thảo kể phân tích số liệu" in r["evidence"] and "bản thảo viết «" in r["evidence"]
    bai.write_text(bai_goc, encoding="utf-8", newline="\n")
    rs = json.loads(json.dumps(goc_rs))
    rs["data_availability"]["decision"] = "NOT_SHARED_WITH_JUSTIFICATION"
    p.write_text(json.dumps(rs, ensure_ascii=False), encoding="utf-8", newline="\n")
    a10.write_text(a10_goc.replace("☑ Lựa chọn", "☐ Lựa chọn"), encoding="utf-8", newline="\n")
    r = hang("G9-HUMAN-05")
    assert "tuyên bố ở G7 có vẻ nói" in r["evidence"] and "bản thảo có vẻ nói" in r["evidence"]
    assert "LỆCH" not in r["evidence"]
    a10.write_text(a10_goc + "\n### ☑ Lựa chọn B — Mở\n", encoding="utf-8", newline="\n")
    r = hang("G9-HUMAN-05")
    assert r["status"] == "REVIEW" and "LỆCH chia sẻ dữ liệu" in r["evidence"] and "Lựa chọn B" in r["evidence"]
    # ô tích trên TỜ THẬT, kể cả chân trang nhắc lại «Phần 8»
    a10.write_text(a10_goc.replace("☐", "☑"), encoding="utf-8", newline="\n")
    assert "tích cả hai ô trái nhau" in hang("G9-AUTO-08")["evidence"]


# ───── kho câu của hai người chấm độc lập (bộ phát triển): báo oan phải bằng 0, bỏ sót không được tăng
KHO = json.loads((Path(__file__).parent / "fixtures" / "cau_doi_chieu_g2_g9_20261230.json").read_text(encoding="utf-8"))


def _luu(a, b):
    x, y = QT._so_nam_luu(a), QT._so_nam_luu(b)
    return bool(x and y and x != y)


@pytest.mark.parametrize("loai,oan_cho_phep,sot,bao", [
    ("HD01", 2, 18, lambda a, b: D.so_dinh_nghia_ton_hai(a, b)[0] == "hep"),  # chỉ là gợi ý trong mức CẦN XEM
    ("HD02", 0, 6, None),
    ("HD03", 0, 4, lambda s, p: D.tinh_trang_bat_dau(s, date.fromisoformat(p), date(2026, 12, 30))[0] in (
        "truoc_duyet", "da_qua")),
    ("HD04", 0, 5, lambda s, bien: bool(D.moc_thieu_bien(s, bien))),
    ("AI", 2, 8, lambda g8, g9, bai: bool(K.viec_ai_lech(g8, g9, bai))),
    ("CS", 0, 4, lambda qd, cau: bool(K.chia_se_lech(qd, {"bản thảo": cau}))),
    ("LUU", 0, 9, _luu),
    ("TICH", 0, 1, lambda a10, tt: bool(K.muc_tich_lech(a10, tt, G9A.PHAN8_ANH_XA)))])
def test_kho_cau(tmp_path, loai, oan_cho_phep, sot, bao):
    def so(dung, dong):
        (tmp_path / "DE_CUONG_NOP_HOI_DONG_X.md").write_text(dong, encoding="utf-8", newline="\n")
        return bool(D.so_phe_duyet_in(tmp_path, "X", {"approval_number": dung}, lambda v: v)[1])

    bao = bao or so
    oan = [x for x in KHO[loai] if not x[-1] and bao(*x[:-1])]
    assert len(oan) <= oan_cho_phep, oan
    assert sum(1 for x in KHO[loai] if x[-1] and not bao(*x[:-1])) <= sot


@pytest.mark.parametrize("cau, y", [
    ("Dữ liệu cá nhân đã khử định danh kèm từ điển dữ liệu và mã phân tích thống kê được cung cấp theo yêu cầu hợp lý "
     "gửi tác giả liên lạc.", "yeu_cau"),
    ("Dữ liệu cá thể kèm từ điển dữ liệu sẽ không được chia sẻ.", "khong"),
    ("Từ điển dữ liệu và mã phân tích được cung cấp theo yêu cầu.", ""),
])
def test_du_lieu_kem_tu_dien_van_la_chia_se_du_lieu(cau, y):
    assert K.y_chia_se(cau) == y
