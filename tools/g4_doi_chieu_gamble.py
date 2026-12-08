#!/usr/bin/env python3
"""Đối chiếu khuôn SAP + bộ chấm cổng G4 với TỪNG mục của chuẩn nội dung SAP quốc tế.

Chuẩn đối chiếu (08/12/2026):
- Gamble C et al. Guidelines for the Content of Statistical Analysis Plans in Clinical Trials. JAMA 2017;318:2337–43.
  PMID 29260229, DOI 10.1001/jama.2017.18556 — 55 mục (32 mục đánh số, tách mục con 1a…32d).
- Hiemstra B et al. DEBATE — statistical analysis plans for observational studies. BMC Med Res Methodol 2019;19:233.
  PMID 31818263, DOI 10.1186/s12874-019-0879-5 — Bảng 1 dựng lại trọn danh mục Gamble (có phép tác giả), ghi mục nào
  KHÔNG áp dụng cho nghiên cứu quan sát (10, 19a, 19b) và thêm MỘT mục: biến gây nhiễu tiềm năng và cách xử lý.

Ma trận máy đọc: `config/g4_gamble_2017_ma_tran.json` — mỗi mục có trạng thái cho hai nhóm thiết kế («rct» và
«quan_sat» = thuần tập/bệnh–chứng/cắt ngang). Công cụ này KHÔNG chấm đề tài; nó giữ cho lời tuyên bố «cổng G4 bám
Gamble 2017» TRUNG THỰC:
- đủ đúng 55 mã Gamble + mục nhiễu Hiemstra, không trùng, không thừa;
- tiêu chí nào ma trận viện dẫn thì phải là một `_criterion("G4-…")` có thật trong `tools/g4_quality_gate.py`;
- mốc khuôn nào ma trận viện dẫn thì phải có thật trong mã sinh khuôn (`tools/run_g4_auto.py` hoặc tệp khai riêng);
- «không áp dụng» chỉ được dùng đúng chỗ nguồn cho phép (quan sát: đúng 10/19a/19b theo Hiemstra; RCT: chỉ mục nhiễu
  của Hiemstra) — không thể gắn nhãn «không áp dụng» để giấu một khoảng trống;
- trạng thái khớp bằng chứng: CO_CHOT phải có tiêu chí + mốc khuôn; CHUA_PHU không được có tiêu chí/mốc; …

Chỉ CO_CHOT tính là ĐẠT. MOT_PHAN/CO_KHUON/CHUA_PHU là khoảng trống của hệ (⚪/🟡) — không bao giờ in thành xanh.

Dùng:
    python3 tools/g4_doi_chieu_gamble.py                 # kiểm ma trận + bảng tổng hợp
    python3 tools/g4_doi_chieu_gamble.py --json          # kết quả máy đọc
    python3 tools/g4_doi_chieu_gamble.py --study <mã>    # thêm: dấu khuôn còn trong SAP thật của đề tài

Mã thoát: 0 ma trận trung thực · 1 ma trận sai (tuyên bố không khớp mã sống) · 2 lỗi đầu vào.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

REPO = Path(__file__).resolve().parent.parent
MA_TRAN_MAC_DINH = REPO / "config" / "g4_gamble_2017_ma_tran.json"
TEP_BO_CHAM = "tools/g4_quality_gate.py"
TEP_KHUON_MAC_DINH = "tools/run_g4_auto.py"

# 55 mã mục của Gamble 2017, theo Bảng 1 của Hiemstra 2019 (dựng lại có phép từ Gamble) — 32 mục đánh số.
MA_GAMBLE_2017 = (
    "1a", "1b", "2", "3", "4a", "4b", "4c", "5", "6a", "6b", "6c",
    "7", "8",
    "9", "10", "11", "12", "13a", "13b", "13c", "14", "15",
    "16", "17", "18", "19a", "19b", "19c", "19d", "20",
    "21", "22", "23", "24a", "24b", "24c", "25a", "25b",
    "26a", "26b", "26c", "27a", "27b", "27c", "27d", "27e", "27f", "28", "29", "30", "31", "32a", "32b", "32c", "32d",
)
MA_NHIEU_HIEMSTRA = "H-NHIEU"
# Hiemstra 2019 Bảng 1 — «Not applicable» cho nghiên cứu quan sát: ngẫu nhiên hoá (10), định nghĩa/trình bày tuân thủ
# can thiệp (19a, 19b). Đây là TẬP DUY NHẤT nhóm quan sát được ghi KHONG_AP_DUNG.
KHONG_AP_DUNG_QUAN_SAT = frozenset({"10", "19a", "19b"})
# Mục nhiễu của Hiemstra chỉ dành cho quan sát ⇒ là mục DUY NHẤT nhóm RCT được ghi KHONG_AP_DUNG.
KHONG_AP_DUNG_RCT = frozenset({MA_NHIEU_HIEMSTRA})

CO_CHOT, MOT_PHAN, CO_KHUON, CHUA_PHU, KHONG_AP_DUNG = "CO_CHOT", "MOT_PHAN", "CO_KHUON", "CHUA_PHU", "KHONG_AP_DUNG"
TRANG_THAI = (CO_CHOT, MOT_PHAN, CO_KHUON, CHUA_PHU, KHONG_AP_DUNG)
NHOM = ("rct", "quan_sat")
THIET_KE_THEO_NHOM = {"rct": frozenset({"rct"}), "quan_sat": frozenset({"cohort", "case_control", "cross_sectional"})}
BIEU_TUONG = {CO_CHOT: "🟢", MOT_PHAN: "🟡", CO_KHUON: "🟡", CHUA_PHU: "⚪", KHONG_AP_DUNG: "—"}


def _dam_bao_utf8() -> None:
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def doc_ma_tran(path: Path = MA_TRAN_MAC_DINH) -> dict[str, Any]:
    """Đọc ma trận JSON; lỗi đọc/cú pháp ném ValueError (CLI trả mã 2)."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as loi:
        raise ValueError(f"không đọc được ma trận {path}: {loi}") from loi


