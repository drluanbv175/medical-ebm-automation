"""Cách tính SAP định trước ở G6 (23/12/2026) — phần CHỈ CẦN numpy/pandas: phân tích gộp Mantel–Haenszel, bộ máy Cox
`cox_cach_tinh`, kịch bản R và kết quả SPSS THẬT. Không nạp lifelines nên mỗi đột biến chạy nhanh; phần đi qua
`run_stats_analysis` ở `test_cach_tinh_sap_g6_20261223.py`. Số tham chiếu và nguồn gốc: xem đầu tệp đó."""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import cox_cach_tinh as CT  # noqa: E402
import doi_chung_da_thiet_ke as DC  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

FX = ROOT / "tests" / "fixtures"
GOP = {"loai_dac_thu": "gop", "nhan_nghien_cuu": "s", "su_kien_can_thiep": "a", "n_can_thiep": "n1",
       "su_kien_chung": "c", "n_chung": "n0"}


# ───────────────────────────────── bộ máy Cox ─────────────────────────────────
def _bang() -> pd.DataFrame:
    """120 hồ sơ tất định, trùng thời điểm dày (85 biến cố trên 27 mốc) — Breslow và Efron khác nhau rõ."""
    n = range(120)
    return pd.DataFrame({"t": [(i * 7) % 23 + 1 + (i % 3 == 0) * 4 for i in n], "e": [int((i * 5) % 7 > 1) for i in n],
                         "g": [i % 3 for i in n], "x": [(i * 11) % 17 for i in n]})


@pytest.fixture(scope="module")
def bang() -> pd.DataFrame:
    return _bang()


#: R: coxph(Surv(t, e) ~ factor(g) + x, ties = …) trên đúng bảng trên — hệ số, sai số chuẩn, 2 so 1 (đổi mức chuẩn),
#: Wald
R_COX = {"breslow": {"beta": (0.73045781732, 0.815744202874, -0.00503369976561),
                     "se": (0.288921383285, 0.290778611275, 0.0225097543779),
                     "2so1": (0.0852863855534, 0.265592667573), "wald": 9.09264633881,
                     "schoenfeld": (0.155064288955, 1.69781821469)},
         "efron": {"beta": (0.764814755772, 0.853081114963, -0.00503490479704),
                   "se": (0.290366011779, 0.292189954804, 0.0225069701656),
                   "2so1": (0.0882663591912, 0.265670526234), "wald": 9.83323844465,
                   "schoenfeld": (0.0718177139871, 1.69521635109)}}


@pytest.mark.parametrize("cach", ["breslow", "efron"])
def test_cox_chung_trung_r_survival(bang, cach):
    X = np.column_stack([bang.g == 1, bang.g == 2, bang.x]).astype(float)
    k, r = CT.khop(bang.t, bang.e, X, cach), R_COX[cach]
    assert np.allclose(k["beta"], r["beta"], atol=1e-9) and np.allclose(np.sqrt(np.diag(k["V"])), r["se"], atol=1e-9)
    c21 = CT.tuong_phan(k, 2, [0, 1, 2])[2]
    assert (c21["nhom"], c21["chuan"]) == ("2", "1") and np.allclose((c21["b"], c21["se"]), r["2so1"], atol=1e-9)
    assert CT.wald_chung(k, [0, 1])["chi2"] == pytest.approx(r["wald"], abs=1e-8)
    assert (CT.kiem_schoenfeld(k, [0, 1])["chi2"], CT.kiem_schoenfeld(k, [2])["chi2"]) == pytest.approx(
        r["schoenfeld"], abs=1e-7)


# ───────────────────────────────── bộ máy gộp ─────────────────────────────────
A = ((12, 100, 20, 100), (8, 80, 10, 85), (15, 120, 14, 118), (3, 60, 9, 62), (20, 150, 35, 148))


def _hang(sua: dict | None = None, nhom: str = "") -> list[dict]:
    ra = []
    for i, x in enumerate(A):
        a, n1, c, n0 = (sua or {}).get(i, x)
        ra.append({"s": f"NC{i + 1}", "a": a, "n1": n1, "c": c, "n0": n0, **({"g": nhom[i]} if nhom else {})})
    return ra


def _mh(hang: list, **them) -> dict:
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    return P.tinh("gop", hang, ts | {"cach_gop": "mantel_haenszel"} | them)


