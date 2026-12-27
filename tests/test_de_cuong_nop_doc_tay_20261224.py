"""24/12/2026 — đọc tay đề cương nộp và SAP của bài ca bắt chéo, ghép cặp (hồ sơ giả lập đều «đạt» mà vẫn sai).

Lỗi thấy được: bảng bằng chứng chứa tài liệu phương pháp và ghi sai loại nghiên cứu; Phụ lục A in «Biến khác, Theo kế
hoạch phân tích» cho nửa số vai trò biến và chỉ tới «mục 4.9» trong khi mục phân tích là 4.10–4.12; SAP của thiết kế tự
đối chứng nói về «chứng», hứa kiểm định đặc điểm nền mà G6 không làm; công cụ sai lệch in kèm chữ «khi mã chuỗi là…».
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

import bien_the_thiet_ke as BT  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import protocol_checklist_items as PCI  # noqa: E402
import run_g4_auto as G4  # noqa: E402
import sinh_de_cuong_nop_hoi_dong as SD  # noqa: E402


# ── bảng bằng chứng ─────────────────────────────────────────────────────────────────────────────────────────────────
def _n(bai: dict, nhanh: dict | None = None):
    """Đề cương tối thiểu: {pmid: tên bài}, {pmid: nhánh tìm của G0}."""
    g0raw: dict = {}
    for p, k in (nhanh or {}).items():
        g0raw.setdefault(k, []).append({"pmid": p})
    return SimpleNamespace(td=SimpleNamespace(md={p: {"title": t} for p, t in bai.items()}), g0raw=g0raw,
                           ung_vien=list(bai))


def test_mo_dun_phuong_phap_co_that_va_doc_ra_pmid():
    thieu = [m for m in PCI.MO_DUN_PHUONG_PHAP if not (ROOT / "tools" / f"{m}.py").is_file()]
    assert thieu == []
    tap = PCI.pmid_phuong_phap_cua_he()
    # Hiemstra 2019, Gamble 2017, ROBINS-I, RoB 2, Dupont 1988, Seaman & Keogh 2015
    assert {"27733354", "31462531", "3233252", "26237003"} <= tap
    assert {str(v) for v in PCI.cap_doi_pmid_he_thong().values()} <= SD._pmid_phuong_phap_hoc() >= tap


def test_bai_lam_sang_cua_kho_gia_lap_khong_bi_coi_la_phuong_phap():
    """Mọi bài G0 tìm được trên PubMed của kho giả lập là bài của chủ đề ⇒ không bài nào thuộc tập phương pháp."""
    bai = set()
    for tep in sorted((ROOT / "tests" / "fixtures" / "gia_lap_nen_g0").rglob("G0_pubmed_raw.json")):
        for ds in json.loads(tep.read_text(encoding="utf-8")).values():
            bai |= {str(x["pmid"]) for x in (ds if isinstance(ds, list) else [])
                    if isinstance(x, dict) and x.get("pmid")}
    assert len(bai) > 100
    assert sorted(bai & SD._pmid_phuong_phap_hoc()) == []


def test_bang_bang_chung_bo_tai_lieu_phuong_phap_theo_pmid_va_theo_ten():
    n = _n({"27733354": "ROBINS-I: a tool for assessing risk of bias in non-randomised studies of interventions",
            "10884952": "Should we use a case-crossover design?",  # tên không tự nói là phương pháp ⇒ nhận theo PMID
            "11111111": "Guidelines for the content of statistical analysis plans in clinical trials",
            "22222222": "A mobile messaging intervention to improve adherence: the TARGET randomised trial",
            "33333333": "Effect of text messages on blood pressure: a systematic review and meta-analysis"},
           {"27733354": "rct", "10884952": "rct", "11111111": "guideline", "22222222": "rct", "33333333": "sr_ma"})
    loai = [x[1] for x in SD._LOAI_BAI]
    assert SD.tai_lieu_bang_31(n, loai) == ["22222222", "33333333"]
    assert [p for p in n.ung_vien if SD.la_tai_lieu_phuong_phap(n, p)] == ["27733354", "10884952", "11111111"]
    assert not SD._TIEU_DE_PHUONG_PHAP.search(n.td.md["10884952"]["title"])


@pytest.mark.parametrize("ten", [
    "Sample size calculations for matched case-control studies", "Statistical power for cluster trials",
    "PROBAST: A Tool to Assess the Risk of Bias and Applicability of Prediction Model Studies",
    "AMSTAR 2: a critical appraisal tool for systematic reviews", "CONSORT 2010 explanation and elaboration: updated",
    "The STROBE statement: guidelines for reporting observational studies",
])
def test_ten_bai_phuong_phap_duoc_nhan(ten):
    assert SD.la_tai_lieu_phuong_phap(_n({"99999999": ten}), "99999999")


@pytest.mark.parametrize("ten", [
    "Text messages and blood pressure control: a randomised trial",
    "Reporting of falls by older adults: a cohort study",
    "Risk of bias in physicians' perception of pain", "SPIRIT trial of amlodipine in primary care",
    "Power of attorney and advance care planning in dementia",
])
def test_bai_lam_sang_khong_bi_nhan_la_phuong_phap(ten):
    assert not SD.la_tai_lieu_phuong_phap(_n({"99999999": ten}), "99999999")


@pytest.mark.parametrize("ten, nhanh, loai", [
    ("Proton pump inhibitors and fractures: a non-randomised comparison of new users", "rct", "Nghiên cứu quan sát"),
    ("Body mass index and hypertension: a Mendelian randomization study", "rct", "Nghiên cứu quan sát"),
    ("Statins and dementia: emulating a target trial with routine data", None, "Nghiên cứu quan sát"),
    ("Text messages for adherence: study protocol for a randomised controlled trial", "rct", SD.LOAI_DE_CUONG),
    ("Design and rationale of the ABC trial", None, SD.LOAI_DE_CUONG),
    ("Statistical analysis plan for the XYZ trial of salt substitution", "rct", SD.LOAI_DE_CUONG),
    ("Non-randomised studies of telehealth: a systematic review", "sr_ma", "Tổng quan hệ thống/phân tích gộp"),
    ("Text messages for adherence: a randomised controlled trial", None, "Thử nghiệm ngẫu nhiên"),
])
def test_loai_bai_khong_doan_theo_chu_ngau_nhien(ten, nhanh, loai):
    assert SD._loai_bai(_n({"1": ten}, {"1": nhanh} if nhanh else None), "1") == loai


# ── phụ lục A ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _phu_luc(vai, meta=None, thiet_ke="case_control"):
    vai = list(vai)
    n = SimpleNamespace(ma_tran=[{"muc_tieu": "MT1", "khai_niem": f"đặc điểm thứ {i}", "vai_tro": v}
                                 for i, v in enumerate(vai)],
                        s=lambda *a: "hồi quy logistic có điều kiện", meta=meta or {}, thiet_ke=thiet_ke)
    dong = [ln.split("|") for ln in SD.phu_luc_a(n) if ln.startswith("| MT1")]
    return {vai[int(o[2].split()[-1])]: [x.strip() for x in o[3:5]] for o in dong}


def test_moi_vai_tro_cua_ma_tran_co_ten_va_cach_phan_tich_o_phu_luc_a():
    dong = _phu_luc(sorted(MT.VAI_TRO))
    assert set(dong) == set(MT.VAI_TRO)
    for vai, (ten, cach) in dong.items():
        assert ten and ten != "Biến khác", vai
        assert cach and cach != "Theo kế hoạch phân tích" and not re.search(r"mục \d", cach), (vai, cach)
    assert len({ten for ten, _ in dong.values()}) == len(dong)
    assert dong["ket_cuc_chinh"][1] == "Hồi quy logistic có điều kiện"


def _meta(ma: str, ma_chuoi: str) -> dict:
    return {"gate_params": {"G1": {BT.KHOA_G1: {"ma": ma}, "design_code": ma_chuoi}}, "design_code": ma_chuoi,
            "design": {"code": ma_chuoi}}


def test_phu_luc_a_cua_ca_bat_cheo_va_sinh_thai_noi_dung_y_nghia_rieng():
    cb = _phu_luc(["bo_ghep", "bien_ghep"], _meta("case_crossover", "case_control"))
    assert cb["bien_ghep"][0] == "Đặc điểm không đổi của người bệnh" and "Tự triệt tiêu" in cb["bien_ghep"][1]
    assert "từng người bệnh" in cb["bo_ghep"][1]
    assert _phu_luc(["bien_ghep"])["bien_ghep"][0] == "Biến dùng để ghép"
    st = _phu_luc(["thoi_gian"], _meta("ecological", "cross_sectional"), "cross_sectional")
    assert st["thoi_gian"] == ["Mẫu số của tỷ suất", "Đưa vào mô hình chính làm mẫu số của tỷ suất"]


# ── biến cấu trúc của phân tích ──────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("sap, de_cuong", [
    ("biến bộ ghép `ma_bo` (Bộ ghép (một người bệnh: 1 cửa sổ nguy cơ; 2 cửa sổ đối chứng)) *(từ ma trận mục "
     "tiêu–biến)*", "biến bộ ghép (một người bệnh: 1 cửa sổ nguy cơ; 2 cửa sổ đối chứng)"),
    ("biến cụm `ma_pk` (phòng khám (cụm ngẫu nhiên hoá)); biến thời gian `t` (Tháng thứ của chuỗi)",
     "biến cụm là phòng khám (cụm ngẫu nhiên hoá); biến thời gian là tháng thứ của chuỗi"),
    ("biến cờ tiểu thuần tập (0/1) `ttt` (Cờ tiểu thuần tập (0/1))", "biến cờ tiểu thuần tập (0/1)"),
    ("biến trọng số `w` (w)", "biến trọng số `w` (w)"),
])
def test_bien_cau_truc_doc_thanh_van_xuoi(sap, de_cuong):
    assert SD.bien_cau_truc_van_xuoi(sap) == de_cuong


def test_de_cuong_doi_bien_cau_truc_con_sap_giu_ma_bien():
    td = SimpleNamespace(thay=lambda x: x)
    dong = SD._ve_muc_sap(td, [("Biến cấu trúc của phân tích", "biến cụm `ma_pk` (Phòng khám)"),
                               ("Phương pháp", "GEE theo `ma_pk` (Phòng khám)")])
    assert dong[0] == "- Biến cấu trúc của phân tích: Biến cụm là phòng khám."
    assert "GEE" in dong[1] and " là " not in dong[1]
    sap = G4._them_bien_vai_tro("### §3 MÔ TẢ\n\n### §4 CHÍNH\n- **Trình bày:** x\n", {
        "bien_cau_truc": {"thoi_gian": "e"}, "khai_niem": {"e": "Số ca kỳ vọng"},
        "bien_the_thiet_ke": {"ma": "ecological"}})
    assert "biến mẫu số của tỷ suất `e` (Số ca kỳ vọng)" in sap
    sap = G4._them_bien_vai_tro("### §3 MÔ TẢ\n\n### §4 CHÍNH\n- **Trình bày:** x\n", {
        "bien_cau_truc": {"thoi_gian": "t"}, "khai_niem": {"t": "Tháng"}, "bien_the_thiet_ke": None})
    assert "biến thời gian `t` (Tháng)" in sap


# ── SAP của bệnh–chứng ghép cặp và ca bắt chéo ───────────────────────────────────────────────────────────────────────
def _sap(kieu: str, meta: dict | None = None) -> str:
    return G4.generate("S", "Chủ đề", "case_control", "case_control", "STROBE", 300, 0.05, 0.8, 1.5, "OR", "2026-12-24",
                       khung={"kieu_ghep": kieu}, hon_hop=meta or {})


def _muc(sap: str, so: int) -> str:
    m = re.search(rf"^### §{so}\b.*?(?=^### §|\Z)", sap, re.S | re.M)
    return m.group(0) if m else ""


def test_sap_ghep_cap_ca_the_khong_hua_kiem_dinh_dac_diem_nen():
    ghep, tan_suat = _muc(_sap("ca_the"), 3), _muc(_sap("tan_suat"), 3)
    assert "KHÔNG kiểm định ý nghĩa vì ca và chứng ghép cặp" in ghep and "t-test" not in ghep
    # 26/12/2026: bệnh–chứng không ghép cá thể cũng không kiểm định ở bảng mô tả, vì lý do khác
    assert "t-test" not in tan_suat and "ghép cặp" not in tan_suat and "xử lý bằng phân tích đa biến" in tan_suat


def test_sap_ca_bat_cheo_khong_noi_toi_nguoi_chung():
    cc = _sap("ca_the", _meta("case_crossover", "case_control"))
    dong = next(ln for ln in _muc(cc, 1).splitlines() if "Quần thể chính" in ln)
    assert "mỗi người tự đối chứng" in dong and "không có nhóm người chứng" in dong
    assert "individual matching" not in dong
    assert "trình bày chung theo người" in _muc(cc, 3) and "t-test" not in _muc(cc, 3)
    assert G4.DONG_MI_TU_DOI_CHUNG in _muc(cc, 6) and G4.DONG_MI_GHEP_CAP not in cc
    thuong = _sap("ca_the")
    assert G4.DONG_MI_GHEP_CAP in _muc(thuong, 6) and G4.DONG_MI_TU_DOI_CHUNG not in thuong
    assert "Ca bệnh vs chứng" in _muc(thuong, 1)


# ── yếu tố riêng của biến thể ────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("ma", ["repeated_measures", "competing_risks"])
def test_cong_cu_sai_lech_dung_theo_ma_chuoi(ma):
    rct = BT.danh_gia_sai_lech(_meta(ma, "rct"))
    cohort = BT.danh_gia_sai_lech(_meta(ma, "cohort"))
    assert rct == ["RoB 2 (PMID 31462531)"] and cohort == ["ROBINS-I (PMID 27733354)"]
    dong = next(x for x in BT.muc_sap(_meta(ma, "cohort")) if "Đánh giá nguy cơ sai lệch" in x)
    assert "ROBINS-I" in dong and "RoB 2" not in dong and "mã chuỗi" not in dong
    chua_ro = BT.danh_gia_sai_lech({"gate_params": {"G1": {BT.KHOA_G1: {"ma": ma}}}})
    assert len(chua_ro) == 1 and "RoB 2" in chua_ro[0] and "ROBINS-I" in chua_ro[0]


@pytest.mark.parametrize("ma, ma_chuoi, ten", [
    ("mendelian_randomization", "cross_sectional", "ngẫu nhiên Mendel"),
    ("n_of_1", "rct", "thử nghiệm N-of-1"),
    ("case_crossover", "case_control", "ca bắt chéo"),
])
def test_tieu_de_muc_rieng_giu_chu_hoa_va_khong_cat_cau(ma, ma_chuoi, ten):
    n = SimpleNamespace(meta=_meta(ma, ma_chuoi), thiet_ke=ma_chuoi)
    assert SD.ma_bien_the(n) == ma
    assert SD._ten_muc_bien_the(n) == f"Yếu tố riêng của thiết kế: {ten}"
    assert SD._ten_muc_bien_the(SimpleNamespace(meta={}, thiet_ke=ma_chuoi)) == ""


def test_de_cuong_khong_chep_cau_co_mau_cua_ma_chuoi():
    muc18 = [("Biến thể", "x"), ("Cỡ mẫu", "theo công thức của mã chuỗi ở G3 (§12)"),
             ("Đánh giá nguy cơ sai lệch", "ROBINS-E")]
    n = SimpleNamespace(meta=_meta("case_crossover", "case_control"), thiet_ke="case_control", g3cp={})
    assert [nh for nh, _ in SD.loc_muc_18_da_in(n, muc18)] == ["Đánh giá nguy cơ sai lệch"]
    n = SimpleNamespace(meta=_meta("scoping_review", "sr_ma"), thiet_ke="sr_ma", g3cp={})
    assert "Cỡ mẫu" in [nh for nh, _ in SD.loc_muc_18_da_in(n, muc18)]


def test_phu_luc_a_khong_goi_thiet_ke_khong_ghep_la_ghep_cap():
    """Chữ «ghép cặp với…» ở một vai trò làm chuẩn STROBE 6b/12d đòi tiêu chí ghép ở đề cương một nhánh, trước–sau."""
    import kiem_chuan_de_cuong_theo_muc as KC

    dinh = [vai for vai, (ten, cach) in SD.VAI_PHU_LUC_A.items()
            if vai not in ("bo_ghep", "bien_ghep") and re.search(KC.GHEP_CAP, f"{ten} | {cach}", re.I)]
    assert dinh == []


def test_phu_luc_a_neu_bien_nao_thay_dinh_nghia_chinh(monkeypatch):
    monkeypatch.setitem(SD.NHAN_BIEN, "so_ngay_30", "Số ngày dùng thuốc trong 30 ngày")
    monkeypatch.setitem(SD.NHAN_BIEN, "dang_dung", "dùng thuốc")

    def _cot_bien(bien: str) -> str:
        n = SimpleNamespace(ma_tran=[{"muc_tieu": "MT1", "khai_niem": "Phơi nhiễm dùng thuốc", "bien": bien,
                                      "vai_tro": "dinh_nghia_thay_the"}], s=lambda *a: "", meta={},
                            thiet_ke="case_control")
        return next(ln for ln in SD.phu_luc_a(n) if ln.startswith("| MT1")).split("|")[2].strip()

    assert _cot_bien("so_ngay_30") == "Phơi nhiễm dùng thuốc: Số ngày dùng thuốc trong 30 ngày"
    assert _cot_bien("dang_dung") == "Phơi nhiễm dùng thuốc"  # nhãn đã nằm trong khái niệm ⇒ không lặp
    assert _cot_bien("bien_chua_khai") == "Phơi nhiễm dùng thuốc"


def test_muc_nguon_phuong_phap_chi_con_ten_ngan_va_ma_trich_dan():
    meta = _meta("case_crossover", "case_control")
    dong = next(x for x in BT.muc_sap(meta) if "Nguồn phương pháp" in x)
    nhan, _, nd = dong.lstrip("- ").replace("**", "").partition(":")
    n = SimpleNamespace(meta=meta, thiet_ke="case_control", g3cp={})
    (_, gon), = SD.loc_muc_18_da_in(n, [(nhan, nd.strip())])
    nguon = BT.BIEN_THE["case_crossover"]["nguon_phuong_phap"]
    assert gon == "; ".join(f"{ten} (PMID {pmid})" for ten, _mo_ta, pmid in nguon) and len(gon) < len(nd)
    # thư mục không nhận ra được thì giữ nguyên, không làm mất nguồn
    la = [("Nguồn phương pháp", "sách giáo khoa")]
    assert SD.loc_muc_18_da_in(n, la) == la


def test_ten_phan_tich_giu_tron_bien_thay_the():
    import khung_bieu_bang as KBB

    a, b = "số ngày dùng thuốc giảm đau chống viêm trong 30 ngày trước ngày chỉ số", "đang dùng thuốc ở ngày chỉ số"
    dai = f"Định nghĩa thay thế: {a} thay cho {b} — vì định nghĩa chính bỏ qua liều và thời gian dùng"
    assert KBB._ten_phan_tich(dai) == f"Định nghĩa thay thế: {a} thay cho {b}"
    khac = "Phân tích độ nhạy " + "rất dài " * 15
    assert KBB._ten_phan_tich(khac + "; " + "chi tiết " * 20) == khac.strip()  # 27/12/2026: dừng ở vế câu
    assert KBB._ten_phan_tich("Ca đầy đủ — bỏ người thiếu") == "Ca đầy đủ — bỏ người thiếu"
