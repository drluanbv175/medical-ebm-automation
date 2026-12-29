# -*- coding: utf-8 -*-
"""Dựng thư mục đề tài TỔNG HỢP có G0 và G1 ĐÃ CHỐT HỢP LỆ — chấm SỐNG là PASS (soát từng cổng, CHUNG-H, 04/10/2026).

Vì sao có: từ khi các cổng sau CHẤM SỐNG cổng trước (cong_song), fixture kiểu «G1_checkpoint chỉ có
quality_gate=PASS_G1_CONFIRMED» không còn mở cửa được nữa — đúng luật, vì G1 sống của một checkpoint rỗng là BLOCKED.
Test của G2…G10 cần một chuỗi G0→G1 chốt THẬT (đủ artifact, đủ xác nhận, dấu vân tay đúng nội dung). Mô-đun này dựng
chuỗi đó một lần, dùng chung; tự kiểm cong_song trả PASS để fixture hỏng thì lộ ngay chỗ dựng, không lộ ở test sau.
Dữ liệu tổng hợp, không PII, không gọi mạng.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

_TESTS = Path(__file__).resolve().parent
_TOOLS = _TESTS.parent / "tools"
for _p in (str(_TOOLS), str(_TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g0_quality_gate as G0Q  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import skill_standards as S  # noqa: E402
from test_g0_quality_gate_20260728 import _artifact_text, _checkpoint, _confirmed_g0_meta  # noqa: E402
from test_g1_quality_gate import _a2_text, _confirmed_meta, _design  # noqa: E402

# Loại câu hỏi G0 hợp với từng thiết kế (g1_quality_gate._THIET_KE_HOP_LE_THEO_CAU_HOI) và loại kiểm định tương ứng.
_CAU_HOI_THEO_THIET_KE = {
    "rct": ("therapy", "superiority"), "cohort": ("harm", "superiority"), "case_control": ("harm", "superiority"),
    "cross_sectional": ("descriptive", "descriptive"), "diagnostic": ("diagnosis", "superiority"),
    "prediction": ("prediction_model", "descriptive"), "qualitative": ("qualitative", "descriptive"),
    "sr_ma": ("therapy", "superiority"),
}

# Quyết định RCT của G1 (gate_params.G1 — khung gate_contract) cho chuỗi RCT chốt thật (06/10/2026).
_G1_RCT_QUYET_DINH = {
    "randomisation": "Danh sách ngẫu nhiên khối hoán vị (cỡ khối 4–6) sinh bằng phần mềm, phân tầng theo cơ sở",
    "allocation_concealment": "Phân bổ trung tâm qua hệ thống trực tuyến; người tuyển không tiếp cận trình tự",
    "blinding": "Người đánh giá kết cục và thống kê viên được làm mù; người tham gia không làm mù được",
    "stopping_rescue_rules": "Ngừng can thiệp cho người tham gia khi có biến cố bất lợi nghiêm trọng liên quan",
    "study_schema_timeline": "Sàng lọc tuần 0 → phân bổ → can thiệp 12 tuần → đánh giá kết cục tuần 12",
    "intervention_dose_adherence": "Can thiệp X 3 buổi/tuần trong 12 tuần; tuân thủ đo bằng nhật ký buổi tham gia",
}

# Khoá G1 riêng theo thiết kế mà G1-HUMAN-02/03/04 đòi (giá trị tổng hợp, không PII).
_G1_THEO_THIET_KE = {
    "qualitative": {
        "research_question": "Người bệnh trải nghiệm quy trình khám ngoại trú như thế nào?",
        "central_phenomenon": "Trải nghiệm chờ khám", "qualitative_approach": "Phân tích chủ đề (thematic analysis)",
        "data_collection_method": "Phỏng vấn sâu bán cấu trúc",
        "saturation_criterion": "Dừng khi 3 phỏng vấn liên tiếp không có mã mới",
    },
    "sr_ma": {
        "research_question": "Can thiệp X có giảm kết cục Y so với chăm sóc chuẩn?",
        "information_sources": ["PubMed", "Embase", "CENTRAL"],
        "search_strategy": "Chiến lược tìm kiếm đã soạn theo PRISMA-S",
        "search_last_date": "2026-09-30",
        "study_selection_process": "Hai người sàng lọc độc lập, bất đồng do người thứ ba",
    },
}
_G0_THEO_THIET_KE = {"sr_ma": {"registry_manual_checked": {"ictrp": "2026-07-28", "prospero": "2026-07-28"}}}

EFFECTS = [{"pmid": "12345678", "doi": "10.1000/example", "title": "Nguồn thử nghiệm", "type": "RR", "value": "0.80"}]


def _ghi(path: Path, obj: Any) -> None:
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=2)
    path.write_text(text, encoding="utf-8", newline="\n")


def danh_dau_de_tai_thu(exports_root: Path, study: str) -> Path:
    """Đánh dấu ``study_kind=synthetic_test`` (đúng khoá mà tools/mark_study_synthetic.py ghi) cho test chỉ kiểm CƠ CHẾ
    nạp/khử định danh/làm sạch, không dựng chuỗi G0→G4.

    Từ 04/10/2026 (G5-02), đề tài thật chỉ nạp được dữ liệu khi SAP (G4) đã khoá hợp lệ; từ 08/12/2026 (khoá hệ G5,
    NTC-G5-1) còn phải có IRB (G2) duyệt hợp lệ. Đề tài thử nghiệm tổng hợp được miễn như ở mọi chốt sổ cái khác. Test
    cần đường «đề tài thật» thì dựng chuỗi bằng g5_test_helpers.prepare_upstream_approvals."""
    thu_muc = Path(exports_root) / study
    thu_muc.mkdir(parents=True, exist_ok=True)
    meta_path = thu_muc / "study_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta["study_kind"] = "synthetic_test"
    _ghi(meta_path, meta)
    return meta_path


def ghi_t3_t4_hop_le(out_dir: Path, study: str, pmids) -> None:
    """Ghi T3 (G0_TONG_HOP_BANG_CHUNG) + T4 (G0_KHOANG_TRONG v2) HỢP LỆ cho tập PMID nền.

    08/12/2026 (G0-AUTO-09, bác sĩ duyệt gói G0 (b)): một G0 chốt đủ phải có hai tệp agent đạt kiểm máy. Giá trị tổng
    hợp của đồ gá, không PII."""
    pm = [str(x) for x in pmids]
    _ghi(out_dir / GT.TEP_TONG_HOP.format(study=study), {
        "schema": GT.SCHEMA_TONG_HOP, "nguoi_soan": "tong-quan-y-van", "ngay_soan": "2026-07-28",
        "sang_loc": [{"pmid": x, "thiet_ke_that": "thử nghiệm ngẫu nhiên", "lien_quan": "truc_tiep",
                      "tom_tat": "Cùng câu hỏi ở quần thể khác"} for x in pm],
        "nguon_bo_sung": [],
        "tong_hop": f"Bằng chứng trực tiếp ở quần thể khác (PMID {pm[0]}).",
        "muc_bang_chung_sau_sang_loc": f"Sau sàng lọc: {len(pm)} bài liên quan trực tiếp (PMID {pm[0]}).",
        "rut_bai": {"ngay": "2026-07-28", "cong_cu": "check_citation_retraction.py", "ket_qua": "0 rút",
                    "pmid_da_kiem": pm},
    })
    _ghi(out_dir / GT.TEP_KHOANG_TRONG.format(study=study), {
        "schema": GT.SCHEMA_KHOANG_TRONG, "nguoi_soan": "khoang-trong-nghien-cuu", "ngay_soan": "2026-07-28",
        "guideline_lien_quan": [{"ten": "Hướng dẫn chuyên ngành", "nam": "2024", "nguon": "Hội chuyên ngành",
                                 "noi_dung": "Khuyến cáo chung", "muc": ""}],
        "phat_bieu_khoang_trong": "Chưa có dữ liệu ở quần thể ngoại trú tại cơ sở trong phạm vi đã tra.",
        "loai_khoang_trong": ["boi_canh"],
        "muc_novelty": {"muc": "mo_rong_boi_canh", "y_nghia": "Kiểm chứng ở bối cảnh ngoại trú"},
        "trang_thai_nguon": {"pubmed": "day_du", "clinicaltrials_gov": "day_du", "who_ictrp": "day_du"},
        "nhap_finer": {"finer_feasible": f"{GT.TIEN_TO_PI} — tuyển đủ", "finer_interesting": "ĐỀ XUẤT ĐẠT — …",
                       "finer_novel": "ĐỀ XUẤT ĐẠT — …", "finer_ethical": f"{GT.TIEN_TO_PI} — riêng tư",
                       "finer_relevant": "ĐỀ XUẤT ĐẠT — …"},
        "dac_trung_picos": {"boi_canh": "Ngoại trú tại cơ sở"},
        "ly_do_khoang_trong": [{"ly_do": "khong_dung_thong_tin",
                                "giai_thich": "Bằng chứng hiện có đo ở quần thể và bối cảnh khác"}],
        "tong_quan_lam_nen": {"khong_co": "Đã tra PubMed (systematic review[pt]); không thấy tổng quan hệ thống"},
    })


def dung_g0_g1_da_chot(out_dir: Path, study: str, *, them_meta: Optional[Dict[str, Any]] = None,
                       kiem: bool = True, thiet_ke: str = "rct", chot_g1: bool = True,
                       mau_hieu_qua: Optional[list] = None) -> Dict[str, Any]:
    """Ghi G0 + G1 vào out_dir; trả study_meta đã ghi. them_meta: dict gộp NÔNG theo từng cổng
    ({"G2": {...}} gộp vào gate_params.G2; khoá ngoài gate_params gộp thẳng).

    thiet_ke: một trong 8 mã chuỗi — G0 mang loại câu hỏi hợp thiết kế, G1 ghim đúng thiết kế đó; kiem=True đòi G0 và G1
    chấm sống PASS (chuỗi CHỐT ĐỦ). chot_g1=False: G1 đủ artifact nhưng PI CHƯA xác nhận thiết kế (G1 dừng ở DỰ THẢO)
    — dùng cho test cần «G1 đang soạn»; khi đó kiem chỉ đòi G1 không bị chặn. mau_hieu_qua: mẫu effect size trích ở
    G1 (mặc định một RR 0,80 có PMID); truyền [] cho test cần «G1 không trích được effect size»."""
    hieu_qua = EFFECTS if mau_hieu_qua is None else mau_hieu_qua
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cp0 = _checkpoint(study=study)
    _ghi(out_dir / "G0_checkpoint.json", cp0)
    _ghi(out_dir / f"G0_A1_PICO_FINER_{study}.md", _artifact_text())
    ghi_t3_t4_hop_le(out_dir, study, (cp0.get("pubmed_results") or {}).get("all_pmids") or [])

    meta = copy.deepcopy(_confirmed_meta())
    g0 = _confirmed_g0_meta()
    loai_cau_hoi, loai_kiem_dinh = _CAU_HOI_THEO_THIET_KE[thiet_ke]
    if (loai_cau_hoi, loai_kiem_dinh) != ("therapy", "superiority") or thiet_ke in _G0_THEO_THIET_KE:
        g0.update({"question_type": loai_cau_hoi, "test_type": loai_kiem_dinh, **_G0_THEO_THIET_KE.get(thiet_ke, {})})
    # 05/10/2026 (CHUNG-H đầu–cuối tới G10): G0 và G1 phải mô tả CÙNG một đề tài — đồ gá cũ ghép PICO của test G0
    # (dapagliflozin · suy tim EF bảo tồn · kết cục gộp) với G1 («X» so chăm sóc chuẩn · thay đổi điểm số Y) ⇒ đối chiếu
    # xuyên cổng (G10-AUTO-11) báo LỆCH kết cục chính: đúng luật, sai đồ gá. PICO G0 lấy theo G1 rồi chốt lại dấu vân
    # tay.
    g1m = meta["gate_params"]["G1"]
    kc = g1m.get("primary_outcome") if isinstance(g1m.get("primary_outcome"), dict) else {}
    g0.update({
        "population": g1m.get("population") or g0["population"],
        "intervention": "Can thiệp X theo đề cương", "comparison": "Chăm sóc chuẩn",
        "outcomes": [kc.get("name") or g0["primary_outcome"]],
        "primary_outcome": kc.get("name") or g0["primary_outcome"],
        "primary_outcome_measure": kc.get("measure") or g0["primary_outcome_measure"],
        "primary_outcome_timepoint": kc.get("timepoint") or g0["primary_outcome_timepoint"],
        "hypothesis_h0": "Không khác biệt điểm số Y giữa can thiệp X và chăm sóc chuẩn",
        "hypothesis_h1": "Can thiệp X cải thiện điểm số Y so với chăm sóc chuẩn",
        "expected_direction": "tăng",
    })
    g0["dau_van_tay_chot"] = G0Q.dau_van_tay_g0(cp0, {"gate_params": {"G0": g0}})
    meta["gate_params"]["G0"] = g0
    # 15/11/2026 (G0-AUTO-08): PICO đồ gá («bệnh Z», «Can thiệp X», «điểm số Y») không có trong từ điển VI→EN ⇒ một G0
    # chốt hợp lệ phải có truy vấn do PI viết (query_en) — PI chịu trách nhiệm phủ khái niệm.
    meta.setdefault("query_en", cp0.get("base_query"))
    for khoa, gia_tri in (them_meta or {}).items():
        if khoa.startswith("G") and khoa[1:].isdigit():
            meta["gate_params"].setdefault(khoa, {}).update(gia_tri)
        else:
            meta[khoa] = gia_tri
    if thiet_ke == "rct":
        design = _design()
        # 06/10/2026 (CHUNG-H RCT tới G10): một G1 RCT chốt thật có đủ quyết định ngẫu nhiên hoá/che giấu/làm mù/dừng/
        # lịch trình/liều–tuân thủ (G1-AUTO-07 đòi trên A2 sinh thật; G2 TRDS #15 và §6 đề cương G10 đọc lại) — đồ gá cũ
        # để trống vì A2 của đồ gá là văn bản tĩnh. Giá trị tổng hợp, không PII.
        for khoa, gia_tri in _G1_RCT_QUYET_DINH.items():
            if not meta["gate_params"]["G1"].get(khoa):
                meta["gate_params"]["G1"][khoa] = gia_tri
    else:
        chuan = S.reporting_standards_for(thiet_ke)
        design = _design(internal_code=thiet_ke, primary=f"Thiết kế {thiet_ke}", reporting_standard=chuan["primary"],
                         protocol_standard=chuan["protocol"])
        meta["design_code"] = thiet_ke
        meta["gate_params"]["G1"]["design"] = thiet_ke
        meta["gate_params"]["G1"].update(_G1_THEO_THIET_KE.get(thiet_ke, {}))
    if not chot_g1:
        meta["gate_params"]["G1"]["design_confirmed"] = False
    meta["gate_params"]["G1"]["dau_van_tay_chot"] = G1Q.dau_van_tay_g1(meta, design)
    _ghi(out_dir / "study_meta.json", meta)

    G1Q.build_supporting_artifacts(study=study, topic=cp0.get("topic", "Chủ đề"), out_dir=out_dir, design=design,
                                   g0_checkpoint=cp0, effects=hieu_qua, meta=meta,
                                   generated_at="2026-07-27T10:00:00+07:00")
    _ghi(out_dir / f"G1_A2_PROTOCOL_DESIGN_{study}.md", _a2_text())
    _ghi(out_dir / "G1_checkpoint.json", {
        "study": study, "gate": "G1", "question_type": S.chuan_hoa_question_type(loai_cau_hoi), "design": design,
        "guardrail": {"passed": True, "errors": []}, "effect_size_samples": hieu_qua,
        "quality_contract_version": G1Q.QUALITY_CONTRACT_VERSION,
    })
    if kiem:
        CS.xoa_dem()
        for gate in ("G0", "G1"):
            song = CS.trang_thai_song(gate, study, out_dir)
            if chot_g1 or gate == "G0":
                assert song["muc"] == "PASS", f"fixture {gate} chưa chốt hợp lệ: {song['status']} — {song.get('ly_do')}"
            else:
                assert song["muc"] != "BLOCKED", f"fixture {gate} bị chặn: {song['status']} — {song.get('ly_do')}"
        CS.xoa_dem()
    return meta


# ═══════════════════════════════════ G3 chốt thật → G4 (soát từng cổng G4, 04/10/2026) ═══════════════════════════════
# Từ khi G4 CHẤM SỐNG G3 (G4-AUTO-12), fixture «G3_checkpoint trơn» không còn mở được G4 — đúng luật. Chuỗi dưới chạy
# run_g3_auto THẬT trên chuỗi G0→G1 RCT đã chốt (kết cục liên tục «Thay đổi điểm số Y», estimand đủ 5 thuộc tính) rồi
# thống kê viên xác nhận ĐÚNG bộ giá trị G3 (dấu vân tay) ⇒ G3 chấm sống PASS_G3_CONFIRMED. Dữ liệu tổng hợp.
KET_CUC_G1 = "Thay đổi điểm số Y"
G3_ARGV_RCT = ["--effect-size", "5", "--effect-type", "MD", "--sd", "10", "--dropout", "0.1"]
G3_DA_CHOT_RCT: Dict[str, Any] = {
    "effect_source": "PMID: 30560792", "effect_source_confirmed": True,
    "sd_source": "PMID: 30560792 — SD 10 điểm", "dropout_source": "Pilot nội bộ 2025, bỏ cuộc 10%",
    "assumptions_confirmed": True, "hypothesis_confirmed": True,
    "powered_for_outcome": KET_CUC_G1, "recruitment_feasibility_confirmed": True,
    "software": "run_g3_auto.py + scipy",
}
# Tham số G3 (dòng lệnh) + xác nhận RIÊNG theo thiết kế để G3 chấm sống PASS_G3_CONFIRMED (đo 04/10/2026). Thiết kế theo
# độ chính xác/không dùng power truyền tham số TƯỜNG MINH qua CLI để run_g3_auto ghim (G3-AUTO-14).
G3_THEO_THIET_KE: Dict[str, tuple] = {
    "rct": (G3_ARGV_RCT, {}),
    # 29/12/2026: kết cục của đồ gá là điểm số Y (liên tục) mà cỡ mẫu tính bằng RR, OR hay tỷ lệ ⇒ G3-HUMAN-04 đòi khai
    # điểm được cắt ngưỡng thế nào; tham số giữ nguyên
    "cohort": (["--effect-size", "0.7", "--effect-type", "RR", "--p0", "0.3", "--dropout", "0.1"],
               {"p0_source": "PMID: 30560792 — tỷ lệ biến cố nhóm không phơi nhiễm 30%",
                "giai_trinh_thuoc_do": {"cho": "lien_tuc/RR", "ly_do": "Biến cố là điểm số Y dưới ngưỡng 50 định "
                                        "trước trong đề cương (tổng hợp)"},
                # 26/12/2026: thuần tập khai tỷ lệ phơi nhiễm dự kiến kèm nguồn (G3-AUTO-08)
                "ty_le_nhom": 0.5, "ty_le_nhom_source": "PMID: 30560792 — khoảng một nửa số người có phơi nhiễm"}),
    "case_control": (["--effect-size", "2.0", "--effect-type", "OR", "--p0", "0.2", "--dropout", "0.1"],
                     {"p0_source": "PMID: 30560792 — tỷ lệ phơi nhiễm ở nhóm chứng 20%",
                      "giai_trinh_thuoc_do": {"cho": "lien_tuc/OR", "ly_do": "Ca là người có điểm số Y dưới ngưỡng 50 "
                                              "định trước trong đề cương (tổng hợp)"}}),
    "cross_sectional": (["--prevalence", "0.5", "--precision", "0.05", "--dropout", "0.1"],
                        {"prevalence_source": "PMID: 30560792 — tỷ lệ 50% (thận trọng nhất)",
                         "giai_trinh_thuoc_do": {"cho": "lien_tuc/PREVALENCE", "ly_do": "Ước lượng tỷ lệ người có điểm "
                                                 "số Y từ 50 trở lên, ngưỡng định trước (tổng hợp)"}}),
    "diagnostic": (["--effect-size", "0.75", "--effect-type", "AUC", "--prevalence", "0.3", "--dropout", "0.1"],
                   {"prevalence_source": "PMID: 30560792 — tỷ lệ hiện mắc 30%"}),
    "qualitative": (["--confirmed-n", "20"],
                    {"confirmed_n_method": "Bão hoà dữ liệu: dừng khi 3 phỏng vấn liên tiếp không có mã mới",
                     "saturation_stopping_rule": "Dừng khi 3 phỏng vấn liên tiếp không có mã mới (n tối thiểu 12)"}),
    "sr_ma": (["--confirmed-n", "15"], {"confirmed_n_method": "RIS/TSA cho kết cục chính (tổng hợp)"}),
    "prediction": (["--confirmed-n", "500"], {"confirmed_n_method": "pmsampsize cho 10 tham số dự báo (tổng hợp)"}),
}


def ghi_bien_nhan_nguon(out_dir: Path, study: str, trang_thai: str = "ok") -> None:
    """Biên nhận kiểm rút bài theo từng mã cho các nguồn của G3 (G3-AUTO-05, 29/12/2026) — đề tài làm đúng thì đã chạy
    kiem_rut_bai_trich_dan.py; đồ gá không gọi mạng. Mã đã có trong biên nhận thì giữ nguyên."""
    import g3_quality_gate as G3Q
    import kiem_rut_bai_trich_dan as KRB

    meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    cu = KRB.doc_ket_qua(out_dir, study).get("ket_qua") or {}
    g3 = (meta.get("gate_params") or {}).get("G3") or {}
    can = {ma: {"status": trang_thai, "source": "đồ gá", "reason": "", "nguon": "luận cứ G3"}
           for ma in G3Q.dinh_danh_nguon(g3)}
    if set(can) - set(cu):
        KRB.ghi(out_dir, study, {**can, **cu})


def chay_g3_that(out_dir: Path, study: str, argv: list) -> tuple:
    """Chạy run_g3_auto.main() THẬT với BASE = thư mục chứa exports/ của out_dir; trả (G3_checkpoint, mã thoát)."""
    import contextlib
    import io

    import run_g3_auto as R3

    out_dir = Path(out_dir)
    assert out_dir.parent.name == "exports", "out_dir phải có dạng <gốc>/exports/<đề tài>"
    ghi_bien_nhan_nguon(out_dir, study)
    base_cu, argv_cu = R3.BASE, sys.argv[:]
    R3.BASE = out_dir.parent.parent
    sys.argv = ["run_g3_auto.py", "--study", study, *argv]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = R3.main()
            except SystemExit as exc:
                rc = exc.code
    finally:
        R3.BASE, sys.argv = base_cu, argv_cu
    return json.loads((out_dir / "G3_checkpoint.json").read_text(encoding="utf-8")), rc


def xac_nhan_g3(out_dir: Path, checkpoint: Dict[str, Any]) -> None:
    """Thống kê viên xác nhận ĐÚNG bộ giá trị G3 hiện tại (gate_params.G3.dau_van_tay_chot)."""
    import g3_quality_gate as G3Q

    p = Path(out_dir) / "study_meta.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    meta.setdefault("gate_params", {}).setdefault("G3", {}).update({
        "reviewed_by_role": "STATISTICIAN", "reviewed_at": "2026-09-01T09:00:00",
        "dau_van_tay_chot": G3Q.dau_van_tay_g3(checkpoint)})
    _ghi(p, meta)


# 15/11/2026 (bác sĩ duyệt — đồng bộ xuyên cổng): một đề tài «đã chốt tới G3» phải có BỘ BIẾN riêng + MA TRẬN mục tiêu →
# biến (G3-AUTO-19; G5 dừng khi thiếu bộ biến). Đồ gá dựng đúng như đề tài làm đúng: mục tiêu G1 «So sánh hiệu quả X với
# chăm sóc chuẩn trong 12 tuần» ⇒ kết cục chính liên tục (thang Y, kiểu khớp G1 «liên tục») + biến phân nhóm. Tên biến
# trùng cột dữ liệu khoá của đồ gá G5 (`primary_outcome`, `exposure_var`): từ 23/12/2026 đặc tả G6 phải dùng đúng biến
# ở SAP §5.
BO_BIEN_DO_GA = [
    ("record_id", "text", "Mã nghiên cứu", "", ""),
    ("exposure_var", "radio", "Nhóm (can thiệp X / chăm sóc chuẩn)", "0, Chăm sóc chuẩn | 1, Can thiệp X", ""),
    ("primary_outcome", "text", "Thay đổi điểm số Y (0–100) tại tuần 12", "", "integer"),
]
MA_TRAN_DO_GA = [
    ("1", "Thay đổi điểm số Y", "ket_cuc_chinh", "primary_outcome", "lien_tuc", "", "Thang điểm Y", "§4"),
    ("1", "hiệu quả X so với chăm sóc chuẩn", "phoi_nhiem", "exposure_var", "nhi_phan", "", "phân bổ nhóm", "§4"),
]


def ghi_bo_bien_va_ma_tran(out_dir: Path) -> None:
    """Ghi `_bo-bien-rieng.csv` + `_ma-tran-muc-tieu-bien.csv` hợp lệ cho đồ gá chuỗi (dữ liệu tổng hợp).

    Tệp ĐÃ CÓ thì giữ nguyên (đồ gá G5 ghi bộ biến TRÙNG từ điển của nó trước khi dựng chuỗi — ghi đè bằng bộ 3 biến sẽ
    làm G5-AUTO-11 thấy G3 ≠ G5)."""
    import csv  # noqa: PLC0415

    cot = ["Variable / Field Name", "Form Name", "Section Header", "Field Type", "Field Label",
           "Choices, Calculations, OR Slider Labels", "Field Note", "Text Validation Type OR Show Slider Number",
           "Text Validation Min", "Text Validation Max", "Identifier?", "Branching Logic (Show field only if...)",
           "Required Field?", "Custom Alignment", "Question Number (surveys only)", "Matrix Group Name",
           "Matrix Ranking?", "Field Annotation"]
    bo_bien = Path(out_dir) / "_bo-bien-rieng.csv"
    if not bo_bien.exists():
        with bo_bien.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cot, lineterminator="\n")
            w.writeheader()
            for ten, kieu, nhan, lua, val in BO_BIEN_DO_GA:
                w.writerow({"Variable / Field Name": ten, "Form Name": "phieu", "Field Type": kieu, "Field Label": nhan,
                            "Choices, Calculations, OR Slider Labels": lua,
                            "Text Validation Type OR Show Slider Number": val, "Required Field?": "y"})
    ma_tran = Path(out_dir) / "_ma-tran-muc-tieu-bien.csv"
    if not ma_tran.exists():
        with ma_tran.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap",
                        "ghi_chu"])
            for dong in MA_TRAN_DO_GA:
                w.writerow([*dong, ""])


def khai_ket_cuc_phu_do_ga(out_dir: Path) -> None:
    """PI của đồ gá khai mỗi kết cục phụ G1 không được phân tích (MT-15, 23/12/2026): bộ dữ liệu thử chỉ có kết cục
    chính. Đã khai thì giữ nguyên."""
    p = Path(out_dir) / "study_meta.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    gp = meta.setdefault("gate_params", {})
    phu = (gp.get("G1") or {}).get("secondary_outcomes")
    phu = [phu] if isinstance(phu, str) else phu
    if phu and not gp.setdefault("G3", {}).get("ket_cuc_phu_khai"):
        gp["G3"]["ket_cuc_phu_khai"] = [
            {"ket_cuc": str(x), "ly_do_khong_phan_tich": "bộ dữ liệu tổng hợp chỉ có kết cục chính"} for x in phu]
        p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def dung_g0_g3_da_chot(out_dir: Path, study: str, *, thiet_ke: str = "rct", g3_argv: Optional[list] = None,
                       them_meta: Optional[Dict[str, Any]] = None, chot_g3: bool = True,
                       kiem: bool = True) -> Dict[str, Any]:
    """G0→G1 (thiết kế `thiet_ke`, đã chốt) → G3 chạy THẬT → (chot_g3) xác nhận gắn dấu ⇒ G3 chấm sống PASS.

    Trả G3_checkpoint. them_meta gộp NÔNG theo cổng lên bộ xác nhận G3 mặc định
    (vd {"G3": {"underpowered_acceptance_justification": …}})."""
    argv_mac_dinh, meta_rieng = G3_THEO_THIET_KE[thiet_ke]
    them: Dict[str, Any] = {"G3": {**G3_DA_CHOT_RCT, **meta_rieng}}
    for khoa, gia_tri in (them_meta or {}).items():
        if isinstance(gia_tri, dict) and isinstance(them.get(khoa), dict):
            them[khoa].update(gia_tri)
        else:
            them[khoa] = gia_tri
    dung_g0_g1_da_chot(out_dir, study, thiet_ke=thiet_ke, mau_hieu_qua=[], them_meta=them, kiem=kiem)
    khai_ket_cuc_phu_do_ga(out_dir)
    ghi_bo_bien_va_ma_tran(out_dir)
    cp, rc = chay_g3_that(out_dir, study, g3_argv or argv_mac_dinh)
    if chot_g3:
        xac_nhan_g3(out_dir, cp)
    if kiem:
        CS.xoa_dem()
        song = CS.trang_thai_song("G3", study, out_dir)
        if chot_g3:
            ly_do = [f"{r['id']}={r['status']}" for r in (song.get("bao_cao") or {}).get("automatic_criteria", [])
                     + (song.get("bao_cao") or {}).get("human_criteria", []) if r.get("status") != "PASS"]
            assert song["muc"] == "PASS", f"fixture G3 ({thiet_ke}) chưa chốt (rc={rc}): {song['status']} — {ly_do}"
        CS.xoa_dem()
    return cp


def dien_chung_chi(text: str, ket_cuc: str = f"{KET_CUC_G1} tại tuần 12") -> str:
    """Điền hai ô của chứng chỉ khoá (PHẦN 5) theo MẪU — vn_prose_style gọn khoảng trắng trong khung nên chuỗi cố
    định của khuôn không khớp bản run_g4_auto ghi ra đĩa."""
    import re

    text = re.sub(r"(║ KQ chính\s*:\s*)\[CẦN[^\]]*\]", lambda m: m.group(1) + ket_cuc, text)
    return re.sub(r"(║ Phân tích\s*:\s*)\[CẦN[^\]]*\]", lambda m: m.group(1) + "ITT (treatment-policy)", text)


def dien_phan_rct(text: str) -> str:
    """Điền phần RIÊNG của SAP RCT: «Quần thể phân tích CHÍNH» (§4) và mọi ô của §13–§15 (bắt buộc từ 04/10/2026)."""
    import re

    text = re.sub(r"(- \*\*Quần thể phân tích CHÍNH:\*\*) \[CẦN[^\]]*\]",
                  r"\1 ITT — khớp chiến lược treatment-policy; per-protocol là phân tích độ nhạy ở §9", text)
    dau, cuoi = text.index("### §13"), text.index("## PHẦN 4")
    khoi = re.sub(r"\[CẦN[^\]]*\]", "Không — can thiệp nguy cơ thấp, theo dõi 12 tuần; lý do ghi trong đề cương",
                  text[dau:cuoi])
    return text[:dau] + khoi + text[cuoi:]


def dien_muc_19(text: str) -> str:
    """Điền mọi ô của §19 (mục Gamble 2017/Hiemstra 2019 — bắt buộc với RCT và quan sát từ 08/12/2026) như người thật;
    SAP không có §19 (thiết kế ngoài phạm vi) ⇒ giữ nguyên."""
    import re

    if "### §19" not in text:
        return text
    dau = text.index("### §19")
    cuoi = text.index("## PHẦN 4", dau)
    khoi = re.sub(r"\[CẦN[^\]]*\]", "Đã khai theo đề cương (không có mục đặc biệt)", text[dau:cuoi])
    return text[:dau] + khoi + text[cuoi:]


# Ô có NỘI DUNG mà bộ chấm kiểm (EPV/VIF ở §5, phần mềm+seed ở §10, đa so sánh ở §8, kết cục chính ở §2) điền theo
# NHÃN dòng; mọi ô còn lại của PHẦN 3 điền câu trung tính. Theo MẪU (không chuỗi cố định) để bền với vn_prose_style.
_DIEN_THEO_NHAN = (
    # 04/10/2026 (G6-08): kết cục chính ghi kèm TÊN BIẾN (backtick) — G6 đối chiếu biến kết cục của script với SAP.
    ("Kết cục chính", f"{KET_CUC_G1} tại tuần 12 — biến `primary_outcome`"),
    ("Biến độc lập đưa vào", "Tuổi, điểm Y nền — EPV=15 cho 8 biến, VIF<5"),
    ("Biến đưa vào mô hình imputation", "Tuổi, giới, điểm Y nền"),
    ("Nhóm nhỏ tiền định", "Theo tuổi <65/≥65 — TIỀN ĐỊNH"),
    ("Điều chỉnh", "Chỉ 1 kết cục chính nên không cần hiệu chỉnh"),
    ("Packages", "mice, lme4"),
    ("Random seed", "set.seed(20261004)"),
)


def dien_sap_g4(text: str) -> str:
    """Điền SAP do run_g4_auto sinh (mọi thiết kế) như người thật: ô theo nhãn, mọi ô còn lại của PHẦN 2–3, chứng chỉ
    khoá; SAP RCT thêm «Quần thể phân tích CHÍNH» và §13–§15."""
    import re

    import g4_quality_gate as G4Q

    dinh_tinh = "CHIẾN LƯỢC MÃ HÓA" in text
    # 27/12/2026: ô «Giả định» §5 của mô hình tuyến tính, Cox, thứ bậc mang sẵn lời gợi ý — thống kê viên chốt lời đó
    text = re.sub(r"(- \*\*Giả định:\*\*) \[CẦN nêu giả định được kiểm[^\]]*?vd: ([^\]]+)\]", r"\1 \2", text)
    # 23/11/2026: thống kê viên khai phương pháp biến cố hiếm ở §5 (G4-AUTO-04 đòi khi thiết kế có hồi quy nhị phân)
    for nhan, gia_tri in (*_DIEN_THEO_NHAN, (G4Q.NHAN_BIEN_CO_HIEM, G4Q.BIEN_CO_HIEM["mo_ta_chinh_xac"][0])):
        text = re.sub(rf"(- \*\*{re.escape(nhan)}:\*\*) \[CẦN[^\]]*\]", lambda m, g=gia_tri: f"{m.group(1)} {g}", text)
    # 15/11/2026: SAP điền sẵn biến §5 từ ma trận mục tiêu–biến; thống kê viên chỉ còn điền ô LÝ DO LÂM SÀNG/DAG (kèm
    # EPV/VIF mà G4-AUTO-04 kiểm) — như người thật làm trên SAP mới.
    text = re.sub(r"(lý do lâm sàng/DAG cho từng biến:) \[CẦN[^\]]*\]",
                  lambda m: f"{m.group(1)} tuổi, điểm Y nền là yếu tố tiên lượng — EPV=15 cho 8 biến, VIF<5", text)
    phan_mem = "NVivo v14" if dinh_tinh else "R v4.3.1"
    text = re.sub(r"(- \*\*Phần mềm:\*\*) \[CẦN[^\]]*\]", lambda m: f"{m.group(1)} {phan_mem}", text)
    # 24/12/2026: đề tài dự báo chốt dải ngưỡng của đường cong quyết định trước khi xem dữ liệu — khớp đặc tả của đồ gá
    # (`_g6_luot_chay_tron.NGUONG_DCA_DO_GA`)
    text = re.sub(r"(- \*\*Dải ngưỡng quyết định \(DCA\):\*\*) \[CẦN[^\]]*\]", r"\1 10–40%, bước 10%", text)
    if "### §13" in text:
        text = dien_phan_rct(text)
    dau, cuoi = text.index("## PHẦN 2"), text.index("## PHẦN 4")
    khoi = re.sub(r"\[CẦN[^\]]*\]", "Đã xác định trong đề cương (tổng hợp)", text[dau:cuoi])
    return dien_chung_chi(text[:dau] + khoi + text[cuoi:])


def lap_hop_dong_g4(out_dir: Path, study: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Thống kê viên lập/làm mới hợp đồng SAP máy đọc cho SAP hiện tại của đề tài tổng hợp trong thư mục tạm (ghi băm
    vào chứng chỉ khoá + tệp hợp đồng). Không có SAP hoặc SAP sai khuôn ⇒ None."""
    import hop_dong_sap as HD

    out_dir = Path(out_dir)
    study = study or out_dir.name
    sap_p = out_dir / HD.ten_sap(study)
    if not sap_p.is_file():
        return None
    moi, hd = HD.gan_vao_sap(sap_p.read_text(encoding="utf-8"), study, out_dir)
    if moi is None:
        return None
    sap_p.write_text(moi, encoding="utf-8", newline="\n")
    HD.luu(out_dir, study, hd)
    return hd


