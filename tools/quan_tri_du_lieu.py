#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QUẢN TRỊ DỮ LIỆU NGHIÊN CỨU (Data Governance) — một bảng kiểm xuyên vòng đời dữ liệu của đề tài (01/12/2026).

VÌ SAO CÓ. Bác sĩ 01/12/2026 yêu cầu hoàn thiện «Data Governance» để hệ thành Research Operating System. Đo sống trước
khi xây: các mảnh đã có nhưng rời — khai báo bảo vệ dữ liệu (`study_meta.data_governance`, phép đo TN-TON-03 của ma
trận 8 nguyên tắc), bảng quy trình thu thập→lưu trữ→huỷ (`quy_trinh_du_lieu.kiem`), tiêu chí cổng G5 (DMP, truy cập,
sao lưu, checksum bản thô, nhật ký truy vấn, tệp kê khoá), tệp kê khoá dữ liệu `DATA_LOCK_manifest.json` và bản tóm tắt
G6 (`data_lock.sha256` CHÉP từ tệp kê, không băm lại). Chưa nơi nào: (a) BĂM LẠI bộ dữ liệu đã khoá để biết nó có bị
sửa sau khoá; (b) đối chiếu phả hệ G6 ↔ bản khoá; (c) sàng PII trên toàn bộ hồ sơ văn bản của đề tài. Công cụ này gộp
các mảnh cũ (gọi hàm, không viết lại) và thêm ba phép đo còn thiếu. CHỈ ĐỌC — không sửa dữ liệu, không khoá, không ký.

SÁU PHÉP KIỂM (mỗi phép một trạng thái DAT · CAN_XEM · CHUA_DAT · CHUA_DO (⚪) · CHUA_TOI (khâu chưa tới)):
  D1 khai báo bảo vệ dữ liệu đủ 4 lớp (khử định danh · truy cập · lưu trữ/sao lưu · sự cố) — TN-TON-03;
  D2 quy trình thu thập → ẩn danh → nhập liệu → lưu trữ → huỷ đã chốt, không mâu thuẫn — quy_trinh_du_lieu.kiem;
  D3 tiêu chí cổng G5 (bộ chấm sống, không ghi) — chưa có tài liệu G5 ⇒ CHUA_TOI;
  D4 toàn vẹn SAU KHOÁ: băm lại tệp dữ liệu đã khoá, so `sha256` của tệp kê và bản chép trong study_meta;
  D5 phả hệ: `G6_analysis_summary.json → data_lock.sha256` phải đúng bản đã khoá (chưa có G6 ⇒ CHUA_TOI);
  D6 sàng PII trên hồ sơ văn bản (.md/.txt/.json/.csv… ≤ 5 MB) bằng `pii_van_ban` chế độ hồ sơ — chỉ in mẫu ĐÃ CHE;
     có phát hiện ⇒ CAN_XEM (sàng bằng mẫu, người đọc lại quyết), không phát hiện ⇒ DAT kèm lưu ý «không phải bằng
     chứng sạch tuyệt đối»; còn tệp chưa quét (quá 5 MB/vượt trần/không đọc được) ⇒ CHUA_DO. Giới hạn số tệp/kích
     thước và thư mục bỏ qua được BÁO RÕ (không cắt im lặng).
Tổng: CHUA_DAT > CHUA_DO_DU > CAN_XEM > DAT (CHUA_TOI không tính).

Lệnh:  python3 tools/quan_tri_du_lieu.py --study <mã> [--json]
Mã thoát: 0 DAT/CAN_XEM · 1 CHUA_DAT · 2 CHUA_DO_DU · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qms_chung as Q  # noqa: E402

DAT, CAN_XEM, CHUA_DAT, CHUA_DO, CHUA_TOI = "DAT", "CAN_XEM", "CHUA_DAT", "CHUA_DO", "CHUA_TOI"
TEP_KE_KHOA = "DATA_LOCK_manifest.json"
TEP_G6 = "G6_analysis_summary.json"
DUOI_VAN_BAN = (".md", ".txt", ".json", ".csv", ".jsonl", ".tsv")
TOI_DA_BYTE = 5_000_000
TOI_DA_TEP = 3000
# Thư mục KHÔNG quét PII, lý do in ở báo cáo: dữ liệu bản thô/sạch/đã khoá (khử định danh kiểm ở G5 bằng bộ khử định
# danh, không bằng mẫu văn bản); `.rag` = chỉ mục cắt khúc toàn văn BÀI BÁO đã công bố (không phải dữ liệu người tham
# gia — đo 01/12: `toan_van_oa/.rag/chunks.jsonl` của C1a); bản lưu tạm của công cụ.
# 13/12/2026: `toan_van_tltk/` và `toan_van_trong_nuoc/` = bản sao TÀI LIỆU THAM KHẢO đã công bố (chép từ EndNote bằng
# `chep_toan_van_tltk.py`, kèm lớp chữ OCR `*.pdf.ocr.json` và biên nhận chép) — không phải hồ sơ hay dữ liệu người tham
# gia, cùng lý do đã bỏ `.rag`. Đo 13/12 (Research Governor, C1a): D6 báo 7 «số căn cước» trong
# `toan_van_tltk/TLTK-34.pdf.ocr.json` = dãy chữ số của các BẢNG CỠ MẪU trong một sách WHO về cỡ mẫu do OCR đọc liền
# nhau — báo động giả, đẩy D6 về CAN_XEM và thành việc 🤖 treo trên hòm việc.
BO_QUA_THU_MUC = ("05_clean_locked", "04_clean", "03_raw", ".rag", "__pycache__", ".git", "_reskin_backup",
                  "toan_van_tltk",
                  "toan_van_trong_nuoc")


