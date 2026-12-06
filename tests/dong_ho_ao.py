"""Đồng hồ ẢO cho test có giãn nhịp HTTP: `time.sleep` giả cộng thẳng số giây vào `time.monotonic` (06/12/2026).

Vì sao: test thay `time.sleep` bằng hàm rỗng/ghi sổ nhưng `app.utils.http._throttle` vẫn chờ tới hạn chót bằng vòng
`while now < deadline: time.sleep(...)` đọc `time.monotonic()` THẬT ⇒ vòng đó quay bận tới đúng hạn: vẫn mất nguyên thời
gian giãn cách, còn đốt CPU. Đo 06/12 (cProfile): một test của tests/test_fallback_verification.py gọi `time.monotonic`
2,37 triệu lần trong 0,5 s; 73 test của tệp đó tốn đúng bội số 0,5 s (70 s mỗi lane CI), tests/test_scite_public.py
19 s.
`SciteClient` tự đặt giãn cách 0,5 s (`_KHOANG_CACH_MAC_DINH`), không theo `settings.http_min_interval = 0` của fixture.

Đồng hồ ảo giữ NGUYÊN hành vi được kiểm: lượt ngủ ghi lại vẫn là số giây code xin ngủ (khoảng giãn cách thật), chỉ không
chờ thật. `_last_request_at` của mô-đun http được thay bằng dict rỗng riêng cho test (monkeypatch trả lại bản gốc sau
test) ⇒ mốc thời gian ảo (lệch về tương lai) không rò sang test sau — rò thì test sau dùng sleep thật sẽ chờ thật.

Không đụng đồng hồ của cầu dao Scite (`scite_public` giữ `monotonic` gốc nạp lúc import) — cầu dao vẫn theo giờ thật.
"""
from __future__ import annotations

import time
from typing import Callable, List, Optional


def gan_dong_ho_ao(monkeypatch, ghi: Optional[List[float]] = None) -> Callable[[], float]:
    """Thay `time.sleep` + `time.monotonic` bằng cặp đồng hồ ảo cho đến hết test. Trả hàm đọc tổng giây đã «ngủ» ảo."""
    from app.utils import http as http_mod

    lech = [0.0]
    that = time.monotonic

    def _monotonic() -> float:
        return that() + lech[0]

    def _ngu(giay: float) -> None:
        giay = float(giay)
        if ghi is not None:
            ghi.append(giay)
        if giay > 0:
            lech[0] += giay

    monkeypatch.setattr(time, "monotonic", _monotonic)
    monkeypatch.setattr(time, "sleep", _ngu)
    monkeypatch.setattr(http_mod, "_last_request_at", {})
    return lambda: lech[0]
