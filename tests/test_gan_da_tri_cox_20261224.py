# -*- coding: utf-8 -*-
"""Gán đa trị cho mô hình Cox (24/12/2026). SAP mẫu hứa gán đa trị khi thiếu dữ liệu, nhưng khi phân tích chính là hồi
quy Cox thì G6 chỉ chạy ca đủ dữ liệu; cột cụm khai kèm mô hình Cox bị bỏ qua mà không báo. Khoá: nguy cơ tích luỹ
Nelson–Aalen đúng đáp án tính tay; mô hình gán có biến cố và nguy cơ tích luỹ (White & Royston 2009, PMID 19452569);
hệ số cài sẵn tìm lại được; số gộp là ước lượng chính ở mọi nơi đọc; có cụm thì sai số theo cụm. Dữ liệu mô phỏng."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "tools"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("lifelines")
pytest.importorskip("statsmodels")

import chay_sap_g6 as CS6  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

from tests.test_cau_noi_r_mi_20261122 import CAN_R, _khung_main  # noqa: E402

LOG_HR = {"g": 0.7, "x2": 0.5, "x3": 0.6}
COX = {"thoi_gian": "t", "trung_thoi_diem": "efron"}


def _du_lieu(n: int = 1200, giong: int = 5, ba_nhom: bool = False):
    """Hiệp biến x2 thiếu nhiều hơn ở người CÓ biến cố và ở nhóm 1 (MAR): bỏ người thiếu là mất người có biến cố."""
    r = np.random.default_rng(giong)
    x2 = r.normal(size=n)
    g = r.integers(0, 3, n) if ba_nhom else (r.random(n) < 1 / (1 + np.exp(-0.8 * x2))).astype(int)
    x3 = (r.random(n) < 0.4).astype(int)
    lp = LOG_HR["g"] * (g == 1) + (1.0 * (g == 2) if ba_nhom else 0) + LOG_HR["x2"] * x2 + LOG_HR["x3"] * x3
    den, kiem = r.exponential(1 / (0.05 * np.exp(lp))), r.uniform(2, 30, n)
    d = pd.DataFrame({"record_id": [f"R{i:04d}" for i in range(n)], "t": np.ceil(np.minimum(den, kiem) * 4) / 4,
                      "e": (den <= kiem).astype(int), "g": g, "x2": np.round(x2, 3), "x3": x3})
    d.loc[r.random(n) < 1 / (1 + np.exp(-(-1.6 + 1.2 * d["e"] + 0.6 * (g == 1)))), "x2"] = np.nan
    d.loc[r.random(n) < 0.05, "x3"] = np.nan
    return d


def _mi(d, m: int = 10, **them):
    return RSA.multiple_imputation_model(d, "e", "g", ["x2", "x3"], "binary", n_imputations=m, cox=COX, **them)


# ───────────────────────────── bộ máy ─────────────────────────────
def test_nguy_co_tich_luy_tinh_tay():
    """Năm người, thời gian 2 2 3 5 8, biến cố 1 0 1 1 0: H(2) = 1/5; H(3) = 1/5 + 1/3; H(5) = H(8) = 1/5 + 1/3 + 1/2.
    Người kiểm duyệt đúng lúc có biến cố vẫn nhận mức tăng ở mốc đó; hai biến cố cùng lúc cộng 2/số còn nguy cơ."""
    H = RSA.nguy_co_tich_luy([2, 2, 3, 5, 8], [1, 0, 1, 1, 0])
    assert H == pytest.approx([1 / 5, 1 / 5, 8 / 15, 31 / 30, 31 / 30])
    assert RSA.nguy_co_tich_luy([1, 4, 4, 6], [0, 1, 1, 0]) == pytest.approx([0, 2 / 3, 2 / 3, 2 / 3])


def test_tim_lai_he_so_that_va_khong_mat_nguoi():
    d = _du_lieu(2400)
    mi = _mi(d, 20)
    assert mi["model"] == "cox_mi" and mi["n_total"] == 2400 and mi["n_events"] == int(d["e"].sum())
    for x in mi["results"]:
        lo, hi = np.log(x["CI_95"])
        assert abs(np.log(x["HR"]) - LOG_HR[x["variable"]]) <= 3.5 * (hi - lo) / (2 * 1.96), x
    assert "Nelson–Aalen" in mi["mo_hinh_gan"] and not any(RSA.COT_NGUY_CO_TICH_LUY in str(v) for v in mi.values())


@pytest.mark.parametrize("bo", ["bien_co", "nguy_co"])
def test_mo_hinh_gan_co_bien_co_va_nguy_co_tich_luy(monkeypatch, bo):
    """Bỏ biến cố hay nguy cơ tích luỹ khỏi mô hình gán thì hiệp biến gán ra không còn liên quan với kết cục."""
    thay: list = []
    goc = RSA.BoGanPMM

    class Ghi(goc):
        def __init__(self, bang, *a, **k):
            thay.append(list(getattr(bang, "columns", [])))
            super().__init__(bang, *a, **k)

    monkeypatch.setattr(RSA, "BoGanPMM", Ghi)
    _mi(_du_lieu(400), 2)
    phai_co = "e" if bo == "bien_co" else RSA.COT_NGUY_CO_TICH_LUY
    assert thay and all(phai_co in cot and "t" not in cot for cot in thay)


def test_thieu_thoi_gian_khong_gan_va_duoc_dem():
    d = _du_lieu(600)
    d.loc[d.index[:7], "t"] = np.nan
    mi = _mi(d, 5)
    assert mi["loai_thieu_thoi_gian"] == 7 and mi["n_total"] == 593
    assert "7" in next(x for x in RSA.format_mi_text(mi).splitlines() if "thiếu thời gian" in x)


def test_khong_ai_thieu_thi_khong_gan():
    d = _du_lieu(400).dropna()
    mi = _mi(d, 5)
    assert not mi.get("results") and mi.get("skipped"), mi


def test_theo_cum_thi_sai_so_trong_tung_bo_theo_cum():
    """Mỗi người chép làm ba, ba bản cùng cụm: hệ số không đổi, sai số theo cụm phải rộng hơn hẳn sai số thường."""
    goc = _du_lieu(400).assign(c=lambda x: np.arange(len(x)))
    d = pd.concat([goc] * 3, ignore_index=True)
    thuong, cum = _mi(d, 5), _mi(d, 5, cluster_col="c")
    a, b = thuong["results"][0], cum["results"][0]
    assert a["HR"] == b["HR"] and cum["cluster"] == {"cot": "c", "so_cum": 400} and "cluster" not in thuong
    rong = [np.log(x["CI_95"][1] / x["CI_95"][0]) for x in (a, b)]
    assert rong[1] > 1.4 * rong[0], rong
    it = _mi(d.assign(c=np.arange(len(d)) % 20), 5, cluster_col="c")
    assert "chỉ có 20 cụm" in it["canh_bao"][0] and not cum["canh_bao"]


# ───────────────────────────── dòng lệnh ─────────────────────────────
def _chay(tmp_path: Path, monkeypatch, df, *tham_so: str) -> tuple[dict, Path, str]:
    study = "MI-COX"
    monkeypatch.setattr(RSA, "BASE", tmp_path)
    monkeypatch.setattr(RSA, "_load_checkpoint", lambda st, g: {"g2_status": "LOCKED", "g5_status": "LOCKED"})
    monkeypatch.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
    monkeypatch.setattr(RSA, "_g4_khoa_song", lambda st: (True, "đồ gá: G4 khoá sống"))
    monkeypatch.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
    monkeypatch.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: ("cohort", None))
    monkeypatch.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
    d = tmp_path / "exports" / study
    (d / "05_clean_locked").mkdir(parents=True, exist_ok=True)
    p = d / "05_clean_locked" / "k.csv"
    df.to_csv(p, index=False)
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
           "lock_date": "2026-12-24", "status": "LOCKED_FOR_ANALYSIS", "analysis_allowed": True}
    monkeypatch.setattr(RSA, "_require_locked_analysis_dataset", lambda st, _d: man)
    monkeypatch.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(p), "--study", study, "--gate", "G6",
                                      "--group", "g", "--covariates", "x2,x3", *tham_so])
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra), contextlib.redirect_stderr(ra):
        try:
            RSA.main()
        except SystemExit as e:
            if e.code not in (0, None):
                return {"ma": e.code}, d, ra.getvalue() + str(e.code)
    return json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8")), d, ra.getvalue()


SC = ("--time", "t", "--event", "e")


def test_cli_khai_so_bo_gan_thi_cox_duoc_gan(tmp_path, monkeypatch):
    df = _du_lieu(700)
    khong, _d, _ = _chay(tmp_path / "a", monkeypatch, df, *SC)
    co, d, _ = _chay(tmp_path / "b", monkeypatch, df, *SC, "--n-imputations", "5")
    assert (khong.get("multiple_imputation") or {}).get("model") != "cox_mi", "không khai thì giữ cách chạy cũ"
    assert co["multiple_imputation"]["model"] == "cox_mi" and co["multiple_imputation"]["n_imputations"] == 5
    assert co["survival"]["adjusted"] == khong["survival"]["adjusted"], "ca đầy đủ vẫn báo song song, không đổi số"
    bang = (d / "G6_table5_multiple_imputation.txt").read_text(encoding="utf-8")
    assert "HR (MI)" in bang and "Nelson–Aalen" in bang
    r = (d / "G6_survival_syntax.R").read_text(encoding="utf-8")
    assert "nguy_co_tich_luy <- na_mi$cumhaz" in r and 'pred_mi[, "t"] <- 0' in r and "pool(fit_mi)" in r


def test_cli_cox_kem_cot_cum_thi_tinh_theo_cum(tmp_path, monkeypatch):
    df = _du_lieu(400).assign(c=lambda x: np.arange(len(x)) % 20)
    kq, d, _ = _chay(tmp_path / "a", monkeypatch, df, *SC, "--cot-cum", "c")
    khong, _d, _ = _chay(tmp_path / "b", monkeypatch, df, *SC)
    sv = kq["survival"]
    assert sv["cum"]["cot"] == "c" and sv["cum"]["so_cum"] == 20 and "chỉ có 20 cụm" in sv["canh_bao_cum"]
    assert sv["adjusted"]["HR"] == khong["survival"]["adjusted"]["HR"]
    assert sv["adjusted"]["CI_95"] != khong["survival"]["adjusted"]["CI_95"]
    assert "logrank_p" not in kq["kaplan_meier"] and "logrank_p" in khong["kaplan_meier"]
    r = (d / "G6_survival_syntax.R").read_text(encoding="utf-8")
    assert r.count("cluster = cum_pt") >= 3 and "survdiff" not in r and "is.na(data$cum_pt)" in r
    assert "cụm" in (d / "G6_table3_survival.txt").read_text(encoding="utf-8")


def test_cli_quy_tac_luon_theo_cum_thi_dung(tmp_path, monkeypatch):
    """Quy tắc «luôn theo cụm» đổi hệ số chỉnh và phân phối t theo số cụm có mã: Cox chưa có cách tính đó thì dừng."""
    df = _du_lieu(400).assign(c=lambda x: np.arange(len(x)) % 20, y=lambda x: x["e"])
    kq, d, chu = _chay(tmp_path, monkeypatch, df, *SC, "--outcome", "y", "--outcome-type", "poisson_pr",
                       "--n-imputations", "0", "--cot-cum", "c", "--quy-tac-cum",
                       json.dumps({"kieu": "luon_theo_cum", "thieu_ma": "cum_mot_nguoi", "g_toi_thieu_dien_giai": 10,
                                   "ty_le_lon_nhat": 0.5, "bien_gan_cum": []}))
    assert kq.get("ma") and "luôn theo cụm" in chu and not (d / "G6_analysis_summary.json").exists()


def test_cli_hai_ket_cuc_noi_ro_gan_cho_mo_hinh_nao(tmp_path, monkeypatch):
    df = _du_lieu(500).assign(y=lambda x: (x["e"] == 1).astype(int))
    kq, d, _ = _chay(tmp_path, monkeypatch, df, *SC, "--outcome", "y", "--n-imputations", "3")
    assert kq["multiple_imputation"].get("model") != "cox_mi"
    assert "«y»" in kq["survival"]["pham_vi_gan_da_tri"]
    assert "ca đủ dữ liệu" in (d / "G6_table3_survival.txt").read_text(encoding="utf-8")


# ───────────────────────────── đặc tả G6 ↔ SAP ─────────────────────────────
TS = {"time": "t", "event": "e", "group": "g", "covariates": ["x2"]}


def _tom(ba_nhom: bool = False) -> dict:
    cap = [{"nhom": "1", "chuan": "0", "HR": 2.0, "CI_95": [1.5, 2.7], "p": 0.001},
           {"nhom": "2", "chuan": "0", "HR": 2.6, "CI_95": [1.9, 3.6], "p": 0.001}]
    mi = {"model": "cox_mi", "n_imputations": 20, "n_events": 90,
          "results": [{"variable": "g", "HR": 2.0, "CI_95": [1.5, 2.7], "p": 0.001}]}
    adj = {"HR": 1.8, "CI_95": [1.2, 2.6], "p": 0.004, "n": 300}
    if ba_nhom:
        mi["cap"] = cap
        adj = {"cap": [{**c, "HR": c["HR"] - 0.2} for c in cap], "p_chung": 0.001, "n": 300}
    return {"n_total": 400, "dac_ta_phan_tich": TS, "survival": {"group_col": "g", "crude": adj, "adjusted": adj},
            "multiple_imputation": mi}


def test_uoc_luong_chinh_la_so_gop():
    ts = {**TS, "n_imputations": 20}
    u = CS6._tom_tat_uoc_luong(_tom(), ts)["hr_hieu_chinh"]
    assert (u["HR"], u["gan_da_tri"], u["ca_day_du"]["HR"]) == (2.0, 20, 1.8)
    assert CS6._tom_tat_uoc_luong(_tom(), {**TS, "n_imputations": 0})["hr_hieu_chinh"]["HR"] == 1.8
    c = CS6._tom_tat_uoc_luong(_tom(True), ts)["hr_cap"]
    assert [x["HR"] for x in c["cap"]] == [2.0, 2.6] and c["ca_day_du"]["cap"][0]["HR"] == 1.8
    assert CS6._bang_so_sanh(_tom(), ts)["ty_so"] == {"g": 2.0}
    loi = _tom()
    loi["multiple_imputation"]["khong_hoi_tu"] = True
    ra = CS6._tom_tat_uoc_luong(loi, ts)
    assert ra["hr_hieu_chinh"]["HR"] == 1.8 and "không hội tụ" in ra["mi_khong_chay"]


def test_sap_chot_gan_da_tri_thi_cox_phai_khai_so_bo_gan():
    hd = {"noi_dung": {"du_lieu_thieu": {"phuong_phap": "mi", "phan_tich_chinh": "mi", "m": 20}}}
    pt = [{"id": "MT1", "vai": "chinh", "tham_so": dict(TS)}]
    assert any("n_imputations" in x for x in CS6.kiem_du_lieu_thieu_sap(pt, hd))
    pt[0]["tham_so"]["n_imputations"] = 20
    assert CS6.kiem_du_lieu_thieu_sap(pt, hd) == []


def test_hinh_nhom_nho_dien_giai_doc_so_gop():
    import ban_nop_g7 as BN  # noqa: PLC0415
    import hinh_g6 as HG  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415

    u = CS6._tom_tat_uoc_luong(_tom(), {**TS, "n_imputations": 20})
    bang = HG._bang_tho_hieu_chinh({"phan_tich": [{"id": "MT1", "vai": "chinh", "mo_ta": "Thời gian đến biến cố",
                                                   "uoc_luong": u}]})
    chu = json.dumps(bang, ensure_ascii=False)
    assert "Hiệu chỉnh (Cox, gán đa trị)" in chu and "Hiệu chỉnh (Cox, ca đầy đủ)" in chu
    assert BN.TEN_MO_HINH["cox_mi"] == "hồi quy Cox sau gán đa trị"
    dong = "\n".join(G7._dong_mi_cox_g7(_tom(), _tom()["multiple_imputation"]))
    assert "Nelson–Aalen" in dong and "90" in dong


@pytest.mark.parametrize("ba_nhom, chinh, ca", [(False, [2.0], [1.8]), (True, [2.0, 2.6], [1.8, 2.4])])
def test_dien_giai_doc_hr_gop_va_hr_ca_day_du(tmp_path, monkeypatch, ba_nhom, chinh, ca):
    import dien_giai_ket_qua as DG  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415

    monkeypatch.setattr(G7, "_phan_tich_chinh_g6", lambda *a, **k: "mi")
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps(_tom(ba_nhom)), encoding="utf-8", newline="\n")
    ra = DG.uoc_luong_gan_da_tri("MAU", tmp_path)
    assert [x[0] for x in ra["chinh"]] == chinh and [x[0] for x in ra["ca_day_du"]] == pytest.approx(ca)


# ───────────────────────────── SAP mẫu ─────────────────────────────
@pytest.mark.parametrize("ma, thuoc_do, co", [("cohort", "HR", True), ("rct", "HR", True), ("cohort", "RR", False)])
def test_sap_mau_noi_mo_hinh_gan_song_con(ma, thuoc_do, co):
    import inspect  # noqa: PLC0415

    import run_g4_auto as G4  # noqa: PLC0415

    ts = {k: None for k, v in inspect.signature(G4.generate).parameters.items() if v.default is inspect.Parameter.empty}
    van = G4.generate(**{**ts, "study": "MAU", "topic": "Đề tài mẫu", "design_code": ma, "design_primary": ma,
                         "reporting_std": "STROBE", "n_adjusted": 400, "alpha": 0.05, "power": 0.8, "effect_val": 1.5,
                         "effect_type": thuoc_do, "run_date": "2026-12-24"})
    van = van if isinstance(van, str) else "\n".join(map(str, van))
    assert (G4.DONG_MI_SONG_CON.strip() in van) is co


# ───────────────────────────── R thật ─────────────────────────────
@CAN_R
@pytest.mark.parametrize("ba_nhom, them", [
    (False, []), (True, ["--kieu-nhom", "phan_loai", "--trung-thoi-diem", "breslow"])])
def test_khop_r_that(tmp_path, monkeypatch, ba_nhom, them):
    """Cầu nối R gán bằng cùng thuật toán, viết độc lập: Nelson–Aalen từ survfit, mô hình từ survival::coxph."""
    d = _du_lieu(1200, 5, ba_nhom)
    d.loc[d.index[:7], "t"] = np.nan
    tu_dien = [["Variable / Field Name", "Field Type", "Field Label", "Identifier?"]] + [
        [c, "text", c, ""] for c in d.columns]
    _dd, dc = _khung_main(tmp_path, monkeypatch, "MI-COX", d, tu_dien,
                          [*SC, "--group", "g", "--covariates", "x2,x3", *them])
    gan = [x for x in dc["dong"] if "án đa trị" in x["muc"]]
    assert len(gan) >= 3 and all(x["trang_thai"] == "khop" for x in gan), gan
