"""Hồi quy cổng G7 (BẢN THẢO) — đợt hoàn thiện 2026-07-28.

Lỗi trung tâm, TỰ TÁI HIỆN ĐƯỢC (không phải suy đoán): chạy G7 trên một đề tài chỉ
có G0 — mà G0 còn đang BLOCKED, thoát mã 2 — và không hề có G1–G6:

    python tools/run_g0_auto.py --study ZZ-G7-PROBE --topic "..." → exit 2 (BLOCKED)
    python tools/run_g7_auto.py --study ZZ-G7-PROBE
    → "✅ G7 HOÀN THÀNH", guardrail "✅ PASS", exit 0, bản thảo IMRAD 3.547 từ

G7 là cổng có đầu ra đi RA NGOÀI xa nhất (bản thảo gửi tạp chí), nên nó tuyên bố
hoàn thành một bản thảo cho đề tài chưa có câu hỏi, chưa có thiết kế, chưa qua Hội
đồng Đạo đức, chưa có dữ liệu.

Nguyên tắc viết test: KIỂM HÀNH VI, không grep chuỗi trong mã nguồn. Không gọi mạng.

04/10/2026 (soát từng cổng G7): tiền đề G0–G6 nay là kết quả CHẤM SỐNG truyền vào (`tien_de`) — «có checkpoint» không
còn đủ; ca PASS cần đầu ra G6 đối chiếu được (`ket_qua_g6`), bản thảo hết ô trống (bộ quét chung của G8) và xác nhận
đọc lại gắn DẤU bản thảo. Đồ gá dưới đây dựng đúng các điều đó.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cong_song as CS  # noqa: E402
import g7_quality_gate as G7Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import run_g7_auto as G7  # noqa: E402

_CONG = ("G0", "G1", "G2", "G3", "G4", "G5", "G6")


def _td(**muc) -> dict:
    """Tiền đề chấm sống G0–G6: mặc định PASS; `_td(G1="BLOCK")` đè từng cổng."""
    return {g: {"status": muc.get(g, "PASS"), "evidence": f"{g}={muc.get(g, 'PASS')}"} for g in _CONG}


_KQ_DAT = {"status": "PASS", "evidence": "giả lập: G6_analysis_summary.json sau khoá dữ liệu; N khớp bản thảo"}

# ════════════════════════════════════════════════════════════════════════════
# Fixture
# ════════════════════════════════════════════════════════════════════════════

_KHAI_BAO = (
    '**Xung đột lợi ích:** Các tác giả không có xung đột lợi ích.\n'
    '**Tài trợ:** Không nhận tài trợ.\n'
    '**Công cụ AI:** Có dùng công cụ AI hỗ trợ soạn khung; tác giả chịu trách nhiệm toàn bộ nội dung.\n'
    '**Đóng góp tác giả:** Tác giả A: ý tưởng, phân tích, viết bản thảo.\n'
    '**Tính có sẵn dữ liệu:** Dữ liệu đã khử định danh chia sẻ theo yêu cầu hợp lý.\n'
)


def _manuscript(*, with_results: bool = False, extra: str = "") -> str:
    """Bản thảo A8 tối thiểu — đủ mục IMRAD mà g7_quality_gate yêu cầu."""
    results_block = (
        "Trong 320 người tham gia, tỷ lệ biến cố là 12,4% so với 18,9% "
        "(HR 0,64; 95%CI 0,45-0,91; p = 0,013).\n"
        if with_results else
        "[CẦN KẾT QUẢ THẬT — Bảng 2 kết cục chính]\n"
        "[CẦN KẾT QUẢ THẬT — Bảng 1 đặc điểm nền]\n"
    )
    return (
        "# BẢN THẢO DRAFT\n\n"
        # SỬA 2026-07-30 (G7-F1): fixture trước chỉ có 1 lần chữ "DRAFT" — sau khi
        # g7_quality_gate.py chấm lại guardrail_g7() THẬT trên text này (thay vì tin
        # checkpoint cache), R4 (đòi ≥2 lần "DRAFT") sẽ fail thật. Thêm dòng trạng
        # thái thứ hai, đúng văn phong template thật (vd G4/G5 luôn có ≥2 nhãn DRAFT).
        "**Trạng thái:** DRAFT — chưa nộp tạp chí.\n\n"
        "## TÓM TẮT\nNền tảng, mục tiêu, thiết kế.\n\n"
        "## I. GIỚI THIỆU\nBối cảnh nghiên cứu.\n\n"
        "## II. PHƯƠNG PHÁP\n"
        "**§5 Cỡ mẫu:** Cỡ mẫu được tính theo công thức log-rank, N = 320.\n"
        + ("**§7 Đạo đức và đăng ký:** Nghiên cứu được Hội đồng Đạo đức phê duyệt (IRB-2026-001).\n\n"
           if with_results else "**§7 Đạo đức và đăng ký:** [CẦN — chưa có phê duyệt đạo đức thật]\n\n") +
        "## III. KẾT QUẢ\n" + results_block + "\n"
        "## IV. BÀN LUẬN\nBàn luận.\n\n"
        "## V. KẾT LUẬN\nKết luận.\n\n"
        # 13/12/2026: G7-HUMAN-02 đòi năm khai báo ICMJE NGAY TRONG bản thảo — bản thảo «đủ điều kiện» phải có mục này.
        "## KHAI BÁO\n" + _KHAI_BAO + "\n"
        "## TÀI LIỆU THAM KHẢO\n1. Nguyen A. PMID: 30000001\n"
        + extra
        + "\nCần bác sĩ kiểm chứng.\n"
    )


def _cps(**over) -> dict:
    """Bộ checkpoint G0–G7 đầy đủ, không cổng nào bị chặn."""
    base = {
        "G0": {"gate": "G0", "topic": "x"},
        "G1": {"gate": "G1", "design": {"internal_code": "cohort"}},
        "G2": {"gate": "G2", "g2_irb_number": "IRB-2026-001",
               "g2_registration": "NCT01234567"},
        "G3": {"gate": "G3", "n_adjusted": 320},
        "G4": {"gate": "G4", "g4_status": "LOCKED", "g4_lock_date": "2026-05-01"},
        "G5": {"gate": "G5"},
        "G6": {"gate": "G6"},
        "G7": {"gate": "G7", "guardrail": {"status": "✅ PASS", "errors": []}},
    }
    base.update(over)
    return base


def _meta_confirmed(ban_thao: str | None = None) -> dict:
    """study_meta.json với gate_params.G7 đã được tác giả chốt đủ — `ban_thao`: xác nhận gắn DẤU đúng bản này."""
    meta = {
        "irb_approved": True,
        "sap_lock_date": "2026-05-01",
        "data_lock_date": "2026-06-01",
        "results_final": True,
        "gate_params": {
            "G7": {
                "title": "Hiệu quả dapagliflozin ở bệnh nhân suy tim EF bảo tồn",
                "authors": "Nguyễn Văn A (BV Quân y 175, ORCID 0000-0002-1825-0097)",
                "target_journal": "Tạp chí Y học Việt Nam",
                "author_contributions": "A: thiết kế, phân tích, viết bản thảo",
                "coi_declared": "Không có xung đột lợi ích",
                "funding_declared": "Đề tài cấp cơ sở, mã số 2026-01",
                "data_sharing_statement": "Dữ liệu khử định danh cung cấp theo yêu cầu hợp lý",
                "ai_use_declared": "Dùng EBM Copilot hỗ trợ dựng khung bản thảo; "
                                   "AI không phải tác giả (ICMJE)",
                "manuscript_reviewed_confirmed": True,
                "reviewed_by_role": "PI",
                "reviewed_at": "2026-07-28T10:00:00",
            }
        },
    }
    if ban_thao is not None:
        meta["gate_params"]["G7"]["dau_van_tay_chot"] = CS.dau_van_tay(ban_thao.replace("\r\n", "\n"))
    return meta


# ════════════════════════════════════════════════════════════════════════════
# 1. LỖI TRUNG TÂM — bản thảo trên nền rỗng
# ════════════════════════════════════════════════════════════════════════════

def test_chan_khi_thieu_thiet_ke_G1():
    """Không có G1 thì run_g7_auto rơi về design_code='cohort' → chọn chuẩn báo cáo
    STROBE cho MỌI đề tài, kể cả RCT. Đó là sai nhìn thấy được từ trang đầu bản thảo."""
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(),
        checkpoints=_cps(G1={}),
        meta={}, tien_de=_td(G1="BLOCK"),
    )
    assert report["status"] == G7Q.STATUS_BLOCKED
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-01")
    assert row["status"] == "BLOCK"


def test_canh_bao_khi_thieu_G0_G2_G3_G4():
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(),
        checkpoints=_cps(G2={}, G3={}),
        meta={}, tien_de=_td(G2="REVIEW", G3="REVIEW"),
    )
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-02")
    assert row["status"] == "REVIEW"
    assert "G2" in row["evidence"] and "G3" in row["evidence"]


def test_khong_pass_khi_chua_co_ket_qua_that():
    """Bản thảo còn ô [CẦN KẾT QUẢ THẬT] thì không bao giờ được PASS."""
    meta = _meta_confirmed()
    meta["results_final"] = False
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(with_results=False),
        checkpoints=_cps(), meta=meta, citation_verification_ok=True,
    )
    assert report["status"] == G7Q.STATUS_DRAFT_READY
    assert report["placeholder_counts"]["results"] > 0


def test_pass_khi_du_dieu_kien():
    """Đường PASS phải ĐẠT ĐƯỢC — cổng không bao giờ qua nổi cũng vô dụng như cổng
    luôn qua."""
    text = _manuscript(with_results=True)
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text,
        checkpoints=_cps(), meta=_meta_confirmed(text),
        citation_verification_ok=True, tien_de=_td(), ket_qua_g6=_KQ_DAT,
    )
    assert report["status"] == G7Q.STATUS_CONFIRMED, report["pending_actions"]
    assert report["pending_actions"] == []


# ════════════════════════════════════════════════════════════════════════════
# 2. KHẲNG ĐỊNH VỀ VIỆC CHƯA LÀM — lớp phòng thủ cuối trước khi ra ngoài
# ════════════════════════════════════════════════════════════════════════════

def test_chan_khang_dinh_da_duoc_hoi_dong_dao_duc_phe_duyet():
    """Chạy thử thật cho thấy bản thảo in nguyên "Nghiên cứu được Hội đồng Đạo đức
    phê duyệt … Mọi người tham gia ký ICF … Thực hiện theo Helsinki" cho một đề tài
    chưa hề nộp Hội đồng. Nếu bác sĩ về sau chỉ điền số IRB mà không đọc lại cả
    đoạn, bản thảo gửi tạp chí khẳng định đã làm việc chưa hề làm."""
    text = _manuscript().replace(
        "**§7 Đạo đức và đăng ký:** [CẦN — chưa có phê duyệt đạo đức thật]",
        "**§7 Đạo đức:** Nghiên cứu được Hội đồng Đạo đức phê duyệt.",
    )
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text, checkpoints=_cps(G2={}), meta={}, tien_de=_td(G2="REVIEW"),
    )
    assert report["status"] == G7Q.STATUS_BLOCKED
    assert any("Hội đồng Đạo đức" in c for c in report["unsupported_claims"])


def test_khang_dinh_hop_le_khi_co_bang_chung_that():
    """Có G2 thật (số IRB) thì cùng câu đó là hợp lệ — không được cảnh báo oan."""
    text = _manuscript(with_results=True).replace(
        "**§7 Đạo đức và đăng ký:** [CẦN — chưa có phê duyệt đạo đức thật]",
        "**§7 Đạo đức:** Nghiên cứu được Hội đồng Đạo đức phê duyệt (IRB-2026-001).",
    )
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text, checkpoints=_cps(), meta=_meta_confirmed(text),
        citation_verification_ok=True, tien_de=_td(), ket_qua_g6=_KQ_DAT,
    )
    assert report["unsupported_claims"] == []
    assert report["status"] == G7Q.STATUS_CONFIRMED


def test_loi_canh_bao_trong_nhan_CAN_khong_bi_bat_nham():
    """Nhãn [CẦN…] chứa chỉ dẫn "KHÔNG được viết 'nghiên cứu được Hội đồng Đạo đức
    phê duyệt'". Đó là CHỈ DẪN, không phải khẳng định — bản vá đầu tiên của chính
    tôi đã bắt nhầm chính lời cảnh báo này."""
    text = _manuscript().replace(
        "[CẦN — chưa có phê duyệt đạo đức thật]",
        "[CẦN — KHÔNG được viết 'nghiên cứu được Hội đồng Đạo đức phê duyệt' "
        "trước khi việc đó xảy ra thật]",
    )
    claims = G7Q.find_unsupported_claims(text, {"irb_approved": False})
    assert claims == [], f"bắt nhầm chỉ dẫn trong nhãn [CẦN…]: {claims}"


@pytest.mark.parametrize("cau,tin_hieu", [
    ("SAP đã khóa trước khi mở dữ liệu.", "sap_locked"),
    ("Cơ sở dữ liệu đã khóa ngày 01/06/2026.", "db_locked"),
    ("Nghiên cứu đã được đăng ký tại ClinicalTrials.gov.", "registered"),
])
def test_chan_cac_khang_dinh_khac(cau, tin_hieu):
    claims = G7Q.find_unsupported_claims(cau, {tin_hieu: False})
    assert claims, f"không bắt được khẳng định: {cau}"
    assert G7Q.find_unsupported_claims(cau, {tin_hieu: True}) == []


# ════════════════════════════════════════════════════════════════════════════
# 3. ĐẾM Ô TRỐNG TRÊN BẢN THẢO THẬT (đọc TỪ ĐĨA)
# ════════════════════════════════════════════════════════════════════════════

def test_dem_o_trong_theo_tung_muc():
    ph = G7Q.count_placeholders(_manuscript())
    assert ph["results"] == 2
    assert ph["results_section"] >= 2
    assert ph["total"] >= 3


def test_evaluate_study_doc_ban_thao_TU_DIA(tmp_path, monkeypatch):
    """Điểm khác cốt lõi của G7: bác sĩ SỬA TAY bản thảo, và lần chấm sau phải
    phản ánh bản đã sửa — không phải bản khung do công cụ sinh ra.

    04/10/2026: tiền đề/kết quả G6/A12 nay chấm SỐNG — thư mục tạm không phải chuỗi thật nên giả lập ba phép đó là
    đạt; test này chỉ khoá việc ĐỌC TỪ ĐĨA. 30/11/2026: chống «spin» (G7-AUTO-10) đọc bản diễn giải G6.5 của chuỗi thật
    — giả lập đạt như ba phép trên; hành vi của nó khoá ở test_g7_chong_spin_20261130 + chuỗi test_g7_hoan_thien."""
    import run_g10_assemble as G10
    monkeypatch.setattr(G7Q, "tien_de_song", lambda *a, **k: _td())
    monkeypatch.setattr(G7Q, "doi_chieu_ket_qua_g6", lambda *a, **k: dict(_KQ_DAT))
    monkeypatch.setattr(G10, "citation_verification_ok", lambda *a, **k: (True, "giả lập: A12 + receipt sạch"))
    monkeypatch.setattr(G7Q, "cham_chong_spin", lambda *a, **k: {
        "status": "PASS", "evidence": "giả lập: Tóm tắt/Kết luận nêu đúng kết cục chính"})
    # 08/12/2026: K18 chế độ nộp (G7-AUTO-04) giả lập đạt như các phép trên — hành vi khoá ở test_g7_k18_nop_20261208 +
    # ca đầu–cuối 8 thiết kế của test_g7_hoan_thien.
    monkeypatch.setattr(G7Q, "cham_k18_nop", lambda *a, **k: {"tom_tat": {"STROBE 2007": {"dat": 30}}, "vi_pham": []})
    study = "T-G7"
    d = tmp_path / study
    d.mkdir(parents=True)
    for gate, cp in _cps().items():
        (d / f"{gate}_checkpoint.json").write_text(
            json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(
        json.dumps(_meta_confirmed(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"A12_CITATION_VERIFICATION_{study}.md").write_text(
        "Đã xác minh 10/10 PMID.", encoding="utf-8", newline="\n")
    # 29/12/2026: G7-AUTO-06 so từng cụm số với kết quả G6 trên đĩa — đề tài có kết quả thì phải có tệp kết quả ấy
    (d / "G6_analysis_summary.json").write_text(
        json.dumps({"survival": {"adjusted": {"HR": 0.6412, "CI_95": [0.4523, 0.9088], "p": 0.0127}}}),
        encoding="utf-8", newline="\n")
    md = d / f"G7_A8_MANUSCRIPT_{study}.md"

    # Lần 1 — bản khung, còn ô [CẦN KẾT QUẢ THẬT]
    md.write_text(_manuscript(with_results=False), encoding="utf-8", newline="\n")
    r1 = G7Q.evaluate_study(study, d)
    assert r1["status"] == G7Q.STATUS_DRAFT_READY
    assert r1["placeholder_counts"]["results"] > 0

    # Lần 2 — bác sĩ đã điền kết quả thật vào CHÍNH file đó (và xác nhận gắn dấu ĐÚNG bản này)
    ban2 = _manuscript(with_results=True)
    md.write_text(ban2, encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(
        json.dumps(_meta_confirmed(ban2), ensure_ascii=False), encoding="utf-8", newline="\n")
    r2 = G7Q.evaluate_study(study, d)
    assert r2["status"] == G7Q.STATUS_CONFIRMED, r2["pending_actions"]
    assert r2["placeholder_counts"]["results"] == 0
    assert (d / "G7_QUALITY_REPORT.md").exists()


def test_evaluate_study_khong_tin_guardrail_cache_khi_ban_thao_bi_chen_PII_va_so_lieu_bia(
    tmp_path,
):
    """Hồi quy G7-F1 (audit toàn diện G0-G10, HIGH, FABRICATION_RISK): trước vá
    này, evaluate_study() KHÔNG chạy lại guardrail_g7() trên bản thảo hiện tại
    trên đĩa — nó tin thẳng giá trị guardrail ĐÃ CACHE từ lần sinh khung ban
    đầu. Kịch bản: checkpoint cache nói "✅ PASS", nhưng SAU ĐÓ ai đó chèn CMND
    (PII) + số liệu HR/CI/p hardcoded (không kèm [CẦN KẾT QUẢ THẬT]) thẳng vào
    file .md — đúng loại nội dung guardrail_g7() (R1/R5) được thiết kế để chặn.
    G7 tự nhận là "lớp phòng thủ cuối cùng trước khi bản thảo rời hệ thống" nên
    PHẢI bắt được kịch bản này khi chấm lại, không được tin cache cũ."""
    study = "T-G7-FABRICATED"
    d = tmp_path / study
    d.mkdir(parents=True)
    for gate, cp in _cps().items():
        (d / f"{gate}_checkpoint.json").write_text(
            json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(
        json.dumps(_meta_confirmed(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"A12_CITATION_VERIFICATION_{study}.md").write_text(
        "Đã xác minh 10/10 PMID.", encoding="utf-8", newline="\n")

    # Checkpoint CACHE nói guardrail đã "✅ PASS" từ lần sinh khung ban đầu —
    # cùng giá trị _cps() vẫn dùng cho các test khác trong file này.
    fabricated = (
        "# BẢN THẢO DRAFT\n\n**Trạng thái:** DRAFT — chưa nộp tạp chí.\n\n"
        "## TÓM TẮT\nBệnh nhân có CMND 123456789012 tham gia nghiên cứu.\n\n"
        "## III. KẾT QUẢ\nHR = 1.45 (95%CI 1.02-2.01), p = 0.03.\n\n"
        "Cần bác sĩ kiểm chứng.\n"
    )
    md = d / f"G7_A8_MANUSCRIPT_{study}.md"
    md.write_text(fabricated, encoding="utf-8", newline="\n")

    report = G7Q.evaluate_study(study, d, write=False)
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-00")
    assert row["status"] == "BLOCK", row
    assert report["status"] == G7Q.STATUS_BLOCKED, report


# ════════════════════════════════════════════════════════════════════════════
# 4. GUARDRAIL R6 — quy tắc từng có logic NGƯỢC
# ════════════════════════════════════════════════════════════════════════════

def test_r6_khong_con_phat_ban_thao_da_hoan_thien():
    """Quy tắc cũ: "can_total >= 15 → PASS, ngược lại → LỖI ĐỎ". Nghĩa là bản thảo
    ĐÃ HOÀN THIỆN (bác sĩ điền hết, sẵn sàng nộp) bị chính guardrail CHẶN vì "chỉ 3
    trường [CẦN...]". Một quy tắc liêm chính không được phạt việc hoàn thành."""
    hoan_thien = _manuscript(with_results=True)
    errors, warnings = G7.guardrail_g7(hoan_thien)
    assert not any("R6" in e for e in errors), \
        f"guardrail vẫn chặn bản thảo đã hoàn thiện: {errors}"
    assert any("R6" in w for w in warnings)


