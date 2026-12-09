#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HỆ QUẢN LÝ CHẤT LƯỢNG NGHIÊN CỨU — một lệnh xem cả năm cấu phần (30/11/2026).

  Vết kiểm toán (Audit Trail) · CAPA · Sổ khoá (Locking) · Rủi ro (Risk Management) · Kho tri thức (Knowledge Base)

Chỉ ĐỌC (không chạy bộ chấm cổng — dùng `so_khoa.py chup` khi cần đồng bộ với trạng thái khoá sống). Mỗi dòng một màu:
🟢 đạt · 🟡 cần việc · ⚪ chưa đo được/chưa khởi tạo (KHÔNG bao giờ tính xanh) · 🔴 lỗi. Mã thoát 1 khi có 🔴.

Lệnh:
  python3 tools/he_chat_luong.py --study <mã>
  python3 tools/he_chat_luong.py --he-thong
  python3 tools/he_chat_luong.py --tat-ca          # hệ thống + mọi đề tài có study_meta.json
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qms_chung as Q  # noqa: E402
import vet_kiem_toan as V  # noqa: E402

Dong = Tuple[str, str, str, List[str]]  # (màu, cấu phần, tóm tắt, chi tiết)


def _mau(do: List[str], vang: List[str], xam: List[str]) -> str:
    return "🔴" if do else ("🟡" if vang else ("⚪" if xam else "🟢"))


def tong_hop(study: Optional[str], repo: Path = Q.BASE, hom_nay: Optional[str] = None) -> List[Dong]:
    import capa as C  # noqa: PLC0415
    import kho_tri_thuc as KT  # noqa: PLC0415
    import so_khoa as K  # noqa: PLC0415
    import so_rui_ro as R  # noqa: PLC0415

    qd = Q.thu_muc_qms(study, repo)
    ra: List[Dong] = []
    ok, loi, n = V.kiem_chuoi(qd)
    if n == 0 and ok:
        ra.append(("⚪", "Vết kiểm toán", "chưa có sự kiện chất lượng nào", []))
    else:
        ra.append(("🟢" if ok else "🔴", "Vết kiểm toán",
                   f"{n} sự kiện, chuỗi {'nguyên vẹn' if ok else 'HỎNG'}"
                   + (f" · đầu chuỗi {V.dau_chuoi(qd)[:16]}" if ok and n else ""), loi[:5]))
    kq = C.kiem_so(qd, hom_nay)
    dang_mo = sum(v for k, v in kq["dem"].items() if k not in ("DONG", "HUY"))
    ra.append((_mau(kq["do"], kq["vang"], []), "CAPA",
               f"{kq['tong']} bản ghi · đang mở {dang_mo} · đã đóng {kq['dem'].get('DONG', 0)}", kq["do"] + kq["vang"]))
    if study is None:
        rr = R.cham_he_thong(repo)
        ra.append((_mau(rr["do"], rr["vang"], rr["xam"]), "Rủi ro hệ thống",
                   f"{len(rr['hang'])} rủi ro — cao {rr['dem'].get('cao', 0)} · trung bình "
                   f"{rr['dem'].get('trung_binh', 0)} · thấp {rr['dem'].get('thap', 0)}", rr["do"] + rr["xam"]))
        ra.append(("⚪", "Sổ khoá", "không áp dụng cho phạm vi hệ thống (khoá là của khâu đề tài)", []))
    else:
        out = Q.thu_muc_de_tai(study, repo)
        kk = K.kiem(qd, out)
        if kk["chua_chup"] and not kk["do"]:
            ra.append(("⚪", "Sổ khoá", f"chưa khởi tạo — `python3 tools/so_khoa.py chup --study {study} --ghi`", []))
        else:
            ra.append((_mau(kk["do"], kk["vang"], []), "Sổ khoá",
                       f"nguyên vẹn {len(kk['xanh'])} cổng ({', '.join(kk['xanh']) or '—'})", kk["do"] + kk["vang"]))
        try:
            meta = Q.doc_json(out / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
        rr = R.cham_de_tai(meta, qd)
        ra.append((_mau(rr["do"], rr["vang"], rr["xam"]), "Rủi ro đề tài",
                   f"{len(rr['hang'])} rủi ro — cao {rr['dem'].get('cao', 0)} · trung bình "
                   f"{rr['dem'].get('trung_binh', 0)} · thấp {rr['dem'].get('thap', 0)} · chưa đánh giá "
                   f"{rr['dem'].get('chua_danh_gia', 0)}", rr["do"] + rr["vang"] + rr["xam"]))
    kho = KT.tat_ca(repo)
    dem: Dict[str, int] = {}
    for m in kho["muc"]:
        dem[m["nguon"]] = dem.get(m["nguon"], 0) + 1
    ct = [] if kho["goc"] else ["chưa đọc được nhật ký sự cố repo gốc — đặt EBM_WORKSPACE_ROOT"]
    ra.append(("🟢" if kho["goc"] else "⚪", "Kho tri thức",
               f"{len(kho['muc'])} bài học — CAPA đóng {dem.get('CAPA', 0)} · hội đồng {dem.get('HOI_DONG', 0)} · "
               f"nhật ký sự cố {dem.get('NHAT_KY', 0)}", ct))
    return ra


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Hệ quản lý chất lượng nghiên cứu — tổng quan năm cấu phần.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--study")
    g.add_argument("--he-thong", action="store_true")
    g.add_argument("--tat-ca", action="store_true")
    ap.add_argument("--hom-nay")
    a = ap.parse_args(argv)
    if a.tat_ca:
        pham_vi: List[Optional[str]] = [None] + sorted(
            p.parent.name for p in (Q.BASE / "exports").glob("*/study_meta.json") if Q.ma_de_tai_hop_le(p.parent.name))
    elif a.he_thong:
        pham_vi = [None]
    else:
        if not Q.thu_muc_de_tai(a.study).is_dir():
            print(f"❌ không có exports/{a.study}", file=sys.stderr)
            return 2
        pham_vi = [a.study]
    co_do = False
    for st in pham_vi:
        print(f"══ {st or 'HỆ THỐNG'}")
        for mau, ten, tom, ct in tong_hop(st, hom_nay=a.hom_nay):
            co_do |= mau == "🔴"
            print(f"  {mau} {ten:<16} {tom}")
            for x in ct[:6]:
                print(f"       · {x}")
    print("Cần bác sĩ kiểm chứng — công cụ hỗ trợ, không thay quyết định người có thẩm quyền.")
    return 1 if co_do else 0


if __name__ == "__main__":
    # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv (08/12/2026: python3 hệ thống chấm sống sai ⇒ «chưa đạt» giả)
    import moi_truong_venv as _MV
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
