"""Khoá hệ cổng G3 (08/12/2026, M1) — test bắt các đột biến G3 từng SỐNG SÓT.

Bác sĩ (08/12/2026): «Hãy hoàn thiện cổng G3 sau đó khóa lại cho tôi». Chạy thử đột biến trên từng dòng quyết định của
`tools/g3_quality_gate.py` + guardrail R1–R7 của `tools/run_g3_auto.py` (sổ `config/dot_bien_dinh_ky.json`, mã G3M-*):
đột biến nào bộ test hiện có KHÔNG bắt thì dòng đó có thể bị gỡ mà không ai biết. Mỗi test dưới đây nhắm ĐÚNG MỘT dòng
quyết định (tên test ghi mã đột biến). Không nới chốt nào: chỉ thêm phép thử. Dữ liệu đều tổng hợp, không PII, ngoại
tuyến; cả tệp chạy vài giây (bộ test G3 cũ ~40 s/lượt) nên kiểm đột biến định kỳ rẻ.

Đo 08/12/2026: 122 ứng viên — trên bộ test cũ, lượt đo dở 17 ứng viên đầu đã có 8 SỐNG SÓT (cả bốn nhánh «G1 chấm
sống» của G3-AUTO-01, nhánh thiết kế ghim bị từ chối, nhánh thiết kế không có tập effect hợp lệ…); với tệp này
120/122 bị bắt. Hai ứng viên bị loại khỏi sổ vì là đột biến TƯƠNG ĐƯƠNG, không phải vì thiếu test:
G3M-H06-THOI-DIEM (gỡ `_valid_iso_time(reviewed_at)` khỏi G3-HUMAN-06) và G3M-ISO-TUONG-LAI (`_valid_iso_time` luôn
True) — `cong_song.xac_nhan_gan_noi_dung` cùng dòng đã đòi `reviewed_at` là ISO-8601 không ở tương lai, và
`_valid_iso_time` chỉ được gọi ở đúng dòng đó, nên không có đầu vào nào làm hai bản khác kết quả.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cong_song as CS  # noqa: E402
import g3_quality_gate as G3Q  # noqa: E402
import run_g3_auto as R3  # noqa: E402
from test_g3_quality_gate import (  # noqa: E402
    _CLUSTER_OK,
    _NI_FDA,
    _artifact,
    _checkpoint,
    _checkpoint_cum,
    _chot,
    _full_meta,
    _ghi_bien_nhan,
    _ghi_ma_tran_dat,
    _row,
)

STUDY = "TEST-G3"


def _cham(tmp_path: Path, *, checkpoint=None, meta=None, artifact=None, g1_song=None, g0=True, g1=None,
          chot=True, ma_tran=True) -> dict:
    """Chấm G3 như `_evaluate` của test gốc, thêm được kết quả chấm sống G1 (g1_song) và G1_checkpoint tuỳ ý."""
    if ma_tran:
        _ghi_ma_tran_dat(tmp_path)
    _ghi_bien_nhan(tmp_path, STUDY)
    duong = tmp_path / f"G3_A4_SAMPLE_SIZE_{STUDY}.md"
    duong.write_text(_artifact() if artifact is None else artifact, encoding="utf-8", newline="\n")
    checkpoint = _checkpoint() if checkpoint is None else checkpoint
    meta = _full_meta() if meta is None else meta
    return G3Q.evaluate_g3_quality(
        study=STUDY,
        checkpoint=checkpoint,
        artifact_path=duong,
        g0_checkpoint={"gate": "G0"} if g0 else {},
        g1_checkpoint={"gate": "G1"} if g1 is None else g1,
        meta=_chot(meta, checkpoint) if chot else meta,
        g1_song=g1_song,
    )


def _song(muc: str, status: str = "", **kw) -> dict:
    return {"nguon": CS.NGUON_SONG, "muc": muc, "status": status or muc, **kw}


def _trang(r: dict, ma: str) -> str:
    return _row(r, ma)["status"]


# ── G3-AUTO-01 — tiền đề G1 CHẤM SỐNG ───────────────────────────────────────────────────────────────────────────────
def test_g3m_auto01_g1_song_bi_chan_thi_block(tmp_path):
    r = _cham(tmp_path, g1_song=_song("BLOCKED"))
    assert _trang(r, "G3-AUTO-01") == "BLOCK"
    assert r["status"] == G3Q.STATUS_BLOCKED


def test_g3m_auto01_g1_song_dat_nhung_thiet_ke_mo_ho_la_review(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_ambiguous=True), g1_song=_song("PASS", "PASS_G1_CONFIRMED"))
    assert _trang(r, "G3-AUTO-01") == "REVIEW"
    # đối chứng: cùng G1 sống ĐẠT, không mơ hồ ⇒ PASS (đột biến «luôn REVIEW» cũng bị bắt)
    r2 = _cham(tmp_path, g1_song=_song("PASS", "PASS_G1_CONFIRMED"))
    assert _trang(r2, "G3-AUTO-01") == "PASS"


def test_g3m_auto01_g1_khong_do_duoc_khong_phai_dat(tmp_path):
    r = _cham(tmp_path, g1_song=_song(CS.KHONG_DO_DUOC, ly_do="bộ chấm G1 lỗi"))
    assert _trang(r, "G3-AUTO-01") == "REVIEW"
    assert r["status"] != G3Q.STATUS_CONFIRMED


def test_g3m_auto01_thiet_ke_ghim_bi_tu_choi_thi_block(tmp_path):
    """Đường tương thích (không có kết quả G1 chấm sống): G1_checkpoint ghi thiết kế ghim bị từ chối ⇒ BLOCK."""
    g1 = {"gate": "G1", "design": {"pin_bi_tu_choi": "rct"}}
    r = _cham(tmp_path, g1=g1)
    assert _trang(r, "G3-AUTO-01") == "BLOCK"
    assert r["status"] == G3Q.STATUS_BLOCKED


def test_g3m_auto01_duong_tuong_thich_g1_mo_ho_la_review(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_ambiguous=True))
    assert _trang(r, "G3-AUTO-01") == "REVIEW"


def test_g3m_auto01_co_g0_thieu_g1_la_review(tmp_path):
    assert _trang(_cham(tmp_path, g1={}), "G3-AUTO-01") == "REVIEW"


def test_g3m_auto01_khong_g0_lan_g1_thi_block(tmp_path):
    r = _cham(tmp_path, g0=False, g1={})
    assert _trang(r, "G3-AUTO-01") == "BLOCK"
    assert r["status"] == G3Q.STATUS_BLOCKED


def _meta_bot(*khoa, **them) -> dict:
    """study_meta đủ xác nhận, bỏ các khoá `khoa` của gate_params.G3 và thêm/ghi đè `them`."""
    meta = copy.deepcopy(_full_meta(**them))
    for k in khoa:
        meta["gate_params"]["G3"].pop(k, None)
    return meta


# ── Đối chứng: đồ gá gốc là đường PASS trọn vẹn (mọi phép thử dưới đây chỉ đổi ĐÚNG một yếu tố) ─────────────────────
def test_g3m_doi_chung_do_ga_goc_pass_tron_ven(tmp_path):
    r = _cham(tmp_path)
    khong_dat = [(x["id"], x["status"]) for x in r["automatic_criteria"] + r["human_criteria"] if x["status"] != "PASS"]
    assert khong_dat == []
    assert r["status"] == G3Q.STATUS_CONFIRMED


# ── G3-AUTO-00 / 02 ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto00_guardrail_ban_thi_block(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(guardrail="❌ FAIL — R2 PII"))
    assert _trang(r, "G3-AUTO-00") == "BLOCK"
    assert r["status"] == G3Q.STATUS_BLOCKED  # G3M-KL-BLOCK


def test_g3m_auto02_ma_thiet_ke_ngoai_tu_vung_thi_block(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_code="khong_ro"))
    assert _trang(r, "G3-AUTO-02") == "BLOCK"


# ── G3-AUTO-03 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto03_co_n_ma_thieu_effect_type_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(effect_type="")), "G3-AUTO-03") == "REVIEW"


def test_g3m_auto03_cat_ngang_dung_or_lam_p_thi_block(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_code="cross_sectional", effect_type="OR"))
    assert _trang(r, "G3-AUTO-03") == "BLOCK"


def test_g3m_auto03_chan_doan_khong_dung_auc_thi_block(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_code="diagnostic", effect_type="OR"))
    assert _trang(r, "G3-AUTO-03") == "BLOCK"


def test_g3m_auto03_effect_type_ni_chi_hop_le_cho_ni(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(effect_type="p_test", hypothesis_type="superiority"))
    assert _trang(r, "G3-AUTO-03") == "REVIEW"
    r2 = _cham(tmp_path, checkpoint=_checkpoint(effect_type="p_test", hypothesis_type="non_inferiority"))
    assert _trang(r2, "G3-AUTO-03") == "PASS"


def test_g3m_auto03_thiet_ke_khong_co_tap_effect_hop_le_la_review(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(design_code="ecological", effect_type="RR"))
    assert _trang(r, "G3-AUTO-03") == "REVIEW"


def test_g3m_auto03_effect_type_ngoai_tap_hop_le_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(effect_type="AUC")), "G3-AUTO-03") == "REVIEW"


# ── G3-AUTO-04 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto04_khong_co_n_dung_duoc_thi_block(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(n_adjusted=0, n_total=0, n_per_group=0))
    assert _trang(r, "G3-AUTO-04") == "BLOCK"


def test_g3m_auto04_thiet_ke_khong_power_phai_co_n_chot(tmp_path):
    cp = _checkpoint(design_code="qualitative", effect_type="", effect_val=None, n_adjusted=0, n_total=0,
                     n_per_group=0, confirmed_n=None, power=None)
    assert _trang(_cham(tmp_path, checkpoint=cp), "G3-AUTO-04") == "BLOCK"


# ── G3-AUTO-05 / 06 ─────────────────────────────────────────────────────────────────────────────────────────────────
def _cp_mo_ta(**kw) -> dict:
    return _checkpoint(design_code="cross_sectional", effect_type="PREVALENCE", effect_val=0.5, n_per_group=385,
                       n_total=385, n_adjusted=385, dropout=0.0, prevalence=0.5, precision=0.05, **kw)


def test_g3m_auto05_mo_ta_phai_co_nguon_ty_le_p(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_mo_ta())
    assert _trang(r, "G3-AUTO-05") == "REVIEW"
    r2 = _cham(tmp_path, checkpoint=_cp_mo_ta(), meta=_full_meta(prevalence_source="PMID: 38922613"))
    assert _trang(r2, "G3-AUTO-05") == "PASS"


def test_g3m_auto05_effect_size_khong_nguon_la_review(tmp_path):
    """Bắt cả G3M-AUTO05-NGUON (nhánh cuối) lẫn G3M-AUTO05-CAN (thiết kế cần effect size phải đòi nguồn)."""
    r = _cham(tmp_path, meta=_meta_bot("effect_source"))
    assert _trang(r, "G3-AUTO-05") == "REVIEW"


def test_g3m_auto06_effect_size_tho_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(effect_quality="crude")), "G3-AUTO-06") == "REVIEW"


# ── G3-AUTO-07 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto07_thieu_alpha_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(alpha=None)), "G3-AUTO-07") == "REVIEW"


def test_g3m_auto07_alpha_ngoai_quy_uoc_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(alpha=0.10)), "G3-AUTO-07") == "REVIEW"


def test_g3m_auto07_thieu_power_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(power=None)), "G3-AUTO-07") == "REVIEW"


def test_g3m_auto07_power_duoi_quy_uoc_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(power=0.70)), "G3-AUTO-07") == "REVIEW"


def test_g3m_auto07_da_ket_cuc_chinh_thieu_chien_luoc_alpha(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(primary_outcome_count=2)), "G3-AUTO-07") == "REVIEW"


def test_g3m_auto07_giua_ky_thieu_chien_luoc_alpha(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(interim_analysis_planned=True)), "G3-AUTO-07") == "REVIEW"
    r = _cham(tmp_path, meta=_full_meta(interim_analysis_planned=True, multiplicity_strategy="O'Brien-Fleming"))
    assert _trang(r, "G3-AUTO-07") == "PASS"


# ── G3-AUTO-08 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _thieu_nguon(r: dict, chu: str) -> None:
    row = _row(r, "G3-AUTO-08")
    assert row["status"] == "REVIEW" and chu in row["evidence"], row


def test_g3m_auto08_hr_thieu_nguon_p_event(tmp_path):
    _thieu_nguon(_cham(tmp_path, checkpoint=_checkpoint(effect_type="HR", effect_val=0.7)), "p_event")


def test_g3m_auto08_md_thieu_nguon_sd(tmp_path):
    _thieu_nguon(_cham(tmp_path, checkpoint=_checkpoint(effect_type="MD", effect_val=5.0, sd=10.0)), "SD")


def test_g3m_auto08_ty_le_thieu_nguon_p0(tmp_path):
    _thieu_nguon(_cham(tmp_path, meta=_meta_bot("p0_source")), "p0")


def test_g3m_auto08_cat_ngang_thieu_nguon_p(tmp_path):
    _thieu_nguon(_cham(tmp_path, checkpoint=_cp_mo_ta()), "tỷ lệ hiện mắc p")


def test_g3m_auto08_chan_doan_thieu_nguon_ty_le_hien_mac(tmp_path):
    cp = _checkpoint(design_code="diagnostic", effect_type="AUC", effect_val=0.8, n_per_group=942)
    _thieu_nguon(_cham(tmp_path, checkpoint=cp), "Se/Sp")


def test_g3m_auto08_ghep_cap_thieu_nguon_phi(tmp_path):
    cp = _checkpoint(design_code="case_control", effect_type="OR", effect_val=2.0,
                     ghep_ca_the={"phi": 0.2, "so_chung_moi_ca": 1})
    _thieu_nguon(_cham(tmp_path, checkpoint=cp), "φ")


def test_g3m_auto08_bo_cuoc_ap_vao_n_phai_co_nguon(tmp_path):
    _thieu_nguon(_cham(tmp_path, meta=_meta_bot("dropout_source")), "bỏ cuộc")


# ── G3-AUTO-09 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _lech_so(r: dict, chu: str) -> None:
    row = _row(r, "G3-AUTO-09")
    assert row["status"] == "REVIEW" and chu in row["evidence"], row


def test_g3m_auto09_n_moi_nhom_nhan_so_nhom_lech_n_tong(tmp_path):
    _lech_so(_cham(tmp_path, checkpoint=_checkpoint(n_per_group=400)), "n_per_group×2")


def test_g3m_auto09_thiet_ke_mot_nhom_n_moi_nhom_lech(tmp_path):
    cp = _checkpoint(design_code="cross_sectional", effect_type="PREVALENCE", n_per_group=100)
    _lech_so(_cham(tmp_path, checkpoint=cp), "thiết kế một nhóm")


def test_g3m_auto09_n_dieu_chinh_nho_hon_n_tong(tmp_path):
    cp = _checkpoint(n_adjusted=900)
    _lech_so(_cham(tmp_path, checkpoint=cp, artifact=_artifact(n_adjusted=900)), "n_adjusted=900 < n_total")


def test_g3m_auto09_bang_do_nhay_co_o_na(tmp_path):
    _lech_so(_cham(tmp_path, artifact=_artifact(na_cells=True)), "N/A")


def test_g3m_auto09_o_co_so_lech_n(tmp_path):
    _lech_so(_cham(tmp_path, artifact=_artifact(base_cell=1000)), "ô cơ sở")


def test_g3m_auto09_tieu_de_khai_dropout_nhung_o_co_so_truoc_dropout(tmp_path):
    _lech_so(_cham(tmp_path, artifact=_artifact(base_cell=942)), "tiêu đề bảng")


def test_g3m_auto09_khong_doc_duoc_bang_do_nhay(tmp_path):
    van_ban = "# A4 — KẾ HOẠCH CỠ MẪU (DRAFT)\n\nKhối này viết theo CONSORT 2025.\n\n*Cần bác sĩ kiểm chứng.*\n"
    _lech_so(_cham(tmp_path, artifact=van_ban), "không đọc được bảng")


# ── G3-AUTO-10 ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto10_artifact_khong_nhac_chuan_bao_cao(tmp_path):
    assert _trang(_cham(tmp_path, artifact=_artifact(standard_token="một chuẩn khác")), "G3-AUTO-10") == "REVIEW"


# ── G3-AUTO-11 — non-inferiority ────────────────────────────────────────────────────────────────────────────────────
def _cp_ni(**kw) -> dict:
    gia_tri = dict(hypothesis_type="non_inferiority", margin=5.0, outcome_direction="higher_better")
    gia_tri.update(kw)
    return _checkpoint(**gia_tri)


def _meta_ni(*bo, **them) -> dict:
    meta = _full_meta(hypothesis_type="non_inferiority", **{**_NI_FDA, **them})
    for k in bo:
        meta["gate_params"]["G3"].pop(k, None)
    return meta


def _ni(tmp_path, cp=None, meta=None) -> dict:
    return _row(_cham(tmp_path, checkpoint=_cp_ni() if cp is None else cp, meta=_meta_ni() if meta is None else meta),
                "G3-AUTO-11")


def test_g3m_auto11_doi_chung_ni_du_dieu_kien_pass(tmp_path):
    assert _ni(tmp_path)["status"] == "PASS"


def test_g3m_auto11_ni_thieu_bien_thi_block(tmp_path):
    """Bắt G3M-AUTO11-BIEN (bỏ ghi vấn đề) và G3M-AUTO11-BLOCK-BIEN (thiếu biên chỉ còn REVIEW)."""
    row = _ni(tmp_path, cp=_cp_ni(margin=None))
    assert row["status"] == "BLOCK" and "thiếu biên Δ" in row["evidence"]


def test_g3m_auto11_ni_thieu_chieu_ket_cuc_thi_block(tmp_path):
    """Bắt G3M-AUTO11-CHIEU và G3M-AUTO11-BLOCK-CHIEU."""
    row = _ni(tmp_path, cp=_cp_ni(outcome_direction=""))
    assert row["status"] == "BLOCK" and "CHIỀU" in row["evidence"]


def test_g3m_auto11_ni_thieu_bien_minh_la_review(tmp_path):
    row = _ni(tmp_path, meta=_meta_ni("margin_justification"))
    assert row["status"] == "REVIEW" and "BIỆN MINH" in row["evidence"]


def test_g3m_auto11_ni_thieu_nguon_bien_la_review(tmp_path):
    row = _ni(tmp_path, meta=_meta_ni("margin_source"))
    assert row["status"] == "REVIEW" and "nguồn" in row["evidence"]


def test_g3m_auto11_ni_chua_khai_khung_quy_dinh_la_review(tmp_path):
    row = _ni(tmp_path, meta=_meta_ni("ni_regulatory_framework"))
    assert row["status"] == "REVIEW" and "khung quy định" in row["evidence"]


def test_g3m_auto11_bien_minh_dang_ema_cam_la_review(tmp_path):
    meta = _meta_ni(ni_regulatory_framework="EMA", margin_justification="Δ bằng 50% của hiệu quả thuốc chứng")
    row = _ni(tmp_path, meta=meta)
    assert row["status"] == "REVIEW" and "EMA" in row["evidence"]


def test_g3m_auto11_khung_fda_phai_tach_m1_m2(tmp_path):
    row = _ni(tmp_path, meta=_meta_ni(margin_justification="Biên lấy theo đồng thuận chuyên gia tim mạch"))
    assert row["status"] == "REVIEW" and "M1" in row["evidence"]


# ── G3-AUTO-12 — thiết kế theo chùm ─────────────────────────────────────────────────────────────────────────────────
def _cum(tmp_path, cp=None, *bo, **them) -> dict:
    cp = _checkpoint_cum() if cp is None else cp
    meta = _full_meta(**{**_CLUSTER_OK, **them})
    for k in bo:
        meta["gate_params"]["G3"].pop(k, None)
    art = _artifact(n_total=cp["n_total"], n_adjusted=cp["n_adjusted"], base_cell=cp["n_adjusted"])
    return _row(_cham(tmp_path, checkpoint=cp, meta=meta, artifact=art), "G3-AUTO-12")


def _cum_co(row: dict, chu: str, trang: str = "REVIEW") -> None:
    assert row["status"] == trang and chu in row["evidence"], row


def test_g3m_auto12_doi_chung_cum_du_dieu_kien_pass(tmp_path):
    assert _cum(tmp_path)["status"] == "PASS"


def test_g3m_auto12_khai_cluster_randomised_la_thiet_ke_cum(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(cluster_randomised=True))
    _cum_co(_row(r, "G3-AUTO-12"), "thiếu ICC")  # bắt cả G3M-AUTO12-THIEU-ICC


def test_g3m_auto12_icc_lech_giua_checkpoint_va_meta(tmp_path):
    _cum_co(_cum(tmp_path, None, icc=0.05), "ICC lệch")


def test_g3m_auto12_co_chum_lech_giua_checkpoint_va_meta(tmp_path):
    _cum_co(_cum(tmp_path, None, cluster_size=30), "cỡ chùm lệch")


def test_g3m_auto12_n_chua_nhan_he_so_thiet_ke_thi_block(tmp_path):
    """Bắt G3M-AUTO12-CHUA-DE và G3M-AUTO12-BLOCK (lỗi chặn bị hạ thành REVIEW)."""
    cp = _checkpoint_cum()
    cp.pop("design_effect")
    _cum_co(_cum(tmp_path, cp), "CHƯA nhân hệ số thiết kế", "BLOCK")


def test_g3m_auto12_n_nho_hon_n_truoc_de_nhan_de_thi_block(tmp_path):
    cp = _checkpoint_cum()
    cp["n_total_truoc_de"] = cp["n_total"]
    _cum_co(_cum(tmp_path, cp), "N trước DE", "BLOCK")


def test_g3m_auto12_icc_thieu_nguon(tmp_path):
    _cum_co(_cum(tmp_path, None, "icc_source"), "thiếu NGUỒN của ICC")


def test_g3m_auto12_thieu_co_chum_m(tmp_path):
    cp = _checkpoint_cum()
    cp.pop("cluster_size")
    _cum_co(_cum(tmp_path, cp, "cluster_size"), "thiếu cỡ chùm trung bình m")


def test_g3m_auto12_design_effect_tu_khai_sai_so_hoc(tmp_path):
    _cum_co(_cum(tmp_path, None, design_effect=2.0), "design_effect tự khai")


def test_g3m_auto12_cv_lech_giua_checkpoint_va_meta(tmp_path):
    cp = _checkpoint_cum()
    cp["cluster_cv"] = 0.30
    _cum_co(_cum(tmp_path, cp, cluster_size_cv=0.50, unequal_cluster_adjustment="Eldridge 2006"), "CV cỡ chùm lệch")


def test_g3m_auto12_design_effect_checkpoint_sai_cong_thuc(tmp_path):
    cp = _checkpoint_cum()
    cp["design_effect"] = 1.20
    _cum_co(_cum(tmp_path, cp), "design_effect của checkpoint")


def test_g3m_auto12_so_chum_khai_it_hon_toi_thieu(tmp_path):
    _cum_co(_cum(tmp_path, None, n_clusters=20), "ít hơn số chùm tối thiểu")


def test_g3m_auto12_so_chum_nhieu_hon_toi_thieu_phai_khop_n_ke_hoach(tmp_path):
    _cum_co(_cum(tmp_path, None, n_clusters=90), "nhiều hơn số chùm tối thiểu")


def test_g3m_auto12_it_chum_phai_khai_hieu_chinh_mau_nho(tmp_path):
    _cum_co(_cum(tmp_path, _checkpoint_cum(n_clusters=30), n_clusters=30), "hiệu chỉnh mẫu nhỏ")


def test_g3m_auto12_chum_khong_khang_dinh_deu_phai_co_cv(tmp_path):
    _cum_co(_cum(tmp_path, None, "equal_cluster_sizes"), G3Q.VAN_DE_CUM_CHO_SO_LIEU)


def test_g3m_auto12_cv_lon_phai_khai_hieu_chinh(tmp_path):
    row = _cum(tmp_path, None, "equal_cluster_sizes", cluster_size_cv=0.50)
    _cum_co(row, "≥ 0.23 nhưng chưa khai hiệu chỉnh", row["status"])
    assert row["status"] != "PASS"


# ── G3-AUTO-16 — FPC ────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto16_fpc_cho_rct_thi_block(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(population_n=5000)), "G3-AUTO-16") == "BLOCK"


def test_g3m_auto16_fpc_cho_thiet_ke_cum_thi_block(tmp_path):
    cp = _checkpoint(design_code="cohort", population_n=5000)
    r = _cham(tmp_path, checkpoint=cp, meta=_full_meta(cluster_randomised=True))
    assert _trang(r, "G3-AUTO-16") == "BLOCK"


def test_g3m_auto16_fpc_khao_sat_thieu_nguon_quan_the(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_mo_ta(population_n=5000))
    assert _trang(r, "G3-AUTO-16") == "REVIEW"
    r2 = _cham(tmp_path, checkpoint=_cp_mo_ta(population_n=5000),
               meta=_full_meta(population_n_source="Sổ đăng ký ngoại trú 2025 (số liệu tổng hợp)"))
    assert _trang(r2, "G3-AUTO-16") == "PASS"


def test_g3m_auto16_fpc_voi_thiet_ke_khac_la_review(tmp_path):
    cp = _checkpoint(design_code="diagnostic", effect_type="AUC", population_n=5000)
    assert _trang(_cham(tmp_path, checkpoint=cp), "G3-AUTO-16") == "REVIEW"


# ── G3-AUTO-17 — thiết kế không dùng power ──────────────────────────────────────────────────────────────────────────
def _cp_khong_power(thiet_ke: str, **kw) -> dict:
    return _checkpoint(design_code=thiet_ke, effect_type="", effect_val=None, power=None, n_adjusted=0, n_total=0,
                       n_per_group=0, confirmed_n=20, **kw)


def test_g3m_auto17_dinh_tinh_dung_ngon_ngu_power_la_review(tmp_path):
    art = _artifact().replace("Khối này viết theo", "Lực thống kê 80%, α = 0,05. Khối này viết theo")
    r = _cham(tmp_path, checkpoint=_cp_khong_power("qualitative"), artifact=art,
              meta=_full_meta(saturation_stopping_rule="Dừng sau 3 phỏng vấn liên tiếp không có mã mới"))
    row = _row(r, "G3-AUTO-17")
    assert row["status"] == "REVIEW" and "power/alpha" in row["evidence"]


def test_g3m_auto17_dinh_tinh_thieu_quy_tac_dung_bao_hoa(tmp_path):
    row = _row(_cham(tmp_path, checkpoint=_cp_khong_power("qualitative")), "G3-AUTO-17")
    assert row["status"] == "REVIEW" and "QUY TẮC DỪNG" in row["evidence"]


def test_g3m_auto17_tong_quan_he_thong_thieu_ris_tsa(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_khong_power("sr_ma"), meta=_full_meta(confirmed_n_method="đếm thủ công"))
    assert _trang(r, "G3-AUTO-17") == "REVIEW"
    r2 = _cham(tmp_path, checkpoint=_cp_khong_power("sr_ma"),
               meta=_full_meta(confirmed_n_method="Required information size + TSA"))
    assert _trang(r2, "G3-AUTO-17") == "PASS"


def test_g3m_auto17_tien_luong_thieu_phuong_phap_n(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_cp_khong_power("prediction")), "G3-AUTO-17") == "REVIEW"


# ── G3-AUTO-18 — tham số đã ghim ────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto18_gia_thuyet_ghim_lech_checkpoint_thi_block(tmp_path):
    """Bắt G3M-AUTO18-GT, G3M-AUTO18-GT-BLOCK và G3M-AUTO18-LECH."""
    r = _cham(tmp_path, meta=_full_meta(hypothesis_type="non_inferiority"))
    assert _trang(r, "G3-AUTO-18") == "BLOCK"


def test_g3m_auto18_tham_so_ghim_lech_checkpoint_la_review(tmp_path):
    row = _row(_cham(tmp_path, meta=_full_meta(effect_size=10.0)), "G3-AUTO-18")
    assert row["status"] == "REVIEW" and "effect_size" in row["evidence"]


# ── G3-AUTO-13 — N chốt ─────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto13_n_chot_thap_hon_toi_thieu_khong_giai_trinh(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(confirmed_n=1000)), "G3-AUTO-13") == "REVIEW"
    r = _cham(tmp_path, checkpoint=_checkpoint(confirmed_n=1000),
              meta=_full_meta(underpowered_acceptance_justification="Thí điểm khả thi, chấp nhận lực thấp hơn"))
    assert _trang(r, "G3-AUTO-13") == "PASS"


def test_g3m_auto13_n_chot_thiet_ke_khong_power_thieu_phuong_phap(tmp_path):
    row = _row(_cham(tmp_path, checkpoint=_cp_khong_power("qualitative")), "G3-AUTO-13")
    assert row["status"] == "REVIEW" and "phương pháp" in row["evidence"]


# ── G3-AUTO-19 — ma trận mục tiêu → biến ────────────────────────────────────────────────────────────────────────────
def test_g3m_auto19_chua_co_ma_tran_la_review(tmp_path):
    """Bắt G3M-AUTO19-DAT (coi mọi kết quả là ĐẠT) và G3M-AUTO19-MIEN (miễn trừ khi chưa ký trước mốc)."""
    row = _row(_cham(tmp_path, ma_tran=False), "G3-AUTO-19")
    assert row["status"] == "REVIEW"


def test_g3m_auto19_bo_kiem_ma_tran_hong_la_review(tmp_path, monkeypatch):
    import ma_tran_muc_tieu_bien as MT

    def _hong(*_a, **_k):
        raise RuntimeError("bộ kiểm hỏng (giả lập)")

    monkeypatch.setattr(MT, "kiem", _hong)
    row = _row(_cham(tmp_path), "G3-AUTO-19")
    assert row["status"] == "REVIEW" and "không chạy được" in row["evidence"]


# ── G3-AUTO-14 / 15 ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_auto14_mo_ta_phai_ghim_p(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_mo_ta(), meta=_meta_bot("effect_size", "effect_type", precision=0.05))
    row = _row(r, "G3-AUTO-14")
    assert row["status"] == "REVIEW" and "prevalence" in row["evidence"]


def test_g3m_auto14_mo_ta_phai_ghim_d(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_mo_ta(), meta=_meta_bot("effect_size", "effect_type", prevalence=0.5))
    row = _row(r, "G3-AUTO-14")
    assert row["status"] == "REVIEW" and "precision" in row["evidence"]


def test_g3m_auto14_chua_ghim_effect_size_la_review(tmp_path):
    assert _trang(_cham(tmp_path, meta=_meta_bot("effect_size")), "G3-AUTO-14") == "REVIEW"


def test_g3m_auto15_thieu_cong_thuc_la_review(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_checkpoint(formula_used="")), "G3-AUTO-15") == "REVIEW"


def test_g3m_auto15_thieu_phan_mem_la_review(tmp_path):
    assert _trang(_cham(tmp_path, meta=_meta_bot("software")), "G3-AUTO-15") == "REVIEW"


# ── Tầng NGƯỜI ──────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_h01_phai_co_xac_nhan_nguon_cua_nguoi(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(effect_source_confirmed=False)), "G3-HUMAN-01") == "REVIEW"


def test_g3m_h01_xac_nhan_phai_kem_nguon(tmp_path):
    assert _trang(_cham(tmp_path, meta=_meta_bot("effect_source")), "G3-HUMAN-01") == "REVIEW"


def test_g3m_h01_ni_phai_co_nguon_p_control(tmp_path):
    r = _cham(tmp_path, checkpoint=_cp_ni(), meta=_meta_ni("p0_source"))
    row = _row(r, "G3-HUMAN-01")
    assert row["status"] == "REVIEW" and "p_control=thiếu" in row["evidence"]


def test_g3m_h01_mo_ta_phai_co_nguon_ty_le_p(tmp_path):
    assert _trang(_cham(tmp_path, checkpoint=_cp_mo_ta()), "G3-HUMAN-01") == "REVIEW"


def test_g3m_h02_gia_dinh_phu_chua_xac_nhan(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(assumptions_confirmed=False)), "G3-HUMAN-02") == "REVIEW"


def test_g3m_h03_loai_gia_thuyet_chua_xac_nhan(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(hypothesis_confirmed=False)), "G3-HUMAN-03") == "REVIEW"


def test_g3m_h04_chua_ghi_ket_cuc_tinh_luc(tmp_path):
    assert _trang(_cham(tmp_path, meta=_meta_bot("powered_for_outcome")), "G3-HUMAN-04") == "REVIEW"


def test_g3m_h04_ket_cuc_tinh_luc_khac_ket_cuc_chinh_g1(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(powered_for_outcome="Nhập viện do suy tim trong 6 tháng"))
    assert _trang(r, "G3-HUMAN-04") == "REVIEW"


def test_g3m_h04_ket_cuc_chinh_co_cau_truc_so_theo_ten(tmp_path):
    meta = _full_meta()
    meta["gate_params"]["G1"]["primary_outcome"] = {
        "name": "Tử vong do mọi nguyên nhân trong 12 tháng", "measure": "tỷ lệ", "timepoint": "12 tháng",
        "type": "binary"}
    assert _trang(_cham(tmp_path, meta=meta), "G3-HUMAN-04") == "PASS"


def test_g3m_h05_kha_thi_tuyen_chua_xac_nhan(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(recruitment_feasibility_confirmed=False))
    assert _trang(r, "G3-HUMAN-05") == "REVIEW"


def test_g3m_h06_vai_nguoi_ra_phai_la_thong_ke_vien_hoac_pi(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(reviewed_by_role="NURSE")), "G3-HUMAN-06") == "REVIEW"


def test_g3m_h06_xac_nhan_phai_gan_dung_dau_gia_tri(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(dau_van_tay_chot="0000000000000000"))
    assert _trang(r, "G3-HUMAN-06") == "REVIEW"


def test_g3m_h07_then_chot_can_thong_ke_vien_doc_lap(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(power=0.90), meta=_full_meta(pivotal_trial=True))
    row = _row(r, "G3-HUMAN-07")
    assert row["status"] == "REVIEW" and "ĐỘC LẬP" in row["evidence"]


def test_g3m_h07_then_chot_can_power_cao(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(pivotal_trial=True, independent_statistician_confirmed=True))
    row = _row(r, "G3-HUMAN-07")
    assert row["status"] == "REVIEW" and "power=0.8" in row["evidence"]


# ── Kết luận ────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_kl_auto_review_khong_len_confirmed(tmp_path):
    r = _cham(tmp_path, checkpoint=_checkpoint(effect_quality="crude"))
    assert r["status"] == G3Q.STATUS_DRAFT_PARAMS


def test_g3m_kl_nguoi_chua_xac_nhan_khong_len_confirmed(tmp_path):
    r = _cham(tmp_path, meta=_full_meta(assumptions_confirmed=False))
    assert r["status"] == G3Q.STATUS_DRAFT_REVIEW


# ── Hàm phụ ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_g3m_present_nhan_can_khong_phai_noi_dung(tmp_path):
    assert _trang(_cham(tmp_path, meta=_full_meta(software="[CẦN KHAI PHẦN MỀM]")), "G3-AUTO-15") == "REVIEW"


def test_g3m_ban_ghim_con_nhan_can_thi_chua_co_gi_de_so(tmp_path):
    """29/12/2026: bản ghim còn «[CẦN…]» là chưa chốt, không phải một giá trị lệch với bản tính. `_present` nay còn hỏi
    hợp đồng ô trống chung nên ca trên không giữ được luật nhãn của riêng G3; chỗ so bản ghim chỉ có luật ấy."""
    for gia_thuyet, trang_thai in (("[CẦN CHỦ NHIỆM CHỐT]", "PASS"), ("equivalence", "BLOCK")):
        meta = _full_meta(hypothesis_type=gia_thuyet, sd="[CẦN NGUỒN]")
        assert _trang(_cham(tmp_path, meta=meta), "G3-AUTO-18") == trang_thai, gia_thuyet


def test_g3m_nguon_cau_phu_dinh_khong_phai_nguon():
    assert G3Q.source_kind("chưa có pilot") is None
    assert G3Q.source_kind("Pilot nội bộ 2025, n=30") == "PILOT"


def test_g3m_dau_van_tay_gom_cv_co_chum_khi_khai():
    cp = _checkpoint_cum()
    assert G3Q.dau_van_tay_g3(cp) != G3Q.dau_van_tay_g3({**cp, "cluster_cv": 0.40})


def test_g3m_dau_van_tay_gom_effect_size():
    cp = _checkpoint()
    assert G3Q.dau_van_tay_g3(cp) != G3Q.dau_van_tay_g3({**cp, "effect_val": 9.0})


def test_g3m_cung_gia_tri_so_co_dung_sai_khong_luon_bang():
    assert G3Q._cung_gia_tri(0.02, 0.020000000001)
    assert not G3Q._cung_gia_tri(0.02, 0.05)


# ── Guardrail R1–R7 của run_g3_auto ─────────────────────────────────────────────────────────────────────────────────
_A4_SACH = ("# A4 — KẾ HOẠCH CỠ MẪU (DRAFT)\n\nPHẦN 3 — PHÂN TÍCH ĐỘ NHẠY\n\n"
            "[CẦN A] [CẦN B] [CẦN C]\n\n*Cần bác sĩ kiểm chứng.*\n")


def _loi_guardrail(van_ban: str) -> list[str]:
    loi, _canh_bao = R3.guardrail_check(van_ban, 385, 0.5)
    return [x.split()[0] for x in loi]


def test_g3m_guardrail_doi_chung_a4_sach_khong_loi():
    assert _loi_guardrail(_A4_SACH) == []


def test_g3m_r1_pmid_ngoai_khoang_that():
    assert "R1" in _loi_guardrail(_A4_SACH + "Nguồn: PMID:99999999\n")


def test_g3m_r2_cccd_trong_artifact():
    assert "R2" in _loi_guardrail(_A4_SACH + "CCCD 012345678901\n")


def test_g3m_r3_tu_claim_khoa():
    assert "R3" in _loi_guardrail(_A4_SACH + "G3_STATUS: LOCKED\n")


def test_g3m_r4_thieu_nhan_draft():
    assert "R4" in _loi_guardrail(_A4_SACH.replace("(DRAFT)", ""))


def test_g3m_r5_thieu_phan_tich_do_nhay():
    assert "R5" in _loi_guardrail(_A4_SACH.replace("PHÂN TÍCH ĐỘ NHẠY", "PHẦN KHÁC"))


def test_g3m_r6_qua_it_truong_can():
    assert "R6" in _loi_guardrail(_A4_SACH.replace(" [CẦN C]", ""))


def test_g3m_r7_thieu_disclaimer():
    assert "R7" in _loi_guardrail(_A4_SACH.replace("*Cần bác sĩ kiểm chứng.*", ""))
