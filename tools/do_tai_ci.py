#!/usr/bin/env python3
"""Đo TẢI CI GitHub Actions của hai repo — để đánh giá lại phương án giảm tải sau 7 ngày.

21/12/2026 — bác sĩ duyệt nguyên văn «Duyệt A» (gói `audit/GOI-QUYET-DINH-GIAM-TAI-CI_20261221.md` ở repo gốc): thi công
phương án A (bỏ `push` của giả lập · tệp hồ sơ không kích hoạt giả lập · PR nháp không chạy CI nặng). Gói ghi tiêu chí:
sau 7 ngày, nếu thời gian chạm trần 20 job ĐỒNG THỜI còn > 25 % thời gian hoạt động ⇒ trình phương án B. Công cụ này
đo lại đúng các con số của gói, bằng ĐÚNG cách đo của gói:

  • chỉ tính job ĐÃ NHẬN RUNNER (`runner_name` có giá trị) — job bị huỷ khi còn xếp hàng vẫn có `started_at`; tính cả
    chúng làm tổng phút bị thổi phồng (lần đo đầu 21/12 ra 71.993 phút thay vì 28.657);
  • phút-runner = completed_at − started_at; thời gian chờ = started_at − created_at;
  • «chạm trần» = phần thời gian có ≥ 20 job chạy cùng lúc trên TỔNG thời gian có ít nhất một job chạy (gộp hai repo —
    trần là của tài khoản).

Mốc 18–21/12/2026 (3,59 ngày, hai repo): 28.657 phút-runner (≈ 7.980 phút/ngày), giả lập 54,8 %, chạm trần 47 %.

Kết luận in ra:
  🟢 chạm trần ≤ 25 % — giữ phương án A · 🟠 > 25 % — trình gói phương án B ·
  ⚪ CHƯA ĐO ĐƯỢC — khung < 7 ngày hoặc không lấy được job (KHÔNG bao giờ coi là xanh).

Cách dùng:
  python3 tools/do_tai_ci.py --tu 2026-12-22                    # đo sống qua `gh`, mặc định hai repo của hệ
  python3 tools/do_tai_ci.py --tu 2026-12-22 --luu /đường/x.json # lưu job thô (ngoài OneDrive) để phân tích lại
  python3 tools/do_tai_ci.py --tep /đường/x.json                # phân tích lại tệp đã lưu, không gọi mạng
Mã thoát: 0 = 🟢 · 1 = 🟠 · 2 = ⚪.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

REPO_MAC_DINH = ("drluanbv175/medical-ebm-automation", "drluanbv175/EBM-drluanbv175")
TRAN_DONG_THOI = 20          # trần job đồng thời của tài khoản (đo 16/12/2026)
NGUONG_CHAM_TRAN = 25.0      # % — gói GIAM-TAI-CI: vượt ⇒ trình phương án B
SO_NGAY_TOI_THIEU = 7.0      # gói: đánh giá lại SAU 7 ngày
MOC = {"khung": "18–21/12/2026", "so_ngay": 3.59, "tong_phut": 28657, "phut_moi_ngay": 7980,
       "ty_le_gia_lap": 54.8, "cham_tran": 47.0}


def _gio(s: Optional[str]) -> Optional[dt.datetime]:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


# ══════════════════════════════ phần THUẦN (kiểm thử ngoại tuyến) ══════════════════════════════
def job_that(jobs: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Job đã thật sự chạy: có runner, có giờ bắt đầu/kết thúc, kết thúc không trước bắt đầu."""
    ra = []
    for j in jobs:
        bd, xong = _gio(j.get("bd")), _gio(j.get("xong"))
        if j.get("runner") and bd and xong and xong >= bd:
            ra.append(j)
    return ra


def phut(j: Dict[str, Any]) -> float:
    return (_gio(j["xong"]) - _gio(j["bd"])).total_seconds() / 60


