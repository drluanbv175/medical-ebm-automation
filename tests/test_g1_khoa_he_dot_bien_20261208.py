"""Khoá hệ cổng G1 (08/12/2026, M1) — mỗi test nhắm ĐÚNG MỘT dòng quyết định của cổng G1.

Bác sĩ (08/12/2026): «Hãy hoàn thiện cổng G1 sau đó khóa lại cho tôi … chuẩn quốc tế». Trước lượt này sổ đột biến
`config/dot_bien_dinh_ky.json` chỉ phủ 1 dòng của `tools/g1_quality_gate.py` và 2 dòng của `tools/run_g1_auto.py` — sửa
nhầm hay gỡ một dòng quyết định G1 khác thì không lượt kiểm định kỳ nào biết. Lượt này sinh ứng viên đột biến cho mọi
dòng quyết định (G1-AUTO-00…08, G1-HUMAN-01…08, kết luận, dấu vân tay, chấm lại `evaluate_study`, guardrail R2–R7 và
hai chỗ nối của `run_g1_auto.main`), đo trên bộ test G1, rồi viết test cho đột biến sống sót. Tên test ghi mã đột biến.
Không nới chốt nào: chỉ thêm phép thử.

Một ứng viên bị loại khỏi sổ vì là đột biến TƯƠNG ĐƯƠNG, không phải vì thiếu test: G1M-H08-THOI-GIAN (gỡ
`_valid_review_time(reviewed_at)` khỏi HUMAN-08) — `cong_song.xac_nhan_gan_noi_dung` cùng dòng đã đòi `reviewed_at` là
ISO-8601 không ở tương lai (một chuỗi ISO không bao giờ mang nhãn nháp mà `_present` loại), nên không có đầu vào nào làm
hai bản khác kết quả. Cùng lẽ với G0M-H07-THOI-GIAN của khoá hệ G0.

Căn cứ chuẩn của các dòng được khoá (đã có trong `_STANDARDS_BASIS` của bộ chấm): SPIRIT 2025 (PMID 40294593) cho đề
cương RCT; ICH E9(R1) cho estimand 5 thuộc tính; ICH E6(R3) Annex 2 cho thiết kế phương pháp mới; STROBE (PMID 18064739)
mục 12d cho kiểu ghép bệnh–chứng; PRISMA-P 2015 cho nguồn tìm và ngày tìm cuối; GRAMMS (PMID 18416914) cho đề tài hỗn
hợp; Singapore Statement (PMID 21390871) và ICMJE 01/2026 cho truy nguyên nguồn.
"""
from __future__ import annotations

import ast
import copy
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cong_song as CS  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import run_g1_auto as R1  # noqa: E402
from test_g1_quality_gate import _a2_text, _build_case, _chot_g1, _confirmed_meta, _design, _evaluate, _g0  # noqa: E402

_BIAS_DINH_TINH = [
    ("Credibility", "Triangulation; member checking"),
    ("Transferability", "Mô tả dày bối cảnh + mẫu"),
    ("Dependability", "Audit trail"),
    ("Confirmability", "Reflexivity"),
    ("Reporting bias", "COREQ/SRQR đầy đủ"),
]


def _row(report: dict, cid: str) -> dict:
    return next(r for r in report["automatic_criteria"] + report["human_criteria"] if r["id"] == cid)


def _cham(tmp_path: Path, meta: dict | None = None, design: dict | None = None, g0: dict | None = None,
          chot: bool = True, **kw) -> dict:
    """Chấm G1 với gate_params.G1 đã được PI «chốt» đúng nội dung (dấu khớp) ⇒ chỉ tiêu chí đang thử đổi."""
    design = _design() if design is None else design
    meta = _confirmed_meta() if meta is None else meta
    if chot:
        _chot_g1(meta, design)
    return _evaluate(_build_case(tmp_path, meta=meta, g0=g0, design_value=design), **kw)


def _cham_case(tmp_path: Path, design: dict | None = None, meta: dict | None = None):
    design = _design() if design is None else design
    meta = _chot_g1(_confirmed_meta() if meta is None else meta, design)
    return _build_case(tmp_path, meta=meta, design_value=design)


def _nen_xanh(tmp_path: Path) -> None:
    r = _cham(tmp_path)
    assert r["status"] == G1Q.STATUS_CONFIRMED, r["pending_actions"]


def _meta_dinh_tinh() -> tuple[dict, dict]:
    design = _design(primary="Nghiên cứu định tính", internal_code="qualitative", reporting_standard="COREQ hoặc SRQR",
                     protocol_standard="Protocol/reflexivity plan", bias_controls=list(_BIAS_DINH_TINH))
    meta = _confirmed_meta()
    meta["design_code"] = "qualitative"
    g1 = meta["gate_params"]["G1"]
    g1.update({"design": "qualitative", "research_question": "Người bệnh trải nghiệm rào cản điều trị ra sao?",
               "central_phenomenon": "Trải nghiệm rào cản điều trị", "qualitative_approach": "Phân tích chủ đề",
               "data_collection_method": "Phỏng vấn bán cấu trúc",
               "saturation_criterion": "Dừng khi không còn mã mới có ý nghĩa"})
    del g1["primary_outcome"]
    return design, meta


