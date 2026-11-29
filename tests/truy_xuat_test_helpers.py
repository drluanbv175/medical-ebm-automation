"""Trợ giúp test: điền nội dung CÓ NGUỒN cho bảng truy xuất câu hỏi (G1-T4).

THÊM 29/11/2026 — từ ngày này kiểm máy G1-T4 (`hoi_dong_cong._kiem_noi_dung_truy_xuat`) coi ô nguồn gốc/lý do còn nhãn
«[CẦN…]» là việc CHƯA XONG của hệ. Fixture dựng một bộ pha phát triển công cụ «hợp lệ» phải mô phỏng đúng việc hệ đã
soạn nguồn cho từng ô — không nới khẳng định của test.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

NGUON_MAU = "Câu do đề tài xây dựng (phiếu khảo sát, đề cương nộp Hội đồng)"
LY_DO_MAU = "Đo khía cạnh hài lòng thuộc lĩnh vực của câu (đề cương nộp Hội đồng)"


def dien_nguon_truy_xuat(thu_muc: Path) -> Path:
    """Thay mọi nhãn «[CẦN…]»/ô trống ở cột nguồn gốc và lý do của `bang_truy_xuat_cau_hoi.csv` bằng nội dung mẫu."""
    p = Path(thu_muc) / "bang_truy_xuat_cau_hoi.csv"
    van = p.read_text(encoding="utf-8-sig")
    dong = list(csv.DictReader(io.StringIO(van)))
    cot = list(dong[0].keys()) if dong else []
    for d in dong:
        for ten, mau in (("nguon_goc", NGUON_MAU), ("ly_do_dua_vao", LY_DO_MAU)):
            if ten in d and ("[CẦN" in (d[ten] or "") or not (d[ten] or "").strip()):
                d[ten] = mau
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cot, lineterminator="\n")
    w.writeheader()
    w.writerows(dong)
    p.write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    return p
