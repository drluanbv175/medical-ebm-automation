"""Khoá hệ cổng G0 (08/12/2026, M1) — test bắt các đột biến G0 từng SỐNG SÓT.

Bác sĩ (08/12/2026): «Phải khóa về hoàn thiện hệ thống cho tôi». Chạy thử 48 đột biến trên từng dòng quyết định của
`tools/g0_quality_gate.py` + guardrail `tools/run_g0_auto.py`: 31 bị bắt, 17 sống sót — nghĩa là bộ test hiện có KHÔNG
phát hiện nếu dòng đó bị gỡ. Mỗi test dưới đây nhắm ĐÚNG MỘT dòng quyết định (tên test ghi mã đột biến trong sổ
`config/dot_bien_dinh_ky.json`). Không nới chốt nào: chỉ thêm phép thử.

Một ứng viên bị loại khỏi sổ vì là đột biến TƯƠNG ĐƯƠNG, không phải vì thiếu test: G0M-H07-THOI-GIAN (gỡ
`_valid_iso_time(reviewed_at)` khỏi HUMAN-07) — `cong_song.xac_nhan_gan_noi_dung` cùng dòng đã đòi `reviewed_at` là
ISO-8601 không ở tương lai, nên không có đầu vào nào làm hai bản khác kết quả.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import g0_quality_gate as G0Q  # noqa: E402
import run_g0_auto as R0  # noqa: E402
from test_g0_hoan_thien_20261004 import _cham, _chot_lai, _row  # noqa: E402
from test_g0_quality_gate_20260728 import _artifact_text, _checkpoint, _confirmed_g0_meta  # noqa: E402


def _cham_g0(g0: dict, **kw) -> dict:
    """Chấm với gate_params.G0 đã được «chốt lại» đúng nội dung (dấu vân tay khớp) để chỉ tiêu chí đang thử đổi."""
    return _cham(_chot_lai(g0, kw.get("cp")), **kw)


def _cp_pubmed(**over) -> dict:
    cp = _checkpoint()
    cp["pubmed_results"] = {**cp["pubmed_results"], **over}
    return cp


# ── Tầng AUTO ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g0m_auto00_guardrail_ban_thi_block():
    cp = _checkpoint(guardrail={"passed": False, "n_errors": 1, "errors": ["R2 🔴 PII"]})
    r = _cham(cp=cp)
    assert _row(r, "G0-AUTO-00")["status"] == "BLOCK"
    assert r["status"] == G0Q.STATUS_BLOCKED


def test_g0m_auto00_tham_so_guardrail_passed_false_thang_checkpoint():
    meta = {"gate_params": {"G0": _confirmed_g0_meta()}}
    cp = _checkpoint()
    r = G0Q.evaluate_g0_quality(checkpoint=cp, meta=meta, artifact_text=_artifact_text(), guardrail_passed=False,
                                registry_check=cp["registry_check"])
    assert _row(r, "G0-AUTO-00")["status"] == "BLOCK" and r["status"] == G0Q.STATUS_BLOCKED


def test_g0m_auto01_chu_de_rong_hoac_placeholder_thi_block():
    for chu_de in ("", "   ", "[CẦN BÁC SĨ ẤN ĐỊNH]"):
        r = _cham(cp=_checkpoint(topic=chu_de))
        assert _row(r, "G0-AUTO-01")["status"] == "BLOCK", chu_de
        assert r["status"] == G0Q.STATUS_BLOCKED, chu_de


def test_g0m_auto03_so_hit_khong_ro_la_so_that_thi_review():
    """counts_are_real vắng/None ⇒ KHÔNG coi là số thật (chỉ True mới PASS)."""
    for gia_tri in (None, False, "true"):
        r = _cham(cp=_cp_pubmed(counts_are_real=gia_tri))
        assert _row(r, "G0-AUTO-03")["status"] == "REVIEW", gia_tri
        assert r["status"] == G0Q.STATUS_DRAFT_READY, gia_tri


def test_g0m_auto05_a1_rong_thi_block_va_noi_dung_ly_do():
    meta = {"gate_params": {"G0": _confirmed_g0_meta()}}
    cp = _checkpoint()
    for van_ban in ("", "  \n\t"):
        r = G0Q.evaluate_g0_quality(checkpoint=cp, meta=meta, artifact_text=van_ban,
                                    registry_check=cp["registry_check"])
        a5 = _row(r, "G0-AUTO-05")
        assert a5["status"] == "BLOCK" and a5["evidence"] == "Không đọc được artifact A1", a5


def test_g0m_auto05_a1_thieu_mot_muc_thi_block_va_neu_ten_muc():
    goc = _artifact_text()
    muc = G0Q.REQUIRED_A1_SECTIONS[-1]
    cat = re.sub(re.escape(muc), "", goc, flags=re.IGNORECASE)
    assert cat != goc, "fixture A1 phải chứa mục bắt buộc"
    meta = {"gate_params": {"G0": _confirmed_g0_meta()}}
    cp = _checkpoint()
    r = G0Q.evaluate_g0_quality(checkpoint=cp, meta=meta, artifact_text=cat, registry_check=cp["registry_check"])
    a5 = _row(r, "G0-AUTO-05")
    assert a5["status"] == "BLOCK" and muc in a5["evidence"], a5
    assert r["status"] == G0Q.STATUS_BLOCKED


def test_g0m_auto06_chua_tra_duoc_clinicaltrials_thi_review():
    r = _cham(registry={"checked": False, "error": "timeout"})
    a6 = _row(r, "G0-AUTO-06")
    assert a6["status"] == "REVIEW" and "chưa tra được (timeout)" in a6["evidence"], a6


def test_g0m_auto07_ngay_sinh_xuong_dong_chi_bo_ho_so_bat_duoc():
    """«Ngày⏎sinh: dd/mm/yyyy» (dán từ biểu mẫu bị ngắt dòng): nhãn «ngày sinh» của chế độ chat không khớp (chỉ một
    khoảng trắng), mẫu «ngày tháng cụ thể» bị bỏ ở G0 (thời gian nghiên cứu hợp lệ) — chỉ dòng chế độ hồ sơ bắt."""
    g0 = _confirmed_g0_meta()
    gia_tri = "Bệnh nhân nam, Ngày\nsinh: 03/11/1958"
    g0["population"] = gia_tri
    r = _cham_g0(g0)
    a7 = _row(r, "G0-AUTO-07")
    assert a7["status"] == "BLOCK" and "population (ngày sinh cụ thể)" in a7["evidence"], a7
    assert "1958" not in a7["evidence"] and r["status"] == G0Q.STATUS_BLOCKED


# ── Tầng HUMAN ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g0m_h01_pico_dang_dict_con_o_trong_khong_tinh_la_da_dien():
    g0 = _confirmed_g0_meta()
    g0["population"] = {"tuoi": "≥ 18 tuổi", "benh": "[CẦN BÁC SĨ ẤN ĐỊNH]"}
    h1 = _row(_cham_g0(g0), "G0-HUMAN-01")
    assert h1["status"] == "REVIEW" and "còn ô trống/nhãn nháp: population" in h1["evidence"], h1


def test_g0m_h02_ket_cuc_chinh_thieu_thoi_diem_do_thi_review():
    g0 = _confirmed_g0_meta()
    g0.pop("primary_outcome_timepoint")
    h2 = _row(_cham_g0(g0), "G0-HUMAN-02")
    assert h2["status"] == "REVIEW" and "thời điểm đo=thiếu" in h2["evidence"], h2


def test_g0m_h03_gia_thuyet_thieu_chieu_ky_vong_thi_review():
    g0 = _confirmed_g0_meta()
    g0.pop("expected_direction")
    h3 = _row(_cham_g0(g0), "G0-HUMAN-03")
    assert h3["status"] == "REVIEW" and "chiều=thiếu" in h3["evidence"], h3


def test_g0m_h03_cau_hoi_hieu_ung_khai_mo_ta_khong_ly_do_thi_review():
    g0 = _confirmed_g0_meta()
    g0["test_type"] = "descriptive"
    g0.pop("descriptive_justification", None)
    h3 = _row(_cham_g0(g0), "G0-HUMAN-03")
    assert h3["status"] == "REVIEW" and "lý do=thiếu" in h3["evidence"], h3
    g0["descriptive_justification"] = "Chưa có số liệu nền tại đơn vị để đặt giả thuyết hiệu ứng"
    assert _row(_cham_g0(g0), "G0-HUMAN-03")["status"] == "PASS"


def test_g0m_h05_finer_vang_mot_tieu_chi_thi_review():
    g0 = _confirmed_g0_meta()
    g0.pop("finer_ethical")
    h5 = _row(_cham_g0(g0), "G0-HUMAN-05")
    assert h5["status"] == "REVIEW" and "thiếu: ethical" in h5["evidence"], h5


def test_g0m_h06_chua_xac_nhan_doc_lai_bang_chung_thi_review():
    for gia_tri in (False, None, "true"):
        g0 = _confirmed_g0_meta()
        g0["evidence_reviewed_confirmed"] = gia_tri
        h6 = _row(_cham_g0(g0), "G0-HUMAN-06")
        assert h6["status"] == "REVIEW", (gia_tri, h6)


def test_g0m_h07_vai_nguoi_chot_ngoai_danh_sach_thi_review():
    for vai in ("điều dưỡng", "sinh viên", ""):
        g0 = _confirmed_g0_meta()
        g0["reviewed_by_role"] = vai
        h7 = _row(_cham_g0(g0), "G0-HUMAN-07")
        assert h7["status"] == "REVIEW", (vai, h7)


# ── Kết luận ────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g0m_kl_auto_review_khong_len_confirmed_du_nguoi_da_chot_du():
    r = _cham(registry={"checked": False, "error": "timeout"})
    assert r["human_confirmation_complete"] is True, [c for c in r["human_criteria"] if c["status"] != "PASS"]
    assert r["status"] == G0Q.STATUS_DRAFT_READY


# ── Guardrail run_g0_auto (R1/R1C) — ngoại tuyến ────────────────────────────────────────────────────────────────────
def test_g0m_r1_khong_co_pmid_thi_guardrail_loi_r1():
    kq = R0.guardrail_check_g0(_artifact_text(), {"all_pmids": []})
    assert kq["passed"] is False and any(e.startswith("R1 ") for e in kq["errors"]), kq["errors"]


class _ChuoiRutGia:
    """Thay RetractionChain thật (gọi mạng) bằng kết quả cố định."""

    ket_qua: dict = {}

    def check(self, pmids):
        return {p: copy.deepcopy(self.ket_qua.get(p, {"status": "ok"})) for p in pmids}


def test_g0m_r1c_nen_y_van_co_bai_da_rut_thi_guardrail_loi(monkeypatch):
    import app.sources.retraction_chain as RC

    class _Rut(_ChuoiRutGia):
        ket_qua = {"30000001": {"status": "retracted"}}

    monkeypatch.setattr(RC, "RetractionChain", _Rut)
    kq = R0.guardrail_check_g0(_artifact_text(), {"all_pmids": ["30000001", "30000002"]})
    loi = [e for e in kq["errors"] if e.startswith("R1C")]
    assert kq["passed"] is False and loi and "PMID 30000001" in loi[0] and "30000002" not in loi[0], kq["errors"]


def test_g0m_r1c_khong_tra_duoc_khong_mac_dinh_ok(monkeypatch):
    """Luật bất đối xứng: «không tra được» không phải lỗi R1C nhưng KHÔNG được đếm là ok."""
    import app.sources.retraction_chain as RC

    class _Chua(_ChuoiRutGia):
        ket_qua = {"30000001": {"status": "unknown"}}

    monkeypatch.setattr(RC, "RetractionChain", _Chua)
    kq = R0.guardrail_check_g0(_artifact_text(), {"all_pmids": ["30000001"]})
    assert not any(e.startswith("R1C") for e in kq["errors"]), kq["errors"]
    assert any("0 ok" in w and "1 chưa kiểm được" in w for w in kq["warnings"]), kq["warnings"]


# ── G0-AUTO-08 — truy vấn phủ khái niệm PICO ────────────────────────────────────────────────────────────────────────
def test_g0m_a8_truy_van_clinicaltrials_thieu_khai_niem_thi_review():
    """Truy vấn PubMed đủ khái niệm nhưng truy vấn ClinicalTrials.gov thiếu can thiệp ⇒ REVIEW, nêu đúng nguồn."""
    cp = _checkpoint(registry_check={"checked": True, "n_trials": 46, "n_active": 16,
                                     "query": "heart failure preserved ejection fraction"})
    a8 = _row(_cham_g0(_confirmed_g0_meta(), cp=cp), "G0-AUTO-08")
    assert a8["status"] == "REVIEW" and "vắng trong truy vấn ClinicalTrials.gov" in a8["evidence"], a8
    cp["registry_check"]["query"] += " dapagliflozin"
    assert _row(_cham_g0(_confirmed_g0_meta(), cp=cp), "G0-AUTO-08")["status"] == "PASS"


def test_g0m_a8_token_cua_khai_niem_khac_khong_phu_ho():
    """Token Latin «FIB-4» nằm ở cả I lẫn câu kết cục: không được dùng để phủ hộ O (và ngược lại) khi truy vấn do máy
    dịch — nếu không, truy vấn chỉ có «FIB-4» sẽ được coi là phủ cả kết cục «độ chính xác»."""
    g0 = _confirmed_g0_meta()
    g0["intervention"] = "Chỉ số FIB-4 tính tại phòng khám"
    g0["primary_outcome"] = "Độ chính xác của FIB-4"
    g0.pop("khai_niem_tim_kiem")
    cp = _checkpoint(base_query="heart failure preserved ejection fraction FIB-4")
    a8 = _row(_cham_g0(g0, cp=cp), "G0-AUTO-08")
    assert a8["status"] == "REVIEW" and "không đối chiếu được I, O" in a8["evidence"], a8
