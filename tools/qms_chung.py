#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HẠ TẦNG DÙNG CHUNG của HỆ QUẢN LÝ CHẤT LƯỢNG NGHIÊN CỨU (QMS — 30/11/2026).

Bác sĩ giao (30/11/2026, nguyên văn): «Xây dựng CAPA, Locking, Audit Trail, Risk Management và Knowledge Base giúp hệ
thống nghiên cứu y khoa tự động, chuẩn hóa và có khả năng kiểm soát chất lượng.»

Năm cấu phần — mỗi cấu phần một công cụ, cùng ghi vào MỘT nhật ký kiểm toán chuỗi băm:
  • `vet_kiem_toan.py`  — Audit Trail: sổ sự kiện chất lượng append-only, mỗi dòng mang băm dòng trước.
  • `capa.py`           — CAPA: vấn đề → nguyên nhân gốc → khắc phục tại NGUỒN → phòng tái diễn bằng chốt máy →
                          đánh giá hiệu lực bằng chạy lại → bài học. Đóng được chỉ khi đủ từng bước.
  • `so_khoa.py`        — Locking: chụp dấu vân tay nội dung từng cổng ĐÃ KHOÁ; nội dung đổi mà không có CAPA mở
                          khoá ⇒ «KHOÁ BỊ PHÁ».
  • `so_rui_ro.py`      — Risk Management: chấm sổ rủi ro G1 của đề tài (xác suất × tác động) + sổ rủi ro của chính hệ.
  • `kho_tri_thuc.py`   — Knowledge Base: tra bài học từ CAPA đã đóng, biên bản hội đồng, nhật ký sự cố.
  • `he_chat_luong.py`  — một lệnh xem cả năm cấu phần.

Phạm vi lưu: đề tài ⇒ `exports/<mã>/qms/`; hệ thống (lỗi công cụ/agent/doctrine) ⇒ `<repo>/qms/`.
Căn cứ chuẩn: ICH E6(R3) 2025 (quản lý chất lượng dựa trên rủi ro, quản trị dữ liệu, CAPA khi sai lệch quan trọng) ·
ICH Q9(R1) 2023 (quản lý rủi ro chất lượng) · ICH Q10 2008 (CAPA, quản lý thay đổi, quản lý tri thức) · ISO 9001:2015
§6.1, §7.1.6, §10.2 · 21 CFR Part 11 §11.10(e) và EU GMP Annex 11 §9 (vết kiểm toán) · ALCOA+.
Cần bác sĩ kiểm chứng — công cụ hỗ trợ, không thay quyết định của người có thẩm quyền.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, List, Optional

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import placeholder_contract as PC  # noqa: E402

THU_MUC_QMS = "qms"
CONG = tuple(f"G{i}" for i in range(11))
_MA_DE_TAI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
# Mã tham chiếu của người/vai — KHÔNG phải họ tên, email hay số điện thoại.
_MA_THAM_CHIEU = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
VAI = ("he_thong", "agent", "bac_si", "PI", "IRB", "STATISTICIAN", "DATA_MANAGER", "INDEPENDENT_PEER_REVIEWER")


