"""Đầu vào BẢNG LỌC BẢN TIN cho hàng chờ cập nhật knowledge pack (review-only).

Vì sao (12/12/2026, bác sĩ): bản tin «Cảnh báo EBM» ngày 12/12 được bác sĩ lọc tay thành phần A
(đề xuất cập nhật) và phần B (theo dõi); các mục đó phải vào hàng chờ cập nhật bằng công cụ của repo,
chỉ để duyệt. Hàng chờ `build_knowledge_pack_update_queue` chỉ ăn chứng cứ khớp gói theo TỪ KHOÁ —
bộ khớp này gắn nhãn sai (viêm phổi cộng đồng → «Tăng huyết áp», lao → «Gout»: lỗi 4 phần E của bảng
lọc), nên mục đã lọc giữ CHỦ ĐỀ do bác sĩ ghi, không đi qua `match_pack`.

Nguyên tắc:
- Công tắc tính năng `EBM_KP_QUEUE_BAN_TIN_LOC=1` — MẶC ĐỊNH TẮT; tắt thì không đọc tệp, không thêm mục.
- Chỉ nhận phần A và B. Mục phần khác (C chuyển luồng hội thảo, D bỏ) ⇒ CHẶN cả tệp, không lặng lẽ bỏ.
- Mỗi mục phải có ít nhất một định danh: PMID, DOI, URL hoặc định danh khác (vd số Drug Safety Update).
- Cùng một PMID/DOI ở hai mục ⇒ CHẶN (lỗi 3 phần E: một bài lặp hai lần trong bản tin).
- Nhãn «[CẦN KIỂM CHỨNG]» giữ NGUYÊN trong mục và gắn mã lý do `can_kiem_chung`; máy không tự gỡ.
- Tra bản ghi engine (tuỳ chọn) chỉ để gắn `evidence_id`; PMID engine tìm được cho mục chỉ có DOI ghi ở
  `pmid_engine_chua_xac_minh` — KHÔNG thay định danh bác sĩ khai, KHÔNG gỡ nhãn kiểm chứng.
- Chỉ tạo mục chờ bác sĩ duyệt: `auto_apply=False`, `human_required=True`; không sửa dashboard, không
  sửa knowledge pack, không gọi mạng, không gọi API. Chặn tệp có email/số điện thoại (không PII).
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Callable, Iterable

from app.services.lich_hoi_thao import _MAU_PII, _doc_tep

CO_TINH_NANG = "EBM_KP_QUEUE_BAN_TIN_LOC"
PHAN_HOP_LE = ("A", "B")
NHAN_KIEM_CHUNG = "CẦN KIỂM CHỨNG"
_MAU_PMID = re.compile(r"^\d{1,9}$")
_MAU_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_MAU_MA = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")

# Hàm tra engine: nhận (pmids, dois) — trả danh sách {"id", "pmid", "doi"} của bản ghi khớp.
TraEngine = Callable[[list[str], list[str]], list[dict]]


class BanTinLocLoi(ValueError):
    """Tệp bảng lọc không qua cổng kiểm — không đưa mục nào vào hàng chờ."""


def bat_ban_tin_loc() -> bool:
    """Công tắc tính năng: chỉ bật khi biến môi trường đặt đúng «1»."""
    return os.environ.get(CO_TINH_NANG, "").strip() == "1"


def _ds(gia_tri: object) -> list[str]:
    """Chuỗi hoặc danh sách ⇒ danh sách chuỗi đã cắt khoảng trắng, bỏ rỗng."""
    if gia_tri in (None, ""):
        return []
    if isinstance(gia_tri, (list, tuple)):
        return [str(x).strip() for x in gia_tri if str(x).strip()]
    return [str(gia_tri).strip()]


def kiem_bang_loc(du_lieu: dict) -> dict:
    """Cổng kiểm tệp bảng lọc; trả bản đã chuẩn hoá. Sai bất kỳ mục nào ⇒ BanTinLocLoi (không nhận một phần)."""
    if _MAU_PII.search(repr(du_lieu)):
        raise BanTinLocLoi("tệp có dấu hiệu thông tin định danh (email/số điện thoại) — gỡ trước khi nạp")
    muc_tho = du_lieu.get("muc")
    if not isinstance(muc_tho, list) or not muc_tho:
        raise BanTinLocLoi("thiếu danh sách «muc» hoặc danh sách rỗng")
    ban_tin = str(du_lieu.get("ban_tin") or "").strip()
    if not ban_tin:
        raise BanTinLocLoi("thiếu «ban_tin» (tên/ngày bản tin được lọc)")
    da_gap_ma: set[str] = set()
    da_gap_dinh_danh: dict[str, str] = {}
    sach = []
    for i, m in enumerate(muc_tho, 1):
        if not isinstance(m, dict):
            raise BanTinLocLoi(f"mục thứ {i} không phải đối tượng")
        ma = str(m.get("ma") or "").strip()
        if not _MAU_MA.match(ma):
            raise BanTinLocLoi(f"mục thứ {i}: «ma» phải là chữ thường/số/gạch nối, 2–61 ký tự: {ma!r}")
        if ma in da_gap_ma:
            raise BanTinLocLoi(f"trùng mã mục «{ma}»")
        da_gap_ma.add(ma)
        phan = str(m.get("phan") or "").strip().upper()
        if phan not in PHAN_HOP_LE:
            raise BanTinLocLoi(
                f"{ma}: chỉ nhận phần A hoặc B (phần C/D không vào hàng chờ này), gặp {phan or 'trống'!r}")
        tieu_de = str(m.get("tieu_de") or "").strip()
        chu_de = str(m.get("chu_de") or "").strip()
        if not tieu_de or not chu_de:
            raise BanTinLocLoi(f"{ma}: thiếu «tieu_de» hoặc «chu_de»")
        pmids, dois = _ds(m.get("pmid")), [d.lower() for d in _ds(m.get("doi"))]
        urls, khac = _ds(m.get("url")), _ds(m.get("dinh_danh_khac"))
        for p in pmids:
            if not _MAU_PMID.match(p):
                raise BanTinLocLoi(f"{ma}: PMID không hợp lệ {p!r}")
        for d in dois:
            if not _MAU_DOI.match(d):
                raise BanTinLocLoi(f"{ma}: DOI không hợp lệ {d!r}")
        for u in urls:
            if not u.startswith("https://"):
                raise BanTinLocLoi(f"{ma}: URL phải là https: {u!r}")
        if not (pmids or dois or urls or khac):
            raise BanTinLocLoi(f"{ma}: không có định danh nào (pmid/doi/url/dinh_danh_khac)")
        for dd in [f"PMID:{p}" for p in pmids] + [f"DOI:{d}" for d in dois]:
            if dd in da_gap_dinh_danh:
                raise BanTinLocLoi(
                    f"{ma}: {dd} đã có ở mục «{da_gap_dinh_danh[dd]}» — một bài chỉ vào hàng chờ một lần")
            da_gap_dinh_danh[dd] = ma
        sach.append({
            "ma": ma, "phan": phan, "tieu_de": tieu_de, "chu_de": chu_de,
            "pmids": pmids, "dois": dois, "urls": urls, "dinh_danh_khac": khac,
            "kiem_chung": str(m.get("kiem_chung") or "").strip(),
            "dashboard_lien_quan": str(m.get("dashboard_lien_quan") or "").strip(),
            "de_xuat": str(m.get("de_xuat") or "").strip(),
            "an_toan_thuoc": m.get("an_toan_thuoc") is True,
        })
    return {"ban_tin": ban_tin, "muc": sach}


def _can_kiem_chung(m: dict) -> bool:
    """Nhãn [CẦN KIỂM CHỨNG] ở BẤT KỲ trường chữ nào của mục ⇒ mục còn cần kiểm chứng."""
    truong = ("kiem_chung", "tieu_de", "de_xuat", "dashboard_lien_quan")
    return any(NHAN_KIEM_CHUNG in str(m.get(k) or "") for k in truong)


def _uu_tien(m: dict) -> str:
    """An toàn thuốc ⇒ high; phần A (đề xuất cập nhật) ⇒ medium; phần B (theo dõi) ⇒ low."""
    if m["an_toan_thuoc"]:
        return "high"
    return "medium" if m["phan"] == "A" else "low"


def bang_loc_thanh_muc_hang_doi(bang: dict, tra_engine: TraEngine | None = None) -> list[dict]:
    """Đổi bảng lọc đã qua cổng thành mục hàng chờ cùng khuôn với mục từ giám sát."""
    items = []
    for m in bang["muc"]:
        refs = ([f"PMID:{p}" for p in m["pmids"]] + [f"DOI:{d}" for d in m["dois"]] + m["urls"] + m["dinh_danh_khac"])
        ly_do = ["ban_tin_loc", "phan_a_de_xuat_cap_nhat" if m["phan"] == "A" else "phan_b_theo_doi"]
        if m["an_toan_thuoc"]:
            ly_do.append("an_toan_thuoc")
        if _can_kiem_chung(m):
            ly_do.append("can_kiem_chung")
        evidence_id, pmid_engine = None, []
        if tra_engine is not None and (m["pmids"] or m["dois"]):
            khop = tra_engine(m["pmids"], m["dois"])
            if khop:
                evidence_id = khop[0].get("id")
                pmid_engine = sorted({str(k["pmid"]) for k in khop if k.get("pmid")} - set(m["pmids"]))
            else:
                ly_do.append("khong_co_ban_ghi_engine")
        if pmid_engine:
            ly_do.append("engine_co_pmid_chua_xac_minh")
        items.append({
            "queue_id": f"KPQ-ban_tin-{m['ma']}",
            "pack_id": "ban_tin_loc",
            "pack_label": f"Bản tin đã lọc — {bang['ban_tin']}",
            "match_score": None,
            "priority": _uu_tien(m),
            "review_status": "pending_physician_review",
            "human_required": True,
            "auto_apply": False,
            "evidence_id": evidence_id,
            "title": m["tieu_de"],
            "source": "ban_tin_loc",
            "source_type": "physician_filtered_bulletin",
            "phan": m["phan"],
            "chu_de": m["chu_de"],
            "kiem_chung": m["kiem_chung"],
            "dashboard_lien_quan": m["dashboard_lien_quan"],
            "de_xuat": m["de_xuat"],
            "pmid_engine_chua_xac_minh": pmid_engine,
            "reason_codes": ly_do,
            "source_refs": refs,
            "next_action": (
                ("Bác sĩ duyệt đề xuất cập nhật; nếu đồng ý thì chạy dây chuyền cap-nhat-chung-cu-y-khoa "
                 "cho dashboard liên quan (qua cổng verify_dashboard) — không tự áp dụng vào lâm sàng.")
                if m["phan"] == "A" else
                "Theo dõi; không đổi dashboard khi chưa có quyết định của bác sĩ."
            ) + (" Còn nhãn [CẦN KIỂM CHỨNG] — xác minh định danh trước." if "can_kiem_chung" in ly_do else ""),
        })
    return items


def thay_muc_trung(items_goi: Iterable[dict], items_ban_tin: list[dict]) -> list[dict]:
    """Bỏ mục khớp-gói-theo-từ-khoá TRÙNG định danh với mục bản tin đã lọc (bác sĩ đã gắn chủ đề đúng).

    Không mất dấu: mã hàng chờ bị thay ghi vào `thay_muc_hang_cho` của mục bản tin."""
    theo_ref: dict[str, dict] = {}
    for it in items_ban_tin:
        for r in it["source_refs"]:
            theo_ref[r.lower()] = it
    giu = []
    for it in items_goi:
        trung = next((theo_ref[r.lower()] for r in (it.get("source_refs") or []) if r.lower() in theo_ref), None)
        if trung is None:
            giu.append(it)
            continue
        trung.setdefault("thay_muc_hang_cho", []).append(it["queue_id"])
    return giu


def muc_tu_ban_tin_loc(duong: Path, tra_engine: TraEngine | None = None) -> list[dict]:
    """Điểm vào: công tắc tắt ⇒ [] (không đọc tệp); bật ⇒ đọc + qua cổng + đổi thành mục hàng chờ."""
    if not bat_ban_tin_loc():
        return []
    try:
        du_lieu = _doc_tep(Path(duong))
    except Exception as exc:  # noqa: BLE001 — thiếu tệp, JSON/YAML hỏng, gốc không phải đối tượng: đều không qua cổng
        raise BanTinLocLoi(f"không đọc được tệp bảng lọc: {exc}") from exc
    return bang_loc_thanh_muc_hang_doi(kiem_bang_loc(du_lieu), tra_engine)
