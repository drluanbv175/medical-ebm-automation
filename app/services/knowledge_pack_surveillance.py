"""Cầu nối surveillance -> knowledge pack review queue.

Module này chỉ tạo hàng chờ bác sĩ duyệt. Không tự sửa YAML knowledge pack,
không tự đổi khuyến cáo lâm sàng.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

from app.config import BASE_DIR
from app.database import session_scope
from app.models import EvidenceItem
from app.services import run_state
from app.services.ban_tin_loc import bat_ban_tin_loc, muc_tu_ban_tin_loc, thay_muc_trung
from app.services.lich_hoi_thao import bat_lich_hoi_thao, muc_tu_lich_hoi_thao

PACK_DEFINITIONS = {
    "hypertension_adult_outpatient": {
        "label": "Tăng huyết áp",
        "keywords": ("hypertension", "blood pressure", "hypertensive", "tăng huyết áp", "huyết áp"),
    },
    "diabetes_t2_adult_outpatient": {
        "label": "Đái tháo đường type 2",
        "keywords": ("diabetes", "type 2", "hba1c", "glycemic", "glp-1", "sglt2", "metformin", "đái tháo đường"),
    },
    "dyslipidemia_adult_outpatient": {
        "label": "Rối loạn lipid máu",
        "keywords": ("dyslipidemia", "lipid", "ldl", "cholesterol", "statin", "triglyceride"),
    },
    "heart_failure_adult_outpatient": {
        "label": "Suy tim",
        "keywords": ("heart failure", "hfref", "hfmref", "hfpef", "suy tim", "ejection fraction"),
    },
    "ckd_adult_outpatient": {
        "label": "Bệnh thận mạn",
        "keywords": ("chronic kidney disease", "ckd", "kdigo", "egfr", "albuminuria", "bệnh thận mạn"),
    },
    "copd_adult_outpatient": {
        "label": "COPD",
        "keywords": ("copd", "gold", "chronic obstructive pulmonary", "bệnh phổi tắc nghẽn"),
    },
    "gout_adult_outpatient": {
        "label": "Gout / Tăng acid uric",
        "keywords": ("gout", "urate", "uric acid", "allopurinol", "febuxostat", "acid uric"),
    },
    "atrial_fibrillation_adult_outpatient": {
        "label": "Rung nhĩ",
        "keywords": ("atrial fibrillation", "afib", "anticoagulation", "doac", "rung nhĩ"),
    },
    "osteoporosis_adult_outpatient": {
        "label": "Loãng xương",
        "keywords": ("osteoporosis", "fracture risk", "bisphosphonate", "dxa", "frax", "loãng xương"),
    },
    "thyroid_adult_outpatient": {
        "label": "Bệnh tuyến giáp",
        "keywords": ("thyroid", "hypothyroidism", "hyperthyroidism", "levothyroxine", "graves", "tuyến giáp"),
    },
}

QUEUE_FILENAME = "knowledge_pack_update_queue.json"
DEFAULT_RESULTS_DIR = BASE_DIR / "results"
# Kho dashboard mặc định (OneDrive, ngoài git) — chỉ dùng khi đầu vào lịch hội thảo được bật.
KHO_DASHBOARD_MAC_DINH = BASE_DIR.parent / "EBM-Dashboards"


@dataclass(frozen=True)
class PackMatch:
    pack_id: str
    pack_label: str
    score: int


def _norm(value: object) -> str:
    return str(value or "").casefold()


def _evidence_text(row: EvidenceItem) -> str:
    pieces = [
        row.title,
        row.abstract,
        row.safety_signal,
        row.practice_impact,
        row.clinical_area,
        row.ingest_query,
        row.journal_or_organization,
    ]
    return " ".join(_norm(piece) for piece in pieces if piece)


def match_pack(row: EvidenceItem) -> PackMatch | None:
    """Map một evidence item vào pack có keyword khớp mạnh nhất."""
    text = _evidence_text(row)
    best: PackMatch | None = None
    for pack_id, definition in PACK_DEFINITIONS.items():
        score = sum(1 for keyword in definition["keywords"] if keyword in text)
        if score and (best is None or score > best.score):
            best = PackMatch(pack_id, str(definition["label"]), score)
    return best


def _is_candidate(row: EvidenceItem) -> bool:
    source_type = _norm(row.source_type)
    study_type = _norm(row.study_type)
    return bool(
        source_type in {"guideline", "drug_safety"}
        or study_type in {"guideline", "regulatory_alert"}
        or row.safety_signal
        or row.is_actionable
        or row.classification == "need_full_text"
    )


def _priority(row: EvidenceItem) -> str:
    score = float(row.practice_change_score or 0)
    if row.safety_signal or _norm(row.source_type) == "drug_safety" or _norm(row.study_type) == "regulatory_alert":
        return "HIGH"
    if row.is_actionable or score >= 80:
        return "HIGH"
    if score >= 60 or _norm(row.study_type) == "guideline":
        return "MEDIUM"
    return "LOW"


def _refs(row: EvidenceItem) -> list[str]:
    refs = []
    if row.pmid:
        refs.append(f"PMID:{row.pmid}")
    if row.doi:
        refs.append(f"DOI:{row.doi}")
    if row.nct_id:
        refs.append(row.nct_id)
    if row.url:
        refs.append(row.url)
    return refs


def _reason_codes(row: EvidenceItem) -> list[str]:
    reasons = []
    if _norm(row.study_type) == "guideline" or _norm(row.source_type) == "guideline":
        reasons.append("guideline_update")
    if row.safety_signal or _norm(row.source_type) == "drug_safety":
        reasons.append("drug_safety_signal")
    if row.is_actionable:
        reasons.append("actionable_practice_change")
    if row.classification == "need_full_text":
        reasons.append("needs_full_text_before_pack_update")
    return reasons or ["surveillance_match"]


def _row_to_queue_item(row: EvidenceItem, match: PackMatch) -> dict:
    refs = _refs(row)
    return {
        "queue_id": f"KPQ-{match.pack_id}-{row.id}",
        "pack_id": match.pack_id,
        "pack_label": match.pack_label,
        "match_score": match.score,
        "priority": _priority(row),
        "review_status": "pending_physician_review",
        "human_required": True,
        "auto_apply": False,
        "evidence_id": row.id,
        "title": row.title,
        "source": row.source,
        "source_type": row.source_type,
        "study_type": row.study_type,
        "publication_date": row.publication_date,
        "practice_change_score": row.practice_change_score,
        "reliability_tier": row.reliability_tier,
        "reason_codes": _reason_codes(row),
        "source_refs": refs,
        "safety_signal": row.safety_signal,
        "practice_impact": row.practice_impact,
        "next_action": (
            "Bác sĩ kiểm chứng nguồn/toàn văn rồi mới cập nhật knowledge pack; "
            "không tự áp dụng vào lâm sàng."
        ),
    }


def _dedupe_items(items: Iterable[dict]) -> list[dict]:
    seen: set[tuple[str, str]] = set()
    out = []
    for item in items:
        key = (str(item["pack_id"]), "|".join(item.get("source_refs") or []) or str(item["title"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _tra_engine_ban_tin(pmids: list[str], dois: list[str]) -> list[dict]:
    """Tra bản ghi engine (không mock) theo PMID/DOI cho mục bản tin đã lọc — bản ghi chính đứng trước."""
    if not pmids and not dois:
        return []
    from sqlalchemy import func, or_

    dieu_kien = []
    if pmids:
        dieu_kien.append(EvidenceItem.pmid.in_(pmids))
    if dois:
        dieu_kien.append(func.lower(EvidenceItem.doi).in_([d.lower() for d in dois]))
    with session_scope() as session:
        rows = (
            session.query(EvidenceItem)
            .filter(EvidenceItem.is_mock.is_(False))
            .filter(or_(*dieu_kien))
            .order_by(EvidenceItem.is_primary_record.desc(), EvidenceItem.id.desc())
            .all()
        )
        return [{"id": r.id, "pmid": r.pmid, "doi": r.doi} for r in rows]


def build_knowledge_pack_update_queue(
    days: int = 7,
    limit_per_pack: int = 5,
    lich_hoi_thao: Path | None = None,
    kho_dashboard: Path | None = None,
    ban_tin_loc: Path | None = None,
) -> dict:
    """Tạo queue cập nhật pack từ surveillance/evidence mới gần đây.

    `lich_hoi_thao` (12/12/2026): tệp lịch hội thảo — chỉ thêm mục khi công tắc
    `EBM_KP_QUEUE_LICH_HOI_THAO=1` (mặc định TẮT, xem `app/services/lich_hoi_thao.py`).
    `ban_tin_loc` (12/12/2026): tệp bảng lọc bản tin (phần A/B do bác sĩ lọc) — chỉ thêm mục khi
    công tắc `EBM_KP_QUEUE_BAN_TIN_LOC=1` (mặc định TẮT, xem `app/services/ban_tin_loc.py`); mục
    khớp-gói trùng định danh được thay bằng mục đã lọc (ghi lại ở `thay_muc_hang_cho`).
    Không truyền tệp ⇒ khuôn đầu ra giữ nguyên như trước."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    recent_run_ids = run_state.recent_run_ids(days=days)

    with session_scope() as session:
        query = (
            session.query(EvidenceItem)
            .filter(EvidenceItem.is_primary_record.is_(True))
            .filter(EvidenceItem.is_mock.is_(False))
        )
        if recent_run_ids:
            query = query.filter(EvidenceItem.first_seen_run_id.in_(recent_run_ids))
        else:
            query = query.filter(EvidenceItem.created_at >= cutoff)

        rows = query.order_by(EvidenceItem.practice_change_score.desc().nullslast()).all()
        items = []
        per_pack_count: dict[str, int] = {}
        for row in rows:
            if not _is_candidate(row):
                continue
            match = match_pack(row)
            if not match:
                continue
            if per_pack_count.get(match.pack_id, 0) >= limit_per_pack:
                continue
            items.append(_row_to_queue_item(row, match))
            per_pack_count[match.pack_id] = per_pack_count.get(match.pack_id, 0) + 1

    items = _dedupe_items(items)
    ban_tin_meta = None
    if ban_tin_loc is not None:
        bat_bt = bat_ban_tin_loc()
        muc_bt = muc_tu_ban_tin_loc(Path(ban_tin_loc), _tra_engine_ban_tin) if bat_bt else []
        so_truoc = len(items)
        items = thay_muc_trung(items, muc_bt) + muc_bt
        ban_tin_meta = {"trang_thai": "bat" if bat_bt else "tat", "tep": str(ban_tin_loc), "so_muc": len(muc_bt),
                        "so_muc_goi_bi_thay": so_truoc - (len(items) - len(muc_bt))}
    lich_meta = None
    if lich_hoi_thao is not None:
        bat = bat_lich_hoi_thao()
        muc_ht = muc_tu_lich_hoi_thao(Path(lich_hoi_thao), Path(kho_dashboard or KHO_DASHBOARD_MAC_DINH)) if bat else []
        items = items + muc_ht
        lich_meta = {"trang_thai": "bat" if bat else "tat", "tep": str(lich_hoi_thao), "so_muc": len(muc_ht)}
    payload = {
        "kind": "knowledge_pack_update_queue",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lookback_days": days,
        "review_policy": "review_only_no_auto_apply",
        "total_items": len(items),
        "items": items,
    }
    if lich_meta is not None:
        payload["lich_hoi_thao"] = lich_meta
    if ban_tin_meta is not None:
        payload["ban_tin_loc"] = ban_tin_meta
    return payload


def write_knowledge_pack_update_queue(
    days: int = 7,
    limit_per_pack: int = 5,
    output_path: Path | None = None,
    lich_hoi_thao: Path | None = None,
    kho_dashboard: Path | None = None,
    ban_tin_loc: Path | None = None,
) -> Path:
    """Ghi queue ra results/ để morning brief và operator cùng đọc."""
    payload = build_knowledge_pack_update_queue(
        days=days, limit_per_pack=limit_per_pack, lich_hoi_thao=lich_hoi_thao, kho_dashboard=kho_dashboard,
        ban_tin_loc=ban_tin_loc,
    )
    path = output_path or DEFAULT_RESULTS_DIR / QUEUE_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return path
