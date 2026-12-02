# -*- coding: utf-8 -*-
"""TIỀN ĐỀ «KHÂU TRƯỚC ĐÃ KHOÁ» cho test kiểm một luật KHÁC của approve_gate (29/11/2026).

Từ 29/11/2026 `approve_gate._ky` gọi `buoc_dang_mo.khau_truoc_chua_khoa` TRƯỚC mọi bước ghi và từ chối ký khi còn
khâu đứng trước chưa khoá (chốt thứ tự khâu — test riêng ở `tests/test_chot_thu_tu_khau_20261129.py`, kiểm đột biến).

Nhiều test cũ kiểm MỘT luật riêng của cổng (đường dẫn artifact canonical, §13–15 của SAP RCT, ký sau khoá dữ liệu,
đồng ký G5…) trên đồ gá tối giản — thường đã GIẢ LẬP bộ chấm của chính cổng — nên không dựng chuỗi G0→G(n−1) đã khoá.
Với các test đó, «khâu trước đã khoá» là TIỀN ĐỀ của ca thử, không phải điều đang kiểm: helper này khai tiền đề đó
một cách tường minh (đúng như các test ấy đã khai «bộ chấm báo READY»). Test dựng chuỗi THẬT thì không dùng helper này
mà ký G2 thật (`g5_test_helpers.ky_g2_hien_dai`) để chuỗi hợp lệ.

Từ 01/12/2026 `_ky` còn gọi CHỐT BA TRỤC (`nguyen_tac_cong.kiem_ba_truc` — khoa học · đạo đức & nguyên tắc · chất
lượng; test riêng ở `tests/test_chot_ba_truc_20261201.py`). Cùng lý do: với test kiểm một luật KHÁC, «bước hiện tại
đủ ba trục» là TIỀN ĐỀ — helper khai luôn tiền đề đó (không ghi vết kiểm toán vào đồ gá).

KHÔNG dùng helper này trong test về thứ tự khâu hay ba trục, và không dùng ngoài pytest (mã sản phẩm không có công
tắc bỏ chốt).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"


def gia_dinh_khau_truoc_da_khoa(monkeypatch) -> None:
    """Trong tiến trình test hiện tại: mọi khâu đứng trước cổng đang ký coi như đã khoá."""
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    import buoc_dang_mo as BDM  # noqa: PLC0415

    monkeypatch.setattr(BDM, "khau_truoc_chua_khoa", lambda *a, **k: [])
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    monkeypatch.setattr(NTC, "kiem_ba_truc", ba_truc_dat)


def gia_dinh_ba_truc_dat(monkeypatch) -> None:
    """CHỈ tiền đề «bước hiện tại đủ ba trục» — chốt thứ tự khâu vẫn chạy THẬT (test dựng chuỗi G0→G(n−1) thật nhưng
    giả lập bộ chấm của chính cổng đang ký, hoặc đồ gá mang mã đề tài ngoài khuôn QMS)."""
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    import nguyen_tac_cong as NTC  # noqa: PLC0415

    monkeypatch.setattr(NTC, "kiem_ba_truc", ba_truc_dat)


def ba_truc_dat(study, gate, out_dir, **_k):
    """Kết quả «đủ ba trục» cho tiền đề test (không đo, không ghi vết)."""
    return {"gate": gate, "trang_thai": "DUOC_TRINH", "cho_ky": True,
            "theo_truc": {"khoa_hoc": [], "nguyen_tac": [], "chat_luong": []}, "bam_ly_do": "tien-de-test",
            "trung_thuc": [], "quyet_dinh_bac_si": None, "vet": None}


# Chạy approve_gate trong TIẾN TRÌNH CON với cùng tiền đề (test gọi CLI qua subprocess): nạp buoc_dang_mo, thay hàm
# đo khâu trước, rồi chạy approve_gate.py như __main__ (import của nó lấy lại đúng mô-đun đã thay trong sys.modules).
_MA_TIEN_TRINH_CON = (
    "import runpy, sys; "
    f"sys.path.insert(0, {str(TOOLS)!r}); "
    "import buoc_dang_mo as B; "
    "B.khau_truoc_chua_khoa = lambda *a, **k: []; "
    "import nguyen_tac_cong as N; "
    "N.kiem_ba_truc = lambda s, g, o, **k: {'gate': g, 'trang_thai': 'DUOC_TRINH', 'cho_ky': True, "
    "'theo_truc': {'khoa_hoc': [], 'nguyen_tac': [], 'chat_luong': []}, 'bam_ly_do': 'tien-de-test', "
    "'trung_thuc': [], 'quyet_dinh_bac_si': None, 'vet': None}; "
    f"sys.argv = [{str(TOOLS / 'approve_gate.py')!r}, *sys.argv[1:]]; "
    f"runpy.run_path({str(TOOLS / 'approve_gate.py')!r}, run_name='__main__')"
)


_MA_CHI_BA_TRUC = (
    "import runpy, sys; "
    f"sys.path.insert(0, {str(TOOLS)!r}); "
    "import nguyen_tac_cong as N; "
    "N.kiem_ba_truc = lambda s, g, o, **k: {'gate': g, 'trang_thai': 'DUOC_TRINH', 'cho_ky': True, "
    "'theo_truc': {'khoa_hoc': [], 'nguyen_tac': [], 'chat_luong': []}, 'bam_ly_do': 'tien-de-test', "
    "'trung_thuc': [], 'quyet_dinh_bac_si': None, 'vet': None}; "
    f"sys.argv = [{str(TOOLS / 'approve_gate.py')!r}, *sys.argv[1:]]; "
    f"runpy.run_path({str(TOOLS / 'approve_gate.py')!r}, run_name='__main__')"
)


def lenh_approve_gate_ba_truc_dat(*doi_so: str) -> list:
    """argv cho subprocess: approve_gate.py với CHỈ tiền đề «bước hiện tại đủ ba trục» (chốt thứ tự chạy thật)."""
    return [sys.executable, "-c", _MA_CHI_BA_TRUC, *doi_so]


def lenh_approve_gate_khau_truoc_da_khoa(*doi_so: str) -> list:
    """argv cho subprocess: approve_gate.py với tiền đề «khâu trước đã khoá» + «bước hiện tại đủ ba trục»."""
    return [sys.executable, "-c", _MA_TIEN_TRINH_CON, *doi_so]
