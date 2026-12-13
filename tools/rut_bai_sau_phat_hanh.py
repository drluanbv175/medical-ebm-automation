#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rut_bai_sau_phat_hanh.py — kiểm lại RÚT BÀI / bày tỏ quan ngại của mọi trích dẫn SAU khi G10 đã khoá (13/12/2026).

Vì sao có tệp này
-----------------
Hướng hoàn thiện G10 của khung cổng (config/nguyen_tac_cong.json::khung_cong.G10, bác sĩ duyệt 30/11/2026): «Đo lại
trạng thái rút bài/đính chính của mọi trích dẫn ngay trước phát hành và định kỳ sau phát hành.» Bản đo tự động
từng cổng ngày 13/12/2026 ghi G10 «kiểm thu hồi bài trước và sau phát hành» là lỗ hổng; bác sĩ: «Nếu cổng nào chưa
đạt 100% hãy hoàn thiện cho đạt 100% giúp tôi». Đo lại trên mã sống:
- TRƯỚC phát hành: đã có — G10-AUTO-05 đòi biên nhận A12 còn hạn `A12_RUT_BAI_HAN_NGAY` (30) ngày lúc PI ký
  (`run_g10_assemble.han_bien_nhan_rut_bai`).
- SAU phát hành: CHƯA có — gói đã khoá thì G10-AUTO-05 chỉ cảnh báo khi ai đó chạy lại bộ chấm; không lượt định kỳ nào
  nhìn vào. Một bài bị rút SAU khi phát hành nằm im mãi.

Tệp này là phép đo; nhịp ĐỊNH KỲ đến từ lượt Research Governor hằng tuần (`governor_nghien_cuu.py`, tác vụ lịch
«ebm-governor-nghien-cuu-tuan») — G10 đã khoá ⇒ Governor gọi tệp này:
- biên nhận quá hạn / không đọc được mốc ⇒ VIỆC HỆ (máy chạy lại `check_citation_retraction.py`, nguồn miễn phí);
- biên nhận có PMID bị rút hoặc bày tỏ quan ngại ⇒ VIỆC NGƯỜI (đính chính/thông báo sau phát hành là quyết định của
  PI, máy không tự sửa gói đã khoá);
- trạng thái khác «ok» (không biết, lỗi tra) ⇒ chưa kiểm được — tính như quá hạn (chạy lại), TUYỆT ĐỐI không coi
  là sạch.
Chạy lại kiểm rút bài không phá khoá G10: biên nhận `A12_RETRACTION_RECEIPT.json` không thuộc nội dung khoá (chỉ tệp
«G10_*» — `so_khoa.tep_noi_dung`).

Phạm vi: CHỈ ĐỌC. Không gọi mạng, không ghi biên nhận, không đổi gói đã khoá. Mã thoát: 0 còn hạn/không áp dụng ·
1 có việc (quá hạn hoặc có bài rút) · 2 không đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

GOC = Path(__file__).resolve().parents[1]
if str(GOC / "tools") not in sys.path:
    sys.path.insert(0, str(GOC / "tools"))

TEP_BIEN_NHAN = "A12_RETRACTION_RECEIPT.json"
DUONG_TINH = frozenset({"retracted", "expression_of_concern"})  # tín hiệu DƯƠNG — luôn nhận (gộp bất đối xứng)
CON_HAN, QUA_HAN, CO_BAI_RUT, KHONG_DO, KHONG_AP_DUNG = "CON_HAN", "QUA_HAN", "CO_BAI_RUT", "KHONG_DO", "KHONG_AP_DUNG"
MA_THOAT = {CON_HAN: 0, KHONG_AP_DUNG: 0, QUA_HAN: 1, CO_BAI_RUT: 1, KHONG_DO: 2}
CAN_KIEM = "Cần bác sĩ kiểm chứng."


def lenh_chay_lai(study: str, pmids: List[str]) -> str:
    """Lệnh máy chạy lại kiểm rút bài cho đúng danh sách PMID của biên nhận cũ."""
    ds = " ".join(pmids) if pmids else "<PMID…>"
    return f"python3 tools/check_citation_retraction.py --study {study} --pmids {ds}"


