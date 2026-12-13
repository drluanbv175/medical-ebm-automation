# -*- coding: utf-8 -*-
"""Kiểm công cụ QUẢN TRỊ DỮ LIỆU (tools/quan_tri_du_lieu.py — 01/12/2026).

Khoá: D4 băm LẠI bộ dữ liệu đã khoá (không tin số chép), D5 phả hệ G6 ↔ bản khoá, D6 sàng PII chỉ in mẫu đã che và
không bao giờ báo sạch khi còn tệp chưa quét; khâu chưa tới là CHUA_TOI (không xanh giả, không đỏ giả); tổng hợp
CHUA_DAT > CHUA_DO_DU > CAN_XEM > DAT.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import quan_tri_du_lieu as D  # noqa: E402


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _khoa(tmp_path: Path, du_lieu: bytes = b"id,x\n1,2\n", sha=None, ten_ke=D.TEP_KE_KHOA):
    (tmp_path / "05_clean_locked").mkdir(exist_ok=True)
    (tmp_path / "05_clean_locked" / "df.csv").write_bytes(du_lieu)
    ke = {"status": "LOCKED", "locked_dataset_path": "05_clean_locked/df.csv", "sha256": sha or _sha(du_lieu)}
    (tmp_path / ten_ke).write_text(json.dumps(ke), encoding="utf-8", newline="\n")
    return ke


# ---------------------------------------------------------------- D4 toàn vẹn sau khoá
def test_d4_chua_co_tep_ke_la_chua_toi(tmp_path):
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.CHUA_TOI


def test_d4_khop_bam_la_dat(tmp_path):
    _khoa(tmp_path)
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.DAT


def test_d4_du_lieu_bi_sua_sau_khoa_la_chua_dat(tmp_path):
    _khoa(tmp_path)
    (tmp_path / "05_clean_locked" / "df.csv").write_bytes(b"id,x\n1,3\n")
    m = D.d4_toan_ven_sau_khoa(tmp_path, {})
    assert m["trang_thai"] == D.CHUA_DAT and "BĂM LỆCH" in m["chi_tiet"][0]


def test_d4_tep_khoa_mat_hoac_tep_ke_hong_hoac_thieu_truong(tmp_path):
    _khoa(tmp_path)
    (tmp_path / "05_clean_locked" / "df.csv").unlink()
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.CHUA_DAT
    (tmp_path / D.TEP_KE_KHOA).write_text("{hỏng", encoding="utf-8", newline="\n")
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.CHUA_DAT
    (tmp_path / D.TEP_KE_KHOA).write_text(json.dumps({"status": "DRAFT"}), encoding="utf-8", newline="\n")
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.CHUA_DAT


def test_d4_ban_chep_trong_study_meta_lech_la_chua_dat(tmp_path):
    _khoa(tmp_path)
    m = D.d4_toan_ven_sau_khoa(tmp_path, {"real_data_lock": {"sha256": "0" * 64}})
    assert m["trang_thai"] == D.CHUA_DAT and "study_meta" in m["chi_tiet"][0]


def test_d4_theo_duong_tep_ke_khai_trong_study_meta(tmp_path):
    (tmp_path / "khoa").mkdir()
    _khoa(tmp_path, ten_ke="khoa/ke.json")
    assert D.d4_toan_ven_sau_khoa(tmp_path, {})["trang_thai"] == D.CHUA_TOI
    assert D.d4_toan_ven_sau_khoa(tmp_path, {"real_data_lock": {"manifest": "khoa/ke.json"}})["trang_thai"] == D.DAT


def test_d4_loi_doc_tep_la_chua_do(tmp_path):
    _khoa(tmp_path)

    def hong(p):
        raise OSError("ổ đĩa")
    assert D.d4_toan_ven_sau_khoa(tmp_path, {}, bam=hong)["trang_thai"] == D.CHUA_DO


# ---------------------------------------------------------------- D5 phả hệ
def _g6(tmp_path, sha):
    (tmp_path / D.TEP_G6).write_text(json.dumps({"data_lock": {"sha256": sha}}), encoding="utf-8", newline="\n")


def test_d5_chua_co_g6_la_chua_toi(tmp_path):
    assert D.d5_pha_he(tmp_path, {})["trang_thai"] == D.CHUA_TOI


def test_d5_khop_va_lech(tmp_path):
    ke = _khoa(tmp_path)
    _g6(tmp_path, ke["sha256"])
    assert D.d5_pha_he(tmp_path, {})["trang_thai"] == D.DAT
    _g6(tmp_path, "f" * 64)
    assert D.d5_pha_he(tmp_path, {})["trang_thai"] == D.CHUA_DAT


def test_d5_g6_khong_co_ban_khoa_hoac_khong_ghi_bam_la_chua_dat(tmp_path):
    _g6(tmp_path, "a" * 64)
    assert D.d5_pha_he(tmp_path, {})["trang_thai"] == D.CHUA_DAT
    _khoa(tmp_path)
    (tmp_path / D.TEP_G6).write_text(json.dumps({"data_lock": {}}), encoding="utf-8", newline="\n")
    assert D.d5_pha_he(tmp_path, {})["trang_thai"] == D.CHUA_DAT


# ---------------------------------------------------------------- D6 sàng PII
def test_d6_phat_hien_la_can_xem_chi_in_mau_da_che(tmp_path):
    (tmp_path / "a.md").write_text("có dấu", encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path, quet=lambda v: ["cccd: 0***9"] if "dấu" in v else [])
    assert m["trang_thai"] == D.CAN_XEM and "cccd: 0***9" in m["chi_tiet"][0]


def test_d6_khong_phat_hien_la_dat_co_luu_y(tmp_path):
    (tmp_path / "a.md").write_text("sạch", encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path, quet=lambda v: [])
    assert m["trang_thai"] == D.DAT and "KHÔNG phải bằng chứng sạch tuyệt đối" in m["chi_tiet"][0]


def test_d6_khong_quet_thu_muc_du_lieu_va_rag(tmp_path):
    for d in ("05_clean_locked", ".rag"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "x.csv").write_text("dấu", encoding="utf-8", newline="\n")
    (tmp_path / "a.md").write_text("sạch", encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path, quet=lambda v: ["x"] if "dấu" in v else [])
    assert m["trang_thai"] == D.DAT and "đã quét 1 tệp" in m["chi_tiet"][-1]


def test_d6_khong_quet_ban_sao_tai_lieu_tham_khao_da_cong_bo(tmp_path):
    """13/12/2026: OCR bảng cỡ mẫu trong sách WHO (toan_van_tltk/TLTK-34.pdf.ocr.json của C1a) từng bị báo «số căn
    cước». Bản sao tài liệu đã công bố không phải hồ sơ người tham gia ⇒ không quét — nhưng hồ sơ đề tài cạnh đó
    VẪN quét."""
    for d in ("toan_van_tltk", "toan_van_trong_nuoc"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "TLTK-1.pdf.ocr.json").write_text('{"trang": ["dấu"]}', encoding="utf-8", newline="\n")
    (tmp_path / "a.md").write_text("sạch", encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path, quet=lambda v: ["x"] if "dấu" in v else [])
    assert m["trang_thai"] == D.DAT and "đã quét 1 tệp" in m["chi_tiet"][-1]
    assert "toan_van_tltk" in m["chi_tiet"][-1] and "toan_van_trong_nuoc" in m["chi_tiet"][-1]


def test_d6_ho_so_de_tai_ngoai_thu_muc_tai_lieu_van_bi_quet(tmp_path):
    """Chỉ bỏ ĐÚNG thư mục tài liệu tham khảo — tệp hồ sơ khác của đề tài có mẫu PII vẫn CAN_XEM."""
    (tmp_path / "toan_van_tltk").mkdir()
    (tmp_path / "toan_van_tltk" / "TLTK-1.pdf.ocr.json").write_text("sạch", encoding="utf-8", newline="\n")
    (tmp_path / "qms").mkdir()
    (tmp_path / "qms" / "ghi_chu.md").write_text("dấu", encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path, quet=lambda v: ["x"] if "dấu" in v else [])
    assert m["trang_thai"] == D.CAN_XEM and any("qms/ghi_chu.md" in c.replace("\\", "/") for c in m["chi_tiet"])


def test_d6_tep_qua_lon_khong_bao_sach(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "TOI_DA_BYTE", 10)
    (tmp_path / "a.md").write_text("sạch", encoding="utf-8", newline="\n")
    (tmp_path / "lon.json").write_text("x" * 100, encoding="utf-8", newline="\n")
    assert D.d6_sang_pii(tmp_path, quet=lambda v: [])["trang_thai"] == D.CHUA_DO


def test_d6_vuot_tran_so_tep_khong_bao_sach(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "TOI_DA_TEP", 1)
    (tmp_path / "a.md").write_text("sạch", encoding="utf-8", newline="\n")
    (tmp_path / "b.md").write_text("sạch", encoding="utf-8", newline="\n")
    assert D.d6_sang_pii(tmp_path, quet=lambda v: [])["trang_thai"] == D.CHUA_DO


def test_d6_khong_co_tep_nao_la_chua_do(tmp_path):
    assert D.d6_sang_pii(tmp_path, quet=lambda v: [])["trang_thai"] == D.CHUA_DO


def test_d6_bo_quet_that_bat_so_can_cuoc(tmp_path):
    # Số căn cước GIẢ dựng lúc chạy — không để chuỗi giống PII nằm trong mã nguồn (chốt bí mật/PII cảnh báo).
    so_gia = "0012" + "0300" + "4567"
    (tmp_path / "a.md").write_text(
        "Họ tên bệnh nhân: <tên giả>, số CCCD " + so_gia, encoding="utf-8", newline="\n")
    m = D.d6_sang_pii(tmp_path)
    assert m["trang_thai"] == D.CAN_XEM
    assert so_gia not in " ".join(m["chi_tiet"])  # chỉ mẫu ĐÃ CHE


# ---------------------------------------------------------------- D1–D3 (bộ đo cũ, ánh xạ trạng thái)
@pytest.mark.parametrize("tt,ky_vong", [("xanh", D.DAT), ("do", D.CHUA_DAT), ("chua_do", D.CHUA_DO),
                                        ("khong_ap_dung", D.CHUA_TOI)])
def test_d1_anh_xa_trang_thai(tmp_path, monkeypatch, tt, ky_vong):
    import tam_nguyen_tac_de_cuong as TN
    monkeypatch.setattr(TN, "tn_ton_03", lambda ctx: TN._kq("TN-TON-03", "t", "p", "n", tt, "lý do", ["ct"]))
    assert D.d1_khai_bao(tmp_path, "ST")["trang_thai"] == ky_vong


@pytest.mark.parametrize("kq,ky_vong", [
    ({"trang_thai": "CHUA_DAT", "loi": [{"ma": "QT-02", "noi_dung": "thiếu"}], "canh_bao": [], "mau_thuan": []},
     D.CHUA_DAT),
    ({"trang_thai": "DAT", "loi": [], "canh_bao": [], "mau_thuan": [{"ma": "QT-07", "noi_dung": "5 vs 10 năm"}]},
     D.CHUA_DAT),
    ({"trang_thai": "DAT", "loi": [], "canh_bao": [{"ma": "QT-05", "noi_dung": "chờ PI"}], "mau_thuan": []},
     D.CAN_XEM),
    ({"trang_thai": "KHONG_CO", "loi": [], "canh_bao": [], "mau_thuan": [], "tom_tat": "chưa có"}, D.CHUA_DO),
    ({"trang_thai": "DAT", "loi": [], "canh_bao": [], "mau_thuan": [], "tom_tat": "9 quyết định"}, D.DAT),
])
def test_d2_anh_xa(tmp_path, monkeypatch, kq, ky_vong):
    import quy_trinh_du_lieu as QT
    monkeypatch.setattr(QT, "kiem", lambda out, st: kq)
    assert D.d2_quy_trinh(tmp_path, "ST")["trang_thai"] == ky_vong


def test_d3_chua_co_g5_la_chua_toi(tmp_path):
    assert D.d3_cong_g5(tmp_path, "ST")["trang_thai"] == D.CHUA_TOI


@pytest.mark.parametrize("hang,ky_vong", [
    ([{"id": "G5-AUTO-01", "status": "PASS"}, {"id": "G5-AUTO-02", "status": "BLOCK"}], D.CHUA_DAT),
    ([{"id": "G5-AUTO-01", "status": "PASS"}, {"id": "G5-AUTO-04", "status": "REVIEW"}], D.CAN_XEM),
    ([{"id": "G5-AUTO-01", "status": "PASS"}], D.DAT),
    ([], D.CHUA_DO),
])
def test_d3_anh_xa(tmp_path, monkeypatch, hang, ky_vong):
    import hoi_dong_cong as HD
    (tmp_path / "G5_checkpoint.json").write_text("{}", encoding="utf-8", newline="\n")
    monkeypatch.setattr(HD, "cham_song", lambda st, g, out: {"status": "READY", "_bao_cao": None})
    monkeypatch.setattr(HD, "hang_tieu_chi", lambda bao: hang)
    assert D.d3_cong_g5(tmp_path, "ST")["trang_thai"] == ky_vong


# ---------------------------------------------------------------- tổng hợp + CLI
def _m(tt):
    return {"ma": "D", "ten": "t", "trang_thai": tt, "chi_tiet": []}


def test_tong_hop_uu_tien():
    assert D.tong_hop([_m(D.DAT), _m(D.CHUA_DO), _m(D.CHUA_DAT)]) == "CHUA_DAT"
    assert D.tong_hop([_m(D.DAT), _m(D.CAN_XEM), _m(D.CHUA_DO)]) == "CHUA_DO_DU"
    assert D.tong_hop([_m(D.DAT), _m(D.CAN_XEM), _m(D.CHUA_TOI)]) == "CAN_XEM"
    assert D.tong_hop([_m(D.DAT), _m(D.CHUA_TOI)]) == "DAT"
    assert D.ma_thoat({"ket_luan": "CHUA_DAT"}) == 1 and D.ma_thoat({"ket_luan": "CHUA_DO_DU"}) == 2
    assert D.ma_thoat({"ket_luan": "CAN_XEM"}) == 0


def test_cli_tham_so_sai_tra_3():
    assert D.main(["--study", "../x"]) == 3


def test_cong_cu_chi_doc():
    src = (ROOT / "tools" / "quan_tri_du_lieu.py").read_text(encoding="utf-8")
    van = "\n".join(d for d in src.splitlines() if not d.strip().startswith("#"))
    for cam in ("write_text(", "write_bytes(", "open(\"w", "open('w", "\"wb\"", "subprocess", "os.replace(",
                "unlink(", "rmtree("):
        assert cam not in van, cam