def _meta_tong_quan() -> tuple[dict, dict]:
    design = _design(primary="Tổng quan hệ thống", internal_code="sr_ma", reporting_standard="PRISMA 2020",
                     protocol_standard="PRISMA-P; đăng ký PROSPERO")
    meta = _confirmed_meta()
    meta["design_code"] = "sr_ma"
    g1 = meta["gate_params"]["G1"]
    g1.update({"design": "sr_ma", "research_question": "Ở người lớn, X so với chuẩn ảnh hưởng Y thế nào?",
               "information_sources": ["MEDLINE", "Embase", "CENTRAL"],
               "search_strategy": "Chiến lược từng nguồn lưu phụ lục", "search_last_date": "2026-07-28",
               "study_selection_process": "Hai người chọn độc lập"})
    for k in ("population", "setting", "study_period", "recruitment_strategy", "follow_up_schedule"):
        g1.pop(k)
    return design, meta


# ── G1-AUTO-00 / 01 ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_nen_ca_chot_day_du_la_confirmed(tmp_path):
    _nen_xanh(tmp_path)


def test_g1m_auto00_guardrail_ban_thi_block(tmp_path):
    r = _cham(tmp_path, guardrail_passed=False)
    assert _row(r, "G1-AUTO-00")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def _song(muc: str, status: str, nguon: str = CS.NGUON_SONG) -> dict:
    return {"gate": "G0", "nguon": nguon, "muc": muc, "status": status, "trang_thai_luu": "PASS_G0_CONFIRMED",
            "ly_do": "thử"}


def test_g1m_auto01_g0_song_loi_khong_roi_ve_ban_luu_pass(tmp_path):
    r = _cham(tmp_path, g0_song=_song(CS.KHONG_DO_DUOC, CS.KHONG_DO_DUOC, nguon=CS.NGUON_LOI))
    assert _row(r, "G1-AUTO-01")["status"] == "REVIEW"
    assert r["status"] != G1Q.STATUS_CONFIRMED


def test_g1m_auto01_g0_song_blocked_thi_block(tmp_path):
    r = _cham(tmp_path, g0_song=_song("BLOCKED", "BLOCKED"))
    assert _row(r, "G1-AUTO-01")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def test_g1m_auto01_g0_song_khong_do_duoc_khong_phai_dat(tmp_path):
    r = _cham(tmp_path, g0_song=_song(CS.KHONG_DO_DUOC, CS.KHONG_DO_DUOC))
    assert _row(r, "G1-AUTO-01")["status"] == "REVIEW"


def test_g1m_auto01_g0_song_con_nhap_thang_ban_luu_pass(tmp_path):
    r = _cham(tmp_path, g0_song=_song("DRAFT", "DRAFT_READY_NEEDS_HUMAN_REVIEW"))
    row = _row(r, "G1-AUTO-01")
    assert row["status"] == "REVIEW" and "bản LƯU=PASS_G0_CONFIRMED" in row["evidence"]
    assert r["status"] == G1Q.STATUS_DRAFT_READY


def test_g1m_auto01_g0_song_pass_thi_pass(tmp_path):
    r = _cham(tmp_path, g0_song=_song("PASS", "PASS_G0_CONFIRMED"))
    assert _row(r, "G1-AUTO-01")["status"] == "PASS" and r["status"] == G1Q.STATUS_CONFIRMED


def test_g1m_auto01_chua_co_g0_thi_review(tmp_path):
    r = _cham(tmp_path, g0={})
    assert _row(r, "G1-AUTO-01")["status"] == "REVIEW"


def test_g1m_auto01_g0_luu_blocked_thi_block(tmp_path):
    g0 = _g0()
    g0["quality_gate"] = {"status": "BLOCKED"}
    r = _cham(tmp_path, g0=g0)
    assert _row(r, "G1-AUTO-01")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def test_g1m_auto01_g0_luu_chua_confirmed_thi_review(tmp_path):
    g0 = _g0()
    g0["quality_gate"] = {"status": "DRAFT_READY_NEEDS_HUMAN_REVIEW"}
    assert _row(_cham(tmp_path, g0=g0), "G1-AUTO-01")["status"] == "REVIEW"


def _g0_kieu_cu(passed) -> dict:
    g0 = _g0()
    g0.pop("quality_gate")
    g0.pop("quality_contract_version")
    g0["guardrail"] = {"passed": passed, "errors": []}
    return g0


def test_g1m_auto01_g0_kieu_cu_guardrail_sach_van_review(tmp_path):
    assert _row(_cham(tmp_path, g0=_g0_kieu_cu(True)), "G1-AUTO-01")["status"] == "REVIEW"


def test_g1m_auto01_g0_kieu_cu_guardrail_ban_thi_block(tmp_path):
    assert _row(_cham(tmp_path, g0=_g0_kieu_cu(False)), "G1-AUTO-01")["status"] == "BLOCK"


def test_g1m_auto01_guardrail_g0_chuoi_false_khong_tinh_la_sach(tmp_path):
    assert _row(_cham(tmp_path, g0=_g0_kieu_cu("false")), "G1-AUTO-01")["status"] == "BLOCK"


# ── G1-AUTO-02 / 02c / 02e / 02f / 02d / 02b ───────────────────────────────────────────────────────────────────────
def test_g1m_auto02_ma_thiet_ke_ngoai_vocabulary_thi_block(tmp_path):
    r = _cham(tmp_path, design=_design(internal_code="stepped_wedge"))
    assert _row(r, "G1-AUTO-02")["status"] == "BLOCK"


