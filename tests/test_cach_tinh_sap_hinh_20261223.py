"""Cách tính SAP định trước ở G6 (23/12/2026) — phần HÌNH: biểu đồ gộp và Kaplan–Meier phải ra cùng con số với bảng G6.
Tách riêng vì nạp matplotlib chậm; dữ liệu dùng chung với `test_cach_tinh_sap_gop_20261223.py`."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
pytest.importorskip("matplotlib")

import bieu_do_gop as GP  # noqa: E402
import cox_cach_tinh as CT  # noqa: E402

from tests.test_cach_tinh_sap_gop_20261223 import _bang, _hang, _mh  # noqa: E402


def test_hinh_dung_cung_cach_tinh(tmp_path):
    ds = GP.chuan_bi_gop([{"nghien_cuu": r["s"], "su_kien_1": r["a"], "tong_1": r["n1"], "su_kien_2": r["c"],
                           "tong_2": r["n0"]} for r in _hang()], "RR")[0]
    h, k = GP.gop_ds(ds, "DL-MH"), _mh(_hang())
    assert (h["Q"], h["tau2"], h["I2"]) == pytest.approx((k["q"], k["tau2"], k["i2_pct"]), abs=1e-6)
    with pytest.raises(GP.LoiBieuDo):
        GP.gop([0.1, 0.2], [0.1, 0.1], "DL-MH")
    import bieu_do_song_con as SC

    bang = _bang()
    hai = bang[bang.g < 2].sort_values("g", kind="stable")
    t, e, g = hai.t.to_numpy(float), hai.e.to_numpy(int), hai.g.astype(str).to_numpy(dtype=object)
    for cach in ("breslow", "efron"):
        b = CT.khop(t, e, hai[["g"]].to_numpy(float), cach)["beta"][0]  # bộ máy của bảng G6 (Breslow), trùng lifelines
        assert SC.cox_nhom(t, e, g, "0", cach)["hr"]["1"]["hr"] == pytest.approx(math.exp(b), rel=1e-6), cach
    kq = SC.ve_km(t, e, g, tmp_path / "km.png", trung_thoi_diem="breslow")
    assert "HR từ Cox (Breslow)" in kq["ghi_chu"] and round(kq["cox"]["hr"]["1"]["hr"], 3) == 2.105
