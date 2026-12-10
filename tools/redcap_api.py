#!/usr/bin/env python3
"""Kết nối API REDCap: xuất từ điển dữ liệu, phiên bản, thông tin dự án và bản ghi đã bỏ trường định danh.

VÌ SAO (10/12/2026, YC-17 «REDCap Connector»): trước đây hệ chỉ trao đổi với REDCap qua TỆP (từ điển CSV, bản xuất CSV
do người tải tay). Công cụ này nói chuyện thẳng với API REDCap (POST `<máy chủ>/api/`, form-encoded, `format=json`)
để: (1) kéo từ điển dữ liệu của dự án trên máy chủ và ĐỐI CHIẾU với từ điển G5 của đề tài (lệch tên biến ⇒ báo, không
tự sửa); (2) kéo bản ghi vào một tệp CSV để đi tiếp qua cửa tiếp nhận sẵn có (`import_real_dataset.import_dataset` →
G5) — máy KHÔNG ghi thẳng vào `exports/`.

An toàn:
  • CHẠY KHÔ mặc định — không có `--chay` thì chỉ in sẽ gọi gì, không mở mạng.
  • Địa chỉ và token chỉ đọc từ biến môi trường `REDCAP_API_URL`, `REDCAP_API_TOKEN` (không nhận qua dòng lệnh, không
    in ra; token che chỉ còn 4 ký tự cuối). Địa chỉ phải là https (trừ localhost để thử nghiệm).
  • KHÔNG PII: trước khi xuất bản ghi, kéo từ điển và CHỈ xin các trường KHÔNG gắn cờ «Identifier?» = y; bản ghi trả về
    còn trường định danh nào ⇒ dừng, không ghi tệp.
  • Thử lại có giãn cách khi lỗi mạng/429/5xx; lỗi 4xx (token sai, không có quyền) dừng ngay, không thử lại.

Giới hạn: đơn vị CHƯA có máy chủ REDCap — mọi phép thử dùng đường truyền giả; chưa chạy với máy chủ thật. Chỉ đọc
(export), không có lệnh import/xoá bản ghi lên REDCap. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

BIEN_URL, BIEN_TOKEN = "REDCAP_API_URL", "REDCAP_API_TOKEN"
DISCLAIMER = "Cần bác sĩ kiểm chứng."

#: Ánh xạ khoá JSON của API metadata → tiêu đề cột chuẩn của từ điển dữ liệu REDCap (CSV).
COT_TU_DIEN: Tuple[Tuple[str, str], ...] = (
    ("field_name", "Variable / Field Name"),
    ("form_name", "Form Name"),
    ("section_header", "Section Header"),
    ("field_type", "Field Type"),
    ("field_label", "Field Label"),
    ("select_choices_or_calculations", "Choices, Calculations, OR Slider Labels"),
    ("field_note", "Field Note"),
    ("text_validation_type_or_show_slider_number", "Text Validation Type OR Show Slider Number"),
    ("text_validation_min", "Text Validation Min"),
    ("text_validation_max", "Text Validation Max"),
    ("identifier", "Identifier?"),
    ("branching_logic", "Branching Logic (Show field only if...)"),
    ("required_field", "Required Field?"),
    ("custom_alignment", "Custom Alignment"),
    ("question_number", "Question Number (surveys only)"),
    ("matrix_group_name", "Matrix Group Name"),
    ("matrix_ranking", "Matrix Ranking?"),
    ("field_annotation", "Field Annotation"),
)

#: Đường truyền: (url, dữ liệu form, thời gian chờ) → (mã HTTP, thân trả về). Tiêm được để thử không cần mạng.
DuongTruyen = Callable[[str, Dict[str, str], float], Tuple[int, str]]


class LoiRedcap(RuntimeError):
    """Lỗi cấu hình/kết nối/quyền — dừng và nói rõ; không bao giờ kèm token trong thông điệp."""


def che_token(token: str) -> str:
    return "****" + token[-4:] if len(token) >= 4 else "****"


def kiem_cau_hinh(url: str, token: str) -> List[str]:
    """Trả danh sách lỗi cấu hình (rỗng = hợp lệ). Không in token."""
    loi = []
    p = urllib.parse.urlparse(url or "")
    if not url:
        loi.append(f"thiếu biến môi trường {BIEN_URL}")
    elif p.scheme != "https" and p.hostname not in ("localhost", "127.0.0.1"):
        loi.append("địa chỉ REDCap phải là https (token đi kèm mỗi yêu cầu)")
    if not token:
        loi.append(f"thiếu biến môi trường {BIEN_TOKEN}")
    elif not re.fullmatch(r"[0-9A-Fa-f]{32}", token):
        loi.append("token REDCap phải gồm 32 ký tự hex")
    return loi


def _duong_truyen_that(url: str, du_lieu: Dict[str, str], cho: float) -> Tuple[int, str]:  # pragma: no cover
    yc = urllib.request.Request(url, data=urllib.parse.urlencode(du_lieu).encode(), method="POST",
                                headers={"Content-Type": "application/x-www-form-urlencoded",
                                         "Accept": "application/json"})
    try:
        with urllib.request.urlopen(yc, timeout=cho) as r:  # noqa: S310 — chỉ https/localhost (kiem_cau_hinh)
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


class KetNoiRedcap:
    """Máy khách API REDCap chỉ-đọc. `duong_truyen`, `ngu` tiêm được cho phép thử."""

    def __init__(self, url: str, token: str, duong_truyen: Optional[DuongTruyen] = None, so_lan_thu: int = 3,
                 gian_cach: float = 1.0, cho: float = 60.0, ngu: Callable[[float], None] = time.sleep) -> None:
        loi = kiem_cau_hinh(url, token)
        if loi:
            raise LoiRedcap("; ".join(loi))
        self.url = url.rstrip("/") + ("" if url.rstrip("/").endswith("/api") else "/api") + "/"
        self._token = token
        self._dt = duong_truyen or _duong_truyen_that
        self.so_lan_thu, self.gian_cach, self.cho, self._ngu = so_lan_thu, gian_cach, cho, ngu

    def _goi(self, noi_dung: Dict[str, str]) -> Any:
        du_lieu = {"token": self._token, "format": "json", "returnFormat": "json", **noi_dung}
        loi_cuoi = ""
        for lan in range(1, self.so_lan_thu + 1):
            try:
                ma, than = self._dt(self.url, du_lieu, self.cho)
            except (urllib.error.URLError, OSError, TimeoutError) as exc:
                ma, than, loi_cuoi = 0, "", f"lỗi mạng: {type(exc).__name__}"
            if ma == 200:
                try:
                    return json.loads(than)
                except json.JSONDecodeError as exc:
                    raise LoiRedcap(f"REDCap trả nội dung không phải JSON ({noi_dung.get('content')})") from exc
            if 400 <= ma < 500 and ma != 429:
                raise LoiRedcap(f"REDCap từ chối ({ma}) khi xuất «{noi_dung.get('content')}» — kiểm quyền API của "
                                f"token {che_token(self._token)}; không thử lại")
            loi_cuoi = loi_cuoi if ma == 0 else f"HTTP {ma}"
            if lan < self.so_lan_thu:
                self._ngu(self.gian_cach * (2 ** (lan - 1)))
        raise LoiRedcap(f"REDCap không trả lời sau {self.so_lan_thu} lần ({loi_cuoi})")

    def xuat_phien_ban(self) -> str:
        kq = self._goi({"content": "version"})
        return str(kq.get("version", kq)) if isinstance(kq, dict) else str(kq)

    def thong_tin_du_an(self) -> Dict[str, Any]:
        return self._goi({"content": "project"})

    def xuat_tu_dien(self) -> List[Dict[str, str]]:
        kq = self._goi({"content": "metadata"})
        if not isinstance(kq, list):
            raise LoiRedcap("metadata REDCap không phải danh sách trường")
        return kq

    def xuat_ban_ghi(self, tu_dien: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """Chỉ xin các trường KHÔNG định danh; trả {ban_ghi, truong, bo_dinh_danh}. Còn trường định danh ⇒ lỗi."""
        tu_dien = tu_dien if tu_dien is not None else self.xuat_tu_dien()
        dinh_danh = sorted(t["field_name"] for t in tu_dien if (t.get("identifier") or "").strip().lower() == "y")
        truong = [t["field_name"] for t in tu_dien
                  if t["field_name"] not in dinh_danh and t.get("field_type") != "descriptive"]
        noi_dung = {"content": "record", "type": "flat", "rawOrLabel": "raw", "exportDataAccessGroups": "false"}
        for i, ten in enumerate(truong):
            noi_dung[f"fields[{i}]"] = ten
        ban_ghi = self._goi(noi_dung)
        if not isinstance(ban_ghi, list):
            raise LoiRedcap("bản ghi REDCap không phải danh sách")
        lot = sorted({k for r in ban_ghi for k in r if k in dinh_danh})
        if lot:
            raise LoiRedcap(f"bản ghi trả về còn {len(lot)} trường định danh — dừng, không ghi tệp")
        return {"ban_ghi": ban_ghi, "truong": truong, "bo_dinh_danh": dinh_danh}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# CHUYỂN ĐỔI + ĐỐI CHIẾU
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def tu_dien_sang_csv(tu_dien: Sequence[Dict[str, str]]) -> str:
    """Metadata JSON → CSV từ điển dữ liệu chuẩn REDCap (đúng tiêu đề cột G5 đọc)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow([c for _, c in COT_TU_DIEN])
    for t in tu_dien:
        w.writerow([t.get(k, "") or "" for k, _ in COT_TU_DIEN])
    return buf.getvalue()


