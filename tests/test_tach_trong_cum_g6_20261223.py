"""23/12/2026 — tách phơi nhiễm thành phần TRONG cụm và phần GIỮA các cụm (biến thể `trong_cum`, hồi quy thứ tự G6).

Đặc điểm không đo của cụm gây nhiễu, vd bác sĩ được quý vừa đông khách nên người bệnh chờ lâu, vừa được chấm cao. Sai số
chuẩn theo cụm chỉ sửa khoảng tin cậy, không khử được nhiễu này; phần trong cụm chỉ so người của cùng một cụm nên không
chịu nó.

Dữ liệu sinh ngẫu nhiên với đáp án biết trước, không có dữ liệu người bệnh.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cau_noi_r as CNR  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402

can_r = pytest.mark.skipif(shutil.which("Rscript") is None, reason="máy không có Rscript")
BETA = -0.30  # log tỷ số chênh thật cho mỗi 15 phút chờ thêm, trong cùng một bác sĩ
CH = {"outcome": "g1", "x": "cho", "x_don_vi": 15, "covariates": ["tuoi"], "phan_loai": [], "cum": "bs",
      "bien_the": "trong_cum"}


def _bo(n=3000, seed=11) -> pd.DataFrame:
    """40 bác sĩ; bác sĩ được quý hơn vừa có người bệnh chờ lâu hơn vừa được chấm cao hơn."""
    r = np.random.default_rng(seed)
    quy = r.normal(0, 1, 40)
    bs = r.integers(0, 40, n)
    cho = np.clip(45 + 12 * quy[bs] + r.normal(0, 15, n), 0, None)
    tuoi = r.normal(50, 12, n)
    lat = BETA * cho / 15 + 0.9 * quy[bs] + 0.01 * (tuoi - 50) + r.logistic(size=n)
    return pd.DataFrame({"g1": (np.digitize(lat, [-3.6, -2.4, -1.0, 0.6]) + 1).astype(float), "cho": cho, "tuoi": tuoi,
                         "bs": [f"B{b:02d}" for b in bs]})


def _r(ch, df, thu_muc: Path) -> dict:
    thu_muc.mkdir(parents=True, exist_ok=True)
    ch_r, df_r, cot, _nk = P.chuan_bi_r("thu_tu", ch, df)
    (thu_muc / "s.R").write_text(CNR.kich_ban_bo_sung("thu_tu"), encoding="utf-8", newline="\n")
    df_r[cot].to_csv(thu_muc / "d.csv", index=False)
    (thu_muc / "c.json").write_text(json.dumps(dict(ch_r, goi_can=list(CNR.GOI_CAN_BO_SUNG["thu_tu"]))),
                                    encoding="utf-8", newline="\n")
    kq = subprocess.run(["Rscript", "--vanilla", *(str(thu_muc / t) for t in ("s.R", "d.csv", "k.json", "c.json"))],
                        capture_output=True, text=True)
    if kq.returncode != 0 and P.goi_r_thieu(kq.stderr):
        pytest.skip(f"R thiếu gói {P.goi_r_thieu(kq.stderr)} — không đo được")
    assert kq.returncode == 0, kq.stderr[-1500:]
    return json.loads((thu_muc / "k.json").read_text(encoding="utf-8"))


# ─────────────────────────────── cấu hình và điều kiện ───────────────────────────────
@pytest.mark.parametrize("them,mau", [
    ({"x_phan_loai": True}, "cần x là số đo"),
    ({"quy_tac_cum": {"thieu_ma": "cum_rieng"}}, "chỉ dùng người có mã cụm"),
    ({"mi": 20}, "chỉ áp cho bien_the thuong/yeu_to"),
])
def test_cau_hinh_khong_co_nghia_bi_tu_choi(them, mau):
    assert P.kiem_cau_hinh("thu_tu", CH) == []
    assert any(mau in x for x in P.kiem_cau_hinh("thu_tu", dict(CH, **them)))


def test_phoi_nhiem_la_dac_diem_cua_cum_thi_tu_choi():
    df = _bo(400)
    df["cho"] = df.groupby("bs")["cho"].transform("mean")
    with pytest.raises(P.TuChoi, match="không thay đổi bên trong"):
        P.chuan_bi_r("thu_tu", CH, df)


def test_trung_binh_cum_tinh_tren_dung_nguoi_vao_mo_hinh():
    """Người thiếu tuổi không vào mô hình thì cũng không góp vào trung bình của cụm; số cụm được ghi lại."""
    df = _bo(1200)
    df.loc[df.index[:60], "tuoi"] = None
    df.loc[df["bs"] == "B07", "cho"] = 30.0
    _ch, giu, cot, nk = P.chuan_bi_r("thu_tu", CH, df)
    assert len(giu) == 1140 and set(cot) == {"g1", "cho", "bs", "tuoi"}
    k = nk["trong_cum"]
    assert k["so_cum"] == giu["bs"].nunique() and k["so_cum_co_thay_doi"] == k["so_cum"] - 1
    assert k["so_nguoi_cum_khong_thay_doi"] == int((giu["bs"] == "B07").sum())


def test_ban_thao_noi_ro_phan_trong_cum():
    ul = {"uoc_luong": 0.741, "ci_95": [0.68, 0.81], "p": 0.0001}
    b = {"bien_the": "trong_cum", "n": 3000, "so_cum": 40, "x_trong_cum": ul,
         "x_giua_cum": {"uoc_luong": 1.93, "ci_95": [1.5, 2.5], "p": 0.0002},
         "giua_so_trong": {"uoc_luong": 2.6, "ci_95": [2.0, 3.4], "p": 0.0003},
         "tien_xu_ly": {"trong_cum": {"so_cum": 40, "so_cum_co_thay_doi": 39}}}
    van = "\n".join(G7._khoi_bs_thu_tu(b, {"dac_ta_phan_tich": {"cau_hinh": CH}}, "G6"))
    assert "| Người trong cùng một cụm | 0.741" in van and "| Trung bình của cụm này so với cụm khác | 1.93" in van
    assert "mỗi 15 đơn vị `cho`" in van and "các cụm `bs`" in van and "39 trên 40 cụm" in van


def test_kich_ban_r_tach_dung_hai_phan():
    """Máy không có R vẫn giữ được phép tách: hai dòng thi hành của kịch bản R."""
    dong = [x.strip() for x in CNR.kich_ban_bo_sung("thu_tu").splitlines()]
    assert "dm$.giua <- stats::ave(xs, dm[[CH$cum]])" in dong and "dm$.trong <- xs - dm$.giua" in dong


# ─────────────────────────────── chạy R thật ───────────────────────────────
@can_r
def test_khu_duoc_nhieu_theo_cum_va_khop_cach_tinh_tay(tmp_path):
    df = _bo()
    tach = _r(CH, df, tmp_path / "a")
    thuong = _r(dict(CH, bien_the="thuong"), df, tmp_path / "b")
    trong, chung = (math.log(x) for x in (tach["x_trong_cum"]["uoc_luong"], thuong["x"]["cho"]["uoc_luong"]))
    assert abs(trong - BETA) < 0.08        # phần trong cụm tìm lại hệ số thật
    assert chung - BETA > 0.15             # mô hình thường lệch về phía không liên quan vì nhiễu theo bác sĩ
    assert tach["giua_so_trong"]["p"] < 0.001
    # cách tính tay: tự tạo hai cột ở pandas rồi chạy mô hình thường
    tay = df.assign(giua=df.groupby("bs")["cho"].transform("mean") / 15)
    tay["cho"] = tay["cho"] - tay["giua"] * 15
    m = _r(dict(CH, bien_the="thuong", covariates=["giua", "tuoi"]), tay, tmp_path / "c")
    for k in ("uoc_luong", "p"):
        assert tach["x_trong_cum"][k] == pytest.approx(m["x"]["cho"][k], rel=1e-5, abs=1e-9)
    assert tach["x_trong_cum"]["ci_95"] == pytest.approx(m["x"]["cho"]["ci_95"], rel=1e-5)
    m2 = _r(dict(CH, bien_the="thuong", x="giua", x_don_vi=1, covariates=["cho", "tuoi"]), tay, tmp_path / "d")
    assert tach["x_giua_cum"]["uoc_luong"] == pytest.approx(m2["x"]["giua"]["uoc_luong"], rel=1e-5)