def test_gop_mantel_haenszel_trung_metafor_va_meta():
    """metafor::rma.mh + meta::metabin(method = "MH", Q.Cochrane = TRUE, method.tau = "DL", settings RevMan 5)."""
    k = _mh(_hang())
    assert (k["rr_gop_co_dinh"], k["q"]) == pytest.approx((0.660182, 3.6106), abs=5e-5)
    o0 = _mh(_hang({1: (0, 80, 5, 85)}))  # có ô 0: M–H trên số đếm gốc, chỉ yᵢ, vᵢ cộng 0,5
    assert o0["rr_gop_co_dinh"] == pytest.approx(0.599480, abs=5e-7)
    assert (o0["q"], o0["tau2"]) == pytest.approx((4.970938, 0.03989875), abs=5e-7)
    assert (o0["rr_gop_ngau_nhien"], *o0["ci_95"]) == pytest.approx((0.620575, 0.419062, 0.918989), abs=5e-7)
    day = _mh(_hang({1: (80, 80, 70, 85)}))  # một nhánh mọi người có biến cố
    assert (day["rr_gop_co_dinh"], day["q"], day["tau2"]) == pytest.approx((0.905050, 39.83556, 0.5443518), abs=5e-6)


def test_gop_mantel_haenszel_khong_tu_loai_nghien_cuu():
    with pytest.raises(P.TuChoi, match=r"NC2.*SAP định trước"):
        _mh(_hang({1: (0, 80, 0, 85)}))
    with pytest.raises(P.TuChoi, match="cach_gop phải thuộc"):
        _mh(_hang(), cach_gop="peto")


def test_gop_mac_dinh_khong_doi():
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    md = P.tinh("gop", _hang(), ts)
    assert md == P.tinh("gop", _hang(), {**ts, "cach_gop": "nghich_dao"}) and "cach_gop" not in md
    assert md["rr_gop_co_dinh"] == pytest.approx(0.66461991, abs=1e-8)
    assert md["phuong_phap"] == "DerSimonian–Laird (ngẫu nhiên) + nghịch đảo phương sai (cố định); RR, log"


def test_polyphenol_ra_dung_so_revman_ca_phan_nhom():
    """Bài polyphenol (đối chứng công khai): I² bài in 68%, bộ máy mặc định 54% — cách RevMan ra đúng số bài."""
    df = pd.read_csv(FX / "doi_chung_cong_khai" / "gop_polyphenol.csv")
    k = P.gop(df.to_dict("records"), *DC.GOP_COT, phan_nhom="nhom", cach_gop="mantel_haenszel")
    r = DC.gop_revman(df)
    assert (k["rr_gop_ngau_nhien"], *k["ci_95"], k["i2_pct"]) == pytest.approx((r["rr"], *r["ktc"], r["i2"]), abs=1e-6)
    assert round(k["i2_pct"]) == 68 and round(P.gop(df.to_dict("records"), *DC.GOP_COT)["i2_pct"]) == 54
    con = {str(n["ma"]): n for n in k["phan_nhom"]["nhom"]}
    assert len(con) == 4
    for ma, g in df.groupby("nhom"):
        assert con[str(ma)]["rr"] == pytest.approx(DC.gop_revman(g)["rr"], abs=1e-6), ma


def test_bang_gop_va_kich_ban_r_spss_noi_dung_cach_tinh():
    ts = {k: v for k, v in GOP.items() if k != "loai_dac_thu"}
    dl = Path("/tmp/dl.csv")
    mh, md = {**ts, "cach_gop": "mantel_haenszel"}, ts
    r_mh, r_md = (P.kich_ban_r("gop", x, dl, Path("/tmp/kq.txt")) for x in (mh, md))
    assert "rma.mh(" in r_mh and "correct = FALSE" in r_mh and "tau2 = t2" in r_mh
    assert "rma.mh(" not in r_md and 'metafor::rma(yi, vi, data = es, method = "DL")' in r_md
    sps_mh, sps_md = (P.kich_ban_spss("gop", x, dl, Path("/tmp/kq.txt")) for x in (mh, md))
    assert "LN(smhr / smhs)" in sps_mh and "smhr" not in sps_md and "COMPUTE qi = wi * (yi - swy / sw) ** 2." in sps_md
    van = P.md_ket_qua("X", "G6", "gop", P.tinh("gop", _hang(), mh), None)
    assert "- Cách tính: Mantel–Haenszel" in van and "(SAP định trước)" in van
    assert "RR cố định Mantel–Haenszel = 0,66" in van
    van = P.md_ket_qua("X", "G6", "gop", P.tinh("gop", _hang(), md), None)
    assert "- Cách tính: DerSimonian–Laird (ngẫu nhiên) + nghịch đảo phương sai" in van and "SAP định trước" not in van