def kiem(study: str, out_dir: Path, *, g10_da_khoa: bool, bay_gio: Optional[datetime] = None) -> Dict[str, Any]:
    """Trạng thái rút bài sau phát hành của MỘT đề tài (chỉ đọc)."""
    kq: Dict[str, Any] = {"study": study, "g10_da_khoa": bool(g10_da_khoa), "disclaimer": CAN_KIEM}
    if not g10_da_khoa:
        return {**kq, "ket": KHONG_AP_DUNG, "ly_do": "G10 chưa khoá — kiểm trước phát hành do G10-AUTO-05 đảm nhiệm"}
    try:
        bn = json.loads((Path(out_dir) / TEP_BIEN_NHAN).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {**kq, "ket": KHONG_DO, "ly_do": f"G10 đã khoá nhưng không đọc được {TEP_BIEN_NHAN} "
                                                f"({type(exc).__name__}) — không đo được ≠ sạch",
                "lenh": lenh_chay_lai(study, [])}
    ket_qua = bn.get("results") if isinstance(bn, dict) else None
    pmids = [str(x) for x in (bn.get("pmids_checked") or [])] if isinstance(bn, dict) else []
    if not isinstance(ket_qua, dict) or not pmids:
        return {**kq, "ket": KHONG_DO, "ly_do": "biên nhận rút bài thiếu results/pmids_checked — không đo được ≠ sạch",
                "lenh": lenh_chay_lai(study, pmids)}
    duong = sorted(p for p, v in ket_qua.items() if isinstance(v, dict) and v.get("status") in DUONG_TINH)
    chua_kiem = sorted(p for p in pmids if p not in duong and not (isinstance(ket_qua.get(p), dict)
                                                                    and ket_qua[p].get("status") == "ok"))
    import run_g10_assemble as G10  # noqa: PLC0415

    het_han, tuoi = G10.han_bien_nhan_rut_bai(Path(out_dir), bay_gio=bay_gio)
    kq.update({"moc_kiem": bn.get("checked_at_utc"), "tuoi_ngay": None if tuoi is None else round(tuoi, 1),
               "han_ngay": G10.A12_RUT_BAI_HAN_NGAY, "so_pmid": len(pmids), "bai_rut": duong,
               "chua_kiem_duoc": chua_kiem, "lenh": lenh_chay_lai(study, pmids)})
    if duong:
        return {**kq, "ket": CO_BAI_RUT,
                "ly_do": f"{len(duong)} trích dẫn của gói ĐÃ PHÁT HÀNH bị rút/bày tỏ quan ngại ({', '.join(duong)}) — "
                         "PI quyết định đính chính/thông báo; máy không sửa gói đã khoá"}
    if het_han or chua_kiem:
        ly = [het_han] if het_han else []
        if chua_kiem:
            ly.append(f"{len(chua_kiem)} PMID chưa kiểm được (trạng thái khác «ok») — không coi là sạch")
        return {**kq, "ket": QUA_HAN, "ly_do": "; ".join(ly)}
    return {**kq, "ket": CON_HAN, "ly_do": f"biên nhận {tuoi:.0f}/{G10.A12_RUT_BAI_HAN_NGAY} ngày, mọi PMID «ok»"}


def g10_da_khoa_that(study: str, out_dir: Path) -> bool:
    """G10 đã khoá theo chấm sống của sổ khoá (dùng khi chạy độc lập, không có Governor truyền vào)."""
    import so_khoa as SK  # noqa: PLC0415

    return SK.trang_thai_khoa_that(study, out_dir).get("G10") is True


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm lại rút bài của mọi trích dẫn SAU khi G10 đã khoá (chỉ đọc).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--g10-da-khoa", action="store_true",
                    help="người gọi (Governor) đã đo G10 khoá — bỏ qua lượt chấm sống của sổ khoá")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    out_dir = GOC / "exports" / a.study
    if not out_dir.is_dir():
        print(f"không có thư mục đề tài exports/{a.study}", file=sys.stderr)
        return 3
    try:
        khoa = True if a.g10_da_khoa else g10_da_khoa_that(a.study, out_dir)
    except Exception as exc:  # noqa: BLE001 — chấm sống hỏng ⇒ không đo được, không bao giờ «không áp dụng»
        kq = {"study": a.study, "ket": KHONG_DO, "ly_do": f"không chấm được trạng thái khoá G10 ({type(exc).__name__})",
              "disclaimer": CAN_KIEM}
    else:
        kq = kiem(a.study, out_dir, g10_da_khoa=khoa)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False))
    else:
        print(f"[{kq['ket']}] {a.study}: {kq.get('ly_do', '')}")
        if kq.get("lenh") and kq["ket"] in (QUA_HAN, KHONG_DO):
            print(f"  → {kq['lenh']}")
        print(CAN_KIEM)
    return MA_THOAT[kq["ket"]]


if __name__ == "__main__":
    sys.exit(main())
