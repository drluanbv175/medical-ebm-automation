"""Tỷ số chênh theo TỪNG NGƯỠNG luôn trình bày kèm mô hình thứ tự, không phụ thuộc kiểm định Brant (26/12/2026).

Vì sao: kế hoạch phân tích có thể định trước hai kiểu xử lý khác nhau cho giả định tỷ lệ odds: (a) Brant bác bỏ thì ĐỔI
sang mô hình từng phần (`partial_po`, đã có), (b) giữ kiểm định của mô hình chính BẤT KỂ Brant và luôn báo tỷ số chênh
theo từng ngưỡng (Long 2025, PMID 40997285). Kiểu (b) trước đây không chạy được, còn kế hoạch viết cả hai kiểu thì không
chốt nào hỏi luật nào quyết định kết luận.

Test khoá: khớp R `ordinal::clm(nominal = ~ g)`; khoảng tin cậy bootstrap lấy lại cả cụm; quá 5% lần lặp hỏng thì không
báo; bộ đọc SAP phân biệt hai kiểu; đặc tả ↔ SAP hai chiều; G6-AUTO-15; số của mô hình chính không đổi; câu trong bản
thảo.
Dữ liệu tổng hợp, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chay_sap_g6 as CS  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import mo_hinh_po_tung_phan as M  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
from test_mo_hinh_po_tung_phan_20261207 import R_GAMMA, R_SE_GAMMA, _du_lieu  # noqa: E402 — số ghim từ R


@pytest.fixture(scope="module")
def d():
    return _du_lieu()


def _X(d):
    return d[["g", "tuoi"]].astype(float)


def _theo_cum(hat=5, G=24, m=20):
    """Phơi nhiễm và kết cục cùng dao động theo cụm: khoảng tin cậy coi người bệnh độc lập sẽ hẹp giả."""
    r = np.random.default_rng(hat)
    x = np.repeat(r.normal(size=G), m) + r.normal(scale=.3, size=G * m)
    z = .5 * x + np.repeat(r.normal(scale=1.6, size=G), m) + r.logistic(size=G * m)
    return pd.DataFrame({"y": np.digitize(z, [-1.5, 0, 1.5]) + 1, "x": x, "cum": np.repeat(np.arange(G), m)})


# ───────────────────────────────── số ─────────────────────────────────
def test_khop_r_clm_nominal(d):
    k = M.tung_nguong(d["y"], _X(d), ["g"])
    (g,) = k["results"]
    assert [t["nguong"] for t in g["theo_nguong"]] == ["Y > 1", "Y > 2", "Y > 3"]
    for t, b, se in zip(g["theo_nguong"], R_GAMMA, R_SE_GAMMA, strict=True):
        assert t["OR"] == pytest.approx(np.exp(b), abs=1e-3)
        assert t["CI_95"] == pytest.approx([np.exp(b - 1.959964 * se), np.exp(b + 1.959964 * se)], abs=2e-3)
    assert g["wald_bang_nhau"]["p"] < .001 and M.khac_nhau_theo_nguong(k)
    assert not M.khac_nhau_theo_nguong({"error": "x", "results": k["results"]})


def test_ktc_theo_cum_rong_hon_va_lap_lai_duoc():
    c = _theo_cum()
    mot = M.tung_nguong(c["y"], c[["x"]], ["x"], so_lap=300, hat_giong=9)
    cum = M.tung_nguong(c["y"], c[["x"]], ["x"], cum=list(c["cum"]), so_lap=300, hat_giong=9)
    lai = M.tung_nguong(c["y"], c[["x"]], ["x"], cum=list(c["cum"]), so_lap=300, hat_giong=9)
    assert cum == lai and (cum["ktc"]["cach"], cum["ktc"]["so_cum"], cum["ktc"]["so_lap"]) == ("bootstrap_cum", 24, 300)
    assert mot["ktc"]["cach"] == "bootstrap"

    def rong(k):
        return np.mean([np.log(t["CI_95"][1] / t["CI_95"][0]) for t in k["results"][0]["theo_nguong"]])

    assert rong(cum) > 1.3 * rong(mot)
    # sai số vững theo cụm (không khai số lần lặp) cùng cỡ với bootstrap theo cụm
    sandwich = M.tung_nguong(c["y"], c[["x"]], ["x"], cum=list(c["cum"]))
    assert sandwich["ktc"]["cach"] == "cluster" and .7 < rong(sandwich) / rong(cum) < 1.4


def test_lan_lap_hong_qua_5_phan_tram_thi_khong_bao():
    c = _theo_cum()
    c.loc[:, "y"] = c["y"].clip(upper=3)
    c.loc[[3, 7], "y"] = 4  # mức cao nhất chỉ có hai người ở một cụm: nhiều mẫu lặp vắng mức này
    k = M.tung_nguong(c["y"], c[["x"]], ["x"], cum=list(c["cum"]), so_lap=200, hat_giong=1)
    # 29/12/2026 (rà thống kê C1a): SAP chỉ bỏ KHOẢNG TIN CẬY — ước lượng điểm và Wald (quyết cách diễn giải) vẫn báo
    assert "error" not in k and "lần lặp bootstrap không khớp được" in k["ktc"]["khong_bao_ktc"]
    (r,) = k["results"]
    assert all(t["CI_95"] is None and t["OR"] > 0 for t in r["theo_nguong"]) and r["wald_bang_nhau"]["p"] >= 0
    du = M.tung_nguong(c["y"], c[["x"]], ["x"], cum=list(c["cum"]))  # cùng ước lượng điểm khi không lặp
    assert [t["OR"] for t in r["theo_nguong"]] == [t["OR"] for t in du["results"][0]["theo_nguong"]]
    assert "KTC không báo" in "\n".join(M.dong_tung_nguong(k))
    assert "không báo" in "\n".join(G7._khoi_or_tung_nguong_g7(k, ""))
    assert M.khac_nhau_theo_nguong(k) == (r["wald_bang_nhau"]["p"] < .05)


@pytest.mark.parametrize("sua, mau", [
    (lambda c: (c["y"].clip(upper=2), None), "≥ 3 mức"),
    (lambda c: (c["y"], [1] * len(c)), "chỉ có 1 giá trị")])
def test_khong_du_dieu_kien_thi_loi(sua, mau):
    c = _theo_cum()
    y, cum = sua(c)
    assert mau in M.tung_nguong(y, c[["x"]], ["x"], cum=cum)["error"]


def test_mo_hinh_chinh_khong_doi_so_khi_bao_kem(d):
    khong = RSA.ordinal_model(d, "y", "g", ["tuoi"], "cum")
    co = RSA.ordinal_model(d, "y", "g", ["tuoi"], "cum", or_tung_nguong={"so_lap": 200, "hat_giong": 3})
    kem = co.pop("or_tung_nguong")
    assert co == khong and kem["bien"] == ["g"] and kem["ktc"]["so_lap"] == 200
    assert "TỶ SỐ CHÊNH THEO TỪNG NGƯỠNG" in RSA.format_ordinal_text(co | {"or_tung_nguong": kem})


# ───────────────────────────────── bộ đọc kế hoạch phân tích ─────────────────────────────────
def _ma(o_gia_dinh: str) -> list:
    return HD.rut_noi_dung("# SAP\n\n### §5 PHÂN TÍCH\n\n- **Giả định:** " + o_gia_dinh + "\n")["gia_dinh"]["xu_ly"]


@pytest.mark.parametrize("cau, ma", [
    ("Dù Brant ra sao, luôn trình bày kèm tỷ số chênh theo từng ngưỡng bằng mô hình tỷ lệ odds từng phần, KTC "
     "bootstrap 1.000 lần.", {"or_tung_nguong"}),
    ("tỷ số chênh theo từng ngưỡng luôn được báo kèm.", {"or_tung_nguong"}),
    ("Brant bác bỏ thì chuyển sang mô hình tỷ lệ odds từng phần.", {"partial_po"}),
    ("vi phạm thì báo OR theo từng ngưỡng.", set()),
    ("Brant bác bỏ thì chuyển sang mô hình tỷ lệ odds từng phần; luôn báo tỷ số chênh theo từng ngưỡng.",
     {"or_tung_nguong", "partial_po"})])
def test_bo_doc_phan_biet_hai_kieu_xu_ly(cau, ma):
    assert {x for x in _ma(cau) if x in ("or_tung_nguong", "partial_po")} == ma


# ───────────────────────────────── đặc tả ↔ kế hoạch ─────────────────────────────────
def _ds(vai="chinh", **ts):
    return [{"id": "M", "vai": vai, "tham_so": {"outcome": "y", "group": "g", "outcome_type": "ordinal", **ts}}]


def _sap(*ma, nguyen_van=""):
    return {"noi_dung": {"gia_dinh": {"xu_ly": list(ma), "o_trong": False, "nguyen_van": nguyen_van}}}


LAP = "luôn báo tỷ số chênh theo từng ngưỡng, KTC bootstrap 1.000 lần"


@pytest.mark.parametrize("ds, sap, mau", [
    (_ds(), _sap("or_tung_nguong"), "đòi LUÔN trình bày"),
    (_ds(xu_ly_gia_dinh=["or_tung_nguong"]), _sap(), "không định trước"),
    (_ds(xu_ly_gia_dinh=["or_tung_nguong"]), _sap("or_tung_nguong", nguyen_van=LAP), "bootstrap 1000 lần"),
    (_ds(xu_ly_gia_dinh=["or_tung_nguong"], so_lap_nguong=500), _sap("or_tung_nguong", nguyen_van=LAP),
     "so_lap_nguong = 500"),
    (_ds(so_lap_nguong=500), _sap(), "chỉ có nghĩa khi khai"),
    (_ds(xu_ly_gia_dinh=["or_tung_nguong", "partial_po"]), _sap("or_tung_nguong", "partial_po"), "HAI luật")])
def test_dac_ta_lech_ke_hoach_thi_loi(ds, sap, mau):
    assert any(mau in x for x in CS.kiem_xu_ly_gia_dinh_sap(ds, sap))


def test_dac_ta_dung_ke_hoach_thi_sach_va_do_nhay_khong_phai_khai():
    dung = _ds(xu_ly_gia_dinh=["or_tung_nguong"], so_lap_nguong=1000)
    assert CS.kiem_xu_ly_gia_dinh_sap(dung + _ds("do_nhay"), _sap("or_tung_nguong", nguyen_van=LAP)) == []
    doi_so = CS.doi_so_run_stats({"tham_so": dung[0]["tham_so"]})
    assert doi_so[doi_so.index("--xu-ly-gia-dinh") + 1] == "or_tung_nguong"
    assert doi_so[doi_so.index("--so-lap-nguong") + 1] == "1000"
    assert CS._kiem_gia_tri("so_lap_nguong", "nguyen", 100) and not CS._kiem_gia_tri("so_lap_nguong", "nguyen", 1000)


# ───────────────────────────────── cổng G6 và bản thảo ─────────────────────────────────
def _gd(xu_ly):
    return {"co_truong": True, "xu_ly": xu_ly, "o_trong": False, "bien_co_hiem": None}


def test_g6_dat_khi_co_khoi_va_chan_khi_thieu_hoac_loi(d):
    od = RSA.ordinal_model(d, "y", "g", ["tuoi"], or_tung_nguong={})
    k = GD.khoi_tu_sap({"ordinal": od}, _gd(["or_tung_nguong"]))
    (po,) = [x for x in k["kiem"] if x["kiem"] == "ty_le_odds"]
    assert (po["ket_qua"], po["xu_ly_da_chay"], k["dat"]) == ("vi_pham", "or_tung_nguong", True)
    assert GD.khoi_tu_sap({"ordinal": od | {"or_tung_nguong": {"error": "x"}}}, _gd(["or_tung_nguong"]))["dat"] is False
    thieu = {a: b for a, b in od.items() if a != "or_tung_nguong"}
    assert GD.khoi_tu_sap({"ordinal": thieu}, _gd(["or_tung_nguong"]))["dat"] is False


def test_g6_van_doi_khoi_khi_brant_khong_bac_bo():
    od = RSA.ordinal_model(_du_lieu(vi_pham=False, hat=7), "y", "g", ["tuoi"], or_tung_nguong={})
    assert od["brant"]["tong"]["p"] >= .05
    assert GD.khoi_tu_sap({"ordinal": od}, _gd(["or_tung_nguong"]))["dat"] is True
    thieu = {a: b for a, b in od.items() if a != "or_tung_nguong"}
    k = GD.khoi_tu_sap({"ordinal": thieu}, _gd(["or_tung_nguong"]))
    assert k["dat"] is False and any("LUÔN trình bày" in x for x in k["loi"])


def test_ban_thao_in_bang_theo_nguong_va_noi_ro_kiem_dinh_chinh(d):
    od = RSA.ordinal_model(d, "y", "g", ["tuoi"], or_tung_nguong={"so_lap": 200, "hat_giong": 3})
    s = "\n".join(G7._khoi_uoc_luong_g6({"ordinal": od}, "G6_analysis_summary.json"))
    assert "| `g` | Y > 1 |" in s and "không phụ thuộc kiểm định Brant" in s
    assert "giá trị trung bình qua các ngưỡng" in s and "Kiểm định của phân tích chính là tỷ số chênh chung" in s
    loi = "\n".join(G7._khoi_or_tung_nguong_g7({"error": "không hội tụ"}, "[N]"))
    assert "[CẦN THỐNG KÊ VIÊN — G6 báo lỗi: không hội tụ" in loi
    assert G7._khoi_or_tung_nguong_g7(None, "[N]") == []


def test_phia_r_cung_luat_qua_5_phan_tram_chi_bo_ktc():
    """29/12/2026: bản R (`cau_noi_r.R_PPO`) phải áp cùng luật — quá 5% lần lặp hỏng thì ci_95 rỗng, OR vẫn báo; trước
    đó R tính KTC trên các lần còn lại (chọn lọc). Khớp DÒNG THI HÀNH, không khớp chú thích."""
    import cau_noi_r as CNR  # noqa: PLC0415

    dong = [x.strip() for x in CNR.R_PPO.splitlines() if x.strip() and not x.strip().startswith("#")]
    assert "qua_hong <- hong > 0.05 * CH$so_lap" in dong
    assert any(x.startswith("if (qua_hong) return(list(or = exp(goc_uoc[[t]]), ci_95 = NULL") for x in dong)
