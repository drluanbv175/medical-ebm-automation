"""Luật Khám bệnh, chữa bệnh 15/2023/QH15 kèm đủ các luật sửa đổi · Nghị định 363/2026/NĐ-CP (22/12/2026).

Bác sĩ yêu cầu 22/12/2026: mọi thứ bác sĩ ký phải được kiểm chứng ở độ tin cậy cao nhất và mới nhất. Đọc từ bản gốc:
văn bản hợp nhất 26/VBHN-VPQH, Luật 112/2025/QH15, Luật 113/2025/QH15, Nghị định 363/2026/NĐ-CP. Mỗi test khoá một
hành vi:

  · câu dẫn nêu đủ luật sửa đổi: hai luật đã có hiệu lực luôn nêu, Luật 54/2026 chỉ khi đề tài còn hoạt động từ 03/2027;
  · cảnh báo nêu đúng luật còn thiếu; văn bản khác trùng số không tính là đã dẫn;
  · điều bị sửa được nhắc đọc lại kèm đúng luật; «Điều 5» của thông tư, Điều 69 của luật thì không nhắc;
  · bảng luật sửa đổi, sổ quy chuẩn và bảng tham chiếu pháp lý của đề cương khớp nhau;
  · Nghị định 363 gắn G5, G6, có điều khoản ranh giới với Nghị định 330.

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
import lop_quy_chuan as LQ  # noqa: E402
import skill_standards as SK  # noqa: E402

SO = {c["ma"]: c for c in json.loads((BASE / "config" / "lop_quy_chuan.json").read_text(encoding="utf-8"))["chuan"]}
KBCB = "Hồ sơ được khai thác theo khoản 3 Điều 69 Luật Khám bệnh, chữa bệnh số 15/2023/QH15."
MOC = "Kết thúc thu thập 05/2027."
L112, L113, L54 = "112/2025/QH15", "113/2025/QH15", "54/2026/QH16"


def _thieu(vb: str) -> list:
    """Các số hiệu luật nêu ở phần «chưa nêu luật sửa đổi …» của cảnh báo (rỗng khi không có cảnh báo)."""
    ds = [d for d in CC.canh_bao_van_ban_moi(vb) if "chưa nêu luật sửa đổi" in d]
    assert len(ds) <= 1
    return re.findall(r"\d+/\d{4}/QH\d+", ds[0].split(" — nên ghi ")[0]) if ds else []


def _doc_lai(vb: str) -> list:
    return [d for d in CC.canh_bao_van_ban_moi(vb) if "đọc lại nội dung mới" in d]


# ───────────────────────────── câu dẫn ─────────────────────────────
def test_cau_dan_neu_du_luat_sua_doi() -> None:
    dau = "Luật Khám bệnh, chữa bệnh số 15/2023/QH15, được sửa đổi, bổ sung bởi "
    assert CC.CAN_CU_LUAT_KBCB == dau + "Luật số 112/2025/QH15 và Luật số 113/2025/QH15"
    assert CC.CAN_CU_LUAT_KBCB_TU_01_03_2027 == (
        dau + "Luật số 112/2025/QH15, Luật số 113/2025/QH15 và Luật số 54/2026/QH16 (hiệu lực từ 01/03/2027)")


def test_dan_dung_cau_mau_thi_het_canh_bao() -> None:
    assert CC.canh_bao_van_ban_moi(CC.CAN_CU_LUAT_KBCB) == []
    assert CC.canh_bao_van_ban_moi(f"{CC.CAN_CU_LUAT_KBCB_TU_01_03_2027}. {MOC}") == []
    assert _thieu(f"{CC.CAN_CU_LUAT_KBCB}. {MOC}") == [L54]


@pytest.mark.parametrize("vb,thieu", [
    (KBCB, [L112, L113]),
    (f"{KBCB} {MOC}", [L112, L113, L54]),
    (f"{KBCB} Sửa bởi Luật 112/2025.", [L113]),
    (f"{KBCB} Sửa bởi Luật số 113/2025/QH15.", [L112]),
    (f"{KBCB} Nghị định 112/2025/NĐ-CP và Thông tư 113/2025/TT-BYT.", [L112, L113]),
    ("Đề tài không dẫn luật khám chữa bệnh.", []),
])
def test_canh_bao_neu_dung_luat_con_thieu(vb: str, thieu: list) -> None:
    assert _thieu(vb) == thieu


def test_canh_bao_noi_ro_chi_bo_sung_cau_dan() -> None:
    dong = CC.canh_bao_van_ban_moi(f"{KBCB} {MOC}")[0]
    assert CC.CAN_CU_LUAT_KBCB_TU_01_03_2027 in dong and "mốc 05/2027" in dong
    assert "Điều 69 về khai thác hồ sơ bệnh án không đổi" in dong
    assert "mốc" not in CC.canh_bao_van_ban_moi(KBCB)[0]


# ───────────────────────────── điều bị sửa ─────────────────────────────
def test_dan_dieu_5_va_34_thi_nhac_doc_lai_kem_dung_luat() -> None:
    ds = _doc_lai("Theo Điều 5 và Điều 34 Luật Khám bệnh, chữa bệnh.")
    assert len(ds) == 2
    assert ds[0].startswith("Điều 5 ") and "01/03/2026" in ds[0] and "Luật số 112/2025/QH15, Điều 55 khoản 9" in ds[0]
    assert ds[1].startswith("Điều 34 ") and "01/07/2026" in ds[1] and "Luật số 113/2025/QH15, Điều 29 khoản 4" in ds[1]
    # hai điều cùng do MỘT luật sửa, dẫn chung một câu: nhắc đủ cả hai
    cung = _doc_lai(f"Theo Điều 54 và Điều 61 Luật Khám bệnh, chữa bệnh. {MOC}")
    assert [d.split(" Luật ", 1)[0] for d in cung] == ["Điều 54", "Điều 61"]
    assert all("01/03/2027" in d and "Luật số 54/2026/QH16, Điều 3" in d for d in cung)


@pytest.mark.parametrize("vb", [
    "Theo Điều 5 Thông tư 43/2024/TT-BYT, Luật Khám bệnh, chữa bệnh số 15/2023/QH15.",
    "Theo Điều 34 Nghị định 356/2025/NĐ-CP và Luật Khám bệnh, chữa bệnh.",
    "Theo Điều 5 Luật Bảo vệ dữ liệu cá nhân, Luật Khám bệnh, chữa bệnh.",
    "Theo khoản 3 Điều 69 Luật Khám bệnh, chữa bệnh.",
    "Theo Điều 54 Luật Khám bệnh, chữa bệnh.",  # chỉ Luật 54/2026 sửa ⇒ chưa nhắc khi đề tài không có mốc từ 03/2027
])
def test_dieu_khong_bi_sua_thi_khong_nhac(vb: str) -> None:
    assert _doc_lai(vb) == []


def test_dieu_lap_lai_chi_nhac_mot_lan() -> None:
    assert len(_doc_lai("Điều 34 Luật Khám bệnh, chữa bệnh. Nhắc lại Điều 34 Luật số 15/2023/QH15.")) == 1


# ───────────────────────────── bảng ↔ sổ ↔ đề cương ─────────────────────────────
def test_bang_luat_sua_doi_khop_so_va_bang_tham_chieu() -> None:
    muc = [r["phien_ban"] for r in SK.LEGAL_ETHICS_REFS if r["phien_ban"].startswith("15/2023/QH15")]
    assert len(muc) == 1 and len(CC.LUAT_SUA_KBCB) == 3
    for so, (nam, thang), ngay, dieu, can_cu in CC.LUAT_SUA_KBCB:
        ma = "LUAT-" + "-".join(so.split("/")[:2])
        assert ngay in SO[ma]["phien_ban"] and ngay == f"01/{thang:02d}/{nam}", ma
        assert set(LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN[ma], can_cu)) == set(SO[ma]["dieu_khoan"]), ma
        assert so in SO["LUAT-15-2023"]["phien_ban"] and "69" not in dieu
        assert f"{so} (hiệu lực {ngay})" in muc[0]
    assert [x[1] for x in CC.LUAT_SUA_KBCB] == sorted(x[1] for x in CC.LUAT_SUA_KBCB)


def test_muc_luat_15_2023_khop_dung_mot_co_so_cua_g2() -> None:
    ten = [x["standard"] for x in G2.STANDARDS_BASIS]
    for ma in ("LUAT-15-2023", "LUAT-112-2025", "LUAT-113-2025", "LUAT-54-2026"):
        assert len([t for t in ten if re.search(SO[ma]["khop_co_so"], t)]) == 1, ma
        assert SO[ma]["ap_dung_cong"] == ["G2"] and SO[ma]["bac_uu_tien"] == 1
    assert SO["LUAT-15-2023"]["dieu_khoan"] == ["69.3.a", "69.4.b", "69.5"]
    assert "26/VBHN-VPQH" in SO["LUAT-15-2023"]["can_cu_ra_soat"]
    assert not any("chưa đưa vào sổ" in x for x in SO["LUAT-54-2026"]["luu_y_ap_dung"])


# ───────────────────────────── bộ đọc điều khoản ─────────────────────────────
def test_doc_dieu_khoan_luat_15_2023_theo_ten_day_du() -> None:
    rx = LQ.TIEN_TO_VN["LUAT-15-2023"]
    for ten in ("Luật Khám bệnh, chữa bệnh số 15/2023/QH15", "Luật số 15/2023/QH15", "Luật 15/2023"):
        assert LQ.chuoi_dieu_khoan(rx, f"{ten}, Điều 69 khoản 3 điểm a; khoản 4 điểm b; khoản 5") == [
            "69.3.a", "69.4.b", "69.5"], ten


def test_dieu_cua_luat_15_2023_khong_gan_cho_van_ban_dung_truoc() -> None:
    cau = "Thông tư 43/2024, Luật Khám bệnh, chữa bệnh 15/2023 Điều 69"
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN["TT-43-2024-BYT"], cau) == []
    assert LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN["LUAT-15-2023"], cau) == ["69"]


# ───────────────────────────── Nghị định 363/2026 ─────────────────────────────
def test_nd_363_gan_g5_g6_va_neu_ranh_gioi_voi_nd_330() -> None:
    nd = SO["ND-363-2026"]
    assert nd["ap_dung_cong"] == ["G5", "G6"] and "11/11/2026" in nd["phien_ban"]
    dan = {}
    for cong, m in (("G5", G5), ("G6", G6)):
        muc = [x for x in m.STANDARDS_BASIS if x["standard"] == "Nghị định 363/2026/NĐ-CP"]
        assert len(muc) == 1, cong
        dan[cong] = LQ.chuoi_dieu_khoan(LQ.TIEN_TO_VN["ND-363-2026"], muc[0]["scope"])
    assert dan["G5"][0] == "1.2" and dan["G6"] == ["14.1.a", "14.1.c", "14.3.c"]
    assert dan["G5"] + [x for x in nd["dieu_khoan"] if x.startswith("14.")] == [
        x for x in nd["dieu_khoan"] if not x.startswith("14.")] + dan["G6"]
    assert any("Điều 1 khoản 2" in x and "Nghị định 330" in x for x in nd["luu_y_ap_dung"])
    assert any("không đặt nghĩa vụ mới" in x for x in nd["luu_y_ap_dung"])
