#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NEO BĂM NGOÀI ONEDRIVE cho bằng chứng khoá của đề tài (F2 đánh giá khoá cổng 21/12/2026).

VÌ SAO — đo 21/12/2026: sổ cái phê duyệt `approval_ledger.json` (+ dấu niêm phong), sổ khoá `qms/SO_KHOA.json`, bản lưu
`qms/luu_tru/**` và vết kiểm toán `qms/VET_KIEM_TOAN.jsonl` của đề tài đều bị `.gitignore` ⇒ chỉ có MỘT nơi lưu là
OneDrive. Dấu niêm phong ký HMAC chung: ai giữ khoá HMAC sửa được sổ cái rồi niêm phong lại mà không để vết; một lần
OneDrive đặt lại cũng thay được cả bộ mà không ai biết.

Công cụ này ghi một tệp NEO chỉ chứa BĂM (không nội dung — an toàn cả khi repo public) vào `qms/neo_bam/<mã>.json`,
tệp được COMMIT vào git (kho `.git` của repo nằm ngoài OneDrive; GitHub giữ thêm một bản):
  • sổ cái: số bản ghi + sha256 của TOÀN BỘ n bản ghi đầu (dạng JSON chuẩn) — bắt cả sửa một bản ghi cũ mà không
    dựng lại chuỗi `prev_hash`;
  • vết kiểm toán: số dòng + sha256 của n dòng đầu (nguyên văn);
  • sổ khoá: `bam` của MỌI phiên bản khoá từng cổng (phiên bản bất biến, P-13);
  • bản lưu: sha256 `MANIFEST.json` của từng `qms/luu_tru/<cổng>/v<N>/`.
`kiem` đọc neo ĐÃ COMMIT (`git show HEAD:qms/neo_bam/<mã>.json` — không đọc bản trên đĩa, vốn cũng nằm trong OneDrive)
rồi đối chiếu trạng thái hiện tại theo nguyên tắc CHỈ-NỐI-THÊM:
  🔴 neo bị mâu thuẫn — bớt bản ghi/dòng, sửa lịch sử, phiên bản khoá hay bản lưu đã neo bị đổi/mất (kể cả
     khi niêm phong lại hợp lệ);
  🟡 có phần MỚI chưa neo (chạy `chup --ghi` rồi commit);
  🟢 khớp;
  ⚪ chưa có neo đã commit / không đọc được — «không đo được», không phải «khớp».
`chup` TỪ CHỐI (mã 2) khi đối chiếu đang 🔴: neo lại một trạng thái đã bị sửa là hợp thức hoá việc sửa.
Cần bác sĩ kiểm chứng — công cụ hỗ trợ kiểm toán, không thay quyết định người.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

BASE = Path(__file__).resolve().parents[1]
SCHEMA = "neo_bam/v1"
THU_MUC_NEO = "qms/neo_bam"
XANH, VANG, DO, CHUA_DO = "xanh", "vang", "do", "chua_do"
BIEU_TUONG = {XANH: "🟢", VANG: "🟡", DO: "🔴", CHUA_DO: "⚪"}
MA_THOAT = {XANH: 0, VANG: 0, CHUA_DO: 0, DO: 1}
MA_THOAT_TU_CHOI = 2


