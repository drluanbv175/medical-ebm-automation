"""G5-AUTO-14 — sai số nhập liệu ĐƯỢC ĐO so với ngưỡng khai trước (NTC-G5-6, bác sĩ duyệt nguyên văn 30/11/2026).

«Nhập kép (hoặc kiểm mẫu) có tỷ lệ sai lệch giữa hai lượt nhập và ngưỡng chấp nhận định trước; vượt ngưỡng ⇒ nhập
lại.» Căn cứ: ICH E6(R3) 2025 (kiểm soát chất lượng dữ liệu). Chưa có số đo ⇒ REVIEW «chưa đo được», không bao giờ PASS.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tools"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g5_quality_gate as G5Q  # noqa: E402

NGUONG = {"ty_le_toi_da": 0.01, "khai_luc": "2026-01-15T08:00:00+07:00"}


def _meta(nguong=NGUONG) -> dict:
    return {"gate_params": {"G5": {} if nguong is None else {"nguong_sai_nhap_lieu": nguong}}}


def _tom_tat(out_dir: Path, ten: str, so_o: int, so_lech: int, trang_thai: str = "CO_LECH") -> None:
    d = out_dir / "nhap_lieu"
    d.mkdir(parents=True, exist_ok=True)
    (d / ten).write_text(json.dumps({"kind": "nhap_kep_tom_tat", "so_o_so_sanh": so_o, "so_o_lech": so_lech,
                                     "trang_thai": trang_thai}, ensure_ascii=False), encoding="utf-8", newline="\n")


def _tc(out_dir: Path, meta=None, sdv=None, khoa=False) -> dict:
    return G5Q.tieu_chi_sai_nhap_lieu(out_dir, _meta() if meta is None else meta, sdv or {}, khoa)


# ── ngưỡng khai trước ───────────────────────────────────────────────────────

def test_nguong_hop_le_va_cac_ca_loi():
    assert G5Q.nguong_sai_nhap_lieu(_meta())["ty_le"] == 0.01
    assert "chưa khai" in G5Q.nguong_sai_nhap_lieu(_meta(None))["loi"]
    assert "không phải số" in G5Q.nguong_sai_nhap_lieu(_meta({"ty_le_toi_da": "ít", "khai_luc": "2026-01-01"}))["loi"]
    assert "ngoài khoảng" in G5Q.nguong_sai_nhap_lieu(_meta({"ty_le_toi_da": 0.2, "khai_luc": "2026-01-01"}))["loi"]
    assert "ngoài khoảng" in G5Q.nguong_sai_nhap_lieu(_meta({"ty_le_toi_da": 0, "khai_luc": "2026-01-01"}))["loi"]
    assert "khai_luc" in G5Q.nguong_sai_nhap_lieu(_meta({"ty_le_toi_da": 0.01, "khai_luc": "hôm qua"}))["loi"]


# ── số đo ───────────────────────────────────────────────────────────────────

def test_chua_co_so_do_la_review_khong_bao_gio_pass(tmp_path):
    c = _tc(tmp_path)
    assert c["status"] == "REVIEW" and c["evidence"].startswith("chưa đo được")
    c = _tc(tmp_path, meta=_meta(None), khoa=True)
    assert c["status"] == "REVIEW" and "ĐÃ khoá mà sai số chưa được đo" in c["evidence"]
    assert "chưa khai" in c["evidence"]


def test_nhap_kep_trong_nguong_la_pass(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 5)
    c = _tc(tmp_path)
    assert c["status"] == "PASS" and "5/1000 ô = 0.5000%" in c["evidence"] and "ngưỡng 1.0000%" in c["evidence"]


def test_duoi_nguong_ma_con_o_lech_thi_noi_ro(tmp_path):
    """30/12/2026: còn ô lệch thì cổng phải nói; so lại hai bản đã sửa ra 0 thì không được che mất sai số thật."""
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 4)
    c = _tc(tmp_path)
    assert c["status"] == "PASS" and "4 ô lệch phải sửa theo phiếu gốc" in c["evidence"]
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260302-090000.json", 1000, 0, "TRUNG_KHOP")
    c = _tc(tmp_path)
    assert c["status"] == "PASS" and "lần so trước đó lệch 0.4000%" in c["evidence"] and "phải sửa" not in c["evidence"]


def test_nhap_kep_vuot_nguong_la_block_va_doi_nhap_lai(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 25)
    c = _tc(tmp_path)
    assert c["status"] == "BLOCK" and "VƯỢT ngưỡng" in c["evidence"] and "nhập lại" in c["evidence"]


def test_lay_tom_tat_moi_nhat_theo_moc_trong_ten(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 40)
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_cuc_bo_20260310-090000.json", 1000, 2, "DA_GIAI_QUYET_HET")
    do = G5Q.so_do_sai_nhap_lieu(tmp_path, {})
    assert do["so_sai"] == 2 and do["so_lan"] == 2 and "cuc_bo_20260310" in do["nguon"]
    assert _tc(tmp_path)["status"] == "PASS"


def test_nguong_khai_sau_so_do_dau_tien_la_block(tmp_path):
    """Ngưỡng phải ĐỊNH TRƯỚC — khai sau khi đã thấy số đo đầu tiên thì không còn là ngưỡng định trước."""
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260101-090000.json", 1000, 3)
    c = _tc(tmp_path)
    assert c["status"] == "BLOCK" and "khai SAU" in c["evidence"]


def test_co_so_do_ma_chua_khai_nguong_la_block(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 0, "TRUNG_KHOP")
    c = _tc(tmp_path, meta=_meta(None))
    assert c["status"] == "BLOCK" and "chưa khai" in c["evidence"]


def test_con_lech_chua_giai_quyet_la_block(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_cuc_bo_20260301-090000.json", 1000, 3, "CON_LECH_CHUA_GIAI_QUYET")
    c = _tc(tmp_path)
    assert c["status"] == "BLOCK" and "chưa giải quyết" in c["evidence"]


def test_tep_khong_dung_khuon_bi_bo_qua(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat.json", 1000, 3)  # bản trong thư mục so sánh, không mốc
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000_cu.json", 1000, 3)
    (tmp_path / "nhap_lieu" / "NHAP_KEP_tom_tat_20260302-090000.json").write_text(
        json.dumps({"kind": "khac", "so_o_so_sanh": 10, "so_o_lech": 0}), encoding="utf-8", newline="\n")
    assert G5Q.so_do_sai_nhap_lieu(tmp_path, {}) is None


def test_kiem_mau_khai_so_do(tmp_path):
    sdv = {"so_o_kiem": 400, "so_o_sai": 2, "kiem_luc": "2026-03-01"}
    c = _tc(tmp_path, sdv=sdv)
    assert c["status"] == "PASS" and "kiểm mẫu" in c["evidence"]
    assert _tc(tmp_path, sdv=dict(sdv, so_o_sai=8))["status"] == "BLOCK"
    assert "không có mốc thời gian" in _tc(tmp_path, sdv={"so_o_kiem": 400, "so_o_sai": 2})["evidence"]
    for xau in ({"so_o_kiem": 0, "so_o_sai": 0}, {"so_o_kiem": 10, "so_o_sai": 11}, {"so_o_kiem": "nhiều"}):
        assert G5Q.so_do_sai_nhap_lieu(tmp_path, xau) is None


def test_nhap_kep_uu_tien_hon_kiem_mau(tmp_path):
    _tom_tat(tmp_path, "NHAP_KEP_tom_tat_20260301-090000.json", 1000, 30)
    c = _tc(tmp_path, sdv={"so_o_kiem": 400, "so_o_sai": 0, "kiem_luc": "2026-03-01"})
    assert c["status"] == "BLOCK" and "nhập kép" in c["evidence"]


def test_khong_ap_dung_kem_ly_do_la_pass_co_ghi(tmp_path):
    ly_do = "Người tham gia tự nhập trực tiếp trên REDCap e-CRF — không có bước chép từ phiếu giấy"
    c = _tc(tmp_path, sdv={"not_applicable_reason": ly_do})
    assert c["status"] == "PASS" and c["evidence"].startswith("không áp dụng — Người tham gia tự nhập")
    assert _tc(tmp_path, sdv={"not_applicable_reason": "ok"})["status"] == "REVIEW"


def test_g5_auto_14_vao_bo_cham_va_phan_cong(tmp_path):
    """Nối dây đo bằng HÀNH VI (không khớp chuỗi mã nguồn — bình luận cùng chuỗi sẽ làm xanh giả): bộ công cụ G5 của
    fixture có số kiểm mẫu + ngưỡng khai trước ⇒ evaluate_study phải chấm G5-AUTO-14 PASS từ chính số kiểm mẫu đó."""
    import hoi_dong_cong as HD
    import tam_nguyen_tac_de_cuong as TNT

    from tests.g5_test_helpers import write_g5_toolkit

    out_dir = tmp_path / "exports" / "G5-NOI-DAY"
    write_g5_toolkit("G5-NOI-DAY", out_dir)
    bao_cao = G5Q.evaluate_study("G5-NOI-DAY", out_dir, repo_root=tmp_path, write=False)
    c = [x for x in bao_cao["automatic_criteria"] if x["id"] == "G5-AUTO-14"]
    assert len(c) == 1 and c[0]["status"] == "PASS" and "kiểm mẫu" in c[0]["evidence"], c
    assert HD.PHAN_CONG["G5"].get("G5-AUTO-14") == "DATA_MANAGER@G5-T1"
    phan, nt, _ = TNT.ANH_XA_CONG["G5-AUTO-14"]
    assert phan in TNT.PHAN and nt in TNT.NT


def test_tom_tat_thieu_so_o_lech_la_block(tmp_path):
    """Tóm tắt có số ô so sánh mà không có số ô lệch ⇒ không tính được tỷ lệ sai ⇒ CHẶN (không coi là 0 sai)."""
    d = tmp_path / "nhap_lieu"
    d.mkdir()
    (d / "NHAP_KEP_tom_tat_20260301-090000.json").write_text(
        json.dumps({"kind": "nhap_kep_tom_tat", "so_o_so_sanh": 1000, "trang_thai": "TRUNG_KHOP"}),
        encoding="utf-8", newline="\n")
    c = _tc(tmp_path)
    assert c["status"] == "BLOCK" and "không có số ô lệch" in c["evidence"]
