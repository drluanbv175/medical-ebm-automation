"""Khoá hệ cổng G2 (08/12/2026, M1) — test bắt các đột biến G2 từng SỐNG SÓT.

Bác sĩ (08/12/2026): «Hãy hoàn thiện cổng G2 sau đó khóa lại cho tôi» và lệnh thường trực «Phải khóa về hoàn thiện hệ
thống cho tôi». Chạy thử đột biến trên từng dòng quyết định của `tools/g2_quality_gate.py` (16 tiêu chí máy, 2 tiêu chí
người, kiểm attestation, quyết định trạng thái) và guardrail/cửa ghi của `tools/run_g2_auto.py`. Đột biến nào SỐNG SÓT
nghĩa là bộ test hiện có KHÔNG phát hiện nếu dòng đó bị gỡ. Đo 08/12/2026 trên 124 ứng viên (113 dòng của bộ chấm,
11 dòng của bộ sinh): 70 bị bắt, 54 SỐNG SÓT. Mỗi test dưới đây nhắm ĐÚNG MỘT dòng quyết định (tên test ghi mã đột biến
trong sổ `config/dot_bien_dinh_ky.json`). Không nới chốt nào: chỉ thêm phép thử.

Một ứng viên bị loại khỏi sổ vì là đột biến TƯƠNG ĐƯƠNG, không phải vì thiếu test: gỡ `or not package_text` khỏi điều
kiện BLOCK của G2-AUTO-03 — hồ sơ rỗng thì MỌI marker tài liệu đều thiếu nên `missing_markers` đã khác rỗng, không có
đầu vào nào làm hai bản khác kết quả.
"""
from __future__ import annotations

import copy
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cong_song as CS  # noqa: E402
import g2_quality_gate as G2Q  # noqa: E402
from test_g2_quality_gate import (  # noqa: E402
    _g1_confirmed,
    _ke_hoach_an_toan_day_du,
    _meta,
    _package,
    _row,
    _write_registration,
)

STUDY = "TEST-G2"


def _cham(tmp_path: Path, *, package: str | None = None, meta: dict | None = None, g1_checkpoint: dict | None = None,
          g1_song: dict | None = None, design_code: str = "rct", registration: Path | None = None,
          ledger: bool = False, **kw) -> dict:
    """Chấm G2 trên hồ sơ/bản đăng ký dựng trong tmp_path; mặc định là hồ sơ RCT HOÀN CHỈNH chưa có quyết định IRB.

    package=None ⇒ hồ sơ hoàn chỉnh của test gốc; package="" ⇒ KHÔNG ghi tệp hồ sơ (hồ sơ vắng)."""
    package_path = tmp_path / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md"
    if package != "":
        package_path.write_text(_package() if package is None else package, encoding="utf-8", newline="\n")
    (tmp_path / G2Q.ten_ke_hoach_an_toan(STUDY)).write_text(_ke_hoach_an_toan_day_du(STUDY), encoding="utf-8",
                                                           newline="\n")
    return G2Q.evaluate_g2_quality(
        study=STUDY,
        design_code=design_code,
        package_path=package_path,
        registration_path=registration or _write_registration(tmp_path, STUDY),
        g1_checkpoint=_g1_confirmed() if g1_checkpoint is None else g1_checkpoint,
        meta=_meta() if meta is None else meta,
        guardrail_passed=True,
        ledger_approved=ledger,
        today=date(2026, 7, 27),
        g1_song=g1_song,
        **kw,
    )


def test_nen_ho_so_hoan_chinh_la_ready_va_cac_tieu_chi_dang_thu_deu_pass(tmp_path):
    """Lượt nền: hồ sơ hoàn chỉnh ⇒ READY và mọi tiêu chí mà các test dưới làm đỏ đều đang PASS (không «bắt» giả)."""
    r = _cham(tmp_path)
    assert r["status"] == G2Q.STATUS_READY
    for ma in ("G2-AUTO-01", "G2-AUTO-02", "G2-AUTO-02b", "G2-AUTO-03", "G2-AUTO-04"):
        assert _row(r, ma)["status"] == "PASS", ma


# ── G2-AUTO-01 liêm chính nội dung ──────────────────────────────────────────────────────────────────────────────────
def test_g2m_a01_rong_ho_so_vang_thi_auto01_block_khong_xanh_gia(tmp_path):
    """G2M-A01-RONG: hồ sơ vắng ⇒ AUTO-01 phải BLOCK «chưa có hồ sơ G2» (không được báo «R1/R2/R3/R7 sạch»)."""
    r = _cham(tmp_path, package="")
    dong = _row(r, "G2-AUTO-01")
    assert dong["status"] == "BLOCK"
    assert "chưa có hồ sơ G2" in dong["evidence"]


# ── G2-AUTO-02 G1 đã chốt ───────────────────────────────────────────────────────────────────────────────────────────
def test_g2m_a02_khong_do_g1_cham_song_khong_do_duoc_thi_review(tmp_path):
    """G2M-A02-KHONG-DO: G1 chấm sống KHÔNG ĐO ĐƯỢC ⇒ AUTO-02 REVIEW, không phải «đạt»."""
    g1_song = {"nguon": CS.NGUON_LOI, "muc": CS.KHONG_DO_DUOC, "status": None,
               "ly_do": "bộ chấm hỏng", "trang_thai_luu": "PASS_G1_CONFIRMED"}
    dong = _row(_cham(tmp_path, g1_song=g1_song), "G2-AUTO-02")
    assert dong["status"] == "REVIEW"
    assert "KHÔNG ĐO ĐƯỢC" in dong["evidence"]


