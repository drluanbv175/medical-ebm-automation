#!/usr/bin/env python3
"""Biểu đồ bản đồ chứng cứ của tổng quan phạm vi (11/12/2026 — YC-06, biến thể scoping_review).

Hai hình mô tả, không suy luận (PRISMA-ScR mục 21 — Tricco 2018, PMID 30178033; JBI — Peters 2020, PMID 33038124):
  - ban-do-nhom: số nguồn theo nhóm của biến biểu đồ hoá — thanh ngang tỷ lệ (%) kèm KTC 95% điểm số Wilson (Wilson
    1927, doi:10.1080/01621459.1927.10502953), ghi «n/N» cạnh mỗi thanh;
  - ban-do-cheo: bản đồ nhiệt bảng chéo hai chiều (số nguồn mỗi ô); ô KHÔNG có nguồn in «0» đỏ = khoảng trống chứng
    cứ trong mẫu đã tìm (không phải bằng chứng «không có tác dụng»).

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_ban_do.phan_tich` của lượt G6 (không tính lại cách khác) và ghi vào JSON
cạnh hình (`bieu_do_chung.luu`).

CLI: python3 tools/bieu_do_ban_do.py ban-do-nhom --du-lieu nguon.csv --cot loai_nguon [--cot-cheo dinh_nghia]
     --ra exports/<mã>/<thư mục hình>/g6-ban-do-nhom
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

_MAU_THANH = "#1f3b73"


def _kiem_kq(kq: Dict[str, Any]) -> List[Dict[str, Any]]:
    nhom = kq.get("nhom") if isinstance(kq, dict) else None
    if not isinstance(nhom, list) or not nhom:
        raise LoiBieuDo("kết quả bản đồ chứng cứ không có nhóm nào (cần ≥ 1 nguồn có mã)")
    return nhom


def ve_nhom(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Thanh ngang: tỷ lệ nguồn mỗi nhóm (%) kèm KTC 95% Wilson; nhãn «n/N» cạnh thanh."""
    BC.kiem_ngon_ngu(ngon_ngu)
    nhom = _kiem_kq(kq)
    vi = ngon_ngu == "vi"
    n_tong = int(kq["n_nguon"])
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.4, max(2.4, 0.48 * len(nhom) + 1.3)))
    y = list(range(len(nhom)))[::-1]
    u = [100 * float(g["ty_le"]) for g in nhom]
    lo = [100 * float(g["ci_95_wilson"][0]) for g in nhom]
    hi = [100 * float(g["ci_95_wilson"][1]) for g in nhom]
    ax.barh(y, u, height=0.58, color=_MAU_THANH, alpha=0.82, edgecolor="#222222", lw=0.6)
    ax.errorbar(u, y, xerr=BC.do_dai_ktc(u, lo, hi), fmt="none",
                ecolor="#222222", elinewidth=0.9, capsize=3)
    for yy, g, h in zip(y, nhom, hi):
        ax.text(h + 1.5, yy, f"{BC.so_dem(g['n'], ngon_ngu)}/{BC.so_dem(n_tong, ngon_ngu)}", va="center", fontsize=8.5)
    ax.set_yticks(y)
    ax.set_yticklabels([str(g.get("nhan") or g["ma"]) for g in nhom])
    ax.set_xlim(0, min(100.0, max(hi) + 14))
    ax.set_xlabel("Tỷ lệ nguồn (%), KTC 95% Wilson" if vi else "Share of sources (%), Wilson 95% CI")
    BC.dinh_dang_truc(ax, ngon_ngu, truc="x")
    so_lieu = {"loai": "ban_do_nhom", "bien": kq.get("bien"), "n_nguon": n_tong, "n_thieu": kq.get("n_thieu"),
               "nhom": [{"ma": g["ma"], "nhan": g.get("nhan"), "n": g["n"], "ty_le": g["ty_le"],
                         "ci_95_wilson": g["ci_95_wilson"]} for g in nhom]}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def ve_cheo(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Bản đồ nhiệt bảng chéo: số nguồn mỗi ô, ô trống in «0» đỏ (khoảng trống chứng cứ)."""
    import numpy as np  # noqa: PLC0415

    BC.kiem_ngon_ngu(ngon_ngu)
    ch = kq.get("bang_cheo") if isinstance(kq, dict) else None
    if not isinstance(ch, dict) or not ch.get("o"):
        raise LoiBieuDo("kết quả bản đồ chứng cứ không có bảng chéo (thiếu cột chéo)")
    vi = ngon_ngu == "vi"
    o = np.array(ch["o"], dtype=float)
    nh_hang = [str(x or m) for x, m in zip(ch.get("nhan_hang") or ch["hang"], ch["hang"])]
    nh_cot = [str(x or m) for x, m in zip(ch.get("nhan_cot") or ch["cot"], ch["cot"])]
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(max(4.6, 1.25 * len(nh_cot) + 2.6), max(2.6, 0.62 * len(nh_hang) + 1.4)))
    im = ax.imshow(o, cmap="Blues", vmin=0, vmax=max(1.0, float(o.max())), aspect="auto")
    for i in range(o.shape[0]):
        for j in range(o.shape[1]):
            v = int(o[i, j])
            if v == 0:
                ax.text(j, i, "0", ha="center", va="center", color="#a23b2a", fontsize=10, fontweight="bold")
            else:
                ax.text(j, i, str(v), ha="center", va="center",
                        color="white" if v > 0.6 * o.max() else "#111111", fontsize=9)
    ax.set_xticks(range(len(nh_cot)))
    ax.set_xticklabels(nh_cot, rotation=20, ha="right")
    ax.set_yticks(range(len(nh_hang)))
    ax.set_yticklabels(nh_hang)
    ax.set_xlabel(str(ch.get("bien_cheo") or ""))
    ax.set_ylabel(str(kq.get("bien") or ""))
    for s_ in ax.spines.values():
        s_.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("Số nguồn" if vi else "Number of sources")
    so_lieu = {"loai": "ban_do_cheo", "bien": kq.get("bien"), "bien_cheo": ch.get("bien_cheo"), "n": ch.get("n"),
               "hang": ch["hang"], "cot": ch["cot"], "o": ch["o"], "so_o_trong": ch.get("so_o_trong"),
               "o_trong": ch.get("o_trong"), "ghi_chu": ("0 đỏ = chưa có nguồn trong mẫu đã tìm (khoảng trống chứng cứ)"
                                                         if vi else "red 0 = no source found (evidence gap)")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _doc(p: Path) -> List[Dict[str, Any]]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: Optional[Sequence[str]] = None) -> int:
    import mo_hinh_ban_do as MBD  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Biểu đồ bản đồ chứng cứ (tổng quan phạm vi). Cần bác sĩ kiểm chứng.")
    ap.add_argument("lenh", choices=("ban-do-nhom", "ban-do-cheo"))
    ap.add_argument("--du-lieu", required=True, type=Path)
    ap.add_argument("--cot", required=True)
    ap.add_argument("--cot-cheo")
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    a = ap.parse_args(argv)
    try:
        kq = MBD.phan_tich(_doc(a.du_lieu), a.cot, a.cot_cheo)
        (ve_nhom if a.lenh == "ban-do-nhom" else ve_cheo)(kq, a.ra, a.ngon_ngu)
    except (LoiBieuDo, MBD.TuChoi) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"Đã vẽ {a.lenh} → {a.ra.as_posix()} — {so(kq['n_nguon'], 0, a.ngon_ngu)} nguồn. Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