def dong_thoi(jobs: Sequence[Dict[str, Any]], tran: int = TRAN_DONG_THOI) -> Dict[str, float]:
    """{gio_hoat_dong, cham_tran (%), dinh} theo dòng sự kiện bắt đầu/kết thúc của các job ĐÃ CHẠY."""
    su_kien = []
    for j in jobs:
        su_kien += [(_gio(j["bd"]), 1), (_gio(j["xong"]), -1)]
    su_kien.sort(key=lambda x: (x[0], x[1]))   # cùng thời điểm: kết thúc trước bắt đầu (không đếm chồng giả)
    dang, truoc, hoat, cham, dinh = 0, None, 0.0, 0.0, 0
    for luc, d in su_kien:
        if truoc is not None and dang > 0:
            giay = (luc - truoc).total_seconds()
            hoat += giay
            if dang >= tran:
                cham += giay
        dang += d
        dinh = max(dinh, dang)
        truoc = luc
    return {"gio_hoat_dong": hoat / 3600, "cham_tran": (100 * cham / hoat) if hoat else 0.0, "dinh": dinh}


def tong_hop(jobs_tho: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Số đo của gói từ danh sách job thô (mỗi job: repo, wf, ev, run, runner, tao, bd, xong, ket)."""
    that = job_that(jobs_tho)
    tong = sum(phut(j) for j in that)
    theo_wf: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"phut": 0.0, "job": 0, "luot": set(), "cho": []})
    gia_lap_su_kien: Dict[str, float] = defaultdict(float)
    for j in that:
        g = theo_wf[f"{j.get('repo', '?')}:{j['wf']}"]
        g["phut"] += phut(j)
        g["job"] += 1
        g["luot"].add(j.get("run"))
        g["cho"].append((_gio(j["bd"]) - _gio(j["tao"])).total_seconds() / 60 if j.get("tao") else 0.0)
        if j["wf"].startswith("gia-lap"):
            gia_lap_su_kien[j.get("ev", "?")] += phut(j)
    bang = []
    for k, g in sorted(theo_wf.items(), key=lambda x: -x[1]["phut"]):
        cho = sorted(g["cho"])
        bang.append({"workflow": k, "luot": len(g["luot"]), "job": g["job"], "phut": round(g["phut"]),
                     "ty_le": round(100 * g["phut"] / tong, 1) if tong else 0.0,
                     "cho_trung_vi": round(statistics.median(cho), 1) if cho else 0.0,
                     "cho_p90": round(cho[int(0.9 * (len(cho) - 1))], 1) if cho else 0.0})
    moc_thoi_gian = [_gio(j["tao"]) for j in jobs_tho if j.get("tao")] + [_gio(j["xong"]) for j in that]
    so_ngay = ((max(moc_thoi_gian) - min(moc_thoi_gian)).total_seconds() / 86400) if moc_thoi_gian else 0.0
    return {"so_job": len(jobs_tho), "so_job_that": len(that), "tong_phut": round(tong), "so_ngay": round(so_ngay, 2),
            "phut_moi_ngay": round(tong / so_ngay) if so_ngay else 0, "theo_workflow": bang,
            "gia_lap_theo_su_kien": {k: round(v) for k, v in sorted(gia_lap_su_kien.items())}, **dong_thoi(that)}


def ket_luan(kq: Dict[str, Any]) -> tuple:
    """(mã thoát, nhãn, lời) — ⚪ khi chưa đủ dữ kiện, không bao giờ coi là xanh."""
    if not kq["so_job_that"]:
        return 2, "⚪", "CHƯA ĐO ĐƯỢC — không có job nào đã nhận runner trong khung đo"
    if kq["so_ngay"] < SO_NGAY_TOI_THIEU:
        return 2, "⚪", (f"CHƯA ĐO ĐƯỢC — khung {kq['so_ngay']:.1f} ngày < {SO_NGAY_TOI_THIEU:.0f} ngày gói đòi "
                         f"(số đo tạm: chạm trần {kq['cham_tran']:.0f} %)")
    if kq["cham_tran"] > NGUONG_CHAM_TRAN:
        return 1, "🟠", (f"chạm trần {kq['cham_tran']:.0f} % > {NGUONG_CHAM_TRAN:.0f} % ⇒ trình gói phương án B "
                         "(audit/GOI-QUYET-DINH-GIAM-TAI-CI_20261221.md)")
    return 0, "🟢", f"chạm trần {kq['cham_tran']:.0f} % ≤ {NGUONG_CHAM_TRAN:.0f} % ⇒ giữ phương án A"


# ══════════════════════════════ lấy dữ liệu sống qua `gh` ══════════════════════════════
def _gh(duong: str) -> Dict[str, Any]:
    r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", duong],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"gh api {duong}: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout)


def lay_job(repo: str, tu: str) -> List[Dict[str, Any]]:
    """Mọi job của mọi lượt tạo từ ngày `tu` (YYYY-MM-DD) của `repo`."""
    luot, trang = [], 1
    while True:
        rr = _gh(f"/repos/{repo}/actions/runs?per_page=100&page={trang}&created=>={tu}").get("workflow_runs", [])
        luot += rr
        if len(rr) < 100:
            break
        trang += 1
    ra = []
    for r in luot:
        for j in _gh(f"/repos/{repo}/actions/runs/{r['id']}/jobs?per_page=100&filter=all").get("jobs", []):
            ra.append({"repo": repo.split("/")[-1], "wf": r["name"], "ev": r["event"], "run": r["id"],
                       "ket": j.get("conclusion"), "runner": j.get("runner_name"), "tao": j.get("created_at"),
                       "bd": j.get("started_at"), "xong": j.get("completed_at"), "ten": j.get("name")})
    return ra


def in_bao_cao(kq: Dict[str, Any]) -> None:
    print(f"TẢI CI — {kq['so_job_that']}/{kq['so_job']} job đã nhận runner · khung {kq['so_ngay']} ngày")
    print(f"  tổng {kq['tong_phut']} phút-runner (≈ {kq['phut_moi_ngay']} phút/ngày; mốc {MOC['khung']}: "
          f"{MOC['phut_moi_ngay']} phút/ngày)")
    print(f"  chạm trần {TRAN_DONG_THOI} job: {kq['cham_tran']:.1f} % của {kq['gio_hoat_dong']:.1f} giờ hoạt động · "
          f"đỉnh {kq['dinh']} (mốc: {MOC['cham_tran']:.0f} %)")
    print("  | workflow | lượt | job | phút | % | chờ trung vị | chờ p90 |")
    for d in kq["theo_workflow"]:
        print(f"  | {d['workflow']} | {d['luot']} | {d['job']} | {d['phut']} | {d['ty_le']} | {d['cho_trung_vi']} "
              f"| {d['cho_p90']} |")
    print(f"  giả lập theo sự kiện (phút): {kq['gia_lap_theo_su_kien']}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tu", help="ngày bắt đầu khung đo YYYY-MM-DD (đo sống qua gh)")
    ap.add_argument("--repo", action="append", help="owner/tên — lặp được; mặc định hai repo của hệ")
    ap.add_argument("--luu", help="lưu job thô ra tệp JSON (đặt NGOÀI OneDrive)")
    ap.add_argument("--tep", help="phân tích lại tệp JSON đã lưu (không gọi mạng)")
    a = ap.parse_args(argv)
    if a.tep:
        jobs = json.loads(Path(a.tep).read_text(encoding="utf-8"))["jobs"]
    elif a.tu:
        try:
            jobs = [j for repo in (a.repo or REPO_MAC_DINH) for j in lay_job(repo, a.tu)]
        except (RuntimeError, OSError, ValueError) as e:
            print(f"⚪ CHƯA ĐO ĐƯỢC — không lấy được dữ liệu CI: {e}", file=sys.stderr)
            return 2
        if a.luu:
            Path(a.luu).write_text(json.dumps({"tu": a.tu, "jobs": jobs}, ensure_ascii=False), encoding="utf-8",
                                  newline="\n")
    else:
        ap.error("cần --tu hoặc --tep")
    kq = tong_hop(jobs)
    in_bao_cao(kq)
    ma, nhan, loi = ket_luan(kq)
    print(f"{nhan} {loi}")
    return ma


if __name__ == "__main__":
    raise SystemExit(main())
