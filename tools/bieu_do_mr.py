#!/usr/bin/env python3
"""Biểu đồ ngẫu nhiên Mendel hai mẫu (10/12/2026 — YC-06, biến thể mendelian_randomization).

Bốn hình chuẩn của MR trên thống kê tóm tắt (bộ hình mặc định của MR-Base — Hemani 2018, eLife, PMID 29846171):
  - mr-phan-tan: β SNP–kết cục theo β SNP–phơi nhiễm (định hướng β_X > 0), thanh KTC 95% hai chiều, ba đường ước lượng
    (IVW và trung vị có trọng số qua gốc; MR-Egger có hệ số chặn — Bowden 2015, PMID 26050253);
  - mr-forest: tỷ số Wald từng SNP kèm KTC 95% (sai số bậc nhất) và ba ước lượng gộp;
  - mr-pheu: tỷ số Wald theo độ chính xác 1/SE (bất đối xứng gợi ý đa hiệu có hướng — Bowden 2015);
  - mr-bo-tung: IVW khi bỏ lần lượt từng SNP (một SNP chi phối kết quả?).

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_mr.phan_tich` của lượt G6 (không tính lại cách khác) và ghi vào JSON cạnh
hình (`bieu_do_chung.luu`). Hệ số bỏ-từng-SNP dùng đúng hàm `mo_hinh_mr.ivw`.

CLI: python3 tools/bieu_do_mr.py mr-phan-tan --du-lieu snp.csv --snp snp --beta-x beta_x --se-x se_x
     --beta-y beta_y --se-y se_y --ra exports/<mã>/<thư mục hình>/g6-mr-phan-tan
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import bieu_do_chung as BC  # noqa: E402
from bieu_do_chung import LoiBieuDo, so  # noqa: E402

Z975 = 1.959963984540054
_MAU = {"ivw": "#1f3b73", "egger": "#a23b2a", "trung_vi": "#2f7d32"}


def _ten(pp: str, ngon_ngu: str) -> str:
    vi = ngon_ngu == "vi"
    return {"ivw": "IVW (tác động ngẫu nhiên nhân tính)" if vi else "IVW (multiplicative random effects)",
            "egger": "MR-Egger", "trung_vi": "Trung vị có trọng số" if vi else "Weighted median"}[pp]


def _kiem_kq(kq: Dict[str, Any]) -> List[Dict[str, Any]]:
    tung = kq.get("tung_snp") if isinstance(kq, dict) else None
    if not isinstance(tung, list) or len(tung) < 3:
        raise LoiBieuDo("kết quả ngẫu nhiên Mendel thiếu số liệu từng SNP (cần ≥ 3 SNP)")
    return tung


def dinh_huong(tung: Sequence[Dict[str, Any]]) -> List[Dict[str, float]]:
    """Đổi dấu cả β_X lẫn β_Y của SNP có β_X < 0 (alen tăng phơi nhiễm làm gốc) — như MR-Egger; tỷ số Wald không đổi."""
    ra = []
    for t in tung:
        d = -1.0 if float(t["beta_x"]) < 0 else 1.0
        ra.append({"snp": t["snp"], "bx": d * float(t["beta_x"]), "sx": float(t["se_x"]),
                   "by": d * float(t["beta_y"]), "sy": float(t["se_y"]), "r": float(t["ty_so_wald"]),
                   "se_r": float(t["se_ty_so"])})
    return ra


def ve_phan_tan(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Đồ thị phân tán β_Y theo β_X với ba đường ước lượng (Hemani 2018; Bowden 2015)."""
    import numpy as np  # noqa: PLC0415

    BC.kiem_ngon_ngu(ngon_ngu)
    ds = dinh_huong(_kiem_kq(kq))
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    bx = np.array([e["bx"] for e in ds])
    by = np.array([e["by"] for e in ds])
    ax.errorbar(bx, by, xerr=Z975 * np.array([e["sx"] for e in ds]), yerr=Z975 * np.array([e["sy"] for e in ds]),
                fmt="o", ms=3, color="#444444", ecolor="#b5b5b5", elinewidth=0.6, capsize=0, zorder=2)
    x = np.linspace(0, float(bx.max()) * 1.08, 50)
    i_, e_, w_ = kq["ivw"], kq["egger"], kq["trung_vi"]
    ax.plot(x, i_["beta"] * x, color=_MAU["ivw"], lw=1.2, label=_ten("ivw", ngon_ngu))
    ax.plot(x, e_["chan"] + e_["beta"] * x, color=_MAU["egger"], lw=1.1, ls="--", label=_ten("egger", ngon_ngu))
    ax.plot(x, w_["beta"] * x, color=_MAU["trung_vi"], lw=1.1, ls="-.", label=_ten("trung_vi", ngon_ngu))
    ax.axhline(0, color="#888888", lw=0.5, ls=":")
    vi = ngon_ngu == "vi"
    ax.set_xlabel("Liên quan SNP–phơi nhiễm (β, alen tăng phơi nhiễm)" if vi else
                  "SNP effect on exposure (β, exposure-increasing allele)")
    ax.set_ylabel("Liên quan SNP–kết cục (β)" if vi else "SNP effect on outcome (β)")
    BC.dinh_dang_truc(ax, ngon_ngu)
    ax.legend(loc="upper left", frameon=False)
    ax.text(0.98, 0.02, f"{len(ds)} SNP", transform=ax.transAxes, ha="right", va="bottom", fontsize=8)
    so_lieu = {"loai": "mr_phan_tan", "ngon_ngu": ngon_ngu, "n_snp": len(ds),
               "ivw_beta": i_["beta"], "egger_beta": e_["beta"], "egger_chan": e_["chan"], "trung_vi_beta": w_["beta"],
               "nguon": "Hemani 2018 (PMID 29846171); Bowden 2015 (PMID 26050253)"}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _dong_tom_tat(kq: Dict[str, Any]) -> List[tuple]:
    return [(pp, float(kq[pp]["beta"]), float(kq[pp]["ci_95"][0]), float(kq[pp]["ci_95"][1]))
            for pp in ("ivw", "egger", "trung_vi")]


