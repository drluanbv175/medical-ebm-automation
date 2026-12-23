#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THƯ MỤC TEST SÓT trong `exports/` — nhận diện, báo, dời ra ngoài OneDrive (F7 đánh giá khoá cổng 21/12/2026).

VÌ SAO — đo 21/12/2026: `exports/` của cây chính có 56 thư mục `PYTEST-*`/`TEST-*` nằm cạnh hai đề tài thật. Tệp bên
trong mang giờ sửa 20/12 05:49–06:14 (một lượt pytest chạy trên cây OneDrive), còn chính thư mục mang giờ sinh 20/12
10:02 — ngay sau lần OneDrive liên kết lại lúc 09:45: test đã tự dọn, OneDrive tải chúng VỀ LẠI từ đám mây. Hệ quả đo
được: `nguyen_tac_cong.py thong-bao` coi mỗi thư mục là một đề tài ⇒ 116/221 dòng của `tu_de_xuat_viec.py` là việc
cổng GIẢ (42/43 dòng «NTD-02 phần máy chưa xong»), che việc thật; và một lỗi đường dẫn trong test có thể chạm đề tài
thật nằm ngay cạnh.

Công cụ này:
  • `la_ma_test(ten)` — mã thư mục là của test: tiền tố `PYTEST-`/`TEST-` (đúng chữ hoa, như mọi test của repo đặt)
    VÀ không nằm trong `REAL_STUDY_DENYLIST` của gate_contract (đọc bằng ast, không import engine). Bộ quét đề tài mặc
    định dùng hàm này để bỏ thư mục test; gọi đích danh `--study` vẫn báo được.
  • chạy thử (mặc định): liệt kê thư mục test sót, mã 1 nếu có, 0 nếu sạch.
  • `--ap-dung`: DỜI (không xoá) từng thư mục sang `~/.ebm-rac/exports-test/<giờ>/` — ngoài OneDrive — kèm
    `MANIFEST.json` (tên, số tệp, băm cây, đường dẫn gốc) để hoàn lại bằng tay. Từ chối (mã 2) khi: `sync_safety_check`
    🔴 hoặc không đo được; không đọc được danh sách đề tài thật; đích nằm trong OneDrive/cây làm việc.
Không đụng thư mục nào khác của `exports/`. Cần bác sĩ kiểm chứng — công cụ vận hành, không thay quyết định người.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import shutil
import sys
import unicodedata
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, FrozenSet, List, Optional

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TIEN_TO_TEST = ("PYTEST-", "TEST-")
MA_THOAT_CO_SOT = 1
MA_THOAT_TU_CHOI = 2
DICH_MAC_DINH = Path.home() / ".ebm-rac" / "exports-test"


def _chuan(ten: str) -> str:
    return unicodedata.normalize("NFC", str(ten)).strip().casefold()


