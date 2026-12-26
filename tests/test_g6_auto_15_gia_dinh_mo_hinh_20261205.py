"""G6-AUTO-15 — giả định của mô hình chính được kiểm và xử lý theo SAP (khối 3 phương án (b) gói quyết định cổng G6 —
Đ3).

Bác sĩ duyệt nguyên văn 05/12/2026: «Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì
phương án đó được đưa ra dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)» — gồm THÊM nguyên tắc
riêng NTC-G6-6 «Giả định của phương pháp được kiểm và xử lý theo SAP» kèm tiêu chí máy G6-AUTO-15 (căn cứ SAMPL,
Lang & Altman 2015, PMID 25441757).

Khoảng hở được vá (đo 05/12/2026, audit/DANH-GIA-CONG-G6-PHAN-TICH-THONG-KE_20261205.md): giả định mô hình không phải
tiêu chí cổng — Cox ở đường chính không kiểm nguy cơ tỷ lệ, Poisson không ghi phân tán, kết quả kiểm giả định (khi có)
không được cổng đọc. Hợp đồng khoá ở đây:
  (a) bộ đọc DUY NHẤT ô «Giả định» SAP §5 (`hop_dong_sap.gia_dinh_sap`) — phủ định cùng mệnh đề / nhãn chưa điền không
      tính; hợp đồng v5 mang trường `gia_dinh`, v4 vẫn hợp lệ;
  (b) bộ máy ghi chẩn đoán THẬT: Breusch–Pagan + HC3 (tuyến tính), Schoenfeld (Cox), phân tán Pearson (Poisson), số
      biến cố/tham số (logistic);
  (c) luật theo họ mô hình (`gia_dinh_mo_hinh.chan_doan`) và phán quyết: vi phạm phải có cách xử lý SAP ĐỊNH TRƯỚC và
      bộ máy ĐÃ chạy đúng cách đó, nếu không ⇒ chặn; chẩn đoán vắng ⇒ «chưa đo được», KHÔNG BAO GIỜ đạt;
  (d) lượt chạy ghi khối `gia_dinh` vào chỉ mục; cổng TÍNH LẠI và so — sửa tay/thiếu khối ⇒ CHẶN.
Dữ liệu giả, không PII. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("statsmodels")
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import gia_dinh_mo_hinh as GD  # noqa: E402
import hoi_dong_cong as HDC  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import nguyen_tac_cong as NTC  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai, _vao_tien_trinh, so_cai_g4  # noqa: E402

READY = "READY_FOR_STATISTICIAN_REVIEW"
LOI_BAC_SI = ("Nâng cấp hệ thống với các đè xuất và thực hiện phướng án được khuyến nghị (vì phương án đó được đưa ra "
              "dựa trên tất cả nguyên tắc hệ thống xây dựng và được cho là tốt nhất)")


def _than5(gia_dinh: str) -> str:
    """Thân §5 đúng khuôn G4: ô «Mô hình» + ô «Giả định»."""
    return f"- **Mô hình:** hồi quy  \n- **Giả định:** {gia_dinh}  \n"


# ───────────────────────── (a) bộ đọc ô «Giả định» §5 ─────────────────────────


@pytest.mark.parametrize(
    "o, xu_ly",
    [
        ("Brant cho tỷ lệ odds; vi phạm ⇒ mô hình tỷ lệ odds từng phần (partial proportional odds); sai số chuẩn vững "
         "HC3", ["hc3", "partial_po"]),
        ("Breusch–Pagan; phương sai không đều ⇒ báo sai số vững HC3", ["hc3"]),
        ("Schoenfeld; vi phạm nguy cơ tỷ lệ ⇒ Cox phân tầng theo cơ sở hoặc RMST", ["cox_thoi_gian"]),
        ("Quá phân tán ⇒ hồi quy nhị thức âm", ["nhi_thuc_am"]),
        ("Kiểm phần dư; không dùng HC3", []),
        # «không» ở vế ĐIỀU KIỆN không phủ định vế XỬ LÝ (mũi tên hệ quả / «thì» là ranh giới mệnh đề)
        ("Nếu phương sai không đồng nhất thì dùng sai số vững HC3", ["hc3"]),
        ("Schoenfeld không đạt → Cox phân tầng", ["cox_thoi_gian"]),
        ("Brant không thoả => gologit", ["partial_po"]),
        ("Brant; KHÔNG dùng partial proportional odds vì cỡ mẫu nhỏ", []),
    ],
)
def test_doc_o_gia_dinh(o, xu_ly):
    g = HD.gia_dinh_sap(_than5(o))
    assert g["xu_ly"] == xu_ly and g["o_trong"] is False and g["nguyen_van"], g


@pytest.mark.parametrize("o", ["[CẦN kiểm tra PH / normality / homoscedasticity]", "", "[CẦN — ghi cách xử lý]"])
def test_o_chua_dien_la_trong(o):
    g = HD.gia_dinh_sap(_than5(o))
    assert g == {"nguyen_van": None, "xu_ly": [], "o_trong": True}, g


def test_khong_co_o_gia_dinh_thi_khong_doan_tu_phan_khac():
    g = HD.gia_dinh_sap("- **Mô hình:** hồi quy tuyến tính, sai số vững HC3  \n")
    assert g["o_trong"] is True and g["xu_ly"] == [], "chỉ ô «Giả định» là lời khai cách xử lý"


def test_hop_dong_v5_mang_gia_dinh_v4_van_hop_le():
    # 06/12/2026: hiện hành lên v6 (`ngoai_pham_vi`); v5 (thêm `gia_dinh`) thành phiên bản cũ VẪN hợp lệ
    assert HD.SCHEMA_V5 == "ebm.g4_sap_contract/5" and HD.SCHEMA_V4 == "ebm.g4_sap_contract/4"
    assert {HD.SCHEMA, HD.SCHEMA_V5, HD.SCHEMA_V4} <= set(HD.SCHEMA_HO_TRO)
    # KHOA_THEO_SCHEMA chỉ liệt kê phiên bản CŨ (hiện hành khoá toàn bộ nội dung): v4 không khoá `gia_dinh` ⇒ trường
    # này suy từ CHÍNH văn bản SAP đã khớp băm, không lập lại hợp đồng, không ký lại SAP; v5 khoá nó
    assert HD.SCHEMA not in HD.KHOA_THEO_SCHEMA and "gia_dinh" not in HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V4]
    assert HD.KHOA_THEO_SCHEMA[HD.SCHEMA_V5] == HD.KHOA_V4 + ("gia_dinh",)
    assert HD.rut_noi_dung("# SAP\n\n### §5 PHÂN TÍCH\n\n" + _than5("HC3"))["gia_dinh"]["xu_ly"] == ["hc3"]


def test_ma_xu_ly_bo_may_khop_bo_doc():
    """Mã cách xử lý mà bộ phán đòi (trừ biến cố hiếm — đọc từ §5 riêng) phải là mã bộ đọc SAP §5 nhận ra."""
    assert set(GD.XU_LY) - {"bien_co_hiem"} <= set(HD.XU_LY_GIA_DINH)
    # bộ máy G6 chạy được HC3 + biến cố hiếm + (07/12/2026) tỷ lệ odds từng phần + xử lý vi phạm PH (Cox theo log t,
    # RMST); mọi mã chạy được qua cờ phải là mã chạy được
    # + (17/12/2026, loại 10/23) chuỗi ca tự đối chứng: mô hình có cửa sổ trước phơi nhiễm tách riêng
    # + (26/12/2026) mô hình thứ tự: giữ kiểm định chính, luôn kèm tỷ số chênh từng ngưỡng (Long 2025, PMID 40997285)
    assert {m for m, (_t, chay) in GD.XU_LY.items() if chay} == {"hc3", "bien_co_hiem", "partial_po", "cox_thoi_gian",
                                                                 "sccs_cua_so_truoc", "or_tung_nguong"}
    assert set(GD.XU_LY_QUA_CO) <= {m for m, (_t, chay) in GD.XU_LY.items() if chay}


# ───────────────────────── (b) bộ máy ghi chẩn đoán THẬT ─────────────────────────


def _df_tuyen_tinh(khong_deu: bool, n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(15)
    x = rng.uniform(0, 4, n)
    g = rng.integers(0, 2, n)
    e = rng.normal(0, 1, n) * ((0.1 + 1.5 * x) if khong_deu else 1.0)
    return pd.DataFrame({"y": 1 + 0.5 * x + 0.3 * g + e, "g": g, "x": x, "cum": rng.integers(0, 20, n)})


def test_tuyen_tinh_breusch_pagan_va_hc3():
    kd = RSA.multivariate_model(_df_tuyen_tinh(True), "y", "g", ["x"], "continuous")
    gd = kd["gia_dinh"]
    assert gd["breusch_pagan"]["p"] < 0.05 and gd["chuan_phan_du"]["phuong_phap"] == "D'Agostino–Pearson"
    hc3 = {h["variable"]: h for h in gd["hc3"]}
    assert set(hc3) == {"g", "x"}
    import statsmodels.api as sm  # noqa: PLC0415

    df = _df_tuyen_tinh(True)
    m3 = sm.OLS(df["y"], sm.add_constant(df[["g", "x"]])).fit(cov_type="HC3")
    assert hc3["x"]["p"] == pytest.approx(round(float(m3.pvalues["x"]), 4), abs=1e-4)
    assert hc3["x"]["beta"] == pytest.approx(round(float(m3.params["x"]), 4), abs=1e-4)
    deu = RSA.multivariate_model(_df_tuyen_tinh(False), "y", "g", ["x"], "continuous")["gia_dinh"]
    assert deu["breusch_pagan"]["p"] >= 0.05


def test_tuyen_tinh_co_cum_dung_sandwich_khong_tinh_hc3():
    gd = RSA.multivariate_model(_df_tuyen_tinh(True), "y", "g", ["x"], "continuous", cluster_col="cum")["gia_dinh"]
    assert "sai_so_vung" in gd and "hc3" not in gd and "p" in gd["breusch_pagan"]


def test_logistic_ghi_so_bien_co_va_tham_so():
    rng = np.random.default_rng(16)
    n = 500
    df = pd.DataFrame({"g": rng.integers(0, 2, n), "x": rng.normal(0, 1, n)})
    df["y"] = (rng.uniform(0, 1, n) < 1 / (1 + np.exp(-(-0.5 + 0.6 * df["g"] + 0.4 * df["x"])))).astype(int)
    kd = RSA.multivariate_model(df, "y", "g", ["x"], "binary")
    assert kd["so_bien_co"] == int(df["y"].sum()) and kd["so_tham_so"] == 2


def _df_song_con(ph: bool, n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(17)
    g = rng.integers(0, 2, n)
    if ph:
        t = rng.exponential(np.where(g == 1, 5.0, 10.0))
    else:  # hai nhóm nguy cơ cắt nhau (Weibull hình dạng 0,5 vs 3) ⇒ vi phạm nguy cơ tỷ lệ
        t = np.where(g == 1, rng.weibull(0.5, n) * 6, rng.weibull(3.0, n) * 6)
    c = rng.uniform(2, 20, n)
    return pd.DataFrame({"t": np.minimum(t, c), "e": (t <= c).astype(int), "g": g})


def test_cox_ghi_schoenfeld_bien_nhom():
    pytest.importorskip("lifelines")
    sc = RSA.survival_model(_df_song_con(True), "t", "e", "g", [])["crude"]["schoenfeld"]
    assert sc["bien_nhom"] == "g" and sc["p_nhom"] >= 0.05 and "Schoenfeld" in sc["phuong_phap"]
    vp = RSA.survival_model(_df_song_con(False), "t", "e", "g", [])["crude"]["schoenfeld"]
    assert vp["p_nhom"] < 0.05


def test_poisson_ghi_phan_tan_pearson():
    rng = np.random.default_rng(18)
    n = 400
    df = pd.DataFrame({"g": rng.integers(0, 2, n), "x": rng.normal(0, 1, n)})
    df["y"] = (rng.uniform(0, 1, n) < 0.2 + 0.15 * df["g"]).astype(int)
    pr = RSA.poisson_pr_model(df, "y", "g", ["x"])
    assert isinstance(pr["phan_tan_pearson"], float) and pr["phan_tan_pearson"] > 0


# ───────────────────────── (c) luật theo họ mô hình ─────────────────────────


def _kq(tom: dict) -> list[tuple[str, str, str]]:
    return [(k["ho"], k["kiem"], k["ket_qua"]) for k in GD.chan_doan(tom)]


def test_logistic_epv_hoi_tu():
    mv = {"model": "logistic", "so_bien_co": 60, "so_tham_so": 3, "OR": 1.2}
    assert _kq({"multivariate": mv}) == [("logistic", "epv", "dat"), ("logistic", "hoi_tu", "dat")]
    assert _kq({"multivariate": dict(mv, so_bien_co=20)})[0] == ("logistic", "epv", "vi_pham")
    assert GD.chan_doan({"multivariate": dict(mv, so_bien_co=20)})[0]["xu_ly_can"] == "bien_co_hiem"
    assert _kq({"multivariate": dict(mv, khong_hoi_tu=True)})[1] == ("logistic", "hoi_tu", "vi_pham")
    cu = {"model": "logistic", "OR": 1.2}  # lượt chạy trước 05/12/2026 ⇒ chưa đo được, không đạt
    assert _kq({"multivariate": cu})[0] == ("logistic", "epv", "chua_do")
    rao = {"rao_epv": True, "so_bien_co": 8, "so_tham_so": 3}
    assert _kq({"multivariate": rao}) == [("logistic", "epv", "vi_pham")]


def test_logistic_co_dieu_kien():
    mv = {"model": "logistic_dk_clogit", "so_bien_co": 80, "so_tham_so": 2, "OR": 2.0}
    assert {h for h, _k, _r in _kq({"multivariate": mv})} == {"logistic_dk"}


def test_tuyen_tinh():
    mv = {"model": "linear", "beta": 1.0}
    assert _kq({"multivariate": mv}) == [("linear", "phuong_sai", "chua_do")]
    gd = {"breusch_pagan": {"lm": 1.0, "p": 0.4}, "chuan_phan_du": {"phuong_phap": "Shapiro–Wilk", "p": 0.2},
          "hc3": [{"variable": "g", "beta": 1, "CI_95": [0, 2], "p": 0.03}]}
    assert _kq({"multivariate": dict(mv, gia_dinh=gd)}) == [("linear", "phuong_sai", "dat"),
                                                           ("linear", "chuan_phan_du", "thong_tin")]
    k = GD.chan_doan({"multivariate": dict(mv, gia_dinh=dict(gd, breusch_pagan={"lm": 9, "p": 0.001}))})[0]
    assert (k["ket_qua"], k["xu_ly_can"], k["xu_ly_da_chay"]) == ("vi_pham", "hc3", "hc3")
    cum = dict(gd, breusch_pagan={"lm": 9, "p": 0.001}, sai_so_vung="sandwich")
    cum.pop("hc3")
    assert _kq({"multivariate": dict(mv, gia_dinh=cum)})[0] == ("linear", "phuong_sai", "dat")
    loi = dict(gd, breusch_pagan={"loi": "LinAlgError"})
    assert _kq({"multivariate": dict(mv, gia_dinh=loi)})[0] == ("linear", "phuong_sai", "chua_do")


def test_so_sanh_tho_lien_tuc():
    po = {"outcome_type": "continuous", "md_crude": 1.0, "test": "Welch's t-test"}
    assert _kq({"primary_outcome": po}) == [("linear", "chon_phep_kiem", "dat")]
    assert _kq({"primary_outcome": dict(po, test="Student")}) == [("linear", "chon_phep_kiem", "chua_do")]


def test_poisson():
    pr = {"model": "poisson_robust_hc0", "phan_tan_pearson": 0.82, "PR": 1.3}
    assert _kq({"poisson_pr": pr}) == [("poisson", "phuong_sai", "dat"), ("poisson", "phan_tan", "thong_tin")]
    assert _kq({"poisson_pr": dict(pr, model="poisson")})[0] == ("poisson", "phuong_sai", "chua_do")
    k = GD.chan_doan({"poisson_pr": dict(pr, khong_hoi_tu=True)})[0]
    assert (k["kiem"], k["ket_qua"], k["xu_ly_can"]) == ("hoi_tu", "vi_pham", None)


def test_thu_bac_brant():
    od = {"model": "ordinal_logit", "OR": 1.5, "brant": {"tong": {"chi2": 2.0, "p": 0.3}}}
    assert _kq({"ordinal": od}) == [("ordinal", "ty_le_odds", "dat")]
    k = GD.chan_doan({"ordinal": dict(od, brant={"tong": {"p": 0.01}})})[0]
    assert (k["ket_qua"], k["xu_ly_can"]) == ("vi_pham", "partial_po")
    assert _kq({"ordinal": dict(od, brant=None)})[0][2] == "chua_do"
    assert _kq({"ordinal": dict(od, brant={"loi": "singular"})})[0][2] == "chua_do"


def test_cox_schoenfeld():
    sv = {"crude": {"HR": 1.5, "schoenfeld": {"p_nhom": 0.4}}}
    assert _kq({"survival": sv}) == [("cox", "nguy_co_ty_le", "dat")]
    vp = {"crude": {"HR": 1.5, "schoenfeld": {"p_nhom": 0.4}}, "adjusted": {"HR": 1.4, "schoenfeld": {"p_nhom": 0.01}}}
    k = GD.chan_doan({"survival": vp})[0]  # mô hình hiệu chỉnh là mô hình chính khi có
    assert (k["ket_qua"], k["xu_ly_can"]) == ("vi_pham", "cox_thoi_gian") and "hiệu chỉnh" in k["gia_tri"]
    assert _kq({"survival": {"crude": {"HR": 1.5}}})[0][2] == "chua_do"


def test_dac_thu_du_bao_gop_chuoi_thoi_gian():
    assert _kq({"loai_dac_thu": "du_bao", "dac_thu": {"epv": 14.2}}) == [("logistic", "epv", "dat")]
    assert _kq({"loai_dac_thu": "du_bao", "dac_thu": {"epv": 6.0}})[0][2] == "vi_pham"
    ngau_nhien = {"loai_dac_thu": "gop", "dac_thu": {"q": 30.0, "df": 4, "i2_pct": 70.0}}
    assert _kq(ngau_nhien) == [("meta", "di_biet", "dat")]
    co_dinh = dict(ngau_nhien, dac_ta_phan_tich={"mo_hinh": "co_dinh"})
    assert _kq(co_dinh) == [("meta", "di_biet", "vi_pham")]  # Q 30, df 4 ⇒ p ≪ 0,10
    assert _kq(dict(co_dinh, dac_thu={"q": 3.0, "df": 4}))[0][2] == "dat"
    assert _kq({"loai_dac_thu": "chuoi_thoi_gian", "dac_thu": {"rho": 0.3}}) == [("its", "tu_tuong_quan", "dat")]
    assert _kq({"loai_dac_thu": "chuoi_thoi_gian", "dac_thu": {"rho": 0.97}})[0][2] == "vi_pham"


def test_khong_ap_dung_va_ho_la():
    assert _kq({"ty_le": [{"bien": "a"}]}) == [("proportion", "khong_ap_dung", "khong_ap_dung")]
    assert _kq({"khac": 1}) == [("?", "ho_mo_hinh", "chua_do")]
    assert GD.chan_doan(None) == []


# ───────────────────────── phán quyết theo SAP ─────────────────────────


def _sap(xu_ly=(), bien_co_hiem=None, co_truong=True) -> dict:
    return {"co_truong": co_truong, "xu_ly": sorted(xu_ly), "o_trong": not xu_ly, "bien_co_hiem": bien_co_hiem}


_LIN_VP = {"multivariate": {"model": "linear", "gia_dinh": {
    "breusch_pagan": {"p": 0.001}, "hc3": [{"variable": "g", "beta": 1, "CI_95": [0, 2], "p": 0.03}]}}}


def test_phan_quyet_hc3_theo_sap():
    k = GD.chan_doan(_LIN_VP)
    assert GD.phan_quyet(k, _sap(["hc3"])) == (True, [])
    dat, loi = GD.phan_quyet(k, _sap())
    assert dat is False and "không định trước" in loi[0]
    dat, loi = GD.phan_quyet(k, None)
    assert dat is False and "chưa có trường «gia_dinh»" in loi[0]
    dat, loi = GD.phan_quyet(k, _sap(["hc3"], co_truong=False))
    assert dat is False and "chưa có trường" in loi[0]
    khong_hc3 = json.loads(json.dumps(_LIN_VP))
    del khong_hc3["multivariate"]["gia_dinh"]["hc3"]  # bộ máy không ra được HC3 ⇒ không được coi là đã xử lý
    dat, loi = GD.phan_quyet(GD.chan_doan(khong_hc3), _sap(["hc3"]))
    assert dat is False and "không có kết quả hợp lệ" in loi[0]


def test_phan_quyet_partial_po_va_cox_bi_chan_du_sap_khai():
    # 07/12/2026: partial PO chạy được — nhưng tóm tắt KHÔNG có khối po_tung_phan hợp lệ thì vẫn chặn
    od = GD.chan_doan({"ordinal": {"model": "ordinal_logit", "brant": {"tong": {"p": 0.001}}}})
    dat, loi = GD.phan_quyet(od, _sap(["partial_po"]))
    assert dat is False and "không có kết quả hợp lệ" in loi[0]
    cx = GD.chan_doan({"survival": {"crude": {"HR": 1, "schoenfeld": {"p_nhom": 0.001}}}})
    dat, loi = GD.phan_quyet(cx, _sap(["cox_thoi_gian"]))  # 07/12/2026: chạy được, nhưng tóm tắt thiếu khối xu_ly_ph
    assert dat is False and "không có kết quả hợp lệ" in loi[0]


def test_phan_quyet_bien_co_hiem():
    tom = {"multivariate": {"rao_epv": True, "so_bien_co": 8, "so_tham_so": 3},
           "bien_co_hiem": {"phuong_phap": "firth"}}
    k = GD.chan_doan(tom)
    assert GD.phan_quyet(k, _sap(bien_co_hiem="firth")) == (True, [])
    dat, loi = GD.phan_quyet(k, _sap(bien_co_hiem="exact"))
    assert dat is False and "dùng «firth»" in loi[0]
    dat, loi = GD.phan_quyet(k, _sap())
    assert dat is False and "không khai phương pháp biến cố hiếm" in loi[0]
    loi_bch = GD.chan_doan(dict(tom, bien_co_hiem={"phuong_phap": "firth", "error": "x"}))
    dat, loi = GD.phan_quyet(loi_bch, _sap(bien_co_hiem="firth"))
    assert dat is False and "không có" in loi[0]


def test_phan_quyet_vi_pham_khong_co_cach_xu_ly_va_chua_do():
    k = GD.chan_doan({"poisson_pr": {"model": "poisson_robust_hc0", "khong_hoi_tu": True}})
    dat, loi = GD.phan_quyet(k, _sap(["hc3"]))
    assert dat is False and "chưa có cách xử lý định trước" in loi[0]
    assert GD.phan_quyet(GD.chan_doan({"multivariate": {"model": "linear"}}), _sap()) == (None, [])
    assert GD.phan_quyet([], _sap()) == (True, [])


def test_sap_tu_hop_dong():
    hd = {"noi_dung": {"gia_dinh": {"xu_ly": ["partial_po", "hc3"], "o_trong": False},
                       "bien_co_hiem": {"phuong_phap": "firth"}}}
    assert GD.sap_tu_hop_dong(hd) == {"co_truong": True, "xu_ly": ["hc3", "partial_po"], "o_trong": False,
                                      "bien_co_hiem": "firth", "cach_cox": []}
    assert GD.sap_tu_hop_dong({"noi_dung": {}})["co_truong"] is False  # hợp đồng v4: chưa có trường
    assert GD.sap_tu_hop_dong(None) is None


# ───────────────────────── (d) khối chỉ mục + chấm của cổng ─────────────────────────


def test_khoi_va_cham():
    hd = {"noi_dung": {"gia_dinh": {"xu_ly": ["hc3"], "o_trong": False}}}
    k = GD.khoi(_LIN_VP, hd)
    assert k["dat"] is True and k["phien_ban"] == GD.PHIEN_BAN and "đã xử lý theo SAP" in k["chi_tiet"]
    assert GD.cham(k, _LIN_VP, hd) == (True, k["chi_tiet"])
    dat, ct = GD.cham(None, _LIN_VP, hd)
    assert dat is False and "chưa có khối" in ct
    sua = json.loads(json.dumps(k))
    sua["kiem"][0]["ket_qua"] = "dat"
    dat, ct = GD.cham(sua, _LIN_VP, hd)
    assert dat is False and "lệch" in ct and "kiem" in ct
    dat, ct = GD.cham(dict(k, dat=True), _LIN_VP, {"noi_dung": {}})  # SAP đổi ⇒ khối cũ lệch phán quyết
    assert dat is False and "lệch" in ct
    assert GD.cham(k, None, hd)[0] is None
    assert GD.khoi(None, hd)["dat"] is None


def test_md_gia_dinh():
    hd = {"noi_dung": {"gia_dinh": {"xu_ly": ["hc3"], "o_trong": False}}}
    md = "\n".join(GD.md_gia_dinh(GD.khoi(_LIN_VP, hd)))
    assert "## Giả định của mô hình chính (SAP §5)" in md and "VI PHẠM" in md and "HC3" in md and "25441757" in md
    assert GD.md_gia_dinh(None) == [] and GD.md_gia_dinh({"kiem": []}) == []


# ───────────────────────── đầu cuối: chạy thật (run_stats trong tiến trình) → chỉ mục → cổng ─────────────────────


def _de_tai_5(tmp_path, monkeypatch, o_gia_dinh: str | None, xu_ly: list | None = None) -> Path:
    d = _de_tai(tmp_path)
    if o_gia_dinh is not None:
        (d / "G4_A5_SAP_FINAL_SAP.md").write_text("# SAP\n§4\n\n### §5 PHÂN TÍCH CHÍNH\n\n" + _than5(o_gia_dinh),
                                                  encoding="utf-8", newline="\n")
        so_cai_g4(d)
    dt = _dac_ta(d)
    if xu_ly:  # 07/12/2026: SAP định trước partial PO ⇒ đặc tả hồi quy thứ tự phải giao cách xử lý (chay_sap_g6 kiem)
        for pt in dt["phan_tich"]:
            if (pt.get("tham_so") or {}).get("outcome_type") == "ordinal":
                pt["tham_so"]["xu_ly_gia_dinh"] = list(xu_ly)
        dt["nguoi_duyet"] = f"THONG_KE_VIEN:T:2026-11-14:{CS.dau_dac_ta(dt)}"
        (d / CS.TEP_DAC_TA).write_text(json.dumps(dt, ensure_ascii=False), encoding="utf-8", newline="\n")
    _vao_tien_trinh(monkeypatch, tmp_path, d)
    with contextlib.redirect_stdout(io.StringIO()):
        CS.main(["chay", "--study", "SAP", "--khong-ve"])
    return d


def _15(d: Path, hop_dong="doc") -> tuple[dict, str]:
    if hop_dong == "doc":
        hop_dong, loi = HD.doc(d, "SAP")
        assert loi == [], loi
    ket: list[dict] = []

    def add(ma, dat, chi_tiet, chan=False):
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    tt = G6Q._cham_gia_dinh(d, add, READY, hop_dong)
    (m,) = [k for k in ket if k["id"] == "G6-AUTO-15"]
    return m, tt


def _cm(d: Path) -> dict:
    return json.loads((d / CS.TEP_KQ_JSON).read_text(encoding="utf-8"))


def test_dau_cuoi_ghi_khoi_va_cong_tinh_lai_trung(tmp_path, monkeypatch):
    """Mô hình chính của đề tài thử là logistic thứ tự ⇒ chỉ mục mang khối Brant THẬT; cổng tính lại từ tóm tắt +
    hợp đồng và ra ĐÚNG phán quyết của khối (đạt ⇔ Brant không bác bỏ HOẶC bộ máy đã chạy tỷ lệ odds từng phần hợp lệ
    — 07/12/2026)."""
    d = _de_tai_5(tmp_path, monkeypatch, "Brant; vi phạm ⇒ partial proportional odds", xu_ly=["partial_po"])
    k = _cm(d)["gia_dinh"]
    tom = json.loads((d / CS.TEP_TOM_TAT_CHINH).read_text(encoding="utf-8"))
    hd, _ = HD.doc(d, "SAP")
    assert k == GD.khoi(tom, hd)
    (b,) = [x for x in k["kiem"] if x["kiem"] == "ty_le_odds"]
    assert b["ket_qua"] in ("dat", "vi_pham") and k["sap"]["xu_ly"] == ["partial_po"]
    # Đặc tả khai `xu_ly_gia_dinh` ⇒ run_stats PHẢI chạy bộ máy từng phần (khối có mặt, kể cả khi «không cần»).
    assert isinstance(tom["ordinal"].get("po_tung_phan"), dict), "cờ --xu-ly-gia-dinh không tới được ordinal_model"
    assert k["dat"] is (b["ket_qua"] == "dat" or b["xu_ly_da_chay"] == "partial_po")
    md = (d / CS.TEP_KQ_MD).read_text(encoding="utf-8")
    assert "## Giả định của mô hình chính (SAP §5)" in md
    m, tt = _15(d)
    assert m["pass"] is k["dat"] and m["blocking"] is (k["dat"] is False)
    assert tt == (READY if k["dat"] else G6Q._DRAFT)


def test_kiem_dac_ta_chan_khi_sap_dinh_truoc_partial_po_ma_dac_ta_khong_giao(tmp_path):
    """07/12/2026: SAP §5 định trước tỷ lệ odds từng phần ⇒ `chay_sap_g6 kiem` CHẶN đặc tả hồi quy thứ tự không khai
    `xu_ly_gia_dinh` (nếu không, Brant bác bỏ sẽ bị chặn mà bộ máy không chạy cách xử lý đã định)."""
    d = _de_tai(tmp_path)
    (d / "G4_A5_SAP_FINAL_SAP.md").write_text("# SAP\n§4\n\n### §5 PHÂN TÍCH CHÍNH\n\n"
                                              + _than5("Brant; vi phạm ⇒ partial proportional odds"),
                                              encoding="utf-8", newline="\n")
    so_cai_g4(d)
    dt = _dac_ta(d)
    loi = CS.kiem_dac_ta(d, dt)["loi"]
    assert any("không khai xu_ly_gia_dinh" in x for x in loi), loi
    for pt in dt["phan_tich"]:
        if (pt.get("tham_so") or {}).get("outcome_type") == "ordinal":
            pt["tham_so"]["xu_ly_gia_dinh"] = ["partial_po"]
    assert not [x for x in CS.kiem_dac_ta(d, dt)["loi"] if "xu_ly_gia_dinh" in x]

def test_dau_cuoi_sua_hoac_go_khoi_bi_chan(tmp_path, monkeypatch):
    d = _de_tai_5(tmp_path, monkeypatch, "Brant; vi phạm ⇒ partial proportional odds", xu_ly=["partial_po"])
    p = d / CS.TEP_KQ_JSON
    cm = _cm(d)
    cm["gia_dinh"]["dat"] = not cm["gia_dinh"]["dat"]
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is False and m["blocking"] is True and tt == G6Q._DRAFT and "lệch" in m["detail"], m
    del cm["gia_dinh"]
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m, _ = _15(d)
    assert m["pass"] is False and "chưa có khối" in m["detail"]


def test_dau_cuoi_vi_pham_ma_sap_khong_dinh_truoc_bi_chan(tmp_path, monkeypatch):
    """Ép Brant bác bỏ trong tóm tắt (vi phạm THẬT là việc của dữ liệu): SAP §5 không định trước cách xử lý ⇒ lượt chạy
    ghi khối chặn; cổng cũng chặn — không ai được tự chọn cách xử lý sau khi thấy dữ liệu."""
    d = _de_tai_5(tmp_path, monkeypatch, "Kiểm định Brant cho giả định tỷ lệ odds")
    tom_p = d / CS.TEP_TOM_TAT_CHINH
    tom = json.loads(tom_p.read_text(encoding="utf-8"))
    tom["ordinal"]["brant"] = {"tong": {"chi2": 25.0, "p": 0.0001}}
    tom_p.write_text(json.dumps(tom, ensure_ascii=False), encoding="utf-8", newline="\n")
    hd, _ = HD.doc(d, "SAP")
    cm = _cm(d)
    cm["gia_dinh"] = GD.khoi(tom, hd)  # chính bộ dựng khối của lượt chạy ⇒ khối khớp, phán quyết là chặn
    (d / CS.TEP_KQ_JSON).write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is False and m["blocking"] is True and tt == G6Q._DRAFT
    assert "không định trước" in m["detail"], m


def test_cong_chua_co_tom_tat_chi_muc_hoac_hop_dong_la_chua_do_duoc(tmp_path):
    d = _de_tai(tmp_path)
    m, tt = _15(d)  # chưa chạy SAP: chưa có chỉ mục
    assert m["pass"] is None and m["blocking"] is False and tt == G6Q._DRAFT and "chưa có chỉ mục" in m["detail"]
    (d / CS.TEP_KQ_JSON).write_text("{}", encoding="utf-8", newline="\n")
    m, tt = _15(d)  # có chỉ mục, phân tích chính không phải định tính, thiếu tóm tắt lượt chính
    assert m["pass"] is None and tt == G6Q._DRAFT and CS.TEP_TOM_TAT_CHINH in m["detail"] and "chưa có" in m["detail"]
    m, tt = _15(d, hop_dong=None)
    assert m["pass"] is None and tt == G6Q._DRAFT and "hợp đồng SAP" in m["detail"]
    (d / CS.TEP_TOM_TAT_CHINH).write_text("{hỏng", encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and "không đọc được" in m["detail"]
    (d / CS.TEP_TOM_TAT_CHINH).write_text("[1]", encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and "không phải đối tượng JSON" in m["detail"]
    (d / CS.TEP_KQ_JSON).write_text("[1]", encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and "chỉ mục không phải đối tượng JSON" in m["detail"]
    (d / CS.TEP_KQ_JSON).write_text("{hỏng", encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and "không đọc được chỉ mục" in m["detail"]


# ───────────────────────── phân tích CHÍNH định tính: không có mô hình thống kê ⇒ không áp dụng ─────────────────


_CHINH_KIEM = {"id": "chinh", "vai": "chinh", "trang_thai": "DA_KIEM"}


def test_chinh_dinh_tinh_chi_khi_phan_tich_chinh_da_kiem():
    assert GD.chinh_dinh_tinh([_CHINH_KIEM]) is True
    assert GD.chinh_dinh_tinh([dict(_CHINH_KIEM, trang_thai="DA_CHAY")]) is False  # có tóm tắt ⇒ chẩn đoán như thường
    assert GD.chinh_dinh_tinh([dict(_CHINH_KIEM, trang_thai="THIEU_BANG_CHUNG")]) is False
    assert GD.chinh_dinh_tinh([dict(_CHINH_KIEM, vai="do_nhay")]) is False  # chỉ phân tích PHỤ là kiểm thủ tục
    assert GD.chinh_dinh_tinh({"vai": "chinh", "trang_thai": "DA_KIEM"}) is False
    assert GD.chinh_dinh_tinh(None) is False and GD.chinh_dinh_tinh(["x"]) is False


def test_khoi_dinh_tinh_khong_ap_dung_va_bo_qua_tom_tat():
    hd = {"noi_dung": {}}
    k = GD.khoi(None, hd, dinh_tinh=True)
    assert k["dat"] is True and k["loi"] == [] and k["nguon"] == "chỉ mục (phân tích chính định tính)"
    assert [(x["ho"], x["ket_qua"]) for x in k["kiem"]] == [("qualitative", "khong_ap_dung")]
    assert "DA_KIEM" in k["kiem"][0]["ghi_chu"]
    assert GD.khoi(_LIN_VP, hd, dinh_tinh=True) == k  # tóm tắt lạc (nếu có) không làm đổi phán quyết định tính
    assert GD.cham(k, None, hd, dinh_tinh=True) == (True, k["chi_tiet"])
    assert GD.cham(k, None, hd)[0] is None  # KHÔNG định tính mà thiếu tóm tắt ⇒ chưa đo được (không xanh)
    sua = dict(k, dat=False)
    dat, ct = GD.cham(sua, None, hd, dinh_tinh=True)
    assert dat is False and "lệch" in ct
    dat, ct = GD.cham(None, None, hd, dinh_tinh=True)
    assert dat is False and "chưa có khối" in ct


def test_cong_chinh_dinh_tinh_khong_can_tom_tat(tmp_path):
    """Phân tích chính là kiểm bằng chứng thủ tục định tính (DA_KIEM — chay_sap_g6 không sinh G6_analysis_summary.json):
    cổng nhận ra từ chỉ mục ⇒ «không áp dụng», không ◌ mãi; khối lệch/thiếu vẫn CHẶN."""
    d = _de_tai(tmp_path)
    hd, _ = HD.doc(d, "SAP")
    cm = {"phan_tich": [_CHINH_KIEM], "gia_dinh": GD.khoi(None, hd, dinh_tinh=True)}
    p = d / CS.TEP_KQ_JSON
    p.write_text(json.dumps(cm, ensure_ascii=False), encoding="utf-8", newline="\n")
    assert not (d / CS.TEP_TOM_TAT_CHINH).exists()
    m, tt = _15(d)
    assert m["pass"] is True and m["blocking"] is False and tt == READY and "không áp dụng" in m["detail"].lower(), m
    p.write_text(json.dumps(dict(cm, gia_dinh=None), ensure_ascii=False), encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is False and m["blocking"] is True and tt == G6Q._DRAFT and "chưa có khối" in m["detail"]
    # phân tích chính DA_CHAY (có mô hình) mà thiếu tóm tắt ⇒ không được coi là định tính
    p.write_text(json.dumps({"phan_tich": [dict(_CHINH_KIEM, trang_thai="DA_CHAY")], "gia_dinh": cm["gia_dinh"]},
                            ensure_ascii=False), encoding="utf-8", newline="\n")
    m, tt = _15(d)
    assert m["pass"] is None and tt == G6Q._DRAFT and CS.TEP_TOM_TAT_CHINH in m["detail"]


def test_luot_chay_truyen_dinh_tinh_tu_ket_qua():
    """Nối dây (AST, dòng THI HÀNH): lượt chạy dựng khối với `dinh_tinh=GD.chinh_dinh_tinh(ket)`; cổng tính lại với
    `dinh_tinh=dinh_tinh` lấy từ `GD.chinh_dinh_tinh(cm.get("phan_tich"))` — cùng một hàm nhận diện."""
    for tep, ham in ((TOOLS / "chay_sap_g6.py", "lenh_chay"), (TOOLS / "g6_quality_gate.py", "_cham_gia_dinh")):
        cay = ast.parse(tep.read_text(encoding="utf-8"))
        fns = [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == ham]
        assert fns, (tep.name, ham)
        goi = [n for n in ast.walk(fns[0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and isinstance(n.func.value, ast.Name) and n.func.value.id == "GD"]
        assert any(c.func.attr == "chinh_dinh_tinh" for c in goi), (tep.name, "thiếu GD.chinh_dinh_tinh")
        dung = [c for c in goi if c.func.attr in ("khoi_tu_sap", "cham")]
        assert dung and all(any(kw.arg == "dinh_tinh" for kw in c.keywords) for c in dung), (tep.name, ham)


# ───────────────────────── nối dây: dòng THI HÀNH (AST — bình luận không làm xanh giả) ─────────────────────────


def _goi_trong(tep: Path, ham: str) -> set[str]:
    cay = ast.parse(tep.read_text(encoding="utf-8"))
    (fn,) = [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == ham]
    ra = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            ra.add(f"{f.value.id}.{f.attr}" if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
                   else getattr(f, "id", getattr(f, "attr", "")))
    return ra


def test_noi_day_cong_luot_chay_va_bo_may():
    assert "_cham_gia_dinh" in _goi_trong(TOOLS / "g6_quality_gate.py", "evaluate_study")
    assert "GD.cham" in _goi_trong(TOOLS / "g6_quality_gate.py", "_cham_gia_dinh")
    assert "GD.khoi_tu_sap" in _goi_trong(TOOLS / "chay_sap_g6.py", "lenh_chay")
    assert "GD.md_gia_dinh" in _goi_trong(TOOLS / "chay_sap_g6.py", "md_chi_muc")
    assert "gia_dinh_sap" in _goi_trong(TOOLS / "hop_dong_sap.py", "rut_noi_dung")
    assert "chan_doan_tuyen_tinh" in _goi_trong(TOOLS / "run_stats_analysis.py", "multivariate_model")
    assert "_schoenfeld" in _goi_trong(TOOLS / "run_stats_analysis.py", "survival_model")
    assert "G6Q.ho_mo_hinh_tom_tat" in _goi_trong(TOOLS / "gia_dinh_mo_hinh.py", "chan_doan")


def test_ntc_g6_6_co_loi_duyet_nguyen_van_va_phan_cong():
    nt = NTC.tra("NTC-G6-6")
    assert nt["ten"] == "Giả định của phương pháp được kiểm và xử lý theo SAP"
    assert nt["tieu_chi"] == ["G6-AUTO-15"] and "25441757" in nt["can_cu"]
    d = NTC.doc()
    ban = [x for x in d["duyet_anh_xa"] if "NTC-G6-6" in x["pham_vi"]]
    assert len(ban) == 1 and ban[0]["loi_bac_si"] == LOI_BAC_SI and ban[0]["nguoi"] == "bac_si"
    assert NTC.bam_noi_dung(d) == NTC.BAM_DA_DUYET
    assert HDC.PHAN_CONG["G6"]["G6-AUTO-15"] == "G6-T2|G6-T4|G6-T5|G6-T1"
