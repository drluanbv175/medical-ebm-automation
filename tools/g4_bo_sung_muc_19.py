#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""g4_bo_sung_muc_19.py — BỔ SUNG §19 (Gamble 2017/Hiemstra 2019) vào SAP G4 ĐÃ CÓ, không sinh lại SAP.

Vì sao có công cụ này (13/12/2026): §19 thành mục bắt buộc của SAP từ 08/12/2026 (`g4_khung_gamble.py`), nhưng SAP
sinh trước mốc đó không có §19 và cổng G4-AUTO-10 chỉ đường «sinh lại bằng run_g4_auto.py». Đo trên bản sao SAP thật
của C1a (bản 1.5, 66 KB, mười lần sửa đổi có quyết định bác sĩ): `run_g4_auto.py --regenerate-sap` trả về SAP 23 KB,
MẤT toàn bộ nội dung đã sửa đổi (gom cụm Rutterford 2015, Firth + bootstrap theo cụm, trung gian quasi-Bayes, trọng số
hậu phân tầng…). Sinh lại để thêm một mục là phá nội dung đã duyệt. Công cụ này chèn ĐÚNG khối §19 của bộ sinh
(`g4_khung_gamble.dong_muc_19` — một nguồn) vào cuối PHẦN 3, giữ nguyên từng byte phần còn lại, và thêm MỘT dòng lịch
sử phiên bản ở PHẦN 2.

Điền ô (`--dien <tệp JSON>`): {"<mã Gamble>": {"noi_dung": "…", "nguon": "…"}}. Mỗi ô điền PHẢI kèm nguồn (mục SAP,
mục đề cương, hồ sơ cổng) — in thành «… _(nguồn: …)_». Mã không thuộc nhóm thiết kế, ô thiếu nội dung/nguồn, chữ
xuống dòng ⇒ từ chối cả lượt. Ô không điền giữ nguyên chữ của bộ sinh: ô trống chung «[CẦN …]» vẫn là việc của agent
ở G4-AUTO-10; thẻ gửi đích danh («[CẦN THỐNG KÊ VIÊN …]», «[CẦN CHỦ NHIỆM …]» — `placeholder_contract`) là việc của
người có thẩm quyền.

Rào (fail-closed): cổng G4 đang KHOÁ trong sổ khoá ⇒ dừng (`so_khoa.dung_neu_cong_khoa`, P-13: cổng khoá chỉ thay bằng
phiên bản mới qua CAPA); SAP đã có §19 ⇒ dừng (sửa ô của §19 có sẵn là biên tập SAP thường, không phải bổ sung);
thiết kế ngoài phạm vi Gamble/Hiemstra ⇒ dừng; không tìm được PHẦN 2/PHẦN 3/PHẦN kế tiếp ⇒ dừng.

Mặc định CHẠY THỬ: in khối §19 sẽ chèn và kết quả kiểm ô trống của §19 (cùng hàm của chốt ký
`approve_gate._g4_sections_still_draft`). `--ap-dung` mới ghi, sao lưu `<SAP>.bak-YYYYMMDD-HHMMSS` trước. Sau khi ghi,
dựng lại Word của RIÊNG tệp này: `python3 tools/xuat_docx_chuan.py --file <SAP>.md` (không dùng `--study` — lệnh đó
dựng lại Word của mọi cổng, kể cả cổng đã khoá).

Cách dùng:
    python3 tools/g4_bo_sung_muc_19.py --study <mã> [--dien <tệp.json>] [--nguoi "<người/khâu>"] [--ap-dung]
                                       [--thu-muc-de-tai <exports/<mã>>]

Mã thoát: 0 chạy thử/ghi xong · 2 bị chặn (cổng khoá, đã có §19, thiết kế ngoài phạm vi, tệp điền sai, thiếu SAP).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

BASE = Path(__file__).resolve().parent.parent
TOOLS = BASE / "tools"
sys.path.insert(0, str(TOOLS))

import g4_khung_gamble as G19  # noqa: E402

