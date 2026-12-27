#!/usr/bin/env python3
"""clinical_checkpoint.py — Máy kiểm THẬT cho sổ trạng thái checkpoint
(`.claude/agents/_SO-TRANG-THAI-CHECKPOINT.md` / `EBM_MASTER/MEMORY.md`).

Vá khoảng trống A2/S2 (audit 2026-07-04): sổ trạng thái tự khai "GIỚI HẠN BẢN CHẤT —
đây là bản ghi VĂN BẢN để mô hình đọc lại, KHÔNG phải checkpoint tiến trình runtime" —
đúng, nhưng trước đây KHÔNG có bất kỳ máy nào kiểm bản ghi có hợp lệ hay không: một
khối checkpoint có thể ghi "cong_vua_qua: A" (đã qua Cổng A — áp dụng cho bệnh nhân)
trong khi "danh_muc_🔴_con_lai" vẫn còn liệt kê mục bắt buộc thiếu — đúng kịch bản
"CẤM kết luận đủ khi còn 🔴" mà completeness-critic (C1–C9) của `dieu-phoi-lam-sang.md`
yêu cầu nhưng chỉ tự chấm bằng lời văn, không ai kiểm lại bằng máy.

Module này KHÔNG thay LLM suy luận lâm sàng (việc đó vẫn là agent con) — chỉ kiểm
TÍNH TOÀN VẸN của BẢN GHI TRẠNG THÁI: đúng schema `_SO-TRANG-THAI-CHECKPOINT.md`,
không vượt cổng khi còn lỗi đỏ, đúng trình tự cổng (A trước B trong cùng 1 ca),
không PII.

Dùng:
    python tools/clinical_checkpoint.py <file_so_trang_thai.md>
    python tools/clinical_checkpoint.py <file>.md --json
    python tools/clinical_checkpoint.py --noi-cong-da-ky --study <mã>

22/12/2026: `--noi-cong-da-ky` nối vào sổ trạng thái của ĐỀ TÀI NGHIÊN CỨU một khối cho mỗi cổng có chữ ký APPROVED
trong `approval_ledger.json` mà sổ chưa có khối. Chỉ chép mốc đã có trong sổ phê duyệt (cổng, vai, ngày ký); chỉ nối
thêm, không sửa khối cũ, không ghi tên người, không đụng sổ phê duyệt.
"""

from __future__ import annotations

import argparse
import json
import os
import re

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


class CheckpointFormatError(ValueError):
    """Khối checkpoint không đúng schema — công cụ TỪ CHỐI đọc thay vì đoán mò."""


DISCLAIMER = "Cần bác sĩ kiểm chứng."

_HEADER_RE = re.compile(
    r"^##\s*CHECKPOINT\s*\[(?P<ngay_header>[^\]]*)\]\s*—\s*"
    r"(?:đề tài/ca:|de tai/ca:)?\s*(?P<case>.*)$",
    re.MULTILINE,
)
# Tên trường CỐ ĐỊNH theo schema (không phải regex mở — tránh đoán bừa field lạ).
# "danh_muc_..._con_lai" chấp nhận emoji 🔴 xen giữa (nguồn .md nhúng emoji trong tên trường).
_FIELD_PATTERNS = {
    "cong_vua_qua": re.compile(r"-\s*cong_vua_qua:\s*(.+)"),
    "ngay": re.compile(r"-\s*ngay:\s*(.+)"),
    "loai_nhiem_vu": re.compile(r"-\s*loai_nhiem_vu:\s*(.+)"),
    "san_pham_vua_xong": re.compile(r"-\s*san_pham_vua_xong:\s*(.+)"),
    "danh_muc_do_con_lai": re.compile(r"-\s*danh_muc_.{0,4}_con_lai:\s*(.+)"),
    "buoc_ke": re.compile(r"-\s*buoc_ke:\s*(.+)"),
    "agent_ghi": re.compile(r"-\s*agent_ghi:\s*(.+)"),
}
REQUIRED_FIELDS = tuple(_FIELD_PATTERNS.keys())

