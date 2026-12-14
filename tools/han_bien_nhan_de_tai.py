#!/usr/bin/env python3
"""HẠN BIÊN NHẬN CHẤT LƯỢNG CHỨNG CỨ CHỈ ÁP KHI KHOÁ ĐỀ TÀI (bác sĩ 14/12/2026).

LỜI BÁC SĨ (nguyên văn, 14/12/2026):
  «hạn hiệu lực biên nhận, kiểm rút bài và toàn văn thuộc chất lượng chứng cứ đối có thể kéo dài trong thời gian thực
  hiện đề tài và đừng để các biên nhận này làm tắc nghẽn giữa các cổng»
  «Áp hạn khi tới giai đoạn khoá đề tài thì sẽ có ý nghĩa hơn,lúc đó sẽ kiểm tra toàn diện lại tát cả từ cổng G0-G10 và
  tất cả vấn đề của nghiên cứu»

VÌ SAO: hạn 30 ngày của kết luận rút bài (CLAUDE.md §6.4) và 180 ngày của biên nhận xác minh PMID đã được áp ở MỌI cổng
(chuẩn khoá từng khâu, nhất quán xuyên cổng, kiểm đề cương R4, G9-AUTO-04, G10-AUTO-05). Một đề tài chạy nhiều tháng
nên biên nhận hết hạn giữa chừng ⇒ khâu đang làm bị ⚪/REVIEW chỉ vì tuổi biên nhận, không vì chứng cứ đổi — cổng tắc
nghẽn lặp lại. Bác sĩ chuyển điểm áp hạn về đúng một lúc: KHOÁ ĐỀ TÀI (`khoa_de_tai.py`), khi hệ kiểm lại toàn diện
G0–G10.

LUẬT:
  1. Trong thời gian thực hiện đề tài (mặc định): biên nhận rút bài / xác minh PMID QUÁ HẠN KHÔNG chặn cổng — vẫn đo
     tuổi và in ghi chú «quá hạn — kiểm lại khi khoá đề tài» để không có gì im lặng.
  2. Khi KHOÁ ĐỀ TÀI (`khoa_de_tai.danh_gia` bọc trong `giai_doan_khoa_de_tai()`): hạn áp đầy đủ như trước — biên nhận
     quá hạn ⇒ ⚪/REVIEW, phải chạy lại kiểm rút bài / xác minh rồi mới khoá được.
  3. KHÔNG đổi (bất kể giai đoạn): tín hiệu DƯƠNG (đã rút / expression of concern) chặn ngay, kể cả từ biên nhận cũ —
     gộp bất đối xứng CLAUDE.md §6.4; CHƯA TỪNG kiểm (không có biên nhận) vẫn là chưa đo — luật chỉ kéo dài HẠN, không
     miễn KIỂM; mốc kiểm không đọc được / ở tương lai vẫn là «không đo được»; giám sát rút bài SAU phát hành
     (`rut_bai_sau_phat_hanh.py`) giữ hạn (đề tài đã khoá — không còn «thời gian thực hiện»).

CƠ CHẾ: biến ngữ cảnh `_AP_HAN` (mặc định False). Chỉ `khoa_de_tai.danh_gia` bật nó; mọi phép đo gọi trong ngữ cảnh đó
(chuẩn khoá kiểm toán MỌI khâu G0–G10, ma trận 8 nguyên tắc, nhất quán xuyên cổng…) tự áp hạn. Không có cờ dòng lệnh hay
biến môi trường tắt được luật 2 — muốn biết trước lúc khoá đề tài có vướng hạn không thì chạy khô
`python3 tools/khoa_de_tai.py --study <mã>`.

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator, Optional

LOI_BAC_SI = (
    "hạn hiệu lực biên nhận, kiểm rút bài và toàn văn thuộc chất lượng chứng cứ đối có thể kéo dài trong thời gian "
    "thực hiện đề tài và đừng để các biên nhận này làm tắc nghẽn giữa các cổng",
    "Áp hạn khi tới giai đoạn khoá đề tài thì sẽ có ý nghĩa hơn,lúc đó sẽ kiểm tra toàn diện lại tát cả từ cổng G0-G10 "
    "và tất cả vấn đề của nghiên cứu",
)
NGAY_QUYET_DINH = "14/12/2026"
GHI_CHU = f"không chặn cổng trong thời gian thực hiện đề tài — kiểm lại khi khoá đề tài (bác sĩ {NGAY_QUYET_DINH})"

_AP_HAN: ContextVar[bool] = ContextVar("ap_han_bien_nhan_khoa_de_tai", default=False)


def dang_ap_han() -> bool:
    """True khi đang trong lượt KHOÁ ĐỀ TÀI — hạn biên nhận áp đầy đủ."""
    return _AP_HAN.get()


@contextmanager
def giai_doan_khoa_de_tai() -> Iterator[None]:
    """Bật áp hạn cho mọi phép đo gọi bên trong (lượt khoá đề tài); tự trả lại trạng thái cũ khi ra."""
    token = _AP_HAN.set(True)
    try:
        yield
    finally:
        _AP_HAN.reset(token)


def chan_vi_tuoi(tuoi: Optional[float], han: float) -> bool:
    """Tuổi biên nhận có CHẶN không. Không đo được tuổi (None) hoặc mốc ở tương lai (< 0) ⇒ luôn chặn — «không đo
    được» không bao giờ là «còn hạn». Quá hạn ⇒ chỉ chặn khi đang khoá đề tài."""
    if tuoi is None or tuoi < 0:
        return True
    return tuoi > han and dang_ap_han()


def ghi_chu_qua_han(mo_ta: str) -> str:
    """Ghi chú cho một biên nhận quá hạn mà không chặn (luật 1) — luôn hiện ra, không im lặng."""
    return f"{mo_ta} — {GHI_CHU}"