def test_r6_van_canh_bao_khi_co_so_lieu_ma_khong_qua_G6():
    """Mục Kết quả có số liệu và không còn ô [CẦN KẾT QUẢ THẬT] → phải nêu để
    g7_quality_gate đối chiếu với G6/results_final."""
    _, warnings = G7.guardrail_g7(_manuscript(with_results=True))
    assert any("đối chiếu" in w for w in warnings)


# ════════════════════════════════════════════════════════════════════════════
# 5. HỢP ĐỒNG gate_params.G7
# ════════════════════════════════════════════════════════════════════════════

def test_gate_params_co_khoi_G7():
    skel = GC._GATE_PARAMS_SKELETON
    assert "G7" in skel
    for key in ("title", "authors", "target_journal", "author_contributions",
                "coi_declared", "funding_declared", "data_sharing_statement",
                "ai_use_declared", "manuscript_reviewed_confirmed",
                "reviewed_by_role", "reviewed_at"):
        assert key in skel["G7"], f"skeleton G7 thiếu {key}"
    assert skel["G7"]["manuscript_reviewed_confirmed"] is False, \
        "hệ KHÔNG được tự bật cờ đã-đọc-lại"


def test_ensure_study_meta_tao_khoi_G7(tmp_path):
    GC.ensure_study_meta(tmp_path, seed={"topic": "x"})
    meta = json.loads((tmp_path / "study_meta.json").read_text(encoding="utf-8"))
    assert "G7" in meta["gate_params"]
    assert meta["gate_params"]["G7"]["manuscript_reviewed_confirmed"] is False