# 2026-07-12 (rà kiến trúc đội agent — vá "guardrail chỉ là quy ước prompt, không có cổng
# kỹ thuật"): trường TÙY CHỌN riêng (KHÔNG vào _FIELD_PATTERNS/REQUIRED_FIELDS — không phá
# vỡ các khối G0-G9 cũ chưa có trường này) — chỉ BẮT BUỘC kiểm khi khối là Cổng A/B (is_gate_
# entry), đúng đúng lúc `tham-dinh-dau-ra.md` tự nhận PHẢI chạy trước khi trả bác sĩ. Trước
# bản vá này, việc guardrail có thật sự chạy hay không hoàn toàn phụ thuộc quy ước cấp prompt
# ("CẤM phát hành khi chưa ĐẠT") — không có gate kỹ thuật nào ép buộc, tự thừa nhận trong
# _KIEM-DUYET-DOC-LAP.md.
_GUARDRAIL_FIELD_RE = re.compile(r"-\s*guardrail_dau_ra:\s*(.+)")

# BH98 (02/09/2026): `guardrail_passed` ở trên chỉ đọc chuỗi "ĐẠT" — LỜI TỰ KHAI của
# mô hình về chính nó, không phân biệt được với một guardrail bị BỎ QUA rồi ghi "ĐẠT"
# im lặng. Bằng chứng THẬT đã có sẵn: `observability/APPRAISALS.jsonl` do bộ chấm
# XÁC ĐỊNH `tools/eval/run_eval.py` ghi (không phải LLM tự thuật). Cú pháp trích dẫn:
# `ĐẠT [bien-nhan: <id>]`. KHÔNG bắt buộc trích (luồng lâm sàng thật hôm nay chưa có
# đường ghi sổ đó — bắt buộc ngay là fail-closed lên điều kiện bất khả thi); chỉ khi
# CÓ trích thì mới đối chiếu, và biên nhận trích mà KHÔNG có trong sổ mới bị chặn.
_RECEIPT_RE = re.compile(r"\[\s*(?:bien-nhan|biên-nhận)\s*:\s*([^\]]+?)\s*\]", re.I)


def _duong_dan_so_bien_nhan() -> Path:
    """Đường dẫn `observability/APPRAISALS.jsonl`. Ưu tiên biến môi trường
    `EBM_APPRAISALS_PATH` — hai repo lồng nhau qua symlink nên đường dẫn suy từ vị
    trí file này có thể sai tuỳ cách gọi; biến môi trường cho phép trỏ tay khi bố
    cục lạ (và là đường DUY NHẤT để test tiêm được sổ giả)."""
    override = os.environ.get("EBM_APPRAISALS_PATH")
    if override:
        return Path(override)
    return Path(__file__).resolve().parent.parent / "observability" / "APPRAISALS.jsonl"


def _so_bien_nhan() -> set[str] | None:
    """Tập id biên nhận CÓ THẬT trong sổ. Trả **None** — KHÔNG phải tập rỗng — khi
    sổ không đọc được (vắng mặt/lỗi I/O): None nghĩa là CHƯA BIẾT, tập rỗng nghĩa
    là ĐÃ ĐỌC và sổ không có id nào. Gộp hai nghĩa này biến CHƯA BIẾT thành CÓ VẤN
    ĐỀ (BH08) — mọi biên nhận hợp lệ sẽ bị coi là bịa trên máy có bố cục thư mục
    khác, đúng lỗi mà bản vá này phải tránh."""
    p = _duong_dan_so_bien_nhan()
    if not p.is_file():
        return None
    ids: set[str] = set()
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for dong in text.splitlines():
        dong = dong.strip()
        if not dong:
            continue
        try:
            obj = json.loads(dong)
        except json.JSONDecodeError:
            continue
        i = obj.get("id") if isinstance(obj, dict) else None
        if isinstance(i, str) and i:
            ids.add(i)
    return ids


