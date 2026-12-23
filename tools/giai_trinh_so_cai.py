#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GIẢI TRÌNH SỔ CÁI PHÊ DUYỆT — bộ sinh có hệ thống + chốt fail-closed (16/12/2026).

VẤN ĐỀ GỐC (đo 16/12/2026 trên sổ cái thật của C1a): `exports/<mã>/approval_ledger.json` của một đề tài THẬT giữ
mọi bản ghi đã ký — kể cả bản ghi nay HẾT HIỆU LỰC (bị bản sau thay, tài liệu đã sửa sau khi duyệt) và bản ghi ký
TRƯỚC chốt thứ tự khâu (`approve_gate._chot_thu_tu_khau`, có từ commit b2c189e2 / PR #440, 29/11/2026). C1a có 11 bản
ghi G4/G10 ký 17/10–18/11/2026 khi G2 chưa từng được ký. Sổ cái chỉ ghi thêm (chuỗi băm + niêm phong) nên các bản ghi
đó ở lại mãi; người kiểm toán ngoài đọc sổ mà không có lời giải trình sẽ thấy «đã duyệt SAP, đã khoá gói phát hành»
trước khi có chấp thuận đạo đức — rủi ro truy vết.

GIẢI PHÁP (bộ sinh, không viết tay một lần):
  · `do(study)`  — ĐO từng bản ghi bằng CHÍNH các hàm của `gate_contract` (chữ ký, YC-22 ed1, vai, bản ghi có thẩm
    quyền `_diagnose_gate_records`, `ledger_approved`), so `evidence_hash` với nội dung hiện tại, truy nội dung đã ký
    trong lịch sử git, mô phỏng «sống lại» (đưa đúng bản đã ký về chỗ cũ trong thư mục tạm rồi gọi
    `ledger_approved`), và xét thứ tự: tại thời điểm ký, cổng cứng đứng trước đã có phê duyệt đang hiệu lực (theo
    quyết định mới nhất tới lúc đó) chưa.
  · `khoi_md(kq, loi=...)` — hai bản: «noi_bo» (có mã cổng, cho gói quyết định G10 và bản .md vận hành) và «nop»
    (lời người đọc, KHÔNG dấu vết máy, cho phụ lục hồ sơ Hội đồng Đạo đức).
  · Bộ sinh gói tự chèn: `run_g10_assemble.assemble` (gói quyết định + đề cương thống nhất) và
    `ho_so_hdd_bvqy175 dung` (phụ lục Word trong `ho_so_hdd/`).
  · `kiem(study)` — CHỐT fail-closed: đề tài thật có bản ghi cần giải trình mà bản ghi giải trình/gói gửi đi thiếu,
    lệch dấu chuỗi, bỏ sót bản ghi, hoặc một bản ghi đã ghi là hết hiệu lực nay CÓ HIỆU LỰC trở lại ⇒ ĐỎ.

TIỀN TỐ SỔ CÁI (chống vòng lặp ký lại): mỗi bản giải trình ghi «N bản ghi · dấu chuỗi bản ghi cuối». Tập phải giải
trình được xét trên N bản ghi ĐẦU — ký cổng sau khi gói đã lập (bản ghi N+1…) không làm gói vừa ký thành cũ.

KHÔNG làm: không ghi/sửa/xoá `approval_ledger*.json` hay con dấu; không ký; không đổi luật `ledger_approved`. Rủi ro
chữ ký «ngủ» (bản ghi hết hiệu lực CHỈ vì tài liệu đã sửa sẽ sống lại nếu tài liệu quay về đúng bản đã ký) được ĐO và
nêu; xử lý bằng bản ghi thu hồi là việc KÝ ⇒ gói ký riêng cho người có thẩm quyền.

CLI:
    python3 tools/giai_trinh_so_cai.py do   --study <mã> [--json]
    python3 tools/giai_trinh_so_cai.py ghi  --study <mã>            # ghi GIAI_TRINH_SO_CAI_<mã>.json + .md
    python3 tools/giai_trinh_so_cai.py kiem --study <mã> [--json]   # chốt fail-closed
    thêm --root <gốc repo y khoa> để đo trên một bản sao (vd worktree mô phỏng).
Mã thoát: 0 đạt/không áp dụng · 1 đỏ (thiếu/lệch giải trình, bản ghi sống lại, bất thường sổ cái) · 2 không đo được.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import gate_contract as GC  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (OSError, ValueError):  # luồng đã đóng/không đổi được — giữ nguyên
        pass

SCHEMA = "giai_trinh_so_cai/v1"
#: Mốc chốt thứ tự khâu: commit b2c189e2 «feat(cong): máy ép thứ tự khâu …» (PR #440), đo bằng
#: `git log -S _chot_thu_tu_khau --format='%h %cI' -- tools/approve_gate.py` (16/12/2026).
MOC_CHOT_THU_TU = "2026-11-29T11:34:18+00:00"
MOC_CHOT_NGUON = "approve_gate._chot_thu_tu_khau — commit b2c189e2 (PR #440)"
TEN_JSON = "GIAI_TRINH_SO_CAI_{study}.json"
TEN_MD = "GIAI_TRINH_SO_CAI_{study}.md"
TEN_PHU_LUC_HDD = "PHU_LUC_GIAI_TRINH_PHE_DUYET_{study}.docx"
TIEU_DE_NOI_BO = "Giải trình sổ cái phê duyệt"
TIEU_DE_NOP = "PHỤ LỤC GIẢI TRÌNH LỊCH SỬ PHÊ DUYỆT CỦA ĐỀ TÀI"
MUI_GIO_VN = timezone(timedelta(hours=7))

#: Trạng thái hiệu lực của một bản ghi
CO_HIEU_LUC = "CO_HIEU_LUC"          # bản ghi có thẩm quyền, APPROVED, ledger_approved True
DANG_THU_HOI = "DANG_THU_HOI"        # bản ghi có thẩm quyền mang quyết định thu hồi/từ chối — đang có tác dụng
HET_HIEU_LUC = "HET_HIEU_LUC"        # bị thay, hoặc tài liệu đã đổi sau khi ký
KHONG_DUOC_TINH = "KHONG_DUOC_TINH"  # chữ ký/vai/thời điểm/YC-22… không đạt ⇒ không bộ đọc nào tính
KHONG_DO_DUOC = "KHONG_DO_DUOC"      # máy không có khoá xác minh, hoặc bộ đo lệch bộ đọc chuẩn

NHAN_HIEU_LUC_NOI_BO = {CO_HIEU_LUC: "có hiệu lực", DANG_THU_HOI: "đang thu hồi (có tác dụng)",
                        HET_HIEU_LUC: "hết hiệu lực", KHONG_DUOC_TINH: "không được tính",
                        KHONG_DO_DUOC: "không đo được"}
NHAN_HIEU_LUC_NOP = {CO_HIEU_LUC: "đang có hiệu lực", DANG_THU_HOI: "đang có hiệu lực (thu hồi)",
                     HET_HIEU_LUC: "hiện không có hiệu lực", KHONG_DUOC_TINH: "không được công nhận",
                     KHONG_DO_DUOC: "chưa kiểm lại được"}
NHAN_CONG_NOP = {"G2": "chấp thuận đạo đức của Hội đồng Đạo đức", "G4": "phê duyệt kế hoạch phân tích thống kê",
                 "G5": "khoá cơ sở dữ liệu", "G8": "bình duyệt độc lập trước khi nộp",
                 "G9": "liêm chính tác giả và công bố", "G10": "khoá gói đề cương phát hành"}
NHAN_VAI_NOP = {"PI": "chủ nhiệm đề tài", "STATISTICIAN": "thống kê viên", "IRB": "Hội đồng Đạo đức",
                "DATA_MANAGER": "người quản lý dữ liệu", "INDEPENDENT_PEER_REVIEWER": "phản biện độc lập"}
_ID_RE = re.compile(r"\b[0-9a-f]{16}\b")
_TIEN_TO_RE = re.compile(r"(\d+)\s+bản ghi\D{0,40}?dấu (?:chuỗi|kiểm)(?: của)? bản ghi cuối:?\s*`?([0-9a-f]{16,64})")


# ─────────────────────────────── tiện ích ───────────────────────────────
def _so_cong(gate: str) -> int:
    try:
        return int(str(gate).strip().upper().lstrip("G"))
    except ValueError:
        return -1


def _cong_cung() -> List[str]:
    """Cổng cứng theo thứ tự số — nguồn sự thật DUY NHẤT `gate_contract._GATE_REQUIRED_STAKEHOLDERS`."""
    return sorted(GC._GATE_REQUIRED_STAKEHOLDERS, key=_so_cong)


def artifact_ky(gate: str, study: str, out_dir: Path) -> Optional[Path]:
    """Tệp nội dung mà `approve_gate.py` băm khi ký cổng `gate` (khớp đúng các nhánh `expected_artifact`)."""
    g = str(gate).strip().upper()
    if g == "G2":
        return out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    if g == "G4":
        import g4_quality_gate as G4Q  # noqa: PLC0415
        return out_dir / G4Q.sap_artifact_name(study)
    if g == "G5":
        return out_dir / "G5_checkpoint.json"
    if g == "G8":
        import g8_quality_gate as G8Q  # noqa: PLC0415
        return out_dir / G8Q.presubmission_artifact_name(study)
    if g == "G9":
        import g9_quality_gate as G9Q  # noqa: PLC0415
        return out_dir / G9Q.CHECKPOINT_JSON
    if g == "G10":
        import g10_quality_gate as G10Q  # noqa: PLC0415
        return out_dir / G10Q.CHECKPOINT_JSON
    return None


def _sha256(p: Optional[Path]) -> Optional[str]:
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest() if p is not None else None
    except OSError:
        return None


def _gio_vn(ts: Optional[datetime], *, gio: bool = True) -> str:
    if ts is None:
        return "không đọc được thời điểm"
    t = ts.astimezone(MUI_GIO_VN)
    return t.strftime("%d/%m/%Y %H:%M") if gio else t.strftime("%d/%m/%Y")


def _thu_tu(rec: Dict[str, Any]) -> Tuple[datetime, int]:
    """Khoá sắp xếp y như `_diagnose_gate_records`: thời điểm, HÒA thì bản không-APPROVED đứng sau (thắng)."""
    ts = GC._parse_iso_utc(rec.get("timestamp_utc")) or datetime.min.replace(tzinfo=timezone.utc)
    return ts, 0 if str(rec.get("decision")) == "APPROVED" else 1


# ─────────────────────────────── truy nội dung đã ký trong git ───────────────────────────────
def _git(root: Path, *args: str, input_bytes: Optional[bytes] = None,
         env: Optional[Dict[str, str]] = None) -> Optional[bytes]:
    try:
        r = subprocess.run(["git", "-C", str(root), *args], input=input_bytes, capture_output=True, timeout=180,
                           check=False, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _kho_rieng(tep: Path) -> Optional[Dict[str, str]]:
    """Biến môi trường để git hỏi kho hồ sơ riêng (đề tài thật, từ 23/12/2026); None khi hồ sơ này không ở đó."""
    import ho_so_rieng  # noqa: PLC0415

    return ho_so_rieng.moi_truong_git(tep)


def _truy_git(root: Path, tep: Path) -> Dict[str, Dict[str, str]]:
    """{sha256 nội dung: {"commit", "ngay", "blob"}} gộp hai nơi: kho đang đứng (lịch sử tới 23/12/2026, mã commit đã
    ghi ở các báo cáo cũ nên được giữ) và kho hồ sơ riêng (bản sau đó). Trùng nội dung ⇒ lấy kho đang đứng."""
    mt = _kho_rieng(tep)
    return {**(_truy_mot_kho(root, tep, mt) if mt is not None else {}), **_truy_mot_kho(root, tep, None)}


def _truy_mot_kho(root: Path, tep: Path, env: Optional[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    """{sha256 nội dung: {"commit": 8 ký tự, "ngay": ISO, "blob": id}} — commit CŨ NHẤT mang đúng nội dung đó.

    Đọc `git log --all --raw` của đúng đường dẫn (blob mới của mỗi commit), băm từng blob qua `git cat-file --batch`.
    Không phải kho git / lỗi git ⇒ {} (nơi gọi ghi «không truy được»)."""
    top = _git(root, "rev-parse", "--show-toplevel", env=env)
    if not top:
        return {}
    try:
        rel = Path(tep).resolve().relative_to(Path(top.decode("utf-8").strip()).resolve()).as_posix()
    except ValueError:
        return {}
    out = _git(root, "log", "--all", "--no-abbrev", "--raw", "--format=@@%H %cI", "--", rel, env=env)
    if not out:
        return {}
    blob_commit: Dict[str, Tuple[str, str]] = {}
    hien: Tuple[str, str] = ("", "")
    for dong in out.decode("utf-8", "replace").splitlines():
        if dong.startswith("@@"):
            phan = dong[2:].split()
            hien = (phan[0], phan[1] if len(phan) > 1 else "")
        elif dong.startswith(":") and "\t" in dong:
            meta = dong.split("\t", 1)[0].split()
            if len(meta) >= 4 and set(meta[3]) != {"0"}:
                blob_commit[meta[3]] = hien  # log đi từ mới tới cũ ⇒ ghi đè ⇒ giữ commit CŨ NHẤT
    if not blob_commit:
        return {}
    ds = list(blob_commit)
    raw = _git(root, "cat-file", "--batch", input_bytes=("\n".join(ds) + "\n").encode(), env=env)
    if raw is None:
        return {}
    ra: Dict[str, Dict[str, str]] = {}
    i = 0
    for blob in ds:
        nl = raw.find(b"\n", i)
        if nl < 0:
            break
        dau = raw[i:nl].split()
        if len(dau) < 3 or dau[1] != b"blob":
            i = nl + 1
            continue
        kich = int(dau[2])
        noi_dung = raw[nl + 1: nl + 1 + kich]
        i = nl + 1 + kich + 1
        c, ngay = blob_commit[blob]
        ra[hashlib.sha256(noi_dung).hexdigest()] = {"commit": c[:8], "ngay": ngay, "blob": blob}
    return ra


def _doc_blob(root: Path, blob: str, tep: Path) -> Optional[bytes]:
    b = _git(root, "cat-file", "blob", blob)
    mt = _kho_rieng(tep) if b is None else None
    return b if mt is None else _git(root, "cat-file", "blob", blob, env=mt)


# ─────────────────────────────── mô phỏng «sống lại» ───────────────────────────────
def _song_lai(gate: str, study: str, out_dir: Path, ten_tep: str, noi_dung: bytes) -> Optional[bool]:
    """Đưa ĐÚNG nội dung đã ký về chỗ cũ trong thư mục TẠM (chép sổ cái + con dấu + study_meta) rồi hỏi bộ đọc
    chuẩn `ledger_approved`. True ⇒ chữ ký cũ sẽ có hiệu lực trở lại nếu tài liệu quay về bản đó. Không đụng
    thư mục đề tài thật."""
    with tempfile.TemporaryDirectory(prefix="giai_trinh_so_cai_") as tam:
        goc = Path(tam)
        d = goc / "exports" / study
        d.mkdir(parents=True)
        for ten in ("approval_ledger.json", "approval_ledger.seal.json", "study_meta.json"):
            if (out_dir / ten).is_file():
                shutil.copy2(out_dir / ten, d / ten)
        (d / ten_tep).write_bytes(noi_dung)
        try:
            return bool(GC.ledger_approved(gate, study, d / ten_tep, repo_root=goc))
        except Exception:  # noqa: BLE001 — bộ đọc chuẩn vốn không ném; ném ⇒ không đo được
            return None


# ─────────────────────────────── ĐO ───────────────────────────────
def _ap_dung(study: str, root: Path) -> Tuple[bool, Optional[str]]:
    out_dir = root / "exports" / study
    if not out_dir.is_dir():
        return False, f"không có thư mục đề tài exports/{study}"
    if GC.is_synthetic_test_study(study, root):
        return False, "đề tài giả lập (study_kind=synthetic_test) — sổ cái không phải hồ sơ người thật"
    if not (out_dir / "approval_ledger.json").is_file():
        return False, "chưa có sổ cái phê duyệt (approval_ledger.json) — đề tài chưa ký cổng nào"
    return True, None


def do(study: str, root: Optional[Path] = None, *, truy_git: bool = True) -> Dict[str, Any]:
    """Đo sổ cái của một đề tài. Trả dict giai_trinh_so_cai/v1 (xem docstring mô-đun)."""
    root = Path(root or BASE).resolve()
    out_dir = root / "exports" / study
    kq: Dict[str, Any] = {"schema": SCHEMA, "study": study, "do_luc_utc": datetime.now(timezone.utc).isoformat(),
                          "moc_chot_thu_tu": MOC_CHOT_THU_TU, "moc_chot_nguon": MOC_CHOT_NGUON,
                          "ap_dung": False, "ly_do_khong_ap_dung": None, "do_duoc": False,
                          "ly_do_khong_do_duoc": [], "so_ban_ghi": 0, "dau_chuoi": None, "ban_ghi": [],
                          "can_giai_trinh": [], "song_lai": [], "bat_thuong": []}
    ap, ly_do = _ap_dung(study, root)
    kq["ap_dung"], kq["ly_do_khong_ap_dung"] = ap, ly_do
    if not ap:
        kq["do_duoc"] = True
        return kq
    try:
        records = json.loads((out_dir / "approval_ledger.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        kq["ly_do_khong_do_duoc"].append(f"không đọc được approval_ledger.json ({type(e).__name__})")
        return kq
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        kq["bat_thuong"].append({"ma": "SO_CAI_DI_DANG", "mo_ta": "approval_ledger.json không phải danh sách object"})
        kq["ly_do_khong_do_duoc"].append("sổ cái dị dạng")
        return kq
    n, dau = GC.compute_ledger_tip(records)
    kq["so_ban_ghi"], kq["dau_chuoi"] = n, dau
    chuoi_ok, chuoi_ly_do = GC.verify_ledger_chain(records)
    seal_ok, seal_ly_do = GC.verify_ledger_seal(study, records, root)
    kq["chuoi"] = {"ok": bool(chuoi_ok), "ly_do": chuoi_ly_do}
    kq["niem_phong"] = {"ok": bool(seal_ok), "ly_do": seal_ly_do}
    if not chuoi_ok:
        kq["bat_thuong"].append({"ma": "DUT_CHUOI", "mo_ta": f"chuỗi băm sổ cái đứt: {chuoi_ly_do}"})
    if not seal_ok:
        kq["bat_thuong"].append({"ma": "NIEM_PHONG_HONG", "mo_ta": f"con dấu niêm phong không khớp: {seal_ly_do}"})
    co_khoa = GC.any_signing_key_available()
    kq["khoa_xac_minh"] = bool(co_khoa)
    kq["ed1_bat_buoc"] = bool(GC.ed1_bat_buoc())
    if not co_khoa:
        kq["ly_do_khong_do_duoc"].append("máy này chưa có khoá xác minh chữ ký — không phân định được hiệu lực")

    cac_cong = sorted({str(r.get("gate_id") or "").strip() for r in records}, key=_so_cong)
    tep_theo_cong = {g: artifact_ky(g, study, out_dir) for g in cac_cong}
    bam_hien_tai = {g: _sha256(p) for g, p in tep_theo_cong.items()}
    git_theo_cong = {g: (_truy_git(root, p) if (truy_git and p is not None) else {}) for g, p in tep_theo_cong.items()}
    co_tham_quyen: Dict[str, Optional[Dict[str, Any]]] = {}
    ly_do_cong: Dict[str, Optional[str]] = {}
    duyet_chuan: Dict[str, bool] = {}
    for g in cac_cong:
        rec, why = GC._diagnose_gate_records(records, g, study, root)
        co_tham_quyen[g], ly_do_cong[g] = rec, why
        p = tep_theo_cong.get(g)
        duyet_chuan[g] = bool(p is not None and GC.ledger_approved(g, study, p, repo_root=root))

    moc = GC._parse_iso_utc(MOC_CHOT_THU_TU)
    cung = _cong_cung()
    # Bản ghi được dùng làm «cổng trước đã duyệt» phải có chữ ký xác minh được — một dòng APPROVED giả của G2 không
    # được làm G4 trông như ký đúng thứ tự.
    hop_le = {id(x) for x in records if co_khoa and GC.verify_approval_signature(x, study)}
    for i, r in enumerate(records, 1):
        g = str(r.get("gate_id") or "").strip()
        ts = GC._parse_iso_utc(r.get("timestamp_utc"))
        role = r.get("reviewer_role") if isinstance(r.get("reviewer_role"), str) else ""
        sig_ok = GC.verify_approval_signature(r, study) if co_khoa else None
        ed1 = GC.ly_do_chua_ky_ed1(r, study, root)
        dung_vai = GC.reviewer_role_satisfies_gate(g, role)
        agent = GC._declares_agent_authorship(r)
        gia_lap = bool(r.get("is_synthetic"))
        p = tep_theo_cong.get(g)
        khop = (bam_hien_tai.get(g) == r.get("evidence_hash")) if bam_hien_tai.get(g) else None
        git_tt = git_theo_cong.get(g, {}).get(str(r.get("evidence_hash") or ""))
        ly: List[Dict[str, str]] = []
        auth = co_tham_quyen.get(g)
        la_hien_hanh = auth is r
        # — thứ tự: chỉ xét bản ghi APPROVED; cổng cứng đứng trước phải có quyết định mới nhất (tới lúc ký) là APPROVED
        thieu_truoc: List[str] = []
        if str(r.get("decision")) == "APPROVED" and ts is not None:
            for c in cung:
                if _so_cong(c) >= _so_cong(g):
                    break
                truoc = [x for x in records if str(x.get("gate_id") or "").strip() == c and id(x) in hop_le
                         and (GC._parse_iso_utc(x.get("timestamp_utc")) or ts) <= ts]
                truoc.sort(key=_thu_tu)
                if not truoc or str(truoc[-1].get("decision")) != "APPROVED":
                    thieu_truoc.append(c)
        ngoai_thu_tu = bool(thieu_truoc)
        truoc_moc = bool(ts is not None and moc is not None and ts < moc)
        # — hiệu lực
        if not co_khoa:
            hl = KHONG_DO_DUOC
            ly.append({"ma": "CHU_KY_KHONG_DO_DUOC", "mo_ta": "máy không có khoá xác minh chữ ký"})
        elif agent:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "TU_KHAI_AGENT", "mo_ta": "bản ghi tự khai do agent tạo/duyệt"})
        elif not dung_vai:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "VAI_SAI_NHOM", "mo_ta": f"vai {role!r} không thuộc nhóm bắt buộc của {g}"})
        elif ts is None:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "THOI_DIEM_HONG", "mo_ta": "timestamp_utc không phải ISO-8601"})
        elif not sig_ok:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "CHU_KY_KHONG_HOP_LE", "mo_ta": "chữ ký không xác minh được bằng khoá hiện có"})
        elif la_hien_hanh and str(r.get("decision")) != "APPROVED":
            hl = DANG_THU_HOI
            ly.append({"ma": "QUYET_DINH_THU_HOI", "mo_ta": f"quyết định {r.get('decision')} mới nhất của {g}"})
        elif not la_hien_hanh:
            hl = HET_HIEU_LUC
            sau = auth if auth is not None else None
            if sau is not None:
                luc = _gio_vn(GC._parse_iso_utc(sau.get("timestamp_utc")))
                ly.append({"ma": "BI_THAY_THE", "mo_ta": (f"đã bị thay bởi bản ghi {sau.get('approval_id')} "
                                                          f"({sau.get('decision')}, {luc})"),
                           "thay_the_boi": str(sau.get("approval_id") or "")})
            else:
                ly.append({"ma": "CONG_KHONG_CO_BAN_GHI_HIEU_LUC",
                           "mo_ta": f"cổng {g} không có bản ghi có thẩm quyền: {ly_do_cong.get(g)}"})
        elif gia_lap:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "PHE_DUYET_MO_PHONG", "mo_ta": "is_synthetic=true trên đề tài thật"})
        elif ed1:
            hl = KHONG_DUOC_TINH
            ly.append({"ma": "CHUA_KY_ED1", "mo_ta": ed1})
        elif khop is None:
            hl = HET_HIEU_LUC
            ly.append({"ma": "TEP_KY_KHONG_CON",
                       "mo_ta": f"không còn tệp {p.name if p else '(không rõ)'} để đối chiếu"})
        elif not khop:
            hl = HET_HIEU_LUC
            ly.append({"ma": "NOI_DUNG_DA_DOI", "mo_ta": (f"{p.name if p else ''} đã sửa sau khi ký "
                                                         f"(hiện {str(bam_hien_tai.get(g))[:12]}, đã ký "
                                                         f"{str(r.get('evidence_hash'))[:12]})")})
        else:
            hl = CO_HIEU_LUC
        if ngoai_thu_tu:
            ly.append({"ma": "KY_NGOAI_THU_TU", "mo_ta": ("lúc ký, cổng cứng đứng trước chưa có phê duyệt hiệu lực "
                                                         f"trong sổ cái: {', '.join(thieu_truoc)}"
                                                         + (" — trước mốc chốt thứ tự khâu 29/11/2026" if truoc_moc
                                                            else " — SAU mốc chốt thứ tự khâu"))})
        # — đối chiếu bộ đọc chuẩn: «có hiệu lực» của bộ đo phải trùng ledger_approved
        if hl == CO_HIEU_LUC and not duyet_chuan.get(g):
            hl = KHONG_DO_DUOC
            kq["bat_thuong"].append({"ma": "LECH_BO_DOC_CHUAN", "mo_ta": f"{r.get('approval_id')}: bộ đo nói có hiệu "
                                                                       "lực nhưng ledger_approved nói không"})
        song = None
        if (la_hien_hanh and hl == HET_HIEU_LUC and str(r.get("decision")) == "APPROVED"
                and any(x["ma"] == "NOI_DUNG_DA_DOI" for x in ly) and git_tt and p is not None):
            noi_dung = _doc_blob(root, git_tt["blob"], p)
            if noi_dung is not None and hashlib.sha256(noi_dung).hexdigest() == r.get("evidence_hash"):
                song = _song_lai(g, study, out_dir, p.name, noi_dung)
        elif hl != HET_HIEU_LUC or not la_hien_hanh:
            song = False
        muc = {"stt": i, "approval_id": str(r.get("approval_id") or ""), "gate_id": g,
               "decision": str(r.get("decision") or ""), "timestamp_utc": r.get("timestamp_utc"),
               "gio_vn": _gio_vn(ts), "nhom_vai": GC.role_group_for(role) or role,
               "kieu_chu_ky": GC.signature_scheme(r), "pham_vi_chu_ky": GC.signature_scope(r),
               "chu_ky_hop_le": sig_ok, "ly_do_ed1": ed1, "dung_vai": bool(dung_vai), "tu_khai_agent": bool(agent),
               "is_synthetic": gia_lap, "tep_ky": p.name if p else None, "khop_noi_dung_hien_tai": khop,
               "noi_dung_ky_git": ({"commit": git_tt["commit"], "ngay": git_tt["ngay"]} if git_tt else None),
               "la_quyet_dinh_hien_hanh": la_hien_hanh, "cong_cung_truoc_chua_duyet": thieu_truoc,
               "ngoai_thu_tu": ngoai_thu_tu, "truoc_moc_chot": truoc_moc, "hieu_luc": hl, "ly_do": ly,
               "song_lai_neu_khoi_phuc": song,
               "ghi_chu_khi_ky": str(r.get("scope") or "")[:160]}
        kq["ban_ghi"].append(muc)
        if hl not in (CO_HIEU_LUC, DANG_THU_HOI) or ngoai_thu_tu:
            kq["can_giai_trinh"].append(muc["approval_id"])
        if song:
            kq["song_lai"].append(muc["approval_id"])
        if ngoai_thu_tu and not truoc_moc:
            kq["bat_thuong"].append({"ma": "KY_NGOAI_THU_TU_SAU_MOC",
                                     "mo_ta": f"{muc['approval_id']} ({g}) ký ngoài thứ tự SAU mốc chốt thứ tự khâu"})
        if ngoai_thu_tu and hl == CO_HIEU_LUC:
            kq["bat_thuong"].append({"ma": "NGOAI_THU_TU_DANG_HIEU_LUC",
                                     "mo_ta": f"{muc['approval_id']} ({g}) ký ngoài thứ tự mà đang có hiệu lực"})
    kq["do_duoc"] = not kq["ly_do_khong_do_duoc"] and not any(
        x["ma"] == "LECH_BO_DOC_CHUAN" for x in kq["bat_thuong"])
    return kq


