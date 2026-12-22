"""Cấu hình logging tập trung – ghi ra console và một tệp app.log xoay vòng.

NƠI ĐẶT TỆP (23/12/2026): repo nằm trong thư mục đồng bộ (OneDrive) ⇒ tệp nhật ký ra NGOÀI, ở
`~/.ebm-logs/medical-ebm-automation/`; nơi khác giữ `data/archive/`; biến môi trường `EBM_LOG_DIR` thắng cả hai.
Vì sao: hai máy cùng ghi một app.log trong OneDrive đẻ hàng chục bản sao xung đột (đo 23/12: ~100 MB ở data/archive), và
khi OneDrive bận thì mỗi dòng nhật ký in một vết lỗi dài «Logging error … [Errno 60] Operation timed out» — lượt khoá G1
của BTM sáng 23/12 bị vùi trong các vết đó dù khoá thành công."""
from __future__ import annotations

import logging
import os
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from app.config import settings

_CONFIGURED = False
_THU_MUC_DONG_BO = ("onedrive", "cloudstorage", "dropbox", "icloud")


def thu_muc_nhat_ky() -> Path:
    """Thư mục chứa app.log: `EBM_LOG_DIR` › ngoài thư mục đồng bộ khi repo nằm trong đó › `data/archive/`."""
    khai = os.environ.get("EBM_LOG_DIR", "").strip()
    if khai:
        return Path(khai).expanduser()
    mac_dinh = Path(settings.archive_dir)
    phan = [p.lower() for p in mac_dinh.resolve().parts]
    if any(p.startswith(ten) for p in phan for ten in _THU_MUC_DONG_BO):
        return Path.home() / ".ebm-logs" / "medical-ebm-automation"
    return mac_dinh


class TepNhatKy(RotatingFileHandler):
    """Ghi hỏng (đĩa mạng treo, tệp bị khoá) ⇒ báo MỘT dòng rồi thôi ghi tệp; console vẫn đủ. Bản gốc của thư viện in cả
    vết lỗi cho TỪNG dòng nhật ký, vùi mất kết quả người dùng cần đọc."""

    da_hong = False

    def emit(self, record: logging.LogRecord) -> None:
        if not self.da_hong:
            super().emit(record)

    def handleError(self, record: logging.LogRecord) -> None:
        if self.da_hong:
            return
        self.da_hong = True
        loi = sys.exc_info()[1]
        try:
            sys.stderr.write(f"⚠ ngừng ghi tệp nhật ký {self.baseFilename}: {type(loi).__name__}: {loi} "
                             "(kết quả của lệnh không bị ảnh hưởng)\n")
        except (OSError, ValueError):
            pass


def setup_logging(level: Optional[int] = None) -> None:
    """Thiết lập handler MỘT LẦN (idempotent); cập nhật root level MỖI LẦN gọi
    có truyền `level` tường minh.

    SỬA 2026-09-05 (Workflow đối kháng đa-agent, vòng 22, phát hiện #4) —
    bản gốc nhận `level: int = logging.INFO` và `get_logger()` (được gọi ở
    MỨC MODULE bởi hầu như mọi file trong hệ thống, chạy NGAY khi import,
    TRƯỚC bất kỳ code CLI nào kịp gọi setup_logging(level=...) tường minh)
    luôn gọi `setup_logging()` KHÔNG truyền `level` — khoá `_CONFIGURED`
    thành True với mức INFO ngay từ import đầu tiên. Mọi lời gọi
    `setup_logging(level=...)` tường minh SAU ĐÓ (vd cờ `--verbose`) bị chặn
    ngay ở `if _CONFIGURED: return` và KHÔNG có tác dụng gì — tham số
    `level` trên thực tế là dead parameter trong toàn bộ codebase.

    Nay `level=None` nghĩa là "không có yêu cầu tường minh" — CHỈ dùng làm
    mặc định khi thiết lập handler LẦN ĐẦU (INFO), không bao giờ tự ý ghi
    đè một mức đã được đặt tường minh trước đó. `get_logger()` tiếp tục gọi
    `setup_logging()` không tham số (level=None) nên không còn nguy cơ
    "get_logger() nào chạy sau cũng âm thầm kéo mức về INFO".
    """
    global _CONFIGURED
    root = logging.getLogger()
    if _CONFIGURED:
        if level is not None:
            root.setLevel(level)
        return

    effective_level = logging.INFO if level is None else level

    settings.archive_dir.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root.setLevel(effective_level)

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    try:
        thu_muc = thu_muc_nhat_ky()
        thu_muc.mkdir(parents=True, exist_ok=True)
        file_handler = TepNhatKy(
            thu_muc / "app.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
    except OSError:
        fallback_dir = Path(tempfile.gettempdir()) / "medical-ebm-automation"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        file_handler = TepNhatKy(
            fallback_dir / "app.log", maxBytes=2_000_000, backupCount=5,
            encoding="utf-8"
        )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    # Giảm ồn từ thư viện bên thứ ba
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)