def test_thieu_khai_bao_ICMJE_khong_duoc_pass():
    # Mọi điều kiện khác ĐẠT (tiền đề sống, kết quả G6, dấu bản thảo) — chỉ thiếu đúng một khai báo ICMJE.
    text = _manuscript(with_results=True)
    meta = _meta_confirmed(text)
    del meta["gate_params"]["G7"]["coi_declared"]
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text,
        checkpoints=_cps(), meta=meta, citation_verification_ok=True, tien_de=_td(), ket_qua_g6=_KQ_DAT,
    )
    assert report["status"] == G7Q.STATUS_DRAFT_READY
    row = next(r for r in report["human_criteria"] if r["id"] == "G7-HUMAN-02")
    assert row["status"] == "REVIEW" and "Xung đột lợi ích" in row["evidence"]


def test_chua_doc_lai_toan_van_khong_duoc_pass():
    text = _manuscript(with_results=True)
    meta = _meta_confirmed(text)
    meta["gate_params"]["G7"]["manuscript_reviewed_confirmed"] = False
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text,
        checkpoints=_cps(), meta=meta, citation_verification_ok=True, tien_de=_td(), ket_qua_g6=_KQ_DAT,
    )
    assert report["status"] == G7Q.STATUS_DRAFT_READY
    row = next(r for r in report["human_criteria"] if r["id"] == "G7-HUMAN-04")
    assert row["status"] == "REVIEW"


