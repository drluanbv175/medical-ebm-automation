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

SỬA 09/12/2026 — phần giờ THẬT được lượng tử hoá về lưới nhị phân 2⁻²⁰ s (≈ 1 µs). Nguyên nhân gốc (CI Windows của
PR y khoa #578 đỏ ở test_dong_ho_ao_khong_cho_that_ma_van_ghi_dung_khoang_gian với lượt ngủ 0.5000000000004547):
Python 3.12 trên Windows đọc `time.monotonic` từ GetTickCount64 — bội số 1 ms, bậc 15,6 ms, nên giữa ba lần gọi liền
nhau đồng hồ thật ĐỨNG YÊN; giá trị là thời gian máy đã chạy (≈ 4095 s ở phút 67 của lane). Với t ∈ [4095; 4095,5):
mốc sau lượt ngủ đầu D = t + 0,5 còn chính xác, nhưng hạn chót D + 0,5 vượt 2¹² = 4096 nên bị làm tròn về lưới 2⁻⁴⁰,
và `hạn chót − bây giờ` thành 0,5 + 2⁻⁴¹ — lệch do biểu diễn số thực, không phải do mã giãn nhịp. Đo tái hiện: 248/2000
mốc t (bước 1 ms quanh 4095 s) cho đúng chuỗi [0.5, 0.5000000000004547]. Sau lượng tử hoá, mọi giá trị chỉ còn
≤ 33 bit có nghĩa (giờ máy < 2³² s) nên cộng/trừ với khoảng giãn nhị phân (0,5 · 0,25 …) luôn CHÍNH XÁC, không phụ
thuộc mốc lũy thừa 2. Đồng hồ vẫn tăng đơn điệu theo giờ thật (vòng chờ không ngủ vẫn kết thúc) và không lùi quá 1 µs
so với mốc thật lấy trước khi gắn.
"""
from __future__ import annotations

import math
import time
from typing import Callable, List, Optional

# Lưới nhị phân của phần giờ thật: 2**20 bước mỗi giây (≈ 0,95 µs). Nhân/chia cho lũy thừa 2 là phép tính chính xác.
_BUOC_MOI_GIAY = 1 << 20


def gan_dong_ho_ao(monkeypatch, ghi: Optional[List[float]] = None) -> Callable[[], float]:
    """Thay `time.sleep` + `time.monotonic` bằng cặp đồng hồ ảo cho đến hết test. Trả hàm đọc tổng giây đã «ngủ» ảo."""
    from app.utils import http as http_mod

    lech = [0.0]
    that = time.monotonic

    def _monotonic() -> float:
        # Làm tròn XUỐNG giờ thật về lưới 2⁻²⁰ s rồi mới cộng độ lệch ảo — xem «SỬA 09/12/2026» ở đầu tệp.
        return math.floor(that() * _BUOC_MOI_GIAY) / _BUOC_MOI_GIAY + lech[0]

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
