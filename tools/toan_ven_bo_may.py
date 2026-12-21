#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TOÀN VẸN BỘ MÁY trước mọi lệnh GHI khoá (P0 — 21/12/2026).

VÌ SAO CÓ. Đánh giá khoá cổng · khoá hệ thống ngày 21/12/2026 (`audit/DANH-GIA-KHOA-CONG-KHOA-HE-THONG_20261221.md`
của repo gốc, phát hiện F3): lúc ≈ 07:10 21/12, 22 tệp đã theo dõi của repo này (có `chuan_khoa.py`, `so_khoa.py`,
`doi_chieu_nguon_g0.py`) nằm trên đĩa với ĐÚNG nội dung các commit 05–17/12, trong khi HEAD là 20/12 — OneDrive tải
dở; cây chính chậm origin một commit suốt ≈ 21 giờ. Trong cửa sổ đó `so_khoa chup --ghi`, `approve_gate`,
`khoa_de_tai --ghi`, `capa chuyen|danh-gia|dong`, `khoa_he_thong ghi` vẫn ghi được: không công cụ nào kiểm
`sync_safety_check` hay «mã trên đĩa = HEAD = origin». Khoá ghi bằng mã cũ thì chuẩn khoá đã đo bằng luật cũ mà vẫn
mang dấu «đạt».

CHỐT. Trước khi GHI vào sổ khoá / sổ cái / biên bản nằm TRONG repo chứa mã đang chạy:
  (a) `tools/sync_safety_check.py` của repo gốc: 🔴 (mã 2) ⇒ CHẶN (CLAUDE.md §0.7 «🔴 = DỪNG»); không thấy repo gốc,
      không chạy được, quá hạn hay mã lạ ⇒ CHẶN — không đo được ≠ an toàn. 🟡 (mã 1) ⇒ cho ghi, in cảnh báo và ghi mức
      vào căn cứ của phiên bản khoá: 🟡 gồm «còn thay đổi chưa commit ở bất kỳ đâu» và «tệp vừa ghi trong 3 phút»
      (hook đầu phiên ghi `state/` liên tục) — đòi 🟢 thì gần như không lúc nào khoá được, còn nguy cơ F3 (mã cũ) đã
      do (b) chặn cứng.
  (b) điều kiện (7) của `khoa_he_thong` — DÙNG LẠI `_git_that` + `dieu_kien_git`, không viết lại: mọi tệp theo dõi
      trong VÙNG KHOÁ trùng chỉ mục (không sửa, không xoá, không có tệp lạ chưa theo dõi) và HEAD trùng nhánh theo dõi
      trên origin (không trước, không sau). Lệch hoặc không đo được ⇒ CHẶN. `git status` so cả ctime nên tệp bị
      OneDrive thay nội dung cũ vẫn lộ (macOS: `core.trustctime` mặc định bật).
Đích nằm NGOÀI repo chứa mã đang chạy (thư mục tạm của kiểm thử, bản sao rời) không phải sổ của bộ máy này ⇒ chốt
không áp; đích đó cũng không phải sổ khoá thật mà dây chuyền đọc.

Mã thoát khi chặn: 2 (trùng `so_khoa.MA_THOAT_CONG_KHOA` · `gate_contract.EXIT_BLOCKED` — bị chặn, không phải lỗi
công cụ). Kết quả đo (`danh_gia()["do"]`: commit bộ máy · nhánh theo dõi · mức sync_safety) được `so_khoa` ghi vào
CĂN CỨ của phiên bản khoá — tái lập được «phiên bản này khoá bằng mã nào».

Lệnh (chỉ đọc):  python3 tools/toan_ven_bo_may.py [--json]     # 0 cho ghi · 2 chặn
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import khoa_he_thong as KHT  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
MA_THOAT_CHAN = 2
TEP_SYNC_SAFETY = "tools/sync_safety_check.py"
HAN_SYNC_SAFETY_GIAY = 300
# Mã thoát của sync_safety_check.py: 0 🟢 · 1 🟡 · 2 🔴 (docstring công cụ đó).
MUC_SYNC = {0: "xanh", 1: "vang", 2: "do"}
XANH, VANG, DO, CHUA_DO = "xanh", "vang", "do", "chua_do"
ENV_CACH_LY = "EBM_CHOT_BO_MAY_CACH_LY"
CACH_LY = "cach_ly_kiem_thu"
BIEU_TUONG = {XANH: "🟢", VANG: "🟡", DO: "🔴", CHUA_DO: "⚪"}

DoFn = Callable[[Path], Dict[str, Any]]


def ap_dung(dich: Path, goc: Path = BASE) -> bool:
    """Chốt áp cho lần ghi vào `dich` khi `dich` nằm TRONG repo `goc` (repo chứa mã đang chạy)."""
    try:
        Path(dich).resolve().relative_to(Path(goc).resolve())
    except ValueError:
        return False
    return True