def test_thieu_A12_kiem_chung_trich_dan_khong_duoc_pass():
    text = _manuscript(with_results=True)
    report = G7Q.evaluate_g7_quality(
        manuscript_text=text,
        checkpoints=_cps(), meta=_meta_confirmed(text),
        citation_verification_ok=None, tien_de=_td(), ket_qua_g6=_KQ_DAT,
    )
    assert report["status"] == G7Q.STATUS_DRAFT_READY
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-07")
    assert row["status"] == "REVIEW"


# ════════════════════════════════════════════════════════════════════════════
# 6. BÁO CÁO
# ════════════════════════════════════════════════════════════════════════════

def test_write_quality_report_sinh_ca_json_va_markdown(tmp_path):
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(), checkpoints=_cps(), meta={})
    md = G7Q.write_quality_report("S", tmp_path, report)
    text = md.read_text(encoding="utf-8")
    assert (tmp_path / "G7_QUALITY_REPORT.json").exists()
    assert "Cần bác sĩ kiểm chứng" in text
    assert "Giới hạn phán định" in text
    assert "G7-AUTO-00" in text and "G7-HUMAN-01" in text
    data = json.loads((tmp_path / "G7_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    assert data["contract_version"] == G7Q.QUALITY_CONTRACT_VERSION


def test_scope_statement_khong_overclaim():
    """PASS_G7_CONFIRMED không được đọc thành 'bản thảo tốt/đáng đăng'."""
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(with_results=True),
        checkpoints=_cps(), meta=_meta_confirmed(), citation_verification_ok=True)
    scope = report["scope_statement"]
    assert "KHÔNG có nghĩa bản thảo tốt" in scope
    assert "G8" in scope


# ════════════════════════════════════════════════════════════════════════════
# 7. G7-AUTO-06 — generate_manuscript() không còn khẳng định trần IRB/SAP-locked
# ════════════════════════════════════════════════════════════════════════════
# Hồi quy audit tautology vòng 2 (2026-07-31): _manuscript() ở đầu file là
# fixture VIẾT TAY, không đi qua generate_manuscript() thật — nên các test ở
# mục 2 không phủ được lỗi 2 câu khẳng định trần TỪNG in cứng ngay trong hàm
# sinh bản thảo (Discussion §4 "SAP khóa trước khi xem dữ liệu" và Khai báo
# "Tính có sẵn dữ liệu" khẳng định đã được IRB phê duyệt), bất kể g4_status/
# irb_number truyền vào là gì. Test dưới đây gọi THẲNG generate_manuscript().

def _sinh_ban_thao_that(**over) -> str:
    args = dict(
        study="TEST-G7-AUTO06", topic="Test topic", n_sr=1, n_rct=2, n_guideline=0,
        research_gaps=["gap 1"], pmids=["12345678"], pmid_meta={},
        design_code="rct", design_primary="RCT", reporting_std="CONSORT 2025",
        irb_number="[CẦN SỐ IRB THẬT]", icf_version="1.0", registration="[CẦN]",
        n_total=0, n_adjusted=0, alpha=0.05, power=0.8,
        effect_val=None, effect_type="", formula_used="",
        g4_status="PENDING", g4_lock_date=None, target_journal="", word_limit=3000,
        run_date="2026-07-31",
    )
    args.update(over)
    return G7.generate_manuscript(**args)


def test_khong_khang_dinh_IRB_khi_chua_co_so_that():
    # "đã được IRB phê duyệt" vẫn xuất hiện trong CHÍNH câu cảnh báo "KHÔNG viết
    # ...", nên không thể assert vắng mặt bằng substring — kiểm câu khẳng định
    # THẬT (lead-in riêng của nhánh true) không xuất hiện.
    text = _sinh_ban_thao_that(irb_number="[CẦN SỐ IRB THẬT]")
    assert "Dữ liệu nghiên cứu (đã khử định danh) có thể cung cấp" not in text
    assert "CHƯA có phê duyệt đạo đức thật" in text


def test_khang_dinh_IRB_khi_da_co_so_that():
    text = _sinh_ban_thao_that(irb_number="1234/QĐ-HĐĐĐ-BVQY175-2026")
    # 22/11/2026: câu khẳng định nằm ở Phương pháp §7 (câu «tính có sẵn dữ liệu … đã được IRB phê duyệt» không ai khai
    # nay là ô [CẦN] — luật liêm chính, không câu chung chung)
    assert "Nghiên cứu được Hội đồng Đạo đức phê duyệt (số: 1234/QĐ-HĐĐĐ-BVQY175-2026" in text
    assert "CHƯA có phê duyệt đạo đức thật" not in text


def test_khong_khang_dinh_SAP_khoa_khi_G4_chua_LOCKED():
    # Cùng lý do như test IRB ở trên — "SAP khóa trước khi xem dữ liệu" vẫn
    # xuất hiện trong câu cảnh báo "KHÔNG viết ...". Kiểm cụm chỉ có ở nhánh
    # true (khẳng định đã giảm sai lệch) không xuất hiện.
    text = _sinh_ban_thao_that(g4_status="PENDING", g4_lock_date=None)
    assert "chọn phép phân tích sau khi thấy số liệu" not in text
    assert "SAP CHƯA khóa (G4 hiện PENDING)" in text


def test_khang_dinh_SAP_khoa_khi_G4_da_LOCKED():
    text = _sinh_ban_thao_that(g4_status="LOCKED", g4_lock_date="2026-05-01")
    assert "SAP khoá trước khi xem dữ liệu (G4, khoá 2026-05-01)" in text
    assert "SAP CHƯA khóa" not in text


# ════════════════════════════════════════════════════════════════════════════
# 8. G7-AUTO-01b — dùng giá trị SỐNG, không tin cache đóng băng
# ════════════════════════════════════════════════════════════════════════════

def test_auto01b_uu_tien_gia_tri_song_khi_cache_cu_con_canh_bao():
    """checkpoint cache còn ghi cảnh báo lệch thiết kế từ lần sinh trước, nhưng
    caller đã tính SỐNG và không còn lệch (đã chạy lại G1/G2 khớp nhau) — phải
    tin giá trị sống, không được BLOCK theo cache cũ."""
    cps = _cps()
    cps["G7"] = dict(cps["G7"], design_drift_warning="G1=rct nhưng G2=cohort (CŨ)")
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(with_results=True),
        checkpoints=cps, meta=_meta_confirmed(),
        citation_verification_ok=True,
        design_drift_warning=None,  # giá trị SỐNG: không còn lệch
    )
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-01b")
    assert row["status"] == "PASS", row