MA_THOAT_CHAN = 2
_RE_PHAN = re.compile(r"^##\s+PHẦN\s*(\d+)\b")
_RE_MUC = re.compile(r"^#{2,3}\s+§\d")


class LoiBoSung(ValueError):
    """Đầu vào không cho phép bổ sung — thông điệp nói rõ vì sao và làm gì."""


def _tep_sap(out_dir: Path, study: str) -> Path:
    return Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md"


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def ma_thiet_ke(out_dir: Path) -> str:
    """Mã thiết kế: G4_checkpoint.design_code (cùng nguồn g4_quality_gate dùng); vắng ⇒ G1_checkpoint.design."""
    ma = str(_doc_json(Path(out_dir) / "G4_checkpoint.json").get("design_code") or "").strip()
    if ma:
        return ma
    g1 = _doc_json(Path(out_dir) / "G1_checkpoint.json").get("design")
    return str((g1 or {}).get("internal_code") or "").strip() if isinstance(g1, dict) else ""


def doc_tep_dien(p: Optional[Path], nhom: str) -> Dict[str, Tuple[str, str]]:
    """Đọc và kiểm tệp điền. Trả {mã Gamble: (nội dung, nguồn)}. Sai bất kỳ ô nào ⇒ LoiBoSung (cả lượt bị từ chối)."""
    if p is None:
        return {}
    try:
        tho = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LoiBoSung(f"tệp điền {p} không đọc được ({exc.__class__.__name__})") from exc
    if not isinstance(tho, dict):
        raise LoiBoSung("tệp điền phải là đối tượng JSON {\"<mã Gamble>\": {\"noi_dung\": …, \"nguon\": …}}")
    hop_le = {ma for ma, _ in G19.dong_cua_nhom(nhom)}
    ra: Dict[str, Tuple[str, str]] = {}
    for ma, o in tho.items():
        if ma not in hop_le:
            raise LoiBoSung(f"mã Gamble «{ma}» không thuộc §19 của nhóm thiết kế «{nhom}» (mã hợp lệ: "
                            f"{', '.join(sorted(hop_le))})")
        if not isinstance(o, dict):
            raise LoiBoSung(f"ô «{ma}»: phải là {{\"noi_dung\": …, \"nguon\": …}}")
        noi = str(o.get("noi_dung") or "").strip()
        nguon = str(o.get("nguon") or "").strip()
        if not noi:
            raise LoiBoSung(f"ô «{ma}»: thiếu «noi_dung»")
        if not nguon:
            raise LoiBoSung(f"ô «{ma}»: thiếu «nguon» — mỗi ô điền phải ghi nguồn (mục SAP/đề cương/hồ sơ cổng)")
        if any(c in noi + nguon for c in "\r\n"):
            raise LoiBoSung(f"ô «{ma}»: nội dung/nguồn phải nằm trên MỘT dòng (mỗi mục Gamble là một dòng của §19)")
        ra[ma] = (noi, nguon)
    return ra


def khoi_muc_19(design_code: str, study: str, meta: Optional[Mapping[str, Any]],
                dien: Mapping[str, Tuple[str, str]]) -> List[str]:
    """Khối §19 của bộ sinh, thay nội dung các ô được điền (giữ nguyên nhãn in đậm — khuôn mà chốt ký đọc)."""
    dong = G19.dong_muc_19(design_code, study, meta)
    nhom = G19.nhom_cua_thiet_ke(design_code)
    nhan = {ma: G19.nhan_day_du(ma, n) for ma, n in G19.dong_cua_nhom(nhom)}
    ra = []
    for d in dong:
        for ma, (noi, nguon) in dien.items():
            dau = f"- **{nhan[ma]}:** "
            if d.startswith(dau):
                d = f"{dau}{noi} _(nguồn: {nguon})_  "
                break
        ra.append(d)
    return ra