def test_g1m_auto02c_pin_bi_tu_choi_thi_block(tmp_path):
    r = _cham(tmp_path, design=_design(pin_bi_tu_choi="stepped-wedge"))
    assert _row(r, "G1-AUTO-02c")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def test_g1m_auto02e_hon_hop_thieu_gramms_thi_block(tmp_path):
    meta = _confirmed_meta()
    meta["gate_params"]["G1"]["mixed_methods"] = {"thiet_ke": "convergent"}
    row = _row(_cham(tmp_path, meta=meta), "G1-AUTO-02e")
    assert row["status"] == "BLOCK" and "ly_do" in row["evidence"]


def test_g1m_auto02f_bien_the_thieu_yeu_to_thi_block(tmp_path):
    meta = _confirmed_meta()
    meta["gate_params"]["G1"]["bien_the_thiet_ke"] = {"ma": "case_series"}
    row = _row(_cham(tmp_path, meta=meta), "G1-AUTO-02f")
    assert row["status"] == "BLOCK"


def _meta_qt(qt: str) -> dict:
    meta = _confirmed_meta()
    meta["gate_params"]["G0"] = {"question_type": qt}
    return meta


def test_g1m_auto02d_thiet_ke_ngoai_nhom_cua_loai_cau_hoi_khong_pass(tmp_path):
    meta = _meta_qt("diagnosis")
    del meta["gate_params"]["G1"]["design"]
    meta["gate_params"]["G1"]["design_confirmed"] = False
    row = _row(_cham(tmp_path, meta=meta), "G1-AUTO-02d")
    assert row["status"] == "BLOCK" and "do MÁY suy" in row["evidence"]


def test_g1m_auto02d_pi_da_ghim_ngoai_nhom_thi_review(tmp_path):
    row = _row(_cham(tmp_path, meta=_meta_qt("diagnosis")), "G1-AUTO-02d")
    assert row["status"] == "REVIEW" and "PI đã ghim" in row["evidence"]


def test_g1m_auto02d_trong_nhom_thi_pass(tmp_path):
    assert _row(_cham(tmp_path, meta=_meta_qt("treatment")), "G1-AUTO-02d")["status"] == "PASS"


def test_g1m_auto02b_rct_chua_khai_annex2_thi_review(tmp_path):
    meta = _confirmed_meta()
    del meta["gate_params"]["G1"]["annex2"]
    assert _row(_cham(tmp_path, meta=meta), "G1-AUTO-02b")["status"] == "REVIEW"


def test_g1m_auto02b_annex2_khai_ap_dung_thieu_phuong_phap_thi_block(tmp_path):
    meta = _confirmed_meta()
    meta["gate_params"]["G1"]["annex2"] = {"applicable": True, "methodologies": []}
    assert _row(_cham(tmp_path, meta=meta), "G1-AUTO-02b")["status"] == "BLOCK"


# ── G1-AUTO-03 / 03b ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_auto03_chuan_bao_cao_lech_thiet_ke_thi_block(tmp_path):
    assert _row(_cham(tmp_path, design=_design(reporting_standard="STROBE")), "G1-AUTO-03")["status"] == "BLOCK"


def test_g1m_auto03_dinh_tinh_phai_du_coreq_va_srqr(tmp_path):
    design, meta = _meta_dinh_tinh()
    design["reporting_standard"] = "COREQ"
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-AUTO-03")["status"] == "BLOCK"


def test_g1m_auto03b_chuan_de_cuong_lech_thiet_ke_thi_block(tmp_path):
    assert _row(_cham(tmp_path, design=_design(protocol_standard="SPIRIT 2013")), "G1-AUTO-03b")["status"] == "BLOCK"


def test_g1m_auto03b_thiet_ke_khong_token_rieng_phai_khop_canon(tmp_path):
    design, meta = _meta_dinh_tinh()
    design["protocol_standard"] = "SPIRIT 2025"
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-AUTO-03b")["status"] == "BLOCK"


# ── G1-AUTO-04 / 04b ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_auto04_thiet_ke_mo_ho_thi_review(tmp_path):
    r = _cham(tmp_path, design=_design(ambiguous=True))
    assert _row(r, "G1-AUTO-04")["status"] == "REVIEW"
    assert _row(r, "G1-AUTO-04b")["status"] == "REVIEW"


def test_g1m_auto04b_dinh_luong_can_du_7_nhom_sai_lech(tmp_path):
    design = _design()
    design["bias_controls"] = design["bias_controls"][:6]
    assert _row(_cham(tmp_path, design=design), "G1-AUTO-04b")["status"] == "BLOCK"


def test_g1m_auto04b_dinh_tinh_5_mien_la_du(tmp_path):
    design, meta = _meta_dinh_tinh()
    r = _cham(tmp_path, meta=meta, design=design)
    assert _row(r, "G1-AUTO-04b")["status"] == "PASS" and r["status"] == G1Q.STATUS_CONFIRMED


def test_g1m_auto04b_thieu_phuong_an_thay_the_thi_block(tmp_path):
    assert _row(_cham(tmp_path, design=_design(alternative_2="")), "G1-AUTO-04b")["status"] == "BLOCK"