def _sha256_tep(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _doc_so_cai(out_dir: Path) -> Optional[List[Any]]:
    p = Path(out_dir) / "approval_ledger.json"
    if not p.is_file():
        return []
    ds = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(ds, list):
        raise ValueError("approval_ledger.json không phải danh sách")
    return ds


def _doc_vet(out_dir: Path) -> List[str]:
    """Các dòng (nguyên văn, bỏ dòng trống) của vết kiểm toán."""
    p = Path(out_dir) / "qms" / "VET_KIEM_TOAN.jsonl"
    if not p.is_file():
        return []
    return [d for d in p.read_text(encoding="utf-8").splitlines() if d.strip()]


def bam_so_cai(ban_ghi: List[Any], n: int) -> str:
    """sha256 của n bản ghi đầu ở dạng JSON chuẩn (sort_keys, không khoảng trắng thừa)."""
    return hashlib.sha256(json.dumps(ban_ghi[:n], ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def bam_vet(dong: List[str], n: int) -> str:
    """sha256 của n dòng đầu (nguyên văn, nối bằng \\n)."""
    return hashlib.sha256("\n".join(dong[:n]).encode("utf-8")).hexdigest()


def _doc_so_khoa(out_dir: Path) -> Dict[str, Dict[str, str]]:
    p = Path(out_dir) / "qms" / "SO_KHOA.json"
    if not p.is_file():
        return {}
    so = json.loads(p.read_text(encoding="utf-8"))
    ra: Dict[str, Dict[str, str]] = {}
    for g, muc in sorted((so.get("cong") or {}).items()):
        for pb in (muc or {}).get("phien_ban") or []:
            ra.setdefault(g, {})[str(pb.get("so"))] = str(pb.get("bam") or "")
    return ra


def _doc_luu_tru(out_dir: Path) -> Dict[str, Dict[str, str]]:
    goc = Path(out_dir) / "qms" / "luu_tru"
    ra: Dict[str, Dict[str, str]] = {}
    if not goc.is_dir():
        return ra
    for mf in sorted(goc.glob("*/v*/MANIFEST.json")):
        ra.setdefault(mf.parent.parent.name, {})[mf.parent.name] = _sha256_tep(mf)
    return ra


def chup_neo(out_dir: Path, study: str) -> Dict[str, Any]:
    """Neo của trạng thái HIỆN TẠI (chỉ băm). Lỗi đọc ⇒ ném (nơi gọi coi là không đo được)."""
    so_cai = _doc_so_cai(out_dir)
    vet = _doc_vet(out_dir)
    return {
        "schema": SCHEMA,
        "study": study,
        "so_cai": {"n": len(so_cai), "bam": bam_so_cai(so_cai, len(so_cai))},
        "vet": {"n": len(vet), "bam": bam_vet(vet, len(vet))},
        "so_khoa": _doc_so_khoa(out_dir),
        "luu_tru": _doc_luu_tru(out_dir),
    }


def doi_chieu(neo: Optional[Dict[str, Any]], out_dir: Path, study: str) -> Dict[str, Any]:
    """Đối chiếu neo đã commit ↔ trạng thái hiện tại theo nguyên tắc chỉ-nối-thêm."""
    if not isinstance(neo, dict) or neo.get("schema") != SCHEMA:
        return {"muc": CHUA_DO, "do": [], "vang": [], "chua_do": [f"{study}: chưa có neo đã commit ({THU_MUC_NEO}/"
                                                                   f"{study}.json ở HEAD)"]}
    do: List[str] = []
    vang: List[str] = []
    try:
        so_cai = _doc_so_cai(out_dir)
        vet = _doc_vet(out_dir)
        so_khoa = _doc_so_khoa(out_dir)
        luu_tru = _doc_luu_tru(out_dir)
    except (OSError, ValueError) as e:
        return {"muc": CHUA_DO, "do": [], "vang": [], "chua_do": [f"{study}: không đọc được bằng chứng khoá ({e})"]}
    # sổ cái
    n_neo, bam_neo = int(neo["so_cai"]["n"]), str(neo["so_cai"]["bam"])
    if len(so_cai) < n_neo:
        do.append(f"sổ cái còn {len(so_cai)} bản ghi < {n_neo} đã neo — bản ghi đã bị XOÁ")
    elif bam_so_cai(so_cai, n_neo) != bam_neo:
        do.append(f"sổ cái: {n_neo} bản ghi đầu không còn khớp neo (băm {bam_neo[:12]}…) — lịch sử đã bị SỬA")
    elif len(so_cai) > n_neo:
        vang.append(f"sổ cái có {len(so_cai) - n_neo} bản ghi mới chưa neo")
    # vết kiểm toán
    n_vet, bam_vet_neo = int(neo["vet"]["n"]), str(neo["vet"]["bam"])
    if len(vet) < n_vet:
        do.append(f"vết kiểm toán còn {len(vet)} dòng < {n_vet} đã neo — dòng đã bị XOÁ")
    elif bam_vet(vet, n_vet) != bam_vet_neo:
        do.append(f"vết kiểm toán: {n_vet} dòng đầu không còn khớp neo (băm {bam_vet_neo[:12]}…) — lịch sử đã bị SỬA")
    elif len(vet) > n_vet:
        vang.append(f"vết kiểm toán có {len(vet) - n_vet} dòng mới chưa neo")
    # sổ khoá + bản lưu: phiên bản đã neo là bất biến
    for nhom, hien, ten in (("so_khoa", so_khoa, "phiên bản khoá"), ("luu_tru", luu_tru, "bản lưu")):
        moi = 0
        for g, cac in sorted((neo.get(nhom) or {}).items()):
            for so, bam in sorted(cac.items()):
                cur = (hien.get(g) or {}).get(so)
                if cur is None:
                    do.append(f"{ten} {g} {so} đã neo nay MẤT")
                elif cur != bam:
                    do.append(f"{ten} {g} {so} đã neo nay bị ĐỔI (neo {bam[:12]}…, nay {cur[:12]}…)")
        for g, cac in hien.items():
            moi += sum(1 for so in cac if so not in ((neo.get(nhom) or {}).get(g) or {}))
        if moi:
            vang.append(f"{moi} {ten} mới chưa neo")
    muc = DO if do else (VANG if vang else XANH)
    return {"muc": muc, "do": do, "vang": vang, "chua_do": []}


def doc_neo_da_commit(repo: Path, study: str, ref: str = "HEAD") -> Optional[Dict[str, Any]]:
    """Neo ở `ref` của git (không đọc đĩa). Không có repo git / chưa commit / hỏng ⇒ None."""
    repo = Path(repo)
    if not (repo / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{THU_MUC_NEO}/{study}.json"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def kiem(repo: Path, study: str, out_dir: Path, ref: str = "HEAD") -> Dict[str, Any]:
    return doi_chieu(doc_neo_da_commit(repo, study, ref), out_dir, study)


def ghi_neo(repo: Path, study: str, out_dir: Path, *, ghi: bool, ref: str = "HEAD") -> Dict[str, Any]:
    """Neo trạng thái hiện tại vào `<repo>/qms/neo_bam/<mã>.json` (chưa commit — người/máy commit qua PR).
    Từ chối khi đối chiếu với neo đã commit đang 🔴."""
    dc = kiem(repo, study, out_dir, ref)
    if dc["muc"] == DO:
        return {"ket": "tu_choi", "doi_chieu": dc}
    try:
        neo = chup_neo(out_dir, study)
    except (OSError, ValueError) as e:
        return {"ket": "tu_choi", "doi_chieu": {**dc, "chua_do": [f"không đọc được bằng chứng khoá ({e})"]}}
    dich = Path(repo) / THU_MUC_NEO / f"{study}.json"
    noi_dung = json.dumps(neo, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    cu = dich.read_text(encoding="utf-8") if dich.is_file() else None
    if cu == noi_dung:
        return {"ket": "khong_doi", "doi_chieu": dc, "tep": str(dich)}
    if ghi:
        dich.parent.mkdir(parents=True, exist_ok=True)
        dich.write_text(noi_dung, encoding="utf-8", newline="\n")
    return {"ket": "da_ghi" if ghi else "se_ghi", "doi_chieu": dc, "tep": str(dich), "neo": neo}


def _cac_de_tai(exports: Path) -> List[str]:
    import thu_muc_test_exports as TMTE  # noqa: PLC0415

    return [d.name for d in TMTE.thu_muc_de_tai_that(exports)]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Neo băm bằng chứng khoá (sổ cái · vết · sổ khoá · bản lưu) vào git.")
    ap.add_argument("viec", choices=["kiem", "chup"])
    nhom = ap.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--study")
    nhom.add_argument("--tat-ca", action="store_true", help="mọi đề tài thật (REAL_STUDY_DENYLIST) đang có thư mục")
    ap.add_argument("--repo", default=str(BASE), help="repo chứa qms/neo_bam (mặc định: repo của công cụ)")
    ap.add_argument("--exports", default=None, help="thư mục exports chứa bằng chứng (mặc định: <repo>/exports)")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--ghi", action="store_true", help="chup: ghi tệp neo (mặc định chạy thử)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    exports = Path(a.exports) if a.exports else repo / "exports"
    studies = [a.study] if a.study else _cac_de_tai(exports)
    ma = 0
    ket_json = []
    for st in studies:
        out = exports / st
        if a.viec == "kiem":
            kq = kiem(repo, st, out, a.ref)
            ket_json.append({"study": st, **kq})
            ma = max(ma, MA_THOAT[kq["muc"]])
            if not a.json:
                print(f"{BIEU_TUONG[kq['muc']]} neo băm {st}")
                for nhan, ds in (("🔴", kq["do"]), ("🟡", kq["vang"]), ("⚪", kq["chua_do"])):
                    for x in ds:
                        print(f"  {nhan} {x}")
            continue
        kq = ghi_neo(repo, st, out, ghi=a.ghi, ref=a.ref)
        ket_json.append({"study": st, "ket": kq["ket"], "tep": kq.get("tep"), "doi_chieu": kq["doi_chieu"]})
        if kq["ket"] == "tu_choi":
            ma = MA_THOAT_TU_CHOI
        if not a.json:
            if kq["ket"] == "tu_choi":
                ly = kq["doi_chieu"]["do"] or kq["doi_chieu"]["chua_do"]
                print(f"⛔ {st}: KHÔNG neo — " + "; ".join(ly), file=sys.stderr)
            elif kq["ket"] == "khong_doi":
                print(f"🟢 {st}: neo trên đĩa đã trùng trạng thái hiện tại")
            else:
                n = kq["neo"]
                print(f"{'✍️ đã ghi' if a.ghi else '• sẽ ghi'} {kq['tep']}: sổ cái {n['so_cai']['n']} bản ghi · vết "
                      f"{n['vet']['n']} dòng · {sum(len(v) for v in n['so_khoa'].values())} phiên bản khoá · "
                      f"{sum(len(v) for v in n['luu_tru'].values())} bản lưu"
                      + ("" if a.ghi else " (chạy thử — thêm --ghi)") + " — nhớ commit qua PR")
    if a.json:
        print(json.dumps(ket_json, ensure_ascii=False))
    return ma


if __name__ == "__main__":
    sys.exit(main())