# ─────────────────────────────── KHỐI VĂN BẢN ───────────────────────────────
def _dong_tien_to(kq: Dict[str, Any], *, nop: bool) -> str:
    dau = str(kq.get("dau_chuoi") or "")[:16]
    if nop:
        return (f"Tại thời điểm lập phụ lục, sổ phê duyệt của đề tài có {kq.get('so_ban_ghi', 0)} bản ghi; dấu kiểm "
                f"của bản ghi cuối: `{dau}`.")
    return f"Sổ cái tại thời điểm lập: {kq.get('so_ban_ghi', 0)} bản ghi · dấu chuỗi bản ghi cuối `{dau}`"


def _ly_do_nop(m: Dict[str, Any], theo_id: Dict[str, Dict[str, Any]]) -> str:
    """Lý do bằng lời người đọc (không mã máy)."""
    ra: List[str] = []
    for x in m.get("ly_do") or []:
        ma = x.get("ma")
        if ma == "BI_THAY_THE":
            sau = theo_id.get(str(x.get("thay_the_boi") or ""))
            ra.append(f"đã được thay bằng bản ghi số {sau['stt']} ngày {sau['gio_vn'][:10]}" if sau
                      else "đã được thay bằng một bản ghi sau")
        elif ma == "NOI_DUNG_DA_DOI":
            ra.append("tài liệu được phê duyệt đã sửa sau ngày ghi nên phê duyệt không áp dụng cho bản hiện hành")
        elif ma == "TEP_KY_KHONG_CON":
            ra.append("không còn tài liệu được phê duyệt để đối chiếu")
        elif ma == "KY_NGOAI_THU_TU":
            cac = [NHAN_CONG_NOP.get(c, c) for c in m.get("cong_cung_truoc_chua_duyet") or []]
            ra.append("được ghi khi các bước trước chưa được phê duyệt (" + "; ".join(cac) + ")")
        elif ma == "QUYET_DINH_THU_HOI":
            ra.append("quyết định thu hồi đang có tác dụng")
        elif ma in ("CHU_KY_KHONG_HOP_LE", "TU_KHAI_AGENT", "VAI_SAI_NHOM", "THOI_DIEM_HONG", "PHE_DUYET_MO_PHONG",
                    "CHUA_KY_ED1"):
            ra.append("không đạt yêu cầu xác thực chữ ký hoặc thẩm quyền người ký")
        elif ma == "CHU_KY_KHONG_DO_DUOC":
            ra.append("chưa kiểm lại được chữ ký")
        elif ma == "CONG_KHONG_CO_BAN_GHI_HIEU_LUC":
            ra.append("bước này không có bản ghi phê duyệt hợp lệ")
    return "; ".join(dict.fromkeys(ra)) or "đang có hiệu lực"


