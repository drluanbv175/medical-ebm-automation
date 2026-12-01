"""Chuỗi cổng đọc sổ kiểm nội dung trích dẫn mà KHÔNG kéo thư viện API — tools/cap_trich_dan.py (01/12/2026).

Ca thật: đợt 2b của ma trận 8 nguyên tắc thêm phép đo TN-KQ-10 (đọc sổ `SO_KIEM_NOI_DUNG_TRICH_DAN_<mã>.json`) bằng
cách nạp `kiem_noi_dung_trich_dan` ⇒ cây import của chuỗi cổng kéo theo `api_claude_nc` ⇒ `anthropic` (không có trong
requirements). Pytest trọn bộ đỏ đúng một ca: `test_moi_truong_venv` «['anthropic']». Gốc: phần thuần (tách cặp, đọc
sổ) nằm chung tệp với phần gọi API. Vá: chuyển nguyên văn phần thuần sang `cap_trich_dan`, tệp cũ nhập lại tên cũ.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import cap_trich_dan as CT  # noqa: E402
import kiem_noi_dung_trich_dan as KND  # noqa: E402
import moi_truong_venv as MV  # noqa: E402

TEN_THUAN = ("_DAU", "_TLTK", "_SO_LIEU", "_SO_MUC_TRUOC", "_MUC_TIN_CAY_TRUOC", "_MUC_TIN_CAY_SAU",
             "_DIEN_TICH_DA_CHUAN_SAU", "_NGUONG_P_TRUOC", "NGUONG_P_QUY_UOC", "TaiLieu", "Cau", "_bo_dinh_dang",
             "mo_rong_dau", "tach_tltk", "_tach_cau", "tach_cau_khang_dinh", "so_lieu", "phan_cua_tai_lieu",
             "SCHEMA_SO", "PHAN_QUYET", "TEP_SO", "bam_don_vi", "cap_kiem", "doc_so", "trang_thai_so")


def _module_noi_bo_nap(tep: Path) -> set:
    """Tên module (đầu tiên) mà tệp nhập — mọi lệnh import trong cây cú pháp, kể cả import muộn trong hàm."""
    ra = set()
    for nut in ast.walk(ast.parse(tep.read_text(encoding="utf-8"))):
        if isinstance(nut, ast.Import):
            ra |= {a.name.split(".")[0] for a in nut.names}
        elif isinstance(nut, ast.ImportFrom) and nut.level == 0 and nut.module:
            ra.add(nut.module.split(".")[0])
    return ra


def test_phan_thuan_khong_keo_thu_vien_api():
    # đo bằng CHÍNH hàm cây import của bộ bảo đảm môi trường (bắc cầu, kể cả import muộn)
    assert "anthropic" not in MV.thu_vien_cua_script(TOOLS / "cap_trich_dan.py")
    assert "api_claude_nc" not in _module_noi_bo_nap(TOOLS / "cap_trich_dan.py")


def test_ma_tran_doc_so_qua_phan_thuan_tren_dong_thi_hanh():
    # khớp DÒNG THI HÀNH (lệnh import trong cây cú pháp), không khớp chuỗi cả tệp — bình luận cùng chữ không tính
    nap = _module_noi_bo_nap(TOOLS / "tam_nguyen_tac_de_cuong.py")
    assert "cap_trich_dan" in nap
    assert "kiem_noi_dung_trich_dan" not in nap
    assert "anthropic" not in MV.thu_vien_cua_script(TOOLS / "tam_nguyen_tac_de_cuong.py")


def test_ten_cu_cua_kiem_noi_dung_la_dung_doi_tuong_cua_phan_thuan():
    # một nguồn sự thật: KND.<tên> phải là CHÍNH đối tượng của cap_trich_dan, không phải bản chép
    for ten in TEN_THUAN:
        assert getattr(KND, ten) is getattr(CT, ten), ten
    # và phần thuần không còn định nghĩa lại trong tệp cũ
    cay = ast.parse((TOOLS / "kiem_noi_dung_trich_dan.py").read_text(encoding="utf-8"))
    dinh_nghia = {n.name for n in cay.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    dinh_nghia |= {t.id for n in cay.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert not (dinh_nghia & set(TEN_THUAN)), sorted(dinh_nghia & set(TEN_THUAN))


def test_trang_thai_so_van_dung_tren_ban_hien_hanh(tmp_path):
    van = ("# Đề cương\n\nTỷ lệ hài lòng là 72,5% [1].\n\n## TÀI LIỆU THAM KHẢO\n"
           "1. Tác giả A. Bài báo. PMID: 12345678.\n")
    tep = tmp_path / "DE_CUONG_NOP_HOI_DONG_X.md"
    tep.write_text(van, encoding="utf-8", newline="\n")
    cap = CT.cap_kiem(van)
    assert len(cap) == 1 and cap[0]["so_lieu"] == ["72.5"] and cap[0]["pmid"] == "12345678"
    t = CT.trang_thai_so(tmp_path, "X", tep)
    assert (t["tong"], t["da_phan"], t["chua_doc"]) == (1, 0, 1)
