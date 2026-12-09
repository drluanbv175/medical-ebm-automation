# -*- coding: utf-8 -*-
"""Biến cố hiếm cho thiết kế CÓ CỤM: hồi quy Firth + KTC bootstrap theo cụm (`firth_bootstrap_cum`, 30/11/2026).

Phát hiện ở đề tài C1a: SAP §5 khai Firth cho biến cố hiếm, còn §4 bắt buộc hiệu chỉnh gom cụm theo bàn khám. KTC hợp
lý phạt hồ sơ của Firth coi mọi quan sát độc lập ⇒ bỏ qua cụm. Hệ đã chặn Firth + cụm ở G6 (`chay_sap_g6`,
`firth_logistic_model`) nhưng danh mục G4 không có phương pháp thay thế ⇒ ô SAP để trống chờ thống kê viên. Phương pháp
mới: ước lượng điểm Firth trên toàn bộ dữ liệu; KTC 95 % bách phân vị từ bootstrap lấy mẫu lại CẢ cụm (Field & Welsh
2007, doi:10.1111/j.1467-9868.2007.00593.x); p bootstrap 2·(k + 1)/(B + 1). Python ghi kế hoạch lấy mẫu lại (lần, thứ
tự, nhãn cụm) để R khớp logistf trên đúng các mẫu đó. Nối dây: danh mục + khuôn G4, bộ đọc SAP, G4-AUTO-04 (Firth thường
↔ cụm), chay_sap_g6 `kiem`, engine G6, cầu nối R (có kiểm SHA-256 kế hoạch), SPSS (không có Firth ⇒ không so được có
lý do), bảng G7. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("scipy")
pytest.importorskip("statsmodels")

import cau_noi_r as R  # noqa: E402
import cau_noi_spss as S  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import g4_quality_gate as G4Q  # noqa: E402
import hop_dong_sap as HD  # noqa: E402
import run_g7_auto as G7A  # noqa: E402
import run_stats_analysis as RSA  # noqa: E402

PP = "firth_bootstrap_cum"


def _df_cum(seed: int = 11, so_cum: int = 30, m: int = 10) -> "pd.DataFrame":
    """30 cụm × 10 người, biến cố hiếm (~ 5 %), hiệu ứng cụm thật trên kết cục; x nhị phân, z liên tục, c nhị phân."""
    rng = np.random.default_rng(seed)
    cum = np.repeat(np.arange(1, so_cum + 1), m)
    n = len(cum)
    x, z, c = rng.binomial(1, 0.5, n), rng.normal(0, 1, n), rng.binomial(1, 0.3, n)
    lp = -3.6 + 1.0 * x + 0.4 * z + rng.normal(0, 0.6, so_cum)[cum - 1]
    y = rng.binomial(1, 1 / (1 + np.exp(-lp)))
    return pd.DataFrame({"y": y, "x": x, "z": z, "c": c, "ban": cum})


# ───────────────────────────── engine ─────────────────────────────
def test_uoc_luong_diem_la_firth_va_ktc_tu_bootstrap_cum(tmp_path):
    df = _df_cum()
    tep = tmp_path / "kh.csv"
    f = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "c"], "ban", so_lap=300, hat_giong=5, tep_ke_hoach=tep)
    goc = RSA.firth_logistic_model(df.drop(columns="ban"), "y", "x", ["z", "c"])
    assert f["phuong_phap"] == PP and "error" not in f, f
    assert (f["n"], f["so_cum"], f["so_tham_so"]) == (300, 30, 3)
    # ước lượng điểm = Firth thường (cùng ma trận thiết kế); KTC khác KTC hồ sơ (đã tính cụm)
    assert [r["OR_adj"] for r in f["results"]] == [r["OR_adj"] for r in goc["results"]]
    assert [r["CI_95"] for r in f["results"]] != [r["CI_95"] for r in goc["results"]]
    for r in f["results"]:
        lo, hi = r["CI_95"]
        assert lo < r["OR_adj"] < hi and 0 < r["p"] <= 1, r
    # kế hoạch lấy mẫu lại: so_lap × G dòng, mỗi lần đúng G cụm, nhãn ⊂ tập cụm; SHA ghi trong tóm tắt
    kh = pd.read_csv(tep)
    assert list(kh.columns) == ["lan", "thu_tu", "cum"] and len(kh) == 300 * 30
    assert set(kh.groupby("lan").size()) == {30} and set(kh["cum"]) <= set(range(1, 31))
    import hashlib

    assert f["bootstrap"]["sha256"] == hashlib.sha256(tep.read_bytes()).hexdigest()
    assert f["bootstrap"]["tep_ke_hoach"] == "kh.csv" and f["bootstrap"]["hat_giong"] == 5


def test_cung_hat_giong_cung_ket_qua_khac_hat_giong_khac_ktc():
    df = _df_cum()
    a = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "c"], "ban", so_lap=200, hat_giong=1)
    b = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "c"], "ban", so_lap=200, hat_giong=1)
    c = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "c"], "ban", so_lap=200, hat_giong=2)
    assert a["results"] == b["results"] and a["results"] != c["results"]


def test_ktc_bach_phan_vi_dung_cong_thuc_tren_chinh_mau_lap(tmp_path):
    """Tính lại tay từ kế hoạch: khớp Firth trên từng mẫu lặp ⇒ phân vị 2,5/97,5 tuyến tính ⇒ trùng engine."""
    df = _df_cum()
    tep = tmp_path / "kh.csv"
    f = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "c"], "ban", so_lap=200, hat_giong=3, tep_ke_hoach=tep)
    y = df["y"].to_numpy(float)
    X = np.column_stack([np.ones(len(df)), df[["x", "z", "c"]].to_numpy(float)])
    b, _l, _ok = RSA._firth_toi_uu(X, y)
    o = {k: np.flatnonzero(df["ban"].to_numpy() == k) for k in range(1, 31)}
    kh = pd.read_csv(tep)
    mau = []
    for _lan, g in kh.groupby("lan"):
        idx = np.concatenate([o[k] for k in g.sort_values("thu_tu")["cum"]])
        mau.append(RSA._firth_toi_uu(X[idx], y[idx], b0=b)[0][1])
    lo, hi = np.percentile(mau, [2.5, 97.5])
    r = f["results"][0]
    assert r["variable"] == "x" and r["CI_95"] == [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)]
    k = min(sum(v <= 0 for v in mau), sum(v >= 0 for v in mau))
    assert r["p"] == round(min(1.0, 2 * (k + 1) / (len(mau) + 1)), 4)


def test_p_bootstrap_khong_bao_gio_bang_0():
    df = _df_cum().assign(y=lambda d: np.where(d["x"] == 1, (d.index % 4 == 0).astype(int), (d.index % 40 == 0)))
    f = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z"], "ban", so_lap=200, hat_giong=1)
    assert f["results"][0]["p"] == round(2 / 201, 4), f["results"][0]


@pytest.mark.parametrize("kw, chu", [
    ({"cluster_col": None}, "cần cột cụm"),
    ({"cluster_col": "khong_co"}, "không có cột cụm"),
    ({"cluster_col": "ban", "so_lap": 100}, "ít nhất 200"),
])
def test_loi_ro_rang_khi_thieu_dieu_kien(kw, chu):
    f = RSA.firth_bootstrap_cum_model(_df_cum(), "y", "x", ["z"], **kw)
    assert chu in f["error"], f


def test_qua_nhieu_lan_lap_hong_la_loi_khong_bao_ktc_chon_loc():
    """Biến giả hiếm chỉ có ở MỘT cụm ⇒ ~1/e mẫu lặp vắng cụm đó ⇒ cột hằng 0 ⇒ ma trận thông tin suy biến."""
    df = _df_cum().assign(hiem=lambda d: (d["ban"] == 7).astype(int))
    f = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z", "hiem"], "ban", so_lap=200, hat_giong=1)
    assert "lần lặp bootstrap hỏng" in f["error"] and f["bootstrap"]["hong"] > 10, f
    assert "results" not in f


def test_firth_thuong_co_cum_chi_sang_phuong_phap_moi_va_bang_4b():
    assert PP in RSA.firth_logistic_model(_df_cum(), "y", "x", [], cluster_col="ban")["error"]
    f = RSA.firth_bootstrap_cum_model(_df_cum(), "y", "x", ["z"], "ban", so_lap=200, hat_giong=1)
    t = RSA.format_bien_co_hiem_text({**f, "ly_do": "EPV < 10"})
    assert "Cụm: «ban» (30 cụm) | lặp 200 lần, hạt giống 1, hỏng 0" in t and "OR (Firth)" in t
    assert "THĂM DÒ" not in t


def test_it_cum_gan_nhan_tham_do_khong_doi_so():
    """Quy tắc ít bàn khám (SAP C1a §5, sửa đổi số 6): dưới SO_CUM_IT_FIRTH cụm ⇒ nhãn THĂM DÒ, số giữ nguyên."""
    assert RSA.SO_CUM_IT_FIRTH == 15
    df = _df_cum(so_cum=14, m=25)
    it = RSA.firth_bootstrap_cum_model(df, "y", "x", ["z"], "ban", so_lap=200, hat_giong=1)
    assert it["so_cum"] == 14 and it["tham_do"] is True and "results" in it, it
    assert "THĂM DÒ" in it["canh_bao"][0] and "14 cụm" in it["canh_bao"][0]
    t = RSA.format_bien_co_hiem_text({**it, "ly_do": "EPV < 10"})
    assert "⚠ THĂM DÒ — chỉ có 14 cụm" in t and "OR (Firth)" in t
    du = RSA.firth_bootstrap_cum_model(_df_cum(so_cum=15, m=24), "y", "x", ["z"], "ban", so_lap=200, hat_giong=1)
    assert du["so_cum"] == 15 and "tham_do" not in du and "canh_bao" not in du and "results" in du, du


# ───────────────────────────── G4: danh mục, khuôn, bộ đọc, chốt ─────────────────────────────
def test_danh_muc_g4_g6_dong_bo_va_khuon_theo_cum():
    assert G4Q.BIEN_CO_HIEM[PP][1] is True and PP in RSA.BIEN_CO_HIEM_G6
    assert PP in G4Q.BIEN_CO_HIEM_CUM and "firth" not in G4Q.BIEN_CO_HIEM_CUM
    assert PP not in G4Q.BIEN_CO_HIEM_KHONG_CUM
    cum = G4Q.dong_khuon_bien_co_hiem(None, True)
    assert G4Q.BIEN_CO_HIEM[PP][0] in cum and "hồi quy logistic Firth (logistf) |" not in cum
    assert G4Q.dong_khuon_bien_co_hiem(None) == G4Q.DONG_KHUON_BIEN_CO_HIEM  # không cụm: khuôn cũ giữ nguyên
    assert G4Q.dong_khuon_bien_co_hiem("ca_the", True) == G4Q.DONG_KHUON_BIEN_CO_HIEM_DK  # ghép cá thể thắng
    assert HD.phuong_phap_bien_co_hiem(cum)["o_trong"] is True


@pytest.mark.parametrize("dong, pp", [
    (f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM[PP][0]}", PP),
    (f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** hồi quy logistic Firth (logistf); KTC 95 % bootstrap theo cụm bàn khám", PP),
    (f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** hồi quy logistic Firth (logistf)", "firth"),
    (f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** hồi quy logistic có điều kiện có phạt Firth theo bộ ghép", "firth_dk"),
    (f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** Firth; [CẦN THỐNG KÊ VIÊN CHỌN — bootstrap theo cụm | hồ sơ]", None),
])
def test_bo_doc_sap_nhan_phuong_phap(dong, pp):
    assert HD.phuong_phap_bien_co_hiem(dong)["phuong_phap"] == pp


#: 08/12/2026 — SAP quan sát phải nêu chiến lược kiểm soát nhiễu (G4-AUTO-04, Hiemstra 2019 PMID 31818263): fixture
#: §5 tối thiểu thêm lời khai để vẫn là SAP hợp lệ (sửa fixture, không nới assertion).
_NHIEU = "- Biến gây nhiễu chọn trước theo DAG (nguyên nhân của phơi nhiễm hoặc kết cục)\n"


def _auto04(dong5: str, cum: bool, ky: bool = False) -> dict:
    dong_cum = "- **Hiệu chỉnh cụm:** sai số chuẩn sandwich theo `ban`\n" if cum else ""
    text = ("### §4 PHÂN TÍCH CHÍNH\n- **Phương pháp:** Hồi quy logistic → OR\n" + dong_cum +
            "\n### §5 PHÂN TÍCH ĐA BIẾN\n- EPV ≈ 20; VIF < 5\n" + _NHIEU + dong5 + "\n\n### §6 DỮ LIỆU THIẾU\n")
    bao = G4Q.evaluate_g4_quality(study="S", checkpoint={"design_code": "cohort"}, artifact_text=text,
                                  g3_checkpoint={"design_code": "cohort"}, g1_checkpoint={}, meta={}, ledger_signed=ky,
                                  ledger_reason="", signature_scope=None, role_key_available=False, cross_gate_refs={})
    return next(c for c in bao["automatic_criteria"] if c["id"] == "G4-AUTO-04")


def test_co_cum_sap_dung_luat_cua_bo_doc_hop_dong():
    assert HD.co_cum_sap("- **Hiệu chỉnh cụm:** sandwich theo `ban`") is True
    assert HD.co_cum_sap("- **Hiệu chỉnh cụm:** không áp dụng") is False
    assert HD.co_cum_sap("- **Phương pháp:** GEE logistic") is True
    assert HD.co_cum_sap("- **Phương pháp:** Hồi quy logistic → OR") is False


def test_g4_auto04_firth_thuong_cho_thiet_ke_cum_chua_khoa_duoc():
    dong = lambda pp: f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM[pp][0]}"  # noqa: E731
    sai = _auto04(dong("firth"), cum=True)
    assert sai["status"] == "REVIEW" and "Firth thường" in sai["evidence"], sai
    assert _auto04(dong(PP), cum=True)["status"] == "PASS"
    nguoc = _auto04(dong(PP), cum=False)
    assert nguoc["status"] == "REVIEW" and "không có cấu trúc cụm" in nguoc["evidence"], nguoc
    assert _auto04(dong("firth"), cum=False)["status"] == "PASS"
    assert _auto04(dong("mo_ta_chinh_xac"), cum=True)["status"] == "PASS"
    da_ky = _auto04(dong("firth"), cum=True, ky=True)  # SAP đã ký trước luật: chỉ hiển thị
    assert da_ky["status"] == "PASS" and "chỉ hiển thị" in da_ky["evidence"], da_ky


def test_khuon_run_g4_auto_theo_cau_truc_cum():
    import run_g4_auto as G4

    def sap(**kw):
        return G4.generate("S", "Chủ đề", "cohort", "cohort", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-11-30", **kw)

    co = G4Q._section_body(sap(g3={"icc": 0.05, "cluster_size": 20, "design_effect": 1.95}), "§5")
    khong = G4Q._section_body(sap(), "§5")
    assert G4Q.DONG_KHUON_BIEN_CO_HIEM_CUM.strip() in co and G4Q.DONG_KHUON_BIEN_CO_HIEM.strip() in khong


# ───────────────────────────── G6: đặc tả ─────────────────────────────
SAP_CUM = (f"### §4 PHÂN TÍCH CHÍNH\n- **Phương pháp:** Hồi quy logistic → OR\n- **Hiệu chỉnh cụm:** sandwich\n\n"
           f"### §5 PHÂN TÍCH ĐA BIẾN\n- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM[PP][0]}\n\n"
           "### §6 DỮ LIỆU THIẾU\n")


def test_chay_sap_g6_kiem_cot_cum_hai_chieu():
    co = [{"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "y", "group": "g", "bien_co_hiem": PP,
                                                    "cot_cum": "ban"}}]
    assert CS6.kiem_bien_co_hiem_sap(co, SAP_CUM) == []
    thieu = [{"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "y", "group": "g", "bien_co_hiem": PP}}]
    assert "không khai cot_cum" in CS6.kiem_bien_co_hiem_sap(thieu, SAP_CUM)[0]
    sap_firth = SAP_CUM.replace(G4Q.BIEN_CO_HIEM[PP][0], G4Q.BIEN_CO_HIEM["firth"][0])
    ds = [{"id": "MT1", "vai": "chinh", "tham_so": {"outcome": "y", "group": "g", "bien_co_hiem": "firth",
                                                    "cot_cum": "ban"}}]
    assert PP in CS6.kiem_bien_co_hiem_sap(ds, sap_firth)[0]


# ───────────────────────────── cầu nối R / SPSS, bảng G7 ─────────────────────────────
def test_khuon_r_co_khoi_firth_bootstrap_cum():
    assert 'KET$firth_bootstrap_cum <- khoi("firth_bootstrap_cum"' in R.MAU_R
    assert "type = 7" in R.MAU_R and "isTRUE(FIRTH) || isTRUE(FIRTH_BOOT)" in R.MAU_R


def test_ke_hoach_bootstrap_kiem_sha(tmp_path):
    f = RSA.firth_bootstrap_cum_model(_df_cum(), "y", "x", ["z"], "ban", so_lap=200, hat_giong=1,
                                      tep_ke_hoach=tmp_path / "G6_firth_bootstrap_ke_hoach.csv")
    tom = {"bien_co_hiem": f}
    assert R.ke_hoach_bootstrap_cum(tmp_path, tom) == (tmp_path / "G6_firth_bootstrap_ke_hoach.csv").as_posix()
    assert R.ke_hoach_bootstrap_cum(tmp_path, {"bien_co_hiem": {"phuong_phap": "firth"}}) is None
    with open(tmp_path / "G6_firth_bootstrap_ke_hoach.csv", "a", encoding="utf-8") as fh:
        fh.write("201,1,1\n")
    with pytest.raises(R.TuChoi, match="SHA-256"):
        R.ke_hoach_bootstrap_cum(tmp_path, tom)
    (tmp_path / "G6_firth_bootstrap_ke_hoach.csv").unlink()
    with pytest.raises(R.TuChoi, match="thiếu tệp"):
        R.ke_hoach_bootstrap_cum(tmp_path, tom)
    with pytest.raises(R.TuChoi, match="tên tệp"):
        R.ke_hoach_bootstrap_cum(tmp_path, {"bien_co_hiem": {**f, "bootstrap": {"tep_ke_hoach": "../x.csv"}}})


def test_doi_chieu_r_spss_va_bang_g7():
    f = RSA.firth_bootstrap_cum_model(_df_cum(), "y", "x", ["z"], "ban", so_lap=200, hat_giong=1)
    he = {r["variable"]: {"uoc_luong": r["OR_adj"], "ci": r["CI_95"], "p": r["p"]} for r in f["results"]}
    d = R._firth_r({"bien_co_hiem": f}, {PP: {"n": f["n"], "he_so": he}}, {})
    assert len(d) == 2 and all(x["trang_thai"] == "khop" for x in d) and "bootstrap theo cụm" in d[0]["muc"]
    assert "R KHÔNG ra" in R._firth_r({"bien_co_hiem": f}, {}, {PP: "lỗi"})[0]["ghi_chu"]
    assert R._bien_co_hiem_r({"bien_co_hiem": f}, {}) == []
    sp = S.doi_chieu_firth(f)
    assert len(sp) == 2 and all(x["ghi_chu"] == S.KHONG_SO_FIRTH_BOOT_SPSS for x in sp)
    g7 = "\n".join(G7A._bang_bien_co_hiem_g6(f, "G6"))
    assert "95% CI bootstrap theo cụm" in g7 and "30 cụm «ban»" in g7 and "200/200 lần lặp" in g7


# ───────────────────────────── chạy THẬT: engine → R ─────────────────────────────
def _can_r() -> None:
    try:
        if R.kiem_moi_truong(R.tim_r())["thieu"]:
            pytest.skip("thiếu gói R của cầu nối")
    except Exception:  # noqa: BLE001
        pytest.skip("không kiểm được môi trường R")


@pytest.mark.skipif(not R.ung_vien_rscript(), reason="máy không có Rscript")
def test_that_engine_khop_r_logistf_tren_cung_ke_hoach(tmp_path, monkeypatch):
    from tests.test_cau_noi_r_ty_le_20261122 import _chay_cau_noi, _khung

    _can_r()
    df = _df_cum().assign(record_id=lambda d: [f"R{i}" for i in range(len(d))])[
        ["record_id", "y", "x", "z", "c", "ban"]]
    ts = ["--outcome", "y", "--group", "x", "--covariates", "z,c", "--outcome-type", "binary", "--cot-cum", "ban",
          "--bien-co-hiem", PP, "--so-lap-bootstrap", "200"]
    d = _khung(tmp_path, monkeypatch, "FB-R", df, ts)
    tom = json.loads((d / "G6_analysis_summary.json").read_text(encoding="utf-8"))
    assert tom["multivariate"]["rao_epv"] and tom["bien_co_hiem"]["phuong_phap"] == PP, tom.get("bien_co_hiem")
    assert (d / "G6_firth_bootstrap_ke_hoach.csv").is_file()
    dc = _chay_cau_noi("FB-R")
    fb = [x for x in dc["dong"] if "bootstrap theo cụm" in x["muc"]]
    assert len(fb) == 3 and all(x["trang_thai"] == "khop" for x in fb), fb


# ───────────────────── phân tích bổ sung `firth` (tools/phan_tich_sap_bo_sung.py · R_FIRTH) ─────────────────────
# Nhánh Firth của quy tắc EPV/tách biệt từng báo KTC hợp lý phạt hồ sơ (bỏ qua `cum` dù khoá này BẮT BUỘC). Nay KTC báo
# cáo là bootstrap theo cụm như engine; KTC hồ sơ chỉ giữ ở trường `ci_95_ho_so_khong_cum` để tham chiếu.
def test_phan_tich_bo_sung_firth_mac_dinh_va_san_200_lan_lap():
    import phan_tich_sap_bo_sung as PB

    co_so = {"outcome": "y", "x": "x", "covariates": ["z"], "cum": "ban", "muc_bien_co_epv": 1}
    assert not [x for x in PB.kiem_cau_hinh("firth", dict(co_so, so_lap=200, hat_giong=3)) if "so_lap" in x]
    loi = PB.kiem_cau_hinh("firth", dict(co_so, so_lap=199))
    assert any("so_lap" in x and "200" in x for x in loi), loi
    assert not [x for x in PB.kiem_cau_hinh("ppo", {"outcome": "y", "x": "x", "covariates": ["z"], "cum": "ban",
                                                    "so_lap": 20}) if "200" in x]  # sàn chỉ cho firth
    ch_r, *_ = PB.chuan_bi_r("firth", co_so, _df_cum())
    assert ch_r["so_lap"] == 1000 and ch_r["hat_giong"] == 1 and ch_r["nguong_cum"] == 15
    assert not PB.kiem_cau_hinh("firth", dict(co_so, nguong_cum=20))  # ngưỡng ít cụm là tuỳ chọn hợp lệ


def test_khuon_r_firth_bo_sung_lay_mau_lai_ca_cum():
    k = R.R_FIRTH
    for chu in ("set.seed(CH$hat_giong)", "sample(ds_cum, length(ds_cum), replace = TRUE)", "type = 7",
                "2 * (kk + 1) / (length(mau) + 1)", "ci_95_ho_so_khong_cum", "hong > 0.05 * CH$so_lap",
                "kq$tham_do <- kq$so_cum < CH$nguong_cum"):
        assert chu in k, chu


@pytest.mark.skipif(not R.ung_vien_rscript(), reason="máy không có Rscript")
def test_that_phan_tich_bo_sung_firth_ktc_bootstrap_cum(tmp_path):
    from tests.test_phan_tich_sap_bo_sung_20261122 import CO_SO, _chay_r, _gia_lap

    df = _gia_lap()
    for t in "abc":
        (tmp_path / t).mkdir()
    ch = dict(CO_SO, outcome="nhi", muc_bien_co_epv=0, nguong_epv=1e6, so_lap=200, hat_giong=7)
    kq, _ = _chay_r("firth", ch, df, tmp_path / "a")
    f = kq["firth"]
    assert kq["quy_tac"] == "firth" and "loi" not in f, f
    bs = f["bootstrap"]
    assert (bs["so_lap"], bs["hat_giong"]) == (200, 7) and bs["dung"] + bs["hong"] == 200 and bs["hong"] <= 10
    lo, hi = f["ci_95"]
    assert lo < f["uoc_luong"] < hi and f["ci_95"] != f["ci_95_ho_so_khong_cum"]
    assert 2 / (bs["dung"] + 1) - 1e-12 <= f["p"] <= 1 and "bootstrap theo cụm" in f["cach"]
    kq2, _ = _chay_r("firth", ch, df, tmp_path / "b")  # cùng hạt giống ⇒ cùng KTC
    assert kq2["firth"]["ci_95"] == f["ci_95"]
    assert (kq["so_cum"], kq["nguong_cum"], kq["tham_do"]) == (25, 15, False)
    assert "THĂM DÒ" not in kq["giai_thich_quy_tac"]
    kq3, _ = _chay_r("firth", dict(ch, hat_giong=8, nguong_cum=30), df, tmp_path / "c")
    assert kq3["firth"]["ci_95"] != f["ci_95"] and kq3["firth"]["uoc_luong"] == f["uoc_luong"]
    assert kq3["tham_do"] is True and "25 cụm < 30 ⇒ kết quả chỉ là THĂM DÒ" in kq3["giai_thich_quy_tac"]


# ─────────── MỘT cách tính KTC Firth khắp SAP và đề cương (30/11/2026) ───────────
# Lần sửa §5 C1a sang bootstrap theo cụm còn sót §9 («`logistf`, KTC hợp lý có phạt») và đề cương nộp mục 2.5.1 — hai
# chỗ cùng nói về MỘT mô hình mà ghi hai cách tính KTC. Bộ đọc dòng chung `hop_dong_sap.dong_firth_ktc_phat`; G4-AUTO-04
# chặn SAP chưa ký; nhất quán DC-06 bắt đề cương nộp.
@pytest.mark.parametrize("dong, co", [
    ("- Firth (`logistf`, KTC 95% hợp lý có phạt) khi < 10", True),
    ("hiệu chỉnh Firth, khoảng tin cậy tính theo hợp lý có phạt [26]", True),
    ("Firth regression, profile penalized likelihood confidence interval", True),
    ("Firth with penalised likelihood intervals", True),
    ("- Firth (`logistf`, KTC 95% bootstrap theo cụm bàn khám như §5) khi < 10", False),
    ("KTC hợp lý có phạt của mô hình Firth coi mọi người độc lập, nên KTC tính bằng bootstrap theo cụm", False),
    ("Khoảng tin cậy hợp lý có phạt (không nói mô hình nào)", False),
    ("hiệu chỉnh Firth khi dưới ngưỡng này", False),
])
def test_bo_doc_dong_firth_ktc_phat(dong, co):
    assert (HD.dong_firth_ktc_phat("dòng đầu\n" + dong) == [2]) is co


def test_g4_auto04_mot_cach_tinh_ktc_firth_trong_sap():
    dong5 = f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM[PP][0]}"
    sot = dong5 + "\n- Kịch bản nhị phân (§9): Firth (`logistf`, KTC 95% hợp lý có phạt) khi < 10"
    r = _auto04(sot, cum=True)
    assert r["status"] == "REVIEW" and "KTC hợp lý phạt" in r["evidence"], r
    sua = sot.replace("hợp lý có phạt", "bootstrap theo cụm bàn khám như §5")
    assert _auto04(sua, cum=True)["status"] == "PASS"
    ky = _auto04(sot, cum=True, ky=True)  # SAP đã ký trước luật: chỉ hiển thị, sửa đổi phải sửa
    assert ky["status"] == "PASS" and "đã ký trước luật này" in ky["evidence"], ky
    # SAP khai Firth thường (không cụm): KTC hợp lý có phạt là ĐÚNG cách — không bắt
    thuong = f"- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM['firth'][0]}\n- Firth (logistf, KTC hợp lý có phạt)"
    assert _auto04(thuong, cum=False)["status"] == "PASS"


def _dc06(goc: Path, dong_dc: str, sap_pp: str = PP) -> dict:
    import nhat_quan_xuyen_cong as NQ

    ma = "ZZTEST-DC06-20261130"
    d = goc / ma
    d.mkdir(parents=True)
    (d / f"DE_CUONG_NOP_HOI_DONG_{ma}.md").write_text(
        "# ĐỀ CƯƠNG\n\n**Phiên bản đề cương:** 1.0, ngày ……/……/2026\n\n---\n\n## 2.5.1\n\n" + dong_dc + "\n",
        encoding="utf-8", newline="\n")
    sap = f"### §5 PHÂN TÍCH ĐA BIẾN\n- **{G4Q.NHAN_BIEN_CO_HIEM}:** {G4Q.BIEN_CO_HIEM[sap_pp][0]}\n"
    return NQ._truc_de_cuong_nop(d, ma, {}, sap)


def test_dc06_de_cuong_nop_cung_cach_tinh_ktc_firth_voi_sap(tmp_path):
    import nhat_quan_xuyen_cong as NQ

    cu = "hiệu chỉnh Firth, khoảng tin cậy tính theo hợp lý có phạt [26]"
    sai = _dc06(tmp_path / "a", cu)
    assert sai["muc"] == NQ.MUC_LECH_MEM and "dòng 9" in sai["ghi_chu"] and "KTC hợp lý phạt" in sai["ghi_chu"], sai
    dung = _dc06(tmp_path / "b", "hiệu chỉnh Firth [26], khoảng tin cậy 95% tính bằng bootstrap theo cụm bàn khám")
    assert dung["muc"] == NQ.MUC_KHOP, dung
    assert _dc06(tmp_path / "c", cu, "firth")["muc"] == NQ.MUC_KHOP  # SAP Firth thường ⇒ KTC phạt đúng cách