def tieu_chi_co_that(nguon_bo_cham: str) -> frozenset[str]:
    """Mã tiêu chí G4 được TẠO thật trong bộ chấm — chỉ tính lời gọi `_criterion("G4-…"`, không tính chuỗi trong
    chú thích/docstring (chốt khớp dòng thi hành, CLAUDE.md §0.8)."""
    return frozenset(re.findall(r"_criterion\(\s*\"(G4-(?:AUTO|HUMAN)-\d+)\"", nguon_bo_cham))


def nhom_cua_thiet_ke(design_code: Any) -> Optional[str]:
    """«rct» / «quan_sat» theo mã thiết kế; thiết kế ngoài phạm vi Gamble/Hiemstra ⇒ None."""
    ma = str(design_code or "").strip().lower()
    for nhom, tap in THIET_KE_THEO_NHOM.items():
        if ma in tap:
            return nhom
    return None


def _loi_o(ma: str, nhom: str, o: Any, tieu_chi: frozenset[str], doc_nguon) -> list[str]:
    """Lỗi của MỘT ô (mục × nhóm): trạng thái hợp lệ, bằng chứng khớp trạng thái, tiêu chí/mốc có thật."""
    vi_tri = f"{ma}/{nhom}"
    if not isinstance(o, Mapping):
        return [f"{vi_tri}: ô không phải object"]
    loi: list[str] = []
    tt = o.get("trang_thai")
    chot = list(o.get("chot") or [])
    moc = list(o.get("moc") or [])
    ghi_chu = str(o.get("ghi_chu") or "").strip()
    if tt not in TRANG_THAI:
        return [f"{vi_tri}: trạng thái lạ {tt!r}"]
    if tt == CO_CHOT and not (chot and moc):
        loi.append(f"{vi_tri}: CO_CHOT phải có cả tiêu chí G4 lẫn mốc khuôn")
    if tt == MOT_PHAN and not (chot and ghi_chu):
        loi.append(f"{vi_tri}: MOT_PHAN phải có tiêu chí G4 và ghi chú phần chưa phủ")
    if tt == CO_KHUON and (chot or not moc):
        loi.append(f"{vi_tri}: CO_KHUON phải có mốc khuôn và KHÔNG có tiêu chí (có tiêu chí thì là CO_CHOT/MOT_PHAN)")
    if tt == CHUA_PHU and (chot or moc or not ghi_chu):
        loi.append(f"{vi_tri}: CHUA_PHU không được có tiêu chí/mốc và phải có ghi chú khoảng trống")
    if tt == KHONG_AP_DUNG and (chot or not ghi_chu):
        loi.append(f"{vi_tri}: KHONG_AP_DUNG phải có ghi chú căn cứ và không có tiêu chí")
    for tc in chot:
        if tc not in tieu_chi:
            loi.append(f"{vi_tri}: tiêu chí {tc} không có lời gọi _criterion trong {TEP_BO_CHAM}")
    tep = str(o.get("moc_tep") or TEP_KHUON_MAC_DINH)
    nguon = doc_nguon(tep)
    if moc and nguon is None:
        loi.append(f"{vi_tri}: không đọc được tệp khuôn {tep}")
    elif moc:
        for m in moc:
            try:
                if not re.search(m, nguon):
                    loi.append(f"{vi_tri}: mốc khuôn /{m}/ không có trong {tep}")
            except re.error as e:
                loi.append(f"{vi_tri}: mốc khuôn /{m}/ không phải regex hợp lệ ({e})")
    return loi


