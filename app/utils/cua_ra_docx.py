"""Cầu nối CỬA RA WORD CHUNG cho các bộ sinh báo cáo của ứng dụng (06/12/2026).

Mọi tệp .docx của hệ phải đi qua MỘT cửa ra trình bày (`tools/chuan_trinh_bay.py`): phông chuẩn, làm sạch ký tự trang
trí, chuẩn chữ tiếng Việt K11 (ngoặc “…”, ngày dd/mm/yyyy, dấu phẩy thập phân, «so với», khoảng trắng số–đơn vị).
`app/` là gói Python còn `tools/` thì không, nên mô-đun này nạp `chuan_trinh_bay` theo đường dẫn tương đối của repo.
Gọi `chuan_hoa_docx(doc)` NGAY TRƯỚC `doc.save(...)`.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_TOOLS = Path(__file__).resolve().parents[2] / "tools"


def _ctb():
    if str(_TOOLS) not in sys.path:
        sys.path.insert(0, str(_TOOLS))
    import chuan_trinh_bay  # noqa: PLC0415

    return chuan_trinh_bay


def chuan_hoa_docx(doc: Any) -> Any:
    """Áp cửa ra Word chung lên tài liệu dựng từ trắng (phông chuẩn + chuẩn chữ). Trả lại chính `doc`."""
    return _ctb().ap_dinh_dang_tai_lieu(doc)
