"""Fixture G5 đầy đủ cho kiểm thử tích hợp, chỉ dùng dữ liệu tổng hợp."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import stat
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(REPO_ROOT))

import clean_research_dataset as CLEAN  # noqa: E402
import g5_quality_gate as G5Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import import_real_dataset as RDI  # noqa: E402
import lock_analysis_dataset as LAD  # noqa: E402

from runtime.approval_ledger import ApprovalLedger  # noqa: E402
from runtime.schemas import ApprovalDecisionEnum  # noqa: E402


def configure_test_signing_key(
    tmp_path: Path,
    monkeypatch,
    *,
    key_text: str = "pytest-g5-quality-contract-key",
) -> Path:
    """Tạo khóa HMAC tạm trong pytest; không dùng cho nghiên cứu thật."""
    key_path = tmp_path / "gate_approval_key"
    key_path.write_text(key_text, encoding="utf-8", newline="\n")
    monkeypatch.setenv("EBM_GATE_KEY_PATH", str(key_path))
    return key_path


def append_signed_approval(
    study: str,
    artifact: Path,
    gate_id: str,
    reviewer_role: str,
    *,
    repo_root: Path,
    timestamp_utc: Optional[str] = None,
) -> None:
    """Thêm một approval test có chữ ký, chuỗi băm và con dấu hợp lệ.

    ``timestamp_utc`` (07/10/2026): mốc KÝ tuỳ chọn — test nhánh tương thích G2 kiểu cũ cần một phê duyệt ký TRƯỚC mốc
    hợp đồng G2-2026.1 (gate_contract.G2_MOC_HOP_DONG_PHIEN_BAN). Mốc nằm trong nội dung ký nên vẫn là chữ ký thật."""
    ledger_path = artifact.parent / "approval_ledger.json"
    try:
        existing = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        existing = []
    previous = existing[-1] if isinstance(existing, list) and existing else None
    prev_hash = GC.chain_prev_hash(previous if isinstance(previous, dict) else None)
    content = artifact.read_text(encoding="utf-8")
    evidence_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    timestamp = timestamp_utc or datetime.now(timezone.utc).isoformat()
    reviewer_ref = f"PYTEST-{gate_id}-REVIEWER"
    signature = GC.sign_approval(
        gate_id,
        study,
        evidence_hash,
        timestamp,
        reviewer_role=reviewer_role,
        reviewer_ref=reviewer_ref,
        decision="APPROVED",
        is_synthetic=False,
        prev_hash=prev_hash,
    )
    assert signature
    record = ApprovalLedger.make_human_approval(
        gate_id=gate_id,
        reviewer_role=reviewer_role,
        reviewer_ref=reviewer_ref,
        scope="Kiểm thử hợp đồng G5 bằng dữ liệu tổng hợp",
        evidence_content=content,
        decision=ApprovalDecisionEnum.APPROVED,
        approver_signature=signature,
        timestamp_utc=timestamp,
        prev_hash=prev_hash,
    )
    ledger = ApprovalLedger.from_file(ledger_path)
    ok, reason = ledger.add_approval(record)
    assert ok, reason
    ledger.to_file(ledger_path)
    records = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert GC.write_ledger_seal(study, records, repo_root=repo_root)


def write_g5_toolkit(
    study: str,
    out_dir: Path,
    *,
    id_field: str = "record_id",
    extra_date_columns: frozenset[str] = frozenset(),
    extra_text_columns: frozenset[str] = frozenset(),
) -> Path:
    """Tạo bộ DMP/dictionary/script tối thiểu nhưng hợp lệ cho fixture.

    `extra_date_columns`: tên các cột NGHIÊN CỨU (vd `visit_date`) mà
    `source_data` có sẵn và đã được khai tường minh kiểu "date" ở một
    dictionary khác (vd data_dictionary.json của pipeline pseudonymize) —
    được ghi THÊM vào chính dictionary REDCap canonical này (không tạo
    dictionary thứ hai) để `RDI.import_dataset()`/`CLEAN.clean_dataset()`/
    `LAD.lock_dataset()` MIỄN mẫu PII "date" cho đúng cột đó, đồng thời
    `g5_quality_gate.evaluate_study()` — vốn đọc CHÍNH file này ở đường dẫn
    canonical để chấm G5-AUTO-02..09 — vẫn thấy MỘT dictionary duy nhất,
    không lệch hash với bước intake/clean/lock.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    # NỘI DUNG THẬT (không chỉ nhãn trần) sau mỗi mục bắt buộc — kể từ khi
    # G5-AUTO-03 được vá 10/09/2026 để đòi thân mục có nội dung, không chỉ
    # đếm nhãn có mặt (đóng tautology G5-F3, xem g5_quality_gate.py). Fixture
    # cũ chỉ liệt 11 nhãn trần liên tiếp — hợp lệ cho các test khác trong chuỗi
    # G5 nhưng KHÔNG còn qua được chính luật nó phải PASS; sửa fixture cho hợp
    # lệ theo đúng tiền lệ BH97 (không nới lỏng luật để fixture cũ qua được).
    dmp = "\n".join(
        [
            "# Kế hoạch quản lý dữ liệu kiểm thử",
            "",
            "## CẤU TRÚC CRF",
            "CRF kiểm thử gồm mã đối tượng, ngày khám và kết cục chính; xem dictionary đính kèm.",
            "",
            "## REDCAP DATA DICTIONARY",
            "File dictionary CSV liệt kê tên biến, loại dữ liệu, nhãn và phạm vi hợp lệ.",
            "",
            "## LUẬT KIỂM TRA DỮ LIỆU",
            "Áp dụng range-check và logic-check cho biến số/biến ngày trước khi khóa dữ liệu.",
            "",
            "## AUDIT TRAIL",
            "Mọi thay đổi giá trị lưu bản gốc, lý do sửa, thời điểm và người thực hiện.",
            "",
            "## KHỬ ĐỊNH DANH",
            "Bảng ánh xạ định danh tách khỏi dataset phân tích, không đưa PII vào bản chạy thống kê.",
            "",
            "## PHÂN QUYỀN",
            "Truy cập theo nguyên tắc tối thiểu cần biết; người phân tích chỉ nhận bản đã khóa.",
            "",
            "## SAO LƯU và kiểm thử phục hồi",
            "Sao lưu định kỳ có mã hóa, đã thử khôi phục thành công trong môi trường kiểm thử.",
            "",
            "## LƯU TRỮ và hủy dữ liệu",
            "Thời hạn lưu trữ và hủy theo chính sách đơn vị, có ghi rõ người chịu trách nhiệm.",
            "",
            "## KHÓA CƠ SỞ DỮ LIỆU",
            "Checklist khóa DB đã hoàn tất, có chữ ký người khóa và người chứng kiến.",
            "",
            "## CHIA SẺ DỮ LIỆU theo FAIR",
            "Chia sẻ dữ liệu tuân thủ FAIR khi được phép, không công khai dữ liệu nhạy cảm.",
            "",
            "Áp dụng ICH E6(R3), CDISC CDASH và FDA electronic records 2024.",
            "PMID: 26978244; DOI: 10.1038/sdata.2016.18.",
            "Cần bác sĩ kiểm chứng.",
            "",
        ]
    )
    (out_dir / f"G5_A6_DATA_MGMT_{study}.md").write_text(
        dmp,
        encoding="utf-8", newline="\n"
    )
    headers = [
        "Variable / Field Name",
        "Form Name",
        "Section Header",
        "Field Type",
        "Field Label",
        "Choices, Calculations, OR Slider Labels",
        "Field Note",
        "Text Validation Type OR Show Slider Number",
        "Text Validation Min",
        "Text Validation Max",
        "Identifier?",
        "Branching Logic (Show field only if...)",
        "Required Field?",
        "Custom Alignment",
        "Question Number (surveys only)",
        "Matrix Group Name",
        "Matrix Ranking?",
        "Field Annotation",
    ]
    dictionary_path = out_dir / f"G5_REDCap_dictionary_{study}.csv"
    rows = [
        ("record_id", "text", "", "", "", ""),
        ("study_subject_id", "text", "", "", "", ""),
        ("age", "text", "", "number", "18", "120"),  # 24/12/2026 (V9): khớp tiêu chí «từ 18 tuổi» của G1 mẫu
        ("sex", "radio", "F, Nữ | M, Nam", "", "", ""),
        ("group", "radio", "0, Chứng | 1, Phơi nhiễm", "", "", ""),
        ("exposure", "radio", "0, Chứng | 1, Phơi nhiễm", "", "", ""),
        ("exposure_var", "radio", "0, Chứng | 1, Phơi nhiễm", "", "", ""),
        ("primary_outcome", "text", "", "number", "", ""),
        ("outcome_cont", "text", "", "number", "", ""),
        ("outcome_bin", "radio", "0, Không | 1, Có", "", "", ""),
        ("outcome_score", "text", "", "number", "", ""),
        ("bmi", "text", "", "number", "5", "100"),
        ("follow_time", "text", "", "number", "0", ""),
        ("event_flag", "radio", "0, Kiểm duyệt | 1, Biến cố", "", "", ""),
    ]
    declared_names = {name for name, *_ in rows}
    for extra_name in sorted(extra_date_columns):
        if extra_name in declared_names:
            continue
        # validation "date_ymd" -> _normalise_rule() trong clean_research_dataset.py
        # đọc thành type="date" (bắt đầu bằng "date_"); đúng khuôn REDCap thật.
        rows.append((extra_name, "text", "", "date_ymd", "", ""))
    # 04/10/2026 (G5-03): cột văn bản khai thêm (vd transcript_id của đề tài định tính) — cột không khai là truy vấn mở.
    for extra_name in sorted(extra_text_columns - declared_names - set(extra_date_columns)):
        rows.append((extra_name, "text", "", "", "", ""))
    with dictionary_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        for name, field_type, choices, validation, minimum, maximum in rows:
            writer.writerow(
                {
                    "Variable / Field Name": name,
                    "Form Name": "research",
                    "Field Type": field_type,
                    "Field Label": NHAN_BIEN.get(name, name),
                    "Choices, Calculations, OR Slider Labels": choices,
                    "Text Validation Type OR Show Slider Number": validation,
                    "Text Validation Min": minimum,
                    "Text Validation Max": maximum,
                    "Required Field?": "y" if name == id_field else "n",
                }
            )
    _ghi_nguon_bien_fixture(out_dir, study, rows)
    scripts = out_dir / "scripts"
    scripts.mkdir(exist_ok=True)
    # Đầu tệp mang ĐÚNG dòng mô tả bộ sinh G5 (run_g5_auto) như script thật — G6 nhận diện script làm sạch của G5
    # bằng tên + dòng này (F12/F14, 16/10/2026); thân là fixture, không xử lý dữ liệu.
    (scripts / "data_cleaning.py").write_text(
        f'"""\ndata_cleaning.py — Lam sach du lieu REDCap cho de tai: {study}\n"""\n'
        "# Fixture; không xử lý dữ liệu thật.\n",
        encoding="utf-8", newline="\n"
    )
    (scripts / "data_quality_report.py").write_text(
        f'"""\ndata_quality_report.py — Bao cao chat luong du lieu cho de tai: {study}\n"""\n'
        "# Fixture; không xử lý dữ liệu thật.\n",
        encoding="utf-8", newline="\n"
    )
    today = datetime.now().date().isoformat()
    operational = {
        # G5-OPS-2026.2 (04/10/2026, G5-07): thêm rà audit trail + đối chiếu dữ liệu nguồn (SDV); 2026.3 xem dưới.
        "schema_version": G5Q.OPERATIONAL_SCHEMA_VERSION,
        "status": "VERIFIED",
        "access_control_review": {
            "completed": True,
            "reviewed_at": today,
            "least_privilege_confirmed": True,
            "evidence_ref": "PYTEST-ACCESS-001",
        },
        "backup_restore_test": {
            "completed": True,
            "tested_at": today,
            "restore_verified": True,
            "checksum_verified": True,
            "evidence_ref": "PYTEST-BACKUP-001",
        },
        "retention_plan": {
            "confirmed": True,
            "retention_rule": "Fixture chỉ tồn tại trong thời gian chạy pytest.",
        },
        "protocol_deviations": {
            "reconciled": True,
            "open_count": 0,
            "log_ref": "PYTEST-DEVIATION-001",
        },
        "audit_trail_review": {
            "completed": True,
            "reviewed_at": today,
            "evidence_ref": "PYTEST-AUDIT-TRAIL-001",
        },
        "source_data_verification": {
            "method": "Kiểm ngẫu nhiên 10% hồ sơ so với hồ sơ nguồn",
            "fraction_or_n": "10%",
            "completed": True,
            "evidence_ref": "PYTEST-SDV-001",
            # 30/11/2026 (G5-AUTO-14, NTC-G5-6): kiểm mẫu phải có SỐ ĐO — sai số được đo, không chỉ được tin.
            "so_o_kiem": 200,
            "so_o_sai": 1,
            "kiem_luc": today,
        },
        # G5-OPS-2026.3 (08/12/2026, bác sĩ duyệt «duyệt A»): thẩm định hệ thống thu thập trước khi dùng (G5-AUTO-16,
        # ICH E6(R3) PL1 §4.3.4) + giữ mù (G5-AUTO-15) — fixture là thiết kế quan sát nên khai «không áp dụng».
        "system_validation": {
            "completed": True,
            "system": "REDCap",
            "version": "14.0 (fixture)",
            "validated_at": today,
            "evidence_ref": "PYTEST-CSV-001",
        },
        "blinding": {
            "applicable": False,
            "not_applicable_reason": "Fixture pytest: thiết kế quan sát, không phân bổ can thiệp nên không làm mù.",
        },
        "reviewer_role": "DATA_GOVERNANCE_QA_REVIEWER",
        "reviewer_ref": "PYTEST-G5-DATA-REVIEWER",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    (out_dir / G5Q.OPERATIONAL_READINESS_JSON).write_text(
        json.dumps(operational, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n"
    )
    # Có số đo kiểm mẫu ⇒ ngưỡng sai số phải được khai TRƯỚC (G5-AUTO-14) — fixture hợp lệ khai luôn ở đây.
    khai_nguong_sai_nhap_lieu(out_dir)
    checkpoint = {
        "gate": "G5",
        "study": study,
        "quality_contract_version": G5Q.QUALITY_CONTRACT_VERSION,
        "g5_status": "PENDING",
        "guardrail": {"passed": True, "errors": [], "warnings": []},
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    (out_dir / "G5_checkpoint.json").write_text(
        json.dumps(checkpoint, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n"
    )
    return dictionary_path


# 25/12/2026: từ điển của đề tài thật luôn có nhãn. Đồ gá cũ ghi nhãn = tên cột nên bản nộp in «study_subject_id; age;
# sex…» mà không phép thử nào thấy; G7-AUTO-05 nay đếm tên biến máy trong bản nộp.
NHAN_BIEN = {
    "record_id": "Mã bản ghi", "study_subject_id": "Mã người tham gia", "age": "Tuổi (năm)", "sex": "Giới",
    "group": "Nhóm nghiên cứu", "exposure": "Phơi nhiễm", "exposure_var": "Nhóm can thiệp X hay chăm sóc chuẩn",
    "primary_outcome": "Điểm số Y tại tuần 12", "outcome_cont": "Kết cục liên tục", "outcome_bin": "Kết cục nhị phân",
    "outcome_score": "Điểm kết cục", "bmi": "Chỉ số khối cơ thể (kg/m²)", "follow_time": "Thời gian theo dõi (tháng)",
    "event_flag": "Biến cố",
}


def _ghi_nguon_bien_fixture(out_dir: Path, study: str, rows) -> None:
    """Bộ biến G3 + phiếu thu thập KHỚP từ điển fixture (15/11/2026).

    Từ G5-AUTO-11, cổng G5 đo bằng máy rằng từ điển nhập liệu khớp bộ biến đã duyệt và phiếu thu thập; thiếu nguồn
    chuẩn ⇒ «chưa đủ để so» ⇒ REVIEW (không bao giờ PASS). Chuỗi fixture «đầy đủ» vì vậy phải mang đủ hai nguồn này,
    đúng như một đề tài thật đi qua G3 — sửa fixture cho hợp lệ, không nới chốt (CLAUDE.md §0.8).
    """
    loai = {"radio": "Phân loại", "dropdown": "Phân loại", "text": "Chữ"}
    dong = []
    for name, field_type, choices, validation, minimum, maximum in rows:
        if validation == "number":
            kieu = "Định lượng"
        else:
            kieu = "Ngày" if validation.startswith("date") else loai[field_type]
        if choices:
            hop_le = "; ".join(x.strip() for x in choices.split("|"))
        elif minimum or maximum:
            hop_le = f"{minimum or '…'}–{maximum or '…'}"
        else:
            hop_le = "—"
        dong.append(f"| {name} | {NHAN_BIEN.get(name, name)} | {kieu} | {hop_le} |")
    (out_dir / f"G3_BO_BIEN_SO_{study}.md").write_text(
        f"# Bộ biến số G3 — {study} (fixture)\n\n| Tên biến | Nhãn | Loại | Giá trị hợp lệ |\n|---|---|---|---|\n"
        + "\n".join(dong) + "\n",
        encoding="utf-8", newline="\n",
    )
    # 15/11/2026 (#268): G3 của đề tài thật cũng ghi BỘ BIẾN RIÊNG (= nguồn từ điển G5) + MA TRẬN mục tiêu → biến
    # (G5-AUTO-12) — đồ gá «đầy đủ» mang đủ cả hai, trùng từ điển, ma trận theo mục tiêu G1 của chuỗi đồ gá.
    import shutil  # noqa: PLC0415

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from _chuoi_da_chot import MA_TRAN_DO_GA  # noqa: PLC0415

    shutil.copyfile(out_dir / f"G5_REDCap_dictionary_{study}.csv", out_dir / "_bo-bien-rieng.csv")
    with (out_dir / "_ma-tran-muc-tieu-bien.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap",
                    "ghi_chu"])
        for dong_mt in MA_TRAN_DO_GA:
            w.writerow([*dong_mt, ""])
    (out_dir / f"PHIEU_THU_THAP_SO_LIEU_{study}.md").write_text(
        f"# Phiếu thu thập số liệu — {study} (fixture)\n\n"
        + "\n".join(f"{i}. {name}: ______" for i, (name, *_) in enumerate(rows, 1)) + "\n",
        encoding="utf-8", newline="\n",
    )


def _doc_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


# Đăng ký thử nghiệm DÙNG CHUNG cho chuỗi tổng hợp (07/10/2026): G2 của RCT ký kèm ĐÚNG thông tin này và chuỗi G8
# khai lại đúng nó — G8-AUTO-07 đối chiếu khai báo G8 với attestation G2 đã ký (mã, ngày đăng ký, đăng ký trước ca
# tuyển đầu). Giá trị giữ nguyên khai báo G8 sẵn có của chuỗi (tests/test_g8_hoan_thien_20261004.py::_khai_g8).
DANG_KY_THU_RCT = {"registry": "ClinicalTrials.gov", "registration_id": "NCT01234567",
                   "registration_date": "2026-01-10", "first_enrolment_date": "2026-02-01"}
# Hội đồng duyệt TRƯỚC khi đăng ký và tuyển ca đầu (thứ tự như ngoài đời).
NGAY_DUYET_G2_RCT = "2026-01-05"


def ky_g2_hien_dai(study: str, out_dir: Path, *, repo_root: Path) -> Path:
    """G2 ĐÃ DUYỆT theo hợp đồng HIỆN HÀNH (G2-2026.1) cho fixture tổng hợp — thay G2 kiểu cũ (checkpoint
    ``{"g2_status": "LOCKED"}`` + gói không attestation).

    VÌ SAO (07/10/2026, bác sĩ yêu cầu thu hẹp nhánh tương thích G2 kiểu cũ): gate_contract chỉ còn nhận gói G2 KHÔNG
    attestation khi phê duyệt được KÝ TRƯỚC mốc hợp đồng — fixture ký «bây giờ» phải dựng đúng như lệnh ký thật:
      • attestation sinh bằng CHÍNH ``approve_gate._prepare_g2_attestation`` (hàm lệnh ký G2 thật dùng — không tự
        chế khối), hợp lệ theo THIẾT KẾ đã chốt: RCT tuyển tiến cứu + đăng ký; SR/MA đăng ký + ngày bắt đầu tìm kiếm;
        thiết kế khác dữ liệu hồi cứu, không cần đăng ký. Dấu đầu vào (thiết kế + G1 + cỡ mẫu G3) tính trên trạng
        thái HIỆN TẠI của đề tài ⇒ gọi SAU khi đã dựng G0–G3;
      • checkpoint G2 ghi đúng các trường g2_quality_gate ghi khi đạt PASS_G2_APPROVED (bộ chấm G2 không được chấm
        lại trong test G5–G10; nguồn sự thật là attestation trong gói ĐÃ KÝ);
      • ký gói ĐÃ gắn attestation bằng vai IRB.
    Mã hội đồng/phê duyệt là mã GIẢ rõ ràng (PYTEST-…). Đăng ký của RCT dùng ``DANG_KY_THU_RCT`` (khớp khai báo G8 của
    chuỗi); SR/MA dùng mã giả PYTEST. Trả đường dẫn gói G2."""
    import approve_gate as AG  # noqa: PLC0415 — import lười (approve_gate kéo nhiều module)
    import g2_quality_gate as G2Q  # noqa: PLC0415

    goi = out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    goi.write_text("Hồ sơ đạo đức fixture tổng hợp. Cần bác sĩ kiểm chứng.\n", encoding="utf-8", newline="\n")
    thiet_ke, loi_thiet_ke = AG._thiet_ke_cho_g2(out_dir)
    assert not loi_thiet_ke, f"fixture G2: thiết kế chưa thống nhất: {loi_thiet_ke}"
    g2_meta = (GC.load_study_meta(out_dir).get("gate_params") or {}).get("G2") or {}
    hom_nay = date.today()
    tien_cuu = thiet_ke == "rct"
    can_dang_ky = tien_cuu or thiet_ke == "sr_ma"
    args = argparse.Namespace(
        study=study, reviewer_ref="PYTEST-G2-REVIEWER", scope="Kiểm thử hợp đồng G2 bằng dữ liệu tổng hợp",
        g2_ethics_decision="APPROVED", g2_ethics_committee_ref="PYTEST-HDDD-01", g2_approval_scope=None,
        g2_approval_number="PYTEST-IRB-0001",
        g2_approval_date=NGAY_DUYET_G2_RCT if tien_cuu else (hom_nay - timedelta(days=30)).isoformat(),
        g2_valid_until=(hom_nay + timedelta(days=365)).isoformat(), g2_no_expiry_confirmed=False,
        g2_protocol_version=str(g2_meta.get("protocol_version") or "1.0"),
        g2_icf_version=str(g2_meta.get("icf_version") or "1.0"), g2_icf_waiver_approved=False,
        g2_recruitment_mode="PROSPECTIVE_NEW_PARTICIPANTS" if tien_cuu else "RETROSPECTIVE_SECONDARY_DATA",
        g2_registration_status="REGISTERED" if can_dang_ky else "NOT_REQUIRED",
        g2_registry=(DANG_KY_THU_RCT["registry"] if tien_cuu else "Đăng ký thử (fixture)") if can_dang_ky else None,
        g2_registration_id=(DANG_KY_THU_RCT["registration_id"] if tien_cuu else "PYTEST-REG-0001")
        if can_dang_ky else None,
        g2_registration_date=(DANG_KY_THU_RCT["registration_date"] if tien_cuu
                              else (hom_nay - timedelta(days=60)).isoformat()) if can_dang_ky else None,
        g2_first_enrolment_date=DANG_KY_THU_RCT["first_enrolment_date"] if tien_cuu else None,
        g2_first_search_date=(hom_nay - timedelta(days=20)).isoformat() if thiet_ke == "sr_ma" else None,
    )
    noi_dung, loi = AG._prepare_g2_attestation(args, goi, goi.read_text(encoding="utf-8"), out_dir)
    assert noi_dung and not loi, f"fixture G2 ({thiet_ke}): attestation bị từ chối: {loi}"
    goi.write_text(noi_dung, encoding="utf-8", newline="\n")
    att = G2Q.extract_attestation(noi_dung) or {}
    dang_ky = att.get("registration") or {}
    (out_dir / "G2_checkpoint.json").write_text(json.dumps({
        "quality_contract_version": G2Q.QUALITY_CONTRACT_VERSION,
        "quality_gate": {"status": G2Q.STATUS_APPROVED},
        "gate_status": "PASS — G2 ĐÃ CÓ PHÊ DUYỆT IRB/IEC THẬT VÀ ĐĂNG KÝ HỢP LỆ (fixture tổng hợp)",
        "g2_status": "LOCKED",
        "g2_irb_number": att.get("approval_number"), "g2_approval_date": att.get("approval_date"),
        "g2_approval_valid_until": att.get("valid_until"),
        "g2_no_expiry_confirmed": att.get("no_expiry_confirmed") is True,
        "g2_protocol_version": att.get("approved_protocol_version"), "g2_icf_version": att.get("approved_icf_version"),
        "g2_icf_waiver_approved": att.get("icf_waiver_approved") is True,
        "g2_registration": dang_ky.get("registration_id"),
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    # 15/12/2026 (DAMOCLES 2005 — G2-AUTO-07/G5-AUTO-17): G2 ĐÃ DUYỆT của thử nghiệm can thiệp nghĩa là kế hoạch an toàn
    # đủ 5 mục đã qua G2 ⇒ fixture ghi bản đủ (mục 4 nói rõ không lập DSMB/DMC) khi tệp còn vắng hoặc còn ô [CẦN…]
    if G2Q.can_ke_hoach_an_toan(thiet_ke, GC.load_study_meta(out_dir)):
        kh = out_dir / G2Q.ten_ke_hoach_an_toan(study)
        if not kh.exists() or "[CẦN" in kh.read_text(encoding="utf-8"):
            kh.write_text(ke_hoach_an_toan_day_du(study), encoding="utf-8", newline="\n")
    append_signed_approval(study, goi, "G2", "IRB_ETHICS_COMMITTEE", repo_root=repo_root)
    return goi


#: Mục 4 kế hoạch an toàn fixture — nói rõ KHÔNG lập DSMB/DMC kèm lý do (DAMOCLES 2005; G2-AUTO-07 chấm mục này).
MUC4_KHONG_LAP_DMC = ("Không lập DSMB/DMC: can thiệp nguy cơ thấp, theo dõi ngắn, không phân tích giữa kỳ; chủ "
                      "nhiệm rà sổ biến cố hằng tháng và báo Hội đồng Đạo đức theo quy định.")


def ke_hoach_an_toan_day_du(study: str, noi_dung: str = "Nội dung chủ nhiệm đã điền và rà.",
                            muc4: str = MUC4_KHONG_LAP_DMC) -> str:
    """Kế hoạch an toàn G2 đủ 5 mục cho fixture: mục 4 mang câu khai rõ có/không lập DSMB/DMC (15/12/2026)."""
    import g2_quality_gate as G2Q  # noqa: PLC0415

    van = G2Q.khung_ke_hoach_an_toan(study)
    tieu_de_4 = dict(G2Q.MUC_KE_HOACH_AN_TOAN)["4"]
    van = van.replace(f"## {tieu_de_4}\n\n[CẦN — chủ nhiệm điền]", f"## {tieu_de_4}\n\n{muc4}", 1)
    assert muc4 in van, "fixture: khuôn mục 4 kế hoạch an toàn đã đổi"
    return van.replace("[CẦN — chủ nhiệm điền]", noi_dung)


def prepare_upstream_approvals(
    study: str,
    out_dir: Path,
    *,
    repo_root: Path,
) -> None:
    """Tạo checkpoint và approval G2/G4 hợp lệ cho fixture tổng hợp.

    SỬA 2026-07-30 (audit toàn diện G0-G10, G10-01 — CRITICAL): trước đây G4 chỉ ghi tay ``{"g4_status": "LOCKED"}`` —
    fixture phải dựng một G4 THẬT SỰ đạt ``PASS_G4_SAP_LOCKED``.

    SỬA 04/10/2026 (soát từng cổng G4): G4 nay CHẤM SỐNG G3 (G4-AUTO-12), đòi chứng chỉ khoá đã điền, estimand/§13–§15
    cho RCT và xác nhận gắn DẤU nội dung SAP (G4-HUMAN-08) — «G1/G3 checkpoint trơn + SAP generate() điền chuỗi cố
    định» không còn khoá được G4 (đúng luật). Fixture dựng chuỗi G0→G1→G3 ĐÃ CHỐT THẬT theo THIẾT KẾ của đề tài
    (tests/_chuoi_da_chot.py — thiết kế lấy từ G1 test tự ghi trước: design.internal_code hoặc design_code, mặc định
    cohort), giữ nguyên khoá riêng test đã ghi (G1_checkpoint, gate_params cổng khác), sinh SAP bằng run_g4_auto THẬT,
    điền như người thật, xác nhận G4 gắn dấu, ký bằng khoá RIÊNG nhóm STATISTICIAN — rồi TỰ KIỂM G4 chấm sống LOCKED
    (fixture hỏng thì lộ ngay ở đây, không lộ ở test G5–G10 phía sau).

    SỬA 07/10/2026 (thu hẹp nhánh tương thích G2 kiểu cũ): G2 dựng bằng ``ky_g2_hien_dai`` — attestation từ lệnh ký
    thật + checkpoint hiện đại, thay checkpoint ``{"g2_status": "LOCKED"}`` + gói không attestation.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import cong_song as CS  # noqa: PLC0415
    import g4_quality_gate as G4Q  # noqa: PLC0415
    import skill_standards as SK  # noqa: PLC0415
    from _chuoi_da_chot import (  # noqa: PLC0415
        dien_sap_g4,
        dung_g0_g3_da_chot,
        sinh_sap_g4_that,
        xac_nhan_g4,
    )

    g1_path = out_dir / "G1_checkpoint.json"
    g1_cu = _doc_json(g1_path)
    meta_cu = _doc_json(out_dir / "study_meta.json")
    tho = ((g1_cu.get("design") or {}).get("internal_code") if isinstance(g1_cu.get("design"), dict) else None) \
        or g1_cu.get("design_code") or "cohort"
    design_code = SK.ma_thiet_ke_chuoi(tho) or "cohort"
    dung_g0_g3_da_chot(out_dir, study, thiet_ke=design_code)
    # Giữ khoá riêng mà test đã ghi (vd specialist_modules ở G1, gate_params của cổng khác) — chuỗi chỉ làm chủ
    # G0/G1/G3.
    if g1_cu:
        g1_moi = _doc_json(g1_path)
        for khoa, gia_tri in g1_cu.items():
            if khoa != "design" and khoa not in g1_moi:
                g1_moi[khoa] = gia_tri
        g1_path.write_text(json.dumps(g1_moi, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    if meta_cu:
        meta_moi = _doc_json(out_dir / "study_meta.json")
        for khoa, gia_tri in meta_cu.items():
            if khoa == "gate_params" and isinstance(gia_tri, dict):
                for cong, khoi in gia_tri.items():
                    meta_moi.setdefault("gate_params", {}).setdefault(cong, khoi)
            else:
                meta_moi.setdefault(khoa, gia_tri)
        (out_dir / "study_meta.json").write_text(json.dumps(meta_moi, ensure_ascii=False, indent=2),
                                                 encoding="utf-8", newline="\n")

    # 07/10/2026: G2 theo hợp đồng HIỆN HÀNH (attestation từ lệnh ký thật) — G2 kiểu cũ ký «bây giờ» không còn được
    # gate_contract nhận (nhánh tương thích chỉ còn cho phê duyệt ký trước mốc G2-2026.1).
    ky_g2_hien_dai(study, out_dir, repo_root=repo_root)

    g4_artifact = sinh_sap_g4_that(out_dir, study)
    sap_text = dien_sap_g4(g4_artifact.read_text(encoding="utf-8"))
    g4_artifact.write_text(sap_text, encoding="utf-8", newline="\n")
    xac_nhan_g4(out_dir, sap_text)

    # Khóa RIÊNG nhóm STATISTICIAN — bắt buộc để G4-HUMAN-02 (mức bảo đảm khóa ký) đạt PASS; ký bằng khóa CHUNG chỉ
    # đạt REVIEW nên KHÔNG BAO GIỜ tới được PASS_G4_SAP_LOCKED (đúng thiết kế, mirror G8-HUMAN-03).
    base_key = os.environ.get("EBM_GATE_KEY_PATH")
    if base_key:
        role_key_path = Path(base_key).with_name(Path(base_key).name + "_STATISTICIAN")
        if not role_key_path.exists():
            role_key_path.write_text("pytest-g4-statistician-role-key", encoding="utf-8", newline="\n")

    append_signed_approval(
        study,
        g4_artifact,
        "G4",
        "METHODS_STATISTICS_REVIEWER",
        repo_root=repo_root,
    )
    CS.xoa_dem()
    bao_cao = G4Q.evaluate_study(study, out_dir, repo_root=repo_root, write=False)
    chua_dat = [(c["id"], c["evidence"][:120]) for c in bao_cao["automatic_criteria"] + bao_cao["approval_criteria"]
                if c["status"] != "PASS"]
    assert bao_cao["status"] == G4Q.STATUS_LOCKED, f"fixture G4 ({design_code}) chưa khoá: {chua_dat}"
    CS.xoa_dem()


def ghi_ban_go_bang_tong_hop(out_dir: Path, transcript_ids) -> Path:
    """Bản gỡ băng TỔNG HỢP đã khử định danh + TRANSCRIPT_manifest.json hợp lệ (G5-08) cho đề tài định tính trong test:
    tệp chỉ đọc, băm sha256 đúng, deidentified=true, reviewer_ref là mã (không PII), nội dung không mang mẫu PII."""
    thu_muc = Path(out_dir) / "06_ban_go_bang"
    thu_muc.mkdir(parents=True, exist_ok=True)
    muc = []
    for tid in transcript_ids:
        tep = thu_muc / f"{tid}.txt"
        if tep.exists():
            os.chmod(tep, stat.S_IRUSR | stat.S_IWUSR)
        tep.write_text(f"Người tham gia {tid} kể về trải nghiệm chờ khám và lời giải thích của nhân viên "
                       "(dữ liệu tổng hợp cho kiểm thử, không có thông tin định danh).", encoding="utf-8", newline="\n")
        os.chmod(tep, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        muc.append({"transcript_id": tid, "file": f"06_ban_go_bang/{tid}.txt",
                    "sha256": hashlib.sha256(tep.read_bytes()).hexdigest(), "deidentified": True,
                    "reviewer_ref": "PYTEST-QR-01"})
    path = Path(out_dir) / G5Q.TRANSCRIPT_MANIFEST_JSON
    path.write_text(json.dumps({"schema_version": "G5-TRANSCRIPT-2026.1", "transcripts": muc}, ensure_ascii=False,
                               indent=2), encoding="utf-8", newline="\n")
    return path


NGUONG_SAI_FIXTURE = {"ty_le_toi_da": 0.01, "khai_luc": "2026-01-15T08:00:00+07:00",
                      "can_cu": "PI và người quản trị dữ liệu khai trong DMP trước khi nhập (fixture)"}


def khai_nguong_sai_nhap_lieu(out_dir: Path, nguong: Optional[dict] = None) -> None:
    """Ghi gate_params.G5.nguong_sai_nhap_lieu (G5-AUTO-14) vào study_meta — gộp sâu, giữ khoá khác của G5. Fixture
    hợp lệ phải có ngưỡng khai TRƯỚC số đo kiểm mẫu (kiem_luc = hôm nay)."""
    p = Path(out_dir) / "study_meta.json"
    meta = _doc_json(p)
    g5 = meta.setdefault("gate_params", {}).setdefault("G5", {})
    g5.setdefault("nguong_sai_nhap_lieu", dict(nguong or NGUONG_SAI_FIXTURE))
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def khai_thoi_gian_thu_thap(out_dir: Path) -> None:
    """Ghi gate_params.G5.thoi_gian_thu_thap như chủ nhiệm khai trước khi khoá dữ liệu (24/12/2026): kỳ thu thập THẬT
    nằm sau ngày Hội đồng duyệt ở `ky_g2_hien_dai` và trước ngày khoá; thử nghiệm khai thêm ngày tuyển người cuối.
    Khoảng dự kiến của đề cương fixture (2027–2028) không được in như kỳ đã diễn ra. Đã khai thì giữ nguyên."""
    p = Path(out_dir) / "study_meta.json"
    meta, hom_nay = _doc_json(p), date.today()
    khai = {"tu": (hom_nay - timedelta(days=20)).isoformat(), "den": (hom_nay - timedelta(days=1)).isoformat()}
    if _doc_json(Path(out_dir) / "G2_checkpoint.json").get("g2_registration") == DANG_KY_THU_RCT["registration_id"]:
        khai = {**khai, "tu": DANG_KY_THU_RCT["first_enrolment_date"], "tuyen_den": "2026-05-31"}
    meta.setdefault("gate_params", {}).setdefault("G5", {}).setdefault("thoi_gian_thu_thap", khai)
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


#: Phán xét ROB-ME 2023 mẫu của nhóm tổng quan cho phép gộp chính (G6-AUTO-18, 15/12/2026) — fixture hợp lệ của
#: tổng quan có gộp phải khai, như thống kê viên bật mô hình chính; máy không tự gán mức.
ROB_ME_FIXTURE = [{
    "tong_hop": "Kết cục chính — can thiệp so với chứng (thước đo gộp theo SAP)",
    "ket_qua_biet_vang": "Không có nghiên cứu đủ điều kiện nào thiếu kết quả cho phép gộp này.",
    "ket_qua_chua_biet_vang": "Đã đối chiếu sổ đăng ký thử nghiệm và đề cương từng nghiên cứu; không thấy kết quả "
                              "định trước bị bỏ.",
    "phan_doan": "thap",
    "ly_do": "Mọi nghiên cứu đủ điều kiện đều góp kết quả; không có dấu hiệu báo cáo chọn lọc.",
}]


def khai_rob_me_g6(out_dir: Path, rob_me: Optional[list] = None) -> None:
    """Ghi gate_params.G6.rob_me (ROB-ME 2023, G6-AUTO-18) vào study_meta — giữ khoá khác của G6."""
    p = Path(out_dir) / "study_meta.json"
    meta = _doc_json(p)
    meta.setdefault("gate_params", {}).setdefault("G6", {})["rob_me"] = list(rob_me or ROB_ME_FIXTURE)
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def prepare_clean_g5_study(
    study: str,
    source_data: Path,
    *,
    exports_root: Path,
    repo_root: Path,
    extra_date_columns: frozenset[str] = frozenset(),
    extra_text_columns: frozenset[str] = frozenset(),
    query_resolutions_path: Optional[Path] = None,
) -> dict:
    """Bộ công cụ G5 + chuỗi G0→G4 đã chốt + nạp + làm sạch (chưa khoá). Trả {out_dir, clean_path, query_log,
    dictionary_path, cleaning} để test khoá bằng lock_g5_fixture — kể cả các ca khoá bị từ chối (04/10/2026)."""
    out_dir = exports_root / study
    with Path(source_data).open("r", encoding="utf-8-sig", newline="") as handle:
        source_fields = set(csv.DictReader(handle).fieldnames or [])
    id_field = (
        "record_id"
        if "record_id" in source_fields
        else "study_subject_id"
        if "study_subject_id" in source_fields
        else "record_id"
    )
    dictionary_path = write_g5_toolkit(
        study,
        out_dir,
        id_field=id_field,
        extra_date_columns=extra_date_columns,
        extra_text_columns=extra_text_columns,
    )
    prepare_upstream_approvals(study, out_dir, repo_root=repo_root)
    khai_nguong_sai_nhap_lieu(out_dir)

    loaded_dictionary = CLEAN._load_dictionary(dictionary_path)
    exempt_date_columns = frozenset(
        RDI._normalize_header(str(rule["name"]))
        for rule in (loaded_dictionary.get("variables") or [])
        if isinstance(rule, dict) and rule.get("type") == "date" and rule.get("name")
    )

    intake = RDI.import_dataset(
        study,
        source_data,
        exports_root=exports_root,
        exempt_date_columns=exempt_date_columns,
    )
    assert intake["status"] == RDI.READY_STATUS, intake
    raw_path = out_dir / intake["raw_readonly_path"]
    cleaning = CLEAN.clean_dataset(
        study,
        raw_path,
        dictionary_path=dictionary_path,
        exports_root=exports_root,
        query_resolutions_path=query_resolutions_path,
    )
    assert cleaning["status"] == CLEAN.CLEAN_READY_STATUS, cleaning
    return {
        "out_dir": out_dir,
        "clean_path": out_dir / cleaning["clean_dataset_path"],
        "query_log": out_dir / cleaning["query_log"],
        "dictionary_path": dictionary_path,
        "cleaning": cleaning,
    }


def lock_g5_fixture(study: str, ctx: dict, *, exports_root: Path, repo_root: Path, **ghi_de) -> dict:
    """lock_dataset với đủ mười xác nhận của người (G5-07 thêm audit trail); `ghi_de` thay từng tham số."""
    kwargs = dict(
        lock_date=datetime.now().date().isoformat(),
        reviewer_role="DATA_GOVERNANCE_QA_REVIEWER",
        reviewer_ref="PYTEST-G5-DATA-REVIEWER",
        sap_version="1.0",
        query_log=ctx["query_log"],
        dictionary_path=ctx["dictionary_path"],
        cleaning_report_path=ctx["out_dir"] / CLEAN.REPORT_NAME,
        exports_root=exports_root,
        repo_root=repo_root,
        confirm_deidentified=True,
        confirm_clean_copy=True,
        confirm_no_open_query=True,
        confirm_sap_locked=True,
        confirm_dictionary_crf_aligned=True,
        confirm_access_control_reviewed=True,
        confirm_backup_restore_tested=True,
        confirm_retention_plan=True,
        confirm_protocol_deviations_reconciled=True,
        confirm_audit_trail_reviewed=True,
    )
    kwargs.update(ghi_de)
    return LAD.lock_dataset(study, ctx["clean_path"], **kwargs)


def prepare_locked_g5_study(
    study: str,
    source_data: Path,
    *,
    exports_root: Path,
    repo_root: Path,
    approve_g5: bool = True,
    extra_date_columns: frozenset[str] = frozenset(),
    extra_text_columns: frozenset[str] = frozenset(),
    truoc_khi_khoa=None,
    ky_vong: Optional[str] = None,
    query_resolutions_path: Optional[Path] = None,
) -> tuple[Path, dict]:
    """Chạy intake -> cleaning -> lock -> approval G5 cho dữ liệu tổng hợp.

    `extra_date_columns`: tên cột NGHIÊN CỨU trong `source_data` đã khai
    tường minh kiểu "date" ở nơi khác (vd data_dictionary.json của pipeline
    pseudonymize) — được ghi vào CHÍNH dictionary REDCap canonical mà
    `write_g5_toolkit()` sinh ra, để cả bước quét PII (intake/clean/lock)
    LẪN `g5_quality_gate.evaluate_study()` (vốn đọc dictionary ở đường dẫn
    canonical để chấm G5-AUTO-02..09) đều thấy ĐÚNG MỘT dictionary — tránh
    lệch hash nếu dùng hai file dictionary khác nhau cho hai việc.

    04/10/2026 (soát từng cổng G5): `extra_text_columns` khai thêm cột văn bản; `truoc_khi_khoa(out_dir)` chạy ngay
    trước lock_dataset (sửa DMP/hồ sơ vận hành/bản gỡ băng như người thật); `ky_vong` = trạng thái G5 mong đợi sau khoá
    (mặc định READY_FOR_G5_APPROVAL) — khác READY thì không ký G5.
    """
    ctx = prepare_clean_g5_study(
        study,
        source_data,
        exports_root=exports_root,
        repo_root=repo_root,
        extra_date_columns=extra_date_columns,
        extra_text_columns=extra_text_columns,
        query_resolutions_path=query_resolutions_path,
    )
    out_dir = ctx["out_dir"]
    khai_thoi_gian_thu_thap(out_dir)
    if truoc_khi_khoa is not None:
        truoc_khi_khoa(out_dir)
    manifest = lock_g5_fixture(study, ctx, exports_root=exports_root, repo_root=repo_root)
    assert manifest["status"] == LAD.LOCKED_STATUS, manifest.get("blockers")
    report = G5Q.evaluate_study(
        study,
        out_dir,
        repo_root=repo_root,
        write=True,
    )
    ky_vong = ky_vong or G5Q.STATUS_READY
    assert report["status"] == ky_vong, [(c["id"], c["evidence"][:160]) for c in report["automatic_criteria"]
                                         if c["status"] != "PASS"]
    if approve_g5 and ky_vong == G5Q.STATUS_READY:
        append_signed_approval(
            study,
            out_dir / "G5_checkpoint.json",
            "G5",
            "DATA_GOVERNANCE_QA_REVIEWER",
            repo_root=repo_root,
        )
        report = G5Q.evaluate_study(
            study,
            out_dir,
            repo_root=repo_root,
            write=True,
        )
        assert report["status"] == G5Q.STATUS_LOCKED, report
    locked_path = out_dir / manifest["locked_dataset_path"]
    return locked_path, report


def bat_mo_hinh_chinh_g6(out_dir: Path) -> bool:
    """Mô phỏng THỐNG KÊ VIÊN hoàn thiện `scripts/03_analysis.R` (F15, 16/10/2026): bộ sinh G6 để công thức mô hình ở
    dạng chú thích; G6-AUTO-09 nay chỉ đếm dòng THI HÀNH. Bỏ dấu `#` ở dòng mô hình chính ĐẦU TIÊN cổng nhận diện được.
    Trả True nếu đã bật một dòng."""
    import g6_quality_gate as G6Q  # noqa: PLC0415

    p = Path(out_dir) / "scripts" / "03_analysis.R"
    if not p.is_file():
        return False
    dong = p.read_text(encoding="utf-8").split("\n")
    # 23/11/2026: từ 22/11 bộ sinh G6 đã tự bật dòng mô hình chính ◆ (run_g6_auto.bat_dong_thi_hanh). Bật THÊM dòng chú
    # thích đầu tiên khớp mẫu sẽ chạy song song một mô hình THAY THẾ (vd ◇ clogit của bệnh–chứng, nằm trước ◆ glm) —
    # trước đây clogit bị tính là «logistic» nên lỗi này bị che; nay clogit là họ riêng (logistic_dk).
    if any(not d.lstrip().startswith("#") and any(bt.search(d) for _, bt in G6Q._HO_SCRIPT) for d in dong):
        return False
    for i, d in enumerate(dong):
        if not d.lstrip().startswith("#"):
            continue
        ung_vien = d.lstrip().lstrip("#").strip()
        if ung_vien and any(bt.search(ung_vien) for _, bt in G6Q._HO_SCRIPT):
            dong[i] = ung_vien
            p.write_text("\n".join(dong), encoding="utf-8", newline="\n")
            return True
    return False
