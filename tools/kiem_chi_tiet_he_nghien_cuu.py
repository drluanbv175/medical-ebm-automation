#!/usr/bin/env python3
"""Kiểm CHI TIẾT hệ nghiên cứu — từng bước · từng cổng · toàn tài liệu của MỘT đề tài.

★ VÌ SAO TỒN TẠI (02/09/2026 — thi công theo Prompt bác sĩ duyệt, repo gốc
`audit/09-prompt-kiem-chi-tiet-he-nghien-cuu_2026-09-02.md`).
Trước công cụ này, muốn trả lời «hệ đã tự động và đúng chuẩn ở TỪNG cổng chưa»
phải chạy tay ≥7 công cụ rời rạc (audit_research_gates · study_readiness ·
run_pipeline --check-only · 11 gN_quality_gate · canary · verify_exports_integrity
· xuat_docx_chuan) rồi tự ghép trong đầu — mỗi lần ghép là một lần bỏ sót một
trục (họ BH41: công cụ không ai gọi thì với dây chuyền hằng ngày nó không tồn
tại). Đó là nguồn của chuỗi «đã hoàn thiện» → «kiểm lại thì chưa» lặp nhiều lần.

Công cụ này CHỈ ĐO và BÁO, theo NĂM TRỤC cho mỗi cổng G0-G10 + một nhóm HỆ THỐNG:
  ① TỰ ĐỘNG      script cổng · quality gate có CLI · dây nối approve_gate · checkpoint · độ tươi
  ② CHUẨN        hợp đồng chất lượng chấm SỐNG (write=False) · tiêu chí tự động · chuẩn báo cáo
  ③ TÀI LIỆU     artifact bắt buộc · 5 luật liêm chính (verify_exports_integrity) · ô chưa điền
                 (nhãn [CẦN… + ô mẫu khuôn sinh + xác nhận thủ công — placeholder_contract, 03/10/2026)
  ④ TRÌNH BÀY    .docx: Times New Roman · cỡ 13/11 · 0 ký tự trang trí · không cũ hơn .md
  ⑤ ĐIỂM DỪNG NGƯỜI  sổ cái ký thật của cổng cứng: chưa ký / đã ký / THU HỒI / bị sửa
Nó KHÔNG viết lại phép đo nào đã có — chỉ GHÉP các nguồn sự thật sẵn có (hai bản
đo là nguồn trôi dạt).

LUẬT MÀU (BH08 — «không biết» KHÔNG phải «có vấn đề»):
  🟢 đạt · 🟡 chờ người thật / chưa tới lượt (KHÔNG phải lỗi; ghi rõ AI + LỆNH nào đóng)
  🔴 lỗi máy-sửa-được hoặc fail-closed bị hở · ⚪ không đo được ở máy này (thiếu nguyên liệu).
Mã thoát: 0 = không 🔴 và không 🟡 · 1 = có 🟡 · 2 = có 🔴 · 3 = công cụ chết.
Không chỉ số gộp nào được trình bày thay kết luận toàn bộ (BH32): bảng điểm liệt kê
TỪNG cổng × TỪNG trục.

KHÔNG ghi decision/gradeLevel · KHÔNG ký · KHÔNG sinh lại artifact · KHÔNG qua mạng.

Dùng:
    python3 tools/kiem_chi_tiet_he_nghien_cuu.py --study <mã> [--no-write] [--khong-canary]
Ra: bảng điểm terminal + exports/<mã>/KIEM_CHI_TIET_report.{json,md} (trừ --no-write).
    Báo cáo là kết quả ĐO, KHÔNG track git (03/10/2026, B6: bản track cũ 12/09 lệch hiện trạng và mỗi lần đo làm
    bẩn cây; `/exports/` vốn bị ignore — tệp chỉ còn trên đĩa/OneDrive).
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(BASE))

import audit_research_gates as ARG  # noqa: E402
import chuan_trinh_bay as CTB  # noqa: E402
import cong_song as CS  # noqa: E402
import gate_contract as GC  # noqa: E402
import list_studies as LS  # noqa: E402
import pipeline_freshness as PF  # noqa: E402
import placeholder_contract as PC  # noqa: E402
import skill_standards as SS  # noqa: E402
import verify_exports_integrity as VEI  # noqa: E402

XANH, VANG, DO, TRANG = "🟢", "🟡", "🔴", "⚪"
CONG = [f"G{i}" for i in range(11)]
# Cổng cứng rút từ gate_contract (nguồn sự thật duy nhất) — không viết cứng (soát 04/10/2026: ba công cụ khác viết
# cứng 3–4 cổng và lệch nhau).
CONG_CUNG = tuple(g for g in CONG if g in GC._GATE_REQUIRED_STAKEHOLDERS)
SCRIPT_CONG = {g: (f"run_{g.lower()}_auto.py" if g != "G10" else "run_g10_assemble.py") for g in CONG}
# Artifact mà chữ ký cổng cứng ràng buộc vào (đúng thứ approve_gate --artifact nhận)
ARTIFACT_KY = {
    "G2": "G2_A3_ETHICS_PACKAGE_{s}.md",
    "G4": "G4_A5_SAP_FINAL_{s}.md",
    "G5": "G5_checkpoint.json",
    "G8": "G8_A9_PRESUBMISSION_{s}.md",
    "G9": "G9_checkpoint.json",
    "G10": "G10_checkpoint.json",
}
# Điều kiện để một cổng CHẠY MÁY được: cp:X = X đã có checkpoint · ky:X = X đã ký thật.
# G6 đòi CẢ BA — không chỉ G5: _check_sap_db_locked() trong run_g6_auto.py (chốt
# fail-closed THẬT trước khi chạy hồi quy trên dữ liệu đã khóa) tự SystemExit
# ngay nếu G2 (IRB) chưa ledger_approved, hoặc G4 (SAP)/G5 (khóa DB) chưa đủ cả
# hai. Trước bản vá, TIEN_DE["G6"] chỉ khai "ky:G5" nên trang_thai_chuoi() có
# thể trả 🔴 "mọi tiền đề đã đủ — máy làm được" ngay cả khi G2 CHƯA ký — một
# tín hiệu "sẵn sàng chạy" giả, vì chạy run_g6_auto.py thật lúc đó sẽ chết ngay
# ở dòng "DUNG: G2 (phe duyet dao duc/IRB) chua xac nhan LOCKED...".
TIEN_DE = {
    "G0": [], "G1": ["cp:G0"], "G2": ["cp:G1"], "G3": ["cp:G1"], "G4": ["cp:G3"],
    "G5": ["ky:G4"], "G6": ["ky:G2", "ky:G4", "ky:G5"], "G7": ["cp:G6"], "G8": ["cp:G7"],
    "G9": ["cp:G7"], "G10": ["ky:G8", "ky:G9"],
}
# Tài liệu NỘP do agent/bác sĩ soạn (ngoài artifact cổng) — bắt buộc có bản .docx
TAI_LIEU_NOP_PREFIX = ("DE_CUONG_THONG_NHAT_", "De-cuong_", "Bai-bao-giao-thuc_")
# Bản sao lưu bộ sinh ghi trước khi đè (run_g0_auto, g9_quality_gate: «<tên>.bak-YYYYMMDD-HHMMSS.md/.docx») — không
# phải artifact, không đòi bản Word, không soi chuẩn trình bày (12/11/2026: BTM báo đỏ 2 bản .bak của G0_A1).
_RE_BAN_SAO_LUU = re.compile(r"\.bak-\d{8}-\d{6}\.(?:md|docx)$")


def la_ban_sao_luu(p: Path) -> bool:
    return bool(_RE_BAN_SAO_LUU.search(p.name))


def docx_mang_dau_cong(gate: str, p: Path) -> bool:
    """Tên tệp tự nhận là sản phẩm của cổng: tiền tố «G<n>_» — riêng G10 còn gồm tài liệu gói nộp (TAI_LIEU_NOP_PREFIX).

    12/11/2026: docx_theo_cong() xếp MỌI .docx không tiền tố cổng vào G10 (để vẫn được soi chuẩn trình bày), nên tài
    liệu làm việc của đề tài (SOP trích hồ sơ, phiếu thu thập, kế hoạch hoàn thiện — BTM) bị luật «docx trên đĩa dù
    cổng CHƯA TỪNG chạy» báo đỏ như thể G10 đã sinh. Luật đó nhắm tài liệu ĐỌC NHẦM được là đầu ra của cổng."""
    if re.match(rf"^{gate}[_a-z]", p.name):
        return True
    return gate == "G10" and p.name.startswith(TAI_LIEU_NOP_PREFIX)
MAU_ARTIFACT_CONG = re.compile(r"^G\d{1,2}_A\d{1,2}[a-z]?_")
# 06/12/2026: danh sách tay `BO_SINH_DOCX` (11 bộ sinh, đo 01/09/2026) đã bỏ — đo AST ngày 06/12 thấy 19 điểm lưu Word
# nằm NGOÀI danh sách và đi vòng cửa ra. Trục S4 nay dò tự động bằng `kiem_trinh_bay_nghien_cuu.do_phu_ma()`.
FONT_MA = {"Consolas", "Courier New"}
# Marker CŨ của con số 🟡 trục ③ — giữ để đối chiếu: mọi «[CẦN» vẫn được họ NHAN đếm (NHAN không phân biệt hoa/thường).
SO_TAG_CAN = re.compile(r"\[CẦN")
# 03/10/2026 — hợp đồng ô trống chung `placeholder_contract`: con số 🟡 «còn ô chưa điền» trước đây CHỈ đếm «[CẦN»
# (phân biệt hoa/thường) nên mù với «[TO BE COMPLETED]», «[Cần…]» chữ thường, «[đơn vị]», «thuốc/can thiệp X»,
# «[XÁC NHẬN THỦ CÔNG NGOÀI HỆ THỐNG]»… Nay đếm ba họ «có chữ». Họ TRONG («___», «……») chỉ in để THAM KHẢO — bảng
# trống dự kiến và dòng ký/ngày là ô hợp lệ. Mức vẫn là 🟡 (việc người thật), KHÔNG nâng 🔴 (không sinh đỏ giả).
HO_O_CHUA_DIEN = (PC.NHAN, PC.MAU_CHUNG, PC.THU_CONG)


@dataclass
class Muc:
    """Một dòng của bảng điểm."""

    cong: str          # G0..G10 hoặc HỆ / HỒ-SƠ
    truc: str          # ①..⑤ hoặc S
    muc: str           # 🟢 🟡 🔴 ⚪
    nhan: str
    bang_chung: str
    hanh_dong: str = ""
    may_sua: bool = False


# ─────────────────────────────────────────────────────────────────────────────
# Tiện ích đọc hồ sơ
# ─────────────────────────────────────────────────────────────────────────────

def _doc_json(p: Path) -> dict[str, Any]:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def dem_o_theo_ho(text: str) -> dict[str, int]:
    """Số ô còn trống theo từng họ (NHAN · MAU_CHUNG · THU_CONG · TRONG) — `PC.tom_tat`, chỉ để hiển thị."""
    return PC.tom_tat(text, ho=HO_O_CHUA_DIEN + (PC.TRONG,))


def dem_tag_can(text: str) -> int:
    """Số ô CHƯA ĐIỀN cho con số 🟡 trục ③: tổng ba họ HO_O_CHUA_DIEN (không gồm TRONG).

    Tên hàm giữ nguyên cho bên gọi cũ; mọi «[CẦN» mà bản cũ đếm vẫn nằm trong họ NHAN nên con số không bao giờ nhỏ
    hơn bản cũ."""
    return sum(PC.tom_tat(text, ho=HO_O_CHUA_DIEN).values())


def _rut_gon(s: str, n: int = 110) -> str:
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


# ─────────────────────────────────────────────────────────────────────────────
# ② Phân loại kết quả quality gate (chung cho 11 khuôn báo cáo)
# ─────────────────────────────────────────────────────────────────────────────

_TRANG_THAI_XANH = ("PASS_", "LOCKED", "CONFIRMED", "RECORDED", "APPROVED")
_TIEU_CHI_DO = {"FAIL", "BLOCK", "BLOCKED", "MISSING", "ERROR"}
_TIEU_CHI_VANG = {"REVIEW", "PENDING", "WARN", "WARNING", "DRAFT", "NEEDS_HUMAN", "SKIP"}


def mau_trang_thai(status: str | None) -> str:
    """Trạng thái hợp đồng → màu. BLOCKED là đỏ CHỈ khi cổng đã chạy (caller quyết)."""
    if not status:
        return TRANG
    s = str(status).upper()
    if s == "BLOCKED":
        return DO
    if any(k in s for k in _TRANG_THAI_XANH):
        return XANH
    return VANG


def phan_loai_tieu_chi(report: dict[str, Any]) -> dict[str, list[str]]:
    """Gom tiêu chí của mọi khuôn báo cáo về 4 nhóm: auto_do · auto_vang · nguoi_vang · nguoi_do.

    Khuôn A (G0-G5, G7-G10): danh sách dict {id, status} dưới các khoá *_criteria.
    Khuôn B (G6): "checks" [{id, pass, blocking}].
    Tiêu chí HUMAN FAIL vẫn xếp VÀNG: đó là quyết định người thật còn treo, không phải lỗi máy.
    """
    out: dict[str, list[str]] = {"auto_do": [], "auto_vang": [], "nguoi_vang": [], "nguoi_do": []}
    for key, val in report.items():
        if not isinstance(val, list):
            continue
        for it in val:
            if not isinstance(it, dict) or "id" not in it:
                continue
            tid = str(it["id"])
            la_nguoi = "HUMAN" in tid.upper() or "APPROVAL" in key.upper()
            if "pass" in it and "status" not in it:  # khuôn G6
                ok = it.get("pass")
                if ok is True:
                    continue
                mau = DO if (ok is False and it.get("blocking")) else VANG
            else:
                st = str(it.get("status", "")).upper()
                if st in _TIEU_CHI_DO:
                    mau = DO
                elif st in _TIEU_CHI_VANG or not st:
                    mau = VANG
                else:
                    continue  # PASS/OK/N-A
            if la_nguoi:
                out["nguoi_do" if mau == DO else "nguoi_vang"].append(tid)
            else:
                out["auto_do" if mau == DO else "auto_vang"].append(tid)
    return out


def _cham_song(gate: str, study: str, out_dir: Path) -> tuple[dict[str, Any] | None, str]:
    """Chấm SỐNG qua cong_song.trang_thai_song — chính gN_quality_gate.evaluate_study(write=False), không ghi gì.

    SỬA 06/10/2026 (soát từng cổng — NGANG, G1-10): bản cũ đọc BÁO CÁO ĐÃ LƯU cho G1 («không có hàm chấm độc lập» — G1
    nay đã có evaluate_study) và rơi về bản lưu khi bộ chấm thoát SystemExit — đúng lỗi «tin bản lưu» (CHUNG-A). Nay một
    định nghĩa chấm sống chung với G2–G10 (repo_root suy từ out_dir như cũ). Không đo được (bộ chấm hỏng/thoát/vòng lặp)
    ⇒ (None, 'chết: …') để caller xếp ĐỎ (fail-closed, họ BH27) chứ không im lặng.
    """
    song = CS.trang_thai_song(gate, study, out_dir, repo_root=out_dir.parent.parent)
    if song.get("nguon") == CS.NGUON_SONG and isinstance(song.get("bao_cao"), dict):
        return song["bao_cao"], "chấm sống"
    if song.get("nguon") == CS.NGUON_LUU:
        return {"status": song.get("status")}, f"bản LƯU (kém tin cậy) — {song.get('ly_do')}"
    return None, f"chết: {song.get('ly_do')}"


# ─────────────────────────────────────────────────────────────────────────────
# ③ Tài liệu .md — 5 luật liêm chính (dùng lại verify_exports_integrity)
# ─────────────────────────────────────────────────────────────────────────────

def kiem_md(p: Path) -> dict[str, Any]:
    rep = VEI.Report()
    VEI.check_file(p, rep)
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        text = ""
    return {
        "file": p.name,
        "chan": [f"{f.code}@{f.line}" for f in rep.blocking],
        "canh_bao": [f"{f.code}@{f.line}" for f in rep.warnings],
        # «so_can» = số ô CHƯA ĐIỀN theo ba họ có chữ (tên khoá giữ cho JSON cũ); «o_trong_theo_ho» kể chi tiết,
        # gồm cả họ TRONG chỉ để tham khảo.
        "so_can": dem_tag_can(text),
        "o_trong_theo_ho": dem_o_theo_ho(text),
        "co_disclaimer": bool(VEI._DISCLAIMER.search(text)) if text else False,
    }


# ─────────────────────────────────────────────────────────────────────────────
# ④ Trình bày .docx
# ─────────────────────────────────────────────────────────────────────────────

def _ky_tu_la(text: str) -> int:
    return CTB.dem_ky_tu_trang_tri(text)


def kiem_docx(p: Path, co_than_cho_phep: set[int] | None = None) -> dict[str, Any]:
    """Đo một .docx: font ưu thế · cỡ thân bài ưu thế · cỡ bảng ưu thế · ký tự trang trí.

    Font/cỡ đếm theo SỐ KÝ TỰ (run rỗng không tính) — một run tiêu đề 14pt không được
    kéo đổi kết luận về thân bài. Run không khai font/cỡ → thừa kế style Normal.
    """
    try:
        from docx import Document
    except ImportError:
        return {"file": p.name, "khong_do_duoc": "thiếu python-docx"}
    doc = Document(p)
    normal = doc.styles["Normal"].font
    font_normal = normal.name
    co_normal = normal.size.pt if normal.size else None
    fonts: Counter[str] = Counter()
    co_than: Counter[float] = Counter()
    co_bang: Counter[float] = Counter()
    la = 0

    def _quet(paras: Any, bang: bool) -> None:
        nonlocal la
        for para in paras:
            la += _ky_tu_la(para.text)
            for r in para.runs:
                n = len(r.text.strip())
                if not n:
                    continue
                fonts[r.font.name or font_normal or "?"] += n
                co = r.font.size.pt if r.font.size else co_normal
                if co is not None:
                    (co_bang if bang else co_than)[float(co)] += n

    _quet(doc.paragraphs, False)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                _quet(cell.paragraphs, True)
    tong = sum(fonts.values()) or 1
    font_uu_the = fonts.most_common(1)[0][0] if fonts else (font_normal or "?")
    font_la = {f: n for f, n in fonts.items() if f != CTB.FONT_CHUAN and f not in FONT_MA}
    ti_le_ma = sum(n for f, n in fonts.items() if f in FONT_MA) / tong
    return {
        "file": p.name,
        "font_uu_the": font_uu_the,
        "font_la": font_la,
        "ti_le_font_ma": round(ti_le_ma, 3),
        "co_than_uu_the": co_than.most_common(1)[0][0] if co_than else co_normal,
        "co_bang_uu_the": co_bang.most_common(1)[0][0] if co_bang else None,
        "ky_tu_la": la,
        "font_normal": font_normal,
    }


def _co_than_cho_phep(md_name: str, md: Optional[Path] = None) -> set[int]:
    """Cỡ thân bài chấp nhận: chuẩn 13; bản thảo G7 còn được theo hồ sơ tạp chí (md2docx_vn); đề cương nộp theo khuôn
    hướng dẫn chung BVQY175 (`.md` có «# CHƯƠNG 1.», 21/11/2026 — bác sĩ chọn 14pt, giãn 1,5 theo mẫu) được 14pt."""
    cho = {int(CTB.CO_CHU_CHUAN)}
    if md_name.startswith("DE_CUONG_NOP_HOI_DONG_") and md is not None:
        try:
            khuon = re.search(r"^# CHƯƠNG 1\.", md.read_text(encoding="utf-8"), re.M) is not None
        except (OSError, UnicodeDecodeError):
            khuon = False
        if khuon:
            import md2docx_vn as M2D  # noqa: PLC0415

            cho.add(int(M2D.HO_SO_KHUON_BVQY175["body_pt"]))
    if md_name.startswith("G7_A8_"):
        try:
            import md2docx_vn as M2D
            for prof in M2D.JOURNAL_PROFILES.values():
                if isinstance(prof, dict) and prof.get("body_pt"):
                    cho.add(int(prof["body_pt"]))
        except Exception:  # noqa: BLE001 — không có hồ sơ thì giữ chuẩn
            pass
    return cho


def docx_theo_cong(out_dir: Path) -> dict[str, list[Path]]:
    """MỌI .docx trong thư mục đề tài, gom theo cổng theo tiền tố tên file.

    ★ ĐIỂM MÙ ĐÃ ĐO 02/09/2026 (chính công cụ này, vòng rà thứ hai): bản đầu chỉ
    soi .docx CÓ .md đi kèm, nên 4 bản trong đề tài thật C1a — G6a_ANALYSIS,
    G6b_INTERPRETATION, G6d_CLINICAL-GUIDELINE, G9_READINESS, do
    gen_research_docx sinh THẲNG từ checkpoint chứ không qua .md — chưa từng bị
    kiểm một lần nào; đo lại thì 3/4 còn thân bài 11pt và ký tự trang trí. Đúng
    họ lỗi mà công cụ này sinh ra để bắt: cổng vẫn chạy, vẫn in kết quả hợp lệ,
    nhưng thứ cần kiểm thì không bao giờ được kiểm.

    Tên không mang tiền tố cổng (DE_CUONG_THONG_NHAT, De-cuong, Bai-bao-giao-thuc)
    xếp vào G10 — chúng là tài liệu của gói nộp.
    """
    theo: dict[str, list[Path]] = {}
    for p in sorted(out_dir.glob("*.docx")):
        if la_ban_sao_luu(p):
            continue
        m = re.match(r"^G(\d{1,2})[_a-z]", p.name)
        gate = f"G{m.group(1)}" if m and f"G{m.group(1)}" in CONG else "G10"
        theo.setdefault(gate, []).append(p)
    return theo


def danh_gia_docx(md: Optional[Path], docx: Path) -> list[tuple[str, str, str, bool]]:
    """→ danh sách (màu, nhãn, bằng chứng, máy_sửa) cho một bản .docx.

    md=None nghĩa là bản MỒ CÔI (không có .md nguồn — do bộ sinh dựng thẳng từ
    checkpoint). Vẫn kiểm đủ chuẩn trình bày; chỉ khác ở cách sửa: phải chạy
    lại bộ sinh của cổng, không dùng được xuat_docx_chuan --file (cần .md).
    """
    out: list[tuple[str, str, str, bool]] = []
    if not docx.exists():
        ten = md.name if md else docx.name
        return [(DO, f"{ten}: THIẾU bản .docx", "chưa render", True)]
    d = kiem_docx(docx)
    if d.get("khong_do_duoc"):
        return [(TRANG, f"{docx.name}: không đo được", d["khong_do_duoc"], False)]
    loi: list[str] = []
    if d["font_uu_the"] != CTB.FONT_CHUAN:
        loi.append(f"font ưu thế «{d['font_uu_the']}»")
    if d["font_la"]:
        loi.append("font lạ " + ", ".join(f"{k}({v})" for k, v in list(d["font_la"].items())[:3]))
    if d["ti_le_font_ma"] > 0.10:
        loi.append(f"font đơn cách chiếm {d['ti_le_font_ma']:.0%} (>10%)")
    cho = _co_than_cho_phep((md or docx).name, md or docx.with_suffix(".md"))
    if d["co_than_uu_the"] is not None and int(d["co_than_uu_the"]) not in cho:
        loi.append(f"cỡ thân bài {d['co_than_uu_the']:g}pt (chuẩn {sorted(cho)})")
    if d["co_bang_uu_the"] is not None and int(d["co_bang_uu_the"]) not in {int(CTB.CO_CHU_BANG), *cho}:
        loi.append(f"cỡ bảng {d['co_bang_uu_the']:g}pt (chuẩn {CTB.CO_CHU_BANG})")
    if d["ky_tu_la"]:
        loi.append(f"{d['ky_tu_la']} ký tự trang trí")
    if loi:
        out.append((DO, f"{docx.name}: sai chuẩn trình bày", "; ".join(loi), True))
    else:
        out.append((XANH, f"{docx.name}: {d['font_uu_the']} {d['co_than_uu_the']:g}pt"
                    + (f"/bảng {d['co_bang_uu_the']:g}pt" if d["co_bang_uu_the"] else ""),
                    "0 ký tự trang trí", False))
    if md is None:
        return out
    try:
        if docx.stat().st_mtime + 2 < md.stat().st_mtime:
            out.append((VANG, f"{docx.name}: bản in CŨ HƠN nội dung .md", "mtime docx < md", True))
    except OSError:
        pass
    return out


# ─────────────────────────────────────────────────────────────────────────────
# ⑤ Điểm dừng người — sổ cái
# ─────────────────────────────────────────────────────────────────────────────

_LY_DO_DO = ("THU HỒI", "REVOKED", "BỊ SỬA", "TAMPER", "KHÔNG KHỚP", "ĐÃ ĐỔI", "HỎNG", "DỊ DẠNG", "CHUỖI")
# 20/11/2026 (kiểm toàn hệ nghiên cứu): artifact được dựng lại SAU khi người duyệt ký (sổ cái và niêm phong vẫn
# nguyên vẹn — gate_contract.gate_block_reason trả «NỘI DUNG ĐÃ ĐỔI SAU KHI DUYỆT») là việc NGƯỜI rà bản mới rồi
# ký lại, không phải sổ cái bất thường. Trước đây chữ «ĐÃ ĐỔI» làm nó thành 🔴 kèm lời khuyên «điều tra sổ cái, ký
# lại trên máy hiện tại» (C1a G10 sau khi lắp lại 20/11) — sai việc, sai người. Cổng vẫn chặn như cũ.
_LY_DO_KY_LAI = "NỘI DUNG ĐÃ ĐỔI SAU KHI DUYỆT"


def da_ky(gate: str, study: str, out_dir: Path) -> tuple[bool, str | None]:
    art = out_dir / ARTIFACT_KY[gate].format(s=study)
    if not art.exists():
        return False, None
    # SỬA 2026-09-04 (Workflow đối kháng đa-agent vòng 2, HIGH): trước đây
    # repo_root=BASE cố định (repo THẬT) — trục ⑤ (điểm dừng người) là hàm DUY
    # NHẤT tính "đã ký" cho cả 6 cổng cứng, nên khi --exports-root trỏ ra thư mục
    # khác, sổ cái được đọc luôn là BASE/exports/<study>/approval_ledger.json
    # (dữ liệu SẢN XUẤT thật) thay vì sổ cái nằm cạnh artifact trong out_dir đang
    # được kiểm — một đề tài fixture đã ký thật vẫn báo "chưa ai duyệt". Suy
    # repo_root từ out_dir, cùng khuôn đã dùng cho _cham_song().
    repo_root = out_dir.parent.parent
    try:
        if GC.ledger_approved(gate, study, art, repo_root=repo_root):
            return True, GC.approving_signature_scope(gate, study, repo_root=repo_root)
        return False, GC.gate_block_reason(gate, study, art, repo_root=repo_root) or "chưa ai duyệt"
    except Exception as e:  # noqa: BLE001 — sổ cái dị dạng phải hiện ra
        return False, f"sổ cái dị dạng: {type(e).__name__}"


def mau_ly_do_ky(ly_do: str | None) -> str:
    if ly_do is None:
        return VANG
    u = ly_do.upper()
    if u.startswith(_LY_DO_KY_LAI):
        return VANG
    return DO if any(k in u for k in _LY_DO_DO) else VANG


# ─────────────────────────────────────────────────────────────────────────────
# ① Chuỗi cổng — cổng chưa chạy là «chờ người» hay «máy chạy được mà chưa chạy»?
# ─────────────────────────────────────────────────────────────────────────────

# Mã lý do chặn mà chỉ NGƯỜI/đời thực gỡ được (gate_contract.REASON_*). Thiếu cỡ mẫu ở G4, biên nhận trích dẫn và độ
# sẵn sàng phát hành vẫn là việc máy làm được khi tiền đề đủ ⇒ giữ đỏ.
LY_DO_CHO_NGUOI = frozenset({
    GC.REASON_MISSING_PICO, GC.REASON_MISSING_PUBMED, GC.REASON_MISSING_EFFECT_SIZE, GC.REASON_MISSING_IRB,
    GC.REASON_MISSING_SAP_LOCK, GC.REASON_MISSING_DATA, GC.REASON_MISSING_INTEGRITY, GC.REASON_MISSING_PEER_REVIEW,
    GC.REASON_MISSING_RELEASE_APPROVAL, GC.REASON_MANUSCRIPT_CHANGED_AFTER_PEER_REVIEW,
})


def trang_thai_chuoi(gate: str, cps: dict[str, dict[str, Any]], ky: dict[str, bool]) -> tuple[str, str]:
    """→ (màu, lý do) cho cổng CHƯA có checkpoint."""
    for dk in TIEN_DE[gate]:
        loai, x = dk.split(":")
        if loai == "ky" and not ky.get(x):
            vai = GC.required_reviewer_role_hint(x) if hasattr(GC, "required_reviewer_role_hint") else x
            return VANG, f"chờ ký thật cổng {x} ({vai}) — approve_gate.py --gate {x}"
        if loai == "cp" and x not in cps:
            _, ly_x = trang_thai_chuoi(x, cps, ky)
            # Chỉ cổng ĐẦU chuỗi mới đỏ; cổng sau nó chờ theo chuỗi (một bức tường đỏ dạy người ta bỏ qua — BH08)
            return VANG, f"chờ {x} chạy trước → {ly_x}"
    return DO, "mọi tiền đề đã đủ mà cổng CHƯA chạy — máy làm được"


# ─────────────────────────────────────────────────────────────────────────────
# Nhóm HỆ THỐNG
# ─────────────────────────────────────────────────────────────────────────────

def kiem_he_thong(canary: bool) -> list[Muc]:
    m: list[Muc] = []
    # S1 script cổng biên dịch được (compile() không ghi __pycache__)
    hong: list[str] = []
    for g, f in SCRIPT_CONG.items():
        p = TOOLS / f
        if not p.exists():
            hong.append(f"{g}: thiếu {f}")
            continue
        try:
            compile(p.read_text(encoding="utf-8"), str(p), "exec")
        except SyntaxError as e:
            hong.append(f"{g}: {f} SyntaxError dòng {e.lineno}")
    for f in ("approve_gate.py", "gate_contract.py"):
        try:
            compile((TOOLS / f).read_text(encoding="utf-8"), f, "exec")
        except (OSError, SyntaxError) as e:
            hong.append(f"{f}: {type(e).__name__}")
    m.append(Muc("HỆ", "S", DO if hong else XANH, "11/11 script cổng + approve_gate + gate_contract biên dịch",
                 "; ".join(hong) if hong else "13/13 biên dịch sạch", "sửa cú pháp" if hong else "", bool(hong)))
    # S2 quality gate có CLI
    thieu = [g for g in CONG if not (TOOLS / f"{g.lower()}_quality_gate.py").exists()
             or "def main(" not in (TOOLS / f"{g.lower()}_quality_gate.py").read_text(encoding="utf-8")]
    m.append(Muc("HỆ", "S", DO if thieu else XANH, "11/11 gN_quality_gate.py có mặt + có CLI main()",
                 "thiếu: " + ", ".join(thieu) if thieu else "11/11", "", bool(thieu)))
    # S3 dây nối cổng cứng trong approve_gate
    src = (TOOLS / "approve_gate.py").read_text(encoding="utf-8")
    noi = [g for g in CONG_CUNG if re.search(rf"\b{g}Q\.evaluate_study\(", src)]
    thieu_noi = [g for g in CONG_CUNG if g not in noi]
    m.append(Muc("HỆ", "S", DO if thieu_noi else XANH,
                 "approve_gate gọi quality gate của 6 cổng cứng TRƯỚC khi ghi sổ cái",
                 "thiếu dây: " + ", ".join(thieu_noi) if thieu_noi else "G2·G4·G5·G8·G9·G10 đều nối",
                 "nối GxQ.evaluate_study(write=False) trước ledger" if thieu_noi else "", bool(thieu_noi)))
    # S4 luật trình bày ở TẦNG MÃ
    import kiem_trinh_bay_nghien_cuu as KTB  # noqa: PLC0415

    phu = KTB.do_phu_ma(BASE)
    vi_pham: list[str] = []
    tep_sinh = sorted({x["tep"].split("::")[0] for x in phu if x["loai"] in ("docx", "pptx")}
                      | {"tools/run_g7_auto.py", "tools/run_g10_assemble.py"})
    for f in tep_sinh:
        p = BASE / f
        if not p.exists():
            continue
        for i, dong in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\bp\.style\.font\.(name|size)\s*=", dong):
                vi_pham.append(f"{f}:{i}")
    di_vong = [f"{x['tep']}:{x['dong']} {x['ly_do']}" for x in phu if not x["ok"]]
    loi_tb = vi_pham + di_vong
    m.append(Muc("HỆ", "S", DO if loi_tb else XANH,
                 "Không bộ sinh .docx nào gán font qua p.style; MỌI điểm lưu Word/trình chiếu/hình đi qua cửa ra chung "
                 "(dò AST, không danh sách tay)",
                 "; ".join(loi_tb) if loi_tb else f"{len(phu)}/{len(phu)} điểm lưu qua cửa ra, 0 vi phạm p.style",
                 "python3 tools/kiem_trinh_bay_nghien_cuu.py" if loi_tb else "", bool(loi_tb)))
    # S5 fail-closed tĩnh: cổng hạ nguồn tự tra sổ cái thượng nguồn
    yeu_cau = {"run_g5_auto.py": r'ledger_approved\(\s*"G4"', "run_g6_auto.py": r"ledger_approved\(",
               "run_g10_assemble.py": r"ledger_approved\("}
    ho: list[str] = []
    for f, pat in yeu_cau.items():
        if not re.search(pat, (TOOLS / f).read_text(encoding="utf-8")):
            ho.append(f)
    m.append(Muc("HỆ", "S", DO if ho else XANH, "G5/G6/G10 tự tra sổ cái thượng nguồn (fail-closed tĩnh)",
                 "hở: " + ", ".join(ho) if ho else "3/3 tham chiếu ledger_approved", "", bool(ho)))
    # S6 ARTIFACT_MAP
    try:
        import gen_research_docx as GRD
        n_map = len(GRD.ARTIFACT_MAP)
        m.append(Muc("HỆ", "S", XANH if n_map >= 32 else DO, "gen_research_docx.ARTIFACT_MAP ≥ 32 bộ sinh",
                     f"{n_map} khoá", "", n_map < 32))
    except Exception as e:  # noqa: BLE001
        m.append(Muc("HỆ", "S", TRANG, "gen_research_docx.ARTIFACT_MAP", f"không nạp được: {type(e).__name__}"))
    # S7 canary gài lỗi + canary dây nối
    if canary:
        try:
            import thu_dau_cuoi_cong_nghien_cuu as CAN
            with contextlib.redirect_stdout(io.StringIO()):
                r1 = CAN.run_canary()
                r2 = CAN.run_wiring_canary()
            inj = r1.get("injected_results", [])
            bat = sum(1 for x in inj if x.get("caught"))
            w = r2.get("wiring_results", [])
            bat_w = sum(1 for x in w if x.get("caught"))
            ok = (r1.get("exit_code", 1) == 0) and (r2.get("wiring_exit_code", 1) == 0)
            m.append(Muc("HỆ", "S", XANH if ok else DO,
                         "Canary: lỗi gài biết trước bị bắt + approve_gate từ chối đúng (G2/G4/G8)",
                         f"gài {bat}/{len(inj)} bắt được · dây nối {bat_w}/{len(w)}"
                         + ("" if r1.get("clean_baseline_ok", True) else " · nền sạch KHÔNG sạch"),
                         "" if ok else "xem thu_dau_cuoi_cong_nghien_cuu.py", not ok))
        except Exception as e:  # noqa: BLE001
            m.append(Muc("HỆ", "S", DO, "Canary", f"chết: {type(e).__name__}: {_rut_gon(str(e), 80)}", "", True))
    else:
        m.append(Muc("HỆ", "S", TRANG, "Canary", "bỏ qua theo --khong-canary"))
    return m


# ─────────────────────────────────────────────────────────────────────────────
# Từng cổng
# ─────────────────────────────────────────────────────────────────────────────

def kiem_cong(gate: str, study: str, out_dir: Path, cps: dict[str, dict[str, Any]],
              ky: dict[str, bool], tuoi: dict[str, Any],
              docx_cong: dict[str, list[Path]]) -> list[Muc]:
    m: list[Muc] = []
    cp = cps.get(gate)
    da_chay = cp is not None

    # ① TỰ ĐỘNG — checkpoint / guardrail / độ tươi
    if not da_chay:
        mau, ly = trang_thai_chuoi(gate, cps, ky)
        m.append(Muc(gate, "①", mau, "Cổng chưa chạy", ly,
                     f"python3 tools/{SCRIPT_CONG[gate]} --study {study}" if mau == DO else "", mau == DO))
        # ★ ĐO 02/09/2026 (vòng rà 4): C1a có G6a_ANALYSIS/G6b_INTERPRETATION/
        # G6d_CLINICAL-GUIDELINE/G9_READINESS.docx TRÊN ĐĨA dù G6_checkpoint.json
        # và G9_checkpoint.json KHÔNG TỒN TẠI — gen_research_docx.py sinh được
        # artifact "trông như" sản phẩm thật của một cổng CHƯA TỪNG CHẠY (không
        # guardrail, không checkpoint, không dấu vết nào khác). Một chủ nhiệm mở
        # thư mục exports/<mã>/ thấy "G9_READINESS_....docx" hoàn toàn có lý do
        # để tin G9 đã chạy — cùng họ báo động giả mà vòng 2b vừa vá ở TẦNG CÔNG
        # CỤ (bảng điểm cho thư mục lạ); đây là cùng họ đó nhưng ở TẦNG FILE bên
        # trong một đề tài THẬT. Nội dung xác minh: 100% khung placeholder
        # "[CẦN CHỦ NHIỆM XÁC NHẬN] Chủ nhiệm điền nội dung cho phần này." — 0
        # chữ nào do người viết.
        mo_coi = [p for p in docx_cong.get(gate, []) if docx_mang_dau_cong(gate, p)]
        if mo_coi:
            ten = ", ".join(p.name for p in mo_coi)
            m.append(Muc(gate, "①", DO,
                         f"{gate}: có {len(mo_coi)} bản .docx TRÊN ĐĨA dù cổng CHƯA TỪNG chạy",
                         f"{ten} — không checkpoint, không guardrail, nghi tài liệu lạc/khung rỗng",
                         f"xác minh nội dung; nếu chỉ là khung rỗng thì dời sang "
                         f"exports/{study}/_tai-lieu-mo-coi/ (không xoá — giữ truy vết, tiền tố "
                         '"_" đã là quy ước NỘI BỘ của verify_exports_integrity.py) để không ai '
                         "đọc nhầm là cổng đã chạy", True))
    else:
        if GC.is_blocked(cp):
            mau_b, ly_b = trang_thai_chuoi(gate, {g: c for g, c in cps.items() if g != gate}, ky)
            chi_tiet = GC.blocked_detail(cp) or "BLOCKED"
            qg = str(((cp.get("quality_gate") or {}).get("status")) or "")
            if mau_trang_thai(qg) == XANH:
                # Cờ chặn cũ còn nằm lại sau khi hợp đồng chất lượng đã xác nhận — hai lớp kể hai chuyện
                m.append(Muc(gate, "①", DO, "Checkpoint TỰ MÂU THUẪN: needs_input.blocked mà quality_gate đã "
                             + qg, _rut_gon(chi_tiet, 90),
                             f"python3 tools/{gate.lower()}_quality_gate.py --study {study} (gỡ cờ chặn cũ)", True))
            elif mau_b == VANG:
                m.append(Muc(gate, "①", VANG, "Checkpoint BLOCKED = từ chối fail-closed ĐÚNG",
                             f"{_rut_gon(chi_tiet, 90)} · {ly_b}"))
            elif str(((cp.get("needs_input") or {}).get("reason_code")) or "") in LY_DO_CHO_NGUOI:
                # 10/10/2026: chặn vì CHÍNH cổng này chờ dữ kiện đời thực của người (PI chốt, IRB, chữ ký, dữ liệu…) —
                # chạy lại cổng không gỡ được. Bản cũ chỉ xét tiền đề ⇒ G0 C1a chờ PI bị tô đỏ «máy sửa được».
                m.append(Muc(gate, "①", VANG, "Checkpoint BLOCKED = chờ người thật",
                             _rut_gon(chi_tiet, 100)))
            else:
                m.append(Muc(gate, "①", DO, "Checkpoint BLOCKED dù tiền đề đã đủ", _rut_gon(chi_tiet, 100),
                             f"python3 tools/{SCRIPT_CONG[gate]} --study {study}", True))
        else:
            gr = ARG._read_guardrail(cp)
            if gr is False:
                m.append(Muc(gate, "①", DO, "Guardrail liêm chính FAIL trong checkpoint",
                             _rut_gon(str(cp.get("guardrail")), 100), "sửa artifact rồi chạy lại cổng", True))
            else:
                m.append(Muc(gate, "①", XANH, "Checkpoint có, guardrail " + ("PASS" if gr else "không khai"),
                             f"{gate}_checkpoint.json"))
        for it in tuoi.get("issues", []):
            if it.get("gate") == gate:
                loai = "CŨ hơn thượng nguồn" if it["kind"] == "stale" else "MỒ CÔI (thượng nguồn thiếu)"
                m.append(Muc(gate, "①", VANG, f"Độ tươi (theo mtime): {loai}", _rut_gon(str(it.get("reason")), 100)
                             + " — nội dung có khớp hay không xem trục ② (chấm sống)",
                             "chạy lại theo chuỗi khi thượng nguồn đã ổn (run_pipeline.py --from …)"))

    # ② CHUẨN — hợp đồng chất lượng chấm sống
    if da_chay and not GC.is_blocked(cp):
        rep, cach = _cham_song(gate, study, out_dir)
        if rep is None:
            if cach.startswith("chết"):
                m.append(Muc(gate, "②", DO, "Quality gate CHẾT khi chấm (fail-closed)", cach,
                             f"python3 tools/{gate.lower()}_quality_gate.py --study {study}", True))
            else:
                m.append(Muc(gate, "②", VANG, "Chưa có báo cáo chất lượng", cach,
                             f"python3 tools/{SCRIPT_CONG[gate]} --study {study}"))
        else:
            st = rep.get("status")
            pl = phan_loai_tieu_chi(rep)
            mau = mau_trang_thai(st)
            if pl["auto_do"]:
                mau = DO
            n_nguoi = len(pl["nguoi_vang"]) + len(pl["nguoi_do"])
            bc = (f"{st} ({cach}); tự động FAIL {len(pl['auto_do'])} · REVIEW {len(pl['auto_vang'])}"
                  f" · người {n_nguoi} treo")
            hd = ""
            if pl["auto_do"]:
                hd = "sửa: " + ", ".join(pl["auto_do"][:6])
            elif pl["auto_vang"] or pl["nguoi_vang"] or pl["nguoi_do"]:
                hd = "người thật điền study_meta.json → gate_params." + gate + ": " + \
                     ", ".join((pl["auto_vang"] + pl["nguoi_vang"] + pl["nguoi_do"])[:6])
            m.append(Muc(gate, "②", mau, f"Hợp đồng chất lượng {gate}", bc, hd, bool(pl["auto_do"])))
            lech = CS.bao_cao_luu_lech(gate, study, out_dir, out_dir.parent.parent)
            if lech:
                m.append(Muc(gate, "②", DO, f"Báo cáo đã lưu của {gate} nói khác lượt chấm sống",
                             "; ".join(lech) + " — người mở tệp đọc nhầm trạng thái cổng",
                             f"python3 tools/{gate.lower()}_quality_gate.py --study {study}", True))
    elif da_chay:
        m.append(Muc(gate, "②", VANG, "Hợp đồng chất lượng", "cổng đang BLOCKED — chưa có gì để chấm"))
    else:
        m.append(Muc(gate, "②", VANG, "Hợp đồng chất lượng", "chưa tới lượt"))
    if gate == "G1" and da_chay:
        m.extend(_kiem_chuan_bao_cao(study, out_dir, cp or {}))
    if gate == "G6" and da_chay:
        sap_ord = GC.sap_declares_ordinal(out_dir, study)
        cp_ord = bool((cp or {}).get("outcome_ordinal"))
        if sap_ord != cp_ord:
            m.append(Muc(gate, "②", DO, "SAP đã khoá ↔ script G6 kể hai chuyện khác nhau",
                         f"SAP thứ bậc={sap_ord} · checkpoint outcome_ordinal={cp_ord}",
                         f"python3 tools/run_g6_auto.py --study {study}", True))
        else:
            m.append(Muc(gate, "②", XANH, "SAP ↔ G6 nhất quán (mô hình thứ bậc)", f"cả hai = {sap_ord}"))

    # ③ TÀI LIỆU — artifact bắt buộc + 5 luật liêm chính
    rd = ARG._artifact_readiness(gate, out_dir)
    if rd["missing_required"]:
        mau = DO if da_chay and not GC.is_blocked(cp) else VANG
        m.append(Muc(gate, "③", mau, "Artifact BẮT BUỘC thiếu", ", ".join(rd["missing_required"]),
                     f"python3 tools/{SCRIPT_CONG[gate]} --study {study}" if mau == DO else "chưa tới lượt",
                     mau == DO))
    md_files: list[Path] = []
    for it in rd["items"]:
        for rel in it.get("matches", []):
            p = out_dir / rel
            if p.suffix == ".md" and p.exists() and p not in md_files and not la_ban_sao_luu(p):
                md_files.append(p)
    if gate == "G10":
        md_files += [p for p in sorted(out_dir.glob("*.md"))
                     if p.name.startswith(TAI_LIEU_NOP_PREFIX) and p not in md_files]
    tong_can = 0
    tong_ho: Counter[str] = Counter()
    for p in md_files:
        k = kiem_md(p)
        tong_can += k["so_can"]
        tong_ho.update(k["o_trong_theo_ho"])
        if k["chan"]:
            m.append(Muc(gate, "③", DO, f"{p.name}: vi phạm liêm chính CHẶN", ", ".join(k["chan"][:6]),
                         f"python3 tools/verify_exports_integrity.py --path exports/{study}/{p.name}", True))
        elif k["canh_bao"]:
            m.append(Muc(gate, "③", VANG, f"{p.name}: cảnh báo liêm chính", ", ".join(k["canh_bao"][:6])))
        else:
            m.append(Muc(gate, "③", XANH, f"{p.name}: 5 luật liêm chính sạch",
                         f"ô chưa điền còn {k['so_can']}"
                         + ("" if k["co_disclaimer"] else " · nhãn trạng thái dạng khác")))
    if tong_can:
        chi_tiet = " · ".join(f"{h} {tong_ho[h]}" for h in HO_O_CHUA_DIEN)
        m.append(Muc(gate, "③", VANG,
                     f"Còn {tong_can} ô chưa điền (nhãn [CẦN…]/ô mẫu khuôn sinh/xác nhận thủ công) trong "
                     f"{len(md_files)} file",
                     f"thẩm quyền chủ nhiệm/thống kê viên — {chi_tiet}; ô gạch/chấm {tong_ho[PC.TRONG]} (chỉ tham "
                     "khảo: bảng trống dự kiến/dòng ký hợp lệ)",
                     "điền rồi chạy lại quality gate của cổng"))
    if not md_files and da_chay and not rd["missing_required"]:
        m.append(Muc(gate, "③", VANG, "Không có artifact .md để soi", "cổng chỉ có checkpoint/json"))

    # ④ TRÌNH BÀY — MỌI .docx của cổng, KỂ CẢ bản không có .md (điểm mù 02/09)
    for dx in docx_cong.get(gate, []):
        md = dx.with_suffix(".md")
        co_md = md.exists()
        for mau, nhan, bc, ms in danh_gia_docx(md if co_md else None, dx):
            hd = ""
            if mau in (DO, VANG):
                hd = (f"python3 tools/xuat_docx_chuan.py --file exports/{study}/{md.name}"
                      if co_md else
                      f"chạy lại bộ sinh của {gate} (gen_research_docx.py) — bản này KHÔNG có .md nguồn")
            m.append(Muc(gate, "④", mau, nhan, bc, hd, ms))
    for pmd in md_files:  # chiều ngược: có .md mà chưa render .docx
        if not pmd.with_suffix(".docx").exists():
            m.append(Muc(gate, "④", DO, f"{pmd.name}: THIẾU bản .docx", "chưa render",
                         f"python3 tools/xuat_docx_chuan.py --file exports/{study}/{pmd.name}", True))

    # ⑤ ĐIỂM DỪNG NGƯỜI — cổng cứng
    if gate in CONG_CUNG:
        ok, ghi = da_ky(gate, study, out_dir)
        vai = GC.required_reviewer_role_hint(gate) if hasattr(GC, "required_reviewer_role_hint") else gate
        if ok:
            m.append(Muc(gate, "⑤", XANH, f"Đã ký thật (phạm vi khoá: {ghi})", "sổ cái + niêm phong hợp lệ"))
        elif ghi is None:
            m.append(Muc(gate, "⑤", VANG, "Chưa có artifact để ký", "chưa tới lượt"))
        else:
            mau = mau_ly_do_ky(ghi)
            if ghi.upper().startswith(_LY_DO_KY_LAI):
                m.append(Muc(gate, "⑤", VANG, "Sổ cái: bản đã ký cũ — artifact sửa sau khi duyệt, chờ ký lại",
                             _rut_gon(ghi, 110),
                             f"{vai} rà phần đã sửa rồi ký lại — tools/trinh_ky_cong.py hoặc approve_gate.py "
                             f"--gate {gate}", False))
            else:
                m.append(Muc(gate, "⑤", mau, "Sổ cái: " + ("DẤU HIỆU BẤT THƯỜNG" if mau == DO else "chưa ký"),
                             _rut_gon(ghi, 110),
                             "điều tra sổ cái, ký lại trên máy hiện tại" if mau == DO
                             else f"{vai} — tools/trinh_ky_cong.py hoặc approve_gate.py --gate {gate}", False))
    return m


def _kiem_chuan_bao_cao(study: str, out_dir: Path, cp: dict[str, Any]) -> list[Muc]:
    """G1: chuẩn báo cáo theo thiết kế có được đề cương gọi tên?"""
    d = cp.get("design") or {}
    code = d.get("internal_code")
    chuan = SS.reporting_standards_for(code)
    primary = str(chuan.get("primary", ""))
    ghi = str(d.get("reporting_standard", ""))
    out: list[Muc] = []
    if SS.TAG_CAN_KIEM_CHUNG_NGUON in primary:
        out.append(Muc("G1", "②", VANG, "Chuẩn báo cáo theo thiết kế", f"thiết kế «{code}» chưa có trong bản đồ",
                       "PI ghim gate_params.G1.design hợp lệ trong study_meta.json"))
        return out
    if ghi and ghi.split()[0] != primary.split()[0]:
        out.append(Muc("G1", "②", DO, "Checkpoint G1 ghi chuẩn báo cáo LỆCH bản đồ",
                       f"checkpoint «{ghi}» ≠ bản đồ «{primary}»",
                       f"python3 tools/run_g1_auto.py --study {study}", True))
    tu_khoa = primary.split()[0]
    van_ban = ""
    for p in [out_dir / f"G1_A2_PROTOCOL_DESIGN_{study}.md", *sorted(out_dir.glob("DE_CUONG_THONG_NHAT_*.md")),
              *sorted(out_dir.glob("De-cuong_*.md"))]:
        if p.exists():
            van_ban += p.read_text(encoding="utf-8", errors="replace")
    if tu_khoa and tu_khoa.upper() in van_ban.upper():
        out.append(Muc("G1", "②", XANH, f"Chuẩn báo cáo {primary} được đề cương gọi tên", f"thiết kế {code}"))
    else:
        out.append(Muc("G1", "②", VANG, f"Đề cương chưa gọi tên chuẩn báo cáo {primary}",
                       f"thiết kế {code}", "bổ sung mục chuẩn báo cáo vào đề cương"))
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Tổng hợp · in · ghi
# ─────────────────────────────────────────────────────────────────────────────

TRUC_TEN = {"①": "Tự động", "②": "Chuẩn", "③": "Tài liệu", "④": "Trình bày", "⑤": "Điểm dừng người", "S": "Hệ thống"}
_THU_TU_MAU = {DO: 3, VANG: 2, TRANG: 1, XANH: 0}


def bang_diem(muc: list[Muc]) -> dict[str, dict[str, str]]:
    """Cổng × trục → màu XẤU NHẤT của ô (không gộp thành một số — BH32)."""
    bd: dict[str, dict[str, str]] = {}
    for x in muc:
        o = bd.setdefault(x.cong, {})
        cu = o.get(x.truc)
        if cu is None or _THU_TU_MAU[x.muc] > _THU_TU_MAU[cu]:
            o[x.truc] = x.muc
    return bd


def la_de_tai_nghien_cuu(out_dir: Path) -> tuple[bool, str]:
    """Thư mục này có phải ĐỀ TÀI nghiên cứu không — dùng CHUNG luật của list_studies.

    ★ ĐO 02/09/2026 (vòng rà 2): chạy công cụ trên `exports/chatgpt_project` và
    `exports/phase_2b` — một là scaffold dự án, một là báo cáo smoke test, KHÔNG
    thư mục nào là đề tài — thì vẫn ra bảng điểm đầy đủ 11 cổng, 38 🟡, kèm một 🔴
    «G0 chưa chạy — máy làm được» và lời khuyên chạy `run_g0_auto` trên chúng. Một
    bảng điểm trông có thẩm quyền cho thứ không có cổng nào chính là báo động giả
    họ BH08 — và đó đúng là thứ bác sĩ gặp ngay lần gõ nhầm mã đề tài đầu tiên.

    KHÔNG viết luật nhận diện thứ hai: gọi thẳng `list_studies.scan_study()`
    (topic trong study_meta/G0_checkpoint, hoặc có G0_checkpoint) — hai bản chép
    tay của cùng một luật là nguồn trôi dạt.
    """
    try:
        row = LS.scan_study(out_dir)
    except Exception as e:  # noqa: BLE001 — không nhận diện được thì nói ra, không đoán
        return False, f"không đọc được thư mục: {type(e).__name__}"
    if row.get("recognized"):
        return True, str(row.get("topic") or "(chưa có chủ đề)")
    n = row.get("n_files", 0)
    return False, (f"{n} file nhưng KHÔNG có chủ đề trong study_meta.json và KHÔNG có "
                   "G0_checkpoint.json" if n else "thư mục RỖNG")


def kiem_xuyen_cong(study: str, out_dir: Path) -> list[Muc]:
    """XUYÊN CỔNG (04/10/2026 — điều phối thống nhất G0–G10): mỗi thông số then chốt (N · α · power · thiết kế ·
    kết cục chính · quần thể) phải mang CÙNG giá trị ở mọi cổng giữ bản sao của nó. Lệch cứng ⇒ 🔴 (G10-AUTO-11 chặn);
    lệch mềm/cần xem ⇒ 🟡 (chủ nhiệm quyết); chưa đủ nơi để so ⇒ ⚪. Bộ đối chiếu hỏng ⇒ ⚪ có lý do — KHÔNG phải
    «khớp»."""
    try:
        import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415
        ket = NQ.doi_chieu(out_dir, study)
    except Exception as exc:  # noqa: BLE001
        return [Muc("XUYÊN", "X", TRANG, "Không chạy được bộ đối chiếu xuyên cổng", f"{type(exc).__name__}: {exc}",
                    "python3 tools/nhat_quan_xuyen_cong.py --study " + study)]
    # 05/12/2026 — NGUYÊN TẮC TỔNG (a): trục mà mọi cổng nguồn đều CHƯA TỚI LƯỢT (sau khâu đang mở, chưa khoá) không
    # phải «máy sửa được» lúc này — sửa khâu sau khi khâu trước còn mở là trái thứ tự. Mức đo giữ trong bằng chứng; màu
    # ⚪ (không kết luận ở thời điểm này), may_sua=False, hành động = chờ khâu mở khoá. Kiểm toán 05/12: BTM mở G1 mà
    # dòng «Hợp đồng SAP» (G4) hiện 🔴 máy-sửa-được.
    NQ.gan_cho_khau_mo(ket, NQ.doc_khau_mo(study, out_dir))
    mau = {NQ.MUC_LECH_CUNG: DO, NQ.MUC_LECH_MEM: VANG, NQ.MUC_CAN_XEM: VANG, NQ.MUC_KHOP: XANH, NQ.MUC_CHUA_DU: TRANG}
    ra = []
    for k in ket["thong_so"]:
        nguon = "; ".join(f"{n['cong']} {n['noi']}={_rut_gon(str(n['gia_tri']), 60)}" for n in k["nguon"])
        cho = k.get("cho_khau_mo")
        if cho:
            ra.append(Muc("XUYÊN", "X", TRANG, k["ten"],
                          f"⏸ CHƯA TỚI LƯỢT — mức đo {NQ.BIEU_TUONG[k['muc']]} {k['muc']}: {k['ghi_chu']} | {nguon}",
                          f"{NQ.mo_ta_cho_khau_mo(cho)} — python3 tools/buoc_dang_mo.py --study {study}"))
            continue
        khau = k.get("khau_xu_ly")  # trục tự khai cổng phải sửa ⇒ việc của agent, không phải lời của chủ nhiệm
        hanh = "" if k["muc"] in (NQ.MUC_KHOP, NQ.MUC_CHUA_DU) else (
            (f"agent cổng {khau} sửa hết lỗi trước khi trình ký" if khau else
             "sửa về MỘT giá trị tại cổng gốc / chủ nhiệm giải trình")
            + " — python3 tools/nhat_quan_xuyen_cong.py --study " + study)
        ra.append(Muc("XUYÊN", "X", mau[k["muc"]], k["ten"], f"{k['ghi_chu']} | {nguon}" if k["muc"] != NQ.MUC_KHOP
                      else k["ghi_chu"], hanh, may_sua=k["muc"] == NQ.MUC_LECH_CUNG or bool(khau)))
    loi_km = (ket.get("khau_mo") or {}).get("loi")
    if loi_km:
        ra.append(Muc("XUYÊN", "X", TRANG, "Không đọc được khâu đang mở — không hoãn trục nào", loi_km,
                      f"python3 tools/buoc_dang_mo.py --study {study}"))
    return ra


def kiem_giai_trinh_so_cai(study: str, out_dir: Path) -> list[Muc]:
    """GIẢI TRÌNH SỔ CÁI (16/12/2026, `tools/giai_trinh_so_cai.py`): đề tài thật có bản ghi phê duyệt hết hiệu lực
    hoặc ký ngoài thứ tự thì bản ghi giải trình + mọi gói gửi đi (hồ sơ Hội đồng Đạo đức, gói phát hành G10) phải mang
    lời giải trình đủ bản ghi. Bất thường sổ cái (đứt chuỗi, niêm phong hỏng, ký ngoài thứ tự sau mốc chốt, bản ghi
    hết hiệu lực sống lại) ⇒ 🔴 việc người (đối chiếu với người ký). Thiếu/lệch giải trình ⇒ 🔴 máy sinh lại được —
    trừ gói G10 khi G10 CHƯA TỚI LƯỢT (sau khâu đang mở) ⇒ ⚪, sinh lại khi tới G10. Không đo được ⇒ ⚪ có lý do."""
    nhan = "Giải trình sổ cái phê duyệt"
    lenh = f"python3 tools/giai_trinh_so_cai.py kiem --study {study}"
    out_dir = Path(out_dir).resolve()
    if out_dir.parent.name != "exports":
        return [Muc("XUYÊN", "X", TRANG, nhan, "thư mục đề tài không nằm trong exports/ — không đo", lenh)]
    try:
        import giai_trinh_so_cai as GT  # noqa: PLC0415
        kq = GT.kiem(study, out_dir.parent.parent)
    except Exception as exc:  # noqa: BLE001 — không đo được ≠ đạt
        return [Muc("XUYÊN", "X", TRANG, nhan, f"không chạy được bộ đo: {type(exc).__name__}: {exc}", lenh)]
    if kq["trang_thai"] == "KHONG_AP_DUNG":
        return [Muc("XUYÊN", "X", XANH, nhan + " — không áp dụng", "; ".join(kq["ghi_chu"]))]
    if kq["trang_thai"] == "KHONG_DO_DUOC":
        return [Muc("XUYÊN", "X", TRANG, nhan, "KHÔNG ĐO ĐƯỢC — " + "; ".join(kq["ghi_chu"]), lenh)]
    theo = kq["loi_theo"]
    ra: list[Muc] = []
    if theo["so_cai"]:
        ra.append(Muc("XUYÊN", "X", DO, nhan + " — BẤT THƯỜNG sổ cái", "; ".join(theo["so_cai"]),
                      "đối chiếu sổ cái với người đã ký — " + lenh))
    ho_so = theo["json"] + theo["hdd"]
    if ho_so:
        ra.append(Muc("XUYÊN", "X", DO, nhan + " — thiếu/lệch ở bản ghi giải trình hoặc hồ sơ Hội đồng Đạo đức",
                      "; ".join(ho_so), f"python3 tools/giai_trinh_so_cai.py ghi --study {study}; python3 "
                      f"tools/ho_so_hdd_bvqy175.py dung --study {study} --quy-trinh <quy trình> --ghi", may_sua=True))
    if theo["g10"]:
        try:
            import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415
            vi_tri = (NQ.doc_khau_mo(study, out_dir).get("vi_tri") or {}).get("G10")
        except Exception:  # noqa: BLE001 — không đọc được khâu ⇒ không hoãn
            vi_tri = None
        if vi_tri in ("CHUA_LAM_TIEP", "CHUA_TOI_LUOT"):
            ra.append(Muc("XUYÊN", "X", TRANG, nhan + " — gói G10 chưa có mục giải trình",
                          f"⏸ CHƯA TỚI LƯỢT (G10 {vi_tri}) — " + "; ".join(theo["g10"]),
                          "sinh lại gói G10 khi tới lượt (run_g10_assemble tự chèn mục giải trình)"))
        else:
            ra.append(Muc("XUYÊN", "X", DO, nhan + " — gói G10 thiếu/lệch mục giải trình", "; ".join(theo["g10"]),
                          "python3 tools/run_g10_assemble.py --study " + study, may_sua=True))
    if not ra:
        ra.append(Muc("XUYÊN", "X", XANH, nhan,
                      f"{kq['so_can']} bản ghi cần giải trình; đủ ở: {', '.join(kq['goi_da_kiem']) or 'bản ghi máy'}"))
    return ra


def _do_tuoi_theo_muc_dich_g10(tuoi: dict, out_dir: Path) -> dict:
    """Bỏ vấn đề độ tươi CỦA G10 mà nguyên nhân chỉ nằm ở G5–G9 khi gói phát hành là gói TRƯỚC dữ liệu.

    THÊM 29/10/2026 (đo toàn hệ nghiên cứu C1a): gói ETHICS_SUBMISSION chỉ dựa G0–G4, nhưng trục ① vẫn tô G10 vàng
    «MỒ CÔI (thượng nguồn thiếu: G6, G7, G8, G9)» và xếp vào «việc của người thật» — sai: G5–G9 vắng là đúng trạng thái.
    Dùng ĐÚNG luật của cổng (`g10_quality_gate.loc_do_tuoi_truoc_du_lieu`) cho riêng vấn đề của G10; vấn đề của G5–G9
    tự chúng vẫn giữ trên dòng của cổng đó. Không đọc được mục đích ⇒ giữ nguyên (không đoán)."""
    try:
        import g10_quality_gate as G10Q  # noqa: PLC0415
        rd = json.loads((Path(out_dir) / "G10_RELEASE_READINESS.json").read_text(encoding="utf-8"))
        if G10Q.muc_dich_phat_hanh(rd) not in G10Q.MUC_DICH_TRUOC_DU_LIEU:
            return tuoi
    except Exception:  # noqa: BLE001 — thiếu tệp/hỏng JSON/không nạp được ⇒ giữ nguyên báo cáo độ tươi
        return tuoi
    van_de = [i for i in tuoi.get("issues", []) if isinstance(i, dict)]
    g10 = G10Q.loc_do_tuoi_truoc_du_lieu([i for i in van_de if i.get("gate") == "G10"])
    return {**tuoi, "issues": [i for i in van_de if i.get("gate") != "G10"] + g10}


def kiem_de_tai(study: str, out_dir: Path, *, canary: bool = True) -> dict[str, Any]:
    cps = ARG._load_checkpoints(out_dir)
    ky = {g: da_ky(g, study, out_dir)[0] for g in CONG_CUNG}
    tuoi = _do_tuoi_theo_muc_dich_g10(PF.stale_report(out_dir), out_dir)
    dx_cong = docx_theo_cong(out_dir)
    muc: list[Muc] = []
    for g in CONG:
        muc.extend(kiem_cong(g, study, out_dir, cps, ky, tuoi, dx_cong))
    muc.extend(kiem_xuyen_cong(study, out_dir))
    muc.extend(kiem_giai_trinh_so_cai(study, out_dir))
    muc.extend(kiem_he_thong(canary))
    dem = Counter(x.muc for x in muc)
    exit_code = 2 if dem[DO] else (1 if dem[VANG] else 0)
    return {
        "study": study,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tong": {"xanh": dem[XANH], "vang": dem[VANG], "do": dem[DO], "trang": dem[TRANG]},
        "exit_code": exit_code,
        "bang_diem": bang_diem(muc),
        "muc": [asdict(x) for x in muc],
        "disclaimer": "Chỉ ĐO và BÁO. 🟡 là việc của người thật, không phải lỗi. Cần bác sĩ kiểm chứng.",
    }


def in_bao_cao(r: dict[str, Any]) -> None:
    print("=" * 78)
    print(f" KIỂM CHI TIẾT HỆ NGHIÊN CỨU — {r['study']} — {r['generated_at']}")
    print("=" * 78)
    hien = [x for x in r["muc"] if x["cong"] not in ("HỆ", "XUYÊN")]
    for g in CONG:
        dong = [x for x in hien if x["cong"] == g]
        if not dong:
            continue
        print(f"\n{g}")
        for x in dong:
            hd = f"  → {x['hanh_dong']}" if x["hanh_dong"] else ""
            print(f"  {x['muc']} {x['truc']} {x['nhan']} — {x['bang_chung']}{hd}")
    xc = [x for x in r["muc"] if x["cong"] == "XUYÊN"]
    if xc:
        print("\nXUYÊN CỔNG (thông số then chốt phải cùng giá trị ở mọi cổng — G10-AUTO-11)")
        for x in xc:
            hd = f"  → {x['hanh_dong']}" if x["hanh_dong"] else ""
            print(f"  {x['muc']} {x['nhan']} — {x['bang_chung']}{hd}")
    print("\nHỆ THỐNG")
    for x in r["muc"]:
        if x["cong"] == "HỆ":
            hd = f"  → {x['hanh_dong']}" if x["hanh_dong"] else ""
            print(f"  {x['muc']} {x['nhan']} — {x['bang_chung']}{hd}")
    print("\nBẢNG ĐIỂM (màu xấu nhất của ô)")
    print("  Cổng  ①  ②  ③  ④  ⑤")
    for g in CONG:
        o = r["bang_diem"].get(g, {})
        print(f"  {g:<5} " + "  ".join(o.get(t, "·") for t in "①②③④⑤"))
    t = r["tong"]
    print(f"\nTỔNG: {XANH} {t['xanh']} · {VANG} {t['vang']} (việc người thật) · {DO} {t['do']}"
          f" (máy sửa được / hở) · {TRANG} {t['trang']}")
    print(f"Mã thoát: {r['exit_code']} — " + {0: "không 🔴, không 🟡", 1: "còn việc của người thật",
                                            2: "CÓ LỖI MÁY-SỬA-ĐƯỢC HOẶC FAIL-CLOSED HỞ"}[r["exit_code"]])
    print(r["disclaimer"])


def ghi_bao_cao(r: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    pj = out_dir / "KIEM_CHI_TIET_report.json"
    pm = out_dir / "KIEM_CHI_TIET_report.md"
    pj.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    dong = [f"# Kiểm chi tiết hệ nghiên cứu — {r['study']}", "", f"Sinh lúc {r['generated_at']}. {r['disclaimer']}", "",
            "| Cổng | ① Tự động | ② Chuẩn | ③ Tài liệu | ④ Trình bày | ⑤ Điểm dừng người |",
            "|---|---|---|---|---|---|"]
    for g in CONG:
        o = r["bang_diem"].get(g, {})
        dong.append(f"| {g} | " + " | ".join(o.get(t, "·") for t in "①②③④⑤") + " |")
    t = r["tong"]
    dong += ["", f"**Tổng:** 🟢 {t['xanh']} · 🟡 {t['vang']} · 🔴 {t['do']} · ⚪ {t['trang']}"
             f" — mã thoát {r['exit_code']}", "",
             "## Chi tiết", "", "| Cổng | Trục | Màu | Mục | Bằng chứng | Hành động |", "|---|---|---|---|---|---|"]
    for x in r["muc"]:
        dong.append(f"| {x['cong']} | {x['truc']} | {x['muc']} | {x['nhan']} | {x['bang_chung']} | {x['hanh_dong']} |"
                    .replace("\n", " "))
    pm.write_text("\n".join(dong) + "\n", encoding="utf-8", newline="\n")
    return pj, pm


def main() -> int:
    ap = argparse.ArgumentParser(description="Kiểm chi tiết hệ nghiên cứu: từng cổng × 5 trục, một đề tài")
    ap.add_argument("--study", required=True, help="Mã đề tài (thư mục exports/<mã>)")
    ap.add_argument("--no-write", action="store_true", help="Chỉ in, không ghi KIEM_CHI_TIET_report.*")
    ap.add_argument("--khong-canary", action="store_true", help="Bỏ qua canary (nhanh hơn ~2s)")
    ap.add_argument("--exports-root", default=None, help="Thư mục exports thay thế (cho kiểm thử)")
    a = ap.parse_args()
    study = re.sub(r"[^\w\-]", "_", a.study.strip().replace(" ", "-"))
    root = Path(a.exports_root) if a.exports_root else BASE / "exports"
    out_dir = root / study
    if not out_dir.is_dir():
        print(f"🔴 Không có thư mục đề tài: {out_dir}")
        return 3
    la, vi_sao = la_de_tai_nghien_cuu(out_dir)
    if not la:
        print(f"🔴 `{study}` KHÔNG phải một đề tài nghiên cứu — {vi_sao}.")
        print("   Công cụ này chấm 11 cổng G0-G10 của MỘT đề tài; chấm một thư mục không")
        print("   có cổng nào sẽ cho bảng điểm trông có thẩm quyền mà vô nghĩa (báo động")
        print("   giả). Xem danh sách đề tài thật: python3 tools/list_studies.py")
        print("   Nếu đây ĐÚNG là đề tài mới: chạy G0 trước —")
        print(f'     python3 tools/run_g0_auto.py --study {study} --topic "<chủ đề>"')
        print("Cần bác sĩ kiểm chứng.")
        return 3
    try:
        r = kiem_de_tai(study, out_dir, canary=not a.khong_canary)
    except Exception as e:  # noqa: BLE001 — công cụ chết phải nói ra bằng mã 3
        print(f"🔴 Công cụ kiểm chết: {type(e).__name__}: {e}")
        return 3
    in_bao_cao(r)
    if not a.no_write:
        pj, pm = ghi_bao_cao(r, out_dir)
        print(f"Đã ghi: {pj.name} · {pm.name}")
    return r["exit_code"]


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
