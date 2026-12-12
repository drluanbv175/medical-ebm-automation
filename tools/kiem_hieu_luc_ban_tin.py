#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiểm HIỆU LỰC chống gửi trùng bản tin cảnh báo (đánh giá hiệu lực CAPA-20261212-01).

Sự cố 12/12/2026: lưới tự phóng chạy lại lượt «an toàn thuốc hằng tuần» 15 lần trong một buổi sáng. Mỗi lượt
thoát mã 120 (log ghi vào OneDrive bị treo), nên bị coi là hỏng và bị phóng lại. Mỗi lượt live gửi thêm một
email «[EBM Alert]». Đã sửa ở yk #622 (sổ đã gửi, ghi_buoc), yk #625 (nội dung) và gốc #726 (giãn nhịp).

Công cụ này đo trên dấu vết THẬT sau mốc `--tu` (giờ máy, cùng múi với các log):
  (1) có ≥ 1 lượt tuần đã KẾT THÚC sau mốc — không có ⇒ CHƯA ĐO ĐƯỢC (mã 2), không bao giờ báo đạt;
  (2) không bước nào của các lượt đó thoát mã 120;
  (3) sổ đã gửi `alert_da_gui.jsonl`: mỗi ngày tối đa 1 lần gửi không-force (sổ vắng = 0 lần gửi);
  (4) nhật ký tự phóng: mỗi việc mỗi ngày tối đa `TRAN_PHONG_NGAY` lần.
Mã thoát: 0 ĐẠT · 1 KHÔNG ĐẠT · 2 CHƯA ĐO ĐƯỢC. Dùng làm lệnh cho `tools/capa.py danh-gia` — chỉ chạy danh-gia
khi chạy tay đã ra 0 hoặc 1 (mã 2 ghi vào CAPA như một lượt KHÔNG đạt).

    python3 tools/kiem_hieu_luc_ban_tin.py --tu "2026-12-12 13:05"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROJ = Path(__file__).resolve().parents[1]
LOG_TUAN = PROJ / "data/archive/launchd_weekly.log"
NHAT_KY_PHONG = PROJ / "data/archive/tu_khoi_dong.log"
TEN_SO_DA_GUI = "alert_da_gui.jsonl"   # khớp app/services/notify.py::TEN_SO_DA_GUI (test hợp đồng giữ khớp)
TRAN_PHONG_NGAY = 2                    # khớp tools/tu_khoi_dong.py::TRAN_PHONG_NGAY (repo gốc)
MA_THOAT_FLUSH_HONG = 120

_DINH_DANG = "%Y-%m-%d %H:%M:%S"
_KET_THUC = re.compile(r"^===== (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) : KẾT THÚC — (.*?) =====\s*$")
_MA_BUOC = re.compile(r"\((\w+)\)=(-?\d+)")
_TU_PHONG = re.compile(r"^===== (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) : TỰ PHÓNG (\S+) =====\s*$")


def _doc_dong(duong: Path) -> List[str]:
    try:
        return duong.read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return []


def luot_tuan_sau(log: Path, tu: datetime) -> List[Tuple[datetime, Dict[str, int]]]:
    """Các lượt tuần đã KẾT THÚC từ mốc `tu`: (lúc kết thúc, {bước: mã thoát})."""
    ra = []
    for dong in _doc_dong(log):
        m = _KET_THUC.match(dong)
        if not m:
            continue
        luc = datetime.strptime(m.group(1), _DINH_DANG)
        if luc >= tu:
            ra.append((luc, {b: int(ma) for b, ma in _MA_BUOC.findall(m.group(2))}))
    return ra


