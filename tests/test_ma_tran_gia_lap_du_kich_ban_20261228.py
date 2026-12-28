"""Mọi kịch bản giả lập phải chạy trên GitHub và có chỗ phán (28/12/2026, bác sĩ: «Đồng ý»).

Ngày 27/12/2026 kho thêm ba kịch bản mà ma trận của workflow `gia-lap-16.yml` vẫn 60 dòng: kịch bản mới chỉ chạy khi có
người gọi tay, và không phép thử nào thấy chỗ thiếu. Từ nay kho, bảng phán và ma trận phải là cùng một danh sách."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_tron_vong as TV  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402
import pham_vi_nghien_cuu as PV  # noqa: E402

WF = ROOT / ".github" / "workflows" / "gia-lap-16.yml"
BANG_PHAN = {**K16.KICH_BAN, **K16.CHAN_THUC}


@pytest.fixture(scope="module")
def ma_tran() -> list[dict]:
    return yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["kich-ban"]["strategy"]["matrix"]["include"]


def _kho() -> dict:
    return {**TV.GL.KICH_BAN, **TV._kich_ban_kho()}


def test_moi_kich_ban_trong_kho_deu_chay_tren_github(ma_tran):
    chay = {BANG_PHAN.get(d.get("kb")) for d in ma_tran}
    thieu = sorted(set(_kho()) - chay)
    assert not thieu, f"kịch bản có trong kho mà GitHub không chạy: {thieu}"


def test_ma_tran_va_bang_phan_la_mot_danh_sach(ma_tran):
    ten = [d.get("kb") for d in ma_tran]
    assert len(ten) == len(set(ten)), "một kịch bản nằm hai dòng"
    assert set(ten) == set(BANG_PHAN)
    # Bộ đo phạm vi đọc workflow bằng cách khác (từng dòng chữ); hai cách phải ra cùng một danh sách.
    assert PV.kich_ban_workflow(WF.read_text(encoding="utf-8")) == set(ten)


def test_moi_dong_ma_tran_goi_dung_kich_ban_cua_no(ma_tran):
    """Dòng gọi nhầm kịch bản khác thì bước chạy vẫn xanh, còn bước phán đọc phải báo cáo không có."""
    goc = {k["thiet_ke"] for k in TV.GL.KICH_BAN.values()}
    for d in ma_tran:
        m = re.fullmatch(r"(test_gia_lap_\w+)\[(\w+)\]", d["node"])
        assert m and m.group(2) == d["kb"], d
        ham = ("test_gia_lap_chan_thuc" if d["kb"] in K16.CHAN_THUC else
               "test_gia_lap_tron_vong" if d["kb"] in goc else "test_gia_lap_bien_the_kho")
        assert m.group(1) == ham, d


def test_bang_phan_tro_dung_kich_ban_trong_kho():
    kho = _kho()
    for nut, ma in BANG_PHAN.items():
        assert ma in kho, f"bảng phán trỏ «{ma}» không có trong kho"
        assert kho[ma].get("id_test", nut) == nut
