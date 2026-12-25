"""24/12/2026 — bài ca bắt chéo đếm NGƯỜI, không đếm cửa sổ; bài ghép cặp cá thể báo ước lượng thô CÓ ĐIỀU KIỆN.

Đọc trọn bài ca bắt chéo như phản biện: 298 người bệnh × 3 cửa sổ in thành «894 người được phân tích», sơ đồ kể thêm
736 «chứng tiềm năng» không hề tuyển, Bảng 1 in tuổi và giới của cùng những người đó ở hai cột «ca» và «chứng», mã bộ
ghép thành một đặc điểm nền; 60/60 bài giả lập vẫn «đạt». Bài ghép cặp cá thể in OR của bảng 2 × 2 bỏ qua bộ ghép làm
«ước lượng thô»; bài ghép cặp biến cố hiếm không có ước lượng thô có điều kiện vì mô hình phạt Firth một hệ số luôn báo
lỗi."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GOC / "tools"), str(GOC / "tests"), str(GOC)]

import ban_nop_g7 as BN  # noqa: E402
import bien_the_thiet_ke as BT  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import che_o_nho as CON  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import hinh_g6 as HG  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import khung_bieu_bang as KBB  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import run_g7_auto as G7  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402
import ve_bieu_do as VB  # noqa: E402

DE_TAI = "THU-CA-BAT-CHEO"
TEN = BT.BIEN_THE["case_crossover"]["tu_doi_chung"]
META = {"gate_params": {"G1": {BT.KHOA_G1: {"ma": "case_crossover"}}}}
N_NGUOI, N_DONG = 60, 180
BIEN = ["nsaid", "chong_dong", "tuoi", "gioi", "loet", "ma_bo", "thu_tu"]


def _df(n: int = N_NGUOI, hat: int = 5) -> pd.DataFrame:
    """n người bệnh, mỗi người một cửa sổ nguy cơ (thứ tự 0) và hai cửa sổ đối chứng (1 gần, 2 xa)."""
    rng = np.random.default_rng(hat)
    dong = []
    for i in range(n):
        tuoi, gioi, loet = int(rng.integers(60, 90)), int(rng.integers(0, 2)), int(rng.random() < 0.3)
        for t in range(3):
            dong.append({"ma_bo": i + 1, "thu_tu": t, "ca": int(t == 0), "tuoi": tuoi, "gioi": gioi, "loet": loet,
                         "nsaid": int(rng.random() < (0.5, 0.25)[t > 0]), "chong_dong": int(rng.random() < 0.3)})
    return pd.DataFrame(dong)


def _chay_g6(goc: Path, df: pd.DataFrame, meta: dict, them: tuple = ()) -> Path:
    """`run_stats_analysis.main` thật trên dữ liệu ghép cặp cá thể, các cổng trước giả đã khoá."""
    d = goc / "exports" / DE_TAI
    (d / "05_clean_locked").mkdir(parents=True)
    (d / "study_meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    k = d / "05_clean_locked" / "k.csv"
    df.to_csv(k, index=False)
    sha = hashlib.sha256(k.read_bytes()).hexdigest()
    man = {"locked_dataset_path": "05_clean_locked/k.csv", "sha256": sha, "status": "LOCKED_FOR_ANALYSIS",
           "analysis_allowed": True, "locked_at": "2026-12-01T08:00:00"}
    (d / "DATA_LOCK_manifest.json").write_text(json.dumps(man), encoding="utf-8", newline="\n")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(RSA, "BASE", goc)
        mp.setattr(RSA, "_load_checkpoint", lambda study, gate: {"g2_status": "LOCKED", "g5_status": "LOCKED"})
        mp.setattr(RSA, "_ledger_approved", lambda *a, **k: True)
        mp.setattr(RSA, "_g4_khoa_song", lambda study: (True, "giả lập: G4 khoá sống"))
        mp.setattr(RSA.GC, "g2_quality_contract_satisfied", lambda *a, **k: True)
        mp.setattr(RSA.GC, "resolve_design_code", lambda *a, **k: ("case_control", None))
        mp.setattr(RSA.G5Q, "evaluate_study", lambda *a, **k: {"status": RSA.G5Q.STATUS_LOCKED})
        mp.setattr(RSA, "_require_locked_analysis_dataset", lambda study, _d: man)
        mp.setattr(sys, "argv", ["run_stats_analysis.py", "--data", str(k), "--study", DE_TAI, "--gate", "G6",
                                 "--outcome", "ca", "--group", "nsaid", "--covariates", "chong_dong",
                                 "--outcome-type", "binary", "--bo-ghep", "ma_bo", *them])
        with contextlib.redirect_stdout(io.StringIO()):
            RSA.main()
    return d


@pytest.fixture(scope="module")
def ca_bat_cheo(tmp_path_factory):
    pytest.importorskip("statsmodels")
    d = _chay_g6(tmp_path_factory.mktemp("cbc"), _df(), META)
    return d, json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ghep_cap(tmp_path_factory):
    """Cùng dữ liệu, KHÔNG khai biến thể: bệnh–chứng ghép cặp cá thể thường (mỗi dòng một người)."""
    pytest.importorskip("statsmodels")
    d = _chay_g6(tmp_path_factory.mktemp("gc"), _df(), {"gate_params": {"G1": {}}})
    return d, json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))


# ───────────────────────────── bộ máy G6 ─────────────────────────────
def test_dem_tu_doi_chung_chi_khi_khai_va_co_cot_ma_nguoi():
    k = RSA.dem_tu_doi_chung(_df(), "ma_bo", TEN)
    assert (k["n_nguoi"], k["n_dong"], k["nguoi"], k["dong"]) == (60, 180, "người bệnh", "cửa sổ thời gian")
    assert RSA.dem_tu_doi_chung(_df(), "ma_bo", None) is None
    assert RSA.dem_tu_doi_chung(_df(), None, TEN) is None and RSA.dem_tu_doi_chung(_df(), "khong_co", TEN) is None


def test_g6_that_dem_nguoi_va_tach_dac_diem_khong_doi(ca_bat_cheo):
    _, tt = ca_bat_cheo
    assert (tt["n_total"], tt["tu_doi_chung"]["n_nguoi"], tt["tu_doi_chung"]["n_dong"]) == (N_DONG, N_NGUOI, N_DONG)
    tb = tt["theo_benh"]
    # cửa sổ nguy cơ đứng trước, đúng số cửa sổ; chỉ phơi nhiễm và biến đổi theo cửa sổ
    assert tb["table1"]["n_per_group"] == {"cửa sổ nguy cơ": N_NGUOI, "cửa sổ đối chứng": 2 * N_NGUOI}
    assert [r["variable"] for r in tb["table1"]["rows"]] == ["nsaid", "chong_dong"]
    assert {r["test"] for r in tb["table1"]["rows"]} == {
        "không kiểm định (các cửa sổ thời gian của cùng một người)"}
    # đặc điểm không đổi: một cột, mỗi người đếm một lần
    assert tb["dac_diem_nguoi"]["n_per_group"] == {"Toàn bộ": N_NGUOI}
    assert [r["variable"] for r in tb["dac_diem_nguoi"]["rows"]] == ["tuoi", "gioi", "loet"]
    df = _df()
    co = tb["phoi_nhiem"]["nhom"]
    assert co["cửa sổ nguy cơ"]["events"] == int(df.loc[df["ca"] == 1, "nsaid"].sum())
    assert co["cửa sổ đối chứng"] == {"n": 120, "events": int(df.loc[df["ca"] == 0, "nsaid"].sum()),
                                      "pct": co["cửa sổ đối chứng"]["pct"]}


def test_ghep_cap_thuong_giu_hai_nhom_va_moi_dong_mot_nguoi(ghep_cap):
    _, tt = ghep_cap
    assert "tu_doi_chung" not in tt and "dac_diem_nguoi" not in tt["theo_benh"]
    assert tt["theo_benh"]["table1"]["n_per_group"] == {"ca bệnh": 60, "chứng": 120}
    assert {"tuoi", "gioi"} <= {r["variable"] for r in tt["theo_benh"]["table1"]["rows"]}


@pytest.mark.parametrize("ten", ["ca_bat_cheo", "ghep_cap"])
def test_ma_bo_ghep_va_thu_tu_dong_khong_vao_bang_1(request, ten):
    """Năm bài ghép cặp từng in «Mã bộ ghép: 149,50 [75,00–224,00]» như một đặc điểm của người bệnh."""
    d, tt = request.getfixturevalue(ten)
    bang = [tt["table1"], tt["theo_benh"]["table1"], tt["theo_benh"].get("dac_diem_nguoi") or {"rows": []}]
    assert not {"ma_bo", "thu_tu"} & {r["variable"] for t in bang for r in t["rows"]}
    van = (d / "G6_table1_descriptive.txt").read_text(encoding="utf-8")
    assert "ma_bo" not in van.split("⚠")[0] and "KHÔNG vào bảng" not in van


def test_cot_thu_tu_trong_bo_khong_ket_luan_khi_it_bo_va_khong_nham_dac_diem():
    df = _df()
    assert RSA.cot_thu_tu_trong_bo(df, "ma_bo") == ["thu_tu"]
    assert RSA.cot_thu_tu_trong_bo(df[df["ma_bo"] <= 9], "ma_bo") == []  # dưới 10 bộ: có thể chỉ là tình cờ
    assert RSA.cot_thu_tu_trong_bo(df.assign(thu_tu=df["thu_tu"].where(df.index != 4)), "ma_bo") == []


def test_ma_cum_nhieu_muc_chi_bo_khi_sap_khong_tu_khai():
    df = _df().assign(khoa=lambda t: t["ma_bo"] % 14, co_so=lambda t: t["ma_bo"] % 3)
    assert RSA.cot_ma_bang1(df, None, "khoa", False) == ("khoa",)
    assert RSA.cot_ma_bang1(df, None, "khoa", True) == () == RSA.cot_ma_bang1(df, None, "co_so", False)
    assert RSA.cot_ma_bang1(df, "ma_bo", "khoa", False) == ("ma_bo", "thu_tu", "khoa")


# ───────────────────────────── phạt Firth có điều kiện một hệ số ─────────────────────────────
#: R thật (survival 3.8-12, clogit exact cộng mức phạt Jeffreys, khoảng hồ sơ bằng uniroot), đo 24/12/2026 trên
#: `_df_ghep_hiem()`, mô hình chỉ có phơi nhiễm
R_THO = (1.442736, 0.4545056, 4.427564, 0.5232227)


def test_firth_dk_mot_he_so_khop_r_va_vao_uoc_luong_tho():
    from test_ghep_cap_mi_hiem_co_mau_20261123 import _df_ghep_hiem

    d = _df_ghep_hiem()
    dau = RSA.firth_conditional_logit_model(d, "y", "x", ["z", "a"], "bo")
    f = RSA.them_tho_firth_dk(dau, d, "y", "x", ["z", "a"], "bo")
    assert "crude_loi" not in f and len(f["crude"]) == 1
    r = f["crude"][0]
    assert (r["OR_adj"], r["CI_95"], r["p"]) == (round(R_THO[0], 3), [round(x, 3) for x in R_THO[1:3]],
                                                 round(R_THO[3], 4))
    van = "\n".join(RSA.format_firth_text(f))
    assert "OR thô (Firth)" in van and "1.443" in van
    # mô hình vốn chỉ có phơi nhiễm: chính nó là số thô, không in hai lần
    mot = RSA.firth_conditional_logit_model(d, "y", "x", [], "bo")
    assert mot["results"][0]["OR_adj"] == r["OR_adj"]
    assert "crude" not in RSA.them_tho_firth_dk(mot, d, "y", "x", [], "bo")


def test_firth_dk_tho_tinh_tren_dung_tap_ca_cua_mo_hinh_hieu_chinh():
    from test_ghep_cap_mi_hiem_co_mau_20261123 import _df_ghep_hiem

    d = _df_ghep_hiem()
    d.loc[d.index % 9 == 2, "z"] = np.nan  # thiếu hiệp biến: hai mô hình phải bỏ cùng những dòng đó
    f = RSA.them_tho_firth_dk(RSA.firth_conditional_logit_model(d, "y", "x", ["z", "a"], "bo"), d, "y", "x",
                              ["z", "a"], "bo")
    du = d.dropna(subset=["z"])
    assert f["crude"][0]["OR_adj"] == RSA.firth_conditional_logit_model(du, "y", "x", [], "bo")["results"][0]["OR_adj"]
    assert f["crude"][0]["OR_adj"] != RSA.firth_conditional_logit_model(d, "y", "x", [], "bo")["results"][0]["OR_adj"]


# ───────────────────────────── chỉ mục và hình ─────────────────────────────
def test_uoc_luong_tho_cua_bai_ghep_cap_la_mo_hinh_co_dieu_kien(ca_bat_cheo, ghep_cap):
    for _, tt in (ca_bat_cheo, ghep_cap):
        u = CS._tom_tat_uoc_luong(tt)
        c = tt["multivariate"]["crude"][0]
        assert u["or_tho"] == {"uoc_luong": c["OR_adj"], "ci_95": c["CI_95"], "p": c["p"], "co_dieu_kien": True}
        assert u["or_tho"]["uoc_luong"] != tt["primary_outcome"]["or_crude"]
    assert CS._tom_tat_uoc_luong(ca_bat_cheo[1])["n_nguoi"] == N_NGUOI
    assert "n_nguoi" not in CS._tom_tat_uoc_luong(ghep_cap[1])


def test_uoc_luong_tho_lay_tu_mo_hinh_phat_khi_bien_co_hiem_va_giu_so_2x2_khi_khong_ghep(ghep_cap):
    tt = ghep_cap[1]
    c = {"variable": "nsaid", "OR_adj": 3.1, "CI_95": [1.2, 8.0], "p": 0.02}
    hiem = {**tt, "multivariate": {"rao_epv": True}, "bien_co_hiem": {"crude": [c]}}
    assert CS._tom_tat_uoc_luong(hiem)["or_tho"]["uoc_luong"] == 3.1
    # không có mô hình có điều kiện nào: thà không có số thô còn hơn in số bỏ qua bộ ghép
    assert "or_tho" not in CS._tom_tat_uoc_luong({**tt, "multivariate": {}, "bien_co_hiem": {}})
    khong_ghep = {**tt, "primary_outcome": {k: v for k, v in tt["primary_outcome"].items() if k != "ghep_ca_the"},
                  "dac_ta_phan_tich": {k: v for k, v in tt["dac_ta_phan_tich"].items() if k != "bo_ghep"}}
    assert CS._tom_tat_uoc_luong(khong_ghep)["or_tho"]["uoc_luong"] == tt["primary_outcome"]["or_crude"]


def test_so_nguoi_cua_so_do_luong_la_so_nguoi_benh(ca_bat_cheo):
    d, tt = ca_bat_cheo
    chi_muc = {"phan_tich": [{"vai": "chinh", "gate": "G6", "uoc_luong": CS._tom_tat_uoc_luong(tt)}]}
    assert HG._n_phan_tich_chinh(chi_muc) == N_NGUOI == HG._n_du_du_lieu_chinh(d, chi_muc)


@pytest.mark.parametrize("ngon_ngu, tu, nhan, noi", [
    ("vi", TEN, {"0": "Cửa sổ đối chứng", "1": "Cửa sổ nguy cơ"}, "cửa sổ nguy cơ và cửa sổ đối chứng"),
    ("en", TEN, {"0": "Control periods", "1": "Hazard period"}, "cửa sổ nguy cơ và cửa sổ đối chứng"),
    ("vi", None, {"0": "Nhóm chứng", "1": "Nhóm ca bệnh"}, "nhóm ca bệnh và nhóm chứng")])
def test_hinh_cot_goi_dung_ten_hai_loai_cua_so(tmp_path, monkeypatch, ngon_ngu, tu, nhan, noi):
    import bieu_do_mo_ta as MT

    goi = []
    monkeypatch.setattr(MT, "ve_cot_ktc", lambda *a, **k: goi.append((a, k)) or {})
    pt = {"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "ca", "group": "nsaid", "outcome_type": "binary",
                                                   "bo_ghep": "ma_bo", "covariates": ["chong_dong"]}}
    hinh = HG.hinh_cua_phan_tich(DE_TAI, pt, tmp_path, lambda _s, cot, _l: _df()[cot].copy(), ngon_ngu,
                                 "case_control", tu)
    assert goi and goi[0][1]["nhan_nhom"] == nhan
    assert any(noi in h["mo_ta"] for h in hinh)


# ───────────────────────────── bản thảo G7 ─────────────────────────────
def _ket_qua(d: Path) -> dict:
    return G7.dung_ket_qua_tu_g6(G7.doc_tom_tat_g6_hop_le(d))


def test_ket_qua_noi_so_nguoi_benh_kem_so_cua_so(ca_bat_cheo):
    d, tt = ca_bat_cheo
    kq = _ket_qua(d)
    assert kq["da_dung"], kq.get("ly_do")
    s1, s2, s3 = ("\n".join(kq[k]) for k in ("s1", "s2", "s3"))
    assert "N = 60 " in s1 and "Số cửa sổ thời gian được phân tích: 180" in s1
    assert re.search(r"complete case\): 180/180 cửa sổ thời gian \(100", s1)
    # Bảng 1 một cột người bệnh; bảng hai cột cửa sổ mang tên riêng
    assert "| Biến | Người bệnh (N=60) |" in s2
    assert "*Phơi nhiễm và đặc điểm đổi theo thời gian: cửa sổ nguy cơ so với cửa sổ đối chứng của cùng những người " \
           "bệnh*" in s2
    assert "| Biến | Cửa sổ nguy cơ (N=60) | Cửa sổ đối chứng (N=120) |" in s2
    assert s2.count("| `tuoi` |") == 1 and s2.count("| `nsaid` |") == 1
    assert "n = 180 cửa sổ thời gian" in s3 and G7._n_co_don_vi_g6(tt) == "60 người bệnh, 180 cửa sổ thời gian"
    assert "*OR thô có điều kiện theo từng người bệnh, chỉ phơi nhiễm (60 người bệnh)*" in s3
    van = "\n".join([s1, s2, s3])
    for cam in ("nhóm chứng", "nhóm ca", "Nhóm `", "bộ ghép", "Ghép cặp cá thể (G6)", "180 người", "Yates"):
        assert cam not in van, cam
    assert kq["n_total_txt"] == "60"
    assert G7.so_nguoi_tom_tat_g7(d, DE_TAI, "case_control", {**kq, "tom_tat_g6": tt}, None) == (
        "60 người bệnh (180 cửa sổ thời gian) được phân tích")


def test_ghep_cap_thuong_bao_or_tho_co_dieu_kien_theo_bo_ghep(ghep_cap):
    d, tt = ghep_cap
    s3 = "\n".join(_ket_qua(d)["s3"])
    assert "*OR thô có điều kiện theo bộ ghép, chỉ phơi nhiễm (60 bộ ghép)*" in s3
    so = {k: str(v).replace(".", ",") for k, v in (("dk", tt["multivariate"]["crude"][0]["OR_adj"]),
                                                   ("2x2", tt["primary_outcome"]["or_crude"]))}
    assert f"| `nsaid` | {so['dk']} |" in s3 and so["dk"] != so["2x2"]
    assert "Ước lượng thô" not in s3 and so["2x2"] not in s3
    # p của phép kiểm hai mẫu độc lập (G6 vẫn tính, tệp G6 vẫn giữ) không đi cùng: ca và chứng của một bộ không độc lập
    assert tt["primary_outcome"]["p_value"] is not None
    assert not any(ten in s3 for ten in G7.TEN_PHEP_KIEM.values())


def test_bang_or_tho_cua_mo_hinh_phat_va_loi_khong_in_so_gia():
    mh = {"crude": [{"variable": "x", "OR_adj": 1.443, "CI_95": [0.455, 4.428], "p": 0.5232}], "so_bo_ghep": 20}
    van = "\n".join(G7._dong_or_tho_dk_g6(mh, phat=True))
    assert "(20 bộ ghép, phạt Firth)" in van and "| `x` | 1.443 | 0.455–4.428 |" in van
    assert "không tính được: lỗi máy" in "\n".join(G7._dong_or_tho_dk_g6({"crude_loi": "lỗi máy"}))
    assert G7._dong_or_tho_dk_g6({}) == []


# ───────────────────────────── bản sạch: cột kiểm định lặp một câu ─────────────────────────────
def _bang(*o_cuoi: str) -> list:
    return ["| Biến | Nhóm A (N=5) | Nhóm B (N=5) | p / kiểm định |", "|---|---|---|---|",
            *(f"| b{i} | 1 | 2 | {o} |" for i, o in enumerate(o_cuoi)), "", "Câu sau bảng."]


@pytest.mark.parametrize("ly_do, chu", [
    ("RCT — khác biệt nền do ngẫu nhiên", "phân nhóm là ngẫu nhiên nên mọi khác biệt ban đầu đều do may rủi"),
    ("ca và chứng ghép cặp cá thể", "phép so sánh nằm ở mô hình có điều kiện"),
    ("các cửa sổ thời gian của cùng một người", "các cửa sổ thời gian của cùng một người không độc lập với nhau")])
def test_cot_kiem_dinh_lap_mot_cau_thi_noi_mot_lan(ly_do, chu):
    ra = BN._gon_cot_kiem_dinh(_bang(*[f"không kiểm định ({ly_do})"] * 3))
    assert ra[:2] == ["| Biến | Nhóm A (N=5) | Nhóm B (N=5) |", "|---|---|---|"] and ra[2] == "| b0 | 1 | 2 |"
    van = "\n".join(ra)
    assert van.count("Không kiểm định từng biến") == 1 and chu in van and ra[-1] == "Câu sau bảng."


def test_cot_kiem_dinh_con_tri_so_hay_nhieu_ly_do_thi_giu():
    """Từ 25/12/2026 cột còn lại mang tên «p», hàng không kiểm định là «—» và lý do nói một lần dưới bảng."""
    trong = _bang("—", "—")
    assert BN._gon_cot_kiem_dinh(trong) == trong
    kd = "không kiểm định (lý do {})".format
    for bang, o, ly in ((_bang("0.03", kd(1)), ["0.03", "—"], "lý do 1"),
                        (_bang(kd(2), kd(1)), ["—", "—"], "lý do 1; lý do 2")):
        gon = BN._gon_cot_kiem_dinh(bang)
        assert gon[0] == "| Biến | Nhóm A (N=5) | Nhóm B (N=5) | p |"
        assert [d.split("|")[-2].strip() for d in gon[2:4]] == o and f"*«—»: {ly}, không kiểm định.*  " in gon


# ───────────────────────────── che ô nhỏ nhận hai bảng mới ─────────────────────────────
def test_che_o_nho_nhan_bang_cua_so_va_bang_nguoi_benh():
    md = "\n".join(["## KẾT QUẢ", "", "| Biến | Người bệnh (N=60) |", "|---|---|", "| Loét, có | 3 (5,0%) |",
                    "| Loét, không | 57 (95,0%) |", "",
                    "| Biến | Cửa sổ nguy cơ (N=60) | Cửa sổ đối chứng (N=120) |", "|---|---|---|",
                    "| NSAID, có | 30 (50,0%) | 4 (3,3%) |", "| NSAID, không | 30 (50,0%) | 116 (96,7%) |", ""])
    van, _nhat_ky = CON.che_ban_thao(md, 5)
    assert "3 (5,0%)" not in van and "4 (3,3%)" not in van and "30 (50,0%)" in van


# ───────────────────────────── cổng G7 ─────────────────────────────
def _cong(tmp_path: Path, than: str, luong: str | None = None, tu: dict | None = None):
    k = {**TEN, "bo_ghep": "ma_bo", "n_nguoi": 298, "n_dong": 894} if tu is None else tu
    (tmp_path / "G6_analysis_summary.json").write_text(json.dumps({"n_total": 894, "tu_doi_chung": k}),
                                                       encoding="utf-8", newline="\n")
    (tmp_path / "study_meta.json").write_text(json.dumps(META), encoding="utf-8", newline="\n")
    if luong:
        (tmp_path / f"SO_DO_LUONG_{DE_TAI}.csv").write_text(luong, encoding="utf-8", newline="\n")
    return G7Q.doi_chieu_tu_doi_chung(tmp_path, DE_TAI, than)


DAU = "buoc,n,loai,nhanh,ly_do\n"


def _mot_truc(n: int) -> str:
    return DAU + (f"Ca bệnh tiềm năng,{n + 42},chinh,,\nKhông tham gia,42,loai,,Từ chối: 42\n"
                  f"Đưa vào phân tích,{n},chinh,,\n")


def test_cong_chan_goi_cua_so_la_nguoi(tmp_path):
    dung = _cong(tmp_path, "Phân tích trên 298 người bệnh, 894 cửa sổ thời gian.", _mot_truc(298))
    assert dung["status"] == "PASS" and "298" in dung["evidence"]
    for sai in ("Tổng cộng 894 người được phân tích.", "894 người bệnh vào phân tích", "Có 894 bệnh nhân."):
        r = _cong(tmp_path, sai)
        assert r["status"] == "BLOCK" and "gọi 894 cửa sổ thời gian là 894 người" in r["evidence"], sai
    # số khác tận cùng bằng 894, và chữ ở danh mục tài liệu, không phải lỗi này
    assert _cong(tmp_path, "Nguồn 12.894 người.\n\n## TÀI LIỆU THAM KHẢO\n1. 894 người.")["status"] == "PASS"


def test_cong_chan_so_do_co_nhanh_chung_hoac_so_cuoi_la_so_cua_so(tmp_path):
    r = _cong(tmp_path, "298 người bệnh.", _mot_truc(894))
    assert r["status"] == "BLOCK" and "ghi 894" in r["evidence"] and "298 người bệnh" in r["evidence"]
    hai = DAU + ("Ca tiềm năng,298,chinh,Nhóm ca,\nCa phân tích,298,chinh,Nhóm ca,\nChứng tiềm năng,596,chinh,Nhóm "
                 "chứng,\nChứng phân tích,596,chinh,Nhóm chứng,\n")
    r = _cong(tmp_path, "298 người bệnh.", hai)
    assert r["status"] == "BLOCK" and "«Nhóm chứng»" in r["evidence"]


def test_cong_im_lang_o_thiet_ke_khac(tmp_path):
    assert _cong(tmp_path, "894 người.", tu={}) is None
    assert _cong(tmp_path, "894 người.", tu={**TEN, "n_nguoi": 894, "n_dong": 894}) is None


def test_tieu_chi_cua_cong_goi_phep_doi_chieu_tu_doi_chung(tmp_path, monkeypatch):
    """Hàm có mà không tiêu chí nào gọi thì coi như không có."""
    monkeypatch.setattr(G7Q, "doi_chieu_tu_doi_chung", lambda *a: {"status": "BLOCK", "evidence": "THỬ GỌI"})
    d = _chay_g6(tmp_path, _df(), META)
    r = G7Q.doi_chieu_ket_qua_g6(DE_TAI, d, "Tóm tắt\n\nPhân tích trên 60 người bệnh, 180 cửa sổ thời gian.")
    assert r["status"] == "BLOCK" and "THỬ GỌI" in r["evidence"]


# ───────────────────────────── đề cương, SAP, sơ đồ ─────────────────────────────
@pytest.mark.parametrize("hoi_cuu", [False, True])
def test_khuon_so_do_ca_bat_cheo_chi_co_ca(hoi_cuu):
    hop = VB.mau_so_do_luong("case_control", hoi_cuu, bien_the="ca_bat_cheo")
    assert {h["nhanh"] for h in hop} == {""} and hop[-1]["loai"] == "chinh"
    assert not any("hứng" in h["buoc"] for h in hop)
    assert any("Từ chối" in h["ly_do"] for h in hop) is not hoi_cuu  # hồ sơ có sẵn: không mời ai nên không ai từ chối
    assert BT.BIEN_THE["case_crossover"]["mau_so_do_luong"] == "ca_bat_cheo"


def test_bang_gia_sap_ba_kieu_benh_chung():
    thuong = "\n".join(G4._bang_gia("case_control", None))
    ghep = "\n".join(G4._bang_gia("case_control", None, True))
    tu = "\n".join(G4._bang_gia("case_control", None, True, TEN))
    # 26/12/2026: ca bệnh–chứng thường cũng không có cột p, chỉ khác lý do
    for van, ly_do in ((thuong, "bảng mô tả thì không kiểm định"), (ghep, "ca và chứng ghép cặp cá thể nên không")):
        assert "| Tuổi (năm) | ___ ± ___ | ___ ± ___ |\n" in van and f"Không có cột p: {ly_do}" in van
    # dòng đầu, dòng kẻ và mọi hàng cùng số cột, nếu không bảng vỡ trên Word
    for van, so_cot in ((thuong, 3), (ghep, 3)):
        bang_1 = [d for d in van.split("**Bảng 2")[0].splitlines() if d.startswith("|")]
        assert len(bang_1) == 5 and {d.count("|") - 1 for d in bang_1} == {so_cot}
    assert "| Biến | Người bệnh |" in tu and "Cửa sổ nguy cơ | Cửa sổ đối chứng" in tu
    assert "nhóm chứng" not in tu.casefold() and "nhóm bệnh" not in tu.casefold()
    for v in (thuong, ghep):  # kết quả của bệnh–chứng là phơi nhiễm trong từng nhóm
        assert "Phơi nhiễm theo tình trạng bệnh" in v


@pytest.mark.parametrize("nhan", ["Tỷ lệ biến cố nhóm chứng (p0)", "Tỷ lệ phơi nhiễm ở nhóm chứng (p0)",
                                  "Tỷ lệ phơi nhiễm ở cửa sổ đối chứng (p0)"])
def test_hop_dong_sap_doc_duoc_moi_nhan_p0(nhan):
    ten, mau, doc = next(x for x in HD._MAU_CO_MAU if x[0] == "p0") if hasattr(HD, "_MAU_CO_MAU") else next(
        x for v in vars(HD).values() if isinstance(v, (list, tuple)) for x in v
        if isinstance(x, tuple) and len(x) == 3 and x[0] == "p0")
    m = re.search(mau, f"- **{nhan}:** 0.25  ")
    assert m and doc(m[1]) == 0.25


def _nc(bien_the: str = "", them_hiep_bien: tuple = ()) -> KBB.NguCanh:
    td = {"ca": ("Loại dòng", "0, Chứng | 1, Ca"), "nsaid": ("Dùng NSAID", "0, Không | 1, Có"), "tuoi": ("Tuổi", ""),
          "gioi": ("Giới", "0, Nam | 1, Nữ"), "loet": ("Tiền sử loét", "0, Không | 1, Có"),
          "chong_dong": ("Thuốc chống đông", "0, Không | 1, Có"), "thu_tu": ("Thứ tự cửa sổ", "0, A | 1, B | 2, C"),
          "ma_bo": ("Mã bộ ghép", ""), **{k: (k.upper(), "0, Không | 1, Có") for k in them_hiep_bien}}
    bien = {k: KBB.Bien(k, nhan, "nhi_phan" if lc.count("|") == 1 else "danh_dinh" if lc else "lien_tuc",
                        [tuple(x.strip() for x in m.split(",", 1)) for m in lc.split("|") if m.strip()])
            for k, (nhan, lc) in td.items()}
    vai = {"ca": "ket_cuc_chinh", "nsaid": "phoi_nhiem", "tuoi": "bien_ghep", "gioi": "bien_ghep", "loet": "mo_ta",
           "chong_dong": "hiep_bien", "thu_tu": "phan_tang", "ma_bo": "bo_ghep",
           **dict.fromkeys(them_hiep_bien, "hiep_bien")}
    ma_tran = [{"muc_tieu": "1", "vai_tro": v, "bien": k, "khai_niem": bien[k].nhan, "kieu": bien[k].kieu}
               for k, v in vai.items()]
    pt = [{"id": "MT1_chinh", "vai": "chinh", "mo_ta": "Chính", "tham_so": {
        "outcome": "ca", "group": "nsaid", "outcome_type": "binary", "bo_ghep": "ma_bo", "covariates": ["chong_dong"]}}]
    return KBB.NguCanh("case_control", ["Liên quan giữa dùng NSAID và xuất huyết"], bien, ma_tran, pt, n=298,
                       bien_the=bien_the)


def test_khung_bang_de_cuong_benh_chung_chia_cot_theo_benh_va_co_bien_ghep():
    kh = [k for m in KBB.dung_khung(_nc()) for k in m.khung]
    b1 = next(k for k in kh if "Đặc điểm của nhóm bệnh và nhóm chứng" in k.ten)
    assert b1.cot[1:3] == ["Ca (n = …)", "Chứng (n = …)"]  # cột từng là hai mức PHƠI NHIỄM «Không | Có»
    dong = json.dumps(b1.dong, ensure_ascii=False)
    assert "Tuổi" in dong and "Giới" in dong and "Mã bộ ghép" not in dong
    # đủ bốn hiệp biến thì bảng không còn mượn hàng ở vai khác: biến dùng để ghép vẫn phải có mặt (STROBE 14a)
    du = next(k for m in KBB.dung_khung(_nc(them_hiep_bien=("hb1", "hb2", "hb3", "hb4"))) for k in m.khung
              if "Đặc điểm của nhóm bệnh và nhóm chứng" in k.ten)
    dong_du = json.dumps(du.dong, ensure_ascii=False)
    assert "HB4" in dong_du and "Tuổi" in dong_du and "Giới" in dong_du
    dv = next(k for k in kh if k.ten.startswith("Phân tích đơn biến"))
    assert "theo cột" in " ".join(dv.ghi_chu) and "theo hàng" not in " ".join(dv.ghi_chu)


def test_khung_bang_de_cuong_ca_bat_cheo_mot_cot_nguoi_benh():
    kh = [k for m in KBB.dung_khung(_nc("case_crossover")) for k in m.khung]
    ten = " / ".join(k.ten for k in kh)
    assert "nhóm chứng" not in ten.casefold() and "Sơ đồ chọn đối tượng nghiên cứu ca bắt chéo" in ten
    b1 = next(k for k in kh if k.ten.startswith("Đặc điểm của người bệnh"))
    assert b1.cot[1].startswith("Người bệnh (n = ") and len(b1.cot) == 3
    dong = json.dumps(b1.dong, ensure_ascii=False)
    assert "Tiền sử loét" in dong and "chống đông" not in dong and "Thứ tự cửa sổ" not in dong
    dv = next(k for k in kh if k.ten.startswith("Phân tích đơn biến"))
    assert dv.cot[2:4] == ["Cửa sổ nguy cơ", "Cửa sổ đối chứng"] and "trong từng loại cửa sổ" in " ".join(dv.ghi_chu)
    assert "Thứ tự cửa sổ" not in json.dumps(dv.dong, ensure_ascii=False)


# ───────────────────────────── nhập liệu và bộ giả lập ─────────────────────────────
@pytest.mark.parametrize("ghep, hang", [({"so_chung_moi_ca": 2, "tu_doi_chung": True}, 2700),
                                        ({"so_chung_moi_ca": 2}, 1000), (None, 1000)])
def test_mau_nhap_lieu_du_hang_cho_moi_cua_so(tmp_path, ghep, hang):
    import chay_xuyen_suot as CXS

    ctx = object.__new__(CXS.NguCanh if hasattr(CXS, "NguCanh") else CXS.Ctx)
    ctx.out = tmp_path
    (tmp_path / "G3_checkpoint.json").write_text(json.dumps({"n_total": 600, "ghep_ca_the": ghep}), encoding="utf-8",
                                                 newline="\n")
    assert ctx.so_dong_mau() == hang


def test_do_ga_ca_bat_cheo_sinh_ba_dong_moi_nguoi_va_thu_tu_cua_so():
    import gia_lap_bien_the_kho as BTK
    import gia_lap_tron_vong as GTV

    kb = BTK.kich_ban_kho()["benh_chung_ca_bat_cheo"]
    d = pd.DataFrame(GTV.sinh_du_lieu("case_control", kb["bien_so"], kb["pi"]["G3"], 90, bien_the=kb["bien_the"]))
    nhom = d.groupby("ma_bo_ghep")
    assert (nhom["thu_tu_cua_so"].apply(sorted).map(tuple) == (0, 1, 2)).all()
    assert (d.loc[d["nhom_ca"] == 1, "thu_tu_cua_so"] == 0).all() and (nhom["nhom_ca"].sum() == 1).all()
    v = object.__new__(GTV.TronVong)
    v.kb = kb
    v._meta = lambda: META
    assert v._dong_moi_nguoi() == 3
    v._meta = lambda: {"gate_params": {"G1": {}}}
    assert v._dong_moi_nguoi() == 1