def ep_utf8() -> None:
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def bay_gio() -> str:
    """Thời điểm UTC dạng ISO (giây). Thứ tự sự kiện lấy theo SỐ THỨ TỰ trong chuỗi, không theo đồng hồ (Mac/Windows
    lệch đồng hồ — xem bài học «đồng hồ Windows 15 ms»)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hom_nay() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def json_chuan(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def bam(obj: Any) -> str:
    """SHA-256 (hex đủ 64 ký tự) của JSON chuẩn tắc."""
    return hashlib.sha256(json_chuan(obj).encode("utf-8")).hexdigest()


def bam_tep(p: Path) -> Optional[str]:
    try:
        return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    except OSError:
        return None


def ma_de_tai_hop_le(study: Optional[str]) -> bool:
    return bool(study) and bool(_MA_DE_TAI.match(str(study))) and ".." not in str(study)


def thu_muc_qms(study: Optional[str], repo: Path = BASE) -> Path:
    """`exports/<mã>/qms` cho đề tài; `<repo>/qms` cho phạm vi hệ thống (study=None)."""
    if study is None:
        return Path(repo) / THU_MUC_QMS
    if not ma_de_tai_hop_le(study):
        raise ValueError(f"mã đề tài không hợp lệ: {study!r}")
    return Path(repo) / "exports" / study / THU_MUC_QMS


def thu_muc_de_tai(study: str, repo: Path = BASE) -> Path:
    if not ma_de_tai_hop_le(study):
        raise ValueError(f"mã đề tài không hợp lệ: {study!r}")
    return Path(repo) / "exports" / study


def kiem_tac_nhan(tn: Any) -> List[str]:
    """Tác nhân = {vai, ma}: vai thuộc VAI, ma là MÃ THAM CHIẾU (không email/số điện thoại/họ tên có dấu cách)."""
    if not isinstance(tn, dict):
        return ["tác nhân phải là {vai, ma}"]
    loi = []
    if tn.get("vai") not in VAI:
        loi.append(f"vai tác nhân phải thuộc {VAI}")
    ma = str(tn.get("ma") or "")
    if not _MA_THAM_CHIEU.match(ma) or "@" in ma:
        loi.append("mã tác nhân phải là mã tham chiếu (chữ/số . _ : -, ≤ 64 ký tự) — không email, không họ tên")
    return loi


# Băm do máy sinh (SHA-256 hex) có thể chứa ≥ 12 chữ số liền nhau ⇒ bộ dò PII nhận nhầm là số căn cước và chặn ghi
# NGẪU NHIÊN tuỳ dấu thời gian (lỗi thật, bắt được 30/11/2026 khi chạy lại bộ test). Sửa tại nguồn: token hex ≥ 16 ký
# tự CÓ chữ a–f (dạng băm máy sinh) được che thành «<băm>» trước khi dò. Số thuần chữ số (căn cước, BHYT…) KHÔNG bị
# che — vẫn bị bắt; số thuần ≥ 16 chữ số vốn không khớp mẫu căn cước 12 số (đã đo).
_TOKEN_BAM = re.compile(r"\b(?=[0-9a-f]*[a-f])[0-9a-f]{16,}\b")


def _van_ban(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return _TOKEN_BAM.sub("<băm>", v)
    if isinstance(v, dict):
        return " ".join(_van_ban(x) for x in v.values())
    if isinstance(v, (list, tuple)):
        return " ".join(_van_ban(x) for x in v)
    return str(v)


def quet_pii(*phan: Any) -> List[str]:
    """Quét định danh NGƯỜI BỆNH trên văn bản tự do (chế độ hồ sơ của `pii_van_ban`: ngày tháng và liên hệ của nghiên
    cứu viên hợp lệ; bắt số căn cước, thẻ BHYT, «ngày sinh» + ngày, nhãn tên bệnh nhân + tên)."""
    import pii_van_ban as PII  # noqa: PLC0415

    ph = PII.quet_pii_van_ban(" ".join(_van_ban(p) for p in phan), che_do=PII.HO_SO)
    return [f"{x.loai}: {x.mau_che}" for x in ph]


def doc_json(p: Path) -> Any:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def ghi_json(p: Path, obj: Any) -> None:
    """Ghi nguyên tử (tệp tạm cùng thư mục rồi thay) — không để tệp nửa vời khi máy tắt giữa chừng."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tam = tempfile.mkstemp(prefix=f".{p.name}.", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write("\n")
        os.replace(tam, p)
    except BaseException:
        try:
            os.unlink(tam)
        except OSError:
            pass
        raise


def co_noi_dung(v: Any) -> bool:
    if v is None:
        return False
    if isinstance(v, str):
        return bool(PC.chu_sach(v).strip())
    if isinstance(v, (list, tuple, dict)):
        return len(v) > 0
    return True


def lenh_python(lenh: Iterable[str]) -> List[str]:
    """«python3 …»/«python …» ⇒ đúng trình thông dịch đang chạy (Mac/Windows)."""
    ds = list(lenh)
    if ds and ds[0] in ("python3", "python", "py"):
        ds[0] = sys.executable
    return ds
