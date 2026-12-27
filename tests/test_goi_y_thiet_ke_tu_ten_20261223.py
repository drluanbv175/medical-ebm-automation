"""Đề xuất thiết kế từ TÊN đề tài (23/12/2026).

Đo trên 60 tên đề tài thật: máy chỉ đề xuất đúng 11, phần còn lại rơi về RCT; đề tài động vật, ống nghiệm, bào chế
không được gọi tên là ngoài chuỗi. Mẫu tên thật: tests/fixtures/ten_de_tai_that_20261223.json (nhãn gán trước khi đo).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "tools"))

import bien_the_thiet_ke as BT  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import goi_y_thiet_ke as TTD  # noqa: E402
import run_g1_auto as G1  # noqa: E402

MAU = json.loads((GOC / "tests/fixtures/ten_de_tai_that_20261223.json").read_text(encoding="utf-8"))


def _suy(ten: str, **kw) -> dict:
    return G1.infer_study_design(kw.pop("qt", "treatment"), {}, ten, **kw)


def _ma(d: dict) -> str:
    return "NGOAI" if d["ngoai_chuoi"] else d["internal_code"]


@pytest.mark.parametrize("mau", sorted(MAU["mau"]))
def test_khong_tut_so_ten_that_suy_dung(mau):
    ds = MAU["mau"][mau]
    assert len(ds) == 60
    lech = [x["ten"] for x in ds if _ma(_suy(x["ten"])) not in x["mong"]]
    assert len(ds) - len(lech) >= MAU["san"][mau], "tên suy lệch: " + " | ".join(lech)


def test_mau_giu_rieng_theo_nhan_cua_nguoi_gan_thu_hai():
    """Số đúng phải báo theo CẢ HAI người gán: 55/60 và 51/60 — không chỉ dẫn con số cao hơn."""
    ds = MAU["mau"]["33"]
    assert all(set(x["mong"]) & set(x["mong_2"]) for x in ds), "hai người gán phải có ít nhất một thiết kế chung"
    lech = [x["ten"] for x in ds if _ma(_suy(x["ten"])) not in x["mong_2"]]
    assert len(ds) - len(lech) >= MAU["san_nhan_2"]["33"], "tên suy lệch nhãn 2: " + " | ".join(lech)


@pytest.mark.parametrize("nhan, dung_khac, so_khac", [("mong", 5, 7), ("mong_2", 17, 24)])
def test_hon_duong_nen_luon_doan_cat_ngang(nhan, dung_khac, so_khac):
    """Đa số đề tài là cắt ngang nên đoán bừa «cắt ngang» đã trúng nhiều: máy phải HƠN đường nền đó, và phải đúng ở
    những tên không phải cắt ngang — nơi đoán bừa trúng 0."""
    ds = MAU["mau"]["33"]
    dung = sum(_ma(_suy(x["ten"])) in x[nhan] for x in ds)
    nen = sum("cross_sectional" in x[nhan] for x in ds)
    assert dung > nen, f"máy {dung}/60 không hơn đường nền {nen}/60"
    khac = [x for x in ds if "cross_sectional" not in x[nhan]]
    assert len(khac) == so_khac
    assert sum(_ma(_suy(x["ten"])) in x[nhan] for x in khac) >= dung_khac


@pytest.mark.parametrize("ten, ma, qt", [
    ("Đặc điểm lâm sàng, cận lâm sàng bệnh nhân sốt xuất huyết", "cross_sectional", "descriptive"),
    ("Kết quả phẫu thuật nội soi cắt túi mật tại Bệnh viện", "cohort", "treatment"),
    ("Yếu tố nguy cơ loét bàn chân ở người bệnh đái tháo đường", "cohort", "harm"),
    ("Giá trị của siêu âm trong phát hiện viêm ruột thừa", "diagnostic", "diagnosis"),
    ("Kiểm định ngoài thang điểm GRACE ở người Việt Nam", "prediction", "prediction_model"),
    ("Tính giá trị và độ tin cậy của thang đo mệt mỏi phiên bản tiếng Việt", "cross_sectional", "measurement"),
    ("Hội chứng Wellens: báo cáo ca bệnh và tổng quan y văn", "cross_sectional", "descriptive"),
    ("Khẩu phần ăn của bệnh nhân suy thận mạn", "cross_sectional", "descriptive"),
])
def test_goi_y_yeu_luon_kem_co_mo_ho(ten, ma, qt):
    d = _suy(ten)
    assert (d["internal_code"], d["resolved_question_type"]) == (ma, qt)
    assert d["ambiguous"] is True and d["goi_y_tu_ten"]["ly_do"]
    assert "chờ chủ nhiệm xác nhận" in d["rationale"]
    # thiết kế gợi ý phải nằm trong nhóm hợp với loại câu hỏi — nếu không G1-AUTO-02d chặn ngay đề xuất của chính máy
    assert ma in G1Q.thiet_ke_hop_le_theo_cau_hoi(qt)


def test_moi_goi_y_deu_hop_bang_cau_hoi_va_so_bien_the():
    for ma, chuoi, qt, _mau in TTD._BIEN_THE:
        assert chuoi in BT.BIEN_THE[ma]["ma_chuoi"], ma
        assert qt == "sr" or chuoi in G1Q.thiet_ke_hop_le_theo_cau_hoi(qt), ma


def test_ten_noi_hieu_qua_van_theo_nhanh_can_thiep():
    d = _suy("Hiệu quả của metformin trong hội chứng buồng trứng đa nang")
    assert d["internal_code"] == "rct" and d["goi_y_tu_ten"] is None


def test_loai_cau_hoi_da_chot_thi_goi_y_yeu_khong_dung_toi():
    d = _suy("Đặc điểm lâm sàng bệnh nhân suy tim", loai_cau_hoi_da_chot=True)
    assert d["internal_code"] == "rct" and d["goi_y_tu_ten"] is None and d["ambiguous"] is False


def test_ten_khai_thiet_ke_khong_bi_goi_y_yeu_ghi_de():
    d = _suy("Kết quả điều trị viêm phổi: nghiên cứu bệnh chứng")
    assert d["internal_code"] == "case_control" and d["goi_y_tu_ten"] is None
    d = _suy("Kết quả điều trị viêm phổi: thử nghiệm ngẫu nhiên có đối chứng")
    assert d["internal_code"] == "rct" and d["goi_y_tu_ten"] is None


@pytest.mark.parametrize("ten, ma", [
    ("Tác dụng hạ đường huyết của cao chiết lá sen trên chuột nhắt trắng", "dong_vat"),
    ("Độc tính tế bào in vitro của curcumin trên dòng tế bào HepG2", "ong_nghiem"),
    ("Nghiên cứu bào chế viên nén bao phim paracetamol", "bao_che"),
    ("Phân tích trắc lượng thư mục các công bố về kháng kháng sinh", "trac_luong_thu_muc"),
    ("Xây dựng hướng dẫn chẩn đoán và điều trị viêm phổi bệnh viện", "xay_dung_huong_dan"),
    ("Dược động học quần thể của vancomycin ở người bệnh hồi sức", "duoc_dong_hoc"),
    ("Thử nghiệm pha I tìm liều dung nạp tối đa của thuốc X", "pha_1_tim_lieu"),
])
def test_loai_hinh_ngoai_chuoi_duoc_goi_ten(ten, ma):
    # báo cả khi loại câu hỏi đã chốt: chuỗi vẫn không phục vụ được loại đó
    for kw in ({}, {"loai_cau_hoi_da_chot": True}):
        d = _suy(ten, **kw)
        assert d["ngoai_chuoi"]["ma"] == ma and d["ambiguous"] is True
        assert "NGOÀI chuỗi" in d["rationale"] and d["ngoai_chuoi"]["chuan"] in d["rationale"]
    assert any("NGOÀI chuỗi" in w for w in G1.check_topic_design_consistency(ten, "rct"))


@pytest.mark.parametrize("ten", [
    "Tổng quan hệ thống các nghiên cứu trên động vật về curcumin",
    "Tương đương sinh học của hai chế phẩm amlodipin trên người tình nguyện khoẻ mạnh",
    "Kết quả thụ tinh trong ống nghiệm ở phụ nữ trên 35 tuổi",
    "Phân lập vi khuẩn và kết quả kháng sinh đồ ở bệnh nhân viêm phổi thở máy",
    "Đặc điểm vi khuẩn phân lập được ở người bệnh nhiễm khuẩn huyết",
])
def test_nghien_cuu_tren_nguoi_va_tong_quan_khong_bi_goi_la_ngoai_chuoi(ten):
    assert _suy(ten)["ngoai_chuoi"] is None


@pytest.mark.parametrize("ten, cam", [
    ("Tuân thủ dùng thuốc ở người bệnh đái tháo đường mới chẩn đoán", "diagnostic"),
    ("Khoảng trễ chẩn đoán lao phổi ở người bệnh ngoại trú", "diagnostic"),
    ("Ý nghĩa của NT-proBNP trong đánh giá mức độ suy tim", "qualitative"),
    ("Khảo sát trải nghiệm người bệnh nội trú bằng bộ câu hỏi của Bộ Y tế", "qualitative"),
])
def test_tu_khoa_manh_khong_khop_nham(ten, cam):
    assert _suy(ten)["internal_code"] != cam


def test_tu_khoa_manh_dung_nghia_van_khop():
    assert _suy("Ý nghĩa của chẩn đoán ung thư đối với người bệnh trẻ")["internal_code"] == "qualitative"
    assert _suy("Trải nghiệm của người chăm sóc người bệnh sa sút trí tuệ")["internal_code"] == "qualitative"
    assert _suy("Xét nghiệm nhanh trong chẩn đoán sốt rét")["internal_code"] == "diagnostic"


def test_chuan_hoa_chi_doi_dau_o_cuoi_am_tiet():
    assert TTD.chuan_hoa("30.  Kĩ thuật HOÁ mô ngoài đoán – thuỷ đậu") == "kỹ thuật hóa mô ngoài đoán - thủy đậu"


def test_pi_ghim_thi_het_mo_ho_nhung_van_giu_canh_bao_ngoai_chuoi():
    d = G1._apply_design_pin(_suy("Đặc điểm tổn thương gan trên chuột cống"), "cohort", {})
    assert d["ambiguous"] is False and d["goi_y_tu_ten"] is None and d["ngoai_chuoi"]["ma"] == "dong_vat"


def test_g1_auto_04_neu_goi_y_va_loai_hinh_ngoai_chuoi():
    def _04(d: dict) -> dict:
        kq = G1Q.evaluate_g1_quality(design=d, artifact_texts={}, artifact_paths={}, g0_checkpoint={}, meta={},
                                     evidence_identifiers={})
        return next(c for c in kq["automatic_criteria"] if c["id"] == "G1-AUTO-04")

    c = _04(_suy("Đặc điểm lâm sàng bệnh nhân suy tim"))
    assert c["status"] == "REVIEW" and "từ kiểu đặt tên" in c["evidence"] and "cross_sectional" in c["evidence"]
    c = _04(_suy("Tác dụng của cao chiết trên chuột cống"))
    assert "ngoài chuỗi" in c["evidence"] and "ARRIVE 2.0" in c["evidence"]
    c = _04(_suy("Hiệu quả của thuốc X: thử nghiệm ngẫu nhiên có đối chứng"))
    assert c["status"] == "PASS" and "kiểu đặt tên" not in c["evidence"]


@pytest.mark.parametrize("ten, co, khong", [
    ("Đặc điểm lâm sàng bệnh nhân suy tim", ["«descriptive»", "«cross_sectional»", "máy không tự điền"], []),
    ("Tổng quan hệ thống về statin", ["«sr_ma»", "PICO của tổng quan"], ["question_type"]),
    ("Hiệu quả của metformin", ["«treatment»", "«rct»"], []),
    ("Tác dụng của cao chiết trên chuột cống", ["NGOÀI chuỗi"], ["question_type"]),
])
def test_cau_de_xuat_cho_g0(ten, co, khong):
    cau = G1.de_xuat_tu_ten(ten)
    assert all(x in cau for x in co) and not any(x in cau for x in khong)


def test_g0_in_de_xuat_chi_khi_chua_chot_loai_cau_hoi():
    import g0_quality_gate as G0Q

    def _04(g0: dict) -> dict:
        kq = G0Q.evaluate_g0_quality(checkpoint={"topic": "Đặc điểm lâm sàng bệnh nhân suy tim"},
                                     meta={"gate_params": {"G0": g0}})
        return next(c for c in kq["human_criteria"] if c["id"] == "G0-HUMAN-04")

    thieu = _04({})
    assert thieu["status"] == "REVIEW" and "«descriptive»" in thieu["action"]
    assert "Máy đề xuất" not in _04({"question_type": "descriptive"})["action"]
    assert G1.de_xuat_tu_ten("SGLT2 và suy tim") == ""
