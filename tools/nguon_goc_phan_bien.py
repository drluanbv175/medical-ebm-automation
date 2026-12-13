#!/usr/bin/env python3
"""Nguồn gốc bản nhận xét phản biện G8 do Claude API viết — mô-đun THUẦN (không gọi API, không đọc khoá).

VÌ SAO (13/12/2026, bác sĩ: «phản biện độc lập sẽ dùng API Claude»): bản nhận xét G8 từ nay có thể do một lượt phản
biện Claude API viết (`tools/phan_bien_doc_lap_api.py`). Cổng G8 phải phân biệt được bản đó với bản người viết và kiểm
được nó là THẬT của một lượt gọi đã ghi lại: bản nhận xét mang dòng dấu hiệu + mã lượt; tệp nguồn gốc
`G8_PEER_REVIEW_PROVENANCE_<mã>.json` ghi băm bản thảo đã đọc, băm bản nhận xét đã sinh, model + mã phản hồi của từng
người phản biện API, băm lời dặn, băm mã công cụ, kết quả lượt thẩm tra. Mô-đun này là nguồn DUY NHẤT của các luật đó —
công cụ sinh, `g8_quality_gate.py` (G8-HUMAN-01/04) và `g9_quality_gate.py` (G9-HUMAN-04 khai báo AI) cùng dùng.

Ranh giới: kiểm nguồn gốc KHÔNG phán nội dung phản biện đúng hay sai; chữ ký G8 vẫn là của người (khoá vai phản biện).
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

SCHEMA = "phan_bien_doc_lap_api/v1"
# Dòng dấu hiệu ở đầu bản nhận xét do API viết — cổng nhận diện chế độ API qua dòng này.
DAU_HIEU = "PHẢN BIỆN ĐỘC LẬP BẰNG CLAUDE API"
# reviewer_ref của bản ghi sổ cái G8 khi người phản biện là một lượt API: «phan-bien-api:<mã lượt>».
TIEN_TO_REF = "phan-bien-api:"
THU_MUC_VONG = "phan_bien_api"
SO_NGUOI_PHAN_BIEN_TOI_THIEU = 2


def ten_nguon_goc(study: str) -> str:
    return f"G8_PEER_REVIEW_PROVENANCE_{study}.json"


def bam(van: str) -> str:
    """sha256 của văn bản UTF-8 — CÙNG cách G8-AUTO-12b băm bản nhận xét đọc từ đĩa."""
    return hashlib.sha256((van or "").encode("utf-8")).hexdigest()


def la_ban_api(report_text: str) -> bool:
    """Bản nhận xét do lượt phản biện Claude API viết (có dòng dấu hiệu)."""
    return DAU_HIEU in unicodedata.normalize("NFC", report_text or "")


def doc_nguon_goc(out_dir: Path, study: str) -> Optional[Dict[str, Any]]:
    """Tệp nguồn gốc của đề tài; None khi không có; {"_loi": …} khi có mà không đọc được (KHÔNG coi như vắng)."""
    p = Path(out_dir) / ten_nguon_goc(study)
    if not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"_loi": f"không đọc được {p.name}: {type(exc).__name__}"}
    return d if isinstance(d, dict) else {"_loi": f"{p.name} không phải đối tượng JSON"}


def da_dung_phan_bien_api(out_dir: Path, study: str) -> bool:
    """Đề tài đã có ÍT NHẤT MỘT lượt phản biện Claude API (tệp nguồn gốc hiện hành hoặc thư mục các vòng) — căn cứ
    cho G9 đòi khai báo AI đúng sự thật, kể cả khi bản nhận xét cuối do người viết."""
    out_dir = Path(out_dir)
    if (out_dir / ten_nguon_goc(study)).is_file():
        return True
    vong = out_dir / THU_MUC_VONG
    return vong.is_dir() and any(vong.glob("VONG_*/" + ten_nguon_goc(study)))


def _chuoi(x: Any) -> str:
    return str(x or "").strip()


def kiem_nguon_goc(report_text: str, manuscript_text: str, nguon_goc: Optional[Mapping[str, Any]]) -> List[str]:
    """Vấn đề nguồn gốc của bản nhận xét API (rỗng = đạt). Bản người viết (không có dòng dấu hiệu) ⇒ rỗng — tiêu chí
    nguồn gốc không áp dụng."""
    if not la_ban_api(report_text):
        return []
    if nguon_goc is None:
        return ["bản nhận xét ghi là phản biện Claude API nhưng thiếu tệp nguồn gốc G8_PEER_REVIEW_PROVENANCE"]
    if nguon_goc.get("_loi"):
        return [str(nguon_goc["_loi"])]
    loi: List[str] = []
    if nguon_goc.get("schema") != SCHEMA:
        loi.append(f"tệp nguồn gốc sai khuôn (schema={nguon_goc.get('schema')!r}, cần {SCHEMA})")
    ma_luot = _chuoi(nguon_goc.get("ma_luot"))
    if not re.fullmatch(r"[0-9A-Za-z._-]{8,80}", ma_luot):
        loi.append("tệp nguồn gốc thiếu mã lượt hợp lệ")
    elif ma_luot not in report_text:
        loi.append(f"bản nhận xét không ghi mã lượt {ma_luot} của tệp nguồn gốc — không gắn được hai tệp")
    ref = _chuoi(nguon_goc.get("reviewer_ref"))
    if ref != TIEN_TO_REF + ma_luot:
        loi.append(f"reviewer_ref của tệp nguồn gốc phải là «{TIEN_TO_REF}<mã lượt>» (đang {ref!r})")
    bnx = nguon_goc.get("ban_nhan_xet") if isinstance(nguon_goc.get("ban_nhan_xet"), Mapping) else {}
    if _chuoi(bnx.get("sha256")) != bam(report_text):
        loi.append("bản nhận xét đã bị SỬA sau lượt phản biện API (băm khác tệp nguồn gốc) — chạy lại công cụ, không "
                   "sửa tay")
    bt = nguon_goc.get("ban_thao") if isinstance(nguon_goc.get("ban_thao"), Mapping) else {}
    if _chuoi(bt.get("sha256")) != bam(manuscript_text):
        loi.append("bản thảo G7 đã ĐỔI sau lượt phản biện API (băm khác tệp nguồn gốc) — phản biện lại bản hiện tại")
    pb = [x for x in (nguon_goc.get("phan_bien") or []) if isinstance(x, Mapping)]
    vai = {_chuoi(x.get("vai")) for x in pb}
    du = [x for x in pb if _chuoi(x.get("model")) and re.fullmatch(r"[0-9a-f]{64}", _chuoi(x.get("loi_dan_sha256")))
          and int((x.get("token") or {}).get("ra") or 0) > 0]
    if len(vai - {""}) < SO_NGUOI_PHAN_BIEN_TOI_THIEU or len(du) < SO_NGUOI_PHAN_BIEN_TOI_THIEU:
        loi.append(f"cần ≥ {SO_NGUOI_PHAN_BIEN_TOI_THIEU} người phản biện API độc lập có model, băm lời dặn và token "
                   f"ra thật (đang {len(du)})")
    tt = nguon_goc.get("tham_tra") if isinstance(nguon_goc.get("tham_tra"), Mapping) else None
    if tt is None:
        loi.append("chưa có lượt thẩm tra phát hiện bằng mô hình thứ hai")
    elif tt.get("loi"):
        loi.append(f"lượt thẩm tra phát hiện LỖI ({_chuoi(tt.get('loi'))[:80]}) — chạy lại")
    if not re.fullmatch(r"[0-9a-f]{64}", _chuoi(nguon_goc.get("ma_cong_cu_sha256"))):
        loi.append("tệp nguồn gốc thiếu băm mã công cụ sinh")
    return loi


def norm_ref(ref: Any) -> str:
    """Cùng luật chuẩn hoá reviewer_ref với g8_quality_gate.norm_ref (NFC, bỏ hoa/thường, bỏ khoảng trắng/./_/-)."""
    return re.sub(r"[\s._\-]+", "", unicodedata.normalize("NFC", str(ref or "")).casefold())


def kiem_ref_g8(g8_ref: str, report_text: str, nguon_goc: Optional[Mapping[str, Any]]) -> Optional[str]:
    """reviewer_ref của bản ghi sổ cái G8 có KHỚP lượt phản biện API không. None = không vấn đề.

    - ref mang tiền tố «phan-bien-api:» mà bản nhận xét không phải bản API / thiếu nguồn gốc / mã lượt khác ⇒ vấn đề
      (một ref tự đặt không chứng minh được có lượt API nào).
    - bản nhận xét là bản API mà ref KHÔNG mang tiền tố ⇒ vấn đề (người ký ghi sai người phản biện)."""
    ref = _chuoi(g8_ref)
    if not ref:
        return None
    api_ref = norm_ref(ref).startswith(norm_ref(TIEN_TO_REF))
    if api_ref:
        if not la_ban_api(report_text) or nguon_goc is None or nguon_goc.get("_loi"):
            return (f"reviewer_ref {ref!r} trỏ tới lượt phản biện API nhưng bản nhận xét hiện tại không phải bản "
                    "API có nguồn gốc")
        if norm_ref(ref) != norm_ref(nguon_goc.get("reviewer_ref")):
            return f"reviewer_ref {ref!r} ≠ lượt phản biện API của bản nhận xét ({nguon_goc.get('reviewer_ref')!r})"
        return None
    if la_ban_api(report_text):
        return (f"bản nhận xét do lượt Claude API viết nhưng sổ cái G8 ghi reviewer_ref {ref!r} — ghi đúng "
                f"«{TIEN_TO_REF}<mã lượt>»")
    return None


_CLAUDE_RE = re.compile(r"claude", re.IGNORECASE)
_MUC_DICH_PHAN_BIEN_RE = re.compile(r"phản biện|bình duyệt|peer[\s-]*review|pre-?submission review", re.IGNORECASE)


def kiem_khai_ai_phan_bien(ai_block: Any) -> Optional[str]:
    """Khai báo AI của G9 (`readiness.ai_disclosure`) có ghi ĐÚNG việc dùng Claude API để phản biện trước nộp không.
    None = đạt. Chỉ gọi khi đề tài đã có lượt phản biện API (`da_dung_phan_bien_api`) — ICMJE §V: khai công cụ +
    mục đích AI đã dùng trong chuẩn bị bản thảo."""
    ai = ai_block if isinstance(ai_block, Mapping) else {}
    if ai.get("ai_used") is not True:
        return "đề tài đã dùng phản biện Claude API ở G8 nhưng ai_disclosure.ai_used chưa là true"
    cong_cu = [str(x) for x in (ai.get("tools") or []) if isinstance(x, str)]
    muc_dich = [str(x) for x in (ai.get("purposes") or []) if isinstance(x, str)]
    thieu = []
    if not any(_CLAUDE_RE.search(x) for x in cong_cu):
        thieu.append("tools chưa ghi Claude (Anthropic API)")
    if not any(_MUC_DICH_PHAN_BIEN_RE.search(x) for x in muc_dich):
        thieu.append("purposes chưa ghi mục đích phản biện/bình duyệt trước nộp")
    return ("khai báo AI thiếu lượt phản biện Claude API ở G8: " + "; ".join(thieu)) if thieu else None