def tom_tat_sync(ra: str, toi_da_moi_muc: int = 3) -> List[str]:
    """Mục 🔴/🟡 của bản in sync_safety_check kèm tối đa `toi_da_moi_muc` dòng chi tiết «•» của mỗi mục."""
    dong: List[str] = []
    dem = -1
    for d in ra.splitlines():
        t = d.strip()
        if t.startswith(("🔴", "🟡")):
            dong.append(t)
            dem = 0
        elif t.startswith(("🟢", "=")):
            dem = -1
        elif t.startswith("•") and 0 <= dem < toi_da_moi_muc:
            dong[-1] += (": " if dem == 0 else " · ") + t.lstrip("• ")
            dem += 1
    return dong


def do_sync_safety(goc: Path = BASE, *, chay: Optional[Callable[..., Any]] = None) -> Dict[str, Any]:
    """(a) Chạy `sync_safety_check.py` của repo gốc. Trả {muc, ma, chi_tiet}; muc ∈ xanh · vang · do · chua_do."""
    root = KHT.goc_he(goc)
    if root is None or not (Path(root) / TEP_SYNC_SAFETY).is_file():
        return {"muc": CHUA_DO, "ma": None,
                "chi_tiet": [f"không thấy repo gốc chứa {TEP_SYNC_SAFETY} (biến EBM_WORKSPACE_ROOT hoặc thư mục cha "
                             "của repo này) — không đo được an toàn đồng bộ"]}
    try:
        r = (chay or subprocess.run)([sys.executable, "-B", str(Path(root) / TEP_SYNC_SAFETY)], cwd=str(root),
                                     capture_output=True, text=True, encoding="utf-8", errors="replace",
                                     timeout=HAN_SYNC_SAFETY_GIAY)
    except subprocess.TimeoutExpired:
        return {"muc": CHUA_DO, "ma": None, "chi_tiet": [f"sync_safety_check quá {HAN_SYNC_SAFETY_GIAY} giây"]}
    except OSError as exc:
        return {"muc": CHUA_DO, "ma": None, "chi_tiet": [f"không chạy được sync_safety_check: {exc}"]}
    muc = MUC_SYNC.get(r.returncode, CHUA_DO)
    dong = tom_tat_sync(r.stdout or "")
    if muc == CHUA_DO:
        dong.append(f"sync_safety_check trả mã lạ {r.returncode}: {(r.stderr or '').strip()[:200]}")
    return {"muc": muc, "ma": r.returncode, "chi_tiet": dong[:12]}


def do_git(goc: Path = BASE) -> Dict[str, Any]:
    """(b) Điều kiện (7) của khoa_he_thong trên repo `goc`. Trả {muc, chi_tiet, head, theo_doi}."""
    try:
        g = KHT._git_that(goc)
        dk = KHT.dieu_kien_git(g)
    except Exception as exc:  # noqa: BLE001 — git hỏng / không phải repo ⇒ không đo được, không bao giờ xanh
        return {"muc": CHUA_DO, "chi_tiet": [f"không đo được git: {type(exc).__name__}: {str(exc)[:200]}"],
                "head": None, "theo_doi": None}
    muc = {KHT.XANH: XANH, KHT.DO: DO}.get(dk.get("tt"), CHUA_DO)
    return {"muc": muc, "chi_tiet": list(dk.get("chi_tiet") or []), "head": g.get("head"),
            "theo_doi": g.get("theo_doi")}


def danh_gia(goc: Path = BASE, *, sync: Optional[DoFn] = None, git: Optional[DoFn] = None) -> Dict[str, Any]:
    """Đo (a) + (b). Trả {cho_ghi, ly_do (chặn), canh_bao, do: {commit, theo_doi, sync_safety, git}}."""
    s = (sync or do_sync_safety)(goc)
    g = (git or do_git)(goc)
    ly_do: List[str] = []
    canh_bao: List[str] = []
    if s.get("muc") == DO:
        ly_do.append("(a) sync_safety_check 🔴 DỪNG — " + "; ".join(s.get("chi_tiet") or [])[:600])
    elif s.get("muc") == VANG:
        canh_bao.append("(a) sync_safety_check 🟡 THẬN TRỌNG — cho ghi; mức này được ghi vào căn cứ khoá: "
                        + "; ".join(s.get("chi_tiet") or [])[:400])
    elif s.get("muc") != XANH:
        ly_do.append("(a) sync_safety_check KHÔNG ĐO ĐƯỢC — " + "; ".join(s.get("chi_tiet") or [])[:600])
    if g.get("muc") != XANH:
        nhan = "lệch" if g.get("muc") == DO else "KHÔNG ĐO ĐƯỢC"
        ly_do.append(f"(b) mã bộ máy {nhan} (vùng khoá phải trùng HEAD, HEAD phải trùng origin) — "
                     + "; ".join(g.get("chi_tiet") or [])[:600])
    return {"cho_ghi": not ly_do, "ly_do": ly_do, "canh_bao": canh_bao,
            "do": {"commit": g.get("head"), "theo_doi": g.get("theo_doi"), "sync_safety": s.get("muc"),
                   "git": g.get("muc")}}