def muc_bao_dam_guardrail(e: CheckpointEntry) -> str:
    """Mức bảo đảm của `guardrail_dau_ra` — để `format_report` in RA thay vì để
    chữ "ĐẠT" ngầm hiểu là đã có bằng chứng máy ghi. Ba mức, không suy diễn thêm:
      CHI_LA_TU_KHAI_CUA_MO_HINH — không dẫn biên nhận (hợp lệ, nhưng chỉ tự khai)
      CO_BIEN_NHAN_MAY_GHI       — dẫn id, id đó CÓ THẬT trong sổ
      BIEN_NHAN_KHONG_XAC_MINH_DUOC — dẫn id, id KHÔNG có trong sổ (đã bị chặn ở
                                       validate_entries dưới dạng GUARDRAIL_RECEIPT_
                                       UNRESOLVABLE, nhãn ở đây chỉ để hiển thị)
      CHUA_KIEM_DUOC_SO          — không đọc được sổ, KHÔNG kết luận gì (BH08)
    """
    if not e.is_gate_entry:
        return "KHONG_AP_DUNG"
    bien_nhan = e.bien_nhan_da_dan
    if bien_nhan is None:
        return "CHI_LA_TU_KHAI_CUA_MO_HINH"
    so = _so_bien_nhan()
    if so is None:
        return "CHUA_KIEM_DUOC_SO"
    return "CO_BIEN_NHAN_MAY_GHI" if bien_nhan in so else "BIEN_NHAN_KHONG_XAC_MINH_DUOC"