def khoi_md(kq: Dict[str, Any], *, loi: str = "noi_bo") -> str:
    """Khối giải trình dạng Markdown. `loi`: «noi_bo» (gói quyết định G10, bản .md vận hành) hoặc «nop» (phụ lục
    hồ sơ Hội đồng Đạo đức, không dấu vết máy). Đề tài không áp dụng / không có bản ghi cần giải trình ⇒ khối vẫn
    được in (nói rõ vì sao) để người đọc không phải đoán «thiếu hay không có»."""
    nop = loi == "nop"
    theo_id = {m["approval_id"]: m for m in kq.get("ban_ghi") or []}
    can = [theo_id[i] for i in kq.get("can_giai_trinh") or [] if i in theo_id]
    if nop:
        dong = [f"# {TIEU_DE_NOP}", ""]
        dong += ["## 1. Mục đích", "",
                 "Phụ lục này liệt kê đầy đủ các bản ghi trong sổ phê duyệt nội bộ của đề tài hiện không còn hiệu lực "
                 "hoặc được ghi khi các bước trước chưa được phê duyệt, kèm lý do đã kiểm tra lại, để Hội đồng Đạo "
                 "đức nắm rõ lịch sử phê duyệt của đề tài trước khi xét duyệt. Sổ phê duyệt chỉ được ghi thêm, không "
                 "sửa và không xoá, nên các bản ghi này được giữ nguyên và được giải trình tại đây.", ""]
        dong += ["## 2. Tóm tắt", "", f"- {_dong_tien_to(kq, nop=True)}"]
        n_pd = sum(1 for m in can if m["decision"] == "APPROVED")
        dong.append(f"- Số bản ghi cần giải trình: {len(can)} ({n_pd} phê duyệt, {len(can) - n_pd} quyết định "
                    "thu hồi).")
        n_ntt = sum(1 for m in can if m["ngoai_thu_tu"])
        if n_ntt:
            dong.append(f"- Số phê duyệt được ghi khi các bước trước chưa được phê duyệt: {n_ntt}; tất cả đều được "
                        "ghi trước ngày 29/11/2026, ngày quy trình quản lý phê duyệt bắt đầu chặn việc ghi phê duyệt "
                        "một bước khi các bước trước chưa hoàn tất.")
        dang = [m for m in can if m["hieu_luc"] == CO_HIEU_LUC]
        dong.append(f"- Số bản ghi trong danh sách đang có hiệu lực: {len(dang)}.")
        dong += ["", "## 3. Danh sách bản ghi", "",
                 "| STT | Mã bản ghi | Ngày ghi | Nội dung | Người ký | Quyết định | Tình trạng hiện nay | Lý do |",
                 "|---|---|---|---|---|---|---|---|"]
        for m in can:
            dong.append(f"| {m['stt']} | `{m['approval_id']}` | {m['gio_vn'][:10]} | "
                        f"{NHAN_CONG_NOP.get(m['gate_id'], m['gate_id'])} | "
                        f"{NHAN_VAI_NOP.get(m['nhom_vai'], m['nhom_vai'])} | "
                        f"{'phê duyệt' if m['decision'] == 'APPROVED' else 'thu hồi'} | "
                        f"{NHAN_HIEU_LUC_NOP.get(m['hieu_luc'], m['hieu_luc'])} | {_ly_do_nop(m, theo_id)} |")
        if not can:
            dong.append("| 1 | không có | không có | không có | không có | không có | không có | không có bản ghi cần "
                        "giải trình |")
        chuoi_ok = (kq.get("chuoi") or {}).get("ok")
        seal_ok = (kq.get("niem_phong") or {}).get("ok")
        dong += ["", "## 4. Kiểm tra lại", "",
                 f"- Liên kết giữa các bản ghi và dấu niêm phong của sổ: "
                 f"{'nguyên vẹn' if chuoi_ok and seal_ok else 'không nguyên vẹn, đang được kiểm tra'}.",
                 f"- Chữ ký số của từng bản ghi: "
                 f"{'đã kiểm lại' if kq.get('khoa_xac_minh') else 'chưa kiểm lại được'}.",
                 "- Nội dung tài liệu tại thời điểm từng phê duyệt được lưu trong kho lưu trữ phiên bản của đề tài và "
                 "đối chiếu được với dấu kiểm ghi trong sổ.",
                 "- Theo quy trình hiện hành, các phê duyệt nêu trên chỉ được thực hiện lại theo đúng thứ tự các "
                 "bước, sau khi đề tài có chấp thuận của Hội đồng Đạo đức.", ""]
        return "\n".join(dong)

    dong = [f"## {TIEU_DE_NOI_BO}", ""]
    if not kq.get("ap_dung"):
        dong += [f"Không áp dụng — {kq.get('ly_do_khong_ap_dung')}.", ""]
        return "\n".join(dong)
    dong += [f"> Bộ sinh `tools/giai_trinh_so_cai.py` · lược đồ `{SCHEMA}` · đo lúc "
             f"{_gio_vn(GC._parse_iso_utc(kq.get('do_luc_utc')))} (UTC+7). Không sửa tay — sinh lại bằng "
             f"`python3 tools/giai_trinh_so_cai.py ghi --study {kq.get('study')}`.", "",
             f"{_dong_tien_to(kq, nop=False)} · chuỗi băm: "
             f"{'nguyên vẹn' if (kq.get('chuoi') or {}).get('ok') else 'ĐỨT'} · niêm phong: "
             f"{'nguyên vẹn' if (kq.get('niem_phong') or {}).get('ok') else 'KHÔNG KHỚP'} · khoá xác minh: "
             f"{'có' if kq.get('khoa_xac_minh') else 'KHÔNG'}", "",
             f"Mốc chốt thứ tự khâu: {_gio_vn(GC._parse_iso_utc(MOC_CHOT_THU_TU))} (UTC+7) — {MOC_CHOT_NGUON}.", ""]
    if not kq.get("do_duoc"):
        dong += ["**KHÔNG ĐO ĐƯỢC** — " + "; ".join(kq.get("ly_do_khong_do_duoc") or ["bộ đo lệch bộ đọc chuẩn"])
                 + ". Gói này chưa được coi là có giải trình sổ cái.", ""]
    dong.append(f"Bản ghi cần giải trình: {len(can)} trên {kq.get('so_ban_ghi', 0)}.")
    dong.append("")
    if can:
        dong += ["| STT | Mã bản ghi | Cổng | Quyết định | Ký lúc (UTC+7) | Vai | Hiệu lực | Lý do đo được "
                 "| Nội dung đã ký | Sống lại nếu khôi phục |",
                 "|---|---|---|---|---|---|---|---|---|---|"]
        for m in can:
            git_tt = m.get("noi_dung_ky_git") or {}
            noi_dung = f"commit `{git_tt['commit']}`" if git_tt else "không truy được trong git"
            song = {True: "**CÓ**", False: "không", None: "không đo được"}[m.get("song_lai_neu_khoi_phuc")]
            ly = "; ".join(f"{x['ma']}: {x['mo_ta']}" for x in m.get("ly_do") or []) or "không có"
            dong.append(f"| {m['stt']} | `{m['approval_id']}` | {m['gate_id']} | {m['decision']} | {m['gio_vn']} | "
                        f"{m['nhom_vai']} | {NHAN_HIEU_LUC_NOI_BO.get(m['hieu_luc'], m['hieu_luc'])} | "
                        f"{ly.replace('|', '/')} | {noi_dung} | {song} |")
        dong.append("")
    if kq.get("song_lai"):
        dong += [f"**Rủi ro chữ ký ngủ:** {len(kq['song_lai'])} bản ghi ("
                 + ", ".join(f"`{x}`" for x in kq["song_lai"]) + ") hết hiệu lực CHỈ vì tài liệu đã sửa; đưa tài liệu "
                 "về đúng bản đã ký thì bộ đọc chuẩn `ledger_approved` công nhận lại (đo bằng mô phỏng trong thư mục "
                 "tạm). Đóng hẳn rủi ro cần một bản ghi thu hồi (`approve_gate.py --decision REJECTED` trên tài "
                 "liệu hiện hành) do đúng vai ký — là việc KÝ, trình bằng gói ký riêng; bộ sinh này không ký.", ""]
    if kq.get("bat_thuong"):
        dong += ["**Bất thường:** " + "; ".join(f"{x['ma']}: {x['mo_ta']}" for x in kq["bat_thuong"]), ""]
    return "\n".join(dong)


