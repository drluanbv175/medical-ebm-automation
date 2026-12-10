#!/usr/bin/env python3
"""Điểm sẵn sàng công bố: gộp bốn thành phần đã có bộ đo của hệ thành một điểm duy nhất, kèm độ phủ.

VÌ SAO (10/12/2026, YC-17 «Publication Readiness Score»): hệ đã có từng mảnh — bảng điểm cổng
(`cham_diem_nghien_cuu.cham`), kiểm thể lệ tạp chí + chuẩn báo cáo K18 (`kiem_ban_thao_tap_chi.kiem`), cổng trích dẫn
và rút bài A12 (`run_g10_assemble.citation_verification_ok`, có receipt máy-kiểm + chữ ký), báo cáo chất lượng G9
(liêm chính tác giả) — nhưng chưa có MỘT câu trả lời «bản này đã sẵn sàng nộp chưa». Công cụ này chỉ GỘP, không đo lại
theo cách khác và không nới chuẩn của bộ đo nào.

Thành phần (mỗi thành phần ĐẠT / CHƯA ĐẠT / ⚪ CHƯA ĐO):
  P1 cổng G0–G9 đều ĐẠT theo bảng điểm cổng (chưa tới/chưa làm tiếp/chờ người/chưa đạt ⇒ CHƯA ĐẠT;
     chỉ thiếu phép đo ⇒ ⚪)
  P2 bản thảo không vi phạm thể lệ tạp chí đích + K18 ở chế độ nộp (cần --ban-thao và --tap-chi; thiếu ⇒ ⚪)
  P3 cổng trích dẫn A12 sạch: không PARTIAL, receipt rút bài all_clean, hash và chữ ký khớp
  P4 G9_QUALITY_REPORT.json trạng thái PASS (chưa có báo cáo ⇒ ⚪)

Điểm (thang nội bộ, KHÔNG phải thang quốc tế): 100 × số thành phần ĐẠT / số thành phần đo được; độ phủ = số đo được / 4.
SẴN SÀNG chỉ khi đo đủ 4/4 và cả 4 ĐẠT — ⚪ không bao giờ tính đạt. Chỉ đọc: không ghi tệp, không ký, không khoá.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

CONG_CONG_BO = ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9")
THANH_PHAN = ("P1_cong", "P2_ban_thao", "P3_trich_dan", "P4_liem_chinh")
TEN = {"P1_cong": "Cổng G0–G9 đạt", "P2_ban_thao": "Bản thảo hợp thể lệ tạp chí + K18 (chế độ nộp)",
       "P3_trich_dan": "Trích dẫn + rút bài A12 sạch", "P4_liem_chinh": "Liêm chính tác giả G9 PASS"}
KHONG_DAT_CONG = ("CHUA_TOI", "CHUA_LAM_TIEP", "CHUA_DAT", "CHO_NGUOI")
DISCLAIMER = "Cần bác sĩ kiểm chứng."


def _kq(trang_thai: str, ly_do: str, **them: Any) -> Dict[str, Any]:
    return {"trang_thai": trang_thai, "ly_do": ly_do, **them}


def do_cong(study: str, out_dir: Path, cham: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    if cham is None:
        import cham_diem_nghien_cuu as CD  # noqa: PLC0415

        cham = CD.cham
    try:
        bang = cham(study, out_dir, cong=list(CONG_CONG_BO))
    except Exception as exc:  # noqa: BLE001 — không chấm được ⇒ ⚪, không đoán
        return _kq("CHUA_DO", f"bảng điểm cổng lỗi: {type(exc).__name__}")
    tt = {r["gate"]: r["trang_thai"] for r in bang.get("cong", [])}
    thieu = [g for g in CONG_CONG_BO if g not in tt]
    if thieu:
        return _kq("CHUA_DO", f"bảng điểm thiếu cổng {', '.join(thieu)}")
    chua = [f"{g} {tt[g]}" for g in CONG_CONG_BO if tt[g] in KHONG_DAT_CONG]
    if chua:
        return _kq("CHUA_DAT", "chưa đạt: " + ", ".join(chua), diem_de_tai=bang.get("diem_de_tai"))
    chua_do = [g for g in CONG_CONG_BO if tt[g] != "DAT"]
    if chua_do:
        return _kq("CHUA_DO", "chưa đo đủ: " + ", ".join(chua_do), diem_de_tai=bang.get("diem_de_tai"))
    return _kq("DAT", "G0–G9 đều ĐẠT", diem_de_tai=bang.get("diem_de_tai"))


def do_ban_thao(ban_thao: Optional[Path], tap_chi: Optional[str],
                kiem: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    if not ban_thao or not tap_chi:
        return _kq("CHUA_DO", "chưa chỉ bản thảo (--ban-thao) và tạp chí đích (--tap-chi)")
    if kiem is None:
        import kiem_ban_thao_tap_chi as KB  # noqa: PLC0415

        kiem = KB.kiem
    kq = kiem(Path(ban_thao), tap_chi, nop=True)
    if kq.get("ma") == 2:
        return _kq("CHUA_DO", kq.get("loi", "không kiểm được bản thảo"))
    vp = list(kq.get("vi_pham") or [])
    if vp:
        return _kq("CHUA_DAT", f"{len(vp)} vi phạm thể lệ/K18", vi_pham=vp[:20])
    return _kq("DAT", "không vi phạm thể lệ tạp chí và K18 (chế độ nộp)")


def do_trich_dan(study: str, out_dir: Path, kiem: Optional[Callable[..., Any]] = None) -> Dict[str, Any]:
    if not (Path(out_dir) / f"A12_CITATION_VERIFICATION_{study}.md").exists():
        return _kq("CHUA_DO", "chưa có artifact A12 (chưa chạy kiem-chung-trich-dan)")
    if kiem is None:
        import run_g10_assemble as R10  # noqa: PLC0415

        kiem = R10.citation_verification_ok
    try:
        ok, ly_do = kiem(study, Path(out_dir))
    except Exception as exc:  # noqa: BLE001
        return _kq("CHUA_DO", f"bộ kiểm A12 lỗi: {type(exc).__name__}")
    return _kq("DAT", "A12 sạch, receipt rút bài khớp") if ok else _kq("CHUA_DAT", ly_do)


def do_liem_chinh(out_dir: Path) -> Dict[str, Any]:
    p = Path(out_dir) / "G9_QUALITY_REPORT.json"
    if not p.exists():
        return _kq("CHUA_DO", "chưa có G9_QUALITY_REPORT.json (chưa tới G9)")
    try:
        st = str(json.loads(p.read_text(encoding="utf-8")).get("status") or "")
    except (OSError, json.JSONDecodeError, AttributeError):
        return _kq("CHUA_DO", "G9_QUALITY_REPORT.json hỏng")
    return _kq("DAT", f"G9 {st}") if st.upper().startswith("PASS") else _kq("CHUA_DAT", f"G9 {st or 'không có status'}")


def gop(thanh_phan: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    do_duoc = [k for k in THANH_PHAN if thanh_phan[k]["trang_thai"] != "CHUA_DO"]
    dat = [k for k in do_duoc if thanh_phan[k]["trang_thai"] == "DAT"]
    diem = round(100 * len(dat) / len(do_duoc), 1) if do_duoc else None
    if len(do_duoc) == len(THANH_PHAN) and len(dat) == len(THANH_PHAN):
        kl = "SAN_SANG"
    elif len(dat) < len(do_duoc):
        kl = "CHUA_SAN_SANG"
    else:
        kl = "CHUA_DO_DU"
    return {"ket_luan": kl, "diem": diem, "do_phu": f"{len(do_duoc)}/{len(THANH_PHAN)}",
            "thang": "nội bộ 0–100 = % thành phần đạt trong số đo được; không phải thang quốc tế"}


def tinh(study: str, out_dir: Path, ban_thao: Optional[Path] = None, tap_chi: Optional[str] = None,
         do: Optional[Dict[str, Callable[..., Dict[str, Any]]]] = None) -> Dict[str, Any]:
    do = do or {}
    tp = {
        "P1_cong": (do.get("P1_cong") or (lambda: do_cong(study, out_dir)))(),
        "P2_ban_thao": (do.get("P2_ban_thao") or (lambda: do_ban_thao(ban_thao, tap_chi)))(),
        "P3_trich_dan": (do.get("P3_trich_dan") or (lambda: do_trich_dan(study, out_dir)))(),
        "P4_liem_chinh": (do.get("P4_liem_chinh") or (lambda: do_liem_chinh(out_dir)))(),
    }
    return {"study": study, "thanh_phan": tp, **gop(tp), "luu_y": "Chỉ đọc — không ký, không khoá. " + DISCLAIMER}


def in_bao_cao(kq: Dict[str, Any]) -> str:
    dau = {"SAN_SANG": "🟢", "CHUA_SAN_SANG": "🔴", "CHUA_DO_DU": "⚪"}[kq["ket_luan"]]
    diem = "—" if kq["diem"] is None else f"{kq['diem']:g}/100"
    dong: List[str] = [f"{dau} Sẵn sàng công bố — {kq['study']}: {kq['ket_luan']} · điểm {diem} · độ phủ {kq['do_phu']}"
                       f" ({kq['thang']})"]
    ky = {"DAT": "🟢", "CHUA_DAT": "🔴", "CHUA_DO": "⚪"}
    for k in THANH_PHAN:
        t = kq["thanh_phan"][k]
        dong.append(f"  {ky[t['trang_thai']]} {TEN[k]}: {t['ly_do']}")
    dong.append(DISCLAIMER)
    return "\n".join(dong)


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Điểm sẵn sàng công bố (gộp cổng · bản thảo · trích dẫn · G9).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--exports", type=Path, help="thư mục exports gốc (mặc định <repo>/exports)")
    ap.add_argument("--ban-thao", type=Path)
    ap.add_argument("--tap-chi")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    goc = a.exports or (Path(__file__).resolve().parents[1] / "exports")
    out_dir = goc / a.study
    if not out_dir.is_dir():
        print(f"không thấy thư mục đề tài {out_dir.as_posix()}", file=sys.stderr)
        return 3
    kq = tinh(a.study, out_dir, a.ban_thao, a.tap_chi)
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else in_bao_cao(kq))
    return 0 if kq["ket_luan"] == "SAN_SANG" else 1


if __name__ == "__main__":
    sys.exit(main())