def ten_bien_cuc_bo(tep: Path) -> List[str]:
    with open(tep, encoding="utf-8-sig", newline="") as f:
        doc = csv.DictReader(f)
        cot = next((c for c in (doc.fieldnames or []) if c.strip().lower().startswith("variable / field name")), None)
        if cot is None:
            raise LoiRedcap(f"«{tep.name}» không có cột «Variable / Field Name»")
        return [r[cot].strip() for r in doc if (r.get(cot) or "").strip()]


def doi_chieu(tu_dien_may_chu: Sequence[Dict[str, str]], ten_cuc_bo: Sequence[str]) -> Dict[str, Any]:
    may_chu = [t["field_name"] for t in tu_dien_may_chu]
    thieu = [x for x in ten_cuc_bo if x not in set(may_chu)]
    thua = [x for x in may_chu if x not in set(ten_cuc_bo)]
    return {"khop": not thieu and not thua, "thieu_tren_may_chu": thieu, "chi_co_tren_may_chu": thua,
            "so_bien": {"may_chu": len(may_chu), "cuc_bo": len(ten_cuc_bo)}}


def ghi_ban_ghi_csv(ban_ghi: Sequence[Dict[str, Any]], truong: Sequence[str], tep: Path) -> int:
    cot = list(dict.fromkeys(list(truong) + [k for r in ban_ghi for k in r]))
    with open(tep, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in ban_ghi:
            w.writerow(r)
    return len(ban_ghi)


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# CLI
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
KE_HOACH = {
    "kiem": ["version", "project"],
    "tu-dien": ["metadata"],
    "ban-ghi": ["metadata", "record (chỉ trường không định danh)"],
}


def main(argv: Optional[Sequence[str]] = None, duong_truyen: Optional[DuongTruyen] = None,
         moi_truong: Optional[Dict[str, str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="API REDCap chỉ-đọc (chạy khô mặc định).")
    ap.add_argument("lenh", choices=sorted(KE_HOACH))
    ap.add_argument("--chay", action="store_true", help="gọi máy chủ thật (mặc định chỉ in kế hoạch)")
    ap.add_argument("--doi-chieu", type=Path, help="từ điển G5 cục bộ (CSV) để so tên biến")
    ap.add_argument("--ra", type=Path, help="tệp ghi: từ điển CSV (tu-dien) hoặc bản ghi CSV (ban-ghi)")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    mt = moi_truong if moi_truong is not None else os.environ
    url, token = mt.get(BIEN_URL, ""), mt.get(BIEN_TOKEN, "")
    if a.lenh == "ban-ghi" and not a.ra:
        print("ban-ghi cần --ra <tệp CSV> (máy không ghi thẳng vào exports/)", file=sys.stderr)
        return 3
    if not a.chay:
        loi = kiem_cau_hinh(url, token)
        print(f"CHẠY KHÔ — sẽ xuất: {', '.join(KE_HOACH[a.lenh])} từ "
              f"{urllib.parse.urlparse(url).hostname or '(chưa cấu hình)'}; thêm --chay để gọi thật.")
        for x in loi:
            print(f"  🟡 {x}")
        print(DISCLAIMER)
        return 0
    try:
        kn = KetNoiRedcap(url, token, duong_truyen=duong_truyen)
        if a.lenh == "kiem":
            kq: Dict[str, Any] = {"phien_ban": kn.xuat_phien_ban(), "du_an": kn.thong_tin_du_an().get("project_title")}
            print(json.dumps(kq, ensure_ascii=False) if a.json else
                  f"🟢 REDCap {kq['phien_ban']} · dự án «{kq['du_an']}»\n{DISCLAIMER}")
            return 0
        tu_dien = kn.xuat_tu_dien()
        ma = 0
        if a.doi_chieu:
            dc = doi_chieu(tu_dien, ten_bien_cuc_bo(a.doi_chieu))
            ma = 0 if dc["khop"] else 1
            print(("🟢" if dc["khop"] else "🔴") + f" đối chiếu từ điển: máy chủ {dc['so_bien']['may_chu']} biến · "
                  f"G5 {dc['so_bien']['cuc_bo']} biến · thiếu trên máy chủ {len(dc['thieu_tren_may_chu'])} · "
                  f"chỉ có trên máy chủ {len(dc['chi_co_tren_may_chu'])}")
        if a.lenh == "tu-dien":
            if a.ra:
                a.ra.write_text(tu_dien_sang_csv(tu_dien), encoding="utf-8", newline="\n")
                print(f"đã ghi từ điển {len(tu_dien)} trường → {a.ra.name}")
        else:
            x = kn.xuat_ban_ghi(tu_dien)
            n = ghi_ban_ghi_csv(x["ban_ghi"], x["truong"], a.ra)
            print(f"đã ghi {n} bản ghi ({len(x['truong'])} trường; bỏ {len(x['bo_dinh_danh'])} trường định danh) → "
                  f"{a.ra.name}; bước sau: cửa tiếp nhận G5 (import_real_dataset)")
        print(DISCLAIMER)
        return ma
    except LoiRedcap as exc:
        print(f"🔴 {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
