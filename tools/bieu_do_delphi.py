#!/usr/bin/env python3
"""Hình của nghiên cứu đồng thuận chuyên gia Delphi (16/12/2026 — biến thể consensus_delphi, ACCORD 2024).

Một hình (ACCORD 2024 mục R4 — kết quả định lượng cuối từng mục, mục R3 — người tham gia từng vòng; Gattrell 2024,
PMID 38261576):
  - delphi-phan-tram: phần trăm thành viên chấm 7–9 của TỪNG mục qua các vòng (mỗi mục một đường), đường ngang là
    ngưỡng đồng thuận định trước; màu theo phân loại vòng cuối (đưa vào · loại · chưa đồng thuận). Không có KTC — hội
    đồng chọn có chủ đích, chỉ mô tả.

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_delphi.phan_tich` của lượt G6 (không tính lại cách khác) và ghi vào JSON
cạnh hình (`bieu_do_chung.luu`).

CLI: python3 tools/bieu_do_delphi.py delphi-phan-tram --du-lieu hoi_dong.csv --cot-muc m01_v1,m01_v2,m01_v3,…
     --so-vong 3 [--nguong-dong-thuan 0.75] [--n-moi 36] --ra exports/<mã>/<thư mục hình>/g6-delphi-phan-tram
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
import bieu_do_hinh_hoc as HH  # noqa: E402
from bieu_do_chung import LoiBieuDo, so  # noqa: E402

#: màu theo phân loại vòng cuối (đưa vào · loại · chưa đồng thuận)
_MAU = {"dua_vao": "#1f3b73", "loai": "#a23b2a", "chua_dong_thuan": "#8a8a8a"}
_NHAN = {"vi": {"dua_vao": "Đưa vào", "loai": "Loại", "chua_dong_thuan": "Chưa đồng thuận"},
         "en": {"dua_vao": "Included", "loai": "Excluded", "chua_dong_thuan": "No consensus"}}
#: trần số mục vẽ được trên một hình — nhiều hơn thì đường chồng lên nhau, dùng bảng kết quả từng mục của G6
SO_MUC_TOI_DA = 40


#: khoảng cách ít nhất (điểm phần trăm) giữa hai nhãn số mục ở cuối đường
CACH_NHAN = 4.0


def nhan_cuoi_duong(cuoi: Sequence[float], ten: Sequence[str]) -> List[Dict[str, Any]]:
    """Nhãn số mục ở cuối đường: mục cùng giá trị chung một nhãn («2, 4»), nhãn gần nhau giãn ra đủ đọc. 25/12/2026:
    mười hai mục dồn về 90–100% nên các số đè lên nhau."""
    gop: Dict[float, List[str]] = {}
    for y, t in zip(cuoi, ten, strict=True):
        gop.setdefault(round(float(y), 1), []).append(str(t))
    cho = HH.gian_deu(sorted(gop), CACH_NHAN, 103.0)
    return [{"y": y, "chu": ", ".join(gop[y]), "y_nhan": c} for y, c in zip(sorted(gop), cho, strict=True)]


def ve_phan_tram(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi",
                 nhan: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Phần trăm chấm 7–9 từng mục qua các vòng + đường ngưỡng. `nhan`: {tên mục: nhãn từ điển dữ liệu}."""
    BC.kiem_ngon_ngu(ngon_ngu)
    muc = kq.get("muc") if isinstance(kq, dict) else None
    if not isinstance(muc, list) or not muc:
        raise LoiBieuDo("kết quả Delphi cần ít nhất một mục")
    if len(muc) > SO_MUC_TOI_DA:
        raise LoiBieuDo(f"{len(muc)} mục > {SO_MUC_TOI_DA} — trình bày bằng bảng kết quả từng mục của G6")
    if any(len(m.get("vong") or []) < 2 for m in muc):
        raise LoiBieuDo("mỗi mục cần ≥ 2 vòng")
    nguong = float(kq.get("nguong") or 0)
    vi = ngon_ngu == "vi"
    nhan = nhan or {}
    plt = BC.plt_chuan()
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    R = len(muc[0]["vong"])
    x = list(range(1, R + 1))
    da_chu = set()
    for m in muc:
        y = [100 * float(v["p_dong_y"]) for v in m["vong"]]
        tt = m["trang_thai_cuoi"]
        ax.plot(x, y, "-o", color=_MAU[tt], lw=1.0, ms=3, alpha=0.9,
                label=None if tt in da_chu else _NHAN[ngon_ngu][tt])
        da_chu.add(tt)
    for o in nhan_cuoi_duong([100 * float(m["vong"][-1]["p_dong_y"]) for m in muc], [m["muc"] for m in muc]):
        ax.annotate(o["chu"], (x[-1], o["y"]), xytext=(x[-1] + 0.09, o["y_nhan"]), textcoords="data", va="center",
                    fontsize=7.5, color="#222222", bbox={"fc": "white", "ec": "none", "pad": 0.6},
                    arrowprops={"arrowstyle": "-", "lw": 0.4, "color": "#999999", "shrinkA": 0, "shrinkB": 3})
    ax.axhline(100 * nguong, color="#444444", ls="--", lw=0.9,
               label=(f"Ngưỡng {so(100 * nguong, 0, ngon_ngu)}%" if vi else
                      f"Threshold {so(100 * nguong, 0, ngon_ngu)}%"))
    ax.set_xticks(x)
    ax.set_xticklabels([(f"Vòng {r}" if vi else f"Round {r}") for r in x])
    ax.set_xlim(0.8, R + 0.35)
    ax.set_ylim(0, 105)
    ax.set_ylabel("% thành viên chấm 7–9" if vi else "% of panellists rating 7–9", fontsize=8)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, columnspacing=1.2)
    BC.dinh_dang_truc(ax, ngon_ngu, truc="y", nd=0)
    so_lieu = {"loai": "delphi_phan_tram", "n_thanh_vien": kq.get("n_thanh_vien"), "n_moi": kq.get("n_moi"),
               "so_vong": R, "nguong": nguong,
               "phan_hoi": [{"vong": v["vong"], "n": v["n_phan_hoi"]} for v in kq.get("vong") or []],
               "muc": [{"muc": m["muc"], "ten": str(nhan.get(m["ten"]) or m["ten"]),
                        "p_dong_y": [v["p_dong_y"] for v in m["vong"]], "trang_thai_cuoi": m["trang_thai_cuoi"]}
                       for m in muc],
               "ghi_chu": ("Hội đồng chọn có chủ đích — chỉ mô tả, không KTC, không kiểm định (ACCORD 2024 mục R4)"
                           if vi else "Purposively selected panel — descriptive only, no CI, no test (ACCORD 2024 "
                                      "item R4)")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _doc(p: Path) -> List[Dict[str, Any]]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return [{k: (None if v in ("", "NA") else v) for k, v in r.items()} for r in csv.DictReader(f)]


def _ds(x: Optional[str]) -> List[str]:
    return [c.strip() for c in str(x or "").split(",") if c.strip()]


def main(argv: Optional[Sequence[str]] = None) -> int:
    import mo_hinh_delphi as MDP  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Hình đồng thuận Delphi. Cần bác sĩ kiểm chứng.")
    ap.add_argument("lenh", choices=("delphi-phan-tram",))
    ap.add_argument("--du-lieu", required=True, type=Path)
    ap.add_argument("--cot-muc", required=True, help="cột điểm theo mục rồi vòng (m1_v1, m1_v2, …), cách nhau dấu phẩy")
    ap.add_argument("--so-vong", required=True, type=int)
    ap.add_argument("--nguong-dong-thuan", type=float, default=0.75)
    ap.add_argument("--n-moi", type=int)
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    a = ap.parse_args(argv)
    try:
        kq = MDP.phan_tich(_doc(a.du_lieu), _ds(a.cot_muc), a.so_vong, a.nguong_dong_thuan, n_moi=a.n_moi)
        ve_phan_tram(kq, a.ra, a.ngon_ngu)
    except (LoiBieuDo, MDP.TuChoi) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"Đã vẽ {a.lenh} → {a.ra.as_posix()} — {kq['so_muc']} mục × {kq['so_vong']} vòng. Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
