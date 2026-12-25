"""Kiểm chéo R (và SPSS) THẬT cho hồi quy Cox theo cụm (24/12/2026): phương sai sandwich Lin–Wei theo cụm, nguy cơ
tích luỹ tại mốc theo cụm, gán đa trị Cox theo cụm, và quy tắc ít cụm chuyển về cấp người bệnh. Python và R khớp lại từ
CÙNG tệp dữ liệu khoá, cùng đặc tả. Máy không có R/SPSS thì bỏ qua; số R ghim sẵn nằm ở test_cox_theo_cum_20261224.py.
Dữ liệu giả, không PII."""

import json

import numpy as np
import pytest

from tests._du_lieu_ba_nhom import tao
from tests.test_cau_noi_r_ty_le_20261122 import CAN_R, _chay_cau_noi, _khung

COX = ["--time", "tg", "--event", "bc", "--group", "nhom", "--covariates", "x", "--cot-cum", "cum"]
CA = {
    "hai_nhom": [*COX, "--n-imputations", "0"],
    "hai_nhom_breslow": [*COX, "--n-imputations", "0", "--trung-thoi-diem", "breslow"],
    "ba_nhom": [*COX, "--n-imputations", "0", "--kieu-nhom", "phan_loai"],
    "it_cum": [*COX, "--n-imputations", "0", "--quy-tac-cum", json.dumps({"toi_thieu": 500})],
}


def _bang(ba_nhom: bool = False):
    """Thời gian làm tròn lên số nguyên ⇒ nhiều thời điểm trùng; mỗi cụm có người ở mọi nhóm."""
    df = tao()
    df["tg"] = np.ceil(df["tg"])
    return df if ba_nhom else df[df["nhom"] != 2].reset_index(drop=True)


@CAN_R
@pytest.mark.parametrize("ten", CA)
def test_cox_theo_cum_khop_r(ten, tmp_path, monkeypatch):
    df = _bang(ba_nhom=ten == "ba_nhom")
    _khung(tmp_path, monkeypatch, "COX-CUM", df, CA[ten])
    dc = _chay_cau_noi("COX-CUM")
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, [x for x in dc["dong"]
                                                                       if x["trang_thai"] != "khop"]
    muc = " | ".join(x["muc"] for x in dc["dong"])
    assert "HR hiệu chỉnh" in muc and "HR thô" in muc


@CAN_R
def test_gan_da_tri_cox_theo_cum_khop_r(tmp_path, monkeypatch):
    df = _bang()
    df.loc[np.random.default_rng(5).random(len(df)) < 0.2, "x"] = np.nan
    _khung(tmp_path, monkeypatch, "COX-CUM-MI", df, [*COX, "--n-imputations", "10"])
    dc = _chay_cau_noi("COX-CUM-MI")
    assert dc["dem"]["lech"] == 0, [x for x in dc["dong"] if x["trang_thai"] != "khop"]