def _muc(ma: str, ten: str, tt: str, chi_tiet: List[str]) -> Dict[str, Any]:
    return {"ma": ma, "ten": ten, "trang_thai": tt, "chi_tiet": chi_tiet}


def _bam_tep(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for khoi in iter(lambda: f.read(1024 * 1024), b""):
            h.update(khoi)
    return h.hexdigest()


def _doc_json(p: Path) -> Optional[Dict[str, Any]]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return v if isinstance(v, dict) else None


# ── D1 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def d1_khai_bao(out_dir: Path, study: str) -> Dict[str, Any]:
    import tam_nguyen_tac_de_cuong as TN  # noqa: PLC0415

    ten = "Khai báo bảo vệ dữ liệu đủ 4 lớp (TN-TON-03)"
    try:
        kq = TN.tn_ton_03(TN.NguCanh(out_dir, study))
    except Exception as exc:  # noqa: BLE001
        return _muc("D1", ten, CHUA_DO, [f"không đo được: {type(exc).__name__}: {str(exc)[:120]}"])
    tt = {TN.XANH: DAT, TN.DO: CHUA_DAT, TN.CHUA_DO: CHUA_DO, TN.KAD: CHUA_TOI}.get(kq.trang_thai, CHUA_DO)
    return _muc("D1", ten, tt, [str(x) for x in kq.chi_tiet or []] or [kq.ly_do_anh_xa])


# ── D2 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def d2_quy_trinh(out_dir: Path, study: str) -> Dict[str, Any]:
    import quy_trinh_du_lieu as QT  # noqa: PLC0415

    ten = "Quy trình thu thập → ẩn danh → nhập liệu → lưu trữ → huỷ (_quy-trinh-du-lieu.csv)"
    try:
        kq = QT.kiem(out_dir, study)
    except Exception as exc:  # noqa: BLE001
        return _muc("D2", ten, CHUA_DO, [f"không đo được: {type(exc).__name__}: {str(exc)[:120]}"])
    loi = [f"{x.get('ma')}: {x.get('noi_dung')}" for x in kq.get("loi") or []]
    mt = [f"{x.get('ma')}: {x.get('noi_dung')}" for x in kq.get("mau_thuan") or []]
    cb = [f"{x.get('ma')}: {x.get('noi_dung')}" for x in kq.get("canh_bao") or []]
    if kq.get("trang_thai") == QT.TRANG_THAI_KHONG_CO and not loi:
        return _muc("D2", ten, CHUA_DO, [str(kq.get("tom_tat") or "chưa có bảng quy trình — hệ sinh ở G1")])
    if loi or mt:
        return _muc("D2", ten, CHUA_DAT, loi + mt + cb)
    if cb:
        return _muc("D2", ten, CAN_XEM, cb)
    return _muc("D2", ten, DAT, [str(kq.get("tom_tat") or f"{kq.get('so_dong')} dòng, không lỗi")])


# ── D3 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def d3_cong_g5(out_dir: Path, study: str) -> Dict[str, Any]:
    import buoc_dang_mo as BDM  # noqa: PLC0415
    import hoi_dong_cong as HD  # noqa: PLC0415

    ten = "Tiêu chí cổng G5 (DMP · truy cập · sao lưu · checksum bản thô · nhật ký truy vấn · tệp kê khoá)"
    if not BDM.co_tai_lieu(out_dir, "G5"):
        return _muc("D3", ten, CHUA_TOI, ["chưa có tài liệu G5 — chưa tới khâu thu thập/khoá dữ liệu"])
    try:
        song = HD.cham_song(study, "G5", out_dir)
        hang = HD.hang_tieu_chi(song.get("_bao_cao"))
    except Exception as exc:  # noqa: BLE001
        return _muc("D3", ten, CHUA_DO, [f"không đo được: {type(exc).__name__}: {str(exc)[:120]}"])
    if not hang:
        return _muc("D3", ten, CHUA_DO, [f"bộ chấm G5 không phát tiêu chí ({song.get('status')})"])
    chan = [f"{r['id']} BLOCK" for r in hang if r["status"] == "BLOCK"]
    xem = [f"{r['id']} REVIEW" for r in hang if r["status"] == "REVIEW"]
    dat = sum(1 for r in hang if r["status"] == "PASS")
    tt = CHUA_DAT if chan else (CAN_XEM if xem else DAT)
    return _muc("D3", ten, tt, [f"{dat}/{len(hang)} tiêu chí PASS"] + chan + xem)


# ── D4 + D5 ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def _duong_ke_khoa(out_dir: Path, meta: Dict[str, Any]) -> Path:
    rel = (meta.get("real_data_lock") or {}).get("manifest") if isinstance(meta.get("real_data_lock"), dict) else None
    return out_dir / rel if rel else out_dir / TEP_KE_KHOA


def d4_toan_ven_sau_khoa(out_dir: Path, meta: Dict[str, Any],
                         bam: Callable[[Path], str] = _bam_tep) -> Dict[str, Any]:
    ten = "Toàn vẹn SAU KHOÁ: băm lại bộ dữ liệu đã khoá so với tệp kê"
    pk = _duong_ke_khoa(out_dir, meta)
    if not pk.is_file():
        return _muc("D4", ten, CHUA_TOI, [f"chưa có {pk.name} — chưa khoá dữ liệu (G5)"])
    ke = _doc_json(pk)
    if ke is None:
        return _muc("D4", ten, CHUA_DAT, [f"{pk.name} hỏng/không đọc được"])
    rel, sha = ke.get("locked_dataset_path"), str(ke.get("sha256") or "")
    if not rel or not sha:
        return _muc("D4", ten, CHUA_DAT,
                    [f"{pk.name} thiếu locked_dataset_path hoặc sha256 (status {ke.get('status')})"])
    p = out_dir / rel
    if not p.is_file():
        return _muc("D4", ten, CHUA_DAT, [f"tệp đã khoá không còn ở {rel}"])
    try:
        that = bam(p)
    except OSError as exc:
        return _muc("D4", ten, CHUA_DO, [f"không đọc được tệp đã khoá: {exc}"])
    ct = []
    if that != sha:
        ct.append(f"BĂM LỆCH: tệp kê {sha[:12]} ≠ hiện tại {that[:12]} — dữ liệu đã khoá bị SỬA sau khoá")
    rdl = meta.get("real_data_lock") if isinstance(meta.get("real_data_lock"), dict) else {}
    sha_meta = rdl.get("sha256")
    if sha_meta and sha_meta != sha:
        ct.append(f"study_meta.real_data_lock.sha256 {str(sha_meta)[:12]} ≠ tệp kê {sha[:12]}")
    if ct:
        return _muc("D4", ten, CHUA_DAT, ct)
    return _muc("D4", ten, DAT, [f"khớp băm {sha[:12]} ({rel})"])


def d5_pha_he(out_dir: Path, meta: Dict[str, Any]) -> Dict[str, Any]:
    ten = "Phả hệ: phân tích G6 dùng đúng bộ dữ liệu đã khoá"
    pg = out_dir / TEP_G6
    if not pg.is_file():
        return _muc("D5", ten, CHUA_TOI, [f"chưa có {TEP_G6} — chưa tới phân tích G6"])
    g6 = _doc_json(pg)
    if g6 is None:
        return _muc("D5", ten, CHUA_DAT, [f"{TEP_G6} hỏng/không đọc được"])
    ke = _doc_json(_duong_ke_khoa(out_dir, meta))
    sha_g6 = str((g6.get("data_lock") or {}).get("sha256") or "") if isinstance(g6.get("data_lock"), dict) else ""
    if ke is None:
        return _muc("D5", ten, CHUA_DAT,
                    ["G6 đã chạy nhưng không có tệp kê khoá dữ liệu — phân tích trên dữ liệu chưa khoá"])
    if not sha_g6:
        return _muc("D5", ten, CHUA_DAT, [f"{TEP_G6} không ghi data_lock.sha256 — không truy được bộ dữ liệu đã dùng"])
    if sha_g6 != str(ke.get("sha256") or ""):
        return _muc("D5", ten, CHUA_DAT, [f"G6 dùng {sha_g6[:12]} ≠ bản khoá {str(ke.get('sha256'))[:12]}"])
    return _muc("D5", ten, DAT, [f"G6 ↔ bản khoá khớp {sha_g6[:12]}"])


# ── D6 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def d6_sang_pii(out_dir: Path, quet: Optional[Callable[[str], List[str]]] = None) -> Dict[str, Any]:
    ten = "Sàng PII trên hồ sơ văn bản của đề tài (mẫu đã che)"
    quet = quet or Q.quet_pii
    tep: List[Path] = []
    bo_lon, vuot = 0, 0
    for p in sorted(out_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in DUOI_VAN_BAN:
            continue
        if any(x in BO_QUA_THU_MUC for x in p.relative_to(out_dir).parts[:-1]):
            continue
        if p.stat().st_size > TOI_DA_BYTE:
            bo_lon += 1
            continue
        if len(tep) >= TOI_DA_TEP:
            vuot += 1
            continue
        tep.append(p)
    phat: List[str] = []
    loi_doc = 0
    for p in tep:
        try:
            van = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            loi_doc += 1
            continue
        ph = quet(van)
        if ph:
            phat.append(f"{p.relative_to(out_dir)}: {len(ph)} chỗ — " + "; ".join(ph[:3]))
    gioi_han = [f"đã quét {len(tep)} tệp; bỏ {bo_lon} tệp > {TOI_DA_BYTE // 1000} KB; bỏ {vuot} tệp vượt trần "
                f"{TOI_DA_TEP}; {loi_doc} tệp không đọc được; không quét: {', '.join(BO_QUA_THU_MUC)}"]
    if phat:
        return _muc("D6", ten, CAN_XEM, phat[:30] + ([f"… và {len(phat) - 30} tệp nữa"] if len(phat) > 30 else [])
                    + gioi_han + ["sàng bằng mẫu — người đọc lại từng chỗ để quyết (không tự sửa)"])
    if not tep:
        return _muc("D6", ten, CHUA_DO, ["không có tệp văn bản nào để quét"] + gioi_han)
    if vuot or loi_doc or bo_lon:
        return _muc("D6", ten, CHUA_DO, ["còn tệp chưa quét được (quá lớn/vượt trần/không đọc được)"] + gioi_han)
    return _muc("D6", ten, DAT, ["không thấy mẫu PII — sàng bằng mẫu, KHÔNG phải bằng chứng sạch tuyệt đối"]
                + gioi_han)


# ── tổng hợp ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def tong_hop(muc: List[Dict[str, Any]]) -> str:
    tt = [m["trang_thai"] for m in muc]
    if CHUA_DAT in tt:
        return "CHUA_DAT"
    if CHUA_DO in tt:
        return "CHUA_DO_DU"
    if CAN_XEM in tt:
        return "CAN_XEM"
    return "DAT"


def kiem(study: str, out_dir: Path) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    meta = _doc_json(out_dir / "study_meta.json") or {}
    muc = [d1_khai_bao(out_dir, study), d2_quy_trinh(out_dir, study), d3_cong_g5(out_dir, study),
           d4_toan_ven_sau_khoa(out_dir, meta), d5_pha_he(out_dir, meta), d6_sang_pii(out_dir)]
    return {"study": study, "ket_luan": tong_hop(muc), "muc": muc,
            "luu_y": "Chỉ đọc — không sửa dữ liệu, không khoá, không ký. Cần bác sĩ kiểm chứng."}


_BIEU = {DAT: "🟢", CAN_XEM: "🟡", CHUA_DAT: "🔴", CHUA_DO: "⚪", CHUA_TOI: "·"}


def in_bao_cao(kq: Dict[str, Any]) -> str:
    dong = [f"QUẢN TRỊ DỮ LIỆU — {kq['study']} · kết luận: {kq['ket_luan']}"]
    for m in kq["muc"]:
        dong.append(f"  {_BIEU[m['trang_thai']]} {m['ma']} {m['trang_thai']:<8} {m['ten']}")
        dong += [f"       {x[:170]}" for x in m["chi_tiet"][:8]]
    dong.append(kq["luu_y"])
    return "\n".join(dong)


def ma_thoat(kq: Dict[str, Any]) -> int:
    return {"CHUA_DAT": 1, "CHUA_DO_DU": 2}.get(kq["ket_luan"], 0)


def main(argv: Optional[List[str]] = None) -> int:
    Q.ep_utf8()
    ap = argparse.ArgumentParser(description="Quản trị dữ liệu nghiên cứu — chỉ đọc.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if not Q.ma_de_tai_hop_le(a.study) or not Q.thu_muc_de_tai(a.study).is_dir():
        print(f"❌ không có exports/{a.study}", file=sys.stderr)
        return 3
    kq = kiem(a.study, Q.thu_muc_de_tai(a.study))
    print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_bao_cao(kq))
    return ma_thoat(kq)


if __name__ == "__main__":
    raise SystemExit(main())