_EMPTY_TOKENS = {"", "(không)", "(khong)", "không", "khong", "none", "n/a", "-"}
_VALID_TASK_TYPES = {"lâm sàng", "lam sang", "nghiên cứu", "nghien cuu"}
_VALID_GATE_RE = re.compile(r"^(?:G\d{1,2}|A|B)$", re.I)
_VALID_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# PII (đồng bộ tinh thần với tools/eval/run_eval.py PII list — sổ trạng thái là văn
# bản tự do do LLM ghi tay nên có nguy cơ lẫn PII y hệt gói đầu ra lâm sàng).
_PII_PATTERNS = [
    ("SĐT_VN", re.compile(r"(?<!\d)(?:\+?84|0)(?:\d[\s.\-]?){8,10}\d(?!\d)")),
    ("CCCD", re.compile(r"(?<!\d)\d{9}(?:\d{3})?(?!\d)")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
]


@dataclass
class CheckpointEntry:
    index: int
    case_label: str
    cong_vua_qua: str
    ngay: str
    loai_nhiem_vu: str
    san_pham_vua_xong: str
    danh_muc_do_con_lai: str
    buoc_ke: str
    agent_ghi: str
    raw_block: str
    missing_fields: list = field(default_factory=list)
    guardrail_dau_ra: str = ""

    @property
    def has_outstanding_red_items(self) -> bool:
        return self.danh_muc_do_con_lai.strip().lower() not in _EMPTY_TOKENS

    @property
    def is_gate_entry(self) -> bool:
        return self.cong_vua_qua.strip().upper() in ("A", "B")

    @property
    def guardrail_passed(self) -> bool:
        return self.guardrail_dau_ra.strip().upper().startswith("ĐẠT")

    @property
    def bien_nhan_da_dan(self) -> str | None:
        """Id biên nhận (`APPRAISALS.jsonl`) mà `guardrail_dau_ra` TRÍCH DẪN, dạng
        `ĐẠT [bien-nhan: <id>]`. None nếu không dẫn gì — trường hợp đó vẫn HỢP LỆ
        (BH98: chưa bắt buộc), chỉ là mức bảo đảm thấp hơn (tự khai, không vật
        đối chứng)."""
        m = _RECEIPT_RE.search(self.guardrail_dau_ra)
        return m.group(1).strip() if m else None


@dataclass
class Violation:
    code: str
    entry_index: int
    case_label: str
    message: str


def parse_checkpoint_log(text: str) -> list[CheckpointEntry]:
    """Tách văn bản sổ trạng thái thành các khối CheckpointEntry có cấu trúc.

    KHÔNG raise nếu chưa có checkpoint nào (file mới/trống) — trả về list rỗng;
    CHỈ raise CheckpointFormatError nếu CÓ header "## CHECKPOINT" nhưng nội dung
    sau đó rỗng bất thường (dấu hiệu ghi hỏng, không phải "chưa có checkpoint").
    """
    headers = list(_HEADER_RE.finditer(text))
    entries: list[CheckpointEntry] = []
    for i, h in enumerate(headers):
        start = h.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        block = text[start:end]
        if not block.strip():
            raise CheckpointFormatError(
                f"Khối checkpoint #{i + 1} (case: {h.group('case')!r}) có header nhưng "
                "KHÔNG có trường nào theo sau — ghi hỏng, không phải 'chưa có checkpoint'."
            )
        fields_found: dict[str, str] = {}
        missing: list[str] = []
        for name, pat in _FIELD_PATTERNS.items():
            m = pat.search(block)
            if m:
                fields_found[name] = m.group(1).strip()
            else:
                fields_found[name] = ""
                missing.append(name)
        gm = _GUARDRAIL_FIELD_RE.search(block)
        entries.append(CheckpointEntry(
            index=i,
            case_label=h.group("case").strip(),
            raw_block=h.group(0) + "\n" + block,
            missing_fields=missing,
            guardrail_dau_ra=gm.group(1).strip() if gm else "",
            **fields_found,
        ))
    return entries


def _scan_pii(text: str) -> list[str]:
    from pii_van_ban import che_ma_may  # noqa: PLC0415

    text = che_ma_may(text)  # DOI và mã băm không phải định danh
    hits = []
    for label, pat in _PII_PATTERNS:
        if pat.search(text):
            hits.append(label)
    return hits


def validate_entries(entries: list[CheckpointEntry]) -> list[Violation]:
    """Kiểm TỪNG khối (schema/cổng/PII) rồi kiểm TRÌNH TỰ giữa các khối cùng 1 ca."""
    violations: list[Violation] = []

    for e in entries:
        if e.missing_fields:
            violations.append(Violation(
                "MISSING_FIELD", e.index, e.case_label,
                f"Thiếu trường bắt buộc: {e.missing_fields}"))
            continue  # khối hỏng schema -> không kiểm tiếp các quy tắc phụ thuộc field

        if not _VALID_GATE_RE.match(e.cong_vua_qua.strip()):
            violations.append(Violation(
                "INVALID_GATE_TOKEN", e.index, e.case_label,
                f"cong_vua_qua={e.cong_vua_qua!r} không khớp G0-G99/A/B"))

        if not _VALID_DATE_RE.match(e.ngay.strip()):
            violations.append(Violation(
                "INVALID_DATE", e.index, e.case_label,
                f"ngay={e.ngay!r} không đúng định dạng YYYY-MM-DD"))

        if e.loai_nhiem_vu.strip().lower() not in _VALID_TASK_TYPES:
            violations.append(Violation(
                "INVALID_TASK_TYPE", e.index, e.case_label,
                f"loai_nhiem_vu={e.loai_nhiem_vu!r} phải là 'lâm sàng' hoặc 'nghiên cứu'"))

        # Bất biến CỐT LÕI: không được ghi ĐÃ QUA Cổng A/B khi còn 🔴 bắt buộc —
        # đây là bản dịch MÁY KIỂM của quy tắc "CẤM kết luận đủ khi còn 🔴" trong
        # completeness-critic C1-C9 (dieu-phoi-lam-sang.md), trước đây chỉ LLM tự chấm.
        if e.is_gate_entry and e.has_outstanding_red_items:
            violations.append(Violation(
                "GATE_WITH_OUTSTANDING_RED_ITEMS", e.index, e.case_label,
                f"Cổng {e.cong_vua_qua.strip().upper()} được ghi ĐÃ QUA nhưng "
                f"danh_muc_🔴_con_lai vẫn còn: {e.danh_muc_do_con_lai!r}"))

        # 2026-07-12: Cổng A/B = thời điểm gói sắp/đã trả cho bác sĩ — tham-dinh-dau-ra.md
        # tự định nghĩa PHẢI chạy "trước khi trả kết quả cho bác sĩ". Trước bản vá này không
        # có gì ép buộc điều này ngoài quy ước cấp prompt; nay khối Cổng A/B THIẾU hoặc chưa
        # ĐẠT trường guardrail_dau_ra bị máy kiểm chặn, cùng cơ chế với GATE_WITH_OUTSTANDING_
        # RED_ITEMS ở trên (không phải trường bắt buộc schema chung — G0-G9 không cần).
        if e.is_gate_entry and not e.guardrail_passed:
            violations.append(Violation(
                "GATE_WITHOUT_GUARDRAIL_VERDICT", e.index, e.case_label,
                f"Cổng {e.cong_vua_qua.strip().upper()} được ghi nhưng trường "
                f"guardrail_dau_ra thiếu/chưa ĐẠT ({e.guardrail_dau_ra!r}) — "
                "tham-dinh-dau-ra PHẢI chạy và ĐẠT trước khi trả gói cho bác sĩ."))

        # BH98: "ĐẠT" trích dẫn biên nhận (`[bien-nhan: <id>]`) mà id đó KHÔNG có
        # trong observability/APPRAISALS.jsonl là biên nhận BỊA — tạo vẻ ngoài có
        # bằng chứng máy ghi trong khi không có (cùng lớp BH27). Không trích gì thì
        # KHÔNG bị chặn (chưa bắt buộc); sổ không đọc được thì KHÔNG kết luận (BH08).
        if e.is_gate_entry and e.guardrail_passed and e.bien_nhan_da_dan is not None:
            so = _so_bien_nhan()
            if so is not None and e.bien_nhan_da_dan not in so:
                violations.append(Violation(
                    "GUARDRAIL_RECEIPT_UNRESOLVABLE", e.index, e.case_label,
                    f"guardrail_dau_ra dẫn biên nhận {e.bien_nhan_da_dan!r} nhưng "
                    "id đó KHÔNG có trong observability/APPRAISALS.jsonl."))

        pii = _scan_pii(e.raw_block)
        if pii:
            violations.append(Violation(
                "PII_DETECTED", e.index, e.case_label, f"Nghi PII trong khối: {pii}"))

    # Trình tự CỔNG A trước CỔNG B trong CÙNG một ca (không thể ghi sổ cái/Cổng B
    # trước khi bác sĩ đã duyệt áp dụng/Cổng A cho đúng ca đó).
    by_case: dict[str, list[CheckpointEntry]] = {}
    for e in entries:
        if e.missing_fields:
            continue
        by_case.setdefault(e.case_label, []).append(e)
    for case_label, case_entries in by_case.items():
        seen_gate_a = False
        for e in case_entries:
            token = e.cong_vua_qua.strip().upper()
            if token == "A":
                seen_gate_a = True
            elif token == "B" and not seen_gate_a:
                violations.append(Violation(
                    "GATE_B_BEFORE_GATE_A", e.index, case_label,
                    "Cổng B (ghi sổ cái) được ghi TRƯỚC khi có Cổng A (bác sĩ duyệt "
                    "áp dụng) cho cùng ca này — trình tự vô lý, khả năng ghi nhầm."))

    return violations


# ── Sổ trạng thái của đề tài nghiên cứu: nối khối cho cổng đã ký ────────────────────────────────────────────────────
TEP_SO_DE_TAI = "SO_TRANG_THAI_{study}.md"
TEN_CONG = {"G0": "câu hỏi nghiên cứu", "G1": "thiết kế", "G2": "đạo đức và đăng ký", "G3": "cỡ mẫu và bộ biến",
            "G4": "kế hoạch phân tích thống kê", "G5": "khoá dữ liệu", "G6": "phân tích", "G7": "bản thảo",
            "G8": "bình duyệt trước nộp", "G9": "liêm chính tác giả", "G10": "khoá gói phát hành"}


def chu_ky_theo_cong(out_dir: Path) -> dict[str, list[dict]]:
    """{cổng: bản ghi APPROVED} theo thứ tự G0→G10. Chưa có sổ phê duyệt ⇒ rỗng; sổ có mà không đọc được ⇒ ném lỗi
    (không được hiểu là «chưa ký cổng nào»)."""
    p = Path(out_dir) / "approval_ledger.json"
    if not p.is_file():
        return {}
    try:
        ban_ghi = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CheckpointFormatError(f"không đọc được approval_ledger.json: {type(exc).__name__}") from exc
    if not isinstance(ban_ghi, list):
        raise CheckpointFormatError("approval_ledger.json không phải danh sách bản ghi")
    ra: dict[str, list[dict]] = {}
    for g in TEN_CONG:
        ds = [r for r in ban_ghi if isinstance(r, dict) and r.get("decision") == "APPROVED"
              and str(r.get("gate_id") or r.get("gate") or "").strip() == g]
        if ds:
            ra[g] = ds
    return ra


def cong_da_ky_chua_ghi(out_dir: Path, study: str) -> list[str]:
    """Cổng đã có chữ ký mà sổ trạng thái của đề tài chưa có khối."""
    p = Path(out_dir) / TEP_SO_DE_TAI.format(study=study)
    khoi = parse_checkpoint_log(p.read_text(encoding="utf-8")) if p.is_file() else []
    da_ghi = {(e.cong_vua_qua.split() or [""])[0] for e in khoi if e.case_label.startswith(study)}
    return [g for g in chu_ky_theo_cong(out_dir) if g not in da_ghi]


def noi_cong_da_ky(out_dir: Path, study: str, hom_nay: date | None = None) -> list[str]:
    """Nối một khối cho mỗi cổng đã ký còn thiếu; trả danh sách cổng vừa ghi. `ngay` là ngày GHI khối (sổ chỉ nối thêm,
    ngày không lùi); ngày ký nằm trong sản phẩm. Sổ đang có lỗi thì KHÔNG nối đè lên lỗi."""
    p = Path(out_dir) / TEP_SO_DE_TAI.format(study=study)
    thieu = cong_da_ky_chua_ghi(out_dir, study)
    if not thieu:
        return []
    cu = p.read_text(encoding="utf-8") if p.is_file() else (
        f"# Sổ trạng thái đề tài {study}\n\nMỗi cổng một khối, chỉ nối thêm ở cuối (khuôn "
        "`_SO-TRANG-THAI-CHECKPOINT.md`).\n")
    hong = validate_entries(parse_checkpoint_log(cu))
    if hong:
        raise CheckpointFormatError(f"sổ trạng thái đang có lỗi, sửa trước khi nối: {hong[0].code} — {hong[0].message}")
    ky, ngay, cong = chu_ky_theo_cong(out_dir), (hom_nay or date.today()).isoformat(), list(TEN_CONG)
    khoi = []
    for g in thieu:
        vai = ", ".join(sorted({f"{r.get('reviewer_role')} {str(r.get('timestamp_utc') or '')[:10]}".strip()
                                for r in ky[g]}))
        ke = cong[cong.index(g) + 1] if g != "G10" else ""
        khoi.append(f"## CHECKPOINT [{ngay}] — đề tài/ca: {study} — {g} {TEN_CONG[g]}\n"
                    f"- cong_vua_qua:   {g}\n- ngay:           {ngay}\n- loai_nhiem_vu:  nghiên cứu\n"
                    f"- san_pham_vua_xong: tài liệu {g} đã ký ({vai}) theo approval_ledger.json\n"
                    "- danh_muc_🔴_con_lai: (không)\n"
                    f"- buoc_ke:        {f'{ke} ({TEN_CONG[ke]})' if ke else 'đóng đề tài, lưu trữ gói phát hành'}\n"
                    "- agent_ghi:      so-cai-ghi-nho (máy chép từ sổ phê duyệt)\n")
    p.write_text(cu.rstrip("\n") + "\n\n" + "\n".join(khoi), encoding="utf-8", newline="\n")
    return thieu


def _cli_noi(study: str | None, exports_root: str) -> int:
    out = Path(exports_root) / (study or "")
    if not study or Path(study).name != study or not out.is_dir():
        print(f"❌ không thấy đề tài: {study}")
        return 2
    try:
        ds = noi_cong_da_ky(out, study)
    except (CheckpointFormatError, OSError, UnicodeDecodeError) as exc:
        print(f"❌ {exc}")
        return 1
    print(f"Đã nối khối cho cổng đã ký: {', '.join(ds)}" if ds else "Sổ trạng thái đã đủ khối cho mọi cổng đã ký.")
    return 0


def format_report(entries: list[CheckpointEntry], violations: list[Violation]) -> dict:
    return {
        "total_entries": len(entries),
        "total_violations": len(violations),
        "violations": [
            {"code": v.code, "entry_index": v.entry_index,
             "case_label": v.case_label, "message": v.message}
            for v in violations
        ],
        # BH98: mức bảo đảm TỪNG khối Cổng A/B — chữ "ĐẠT" một mình không nói được
        # đó là tự khai hay có vật đối chứng máy ghi; in ra để người đọc thấy rõ.
        "guardrail_assurance": [
            {"entry_index": e.index, "case_label": e.case_label,
             "muc_bao_dam": muc_bao_dam_guardrail(e)}
            for e in entries if e.is_gate_entry
        ],
        "verdict": "TRẢ-VỀ-SỬA" if violations else "ĐẠT",
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Kiểm tính toàn vẹn sổ trạng thái checkpoint (schema/cổng/PII).")
    ap.add_argument("checkpoint_file", nargs="?", help="File .md sổ trạng thái checkpoint")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--noi-cong-da-ky", action="store_true",
                    help="nối khối cho cổng đã ký của đề tài nghiên cứu (kèm --study)")
    ap.add_argument("--study")
    ap.add_argument("--exports-root", default=str(Path(__file__).resolve().parent.parent / "exports"))
    args = ap.parse_args()
    if args.noi_cong_da_ky:
        return _cli_noi(args.study, args.exports_root)
    if not args.checkpoint_file:
        ap.error("thiếu tệp sổ trạng thái")

    text = open(args.checkpoint_file, encoding="utf-8").read()
    try:
        entries = parse_checkpoint_log(text)
    except CheckpointFormatError as e:
        print(f"❌ LỖI ĐỌC: {e}")
        return 1

    violations = validate_entries(entries)
    report = format_report(entries, violations)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"=== KIỂM SỔ TRẠNG THÁI — {args.checkpoint_file} ===")
        print(f"Tổng {report['total_entries']} khối checkpoint, "
              f"{report['total_violations']} vi phạm.")
        for v in report["violations"]:
            print(f"  🔴 [{v['code']}] khối #{v['entry_index']} "
                  f"(ca: {v['case_label']}) — {v['message']}")
        print(f"\nPHÁN ĐỊNH: {report['verdict']}")
        print(f"\n{DISCLAIMER}")

    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