def ve_forest(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Forest tỷ số Wald từng SNP (xếp tăng dần) + ba ước lượng gộp ở dưới."""
    BC.kiem_ngon_ngu(ngon_ngu)
    ds = sorted(dinh_huong(_kiem_kq(kq)), key=lambda e: e["r"])
    tom = _dong_tom_tat(kq)
    plt = BC.plt_chuan()
    n = len(ds)
    fig, ax = plt.subplots(figsize=(6.4, max(3.6, 0.11 * (n + 5) + 1.0)))
    y = list(range(n + 4, 4, -1))
    lo = [e["r"] - Z975 * e["se_r"] for e in ds]
    hi = [e["r"] + Z975 * e["se_r"] for e in ds]
    for yi, e, a, b in zip(y, ds, lo, hi):
        ax.plot([a, b], [yi, yi], color="#9a9a9a", lw=0.6)
        ax.plot([e["r"]], [yi], "s", ms=2.2, color="#333333")
    for k, (pp, u, a, b) in enumerate(tom):
        yk = 3 - k
        ax.plot([a, b], [yk, yk], color=_MAU[pp], lw=1.4)
        ax.plot([u], [yk], "D", ms=5, color=_MAU[pp])
    ax.axvline(0, color="#777777", lw=0.6, ls=":")
    ax.axvline(tom[0][1], color=_MAU["ivw"], lw=0.6, ls="--")
    ax.set_yticks(y + [3, 2, 1])
    ax.set_yticklabels([e["snp"] for e in ds] + [_ten(pp, ngon_ngu) for pp, *_ in tom], fontsize=5.5 if n > 40 else 8)
    ax.set_ylim(0.3, n + 5)
    rong = max(hi + [t[3] for t in tom]) - min(lo + [t[2] for t in tom])
    ax.set_xlim(min(lo + [t[2] for t in tom]) - 0.04 * rong, max(hi + [t[3] for t in tom]) + 0.04 * rong)
    BC.dinh_dang_truc(ax, ngon_ngu, "x")
    vi = ngon_ngu == "vi"
    ax.set_xlabel("Tỷ số Wald (β kết cục / β phơi nhiễm) và KTC 95%" if vi else
                  "Wald ratio (β outcome / β exposure) and 95% CI")
    so_lieu = {"loai": "mr_forest", "ngon_ngu": ngon_ngu, "n_snp": n,
               "tom_tat": {pp: {"beta": u, "ci_95": [a, b]} for pp, u, a, b in tom},
               "ty_so_wald": {e["snp"]: [e["r"], e["se_r"]] for e in ds}, "nguon": "Hemani 2018 (PMID 29846171)"}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def ve_pheu(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Phễu: tỷ số Wald theo độ chính xác 1/SE, đường dọc IVW và MR-Egger (Bowden 2015)."""
    BC.kiem_ngon_ngu(ngon_ngu)
    ds = dinh_huong(_kiem_kq(kq))
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(5.4, 4.3))
    ax.scatter([e["r"] for e in ds], [1 / e["se_r"] for e in ds], s=14, facecolor="#333333", edgecolor="#111111",
               lw=0.4, zorder=3)
    ax.axvline(kq["ivw"]["beta"], color=_MAU["ivw"], lw=1.1, label=_ten("ivw", ngon_ngu))
    ax.axvline(kq["egger"]["beta"], color=_MAU["egger"], lw=1.0, ls="--", label=_ten("egger", ngon_ngu))
    ax.axvline(0, color="#888888", lw=0.5, ls=":")
    vi = ngon_ngu == "vi"
    ax.set_xlabel("Tỷ số Wald (β kết cục / β phơi nhiễm)" if vi else "Wald ratio (β outcome / β exposure)")
    ax.set_ylabel("Độ chính xác (1 / SE tỷ số Wald)" if vi else "Precision (1 / SE of the Wald ratio)")
    BC.dinh_dang_truc(ax, ngon_ngu)
    ax.legend(loc="upper right", frameon=False)
    chu = (f"hệ số chặn MR-Egger {so(kq['egger']['chan'], 4, ngon_ngu)}, {BC.p_chu(kq['egger']['p_chan'], ngon_ngu)}"
           if vi else f"MR-Egger intercept {so(kq['egger']['chan'], 4, ngon_ngu)}, "
                      f"{BC.p_chu(kq['egger']['p_chan'], ngon_ngu)}")
    ax.text(0.02, 0.02, chu, transform=ax.transAxes, fontsize=8, va="bottom")
    so_lieu = {"loai": "mr_pheu", "ngon_ngu": ngon_ngu, "n_snp": len(ds), "ivw_beta": kq["ivw"]["beta"],
               "egger_beta": kq["egger"]["beta"], "egger_chan": kq["egger"]["chan"],
               "egger_p_chan": kq["egger"]["p_chan"], "nguon": "Bowden 2015 (PMID 26050253)"}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def bo_tung_snp(kq: Dict[str, Any]) -> List[Dict[str, Any]]:
    """IVW (cùng hàm `mo_hinh_mr.ivw`) khi bỏ lần lượt từng SNP."""
    import mo_hinh_mr as MMR  # noqa: PLC0415

    tung = _kiem_kq(kq)
    ra = []
    for i, t in enumerate(tung):
        con = [x for k, x in enumerate(tung) if k != i]
        r = MMR.ivw([x["beta_x"] for x in con], [x["beta_y"] for x in con], [x["se_y"] for x in con])
        ra.append({"bo": t["snp"], "beta": r["beta"], "ci_95": list(r["ci_95"])})
    return ra


