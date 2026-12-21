#!/usr/bin/env python3
"""SỔ CÁI CỔNG B (ghi EBM_MASTER) — chuỗi băm prev_hash + con dấu niêm phong; sửa tay sổ ⇒ 🔴 (F9, 21/12/2026).

VÌ SAO CÓ. Đánh giá khoá cổng 21/12/2026 (`audit/DANH-GIA-KHOA-CONG-KHOA-HE-THONG_20261221.md` của repo gốc, F9 · P2):
Cổng B lâm sàng (ghi thẻ chứng cứ vào hub EBM_MASTER, đổi `decision`) không có lớp mật mã nào — chỉ kỷ luật vận hành.
Sổ cái nghiên cứu đã có chuỗi băm + con dấu từ 27/07/2026; công cụ này TÁI DÙNG đúng các hàm đó của `gate_contract`
(`chain_prev_hash` · `compute_ledger_tip` · `write_ledger_seal` · `verify_ledger_seal`) cho sổ Cổng B — không viết lại
phép băm chuỗi hay phép ký.

SỔ CỔNG B THẬT (đo 21/12/2026). `EBM_MASTER/AUDIT_LOG.jsonl` (OneDrive, ngoài git) — nhật ký CHỈ NỐI THÊM của mọi lần
ghi vào hub `EBM_MASTER/EBM_MASTER.json` (643 dòng: 630 DASHBOARD_INGEST · 7 LEDGER_DROP_BATCH · 2 LEDGER_REVERT · …).
Người ghi duy nhất: `EBM_MASTER/tools/audit_log.py::append` (nguồn git: `sync/ebm-master-tools/audit_log.py` của repo
gốc, chép sang bản chạy bằng `tools/dong_bo_cong_cu_hub.py`), gọi từ `ingest_dashboard.py` (thẻ mới vào hàng chờ duyệt)
và `manage_ledger.py` (loại thẻ; từ 21/12 cả đổi `decision`/duyệt một thẻ). Hub là TRẠNG THÁI (sửa được, gộp trùng);
sổ này là LỊCH SỬ ⇒ chuỗi băm đặt ở sổ.

CƠ CHẾ.
  • Bản ghi mới mang `gate_id="CONG_B"`, `prev_hash` = `chain_prev_hash(bản ghi chuỗi đứng trước)` và `evidence_hash` =
    SHA-256 của MỌI trường còn lại (GỒM prev_hash) ở dạng JSON chuẩn hoá. Bản ghi Cổng B không ký từng dòng, nên
    prev_hash phải nằm TRONG evidence_hash: sửa một bản ghi giữa sổ thì vân tay của nó đổi và lan tới đuôi ⇒ lệch con
    dấu — không vá được chỉ bằng cách chép lại prev_hash của dòng kế.
  • Con dấu: `write_ledger_seal("CONG-B-LAM-SANG", chuỗi, repo_root=<hub>/_niem_phong_cong_b)` ký (số bản ghi, vân tay
    đuôi) bằng khoá ký của máy. Tệp: `<hub>/_niem_phong_cong_b/exports/CONG-B-LAM-SANG/approval_ledger.seal.json` (đường
    dẫn do `gate_contract.ledger_seal_path` định — không đổi hàm lõi). Tên «đề tài» riêng ⇒ con dấu này không dùng lại
    được cho sổ của một đề tài thật và ngược lại.
  • MỐC CHUYỂN TIẾP: các dòng cũ không có chuỗi. Không sửa dòng nào; nối MỘT bản ghi mốc
    (MOC_CHUYEN_TIEP_CHUOI_BAM) mang số dòng cũ + SHA-256 NGUYÊN BYTE phần cũ + giải trình. Mốc là mắt xích đầu
    (prev_hash = GENESIS) và được niêm phong; sửa một byte phần cũ ⇒ lệch băm phần cũ ⇒ 🔴.
  • Ghi (`noi_them`) giữ khoá tệp `<hub>/.AUDIT_LOG.khoa`, kiểm sổ TRƯỚC: sổ lành thì nối + niêm phong lại; sổ 🔴 thì
    vẫn nối (không chặn dây chuyền nạp chứng cứ) nhưng KHÔNG niêm phong lại — con dấu cũ giữ nguyên dấu vết sửa tay.

KẾT LUẬN `kiem` (fail-closed — chưa đo được thì không bao giờ xanh):
  🟢 xanh   phần cũ khớp mốc, chuỗi liền, mọi bản ghi sau mốc có chuỗi, con dấu xác minh được và phủ tới đuôi.
  🔴 đỏ     dòng sau mốc không phải JSON / thiếu chuỗi / evidence_hash lệch / prev_hash đứt · phần cũ lệch băm · hai mốc
            · có dòng mang chuỗi mà mất mốc · thiếu con dấu (máy có khoá) · con dấu sai chữ ký, lệch vân tay, hoặc niêm
            phong NHIỀU bản ghi hơn sổ đang có (cắt đuôi).
  ⚪ chưa đo không thấy/không đọc được sổ · chưa dựng mốc · máy không có khoá để xác minh con dấu · còn bản ghi nối SAU
            con dấu chưa được niêm phong (ghi ở máy không có khoá; lần ghi kế ở máy có khoá niêm phong lại).
Mã thoát: 0 xanh · 1 đỏ · 2 chưa đo được · 3 tham số sai / từ chối dựng mốc.

GIỚI HẠN THẬT. Khoá ký nằm trên cùng máy (HMAC đối xứng): lớp này bắt SỬA TAY ngoài công cụ (sửa/xoá/chèn/cắt
dòng), không chống kẻ cố ý dùng khoá qua công cụ. Chỉ phủ SỔ (lịch sử ghi), chưa phủ trạng thái hub
`EBM_MASTER.json` — sửa tay `decision` trong hub mà không qua `manage_ledger.py` thì sổ không thấy. Con dấu là dấu
TOÀN VẸN của máy, không phải quyết định Cổng B: công cụ không ghi Cổng B thay bác sĩ, không đổi decision/gradeLevel,
không sửa dòng cũ.

Lệnh:
  python3 tools/so_cong_b.py kiem [--hub <thư mục EBM_MASTER>] [--json]
  python3 tools/so_cong_b.py moc-chuyen-tiep [--hub <thư mục EBM_MASTER>] [--ap-dung]   # chạy khô mặc định; một lần
Thư viện: `noi_them(hub, ban_ghi)` — `audit_log.append` của hub gọi để nối một bản ghi có chuỗi rồi niêm phong lại.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

_TOOLS = str(Path(__file__).resolve().parent)
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import gate_contract as GC  # noqa: E402

TEN_SO = "AUDIT_LOG.jsonl"
GATE_ID = "CONG_B"
STUDY = "CONG-B-LAM-SANG"
THU_MUC_DAU = "_niem_phong_cong_b"
SU_KIEN_MOC = "MOC_CHUYEN_TIEP_CHUOI_BAM"
TEP_KHOA = ".AUDIT_LOG.khoa"
TRUONG_CHUOI = ("gate_id", "prev_hash", "evidence_hash")
XANH, DO, CHUA_DO = "xanh", "do", "chua_do"
MA_THOAT = {XANH: 0, DO: 1, CHUA_DO: 2}
BIEU_TUONG = {XANH: "🟢", DO: "🔴", CHUA_DO: "⚪"}
GIAI_TRINH_MOC = (
    "Các dòng trước mốc này được ghi trước khi sổ Cổng B có chuỗi băm (F9, đánh giá khoá cổng 21/12/2026). Không dòng "
    "nào bị sửa, xoá hay ghi lại: mốc chỉ neo SHA-256 nguyên byte của toàn bộ phần cũ và số dòng của nó, nên sửa một "
    "byte phần cũ về sau sẽ lệch băm. Từ mốc trở đi mỗi bản ghi mang prev_hash + evidence_hash và sổ được niêm phong "
    "(gate_contract.write_ledger_seal). Mốc là dấu toàn vẹn của máy, không phải quyết định Cổng B của bác sĩ.")


# ───────────────────────────── vị trí hub ─────────────────────────────

def hub_mac_dinh() -> Path:
    """Thư mục hub: biến EBM_MASTER_HUB_DIR → `<repo gốc>/EBM_MASTER` (repo y khoa nằm trong repo gốc) → cây chính
    (`git config ebm.cayChinh`) khi chạy từ worktree ngoài cây OneDrive."""
    env = os.environ.get("EBM_MASTER_HUB_DIR")
    if env:
        return Path(env)
    goc = Path(__file__).resolve().parents[2] / "EBM_MASTER"
    if goc.is_dir():
        return goc
    try:
        r = subprocess.run(["git", "-C", _TOOLS, "config", "ebm.cayChinh"], capture_output=True, text=True,
                           timeout=20)
        cay = (r.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        cay = ""
    if cay and (Path(cay).parent / "EBM_MASTER").is_dir():
        return Path(cay).parent / "EBM_MASTER"
    return goc


def duong_dan_dau(hub: Path) -> Path:
    return GC.ledger_seal_path(STUDY, Path(hub) / THU_MUC_DAU)


# ───────────────────────────── băm ─────────────────────────────

def bam_noi_dung(ban_ghi: Dict[str, Any]) -> str:
    """SHA-256 của mọi trường TRỪ evidence_hash (gồm cả prev_hash, gate_id) ở dạng JSON chuẩn hoá."""
    than = {k: v for k, v in ban_ghi.items() if k != "evidence_hash"}
    chuan = json.dumps(than, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(chuan.encode("utf-8")).hexdigest()


def gan_chuoi(ban_ghi: Dict[str, Any], truoc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Bản sao bản ghi đã gắn gate_id + prev_hash (vân tay bản chuỗi trước, GENESIS nếu là mốc) + evidence_hash."""
    rec = {k: v for k, v in ban_ghi.items() if k not in TRUONG_CHUOI}
    rec["gate_id"] = GATE_ID
    rec["prev_hash"] = GC.chain_prev_hash(truoc)
    rec["evidence_hash"] = bam_noi_dung(rec)
    return rec


