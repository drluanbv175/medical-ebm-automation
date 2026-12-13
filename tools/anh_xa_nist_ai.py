#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ÁNH XẠ NIST AI RMF 1.0 + NIST AI 600-1 + WHO LMM 2024 ↔ CHỐT CỦA HỆ, và SỔ KIỂM KÊ MÔ HÌNH AI (13/12/2026).

VÌ SAO CÓ
=========
Bác sĩ 13/12/2026: «Hãy thực hiện tất cả vấn đề liên quan hoàn thiện khoá các cổng nghiên cứu, khoa hệ thống nghiên cứu
giúp hệ thống đạt sự tự động tốt nhất và đạt các tiêu chuẩn quốc tế với một hệ thống nghiên cứu.» Bản rà soát hệ 10 cổng
(repo gốc `audit/RA-SOAT-HE-10-CONG-KIEM-CHUNG-MAC_20261213.md` §3.5) đã đọc nguyên văn hai văn bản NIST và đối chiếu
từng mã hành động với cơ chế hệ đang có. Hai văn bản là khung quản trị HỆ, không phải tiêu chí của một cổng G — nên
không nạp vào sổ quy chuẩn theo cổng (Q2/Q6 đòi `ap_dung_cong`), mà đo bằng công cụ riêng này (hướng (a) của bản rà).
Không có phép đo thì ánh xạ chỉ là «chuẩn trên giấy».

LÀM GÌ — ba phép đo
===================
  N1 Nguồn: mỗi văn bản có mã, tên, chuỗi phiên bản, băm SHA-256 của PDF đã đọc (64 hex), ngày đọc, và định danh:
     DOI https (NIST) — văn bản không có DOI (WHO) thì URL chính thức https + ISBN.
  N2 Ánh xạ: mỗi dòng có mã đúng khuôn («600-1 GV|MP|MS|MG-x.y-zzz», «RMF GOVERN|MAP|MEASURE|MANAGE x.y», hoặc
     «WHO-<mã> tr.<trang in> <khoá-ngắn>» — trang in, không phải trang PDF),
     nội dung, cơ chế. Dòng DAT phải có ≥ 1 tệp chốt NẰM TRONG repo, tồn tại, có ít nhất một `def test_`. Dòng
     CHUA_DO phải ghi lý do và KHÔNG BAO GIỜ tính là đạt. Trạng thái khác ⇒ lỗi.
  N3 Kiểm kê mô hình (600-1 GV-1.6-003): mỗi mục khai tệp + tên hằng + mã mô hình; đọc AST tệp đó, hằng phải là chuỗi
     ĐÚNG mã đã khai. Chiều ngược: quét `tools/*.py` và `app/**/*.py`, mọi hằng cấp mô-đun có tên chứa «MODEL» mang
     chuỗi «claude-…» phải có trong sổ — đổi mô hình trong mã mà không sửa sổ (hay ngược lại) ⇒ lệch. Giới hạn: chỉ
     đo hằng cấp mô-đun; chuỗi mô hình viết thẳng trong lời gọi hàm không được kiểm kê ở phép đo này.

Mã thoát: 0 mọi phép đo đạt, không dòng CHUA_DO · 2 không lỗi nhưng còn dòng CHUA_DO (⚪ việc hệ phải xây tiếp) ·
1 có lỗi · 3 tham số sai. Chỉ đọc; không sửa sổ, không gọi mạng. Không phải ý kiến tuân thủ chính thức — Cần bác sĩ kiểm
chứng.

