#!/usr/bin/env python3
"""Biểu đồ rừng của loạt thử nghiệm N-of-1 (11/12/2026 — YC-06, biến thể n_of_1).

Một hình (CENT 2015 mục 17a — kết quả TỪNG người kèm độ chính xác, và của nhóm khi gộp; Vohra 2015, PMID 25976398):
  - n-cua-1-forest: mỗi người một dòng — hiệu B − A trung bình qua các chu kỳ kèm KTC 95% theo t (người chỉ có 1 chu kỳ:
    chấm rỗng, không có KTC); dòng cuối là hiệu GỘP (t một mẫu trên trung bình từng người — Jiang 2025, PMID 40690192),
    vẽ hình thoi; đường dọc tại 0 (không khác biệt).

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_n_cua_1.phan_tich` của lượt G6 (không tính lại cách khác) và ghi vào JSON
cạnh hình (`bieu_do_chung.luu`).

CLI: python3 tools/bieu_do_n_cua_1.py n-cua-1-forest --du-lieu nguoi.csv --cot-chu-ky hieu_ck1,hieu_ck2,hieu_ck3
     [--nhan-nguoi record_id] --ra exports/<mã>/<thư mục hình>/g6-n-cua-1-forest
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import bieu_do_chung as BC  # noqa: E402
from bieu_do_chung import LoiBieuDo, so  # noqa: E402

_MAU = "#1f3b73"
_MAU_GOP = "#a23b2a"


def ve_rung(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi", nhan_kq: Optional[str] = None) -> Dict[str, Any]:
    """Biểu đồ rừng từng người + hiệu gộp. `nhan_kq`: tên kết cục cho trục x (vd «Hiệu huyết áp tâm trương B − A»)."""
    BC.kiem_ngon_ngu(ngon_ngu)
    nguoi = kq.get("tung_nguoi") if isinstance(kq, dict) else None
    g = kq.get("gop") if isinstance(kq, dict) else None
    if not isinstance(nguoi, list) or len(nguoi) < 2 or not isinstance(g, dict):
        raise LoiBieuDo("kết quả loạt N-of-1 cần ≥ 2 người và ước lượng gộp")
    vi = ngon_ngu == "vi"
    plt = BC.plt_chuan()
    so_dong = len(nguoi) + 2
    fig, ax = plt.subplots(figsize=(6.4, max(3.0, 0.24 * so_dong + 1.2)))
    y_nguoi = list(range(so_dong - 1, 1, -1))
    tat_ca: List[float] = [float(g["ci_95"][0]), float(g["ci_95"][1])]
    for yy, p in zip(y_nguoi, nguoi):
        tb = float(p["tb"])
        if p.get("ci_95"):
            lo, hi = (float(x) for x in p["ci_95"])
            ax.plot([lo, hi], [yy, yy], color=_MAU, lw=1.0)
            ax.plot(tb, yy, "s", color=_MAU, ms=4)
            tat_ca += [lo, hi]
        else:
            ax.plot(tb, yy, "o", mfc="white", mec=_MAU, ms=4)
            tat_ca.append(tb)
    lo_g, hi_g, tb_g = float(g["ci_95"][0]), float(g["ci_95"][1]), float(g["tb"])
    ax.fill([lo_g, tb_g, hi_g, tb_g], [0, 0.32, 0, -0.32], color=_MAU_GOP, alpha=0.85)
    ax.axvline(0, color="#555555", lw=0.8, ls="--")
    ax.set_yticks([*y_nguoi, 0])
    ax.set_yticklabels([str(p.get("nguoi") or p.get("dong")) for p in nguoi]
                       + ["Gộp (t một mẫu)" if vi else "Pooled (one-sample t)"], fontsize=7)
    rong = max(abs(min(tat_ca)), abs(max(tat_ca))) * 1.08 or 1.0
    ax.set_xlim(-rong, rong)
    ax.set_ylim(-0.8, so_dong - 0.4)
    ax.set_xlabel((nhan_kq or ("Hiệu B − A" if vi else "Difference B − A"))
                  + (", trung bình và KTC 95%" if vi else ", mean and 95% CI"))
    BC.dinh_dang_truc(ax, ngon_ngu, truc="x")
    so_lieu = {"loai": "n_cua_1_forest", "n_nguoi": kq.get("n_nguoi"), "so_chu_ky": kq.get("so_chu_ky_khai"),
               "tung_nguoi": [{"nguoi": p.get("nguoi"), "k": p.get("k"), "tb": p["tb"], "ci_95": p.get("ci_95")}
                              for p in nguoi],
               "gop": {"tb": g["tb"], "ci_95": g["ci_95"], "p": g.get("p"), "df": g.get("df")},
               "ghi_chu": ("KTC từng người chỉ dựa trên các chu kỳ của người đó; chấm rỗng = 1 chu kỳ (không có KTC)"
                           if vi else "Per-patient CIs use that patient's cycles only; open dot = single cycle")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _doc(p: Path) -> List[Dict[str, Any]]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: Optional[Sequence[str]] = None) -> int:
    import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Biểu đồ rừng loạt thử nghiệm N-of-1. Cần bác sĩ kiểm chứng.")
    ap.add_argument("lenh", choices=("n-cua-1-forest",))
    ap.add_argument("--du-lieu", required=True, type=Path)
    ap.add_argument("--cot-chu-ky", required=True, help="các cột hiệu B − A theo thứ tự chu kỳ, cách nhau dấu phẩy")
    ap.add_argument("--nhan-nguoi")
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    a = ap.parse_args(argv)
    try:
        kq = MN1.phan_tich(_doc(a.du_lieu), [c.strip() for c in a.cot_chu_ky.split(",") if c.strip()], a.nhan_nguoi)
        ve_rung(kq, a.ra, a.ngon_ngu)
    except (LoiBieuDo, MN1.TuChoi) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"Đã vẽ {a.lenh} → {a.ra.as_posix()} — {so(kq['n_nguoi'], 0, a.ngon_ngu)} người. Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