# ───────────────────────────── đọc sổ ─────────────────────────────

def _cac_dong(raw: bytes) -> List[Tuple[int, int, bytes, Any]]:
    """[(số dòng 1-based, vị trí byte đầu dòng, nội dung bỏ \\r, JSON hoặc None)] — bỏ dòng trắng."""
    ra: List[Tuple[int, int, bytes, Any]] = []
    vi_tri = 0
    for so_dong, dong in enumerate(raw.split(b"\n"), 1):
        than = dong.rstrip(b"\r")
        if than.strip():
            try:
                obj: Any = json.loads(than.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                obj = None
            ra.append((so_dong, vi_tri, than, obj))
        vi_tri += len(dong) + 1
    return ra


def _la_dong_chuoi(obj: Any) -> bool:
    return isinstance(obj, dict) and (obj.get("gate_id") == GATE_ID or "prev_hash" in obj or "evidence_hash" in obj)


def _log_id_ke_tiep(dong: List[Tuple[int, int, bytes, Any]], nam: int) -> str:
    """AL-<năm>-<số thứ tự 6 chữ số> kế tiếp — cùng quy ước `audit_log._next_log_id` của hub."""
    lon_nhat = 0
    for *_x, obj in dong:
        lid = obj.get("log_id", "") if isinstance(obj, dict) else ""
        phan = str(lid).split("-")
        if len(phan) == 3 and phan[0] == "AL":
            try:
                lon_nhat = max(lon_nhat, int(phan[2]))
            except ValueError:
                pass
    return "AL-%d-%06d" % (nam, lon_nhat + 1)


def _phan_tich(hub: Path) -> Dict[str, Any]:
    """Đọc + kiểm sổ; trả kết quả kèm khoá nội bộ `_chuoi` (bản ghi chuỗi đã đọc) và `_dong` (mọi dòng)."""
    hub = Path(hub)
    so = hub / TEN_SO
    kq: Dict[str, Any] = {"so": str(so), "muc": CHUA_DO, "ma": [], "ly_do": [], "dong_moc": None,
                          "so_dong_cu": None, "so_ban_ghi_chuoi": 0, "dau_phu": None, "_chuoi": [], "_dong": []}

    def ket(muc: str, ma: str, ly_do: str) -> Dict[str, Any]:
        kq["muc"] = muc
        kq["ma"].append(ma)
        kq["ly_do"].append(ly_do)
        return kq

    if not so.is_file():
        return ket(CHUA_DO, "KHONG_THAY_SO", f"không thấy sổ {so}")
    try:
        raw = so.read_bytes()
    except OSError as exc:
        return ket(CHUA_DO, "KHONG_DOC_DUOC", f"không đọc được sổ {so}: {exc}")
    dong = _cac_dong(raw)
    kq["_dong"] = dong
    moc = [d for d in dong if isinstance(d[3], dict) and d[3].get("event_type") == SU_KIEN_MOC]
    if not moc:
        co = [d for d in dong if _la_dong_chuoi(d[3])]
        if co:
            return ket(DO, "MAT_MOC", f"{len(co)} dòng mang chuỗi Cổng B (đầu tiên dòng {co[0][0]}) mà KHÔNG có mốc "
                                      "chuyển tiếp — mốc đã bị xoá hoặc dòng chuỗi được chép tay vào sổ")
        return ket(CHUA_DO, "CHUA_CO_MOC", f"sổ có {len(dong)} dòng chưa có chuỗi — chưa dựng mốc chuyển tiếp "
                                           "(python3 tools/so_cong_b.py moc-chuyen-tiep --ap-dung)")
    if len(moc) > 1:
        return ket(DO, "NHIEU_MOC", "có %d mốc chuyển tiếp (dòng %s) — chỉ được MỘT; mốc sau là dựng lại sổ"
                   % (len(moc), ", ".join(str(d[0]) for d in moc)))
    so_dong_moc, vi_tri_moc, _than, ban_moc = moc[0]
    kq["dong_moc"] = so_dong_moc
    cu = [d for d in dong if d[1] < vi_tri_moc]
    kq["so_dong_cu"] = len(cu)
    loi: List[Tuple[str, str]] = []
    if ban_moc.get("bam_phan_cu") != hashlib.sha256(raw[:vi_tri_moc]).hexdigest():
        loi.append(("PHAN_CU_LECH", "phần sổ cũ trước mốc (dòng 1–%d) LỆCH băm đã neo — có dòng cũ bị sửa/xoá/chèn"
                    % (so_dong_moc - 1)))
    if ban_moc.get("so_dong_cu") != len(cu):
        loi.append(("PHAN_CU_LECH", "mốc ghi %s dòng cũ, sổ hiện có %d dòng trước mốc"
                    % (ban_moc.get("so_dong_cu"), len(cu))))
    chuoi: List[Dict[str, Any]] = []
    truoc: Optional[Dict[str, Any]] = None
    for so_dong, vi_tri, _t, obj in dong:
        if vi_tri < vi_tri_moc:
            continue
        if not isinstance(obj, dict):
            loi.append(("KHONG_PHAI_JSON", f"dòng {so_dong} sau mốc không phải bản ghi JSON — sửa tay?"))
            continue
        if obj.get("gate_id") != GATE_ID or "prev_hash" not in obj or "evidence_hash" not in obj:
            loi.append(("THIEU_CHUOI", f"dòng {so_dong} sau mốc KHÔNG có chuỗi (gate_id/prev_hash/evidence_hash) — "
                                       "ghi ngoài so_cong_b.noi_them hoặc chép tay"))
            continue
        if obj.get("evidence_hash") != bam_noi_dung(obj):
            loi.append(("NOI_DUNG_LECH", f"dòng {so_dong}: nội dung LỆCH evidence_hash — bản ghi bị sửa sau khi ghi"))
        if obj.get("prev_hash") != GC.chain_prev_hash(truoc):
            loi.append(("DUT_XICH", f"dòng {so_dong}: prev_hash không khớp bản chuỗi đứng trước — ĐỨT XÍCH (xoá, "
                                    "chèn hoặc đảo dòng)"))
        chuoi.append(obj)
        truoc = obj
    kq["_chuoi"] = chuoi
    kq["so_ban_ghi_chuoi"] = len(chuoi)
    if loi:
        kq["muc"] = DO
        for ma, ly_do in loi:
            kq["ma"].append(ma)
            kq["ly_do"].append(ly_do)
        return kq
    # ── con dấu ──
    if not GC.any_signing_key_available():
        return ket(CHUA_DO, "KHONG_CO_KHOA", f"chuỗi liền ({len(chuoi)} bản ghi) nhưng máy này không có khoá ký — "
                                             "không xác minh được con dấu")
    p = duong_dan_dau(hub)
    if not p.is_file():
        return ket(DO, "THIEU_DAU", f"sổ có {len(chuoi)} bản ghi chuỗi mà THIẾU con dấu {p} — con dấu bị xoá là cách "
                                    "che việc cắt đuôi sổ")
    try:
        so_niem = int(json.loads(p.read_text(encoding="utf-8")).get("record_count"))
    except (OSError, UnicodeDecodeError, ValueError, TypeError, AttributeError):
        return ket(DO, "DAU_HONG", f"không đọc được con dấu {p} (tệp hỏng/bị sửa)")
    kq["dau_phu"] = so_niem
    if so_niem < 1:
        return ket(DO, "DAU_HONG", f"con dấu {p.name} ghi {so_niem} bản ghi — không hợp lệ")
    if so_niem > len(chuoi):
        return ket(DO, "CAT_DUOI", f"con dấu niêm phong {so_niem} bản ghi mà sổ chỉ còn {len(chuoi)} — bản ghi cuối "
                                   "ĐÃ BỊ XOÁ khỏi sổ (cắt đuôi)")
    ok, ly_do = GC.verify_ledger_seal(STUDY, chuoi[:so_niem], repo_root=Path(hub) / THU_MUC_DAU)
    if not ok:
        return ket(DO, "DAU_KHONG_KHOP", f"con dấu không khớp sổ: {ly_do}")
    if so_niem < len(chuoi):
        return ket(CHUA_DO, "DUOI_CHUA_NIEM_PHONG",
                   f"{len(chuoi) - so_niem} bản ghi sau con dấu chưa được niêm phong (ghi ở máy không có khoá?) — "
                   "lần ghi kế ở máy có khoá niêm phong lại")
    kq["muc"] = XANH
    return kq


def kiem(hub: Optional[Path] = None) -> Dict[str, Any]:
    """Kết quả kiểm sổ Cổng B (không có khoá nội bộ) — {muc: xanh|do|chua_do, ma, ly_do, …}."""
    kq = _phan_tich(Path(hub) if hub else hub_mac_dinh())
    return {k: v for k, v in kq.items() if not k.startswith("_")}


# ───────────────────────────── ghi ─────────────────────────────

@contextlib.contextmanager
def _khoa(hub: Path, cho_toi_da_s: float = 60.0) -> Iterator[None]:
    """Khoá ghi liên tiến trình trên tệp `<hub>/.AUDIT_LOG.khoa` (giữ nguyên tệp — không tạo/xoá lặp trong OneDrive)."""
    f = open(Path(hub) / TEP_KHOA, "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            han = time.monotonic() + cho_toi_da_s
            while True:
                try:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() > han:
                        raise TimeoutError(f"chờ khoá {TEP_KHOA} quá {cho_toi_da_s:.0f} s")
                    time.sleep(0.1)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    finally:
        f.close()


def _noi_dong(so: Path, ban_ghi: Dict[str, Any]) -> None:
    dong = json.dumps(ban_ghi, ensure_ascii=False).encode("utf-8") + b"\n"
    dau = b""
    if so.is_file() and so.stat().st_size:
        with open(so, "rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                dau = b"\n"
    with open(so, "ab") as f:
        f.write(dau + dong)


def noi_them(hub: Path, ban_ghi: Dict[str, Any]) -> Dict[str, Any]:
    """Nối MỘT bản ghi vào sổ Cổng B. Chưa có mốc ⇒ nối như cũ (không chuỗi; phần cũ của mốc sau này phủ nó). Có mốc ⇒
    gắn chuỗi; sổ lành (hoặc chỉ còn đuôi chưa niêm phong) ⇒ niêm phong lại; sổ 🔴 ⇒ KHÔNG niêm phong lại.
    Trả {ghi, chuoi, niem_phong, muc_truoc, canh_bao}."""
    hub = Path(hub)
    so = hub / TEN_SO
    with _khoa(hub):
        truoc = _phan_tich(hub)
        if truoc["dong_moc"] is None and truoc["muc"] != DO:
            _noi_dong(so, ban_ghi)
            return {"ghi": True, "chuoi": False, "niem_phong": False, "muc_truoc": truoc["muc"],
                    "canh_bao": "sổ Cổng B chưa có mốc chuyển tiếp — bản ghi nối KHÔNG chuỗi"}
        chuoi = truoc["_chuoi"]
        rec = gan_chuoi(ban_ghi, chuoi[-1] if chuoi else None)
        _noi_dong(so, rec)
        if truoc["muc"] == DO:
            return {"ghi": True, "chuoi": True, "niem_phong": False, "muc_truoc": truoc["muc"],
                    "canh_bao": "sổ Cổng B KHÔNG lành trước lần ghi này (%s) — đã nối bản ghi nhưng KHÔNG niêm phong "
                                "lại; kiểm: python3 tools/so_cong_b.py kiem" % "; ".join(truoc["ly_do"][:2])}
        if truoc["ma"] == ["KHONG_CO_KHOA"]:
            return {"ghi": True, "chuoi": True, "niem_phong": False, "muc_truoc": truoc["muc"],
                    "canh_bao": "máy không có khoá ký — bản ghi có chuỗi nhưng chưa được niêm phong"}
        ok = GC.write_ledger_seal(STUDY, chuoi + [rec], repo_root=hub / THU_MUC_DAU)
        return {"ghi": True, "chuoi": True, "niem_phong": bool(ok), "muc_truoc": truoc["muc"],
                "canh_bao": "" if ok else "máy không có khoá ký — bản ghi chưa được niêm phong"}


def dung_moc(hub: Path, ap_dung: bool = False, actor: str = "so_cong_b.py moc-chuyen-tiep") -> Dict[str, Any]:
    """Dựng MỐC CHUYỂN TIẾP cho sổ cũ chưa có chuỗi. Chạy khô mặc định. Từ chối khi: không đọc được sổ · đã có mốc ·
    đã có dòng mang chuỗi · đã có con dấu · máy không có khoá ký (mốc phải được niêm phong ngay)."""
    hub = Path(hub)
    so = hub / TEN_SO

    def tu_choi(ly_do: str) -> Dict[str, Any]:
        return {"ok": False, "ghi": False, "ly_do": ly_do}

    ngu_canh = _khoa(hub) if ap_dung else contextlib.nullcontext()
    with ngu_canh:
        pt = _phan_tich(hub)
        if pt["ma"] and pt["ma"][0] in ("KHONG_THAY_SO", "KHONG_DOC_DUOC"):
            return tu_choi(pt["ly_do"][0])
        if pt["dong_moc"] is not None:
            return tu_choi(f"sổ đã có mốc chuyển tiếp ở dòng {pt['dong_moc']} — mốc chỉ dựng MỘT lần")
        if any(_la_dong_chuoi(d[3]) for d in pt["_dong"]):
            return tu_choi("sổ đã có dòng mang chuỗi Cổng B mà không có mốc — sổ bị sửa; không dựng mốc đè lên")
        if duong_dan_dau(hub).exists():
            return tu_choi(f"đã có con dấu {duong_dan_dau(hub)} — sổ từng được niêm phong; không dựng lại mốc")
        if not GC.any_signing_key_available():
            return tu_choi("máy này không có khoá ký — mốc phải được niêm phong ngay khi dựng; dựng ở máy có khoá")
        raw = so.read_bytes()
        phan_cu = raw if (not raw or raw.endswith(b"\n")) else raw + b"\n"
        cu = pt["_dong"]
        log_cu = [str(d[3].get("log_id")) for d in cu if isinstance(d[3], dict) and d[3].get("log_id")]
        bay_gio = datetime.now(timezone.utc)
        moc = {
            "log_id": _log_id_ke_tiep(cu, bay_gio.year),
            "timestamp_utc": bay_gio.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event_type": SU_KIEN_MOC,
            "actor": actor,
            "session_id": "moc_chuyen_tiep_%s" % bay_gio.date().isoformat(),
            "description": "Mốc chuyển tiếp chuỗi băm sổ Cổng B: %d dòng cũ (%s → %s) không có chuỗi được neo bằng "
                           "SHA-256 nguyên byte; bản ghi từ đây mang prev_hash + evidence_hash và được niêm phong."
                           % (len(cu), log_cu[0] if log_cu else "—", log_cu[-1] if log_cu else "—"),
            "affected_files": [TEN_SO],
            "source_files_modified": [],
            "pii_present": False,
            "notes": GIAI_TRINH_MOC,
            "so_dong_cu": len(cu),
            "bam_phan_cu": hashlib.sha256(phan_cu).hexdigest(),
            "so_byte_phan_cu": len(phan_cu),
            "log_id_cu_dau": log_cu[0] if log_cu else "",
            "log_id_cu_cuoi": log_cu[-1] if log_cu else "",
        }
        rec = gan_chuoi(moc, None)
        if not ap_dung:
            return {"ok": True, "ghi": False, "ban_ghi": rec}
        _noi_dong(so, rec)
        if not GC.write_ledger_seal(STUDY, [rec], repo_root=hub / THU_MUC_DAU):
            return {"ok": False, "ghi": True, "ban_ghi": rec,
                    "ly_do": "đã nối mốc nhưng KHÔNG ký được con dấu — kiểm khoá ký rồi chạy kiem"}
    sau = kiem(hub)
    return {"ok": sau["muc"] == XANH, "ghi": True, "ban_ghi": rec, "kiem_sau": sau,
            "ly_do": "" if sau["muc"] == XANH else "; ".join(sau["ly_do"])}


# ───────────────────────────── CLI ─────────────────────────────

def _in_kiem(kq: Dict[str, Any]) -> None:
    bt = BIEU_TUONG[kq["muc"]]
    if kq["muc"] == XANH:
        print(f"{bt} SỔ CỔNG B ({kq['so']}): chuỗi liền — {kq['so_dong_cu']} dòng cũ khớp mốc "
              f"(dòng {kq['dong_moc']}) · "
              f"{kq['so_ban_ghi_chuoi']} bản ghi chuỗi · con dấu phủ {kq['dau_phu']}/{kq['so_ban_ghi_chuoi']}.")
    else:
        nhan = "SỬA TAY / ĐỨT XÍCH" if kq["muc"] == DO else "CHƯA ĐO ĐƯỢC"
        print(f"{bt} SỔ CỔNG B ({kq['so']}): {nhan}")
        for ma, ly_do in list(zip(kq["ma"], kq["ly_do"]))[:12]:
            print(f"   • [{ma}] {ly_do}")
        if len(kq["ly_do"]) > 12:
            print(f"   … và {len(kq['ly_do']) - 12} lý do nữa (--json để xem đủ)")
    print("Cần bác sĩ kiểm chứng.")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sổ cái Cổng B: chuỗi băm + niêm phong (kiem · moc-chuyen-tiep)")
    ap.add_argument("lenh", nargs="?", default="kiem", choices=("kiem", "moc-chuyen-tiep"))
    ap.add_argument("--hub", default="", help="thư mục EBM_MASTER (mặc định: EBM_MASTER_HUB_DIR / cạnh repo y khoa)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ap-dung", action="store_true", help="moc-chuyen-tiep: ghi thật (mặc định chạy khô)")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    hub = Path(a.hub) if a.hub else hub_mac_dinh()
    if a.lenh == "kiem":
        kq = kiem(hub)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            _in_kiem(kq)
        return MA_THOAT[kq["muc"]]
    kq = dung_moc(hub, ap_dung=a.ap_dung)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    elif not kq["ok"] and not kq.get("ghi"):
        print(f"⛔ Không dựng mốc: {kq['ly_do']}")
    elif not kq["ghi"]:
        rec = kq["ban_ghi"]
        print(f"(CHẠY KHÔ) Sẽ nối mốc {rec['log_id']}: {rec['so_dong_cu']} dòng cũ · "
              f"băm phần cũ {rec['bam_phan_cu'][:16]}…")
        print(f"   {rec['description']}")
        print("   Thêm --ap-dung để ghi mốc và niêm phong.")
    elif kq["ok"]:
        print(f"🟢 Đã dựng mốc {kq['ban_ghi']['log_id']} và niêm phong; kiem: xanh.")
    else:
        print(f"🔴 Đã nối mốc nhưng kiểm sau ghi chưa xanh: {kq['ly_do']}")
    print("Cần bác sĩ kiểm chứng.")
    if not kq["ok"]:
        return 3 if not kq.get("ghi") else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
