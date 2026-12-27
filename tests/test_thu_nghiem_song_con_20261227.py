"""Thử nghiệm ngẫu nhiên có kết cục chính là THỜI GIAN ĐẾN BIẾN CỐ (27/12/2026).

Đếm kho kịch bản theo cặp «thiết kế × thước đo» lộ ra một ô trống: có thuần tập sống còn nhưng chưa có thử nghiệm ngẫu
nhiên nào lấy thời gian đến biến cố làm kết cục chính. Kịch bản `rct_song_con` lấp ô đó. Mọi số liệu là mô phỏng."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gia_lap_tron_vong as TV  # noqa: E402
import kiem_gia_lap_16 as K16  # noqa: E402


@pytest.fixture(scope="module")
def kb():
    return TV._kich_ban_kho()["rct_song_con"]


def _so_lieu(kb, n=4000, seed=7):
    return pd.DataFrame(TV.sinh_du_lieu("rct", kb["bien_so"], kb["pi"]["G3"], n, seed=seed, bien_the=kb["bien_the"]))


def test_kich_ban_co_trong_kho_va_duoc_phan(kb):
    assert K16.NGOAI_MA_TRAN["rct_song_con"] == "rct_song_con" == kb["id_test"]
    assert kb["pi"]["G3"]["effect_type"] == "HR" and kb["pi"]["G1"]["design"] == "rct"
    assert kb["pi"]["G1"]["primary_outcome"]["type"] == "thời gian đến sự kiện"
    ts = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["vai"] == "chinh")["tham_so"]
    ten = {b[0] for b in kb["bien_so"]["bo_bien"]}
    assert {ts["time"], ts["event"], ts["group"], *ts["covariates"]} <= ten


def test_bo_sinh_theo_doi_du_han_tru_nguoi_mat_dau(kb):
    """Thử nghiệm theo dõi mọi người cùng một hạn: người không có biến cố và không mất dấu phải có đủ 12 tháng."""
    df = _so_lieu(kb)
    con = df[(df.ngung_thuoc == 0) & (df.mat_dau == 0)]
    assert len(con) and (con.thoi_gian_den_ngung == 12).all()
    assert not ((df.ngung_thuoc == 1) & (df.mat_dau == 1)).any()
    assert (df[df.mat_dau == 1].thoi_gian_den_ngung < 12.05).all() and df.thoi_gian_den_ngung.min() >= 0.1
    assert df[df.mat_dau == 1].kiem_soat_t12.isna().all() and df[df.mat_dau == 0].kiem_soat_t12.notna().all()


def test_bo_sinh_tra_dung_ty_so_nguy_co_da_khai(kb):
    from lifelines import CoxPHFitter  # noqa: PLC0415

    df = _so_lieu(kb)
    m = CoxPHFitter().fit(df[["thoi_gian_den_ngung", "ngung_thuoc", "nhom", "tuoi", "gioi"]], "thoi_gian_den_ngung",
                          "ngung_thuoc")
    assert abs(m.hazard_ratios_["nhom"] - kb["pi"]["G3"]["effect_size"]) < 0.07


def test_ho_so_hoi_cuu_giu_cach_sinh_cu():
    """Thêm khoá mới cho thử nghiệm không được đổi số liệu của thuần tập sống còn đã có."""
    coh = TV._kich_ban_kho()["thuan_tap_song_con"]
    df = pd.DataFrame(TV.sinh_du_lieu("cohort", coh["bien_so"], coh["pi"]["G3"], 300, seed=3, bien_the=coh["bien_the"]))
    kiem_duyet = df[df.gay_xuong == 0].thoi_gian_den_gay
    assert kiem_duyet.nunique() > 100 and kiem_duyet.min() >= 6


def test_khong_con_cau_cua_thu_nghiem_sau_thang(kb):
    """Kế thừa thử nghiệm 6 tháng: mọi câu về lịch của CHÍNH đề tài phải nói 12 tháng."""
    from gia_lap_gioi_tinh import _chuoi  # noqa: PLC0415

    con = [s for s in _chuoi({k: v for k, v in kb.items() if k != "topic"})
           if ("tháng 6" in s or " 6 tháng" in s) and "INTERACT" not in s]
    assert not con, con


def test_ket_cuc_phu_co_phan_tich_khi_phan_tich_chinh_la_cox(kb):
    """Lượt trọn vòng đầu dừng ở G6: SAP §2 khai kết cục phụ mà bộ dựng đặc tả chỉ nhận phân tích chính có `outcome`."""
    chinh = next(a for a in kb["ho_so_tron_vong"]["g6"] if a["vai"] == "chinh")
    ts = {**chinh["tham_so"], "n_imputations": 20}
    dong = "- **Kết cục phụ 1:** Tỷ lệ kiểm soát huyết áp tại tháng 12. Biến `kiem_soat_t12`; phân tích: tỷ số nguy cơ"
    ra = TV.TronVong._dac_ta_ket_cuc_phu(ts, [{**chinh, "tham_so": ts}], dong, kb["bien_so"])
    assert [(x["id"], x["vai"], x["sap_neo"]) for x in ra] == [
        ("KP_kiem_soat_t12", "phu", "Tỷ lệ kiểm soát huyết áp tại tháng 12")]
    assert ra[0]["tham_so"] == {"outcome": "kiem_soat_t12", "outcome_type": "poisson_pr", "group": "nhom",
                                "covariates": ["tuoi", "gioi"], "hiep_bien_phan_loai": ["gioi"], "n_imputations": 20}
