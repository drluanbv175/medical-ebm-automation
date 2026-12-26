"""K17/K18 — phần mở rộng chuẩn báo cáo CÓ ĐIỀU KIỆN bổ sung sau bản rà soát hệ 10 cổng (13/12/2026).

Bác sĩ chuyển bản rà soát của phiên đám mây sang phiên Mac (nguyên văn: «Gửi vào phiên Dữ liệu hệ thống quá lớn trên
Claude Code để kiểm chứng và hoàn thiện cho hệ thống»). Đối chiếu sổ `config/lop_quy_chuan.json`: sáu chuẩn báo cáo
THIẾU THẬT, nguồn tra PubMed 13/12/2026 và kiểm rút bài OK — SPIRIT-PRO 2018 (PMID 29411037), CONSORT-PRO 2013 (PMID
23443445), CONSORT pilot/feasibility 2016 (PMID 27777223), SAGER 2016 (PMID 29451543; Publisher Correction 2024 PMID
39707570), GRIPP2 2017 (PMID 28768629), CHART 2025 (PMID 40745595 và ba bản đồng xuất bản). CONSORT/SPIRIT-Outcomes
2022 KHÔNG thêm riêng: theo PubMed, CONSORT 2025 (PMID 40228833) và SPIRIT 2025 (PMID 40294953) đã tích hợp các mục
then chốt của phần mở rộng Outcomes.

Mỗi test khoá một hành vi:
  · kích hoạt đúng điều kiện, đúng họ thiết kế (SPIRIT-PRO và CONSORT pilot chỉ cho «rct»; SAGER, GRIPP2, CHART cho
    mọi thiết kế có người tham gia; CHART cần CẢ chatbot lẫn ngữ cảnh tư vấn sức khoẻ);
  · KHÔNG bắt nhầm: câu ở Đặt vấn đề (C1a: «mức hài lòng khác biệt … theo giới [11]»), phủ định, «thử nghiệm thí
    điểm bộ câu hỏi» (thử công cụ đo), «người bệnh tham gia quyết định điều trị» (không phải PPI);
  · ⚪ KHÔNG CHẶN: lý do áp không mang tiền tố «thiết kế» ⇒ `doi_chieu` ghi «chưa đo được» có nguồn, `loi_k17` không
    sinh dòng chặn (chuẩn có điều kiện, như CONSORT-ROUTINE) — và không bao giờ tính là đạt;
  · K18: bài báo đổi SPIRIT-PRO → CONSORT-PRO 2013; bài báo giao thức giữ SPIRIT-PRO;
  · nguồn: mỗi chuẩn có PMID/DOI ở sổ quy chuẩn và trong STANDARDS_BASIS của G1/G7;
  · văn bản THẬT của hai đề tài (tệp được theo dõi trong git) không kích hoạt chuẩn mới nào dưới thiết kế thật
    (cắt ngang), và không kích hoạt SAGER/GRIPP2/CHART dưới MỌI mã thiết kế.

Văn bản mẫu là câu do hệ viết (không phải dữ liệu thật, không có thông tin người bệnh).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import g1_quality_gate as G1  # noqa: E402
import g7_quality_gate as G7  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as K  # noqa: E402
import tieu_chi_ban_thao as TB  # noqa: E402
import tieu_chi_chuan_de_cuong as TC  # noqa: E402

from tests import de_tai_mau as DTM  # noqa: E402

MOI = ("SPIRIT-PRO 2018", "CONSORT Pilot 2016", "SAGER 2016", "GRIPP2 2017", "CHART 2025")
KHONG_THEO_THIET_KE = ("SAGER 2016", "GRIPP2 2017", "CHART 2025")


def _dc(van: str, *, dat_van_de: str = "Bối cảnh chung của vấn đề.") -> str:
    """Đề cương tối thiểu: câu cần xét nằm ở Phương pháp (hoặc ở Đặt vấn đề khi truyền)."""
    return "\n\n".join(["# ĐỀ CƯƠNG", "## ĐẶT VẤN ĐỀ", dat_van_de,
                        "## ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", van]) + "\n"


def _chuan(thiet_ke: str, md: str) -> set:
    return {c for c, _ in K.chuan_ap_dung(thiet_ke, md)}


# ───────────────────────────── kích hoạt đúng ─────────────────────────────
@pytest.mark.parametrize("thiet_ke,van,chuan", [
    ("rct", "Kết cục chính là điểm EQ-5D-5L sau 12 tuần.", "SPIRIT-PRO 2018"),
    ("rct", "Kết cục phụ: kết cục do người bệnh tự báo cáo về triệu chứng đau.", "SPIRIT-PRO 2018"),
    ("rct", "Secondary outcomes include patient-reported outcomes collected electronically.", "SPIRIT-PRO 2018"),
    ("rct", "Chất lượng cuộc sống liên quan đến sức khoẻ đo bằng SF-36.", "SPIRIT-PRO 2018"),
    ("rct", "Đây là thử nghiệm ngẫu nhiên thí điểm nhằm ước lượng tỷ lệ tuyển chọn.", "CONSORT Pilot 2016"),
    ("rct", "This is a pilot randomised controlled trial of a nurse-led clinic.", "CONSORT Pilot 2016"),
    ("rct", "A feasibility trial will assess retention and adherence.", "CONSORT Pilot 2016"),
    ("cross_sectional", "Mức kiểm soát huyết áp được so sánh theo giới tính bằng kiểm định khi bình phương.",
     "SAGER 2016"),
    ("cohort", "Phân tích phân nhóm theo giới để đánh giá khác biệt nguy cơ.", "SAGER 2016"),
    ("rct", "Sex-disaggregated results will be reported for the primary outcome.", "SAGER 2016"),
    ("cross_sectional", "Sự tham gia của người bệnh vào thiết kế nghiên cứu được bảo đảm qua hai đại diện.",
     "GRIPP2 2017"),
    ("cohort", "Patient and public involvement: a patient panel reviewed the protocol.", "GRIPP2 2017"),
    ("qualitative", "Nhóm tư vấn người bệnh góp ý bộ câu hỏi phỏng vấn.", "GRIPP2 2017"),
    ("cohort", "Đại diện người bệnh góp ý đề cương (PPI).", "GRIPP2 2017"),
    ("cross_sectional", "Đánh giá độ chính xác của chatbot khi tư vấn sức khoẻ cho người bệnh đái tháo đường.",
     "CHART 2025"),
    ("diagnostic", "We evaluate a conversational agent providing health advice to patients.", "CHART 2025"),
])
def test_kich_hoat_dung_dieu_kien(thiet_ke: str, van: str, chuan: str) -> None:
    assert chuan in _chuan(thiet_ke, _dc(van))


@pytest.mark.parametrize("van,chuan", [
    ("Kết cục chính là điểm EQ-5D-5L sau 12 tuần.", "SPIRIT-PRO 2018"),
    ("Đây là thử nghiệm ngẫu nhiên thí điểm nhằm ước lượng tỷ lệ tuyển chọn.", "CONSORT Pilot 2016"),
])
@pytest.mark.parametrize("thiet_ke", ["cross_sectional", "cohort", "case_control", "diagnostic", "qualitative"])
def test_phan_mo_rong_thu_nghiem_chi_cho_rct(thiet_ke: str, van: str, chuan: str) -> None:
    assert chuan not in _chuan(thiet_ke, _dc(van))


def test_chatbot_can_ca_ngu_canh_tu_van_suc_khoe() -> None:
    assert "CHART 2025" not in _chuan("cross_sectional", _dc("Phiếu được nhập qua chatbot nội bộ của khoa."))
    assert "CHART 2025" not in _chuan("cross_sectional", _dc("Bác sĩ tư vấn sức khoẻ cho người bệnh tại phòng khám."))


def test_tong_quan_he_thong_khong_ap_phan_mo_rong_nguoi_tham_gia() -> None:
    md = _dc("So sánh hiệu quả theo giới tính giữa các nghiên cứu gộp.")
    assert not _chuan("systematic_review", md) & set(MOI)


# ───────────────────────────── không bắt nhầm ─────────────────────────────
@pytest.mark.parametrize("thiet_ke,van", [
    ("rct", "Bộ câu hỏi được thử nghiệm thí điểm bộ câu hỏi trên 30 người trước khi dùng."),
    ("rct", "Phiếu sẽ được thử nghiệm thí điểm phiếu thu thập trên 10 hồ sơ."),
    ("cross_sectional", "Người bệnh tham gia quyết định điều trị cùng bác sĩ (ra quyết định chung)."),
    ("cross_sectional", "Sự tham gia của người bệnh vào quyết định điều trị là một biến số độc lập."),
    ("cross_sectional", "Không phân tích theo giới tính vì cỡ mẫu nhỏ."),
    ("cross_sectional", "Câu trả lời của ChatGPT không được dùng; nghiên cứu khảo sát hài lòng."),
    ("rct", "Kết cục chính là HbA1c sau 24 tuần."),
    # 26/12/2026: 10 bài thuần tập giả lập về thuốc này từng bị gắn GRIPP2
    ("cohort", "Phơi nhiễm là dùng thuốc ức chế bơm proton (PPI) liên tục; nhóm so sánh không dùng PPI."),
])
def test_khong_bat_nham(thiet_ke: str, van: str) -> None:
    assert not _chuan(thiet_ke, _dc(van)) & set(MOI), van


def test_cau_o_dat_van_de_khong_kich_hoat() -> None:
    """Câu thật của C1a ở Đặt vấn đề — tổng quan y văn, không phải việc đề tài làm."""
    dvd = ("Ở người bệnh ngoại trú trong nước, mức hài lòng khác biệt theo nghề nghiệp [1, 10], theo giới và thu "
           "nhập [11]. Thử nghiệm ngẫu nhiên thí điểm của nhóm khác dùng EQ-5D và chatbot tư vấn sức khoẻ.")
    md = _dc("Nghiên cứu cắt ngang mô tả mức hài lòng.", dat_van_de=dvd)
    for tk in ("cross_sectional", "rct"):
        assert not _chuan(tk, md) & set(MOI), tk


# ───────────────────────────── ⚪ không chặn, không bao giờ đạt ─────────────────────────────
# 15/12/2026: CONSORT Pilot 2016 đã có bảng mục (`tieu_chi_chuan_de_cuong.BANG`, PR thí điểm/khả thi) — không còn ở
# nhóm «chưa đo được»; chốt riêng ở `test_consort_pilot_co_bang_muc_duoc_do`. 26/12/2026: SAGER 2016 cũng đã có bảng
# mục, chốt ở `test_sager_2016_20261226.py`
@pytest.mark.parametrize("thiet_ke,van,chuan", [
    ("rct", "Kết cục chính là điểm EQ-5D-5L sau 12 tuần.", "SPIRIT-PRO 2018"),
    ("cohort", "Patient and public involvement: a patient panel reviewed the protocol.", "GRIPP2 2017"),
    ("cross_sectional", "Đánh giá chatbot khi tư vấn sức khoẻ cho người bệnh.", "CHART 2025"),
])
def test_chua_co_bang_muc_thi_chua_do_nhung_khong_chan(thiet_ke: str, van: str, chuan: str) -> None:
    md = _dc(van)
    kq = K.doi_chieu(md, thiet_ke)
    ly_do = dict(kq["chuan"])[chuan]
    assert not ly_do.startswith("thiết kế"), "chuẩn có điều kiện — tiền tố «thiết kế» biến nó thành chuẩn cơ sở (chặn)"
    chua_do = dict(kq["chua_do"])
    assert chuan in chua_do and "KHÔNG ĐO ĐƯỢC" in chua_do[chuan] and "PMID" in chua_do[chuan]
    assert chuan not in K.chuan_co_so_chua_do(kq)
    assert not any(chuan in dong for dong in K.loi_k17(md, thiet_ke))
    assert not any(r.chuan == chuan and r.trang_thai == "dat" for r in kq["ket_qua"])


def test_moi_chuan_dieu_kien_deu_co_ly_do_chua_do() -> None:
    ten = {t for t, *_ in K.CHUAN_DIEU_KIEN_THIET_KE}
    assert ten == set(MOI)
    # mỗi chuẩn có điều kiện: hoặc có bảng mục (được đo), hoặc có lý do «chưa đo được» kèm nguồn — không bao giờ vắng cả
    # hai; CONSORT Pilot 2016 có bảng mục từ 15/12/2026, SAGER 2016 từ 26/12/2026
    co_bang = {t for t in ten if t in TC.BANG}
    assert co_bang == {"CONSORT Pilot 2016", "SAGER 2016"}, co_bang
    assert ten - co_bang <= set(TC.CHUAN_CHUA_CO_NGUON), "chưa có bảng mục ⇒ phải có lý do «chưa đo được» kèm nguồn"
    assert not co_bang & set(TC.CHUAN_CHUA_CO_NGUON), "đã có bảng mục thì không được còn lý do «chưa đo được»"
    assert "CONSORT-PRO 2013" in TC.CHUAN_CHUA_CO_NGUON


def test_consort_pilot_co_bang_muc_duoc_do() -> None:
    """CONSORT Pilot 2016 vẫn là chuẩn CÓ ĐIỀU KIỆN (kích hoạt theo câu thí điểm/khả thi, không phải chuẩn cơ sở của
    thiết kế) nhưng nay được ĐO theo bảng mục — không rơi vào «chưa đo được»."""
    md = _dc("Đây là thử nghiệm ngẫu nhiên thí điểm nhằm ước lượng tỷ lệ tuyển chọn.")
    kq = K.doi_chieu(md, "rct")
    chuan = "CONSORT Pilot 2016"
    assert not dict(kq["chuan"])[chuan].startswith("thiết kế")
    assert chuan not in dict(kq["chua_do"])
    assert any(r.chuan == chuan for r in kq["ket_qua"])


def test_khong_them_rieng_outcomes_2022() -> None:
    """CONSORT/SPIRIT 2025 đã tích hợp mục then chốt của Outcomes 2022 (theo PubMed) — không chấm trùng."""
    ten = set(K.NGUON_CHUAN) | set(TC.NGUON_CHUAN_THEM) | {t for t, *_ in K.CHUAN_DIEU_KIEN_THIET_KE}
    assert not any("Outcomes" in t for t in ten)


# ───────────────────────────── K18 ─────────────────────────────
_BAN_THAO_PRO = "\n\n".join(["# BẢN THẢO", "## GIỚI THIỆU", "Bối cảnh.", "## PHƯƠNG PHÁP",
                             "Kết cục chính là điểm EQ-5D-5L sau 12 tuần.", "## KẾT QUẢ", "…", "## BÀN LUẬN", "…"])


def test_k18_bai_bao_dung_consort_pro() -> None:
    assert TB.CHUAN_BAN_THAO["SPIRIT-PRO 2018"] == "CONSORT-PRO 2013"
    kq = K.doi_chieu(_BAN_THAO_PRO, "rct", che_do="ban_thao")
    chuan = {c for c, _ in kq["chuan"]}
    assert "CONSORT-PRO 2013" in chuan and "SPIRIT-PRO 2018" not in chuan
    assert "CONSORT-PRO 2013" in dict(kq["chua_do"])


def test_k18_bai_bao_giao_thuc_giu_spirit_pro() -> None:
    kq = K.doi_chieu(_dc("Kết cục chính là điểm EQ-5D-5L sau 12 tuần."), "rct", che_do="giao_thuc")
    chuan = {c for c, _ in kq["chuan"]}
    assert "SPIRIT-PRO 2018" in chuan and "CONSORT-PRO 2013" not in chuan


# ───────────────────────────── nguồn ─────────────────────────────
_NGUON = {
    "SPIRIT-PRO 2018": ("SPIRIT-PRO-2018", "29411037", "10.1001/jama.2017.21903", ("G1",)),
    "CONSORT-PRO 2013": ("CONSORT-PRO-2013", "23443445", "10.1001/jama.2013.879", ("G7",)),
    "CONSORT Pilot 2016": ("CONSORT-PILOT-2016", "27777223", "10.1136/bmj.i5239", ("G1", "G7")),
    "SAGER 2016": ("SAGER-2016", "29451543", "10.1186/s41073-016-0007-6", ("G1", "G7")),
    "GRIPP2 2017": ("GRIPP2-2017", "28768629", "10.1136/bmj.j3453", ("G1", "G7")),
    "CHART 2025": ("CHART-2025", "40745595", "10.1186/s12916-025-04274-w", ("G1", "G7")),
}


@pytest.mark.parametrize("ten", sorted(_NGUON))
def test_moi_chuan_co_nguon_trong_so_va_co_so_cong(ten: str) -> None:
    ma, pmid, doi, cong = _NGUON[ten]
    so = {c["ma"]: c for c in json.loads((BASE / "config/lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
    assert ma in so, ma
    m = so[ma]
    assert pmid in m["pmid"] and m["nguon"] == f"https://doi.org/{doi}" and tuple(m["ap_dung_cong"]) == cong
    assert m["phien_ban"] == ten and m["ngay_ra_soat"] >= "2026-12-13"
    assert f"PMID {pmid}" in (TC.NGUON_CHUAN_THEM.get(ten) or "")
    for g, mod in (("G1", G1), ("G7", G7)):
        khai = [x for x in mod._STANDARDS_BASIS if isinstance(x, dict) and x.get("standard") == ten]
        if g in cong:
            assert len(khai) == 1 and khai[0]["pmid"] == pmid and khai[0]["doi"] == doi, (g, ten)
        else:
            assert not khai, (g, ten)


# ───────────────────────────── văn bản thật ─────────────────────────────
_THAT = (
    (DTM.C1A, f"DE_CUONG_NOP_HOI_DONG_{DTM.C1A}.md"),
    (DTM.C1A, "Bai-bao-giao-thuc_Hai-long-C1a_BVQY175.md"),
    (DTM.BTM, f"DE_CUONG_NOP_HOI_DONG_{DTM.BTM}.md"),
)


@pytest.mark.parametrize("ma, tep", _THAT)
def test_van_ban_that_khong_kich_hoat(ma: str, tep: str) -> None:
    md = (DTM.ho_so_that(ma, tep) / tep).read_text(encoding="utf-8")
    assert not K.chuan_dieu_kien_thiet_ke("cross_sectional", md), tep  # thiết kế thật của cả hai đề tài
    for tk in K.CHUAN_CO_SO:
        kich = {c for c, _ in K.chuan_dieu_kien_thiet_ke(tk, md)}
        assert not kich & set(KHONG_THEO_THIET_KE), (tep, tk, kich)
