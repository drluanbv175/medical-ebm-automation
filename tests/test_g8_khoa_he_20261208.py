"""Khoá hệ cổng G8 (08/12/2026) — lỗi thật đã sửa + test nhắm từng dòng quyết định mà bộ test cũ không phát hiện.

Phần A — G8-AUTO-07/08 coi biến thể thử nghiệm (một nhánh, can thiệp không ngẫu nhiên) là «quan sát»:
ICMJE (trang Clinical Trial Registration, đọc nguyên văn 08/12/2026) định nghĩa thử nghiệm là nghiên cứu phân bổ
TIẾN CỨU người tham gia vào can thiệp «with or without concurrent comparison or control groups»; biến thể
``single_arm`` và ``quasi_experimental`` chạy trên mã chuỗi ``cohort`` nên bản cũ PASS một thử nghiệm CHƯA đăng ký.

Phần B — mỗi test nhắm đúng một đột biến (mã ``G8M-*`` trong ``config/dot_bien_dinh_ky.json``) từng SỐNG SÓT bộ test cũ.
Ngoại tuyến, không gọi mạng. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bien_the_thiet_ke as BTTK  # noqa: E402
import g8_quality_gate as G8Q  # noqa: E402
import test_g8_quality_gate as T  # noqa: E402  — dùng lại fixture chuẩn của bộ chấm G8

DANG_KY_HOP_LE = {
    "registration_id": "NCT01234567",
    "registration_date": "2026-01-10",
    "first_enrolment_date": "2026-02-01",
}


def _meta_bien_the(ma: str, **g8) -> dict:
    meta = T._meta(**g8)
    meta["gate_params"]["G1"] = {"design": "cohort", "bien_the_thiet_ke": {"ma": ma}}
    return meta


# ════════════════════════════════════════════════════════════════════════════
# Phần A — định nghĩa thử nghiệm ICMJE cho biến thể thiết kế
# ════════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("ma_chuoi,khai,bien_the,mong", [
    ("rct", None, "", True),
    ("cohort", None, "single_arm", True),
    ("cohort", None, "quasi_experimental", True),
    ("cohort", False, "single_arm", True),            # lời khai sai không miễn được định nghĩa
    ("cohort", None, "before_after", None),           # máy không đoán — PI phải khai
    ("cohort", None, "interrupted_time_series", None),
    ("cohort", True, "before_after", True),
    ("cohort", False, "before_after", False),
    ("cohort", None, "propensity_weighting", False),
    ("cross_sectional", None, "case_series", False),
    ("cohort", None, "", False),
    ("cohort", True, "", True),
    ("cohort", "true", "", False),                    # chuỗi không phải bool — không tính là khai
    ("cohort", "true", "before_after", None),         # chuỗi «true» không phải lời khai ⇒ vẫn phải khai
])
def test_phan_loai_thu_nghiem_icmje(ma_chuoi, khai, bien_the, mong):
    assert BTTK.la_thu_nghiem_icmje(ma_chuoi, khai, bien_the)[0] is mong


def test_bien_the_trong_so_phan_loai_deu_co_that():
    assert (BTTK.BIEN_THE_THU_NGHIEM_ICMJE | BTTK.BIEN_THE_CAN_KHAI_ICMJE) <= set(BTTK.BIEN_THE)
    assert not BTTK.BIEN_THE_THU_NGHIEM_ICMJE & BTTK.BIEN_THE_CAN_KHAI_ICMJE
    # biến thể chạy trên mã «rct» đã là thử nghiệm qua mã chuỗi — không cần (và không được) lặp ở sổ biến thể
    for ma in BTTK.BIEN_THE_THU_NGHIEM_ICMJE:
        assert "rct" not in BTTK.BIEN_THE[ma]["ma_chuoi"]


@pytest.mark.parametrize("bien_the", ["single_arm", "quasi_experimental"])
def test_bien_the_thu_nghiem_chua_dang_ky_khong_con_pass(bien_the):
    status, problems = G8Q.registration_issues("cohort", {}, {}, bien_the=bien_the)
    assert status == "REVIEW"
    assert "thử nghiệm lâm sàng theo định nghĩa ICMJE" in problems[0]
    assert any("mã đăng ký" in p for p in problems)


@pytest.mark.parametrize("bien_the", ["single_arm", "quasi_experimental"])
def test_bien_the_thu_nghiem_dang_ky_dung_thi_dat(bien_the):
    assert G8Q.registration_issues("cohort", dict(DANG_KY_HOP_LE), {}, bien_the=bien_the) == ("PASS", [])


def test_mot_nhanh_khai_khong_can_thiep_la_mau_thuan():
    status, problems = G8Q.registration_issues(
        "cohort", {**DANG_KY_HOP_LE, "interventional": False}, {}, bien_the="single_arm")
    assert status == "REVIEW" and any("MÂU THUẪN" in p for p in problems)


def test_truoc_sau_chua_khai_thi_khong_im_lang_coi_la_quan_sat():
    status, problems = G8Q.registration_issues("cohort", {}, {}, bien_the="before_after")
    assert status == "REVIEW" and "interventional" in problems[0]
    assert G8Q.data_sharing_issues("cohort", {}, bien_the="before_after")[0] == "REVIEW"
    assert G8Q.registration_issues("cohort", {"interventional": False}, {}, bien_the="before_after")[0] == "PASS"


def test_bien_the_thu_nghiem_thieu_tuyen_bo_chia_se_du_lieu():
    status, problems = G8Q.data_sharing_issues("cohort", {}, bien_the="single_arm")
    assert status == "REVIEW" and any("thiếu tuyên bố" in p for p in problems)


def test_bo_cham_doc_bien_the_tu_gate_params_g1():
    meta = _meta_bien_the("single_arm")
    for khoa in ("interventional", "registration_id", "registration_date", "first_enrolment_date",
                 "data_sharing_statement"):
        meta["gate_params"]["G8"].pop(khoa)
    report = T._evaluate(meta=meta, design_code="cohort")
    assert T._row(report, "G8-AUTO-07")["status"] == "REVIEW"
    assert "single_arm" in T._row(report, "G8-AUTO-07")["evidence"]
    assert T._row(report, "G8-AUTO-08")["status"] == "REVIEW"
    assert report["status"] != G8Q.STATUS_REVIEWED
    # cùng đề tài nhưng KHÔNG khai biến thể ⇒ thuần tập quan sát ⇒ không bắt buộc (hành vi cũ giữ nguyên)
    meta_cu = T._meta()
    for khoa in ("interventional", "registration_id", "registration_date", "first_enrolment_date"):
        meta_cu["gate_params"]["G8"].pop(khoa)
    assert T._row(T._evaluate(meta=meta_cu, design_code="cohort"), "G8-AUTO-07")["status"] == "PASS"


# ════════════════════════════════════════════════════════════════════════════
# Phần B — dòng quyết định từng sống sót đột biến (mã G8M-* trong config/dot_bien_dinh_ky.json)
# ════════════════════════════════════════════════════════════════════════════


def test_g8m_a01_thieu_goi_a9_thi_chan():
    """G8M-A01: không có gói tiền nộp A9 ⇒ G8-AUTO-01 CHẶN (không có gì để bình duyệt)."""
    report = T._evaluate(presubmission_text="")
    assert T._row(report, "G8-AUTO-01")["status"] == "BLOCK"
    assert report["status"] == G8Q.STATUS_BLOCKED


def test_g8m_a02_thieu_ban_thao_thi_ra_soat_khong_xanh_gia():
    """G8M-A02: chưa có bản thảo G7 ⇒ G8-AUTO-02 REVIEW — mọi kiểm nội dung khác đều chạy trên chuỗi rỗng."""
    report = T._evaluate(manuscript_text="")
    assert T._row(report, "G8-AUTO-02")["status"] == "REVIEW"
    assert report["status"] != G8Q.STATUS_REVIEWED


def test_g8m_a04_duoi_quet_ca_phan_duoi_sau_phu_luc():
    """G8M-A04-DUOI: phần ĐUÔI sau đường kẻ cuối nằm SAU phụ lục nội bộ vẫn gửi tạp chí ⇒ phải quét."""
    ban_thao = (T.CLEAN_MANUSCRIPT + "\n## PHỤ LỤC\nBảng tự kiểm chuẩn báo cáo.\n\n---\n"
                "Đoạn cuối: sinh lại bằng run_g8_auto.py trước khi nộp.\n")
    assert any("tên file pipeline" in v or "run_g8_auto" in v for v in G8Q.scan_internal_traces(ban_thao))
    # phụ lục nội bộ KHÔNG có đường kẻ đuôi thì vẫn không bị tính là sót (quy ước cũ giữ nguyên)
    assert G8Q.scan_internal_traces(T.CLEAN_MANUSCRIPT + "\n## PHỤ LỤC\nChạy run_g8_auto.py.\n") == []


def test_g8m_a04_checklist_nhac_checklist_noi_bo_trong_than_bai():
    """G8M-A04-CHECKLIST: thân bài nhắc «checklist nội bộ» ⇒ vệt công cụ nội bộ (doctrine binh-duyet Lăng kính 3)."""
    ban_thao = T.CLEAN_MANUSCRIPT.replace(
        "## Kết quả", "Dữ liệu được đối chiếu theo checklist nội bộ của nhóm.\n\n## Kết quả")
    assert any("checklist nội bộ" in v for v in G8Q.scan_internal_traces(ban_thao))
    assert G8Q.scan_internal_traces(T.CLEAN_MANUSCRIPT) == []


def test_g8m_a05_sap_rong_khong_rut_duoc_ket_cuc_chinh_thi_ra_soat_khong_chan_oan():
    """G8M-A05-SAP-RONG: SAP không có dòng «Kết cục chính:» ⇒ REVIEW «kiểm tay SAP» — không CHẶN oan là «chọn lọc»."""
    status, bang_chung = G8Q.primary_outcome_consistency(
        "# SAP\nPhân tích hồi quy logistic đa biến.\n", T.CLEAN_MANUSCRIPT,
        "tử vong do mọi nguyên nhân trong 12 tháng")
    assert status == "REVIEW" and "kiểm tay SAP" in bang_chung


def test_g8m_a05_dinh_tinh_neo_cau_hoi_nghien_cuu():
    """G8M-A05-DINH-TINH: bài định tính (COREQ/SRQR) nêu điều định trước bằng «câu hỏi nghiên cứu» ⇒ đối chiếu được."""
    sap = "# Kế hoạch phân tích\nKết cục chính: trải nghiệm chăm sóc của người bệnh\n"
    ban_thao = ("# Bản thảo\n\n## Phương pháp\nCâu hỏi nghiên cứu: trải nghiệm chăm sóc của người bệnh ngoại trú "
                "diễn ra như thế nào.\n")
    khai = "trải nghiệm chăm sóc của người bệnh"
    assert G8Q.primary_outcome_consistency(sap, ban_thao, khai, design_code="qualitative")[0] == "PASS"
    # thiết kế định lượng không được hưởng neo mở rộng — vẫn đòi câu «kết cục chính»
    assert G8Q.primary_outcome_consistency(sap, ban_thao, khai, design_code="cohort")[0] == "REVIEW"


def test_g8m_a05_ma_bien_trong_ngoac_khong_lam_lech_ket_cuc():
    """22/12/2026 (diễn tập trọn chuỗi BTM): G1/G8 khai «… (biến XN_DU)», bản thảo nêu đúng kết cục mà không mang tên
    trường ⇒ PASS; kết cục KHÁC kèm cùng mã biến vẫn bị bắt."""
    sap = "# SAP\n- **Kết cục chính:** Được xét nghiệm đủ trong cửa sổ 12 tháng — biến `xn_du`\n"
    ban_thao = "## Phương pháp\nKết cục chính: Được xét nghiệm đủ trong cửa sổ 12 tháng, có hoặc không.\n"
    khai = "Được xét nghiệm đủ trong cửa sổ 12 tháng (biến XN_DU)"
    st, bc = G8Q.primary_outcome_consistency(sap, ban_thao, khai)
    assert st == "PASS", bc
    assert G8Q.primary_outcome_consistency(sap, ban_thao, "Được kê đơn đủ trong 12 tháng (biến XN_DU)")[0] != "PASS"
    # ngoặc mang NỘI DUNG (không phải mã biến) vẫn được so
    assert G8Q.primary_outcome_consistency(sap, ban_thao, khai.replace("(biến XN_DU)", "(tính tại nhà)"))[0] != "PASS"


def test_g8m_a05_khong_cau_chan_doan_dung_khi_ban_thao_khong_neu_ket_cuc_chinh():
    """G8M-A05-KHONG-CAU: bản thảo có nhắc kết cục nhưng KHÔNG câu nào gọi nó là «kết cục chính» ⇒ REVIEW đúng chẩn
    đoán (thiếu câu nêu kết cục chính) — không nhầm sang «câu kết cục chính không chứa kết cục định trước»."""
    ban_thao = "# Bản thảo\n\n## Kết quả\nTử vong do mọi nguyên nhân trong 12 tháng là 8%.\n"
    status, bang_chung = G8Q.primary_outcome_consistency(
        T.SAP_TEXT, ban_thao, "tử vong do mọi nguyên nhân trong 12 tháng")
    assert status == "REVIEW" and "không có câu nào" in bang_chung


_AI_DU = {"ai_use_declared": True, "ai_tools": "Claude (Anthropic)", "ai_purpose": "hiệu đính ngôn ngữ",
          "ai_declared_in_cover_letter": True}


def test_g8m_a06_muc_dich_khai_dung_ai_phai_neu_muc_dich():
    """G8M-A06-MUC-DICH: ICMJE V.A — khai có dùng AI phải nêu MỤC ĐÍCH sử dụng."""
    assert G8Q.ai_disclosure_issues(T.CLEAN_MANUSCRIPT, _AI_DU) == []
    issues = G8Q.ai_disclosure_issues(T.CLEAN_MANUSCRIPT, {**_AI_DU, "ai_purpose": ""})
    assert any("MỤC ĐÍCH" in i for i in issues)


def test_g8m_a06_ban_thao_khai_dung_ai_phai_khai_ca_trong_ban_thao():
    """G8M-A06-BAN-THAO: ICMJE đòi khai AI ở CẢ cover letter lẫn chính bản thảo."""
    ban_thao = T.CLEAN_MANUSCRIPT.replace(
        "Nhóm nghiên cứu có sử dụng công cụ trí tuệ nhân tạo để hiệu đính ngôn ngữ.\n", "")
    assert any("BẢN THẢO" in i for i in G8Q.ai_disclosure_issues(ban_thao, _AI_DU))


def test_g8m_a06_tac_gia_cong_cu_ai_trong_khoi_tac_gia_bi_bat():
    """G8M-A06-TAC-GIA: ICMJE cấm liệt kê công cụ AI là tác giả."""
    ban_thao = "# Bản thảo\n\nTác giả: Nguyễn Văn A, ChatGPT\n\n" + T.CLEAN_MANUSCRIPT
    assert any("khối TÁC GIẢ" in i for i in G8Q.ai_disclosure_issues(ban_thao, _AI_DU))


def test_g8m_a07_thieu_ngay_thu_nghiem_co_ma_nhung_khong_co_ngay_thi_ra_soat():
    """G8M-A07-THIEU-NGAY: có mã đăng ký mà không có ngày đăng ký/ngày tuyển ca đầu ⇒ không kiểm được tính TIỀN CỨU."""
    status, problems = G8Q.registration_issues("rct", {"registration_id": "NCT01234567"}, {})
    assert status == "REVIEW" and any("thiếu ngày đăng ký" in p for p in problems)


def test_g8m_a07_iso_ngay_phai_dung_dang_yyyy_mm_dd():
    """G8M-A07-ISO: hợp đồng ngày là YYYY-MM-DD — dạng rút gọn «20260110» (date.fromisoformat của Python ≥ 3.11 nhận)
    hay «10/01/2026» đều không được tính là ngày đã kiểm."""
    assert G8Q._ngay_iso("2026-01-10").isoformat() == "2026-01-10"
    for sai in ("20260110", "10/01/2026", "2026-1-10", ""):
        assert G8Q._ngay_iso(sai) is None, sai
    status, problems = G8Q.registration_issues(
        "rct", {**DANG_KY_HOP_LE, "registration_date": "20260110"}, {})
    assert status == "REVIEW" and any("ISO" in p for p in problems)


def test_g8m_a08_g7_ke_thua_tuyen_bo_chia_se_du_lieu_da_khai_o_g7():
    """G8M-A08-G7: tuyên bố chia sẻ dữ liệu đã khai ở G7 (và in vào bản thảo) được G8 dùng khi G8 chưa khai riêng;
    G8 đã khai ⇒ G8 thắng (bản cuối trước nộp)."""
    meta = {"gate_params": {"G7": {"data_sharing_statement": "Tuyên bố G7 đầy đủ."}}}
    assert G8Q.g8_kem_tuyen_bo_g7(meta, {})["data_sharing_statement"] == "Tuyên bố G7 đầy đủ."
    rieng = {"data_sharing_statement": "Tuyên bố G8 riêng."}
    assert G8Q.g8_kem_tuyen_bo_g7(meta, rieng)["data_sharing_statement"] == "Tuyên bố G8 riêng."


@pytest.mark.parametrize("gia_tri", [False, "có", "true", 1])
def test_g8m_a09_co_cover_letter_phai_dung_true(gia_tri):
    """G8M-A09-IS-TRUE + G8M-A09-TT: cờ cover letter (ICMJE IV.B) phải đúng ``true`` kiểu bool; thiếu ⇒ REVIEW."""
    report = T._evaluate(meta=T._meta(cover_letter_coi_declared=gia_tri))
    dong = T._row(report, "G8-AUTO-09")
    assert dong["status"] == "REVIEW" and "xung đột lợi ích" in dong["evidence"]
    assert T._row(T._evaluate(), "G8-AUTO-09")["status"] == "PASS"


@pytest.mark.parametrize("muc,mong", [("PASS", "PASS"), ("BLOCKED", "BLOCK"), ("DRAFT", "REVIEW"), (None, "REVIEW")])
def test_g8m_a13_song_anh_xa_trang_thai_g7_song(tmp_path, monkeypatch, muc, mong):
    """G8M-A13-SONG: G8-AUTO-13 lấy đúng mức của G7 chấm SỐNG — G7 chưa xác nhận thì G8 không được coi tiền đề
    là đạt."""
    out_dir = tmp_path / "exports" / "G8-A13"
    out_dir.mkdir(parents=True)
    goc = G8Q.CS.trang_thai_song

    def _g7_gia(cong, *a, **k):
        if cong == "G7":
            return {"muc": muc, "status": f"G7_{muc}"}
        return goc(cong, *a, **k)

    monkeypatch.setattr(G8Q.CS, "trang_thai_song", _g7_gia)
    report = G8Q.evaluate_study("G8-A13", out_dir, repo_root=tmp_path, write=False)
    assert T._row(report, "G8-AUTO-13")["status"] == mong


# ── bộ đọc bản nhận xét phản biện (G8-HUMAN-01/06) ──


def test_g8m_h01_nhieu_muc_tich_hai_muc_khuyen_nghi():
    """G8M-H01-NHIEU-MUC + G8M-H01-TICH-MOT: tích ☑ hai mức ⇒ chưa chọn được MỘT mức."""
    van = "KHUYẾN NGHỊ: ☑ Chấp nhận ☑ Sửa lớn\n"
    assert "nhiều hơn một mức" in (G8Q._recommendation_choice_problem(van) or "")
    assert G8Q.muc_khuyen_nghi(van) is None


def test_g8m_h01_dong_mau_liet_ke_cac_muc_chua_tich():
    """G8M-H01-DONG-MAU: dòng mẫu còn nguyên «☐ Chấp nhận ☐ Sửa nhỏ ☐ Sửa lớn ☐ Từ chối» ⇒ chẩn đoán
    «chưa được CHỌN»."""
    van = "KHUYẾN NGHỊ: ☐ Chấp nhận ☐ Sửa nhỏ ☐ Sửa lớn ☐ Từ chối\n"
    assert "chưa được CHỌN" in (G8Q._recommendation_choice_problem(van) or "")


def test_g8m_h01_muc_trong_o_trong_khong_tinh_la_da_neu():
    """G8M-H01-TRU-O-TRONG: mức đứng sau ô ☐ (không tích) không được tính là mức đã nêu."""
    assert G8Q.muc_khuyen_nghi("KHUYẾN NGHỊ: SỬA NHỎ ☐ Từ chối\n") == "sửa nhỏ"


def test_g8m_h01_neu_mot_hai_muc_khong_tich_la_mo_ho():
    """G8M-H01-NEU-MOT: nêu hai mức mà không tích mức nào ⇒ mơ hồ, không tự chọn hộ người phản biện."""
    assert G8Q.muc_khuyen_nghi("KHUYẾN NGHỊ: Sửa nhỏ hoặc Sửa lớn\n") is None


@pytest.mark.parametrize("van", ["KHUYẾN NGHỊ: Accept with minor revisions\n",
                                 "KHUYẾN NGHỊ: ☑ Chấp nhận sau khi sửa nhỏ\n"])
def test_g8m_h01_accept_with_la_mot_muc_sua_nho(van):
    """G8M-H01-ACCEPT-WITH: «Accept with minor revisions» / «Chấp nhận sau khi sửa nhỏ» là MỘT mức — sửa nhỏ."""
    assert G8Q.muc_khuyen_nghi(van) == "sửa nhỏ"


def test_g8m_h01_hai_lua_chon_ket_luan_con_nguyen_mau():
    """G8M-H01-HAI-LUA-CHON: kết luận còn nguyên «Sẵn sàng nộp / Cần sửa thêm» của mẫu ⇒ chưa chọn (None)."""
    assert G8Q.ket_luan_tong_the("## KẾT LUẬN TỔNG THỂ\nSẵn sàng nộp / Cần sửa thêm\n") is None
    assert G8Q.ket_luan_tong_the("## KẾT LUẬN TỔNG THỂ\nSẵn sàng nộp.\n") == "san_sang"


def test_g8m_h01_bang_rong_bang_mau_chi_co_so_thu_tu():
    """G8M-H01-BANG-RONG: bảng của khuôn binh-duyet.md chỉ còn số thứ tự là ô mẫu chưa điền."""
    van = "## LỖI NGHIÊM TRỌNG\n| # | Vấn đề | Vị trí |\n|---|---|---|\n| 1 | | |\n| 2 | | |\n"
    assert any("bảng chỉ có hàng trống" in r for r in G8Q.review_template_residues(van))


def test_g8m_h01_dong_o_tich_gach_duoi_tren_dong_co_o_tich_hop_le():
    """G8M-H01-DONG-O-TICH: «___» trên dòng có ô tích là ô điều kiện hợp lệ («☐ Có (ghi rõ): ___» khi chọn
    «Không có»)."""
    van = "Xung đột lợi ích với nhóm nghiên cứu: ☑ Không có ☐ Có (ghi rõ): ___\n"
    assert G8Q.review_template_residues(van) == []
    assert G8Q.review_template_residues("Ghi chú của người phản biện: ___\n") != []


# ── khối khai báo của người phản biện (G8-HUMAN-05) ──

_KHAI_BAO_THIEU_CAU_AI = (
    "## KHAI BÁO CỦA NGƯỜI PHẢN BIỆN\n"
    "Xung đột lợi ích với nhóm nghiên cứu: ☑ Không có ☐ Có\n"
    "Là đồng tác giả/cấp trên/cấp dưới trực tiếp: ☑ Không ☐ Có\n"
    "☑ Xác nhận không tải bản thảo lên công cụ AI thiếu bảo mật\n"
)


def test_g8m_h05_thieu_cau_khai_dung_ai_khi_phan_bien():
    """G8M-H05-THIEU-CAU: khối khai báo thiếu hẳn câu «dùng AI khi phản biện» (ICMJE V.B) ⇒ REVIEW, không im lặng."""
    chan, xem = G8Q.khai_bao_nguoi_phan_bien(_KHAI_BAO_THIEU_CAU_AI)
    assert not chan and any("không thấy câu khai «dùng AI khi phản biện»" in x for x in xem)


def test_g8m_h05_mot_o_tich_ca_hai_dap_an_la_chua_tra_loi():
    """G8M-H05-MOT-O: tích cả «Không có» lẫn «Có» ⇒ chưa trả lời (None), không tự chọn hộ."""
    assert G8Q._dap_an("Xung đột lợi ích: ☑ Không có ☑ Có", ("không có",), ("có",)) is None
    assert G8Q._dap_an("Xung đột lợi ích: ☑ Không có ☐ Có", ("không có",), ("có",)) == "khong"


# ── mức bảo đảm khoá ký và chỉ dấu độc lập (G8-HUMAN-03/04) ──


@pytest.mark.parametrize("pham_vi", ["", None, "khong-ro"])
def test_g8m_h03_khong_ro_pham_vi_khoa_thi_ra_soat(pham_vi):
    """G8M-H03-KHONG-RO: chưa xác định phạm vi khoá ký ⇒ HUMAN-03 REVIEW (không nói quá mức bảo đảm)."""
    assert T._row(T._evaluate(signature_scope=pham_vi), "G8-HUMAN-03")["status"] == "REVIEW"


def test_g8m_h04_chua_ky_chua_co_ban_ghi_g8_thi_ra_soat():
    """G8M-H04-CHUA-KY: chưa có bản ghi phê duyệt G8 ⇒ không có gì để đối chiếu tính độc lập ⇒ REVIEW."""
    report = T._evaluate(cross_gate_refs={"G2": "IRB-01", "G4": "STAT-01", "G9": "PI-01"})
    assert T._row(report, "G8-HUMAN-04")["status"] == "REVIEW"


@pytest.mark.parametrize("cong_khac", ["G2", "G4", "G5", "G9"])
def test_g8m_h04_cong_doi_chieu_nguoi_ky_g8_voi_moi_cong_cung(tmp_path, monkeypatch, cong_khac):
    """G8M-H04-CONG: evaluate_study phải đọc người ký của G2/G4/G5/G9 từ sổ để bắt CÙNG một người ký G8 và cổng khác."""
    out_dir = tmp_path / "exports" / "G8-H04"
    out_dir.mkdir(parents=True)
    so = [{"gate_id": "G8", "decision": "APPROVED", "timestamp_utc": "2026-12-01T00:00:00Z",
           "reviewer_identity_reference": "pi-01"},
          {"gate_id": cong_khac, "decision": "APPROVED", "timestamp_utc": "2026-11-01T00:00:00Z",
           "reviewer_identity_reference": "PI-01"}]
    monkeypatch.setattr(G8Q, "ledger_records", lambda *a, **k: so)
    dong = T._row(G8Q.evaluate_study("G8-H04", out_dir, repo_root=tmp_path, write=False), "G8-HUMAN-04")
    assert dong["status"] == "REVIEW" and cong_khac in dong["evidence"]


# ── trạng thái tổng và mã thoát (evaluate_g8_quality / main) ──


def test_g8m_tt_san_sang_goi_con_ra_soat_thi_chua_san_sang():
    """G8M-TT-SAN-SANG: còn tiêu chí tự động REVIEW (không BLOCK) ⇒ gói CHƯA sẵn sàng cho phản biện."""
    # thiết kế không xác định và PI chưa khai can thiệp ⇒ AUTO-07/08 REVIEW (không BLOCK)
    report = T._evaluate(design_code="", meta=T._meta(interventional=None))
    assert report["automated_checks_passed"] is True
    assert any(r["status"] == "REVIEW" for r in report["automatic_criteria"])
    assert report["package_ready_for_review"] is False
    assert T._evaluate()["package_ready_for_review"] is True   # đối chứng: gói sạch thì sẵn sàng


@pytest.mark.parametrize("trang_thai,ma_thoat", [
    (G8Q.STATUS_BLOCKED, G8Q.GC.EXIT_GUARDRAIL_FAIL),
    (G8Q.STATUS_DRAFT, 0),
])
def test_g8m_tt_ma_thoat_blocked_tra_ma_guardrail(monkeypatch, capsys, trang_thai, ma_thoat):
    """G8M-TT-MA-THOAT: CLI trả mã guardrail (≠ 0) khi G8 BLOCKED — pre-commit/CI đọc mã này để chặn."""
    gia = {"status": trang_thai, "signature_scope": None, "automatic_criteria": [], "approval_criteria": []}
    monkeypatch.setattr(G8Q, "evaluate_study", lambda *a, **k: gia)
    monkeypatch.setattr(sys, "argv", ["g8_quality_gate.py", "--study", "ZZ-G8-MA-THOAT"])
    assert G8Q.main() == ma_thoat
    assert ma_thoat == 0 or ma_thoat != 0 and "Cần bác sĩ kiểm chứng" in capsys.readouterr().out


def test_g8m_p_bool_false_la_chua_co():
    """G8M-P-BOOL: ô gate_params.G8 khai ``False`` là CHƯA có (vd cover_letter_coi_declared=false)."""
    assert G8Q._present(False) is False
    assert G8Q._present(True) is True


@pytest.mark.parametrize("g2_da_duyet,mong", [(True, {"registration_id": "NCT07654321"}), (False, {})])
def test_g8m_es_att_attestation_g2_da_ky_la_nguon_dang_ky(tmp_path, monkeypatch, g2_da_duyet, mong):
    """G8M-ES-ATT: G2 đã duyệt ⇒ evaluate_study chuyển attestation đã ký của gói G2 vào bộ chấm (nguồn thẩm quyền
    cho mã/ngày đăng ký); G2 chưa duyệt ⇒ không dùng."""
    import g2_quality_gate as G2Q  # noqa: PLC0415
    import g7_quality_gate as G7Q  # noqa: PLC0415

    out_dir = tmp_path / "exports" / "G8-ATT"
    out_dir.mkdir(parents=True)
    monkeypatch.setattr(G7Q, "g2_da_duyet", lambda *a, **k: (g2_da_duyet, "giả"))
    monkeypatch.setattr(G2Q, "extract_attestation", lambda _t: {"registration_id": "NCT07654321"})
    bat = {}

    def _cham_gia(**kw):
        bat.update(kw)
        return {"status": G8Q.STATUS_DRAFT}

    monkeypatch.setattr(G8Q, "evaluate_g8_quality", _cham_gia)
    G8Q.evaluate_study("G8-ATT", out_dir, repo_root=tmp_path, write=False)
    assert bat["attestation_g2"] == mong


# ── guardrail R1–R7 của gói A9 (run_g8_auto.guardrail_g8) ──

import run_g8_auto as R8  # noqa: E402

A9_SACH = "# A9 — GÓI TIỀN NỘP BÀI\nNội dung tự kiểm toàn bộ pipeline.\nCần bác sĩ kiểm chứng.\n"


def _pipeline(co=8, n_pass=8) -> dict:
    return {"rows": [{"checkpoint_exists": i < co} for i in range(8)], "n_pass": n_pass}


def _loi(artifact: str, pipeline: dict | None = None, ma: str = "") -> list:
    kq = R8.guardrail_g8(artifact, pipeline or _pipeline())
    return [e for e in kq["errors"] if e.startswith(ma)]


def test_g8m_r_doi_chung_a9_sach_qua_guardrail():
    """Đối chứng cho các test R*: gói sạch không có lỗi nào (test R* đỏ là do đúng luật, không do fixture)."""
    kq = R8.guardrail_g8(A9_SACH, _pipeline())
    assert kq["passed"] is True and kq["errors"] == []


def test_g8m_r1_khong_checkpoint_nao_thi_loi():
    """G8M-R1: không có checkpoint G0–G7 nào ⇒ không kiểm toán được pipeline ⇒ lỗi."""
    assert _loi(A9_SACH, _pipeline(co=0, n_pass=0), "R1")
    assert not _loi(A9_SACH, _pipeline(co=1, n_pass=1), "R1")


@pytest.mark.parametrize("n_pass,co_loi", [(5, True), (0, True), (6, False)])
def test_g8m_r3_tuyen_bo_san_sang_nop_khi_chua_du_cong(n_pass, co_loi):
    """G8M-R3: tuyên bố «SAN SANG NOP» khi < 6/8 cổng đạt ⇒ lỗi; đủ 6 thì không."""
    a9 = A9_SACH + "Kết luận: SAN SANG NOP.\n"
    assert bool(_loi(a9, _pipeline(n_pass=n_pass), "R3")) is co_loi


def test_g8m_r4_nhan_grade_khong_nguon_thi_loi():
    """G8M-R4 + G8M-R4-CUA-SO: nhãn «GRADE B» không có PMID/DOI trong cửa sổ ±120 ký tự ⇒ lỗi."""
    a9 = A9_SACH + "Chứng cứ được xếp GRADE B theo nhận định của nhóm.\n"
    assert _loi(a9, ma="R4")


def test_g8m_r4_nhan_grade_co_nguon_gan_do_thi_khong_loi():
    """Chiều ngược của R4: có PMID ngay cạnh nhãn GRADE ⇒ coi là có nguồn (không báo lỗi oan)."""
    a9 = A9_SACH + "Chứng cứ GRADE B (PMID 12345678).\n"
    assert not _loi(a9, ma="R4")


def test_g8m_r5_ket_qua_thong_ke_dien_cung_thi_loi():
    """G8M-R5: «HR = 1.50 (95%CI …» không gắn nhãn [CẦN KẾT QUẢ THẬT] ⇒ kết quả điền cứng ⇒ lỗi."""
    assert _loi(A9_SACH + "Kết quả chính HR = 1.50 (95%CI 1.10–2.05).\n", ma="R5")
    assert not _loi(A9_SACH + "[CAN KET QUA THAT] HR = 1.50 (95%CI 1.10–2.05).\n", ma="R5")


def test_g8m_r7_thieu_disclaimer_thi_loi():
    """G8M-R7: gói A9 bị xoá dòng «Cần bác sĩ kiểm chứng» ⇒ lỗi."""
    assert _loi(A9_SACH.replace("Cần bác sĩ kiểm chứng.\n", ""), ma="R7")
