#!/usr/bin/env python3
"""Hình của phân tích gộp mạng lưới (11/12/2026 — YC-06, biến thể network_meta_analysis).

Hai hình (PRISMA-NMA 2015, Hutton 2015, PMID 26030634):
  - nma-mang-luoi (mục S3 «hình học mạng lưới»): mỗi can thiệp một nút trên vòng tròn, mỗi so sánh trực tiếp một cạnh;
    độ dày cạnh tỷ lệ số nghiên cứu của so sánh, cỡ nút tỷ lệ số nghiên cứu có can thiệp đó; số nghiên cứu ghi trên
    cạnh.
  - nma-forest (mục 21): hiệu ứng NGẪU NHIÊN của từng can thiệp so với can thiệp tham chiếu kèm KTC 95%, sắp theo
    P-score (Rücker & Schwarzer 2015, PMID 26227148); thang lũy thừa (HR/OR/RR, trục log, đường tại 1) khi kết cục ở
    thang log, nguyên thang (MD, đường tại 0) khi không.

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_gop_mang_luoi.phan_tich` của lượt G6 (không tính lại cách khác) và ghi
vào JSON cạnh hình (`bieu_do_chung.luu`).

CLI: python3 tools/bieu_do_gop_mang_luoi.py {nma-mang-luoi|nma-forest} --du-lieu nghien_cuu.csv --nhan-nghien-cuu
     study_id --can-thiep-1 can_thiep_1 --can-thiep-2 can_thiep_2 --hieu-ung log_hr --sai-so se_log_hr
     [--can-thiep-tham-chieu "Giả dược"] [--thang-hieu-ung log] --ra exports/<mã>/<thư mục hình>/g6-nma-forest
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import bieu_do_chung as BC  # noqa: E402
from bieu_do_chung import LoiBieuDo, so  # noqa: E402

_MAU = "#1f3b73"
_MAU_CANH = "#7a8fb8"


def ve_mang_luoi(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi") -> Dict[str, Any]:
    """Sơ đồ hình học mạng lưới (PRISMA-NMA S3) từ `canh` ({«a vs b»: số nghiên cứu}) của bộ máy."""
    BC.kiem_ngon_ngu(ngon_ngu)
    canh = kq.get("canh") if isinstance(kq, dict) else None
    nut = list(kq.get("can_thiep") or []) if isinstance(kq, dict) else []
    if not isinstance(canh, dict) or len(nut) < 3:
        raise LoiBieuDo("kết quả gộp mạng lưới cần ≥ 3 can thiệp và danh sách so sánh trực tiếp")
    vi = ngon_ngu == "vi"
    cap = []
    for k, n in canh.items():
        a, _, b = str(k).partition(" vs ")
        if a not in nut or b not in nut:
            raise LoiBieuDo(f"so sánh «{k}» có can thiệp ngoài danh sách nút")
        cap.append((a, b, int(n)))
    bac = {t: sum(n for a, b, n in cap if t in (a, b)) for t in nut}
    goc = {t: math.pi / 2 - 2 * math.pi * i / len(nut) for i, t in enumerate(nut)}
    xy = {t: (math.cos(g), math.sin(g)) for t, g in goc.items()}
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    n_max = max(n for _a, _b, n in cap)
    for a, b, n in cap:
        (x1, y1), (x2, y2) = xy[a], xy[b]
        ax.plot([x1, x2], [y1, y2], color=_MAU_CANH, lw=1.0 + 5.0 * n / n_max, zorder=1, solid_capstyle="round")
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, str(n), fontsize=8, ha="center", va="center", zorder=3,
                bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none"})
    b_max = max(bac.values()) or 1
    for t, (x, y) in xy.items():
        ax.scatter([x], [y], s=180 + 900 * bac[t] / b_max, color=_MAU, zorder=2)
        ax.text(1.28 * x, 1.2 * y, t, fontsize=9, ha="center", va="center")
    ax.set_xlim(-1.75, 1.75)
    ax.set_ylim(-1.5, 1.5)
    ax.set_aspect("equal")
    ax.axis("off")
    so_lieu = {"loai": "nma_mang_luoi", "can_thiep": nut, "so_nghien_cuu": kq.get("n_nghien_cuu"),
               "canh": [{"so_sanh": f"{a} vs {b}", "n_nghien_cuu": n} for a, b, n in cap],
               "so_nghien_cuu_theo_can_thiep": bac,
               "ghi_chu": ("độ dày cạnh ∝ số nghiên cứu của so sánh; cỡ nút ∝ số nghiên cứu có can thiệp" if vi else
                           "edge width ∝ number of studies per comparison; node size ∝ studies including the node")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def ve_rung(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi", nhan_kq: Optional[str] = None) -> Dict[str, Any]:
    """Biểu đồ rừng so với tham chiếu (hiệu ứng ngẫu nhiên), sắp theo P-score. Kết quả ở thang log (`kq["thang"]` =
    «log»: log HR/OR/RR) ⇒ vẽ exp(hiệu ứng) trên trục log, đường không khác biệt tại 1."""
    BC.kiem_ngon_ngu(ngon_ngu)
    ref = kq.get("tham_chieu") if isinstance(kq, dict) else None
    ps = kq.get("p_score") if isinstance(kq, dict) else None
    dong = [r for r in (kq.get("ngau_nhien") or []) if r.get("doi_chung") == ref] if isinstance(kq, dict) else []
    if not ref or not isinstance(ps, dict) or len(dong) < 2:
        raise LoiBieuDo("kết quả gộp mạng lưới cần can thiệp tham chiếu, P-score và ≥ 2 so sánh với tham chiếu")
    vi = ngon_ngu == "vi"
    luy_thua = kq.get("thang") == "log"
    dong = sorted(dong, key=lambda r: -float(ps.get(r["can_thiep"], 0)))
    f = math.exp if luy_thua else (lambda z: z)
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.4, max(2.6, 0.42 * len(dong) + 1.3)))
    yy = list(range(len(dong), 0, -1))
    tat_ca: List[float] = []
    for y, r in zip(yy, dong):
        lo, hi, te = f(float(r["ci_95"][0])), f(float(r["ci_95"][1])), f(float(r["te"]))
        ax.plot([lo, hi], [y, y], color=_MAU, lw=1.2)
        ax.plot(te, y, "s", color=_MAU, ms=6)
        tat_ca += [lo, hi]
    ax.axvline(1.0 if luy_thua else 0.0, color="#555555", lw=0.8, ls="--")
    if luy_thua:
        ax.set_xscale("log")
        ax.set_xlim(min(tat_ca) / 1.15, max(tat_ca) * 1.15)
    else:
        rong = max(abs(min(tat_ca)), abs(max(tat_ca))) * 1.1 or 1.0
        ax.set_xlim(-rong, rong)
    ax.set_yticks(yy)
    ax.set_yticklabels([f"{r['can_thiep']}  (P-score {so(float(ps[r['can_thiep']]), 2, ngon_ngu)})" for r in dong],
                       fontsize=8)
    ax.set_ylim(0.3, len(dong) + 0.7)
    ax.set_xlabel((nhan_kq or ("Hiệu ứng" if vi else "Effect")) + (f" so với {ref}, ngẫu nhiên, KTC 95%" if vi else
                                                                    f" versus {ref}, random effects, 95% CI"))
    BC.dinh_dang_truc(ax, ngon_ngu, truc="x")
    so_lieu = {"loai": "nma_forest", "tham_chieu": ref, "thang": "log" if luy_thua else "cong",
               "so_voi_tham_chieu": [{"can_thiep": r["can_thiep"], "te": r["te"], "ci_95": r["ci_95"],
                                      "hien_thi": [f(float(r["te"])), f(float(r["ci_95"][0])),
                                                   f(float(r["ci_95"][1]))], "p_score": ps.get(r["can_thiep"])}
                                     for r in dong],
               "p_score_tham_chieu": ps.get(ref),
               "ghi_chu": ("P-score là mô tả, không thay khoảng tin cậy" if vi else
                           "P-scores are descriptive and do not replace confidence intervals")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _doc(p: Path) -> List[Dict[str, Any]]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: Optional[Sequence[str]] = None) -> int:
    import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Hình phân tích gộp mạng lưới. Cần bác sĩ kiểm chứng.")
    ap.add_argument("lenh", choices=("nma-mang-luoi", "nma-forest"))
    ap.add_argument("--du-lieu", required=True, type=Path)
    for k in MNM.COT:
        ap.add_argument("--" + k.replace("_", "-"), dest=k, required=True)
    ap.add_argument("--can-thiep-tham-chieu", dest="can_thiep_tham_chieu", default=None)
    ap.add_argument("--huong-tot", dest="huong_tot", default="nho_tot", choices=MNM.HUONG)
    ap.add_argument("--thang-hieu-ung", dest="thang_hieu_ung", default="cong", choices=MNM.THANG,
                    help="log: cột hiệu ứng là log HR/OR/RR ⇒ vẽ exp trên trục log")
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    a = ap.parse_args(argv)
    ts = {k: getattr(a, k) for k in (*MNM.COT, "can_thiep_tham_chieu", "huong_tot", "thang_hieu_ung")}
    try:
        kq = MNM.phan_tich(_doc(a.du_lieu), ts)
        if a.lenh == "nma-mang-luoi":
            ve_mang_luoi(kq, a.ra, a.ngon_ngu)
        else:
            ve_rung(kq, a.ra, a.ngon_ngu)
    except (LoiBieuDo, MNM.TuChoi) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"Đã vẽ {a.lenh} → {a.ra.as_posix()} — {so(kq['n_nghien_cuu'], 0, a.ngon_ngu)} nghiên cứu. "
          "Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