def gui_khong_force_theo_ngay(so: Path, tu: datetime) -> Counter:
    """Đếm lần gửi không-force theo ngày ghi trong khoá, chỉ tính bản ghi từ mốc `tu` (đổi `luc` UTC sang giờ máy).
    Dòng hỏng không bị bỏ qua im lặng: đếm vào khoá «dòng hỏng»."""
    dem: Counter = Counter()
    for dong in _doc_dong(so):
        if not dong.strip():
            continue
        try:
            b = json.loads(dong)
            luc = datetime.strptime(b["luc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (ValueError, KeyError, TypeError):
            dem["dòng hỏng"] += 1
            continue
        if luc.astimezone().replace(tzinfo=None) < tu or b.get("force"):
            continue
        dem[str(b.get("ngay"))] += 1
    return dem


def phong_theo_ngay(nhat_ky: Path, tu: datetime) -> Counter:
    """Đếm lần TỰ PHÓNG theo (ngày, mã việc) từ mốc `tu`."""
    dem: Counter = Counter()
    for dong in _doc_dong(nhat_ky):
        m = _TU_PHONG.match(dong)
        if m:
            luc = datetime.strptime(m.group(1), _DINH_DANG)
            if luc >= tu:
                dem[(luc.date().isoformat(), m.group(2))] += 1
    return dem


def danh_gia(tu: datetime, log: Path, so: Path, nhat_ky: Path) -> Tuple[int, List[str]]:
    """Trả (mã thoát, các dòng báo cáo)."""
    dong: List[str] = [f"KIỂM HIỆU LỰC CHỐNG GỬI TRÙNG BẢN TIN — từ {tu.strftime(_DINH_DANG)}"]
    khong_dat = False
    luot = luot_tuan_sau(log, tu)
    if not luot:
        dong.append(f"  ⚪ (1) chưa có lượt tuần nào KẾT THÚC sau mốc ({log.name}) — CHƯA ĐO ĐƯỢC")
        dong += ["KẾT: CHƯA ĐO ĐƯỢC — chờ một lượt tuần thật rồi chạy lại.", "Cần bác sĩ kiểm chứng."]
        return 2, dong
    dong.append(f"  ✅ (1) {len(luot)} lượt tuần đã kết thúc sau mốc (cuối: {luot[-1][0].strftime(_DINH_DANG)})")
    ma_120 = [(luc, b) for luc, cac in luot for b, ma in cac.items() if ma == MA_THOAT_FLUSH_HONG]
    if ma_120:
        khong_dat = True
        dong.append(f"  ❌ (2) {len(ma_120)} bước thoát mã {MA_THOAT_FLUSH_HONG}: "
                    + ", ".join(f"{luc.strftime(_DINH_DANG)} bước ({b})" for luc, b in ma_120[:5]))
    else:
        dong.append(f"  ✅ (2) không bước nào thoát mã {MA_THOAT_FLUSH_HONG}")
    gui = gui_khong_force_theo_ngay(so, tu)
    hong = gui.pop("dòng hỏng", 0)
    vuot_gui = {ngay: n for ngay, n in gui.items() if n > 1}
    if hong or vuot_gui:
        khong_dat = True
        dong.append(f"  ❌ (3) sổ đã gửi: ngày gửi > 1 lần {dict(sorted(vuot_gui.items()))}"
                    + (f"; {hong} dòng hỏng" if hong else ""))
    else:
        dong.append(f"  ✅ (3) sổ đã gửi: {sum(gui.values())} lần gửi không-force, không ngày nào > 1")
    phong = phong_theo_ngay(nhat_ky, tu)
    vuot_phong = {f"{ngay} {ma}": n for (ngay, ma), n in phong.items() if n > TRAN_PHONG_NGAY}
    if vuot_phong:
        khong_dat = True
        dong.append(f"  ❌ (4) tự phóng vượt trần {TRAN_PHONG_NGAY}/ngày: {dict(sorted(vuot_phong.items()))}")
    else:
        dong.append(f"  ✅ (4) tự phóng: {sum(phong.values())} lần, không việc nào vượt {TRAN_PHONG_NGAY}/ngày")
    dong += [f"KẾT: {'KHÔNG ĐẠT' if khong_dat else 'ĐẠT'}", "Cần bác sĩ kiểm chứng."]
    return (1 if khong_dat else 0), dong


def _so_mac_dinh() -> Path:
    sys.path.insert(0, str(PROJ))
    from app.config import settings  # noqa: PLC0415 — nạp muộn: test truyền --so-da-gui, không cần cấu hình app

    return Path(settings.processed_dir) / TEN_SO_DA_GUI


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tu", required=True, help="mốc giờ máy «YYYY-MM-DD HH:MM[:SS]» — chỉ tính dấu vết từ mốc này")
    ap.add_argument("--log-tuan", type=Path, default=LOG_TUAN)
    ap.add_argument("--so-da-gui", type=Path, default=None)
    ap.add_argument("--nhat-ky-phong", type=Path, default=NHAT_KY_PHONG)
    a = ap.parse_args(argv)
    gio = a.tu if a.tu.count(":") == 2 else a.tu + ":00"
    tu = datetime.strptime(gio, _DINH_DANG)
    ma, dong = danh_gia(tu, a.log_tuan, a.so_da_gui or _so_mac_dinh(), a.nhat_ky_phong)
    print("\n".join(dong))
    return ma


if __name__ == "__main__":
    sys.exit(main())
