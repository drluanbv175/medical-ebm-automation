# -*- coding: utf-8 -*-
"""Xoá cây thư mục đề tài giả mà test dựng — gỡ được cả tệp CHỈ-ĐỌC (21/12/2026).

VÌ SAO: bước khoá dữ liệu đặt bản thô `02_raw_readonly/*` chỉ-đọc (`os.chmod` S_IREAD — tools/import_real_dataset.py).
Trên Windows tệp chỉ-đọc KHÔNG xoá được; `shutil.rmtree(..., ignore_errors=True)` của các test bỏ qua lỗi trong im lặng
⇒ CI windows để sót 16 thư mục `exports/PYTEST-*` (đo 21/12/2026, chốt thư mục test sót của conftest bắt được). POSIX
cho xoá tệp chỉ-đọc nên Mac/Linux không thấy. Hàm này gỡ cờ chỉ-đọc rồi xoá lại đúng mục lỗi.
"""
from __future__ import annotations

import os
import shutil
import stat
import sys
from pathlib import Path


def _go_chi_doc_roi_xoa(ham, duong, _loi) -> None:
    """Bộ xử lý lỗi của rmtree: gỡ cờ chỉ-đọc rồi gọi lại đúng hàm xoá; vẫn lỗi ⇒ bỏ qua (chốt thư mục sót bắt sau)."""
    try:
        os.chmod(duong, stat.S_IWRITE | stat.S_IREAD)
        ham(duong)
    except OSError:
        pass


def xoa_cay_ke_ca_chi_doc(d: Path) -> None:
    """`shutil.rmtree` gỡ được tệp chỉ-đọc trên mọi hệ; thư mục không có ⇒ không làm gì."""
    d = Path(d)
    if not d.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(d, onexc=_go_chi_doc_roi_xoa)
    else:  # Python 3.11 (sàn đã khai): chưa có onexc
        shutil.rmtree(d, onerror=_go_chi_doc_roi_xoa)