def kiem_ma_tran(ma_tran: Mapping[str, Any], repo_root: Path = REPO) -> list[str]:
    """Danh sách lỗi (rỗng = ma trận trung thực với mã sống)."""
    cache: dict[str, Optional[str]] = {}

    def doc_nguon(tep: str) -> Optional[str]:
        if tep not in cache:
            try:
                cache[tep] = (repo_root / tep).read_text(encoding="utf-8")
            except OSError:
                cache[tep] = None
        return cache[tep]

    nguon_bo_cham = doc_nguon(TEP_BO_CHAM)
    if nguon_bo_cham is None:
        return [f"không đọc được {TEP_BO_CHAM}"]
    tieu_chi = tieu_chi_co_that(nguon_bo_cham)
    muc = ma_tran.get("muc")
    if not isinstance(muc, list):
        return ["ma trận thiếu danh sách «muc»"]
    loi: list[str] = []
    ma_list = [str(m.get("ma")) for m in muc if isinstance(m, Mapping)]
    if len(ma_list) != len(muc):
        loi.append("có mục không phải object")
    trung = sorted({m for m in ma_list if ma_list.count(m) > 1})
    if trung:
        loi.append(f"mã trùng: {', '.join(trung)}")
    can = set(MA_GAMBLE_2017) | {MA_NHIEU_HIEMSTRA}
    thieu = [m for m in (*MA_GAMBLE_2017, MA_NHIEU_HIEMSTRA) if m not in ma_list]
    thua = sorted(set(ma_list) - can)
    if thieu:
        loi.append(f"thiếu mục: {', '.join(thieu)}")
    if thua:
        loi.append(f"mục lạ (không thuộc Gamble 2017/Hiemstra 2019): {', '.join(thua)}")
    for m in muc:
        if not isinstance(m, Mapping):
            continue
        ma = str(m.get("ma"))
        if not str(m.get("tom_tat") or "").strip():
            loi.append(f"{ma}: thiếu tóm tắt mục")
        for nhom in NHOM:
            loi += _loi_o(ma, nhom, m.get(nhom), tieu_chi, doc_nguon)
    kad = {nhom: {str(m.get("ma")) for m in muc if isinstance(m, Mapping)
                  and isinstance(m.get(nhom), Mapping) and m[nhom].get("trang_thai") == KHONG_AP_DUNG}
           for nhom in NHOM}
    if kad["quan_sat"] != set(KHONG_AP_DUNG_QUAN_SAT):
        loi.append("nhóm quan sát ghi KHONG_AP_DUNG khác đúng tập Hiemstra 2019 {10, 19a, 19b}: "
                   f"{sorted(kad['quan_sat'])}")
    if kad["rct"] != set(KHONG_AP_DUNG_RCT):
        loi.append(f"nhóm RCT chỉ được ghi KHONG_AP_DUNG cho mục nhiễu của Hiemstra: {sorted(kad['rct'])}")
    return loi


