#!/usr/bin/env python3
"""Build review-only queue from surveillance evidence to clinical knowledge packs."""
from __future__ import annotations

import argparse
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from pathlib import Path

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.database import init_db  # noqa: E402
from app.services.ban_tin_loc import CO_TINH_NANG as CO_BAN_TIN  # noqa: E402
from app.services.ban_tin_loc import BanTinLocLoi, bat_ban_tin_loc  # noqa: E402
from app.services.knowledge_pack_surveillance import (  # noqa: E402
    build_knowledge_pack_update_queue,
    write_knowledge_pack_update_queue,
)
from app.services.lich_hoi_thao import CO_TINH_NANG, LichHoiThaoLoi, bat_lich_hoi_thao  # noqa: E402
from app.utils.console import configure_unicode_console  # noqa: E402


def main() -> int:
    configure_unicode_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--limit-per-pack", type=int, default=5)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--lich-hoi-thao", type=Path, default=None,
                        help="tệp lịch hội thảo YAML/JSON (ngoài git); chỉ có tác dụng khi "
                             "EBM_KP_QUEUE_LICH_HOI_THAO=1 — mặc định TẮT")
    parser.add_argument("--kho-dashboard", type=Path, default=None,
                        help="kho EBM-Dashboards để máy đo trạng thái có/nối tiếp/chưa có")
    parser.add_argument("--ban-tin-loc", type=Path, default=None,
                        help="tệp bảng lọc bản tin YAML/JSON (phần A/B do bác sĩ lọc, ngoài git); chỉ có tác dụng "
                             "khi EBM_KP_QUEUE_BAN_TIN_LOC=1 — mặc định TẮT")
    args = parser.parse_args()
    if args.ban_tin_loc is not None and not bat_ban_tin_loc():
        print(f"⚪ Đầu vào bảng lọc bản tin đang TẮT — đặt {CO_BAN_TIN}=1 để bật; lượt này bỏ qua tệp bảng lọc.")
    if args.lich_hoi_thao is not None and not bat_lich_hoi_thao():
        print(f"⚪ Đầu vào lịch hội thảo đang TẮT — đặt {CO_TINH_NANG}=1 để bật; lượt này bỏ qua tệp lịch.")

    init_db()
    try:
        if args.preview:
            payload = build_knowledge_pack_update_queue(
                days=args.days, limit_per_pack=args.limit_per_pack,
                lich_hoi_thao=args.lich_hoi_thao, kho_dashboard=args.kho_dashboard,
                ban_tin_loc=args.ban_tin_loc,
            )
            print(f"Knowledge pack update queue: {payload['total_items']} pending item(s)")
            for item in payload["items"]:
                if item.get("source") == "lich_hoi_thao":
                    ma = ",".join(item["reason_codes"][1:]) or "-"
                    print(f"- [{item['priority']}] Hội thảo {item.get('ngay_buoi') or 'chưa rõ ngày'} · hạn "
                          f"{item.get('han') or '?'} · {item['title']} · đo={item['trang_thai_do']} · {ma}")
                    continue
                if item.get("source") == "ban_tin_loc":
                    ma = ",".join(item["reason_codes"][2:]) or "-"
                    refs = ", ".join(item.get("source_refs") or ["no-ref"])
                    print(f"- [{item['priority']}] Bản tin phần {item['phan']} · {item['chu_de']}: {item['title']} "
                          f"({refs}) · {ma}")
                    continue
                refs = ", ".join(item.get("source_refs") or ["no-ref"])
                print(f"- [{item['priority']}] {item['pack_label']}: {item['title']} ({refs})")
            return 0

        path = write_knowledge_pack_update_queue(
            days=args.days,
            limit_per_pack=args.limit_per_pack,
            output_path=args.output,
            lich_hoi_thao=args.lich_hoi_thao,
            kho_dashboard=args.kho_dashboard,
            ban_tin_loc=args.ban_tin_loc,
        )
    except LichHoiThaoLoi as exc:
        print(f"⛔ Tệp lịch hội thảo không qua cổng: {exc}", file=sys.stderr)
        return 2
    except BanTinLocLoi as exc:
        print(f"⛔ Tệp bảng lọc bản tin không qua cổng: {exc}", file=sys.stderr)
        return 2
    print(f"Đã ghi queue cập nhật knowledge pack: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
