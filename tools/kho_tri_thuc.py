#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KHO TRI THỨC (Knowledge Base) chất lượng — tra bài học TRƯỚC khi sửa, để một lỗi không lặp lại (30/11/2026).

VÌ SAO CÓ. Bài học của hệ nằm rải rác: CAPA đã đóng (mới, `capa.py`), bài học hệ thống trong biên bản hội đồng cổng
(`bai_hoc_he_thong`), hơn 300 tệp nhật ký sự cố ở repo gốc (`audit/nhat-ky/`). Agent sắp sửa một khâu không có MỘT
lệnh để hỏi «việc này đã từng hỏng chưa, đã học được gì» — nên cùng loại lỗi tái diễn (nguyên tắc 10 «cải tiến liên
tục» của bác sĩ 30/11/2026). Căn cứ: ICH Q10 2008 §1.6.1 (quản lý tri thức là yếu tố nền của hệ chất lượng); ISO
9001:2015 §7.1.6 (tri thức của tổ chức).

NGUỒN (đọc SỐNG, không giữ bản chỉ mục riêng — không có bản sao để lệch):
  • CAPA đã ĐÓNG — `<repo>/qms/CAPA/` và `exports/*/qms/CAPA/` (trường `bai_hoc`).
  • Biên bản hội đồng cổng — `exports/*/hoi_dong/<GN>/*.json`, trường `bai_hoc_he_thong` ở mọi tầng.
  • Nhật ký sự cố repo gốc — `<gốc>/audit/nhat-ky/*.md` (dòng đầu «# DD/MM/YYYY — tiêu đề»); gốc = biến môi trường
    `EBM_WORKSPACE_ROOT` hoặc thư mục cha của repo y khoa. Không tìm thấy ⇒ nguồn ghi «không đọc được» (⚪), không lỗi.
Bộ nhớ riêng của Claude (ngoài git) KHÔNG phải nguồn — kho này chỉ chứa thứ đã nằm trong repo.

Lệnh:
  python3 tools/kho_tri_thuc.py tim "<vấn đề>" [--cong G4] [--n 8] [--json]
  python3 tools/kho_tri_thuc.py thong-ke
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402

_TU = re.compile(r"[a-z0-9]+")
_TIEU_DE_NK = re.compile(r"^#\s*(\d{2}/\d{2}/\d{4})\s*[—-]\s*(.+)$")
_CONG_RE = re.compile(r"\bG(10|[0-9])\b")
TU_BO = {"va", "cua", "cho", "voi", "la", "co", "khong", "the", "and", "of", "to", "in", "mot", "cac", "nhung", "da",
         "duoc", "khi", "de", "trong", "tu", "o", "thi", "nay", "do", "theo"}


def _khong_dau(s: Any) -> str:
    t = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


def tach_tu(s: Any) -> List[str]:
    return [w for w in _TU.findall(_khong_dau(s)) if len(w) >= 2 and w not in TU_BO]


def goc_workspace(repo: Path = Q.BASE) -> Optional[Path]:
    env = os.environ.get("EBM_WORKSPACE_ROOT")
    for ung in ([Path(env)] if env else []) + [Path(repo).parent]:
        if (ung / "audit" / "nhat-ky").is_dir():
            return ung
    return None


def _muc(nguon: str, ma: str, tieu_de: str, tom_tat: str, cong: Iterable[str], tu_khoa: Iterable[str],
         duong_dan: Path, ngay: str = "") -> Dict[str, Any]:
    return {"nguon": nguon, "ma": ma, "tieu_de": tieu_de.strip(), "tom_tat": tom_tat.strip(),
            "cong": sorted({g for g in cong if g in Q.CONG}), "tu_khoa": list(tu_khoa),
            "duong_dan": duong_dan.as_posix(),
            "ngay": ngay}


def tu_capa(repo: Path = Q.BASE) -> List[Dict[str, Any]]:
    import capa as C  # noqa: PLC0415

    ra = []
    thu_muc = [Q.thu_muc_qms(None, repo)] + sorted(p for p in (Path(repo) / "exports").glob("*/qms") if p.is_dir())
    for qd in thu_muc:
        for c in C.ds_capa(qd):
            if c.get("trang_thai") != "DONG" or not isinstance(c.get("bai_hoc"), dict):
                continue
            bh = c["bai_hoc"]
            cong = list((c.get("pham_vi") or {}).get("cong") or []) + [x for x in bh.get("ap_dung_cho") or []]
            ra.append(_muc("CAPA", c["ma"], ((c.get("van_de") or {}).get("mo_ta") or "")[:160], bh.get("tom_tat") or "",
                           cong, bh.get("tu_khoa") or [], C.tep_capa(qd, c["ma"]), str(c.get("mo_luc") or "")[:10]))
    return ra


def _duyet_bai_hoc(o: Any) -> Iterable[Dict[str, Any]]:
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "bai_hoc_he_thong" and isinstance(v, list):
                yield from (b for b in v if isinstance(b, dict))
            else:
                yield from _duyet_bai_hoc(v)
    elif isinstance(o, list):
        for x in o:
            yield from _duyet_bai_hoc(x)


def tu_hoi_dong(repo: Path = Q.BASE) -> List[Dict[str, Any]]:
    ra = []
    for p in sorted((Path(repo) / "exports").glob("*/hoi_dong/G*/*.json")):
        try:
            d = Q.doc_json(p)
        except (OSError, ValueError):
            continue
        g = p.parent.name
        for i, b in enumerate(_duyet_bai_hoc(d), 1):
            ra.append(_muc("HOI_DONG", f"{p.stem}#{i}", str(b.get("van_de") or ""), str(b.get("de_xuat") or ""),
                           [g], [str(b.get("pham_vi") or ""), str(b.get("doi_tuong") or "")], p))
    return ra


def tu_nhat_ky(goc: Optional[Path]) -> List[Dict[str, Any]]:
    if goc is None:
        return []
    ra = []
    for p in sorted((goc / "audit" / "nhat-ky").glob("*.md")):
        if p.name.upper().startswith("README"):
            continue
        try:
            dong = p.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        m = _TIEU_DE_NK.match(dong[0].strip()) if dong else None
        if not m:
            continue
        than = " ".join(x.strip() for x in dong[1:12] if x.strip())[:400]
        cong = ["G" + x for x in _CONG_RE.findall(m.group(2) + " " + than)]
        ra.append(_muc("NHAT_KY", p.stem, m.group(2), than, cong,
                       [], p, "-".join(reversed(m.group(1).split("/")))))
    return ra


def tat_ca(repo: Path = Q.BASE) -> Dict[str, Any]:
    goc = goc_workspace(repo)
    return {"muc": tu_capa(repo) + tu_hoi_dong(repo) + tu_nhat_ky(goc), "goc": goc}


def tim(cau_hoi: str, muc: List[Dict[str, Any]], *, cong: Optional[str] = None, n: int = 8) -> List[Dict[str, Any]]:
    """Xếp hạng theo trùng từ (bỏ dấu): tiêu đề ×3, từ khoá ×2, tóm tắt ×1; lọc cổng nếu có. CAPA đóng được ưu tiên
    nhẹ (đã kiểm hiệu lực)."""
    tu = set(tach_tu(cau_hoi))
    if not tu:
        return []
    ra = []
    for m in muc:
        if cong and cong not in m["cong"]:
            continue
        td, tk, tt = set(tach_tu(m["tieu_de"])), set(tach_tu(" ".join(m["tu_khoa"]))), set(tach_tu(m["tom_tat"]))
        diem = 3 * len(tu & td) + 2 * len(tu & tk) + len(tu & tt)
        if diem == 0:
            continue
        if m["nguon"] == "CAPA":
            diem += 1
        ra.append((diem, m))
    ra.sort(key=lambda x: x[1]["ngay"], reverse=True)  # cùng điểm ⇒ mới trước (sắp ổn định hai lượt)
    ra.sort(key=lambda x: -x[0])
    return [dict(m, diem=d) for d, m in ra[:n]]


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Kho tri thức chất lượng — tra bài học trước khi sửa.")
    sub = ap.add_subparsers(dest="viec", required=True)
    p = sub.add_parser("tim")
    p.add_argument("cau_hoi")
    p.add_argument("--cong", choices=Q.CONG)
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--json", action="store_true")
    sub.add_parser("thong-ke")
    a = ap.parse_args(argv)
    kho = tat_ca()
    if a.viec == "thong-ke":
        dem: Dict[str, int] = {}
        for m in kho["muc"]:
            dem[m["nguon"]] = dem.get(m["nguon"], 0) + 1
        print(f"Kho tri thức: {len(kho['muc'])} mục — CAPA đóng {dem.get('CAPA', 0)} · bài học hội đồng "
              f"{dem.get('HOI_DONG', 0)} · nhật ký sự cố {dem.get('NHAT_KY', 0)}")
        if kho["goc"] is None:
            print("⚪ không đọc được nhật ký sự cố repo gốc (đặt EBM_WORKSPACE_ROOT=<thư mục Claude AI>)")
        return 0
    kq = tim(a.cau_hoi, kho["muc"], cong=a.cong, n=a.n)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
        return 0
    if not kq:
        print("Không thấy bài học khớp — «không thấy» không có nghĩa «chưa từng hỏng»; thử từ khoá khác.")
    for m in kq:
        print(f"[{m['nguon']}] {m['ngay']} {m['ma']} (điểm {m['diem']}) {' '.join(m['cong'])}\n   {m['tieu_de'][:160]}"
              f"\n   ⇒ {m['tom_tat'][:220]}\n   {m['duong_dan']}")
    if kho["goc"] is None:
        print("⚪ chưa gồm nhật ký sự cố repo gốc (đặt EBM_WORKSPACE_ROOT)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