def ma_de_tai_that(goc: Path = BASE) -> Optional[FrozenSet[str]]:
    """`REAL_STUDY_DENYLIST` của `tools/gate_contract.py`, đúng chữ đã khai (đọc bằng ast). Không đọc được ⇒ None."""
    try:
        cay = ast.parse((Path(goc) / "tools" / "gate_contract.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return None
    for nut in cay.body:
        dich = nut.targets if isinstance(nut, ast.Assign) else ([nut.target] if isinstance(nut, ast.AnnAssign) else [])
        if not any(isinstance(t, ast.Name) and t.id == "REAL_STUDY_DENYLIST" for t in dich):
            continue
        gt = nut.value
        if isinstance(gt, ast.Call) and getattr(gt.func, "id", "") == "frozenset" and len(gt.args) == 1:
            gt = gt.args[0]
        try:
            ds = ast.literal_eval(gt)
        except (ValueError, TypeError, SyntaxError):
            return None
        return frozenset(str(x).strip() for x in ds) or None
    return None


@lru_cache(maxsize=8)
def de_tai_that(goc: Path = BASE) -> Optional[FrozenSet[str]]:
    """Mã đề tài thật đã khai, chuẩn hoá NFC + casefold để so tên thư mục. Không đọc được ⇒ None."""
    ds = ma_de_tai_that(goc)
    return ds and frozenset(_chuan(x) for x in ds)


def la_ma_test(ten: str, goc: Path = BASE) -> bool:
    """Mã thư mục `exports/<ten>` là của test (tiền tố PYTEST-/TEST-) và không phải đề tài thật đã khai."""
    ten = str(ten or "")
    if not ten.startswith(TIEN_TO_TEST):
        return False
    that = de_tai_that(Path(goc)) or frozenset()
    return _chuan(ten) not in that


def _bam_cay(thu_muc: Path) -> Dict[str, Any]:
    """Băm cây thư mục: sha256 trên (đường dẫn tương đối, sha256 nội dung) đã sắp xếp — đối chiếu khi hoàn lại."""
    h = hashlib.sha256()
    so = 0
    for p in sorted(x for x in thu_muc.rglob("*") if x.is_file()):
        rel = p.relative_to(thu_muc).as_posix()
        try:
            noi_dung = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            noi_dung = "khong-doc-duoc"
        h.update(f"{rel}\0{noi_dung}\n".encode("utf-8"))
        so += 1
    return {"so_tep": so, "bam_cay": h.hexdigest()}


def ten_thu_muc_test(exports_dir: Path, goc: Path = BASE) -> List[str]:
    """Tên các thư mục test (cấp 1) dưới `exports_dir` — nhẹ, chỉ đọc danh mục (conftest gọi mỗi phiên pytest)."""
    exports_dir = Path(exports_dir)
    if not exports_dir.is_dir():
        return []
    return sorted(d.name for d in exports_dir.iterdir()
                  if d.is_dir() and not d.is_symlink() and la_ma_test(d.name, goc))


def thu_muc_de_tai_that(exports_dir: Path, goc: Path = BASE, ca_chua_co: bool = False) -> List[Path]:
    """Thư mục `exports/<mã>` đang có của các đề tài THẬT đã khai (so tên chuẩn hoá NFC + casefold).

    `ca_chua_co`: thêm thư mục của đề tài đã khai mà cây này chưa có — hồ sơ thật ở kho riêng nên cây CI không có
    thư mục nào, nhưng phép thử tạo ra nó ở đó thì trên máy bác sĩ là ghi đè hồ sơ thật."""
    that = de_tai_that(Path(goc)) or frozenset()
    exports_dir = Path(exports_dir)
    co = [d for d in exports_dir.iterdir() if d.is_dir() and _chuan(d.name) in that] if exports_dir.is_dir() else []
    if ca_chua_co:
        ten_co = {_chuan(d.name) for d in co}
        co += [exports_dir / x for x in ma_de_tai_that(Path(goc)) or () if _chuan(x) not in ten_co]
    return sorted(co)


def liet_ke(exports_dir: Path, goc: Path = BASE) -> List[Dict[str, Any]]:
    """Thư mục test sót dưới `exports_dir` (chỉ cấp 1), kèm số tệp và giờ sửa cuối."""
    exports_dir = Path(exports_dir)
    ra = []
    for ten in ten_thu_muc_test(exports_dir, goc):
        d = exports_dir / ten
        tep = [x for x in d.rglob("*") if x.is_file()]
        ra.append({
            "ten": d.name,
            "so_tep": len(tep),
            "co_so_cai": (d / "approval_ledger.json").is_file(),
            "sua_cuoi": datetime.fromtimestamp(max([d.stat().st_mtime] + [x.stat().st_mtime for x in tep]))
            .isoformat(timespec="seconds"),
        })
    return ra


def _trong_onedrive_hoac_cay(dich: Path, exports_dir: Path) -> bool:
    """Đích không được nằm trong OneDrive/iCloud hay trong cây làm việc (dời vào đó = OneDrive vẫn đồng bộ)."""
    d = Path(os.path.realpath(str(dich)))
    cay = Path(os.path.realpath(str(exports_dir))).parents[1]   # «Claude AI» chứa repo y khoa
    if "CloudStorage" in d.parts or "Mobile Documents" in d.parts:
        return True
    try:
        d.relative_to(cay)
        return True
    except ValueError:
        return False


def don(exports_dir: Path, *, dich_goc: Path = DICH_MAC_DINH, goc: Path = BASE,
        do_sync: Optional[Callable[[], Dict[str, Any]]] = None,
        bay_gio: Optional[datetime] = None) -> Dict[str, Any]:
    """Dời mọi thư mục test sót sang `dich_goc/<giờ>/`. Trả {ket: da_doi|tu_choi|sach, ly_do, da_doi, manifest}."""
    exports_dir = Path(exports_dir)
    if de_tai_that(Path(goc)) is None:
        return {"ket": "tu_choi", "ly_do": ["không đọc được REAL_STUDY_DENYLIST của gate_contract — không phân biệt "
                                            "được đề tài thật, không dời gì"], "da_doi": []}
    ds = liet_ke(exports_dir, goc)
    if not ds:
        return {"ket": "sach", "ly_do": [], "da_doi": []}
    if _trong_onedrive_hoac_cay(dich_goc, exports_dir):
        ly = f"đích {dich_goc} nằm trong OneDrive/iCloud hoặc cây làm việc — OneDrive vẫn đồng bộ, không phải dời ra"
        return {"ket": "tu_choi", "ly_do": [ly], "da_doi": []}
    if do_sync is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import toan_ven_bo_may as TVBM  # noqa: PLC0415 — chỉ cần khi thật sự dời

        def do_sync() -> Dict[str, Any]:
            return TVBM.do_sync_safety(Path(goc))
    sync = do_sync()
    if sync.get("muc") in ("do", "chua_do"):
        return {"ket": "tu_choi", "ly_do": [f"sync_safety_check {sync.get('muc')} — OneDrive chưa an toàn để dời tệp",
                                            *[str(x) for x in (sync.get("chi_tiet") or [])[:3]]], "da_doi": []}
    tem = (bay_gio or datetime.now()).strftime("%Y%m%d-%H%M%S")
    dich = Path(dich_goc) / tem
    dich.mkdir(parents=True, exist_ok=False)
    manifest: Dict[str, Any] = {"schema": "thu_muc_test_exports/v1", "luc": tem, "exports": str(exports_dir),
                                "sync_safety": sync.get("muc"), "thu_muc": []}
    da_doi = []
    for x in ds:
        nguon = exports_dir / x["ten"]
        bam = _bam_cay(nguon)
        shutil.move(str(nguon), str(dich / x["ten"]))
        manifest["thu_muc"].append({**x, **bam, "goc": str(nguon)})
        da_doi.append(x["ten"])
    (dich / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    return {"ket": "da_doi", "ly_do": [], "da_doi": da_doi, "manifest": str(dich / "MANIFEST.json"),
            "sync_safety": sync.get("muc")}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Thư mục test sót trong exports/ — liệt kê (mặc định) hoặc dời ra "
                                             "ngoài OneDrive (--ap-dung).")
    ap.add_argument("--exports", default=str(BASE / "exports"))
    ap.add_argument("--dich", default=str(DICH_MAC_DINH), help="thư mục sao lưu ngoài OneDrive")
    ap.add_argument("--ap-dung", action="store_true", help="dời thật (mặc định: chỉ liệt kê)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    exports_dir = Path(a.exports)
    if not a.ap_dung:
        ds = liet_ke(exports_dir)
        if a.json:
            print(json.dumps({"so": len(ds), "exports": str(exports_dir), "thu_muc": ds}, ensure_ascii=False))
        elif not ds:
            print(f"🟢 exports/ không còn thư mục test sót ({exports_dir})")
        else:
            so_tep = sum(x["so_tep"] for x in ds)
            print(f"🟡 {len(ds)} thư mục test sót trong exports/ ({so_tep} tệp) — bộ quét đề tài đã bỏ qua chúng; dời "
                  "ra ngoài OneDrive: python3 tools/thu_muc_test_exports.py --ap-dung")
            for x in ds:
                print(f"   • {x['ten']} — {x['so_tep']} tệp · sửa cuối {x['sua_cuoi']}")
        return MA_THOAT_CO_SOT if ds else 0
    kq = don(exports_dir, dich_goc=Path(a.dich))
    if a.json:
        print(json.dumps(kq, ensure_ascii=False))
    elif kq["ket"] == "tu_choi":
        print("⛔ KHÔNG dời — " + "; ".join(kq["ly_do"]), file=sys.stderr)
    elif kq["ket"] == "sach":
        print("🟢 không có thư mục test sót — không dời gì")
    else:
        print(f"✅ đã dời {len(kq['da_doi'])} thư mục sang {Path(kq['manifest']).parent} (sync_safety "
              f"{kq['sync_safety']}); hoàn lại: dời ngược từng thư mục theo MANIFEST.json")
    return MA_THOAT_TU_CHOI if kq["ket"] == "tu_choi" else 0


if __name__ == "__main__":
    sys.exit(main())
