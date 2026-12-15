"""Chốt 15/12/2026 — `danh_muc_trich_dan.dinh_danh` nhận MỌI PMID của một danh sách đồng trích dẫn.

Sự cố đo trên dữ liệu thật: văn bản luận cứ G0 viết «PMID 10948789, 31013464, 28558740 chuyển …» (C1a) và
«PMID 38958872, 37712156 → gián tiếp» (BTM); bộ tách cũ `\\bPMID\\s*(\\d+)` chỉ lấy số ĐẦU ⇒ 31013464, 28558740,
37712156 lọt khỏi kiểm toàn văn + rút bài của chuẩn khoá (`chuan_khoa trich-dan` báo 🟢 cho BTM G0 dù 37712156 chưa
có biên nhận nào). Bản vá: mọi số 6–9 chữ số nối bằng «,» «;» «/» «&» «và» «and» sau nhãn «PMID»/«PMIDs».
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import danh_muc_trich_dan as DMT  # noqa: E402


def _pm(text: str) -> set:
    return {k for k in DMT.dinh_danh(text) if k.startswith("pmid:")}


def test_danh_sach_phay_lay_du_ba_so_cau_c1a_that():
    van = ("Bổ sung 2026-12-15 (CAPA-20261214-02, phân xử lượt kiểm máy API): PMID 10948789, 31013464, 28558740 "
           "chuyển từ danh sách lạc đề sang nguồn bổ sung gián tiếp.")
    assert _pm(van) == {"pmid:10948789", "pmid:31013464", "pmid:28558740"}


def test_hai_so_truoc_mui_ten_cau_btm_that():
    assert _pm("PMID 41358893, 42541306 → không; PMID 38958872, 37712156 → gián tiếp") == {
        "pmid:41358893", "pmid:42541306", "pmid:38958872", "pmid:37712156"}


def test_nhan_so_nhieu_va_cac_noi():
    assert _pm("PMIDs 1234567, 2345678") == {"pmid:1234567", "pmid:2345678"}
    assert _pm("PMID 38922613 và 33722396") == {"pmid:38922613", "pmid:33722396"}
    assert _pm("PMID 38922613 and 33722396") == {"pmid:38922613", "pmid:33722396"}
    assert _pm("PMID: 38922613; PMID: 33722396") == {"pmid:38922613", "pmid:33722396"}
    assert _pm("PMID 38922613/33722396 & 40667713") == {"pmid:38922613", "pmid:33722396", "pmid:40667713"}


def test_phay_khong_cach_van_la_hai_so():
    assert _pm("(PMID 38922613,33722396)") == {"pmid:38922613", "pmid:33722396"}


def test_khong_nuot_so_khong_phai_pmid_sau_danh_sach():
    assert _pm("(34,3%, PMID 41916900). Bổ sung 2026-12-14") == {"pmid:41916900"}
    assert _pm("PMID 41916900, 2026") == {"pmid:41916900"}
    assert _pm("PMID 41916900, 34,3% người bệnh") == {"pmid:41916900"}
    assert _pm("PMID 41916900, 1.234 người") == {"pmid:41916900"}


def test_khong_nhan_so_thap_phan_hay_qua_dai():
    assert _pm("PMID 12345678,5") == set()
    assert _pm("PMID 1234567.890") == set()
    assert _pm("PMID 1234567890") == set()
    assert _pm("PMID 12345") == set()


def test_pmid_cua_van_ban_giu_thu_tu_va_du_danh_sach():
    assert DMT.pmid_cua_van_ban("PMID 30000001, 30000002; xem thêm PMID 30000003", "PMID 30000002") == [
        "30000001", "30000002", "30000003"]


def test_dinh_danh_luan_cu_g0_gom_moi_so_dong_trich_dan(tmp_path):
    """Đường thật của chuẩn khoá: `kiem_rut_bai_trich_dan.dinh_danh_luan_cu` đọc trường `tong_hop` của G0."""
    import kiem_rut_bai_trich_dan as KRB

    study = "de-tai-thu"
    od = tmp_path / study
    od.mkdir()
    (od / "study_meta.json").write_text(json.dumps({"gate_params": {}}), encoding="utf-8", newline="\n")
    (od / f"G0_TONG_HOP_BANG_CHUNG_{study}.json").write_text(json.dumps(
        {"tong_hop": "Nguồn gián tiếp PMID 10948789, 31013464 và 28558740."}, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    g0 = {k for g, k in KRB.dinh_danh_luan_cu(od, study) if g == "G0"}
    assert g0 == {"pmid:10948789", "pmid:31013464", "pmid:28558740"}