def test_g1m_auto04b_mo_ho_ma_chua_co_ly_do_nhap_thi_block(tmp_path):
    r = _cham(tmp_path, design=_design(ambiguous=True, rationale=""))
    assert _row(r, "G1-AUTO-04b")["status"] == "BLOCK"


def test_g1m_auto04b_thieu_ly_do_chon_thi_block(tmp_path):
    r = _cham(tmp_path, design=_design(rationale="[CẦN BỔ SUNG lý do chọn]"))
    assert _row(r, "G1-AUTO-04b")["status"] == "BLOCK"


# ── G1-AUTO-04c khuôn phân tích ↔ thiết kế ─────────────────────────────────────────────────────────────────────────
def _cham_a2(tmp_path, a2: str, design: dict | None = None, meta: dict | None = None) -> dict:
    case = list(_cham_case(tmp_path, design=design, meta=meta))
    case[4] = {**case[4], "A2": a2}
    return _evaluate(tuple(case))


def _design_bc() -> dict:
    return _design(primary="Bệnh–chứng", internal_code="case_control", reporting_standard="STROBE",
                   protocol_standard="Protocol định trước")


def _meta_bc(kieu: str) -> dict:
    meta = _confirmed_meta()
    meta["design_code"] = "case_control"
    meta["gate_params"]["G1"].update({"design": "case_control", "matching_type": kieu})
    return meta


def test_g1m_auto04c_khuon_sai_thiet_ke_thi_block(tmp_path):
    r = _cham_a2(tmp_path, _a2_text() + "\nPhân tích chính: Cox regression\n", design=_design_bc(),
                 meta=_meta_bc("none"))
    assert _row(r, "G1-AUTO-04c")["status"] == "BLOCK"


def test_g1m_auto04c_khop_khuon_khong_phan_biet_hoa_thuong(tmp_path):
    r = _cham_a2(tmp_path, _a2_text() + "\nphân tích chính: cox regression\n", design=_design_bc(),
                 meta=_meta_bc("none"))
    assert _row(r, "G1-AUTO-04c")["status"] == "BLOCK"


def test_g1m_auto04c_ghep_ca_the_ma_logistic_khong_dieu_kien_thi_block(tmp_path):
    r = _cham_a2(tmp_path, _a2_text() + "\nMô hình: logistic không điều kiện\n", design=_design_bc(),
                 meta=_meta_bc("individual"))
    assert _row(r, "G1-AUTO-04c")["status"] == "BLOCK"


def test_g1m_ghep_chieu_tan_suat_cam_logistic_co_dieu_kien():
    tt, _bc, _hd = G1Q._kiem_kieu_ghep("case_control", {"matching_type": "frequency"},
                                       "Mô hình: logistic có điều kiện theo bộ ghép")
    assert tt == "BLOCK"
    tt2, _bc2, _hd2 = G1Q._kiem_kieu_ghep("case_control", {"matching_type": "individual"},
                                          "Mô hình: logistic có điều kiện theo bộ ghép")
    assert tt2 == "PASS"


def test_g1m_ghep_chua_chot_thi_block():
    tt, bc, _hd = G1Q._kiem_kieu_ghep("case_control", {"control_source": "Nhóm chứng được ghép với ca"}, "")
    assert tt == "BLOCK" and "chưa chốt kiểu ghép" in bc


def test_g1m_ghep_cau_phu_dinh_khong_bi_coi_la_dung():
    tt, _bc, _hd = G1Q._kiem_kieu_ghep(
        "case_control", {"matching_type": "frequency"},
        "Không dùng logistic có điều kiện; dùng logistic không điều kiện hiệu chỉnh tuổi")
    assert tt == "PASS"


# ── G1-AUTO-05 bộ artifact ─────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_auto05_thieu_artifact_thi_block(tmp_path):
    design, g0, meta, paths, texts, ids = _cham_case(tmp_path)
    paths = {k: v for k, v in paths.items() if k != "A13"}
    r = _evaluate((design, g0, meta, paths, texts, ids))
    assert _row(r, "G1-AUTO-05")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def test_g1m_auto05_a2_thieu_muc_bat_buoc_thi_block(tmp_path):
    r = _cham_a2(tmp_path, _a2_text().replace("### Cỡ mẫu\n", ""))
    row = _row(r, "G1-AUTO-05")
    assert row["status"] == "BLOCK" and "Cỡ mẫu" in row["evidence"]


def test_g1m_auto05_artifact_cuoi_thieu_disclaimer_thi_block(tmp_path):
    design, g0, meta, paths, texts, ids = _cham_case(tmp_path)
    a13b = texts["A13b"]
    import re as _re  # noqa: PLC0415
    texts = {**texts, "A13b": _re.sub(r"(?i)cần bác sĩ kiểm chứng", "", a13b)}
    row = _row(_evaluate((design, g0, meta, paths, texts, ids)), "G1-AUTO-05")
    assert row["status"] == "BLOCK" and "A13b: thiếu disclaimer" in row["evidence"]


# ── G1-AUTO-07 ô trống PHẦN 0 ──────────────────────────────────────────────────────────────────────────────────────
_PHAN0 = "## PHẦN 0 — ĐỀ CƯƠNG LÕI\n{dong}\n---\n- Sau vùng: [CẦN BỔ SUNG]\n"


