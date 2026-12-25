#!/usr/bin/env python3
"""Hình dòng thời gian của báo cáo ca lâm sàng (16/12/2026 — biến thể case_report, CARE 2013).

Một hình (CARE 2013 mục 7 — «depict important dates and times in this case (table or figure)»; mục 10a — diễn tiến qua
các lần theo dõi; Gagnier 2013, PMID 24228906):
  - dong-thoi-gian-ca: mỗi chỉ số lâm sàng một ô, trục hoành là số ngày tính từ mốc 0 (lần khám đầu), mỗi mốc một điểm
    kèm nhãn giá trị; chỉ số chính ở ô trên cùng. Không có KTC, không đường xu hướng — một người bệnh, chỉ mô tả.

MỌI số trên hình lấy từ CÙNG kết quả `mo_hinh_mo_ta_ca.phan_tich` của lượt G6 (không tính lại cách khác) và ghi vào JSON
cạnh hình (`bieu_do_chung.luu`).

CLI: python3 tools/bieu_do_mo_ta_ca.py dong-thoi-gian-ca --du-lieu ca.csv --cot-moc ha_0,ha_14,ha_90,ha_180
     --ngay-moc 0,14,90,180 [--cot-phu k_0,k_14,k_90,k_180] --ra exports/<mã>/<thư mục hình>/g6-dong-thoi-gian-ca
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

_MAU = "#1f3b73"
_MAU_PHU = "#5b7f3a"
#: trần số ô của hình (chỉ số chính + phụ) — nhiều hơn thì hình không đọc được, dùng bảng dòng thời gian của G6
SO_O_TOI_DA = 6


def ve_dong_thoi_gian(kq: Dict[str, Any], dich: Path, ngon_ngu: str = "vi",
                      nhan: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Hình dòng thời gian: mỗi chỉ số một ô xếp dọc, chung trục ngày. `nhan`: {cột: nhãn từ điển dữ liệu}."""
    BC.kiem_ngon_ngu(ngon_ngu)
    chi_so = kq.get("chi_so") if isinstance(kq, dict) else None
    if not isinstance(chi_so, list) or not chi_so:
        raise LoiBieuDo("kết quả báo cáo ca cần ít nhất một chỉ số")
    if len(chi_so) > SO_O_TOI_DA:
        raise LoiBieuDo(f"{len(chi_so)} chỉ số > {SO_O_TOI_DA} ô — trình bày bằng bảng dòng thời gian của G6")
    if any(len(c.get("chuoi") or []) < 2 for c in chi_so):
        raise LoiBieuDo("mỗi chỉ số cần ≥ 2 mốc trên dòng thời gian")
    vi = ngon_ngu == "vi"
    nhan = nhan or {}
    plt = BC.plt_chuan()
    fig, truc = plt.subplots(len(chi_so), 1, figsize=(6.4, 1.9 * len(chi_so) + 0.8), sharex=True, squeeze=False)
    for i, c in enumerate(chi_so):
        ax = truc[i][0]
        x = [float(m["ngay"]) for m in c["chuoi"]]
        y = [float(m["gia_tri"]) for m in c["chuoi"]]
        mau = _MAU if i == 0 else _MAU_PHU
        ax.plot(x, y, "-o", color=mau, lw=1.2, ms=4)
        ten = str(nhan.get(c["ten"]) or c["ten"])
        ax.set_ylabel(ten, fontsize=8)
        bien = (max(y) - min(y)) or abs(max(y)) or 1.0
        ax.set_ylim(min(y) - 0.15 * bien, max(y) + 0.3 * bien)
        # cùng một chỉ số thì mọi số cùng số chữ số lẻ, đúng như số liệu (25/12/2026: «88,0» cạnh «210» trên một đường)
        le = next((k for k in (0, 1, 2) if all(abs(round(v, k) - v) < 1e-9 for v in y)), 2)
        for xx, yy in zip(x, y):
            HH.ghi_diem(ax, xx, yy, so(yy, le, ngon_ngu), fontsize=7, color=mau)
        BC.dinh_dang_truc(ax, ngon_ngu, truc="y")
    truc[-1][0].set_xlabel("Số ngày từ lần khám đầu (mốc 0)" if vi else "Days from first visit (time point 0)")
    BC.dinh_dang_truc(truc[-1][0], ngon_ngu, truc="x", nd=0)
    so_lieu = {"loai": "dong_thoi_gian_ca", "n_nguoi": 1, "so_moc": kq.get("so_moc"),
               "ngay_moc": kq.get("ngay_moc"), "thoi_gian_theo_doi": kq.get("thoi_gian_theo_doi"),
               "chi_so": [{"ten": c["ten"], "chuoi": [{"ngay": m["ngay"], "gia_tri": m["gia_tri"]} for m in c["chuoi"]],
                           "dau": c["dau"], "cuoi": c["cuoi"], "thay_doi": c["thay_doi"]} for c in chi_so],
               "ghi_chu": ("Một người bệnh — chỉ mô tả diễn tiến, không KTC, không kiểm định (CARE 2013 mục 7, 10a)"
                           if vi else "Single patient — descriptive course only, no CI, no test (CARE 2013 items 7, "
                                      "10a)")}
    BC.luu(fig, dich, so_lieu=so_lieu)
    return so_lieu


def _doc(p: Path) -> List[Dict[str, Any]]:
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _ds(x: Optional[str]) -> List[str]:
    return [c.strip() for c in str(x or "").split(",") if c.strip()]


def main(argv: Optional[Sequence[str]] = None) -> int:
    import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

    ap = argparse.ArgumentParser(description="Hình dòng thời gian của báo cáo ca. Cần bác sĩ kiểm chứng.")
    ap.add_argument("lenh", choices=("dong-thoi-gian-ca",))
    ap.add_argument("--du-lieu", required=True, type=Path)
    ap.add_argument("--cot-moc", required=True, help="các cột chỉ số chính theo thứ tự mốc, cách nhau dấu phẩy")
    ap.add_argument("--ngay-moc", required=True, help="ngày của từng mốc (số ngày từ lần khám đầu), cách nhau dấu phẩy")
    ap.add_argument("--cot-phu", help="cột chỉ số phụ nối tiếp, mỗi chỉ số đủ một cột cho mỗi mốc")
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--ngon-ngu", default="vi", choices=("vi", "en"))
    a = ap.parse_args(argv)
    try:
        kq = MTC.phan_tich(_doc(a.du_lieu), _ds(a.cot_moc), _ds(a.ngay_moc), _ds(a.cot_phu) or None)
        ve_dong_thoi_gian(kq, a.ra, a.ngon_ngu)
    except (LoiBieuDo, MTC.TuChoi) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 2
    print(f"Đã vẽ {a.lenh} → {a.ra.as_posix()} — {kq['so_moc']} mốc, {kq['so_chi_so']} chỉ số. Cần bác sĩ kiểm "
          "chứng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