def _vi_tri_chen(dong: List[str]) -> int:
    """Chỉ số dòng để chèn §19: cuối PHẦN 3, trước khối «---» và dòng trống đứng ngay trước «## PHẦN» kế tiếp."""
    phan3 = next((i for i, d in enumerate(dong) if (m := _RE_PHAN.match(d)) and m.group(1) == "3"), None)
    if phan3 is None:
        raise LoiBoSung("không thấy «## PHẦN 3» trong SAP — không xác định được chỗ chèn §19")
    ke = next((j for j in range(phan3 + 1, len(dong)) if _RE_PHAN.match(dong[j])), None)
    if ke is None:
        raise LoiBoSung("không thấy «## PHẦN» nào sau PHẦN 3 — không xác định được ranh giới cuối PHẦN 3")
    k = ke
    while k - 1 > phan3 and dong[k - 1].strip() in ("", "---"):
        k -= 1
    return k


def _phien_ban(dong: List[str]) -> str:
    for d in dong:
        m = re.match(r"^\|\s*Phiên bản\s*\|\s*([^|]+)\|", d)
        if m:
            return m.group(1).strip().split()[0] if m.group(1).strip() else "—"
    return "—"


def _dong_lich_su(dong: List[str], hang: str) -> List[str]:
    """Chèn `hang` sau dòng bảng cuối cùng của PHẦN 2 (bảng lịch sử phiên bản)."""
    phan2 = next((i for i, d in enumerate(dong) if (m := _RE_PHAN.match(d)) and m.group(1) == "2"), None)
    if phan2 is None:
        raise LoiBoSung("không thấy «## PHẦN 2» (lịch sử phiên bản SAP) — không ghi được dòng lịch sử")
    ke = next((j for j in range(phan2 + 1, len(dong)) if _RE_PHAN.match(dong[j])), len(dong))
    cuoi = None
    for j in range(phan2 + 1, ke):
        if dong[j].startswith("|"):
            cuoi = j
    if cuoi is None:
        raise LoiBoSung("PHẦN 2 không có bảng lịch sử phiên bản — không ghi được dòng lịch sử")
    return dong[:cuoi + 1] + [hang] + dong[cuoi + 1:]


def bo_sung(van_ban: str, design_code: str, study: str, meta: Optional[Mapping[str, Any]],
            dien: Mapping[str, Tuple[str, str]], nguoi: str, ngay: str) -> str:
    """Văn bản SAP sau khi bổ sung §19 + một dòng lịch sử. Phần còn lại giữ nguyên từng dòng."""
    if G19.nhom_cua_thiet_ke(design_code) is None:
        raise LoiBoSung(f"thiết kế «{design_code or '?'}» ngoài phạm vi Gamble 2017/Hiemstra 2019 — §19 không áp dụng")
    if re.search(rf"^#{{2,3}}\s+{re.escape(G19.MUC_19)}\b", van_ban, re.MULTILINE):
        raise LoiBoSung("SAP đã có §19 — điền ô của §19 sẵn có là biên tập SAP thường, công cụ này chỉ BỔ SUNG mục "
                        "còn vắng")
    cuoi_dong = van_ban.endswith("\n")
    dong = van_ban.split("\n")
    if cuoi_dong:
        dong = dong[:-1]
    k = _vi_tri_chen(dong)
    khoi = khoi_muc_19(design_code, study, meta, dien)
    # Dòng trống bao quanh khối của bộ sinh: dòng trống sẵn có ngay sau chỗ chèn thay cho dòng trống cuối khối (không
    # nhân đôi khoảng trắng trước «---»).
    while khoi and khoi[-1] == "" and k < len(dong) and dong[k] == "":
        khoi = khoi[:-1]
    dong = dong[:k] + khoi + dong[k:]
    so_dong = len(G19.dong_cua_nhom(G19.nhom_cua_thiet_ke(design_code)))
    hang = (f"| {_phien_ban(dong)} (bổ sung §19 {ngay[8:10]}/{ngay[5:7]}) | {ngay} | {nguoi} | Bổ sung §19 "
            f"{G19.NHAN_MUC_19} (Gamble 2017, PMID 29260229; Hiemstra 2019, PMID 31818263): {so_dong} dòng, "
            f"{len(dien)} ô điền từ nguồn ghi kèm từng dòng; phần còn lại của SAP giữ nguyên |")
    dong = _dong_lich_su(dong, hang)
    return "\n".join(dong) + ("\n" if cuoi_dong else "")