def test_g1m_auto07_con_o_trong_thuoc_g1_thi_review(tmp_path):
    a2 = _a2_text() + _PHAN0.format(dong="- Bối cảnh khoa học: [CẦN BỔ SUNG]")
    assert _row(_cham_a2(tmp_path, a2), "G1-AUTO-07")["status"] == "REVIEW"


def test_g1m_auto07_dong_vua_hoan_vua_trong_phan_g1_van_bi_dem():
    a2 = _PHAN0.format(dong="- Kết cục: [CẦN BỔ SUNG] — ngưỡng [CẦN G4 SAP chốt]")
    assert len(G1Q.o_trong_pham_vi_g1(a2)) == 1


def test_g1m_auto07_dong_chi_hoan_cong_sau_bo_qua():
    assert G1Q.o_trong_pham_vi_g1(_PHAN0.format(dong="- Cỡ mẫu: [CẦN G3 tính]")) == []


def test_g1m_auto07_can_g1_khong_phai_hoan_cong_sau():
    assert len(G1Q.o_trong_pham_vi_g1(_PHAN0.format(dong="- Thiết kế: [CẦN G1 chốt]"))) == 1


def test_g1m_auto07_chi_dem_trong_phan_0():
    assert G1Q.o_trong_pham_vi_g1(_PHAN0.format(dong="- Bối cảnh: đã điền")) == []


def test_g1m_auto07_cho_nguoi_chi_khi_moi_dong_cua_pi(tmp_path):
    a2 = _a2_text() + _PHAN0.format(dong="- Thời gian nghiên cứu: [CẦN BỔ SUNG]\n- Bối cảnh khoa học: [CẦN BỔ SUNG]")
    row = _row(_cham_a2(tmp_path, a2), "G1-AUTO-07")
    assert row["status"] == "REVIEW" and not row["evidence"].startswith("CHỜ NGƯỜI")
    a2_pi = _a2_text() + _PHAN0.format(dong="- Thời gian nghiên cứu: [CẦN BỔ SUNG]")
    assert _row(_cham_a2(tmp_path, a2_pi), "G1-AUTO-07")["evidence"].startswith("CHỜ NGƯỜI")


# ── G1-AUTO-06 truy nguyên ─────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_auto06_dinh_danh_phai_co_trong_ledger(tmp_path):
    design, g0, meta, paths, texts, _ids = _cham_case(tmp_path)
    r = _evaluate((design, g0, meta, paths, texts, {"pmids": ["99999999"], "dois": []}))
    assert _row(r, "G1-AUTO-06")["status"] == "REVIEW"


def test_g1m_auto06_doi_khop_khong_phan_biet_hoa_thuong(tmp_path):
    design, g0, meta, paths, texts, _ids = _cham_case(tmp_path)
    texts = {**texts, "A2b": texts["A2b"] + "\n10.1000/abc.def\n"}
    r = _evaluate((design, g0, meta, paths, texts, {"pmids": [], "dois": ["10.1000/ABC.DEF"]}))
    assert _row(r, "G1-AUTO-06")["status"] == "PASS"


# ── G1-AUTO-08 sổ rủi ro ───────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_auto08_chua_khai_so_rui_ro_thi_review(tmp_path):
    meta = _confirmed_meta()
    del meta["gate_params"]["G1"]["risk_register"]
    row = _row(_cham(tmp_path, meta=meta), "G1-AUTO-08")
    assert row["status"] == "REVIEW" and "chưa khai" in row["evidence"]


# ── G1-HUMAN-01 thiết kế ────────────────────────────────────────────────────────────────────────────────────────────
def _h(tmp_path, cid: str, sua, design: dict | None = None, meta: dict | None = None) -> dict:
    meta = _confirmed_meta() if meta is None else meta
    sua(meta["gate_params"]["G1"])
    return _row(_cham(tmp_path, meta=meta, design=design), cid)