Dùng:  python3 tools/anh_xa_nist_ai.py [kiem] [--json]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE = Path(__file__).resolve().parents[1]
TEP_SO = "config/anh_xa_nist_ai.json"
SCHEMA = "anh_xa_nist_ai/v1"
TRANG_THAI = ("DAT", "CHUA_DO")
MA_NIST_RE = re.compile(r"^(?:600-1 (?:GV|MP|MS|MG)-\d+\.\d+-\d{3}|RMF (?:GOVERN|MAP|MEASURE|MANAGE) \d+\.\d+"
                        r"|WHO-[A-Z0-9-]+ tr\.\d+ [a-z0-9]+(?:-[a-z0-9]+)*)$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MO_HINH_RE = re.compile(r"^claude-[a-z0-9][a-z0-9.-]*$")
THU_MUC_QUET = (("tools", "*.py"), ("app", "**/*.py"))


def _chuoi(x: Any) -> str:
    return x.strip() if isinstance(x, str) else ""


def do_n1(so: Dict[str, Any]) -> List[str]:
    loi: List[str] = []
    nguon = so.get("nguon")
    if not isinstance(nguon, list) or not nguon:
        return ["N1: sổ không khai nguồn NIST nào"]
    for i, n in enumerate(nguon, 1):
        if not isinstance(n, dict):
            loi.append(f"N1 nguồn #{i}: sai khuôn")
            continue
        ten = _chuoi(n.get("ma")) or f"#{i}"
        for k in ("ma", "ten", "phien_ban", "ngay_doc"):
            if not _chuoi(n.get(k)):
                loi.append(f"N1 {ten}: thiếu «{k}»")
        if "doi" in n:
            if not _chuoi(n.get("doi")).startswith("https://doi.org/10."):
                loi.append(f"N1 {ten}: «doi» phải là https://doi.org/10.…")
        elif not (_chuoi(n.get("url")).startswith("https://") and _chuoi(n.get("isbn"))):
            loi.append(f"N1 {ten}: không có DOI thì phải có «url» https chính thức và «isbn»")
        if not SHA256_RE.match(_chuoi(n.get("sha256_pdf"))):
            loi.append(f"N1 {ten}: «sha256_pdf» phải là 64 ký tự hex thường")
    return loi


def _tep_chot_hop_le(goc: Path, rel: str) -> Optional[str]:
    """Lỗi của một tệp chốt (None = hợp lệ): phải nằm TRONG repo, tồn tại, có `def test_`."""
    if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        return f"đường dẫn chốt không hợp lệ «{rel}»"
    p = goc / rel
    if not p.is_file():
        return f"tệp chốt không tồn tại «{rel}»"
    try:
        t = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return f"không đọc được tệp chốt «{rel}»"
    if not re.search(r"^\s*def test_", t, re.M):
        return f"tệp chốt «{rel}» không có test nào"
    return None


def do_n2(so: Dict[str, Any], goc: Path) -> Tuple[List[str], List[str], int]:
    """(lỗi, dòng chưa đo, số dòng đạt)."""
    loi: List[str] = []
    chua: List[str] = []
    dat = 0
    ds = so.get("anh_xa")
    if not isinstance(ds, list) or not ds:
        return ["N2: sổ không có dòng ánh xạ nào"], [], 0
    for i, r in enumerate(ds, 1):
        if not isinstance(r, dict):
            loi.append(f"N2 dòng {i}: sai khuôn")
            continue
        ma = r.get("ma_nist")
        nhan = f"N2 dòng {i} ({', '.join(ma) if isinstance(ma, list) else '?'})"
        if not isinstance(ma, list) or not ma or not all(isinstance(m, str) and MA_NIST_RE.match(m) for m in ma):
            loi.append(f"{nhan}: «ma_nist» phải là danh sách mã đúng khuôn")
            continue
        for k in ("noi_dung", "co_che"):
            if not _chuoi(r.get(k)):
                loi.append(f"{nhan}: thiếu «{k}»")
        tt = r.get("trang_thai")
        if tt not in TRANG_THAI:
            loi.append(f"{nhan}: «trang_thai» phải thuộc {TRANG_THAI}")
            continue
        if tt == "CHUA_DO":
            if not _chuoi(r.get("ly_do_chua_do")):
                loi.append(f"{nhan}: CHUA_DO phải ghi «ly_do_chua_do»")
            else:
                chua.append(f"{', '.join(ma)}: {_chuoi(r.get('ly_do_chua_do'))}")
            continue
        chot = r.get("chot")
        if not isinstance(chot, list) or not chot:
            loi.append(f"{nhan}: DAT phải có ≥ 1 tệp chốt")
            continue
        loi_chot = [e for e in (_tep_chot_hop_le(goc, _chuoi(c)) for c in chot) if e]
        if loi_chot:
            loi += [f"{nhan}: {e}" for e in loi_chot]
            continue
        dat += 1
    return loi, chua, dat


def hang_mo_hinh(p: Path) -> Dict[str, str]:
    """{tên hằng: mã mô hình} của các phép gán CẤP MÔ-ĐUN «TÊN = "claude-…"» (kể cả có chú thích kiểu)."""
    cay = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    ra: Dict[str, str] = {}
    for nut in cay.body:
        if isinstance(nut, ast.Assign):
            dich, gt = nut.targets, nut.value
        elif isinstance(nut, ast.AnnAssign) and nut.value is not None:
            dich, gt = [nut.target], nut.value
        else:
            continue
        if isinstance(gt, ast.Constant) and isinstance(gt.value, str) and gt.value.startswith("claude-"):
            for d in dich:
                if isinstance(d, ast.Name):
                    ra[d.id] = gt.value
    return ra


def do_n3(so: Dict[str, Any], goc: Path) -> List[str]:
    loi: List[str] = []
    ds = so.get("kiem_ke_mo_hinh")
    if not isinstance(ds, list) or not ds:
        return ["N3: sổ không kiểm kê mô hình nào"]
    da_khai: Dict[Tuple[str, str], str] = {}
    for i, m in enumerate(ds, 1):
        if not isinstance(m, dict):
            loi.append(f"N3 mục {i}: sai khuôn")
            continue
        tep, hang, mh = _chuoi(m.get("tep")), _chuoi(m.get("hang")), _chuoi(m.get("mo_hinh"))
        nhan = f"N3 {tep}::{hang or '?'}"
        for k in ("tep", "hang", "mo_hinh", "pham_vi", "muc_dich", "giam_sat_nguoi"):
            if not _chuoi(m.get(k)):
                loi.append(f"{nhan}: thiếu «{k}»")
        if not MO_HINH_RE.match(mh):
            loi.append(f"{nhan}: «mo_hinh» không đúng khuôn claude-…")
        if (tep, hang) in da_khai:
            loi.append(f"{nhan}: khai trùng")
        da_khai[(tep, hang)] = mh
    for (tep, hang), mh in da_khai.items():
        p = goc / tep
        if not tep or ".." in Path(tep).parts or not p.is_file():
            loi.append(f"N3 {tep}::{hang}: tệp không tồn tại trong repo")
            continue
        try:
            thuc = hang_mo_hinh(p)
        except (OSError, SyntaxError, UnicodeDecodeError) as e:
            loi.append(f"N3 {tep}: không đọc được mã ({type(e).__name__})")
            continue
        if thuc.get(hang) != mh:
            loi.append(f"N3 {tep}::{hang}: sổ khai {mh} nhưng mã là {thuc.get(hang) or 'KHÔNG CÓ hằng này'}")
    for thu_muc, mau in THU_MUC_QUET:
        for p in sorted((goc / thu_muc).glob(mau)):
            rel = p.relative_to(goc).as_posix()
            try:
                thuc = hang_mo_hinh(p)
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue  # tệp không phân tích được không thuộc phép đo này (pytest/ruff bắt lỗi cú pháp)
            for hang, mh in thuc.items():
                if "MODEL" in hang.upper() and (rel, hang) not in da_khai:
                    loi.append(f"N3 {rel}::{hang} = {mh}: hằng mô hình CHƯA kiểm kê trong {TEP_SO}")
    return loi


def kiem(goc: Path = BASE) -> Dict[str, Any]:
    try:
        so = json.loads((goc / TEP_SO).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {"ma_thoat": 1, "loi": [f"không đọc được {TEP_SO}: {type(e).__name__}"], "chua_do": [], "dat": 0}
    if not isinstance(so, dict) or so.get("schema") != SCHEMA:
        return {"ma_thoat": 1, "loi": [f"{TEP_SO}: schema phải là {SCHEMA}"], "chua_do": [], "dat": 0}
    l2, chua, dat = do_n2(so, goc)
    loi = do_n1(so) + l2 + do_n3(so, goc)
    ma = 1 if loi else (2 if chua else 0)
    return {"ma_thoat": ma, "loi": loi, "chua_do": chua, "dat": dat}


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Ánh xạ NIST AI RMF/600-1 + WHO LMM ↔ chốt của hệ + kiểm kê mô hình AI")
    ap.add_argument("lenh", nargs="?", default="kiem", choices=("kiem",))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    kq = kiem()
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2))
        return kq["ma_thoat"]
    dau = {0: "🟢 ĐẠT", 1: "🔴 CÓ LỖI", 2: "⚪ CÒN DÒNG CHƯA ĐO"}[kq["ma_thoat"]]
    print(f"{dau} — ánh xạ NIST AI RMF 1.0 / AI 600-1 / WHO LMM 2024: {kq['dat']} dòng đạt · "
          f"{len(kq['chua_do'])} chưa đo · {len(kq['loi'])} lỗi")
    for x in kq["loi"]:
        print(f"  🔴 {x}")
    for x in kq["chua_do"]:
        print(f"  ⚪ {x}")
    print("Không phải ý kiến tuân thủ chính thức. Cần bác sĩ kiểm chứng.")
    return kq["ma_thoat"]


if __name__ == "__main__":
    sys.exit(main())