def kiem_muc_19(van_ban: str, design_code: str) -> Tuple[List[str], List[str]]:
    """(mục §19 còn dở theo chốt ký, vai người khi mọi ô còn lại là thẻ đích danh) — cùng hàm của cổng G4."""
    import approve_gate as AG  # noqa: PLC0415 — import lười (nặng)
    import g4_quality_gate as G4Q  # noqa: PLC0415
    con = [m for m in AG._g4_sections_still_draft(van_ban, design_code) if m.split()[0] == G19.MUC_19]
    return con, (G4Q._vai_o_trong_cua_nguoi(van_ban, con) if con else [])


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bổ sung §19 Gamble/Hiemstra vào SAP G4 đã có (không sinh lại SAP)")
    ap.add_argument("--study", required=True)
    ap.add_argument("--dien", type=Path, help="tệp JSON điền ô: {\"<mã Gamble>\": {\"noi_dung\", \"nguon\"}}")
    ap.add_argument("--nguoi", default="Trợ lý tự động (khâu G4, g4_bo_sung_muc_19.py)",
                    help="người/khâu bổ sung — ghi vào dòng lịch sử phiên bản PHẦN 2")
    ap.add_argument("--ap-dung", action="store_true", help="ghi thật (mặc định chạy thử)")
    ap.add_argument("--thu-muc-de-tai", type=Path,
                    help="thư mục đề tài (mặc định exports/<mã> của repo chứa công cụ; chạy từ worktree "
                         "thì trỏ về cây chính)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    study = re.sub(r"[^\w\-]", "_", a.study.strip().replace(" ", "-"))
    out = a.thu_muc_de_tai or (BASE / "exports" / study)
    import so_khoa as SK  # noqa: PLC0415 — cổng G4 đang KHOÁ ⇒ dừng trước mọi bước ghi (P-13)
    SK.dung_neu_cong_khoa(out, "G4")
    sap = _tep_sap(out, study)
    if not sap.is_file():
        print(f"⛔ không có SAP {sap.name} — sinh SAP bằng run_g4_auto.py trước", file=sys.stderr)
        return MA_THOAT_CHAN
    design = ma_thiet_ke(out)
    meta = _doc_json(out / "study_meta.json") or None
    try:
        dien = doc_tep_dien(a.dien, G19.nhom_cua_thiet_ke(design) or "")
        cu = sap.read_text(encoding="utf-8")
        moi = bo_sung(cu, design, study, meta, dien, a.nguoi, datetime.now().strftime("%Y-%m-%d"))
    except LoiBoSung as exc:
        print(f"⛔ {exc}", file=sys.stderr)
        return MA_THOAT_CHAN
    con, vai = kiem_muc_19(moi, design)
    dong_cu = set(cu.split("\n"))
    them = [d for d in moi.split("\n") if d not in dong_cu]
    print(f"📋 Bổ sung §19 — {study} (thiết kế {design}; {len(dien)} ô điền)")
    for d in them:
        print(f"  + {d}")
    if not con:
        print("✅ §19: đủ từng dòng Gamble, không còn ô trống")
    elif vai:
        print(f"🟡 §19 còn ô gửi đích danh — CHỜ NGƯỜI ({'/'.join(vai)}): {'; '.join(con)}")
    else:
        print(f"🟠 §19 còn ô trống chung (việc của agent): {'; '.join(con)}")
    if not a.ap_dung:
        print("ℹ CHẠY THỬ — chưa ghi. Ghi thật: thêm --ap-dung")
        return 0
    bak = sap.with_name(f"{sap.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    bak.write_bytes(sap.read_bytes())
    with open(sap, "w", encoding="utf-8", newline="\n") as f:
        f.write(moi)
    print(f"💾 Đã ghi {sap.name} (sao lưu {bak.name})")
    print(f"   Word của riêng tệp này: python3 tools/xuat_docx_chuan.py --file {sap.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
