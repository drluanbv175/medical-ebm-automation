#!/usr/bin/env python3
"""Duyệt và đo độ đúng của kiểm máy bằng Claude API (A12 nội dung trích dẫn · phản biện máy đề cương).

VÌ SAO (18/11/2026, bác sĩ chọn «báo cáo cũ + đo độ đúng» khi hoàn thiện kết nối Claude API). Đo trên BTM:
- Lượt kiểm chạy 17/11 lúc 17:59, đề cương sinh lại lúc 20:14 ⇒ cả hai báo cáo đã CŨ mà không ai biết: báo cáo không
  ghi mã băm của tệp đã kiểm. Nay công cụ kiểm ghi `tep_sha256`; báo cáo cũ hơn (chưa có mã băm) được suy theo thời
  điểm sửa tệp.
- 24 phát hiện phản biện máy + 8 cặp A12 cần xem chưa ai duyệt ⇒ không biết máy đúng bao nhiêu phần. Công cụ dựng PHIẾU
  đánh số, ghi NHÃN từ đúng lời bác sĩ (nguyên văn), rồi đo tỷ lệ đúng = đúng / (đúng + sai) theo công cụ và mức.

PHÂN XỬ CỦA HỆ (21/11/2026 — bác sĩ: «không phải tìm và bắt tôi phải đi tìm lại chứng cứ và duyệt lại»; «việc chính
của tôi là lấy số liệu và cung cấp số liệu thật»). Phát hiện máy KHÔNG còn là việc của bác sĩ:
- Lớp TOÀN VĂN (`A12_TOAN_VAN_<mã>.json`, cùng lượt A12) được gộp: cặp toàn văn xác nhận «ho_tro» là đã giải quyết,
  không còn là mục cần xem; cặp còn lại hiện kèm kết luận lớp toàn văn.
- Mục còn lại do AGENT phân xử bằng toàn văn + luật bác sĩ đã đặt, ghi qua `phan-xu` vào `PHAN_XU_KIEM_MAY_<mã>.json`
  (kết luận may_dung/may_sai/chua_du_can_cu · hành động da_sua/khong_can_sua/chua_sua · lý do · căn cứ). Phân xử gắn
  với mã băm báo cáo — máy chạy lại thì phân xử cũ hết hiệu lực.
- Độ đúng của máy: nhãn bác sĩ (nếu bác sĩ TỰ muốn gắn, `ghi --loi`) đi trước; không có thì dùng phân xử, ghi rõ nguồn
  nhãn «phân xử của agent» — KHÔNG bao giờ ghi phân xử thành nhãn bác sĩ.

Ranh giới: chỉ đọc báo cáo máy, không gọi API, không sửa đề cương, không mở/chặn cổng. Chỉ dùng thư viện chuẩn để hòm
việc ở repo gốc nạp trực tiếp.

Dùng:
  duyet_kiem_may_api.py tinh-trang --study <mã> | --tat-ca [--json]   # cũ? còn mục chưa phân xử? tỷ lệ đúng
  duyet_kiem_may_api.py phieu --study <mã>                            # phiếu đánh số cho bước phân xử của agent
  duyet_kiem_may_api.py phan-xu --study <mã> --tu <tệp.json> [--ap-dung]  # ghi phân xử theo số phiếu
  duyet_kiem_may_api.py ghi --study <mã> --loi "1-3 đúng, 4 sai, 5 không rõ" [--ap-dung]   # nhãn bác sĩ (tuỳ ý)
  duyet_kiem_may_api.py do --study <mã> [--json]                      # tỷ lệ đúng theo công cụ và mức
Mã thoát: 0 mọi báo cáo còn hiệu lực và mọi mục đã phân xử/gắn nhãn · 1 có báo cáo cũ hoặc mục chưa phân xử · 2 không
đo được · 3 tham số sai / phiếu cũ / lời ghi hoặc tệp phân xử không đọc được.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[1]
BAO_CAO = {
    "A12": "A12_KIEM_NOI_DUNG_{s}.json",
    "PHAN_BIEN": "PHAN_BIEN_MAY_{s}.json",
    # 18/11/2026 — thí điểm kiểm tổng quan tài liệu G0-T3/T4 bằng API (tools/kiem_tong_quan_g0_api.py)
    "G0": "G0_KIEM_TONG_QUAN_{s}.json",
}
TEN = {"A12": "kiểm nội dung trích dẫn A12", "PHAN_BIEN": "phản biện máy đề cương",
       "G0": "kiểm tổng quan tài liệu G0-T3/T4"}
MUC_G0_A_CAN_XEM = ("sai", "khong_hop_ly", "sai_lech", "can_xem")  # cùng luật `kiem_tong_quan_g0_api.can_xem_a`
MUC_A12_CAN_XEM = ("khong_ho_tro", "ho_tro_mot_phan", "can_xem")  # cùng luật `kiem_noi_dung_trich_dan.can_xem`
THU_TU_MUC = {"cao": 0, "vua": 1, "thap": 2}
NHAN_HOP_LE = ("dung", "sai", "khong_ro")
TOAN_VAN_A12 = "A12_TOAN_VAN_{s}.json"
KET_LUAN_PHAN_XU = {"may_dung": "dung", "may_sai": "sai", "chua_du_can_cu": "khong_ro"}
HANH_DONG_PHAN_XU = ("da_sua", "khong_can_sua", "chua_sua")
_STUDY = re.compile(r"^[A-Za-z0-9._-]+$")


def _sha_tep(p: Path) -> str:
    return hashlib.sha256(p.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def _doc_json(p: Path) -> Optional[Any]:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _ghi_json(p: Path, du_lieu: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(tam, p)


def thu_muc(study: str, goc: Path = REPO) -> Path:
    return goc / "exports" / study / "kiem_may_api"


def _luc(s: Any) -> Optional[dt.datetime]:
    try:
        return dt.datetime.fromisoformat(str(s or "")[:19])
    except ValueError:
        return None


# ── Báo cáo cũ hay còn hiệu lực ──────────────────────────────────────────────────────────────────────────────────
def hieu_luc(bc: Dict[str, Any], study: str, goc: Path = REPO) -> Tuple[Optional[bool], str]:
    """(cũ?, lý do). True = cũ · False = còn hiệu lực · None = không đo được (thiếu tệp đã kiểm, thiếu mốc)."""
    tep = goc / "exports" / study / str(bc.get("tep") or "")
    if not bc.get("tep") or not tep.is_file():
        return None, f"không thấy tệp đã kiểm «{bc.get('tep')}»"
    if bc.get("tep_sha256"):
        if _sha_tep(tep) != bc["tep_sha256"]:
            return True, f"{tep.name} đã đổi sau lượt kiểm (mã băm khác)"
        # 18/11/2026: báo cáo đọc NHIỀU tệp (kiểm G0: tổng hợp + khoảng trống) — tệp phụ đổi/vắng cũng là báo cáo cũ
        for ten, sha in (bc.get("tep_phu") or {}).items():
            phu = goc / "exports" / study / str(ten)
            if not phu.is_file():
                return True, f"tệp phụ {ten} không còn"
            if _sha_tep(phu) != sha:
                return True, f"{ten} đã đổi sau lượt kiểm (mã băm khác)"
        return False, "mã băm khớp"
    luc = _luc(bc.get("luc"))
    if luc is None:
        return None, "báo cáo không có mốc thời gian"
    sua = dt.datetime.fromtimestamp(tep.stat().st_mtime)
    if sua > luc:
        return True, (
            f"{tep.name} sửa lúc {sua:%d/%m %H:%M}, sau lượt kiểm {luc:%d/%m %H:%M} (báo cáo cũ chưa có mã băm)"
        )
    return None, "báo cáo cũ chưa có mã băm — không khẳng định được còn hiệu lực; chạy lại để có mã băm"


# ── Mục cần duyệt ────────────────────────────────────────────────────────────────────────────────────────────────
def toan_van_cua(bc12: Dict[str, Any], tv: Optional[Dict[str, Any]]) -> Dict[Tuple[str, int], Dict[str, Any]]:
    """(id câu, số TLTK) → kết quả lớp toàn văn — CHỈ khi báo cáo toàn văn thuộc đúng lượt A12 này (`a12_luc`)."""
    if not isinstance(tv, dict) or not tv.get("a12_luc") or tv.get("a12_luc") != bc12.get("luc"):
        return {}
    ra: Dict[Tuple[str, int], Dict[str, Any]] = {}
    for r in tv.get("ket_qua") or []:
        try:
            ra[(str(r.get("id")), int(r.get("so")))] = r
        except (TypeError, ValueError):
            continue
    return ra


def muc_can_duyet(loai: str, bc: Dict[str, Any], tv: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Danh sách mục cần phân xử, mỗi mục một khoá BỀN (không phụ thuộc thứ tự). A12: cặp lớp toàn văn đã xác nhận
    «ho_tro» là đã giải quyết — không còn trong danh sách (21/11/2026)."""
    ra: List[Dict[str, Any]] = []
    if loai == "A12":
        cau = {c.get("id"): c.get("cau", "") for c in bc.get("cau") or []}
        tv_cap = toan_van_cua(bc, tv)
        for k in bc.get("ket_qua") or []:
            co = [str(x) for x in k.get("co") or []]
            r_tv = tv_cap.get((str(k.get("id")), int(k.get("so") or 0)))
            # 21/11/2026: lớp toàn văn nay đọc cả câu nêu tỷ lệ mà lớp abstract cho qua — toàn văn phán khác «ho_tro»
            # (vd định nghĩa bệnh lệch) thì cặp đó là mục cần phân xử dù abstract đã «ho_tro».
            tv_bat = bool(r_tv) and r_tv.get("muc_toan_van") not in ("ho_tro", None)
            if tv_bat or k.get("muc") in MUC_A12_CAN_XEM or any(x.startswith("so_khong_thay") for x in co):
                if r_tv and r_tv.get("muc_toan_van") == "ho_tro":
                    continue
                dong_tv = ([f"Toàn văn: «{r_tv.get('muc_toan_van')}» — {r_tv.get('ly_do', '')} "
                            f"({r_tv.get('nguon', '')})"] if r_tv else [])
                ra.append(
                    {
                        "khoa": f"A12|{k.get('id')}|{k.get('so')}",
                        "cong_cu": "A12",
                        "muc": str(k.get("muc")),
                        "tieu_de": f"{k.get('id')} ↔ tài liệu [{k.get('so')}] — máy phán «{k.get('muc')}»",
                        "chi_tiet": [
                            f"Câu: {str(cau.get(k.get('id'), ''))[:400]}",
                            f"Máy nói: {k.get('ly_do', '')}",
                            *([f"Trích căn cứ: «{k.get('trich')}»"] if k.get("trich") else []),
                            *([f"Cờ máy: {', '.join(co)}"] if co else []),
                            *dong_tv,
                        ],
                    }
                )
    elif loai == "G0":
        ra += _muc_g0(bc)
    else:
        ds = sorted(bc.get("phat_hien") or [], key=lambda p: (THU_TU_MUC.get(str(p.get("muc")), 9), p.get("dong") or 0))
        for p in ds:
            tr = str(p.get("trich") or "")
            ra.append(
                {
                    "khoa": f"PB|{p.get('dong')}|{p.get('loai')}|{hashlib.sha1(tr.encode('utf-8')).hexdigest()[:10]}",
                    "cong_cu": "PHAN_BIEN",
                    "muc": str(p.get("muc")),
                    "tieu_de": f"dòng {p.get('dong')} · {p.get('loai')} · mức {p.get('muc')}",
                    "chi_tiet": [
                        f"Trích: «{tr[:300]}»",
                        *(
                            [f"Đối chiếu dòng {p['doi_chieu'].get('dong')}: «{str(p['doi_chieu'].get('trich'))[:300]}»"]
                            if isinstance(p.get("doi_chieu"), dict)
                            else []
                        ),
                        f"Vấn đề: {p.get('van_de', '')}",
                        f"Gợi ý: {p.get('goi_y', '')}",
                    ],
                }
            )
    return ra


