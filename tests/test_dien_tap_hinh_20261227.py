# -*- coding: utf-8 -*-
"""Hình của khâu phân tích, soi bằng mắt khi chạy thử trọn một đề tài cắt ngang trên dữ liệu giả (27/12/2026).

Hình đếm cả người đã loại, đường cong vẽ sai thước đo, chín hình trùng nhau, sơ đồ luồng rộng gấp ba trang giấy, nhãn
dài 900 ký tự. Dữ liệu tự đặt, không PII. Cần bác sĩ kiểm chứng."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
sm = pytest.importorskip("statsmodels.api")
st = pytest.importorskip("scipy.stats")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import bieu_do_bao_cao as BB  # noqa: E402
import bieu_do_hoi_quy as HQ  # noqa: E402
import hinh_g6 as HG  # noqa: E402


@pytest.fixture(scope="module")
def df():
    r = np.random.default_rng(27122026)
    n = 260
    tuoi, bs = r.normal(60, 11, n).round(0), r.integers(0, 12, n)
    y = (r.random(n) < np.clip(0.25 + 0.006 * (tuoi - 60) + 0.12 * (bs % 3 == 0), 0.02, 0.95)).astype(int)
    d = pd.DataFrame({"y": y, "tuoi": tuoi, "sc": r.normal(0, 1, n), "bs": bs.astype(float), "du": 1})
    d.loc[d.index[220:], ["y", "tuoi", "sc", "bs", "du"]] = [np.nan, np.nan, np.nan, np.nan, 0]  # 40 người bị loại
    return d


def _nap(d):
    return lambda _study, can, loc: (d.query(loc) if loc else d)[[c for c in dict.fromkeys(can)]].copy()


# ───────────────────────── đường cong liều–đáp ứng ─────────────────────────
def test_spline_poisson_khop_glm_va_tinh_theo_cum(df):
    d = df[df.du == 1]
    x, y, cum = d.tuoi.to_numpy(), d.y.astype(int).to_numpy(), d.bs.tolist()
    don, theo_cum = HQ.spline(x, y, poisson=True), HQ.spline(x, y, poisson=True, cum=cum)
    assert don["uoc_luong"] == pytest.approx(theo_cum["uoc_luong"])
    assert don["tri_toi_han"] == pytest.approx(1.959964, abs=1e-5)
    assert theo_cum["tri_toi_han"] == pytest.approx(st.t.ppf(0.975, len(set(cum)) - 1))
    X = np.column_stack([np.ones(len(x)), HQ.co_so_rcs(x, don["nut"])])
    m = sm.GLM(y, X, family=sm.families.Poisson()).fit(cov_type="HC0")
    assert don["he_so"] == pytest.approx(list(m.params), rel=1e-6)
    odds = HQ.spline(x, y)  # tỷ số chênh xa 1 hơn tỷ số tỷ lệ: hai thước đo không được lẫn
    assert max(odds["uoc_luong"]) > max(don["uoc_luong"]) > 1
    lo, hi = HQ.du_doan_spline(theo_cum, [40, 80], ktc=True)[1:]
    assert all(a < b for a, b in zip(lo, hi))


def test_spline_mot_cum_thi_tu_choi(df):
    d = df[df.du == 1]
    with pytest.raises(HQ.LoiBieuDo, match="hai cụm"):
        HQ.spline(d.tuoi.to_numpy(), d.y.astype(int).to_numpy(), poisson=True, cum=[1] * len(d))


def _pt(vai="chinh", **ts):
    return {"id": "MT", "vai": vai, "tham_so": {"outcome": "y", "group": "tuoi", "covariates": ["sc"], "loc": "du == 1",
                                                "outcome_type": "poisson_pr", "cot_cum": "bs", **ts}}


@pytest.mark.parametrize("thiet_ke, kieu, do", [("cross_sectional", "poisson_pr", "PR"), ("cohort", "poisson_pr", "RR"),
                                                ("cross_sectional", "binary", "OR")])
def test_hinh_duong_cong_cung_thuoc_do_va_cung_sai_so_voi_bang(df, tmp_path, thiet_ke, kieu, do):
    ra = HG.hinh_cua_phan_tich("x", _pt(outcome_type=kieu), tmp_path, _nap(df), "vi", thiet_ke, None)
    s = json.loads(next(tmp_path.glob("*spline*.json")).read_text(encoding="utf-8"))
    assert [h["loai"] for h in ra] == ["spline"] and s["thuoc_do"] == do and s["n"] == 220
    assert s["tri_toi_han"] == pytest.approx(st.t.ppf(0.975, 11))
    d = df[df.du == 1]
    mong = HQ.spline(d.tuoi.to_numpy(), d.y.astype(int).to_numpy(), d[["sc"]].to_numpy(), poisson=do != "OR",
                     cum=d.bs.tolist())
    for k in ("uoc_luong", "duoi", "tren"):
        assert s[k] == pytest.approx(mong[k], rel=1e-6), k  # đúng mô hình, đúng khoảng, không chỉ đúng tên trục


def test_nguoi_thieu_ma_cum_la_mot_cum_rieng_nhu_luot_g6(df, tmp_path):
    d = df.copy()
    d.loc[d.index[:4], "bs"] = np.nan
    HG.hinh_cua_phan_tich("x", _pt(), tmp_path, _nap(d), "vi", "cross_sectional", None)
    s = json.loads(next(tmp_path.glob("*spline*.json")).read_text(encoding="utf-8"))
    assert s["n"] == 220 and s["tri_toi_han"] == pytest.approx(st.t.ppf(0.975, 12 + 4 - 1))


def test_khong_ve_duong_cong_khi_moi_bien_ngang_hang(df, tmp_path):
    ra = HG.hinh_cua_phan_tich("x", _pt("phu", quy_tac_epv={"nguong": 10}), tmp_path, _nap(df), "vi",
                               "cross_sectional", None)
    assert [h["trang_thai"] for h in ra] == ["KHONG_CAN"] and "không biến nào là phơi nhiễm chính" in ra[0]["ly_do"]
    assert not list(tmp_path.glob("*.png"))


@pytest.mark.parametrize("ts, ve", [
    ({}, False),                                                    # chỉ dịch giá trị gán: đúng đường cong đã vẽ
    ({"covariates": [], "hiep_bien_phan_loai": []}, True),          # đổi biến điều chỉnh
    ({"group": "sc", "covariates": ["tuoi"]}, True),                # đổi phơi nhiễm
    ({"loc": "du == 1 and tuoi >= 50"}, True)])                     # đổi người
def test_do_nhay_chi_bo_duong_cong_khi_trung_dung_hinh_da_ve(df, tmp_path, ts, ve):
    """Độ nhạy đổi người, biến hay phơi nhiễm có câu hỏi riêng nên vẫn cần đường cong của nó."""
    pt = [_pt(), {**_pt("do_nhay", **ts), "id": "DN"}]
    kq = HG.sinh("x", tmp_path, pt, None, "cross_sectional", nap=_nap(df))
    dn = [h for h in kq["hinh"] if h.get("id") == "DN"]
    assert [h.get("loai") == "spline" and h["trang_thai"] == "DA_VE" for h in dn] == [ve]
    assert ve or "trùng hình của phân tích «MT»" in dn[0]["ly_do"]


def test_phan_tich_chinh_luon_co_hinh_du_dung_sau_do_nhay(df, tmp_path):
    kq = HG.sinh("x", tmp_path, [{**_pt("do_nhay"), "id": "DN"}, _pt()], None, "cross_sectional", nap=_nap(df))
    # 30/12/2026: hai tệp giống nhau từng byte thì chỉ giữ hình của phân tích chính
    assert [(h["id"], h["trang_thai"]) for h in kq["hinh"] if h.get("loai") == "spline"] == [("DN", "KHONG_CAN"),
                                                                                            ("MT", "DA_VE")]


# ───────────────────────── hình dữ liệu thiếu ─────────────────────────
def test_hinh_du_lieu_thieu_chi_dem_nguoi_cua_phan_tich_chinh(df, tmp_path):
    """40 người bị loại trống mọi cột; hình từng in «thiếu 15,4%» ở mọi biến, kể cả kết cục mà mẫu không ai thiếu."""
    pt = _pt(quy_tac_epv={"nguong": 10})
    kq = HG.sinh("x", tmp_path, [pt], None, "cross_sectional", nap=_nap(df))
    assert [h["trang_thai"] for h in kq["hinh"] if h.get("loai") == "thieu"] == ["KHONG_CAN"]
    d = df.copy()
    d.loc[d.index[:11], "sc"] = np.nan
    kq = HG.sinh("x", tmp_path, [pt], None, "cross_sectional", nap=_nap(d))
    tep = next(h for h in kq["hinh"] if h.get("loai") == "thieu")["tep"]
    so = set(re.findall(r"\d+", (tmp_path / tep).with_suffix(".json").read_text(encoding="utf-8")))
    assert "11" in so and not so & {"40", "51"}


# ───────────────────────── nhãn trên hình rừng ─────────────────────────
def test_ten_phan_tich_tren_hinh_khong_chep_ca_dieu_khoan_sap():
    gon = "Mô hình của mục tiêu 3 trên ca đủ dữ liệu"
    dai = f"{gon}; " + "điều khoản chi tiết của kế hoạch phân tích, " * 20
    assert len(dai) > 800 and HG._ten_phan_tich(dai, {}) == gon


@pytest.mark.parametrize("nhan, ten, dv", [
    ("Tuổi (năm) tại lượt khám đầu", "Tuổi tại lượt khám đầu", "năm"),
    ("Chỉ số khối (kg/m²)", "Chỉ số khối", "kg/m²"),
    ("Huyết áp (tâm thu)", "Huyết áp (tâm thu)", "đơn vị"), ("Điểm số", "Điểm số", "đơn vị")])
def test_don_vi_cua_phoi_nhiem_tach_khoi_nhan(nhan, ten, dv):
    assert HG._don_vi_cua_nhan(nhan) == (ten, dv)


def test_phoi_nhiem_chung_neu_mot_lan_o_ten_hinh():
    x = {"uoc_luong": {"don_vi_phoi_nhiem": 10}}
    chu = HG._moi_don_vi(x, "Tuổi (năm) tại lượt khám đầu")
    assert chu == " (tuổi tại lượt khám đầu, mỗi 10 năm)" and HG._moi_don_vi(x) == " (mỗi 10 đơn vị)"
    ds = [{"uoc_luong": {"a": 1}, "don_vi_chu": chu}] * 2
    assert HG._phoi_nhiem_chung(ds) == chu and HG._phoi_nhiem_chung([*ds, {"don_vi_chu": ""}]) == chu
    assert HG._phoi_nhiem_chung([*ds, {"uoc_luong": {"a": 1}, "don_vi_chu": ""}]) == ""
    bang = [{"muc": "Phân tích phụ", "mo_hinh": "Hiệu chỉnh"}, {"muc": "Độ nhạy", "mo_hinh": "Hiệu chỉnh"}]
    assert HG._chu_thich_uoc_luong("PR", bang, chu).endswith(
        "hiệu chỉnh của tuổi tại lượt khám đầu, mỗi 10 năm, khoảng tin cậy 95%: phân tích phụ và phân tích độ nhạy")


@pytest.mark.parametrize("nhom_2, chung", [("tuoi", True), ("sc", False)])
def test_hinh_rung_noi_phoi_nhiem_o_ten_hinh_hoac_o_tung_dong(df, tmp_path, monkeypatch, nhom_2, chung):
    """Nối dây: mọi phân tích cùng một phơi nhiễm thì tên hình nói, khác nhau thì từng dòng nói."""
    nhan = {"tuoi": {"nhan": "Tuổi (năm) lúc khám"}, "sc": {"nhan": "Điểm S"}}
    monkeypatch.setattr(HG, "_nhan_de_tai", lambda *_a: nhan)
    goi = []
    monkeypatch.setattr(HQ, "ve_forest_uoc_luong", lambda bang, *_a, **_k: goi.append(bang))
    pt = [_pt("phu", quy_tac_epv={"nguong": 10}),
          {**_pt("do_nhay", group=nhom_2, covariates=[], quy_tac_epv={"nguong": 10}), "id": "DN"}]
    cm = {"phan_tich": [{"id": p["id"], "vai": p["vai"], "mo_ta": f"Mô hình {p['id']}", "uoc_luong": {
        "don_vi_phoi_nhiem": 10, "poisson_pr": {"PR_adj": 1.1, "CI_95": [1.0, 1.2], "p": 0.04}}} for p in pt]}
    kq = HG.sinh("x", tmp_path, pt, cm, "cross_sectional", nap=_nap(df))
    ten = next(h["mo_ta"] for h in kq["hinh"] if h["loai"] == "forest-uoc-luong")
    assert ("của tuổi lúc khám, mỗi 10 năm" in ten) is chung
    assert goi[0][0]["bien"] == "Phân tích phụ"  # 30/12/2026: vai là tiêu đề, tên phân tích là hàng
    assert goi[0][0]["muc"] == "Mô hình MT" + ("" if chung else " (tuổi lúc khám, mỗi 10 năm)")


@pytest.mark.parametrize("nhan, gon", [
    ("KẾT CỤC CHÍNH — được xét nghiệm đủ trong năm", "Được xét nghiệm đủ trong năm"),
    ("Tuổi — tính tại lượt khám đầu", "Tuổi — tính tại lượt khám đầu"),
    ("BMI: chỉ số khối cơ thể", "BMI: chỉ số khối cơ thể")])
def test_vai_viet_hoa_dung_dau_nhan_khong_len_hinh(nhan, gon):
    assert HG.bo_nhan_vai(nhan) == gon


def test_hinh_co_y_khong_ve_khong_bi_ghi_la_loi():
    md = HG.md_bieu_do({"dem": {"DA_VE": 1, "LOI": 1}, "hinh": [
        {"id": "A", "trang_thai": "DA_VE", "mo_ta": "hình A"}, {"id": "B", "trang_thai": "KHONG_CAN", "ly_do": "trùng"},
        {"id": "C", "trang_thai": "CHUA_DU_SO", "ly_do": "chờ khoá"},
        {"id": "D", "trang_thai": "LOI", "ly_do": "hỏng"}]})
    hang = [d.removesuffix(" |") for d in md.split("\n") if re.match(r"\| [A-D] ", d)]
    assert [d.rsplit("| ", 1)[1] for d in hang] == ["hình A", "không vẽ: trùng", "chờ số: chờ khoá", "LỖI: hỏng"]


# ───────────────────────── sơ đồ luồng ─────────────────────────
def _luong(dai: bool):
    keo = " theo tiêu chuẩn đã ghi trong đề cương được duyệt của nghiên cứu này" if dai else ""
    dong = [{"buoc": f"Người bệnh trong khung mẫu{keo}", "n": "500", "loai": "chinh"},
            {"buoc": f"Bị loại{keo}", "n": "214", "loai": "loai",
             "ly_do": f"Chỉ có một lượt khám{keo}: 200; Lọc máu hoặc ghép thận{keo}: 14"},
            {"buoc": f"Đưa vào phân tích{keo}", "n": "286", "loai": "chinh"}]
    k = BB.kiem_so_hoc_luong(dong)
    assert k["loi"] == []
    return k


def test_so_do_luong_rong_qua_thi_ngat_dong_cho_vua_trang_giay():
    k = _luong(True)
    dt = BB.dan_trang_luong(k)
    trai, phai = min(h["x"] - h["w"] / 2 for h in dt["hop"]), max(h["x"] + h["w"] / 2 for h in dt["hop"])
    assert trai >= 0 and phai <= BB.RONG_TOI_DA + 0.4 and phai - trai <= BB.RONG_TOI_DA + 1e-6
    chu = "\n".join(h["chu"] for h in dt["hop"])
    assert all(x in chu for x in ("(n = 500)", "(n = 214)", "(n = 200)", "(n = 14)", "(n = 286)"))  # không bị tách đôi
    lien = " ".join(chu.replace("• ", "").split())
    for b in k["nhanh"][""]:
        assert b["buoc"] in lien and all(x["ly_do"] in lien for x in b["ly_do"])  # ngắt dòng, không cắt chữ
    hai = sorted((h for h in dt["hop"]), key=lambda h: -h["y"])
    assert all(a["y"] - a["h"] >= b["y"] - 1e-6 for a, b in zip(hai, hai[1:]) if a["trai"] == b["trai"])


def test_so_do_luong_vua_trang_thi_giu_mot_dong_moi_y():
    dt = BB.dan_trang_luong(_luong(False))
    assert sorted(h["chu"].count("\n") for h in dt["hop"]) == [0, 0, 2]


def test_hinh_hieu_chuan_ve_dung_mo_hinh_da_chay(tmp_path, monkeypatch):
    """Quy tắc của kế hoạch phân tích đã bỏ một biến thì đường hiệu chuẩn vẽ mô hình không có biến đó, như bảng."""
    import bieu_do_chan_doan as CDB
    import phan_tich_sap_bo_sung as PSB
    r = np.random.default_rng(4)
    df = pd.DataFrame({"y": r.integers(0, 2, 200), "tuoi": r.integers(20, 80, 200), "gioi": r.integers(0, 2, 200),
                       "hen": np.where(np.arange(200) % 20 == 0, 1, 2)})
    ve: dict = {}
    monkeypatch.setattr(CDB, "ve_hieu_chuan", lambda y, p, *_a, **_k: ve.update(p=p))
    gon = {"outcome": "y", "bien": ["tuoi", "gioi"]}
    ch = gon | {"bien": ["tuoi", "gioi", "hen"], "bien_thua": {"bien": ["hen"], "toi_thieu": 20}}
    pt = {"id": "KD", "vai": "phu", "tham_so": {"loai_bo_sung": "chan_doan_logistic", "cau_hinh": ch}}
    HG.hinh_cua_phan_tich("x", pt, tmp_path, _nap(df))
    mh = PSB.khop_logistic_chan_doan(df, gon)
    assert ve["p"] == pytest.approx(np.asarray(mh["khop"](mh["X"])[0].predict()), abs=1e-9)
    pt["tham_so"]["cau_hinh"] = gon | {"quy_tac_epv": {"nguong": 10, "buoc": [{"bo": ["gioi"]}], "san_it_hon": 500}}
    khong = HG.hinh_cua_phan_tich("x", pt, tmp_path, _nap(df))
    assert [h["trang_thai"] for h in khong] == ["KHONG_CAN"] and "dưới mức 500" in khong[0]["ly_do"]