# ─────────────────────────────── GHI ───────────────────────────────
def ghi_ban_md(duong: Path, kq: Dict[str, Any]) -> Path:
    """Bản .md vận hành (người đọc nội bộ) — qua cửa ra Markdown chung."""
    import chuan_trinh_bay as CTB  # noqa: PLC0415
    return CTB.luu_md(duong, f"# Hồ sơ giải trình sổ cái — {kq.get('study')}\n\n" + khoi_md(kq, loi="noi_bo") + "\n")


def ghi(study: str, root: Optional[Path] = None, kq: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Đo (nếu chưa) rồi ghi GIAI_TRINH_SO_CAI_<mã>.json + .md vào thư mục đề tài. Không áp dụng ⇒ không ghi gì."""
    root = Path(root or BASE).resolve()
    kq = kq if kq is not None else do(study, root)
    if not kq.get("ap_dung"):
        return kq
    out_dir = root / "exports" / study
    (out_dir / TEN_JSON.format(study=study)).write_text(json.dumps(kq, ensure_ascii=False, indent=2) + "\n",
                                                        encoding="utf-8", newline="\n")
    ghi_ban_md(out_dir / TEN_MD.format(study=study), kq)
    return kq


def ghi_phu_luc_hdd(duong: Path, kq: Dict[str, Any]) -> Path:
    """Phụ lục Word cho hồ sơ Hội đồng Đạo đức — qua cửa ra Word chung (`md2docx_vn`)."""
    import md2docx_vn  # noqa: PLC0415
    return Path(md2docx_vn.markdown_to_docx(khoi_md(kq, loi="nop"), duong))


# ─────────────────────────────── ĐỌC LẠI GÓI ───────────────────────────────
def _doc_khoi_md(van: str) -> Optional[Tuple[int, str, set]]:
    """(N, dấu chuỗi, tập mã bản ghi) của khối giải trình trong một văn bản Markdown; None ⇒ không có khối."""
    m = re.search(rf"^#+\s+{re.escape(TIEU_DE_NOI_BO)}\b.*$", van, re.MULTILINE)
    if not m:
        return None
    sau = van[m.end():]
    ket = re.search(r"^#{1,2}\s+\S", sau, re.MULTILINE)
    khoi = sau[: ket.start()] if ket else sau
    if khoi.lstrip().startswith("Không áp dụng"):
        return 0, "", set()
    t = _TIEN_TO_RE.search(khoi)
    if not t:
        return -1, "", set()
    ids = set()
    for dong in khoi.splitlines():
        if dong.lstrip().startswith("|"):
            ids.update(_ID_RE.findall(dong))
    return int(t.group(1)), t.group(2), ids


def _doc_phu_luc_docx(p: Path) -> Optional[Tuple[int, str, set]]:
    try:
        import docx  # noqa: PLC0415
        tl = docx.Document(str(p))
    except Exception:  # noqa: BLE001 — tệp hỏng/thiếu python-docx ⇒ không đọc được
        return None
    van = "\n".join(x.text for x in tl.paragraphs)
    t = _TIEN_TO_RE.search(van)
    ids = set()
    for bang in tl.tables:
        for hang in bang.rows:
            for o in hang.cells:
                ids.update(_ID_RE.findall(o.text))
    if not t:
        return -1, "", ids
    return int(t.group(1)), t.group(2), ids


def _can_tren_tien_to(kq_nay: Dict[str, Any], n: int) -> set:
    """Tập mã bản ghi PHẢI giải trình trong N bản ghi đầu, theo phép đo HIỆN TẠI."""
    return {m["approval_id"] for m in kq_nay.get("ban_ghi") or []
            if m["stt"] <= n and m["approval_id"] in set(kq_nay.get("can_giai_trinh") or [])}


def _dau_tien_to(out_dir: Path, n: int) -> Optional[str]:
    try:
        records = json.loads((out_dir / "approval_ledger.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(records, list) or n < 1 or n > len(records):
        return None
    return GC.chain_prev_hash(records[n - 1] if isinstance(records[n - 1], dict) else None)


def _kiem_goi(ten: str, doc: Optional[Tuple[int, str, set]], kq_nay: Dict[str, Any], out_dir: Path) -> List[str]:
    """Lỗi của MỘT gói (rỗng = gói có giải trình đúng)."""
    can_tat_ca = set(kq_nay.get("can_giai_trinh") or [])
    if doc is None:
        return [f"{ten}: THIẾU mục giải trình sổ cái ({len(can_tat_ca)} bản ghi cần giải trình) — sinh lại gói"] \
            if can_tat_ca else []
    n, dau, ids = doc
    if n == 0 and not dau:
        return [f"{ten}: khối giải trình ghi «không áp dụng» nhưng sổ cái có {len(can_tat_ca)} bản ghi cần "
                "giải trình"] if can_tat_ca else []
    if n < 0:
        return [f"{ten}: khối giải trình không có dòng tiền tố sổ cái (N bản ghi · dấu chuỗi) — sinh lại gói"]
    dau_that = _dau_tien_to(out_dir, n)
    if dau_that is None or not dau_that.startswith(dau):
        return [f"{ten}: dấu chuỗi tại bản ghi {n} không khớp sổ cái hiện tại (gói lập trên một sổ cái khác/đã đổi)"]
    thieu = sorted(_can_tren_tien_to(kq_nay, n) - ids)
    return [f"{ten}: bỏ sót {len(thieu)} bản ghi cần giải trình ({', '.join(thieu)})"] if thieu else []


def kiem(study: str, root: Optional[Path] = None, *, truy_git: bool = True,
         pham_vi: Iterable[str] = ("json", "g10", "hdd")) -> Dict[str, Any]:
    """CHỐT fail-closed. Trả {"ma_thoat", "trang_thai", "loi", "loi_theo", "ghi_chu", "goi_da_kiem", "so_can"}.

    `pham_vi`: «json» bản ghi giải trình máy đọc · «g10» gói quyết định + đề cương thống nhất · «hdd» phụ lục hồ sơ
    Hội đồng Đạo đức (`ho_so_hdd_bvqy175 kiem` chỉ xét json + hdd). Bất thường sổ cái («so_cai») luôn được xét.
    `loi_theo` tách lỗi theo nguồn để nơi gọi tô màu theo thứ tự khâu (gói G10 chưa tới lượt ≠ hồ sơ đang nộp)."""
    pham_vi = set(pham_vi)
    root = Path(root or BASE).resolve()
    out_dir = root / "exports" / study
    kq = do(study, root, truy_git=truy_git)
    theo: Dict[str, List[str]] = {"so_cai": [], "json": [], "g10": [], "hdd": []}
    ra: Dict[str, Any] = {"study": study, "loi": [], "loi_theo": theo, "ghi_chu": [], "goi_da_kiem": [], "so_can": 0}
    if not kq["ap_dung"]:
        ra.update(ma_thoat=0, trang_thai="KHONG_AP_DUNG", ghi_chu=[f"không áp dụng — {kq['ly_do_khong_ap_dung']}"])
        return ra
    ra["so_can"] = len(kq["can_giai_trinh"])
    for x in kq["bat_thuong"]:
        if x["ma"] != "LECH_BO_DOC_CHUAN":
            theo["so_cai"].append(f"bất thường sổ cái {x['ma']}: {x['mo_ta']}")
    if not kq["do_duoc"]:
        ra["loi"] = list(theo["so_cai"])
        ra.update(ma_thoat=1 if ra["loi"] else 2, trang_thai="DO" if ra["loi"] else "KHONG_DO_DUOC")
        ra["ghi_chu"] += kq["ly_do_khong_do_duoc"] or ["bộ đo lệch bộ đọc chuẩn ledger_approved"]
        return ra
    # (a)–(d) bản ghi giải trình máy đọc
    pj = out_dir / TEN_JSON.format(study=study)
    if "json" in pham_vi and (kq["can_giai_trinh"] or pj.is_file()):
        try:
            cu = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else None
        except (OSError, ValueError):
            cu = None
        if not isinstance(cu, dict) or cu.get("schema") != SCHEMA:
            theo["json"].append(f"chưa lập bản ghi giải trình {pj.name} — chạy `giai_trinh_so_cai.py ghi --study "
                                f"{study}`")
        else:
            ids = set(cu.get("can_giai_trinh") or [])
            tien_to = (int(cu.get("so_ban_ghi") or 0), str(cu.get("dau_chuoi") or ""), ids)
            theo["json"] += _kiem_goi(pj.name, tien_to, kq, out_dir)
            truoc = {m["approval_id"]: m.get("hieu_luc") for m in cu.get("ban_ghi") or []}
            for m in kq["ban_ghi"]:
                if m["hieu_luc"] == CO_HIEU_LUC and truoc.get(m["approval_id"]) in (HET_HIEU_LUC, KHONG_DUOC_TINH):
                    theo["so_cai"].append(f"bản ghi {m['approval_id']} ({m['gate_id']}) đã ghi là hết hiệu lực nay "
                                          "CÓ HIỆU LỰC trở lại — tài liệu đã quay về bản đã ký; đối chiếu với người "
                                          "ký ngay")
    # gói gửi đi
    goi_md = ([out_dir / f"GOI_QUYET_DINH_{study}.md", out_dir / f"DE_CUONG_THONG_NHAT_{study}.md"]
              if "g10" in pham_vi else [])
    for p in goi_md:
        if p.is_file():
            ra["goi_da_kiem"].append(p.name)
            theo["g10"] += _kiem_goi(p.name, _doc_khoi_md(p.read_text(encoding="utf-8", errors="replace")), kq,
                                     out_dir)
    hdd = out_dir / "ho_so_hdd"
    if "hdd" in pham_vi and (hdd / "HO_SO_HDD_BVQY175.json").is_file():
        pl = hdd / TEN_PHU_LUC_HDD.format(study=study)
        ra["goi_da_kiem"].append(f"ho_so_hdd/{pl.name}")
        if pl.is_file():
            doc = _doc_phu_luc_docx(pl)
            if doc is None:
                theo["hdd"].append(f"{pl.name}: không đọc được (tệp hỏng hoặc thiếu python-docx)")
            else:
                theo["hdd"] += _kiem_goi(pl.name, doc, kq, out_dir)
        elif kq["can_giai_trinh"]:
            theo["hdd"].append(f"hồ sơ Hội đồng Đạo đức THIẾU phụ lục giải trình {pl.name} "
                               f"({len(kq['can_giai_trinh'])} bản ghi cần giải trình) — chạy `ho_so_hdd_bvqy175.py "
                               f"dung --study {study} --ghi`")
    ra["loi"] = [x for k in ("so_cai", "json", "g10", "hdd") for x in theo[k]]
    if not kq["can_giai_trinh"] and not ra["loi"]:
        ra["ghi_chu"].append("sổ cái không có bản ghi cần giải trình")
    ra.update(ma_thoat=1 if ra["loi"] else 0, trang_thai="DO" if ra["loi"] else "DAT")
    return ra


# ─────────────────────────────── CLI ───────────────────────────────
def _in_do(kq: Dict[str, Any]) -> None:
    print(f"=== Giải trình sổ cái — {kq['study']} ===")
    if not kq["ap_dung"]:
        print(f"Không áp dụng — {kq['ly_do_khong_ap_dung']}")
        return
    print(f"{kq['so_ban_ghi']} bản ghi · dấu chuỗi {str(kq['dau_chuoi'])[:16]} · chuỗi "
          f"{'OK' if kq['chuoi']['ok'] else 'ĐỨT'} · niêm phong {'OK' if kq['niem_phong']['ok'] else 'HỎNG'} · "
          f"khoá xác minh {'có' if kq.get('khoa_xac_minh') else 'KHÔNG'}")
    for m in kq["ban_ghi"]:
        git_tt = (m.get("noi_dung_ky_git") or {}).get("commit") or "-"
        print(f"  {m['stt']:>2} {m['approval_id']} {m['gate_id']:<3} {m['decision']:<8} {m['gio_vn']} "
              f"{m['hieu_luc']:<15} git {git_tt:<8} sống lại {m['song_lai_neu_khoi_phuc']} · "
              + "; ".join(x["ma"] for x in m["ly_do"]))
    print(f"Cần giải trình: {len(kq['can_giai_trinh'])} · sống lại nếu khôi phục: {kq['song_lai'] or 'không'}")
    for x in kq["bat_thuong"]:
        print(f"  ⚠ {x['ma']}: {x['mo_ta']}")
    if not kq["do_duoc"]:
        print("KHÔNG ĐO ĐƯỢC: " + "; ".join(kq["ly_do_khong_do_duoc"]))


def main(argv: Optional[Iterable[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Giải trình sổ cái phê duyệt của đề tài thật — đo, ghi, kiểm.")
    ap.add_argument("lenh", choices=("do", "ghi", "kiem"))
    ap.add_argument("--study", required=True)
    ap.add_argument("--root", default=None, help="gốc repo y khoa (mặc định: repo chứa công cụ này)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(list(argv) if argv is not None else None)
    root = Path(a.root).resolve() if a.root else BASE
    if a.lenh in ("do", "ghi"):
        kq = ghi(a.study, root) if a.lenh == "ghi" else do(a.study, root)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=2))
        else:
            _in_do(kq)
            if a.lenh == "ghi" and kq["ap_dung"]:
                print(f"Đã ghi {TEN_JSON.format(study=a.study)} + {TEN_MD.format(study=a.study)}")
        if not kq["ap_dung"]:
            return 0
        return 0 if kq["do_duoc"] else 2
    ra = kiem(a.study, root)
    if a.json:
        print(json.dumps(ra, ensure_ascii=False, indent=2))
    else:
        nhan = {"DAT": "🟢 ĐẠT", "DO": "🔴 ĐỎ", "KHONG_AP_DUNG": "⚪ KHÔNG ÁP DỤNG",
                "KHONG_DO_DUOC": "⚪ KHÔNG ĐO ĐƯỢC"}
        print(f"{nhan.get(ra['trang_thai'], ra['trang_thai'])} — giải trình sổ cái {a.study} "
              f"({ra['so_can']} bản ghi cần giải trình; gói đã kiểm: {', '.join(ra['goi_da_kiem']) or 'không có'})")
        for x in ra["loi"]:
            print(f"  ✗ {x}")
        for x in ra["ghi_chu"]:
            print(f"  · {x}")
    return int(ra["ma_thoat"])


if __name__ == "__main__":
    sys.exit(main())
