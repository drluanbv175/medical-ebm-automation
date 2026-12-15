#!/usr/bin/env python3
"""Đo PHẠM VI LOẠI NGHIÊN CỨU mà chuỗi cổng G0–G10 làm trọn vòng, và chuẩn vòng đời theo cổng (15/12/2026).

VÌ SAO CÓ
---------
Bác sĩ 15/12/2026: «Hãy đối chiếu lại tất cả cổng của hệ thống nghiên cứu và các hướng dẫn hoàn thiện một nghiên
cứu y khoa chuẩn quốc tế; Hãy hoàn chỉnh mọi vấn đề của mọi loại nghiên cứu y khoa.» Trước đó câu
«hệ phủ những loại nghiên cứu nào» chỉ trả lời được bằng cách đọc tay 17 biến thể và 46 kịch bản CI; loại nào
chưa có đường thì G1 chặn chung (G1-AUTO-02c) mà không có sổ nào nói rõ là CHƯA PHỦ. Công cụ này đo trên MÃ
SỐNG, không tin trạng thái tự khai.

ĐO GÌ
-----
1. Mỗi loại trong `config/pham_vi_loai_nghien_cuu.json → loai`:
   - ĐƯỜNG: `ma_chuoi` phải thuộc `skill_standards.MA_THIET_KE_CHUOI`; `bien_the` phải là khoá của
     `bien_the_thiet_ke.BIEN_THE` và khai mã chuỗi; `chua_co` ⇒ chưa có đường.
   - KỊCH BẢN: mỗi mã kịch bản phải có ở bảng chấm `kiem_gia_lap_16` (KICH_BAN hoặc CHAN_THUC) VÀ ở
     ma trận `.github/workflows/gia-lap-16.yml` (dòng `kb: <mã>`) — có một nơi mà thiếu nơi kia thì CI không
     chạy hoặc không chấm kịch bản đó.
   - CHUẨN: `chuan_so` phải có trong `config/lop_quy_chuan.json`; biến thể lấy chuẩn báo cáo từ chính `BIEN_THE`.
   Trạng thái: TRON_VONG (đường hợp lệ + ≥1 kịch bản ở cả hai nơi + chuẩn có trong sổ) · CHUA_PHU (mọi trường
   hợp còn lại, kèm lý do). Không có trạng thái tự khai nào được đọc.
2. Mỗi chuẩn vòng đời trong `chuan_vong_doi`: chuẩn có `ma_so` phải có trong sổ quy chuẩn và mọi cổng khai phải thuộc
   `ap_dung_cong` của nó ⇒ CO; chuẩn mới (chưa có `ma_so`) ⇒ CHUA_CO.

Ranh giới: CHỈ ĐỌC — không sửa sổ, không mở/chặn cổng, không gọi mạng. ⚪ (không đọc được một
nguồn đo) không bao giờ là đạt.

Dùng:
    python3 tools/pham_vi_nghien_cuu.py            # bảng đầy đủ
    python3 tools/pham_vi_nghien_cuu.py --json
Mã thoát: 0 mọi loại TRON_VONG và mọi chuẩn vòng đời CO · 1 còn CHUA_PHU/CHUA_CO · 2 có nguồn đo không đọc được
· 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

SO = BASE / "config" / "pham_vi_loai_nghien_cuu.json"
SO_QUY_CHUAN = BASE / "config" / "lop_quy_chuan.json"
WORKFLOW = BASE / ".github" / "workflows" / "gia-lap-16.yml"

TRON_VONG = "TRON_VONG"
CHUA_PHU = "CHUA_PHU"
CO = "CO"
CHUA_CO = "CHUA_CO"


def _doc_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def kich_ban_workflow(text: str) -> Set[str]:
    """Các mã kịch bản thật sự nằm trong ma trận CI — chỉ đọc dòng `- { kb: <mã>, … }`.

    `re.match` neo ở ĐẦU dòng (sau khi bỏ khoảng trắng) nên dòng chú thích `# - { kb: … }`
    không bao giờ khớp; đổi sang tìm giữa dòng là đếm cả kịch bản đã bị chú thích bỏ.
    """
    ra: Set[str] = set()
    for dong in text.splitlines():
        s = dong.strip()
        m = re.match(r"-\s*\{\s*kb:\s*([A-Za-z0-9_]+)\s*,", s)
        if m:
            ra.add(m.group(1))
    return ra


def nguon_do(goc: Path = BASE) -> Dict[str, Any]:
    """Gom các nguồn đo sống. Thiếu nguồn nào ⇒ ghi vào `loi_nguon` (⚪), không đoán."""
    loi: List[str] = []
    ma_chuoi: Set[str] = set()
    bien_the: Dict[str, Any] = {}
    kb_cong_cu: Set[str] = set()
    kb_ci: Set[str] = set()
    quy_chuan: Dict[str, Any] = {}
    try:
        import skill_standards as S
        ma_chuoi = set(S.MA_THIET_KE_CHUOI)
    except Exception as e:  # noqa: BLE001 — nguồn đo hỏng phải lộ ra, không nuốt
        loi.append(f"skill_standards.MA_THIET_KE_CHUOI: {e}")
    try:
        import bien_the_thiet_ke as BT
        bien_the = dict(BT.BIEN_THE)
    except Exception as e:  # noqa: BLE001
        loi.append(f"bien_the_thiet_ke.BIEN_THE: {e}")
    try:
        import kiem_gia_lap_16 as K
        # Bảng chấm của CI gồm cả kịch bản trọn vòng (KICH_BAN) lẫn kịch bản chân thực (CHAN_THUC) — đúng như
        # `kiem_gia_lap_16.main` gộp `{**KICH_BAN, **CHAN_THUC}` khi CI gọi `--kich-ban <mã>`.
        kb_cong_cu = set(K.KICH_BAN) | set(getattr(K, "CHAN_THUC", {}))
    except Exception as e:  # noqa: BLE001
        loi.append(f"kiem_gia_lap_16.KICH_BAN: {e}")
    wf = goc / ".github" / "workflows" / "gia-lap-16.yml"
    try:
        kb_ci = kich_ban_workflow(wf.read_text(encoding="utf-8"))
    except OSError as e:
        loi.append(f"{wf.relative_to(goc).as_posix()}: {e}")
    try:
        quy_chuan = {x["ma"]: x for x in _doc_json(goc / "config" / "lop_quy_chuan.json")["chuan"]}
    except (OSError, ValueError, KeyError) as e:
        loi.append(f"config/lop_quy_chuan.json: {e}")
    return {"ma_chuoi": ma_chuoi, "bien_the": bien_the, "kb_cong_cu": kb_cong_cu, "kb_ci": kb_ci,
            "quy_chuan": quy_chuan, "loi_nguon": loi}


def do_loai(muc: Mapping[str, Any], n: Mapping[str, Any]) -> Dict[str, Any]:
    """Đo MỘT loại nghiên cứu trên mã sống. Trả {ma, ten, trang_thai, ly_do[], chuan[], kich_ban_dat[]}."""
    ly_do: List[str] = []
    duong = muc.get("duong") or {}
    loai = duong.get("loai")
    ma = duong.get("ma")
    chuan: List[str] = list(muc.get("chuan_so") or [])
    if loai == "ma_chuoi":
        if ma not in n["ma_chuoi"]:
            ly_do.append(f"mã chuỗi «{ma}» không thuộc MA_THIET_KE_CHUOI")
    elif loai == "bien_the":
        bt = n["bien_the"].get(ma)
        if not bt:
            ly_do.append(f"biến thể «{ma}» không có trong BIEN_THE")
        else:
            if not bt.get("ma_chuoi"):
                ly_do.append(f"biến thể «{ma}» không khai mã chuỗi")
            chuan += [c[0] for c in (bt.get("chuan_bao_cao") or ())]
            if not bt.get("chuan_bao_cao") and not bt.get("ghi_chu_chuan"):
                ly_do.append(f"biến thể «{ma}» không khai chuẩn báo cáo")
    else:
        du_kien = duong.get("ma_chuoi_du_kien")
        ly_do.append("chưa có đường trong chuỗi G0–G10 (G1-AUTO-02c chặn)"
                     + (f"; mã chuỗi dự kiến «{du_kien}»" if du_kien else ""))
    kb_dat = [k for k in (muc.get("kich_ban") or []) if k in n["kb_cong_cu"] and k in n["kb_ci"]]
    for k in muc.get("kich_ban") or []:
        if k not in n["kb_cong_cu"]:
            ly_do.append(f"kịch bản «{k}» không có trong bảng chấm kiem_gia_lap_16 (KICH_BAN/CHAN_THUC)")
        if k not in n["kb_ci"]:
            ly_do.append(f"kịch bản «{k}» không có trong ma trận CI gia-lap-16.yml")
    if not kb_dat:
        ly_do.append("không có kịch bản giả lập trọn vòng nào chạy trong CI")
    for c in muc.get("chuan_so") or []:
        if c not in n["quy_chuan"]:
            ly_do.append(f"chuẩn «{c}» không có trong sổ quy chuẩn")
    for c in muc.get("chuan_moi") or []:
        chuan.append(c.get("ten", "?"))
        ly_do.append(f"chuẩn «{c.get('ten')}» (PMID {c.get('pmid')}) chưa vào sổ quy chuẩn và chưa nối vào cổng")
    tt = TRON_VONG if not ly_do else CHUA_PHU
    return {"ma": muc.get("ma"), "ten": muc.get("ten"), "nhom": muc.get("nhom"), "trang_thai": tt,
            "ly_do": ly_do, "chuan": chuan, "kich_ban_dat": kb_dat}


def do_chuan_vong_doi(muc: Mapping[str, Any], n: Mapping[str, Any]) -> Dict[str, Any]:
    """Đo MỘT chuẩn vòng đời: có trong sổ quy chuẩn và áp đúng cổng khai ⇒ CO."""
    ma = muc.get("ma_so")
    cong = list(muc.get("cong") or [])
    if not ma:
        return {"ma": muc.get("ma"), "ten": muc.get("ten"), "cong": cong, "trang_thai": CHUA_CO,
                "ly_do": [f"chưa có trong sổ quy chuẩn (PMID {muc.get('pmid')}) và chưa nối vào {', '.join(cong)}"]}
    x = n["quy_chuan"].get(ma)
    if not x:
        return {"ma": ma, "ten": ma, "cong": cong, "trang_thai": CHUA_CO, "ly_do": ["mã không có trong sổ quy chuẩn"]}
    thieu = [g for g in cong if g not in (x.get("ap_dung_cong") or [])]
    return {"ma": ma, "ten": x.get("ten", ma), "cong": cong, "trang_thai": CHUA_CO if thieu else CO,
            "ly_do": [f"sổ quy chuẩn không áp {', '.join(thieu)}"] if thieu else []}


def kiem_so(so: Mapping[str, Any]) -> List[str]:
    """Lỗi cấu trúc của sổ phạm vi: mã trùng, đường sai kiểu, chuẩn mới thiếu PMID."""
    loi: List[str] = []
    thay: Set[str] = set()
    for m in so.get("loai") or []:
        ma = m.get("ma")
        if not ma:
            loi.append("có loại thiếu «ma»")
            continue
        if ma in thay:
            loi.append(f"mã loại trùng «{ma}»")
        thay.add(ma)
        if (m.get("duong") or {}).get("loai") not in ("ma_chuoi", "bien_the", "chua_co"):
            loi.append(f"«{ma}»: duong.loai phải là ma_chuoi/bien_the/chua_co")
        for c in m.get("chuan_moi") or []:
            if not re.fullmatch(r"\d{6,9}", str(c.get("pmid") or "")):
                loi.append(f"«{ma}»: chuẩn mới «{c.get('ten')}» thiếu PMID hợp lệ")
        if "trang_thai" in m:
            loi.append(f"«{ma}»: sổ không được tự khai trạng thái — trạng thái chỉ do phép đo")
    return loi


def do(goc: Path = BASE) -> Dict[str, Any]:
    so = _doc_json(goc / "config" / "pham_vi_loai_nghien_cuu.json")
    n = nguon_do(goc)
    loai = [do_loai(m, n) for m in so.get("loai") or []]
    vd = [do_chuan_vong_doi(m, n) for m in so.get("chuan_vong_doi") or []]
    loi_so = kiem_so(so)
    so_tron = sum(1 for x in loai if x["trang_thai"] == TRON_VONG)
    so_co = sum(1 for x in vd if x["trang_thai"] == CO)
    if n["loi_nguon"]:
        ma_thoat = 2
    elif loi_so or so_tron < len(loai) or so_co < len(vd):
        ma_thoat = 1
    else:
        ma_thoat = 0
    return {"loai": loai, "chuan_vong_doi": vd, "loi_so": loi_so, "loi_nguon": n["loi_nguon"],
            "tong": {"loai": len(loai), "tron_vong": so_tron, "chuan_vong_doi": len(vd), "co": so_co},
            "ma_thoat": ma_thoat}


def in_bang(kq: Mapping[str, Any]) -> str:
    t = kq["tong"]
    dong = ["# Phạm vi loại nghiên cứu × chuỗi G0–G10 (đo sống)", "",
            f"- Loại nghiên cứu chạy trọn vòng: **{t['tron_vong']}/{t['loai']}**",
            f"- Chuẩn vòng đời đã nối đúng cổng: **{t['co']}/{t['chuan_vong_doi']}**", ""]
    for dl in kq["loi_nguon"]:
        dong.append(f"⚪ không đọc được nguồn đo: {dl}")
    for dl in kq["loi_so"]:
        dong.append(f"🔴 lỗi sổ: {dl}")
    dong += ["", "| Loại | Trạng thái | Chuẩn | Kịch bản CI | Còn thiếu |", "|---|---|---|---|---|"]
    for x in kq["loai"]:
        ky = "🟢" if x["trang_thai"] == TRON_VONG else "🔴"
        dong.append(f"| {x['ten']} (`{x['ma']}`) | {ky} {x['trang_thai']} | {', '.join(x['chuan']) or '—'} | "
                    f"{', '.join(x['kich_ban_dat']) or '—'} | {'; '.join(x['ly_do']) or '—'} |")
    dong += ["", "| Chuẩn vòng đời | Cổng | Trạng thái | Còn thiếu |", "|---|---|---|---|"]
    for x in kq["chuan_vong_doi"]:
        ky = "🟢" if x["trang_thai"] == CO else "🔴"
        dong.append(f"| {x['ten']} (`{x['ma']}`) | {', '.join(x['cong'])} | {ky} {x['trang_thai']} | "
                    f"{'; '.join(x['ly_do']) or '—'} |")
    dong += ["", f"Mã thoát {kq['ma_thoat']}. ⚪ không bao giờ là đạt. Cần bác sĩ kiểm chứng."]
    return "\n".join(dong)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đo phạm vi loại nghiên cứu × chuỗi G0–G10 trên mã sống (chỉ đọc).")
    ap.add_argument("--json", action="store_true", help="in kết quả dạng JSON")
    ap.add_argument("--goc", type=Path, default=BASE, help="gốc repo (mặc định: repo chứa công cụ)")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    kq = do(a.goc)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2))
    else:
        print(in_bang(kq))
    return kq["ma_thoat"]


if __name__ == "__main__":
    raise SystemExit(main())