def ve_bo_tung(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """IVW bỏ từng SNP (xếp theo ước lượng) kèm đường IVW đủ SNP."""
    BC.kiem_ngon_ngu(ngon_ngu)
    ds = sorted(bo_tung_snp(kq), key=lambda e: e["beta"])
    plt = BC.plt_chuan()
    n = len(ds)
    fig, ax = plt.subplots(figsize=(6.0, max(3.6, 0.11 * (n + 3) + 1.0)))
    y = list(range(n + 2, 2, -1))
    for yi, e in zip(y, ds):
        ax.plot(e["ci_95"], [yi, yi], color="#9a9a9a", lw=0.6)
        ax.plot([e["beta"]], [yi], "s", ms=2.2, color="#333333")
    i_ = kq["ivw"]
    ax.plot(list(i_["ci_95"]), [1, 1], color=_MAU["ivw"], lw=1.4)
    ax.plot([i_["beta"]], [1], "D", ms=5, color=_MAU["ivw"])
    ax.axvline(i_["beta"], color=_MAU["ivw"], lw=0.6, ls="--")
    ax.axvline(0, color="#777777", lw=0.6, ls=":")
    vi = ngon_ngu == "vi"
    ax.set_yticks(y + [1])
    ax.set_yticklabels([("bỏ " if vi else "without ") + e["bo"] for e in ds]
                       + ["IVW đủ SNP" if vi else "IVW, all SNPs"], fontsize=5.5 if n > 40 else 8)
    ax.set_ylim(0.3, n + 3)
    BC.dinh_dang_truc(ax, ngon_ngu, "x")
    ax.set_xlabel("Ước lượng IVW và KTC 95%" if vi else "IVW estimate and 95% CI")
    bmin, bmax = ds[0]["beta"], ds[-1]["beta"]
    so_lieu = {"loai": "mr_bo_tung", "ngon_ngu": ngon_ngu, "n_snp": n, "ivw_du": i_["beta"],
               "khoang_bo_tung": [bmin, bmax], "bo_tung": ds, "nguon": "Hemani 2018 (PMID 29846171)"}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


VE = {"mr-phan-tan": ve_phan_tan, "mr-forest": ve_forest, "mr-pheu": ve_pheu, "mr-bo-tung": ve_bo_tung}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lenh", choices=("mr-phan-tan", "mr-forest", "mr-pheu", "mr-bo-tung"))
    ap.add_argument("--du-lieu", type=Path, required=True, help="CSV mỗi dòng một SNP (alen đã hài hoà)")
    for k in ("snp", "beta-x", "se-x", "beta-y", "se-y"):
        ap.add_argument(f"--{k}", default=k.replace("-", "_"))
    ap.add_argument("--ra", type=Path, required=True)
    ap.add_argument("--ngon-ngu", default="vi", choices=BC.NGON_NGU)
    a = ap.parse_args(argv)
    import csv  # noqa: PLC0415

    import mo_hinh_mr as MMR  # noqa: PLC0415

    with a.du_lieu.open(encoding="utf-8", newline="") as f:
        hang = list(csv.DictReader(f))
    try:
        kq = MMR.phan_tich(hang, a.snp, a.beta_x, a.se_x, a.beta_y, a.se_y)
        VE[a.lenh](kq, a.ra, a.ngon_ngu)
    except (MMR.TuChoi, LoiBieuDo) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"đã vẽ {a.ra} — Cần bác sĩ kiểm chứng")
    return 0


if __name__ == "__main__":
    sys.exit(main())
