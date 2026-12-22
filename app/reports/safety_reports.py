"""Báo cáo tuần riêng: An toàn thuốc (Drug Safety) và Kháng sinh (Antibiotic Stewardship).

Nguyên tắc:
- Cảnh báo cơ quan quản lý (FDA/EMA/MHRA/WHO) có trọng số cao hơn tín hiệu FAERS.
- FAERS chỉ mô tả tín hiệu báo cáo tự phát, KHÔNG kết luận nhân quả.
- Báo cáo kháng sinh không cổ vũ lạm dụng; gắn phân loại WHO AWaRe khi áp dụng.
"""
from __future__ import annotations

import html as html_lib
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.config import settings
from app.database import session_scope
from app.models import EvidenceItem, SourceLog
from app.reports import an_toan_thuoc_ngoai_tru as loc
from app.services import run_state
from app.sources.safety_lanes import TIEN_TO_BANG
from app.utils.lien_ket_scopus import lien_ket_cong_khai
from app.utils.logging_config import get_logger

logger = get_logger(__name__)
_GIO_VN = timezone(timedelta(hours=7))
TEP_TOM_TAT = "an_toan_thuoc_tuan_moi_nhat.json"    # hòm việc và gói duyệt tuần đọc tệp này


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d")


def _ref(r: EvidenceItem) -> str:
    parts = []
    if r.doi:
        parts.append(f"DOI:{r.doi}")
    if r.pmid:
        parts.append(f"PMID:{r.pmid}")
    # 03/10/2026: KHÔNG in URL Scopus (điều khoản Elsevier; báo cáo lên repo CÔNG KHAI) — thay bằng DOI/PubMed.
    url = lien_ket_cong_khai(r.url, r.doi, r.pmid)
    if url:
        parts.append(url)
    return " ; ".join(parts) or "Không có định danh"


def _is_regulatory(r: EvidenceItem) -> bool:
    return (r.study_type or "") == "regulatory_alert" or (r.source or "") in (
        "fda", "ema", "mhra", "who")