def sinh_sap_g4_that(out_dir: Path, study: str) -> Path:
    """Chạy run_g4_auto.main() THẬT (BASE = thư mục chứa exports/ của out_dir); trả đường dẫn SAP đã sinh."""
    import contextlib
    import io

    import g4_quality_gate as G4Q
    import run_g4_auto as R4

    out_dir = Path(out_dir)
    assert out_dir.parent.name == "exports", "out_dir phải có dạng <gốc>/exports/<đề tài>"
    base_cu, argv_cu = R4.BASE, sys.argv[:]
    R4.BASE = out_dir.parent.parent
    sys.argv = ["run_g4_auto.py", "--study", study]
    CS.xoa_dem()
    try:
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            try:
                rc = R4.main()
            except SystemExit as exc:
                rc = exc.code
    finally:
        R4.BASE, sys.argv = base_cu, argv_cu
    sap = out_dir / G4Q.sap_artifact_name(study)
    assert sap.exists(), f"run_g4_auto không sinh SAP (rc={rc}): {buf.getvalue()[-400:]}"
    return sap


def xac_nhan_g4(out_dir: Path, artifact_text: str, **them: Any) -> Dict[str, Any]:
    """Thống kê viên xác nhận G4 (EPV/VIF, dữ liệu thiếu, nhóm nhỏ, vai trò) GẮN DẤU nội dung SAP hiện tại.

    23/11/2026 (hợp đồng SAP máy đọc): như thống kê viên thật, điền xong SAP thì LẬP LẠI hợp đồng
    `G4_SAP_CONTRACT_<mã>.json` và băm vào chứng chỉ khoá (`hop_dong_sap`) — G4-AUTO-13 chặn ký khi hợp đồng cũ; G6/G7
    đọc hợp đồng. Dòng băm nằm ở PHẦN 5 nên dấu nội dung PHẦN 3 (G4-HUMAN-08) không đổi."""
    import g4_quality_gate as G4Q

    lap_hop_dong_g4(out_dir)

    p = Path(out_dir) / "study_meta.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    g4 = meta.setdefault("gate_params", {}).setdefault("G4", {})
    g4.update({"epv_vif_reviewed": True, "missing_data_mechanism_confirmed": True,
               "subgroup_multiplicity_predefined_confirmed": True, "reviewed_by_role": "STATISTICIAN",
               "reviewed_at": "2026-09-02T08:00:00+00:00", "dau_van_tay_chot": G4Q.dau_van_tay_g4(artifact_text)})
    g4.update(them)
    _ghi(p, meta)
    return meta


