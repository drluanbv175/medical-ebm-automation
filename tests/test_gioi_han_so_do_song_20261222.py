# -*- coding: utf-8 -*-
"""CÂU GIỚI HẠN ĐỌC SỐ TỪ MÃ (22/12/2026) — hệ không được tự khai thiếu giới hạn của chính nó.

Đo 22/12/2026: `hop_dong_sap.NGOAI_PHAM_VI` có 34 phương pháp máy không tự chạy (24/12/2026: 35), còn YC-06/YC-14 ở
`config/yeu_cau_hoan_thien.json` gõ tay «18 phương pháp …» — đúng tới 13/12, cũ từ 17/12 (thêm loại 8–13/23) mà mục
vẫn «đạt». Chốt giữ:
  • ô `{so_ngoai_pham_vi}` ⇒ số đọc thẳng từ danh sách của repo đang đo;
  • câu dẫn `NGOAI_PHAM_VI` mà gõ tay số ⇒ HỎNG (kéo mục xuống đỏ, không chỉ in cảnh báo);
  • có ô mà không đọc được danh sách ⇒ ⚪, in «?», không in số đoán;
  • câu không dẫn danh sách ⇒ giữ nguyên chữ;
  • sổ THẬT: YC-06, YC-14 in đúng số phần tử hiện hành.
Fixture tự dựng, ngoại tuyến. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hop_dong_sap as HD  # noqa: E402
import yeu_cau_hoan_thien as Y  # noqa: E402
from test_yeu_cau_hoan_thien_20261207 import _ghi, _ng  # noqa: E402

CAU = "{so_ngoai_pham_vi} phương pháp ngoài phạm vi máy (hop_dong_sap.NGOAI_PHAM_VI) — chỉ đường R"


@pytest.fixture(autouse=True)
def _giu_sys_path(monkeypatch):
    """`_nap_cong_cu` chèn tools/ của repo giả vào sys.path — trả lại sau mỗi test."""
    monkeypatch.setattr(sys, "path", list(sys.path))


def _muc(gioi_han: str) -> dict:
    return {"ma": "YC-X", "ten": "x", "loi_bac_si": "x", "gioi_han": gioi_han,
            "phep_do": [{"loai": "ton_tai", "tep": ["tools/hop_dong_sap.py"]}]}


def _do(ng, muc: dict) -> dict:
    return Y.do_mot_yeu_cau(ng, muc, set(), None)


@pytest.mark.parametrize("n", [1, 3])
def test_o_so_doc_tu_ma(tmp_path, n):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/hop_dong_sap.py", f"NGOAI_PHAM_VI = {tuple((f'm{i}', 't', 'R') for i in range(n))!r}\n")
    kq = _do(ng, _muc(CAU))
    assert kq["trang_thai"] == Y.DAT
    assert kq["chi_tiet"][-1] == f"giới hạn: {CAU.replace('{so_ngoai_pham_vi}', str(n))}"


def test_so_go_tay_thi_hong(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/hop_dong_sap.py", "NGOAI_PHAM_VI = (1,)\n")
    kq = _do(ng, _muc(CAU.replace("{so_ngoai_pham_vi}", "1")))
    assert kq["trang_thai"] == Y.HONG and "số gõ tay" in kq["chi_tiet"][-1]


def test_khong_doc_duoc_danh_sach_thi_chua_do(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/hop_dong_sap.py", "KHAC = 1\n")
    kq = _do(ng, _muc(CAU))
    assert kq["trang_thai"] == Y.CHUA_DO
    assert "giới hạn: ? phương pháp" in kq["chi_tiet"][-1] and "AttributeError" in kq["chi_tiet"][-1]


def test_cau_khong_dan_danh_sach_giu_nguyen(tmp_path):
    ng = _ng(tmp_path)
    _ghi(ng.repo / "tools/hop_dong_sap.py", "NGOAI_PHAM_VI = (1,)\n")
    cau = "13/12/2026: 18 phương pháp G6 (ảnh chụp có ngày)"
    kq = _do(ng, _muc(cau))
    assert kq["trang_thai"] == Y.DAT and kq["chi_tiet"][-1] == f"giới hạn: {cau}"


def test_so_that_khop_danh_sach_hien_hanh():
    so = json.loads((ROOT / "config" / "yeu_cau_hoan_thien.json").read_text(encoding="utf-8"))
    dan = [y for y in so["yeu_cau"] if "NGOAI_PHAM_VI" in str(y.get("gioi_han") or "")]
    assert {y["ma"] for y in dan} == {"YC-06", "YC-14"}
    for y in dan:
        tt, cau = Y.dien_gioi_han(Y._NgCanh(ROOT, None, so), y["gioi_han"])
        assert tt == Y.DAT and cau.startswith(f"{len(HD.NGOAI_PHAM_VI)} phương pháp")

