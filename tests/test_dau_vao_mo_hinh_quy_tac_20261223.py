"""Luật đầu vào chung của mọi họ mô hình G6 (23/12/2026) — phần KHÔNG nạp bộ máy hồi quy, để mỗi đột biến chạy lại
nhanh: mã 0/1, hiệp biến vắng, ma trận thiếu hạng, kiểm đặc tả, chữ của trị số p, và mỗi hàm mô hình có gọi luật rồi
DỪNG theo luật hay không (đọc cây cú pháp của bộ máy, không so chuỗi). Số của từng họ mô hình ở
test_dau_vao_mo_hinh_tung_ho_20261223.py. Dữ liệu giả, không PII."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bieu_do_chung as BDC  # noqa: E402
import dau_vao_mo_hinh as DV  # noqa: E402

TRONG = float("nan")


# ───────────────────────── biến cố, kết cục nhị phân: chỉ 0/1 ─────────────────────────
@pytest.mark.parametrize("cot", [[0, 1, 0], [0.0, 1.0, TRONG], [True, False], ["0", "1", None], [1, 1], [0, 0],
                                 [TRONG]])
def test_ma_0_1_thi_nhan(cot):
    DV.kiem_01(pd.Series(cot), "bc", "Cox — biến cố", song_con=True)


@pytest.mark.parametrize("cot, ma", [([1, 2, 1], "2"), ([0, 1, 2], "2"), (["Co", "Khong"], "Co, Khong"),
                                     ([0, 1, 9], "9"), ([0, 0.5], "0.5"), ([-1, 1], "-1")])
def test_ma_khac_0_1_thi_loi_neu_ten_cot_va_ma_gap_phai(cot, ma):
    with pytest.raises(DV.LoiDauVao) as e:
        DV.kiem_01(pd.Series(cot), "bc", "Cox — biến cố")
    assert f"Cox — biến cố «bc» phải mã 0/1 (1 = có); dữ liệu có mã {ma} — " in str(e.value)
    assert "cạnh tranh" not in str(e.value)


@pytest.mark.parametrize("cot, song_con, co", [([0, 1, 2], True, True), ([0, 1, 2], False, False),
                                               ([1, 2], True, False), ([0, 1, 3], True, False)])
def test_goi_y_nguy_co_canh_tranh_chi_khi_bien_co_song_con_mang_ca_0_1_2(cot, song_con, co):
    with pytest.raises(DV.LoiDauVao) as e:
        DV.kiem_01(pd.Series(cot), "bc", "Cox — biến cố", song_con=song_con)
    assert ('loai_dac_thu: "canh_tranh"' in str(e.value)) is co


def test_ve_so_01_giu_kieu_so_va_giu_o_trong():
    so = pd.Series([0, 1, 1])
    assert DV.ve_so_01(so) is so
    assert DV.ve_so_01(pd.Series([True, False])).tolist() == [1, 0]
    chu = DV.ve_so_01(pd.Series(["1", None, "0"]))
    assert chu.isna().tolist() == [False, True, False] and chu.dropna().tolist() == [1.0, 0.0]


# ───────────────────────── hiệp biến vắng ─────────────────────────
def test_hiep_bien_vang_thi_dung_va_neu_du_ten_du_thi_tra_nguyen_ven():
    assert DV.hiep_bien_co(["b", "a"], ["a", "b", "c"]) == ["b", "a"]
    assert DV.hiep_bien_co([], ["a"]) == []
    with pytest.raises(DV.LoiDauVao, match="hiệp biến không có trong dữ liệu: tuoii, gioii — sửa tên"):
        DV.hiep_bien_co(["tuoii", "a", "gioii"], ["a"])


# ───────────────────────── ma trận thiếu hạng ─────────────────────────
def _khung(n: int = 40) -> pd.DataFrame:
    r = np.random.default_rng(7)
    return pd.DataFrame({"a": r.normal(size=n), "b": r.normal(size=n) * 1e6, "c": r.integers(0, 2, n).astype(float)})


def test_du_hang_thi_khong_bao_ke_ca_gan_cong_tuyen():
    X = _khung()
    X["gan"] = X["a"] + np.random.default_rng(1).normal(size=len(X)) * 1e-4  # tương quan 0,99999999 vẫn ước lượng được
    assert DV.cot_phu_thuoc(X) == [] and DV.loi_thieu_hang(X) == ""


@pytest.mark.parametrize("them, nhom", [
    (lambda X: 2 * X["a"], ["moi", "a"]), (lambda X: X["a"] + X["b"], ["moi", "a", "b"]),
    (lambda X: 1 - X["c"], ["moi", "c"]), (lambda X: 0 * X["a"] + 7, ["moi"]), (lambda X: 0 * X["a"], ["moi"])])
def test_thieu_hang_neu_dung_cot_hang_va_cac_bien_phu_thuoc_nhau(them, nhom):
    X = _khung()
    X["moi"] = them(X)
    assert DV.cot_phu_thuoc(X) == [nhom]
    cau = DV.loi_thieu_hang(X)
    assert cau.startswith("ma trận dự báo suy biến") and "bỏ biến thừa khỏi mô hình theo SAP" in cau
    assert ("cột hằng (một giá trị duy nhất): moi" in cau) is (len(nhom) == 1)
    assert all(f"«{t}»" in cau for t in nhom) or len(nhom) == 1


def test_hai_quan_he_thi_bao_ca_hai():
    X = _khung().assign(a2=lambda d: 3 * d["a"], c2=lambda d: d["c"] * 5)
    assert DV.cot_phu_thuoc(X) == [["a2", "a"], ["c2", "c"]]


def test_ghep_cap_xet_trong_bo():
    """Hồi quy có điều kiện khử hằng số của từng bộ: cột chỉ đổi giữa các bộ, hoặc cột = cột khác + hằng số của bộ, đều
    không ước lượng được dù ma trận chung đủ hạng."""
    X, bo = _khung(), np.repeat(np.arange(10), 4)
    X["lech_bo"] = X["a"] + bo * bo
    X["cua_bo"] = (bo % 3).astype(float)
    assert DV.cot_phu_thuoc(X) == [] and DV.cot_phu_thuoc(X, bo) == [["lech_bo", "a"], ["cua_bo"]]


def test_quan_he_trong_du_lieu_va_quan_he_chi_do_bo_nguoi_thieu_so_lieu():
    """Phân tích ca đầy đủ bỏ người thiếu `d`; ở người còn lại `c` chỉ còn một mức. Bộ dữ liệu không thiếu hạng ⇒ gán đa
    trị vẫn chạy được, không dừng cả lượt; còn `a2 = 2·a` đúng ở mọi người ⇒ dừng."""
    df = _khung(60)
    df["d"] = np.where(df["c"] == 1, np.nan, np.random.default_rng(2).normal(size=60))
    assert DV.loi_thieu_hang(DV.ma_tran(df.dropna(), ["a", "c", "d"])) != ""
    assert DV.loi_thieu_hang_du_lieu(df, ["a", "c", "d"]) == ""
    df["a2"] = 2 * df["a"]
    assert "«a2» là tổ hợp tuyến tính của «a»" in DV.loi_thieu_hang_du_lieu(df, ["a", "c", "d", "a2"])


def test_quan_he_trong_bo_ghep_bao_tren_du_lieu_goc():
    """Hai biến lệch nhau một hằng số của bộ, có người thiếu số liệu: gán đa trị gán riêng từng biến nên bộ đã gán không
    còn thiếu hạng tuyệt đối ⇒ phải bắt trên dữ liệu gốc. Biến hằng trong mọi bộ để bộ máy báo bằng câu riêng."""
    df = _khung(40).assign(bo=np.repeat(np.arange(10), 4))
    df["lech_bo"], df["cua_bo"] = df["a"] + df["bo"] ** 2, df["bo"] % 3
    df.loc[[1, 6, 11], "a"] = np.nan
    assert DV.loi_thieu_hang_du_lieu(df, ["a", "c", "lech_bo", "cua_bo"]) == ""
    cau = DV.loi_thieu_hang_du_lieu(df, ["a", "c", "lech_bo", "cua_bo"], "bo")
    assert "«lech_bo» là tổ hợp tuyến tính của «a»" in cau and "cua_bo" not in cau


def test_cot_chu_thanh_bien_gia_nhu_mo_hinh():
    df = _khung().assign(chu=lambda d: np.where(d["c"] == 1, "Nu", "Nam"))
    assert "«chu_Nu» là tổ hợp tuyến tính của «c»" in DV.loi_thieu_hang_du_lieu(df, ["a", "c", "chu"])
    assert DV.loi_thieu_hang_du_lieu(df, ["a", "chu"]) == ""  # bỏ mức đầu ⇒ một biến chữ không tự thiếu hạng


# ───────────────────────── lớp kiểm đặc tả ─────────────────────────
DA_KHAI = {"y", "nhom", "tuoi", "gioi", "tuoi_nhom"}


@pytest.mark.parametrize("ts, vang", [
    ({"covariates": ["tuoi", "gioii"]}, "gioii"), ({"covariates": ["Tuoi", "gioi"]}, None),
    ({"loai_bo_sung": "poisson_chia_nhom", "cau_hinh": {"covariates": ["tuoii"]}}, "tuoii"),
    ({"covariates": ["tuoi"], "quy_tac_epv": {"buoc": [{"thay": {"tuoi": "tuoi_nhomm"}}, {"bo": ["gioi"]}]}},
     "tuoi_nhomm"),
    ({"covariates": ["tuoi"], "quy_tac_epv": {"buoc": [{"thay": {"tuoi": "tuoi_nhom"}}]}}, None)])
def test_dac_ta_hiep_bien_khong_co_trong_tu_dien_la_loi(ts, vang):
    loi = DV.kiem_dac_ta([{"id": "PT", "tham_so": ts}], DA_KHAI)
    assert loi == [] if vang is None else (
        len(loi) == 1 and loi[0].startswith(f"PT: hiệp biến không có trong từ điển biến của đề tài: {vang} — sửa tên"))


def test_chua_co_tu_dien_thi_khong_ket_luan():
    assert DV.kiem_dac_ta([{"id": "PT", "tham_so": {"covariates": ["la"]}}], set()) == []


def test_kiem_cua_chay_sap_g6_bao_truoc_khi_chay(tmp_path):
    """Đường thật: đặc tả của đề tài giả; từ điển có ô chọn `trieu_chung` nên cột `trieu_chung___2` là tên hợp lệ."""
    import chay_sap_g6 as CS  # noqa: PLC0415

    from tests.test_chay_sap_g6_20261114 import _dac_ta, _de_tai  # noqa: PLC0415

    d = _de_tai(tmp_path)
    tu_dien = d / "G5_REDCap_dictionary_SAP.csv"
    with open(tu_dien, "a", encoding="utf-8", newline="") as f:
        f.write('trieu_chung,f,checkbox,tc,"1, a | 2, b",,,\n')
    dt = _dac_ta(d)

    def loi() -> list:
        return [x for x in CS.kiem_dac_ta(d, dt, xet_neo=False)["loi"] if "từ điển biến" in x]

    dt["phan_tich"][0]["tham_so"]["covariates"] = ["kg", "trieu_chung___2", "hop_le"]
    assert loi() == []
    dt["phan_tich"][0]["tham_so"]["covariates"] = ["kg", "kgg"]
    assert loi() == ["chinh: hiệp biến không có trong từ điển biến của đề tài: kgg — sửa tên trong đặc tả hoặc khai "
                     "biến (từ điển G5 / `_bien-phai-sinh.csv`)"]
    tu_dien.unlink()
    assert loi() == []


# ───────────────────────── chữ của trị số p ─────────────────────────
@pytest.mark.parametrize("p, bang, dong", [
    (0.0, "< 0,001", "p < 0,001"), (0.0004, "< 0,001", "p < 0,001"), (0.001, "0.001", "p = 0.001"),
    (0.0312, "0.0312", "p = 0.0312"), (None, "None", "p = None"), ("?", "?", "p = ?")])
def test_p_nho_khong_bao_gio_in_thanh_0(p, bang, dong):
    assert (BDC.p_trong_bang(p), BDC.p_lien_dong(p)) == (bang, dong)


# ───────────────────────── bộ máy có gọi luật và dừng theo luật không ─────────────────────────
MA_NGUON = {t: ast.parse((ROOT / "tools" / f"{t}.py").read_text(encoding="utf-8"))
            for t in ("run_stats_analysis", "nhom_nhieu_muc", "cox_vi_pham_ph")}
HAM = {n.name: n for n in MA_NGUON["run_stats_analysis"].body if isinstance(n, ast.FunctionDef)}
CO_HIEP_BIEN = ("firth_logistic_model", "firth_bootstrap_cum_model", "firth_conditional_logit_model",
                "multivariate_model", "conditional_logit_model", "poisson_pr_model", "multiple_imputation_model",
                "survival_model", "ordinal_model", "linear_hc3")
CO_MA_01 = ("firth_logistic_model", "firth_bootstrap_cum_model", "firth_conditional_logit_model", "mo_ta_bien_co_hiem",
            "multivariate_model", "conditional_logit_model", "poisson_pr_model", "multiple_imputation_model",
            "survival_model", "kaplan_meier_summary", "loi_dau_vao")
CO_MA_TRAN = ("firth_logistic_model", "firth_bootstrap_cum_model", "firth_conditional_logit_model",
              "multivariate_model", "conditional_logit_model", "poisson_pr_model", "ordinal_model", "linear_hc3",
              "_mi_ghep_cap", "_mi_tu_lap", "survival_model", "_cox_cach_tinh_sap")


def _goi_dv(nut: ast.AST, ten: str) -> bool:
    return (isinstance(nut, ast.Call) and isinstance(nut.func, ast.Attribute) and nut.func.attr == ten
            and isinstance(nut.func.value, ast.Name) and nut.func.value.id == "DV")


@pytest.mark.parametrize("ham", CO_HIEP_BIEN)
def test_moi_ham_mo_hinh_khong_tu_bo_hiep_bien_vang(ham):
    assert any(_goi_dv(n, "hiep_bien_co") for n in ast.walk(HAM[ham]))


def test_khong_con_loc_hiep_bien_im_lang_trong_ham_mo_hinh():
    """`[c for c in covariates if c in df.columns]` là dòng đã bỏ biến của SAP không một lời báo."""
    con = [f"{ten}:{n.lineno}" for ten, h in HAM.items() if ten != "main" for n in ast.walk(h)
           if isinstance(n, ast.ListComp) and ast.unparse(n.generators[0].iter) == "covariates"
           and "df.columns" in " ".join(ast.unparse(i) for i in n.generators[0].ifs)]
    assert con == []


@pytest.mark.parametrize("ham", CO_MA_01)
def test_moi_ham_dem_bien_co_deu_kiem_ma_01(ham):
    assert any(isinstance(n, ast.Expr) and _goi_dv(n.value, "kiem_01") for n in ast.walk(HAM[ham]))


@pytest.mark.parametrize("ham", CO_MA_TRAN)
def test_moi_ham_khop_mo_hinh_dung_khi_ma_tran_thieu_hang(ham):
    """Câu lỗi phải dẫn tới DỪNG: thân `if` trả {"error": …} hoặc ném lỗi, không chỉ ghi lại rồi khớp tiếp."""
    nhanh = [n for n in ast.walk(HAM[ham]) if isinstance(n, ast.If) and isinstance(n.test, ast.NamedExpr)
             and _goi_dv(n.test.value, "loi_thieu_hang")]
    assert nhanh
    for n in nhanh:
        dau = n.body[0]
        assert isinstance(dau, ast.Raise) or (isinstance(dau, ast.Return) and "'error': loi" in ast.unparse(dau))


def test_gan_da_tri_va_main_xet_thieu_hang_ngay_trong_du_lieu():
    assert any(_goi_dv(n, "loi_thieu_hang_du_lieu") for n in ast.walk(HAM["multiple_imputation_model"]))
    assert any(_goi_dv(n, "loi_thieu_hang_du_lieu") for n in ast.walk(HAM["loi_dau_vao"]))
    goi = [n for n in ast.walk(HAM["main"]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
           and n.func.id == "loi_dau_vao"]
    assert len(goi) == 1


def _p_tho(ham: ast.AST) -> list[int]:
    """Dòng có ô `{…['p']}` in thẳng trong chuỗi. Bỏ qua: tên `p` đã đổi bằng `p_trong_bang` ngay trong hàm, và câu nói
    p từ 0,05 trở lên."""
    khoa = {"p", "p_value", "logrank_p", "fisher_p_hai_phia"}
    da_doi = any(isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "p" and "p_trong_bang(" in
                 ast.unparse(n.value) for n in ast.walk(ham))
    ra = []
    for chuoi in (n for n in ast.walk(ham) if isinstance(n, ast.JoinedStr)):
        for o, sau in zip(chuoi.values, [*chuoi.values[1:], None]):
            if not isinstance(o, ast.FormattedValue) or (isinstance(sau, ast.Constant)
                                                         and str(sau.value).startswith(" ≥ 0,05")):
                continue
            v = o.value
            lay = (v.slice if isinstance(v, ast.Subscript) else v.args[0] if isinstance(v, ast.Call) and v.args
                   and isinstance(v.func, ast.Attribute) and v.func.attr == "get" else None)
            if (isinstance(lay, ast.Constant) and lay.value in khoa) or (
                    isinstance(v, ast.Name) and v.id in khoa and not da_doi):
                ra.append(o.lineno)
    return ra


@pytest.mark.parametrize("tep", MA_NGUON)
def test_khong_con_cho_nao_in_tri_so_p_tho(tep):
    """In thẳng ⇒ p rất nhỏ ra «0.0». Phải qua `p_trong_bang` hoặc `p_lien_dong`."""
    assert [f"{h.name}:{d}" for h in MA_NGUON[tep].body if isinstance(h, ast.FunctionDef) for d in _p_tho(h)] == []