def test_g2m_a02_luu_ban_luu_g1_chua_xac_nhan_thi_review(tmp_path):
    """G2M-A02-LUU: nơi gọi chưa chấm sống, bản LƯU của G1 chưa PASS_G1_CONFIRMED ⇒ AUTO-02 REVIEW."""
    for trang_thai in ("DRAFT_NEEDS_HUMAN_CONFIRMATION", "BLOCKED", None):
        cp = {"quality_gate": {"status": trang_thai}} if trang_thai else {}
        dong = _row(_cham(tmp_path, g1_checkpoint=cp), "G2-AUTO-02")
        assert dong["status"] == "REVIEW", trang_thai


# ── G2-AUTO-02b ICH E6(R3) Annex 2 ─────────────────────────────────────────────────────────────────────────────────
def _meta_annex2(annex2) -> dict:
    meta = copy.deepcopy(_meta())
    if annex2 is None:
        meta["gate_params"]["G1"].pop("annex2", None)
    else:
        meta["gate_params"]["G1"]["annex2"] = annex2
    return meta


def test_g2m_a02b_block_annex2_khai_ap_dung_ma_thieu_phuong_phap_thi_block(tmp_path):
    """G2M-A02B-BLOCK: Annex 2 khai áp dụng nhưng chưa chọn phương pháp/thiếu trường ⇒ AUTO-02b BLOCK."""
    dong = _row(_cham(tmp_path, meta=_meta_annex2({"applicable": True})), "G2-AUTO-02b")
    assert dong["status"] == "BLOCK"


def test_g2m_a02b_khai_rct_chua_khai_annex2_thi_review(tmp_path):
    """G2M-A02B-KHAI: RCT chưa khai annex2.applicable ⇒ AUTO-02b REVIEW (không suy «không áp dụng»)."""
    dong = _row(_cham(tmp_path, meta=_meta_annex2(None)), "G2-AUTO-02b")
    assert dong["status"] == "REVIEW"
    assert "chưa khai" in dong["evidence"]


# ── G2-AUTO-03 cấu trúc hồ sơ + ICF ─────────────────────────────────────────────────────────────────────────────────
def test_g2m_a03_marker_ho_so_thieu_ke_hoach_quan_ly_du_lieu_thi_block(tmp_path):
    """G2M-A03-MARKER: thiếu marker tài liệu bắt buộc (ở đây: KẾ HOẠCH QUẢN LÝ DỮ LIỆU) ⇒ AUTO-03 BLOCK."""
    goi = _package().replace("## TÀI LIỆU 6 — KẾ HOẠCH QUẢN LÝ DỮ LIỆU", "## TÀI LIỆU 6 — Quản trị")
    assert "KẾ HOẠCH QUẢN LÝ DỮ LIỆU" not in goi
    dong = _row(_cham(tmp_path, package=goi), "G2-AUTO-03")
    assert dong["status"] == "BLOCK"
    assert "KẾ HOẠCH QUẢN LÝ DỮ LIỆU" in dong["evidence"]


def test_g2m_a03_mien_icf_rct_rct_xin_mien_icf_van_phai_du_muc_icf(tmp_path):
    """G2M-A03-MIEN-ICF-RCT: RCT KHÔNG được miễn ICF — xin miễn mà ICF thiếu mục 2b ⇒ AUTO-03 vẫn BLOCK."""
    goi = _package().replace("2b. PHÂN NHÓM NGẪU NHIÊN\n", "", 1)
    assert "PHÂN NHÓM NGẪU NHIÊN" not in goi
    meta = copy.deepcopy(_meta())
    meta["gate_params"]["G2"]["icf_waiver_requested"] = True
    dong = _row(_cham(tmp_path, package=goi, meta=meta), "G2-AUTO-03")
    assert dong["status"] == "BLOCK"
    assert "2b" in dong["evidence"]


# ── G2-AUTO-04 bản đăng ký WHO TRDS ─────────────────────────────────────────────────────────────────────────────────
def _ban_dang_ky_sua(tmp_path: Path, sua) -> Path:
    path = _write_registration(tmp_path, STUDY)
    doc = json.loads(path.read_text(encoding="utf-8"))
    sua(doc)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return path


def test_g2m_a04_ban_dang_ky_hong_thi_auto04_block(tmp_path):
    """G2M-A04: bản đăng ký WHO TRDS sai phiên bản ⇒ AUTO-04 BLOCK (không phải PASS)."""
    def _sai_phien_ban(doc):
        doc["who_trds_version"] = "1.3"
    dong = _row(_cham(tmp_path, registration=_ban_dang_ky_sua(tmp_path, _sai_phien_ban)), "G2-AUTO-04")
    assert dong["status"] == "BLOCK"


def test_g2m_trds_so_muc_thieu_mot_so_muc_ma_van_du_24_muc_thi_loi(tmp_path):
    """G2M-TRDS-SO-MUC: đủ 24 phần tử nhưng mục 2 bị đánh số 25 (mất số 2, nhãn không kiểm được) ⇒ lỗi số mục."""
    def _mat_so_2(doc):
        for item in doc["items"]:
            if item["number"] == 2:
                item["number"] = 25
    path = _ban_dang_ky_sua(tmp_path, _mat_so_2)
    loi = G2Q._registration_draft_errors(json.loads(path.read_text(encoding="utf-8")))
    assert any("thiếu hoặc trùng số mục" in e for e in loi), loi


def _loi_dang_ky(tmp_path: Path, sua) -> list[str]:
    return G2Q._registration_draft_errors(json.loads(_ban_dang_ky_sua(tmp_path, sua).read_text(encoding="utf-8")))


