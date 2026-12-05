# -*- coding: utf-8 -*-
"""Trước–sau GHÉP CẶP ở G6 (05/12/2026, M7 bước 2): loại phân tích `truoc_sau` của phan_tich_thiet_ke_dac_thu.

Liên tục: phép thử t ghép cặp trên hiệu sau − trước. Nhị phân 0/1: hiệu hai tỷ lệ ghép cặp, KTC 95% square-and-add của
Newcombe (Stat Med 1998, PMID 9839354, phương pháp 10 — φ có hiệu chỉnh); McNemar tiệm cận không hiệu chỉnh liên tục
là kiểm định chính, mid-p là độ nhạy (Fagerland 2013, PMID 23848987). KTC Newcombe đối chiếu với số IN của ratesci
(MOVER-NW ô 1/1/7/12 ⇒ −0,5069 đến −0,0256; MOVER-W ⇒ −0,5017 đến −0,0361) và CAMIS (ô 20/15/6/5 ⇒ 0,0026 đến 0,3699).
Kiểm chéo R (t.test paired, prop.test Wilson, mcnemar.test) + SPSS (T-TEST PAIRS, CROSSTABS MCNEMAR) — đo 05/12/2026:
khớp mọi đại lượng cả bảng có φ hiệu chỉnh và bảng không có cặp bất tương hợp. Nối: chay_sap_g6 (tham số, chỉ mục),
SAP §4 của biến thể (G4), họ mô hình «paired» độc quyền (hợp đồng SAP + cổng G6).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bien_the_thiet_ke as BT  # noqa: E402
import chay_sap_g6 as CS  # noqa: E402
import g6_quality_gate as G6Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import phan_tich_thiet_ke_dac_thu as P  # noqa: E402

L = "truoc_sau"
TS_LT = {"truoc": "truoc", "sau": "sau"}
TS_NP = {"truoc": "truoc", "sau": "sau", "kieu_ket_cuc": "nhi_phan"}
O_CAMIS = (20, 15, 6, 5)  # a = (1,1), b = (1,0), c = (0,1), d = (0,0) theo (trước, sau)


def _hang_lt(n=40, hat=1):
    rd = random.Random(hat)
    ra = []
    for _ in range(n):
        t = rd.gauss(10, 2)
        ra.append({"truoc": round(t, 3), "sau": round(t + rd.gauss(0.8, 1.5), 3)})
    return ra


def _hang_np(o):
    """o = (cả hai dương, trước dương→sau âm, trước âm→sau dương, cả hai âm)."""
    return [{"truoc": x, "sau": y} for (x, y), k in zip(((1, 1), (1, 0), (0, 1), (0, 0)), o) for _ in range(k)]


# ─────────────────────────────── KTC Newcombe ───────────────────────────────
@pytest.mark.parametrize("o, hieu_chinh, mong", [
    ((1, 1, 7, 12), True, (-0.5069, -0.0256)),   # ratesci MOVER-NW (số in)
    ((1, 1, 7, 12), False, (-0.5017, -0.0361)),  # ratesci MOVER-W (φ thô — kiểm nhánh φ)
    ((20, 15, 6, 5), True, (0.0026, 0.3699)),    # CAMIS
])
def test_newcombe_khop_so_in_cua_ratesci_va_camis(o, hieu_chinh, mong):
    kq = P.kc_newcombe_ghep_cap(*o, hieu_chinh_phi=hieu_chinh)
    assert [round(x, 4) for x in kq["ci_95"]] == list(mong)


def test_newcombe_ba_nhanh_phi_hieu_chinh():
    # B = ad − bc = 220 > n/2 = 25 ⇒ C = 195; A = 32·18·40·10 ⇒ φ = 195/480
    assert P.kc_newcombe_ghep_cap(30, 2, 10, 8)["phi"] == pytest.approx(195 / 480)
    # 0 ≤ B ≤ n/2 ⇒ C = 0
    assert P.kc_newcombe_ghep_cap(1, 1, 7, 12)["phi"] == 0.0
    # B < 0 ⇒ C = B (không hiệu chỉnh)
    assert P.kc_newcombe_ghep_cap(2, 10, 8, 1)["phi"] == pytest.approx(-78 / math.sqrt(12 * 9 * 10 * 11))
    # một biên bằng 0 ⇒ A = 0 ⇒ φ = 0
    assert P.kc_newcombe_ghep_cap(0, 0, 5, 5)["phi"] == 0.0


# ─────────────────────────────── tính toán ───────────────────────────────
def test_lien_tuc_khop_scipy_t_ghep_cap():
    from scipy import stats

    h = _hang_lt()
    kq = P.tinh(L, h, TS_LT)
    x, y = [r["truoc"] for r in h], [r["sau"] for r in h]
    ref = stats.ttest_rel(y, x)
    assert kq["t"] == pytest.approx(ref.statistic, rel=1e-10) and kq["p"] == pytest.approx(ref.pvalue, rel=1e-8)
    ci = ref.confidence_interval(0.95)
    assert kq["ci_95"] == pytest.approx([ci.low, ci.high], rel=1e-10)
    assert (kq["n"], kq["df"]) == (40, 39)
    assert kq["hieu_tb"] == pytest.approx(kq["tb_sau"] - kq["tb_truoc"], rel=1e-12)
    assert kq["d_z"] == pytest.approx(kq["hieu_tb"] / kq["sd_hieu"], rel=1e-12)
    assert kq["tuong_quan"] == pytest.approx(stats.pearsonr(x, y)[0], rel=1e-10)


def test_nhi_phan_mcnemar_va_mid_p():
    from scipy import stats

    kq = P.tinh(L, _hang_np(O_CAMIS), TS_NP)
    assert kq["bang_cap"] == {"ca_hai_duong": 20, "truoc_duong_sau_am": 15, "truoc_am_sau_duong": 6, "ca_hai_am": 5}
    assert kq["ty_le_truoc"] == pytest.approx(35 / 46) and kq["ty_le_sau"] == pytest.approx(26 / 46)
    assert kq["hieu_ty_le"] == pytest.approx(-9 / 46)
    # hướng: hiệu sau − trước = −(hiệu trước − sau) — KTC là ảnh gương của ví dụ CAMIS
    assert [round(v, 4) for v in kq["ci_95"]] == [-0.3699, -0.0026]
    assert kq["chi2"] == pytest.approx(81 / 21) and kq["p"] == pytest.approx(stats.chi2.sf(81 / 21, 1))
    mid = 2 * (stats.binom.cdf(6, 21, 0.5) - 0.5 * stats.binom.pmf(6, 21, 0.5))
    assert kq["p_mid"] == pytest.approx(mid) and kq["p_mid"] < stats.binomtest(6, 21).pvalue


def test_khong_co_cap_bat_tuong_hop_khong_kiem_dinh_duoc():
    kq = P.tinh(L, _hang_np((12, 0, 0, 9)), TS_NP)
    assert kq["chi2"] is None and kq["p"] is None and kq["p_mid"] is None
    assert any("b + c = 0" in c for c in kq["canh_bao"])
    assert kq["hieu_ty_le"] == 0 and kq["ci_95"][0] < 0 < kq["ci_95"][1]
    assert {"chi2", "p", "p_mid"}.isdisjoint(P.cac_so_doi_chieu(L, kq))  # None không vào đối chiếu


@pytest.mark.parametrize("hang, ts, mau", [
    ([{"truoc": "a", "sau": 1}, {"truoc": 2, "sau": 3}], TS_LT, "phải là số"),
    ([{"truoc": 2, "sau": 1}, {"truoc": 0, "sau": 1}], TS_NP, "phải là 0 hoặc 1"),
    ([{"truoc": 1, "sau": 2}], TS_LT, "cần ≥ 2"),
    ([{"truoc": 1, "sau": 2}, {"truoc": 5, "sau": 6}], TS_LT, "độ lệch chuẩn của hiệu = 0"),
    ([{"truoc": 1, "sau": 2}, {"truoc": 5, "sau": 7}], {**TS_LT, "kieu_ket_cuc": "dem"}, "kieu_ket_cuc phải thuộc"),
])
def test_tu_choi_khong_doan(hang, ts, mau):
    with pytest.raises(P.TuChoi, match=mau):
        P.tinh(L, hang, ts)


def test_dai_luong_doi_chieu_hai_kieu():
    lt = P.cac_so_doi_chieu(L, P.tinh(L, _hang_lt(), TS_LT))
    assert set(lt) == {"n", "tb_truoc", "tb_sau", "hieu_tb", "sd_hieu", "t", "df", "p", "ci_duoi", "ci_tren",
                       "tuong_quan", "d_z"}
    np_ = P.cac_so_doi_chieu(L, P.tinh(L, _hang_np(O_CAMIS), TS_NP))
    assert set(np_) == {"n", "cap_1_0", "cap_0_1", "ty_le_truoc", "ty_le_sau", "hieu_ty_le", "ci_duoi", "ci_tren",
                        "chi2", "p", "p_mid"}
    assert (np_["cap_1_0"], np_["cap_0_1"]) == (15, 6)


def test_trinh_bay_ket_qua_hai_kieu():
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _hang_np(O_CAMIS), TS_NP), None)
    assert "| Trước = 1 | 20 | 15 |" in md and "| Trước = 0 | 6 | 5 |" in md
    assert "KTC 95% Newcombe" in md and "McNemar mid-p" in md and "9839354" in md and "23848987" in md
    md = P.md_ket_qua("S", "G6", L, P.tinh(L, _hang_lt(), TS_LT), None)
    assert "Hiệu trung bình (sau − trước)" in md and "(df 39)" in md and "d_z" in md


# ─────────────────────────────── kiểm chéo R + SPSS ───────────────────────────────
def test_cu_phap_r_va_spss_dung_phep_ghep_cap(tmp_path):
    r = P.kich_ban_r(L, TS_LT, tmp_path / "d.csv", tmp_path / "r.txt")
    assert "paired = TRUE" in r
    r = P.kich_ban_r(L, TS_NP, tmp_path / "d.csv", tmp_path / "r.txt")
    for x in ("mcnemar.test(", "correct = FALSE", "prop.test(", "pbinom(", "dbinom("):
        assert x in r, x
    sps = P.kich_ban_spss(L, TS_LT, tmp_path / "d.csv", tmp_path / "kq.csv")
    assert "T-TEST PAIRS=sau WITH truoc (PAIRED)" in sps
    sps = P.kich_ban_spss(L, TS_NP, tmp_path / "d.csv", tmp_path / "kq.csv")
    for x in ("/STATISTICS=MCNEMAR", "CDF.BINOM", "PDF.BINOM", "SIG.CHISQ"):
        assert x in sps, x


def _co_r() -> bool:
    try:
        import cau_noi_r as CR

        return subprocess.run([str(CR.tim_r()), "-e", "1"], capture_output=True, timeout=120).returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _co_spss() -> bool:
    try:
        import cau_noi_spss as S

        return bool(S.tim_spss())
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _co_r(), reason="máy không có R")
@pytest.mark.parametrize("ten, hang, ts", [
    ("lien_tuc", _hang_lt(), TS_LT),
    ("camis", _hang_np(O_CAMIS), TS_NP),
    ("phi_hieu_chinh", _hang_np((30, 2, 10, 8)), TS_NP),  # B > n/2 ⇒ nhánh φ có hiệu chỉnh ở R/SPSS
    ("khong_bat_tuong_hop", _hang_np((12, 0, 0, 9)), TS_NP),
])
def test_kiem_cheo_r_spss_song_khop(tmp_path, ten, hang, ts):
    py = P.cac_so_doi_chieu(L, P.tinh(L, hang, ts))
    kc = P.kiem_cheo(L, ts, hang, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["r"])
    assert (tmp_path / "r" / "G6_truoc_sau.R").is_file()
    if _co_spss():
        assert kc["phan_mem"]["spss"]["trang_thai"] == "KHOP", (ten, kc["phan_mem"]["spss"])
        assert "<ket_qua.csv>" in (tmp_path / "spss" / "G6_truoc_sau.sps").read_text(encoding="utf-8")


def test_kiem_cheo_ngoai_tuyen_khong_spss_la_khong_do_duoc(tmp_path, monkeypatch):
    """Không cần R/SPSS: Rscript giả ghi đúng số Python ⇒ KHOP; SPSS vắng ⇒ KHONG_DO_DUOC (không đọc thành «khớp»);
    Rscript giả ghi lệch một đại lượng ⇒ LECH."""
    import cau_noi_r as CR
    import cau_noi_spss as S

    h = _hang_np(O_CAMIS)
    py = P.cac_so_doi_chieu(L, P.tinh(L, h, TS_NP))
    lech = {}

    def r_gia(cmd, **kw):
        so = {**py, **lech}
        (Path(kw["cwd"]) / "r_kq.txt").write_text("".join(f"{k}={v!r}\n" for k, v in so.items()), encoding="utf-8",
                                               newline="\n")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def khong_spss():
        raise S.KhongDoDuoc("không có SPSS (giả lập)")

    monkeypatch.setattr(CR, "tim_r", lambda: Path("Rscript"))
    monkeypatch.setattr(P.subprocess, "run", r_gia)
    monkeypatch.setattr(S, "tim_spss", khong_spss)
    kc = P.kiem_cheo(L, TS_NP, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "KHOP", kc["phan_mem"]["r"]
    assert kc["phan_mem"]["spss"]["trang_thai"] == "KHONG_DO_DUOC" and kc["trang_thai"] == "KHONG_DO_DUOC"
    lech["ci_duoi"] = py["ci_duoi"] + 0.01
    kc = P.kiem_cheo(L, TS_NP, h, tmp_path, "G6", py)
    assert kc["phan_mem"]["r"]["trang_thai"] == "LECH" and kc["trang_thai"] == "LECH"


# ─────────────────────────────── nối vào chay_sap_g6 ───────────────────────────────
def test_chay_sap_g6_nhan_loai_va_tham_so(tmp_path):
    assert set(CS.DAC_THU) == set(P.LOAI)
    assert (CS.THAM_SO["truoc"][0], CS.THAM_SO["sau"][0], CS.THAM_SO["kieu_ket_cuc"][0]) == (
        "--truoc", "--sau", "--kieu-ket-cuc")
    dt = {"phan_tich": [{"id": "G6_01", "vai": "chinh", "sap_muc": "§4", "mo_ta": "trước–sau",
                         "tham_so": {"loai_dac_thu": L, "truoc": "hba1c_0"}}]}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("thiếu tham số: sau" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"] |= {"sau": "hba1c_6", "kieu_ket_cuc": "nhi"}
    loi = CS.kiem_dac_ta(tmp_path, dt).get("loi") or []
    assert any("kieu_ket_cuc phải thuộc" in x for x in loi), loi
    dt["phan_tich"][0]["tham_so"]["kieu_ket_cuc"] = "nhi_phan"
    assert not [x for x in CS.kiem_dac_ta(tmp_path, dt).get("loi") or [] if x.startswith("G6_01")]
    ds = CS.doi_so_run_stats(dt["phan_tich"][0])
    assert ds[ds.index("--loai") + 1] == L and ds[ds.index("--sau") + 1] == "hba1c_6"
    assert ds[ds.index("--kieu-ket-cuc") + 1] == "nhi_phan"


def test_chi_muc_g6_doc_nhanh_hai_kieu():
    kq = P.tinh(L, _hang_np(O_CAMIS), TS_NP)
    u = CS._tom_tat_uoc_luong({"n_total": 46, "loai_dac_thu": L, "dac_thu": kq})
    assert u["truoc_sau"]["hieu_ty_le"] == kq["hieu_ty_le"] and u["truoc_sau"]["p_mid"] == kq["p_mid"]
    s = CS.dinh_dang_uoc_luong(u)
    assert s.startswith("Hiệu tỷ lệ sau − trước -19,6 điểm % (KTC 95% Newcombe -37,0–-0,3)") and "46 cặp" in s
    kq = P.tinh(L, _hang_np((12, 0, 0, 9)), TS_NP)
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq}))
    assert "không tính (0 cặp bất tương hợp)" in s
    kq = P.tinh(L, _hang_lt(), TS_LT)
    s = CS.dinh_dang_uoc_luong(CS._tom_tat_uoc_luong({"loai_dac_thu": L, "dac_thu": kq}))
    assert s.startswith("Hiệu trung bình sau − trước 0,81") and "d_z 0,62" in s and "40 cặp" in s


def test_cli_tu_choi_khi_thieu_tham_so(capsys):
    assert P.main(["--study", "khong-co", "--loai", L, "--truoc", "x"]) == 2
    assert "thiếu tham số: sau" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        P.main(["--study", "khong-co", "--loai", L, "--truoc", "x", "--sau", "y", "--kieu-ket-cuc", "dem"])


# ─────────────────────────────── G4: SAP §4 của biến thể ───────────────────────────────
def _meta(ts=None):
    k = {"ma": "before_after"}
    if ts is not None:
        k["co_mau"] = {"tham_so": ts}
    return {"gate_params": {"G1": {"design": "cohort", "bien_the_thiet_ke": k}}}


def test_sap4_bien_the_truoc_sau_theo_loai_ket_cuc():
    lt = BT.phuong_phap_sap4(_meta({"ket_cuc": "lien_tuc"}))
    assert lt.startswith("Phép thử t ghép cặp") and BT.phuong_phap_sap4(_meta()) == lt  # vắng ⇒ liên tục (như G3)
    np_ = BT.phuong_phap_sap4(_meta({"ket_cuc": "nhi_phan"}))
    assert "McNemar" in np_ and "9839354" in np_ and "23848987" in np_
    assert BT.phuong_phap_sap4(_meta({"ghep_cap": False})) is None  # hai mẫu độc lập ⇒ dòng của mã chuỗi
    assert BT.phuong_phap_sap4(_meta({"ket_cuc": "khac"})) is None  # loại lạ đã bị G1-AUTO-02f chặn — không đoán
    assert HD.ho_mo_hinh(lt) == HD.ho_mo_hinh(np_) == {"paired"}


# ─────────────────────────────── họ mô hình: hợp đồng SAP + cổng G6 ───────────────────────────────
def test_ho_paired_doc_quyen_va_khong_nuot_ho_cu():
    assert HD.ho_mo_hinh("Phép thử t ghép cặp; chênh lệch trung bình (mean difference), t-test") == {"paired"}
    assert HD.ho_mo_hinh("Hiệu tỷ lệ ghép cặp, KTC Newcombe; kiểm định McNemar") == {"paired"}
    # McNemar là phép so sánh phụ của SAP chẩn đoán / bệnh–chứng ghép 1:1 ⇒ giữ họ cũ
    assert HD.ho_mo_hinh("AUC ROC; so sánh độ nhạy hai test bằng McNemar") == {"roc"}
    assert HD.ho_mo_hinh("Hồi quy logistic có điều kiện theo bộ ghép; McNemar cho cặp 1:1") == {"logistic_dk"}
    # «ghép cặp» trần của bệnh–chứng KHÔNG kích hoạt họ paired
    assert "paired" not in HD.ho_mo_hinh("Bệnh–chứng ghép cặp cá thể, hồi quy logistic")
    assert HD.ho_mo_hinh("t-test hai nhóm độc lập; mean difference") == {"linear"}


def test_cong_g6_doi_chieu_truoc_sau():
    tom = {"loai_dac_thu": L, "dac_thu": P.tinh(L, _hang_lt(), TS_LT)}
    assert G6Q.ho_mo_hinh_tom_tat(tom) == {"paired"}
    dat, _ = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["paired"]}}, tom)
    assert dat is True
    dat, ct = G6Q.doi_chieu_hop_dong_da_chay({"phan_tich_chinh": {"ho_mo_hinh": ["linear"]}}, tom)
    assert dat is False and "paired" in ct


def test_cong_g6_ho_script_ghep_cap_thang_khi_trung_vi_tri():
    # t.test ghép cặp khớp cả mẫu «paired» lẫn «linear» CÙNG vị trí ⇒ họ cụ thể hơn (đứng trước trong bảng) thắng
    assert G6Q._ho_mo_hinh_script("k <- t.test(d$sau, d$truoc, paired = TRUE)")[0] == "paired"
    assert G6Q._ho_mo_hinh_script("m <- mcnemar.test(tab, correct = FALSE)\nprop.test(1, 2)")[0] == "paired"
    assert G6Q._ho_mo_hinh_script("from scipy.stats import ttest_rel\nttest_rel(a, b)")[0] == "paired"
    # t.test hai mẫu độc lập / prop.test hai nhóm KHÔNG thuộc SAP trước–sau (họ độc quyền)
    ho_sap = HD.ho_mo_hinh(BT.phuong_phap_sap4(_meta()))
    assert G6Q._ho_mo_hinh_script("t.test(y ~ nhom, data = d)")[0] not in ho_sap
    assert G6Q._ho_mo_hinh_script("t.test(d$sau, d$truoc, paired = FALSE)")[0] not in ho_sap
    assert G6Q._ho_mo_hinh_script("prop.test(c(10, 20), c(40, 40))")[0] not in ho_sap


def test_bang1_truoc_sau_bo_hai_cot_do_ket_cuc():
    import pandas as pd

    df = pd.DataFrame({"truoc": [1.0, 2.0, 3.0], "sau": [2.0, 3.0, 5.0], "tuoi": [50, 61, 72], "gioi": [0, 1, 1]})
    ds = P._bien_bang1(df, L, TS_LT, None)
    assert "truoc" not in ds and "sau" not in ds and {"tuoi", "gioi"} <= set(ds)