def cach_ly_kiem_thu() -> bool:
    """True khi chốt được CÁCH LY cho kiểm thử: `ENV_CACH_LY=1` (tests/conftest.py đặt cho mọi test trừ test mang
    marker `chot_bo_may_that`) VÀ đang dưới pytest — cùng khuôn `gate_contract._test_context_active` (tiến trình
    con của test kế thừa `PYTEST_CURRENT_TEST`; nhiều test gọi approve_gate/so_khoa bằng subprocess trên đề tài
    tạm TRONG repo, nơi worktree/CI không có repo gốc để đo sync_safety).

    Nói thẳng mức bảo đảm: KHÔNG phải ranh giới bảo mật — ai đặt được hai biến môi trường thì cũng sửa được mã.
    Giá trị là chống VÔ Ý: biến sót trong shell profile một mình KHÔNG tắt chốt ở lần chạy thật (thiếu
    `PYTEST_CURRENT_TEST`); và mọi lần ghi khoá khi cách ly mang `sync_safety`/`git` = «cach_ly_kiem_thu» trong
    căn cứ — không lẫn với đo thật."""
    return os.environ.get(ENV_CACH_LY) == "1" and ("PYTEST_CURRENT_TEST" in os.environ or "pytest" in sys.modules)


def kiem_truoc_ghi(dich: Path, viec: str, *, goc: Path = BASE,
                   danh_gia_fn: Optional[Callable[[Path], Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Kết luận cho MỘT lệnh ghi. Trả {ap_dung, cho_ghi, ly_do, canh_bao, do}. Đích ngoài repo ⇒ ap_dung False."""
    if not ap_dung(dich, goc):
        return {"ap_dung": False, "cho_ghi": True, "ly_do": [], "canh_bao": [], "do": None, "viec": viec}
    if danh_gia_fn is None and cach_ly_kiem_thu():
        return {"ap_dung": True, "cho_ghi": True, "ly_do": [], "canh_bao": [], "viec": viec,
                "do": {"commit": None, "theo_doi": None, "sync_safety": CACH_LY, "git": CACH_LY}}
    kq = dict((danh_gia_fn or danh_gia)(goc))
    kq.update({"ap_dung": True, "viec": viec})
    return kq


def dung_neu_bo_may_lech(dich: Path, viec: str, *, goc: Path = BASE,
                         danh_gia_fn: Optional[Callable[[Path], Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """Gọi ngay TRƯỚC thao tác ghi khoá. Bị chặn ⇒ in lý do ra stderr, thoát mã 2. Cho ghi ⇒ in cảnh báo (nếu có) và
    trả số đo (`do`) để ghi vào căn cứ khoá; đích ngoài repo ⇒ None (chốt không áp — không có gì để ghi vào căn cứ)."""
    kq = kiem_truoc_ghi(dich, viec, goc=goc, danh_gia_fn=danh_gia_fn)
    if not kq["ap_dung"]:
        return None
    if not kq["cho_ghi"]:
        print(f"⛔ TỪ CHỐI {viec} — bộ máy khoá chưa toàn vẹn, không ghi:", file=sys.stderr)
        for x in kq["ly_do"]:
            print(f"   - {x}", file=sys.stderr)
        print("   Sửa: đợi OneDrive xanh (`python3 tools/sync_safety_check.py` ở repo gốc), kéo cây chính "
              "(`python3 tools/tu_keo_repo.py --ap-dung` ở repo gốc), commit/khôi phục tệp lệch trong vùng khoá; rồi "
              "chạy lại. Đo riêng: `python3 tools/toan_ven_bo_may.py`.", file=sys.stderr)
        raise SystemExit(MA_THOAT_CHAN)
    for x in kq["canh_bao"]:
        print(f"⚠️  {x}", file=sys.stderr)
    return kq["do"]


def main(argv: Optional[List[str]] = None) -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Toàn vẹn bộ máy khoá — đo (a) sync_safety + (b) mã = HEAD = origin.")
    ap.add_argument("--goc", default=str(BASE), help="repo chứa bộ máy (mặc định: repo này)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    kq = danh_gia(Path(a.goc))
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        d = kq["do"]
        print(f"{'🟢 cho ghi khoá' if kq['cho_ghi'] else '⛔ CHẶN ghi khoá'} — bộ máy {str(d.get('commit') or '?')[:8]}"
              f" · theo dõi {d.get('theo_doi') or '—'} · sync_safety {BIEU_TUONG.get(d.get('sync_safety'), '?')}"
              f" · git {BIEU_TUONG.get(d.get('git'), '?')}")
        for x in kq["ly_do"]:
            print(f"  🔴 {x}")
        for x in kq["canh_bao"]:
            print(f"  🟡 {x}")
        print("Cần bác sĩ kiểm chứng.")
    return 0 if kq["cho_ghi"] else MA_THOAT_CHAN


if __name__ == "__main__":
    raise SystemExit(main())
