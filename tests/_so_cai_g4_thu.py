"""Đồ gá dùng chung (02/12/2026): sổ cái THỬ mang dấu vết APPROVED G4 trùng băm SAP hiện tại.

Từ 02/12/2026 hợp đồng SAP nguồn «suy từ bản ký» — kể cả khi suy tại chỗ vì chưa có tệp hợp đồng — phải có sổ cái
chứng minh SAP hiện tại đã ký G4 (`hop_dong_sap._da_ky`); không chứng minh được ⇒ «CHƯA ĐO ĐƯỢC», nơi tiêu thụ không
đọc SAP như bản đã chốt. Đồ gá nào giả lập một đề tài đã khoá SAP (G6, G7, giả lập trọn vòng…) phải mang dấu vết đó
cho thật — không nới assertion, không tắt luật trong test.

Dấu vết KHÔNG có chữ ký: chỉ khớp `dau_may_sinh.so_cai_co_duyet_trung_noi_dung` (SHA-256 bytes SAP), không làm
`gate_contract.ledger_approved` trả True nên không cổng nào «ký được» nhờ nó. SAP đổi sau khi gọi ⇒ dấu vết lệch ⇒
gọi lại (đúng như đề tài thật: sửa SAP sau ký thì phải ký lại).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Union

MAU_SAP = "G4_A5_SAP_FINAL_*.md"


def ghi(thu_muc: Union[str, Path]) -> Path:
    """Ghi (hoặc bổ sung) `approval_ledger.json` trong `thu_muc`: một bản ghi G4 APPROVED cho MỖI tệp SAP chuẩn hiện có.

    Sổ cái sẵn có dạng danh sách thì giữ các bản ghi cũ và chỉ thêm dấu vết còn thiếu; dạng khác ⇒ báo lỗi (đồ gá phải
    tự quyết, không ghi đè âm thầm). Không có tệp SAP nào ⇒ AssertionError (đồ gá gọi sai chỗ).
    """
    d = Path(thu_muc)
    saps = sorted(d.glob(MAU_SAP))
    assert saps, f"không có tệp {MAU_SAP} trong {d} — gọi sau khi đồ gá ghi SAP"
    p = d / "approval_ledger.json"
    ban_ghi = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []
    assert isinstance(ban_ghi, list), f"{p.name} sẵn có không phải danh sách — đồ gá tự xử lý"
    co = {(str(r.get("gate_id")), str(r.get("evidence_hash"))) for r in ban_ghi if isinstance(r, dict)}
    for sap in saps:
        bam = hashlib.sha256(sap.read_bytes()).hexdigest()
        if ("G4", bam) not in co:
            ban_ghi.append({"gate_id": "G4", "decision": "APPROVED", "evidence_hash": bam,
                            "ghi_chu": "dấu vết THỬ của đồ gá — không chữ ký"})
    p.write_text(json.dumps(ban_ghi, ensure_ascii=False), encoding="utf-8", newline="\n")
    return p