def _muc_g0(bc: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Mục cần duyệt của báo cáo kiểm G0 (18/11/2026): A — trường bảng sàng lọc · B — cặp đoạn tổng hợp ↔ tài liệu ·
    C — vấn đề khoảng trống. Khoá bền theo định danh bài/trường, không theo thứ tự."""
    ra: List[Dict[str, Any]] = []
    for k in bc.get("a") or []:
        co = [str(x) for x in k.get("co") or []]
        if k.get("muc") in MUC_G0_A_CAN_XEM or any(x.startswith("so_khong_thay") for x in co):
            ra.append({"khoa": f"G0A|{k.get('dinh_danh')}|{k.get('truong')}", "cong_cu": "G0_SANG_LOC",
                       "muc": str(k.get("muc")),
                       "tieu_de": (f"bảng sàng lọc · {k.get('dinh_danh')} · {k.get('truong')} — máy phán "
                                   f"«{k.get('muc')}»"),
                       "chi_tiet": [f"Máy nói: {k.get('ly_do', '')}",
                                    *([f"Trích căn cứ: «{k.get('trich')}»"] if k.get("trich") else []),
                                    *([f"Cờ máy: {', '.join(co)}"] if co else [])]})
    cau = {c.get("id"): c for c in bc.get("cau_b") or []}
    for k in bc.get("b") or []:
        co = [str(x) for x in k.get("co") or []]
        if k.get("muc") in MUC_A12_CAN_XEM or any(x.startswith("so_khong_thay") for x in co):
            doan = str((cau.get(k.get("id")) or {}).get("doan") or "")
            ra.append({"khoa": f"G0B|{hashlib.sha1(doan.encode('utf-8')).hexdigest()[:10]}|{k.get('dinh_danh')}",
                       "cong_cu": "G0_TONG_HOP", "muc": str(k.get("muc")),
                       "tieu_de": f"đoạn tổng hợp ↔ {k.get('dinh_danh')} — máy phán «{k.get('muc')}»",
                       "chi_tiet": [f"Đoạn: {doan[:400]}", f"Máy nói: {k.get('ly_do', '')}",
                                    *([f"Trích căn cứ: «{k.get('trich')}»"] if k.get("trich") else []),
                                    *([f"Cờ máy: {', '.join(co)}"] if co else [])]})
    for k in bc.get("c") or []:
        if k.get("muc") in ("van_de", "can_xem"):
            tr = str(k.get("trich") or "")
            ra.append({"khoa": f"G0C|{k.get('loai')}|{hashlib.sha1(tr.encode('utf-8')).hexdigest()[:10]}",
                       "cong_cu": "G0_KHOANG_TRONG", "muc": str(k.get("loai")),
                       "tieu_de": f"khoảng trống · {k.get('loai')}" + (f" · {k['dinh_danh']}" if k.get("dinh_danh")
                                                                       else ""),
                       "chi_tiet": [f"Trích: «{tr[:300]}»", f"Máy nói: {k.get('ly_do', '')}",
                                    *([f"Cờ máy: {', '.join(k['co'])}"] if k.get("co") else [])]})
    return ra


def doc_bao_cao(study: str, goc: Path = REPO) -> Dict[str, Dict[str, Any]]:
    """loại → {bc, sha (của tệp báo cáo), muc}. Báo cáo vắng thì không có khoá; hỏng ⇒ {"hong": True}."""
    ra: Dict[str, Dict[str, Any]] = {}
    for loai, mau in BAO_CAO.items():
        p = thu_muc(study, goc) / mau.format(s=study)
        if not p.is_file():
            continue
        bc = _doc_json(p)
        if not isinstance(bc, dict):
            ra[loai] = {"hong": True, "tep_bao_cao": p.name}
            continue
        tv = _doc_json(thu_muc(study, goc) / TOAN_VAN_A12.format(s=study)) if loai == "A12" else None
        ra[loai] = {"bc": bc, "sha_bao_cao": _sha_tep(p), "tep_bao_cao": p.name, "muc": muc_can_duyet(loai, bc, tv),
                    "giai_quyet_toan_van": (sum(1 for r in toan_van_cua(bc, tv).values()
                                                if r.get("muc_toan_van") == "ho_tro") if loai == "A12" else 0)}
    return ra


def tep_duyet(study: str, goc: Path = REPO) -> Path:
    return thu_muc(study, goc) / f"DUYET_KIEM_MAY_{study}.json"


def tep_phieu(study: str, goc: Path = REPO) -> Path:
    return thu_muc(study, goc) / f"PHIEU_DUYET_KIEM_MAY_{study}.json"


def doc_nhan(study: str, goc: Path = REPO) -> Dict[str, Any]:
    d = _doc_json(tep_duyet(study, goc))
    return d if isinstance(d, dict) and isinstance(d.get("nhan"), dict) else {"nhan": {}, "lan_ghi": []}


def tep_phan_xu(study: str, goc: Path = REPO) -> Path:
    return thu_muc(study, goc) / f"PHAN_XU_KIEM_MAY_{study}.json"


def _luc_19(x: Any) -> str:
    """19 ký tự đầu của dấu thời gian ISO («2026-12-02T19:48:40») — so chuỗi được khi cùng máy, cùng múi giờ."""
    s = str(x or "")
    return s[:19] if len(s) >= 19 and s[4] == "-" and s[10] == "T" else ""


def con_hieu_luc_voi_luot(muc_luc: Any, bc: Dict[str, Any]) -> bool:
    """Phân xử/nhãn ghi TRƯỚC giờ chạy báo cáo thì không thể nói về lượt đó ⇒ hết hiệu lực. Không đọc được giờ ⇒ True
    (không tự chặn — luật mã băm vẫn áp dụng)."""
    a, b = _luc_19(muc_luc), _luc_19((bc.get("bc") or {}).get("luc"))
    return not (a and b and a < b)


def doc_phan_xu(study: str, bcs: Optional[Dict[str, Dict[str, Any]]] = None, goc: Path = REPO) -> Dict[str, Any]:
    """{khoá mục: phân xử} — chỉ mục còn hiệu lực với ĐÚNG lượt báo cáo hiện có.

    02/12/2026 (phân xử A12 BTM/C1a): mã băm từng chỉ ghi ở CẤP TỆP và mỗi lần `ghi_phan_xu` đóng lại mã băm của MỌI
    loại ⇒ ghi phân xử phản biện máy làm 21 phân xử A12 của lượt 01/12 «sống lại» cho lượt A12 chạy lại 02/12 (BTM 4,
    C1a 17) dù chưa ai phân xử lại. Nay mỗi mục mang mã băm của báo cáo nó phân xử; mục cũ không có mã băm riêng thì
    dùng mã băm cấp tệp (hành vi cũ) — và mọi mục ghi trước giờ chạy báo cáo đều hết hiệu lực."""
    d = _doc_json(tep_phan_xu(study, goc))
    if not isinstance(d, dict) or not isinstance(d.get("muc"), dict):
        return {}
    bcs = doc_bao_cao(study, goc) if bcs is None else bcs
    sha_tep = d.get("sha_bao_cao") or {}
    ra: Dict[str, Any] = {}
    for k, v in d["muc"].items():
        if not isinstance(v, dict):
            continue
        x = bcs.get(str(v.get("loai")))
        if not x or x.get("hong"):
            continue
        sha = v["sha_bao_cao"] if "sha_bao_cao" in v else sha_tep.get(str(v.get("loai")))
        if sha == x.get("sha_bao_cao") and con_hieu_luc_voi_luot(v.get("luc"), x):
            ra[k] = v
    return ra


# ── Mục «máy đúng — chưa sửa» chặn khoá khâu (14/12/2026, CAPA-20261214-02) ─────────────────────────────────────────
# Lỗi có thật: G0 C1a v4 và BTM v3 khoá 19:28/19:45 ngày 14/12; lượt kiểm tổng quan G0-T3/T4 (Claude API, đọc toàn
# văn) chạy 20:22 trên đúng nội dung đã khoá và phân xử 21:00 kết luận 5 nhãn mức liên quan SAI (C1a 1, BTM 4) — sổ
# phân xử ghi «máy đúng · chua_sua» nhưng không phép đo nào của chuẩn khoá đọc sổ này, nên khâu vẫn DAT và khoá được
# dù đã biết nội dung sai. Nay mục «máy đúng — chưa sửa» thuộc khâu nào là 🔴 của khâu đó (trục trích dẫn của
# `chuan_khoa`) tới khi nội dung được sửa tại nguồn và phân xử ghi lại «da_sua» kèm căn cứ.
CONG_CUA_LOAI = {"G0": "G0", "A12": "G10", "PHAN_BIEN": "G10"}


def muc_chua_sua(study: str, gate: str, goc: Path = REPO) -> Tuple[List[str], List[str]]:
    """(chặn, ghi chú) của khâu `gate` từ sổ phân xử kiểm máy.

    chặn = mục kết luận «may_dung» + hành động «chua_sua» của loại báo cáo thuộc khâu này (`CONG_CUA_LOAI`).
    ghi chú = mục «may_sai» + «chua_sua» (agent ghi máy BỎ SÓT lỗi còn chưa sửa) — mô hình phân xử chưa có trạng thái
    «đã sửa» cho kết luận «máy sai» nên chỉ nêu ra, không chặn. Chưa có sổ phân xử ⇒ ([], []). Sổ có mà đọc không được
    ⇒ ValueError: «không đọc được» KHÔNG phải «không có gì» (chuẩn khoá ghi ⚪, không bao giờ xanh).

    Đọc sổ THÔ, không qua `doc_phan_xu` (đo trên dữ liệu thật 14/12/2026): `doc_phan_xu` chỉ giữ mục của ĐÚNG lượt
    báo cáo hiện có và lặng lẽ bỏ mọi mục khi báo cáo vắng hay hỏng ⇒ xoá hoặc làm hỏng tệp báo cáo là chốt xanh. Nay:
    mục của lượt kiểm TRƯỚC (báo cáo đã chạy lại; `ghi_phan_xu` không còn nhận số phiếu cũ nên không ghi lại được) ⇒ ghi
    chú; báo cáo của loại đó VẮNG ⇒ không có lượt kiểm nào thay mục cũ ⇒ vẫn chặn; báo cáo HỎNG ⇒ ValueError."""
    p = tep_phan_xu(study, goc)
    if not p.exists():
        return [], []
    d = _doc_json(p)
    if not isinstance(d, dict) or not isinstance(d.get("muc"), dict):
        raise ValueError(f"sổ phân xử kiểm máy {p.name} hỏng hoặc sai lược đồ")
    bcs = doc_bao_cao(study, goc)
    con_hieu_luc = doc_phan_xu(study, bcs, goc)
    chan: List[str] = []
    ghi: List[str] = []
    for khoa, v in sorted(d["muc"].items()):
        if not isinstance(v, dict):
            raise ValueError(f"sổ phân xử kiểm máy {p.name}: mục «{khoa}» hỏng")
        loai = str(v.get("loai") or "")
        if CONG_CUA_LOAI.get(loai) != gate or v.get("hanh_dong") != "chua_sua":
            continue
        dong = (f"{TEN.get(loai, loai)} — phiếu số {v.get('phieu_so')} ({khoa}): "
                f"{str(v.get('ly_do') or '')[:200]}")
        bc = bcs.get(loai)
        if bc is not None and bc.get("hong"):
            raise ValueError(f"báo cáo {TEN.get(loai, loai)} ({bc.get('tep_bao_cao')}) hỏng — không xác định được mục "
                             "hiện hành của sổ phân xử")
        if bc is not None and khoa not in con_hieu_luc:
            ghi.append(f"mục của lượt kiểm TRƯỚC, báo cáo đã chạy lại (sổ vẫn ghi «{v.get('ket_luan')} · chua_sua») — "
                       f"{dong}")
            continue
        vang = " (báo cáo VẮNG — không có lượt kiểm nào thay mục này)" if bc is None else ""
        if v.get("ket_luan") == "may_dung":
            chan.append(f"máy ĐÚNG, nội dung CHƯA SỬA — {dong}{vang} ⇒ sửa tại nguồn {gate} rồi ghi lại phân xử "
                        f"«da_sua» kèm căn cứ (duyet_kiem_may_api.py phan-xu)")
        elif v.get("ket_luan") == "may_sai":
            ghi.append(f"máy bỏ sót lỗi, phân xử ghi «chua_sua» — {dong}{vang}")
    return chan, ghi


# ── QĐ-5 KHOÁ HAI PHA (bác sĩ duyệt 21/12/2026 «Duyệt B — hai pha, không chờ (Khuyến nghị)») ─────────────────────────
# Gốc (F4 đánh giá khoá cổng 21/12): 22/33 lần mở cổng là «lỗi nội dung lọt khoá» — phép đo bắt được lỗi (kiểm máy
# API toàn văn G0-T3/T4, A12, phản biện máy) chạy SAU khoá. Nay mỗi lượt kiểm máy ghi dấu vân tay nội dung khoá của khâu
# lúc chạy (`dau_van_tay_ung_vien`, đúng hàm `so_khoa.noi_dung_khoa` mà `chup` dùng cho bản ứng viên), và chuẩn khoá chỉ
# DAT khi mọi loại kiểm máy của khâu đã chạy trên ĐÚNG bản ứng viên và phân xử xong — thiếu ⇒ ⚪, không khoá.
TRUONG_VAN_TAY = "dau_van_tay_ung_vien"


def loai_cua_cong(gate: str) -> List[str]:
    """Các loại kiểm máy API thuộc khâu `gate` (`CONG_CUA_LOAI`)."""
    return [loai for loai, g in CONG_CUA_LOAI.items() if g == gate]


def van_tay_ung_vien(study: str, gate: str, goc: Path = REPO) -> Dict[str, Any]:
    """Bản ghi gắn vào báo cáo kiểm máy lúc chạy: {cong, dau_van_tay} của nội dung khoá HIỆN TẠI của khâu. Đo hỏng ⇒
    {cong, loi} (lượt kiểm đã chi tiền vẫn ghi được báo cáo; chuẩn khoá coi là chưa gắn bản ứng viên ⇒ ⚪)."""
    try:
        import so_khoa as SK  # noqa: PLC0415 — nạp muộn: hòm việc repo gốc nạp tệp này chỉ với thư viện chuẩn

        return {"cong": gate, "dau_van_tay": SK.noi_dung_khoa(Path(goc) / "exports" / study, gate)[0]}
    except Exception as exc:  # noqa: BLE001 — không đo được dấu ≠ đã gắn
        return {"cong": gate, "loi": f"{type(exc).__name__}: {str(exc)[:160]}"}


def kiem_tren_ung_vien(study: str, gate: str, van_tay: str, goc: Path = REPO) -> Tuple[List[str], List[str]]:
    """(chưa đo, ghi chú) của QĐ-5 cho khâu `gate`, với `van_tay` = dấu vân tay nội dung khoá hiện tại (bản ứng viên).

    Mỗi loại kiểm máy thuộc khâu cần: báo cáo có và đọc được · mang `dau_van_tay_ung_vien` của ĐÚNG khâu, bằng
    `van_tay` · tệp đã kiểm còn nguyên mã băm (`hieu_luc` = còn hiệu lực) · mọi mục cần xem đã phân xử/gắn nhãn trên
    ĐÚNG lượt đó. Thiếu điều nào ⇒ một dòng «chưa đo» (⚪ — chưa chạy không phải nội dung sai, nhưng không bao giờ là
    đạt). Khâu không có loại kiểm máy nào ⇒ ([], [])."""
    loai_can = loai_cua_cong(gate)
    if not loai_can:
        return [], []
    bcs = doc_bao_cao(study, goc)
    nhan = nhan_hop_nhat(study, bcs, goc) if bcs else {}
    chua_do: List[str] = []
    ghi: List[str] = []
    for loai in loai_can:
        ten = TEN.get(loai, loai)
        x = bcs.get(loai)
        if x is None:
            chua_do.append(f"{ten}: CHƯA có lượt kiểm máy API trên bản ứng viên — chạy lượt kiểm (lời duyệt chi "
                           "của bác sĩ, TQ-08) rồi phân xử, sau đó mới khoá")
            continue
        if x.get("hong"):
            chua_do.append(f"{ten}: báo cáo {x.get('tep_bao_cao')} hỏng — chạy lại lượt kiểm trên bản ứng viên")
            continue
        bc = x["bc"]
        vt = bc.get(TRUONG_VAN_TAY)
        if not isinstance(vt, dict) or not vt.get("dau_van_tay"):
            chua_do.append(f"{ten}: lượt {bc.get('luc')} không ghi dấu vân tay bản ứng viên (chạy trước QĐ-5 hoặc đo "
                           "dấu hỏng) — chạy lại lượt kiểm trên bản ứng viên")
            continue
        if vt.get("cong") != gate or vt.get("dau_van_tay") != van_tay:
            chua_do.append(f"{ten}: lượt {bc.get('luc')} chạy trên bản KHÁC bản ứng viên (dấu "
                           f"{str(vt.get('dau_van_tay'))[:12]} ≠ {str(van_tay)[:12]}) — chạy lại lượt kiểm trên "
                           "bản ứng viên")
            continue
        cu, ly_do = hieu_luc(bc, study, goc)
        if cu is not False:
            chua_do.append(f"{ten}: tệp đã kiểm không còn khớp lượt kiểm — {ly_do}")
            continue
        con = do_dung(x["muc"], nhan)["tong"]["chua_duyet"]
        if con:
            chua_do.append(f"{ten}: còn {con} mục chưa phân xử trên lượt kiểm hiện hành — phân xử "
                           "(duyet_kiem_may_api.py phieu / phan-xu) rồi mới khoá")
            continue
        ghi.append(f"{ten}: lượt {bc.get('luc')} chạy trên đúng bản ứng viên ({str(van_tay)[:12]}), "
                   f"{len(x['muc'])} mục đã phân xử")
    return chua_do, ghi


def nhan_hop_nhat(study: str, bcs: Dict[str, Dict[str, Any]], goc: Path = REPO) -> Dict[str, Any]:
    """Nhãn dùng để đo: nhãn bác sĩ đi trước; mục chưa có thì lấy phân xử (nguồn «phan_xu»)."""
    loai_cua = {m["khoa"]: loai for loai, x in bcs.items() if not x.get("hong") for m in x["muc"]}
    ra: Dict[str, Any] = {k: {**v, "nguon": "bac_si"} for k, v in doc_nhan(study, goc)["nhan"].items()
                          if isinstance(v, dict) and (k not in loai_cua
                                                      or con_hieu_luc_voi_luot(v.get("luc"), bcs[loai_cua[k]]))}
    for k, v in doc_phan_xu(study, bcs, goc).items():
        if k not in ra and v.get("ket_luan") in KET_LUAN_PHAN_XU:
            ra[k] = {"nhan": KET_LUAN_PHAN_XU[v["ket_luan"]], "nguon": "phan_xu", "hanh_dong": v.get("hanh_dong")}
    return ra


# ── Tình trạng · độ đúng ─────────────────────────────────────────────────────────────────────────────────────────
def do_dung(muc: Sequence[Dict[str, Any]], nhan: Dict[str, Any]) -> Dict[str, Any]:
    """Tỷ lệ đúng = đúng / (đúng + sai); «không rõ» và chưa duyệt không tính vào mẫu số."""

    def _dem(ds: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        n = {"dung": 0, "sai": 0, "khong_ro": 0, "chua_duyet": 0, "nguon_bac_si": 0, "nguon_phan_xu": 0}
        for m in ds:
            x = nhan.get(m["khoa"]) or {}
            n[x.get("nhan") or "chua_duyet"] += 1
            if x.get("nguon") in ("bac_si", "phan_xu"):
                n["nguon_" + x["nguon"]] += 1
        mau = n["dung"] + n["sai"]
        n["ty_le_dung"] = round(n["dung"] / mau, 3) if mau else None
        return n

    theo: Dict[str, Any] = {"tong": _dem(muc)}
    for cc in sorted({m["cong_cu"] for m in muc}):
        theo[cc] = _dem([m for m in muc if m["cong_cu"] == cc])
        for mc in sorted({m["muc"] for m in muc if m["cong_cu"] == cc}):
            theo[f"{cc}/{mc}"] = _dem([m for m in muc if m["cong_cu"] == cc and m["muc"] == mc])
    return theo


def tinh_trang(study: str, goc: Path = REPO) -> Dict[str, Any]:
    """Tình trạng kiểm máy API của một đề tài. `do_duoc=False` khi chưa có báo cáo nào đọc được."""
    bcs = doc_bao_cao(study, goc)
    nhan = nhan_hop_nhat(study, bcs, goc)
    ds, tat_ca_muc = [], []
    for loai, x in bcs.items():
        if x.get("hong"):
            ds.append({"loai": loai, "ten": TEN[loai], "hong": True, "tep_bao_cao": x["tep_bao_cao"]})
            continue
        cu, ly_do = hieu_luc(x["bc"], study, goc)
        muc = x["muc"]
        tat_ca_muc += muc
        dd = do_dung(muc, nhan)
        ds.append(
            {
                "loai": loai,
                "ten": TEN[loai],
                "luc": x["bc"].get("luc"),
                "model": x["bc"].get("model"),
                "cu": cu,
                "ly_do": ly_do,
                "can_duyet": len(muc),
                "chua_duyet": dd["tong"]["chua_duyet"],
                "da_phan_xu": dd["tong"]["nguon_phan_xu"],
                "nhan_bac_si": dd["tong"]["nguon_bac_si"],
                "giai_quyet_toan_van": x.get("giai_quyet_toan_van", 0),
                "ty_le_dung": dd["tong"]["ty_le_dung"],
            }
        )
    return {
        "study": study,
        "do_duoc": bool(ds) and not all(b.get("hong") for b in ds),
        "bao_cao": ds,
        "do_dung": do_dung(tat_ca_muc, nhan) if tat_ca_muc else None,
    }


def cac_de_tai(goc: Path = REPO) -> List[str]:
    """Đề tài có thư mục kiem_may_api (đề tài thật lẫn giả lập ZZCANARY — hòm việc tự lọc giả lập)."""
    ex = goc / "exports"
    if not ex.is_dir():
        return []
    return sorted(d.name for d in ex.iterdir() if (d / "kiem_may_api").is_dir() and _STUDY.match(d.name))


def tinh_trang_tat_ca(goc: Path = REPO, bo_gia_lap: bool = True) -> List[Dict[str, Any]]:
    return [tinh_trang(s, goc) for s in cac_de_tai(goc) if not (bo_gia_lap and s.upper().startswith("ZZCANARY"))]


def ma_thoat(tt: Sequence[Dict[str, Any]]) -> int:
    if not tt or not any(t["do_duoc"] for t in tt):
        return 2
    for t in tt:
        for b in t["bao_cao"]:
            if b.get("hong") or b.get("cu") or b.get("chua_duyet"):
                return 1
    return 0


# ── Phiếu · ghi nhãn ─────────────────────────────────────────────────────────────────────────────────────────────
def dung_phieu(study: str, goc: Path = REPO) -> Tuple[Path, Path, int]:
    """Ghi phiếu Markdown + bảng số→khoá (JSON) cho bước PHÂN XỬ của agent. Mục đã phân xử/gắn nhãn vẫn liệt kê
    (kèm kết luận hiện có) để sửa được."""
    bcs = doc_bao_cao(study, goc)
    nhan = doc_nhan(study, goc)["nhan"]
    px = doc_phan_xu(study, bcs, goc)
    muc: List[Dict[str, Any]] = []
    for loai in BAO_CAO:
        if loai in bcs and not bcs[loai].get("hong"):
            muc += bcs[loai]["muc"]
    luc = dt.datetime.now().isoformat(timespec="seconds")
    so_khoa = {str(i): m["khoa"] for i, m in enumerate(muc, 1)}
    sha = {loai: x.get("sha_bao_cao") for loai, x in bcs.items() if not x.get("hong")}
    _ghi_json(tep_phieu(study, goc), {"study": study, "luc": luc, "sha_bao_cao": sha, "so_khoa": so_khoa})
    dong = [
        f"# Phiếu duyệt kiểm máy Claude API — {study}",
        "",
        f"Dựng lúc {luc}. Mỗi mục là MỘT phát hiện của máy CHƯA được lớp toàn văn giải quyết. Phiếu dành cho bước",
        "PHÂN XỬ của agent: đối chiếu toàn văn + luật bác sĩ đã đặt, máy đúng thì sửa đề cương/bảng, máy sai thì sửa",
        "công cụ; ghi bằng `duyet_kiem_may_api.py phan-xu --study <mã> --tu <tệp.json> --ap-dung`. Bác sĩ KHÔNG phải",
        "trả lời phiếu này (bác sĩ 21/11/2026) — `ghi --loi` chỉ dùng khi bác sĩ TỰ muốn gắn nhãn.",
        "",
    ]
    for loai in BAO_CAO:
        x = bcs.get(loai)
        if not x:
            continue
        if x.get("hong"):
            dong += [f"## {TEN[loai]}", "", f"⚠ Báo cáo {x['tep_bao_cao']} hỏng — không đọc được.", ""]
            continue
        cu, ly_do = hieu_luc(x["bc"], study, goc)
        trang = {True: "⚠ CŨ", False: "còn hiệu lực", None: "chưa khẳng định được"}[cu]
        dong += [f"## {TEN[loai]} — lượt {x['bc'].get('luc')} · {trang} ({ly_do})", ""]
        for so, k in so_khoa.items():
            m = next((y for y in x["muc"] if y["khoa"] == k), None)
            if m is None:
                continue
            hien = (nhan.get(k) or {}).get("nhan")
            p_x = px.get(k) or {}
            dong.append(f"**{so}.** {m['tieu_de']}" + (f" — nhãn bác sĩ: **{hien}**" if hien else "")
                        + (f" — phân xử: **{p_x.get('ket_luan')}** / {p_x.get('hanh_dong')}" if p_x else ""))
            dong += [f"   - {c}" for c in m["chi_tiet"]]
            if p_x:
                dong.append(f"   - Phân xử: {p_x.get('ly_do', '')} — căn cứ: {p_x.get('can_cu', '')}")
            dong.append("")
    # 30/11/2026: phiếu là đầu ra máy nằm trong exports/ nên phải mang nhãn trạng thái như mọi tài liệu nghiên cứu
    # (`verify_exports_integrity` luật 3 báo EXP-NO-DISCLAIMER cho phiếu C1a). Nhãn đặt ở CUỐI để số thứ tự mục và
    # bảng số→khoá không đổi.
    dong += ["", "---", "", "Cần bác sĩ kiểm chứng. Phiếu do máy dựng: phát hiện của máy và kết luận phân xử của agent "
             "không phải nhãn bác sĩ, không mở hay khoá cổng nào."]
    md = thu_muc(study, goc) / f"PHIEU_DUYET_KIEM_MAY_{study}.md"
    tam = md.with_name(md.name + ".tam")
    tam.write_text("\n".join(dong).rstrip() + "\n", encoding="utf-8", newline="\n")
    os.replace(tam, md)
    return md, tep_phieu(study, goc), len(muc)


_NHAN_TU = [
    (re.compile(r"^(đúng|dung|đ|d|✓|ok)$", re.I), "dung"),
    (re.compile(r"^(sai|s|✗|x|nhầm|nham)$", re.I), "sai"),
    (re.compile(r"^(không\s*rõ|khong\s*ro|chưa\s*rõ|chua\s*ro|\?)$", re.I), "khong_ro"),
]
_DOAN = re.compile(
    r"((?:\d+\s*(?:[-–]\s*\d+)?\s*[,\s]\s*)*\d+(?:\s*[-–]\s*\d+)?)\s*[:=]?\s*"
    r"(đúng|dung|sai|nhầm|nham|không\s*rõ|khong\s*ro|chưa\s*rõ|chua\s*ro|✓|✗|\?)",
    re.I,
)


def doc_loi(loi: str, toi_da: int) -> Dict[int, str]:
    """«1-3 đúng, 4 sai; 5,7 không rõ» ⇒ {1: dung, 2: dung, 3: dung, 4: sai, 5: khong_ro, 7: khong_ro}.

    Số ngoài 1..toi_da, một số có hai nhãn khác nhau, hay không đọc được đoạn nào ⇒ ValueError (không đoán)."""
    ra: Dict[int, str] = {}
    thay = False
    for m in _DOAN.finditer(loi or ""):
        thay = True
        tu = re.sub(r"\s+", " ", m.group(2).strip().lower())
        nhan = next((n for r, n in _NHAN_TU if r.match(tu)), None)
        if nhan is None:
            raise ValueError(f"không hiểu nhãn «{m.group(2)}»")
        for phan in re.split(r"[,\s]+", re.sub(r"\s*[-–]\s*", "-", m.group(1).strip())):
            if not phan:
                continue
            a, _, b = phan.partition("-")
            dau, cuoi = int(a), int(b or a)
            if dau > cuoi:
                raise ValueError(f"khoảng ngược «{phan}»")
            for so in range(dau, cuoi + 1):
                if not 1 <= so <= toi_da:
                    raise ValueError(f"mục {so} không có trong phiếu (1–{toi_da})")
                if ra.get(so, nhan) != nhan:
                    raise ValueError(f"mục {so} có hai nhãn khác nhau")
                ra[so] = nhan
    if not thay:
        raise ValueError("không đọc được đoạn «<số> <đúng|sai|không rõ>» nào")
    return ra


def ghi_nhan(study: str, loi: str, ap_dung: bool, goc: Path = REPO) -> Dict[str, Any]:
    """Ghi nhãn từ lời bác sĩ. Phiếu cũ hơn báo cáo (máy đã chạy lại sau khi dựng phiếu) ⇒ từ chối (số đã đổi nghĩa)."""
    ph = _doc_json(tep_phieu(study, goc))
    if not isinstance(ph, dict) or not ph.get("so_khoa"):
        raise ValueError("chưa có phiếu — chạy `phieu --study` trước")
    bcs = doc_bao_cao(study, goc)
    for loai, sha in (ph.get("sha_bao_cao") or {}).items():
        if (bcs.get(loai) or {}).get("sha_bao_cao") != sha:
            raise ValueError(f"báo cáo {TEN[loai]} đã đổi sau khi dựng phiếu — dựng lại phiếu (`phieu`), trả lời lại")
    so = doc_loi(loi, len(ph["so_khoa"]))
    d = doc_nhan(study, goc)
    luc = dt.datetime.now().isoformat(timespec="seconds")
    for n, nhan in so.items():
        d["nhan"][ph["so_khoa"][str(n)]] = {"nhan": nhan, "luc": luc, "phieu_so": n}
    d["lan_ghi"] = (d.get("lan_ghi") or []) + [{"luc": luc, "loi_nguyen_van": loi, "so_muc": len(so)}]
    if ap_dung:
        _ghi_json(tep_duyet(study, goc), d)
    return {"so_muc": len(so), "nhan": {str(k): v for k, v in sorted(so.items())}, "da_ghi": ap_dung}


def ghi_phan_xu(study: str, du_lieu: Any, ap_dung: bool, goc: Path = REPO) -> Dict[str, Any]:
    """Ghi phân xử của agent theo SỐ PHIẾU (cùng cơ chế chống lệch của `ghi_nhan`: phiếu cũ hơn báo cáo ⇒ từ chối).

    `du_lieu` = {"nguoi_phan_xu": "...", "muc": [{"so": 1, "ket_luan": "may_dung", "hanh_dong": "da_sua",
    "ly_do": "...", "can_cu": "..."}]}. Luật: kết luận ∈ may_dung/may_sai/chua_du_can_cu; hành động ∈ da_sua/
    khong_can_sua/chua_sua; lý do bắt buộc; căn cứ bắt buộc trừ «chua_du_can_cu»; «may_sai» không đi với «da_sua»."""
    ph = _doc_json(tep_phieu(study, goc))
    if not isinstance(ph, dict) or not ph.get("so_khoa"):
        raise ValueError("chưa có phiếu — chạy `phieu --study` trước")
    bcs = doc_bao_cao(study, goc)
    for loai, sha in (ph.get("sha_bao_cao") or {}).items():
        if (bcs.get(loai) or {}).get("sha_bao_cao") != sha:
            raise ValueError(f"báo cáo {TEN[loai]} đã đổi sau khi dựng phiếu — dựng lại phiếu rồi phân xử lại")
    if not isinstance(du_lieu, dict) or not isinstance(du_lieu.get("muc"), list):
        raise ValueError("tệp phân xử phải là {\"nguoi_phan_xu\": …, \"muc\": [ … ]}")
    nguoi = str(du_lieu.get("nguoi_phan_xu") or "").strip()
    if not nguoi:
        raise ValueError("thiếu «nguoi_phan_xu» (vd «agent — đối chiếu toàn văn»)")
    # 16/12/2026: «PI\b» không có mốc đầu từ ⇒ khớp đuôi chữ «API» («lượt kiểm máy Claude API») và chặn nhầm phân xử
    # hợp lệ của agent ⇒ đòi «PI» là MỘT TỪ riêng.
    if re.search(r"bác sĩ|bac si|\bPI\b", nguoi, re.I):
        raise ValueError("phân xử của agent không được ghi tên vai bác sĩ/PI — nhãn bác sĩ đi qua `ghi --loi`")
    loai_cua = {m["khoa"]: loai for loai, x in bcs.items() if not x.get("hong") for m in x["muc"]}
    d = _doc_json(tep_phan_xu(study, goc))
    d = d if isinstance(d, dict) and isinstance(d.get("muc"), dict) else {"muc": {}}
    sha_tep_cu = d.get("sha_bao_cao") or {}
    for v in d["muc"].values():  # mục cũ chưa có mã băm riêng: chốt mã băm cấp tệp CŨ trước khi tệp được đóng lại
        if isinstance(v, dict) and "sha_bao_cao" not in v:
            v["sha_bao_cao"] = sha_tep_cu.get(str(v.get("loai")))
    luc = dt.datetime.now().isoformat(timespec="seconds")
    moi: Dict[str, Any] = {}
    for i, x in enumerate(du_lieu["muc"], 1):
        if not isinstance(x, dict):
            raise ValueError(f"phần tử {i} không phải object")
        so, kl, hd = str(x.get("so")), x.get("ket_luan"), x.get("hanh_dong")
        ly_do, can_cu = str(x.get("ly_do") or "").strip(), str(x.get("can_cu") or "").strip()
        if so not in ph["so_khoa"]:
            raise ValueError(f"mục {so} không có trong phiếu (1–{len(ph['so_khoa'])})")
        if kl not in KET_LUAN_PHAN_XU:
            raise ValueError(f"mục {so}: ket_luan phải ∈ {', '.join(KET_LUAN_PHAN_XU)}")
        if hd not in HANH_DONG_PHAN_XU:
            raise ValueError(f"mục {so}: hanh_dong phải ∈ {', '.join(HANH_DONG_PHAN_XU)}")
        if not ly_do:
            raise ValueError(f"mục {so}: thiếu ly_do")
        if kl != "chua_du_can_cu" and not can_cu:
            raise ValueError(f"mục {so}: thiếu can_cu (câu/đoạn nguồn đã đối chiếu)")
        if kl == "may_sai" and hd == "da_sua":
            raise ValueError(f"mục {so}: máy sai thì không có gì để «da_sua» trong đề cương")
        if so in moi:
            raise ValueError(f"mục {so} phân xử hai lần")
        khoa = ph["so_khoa"][so]
        moi[so] = khoa
        loai = loai_cua.get(khoa, "")
        d["muc"][khoa] = {"loai": loai, "ket_luan": kl, "hanh_dong": hd, "ly_do": ly_do[:600],
                          "can_cu": can_cu[:600], "luc": luc, "phieu_so": int(so),
                          "sha_bao_cao": (bcs.get(loai) or {}).get("sha_bao_cao")}
    d.update({"schema": "kiem_may/phan_xu/v1", "study": study, "nguoi_phan_xu": nguoi, "luc": luc,
              "sha_bao_cao": {loai: x.get("sha_bao_cao") for loai, x in bcs.items() if not x.get("hong")},
              "ghi_chu": "Phân xử của AGENT (đối chiếu toàn văn) — không phải nhãn bác sĩ."})
    if ap_dung:
        _ghi_json(tep_phan_xu(study, goc), d)
    dem = {k: sum(1 for s in moi if d["muc"][moi[s]]["ket_luan"] == k) for k in KET_LUAN_PHAN_XU}
    return {"so_muc": len(moi), "dem": dem, "da_ghi": ap_dung, "con_lai": len(ph["so_khoa"]) - len(moi)}


# ── CLI ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _in_tinh_trang(t: Dict[str, Any]) -> None:
    if not t["do_duoc"]:
        print(f"⚪ {t['study']}: chưa có báo cáo kiểm máy API nào đọc được.")
        return
    for b in t["bao_cao"]:
        if b.get("hong"):
            print(f"⚠ {t['study']} · {b['ten']}: báo cáo {b['tep_bao_cao']} hỏng.")
            continue
        dau = {True: "🟠 CŨ", False: "🟢 còn hiệu lực", None: "⚪ chưa khẳng định"}[b["cu"]]
        tl = "chưa đo" if b["ty_le_dung"] is None else f"{b['ty_le_dung']:.0%}"
        print(
            f"{dau} · {t['study']} · {b['ten']} (lượt {b['luc']}): {b['ly_do']}. "
            f"Toàn văn đã giải quyết {b.get('giai_quyet_toan_van', 0)}; còn {b['can_duyet']} mục — đã phân xử "
            f"{b.get('da_phan_xu', 0)}, nhãn bác sĩ {b.get('nhan_bac_si', 0)}, chưa phân xử {b['chua_duyet']}; "
            f"tỷ lệ đúng {tl}."
        )


def main(argv: Optional[Sequence[str]] = None, goc: Path = REPO) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lenh", choices=("tinh-trang", "phieu", "phan-xu", "ghi", "do"))
    ap.add_argument("--study")
    ap.add_argument("--tat-ca", action="store_true", help="tinh-trang: mọi đề tài thật có kiem_may_api")
    ap.add_argument("--loi", help="ghi: NGUYÊN VĂN lời bác sĩ, vd «1-3 đúng, 4 sai, 5 không rõ»")
    ap.add_argument("--ap-dung", action="store_true", help="ghi/phan-xu: ghi thật (mặc định chạy khô)")
    ap.add_argument("--tu", help="phan-xu: tệp JSON phân xử của agent")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.study and not _STUDY.match(a.study):
        print("❌ --study chỉ nhận chữ/số/._-")
        return 3
    if a.lenh == "tinh-trang":
        if not (a.study or a.tat_ca):
            print("❌ cần --study hoặc --tat-ca")
            return 3
        tt = tinh_trang_tat_ca(goc) if a.tat_ca else [tinh_trang(a.study, goc)]
        if a.json:
            print(json.dumps(tt, ensure_ascii=False, indent=1))
        else:
            for t in tt or [{"study": "(không đề tài nào)", "do_duoc": False, "bao_cao": []}]:
                _in_tinh_trang(t)
        return ma_thoat(tt)
    if not a.study:
        print("❌ cần --study")
        return 3
    if a.lenh == "phieu":
        md, _, n = dung_phieu(a.study, goc)
        print(f"📝 Phiếu {n} mục cho bước phân xử: {md}" if n else f"🟢 Không có mục nào cần phân xử — phiếu: {md}")
        return 1 if n else 0
    if a.lenh == "phan-xu":
        if not a.tu:
            print("❌ phan-xu cần --tu <tệp.json>")
            return 3
        try:
            kq = ghi_phan_xu(a.study, _doc_json(Path(a.tu)), a.ap_dung, goc)
        except ValueError as exc:
            print(f"❌ {exc}")
            return 3
        print(f"{'✅ Đã ghi' if kq['da_ghi'] else 'CHẠY KHÔ — sẽ ghi'} phân xử {kq['so_muc']} mục "
              f"(máy đúng {kq['dem']['may_dung']} · máy sai {kq['dem']['may_sai']} · chưa đủ căn cứ "
              f"{kq['dem']['chua_du_can_cu']}); phiếu còn {kq['con_lai']} mục chưa phân xử."
              + ("" if kq["da_ghi"] else " Ghi thật: thêm --ap-dung."))
        return 0
    if a.lenh == "ghi":
        if not a.loi:
            print("❌ ghi cần --loi \"<nguyên văn bác sĩ>\"")
            return 3
        try:
            kq = ghi_nhan(a.study, a.loi, a.ap_dung, goc)
        except ValueError as exc:
            print(f"❌ {exc}")
            return 3
        print(
            f"{'✅ Đã ghi' if kq['da_ghi'] else 'CHẠY KHÔ — sẽ ghi'} {kq['so_muc']} nhãn: "
            + ", ".join(f"{k}={v}" for k, v in kq["nhan"].items())
            + ("" if kq["da_ghi"] else ". Ghi thật: thêm --ap-dung.")
        )
        return 0
    t = tinh_trang(a.study, goc)
    if a.json:
        print(json.dumps(t["do_dung"], ensure_ascii=False, indent=1))
    elif not t["do_dung"]:
        print(f"⚪ {a.study}: chưa có mục kiểm máy nào để đo.")
    else:
        for khoa, n in t["do_dung"].items():
            tl = "chưa đo" if n["ty_le_dung"] is None else f"{n['ty_le_dung']:.0%}"
            print(
                f"{khoa}: đúng {n['dung']} · sai {n['sai']} · không rõ {n['khong_ro']} · "
                f"chưa phân xử {n['chua_duyet']} ⇒ tỷ lệ đúng {tl} (nhãn: bác sĩ {n['nguon_bac_si']}, "
                f"phân xử agent {n['nguon_phan_xu']})"
            )
    return 2 if not t["do_dung"] else 0


if __name__ == "__main__":
    sys.exit(main())
