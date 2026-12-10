"""Feature flags mặc định an toàn cho EBM Operating System V7."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional

DEFAULT_FEATURE_FLAGS: Dict[str, bool] = {
    "v7_shadow_mode": False,
    "v7_clinical_release": False,
    "v7_research_official_analysis": False,
    "v7_chatgpt_project_export": False,
    "v7_patient_education_export": False,
    "v7_auto_apply_recommendations": False,
    "v7_emr_write": False,
    "v7_production_pathway": False,
    "v7_read_only_dashboard": False,
}

# Cờ rủi ro cao (V7 governance): PHẢI tắt mặc định; chỉ bật khi có phê duyệt rõ ràng. `khoa_he_thong.py` đo lại bộ này
# mỗi lần đánh giá khoá hệ thống (11/12/2026) — thêm cờ rủi ro cao mới thì thêm vào đây.
HIGH_RISK_FEATURE_FLAGS = (
    "v7_clinical_release",
    "v7_production_pathway",
    "v7_auto_apply_recommendations",
    "v7_patient_education_export",
    "v7_emr_write",
    "v7_chatgpt_project_export",
    "v7_research_official_analysis",
)


def flag_value(value: object) -> bool:
    """Một cờ chỉ BẬT khi giá trị đúng là ``True`` (fail-closed).

    Trước 11/12/2026 các hàm dưới dùng ``bool(v)``: chuỗi ``"false"``/``"0"``/``"off"`` (đọc từ JSON/YAML/biến môi
    trường viết sai kiểu) thành ``True`` và BẬT nhầm cờ rủi ro cao như ``v7_clinical_release`` hay ``v7_emr_write`` —
    vượt qua P007/P010 của policy engine. Nay mọi giá trị khác ``True`` (kể cả ``1``, ``"true"``) đều là TẮT.
    """
    return value is True


def high_risk_flags_enabled(flags: Optional[Mapping[str, object]] = None) -> Dict[str, bool]:
    """Các cờ rủi ro cao đang BẬT trong ``flags`` (mặc định: bộ mặc định). Rỗng = an toàn."""
    merged = merge_feature_flags(flags) if flags is not None else dict(DEFAULT_FEATURE_FLAGS)
    return {k: True for k in HIGH_RISK_FEATURE_FLAGS if merged.get(k) is True}


@dataclass(frozen=True)
class FeatureFlags:
    """Snapshot feature flags bất biến cho một lần chạy."""

    values: Mapping[str, bool] = field(default_factory=lambda: dict(DEFAULT_FEATURE_FLAGS))

    def enabled(self, name: str) -> bool:
        return flag_value(self.values.get(name, False))

    def as_dict(self) -> Dict[str, bool]:
        merged = dict(DEFAULT_FEATURE_FLAGS)
        merged.update({str(k): flag_value(v) for k, v in self.values.items()})
        return merged


def merge_feature_flags(overrides: Optional[Mapping[str, bool]] = None) -> Dict[str, bool]:
    merged = dict(DEFAULT_FEATURE_FLAGS)
    if overrides:
        merged.update({str(k): flag_value(v) for k, v in overrides.items()})
    return merged