def test_g2m_trds_phien_ban_sai_phien_ban_who_trds_thi_loi(tmp_path):
    """G2M-TRDS-PHIEN-BAN: bản đăng ký không phải WHO TRDS 1.3.1 ⇒ lỗi phiên bản."""
    def _sua(doc):
        doc["who_trds_version"] = "1.3"
    loi = _loi_dang_ky(tmp_path, _sua)
    assert any(f"phiên bản {G2Q.WHO_TRDS_VERSION}" in e for e in loi), loi


def test_g2m_trds_dem_thieu_mot_muc_thi_loi_dem_24_muc(tmp_path):
    """G2M-TRDS-DEM: bản đăng ký chỉ còn 23 mục ⇒ lỗi «phải có đúng 24 mục» (không chỉ lỗi số mục)."""
    def _sua(doc):
        doc["items"] = doc["items"][:-1]
    loi = _loi_dang_ky(tmp_path, _sua)
    assert any(f"phải có đúng {G2Q.WHO_TRDS_ITEM_COUNT} mục" in e for e in loi), loi


def test_g2m_trds_nhan_sai_nhan_mot_muc_thi_loi_nhan(tmp_path):
    """G2M-TRDS-NHAN: nhãn mục 5 bị đổi ⇒ lỗi «Nhãn WHO TRDS mục 5 không đúng»."""
    def _sua(doc):
        for item in doc["items"]:
            if item["number"] == 5:
                item["label"] = "Nhãn tự chế"
    loi = _loi_dang_ky(tmp_path, _sua)
    assert any("Nhãn WHO TRDS mục 5 không đúng" in e for e in loi), loi


# ── G2-AUTO-05 ô trống theo mốc (trước nộp / sau phê duyệt / sau nghiên cứu) ───────────────────────────────────────
_O_SAU_PHE_DUYET = "Approval date: [CẦN — sau quyết định IRB]"


def test_g2m_a05_att_co_attestation_thi_o_sau_phe_duyet_cung_lai_auto05(tmp_path):
    """G2M-A05-ATT: chưa có attestation, ô sau phê duyệt chỉ là thông tin (AUTO-05 PASS); ĐÃ có attestation thì MỌI ô
    còn trống (kể cả sau phê duyệt) lái AUTO-05 ⇒ REVIEW — không khoá G2 khi còn ô «ngày phê duyệt»."""
    base = _package() + "\n" + _O_SAU_PHE_DUYET + "\n"
    phan_loai = G2Q.classify_placeholders(base)
    assert phan_loai["pre_submission"] == [] and phan_loai["post_approval"], phan_loai
    assert _row(_cham(tmp_path, package=base), "G2-AUTO-05")["status"] == "PASS"
    from test_g2_quality_gate import _attestation  # noqa: PLC0415

    signed = G2Q.append_attestation(base, _attestation(STUDY, base))
    assert _row(_cham(tmp_path, package=signed, ledger=True), "G2-AUTO-05")["status"] == "REVIEW"


def test_g2m_ph_pii_cu_o_dau_hieu_cu_ghi_pii_ma_dong_khong_goi_y_pii_van_la_o_trong():
    """G2M-PH-PII-CU: ô «[CẦN …]» (dấu hiệu CŨ) chỉ được miễn PII khi DÒNG có từ gợi PII; ô ghi «PII» trên dòng không
    có từ gợi PII vẫn phải điền (không yếu hơn bộ dò cũ)."""
    dong = "Mã định danh nghiên cứu: [CẦN — PII ngoài hệ thống]"
    assert dong in G2Q.classify_placeholders(dong + "\n")["pre_submission"]


def test_g2m_ph_ho_moi_o_ho_moi_ngoai_khoi_huong_dan_duoc_quet():
    """G2M-PH-HO-MOI: ngoài khối hướng dẫn tĩnh, ô chỉ thuộc họ MỚI («[TÊN ĐƠN VỊ — CẦN BỔ SUNG]») là ô trước nộp;
    trong khối hướng dẫn «CƠ CHẾ MỞ KHOÁ G2» thì họ mới không bị quét."""
    o = "Đơn vị chủ trì: [TÊN ĐƠN VỊ — CẦN BỔ SUNG]"
    assert o in G2Q.classify_placeholders("## TÀI LIỆU 1\n" + o + "\n")["pre_submission"]
    assert G2Q.classify_placeholders("## CƠ CHẾ MỞ KHOÁ G2\n" + o + "\n")["pre_submission"] == []


def test_g2m_ph_them_g2_chuoi_rieng_khuon_g2_la_o_truoc_nop():
    """G2M-PH-THEM-G2: lời dặn người soạn của khuôn G2 («mục này có thể rút gọn…») còn trong hồ sơ ⇒ ô trước nộp."""
    dong = "6c. Bồi thường — mục này có thể rút gọn nhưng không được bỏ hẳn."
    assert dong in G2Q.classify_placeholders(dong + "\n")["pre_submission"]


def test_g2m_ph_trong_o_gach_duoi_gan_gia_tri_la_o_truoc_nop_cho_ky_thi_khong():
    """G2M-PH-TRONG: «___» gắn giá trị khoa học là ô trước nộp; «___» ở chỗ ký/ngày điền tay thì được che."""
    dong = "Thời gian theo dõi: ___ tháng"
    assert dong in G2Q.classify_placeholders(dong + "\n")["pre_submission"]
    assert G2Q.classify_placeholders("Chữ ký: ________\nNgày ___/___/2026\n")["pre_submission"] == []


