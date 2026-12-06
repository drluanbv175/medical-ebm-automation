"""SQLite TẠM của bộ test: journal trong RAM + bỏ fsync — chỉ cho tệp nằm trong thư mục tạm (06/12/2026).

Vì sao (đo trên JUnit của CI, lượt 47644271552): mỗi test dựng DB riêng gọi `init_db()` = 30 câu DDL. Trình điều
khiển `sqlite3` của Python chạy DDL ở chế độ tự commit ⇒ MỖI câu là một giao dịch: tạo tệp `-journal`, fsync, xoá tệp.
Trên lane Windows, mỗi vòng tạo/xoá tệp bị trình quét thời gian thực soi ⇒ ~3,5 s/test (Ubuntu ~0,3 s); họ test chạm DB
dôi 5–6 phút riêng trên Windows, đẩy lane sát trần `timeout-minutes: 90`.

Cách làm: móc sự kiện `connect` của MỌI engine SQLAlchemy trong tiến trình pytest; kết nối sqlite3 tới tệp nằm dưới thư
mục tạm của hệ điều hành (hoặc `:memory:`) được đặt `PRAGMA journal_mode=MEMORY` + `PRAGMA synchronous=OFF`. Cả hai chỉ
có hiệu lực trên KẾT NỐI đó (không ghi vào tệp), trừ một trường hợp: tệp đang ở chế độ WAL thì đổi journal_mode là thay
đổi BỀN — vì vậy móc chỉ chạm tệp trong thư mục tạm, không bao giờ chạm DB thật ở `data/` hay OneDrive.

KHÔNG áp cho kết nối `sqlite3.connect` trần (vd kho nhập liệu `tools/nhap_lieu_cuc_bo.py` cố ý đặt `synchronous=FULL`
để giữ độ bền ALCOA+ — test của nó phải đi đúng đường thật). Tiến trình CON của test không nạp conftest nên không có móc
này.
"""
from __future__ import annotations

import os
import sqlite3
import tempfile
from typing import Any, Optional

_DA_DANG_KY = {"co": False}


def _thu_muc_tam() -> str:
    return os.path.normcase(os.path.realpath(tempfile.gettempdir()))


def la_db_tam(duong_dan: Optional[str]) -> bool:
    """True khi `duong_dan` (đường dẫn tệp DB lấy từ PRAGMA database_list) là DB trong RAM hoặc tệp dưới thư mục tạm."""
    if not duong_dan:  # "" = :memory: hoặc DB tạm ẩn danh của sqlite
        return True
    p = os.path.normcase(os.path.realpath(duong_dan))
    goc = _thu_muc_tam()
    try:
        return os.path.commonpath([p, goc]) == goc
    except ValueError:  # khác ổ đĩa (Windows) ⇒ không phải thư mục tạm
        return False


def _duong_dan_db_chinh(cn: sqlite3.Connection) -> Optional[str]:
    for _seq, ten, tep in cn.execute("PRAGMA database_list").fetchall():
        if ten == "main":
            return tep
    return None


def ap_cho_ket_noi(cn: Any) -> bool:
    """Đặt hai PRAGMA nhanh cho một kết nối sqlite3 tới DB tạm. Trả True nếu đã đặt (để test kiểm)."""
    if not isinstance(cn, sqlite3.Connection):
        return False
    if not la_db_tam(_duong_dan_db_chinh(cn)):
        return False
    cn.execute("PRAGMA journal_mode=MEMORY")
    cn.execute("PRAGMA synchronous=OFF")
    return True


def dang_ky() -> None:
    """Gắn móc vào lớp Engine của SQLAlchemy (mọi engine tạo sau đó trong tiến trình). Gọi lại nhiều lần vẫn một móc."""
    if _DA_DANG_KY["co"]:
        return
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    @event.listens_for(Engine, "connect")
    def _sqlite_tam_nhanh(dbapi_conn: Any, _ban_ghi: Any) -> None:  # noqa: ANN401
        ap_cho_ket_noi(dbapi_conn)

    _DA_DANG_KY["co"] = True
