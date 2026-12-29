#!/usr/bin/env python3
"""
run_g6_auto.py — Cổng G6: Phân tích thống kê (Statistical Analysis) — NÂNG CẤP 75%
Chạy SAU khi thu thập dữ liệu xong và khóa DB (G5).
- Đọc G5 REDCap dictionary → tự phát hiện tên biến thật
- Sinh R scripts với tên biến thật (không [CẦN TÊN BIẾN])
- Sinh run_analysis_cli.py — Python CLI phân tích đầy đủ (pandas/lifelines/statsmodels)
- Sinh sensitivity_analysis.py — E-value, subgroup, complete case vs MI
- Mức tự động: 75%
"""
import argparse
import csv
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# Thư mục gốc dự án
BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bien_phai_sinh as _BPS  # noqa: E402  (biến phái sinh có công thức — F1, 14/11/2026)
import g6_quality_gate as G6Q  # noqa: E402  (bộ đọc SAP + phép kiểm khoá G4 dùng CHUNG với bộ chấm — 04/10/2026)
import g6_trong_so_survey as TSS  # noqa: E402  (trọng số hậu phân tầng + giới hạn người bỏ về theo SAP — 12/11/2026)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import ten_de_tai as TDT  # noqa: E402  (tên đề tài chính thức — 15/11/2026)

# Kết cục NHỊ PHÂN (tỷ lệ tích luỹ, không có trục thời gian) — G3 cho rct/cohort tính cỡ mẫu bằng hai tỷ lệ với các
# effect_type này. VÁ 04/10/2026 (soát từng cổng, G6-04): trước đây chúng rơi vào nhánh Cox + Kaplan–Meier.
_KET_CUC_NHI_PHAN = frozenset({"RR", "OR", "ARR%", "ARR", "NI_PROPORTION"})

# ─────────────────────────────────────────────
# PHÁT HIỆN BIẾN TỰ ĐỘNG TỪ REDCAP DICTIONARY
# ─────────────────────────────────────────────

# Từ khóa nhận dạng loại biến
_EXPOSURE_KEYWORDS   = ["sglt2", "arm", "exposure", "treatment", "drug", "intervention", "group", "phoi_nhiem"]
_OUTCOME_KEYWORDS    = ["hosp", "death", "event", "outcome", "endpoint", "ket_cuc", "primary_outcome",
                        "readmit", "incident", "complication"]  # "incident"/"complication" mở rộng bao
                        # phủ fallback cho bundle không phải tim mạch (vd incident_t2dm) khi Section
                        # Header không có sẵn (nguồn CSV ngoài/chỉnh tay) — cơ chế chính vẫn là Section
                        # Header ưu tiên trước, đây chỉ là lớp phòng thủ thứ hai.
#: thiết kế mỗi người đo MỘT lần — không có thời gian theo dõi để dò theo từ khoá
THIET_KE_KHONG_THEO_DOI = frozenset({"cross_sectional", "diagnostic"})
_TIME_KEYWORDS       = ["time", "follow", "duration", "months", "days", "years", "thoi_gian", "theo_doi"]
_DEMO_KEYWORDS       = ["age", "sex", "gender", "tuoi", "gioi", "education", "race", "ethnicity"]
# SỬA: "nt_pro" không khớp "nt_probnp" sau khi đổi sang token-boundary regex
# (ký tự "b" ngay sau "nt_pro" phá lookahead bên phải — "nt_pro" vốn dùng
# như tiền tố, không phải token trọn vẹn). Dùng "nt_probnp" đầy đủ. Đồng
# thời bổ sung nyha/bp_sys/bp_dia/heart_rate/k_serum — các biến lâm sàng
# nền CỐT LÕI của suy tim (đặc biệt kali máu khi phối hợp SGLT2i+MRA) từng
# bị bỏ sót hoàn toàn khỏi mọi danh sách, khiến Cox model hiệu chỉnh thiếu
# các yếu tố gây nhiễu tim mạch quan trọng nhất.
_LAB_KEYWORDS        = ["egfr", "creatinine", "hba1c", "bmi", "sbp", "dbp", "bnp", "nt_probnp", "lvef",
                        "cholesterol", "ldl", "hdl", "glucose", "hemoglobin", "hgb", "wbc", "plt",
                        "nyha", "bp_sys", "bp_dia", "heart_rate", "k_serum", "potassium"]
_COMORBID_KEYWORDS   = ["dm", "htn", "af", "cad", "ckd", "copd", "chf", "diabetes", "hypert",
                        "benh_nen", "tien_su", "comorbid", "baseline_disease", "stroke", "tia"]


#: Tên biến sẽ được nhúng THẲNG làm định danh cột trong code R/Python sinh ra
#: (`by = "{exposure}"`, `df["{outcome}"]`...). Đây là LỚP PHÒNG THỦ THỨ HAI
#: (2026-07-29, soi cổng G6) — độc lập với việc sửa thuật toán đoán delimiter
#: ở trên: nếu vì lý do nào khác (file dictionary chỉnh tay, định dạng lạ...)
#: mà tên biến phát hiện được vẫn không phải một định danh hợp lệ, phải DỪNG
#: thay vì âm thầm sinh ra script vỡ cú pháp mà guardrail() không bắt được
#: (guardrail chỉ kiểm PII/hardcode/claim-LOCKED/disclaimer, không kiểm cú pháp).
_VALID_R_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")


def _reject_if_variable_names_invalid(v: dict) -> None:
    bad = {
        role: name
        for role, name in (
            ("exposure", v.get("exposure")),
            ("outcome", v.get("outcome")),
            ("time_col", v.get("time_col")),
            ("su_kien_col", v.get("su_kien_col")),
            ("cap_truoc", v.get("cap_truoc")),
        )
        if name and not _VALID_R_IDENTIFIER.match(str(name))
    }
    bad.update({
        f"covariate[{i}]": c
        for i, c in enumerate(v.get("covariates") or [])
        if not _VALID_R_IDENTIFIER.match(str(c))
    })
    if bad:
        print("\n✗ DỪNG: tên biến phát hiện được KHÔNG phải định danh hợp lệ — "
              "sinh script R/CLI sẽ vỡ cú pháp mà không ai được cảnh báo.")
        for role, name in bad.items():
            print(f"   {role} = {name!r}")
        print("   Nguyên nhân thường gặp: G5_REDCap_dictionary_<study>.csv sai định dạng, "
              "hoặc bị sửa tay làm lệch cột. Kiểm lại file dictionary trước khi chạy lại G6.")
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)


def bien_phai_sinh_da_biet(out: Path, study: str) -> tuple[dict[str, str], Optional[str]]:
    """F1 (14/11/2026): biến phái sinh CÓ công thức hợp lệ (tính được) trong `_bien-phai-sinh.csv` ⇒ {tên: trạng thái
    duyệt}. Biến chưa có công thức / lỗi công thức KHÔNG có trong kết quả (không được coi là biến đã biết). Trả kèm lý do
    khi tệp không đọc được."""
    try:
        ps = _BPS.doc_dac_ta(out)
        if not ps:
            return {}, None
        kq = _BPS.kiem_dac_ta(ps, _BPS.doc_danh_muc_tu_dien(out, study))
    except (_BPS.LoiCongThuc, _BPS.KhongDoDuoc) as e:
        return {}, str(e)
    return {t: kq.trang_thai[t] for t in kq.thu_tu}, None


def detect_variables_from_redcap(csv_path: Path, design_code: Optional[str] = None) -> dict:
    """
    Đọc G5 REDCap dictionary → phát hiện tên biến theo vai trò.
    Hỗ trợ 2 định dạng:
      - Chuẩn CSV (dấu phẩy): "Variable Name","Form Name",...
      - Định dạng / delimiter: record_id / Admin / ... / text / label / ...
    `design_code` (THÊM 15/11/2026, sửa theo thẩm định PR #260): thiết kế đã giải quyết của đề tài — chỉ dùng để
    bật/tắt đường dò biến phân nhóm theo mục ngẫu nhiên hoá (`_bien_phan_nhom_tu_muc`); None = không biết (gọi trực
    tiếp, test cũ) ⇒ chỉ nhận tiêu đề mục ngẫu nhiên hoá KHÔNG mơ hồ.
    Trả về dict: exposure, outcome, time_col, covariates, all_vars.
    """
    result = {
        "exposure":      None,
        "outcome":       None,
        "time_col":      None,
        "covariates":    [],
        "all_vars":      [],
        "design_code":   design_code,
        "detection_log": [],
        # THÊM 2026-09-01 (nhánh kết cục THỨ BẬC — proportional odds): 3 khoá mới
        # phải có mặt ở MỌI đường thoát (kể cả early-return khi CSV thiếu/ngắn)
        # để consumer .get() không phân biệt được "chưa quét" với "quét không ra".
        "outcome_levels": [],   # mã số các mức của biến kết cục (đọc cột Choices)
        "cluster_col":    None, # biến cụm (bàn khám/cluster) cho SE robust theo chùm
        "mode_var":       None, # biến phương thức trả lời (tự điền/hỗ trợ ghi) — SAP §9
    }

    if not csv_path.exists():
        result["detection_log"].append(f"⚠️  REDCap CSV không tồn tại: {csv_path}")
        return result

    try:
        text = csv_path.read_text(encoding="utf-8")
    except Exception as e:
        result["detection_log"].append(f"⚠️  Không đọc được CSV: {e}")
        return result

    lines = [line.rstrip("\n\r") for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        result["detection_log"].append("⚠️  CSV quá ngắn (< 2 dòng)")
        return result

    # Xác định delimiter: "," hoặc " / " hoặc tab.
    # SỬA 2026-07-29 (soi cổng G6, phát hiện CRITICAL — tái hiện được 100% bằng
    # tích hợp G5→G6 thật): quy tắc cũ "có ' / ' trong dòng đầu thì dùng ' / '"
    # SAI với chính CSV chuẩn mà run_g5_auto.py::generate_csv() sinh ra — header
    # 18 cột REDCap chuẩn có TÊN CỘT ĐẦU TIÊN literally là "Variable / Field
    # Name", nên dòng đầu LUÔN chứa " / " dù toàn bộ file là CSV phân tách bằng
    # dấu phẩy. Hậu quả tái hiện được: detect_variables_from_redcap() coi cả
    # dòng CSV là một "trường" duy nhất, exposure/outcome trở thành NGUYÊN CẢ
    # DÒNG CSV, và script R/CLI sinh ra vỡ cú pháp hoàn toàn — trong khi
    # guardrail() (chỉ kiểm PII/hardcode/claim-LOCKED/disclaimer) vẫn báo PASS.
    # Sửa: đếm SỐ CỘT thực tế mà mỗi delimiter ứng viên tách được, chọn delimiter
    # cho ra NHIỀU CỘT NHẤT. Định dạng ĐÚNG luôn tách ra đủ số trường thật (18
    # cột qua dấu phẩy, hoặc nhiều trường qua " / " ở định dạng cũ); định dạng
    # SAI chỉ tình cờ khớp một lần (đúng 1 dấu " / " nằm trong tên cột).
    first_line = lines[0]

    def _col_count(line: str, delim: str) -> int:
        if delim == ",":
            try:
                return len(list(csv.reader([line]))[0])
            except Exception:  # noqa: BLE001
                return 0
        return len(line.split(delim))

    _candidates = {d: _col_count(first_line, d) for d in (",", " / ", "\t")}
    delimiter = max(_candidates, key=_candidates.get)
    if _candidates[delimiter] < 2:
        delimiter = ","  # không tách được gì bằng ứng viên nào → coi là 1 cột CSV

    def split_row(line: str):
        """Tách dòng theo delimiter, trim whitespace từng field."""
        if delimiter == ",":
            # Dùng csv.reader để xử lý quoted fields
            parts = list(csv.reader([line]))[0]
        else:
            parts = line.split(delimiter)
        return [p.strip() for p in parts]

    header_parts = split_row(lines[0])

    # Tìm vị trí cột Variable Name, Field Label, Section Header trong header
    # Định dạng chuẩn REDCap: col0=Variable, col4=Field Label (hoặc col1 nếu dùng / delimiter)
    var_col     = 0
    label_col   = 4   # default cho CSV chuẩn
    section_col = 2   # "Section Header" — SỬA: trước đây KHÔNG đọc cột này,
                       # chỉ dựa vào keyword-match tên biến để đoán outcome/
                       # covariate. Section Header ghi rõ "Kết cục chính" /
                       # "Kết cục phụ" / "Phơi nhiễm..." — tín hiệu cấu trúc
                       # đáng tin hơn nhiều so với đoán từ khóa trong tên biến.

    header_lower = [h.lower() for h in header_parts]
    for i, h in enumerate(header_lower):
        if "variable" in h and "name" in h:
            var_col = i
        elif h.startswith("variable"):
            var_col = i
    for i, h in enumerate(header_lower):
        if "field label" in h or "label" in h:
            label_col = i
            break
    for i, h in enumerate(header_lower):
        if "section" in h:
            section_col = i
            break

    # THÊM 2026-09-01: cột Field Type + Choices — cần cho phát hiện kết cục
    # THỨ BẬC (số mức từ "1, Rất không hài lòng | ... | 5, Rất hài lòng").
    # Mặc định 3/5 đúng với CẢ layout REDCap 18 cột chuẩn LẪN định dạng " / "
    # cũ của G5 (cùng thứ tự: var, form, section, type, label, choices).
    type_col, choices_col = 3, 5
    for i, h in enumerate(header_lower):
        if "field type" in h:
            type_col = i
            break
    for i, h in enumerate(header_lower):
        if "choices" in h:
            choices_col = i
            break

    # Nếu dùng " / " delimiter: cột 0=Variable, cột 2=Section, cột 4=Field Label
    # (đúng với định dạng G5 của hệ thống này)
    if delimiter == " / ":
        var_col     = 0
        section_col = 2
        label_col   = 4
        type_col    = 3
        choices_col = 5

    all_vars = []
    # Biến hành chính không dùng làm predictor
    skip_vars = {
        "record_id", "complete_flag", "comments", "consent_date", "site_id",
        "ae", "ltfu_reason", "visit_date", "admin",
        "protocol_deviation", "ltfu", "censor_reason",
        "ae_any", "ae_grade", "sae_any",   # biến an toàn, không phải covariate lâm sàng
    }

    # Từ điển phụ cho nhánh thứ bậc: field type + choices theo TỪNG biến
    # (chỉ đọc, không đổi cấu trúc all_vars 3 phần tử mà nhiều vòng lặp
    # phía dưới và test cũ đang dựa vào).
    type_by_var: dict = {}
    choices_by_var: dict = {}

    for line in lines[1:]:
        parts = split_row(line)
        if not parts:
            continue
        var_name = parts[var_col].strip() if len(parts) > var_col else ""
        label    = parts[label_col].strip() if len(parts) > label_col else ""
        section  = parts[section_col].strip() if len(parts) > section_col else ""
        if not var_name or var_name.startswith("#"):
            continue
        if var_name.lower() in skip_vars:
            continue
        type_by_var[var_name]    = (parts[type_col].strip().lower()
                                    if len(parts) > type_col else "")
        choices_by_var[var_name] = (parts[choices_col].strip()
                                    if len(parts) > choices_col else "")
        all_vars.append((var_name, label, section))

    # Forward-fill Section Header: quy ước REDCap chỉ ghi tên section ở DÒNG
    # ĐẦU của nhóm, các dòng sau cùng nhóm để trống (hiển thị dạng nhóm trên
    # UI REDCap) — nếu không forward-fill, các biến phái sinh cùng nhóm với
    # kết cục chính (vd incident_t2dm_date đi ngay sau incident_t2dm) sẽ có
    # section rỗng và lọt qua bộ lọc loại trừ "Kết cục" ở dưới.
    last_section = ""
    filled_vars = []
    for var_name, label, section in all_vars:
        if section:
            last_section = section
        filled_vars.append((var_name, label, last_section))
    all_vars = filled_vars

    result["all_vars"] = [v for v, _, _ in all_vars]
    result["kieu_bien"] = dict(type_by_var)  # 22/11/2026: 01_cleaning.R chuyển kiểu theo từ điển G5
    # 06/12/2026 (M2 — trọn vòng thuan_tap_canh_tranh): chuỗi Choices theo biến — nguy cơ cạnh tranh kiểm mã sự kiện
    # 0/1/2 của biến vai «su_kien» ngay khi sinh script (ap_canh_tranh), không đợi tới lúc chạy
    result["lua_chon_bien"] = dict(choices_by_var)

    def _section_is(section: str, *needles: str) -> bool:
        s = section.lower()
        return any(n in s for n in needles)

    # Hậu tố gợi ý "tiền sử" / "baseline" → không phải biến can thiệp
    _HISTORY_SUFFIXES = ("_pre", "_prior", "_history", "_hx", "_before", "_baseline")

    def _score(var_name, label, keywords):
        """
        Điểm heuristic: tên biến hoặc nhãn chứa từ khóa NHƯ MỘT TOKEN riêng
        biệt (ranh giới là ký tự không phải chữ/số — kể cả underscore/space),
        KHÔNG PHẢI substring bất kỳ vị trí nào.
        SỬA: substring matching cũ để "dm" khớp nhầm bên trong "incident_t2dm"
        (biến kết cục của bundle chuyển hóa, không phải bệnh nền), và "age"
        khớp nhầm bên trong "stage" (vd biến "cancer_stage"). Token-boundary
        matching giải quyết cả lớp lỗi này thay vì chỉ vá riêng "dm".
        """
        combo = (var_name + " " + label).lower()
        def _token_match(kw):
            pattern = r'(?<![a-z0-9])' + re.escape(kw) + r'(?![a-z0-9])'
            return re.search(pattern, combo) is not None
        return sum(1 for kw in keywords if _token_match(kw))

    def _is_history_var(var_name: str) -> bool:
        """True nếu biến là tiền sử/trước tuyển (không phải biến can thiệp hiện tại)."""
        vl = var_name.lower()
        return any(vl.endswith(sfx) for sfx in _HISTORY_SUFFIXES)

    # Phát hiện biến phơi nhiễm — ƯU TIÊN Section Header ("Phơi nhiễm...")
    # trước, chỉ fallback về keyword-match tên biến khi không có tín hiệu này.
    # Lý do: keyword list (_EXPOSURE_KEYWORDS) không thể liệt kê hết mọi tên
    # biến can thiệp có thể có (vd "intervention_type" của bundle chuyển hóa
    # mới không nằm trong bất kỳ danh sách từ khóa nào), trong khi Section
    # Header do chính G5 gắn nhãn "Phơi nhiễm..." luôn đúng theo cấu trúc CRF.
    # SỬA 16/10/2026 (diễn tập C1a, F8): tiêu đề mục KHAI phơi nhiễm khi BẮT ĐẦU bằng «Phơi nhiễm»/«Exposure» (G5 gắn
    # «Phơi nhiễm SGLT2i», «Phơi nhiễm/Can thiệp (…)»; bộ biến C1a «Phơi nhiễm thời gian chờ …»). Khớp CHỨA từng lấy
    # nhầm biến kỳ vọng có tiêu đề «… là biến TRƯỚC phơi nhiễm …» (đứng trước) làm phơi nhiễm chính.
    section_exp = [v for v, _label, s in all_vars if s.strip().lower().startswith(("phơi nhiễm", "exposure"))]
    # THÊM 15/11/2026 (giả lập RCT lần 2, N6): RCT ghi biến PHÂN NHÓM dưới mục «Ngẫu nhiên hoá»/«Phân bổ»/
    # «Randomisation» — không bắt đầu bằng «Phơi nhiễm», tên tiếng Việt («nhom») không khớp từ khoá tiếng Anh ⇒ khuôn
    # từng rơi về tên dự phòng 'exposure'. Tín hiệu CẤU TRÚC thắng từ khoá, cùng lý lẽ với mục «Phơi nhiễm».
    bien_phan_nhom = None if section_exp else _bien_phan_nhom_tu_muc(all_vars, type_by_var, design_code)
    if section_exp:
        best_exp = section_exp[0]
        result["exposure"] = best_exp
        result["detection_log"].append(f"✅ Phơi nhiễm (từ Section Header): {best_exp}")
    elif bien_phan_nhom:
        result["exposure"] = bien_phan_nhom
        result["detection_log"].append(
            f"✅ Biến phân nhóm (từ Section Header ngẫu nhiên hoá/phân bổ): {bien_phan_nhom}")
    else:
        best_exp, best_score = None, 0
        for var, label, _sec in all_vars:
            s = _score(var, label, _EXPOSURE_KEYWORDS)
            if _is_history_var(var):
                s = max(0, s - 1)   # giảm điểm nếu là biến tiền sử
            if s > best_score:
                best_exp, best_score = var, s
        if best_exp:
            result["exposure"] = best_exp
            result["detection_log"].append(f"✅ Phơi nhiễm (từ từ khóa): {best_exp} (score={best_score})")
        else:
            result["exposure"] = "exposure"   # fallback
            result["detection_log"].append("⚠️  Không tự phát hiện exposure → dùng 'exposure' (fallback)")

    # Phát hiện biến kết cục — ƯU TIÊN section "Kết cục chính" (primary
    # outcome đúng nghĩa), TRÁNH nhầm với "Kết cục phụ" (secondary) như
    # trường hợp "hypoglycemia_event" (chứa từ khóa "event") từng bị chọn
    # nhầm thay vì "incident_t2dm" (kết cục chính thật nhưng không khớp
    # keyword nào trong _OUTCOME_KEYWORDS).
    section_primary_out = [
        v for v, _label, s in all_vars
        if _section_is(s, "kết cục chính") and v != result["exposure"]
    ]
    if section_primary_out:
        best_out = section_primary_out[0]
        result["outcome"] = best_out
        result["detection_log"].append(f"✅ Kết cục (từ Section Header 'Kết cục chính'): {best_out}")
    else:
        best_out, best_score = None, 0
        for var, label, _sec in all_vars:
            if var == result["exposure"]:
                continue
            s = _score(var, label, _OUTCOME_KEYWORDS)
            if s > best_score:
                best_out, best_score = var, s
        if best_out:
            result["outcome"] = best_out
            result["detection_log"].append(f"✅ Kết cục (từ từ khóa): {best_out} (score={best_score})")
        else:
            result["outcome"] = "primary_outcome"  # fallback
            result["detection_log"].append("⚠️  Không tự phát hiện outcome → dùng 'primary_outcome' (fallback)")

    # Phát hiện biến thời gian theo dõi. 22/12/2026 (diễn tập BTM): thiết kế MỘT lần đo không có thời gian theo dõi —
    # dò từ khoá từng lấy «thoi_gian_trich_phut» (phút người trích mở hồ sơ) làm «thời gian theo dõi, đơn vị tháng».
    # Ma trận khai vai «thoi_gian» thì `ap_vai_tro_ma_tran` vẫn đặt lại.
    khong_theo_doi = str(design_code or "").lower() in THIET_KE_KHONG_THEO_DOI
    for var, label, _sec in ([] if khong_theo_doi else all_vars):
        if var in {result["exposure"], result["outcome"]}:
            continue
        s = _score(var, label, _TIME_KEYWORDS)
        if s > 0:
            result["time_col"] = var
            result["detection_log"].append(f"✅ Thời gian: {var}")
            break
    if not result["time_col"]:
        result["time_col"] = "follow_time"  # fallback
        result["detection_log"].append(
            "ℹ️  Thiết kế một lần đo — không có biến thời gian theo dõi" if khong_theo_doi else
            "⚠️  Không tự phát hiện time → dùng 'follow_time' (fallback)")

    # Phát hiện covariates (nhân khẩu + lab + bệnh nền)
    # Loại trừ CỨNG mọi biến có Section Header chứa "Kết cục" (chính HOẶC
    # phụ) — tín hiệu cấu trúc này bắt được CẢ những biến kết cục không
    # khớp keyword nào (vd incident_t2dm, incident_t2dm_date của bundle
    # chuyển hóa) mà _OUTCOME_KEYWORDS (thiết kế quanh ca suy tim) bỏ sót.
    # Vẫn giữ kiểm tra keyword làm lớp phòng thủ thứ hai cho dữ liệu không
    # có Section Header (CSV nhập tay/nguồn ngoài).
    covariate_found = []
    for var, label, section in all_vars:
        if var in {result["exposure"], result["outcome"], result["time_col"]}:
            continue
        if _section_is(section, "kết cục"):
            continue
        if _score(var, label, _OUTCOME_KEYWORDS) > 0:
            continue
        # THÊM 2026-09-01 (kiểm toàn diện): Section Header khai TƯỜNG MINH vai
        # trò hiệu chỉnh ("Biến hiệu chỉnh…", "forced-in", "covariate") → nhận
        # THẲNG làm covariate — tín hiệu CẤU TRÚC thắng từ khoá, cùng lý lẽ đã
        # dùng cho exposure/outcome ở trên. Vì sao cần: bộ từ khoá _DEMO/_LAB/
        # _COMORBID nghiêng tiếng Anh (age/sex/bmi…), dictionary đề tài thật
        # đặt tên tiếng Việt (tuoi/gioitinh/noicutru…) sẽ trượt hết → template
        # rơi về "age + sex + bmi" SAI TÊN trên chính đề tài có bộ biến riêng.
        if _section_is(section, "hiệu chỉnh", "forced-in", "covariate") and not _section_is(
                section, "không hiệu chỉnh", "khong hieu chinh"):
            covariate_found.append(var)
            continue
        # Loại trừ cấu trúc đối xứng: section khai RÕ "không hiệu chỉnh mô
        # hình chính" / "thăm dò" / "không vào mô hình" → KHÔNG là covariate
        # dù từ khoá có khớp (đề cương C1a khai co_cls/so_quay_buoc đúng kiểu
        # này — đưa vào mô hình chính là trái điều đề cương đã khoá).
        if _section_is(section, "không hiệu chỉnh", "thăm dò", "không vào mô hình",
                       "text tự do", "mô tả"):
            continue
        is_demo    = _score(var, label, _DEMO_KEYWORDS) > 0
        is_lab     = _score(var, label, _LAB_KEYWORDS) > 0
        is_comorbid = _score(var, label, _COMORBID_KEYWORDS) > 0
        if is_demo or is_lab or is_comorbid:
            covariate_found.append(var)

    result["covariates"] = covariate_found
    result["detection_log"].append(
        f"✅ Covariates ({len(covariate_found)}): {', '.join(covariate_found) or 'không phát hiện'}"
    )

    # ── THÊM 2026-09-01: tín hiệu phụ cho nhánh kết cục THỨ BẬC ──────────────
    # (1) Số mức của biến kết cục — đọc cột Choices ("1, Rất không hài lòng |
    #     ... | 5, Rất hài lòng"). CHỈ là thông tin mô tả (số mức, ngưỡng gộp
    #     gợi ý); quyết định "dùng mô hình thứ bậc hay không" KHÔNG suy từ đây
    #     — mã số nguyên ≥3 mức là điều kiện CẦN chứ không ĐỦ (ethnicity 1-4
    #     cũng là số nguyên nhưng là biến DANH ĐỊNH). Thẩm quyền khai mô hình
    #     là SAP đã khoá — xem _sap_declares_ordinal().
    def _ma_muc(chuoi_choices: str) -> list:
        """Trả list mã số nguyên của các mức; một mức không phải số → []."""
        if not chuoi_choices:
            return []
        codes = []
        for phan in chuoi_choices.split("|"):
            code = phan.split(",", 1)[0].strip()
            if not re.fullmatch(r"-?\d+", code):
                return []
            codes.append(int(code))
        return sorted(codes)

    out_var = result["outcome"]
    if out_var in choices_by_var and type_by_var.get(out_var) in ("radio", "dropdown"):
        muc = _ma_muc(choices_by_var[out_var])
        if len(muc) >= 3:
            result["outcome_levels"] = muc
            result["detection_log"].append(
                f"✅ Kết cục có {len(muc)} mức mã số ({muc[0]}–{muc[-1]}) — "
                "đủ điều kiện CẦN cho mô hình thứ bậc (thẩm quyền: SAP đã khoá)")

    # (2) Biến CỤM (bàn khám/site nội bộ) cho SE robust theo chùm. Lưu ý:
    #     site_id nằm trong skip_vars (biến hành chính) nên không bao giờ được
    #     chọn ở đây — giới hạn cố ý, đã ghi trong doctrine.
    _CLUSTER_KEYWORDS = ("ban_kham", "cluster", "cum")
    _CLUSTER_LABEL_KEYWORDS = ("bàn khám", "cụm")
    for var, label, _sec in all_vars:
        if var in {result["exposure"], result["outcome"], result["time_col"]}:
            continue
        if _score(var, label, _CLUSTER_KEYWORDS) > 0 or any(
                kw in label.lower() for kw in _CLUSTER_LABEL_KEYWORDS):
            result["cluster_col"] = var
            result["detection_log"].append(f"✅ Biến cụm (SE robust theo chùm): {var}")
            break
    # Biến cụm không được đồng thời là covariate cố định (đưa cụm vào công
    # thức fixed-effect VÀ vcovCL cùng lúc là sai đặc tả mô hình):
    if result["cluster_col"] and result["cluster_col"] in result["covariates"]:
        result["covariates"] = [c for c in result["covariates"] if c != result["cluster_col"]]
        result["detection_log"].append(
            f"⚠️  {result['cluster_col']} bị loại khỏi covariates — đã dùng làm biến cụm")

    # (3) Biến phương thức trả lời (tự điền vs hỗ trợ ghi) — SAP §9 độ nhạy.
    _MODE_KEYWORDS = ("mode_tra_loi", "response_mode")
    for var, label, _sec in all_vars:
        if _score(var, label, _MODE_KEYWORDS) > 0 or "phương thức trả lời" in label.lower():
            result["mode_var"] = var
            result["detection_log"].append(f"✅ Biến phương thức trả lời (độ nhạy §9): {var}")
            break

    return result


def _bd(s: str) -> str:
    """Bỏ dấu + chữ thường + «đ»→«d» (NFD không tách «đ» nên bộ bỏ dấu của g6_quality_gate giữ nguyên «đ»)."""
    return G6Q._bo_dau(s).replace("đ", "d")


#: Tiêu đề mục (đã bỏ dấu, chữ thường) BẮT ĐẦU bằng các cụm này ⇒ mục ngẫu nhiên hoá KHÔNG mơ hồ (15/11/2026).
_MUC_PHAN_NHOM = ("ngau nhien", "randomi", "allocation")
#: «Phân bổ» (allocation) chỉ nhận khi CÒN dấu: bỏ dấu thì «Phân bố» (distribution — «Phân bố theo nhóm tuổi» của đề
#: tài quan sát) cũng thành «phan bo» (sửa theo thẩm định PR #260). So trên chuỗi NFC, chữ thường.
_MUC_PHAN_BO_CON_DAU = unicodedata.normalize("NFC", "phân bổ")
#: Tiêu đề mơ hồ — «Phân nhóm nguy cơ», «phan bo» viết không dấu — CHỈ nhận khi thiết kế đã giải quyết là RCT.
_MUC_PHAN_NHOM_CHI_RCT = ("phan nhom", "phan bo")
#: Gợi ý trong tên/nhãn biến (token) ⇒ đúng biến nhánh, không phải ngày/khối/tầng ngẫu nhiên hoá cùng mục.
#: 23/12/2026: nhóm mã số từ ba mức phải khai kiểu (nhom_nhieu_muc) — lệnh mẫu nhắc ngay tại chỗ người đọc chép
_NHAC_KIEU_NHOM = "# nhóm từ ba mức: thêm --kieu-nhom phan_loai; phơi nhiễm liên tục: --don-vi-phoi-nhiem <k>"
_GOI_Y_BIEN_NHOM = ("nhanh", "nhom", "arm", "phan bo", "allocation", "group")


def _la_muc_phan_nhom(muc: str, design_code: Optional[str]) -> bool:
    """Tiêu đề mục có phải mục ngẫu nhiên hoá/phân bổ không (khớp theo ĐẦU tiêu đề).

    Sửa theo thẩm định PR #260: «Phân bổ» chỉ khớp khi còn dấu (bỏ dấu thì trùng «Phân bố»); «Phân nhóm …» và «phan bo»
    không dấu là mơ hồ ⇒ chỉ nhận khi `design_code == "rct"`."""
    bd = _bd(muc).strip()
    if bd.startswith(_MUC_PHAN_NHOM):
        return True
    if unicodedata.normalize("NFC", muc or "").strip().lower().startswith(_MUC_PHAN_BO_CON_DAU):
        return True
    return design_code == "rct" and bd.startswith(_MUC_PHAN_NHOM_CHI_RCT)


def _bien_phan_nhom_tu_muc(all_vars, type_by_var: dict, design_code: Optional[str] = None) -> Optional[str]:
    """Biến phân nhóm của RCT từ mục «Ngẫu nhiên hoá»/«Phân bổ»/«Randomi…»/«Allocation» của dictionary G5 (N6).

    Chỉ nhận biến CHỌN MỘT (radio/dropdown/yesno) — ngày, mã khối, tầng ngẫu nhiên hoá cùng mục không phải nhóm; ưu
    tiên biến có tên/nhãn gợi ý nhánh («nhánh», «nhóm», «arm», «allocation»…). Mục khớp theo ĐẦU tiêu đề (bỏ dấu) để
    «Đặc điểm nền (trước ngẫu nhiên hoá)» không bị nhận nhầm. Không có ⇒ None (giữ đường dò cũ).
    Sửa theo thẩm định PR #260: thiết kế đã giải quyết KHÁC RCT (cohort, cắt ngang…) ⇒ tắt hẳn đường này — đề tài quan
    sát không có biến phân bổ ngẫu nhiên, mục «Phân bố…/Phân nhóm nguy cơ» của chúng không được đổi phơi nhiễm."""
    if design_code is not None and design_code != "rct":
        return None
    chon_mot = [(bien, nhan) for bien, nhan, muc in all_vars
                if _la_muc_phan_nhom(muc, design_code)
                and type_by_var.get(bien) in ("radio", "dropdown", "yesno")]
    for bien, nhan in chon_mot:
        chuoi = _bd(f"{bien} {nhan}")
        if any(re.search(rf"(?<![a-z0-9]){re.escape(g)}(?![a-z0-9])", chuoi) for g in _GOI_Y_BIEN_NHOM):
            return bien
    return chon_mot[0][0] if chon_mot else None


# ─────────────────────────────────────────────
# BIẾN PHÂN NHÓM + HIỆP BIẾN THEO SAP §5 ĐÃ KHOÁ — THÊM 15/11/2026 (giả lập RCT lần 2, N6)
# ─────────────────────────────────────────────
# Lượt giả lập 14/11: SAP §5 khoá «nhom + tuoi, gioi, ha_tt_nen, so_thuoc_nen» nhưng khuôn G6 sinh mô hình trên biến
# dự phòng 'exposure' với hiệp biến dò từ từ khoá `tuoi, gioi` (bỏ `ha_tt_nen, so_thuoc_nen`). SAP đã ký là thẩm
# quyền; dictionary chỉ cho TÊN biến. Bộ đọc dưới đây CHỈ nhận danh sách mà MỌI mục đều là tên biến đã biết — SAP viết
# văn xuôi («tuổi (mỗi 10 năm), giới, …») thì KHÔNG đoán, giữ biến dò từ dictionary và ghi rõ vì sao.

#: Nhãn dòng (đã bỏ dấu) khai danh sách hiệp biến của mô hình chính.
_NHAN_HIEP_BIEN_SAP5 = ("bien doc lap dua vao", "bien dua vao mo hinh", "bien dieu chinh bat buoc", "forced-in",
                        "forced in", "hiep bien hieu chinh", "independent variables", "covariates")
#: Nhãn GỒM CẢ biến phân nhóm (biến độc lập của mô hình) — CHỈ ở các nhãn này dạng «<nhóm> + a, b» mới coi mục trước
#: «+» là biến nhóm; nhãn chỉ-hiệp-biến («forced-in», «Hiệp biến hiệu chỉnh: tuoi + gioi + bmi») thì mọi mục là hiệp
#: biến, không mục nào được suy thành biến nhóm (sửa theo thẩm định PR #260).
_NHAN_GOM_NHOM_SAP5 = ("bien doc lap dua vao", "bien dua vao mo hinh", "independent variables")
#: Nhãn dòng (đã bỏ dấu) khai biến phân nhóm/phơi nhiễm chính.
_NHAN_NHOM_SAP5 = ("exposure chinh", "phoi nhiem chinh", "bien phan nhom", "bien nhom", "main exposure")
#: Nhãn mang phủ định («KHÔNG hiệu chỉnh», «không đưa vào») — không bao giờ là danh sách hiệp biến.
_PHU_DINH_SAP5 = re.compile(r"\bkhong\b|\bnot\b|\bexclud")
#: Nhãn của mô hình PHỤ (độ nhạy, thăm dò, nhóm con, post-hoc). Xét trên nhãn ĐỦ — CÒN chú thích trong ngoặc — vì chú
#: thích «(mô hình độ nhạy)» chính là chỗ phân biệt với mô hình chính; bóc ngoặc trước thì dòng mô hình phụ đứng trước
#: bị nhận làm mô hình CHÍNH (sửa theo thẩm định PR #260). «phụ» chỉ khớp trong «mô hình/phân tích phụ» để «Phụ lục»,
#: «biến phụ thuộc» không bị loại.
_MO_HINH_PHU_SAP5 = re.compile(r"do nhay|sensitivity|secondary|\b(?:mo hinh|phan tich) phu\b|tham do|exploratory"
                               r"|nhom con|nhom nho|subgroup|post[- ]?hoc")
_TEN_BIEN_TRAN = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")


def _bo_ngoac_tron(s: str) -> str:
    """Bóc mọi cụm «( … )» (lặp tới hết ngoặc lồng) — chú thích như «(giữ liên tục)», «(PI xác nhận: `x` loại …)»."""
    truoc = None
    while truoc != s:
        truoc, s = s, re.sub(r"\([^()]*\)", " ", s)
    return s


def _cac_dong_sap5(sec5: str):
    """(nhãn ĐỦ đã bỏ dấu — CÒN chú thích trong ngoặc, nhãn đã bóc ngoặc + bỏ dấu, giá trị nguyên văn) của từng dòng
    «- **Nhãn:** giá trị» trong §5 (đã bóc nhãn chưa điền). Khoảng trắng trong nhãn gộp về một dấu cách."""
    for dong in G6Q._bo_nhan_chua_dien(sec5).splitlines():
        than = dong.strip().lstrip("-•").strip()
        if ":" not in than:
            continue
        nhan, gia_tri = than.split(":", 1)
        nhan = nhan.replace("*", "")
        yield (re.sub(r"\s+", " ", _bd(nhan)).strip(), re.sub(r"\s+", " ", _bd(_bo_ngoac_tron(nhan))).strip(),
               gia_tri.replace("*", " ").strip())


def _danh_sach_ten(gia_tri: str, ten_goc: dict) -> tuple[list, list]:
    """Tách «a, b và c» (đã bóc ngoặc, dừng ở hết câu đầu) ⇒ (tên biến đã biết theo đúng chữ hoa/thường, mục KHÔNG
    phải tên biến đã biết)."""
    s = _bo_ngoac_tron(gia_tri).replace("`", " ")
    s = re.split(r"\.(?:\s|$)|;", s, maxsplit=1)[0]
    muc = [m.strip() for m in re.split(r",|\+|\s(?:và|and)\s", s) if m.strip()]
    biet, la = [], []
    for m in muc:
        ten = ten_goc.get(m.lower()) if _TEN_BIEN_TRAN.fullmatch(m) else None
        if ten and _VALID_R_IDENTIFIER.match(ten):
            if ten not in biet:
                biet.append(ten)
        else:
            la.append(m)
    return biet, la


def doc_bien_sap_5(sap: str, ten_goc: dict) -> dict:
    """Biến phân nhóm + hiệp biến của mô hình CHÍNH khai ở SAP §5 đã khoá (N6, 15/11/2026).

    `ten_goc`: {tên chữ thường: tên gốc} của mọi biến ĐÃ BIẾT (dictionary G5 + biến phái sinh có công thức hợp lệ).
    - Dòng «Biến độc lập đưa vào / Biến điều chỉnh bắt buộc (forced-in) / Hiệp biến hiệu chỉnh: …» ⇒ hiệp biến; RIÊNG
      nhãn gồm cả biến nhóm («Biến độc lập đưa vào», «Biến đưa vào mô hình») dạng «<nhóm> + a, b, c» ⇒ mục trước dấu
      «+» được SUY là biến phân nhóm (`nguon_nhom = "dang_cong"`).
    - Dòng «Exposure chính / Phơi nhiễm chính / Biến phân nhóm: `x`» ⇒ biến phân nhóm TƯỜNG MINH (đúng MỘT tên;
      `nguon_nhom = "tuong_minh"`) — thắng biến suy từ dạng «+» (mục đó trả về danh sách biến độc lập).
    - Danh sách chỉ được nhận khi MỌI mục là tên biến đã biết — KỂ CẢ mục trước «+»; có mục lạ (văn xuôi, tên chưa có
      trong dictionary) ⇒ `hiep_bien = None` + `mo_ho` liệt kê mục lạ — khuôn giữ biến dò, KHÔNG đoán thay thống kê viên.
    - Biến nhóm SAP nêu mà không khớp đúng MỘT tên biến đã biết ⇒ `nhom_khong_nhan` (khuôn ghi cảnh báo, không im lặng
      bỏ — sửa theo thẩm định PR #260: SAP khoá ở G4 trước dictionary ở G5 nên lệch tên là chuyện dễ gặp).
    - Dòng của mô hình PHỤ (độ nhạy/thăm dò/nhóm con) bị bỏ qua, ghi vào `bo_qua_phu`.
    Trả {"bien_phan_nhom", "nguon_nhom", "hiep_bien", "mo_ho", "nhom_khong_nhan", "bo_qua_phu", "nguon"}."""
    kq: dict = {"bien_phan_nhom": None, "nguon_nhom": None, "hiep_bien": None, "mo_ho": [], "nhom_khong_nhan": [],
                "bo_qua_phu": [], "nguon": None}
    nhom_tm = None      # biến nhóm từ dòng TƯỜNG MINH
    la_tm: list = []    # mục của dòng tường minh không khớp đúng một tên biến đã biết
    nhom_cong = None    # biến nhóm SUY từ dạng «<nhóm> + a, b»
    for nhan_du, nhan, gia_tri in _cac_dong_sap5(G6Q._sec(sap or "", 5)):
        if _PHU_DINH_SAP5.search(nhan):
            continue
        la_hiep = any(n in nhan for n in _NHAN_HIEP_BIEN_SAP5)
        la_nhom = not la_hiep and any(n in nhan for n in _NHAN_NHOM_SAP5)
        if not (la_hiep or la_nhom):
            continue
        if _MO_HINH_PHU_SAP5.search(nhan_du):
            kq["bo_qua_phu"].append(nhan_du[:60])
            continue
        if la_hiep:
            if kq["hiep_bien"] is not None or kq["mo_ho"]:
                continue
            phan = _bo_ngoac_tron(gia_tri)
            la_nhom_cong: list = []
            m_nhom = (re.match(r"\s*`?([A-Za-z_][A-Za-z0-9_.]*)`?\s*\+", phan)
                      if any(n in nhan for n in _NHAN_GOM_NHOM_SAP5) else None)
            if m_nhom:
                ten = ten_goc.get(m_nhom.group(1).lower())
                if ten and _VALID_R_IDENTIFIER.match(ten):
                    nhom_cong = ten
                else:
                    # Tên nhóm lạ là một mục KHÔNG phải tên biến đã biết ⇒ cả danh sách không được nhận (fail-closed).
                    la_nhom_cong = [m_nhom.group(1)]
                    kq["nhom_khong_nhan"].append(m_nhom.group(1))
                phan = phan[m_nhom.end():]
            biet, la = _danh_sach_ten(phan, ten_goc)
            la = la_nhom_cong + la
            if la:
                kq["mo_ho"] = la
            elif biet:
                kq["hiep_bien"], kq["nguon"] = biet, nhan
        elif nhom_tm is None:
            biet, la = _danh_sach_ten(gia_tri, ten_goc)
            if len(biet) == 1 and not la:
                nhom_tm = biet[0]
            elif biet or la:
                la_tm.extend(la + biet)
    if nhom_tm:
        kq["bien_phan_nhom"], kq["nguon_nhom"] = nhom_tm, "tuong_minh"
        if nhom_cong and nhom_cong != nhom_tm and kq["hiep_bien"] is not None:
            # Dòng tường minh là thẩm quyền: mục trước «+» KHÔNG phải biến nhóm ⇒ trả về danh sách biến độc lập.
            kq["hiep_bien"] = [nhom_cong] + [b for b in kq["hiep_bien"] if b != nhom_cong]
    else:
        kq["nhom_khong_nhan"].extend(la_tm)
        if nhom_cong:
            kq["bien_phan_nhom"], kq["nguon_nhom"] = nhom_cong, "dang_cong"
    return kq


#: Vai trò khác của khuôn mà biến nhóm SAP không được chiếm (sửa theo thẩm định PR #260).
_VAI_KHAC_NHOM = (("outcome", "kết cục"), ("time_col", "biến thời gian"), ("cluster_col", "biến cụm (SE theo chùm)"))


# SỬA 15/11/2026 (giả lập trọn vòng đề tài thuần tập, G6): dò từ khoá dictionary ghi «⚠️  Không tự phát hiện exposure →
# dùng 'exposure' (fallback)» TRƯỚC khi SAP §5/ma trận thay đúng biến (`ppi_dai_han`); dòng cũ vẫn nằm trong A7 nên
# G6-AUTO-07 đếm là «tham số chưa điền» dù script đã dùng biến thật ⇒ thống kê viên phải sửa tay một dòng nhật ký.
# Nay: biến đã giải thành tên CÓ trong từ điển ⇒ thay dòng dự phòng bằng dòng ghi nguồn; chưa giải ⇒ giữ nguyên cảnh báo.
_DONG_DU_PHONG = (("exposure", "exposure", "phơi nhiễm/phân nhóm"), ("outcome", "outcome", "kết cục"),
                  ("time_col", "time", "thời gian"))


def _thay_dong_du_phong_da_giai(v: dict, co: set) -> None:
    log = v.get("detection_log") or []
    for khoa, chu, nhan in _DONG_DU_PHONG:
        ten = str(v.get(khoa) or "")
        if not ten or ten.lower() not in co:
            continue
        for i, dong in enumerate(log):
            if str(dong).lstrip("⚠️ ").startswith(f"Không tự phát hiện {chu} "):
                log[i] = f"ℹ️  Dò từ khoá dictionary không ra biến {nhan} — đã dùng `{ten}` theo SAP/ma trận"


def ap_vai_tro_ma_tran(v: dict, out_dir: Path, study: str, ten_goc: dict,
                       design_code: Optional[str] = None) -> Optional[str]:
    """Vai trò biến THEO MA TRẬN mục tiêu–biến (bác sĩ duyệt 15/11/2026: «G6 lấy vai trò biến từ ma trận/SAP, không tự
    đoán»). Trả lý do DỪNG (chuỗi) khi kết cục/phơi nhiễm vẫn không phải biến có thật; None khi đi tiếp được.

    Thứ tự thẩm quyền: SAP đã khoá nêu TƯỜNG MINH (§2 kết cục, §5 biến nhóm/hiệp biến) > ma trận ĐẠT (G3) > dò từ khoá
    dictionary. Đo 15/11 trên giả lập «tuân thủ thuốc hạ áp»: dò từ khoá chọn `primary_outcome`/`exposure`/`follow_time`
    — cả ba KHÔNG tồn tại trong từ điển (biến thật `tuan_thu`), hiệp biến chỉ `tuoi`, `gioi` ⇒ script sinh ra sai biến.
    SAP và ma trận lệch nhau ⇒ giữ SAP (hợp đồng đã khoá) và ghi ⚠️ để thống kê viên/PI thống nhất (đồng bộ xuyên cổng)."""
    log = v.setdefault("detection_log", [])
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        vt = MT.vai_tro_bien(Path(out_dir), study)
    except Exception as exc:  # noqa: BLE001 — bộ kiểm hỏng ⇒ coi như không có ma trận (không đoán thay)
        log.append(f"⚠️  Không chạy được bộ kiểm ma trận mục tiêu–biến: {type(exc).__name__}")
        vt = None
    co = {k.lower() for k in ten_goc}
    sap5 = v.get("bien_sap_5") or {}
    sap_kc = any("THEO SAP §2" in str(x) for x in log)
    sap_nhom = bool(sap5.get("bien_phan_nhom")) and str(v.get("exposure") or "").lower() == str(
        sap5.get("bien_phan_nhom")).lower()
    sap_hb = bool(sap5.get("hiep_bien"))
    if vt:
        v["vai_tro_ma_tran"] = vt
        if vt.get("ket_cuc"):
            if not sap_kc:
                if str(v.get("outcome") or "") != vt["ket_cuc"]:
                    log.append(f"✅ Kết cục chính THEO MA TRẬN mục tiêu–biến: {vt['ket_cuc']} (thay biến dò: "
                               f"{v.get('outcome')})")
                v["outcome"] = vt["ket_cuc"]
            elif str(v.get("outcome") or "").lower() != vt["ket_cuc"].lower():
                log.append(f"⚠️  SAP §2 (`{v.get('outcome')}`) LỆCH ma trận mục tiêu–biến (`{vt['ket_cuc']}`) — giữ SAP "
                           "đã khoá; thống nhất ở G3/G4 (SAP AMENDMENT hoặc sửa ma trận)")
        pn = vt.get("phoi_nhiem") or []
        # Sửa theo thẩm định #268: ma trận ĐẠT thì phơi nhiễm CHỈ lấy từ ma trận (hoặc SAP) — không giữ tên dò từ khoá
        # dù tên đó có trong từ điển (đo: `job_group` lọt vào mô hình dù không có trong ma trận).
        if not sap_nhom:
            moi = pn[0] if pn else ((vt.get("yeu_to") or [None])[0])
            if moi and str(v.get("exposure") or "") != moi:
                log.append(f"✅ Biến phơi nhiễm/phân nhóm THEO MA TRẬN: {moi} (thay biến dò: {v.get('exposure')})"
                           + ("" if pn else " — ma trận không khai phơi nhiễm chính, dùng yếu tố đầu tiên; thống kê viên "
                              "xác nhận theo SAP §4/§5"))
            v["exposure"] = moi
        hb_mt = [b for b in [*(vt.get("hiep_bien") or []), *(vt.get("yeu_to") or [])]
                 if b not in {v.get("exposure"), v.get("outcome")}]
        if hb_mt and not sap_hb:
            v["covariates"] = hb_mt
            log.append(f"✅ Hiệp biến/yếu tố THEO MA TRẬN: {', '.join(hb_mt)}")
        elif hb_mt and sap_hb and set(map(str.lower, v.get("covariates") or [])) != set(map(str.lower, hb_mt)):
            log.append("⚠️  Hiệp biến SAP §5 LỆCH ma trận mục tiêu–biến — giữ SAP đã khoá; thống nhất ở G3/G4")
        if vt.get("thoi_gian"):
            v["time_col"] = vt["thoi_gian"]
        if vt.get("cum"):
            v["cluster_col"] = vt["cum"]
        if vt.get("bo_ghep"):  # 23/11/2026: bệnh–chứng ghép cặp cá thể — mã bộ ghép cho clogit
            v["bo_ghep_col"] = vt["bo_ghep"]
    else:
        log.append("⚠️  Đề tài CHƯA có ma trận mục tiêu–biến ĐẠT (_ma-tran-muc-tieu-bien.csv) — vai trò biến chỉ còn theo "
                   "SAP; vai trò SAP không nêu thì KHÔNG đoán")
    _thay_dong_du_phong_da_giai(v, co)
    # Định tính / tổng quan hệ thống không mô hình hoá kết cục–phơi nhiễm (khuôn riêng) — không đòi. Thiết kế mô tả thuần
    # mà ma trận ĐẠT không khai phơi nhiễm/yếu tố: không đòi phơi nhiễm (sửa theo thẩm định #268).
    if str(design_code or "").lower() in ("qualitative", "sr_ma"):
        return None
    can = [("kết cục", "outcome")]
    if not vt or vt.get("phoi_nhiem") or vt.get("yeu_to") or sap_nhom:
        can.append(("phơi nhiễm/phân nhóm", "exposure"))
    thieu = [f"{vai} = `{v.get(k)}`" for vai, k in can if str(v.get(k) or "").lower() not in co]
    if thieu:
        return ("vai trò biến chưa xác định từ ma trận/SAP — " + "; ".join(thieu) + " KHÔNG có trong từ điển G5 "
                "(G6 không đoán tên biến). Việc tiếp: agent bien-so-nghien-cuu hoàn tất _ma-tran-muc-tieu-bien.csv "
                f"(python tools/ma_tran_muc_tieu_bien.py kiem --study {study}) hoặc SAP §2/§5 ghi đúng tên biến")
    return None


#: Mã hợp lệ của biến chỉ báo biến cố cho Cox/Kaplan–Meier (1 = biến cố, 0 = kiểm duyệt).
MA_SU_KIEN_COX = (0, 1)


def _cot_bien_co(v: dict) -> str:
    """Cột BIẾN CỐ (1 = biến cố, 0 = kiểm duyệt) của mọi đường Cox/Kaplan–Meier (script R, CLI Python, độ nhạy, cú pháp
    SPSS xem trước, A7). Ma trận khai kết cục chính là biến thời gian-đến-sự-kiện kèm vai «su_kien» ⇒ `su_kien_col`
    (ap_su_kien_cox); bố cục cũ (kết cục chính là chỉ báo biến cố, vai «thoi_gian» riêng) ⇒ kết cục chính."""
    return str(v.get("su_kien_col") or v.get("outcome") or "")


def ap_su_kien_cox(v: dict, design_code: Optional[str], effect_type: Optional[str]) -> Optional[str]:
    """06/12/2026 (việc tách từ M2 — bác sĩ giao «Sửa Cox G6 lấy nhầm biến thời gian làm biến cố»): cột biến cố của Cox
    THEO MA TRẬN mục tiêu–biến. Ma trận cho phép khai kết cục chính kiểu «thoi_gian_den_su_kien» (biến thời gian) kèm
    vai «su_kien» (chỉ báo 1 = biến cố, 0 = kiểm duyệt) — bố cục của chính kịch bản `thuan_tap_song_con`. Trước bản vá
    mọi đường Cox dùng kết cục chính làm cột biến cố ⇒ `Surv(time = <thời gian>, event = <thời gian>)` trong
    03_analysis.R, `event_col=<thời gian>` trong CLI Python, `/STATUS=<thời gian>` trong cú pháp SPSS; vai «su_kien»
    bị bỏ qua (ap_vai_tro_ma_tran chỉ đọc vai «thoi_gian»).

    Ba bố cục được nhận (G6 không đoán theo tên biến):
      1. kết cục chính = biến thời gian-đến-sự-kiện + vai «su_kien» ⇒ thời gian = kết cục chính, biến cố = su_kien;
      2. kết cục chính (SAP §2 hoặc ma trận) = chính biến «su_kien», kết cục chính của ma trận là biến thời gian ⇒
         thời gian = kết cục chính của ma trận;
      3. bố cục cũ — kết cục chính là chỉ báo biến cố, vai «thoi_gian» riêng ⇒ giữ nguyên.
    Trả lý do DỪNG khi kết cục chính là biến thời gian mà không có biến chỉ báo biến cố, ma trận khai HAI biến thời
    gian khác nhau, biến su_kien vắng trong từ điển G5, hoặc mã của nó ngoài 0/1 (thiếu mã 1); None khi đi tiếp.
    Nguy cơ cạnh tranh (mã 0/1/2) và phân tích đặc thù (ITS, ghép cặp, đo lặp) có đường riêng — không áp ở đây. Một
    cổng chặn duy nhất là `_dac_thu(v)`: từ khi gộp M2 (07/12/2026) nó trả khối «nguy cơ cạnh tranh — Fine–Gray» cho
    cờ `canh_tranh`, nên vế `v.get("canh_tranh")` riêng ở đây là thừa (đột biến bỏ vế đó sống sót trên CI) — đã bỏ."""
    if not _is_cox_like(design_code, effect_type) or _dac_thu(v):
        return None
    log = v.setdefault("detection_log", [])
    vt = v.get("vai_tro_ma_tran") or {}
    kc = str(v.get("outcome") or "")
    kc_mt = str(vt.get("ket_cuc") or "")
    tg_mt = str(vt.get("thoi_gian") or "")
    sk = str(vt.get("su_kien") or "")
    kc_mt_la_tg = vt.get("ket_cuc_kieu") == "thoi_gian_den_su_kien" or (tg_mt and kc_mt.lower() == tg_mt.lower())
    if sk and kc.lower() == sk.lower() and kc_mt_la_tg and kc_mt and kc_mt.lower() != sk.lower():
        tg = kc_mt  # bố cục 2: SAP §2 gọi kết cục chính là biến cố, ma trận gọi là thời gian — cùng một cặp biến
    elif kc and ((kc_mt_la_tg and kc.lower() == kc_mt.lower()) or (tg_mt and kc.lower() == tg_mt.lower())
                 or kc.lower() == str(v.get("time_col") or "").lower()):
        tg = kc  # bố cục 1 (hoặc kết cục chính trùng biến thời gian khi không có ma trận)
    else:
        return None  # bố cục 3 — kết cục chính là chỉ báo biến cố
    if not sk:
        return (f"kết cục chính `{kc}` là biến THỜI GIAN-đến-sự-kiện nhưng ma trận mục tiêu–biến không có biến chỉ báo "
                "biến cố (vai «su_kien»: 1 = biến cố, 0 = kiểm duyệt) — Cox/Kaplan–Meier không có cột biến cố, G6 không "
                "đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm dòng «su_kien» vào "
                "_ma-tran-muc-tieu-bien.csv rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    if tg_mt and tg_mt.lower() != tg.lower():
        return (f"ma trận mục tiêu–biến khai HAI biến thời gian: `{tg}` (kết cục chính thời gian-đến-sự-kiện) và "
                f"`{tg_mt}` (vai «thoi_gian») — Cox chỉ có một trục thời gian, G6 không chọn thay. Việc tiếp: agent "
                "bien-so-nghien-cuu giữ một biến thời gian trong ma trận")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [b for b in (sk, tg) if co and b.lower() not in co]
    if vang:
        return f"biến thời gian/chỉ báo biến cố của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    kieu = {str(k).lower(): str(t).lower() for k, t in (v.get("kieu_bien") or {}).items()}.get(sk.lower(), "")
    lua_chon = {str(k).lower(): c for k, c in (v.get("lua_chon_bien") or {}).items()}.get(sk.lower(), "")
    ma = [x.split(",", 1)[0].strip() for x in str(lua_chon).split("|") if x.strip()]
    if kieu in ("radio", "dropdown", "checkbox") and ma and (
            not all(re.fullmatch(r"\d+", m) for m in ma) or not {int(m) for m in ma} <= set(MA_SU_KIEN_COX)
            or 1 not in {int(m) for m in ma}):
        return (f"biến chỉ báo biến cố `{sk}` của từ điển G5 có mã {', '.join(ma)} — Cox/Kaplan–Meier cần mã 1 (biến cố) "
                "và 0 (kiểm duyệt); mã khác 0 bị coi là biến cố. Việc tiếp: sửa Choices của biến ở G5 (hoặc biến phái "
                "sinh 0/1 có công thức đã duyệt)")
    v["su_kien_col"], v["time_col"] = sk, tg
    log.append(f"✅ Cox THEO MA TRẬN: thời gian `{tg}` (kết cục chính thời gian-đến-sự-kiện), biến cố `{sk}` (vai "
               "«su_kien»: 1 = biến cố, 0 = kiểm duyệt)")
    return None


def ap_bien_sap_5(v: dict, sap: str, ten_goc: dict) -> dict:
    """Áp biến phân nhóm + hiệp biến THEO SAP §5 vào `v` (SAP thắng biến dò từ dictionary; mỗi lần thay ghi log A7).

    Hiệp biến = danh sách §5 trừ biến nhóm/kết cục; biến cụm (SE theo chùm) vẫn không đồng thời là hiệp biến cố định
    (giữ bất biến cũ, ghi cảnh báo để thống kê viên quyết). SAP chưa điền/viết văn xuôi ⇒ giữ nguyên `v`.
    Sửa theo thẩm định PR #260:
    - Biến nhóm SAP trùng kết cục/biến thời gian/biến cụm ⇒ KHÔNG thay, cảnh báo.
    - Biến nhóm chỉ SUY từ dạng «X + …» mà dictionary đã cho biến nhóm THẬT khác ⇒ không đoán: giữ cả biến nhóm lẫn
      hiệp biến dò được, cảnh báo (vai trò của X trong danh sách chưa rõ).
    - Thay biến nhóm ⇒ bỏ biến đó khỏi hiệp biến dò được (không để công thức trùng số hạng).
    - SAP nêu biến nhóm không khớp tên biến nào ⇒ cảnh báo, không im lặng."""
    dt = doc_bien_sap_5(sap, ten_goc)
    v["bien_sap_5"] = dt
    log = v["detection_log"]
    nhom, hien = dt["bien_phan_nhom"], v.get("exposure")
    ap_hiep_bien = True
    if nhom and nhom != hien:
        vai = next((ten for khoa, ten in _VAI_KHAC_NHOM if v.get(khoa) == nhom), None)
        if vai:
            log.append(f"⚠️  SAP §5 nêu `{nhom}` là biến phân nhóm nhưng khuôn đang dùng nó làm {vai} — GIỮ biến nhóm dò "
                       f"được `{hien}`; thống kê viên đối chiếu SAP §2/§5 với dictionary rồi sửa công thức mô hình")
        elif dt["nguon_nhom"] == "dang_cong" and str(hien or "").lower() in ten_goc:
            ap_hiep_bien = False
            log.append(f"⚠️  SAP §5 dạng «{nhom} + …» GỢI Ý `{nhom}` là biến phân nhóm nhưng dictionary G5 cho biến nhóm "
                       f"`{hien}` — không đoán: GIỮ `{hien}` và hiệp biến dò được (vai trò của `{nhom}` chưa rõ); "
                       "thống kê viên ghi dòng «Biến phân nhóm: `…`» ở SAP §5 (SAP AMENDMENT) hoặc sửa công thức")
        else:
            log.append(f"✅ Biến phân nhóm THEO SAP §5: {nhom} (thay biến dò được: {hien})")
            v["exposure"] = nhom
            if nhom in (v.get("covariates") or []):
                v["covariates"] = [b for b in v["covariates"] if b != nhom]
                log.append(f"   ↳ bỏ `{nhom}` khỏi hiệp biến dò được — nay là biến phân nhóm (tránh trùng số hạng)")
    if dt["nhom_khong_nhan"]:
        log.append("⚠️  SAP §5 nêu biến phân nhóm/phơi nhiễm ("
                   + ", ".join(f"«{m[:40]}»" for m in dt["nhom_khong_nhan"][:3])
                   + ") KHÔNG khớp đúng MỘT tên biến trong dictionary G5/biến phái sinh — biến nhóm của khuôn hiện là "
                   f"`{v.get('exposure')}`; thống kê viên đối chiếu SAP §5 với dictionary rồi sửa công thức mô hình")
    if dt["hiep_bien"] and ap_hiep_bien:
        hb = [b for b in dt["hiep_bien"] if b not in {v.get("exposure"), v.get("outcome")}]
        cum = v.get("cluster_col")
        if cum and cum in hb:
            hb = [b for b in hb if b != cum]
            log.append(f"⚠️  SAP §5 đưa `{cum}` vào mô hình như hiệp biến nhưng khuôn đang dùng nó làm "
                       "biến CỤM (SE theo chùm) — thống kê viên quyết một trong hai rồi sửa script")
        if not hb:
            # Khuôn rơi về «age + sex + bmi» khi danh sách rỗng — không được ghi đè biến dò bằng danh sách rỗng.
            log.append("⚠️  SAP §5 không nêu hiệp biến nào ngoài biến nhóm/kết cục — khuôn GIỮ hiệp biến "
                       "dò từ dictionary; mô hình không hiệu chỉnh thì thống kê viên bỏ khỏi công thức")
        elif set(hb) == set(v.get("covariates") or []):
            # Cùng TẬP biến ⇒ giữ thứ tự cũ: thứ tự số hạng không đổi ước lượng, đổi vô cớ chỉ làm script đã duyệt lệch dấu.
            log.append(f"✅ Hiệp biến dò từ dictionary KHỚP SAP §5 ({len(hb)} biến)")
        else:
            log.append(f"✅ Hiệp biến THEO SAP §5: {', '.join(hb)} "
                       f"(thay biến dò được: {', '.join(v.get('covariates') or []) or 'không có'})")
            v["covariates"] = hb
    elif dt["mo_ho"]:
        log.append(
            "⚠️  SAP §5 nêu hiệp biến có mục KHÔNG phải tên biến trong dictionary/biến phái sinh ("
            + ", ".join(f"«{m[:40]}»" for m in dt["mo_ho"][:4]) + (" …" if len(dt["mo_ho"]) > 4 else "")
            + ") — khuôn GIỮ hiệp biến dò từ dictionary; thống kê viên đối chiếu SAP §5 và sửa công thức mô hình")
    elif not dt["hiep_bien"] and dt["bo_qua_phu"]:
        log.append("⚠️  SAP §5 chỉ có danh sách hiệp biến của mô hình PHỤ ("
                   + ", ".join(f"«{m}»" for m in dt["bo_qua_phu"][:2])
                   + ") — không dùng cho mô hình chính; khuôn GIỮ hiệp biến dò từ dictionary, thống kê viên đối chiếu")
    return dt


def _sap_declares_ordinal(out_dir: Path, study: str) -> bool:
    """SAP đã khoá có khai mô hình CHÍNH là hồi quy logistic THỨ TỰ không?

    SỬA 2026-09-01 (cùng ngày ra đời): thân hàm CHUYỂN VỀ
    `gate_contract.sap_declares_ordinal()` — một nguồn dùng chung cho G6 lẫn
    G7, để hai cổng không giữ hai bản chép tay của cùng một regex (hai bản là
    nguồn trôi dạt). Giữ tên wrapper này vì test/doc đã tham chiếu; toàn bộ
    lý lẽ "SAP là thẩm quyền, không suy từ mã số mức" xem docstring bên GC.
    """
    return GC.sap_declares_ordinal(out_dir, study)


# ─────────────────────────────────────────────
# R SCRIPTS — SETUP & CLEANING (chung)
# ─────────────────────────────────────────────

#: Khối gói CŨ (một danh sách cho mọi thiết kế) — chỉ còn cho caller không truyền `packages` (R_00_SETUP, test cũ).
_KHOI_GOI_R_CU = """packages <- c(
  "tidyverse",    # wrangling + visualization
  "survival",     # Cox regression, Kaplan-Meier
  "survminer",    # ggsurvplot — biểu đồ KM đẹp
  "lme4",         # mixed effects models
  "tableone",     # CreateTableOne — Table 1
  "gtsummary",    # tbl_summary — Table 1 xuất Word/HTML
  "mice",         # Multiple Imputation
  "sandwich",     # Robust standard errors
  "lmtest",       # coeftest với robust SE
  "ggplot2",      # biểu đồ
  "broom",        # tidy() — kết quả mô hình
  "here",         # quản lý đường dẫn tương đối
  "renv",         # quản lý phiên bản packages
  "flextable",    # xuất bảng ra Word
  "officer",      # xuất file Word
  "pROC",         # ROC curve
  "dcurves",      # Decision Curve Analysis
  "meta",         # meta-analysis
  "metafor"       # metafor — meta-analysis nâng cao
)"""

#: Gói nền 00_setup.R luôn cần: wrangling, đường dẫn (here::), khoá phiên bản, bảng kết quả xuất Word.
_GOI_R_NEN = ("tidyverse", "here", "renv", "broom", "gtsummary", "flextable", "officer")
#: Gói đi kèm R (không cài từ CRAN) — bỏ khỏi danh sách cài.
_GOI_R_KEM_SAN = frozenset({"base", "stats", "utils", "graphics", "grDevices", "methods", "tools", "parallel", "grid",
                            "splines", "stats4", "tcltk", "compiler", "datasets"})
#: Gói lõi tidyverse — đã cài/nạp cùng "tidyverse" ở gói nền, không liệt kê lại.
_GOI_R_TIDYVERSE = frozenset({"dplyr", "readr", "tidyr", "ggplot2", "stringr", "forcats", "purrr", "tibble",
                              "lubridate"})
#: Hàm khuôn G6 gọi TRẦN (không «gói::», không library()) — trước đây chạy được vì 00_setup.R nạp sẵn mọi gói.
#: Thêm hàm trần mới vào khuôn ⇒ thêm vào đây (test_g6_khuon_theo_thiet_ke_20261016 quét 8 thiết kế để bắt hàm sót).
_HAM_TRAN_GOI_R = {
    "coxph": "survival", "Surv": "survival", "survfit": "survival", "survdiff": "survival", "cox.zph": "survival",
    "strata": "survival", "clogit": "survival", "ggsurvplot": "survminer",
    "roc": "pROC", "auc": "pROC", "coords": "pROC", "ci.coords": "pROC", "ci.auc": "pROC", "ci": "pROC",
    "rcs": "rms", "lrm": "rms", "orm": "rms", "polr": "MASS", "clm": "ordinal",
    "vcovCL": "sandwich", "vcovHC": "sandwich", "coeftest": "lmtest", "mice": "mice", "pool": "mice",
    "glmer": "lme4", "lmer": "lme4", "CreateTableOne": "tableone", "dca": "dcurves",
    "metabin": "meta", "metagen": "meta", "metacont": "meta", "metaprop": "meta", "rma": "metafor", "escalc": "metafor",
}
_RE_HAM_TRAN_R = re.compile(r"(?<![:$\w.])(" + "|".join(re.escape(h) for h in sorted(_HAM_TRAN_GOI_R, key=len,
                                                                                        reverse=True)) + r")\(")
# 22/11/2026: «g1_design_blocks.py::_TABLES_…» trong chú thích từng thành gói «py» (00_setup.R cài gói không tồn tại) —
# tên gói đứng sau «.»/«_»/chữ số hoặc là đuôi tệp Python không phải lời gọi gói R
_RE_GOI_R = re.compile(r"(?:\b(?:library|require|requireNamespace)\(\s*[\"']?([A-Za-z][A-Za-z0-9.]+)"
                       r"|(?<![\w.])(?!py::)([A-Za-z][A-Za-z0-9.]+):::?)")


def goi_r_cho_script(*ma_r: str) -> list:
    """Gói R mà 00_setup.R phải cài/nạp = gói nền + MỌI gói các script 01–03 gọi (library/require/gói::/hàm trần).

    THÊM 16/10/2026 (F14, diễn tập C1a). Đọc cả dòng chú thích: mô hình chính đang để dạng chú thích cho thống kê viên
    bật (F15) — bật lên mà gói chưa cài thì script dừng. Gói kèm sẵn của R bị loại; thứ tự = nền rồi theo ABC."""
    thay: set = set()
    for ma in ma_r:
        for m in _RE_GOI_R.finditer(ma or ""):
            ten = m.group(1) or m.group(2)
            if ten and ten not in _GOI_R_KEM_SAN and ten not in _GOI_R_TIDYVERSE:
                thay.add(ten)
        thay.update(_HAM_TRAN_GOI_R[m.group(1)] for m in _RE_HAM_TRAN_R.finditer(ma or ""))
    return list(_GOI_R_NEN) + sorted(thay - set(_GOI_R_NEN), key=str.lower)


def make_r00_setup(study: str, seed: Optional[str] = None, seed_khong_ap_dung: bool = False,
                   r_version: Optional[str] = None, alpha: Optional[float] = None,
                   alpha_khong_ap_dung: bool = False, packages: Optional[list] = None, ham_r: str = "") -> str:
    """Sinh 00_setup.R: cài/nạp gói, seed + alpha THEO SAP đã khoá, và CHỐT KHOÁ DỮ LIỆU trước mọi phân tích.

    VÁ 04/10/2026 (soát từng cổng): G6-02 — đường R từng KHÔNG có chốt khoá nào (DATA_RAW/DATA_PROC = data/ chung của
    repo, làm sạch lại dữ liệu thô, chạy được khi G4/G5 chưa ký); nay gọi tools/kiem_khoa_phan_tich.py (đúng hợp đồng
    của khuôn Python: chữ ký + chất lượng G2/G4/G5, checksum dataset khoá) và stop() khi bị chặn; dữ liệu duy nhất được
    đọc là LOCKED_DATA; thư mục làm việc là exports/<đề tài>/06_phan_tich_R. G6-09 — seed cứng 2026 làm lệch SAP (C1a
    khoá set.seed(20260830)); nay seed/alpha/phiên bản R lấy từ SAP §10/§12; SAP chưa chốt seed ⇒ NA + nhãn [CẦN] và
    dừng khi chạy (SAP khai «không áp dụng» ⇒ NA, không dừng)."""
    if seed:
        dong_seed = (f"SEED <- {seed}   # theo SAP §10 đã khoá\n"
                     "set.seed(SEED)")
    elif seed_khong_ap_dung:
        dong_seed = "SEED <- NA   # SAP §10: seed KHÔNG ÁP DỤNG (phân tích không có bước ngẫu nhiên)"
    else:
        dong_seed = ("SEED <- NA   # [CẦN SEED THEO SAP §10]\n"
                     "if (is.na(SEED)) stop(\"SAP §10 chưa chốt seed — không chạy phân tích (G6).\")")
    dong_alpha = (f"ALPHA <- {alpha}   # theo SAP §12 đã khoá" if alpha is not None
                  else "ALPHA <- NA   # SAP §12: alpha KHÔNG ÁP DỤNG" if alpha_khong_ap_dung
                  else "ALPHA <- NA   # [CẦN ALPHA THEO SAP §12]")
    dong_r = (f"if (getRversion() < \"{r_version}\") warning(\"SAP §10 khoá R >= {r_version}; đang chạy R \", "
              "getRversion())" if r_version else "# Phiên bản R: SAP §10 không khai phiên bản — ghi sessionInfo() ở 03")
    # SỬA 16/10/2026 (F14, diễn tập C1a): danh sách gói cố định nạp survival/survminer/pROC/meta… cho MỌI thiết kế mà
    # thiếu đúng gói script dùng (C1a cắt ngang thứ bậc: `ordinal`, `brant`, `clubSandwich` ⇒ 03_analysis.R dừng). main()
    # truyền goi_r_cho_script() = gói nền + gói chính các script 01–03 gọi; caller cũ (packages=None) giữ danh sách cũ.
    if packages:
        dong_goi = ",\n".join(f'  "{g}"' for g in packages)
        khoi_goi = f"# Gói = nền + đúng gói các script 01–03 của đề tài gọi (library()/gói::)\npackages <- c(\n{dong_goi}\n)"
    else:
        khoi_goi = _KHOI_GOI_R_CU
    return f"""\
# ============================================================
# 00_setup.R — Môi trường + CHỐT KHOÁ DỮ LIỆU (đề tài {study})
# Mọi script 01–03 nạp tệp này TRƯỚC khi đọc dữ liệu — không chạy phân tích khi
# G2 (IRB), G4 (SAP) và G5 (khoá dữ liệu) chưa được ký thật.
# ============================================================

{khoi_goi}

to_install <- packages[!packages %in% installed.packages()[, "Package"]]
if (length(to_install) > 0) {{
  message("Đang cài: ", paste(to_install, collapse = ", "))
  install.packages(to_install, repos = "https://cran.rstudio.com/")
}}

suppressPackageStartupMessages(
  lapply(packages, require, character.only = TRUE)
)
{dong_r}

# Seed và alpha — theo SAP đã khoá (G4), KHÔNG tự đặt
{dong_seed}
{dong_alpha}

STUDY     <- "{study}"
REPO      <- here::here()
STUDY_DIR <- file.path(REPO, "exports", STUDY)

# ---- CHỐT DATA LOCK — dùng chung hợp đồng với khuôn Python (tools/kiem_khoa_phan_tich.py) ----
PY <- Sys.getenv("EBM_PYTHON", unset = if (.Platform$OS.type == "windows") "python" else "python3")
KHOA <- suppressWarnings(system2(PY, c(shQuote(file.path(REPO, "tools", "kiem_khoa_phan_tich.py")),
                                       "--study", STUDY), stdout = TRUE, stderr = TRUE))
MA_KHOA <- attr(KHOA, "status")
if (!is.null(MA_KHOA) && MA_KHOA != 0) stop("DỪNG — dữ liệu chưa khoá hợp lệ:\\n", paste(KHOA, collapse = "\\n"))
LOCKED_DATA <- sub("^LOCKED_DATA=", "", grep("^LOCKED_DATA=", KHOA, value = TRUE))
LOCKED_SHA  <- sub("^SHA256=", "", grep("^SHA256=", KHOA, value = TRUE))
if (length(LOCKED_DATA) != 1 || !file.exists(LOCKED_DATA)) stop("DỪNG — không xác định được dataset đã khoá.")

DATA_PROC <- file.path(STUDY_DIR, "06_phan_tich_R")
OUTPUT    <- file.path(DATA_PROC, "output")
dir.create(OUTPUT, showWarnings = FALSE, recursive = TRUE)

options(scipen = 999, digits = 4)
{ham_r}message("=== 00_setup.R hoàn tất === dataset khoá: ", basename(LOCKED_DATA), " | Seed: ", SEED)
"""


# Bản dựng sẵn cho caller cũ (test guardrail) — đề tài giữ chỗ, seed chưa chốt. main() luôn gọi make_r00_setup().
R_00_SETUP = make_r00_setup("__STUDY__")


# THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2, phát hiện LOW +
# MEDIUM gộp): _WRONG_METHOD_DESIGNS trước đây định nghĩa LẶP LẠI y hệt ở
# make_run_analysis_cli() và make_sensitivity_analysis() (cùng lớp lỗi "2 nơi
# xử lý design_code tách rời" đã ghi nhận nhiều lần trong file này) — nay
# hoist thành hằng số module-level DÙNG CHUNG, và gộp luôn logic "chèn cảnh
# báo sau shebang" thành 1 helper dùng chung cho CẢ 4 hàm sinh script (bao
# gồm make_r01_cleaning/make_r02_tables — trước đây 2 hàm này sinh code
# cohort-style KHÔNG ĐIỀU KIỆN cho MỌI design_code, không có cảnh báo gì,
# trong khi 03_analysis.R/CLI/sensitivity đã có cảnh báo từ 2026-07-20).
_WRONG_METHOD_DESIGNS = {"cross_sectional", "diagnostic", "prediction", "sr_ma", "qualitative"}

_METHOD_HINT_BY_DESIGN = {
    # SỬA 2026-09-01: thêm vế thứ bậc — hint này cấy vào 01/02/CLI/sensitivity
    # (khuôn cohort) cho MỌI ca cross_sectional, phải đúng cho cả kết cục nhị
    # phân LẪN thứ bậc (SAP khai proportional odds → 03_analysis.R là chuẩn).
    "cross_sectional": "hồi quy logistic đa biến (OR) — kết cục THỨ BẬC thì "
                       "proportional odds (cOR), xem 03_analysis.R",
    "diagnostic": "ROC/AUC, độ nhạy và độ đặc hiệu kèm KTC 95% (báo cáo theo STARD 2015)",
    "prediction": "mô hình tiên lượng (TRIPOD+AI) — KHÔNG phải Cox đơn biến",
    "sr_ma": "tổng hợp bằng chứng (PRISMA) trên bảng STUDY-LEVEL, không phải participant-level",
    "qualitative": "mã hóa chủ đề (COREQ/SRQR) — KHÔNG có mô hình thống kê suy diễn",
}


def _insert_warning_after_shebang(code: str, warn: str) -> str:
    """Chèn cảnh báo NGAY sau dòng shebang (nếu có) để nổi bật ngay đầu file;
    nếu không có shebang, chèn lên đầu."""
    if code.startswith("#!"):
        first_nl = code.index("\n") + 1
        return code[:first_nl] + warn + code[first_nl:]
    return warn + code


def _cohort_style_wrong_method_warning(design_code: str, script_name: str) -> str:
    """Cảnh báo dùng chung cho 01_cleaning.R/02_tables.R khi design_code nằm
    trong _WRONG_METHOD_DESIGNS — 2 script này sinh mutate/Table-1-theo-nhóm-
    phơi-nhiễm CỐ ĐỊNH không phù hợp các thiết kế không có trục phơi nhiễm/
    kết cục nhị phân kiểu cohort (vd định tính không có biến số để 'làm sạch'
    theo kiểu này, SR/MA là bảng study-level chứ không phải participant-level)."""
    method_hint = _METHOD_HINT_BY_DESIGN[design_code]
    return (
        f"# ⚠️  [CẦN CHÚ Ý — THIẾT KẾ {design_code.upper()}]\n"
        f"# {script_name} sinh theo khuôn mặc định (biến phơi nhiễm/kết cục kiểu\n"
        "# cohort) — KHÔNG chắc phù hợp thiết kế này (cần "
        f"{method_hint}).\n"
        "# Rà lại với thống kê viên trước khi dùng làm bước làm sạch/mô tả chính;\n"
        "# xem SAP (A5) §4-§6 để biết đúng khung phân tích cho thiết kế này.\n\n"
    )


def _dac_thu(v: dict) -> Optional[dict]:
    """05/12/2026 (M7 bước 3, kịch bản trọn vòng cohort_truoc_sau): SAP §4 khoá họ phân tích ĐẶC THÙ — chuỗi thời gian
    ngắt quãng («its») hoặc trước–sau ghép cặp («paired»). Khuôn Cox/logistic/tuyến tính theo mã chuỗi + effect_type khi
    đó SAI phương pháp: CLI Python và tệp độ nhạy chỉ còn DẪN ĐƯỜNG tới chay_sap_g6 (ước lượng chính thức + kiểm chéo
    R/SPSS), A7 mô tả đúng phương pháp. Mọi lớp rẽ theo CÙNG cờ với R_ANALYSIS_MAP_FUNC. Trước bản vá: trước–sau không
    có biến phơi nhiễm ⇒ make_run_analysis_cli sập (`replace(..., None)`); ITS nhận CLI Cox chạy ra HR vô nghĩa."""
    if v.get("paired"):
        nhi = v.get("ket_cuc_kieu") == "nhi_phan"
        return {"nhan": "trước–sau ghép cặp",
                "phuong_phap": ("McNemar tiệm cận + hiệu tỷ lệ sau − trước (KTC 95% Newcombe)" if nhi
                                else "t ghép cặp trên hiệu sau − trước (hiệu trung bình + KTC 95%)"),
                "thu_vien": "stats", "bien": f"{v.get('cap_truoc')} → {v.get('outcome')}"}
    if v.get("do_lap"):  # 06/12/2026 (G6 phương án b — trọn vòng rct_do_lap)
        return {"nhan": "đo lặp — mô hình hỗn hợp",
                "phuong_phap": ("mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên theo người, nhóm × thời gian; REML, "
                                "bậc tự do Satterthwaite; độ nhạy GEE"),
                "thu_vien": "lme4, pbkrtest, geepack",
                "bien": f"{', '.join(v.get('cot_lan_do') or [])} × {v.get('exposure') or 'thời gian'}"}
    if v.get("canh_tranh"):  # 06/12/2026 (M2 — trọn vòng thuan_tap_canh_tranh)
        return {"nhan": "nguy cơ cạnh tranh — Fine–Gray",
                "phuong_phap": ("mô hình hazard dưới phân phối Fine–Gray (SHR, sai số chuẩn vững theo người) + Cox theo "
                                "nguyên nhân cho cả hai loại biến cố + tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm; "
                                "trùng thời điểm theo Breslow"),
                "thu_vien": "survival",
                "bien": f"{v.get('time_col')}/{v.get('su_kien_col')} (0/1/2)/{v.get('exposure')}"}
    if v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập)
        return {"nhan": "ca–thuần tập — Cox có trọng số",
                "phuong_phap": ("Cox có trọng số trên tiểu thuần tập ngẫu nhiên cùng mọi ca — trọng số Prentice (chính) "
                                "và Barlow (độ nhạy, nghịch đảo tỷ lệ chọn tiểu thuần tập), trùng thời điểm theo "
                                "Breslow, sai số chuẩn vững theo người (Barlow 1999; Therneau & Li 1999); tỷ suất biến "
                                "cố theo nhóm từ người–thời gian của tiểu thuần tập nhân nghịch đảo tỷ lệ chọn; kiểm "
                                "hazard tỷ lệ bằng nhóm × log t"),
                "thu_vien": "survival",
                "bien": (f"{v.get('time_col')}/{v.get('su_kien_col')} (0/1)/{v.get('ctt_s')} (tiểu thuần tập 0/1)/"
                         f"{v.get('exposure')}; N thuần tập nguồn = {v.get('ctt_N')}")}
    if v.get("sccs"):  # 17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng)
        a, b = v.get("sccs_cs") or (None, None)
        return {"nhan": "chuỗi ca tự đối chứng — Poisson có điều kiện",
                "phuong_phap": ("hồi quy Poisson có điều kiện theo người với offset log số ngày của từng khoảng — tỷ số "
                                f"tỷ suất (IRR) của cửa sổ nguy cơ ngày {a}–{b} sau ngày bắt đầu phơi nhiễm so với thời "
                                "gian đối chứng của CHÍNH người đó, KTC 95% Wald (Farrington 1995; Whitaker 2006); kiểm "
                                "phơi nhiễm phụ thuộc biến cố bằng cửa sổ ngay trước phơi nhiễm ước lượng thành tham "
                                "số riêng"),
                "thu_vien": "stats",
                "bien": (f"{v.get('time_col')} (giai đoạn quan sát, ngày)/{v.get('outcome')} (ngày biến cố)/"
                         f"{v.get('exposure')} (ngày bắt đầu phơi nhiễm)")}
    if v.get("giai_thua"):  # 17/12/2026 (loại 13/23 — trọn vòng thử nghiệm ngẫu nhiên giai thừa)
        return {"nhan": "thử nghiệm giai thừa 2 × 2 — hồi quy tuyến tính theo hai yếu tố",
                "phuong_phap": ("phân tích giai thừa: hồi quy tuyến tính của kết cục chính theo yếu tố A + yếu tố B "
                                "(mã 0/1), hiệu chỉnh giá trị nền và hiệp biến định trước — hiệu số trung bình của "
                                "từng yếu tố kèm KTC 95% theo t; ước lượng tương tác A × B (mô hình có số hạng tích), "
                                "hiệu ứng mỗi yếu tố theo mức của yếu tố kia, phân tích nhiều nhánh so với chứng kép "
                                "(CONSORT giai thừa 2023; Montgomery 2003)"),
                "thu_vien": "stats",
                "bien": (f"{v.get('outcome')} (kết cục chính)/{v.get('exposure')} (yếu tố A)/"
                         f"{v.get('gt_yeu_to_b')} (yếu tố B)" + "".join(f" + {h}" for h in v.get("covariates") or []))}
    if v.get("di_truyen"):  # 17/12/2026 (loại 12/23 — trọn vòng nghiên cứu liên quan di truyền)
        return {"nhan": "liên quan di truyền — logistic cộng tính theo số bản sao alen",
                "phuong_phap": ("hồi quy logistic không điều kiện với số bản sao alen thứ yếu (0, 1, 2) là biến số — "
                                "tỷ số chênh cho mỗi bản sao alen, KTC 95% Wald trên thang log; tần số kiểu gen và tần "
                                "số alen hai nhóm; cân bằng Hardy–Weinberg ở nhóm chứng bằng kiểm định CHÍNH XÁC "
                                "(Wigginton 2005); kiểm định xu hướng Cochran–Armitage trên bảng kiểu gen (Sasieni "
                                "1997); mô hình bổ sung trội, lặn và kiểu gen 2 bậc tự do kèm kiểm định tỷ số hợp lý"),
                "thu_vien": "stats",
                "bien": (f"{v.get('outcome')} (nhóm bệnh–chứng)/{v.get('exposure')} (số bản sao alen thứ yếu)"
                         + "".join(f" + {h}" for h in v.get("covariates") or []))}
    if v.get("sinh_thai"):  # 17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái)
        d_ = v.get("st_delta")
        return {"nhan": "nghiên cứu sinh thái — nhị thức âm theo khu vực",
                "phuong_phap": ("hồi quy nhị thức âm NB2 trên số ca của từng khu vực với offset log số ca kỳ vọng (chuẩn "
                                f"hoá gián tiếp) — tỷ số tỷ suất mỗi {d_:g} đơn vị phơi nhiễm khu vực, KTC 95% Wald; "
                                "kiểm quá phân tán bằng tỷ số hợp lý so với Poisson; quasi-Poisson là phân tích bổ sung; "
                                "VIF của phơi nhiễm và hiệp biến khu vực; SMR theo tam phân vị phơi nhiễm (Morgenstern "
                                "1995; Lyles 2007)"),
                "thu_vien": "MASS",
                "bien": (f"{v.get('outcome')} (số ca)/{v.get('st_ky_vong')} (số ca kỳ vọng)/{v.get('exposure')} "
                         "(phơi nhiễm khu vực)" + "".join(f" + {h}" for h in v.get("covariates") or []))}
    if v.get("diem_xu_huong"):  # 06/12/2026 (M3 — trọn vòng thuan_tap_diem_xu_huong)
        nhi = v.get("iptw_kieu") == "nhi_phan"
        return {"nhan": "điểm xu hướng — IPTW",
                "phuong_phap": (f"trọng số nghịch đảo xác suất điều trị ({v.get('iptw_uoc_luong') or 'ATE'}) theo điểm "
                                "xu hướng hồi quy logistic; GLM có trọng số chỉ gồm nhóm, sai số chuẩn sandwich HC0 — "
                                + ("hiệu nguy cơ (chính), tỷ số nguy cơ, tỷ số chênh" if nhi else "hiệu trung bình")
                                + "; cân bằng |SMD| < 0,1, chồng lấn, cỡ mẫu hiệu dụng"),
                "thu_vien": "stats, sandwich",
                "bien": f"{v.get('outcome')}/{v.get('exposure')} | điểm xu hướng: {', '.join(v.get('covariates') or [])}"}
    if v.get("nhi_thuc_am"):  # 06/12/2026 (M4 — trọn vòng rct_nhi_thuc_am)
        tg = v.get("nb_thoi_gian")
        return {"nhan": "kết cục đếm — nhị thức âm",
                "phuong_phap": ("hồi quy nhị thức âm NB2 liên kết log" + (f", offset log({tg})" if tg else "")
                                + "; θ hợp lý cực đại (MASS::glm.nb); tỷ số tỷ suất (IRR) của nhóm, KTC 95% Wald thang "
                                  "log; kiểm định tỷ số hợp lý so với Poisson"),
                "thu_vien": "MASS",
                "bien": (f"{v.get('outcome')} ~ {v.get('exposure')}"
                         + "".join(f" + {h}" for h in v.get("covariates") or [])
                         + (f" + offset(log({tg}))" if tg else ""))}
    if v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06 — trọn vòng gộp mạng lưới)
        return {"nhan": "phân tích gộp mạng lưới tần suất — so sánh trực tiếp và gián tiếp",
                "phuong_phap": ("bình phương tối thiểu có trọng số trên các so sánh (Rücker 2012), τ² mô men của "
                                "mạng lưới, hiệu ứng ngẫu nhiên cho mọi cặp can thiệp; không nhất quán bằng thiết kế × "
                                "điều trị (Higgins 2012) và tách nút (Dias 2010); xếp hạng P-score (Rücker & Schwarzer "
                                "2015) — PRISMA-NMA 2015"),
                "thu_vien": "base",
                "bien": (f"{v.get('nm_hieu_ung')} (SE {v.get('nm_sai_so')}) ~ {v.get('nm_can_thiep_1')} vs "
                         f"{v.get('nm_can_thiep_2')}; mỗi dòng một nghiên cứu hai nhánh")}
    if v.get("thi_diem_ty_le"):  # 15/12/2026 (pilot_feasibility — trọn vòng rct_thi_diem)
        return {"nhan": "thử nghiệm ngẫu nhiên thí điểm/khả thi — ước lượng tỷ lệ chỉ số khả thi",
                "phuong_phap": ("tỷ lệ của từng chỉ số khả thi kèm KTC 95% score Wilson trên mẫu số của chính chỉ số, "
                                "chung và theo nhóm phân bổ, đặt cạnh tiêu chí chuyển tiếp ấn định trước; kết cục lâm "
                                "sàng mô tả theo nhóm; không kiểm định hiệu quả, không giá trị p (CONSORT Pilot 2016 — "
                                "Eldridge 2016; Thabane 2010)"),
                "thu_vien": "DescTools",
                "bien": f"{v.get('outcome')} (0/1) theo nhóm `{v.get('exposure')}`; mỗi dòng một người"}
    if v.get("delphi"):  # 16/12/2026 (loại 4/23 — trọn vòng đồng thuận Delphi)
        return {"nhan": "đồng thuận chuyên gia Delphi — tổng hợp điểm chấm từng mục qua các vòng",
                "phuong_phap": ("với từng mục ở từng vòng: số điểm, trung vị, tứ phân vị 1 và 3, phần trăm chấm 7–9 "
                                "và 1–3 trên thang 1–9; phân loại đưa vào, loại hoặc chưa đồng thuận theo ngưỡng định "
                                "trước, phân loại cuối theo vòng cuối; số và phần trăm phản hồi từng vòng so với số "
                                "được mời (ACCORD 2024; Diamond 2014); hội đồng chọn có chủ đích nên không có khoảng "
                                "tin cậy hay kiểm định"),
                "thu_vien": "base",
                "bien": (f"{len(v.get('dp_cot') or [])} cột điểm ({(len(v.get('dp_cot') or []) // max(int(v.get('dp_vong') or 1), 1))} "
                         f"mục × {v.get('dp_vong')} vòng); mỗi dòng một thành viên hội đồng")}
    if v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23 — trọn vòng báo cáo ca)
        return {"nhan": "báo cáo ca lâm sàng — mô tả diễn tiến theo dòng thời gian",
                "phuong_phap": ("giá trị từng chỉ số ở mỗi mốc của dòng thời gian, giá trị đầu và cuối, thay đổi tuyệt "
                                "đối và tương đối, nhỏ nhất và lớn nhất kèm mốc xảy ra (CARE 2013 mục 7 và 10); một "
                                "người bệnh nên không có khoảng tin cậy hay kiểm định (Murad 2018)"),
                "thu_vien": "base",
                "bien": ", ".join(v.get("ca_cot") or []) + "; một dòng — một người bệnh"}
    if v.get("n_cua_1"):  # 11/12/2026 (YC-06 — trọn vòng loạt thử nghiệm N-of-1)
        return {"nhan": "loạt thử nghiệm N-of-1 — ước lượng từng người và gộp",
                "phuong_phap": ("trung bình hiệu B − A qua các chu kỳ cho TỪNG người kèm KTC 95% theo t (CENT 2015 mục "
                                "17a); gộp bằng phép thử t một mẫu trên trung bình từng người, bậc tự do số người − 1 "
                                "(Jiang 2025); thành phần tương tác điều trị × người ψ theo mô men (Senn 2019)"),
                "thu_vien": "base",
                "bien": ", ".join(v.get("n1_cot") or []) + "; mỗi dòng một người"}
    if v.get("ban_do"):  # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi)
        cc = v.get("bd_cot_cheo")
        return {"nhan": "tổng quan phạm vi — lập bản đồ chứng cứ",
                "phuong_phap": ("đếm số nguồn theo nhóm của biến biểu đồ hoá, tỷ lệ kèm KTC 95% điểm số Wilson; bảng "
                                "chéo hai chiều, ô trống = khoảng trống chứng cứ (PRISMA-ScR — Tricco 2018; JBI — Peters "
                                "2020); không gộp hiệu ứng, không kiểm định"),
                "thu_vien": "base",
                "bien": f"{v.get('bd_cot')}" + (f" × {cc}" if cc else "") + "; mỗi dòng một nguồn"}
    if v.get("mr"):  # 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu)
        return {"nhan": "ngẫu nhiên Mendel hai mẫu — IVW trên thống kê tóm tắt",
                "phuong_phap": ("IVW tác động ngẫu nhiên nhân tính (phân tích chính — Burgess 2013); MR-Egger và trung vị "
                                "có trọng số (bootstrap) là độ nhạy (Bowden 2015, 2016); F từng SNP, Q Cochran/Rücker, "
                                "I²GX đánh giá giả định biến công cụ"),
                "thu_vien": "stats",
                "bien": (f"{v.get('mr_beta_y')} (SE {v.get('mr_se_y')}) ~ {v.get('mr_beta_x')} (SE {v.get('mr_se_x')}); "
                         f"mỗi dòng một SNP `{v.get('mr_snp')}`")}
    if v.get("mot_nhanh"):  # 08/12/2026 (việc 3 — trọn vòng thử nghiệm một nhánh)
        tk = v.get("mn_thiet_ke")
        return {"nhan": "thử nghiệm một nhánh — tỷ lệ đáp ứng so với p0",
                "phuong_phap": (("thiết kế hai giai đoạn Simon đã khoá (n1 = {n1}, r1 = {r1}, n = {n}, r = {r}); kết "
                                 "luận theo quy tắc x > r; p, KTC 90% và ước lượng không chệch trung vị theo thứ tự "
                                 "giai đoạn (Koyama & Chen 2008)").format(n1=tk["n1"], r1=tk["r1"], n=tk["n_ke_hoach"],
                                                                          r=tk["r"]) if tk else
                                "phép thử nhị thức chính xác một phía so với p0; KTC Clopper–Pearson 90% và 95%"),
                "thu_vien": "stats",
                "bien": f"{v.get('outcome')} (0/1, ITT) so với p0 = {v.get('mn_p0')}"
                        + (f"; giai đoạn tuyển `{v.get('mn_giai_doan')}`" if tk else "")}
    if v.get("dong_thuan"):  # 06/12/2026 (M5 — trọn vòng cat_ngang_dong_thuan)
        ng = v.get("dt_nguong")
        return {"nhan": "đồng thuận hai phương pháp đo — Bland–Altman + ICC",
                "phuong_phap": ("độ chệch (KTC 95% t) và giới hạn đồng thuận 95% = độ chệch ± 1,96 ĐLC của hiệu, KTC 95% "
                                "của từng giới hạn (SE ≈ √(3s²/n), Bland & Altman 1999); ICC(A,1) hai chiều ngẫu nhiên, đồng "
                                "thuận tuyệt đối; "
                                "chệch tỷ lệ (hồi quy hiệu theo trung bình)"
                                + (f"; so cận ngoài KTC với ngưỡng ±{ng:g} định trước" if ng else "")),
                "thu_vien": "irr, stats",
                "bien": f"{v.get('outcome')} − {v.get('dt_phuong_phap_b')} (cùng người)"}
    if v.get("its"):
        return {"nhan": "chuỗi thời gian ngắt quãng",
                "phuong_phap": "hồi quy phân đoạn, sai số AR(1), REML, bậc tự do Satterthwaite",
                "thu_vien": "nlme, emmeans", "bien": f"{v.get('outcome')}/{v.get('time_col')}/{v.get('exposure')}"}
    return None


def _nhan_phoi_nhiem(v: dict) -> str:
    """Nhãn biến phơi nhiễm trong script/A7 — trước–sau ghép cặp không có (mỗi người là đối chứng của chính mình)."""
    if v.get("paired"):
        return f"không có — trước–sau ghép cặp (lần đo trước: {v.get('cap_truoc')})"
    return str(v.get("exposure"))


def ap_cap_truoc_sau(v: dict) -> Optional[str]:
    """05/12/2026 (M7 bước 3): cặp lần đo trước–sau của kết cục chính THEO MA TRẬN mục tiêu–biến (vai «do_truoc», MT-13
    — `ma_tran_muc_tieu_bien.cap_do_truoc`, cùng chỗ ghép với bộ kiểm G3). G6 không đoán cặp theo tên biến. Trả lý do DỪNG
    khi SAP §4 khoá ghép cặp mà ma trận không ghép được lần đo trước hoặc không rõ kiểu kết cục; None khi đi tiếp.
    Ghép cặp không hiệu chỉnh hiệp biến (SAP §4) ⇒ covariates rỗng; Bảng 1 mô tả lần đo trước + biến «mo_ta»."""
    vt = v.get("vai_tro_ma_tran") or {}
    kc = str(v.get("outcome") or "")
    cap = {str(k).lower(): t for k, t in (vt.get("do_truoc") or {}).items()}
    truoc = cap.get(kc.lower())
    kieu = vt.get("ket_cuc_kieu") if str(vt.get("ket_cuc") or "").lower() == kc.lower() else None
    if not truoc:
        return (f"SAP §4 khoá trước–sau ghép cặp nhưng ma trận mục tiêu–biến không ghép lần đo trước cho kết cục chính "
                f"`{kc}` (vai «do_truoc», MT-13) — G6 không đoán cặp theo tên biến. Việc tiếp: agent bien-so-nghien-cuu "
                "thêm dòng «do_truoc» cùng mục tiêu, khái niệm, kiểu với kết cục rồi chạy "
                "python tools/ma_tran_muc_tieu_bien.py kiem")
    if kieu not in ("nhi_phan", "lien_tuc"):
        return (f"SAP §4 khoá trước–sau ghép cặp nhưng kiểu của kết cục chính `{kc}` theo ma trận là `{kieu}` — chỉ "
                "nhận «nhi_phan» (McNemar) hoặc «lien_tuc» (t ghép cặp); kết cục SAP §2 lệch ma trận thì thống nhất ở G3/G4")
    v["cap_truoc"], v["ket_cuc_kieu"] = truoc, kieu
    v["exposure"], v["covariates"] = None, []
    v["bien_bang1"] = [b for b in dict.fromkeys([truoc, *(vt.get("mo_ta") or [])]) if b and b != kc]
    v.setdefault("detection_log", []).append(
        f"✅ Cặp trước–sau THEO MA TRẬN (MT-13): {truoc} → {kc} ({kieu}); không có biến phơi nhiễm, không hiệu chỉnh "
        "hiệp biến (mỗi người là đối chứng của chính mình — SAP §4)")
    return None


def ten_ket_cuc_dai(cot: list) -> str:
    """Tên cột kết cục của dạng DÀI dựng từ các cột đo lặp: tiền tố chung bỏ hậu tố thời điểm («ha_tt_t0…t6» ⇒
    «ha_tt»); không có tiền tố dùng được ⇒ «ket_cuc_do_lap». Không trùng cột rộng nào."""
    import os  # noqa: PLC0415

    goc = re.sub(r"_[A-Za-z]{0,2}$", "", os.path.commonprefix([str(c) for c in cot])).rstrip("_")
    return goc if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", goc) and goc not in cot else "ket_cuc_do_lap"


def ap_do_lap(v: dict, out: Path) -> Optional[str]:
    """06/12/2026 (G6 phương án b — trọn vòng rct_do_lap): SAP §4 khoá họ «do_lap» ⇒ cột của MỌI lần đo của kết cục
    chính THEO MA TRẬN (vai «lan_do» + kết cục là lần đo cuối, MT-14 — `ma_tran_muc_tieu_bien.cap_lan_do`) và thời
    điểm THEO LỊCH G1 (`bien_the_thiet_ke.lich_do_lap`, cùng tham số bộ tính cỡ mẫu G3). G6 không đoán cột theo tên
    biến. Trả lý do DỪNG khi thiếu một trong hai hoặc số cột ≠ số thời điểm; None khi đi tiếp. Mô hình SAP §4 là nhóm ×
    thời gian, lần đo nền là một lần đo trong mô hình ⇒ không hiệu chỉnh hiệp biến; Bảng 1 mô tả lần đo nền + hiệp biến
    (thuần tập thêm biến mô tả) theo nhóm."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    vt = v.get("vai_tro_ma_tran") or {}
    kc = str(v.get("outcome") or "")
    lan = {str(k).lower(): t for k, t in (vt.get("lan_do") or {}).items()}.get(kc.lower())
    lich = BT.lich_do_lap(MT.doc_meta(out))
    if not lan:
        return (f"SAP §4 khoá mô hình đo lặp nhưng ma trận mục tiêu–biến không có lần đo lặp cho kết cục chính `{kc}` "
                "(vai «lan_do», MT-14) — G6 không đoán cột theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm các "
                "dòng «lan_do» (lần đo sớm hơn, theo thứ tự lịch) cùng mục tiêu, khái niệm, kiểu với kết cục rồi chạy "
                "python tools/ma_tran_muc_tieu_bien.py kiem")
    cot = [*lan, kc]
    if not lich or len(lich) != len(cot):
        return (f"SAP §4 khoá mô hình đo lặp nhưng lịch đo G1 ({lich or 'chưa khai'}) không khớp {len(cot)} cột đo của "
                f"ma trận ({', '.join(cot)}) — khai gate_params.G1.bien_the_thiet_ke (ma «repeated_measures», "
                "co_mau.tham_so.thoi_diem) đúng một thời điểm cho mỗi cột")
    v["cot_lan_do"], v["moc_lan_do"] = cot, lich
    v["ket_cuc_kieu"] = vt.get("ket_cuc_kieu") if str(vt.get("ket_cuc") or "").lower() == kc.lower() else None
    v["ket_cuc_dai"] = ten_ket_cuc_dai(cot)
    v["covariates"] = []
    # Bảng 1 = lần đo nền + hiệp biến; mã chuỗi RCT bỏ biến vai «mo_ta» (lần đo cuối, biến cố bất lợi… đo SAU phân bổ
    # — CONSORT: bảng đặc điểm LÚC VÀO), cùng bộ biến với Bảng 1 Python (đặc tả «vars» của thống kê viên)
    mo_ta = [] if BT._ma_chuoi_de_tai(MT.doc_meta(out)) == "rct" else list(vt.get("mo_ta") or [])
    v["bien_bang1"] = [b for b in dict.fromkeys([cot[0], *mo_ta, *(vt.get("hiep_bien") or [])])
                       if b and b not in cot[1:] and b != v.get("exposure")]
    v.setdefault("detection_log", []).append(
        f"✅ Đo lặp THEO MA TRẬN (MT-14) + lịch G1: {', '.join(f'{c} (t = {t:g})' for c, t in zip(cot, lich))}; mô "
        f"hình hỗn hợp {v['ket_cuc_dai']} ~ {v.get('exposure') or '1'} × thời gian, hệ số chặn ngẫu nhiên theo người "
        "(SAP §4) — không hiệu chỉnh hiệp biến")
    return None


#: mã sự kiện của phân tích nguy cơ cạnh tranh (cùng quy ước `mo_hinh_canh_tranh.MA_SU_KIEN`)
MA_SU_KIEN_CANH_TRANH = (0, 1, 2)


def ap_canh_tranh(v: dict) -> Optional[str]:
    """06/12/2026 (M2 — trọn vòng thuan_tap_canh_tranh): SAP §4 khoá họ «canh_tranh» ⇒ biến MÃ SỰ KIỆN theo ma trận
    mục tiêu–biến (vai «su_kien»: 0 kiểm duyệt · 1 biến cố quan tâm · 2 biến cố cạnh tranh) và biến THỜI GIAN (kết cục
    chính kiểu «thoi_gian_den_su_kien», hoặc vai «thoi_gian»). G6 không đoán theo tên biến. Trước bản vá nhánh Cox
    sinh `Surv(time = <thời gian>, event = <thời gian>)` (biến cố lấy nhầm kết cục chính là biến thời gian) và coi biến
    cố cạnh tranh là kiểm duyệt — đúng sai lệch 1 − KM mà SAP Fine–Gray định tránh (Austin 2016, PMID 26858290).

    Trả lý do DỪNG khi thiếu biến hoặc từ điển G5 khai mã sự kiện ngoài 0/1/2 (hoặc thiếu mã 1); None khi đi tiếp.
    Hiệp biến giữ theo ma trận/SAP §5 (Fine–Gray hiệu chỉnh — SAP §4)."""
    vt = v.get("vai_tro_ma_tran") or {}
    sk = vt.get("su_kien")
    if not sk:
        return ("SAP §4 khoá phân tích nguy cơ cạnh tranh nhưng ma trận mục tiêu–biến không có biến mã sự kiện (vai "
                "«su_kien»: 0 kiểm duyệt · 1 biến cố quan tâm · 2 biến cố cạnh tranh) — G6 không đoán theo tên biến. "
                "Việc tiếp: agent bien-so-nghien-cuu thêm dòng «su_kien» rồi chạy python tools/ma_tran_muc_tieu_bien.py "
                "kiem")
    kc = str(v.get("outcome") or "")
    if vt.get("ket_cuc_kieu") == "thoi_gian_den_su_kien" and kc.lower() == str(vt.get("ket_cuc") or "").lower():
        tg = kc
    else:
        tg = vt.get("thoi_gian")
    if not tg:
        return ("SAP §4 khoá phân tích nguy cơ cạnh tranh nhưng ma trận mục tiêu–biến không có biến thời gian (kết cục "
                "chính kiểu «thoi_gian_den_su_kien» hoặc vai «thoi_gian») — G6 không đoán theo tên biến")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [b for b in (sk, tg) if co and str(b).lower() not in co]
    if vang:
        return f"biến nguy cơ cạnh tranh của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    lua_chon = {str(k).lower(): c for k, c in (v.get("lua_chon_bien") or {}).items()}.get(str(sk).lower(), "")
    ma = [p.split(",", 1)[0].strip() for p in str(lua_chon).split("|") if p.strip()]
    if ma and (not all(re.fullmatch(r"\d+", m) for m in ma) or not {int(m) for m in ma} <= set(MA_SU_KIEN_CANH_TRANH)
               or 1 not in {int(m) for m in ma}):
        return (f"biến mã sự kiện `{sk}` của từ điển G5 có mã {', '.join(ma)} — phân tích nguy cơ cạnh tranh cần mã 0 "
                "(kiểm duyệt), 1 (biến cố quan tâm), 2 (biến cố cạnh tranh); sửa Choices của biến ở G5")
    v["su_kien_col"], v["time_col"] = sk, tg
    v.setdefault("detection_log", []).append(
        f"✅ Nguy cơ cạnh tranh THEO MA TRẬN: thời gian `{tg}`, mã sự kiện `{sk}` (0 kiểm duyệt · 1 biến cố quan tâm · "
        f"2 biến cố cạnh tranh), nhóm `{v.get('exposure')}` — Fine–Gray hiệu chỉnh "
        f"{', '.join(v.get('covariates') or []) or 'không hiệp biến'} (SAP §4)")
    return None


def ap_ca_thuan_tap(v: dict, meta: Optional[dict]) -> Optional[str]:
    """17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): SAP §4 khoá họ «ca_thuan_tap» ⇒ bốn cột THEO MA TRẬN mục
    tiêu–biến: thời gian (kết cục chính kiểu «thoi_gian_den_su_kien», hoặc vai «thoi_gian»), chỉ báo biến cố (vai
    «su_kien», 0/1 — có ở cả ca trong lẫn ngoài tiểu thuần tập), cờ tiểu thuần tập (vai «tieu_thuan_tap», 0/1 — 1 =
    người được chọn ngẫu nhiên lúc vào) và nhóm phơi nhiễm; số người của thuần tập nguồn N lấy từ G1 ĐÃ CHỐT
    (`bien_the_thiet_ke.co_mau.tham_so.n_thuan_tap`) cho tỷ lệ chọn α. G6 không đoán theo tên biến và không đếm lại N
    từ dữ liệu (dữ liệu chỉ có tiểu thuần tập + ca). Không bản vá này khuôn mã chuỗi thuần tập sinh Cox không trọng số
    trên mẫu ca–thuần tập — coi ca bị chọn thừa như thuần tập đầy đủ ⇒ HR và KTC sai (Barlow 1999, PMID 10580779).
    Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    sk, s = vt.get("su_kien"), vt.get("tieu_thuan_tap")
    kc = str(v.get("outcome") or "")
    if vt.get("ket_cuc_kieu") == "thoi_gian_den_su_kien" and kc.lower() == str(vt.get("ket_cuc") or "").lower():
        tg = kc
    else:
        tg = vt.get("thoi_gian")
    thieu = [ten for ten, b in (("thời gian (kết cục chính kiểu «thoi_gian_den_su_kien» hoặc vai «thoi_gian»)", tg),
                                ("chỉ báo biến cố (vai «su_kien»: 1 = ca, 0 = kiểm duyệt)", sk),
                                ("cờ tiểu thuần tập (vai «tieu_thuan_tap»: 1 = trong tiểu thuần tập)", s)) if not b]
    if thieu:
        return ("SAP §4 khoá phân tích ca–thuần tập nhưng ma trận mục tiêu–biến thiếu biến " + "; ".join(thieu)
                + " — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm dòng rồi chạy python "
                "tools/ma_tran_muc_tieu_bien.py kiem")
    if not v.get("exposure"):
        return ("SAP §4 khoá phân tích ca–thuần tập nhưng không xác định được biến phơi nhiễm (ma trận, vai "
                "«phoi_nhiem»)")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [str(b) for b in (tg, sk, s) if co and str(b).lower() not in co]
    if vang:
        return f"biến ca–thuần tập của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    lc = {str(k).lower(): c for k, c in (v.get("lua_chon_bien") or {}).items()}
    for b in (sk, s):
        ma = [p.split(",", 1)[0].strip() for p in str(lc.get(str(b).lower(), "")).split("|") if p.strip()]
        if ma and set(ma) != {"0", "1"}:
            return (f"biến `{b}` của từ điển G5 có mã {', '.join(ma)} — phân tích ca–thuần tập cần mã 0/1 (chỉ báo ca "
                    "và cờ tiểu thuần tập); sửa Choices của biến ở G5")
    bt = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    ts = ((bt.get("co_mau") or {}).get("tham_so") or {}) if isinstance(bt, dict) else {}
    N = ts.get("n_thuan_tap")
    if isinstance(N, bool) or not isinstance(N, (int, float)) or N < 2 or int(N) != N:
        return ("phân tích ca–thuần tập cần số người của thuần tập nguồn định trước ở G1 — khai "
                "gate_params.G1.bien_the_thiet_ke (ma «case_cohort», co_mau.tham_so.n_thuan_tap, số nguyên ≥ 2); "
                "G6 không đếm lại từ dữ liệu (dữ liệu chỉ gồm tiểu thuần tập và ca)")
    v["time_col"], v["su_kien_col"], v["ctt_s"], v["ctt_N"] = tg, sk, s, int(N)
    v.setdefault("detection_log", []).append(
        f"✅ Ca–thuần tập THEO MA TRẬN: thời gian `{tg}`, chỉ báo ca `{sk}` (0/1), cờ tiểu thuần tập `{s}` (0/1), nhóm "
        f"`{v.get('exposure')}`, thuần tập nguồn N = {int(N)} (G1 đã chốt) — Cox có trọng số Prentice (chính) và Barlow "
        f"(độ nhạy) hiệu chỉnh {', '.join(v.get('covariates') or []) or 'không hiệp biến'} (SAP §4)")
    return None


def ap_sccs(v: dict, meta: Optional[dict]) -> Optional[str]:
    """17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng): SAP §4 khoá họ «sccs» ⇒ ba cột THEO MA TRẬN mục
    tiêu–biến, đơn vị NGÀY nguyên đánh số từ ngày đầu giai đoạn quan sát: độ dài giai đoạn quan sát (vai «thoi_gian»),
    ngày biến cố (kết cục chính) và ngày bắt đầu phơi nhiễm (vai «phoi_nhiem»). Cửa sổ nguy cơ lấy từ G1 ĐÃ CHỐT
    (`bien_the_thiet_ke.co_mau.tham_so`: `cua_so` số ngày, tuỳ chọn `cua_so_dau` ngày bắt đầu tính từ ngày phơi nhiễm,
    mặc định 0) — G6 không tự chọn cửa sổ sau khi thấy dữ liệu. Không bản vá này khuôn mã chuỗi thuần tập sinh hồi quy
    giữa người trên mẫu chỉ có ca — không có người «không biến cố» để so (Whitaker 2006, PMID 16220518).
    Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    qs, bc, pn = vt.get("thoi_gian"), v.get("outcome"), v.get("exposure")
    thieu = [ten for ten, b in (("độ dài giai đoạn quan sát (vai «thoi_gian», số ngày)", qs),
                                ("ngày biến cố (kết cục chính)", bc),
                                ("ngày bắt đầu phơi nhiễm (vai «phoi_nhiem»)", pn)) if not b]
    if thieu:
        return ("SAP §4 khoá phân tích chuỗi ca tự đối chứng nhưng ma trận mục tiêu–biến thiếu biến " + "; ".join(thieu)
                + " — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm dòng rồi chạy python "
                "tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [str(b) for b in (qs, bc, pn) if co and str(b).lower() not in co]
    if vang:
        return f"biến chuỗi ca tự đối chứng của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    bt = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    ts = ((bt.get("co_mau") or {}).get("tham_so") or {}) if isinstance(bt, dict) else {}
    w, a = ts.get("cua_so"), ts.get("cua_so_dau", 0)
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or int(x) != x for x in (w, a)) or w < 1 or a < 0:
        return ("phân tích chuỗi ca tự đối chứng cần cửa sổ nguy cơ định trước ở G1 — khai "
                "gate_params.G1.bien_the_thiet_ke (ma «self_controlled_case_series», co_mau.tham_so.cua_so số ngày "
                "nguyên ≥ 1, tuỳ chọn cua_so_dau nguyên ≥ 0); G6 không chọn cửa sổ sau khi thấy dữ liệu")
    v["time_col"], v["sccs_cs"] = qs, (int(a), int(a) + int(w) - 1)
    v.setdefault("detection_log", []).append(
        f"✅ Chuỗi ca tự đối chứng THEO MA TRẬN: giai đoạn quan sát `{qs}` (ngày), ngày biến cố `{bc}`, ngày bắt đầu "
        f"phơi nhiễm `{pn}` — cửa sổ nguy cơ ngày {int(a)}–{int(a) + int(w) - 1} sau ngày bắt đầu (G1 đã chốt); Poisson "
        "có điều kiện theo người, không hiệp biến cấp người (đặc điểm không đổi tự triệt tiêu — SAP §4)")
    return None


def ap_giai_thua(v: dict, meta: Optional[dict]) -> Optional[str]:
    """17/12/2026 (loại 13/23 — trọn vòng thử nghiệm ngẫu nhiên giai thừa): SAP §4 khoá họ «giai_thua» ⇒ cột THEO MA
    TRẬN mục tiêu–biến: kết cục chính, HAI phơi nhiễm theo thứ tự khai — yếu tố A (phơi nhiễm thứ nhất) và yếu tố B (phơi
    nhiễm thứ hai), cùng hiệp biến định trước (giá trị nền của kết cục — ANCOVA). Yếu tố B KHÔNG phải hiệp biến: là một
    so sánh chính thứ hai trên cùng người tham gia (CONSORT giai thừa 2023 mục 2b). Thiết kế phải được G1 chốt là giai
    thừa (`bien_the_thiet_ke.ma` = «factorial_rct») — G6 không tự đổi một RCT hai nhánh thành giai thừa. Không bản vá
    này khuôn mã chuỗi RCT hồi quy theo MỘT biến nhóm và đưa yếu tố B vào như hiệp biến — G6-AUTO-09 chặn vì họ của
    script không thuộc SAP. Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    o, a = v.get("outcome"), v.get("exposure")
    pn = [str(x) for x in vt.get("phoi_nhiem") or []]
    b = next((x for x in pn if x != str(a)), None)
    thieu = [ten for ten, x in (("kết cục chính", o), ("yếu tố A (phơi nhiễm thứ nhất)", a),
                                ("yếu tố B (phơi nhiễm thứ hai)", b)) if not x]
    if thieu:
        return ("SAP §4 khoá thử nghiệm giai thừa nhưng ma trận mục tiêu–biến thiếu biến " + "; ".join(thieu)
                + " — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu khai HAI dòng vai «phoi_nhiem» "
                "(yếu tố A rồi yếu tố B) rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    hb = [h for h in v.get("covariates") or [] if str(h) not in (str(a), str(b))]
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [str(x) for x in (o, a, b, *hb) if co and str(x).lower() not in co]
    if vang:
        return f"biến thử nghiệm giai thừa của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    bt = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    if not isinstance(bt, dict) or str(bt.get("ma") or "") != "factorial_rct":
        return ("thử nghiệm giai thừa cần thiết kế ĐỊNH TRƯỚC ở G1 — khai gate_params.G1.bien_the_thiet_ke (ma "
                "«factorial_rct», các mục lý do dùng thiết kế giai thừa, yếu tố–mức, so sánh chính, giả định tương tác, "
                "đích ước lượng, ngẫu nhiên hoá); G6 không tự đổi thử nghiệm hai nhánh thành giai thừa")
    v["gt_yeu_to_b"], v["covariates"] = b, hb
    v.setdefault("detection_log", []).append(
        f"✅ Thử nghiệm giai thừa THEO MA TRẬN: kết cục `{o}`, yếu tố A `{a}`, yếu tố B `{b}` (thiết kế giai thừa 2 × 2 "
        f"— G1 đã chốt) — hiệu chỉnh {', '.join(hb) or 'không hiệp biến'} (SAP §4–§5); hai so sánh chính trên cùng "
        "người tham gia, yếu tố B KHÔNG phải hiệp biến")
    return None


def ap_di_truyen(v: dict, meta: Optional[dict]) -> Optional[str]:
    """17/12/2026 (loại 12/23 — trọn vòng nghiên cứu liên quan di truyền): SAP §4 khoá họ «di_truyen» ⇒ cột THEO MA
    TRẬN mục tiêu–biến: nhóm bệnh–chứng (kết cục chính) và KIỂU GEN — số bản sao alen thứ yếu (vai «phoi_nhiem»), cùng
    hiệp biến định trước. Mô hình di truyền của phân tích chính phải do G1 CHỐT TRƯỚC (mục `mo_hinh_di_truyen` của khối
    biến thể nói rõ cộng tính) — G6 không chọn mô hình sau khi thấy bảng kiểu gen, vì chọn mô hình theo dữ liệu làm
    phồng sai lầm loại I (STREGA 2009 mục 12a; Sasieni 1997). Không bản vá này khuôn mã chuỗi bệnh–chứng sinh logistic
    theo biến nhị phân «có/không phơi nhiễm» trên cột kiểu gen ba mức — G6-AUTO-09 chặn vì họ của script không thuộc
    SAP. Trả lý do DỪNG; None khi đi tiếp."""
    o, x = v.get("outcome"), v.get("exposure")
    hb = list(v.get("covariates") or [])
    thieu = [ten for ten, b in (("nhóm bệnh–chứng (kết cục chính)", o),
                                ("kiểu gen — số bản sao alen thứ yếu (vai «phoi_nhiem»)", x)) if not b]
    if thieu:
        return ("SAP §4 khoá nghiên cứu liên quan di truyền nhưng ma trận mục tiêu–biến thiếu biến "
                + "; ".join(thieu) + " — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm dòng "
                "rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [str(b) for b in (o, x, *hb) if co and str(b).lower() not in co]
    if vang:
        return f"biến nghiên cứu liên quan di truyền của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    bt = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    mh = str((bt.get("mo_hinh_di_truyen") or "") if isinstance(bt, dict) else "")
    if "cộng tính" not in mh.lower():
        return ("nghiên cứu liên quan di truyền cần mô hình di truyền ĐỊNH TRƯỚC ở G1 — khai gate_params.G1."
                "bien_the_thiet_ke (ma «genetic_association», mục `mo_hinh_di_truyen` nói rõ mô hình chính là CỘNG "
                "TÍNH theo số bản sao alen thứ yếu, các mô hình trội/lặn/2 bậc tự do là bổ sung); G6 không chọn mô "
                "hình di truyền sau khi thấy bảng kiểu gen")
    v["dt_kieu_gen"] = x
    v.setdefault("detection_log", []).append(
        f"✅ Nghiên cứu liên quan di truyền THEO MA TRẬN: nhóm bệnh–chứng `{o}`, kiểu gen `{x}` (số bản sao alen thứ "
        f"yếu 0/1/2, mô hình CỘNG TÍNH — G1 đã chốt) — hiệu chỉnh {', '.join(hb) or 'không hiệp biến'} (SAP §4–§5); "
        "phân tích theo KIỂU GEN, không theo alen")
    return None


def ap_sinh_thai(v: dict, meta: Optional[dict]) -> Optional[str]:
    """17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái): SAP §4 khoá họ «sinh_thai» ⇒ cột THEO MA TRẬN mục
    tiêu–biến, đơn vị là KHU VỰC: số ca (kết cục chính), số ca kỳ vọng chuẩn hoá gián tiếp (vai «thoi_gian» — vào mô
    hình qua offset log, cùng cách khai với offset của nhị thức âm), phơi nhiễm khu vực (vai «phoi_nhiem») và hiệp biến
    khu vực (vai «hiep_bien»). Δ của tỷ số tỷ suất lấy từ G1 ĐÃ CHỐT (`bien_the_thiet_ke.co_mau.tham_so.delta`) — G6
    không tự chọn thang sau khi thấy dữ liệu. Không bản vá này khuôn mã chuỗi cắt ngang sinh ước lượng một tỷ lệ trên dữ
    liệu khu vực — G6-AUTO-09 chặn vì họ của script không thuộc SAP. Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    o, e, x = v.get("outcome"), vt.get("thoi_gian"), v.get("exposure")
    hb = list(v.get("covariates") or [])
    thieu = [ten for ten, b in (("số ca của khu vực (kết cục chính)", o),
                                ("số ca kỳ vọng chuẩn hoá (vai «thoi_gian» — offset log)", e),
                                ("phơi nhiễm khu vực (vai «phoi_nhiem»)", x)) if not b]
    if thieu:
        return ("SAP §4 khoá nghiên cứu sinh thái nhưng ma trận mục tiêu–biến thiếu biến " + "; ".join(thieu)
                + " — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm dòng rồi chạy python "
                "tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [str(b) for b in (o, e, x, *hb) if co and str(b).lower() not in co]
    if vang:
        return f"biến nghiên cứu sinh thái của ma trận KHÔNG có trong từ điển G5: {', '.join(vang)}"
    bt = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    ts = ((bt.get("co_mau") or {}).get("tham_so") or {}) if isinstance(bt, dict) else {}
    d_ = ts.get("delta")
    if isinstance(d_, bool) or not isinstance(d_, (int, float)) or not d_ > 0:
        return ("nghiên cứu sinh thái cần Δ của tỷ số tỷ suất định trước ở G1 — khai gate_params.G1.bien_the_thiet_ke "
                "(ma «ecological», co_mau.tham_so.delta số > 0, cùng đơn vị với phơi nhiễm khu vực); G6 không chọn "
                "thang sau khi thấy dữ liệu")
    v["st_ky_vong"], v["st_delta"] = e, float(d_)
    v.setdefault("detection_log", []).append(
        f"✅ Nghiên cứu sinh thái THEO MA TRẬN: số ca `{o}`, offset log số ca kỳ vọng `{e}`, phơi nhiễm khu vực `{x}` "
        f"(tỷ số tỷ suất mỗi {float(d_):g} đơn vị — G1 đã chốt) — hiệu chỉnh {', '.join(hb) or 'không hiệp biến'} "
        "(SAP §4–§5); đơn vị phân tích là khu vực")
    return None


def _nhan_hiep_bien(covars, design_code: str, its: bool = False, paired: bool = False, do_lap: bool = False,
                    dong_thuan: bool = False, mot_nhanh: bool = False, mr: bool = False,
                    ban_do: bool = False, n_cua_1: bool = False, gop_mang_luoi: bool = False,
                    thi_diem: bool = False, mo_ta_ca: bool = False, delphi: bool = False, sccs: bool = False) -> str:
    """Nhãn hiệp biến trong script/A7 (16/11/2026): tổng hợp cấp nghiên cứu và định tính KHÔNG có hiệp biến cấp cá
    nhân — ghi «không áp dụng» thay ô «[xem SAP §5]» (G6-AUTO-07 từng đếm là tham số chờ điền).

    04/12/2026 (kịch bản trọn vòng ITS): hồi quy phân đoạn chạy trên chuỗi TỔNG HỢP (một giá trị mỗi thời điểm) với ba
    số hạng SAP §4 khoá — không có hiệp biến cấp cá nhân. Trước bản vá ô «[xem SAP §5]» giữ G6 ở
    DRAFT_NEEDS_HUMAN_PARAMETERS (G6-AUTO-07) dù cả bốn phân tích đã chạy và kiểm chéo R/SPSS khớp."""
    if covars:
        return ", ".join(covars)
    if its:
        return "Không áp dụng — hồi quy phân đoạn trên chuỗi tổng hợp (mô hình SAP §4 không có hiệp biến)"
    if paired:  # 05/12/2026: trước–sau ghép cặp — SAP §4 không hiệu chỉnh (đặc điểm không đổi theo thời gian đã loại)
        return "Không áp dụng — trước–sau ghép cặp (mỗi người là đối chứng của chính mình; SAP §4 không hiệu chỉnh)"
    if do_lap:  # 06/12/2026: đo lặp — SAP §4 khoá nhóm × thời gian, lần đo nền nằm trong mô hình như một lần đo
        return "Không áp dụng — mô hình đo lặp nhóm × thời gian (lần đo nền là một lần đo trong mô hình; SAP §4)"
    if dong_thuan:  # 06/12/2026 (trọn vòng M5): Bland–Altman/ICC trên cặp đo cùng người — không mô hình hiệu chỉnh
        return "Không áp dụng — đồng thuận hai phương pháp đo trên cùng người (Bland–Altman + ICC; SAP §4 không hiệu chỉnh)"
    if mr:  # 10/12/2026 (YC-06): ngẫu nhiên Mendel — đơn vị phân tích là SNP, không có hiệp biến cấp cá nhân
        return ("Không áp dụng — ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt (mỗi dòng một SNP; hiệu chỉnh đã nằm "
                "trong GWAS gốc)")
    if mot_nhanh:  # 08/12/2026 (việc 3): một nhánh — tỷ lệ đáp ứng so với p0 định trước, không có nhóm so sánh
        return "Không áp dụng — thử nghiệm một nhánh (tỷ lệ đáp ứng so với p0 định trước; SAP §4 không hiệu chỉnh)"
    if gop_mang_luoi:  # 11/12/2026 (YC-06): gộp mạng lưới — tổng hợp cấp nghiên cứu, không hiệp biến cá nhân
        return ("Không áp dụng — phân tích gộp mạng lưới tổng hợp cấp nghiên cứu (giả định bắc cầu đánh giá bằng so "
                "sánh biến điều chỉnh hiệu ứng giữa các so sánh, không phải hiệp biến của mô hình)")
    if delphi:  # 16/12/2026 (loại 4/23): đồng thuận Delphi — tổng hợp điểm chấm từng mục, không mô hình
        return ("Không áp dụng — đồng thuận chuyên gia Delphi (tổng hợp mô tả điểm chấm từng mục theo vòng; không mô "
                "hình hiệu chỉnh)")
    if sccs:  # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — so sánh trong người, đặc điểm cố định tự triệt tiêu
        return ("Không áp dụng — chuỗi ca tự đối chứng (mỗi ca là đối chứng của chính mình; đặc điểm không đổi theo thời "
                "gian tự triệt tiêu trong hợp lý có điều kiện — SAP §4)")
    if mo_ta_ca:  # 16/12/2026 (loại 3/23): báo cáo ca — một người bệnh, mô tả diễn tiến, không mô hình
        return "Không áp dụng — báo cáo ca lâm sàng (một người bệnh; mô tả diễn tiến, không mô hình hiệu chỉnh)"
    if n_cua_1:  # 11/12/2026 (YC-06): loạt N-of-1 — so sánh trong người qua các chu kỳ, không mô hình hiệu chỉnh
        return ("Không áp dụng — loạt thử nghiệm N-of-1 (mỗi người là đối chứng của chính mình qua các chu kỳ; không mô "
                "hình hiệu chỉnh)")
    if thi_diem:  # 15/12/2026: thí điểm/khả thi — tỷ lệ chỉ số khả thi + KTC Wilson, không kiểm định, không hiệu chỉnh
        return ("Không áp dụng — thử nghiệm ngẫu nhiên thí điểm/khả thi (ước lượng tỷ lệ chỉ số khả thi kèm KTC Wilson; "
                "không kiểm định hiệu quả, không mô hình hiệu chỉnh — SAP §4/§5)")
    if ban_do:  # 11/12/2026 (YC-06): tổng quan phạm vi — đếm mô tả theo nguồn, không mô hình
        return "Không áp dụng — tổng quan phạm vi lập bản đồ chứng cứ (đếm mô tả theo nguồn; không mô hình hiệu chỉnh)"
    if design_code == "sr_ma":
        return "Không áp dụng — tổng hợp cấp nghiên cứu (yếu tố điều chỉnh là moderator của meta-regression nếu SAP §7 "\
               "khai)"
    if design_code == "qualitative":
        return "Không áp dụng — định tính (không mô hình hồi quy)"
    return "[xem SAP §5]"


def _nhan_hiep_bien_v(covars, design_code: str, v) -> str:
    """`_nhan_hiep_bien` với cờ thiết kế đặc thù lấy từ dict biến `v` (một chỗ cho script R, Python, A7, bản in)."""
    return _nhan_hiep_bien(covars, design_code, bool(v.get("its")), bool(v.get("paired")), bool(v.get("do_lap")),
                           bool(v.get("dong_thuan")), bool(v.get("mot_nhanh")), bool(v.get("mr")),
                           bool(v.get("ban_do")), bool(v.get("n_cua_1")), bool(v.get("gop_mang_luoi")),
                           bool(v.get("thi_diem_ty_le")), bool(v.get("mo_ta_ca")), bool(v.get("delphi")),
                           bool(v.get("sccs")))


#: Kiểu trường REDCap ⇒ biến PHÂN LOẠI trong R (factor theo mức có trong dữ liệu — không cứng nhãn/mã của một đề tài).
_KIEU_PHAN_LOAI_R = frozenset({"radio", "dropdown", "yesno", "truefalse", "checkbox"})


def bien_can_cho_r(v: dict) -> list[str]:
    """Biến script R dùng (phơi nhiễm · kết cục · thời gian · hiệp biến · cụm) — chỉ biến CÓ THẬT (từ điển G5 hoặc biến
    phái sinh có công thức), bỏ tên dự phòng như «follow_time» khi dictionary không có biến thời gian."""
    co = {str(x) for x in (v.get("all_vars") or [])} | set(v.get("bien_phai_sinh") or {})
    ds = [v.get("exposure"), v.get("outcome"), v.get("time_col"), *(v.get("covariates") or []), v.get("cluster_col"),
          v.get("cap_truoc"), *(v.get("bien_bang1") or []),  # 05/12/2026: lần đo trước + biến Bảng 1 (ghép cặp)
          *(v.get("cot_lan_do") or []),  # 06/12/2026: mọi lần đo (đo lặp dạng rộng)
          v.get("su_kien_col"),  # 06/12/2026: chỉ báo biến cố Cox / mã sự kiện cạnh tranh theo ma trận (vai «su_kien»)
          v.get("ctt_s")]  # 17/12/2026 (loại 8/23): cờ tiểu thuần tập theo ma trận (vai «tieu_thuan_tap»)
    return [x for x in dict.fromkeys(str(t) for t in ds if t) if x in co]


def khoi_r_phai_sinh(out: Optional[Path], study: str, ten_can: list[str], bien_d: str = "df_khoa") -> str:
    """Mã R tính biến PHÁI SINH script dùng — sinh bằng bien_phai_sinh.ma_r từ `_bien-phai-sinh.csv` (CÙNG công thức
    run_stats_analysis dùng). Chỉ công thức ĐÃ DUYỆT; chưa duyệt ⇒ dòng stop() nêu tên (không lẳng lặng tính)."""
    if out is None:
        return ""
    try:
        ps = _BPS.doc_dac_ta(out)
        if not ps:
            return ""
        dm = _BPS.doc_danh_muc_tu_dien(out, study)
        kq = _BPS.kiem_dac_ta(ps, dm)
    except (_BPS.LoiCongThuc, _BPS.KhongDoDuoc):
        return ""
    can = [t for t in ten_can if t in kq.thu_tu]
    if not can:
        return ""
    chua = [t for t in can if kq.trang_thai.get(t) != "DA_DUYET"]
    if chua:
        return (f'stop("Biến phái sinh chưa được thống kê viên/PI duyệt: {", ".join(chua)} — duyệt bằng '
                'tools/bien_phai_sinh.py duyet rồi sinh lại script")\n')
    ma, _ds = _BPS.ma_r(kq, can, ngay=set(dm.ngay or ()), bien_d=bien_d)
    return ma


def make_r01_cleaning(v: dict, design_code: str = "cohort", out: Optional[Path] = None, study: str = "") -> str:
    """Sinh 01_cleaning.R CHẠY ĐƯỢC NGAY (22/11/2026): đọc dataset ĐÃ KHOÁ (đường dẫn do chốt khoá của 00_setup.R cấp),
    tính biến phái sinh bằng đúng công thức đã duyệt, chuyển kiểu theo từ điển G5, lưu RDS gắn sha256 bản khoá.

    VÁ 04/10/2026 (G6-02) giữ nguyên: không đọc dữ liệu thô, không làm sạch lại, không lọc dòng, không sửa giá trị.
    Trước 22/11/2026 mọi dòng thi hành để dạng chú thích chờ thống kê viên bật — nay bộ sinh viết dòng thi hành."""
    exposure  = v["exposure"]
    outcome   = v["outcome"]
    time_col  = v["time_col"]
    covars    = v["covariates"]
    can = bien_can_cho_r(v)
    if design_code == "sr_ma":  # bảng trích xuất cấp nghiên cứu: nhãn + biến cố/cỡ mẫu hai nhánh
        can += [c for c in cot_gop(v).values() if c not in can]
    kieu = v.get("kieu_bien") or {}
    phai_sinh = khoi_r_phai_sinh(out, study, can)
    chuyen = []
    for c in can:
        if kieu.get(c, "") in _KIEU_PHAN_LOAI_R and c not in (outcome, exposure, v.get("cap_truoc")):
            chuyen.append(f'df[["{c}"]] <- factor(df[["{c}"]])')
        else:
            chuyen.append(f'df[["{c}"]] <- suppressWarnings(as.numeric(df[["{c}"]]))')
    khoi_chuyen = "\n".join(chuyen) or "# (không có biến phân tích nào trong từ điển G5)"
    code = f"""\
# ============================================================
# 01_cleaning.R — Chuẩn bị dữ liệu phân tích TỪ DATASET ĐÃ KHOÁ (G5)
# Biến phơi nhiễm: {_nhan_phoi_nhiem(v)}
# Biến kết cục  : {outcome}
# Thời gian TD  : {time_col if time_col in can else "— (thiết kế không có biến thời gian)"}
# Covariates    : {_nhan_hiep_bien_v(covars, design_code, v)}
# KHÔNG đọc dữ liệu thô, KHÔNG làm sạch lại (làm sạch đã xong và khoá ở G5) —
# chỉ tính biến phái sinh đã duyệt và chuyển kiểu XÁC ĐỊNH; mọi thay đổi giá trị phải quay lại G5 + khoá lại.
# ============================================================

source(here::here("scripts", "00_setup.R"))   # chốt khoá: LOCKED_DATA + LOCKED_SHA

# ----------------------------------------------------------
# BƯỚC 1: ĐỌC DATASET ĐÃ KHOÁ — mọi cột dạng chữ; kiểu do bước 3 quyết theo từ điển G5 (R không tự đoán)
# ----------------------------------------------------------
df_khoa <- utils::read.csv(LOCKED_DATA, colClasses = "character", na.strings = c("", "NA"),
                           check.names = FALSE, fileEncoding = "UTF-8-BOM")
message("Số hàng dataset khoá: ", nrow(df_khoa))

# ----------------------------------------------------------
# BƯỚC 2: BIẾN PHÁI SINH — cùng công thức đã duyệt ở _bien-phai-sinh.csv (tools/bien_phai_sinh.py)
# ----------------------------------------------------------
{phai_sinh or "# (script không dùng biến phái sinh)"}

# ----------------------------------------------------------
# BƯỚC 3: CHUYỂN KIỂU (xác định — không lọc dòng, không sửa giá trị)
# ----------------------------------------------------------
df <- df_khoa
{khoi_chuyen}

# ----------------------------------------------------------
# BƯỚC 4: TỶ LỆ DỮ LIỆU THIẾU (mô tả — xử lý theo SAP §6, không điền ở đây)
# ----------------------------------------------------------
missing_pct <- data.frame(variable = names(df), pct_missing = vapply(df, function(x) mean(is.na(x)) * 100, 0))
write.csv(missing_pct[order(-missing_pct$pct_missing), ], file.path(OUTPUT, "missing_summary.csv"), row.names = FALSE)

# ----------------------------------------------------------
# BƯỚC 5: LƯU BẢN PHÂN TÍCH (gắn sha256 của dataset khoá để 02/03 đối chiếu)
# ----------------------------------------------------------
attr(df, "sha256_khoa") <- LOCKED_SHA
saveRDS(df, file.path(DATA_PROC, "df_clean.rds"))
message("01_cleaning.R — đã lưu df_clean: ", nrow(df), " hàng x ", ncol(df), " cột | biến: {v.get('cap_truoc') or exposure}/{outcome}")
"""
    if design_code in _WRONG_METHOD_DESIGNS:
        code = _insert_warning_after_shebang(
            code, _cohort_style_wrong_method_warning(design_code, "01_cleaning.R")
        )
    return code


#: Bảng 1 phải phân tầng theo TRỤC LẤY MẪU của thiết kế, không phải luôn theo phơi nhiễm.
#: SỬA 2026-07-29 (soi cổng G6, phát hiện MEDIUM-HIGH): trước đây MỌI thiết kế đều sinh
#: `by = "<phơi nhiễm>"`. Sai rõ nhất ở bệnh-chứng: thiết kế này lấy mẫu THEO KẾT CỤC
#: (chọn ca, rồi chọn chứng), nên Bảng 1 phải trình bày riêng theo CA và CHỨNG — phơi
#: nhiễm là biến đem SO, không phải trục phân tầng. STROBE mục 14(a) có dấu * ghi rõ:
#: "Give information separately for cases and controls in case-control studies". Với
#: nghiên cứu độ chính xác chẩn đoán, trục là KẾT QUẢ TIÊU CHUẨN THAM CHIẾU (có/không
#: có bệnh đích) — STARD mục 20 + 21a + 21b.
#: Lỗi này lọt lưới vì `case_control` KHÔNG nằm trong `_WRONG_METHOD_DESIGNS` (danh sách
#: được chèn cảnh báo) — hợp lý cho phần HỒI QUY (bệnh-chứng dùng logistic như cohort,
#: và make_run_analysis_cli/make_sensitivity_analysis đã có nhánh riêng), nhưng KHÔNG
#: hợp lý cho Bảng 1.
_TABLE1_GROUP_BY_OUTCOME = {"case_control", "diagnostic"}

#: Vì sao khuôn R không add_p() ở Bảng 1. Thử nghiệm ngẫu nhiên: khác biệt nền theo định nghĩa là do ngẫu nhiên nên
#: p-value nền không trả lời câu hỏi nào. Thiết kế quan sát (26/12/2026): bảng mô tả thì không kiểm định, và p-value nền
#: không phải căn cứ chọn biến nhiễu (STROBE, bản giải thích, mục 14a, PMID 17941715) — đúng điều SAP §3 của G1 đã ghi cho
#: cả hai loại thiết kế. Mức mất cân bằng mô tả bằng chênh lệch chuẩn hoá (SMD).
_LY_DO_KHONG_P_BANG_1 = {
    True: ("#   # KHÔNG add_p() cho đặc điểm nền của thử nghiệm ngẫu nhiên:\n"
           "#   #   khác biệt nền là do NGẪU NHIÊN, nên p-value ở đây không trả lời câu hỏi nào.\n"),
    False: ("#   # KHÔNG add_p() cho bảng mô tả (STROBE, bản giải thích, mục 14a, PMID 17941715).\n"
            "#   #   Chỉ thêm add_p khi khung Bảng 1 ở SAP §11 đã khoá có cột p.\n"),
}


def make_r02_tables(v: dict, design_code: str = "cohort") -> str:
    """Sinh 02_tables.R với tên biến thật, phân tầng theo ĐÚNG trục của thiết kế."""
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    vars_list = ", ".join(f'"{c}"' for c in covars) if covars else '"age", "sex", "bmi", "dm", "htn"'

    if design_code in _TABLE1_GROUP_BY_OUTCOME:
        group_var = outcome
        if design_code == "case_control":
            group_note = (f"CA/CHỨNG ({outcome}) — KHÔNG phân tầng theo phơi nhiễm "
                          f"({exposure}): bệnh-chứng lấy mẫu theo kết cục (STROBE mục 14a, dấu *)")
            caption = f"Bảng 1. Đặc điểm nền theo nhóm CA và CHỨNG ({outcome})"
        else:
            group_note = (f"KẾT QUẢ TIÊU CHUẨN THAM CHIẾU ({outcome}) — có/không có bệnh đích "
                          f"(STARD mục 20 + 21a + 21b)")
            caption = f"Bảng 1. Đặc điểm nền theo kết quả tiêu chuẩn tham chiếu ({outcome})"
    elif v.get("paired"):  # 05/12/2026: trước–sau ghép cặp — một nhóm (không có phơi nhiễm để phân tầng)
        group_var = None
        group_note = f"không phân tầng — trước–sau ghép cặp, một nhóm (lần đo trước: {v.get('cap_truoc')})"
        caption = "Bảng 1. Đặc điểm lúc vào của người tham gia (một nhóm — trước–sau ghép cặp)"
        vars_list = ", ".join(f'"{c}"' for c in v.get("bien_bang1") or []) or vars_list
    else:
        group_var = exposure
        group_note = exposure
        caption = f"Bảng 1. Đặc điểm nền theo nhóm {exposure}"
        if v.get("do_lap") and v.get("bien_bang1"):  # 06/12/2026: lần đo nền + biến mô tả theo ma trận
            vars_list = ", ".join(f'"{c}"' for c in v["bien_bang1"])
            caption = f"Bảng 1. Đặc điểm nền (gồm lần đo đầu {v['bien_bang1'][0]}) theo nhóm {exposure}"

    if group_var is None:  # một nhóm: không so sánh nhóm ⇒ không p, không SMD
        pvalue_block = ""
    else:
        pvalue_block = (
            _LY_DO_KHONG_P_BANG_1[design_code == "rct"]
            + "#   #   Dùng add_smd() bên dưới để mô tả mức mất cân bằng (khớp SAP §3).\n"
        )

    chon_bang1 = f'c(vars_table1, "{group_var}")' if group_var else "vars_table1"
    dong_by = f'#   by      = "{group_var}",\n' if group_var else ""
    dong_smd = "#   gtsummary::add_smd() %>%\n" if group_var else ""
    code = f"""\
# ============================================================
# 02_tables.R — Bảng đặc điểm nền (Table 1) và thống kê mô tả
# Biến phân nhóm: {group_note}
# Covariates    : {_nhan_hiep_bien_v(covars, design_code, v)}
# ============================================================

source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# ----------------------------------------------------------
# TABLE 1 — gtsummary với SMD (Standardized Mean Difference)
# ----------------------------------------------------------

# vars_table1 <- c({vars_list})

# tbl1 <- gtsummary::tbl_summary(
#   data    = df %>% dplyr::select(all_of({chon_bang1})),
{dong_by}#   missing = "ifany",
#   statistic = list(
#     all_continuous()  ~ "{{mean}} ± {{sd}}",
#     all_categorical() ~ "{{n}} ({{p}}%)"
#   ),
#   digits  = all_continuous() ~ 1
# ) %>%
{pvalue_block}{dong_smd}#   gtsummary::bold_labels() %>%
#   gtsummary::modify_caption("**{caption}**")

# Xuất Word
# gtsummary::as_flex_table(tbl1) %>%
#   flextable::save_as_docx(path = file.path(OUTPUT, "Table1_baseline.docx"))

message("02_tables.R — Biến nhóm: {group_var or "không phân tầng (một nhóm)"} | [CẦN DỮ LIỆU THẬT]")
"""
    if design_code in _WRONG_METHOD_DESIGNS:
        code = _insert_warning_after_shebang(
            code, _cohort_style_wrong_method_warning(design_code, "02_tables.R")
        )
    return code


def make_r03_cohort(v: dict, n_adjusted: int, alpha: float, power: float,
                    effect_val: float, effect_type: str) -> str:
    """Sinh 03_analysis.R (cohort/Cox) với tên biến thật từ REDCap. `outcome` trong khuôn là CỘT BIẾN CỐ của Surv()
    (06/12/2026: theo ma trận, vai «su_kien», khi kết cục chính là biến thời gian — _cot_bien_co)."""
    exposure  = v["exposure"]
    outcome   = _cot_bien_co(v)
    time_col  = v["time_col"]
    covars    = v["covariates"]

    # Chuỗi covariates cho công thức Cox
    cov_formula = " + ".join(covars)
    cov_mi_list  = ", ".join(f'"{c}"' for c in covars) if covars else '"age", "sex", "bmi", "dm", "htn"'
    # VÁ 04/10/2026 (G6-03): nhóm con CHỈ theo SAP §7 đã khoá (bản cũ: covariate ∩ {sex, dm, htn, age}).
    subgroup_vars = [str(x) for x in (v.get("nhom_con_sap") or [])]

    # Xây subgroup R code trước — tránh f-string lồng nhau
    subgroup_r_lines = []
    for sg in subgroup_vars:
        subgroup_r_lines.append(f"# Subgroup: {sg}")
        subgroup_r_lines.append(f"# cox_sub_{sg} <- survival::coxph(")
        subgroup_r_lines.append(f"#   surv_obj ~ {exposure}:{sg} + {exposure} + {sg}{_cong(cov_formula)},")
        subgroup_r_lines.append("#   data = df")
        subgroup_r_lines.append("# )")
        subgroup_r_lines.append(f"# broom::tidy(cox_sub_{sg}, exponentiate=TRUE, conf.int=TRUE)")
    subgroup_r_block = ("\n".join(subgroup_r_lines) if subgroup_r_lines
                        else "# SAP §7 không định trước nhóm con — không sinh phân tích nhóm con")

    return f"""\
# ============================================================
# 03_analysis.R — Phân tích chính: Cohort (Cox + KM)
# Thiết kế: Cohort tiến cứu | Chuẩn: STROBE 2007
# Mã đề tài : [ĐỀ TÀI_MÃ]
# N dự kiến : {n_adjusted} (alpha={alpha}, power={power}, {effect_type}={effect_val})
#
# Biến phơi nhiễm: {exposure}
# Biến kết cục  : {outcome}  (1=biến cố, 0=censored)
# Thời gian TD  : {time_col} (đơn vị: tháng)
# Covariates    : {cov_formula or "(không hiệu chỉnh)"}
#
# Tên biến sinh TỰ ĐỘNG từ G5 REDCap dictionary.
# Kiểm tra lại trước khi chạy — đặc biệt nếu tên thực tế khác.
# SAP đã khóa (G4) PHẢI được ký trước khi uncomment và xem dữ liệu.
# ============================================================

source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# ----------------------------------------------------------
# KIỂM TRA TIỀN QUYẾT
# ----------------------------------------------------------
# stopifnot(
#   "{outcome}"   %in% names(df),
#   "{exposure}"  %in% names(df),
#   "{time_col}"  %in% names(df)
# )
# message("N = ", nrow(df), " | biến cố = ", sum(df${outcome}, na.rm=TRUE))

# ----------------------------------------------------------
# ĐỐI TƯỢNG SỐNG CÒN
# ----------------------------------------------------------
# surv_obj <- survival::Surv(time = df${time_col}, event = df${outcome})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — đối tượng sống còn

# ----------------------------------------------------------
# KAPLAN-MEIER — theo nhóm {exposure}
# ----------------------------------------------------------
# km_fit <- survival::survfit(surv_obj ~ {exposure}, data = df)
# summary(km_fit, times = c(6, 12, 24, 36))
#
# survminer::ggsurvplot(
#   km_fit, data = df,
#   risk.table  = TRUE,
#   pval        = TRUE,
#   conf.int    = TRUE,
#   xlab        = "Thời gian theo dõi (tháng)",
#   ylab        = "Xác suất không có biến cố",
#   legend.title = "{exposure}",
#   palette     = c("#2E9FDF", "#E7B800")
# )
# ggsave(file.path(OUTPUT, "KM_{exposure}_{outcome}.png"), width=10, height=7, dpi=300)

# ----------------------------------------------------------
# COX REGRESSION — Mô hình thô
# ----------------------------------------------------------
# cox_crude <- survival::coxph(surv_obj ~ {exposure}, data = df)
# broom::tidy(cox_crude, exponentiate=TRUE, conf.int=TRUE) %>%
#   dplyr::filter(term == "{exposure}") %>%
#   dplyr::mutate(across(where(is.numeric), ~round(., 3)))

# ----------------------------------------------------------
# COX REGRESSION — Mô hình hiệu chỉnh (covariates từ SAP §5)
# ----------------------------------------------------------
# cox_adj <- survival::coxph(surv_obj ~ {exposure}{_cong(cov_formula)}, data = df)  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# summary(cox_adj)
#
# Kiểm định Proportional Hazards
# ph_test <- survival::cox.zph(cox_adj)
# print(ph_test)
# if (any(ph_test$table[,"p"] < 0.05)) {{
#   warning("Vi phạm PH assumption — cân nhắc time-varying covariates")
# }}
#
# Kiểm đa cộng tuyến (SAP §5: "VIF < 5 cho mọi biến" — trước đây chỉ có trong
# checklist văn bản, không có dòng code nào thực sự tính; thêm 2026-07-29):
# car::vif(cox_adj)
#
# Trích xuất HR + 95%CI (Bảng 2)
# result_main <- broom::tidy(cox_adj, exponentiate=TRUE, conf.int=TRUE) %>%
#   dplyr::filter(term == "{exposure}") %>%
#   dplyr::mutate(
#     HR_CI  = paste0(round(estimate,2), " (", round(conf.low,2), "–", round(conf.high,2), ")"),
#     p_fmt  = ifelse(p.value < 0.001, "<0.001", round(p.value,3))
#   )
# print(result_main)
# write.csv(result_main, file.path(OUTPUT, "result_main_cox.csv"), row.names=FALSE)

# ----------------------------------------------------------
# PHÂN TÍCH ĐỘ NHẠY: Multiple Imputation (mice m=20)
# ----------------------------------------------------------
# vars_mi <- c("{outcome}", "{time_col}", "{exposure}", {cov_mi_list})
# imp <- mice::mice(
#   df %>% dplyr::select(all_of(vars_mi)),
#   m=20, method="pmm", seed=SEED, printFlag=FALSE
# )
# plot(imp)  # kiểm tra convergence
#
# cox_mi <- with(imp,
#   survival::coxph(
#     Surv({time_col}, {outcome}) ~ {exposure}{_cong(cov_formula)}
#   )
# )
# cox_pooled <- mice::pool(cox_mi)
# summary(cox_pooled, exponentiate=TRUE, conf.int=TRUE)

# ----------------------------------------------------------
# PHÂN TÍCH NHÓM CON (Subgroup — theo SAP §7)
# ----------------------------------------------------------
{subgroup_r_block}

message("03_analysis.R (Cohort/Cox) — Biến: {exposure}/{outcome}/{time_col}")
message("[CẦN DỮ LIỆU THẬT + G4 SAP LOCKED để uncomment và chạy]")
"""


# ─────────────────────────────────────────────
# PYTHON CLI ANALYSIS SCRIPT (run_analysis_cli.py)
# Dùng raw template + .replace() để tránh xung đột với f-string ngoài
# ─────────────────────────────────────────────

_RUN_CLI_TEMPLATE = r'''#!/usr/bin/env python3
"""
run_analysis_cli.py — Phân tích thống kê Python đầy đủ
Đề tài  : __STUDY__
Biến    : exposure=__EXPOSURE__ | outcome=__OUTCOME__ | time=__TIME__
Covariates: __COVARS_DISPLAY__

Cách dùng:
  python run_analysis_cli.py \
      --data path/to/data.csv \
      --exposure __EXPOSURE__ \
      --outcome  __OUTCOME__ \
      --time     __TIME__ \
      --covariates __COVARS_DEFAULT__

Đầu ra:
  G6_results_table1.xlsx  — Table 1 đặc điểm nền
  G6_results_main.xlsx    — Cox thô + hiệu chỉnh
  G6_km_curve.png         — Kaplan-Meier
  G6_results.docx         — Báo cáo Word

Yêu cầu: pandas, scipy, lifelines, matplotlib, openpyxl, python-docx
Cài    : pip install pandas scipy lifelines matplotlib openpyxl python-docx
"""
import argparse, sys, warnings
from pathlib import Path
from datetime import datetime
warnings.filterwarnings("ignore")

_MISSING = []
try:    import pandas as pd
except ImportError: _MISSING.append("pandas")
try:    import numpy as np
except ImportError: _MISSING.append("numpy")
try:    from scipy import stats
except ImportError: _MISSING.append("scipy")
try:
    from lifelines import KaplanMeierFitter, CoxPHFitter
    from lifelines.statistics import logrank_test
except ImportError: _MISSING.append("lifelines")
try:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError: _MISSING.append("matplotlib")

if _MISSING:
    sys.exit("Thiếu: " + ", ".join(_MISSING) + "\nCài: pip install " + " ".join(_MISSING))


def parse_args():
    p = argparse.ArgumentParser(description="Phân tích Cox+KM — __STUDY__")
    p.add_argument("--data",       required=True, help="CSV dữ liệu")
    p.add_argument("--exposure",   default="__EXPOSURE__",    help="Tên cột phơi nhiễm")
    p.add_argument("--outcome",    default="__OUTCOME__",     help="Tên cột kết cục (0/1)")
    p.add_argument("--time",       default="__TIME__",        help="Tên cột thời gian (số)")
    p.add_argument("--covariates", default="__COVARS_DEFAULT__", help="Covariates (dấu phẩy)")
    p.add_argument("--output-dir", default="exports/__STUDY__/06_ket_qua")
    p.add_argument("--i-confirm-sap-locked", action="store_true",
                    help="Ghi đè kiểm tra G4/G5 checkpoint khi không tìm thấy file checkpoint "
                         "nhưng SAP+DB thực tế đã khóa. KHÔNG dùng để né việc chưa khóa thật.")
    p.add_argument("--i-confirm-irb-approved", action="store_true",
                    help="Ghi đè kiểm tra G2 checkpoint khi không tìm thấy file checkpoint "
                         "nhưng IRB thực tế đã phê duyệt. KHÔNG dùng để né việc chưa phê duyệt thật.")
    return p.parse_args()


def _check_sap_db_locked(i_confirm_sap: bool, i_confirm_irb: bool = False) -> None:
    """2026-07-07: script sinh từ template được PHÉP tồn tại trước khi có dữ liệu thật
    (sinh sớm ở G6 FULL AUTO), nhưng phải TỰ CHẶN chạy thật nếu G4 (SAP)/G5 (khóa DB)
    chưa LOCKED — không dựa hoàn toàn vào việc người chạy tự nhớ.

    Vá 2026-07-12 (audit toàn diện cổng G0-G9 — kiểm định đối kháng xác nhận bypass
    THẬT): trước đây --i-confirm-sap-locked/--i-confirm-irb-approved bỏ qua TOÀN BỘ
    kiểm tra kể cả ledger — một cờ tự khai trần, không xác minh gì, đủ để chạy phân
    tích trên dữ liệu bịa. Nay cờ CHỈ còn tác dụng thay thế checkpoint-file (đúng ý
    nghĩa gốc "checkpoint mất nhưng SAP/IRB thật đã xong") — ledger_approved() (xác
    minh chữ ký thật, xem gate_contract.py) LUÔN LUÔN bắt buộc, không cờ nào bỏ qua
    được. Đồng thời gọi qua gate_contract.ledger_approved() dùng chung thay vì hàm
    _ledger_approved() cục bộ (trước đây có 5 bản sao gần-giống-nhau rải khắp hệ
    thống — sửa 1 nơi từng quên 3 nơi khác, đúng lỗi đã xảy ra thật ở chỗ khác)."""
    import hashlib as _hashlib
    import json as _json
    import re as _re
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC

    def _is_locked(status):
        s = str(status or "").strip().upper()
        if _re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED', s):
            return False
        return bool(_re.match(r'^LOCKED\b', s))

    def _load_cp(gate):
        p = Path("exports") / "__STUDY__" / f"{gate}_checkpoint.json"
        if p.exists():
            try:
                return _json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                return {}
        return {}

    g2 = _load_cp("G2")
    g5 = _load_cp("G5")
    g2_checkpoint_locked = _is_locked(g2.get("g2_status", g2.get("G2_STATUS")))
    # VÁ 14/11/2026 (N1): G4 theo TRẠNG THÁI SỐNG — G4 chấm trực tiếp PASS_G4_SAP_LOCKED (cùng hàm G5-AUTO-05 và cổng
    # G6 dùng), KHÔNG đọc g4_status (approve_gate không bao giờ ghi trường đó). Không đo được ⇒ chưa khoá.
    try:
        g4_song = _GC.g4_quality_contract_satisfied("__STUDY__") is True
    except Exception:
        g4_song = False
    g5_checkpoint_locked = _is_locked(g5.get("g5_status", g5.get("G5_STATUS")))
    g2_ledger_ok = _GC.ledger_approved(
        "G2", "__STUDY__", Path("exports") / "__STUDY__" / "G2_A3_ETHICS_PACKAGE___STUDY__.md")
    g4_ledger_ok = _GC.ledger_approved(
        "G4", "__STUDY__", Path("exports") / "__STUDY__" / "G4_A5_SAP_FINAL___STUDY__.md")
    g5_ledger_ok = _GC.ledger_approved(
        "G5", "__STUDY__", Path("exports") / "__STUDY__" / "G5_checkpoint.json")
    # Cờ --i-confirm-* CHỈ thay thế checkpoint-file, KHÔNG BAO GIỜ thay thế ledger_ok.
    g2_quality_ok = _GC.g2_quality_contract_satisfied(
        g2,
        _GC.load_study_meta(Path("exports") / "__STUDY__"),
        study="__STUDY__",
        out_dir=Path("exports") / "__STUDY__",
    )
    g2_locked = (
        (g2_checkpoint_locked or i_confirm_irb)
        and g2_ledger_ok
        and g2_quality_ok
    )
    # Cờ --i-confirm-sap-locked chỉ thay phần chấm sống G4 — chữ ký sổ cái khớp băm SAP hiện tại LUÔN bắt buộc.
    g4_locked = (g4_song or i_confirm_sap) and g4_ledger_ok
    g5_quality_ok = _GC.g5_quality_contract_satisfied("__STUDY__")
    g5_locked = (
        (g5_checkpoint_locked or i_confirm_sap)
        and g5_ledger_ok
        and g5_quality_ok
    )
    if not g2_locked:
        print("✗ DỪNG: G2 (phê duyệt IRB) chưa xác nhận LOCKED bằng phê duyệt thật cho đề tài __STUDY__.")
        print(f"   G2 checkpoint: {'✅ LOCKED' if g2_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g2_ledger_ok else '⚠️ thiếu/không khớp'}")
        print("   Không chạy phân tích xác nhận trên dữ liệu thu thập khi chưa có phê duyệt đạo đức thật.")
        print("   Cần bác sĩ TỰ TAY ghi phê duyệt thật bằng tools/approve_gate.py (không nhờ agent chạy hộ).")
        print("   --i-confirm-irb-approved chỉ thay được checkpoint-file bị mất — KHÔNG thay được ledger.")
        sys.exit(1)
    if not (g4_locked and g5_locked):
        print("✗ DỪNG: G4 (SAP) hoặc G5 (khóa DB) chưa xác nhận LOCKED bằng phê duyệt thật cho đề tài __STUDY__.")
        print(f"   G4 trạng thái sống: {'✅ ĐÃ KHOÁ' if g4_song else '⚠️ CHƯA khoá/không đo được'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g4_ledger_ok else '⚠️ thiếu/không khớp'}")
        print(f"   G5 checkpoint: {'✅ LOCKED' if g5_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g5_ledger_ok else '⚠️ thiếu/không khớp'}")
        print("   Không chạy phân tích xác nhận trên dữ liệu chưa khóa (chống p-hacking/HARKing).")
        print("   Cần bác sĩ TỰ TAY ghi phê duyệt thật bằng tools/approve_gate.py (không nhờ agent chạy hộ).")
        print("   --i-confirm-sap-locked chỉ thay phần chấm sống G4/checkpoint G5 — KHÔNG thay được ledger.")
        sys.exit(1)
    if i_confirm_sap and not g4_song:
        print("⚠️  GHI ĐÈ CÓ CHỦ Ý (--i-confirm-sap-locked): G4 KHÔNG được xác nhận khoá theo trạng thái sống; "
              "chạy tiếp nhờ chữ ký sổ cái G4 khớp băm SAP hiện tại — người truyền cờ chịu trách nhiệm.")




def _require_locked_dataset(data_arg: str) -> None:
    """VÁ 2026-07-30 (audit G0-G10, G6-02 — CRITICAL): _check_sap_db_locked() ở trên
    chỉ xác nhận G2/G4/G5 đã LOCKED ở CẤP ĐỀ TÀI — không hề nhìn vào NỘI DUNG file
    truyền qua --data. Sau khi khóa dữ liệu LẦN ĐẦU, ai đó có thể chạy lại script này
    trên CSV bất kỳ (cắt gọt/sửa/thử nhiều tổ hợp) và vẫn 'qua cổng' — đúng
    p-hacking/data dredging mà bất biến 'khóa SAP trước khi xem dữ liệu' được thiết
    kế để ngăn. run_stats_analysis.py (công cụ song song) đã giải đúng vấn đề này
    bằng gate_contract.locked_analysis_dataset_blockers() (đối chiếu sha256 với
    DATA_LOCK_manifest.json) — dùng lại CHÍNH hàm đó ở đây, không viết lại logic."""
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC
    _blockers, _manifest = _GC.locked_analysis_dataset_blockers("__STUDY__", data_arg)
    if _blockers:
        print("✗ DỪNG: DATA LOCK — --data phải là dataset phân tích ĐÃ KHÓA (không phải "
              "CSV bất kỳ) — chống p-hacking/data dredging sau khi đề tài đã khóa dữ liệu.")
        print(f"   File --data: {data_arg}")
        _locked_rel = _manifest.get("locked_dataset_path") if _manifest else None
        if _locked_rel:
            print(f"   Dataset khóa kỳ vọng: exports/__STUDY__/{_locked_rel}")
        print("   Lý do:")
        for _b in _blockers:
            print(f"   - {_b}")
        print("   Khóa dữ liệu bằng: python tools/lock_analysis_dataset.py --study __STUDY__ "
              "--clean-data <df_clean.csv> --query-log <query_log.csv> --lock-date <YYYY-MM-DD> "
              "--reviewer-role DATA_GOVERNANCE_QA_REVIEWER --reviewer-ref <mã người khoá, không PII> "
              "--sap-version <x.y> --confirm-deidentified --confirm-clean-copy --confirm-no-open-query "
              "--confirm-sap-locked --confirm-dictionary-crf-aligned --confirm-access-control-reviewed "
              "--confirm-backup-restore-tested --confirm-retention-plan --confirm-protocol-deviations-reconciled "
              "--confirm-audit-trail-reviewed (rồi người có thẩm quyền ký G5 bằng approve_gate.py)")
        _sys.exit(1)
    print("✓ DATA LOCK: --data khớp dataset đã khóa (checksum xác nhận).")


def fmt_pval(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def _safe_cell(value):
    """Chống formula injection khi ghi Excel (round 20 security review, 2026-07-12):
    tên biến trong bộ dữ liệu (data dictionary) có thể vô tình/cố ý bắt đầu bằng
    =/+/-/@ khiến Excel/Sheets THỰC THI như công thức khi mở file. Khớp _safe_cell()
    đã dùng ở app/reports/exporters.py."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def p_bang_phan_loai(bang):
    """(p, tên phép kiểm) của bảng chéo hai biến phân loại. Quy tắc khai trước, không nhìn kết quả: bảng 2×2 có ô mà tần
    số KỲ VỌNG dưới 5 thì dùng phép chính xác Fisher; còn lại dùng χ² (bảng 2×2 có hiệu chỉnh liên tục Yates). Cùng quy
    tắc với run_stats_analysis."""
    _, p, _, ky_vong = stats.chi2_contingency(bang)
    if bang.shape == (2, 2) and (ky_vong < 5).any():
        return stats.fisher_exact(bang)[1], "Fisher"
    return p, "χ² Yates" if bang.shape == (2, 2) else "χ²"


def sap_dinh_kiem_nen():
    """Kế hoạch phân tích đã khoá có định kiểm định đặc điểm nền không (khung Bảng 1 ở mục 11 có cột p). Không định thì
    Bảng 1 chỉ mô tả, cùng luật với run_stats_analysis."""
    import sys as _sys
    _goc = str(Path(__file__).resolve().parents[3] / "tools")
    if _goc not in _sys.path:
        _sys.path.insert(0, _goc)
    import run_stats_analysis as _RSA
    return _RSA.sap_dinh_kiem_nen("__STUDY__")


KHONG_KIEM = "không kiểm định (SAP không định)"


def make_table1(df, exposure, covariates):
    print("\n📊 Tạo Table 1...")
    kiem_nen = sap_dinh_kiem_nen()
    grp0 = df[df[exposure] == 0]
    grp1 = df[df[exposure] == 1]
    n0, n1 = len(grp0), len(grp1)
    rows = [{"Biến": f"N (n0={n0}, n1={n1})",
              f"Nhóm 0 (n={n0})": str(n0),
              f"Nhóm 1 (n={n1})": str(n1),
              "p-value": ""}]
    for col in covariates:
        if col not in df.columns:
            continue
        d = df[col].dropna()
        if d.empty:
            continue
        g0c, g1c = grp0[col].dropna(), grp1[col].dropna()
        uq = set(d.unique())
        if uq.issubset({0, 1, 2, 3, 4, 5}):
            n0c = g0c.notna().sum()
            n1c = g1c.notna().sum()
            s0 = f"{int(g0c.sum())} ({100*g0c.sum()/n0c if n0c else 0:.1f}%)"
            s1 = f"{int(g1c.sum())} ({100*g1c.sum()/n1c if n1c else 0:.1f}%)"
            try:
                p, ten = p_bang_phan_loai(pd.crosstab(df[col], df[exposure])) if kiem_nen else (None, "")
                pstr = f"{fmt_pval(p)} ({ten})" if kiem_nen else KHONG_KIEM
            except Exception:
                pstr = "n/a"
        else:
            s0 = f"{g0c.mean():.1f} ± {g0c.std():.1f}"
            s1 = f"{g1c.mean():.1f} ± {g1c.std():.1f}"
            try:
                pstr = f"{fmt_pval(stats.ttest_ind(g0c, g1c, equal_var=False)[1])} (t Welch)" if kiem_nen else KHONG_KIEM
            except Exception:
                pstr = "n/a"
        rows.append({"Biến": _safe_cell(col),
                     f"Nhóm 0 (n={n0})": s0,
                     f"Nhóm 1 (n={n1})": s1,
                     "p-value": pstr})
    tbl = pd.DataFrame(rows)
    print(tbl.to_string(index=False))
    return tbl


def _chuan_he():
    """Nạp cửa ra chuẩn trình bày của hệ (06/12/2026): `chuan_trinh_bay` (Word) + `bieu_do_chung` (hình). Script
    nằm ở exports/<đề tài>/<thư mục>/ nên repo ở parents[3] — đúng đường mà _require_locked_dataset đã dùng."""
    import sys as _sys
    _goc = str(Path(__file__).resolve().parents[3] / "tools")
    if _goc not in _sys.path:
        _sys.path.insert(0, _goc)
    import bieu_do_chung as _BDC
    import chuan_trinh_bay as _CTB
    return _CTB, _BDC


def plot_km(df, time_col, outcome, exposure, out_path):
    print("\n📈 Vẽ Kaplan-Meier...")
    _CTB, _BDC = _chuan_he()
    _BDC.plt_chuan()
    fig, ax = plt.subplots(figsize=(7, 4.6))
    for grp_val, color in zip([0, 1], ["#2E9FDF", "#E7B800"]):
        sub = df[df[exposure] == grp_val]
        if sub.empty:
            continue
        kmf = KaplanMeierFitter()
        kmf.fit(sub[time_col], event_observed=sub[outcome],
                label=f"{exposure}={grp_val} (n={len(sub)})")
        kmf.plot_survival_function(ax=ax, color=color, ci_show=True)
    g0 = df[df[exposure] == 0]
    g1 = df[df[exposure] == 1]
    if not g0.empty and not g1.empty:
        res = logrank_test(
            g0[time_col], g1[time_col],
            event_observed_A=g0[outcome],
            event_observed_B=g1[outcome]
        )
        import bieu_do_hinh_hoc as _BHH
        _BHH.o_chu(ax, f"Log-rank: {_BDC.p_chu(float(res.p_value))}", "lower right")
    # Không đặt tiêu đề trong hình: chú thích hình nằm ở văn bản (chuẩn trình bày hình của hệ).
    ax.set_xlabel("Thời gian theo dõi (tháng)")
    ax.set_ylabel("Xác suất không có biến cố")
    ax.legend()
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
    _BDC.dinh_dang_truc(ax, "vi")
    _BDC.luu(fig, Path(out_path), dinh_dang=(Path(out_path).suffix.lstrip(".") or "png",))
    print(f"   → KM curve: {out_path}")


def run_cox(df, time_col, outcome, exposure, covariates):
    print("\n🔬 Chạy Cox regression...")
    avail = [c for c in covariates if c in df.columns]
    essential = [time_col, outcome, exposure] + avail
    df_cox = df[essential].dropna()
    n_cox = len(df_cox)
    n_ev  = int(df_cox[outcome].sum())
    print(f"   N={n_cox} | Biến cố={n_ev}")
    results = []

    # Mô hình thô
    try:
        cph = CoxPHFitter()
        cph.fit(df_cox[[time_col, outcome, exposure]],
                duration_col=time_col, event_col=outcome)
        # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện MEDIUM):
        # trước bản vá này, KHÔNG có lệnh nào trong toàn file kiểm định giả định
        # proportional hazards (tương đương cox.zph() của R) cho mô hình Cox THẬT
        # chạy trên dữ liệu thật bằng lifelines/Python — checklist A17b (PHẦN 5)
        # yêu cầu "Kiểm định PH assumption: cox.zph() p > 0.05" nhưng cox.zph()
        # không tồn tại trong lifelines, nên bác sĩ chỉ theo đường Python (không
        # dùng R) sẽ KHÔNG BAO GIỜ kiểm được giả định này. check_assumptions() là
        # tương đương gần nhất trong lifelines (kiểm định Schoenfeld residuals +
        # in cảnh báo/gợi ý). Bọc try/except riêng — đây là bước CHẨN ĐOÁN, lỗi ở
        # đây (dữ liệu ít biến cố, ties...) không nên làm crash toàn bộ phân tích
        # Cox chính.
        try:
            cph.check_assumptions(df_cox[[time_col, outcome, exposure]],
                                   p_value_threshold=0.05, show_plots=False)
        except Exception as _e_ph:
            print(f"   [CẢNH BÁO] Không kiểm được giả định PH (mô hình thô): {_e_ph}")
        s = cph.summary
        hr  = s.loc[exposure, "exp(coef)"]
        clo = s.loc[exposure, "exp(coef) lower 95%"]
        chi = s.loc[exposure, "exp(coef) upper 95%"]
        pv  = s.loc[exposure, "p"]
        results.append({
            "Phân tích":  "Thô (univariable)",
            "HR":          round(hr,  3),
            "95%CI Lower": round(clo, 3),
            "95%CI Upper": round(chi, 3),
            "HR (95%CI)":  f"{hr:.2f} ({clo:.2f}–{chi:.2f})",
            "p-value":     fmt_pval(pv),
            "N":           n_cox,
            "Events":      n_ev,
        })
        print(f"   Thô : HR={hr:.2f} ({clo:.2f}–{chi:.2f}), p={fmt_pval(pv)}")
    except Exception as e:
        print(f"   ⚠️ Cox thô lỗi: {e}")

    # Mô hình hiệu chỉnh
    if avail:
        try:
            cph2 = CoxPHFitter()
            cph2.fit(df_cox[[time_col, outcome, exposure] + avail],
                     duration_col=time_col, event_col=outcome)
            try:
                cph2.check_assumptions(df_cox[[time_col, outcome, exposure] + avail],
                                        p_value_threshold=0.05, show_plots=False)
            except Exception as _e_ph2:
                print(f"   [CẢNH BÁO] Không kiểm được giả định PH (mô hình hiệu chỉnh): {_e_ph2}")
            s2 = cph2.summary
            hr  = s2.loc[exposure, "exp(coef)"]
            clo = s2.loc[exposure, "exp(coef) lower 95%"]
            chi = s2.loc[exposure, "exp(coef) upper 95%"]
            pv  = s2.loc[exposure, "p"]
            lbl = ", ".join(avail[:4]) + ("..." if len(avail) > 4 else "")
            results.append({
                "Phân tích":  f"Hiệu chỉnh ({lbl})",
                "HR":          round(hr,  3),
                "95%CI Lower": round(clo, 3),
                "95%CI Upper": round(chi, 3),
                "HR (95%CI)":  f"{hr:.2f} ({clo:.2f}–{chi:.2f})",
                "p-value":     fmt_pval(pv),
                "N":           n_cox,
                "Events":      n_ev,
            })
            print(f"   Adj : HR={hr:.2f} ({clo:.2f}–{chi:.2f}), p={fmt_pval(pv)}")
            print("\n   Toàn bộ mô hình:")
            print(cph2.summary[["exp(coef)", "exp(coef) lower 95%",
                                 "exp(coef) upper 95%", "p"]].round(3))
        except Exception as e:
            print(f"   ⚠️ Cox adj lỗi: {e}")
    else:
        print("   ℹ️ Không có covariate hợp lệ → chỉ chạy mô hình thô")

    return pd.DataFrame(results)


def export_docx(tbl1, cox_res, km_path, out_path, study_name, exposure, outcome, time_col):
    try:
        from docx import Document
        from docx.shared import Inches
    except ImportError:
        print("   ℹ️ python-docx chưa cài — bỏ qua DOCX")
        return
    doc = Document()
    doc.add_heading(f"Kết quả phân tích — {study_name}", 0)
    doc.add_paragraph(f"Ngày: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    doc.add_paragraph(f"Biến: {exposure}/{outcome}/{time_col}")
    doc.add_paragraph("⚠️ Cần bác sĩ kiểm chứng.")
    doc.add_heading("Bảng 1. Đặc điểm nền", 1)
    t = doc.add_table(rows=1, cols=len(tbl1.columns))
    t.style = "Light Shading Accent 1"
    for i, col in enumerate(tbl1.columns):
        t.rows[0].cells[i].text = col
    for _, row in tbl1.iterrows():
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    doc.add_heading("Bảng 2. Cox regression", 1)
    if not cox_res.empty:
        t2 = doc.add_table(rows=1, cols=len(cox_res.columns))
        t2.style = "Light Shading Accent 1"
        for i, col in enumerate(cox_res.columns):
            t2.rows[0].cells[i].text = col
        for _, row in cox_res.iterrows():
            cells = t2.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = str(val)
    if km_path and Path(km_path).exists():
        doc.add_heading("Hình 1. Đường cong Kaplan–Meier", 1)
        doc.add_picture(str(km_path), width=Inches(5.5))
    doc.add_paragraph(
        "\nCần bác sĩ kiểm chứng. Kết quả chỉ có giá trị khi dữ liệu thật đã qua QC."
    )
    _CTB, _BDC = _chuan_he()
    _CTB.ap_dinh_dang_tai_lieu(doc)  # cửa ra Word chung: phông chuẩn + chuẩn chữ tiếng Việt K11
    doc.save(out_path)
    print(f"   → DOCX: {out_path}")


def ghi_moi_truong(out_dir):
    """Ghi phiên bản Python + gói vào G6_moi_truong.json để tái lập kết quả (04/10/2026, G6-11)."""
    import json as _json
    import platform as _platform
    goi = {}
    for ten in ("pandas", "numpy", "scipy", "statsmodels", "lifelines", "matplotlib"):
        try:
            goi[ten] = __import__(ten).__version__
        except Exception:  # noqa: BLE001 — gói vắng không chặn phân tích
            goi[ten] = None
    (Path(out_dir) / "G6_moi_truong.json").write_text(
        _json.dumps({"python": sys.version, "nen_tang": _platform.platform(), "goi": goi},
                    ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def main():
    args = parse_args()
    _check_sap_db_locked(args.i_confirm_sap_locked, args.i_confirm_irb_approved)
    _require_locked_dataset(args.data)
    data_path  = Path(args.data)
    out_dir    = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ghi_moi_truong(out_dir)
    exposure   = args.exposure
    outcome    = args.outcome
    time_col   = args.time
    covariates = [c.strip() for c in args.covariates.split(",") if c.strip()]

    print(f"\n🔬 run_analysis_cli.py — {data_path.name}")
    print(f"   Phơi nhiễm : {exposure}")
    print(f"   Kết cục    : {outcome}")
    print(f"   Thời gian  : {time_col}")
    print(f"   Covariates : {', '.join(covariates)}")

    try:
        df = pd.read_csv(data_path, low_memory=False)
    except Exception as e:
        sys.exit(f"❌ Không đọc được {data_path}: {e}")
    print(f"   Đọc OK: {df.shape[0]} hàng × {df.shape[1]} cột")

    miss = [c for c in [exposure, outcome, time_col] if c not in df.columns]
    if miss:
        print(f"❌ Cột không tồn tại: {', '.join(miss)}")
        print(f"   Cột có sẵn: {', '.join(df.columns.tolist())}")
        sys.exit(1)

    tbl1 = make_table1(df, exposure, covariates)
    tbl1_path = out_dir / "G6_results_table1.xlsx"
    tbl1.to_excel(tbl1_path, index=False)
    print(f"   → Table 1: {tbl1_path}")

    km_path = out_dir / "G6_km_curve.png"
    try:
        plot_km(df, time_col, outcome, exposure, km_path)
    except Exception as e:
        print(f"   ⚠️ KM lỗi: {e}")
        km_path = None

    cox_res = run_cox(df, time_col, outcome, exposure, covariates)
    cox_path = out_dir / "G6_results_main.xlsx"
    cox_res.to_excel(cox_path, index=False)
    print(f"   → Cox: {cox_path}")

    docx_path = out_dir / "G6_results.docx"
    export_docx(tbl1, cox_res, km_path, docx_path,
                "__STUDY__", exposure, outcome, time_col)

    print("\n✅ Hoàn tất")
    print(f"   Table 1 : {tbl1_path}")
    print(f"   Cox     : {cox_path}")
    print(f"   KM      : {km_path}")
    print(f"   DOCX    : {docx_path}")
    print("\n⚠️  Cần bác sĩ kiểm chứng trước khi báo cáo.")


if __name__ == "__main__":
    main()
'''


# SỬA: run_analysis_cli.py trước đây dùng CHUNG 1 template Cox/HR bất kể
# design_code — case-control (không có trục thời gian-đến-biến-cố hợp lệ)
# nhận nhầm cùng phân tích sống còn với cohort. Viết template RIÊNG dùng
# logistic regression (statsmodels.Logit) → Odds Ratio, nhất quán với
# 03_analysis.R đã sửa. Không có KM/log-rank (không áp dụng cho case-control).
_CASE_CONTROL_CLI_TEMPLATE = r'''#!/usr/bin/env python3
"""
run_analysis_cli.py — Phân tích thống kê Python đầy đủ (Case-control)
Đề tài  : __STUDY__
Biến    : phơi nhiễm=__EXPOSURE__ | ca/chứng (outcome)=__OUTCOME__
Covariates: __COVARS_DISPLAY__

Case-control KHÔNG có trục thời gian-đến-biến-cố hợp lệ (hồi cứu, chọn mẫu
theo tình trạng bệnh) — dùng logistic regression → Odds Ratio (OR), KHÔNG
dùng Cox/HR.

Cách dùng:
  python run_analysis_cli.py \
      --data path/to/data.csv \
      --exposure __EXPOSURE__ \
      --outcome  __OUTCOME__ \
      --covariates __COVARS_DEFAULT__

Đầu ra:
  G6_results_table1.xlsx  — Bảng 1 đặc điểm nền (ca so với chứng)
  G6_results_main.xlsx    — Logistic thô + hiệu chỉnh (OR, 95%CI)
  G6_results.docx         — Báo cáo Word

Yêu cầu: pandas, scipy, statsmodels, numpy, openpyxl, python-docx
Cài    : pip install pandas scipy statsmodels numpy openpyxl python-docx
"""
import argparse, sys, warnings
from pathlib import Path
from datetime import datetime
warnings.filterwarnings("ignore")

_MISSING = []
try:    import pandas as pd
except ImportError: _MISSING.append("pandas")
try:    import numpy as np
except ImportError: _MISSING.append("numpy")
try:    from scipy import stats
except ImportError: _MISSING.append("scipy")
try:    import statsmodels.api as sm
except ImportError: _MISSING.append("statsmodels")

if _MISSING:
    sys.exit("Thiếu: " + ", ".join(_MISSING) + "\nCài: pip install " + " ".join(_MISSING))


def parse_args():
    p = argparse.ArgumentParser(description="Phân tích Logistic (OR) — case-control __STUDY__")
    p.add_argument("--data",       required=True, help="CSV dữ liệu")
    p.add_argument("--exposure",   default="__EXPOSURE__",    help="Tên cột phơi nhiễm (0/1)")
    p.add_argument("--outcome",    default="__OUTCOME__",     help="Tên cột ca/chứng (1=ca, 0=chứng)")
    p.add_argument("--covariates", default="__COVARS_DEFAULT__", help="Covariates (dấu phẩy)")
    p.add_argument("--matched",    action="store_true",
                   help="Nếu case-control CÓ bắt cặp (matched) — cảnh báo dùng conditional logistic thay vì thường")
    p.add_argument("--output-dir", default="exports/__STUDY__/06_ket_qua")
    p.add_argument("--i-confirm-sap-locked", action="store_true",
                    help="Ghi đè kiểm tra G4/G5 checkpoint khi không tìm thấy file checkpoint "
                         "nhưng SAP+DB thực tế đã khóa. KHÔNG dùng để né việc chưa khóa thật.")
    p.add_argument("--i-confirm-irb-approved", action="store_true",
                    help="Ghi đè kiểm tra G2 checkpoint khi không tìm thấy file checkpoint "
                         "nhưng IRB thực tế đã phê duyệt. KHÔNG dùng để né việc chưa phê duyệt thật.")
    return p.parse_args()


def _check_sap_db_locked(i_confirm_sap: bool, i_confirm_irb: bool = False) -> None:
    """2026-07-07: tự chặn chạy thật nếu G4 (SAP)/G5 (khóa DB) chưa LOCKED.
    Vá 2026-07-08 (BL-06): thêm sổ phê duyệt mật mã thật (exports/<study>/
    approval_ledger.json, ghi qua tools/approve_gate.py — KHÔNG do agent tự tạo
    được, xem runtime/approval_ledger.py::add_approval chặn created_by_agent) —
    evidence_hash khớp NỘI DUNG HIỆN TẠI của artifact đại diện chứng minh chưa bị
    sửa sau khi duyệt.

    Vá 2026-07-12 (audit toàn diện cổng G0-G9 — kiểm định đối kháng xác nhận bypass
    THẬT): trước đây --i-confirm-sap-locked/--i-confirm-irb-approved bỏ qua TOÀN BỘ
    kiểm tra kể cả ledger — một cờ tự khai trần, không xác minh gì, đủ để chạy phân
    tích trên dữ liệu bịa. Nay cờ CHỈ còn tác dụng thay thế checkpoint-file (đúng ý
    nghĩa gốc "checkpoint mất nhưng SAP/IRB thật đã xong") — ledger_approved() (xác
    minh chữ ký thật, xem gate_contract.py) LUÔN LUÔN bắt buộc, không cờ nào bỏ qua
    được. Đồng thời gọi qua gate_contract.ledger_approved() dùng chung thay vì hàm
    _ledger_approved() cục bộ (trước đây có 5 bản sao gần-giống-nhau rải khắp hệ
    thống — sửa 1 nơi từng quên 3 nơi khác, đúng lỗi đã xảy ra thật ở chỗ khác)."""
    import hashlib as _hashlib
    import json as _json
    import re as _re
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC

    def _is_locked(status):
        s = str(status or "").strip().upper()
        if _re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED', s):
            return False
        return bool(_re.match(r'^LOCKED\b', s))

    def _load_cp(gate):
        p = Path("exports") / "__STUDY__" / f"{gate}_checkpoint.json"
        if p.exists():
            try:
                return _json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                return {}
        return {}

    g2 = _load_cp("G2")
    g5 = _load_cp("G5")
    g2_checkpoint_locked = _is_locked(g2.get("g2_status", g2.get("G2_STATUS")))
    # VÁ 14/11/2026 (N1): G4 theo TRẠNG THÁI SỐNG — G4 chấm trực tiếp PASS_G4_SAP_LOCKED (cùng hàm G5-AUTO-05 và cổng
    # G6 dùng), KHÔNG đọc g4_status (approve_gate không bao giờ ghi trường đó). Không đo được ⇒ chưa khoá.
    try:
        g4_song = _GC.g4_quality_contract_satisfied("__STUDY__") is True
    except Exception:
        g4_song = False
    g5_checkpoint_locked = _is_locked(g5.get("g5_status", g5.get("G5_STATUS")))
    g2_ledger_ok = _GC.ledger_approved(
        "G2", "__STUDY__", Path("exports") / "__STUDY__" / "G2_A3_ETHICS_PACKAGE___STUDY__.md")
    g4_ledger_ok = _GC.ledger_approved(
        "G4", "__STUDY__", Path("exports") / "__STUDY__" / "G4_A5_SAP_FINAL___STUDY__.md")
    g5_ledger_ok = _GC.ledger_approved(
        "G5", "__STUDY__", Path("exports") / "__STUDY__" / "G5_checkpoint.json")
    # Cờ --i-confirm-* CHỈ thay thế checkpoint-file, KHÔNG BAO GIỜ thay thế ledger_ok.
    g2_quality_ok = _GC.g2_quality_contract_satisfied(
        g2,
        _GC.load_study_meta(Path("exports") / "__STUDY__"),
        study="__STUDY__",
        out_dir=Path("exports") / "__STUDY__",
    )
    g2_locked = (
        (g2_checkpoint_locked or i_confirm_irb)
        and g2_ledger_ok
        and g2_quality_ok
    )
    # Cờ --i-confirm-sap-locked chỉ thay phần chấm sống G4 — chữ ký sổ cái khớp băm SAP hiện tại LUÔN bắt buộc.
    g4_locked = (g4_song or i_confirm_sap) and g4_ledger_ok
    g5_quality_ok = _GC.g5_quality_contract_satisfied("__STUDY__")
    g5_locked = (
        (g5_checkpoint_locked or i_confirm_sap)
        and g5_ledger_ok
        and g5_quality_ok
    )
    if not g2_locked:
        print("✗ DỪNG: G2 (phê duyệt IRB) chưa xác nhận LOCKED bằng phê duyệt thật cho đề tài __STUDY__.")
        print(f"   G2 checkpoint: {'✅ LOCKED' if g2_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g2_ledger_ok else '⚠️ thiếu/không khớp'}")
        print("   Không chạy phân tích xác nhận trên dữ liệu thu thập khi chưa có phê duyệt đạo đức thật.")
        print("   Cần bác sĩ TỰ TAY ghi phê duyệt thật bằng tools/approve_gate.py (không nhờ agent chạy hộ).")
        print("   --i-confirm-irb-approved chỉ thay được checkpoint-file bị mất — KHÔNG thay được ledger.")
        sys.exit(1)
    if not (g4_locked and g5_locked):
        print("✗ DỪNG: G4 (SAP) hoặc G5 (khóa DB) chưa xác nhận LOCKED bằng phê duyệt thật cho đề tài __STUDY__.")
        print(f"   G4 trạng thái sống: {'✅ ĐÃ KHOÁ' if g4_song else '⚠️ CHƯA khoá/không đo được'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g4_ledger_ok else '⚠️ thiếu/không khớp'}")
        print(f"   G5 checkpoint: {'✅ LOCKED' if g5_checkpoint_locked else '⚠️ chưa LOCKED/không tìm thấy'}"
              f"  |  approval_ledger (chữ ký thật): {'✅ khớp' if g5_ledger_ok else '⚠️ thiếu/không khớp'}")
        print("   Không chạy phân tích xác nhận trên dữ liệu chưa khóa (chống p-hacking/HARKing).")
        print("   Cần bác sĩ TỰ TAY ghi phê duyệt thật bằng tools/approve_gate.py (không nhờ agent chạy hộ).")
        print("   --i-confirm-sap-locked chỉ thay phần chấm sống G4/checkpoint G5 — KHÔNG thay được ledger.")
        sys.exit(1)
    if i_confirm_sap and not g4_song:
        print("⚠️  GHI ĐÈ CÓ CHỦ Ý (--i-confirm-sap-locked): G4 KHÔNG được xác nhận khoá theo trạng thái sống; "
              "chạy tiếp nhờ chữ ký sổ cái G4 khớp băm SAP hiện tại — người truyền cờ chịu trách nhiệm.")




def _require_locked_dataset(data_arg: str) -> None:
    """VÁ 2026-07-30 (audit G0-G10, G6-02 — CRITICAL): _check_sap_db_locked() ở trên
    chỉ xác nhận G2/G4/G5 đã LOCKED ở CẤP ĐỀ TÀI — không hề nhìn vào NỘI DUNG file
    truyền qua --data. Sau khi khóa dữ liệu LẦN ĐẦU, ai đó có thể chạy lại script này
    trên CSV bất kỳ (cắt gọt/sửa/thử nhiều tổ hợp) và vẫn 'qua cổng' — đúng
    p-hacking/data dredging mà bất biến 'khóa SAP trước khi xem dữ liệu' được thiết
    kế để ngăn. run_stats_analysis.py (công cụ song song) đã giải đúng vấn đề này
    bằng gate_contract.locked_analysis_dataset_blockers() (đối chiếu sha256 với
    DATA_LOCK_manifest.json) — dùng lại CHÍNH hàm đó ở đây, không viết lại logic."""
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC
    _blockers, _manifest = _GC.locked_analysis_dataset_blockers("__STUDY__", data_arg)
    if _blockers:
        print("✗ DỪNG: DATA LOCK — --data phải là dataset phân tích ĐÃ KHÓA (không phải "
              "CSV bất kỳ) — chống p-hacking/data dredging sau khi đề tài đã khóa dữ liệu.")
        print(f"   File --data: {data_arg}")
        _locked_rel = _manifest.get("locked_dataset_path") if _manifest else None
        if _locked_rel:
            print(f"   Dataset khóa kỳ vọng: exports/__STUDY__/{_locked_rel}")
        print("   Lý do:")
        for _b in _blockers:
            print(f"   - {_b}")
        print("   Khóa dữ liệu bằng: python tools/lock_analysis_dataset.py --study __STUDY__ "
              "--clean-data <df_clean.csv> --query-log <query_log.csv> --lock-date <YYYY-MM-DD> "
              "--reviewer-role DATA_GOVERNANCE_QA_REVIEWER --reviewer-ref <mã người khoá, không PII> "
              "--sap-version <x.y> --confirm-deidentified --confirm-clean-copy --confirm-no-open-query "
              "--confirm-sap-locked --confirm-dictionary-crf-aligned --confirm-access-control-reviewed "
              "--confirm-backup-restore-tested --confirm-retention-plan --confirm-protocol-deviations-reconciled "
              "--confirm-audit-trail-reviewed (rồi người có thẩm quyền ký G5 bằng approve_gate.py)")
        _sys.exit(1)
    print("✓ DATA LOCK: --data khớp dataset đã khóa (checksum xác nhận).")


def fmt_pval(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def _safe_cell(value):
    """Chống formula injection khi ghi Excel (round 20 security review, 2026-07-12):
    tên biến trong bộ dữ liệu (data dictionary) có thể vô tình/cố ý bắt đầu bằng
    =/+/-/@ khiến Excel/Sheets THỰC THI như công thức khi mở file. Khớp _safe_cell()
    đã dùng ở app/reports/exporters.py."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def p_bang_phan_loai(bang):
    """(p, tên phép kiểm) của bảng chéo hai biến phân loại. Quy tắc khai trước, không nhìn kết quả: bảng 2×2 có ô mà tần
    số KỲ VỌNG dưới 5 thì dùng phép chính xác Fisher; còn lại dùng χ² (bảng 2×2 có hiệu chỉnh liên tục Yates). Cùng quy
    tắc với run_stats_analysis."""
    _, p, _, ky_vong = stats.chi2_contingency(bang)
    if bang.shape == (2, 2) and (ky_vong < 5).any():
        return stats.fisher_exact(bang)[1], "Fisher"
    return p, "χ² Yates" if bang.shape == (2, 2) else "χ²"


def sap_dinh_kiem_nen():
    """Kế hoạch phân tích đã khoá có định kiểm định đặc điểm nền không (khung Bảng 1 ở mục 11 có cột p). Không định thì
    Bảng 1 chỉ mô tả, cùng luật với run_stats_analysis."""
    import sys as _sys
    _goc = str(Path(__file__).resolve().parents[3] / "tools")
    if _goc not in _sys.path:
        _sys.path.insert(0, _goc)
    import run_stats_analysis as _RSA
    return _RSA.sap_dinh_kiem_nen("__STUDY__")


KHONG_KIEM = "không kiểm định (SAP không định)"


def make_table1(df, outcome, covariates):
    print("\n📊 Tạo Bảng 1 (nhóm ca so với nhóm chứng)...")
    kiem_nen = sap_dinh_kiem_nen()
    grp0 = df[df[outcome] == 0]
    grp1 = df[df[outcome] == 1]
    n0, n1 = len(grp0), len(grp1)
    rows = [{"Biến": f"N (chứng={n0}, ca={n1})",
              f"Chứng (n={n0})": str(n0),
              f"Ca (n={n1})": str(n1),
              "p-value": ""}]
    for col in covariates:
        if col not in df.columns:
            continue
        d = df[col].dropna()
        if d.empty:
            continue
        g0c, g1c = grp0[col].dropna(), grp1[col].dropna()
        uq = set(d.unique())
        if uq.issubset({0, 1, 2, 3, 4, 5}):
            n0c = g0c.notna().sum()
            n1c = g1c.notna().sum()
            s0 = f"{int(g0c.sum())} ({100*g0c.sum()/n0c if n0c else 0:.1f}%)"
            s1 = f"{int(g1c.sum())} ({100*g1c.sum()/n1c if n1c else 0:.1f}%)"
            try:
                p, ten = p_bang_phan_loai(pd.crosstab(df[col], df[outcome])) if kiem_nen else (None, "")
                pstr = f"{fmt_pval(p)} ({ten})" if kiem_nen else KHONG_KIEM
            except Exception:
                pstr = "n/a"
        else:
            s0 = f"{g0c.mean():.1f} ± {g0c.std():.1f}"
            s1 = f"{g1c.mean():.1f} ± {g1c.std():.1f}"
            try:
                pstr = f"{fmt_pval(stats.ttest_ind(g0c, g1c, equal_var=False)[1])} (t Welch)" if kiem_nen else KHONG_KIEM
            except Exception:
                pstr = "n/a"
        rows.append({"Biến": _safe_cell(col),
                     f"Chứng (n={n0})": s0,
                     f"Ca (n={n1})": s1,
                     "p-value": pstr})
    tbl = pd.DataFrame(rows)
    print(tbl.to_string(index=False))
    return tbl


def run_logistic(df, outcome, exposure, covariates):
    print("\n🔬 Chạy Logistic regression (Ca/Chứng ~ Phơi nhiễm)...")
    avail = [c for c in covariates if c in df.columns]
    essential = [outcome, exposure] + avail
    df_lr = df[essential].dropna()
    n_lr  = len(df_lr)
    n_case = int(df_lr[outcome].sum())
    print(f"   N={n_lr} | Ca={n_case} | Chứng={n_lr - n_case}")
    results = []

    # Mô hình thô
    try:
        X = sm.add_constant(df_lr[[exposure]].astype(float))
        model = sm.Logit(df_lr[outcome].astype(float), X).fit(disp=0)
        coef = model.params[exposure]
        se   = model.bse[exposure]
        or_  = float(np.exp(coef))
        clo  = float(np.exp(coef - 1.96 * se))
        chi  = float(np.exp(coef + 1.96 * se))
        pv   = float(model.pvalues[exposure])
        results.append({
            "Phân tích":  "Thô (univariable)",
            "OR":          round(or_, 3),
            "95%CI Lower": round(clo, 3),
            "95%CI Upper": round(chi, 3),
            "OR (95%CI)":  f"{or_:.2f} ({clo:.2f}–{chi:.2f})",
            "p-value":     fmt_pval(pv),
            "N":           n_lr,
            "Ca":          n_case,
        })
        print(f"   Thô : OR={or_:.2f} ({clo:.2f}–{chi:.2f}), p={fmt_pval(pv)}")
    except Exception as e:
        print(f"   ⚠️ Logistic thô lỗi: {e}")

    # Mô hình hiệu chỉnh
    if avail:
        try:
            X2 = sm.add_constant(df_lr[[exposure] + avail].astype(float))
            model2 = sm.Logit(df_lr[outcome].astype(float), X2).fit(disp=0)
            coef = model2.params[exposure]
            se   = model2.bse[exposure]
            or_  = float(np.exp(coef))
            clo  = float(np.exp(coef - 1.96 * se))
            chi  = float(np.exp(coef + 1.96 * se))
            pv   = float(model2.pvalues[exposure])
            lbl = ", ".join(avail[:4]) + ("..." if len(avail) > 4 else "")
            results.append({
                "Phân tích":  f"Hiệu chỉnh ({lbl})",
                "OR":          round(or_, 3),
                "95%CI Lower": round(clo, 3),
                "95%CI Upper": round(chi, 3),
                "OR (95%CI)":  f"{or_:.2f} ({clo:.2f}–{chi:.2f})",
                "p-value":     fmt_pval(pv),
                "N":           n_lr,
                "Ca":          n_case,
            })
            print(f"   Adj : OR={or_:.2f} ({clo:.2f}–{chi:.2f}), p={fmt_pval(pv)}")
            or_table = np.exp(model2.params).round(3)
            ci_table = np.exp(model2.conf_int()).round(3)
            print("\n   Toàn bộ mô hình (OR, 95%CI):")
            summary_df = pd.DataFrame({
                "OR": or_table, "CI_low": ci_table[0], "CI_high": ci_table[1],
            })
            print(summary_df)
        except Exception as e:
            print(f"   ⚠️ Logistic adj lỗi: {e}")
    else:
        print("   ℹ️ Không có covariate hợp lệ → chỉ chạy mô hình thô")

    return pd.DataFrame(results)


def _chuan_he():
    """Nạp cửa ra chuẩn trình bày của hệ (06/12/2026): `chuan_trinh_bay` (Word) + `bieu_do_chung` (hình). Script
    nằm ở exports/<đề tài>/<thư mục>/ nên repo ở parents[3] — đúng đường mà _require_locked_dataset đã dùng."""
    import sys as _sys
    _goc = str(Path(__file__).resolve().parents[3] / "tools")
    if _goc not in _sys.path:
        _sys.path.insert(0, _goc)
    import bieu_do_chung as _BDC
    import chuan_trinh_bay as _CTB
    return _CTB, _BDC


def export_docx(tbl1, lr_res, out_path, study_name, exposure, outcome, matched):
    try:
        from docx import Document
    except ImportError:
        print("   ℹ️ python-docx chưa cài — bỏ qua DOCX")
        return
    doc = Document()
    doc.add_heading(f"Kết quả phân tích (Case-control) — {study_name}", 0)
    doc.add_paragraph(f"Ngày: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    doc.add_paragraph(f"Biến: phơi nhiễm={exposure} | ca/chứng={outcome}")
    if matched:
        doc.add_paragraph(
            "⚠️ [CẦN] Đề tài khai báo CÓ BẮT CẶP (matched) — logistic thường "
            "(unconditional) ở đây CHỈ LÀ THAM KHẢO, cần thống kê viên chạy "
            "lại bằng conditional logistic regression (vd R survival::clogit "
            "với biến strata) để có ước lượng đúng."
        )
    doc.add_paragraph("⚠️ Cần bác sĩ kiểm chứng.")
    doc.add_heading("Bảng 1. Đặc điểm nền (nhóm ca so với nhóm chứng)", 1)
    t = doc.add_table(rows=1, cols=len(tbl1.columns))
    t.style = "Light Shading Accent 1"
    for i, col in enumerate(tbl1.columns):
        t.rows[0].cells[i].text = col
    for _, row in tbl1.iterrows():
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    doc.add_heading("Bảng 2. Logistic regression (OR)", 1)
    if not lr_res.empty:
        t2 = doc.add_table(rows=1, cols=len(lr_res.columns))
        t2.style = "Light Shading Accent 1"
        for i, col in enumerate(lr_res.columns):
            t2.rows[0].cells[i].text = col
        for _, row in lr_res.iterrows():
            cells = t2.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = str(val)
    doc.add_paragraph(
        "\nCần bác sĩ kiểm chứng. Kết quả chỉ có giá trị khi dữ liệu thật đã qua QC."
    )
    _CTB, _BDC = _chuan_he()
    _CTB.ap_dinh_dang_tai_lieu(doc)  # cửa ra Word chung: phông chuẩn + chuẩn chữ tiếng Việt K11
    doc.save(out_path)
    print(f"   → DOCX: {out_path}")


def ghi_moi_truong(out_dir):
    """Ghi phiên bản Python + gói vào G6_moi_truong.json để tái lập kết quả (04/10/2026, G6-11)."""
    import json as _json
    import platform as _platform
    goi = {}
    for ten in ("pandas", "numpy", "scipy", "statsmodels", "lifelines", "matplotlib"):
        try:
            goi[ten] = __import__(ten).__version__
        except Exception:  # noqa: BLE001 — gói vắng không chặn phân tích
            goi[ten] = None
    (Path(out_dir) / "G6_moi_truong.json").write_text(
        _json.dumps({"python": sys.version, "nen_tang": _platform.platform(), "goi": goi},
                    ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def main():
    args = parse_args()
    _check_sap_db_locked(args.i_confirm_sap_locked, args.i_confirm_irb_approved)
    _require_locked_dataset(args.data)
    data_path  = Path(args.data)
    out_dir    = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ghi_moi_truong(out_dir)
    exposure   = args.exposure
    outcome    = args.outcome
    covariates = [c.strip() for c in args.covariates.split(",") if c.strip()]

    print(f"\n🔬 run_analysis_cli.py (case-control) — {data_path.name}")
    print(f"   Phơi nhiễm : {exposure}")
    print(f"   Ca/Chứng   : {outcome}")
    print(f"   Covariates : {', '.join(covariates)}")
    if args.matched:
        print("   ⚠️ Đề tài khai báo CÓ BẮT CẶP — xem cảnh báo conditional logistic trong DOCX")

    try:
        df = pd.read_csv(data_path, low_memory=False)
    except Exception as e:
        sys.exit(f"❌ Không đọc được {data_path}: {e}")
    print(f"   Đọc OK: {df.shape[0]} hàng × {df.shape[1]} cột")

    miss = [c for c in [exposure, outcome] if c not in df.columns]
    if miss:
        print(f"❌ Cột không tồn tại: {', '.join(miss)}")
        print(f"   Cột có sẵn: {', '.join(df.columns.tolist())}")
        sys.exit(1)

    tbl1 = make_table1(df, outcome, covariates)
    tbl1_path = out_dir / "G6_results_table1.xlsx"
    tbl1.to_excel(tbl1_path, index=False)
    print(f"   → Table 1: {tbl1_path}")

    lr_res = run_logistic(df, outcome, exposure, covariates)
    lr_path = out_dir / "G6_results_main.xlsx"
    lr_res.to_excel(lr_path, index=False)
    print(f"   → Logistic: {lr_path}")

    docx_path = out_dir / "G6_results.docx"
    export_docx(tbl1, lr_res, docx_path, "__STUDY__", exposure, outcome, args.matched)

    print("\n✅ Hoàn tất")
    print(f"   Table 1  : {tbl1_path}")
    print(f"   Logistic : {lr_path}")
    print(f"   DOCX     : {docx_path}")
    print("\n⚠️  Cần bác sĩ kiểm chứng trước khi báo cáo. Nếu bắt cặp (matched),")
    print("    cần thống kê viên xác nhận bằng conditional logistic regression.")


if __name__ == "__main__":
    main()
'''


def _make_py_dan_duong(v: dict, study: str, design_code: str, ten_tep: str,
                       dac_thu: Optional[dict] = None) -> str:
    """Script Python «DẪN ĐƯỜNG» cho thiết kế KHÔNG có trục thời gian-đến-biến-cố — KHÔNG chứa mã Cox/Kaplan-Meier.

    SỬA 16/10/2026 (F14, diễn tập C1a): 5 thiết kế trong _WRONG_METHOD_DESIGNS từng nhận nguyên khuôn Cox+KM (lifelines)
    kèm dải cảnh báo ở đầu tệp — chạy nhầm vẫn ra HR vô nghĩa và tệp kết quả trông như thật. Nay tệp chỉ in phương pháp
    đúng + lệnh cần chạy rồi thoát mã 2: R 03_analysis.R (nhánh đúng cho thiết kế) và, với cắt ngang, công cụ chuẩn
    tools/run_stats_analysis.py với biến theo SAP. Không đọc dữ liệu ⇒ không cần chốt khoá riêng (chốt nằm ở nơi chạy).

    05/12/2026 (M7 bước 3): `dac_thu` (xem `_dac_thu`) — SAP §4 khoá phân tích đặc thù (ITS, trước–sau ghép cặp) ⇒ cùng
    tệp dẫn đường, phương pháp theo SAP, lệnh chính thức là chay_sap_g6 (ước lượng + kiểm chéo R/SPSS)."""
    hint = f"{dac_thu['nhan']} — {dac_thu['phuong_phap']}" if dac_thu else _METHOD_HINT_BY_DESIGN[design_code]
    nhan_tk = f"{design_code.upper()} — {dac_thu['nhan'].upper()}" if dac_thu else design_code.upper()
    exposure = v.get("exposure") or "[CẦN BIẾN PHƠI NHIỄM THEO SAP]"
    outcome = v.get("outcome") or "[CẦN KẾT CỤC CHÍNH THEO SAP]"
    lenh = [f"Rscript exports/{study}/scripts/{ten}" for ten in
            ("00_setup.R", "01_cleaning.R", "02_tables.R", "03_analysis.R")]
    if design_code == "cross_sectional":
        loai = "ordinal" if v.get("outcome_ordinal") else "binary"
        cum = f" --cot-cum {v['cluster_col']}" if v.get("cluster_col") else ""
        lenh += [f"python3 tools/kiem_khoa_phan_tich.py --study {study}   # in LOCKED_DATA=<tệp đã khoá>",
                 f"python3 tools/run_stats_analysis.py --study {study} --data <LOCKED_DATA> --outcome {outcome} "
                 f"--outcome-type {loai} --group {exposure}{cum}   {_NHAC_KIEU_NHOM}"]
    if dac_thu:
        lenh += [f"python3 tools/kiem_khoa_phan_tich.py --study {study}   # in LOCKED_DATA=<tệp đã khoá>",
                 f"python3 tools/chay_sap_g6.py chay --study {study} --kiem-cheo   # ước lượng chính thức theo SAP"]
    dong_lenh = "\n".join(f"    {x!r}," for x in lenh)
    return f'''#!/usr/bin/env python3
# ⚠️  [CẦN CHÚ Ý — THIẾT KẾ {nhan_tk}]
# {ten_tep} — DẪN ĐƯỜNG (đề tài {study}): thiết kế này KHÔNG có trục thời gian-đến-biến-cố nên
# KHÔNG sinh mã Cox/Kaplan-Meier. Phương pháp đúng: {hint}.
"""{ten_tep} — dẫn đường tới phân tích đúng phương pháp cho thiết kế {design_code} (sinh bởi run_g6_auto.py).

Tệp này KHÔNG phân tích dữ liệu: nó in các lệnh cần chạy rồi thoát mã 2 để không ai nhầm là đã có kết quả.
Cần bác sĩ kiểm chứng.
"""
import sys

LENH = [
{dong_lenh}
]


def main() -> int:
    print("{ten_tep}: thiết kế {design_code} — KHÔNG có phân tích Cox/Kaplan-Meier.")
    print("Phương pháp đúng: {hint}.")
    print("Chạy theo thứ tự (từ gốc repo):")
    for dong in LENH:
        print("  " + dong)
    return 2


if __name__ == "__main__":
    sys.exit(main())
'''


def make_run_analysis_cli(v: dict, n_adjusted: int, study: str, design_code: str = "cohort",
                          effect_type: str = "HR") -> str:
    """
    Sinh run_analysis_cli.py — Python CLI đầy đủ.
    Dùng raw template + .replace() để tránh xung đột f-string.
    SỬA: trước đây dùng CHUNG _RUN_CLI_TEMPLATE (Cox/HR) cho MỌI design_code —
    case-control không có trục thời gian-đến-biến-cố hợp lệ, sai phương pháp
    thống kê hoàn toàn. Nay tách riêng _CASE_CONTROL_CLI_TEMPLATE (logistic/OR).
    THÊM 2026-07-06: kết cục LIÊN TỤC (effect_type=MD) — CLI Cox/HR sai phương
    pháp cho biến liên tục. Chưa có template CLI liên tục riêng, nên gắn CẢNH
    BÁO ĐẦU FILE để bác sĩ KHÔNG chạy nhầm Cox trên kết cục liên tục (script R
    03_analysis.R đã có nhánh t-test/ANCOVA đúng — dùng bản đó cho MD).
    """
    if _dac_thu(v):  # 05/12/2026: ITS / trước–sau ghép cặp — khuôn Cox sai phương pháp (ghép cặp: exposure None ⇒ sập)
        return _make_py_dan_duong(v, study, design_code, "run_analysis_cli.py", _dac_thu(v))
    exposure      = v["exposure"]
    outcome       = v["outcome"]
    time_col      = v["time_col"]
    covars        = v["covariates"]
    covars_default = ",".join(covars) if covars else "age,sex,dm,htn"
    covars_display = ", ".join(covars) if covars else "age, sex, dm, htn"
    if design_code in _WRONG_METHOD_DESIGNS:
        return _make_py_dan_duong(v, study, design_code, "run_analysis_cli.py")
    template = _CASE_CONTROL_CLI_TEMPLATE if design_code == "case_control" else _RUN_CLI_TEMPLATE
    if template is _RUN_CLI_TEMPLATE:
        outcome = _cot_bien_co(v)  # 06/12/2026: khuôn Cox/KM — `--outcome` là cột biến cố (event_col)
    code = (
        template
        .replace("__STUDY__",         study)
        .replace("__EXPOSURE__",      exposure)
        .replace("__OUTCOME__",       outcome)
        .replace("__TIME__",          time_col or "")
        .replace("__COVARS_DEFAULT__", covars_default)
        .replace("__COVARS_DISPLAY__", covars_display)
    )
    warns = []
    if effect_type == "MD":
        warns.append(
            "# ⚠️  [CẦN CHÚ Ý — KẾT CỤC LIÊN TỤC (effect_type=MD)]\n"
            "# Template CLI này dùng Cox/HR (kết cục thời gian-đến-biến-cố) — SAI\n"
            "# phương pháp cho kết cục LIÊN TỤC (đau NRS, HbA1c, chất lượng sống…).\n"
            "# Dùng script R kèm theo (03_analysis.R nhánh t-test/ANCOVA/lm) làm\n"
            "# phân tích chính; KHÔNG chạy Cox bên dưới cho biến liên tục.\n"
            "# (Phiên bản CLI Python cho kết cục liên tục sẽ bổ sung sau.)\n\n"
        )
    if effect_type in _KET_CUC_NHI_PHAN and design_code in ("rct", "cohort"):
        # VÁ 04/10/2026 (G6-04): cùng khuôn cảnh báo với MD — CLI Cox/HR sai cho kết cục nhị phân.
        warns.append(
            f"# ⚠️  [CẦN CHÚ Ý — KẾT CỤC NHỊ PHÂN (effect_type={effect_type})]\n"
            "# Template CLI này dùng Cox/HR (kết cục thời gian-đến-biến-cố) — SAI\n"
            "# phương pháp cho kết cục NHỊ PHÂN (tỷ lệ tích luỹ tại một mốc). Dùng\n"
            "# 03_analysis.R (Poisson robust / logistic / hiệu nguy cơ theo G3) làm\n"
            "# phân tích chính; KHÔNG chạy Cox bên dưới.\n\n"
        )
    # THÊM 2026-07-20 (vòng lặp kiểm tra-hoàn thiện): trước đây CHỈ tách riêng
    # case_control khỏi _RUN_CLI_TEMPLATE (Cox/HR) — 5 design_code còn lại
    # (cross_sectional/diagnostic/prediction/sr_ma/qualitative) vẫn âm thầm
    # nhận CLI Cox/HR dù 03_analysis.R (đã vá đúng phương pháp cho cả 5) hoàn
    # toàn khác — cùng lớp lỗi "2 lớp xử lý design_code tách rời" đã lặp lại
    # nhiều lần. Chưa viết CLI Python riêng cho từng thiết kế (rủi ro/công sức
    # lớn) — dùng ĐÚNG mẫu cảnh báo nổi bật đã có sẵn cho effect_type=MD.
    # SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2): _WRONG_METHOD_DESIGNS
    # và method_hint hoist lên module-level (xem đầu file, gần make_r01_cleaning)
    # — trước đây định nghĩa LẶP LẠI y hệt ở đây và make_sensitivity_analysis().
    if design_code in _WRONG_METHOD_DESIGNS:
        method_hint = _METHOD_HINT_BY_DESIGN[design_code]
        warns.append(
            f"# ⚠️  [CẦN CHÚ Ý — THIẾT KẾ {design_code.upper()}]\n"
            "# Template CLI này dùng Cox/HR (kết cục thời gian-đến-biến-cố) — KHÔNG\n"
            f"# đúng phương pháp cho thiết kế này (cần {method_hint}).\n"
            "# Dùng script R kèm theo (03_analysis.R — đã có nhánh đúng cho thiết kế\n"
            "# này) làm phân tích chính; KHÔNG chạy Cox bên dưới.\n"
            "# (Phiên bản CLI Python riêng cho thiết kế này sẽ bổ sung sau.)\n\n"
        )
    if warns:
        code = _insert_warning_after_shebang(code, "".join(warns))
    return code


# SỬA 15/11/2026 (giả lập RCT lần 2, N15): cột p của bảng độ nhạy/nhóm con (cả hai khuôn sensitivity dưới đây) ghi
# bằng fmt_pval(pv) — `round(pv, 3)` in «0.0» cho p rất nhỏ (đọc như «p = 0»); nay «<0.001», cùng định dạng dòng in
# console của chính script.
_SENSITIVITY_TEMPLATE = (
    "#!/usr/bin/env python3\n"
    "# sensitivity_analysis.py -- Phan tich do nhay\n"
    "# De tai: __STUDY__\n"
    "# Bien  : exposure=__EXPOSURE__ | outcome=__OUTCOME__ | time=__TIME__\n"
    "#\n"
    "# Noi dung:\n"
    "#   1. Complete-case vs Multiple Imputation (mean-impute demo)\n"
    "#   2. Subgroup: CHI theo SAP §7 da khoa (__SUBGROUPS__; nguong tuoi __AGE_CUT__)\n"
    "#   3. E-value (unmeasured confounding)\n"
    "#\n"
    "# Cach dung: python sensitivity_analysis.py --data path/to/data.csv\n"
    "# Yeu cau: pandas, numpy, lifelines, scipy\n"
    "import argparse, warnings\n"
    "warnings.filterwarnings(\'ignore\')\n"
    "import numpy as np\n"
    "import pandas as pd\n"
    "try:\n"
    "    from lifelines import CoxPHFitter\n"
    "except ImportError:\n"
    "    raise SystemExit(\'pip install lifelines\')\n"
    "try:\n"
    "    from scipy import stats\n"
    "except ImportError:\n"
    "    raise SystemExit(\'pip install scipy\')\n"
    "\n"
    "def evalue_hr(hr, ci_lo):\n"
    "    \"\"\"E-value (VanderWeele & Ding 2017). PMID: 28693043\"\"\"\n"
    "    def _ev(r):\n"
    "        if r < 1.0: r = 1.0/r\n"
    "        return r + (r*(r-1))**0.5\n"
    "    return round(_ev(hr),2), round(_ev(max(ci_lo,1e-6)),2)\n"
    "\n"
    "def fmt_pval(p):\n"
    "    return \'<0.001\' if p<0.001 else f\'{p:.3f}\'\n"
    "\n"
    "def _check_sap_db_locked(i_confirm_sap, i_confirm_irb=False):\n"
    "    # Audit 2026-07-11: script nay chay hoi quy Cox THAT tren du lieu CSV THAT\n"
    "    # (giong het run_analysis_cli.py) nhung truoc day KHONG co cong nao ca -\n"
    "    # sao chep dung cung co che ledger_approved da co o CLI template chinh.\n"
    "    # Va 2026-07-12 (audit toan dien): co --i-confirm-* truoc day bo qua CA\n"
    "    # ledger check -- nay co CHI thay the checkpoint-file, ledger LUON bat buoc.\n"
    "    import hashlib as _hashlib, json as _json, re as _re, sys as _sys\n"
    "    from pathlib import Path as _Path\n"
    "    _sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / 'tools'))\n"
    "    import gate_contract as _GC\n"
    "    def _is_locked(status):\n"
    "        s = str(status or \'\').strip().upper()\n"
    "        if _re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\\s*LOCKED', s):\n"
    "            return False\n"
    "        return bool(_re.match(r\'^LOCKED\\b\', s))\n"
    "    def _load_cp(gate):\n"
    "        p = _Path(\'exports\') / \'__STUDY__\' / f\'{gate}_checkpoint.json\'\n"
    "        if p.exists():\n"
    "            try:\n"
    "                return _json.loads(p.read_text(encoding=\'utf-8\'))\n"
    "            except (ValueError, OSError):\n"
    "                return {}\n"
    "        return {}\n"
    "    g2 = _load_cp(\'G2\'); g5 = _load_cp(\'G5\')\n"
    "    g2_cp = _is_locked(g2.get(\'g2_status\', g2.get(\'G2_STATUS\')))\n"
    "    # Va 14/11/2026 (N1): G4 theo TRANG THAI SONG (G4 cham truc tiep PASS_G4_SAP_LOCKED), KHONG doc g4_status\n"
    "    # (approve_gate khong bao gio ghi). Khong do duoc => chua khoa.\n"
    "    try:\n"
    "        g4_song = _GC.g4_quality_contract_satisfied('__STUDY__') is True\n"
    "    except Exception:\n"
    "        g4_song = False\n"
    "    g5_cp = _is_locked(g5.get(\'g5_status\', g5.get(\'G5_STATUS\')))\n"
    "    g2_ledger = _GC.ledger_approved(\n"
    "        \"G2\", \"__STUDY__\", _Path(\'exports\') / \'__STUDY__\' / \'G2_A3_ETHICS_PACKAGE___STUDY__.md\')\n"
    "    g4_ledger = _GC.ledger_approved(\n"
    "        \"G4\", \"__STUDY__\", _Path(\'exports\') / \'__STUDY__\' / \'G4_A5_SAP_FINAL___STUDY__.md\')\n"
    "    g5_ledger = _GC.ledger_approved(\n"
    "        \"G5\", \"__STUDY__\", _Path(\'exports\') / \'__STUDY__\' / \'G5_checkpoint.json\')\n"
    "    g2_quality = _GC.g2_quality_contract_satisfied(\n"
    "        g2, _GC.load_study_meta(_Path('exports') / '__STUDY__'),\n"
    "        study='__STUDY__', out_dir=_Path('exports') / '__STUDY__')\n"
    "    g2_locked = (g2_cp or i_confirm_irb) and g2_ledger and g2_quality\n"
    "    g4_locked = (g4_song or i_confirm_sap) and g4_ledger\n"
    "    g5_quality = _GC.g5_quality_contract_satisfied('__STUDY__')\n"
    "    g5_locked = (g5_cp or i_confirm_sap) and g5_ledger and g5_quality\n"
    "    if not g2_locked:\n"
    "        raise SystemExit(\'DUNG: G2 (phe duyet dao duc/IRB) chua xac nhan LOCKED bang phe duyet that (chu ky). \'\n"
    "                         \'--i-confirm-irb-approved chi thay checkpoint-file, KHONG thay duoc ledger.\')\n"
    "    if not (g4_locked and g5_locked):\n"
    "        raise SystemExit(\'DUNG: G4 (SAP) hoac G5 (khoa DB) chua xac nhan LOCKED bang phe duyet that (chu ky). \'\n"
    "                         \'--i-confirm-sap-locked chi thay phan cham song G4/checkpoint G5, KHONG thay duoc ledger.\')\n"
    "    if i_confirm_sap and not g4_song:\n"
    "        print(\'CANH BAO - GHI DE CO CHU Y (--i-confirm-sap-locked): G4 KHONG duoc xac nhan khoa theo trang thai \'\n"
    "              \'song; chay tiep nho chu ky so cai G4 khop bam SAP hien tai.\')\n"
    "\n"
    "\n"
    "def _require_locked_dataset(data_arg):\n"
    "    # Va 2026-07-30 (audit G0-G10, G6-02 -- CRITICAL): _check_sap_db_locked()\n"
    "    # o tren chi xac nhan G2/G4/G5 da LOCKED o CAP DE TAI -- khong nhin vao\n"
    "    # NOI DUNG file --data. Dung lai gate_contract.locked_analysis_dataset_\n"
    "    # blockers() (doi chieu sha256 voi DATA_LOCK_manifest.json).\n"
    "    import sys as _sys3\n"
    "    from pathlib import Path as _Path3\n"
    "    _sys3.path.insert(0, str(_Path3(__file__).resolve().parents[3] / 'tools'))\n"
    "    import gate_contract as _GC3\n"
    "    _blockers, _manifest = _GC3.locked_analysis_dataset_blockers('__STUDY__', data_arg)\n"
    "    if _blockers:\n"
    "        print('DUNG: DATA LOCK -- --data phai la dataset da khoa (chong p-hacking).')\n"
    "        print(f'   File --data: {data_arg}')\n"
    "        _locked_rel = _manifest.get('locked_dataset_path') if _manifest else None\n"
    "        if _locked_rel:\n"
    "            print(f'   Dataset khoa ky vong: exports/__STUDY__/{_locked_rel}')\n"
    "        for _b in _blockers:\n"
    "            print(f'   - {_b}')\n"
    "        raise SystemExit(1)\n"
    "    print('OK DATA LOCK: --data khop dataset da khoa (checksum xac nhan).')\n"
    "\n"
    "def run_cox_sub(df, time_col, outcome, exposure, avail):\n"
    "    cols = [time_col, outcome, exposure]+avail\n"
    "    df2  = df[[c for c in cols if c in df.columns]].dropna()\n"
    "    cph  = CoxPHFitter()\n"
    "    cph.fit(df2, duration_col=time_col, event_col=outcome)\n"
    "    try:\n"
    "        cph.check_assumptions(df2, p_value_threshold=0.05, show_plots=False)\n"
    "    except Exception as _e_ph:\n"
    "        print(f'   [CANH BAO] Khong kiem duoc gia dinh PH cho {exposure}: {_e_ph}')\n"
    "    s = cph.summary.loc[exposure]\n"
    "    hr, clo, chi, pv = (s[k] for k in[\'exp(coef)\',\'exp(coef) lower 95%\',\'exp(coef) upper 95%\',\'p\'])\n"
    "    return hr,clo,chi,pv,len(df2),int(df2[outcome].sum())\n"
    "\n"
    "def pick_subgroup_covars(sub, outcome, avail, exclude=None):\n"
    "    # Gioi han covariates theo events-per-variable (EPV>=8) de tranh\n"
    "    # non-convergence khi co mau con nho hon nhieu so voi mo hinh chinh.\n"
    "    events = int(sub[outcome].sum())\n"
    "    max_n  = max(1, events // 8)\n"
    "    pool   = [c for c in avail if c != exclude]\n"
    "    return pool[:max_n]\n"
    "\n"
    "def main():\n"
    "    parser = argparse.ArgumentParser()\n"
    "    parser.add_argument(\'--data\', required=True)\n"
    "    parser.add_argument(\'--exposure\',   default=\'__EXPOSURE__\')\n"
    "    parser.add_argument(\'--outcome\',    default=\'__OUTCOME__\')\n"
    "    parser.add_argument(\'--time\',       default=\'__TIME__\')\n"
    "    parser.add_argument(\'--covariates\', default=\'__COVARS_DEFAULT__\')\n"
    "    parser.add_argument(\'--output-dir\', default=\'exports/__STUDY__/06_ket_qua\')\n"
    "    parser.add_argument(\'--i-confirm-sap-locked\', action=\'store_true\')\n"
    "    parser.add_argument(\'--i-confirm-irb-approved\', action=\'store_true\')\n"
    "    args = parser.parse_args()\n"
    "    _check_sap_db_locked(args.i_confirm_sap_locked, args.i_confirm_irb_approved)\n"
    "    _require_locked_dataset(args.data)\n"
    "    exposure   = args.exposure\n"
    "    outcome    = args.outcome\n"
    "    time_col   = args.time\n"
    "    covariates = [c.strip() for c in args.covariates.split(\',\') if c.strip()]\n"
    "    out_dir    = __import__(\'pathlib\').Path(args.output_dir)\n"
    "    out_dir.mkdir(parents=True, exist_ok=True)\n"
    "    df = pd.read_csv(args.data, low_memory=False)\n"
    "    avail = [c for c in covariates if c in df.columns]\n"
    "    sens_rows = []\n"
    "    # Complete-case\n"
    "    try:\n"
    "        hr,clo,chi,pv,n,ev = run_cox_sub(df,time_col,outcome,exposure,avail)\n"
    "        sens_rows.append(dict(method=\'Complete-case\',HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev))\n"
    "        print(f\'   CC: HR={hr:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)}\')\n"
    "    except Exception as e:\n"
    "        print(f\'   CC loi: {e}\')\n"
    "    # MI demo\n"
    "    try:\n"
    "        cols2 = [time_col,outcome,exposure]+avail\n"
    "        df2   = df[[c for c in cols2 if c in df.columns]].copy()\n"
    "        for col in avail:\n"
    "            if df2[col].isna().any():\n"
    "                uq = df2[col].dropna().unique()\n"
    "                fill = df2[col].mode()[0] if set(uq).issubset({0,1,2,3,4,5}) else df2[col].mean()\n"
    "                df2[col]=df2[col].fillna(fill)\n"
    "        df2=df2.dropna()\n"
    "        hr,clo,chi,pv,n,ev = run_cox_sub(df2,time_col,outcome,exposure,avail)\n"
    "        sens_rows.append(dict(method=\'Dien trung binh/mode (KHONG phai MI; MI that: R mice m=20)\',HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev))\n"
    "        print(f\'   MI: HR={hr:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)}\')\n"
    "    except Exception as e:\n"
    "        print(f\'   MI loi: {e}\')\n"
    "    # Subgroup\n"
    "    sub_rows = []\n"
    "    for sg in __SUBGROUPS__:  # nhom con CHI theo SAP §7 da khoa\n"
    "        if sg not in df.columns: continue\n"
    "        for val in sorted(df[sg].dropna().unique()):\n"
    "            sub = df[df[sg]==val][[c for c in [time_col,outcome,exposure]+avail if c in df.columns]].dropna()\n"
    "            if len(sub)<20 or sub[outcome].sum()<5: continue\n"
    "            sub_covars = pick_subgroup_covars(sub, outcome, avail, exclude=sg)\n"
    "            try:\n"
    "                hr,clo,chi,pv,n,ev = run_cox_sub(sub,time_col,outcome,exposure,sub_covars)\n"
    "                sub_rows.append(dict(Subgroup=sg,Value=str(val),HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev,Covars_used=len(sub_covars)))\n"
    "                print(f\'   {sg}={val}: HR={hr:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)} [adj {len(sub_covars)} bien]\')\n"
    "            except Exception as e:\n"
    "                try:\n"
    "                    hr,clo,chi,pv,n,ev = run_cox_sub(sub,time_col,outcome,exposure,[])\n"
    "                    sub_rows.append(dict(Subgroup=sg,Value=str(val),HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev,Covars_used=0))\n"
    "                    print(f\'   {sg}={val}: HR tho={hr:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)} [khong hoi tu voi covariates, dung mo hinh tho]\')\n"
    "                except Exception as e2:\n"
    "                    print(f\'   {sg}={val} loi: {e2}\')\n"
    "    AGE_CUT = __AGE_CUT__  # nguong tuoi theo SAP §7 (None = SAP khong dinh truoc)\n"
    "    if AGE_CUT is not None and \'age\' in df.columns:\n"
    "        df[\'_ag\']=df[\'age\'].apply(lambda x:f\'age>={AGE_CUT}\' if x>=AGE_CUT else f\'age<{AGE_CUT}\')\n"
    "        for val in [f\'age<{AGE_CUT}\',f\'age>={AGE_CUT}\']:\n"
    "            sub=df[df[\'_ag\']==val][[c for c in [time_col,outcome,exposure]+avail if c in df.columns]].dropna()\n"
    "            if len(sub)<20 or sub[outcome].sum()<5: continue\n"
    "            sub_covars = pick_subgroup_covars(sub, outcome, avail, exclude=\'age\')\n"
    "            try:\n"
    "                hr,clo,chi,pv,n,ev=run_cox_sub(sub,time_col,outcome,exposure,sub_covars)\n"
    "                sub_rows.append(dict(Subgroup=\'age_group\',Value=val,HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev,Covars_used=len(sub_covars)))\n"
    "            except Exception:\n"
    "                try:\n"
    "                    hr,clo,chi,pv,n,ev=run_cox_sub(sub,time_col,outcome,exposure,[])\n"
    "                    sub_rows.append(dict(Subgroup=\'age_group\',Value=val,HR=round(hr,3),CI_lo=round(clo,3),CI_hi=round(chi,3),p=fmt_pval(pv),N=n,Events=ev,Covars_used=0))\n"
    "                except Exception: pass\n"
    "    # E-value\n"
    "    if sens_rows:\n"
    "        hr_main=sens_rows[0][\'HR\']; clo_main=sens_rows[0][\'CI_lo\']\n"
    "        ev_pt,ev_ci=evalue_hr(hr_main,clo_main)\n"
    "        print(f\'   E-value: {ev_pt} (CI bound: {ev_ci})\')\n"
    "        print(\'   PMID: 28693043\')\n"
    "        pd.DataFrame([dict(HR=hr_main,CI_lo=clo_main,E_value_point=ev_pt,E_value_CI=ev_ci)]).to_excel(out_dir/\'G6_evalue.xlsx\',index=False)\n"
    "    if sens_rows: pd.DataFrame(sens_rows).to_excel(out_dir/\'G6_sensitivity_ccmi.xlsx\',index=False)\n"
    "    if sub_rows:  pd.DataFrame(sub_rows).to_excel(out_dir/\'G6_subgroup.xlsx\',index=False)\n"
    "    print(\'\\n\u26a0\ufe0f  Can bac si kiem chung. MI that: dung R mice m=20.\')\n"
    "\n"
    "if __name__ == \'__main__\':\n"
    "    main()\n"
)


# SỬA: sensitivity_analysis.py trước đây dùng CHUNG _SENSITIVITY_TEMPLATE
# (Cox/HR, lifelines) cho MỌI design_code — case-control không có trục
# thời gian-đến-biến-cố hợp lệ. Viết template riêng dùng logistic/OR
# (statsmodels), bao gồm cả E-value với xử lý xấp xỉ OR→RR (VanderWeele &
# Ding 2017) khi outcome KHÔNG hiếm — case-control thường có tỷ lệ "ca"
# trong mẫu rất cao (do chủ đích chọn mẫu theo tình trạng bệnh), nên KHÔNG
# thể mặc định coi OR≈RR như với cohort/RCT hiếm biến cố.
_CASE_CONTROL_SENSITIVITY_TEMPLATE = r'''#!/usr/bin/env python3
# sensitivity_analysis.py -- Phan tich do nhay (Case-control)
# De tai: __STUDY__
# Bien  : phoi nhiem=__EXPOSURE__ | ca/chung (outcome)=__OUTCOME__
#
# Noi dung:
#   1. Complete-case vs Multiple Imputation (mean-impute demo)
#   2. Subgroup: CHỈ theo SAP §7 đã khoá (__SUBGROUPS__; ngưỡng tuổi __AGE_CUT__)
#   3. E-value (unmeasured confounding) -- OR, co xap xi OR->RR neu outcome pho bien
#
# Cach dung: python sensitivity_analysis.py --data path/to/data.csv
# Yeu cau: pandas, numpy, statsmodels, scipy
import argparse, warnings
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd
try:
    import statsmodels.api as sm
except ImportError:
    raise SystemExit('pip install statsmodels')
try:
    from scipy import stats
except ImportError:
    raise SystemExit('pip install scipy')


def evalue_or(or_val, ci_lo, outcome_prevalence=None):
    """
    E-value cho Odds Ratio (VanderWeele & Ding 2017, PMID: 28693043).
    Neu outcome PHO BIEN trong mau (case-control thuong nhu vay do chu dich
    chon mau theo tinh trang benh), OR khong xap xi RR tot -- ap dung xap xi
    sqrt(OR) truoc khi tinh E-value (theo khuyen nghi cua chinh bai bao goc).
    outcome_prevalence: ty le "ca" trong QUAN THE NGUON (khong phai trong mau
    case-control da chu dich lay mau) -- neu khong biet, mac dinh gia dinh
    HIEM (< 15%) va CANH BAO ro cho bac si tu xac nhan.
    """
    def _ev(r):
        if r < 1.0:
            r = 1.0 / r
        return r + (r * (r - 1)) ** 0.5
    assume_rare = outcome_prevalence is None or outcome_prevalence < 0.15
    if assume_rare:
        rr_point, rr_ci = or_val, max(ci_lo, 1e-6)
        note = '[CẦN xác nhận] giả định outcome HIẾM trong quần thể nguồn (OR≈RR) -- chưa biết tỷ lệ thật'
    else:
        rr_point, rr_ci = or_val ** 0.5, max(ci_lo, 1e-6) ** 0.5
        note = 'outcome PHỔ BIẾN trong quần thể nguồn -- đã áp xấp xỉ sqrt(OR) trước khi tính E-value'
    return round(_ev(rr_point), 2), round(_ev(rr_ci), 2), note


def fmt_pval(p):
    return '<0.001' if p < 0.001 else f'{p:.3f}'


def _check_sap_db_locked(i_confirm_sap, i_confirm_irb=False):
    # Audit 2026-07-11: script nay chay hoi quy logistic THAT tren du lieu CSV THAT
    # (giong het run_case_control_cli.py) nhung truoc day KHONG co cong nao ca -
    # sao chep dung cung co che ledger_approved da co o CLI template chinh.
    # Va 2026-07-12 (audit toan dien): --i-confirm-* truoc day bo qua CA ledger
    # check -- nay co CHI thay the checkpoint-file, ledger LUON bat buoc.
    import hashlib as _hashlib
    import json as _json
    import re as _re
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC

    def _is_locked(status):
        s = str(status or '').strip().upper()
        if _re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED', s):
            return False
        return bool(_re.match(r'^LOCKED\b', s))

    def _load_cp(gate):
        p = _Path('exports') / '__STUDY__' / f'{gate}_checkpoint.json'
        if p.exists():
            try:
                return _json.loads(p.read_text(encoding='utf-8'))
            except (ValueError, OSError):
                return {}
        return {}

    g2 = _load_cp('G2')
    g5 = _load_cp('G5')
    g2_cp = _is_locked(g2.get('g2_status', g2.get('G2_STATUS')))
    # Va 14/11/2026 (N1): G4 theo TRANG THAI SONG (G4 cham truc tiep PASS_G4_SAP_LOCKED), KHONG doc g4_status
    # (approve_gate khong bao gio ghi). Khong do duoc => chua khoa.
    try:
        g4_song = _GC.g4_quality_contract_satisfied("__STUDY__") is True
    except Exception:
        g4_song = False
    g5_cp = _is_locked(g5.get('g5_status', g5.get('G5_STATUS')))
    g2_ledger = _GC.ledger_approved(
        "G2", "__STUDY__", _Path('exports') / '__STUDY__' / 'G2_A3_ETHICS_PACKAGE___STUDY__.md')
    g4_ledger = _GC.ledger_approved(
        "G4", "__STUDY__", _Path('exports') / '__STUDY__' / 'G4_A5_SAP_FINAL___STUDY__.md')
    g5_ledger = _GC.ledger_approved(
        "G5", "__STUDY__", _Path('exports') / '__STUDY__' / 'G5_checkpoint.json')
    g2_quality = _GC.g2_quality_contract_satisfied(
        g2, _GC.load_study_meta(_Path('exports') / '__STUDY__'),
        study='__STUDY__', out_dir=_Path('exports') / '__STUDY__')
    g2_locked = (g2_cp or i_confirm_irb) and g2_ledger and g2_quality
    g4_locked = (g4_song or i_confirm_sap) and g4_ledger
    g5_quality = _GC.g5_quality_contract_satisfied("__STUDY__")
    g5_locked = (g5_cp or i_confirm_sap) and g5_ledger and g5_quality
    if not g2_locked:
        raise SystemExit('DUNG: G2 (phe duyet dao duc/IRB) chua xac nhan LOCKED bang phe duyet that (chu ky). '
                          '--i-confirm-irb-approved chi thay checkpoint-file, KHONG thay duoc ledger.')
    if not (g4_locked and g5_locked):
        raise SystemExit('DUNG: G4 (SAP) hoac G5 (khoa DB) chua xac nhan LOCKED bang phe duyet that (chu ky). '
                          '--i-confirm-sap-locked chi thay phan cham song G4/checkpoint G5, KHONG thay duoc ledger.')
    if i_confirm_sap and not g4_song:
        print('CANH BAO - GHI DE CO CHU Y (--i-confirm-sap-locked): G4 KHONG duoc xac nhan khoa theo trang thai '
              'song; chay tiep nho chu ky so cai G4 khop bam SAP hien tai.')




def _require_locked_dataset(data_arg: str) -> None:
    """VÁ 2026-07-30 (audit G0-G10, G6-02 — CRITICAL): _check_sap_db_locked() ở trên
    chỉ xác nhận G2/G4/G5 đã LOCKED ở CẤP ĐỀ TÀI — không hề nhìn vào NỘI DUNG file
    truyền qua --data. Sau khi khóa dữ liệu LẦN ĐẦU, ai đó có thể chạy lại script này
    trên CSV bất kỳ (cắt gọt/sửa/thử nhiều tổ hợp) và vẫn 'qua cổng' — đúng
    p-hacking/data dredging mà bất biến 'khóa SAP trước khi xem dữ liệu' được thiết
    kế để ngăn. run_stats_analysis.py (công cụ song song) đã giải đúng vấn đề này
    bằng gate_contract.locked_analysis_dataset_blockers() (đối chiếu sha256 với
    DATA_LOCK_manifest.json) — dùng lại CHÍNH hàm đó ở đây, không viết lại logic."""
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "tools"))
    import gate_contract as _GC
    _blockers, _manifest = _GC.locked_analysis_dataset_blockers("__STUDY__", data_arg)
    if _blockers:
        print("✗ DỪNG: DATA LOCK — --data phải là dataset phân tích ĐÃ KHÓA (không phải "
              "CSV bất kỳ) — chống p-hacking/data dredging sau khi đề tài đã khóa dữ liệu.")
        print(f"   File --data: {data_arg}")
        _locked_rel = _manifest.get("locked_dataset_path") if _manifest else None
        if _locked_rel:
            print(f"   Dataset khóa kỳ vọng: exports/__STUDY__/{_locked_rel}")
        print("   Lý do:")
        for _b in _blockers:
            print(f"   - {_b}")
        print("   Khóa dữ liệu bằng: python tools/lock_analysis_dataset.py --study __STUDY__ "
              "--clean-data <df_clean.csv> --query-log <query_log.csv> --lock-date <YYYY-MM-DD> "
              "--reviewer-role DATA_GOVERNANCE_QA_REVIEWER --reviewer-ref <mã người khoá, không PII> "
              "--sap-version <x.y> --confirm-deidentified --confirm-clean-copy --confirm-no-open-query "
              "--confirm-sap-locked --confirm-dictionary-crf-aligned --confirm-access-control-reviewed "
              "--confirm-backup-restore-tested --confirm-retention-plan --confirm-protocol-deviations-reconciled "
              "--confirm-audit-trail-reviewed (rồi người có thẩm quyền ký G5 bằng approve_gate.py)")
        _sys.exit(1)
    print("✓ DATA LOCK: --data khớp dataset đã khóa (checksum xác nhận).")


def run_logistic_sub(df, outcome, exposure, avail):
    cols = [outcome, exposure] + avail
    df2 = df[[c for c in cols if c in df.columns]].dropna().astype(float)
    X = sm.add_constant(df2[[exposure] + avail])
    model = sm.Logit(df2[outcome], X).fit(disp=0)
    coef = model.params[exposure]
    se = model.bse[exposure]
    or_ = float(np.exp(coef))
    clo = float(np.exp(coef - 1.96 * se))
    chi = float(np.exp(coef + 1.96 * se))
    pv = float(model.pvalues[exposure])
    return or_, clo, chi, pv, len(df2), int(df2[outcome].sum())


def pick_subgroup_covars(sub, outcome, avail, exclude=None):
    # Gioi han covariates theo events-per-variable (EPV>=8) de tranh
    # non-convergence khi co mau con nho hon nhieu so voi mo hinh chinh.
    events = int(sub[outcome].sum())
    max_n = max(1, events // 8)
    pool = [c for c in avail if c != exclude]
    return pool[:max_n]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--exposure', default='__EXPOSURE__')
    parser.add_argument('--outcome', default='__OUTCOME__')
    parser.add_argument('--covariates', default='__COVARS_DEFAULT__')
    parser.add_argument('--outcome-prevalence', type=float, default=None,
                         help='Ty le ca trong QUAN THE NGUON (khong phai trong mau) -- de tinh E-value dung neu outcome pho bien')
    parser.add_argument('--output-dir', default='exports/__STUDY__/06_ket_qua')
    parser.add_argument('--i-confirm-sap-locked', action='store_true')
    parser.add_argument('--i-confirm-irb-approved', action='store_true')
    args = parser.parse_args()
    _check_sap_db_locked(args.i_confirm_sap_locked, args.i_confirm_irb_approved)
    _require_locked_dataset(args.data)
    exposure = args.exposure
    outcome = args.outcome
    covariates = [c.strip() for c in args.covariates.split(',') if c.strip()]
    out_dir = __import__('pathlib').Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.data, low_memory=False)
    avail = [c for c in covariates if c in df.columns]
    sens_rows = []
    # Complete-case
    try:
        or_, clo, chi, pv, n, ev = run_logistic_sub(df, outcome, exposure, avail)
        sens_rows.append(dict(method='Complete-case', OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev))
        print(f'   CC: OR={or_:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)}')
    except Exception as e:
        print(f'   CC loi: {e}')
    # MI demo
    try:
        cols2 = [outcome, exposure] + avail
        df2 = df[[c for c in cols2 if c in df.columns]].copy()
        for col in avail:
            if df2[col].isna().any():
                uq = df2[col].dropna().unique()
                fill = df2[col].mode()[0] if set(uq).issubset({0, 1, 2, 3, 4, 5}) else df2[col].mean()
                df2[col] = df2[col].fillna(fill)
        df2 = df2.dropna()
        or_, clo, chi, pv, n, ev = run_logistic_sub(df2, outcome, exposure, avail)
        sens_rows.append(dict(method='Dien trung binh/mode (KHONG phai MI; MI that: R mice m=20)', OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev))
        print(f'   MI: OR={or_:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)}')
    except Exception as e:
        print(f'   MI loi: {e}')
    # Subgroup
    sub_rows = []
    for sg in __SUBGROUPS__:  # nhóm con CHỈ theo SAP §7 đã khoá
        if sg not in df.columns:
            continue
        for val in sorted(df[sg].dropna().unique()):
            sub = df[df[sg] == val][[c for c in [outcome, exposure] + avail if c in df.columns]].dropna()
            if len(sub) < 20 or sub[outcome].sum() < 5:
                continue
            sub_covars = pick_subgroup_covars(sub, outcome, avail, exclude=sg)
            try:
                or_, clo, chi, pv, n, ev = run_logistic_sub(sub, outcome, exposure, sub_covars)
                sub_rows.append(dict(Subgroup=sg, Value=str(val), OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev, Covars_used=len(sub_covars)))
                print(f'   {sg}={val}: OR={or_:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)} [adj {len(sub_covars)} bien]')
            except Exception:
                try:
                    or_, clo, chi, pv, n, ev = run_logistic_sub(sub, outcome, exposure, [])
                    sub_rows.append(dict(Subgroup=sg, Value=str(val), OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev, Covars_used=0))
                    print(f'   {sg}={val}: OR tho={or_:.2f} ({clo:.2f}-{chi:.2f}), p={fmt_pval(pv)} [khong hoi tu voi covariates, dung mo hinh tho]')
                except Exception as e2:
                    print(f'   {sg}={val} loi: {e2}')
    AGE_CUT = __AGE_CUT__  # ngưỡng tuổi theo SAP §7 (None = SAP không định trước)
    if AGE_CUT is not None and 'age' in df.columns:
        df['_ag'] = df['age'].apply(lambda x: f'age>={AGE_CUT}' if x >= AGE_CUT else f'age<{AGE_CUT}')
        for val in [f'age<{AGE_CUT}', f'age>={AGE_CUT}']:
            sub = df[df['_ag'] == val][[c for c in [outcome, exposure] + avail if c in df.columns]].dropna()
            if len(sub) < 20 or sub[outcome].sum() < 5:
                continue
            sub_covars = pick_subgroup_covars(sub, outcome, avail, exclude='age')
            try:
                or_, clo, chi, pv, n, ev = run_logistic_sub(sub, outcome, exposure, sub_covars)
                sub_rows.append(dict(Subgroup='age_group', Value=val, OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev, Covars_used=len(sub_covars)))
            except Exception:
                try:
                    or_, clo, chi, pv, n, ev = run_logistic_sub(sub, outcome, exposure, [])
                    sub_rows.append(dict(Subgroup='age_group', Value=val, OR=round(or_, 3), CI_lo=round(clo, 3), CI_hi=round(chi, 3), p=fmt_pval(pv), N=n, Ca=ev, Covars_used=0))
                except Exception:
                    pass
    # E-value
    if sens_rows:
        or_main = sens_rows[0]['OR']
        clo_main = sens_rows[0]['CI_lo']
        ev_pt, ev_ci, ev_note = evalue_or(or_main, clo_main, args.outcome_prevalence)
        print(f'   E-value: {ev_pt} (CI bound: {ev_ci})')
        print(f'   {ev_note}')
        print('   PMID: 28693043')
        pd.DataFrame([dict(OR=or_main, CI_lo=clo_main, E_value_point=ev_pt, E_value_CI=ev_ci, Note=ev_note)]).to_excel(out_dir / 'G6_evalue.xlsx', index=False)
    if sens_rows:
        pd.DataFrame(sens_rows).to_excel(out_dir / 'G6_sensitivity_ccmi.xlsx', index=False)
    if sub_rows:
        pd.DataFrame(sub_rows).to_excel(out_dir / 'G6_subgroup.xlsx', index=False)
    print('\n⚠️  Cần bác sĩ kiểm chứng. MI thật: dùng R mice m=20.')
    print('⚠️  Nếu case-control CÓ bắt cặp (matched), cần thống kê viên chạy')
    print('    lại bằng conditional logistic regression (không phải bảng này).')


if __name__ == '__main__':
    main()
'''


def make_sensitivity_analysis(v: dict, study: str, design_code: str = "cohort", effect_type: str = "HR") -> str:
    """
    Sinh sensitivity_analysis.py — dung raw template + .replace().
    SỬA: trước đây dùng CHUNG _SENSITIVITY_TEMPLATE (Cox/HR) cho MỌI
    design_code — case-control sai phương pháp thống kê hoàn toàn. Nay tách
    riêng _CASE_CONTROL_SENSITIVITY_TEMPLATE (logistic/OR + E-value đã xử lý
    xấp xỉ OR→RR khi outcome không hiếm).
    05/12/2026: phân tích đặc thù theo SAP §4 (ITS, trước–sau ghép cặp) ⇒ dẫn đường; độ nhạy theo SAP §9 do
    chay_sap_g6 chạy (đặc tả G6_DAC_TA_SAP.json).
    """
    if _dac_thu(v):
        return _make_py_dan_duong(v, study, design_code, "sensitivity_analysis.py", _dac_thu(v))
    exposure       = v["exposure"]
    outcome        = v["outcome"]
    time_col       = v["time_col"]
    covars         = v["covariates"]
    covars_default = ",".join(covars) if covars else "age,sex,dm,htn"
    # VÁ 04/10/2026 (soát từng cổng, G6-03): nhóm con + ngưỡng tuổi CHỈ theo SAP §7 đã khoá — bản cũ cứng
    # sex/dm/htn + tuổi ≥ 70 (ngưỡng không lấy từ SAP), ghi G6_subgroup.xlsx không nhãn thăm dò. SAP §7 trống ⇒ []/None.
    nhom_con = repr([str(x) for x in (v.get("nhom_con_sap") or [])])
    nguong_tuoi = repr(v.get("nguong_tuoi_sap"))
    if design_code in _WRONG_METHOD_DESIGNS:
        # F14 (16/10/2026): khuôn độ nhạy là Cox/HR + E-value theo HR — thiết kế không có thời gian-đến-biến-cố chỉ
        # nhận tệp dẫn đường; phân tích độ nhạy theo SAP nằm ở 03_analysis.R (và nhánh OLS nhạy cảm của run_stats).
        return _make_py_dan_duong(v, study, design_code, "sensitivity_analysis.py")
    if design_code == "case_control":
        return (
            _CASE_CONTROL_SENSITIVITY_TEMPLATE
            .replace("__SUBGROUPS__",      nhom_con)
            .replace("__AGE_CUT__",        nguong_tuoi)
            .replace("__STUDY__",          study)
            .replace("__EXPOSURE__",       exposure)
            .replace("__OUTCOME__",        outcome)
            .replace("__COVARS_DEFAULT__", covars_default)
        )
    code = (
        _SENSITIVITY_TEMPLATE
        .replace("__SUBGROUPS__",      nhom_con)
        .replace("__AGE_CUT__",        nguong_tuoi)
        .replace("__STUDY__",          study)
        .replace("__EXPOSURE__",       exposure)
        .replace("__OUTCOME__",        _cot_bien_co(v))  # 06/12/2026: khuôn Cox — cột biến cố
        .replace("__TIME__",           time_col)
        .replace("__COVARS_DEFAULT__", covars_default)
    )
    # THÊM 2026-07-20 (vòng lặp kiểm tra-hoàn thiện): cùng lớp lỗi vừa vá ở
    # make_run_analysis_cli() — _SENSITIVITY_TEMPLATE cũng là Cox/HR
    # (lifelines.CoxPHFitter), sai phương pháp cho 5 design_code này. Dùng
    # đúng mẫu cảnh báo nổi bật đã có, chưa viết template riêng cho từng thiết kế.
    # SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2): _WRONG_METHOD_DESIGNS
    # hoist lên module-level (xem đầu file, gần make_r01_cleaning) — trước đây
    # định nghĩa LẶP LẠI y hệt ở đây và make_run_analysis_cli().
    if effect_type in _KET_CUC_NHI_PHAN and design_code in ("rct", "cohort"):
        code = _insert_warning_after_shebang(code, (
            f"# ⚠️  [CẦN CHÚ Ý — KẾT CỤC NHỊ PHÂN (effect_type={effect_type})]\n"
            "# Template độ nhạy này dùng Cox/HR — SAI cho kết cục nhị phân; thống kê viên dựng\n"
            "# độ nhạy theo cùng thước đo của 03_analysis.R (RR/OR/hiệu nguy cơ) trước khi dùng.\n\n"))
    if design_code in _WRONG_METHOD_DESIGNS:
        warn = (
            f"# ⚠️  [CẦN CHÚ Ý — THIẾT KẾ {design_code.upper()}]\n"
            "# Template phân tích độ nhạy này dùng Cox/HR (E-value theo HR) — KHÔNG\n"
            "# đúng phương pháp cho thiết kế này. Cần thống kê viên thiết kế phân\n"
            "# tích độ nhạy phù hợp (vd E-value theo OR cho cross_sectional/\n"
            "# diagnostic, leave-one-out cho sr_ma) trước khi dùng script này.\n\n"
        )
        code = _insert_warning_after_shebang(code, warn)
    return code


# ─────────────────────────────────────────────
# BẢNG KẾT QUẢ DỰ KIẾN THEO THIẾT KẾ
# ─────────────────────────────────────────────

TABLE_SHELLS = {
    "rct": [
        ("Bảng 1 — Đặc điểm nền", [
            ("Biến", "Can thiệp (N=…)", "Chứng (N=…)", "SMD"),
            ("Tuổi (năm), TB±SD", "…", "…", "…"),
            ("Giới nữ, n (%)", "…", "…", "…"),
        ]),
        ("Bảng 2 — Kết cục chính (ITT)", [
            ("Phân tích", "Ước lượng", "95%CI", "p"),
            ("RR/OR thô", "…", "…", "…"),
            ("RR/OR hiệu chỉnh", "…", "…", "…"),
        ]),
    ],
    "cohort": [
        ("Bảng 1 — Đặc điểm nền (tên biến thật từ REDCap — xem scripts/02_tables.R)", [
            ("Biến", "Phơi nhiễm+ (N=…)", "Phơi nhiễm- (N=…)", "SMD / p"),
            ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("Giới nữ, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("ĐTĐ, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("THA, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ]),
        ("Bảng 2 — Kết cục chính (Cox regression)", [
            ("Phân tích", "HR", "95%CI Lower", "95%CI Upper", "p"),
            ("Thô (univariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
            ("Hiệu chỉnh (multivariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
            ("Complete-case sensitivity", "[chạy sensitivity.py]", "[chạy]", "[chạy]", "[chạy]"),
            ("MI (R mice m=20)", "[chạy 03_analysis.R §MI]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Phân tích độ nhạy", [
            ("Phương pháp", "HR (95%CI)", "p", "Ghi chú"),
            ("Complete-case", "[sensitivity.py]", "[chạy]", "Hàng không thiếu"),
            ("MI (demo Python)", "[sensitivity.py]", "[chạy]", "Dùng R mice m=20 cho thật"),
            ("E-value", "[sensitivity.py]", "—", "Min confounding để xóa kết quả"),
        ]),
        ("Bảng 4 — Phân tích nhóm con", [
            ("Nhóm", "HR (95%CI)", "p", "N", "Biến cố"),
            ("[sensitivity.py → G6_subgroup.xlsx]", "[chạy]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
    ],
    # SỬA: trước đây design_code không khớp "rct"/"cohort" (vd diagnostic,
    # cross_sectional, case_control, sr_ma) âm thầm dùng TABLE_SHELLS["cohort"]
    # (bảng Cox regression HR) — với thiết kế chẩn đoán, bảng kết quả nói
    # "Phân tích chính: ROC/AUC" nhưng bảng lại hiện cột "HR/95%CI" mâu thuẫn
    # nội tại, guardrail vẫn PASS. Thêm bảng đúng cho từng thiết kế.
    "cross_sectional": [
        ("Bảng 1 — Đặc điểm nền", [
            ("Biến", "Phơi nhiễm+ (N=…)", "Phơi nhiễm- (N=…)", "SMD / p"),
            ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("Giới nữ, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ]),
        ("Bảng 2 — Kết cục chính (Logistic regression)", [
            ("Phân tích", "OR", "95%CI Lower", "95%CI Upper", "p"),
            ("Thô (univariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
            ("Hiệu chỉnh (multivariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
    ],
    "case_control": [
        ("Bảng 1 — Đặc điểm nền (Ca/Chứng)", [
            ("Biến", "Ca (N=…)", "Chứng (N=…)", "p"),
            ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("Giới nữ, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ]),
        ("Bảng 2 — Phơi nhiễm liên quan (Conditional logistic)", [
            ("Phân tích", "OR", "95%CI Lower", "95%CI Upper", "p"),
            ("Thô (univariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
            ("Hiệu chỉnh (multivariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
    ],
    "diagnostic": [
        ("Bảng 1 — Đặc điểm nền", [
            ("Biến", "Bệnh (+) (N=…)", "Bệnh (-) (N=…)", "p"),
            ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ]),
        ("Bảng 2 — Độ chính xác chẩn đoán (ROC/AUC)", [
            ("Chỉ số", "Giá trị", "95%CI", "Ghi chú"),
            ("AUC", "[chạy pROC]", "[chạy]", "Hanley-McNeil hoặc DeLong"),
            ("Độ nhạy (Se)", "[chạy]", "[chạy]", "Tại ngưỡng tối ưu (Youden)"),
            ("Độ đặc hiệu (Sp)", "[chạy]", "[chạy]", ""),
            ("PPV / NPV", "[chạy]", "[chạy]", "Phụ thuộc tỷ lệ hiện mắc"),
        ]),
        ("Bảng 3 — Decision Curve Analysis", [
            ("Ngưỡng xác suất", "Net benefit (model)", "Net benefit (treat-all)", "Net benefit (treat-none)"),
            ("[chạy dcurves::dca]", "[chạy]", "[chạy]", "0"),
        ]),
    ],
    "sr_ma": [
        ("Bảng 1 — Đặc điểm nghiên cứu đưa vào", [
            ("Nghiên cứu", "Năm", "Thiết kế", "N", "Hiệu ứng (95%CI)"),
            ("[trích xuất từ REDCap Extraction]", "…", "…", "…", "…"),
        ]),
        ("Bảng 2 — Kết quả gộp (Random-effects)", [
            ("Chỉ số", "Giá trị", "95%CI", "Ghi chú"),
            ("Pooled effect", "[chạy meta::metagen]", "[chạy]", ""),
            ("I² (heterogeneity)", "[chạy]", "—", ""),
            ("Egger's test (publication bias)", "[chạy meta::metabias]", "—", "p < 0,10 → nghi ngờ"),
        ]),
    ],
    # THÊM 2026-07-17 (round audit gate — tiếp nối vòng 5): "prediction" (mô
    # hình tiên lượng/TRIPOD+AI) trước đây KHÔNG có bảng riêng — rơi vào
    # fallback generic 1 dòng "[CẦN] chưa có mẫu bảng cho thiết kế". Bảng 2/3
    # dưới đây theo đúng bộ chỉ số TRIPOD+AI mục 23a (discrimination/
    # calibration) — chỉ là KHUNG TIÊU ĐỀ CỘT (giống mọi design khác ở trên),
    # KHÔNG có công thức/số liệu nào được tính sẵn.
    "prediction": [
        ("Bảng 1 — Đặc điểm quần thể phát triển/đánh giá mô hình", [
            ("Biến", "Phát triển (N=…)", "Đánh giá (N=…)", "p"),
            ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
            ("Tỷ lệ biến cố/kết cục, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ]),
        ("Bảng 2 — Hiệu năng phân biệt (Discrimination)", [
            ("Chỉ số", "Giá trị", "95%CI", "Ghi chú"),
            ("C-statistic / AUC", "[chạy]", "[chạy]", "Apparent + internal validation (bootstrap)"),
            ("R² (Cox-Snell / Nagelkerke)", "[chạy]", "[chạy]", ""),
        ]),
        ("Bảng 3 — Hiệu chỉnh & lợi ích lâm sàng (Calibration & DCA)", [
            ("Chỉ số", "Giá trị", "95%CI", "Ghi chú"),
            ("Calibration slope", "[chạy]", "[chạy]", "Lý tưởng = 1"),
            ("Calibration-in-the-large", "[chạy]", "[chạy]", "Lý tưởng = 0"),
            ("Brier score", "[chạy]", "—", ""),
            ("Decision Curve Analysis", "[chạy dcurves::dca]", "—", "Net benefit vs treat-all/treat-none"),
        ]),
    ],
    # THÊM 2026-07-23 (vòng lặp kiểm tra-hoàn thiện vòng 11): "qualitative" là
    # thiết kế chuẩn thứ 8 duy nhất còn thiếu bảng riêng — trước đây rơi vào
    # fallback generic 1 dòng "[CẦN] chưa có mẫu bảng cho thiết kế" dù pipeline
    # G0-G10 đã có nhánh định tính đầy đủ từ vòng trước (task #21). Bảng dưới
    # theo đúng cấu trúc báo cáo định tính chuẩn (đặc điểm người tham gia +
    # bão hòa dữ liệu, rồi chủ đề kèm trích dẫn minh họa) — chỉ KHUNG TIÊU ĐỀ
    # CỘT, không có nội dung/trích dẫn nào được bịa sẵn.
    "qualitative": [
        ("Bảng 1 — Đặc điểm người tham gia & bão hòa dữ liệu", [
            ("Biến", "Giá trị", "Ghi chú"),
            ("Số người tham gia (N)", "…", "Đến khi bão hòa dữ liệu"),
            ("Tuổi (năm), TB±SD hoặc khoảng", "…", ""),
            ("Giới nữ, n (%)", "…", ""),
            ("Phương pháp lấy mẫu", "…", "Có chủ đích/lý thuyết"),
            ("Tiêu chí dừng thu thập", "…", "Bão hòa chủ đề — ghi rõ căn cứ"),
        ]),
        ("Bảng 2 — Chủ đề & trích dẫn minh họa (Thematic Analysis)", [
            ("Chủ đề chính", "Chủ đề phụ", "Trích dẫn minh họa (ẩn danh)", "Số người tham gia nhắc đến"),
            ("[CẦN — mã hóa từ dữ liệu thật]", "…", "[CẦN — KHÔNG bịa trích dẫn]", "…"),
        ]),
    ],
}


# THÊM 2026-09-01: bảng shell riêng cho cross-sectional KẾT CỤC THỨ BẬC —
# không đè key "cross_sectional" trong TABLE_SHELLS (bản nhị phân vẫn là mặc
# định khi SAP không khai mô hình thứ bậc); generate_artifact() chọn bộ này
# khi v["outcome_ordinal"] bật, cùng nhánh với _r03_cross_ordinal_with_vars
# để bảng kết quả và script không nói hai thứ khác nhau.
#: 04/12/2026: chuỗi thời gian ngắt quãng (SAP §4 họ «its») — bảng theo hồi quy phân đoạn, không phải Cox/HR.
TABLE_SHELLS_ITS = [
    ("Bảng 1 — Mô tả chuỗi theo giai đoạn (scripts/02_tables.R)", [
        ("Giai đoạn", "Số thời điểm", "Kết cục TB±SD", "Min–max"),
        ("Trước can thiệp", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
        ("Sau can thiệp", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
    ]),
    ("Bảng 2 — Hồi quy phân đoạn, sai số AR(1), REML, bậc tự do Satterthwaite (SAP §4)", [
        ("Tham số", "Ước lượng", "95%CI", "p"),
        ("Độ dốc trước can thiệp (β1)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
        ("Thay đổi mức (β2)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
        ("Thay đổi độ dốc (β3)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
        ("Tự tương quan bậc 1 (ρ)", "[chạy 03_analysis.R]", "—", "—"),
    ]),
]

def _bang_truoc_sau(kieu: Optional[str]) -> list:
    """05/12/2026 (M7 bước 3): bảng khung A7 của trước–sau ghép cặp — cùng phân tích với 03_analysis.R thật."""
    b1 = ("Bảng 1 — Đặc điểm lúc vào, một nhóm (scripts/02_tables.R)", [
        ("Biến", "Toàn bộ người tham gia", "Đủ hai lần đo", "Mất dấu"),
        ("[biến Bảng 1 theo ma trận]", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
    ])
    if kieu == "nhi_phan":
        return [b1, ("Bảng 2 — Trước–sau ghép cặp: bảng cặp, McNemar, hiệu tỷ lệ + KTC 95% Newcombe (SAP §4)", [
            ("Trước \\ Sau", "Sau = 1", "Sau = 0", "Tổng"),
            ("Trước = 1", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("Trước = 0", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("Hiệu tỷ lệ sau − trước (95%CI) · p McNemar", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
        ])]
    return [b1, ("Bảng 2 — Trước–sau ghép cặp: t ghép cặp trên hiệu sau − trước (SAP §4)", [
        ("Lần đo", "TB ± ĐLC", "Hiệu sau − trước (95%CI)", "p"),
        ("Trước", "[chạy 03_analysis.R]", "—", "—"),
        ("Sau", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
    ])]


TABLE_SHELLS_CROSS_ORDINAL = [
    ("Bảng 1 — Đặc điểm nền", [
        ("Biến", "Phơi nhiễm+ (N=[CẦN])", "Phơi nhiễm- (N=[CẦN])", "SMD / p"),
        ("Tuổi (năm), TB±SD", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
        ("Giới nữ, n (%)", "[chạy 02_tables.R]", "[chạy 02_tables.R]", "[chạy]"),
    ]),
    ("Bảng 2 — Kết cục chính (Proportional odds — cOR)", [
        ("Phân tích", "cOR", "95%CI Lower", "95%CI Upper", "p"),
        ("Thô (univariable)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
        ("Hiệu chỉnh (multivariable, forced-in)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]", "[chạy]"),
        ("SE robust theo cụm (hoặc clmm nếu < 15 cụm)", "[chạy 03_analysis.R §2]", "[chạy]", "[chạy]", "[chạy]"),
    ]),
    ("Bảng 3 — Giả định & độ nhạy (SAP §5/§9)", [
        ("Phương pháp", "Ước lượng (95%CI)", "p", "Ghi chú"),
        ("Brant test (proportional odds)", "—", "[chạy 03_analysis.R §3]", "Vi phạm → partial PO theo biến"),
        ("Tuyến tính (kết cục coi liên tục, HC3)", "[chạy §6a]", "[chạy]", "Song song, không chi phối kết luận"),
        ("Loại phiếu hỗ trợ ghi (tự điền thuần)", "[chạy §6b]", "[chạy]", "So chiều + độ lớn cOR"),
        ("Gộp nhị phân (≥ ngưỡng SAP §9)", "[chạy §6c]", "[chạy]", "CHỈ khi đủ ≥ 10 biến cố/tham số"),
    ]),
]


# ─────────────────────────────────────────────
# HÀM TIỆN ÍCH
# ─────────────────────────────────────────────

def load_cp(path):
    """Đọc file JSON checkpoint."""
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardrail(artifact: str, all_scripts_text: str) -> tuple:
    """
    Kiểm tra guardrail 2 lớp:
    Lớp 1 LIÊM CHÍNH: R1–R7
    Lớp 2 sơ bộ: không hardcode kết quả thống kê
    """
    errors, warnings_list = [], []

    # R1 — Không hardcode kết quả
    hardcoded = re.search(
        r'(?:HR|OR|RR|AUC|β)\s*=\s*\d+\.\d+\s*,?\s*95%CI\s*[:\(]\s*\d+\.\d+',
        all_scripts_text
    )
    if hardcoded:
        errors.append("R1 🔴 Có thể có kết quả hardcoded trong scripts")
    else:
        warnings_list.append("R1 ✅ Scripts không hardcode kết quả")

    # R2 — Không PII
    pii_pattern = re.search(
        r'(?:CMND|CCCD)\s*\d{9,12}|0[89]\d{8}\b|\b\d{12}\b',
        artifact, re.I
    )
    if pii_pattern:
        errors.append("R2 🔴 Phát hiện mẫu PII")
    else:
        warnings_list.append("R2 ✅ Không PII")

    # R3 — Không tự claim LOCKED
    if "G6_STATUS: LOCKED" in artifact or "APPROVED_BY_SYSTEM" in artifact:
        errors.append("R3 🔴 Không tự gán LOCKED/APPROVED")
    else:
        warnings_list.append("R3 ✅ Không tự claim LOCKED")

    # R4 — Có nhãn DRAFT / skeleton
    draft_n = artifact.count("DRAFT") + artifact.count("skeleton") + artifact.count("chờ dữ liệu")
    if draft_n >= 2:
        warnings_list.append(f"R4 ✅ Nhãn DRAFT đủ ({draft_n} lần)")
    else:
        errors.append(f"R4 🔴 Thiếu nhãn DRAFT ({draft_n} lần)")

    # R5 — [CẦN...] hoặc uncomment placeholders
    can_n = len(re.findall(r'\[CẦN|# uncomment|\\[chạy\\]|chạy R', artifact + all_scripts_text))
    # 22/11/2026: dòng mô hình chính nay THI HÀNH trên dataset khoá có kiểm sha256 (không còn «uncomment» chờ người) —
    # khi đó chỉ cần ≥ 1 nhãn [CẦN …] (xác nhận của thống kê viên), không đòi đủ 5 lời nhắc bật dòng.
    thi_hanh_khoa = bool(re.search(r'^stopifnot\(identical\(attr\((?:df|extracted), "sha256_khoa"\), LOCKED_SHA\)\)',
                                   all_scripts_text, re.M))
    if can_n >= 5 or (thi_hanh_khoa and can_n >= 1):
        warnings_list.append(f"R5 ✅ {can_n} placeholder đủ" + (" — mô hình thi hành trên dữ liệu khoá" if
                                                                 thi_hanh_khoa else ""))
    else:
        errors.append(f"R5 🔴 Quá ít placeholder ({can_n})")

    # R6 — CI patterns
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G6-01 — CRITICAL): CẢ HAI nhánh
    # if/else trước đây chỉ warnings_list.append(...) — không nhánh nào chạm
    # errors, nên R6 về mặt CẤU TRÚC không thể tạo lỗi bất kể ci_n bằng bao
    # nhiêu (kể cả ci_n=0). Đây là lỗi mã nguồn thật (khác R4/R5/R7 vốn chỉ
    # yếu tín hiệu do boilerplate luôn in cứng) — sửa để nhánh else thật sự
    # errors.append khi thiếu hẳn yêu cầu báo khoảng tin cậy trong scripts.
    ci_n = len(re.findall(r'95%CI|conf\.int|conf_int|ci_lo|CI_lo|lower 95%', artifact + all_scripts_text))
    # SỬA 16/10/2026 (F14): định tính KHÔNG có suy luận thống kê ⇒ không có khoảng tin cậy để đòi. Trước đây R6 qua
    # được chỉ nhờ khuôn Cox của CLI (nay là tệp dẫn đường); thiết kế đọc từ dòng cấu trúc «**Thiết kế:**» của A7.
    if re.search(r"^\*\*Thiết kế:\*\*\s*qualitative\b", artifact, re.MULTILINE):
        warnings_list.append("R6 ⚪ không áp dụng — thiết kế định tính không có suy luận thống kê (COREQ/SRQR)")
    # 16/12/2026 (loại 3/23 — báo cáo ca): MỘT người bệnh ⇒ không có khoảng tin cậy hay kiểm định (Murad 2018, PMID
    # 29420178); nhận từ dòng «**Phân tích chính:**» do _dac_thu sinh (nhãn «báo cáo ca lâm sàng — …»).
    # 16/12/2026 (loại 4/23 — đồng thuận Delphi): hội đồng chọn có chủ đích ⇒ tổng hợp mô tả điểm chấm, không có khoảng
    # tin cậy hay kiểm định (ACCORD 2024, PMID 38261576); nhận từ dòng «**Phân tích chính:**» do _dac_thu sinh.
    elif re.search(r"^\*\*Phân tích chính:\*\*\s*Đồng thuận chuyên gia Delphi —", artifact, re.MULTILINE):
        warnings_list.append("R6 ⚪ không áp dụng — đồng thuận chuyên gia Delphi tổng hợp mô tả điểm chấm của hội đồng "
                             "chọn có chủ đích, không có suy luận thống kê (ACCORD 2024)")
    elif re.search(r"^\*\*Phân tích chính:\*\*\s*Báo cáo ca lâm sàng —", artifact, re.MULTILINE):
        warnings_list.append("R6 ⚪ không áp dụng — báo cáo ca lâm sàng một người bệnh, không có suy luận thống kê "
                             "(CARE 2013; Murad 2018)")
    elif ci_n >= 3:
        warnings_list.append(f"R6 ✅ {ci_n} lần yêu cầu 95%CI")
    else:
        errors.append(f"R6 🔴 Thiếu yêu cầu báo cáo 95%CI trong artifact/scripts ({ci_n} lần, cần ≥ 3)")

    # R7 — Disclaimer
    # SỬA 2026-07-31 (audit tautology vòng 2): generate_artifact() luôn
    # append dòng disclaimer này VÔ ĐIỀU KIỆN vào cuối artifact — không phụ
    # thuộc design_code/topic/study/effect_type/g4_status/covariates (đã
    # xác nhận thực nghiệm 4 tổ hợp input rất khác nhau, kể cả 'qualitative'
    # có cấu trúc hoàn toàn khác 'cohort', đều PASS như nhau). Không có
    # ground truth nào trong hệ thống để so khớp "nội dung đã thật sự được
    # bác sĩ kiểm chứng khoa học chưa" — hành động đó xảy ra SAU khi artifact
    # sinh ra. R7 chỉ có giá trị hẹp: bắt tampering/truncation (xóa dòng
    # disclaimer khỏi file .md đã lưu) — cùng khuôn R7 đã đóng ở
    # G0/G1/G2/G3/G8/G9 trong đợt audit này.
    if "Cần bác sĩ kiểm chứng" in artifact:
        warnings_list.append("R7 ✅ Có disclaimer")
    else:
        errors.append("R7 🔴 Thiếu disclaimer 'Cần bác sĩ kiểm chứng'")

    return errors, warnings_list


def write_docx(artifact: str, path: Path) -> bool:
    """Xuất Word của artifact G6 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        XDC.xuat_word(artifact, Path(path))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return False


def render_table_shell(table_name, rows):
    """Render bảng kết quả Markdown."""
    lines = [f"\n**{table_name}:**"]
    if not rows:
        return "\n".join(lines)
    header = rows[0]
    sep = "|".join(["---"] * len(header))
    lines.append("| " + " | ".join(header) + " |")
    lines.append("| " + sep + " |")
    for row in rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _is_locked(status) -> bool:
    """
    Kiểm tra trạng thái đã LOCKED một cách CHÍNH XÁC.
    SỬA: "LOCKED" in status.upper() là substring match — khớp NHẦM với
    "UNLOCKED", "CHƯA LOCKED", "KHÔNG LOCKED" (chuỗi phủ định vẫn chứa
    "LOCKED" như substring). Nay chỉ coi là locked khi status bắt đầu bằng
    đúng từ LOCKED và KHÔNG có tiền tố phủ định.
    """
    s = str(status or "").strip().upper()
    if re.search(r'(UN|CH[ƯU]A|KH[ÔO]NG|NOT)\s*LOCKED', s):
        return False
    return bool(re.match(r'^LOCKED\b', s))


# SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện HIGH): PHẦN 3/
# 5/6 của generate_artifact() (dòng "03_analysis.R | Cox + KM + MI...", checklist
# "cox.zph()"/"E-value"/"KM curve", tiêu chí "Cox kết quả HR...") trước đây là
# text TĨNH, không rẽ nhánh theo design_code — khác hẳn TABLE_SHELLS/analysis_
# name_map/03_analysis.R (đã vá đúng theo thiết kế ở các vòng trước). Với 6/8
# thiết kế KHÔNG dùng Cox (case_control/cross_sectional dùng logistic, diagnostic
# dùng ROC, prediction dùng mô hình đa biến TRIPOD+AI, sr_ma dùng meta-analysis
# study-level, qualitative không có mô hình suy diễn), bác sĩ vẫn nhận artifact
# yêu cầu kiểm cox.zph()/điền HR — mâu thuẫn trực tiếp với 03_analysis.R thật.
def _is_cox_like(design_code, effect_type):
    # VÁ 04/10/2026 (G6-04): kết cục nhị phân (RR/OR/ARR%) không phải Cox — cùng cờ với R_ANALYSIS_MAP_FUNC.
    return design_code in ("rct", "cohort") and effect_type != "MD" and effect_type not in _KET_CUC_NHI_PHAN


_SCRIPT03_INFO = {
    "cross_sectional": ("Logistic/Linear regression + MI (m=20)", "stats, mice, gtsummary"),
    # 23/11/2026: bệnh–chứng chọn theo họ SAP §4 ở _mo_ta_benh_chung (dòng này chỉ là mặc định không điều kiện)
    "case_control":    ("Hồi quy logistic KHÔNG điều kiện (glm binomial) + MI (m=20)", "stats, mice"),
    "diagnostic":      ("ROC/AUC + Se-Sp (Youden) + CI bootstrap + Calibration", "pROC"),
    "sr_ma":           ("Random/fixed-effects meta-analysis (forest/funnel/Egger)", "meta"),
    "prediction":      ("Mô hình đa biến + shrinkage + internal validation + DCA (báo cáo theo TRIPOD+AI)",
                        "rms, glmnet, dcurves"),
    "qualitative":     ("Mã hóa chủ đề (thematic analysis) — KHÔNG mô hình thống kê suy diễn",
                        "N/A (QDA thủ công/NVivo/ATLAS.ti)"),
}


def _bang_do_lap(v: dict) -> list:
    """06/12/2026 (G6 phương án b): bảng khung A7 của đo lặp — cùng phân tích với 03_analysis.R thật."""
    nh = v.get("exposure") or "nhóm"
    moc = ", ".join(f"{t:g}" for t in v.get("moc_lan_do") or [])
    return [
        (f"Bảng 1 — Đặc điểm nền theo {nh} (scripts/02_tables.R)", [
            ("Biến", "Nhóm 1", "Nhóm 0", "SMD"),
            ("[lần đo nền + biến mô tả theo ma trận]", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
        ]),
        (f"Bảng 2 — Kết cục theo thời điểm đo ({moc}) và nhóm: n, TB ± ĐLC (mô tả, không kiểm định từng thời điểm)", [
            ("Thời điểm", "Nhóm 1: n · TB ± ĐLC", "Nhóm 0: n · TB ± ĐLC", "—"),
            ("[mỗi thời điểm một dòng]", "[chạy chay_sap_g6]", "[chạy]", "—"),
        ]),
        ("Bảng 3 — Mô hình hỗn hợp tuyến tính (SAP §4): hiệu độ dốc nhóm × thời gian + KTC 95% Satterthwaite", [
            ("Số hạng", "Ước lượng", "95%CI", "p"),
            ("Nhóm × thời gian (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("Thời gian (độ dốc nhóm tham chiếu)", "[chạy]", "[chạy]", "[chạy]"),
            ("Độ nhạy: GEE tương quan trao đổi được — nhóm × thời gian", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
        ]),
    ]


def _bang_canh_tranh(v: dict) -> list:
    """06/12/2026 (M2): bảng khung A7 của nguy cơ cạnh tranh — cùng phân tích với 03_analysis.R thật."""
    nh = v.get("exposure") or "nhóm"
    return [
        (f"Bảng 1 — Đặc điểm nền theo {nh} (scripts/02_tables.R)", [
            ("Biến", "Nhóm 1", "Nhóm 0", "SMD"),
            ("[hiệp biến + biến mô tả theo ma trận]", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 2 — Số sự kiện theo nhóm: biến cố quan tâm · biến cố cạnh tranh · kiểm duyệt", [
            ("Nhóm", "Biến cố quan tâm (1)", "Biến cố cạnh tranh (2)", "Kiểm duyệt (0)"),
            ("[mỗi nhóm một dòng]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Fine–Gray (SAP §4): SHR + KTC 95% vững; Cox theo nguyên nhân; tỷ lệ mắc tích luỹ Aalen–Johansen", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            (f"SHR {nh} — biến cố quan tâm (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("HR theo nguyên nhân — biến cố quan tâm", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
            ("HR theo nguyên nhân — biến cố cạnh tranh", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
            ("Tỷ lệ mắc tích luỹ theo nhóm ở mốc SAP", "[chạy chay_sap_g6]", "[chạy]", "—"),
        ]),
    ]


def _bang_ca_thuan_tap(v: dict) -> list:
    """17/12/2026 (loại 8/23): bảng khung A7 của ca–thuần tập — cùng phân tích với 03_analysis.R thật (Sharp 2014:
    số người từng phần mẫu, đặc điểm nền trong tiểu thuần tập theo nhóm phơi nhiễm, HR Prentice + Barlow)."""
    nh = v.get("exposure") or "nhóm"
    return [
        (f"Bảng 1 — Đặc điểm nền trong TIỂU THUẦN TẬP theo {nh} (không kiểm định — Sharp 2014)", [
            ("Biến", "Nhóm 1", "Nhóm 0"),
            ("[hiệp biến + biến mô tả theo ma trận]", "[chạy chay_sap_g6]", "[chạy]"),
        ]),
        ("Bảng 2 — Phần mẫu theo nhóm: tiểu thuần tập · ca trong · ca ngoài tiểu thuần tập · tỷ suất biến cố", [
            ("Nhóm", "Tiểu thuần tập", "Ca trong tiểu thuần tập", "Ca ngoài tiểu thuần tập", "Tỷ suất / 1000 người–năm"),
            ("[mỗi nhóm một dòng]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Cox có trọng số (SAP §4): HR + KTC 95% từ sai số chuẩn vững theo người", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            (f"HR {nh} — trọng số Prentice, hiệu chỉnh (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            (f"HR {nh} — trọng số Barlow, hiệu chỉnh (độ nhạy)", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
            ("Kiểm hazard tỷ lệ (nhóm × log t, Wald vững)", "[chạy chay_sap_g6]", "—", "[chạy]"),
        ]),
    ]


def _bang_sccs(v: dict) -> list:
    """17/12/2026 (loại 10/23): bảng khung A7 của chuỗi ca tự đối chứng — cùng phân tích với 03_analysis.R thật
    (Petersen 2016: đặc điểm ca, số biến cố và người–ngày theo khoảng, IRR cửa sổ nguy cơ + kiểm cửa sổ trước)."""
    a, b = v.get("sccs_cs") or ("[a]", "[b]")
    return [
        ("Bảng 1 — Đặc điểm các ca (chỉ dữ liệu ca; mỗi người là đối chứng của chính mình — không có nhóm so sánh)", [
            ("Biến", "Toàn bộ ca"),
            ("[biến mô tả theo ma trận]", "[chạy chay_sap_g6]"),
        ]),
        (f"Bảng 2 — Số biến cố và người–ngày theo khoảng: cửa sổ nguy cơ ngày {a}–{b} · thời gian đối chứng", [
            ("Khoảng", "Số biến cố", "Người–ngày"),
            ("[mỗi khoảng một dòng]", "[chạy chay_sap_g6]", "[chạy]"),
        ]),
        ("Bảng 3 — Poisson có điều kiện theo người (SAP §4): IRR + KTC 95% Wald", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            ("IRR cửa sổ nguy cơ so với thời gian đối chứng (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]",
             "[chạy]"),
            ("IRR cửa sổ trước phơi nhiễm (kiểm phơi nhiễm phụ thuộc biến cố)", "[chạy chay_sap_g6]", "[chạy]",
             "[chạy]"),
        ]),
    ]


def _bang_giai_thua(v: dict) -> list:
    """17/12/2026 (loại 13/23): bảng khung A7 của thử nghiệm giai thừa — cùng phân tích với 03_analysis.R thật (đặc
    điểm nền theo bốn nhóm điều trị; kết cục theo nhóm điều trị và theo so sánh chính; phân tích giai thừa + tương
    tác + nhiều nhánh)."""
    a, b = v.get("exposure") or "yếu tố A", v.get("gt_yeu_to_b") or "yếu tố B"
    nhom = ("Chứng kép", "Chỉ A", "Chỉ B", "A + B")
    return [
        ("Bảng 1 — Đặc điểm nền theo bốn nhóm điều trị (CONSORT giai thừa 2023 mục 18b)", [
            ("Biến", *nhom),
            ("[biến theo ma trận mục tiêu–biến]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 2 — Kết cục chính theo nhóm điều trị và theo từng so sánh chính (mục 16, 18b)", [
            ("Nhóm", "n", "Trung bình", "Độ lệch chuẩn"),
            *[(f"{x}", "[chạy chay_sap_g6]", "[chạy]", "[chạy]") for x in nhom],
            (f"So sánh A: được phân `{a}`", "[chạy]", "[chạy]", "[chạy]"),
            (f"So sánh A: không được phân `{a}`", "[chạy]", "[chạy]", "[chạy]"),
            (f"So sánh B: được phân `{b}`", "[chạy]", "[chạy]", "[chạy]"),
            (f"So sánh B: không được phân `{b}`", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Phân tích giai thừa (SAP §4): hiệu số trung bình + KTC 95% theo t", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            (f"Yếu tố A `{a}` — hiệu chỉnh yếu tố B và hiệp biến (ước lượng CHÍNH)", "[chạy 03_analysis.R]",
             "[chạy]", "[chạy]"),
            (f"Yếu tố B `{b}` — hiệu chỉnh yếu tố A và hiệp biến (ước lượng CHÍNH)", "[chạy]", "[chạy]", "[chạy]"),
            ("Yếu tố A và B — thô (chỉ hai yếu tố)", "[chạy]", "[chạy]", "[chạy]"),
            *[(f"{h} (hiệp biến định trước)", "[chạy]", "[chạy]", "[chạy]") for h in v.get("covariates") or []],
            ("Tương tác A × B (mô hình có số hạng tích)", "[chạy]", "[chạy]", "[chạy]"),
            ("A khi không có B · A khi có B · B khi không có A · B khi có A", "[chạy]", "[chạy]", "[chạy]"),
            ("Chỉ A · chỉ B · A + B so với chứng kép (nhiều nhánh, bổ sung)", "[chạy chay_sap_g6]", "[chạy]",
             "[chạy]"),
        ]),
    ]


def _bang_di_truyen(v: dict) -> list:
    """17/12/2026 (loại 12/23): bảng khung A7 của nghiên cứu liên quan di truyền — cùng phân tích với 03_analysis.R
    thật (đặc điểm hai nhóm; tần số kiểu gen và tần số alen + cân bằng Hardy–Weinberg; logistic cộng tính + mô hình
    bổ sung)."""
    kg = v.get("dt_kieu_gen") or v.get("exposure") or "kiểu gen"
    return [
        ("Bảng 1 — Đặc điểm nhóm bệnh và nhóm chứng", [
            ("Biến", "Nhóm bệnh", "Nhóm chứng"),
            ("[biến theo ma trận mục tiêu–biến]", "[chạy chay_sap_g6]", "[chạy]"),
        ]),
        (f"Bảng 2 — Tần số kiểu gen `{kg}` và tần số alen theo nhóm; cân bằng Hardy–Weinberg ở nhóm chứng", [
            ("Kiểu gen (số bản sao alen thứ yếu)", "Nhóm bệnh n (%)", "Nhóm chứng n (%)"),
            ("0 — đồng hợp alen chính", "[chạy chay_sap_g6]", "[chạy]"),
            ("1 — dị hợp", "[chạy]", "[chạy]"),
            ("2 — đồng hợp alen thứ yếu", "[chạy]", "[chạy]"),
            ("Tần số alen thứ yếu (KTC 95%)", "[chạy]", "[chạy]"),
            ("Kiểm định chính xác Hardy–Weinberg ở nhóm chứng (p)", "—", "[chạy]"),
        ]),
        ("Bảng 3 — Liên quan kiểu gen và bệnh (SAP §4): tỷ số chênh + KTC 95% Wald", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            ("Tỷ số chênh mỗi bản sao alen thứ yếu — cộng tính, hiệu chỉnh (ước lượng CHÍNH)",
             "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("Tỷ số chênh mỗi bản sao alen thứ yếu — cộng tính, thô", "[chạy]", "[chạy]", "[chạy]"),
            *[(f"{h} (hiệp biến định trước)", "[chạy]", "[chạy]", "[chạy]") for h in v.get("covariates") or []],
            ("Kiểm định xu hướng Cochran–Armitage (χ², 1 bậc tự do)", "[chạy]", "—", "[chạy]"),
            ("Mô hình trội — mang ít nhất một bản sao (bổ sung)", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
            ("Mô hình lặn — đồng hợp alen thứ yếu (bổ sung)", "[chạy]", "[chạy]", "[chạy]"),
            ("Mô hình kiểu gen 2 bậc tự do — kiểm định tỷ số hợp lý (bổ sung)", "[chạy]", "—", "[chạy]"),
        ]),
    ]


def _bang_sinh_thai(v: dict) -> list:
    """17/12/2026 (loại 11/23): bảng khung A7 của nghiên cứu sinh thái — cùng phân tích với 03_analysis.R thật
    (đặc điểm khu vực; O, E và SMR theo tam phân vị phơi nhiễm; nhị thức âm + quasi-Poisson bổ sung)."""
    d_ = v.get("st_delta")
    dd = f"{d_:g}" if isinstance(d_, (int, float)) else "[Δ]"
    return [
        ("Bảng 1 — Đặc điểm các khu vực (đơn vị phân tích là khu vực, không phải người)", [
            ("Biến", "Toàn bộ khu vực"),
            ("[biến khu vực theo ma trận]", "[chạy chay_sap_g6]"),
        ]),
        ("Bảng 2 — Số ca quan sát (O), số ca kỳ vọng (E) và SMR = O/E theo tam phân vị phơi nhiễm", [
            ("Tam phân vị", "Số khu vực", "O", "E", "SMR (KTC 95%)"),
            ("[mỗi tam phân vị một dòng]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Hồi quy nhị thức âm theo khu vực, offset log E (SAP §4): tỷ số tỷ suất + KTC 95% Wald", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            (f"Tỷ số tỷ suất mỗi {dd} đơn vị phơi nhiễm (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]",
             "[chạy]"),
            *[(f"{h} (hiệp biến khu vực định trước)", "[chạy]", "[chạy]", "[chạy]") for h in v.get("covariates") or []],
            (f"Tỷ số tỷ suất mỗi {dd} đơn vị — quasi-Poisson (phân tích bổ sung)", "[chạy chay_sap_g6]", "[chạy]",
             "[chạy]"),
        ]),
    ]


def _bang_diem_xu_huong(v: dict) -> list:
    """06/12/2026 (M3): bảng khung A7 của IPTW — cùng phân tích với 03_analysis.R thật."""
    nh = v.get("exposure") or "nhóm"
    nhi = v.get("iptw_kieu") == "nhi_phan"
    return [
        (f"Bảng 1 — Đặc điểm nền theo {nh}: SMD trước và sau trọng số IPTW", [
            ("Biến", "Nhóm 1", "Nhóm 0", "SMD trước", "SMD sau trọng số"),
            ("[biến của mô hình điểm xu hướng]", "[chạy 02_tables.R]", "[chạy]", "[chạy chay_sap_g6]", "[chạy]"),
        ]),
        ("Bảng 2 — Điểm xu hướng: khoảng chung của hai nhóm, số người ngoài khoảng, trọng số lớn nhất, cỡ mẫu hiệu dụng", [
            ("Nhóm", "Điểm xu hướng nhỏ nhất–lớn nhất", "Cỡ mẫu hiệu dụng (Kish)", "Trọng số lớn nhất"),
            ("[mỗi nhóm một dòng]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
        ]),
        (f"Bảng 3 — IPTW ({v.get('iptw_uoc_luong') or 'ATE'}, SAP §4): ước lượng có trọng số + KTC 95% sandwich", [
            ("Đại lượng", "Ước lượng", "95%CI", "p"),
            *([(f"Hiệu nguy cơ {nh} (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
               ("Tỷ số nguy cơ có trọng số", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
               ("Tỷ số chênh có trọng số", "[chạy chay_sap_g6]", "[chạy]", "[chạy]")] if nhi else
              [(f"Hiệu trung bình {nh} (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "[chạy]")]),
        ]),
    ]


def _bang_nhi_thuc_am(v: dict) -> list:
    """06/12/2026 (M4): bảng khung A7 của hồi quy nhị thức âm — cùng phân tích với 03_analysis.R thật."""
    nh, tg = v.get("exposure") or "nhóm", v.get("nb_thoi_gian")
    return [
        ("Bảng 2 — Số biến cố, thời gian theo dõi và tỷ suất thô theo nhóm", [
            ("Nhóm", "Số người", "Số biến cố", "Tổng thời gian theo dõi" if tg else "Số biến cố trung bình",
             "Tỷ suất thô"),
            ("[mỗi nhóm một dòng]", "[chạy 02_tables.R]", "[chạy chay_sap_g6]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Hồi quy nhị thức âm (NB2, SAP §4): tỷ số tỷ suất + KTC 95%", [
            ("Hệ số", "IRR", "95%CI", "p"),
            (f"{nh} (1 vs 0) — ước lượng CHÍNH", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            *[(f"{h} (hiệp biến định trước)", "[chạy]", "[chạy]", "[chạy]") for h in v.get("covariates") or []],
            ("θ (tham số quá phân tán) · LR so với Poisson", "[chạy chay_sap_g6]", "—", "[chạy]"),
        ]),
    ]


def _bang_dong_thuan(v: dict) -> list:
    """06/12/2026 (M5): bảng khung A7 của đồng thuận hai phương pháp đo — cùng phân tích với 03_analysis.R thật."""
    a, b, ng = v.get("outcome") or "phương pháp A", v.get("dt_phuong_phap_b") or "phương pháp B", v.get("dt_nguong")
    return [
        ("Bảng 2 — Giá trị của hai phương pháp đo trên cùng người", [
            ("Phương pháp", "n (đủ cả hai phép đo)", "Trung bình ± ĐLC", "Khoảng"),
            (f"`{a}`", "[chạy 02_tables.R]", "[chạy]", "[chạy]"),
            (f"`{b}`", "[chạy]", "[chạy]", "[chạy]"),
        ]),
        (f"Bảng 3 — Đồng thuận ({a} − {b}, SAP §4): độ chệch, giới hạn đồng thuận 95% + KTC 95%, ICC", [
            ("Chỉ số", "Ước lượng", "95%CI", "Ghi chú"),
            ("Độ chệch (trung bình hiệu) — ước lượng CHÍNH", "[chạy 03_analysis.R]", "[chạy]", "KTC theo t"),
            ("Giới hạn đồng thuận dưới (độ chệch − 1,96 ĐLC)", "[chạy]", "[chạy]",
             f"cận dưới KTC so −{ng:g}" if ng else "—"),
            ("Giới hạn đồng thuận trên (độ chệch + 1,96 ĐLC)", "[chạy]", "[chạy]",
             f"cận trên KTC so +{ng:g}" if ng else "—"),
            ("ICC(A,1) hai chiều ngẫu nhiên, đồng thuận tuyệt đối", "[chạy chay_sap_g6]", "[chạy]",
             "xếp loại theo Koo & Li 2016"),
            ("Chệch tỷ lệ — độ dốc hiệu theo trung bình", "[chạy]", "—", "p"),
        ]),
    ]


def _bang_gop_mang_luoi(v: dict) -> list:
    """11/12/2026 (YC-06): bảng khung A7 của gộp mạng lưới — cùng phân tích với 03_analysis.R thật."""
    return [
        ("Bảng 2 — Hiệu ứng so với can thiệp tham chiếu (SAP §4; PRISMA-NMA mục 21)", [
            ("Can thiệp", "Hiệu ứng ngẫu nhiên (KTC 95%)", "Hiệu ứng cố định (KTC 95%)", "P-score"),
            ("[mỗi can thiệp]", "[chạy 03_analysis.R]", "[chạy]", "[chạy] — mô tả, không thay KTC"),
        ]),
        ("Bảng 3 — Không đồng nhất và không nhất quán (SAP §4; PRISMA-NMA mục S5)", [
            ("Đại lượng", "Giá trị", "Bậc tự do", "p"),
            ("Q toàn mạng lưới · τ² · I²", "[chạy]", "[chạy]", "[chạy]"),
            ("Q giữa thiết kế (thiết kế × điều trị)", "[chạy]", "[chạy]", "[chạy]"),
            ("Tách nút: trực tiếp − gián tiếp (mỗi so sánh có cả hai nguồn)", "[chạy]", "—", "[chạy]"),
        ]),
    ]


def _bang_delphi(v: dict) -> list:
    """16/12/2026 (loại 4/23): bảng khung A7 của đồng thuận Delphi — cùng phân tích với 03_analysis.R thật."""
    return [
        ("Bảng 2 — Phản hồi của hội đồng từng vòng (SAP §4; ACCORD mục R3)", [
            ("Vòng", "Số phản hồi", "% so với số được mời", "Giữ lại từ vòng trước"),
            ("[mỗi vòng]", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
        ]),
        ("Bảng 3 — Kết quả từng mục ở vòng cuối (SAP §4; ACCORD mục R4)", [
            ("Mục", "n", "Trung vị [TPV 1–3]", "% chấm 7–9", "% chấm 1–3", "Phân loại"),
            ("[mỗi mục]", "[chạy]", "[chạy]", "[chạy]", "[chạy]", "[ngưỡng định trước]"),
        ]),
    ]


def _bang_mo_ta_ca(v: dict) -> list:
    """16/12/2026 (loại 3/23): bảng khung A7 của báo cáo ca — cùng phân tích với 03_analysis.R thật."""
    return [
        ("Bảng 2 — Dòng thời gian của ca (SAP §4; CARE 2013 mục 7)", [
            ("Mốc", "Ngày (từ lần khám đầu)", "Chỉ số chính", "Chỉ số phụ"),
            ("[mỗi mốc]", "[G1 khai]", "[chạy 03_analysis.R]", "[chạy]"),
        ]),
        ("Bảng 3 — Diễn tiến từng chỉ số (SAP §4; CARE 2013 mục 10)", [
            ("Chỉ số", "Đầu → cuối", "Thay đổi (%)", "Nhỏ nhất · lớn nhất (ngày)"),
            ("[mỗi chỉ số]", "[chạy]", "[chạy]", "[chạy]"),
        ]),
    ]


def _bang_n_cua_1(v: dict) -> list:
    """11/12/2026 (YC-06): bảng khung A7 của loạt thử nghiệm N-of-1 — cùng phân tích với 03_analysis.R thật."""
    return [
        ("Bảng 2 — Hiệu B − A của TỪNG người (SAP §4; CENT 2015 mục 17a)", [
            ("Người", "Số chu kỳ", "Hiệu B − A trung bình (KTC 95%)", "Ghi chú"),
            ("[mỗi người]", "[chạy 03_analysis.R]", "[chạy]", "KTC theo t, bậc tự do số chu kỳ − 1"),
        ]),
        ("Bảng 3 — Ước lượng gộp của loạt (SAP §4)", [
            ("Đại lượng", "Ước lượng", "KTC 95%", "p"),
            ("Hiệu B − A gộp (t một mẫu trên trung bình từng người)", "[chạy]", "[chạy]", "[chạy]"),
            ("ψ (tương tác điều trị × người) · σ trong người", "[chạy]", "—", "—"),
        ]),
    ]


def _bang_ban_do(v: dict) -> list:
    """11/12/2026 (YC-06): bảng khung A7 của tổng quan phạm vi — cùng phân tích với 03_analysis.R thật."""
    cot, cc = v.get("bd_cot") or "biến biểu đồ hoá", v.get("bd_cot_cheo")
    bang = [
        (f"Bảng 2 — Phân bố nguồn theo `{cot}` (SAP §4)", [
            ("Nhóm", "Số nguồn", "% (KTC 95% Wilson)", "Ghi chú"),
            ("[mỗi nhóm của biến]", "[chạy 03_analysis.R]", "[chạy]", "mẫu số = nguồn có mã"),
            ("Nguồn thiếu mã", "[chạy]", "—", "loại khỏi mẫu số, báo kèm"),
        ]),
    ]
    if cc:
        bang.append((f"Bảng 3 — Bản đồ chứng cứ `{cot}` × `{cc}` (SAP §4)", [
            ("", f"[mỗi nhóm của {cc}]", "Tổng", "Ô trống"),
            (f"[mỗi nhóm của {cot}]", "[chạy 03_analysis.R]", "[chạy]", "[chạy] — khoảng trống chứng cứ"),
        ]))
    return bang


def _bang_mr(v: dict) -> list:
    """10/12/2026 (YC-06): bảng khung A7 của ngẫu nhiên Mendel hai mẫu — cùng phân tích với 03_analysis.R thật."""
    return [
        ("Bảng 2 — Độ mạnh biến công cụ và giả định (SAP §4, §8)", [
            ("Chỉ số", "Giá trị", "Ngưỡng", "Nguồn"),
            ("Số SNP phân tích", "[chạy 03_analysis.R]", "—", "luồng chọn SNP (STROBE-MR 4c)"),
            ("F trung bình / F thấp nhất", "[chạy]", "≥ 10 (quy ước)", "chệch công cụ yếu — Burgess & Thompson 2011"),
            ("Q Cochran (IVW) · p · I²", "[chạy]", "—", "không đồng nhất giữa tỷ số Wald"),
            ("Hệ số chặn MR-Egger · p", "[chạy]", "p ≥ 0,05", "đa hiệu có hướng (Bowden 2015)"),
            ("I²GX", "[chạy]", "≥ 0,9", "giả định NOME (Bowden 2016)"),
        ]),
        ("Bảng 3 — Ước lượng nhân quả trên mỗi đơn vị phơi nhiễm (SAP §4)", [
            ("Phương pháp", "β", "95%CI", "p"),
            ("IVW tác động ngẫu nhiên nhân tính — ước lượng CHÍNH", "[chạy 03_analysis.R]", "[chạy]", "[chạy]"),
            ("MR-Egger (độ dốc)", "[chạy]", "[chạy] (t, J − 2 bậc tự do)", "[chạy]"),
            ("Trung vị có trọng số", "[chạy chay_sap_g6]", "[chạy] (bootstrap)", "[chạy]"),
        ]),
    ]


def _bang_mot_nhanh(v: dict) -> list:
    """08/12/2026 (việc 3): bảng khung A7 của thử nghiệm một nhánh — cùng phân tích với 03_analysis.R thật."""
    y, p0, tk = v.get("outcome") or "đáp ứng", v.get("mn_p0"), v.get("mn_thiet_ke")
    dong = [("Chỉ số", "Ước lượng", "KTC", "Ghi chú"),
            ("Số người phân tích (ITT) / số đáp ứng", "[chạy 03_analysis.R]", "—", f"`{y}` = 1"),
            ("Tỷ lệ đáp ứng — ước lượng CHÍNH", "[chạy]", "[chạy] (KTC 90%)",
             "theo thứ tự giai đoạn (Koyama & Chen 2008)" if tk else "Clopper–Pearson")]
    if tk:
        dong += [("Số đáp ứng giai đoạn 1 (x1) so với r1", "[chạy]", "—", f"r1 = {tk['r1']} — ≤ r1 thì dừng"),
                 ("Ước lượng không chệch trung vị", "[chạy]", "—", "π tại p theo thứ tự giai đoạn = 0,5"),
                 ("p theo thứ tự giai đoạn (H0: π ≤ p0)", "[chạy]", "—", f"kết luận theo quy tắc x > r = {tk['r']}")]
    else:
        dong += [("p nhị thức chính xác một phía (H0: π ≤ p0)", "[chạy]", "—", "α = 0,05 một phía")]
    dong += [("KTC Clopper–Pearson 95% (báo kèm)", "—", "[chạy]", "không dùng kết luận" if tk else "—")]
    return [(f"Bảng 2 — Tỷ lệ đáp ứng so với p0 = {p0} (SAP §4)", dong)]


def la_thi_diem_ty_le(design_code: str, ho_mo_hinh) -> bool:
    """15/12/2026 (pilot_feasibility): RCT mà SAP §4 khoá DUY NHẤT họ «proportion» là thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ
    THI — phân tích chính chỉ ước lượng tỷ lệ chỉ số khả thi (không kiểm định hiệu quả). RCT có thêm họ khác (vd hiệu
    nguy cơ) hay thiết kế khác (cắt ngang mô tả đã có nhánh riêng) ⇒ False. Hợp đồng SAP lỗi/thiếu ⇒ None ⇒ False."""
    return design_code == "rct" and list(ho_mo_hinh or []) == ["proportion"]


def _bang_thi_diem(v: dict) -> list:
    """15/12/2026 (pilot_feasibility): bảng khung A7 của thử nghiệm ngẫu nhiên thí điểm/khả thi — tỷ lệ từng chỉ số khả
    thi kèm KTC Wilson, chung và theo nhóm, đặt cạnh tiêu chí chuyển tiếp; không có cột p (CONSORT Pilot 2016 mục 17a)."""
    y, nhom = v.get("outcome") or "chỉ số khả thi", v.get("exposure") or "nhóm"
    dong = [("Chỉ số khả thi", "Tỷ lệ (x/n)", "KTC 95% Wilson", "Tiêu chí chuyển tiếp"),
            (f"`{y}` — toàn mẫu (ước lượng CHÍNH)", "[chạy 03_analysis.R]", "[chạy]", "đặt cạnh ngưỡng ấn định trước"),
            (f"`{y}` — theo từng nhóm `{nhom}`", "[chạy]", "[chạy]", "mô tả, không so sánh giữa nhóm"),
            ("Các chỉ số khả thi khác và kết cục lâm sàng (SAP §4)", "[chay_sap_g6]", "[chay_sap_g6]",
             "mẫu số riêng của từng chỉ số")]
    return [("Bảng 2 — Chỉ số khả thi của thử nghiệm thí điểm (SAP §4; không kiểm định hiệu quả)", dong)]


def _dong_py_a7(design_code, exposure, outcome, time_col, dac_thu: Optional[dict] = None) -> list:
    """Hai dòng run_analysis_cli.py / sensitivity_analysis.py của PHẦN 3 — khớp tệp THẬT được sinh (F14, 16/10/2026):
    thiết kế không có thời gian-đến-biến-cố chỉ nhận tệp DẪN ĐƯỜNG, không còn ghi «CLI đầy đủ — lifelines».
    05/12/2026: phân tích đặc thù theo SAP §4 (`_dac_thu`) cũng chỉ nhận tệp dẫn đường tới chay_sap_g6."""
    if dac_thu:
        return [f"| `run_analysis_cli.py` | **Dẫn đường** — KHÔNG phân tích ({dac_thu['nhan']}); in lệnh chay_sap_g6 rồi "
                "thoát mã 2 | — | — |",
                "| `sensitivity_analysis.py` | **Dẫn đường** — độ nhạy theo SAP §9 do chay_sap_g6 chạy | — | — |"]
    if design_code in _WRONG_METHOD_DESIGNS:
        return ["| `run_analysis_cli.py` | **Dẫn đường** — KHÔNG phân tích (thiết kế không có thời gian-đến-biến-cố); "
                "in lệnh đúng phương pháp rồi thoát mã 2 | — | — |",
                "| `sensitivity_analysis.py` | **Dẫn đường** — phân tích độ nhạy theo SAP nằm ở `03_analysis.R` | — | — |"]
    return [f"| `run_analysis_cli.py` | **Python CLI đầy đủ** — chạy ngay với CSV | {exposure}/{outcome}/{time_col} | "
            "lifelines, pandas, matplotlib |",
            f"| `sensitivity_analysis.py` | CC vs MI, Subgroup, E-value | {exposure}/{outcome}/{time_col} | lifelines, pandas |"]


def _khoi_chay_py_a7(study, design_code, v, exposure, outcome, time_col, covars) -> list:
    """Khối «Chạy Python» của PHẦN 3 — thiết kế không có thời gian-đến-biến-cố dùng công cụ chuẩn run_stats_analysis.py
    (cắt ngang) hoặc chỉ đường R, không in lệnh Cox với --time (F14, 16/10/2026)."""
    dau = ["**Chạy Python CLI (sau khi khoá — `--data` là LOCKED_DATA do `tools/kiem_khoa_phan_tich.py` in ra):**",
           "```bash", f"python3 tools/kiem_khoa_phan_tich.py --study {study}"]
    if _dac_thu(v):  # 05/12/2026: phân tích đặc thù theo SAP §4 — đường chính thức là chay_sap_g6
        return dau + [f"python3 tools/chay_sap_g6.py chay --study {study} --kiem-cheo", "```"]
    if design_code == "cross_sectional":
        loai = "ordinal" if v.get("outcome_ordinal") else "binary"
        cum = f" --cot-cum {v['cluster_col']}" if v.get("cluster_col") else ""
        return dau + [f"python3 tools/run_stats_analysis.py --study {study} --data <LOCKED_DATA> \\",
                      f"    --outcome {outcome} --outcome-type {loai} --group {exposure}{cum}   {_NHAC_KIEU_NHOM}", "```"]
    if design_code in _WRONG_METHOD_DESIGNS:
        return dau[:1] + ["Thiết kế này không có CLI Python phân tích — dùng đường R ở trên "
                          "(`run_analysis_cli.py` chỉ in lệnh, thoát mã 2)."]
    return dau + [f"python exports/{study}/scripts/run_analysis_cli.py \\",
                  "    --data <LOCKED_DATA> \\",
                  f"    --exposure {exposure} \\",
                  f"    --outcome {_cot_bien_co(v) or outcome} \\",
                  f"    --time {time_col} \\",
                  f"    --covariates {','.join(covars) if covars else 'age,sex,dm,htn'}",
                  "",
                  f"python exports/{study}/scripts/sensitivity_analysis.py \\",
                  "    --data <LOCKED_DATA>",
                  "```"]


def _mo_ta_benh_chung(logistic_dk: bool) -> tuple[str, str]:
    """(mô tả, thư viện) của phân tích chính bệnh–chứng theo họ SAP §4 (23/11/2026): có điều kiện ⇒ clogit theo bộ ghép
    (cần mã bộ ghép; engine G6 chưa có đường — G6-AUTO-09 chặn); không điều kiện ⇒ glm logistic, hiệu chỉnh biến ghép."""
    if logistic_dk:
        return ("Hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép (survival::clogit, cần mã bộ ghép) + MI (m=20)",
                "survival (clogit), mice")
    return ("Hồi quy logistic KHÔNG điều kiện (glm binomial; hiệu chỉnh các biến ghép nếu ghép theo tần suất) + MI "
            "(m=20)", "stats, mice")


def _script03_row(design_code, effect_type, exposure, outcome, time_col,
                  outcome_ordinal=False, logistic_dk=False, dac_thu: Optional[dict] = None):
    """Dòng '03_analysis.R' của PHẦN 3 — khớp ĐÚNG phương pháp thật dùng cho
    từng thiết kế (xem các hàm _r03_*_with_vars và nhánh Cox/regression trong
    _RUN_CLI_TEMPLATE), tránh mâu thuẫn đã bị vòng 5 phát hiện. 05/12/2026: phân tích đặc thù theo SAP §4 (`_dac_thu`)
    — mô tả + biến của chính phân tích đó (trước bản vá ITS hiện «Hồi quy tuyến tính/ANCOVA» theo effect_type)."""
    if dac_thu:
        return f"| `03_analysis.R` | {dac_thu['phuong_phap']} | {dac_thu['bien']} | {dac_thu['thu_vien']} |"
    if _is_cox_like(design_code, effect_type):
        desc, libs = "Cox + KM + MI (m=20)", "survival, survminer, mice"
    elif design_code in ("rct", "cohort") and effect_type == "MD":
        desc, libs = "Hồi quy tuyến tính/ANCOVA + MI (m=20)", "stats, mice, gtsummary"
    elif design_code in ("rct", "cohort") and effect_type in _KET_CUC_NHI_PHAN:
        desc, libs = ({"OR": "Hồi quy logistic (OR)", "RR": "Poisson sai số robust (RR)"}.get(
            effect_type, "Hiệu nguy cơ + 95%CI (ARR%)") + " + MI (m=20)", "stats, sandwich, lmtest, mice")
    elif design_code == "case_control":
        desc, libs = _mo_ta_benh_chung(logistic_dk)
    elif design_code == "cross_sectional" and outcome_ordinal:
        # THÊM 2026-09-01: mô tả phải khớp script thứ bậc THẬT sinh ra —
        # cùng luật chống "2 lớp tách rời" của vòng 5.
        desc, libs = ("Proportional odds (cOR) + SE robust cụm + Brant + RCS + MI (m=20)",
                      "MASS, ordinal, rms, brant, sandwich, mice")
    else:
        desc, libs = _SCRIPT03_INFO.get(design_code, ("[CẦN xác định theo SAP]", "[CẦN]"))
    return f"| `03_analysis.R` | {desc} | {exposure}/{outcome}/{time_col} | {libs} |"


def _phan5_checklist(design_code, effect_type, outcome_ordinal=False, paired=False, do_lap=False):
    """Checklist PHẦN 5 — mỗi mục phải THẬT SỰ áp dụng cho phương pháp phân
    tích của thiết kế đó (cox.zph()/KM/E-value chỉ có nghĩa cho mô hình Cox)."""
    ci_line = "- [ ] Mọi ước lượng kèm **95%CI** — KHÔNG báo p-value đơn độc"
    if paired:  # 05/12/2026: trước–sau ghép cặp — không hồi quy, không MI hiệp biến, không E-value
        return [
            ci_line,
            "- [ ] **Bảng cặp** (b, c — cặp bất tương hợp) báo cáo; b + c < 10 ⇒ đọc McNemar mid-p (SAP §4)",
            "- [ ] Kết cục liên tục: kiểm phân phối của **hiệu sau − trước** (biểu đồ tần suất, Q–Q) cho t ghép cặp",
            "- [ ] Phân tích **ca đủ hai lần đo** + mô tả người mất dấu so với người đủ hai lần đo (SAP §6)",
            "- [ ] **Độ nhạy** chỉ chạy đúng kịch bản SAP §9 đã khóa",
            "- [ ] Diễn giải là **thay đổi trên cùng người**, không phải tác động nhân quả (không nhóm chứng)",
        ]
    if do_lap:  # 06/12/2026: mô hình hỗn hợp đo lặp — không MI (likelihood đầy đủ), không E-value, không cox.zph
        return [
            ci_line,
            "- [ ] Ước lượng CHÍNH là **hiệu độ dốc nhóm × thời gian** + KTC 95% Satterthwaite (SAP §4)",
            "- [ ] Báo **số lần đo có được ở từng thời điểm × nhóm** và người không có lần đo nào (SAP §6)",
            "- [ ] Kiểm **giả định mô hình hỗn hợp**: phần dư theo thời điểm, xu hướng phi tuyến theo thời gian "
            "(G6-AUTO-15); σ²ᵤ ≈ 0 thì đọc như hồi quy thường",
            "- [ ] **Độ nhạy GEE** (tương quan trao đổi được, sai số chuẩn vững) cùng chiều với mô hình chính",
            "- [ ] Lần đo thiếu giả định **MAR** — không điền khuyết; bàn MNAR ở phần hạn chế",
        ]
    if design_code == "cross_sectional" and outcome_ordinal:
        # THÊM 2026-09-01: checklist khớp script thứ bậc thật (Brant/cụm/RCS
        # thay cho cox.zph/KM vốn vô nghĩa với proportional odds).
        return [
            ci_line,
            "- [ ] **Giả định proportional odds** kiểm bằng Brant TRƯỚC khi diễn giải cOR "
            "— vi phạm → partial proportional odds (báo hệ số theo từng ranh giới cắt)",
            "- [ ] **SE robust theo cụm** đã áp; số cụm < 15 → mô hình chặn ngẫu nhiên "
            "(clmm) là phân tích CHÍNH + báo ICC",
            "- [ ] **Phi tuyến exposure liên tục** đã kiểm (RCS 3 nút / phân vị)",
            "- [ ] Báo cáo **complete case** (chính khi thiếu < 5%) VÀ **MI (m = 20, chỉ covariates)**",
            "- [ ] **Gộp nhị phân** chỉ chạy khi đủ ≥ 10 biến cố/tham số — là độ nhạy, "
            "KHÔNG thay kết cục thứ bậc chính",
            "- [ ] **Subgroup** chỉ chạy nếu có trong SAP §7 đã khóa",
        ]
    if _is_cox_like(design_code, effect_type):
        return [
            ci_line,
            "- [ ] Báo cáo **complete case** VÀ **MI (m=20)** — nhất quán",
            "- [ ] Kiểm định **PH assumption**: `check_assumptions()`/`cox.zph()` p > 0.05",
            "- [ ] **E-value** báo cáo kèm kết quả chính (sensitivity_analysis.py)",
            "- [ ] **Subgroup** chỉ chạy nếu có trong SAP §7 đã khóa",
            "- [ ] **KM curve** kèm bảng số-tại-nguy-cơ và log-rank p",
        ]
    if design_code in ("rct", "cohort", "cross_sectional", "case_control"):
        return [
            ci_line,
            "- [ ] Báo cáo **complete case** VÀ **MI (m=20)** — nhất quán",
            "- [ ] Kiểm tra **giả định mô hình hồi quy** (phần dư, đa cộng tuyến VIF)",
            "- [ ] **E-value** báo cáo kèm kết quả chính (nhiễu chưa đo được, nếu quan sát)",
            "- [ ] **Subgroup** chỉ chạy nếu có trong SAP §7 đã khóa",
        ]
    if design_code == "diagnostic":
        return [
            ci_line,
            "- [ ] **AUC + 95%CI** (bootstrap `ci.auc()`) báo cáo đầy đủ",
            "- [ ] **Se/Sp/PPV/NPV tại ngưỡng Youden + 95%CI bootstrap** (`ci.coords()`, KHÔNG chỉ điểm ước lượng)",
            "- [ ] Ngưỡng tối ưu đã được **bác sĩ xác nhận ý nghĩa lâm sàng** (không chỉ thống kê)",
        ]
    if design_code == "prediction":
        return [
            ci_line,
            "- [ ] **Discrimination** (C-statistic/AUC) + **Calibration** (slope/intercept) báo cáo đầy đủ",
            "- [ ] **Internal validation** (bootstrap ≥ 200 lần) đã chạy, không chỉ split-sample",
            "- [ ] **Decision Curve Analysis** (lợi ích lâm sàng ròng) đã báo cáo",
        ]
    if design_code == "sr_ma":
        return [
            ci_line,
            "- [ ] **I²/τ²/Q** (dị biệt) báo cáo kèm lựa chọn mô hình fixed/random có giải thích",
            "- [ ] **Publication bias** (Egger/funnel) nếu ≥ 10 nghiên cứu",
            "- [ ] **Forest plot** đính kèm cho kết cục chính",
        ]
    if design_code == "qualitative":
        return [
            "- [ ] **Bão hòa dữ liệu** (data saturation) đã đạt và ghi rõ tiêu chí dừng",
            "- [ ] **Trustworthiness** (credibility/transferability/dependability/confirmability) đã báo cáo",
            "- [ ] **Trích dẫn (quote)** người tham gia THẬT minh họa mỗi chủ đề chính",
        ]
    return [ci_line, f"- [ ] [CẦN xác định checklist phù hợp thiết kế '{design_code}' thủ công]"]


def _dong_bien_a7(v: dict, exposure, outcome, time_col) -> list:
    """Ba dòng vai trò biến PHẦN 1 của A7 (05/12/2026: tách hàm — trước–sau ghép cặp không có phơi nhiễm/thời gian)."""
    if v.get("paired"):
        nhi = v.get("ket_cuc_kieu") == "nhi_phan"
        return [f"| Lần đo trước (ghép cặp) | `{v.get('cap_truoc')}` | Ma trận mục tiêu–biến, vai «do_truoc» (MT-13) |",
                f"| Kết cục chính — lần đo sau | `{outcome}` | {'1 = đạt, 0 = không' if nhi else 'Liên tục, đúng đơn vị đo'} |",
                "| Phơi nhiễm / thời gian theo dõi | — | Không áp dụng — trước–sau ghép cặp, hai lần đo cố định |"]
    if v.get("do_lap"):  # 06/12/2026: đo lặp dạng rộng — cột theo ma trận, thời điểm theo lịch G1
        lich = ", ".join(f"`{c}` (t = {t:g})" for c, t in zip(v.get("cot_lan_do") or [], v.get("moc_lan_do") or []))
        return [f"| Nhóm (exposure) | `{exposure}` | Từ G5 REDCap dictionary — nhóm phân bổ |",
                f"| Kết cục chính — mọi lần đo | {lich} | Ma trận mục tiêu–biến, vai «lan_do» + lần cuối (MT-14); dạng "
                f"dài `{v.get('ket_cuc_dai')}` |",
                "| Thời gian | lịch đo G1 | gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.thoi_diem |"]
    if v.get("diem_xu_huong"):  # 06/12/2026 (M3): IPTW — nhóm 0/1, kết cục, biến của mô hình điểm xu hướng
        nhi = v.get("iptw_kieu") == "nhi_phan"
        return [f"| Nhóm điều trị/phơi nhiễm | `{exposure}` | 0 = không, 1 = có (từ điển G5) |",
                f"| Kết cục chính (outcome) | `{outcome}` | {'1 = có biến cố, 0 = không' if nhi else 'Liên tục, đúng đơn vị đo'} |",
                f"| Biến mô hình điểm xu hướng | {', '.join(f'`{h}`' for h in v.get('covariates') or [])} | Biến gây "
                "nhiễu định trước theo ma trận/SAP §5 |"]
    if v.get("dong_thuan"):  # 06/12/2026 (M5): cặp phương pháp đo theo ma trận (ap_dong_thuan)
        return [f"| Phương pháp đánh giá (kết cục chính) | `{outcome}` | Liên tục, đúng đơn vị đo (ma trận, vai "
                "«ket_cuc_chinh») |",
                f"| Phương pháp so sánh | `{v.get('dt_phuong_phap_b')}` | Cùng đại lượng, cùng người (ma trận, vai "
                "«phep_do_so_sanh») |",
                f"| Ngưỡng chấp nhận Δ | {v.get('dt_nguong') if v.get('dt_nguong') is not None else '—'} | "
                "gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.nguong_lam_sang (định trước) |"]
    if v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): năm cột theo vai ma trận (ap_gop_mang_luoi)
        return [f"| Kết cục chính — hiệu ứng can thiệp 1 so với 2 | `{v.get('nm_hieu_ung')}` (SE `{v.get('nm_sai_so')}`) | "
                "Ma trận, vai «ket_cuc_chinh» + «sai_so_ket_cuc» (thang cộng được) |",
                f"| Can thiệp 1 · can thiệp 2 | `{v.get('nm_can_thiep_1')}` · `{v.get('nm_can_thiep_2')}` | Ma trận, "
                "hai dòng vai «phoi_nhiem» theo thứ tự |",
                f"| Mã nghiên cứu | `{v.get('nm_nhan')}` | Mỗi dòng một nghiên cứu hai nhánh |"]
    if v.get("delphi"):  # 16/12/2026 (loại 4/23): cột điểm từng mục × vòng theo vai ma trận + quy tắc G1 (ap_delphi)
        cot, R = list(v.get("dp_cot") or []), max(int(v.get("dp_vong") or 1), 1)
        return [f"| Mục chính — điểm từng vòng | {', '.join(f'`{c}`' for c in cot[:R])} | Ma trận, vai «lan_do» (vòng "
                "sớm hơn, theo thứ tự) + «ket_cuc_chinh» (vòng cuối); mỗi dòng một thành viên |",
                f"| Các mục còn lại — điểm từng vòng | {len(cot) // R - 1} mục × {R} vòng | Ma trận, vai «lan_do» + "
                "«ket_cuc_phu» |",
                f"| Ngưỡng đồng thuận · số được mời | {v.get('dp_nguong')} · {v.get('dp_moi')} | G1 "
                "(bien_the_thiet_ke.co_mau.tham_so — định trước) |"]
    if v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): cột từng mốc theo vai ma trận + ngày mốc G1 (ap_mo_ta_ca)
        return [f"| Chỉ số chính — giá trị từng mốc | {', '.join(f'`{c}`' for c in v.get('ca_cot') or [])} | Ma trận, "
                "vai «lan_do» (mốc sớm hơn, theo thứ tự) + «ket_cuc_chinh» (mốc cuối); một dòng — một người bệnh |",
                f"| Ngày của từng mốc | {', '.join(f'{x:g}' for x in v.get('ca_ngay') or [])} | G1 "
                "(co_mau.tham_so.thoi_diem — ngày ghi trong hồ sơ) |",
                f"| Chỉ số phụ — giá trị từng mốc | {', '.join(f'`{c}`' for c in v.get('ca_phu') or []) or '—'} | Ma "
                "trận, vai «lan_do» + «ket_cuc_phu» |"]
    if v.get("n_cua_1"):  # 11/12/2026 (YC-06): cột hiệu từng chu kỳ theo vai ma trận (ap_n_cua_1)
        return [f"| Kết cục chính — hiệu B − A từng chu kỳ | {', '.join(f'`{c}`' for c in v.get('n1_cot') or [])} | Ma "
                "trận, vai «lan_do» (chu kỳ sớm hơn, theo thứ tự) + «ket_cuc_chinh» (chu kỳ cuối); mỗi dòng một người |",
                f"| Mã người | `{v.get('n1_nhan') or '—'}` | Chỉ để trình bày bảng từng người |"]
    if v.get("ban_do"):  # 11/12/2026 (YC-06): cột biểu đồ hoá + cột chéo theo vai ma trận (ap_ban_do)
        cc = v.get("bd_cot_cheo")
        return [f"| Biến biểu đồ hoá chính | `{v.get('bd_cot')}` | Mã nhóm (ma trận, vai «ket_cuc_chinh»; mỗi dòng một "
                "nguồn) |",
                (f"| Chiều thứ hai của bản đồ | `{cc}` | Mã nhóm (ma trận, vai «phan_tang») |" if cc else
                 "| Chiều thứ hai của bản đồ | — | Không có bảng chéo (SAP §4) |")]
    if v.get("mr"):  # 10/12/2026 (YC-06): năm cột thống kê tóm tắt theo vai ma trận (ap_mr)
        return [f"| Kết cục chính — β SNP–kết cục | `{v.get('mr_beta_y')}` (SE `{v.get('mr_se_y')}`) | Ma trận, vai "
                "«ket_cuc_chinh» + «sai_so_ket_cuc» |",
                f"| Phơi nhiễm — β SNP–phơi nhiễm | `{v.get('mr_beta_x')}` (SE `{v.get('mr_se_x')}`) | Ma trận, vai "
                "«phoi_nhiem» + «sai_so_phoi_nhiem» |",
                f"| Mã biến thể di truyền | `{v.get('mr_snp')}` | Ma trận, vai «ma_bien_the» (mỗi dòng một SNP, không trùng) |"]
    if v.get("mot_nhanh"):  # 08/12/2026 (việc 3): kết cục đáp ứng + giai đoạn tuyển theo ma trận (ap_mot_nhanh)
        tk = v.get("mn_thiet_ke")
        return [f"| Kết cục chính — đáp ứng | `{outcome}` | 1 = đáp ứng, 0 = không (ITT — ma trận, vai «ket_cuc_chinh») |",
                f"| Ngưỡng không chấp nhận p0 | {v.get('mn_p0')} | gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.p0 "
                "(định trước) |",
                (f"| Giai đoạn tuyển | `{v.get('mn_giai_doan')}` | 1/2 (ma trận, vai «giai_doan»); Simon n1 = "
                 f"{tk['n1']}, r1 = {tk['r1']}, n = {tk['n_ke_hoach']}, r = {tk['r']} |" if tk else
                 "| Giai đoạn tuyển | — | Thiết kế một giai đoạn |")]
    if v.get("nhi_thuc_am"):  # 06/12/2026 (M4): số biến cố + thời gian theo dõi theo ma trận (ap_nhi_thuc_am)
        tg = v.get("nb_thoi_gian")
        return [f"| Nhóm (exposure) | `{exposure}` | 0 = chứng, 1 = can thiệp (từ điển G5) |",
                f"| Kết cục chính — số biến cố | `{outcome}` | Số nguyên ≥ 0 mỗi người (ma trận, kiểu «dem») |",
                (f"| Thời gian theo dõi (offset log) | `{tg}` | > 0, đơn vị theo từ điển G5 (ma trận, vai «thoi_gian») |"
                 if tg else "| Thời gian theo dõi | — | Không offset: mọi người cùng thời gian theo dõi (SAP §4) |")]
    if v.get("giai_thua"):  # 17/12/2026 (loại 13/23): kết cục + hai yếu tố theo ma trận (ap_giai_thua)
        return [f"| Kết cục chính | `{outcome}` | Liên tục, đơn vị theo từ điển G5 (ma trận, kiểu «lien_tuc») |",
                f"| Yếu tố A | `{exposure}` | 0 = không được phân, 1 = được phân (phơi nhiễm thứ nhất của ma trận) |",
                f"| Yếu tố B | `{v.get('gt_yeu_to_b')}` | 0 = không được phân, 1 = được phân (phơi nhiễm thứ hai của "
                "ma trận — KHÔNG phải hiệp biến) |"]
    if v.get("di_truyen"):  # 17/12/2026 (loại 12/23): nhóm + kiểu gen theo ma trận (ap_di_truyen)
        return [f"| Kết cục chính — nhóm bệnh–chứng | `{outcome}` | 0 = chứng, 1 = ca (từ điển G5) |",
                f"| Phơi nhiễm — kiểu gen | `{exposure}` | Số bản sao alen thứ yếu 0/1/2; mô hình CỘNG TÍNH định "
                "trước (gate_params.G1.bien_the_thiet_ke.mo_hinh_di_truyen) |"]
    if v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): cột khu vực theo ma trận + Δ G1 (ap_sinh_thai)
        return [f"| Kết cục chính — số ca của khu vực | `{outcome}` | Số nguyên ≥ 0 mỗi khu vực (ma trận, kiểu «dem») |",
                f"| Số ca kỳ vọng (offset log) | `{v.get('st_ky_vong')}` | > 0, chuẩn hoá gián tiếp theo tuổi–giới "
                "(ma trận, vai «thoi_gian») |",
                f"| Phơi nhiễm khu vực | `{exposure}` | Tỷ số tỷ suất mỗi {v.get('st_delta'):g} đơn vị "
                "(gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.delta — định trước) |"]
    if v.get("sccs"):  # 17/12/2026 (loại 10/23): ba cột ngày theo ma trận + cửa sổ nguy cơ G1 (ap_sccs)
        a, b = v.get("sccs_cs") or (None, None)
        return [f"| Giai đoạn quan sát | `{time_col}` | Số ngày nguyên ≥ 1, định trước, không phụ thuộc biến cố (ma trận, vai "
                "«thoi_gian») |",
                f"| Kết cục chính — ngày biến cố | `{outcome}` | Ngày thứ 1…T của giai đoạn quan sát (ma trận) |",
                f"| Ngày bắt đầu phơi nhiễm | `{exposure}` | Ngày thứ của giai đoạn quan sát (ma trận, vai «phoi_nhiem») |",
                f"| Cửa sổ nguy cơ | ngày {a}–{b} sau ngày bắt đầu | gate_params.G1.bien_the_thiet_ke.co_mau.tham_so "
                "(cua_so, cua_so_dau — định trước) |"]
    if v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): bốn cột theo ma trận + N thuần tập nguồn G1 (ap_ca_thuan_tap)
        return [f"| Phơi nhiễm (exposure) | `{exposure}` | 0/1 từ G5 REDCap dictionary |",
                f"| Kết cục chính — thời gian đến biến cố | `{time_col}` | Đơn vị theo từ điển G5 (SAP §2) |",
                f"| Chỉ báo ca | `{v.get('su_kien_col')}` | 1 = ca, 0 = kiểm duyệt (ma trận, vai «su_kien») |",
                f"| Cờ tiểu thuần tập | `{v.get('ctt_s')}` | 1 = chọn ngẫu nhiên vào tiểu thuần tập lúc vào, 0 = ca ngoài "
                "tiểu thuần tập (ma trận, vai «tieu_thuan_tap») |",
                f"| Thuần tập nguồn N | {v.get('ctt_N')} | gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.n_thuan_tap "
                "(định trước) |"]
    if v.get("canh_tranh"):  # 06/12/2026 (M2): thời gian + mã sự kiện 0/1/2 theo ma trận (ap_canh_tranh)
        return [f"| Phơi nhiễm (exposure) | `{exposure}` | Từ G5 REDCap dictionary |",
                f"| Kết cục chính — thời gian đến sự kiện | `{time_col}` | Đơn vị theo từ điển G5 (SAP §2) |",
                f"| Mã sự kiện | `{v.get('su_kien_col')}` | 0 = kiểm duyệt, 1 = biến cố quan tâm, 2 = biến cố cạnh tranh "
                "(ma trận, vai «su_kien») |"]
    if v.get("su_kien_col"):  # 06/12/2026: kết cục chính là biến thời gian-đến-sự-kiện, biến cố theo vai «su_kien»
        return [f"| Phơi nhiễm (exposure) | `{exposure}` | Từ G5 REDCap dictionary |",
                f"| Kết cục chính — thời gian đến sự kiện | `{time_col}` | Ma trận mục tiêu–biến, kiểu "
                "«thoi_gian_den_su_kien»; đơn vị: tháng |",
                f"| Chỉ báo biến cố | `{v['su_kien_col']}` | Ma trận mục tiêu–biến, vai «su_kien»: 1 = biến cố, 0 = kiểm "
                "duyệt |"]
    khong_theo_doi = str(v.get("design_code") or "").lower() in THIET_KE_KHONG_THEO_DOI
    if v.get("its"):
        kc = "Giá trị tổng hợp của chuỗi tại mỗi thời điểm"
    elif khong_theo_doi:  # 22/12/2026: không có kiểm duyệt; mã mức đọc ở từ điển, không gõ cứng nhị phân
        kc = "Mã các mức theo từ điển G5/biến phái sinh"
    else:
        kc = "1=biến cố, 0=censored"
    co_tg = str(time_col) in {str(x) for x in (v.get("all_vars") or [])}
    return [f"| Phơi nhiễm (exposure) | `{exposure}` | Từ G5 REDCap dictionary |",
            f"| Kết cục chính (outcome) | `{outcome}` | {kc} |",
            "| Thời gian theo dõi | — | Không áp dụng — mỗi người đo một lần |" if khong_theo_doi and not co_tg else
            f"| Thời gian theo dõi | `{time_col}` | {'Thời điểm của chuỗi' if v.get('its') else 'Đơn vị: tháng'} |"]


def generate_artifact(study, topic, design_code, reporting_std,
                      n_total, alpha, power, effect_val, effect_type,
                      g4_status, run_date, scripts_dir, v: dict,
                      g4_khoa: Optional[bool] = None, g4_nguon: str = "",
                      tham_so_sap: Optional[dict] = None, goi_r: Optional[list] = None) -> str:
    """Sinh A7 artifact đầy đủ — gồm tên biến thật từ REDCap.

    04/10/2026 (soát từng cổng G6): `g4_khoa`/`g4_nguon` = phép kiểm khoá G4 THẬT (sổ cái + chấm trực tiếp) do main()
    tính; caller cũ không truyền thì giữ cách đọc g4_status. `tham_so_sap` = seed/phiên bản R/… đọc từ SAP đã khoá."""
    g4_locked = _is_locked(g4_status) if g4_khoa is None else bool(g4_khoa)
    ts = tham_so_sap or {}
    if ts.get("seed"):
        dong_seed_a7 = f"- [x] **Seed theo SAP §10:** `SEED <- {ts['seed']}` (00_setup.R lấy từ SAP, không tự đặt)"
    elif ts.get("seed_khong_ap_dung"):
        dong_seed_a7 = "- [x] **Seed theo SAP §10:** KHÔNG ÁP DỤNG (SAP khai không có bước ngẫu nhiên)"
    else:
        dong_seed_a7 = "- [ ] **Seed theo SAP §10:** [CẦN SEED THEO SAP §10] — 00_setup.R dừng khi chạy tới khi SAP chốt"
    phien_ban_r = ts.get("r_version")
    # THÊM 2026-09-01: cờ kết cục thứ bậc (main() đặt từ SAP đã khoá) — mọi
    # lớp mô tả dưới đây phải rẽ nhánh CÙNG cờ với R_ANALYSIS_MAP_FUNC, nếu
    # không artifact nói "logistic OR" trong khi script dạy polr (đúng lớp
    # lỗi "2 lớp tách rời" vòng 5 đã vá).
    outcome_ordinal = bool(v.get("outcome_ordinal")) and design_code == "cross_sectional"
    # SỬA: fallback về TABLE_SHELLS["cohort"] cho design_code lạ (không nằm
    # trong 6 key đã định nghĩa) sẽ hiện bảng Cox/HR sai — dùng placeholder
    # trung lập [CẦN] thay vì bịa loại phân tích không khớp thiết kế thật.
    if v.get("paired"):  # 05/12/2026: SAP §4 khoá trước–sau ghép cặp — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_truoc_sau(v.get("ket_cuc_kieu"))
    elif v.get("do_lap"):  # 06/12/2026: SAP §4 khoá mô hình đo lặp — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_do_lap(v)
    elif v.get("canh_tranh"):  # 06/12/2026 (M2): SAP §4 khoá Fine–Gray — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_canh_tranh(v)
    elif v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): SAP §4 khoá ca–thuần tập — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_ca_thuan_tap(v)
    elif v.get("sccs"):  # 17/12/2026 (loại 10/23): SAP §4 khoá chuỗi ca tự đối chứng — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_sccs(v)
    elif v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): SAP §4 khoá nghiên cứu sinh thái — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_sinh_thai(v)
    elif v.get("giai_thua"):  # 17/12/2026 (loại 13/23): SAP §4 khoá giai thừa — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_giai_thua(v)
    elif v.get("di_truyen"):  # 17/12/2026 (loại 12/23): SAP §4 khoá liên quan di truyền — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_di_truyen(v)
    elif v.get("diem_xu_huong"):  # 06/12/2026 (M3): SAP §4 khoá IPTW — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_diem_xu_huong(v)
    elif v.get("nhi_thuc_am"):  # 06/12/2026 (M4): SAP §4 khoá nhị thức âm — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_nhi_thuc_am(v)
    elif v.get("dong_thuan"):  # 06/12/2026 (M5): SAP §4 khoá đồng thuận — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_dong_thuan(v)
    elif v.get("mot_nhanh"):  # 08/12/2026 (việc 3): SAP §4 khoá một nhánh — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_mot_nhanh(v)
    elif v.get("mr"):  # 10/12/2026 (YC-06): SAP §4 khoá ngẫu nhiên Mendel — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_mr(v)
    elif v.get("ban_do"):  # 11/12/2026 (YC-06): SAP §4 khoá bản đồ chứng cứ — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_ban_do(v)
    elif v.get("n_cua_1"):  # 11/12/2026 (YC-06): SAP §4 khoá loạt N-of-1 — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_n_cua_1(v)
    elif v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): SAP §4 khoá báo cáo ca — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_mo_ta_ca(v)
    elif v.get("delphi"):  # 16/12/2026 (loại 4/23): SAP §4 khoá đồng thuận Delphi — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_delphi(v)
    elif v.get("thi_diem_ty_le"):  # 15/12/2026: SAP §4 RCT thí điểm chỉ ước lượng tỷ lệ — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_thi_diem(v)
    elif v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): SAP §4 khoá gộp mạng lưới — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = _bang_gop_mang_luoi(v)
    elif v.get("its"):  # 04/12/2026: SAP §4 khoá hồi quy phân đoạn — cùng cờ với R_ANALYSIS_MAP_FUNC
        tables = TABLE_SHELLS_ITS
    elif outcome_ordinal:
        tables = TABLE_SHELLS_CROSS_ORDINAL
    elif design_code == "case_control":  # 23/11/2026: tiêu đề Bảng 2 theo họ SAP §4 (không in cứng «Conditional»)
        tables = [(t.replace("(Conditional logistic)", "(logistic có điều kiện theo bộ ghép)" if v.get("logistic_dk")
                             else "(logistic không điều kiện)"), r) for t, r in TABLE_SHELLS["case_control"]]
    else:
        tables = TABLE_SHELLS.get(design_code) or [
            ("Bảng kết quả — [CẦN] chưa có mẫu bảng cho thiết kế '{}'".format(design_code), [
                ("Phân tích", "Ước lượng", "95%CI", "p"),
                ("[CẦN — chọn công thức/bảng phù hợp thiết kế thủ công]", "[CẦN]", "[CẦN]", "[CẦN]"),
            ]),
        ]

    exposure  = v["exposure"]
    outcome   = v["outcome"]
    time_col  = v["time_col"]
    covars    = v["covariates"]
    det_log   = "\n".join(f"  - {line}" for line in v["detection_log"])

    # VÁ 04/10/2026 (G6-04): nhãn kết cục nhị phân — trung thực với _r03_binary_with_vars.
    _nhan_nhi_phan = {"OR": "Hồi quy logistic (OR 95%CI) — kết cục nhị phân",
                      "RR": "Hồi quy Poisson sai số robust (RR 95%CI) — kết cục nhị phân"}.get(
        effect_type, "Hiệu nguy cơ (risk difference) + 95%CI — kết cục nhị phân")
    analysis_name_map = {
        # SỬA 2026-07-06: nhãn 'rct' cũ ("GLM/LM/Cox theo loại kết cục") NGỤ Ý
        # hệ tự chọn phương pháp theo kết cục, nhưng script thật chỉ luôn sinh
        # Cox — overclaim. Nay nhãn ĐỘNG theo effect_type để trung thực với
        # script THẬT sinh ra bên dưới (kiểm định đối kháng vòng 2).
        "rct":             ("ITT + PP — t-test/ANCOVA/hồi quy tuyến tính (MD, kết cục liên tục)"
                            if effect_type == "MD"
                            else f"ITT + PP — {_nhan_nhi_phan}"
                            if effect_type in _KET_CUC_NHI_PHAN
                            else "ITT + PP — Cox proportional hazards (kết cục thời gian-đến-biến cố)"),
        "cohort":          ("Hồi quy tuyến tính/ANCOVA (MD, kết cục liên tục)"
                            if effect_type == "MD"
                            else _nhan_nhi_phan
                            if effect_type in _KET_CUC_NHI_PHAN
                            else "Cox proportional hazards + Kaplan-Meier"),
        # THÊM 2026-09-01: nhãn ĐỘNG theo cờ thứ bậc — trung thực với script
        # thật (cùng khuôn nhãn động rct/cohort theo effect_type ở trên).
        "cross_sectional": ("Hồi quy logistic THỨ TỰ / proportional odds (cOR 95%CI) — "
                            "kết cục giữ nguyên thang thứ bậc, SE robust theo cụm"
                            if outcome_ordinal
                            else "Logistic regression (OR 95%CI) / Linear regression (β 95%CI)"),
        "case_control":    ("Hồi quy logistic có điều kiện theo bộ ghép (OR 95%CI)" if v.get("logistic_dk")
                            else "Hồi quy logistic không điều kiện (OR 95%CI)"),
        "diagnostic":      "ROC/AUC + Calibration + DCA",
        "sr_ma":           "Random effects meta-analysis REML (meta::metagen/metabin)",
        # THÊM 2026-07-17 (round audit gate — tiếp nối vòng 5): "prediction"
        # trước đây rơi vào .get() fallback "[CẦN XÁC ĐỊNH THEO SAP]".
        "prediction":      "Phát triển mô hình (hồi quy logistic/Cox hoặc ML) + "
                           "internal validation (bootstrap) + discrimination "
                           "(C-statistic/AUC) + calibration (slope/intercept) + DCA (báo cáo theo TRIPOD+AI)",
        # THÊM 2026-07-23 (vòng lặp kiểm tra-hoàn thiện vòng 11): "qualitative"
        # trước đây rơi vào .get() fallback "[CẦN XÁC ĐỊNH THEO SAP]" dù
        # _SCRIPT03_INFO["qualitative"] (dòng ~2339) đã có nhãn đúng sẵn — dùng
        # lại đúng nhãn đó để nhất quán trong cùng file (không tạo nhãn mới).
        "qualitative":     _SCRIPT03_INFO["qualitative"][0],
    }
    analysis_name = analysis_name_map.get(design_code, "[CẦN XÁC ĐỊNH THEO SAP]")
    if v.get("its"):  # 04/12/2026: cùng cờ với R_ANALYSIS_MAP_FUNC — nhãn trung thực với 03_analysis.R thật
        analysis_name = ("Chuỗi thời gian ngắt quãng — hồi quy phân đoạn, sai số AR(1), REML, bậc tự do Satterthwaite "
                         "(thay đổi mức β2, thay đổi độ dốc β3)")
    dac_thu = _dac_thu(v)
    if v.get("paired"):  # 05/12/2026: cùng cờ với R_ANALYSIS_MAP_FUNC — nhãn trung thực với 03_analysis.R thật
        analysis_name = f"Trước–sau ghép cặp — {dac_thu['phuong_phap']}; ca đủ hai lần đo, không có nhóm chứng"
    elif v.get("do_lap"):  # 06/12/2026: cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Đo lặp — {dac_thu['phuong_phap']}; mọi lần đo sẵn có (MAR, không điền khuyết), ước lượng "
                         "chính là hiệu độ dốc nhóm × thời gian")
    elif v.get("canh_tranh"):  # 06/12/2026 (M2): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Nguy cơ cạnh tranh — {dac_thu['phuong_phap']}; ước lượng chính là SHR của nhóm cho biến cố "
                         "quan tâm")
    elif v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Ca–thuần tập — {dac_thu['phuong_phap']}; ước lượng chính là HR của nhóm (trọng số "
                         "Prentice, hiệu chỉnh)")
    elif v.get("sccs"):  # 17/12/2026 (loại 10/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Chuỗi ca tự đối chứng — {dac_thu['phuong_phap']}; ước lượng chính là IRR của cửa sổ nguy "
                         "cơ")
    elif v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Nghiên cứu sinh thái — {dac_thu['phuong_phap']}; ước lượng chính là tỷ số tỷ suất mỗi "
                         f"{v.get('st_delta'):g} đơn vị phơi nhiễm khu vực")
    elif v.get("giai_thua"):  # 17/12/2026 (loại 13/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Thử nghiệm giai thừa 2 × 2 — {dac_thu['phuong_phap']}; ước lượng chính là hiệu số trung "
                         "bình của từng yếu tố trong phân tích giai thừa")
    elif v.get("di_truyen"):  # 17/12/2026 (loại 12/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Nghiên cứu liên quan di truyền — {dac_thu['phuong_phap']}; ước lượng chính là tỷ số chênh "
                         "cho mỗi bản sao alen thứ yếu")
    elif v.get("diem_xu_huong"):  # 06/12/2026 (M3): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Điểm xu hướng — {dac_thu['phuong_phap']}; ước lượng chính là "
                         + ("hiệu nguy cơ" if v.get("iptw_kieu") == "nhi_phan" else "hiệu trung bình")
                         + " có trọng số của nhóm")
    elif v.get("nhi_thuc_am"):  # 06/12/2026 (M4): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Kết cục đếm — {dac_thu['phuong_phap']}; ước lượng chính là tỷ số tỷ suất (IRR) của nhóm"
                         + (" hiệu chỉnh " + ", ".join(f"`{x}`" for x in v["covariates"]) if v.get("covariates")
                            else ""))
    elif v.get("dong_thuan"):  # 06/12/2026 (M5): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Đồng thuận hai phương pháp đo — {dac_thu['phuong_phap']}; ước lượng chính là độ chệch và "
                         "giới hạn đồng thuận 95% kèm KTC")
    elif v.get("mot_nhanh"):  # 08/12/2026 (việc 3): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Thử nghiệm một nhánh — {dac_thu['phuong_phap']}; ước lượng chính là tỷ lệ đáp ứng kèm KTC "
                         "90%")
    elif v.get("mr"):  # 10/12/2026 (YC-06): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Ngẫu nhiên Mendel hai mẫu — {dac_thu['phuong_phap']}; ước lượng chính là hiệu ứng nhân quả "
                         "IVW trên mỗi đơn vị phơi nhiễm")
    elif v.get("ban_do"):  # 11/12/2026 (YC-06): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = f"Tổng quan phạm vi — {dac_thu['phuong_phap']}; ước lượng chính là số nguồn theo nhóm"
    elif v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Phân tích gộp mạng lưới — {dac_thu['phuong_phap']}; ước lượng chính là hiệu ứng ngẫu "
                         "nhiên của từng can thiệp so với can thiệp tham chiếu")
    elif v.get("n_cua_1"):  # 11/12/2026 (YC-06): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Loạt thử nghiệm N-of-1 — {dac_thu['phuong_phap']}; ước lượng chính là hiệu B − A gộp, kèm "
                         "ước lượng từng người")
    elif v.get("delphi"):  # 16/12/2026 (loại 4/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Đồng thuận chuyên gia Delphi — {dac_thu['phuong_phap']}; đại lượng chính là phân loại "
                         "từng mục ở vòng cuối theo định nghĩa đồng thuận định trước")
    elif v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Báo cáo ca lâm sàng — {dac_thu['phuong_phap']}; đại lượng chính là diễn tiến của chỉ số "
                         "chính từ mốc đầu tới mốc cuối")
    elif v.get("thi_diem_ty_le"):  # 15/12/2026: cùng cờ với R_ANALYSIS_MAP_FUNC
        analysis_name = (f"Thử nghiệm ngẫu nhiên thí điểm/khả thi — {dac_thu['phuong_phap']}; ước lượng chính là tỷ lệ "
                         "chỉ số khả thi chính kèm KTC 95% Wilson")

    lines = [
        "# A7 — R ANALYSIS SCRIPTS + PYTHON CLI + SAP THỰC THI (DRAFT — SKELETON)",
        f"**Đề tài:** {TDT.ten_chinh_thuc(BASE / 'exports' / study, topic)}  ",
        f"**Mã:** {study} | **Ngày sinh:** {run_date} | **Phiên bản:** 2.0 (Nâng cấp 75%)",
        f"**Thiết kế:** {design_code} | **Chuẩn báo cáo:** {reporting_std}",
        f"**Phân tích chính:** {analysis_name}",
        "",
        "> ⚠️ **QUAN TRỌNG (DRAFT — SKELETON):** Scripts là cấu trúc code với tên biến thật.",
        "> Không thể chạy phân tích không có dữ liệu thật đã khóa DB (G5).",
        "> R scripts: mọi lệnh đều comment (#) — uncomment khi có dữ liệu.",
        "> Python: run_analysis_cli.py chạy được ngay khi cung cấp CSV thật.",
        "",
        "---",
        "",
        "## PHẦN 1 — BIẾN SỐ TỰ PHÁT HIỆN TỪ REDCAP DICTIONARY (G5)",
        "",
        "| Vai trò | Tên biến | Ghi chú |",
        "|---|---|---|",
        *(_dong_bien_a7(v, exposure, outcome, time_col)),
        f"| Covariates | `{_nhan_hiep_bien_v(covars, design_code, v)}` | "
        f"{'Không có — đơn vị phân tích là điểm thời gian' if v.get('its') else 'Nhân khẩu + lab + bệnh nền'} |",
        "",
        "**Log phát hiện biến:**",
        det_log,
        "",
        "> ⚠️ Kiểm tra lại tên biến với CRF thật trước khi chạy scripts.",
        "",
        "---",
        "",
        "## PHẦN 2 — ĐIỀU KIỆN CHẠY PHÂN TÍCH",
        "",
        f"- [{'x' if g4_locked else ' '}] **G4 SAP đã khoá THẬT** (chữ ký sổ cái + G4 chấm trực tiếp): "
        f"{g4_nguon or g4_status}",
        f"  {'✅ Đã khóa SAP — an toàn để chạy' if g4_locked else '⚠️ SAP chưa khoá thật — KHÔNG được xem dữ liệu'}",
        "- [ ] **DB đã khóa (G5)**: tools/kiem_khoa_phan_tich.py trả mã 0 (G2/G4/G5 ký + checksum dataset khoá) — "
        "00_setup.R và CLI tự chạy chốt này",
        "- [ ] **Scripts versioned**: `git commit` trước khi chạy lần đầu",
        dong_seed_a7,
        f"- [ ] **R ≥ {phien_ban_r or '4.2'}{' (theo SAP §10)' if phien_ban_r else ' (SAP §10 không khai phiên bản)'} "
        "hoặc Python + venv ~/.ebm-venv** đã cài đặt",
        "",
        "---",
        "",
        "## PHẦN 3 — SCRIPTS ĐƯỢC SINH",
        "",
        f"Scripts tại: `exports/{study}/scripts/`",
        "",
        "| Script | Mục đích | Biến dùng | Thư viện |",
        "|---|---|---|---|",
        "| `00_setup.R` | Cài packages R + seed/alpha theo SAP + **CHỐT KHOÁ dữ liệu** (G2/G4/G5 + checksum) | — | "
        f"{', '.join(goi_r) if goi_r else 'tidyverse, survival, mice, gtsummary'} |",
        (f"| `01_cleaning.R` | Đọc dataset ĐÃ KHOÁ, chuyển kiểu (không làm sạch lại) | {v.get('cap_truoc')}, {outcome} | "
         "tidyverse |" if v.get("paired") else
         f"| `01_cleaning.R` | Đọc dataset ĐÃ KHOÁ, chuyển kiểu (không làm sạch lại) | {exposure}, "
         f"{', '.join(v.get('cot_lan_do') or [])} | tidyverse |" if v.get("do_lap") else
         f"| `01_cleaning.R` | Đọc dataset ĐÃ KHOÁ, chuyển kiểu (không làm sạch lại) | {exposure}, {outcome}, {time_col} | "
         "tidyverse |"),
        (f"| `02_tables.R` | Table 1 một nhóm (không phân tầng) | {', '.join((v.get('bien_bang1') or [])[:4])} | "
         "gtsummary, flextable |" if v.get("paired") else
         f"| `02_tables.R` | Table 1 theo nhóm {exposure} | {', '.join((v.get('bien_bang1') or [])[:4])} | "
         "gtsummary, flextable |" if v.get("do_lap") else
         f"| `02_tables.R` | Table 1 theo nhóm {exposure} | {', '.join(covars[:4]) if covars else 'age,sex,dm,htn'} | "
         "gtsummary, flextable |"),
        _script03_row(design_code, effect_type, exposure, _cot_bien_co(v) or outcome, time_col,
                      outcome_ordinal=outcome_ordinal, logistic_dk=bool(v.get("logistic_dk")), dac_thu=dac_thu),
        *(_dong_py_a7(design_code, exposure, _cot_bien_co(v) or outcome, time_col, dac_thu=dac_thu)),
        "",
        "**Thứ tự chạy (R, từ gốc repo — 00_setup.R dừng nếu dữ liệu chưa khoá):**",
        "```bash",
        f"Rscript exports/{study}/scripts/00_setup.R",
        f"Rscript exports/{study}/scripts/01_cleaning.R",
        f"Rscript exports/{study}/scripts/02_tables.R",
        f"Rscript exports/{study}/scripts/03_analysis.R",
        "```",
        "",
        *(_khoi_chay_py_a7(study, design_code, v, exposure, outcome, time_col, covars)),
        "",
        "---",
        "",
        "## PHẦN 4 — BẢNG KẾT QUẢ DỰ KIẾN (Shell)",
        "",
        f"*(N dự kiến = {n_total}, alpha = {alpha}, power = {power}, {effect_type} = {effect_val})*",
        "",
    ]

    for table_name, rows in tables:
        lines.append(render_table_shell(table_name, rows))
        lines.append("")

    _sensitivity_line = (
        "- [ ] **Độ nhạy** GEE (SAP §4) và đúng kịch bản SAP §9 nhất quán với mô hình hỗn hợp"
        if v.get("do_lap") else
        "- [ ] **Sensitivity** (CC vs MI + E-value) nhất quán"
        if design_code in ("rct", "cohort", "cross_sectional", "case_control")
        else f"- [ ] **Đối chiếu độ nhạy** phù hợp thiết kế '{design_code}' (xem PHẦN 5)"
    )
    lines += [
        "---",
        "",
        "## PHẦN 5 — CHECKLIST TRƯỚC BÁO CÁO",
        "",
        *_phan5_checklist(design_code, effect_type, outcome_ordinal=outcome_ordinal, paired=bool(v.get("paired")),
                          do_lap=bool(v.get("do_lap"))),
        "",
        "---",
        "",
        "## PHẦN 6 — TIÊU CHÍ QUA CỔNG G6",
        "",
        # SỬA 2026-07-30 (audit toàn diện G0-G10, G6-03 — HIGH): cả 6 mục
        # trước đây LUÔN in "- [ ]" (chưa đạt) bất kể trạng thái thật, dù
        # main() có sẵn `g4_locked` (đã tính ở đầu hàm này, dùng thật ở PHẦN 1
        # dòng ~2784) — mục ĐẦU TIÊN vốn là điều kiện DUY NHẤT trong 6 mục có
        # thể xác định được NGAY tại thời điểm sinh artifact (5 mục còn lại
        # đòi hỏi chạy script/xem dữ liệu/bác sĩ duyệt — những việc xảy ra
        # SAU khi artifact này đã sinh, nên KHÔNG thể tự động hóa được và
        # đúng chủ định vẫn là "[ ]" chờ người thật xác nhận).
        f"- [{'x' if g4_locked else ' '}] **G4 = LOCKED** trước khi xem dữ liệu"
        + ("" if g4_locked else " [CẦN BÁC SĨ XÁC NHẬN]"),
        "- [ ] **Chạy 01_cleaning.R** — log không lỗi [CẦN BÁC SĨ]",
        f"- [ ] **Table 1 hoàn chỉnh** theo nhóm `{exposure}` — SMD < 0.2",
        f"- [ ] **Kết quả phân tích chính** ({analysis_name}) điền Bảng 2",
        _sensitivity_line,
        "- [ ] **Bác sĩ duyệt** kết quả trước khi viết G7",
        "",
        "---",
        "",
        "*Cần bác sĩ kiểm chứng. Scripts với tên biến thật từ REDCap — kiểm tra trước khi chạy.*  ",
        f"*Mã: {study} | Sinh: {run_date} | Version: A7 v2.0 | Mức tự động: 75%*",
    ]

    return "\n".join(lines)


# ─────────────────────────────────────────────
# HÀM CHÍNH
# ─────────────────────────────────────────────

def doc_tham_so_sap(sap: str, ten_bien=()) -> dict:
    """Tham số phân tích ĐÃ KHOÁ trong SAP (G4) mà script phải theo — dùng CHUNG bộ đọc với g6_quality_gate.

    VÁ 04/10/2026 (soát từng cổng, G6-09): bộ sinh từng không đọc SAP — SEED cứng 2026, alpha lấy từ G3, chỉ MỘT kết
    cục, nhóm con cứng — nên với SAP thật C1a cổng chắc chắn BLOCKED và sửa tay bị lần chạy sau ghi đè. Nay script
    theo SAP: seed/phiên bản R (§10), alpha (§12), kết cục chính + phụ (§2), nhóm con + ngưỡng tuổi (§7, chỉ nhận
    biến có trong dictionary G5)."""
    sap10, sap2, sap7 = G6Q._sec(sap, 10), G6Q._sec(sap, 2), G6Q._sec(sap, 7)
    dong_alpha = [d for d in G6Q._sec(sap, 12, chat=True).splitlines() if re.search(r"alpha|α", d, re.IGNORECASE)]
    alpha = G6Q.doc_alpha_sap(sap)
    seed = G6Q.doc_seed_sap(sap10)
    dong_seed = [d for d in sap10.splitlines() if re.search(r"seed|hạt giống", d, re.IGNORECASE)]
    ten = {str(t).lower() for t in ten_bien}
    nhom_con = [t.lower() for t in re.findall(r"`([A-Za-z][A-Za-z0-9_]{1,})`", sap7) if t.lower() in ten]
    m_tuoi = re.search(r"tuổi[^0-9\n]{0,8}(\d{2,3})|(\d{2,3})\s*tuổi", sap7, re.IGNORECASE)
    return {
        "seed": seed,
        "seed_khong_ap_dung": bool(not seed and any(G6Q._KHONG_AP_DUNG.search(d) for d in dong_seed)),
        "alpha": alpha,
        "alpha_khong_ap_dung": bool(alpha is None and any(G6Q._KHONG_AP_DUNG.search(d) for d in dong_alpha)),
        "r_version": G6Q.doc_phien_ban_r(sap10),
        "ket_cuc_chinh": G6Q.ket_cuc_chinh_sap(sap2),
        "ket_cuc_phu": G6Q.ket_cuc_phu_sap(sap2),
        "nhom_con": list(dict.fromkeys(nhom_con)),
        "nguong_tuoi": int(next(g for g in m_tuoi.groups() if g)) if m_tuoi else None,
    }


#: 22/11/2026 (bác sĩ: không để việc tay): dòng THI HÀNH của mô hình chính — bộ sinh viết sẵn, không còn để chú thích chờ
#: thống kê viên bật. Gồm: nạp RDS khoá + kiểm dấu, khung dữ liệu ITT, mọi dòng đánh dấu «◆ MÔ HÌNH CHÍNH (SAP §4)», và
#: lời gọi coeftest của chính mô hình vừa bật. Biểu thức nhiều dòng được bật trọn tới khi ngoặc cân bằng.
_DONG_THI_HANH = re.compile(r"^# ((?:df <- readRDS|extracted <- readRDS|stopifnot\(identical\(attr\((?:df|extracted)|"
                            r"df_itt <- |(?=[^\n]*◆ MÔ HÌNH CHÍNH))[^\n]*)$")
_COEFTEST = re.compile(r"^# (lmtest::coeftest\((fit_\w+)[^\n]*)$")


def _can_bang_ngoac(dong: str) -> int:
    """Hiệu số ngoặc mở − đóng của một dòng R, bỏ phần trong chuỗi và chú thích cuối dòng."""
    dong = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', "", dong)
    dong = dong.split("#", 1)[0]
    return dong.count("(") - dong.count(")")


def bat_dong_thi_hanh(code: str) -> str:
    """Bỏ dấu chú thích ở dòng thi hành của mô hình chính (xem `_DONG_THI_HANH`). Dòng đã thi hành giữ nguyên."""
    dong = code.split("\n")
    da_bat: set[str] = set()
    i = 0
    while i < len(dong):
        m = _DONG_THI_HANH.match(dong[i])
        mc = _COEFTEST.match(dong[i])
        if m or (mc and mc.group(2) in da_bat):
            noi = (m or mc).group(1)
            dong[i] = noi
            ten = re.match(r"(\w+)\s*<-", noi)
            if ten:
                da_bat.add(ten.group(1))
            mo = _can_bang_ngoac(noi)
            while mo > 0 and i + 1 < len(dong) and dong[i + 1].startswith("#"):
                i += 1
                dong[i] = re.sub(r"^#\s?", "", dong[i])
                mo += _can_bang_ngoac(dong[i])
        i += 1
    return "\n".join(dong)


_NGUON_SETUP_CU = 'source(here::here("scripts", "00_setup.R"))'
_DOC_RDS = '# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))'


def hau_xu_ly_script_r(code: str, study: str, ket_cuc_phu=(), la_03: bool = False) -> str:
    """Nối script R vào ĐÚNG 00_setup.R của đề tài và chốt khoá dữ liệu (VÁ 04/10/2026, G6-02/G6-09/G6-11).

    (1) `here::here("scripts", "00_setup.R")` trỏ <gốc repo>/scripts — KHÔNG phải exports/<đề tài>/scripts nơi script
    được sinh ⇒ chốt khoá không bao giờ chạy; (2) mỗi lần đọc RDS kèm đối chiếu sha256 với dataset khoá hiện hành;
    (3) 03: khung cho từng kết cục PHỤ của SAP §2 và ghi sessionInfo() để tái lập."""
    code = code.replace(_NGUON_SETUP_CU, f'source(here::here("exports", "{study}", "scripts", "00_setup.R"))')
    code = code.replace(_DOC_RDS, _DOC_RDS + '\n# stopifnot(identical(attr(df, "sha256_khoa"), LOCKED_SHA))'
                                  '  # RDS phải sinh từ ĐÚNG dataset khoá hiện hành')
    if la_03:
        if ket_cuc_phu:
            code += ("\n# ----------------------------------------------------------\n"
                     "# KẾT CỤC PHỤ theo SAP §2 — phân tích theo phương pháp SAP §4/§8 (thống kê viên điền mô hình);\n"
                     "# hiệu chỉnh đa so sánh theo SAP §8\n"
                     "# ----------------------------------------------------------\n"
                     + "".join(f"# Kết cục phụ: {k}\n" for k in ket_cuc_phu))
        code += ("\n# ----------------------------------------------------------\n"
                 "# GHI PHIÊN BẢN MÔI TRƯỜNG ĐỂ TÁI LẬP — chạy cùng lần phân tích thật\n"
                 "# ----------------------------------------------------------\n"
                 'writeLines(capture.output(sessionInfo()), file.path(OUTPUT, "session_info.txt"))\n'
                 "# renv::snapshot(prompt = FALSE)   # khoá phiên bản gói vào renv.lock khi chạy phân tích thật\n"
                 # VÁ 04/10/2026 (điều phối G6↔G7): G7-AUTO-03 đối chiếu N bản thảo với tóm tắt G6 mang sha256 bản
                 # khoá — Python CLI đã ghi G6_analysis_summary.json, đường R thì chưa ghi gì máy đọc được.
                 "\n# ----------------------------------------------------------\n"
                 "# TÓM TẮT CHO G7 — N phân tích + dấu dataset khoá (G7 đối chiếu N với bản thảo). Tự ghi khi đối tượng\n"
                 "# phân tích đã nạp: df (cá thể) · extracted (SR/MA — số nghiên cứu) · codes (định tính — số người/bản gỡ băng)\n"
                 "# ----------------------------------------------------------\n"
                 'DT_G7 <- Filter(function(x) is.data.frame(get0(x, envir = globalenv(), inherits = FALSE)),\n'
                 '                c("df", "extracted", "codes"))\n'
                 "if (length(DT_G7) > 0) {\n"
                 "  D_G7 <- get(DT_G7[1], envir = globalenv())\n"
                 '  N_G7 <- if (DT_G7[1] == "codes" && "transcript_id" %in% names(D_G7)) length(unique(D_G7$transcript_id))'
                 " else nrow(D_G7)\n"
                 "  writeLines(sprintf('{\"study\": \"%s\", \"nguon\": \"03_analysis.R\", \"doi_tuong\": \"%s\", "
                 "\"n_total\": %d, \"locked_data_sha256\": \"%s\", \"generated\": \"%s\"}',\n"
                 '                     STUDY, DT_G7[1], as.integer(N_G7), LOCKED_SHA, format(Sys.time(), "%Y-%m-%dT%H:%M:%S")),\n'
                 '             file.path(OUTPUT, "G6_analysis_summary.json"))\n'
                 "}\n")
    return code


def main():
    parser = argparse.ArgumentParser(
        description="G6 NÂNG CẤP — Sinh R scripts + Python CLI với tên biến thật (75% tự động)"
    )
    parser.add_argument("--study", required=True, help="Mã đề tài (vd: SGLT2-HFpEF-2026)")
    args = parser.parse_args()
    # 2026-07-11: vá path traversal, khớp chuẩn sanitize đã dùng ở G0-G5.
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    # Đường dẫn
    out = BASE / "exports" / study
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out, "G6")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out, "G6")
    out.mkdir(parents=True, exist_ok=True)
    scripts_dir = out / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    run_date = datetime.now().strftime("%Y-%m-%d")

    print(f"\n📊 G6 NÂNG CẤP — Sinh Analysis Scripts: {study}")
    print("=" * 60)

    # ─── Đọc checkpoints ───
    g0 = load_cp(out / "G0_checkpoint.json")
    g1 = load_cp(out / "G1_checkpoint.json")
    g3 = load_cp(out / "G3_checkpoint.json")
    g4 = load_cp(out / "G4_checkpoint.json")

    # SỬA: g1.get("design_code"/"reporting_standard") đọc SAI đường dẫn —
    # G1 lưu 2 trường này LỒNG trong "design": {...}, không phải top-level.
    # .get() luôn miss (key không tồn tại) nên luôn âm thầm rơi về default
    # "cohort"/"STROBE 2007" bất kể G1 thực sự xác định thiết kế gì — bug
    # bị che giấu suốt phiên vì mọi ca test đều tình cờ là cohort.
    g1_design     = g1.get("design") or {}
    topic         = g0.get("topic") or g1.get("topic") or study
    # VÁ 2026-07-27: dùng bộ giải quyết DÙNG CHUNG. Trước đây cổng này chỉ đọc
    # G1_checkpoint rồi mặc định "cohort", nên `--design` bác sĩ truyền TƯỜNG MINH ở
    # G2 bị NUỐT — chuẩn báo cáo/công thức cỡ mẫu chọn sai mà không cảnh báo.
    # Xem gate_contract.resolve_design_code().
    design_code, _design_warn = GC.resolve_design_code(out)
    if _design_warn:
        print(_design_warn)
    reporting_std = g1_design.get("reporting_standard") or "STROBE 2007"
    n_adjusted    = g3.get("n_adjusted", g3.get("n_total", 0))
    power         = g3.get("power", 0.80)
    effect_val    = g3.get("effect_val", g3.get("effect_size", "[CẦN]"))
    effect_type   = g3.get("effect_type", "HR")
    g4_status     = g4.get("g4_status", "PENDING — chưa chạy G4")
    # VÁ 04/10/2026 (soát từng cổng, G6-01): «G4 đã khoá» = chữ ký sổ cái khớp SAP hiện tại + G4 chấm trực tiếp
    # PASS_G4_SAP_LOCKED (cùng phép kiểm với bộ chấm) — g4_status của checkpoint không bao giờ được run_g4_auto ghi
    # LOCKED nên bản cũ luôn «chưa khoá», còn sửa tay thì «khoá» không cần chữ ký.
    sap_path      = out / f"G4_A5_SAP_FINAL_{study}.md"
    g4_locked, g4_nguon = G6Q._g4_da_khoa(study, sap_path, BASE)
    sap_text      = sap_path.read_text(encoding="utf-8", errors="replace") if sap_path.exists() else ""
    # G6-09: alpha THEO SAP §12 đã khoá; chỉ khi SAP chưa đọc được mới tạm lấy G3 (cổng sẽ giữ DRAFT).
    alpha_sap     = G6Q.doc_alpha_sap(sap_text) if sap_text else None
    alpha         = alpha_sap if alpha_sap is not None else g3.get("alpha", 0.05)

    print(f"  → Đề tài   : {topic}")
    print(f"  → Design   : {design_code} | Chuẩn: {reporting_std}")
    print(f"  → Cỡ mẫu  : N={n_adjusted}, alpha={alpha}, power={power}, {effect_type}={effect_val}")
    print(f"  → G4 SAP   : {'✅ đã khoá thật' if g4_locked else '⚠️ chưa khoá'} — {g4_nguon}")
    if alpha_sap is None:
        print("  ⚠️  Không đọc được alpha ở SAP §12 — tạm lấy alpha G3; cổng G6 giữ DRAFT tới khi SAP có alpha.")

    if not g4_locked:
        print("  ⚠️  CẢNH BÁO: G4 SAP chưa khoá thật (sổ cái + PASS_G4_SAP_LOCKED)!")
        print("     Bác sĩ PHẢI ký SAP bằng approve_gate.py trước khi xem dữ liệu.")

    # ─── Đọc REDCap dictionary → phát hiện biến ───
    redcap_csv = out / f"G5_REDCap_dictionary_{study}.csv"
    print(f"\n  📂 Đọc REDCap dictionary: {redcap_csv.name}")
    # Sửa theo thẩm định PR #260: truyền thiết kế đã giải quyết — đường dò biến nhóm theo mục ngẫu nhiên hoá chỉ cho RCT.
    v = detect_variables_from_redcap(redcap_csv, design_code)
    _reject_if_variable_names_invalid(v)

    # THÊM 2026-09-01: cờ kết cục THỨ BẬC — thẩm quyền là SAP đã khoá (G4),
    # không suy từ mã số mức trong dictionary. Đặt TRƯỚC R_ANALYSIS_MAP_FUNC
    # và generate_artifact để script + artifact rẽ nhánh CÙNG một cờ.
    v["outcome_ordinal"] = _sap_declares_ordinal(out, study)
    # 23/11/2026 (G7 phát hiện G6 lệch SAP bệnh–chứng): nhãn A7/bảng khung của bệnh–chứng theo HỌ MÔ HÌNH SAP §4 (cùng
    # hàm cổng G6-AUTO-09/12 dùng) — bản cũ in cứng «Conditional logistic» trong khi script chạy glm (không điều kiện).
    _sap_p = out / f"G4_A5_SAP_FINAL_{study}.md"
    v["logistic_dk"] = bool(design_code == "case_control" and _sap_p.is_file() and "logistic_dk" in
                            G6Q._ho_mo_hinh_sap(G6Q._sec(_sap_p.read_text(encoding="utf-8"), 4)))
    # 16/11/2026: cắt ngang MÔ TẢ — SAP §4 khai ước lượng tỷ lệ ⇒ 03_analysis.R ước lượng tỷ lệ + KTC Wilson; thiết kế
    # không có phơi nhiễm nên dòng «không tự phát hiện exposure» không phải tham số chờ điền (G6-AUTO-07).
    v["mo_ta_ty_le"] = (design_code == "cross_sectional" and not v["outcome_ordinal"]
                        and GC.sap_declares_proportion(out, study))
    # 23/11/2026: SAP §4 khai PLS-SEM ⇒ 03_analysis.R là PLS-SEM (seminr) dựng từ CHÍNH khối mô hình của SAP; khối hỏng
    # ⇒ không đoán — script ghi lý do, G6-AUTO-09 không nhận ra họ mô hình. 24/11/2026: đọc trường `pls_sem` của HỢP
    # ĐỒNG SAP (hop_dong_sap — bộ đọc SAP duy nhất, cùng nguồn pls_sem.py chạy), không dò chữ SAP
    import hop_dong_sap as HD  # noqa: PLC0415
    import pls_sem as PLS  # noqa: PLC0415

    v["pls_sem"] = None
    _hd_pls, _loi_hd_pls = HD.doc(out, study) if _sap_p.is_file() else (None, [])
    if HD.truong(_hd_pls, "pls_sem") is not None:
        if _loi_hd_pls:
            v.setdefault("detection_log", []).append("⚠️  SAP §4 khai PLS-SEM nhưng hợp đồng SAP không dùng được — "
                                                     + " | ".join(_loi_hd_pls[:2]))
        else:
            try:
                v["pls_sem"] = PLS.mo_hinh_hop_dong(_hd_pls)
            except PLS.TuChoi as e:
                v.setdefault("detection_log", []).append(f"⚠️  SAP §4 khai PLS-SEM nhưng khối mô hình hỏng: {e}")
    # 04/12/2026 (kịch bản trọn vòng cohort_its): SAP §4 khoá họ «its» (hồi quy phân đoạn — họ độc quyền của hợp đồng
    # SAP) ⇒ 03_analysis.R là hồi quy phân đoạn AR(1)-REML; khuôn theo effect_type (MD ⇒ lm) sẽ làm G6-AUTO-09 chặn vì
    # họ «linear» không thuộc SAP. Cùng nguồn hợp đồng với cổng G6 và chay_sap_g6.
    v["its"] = (not _loi_hd_pls and "its" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 05/12/2026 (M7 bước 3, kịch bản trọn vòng cohort_truoc_sau): SAP §4 khoá họ «paired» (độc quyền của hợp đồng SAP)
    # ⇒ 03_analysis.R là McNemar / t ghép cặp trên cặp lần đo lấy từ ma trận (ap_cap_truoc_sau); thiết kế không có biến
    # phơi nhiễm cấp cá nhân. Trước bản vá khuôn theo effect_type sinh `glm(kết cục ~ None + …)` và CLI sập.
    v["paired"] = (not _loi_hd_pls and "paired" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 06/12/2026 (G6 phương án b — trọn vòng rct_do_lap): SAP §4 khoá họ «do_lap» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R là mô hình hỗn hợp trên mọi lần đo (dạng rộng → dài theo ma trận + lịch G1, ap_do_lap). Trước bản
    # vá khuôn theo effect_type (MD) sinh ANCOVA trên một lần đo — G6-AUTO-09 chặn vì họ «linear» không thuộc SAP.
    v["do_lap"] = (not _loi_hd_pls and "do_lap" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 06/12/2026 (M2 — trọn vòng thuan_tap_canh_tranh): SAP §4 khoá họ «canh_tranh» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R là Fine–Gray + Cox theo nguyên nhân + Aalen–Johansen trên biến mã sự kiện 0/1/2 của ma trận
    # (ap_canh_tranh). Trước bản vá khuôn theo mã chuỗi (thuần tập + HR) sinh Cox coi biến cố cạnh tranh là kiểm duyệt
    # — G6-AUTO-09 chặn vì họ «cox» không thuộc SAP.
    v["canh_tranh"] = (not _loi_hd_pls
                       and "canh_tranh" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): SAP §4 khoá họ «ca_thuan_tap» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R gọi cox_ca_thuan_tap() (hàm ở 00_setup.R) trên bốn cột theo ma trận + N thuần tập nguồn G1
    # (ap_ca_thuan_tap). Không bản vá này khuôn mã chuỗi (thuần tập + HR) sinh Cox không trọng số trên mẫu ca–thuần tập
    # — G6-AUTO-09 chặn vì họ «cox» không thuộc SAP.
    v["ca_thuan_tap"] = (not _loi_hd_pls
                         and "ca_thuan_tap" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng): SAP §4 khoá họ «sccs» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R gọi sccs_poisson_dk() (hàm ở 00_setup.R) trên ba cột ngày theo ma trận + cửa sổ nguy cơ G1
    # (ap_sccs). Không bản vá này khuôn mã chuỗi thuần tập sinh hồi quy giữa người trên mẫu chỉ có ca — G6-AUTO-09 chặn
    # vì họ của script không thuộc SAP.
    v["sccs"] = not _loi_hd_pls and "sccs" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    # 17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái): SAP §4 khoá họ «sinh_thai» (độc quyền của hợp đồng SAP)
    # ⇒ 03_analysis.R gọi sinh_thai_nb() (hàm ở 00_setup.R) trên cột khu vực theo ma trận + Δ G1 (ap_sinh_thai). Không
    # bản vá này khuôn mã chuỗi cắt ngang ước lượng một tỷ lệ trên dữ liệu khu vực — G6-AUTO-09 chặn vì họ không thuộc SAP.
    v["sinh_thai"] = (not _loi_hd_pls
                      and "sinh_thai" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 17/12/2026 (loại 13/23 — trọn vòng thử nghiệm giai thừa): SAP §4 khoá họ «giai_thua» (độc quyền của hợp đồng
    # SAP) ⇒ 03_analysis.R gọi giai_thua_lm() (hàm ở 00_setup.R) trên kết cục + hai yếu tố theo ma trận (ap_giai_thua).
    # Không bản vá này khuôn mã chuỗi RCT hồi quy theo MỘT biến nhóm và coi yếu tố B là hiệp biến — G6-AUTO-09 chặn vì
    # họ của script không thuộc SAP.
    v["giai_thua"] = (not _loi_hd_pls
                      and "giai_thua" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 17/12/2026 (loại 12/23 — trọn vòng liên quan di truyền): SAP §4 khoá họ «di_truyen» (độc quyền của hợp đồng SAP)
    # ⇒ 03_analysis.R gọi di_truyen_logistic() (hàm ở 00_setup.R) trên cột nhóm + kiểu gen theo ma trận (ap_di_truyen).
    # Không bản vá này khuôn mã chuỗi bệnh–chứng coi kiểu gen ba mức như biến nhị phân — G6-AUTO-09 chặn vì họ của
    # script không thuộc SAP.
    v["di_truyen"] = (not _loi_hd_pls
                      and "di_truyen" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 06/12/2026 (M3 — trọn vòng thuan_tap_diem_xu_huong): SAP §4 khoá họ «diem_xu_huong» (IPTW, độc quyền của hợp đồng
    # SAP) ⇒ 03_analysis.R gọi diem_xu_huong() (hàm ở 00_setup.R) theo nhóm/hiệp biến của ma trận (ap_diem_xu_huong).
    # Trước bản vá khuôn theo mã chuỗi (thuần tập + RR) sinh Poisson hiệu chỉnh — G6-AUTO-09 chặn vì họ «poisson» không
    # thuộc SAP.
    v["diem_xu_huong"] = (not _loi_hd_pls
                          and "diem_xu_huong" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 06/12/2026 (M4 — trọn vòng rct_nhi_thuc_am): SAP §4 khoá họ «nhi_thuc_am» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R là MASS::glm.nb trên số biến cố, offset log thời gian theo dõi theo vai «thoi_gian» của ma trận
    # (ap_nhi_thuc_am). Trước bản vá khuôn theo mã chuỗi + effect_type (RCT + RR) sinh hồi quy tỷ lệ nhị phân trên một
    # biến đếm — G6-AUTO-09 chặn vì họ không thuộc SAP.
    v["nhi_thuc_am"] = (not _loi_hd_pls
                        and "nhi_thuc_am" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    # 06/12/2026 (M5 — trọn vòng cat_ngang_dong_thuan): SAP §4 khoá họ «dong_thuan» (Bland–Altman + ICC(A,1), độc quyền
    # của hợp đồng SAP) ⇒ 03_analysis.R tính độ chệch + giới hạn đồng thuận trên cặp phép đo của ma trận (kết cục chính
    # = phương pháp cần đánh giá, vai «phep_do_so_sanh» = phương pháp so sánh — ap_dong_thuan). Trước bản vá khuôn theo
    # mã chuỗi cắt ngang sinh ước lượng tỷ lệ + KTC Wilson trên một biến liên tục — G6-AUTO-09 chặn vì họ «proportion»
    # không thuộc SAP.
    v["dong_thuan"] = (not _loi_hd_pls
                       and "dong_thuan" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    if v["dong_thuan"]:
        v["mo_ta_ty_le"] = False  # SAP §4 là đồng thuận, không phải ước lượng tỷ lệ của mã chuỗi cắt ngang
    # 08/12/2026 (việc 3 — trọn vòng thử nghiệm một nhánh): SAP §4 khoá họ «mot_nhanh» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R gọi mot_nhanh() (hàm ở 00_setup.R) trên kết cục đáp ứng của ma trận, p0 và thiết kế Simon của G1 đã
    # chốt (ap_mot_nhanh). Không bản vá này khuôn theo mã chuỗi thuần tập sinh hồi quy theo phơi nhiễm — thử nghiệm một
    # nhánh không có nhóm so sánh.
    v["mot_nhanh"] = (not _loi_hd_pls
                      and "mot_nhanh" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or []))
    if v["mot_nhanh"]:
        v["mo_ta_ty_le"] = False
    # 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): SAP §4 khoá họ «mr» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R gọi mr_hai_mau() (hàm ở 00_setup.R) trên năm cột thống kê tóm tắt theo vai ma trận (ap_mr). Không
    # bản vá này khuôn theo mã chuỗi cắt ngang sinh ước lượng tỷ lệ trên β SNP–kết cục — vô nghĩa với dữ liệu tóm tắt.
    v["mr"] = not _loi_hd_pls and "mr" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    if v["mr"]:
        v["mo_ta_ty_le"] = False
    # 11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): SAP §4 khoá họ «ban_do» (độc quyền của hợp đồng SAP) ⇒
    # 03_analysis.R gọi ban_do_chung_cu() (hàm ở 00_setup.R) trên cột biểu đồ hoá + cột chéo theo vai ma trận
    # (ap_ban_do). Không bản vá này khuôn theo mã chuỗi sr_ma sinh script gộp hiệu ứng metabin — sai mục đích tổng quan
    # phạm vi (không gộp, không thẩm định bắt buộc — Peters 2020, PMID 33038124).
    v["ban_do"] = not _loi_hd_pls and "ban_do" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    if v["ban_do"]:
        v["mo_ta_ty_le"] = False
    # 11/12/2026 (YC-06 — trọn vòng loạt N-of-1): SAP §4 khoá họ «n_cua_1» (độc quyền) ⇒ 03_analysis.R gọi
    # loat_n_cua_1() (hàm ở 00_setup.R) trên các cột hiệu từng chu kỳ theo vai ma trận (ap_n_cua_1). Không bản vá này
    # khuôn RCT kết cục liên tục sinh t-test/hồi quy hai nhóm — loạt N-of-1 không có hai nhóm song song.
    v["n_cua_1"] = not _loi_hd_pls and "n_cua_1" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    if v["n_cua_1"]:
        v["mo_ta_ty_le"] = False
    # 11/12/2026 (YC-06 — trọn vòng gộp mạng lưới): SAP §4 khoá họ «gop_mang_luoi» (độc quyền) ⇒ 03_analysis.R gọi
    # gop_mang_luoi() (hàm ở 00_setup.R) trên năm cột theo vai ma trận (ap_gop_mang_luoi). Không bản vá này khuôn theo
    # mã chuỗi sr_ma sinh script gộp cặp đôi metabin — bỏ so sánh gián tiếp và kiểm tra không nhất quán.
    v["gop_mang_luoi"] = not _loi_hd_pls and "gop_mang_luoi" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh")
                                                                or [])
    if v["gop_mang_luoi"]:
        v["mo_ta_ty_le"] = False
    # 16/12/2026 (loại 3/23 — trọn vòng báo cáo ca): SAP §4 khoá họ «mo_ta_ca» (độc quyền) ⇒ 03_analysis.R gọi
    # dien_tien_ca() (hàm ở 00_setup.R) trên các cột từng mốc theo vai ma trận + ngày mốc G1 (ap_mo_ta_ca). Không bản vá
    # này khuôn mã chuỗi cắt ngang sinh tỷ lệ + KTC Wilson trên MỘT người bệnh (1/1 = 100%, KTC 20,7–100%).
    v["mo_ta_ca"] = not _loi_hd_pls and "mo_ta_ca" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    if v["mo_ta_ca"]:
        v["mo_ta_ty_le"] = False
    # 16/12/2026 (loại 4/23 — trọn vòng đồng thuận Delphi): SAP §4 khoá họ «delphi» (độc quyền) ⇒ 03_analysis.R gọi
    # dong_thuan_delphi() (hàm ở 00_setup.R) trên cột điểm từng mục × vòng theo vai ma trận + quy tắc G1 (ap_delphi).
    # Không bản vá này khuôn mã chuỗi cắt ngang sinh tỷ lệ + KTC Wilson trên một hội đồng chọn có chủ đích.
    v["delphi"] = not _loi_hd_pls and "delphi" in (HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh") or [])
    if v["delphi"]:
        v["mo_ta_ty_le"] = False
    # 15/12/2026 (pilot_feasibility — trọn vòng rct_thi_diem): SAP §4 của thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI khoá DUY
    # NHẤT họ «proportion» (tỷ lệ chỉ số khả thi + KTC Wilson, không kiểm định — Thabane 2010, PMID 20053272) ⇒
    # 03_analysis.R ước lượng tỷ lệ, chung và theo nhóm. Không bản vá này khuôn RCT theo effect_type (PREVALENCE không
    # thuộc nhánh nào) rơi về Cox/Kaplan–Meier — G6-AUTO-09 chặn vì họ «cox» không thuộc SAP.
    v["thi_diem_ty_le"] = la_thi_diem_ty_le(
        design_code, None if _loi_hd_pls else HD.truong(_hd_pls, "phan_tich_chinh", "ho_mo_hinh"))
    if (v["mo_ta_ty_le"] or v["pls_sem"] or v["paired"] or v["dong_thuan"] or v["mot_nhanh"] or v["mr"]
            or v["ban_do"] or v["n_cua_1"] or v["gop_mang_luoi"] or v["mo_ta_ca"] or v["delphi"]
            or design_code in ("sr_ma", "qualitative")):
        v["detection_log"] = [(("ℹ️  Thiết kế không có biến phơi nhiễm cấp cá nhân (trước–sau ghép cặp — mỗi người là "
                                "đối chứng của chính mình)") if v["paired"] else
                               ("ℹ️  Thiết kế không có biến phơi nhiễm cấp cá nhân (đồng thuận hai phương pháp đo — mỗi "
                                "người được đo bằng cả hai)") if v["dong_thuan"] else
                               ("ℹ️  Thiết kế không có biến phơi nhiễm cấp cá nhân (thử nghiệm một nhánh — mọi người "
                                "nhận cùng can thiệp, so với p0 định trước)") if v["mot_nhanh"] else
                               ("ℹ️  Đơn vị phân tích là biến thể di truyền (ngẫu nhiên Mendel hai mẫu trên thống kê "
                                "tóm tắt) — không có người tham gia trong dữ liệu") if v["mr"] else
                               ("ℹ️  Đơn vị phân tích là NGUỒN chứng cứ (tổng quan phạm vi — mỗi dòng một nguồn đã biểu "
                                "đồ hoá) — không có người tham gia trong dữ liệu") if v["ban_do"] else
                               ("ℹ️  Thiết kế không có biến phơi nhiễm cấp cá nhân (loạt thử nghiệm N-of-1 — mỗi người "
                                "nhận cả A và B qua các chu kỳ, là đối chứng của chính mình)") if v["n_cua_1"] else
                               ("ℹ️  Đơn vị phân tích là NGHIÊN CỨU hai nhánh (gộp mạng lưới — mỗi dòng một so sánh "
                                "trực tiếp) — không có người tham gia trong dữ liệu") if v["gop_mang_luoi"] else
                               ("ℹ️  Thiết kế không có biến phơi nhiễm (báo cáo ca lâm sàng — một người bệnh, mô tả "
                                "diễn tiến theo dòng thời gian)") if v["mo_ta_ca"] else
                               ("ℹ️  Thiết kế không có biến phơi nhiễm (đồng thuận chuyên gia Delphi — hội đồng chấm "
                                "từng mục qua các vòng)") if v["delphi"] else
                               "ℹ️  Thiết kế không có biến phơi nhiễm cấp cá nhân (mô tả/tổng hợp/định tính)"
                               if str(d).lstrip("⚠️ ").startswith("Không tự phát hiện exposure ") else d)
                              for d in v.get("detection_log") or []]

    # VÁ 04/10/2026 (G6-08/G6-09): kết cục chính, nhóm con, ngưỡng tuổi THEO SAP — dictionary chỉ cho tên biến.
    tham_so_sap = doc_tham_so_sap(sap_text, v.get("all_vars") or [])
    kc_sap = tham_so_sap["ket_cuc_chinh"]
    ten_goc = {str(x).lower(): str(x) for x in (v.get("all_vars") or [])}
    # F1 (14/11/2026): biến PHÁI SINH có công thức hợp lệ trong _bien-phai-sinh.csv cũng là biến «đã biết» — tính TẤT
    # ĐỊNH bằng tools/bien_phai_sinh.py trong run_stats_analysis.py (kết cục chính BTM `xn_du` là biến phái sinh;
    # trước bản vá G6-AUTO-04 chặn oan). Biến chưa có công thức/lỗi công thức KHÔNG được tính là đã biết.
    _ps, _loi_ps = bien_phai_sinh_da_biet(out, study)
    if _loi_ps:
        v["detection_log"].append(f"⚠️  _bien-phai-sinh.csv chưa dùng được: {_loi_ps}")
    for _t in _ps:
        ten_goc.setdefault(_t.lower(), _t)
    if _ps:
        v["bien_phai_sinh"] = _ps
    if kc_sap and kc_sap in ten_goc and kc_sap != str(v.get("outcome") or "").lower():
        v["detection_log"].append(f"✅ Kết cục chính THEO SAP §2: {ten_goc[kc_sap]} (thay biến dò được: {v['outcome']})")
        v["outcome"] = ten_goc[kc_sap]
        if ten_goc[kc_sap] in (v.get("bien_phai_sinh") or {}):
            v["detection_log"].append(
                f"   ↳ `{ten_goc[kc_sap]}` là BIẾN PHÁI SINH ({v['bien_phai_sinh'][ten_goc[kc_sap]]}) — run_stats_analysis.py "
                "tính từ _bien-phai-sinh.csv; phân tích chính DỪNG nếu công thức chưa được thống kê viên/PI duyệt")
    elif kc_sap and kc_sap not in ten_goc:
        v["detection_log"].append(f"⚠️  SAP §2 khai kết cục chính `{kc_sap}` nhưng dictionary G5 KHÔNG có biến này — "
                                  "G6-AUTO-04 sẽ chặn tới khi khớp. Nếu là biến DẪN XUẤT (vd tính từ câu hỏi gốc): "
                                  "khai CÔNG THỨC ở cột cong_thuc của _bien-phai-sinh.csv theo đúng quy tắc SAP "
                                  "(docs/BIEN-PHAI-SINH.md; trường calc KHÔNG được tính khi nhập Excel/SPSS); "
                                  "nếu SAP ghi sai tên: sửa SAP bằng dòng SAP AMENDMENT và ký lại G4")
    v["nhom_con_sap"] = tham_so_sap["nhom_con"]
    v["nguong_tuoi_sap"] = tham_so_sap["nguong_tuoi"]
    # THÊM 15/11/2026 (giả lập RCT lần 2, N6): biến phân nhóm + hiệp biến THEO SAP §5 đã khoá — script R, CLI Python
    # và cú pháp SPSS xem trước cùng đọc `v`. SAP chưa điền/viết văn xuôi ⇒ giữ biến dò từ dictionary (log A7 nói rõ).
    ap_bien_sap_5(v, sap_text, ten_goc)
    _ly_do_vai_tro = ap_vai_tro_ma_tran(v, out, study, ten_goc, design_code)
    if not _ly_do_vai_tro and v.get("paired"):
        _ly_do_vai_tro = ap_cap_truoc_sau(v)
    if not _ly_do_vai_tro and v.get("do_lap"):
        _ly_do_vai_tro = ap_do_lap(v, out)
    if not _ly_do_vai_tro and v.get("canh_tranh"):
        _ly_do_vai_tro = ap_canh_tranh(v)
    if not _ly_do_vai_tro and v.get("ca_thuan_tap"):
        _ly_do_vai_tro = ap_ca_thuan_tap(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("sccs"):
        _ly_do_vai_tro = ap_sccs(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("sinh_thai"):
        _ly_do_vai_tro = ap_sinh_thai(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("di_truyen"):
        _ly_do_vai_tro = ap_di_truyen(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("giai_thua"):
        _ly_do_vai_tro = ap_giai_thua(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("diem_xu_huong"):
        _ly_do_vai_tro = ap_diem_xu_huong(v, out, effect_type)
    if not _ly_do_vai_tro and v.get("nhi_thuc_am"):
        _ly_do_vai_tro = ap_nhi_thuc_am(v, sap_text)
    if not _ly_do_vai_tro and v.get("dong_thuan"):
        _ly_do_vai_tro = ap_dong_thuan(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("mot_nhanh"):
        _ly_do_vai_tro = ap_mot_nhanh(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("mr"):
        _ly_do_vai_tro = ap_mr(v)
    if not _ly_do_vai_tro and v.get("ban_do"):
        _ly_do_vai_tro = ap_ban_do(v)
    if not _ly_do_vai_tro and v.get("n_cua_1"):
        _ly_do_vai_tro = ap_n_cua_1(v)
    if not _ly_do_vai_tro and v.get("gop_mang_luoi"):
        _ly_do_vai_tro = ap_gop_mang_luoi(v)
    if not _ly_do_vai_tro and v.get("mo_ta_ca"):
        _ly_do_vai_tro = ap_mo_ta_ca(v, _study_meta_g6(out))
    if not _ly_do_vai_tro and v.get("delphi"):
        _ly_do_vai_tro = ap_delphi(v, _study_meta_g6(out))
    if not _ly_do_vai_tro:  # 06/12/2026: cột biến cố Cox theo ma trận (vai «su_kien») — không lấy biến thời gian
        _ly_do_vai_tro = ap_su_kien_cox(v, design_code, effect_type)
    if _ly_do_vai_tro:
        print(f"\n🚧 G6 DỪNG: {_ly_do_vai_tro}")
        for _dong in v.get("detection_log") or []:
            print(f"     {_dong}")
        print("  Cần bác sĩ kiểm chứng.")
        raise SystemExit(GC.EXIT_BLOCKED)
    _reject_if_variable_names_invalid(v)
    if v["outcome_ordinal"] and design_code == "cross_sectional":
        print("  → Kết cục    : THỨ BẬC theo SAP đã khoá → 03_analysis.R dùng "
              "proportional odds (cOR), không gộp nhị phân ở phân tích chính")
        if not v.get("outcome_levels"):
            print("     ⚠️  SAP khai mô hình thứ bậc nhưng dictionary chưa đọc được "
                  "số mức của kết cục — kiểm tra cột Choices của biến kết cục.")

    print(f"  → Phơi nhiễm : {_nhan_phoi_nhiem(v)}")
    print(f"  → Kết cục    : {v['outcome']}")
    if v.get("su_kien_col"):
        print(f"  → Biến cố    : {v['su_kien_col']} (1 = biến cố, 0 = kiểm duyệt — ma trận, vai «su_kien»)")
    print(f"  → Thời gian  : {v['time_col']}")
    print(f"  → Covariates : {_nhan_hiep_bien_v(v['covariates'], design_code, v)}")
    print("  → Detection log:")
    for log_line in v["detection_log"]:
        print(f"     {log_line}")

    # ─── Sinh R scripts ───
    print("\n  🔧 Sinh R scripts với tên biến thật...")
    r03 = R_ANALYSIS_MAP_FUNC(design_code, v, n_adjusted, alpha, power, effect_val, effect_type)

    r01 = hau_xu_ly_script_r(make_r01_cleaning(v, design_code, out, study), study)
    r02 = hau_xu_ly_script_r(make_r02_tables(v, design_code), study)
    r03 = bat_dong_thi_hanh(hau_xu_ly_script_r(r03, study, tham_so_sap["ket_cuc_phu"], la_03=True))
    # THÊM 12/11/2026 (nhóm B, B2): SAP §4 GỌI postStratify( ⇒ sinh script R `survey` cho trọng số hậu phân tầng,
    # KTC Wilson trên n hiệu dụng, độ nhạy svyolr và giới hạn người bỏ về (SAP §9) — trước đây G6 không sinh dòng nào.
    ts_trong_so = TSS.doc_tham_so_trong_so(sap_text, v)
    r04 = TSS.make_r04_trong_so(study, ts_trong_so) if ts_trong_so["can_trong_so"] else {}
    if r04:
        r04[TSS.TEP_CHAY] = hau_xu_ly_script_r(r04[TSS.TEP_CHAY], study)
        print(f"  → SAP §4 đòi trọng số hậu phân tầng ⇒ sinh {TSS.TEP_CHAY} + {TSS.TEP_HAM}"
              + (f" (⚠️ chưa rút được: {', '.join(ts_trong_so['thieu'])})" if ts_trong_so["thieu"] else ""))
    goi_r = goi_r_cho_script(r01, r02, r03, *r04.values())   # F14: 00_setup.R cài đúng gói các script này gọi
    scripts_to_write = {
        "00_setup.R":    make_r00_setup(study, tham_so_sap["seed"], tham_so_sap["seed_khong_ap_dung"],
                                        tham_so_sap["r_version"], alpha_sap, tham_so_sap["alpha_khong_ap_dung"],
                                        packages=goi_r,
                                        # 06/12/2026 (M3): IPTW — hàm diem_xu_huong() mà 03_analysis.R gọi
                                        ham_r=ham_r_setup(v)),
        "01_cleaning.R": r01,
        "02_tables.R":   r02,
        "03_analysis.R": r03,
        **r04,
    }
    # SAP không còn đòi trọng số (vd sửa đổi SAP) ⇒ dọn script 04 cũ DO CHÍNH BỘ SINH NÀY tạo (nhận bằng dòng đầu).
    for ten_cu in (TSS.TEP_HAM, TSS.TEP_CHAY):
        p_cu = scripts_dir / ten_cu
        if ten_cu not in scripts_to_write and p_cu.exists() and \
                p_cu.read_text(encoding="utf-8", errors="replace").startswith(TSS.DAU_TEP):
            p_cu.unlink()
            print(f"  → Dọn {ten_cu} cũ: SAP §4 hiện hành không gọi postStratify")

    generated_paths = []
    for filename, code in scripts_to_write.items():
        p = scripts_dir / filename
        p.write_text(code, encoding="utf-8", newline="\n")
        generated_paths.append(str(p))
        print(f"  → {filename} ({len(code)//1024 or 1}KB)")

    # ─── Sinh Python CLI analysis ───
    print("\n  🐍 Sinh run_analysis_cli.py (Python CLI đầy đủ)...")
    cli_code = make_run_analysis_cli(v, n_adjusted, study, design_code, effect_type)
    cli_path = scripts_dir / "run_analysis_cli.py"
    cli_path.write_text(cli_code, encoding="utf-8", newline="\n")
    generated_paths.append(str(cli_path))
    print(f"  → run_analysis_cli.py ({len(cli_code)//1024}KB)")

    # ─── Sinh sensitivity analysis ───
    print("  🔬 Sinh sensitivity_analysis.py...")
    sens_code = make_sensitivity_analysis(v, study, design_code, effect_type)
    sens_path = scripts_dir / "sensitivity_analysis.py"
    sens_path.write_text(sens_code, encoding="utf-8", newline="\n")
    generated_paths.append(str(sens_path))
    print(f"  → sensitivity_analysis.py ({len(sens_code)//1024}KB)")

    # ─── Sinh artifact A7 ───
    all_scripts_text = "\n".join(scripts_to_write.values()) + cli_code + sens_code
    artifact = generate_artifact(
        study, topic, design_code, reporting_std,
        n_adjusted, alpha, power, effect_val, effect_type,
        g4_status, run_date, scripts_dir, v,
        g4_khoa=g4_locked, g4_nguon=g4_nguon, tham_so_sap=tham_so_sap, goi_r=goi_r,
    )

    if r04:
        artifact += TSS.doan_a7(ts_trong_so)
    # THÊM 14/11/2026 (bác sĩ chọn mục 5): cú pháp SPSS XEM TRƯỚC cạnh script R — cùng đặc tả (tên biến thật, SAP).
    # Kiểm chéo bằng phần mềm thứ hai; bộ chấm G6 chỉ đọc .R/.py nên tệp .sps không đổi hợp đồng cổng. Lỗi ở đây
    # KHÔNG được làm hỏng việc sinh script G6.
    spss_paths = []
    try:
        import cau_noi_spss as CNS  # noqa: PLC0415

        if v.get("do_lap"):  # 06/12/2026: đo lặp — cú pháp SPSS MIXED/GENLIN do chay_sap_g6 --kiem-cheo sinh
            sps, cb_sps = {}, ["đo lặp: cú pháp SPSS (VARSTOCASES + MIXED/GENLIN) do chay_sap_g6 --kiem-cheo sinh theo "
                               "đặc tả SAP, không có bản xem trước theo mô hình hồi quy"]
        elif v.get("canh_tranh"):  # 06/12/2026 (M2): SPSS không có Fine–Gray gốc — COXREG theo nguyên nhân do kiểm chéo
            sps, cb_sps = {}, ["nguy cơ cạnh tranh: cú pháp SPSS (COXREG theo nguyên nhân cho từng loại biến cố) do "
                               "chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP; Fine–Gray và Aalen–Johansen chỉ R kiểm "
                               "chéo — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): SPSS không có Cox có trọng số + vững gốc — MATRIX
            sps, cb_sps = {}, ["ca–thuần tập: cú pháp SPSS (MATRIX — Newton–Raphson Cox Breslow có trọng số Prentice "
                               "và Barlow, sai số chuẩn vững theo người) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP; "
                               "COXREG không nhận dạng đếm có trọng số — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("sccs"):  # 17/12/2026 (loại 10/23): SPSS không có Poisson có điều kiện theo người gốc — MATRIX
            sps, cb_sps = {}, ["chuỗi ca tự đối chứng: cú pháp SPSS (MATRIX — Newton–Raphson hợp lý đa thức trong từng "
                               "người, tương đương Poisson có điều kiện với offset log số ngày) do chay_sap_g6 "
                               "--kiem-cheo sinh theo đặc tả SAP — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("giai_thua"):  # 17/12/2026 (loại 13/23): REGRESSION theo hai yếu tố + mô hình tương tác
            sps, cb_sps = {}, ["thử nghiệm giai thừa: cú pháp SPSS (REGRESSION của kết cục theo yếu tố A, yếu tố B và "
                               "hiệp biến, rồi mô hình có số hạng tích A × B — bảng «Coefficients» qua OMS) do "
                               "chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem trước theo mô hình hồi "
                               "quy một biến nhóm"]
        elif v.get("di_truyen"):  # 17/12/2026 (loại 12/23): LOGISTIC REGRESSION theo số bản sao alen + kiểm HWE
            sps, cb_sps = {}, ["nghiên cứu liên quan di truyền: cú pháp SPSS (LOGISTIC REGRESSION với số bản sao alen "
                               "thứ yếu là hiệp biến liên tục, CROSSTABS tần số kiểu gen và kiểm định xu hướng "
                               "Cochran–Armitage) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem "
                               "trước theo mô hình hồi quy"]
        elif v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): GENLIN NEGBIN có offset — cú pháp do kiểm chéo sinh
            sps, cb_sps = {}, ["nghiên cứu sinh thái: cú pháp SPSS (GENLIN DISTRIBUTION=NEGBIN(MLE) LINK=LOG, OFFSET = "
                               "log số ca kỳ vọng, INITIAL từ bộ máy) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — "
                               "không có bản xem trước theo mô hình hồi quy"]
        elif v.get("diem_xu_huong"):  # 06/12/2026 (M3): IPTW — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["điểm xu hướng IPTW: cú pháp SPSS (LOGISTIC REGRESSION cho điểm xu hướng + GENLIN có trọng "
                               "số, COVB=ROBUST) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem trước "
                               "theo mô hình hồi quy"]
        elif v.get("nhi_thuc_am"):  # 06/12/2026 (M4): nhị thức âm — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["kết cục đếm nhị thức âm: cú pháp SPSS (GENLIN DISTRIBUTION=NEGBIN(MLE) LINK=LOG, OFFSET "
                               "= log thời gian theo dõi) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản "
                               "xem trước theo mô hình hồi quy"]
        elif v.get("dong_thuan"):  # 06/12/2026 (M5): đồng thuận — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["đồng thuận hai phương pháp đo: cú pháp SPSS (COMPUTE hiệu/trung bình, DESCRIPTIVES cho độ "
                               "chệch và ĐLC hiệu, REGRESSION hiệu theo trung bình, RELIABILITY /ICC=MODEL(RANDOM) "
                               "TYPE(ABSOLUTE)) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem trước "
                               "theo mô hình hồi quy"]
        elif v.get("mot_nhanh"):  # 08/12/2026 (việc 3): một nhánh — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["thử nghiệm một nhánh: cú pháp SPSS (AGGREGATE số đáp ứng, CDF.BINOM/PDF.BINOM cho p theo "
                               "thứ tự giai đoạn, IDF.BETA cho Clopper–Pearson, chia đôi cho KTC/trung vị) do chay_sap_g6 "
                               "--kiem-cheo sinh theo đặc tả SAP — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): gộp mạng lưới — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["gộp mạng lưới: cú pháp SPSS (MATRIX — bình phương tối thiểu có trọng số trên các so "
                               "sánh, τ² mô men, hiệu ứng ngẫu nhiên; AGGREGATE theo thiết kế cho Q trong thiết kế) do "
                               "chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("thi_diem_ty_le"):  # 15/12/2026: thí điểm/khả thi — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["thử nghiệm thí điểm/khả thi: cú pháp SPSS (AGGREGATE số đạt và mẫu số từng chỉ số khả "
                               "thi, chung và theo nhóm; COMPUTE KTC Wilson) do chay_sap_g6 --kiem-cheo sinh theo đặc tả "
                               "SAP — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("delphi"):  # 16/12/2026 (loại 4/23): đồng thuận Delphi — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["đồng thuận Delphi: cú pháp SPSS (COMPUTE cờ chấm 7–9 và 1–3, AGGREGATE NU/MEAN/MEDIAN "
                               "từng mục × vòng, đếm phân loại vòng cuối) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP "
                               "— không có bản xem trước theo mô hình hồi quy"]
        elif v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): báo cáo ca — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["báo cáo ca lâm sàng: cú pháp SPSS (COMPUTE giá trị đầu/cuối/thay đổi, MIN/MAX/NVALID "
                               "từng chỉ số trên một dòng) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản "
                               "xem trước theo mô hình hồi quy"]
        elif v.get("n_cua_1"):  # 11/12/2026 (YC-06): loạt N-of-1 — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["loạt thử nghiệm N-of-1: cú pháp SPSS (MEAN/SD/NVALID từng người, IDF.T cho KTC, "
                               "AGGREGATE gộp sang tập đã DATASET DECLARE, CDF.T cho p) do chay_sap_g6 --kiem-cheo sinh "
                               "theo đặc tả SAP — không có bản xem trước theo mô hình hồi quy"]
        elif v.get("ban_do"):  # 11/12/2026 (YC-06): bản đồ chứng cứ — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["tổng quan phạm vi: cú pháp SPSS (FREQUENCIES, CROSSTABS và AGGREGATE đếm theo nhóm sang "
                               "tập đã DATASET DECLARE) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP — không có bản xem "
                               "trước theo mô hình hồi quy"]
        elif v.get("mr"):  # 10/12/2026 (YC-06): ngẫu nhiên Mendel — cú pháp SPSS do kiểm chéo sinh theo đặc tả
            sps, cb_sps = {}, ["ngẫu nhiên Mendel hai mẫu: cú pháp SPSS (AGGREGATE dạng đóng của IVW, Q, MR-Egger có trọng "
                               "số; SORT + CSUM cho trung vị có trọng số) do chay_sap_g6 --kiem-cheo sinh theo đặc tả SAP "
                               "— không có bản xem trước theo mô hình hồi quy"]
        elif v.get("paired"):  # 05/12/2026: bản xem trước theo mô hình hồi quy không có cho ghép cặp — không sinh sai
            sps, cb_sps = {}, ["trước–sau ghép cặp: cú pháp SPSS (McNemar / T-TEST PAIRS) do chay_sap_g6 --kiem-cheo sinh "
                               "theo đặc tả SAP, không có bản xem trước theo mô hình hồi quy"]
        else:
            sps, cb_sps = CNS.sps_tu_tu_dien(
                study, out, v, ts_trong_so, design_code, sinh_ton=_is_cox_like(design_code, effect_type)
            )
        for ten_cu in (CNS.TEP_SPS_G6, CNS.TEP_SPS_G6_BS):
            p_cu = scripts_dir / ten_cu
            if ten_cu not in sps and p_cu.exists() and "BẢN XEM TRƯỚC do run_g6_auto.py" in p_cu.read_text(
                encoding="utf-8", errors="replace"
            )[:300]:
                p_cu.unlink()
        for ten_sps, code in sps.items():
            (scripts_dir / ten_sps).write_text(code, encoding="utf-8", newline="\n")
            spss_paths.append(str(scripts_dir / ten_sps))
        if sps:
            artifact += CNS.doan_a7_spss(list(sps), cb_sps)
            print(f"  → SPSS xem trước: {', '.join(sps)}")
        else:
            print(f"  → SPSS xem trước: bỏ qua ({'; '.join(cb_sps)})")
    except Exception as _exc:  # noqa: BLE001 — cú pháp phụ không được giết cổng sinh
        print(f"  ⚠ Không sinh được cú pháp SPSS xem trước: {_exc}")
    md_path = out / f"G6_A7_ANALYSIS_SCRIPTS_{study}.md"
    md_path.write_text(artifact, encoding="utf-8", newline="\n")
    print(f"\n  → A7 Markdown: {md_path.name} ({len(artifact)//1024}KB)")

    # ─── Guardrail ───
    errors, warnings_list = guardrail(artifact, all_scripts_text)
    print("\n  --- Guardrail R1–R7 ---")
    for w in warnings_list:
        print(f"  {w}")
    for e in errors:
        print(f"  {e}")
    status = "✅ PASS" if not errors else f"⚠ {len(errors)} LỖI"
    print(f"  → Guardrail: {status}")

    # ─── Xuất DOCX ───
    docx_path = out / f"G6_A7_ANALYSIS_SCRIPTS_{study}.docx"
    ok = write_docx(artifact, docx_path)
    print(f"  → DOCX: {'OK — ' + docx_path.name if ok else 'Bỏ qua (python-docx chưa cài)'}")

    # ─── G6 checkpoint ───
    checkpoint = {
        "gate":              "G6",
        "study":             study,
        "run_date":          run_date,
        "version":           "2.0-75pct",
        "design_code":       design_code,
        "reporting_std":     reporting_std,
        "g4_was_locked":     g4_locked,
        "g4_lock_source":    g4_nguon,
        "g4_status":         g4_status,
        "tham_so_sap":       tham_so_sap,
        # THÊM 15/11/2026 (N6): biến phân nhóm + hiệp biến rút từ SAP §5 (None = SAP chưa điền/văn xuôi, giữ biến dò)
        "bien_sap_5":        v.get("bien_sap_5"),
        "redcap_csv":        str(redcap_csv),
        "variables_detected": {
            "exposure":   v["exposure"],
            "outcome":    v["outcome"],
            "time_col":   v["time_col"],
            "covariates": v["covariates"],
            # THÊM 2026-09-01 — dấu vết nhánh thứ bậc cho G7/audit đọc lại:
            "outcome_ordinal": bool(v.get("outcome_ordinal")),
            "outcome_levels":  v.get("outcome_levels", []),
            "cluster_col":     v.get("cluster_col"),
            # 05/12/2026: trước–sau ghép cặp — cặp lần đo theo ma trận (MT-13) và kiểu kết cục
            "paired":          bool(v.get("paired")),
            # 06/12/2026: đo lặp — cột theo ma trận (MT-14), thời điểm theo lịch G1
            "do_lap":          bool(v.get("do_lap")),
            "cot_lan_do":      v.get("cot_lan_do"),
            "moc_lan_do":      v.get("moc_lan_do"),
            "cap_truoc":       v.get("cap_truoc"),
            "ket_cuc_kieu":    v.get("ket_cuc_kieu"),
            # 06/12/2026 (M2): nguy cơ cạnh tranh — mã sự kiện 0/1/2 theo ma trận (vai «su_kien»)
            "canh_tranh":      bool(v.get("canh_tranh")),
            # 06/12/2026: cột biến cố theo ma trận (vai «su_kien») — Cox 0/1 (ap_su_kien_cox) hoặc cạnh tranh 0/1/2 (M2)
            "su_kien_col":     v.get("su_kien_col"),
            # 06/12/2026 (M3): IPTW — kiểu kết cục + ước lượng đích (ap_diem_xu_huong)
            "diem_xu_huong":   bool(v.get("diem_xu_huong")),
            "iptw_kieu":       v.get("iptw_kieu"),
            "iptw_uoc_luong":  v.get("iptw_uoc_luong"),
            # 06/12/2026 (M4): nhị thức âm — thời gian theo dõi (offset log) theo ma trận (vai «thoi_gian»)
            "nhi_thuc_am":     bool(v.get("nhi_thuc_am")),
            "nb_thoi_gian":    v.get("nb_thoi_gian"),
            # 06/12/2026 (M5): đồng thuận — phương pháp so sánh (vai «phep_do_so_sanh») + ngưỡng Δ định trước
            "dong_thuan":      bool(v.get("dong_thuan")),
            "dt_phuong_phap_b": v.get("dt_phuong_phap_b"),
            "dt_nguong":       v.get("dt_nguong"),
            # 08/12/2026 (việc 3): một nhánh — p0 + thiết kế Simon (G1 đã chốt) + cột giai đoạn (vai «giai_doan»)
            "mot_nhanh":       bool(v.get("mot_nhanh")),
            "mn_p0":           v.get("mn_p0"),
            "mn_thiet_ke":     v.get("mn_thiet_ke"),
            "mn_giai_doan":    v.get("mn_giai_doan"),
            # 10/12/2026 (YC-06): ngẫu nhiên Mendel — năm cột theo vai ma trận
            "mr":              bool(v.get("mr")),
            "mr_cot":          ({k: v.get(f"mr_{k}") for k in ("snp", "beta_x", "se_x", "beta_y", "se_y")}
                                if v.get("mr") else None),
            # 11/12/2026 (YC-06): tổng quan phạm vi — cột biểu đồ hoá + cột chéo theo vai ma trận
            "ban_do":          bool(v.get("ban_do")),
            "bd_cot":          ({"cot": v.get("bd_cot"), "cot_cheo": v.get("bd_cot_cheo")}
                                if v.get("ban_do") else None),
            # 11/12/2026 (YC-06): loạt N-of-1 — cột hiệu từng chu kỳ + cột mã người theo vai ma trận
            "n_cua_1":         bool(v.get("n_cua_1")),
            "n1_cot":          ({"cot_chu_ky": v.get("n1_cot"), "nhan_nguoi": v.get("n1_nhan")}
                                if v.get("n_cua_1") else None),
            # 16/12/2026 (loại 3/23): báo cáo ca — cột từng mốc + ngày mốc G1 + cột chỉ số phụ
            "mo_ta_ca":        bool(v.get("mo_ta_ca")),
            "ca_cot":          ({"cot_moc": v.get("ca_cot"), "ngay_moc": v.get("ca_ngay"), "cot_phu": v.get("ca_phu")}
                                if v.get("mo_ta_ca") else None),
            # 16/12/2026 (loại 4/23): đồng thuận Delphi — cột điểm từng mục × vòng + quy tắc G1
            # 17/12/2026 (loại 8/23): ca–thuần tập — cờ tiểu thuần tập theo ma trận + N thuần tập nguồn G1
            "ca_thuan_tap":    bool(v.get("ca_thuan_tap")),
            "ctt_cot":         ({"tieu_thuan_tap": v.get("ctt_s"), "n_thuan_tap": v.get("ctt_N")}
                                if v.get("ca_thuan_tap") else None),
            # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — ba cột ngày theo ma trận + cửa sổ nguy cơ G1
            "sccs":            bool(v.get("sccs")),
            "sccs_cot":        ({"quan_sat": v.get("time_col"), "bien_co": v.get("outcome"),
                                 "phoi_nhiem": v.get("exposure"), "cua_so": list(v.get("sccs_cs") or ())}
                                if v.get("sccs") else None),
            # 17/12/2026 (loại 13/23): thử nghiệm giai thừa — kết cục + hai yếu tố theo ma trận
            "giai_thua":       bool(v.get("giai_thua")),
            "gt_cot":          ({"outcome": v.get("outcome"), "yeu_to_a": v.get("exposure"),
                                 "yeu_to_b": v.get("gt_yeu_to_b"), "covariates": list(v.get("covariates") or [])}
                                if v.get("giai_thua") else None),
            # 17/12/2026 (loại 12/23): liên quan di truyền — nhóm bệnh–chứng + cột kiểu gen theo ma trận
            "di_truyen":       bool(v.get("di_truyen")),
            "dt_cot":          ({"nhom": v.get("outcome"), "kieu_gen": v.get("dt_kieu_gen"),
                                 "covariates": list(v.get("covariates") or [])} if v.get("di_truyen") else None),
            # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — cột khu vực theo ma trận + Δ G1
            "sinh_thai":       bool(v.get("sinh_thai")),
            "st_cot":          ({"outcome": v.get("outcome"), "ky_vong": v.get("st_ky_vong"),
                                 "phoi_nhiem": v.get("exposure"), "covariates": list(v.get("covariates") or []),
                                 "delta": v.get("st_delta")} if v.get("sinh_thai") else None),
            "delphi":          bool(v.get("delphi")),
            "dp_cot":          ({"cot_muc": v.get("dp_cot"), "so_vong": v.get("dp_vong"),
                                 "nguong_dong_thuan": v.get("dp_nguong"), "n_moi": v.get("dp_moi")}
                                if v.get("delphi") else None),
            # 15/12/2026: thử nghiệm ngẫu nhiên thí điểm/khả thi — SAP §4 chỉ ước lượng tỷ lệ chỉ số khả thi
            "thi_diem_ty_le":  bool(v.get("thi_diem_ty_le")),
            # 11/12/2026 (YC-06): gộp mạng lưới — năm cột theo vai ma trận
            "gop_mang_luoi":   bool(v.get("gop_mang_luoi")),
            "nm_cot":          ({k: v.get(f"nm_{k}") for k in ("nhan", "can_thiep_1", "can_thiep_2", "hieu_ung",
                                                                "sai_so")} if v.get("gop_mang_luoi") else None),
        },
        "scripts_generated": generated_paths,
        "n_scripts":         len(generated_paths),
        # THÊM 14/11/2026: tham số trọng số đã rút từ SAP (cầu nối SPSS dùng lại — Complex Samples) + cú pháp SPSS
        "trong_so":          ts_trong_so,
        "spss_cu_phap":      spss_paths,
        "python_cli":        str(cli_path),
        "sensitivity_script": str(sens_path),
        "guardrail":         status,
        "automation_level":  "75%",
        "pending":           "Cần dữ liệu thật + DB locked (G5) để chạy Python CLI và uncomment R scripts",
        "next_gate":         "G7 — Viết bản thảo (sau khi có kết quả phân tích thật)",
        "artifact":          str(md_path),
    }
    cp_path = out / "G6_checkpoint.json"
    cp_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    # HỢP ĐỒNG CHẤT LƯỢNG G6 (PHA R LÔ R1, 15/08/2026) — tự chạy như G3/G8:
    # đối chiếu script ↔ SAP đã khoá (seed/alpha/kết cục/subgroup/thứ tự khoá).
    # CỐ Ý không đổi exit-code của run_g6_auto (hợp đồng cũ nhiều test dựa vào);
    # kết quả in ra + ghi G6_QUALITY_REPORT.{json,md} + checkpoint["quality_gate"].
    try:
        _bao = G6Q.evaluate_study(study, out, repo_root=BASE)
        print(f"\n🔎 G6 QUALITY: {_bao['status']} (chi tiết: G6_QUALITY_REPORT.md)")
    except Exception as _exc:  # noqa: BLE001 — lớp chấm không được giết cổng sinh
        print(f"\n⚠ G6 QUALITY không chạy được: {_exc} — chạy tay: python3 tools/g6_quality_gate.py --study {study}")
    print(f"\n💾 Checkpoint: {cp_path.name}")

    # ─── Tóm tắt ───
    print("\n✅ G6 NÂNG CẤP — Mức tự động: 75%")
    print(f"   Đề tài    : {study}")
    print(f"   Design    : {design_code} | Chuẩn: {reporting_std}")
    print(f"   Biến      : {v['exposure']} / {v['outcome']} / {v['time_col']}")
    print(f"   Covariates: {', '.join(v['covariates']) if v['covariates'] else 'fallback'}")
    print(f"   Scripts   : {len(generated_paths)} files tại {scripts_dir}")
    print("     - 4 R scripts (tên biến thật)")
    print("     - run_analysis_cli.py (Python — chạy ngay khi có CSV)")
    print("     - sensitivity_analysis.py (CC vs MI, subgroup, E-value)")
    print(f"   G4 Locked : {'✅ Đã khóa SAP (sổ cái + G4 PASS)' if g4_locked else '⚠️ CHƯA khóa thật'}")
    print(f"   Guardrail : {status}")
    print("   Bước tiếp : Khóa DB (G5) → python run_analysis_cli.py --data <CSV> → G7")

    # Vá 2026-07-11 (vòng 9): trước đây banner "NÂNG CẤP" in vô điều kiện + exit code luôn
    # 0 dù guardrail có lỗi thật — checkpoint ĐÃ ghi đúng "guardrail": status, nhưng process
    # exit code không phản ánh, nên chạy trực tiếp (không qua run_pipeline.py) sẽ tưởng nhầm
    # là xong. Đối xứng cách G3/G4/G9 đã làm.
    if errors:
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)


def ap_diem_xu_huong(v: dict, out: Path, effect_type: str) -> Optional[str]:
    """06/12/2026 (M3 — trọn vòng thuan_tap_diem_xu_huong): SAP §4 khoá họ «diem_xu_huong» (IPTW) ⇒ nhóm điều trị/phơi
    nhiễm 0/1 (biến phơi nhiễm theo ma trận/SAP §5), các biến của mô hình điểm xu hướng là hiệp biến theo ma trận/SAP §5
    (biến gây nhiễu định trước — BẮT BUỘC, không có thì IPTW không cân bằng gì), kiểu kết cục theo G3 (nhị phân ⇒ hiệu
    nguy cơ chính + RR/OR; MD ⇒ hiệu trung bình), ước lượng đích ATE/ATT theo `gate_params.G1.bien_the_thiet_ke.
    uoc_luong` (từ khoá đầu tiên; không khai ⇒ ATE như bộ máy). Trước bản vá khuôn theo mã chuỗi (thuần tập + RR) sinh
    Poisson hiệu chỉnh — G6-AUTO-09 chặn vì họ «poisson» không thuộc SAP §4. Trả lý do DỪNG; None khi đi tiếp."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    g, kc = v.get("exposure"), v.get("outcome")
    hb = list(v.get("covariates") or [])
    if not g:
        return ("SAP §4 khoá IPTW nhưng không xác định được biến nhóm điều trị/phơi nhiễm (ma trận vai «phoi_nhiem» hoặc "
                "SAP §5) — G6 không đoán theo tên biến")
    if not hb:
        return ("SAP §4 khoá IPTW nhưng không có biến nào cho mô hình điểm xu hướng (hiệp biến theo ma trận/SAP §5) — "
                "trọng số không cân bằng được gì. Việc tiếp: agent bien-so-nghien-cuu khai các biến gây nhiễu định trước "
                "(vai «hiep_bien») theo DAG rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [b for b in (g, kc, *hb) if co and str(b).lower() not in co]
    if vang:
        return f"biến của phân tích IPTW KHÔNG có trong từ điển G5: {', '.join(map(str, vang))}"
    lua_chon = {str(k).lower(): c for k, c in (v.get("lua_chon_bien") or {}).items()}.get(str(g).lower(), "")
    ma = [x.split(",", 1)[0].strip() for x in str(lua_chon).split("|") if x.strip()]
    if ma and {m for m in ma} != {"0", "1"}:
        return (f"biến nhóm `{g}` của từ điển G5 có mã {', '.join(ma)} — IPTW cần nhóm nhị phân 0 (không điều trị) / 1 "
                "(điều trị); sửa Choices của biến ở G5")
    if effect_type in _KET_CUC_NHI_PHAN:
        kieu = "nhi_phan"
    elif effect_type == "MD":
        kieu = "lien_tuc"
    else:
        return (f"SAP §4 khoá IPTW nhưng loại hiệu ứng G3 «{effect_type}» không phải kết cục nhị phân (RR/OR/ARR) hay "
                "liên tục (MD) — bộ máy IPTW chỉ ước lượng hai kiểu này")
    btk = ((MT.doc_meta(out).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {}
    m_uoc = re.search(r"\b(ATE|ATT)\b", str(btk.get("uoc_luong") or ""))
    v["iptw_kieu"], v["iptw_uoc_luong"] = kieu, (m_uoc.group(1) if m_uoc else "ATE")
    v.setdefault("detection_log", []).append(
        f"✅ IPTW ({v['iptw_uoc_luong']}): nhóm `{g}`, kết cục `{kc}` ({'nhị phân' if kieu == 'nhi_phan' else 'liên tục'}), "
        f"mô hình điểm xu hướng theo {', '.join(hb)} (SAP §4)")
    return None


def ap_nhi_thuc_am(v: dict, sap_text: str = "") -> Optional[str]:
    """06/12/2026 (M4 — trọn vòng rct_nhi_thuc_am): SAP §4 khoá họ «nhi_thuc_am» (hồi quy nhị thức âm, kết cục ĐẾM) ⇒
    nhóm 0/1 (biến phơi nhiễm theo ma trận/SAP §5), kết cục chính là số biến cố, hiệp biến theo ma trận/SAP §5, thời gian
    theo dõi vào mô hình qua offset log lấy từ vai «thoi_gian» của ma trận mục tiêu–biến — G6 không đoán theo tên biến.
    SAP §4 nói «offset» mà ma trận không có biến thời gian ⇒ DỪNG (mô hình không offset coi mọi người cùng thời gian theo
    dõi — tỷ số tỷ suất thành tỷ số số biến cố trung bình, sai khi người bỏ cuộc sớm). Trước bản vá khuôn theo mã chuỗi +
    effect_type (RCT + RR) sinh hồi quy tỷ lệ nhị phân trên biến đếm — G6-AUTO-09 chặn vì họ không thuộc SAP §4.
    Trả lý do DỪNG; None khi đi tiếp."""
    import hop_dong_sap as HD  # noqa: PLC0415

    vt = v.get("vai_tro_ma_tran") or {}
    g, kc = v.get("exposure"), v.get("outcome")
    hb = list(v.get("covariates") or [])
    tg = vt.get("thoi_gian")
    if not g:
        return ("SAP §4 khoá hồi quy nhị thức âm nhưng không xác định được biến nhóm (ma trận vai «phoi_nhiem» hoặc SAP "
                "§5) — G6 không đoán theo tên biến")
    if not kc:
        return "SAP §4 khoá hồi quy nhị thức âm nhưng không xác định được kết cục chính (số biến cố — SAP §2/ma trận)"
    sap4 = HD.bo_dau(HD.muc_than(sap_text, 4)) if sap_text else ""
    if not tg and "offset" in sap4:
        return ("SAP §4 khoá hồi quy nhị thức âm có offset log thời gian theo dõi nhưng ma trận mục tiêu–biến không có "
                "biến thời gian (vai «thoi_gian») — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu "
                "thêm dòng vai «thoi_gian» rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(b).lower() for b in v.get("all_vars") or []}
    vang = [b for b in (g, kc, *hb, *([tg] if tg else [])) if co and str(b).lower() not in co]
    if vang:
        return f"biến của phân tích nhị thức âm KHÔNG có trong từ điển G5: {', '.join(map(str, vang))}"
    lua_chon = {str(k).lower(): c for k, c in (v.get("lua_chon_bien") or {}).items()}.get(str(g).lower(), "")
    ma = [x.split(",", 1)[0].strip() for x in str(lua_chon).split("|") if x.strip()]
    if ma and set(ma) != {"0", "1"}:
        return (f"biến nhóm `{g}` của từ điển G5 có mã {', '.join(ma)} — tỷ số tỷ suất của nhóm cần nhóm nhị phân 0 "
                "(chứng) / 1 (can thiệp); sửa Choices của biến ở G5")
    v["nb_thoi_gian"] = tg
    v.setdefault("detection_log", []).append(
        f"✅ Nhị thức âm THEO MA TRẬN: số biến cố `{kc}`, nhóm `{g}`"
        + (f", offset log(`{tg}`)" if tg else ", không offset (SAP §4 không khai)")
        + f" — hiệu chỉnh {', '.join(hb) or 'không hiệp biến'} (SAP §4)")
    return None


def _study_meta_g6(out) -> dict:
    """study_meta.json của đề tài (đọc an toàn — vắng/hỏng ⇒ {})."""
    try:
        return json.loads((Path(out) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ap_dong_thuan(v: dict, meta: Optional[dict] = None) -> Optional[str]:
    """06/12/2026 (M5 — trọn vòng cat_ngang_dong_thuan): SAP §4 khoá họ «dong_thuan» (Bland–Altman + ICC(A,1)) ⇒ cặp
    phép đo lấy THEO MA TRẬN mục tiêu–biến: kết cục chính = phương pháp cần đánh giá (A), vai «phep_do_so_sanh» =
    phương pháp so sánh (B); hiệu = A − B. G6 không đoán cặp theo tên biến: ma trận không có vai «phep_do_so_sanh» ⇒
    DỪNG. Ngưỡng chấp nhận Δ đọc từ khối biến thể G1 đã chốt (`bien_the_thiet_ke.co_mau.tham_so.nguong_lam_sang`) —
    vắng thì script vẫn tính độ chệch/giới hạn, chỉ không in dòng đối chiếu ±Δ. Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    a, b = v.get("outcome"), vt.get("phep_do_so_sanh")
    if not a:
        return ("SAP §4 khoá phân tích đồng thuận nhưng không xác định được kết cục chính (phương pháp cần đánh giá — "
                "SAP §2/ma trận)")
    if not b:
        return ("SAP §4 khoá phân tích đồng thuận (Bland–Altman) nhưng ma trận mục tiêu–biến không có biến phương pháp "
                "so sánh (vai «phep_do_so_sanh») — G6 không đoán cặp phép đo theo tên biến. Việc tiếp: agent "
                "bien-so-nghien-cuu thêm dòng vai «phep_do_so_sanh» cùng mục tiêu, khái niệm đo với kết cục chính rồi "
                "chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    if str(a).lower() == str(b).lower():
        return f"kết cục chính và phương pháp so sánh là cùng một biến `{a}` — không có hai phép đo để đánh giá đồng thuận"
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [x for x in (a, b) if co and str(x).lower() not in co]
    if vang:
        return f"biến của phân tích đồng thuận KHÔNG có trong từ điển G5: {', '.join(map(str, vang))}"
    ts = ((((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {})
    ts = ((ts.get("co_mau") or {}).get("tham_so") or {}) if isinstance(ts, dict) else {}
    nl = ts.get("nguong_lam_sang")
    v["dt_phuong_phap_b"] = b
    v["dt_nguong"] = float(nl) if isinstance(nl, (int, float)) and nl > 0 else None
    v["exposure"] = None  # không có phơi nhiễm: hai phép đo trên cùng người
    v["covariates"] = []
    v.setdefault("detection_log", []).append(
        f"✅ Đồng thuận THEO MA TRẬN: phương pháp cần đánh giá `{a}` (kết cục chính), phương pháp so sánh `{b}` (vai "
        "«phep_do_so_sanh») — hiệu = " + f"{a} − {b}"
        + (f"; ngưỡng chấp nhận ±{v['dt_nguong']:g} (G1 đã chốt)" if v["dt_nguong"] else "; chưa có ngưỡng Δ ở G1"))
    return None


def ap_mot_nhanh(v: dict, meta: Optional[dict] = None) -> Optional[str]:
    """08/12/2026 (việc 3 — trọn vòng thử nghiệm một nhánh): SAP §4 khoá họ «mot_nhanh» ⇒ kết cục đáp ứng = kết cục chính
    của ma trận (0/1, ITT); p0 và thiết kế đọc từ khối biến thể G1 ĐÃ CHỐT (`bien_the_thiet_ke.co_mau.tham_so`: p0, p1,
    alpha, beta, loai). Thiết kế Simon tính lại TẤT ĐỊNH bằng đúng bộ tính của G3 (`co_mau_bien_the.tinh`) — cùng tham
    số thì cùng (n1, r1, n, r); `hai_giai_doan: false` trong tham số ⇒ một giai đoạn. Hai giai đoạn cần cột giai đoạn
    tuyển theo ma trận (vai «giai_doan») — G6 không đoán theo tên biến. Trả lý do DỪNG; None khi đi tiếp."""
    import co_mau_bien_the as CMBT  # noqa: PLC0415

    y = v.get("outcome")
    if not y:
        return "SAP §4 khoá thử nghiệm một nhánh nhưng không xác định được kết cục đáp ứng (SAP §2/ma trận)"
    if str(v.get("ket_cuc_kieu") or "nhi_phan") != "nhi_phan":
        return f"kết cục chính `{y}` của thử nghiệm một nhánh phải là nhị phân 0/1 (ma trận khai «{v.get('ket_cuc_kieu')}»)"
    bt = (((meta or {}).get("gate_params") or {}).get("G1") or {}).get("bien_the_thiet_ke") or {}
    ts = ((bt.get("co_mau") or {}).get("tham_so") or {}) if isinstance(bt, dict) else {}
    p0 = ts.get("p0")
    if isinstance(p0, bool) or not isinstance(p0, (int, float)) or not 0 < p0 < 1:
        return ("thử nghiệm một nhánh cần p0 (tỷ lệ đáp ứng không chấp nhận) đã chốt ở "
                "gate_params.G1.bien_the_thiet_ke.co_mau.tham_so.p0 — G6 không tự đặt ngưỡng")
    v["mn_p0"], v["mn_thiet_ke"], v["mn_giai_doan"] = float(p0), None, None
    if ts.get("hai_giai_doan", True) is not False:
        try:
            tk = CMBT.tinh("single_arm", ts)["ket_qua"]
        except (KeyError, TypeError, ValueError) as e:
            return f"không tính lại được thiết kế Simon từ tham số G1 đã chốt ({e})"
        gd = (v.get("vai_tro_ma_tran") or {}).get("giai_doan")
        if not gd:
            return ("thiết kế hai giai đoạn Simon cần biến giai đoạn tuyển (vai «giai_doan» của ma trận mục tiêu–biến) "
                    "để đếm số đáp ứng giai đoạn 1 — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu "
                    "thêm dòng vai «giai_doan» rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
        co = {str(x).lower() for x in v.get("all_vars") or []}
        if co and str(gd).lower() not in co:
            return f"biến giai đoạn tuyển `{gd}` KHÔNG có trong từ điển G5"
        v["mn_thiet_ke"] = {"n1": int(tk["n1"]), "r1": int(tk["r1"]), "n_ke_hoach": int(tk["n"]), "r": int(tk["r"])}
        v["mn_giai_doan"] = gd
    v["exposure"] = None  # một nhánh: không có nhóm so sánh
    v["covariates"] = []
    tk = v["mn_thiet_ke"]
    v.setdefault("detection_log", []).append(
        f"✅ Một nhánh THEO MA TRẬN + G1: kết cục đáp ứng `{y}`, p0 = {v['mn_p0']:g}"
        + (f"; Simon n1 = {tk['n1']}, r1 = {tk['r1']}, n = {tk['n_ke_hoach']}, r = {tk['r']} (tính lại từ tham số G1 "
           f"bằng bộ tính G3), giai đoạn tuyển `{v['mn_giai_doan']}`" if tk else "; một giai đoạn"))
    return None


def ap_mr(v: dict) -> Optional[str]:
    """10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): SAP §4 khoá họ «mr» ⇒ năm cột thống kê tóm tắt THEO
    VAI MA TRẬN: β SNP–kết cục = kết cục chính, β SNP–phơi nhiễm = phơi nhiễm, «sai_so_ket_cuc», «sai_so_phoi_nhiem»,
    «ma_bien_the». G6 không đoán theo tên biến; thiếu vai nào ⇒ DỪNG kèm việc tiếp. Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    cot = {"snp": vt.get("ma_bien_the"), "beta_x": (vt.get("phoi_nhiem") or [None])[0], "se_x": vt.get("sai_so_phoi_nhiem"),
           "beta_y": vt.get("ket_cuc") or v.get("outcome"), "se_y": vt.get("sai_so_ket_cuc")}
    thieu = [k for k, b in cot.items() if not b]
    if thieu:
        return ("ngẫu nhiên Mendel hai mẫu cần đủ năm cột theo vai ma trận mục tiêu–biến (ket_cuc_chinh = β SNP–kết cục, "
                "sai_so_ket_cuc, phoi_nhiem = β SNP–phơi nhiễm, sai_so_phoi_nhiem, ma_bien_the) — đang thiếu "
                f"{', '.join(thieu)}; G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm vai rồi chạy "
                "python tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [b for b in cot.values() if co and str(b).lower() not in co]
    if vang:
        return f"cột ngẫu nhiên Mendel KHÔNG có trong từ điển G5: {', '.join(vang)}"
    for k, b in cot.items():
        v[f"mr_{k}"] = b
    v["outcome"], v["exposure"], v["covariates"] = cot["beta_y"], cot["beta_x"], []
    v.setdefault("detection_log", []).append(
        f"✅ Ngẫu nhiên Mendel THEO MA TRẬN: β_Y `{cot['beta_y']}` (SE `{cot['se_y']}`), β_X `{cot['beta_x']}` (SE "
        f"`{cot['se_x']}`), mã SNP `{cot['snp']}`")
    return None


def ap_gop_mang_luoi(v: dict) -> Optional[str]:
    """11/12/2026 (YC-06 — trọn vòng gộp mạng lưới): SAP §4 khoá họ «gop_mang_luoi» ⇒ năm cột THEO VAI MA TRẬN: hiệu
    ứng = kết cục chính, sai số chuẩn = «sai_so_ket_cuc», can thiệp 1 và 2 = hai dòng «phoi_nhiem» theo thứ tự, mã
    nghiên cứu = `study_id` trong từ điển. G6 không đoán theo tên biến; thiếu vai nào ⇒ DỪNG kèm việc tiếp. Trả lý do
    DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    pn = list(vt.get("phoi_nhiem") or [])
    co = {str(x).lower() for x in v.get("all_vars") or []}
    cot = {"hieu_ung": vt.get("ket_cuc") or v.get("outcome"), "sai_so": vt.get("sai_so_ket_cuc"),
           "can_thiep_1": pn[0] if pn else None, "can_thiep_2": pn[1] if len(pn) > 1 else None,
           "nhan": "study_id" if (not co or "study_id" in co) else None}
    thieu = [k for k, b in cot.items() if not b]
    if thieu:
        return ("gộp mạng lưới cần đủ năm cột theo vai ma trận mục tiêu–biến (ket_cuc_chinh = hiệu ứng can thiệp 1 so "
                "với 2, sai_so_ket_cuc, hai dòng phoi_nhiem = can thiệp 1 rồi can thiệp 2, cột mã nghiên cứu study_id) — "
                f"đang thiếu {', '.join(thieu)}; G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm "
                "vai rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    vang = [b for b in cot.values() if co and str(b).lower() not in co]
    if vang:
        return f"cột gộp mạng lưới KHÔNG có trong từ điển G5: {', '.join(vang)}"
    for k, b in cot.items():
        v[f"nm_{k}"] = b
    v["outcome"], v["exposure"], v["covariates"] = cot["hieu_ung"], cot["can_thiep_1"], []
    v.setdefault("detection_log", []).append(
        f"✅ Gộp mạng lưới THEO MA TRẬN: hiệu ứng `{cot['hieu_ung']}` (SE `{cot['sai_so']}`), can thiệp "
        f"`{cot['can_thiep_1']}` so với `{cot['can_thiep_2']}`, mã nghiên cứu `{cot['nhan']}`")
    return None


def ap_mo_ta_ca(v: dict, meta: Optional[dict]) -> Optional[str]:
    """16/12/2026 (loại 3/23 — trọn vòng báo cáo ca): SAP §4 khoá họ «mo_ta_ca» ⇒ cột chỉ số chính ở từng mốc = các
    dòng vai «lan_do» của kết cục chính (mốc sớm hơn, theo thứ tự dòng) rồi chính kết cục chính (mốc cuối) — ghép cặp
    MT-14 (`ma_tran_muc_tieu_bien.cap_lan_do`); ngày của từng mốc theo G1 (`bien_the_thiet_ke.moc_thoi_gian_ca`); chỉ số
    phụ = mỗi «ket_cuc_phu» có đủ cột ở mọi mốc theo cùng cách ghép. G6 không đoán theo tên biến. Trả lý do DỪNG; None
    khi đi tiếp."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    vt = v.get("vai_tro_ma_tran") or {}
    kc = vt.get("ket_cuc") or v.get("outcome")
    lan = {str(k).lower(): t for k, t in (vt.get("lan_do") or {}).items()}
    cot = [*(lan.get(str(kc or "").lower()) or []), kc] if kc else []
    if len(cot) < 2:
        return ("báo cáo ca cần cột chỉ số chính ở từng mốc theo vai ma trận mục tiêu–biến (vai «lan_do» cho mốc sớm "
                "hơn + «ket_cuc_chinh» cho mốc cuối) — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu "
                "thêm vai rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    ngay = BT.moc_thoi_gian_ca(meta)
    if not ngay or len(ngay) != len(cot):
        return (f"báo cáo ca: dòng thời gian G1 ({ngay or 'chưa khai'}) không khớp {len(cot)} cột mốc của ma trận "
                f"({', '.join(cot)}) — khai gate_params.G1.bien_the_thiet_ke (ma «case_report», co_mau.tham_so."
                "thoi_diem) đúng một ngày cho mỗi mốc, tăng dần")
    phu: list = []
    for kp in vt.get("ket_cuc_phu") or []:
        cp = [*(lan.get(str(kp).lower()) or []), kp]
        if len(cp) == len(cot):
            phu += cp
        elif len(cp) > 1:
            return (f"báo cáo ca: chỉ số phụ `{kp}` có {len(cp)} cột mốc nhưng dòng thời gian có {len(cot)} mốc — mỗi "
                    "chỉ số đủ một cột cho mỗi mốc")
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [b for b in [*cot, *phu] if co and str(b).lower() not in co]
    if vang:
        return f"cột mốc của báo cáo ca KHÔNG có trong từ điển G5: {', '.join(vang)}"
    v["ca_cot"], v["ca_ngay"], v["ca_phu"] = cot, list(ngay), phu
    v["outcome"], v["exposure"], v["covariates"] = kc, kc, []
    v.setdefault("detection_log", []).append(
        f"✅ Báo cáo ca THEO MA TRẬN: {len(cot)} mốc (ngày {', '.join(f'{x:g}' for x in ngay)}) — "
        + ", ".join(f"`{c}`" for c in cot) + (f"; chỉ số phụ {len(phu) // len(cot)}" if phu else ""))
    return None


def ap_delphi(v: dict, meta: Optional[dict]) -> Optional[str]:
    """16/12/2026 (loại 4/23 — trọn vòng đồng thuận Delphi): SAP §4 khoá họ «delphi» ⇒ cột điểm của mục chính ở từng
    vòng = các dòng vai «lan_do» của kết cục chính (vòng sớm hơn, theo thứ tự dòng) rồi chính kết cục chính (vòng
    cuối) — ghép cặp MT-14 (`ma_tran_muc_tieu_bien.cap_lan_do`); mỗi «ket_cuc_phu» là một mục khác, ghép cùng cách và
    phải đủ một cột cho mỗi vòng; số vòng, ngưỡng đồng thuận và số được mời theo G1 (`bien_the_thiet_ke.quy_tac_delphi`).
    G6 không đoán theo tên biến. Trả lý do DỪNG; None khi đi tiếp."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    vt = v.get("vai_tro_ma_tran") or {}
    kc = vt.get("ket_cuc") or v.get("outcome")
    lan = {str(k).lower(): t for k, t in (vt.get("lan_do") or {}).items()}
    cot = [*(lan.get(str(kc or "").lower()) or []), kc] if kc else []
    if len(cot) < 2:
        return ("đồng thuận Delphi cần cột điểm của mục chính ở từng vòng theo vai ma trận mục tiêu–biến (vai "
                "«lan_do» cho vòng sớm hơn + «ket_cuc_chinh» cho vòng cuối) — G6 không đoán theo tên biến. Việc tiếp: "
                "agent bien-so-nghien-cuu thêm vai rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    nhom = [cot]
    for kp in vt.get("ket_cuc_phu") or []:
        cp = [*(lan.get(str(kp).lower()) or []), kp]
        if len(cp) != len(cot):
            return (f"đồng thuận Delphi: mục `{kp}` có {len(cp)} cột vòng nhưng mục chính có {len(cot)} vòng — mỗi "
                    "mục đủ một cột cho mỗi vòng (vai «lan_do» + «ket_cuc_phu»)")
        nhom.append(cp)
    qt = BT.quy_tac_delphi(meta)
    if not qt:
        return ("đồng thuận Delphi: chưa đọc được quy tắc định trước ở G1 — khai gate_params.G1.bien_the_thiet_ke "
                "(ma «consensus_delphi», co_mau.tham_so: n_toi_thieu, so_vong, p_phan_hoi, ty_le_giu, nguong_dong_thuan)")
    if qt["so_vong"] != len(cot):
        return (f"đồng thuận Delphi: G1 khai {qt['so_vong']} vòng nhưng ma trận có {len(cot)} cột vòng cho mục chính "
                f"({', '.join(cot)}) — sửa một trong hai cho khớp")
    phang = [c for g in nhom for c in g]
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [b for b in phang if co and str(b).lower() not in co]
    if vang:
        return f"cột điểm của đồng thuận Delphi KHÔNG có trong từ điển G5: {', '.join(vang)}"
    v["dp_cot"], v["dp_vong"], v["dp_nguong"], v["dp_moi"] = phang, len(cot), qt["nguong"], qt["n_moi"]
    v["outcome"], v["exposure"], v["covariates"] = kc, kc, []
    v.setdefault("detection_log", []).append(
        f"✅ Đồng thuận Delphi THEO MA TRẬN: {len(nhom)} mục × {len(cot)} vòng, ngưỡng {qt['nguong']:g}, "
        f"{qt['n_moi']} chuyên gia được mời — mục chính " + ", ".join(f"`{c}`" for c in cot))
    return None


#: 17/12/2026 (loại 8/23): hàm ca–thuần tập nạp ở 00_setup.R khi SAP §4 khoá họ «ca_thuan_tap» — CÙNG công thức với bộ
#: máy G6 (`mo_hinh_ca_thuan_tap.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_ca_thuan_tap.kich_ban_r`): dữ liệu dạng đếm
#: theo từng cách đặt trọng số (Therneau & Li 1999) + survival::coxph(weights, cluster = id), Breslow, không timefix.
#: Đặt ở 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi `cox_ca_thuan_tap(` (G6-AUTO-09 đối chiếu họ
#: «ca_thuan_tap» — đứng trước «cox» trong bảng họ của cổng).
HAM_R_CA_THUAN_TAP = """\
# ---- Ca–thuần tập (SAP §4 họ «ca_thuan_tap») — cùng công thức bộ máy G6 (mo_hinh_ca_thuan_tap.py) và kiểm chéo R ----
cox_ca_thuan_tap <- function(df, t, e, s, g, hb = character(0), N, cach = c("prentice", "barlow")) {
  cach <- match.arg(cach)
  cot <- c(t, e, s, g, hb)
  d <- df[stats::complete.cases(df[, cot, drop = FALSE]), cot, drop = FALSE]   # ca đầy đủ (SAP §6)
  d <- data.frame(id = seq_len(nrow(d)), ct_t = as.numeric(d[[t]]), ct_e = as.numeric(d[[e]]),
                  ct_s = as.numeric(d[[s]]), lapply(d[, c(g, hb), drop = FALSE], as.numeric), check.names = FALSE)
  a <- sum(d$ct_s) / N   # tỷ lệ chọn tiểu thuần tập (tiểu thuần tập phân tích được / thuần tập nguồn G1)
  ut <- sort(unique(d$ct_t[d$ct_e == 1])); eps <- min(c(diff(ut), ut[1])) / 2
  if (cach == "prentice") {   # ca ngoài tiểu thuần tập chỉ vào tập nguy cơ tại đúng thời điểm biến cố của mình
    x <- d[d$ct_s == 1, ]; x$start <- 0; x$stop <- x$ct_t; x$ev <- x$ct_e; x$w <- 1
    y <- d[d$ct_s == 0 & d$ct_e == 1, ]; y$start <- y$ct_t - eps; y$stop <- y$ct_t; y$ev <- 1; y$w <- 1
    dd <- rbind(x, y)
  } else {                    # Barlow: người–thời gian không biến cố của tiểu thuần tập nhân 1/α, ca trọng số 1
    x <- d[d$ct_s == 1 & d$ct_e == 0, ]; x$start <- 0; x$stop <- x$ct_t; x$ev <- 0; x$w <- 1 / a
    y1 <- d[d$ct_s == 1 & d$ct_e == 1, ]; y1$start <- 0; y1$stop <- y1$ct_t - eps; y1$ev <- 0; y1$w <- 1 / a
    y2 <- d[d$ct_e == 1, ]; y2$start <- y2$ct_t - eps; y2$stop <- y2$ct_t; y2$ev <- 1; y2$w <- 1
    dd <- rbind(x, y1, y2)
  }
  f <- stats::as.formula(paste("survival::Surv(start, stop, ev) ~", paste(sprintf("`%s`", c(g, hb)), collapse = " + ")))
  m <- survival::coxph(f, data = dd, weights = w, cluster = id, ties = "breslow",
                       control = survival::coxph.control(timefix = FALSE, eps = 1e-12, iter.max = 100))
  list(mo_hinh = m, cach = cach, alpha = a, n = nrow(d), n_tieu = sum(d$ct_s), n_ca = sum(d$ct_e),
       n_ca_ngoai = sum(d$ct_s == 0 & d$ct_e == 1))   # HR = exp(coef), KTC 95% từ sai số chuẩn vững theo người
}
"""


#: 16/12/2026 (loại 4/23): hàm đồng thuận Delphi nạp ở 00_setup.R khi SAP §4 khoá họ «delphi» — CÙNG công thức với
#: bộ máy G6 (`mo_hinh_delphi.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_delphi.kich_ban_r`). Đặt ở 00_setup.R để dòng
#: mô hình chính của 03_analysis.R là lời gọi `dong_thuan_delphi(` (G6-AUTO-09 đối chiếu họ «delphi»).
HAM_R_DELPHI = """\
# ---- Đồng thuận chuyên gia Delphi (SAP §4 họ «delphi») — cùng công thức bộ máy G6 (mo_hinh_delphi.py) và kiểm chéo R ----
dong_thuan_delphi <- function(df, nhom, nguong = 0.75) {
  R <- length(nhom[[1]])   # mỗi mục một cột cho mỗi vòng; ô trống = thành viên không phản hồi vòng đó
  muc <- lapply(nhom, function(g) do.call(rbind, lapply(seq_len(R), function(r) {
    v <- as.numeric(df[[g[r]]]); v <- v[!is.na(v)]
    data.frame(vong = r, n = length(v), trung_vi = median(v), q1 = unname(quantile(v, 0.25, type = 7)),
               q3 = unname(quantile(v, 0.75, type = 7)), p_dong_y = mean(v >= 7), p_loai = mean(v <= 3)) })))
  cuoi <- vapply(muc, function(m) { x <- m[R, ]
    if (x$p_dong_y >= nguong) "dua_vao" else if (x$p_loai >= nguong) "loai" else "chua_dong_thuan" }, character(1))
  list(muc = muc, phan_loai = cuoi)   # mô tả — hội đồng chọn có chủ đích, không KTC, không kiểm định
}
"""


#: 16/12/2026 (loại 3/23): hàm báo cáo ca nạp ở 00_setup.R khi SAP §4 khoá họ «mo_ta_ca» — CÙNG công thức với bộ máy G6
#: (`mo_hinh_mo_ta_ca.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_mo_ta_ca.kich_ban_r`). Đặt ở 00_setup.R để dòng mô
#: hình chính của 03_analysis.R là lời gọi `dien_tien_ca(` (G6-AUTO-09 đối chiếu họ «mo_ta_ca»).
HAM_R_MO_TA_CA = """\
# ---- Báo cáo ca lâm sàng (SAP §4 họ «mo_ta_ca») — cùng công thức bộ máy G6 (mo_hinh_mo_ta_ca.py) và kiểm chéo R ----
dien_tien_ca <- function(df, cot_moc, ngay_moc, cot_phu = character(0)) {
  stopifnot(nrow(df) == 1, length(cot_moc) == length(ngay_moc))   # một người bệnh; mỗi mốc một ngày (CARE 2013 mục 7)
  k <- length(cot_moc)
  nhom <- c(list(cot_moc), if (length(cot_phu)) split(cot_phu, ceiling(seq_along(cot_phu) / k)) else list())
  lapply(nhom, function(cot) { v <- as.numeric(unlist(df[1, cot]))
    list(chi_so = cot[k], chuoi = data.frame(ngay = ngay_moc, gia_tri = v), dau = v[1], cuoi = v[k],
         thay_doi = v[k] - v[1], nho_nhat = min(v), lon_nhat = max(v)) })   # mô tả — không KTC, không kiểm định
}
"""


def ap_n_cua_1(v: dict) -> Optional[str]:
    """11/12/2026 (YC-06 — trọn vòng loạt N-of-1): SAP §4 khoá họ «n_cua_1» ⇒ cột hiệu B − A từng chu kỳ = các dòng vai
    «lan_do» của kết cục chính (chu kỳ sớm hơn, theo thứ tự dòng) rồi chính kết cục chính (chu kỳ cuối) — cùng ghép cặp
    MT-14 (`ma_tran_muc_tieu_bien.cap_lan_do`). G6 không đoán theo tên biến; dưới 2 cột ⇒ DỪNG kèm việc tiếp. Cột mã
    người = `record_id` khi có trong từ điển (chỉ để trình bày). Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    kc = vt.get("ket_cuc") or v.get("outcome")
    lan = {str(k).lower(): t for k, t in (vt.get("lan_do") or {}).items()}.get(str(kc or "").lower()) or []
    cot = [*lan, kc] if kc else []
    if len(cot) < 2:
        return ("loạt N-of-1 cần các cột hiệu B − A từng chu kỳ theo vai ma trận mục tiêu–biến (vai «lan_do» cho chu "
                "kỳ sớm hơn + «ket_cuc_chinh» cho chu kỳ cuối) — G6 không đoán theo tên biến. Việc tiếp: agent "
                "bien-so-nghien-cuu thêm vai rồi chạy python tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [b for b in cot if co and str(b).lower() not in co]
    if vang:
        return f"cột chu kỳ của loạt N-of-1 KHÔNG có trong từ điển G5: {', '.join(vang)}"
    v["n1_cot"], v["n1_nhan"] = cot, ("record_id" if "record_id" in co else None)
    v["outcome"], v["exposure"], v["covariates"] = kc, kc, []
    v.setdefault("detection_log", []).append(
        f"✅ Loạt N-of-1 THEO MA TRẬN: {len(cot)} chu kỳ — " + ", ".join(f"`{c}`" for c in cot))
    return None


#: 11/12/2026 (YC-06): hàm loạt N-of-1 nạp ở 00_setup.R khi SAP §4 khoá họ «n_cua_1» — CÙNG công thức với bộ máy G6
#: (`mo_hinh_n_cua_1.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_n_cua_1.kich_ban_r`): trung bình hiệu B − A qua các
#: chu kỳ của từng người + KTC t (bậc tự do k − 1), gộp t một mẫu trên trung bình từng người (bậc tự do m − 1), ψ² theo
#: mô men. Đặt ở 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi `loat_n_cua_1(` (G6-AUTO-09 đối chiếu họ
#: «n_cua_1»).
#: 11/12/2026 (YC-06): hàm gộp mạng lưới nạp ở 00_setup.R khi SAP §4 khoá họ «gop_mang_luoi» — CÙNG mô hình với bộ
#: máy G6 (`mo_hinh_gop_mang_luoi.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_gop_mang_luoi.kich_ban_r`): ma trận thiết
#: kế từ hai cột can thiệp, bình phương tối thiểu có trọng số, τ² mô men, hiệu ứng ngẫu nhiên, Q trong/giữa thiết kế.
#: Đặt ở 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi `gop_mang_luoi(` (G6-AUTO-09 đối chiếu họ).
HAM_R_GOP_MANG_LUOI = """\
# ---- Gộp mạng lưới tần suất (SAP §4 họ «gop_mang_luoi») — cùng mô hình bộ máy G6 (mo_hinh_gop_mang_luoi.py) ----
gop_mang_luoi <- function(df, nc, t1, t2, te, se, ref = NULL) {
  d <- df[!(is.na(df[[nc]]) | df[[nc]] == ""), ]
  a <- trimws(as.character(d[[t1]])); b <- trimws(as.character(d[[t2]]))
  y <- as.numeric(d[[te]]); v <- as.numeric(d[[se]])^2
  nut <- sort(unique(c(a, b)), method = "radix"); if (is.null(ref)) ref <- nut[1]
  cot <- setdiff(nut, ref); X <- matrix(0, length(y), length(cot), dimnames = list(NULL, cot))
  for (i in seq_along(y)) { if (a[i] %in% cot) X[i, a[i]] <- 1; if (b[i] %in% cot) X[i, b[i]] <- -1 }
  gls <- function(w) { C <- solve(t(X) %*% (w * X)); dd <- C %*% t(X) %*% (w * y)
    list(d = drop(dd), C = C, Q = sum(w * (y - X %*% dd)^2)) }
  f <- gls(1 / v); dfq <- length(y) - length(cot); w <- 1 / v
  mau <- sum(w) - sum(diag(solve(t(X) %*% (w * X), t(X) %*% (w^2 * X))))
  tau2 <- if (dfq > 0) max(0, (f$Q - dfq) / mau) else 0                     # τ² mô men của mạng lưới
  r <- gls(1 / (v + tau2))                                                   # hiệu ứng ngẫu nhiên
  so_voi_ref <- data.frame(can_thiep = cot, te = r$d, se = sqrt(diag(r$C)),
                           ci_lo = r$d - 1.959964 * sqrt(diag(r$C)), ci_hi = r$d + 1.959964 * sqrt(diag(r$C)))
  s1 <- match(a, nut); s2 <- match(b, nut); dau <- s1 < s2
  tk <- ifelse(dau, paste(a, b, sep = "\001"), paste(b, a, sep = "\001")); yh <- ifelse(dau, y, -y); qt <- 0
  for (k in unique(tk)) { s <- tk == k; ww <- 1 / v[s]; qt <- qt + sum(ww * (yh[s] - sum(ww * yh[s]) / sum(ww))^2) }
  list(so_voi_tham_chieu = so_voi_ref, tham_chieu = ref, Q = f$Q, df = dfq, tau2 = tau2,
       Q_giua = max(0, f$Q - qt))                                            # thiết kế × điều trị (Higgins 2012)
}
"""


HAM_R_N_CUA_1 = """\
# ---- Loạt thử nghiệm N-of-1 (SAP §4 họ «n_cua_1») — cùng công thức bộ máy G6 (mo_hinh_n_cua_1.py) và kiểm chéo R ----
loat_n_cua_1 <- function(df, cot_chu_ky) {
  D <- sapply(cot_chu_ky, function(c) suppressWarnings(as.numeric(df[[c]])))   # mỗi dòng một người, mỗi cột một chu kỳ
  if (is.null(dim(D))) D <- matrix(D, nrow = 1)
  k <- rowSums(!is.na(D)); co <- which(k > 0); m <- length(co)
  ktc <- function(v) { n <- length(v); h <- stats::qt(0.975, n - 1) * stats::sd(v) / sqrt(n); c(mean(v) - h, mean(v) + h) }
  tung <- do.call(rbind, lapply(co, function(i) { v <- D[i, !is.na(D[i, ])]; ci <- if (length(v) >= 2) ktc(v) else c(NA, NA)
    data.frame(dong = i, k = length(v), tb = mean(v), ci_lo = ci[1], ci_hi = ci[2]) }))   # CENT 2015 mục 17a
  x <- tung$tb; se <- stats::sd(x) / sqrt(m); g <- ktc(x)
  gop <- c(tb = mean(x), ci_lo = g[1], ci_hi = g[2], p = 2 * stats::pt(-abs(mean(x) / se), m - 1))
  hai <- co[k[co] >= 2]; s2 <- apply(D[hai, , drop = FALSE], 1, stats::var, na.rm = TRUE)
  sw2 <- sum((k[hai] - 1) * s2) / sum(k[hai] - 1)
  list(tung_nguoi = tung, gop = gop, psi2 = max(0, stats::var(x) - sw2 * mean(1 / k[co])), sigma = sqrt(sw2 / 2))
}
"""


def ap_ban_do(v: dict) -> Optional[str]:
    """11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): SAP §4 khoá họ «ban_do» ⇒ cột biểu đồ hoá chính = biến vai
    «ket_cuc_chinh» của ma trận, chiều thứ hai của bản đồ = biến «phan_tang» đầu tiên (tuỳ chọn). G6 không đoán theo
    tên biến; thiếu kết cục chính ⇒ DỪNG kèm việc tiếp. Trả lý do DỪNG; None khi đi tiếp."""
    vt = v.get("vai_tro_ma_tran") or {}
    cot, cc = vt.get("ket_cuc") or v.get("outcome"), (vt.get("phan_tang") or [None])[0]
    if not cot:
        return ("tổng quan phạm vi cần biến biểu đồ hoá chính theo vai ma trận mục tiêu–biến (ket_cuc_chinh, kiểu danh "
                "định) — G6 không đoán theo tên biến. Việc tiếp: agent bien-so-nghien-cuu thêm vai rồi chạy python "
                "tools/ma_tran_muc_tieu_bien.py kiem")
    co = {str(x).lower() for x in v.get("all_vars") or []}
    vang = [b for b in (cot, cc) if b and co and str(b).lower() not in co]
    if vang:
        return f"cột bản đồ chứng cứ KHÔNG có trong từ điển G5: {', '.join(vang)}"
    v["bd_cot"], v["bd_cot_cheo"] = cot, cc
    v["outcome"], v["exposure"], v["covariates"] = cot, cc or cot, []
    v.setdefault("detection_log", []).append(
        f"✅ Bản đồ chứng cứ THEO MA TRẬN: biến biểu đồ hoá `{cot}`"
        + (f", chiều thứ hai `{cc}`" if cc else " (không bảng chéo)"))
    return None


#: 11/12/2026 (YC-06): hàm bản đồ chứng cứ nạp ở 00_setup.R khi SAP §4 khoá họ «ban_do» — CÙNG công thức với bộ máy
#: G6 (`mo_hinh_ban_do.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_ban_do.kich_ban_r`): đếm nguồn có mã theo nhóm,
#: tỷ lệ + KTC điểm số Wilson (Wilson 1927), bảng chéo trên nguồn có đủ hai mã, ô trống = khoảng trống chứng cứ. Đặt ở
#: 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi `ban_do_chung_cu(` (G6-AUTO-09 đối chiếu họ «ban_do»).
HAM_R_BAN_DO = """\
# ---- Bản đồ chứng cứ (SAP §4 họ «ban_do») — cùng công thức bộ máy G6 (mo_hinh_ban_do.py) và kiểm chéo R ----
ban_do_chung_cu <- function(df, cot, cot_cheo = NULL) {
  x <- suppressWarnings(as.numeric(df[[cot]])); co <- !is.na(x); n <- sum(co)   # mỗi dòng một nguồn
  wil <- function(k, n) { z <- stats::qnorm(0.975); p <- k / n; m <- 1 + z^2 / n; c0 <- (p + z^2 / (2 * n)) / m
    h <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / m
    cbind(ci_lo = ifelse(k == 0, 0, pmax(0, c0 - h)), ci_hi = ifelse(k == n, 1, pmin(1, c0 + h))) }   # cận giải tích
  t1 <- table(x[co]); k <- as.numeric(t1)
  nhom <- data.frame(ma = names(t1), n = k, ty_le = k / n, wil(k, n))
  ra <- list(n_nguon = n, n_thieu = sum(!co), nhom = nhom)
  if (!is.null(cot_cheo)) {
    y <- suppressWarnings(as.numeric(df[[cot_cheo]])); o <- co & !is.na(y); t2 <- table(x[o], y[o])
    ra$bang_cheo <- t2; ra$n_cheo <- sum(o); ra$so_o_trong <- sum(t2 == 0)   # ô trống = khoảng trống chứng cứ
  }
  ra
}
"""


#: 10/12/2026 (YC-06): hàm MR hai mẫu nạp ở 00_setup.R khi SAP §4 khoá họ «mr» — CÙNG công thức với bộ máy G6
#: (`mo_hinh_mr.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_mr.kich_ban_r`): IVW = lm(β_Y ~ β_X − 1, trọng số SE_Y⁻²),
#: SE nhân với max(1, σ) (tác động ngẫu nhiên nhân tính — Burgess 2013); MR-Egger trên dữ liệu định hướng β_X > 0 (t,
#: J − 2 bậc tự do — Bowden 2015); trung vị có trọng số nội suy (Bowden 2016), SE bootstrap tham số. Đặt ở 00_setup.R để
#: dòng mô hình chính của 03_analysis.R là lời gọi `mr_hai_mau(` (G6-AUTO-09 đối chiếu họ «mr»).
HAM_R_MR = """\
# ---- Ngẫu nhiên Mendel hai mẫu (SAP §4 họ «mr») — cùng công thức bộ máy G6 (mo_hinh_mr.py) và kiểm chéo R ----
mr_hai_mau <- function(df, snp, bx, sx, by, sy, so_lan = 1000, hat_giong = 20261210) {
  d <- df[stats::complete.cases(df[, c(snp, bx, sx, by, sy)]), c(snp, bx, sx, by, sy)]   # mỗi dòng một SNP
  bx <- as.numeric(d[[bx]]); sx <- as.numeric(d[[sx]]); by <- as.numeric(d[[by]]); sy <- as.numeric(d[[sy]])
  j <- length(bx); z <- stats::qnorm(0.975)
  m <- stats::lm(by ~ bx - 1, weights = sy^-2); s <- summary(m)
  b <- unname(stats::coef(m)[1]); se_cd <- s$coefficients[1, 2] / s$sigma; se <- se_cd * max(1, s$sigma)
  q <- sum((by - b * bx)^2 / sy^2)
  dau <- sign(bx); x <- abs(bx); y <- by * dau
  me <- stats::lm(y ~ x, weights = sy^-2); se_ <- summary(me)$coefficients; sg <- summary(me)$sigma
  t_ <- stats::qt(0.975, j - 2)
  eg <- c(doc = se_[2, 1], se = se_[2, 2] / min(1, sg), chan = se_[1, 1], se_chan = se_[1, 2] / min(1, sg))
  wm <- function(bx, by, sy) { r <- by / bx; w <- (bx / sy)^2; o <- order(r); r <- r[o]; w <- w[o] / sum(w[o])
    c_ <- cumsum(w) - 0.5 * w; k <- max(which(c_ < 0.5)); r[k] + (r[k + 1] - r[k]) * (0.5 - c_[k]) / (c_[k + 1] - c_[k]) }
  set.seed(hat_giong)
  bt <- replicate(so_lan, wm(stats::rnorm(j, bx, sx), stats::rnorm(j, by, sy), sy))
  list(n_snp = j, ivw = c(beta = b, se = se, ci_lo = b - z * se, ci_hi = b + z * se, p = 2 * stats::pnorm(-abs(b / se))),
       q = q, p_q = stats::pchisq(q, j - 1, lower.tail = FALSE),
       egger = c(eg, ci_lo = eg[["doc"]] - t_ * eg[["se"]], ci_hi = eg[["doc"]] + t_ * eg[["se"]],
                 p_chan = 2 * stats::pt(-abs(eg[["chan"]] / eg[["se_chan"]]), j - 2)),
       trung_vi = c(beta = wm(bx, by, sy), se = stats::sd(bt)), f = (bx / sx)^2)
}
"""


#: 08/12/2026 (việc 3): hàm một nhánh nạp ở 00_setup.R khi SAP §4 khoá họ «mot_nhanh» — CÙNG công thức với bộ máy G6
#: (`mo_hinh_mot_nhanh.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_mot_nhanh.kich_ban_r`): một giai đoạn ⇒ nhị thức
#: chính xác một phía + Clopper–Pearson; hai giai đoạn Simon ⇒ p theo thứ tự giai đoạn (Koyama & Chen 2008, phương
#: trình 4), KTC 90% = {π: 0,05 ≤ p(π) ≤ 0,95}, ước lượng không chệch trung vị p(π) = 0,5.
HAM_R_MOT_NHANH = """\
# ---- Thử nghiệm một nhánh (SAP §4 họ «mot_nhanh») — cùng công thức bộ máy G6 (mo_hinh_mot_nhanh.py) và kiểm chéo R ----
mot_nhanh <- function(df, y, p0, n1 = NULL, r1 = NULL, nk = NULL, r = NULL, gd = NULL) {
  yy <- as.numeric(df[[y]]); n <- length(yy); x <- sum(yy)   # ITT: mọi người đã vào phân tích (SAP §6)
  sf <- function(k, m, p) ifelse(k <= 0, 1, ifelse(k > m, 0, stats::pbinom(k - 1, m, p, lower.tail = FALSE)))
  cp <- function(muc) { a <- (1 - muc) / 2
    c(ifelse(x == 0, 0, stats::qbeta(a, x, n - x + 1)), ifelse(x == n, 1, stats::qbeta(1 - a, x + 1, n - x))) }
  if (is.null(n1)) return(list(thiet_ke = "mot_giai_doan", n = n, x = x, ty_le = x / n, p = sf(x, n, p0),
                               ci90 = cp(0.90), ci95 = cp(0.95), bac_bo_h0 = sf(x, n, p0) <= 0.05))
  x1 <- sum(yy[as.numeric(df[[gd]]) == 1]); n2 <- nk - n1
  f <- function(p) if (x1 <= r1) sf(x1, n1, p) else
    sum(sapply((r1 + 1):n1, function(a) stats::dbinom(a, n1, p) * sf(x - a, n2, p)))
  nd <- function(muc) { lo <- 1e-15; hi <- 1 - 1e-15; if (f(lo) >= muc) return(0); if (f(hi) <= muc) return(1)
    stats::uniroot(function(p) f(p) - muc, c(lo, hi), tol = 1e-13)$root }
  list(thiet_ke = "hai_giai_doan_simon", n = n, x = x, x1 = x1, ty_le = x / n, dung_gd1 = x1 <= r1,
       bac_bo_h0 = x1 > r1 && x > r, p = f(p0), ci90 = c(nd(0.05), nd(0.95)), trung_vi = nd(0.5),
       p_quy_uoc = sf(x, n, p0), ci95 = cp(0.95))
}
"""


#: 06/12/2026 (M3): hàm IPTW nạp ở 00_setup.R khi SAP §4 khoá họ «diem_xu_huong» — CÙNG công thức với bộ máy G6
#: (`mo_hinh_diem_xu_huong.phan_tich`) và kịch bản kiểm chéo (`phan_tich_thiet_ke_dac_thu.R_DIEM_XU_HUONG`): điểm xu
#: hướng logistic; trọng số ATE 1/e, 1/(1 − e) hoặc ATT 1, e/(1 − e); GLM có trọng số chỉ gồm nhóm (gaussian ⇒ hiệu,
#: quasipoisson log ⇒ RR, quasibinomial ⇒ OR), sai số chuẩn sandwich HC0; SMD có trọng số; ESS Kish. Đặt ở
#: 00_setup.R (không ở 03) để dòng mô hình chính của 03_analysis.R là lời gọi `diem_xu_huong(` — glm logistic của điểm xu
#: hướng nằm trong thân hàm không bị nhận nhầm là phân tích chính (G6-AUTO-09).
HAM_R_DIEM_XU_HUONG = """\
# ---- IPTW (SAP §4 họ «diem_xu_huong») — cùng công thức bộ máy G6 (mo_hinh_diem_xu_huong.py) và kiểm chéo R ----
diem_xu_huong <- function(df, y, g, hb, uoc = "ATE", kieu = "nhi_phan") {
  d <- df[stats::complete.cases(df[, c(y, g, hb)]), c(y, g, hb)]   # ca đầy đủ (SAP §6)
  tt <- as.numeric(d[[g]]); yy <- as.numeric(d[[y]])
  ps <- stats::glm(stats::reformulate(hb, response = g), family = stats::binomial(), data = d,
                   control = stats::glm.control(epsilon = 1e-14, maxit = 200))   # mô hình điểm xu hướng
  e <- stats::fitted(ps)
  w <- if (uoc == "ATE") ifelse(tt == 1, 1 / e, 1 / (1 - e)) else ifelse(tt == 1, 1, e / (1 - e))
  ho <- if (kieu == "nhi_phan") list(rd = stats::gaussian(), rr = stats::quasipoisson(), or = stats::quasibinomial()) else
    list(md = stats::gaussian())
  z <- stats::qnorm(0.975)
  hieu <- lapply(ho, function(f) tryCatch({
    m <- stats::glm(yy ~ tt, weights = w, family = f, control = stats::glm.control(epsilon = 1e-14, maxit = 200))
    b <- unname(stats::coef(m)[2]); se <- sqrt(sandwich::sandwich(m)[2, 2])
    c(uoc = b, se = se, ci_lo = b - z * se, ci_hi = b + z * se, p = 2 * stats::pnorm(-abs(b / se)))
  }, error = function(err) c(uoc = NA, se = NA, ci_lo = NA, ci_hi = NA, p = NA)))
  smd <- function(x, ww) { bin <- all(x %in% c(0, 1))
    mv <- function(k) { xx <- x[tt == k]; wk <- ww[tt == k]; mu <- sum(wk * xx) / sum(wk)
      c(mu, if (bin) mu * (1 - mu) else sum(wk) / (sum(wk)^2 - sum(wk^2)) * sum(wk * (xx - mu)^2)) }
    a1 <- mv(1); a0 <- mv(0); (a1[1] - a0[1]) / sqrt((a1[2] + a0[2]) / 2) }
  can_bang <- t(vapply(hb, function(h) c(truoc = smd(as.numeric(d[[h]]), rep(1, nrow(d))),
                                          sau = smd(as.numeric(d[[h]]), w)), numeric(2)))
  ess <- vapply(0:1, function(k) sum(w[tt == k])^2 / sum(w[tt == k]^2), numeric(1))
  list(n = nrow(d), uoc_luong = uoc, ps = ps, w = w, hieu = hieu, can_bang = can_bang, ess = stats::setNames(ess, 0:1))
}
"""


def ham_r_setup(v: dict) -> str:
    """Hàm R nạp thêm vào 00_setup.R theo họ mô hình SAP §4 đã khoá (`v` = vai trò biến sau `ap_ho_sap`): IPTW ⇒
    `HAM_R_DIEM_XU_HUONG` (03_analysis.R gọi `diem_xu_huong(`); họ khác ⇒ chuỗi rỗng. Một chỗ quyết định, dùng cho
    `main()` và kiểm thử."""
    if v.get("mot_nhanh"):  # 08/12/2026 (việc 3): 03_analysis.R gọi `mot_nhanh(`
        return HAM_R_MOT_NHANH
    if v.get("mr"):  # 10/12/2026 (YC-06): 03_analysis.R gọi `mr_hai_mau(`
        return HAM_R_MR
    if v.get("ban_do"):  # 11/12/2026 (YC-06): 03_analysis.R gọi `ban_do_chung_cu(`
        return HAM_R_BAN_DO
    if v.get("n_cua_1"):  # 11/12/2026 (YC-06): 03_analysis.R gọi `loat_n_cua_1(`
        return HAM_R_N_CUA_1
    if v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): 03_analysis.R gọi `dien_tien_ca(`
        return HAM_R_MO_TA_CA
    if v.get("delphi"):  # 16/12/2026 (loại 4/23): 03_analysis.R gọi `dong_thuan_delphi(`
        return HAM_R_DELPHI
    if v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): 03_analysis.R gọi `cox_ca_thuan_tap(`
        return HAM_R_CA_THUAN_TAP
    if v.get("sccs"):  # 17/12/2026 (loại 10/23): 03_analysis.R gọi `sccs_poisson_dk(`
        return HAM_R_SCCS
    if v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): 03_analysis.R gọi `sinh_thai_nb(`
        return HAM_R_SINH_THAI
    if v.get("giai_thua"):  # 17/12/2026 (loại 13/23): 03_analysis.R gọi `giai_thua_lm(`
        return HAM_R_GIAI_THUA
    if v.get("di_truyen"):  # 17/12/2026 (loại 12/23): 03_analysis.R gọi `di_truyen_logistic(`
        return HAM_R_DI_TRUYEN
    if v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): 03_analysis.R gọi `gop_mang_luoi(`
        return HAM_R_GOP_MANG_LUOI
    return HAM_R_DIEM_XU_HUONG if v.get("diem_xu_huong") else ""


#: 17/12/2026 (loại 10/23): hàm chuỗi ca tự đối chứng nạp ở 00_setup.R khi SAP §4 khoá họ «sccs» — CÙNG công thức với
#: bộ máy G6 (`mo_hinh_sccs.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_sccs.kich_ban_r`): dữ liệu dạng khoảng (thời
#: gian đối chứng · cửa sổ nguy cơ · cửa sổ trước) + glm Poisson với factor(id) và offset log độ dài (Poisson hiệu ứng cố
#: định theo người = hợp lý có điều kiện). Đặt ở 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi
#: `sccs_poisson_dk(` (G6-AUTO-09 đối chiếu họ «sccs» — đứng trước «poisson» trong bảng họ của cổng).
HAM_R_SCCS = """\
# ---- Chuỗi ca tự đối chứng (SAP §4 họ «sccs») — cùng công thức bộ máy G6 (mo_hinh_sccs.py) và kiểm chéo R ----
sccs_poisson_dk <- function(df, qs, bc, pn, a, b, w = 0) {
  cot <- c(qs, bc, pn)
  d0 <- df[stats::complete.cases(df[, cot, drop = FALSE]), cot, drop = FALSE]   # ca đầy đủ (SAP §6)
  d <- data.frame(id = seq_len(nrow(d0)), T = as.numeric(d0[[qs]]), D = as.numeric(d0[[bc]]),
                  E = as.numeric(d0[[pn]]))
  lo <- pmax(1, d$E + a); hi <- pmin(d$T, d$E + b)
  Lr <- pmax(0, hi - lo + 1)   # số ngày cửa sổ nguy cơ cắt theo giai đoạn quan sát
  Lp <- if (w > 0) pmax(0, pmin(d$T, d$E - 1) - pmax(1, d$E - w) + 1) else 0 * Lr   # cửa sổ trước phơi nhiễm
  er <- d$D >= d$E + a & d$D <= d$E + b
  ep <- if (w > 0) d$D >= d$E - w & d$D <= d$E - 1 else rep(FALSE, nrow(d))
  x <- rbind(data.frame(id = d$id, nc = 0, tr = 0, len = d$T - Lr - Lp, ev = as.numeric(!er & !ep)),
             data.frame(id = d$id, nc = 1, tr = 0, len = Lr, ev = as.numeric(er)),
             data.frame(id = d$id, nc = 0, tr = 1, len = Lp, ev = as.numeric(ep)))
  x <- x[x$len > 0, ]
  f <- if (w > 0) ev ~ factor(id) + nc + tr + offset(log(len)) else ev ~ factor(id) + nc + offset(log(len))
  m <- stats::glm(f, family = poisson, data = x, control = stats::glm.control(epsilon = 1e-12, maxit = 100))
  b_ <- stats::coef(m)[["nc"]]; se <- sqrt(stats::vcov(m)["nc", "nc"])
  list(mo_hinh = m, n = nrow(d), irr = exp(b_), ci = exp(b_ + c(-1, 1) * stats::qnorm(0.975) * se),
       bien_co_nguy_co = sum(x$ev[x$nc == 1]), nguoi_ngay_nguy_co = sum(x$len[x$nc == 1]))
}
"""


#: 17/12/2026 (loại 11/23): hàm nghiên cứu sinh thái nạp ở 00_setup.R khi SAP §4 khoá họ «sinh_thai» — CÙNG công thức
#: với bộ máy G6 (`mo_hinh_sinh_thai.phan_tich`) và kịch bản kiểm chéo (`mo_hinh_sinh_thai.kich_ban_r`): MASS::glm.nb với
#: offset log số ca kỳ vọng; Poisson cùng công thức cho tỷ số hợp lý quá phân tán; quasi-Poisson là phân tích bổ sung.
#: Đặt ở 00_setup.R để dòng mô hình chính của 03_analysis.R là lời gọi `sinh_thai_nb(` (G6-AUTO-09 đối chiếu họ
#: «sinh_thai» — 03_analysis.R không có `glm.nb(` của họ nhị thức âm cá thể).
HAM_R_SINH_THAI = """\
# ---- Nghiên cứu sinh thái (SAP §4 họ «sinh_thai») — cùng công thức bộ máy G6 (mo_hinh_sinh_thai.py) và kiểm chéo R ----
sinh_thai_nb <- function(df, o, e, x, d, cv = character(0)) {
  cot <- c(o, e, x, cv)
  d0 <- df[stats::complete.cases(df[, cot, drop = FALSE]), cot, drop = FALSE]   # khu vực đầy đủ (SAP §6)
  fo <- stats::as.formula(paste(o, "~", paste(c(x, cv), collapse = " + "), "+ offset(log(", e, "))"))
  ctl <- stats::glm.control(epsilon = 1e-14, maxit = 200)
  m <- MASS::glm.nb(fo, data = d0, control = ctl)
  po <- stats::glm(fo, data = d0, family = stats::poisson(), control = ctl)
  qp <- stats::glm(fo, data = d0, family = stats::quasipoisson(), control = ctl)
  z <- stats::qnorm(0.975)
  b_ <- stats::coef(m)[[x]]; se <- sqrt(stats::vcov(m)[x, x])
  bq <- stats::coef(qp)[[x]]; sq <- sqrt(stats::vcov(qp)[x, x])
  list(mo_hinh = m, n = nrow(d0), rr = exp(d * b_), ci = exp(d * (b_ + c(-1, 1) * z * se)),
       rr_qp = exp(d * bq), ci_qp = exp(d * (bq + c(-1, 1) * z * sq)), theta = m$theta,
       lr = 2 * (as.numeric(stats::logLik(m)) - as.numeric(stats::logLik(po))),
       smr = sum(d0[[o]]) / sum(d0[[e]]))
}
"""


#: 17/12/2026 (loại 13/23): hàm thử nghiệm giai thừa nạp ở 00_setup.R khi SAP §4 khoá họ «giai_thua» — CÙNG công thức
#: với bộ máy G6 (`mo_hinh_giai_thua.phan_tich`) và kịch bản kiểm chéo (`kich_ban_r`): hồi quy tuyến tính theo hai yếu
#: tố (phân tích giai thừa, hiệu chỉnh hiệp biến), mô hình thô, mô hình có số hạng tích A × B. Đặt ở 00_setup.R để dòng
#: mô hình chính của 03_analysis.R là lời gọi `giai_thua_lm(` (G6-AUTO-09 đối chiếu họ «giai_thua» — 03_analysis.R
#: không có `lm(` theo một biến nhóm của họ tuyến tính thông thường).
HAM_R_GIAI_THUA = """\
# ---- Thử nghiệm giai thừa 2 × 2 (SAP §4 họ «giai_thua») — cùng công thức bộ máy G6 (mo_hinh_giai_thua.py) ----
giai_thua_lm <- function(df, y, a, b, cv = character(0)) {
  cot <- c(y, a, b, cv)
  d0 <- df[stats::complete.cases(df[, cot, drop = FALSE]), cot, drop = FALSE]   # ca đầy đủ (SAP §6)
  d0[[a]] <- as.numeric(d0[[a]]); d0[[b]] <- as.numeric(d0[[b]])
  fo <- stats::as.formula(paste(y, "~", paste(c(a, b, cv), collapse = " + ")))
  m <- stats::lm(fo, data = d0)                                                  # GIAI THỪA, hiệu chỉnh
  m0 <- stats::lm(stats::as.formula(paste(y, "~", a, "+", b)), data = d0)        # thô (chỉ hai yếu tố)
  ft <- stats::as.formula(paste(y, "~", paste(c(paste0(a, " * ", b), cv), collapse = " + ")))
  mt <- stats::lm(ft, data = d0)                                                 # có số hạng tích A × B
  tt <- paste0(a, ":", b)
  list(mo_hinh = m, n = nrow(d0), hieu_a = stats::coef(m)[[a]], ci_a = stats::confint(m)[a, ],
       hieu_b = stats::coef(m)[[b]], ci_b = stats::confint(m)[b, ], tho = stats::coef(m0)[c(a, b)],
       tuong_tac = stats::coef(mt)[[tt]], ci_tuong_tac = stats::confint(mt)[tt, ],
       trung_binh = stats::aggregate(d0[[y]], by = list(a = d0[[a]], b = d0[[b]]), FUN = mean))
}
"""


#: 17/12/2026 (loại 12/23): hàm nghiên cứu liên quan di truyền nạp ở 00_setup.R khi SAP §4 khoá họ «di_truyen» —
#: CÙNG công thức với bộ máy G6 (`mo_hinh_lien_quan_di_truyen.phan_tich`) và kịch bản kiểm chéo (`kich_ban_r`): logistic
#: nhị thức với số bản sao alen thứ yếu là biến số (mô hình CỘNG TÍNH), mô hình kiểu gen 2 bậc tự do để so bằng tỷ số
#: hợp lý, và kiểm định xu hướng Cochran–Armitage trên bảng kiểu gen. Đặt ở 00_setup.R để dòng mô hình chính của
#: 03_analysis.R là lời gọi `di_truyen_logistic(` (G6-AUTO-09 đối chiếu họ «di_truyen» — 03_analysis.R không có `glm(`
#: của họ logistic cá thể thông thường).
HAM_R_DI_TRUYEN = """\
# ---- Liên quan di truyền (SAP §4 họ «di_truyen») — cùng công thức bộ máy G6 (mo_hinh_lien_quan_di_truyen.py) ----
di_truyen_logistic <- function(df, nh, kg, cv = character(0)) {
  cot <- c(nh, kg, cv)
  d0 <- df[stats::complete.cases(df[, cot, drop = FALSE]), cot, drop = FALSE]   # người có kiểu gen đọc được (SAP §6)
  d0[[nh]] <- as.integer(d0[[nh]]); d0[[kg]] <- as.numeric(d0[[kg]])
  ctl <- stats::glm.control(epsilon = 1e-14, maxit = 200)
  fo <- stats::as.formula(paste(nh, "~", paste(c(kg, cv), collapse = " + ")))
  m <- stats::glm(fo, data = d0, family = stats::binomial(), control = ctl)          # CỘNG TÍNH, hiệu chỉnh
  m0 <- stats::glm(stats::as.formula(paste(nh, "~", kg)), data = d0,
                   family = stats::binomial(), control = ctl)                        # CỘNG TÍNH, thô
  rhs2 <- paste(c(paste0("factor(", kg, ")"), cv), collapse = " + ")
  g2 <- stats::glm(stats::as.formula(paste(nh, "~", rhs2)), data = d0,
                   family = stats::binomial(), control = ctl)                        # kiểu gen 2 bậc tự do
  mhb <- stats::glm(stats::as.formula(paste(nh, "~", if (length(cv)) paste(cv, collapse = " + ") else "1")),
                    data = d0, family = stats::binomial(), control = ctl)            # nền: chỉ hiệp biến
  z <- stats::qnorm(0.975)
  b_ <- stats::coef(m)[[kg]]; se <- sqrt(stats::vcov(m)[kg, kg])
  bt <- stats::coef(m0)[[kg]]; st <- sqrt(stats::vcov(m0)[kg, kg])
  tb <- table(factor(d0[[kg]], levels = 0:2), d0[[nh]])
  n_ <- rowSums(tb); a_ <- tb[, "1"]; x_ <- 0:2; N <- sum(n_); R <- sum(a_)
  u <- sum(x_ * (a_ - n_ * R / N))
  v0 <- R * (N - R) / N^3 * (N * sum(x_^2 * n_) - sum(x_ * n_)^2)
  list(mo_hinh = m, n = nrow(d0), or = exp(b_), ci = exp(b_ + c(-1, 1) * z * se),
       or_tho = exp(bt), ci_tho = exp(bt + c(-1, 1) * z * st),
       chi_xu_huong = u^2 / v0,
       lr_2df = 2 * (as.numeric(stats::logLik(g2)) - as.numeric(stats::logLik(mhb))),
       bang = tb)
}
"""


def R_ANALYSIS_MAP_FUNC(design_code: str, v: dict, n_adjusted: int,
                         alpha: float, power: float,
                         effect_val, effect_type: str) -> str:
    """Chọn R script phân tích đúng theo thiết kế và điền biến thật."""
    # SỬA: case_control trước đây gộp chung với cohort → nhận script Cox
    # regression/Kaplan-Meier (Surv/coxph) — sai phương pháp thống kê hoàn
    # toàn, vì case-control (hồi cứu, chọn mẫu theo tình trạng bệnh) không có
    # trục "thời gian đến biến cố" hợp lệ. Mâu thuẫn nội tại: TABLE_SHELLS
    # và analysis_name_map đều ghi đúng "Conditional logistic (OR)" cho
    # case_control, nhưng script R thực tế lại dạy Cox/HR — nay tách riêng.
    # THÊM 2026-07-06: kết cục LIÊN TỤC (effect_type=MD) cho rct/cohort — trước
    # đây LUÔN nhận script Cox/Surv (sai phương pháp thống kê cho biến liên tục
    # như đau NRS/HbA1c/chất lượng sống). Ưu tiên effect_type TRƯỚC design_code
    # khi =MD, giống cách G3 đã làm ở sensitivity_table. Kiểm định đối kháng
    # vòng 2 xác nhận đây là bug thiếu sót (bug of omission) thật.
    if v.get("pls_sem"):  # 23/11/2026: SAP §4 khoá PLS-SEM — mọi thiết kế, trước mọi nhánh theo effect_type
        return _r03_pls_sem(v)
    if v.get("its"):  # 04/12/2026: SAP §4 khoá hồi quy phân đoạn (chuỗi thời gian ngắt quãng) — trước nhánh effect_type
        return _r03_its_with_vars(v)
    if v.get("paired"):  # 05/12/2026: SAP §4 khoá trước–sau ghép cặp (họ «paired», độc quyền) — trước nhánh effect_type
        return _r03_truoc_sau_with_vars(v)
    if v.get("do_lap"):  # 06/12/2026: SAP §4 khoá mô hình đo lặp (họ «do_lap», độc quyền) — trước nhánh effect_type
        return _r03_do_lap_with_vars(v)
    if v.get("canh_tranh"):  # 06/12/2026 (M2): SAP §4 khoá Fine–Gray (họ «canh_tranh», độc quyền) — trước nhánh cohort
        return _r03_canh_tranh_with_vars(v)
    if v.get("ca_thuan_tap"):  # 17/12/2026 (loại 8/23): SAP §4 khoá ca–thuần tập (họ «ca_thuan_tap», độc quyền) — trước cohort
        return _r03_ca_thuan_tap_with_vars(v)
    if v.get("sccs"):  # 17/12/2026 (loại 10/23): SAP §4 khoá chuỗi ca tự đối chứng (họ «sccs», độc quyền) — trước cohort
        return _r03_sccs_with_vars(v)
    if v.get("sinh_thai"):  # 17/12/2026 (loại 11/23): SAP §4 khoá nghiên cứu sinh thái (họ «sinh_thai», độc quyền)
        return _r03_sinh_thai_with_vars(v)
    if v.get("giai_thua"):  # 17/12/2026 (loại 13/23): SAP §4 khoá thử nghiệm giai thừa (họ «giai_thua», độc quyền)
        return _r03_giai_thua_with_vars(v)
    if v.get("di_truyen"):  # 17/12/2026 (loại 12/23): SAP §4 khoá liên quan di truyền (họ «di_truyen», độc quyền)
        return _r03_di_truyen_with_vars(v)
    if v.get("diem_xu_huong"):  # 06/12/2026 (M3): SAP §4 khoá IPTW (họ «diem_xu_huong», độc quyền) — trước nhánh effect_type
        return _r03_diem_xu_huong_with_vars(v)
    if v.get("nhi_thuc_am"):  # 06/12/2026 (M4): SAP §4 khoá nhị thức âm (họ «nhi_thuc_am», độc quyền) — trước nhánh RR
        return _r03_nhi_thuc_am_with_vars(v)
    if v.get("dong_thuan"):  # 06/12/2026 (M5): SAP §4 khoá đồng thuận (họ «dong_thuan», độc quyền) — trước nhánh cắt ngang
        return _r03_dong_thuan_with_vars(v)
    if v.get("mot_nhanh"):  # 08/12/2026 (việc 3): SAP §4 khoá một nhánh (họ «mot_nhanh», độc quyền) — trước nhánh cohort
        return _r03_mot_nhanh_with_vars(v)
    if v.get("mr"):  # 10/12/2026 (YC-06): SAP §4 khoá ngẫu nhiên Mendel (họ «mr», độc quyền) — trước nhánh cắt ngang
        return _r03_mr_with_vars(v)
    if v.get("ban_do"):  # 11/12/2026 (YC-06): SAP §4 khoá bản đồ chứng cứ (họ «ban_do», độc quyền) — trước nhánh sr_ma
        return _r03_ban_do_with_vars(v)
    if v.get("n_cua_1"):  # 11/12/2026 (YC-06): SAP §4 khoá loạt N-of-1 (họ «n_cua_1», độc quyền) — trước nhánh MD rct
        return _r03_n_cua_1_with_vars(v)
    if v.get("mo_ta_ca"):  # 16/12/2026 (loại 3/23): SAP §4 khoá báo cáo ca (họ «mo_ta_ca», độc quyền)
        return _r03_mo_ta_ca_with_vars(v)
    if v.get("delphi"):  # 16/12/2026 (loại 4/23): SAP §4 khoá đồng thuận Delphi (họ «delphi», độc quyền)
        return _r03_delphi_with_vars(v)
    if v.get("gop_mang_luoi"):  # 11/12/2026 (YC-06): SAP §4 khoá gộp mạng lưới (họ «gop_mang_luoi») — trước nhánh sr_ma
        return _r03_gop_mang_luoi_with_vars(v)
    if v.get("thi_diem_ty_le"):  # 15/12/2026: SAP §4 RCT thí điểm chỉ ước lượng tỷ lệ — trước nhánh effect_type/Cox
        return _r03_thi_diem_with_vars(v)
    if effect_type == "MD" and design_code in ("rct", "cohort"):
        return _r03_continuous_md_with_vars(v, design_code)
    if effect_type in _KET_CUC_NHI_PHAN and design_code in ("rct", "cohort"):
        return _r03_binary_with_vars(v, design_code, effect_type)
    if design_code == "cohort":
        return make_r03_cohort(v, n_adjusted, alpha, power, effect_val, effect_type)
    elif design_code == "case_control":
        return _r03_case_control_with_vars(v)
    # Các thiết kế khác: dùng template generic có điền tên biến
    elif design_code == "rct":
        return _r03_rct_with_vars(v)
    elif design_code == "cross_sectional":
        # THÊM 2026-09-01: SAP đã khoá khai mô hình thứ bậc (proportional
        # odds) → sinh nhánh thứ bậc; không có tín hiệu SAP → giữ nguyên
        # hành vi cũ (logistic nhị phân). Cờ v["outcome_ordinal"] do main()
        # đặt từ _sap_declares_ordinal() — SAP là thẩm quyền, không đoán từ
        # mã số mức (điều kiện cần chứ không đủ, xem docstring hàm đó).
        if v.get("outcome_ordinal"):
            return _r03_cross_ordinal_with_vars(v)
        if v.get("mo_ta_ty_le"):
            return _r03_cross_ty_le_with_vars(v)
        return _r03_cross_with_vars(v)
    # THÊM 2026-07-19 (audit vòng 3, D2_prediction_dta_gate_coverage — NGHIÊM
    # TRỌNG): "diagnostic"/"prediction"/"sr_ma" trước đây rơi vào else →
    # make_r03_cohort() (Cox regression + Kaplan-Meier) — SAI HOÀN TOÀN
    # phương pháp thống kê cho cả 3 (không có trục thời gian-đến-biến-cố hợp
    # lệ theo nghĩa Cox cho chẩn đoán/mô hình tiên lượng/tổng hợp nhiều
    # nghiên cứu). Mâu thuẫn nội tại: TABLE_SHELLS/analysis_name_map (đã vá
    # 2026-07-17) ghi đúng ROC/AUC+DCA (diagnostic), TRIPOD+AI (prediction),
    # nhưng 03_analysis.R thực tế lại dạy Cox/HR — cùng lớp lỗi "2 lớp xử lý
    # design_code tách rời nhau" mà case_control từng gặp (2026-07-06).
    elif design_code == "diagnostic":
        return _r03_diagnostic_with_vars(v)
    elif design_code == "prediction":
        return _r03_prediction_with_vars(v)
    elif design_code == "sr_ma":
        return _r03_srma_template(v)
    # THÊM 2026-07-20 (vòng lặp kiểm tra-hoàn thiện, xac nhan doi khang): truoc
    # day "qualitative" khong co nhanh rieng nen roi vao else -> make_r03_cohort()
    # (Cox regression + Kaplan-Meier) — SAI HOAN TOAN phuong phap luan cho du
    # lieu phong van/nhom tieu diem dinh tinh. Cung lop loi "2 lop xu ly
    # design_code tach roi nhau" da vá cho case_control/diagnostic/prediction/
    # sr_ma (G1/G3/G7 da ho tro qualitative tu 2026-07-19, rieng G6 sot lai).
    elif design_code == "qualitative":
        return _r03_qualitative_template()
    else:
        return make_r03_cohort(v, n_adjusted, alpha, power, effect_val, effect_type)


def _cong(ve_phai: str) -> str:
    """« + a + b» khi có hiệp biến, rỗng khi không — công thức R không bao giờ chứa tên hiệp biến dự phòng (22/11/2026:
    dòng mô hình nay THI HÀNH; trước đây khuôn chèn «age + sex + bmi» khi đề tài không khai hiệp biến)."""
    return f" + {ve_phai}" if ve_phai else ""


def _r03_binary_with_vars(v: dict, design_code: str = "rct", effect_type: str = "RR") -> str:
    """Script phân tích kết cục NHỊ PHÂN (tỷ lệ tích luỹ) cho RCT/cohort — KHÔNG Cox/Kaplan–Meier.

    VÁ 04/10/2026 (soát từng cổng, G6-04): G3 tính cỡ mẫu cho rct/cohort với RR/OR/ARR% bằng hai tỷ lệ (kết cục nhị
    phân, không có trục thời gian) nhưng 03_analysis.R luôn sinh coxph(Surv(...)). Thước đo theo effect_type đã chốt ở
    G3: RR ⇒ hồi quy Poisson với sai số robust (Zou 2004, PMID 15033648; dữ liệu cụm: Zou & Donner 2011, PMID
    22072596); OR ⇒ hồi quy logistic; ARR%/tỷ lệ (kể cả không-kém-hơn) ⇒ hiệu nguy cơ + 95%CI."""
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    label = "RCT" if design_code == "rct" else "Cohort"
    if effect_type == "OR":
        than = f"""\
# OR — hồi quy logistic (thô + hiệu chỉnh):
# fit_tho <- glm({outcome} ~ {exposure}, data = df, family = binomial())
# fit_hc  <- glm({outcome} ~ {exposure}{_cong(cov_fml)}, data = df, family = binomial())  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# lmtest::coeftest(fit_hc)   # OR = exp(hệ số)
# broom::tidy(fit_hc, exponentiate = TRUE, conf.int = TRUE) %>% filter(term == "{exposure}")
# car::vif(fit_hc)   # đa cộng tuyến (SAP §5)"""
    elif effect_type == "RR":
        than = f"""\
# RR — hồi quy Poisson với sai số chuẩn robust (Zou 2004, PMID 15033648); log-binomial nếu hội tụ:
# fit_rr <- glm({outcome} ~ {exposure}{_cong(cov_fml)}, data = df, family = poisson(link = "log"))  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# lmtest::coeftest(fit_rr, vcov = sandwich::vcovHC(fit_rr, type = "HC0"))   # RR = exp(hệ số)
# Dữ liệu cụm (vd bàn khám): vcov = sandwich::vcovCL(fit_rr, cluster = ~<biến cụm>) (Zou & Donner 2011, PMID 22072596)"""
    else:
        than = f"""\
# Hiệu nguy cơ (ARR%) — chênh lệch tỷ lệ + 95%CI; không-kém-hơn: so cận KTC với biên Δ của SAP:
# bang <- table(df${exposure}, df${outcome})  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# hieu_nguy_co <- prop.test(bang[c("1", "0"), "1"], rowSums(bang)[c("1", "0")], correct = FALSE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — 95%CI hiệu tỷ lệ nhóm 1 trừ nhóm 0, CÙNG chiều engine
# KHÔNG viết prop.test(bang[, "1"], rowSums(bang)): hàng theo thứ tự 0, 1 ⇒ ra p0 − p1 (ngược dấu, đảo kết luận NI)
# Hiệu chỉnh đồng biến: glm({outcome} ~ {exposure}{_cong(cov_fml)}, family = binomial(link = "identity"), data = df)"""
    return f"""\
# 03_analysis.R — {label} kết cục NHỊ PHÂN ({effect_type}) — KHÔNG dùng Cox/Kaplan–Meier
# Biến: nhóm/phơi nhiễm={exposure} | kết cục nhị phân={outcome}
# Kết cục là tỷ lệ tích luỹ tại một mốc (không có trục thời-gian-tới-biến-cố) — thước đo theo G3 ({effect_type}).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

{than}

message("03_analysis.R ({label}, kết cục nhị phân {effect_type}) — Biến: {exposure}/{outcome} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_continuous_md_with_vars(v: dict, design_code: str = "rct") -> str:
    """Script phân tích kết cục LIÊN TỤC (Mean Difference) — t-test/ANCOVA/lm.

    Dùng cho RCT/cohort có kết cục liên tục (đau NRS, HbA1c, chất lượng sống…),
    KHÔNG dùng Cox/log-rank (không có trục thời gian-đến-biến-cố). Chuẩn: ANCOVA
    hiệu chỉnh giá trị nền (baseline) — mạnh hơn t-test đơn thuần khi có đo lường
    trước-sau. Thêm 2026-07-06 (kiểm định đối kháng vòng 2)."""
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    label = "RCT" if design_code == "rct" else "Cohort"
    return f"""\
# 03_analysis.R — {label} kết cục LIÊN TỤC (t-test/ANCOVA → Chênh lệch trung bình MD)
# Biến: nhóm/phơi nhiễm={exposure} | kết cục liên tục={outcome}
# Kết cục LIÊN TỤC (vd đau NRS, HbA1c, chất lượng sống) — KHÔNG dùng Cox/log-rank
# (không có trục thời gian-đến-biến-cố). Chuẩn: so sánh trung bình 2 nhóm; nếu có
# đo baseline thì ANCOVA (hiệu chỉnh giá trị nền) mạnh hơn t-test đơn thuần.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# (1) So sánh trung bình thô — t-test 2 nhóm độc lập (giả định phương sai bằng nhau):
# t_res <- t.test({outcome} ~ {exposure}, data=df, var.equal=TRUE)
# fit_md <- lm({outcome} ~ {exposure}{_cong(cov_fml)}, data = df)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — chênh lệch trung bình hiệu chỉnh hiệp biến
# lmtest::coeftest(fit_md, vcov = sandwich::vcovHC(fit_md, type = "HC3"))
# print(t_res)   # ước lượng chênh lệch trung bình (MD) + 95%CI

# (2) ANCOVA hiệu chỉnh baseline + đồng biến (KHUYẾN NGHỊ nếu có {outcome}_baseline):
# lm_adj <- lm({outcome} ~ {exposure} + {outcome}_baseline{_cong(cov_fml)}, data=df)
# broom::tidy(lm_adj, conf.int=TRUE) %>% filter(term=="{exposure}")   # MD hiệu chỉnh + 95%CI
# (Nếu KHÔNG có baseline: bỏ {outcome}_baseline khỏi công thức trên.)

message("03_analysis.R ({label}, kết cục liên tục MD) — Biến: {exposure}/{outcome} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_clogit_with_vars(v: dict) -> str:
    """03_analysis.R bệnh–chứng ghép cặp CÁ THỂ (23/11/2026): SAP §4 khoá hồi quy logistic có điều kiện ⇒ dòng ◆ là
    survival::clogit theo ĐÚNG cột mã bộ ghép của ma trận mục tiêu–biến (vai trò bo_ghep). Ma trận chưa khai vai trò
    đó ⇒ không có dòng thi hành (không đoán tên cột bộ ghép) — ghi rõ việc cần làm; G6-AUTO-09 không PASS."""
    exposure, outcome, bo = v["exposure"], v["outcome"], v.get("bo_ghep_col")
    cov_fml = " + ".join(v["covariates"])
    if not bo:
        mo_hinh = (f"# [CẦN MA TRẬN KHAI VAI TRÒ bo_ghep] SAP §4 khoá logistic CÓ ĐIỀU KIỆN nhưng ma trận mục tiêu–biến "
                   f"chưa có biến mã bộ ghép —\n# clogit_adj <- survival::clogit({outcome} ~ {exposure}{_cong(cov_fml)} + "
                   "strata(<mã bộ ghép>), data=df)")
    else:
        mo_hinh = (f"# clogit_tho <- survival::clogit({outcome} ~ {exposure} + strata({bo}), data=df, method=\"exact\")"
                   "  # ◆ MÔ HÌNH CHÍNH (SAP §4) — OR thô có điều kiện\n"
                   f"# clogit_adj <- survival::clogit({outcome} ~ {exposure}{_cong(cov_fml)} + strata({bo}), data=df, "
                   "method=\"exact\")  # ◆ MÔ HÌNH CHÍNH (SAP §4) — có điều kiện theo bộ ghép\n"
                   "# summary(clogit_adj)$conf.int")
    return f"""\
# 03_analysis.R — Bệnh–chứng ghép cặp cá thể (hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép → OR)
# Biến: phơi nhiễm={exposure} | ca/chứng (outcome)={outcome} | mã bộ ghép={bo or "[CẦN MA TRẬN KHAI]"}
# Hợp lý có điều kiện trên từng bộ ghép (tham số chặn riêng của bộ bị khử) — logistic KHÔNG điều kiện trên dữ liệu
# ghép cá thể cho OR lệch. Biến dùng để ghép (hằng trong bộ) không ước lượng được — không đưa vào công thức.
# Bản chạy chính thức: run_stats_analysis.py --bo-ghep {bo or "<mã bộ ghép>"} (đặc tả G6); kiểm chéo R/SPSS COXREG.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
{mo_hinh}

message("03_analysis.R (bệnh–chứng ghép cặp) — Biến: {exposure}/{outcome} | bộ ghép: {bo or "chưa khai"} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_case_control_with_vars(v: dict) -> str:
    if v.get("logistic_dk"):
        return _r03_clogit_with_vars(v)
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    return f"""\
# 03_analysis.R — Case-control (Conditional/Unconditional logistic → OR)
# Biến: phơi nhiễm={exposure} | ca/chứng (outcome)={outcome}
# Case-control KHÔNG có trục thời gian-đến-biến-cố hợp lệ (hồi cứu, chọn
# mẫu theo tình trạng bệnh) — KHÔNG dùng Cox/log-rank. Đúng chuẩn: logistic
# hồi quy trên TỶ LỆ PHƠI NHIỄM giữa ca và chứng → Odds Ratio (OR).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# NẾU có bắt cặp (matched case-control, vd theo tuổi/giới/site) — dùng
# conditional logistic regression, cần biến strata (vd "match_id"):
# clogit_adj <- survival::clogit({outcome} ~ {exposure}{_cong(cov_fml)} + strata(match_id), data=df)  # ◇ thay dòng ◆ khi CÓ bắt cặp (cần match_id)
# broom::tidy(clogit_adj, exponentiate=TRUE, conf.int=TRUE) %>% filter(term=="{exposure}")

# NẾU KHÔNG bắt cặp (unmatched case-control) — logistic thường là đủ:
# glm_crude <- glm({outcome} ~ {exposure}, data=df, family=binomial())
# glm_adj   <- glm({outcome} ~ {exposure}{_cong(cov_fml)}, data=df, family=binomial())  # ◆ MÔ HÌNH CHÍNH (SAP §4) — không bắt cặp
#
# Kiểm đa cộng tuyến (SAP §5: "VIF < 5 cho mọi biến"; thêm 2026-07-29 — trước
# đây chỉ có trong checklist văn bản, không có dòng code nào thực sự tính).
# CHỈ áp dụng cho glm_adj (unmatched) — clogit() có strata nên VIF thường quy
# không áp dụng trực tiếp, cần car::vif() phiên bản riêng cho conditional
# logistic nếu thống kê viên muốn kiểm (ngoài phạm vi template này):
# car::vif(glm_adj)
#
# broom::tidy(glm_adj, exponentiate=TRUE, conf.int=TRUE) %>% filter(term=="{exposure}")

message("03_analysis.R (case-control) — Biến: {exposure}/{outcome} | dữ liệu ĐÃ KHOÁ (G5); mô hình không bắt cặp ◆ — thiết kế bắt cặp dùng dòng ◇ clogit")
"""


def _r03_rct_with_vars(v: dict) -> str:
    exposure = v["exposure"]
    outcome  = _cot_bien_co(v)  # 06/12/2026: cột biến cố của Surv() — không phải biến thời gian
    time_col = v["time_col"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    return f"""\
# 03_analysis.R — RCT (ITT + PP)
# Biến: arm={exposure} | outcome={outcome} | time={time_col}
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# df_itt <- df[!is.na(df${exposure}), , drop = FALSE]

# Kết cục thời gian đến biến cố (Time-to-event)
# cox_itt  <- survival::coxph(survival::Surv({time_col}, {outcome}) ~ {exposure}{_cong(cov_fml)}, data=df_itt)  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# summary(cox_itt)
#
# SỬA 2026-07-29 (soi cổng G6): trước đây nhánh RCT dùng coxph() nhưng KHÔNG
# kiểm định giả định proportional hazards — trong khi nhánh cohort (cùng dùng
# coxph()) đã có cox.zph() từ trước. Cùng mô hình, cùng giả định cần kiểm,
# không có lý do RCT được miễn:
# ph_test <- survival::cox.zph(cox_itt)
# print(ph_test)
# if (any(ph_test$table[,"p"] < 0.05)) {{
#   warning("Vi phạm PH assumption — cân nhắc time-varying covariates")
# }}
#
# Kiểm đa cộng tuyến cho mô hình hiệu chỉnh (SAP §5: "VIF < 5 cho mọi biến"):
# car::vif(cox_itt)
#
# broom::tidy(cox_itt, exponentiate=TRUE, conf.int=TRUE) %>% filter(term=="{exposure}")

message("03_analysis.R (RCT) — Biến: {exposure}/{outcome}/{time_col} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_cross_with_vars(v: dict) -> str:
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    return f"""\
# 03_analysis.R — Cross-sectional (Logistic)
# Biến: exposure={exposure} | outcome={outcome}
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# Mô hình thô
# glm_crude <- glm({outcome} ~ {exposure}, data=df, family=binomial())
# Mô hình hiệu chỉnh
# glm_adj   <- glm({outcome} ~ {exposure}{_cong(cov_fml)}, data=df, family=binomial())
#
# Kiểm đa cộng tuyến (SAP §5: "VIF < 5 cho mọi biến"; thêm 2026-07-29 — trước
# đây chỉ có trong checklist văn bản, không có dòng code nào thực sự tính):
# car::vif(glm_adj)
# Kiểm mức phù hợp mô hình:
# generalhoslem::logitgof(df${outcome}, fitted(glm_adj))  # Hosmer-Lemeshow
#
# broom::tidy(glm_adj, exponentiate=TRUE, conf.int=TRUE) %>% filter(term=="{exposure}")

message("03_analysis.R (Cross-sectional) — Biến: {exposure}/{outcome} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_pls_sem(v: dict) -> str:
    """03_analysis.R của đề tài PLS-SEM (23/11/2026): mô hình đo lường/cấu trúc, bootstrap, PLSpredict CHÉP từ khối PLS-SEM
    của SAP §4 (pls_sem.doc_sap). Dòng ước lượng mô hình chính THI HÀNH (◆) để G6-AUTO-09 đối chiếu họ mô hình; lượt
    chạy chính thức của G6 là `pls_sem.py chay` (seminr + kiểm chéo cSEM) qua chay_sap_g6 — script này để tái lập tay."""
    mh = v["pls_sem"]
    ct = []
    for c in mh["cau_truc"]:
        muc = ['"' + m + '"' for m in c["muc"]]
        it = "single_item(" + muc[0] + ")" if len(muc) == 1 else "c(" + ", ".join(muc) + ")"
        ct.append('  composite("' + c["ma"] + '", ' + it + (", weights = mode_B" if c["mode"] == "B" else "") + ")")
    dd = ['  paths(from = "' + a + '", to = "' + b + '")' for a, b in mh["duong_dan"]]
    pp = mh.get("plspredict")
    du_bao = (f"set.seed(SEED)\npred <- predict_pls(model = pls_model, technique = predict_DA, noFolds = {pp['k']}, "
              f"reps = {pp['lap']})\nprint(summary(pred))" if pp else "# PLSpredict: SAP §4 — không thực hiện")
    xu_ly = ("df <- df[stats::complete.cases(df[, ITEMS]), ]  # SAP §4: listwise" if mh["du_lieu_thieu"] == "listwise"
             else "# SAP §4: thay ô thiếu bằng trung bình chỉ báo — estimate_pls(missing = mean_replacement)")
    items_r = ", ".join('"' + m + '"' for c in mh["cau_truc"] for m in c["muc"])
    ct_r, dd_r = ",\n".join(ct), ",\n".join(dd)
    return (f"""\
# 03_analysis.R — PLS-SEM theo SAP §4 (seminr; kiểm chéo cSEM do tools/pls_sem.py chạy)
source(here::here("scripts", "00_setup.R"))
library(seminr)
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
SEED <- {mh['seed']}
ITEMS <- c({items_r})
{xu_ly}
mm <- constructs(
{ct_r}
)
sm <- relationships(
{dd_r}
)
pls_model <- estimate_pls(data = df, measurement_model = mm, structural_model = sm, inner_weights = path_weighting, missing = mean_replacement, missing_value = NA)  # ◆ MÔ HÌNH CHÍNH (SAP §4)
summary(pls_model)
boot <- bootstrap_model(seminr_model = pls_model, nboot = {mh['bootstrap']}, cores = 1, seed = SEED)
summary(boot, alpha = {mh['alpha']})
summary(boot, alpha = 0.10)  # KTC 90% hai phía cho HTMT
{du_bao}

message("03_analysis.R (PLS-SEM) — dữ liệu ĐÃ KHOÁ (G5)")
""")


def _r03_its_with_vars(v: dict) -> str:
    """04/12/2026 (kịch bản trọn vòng cohort_its): chuỗi thời gian ngắt quãng — hồi quy phân đoạn, sai số tự tương quan
    bậc 1, REML, bậc tự do Satterthwaite sàn 2 (SAP §4 họ «its»; Bernal 2017 PMID 27283160; Turner 2021 PMID 34454418).

    CÙNG tham số hoá với lượt chạy chính thức (`phan_tich_thiet_ke_dac_thu`, loại `chuoi_thoi_gian`): sắp theo thời
    điểm, t = 1..n, X = giai đoạn sau, tX = (t − t₁)·X ⇒ β2 = thay đổi mức tại điểm sau đầu tiên, β3 = thay đổi độ dốc.
    Biến: kết cục theo SAP §2, thời điểm = vai «thoi_gian» của ma trận biến, giai đoạn = vai «phoi_nhiem». Dòng mô hình
    THI HÀNH (◆) để G6-AUTO-09 đối chiếu họ «its»; ước lượng chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    y, t, x = v["outcome"], v["time_col"], v["exposure"]
    return f"""\
# 03_analysis.R — Chuỗi thời gian ngắt quãng: hồi quy phân đoạn, sai số AR(1), REML (SAP §4)
# Biến: kết cục={y} | thời điểm={t} | giai đoạn sau can thiệp={x} (0 = trước, 1 = sau)
# Một hàng = một thời điểm (dữ liệu chuỗi tổng hợp); mô hình KHÔNG dùng OLS (sai số tự tương quan).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# d <- df[order(df${t}), ]  # ◆ MÔ HÌNH CHÍNH (SAP §4) — sắp chuỗi theo thời điểm
# d$its_t <- seq_len(nrow(d)); d$its_x <- as.numeric(d${x})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — trục thời gian, giai đoạn
# n0 <- sum(d$its_x == 0); d$its_tx <- (d$its_t - (n0 + 1)) * d$its_x  # ◆ MÔ HÌNH CHÍNH (SAP §4) — số hạng độ dốc
# fit_its <- nlme::gls({y} ~ its_t + its_x + its_tx, data = d, correlation = nlme::corAR1(form = ~ its_t),  # ◆ MÔ HÌNH CHÍNH (SAP §4)
#                      method = "REML")
# summary(fit_its)

# Bậc tự do Satterthwaite (Turner 2021) qua emmeans — báo cáo với sàn 2 theo SAP §4:
# muc <- emmeans::emmeans(fit_its, ~its_x, at = list(its_x = c(0, 1), its_t = n0 + 1, its_tx = 0),
#                         mode = "satterthwaite")
# doc <- emmeans::emmeans(fit_its, ~its_tx, at = list(its_x = 1, its_t = n0 + 1, its_tx = c(0, 1)),
#                         mode = "satterthwaite")
# print(summary(pairs(muc, reverse = TRUE)))  # β2 — thay đổi mức + 95%CI
# print(summary(pairs(doc, reverse = TRUE)))  # β3 — thay đổi độ dốc + 95%CI

message("03_analysis.R (chuỗi thời gian ngắt quãng) — Biến: {y}/{t}/{x} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_do_lap_with_vars(v: dict) -> str:
    """06/12/2026 (G6 phương án b — trọn vòng rct_do_lap): ĐO LẶP dạng rộng (SAP §4 họ «do_lap»). Chuyển dạng rộng →
    dài theo cột của ma trận (vai «lan_do» + lần cuối, MT-14) và lịch đo G1, bỏ ô trống (lần đo thiếu — MAR, không điền
    khuyết); mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên theo người, REML, bậc tự do Satterthwaite (pbkrtest) —
    CÙNG tham số hoá với lượt chạy chính thức (`phan_tich_thiet_ke_dac_thu.do_lap`) và kịch bản kiểm chéo. Độ nhạy GEE
    (geepack, tương quan trao đổi được). Dòng mô hình THI HÀNH (◆) để G6-AUTO-09 đối chiếu họ «do_lap»; ước lượng chính
    thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    cot, moc = list(v.get("cot_lan_do") or []), list(v.get("moc_lan_do") or [])
    y, g = v.get("ket_cuc_dai") or "ket_cuc_do_lap", v.get("exposure")
    ma = v.get("ma_nguoi") or "record_id"
    ve_phai = f"thoi_gian * {g}" if g else "thoi_gian"
    giu = ", ".join(x for x in (ma, g) if x)
    return f"""\
# 03_analysis.R — ĐO LẶP (SAP §4): mô hình hỗn hợp tuyến tính trên MỌI lần đo sẵn có
# Biến: nhóm={g or "(một nhóm)"} | các lần đo={", ".join(f"{c} (t = {t:g})" for c, t in zip(cot, moc))}
# Cột theo ma trận mục tiêu–biến (vai «lan_do» + lần cuối, MT-14); thời điểm theo lịch G1 (bộ tính cỡ mẫu G3).
# Ước lượng CHÍNH: hệ số nhóm × thời gian (hiệu độ dốc) + KTC 95% Satterthwaite. Lần đo thiếu: MAR, không điền khuyết.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# cot <- c({", ".join(f'"{c}"' for c in cot)}); moc <- c({", ".join(f"{t:g}" for t in moc)})
# d <- do.call(rbind, lapply(seq_along(cot), function(i) data.frame(df[, c({", ".join(f'"{x}"' for x in (ma, g) if x)})],
#        thoi_gian = moc[i], {y} = as.numeric(df[[cot[i]]]))))   # dạng rộng → dài ({giu})
# d <- d[!is.na(d${y}), ]   # bỏ lần đo thiếu — người thiếu một lần đo vẫn đóng góp các lần đo đã có
# library(lme4); library(pbkrtest); library(geepack)
# fit_dl <- lmer({y} ~ {ve_phai} + (1 | {ma}), data = d, REML = TRUE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — mô hình hỗn hợp
# print(summary(fit_dl))
# hs <- "{"thoi_gian:" + g if g else "thoi_gian"}"; b <- fixef(fit_dl)[[hs]]; se <- sqrt(diag(as.matrix(vcov(fit_dl))))[[hs]]
# dd <- getSAT(SATmodcomp(fit_dl, hs), "ddf")   # bậc tự do Satterthwaite
# ci_lo <- b - qt(0.975, dd) * se; ci_hi <- b + qt(0.975, dd) * se   # KTC 95% hiệu độ dốc
# fit_gee <- geeglm({y} ~ {ve_phai}, id = {ma}, data = d[order(d${ma}, d$thoi_gian), ], corstr = "exchangeable")
# print(summary(fit_gee))   # độ nhạy GEE (SAP §4) — sai số chuẩn vững
message("03_analysis.R (đo lặp) — Biến: {", ".join(cot)} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_canh_tranh_with_vars(v: dict) -> str:
    """06/12/2026 (M2 — trọn vòng thuan_tap_canh_tranh): NGUY CƠ CẠNH TRANH (SAP §4 họ «canh_tranh»). Fine–Gray qua
    survival::finegray (dữ liệu đếm quá trình có trọng số nghịch đảo xác suất kiểm duyệt) + coxph(weights, cluster theo
    người) ⇒ SHR + sai số chuẩn vững; Cox theo nguyên nhân cho biến cố quan tâm và biến cố cạnh tranh; tỷ lệ mắc tích luỹ
    Aalen–Johansen (survfit đa trạng thái) theo nhóm ở mốc SAP. CÙNG tham số hoá với lượt chạy chính thức
    (`mo_hinh_canh_tranh.phan_tich`) và kịch bản kiểm chéo (`phan_tich_thiet_ke_dac_thu.R_CANH_TRANH`): Breslow, không
    timefix. Dòng mô hình THI HÀNH (◆) để G6-AUTO-09 đối chiếu họ «canh_tranh»; ước lượng chính thức do chay_sap_g6 chạy
    và kiểm chéo R/SPSS."""
    t, e, g = v["time_col"], v["su_kien_col"], v["exposure"]
    cv = list(v.get("covariates") or [])
    vp = " + ".join([g, *cv])
    return f"""\
# 03_analysis.R — NGUY CƠ CẠNH TRANH (SAP §4): Fine–Gray (SHR) + Cox theo nguyên nhân + Aalen–Johansen
# Biến: thời gian={t} | mã sự kiện={e} (0 = kiểm duyệt, 1 = biến cố quan tâm, 2 = biến cố cạnh tranh) | nhóm={g}
# Hiệp biến: {", ".join(cv) or "không (SAP §4)"}
# Biến cố cạnh tranh KHÔNG coi là kiểm duyệt: 1 − Kaplan–Meier ước lượng quá tỷ lệ mắc tích luỹ (Austin 2016).
source(here::here("scripts", "00_setup.R"))
library(survival)
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# d <- df; d$su_kien <- factor(d${e}, 0:2, c("kiem_duyet", "quan_tam", "canh_tranh")); d$ma_id <- seq_len(nrow(d))
# fgd <- finegray(Surv({t}, su_kien) ~ ., data = d, etype = "quan_tam", timefix = FALSE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — tập nguy cơ Fine–Gray
# fit_fg <- coxph(Surv(fgstart, fgstop, fgstatus) ~ {vp}, data = fgd, weights = fgwt, cluster = ma_id,  # ◆ MÔ HÌNH CHÍNH (SAP §4) — SHR
#                 ties = "breslow", control = coxph.control(timefix = FALSE))
# print(summary(fit_fg))
# shr <- summary(fit_fg)$conf.int["{g}", ]   # SHR = exp(coef) của {g} + 95%CI (sai số chuẩn vững theo người)
# ci_lo <- shr[["lower .95"]]; ci_hi <- shr[["upper .95"]]   # ước lượng CHÍNH: SHR (95%CI ci_lo; ci_hi)
# fit_cs1 <- coxph(Surv({t}, {e} == 1) ~ {vp}, data = d, ties = "breslow")   # HR theo nguyên nhân — biến cố quan tâm
# fit_cs2 <- coxph(Surv({t}, {e} == 2) ~ {vp}, data = d, ties = "breslow")   # HR theo nguyên nhân — biến cố cạnh tranh
# print(summary(fit_cs1)$conf.int["{g}", ]); print(summary(fit_cs2)$conf.int["{g}", ])   # HR + 95%CI từng loại
# cif <- survfit(Surv({t}, su_kien) ~ {g}, data = d, timefix = FALSE)   # tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm
# dac_ta <- jsonlite::read_json(file.path(STUDY_DIR, "G6_DAC_TA_SAP.json"))   # đặc tả SAP đã kiểm (chay_sap_g6 kiem)
# moc_cif <- unlist(Filter(function(p) identical(p$vai, "chinh"), dac_ta$phan_tich)[[1]]$tham_so$moc_cif)  # mốc SAP §4
# print(summary(cif, times = moc_cif))   # ĐÚNG mốc của đặc tả — chay_sap_g6 chạy cùng mốc này
# fit_tt <- coxph(Surv(fgstart, fgstop, fgstatus) ~ {vp} + tt({g}), tt = function(x, t, ...) x * log(t), data = fgd,
#                 weights = fgwt, cluster = ma_id, ties = "breslow")   # kiểm hazard dưới phân phối tỷ lệ (nhóm × log t)
message("03_analysis.R (nguy cơ cạnh tranh) — Biến: {t}/{e}/{g} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_diem_xu_huong_with_vars(v: dict) -> str:
    """06/12/2026 (M3 — trọn vòng thuan_tap_diem_xu_huong): ĐIỂM XU HƯỚNG IPTW (SAP §4 họ «diem_xu_huong»). Dòng mô hình
    chính THI HÀNH (◆) là lời gọi `diem_xu_huong()` (hàm nạp ở 00_setup.R — `HAM_R_DIEM_XU_HUONG`, cùng công thức với
    lượt chạy chính thức và kịch bản kiểm chéo) trên dữ liệu ĐÃ KHOÁ, để G6-AUTO-09 đối chiếu họ «diem_xu_huong»; ước
    lượng chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS. Độ nhạy ATT/ATE còn lại để dạng chú thích."""
    y, g, kieu, uoc = v["outcome"], v["exposure"], v.get("iptw_kieu") or "nhi_phan", v.get("iptw_uoc_luong") or "ATE"
    hb = list(v.get("covariates") or [])
    hb_r = ", ".join(f'"{h}"' for h in hb)
    khac = "ATT" if uoc == "ATE" else "ATE"
    chinh = "rd" if kieu == "nhi_phan" else "md"
    return f"""\
# 03_analysis.R — ĐIỂM XU HƯỚNG IPTW (SAP §4): trọng số nghịch đảo xác suất điều trị ({uoc})
# Biến: kết cục={y} ({'nhị phân 0/1' if kieu == 'nhi_phan' else 'liên tục'}) | nhóm={g} (0/1)
# Mô hình điểm xu hướng (biến gây nhiễu định trước): {", ".join(hb)}
# Hàm diem_xu_huong() nạp ở 00_setup.R; sai số chuẩn sandwich::sandwich (HC0, trọng số coi là cố định).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- diem_xu_huong(df, y = "{y}", g = "{g}", hb = c({hb_r}), uoc = "{uoc}", kieu = "{kieu}")  # ◆ MÔ HÌNH CHÍNH (SAP §4) — IPTW
# print(summary(kq$ps))   # mô hình điểm xu hướng
# h <- kq$hieu${chinh}; ci_lo <- h[["ci_lo"]]; ci_hi <- h[["ci_hi"]]   # ước lượng CHÍNH + 95%CI (sandwich)
# print(round(do.call(rbind, kq$hieu), 4))   # {'hiệu nguy cơ (rd) · log RR (rr) · log OR (or)' if kieu == 'nhi_phan' else 'hiệu trung bình (md)'}
# print(round(kq$can_bang, 3)); stopifnot(all(abs(kq$can_bang[, "sau"]) < 0.1))   # cân bằng định trước |SMD| < 0,1
# print(range(stats::fitted(kq$ps))); print(round(kq$ess, 1)); print(max(kq$w))   # chồng lấn · ESS Kish · trọng số lớn nhất
# kq_dn <- diem_xu_huong(df, y = "{y}", g = "{g}", hb = c({hb_r}), uoc = "{khac}", kieu = "{kieu}")   # độ nhạy {khac} (SAP §9)
message("03_analysis.R (điểm xu hướng IPTW) — Biến: {y}/{g} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_nhi_thuc_am_with_vars(v: dict) -> str:
    """06/12/2026 (M4 — trọn vòng rct_nhi_thuc_am): HỒI QUY NHỊ THỨC ÂM NB2 (SAP §4 họ «nhi_thuc_am»). Dòng mô hình chính
    (◆) là `MASS::glm.nb(` trên dữ liệu ĐÃ KHOÁ, ca đầy đủ, offset log thời gian theo dõi (vai «thoi_gian» của ma trận —
    `ap_nhi_thuc_am`), để G6-AUTO-09 đối chiếu họ «nhi_thuc_am»; ước lượng chính thức (cùng tham số hoá MASS) do
    chay_sap_g6 chạy và kiểm chéo R/SPSS GENLIN NEGBIN. KHÔNG có glm Poisson ở script này: kiểm định quá phân tán là tỷ
    số hợp lý trong bộ máy (một glm Poisson cạnh glm.nb là mẫu «chọn Poisson/nhị thức âm theo quá phân tán» — phương
    pháp NGOÀI PHẠM VI khi SAP không khai)."""
    y, g, tg = v["outcome"], v["exposure"], v.get("nb_thoi_gian")
    hb = list(v.get("covariates") or [])
    ve_phai = " + ".join([g, *hb]) + (f" + offset(log({tg}))" if tg else "")
    ve_tho = g + (f" + offset(log({tg}))" if tg else "")
    cot = ", ".join(f'"{c}"' for c in [y, g, *hb, *([tg] if tg else [])])
    return f"""\
# 03_analysis.R — HỒI QUY NHỊ THỨC ÂM (SAP §4): kết cục đếm, NB2 liên kết log{', offset log thời gian theo dõi' if tg else ''}
# Biến: kết cục={y} (số biến cố, nguyên ≥ 0) | nhóm={g} (0/1){f' | thời gian theo dõi={tg} (> 0)' if tg else ''}
# Hiệp biến định trước (SAP §5): {", ".join(hb) or "không"}
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# d <- df[stats::complete.cases(df[, c({cot})]), ]   # ca đầy đủ (SAP §6)
# m <- MASS::glm.nb({y} ~ {ve_phai}, data = d)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — nhị thức âm NB2
# b <- stats::coef(m)[["{g}"]]; se <- sqrt(stats::vcov(m)["{g}", "{g}"])
# irr <- exp(b); ci_lo <- exp(b - stats::qnorm(0.975) * se); ci_hi <- exp(b + stats::qnorm(0.975) * se)   # IRR + 95%CI Wald
# print(c(irr = irr, ci_lo = ci_lo, ci_hi = ci_hi, theta = m$theta, alpha = 1 / m$theta))
# m_tho <- MASS::glm.nb({y} ~ {ve_tho}, data = d)   # độ nhạy không hiệu chỉnh (SAP §9)
message("03_analysis.R (nhị thức âm) — Biến: {y}/{g}{f'/{tg}' if tg else ''} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_dong_thuan_with_vars(v: dict) -> str:
    """06/12/2026 (M5 — trọn vòng cat_ngang_dong_thuan): ĐỒNG THUẬN hai phương pháp đo (SAP §4 họ «dong_thuan»). Độ
    chệch + giới hạn đồng thuận 95% kèm KTC (Bland & Altman 1986/1999), chệch tỷ lệ (hồi quy hiệu theo trung bình),
    ICC(A,1) đồng thuận tuyệt đối — CÙNG công thức với bộ máy G6 (`mo_hinh_dong_thuan.phan_tich`) và kịch bản kiểm
    chéo (`phan_tich_thiet_ke_dac_thu.R_DONG_THUAN`). Cặp phép đo theo ma trận (`ap_dong_thuan`). Lời gọi `irr::icc(` là
    dòng nhận diện họ «dong_thuan» đầu tiên (G6-AUTO-09) — đứng TRƯỚC `lm(` của chệch tỷ lệ; KHÔNG dùng `cor(` (tương
    quan Pearson không đo đồng thuận)."""
    a, b, dl = v["outcome"], v["dt_phuong_phap_b"], v.get("dt_nguong")
    doi_chieu = (f"# cat(sprintf(\"Đối chiếu ±{dl:g}: cận ngoài KTC 95%% của giới hạn [%.2f; %.2f] %s\\n\", "
                 f"loa_ktc[1], loa_ktc[2], ifelse(-{dl:g} <= loa_ktc[1] & loa_ktc[2] <= {dl:g}, \"nằm trong ngưỡng — "
                 "đạt\", \"vượt ngưỡng — chưa đạt\")))\n" if dl else
                 "# (G1 chưa chốt ngưỡng chấp nhận Δ — không in dòng đối chiếu)\n")
    return f"""\
# 03_analysis.R — ĐỒNG THUẬN hai phương pháp đo (SAP §4): Bland–Altman + ICC(A,1), ca đủ cả hai phép đo
# Biến: phương pháp cần đánh giá={a} | phương pháp so sánh={b} | hiệu = {a} − {b}
# Ngưỡng chấp nhận lâm sàng Δ (định trước ở G1): {f'±{dl:g}' if dl else 'chưa khai'}
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# d <- df[stats::complete.cases(df[, c("{a}", "{b}")]), ]   # ca đủ cả hai phép đo (SAP §6)
# a <- as.numeric(d${a}); b <- as.numeric(d${b}); dd <- a - b; mm <- (a + b) / 2; n <- length(dd)
# ic <- irr::icc(cbind(a, b), model = "twoway", type = "agreement", unit = "single")  # ◆ MÔ HÌNH CHÍNH (SAP §4) — ICC(A,1)
# bias <- mean(dd); s <- stats::sd(dd); tq <- stats::qt(0.975, n - 1)   # ◆ độ chệch Bland–Altman + KTC 95% theo t
# bias_ktc <- bias + c(-1, 1) * tq * s / sqrt(n)
# loa <- bias + c(-1.96, 1.96) * s; se_loa <- sqrt(3 * s^2 / n)        # giới hạn đồng thuận 95% (Bland & Altman 1999)
# loa_ktc <- c(loa[1] - tq * se_loa, loa[2] + tq * se_loa)              # cận ngoài KTC 95% của hai giới hạn
# cb <- summary(stats::lm(dd ~ mm))$coefficients   # chệch tỷ lệ: hồi quy hiệu theo trung bình hai phép đo
# sw <- stats::shapiro.test(dd)                    # chuẩn của hiệu (giả định của giới hạn đồng thuận)
# print(c(n = n, bias = bias, bias_lo = bias_ktc[1], bias_hi = bias_ktc[2], loa_lo = loa[1], loa_hi = loa[2])); print(ic)
{doi_chieu}message("03_analysis.R (đồng thuận) — Biến: {a}/{b} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_gop_mang_luoi_with_vars(v: dict) -> str:
    """11/12/2026 (YC-06 — trọn vòng gộp mạng lưới): mọi cặp + không nhất quán (SAP §4 họ «gop_mang_luoi»). Dòng mô hình
    chính (◆) là lời gọi `gop_mang_luoi(` (hàm nạp ở 00_setup.R — `HAM_R_GOP_MANG_LUOI`) để G6-AUTO-09 đối chiếu họ; số
    chính thức (kể cả tách nút và P-score) do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    c = {k: v.get(f"nm_{k}") for k in ("nhan", "can_thiep_1", "can_thiep_2", "hieu_ung", "sai_so")}
    return f"""\
# 03_analysis.R — GỘP MẠNG LƯỚI TẦN SUẤT (SAP §4): so sánh trực tiếp + gián tiếp dưới giả định nhất quán
# Biến: hiệu ứng {c['hieu_ung']} (SE {c['sai_so']}) của {c['can_thiep_1']} so với {c['can_thiep_2']}; mã {c['nhan']}
# Mỗi dòng là MỘT nghiên cứu hai nhánh — PRISMA-NMA 2015 mục S1–S5.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- gop_mang_luoi(df, "{c['nhan']}", "{c['can_thiep_1']}", "{c['can_thiep_2']}", "{c['hieu_ung']}", "{c['sai_so']}")  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# print(kq$so_voi_tham_chieu)                  # hiệu ứng ngẫu nhiên so với tham chiếu, 95%CI (ci_lo, ci_hi)
# print(c(Q = kq$Q, df = kq$df, tau2 = kq$tau2, Q_giua = kq$Q_giua))   # không đồng nhất + không nhất quán
message("03_analysis.R (gộp mạng lưới) | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_ca_thuan_tap_with_vars(v: dict) -> str:
    """17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): Cox có trọng số trên tiểu thuần tập + mọi ca (SAP §4 họ
    «ca_thuan_tap»). Dòng mô hình chính (◆) là lời gọi `cox_ca_thuan_tap(` (hàm nạp ở 00_setup.R —
    `HAM_R_CA_THUAN_TAP`) với trọng số Prentice, để G6-AUTO-09 đối chiếu họ «ca_thuan_tap»; Barlow (độ nhạy) và kiểm
    hazard tỷ lệ để dạng chú thích. Số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    t, e, s, g, N = v["time_col"], v["su_kien_col"], v["ctt_s"], v["exposure"], int(v["ctt_N"])
    hb = list(v.get("covariates") or [])
    hb_r = ", ".join(f'"{h}"' for h in hb)
    return f"""\
# 03_analysis.R — CA–THUẦN TẬP (SAP §4): Cox có trọng số trên tiểu thuần tập ngẫu nhiên cùng mọi ca
# Biến: thời gian={t} | ca={e} (0/1) | tiểu thuần tập={s} (0/1) | nhóm={g} | thuần tập nguồn N={N} (G1)
# Hiệp biến: {", ".join(hb) or "không (SAP §4)"}
# Ca ngoài tiểu thuần tập chỉ vào tập nguy cơ tại thời điểm biến cố của mình; Cox không trọng số coi mẫu là thuần tập
# đầy đủ ⇒ HR và KTC sai (Barlow 1999). Sai số chuẩn vững theo người (Therneau & Li 1999).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- cox_ca_thuan_tap(df, t = "{t}", e = "{e}", s = "{s}", g = "{g}", hb = c({hb_r}), N = {N}, cach = "prentice")  # ◆ MÔ HÌNH CHÍNH (SAP §4) — ca–thuần tập
# print(summary(kq$mo_hinh))
# hr <- summary(kq$mo_hinh)$conf.int["{g}", ]   # HR = exp(coef) của {g} + 95%CI (sai số chuẩn vững theo người)
# ci_lo <- hr[["lower .95"]]; ci_hi <- hr[["upper .95"]]   # ước lượng CHÍNH: HR Prentice (95%CI ci_lo; ci_hi)
# kq_ba <- cox_ca_thuan_tap(df, t = "{t}", e = "{e}", s = "{s}", g = "{g}", hb = c({hb_r}), N = {N}, cach = "barlow")   # độ nhạy Barlow (SAP §9)
# print(summary(kq_ba$mo_hinh)$conf.int["{g}", ]); print(c(alpha = kq$alpha, n_tieu = kq$n_tieu, n_ca = kq$n_ca))
message("03_analysis.R (ca–thuần tập) — Biến: {t}/{e}/{s}/{g} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_sccs_with_vars(v: dict) -> str:
    """17/12/2026 (loại 10/23 — trọn vòng chuỗi ca tự đối chứng): Poisson có điều kiện theo người với offset log số ngày
    từng khoảng (SAP §4 họ «sccs»). Dòng mô hình chính (◆) là lời gọi `sccs_poisson_dk(` (hàm nạp ở 00_setup.R —
    `HAM_R_SCCS`) để G6-AUTO-09 đối chiếu họ «sccs»; kiểm cửa sổ trước phơi nhiễm để dạng chú thích. Số chính thức do
    chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    qs, bc, pn = v["time_col"], v["outcome"], v["exposure"]
    a, b = v["sccs_cs"]
    w2 = b - a + 1
    return f"""\
# 03_analysis.R — CHUỖI CA TỰ ĐỐI CHỨNG (SAP §4): Poisson có điều kiện theo người, offset log số ngày của từng khoảng
# Biến: giai đoạn quan sát={qs} (ngày) | ngày biến cố={bc} | ngày bắt đầu phơi nhiễm={pn} | cửa sổ nguy cơ ngày {a}–{b}
# Chỉ dữ liệu ca; mỗi người là đối chứng của chính mình — đặc điểm không đổi theo thời gian tự triệt tiêu (Farrington
# 1995). Hồi quy giữa người không dùng được: mọi người trong mẫu đều là ca (Whitaker 2006).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- sccs_poisson_dk(df, qs = "{qs}", bc = "{bc}", pn = "{pn}", a = {a}, b = {b})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — chuỗi ca tự đối chứng
# print(summary(kq$mo_hinh)$coefficients["nc", ])   # hệ số log IRR của cửa sổ nguy cơ
# ci_lo <- kq$ci[1]; ci_hi <- kq$ci[2]   # ước lượng CHÍNH: IRR cửa sổ nguy cơ (95%CI ci_lo; ci_hi)
# kq_tr <- sccs_poisson_dk(df, qs = "{qs}", bc = "{bc}", pn = "{pn}", a = {a}, b = {b}, w = {w2})   # kiểm phơi nhiễm phụ thuộc biến cố (cửa sổ trước {w2} ngày)
# print(c(IRR = kq$irr, lo = ci_lo, hi = ci_hi, n = kq$n))
message("03_analysis.R (chuỗi ca tự đối chứng) — Biến: {qs}/{bc}/{pn} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_giai_thua_with_vars(v: dict) -> str:
    """17/12/2026 (loại 13/23 — trọn vòng thử nghiệm ngẫu nhiên giai thừa): hồi quy tuyến tính của kết cục theo hai yếu
    tố (SAP §4 họ «giai_thua»). Dòng mô hình chính (◆) là lời gọi `giai_thua_lm(` (hàm nạp ở 00_setup.R —
    `HAM_R_GIAI_THUA`) để G6-AUTO-09 đối chiếu họ «giai_thua». Số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    o, a, b = v["outcome"], v["exposure"], v.get("gt_yeu_to_b") or "yeu_to_b"
    hb = list(v.get("covariates") or [])
    cv = "c(" + ", ".join(f'"{h}"' for h in hb) + ")"
    return f"""\
# 03_analysis.R — THỬ NGHIỆM GIAI THỪA 2 × 2 (SAP §4): phân tích giai thừa theo hai yếu tố
# Biến: kết cục={o} | yếu tố A={a} | yếu tố B={b} (0/1 — hai so sánh chính trên cùng người tham gia)
# Hiệp biến định trước (SAP §5): {", ".join(hb) or "không"}
# Mỗi so sánh chính: mọi người được phân yếu tố so với mọi người không được phân, hiệu chỉnh yếu tố kia; tương tác A × B
# báo kèm KTC 95% dù không có ý nghĩa (CONSORT giai thừa 2023 mục 17a) — không chọn phân tích theo kiểm định tương tác.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- giai_thua_lm(df, y = "{o}", a = "{a}", b = "{b}", cv = {cv})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — giai thừa
# print(c(hieu_A = kq$hieu_a, kq$ci_a, hieu_B = kq$hieu_b, kq$ci_b, n = kq$n))   # ước lượng CHÍNH từng yếu tố
# print(c(tuong_tac = kq$tuong_tac, kq$ci_tuong_tac)); print(kq$tho); print(kq$trung_binh)
message("03_analysis.R (thử nghiệm giai thừa) — Biến: {o}/{a}/{b} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_di_truyen_with_vars(v: dict) -> str:
    """17/12/2026 (loại 12/23 — trọn vòng nghiên cứu liên quan di truyền): hồi quy logistic CỘNG TÍNH theo số bản sao
    alen thứ yếu (SAP §4 họ «di_truyen»). Dòng mô hình chính (◆) là lời gọi `di_truyen_logistic(` (hàm nạp ở
    00_setup.R — `HAM_R_DI_TRUYEN`) để G6-AUTO-09 đối chiếu họ «di_truyen». Số chính thức do chay_sap_g6 chạy và kiểm
    chéo R/SPSS."""
    o, x = v["outcome"], v.get("dt_kieu_gen") or v["exposure"]
    hb = list(v.get("covariates") or [])
    cv = "c(" + ", ".join(f'"{h}"' for h in hb) + ")"
    return f"""\
# 03_analysis.R — LIÊN QUAN DI TRUYỀN (SAP §4): logistic cộng tính theo số bản sao alen thứ yếu
# Biến: nhóm bệnh–chứng={o} | kiểu gen={x} (0, 1, 2 bản sao alen thứ yếu — mô hình CỘNG TÍNH do G1 chốt trước)
# Hiệp biến định trước (SAP §5): {", ".join(hb) or "không"}
# Phân tích theo KIỂU GEN, không theo alen: bảng alen coi mỗi người là hai quan sát độc lập nên sai khi quần thể lệch
# cân bằng Hardy–Weinberg (Sasieni 1997). Liên quan tìm được không nói về cơ chế ở mức phân tử (Price 2006).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- di_truyen_logistic(df, nh = "{o}", kg = "{x}", cv = {cv})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — liên quan di truyền
# ci_lo <- kq$ci[1]; ci_hi <- kq$ci[2]   # ước lượng CHÍNH: OR mỗi bản sao alen thứ yếu (95%CI ci_lo; ci_hi)
# print(c(OR = kq$or, lo = ci_lo, hi = ci_hi, OR_tho = kq$or_tho, n = kq$n))
# print(c(xu_huong_chi = kq$chi_xu_huong, LR_2df = kq$lr_2df))   # Cochran–Armitage + mô hình kiểu gen 2 bậc tự do
message("03_analysis.R (liên quan di truyền) — Biến: {o}/{x} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_sinh_thai_with_vars(v: dict) -> str:
    """17/12/2026 (loại 11/23 — trọn vòng nghiên cứu sinh thái): hồi quy nhị thức âm theo KHU VỰC với offset log số ca kỳ
    vọng (SAP §4 họ «sinh_thai»). Dòng mô hình chính (◆) là lời gọi `sinh_thai_nb(` (hàm nạp ở 00_setup.R —
    `HAM_R_SINH_THAI`) để G6-AUTO-09 đối chiếu họ «sinh_thai». Số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    o, e, x, d_ = v["outcome"], v["st_ky_vong"], v["exposure"], v["st_delta"]
    hb = list(v.get("covariates") or [])
    cv = "c(" + ", ".join(f'"{h}"' for h in hb) + ")"
    return f"""\
# 03_analysis.R — NGHIÊN CỨU SINH THÁI (SAP §4): hồi quy nhị thức âm theo khu vực, offset log số ca kỳ vọng
# Biến: số ca={o} | số ca kỳ vọng={e} (chuẩn hoá gián tiếp) | phơi nhiễm khu vực={x} (tỷ số tỷ suất mỗi {d_:g} đơn vị)
# Hiệp biến khu vực định trước (SAP §5): {", ".join(hb) or "không"}
# Đơn vị phân tích là KHU VỰC: tỷ số tỷ suất mô tả liên quan giữa các khu vực, không suy ra nguy cơ của từng người
# (ngụy biện sinh thái — Morgenstern 1995).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- sinh_thai_nb(df, o = "{o}", e = "{e}", x = "{x}", d = {d_:g}, cv = {cv})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — nghiên cứu sinh thái
# ci_lo <- kq$ci[1]; ci_hi <- kq$ci[2]   # ước lượng CHÍNH: tỷ số tỷ suất mỗi {d_:g} đơn vị (95%CI ci_lo; ci_hi)
# print(c(RR = kq$rr, lo = ci_lo, hi = ci_hi, theta = kq$theta, LR = kq$lr, SMR = kq$smr, n = kq$n))
# print(c(RR_bo_sung = kq$rr_qp, lo = kq$ci_qp[1], hi = kq$ci_qp[2]))   # phân tích bổ sung quasi-Poisson (SAP §4)
message("03_analysis.R (nghiên cứu sinh thái) — Biến: {o}/{e}/{x} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_delphi_with_vars(v: dict) -> str:
    """16/12/2026 (loại 4/23 — trọn vòng đồng thuận Delphi): tổng hợp điểm chấm từng mục ở từng vòng (SAP §4 họ
    «delphi»). Dòng mô hình chính (◆) là lời gọi `dong_thuan_delphi(` (hàm nạp ở 00_setup.R — `HAM_R_DELPHI`) để
    G6-AUTO-09 đối chiếu họ «delphi»; số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    cot, R = list(v["dp_cot"]), int(v["dp_vong"])
    nhom = ", ".join("c(" + ", ".join(f'"{c}"' for c in cot[i:i + R]) + ")" for i in range(0, len(cot), R))
    return f"""\
# 03_analysis.R — ĐỒNG THUẬN CHUYÊN GIA DELPHI (SAP §4): tổng hợp điểm chấm 1–9 từng mục ở từng vòng
# Biến: {len(cot) // R} mục × {R} vòng; ngưỡng đồng thuận {v.get('dp_nguong')}; {v.get('dp_moi')} chuyên gia được mời
# Mỗi dòng một thành viên; ô trống = không phản hồi vòng đó (không điền khuyết — ACCORD 2024). Không KTC, không kiểm định.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- dong_thuan_delphi(df, nhom = list({nhom}), nguong = {v.get('dp_nguong')})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — Delphi
# print(table(kq$phan_loai))                      # số mục đưa vào / loại / chưa đồng thuận ở vòng cuối
message("03_analysis.R (đồng thuận Delphi) — {len(cot) // R} mục × {R} vòng | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_mo_ta_ca_with_vars(v: dict) -> str:
    """16/12/2026 (loại 3/23 — trọn vòng báo cáo ca): diễn tiến từng chỉ số theo dòng thời gian (SAP §4 họ
    «mo_ta_ca»). Dòng mô hình chính (◆) là lời gọi `dien_tien_ca(` (hàm nạp ở 00_setup.R — `HAM_R_MO_TA_CA`) để
    G6-AUTO-09 đối chiếu họ «mo_ta_ca»; số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    cot, ngay, phu = list(v["ca_cot"]), list(v["ca_ngay"]), list(v.get("ca_phu") or [])
    ds = ", ".join(f'"{c}"' for c in cot)
    dn = ", ".join(f"{x:g}" for x in ngay)
    dp = ", ".join(f'"{c}"' for c in phu)
    return f"""\
# 03_analysis.R — BÁO CÁO CA LÂM SÀNG (SAP §4): diễn tiến từng chỉ số theo dòng thời gian của MỘT người bệnh
# Biến: chỉ số chính từng mốc = {', '.join(cot)}; ngày mốc = {dn}
# Một dòng — một người bệnh; mỗi cột một mốc (CARE 2013 mục 7 và 10). Mô tả — không KTC, không kiểm định.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- dien_tien_ca(df, cot_moc = c({ds}), ngay_moc = c({dn}), cot_phu = c({dp}))  # ◆ MÔ HÌNH CHÍNH (SAP §4) — báo cáo ca
# for (x in kq) print(x$chuoi)                  # dòng thời gian từng chỉ số
message("03_analysis.R (báo cáo ca) — {len(cot)} mốc | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_n_cua_1_with_vars(v: dict) -> str:
    """11/12/2026 (YC-06 — trọn vòng loạt N-of-1): ước lượng từng người + gộp (SAP §4 họ «n_cua_1»). Dòng mô hình chính
    (◆) là lời gọi `loat_n_cua_1(` (hàm nạp ở 00_setup.R — `HAM_R_N_CUA_1`) để G6-AUTO-09 đối chiếu họ «n_cua_1»; số
    chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    cot = list(v["n1_cot"])
    ds = ", ".join(f'"{c}"' for c in cot)
    return f"""\
# 03_analysis.R — LOẠT THỬ NGHIỆM N-of-1 (SAP §4): ước lượng từng người + gộp t một mẫu trên trung bình từng người
# Biến: hiệu B − A từng chu kỳ = {', '.join(cot)}
# Mỗi dòng là MỘT người; mỗi cột một chu kỳ (trường calc tính sau khoá) — CENT 2015 mục 12a, 17a.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- loat_n_cua_1(df, cot_chu_ky = c({ds}))  # ◆ MÔ HÌNH CHÍNH (SAP §4) — loạt N-of-1
# print(kq$tung_nguoi)                          # hiệu B − A từng người, 95%CI theo t (bậc tự do số chu kỳ − 1)
# ci_lo <- kq$gop[["ci_lo"]]; ci_hi <- kq$gop[["ci_hi"]]   # 95%CI của hiệu gộp (bậc tự do số người − 1)
# print(kq$gop); print(sqrt(kq$psi2))           # gộp + ψ (tương tác điều trị × người)
message("03_analysis.R (loạt N-of-1) — {len(cot)} chu kỳ | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_ban_do_with_vars(v: dict) -> str:
    """11/12/2026 (YC-06 — trọn vòng tổng quan phạm vi): đếm nguồn theo nhóm + KTC Wilson + bảng chéo (SAP §4 họ
    «ban_do»). Dòng mô hình chính (◆) là lời gọi `ban_do_chung_cu(` (hàm nạp ở 00_setup.R — `HAM_R_BAN_DO`) để
    G6-AUTO-09 đối chiếu họ «ban_do»; số chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    cot, cc = v["bd_cot"], v.get("bd_cot_cheo")
    goi_cheo = f', cot_cheo = "{cc}"' if cc else ""
    nhan_cheo, nhan_msg = (f" | chiều thứ hai={cc}", f" x {cc}") if cc else ("", "")
    return f"""\
# 03_analysis.R — TỔNG QUAN PHẠM VI (SAP §4): lập bản đồ chứng cứ — đếm nguồn theo nhóm, KTC Wilson, bảng chéo
# Biến: biểu đồ hoá={cot}{nhan_cheo}
# Mỗi dòng là MỘT nguồn đã biểu đồ hoá; không gộp hiệu ứng, không kiểm định (PRISMA-ScR; JBI 2020).
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- ban_do_chung_cu(df, cot = "{cot}"{goi_cheo})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — bản đồ chứng cứ
# print(kq$nhom)                                   # số nguồn, tỷ lệ, KTC 95% Wilson theo nhóm
# ci_lo <- kq$nhom$ci_lo; ci_hi <- kq$nhom$ci_hi   # 95%CI Wilson của tỷ lệ từng nhóm (báo kèm mọi tỷ lệ)
# print(kq$bang_cheo); print(kq$so_o_trong)        # bản đồ hai chiều + số ô trống (khoảng trống chứng cứ)
message("03_analysis.R (tổng quan phạm vi) — Biến: {cot}{nhan_msg} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_mr_with_vars(v: dict) -> str:
    """10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): IVW (chính) + MR-Egger + trung vị có trọng số trên
    thống kê tóm tắt (SAP §4 họ «mr»). Dòng mô hình chính (◆) là lời gọi `mr_hai_mau(` (hàm nạp ở 00_setup.R —
    `HAM_R_MR`) để G6-AUTO-09 đối chiếu họ «mr»; ước lượng chính thức do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    snp, bx, sx, by, sy = (v[f"mr_{k}"] for k in ("snp", "beta_x", "se_x", "beta_y", "se_y"))
    return f"""\
# 03_analysis.R — NGẪU NHIÊN MENDEL HAI MẪU (SAP §4): IVW + MR-Egger + trung vị có trọng số trên thống kê tóm tắt
# Biến: SNP={snp} | β SNP–phơi nhiễm={bx} (SE {sx}) | β SNP–kết cục={by} (SE {sy})
# Mỗi dòng là MỘT biến thể di truyền đã gom cụm và hài hoà alen; không có người tham gia trong dữ liệu.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- mr_hai_mau(df, snp = "{snp}", bx = "{bx}", sx = "{sx}", by = "{by}", sy = "{sy}")  # ◆ MÔ HÌNH CHÍNH (SAP §4) — IVW
# ci_lo <- kq$ivw[["ci_lo"]]; ci_hi <- kq$ivw[["ci_hi"]]   # KTC 95% của IVW tác động ngẫu nhiên nhân tính
# print(kq$ivw); print(kq$egger); print(kq$trung_vi)       # độ nhạy: MR-Egger (hệ số chặn = đa hiệu) + trung vị
# print(c(F_tb = mean(kq$f), F_min = min(kq$f), Q = kq$q, p_Q = kq$p_q))   # giả định biến công cụ (SAP §8)
message("03_analysis.R (ngẫu nhiên Mendel hai mẫu) — Biến: {by} ~ {bx} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_mot_nhanh_with_vars(v: dict) -> str:
    """08/12/2026 (việc 3 — trọn vòng thử nghiệm một nhánh): tỷ lệ đáp ứng so với p0 (SAP §4 họ «mot_nhanh»). Dòng mô
    hình chính (◆) là lời gọi `mot_nhanh(` (hàm nạp ở 00_setup.R — `HAM_R_MOT_NHANH`, cùng công thức với lượt chạy chính
    thức và kịch bản kiểm chéo) để G6-AUTO-09 đối chiếu họ «mot_nhanh»; ước lượng chính thức do chay_sap_g6 chạy và kiểm
    chéo R/SPSS. Thiết kế Simon và p0 lấy từ G1 đã chốt (`ap_mot_nhanh`)."""
    y, p0, tk, gd = v["outcome"], v["mn_p0"], v.get("mn_thiet_ke"), v.get("mn_giai_doan")
    goi = (f'n1 = {tk["n1"]}, r1 = {tk["r1"]}, nk = {tk["n_ke_hoach"]}, r = {tk["r"]}, gd = "{gd}"' if tk else "")
    thiet_ke = (f"Simon hai giai đoạn n1 = {tk['n1']}, r1 = {tk['r1']}, n = {tk['n_ke_hoach']}, r = {tk['r']} "
                f"(giai đoạn tuyển = {gd})" if tk else "một giai đoạn")
    phu = ("# print(c(x1 = kq$x1, dung_giai_doan_1 = kq$dung_gd1, trung_vi = kq$trung_vi, p_quy_uoc = kq$p_quy_uoc))"
           "   # suy luận theo thứ tự giai đoạn\n" if tk else "")
    return f"""\
# 03_analysis.R — THỬ NGHIỆM MỘT NHÁNH (SAP §4): tỷ lệ đáp ứng so với p0, ITT
# Biến: kết cục đáp ứng={y} (0/1) | p0={p0:g} | thiết kế: {thiet_ke}
# Không có nhóm so sánh: tỷ lệ đáp ứng so với ngưỡng định trước, không phải tác động so với điều trị khác.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# kq <- mot_nhanh(df, y = "{y}", p0 = {p0!r}{', ' + goi if goi else ''})  # ◆ MÔ HÌNH CHÍNH (SAP §4) — một nhánh
# ci_lo <- kq$ci90[1]; ci_hi <- kq$ci90[2]   # KTC 90% hai phía (nhất quán với kiểm định một phía α = 0,05)
# print(c(n = kq$n, x = kq$x, ty_le = kq$ty_le, p = kq$p, ci_lo = ci_lo, ci_hi = ci_hi, bac_bo_h0 = kq$bac_bo_h0))
{phu}message("03_analysis.R (thử nghiệm một nhánh) — Biến: {y} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_truoc_sau_with_vars(v: dict) -> str:
    """05/12/2026 (M7 bước 3, kịch bản trọn vòng cohort_truoc_sau): trước–sau GHÉP CẶP — cùng người đo hai lần (SAP §4
    họ «paired»). Nhị phân 0/1: McNemar tiệm cận không hiệu chỉnh liên tục (Fagerland 2013, PMID 23848987) trên bảng cặp
    + hiệu tỷ lệ sau − trước; liên tục: t ghép cặp trên hiệu sau − trước. CÙNG tham số hoá với lượt chạy chính thức
    (`phan_tich_thiet_ke_dac_thu.truoc_sau`): một dòng mỗi người, ca đủ cả hai lần đo. Cặp lần đo từ ma trận mục tiêu–biến
    (vai «do_truoc», MT-13 — `ap_cap_truoc_sau`). Dòng mô hình THI HÀNH (◆) để G6-AUTO-09 đối chiếu họ «paired»; ước
    lượng chính thức + KTC Newcombe do chay_sap_g6 chạy và kiểm chéo R/SPSS."""
    y, x, kieu = v["outcome"], v["cap_truoc"], v["ket_cuc_kieu"]
    if kieu == "nhi_phan":
        # 05/12/2026 (lượt trọn vòng ts2): guardrail R6 đòi script có KTC — trước đó nhánh này chỉ có McNemar + hiệu tỷ
        # lệ ⇒ G6 FAIL. KTC Newcombe là MỘT bản mã R dùng chung với kịch bản kiểm chéo (đã đối chiếu KHOP).
        import phan_tich_thiet_ke_dac_thu as PTDT  # noqa: PLC0415

        newcombe = "".join(f"# {dong}\n" for dong in PTDT.R_NEWCOMBE_GHEP_CAP.splitlines())
        than = (f"# tab <- table(truoc = factor(d${x}, levels = c(1, 0)), sau = factor(d${y}, levels = c(1, 0)))  "
                "# ◆ MÔ HÌNH CHÍNH (SAP §4) — bảng cặp\n"
                "# fit_ts <- mcnemar.test(tab, correct = FALSE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — McNemar tiệm cận\n"
                "# print(tab); print(fit_ts)\n"
                f"# x <- d${x}; y <- d${y}; n <- nrow(d)   # hiệu tỷ lệ sau − trước + 95%CI Newcombe (PMID 9839354)\n"
                + newcombe +
                '# cat(sprintf("Hiệu tỷ lệ sau − trước = %.4f (95%CI %.4f; %.4f)\\n", p1 - p2, ci_lo, ci_hi))\n')
    else:
        than = (f"# fit_ts <- t.test(d${y}, d${x}, paired = TRUE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — t ghép cặp\n"
                "# print(fit_ts)   # hiệu trung bình sau − trước + 95%CI\n"
                "# ci_lo <- fit_ts$conf.int[1]; ci_hi <- fit_ts$conf.int[2]   # KTC 95% theo t, df = n − 1\n")
    return f"""\
# 03_analysis.R — Trước–sau GHÉP CẶP (SAP §4): cùng người đo hai lần, ca đủ cả hai lần đo
# Biến: lần đo trước={x} | lần đo sau (kết cục chính)={y} | kiểu kết cục={kieu}
# Không có nhóm chứng: hiệu sau − trước là THAY ĐỔI trên cùng người, không phải tác động nhân quả.
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# d <- df[!is.na(df${x}) & !is.na(df${y}), ]  # ◆ MÔ HÌNH CHÍNH (SAP §4) — ca đủ hai lần đo
{than}
message("03_analysis.R (trước–sau ghép cặp) — Biến: {x} → {y} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_cross_ty_le_with_vars(v: dict) -> str:
    """THÊM 16/11/2026: cắt ngang MÔ TẢ — ước lượng tỷ lệ + KTC 95% Wilson (SAP §4), không có phơi nhiễm/hồi quy.

    Giả lập trọn vòng đề tài «tỷ lệ kiểm soát huyết áp»: khuôn logistic sinh mô hình `kết cục ~ exposure` với biến
    phơi nhiễm không tồn tại; cổng G6-AUTO-09 không đối chiếu được với SAP. Lệnh để dạng chú thích theo khuôn chung —
    thống kê viên bật khi đã có dữ liệu khoá (G5). Tỷ lệ theo phân nhóm tiền định do chay_sap_g6 chạy theo đặc tả SAP."""
    outcome = v["outcome"]
    return f"""\
# 03_analysis.R — Cắt ngang MÔ TẢ: ước lượng tỷ lệ + KTC 95% Wilson (SAP §4)
# Biến kết cục: {outcome} (1 = có)
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# Tỷ lệ chính + KTC Wilson (độ tin cậy = 1 - ALPHA theo SAP §12):
# fit_ty_le <- DescTools::BinomCI(x = sum(df${outcome} == 1, na.rm = TRUE), n = sum(!is.na(df${outcome})), conf.level = 1 - ALPHA, method = "wilson")  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# print(fit_ty_le)

message("03_analysis.R (Cắt ngang mô tả) — kết cục: {outcome} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_thi_diem_with_vars(v: dict) -> str:
    """15/12/2026 (pilot_feasibility — trọn vòng rct_thi_diem): thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI — SAP §4 khoá DUY
    NHẤT họ «proportion»: tỷ lệ chỉ số khả thi kèm KTC 95% Wilson trên mẫu số của chính chỉ số (người có giá trị),
    chung và theo nhóm phân bổ; không kiểm định hiệu quả, không p (CONSORT Pilot 2016 — Eldridge 2016, PMID 27777223;
    Thabane 2010, PMID 20053272). Dòng mô hình chính (◆) là `BinomCI(` để G6-AUTO-09 đối chiếu họ «proportion». Các chỉ
    số còn lại + kết cục lâm sàng theo nhóm do chay_sap_g6 chạy theo đặc tả SAP §4 (ước lượng chính thức + kiểm chéo)."""
    outcome, arm = v["outcome"], v.get("exposure") or "nhom"
    return f"""\
# 03_analysis.R — Thử nghiệm ngẫu nhiên THÍ ĐIỂM/KHẢ THI: tỷ lệ chỉ số khả thi + KTC 95% Wilson (SAP §4)
# Chỉ số khả thi chính: {outcome} (1 = đạt) | nhóm phân bổ: {arm} — không kiểm định hiệu quả, không p
source(here::here("scripts", "00_setup.R"))
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# Tỷ lệ + KTC Wilson trên mẫu số của chính chỉ số (độ tin cậy = 1 - ALPHA theo SAP §12):
# fit_ty_le <- DescTools::BinomCI(x = sum(df${outcome} == 1, na.rm = TRUE), n = sum(!is.na(df${outcome})), conf.level = 1 - ALPHA, method = "wilson")  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# print(fit_ty_le)
# Theo nhóm phân bổ — mô tả, đặt cạnh tiêu chí chuyển tiếp; KHÔNG so sánh giữa nhóm:
# for (g in sort(unique(df${arm}))) {{
#   d <- df[df${arm} == g, , drop = FALSE]
#   print(DescTools::BinomCI(x = sum(d${outcome} == 1, na.rm = TRUE), n = sum(!is.na(d${outcome})), conf.level = 1 - ALPHA, method = "wilson"))
# }}
# Chỉ số khả thi còn lại + kết cục lâm sàng theo nhóm: chay_sap_g6 chạy theo đặc tả SAP §4 (mẫu số riêng từng chỉ số)

message("03_analysis.R (Thí điểm/khả thi) — chỉ số: {outcome} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_cross_ordinal_with_vars(v: dict) -> str:
    """THÊM 2026-09-01: cross-sectional kết cục THỨ BẬC — proportional odds (cOR).

    Vì sao tồn tại: trước ngày này generator KHÔNG có nhánh thứ bậc nào
    (grep polr|ordinal|clm = 0), trong khi SAP đã khoá của đề tài thật đầu
    tiên đi hết G0-G4 (C1a) khai mô hình CHÍNH là logistic thứ tự trên kết
    cục 5 mức — tức cổng G6 sẽ sinh script logistic NHỊ PHÂN mâu thuẫn trực
    tiếp với SAP §4. Cùng lớp lỗi "2 lớp xử lý design_code tách rời nhau"
    đã vá cho case_control/diagnostic/prediction/sr_ma/qualitative.

    Template phủ ĐỦ các cam kết SAP theo khuôn C1a v1.1 (§4/§5/§6/§9) ở dạng
    TỔNG QUÁT: polr/orm/clm chính · SE robust theo cụm (vcovCL) · <15 cụm →
    chặn ngẫu nhiên (clmm) thành phân tích CHÍNH · Brant → partial proportional
    odds (clm nominal=) · RCS 3 nút cho exposure liên tục · độ nhạy tuyến tính
    HC3 + loại phiếu hỗ trợ ghi + gộp nhị phân CÓ ĐIỀU KIỆN ≥10 biến cố/tham số.
    Mọi lệnh mô hình đều comment (#) theo khuôn chung — uncomment khi có dữ
    liệu thật đã khoá DB (G5).
    """
    exposure = v["exposure"]
    outcome  = v["outcome"]
    covars   = v["covariates"]
    cov_fml  = " + ".join(covars)
    muc      = v.get("outcome_levels") or []
    muc_txt  = (f"{len(muc)} mức: {', '.join(str(m) for m in muc)}"
                if muc else "[CẦN SỐ MỨC — G5 dictionary chưa có Choices cho kết cục]")
    muc_vec  = ", ".join(str(m) for m in muc) if muc else "1, 2, 3, 4, 5"
    # Ngưỡng gộp nhị phân cho độ nhạy (6c): gợi ý mức áp chót trên thang
    # (vd thang 1-5 → ≥4) — CHỈ là gợi ý đọc lại SAP §9, không phải quyết định.
    nguong   = str(muc[-2]) if len(muc) >= 2 else "[CẦN NGƯỠNG THEO SAP §9]"
    cluster  = v.get("cluster_col") or "[CẦN TÊN BIẾN CỤM theo SAP — vd ma_ban_kham]"
    # 22/11/2026: dòng coeftest THI HÀNH cùng mô hình chính — có biến cụm ⇒ sandwich theo cụm; chưa có ⇒ sai số mô hình
    dong_coef_po = (f"# lmtest::coeftest(fit_po, vcov = sandwich::vcovCL(fit_po, cluster = ~ {cluster}))"
                    if v.get("cluster_col") else "# lmtest::coeftest(fit_po)   # chưa khai biến cụm (SAP §4)")
    mode_var = v.get("mode_var") or "[CẦN TÊN BIẾN PHƯƠNG THỨC TRẢ LỜI theo SAP §9 — vd mode_tra_loi]"
    return f"""\
# 03_analysis.R — Cross-sectional KẾT CỤC THỨ BẬC (proportional odds → cOR)
# Biến: exposure={exposure} | kết cục thứ bậc={outcome} ({muc_txt}) | cụm={cluster}
# SAP đã khoá khai mô hình CHÍNH là hồi quy logistic THỨ TỰ (proportional odds)
# trên kết cục GIỮ NGUYÊN thang thứ bậc — KHÔNG gộp nhị phân ở phân tích chính
# (gộp làm mất thông tin và ĐỔI estimand; bản gộp chỉ là độ nhạy có điều kiện).
source(here::here("scripts", "00_setup.R"))

# Packages RIÊNG cho nhánh thứ bậc — 00_setup.R dùng chung CỐ Ý không cài để
# khỏi phình môi trường của 7 thiết kế còn lại (MASS có sẵn theo R base-rec):
pkgs_ordinal <- c("MASS", "ordinal", "rms", "brant")
to_install_ord <- pkgs_ordinal[!pkgs_ordinal %in% installed.packages()[, "Package"]]
if (length(to_install_ord) > 0) install.packages(to_install_ord, repos = "https://cran.rstudio.com/")
suppressPackageStartupMessages(lapply(pkgs_ordinal, require, character.only = TRUE))

# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))
# df${outcome} <- factor(df${outcome}, levels = c({muc_vec}), ordered = TRUE)

# (0) MÔ TẢ — tỷ lệ kết cục mức cao + KTC 95% Wilson (estimand mà G3 tính cỡ
#     mẫu theo độ chính xác PREVALENCE — báo TRƯỚC mô hình liên hệ):
# n_cao <- sum(as.numeric(as.character(df${outcome})) >= {nguong}, na.rm = TRUE)
# Hmisc::binconf(n_cao, sum(!is.na(df${outcome})), method = "wilson")   # tỷ lệ + 95%CI

# (1) MÔ HÌNH CHÍNH — proportional odds, kết cục GIỮ nguyên thang thứ bậc:
# fit_po <- MASS::polr(factor({outcome}, ordered = TRUE) ~ {exposure}{_cong(cov_fml)}, data = df, Hess = TRUE)  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# cbind(cOR = exp(coef(fit_po)), exp(confint(fit_po)))   # cOR + 95%CI (profile)
# Exposure liên tục: báo hiệu ứng theo ĐƠN VỊ LÂM SÀNG CÓ NGHĨA (SAP — vd mỗi
# 15 phút thời gian chờ: chia biến cho 15 TRƯỚC khi đưa vào mô hình).

# (2) SE ROBUST THEO CỤM `{cluster}` (SAP: BẮT BUỘC mọi kịch bản):
{dong_coef_po}
# n_cum <- dplyr::n_distinct(df${cluster})
# NẾU n_cum < 15: mô hình thứ bậc HỆ SỐ CHẶN NGẪU NHIÊN trở thành phân tích
# CHÍNH (SAP §4) — vcovCL ít cụm sẽ dưới-ước lượng SE:
# fit_re <- ordinal::clmm({outcome} ~ {exposure}{_cong(cov_fml)} + (1 | {cluster}), data = df)
# summary(fit_re)   # kèm báo ICC của kết cục theo cụm

# (3) KIỂM GIẢ ĐỊNH PROPORTIONAL ODDS — TRƯỚC khi diễn giải cOR (SAP §5):
# brant::brant(fit_po)   # p < 0.05 ở biến nào → biến đó vi phạm
# Vi phạm → partial proportional odds: thả ràng buộc CHO ĐÚNG biến vi phạm,
# báo hệ số theo TỪNG ranh giới cắt (generalized ordered logit):
# fit_ppo <- ordinal::clm({outcome} ~ {exposure}{_cong(cov_fml)},
#                         nominal = ~ bien_vi_pham, data = df)

# (4) PHI TUYẾN exposure liên tục — restricted cubic spline 3 nút (SAP §5):
# dd <- rms::datadist(df); options(datadist = "dd")
# fit_rcs <- rms::orm({outcome} ~ rcs({exposure}, 3){_cong(cov_fml)}, data = df)
# anova(fit_rcs)   # thành phần phi tuyến có ý nghĩa → giữ spline/báo theo phân vị

# (5) ĐA CỘNG TUYẾN (SAP: VIF/GVIF > 10 → xử lý):
# car::vif(lm(as.numeric({outcome}) ~ {exposure}{_cong(cov_fml)}, data = df))  # proxy tuyến tính

# (6) ĐỘ NHẠY theo SAP §9 — song song, KHÔNG chi phối kết luận:
# (6a) Tuyến tính coi kết cục là liên tục + SE robust HC3 (+ phần dư, Cook's d):
#   fit_lm <- lm(as.numeric({outcome}) ~ {exposure}{_cong(cov_fml)}, data = df)
#   lmtest::coeftest(fit_lm, vcov = sandwich::vcovHC(fit_lm, type = "HC3"))
# (6b) Loại phiếu có hỗ trợ ghi (`{mode_var}` = 2/3), chạy lại trên tập tự điền
#   (`{mode_var}` = 1), so sánh CHIỀU và ĐỘ LỚN cOR với mô hình chính.
# (6c) Gộp nhị phân ({outcome} >= {nguong}) — CHỈ KHI đủ ≥ 10 biến cố/tham số
#   (EPV); KHÔNG ép chạy bằng Firth khi thiếu biến cố (SAP §9):
#   glm_bin <- glm(I(as.numeric(as.character({outcome})) >= {nguong}) ~ {exposure}{_cong(cov_fml)},
#                  data = df, family = binomial())
#   broom::tidy(glm_bin, exponentiate = TRUE, conf.int = TRUE)

# (7) DỮ LIỆU THIẾU theo SAP §6: complete-case là phân tích CHÍNH khi thiếu
#   < 5%; MICE m >= 20 (mice) CHỈ imputation covariates — kết cục làm predictor
#   nhưng KHÔNG impute kết cục — chạy như độ nhạy.

message("03_analysis.R (cross-sectional, kết cục thứ bậc PO) — Biến: {exposure}/{outcome} | cụm: {cluster} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_diagnostic_with_vars(v: dict) -> str:
    """THÊM 2026-07-19 (audit vòng 3, D2 — NGHIÊM TRỌNG): độ chính xác chẩn
    đoán (STARD 2015) — index test vs reference standard. KHÔNG có trục
    thời gian-đến-biến-cố; dùng ROC/AUC + độ nhạy-đặc hiệu tại ngưỡng tối ưu
    (Youden index) + calibration, KHÔNG Cox/log-rank. `exposure`/`outcome`
    (tên field cố định từ detect_variables_from_redcap) dùng làm proxy cho
    index test / reference standard — KHÔNG có field riêng trong REDCap
    dictionary heuristic hiện tại."""
    index_test = v["exposure"]
    ref_standard = v["outcome"]
    return f"""\
# 03_analysis.R — Độ chính xác chẩn đoán (STARD 2015): ROC/AUC + Se/Sp
# Biến: index test={index_test} | tiêu chuẩn vàng (reference standard)={ref_standard}
# Chẩn đoán KHÔNG có trục thời gian-đến-biến-cố hợp lệ — KHÔNG dùng Cox/log-rank.
# Đúng chuẩn: đường cong ROC, AUC, và Se/Sp tại ngưỡng tối ưu (Youden index).
source(here::here("scripts", "00_setup.R"))
# library(pROC)
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# roc_obj <- pROC::roc(response = df${ref_standard}, predictor = df${index_test}, ci = TRUE)  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# roc_obj$auc; ci(roc_obj)  # AUC + 95% CI

# Ngưỡng tối ưu theo Youden index (Se+Sp-1 lớn nhất) — [CẦN BÁC SĨ XÁC NHẬN
# ngưỡng lâm sàng có ý nghĩa thay vì thuần thống kê nếu khác nhau]:
# best_cut <- pROC::coords(roc_obj, "best", best.method = "youden")
# pROC::coords(roc_obj, best_cut$threshold, ret = c("sensitivity","specificity","ppv","npv"))
# SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện HIGH): dòng
# coords() ở trên KHÔNG tính khoảng tin cậy nào (mặc định pROC::coords() không
# có CI) — trong khi Bảng 2 (TABLE_SHELLS["diagnostic"]) khai cột "95%CI" cho
# Se/Sp/PPV/NPV, tạo mâu thuẫn: bảng hứa một con số script không bao giờ tính.
# pROC::coords() và pROC::ci.coords() là 2 HÀM KHÁC NHAU — phải gọi ci.coords()
# RIÊNG (bootstrap, boot.n mặc định 2000) mới có CI cho Se/Sp/PPV/NPV tại một
# ngưỡng cụ thể. Quan trọng nhất với cỡ mẫu nhỏ/Se-Sp gần 0%-100% (hay gặp ở
# nghiên cứu chẩn đoán) — chính là tình huống xấp xỉ Wald mặc định sai lệch
# nặng nhất, nên dùng bootstrap (ci.coords) thay vì Wald thủ công.
# ci_coords <- pROC::ci.coords(roc_obj, x = best_cut$threshold, input = "threshold",
#                               ret = c("sensitivity","specificity","ppv","npv"),
#                               boot.n = 2000)
# ci_coords  # in ra 95%CI bootstrap cho từng chỉ số tại ngưỡng đã chọn

# BẢNG CHÉO 2×2 (STARD 2015 mục 23 — BẮT BUỘC, KHÔNG PHẢI TÙY CHỌN):
# "Cross tabulation of the index test results (or their distribution) by the
# results of the reference standard" — Se/Sp/AUC ở trên KHÔNG thay được bảng
# thô này; người đọc cần tự tính lại được mọi chỉ số từ đúng 4 ô TP/FP/FN/TN.
# SỬA 2026-07-29 (soi cổng G6): trước đây nhánh diagnostic chỉ có ROC/coords,
# thiếu hẳn bảng này — mâu thuẫn với BẢNG 2 (STARD mục 23) mà chính G1 đã hứa
# sẵn trong dummy tables (xem g1_design_blocks.py::_TABLES_DIAGNOSTIC).
# index_binary <- ifelse(df${index_test} >= best_cut$threshold, 1, 0)  # đảo dấu
#   ">=" thành "<=" nếu ngưỡng thấp hơn nghĩa là dương tính với thang đo này
# table_2x2 <- table(Index_test = index_binary, Reference_standard = df${ref_standard})
# table_2x2  # hàng = kết quả index test, cột = kết quả tiêu chuẩn tham chiếu
# TP <- table_2x2["1","1"]; FP <- table_2x2["1","0"]
# FN <- table_2x2["0","1"]; TN <- table_2x2["0","0"]
# Dán TP/FP/FN/TN vào BẢNG 2 (STARD mục 23) — Se=TP/(TP+FN), Sp=TN/(TN+FP)
# phải khớp với kết quả pROC::coords() ở trên; lệch nhau nghĩa là hướng ngưỡng
# (>= hay <=) đã chọn sai.

# Calibration (nếu index test là điểm số/xác suất liên tục, không phải nhị phân):
# rms::val.prob(df${index_test}, df${ref_standard})

message("03_analysis.R (Diagnostic) — index test={index_test} vs reference={ref_standard} | dữ liệu ĐÃ KHOÁ (G5)")
"""


def _r03_prediction_with_vars(v: dict) -> str:
    """THÊM 2026-07-19 (audit vòng 3, D2 — NGHIÊM TRỌNG): mô hình tiên lượng
    (TRIPOD+AI 2024) — phát triển + đánh giá nội bộ. KHÔNG dùng Cox/HR đơn
    biến như cohort thường — cần đa biến + shrinkage (chống overfitting) +
    bootstrap internal validation + calibration + discrimination (C-statistic)
    + DCA, theo Riley RD et al. BMJ 2020;368:m441 (đã dùng ở G3).

    SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 6, phát hiện HIGH):
    doctrine mo-hinh-tien-luong.md (M7) yêu cầu kiểm định NGOẠI (quần thể độc
    lập) là "Bắt buộc" ngang hàng với kiểm định nội (bootstrap), nhưng bản
    trước của hàm này KHÔNG có mục nào — kể cả comment hướng dẫn — cho kiểm
    định ngoại (grep "ngoại"/"external" trên toàn file cho 0 kết quả). Thêm
    mục 6) làm rõ: pipeline G0-G10 này chỉ vận hành trên MỘT bộ dữ liệu của
    MỘT đề tài (không có quần thể độc lập thứ hai tự động), nên kiểm định
    ngoại LUÔN cần bác sĩ/thống kê viên tự cung cấp dataset độc lập — code
    sườn chỉ hướng dẫn CÁCH làm khi có dataset đó, không tự bịa ra được."""
    outcome  = v["outcome"]
    time_col = v["time_col"]
    # 22/11/2026: dòng mô hình THI HÀNH — biến dự báo = mọi yếu tố của ma trận (dò vai trò đặt yếu tố đầu tiên vào
    # «exposure», phần còn lại vào hiệp biến); trước đây khuôn bỏ mất yếu tố đầu tiên khỏi mô hình
    covars   = list(dict.fromkeys(x for x in [v.get("exposure"), *v["covariates"]] if x))
    cov_fml  = " + ".join(covars) if covars else "age + sex + bmi + [CẦN — các biến tiên đoán ứng viên khác]"
    return f"""\
# 03_analysis.R — Mô hình tiên lượng (TRIPOD+AI 2024): phát triển + đánh giá nội bộ
# Biến: kết cục dự đoán={outcome} | thời gian (nếu time-to-event)={time_col}
# Biến tiên đoán ứng viên (candidate predictors): {cov_fml}
# KHÔNG dùng Cox/HR đơn biến như cohort thường — cần mô hình ĐA BIẾN có kiểm
# soát overfitting (shrinkage), sau đó đánh giá hiệu chuẩn + phân biệt + DCA.
source(here::here("scripts", "00_setup.R"))
# library(rms); library(glmnet); library(pROC)
# df <- readRDS(file.path(DATA_PROC, "df_clean.rds"))

# 1) PHÁT TRIỂN mô hình đa biến (logistic nếu kết cục nhị phân; Cox nếu
#    time-to-event {time_col} có ý nghĩa — [CẦN BÁC SĨ XÁC NHẬN loại kết cục]):
# model_full <- glm({outcome} ~ {cov_fml}, data = df, family = binomial())  # ◆ MÔ HÌNH CHÍNH (SAP §4)
# # HOẶC: model_full <- coxph(Surv({time_col}, {outcome}) ~ {cov_fml}, data = df)
#
# Kiểm đa cộng tuyến TRƯỚC khi shrinkage (SAP §5: "VIF < 5 cho mọi biến"; thêm
# 2026-07-29 — LASSO ở bước 2 giảm nhẹ ảnh hưởng đa cộng tuyến lên hệ số
# nhưng KHÔNG thay được việc kiểm tra nó ở mô hình đầy đủ trước khi co hệ số):
# car::vif(model_full)

# 2) SHRINKAGE (LASSO/ridge) — chống quá khớp khi nhiều biến tiên đoán so
#    với cỡ mẫu (PROBAST+AI domain 4):
# x <- model.matrix(~ {cov_fml}, data = df)[, -1]; y <- df${outcome}
# cv_lasso <- glmnet::cv.glmnet(x, y, family = "binomial", alpha = 1)

# 3) INTERNAL VALIDATION (bootstrap, KHÔNG split-sample đơn giản):
# val_boot <- rms::validate(rms::lrm({outcome} ~ {cov_fml}, data = df, x=TRUE, y=TRUE),
#                            method = "boot", B = 200)

# 4) CALIBRATION (slope + intercept-in-the-large) + DISCRIMINATION (C-statistic):
# rms::val.prob(predict(model_full, type="response"), df${outcome})

# 5) DECISION CURVE ANALYSIS (lợi ích lâm sàng ròng theo ngưỡng xác suất):
# ng <- c(...)  # đúng dải «Dải ngưỡng quyết định (DCA)» của SAP §4 — không chọn dải theo phân bố nguy cơ
# dcurves::dca({outcome} ~ pred, data = df, thresholds = ng) |> plot()

# 6) KIỂM ĐỊNH NGOẠI (external validation): sổ tay mô hình tiên lượng của hệ
#    (mục M7) đòi bước này. TRIPOD+AI chỉ quy định cách BÁO CÁO, không quy định
#    cách phát triển hay đánh giá mô hình (PMID 38626948).
#    KHÔNG được thay thế bằng bootstrap internal validation ở mục 3. Cần một
#    quần thể ĐỘC LẬP (khác thời gian/địa điểm thu thập) — [CẦN BÁC SĨ/THỐNG
#    KÊ VIÊN CUNG CẤP df_external; pipeline này KHÔNG tự có quần thể thứ hai]:
# df_external <- readRDS(file.path(DATA_PROC, "df_external_validation.rds"))  # [CẦN DỮ LIỆU THẬT]
# pred_external <- predict(model_full, newdata = df_external, type = "response")
# rms::val.prob(pred_external, df_external${outcome})  # calibration + discrimination TRÊN quần thể ngoại
# [CẦN — nếu KHÔNG có quần thể độc lập, mô hình CHỈ được coi là "đã phát triển +
# kiểm định nội" — KHÔNG được tuyên bố "đã kiểm định ngoại"/"sẵn sàng lâm sàng"
# cho tới khi có bước này, theo mo-hinh-tien-luong.md M7]

message("03_analysis.R (Prediction/TRIPOD+AI) — kết cục={outcome} | predictors={cov_fml} | dữ liệu ĐÃ KHOÁ (G5); C-statistic/R² kỳ vọng theo Riley 2020, PMID 32188600; kiểm định NGOẠI cần quần thể độc lập riêng (mục 6)")
"""


def cot_gop(v: Optional[dict]) -> dict:
    """Cột của bảng trích xuất cấp nghiên cứu (22/11/2026) — từ tên biến của từ điển G5 theo quy ước đặt tên của bộ biến
    tổng quan: nhãn nghiên cứu (study_id / chứa «nghien_cuu»), số biến cố + cỡ mẫu từng nhánh (chứa «can_thiep» /
    «chung»). Thiếu cột nào ⇒ không có khoá đó (script dừng có thông báo thay vì đoán)."""
    ten = [str(x) for x in ((v or {}).get("all_vars") or [])]

    def tim(*dk) -> Optional[str]:
        return next((t for t in ten if all(re_.search(t.lower()) for re_ in dk)), None)

    ra = {"study": tim(re.compile(r"^study_id$|nghien_cuu|^study")),
          "event.e": tim(re.compile(r"bien_co|su_kien|event"), re.compile(r"can_thiep|interv")),
          "n.e": tim(re.compile(r"^n_"), re.compile(r"can_thiep|interv")),
          "event.c": tim(re.compile(r"bien_co|su_kien|event"), re.compile(r"chung|control")),
          "n.c": tim(re.compile(r"^n_"), re.compile(r"chung|control"))}
    return {k: c for k, c in ra.items() if c}


def _r03_srma_template(v: Optional[dict] = None) -> str:
    """THÊM 2026-07-19 (audit vòng 3, D2 — NGHIÊM TRỌNG): tổng hợp bằng
    chứng (PRISMA 2020) — random/fixed-effects meta-analysis. KHÁC HẲN 6
    thiết kế còn lại: input KHÔNG phải df tham gia-cấp-cá-nhân từ REDCap
    (detect_variables_from_redcap không áp dụng — SR/MA phân tích bảng
    STUDY-LEVEL: mỗi dòng 1 nghiên cứu đã trích xuất, không phải 1 bệnh
    nhân). 22/11/2026: nhận `v` để nối cột của bảng trích xuất đã khoá (cot_gop) vào dòng mô hình chính THI HÀNH."""
    c = cot_gop(v)
    if len(c) == 5:
        dong_chinh = (f'# m_chinh <- meta::metabin({c["event.e"]}, {c["n.e"]}, {c["event.c"]}, {c["n.c"]}, '
                      f'studlab = {c["study"]}, data = extracted, sm = "RR", method.tau = "DL", random = TRUE, '
                      'common = TRUE)  # ◆ MÔ HÌNH CHÍNH (SAP §4) — ngẫu nhiên DL; cố định báo kèm (độ nhạy SAP §9)\n'
                      '# summary(m_chinh)')
    else:
        dong_chinh = ('# stop("Bảng trích xuất chưa đủ cột nhận diện được (nhãn nghiên cứu, biến cố + cỡ mẫu hai nhánh) '
                      '— đặt tên theo bộ biến tổng quan")  # ◆ MÔ HÌNH CHÍNH (SAP §4)')
    return """\
# 03_analysis.R — Tổng hợp bằng chứng (PRISMA 2020): random/fixed-effects meta-analysis
# KHÁC 6 thiết kế còn lại: input là bảng STUDY-LEVEL (mỗi dòng 1 nghiên cứu đã
# trích xuất — tác giả/năm/effect/SE hoặc 2x2 table), KHÔNG phải df tham gia
# cấp-cá-nhân. KHÔNG dùng Cox/log-rank/logistic đơn-nghiên-cứu.
source(here::here("scripts", "00_setup.R"))
# library(meta)  # hoặc metafor
# extracted <- readRDS(file.path(DATA_PROC, "df_clean.rds"))  # bảng trích xuất ĐÃ KHOÁ (01_cleaning.R)
# stopifnot(identical(attr(extracted, "sha256_khoa"), LOCKED_SHA))
# # Cột kỳ vọng: study, year, kèm MỘT trong hai bộ:
# #   (a) hiệu ứng liên tục: TE, seTE (log-scale nếu OR/RR/HR)
# #   (b) 2x2 table (nhị phân): event.e, n.e, event.c, n.c

# SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện MEDIUM): bản
# trước ép cứng random=TRUE, common=FALSE cho MỌI trường hợp, không kèm giải
# thích/lựa chọn — nhìn giống một quyết định ngầm hơn là chủ đích. Cả 2 hàm
# dưới đây VẪN tính I²/τ²/Q trong summary() bất kể random/common (gói meta tự
# tính không phụ thuộc lựa chọn mô hình), nên KHÔNG phải thiếu tính toán dị
# biệt — chỉ là dị biệt chưa được dùng để RA quyết định mô hình. Random-effects
# mặc định (bất kể I²) là lập trường CHÍNH THỐNG hiện nay của Cochrane Handbook
# (khuyến nghị coi dị biệt lâm sàng/phương pháp là gần như luôn tồn tại, không
# cần I² thấp mới chọn fixed) — giữ nguyên làm mặc định của template, nhưng nay
# NÊU RÕ đây là lựa chọn có chủ đích + cách đối chiếu bằng fixed-effect làm phân
# tích độ nhạy, để thống kê viên tự quyết định thay vì thấy một tham số ẩn:

# Kết cục NHỊ PHÂN (OR/RR) — [CẦN XÁC NHẬN loại effect size từ PICO]:
{dong_chinh}
# m_bin <- meta::metabin(event.e, n.e, event.c, n.c, studlab = study,
#                         data = extracted, sm = "OR",        # hoặc "RR"
#                         method = "MH", random = TRUE, common = FALSE)
# summary(m_bin); meta::forest(m_bin)
# # Đối chiếu độ nhạy với fixed-effect (Mantel-Haenszel, không giả định dị biệt
# # ngẫu nhiên) — nếu 2 ước lượng lệch nhiều, cần bàn luận rõ trong bài:
# m_bin_fixed <- meta::metabin(event.e, n.e, event.c, n.c, studlab = study,
#                               data = extracted, sm = "OR", method = "MH",
#                               random = FALSE, common = TRUE)
# summary(m_bin_fixed)

# Kết cục LIÊN TỤC hoặc effect size đã tính sẵn (HR/MD) — TE/seTE trên log-scale nếu HR:
# m_gen <- meta::metagen(TE, seTE, studlab = study, data = extracted,
#                         sm = "HR", random = TRUE, common = FALSE)   # sm theo PICO thật
# summary(m_gen); meta::forest(m_gen)
# # Đối chiếu độ nhạy với fixed-effect, cùng lý do như trên:
# m_gen_fixed <- meta::metagen(TE, seTE, studlab = study, data = extracted,
#                               sm = "HR", random = FALSE, common = TRUE)
# summary(m_gen_fixed)

# Dị biệt (heterogeneity) — I²/τ²/Q đã có sẵn trong summary() ở trên (tính bất
# kể random/common). [CẦN THỐNG KÊ VIÊN XÁC NHẬN] lựa chọn mô hình cuối (mặc
# định random-effects ở đây) phù hợp với mức dị biệt và bối cảnh lâm sàng của
# đề tài — không chỉ dùng số mặc định của template mà không xem I²/Q thật.

# Publication bias (chỉ khi ≥ 10 nghiên cứu — Egger test không đáng tin cậy dưới ngưỡng này):
# meta::funnel(m_bin); meta::metabias(m_bin, method.bias = "Egger")

message("03_analysis.R (SR/MA) — input STUDY-LEVEL (không phải participant-level) | bảng trích xuất ĐÃ KHOÁ")
""".replace("{dong_chinh}", dong_chinh)


def _r03_qualitative_template() -> str:
    """THÊM 2026-07-20 (vòng lặp kiểm tra-hoàn thiện): nghiên cứu định
    tính/hỗn hợp (COREQ/SRQR — xem run_g1_auto.py). KHÁC 7 thiết kế còn lại:
    KHÔNG có mô hình thống kê suy diễn (không hồi quy/Cox/log-rank/OR/RR),
    phân tích chính là MÃ HÓA CHỦ ĐỀ (thematic analysis) thường làm bằng
    phần mềm QDA chuyên dụng (NVivo/ATLAS.ti/MAXQDA) hoặc mã tay có bảng mã
    (codebook). R ở đây CHỈ hỗ trợ đếm tần suất/đồng-xuất-hiện mã sau khi đã
    mã hóa thủ công — KHÔNG thay thế bước diễn giải định tính. Không nhận
    `v` (không dò biến REDCap dạng tham gia-cấp-cá-nhân định lượng)."""
    return """\
# 03_analysis.R — Nghiên cứu định tính/hỗn hợp (COREQ/SRQR): KHÔNG có mô hình
# thống kê suy diễn. Phân tích chính là MÃ HÓA CHỦ ĐỀ (thematic analysis),
# thường thực hiện bằng phần mềm QDA (NVivo/ATLAS.ti/MAXQDA) hoặc mã tay theo
# codebook — KHÔNG dùng hồi quy/Cox/log-rank/OR/RR/AUC cho dữ liệu này.
source(here::here("scripts", "00_setup.R"))
# Script này CHỈ hỗ trợ bước phụ (đếm tần suất/đồng-xuất-hiện mã) SAU KHI đã
# mã hóa thủ công xong — không thay thế việc đọc/diễn giải của nhà nghiên cứu.

# codes <- read.csv(file.path(DATA_PROC, "coded_transcripts.csv"))
# # Cột kỳ vọng: record_id, transcript_segment, code_1, code_2, ...
# # (mỗi dòng 1 đoạn trích đã gán mã, sinh ra từ phần mềm QDA hoặc bảng mã tay)

# Tần suất mã theo người tham gia (kiểm tra bão hòa dữ liệu — data saturation):
# table(codes$code_1)
# aggregate(record_id ~ code_1, data = codes, FUN = function(x) length(unique(x)))

# Đồng-xuất-hiện mã (co-occurrence) — gợi ý chủ đề gộp (theme clustering):
# table(codes$code_1, codes$code_2)

# ⚠ KHÔNG chạy bất kỳ mô hình hồi quy/suy diễn nào ở đây. Chất lượng nghiên
# cứu định tính đánh giá qua TRUSTWORTHINESS (Lincoln & Guba): credibility
# (member checking/triangulation), transferability (mô tả bối cảnh dày —
# thick description), dependability (audit trail mã hóa), confirmability
# (phản tư — reflexivity, ghi ở nhật ký nghiên cứu). Xem run_g1_auto.py
# BIAS_CONTROLS["qualitative"] cho khung đầy đủ.

message("03_analysis.R (định tính/hỗn hợp) — KHÔNG có mô hình suy diễn; phân tích chính là mã hóa chủ đề bằng phần mềm QDA hoặc tay | [CẦN BẢNG MÃ HÓA THẬT sau khi hoàn tất phỏng vấn/nhóm tiêu điểm]")
"""


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    main()