def tong_hop(ma_tran: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Đếm trạng thái theo nhóm; «dat» = số CO_CHOT, «ap_dung» = số mục không phải KHONG_AP_DUNG."""
    ket: dict[str, dict[str, Any]] = {}
    for nhom in NHOM:
        dem = {tt: 0 for tt in TRANG_THAI}
        khoang_trong: list[str] = []
        for m in ma_tran.get("muc") or []:
            o = m.get(nhom) or {}
            tt = o.get("trang_thai")
            if tt in dem:
                dem[tt] += 1
            if tt in (MOT_PHAN, CO_KHUON, CHUA_PHU):
                khoang_trong.append(str(m.get("ma")))
        ap_dung = sum(dem.values()) - dem[KHONG_AP_DUNG]
        ket[nhom] = {"dem": dem, "ap_dung": ap_dung, "dat": dem[CO_CHOT], "khoang_trong": khoang_trong}
    return ket


def do_sap_de_tai(ma_tran: Mapping[str, Any], nhom: str, sap_text: str) -> dict[str, list[str]]:
    """Với các mục khuôn có ô (CO_CHOT/MOT_PHAN/CO_KHUON) của nhóm: mục nào còn ÍT NHẤT một dấu khuôn trong SAP thật.
    Dấu dùng `moc_sap` nếu ô khai (nhãn SAP thật khác khuôn), không thì `moc`; chỉ cần MỘT dấu khớp. Chỉ đo sự CÓ MẶT
    của ô — không chấm nội dung (việc đó của g4_quality_gate)."""
    con, vang = [], []
    for m in ma_tran.get("muc") or []:
        o = m.get(nhom) or {}
        if o.get("trang_thai") not in (CO_CHOT, MOT_PHAN, CO_KHUON) or not o.get("moc"):
            continue
        mau = o.get("moc_sap") or o["moc"]  # SAP thật có thể ghi nhãn kèm ngoặc/lời khai khác khuôn
        (con if any(re.search(p, sap_text) for p in mau) else vang).append(str(m.get("ma")))
    return {"con": con, "vang": vang}


def _sap_va_thiet_ke(study: str, repo_root: Path) -> tuple[str, str]:
    thu_muc = repo_root / "exports" / study
    try:
        ck = json.loads((thu_muc / "G4_checkpoint.json").read_text(encoding="utf-8"))
        sap = (thu_muc / f"G4_A5_SAP_FINAL_{study}.md").read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as loi:
        raise ValueError(f"không đọc được SAP/checkpoint G4 của {study}: {loi}") from loi
    return str(ck.get("design_code") or ""), sap


def _in_bao_cao(ma_tran: Mapping[str, Any], loi: Sequence[str], th: Mapping[str, Any],
                do: Optional[Mapping[str, Any]]) -> None:
    print("ĐỐI CHIẾU KHUÔN SAP + BỘ CHẤM G4 VỚI GAMBLE 2017 (55 mục) + HIEMSTRA 2019 (mục nhiễu)")
    if loi:
        print(f"❌ MA TRẬN SAI — {len(loi)} lỗi (tuyên bố không khớp mã sống):")
        for dong in loi:
            print(f"  - {dong}")
    else:
        print("✅ ma trận trung thực: mọi tiêu chí viện dẫn có thật, mọi mốc khuôn có thật, «không áp dụng» đúng nguồn")
    for nhom in NHOM:
        t = th[nhom]
        dem = t["dem"]
        print(f"\n[{nhom}] ĐẠT (có chốt) {t['dat']}/{t['ap_dung']} mục áp dụng · 🟡 một phần {dem[MOT_PHAN]} · "
              f"🟡 có khuôn chưa chốt {dem[CO_KHUON]} · ⚪ chưa phủ {dem[CHUA_PHU]} · "
              f"không áp dụng {dem[KHONG_AP_DUNG]}")
        for m in ma_tran.get("muc") or []:
            o = m.get(nhom) or {}
            if o.get("trang_thai") in (MOT_PHAN, CO_KHUON, CHUA_PHU):
                print(f"  {BIEU_TUONG[o['trang_thai']]} {m['ma']:<7} {m.get('tom_tat', '')} — {o.get('ghi_chu', '')}")
    if do:
        print(f"\nĐề tài {do['study']} (thiết kế {do['design_code']} → nhóm {do['nhom'] or 'ngoài phạm vi'}):")
        if do.get("nhom"):
            print(f"  dấu khuôn còn trong SAP: {len(do['con'])}/{len(do['con']) + len(do['vang'])} mục có ô"
                  + (f"; vắng: {', '.join(do['vang'])}" if do["vang"] else ""))
    print("\nChỉ CO_CHOT tính là đạt; 🟡/⚪ là việc hệ phải xây tiếp. Cần bác sĩ kiểm chứng.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    _dam_bao_utf8()
    ap = argparse.ArgumentParser(
        description="Đối chiếu khuôn SAP + bộ chấm G4 với 55 mục Gamble 2017 (+ Hiemstra 2019)")
    ap.add_argument("--ma-tran", type=Path, default=MA_TRAN_MAC_DINH, help="đường dẫn ma trận JSON")
    ap.add_argument("--study", help="mã đề tài — thêm phép đo dấu khuôn trong SAP thật")
    ap.add_argument("--json", action="store_true", help="in kết quả máy đọc")
    args = ap.parse_args(argv)
    try:
        ma_tran = doc_ma_tran(args.ma_tran)
        do = None
        if args.study:
            design_code, sap = _sap_va_thiet_ke(args.study, REPO)
            nhom = nhom_cua_thiet_ke(design_code)
            do = {"study": args.study, "design_code": design_code, "nhom": nhom,
                  **(do_sap_de_tai(ma_tran, nhom, sap) if nhom else {"con": [], "vang": []})}
    except ValueError as loi:
        print(f"LỖI ĐẦU VÀO: {loi}", file=sys.stderr)
        return 2
    loi = kiem_ma_tran(ma_tran, REPO)
    th = tong_hop(ma_tran)
    if args.json:
        print(json.dumps({"trung_thuc": not loi, "loi": loi, "tong_hop": th, "de_tai": do},
                         ensure_ascii=False, indent=1))
    else:
        _in_bao_cao(ma_tran, loi, th, do)
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