# ───────────────────────────────── kiểm chéo R và SPSS ─────────────────────────────────
def _dt_cox(**them) -> dict:
    return {"outcome": None, "group": "g", "covariates": ["x"], "outcome_type": "auto", "time": "t", "event": "e",
            "cot_cum": None, "don_vi_phoi_nhiem": None, **them}


def test_script_r_khop_cach_tinh(tmp_path):
    def vb(**them) -> str:
        return R.sinh_script_r("Z", tmp_path / "k.csv", "ab" * 32, tmp_path / "r.json", _dt_cox(**them), "auto", None)

    md, br = vb(), vb(trung_thoi_diem="breslow", cox_nhieu_nhanh="chung")
    # 24/12/2026: hai lời gọi Cox đi qua một hàm `khop_cox(công thức, dữ liệu, cách, cụm)` ⇒ xét tham số của TỪNG lời
    # gọi và việc hàm ấy đưa nó xuống cả hai nhánh coxph (có cụm, không cụm)
    def cach(v: str) -> list[str]:
        return [m for d in v.splitlines() if "<- khop_cox(" in d for m in re.findall(r'k\$df, "(\w+)", cum_cox\)', d)]

    assert all(v.count("survival::coxph(ct, data = df, ties = cach") == 2 for v in (md, br))
    assert cach(md) == ["efron"] * 2 and "COX_CHUNG <- FALSE" in md and "breslow" not in md
    assert cach(br) == ["breslow"] * 2 and "COX_CHUNG <- TRUE" in br and "@@" not in br
    # R chạy khác cách đã khai ⇒ báo lệch đặc tả; tóm tắt cũ không ghi ≡ Efron
    assert R._dac_ta_lech(_dt_cox(), _dt_cox(trung_thoi_diem="efron")) == []
    assert any("trung_thoi_diem" in x for x in R._dac_ta_lech(_dt_cox(trung_thoi_diem="breslow"), _dt_cox()))


def test_spss_that_khop_tung_cap_khi_breslow():
    goc = FX / "spss_oxml" / "cox_chung"
    m = json.loads((goc / "kq.json").read_text(encoding="utf-8"))
    sv, dt = m["sv"], m["dt"]
    kq = S.doc_ket_qua(goc, dt, {"bien": [{"cot": c, "ten": c, "so": True} for c in ("nhom", "tuoi", "gioi")]})
    dong = [x for x in S.doi_chieu({"survival": sv, "dac_ta_phan_tich": dt}, kq) if "Cox" in x["muc"]]
    assert len(dong) == 6 and {x["trang_thai"] for x in dong} == {"khop"}
    assert [x["spss"]["uoc_luong"] for x in dong if "thô" in x["muc"].casefold()] == pytest.approx(
        [1.445, 1.771, 1.226], abs=5e-4)
    # một cặp lệch 5% sai số chuẩn: cùng Breslow ⇒ LỆCH thật; chỉ khi Python chạy Efron mới được ghi «khác phương pháp»
    sai = json.loads(json.dumps(sv))
    c = sai["crude"]["cap"][2]
    se = math.log(c["CI_95"][1] / c["CI_95"][0]) / (2 * 1.959964)
    c["HR"] = c["HR"] * math.exp(0.05 * se)
    for cach, can in (("breslow", "lech"), ("efron", "lech_nho")):
        sai["trung_thoi_diem"] = cach
        xau = [x for x in S.doi_chieu({"survival": sai, "dac_ta_phan_tich": dt}, kq) if "Cox" in x["muc"]]
        assert [x["trang_thai"] for x in xau].count("khop") == 5
        assert [x["trang_thai"] for x in xau if x["trang_thai"] != "khop"] == [can]
        assert ("Breslow (SPSS)" in xau[0]["ghi_chu"]) is (cach == "efron")