def test_g2m_ph_can_giua_nhan_can_giua_ngoac_la_o_trong_cau_chu_thuong_thi_khong():
    """G2M-PH-CAN-GIUA: «[… , CẦN BỔ SUNG]» (CẦN không đứng ngay sau «[») là ô trước nộp; câu chữ thường hợp lệ
    «[Mỗi đồng tác giả cần khai báo COI]» thì không."""
    dong = "Nơi lưu trữ dữ liệu: [máy chủ bệnh viện, CẦN BỔ SUNG]"
    assert dong in G2Q.classify_placeholders(dong + "\n")["pre_submission"]
    assert G2Q.classify_placeholders("Ghi chú: [Mỗi đồng tác giả cần khai báo COI]\n")["pre_submission"] == []


def test_g2m_ph_chan_trang_chan_ban_nhap_dang_ky_xep_sau_phe_duyet():
    """G2M-PH-CHAN-TRANG: chân bản nháp WHO TRDS «Điền trường còn [CẦN] trước khi gửi đăng ký» là chỉ dẫn — xếp SAU
    phê duyệt (không chặn nộp IRB), không phải ô trước nộp."""
    dong = "DRAFT — Điền trường còn [CẦN] trước khi gửi đăng ký."
    phan_loai = G2Q.classify_placeholders(dong + "\n")
    assert phan_loai["pre_submission"] == []
    assert dong in phan_loai["post_approval"]


# ── G2-AUTO-06 thiết kế mơ hồ ───────────────────────────────────────────────────────────────────────────────────────
def test_g2m_a06_thiet_ke_mo_ho_thi_auto06_review(tmp_path):
    """G2M-A06: thiết kế còn mơ hồ ⇒ AUTO-06 REVIEW."""
    assert _row(_cham(tmp_path, design_ambiguous=True), "G2-AUTO-06")["status"] == "REVIEW"