def _md_table(headers: List[str], rows: List[List[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "| " + " | ".join("---" for _ in headers) + " |"]
    for r in rows:
        out.append("| " + " | ".join((c or "").replace("|", "/") for c in r) + " |")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Drug Safety
# --------------------------------------------------------------------------
def build_drug_safety_data(so_ngay: Optional[int] = None) -> Dict:
    """Mục MỚI trong kỳ, đã lọc về thuốc dùng ở ngoại trú (luật lọc: `an_toan_thuoc_ngoai_tru.py`).

    `regulatory` = cảnh báo chính thức về thuốc ngoại trú. Mọi mục bị loại vẫn được đếm và nêu tên."""
    from app.reports.alert_digest import get_new_items, loai_canh_bao_ngoai_thuoc
    so_ngay = so_ngay or loc.cua_so_ngay(settings.reports_dir)
    co_live = bool(run_state.recent_run_ids(days=so_ngay, mode="live"))
    nhom: Dict[str, Dict[str, Dict]] = {k: {} for k in (loc.NGOAI_TRU, loc.CHUA_RO, loc.BENH_VIEN, loc.TRON_THUOC)}
    ngoai_thuoc: Counter = Counter()
    signals: List[Dict] = []
    da_bao = loc.da_bao_truoc(settings.reports_dir / TEP_TOM_TAT)
    for r in get_new_items(days=so_ngay, chi_live=co_live):
        if r.source_type != "drug_safety" and not r.safety_signal and r.study_type != "regulatory_alert":
            continue
        if not _is_regulatory(r):
            signals.append(_row(r))
            continue
        khoa = loc.khoa_trung(r.title or "", r.url)
        if khoa in da_bao:
            continue
        nhan = loai_canh_bao_ngoai_thuoc(r)
        if nhan:
            ngoai_thuoc[nhan] += 1
            continue
        loai, can_cu = loc.phan_loai(r.title or "", r.abstract or r.safety_signal or "")
        dong = {**_row(r), "ngay": r.publication_date, "can_cu": can_cu, "thu_hoi": loc.la_thu_hoi(r.title or ""),
                "tu_bang": (r.title or "").startswith(TIEN_TO_BANG)}
        cu = nhom[loai].get(khoa)
        if cu is None or (cu["tu_bang"] and not dong["tu_bang"]):   # tiêu đề thông cáo gốc rõ hơn tiêu đề dựng từ bảng
            nhom[loai][khoa] = dong
    with session_scope() as s:
        nhat_ky = (s.query(SourceLog).filter(SourceLog.run_at >= loc.moc_ky(so_ngay), SourceLog.mode == "live").all())
        nguon = loc.trang_thai_nguon(nhat_ky)
    xep = {k: sorted(v.values(), key=lambda d: str(d["ngay"] or ""), reverse=True) for k, v in nhom.items()}
    # Một thu hồi có thể vào hai nhóm khi hai feed đặt tiêu đề khác nhau ⇒ nhóm ngoại trú thắng.
    da_co = set(nhom[loc.NGOAI_TRU])
    for k in (loc.CHUA_RO, loc.BENH_VIEN, loc.TRON_THUOC):
        xep[k] = [d for khoa, d in nhom[k].items() if khoa not in da_co]
        xep[k].sort(key=lambda d: str(d["ngay"] or ""), reverse=True)
    return {
        "khoa_da_neu": sorted({k for v in nhom.values() for k in v}), "da_bao": da_bao,
        "generated_at": datetime.now(_GIO_VN).strftime("%d/%m/%Y %H:%M (giờ Việt Nam)"),
        "so_ngay": so_ngay, "co_live": co_live, "nguon": nguon,
        "regulatory": xep[loc.NGOAI_TRU], "chua_ro": xep[loc.CHUA_RO], "benh_vien": xep[loc.BENH_VIEN],
        "tron_thuoc": xep[loc.TRON_THUOC], "ngoai_thuoc": dict(ngoai_thuoc), "signals": signals,
        "counts": {"regulatory": len(xep[loc.NGOAI_TRU]), "signals": len(signals), "chua_ro": len(xep[loc.CHUA_RO])},
    }


def _row(r: EvidenceItem) -> Dict:
    # 2026-07-11 (round 20 security review — gap missed in round 19's XSS pass):
    # escape text nguồn NGOÀI (PubMed/RSS/openFDA) trước khi vào Markdown->HTML,
    # cùng lỗ hổng/khuôn vá đã áp ở weekly_ebm.py/alert_digest.py.
    return {"title": html_lib.escape(r.title or ""),
            "source": html_lib.escape(r.journal_or_organization or r.source or ""),
            "safety_signal": html_lib.escape(r.safety_signal) if r.safety_signal else None,
            "clinical_area": html_lib.escape(r.clinical_area) if r.clinical_area else None,
            "tier": r.reliability_tier, "ref": _ref(r),
            "study_type": r.study_type}


def _ngay_vn(iso: Optional[str]) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    return f"{m[3]}/{m[2]}/{m[1]}" if m else "chưa rõ ngày"


def _cat_tu(chu: str, n: int) -> str:
    """Rút gọn ở ranh giới từ (không cắt giữa chữ)."""
    chu = re.sub(r"\s+", " ", chu or "").strip()
    return chu if len(chu) <= n else chu[:n].rsplit(" ", 1)[0].rstrip(" ,;:–-") + "…"


def _lien_ket(ref: str) -> str:
    m = re.search(r"https?://[^\s<>()\"|]+", ref or "")
    return f"[mở nguồn]({m[0]})" if m else (ref or "—")


def _bang_canh_bao(rows: List[Dict]) -> str:
    return _md_table(["Ngày công bố", "Thuốc và nội dung", "Cơ quan", "Nguồn"],
                     [[_ngay_vn(r.get("ngay")), _cat_tu(r["title"], 220), r["source"] or "", _lien_ket(r["ref"])]
                      for r in rows])


def _ke_ten(rows: List[Dict], toi_da: int = 12) -> str:
    ten = [_cat_tu(r["title"], 90) for r in rows[:toi_da]]
    return "; ".join(ten) + (f"; và {len(rows) - toi_da} mục khác" if len(rows) > toi_da else "")


def _dong_nguon(n: Dict) -> List[str]:
    if n["chua_quet"]:
        kq = "🔴 chưa quét lần nào trong kỳ"
    elif not n["doc_duoc"]:
        kq = f"🔴 KHÔNG quét được: {html_lib.escape(_cat_tu(n['loi'] or '', 90))}"
    elif not n["du"]:
        kq = f"🟡 quét được một phần (hỏng: {', '.join(n['hong'])})"
    else:
        kq = "🟢 đã quét"
    luc = n["luc"]
    if luc is not None:
        luc = (luc if luc.tzinfo else luc.replace(tzinfo=timezone.utc)).astimezone(_GIO_VN).strftime("%d/%m/%Y %H:%M")
    return [n["co_quan"], kq, luc or "—"]


def _tom_faers(signals: List[Dict]) -> List[str]:
    """Gộp đếm FAERS theo thuốc; dòng không đúng khuôn thì in nguyên tiêu đề."""
    theo_thuoc: Dict[str, Dict[str, int]] = {}
    le: List[str] = []
    for r in signals:
        m = re.match(r"FAERS signal: (.+?) – (.+?) \((\d+) reports\)$", r["title"])
        if not m:
            le.append(_cat_tu(r["title"], 120))
            continue
        d = theo_thuoc.setdefault(m[1], {})
        d[m[2].lower()] = max(int(m[3]), d.get(m[2].lower(), 0))
    return [f"{thuoc}: " + ", ".join(f"{k} ({v})" for k, v in sorted(d.items(), key=lambda x: -x[1])[:4])
            for thuoc, d in sorted(theo_thuoc.items())] + le


def render_drug_safety_md(data: Dict) -> str:
    dung, thu_hoi = [], []
    for r in data["regulatory"]:
        (thu_hoi if r.get("thu_hoi") else dung).append(r)
    chua_ro, benh_vien, tron = (data.get(k) or [] for k in ("chua_ro", "benh_vien", "tron_thuoc"))
    nguon, so_ngay = data.get("nguon") or [], data.get("so_ngay") or 7
    thieu = [n["co_quan"] for n in nguon if not n["doc_duoc"]]
    L: List[str] = ["# An toàn thuốc ngoại trú – báo cáo tuần\n",
                    f"*Tạo lúc: {data['generated_at']} · mục vào hệ trong {so_ngay} ngày qua, "
                    "chưa nêu ở báo cáo trước*\n"]
    if data.get("co_live") is False:
        L.append("> 🔴 Kỳ này KHÔNG có lượt quét thật nào: danh sách dưới là dữ liệu mẫu hoặc trống, "
                 "không dùng để kết luận.\n")
    L.append(f"**{len(dung)}** cảnh báo đổi cách dùng thuốc · "
             f"**{len(thu_hoi)}** thu hồi lô, lỗi chất lượng, hàng giả · "
             f"**{len(chua_ro)}** mục chưa phân loại được.\n")
    if thieu:
        L.append(f"> 🔴 Chưa quét được: {'; '.join(thieu)}. "
                 "Không có dòng nào từ nơi này KHÔNG có nghĩa là không có cảnh báo.\n")

    L.append("## 1. Cảnh báo chính thức về cách dùng thuốc\n")
    L.append(_bang_canh_bao(dung) if dung else "*Không có mục mới ở các nguồn đã quét được.*")
    L.append("\n## 2. Thu hồi lô, lỗi chất lượng, hàng giả\n")
    if thu_hoi:
        L.append(_bang_canh_bao(thu_hoi))
        L.append("\n*Thu hồi của FDA và MHRA là lô bán ở Mỹ và Anh: chỉ cần xử lý khi phòng khám hoặc người bệnh có "
                 "đúng "
                 "sản phẩm và số lô đó. Thu hồi của Cục Quản lý Dược áp dụng tại Việt Nam.*")
    else:
        L.append("*Không có mục mới ở các nguồn đã quét được.*")
    if chua_ro:
        L.append("\n## 3. Chưa phân loại được\n")
        L.append("*Bộ lọc không nhận ra đây là thuốc ngoại trú hay thuốc bệnh viện, nên để nguyên cho bác sĩ đọc.*\n")
        L.append(_bang_canh_bao(chua_ro))
    if nguon:
        L.append("\n## 4. Nguồn đã quét trong kỳ\n")
        L.append(_md_table(["Cơ quan", "Kết quả", "Lần quét gần nhất"], [_dong_nguon(n) for n in nguon]))
    L.append("\n## 5. Đã loại khỏi phần chính\n")
    if benh_vien:
        L.append(f"- Thuốc dùng tại bệnh viện: {len(benh_vien)} mục. {_ke_ten(benh_vien)}.")
    if tron:
        L.append(f"- Thực phẩm bổ sung trộn hoạt chất thuốc: {len(tron)} mục. {_ke_ten(tron)}.")
    for nhan, so in sorted((data.get("ngoai_thuoc") or {}).items()):
        L.append(f"- {nhan}: {so} mục.")
    if data["signals"]:
        L.append("- Báo cáo tự phát FAERS, KHÔNG kết luận nhân quả và không phải cảnh báo mới: "
                 + "; ".join(_tom_faers(data["signals"])) + ".")
    if not (benh_vien or tron or data.get("ngoai_thuoc") or data["signals"]):
        L.append("*Không có mục nào bị loại.*")
    L.append("\nFAERS là báo cáo tự phát, KHÔNG dùng để kết luận nhân quả. Báo cáo do máy lọc theo tên thuốc "
             "và dạng bào chế, "
             "không phải khuyến cáo ngừng hay đổi thuốc. Cần bác sĩ kiểm chứng.\n")
    return "\n".join(L)


# --------------------------------------------------------------------------
# Antibiotic Stewardship
# --------------------------------------------------------------------------
def build_antibiotic_data() -> Dict:
    with session_scope() as s:
        rows = s.query(EvidenceItem).filter(
            EvidenceItem.is_primary_record.is_(True)).all()
        ab = [_row(r) for r in rows if _matches_antibiotic(r)]
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "items": ab, "counts": {"items": len(ab)},
    }


def _matches_antibiotic(r: EvidenceItem) -> bool:
    # SỬA 2026-09-05 (Workflow đối kháng đa-agent, vòng 18) — module này tự
    # duy trì tuple `_ANTIBIOTIC_KW` RIÊNG, độc lập với
    # `app.services.filtering.ANTIBIOTIC_KEYWORDS` — dù chính comment tại
    # định nghĩa của list đó ("dùng CHUNG cho báo cáo + dashboard, tránh
    # trùng lặp") và app/reports/weekly_ebm.py::_is_antibiotic() đã đúng khi
    # gọi thẳng is_antibiotic_text() thay vì tự chép danh sách. Bản sao ở
    # đây KHÔNG được cập nhật theo bản vá "aware" → "aware classification"
    # (vòng 14, task filtering.py) và còn tự thêm "uti" (khớp bừa substring
    # trong "sol-uti-on", "instit-uti-onal", "sub-stit-uti-on"…), "sepsis",
    # "resistance" — hai hàm phân loại "có phải bài kháng sinh" trong CÙNG
    # dây chuyền báo cáo tuần cho ra hai câu trả lời khác nhau cho cùng một
    # bản ghi. Gọi thẳng hàm chuẩn hoá, bỏ hẳn danh sách trùng lặp.
    from app.services.filtering import is_antibiotic_text
    return is_antibiotic_text(r.title, r.abstract, " ".join(r.keywords or []),
                               r.journal_or_organization)


def render_antibiotic_md(data: Dict) -> str:
    L: List[str] = ["# Báo cáo Kháng sinh / Antibiotic Stewardship – Tuần\n",
                    f"*Tạo lúc: {data['generated_at']}*\n",
                    "> Không cổ vũ lạm dụng kháng sinh. Ưu tiên phân loại WHO AWaRe "
                    "(Access/Watch/Reserve) và thời gian điều trị ngắn nhất có hiệu quả.\n"]
    L.append(f"- Số mục liên quan kháng sinh/đề kháng: **{data['counts']['items']}**\n")
    L.append("## Cập nhật & cảnh báo kháng sinh\n")
    if data["items"]:
        L.append(_md_table(
            ["Nội dung", "Nguồn", "Mức tin cậy", "Áp dụng ngoại trú", "Truy vết"],
            [[r["title"][:60], r["source"] or "", r["tier"] or "",
              "Có" if (r["clinical_area"] in ("Nhiễm khuẩn", "Hô hấp")) else "Cân nhắc",
              r["ref"]] for r in data["items"]]))
    else:
        L.append("*Không có cập nhật kháng sinh đáng kể tuần này.*")
    L.append("\n## Nguyên tắc stewardship ngoại trú\n"
             "- Phân biệt nhiễm virus vs vi khuẩn trước khi kê.\n"
             "- Chọn nhóm Access khi phù hợp; hạn chế Watch/Reserve.\n"
             "- Đúng liều – đúng thời gian – đánh giá lại sau 48–72h.\n")
    return "\n".join(L)


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def _export(md: str, html_title: str, basename: str) -> Dict[str, Path]:
    md_path = settings.reports_dir / f"{basename}_{_stamp()}.md"
    md_path.write_text(md, encoding="utf-8")
    try:
        import markdown as md_lib
        body = md_lib.markdown(md, extensions=["tables"])
    except Exception:  # pragma: no cover
        body = "<pre>" + md.replace("<", "&lt;") + "</pre>"
    html = (f"<!doctype html><html lang='vi'><head><meta charset='utf-8'>"
            f"<title>{html_title}</title><style>body{{font-family:system-ui,Arial;"
            f"max-width:1000px;margin:2rem auto;padding:0 1rem;line-height:1.5}}"
            f"table{{border-collapse:collapse;width:100%;font-size:.9rem}}"
            f"th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left}}"
            f"th{{background:#f3f4f6}}blockquote{{background:#fff7ed;"
            f"border-left:4px solid #fb923c;padding:.5rem 1rem}}</style></head>"
            f"<body>{body}</body></html>")
    html_path = settings.reports_dir / f"{basename}_{_stamp()}.html"
    html_path.write_text(html, encoding="utf-8")
    return {"markdown": md_path, "html": html_path}


def tom_tat_may_doc(data: Dict, ten_bao_cao: str) -> Dict:
    """Bản tóm tắt cho máy: số đếm, tiêu đề mục ngoại trú, nguồn hỏng. Không mang nội dung ngoài báo cáo."""
    def gon(rows: List[Dict]) -> List[Dict]:
        return [{"ngay": r.get("ngay"), "tieu_de": html_lib.unescape(r["title"]),
                 "co_quan": html_lib.unescape(r["source"]),
                 "thu_hoi": bool(r.get("thu_hoi")), "nguon": r["ref"]} for r in rows]
    luc = datetime.now(timezone.utc)
    han = (luc - timedelta(days=2 * loc.CUA_SO_TOI_DA)).date().isoformat()
    da_bao = {k: v for k, v in data["da_bao"].items() if v >= han}
    da_bao.update({k: luc.date().isoformat() for k in data["khoa_da_neu"]})
    return {"schema": "an-toan-thuoc-tuan/1", "tao_luc": luc.isoformat(timespec="seconds"), "da_bao": da_bao,
            "bao_cao": ten_bao_cao, "so_ngay": data["so_ngay"], "co_live": data["co_live"],
            "ngoai_tru": gon(data["regulatory"]), "chua_ro": gon(data["chua_ro"]),
            "so_benh_vien": len(data["benh_vien"]), "so_tron_thuoc": len(data["tron_thuoc"]),
            "nguon_hong": [n["co_quan"] for n in data["nguon"] if not n["doc_duoc"]]}


def export_drug_safety_report() -> Dict[str, Path]:
    data = build_drug_safety_data()
    paths = _export(render_drug_safety_md(data), "An toàn thuốc ngoại trú – tuần", "Drug_Safety_Weekly")
    tep = settings.reports_dir / TEP_TOM_TAT
    tep.write_text(json.dumps(tom_tat_may_doc(data, paths["markdown"].name), ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    logger.info("Đã xuất báo cáo an toàn thuốc: %s", paths["markdown"].name)
    return paths


def export_antibiotic_report() -> Dict[str, Path]:
    data = build_antibiotic_data()
    paths = _export(render_antibiotic_md(data), "Antibiotic Stewardship Weekly",
                    "Antibiotic_Stewardship_Weekly")
    logger.info("Đã xuất báo cáo kháng sinh: %s", paths["markdown"].name)
    return paths
