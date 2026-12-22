"""Thông tư 230/2026/TT-BQP — dữ liệu cá nhân thuộc phạm vi quản lý của Bộ Quốc phòng (23/12/2026).

Hai đề tài thật làm tại bệnh viện quân đội và còn chạy sau ngày Thông tư có hiệu lực (01/02/2027). Đọc từ bản gốc có chữ
ký số trên bqp.vn. Mỗi test khoá một hành vi:

  · chỉ cảnh báo khi đủ ba điều kiện: đơn vị quân đội, có dữ liệu cá nhân, còn mốc từ 02/2027;
  · máy hỏi phạm vi chứ không kết luận; đề cương ghi «không thuộc phạm vi» thì hết cảnh báo;
  · bốn điểm theo Thông tư (dữ liệu đặc thù, 48 giờ, nơi nhận hồ sơ, 05 ngày làm việc): đã nêu thì hết;
  · chỉ in kèm đề cương nộp, không chặn, không vào phép đo của đợt chuẩn về Luật 54/2026 và Nghị định 330;
  · sổ quy chuẩn, cơ sở chuẩn G2 và G5, bảng tham chiếu pháp lý, bộ đọc điều khoản khớp nhau.

Văn bản mẫu là câu do hệ viết, không có thông tin người bệnh. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))

import can_cu_dao_duc as CC  # noqa: E402
import g2_quality_gate as G2  # noqa: E402
import g5_quality_gate as G5  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KNH  # noqa: E402
import lop_quy_chuan as LQ  # noqa: E402
import skill_standards as SK  # noqa: E402

MA = "TT-230-2026-BQP"
SO = {c["ma"]: c for c in json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
NEN = "Đề tài tại Bệnh viện Quân y 175, dữ liệu cá nhân được giả danh hoá. Thu thập đến 03/2027."
DAN = "Đã đối chiếu Thông tư 230/2026/TT-BQP."
DU = ("Đơn vị bảo mật xác định theo Thông tư 230/2026/TT-BQP. Khi phát hiện vi phạm, báo Bộ Tư lệnh 86 trong 48 giờ. "
      "Hồ sơ đánh giá tác động gửi Bộ Tư lệnh 86. Yêu cầu chỉnh sửa được thực hiện trong 05 ngày làm việc.")


def _loai(vb: str) -> list:
    """Nhãn từng cảnh báo theo thứ tự in: pham_vi · dac_thu · 48_gio · noi_nhan · 5_ngay."""
    nhan = {"đề tài tại đơn vị quân đội": "pham_vi", "có nhắc ": "dac_thu", "chưa nêu báo vi phạm": "48_gio",
            "chưa nêu nơi nhận hồ sơ": "noi_nhan", "chưa nêu chỉnh sửa": "5_ngay"}
    ra = []
    for d in CC.canh_bao_tt_230_bqp(vb):
        loi = d.removeprefix("nếu dữ liệu thuộc phạm vi Thông tư 230: ")
        ten = next(v for k, v in nhan.items() if loi.startswith(k))
        assert (loi == d) is (ten == "pham_vi"), d  # bốn điểm sau luôn đặt trong điều kiện «nếu»
        ra.append(ten)
    return ra


# ───────────────────────────── khi nào áp ─────────────────────────────
@pytest.mark.parametrize("vb,co", [
    (NEN, True),
    (NEN.replace("Bệnh viện Quân y 175", "Bệnh viện Trung ương Quân đội 108"), True),
    (NEN.replace("Bệnh viện Quân y 175", "một bệnh viện quân đội"), True),
    (NEN.replace("Bệnh viện Quân y 175", "Bệnh viện Chợ Rẫy"), False),
    (NEN.replace("dữ liệu cá nhân được giả danh hoá", "tổng quan các bài đã công bố"), False),
    (NEN.replace("03/2027", "02/2027"), True),
    (NEN.replace("03/2027", "01/2027"), False),
])
def test_chi_ap_cho_don_vi_quan_doi_con_moc_tu_02_2027(vb: str, co: bool) -> None:
    assert bool(CC.canh_bao_tt_230_bqp(vb)) is co


def test_moc_khop_ngay_hieu_luc_trong_so() -> None:
    nam, thang = CC.HIEU_LUC_TT_230
    assert f"hiệu lực 01/{thang:02d}/{nam}" in SO[MA]["phien_ban"]
    assert f"có mốc 03/2027, từ 01/{thang:02d}/{nam} trở đi" in CC.canh_bao_tt_230_bqp(NEN)[0]


# ───────────────────────────── phạm vi: hỏi, không kết luận ─────────────────────────────
def test_hoi_pham_vi_chu_khong_ket_luan() -> None:
    dau = CC.canh_bao_tt_230_bqp(NEN)[0]
    assert "đơn vị bảo mật và pháp chế xác định" in dau and "người bệnh dân sự" in dau
    assert _loai(f"{NEN} {DAN}") == ["48_gio", "noi_nhan", "5_ngay"]


@pytest.mark.parametrize("cau,het", [
    ("Pháp chế kết luận dữ liệu không thuộc phạm vi của Thông tư 230/2026/TT-BQP.", True),
    ("Thông tư 230/2026/TT-BQP: pháp chế kết luận không áp dụng cho đề tài.", True),
    ("Người bệnh không thuộc nhóm ưu tiên. Đã đối chiếu Thông tư 230/2026/TT-BQP.", False),  # hai câu khác nhau
])
def test_da_ket_luan_khong_thuoc_pham_vi_thi_het(cau: str, het: bool) -> None:
    assert (CC.canh_bao_tt_230_bqp(f"{NEN} {cau}") == []) is het


# ───────────────────────────── bốn điểm theo Thông tư ─────────────────────────────
def test_neu_du_thi_het_canh_bao() -> None:
    assert CC.canh_bao_tt_230_bqp(f"{NEN} {DU}") == []


@pytest.mark.parametrize("cau,nhom", [
    ("Nhóm đối tượng: quân nhân / BHYT / dịch vụ.", "quân nhân"),
    ("Phiếu hỏi nghề nghiệp và số thẻ BHYT.", "nghề nghiệp, số thẻ BHYT"),
    ("Phiếu ghi đơn vị công tác của quân nhân.", "đơn vị công tác, quân nhân"),
    ("Danh sách nghiên cứu viên ghi đơn vị công tác.", ""),  # của người làm nghiên cứu
    ("Xung đột về lợi ích nghề nghiệp của chủ nhiệm; loại người mắc bệnh nghề nghiệp.", ""),
    ("Phiếu không có ô ghi họ tên, số thẻ BHYT.", ""),
    ("Nhóm quân nhân là dữ liệu cá nhân đặc thù, do người được Bệnh viện giao thu thập.", ""),
])
def test_nhac_truong_du_lieu_dac_thu(cau: str, nhom: str) -> None:
    ds = [d for d in CC.canh_bao_tt_230_bqp(f"{NEN} {DU} {cau}")]
    assert len(ds) == bool(nhom)
    assert not nhom or f": có nhắc {nhom} mà chưa nêu" in ds[0]


@pytest.mark.parametrize("cau,thieu", [
    ("Biến cố nghiêm trọng báo Hội đồng trong 48 giờ.", True),  # an toàn người tham gia, không phải vi phạm dữ liệu
    ("Khi có sự cố dữ liệu, thông báo trong 72 giờ.", True),
    ("Khi có sự cố dữ liệu, thông báo trong 48 giờ.", False),
    ("Trong 48 giờ kể từ khi phát hiện vi phạm, chủ nhiệm báo bằng văn bản.", False),
])
def test_bao_vi_pham_48_gio(cau: str, thieu: bool) -> None:
    assert ("48_gio" in _loai(f"{NEN} {cau}")) is thieu


@pytest.mark.parametrize("cau,thieu", [
    ("Hồ sơ đánh giá tác động gửi cơ quan chuyên trách.", True),
    ("Vi phạm dữ liệu báo Bộ Tư lệnh 86.", True),  # nói nơi báo vi phạm, chưa nói nơi nhận hồ sơ
    ("Hồ sơ đánh giá tác động gửi Bộ Tư lệnh 86.", False),
])
def test_noi_nhan_ho_so_danh_gia_tac_dong(cau: str, thieu: bool) -> None:
    assert ("noi_nhan" in _loai(f"{NEN} {cau}")) is thieu


@pytest.mark.parametrize("cau,thieu", [
    ("Yêu cầu chỉnh sửa được thực hiện trong 10 ngày.", True),
    ("Yêu cầu chỉnh sửa được thực hiện trong 15 ngày làm việc.", True),
    ("Yêu cầu chỉnh sửa được thực hiện trong 5 ngày làm việc.", False),
    ("Đề nghị miễn lấy sự đồng ý của người bệnh.", False),  # không liên hệ người bệnh thì không có quy trình này
])
def test_chinh_sua_trong_5_ngay_lam_viec(cau: str, thieu: bool) -> None:
    assert ("5_ngay" in _loai(f"{NEN} {cau}")) is thieu


# ───────────────────────────── nối dây ─────────────────────────────
def test_kem_de_cuong_nop_nhung_khong_vao_phep_do_dot_chuan(tmp_path: Path) -> None:
    md = tmp_path / "DE_CUONG_NOP_HOI_DONG_ZZ-QP.md"
    md.write_text(f"{NEN} Nhóm đối tượng: quân nhân.", encoding="utf-8", newline="\n")
    ds = KNH.canh_bao_phap_ly(tmp_path, "ZZ-QP")
    moi = [f"Pháp lý: {d}" for d in CC.canh_bao_tt_230_bqp(md.read_text(encoding="utf-8"))]
    assert len(moi) == 5 and [d for d in ds if "230/2026" in d] == moi
    do = json.dumps(CC.do_tac_dong_van_ban_moi("ZZ-QP", "G5", tmp_path, "v1"), ensure_ascii=False)
    assert "230/2026" not in do


# ───────────────────────────── bảng ↔ sổ ↔ cổng ─────────────────────────────
def test_so_khop_dung_mot_co_so_o_g2_va_g5() -> None:
    muc = SO[MA]
    assert muc["ap_dung_cong"] == ["G2", "G5"] and muc["bac_uu_tien"] == 1 and "://bqp.vn/" in muc["nguon"]
    for m in (G2, G5):
        khop = [x for x in m.STANDARDS_BASIS if re.search(muc["khop_co_so"], x["standard"])]
        assert len(khop) == 1 and khop[0]["url"] == muc["nguon"]
        assert "Đề tài tại đơn vị quân đội, từ 01/02/2027" in khop[0]["scope"]
    assert [r["phien_ban"] for r in SK.LEGAL_ETHICS_REFS if "230/2026" in r["phien_ban"]] == [
        "230/2026/TT-BQP (hiệu lực 01/02/2027)"]


def test_moi_can_cu_in_ra_co_trong_so() -> None:
    dan = {x for d in CC.canh_bao_tt_230_bqp(f"{NEN} Nhóm đối tượng: quân nhân.")
           for x in LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN[MA], d)}
    assert dan == {"3.1", "3.4.c", "5.1", "7.2", "10.1", "10.2", "12.1", "17.1", "25.5", "31.1"}
    assert dan <= set(SO[MA]["dieu_khoan"])


def test_so_neu_ro_dieu_thong_tu_khong_noi() -> None:
    ghi = SO[MA]["luu_y_ap_dung"]
    assert any("không kể người bệnh dân sự" in x and "đơn vị bảo mật và pháp chế" in x for x in ghi)
    assert any("Không có điều nào về nghiên cứu khoa học" in x for x in ghi)
    assert any("05 ngày làm việc" in x and "48 giờ" in x and "72 giờ" in x for x in ghi)


@pytest.mark.parametrize("ten", ["Thông tư 230/2026/TT-BQP", "Thông tư số 230/2026/TT-BQP", "TT 230/2026"])
def test_doc_dieu_khoan_cua_thong_tu(ten: str) -> None:
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN[MA], f"{ten}, Điều 3 khoản 1; khoản 4 điểm c") == ["3.1", "3.4.c"]