def test_g2m_a06_nguon_evaluate_study_doc_co_mo_ho_tu_checkpoint(tmp_path):
    """G2M-A06-NGUON: evaluate_study phải truyền cờ design_ambiguous của G2_checkpoint vào bộ chấm."""
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    (out / "G2_checkpoint.json").write_text(json.dumps({"design_code": "rct", "design_ambiguous": True}),
                                           encoding="utf-8", newline="\n")
    (out / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8",
                                         newline="\n")
    (out / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md").write_text(_package(), encoding="utf-8", newline="\n")
    r = G2Q.evaluate_study(STUDY, out, repo_root=tmp_path, write=False, today=date(2026, 7, 27))
    assert _row(r, "G2-AUTO-06")["status"] == "REVIEW"


# ── G2-AUTO-08 mục khoa học WHO TRDS ────────────────────────────────────────────────────────────────────────────────
def test_g2m_a08_13_rct_muc_13_thieu_nhom_so_sanh_thi_con_trong(tmp_path):
    """G2M-A08-13-RCT: RCT — mục 13 có can thiệp mà nhóm so sánh rỗng ⇒ mục 13 còn trống (AUTO-08 không PASS)."""
    def _sua(doc):
        for item in doc["items"]:
            if item["number"] == 13:
                item["value"] = {**item["value"], "comparator": ""}
    path = _ban_dang_ky_sua(tmp_path, _sua)
    khoang = G2Q.scientific_registration_item_gaps(json.loads(path.read_text(encoding="utf-8")), "rct")
    assert any(k.startswith("#13") for k in khoang), khoang
    assert _row(_cham(tmp_path, registration=path), "G2-AUTO-08")["status"] == "REVIEW"


def test_g2m_real_can_o_can_khong_dau_khong_phai_noi_dung_that():
    """G2M-REAL-CAN: «[can bo sung]» (chữ «cần» gõ không dấu) là ô trống — không được tính là nội dung thật."""
    assert G2Q._real_text("[can bo sung]") is None
    # 09/12/2026 (khoá hệ G9): «[can bo sung]» nay vị từ chung `placeholder_contract` cũng bắt (mẫu bỏ dấu chữ thường)
    # ⇒ thêm «[can tac gia]» — chỉ `_CAN_KHONG_DAU_RE` của G2 bắt — để đột biến G2M-REAL-CAN vẫn có test giết.
    assert G2Q._real_text("[can tac gia]") is None
    assert G2Q._real_text("Can thiệp X theo protocol") == "Can thiệp X theo protocol"


def _khoang_khoa_hoc(tmp_path: Path, so: int, khoa: str) -> list[str]:
    def _sua(doc):
        for item in doc["items"]:
            if item["number"] == so:
                item["value"] = {**item["value"], khoa: [] if isinstance(item["value"].get(khoa), list) else ""}
    path = _ban_dang_ky_sua(tmp_path, _sua)
    return G2Q.scientific_registration_item_gaps(json.loads(path.read_text(encoding="utf-8")), "rct")


def test_g2m_a08_14_muc_14_thieu_tieu_chi_loai_thi_con_trong(tmp_path):
    """G2M-A08-14: mục 14 có tiêu chí chọn mà tiêu chí loại rỗng ⇒ mục 14 còn trống."""
    khoang = _khoang_khoa_hoc(tmp_path, 14, "exclusion")
    assert any(k.startswith("#14") for k in khoang), khoang


def test_g2m_a08_19_muc_19_thieu_thoi_diem_do_thi_con_trong(tmp_path):
    """G2M-A08-19: kết cục chính (mục 19) có tên, cách đo mà thiếu thời điểm đo ⇒ mục 19 còn trống."""
    khoang = _khoang_khoa_hoc(tmp_path, 19, "timepoint")
    assert any(k.startswith("#19") for k in khoang), khoang


# ── G2-AUTO-11 nghĩa vụ đăng ký ─────────────────────────────────────────────────────────────────────────────────────
def _meta_dang_ky(**g2) -> dict:
    meta = copy.deepcopy(_meta())
    meta["gate_params"]["G2"].update(g2)
    return meta


def test_g2m_a11_tien_cuu_ma_pi_khai_khong_dang_ky_thi_block(tmp_path):
    """G2M-A11: tuyển mới tiến cứu mà PI khai registration_required=false ⇒ AUTO-11 BLOCK (Helsinki §35)."""
    meta = _meta_dang_ky(recruitment_mode="PROSPECTIVE_NEW_PARTICIPANTS", registration_required=False)
    assert _row(_cham(tmp_path, meta=meta), "G2-AUTO-11")["status"] == "BLOCK"


def test_g2m_a11_srma_tong_quan_he_thong_khong_tuyen_nguoi_van_bat_buoc_dang_ky(tmp_path):
    """G2M-A11-SRMA: SR/MA (không tuyển người) mà PI khai registration_required=false ⇒ AUTO-11 BLOCK (PROSPERO)."""
    meta = _meta_dang_ky(recruitment_mode="NOT_APPLICABLE", registration_required=False)
    dong = _row(_cham(tmp_path, meta=meta, design_code="sr_ma"), "G2-AUTO-11")
    assert dong["status"] == "BLOCK"
    assert "SR/MA" in dong["evidence"]


def test_g2m_a11_tien_cuu_ma_pi_khai_khong_dang_ky_thiet_ke_quan_sat_van_block(tmp_path):
    """G2M-A11-TIEN-CUU: thiết kế QUAN SÁT (không phải SR/MA) nhưng tuyển mới tiến cứu mà PI khai không đăng ký
    ⇒ AUTO-11 BLOCK — nghĩa vụ đến từ chế độ tuyển, không chỉ từ thiết kế."""
    meta = _meta_dang_ky(recruitment_mode="PROSPECTIVE_NEW_PARTICIPANTS", registration_required=False)
    dong = _row(_cham(tmp_path, meta=meta, design_code="cohort"), "G2-AUTO-11")
    assert dong["status"] == "BLOCK"
    assert "PROSPECTIVE_NEW_PARTICIPANTS" in dong["evidence"]


# ── G2-HUMAN-01 kiểm attestation quyết định IRB ─────────────────────────────────────────────────────────────────────
_HOM_NAY = date(2026, 7, 27)


def _att(**over) -> tuple[dict, str]:
    from test_g2_quality_gate import _attestation  # noqa: PLC0415

    base = _package()
    att = _attestation(STUDY, base)
    for khoa, gia_tri in over.items():
        if khoa.startswith("reg_"):
            att["registration"] = {**att["registration"], khoa[4:]: gia_tri}
        else:
            att[khoa] = gia_tri
    return att, base


def _loi_att(design_code: str = "rct", meta: dict | None = None, out_dir: Path | None = None, **over) -> list[str]:
    att, base = _att(**over)
    return G2Q.validate_attestation(attestation=att, package_text=base, study=STUDY, design_code=design_code,
                                    meta=_meta() if meta is None else meta, today=_HOM_NAY, out_dir=out_dir)


def test_nen_attestation_hop_le_khong_loi():
    """Lượt nền: attestation mẫu hợp lệ ⇒ không lỗi (mỗi test dưới chỉ đổi MỘT trường)."""
    assert _loi_att() == []


def _co(loi: list[str], cum: str) -> bool:
    return any(cum in e for e in loi)


def test_g2m_va_schema_sai_schema_attestation():
    assert _co(_loi_att(schema_version="g2-attestation-v0"), "Sai/thiếu schema attestation G2")


def test_g2m_va_study_attestation_cua_de_tai_khac():
    assert _co(_loi_att(study="DE-TAI-KHAC"), "không khớp mã đề tài")


def test_g2m_va_quyet_dinh_khong_phai_approved_exempt_waiver():
    for quyet_dinh in ("PENDING", "REJECTED", ""):
        assert _co(_loi_att(ethics_decision=quyet_dinh), "Thiếu quyết định đạo đức"), quyet_dinh


def test_g2m_va_truong_thieu_ma_hoi_dong_so_quyet_dinh_phien_ban_protocol():
    assert _co(_loi_att(ethics_committee_ref=""), "Thiếu mã Hội đồng Đạo đức")
    assert _co(_loi_att(approval_number="  "), "Thiếu số quyết định/phê duyệt")


def test_g2m_va_ngay_pd_ngay_phe_duyet_sai_dinh_dang():
    assert _co(_loi_att(approval_date="20/07/2026"), "Ngày phê duyệt phải theo YYYY-MM-DD")


def test_g2m_va_pd_tuong_lai_ngay_phe_duyet_o_tuong_lai():
    assert _co(_loi_att(approval_date="2026-08-01"), "Ngày phê duyệt không được ở tương lai")


def test_g2m_va_han_khong_co_han_va_khong_xac_nhan_khong_ghi_han():
    assert _co(_loi_att(valid_until=None, no_expiry_confirmed=False), "Phải có ngày hết hiệu lực")
    assert not _co(_loi_att(valid_until=None, no_expiry_confirmed=True), "Phải có ngày hết hiệu lực")


def test_g2m_va_het_han_phe_duyet_da_het_hieu_luc():
    assert _co(_loi_att(valid_until="2026-07-01"), "đã hết hiệu lực")


def test_g2m_va_protocol_phien_ban_duoc_duyet_khac_hien_hanh():
    assert _co(_loi_att(approved_protocol_version="2.0"), "Phiên bản protocol hiện hành không khớp")


def test_g2m_va_icf_khong_co_phien_ban_icf_cung_khong_mien():
    meta = copy.deepcopy(_meta())
    meta["gate_params"]["G2"]["icf_version"] = ""
    loi = _loi_att(meta=meta, approved_icf_version="", icf_waiver_approved=False)
    assert _co(loi, "Thiếu phiên bản ICF được duyệt hoặc quyết định miễn ICF"), loi


def test_g2m_va_icf_khop_phien_ban_icf_duoc_duyet_khac_hien_hanh():
    assert _co(_loi_att(approved_icf_version="1.0"), "Phiên bản ICF hiện hành không khớp")


def test_g2m_va_mode_che_do_tuyen_la():
    assert _co(_loi_att(recruitment_mode="TUYEN_TU_DO"), "Thiếu/sai recruitment_mode")


def test_g2m_va_rct_mode_rct_khong_tuyen_tien_cuu():
    loi = _loi_att(recruitment_mode="RETROSPECTIVE_SECONDARY_DATA")
    assert _co(loi, "RCT phải dùng recruitment_mode tiến cứu"), loi


def test_g2m_va_req_co_tien_cuu_ma_co_required_false():
    assert _co(_loi_att(reg_required=False), "Cờ registration.required không khớp")


def test_g2m_va_req_srma_srma_khong_tuyen_nguoi_van_phai_required():
    loi = _loi_att(design_code="sr_ma", recruitment_mode="NOT_APPLICABLE", reg_required=False,
                   first_search_date="2026-07-26")
    assert _co(loi, "Cờ registration.required không khớp"), loi


def test_g2m_va_registered_bat_buoc_ma_chua_registered():
    assert _co(_loi_att(reg_status="PENDING"), "chưa có trạng thái REGISTERED")


def test_g2m_va_reg_truong_thieu_ma_dang_ky():
    assert _co(_loi_att(reg_registration_id=""), "Thiếu mã đăng ký")


def test_g2m_va_reg_tuong_lai_ngay_dang_ky_o_tuong_lai():
    assert _co(_loi_att(reg_registration_date="2026-07-30"), "Ngày đăng ký không được ở tương lai")


def test_g2m_va_reg_muon_dang_ky_sau_nguoi_tham_gia_dau_tien():
    loi = _loi_att(first_enrolment_date="2026-07-10")
    assert _co(loi, "Đăng ký muộn hơn ngày tuyển người tham gia đầu tiên"), loi


def test_g2m_va_sr_tim_srma_thieu_ngay_bat_dau_tim():
    loi = _loi_att(design_code="sr_ma", recruitment_mode="NOT_APPLICABLE")
    assert _co(loi, "SR/MA thiếu ngày bắt đầu tìm kiếm"), loi


def test_g2m_va_sr_muon_srma_dang_ky_sau_ngay_bat_dau_tim():
    loi = _loi_att(design_code="sr_ma", recruitment_mode="NOT_APPLICABLE", first_search_date="2026-07-01")
    assert _co(loi, "Đăng ký protocol muộn hơn ngày bắt đầu tìm kiếm"), loi


def test_g2m_va_not_req_khong_tuyen_moi_phai_ghi_not_required():
    loi = _loi_att(design_code="cross_sectional", recruitment_mode="RETROSPECTIVE_SECONDARY_DATA", reg_required=False)
    assert _co(loi, "registration.status=NOT_REQUIRED"), loi


def test_g2m_va_hash_bam_ho_so_nen_khac_attestation():
    assert _co(_loi_att(package_sha256_before_attestation="0" * 64), "Hash hồ sơ nền không khớp")


def test_g2m_va_dau_lech_dau_dau_vao_doi_sau_khi_hoi_dong_duyet(tmp_path):
    loi = _loi_att(out_dir=tmp_path, dau_dau_vao="0" * 16)
    assert _co(loi, "đã đổi SAU khi Hội đồng duyệt"), loi


def _row_nguoi(report: dict, ma: str) -> dict:
    return next(r for r in report["human_approval_criteria"] if r["id"] == ma)


def test_g2m_va_out_dir_human01_so_dau_dau_vao_cua_thu_muc_de_tai(tmp_path):
    """G2M-VA-OUT-DIR: bộ chấm phải truyền thư mục đề tài cho validate_attestation — attestation có dấu đầu vào lệch
    ⇒ HUMAN-01 REVIEW «đã đổi SAU khi Hội đồng duyệt»; dấu đúng ⇒ HUMAN-01 PASS."""
    from test_g2_quality_gate import _attestation  # noqa: PLC0415

    base = _package()
    dung = G2Q.append_attestation(base, _attestation(STUDY, base, out_dir=tmp_path))
    assert _row_nguoi(_cham(tmp_path, package=dung, ledger=True), "G2-HUMAN-01")["status"] == "PASS"
    lech = G2Q.append_attestation(base, _attestation(STUDY, base, out_dir=tmp_path, dau_dau_vao="0" * 16))
    dong = _row_nguoi(_cham(tmp_path, package=lech, ledger=True), "G2-HUMAN-01")
    assert dong["status"] == "REVIEW"
    assert "đã đổi SAU khi Hội đồng duyệt" in dong["evidence"]


# ── G2-HUMAN-02 sổ cái IRB · mã thoát CLI ──────────────────────────────────────────────────────────────────────────
def test_g2m_h02_so_cai_chua_duyet_thi_human02_review(tmp_path):
    """G2M-H02: sổ cái chưa có chữ ký đúng vai IRB ⇒ HUMAN-02 REVIEW (không PASS)."""
    assert _row_nguoi(_cham(tmp_path, ledger=False), "G2-HUMAN-02")["status"] == "REVIEW"
    assert _row_nguoi(_cham(tmp_path, ledger=True), "G2-HUMAN-02")["status"] == "PASS"


def test_g2m_h02_nguon_evaluate_study_dung_ket_qua_so_cai_that(tmp_path):
    """G2M-H02-NGUON: evaluate_study phải hỏi sổ cái THẬT (gate_contract.ledger_approved) — đề tài không có sổ cái
    ⇒ HUMAN-02 REVIEW, không được mặc định «đã duyệt»."""
    out = tmp_path / "exports" / STUDY
    out.mkdir(parents=True)
    (out / "G2_checkpoint.json").write_text(json.dumps({"design_code": "rct"}), encoding="utf-8",
                                           newline="\n")
    (out / "study_meta.json").write_text(json.dumps(_meta(), ensure_ascii=False), encoding="utf-8",
                                         newline="\n")
    (out / f"G2_A3_ETHICS_PACKAGE_{STUDY}.md").write_text(_package(), encoding="utf-8", newline="\n")
    r = G2Q.evaluate_study(STUDY, out, repo_root=tmp_path, write=False, today=_HOM_NAY)
    assert _row_nguoi(r, "G2-HUMAN-02")["status"] == "REVIEW"


def test_g2m_main_exit_cli_blocked_tra_ma_loi(monkeypatch, capsys):
    """G2M-MAIN-EXIT: CLI chấm ra BLOCKED ⇒ mã thoát EXIT_GUARDRAIL_FAIL (lịch nền/CI thấy đỏ); trạng thái khác ⇒ 0."""
    import gate_contract as GC  # noqa: PLC0415

    monkeypatch.setattr(sys, "argv", ["g2_quality_gate.py", "--study", STUDY, "--no-write"])
    monkeypatch.setattr(G2Q, "evaluate_study", lambda *a, **k: {"status": G2Q.STATUS_BLOCKED})
    assert G2Q.main() == GC.EXIT_GUARDRAIL_FAIL
    monkeypatch.setattr(G2Q, "evaluate_study", lambda *a, **k: {"status": G2Q.STATUS_DRAFT})
    assert G2Q.main() == 0
    capsys.readouterr()


# ── run_g2_auto.py: guardrail của bộ sinh ──────────────────────────────────────────────────────────────────────────
import run_g2_auto as R2  # noqa: E402


def _loi_guardrail(van_ban: str) -> list[str]:
    return R2.guardrail_check_g2(van_ban)["errors"]


def test_nen_guardrail_ho_so_hoan_chinh_khong_loi_r1_r2_r3_r6_r7():
    """Lượt nền cho các luật đang thử (R1/R2/R3/R6/R7). R6b (nhãn mục con 4b/4c/6c đúng chữ khuôn sinh) không xét:
    hồ sơ mẫu của bộ chấm dùng nhãn khác khuôn sinh."""
    assert [e for e in _loi_guardrail(_package()) if e.split()[0] in ("R1", "R2", "R3", "R6", "R7")] == []


def test_g2m_ra_r1_ho_so_sinh_co_pii_thi_loi_r1():
    """G2M-RA-R1: hồ sơ máy sinh lọt PII (số căn cước giả lập) ⇒ guardrail R1 lỗi."""
    assert any(e.startswith("R1") for e in _loi_guardrail(_package() + "\nNgười tham gia số 1 — CCCD 012345678901\n"))


def test_g2m_ra_r3l_ho_so_tu_xung_da_khoa_thi_loi_r3():
    """G2M-RA-R3L: hồ sơ tự ghi «Trạng thái hiện tại: LOCKED» ⇒ guardrail R3 lỗi (máy không tự xưng khoá)."""
    loi = _loi_guardrail(_package() + "\nTrạng thái hiện tại: LOCKED\n")
    assert any(e.startswith("R3") and "LOCKED" in e for e in loi), loi


def test_g2m_ra_r6_mien_ghi_chu_mien_icf_ma_khong_co_don_tai_lieu_9_thi_loi():
    """G2M-RA-R6-MIEN: phiếu đồng ý bị thay bằng ghi chú xin miễn mà KHÔNG có đơn xin miễn (TÀI LIỆU 9) ⇒ R6 lỗi;
    có đơn TÀI LIỆU 9 thì R6 không áp dụng."""
    goc = _package() + "\n" + R2.GHI_CHU_MIEN_ICF + "\n"
    assert any(e.startswith("R6") and "TÀI LIỆU 9" in e for e in _loi_guardrail(goc))
    co_don = goc + "\n## TÀI LIỆU 9 — ĐƠN XIN MIỄN ICF\nLập luận miễn đã soạn.\n"
    assert not any(e.startswith("R6") for e in _loi_guardrail(co_don))


# ── run_g2_auto.py: cửa ghi (sổ khoá, cửa vào, chống đè, mã thoát) ─────────────────────────────────────────────────
import pytest  # noqa: E402


class _DungSoKhoa(Exception):
    pass


class _DungCuaVao(Exception):
    pass


def _argv(monkeypatch, root: Path, study: str, *them: str) -> None:
    monkeypatch.setattr(R2, "_REPO_ROOT", root)
    monkeypatch.setattr(sys, "argv", ["run_g2_auto.py", "--study", study, "--topic", "Can thiệp X ở người trưởng thành",
                                      "--design", "rct", "--skip-registry", *them])
    monkeypatch.setattr(R2, "export_docx_g2", lambda *_a: None)


def test_g2m_ra_khoa_run_g2_hoi_so_khoa_truoc_moi_buoc(tmp_path, monkeypatch):
    """G2M-RA-KHOA: run_g2_auto phải hỏi sổ khoá (so_khoa.dung_neu_cong_khoa) TRƯỚC mọi bước — cổng G2 đã khoá thì
    không được sinh đè."""
    import cua_vao_cong  # noqa: PLC0415
    import so_khoa  # noqa: PLC0415

    def _khoa(*_a, **_k):
        raise _DungSoKhoa()

    def _cua(*_a, **_k):
        raise _DungCuaVao()

    monkeypatch.setattr(so_khoa, "dung_neu_cong_khoa", _khoa)
    monkeypatch.setattr(cua_vao_cong, "chan_neu_loi", _cua)
    _argv(monkeypatch, tmp_path, "KHOA-G2")
    with pytest.raises(_DungSoKhoa):
        R2.main()
    assert not (tmp_path / "exports" / "KHOA-G2" / "G2_checkpoint.json").exists()


def test_g2m_ra_cua_vao_run_g2_hoi_cua_vao_chung_truoc_khi_ghi(tmp_path, monkeypatch):
    """G2M-RA-CUA-VAO: run_g2_auto phải qua cửa vào chung (cua_vao_cong.chan_neu_loi) trước mọi bước ghi."""
    import cua_vao_cong  # noqa: PLC0415
    import so_khoa  # noqa: PLC0415

    def _cua(*_a, **_k):
        raise _DungCuaVao()

    monkeypatch.setattr(so_khoa, "dung_neu_cong_khoa", lambda *_a, **_k: None)
    monkeypatch.setattr(cua_vao_cong, "chan_neu_loi", _cua)
    _argv(monkeypatch, tmp_path, "CUA-VAO-G2")
    with pytest.raises(_DungCuaVao):
        R2.main()
    assert not (tmp_path / "exports" / "CUA-VAO-G2" / "G2_checkpoint.json").exists()


@pytest.fixture(scope="module")
def _g2_da_sinh(tmp_path_factory):
    """Sinh G2 MỘT lần (offline) cho các test cửa ghi; mỗi test chép ra thư mục riêng trước khi đụng."""
    goc = tmp_path_factory.mktemp("g2_da_sinh")
    with pytest.MonkeyPatch.context() as mp:
        _argv(mp, goc, "DA-SINH-G2")
        R2.main()
    return goc


def _chep(goc: Path, dich: Path) -> Path:
    import shutil  # noqa: PLC0415

    shutil.copytree(goc / "exports", dich / "exports")
    return dich / "exports" / "DA-SINH-G2" / "G2_A3_ETHICS_PACKAGE_DA-SINH-G2.md"


class _BatThamSo(Exception):
    pass


def _bat_tham_so_ghi_de(monkeypatch) -> dict:
    bat: dict = {}

    def _gian_diep(*a, **k):
        bat.update(k)
        raise _BatThamSo()

    monkeypatch.setattr(R2.DMS, "quyet_dinh_ghi_de", _gian_diep)
    return bat


def test_g2m_ra_luat_cu_ban_cu_it_o_trong_hon_thi_luat_cu_bao_giu(_g2_da_sinh, tmp_path, monkeypatch):
    """G2M-RA-LUAT-CU: hồ sơ đang có ÍT ô trống hơn bản máy sắp sinh (đã có người điền) ⇒ run_g2_auto báo
    cu_day_du_hon_theo_luat_cu=True cho rào chống đè; hồ sơ nguyên bản máy sinh ⇒ False."""
    ho_so = _chep(_g2_da_sinh, tmp_path)
    _argv(monkeypatch, tmp_path, "DA-SINH-G2")
    bat = _bat_tham_so_ghi_de(monkeypatch)
    with pytest.raises(_BatThamSo):
        R2.main()
    assert bat["cu_day_du_hon_theo_luat_cu"] is False
    van = ho_so.read_text(encoding="utf-8")
    vi_tri = van.index("[CẦN")
    ho_so.write_text(van[:vi_tri] + "Nội dung chủ nhiệm đã điền." + van[van.index("]", vi_tri) + 1:], encoding="utf-8",
                     newline="\n")
    bat.clear()
    with pytest.raises(_BatThamSo):
        R2.main()
    assert bat["cu_day_du_hon_theo_luat_cu"] is True


def test_g2m_ra_da_ky_rao_chong_de_hoi_so_cai_da_ky(_g2_da_sinh, tmp_path, monkeypatch):
    """G2M-RA-DA-KY: rào chống đè phải hỏi sổ cái — hồ sơ đã được KÝ (ledger_approved) ⇒ da_ky() True (không hạ cấp
    quyết định đã ký); chưa ký ⇒ False."""
    _chep(_g2_da_sinh, tmp_path)
    _argv(monkeypatch, tmp_path, "DA-SINH-G2")
    bat = _bat_tham_so_ghi_de(monkeypatch)
    with pytest.raises(_BatThamSo):
        R2.main()
    assert bat["da_ky"]() is False
    monkeypatch.setattr(R2.GC, "ledger_approved", lambda *_a, **_k: True)
    assert bat["da_ky"]() is True


def test_g2m_ra_exit_guardrail_loi_thi_ma_thoat_loi(_g2_da_sinh, tmp_path, monkeypatch):
    """G2M-RA-EXIT: guardrail của bộ sinh có lỗi ⇒ run_g2_auto thoát mã EXIT_GUARDRAIL_FAIL (không im lặng mã 0)."""
    import gate_contract as GC  # noqa: PLC0415

    _chep(_g2_da_sinh, tmp_path)
    _argv(monkeypatch, tmp_path, "DA-SINH-G2")
    that = R2.guardrail_check_g2

    def _guardrail_loi(van: str) -> dict:
        kq = dict(that(van))
        kq["errors"] = [*kq["errors"], "R1 🔴 lỗi giả lập"]
        kq["passed"] = False
        return kq

    monkeypatch.setattr(R2, "guardrail_check_g2", _guardrail_loi)
    with pytest.raises(SystemExit) as thoat:
        R2.main()
    assert thoat.value.code == GC.EXIT_GUARDRAIL_FAIL
