"""Luật Dữ liệu 60/2024/QH15, Nghị định 165/2025/NĐ-CP và danh mục ở Quyết định 20/2025/QĐ-TTg (23/12/2026).

Nghị định 363/2026/NĐ-CP xử phạt vi phạm nghĩa vụ đặt ra ở Luật Dữ liệu; sổ quy chuẩn trước đó chưa có luật gốc. Đọc từ
bản gốc: văn bản hợp nhất 42/VBHN-VPQH, Luật 39/2026/QH16, Nghị định 165/2025/NĐ-CP, Quyết định 20/2025/QĐ-TTg. Mỗi test
khoá một hành vi:

  · câu dẫn nêu đủ luật sửa đổi: Luật 116/2025 luôn nêu, Luật 39/2026 chỉ khi đề tài còn hoạt động từ 07/2027;
  · cảnh báo nhắc phân loại dữ liệu, nhóm người ở Mục I khoản 15 của danh mục, và mốc 01/07/2027; đã nêu thì hết;
  · chỉ cảnh báo kèm đề cương nộp, không chặn, không mở rộng phép đo của đợt chuẩn về Luật 54/2026 và Nghị định 330;
  · bảng luật sửa đổi, sổ quy chuẩn và bảng tham chiếu pháp lý khớp nhau; bộ đọc điều khoản nhận tên đầy đủ của luật.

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
import g6_quality_gate as G6  # noqa: E402
import g10_quality_gate as G10  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as KNH  # noqa: E402
import lop_quy_chuan as LQ  # noqa: E402
import skill_standards as SK  # noqa: E402

SO = {c["ma"]: c for c in json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
NEN = "Dữ liệu trích từ hồ sơ bệnh án được khử định danh."
LOAI = "Bệnh viện phân loại đây là dữ liệu khác, không phải dữ liệu cốt lõi, dữ liệu quan trọng."
MOC = "Thu thập đến 09/2027."
MA_MOI = ("LUAT-60-2024", "LUAT-116-2025", "LUAT-39-2026", "ND-165-2025", "QD-20-2025")


def _loai(vb: str) -> list:
    """Nhãn của từng cảnh báo theo thứ tự in: dan (câu dẫn) · phan_loai · nhom (khoản 15) · moc (Luật 39/2026)."""
    nhan = {"dẫn Luật Dữ liệu mà chưa nêu": "dan", "chưa nêu dữ liệu của đề tài": "phan_loai", "có nhắc ": "nhom",
            "đề tài có mốc ": "moc"}
    return [next(v for k, v in nhan.items() if d.startswith(k)) for d in CC.canh_bao_luat_du_lieu(vb)]


# ───────────────────────────── câu dẫn ─────────────────────────────
def test_cau_dan_neu_du_luat_sua_doi() -> None:
    dau = "Luật Dữ liệu số 60/2024/QH15, được sửa đổi, bổ sung bởi Luật An ninh mạng số 116/2025/QH15"
    assert CC.dan_luat_du_lieu() == dau
    assert CC.dan_luat_du_lieu(tu_01_07_2027=True) == (
        dau + " và Luật An ninh dữ liệu số 39/2026/QH16 (hiệu lực từ 01/07/2027)")


def test_dan_dung_cau_mau_thi_het_canh_bao() -> None:
    assert CC.canh_bao_luat_du_lieu(CC.dan_luat_du_lieu()) == []
    assert CC.canh_bao_luat_du_lieu(f"{NEN} {LOAI} {CC.dan_luat_du_lieu(True)}. {MOC}") == []


@pytest.mark.parametrize("vb,co", [
    ("Theo Luật Dữ liệu số 60/2024/QH15.", True),
    ("Theo Luật Dữ liệu, sửa bởi Luật số 116/2025/QH15.", False),
    ("Theo Luật Dữ liệu, sửa bởi Luật An ninh mạng số 116/2025.", False),
    ("Theo Luật Dữ liệu và Nghị định 116/2025/NĐ-CP.", True),  # nghị định trùng số không phải luật sửa đổi
    ("Theo Luật An ninh dữ liệu số 39/2026/QH16.", False),
])
def test_canh_bao_cau_dan(vb: str, co: bool) -> None:
    assert ("dan" in _loai(vb)) is co


def test_cau_mau_trong_canh_bao_theo_moc() -> None:
    assert CC.dan_luat_du_lieu(True) in CC.canh_bao_luat_du_lieu(f"Theo Luật Dữ liệu. {MOC}")[0]
    assert "39/2026" not in CC.canh_bao_luat_du_lieu("Theo Luật Dữ liệu. Thu thập đến 06/2027.")[0]


# ───────────────────────────── phân loại, nhóm người, mốc ─────────────────────────────
@pytest.mark.parametrize("vb,ra", [
    (NEN, ["phan_loai"]),
    (f"{NEN} {LOAI}", []),
    (f"{NEN} Đã đối chiếu Quyết định 20/2025/QĐ-TTg.", []),
    (f"{NEN} Sự hài lòng là chỉ số cốt lõi, biến quan trọng.", ["phan_loai"]),  # «cốt lõi» không nói về dữ liệu
    ("Tổng quan hệ thống các nghiên cứu đã công bố.", []),
])
def test_nhac_phan_loai_du_lieu(vb: str, ra: list) -> None:
    assert _loai(vb) == ra


@pytest.mark.parametrize("cau,nhom", [
    ("Nhóm đối tượng: quân nhân / BHYT / dịch vụ.", "quân nhân"),
    ("Nghề nghiệp: 1. Cán bộ công chức/viên chức; 2. Nông dân.", "công chức, viên chức"),
    ("Người bệnh thuộc lực lượng vũ trang.", "lực lượng vũ trang"),
    ("Đề tài không hỏi người bệnh là quân nhân hay dân sự.", ""),
    ("Phối hợp với nhân viên chức năng của khoa.", ""),
    ("Nhóm quân nhân: đơn vị bảo mật kết luận theo Mục I khoản 15 Quyết định 20/2025/QĐ-TTg.", ""),
    ("Nhóm quân nhân: theo Quyết định 20/2025/QĐ-TTg, Mục I khoản 15, đơn vị bảo mật kết luận.", ""),
    ("Nhóm quân nhân: đã đối chiếu Quyết định 20/2025/QĐ-TTg.", "quân nhân"),  # chưa nói tới khoản 15
])
def test_nhac_nhom_nguoi_o_khoan_15(cau: str, nhom: str) -> None:
    ds = [d for d in CC.canh_bao_luat_du_lieu(f"{NEN} {LOAI} {cau}") if d.startswith("có nhắc ")]
    assert (ds[0].split(":")[0] if ds else "") == (f"có nhắc {nhom}" if nhom else "")
    assert not ds or ("đơn vị bảo mật và pháp chế xác định" in ds[0] and "Mục I khoản 15" in ds[0])


@pytest.mark.parametrize("vb,co", [
    ("Thu thập đến 06/2027.", False), ("Thu thập đến 07/2027.", True), ("Số liệu thu trong tháng 5–10/2027.", True),
    ("Kết thúc 12/2028; rà lại theo Luật số 39/2026/QH16.", False),
    ("Kết thúc 12/2028; theo Nghị định 39/2026/NĐ-CP.", True),
])
def test_moc_tu_thang_7_2027_thi_nhac_luat_an_ninh_du_lieu(vb: str, co: bool) -> None:
    assert ("moc" in _loai(f"{NEN} {LOAI} {vb}")) is co


# ───────────────────────────── nối dây ─────────────────────────────
def test_kem_de_cuong_nop_nhung_khong_vao_phep_do_dot_chuan(tmp_path: Path) -> None:
    md = tmp_path / "DE_CUONG_NOP_HOI_DONG_ZZ-DL.md"
    md.write_text(f"{NEN} Nhóm đối tượng: quân nhân. {MOC}", encoding="utf-8", newline="\n")
    ds = KNH.canh_bao_phap_ly(tmp_path, "ZZ-DL")
    moi = [f"Pháp lý: {d}" for d in CC.canh_bao_luat_du_lieu(md.read_text(encoding="utf-8"))]
    assert len(moi) == 3 and ds[-3:] == moi
    # đợt chuẩn dự thảo về Luật 54/2026 và Nghị định 330 giữ nguyên phạm vi bác sĩ sẽ duyệt
    do = json.dumps(CC.do_tac_dong_van_ban_moi("ZZ-DL", "G5", tmp_path, "v1"), ensure_ascii=False)
    assert "60/2024" not in do and "20/2025/QĐ-TTg" not in do


# ───────────────────────────── bảng ↔ sổ ↔ cổng ─────────────────────────────
def test_bang_luat_sua_doi_khop_so_va_bang_tham_chieu() -> None:
    muc = [r["phien_ban"] for r in SK.LEGAL_ETHICS_REFS if r["phien_ban"].startswith("60/2024/QH15")]
    assert len(muc) == 1 and len(CC.LUAT_SUA_DU_LIEU) == 2
    for _ten, so, (nam, thang), ngay, can_cu in CC.LUAT_SUA_DU_LIEU:
        ma = "LUAT-" + "-".join(so.split("/")[:2])
        assert ngay in SO[ma]["phien_ban"] and ngay == f"01/{thang:02d}/{nam}", ma
        dan = LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN[ma], can_cu)
        assert dan and set(dan) <= set(SO[ma]["dieu_khoan"]), ma
        assert so in SO["LUAT-60-2024"]["phien_ban"] and f"{so} (hiệu lực {ngay})" in muc[0]


def test_nam_muc_moi_khop_dung_mot_co_so_cua_tung_cong() -> None:
    gan = {"LUAT-60-2024": ["G2", "G5", "G6", "G10"], "LUAT-116-2025": ["G2"], "LUAT-39-2026": ["G2", "G5"],
           "ND-165-2025": ["G2", "G5", "G10"], "QD-20-2025": ["G2", "G5"]}
    assert set(gan) == set(MA_MOI)
    for ma, cong in gan.items():
        assert SO[ma]["ap_dung_cong"] == cong and SO[ma]["bac_uu_tien"] == 1, ma
        assert "chinhphu.vn/" in SO[ma]["nguon"], ma
        for ten, m in (("G2", G2), ("G5", G5), ("G6", G6), ("G10", G10)):
            khop = [x for x in m.STANDARDS_BASIS if re.search(SO[ma]["khop_co_so"], x["standard"])]
            assert len(khop) == (ten in cong), (ma, ten)


def test_so_neu_ranh_gioi_va_viec_danh_muc_sap_sua() -> None:
    dl, dm, nd = (SO[m]["luu_y_ap_dung"] for m in ("LUAT-60-2024", "QD-20-2025", "ND-363-2026"))
    assert any("Điều 5 khoản 4" in x and "91/2025/QH15" in x for x in dl) and "5.4" in SO["LUAT-91-2025"]["dieu_khoan"]
    assert any("1308/QĐ-TTg" in x for x in dm) and any("khoản 15" in x and "viên chức" in x for x in dm)
    assert not any("chưa có mục riêng" in x for x in nd) and any("LUAT-60-2024" in x for x in nd)


# ───────────────────────────── bộ đọc điều khoản ─────────────────────────────
@pytest.mark.parametrize("ma,ten", [
    ("LUAT-60-2024", "Luật Dữ liệu số 60/2024/QH15"), ("LUAT-60-2024", "Luật 60/2024"),
    ("LUAT-116-2025", "Luật An ninh mạng số 116/2025/QH15"), ("LUAT-39-2026", "Luật An ninh dữ liệu số 39/2026/QH16"),
    ("ND-165-2025", "Nghị định 165/2025/NĐ-CP"), ("QD-20-2025", "Quyết định 20/2025/QĐ-TTg"),
])
def test_doc_dieu_khoan_theo_ten_day_du(ma: str, ten: str) -> None:
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN[ma], f"{ten}, Điều 13 khoản 1 điểm b; khoản 2") == ["13.1.b", "13.2"]


def test_dieu_cua_luat_du_lieu_khong_gan_cho_van_ban_dung_truoc() -> None:
    cau = "Nghị định 165/2025, Luật Dữ liệu số 60/2024 Điều 13"
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN["ND-165-2025"], cau) == []
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN["LUAT-60-2024"], cau) == ["13"]
