"""Kiểm chéo R (và SPSS) THẬT cho biến nhóm phân loại từ ba mức (23/12/2026): bộ máy Python và R khớp lại từ CÙNG
tệp dữ liệu khoá, cùng đặc tả — từng cặp so với nhóm tham chiếu VÀ kiểm định chung. Máy không có R/SPSS thì bỏ qua (CI
ubuntu); số R tính sẵn cho từng họ mô hình nằm ở test_nhom_ba_muc_20261223.py."""

import numpy as np
import pytest

from tests._du_lieu_ba_nhom import tao
from tests.test_cau_noi_r_ty_le_20261122 import CAN_R, _chay_cau_noi, _khung
from tests.test_cau_noi_spss_ty_le_20261123 import CAN_SPSS, _chay_spss, _khung_spss

NHOM = ["--group", "nhom", "--covariates", "x", "--kieu-nhom", "phan_loai", "--n-imputations", "0"]
N_FIRTH = 60
COX = ["--time", "tg", "--event", "bc"]
CA = {
    "logistic_cox": ([*NHOM, *COX, "--outcome", "y", "--outcome-type", "binary"],
                     ["Đa biến (logistic) — kiểm định chung", "Cox chung (Efron) — HR thô (nhom) — kiểm định chung",
                      "Cox chung (Efron) — HR hiệu chỉnh (nhom) — kiểm định chung"]),
    "logistic_cum": ([*NHOM, "--outcome", "y", "--outcome-type", "binary", "--cot-cum", "cum"],
                     ["Đa biến (logistic) — kiểm định chung"]),
    "poisson": ([*NHOM, "--outcome", "y", "--outcome-type", "poisson_pr"],
                ["Poisson — PR thô — kiểm định chung", "Poisson — PR hiệu chỉnh — kiểm định chung"]),
    "poisson_cum": ([*NHOM, "--outcome", "y", "--outcome-type", "poisson_pr", "--cot-cum", "cum"],
                    ["Poisson — PR thô — kiểm định chung", "Poisson — PR hiệu chỉnh — kiểm định chung"]),
    "tuyen_tinh": ([*NHOM, "--outcome", "lt", "--outcome-type", "continuous"], ["Đa biến (linear) — kiểm định chung"]),
    "thu_tu_cum": ([*NHOM, "--outcome", "tt", "--outcome-type", "ordinal", "--cot-cum", "cum"],
                   ["Đa biến (ordinal_logit_po) — kiểm định chung", "Nhạy cảm OLS — kiểm định chung"]),
    "logistic_dk": ([*NHOM, "--outcome", "y", "--outcome-type", "binary", "--bo-ghep", "bo"],
                    ["Logistic có điều kiện theo bộ ghép — OR thô — kiểm định chung"]),
    # biến cố hiếm: bộ máy chỉ chạy Firth khi ít biến cố trên mỗi biến ⇒ dữ liệu 60 người (`N_FIRTH`)
    "firth": ([*NHOM, "--outcome", "y", "--outcome-type", "binary", "--bien-co-hiem", "firth"], ["Firth"]),
    "firth_cum": ([*NHOM, "--outcome", "y", "--outcome-type", "binary", "--bien-co-hiem", "firth_bootstrap_cum",
                   "--cot-cum", "cum", "--so-lap-bootstrap", "200"], ["Firth"]),
    "firth_dk": ([*NHOM, "--outcome", "y", "--outcome-type", "binary", "--bien-co-hiem", "firth_dk", "--bo-ghep", "bo"],
                 ["Firth"]),
}