def test_g1m_h01_chua_xac_nhan_thiet_ke_thi_review(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-01", lambda g: g.update(design_confirmed=False))["status"] == "REVIEW"


def test_g1m_h01_design_confirmed_chuoi_true_khong_tinh(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-01", lambda g: g.update(design_confirmed="true"))["status"] == "REVIEW"


def test_g1m_h01_pin_lech_thiet_ke_dang_dung_thi_review(tmp_path):
    meta = _confirmed_meta()
    meta["design_code"] = "cohort"
    assert _h(tmp_path, "G1-HUMAN-01", lambda g: g.update(design="cohort"), meta=meta)["status"] == "REVIEW"


def test_g1m_h01_pin_bi_danh_duoc_chuan_hoa(tmp_path):
    meta = _confirmed_meta()
    meta["design_code"] = "RCT"
    assert _h(tmp_path, "G1-HUMAN-01", lambda g: g.update(design="RCT"), meta=meta)["status"] == "PASS"


def test_g1m_h01_ly_do_thiet_ke_con_o_trong_thi_review(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-01", lambda g: g.update(design_rationale="[CẦN BỔ SUNG]"))
    assert row["status"] == "REVIEW"


# ── G1-HUMAN-02 mục tiêu & kết cục ─────────────────────────────────────────────────────────────────────────────────
def test_g1m_h02_muc_tieu_rong_thi_review(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-02", lambda g: g.update(objectives=[]))["status"] == "REVIEW"


def test_g1m_h02_ket_cuc_thieu_thanh_phan_thi_review(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-02", lambda g: g["primary_outcome"].pop("timepoint"))["status"] == "REVIEW"


def test_g1m_h02_ket_cuc_con_o_trong_o_khoa_phu_thi_review(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-02", lambda g: g["primary_outcome"].update(ghi_chu="___"))
    assert row["status"] == "REVIEW" and "primary_outcome còn ô trống" in row["evidence"]


def test_g1m_h02_tong_quan_bat_buoc_cau_hoi(tmp_path):
    design, meta = _meta_tong_quan()
    del meta["gate_params"]["G1"]["research_question"]
    meta["gate_params"].get("G0", {}).pop("research_question", None)
    row = _row(_cham(tmp_path, meta=meta, design=design), "G1-HUMAN-02")
    assert row["status"] == "REVIEW"


def test_g1m_h02_truong_tuy_chon_con_o_trong_thi_review(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-02", lambda g: g.update(secondary_outcomes=["Điểm Z tại tuần 12", "___"]))
    assert row["status"] == "REVIEW" and "secondary_outcomes" in row["evidence"]


def test_g1m_h02_cau_hoi_tuy_chon_cua_rct_con_o_trong_thi_review(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-02",
             lambda g: g.update(research_question="Ở người lớn, X có giảm Y không? [TODO]"))
    assert row["status"] == "REVIEW" and "research_question" in row["evidence"]


def test_g1m_h02_dinh_tinh_bat_buoc_hien_tuong_trung_tam(tmp_path):
    design, meta = _meta_dinh_tinh()
    del meta["gate_params"]["G1"]["central_phenomenon"]
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-HUMAN-02")["status"] == "REVIEW"


# ── G1-HUMAN-03 khung chọn ─────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_h03_tieu_chi_con_phan_tu_trong_thi_review(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-03", lambda g: g.update(inclusion_criteria=["Tuổi từ 18 trở lên", "___"]))
    assert row["status"] == "REVIEW"


def test_g1m_filled_chuoi_co_chu_nhung_con_nhan_nhap_la_chua_dien(tmp_path):
    """`_filled` = có chữ thật VÀ không còn nhãn nháp BỔ SUNG của G1 (`_FIELD_EXTRA_MARKERS`: «[CHỜ …]», «XXX»,
    mặt nạ ngày…) — `_present` (hợp đồng chung) một mình vẫn nhận các chuỗi này là đã điền."""
    for gia_tri in ("Phòng khám ngoại trú [CHỜ G4]", "Phòng khám XXX", "Từ [DD/MM/YYYY]"):
        row = _h(tmp_path, "G1-HUMAN-03", lambda g, v=gia_tri: g.update(setting=v))
        assert row["status"] == "REVIEW" and "setting=còn ô trống/nhãn nháp" in row["evidence"], gia_tri


def test_g1m_h03_bat_buoc_chien_luoc_tuyen(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-03", lambda g: g.pop("recruitment_strategy"))["status"] == "REVIEW"


def test_g1m_h03_bat_buoc_tieu_chi_loai_tru(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-03", lambda g: g.update(exclusion_criteria=[]))["status"] == "REVIEW"


def test_g1m_h03_tong_quan_bat_buoc_nguon_tim(tmp_path):
    design, meta = _meta_tong_quan()
    del meta["gate_params"]["G1"]["information_sources"]
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-HUMAN-03")["status"] == "REVIEW"


def test_g1m_h03_tong_quan_bat_buoc_ngay_tim_cuoi(tmp_path):
    design, meta = _meta_tong_quan()
    del meta["gate_params"]["G1"]["search_last_date"]
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-HUMAN-03")["status"] == "REVIEW"


# ── G1-HUMAN-04 / 05 / 06 / 07 ─────────────────────────────────────────────────────────────────────────────────────
def test_g1m_h04_bat_buoc_lich_theo_doi(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-04", lambda g: g.pop("follow_up_schedule"))["status"] == "REVIEW"


def test_g1m_h04_dinh_tinh_bat_buoc_tieu_chi_bao_hoa(tmp_path):
    design, meta = _meta_dinh_tinh()
    del meta["gate_params"]["G1"]["saturation_criterion"]
    assert _row(_cham(tmp_path, meta=meta, design=design), "G1-HUMAN-04")["status"] == "REVIEW"


def test_g1m_h05_rct_thieu_estimand_thi_review(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-05", lambda g: g.pop("estimand"))["status"] == "REVIEW"


def test_g1m_h05_estimand_thieu_chien_luoc_su_kien_xen_giua(tmp_path):
    row = _h(tmp_path, "G1-HUMAN-05", lambda g: g["estimand"].pop("intercurrent_events_strategy"))
    assert row["status"] == "REVIEW"


def test_g1m_h06_can_co_xac_nhan_bang_sai_lech(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-06", lambda g: g.update(bias_controls_confirmed=False))["status"] == "REVIEW"


def test_g1m_h06_feasibility_chuoi_true_khong_tinh(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-06", lambda g: g.update(feasibility_confirmed="true"))["status"] == "REVIEW"


def test_g1m_h07_khong_co_dinh_danh_thi_chua_doc_lai_duoc(tmp_path):
    r = _evaluate(_cham_case(tmp_path), evidence_identifiers={"pmids": [], "dois": []})
    assert _row(r, "G1-HUMAN-07")["status"] == "REVIEW"


# ── G1-HUMAN-08 vai trò + thời điểm + dấu vân tay ───────────────────────────────────────────────────────────────────
def test_g1m_h08_vai_ngoai_danh_sach_thi_review(tmp_path):
    for vai in ("agent", "statistician", ""):
        row = _h(tmp_path, "G1-HUMAN-08", lambda g, v=vai: g.update(reviewed_by_role=v))
        assert row["status"] == "REVIEW", vai


def test_g1m_h08_vai_duoc_chuan_hoa(tmp_path):
    assert _h(tmp_path, "G1-HUMAN-08", lambda g: g.update(reviewed_by_role="  PI "))["status"] == "PASS"


def test_g1m_h08_thoi_diem_phai_iso_khong_tuong_lai(tmp_path):
    for t in ("2099-01-01T00:00:00+07:00", "hôm qua"):
        assert _h(tmp_path, "G1-HUMAN-08", lambda g, v=t: g.update(reviewed_at=v))["status"] == "REVIEW", t


def test_g1m_h08_dau_van_tay_sai_thi_review(tmp_path):
    meta = _confirmed_meta()
    design = _design()
    _chot_g1(meta, design)
    meta["gate_params"]["G1"]["dau_van_tay_chot"] = "0000000000000000"
    r = _evaluate(_build_case(tmp_path, meta=meta, design_value=design))
    assert _row(r, "G1-HUMAN-08")["status"] == "REVIEW" and r["status"] == G1Q.STATUS_DRAFT_READY


# ── dấu vân tay ────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_dau_van_tay_gom_thiet_ke_dang_dung():
    meta = _confirmed_meta()
    assert G1Q.dau_van_tay_g1(meta, _design()) != G1Q.dau_van_tay_g1(meta, _design(internal_code="cohort"))


def test_g1m_dau_van_tay_khong_bam_chinh_o_xac_nhan():
    meta = _confirmed_meta()
    truoc = G1Q.dau_van_tay_g1(meta, _design())
    meta["gate_params"]["G1"]["dau_van_tay_chot"] = truoc
    assert G1Q.dau_van_tay_g1(meta, _design()) == truoc


# ── kết luận ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g1m_kl_auto_review_khong_len_confirmed(tmp_path):
    a2 = _a2_text() + _PHAN0.format(dong="- Bối cảnh khoa học: [CẦN BỔ SUNG]")
    r = _cham_a2(tmp_path, a2)
    assert r["human_confirmation_complete"] is True and r["automated_checks_passed"] is True
    assert r["status"] == G1Q.STATUS_DRAFT_READY


def test_g1m_kl_chi_human08_chua_dat_van_la_nhap(tmp_path):
    r = _evaluate(_build_case(tmp_path, meta=_confirmed_meta(), design_value=_design()))  # không chốt dấu
    assert [x["id"] for x in r["human_criteria"] if x["status"] != "PASS"] == ["G1-HUMAN-08"]
    assert r["status"] == G1Q.STATUS_DRAFT_READY


def test_g1m_kl_auto_block_thi_blocked(tmp_path):
    r = _cham(tmp_path, design=_design(reporting_standard="STROBE"))
    assert r["status"] == G1Q.STATUS_BLOCKED and r["automated_checks_passed"] is False


# ── evaluate_study (chấm lại từ tệp lưu) ───────────────────────────────────────────────────────────────────────────
def _thu_muc_de_tai(tmp_path: Path, *, guard_passed=True, co_cp=True) -> tuple[str, Path]:
    design, g0, meta, paths, texts, _ids = _cham_case(tmp_path)
    study = "TEST-G1"
    (tmp_path / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8",
                                            newline="\n")
    (tmp_path / "G0_checkpoint.json").write_text(json.dumps(g0, ensure_ascii=False), encoding="utf-8",
                                               newline="\n")
    if co_cp:
        cp = {"design": design, "guardrail": {"passed": guard_passed, "errors": []},
              "effect_size_samples": [{"pmid": "12345678", "doi": "10.1000/example", "type": "RR", "value": "0.80"}]}
        (tmp_path / "G1_checkpoint.json").write_text(json.dumps(cp, ensure_ascii=False), encoding="utf-8",
                                                       newline="\n")
    return study, tmp_path


def test_g1m_es_cham_lai_dung_g0_cham_song(tmp_path, monkeypatch):
    study, od = _thu_muc_de_tai(tmp_path)
    monkeypatch.setattr(G1Q.CS, "trang_thai_song",
                        lambda gate, s, o: _song("DRAFT", "DRAFT_READY_NEEDS_HUMAN_REVIEW"))
    r = G1Q.evaluate_study(study, od, write=False)
    assert _row(r, "G1-AUTO-01")["status"] == "REVIEW"


def test_g1m_es_doc_dung_guardrail_da_luu(tmp_path, monkeypatch):
    study, od = _thu_muc_de_tai(tmp_path, guard_passed=False)
    monkeypatch.setattr(G1Q.CS, "trang_thai_song", lambda gate, s, o: _song("PASS", "PASS_G0_CONFIRMED"))
    r = G1Q.evaluate_study(study, od, write=False)
    assert _row(r, "G1-AUTO-00")["status"] == "BLOCK" and r["status"] == G1Q.STATUS_BLOCKED


def test_g1m_es_chua_co_checkpoint_bao_ro(tmp_path, monkeypatch):
    study, od = _thu_muc_de_tai(tmp_path, co_cp=False)
    monkeypatch.setattr(G1Q.CS, "trang_thai_song", lambda gate, s, o: _song("PASS", "PASS_G0_CONFIRMED"))
    r = G1Q.evaluate_study(study, od, write=False)
    assert r["status"] == G1Q.STATUS_BLOCKED
    assert r["pending_actions"][0].startswith("Chưa có G1_checkpoint.json")


# ── guardrail run_g1_auto R2–R7 ────────────────────────────────────────────────────────────────────────────────────
_SACH = ("G4_STATUS=LOCKED | G4_SAP_VERSION=1.0 | G4_LOCK_DATE=[date]\n"
         "Cỡ mẫu dự kiến: [CẦN G3 tính]\n> Cần bác sĩ kiểm chứng.\n")


def _gr(them: str = "", goc: str = _SACH) -> dict:
    """Phần thử đặt cách văn bản nền > 80 ký tự để cửa sổ ±80 của R4/R5 không «mượn» nhãn [CẦN của văn bản nền."""
    return R1.guardrail_check_g1(goc + "\n" + "z" * 200 + them, [])


def _loi(kq: dict, ma: str) -> bool:
    return any(e.startswith(ma) for e in kq["errors"])


def test_g1m_r_van_ban_sach_thi_dat():
    kq = _gr()
    assert kq["passed"] is True and kq["errors"] == []


def test_g1m_r2_pii_bi_bat():
    for chu in ("Họ tên: Nguyễn Văn A", "CCCD 012345678901", "Số hồ sơ: 2026-12345"):
        kq = _gr("\n" + chu)
        assert _loi(kq, "R2") and kq["passed"] is False, chu


def test_g1m_r2_dang_nfd_khong_lot():
    assert _loi(_gr("\n" + unicodedata.normalize("NFD", "Ngày sinh: 01/01/1970")), "R2")


def test_g1m_r3_ngay_khoa_g4_da_dien_thi_loi():
    assert _loi(_gr(goc=_SACH.replace("G4_LOCK_DATE=[date]", "G4_LOCK_DATE=2026-12-01")), "R3")


def test_g1m_r3_g4_locked_thi_loi():
    assert _loi(_gr("\nG4=LOCKED\n"), "R3")


def test_g1m_r4_hieu_so_khong_nguon_thi_loi():
    assert _loi(_gr("\nOR = 2.5 trong nhóm can thiệp\n"), "R4")


def test_g1m_r4_chu_doi_tron_khong_phai_nguon():
    assert _loi(_gr("\nOR = 2.5 (doi)\n"), "R4")


def test_g1m_r4_doi_dung_dang_la_nguon():
    assert not _loi(_gr("\nOR = 2.5 (doi:10.51298/vmj.v540i1.10302)\n"), "R4")


def test_g1m_r4_nguon_phai_o_gan_hieu_so():
    assert _loi(_gr("\nOR = 2.5 " + "x" * 300 + " PMID 12345678\n"), "R4")


def test_g1m_r5_co_mau_cu_the_khong_nhan_thi_loi():
    assert _loi(_gr("\nCỡ mẫu = 200\n"), "R5")


def test_g1m_r5_bat_ca_dau_hai_cham():
    assert _loi(_gr("\nCỡ mẫu dự kiến: 250 bệnh nhân\n"), "R5")


def test_g1m_r7_thieu_disclaimer_thi_loi():
    kq = _gr(goc=_SACH.replace("> Cần bác sĩ kiểm chứng.\n", ""))
    assert _loi(kq, "R7") and kq["passed"] is False


# ── hai chỗ nối của run_g1_auto.main (kiểm cây cú pháp của DÒNG THI HÀNH, không khớp chuỗi trong bình luận) ─────────
def _main_ast() -> ast.FunctionDef:
    cay = ast.parse((ROOT / "tools" / "run_g1_auto.py").read_text(encoding="utf-8"))
    return next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "main")


def test_g1m_main_truyen_g0_cham_song_vao_bo_cham():
    goi = [n for n in ast.walk(_main_ast()) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
           and n.func.attr == "evaluate_g1_quality"]
    assert len(goi) == 1
    kw = {k.arg: k.value for k in goi[0].keywords}
    gt = kw.get("g0_song")
    assert isinstance(gt, ast.Call) and isinstance(gt.func, ast.Attribute) and gt.func.attr == "trang_thai_song"
    assert isinstance(gt.args[0], ast.Constant) and gt.args[0].value == "G0"


def test_g1m_main_thoat_loi_khi_g1_blocked():
    def _co_blocked(n: ast.AST) -> bool:
        return any(isinstance(x, ast.Attribute) and x.attr == "STATUS_BLOCKED" for x in ast.walk(n))

    ifs = [n for n in ast.walk(_main_ast()) if isinstance(n, ast.If) and any(
        isinstance(s, ast.Raise) and "EXIT_GUARDRAIL_FAIL" in ast.dump(s) for s in n.body)]
    assert any(_co_blocked(n.test) for n in ifs)


def test_khong_doi_doi_tuong_dau_vao():
    meta = _confirmed_meta()
    ban = copy.deepcopy(meta)
    G1Q.dau_van_tay_g1(meta, _design())
    assert meta == ban
