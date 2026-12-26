"""Hai phép phân tích bổ sung mà kế hoạch phân tích hứa nhưng G6 chưa chạy được (26/12/2026):

  • `tuong_quan` khai `cum` ⇒ khoảng tin cậy bootstrap lấy lại cả cụm và không báo p. Fisher z coi các người bệnh là độc
    lập: đo trên dữ liệu giả 25 cụm × 15 người, độ phủ của khoảng 95% chỉ đạt 86% (bootstrap theo cụm: 92%);
  • `chan_doan_logistic` ⇒ Box–Tidwell từng biến liên tục và hiệu chuẩn trên chính mẫu phân tích, chỉ để báo cáo.

Giá trị p ghim từ R 4.x: `glm(y ~ x + t + factor(g) + I(x1*log(x1)))` và `sandwich::vcovCL(type = "HC1")` + t(G − 1).
Dữ liệu tổng hợp, không PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
stats = pytest.importorskip("scipy.stats")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402
import nhom_nhieu_muc as NM  # noqa: E402
import phan_tich_sap_bo_sung as P  # noqa: E402
import run_g7_auto as G7  # noqa: E402
from test_phan_tich_sap_bo_sung_20261122 import (  # noqa: E402 — khung chạy trọn vòng
    _SC4,
    CHINH,
    _dac_ta,
    _de_tai,
    _vao_tien_trinh,
)


# ───────────────────────────────── tương quan theo cụm ─────────────────────────────────
def _cap(hat=11, G=24, m=15):
    r = np.random.default_rng(hat)
    c = np.repeat(np.arange(G), m)
    chung = r.normal(size=G)[c]
    return pd.DataFrame({"a": chung + r.normal(size=G * m), "b": chung + r.normal(size=G * m),
                         "k": [f"K{i:02d}" for i in c]})


def test_tuong_quan_theo_cum_cung_uoc_luong_ktc_rong_hon_khong_p():
    d = _cap()
    thuong, cum = P.tuong_quan(d, "a", "b"), P.tuong_quan(d, "a", "b", "k", 400, 7)
    assert cum == P.tuong_quan(d, "a", "b", "k", 400, 7)
    assert cum["spearman"]["rho"] == pytest.approx(stats.spearmanr(d["a"], d["b"])[0], abs=1e-12)
    assert cum["pearson"]["r"] == pytest.approx(stats.pearsonr(d["a"], d["b"])[0], abs=1e-12)
    for o in ("spearman", "pearson"):
        assert cum[o]["p"] is None and "cả cụm «k»" in cum[o]["cach_ktc"]
        assert np.ptp(cum[o]["ci_95"]) > 1.3 * np.ptp(thuong[o]["ci_95"])
    assert cum["bootstrap"] | {} == {"cum": "k", "so_cum": 24, "so_lap": 400, "hat_giong": 7, "dung": 400, "hong": 0}
    assert thuong["spearman"]["p"] < .001 and "bootstrap" not in thuong


def test_nguoi_thieu_ma_cum_theo_dung_quy_tac_dinh_truoc():
    d = _cap()
    d.loc[:4, "k"] = None
    bo = P.tuong_quan(d, "a", "b", "k", 200)
    rieng = P.tuong_quan(d, "a", "b", "k", 200, 1, {"thieu_ma": "cum_rieng"})
    assert (bo["n"], bo["bootstrap"]["so_cum"]) == (355, 24) and (rieng["n"], rieng["bootstrap"]["so_cum"]) == (360, 29)
    # ít cụm hơn ngưỡng của kế hoạch ⇒ lấy lại từng người, câu quy tắc cụm nói đúng cách lấy khoảng tin cậy
    it = P.tuong_quan(d, "a", "b", "k", 200, 1, {"toi_thieu": 50, "thieu_ma": "cum_rieng"})
    assert it["bootstrap"]["cum"] is None and "từng người" in it["spearman"]["cach_ktc"]
    assert "khoảng tin cậy bootstrap bách phân vị, mỗi lần lấy lại từng người" in P.dong_quy_tac_cum(it["quy_tac_cum"])


@pytest.mark.parametrize("sua, mau", [
    (lambda d: d.assign(k="K1"), "dưới 2 cụm"),
    (lambda d: d.assign(b=(d["k"] == "K03").astype(float)), "lần lặp không tính được")])
def test_khong_uoc_luong_duoc_thi_noi_ly_do_khong_bao_khoang(sua, mau):
    kq = P.tuong_quan(sua(_cap()), "a", "b", "k", 200)
    assert mau in kq["bootstrap"]["ly_do_khong_ktc"] and kq["spearman"]["ci_95"] is None
    s = G7._khoi_bs_tuong_quan(kq, {"dac_ta_phan_tich": {"cau_hinh": {"x": "a", "y": "b"}}}, "G6_X")[0]
    assert "Không báo khoảng tin cậy" in s and "95% CI" not in s and "[CẦN" not in s.replace(G7.NHAN_DOI_CHIEU_G6, "")


@pytest.mark.parametrize("ch, mau", [
    ({"so_lap": 500}, "chỉ dùng kèm cum"), ({"hat_giong": 5}, "chỉ dùng kèm cum"),
    ({"cum": "k", "so_lap": 100}, "ít nhất 200"), ({"quy_tac_cum": {"thieu_ma": "cum_rieng"}}, "chỉ dùng kèm cum")])
def test_cau_hinh_tuong_quan_sai_bi_bat(ch, mau):
    assert any(mau in x for x in P.kiem_cau_hinh("tuong_quan", {"x": "a", "y": "b", **ch}))
    assert P.kiem_cau_hinh("tuong_quan", {"x": "a", "y": "b", "cum": "k", "so_lap": 1000, "hat_giong": 5}) == []


def _sap(*dong):
    return {"noi_dung": {"muc": {"5": {"dong": list(dong)}}}}


CUM = "- Sai số chuẩn theo cụm `k`; người thiếu mã là một cụm riêng."


def test_sap_doi_khoang_tin_cay_theo_cum_thi_tuong_quan_phai_khai():
    def ds(neo, **ch):
        return [{"id": "TQ", "vai": "phu", "sap_neo": neo, "tham_so": {
            "loai_bo_sung": "tuong_quan", "cau_hinh": {"x": "a", "y": "b", **ch}}}]

    assert CS.cum_sap(_sap(CUM)) == {"cot": "k", "quy_tac": {"thieu_ma": "cum_rieng"}}
    theo = "ρ kèm KTC bootstrap theo cụm"
    dung = {"cum": "k", "quy_tac_cum": {"thieu_ma": "cum_rieng"}}
    assert any("lệch SAP" in x for x in CS.kiem_cum_sap(ds(theo), _sap(CUM)))
    assert any("quy tắc cụm của SAP" in x for x in CS.kiem_cum_sap(ds(theo, cum="k"), _sap(CUM)))
    assert any("lệch SAP" in x for x in CS.kiem_cum_sap(ds("ρ kèm KTC Fisher z", cum="khac"), _sap(CUM)))
    assert CS.kiem_cum_sap(ds(theo, **dung), _sap(CUM)) == []
    assert CS.kiem_cum_sap(ds("ρ kèm KTC Fisher z"), _sap(CUM)) == []


def test_ban_thao_noi_ro_cach_lay_khoang_va_vi_sao_khong_co_p():
    tt = {"dac_ta_phan_tich": {"cau_hinh": {"x": "a", "y": "b"}}}
    s = G7._khoi_bs_tuong_quan(P.tuong_quan(_cap(), "a", "b", "k", 400, 7), tt, "G6_X")[0]
    assert "bootstrap bách phân vị 400 lần, mỗi lần lấy lại cả cụm (24 cụm `k`)" in s and "không báo p vì" in s
    assert "p =" not in s and s.count("95% CI") == 2
    cu = G7._khoi_bs_tuong_quan(P.tuong_quan(_cap(), "a", "b"), tt, "G6_X")[0]
    assert cu.count("p <") + cu.count("p =") == 2 and "bootstrap" not in cu


# ───────────────────────────────── chẩn đoán mô hình logistic hai mức ─────────────────────────────────
@pytest.fixture(scope="module")
def d():
    r = np.random.default_rng(3)
    n = 600
    c = r.integers(0, 24, n)
    a = r.normal(0, .5, 24)[c]
    x = np.round(r.gamma(2, 20, n))
    x[:9] = 0
    t, g = r.integers(18, 85, n), r.integers(1, 4, n)
    lp = 1.2 - .02 * x + .00012 * x ** 2 + .01 * (t - 50) + .4 * (g == 2) + a
    y = (r.random(n) < 1 / (1 + np.exp(-lp))).astype(int)
    f = pd.DataFrame({"y": y, "x": x, "t": t, "g": g, "c": [f"K{i:02d}" for i in c]})
    f.loc[:4, "c"] = None
    return f


CH = {"outcome": "y", "bien": ["x", "t", "g"], "phan_loai": ["g"]}


def _p(kq):
    return [z.get("p") for z in kq["tuyen_tinh"]]


def test_box_tidwell_khop_r_doc_lap_va_theo_cum(d):
    k = P.chan_doan_logistic(d, CH)
    assert [(z["bien"], z["cong_them"]) for z in k["tuyen_tinh"]] == [("x", 1), ("t", 0)]
    assert _p(k) == pytest.approx([0.08210297, 0.1722096], abs=1e-6) and (k["n"], k["so_tham_so"]) == (600, 4)
    cum = P.chan_doan_logistic(d, CH | {"cum": "c"})
    assert _p(cum) == pytest.approx([0.1887332, 0.2326619], abs=1e-6) and (cum["n"], cum["so_cum"]) == (595, 24)
    rieng = P.chan_doan_logistic(d, CH | {"cum": "c", "quy_tac_cum": {"thieu_ma": "cum_rieng"}})
    assert (rieng["n"], rieng["so_cum"]) == (600, 29)
    # đổi đơn vị phơi nhiễm không đổi kết luận (biến không có trị 0)
    assert _p(P.chan_doan_logistic(d.assign(t=d["t"] / 10), CH))[1] == pytest.approx(0.1722096, abs=1e-6)


def test_quy_tac_it_cum_dung_sai_so_vung_cap_nguoi_benh_va_mot_cum_thi_khong_co_p(d):
    q = {"toi_thieu": 50, "thieu_ma": "cum_rieng"}
    k = P.chan_doan_logistic(d, CH | {"cum": "c", "quy_tac_cum": q})
    assert k["so_cum"] is None and k["n"] == 600
    assert _p(k)[0] != pytest.approx(_p(P.chan_doan_logistic(d, CH))[0], abs=1e-6)
    luon = {"kieu": "luon_theo_cum", "thieu_ma": "cum_mot_nguoi", "g_toi_thieu_dien_giai": 20, "ty_le_lon_nhat": .5,
            "bien_gan_cum": ["x"]}
    assert P.chan_doan_logistic(d, CH | {"cum": "c", "quy_tac_cum": luon})["so_cum"] == 24
    mot = d.assign(c=np.where(d["c"].isna(), None, "K1"))
    assert _p(P.chan_doan_logistic(mot, CH | {"cum": "c", "quy_tac_cum": luon})) == [None, None]


def test_quan_he_cong_bi_bat_con_tuyen_tinh_thi_khong():
    r = np.random.default_rng(8)
    x = r.uniform(1, 10, 1500)
    cong = (r.random(1500) < 1 / (1 + np.exp(-(3 - .12 * (x - 5) ** 2 * 1.6)))).astype(int)
    thang = (r.random(1500) < 1 / (1 + np.exp(-(-1.5 + .3 * x)))).astype(int)
    ch = {"outcome": "y", "bien": ["x"]}
    assert _p(P.chan_doan_logistic(pd.DataFrame({"y": cong, "x": x}), ch))[0] < .001
    assert _p(P.chan_doan_logistic(pd.DataFrame({"y": thang, "x": x}), ch))[0] > .05


def test_bien_khong_lay_logarit_duoc_thi_noi_ro(d):
    k = P.chan_doan_logistic(d.assign(x=d["x"] - 5, t=(d["t"] > 50).astype(int)), CH | {"lien_tuc": ["x", "t"]})
    assert [z["khong_tinh"] for z in k["tuyen_tinh"]] == ["có trị âm", "dưới ba trị khác nhau"]


def test_hieu_chuan_noi_bo_khong_bao_do_doc_va_chech(d):
    h = P.chan_doan_logistic(d, CH)["hieu_chuan"]
    assert sum(x["n"] for x in h["nhom"]) == 600 and h["so_nhom"] == len(h["nhom"]) == 10
    assert 0 < h["lech_trung_binh"] < h["lech_lon_nhat"] < .3 and not {"do_doc", "citl"} & set(h)
    tb = sum(x["n"] * x["du_bao"] for x in h["nhom"]) / 600  # ước lượng hợp lý cực đại: tổng dự báo = tổng quan sát
    assert tb == pytest.approx(d["y"].mean(), abs=1e-6)


def test_it_bien_co_thi_khong_chay_theo_ke_hoach_hoac_canh_bao(d):
    it = d.iloc[:60]
    k = P.chan_doan_logistic(it, CH | {"nguong_epv": 10})
    assert k["khong_chay"]["ma"] in CS.MA_KHONG_CHAY and "dưới 10 người mỗi tham số" in k["khong_chay"]["ly_do"]
    pt = {"id": "X", "vai": "phu", "tham_so": {"loai_bo_sung": "chan_doan_logistic",
                                              "cau_hinh": CH | {"nguong_epv": 10}}}
    assert CS.nguon_khong_chay(pt) == "chan_doan_logistic.nguong_epv"
    pt["tham_so"]["cau_hinh"] = CH
    assert CS.nguon_khong_chay(pt) == "" and any("kém tin cậy" in x for x in P.chan_doan_logistic(it, CH)["canh_bao"])


@pytest.mark.parametrize("ch, mau", [
    ({"bien": []}, "thiếu «bien»"), ({"phan_loai": ["z"]}, "không có trong mô hình: z"),
    ({"lien_tuc": ["z"]}, "không có trong mô hình: z"), ({"lien_tuc": ["g"]}, "vừa khai phân loại vừa khai liên tục"),
    ({"quy_tac_cum": {"thieu_ma": "cum_rieng"}}, "chỉ dùng kèm cum")])
def test_cau_hinh_chan_doan_sai_bi_bat(ch, mau):
    assert P.kiem_cau_hinh("chan_doan_logistic", CH) == []
    assert any(mau in x for x in P.kiem_cau_hinh("chan_doan_logistic", CH | ch))


def test_dac_ta_phai_lam_phep_ma_sap_neu_va_khai_bien_nhieu_muc():
    hua = _sap("- Nhánh logistic hai mức: Box–Tidwell và biểu đồ hiệu chuẩn.")
    pt = [{"id": "CD", "vai": "phu", "tham_so": {"loai_bo_sung": "chan_doan_logistic", "cau_hinh": CH}}]
    assert "Box–Tidwell" in CS.kiem_box_tidwell_sap([], hua)[0] and CS.kiem_box_tidwell_sap(pt, hua) == []
    assert CS.kiem_box_tidwell_sap([], _sap("- Không dùng phép Box–Tidwell; phi tuyến xét bằng spline.")) == []
    assert CS.kiem_box_tidwell_sap([], _sap("- Spline ba nút.")) == []
    # mô hình có cụm: cột cụm phải đúng kế hoạch, như mọi mô hình hồi quy khác
    assert any("lệch SAP" in x for x in CS.kiem_cum_sap(pt, _sap(CUM)))
    # biến mã 1/2/3 không khai phân loại sẽ vào mô hình như một con số
    khong = {k: v for k, v in CH.items() if k != "phan_loai"}
    assert any("g" in x for x in NM._kiem_bo_sung("chan_doan_logistic", khong, None, {"g": 3, "x": 0, "t": 0}, []))
    assert NM._kiem_bo_sung("chan_doan_logistic", CH, None, {"g": 3, "x": 0, "t": 0}, []) == []


def test_ban_thao_in_p_va_bang_hieu_chuan(d):
    k = P.chan_doan_logistic(d.assign(t=d["t"] - 50), CH)
    s = "\n".join(G7._khoi_bs_chan_doan_logistic(k, {"dac_ta_phan_tich": {"cau_hinh": CH}}, "G6_X"))
    assert "`x` (cộng 1 trước khi lấy logarit)" in s and "không tính được: có trị âm" in s
    assert "chỉ để báo cáo, mô hình giữ nguyên" in s and "None" not in s
    assert sum(x.startswith("| 6") for x in s.splitlines()) == 10  # mười nhóm, mỗi nhóm 60 người


def test_hinh_hieu_chuan_dung_mo_hinh_cua_bang(tmp_path, monkeypatch, d):
    import bieu_do_chan_doan as CD
    import hinh_g6 as H

    ve_that, goi = CD.ve_hieu_chuan, {}
    monkeypatch.setattr(CD, "ve_hieu_chuan", lambda *a, **k: goi.update(k) or ve_that(*a, **k))

    def ve(ch):
        return H.hinh_cua_phan_tich("T", {"id": "CD", "vai": "phu", "tham_so": {
            "loai_bo_sung": "chan_doan_logistic", "cau_hinh": ch}}, tmp_path / "bieu-bang", lambda s, c, loc: d)

    (tmp_path / "bieu-bang").mkdir()
    (x,) = ve(CH)
    assert x["loai"] == "hieu-chuan" and (tmp_path / x["tep"]).is_file() and goi["noi_bo"] is True
    h = json.loads((tmp_path / x["tep"]).with_suffix(".json").read_text(encoding="utf-8"))
    bang = P.chan_doan_logistic(d, CH)["hieu_chuan"]
    assert (h["eavg"], h["emax"]) == pytest.approx((bang["lech_trung_binh"], bang["lech_lon_nhat"]), abs=1e-6)
    (k,) = ve(CH | {"nguong_epv": 500})
    assert k["trang_thai"] == "KHONG_CAN" and "tep" not in k


@pytest.mark.parametrize("noi_bo, co, khong", [
    (True, ("Lệch trung bình (Eavg)", "Xác suất dự báo", "nhóm theo xác suất dự báo"), ("Độ dốc", "Nguy cơ dự báo")),
    (False, ("Độ dốc hiệu chuẩn", "Nguy cơ dự báo", "nhóm theo nguy cơ dự báo"), ("Lệch trung bình",))])
def test_hinh_noi_bo_khong_in_chi_so_luon_dep(tmp_path, monkeypatch, d, noi_bo, co, khong):
    import bieu_do_chan_doan as CD

    chu: list = []

    def giu(fig, dich, **kw):
        for ax in fig.axes:
            chu.extend([ax.get_xlabel(), *(t.get_text() for t in ax.texts)])
            chu.extend(t.get_text() for t in (ax.get_legend().get_texts() if ax.get_legend() else []))
            for con in ax.get_children():
                chu.extend(t.get_text() for t in con.findobj(lambda o: hasattr(o, "get_text")))

    monkeypatch.setattr(CD.BC, "luu", giu)
    p = np.clip(np.random.default_rng(1).beta(5, 2, 600), .01, .99)
    CD.ve_hieu_chuan(d["y"].to_numpy(), p, tmp_path / "h", noi_bo=noi_bo)
    ca = " | ".join(chu)
    assert all(x in ca for x in co) and not any(x in ca for x in khong)


# ───────────────────────────────── chạy trọn từ đặc tả tới tóm tắt ─────────────────────────────────
SAP = """# SAP
### §4 PHÂN TÍCH CHÍNH
- **Phương pháp:** hồi quy logistic thứ tự; sai số chuẩn theo cụm `ban`.
### §5 PHÂN TÍCH
- **Giả định:** dù Brant ra sao, luôn báo kèm tỷ số chênh theo từng ngưỡng, KTC bootstrap 200 lần; logistic hai mức: \
phép Box–Tidwell.
"""


def test_chay_tron_tu_dac_ta_toi_tom_tat(tmp_path, monkeypatch):
    goc = _de_tai(tmp_path)
    khoa = goc / "05_clean_locked" / "k.csv"
    f = pd.read_csv(khoa).assign(kc=lambda z: (z["g1"] >= 4).astype(int))
    f.to_csv(khoa, index=False)
    man = goc / "DATA_LOCK_manifest.json"
    man.write_text(json.dumps(json.loads(man.read_text(encoding="utf-8")) | {
        "sha256": hashlib.sha256(khoa.read_bytes()).hexdigest()}), encoding="utf-8", newline="\n")
    with open(goc / "G5_REDCap_dictionary_BS.csv", "a", encoding="utf-8", newline="") as t:
        csv.writer(t).writerow(["kc", "f", "radio", "kc", "0, Không | 1, Có", "", "", ""])
    (goc / "G4_A5_SAP_FINAL_BS.md").write_text(SAP, encoding="utf-8", newline="\n")
    _SC4.ghi(goc)
    chinh = json.loads(json.dumps(CHINH))
    chinh["tham_so"].pop("bien_thua")
    ds = [chinh,
          {"id": "tq", "vai": "phu", "sap_muc": "§5", "mo_ta": "tương quan", "tham_so": {
              "loai_bo_sung": "tuong_quan", "cau_hinh": {"x": "cho", "y": "g1", "cum": "ban", "so_lap": 200}}},
          {"id": "cd", "vai": "phu", "sap_muc": "§5", "mo_ta": "chẩn đoán", "tham_so": {
              "loai_bo_sung": "chan_doan_logistic", "cau_hinh": {
                  "outcome": "kc", "bien": ["cho", "kg", "hen"], "phan_loai": ["kg", "hen"], "cum": "ban"}}}]
    loi = CS.kiem_dac_ta(goc, _dac_ta(goc, ds[:2]))["loi"]
    assert any("đòi LUÔN trình bày" in x for x in loi)  # quên khai ở phân tích chính ⇒ không chạy được
    assert any("Box–Tidwell" in x for x in loi)  # quên phân tích chẩn đoán mà kế hoạch nêu
    chinh["tham_so"] |= {"xu_ly_gia_dinh": ["or_tung_nguong"], "so_lap_nguong": 200}
    assert CS.kiem_dac_ta(goc, _dac_ta(goc, ds))["loi"] == []
    _vao_tien_trinh(monkeypatch, tmp_path, goc)
    with contextlib.redirect_stdout(io.StringIO()):
        assert CS.main(["chay", "--study", "BS", "--khong-ve"]) == 0

    def tom(ma):
        return json.loads((goc / f"G6{ma}_analysis_summary.json").read_text(encoding="utf-8"))

    kem = tom("")["ordinal"]["or_tung_nguong"]
    assert kem["bien"] == ["cho"] and (kem["ktc"]["cach"], kem["ktc"]["so_lap"]) == ("bootstrap_cum", 200)
    assert tom("_tq")["bo_sung"]["bootstrap"]["so_cum"] == 20
    cd = tom("_cd")["bo_sung"]
    assert [z["bien"] for z in cd["tuyen_tinh"]] == ["cho"] and cd["so_cum"] == 20