@CAN_R
@pytest.mark.parametrize("ten", CA)
def test_python_khop_r_tung_cap_va_kiem_dinh_chung(ten, tmp_path, monkeypatch):
    tham_so, can_co = CA[ten]
    _khung(tmp_path, monkeypatch, "BA-NHOM", tao(N_FIRTH if "firth" in ten else 600), tham_so)
    dc = _chay_cau_noi("BA-NHOM")
    muc = {x["muc"]: x["trang_thai"] for x in dc["dong"]}
    assert dc["dem"]["lech"] == 0 and dc["dem"]["khong_so_duoc"] == 0, [x for x in dc["dong"]
                                                                       if x["trang_thai"] != "khop"]
    chung = [k for k in muc if "kiểm định chung" in k]
    assert chung and all(any(m in k for k in chung) for m in can_co), (can_co, sorted(muc))
    assert any("nhom_1" in k or "1 vs 0" in k for k in muc) and any("nhom_2" in k or "2 vs 0" in k for k in muc), muc


@CAN_R
def test_gan_da_tri_nhom_phan_loai_khop_r(tmp_path, monkeypatch):
    """Hiệp biến thiếu 15 % ⇒ gán đa trị: từng cặp nhóm của R (mice khớp lại) nằm trong ngưỡng sai số Monte Carlo của
    cầu nối; nhóm vào mô hình gán như biến phân loại ở cả hai phía."""
    df = tao()
    df.loc[np.random.default_rng(5).random(len(df)) < 0.15, "x"] = np.nan
    tham_so = ["--group", "nhom", "--covariates", "x", "--kieu-nhom", "phan_loai", "--n-imputations", "10",
               "--outcome", "y", "--outcome-type", "binary"]
    _khung(tmp_path, monkeypatch, "BA-MI", df, tham_so)
    dc = _chay_cau_noi("BA-MI")
    mi = [x for x in dc["dong"] if "nhom_1" in x["muc"] and ("gán" in x["muc"].lower() or "MI" in x["muc"])]
    assert mi and all(x["trang_thai"] != "lech" for x in dc["dong"]), [(x["muc"], x["trang_thai"], x["ghi_chu"])
                                                                       for x in dc["dong"]]


TU_DIEN = [["record_id", "text", "Mã", "", "", ""], ["nhom", "radio", "Nhóm", "0, A | 1, B | 2, C", "", ""],
           ["x", "text", "Hiệp biến", "", "number", ""], ["y", "yesno", "Kết cục", "", "", ""],
           ["tg", "text", "Thời gian", "", "number", ""], ["bc", "yesno", "Biến cố", "", "", ""],
           ["lt", "text", "Kết cục liên tục", "", "number", ""],
           ["tt", "radio", "Kết cục thứ tự", "1, a | 2, b | 3, c | 4, d | 5, e", "", ""],
           ["bo", "text", "Bộ ghép", "", "integer", ""], ["cum", "text", "Cụm", "", "integer", ""]]


@CAN_SPSS
@pytest.mark.parametrize("ten", ["logistic_cox", "poisson", "tuyen_tinh", "thu_tu_cum", "logistic_dk"])
def test_spss_that_khop_tung_cap_nhom(ten, tmp_path, monkeypatch):
    """SPSS dựng cùng biến giả với Python ⇒ từng cặp nhóm trùng; Cox đi đường COXREG đổi mức chuẩn. Bộ ghép
    chỉ giữ MỘT ca: COXREG phân tầng (Breslow) chỉ trùng hợp lý có điều kiện chính xác khi mỗi bộ có một ca."""
    df = tao()
    if ten == "logistic_dk":
        df = df[(df["y"] == 0) | ~df[df["y"] == 1].duplicated("bo").reindex(df.index, fill_value=False)]
        df = df.reset_index(drop=True)
    df.insert(0, "record_id", [f"R{i}" for i in range(len(df))])
    _khung_spss(tmp_path, monkeypatch, "BA-SPSS", df, [*CA[ten][0], *(COX if ten == "tuyen_tinh" else [])], TU_DIEN)
    kc = _chay_spss("BA-SPSS", monkeypatch)["phan_mem"]["spss"]
    assert kc["trang_thai"] == "KHOP", kc
