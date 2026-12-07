"""Cox G6 lấy cột BIẾN CỐ theo ma trận mục tiêu–biến (vai «su_kien»), không lấy biến thời gian (06/12/2026).

Việc tách từ phần B M2 của đánh giá cổng G6 (bác sĩ giao «Sửa Cox G6 lấy nhầm biến thời gian làm biến cố»). Ma trận cho
phép khai kết cục chính kiểu «thoi_gian_den_su_kien» (biến thời gian) kèm vai «su_kien» (chỉ báo 1/0) — đúng bố cục của
kịch bản `thuan_tap_song_con`. Trước bản vá: `ap_vai_tro_ma_tran` gán kết cục chính (biến thời gian) vào `outcome`, mọi
đường Cox dùng `outcome` làm cột biến cố ⇒ `Surv(time = thoi_gian_den_gay, event = thoi_gian_den_gay)` trong
03_analysis.R, `--outcome thoi_gian_den_gay` trong CLI Python, `"event": "thoi_gian_den_gay"` trong cú pháp SPSS xem
trước; vai «su_kien» bị bỏ qua. Mọi phép thử ngoại tuyến, không PII, không chạm dữ liệu thật.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "tools"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cau_noi_spss as CNS  # noqa: E402
import chay_sap_g6 as CS6  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import run_g6_auto as G6A  # noqa: E402

TG, SK, NHOM = "thoi_gian_den_gay", "gay_xuong", "ppi_dai_han"
HB = ["tuoi", "corticoid", "loang_xuong"]
ALL_VARS = ["record_id", NHOM, TG, SK, *HB]
KIEU = {NHOM: "radio", TG: "text", SK: "radio", "tuoi": "text", "corticoid": "radio", "loang_xuong": "radio"}
LUA_CHON = {NHOM: "0, Không | 1, Có", SK: "0, Không | 1, Có", "corticoid": "0, Không | 1, Có",
            "loang_xuong": "0, Không | 1, Có"}


def _vt(*, kieu_kc: str = "thoi_gian_den_su_kien", su_kien: str | None = SK, thoi_gian: str | None = None,
        ket_cuc: str = TG) -> dict:
    """Vai trò biến dựng từ dòng ma trận qua CHÍNH hàm của bộ kiểm ma trận (vai_tro_tu_dong)."""
    dong = [{"vai_tro": "ket_cuc_chinh", "bien": ket_cuc, "kieu": kieu_kc},
            {"vai_tro": "phoi_nhiem", "bien": NHOM, "kieu": "nhi_phan"},
            *({"vai_tro": "hiep_bien", "bien": b, "kieu": "lien_tuc"} for b in HB)]
    if su_kien:
        dong.append({"vai_tro": "su_kien", "bien": su_kien, "kieu": "nhi_phan"})
    if thoi_gian:
        dong.append({"vai_tro": "thoi_gian", "bien": thoi_gian, "kieu": "thoi_gian_den_su_kien"})
    return MT.vai_tro_tu_dong(dong)


def _v(vt: dict | None = None, *, outcome: str = TG, time_col: str | None = TG, lua_chon: dict | None = None) -> dict:
    """`v` như sau ap_vai_tro_ma_tran: kết cục chính theo ma trận vào `outcome`; dò từ khoá đã chọn `time_col`."""
    vt = _vt() if vt is None else vt
    return {"exposure": NHOM, "outcome": outcome, "time_col": time_col, "covariates": list(HB),
            "all_vars": list(ALL_VARS), "kieu_bien": dict(KIEU),
            "lua_chon_bien": dict(LUA_CHON if lua_chon is None else lua_chon), "vai_tro_ma_tran": vt,
            "detection_log": [], "nhom_con_sap": [], "nguong_tuoi_sap": None, "bien_phai_sinh": {}}


def _surv_dong(code: str) -> list[str]:
    """Các DÒNG có Surv(...) — khớp dòng thi hành/khuôn, không khớp cả tệp (luật 8 CLAUDE.md)."""
    return [d for d in code.splitlines() if "Surv(" in d]


# ───────────────────────────── ap_su_kien_cox: ba bố cục + điều kiện dừng ─────────────────────────────
def test_bo_cuc_1_ket_cuc_la_thoi_gian_lay_bien_co_tu_vai_su_kien():
    v = _v(time_col="follow_time")  # dò từ khoá rơi về tên dự phòng — ma trận phải thắng
    assert G6A.ap_su_kien_cox(v, "cohort", "HR") is None
    assert v["su_kien_col"] == SK and v["time_col"] == TG
    assert v["outcome"] == TG, "kết cục chính (hợp đồng SAP/ma trận) giữ nguyên — chỉ thêm cột biến cố"
    assert G6A._cot_bien_co(v) == SK
    assert any("Cox THEO MA TRẬN" in x and SK in x for x in v["detection_log"])


def test_bo_cuc_1_ap_cho_ca_rct_cox():
    v = _v()
    assert G6A.ap_su_kien_cox(v, "rct", "HR") is None and v["su_kien_col"] == SK


def test_bo_cuc_2_sap_goi_ket_cuc_la_bien_co_ma_tran_goi_la_thoi_gian():
    v = _v(outcome=SK, time_col="follow_time")
    assert G6A.ap_su_kien_cox(v, "cohort", "HR") is None
    assert v["su_kien_col"] == SK and v["time_col"] == TG


def test_bo_cuc_3_cu_ket_cuc_la_chi_bao_bien_co_giu_nguyen():
    vt = _vt(kieu_kc="nhi_phan", ket_cuc=SK, su_kien=None, thoi_gian=TG)
    v = _v(vt, outcome=SK, time_col=TG)
    assert G6A.ap_su_kien_cox(v, "cohort", "HR") is None
    assert "su_kien_col" not in v and v["outcome"] == SK and v["time_col"] == TG
    assert G6A._cot_bien_co(v) == SK


@pytest.mark.parametrize("design,effect,v_them", [
    ("cohort", "RR", {}), ("cohort", "MD", {}), ("cross_sectional", "HR", {}), ("case_control", "OR", {}),
    ("cohort", "HR", {"canh_tranh": True}), ("cohort", "HR", {"its": True}), ("cohort", "HR", {"paired": True}),
])
def test_khong_ap_ngoai_cox_hoac_khi_co_duong_rieng(design, effect, v_them):
    """Kết cục nhị phân/liên tục, thiết kế không Cox, nguy cơ cạnh tranh (mã 0/1/2) và phân tích đặc thù: không đụng."""
    v = {**_v(), **v_them}
    assert G6A.ap_su_kien_cox(v, design, effect) is None and "su_kien_col" not in v


def test_dung_khi_ket_cuc_la_thoi_gian_ma_khong_co_su_kien():
    v = _v(_vt(su_kien=None))
    ly_do = G6A.ap_su_kien_cox(v, "cohort", "HR")
    assert ly_do and "su_kien" in ly_do and TG in ly_do and "không đoán" in ly_do
    assert "su_kien_col" not in v


def test_dung_khi_khong_ma_tran_ma_ket_cuc_trung_bien_thoi_gian():
    """Không có ma trận: kết cục chính trùng biến thời gian dò được ⇒ Cox không có cột biến cố — dừng, không ra HR."""
    v = _v({}, outcome=TG, time_col=TG)
    ly_do = G6A.ap_su_kien_cox(v, "cohort", "HR")
    assert ly_do and "su_kien" in ly_do


def test_dung_khi_ma_tran_khai_hai_bien_thoi_gian():
    v = _v(_vt(thoi_gian="thoi_gian_theo_doi"))
    v["all_vars"].append("thoi_gian_theo_doi")
    ly_do = G6A.ap_su_kien_cox(v, "cohort", "HR")
    assert ly_do and "HAI biến thời gian" in ly_do and "thoi_gian_theo_doi" in ly_do


def test_dung_khi_bien_su_kien_vang_trong_tu_dien():
    v = _v()
    v["all_vars"].remove(SK)
    ly_do = G6A.ap_su_kien_cox(v, "cohort", "HR")
    assert ly_do and "KHÔNG có trong từ điển G5" in ly_do and SK in ly_do


@pytest.mark.parametrize("choices", ["1, Có | 2, Không", "0, Kiểm duyệt | 1, Gãy | 2, Tử vong", "0, Không",
                                     "a, Có | b, Không"])
def test_dung_khi_ma_su_kien_ngoai_0_1(choices):
    v = _v(lua_chon={**LUA_CHON, SK: choices})
    ly_do = G6A.ap_su_kien_cox(v, "cohort", "HR")
    assert ly_do and "mã 1 (biến cố)" in ly_do and SK in ly_do


def test_ma_su_kien_yesno_khong_co_choices_van_qua():
    v = _v(lua_chon={k: c for k, c in LUA_CHON.items() if k != SK})
    v["kieu_bien"][SK] = "yesno"
    assert G6A.ap_su_kien_cox(v, "cohort", "HR") is None and v["su_kien_col"] == SK


# ───────────────────────────── mọi đường Cox dùng cột biến cố ─────────────────────────────
@pytest.fixture()
def v_cox():
    v = _v(time_col="follow_time")
    assert G6A.ap_su_kien_cox(v, "cohort", "HR") is None
    return v


def test_r03_cohort_surv_event_la_su_kien(v_cox):
    code = G6A.make_r03_cohort(v_cox, 6008, 0.05, 0.8, 1.33, "HR")
    dong = _surv_dong(code)
    assert dong, "khuôn R cohort phải có Surv()"
    assert all(f"event = df${TG}" not in d and f"Surv({TG}, {TG})" not in d for d in dong), dong
    assert any(f"Surv(time = df${TG}, event = df${SK})" in d for d in dong), dong
    assert any(f"Surv({TG}, {SK})" in d for d in dong), "công thức MI cũng phải dùng cột biến cố"


def test_r03_rct_surv_event_la_su_kien(v_cox):
    dong = _surv_dong(G6A._r03_rct_with_vars(v_cox))
    assert any(f"Surv({TG}, {SK})" in d for d in dong) and not any(f"Surv({TG}, {TG})" in d for d in dong), dong


def test_cli_python_outcome_mac_dinh_la_su_kien(v_cox):
    code = G6A.make_run_analysis_cli(v_cox, 6008, "ZZ-COX", "cohort", "HR")
    dong = [d for d in code.splitlines() if 'p.add_argument("--outcome"' in d]
    assert len(dong) == 1 and f'default="{SK}"' in dong[0], dong


def test_do_nhay_outcome_mac_dinh_la_su_kien(v_cox):
    code = G6A.make_sensitivity_analysis(v_cox, "ZZ-COX", "cohort", "HR")
    dong = [d for d in code.splitlines() if "'--outcome'" in d]
    assert dong and all(f"default='{SK}'" in d for d in dong), dong


def test_a7_khoi_chay_va_dong_bien(v_cox):
    khoi = "\n".join(G6A._khoi_chay_py_a7("ZZ-COX", "cohort", v_cox, NHOM, v_cox["outcome"], v_cox["time_col"], HB))
    assert re.search(rf"--outcome {SK}\b", khoi) and re.search(rf"--time {TG}\b", khoi), khoi
    assert not re.search(rf"--outcome {TG}\b", khoi)
    bang = G6A._dong_bien_a7(v_cox, NHOM, v_cox["outcome"], v_cox["time_col"])
    assert any(f"`{SK}`" in d and "1 = biến cố" in d for d in bang)
    assert any(f"`{TG}`" in d and "thoi_gian_den_su_kien" in d for d in bang)


def test_bien_can_cho_r_nap_cot_bien_co(v_cox):
    assert SK in G6A.bien_can_cho_r(v_cox) and TG in G6A.bien_can_cho_r(v_cox)


def test_ten_cot_bien_co_sai_dinh_danh_bi_chan(v_cox):
    v_cox["su_kien_col"] = "gãy xương"
    with pytest.raises(SystemExit):
        G6A._reject_if_variable_names_invalid(v_cox)


def test_spss_xem_truoc_event_la_su_kien(v_cox, tmp_path, monkeypatch):
    bat: dict = {}

    def _cu_phap(study, man, dt, kq):
        bat.update(dt)
        return "* cu phap.", [], None

    monkeypatch.setattr(CNS, "doc_tu_dien", lambda p: {})
    monkeypatch.setattr(CNS, "doc_ma_thieu", lambda p: [])
    monkeypatch.setattr(CNS, "man_tu_tu_dien", lambda td, mt, sav: ({"bien": []}, []))
    monkeypatch.setattr(CNS, "cu_phap_phan_tich", _cu_phap)
    monkeypatch.setattr(CNS, "cu_phap_bo_sung", lambda *a, **k: ("", [], None))
    CNS.sps_tu_tu_dien("ZZ-COX", tmp_path, v_cox, None, "cohort", sinh_ton=True)
    assert bat["time"] == TG and bat["event"] == SK and bat["outcome"] is None


# ───────────────────────────── chốt ở nơi chạy thật ─────────────────────────────
def _dac_ta(time: str, event: str) -> dict:
    return {"nguon_sap": "khong_co.md", "phan_tich": [
        {"id": "chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "Cox hiệu chỉnh",
         "tham_so": {"time": time, "event": event, "group": NHOM, "covariates": HB}}]}


def test_chay_sap_kiem_tu_choi_event_trung_bien_thoi_gian(tmp_path):
    loi = CS6.kiem_dac_ta(tmp_path, _dac_ta(TG, TG))["loi"]
    assert any("trùng biến thời gian" in x for x in loi), loi
    loi_dung = CS6.kiem_dac_ta(tmp_path, _dac_ta(TG, SK))["loi"]
    assert not any("trùng biến thời gian" in x for x in loi_dung), loi_dung


def test_run_stats_dung_khi_event_trung_time(tmp_path):
    r = subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "run_stats_analysis.py"), "--data",
                        str(tmp_path / "khong_co.csv"), "--time", TG, "--event", TG, "--group", NHOM],
                       capture_output=True, text=True, encoding="utf-8", timeout=120, cwd=str(tmp_path))
    assert r.returncode == 1 and "trùng --time" in r.stdout, (r.returncode, r.stdout[-500:], r.stderr[-500:])


# ───────────────────────────── đầu–cuối: run_g6_auto.main() trên thuần tập Cox dựng tay ─────────────────────────────
STUDY_DC = "G6COX-SK"


def _hang(var: str, muc: str, kieu: str = "text", nhan: str = "", lua_chon: str = "", xac_thuc: str = "") -> tuple:
    return (var, "phieu", muc, kieu, nhan or var, lua_chon, "", xac_thuc, "", "", "y", "")


_HANG_COX = [
    _hang("record_id", "Hành chính", nhan="Mã nghiên cứu"),
    _hang(NHOM, "Phơi nhiễm", kieu="radio", nhan="Dùng PPI kéo dài", lua_chon="0, Không | 1, Có"),
    _hang("tuoi", "Đặc điểm nền", nhan="Tuổi (năm)", xac_thuc="integer"),
    _hang("corticoid", "", kieu="radio", nhan="Corticoid toàn thân", lua_chon="0, Không | 1, Có"),
    _hang("loang_xuong", "", kieu="radio", nhan="Loãng xương", lua_chon="0, Không | 1, Có"),
    _hang(SK, "Kết cục chính", kieu="radio", nhan="Gãy xương mới (BIẾN CỐ)", lua_chon="0, Không | 1, Có"),
    _hang(TG, "", nhan="Thời gian đến gãy xương hoặc kiểm duyệt (tháng)", xac_thuc="number"),
]

_SAP_COX = ("# SAP\n\n### §2 KẾT CỤC\n\n"
            "- **Kết cục chính:** Thời gian đến gãy xương đầu tiên (`thoi_gian_den_gay`)  \n\n"
            "### §4 PHÂN TÍCH CHÍNH\n\n- **Phương pháp:** hồi quy Cox (HR + KTC 95%), Kaplan–Meier theo nhóm  \n\n"
            "### §5 PHÂN TÍCH ĐA BIẾN\n\n- **Biến độc lập đưa vào:** ppi_dai_han + tuoi, corticoid, loang_xuong  \n\n"
            "### §6 DỮ LIỆU THIẾU\n\n- **Chiến lược:** Complete case  \n\n"
            "### §7 PHÂN TÍCH NHÓM NHỎ\n\nKhông có.\n\n"
            "### §10 PHẦN MỀM + SEED\n\n- **Random seed:** 20261206  \n\n"
            "### §12 ALPHA + POWER\n\n- **Alpha (two-sided):** 0.05  \n")


def test_dau_cuoi_main_thuan_tap_cox_dung_bien_co_theo_ma_tran(tmp_path, monkeypatch):
    """Đúng bố cục `thuan_tap_song_con`: SAP §2 + ma trận gọi kết cục chính là biến THỜI GIAN, vai «su_kien» là chỉ báo.
    Ma trận ĐẠT được thay bằng vai trò dựng từ dòng ma trận (bộ kiểm ma trận có test riêng) — main() phải tự gọi
    ap_su_kien_cox và mọi tệp sinh ra dùng `gay_xuong` làm cột biến cố."""
    import contextlib
    import io
    import json

    import cong_song as CS  # noqa: PLC0415
    import run_g5_auto as G5  # noqa: PLC0415

    goc = tmp_path / "goc"
    out = goc / "exports" / STUDY_DC
    out.mkdir(parents=True)
    (out / "G1_checkpoint.json").write_text(json.dumps({"design": {"internal_code": "cohort"}}), encoding="utf-8",
                                            newline="\n")
    (out / "G3_checkpoint.json").write_text(json.dumps({"effect_type": "HR", "n_adjusted": 6008, "alpha": 0.05}),
                                            encoding="utf-8", newline="\n")
    (out / f"G4_A5_SAP_FINAL_{STUDY_DC}.md").write_text(_SAP_COX, encoding="utf-8", newline="\n")
    G5.generate_csv(STUDY_DC, out, _HANG_COX)
    monkeypatch.setattr(MT, "vai_tro_bien", lambda d, s: _vt())
    CS.xoa_dem()
    monkeypatch.setattr(G6A, "BASE", goc)
    monkeypatch.setattr(sys, "argv", ["run_g6_auto.py", "--study", STUDY_DC])
    with contextlib.redirect_stdout(io.StringIO()):
        G6A.main()
    CS.xoa_dem()
    cp = json.loads((out / "G6_checkpoint.json").read_text(encoding="utf-8"))
    vd = cp["variables_detected"]
    assert cp["design_code"] == "cohort" and vd["outcome"] == TG and vd["time_col"] == TG and vd["su_kien_col"] == SK
    dong = _surv_dong((out / "scripts" / "03_analysis.R").read_text(encoding="utf-8"))
    assert any(f"event = df${SK}" in d for d in dong) and not any(f"event = df${TG}" in d for d in dong), dong
    cli = (out / "scripts" / "run_analysis_cli.py").read_text(encoding="utf-8")
    assert [d for d in cli.splitlines() if 'p.add_argument("--outcome"' in d][0].count(f'default="{SK}"') == 1
    a7 = (out / f"G6_A7_ANALYSIS_SCRIPTS_{STUDY_DC}.md").read_text(encoding="utf-8")
    assert re.search(rf"--outcome {SK}\b", a7) and "Cox THEO MA TRẬN" in a7
    sps = [d for t in (out / "scripts").glob("*.sps") for d in t.read_text(encoding="utf-8").splitlines()
           if "/STATUS=" in d]
    assert sps and all(f"/STATUS={SK}(1)" in d for d in sps), sps  # trước bản vá: /STATUS=thoi_gian_den_gay(1)