def ky_g2_that(out_dir: Path, study: str) -> Path:
    """Ký G2 THẬT (khoá giả pytest) lên chuỗi G0→G3 đã dựng — để ký cổng sau qua được CHỐT THỨ TỰ KHÂU (29/11/2026).

    Từ 29/11/2026 `approve_gate` từ chối ký G4…G10 khi một khâu đứng trước chưa khoá; chuỗi `dung_g0_g3_da_chot` có
    G0/G1/G3 đã chốt nhưng chưa có G2 ⇒ test ký G4 thật phải ký G2 trước, đúng như đề tài thật. Dùng ĐÚNG
    `g5_test_helpers.ky_g2_hien_dai` (attestation từ `approve_gate._prepare_g2_attestation`, chữ ký vai IRB), gọi SAU
    khi đã dựng G0–G3 (dấu đầu vào G2 gồm cỡ mẫu G3); rồi kiểm G2 ĐÃ KHOÁ theo đúng phép đo của chốt
    (`g7_quality_gate.g2_da_duyet`). Trả đường dẫn gói G2."""
    import g7_quality_gate as G7Q  # noqa: PLC0415
    from g5_test_helpers import ky_g2_hien_dai  # noqa: PLC0415 — tránh vòng import (g5_test_helpers dùng mô-đun này)

    out_dir = Path(out_dir)
    goi = ky_g2_hien_dai(study, out_dir, repo_root=out_dir.parent.parent)
    CS.xoa_dem()
    ok, ly = G7Q.g2_da_duyet(study, out_dir, repo_root=out_dir.parent.parent)
    assert ok is True, f"fixture G2 chưa khoá theo g2_da_duyet: {ly}"
    return goi


def ban_ghi_cong(out_dir: Path, gate: str) -> list:
    """Các bản ghi sổ cái của MỘT cổng (sổ chưa có ⇒ rỗng) — để test kiểm «cổng X chưa/đã ký» khi sổ còn bản ghi
    của cổng khác."""
    p = Path(out_dir) / "approval_ledger.json"
    if not p.is_file():
        return []
    ds = json.loads(p.read_text(encoding="utf-8")) or []
    return [r for r in ds if isinstance(r, dict) and r.get("gate_id") == gate]