def test_auto01b_khong_truyen_thi_roi_ve_cache_cu_de_tuong_thich_nguoc():
    """Không truyền design_drift_warning (caller cũ, ví dụ test khác trong chính
    file này) → vẫn đọc checkpoint cache như trước, giữ tương thích ngược."""
    cps = _cps()
    cps["G7"] = dict(cps["G7"], design_drift_warning="G1=rct nhưng G2=cohort")
    report = G7Q.evaluate_g7_quality(
        manuscript_text=_manuscript(with_results=True),
        checkpoints=cps, meta=_meta_confirmed(),
        citation_verification_ok=True,
    )
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-01b")
    assert row["status"] == "BLOCK", row


def test_evaluate_study_tinh_design_drift_song_tu_G1_G2_tren_dia(tmp_path):
    """Test tích hợp: evaluate_study() phải tự gọi GC.resolve_design_code() trên
    checkpoint HIỆN TẠI trên đĩa, không tin g7cp["design_drift_warning"] đóng
    băng. Dựng G1=rct/G2 không ghi design rõ (khớp) + checkpoint G7 cache cố
    tình mang cảnh báo lệch CŨ → phải PASS theo trạng thái sống hiện tại."""
    study = "T-G7-DRIFT-LIVE"
    d = tmp_path / study
    d.mkdir(parents=True)
    cps = _cps()
    cps["G7"] = dict(cps["G7"], design_drift_warning="cảnh báo lệch CŨ, đã hết hạn")
    for gate, cp in cps.items():
        (d / f"{gate}_checkpoint.json").write_text(
            json.dumps(cp, ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / "study_meta.json").write_text(
        json.dumps(_meta_confirmed(), ensure_ascii=False), encoding="utf-8", newline="\n")
    (d / f"A12_CITATION_VERIFICATION_{study}.md").write_text(
        "Đã xác minh 10/10 PMID.", encoding="utf-8", newline="\n")
    (d / f"G7_A8_MANUSCRIPT_{study}.md").write_text(
        _manuscript(with_results=True), encoding="utf-8", newline="\n")

    report = G7Q.evaluate_study(study, d, write=False)
    row = next(r for r in report["automatic_criteria"] if r["id"] == "G7-AUTO-01b")
    assert row["status"] == "PASS", row


# ════════════════════════════════════════════════════════════════════════════
# 9. guardrail_g7() R1 — cửa sổ ngữ cảnh hành chính, không bắt nhầm mã IRB/QĐ
# ════════════════════════════════════════════════════════════════════════════

def test_R1_khong_bat_nham_so_IRB_thuan_so_co_ngu_canh():
    text = _manuscript().replace(
        "**§7 Đạo đức và đăng ký:** [CẦN — chưa có phê duyệt đạo đức thật]",
        "**§7 Đạo đức và đăng ký:** IRB số 1234567890 đã phê duyệt đề cương.",
    )
    errors, _ = G7.guardrail_g7(text)
    assert not any("R1" in e for e in errors), errors


def test_R1_van_bat_chuoi_so_9_12_chu_so_khong_co_ngu_canh_hanh_chinh():
    text = _manuscript() + "\nMã liên hệ trực tiếp: 987654321012.\n"
    errors, _ = G7.guardrail_g7(text)
    assert any("R1" in e for e in errors), errors


def test_R1_khong_bat_nham_ma_dang_ky_NCT_lan_can_9_12_so():
    text = _manuscript().replace(
        "**§7 Đạo đức và đăng ký:** [CẦN — chưa có phê duyệt đạo đức thật]",
        "**§7 Đạo đức và đăng ký:** Đăng ký tại 123456789 (protocol nội bộ).",
    )
    errors, _ = G7.guardrail_g7(text)
    assert not any("R1" in e for e in errors), errors
