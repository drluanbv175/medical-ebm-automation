"""Đầu vào LỊCH HỘI THẢO cho hàng chờ cập nhật knowledge pack (review-only).

Vì sao (12/12/2026, bác sĩ): hàng chờ `build_knowledge_pack_update_queue` chỉ ăn chứng cứ mới từ
giám sát; lịch cập nhật chứng cứ theo các buổi hội thảo chưa có đường vào hệ. Module này đọc một
tệp lịch (YAML/JSON, nằm NGOÀI git — dữ liệu ở OneDrive), KIỂM qua cổng rồi đổi thành mục hàng
chờ cùng khuôn với mục từ giám sát.

Nguyên tắc:
- Công tắc tính năng `EBM_KP_QUEUE_LICH_HOI_THAO=1` — MẶC ĐỊNH TẮT; tắt thì không thêm mục nào.
- Chỉ tạo mục chờ bác sĩ duyệt: `auto_apply=False`, `human_required=True`; không sửa dashboard,
  không sửa knowledge pack, không gọi mạng, không gọi API.
- Trạng thái dashboard (có/nối tiếp/chưa có) do MÁY ĐO trên kho EBM-Dashboards, không tin trạng
  thái khai tay; khai lệch với đo ⇒ mã lý do `trang_thai_khai_lech_do`.
- Mục đánh dấu «không làm trùng» (đã có việc khác đang làm nội dung) vẫn vào hàng chờ để theo dõi
  hạn, nhưng `next_action` ghi rõ không dựng trùng.
- Lịch là DỮ LIỆU: không thực thi gì trong tệp; chặn tệp có dấu hiệu thông tin định danh (email,
  số điện thoại) để không đưa PII vào hàng chờ.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

CO_TINH_NANG = "EBM_KP_QUEUE_LICH_HOI_THAO"
SO_NGAY_TRUOC_BUOI = 2           # hạn mặc định = xong trước buổi 2 ngày (bác sĩ 12/12/2026)
TRANG_THAI_HOP_LE = ("co", "noi_tiep", "chua_co")
TIEN_TO_DASHBOARD = "WebDashboard_EBM_VanDeCuThe_"
_MAU_NGAY_TEP = re.compile(r"_(\d{8})\.html$")
_MAU_PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)(?:\+?84|0)\d{9,10}(?!\d)")


class LichHoiThaoLoi(ValueError):
    """Tệp lịch không qua cổng kiểm — không đưa mục nào vào hàng chờ."""


def bat_lich_hoi_thao() -> bool:
    """Công tắc tính năng: chỉ bật khi biến môi trường đặt đúng «1»."""
    return os.environ.get(CO_TINH_NANG, "").strip() == "1"


def _doc_tep(duong: Path) -> dict:
    """Đọc YAML (.yaml/.yml) hoặc JSON; trả dict gốc."""
    van_ban = duong.read_text(encoding="utf-8")
    if duong.suffix.lower() in (".yaml", ".yml"):
        import yaml  # phụ thuộc sẵn có của repo (knowledge pack YAML)

        du_lieu = yaml.safe_load(van_ban)
    else:
        du_lieu = json.loads(van_ban)
    if not isinstance(du_lieu, dict):
        raise LichHoiThaoLoi("tệp lịch phải là một đối tượng có khoá «lich»")
    return du_lieu


def _ngay(gia_tri: object, truong: str, ma: str) -> date | None:
    """Đổi chuỗi YYYY-MM-DD (hoặc date của YAML) thành date; None khi để trống."""
    if gia_tri in (None, ""):
        return None
    if isinstance(gia_tri, date):
        return gia_tri
    try:
        return date.fromisoformat(str(gia_tri).strip())
    except ValueError as exc:
        raise LichHoiThaoLoi(f"{ma}: «{truong}» không phải ngày YYYY-MM-DD: {gia_tri!r}") from exc


def dashboard_moi_nhat(kho: Path, tien_to: str) -> Path | None:
    """Tìm bản dashboard MỚI NHẤT (theo hậu tố ngày) của một lát cắt trong kho, chỉ cấp gốc kho.

    Không quét thư mục con (`_archive`, `_backup_*` là bản sao lưu, không phải bản hiện hành)."""
    if not tien_to or not kho.is_dir():
        return None
    ung_vien = []
    for tep in kho.glob(f"{TIEN_TO_DASHBOARD}{tien_to}_*.html"):
        m = _MAU_NGAY_TEP.search(tep.name)
        # khớp ĐÚNG lát cắt: phần giữa tiền tố và ngày phải bằng tien_to (tránh «Than» khớp «Than_Man»)
        if m and tep.name == f"{TIEN_TO_DASHBOARD}{tien_to}_{m.group(1)}.html":
            ung_vien.append((m.group(1), tep))
    return max(ung_vien)[1] if ung_vien else None


def kiem_lich(du_lieu: dict) -> list[dict]:
    """CỔNG đầu vào: kiểm từng mục lịch; lỗi ⇒ ném LichHoiThaoLoi (không nhận một phần)."""
    lich = du_lieu.get("lich")
    if not isinstance(lich, list) or not lich:
        raise LichHoiThaoLoi("thiếu danh sách «lich» hoặc danh sách rỗng")
    if _MAU_PII.search(json.dumps(du_lieu, ensure_ascii=False, default=str)):
        raise LichHoiThaoLoi("tệp lịch có dấu hiệu thông tin định danh (email/số điện thoại) — gỡ rồi nạp lại")
    da_thay: set[str] = set()
    sach = []
    for i, muc in enumerate(lich, start=1):
        if not isinstance(muc, dict):
            raise LichHoiThaoLoi(f"mục thứ {i} không phải đối tượng")
        ma = str(muc.get("ma") or "").strip()
        if not ma:
            raise LichHoiThaoLoi(f"mục thứ {i} thiếu «ma»")
        if ma in da_thay:
            raise LichHoiThaoLoi(f"«ma» trùng: {ma}")
        da_thay.add(ma)
        chu_de = str(muc.get("chu_de") or "").strip()
        if not chu_de:
            raise LichHoiThaoLoi(f"{ma}: thiếu «chu_de»")
        khai = str(muc.get("trang_thai_khai") or "").strip()
        if khai not in TRANG_THAI_HOP_LE:
            raise LichHoiThaoLoi(f"{ma}: «trang_thai_khai» phải là một trong {TRANG_THAI_HOP_LE}, nhận {khai!r}")
        lat_cat = muc.get("lat_cat_dashboard") or []
        if isinstance(lat_cat, str):
            lat_cat = [lat_cat]
        if not all(isinstance(x, str) and x.strip() for x in lat_cat):
            raise LichHoiThaoLoi(f"{ma}: «lat_cat_dashboard» phải là danh sách chuỗi")
        ngay_buoi = _ngay(muc.get("ngay_buoi"), "ngay_buoi", ma)
        han = _ngay(muc.get("han"), "han", ma)
        if han is None and ngay_buoi is not None:
            han = ngay_buoi - timedelta(days=SO_NGAY_TRUOC_BUOI)
        sach.append({
            "ma": ma,
            "chu_de": chu_de,
            "ngay_buoi": ngay_buoi,
            "han": han,
            "trang_thai_khai": khai,
            "lat_cat_dashboard": [x.strip() for x in lat_cat],
            "khong_lam_trung": bool(muc.get("khong_lam_trung")),
            "ngay_buoi_can_kiem": bool(muc.get("ngay_buoi_can_kiem")),
            "ghi_chu": str(muc.get("ghi_chu") or "").strip(),
        })
    return sach


def do_trang_thai(muc: dict, kho: Path) -> tuple[str, list[str]]:
    """Máy đo trạng thái dashboard của mục: «noi_tiep» khi đã có bản hiện hành, ngược lại «chua_co».

    «co» và «noi_tiep» cùng nghĩa «đã có dashboard» — việc cập nhật luôn là bản nối tiếp."""
    tim_thay = []
    for tien_to in muc["lat_cat_dashboard"]:
        tep = dashboard_moi_nhat(kho, tien_to)
        if tep is not None:
            tim_thay.append(tep.name)
    return ("noi_tiep" if tim_thay else "chua_co"), tim_thay


def _uu_tien(han: date | None, hom_nay: date) -> str:
    """Ưu tiên theo số ngày còn lại tới hạn: quá hạn/≤2 ngày ⇒ high; ≤7 ngày ⇒ medium."""
    if han is None:
        return "medium"
    con = (han - hom_nay).days
    if con <= 2:
        return "high"
    if con <= 7:
        return "medium"
    return "low"


def lich_thanh_muc_hang_doi(muc_lich: Iterable[dict], kho: Path, hom_nay: date) -> list[dict]:
    """Đổi mục lịch đã qua cổng thành mục hàng chờ cùng khuôn với mục từ giám sát."""
    ra = []
    for muc in muc_lich:
        do, tep = do_trang_thai(muc, kho)
        khai_quy = "noi_tiep" if muc["trang_thai_khai"] == "co" else muc["trang_thai_khai"]
        ly_do = ["lich_hoi_thao"]
        if khai_quy != do:
            ly_do.append("trang_thai_khai_lech_do")
        if muc["han"] is None:
            ly_do.append("chua_ro_ngay_buoi")
        elif muc["han"] < hom_nay:
            ly_do.append("qua_han")
        if muc["ngay_buoi_can_kiem"]:
            ly_do.append("ngay_buoi_can_kiem")
        if muc["khong_lam_trung"]:
            ly_do.append("khong_lam_trung")
            viec = "Đã có việc khác đang làm nội dung chủ đề này — KHÔNG dựng trùng; chỉ theo dõi hạn."
        elif do == "noi_tiep":
            viec = ("Chạy `python3 ops/orchestrator.py --topic \"<chủ đề watchlist>\" --online` rồi dựng bản nối "
                    "tiếp của " + ", ".join(tep) + "; qua verify_dashboard trước khi giao.")
        else:
            viec = ("Chưa có dashboard: dựng mới theo skill cap-nhat-chung-cu-y-khoa (Evidence Workbench) và đề xuất "
                    "thêm watchlist; qua verify_dashboard trước khi giao.")
        ra.append({
            "queue_id": f"KPQ-hoi_thao-{muc['ma']}",
            "pack_id": "hoi_thao",
            "pack_label": muc["chu_de"],
            "match_score": 0,
            "priority": _uu_tien(muc["han"], hom_nay),
            "review_status": "pending_physician_review",
            "human_required": True,
            "auto_apply": False,
            "evidence_id": None,
            "title": muc["chu_de"],
            "source": "lich_hoi_thao",
            "source_type": "lich_hoi_thao",
            "ngay_buoi": muc["ngay_buoi"].isoformat() if muc["ngay_buoi"] else None,
            "han": muc["han"].isoformat() if muc["han"] else None,
            "trang_thai_khai": muc["trang_thai_khai"],
            "trang_thai_do": do,
            "dashboard_hien_hanh": tep,
            "reason_codes": ly_do,
            "source_refs": [],
            "ghi_chu": muc["ghi_chu"],
            "next_action": viec,
        })
    ra.sort(key=lambda x: (x["han"] is None, x["han"] or "", x["queue_id"]))
    return ra


def muc_tu_lich_hoi_thao(duong: Path, kho: Path, hom_nay: date | None = None) -> list[dict]:
    """Điểm vào: công tắc tắt ⇒ [] (không đọc tệp); bật ⇒ đọc + qua cổng + đổi thành mục hàng chờ."""
    if not bat_lich_hoi_thao():
        return []
    return lich_thanh_muc_hang_doi(kiem_lich(_doc_tep(Path(duong))), Path(kho), hom_nay or date.today())
