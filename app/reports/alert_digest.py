"""Bản tin CẢNH BÁO "Mới tuần này" – chỉ gồm tài liệu LẦN ĐẦU xuất hiện gần đây.

Khác báo cáo EBM tuần (tổng hợp toàn bộ kho), bản tin này tập trung CÁI MỚI:
- Guideline/khuyến cáo mới hoặc cập nhật.
- Cảnh báo an toàn thuốc CHÍNH THỨC mới (cơ quan quản lý) – ưu tiên cao nhất.
- Mục actionable mới (đáng cân nhắc thay đổi thực hành).
- Mục mới cần đọc toàn văn.
Mỗi BÀI xuất hiện MỘT lần ở MỘT mục (CAPA-20261212-01): bản ghi trùng PMID/DOI được gộp trước khi
dựng; thu hồi thực phẩm/thiết bị/thú y tách khỏi mục an toàn thuốc sang mục riêng (vẫn liệt kê).
Nếu không có gì mới -> nói rõ "Không có cập nhật mới", KHÔNG bịa nội dung.
"""
from __future__ import annotations

import html as html_lib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sqlalchemy import or_

from app.config import settings
from app.database import session_scope
from app.models import EvidenceItem
from app.services import run_state
from app.services.filtering import la_ly_do_eoc, la_ly_do_rut_bai
from app.services.nhan_chu_de import nhan_chu_de_hien_thi
from app.sources.rss_feed import NHAN_CANH_BAO
from app.utils.lien_ket_scopus import lien_ket_cong_khai
from app.utils.logging_config import get_logger

logger = get_logger(__name__)


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d")


def _ref(r: EvidenceItem) -> str:
    parts = []
    if r.doi:
        parts.append(f"DOI:{r.doi}")
    if r.pmid:
        parts.append(f"PMID:{r.pmid}")
    if r.nct_id:
        parts.append(r.nct_id)
    # 03/10/2026: KHÔNG in URL Scopus (điều khoản Elsevier; báo cáo lên repo CÔNG KHAI) — thay bằng DOI/PubMed.
    url = lien_ket_cong_khai(r.url, r.doi, r.pmid)
    if url:
        parts.append(url)
    return " ; ".join(parts) or "—"


def _is_regulatory(r: EvidenceItem) -> bool:
    """True nếu đây là cảnh báo CHÍNH THỨC của cơ quan quản lý (FDA/EMA/MHRA/WHO) — KHÁC tín
    hiệu FAERS chưa xác minh (source="openfda", spontaneous report, xem app/sources/openfda.py).

    SỬA 2026-09-05 (Workflow đối kháng đa-agent, task #80, HIGH) — bản gốc:
        (A == B) or (C in D and E)   # ưu tiên toán tử `and` trước `or` trong Python
    với D = ("fda", "ema", "mhra", "who", "openfda") và E = bool(r.safety_signal). Mọi bản ghi
    nguồn openFDA (app/sources/openfda.py::search()) LUÔN có source="openfda" VÀ LUÔN có
    safety_signal được điền (`f"{count} báo cáo phản ứng..."`) — nên `C in D and E` luôn ĐÚNG
    cho MỌI bản ghi openFDA, bất kể đó chỉ là một tín hiệu FAERS tự phát CHƯA xác minh. Hậu quả:
    mọi tín hiệu FAERS bị thăng cấp thành "cảnh báo cơ quan quản lý CHÍNH THỨC – ưu tiên cao
    nhất" trong bản tin — ngược hẳn nguyên tắc chính module tự khai ở dòng 5 và ở
    `app/integrations/drug_interactions.py`: "FAERS là báo cáo tự phát... KHÔNG suy luận quan hệ
    nhân quả".

    Đã đối chiếu với hàm sinh đôi cùng chức năng `app/reports/safety_reports.py::_is_regulatory()`
    (cùng nguyên tắc phân biệt FAERS/regulatory ở docstring đầu file đó) — hàm đó KHÔNG có
    "openfda" trong tuple và KHÔNG có mệnh đề `and bool(r.safety_signal)`. Sửa theo đúng hàm đó:
    bỏ "openfda" khỏi tuple nguồn quy phạm, bỏ mệnh đề an toàn_signal thừa gây sai độ ưu tiên.
    """
    return (r.study_type or "") == "regulatory_alert" or (r.source or "") in (
        "fda", "ema", "mhra", "who")


# ---------------------------------------------------------------------------
# CAPA-20261212-01 hướng (3): thu hồi NGOÀI THUỐC không thuộc mục an toàn thuốc ngoại trú
# ---------------------------------------------------------------------------
# Bản tin 12/12/2026: mục «Cảnh báo an toàn thuốc CHÍNH THỨC» có 16 mục, chỉ 2 là thuốc người — còn
# lại là thu hồi bánh, ngũ cốc, giường điện, máy thở áp lực dương, thuốc thú y. Bộ phân loại lúc nạp
# (`app/sources/rss_feed.py::phan_loai_canh_bao`) ĐÃ gắn nhãn thiết bị/thực phẩm vào clinical_area,
# nhưng bản tin không đọc nhãn đó. Nguyên tắc an toàn giữ nguyên của bộ phân loại: KHÔNG chắc thì là
# thuốc — chỉ tách khi nhãn lưu là thiết bị/thực phẩm/thú y/mỹ phẩm, hoặc tiêu đề nói RÕ là sản phẩm thú y.
NHAN_THU_Y = NHAN_CANH_BAO["thu_y"]
_NHAN_NGOAI_THUOC = frozenset(nhan for khoa, nhan in NHAN_CANH_BAO.items() if khoa != "thuoc")
_THU_Y = re.compile(r"\b(veterinary|canine|feline|equine|bovine|porcine|"
                    r"for (dogs|cats|horses|pets)|pet (food|treats?))\b", re.I)


def loai_canh_bao_ngoai_thuoc(r: EvidenceItem) -> Optional[str]:
    """Nhãn ngoài-thuốc (thú y / thiết bị / thực phẩm) của một cảnh báo; None = thuốc người."""
    if _THU_Y.search(r.title or ""):
        return NHAN_THU_Y
    if (r.clinical_area or "") in _NHAN_NGOAI_THUOC:
        return r.clinical_area
    return None


# ---------------------------------------------------------------------------
# CAPA-20261212-01 hướng (2): khử trùng theo PMID/DOI trước khi dựng bản tin
# ---------------------------------------------------------------------------
# Bản tin 12/12/2026 in PMID 43144860 bốn lần: hai bản ghi chính (feed Europe PMC + PubMed) của cùng
# một bài, mỗi bản lại nằm ở cả mục guideline lẫn actionable. Khoá gộp: PMID, DOI chuẩn hoá — hai
# bản ghi chung BẤT KỲ khoá nào là một bài (gộp bắc cầu). Đại diện ưu tiên tín hiệu an toàn: bản bị
# rút > bản có Expression of Concern > bản actionable > bản đầu tiên (điểm thay đổi thực hành cao
# nhất, theo thứ tự của get_new_items) — gộp không bao giờ làm mất nhãn rút bài.
_TIEN_TO_DOI = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/",
                "doi:")


def _chuan_hoa_doi(doi: Optional[str]) -> str:
    d = (doi or "").strip().lower()
    for tien_to in _TIEN_TO_DOI:
        if d.startswith(tien_to):
            d = d[len(tien_to):]
    return d.strip()


def _khoa_dinh_danh(r: EvidenceItem) -> List[str]:
    khoa = []
    pmid = (r.pmid or "").strip()
    if pmid:
        khoa.append("pmid:" + pmid)
    doi = _chuan_hoa_doi(r.doi)
    if doi:
        khoa.append("doi:" + doi)
    return khoa


def _la_bai_rut(r: EvidenceItem) -> bool:
    return r.classification == "excluded" and la_ly_do_rut_bai(r.reason_for_exclusion)


def khu_trung_theo_dinh_danh(items: List[EvidenceItem]) -> Tuple[List[EvidenceItem], int]:
    """Gộp bản ghi cùng PMID/DOI; trả (đại diện theo thứ tự gốc, số bản ghi đã gộp bỏ)."""
    cha = list(range(len(items)))

    def goc(i: int) -> int:
        while cha[i] != i:
            cha[i] = cha[cha[i]]
            i = cha[i]
        return i

    chu_cua_khoa: Dict[str, int] = {}
    for i, r in enumerate(items):
        for k in _khoa_dinh_danh(r):
            if k in chu_cua_khoa:
                a, b = goc(i), goc(chu_cua_khoa[k])
                if a != b:
                    cha[max(a, b)] = min(a, b)
            else:
                chu_cua_khoa[k] = i
    nhom: Dict[int, List[int]] = {}
    for i in range(len(items)):
        nhom.setdefault(goc(i), []).append(i)

    def uu_tien(i: int):
        r = items[i]
        return (not _la_bai_rut(r), not la_ly_do_eoc(r.reason_for_exclusion), not r.is_actionable, i)

    dai_dien = sorted(min(ds, key=uu_tien) for ds in nhom.values())
    return [items[i] for i in dai_dien], len(items) - len(dai_dien)


def get_new_items(days: int = 7, chi_live: bool = False) -> List[EvidenceItem]:
    """Bản ghi CHÍNH lần đầu xuất hiện trong `days` ngày (theo first_seen_run_id).

    chi_live=True (đường GỬI cảnh báo — vá 26/09/2026, synthesis #6): chỉ mục do lượt
    mode=="live" đưa vào kho, VÀ cờ is_mock khác True (phòng thủ nhiều lớp). Lọc is_mock
    MỘT MÌNH không đủ: mục mock của RSS cũ trong DB mang is_mock=0. chi_live=False (hiển
    thị): giữ mọi mục, `build_alert_data` gắn nhãn DEMO cho mục của lượt mock."""
    run_ids = run_state.recent_run_ids(days=days, mode="live" if chi_live else None)
    if not run_ids:
        return []
    with session_scope() as s:
        q = (s.query(EvidenceItem)
             .filter(EvidenceItem.is_primary_record.is_(True))
             .filter(EvidenceItem.first_seen_run_id.in_(run_ids)))
        if chi_live:
            q = q.filter(or_(EvidenceItem.is_mock.is_(None), EvidenceItem.is_mock.is_(False)))
        return q.order_by(EvidenceItem.practice_change_score.desc().nullslast()).all()


def _mo_ta_che_do(modes: List[str], mac_dinh: str) -> str:
    """Dòng «Chế độ» theo các lượt ĐÃ GÓP mục (không theo lượt 'ok' mới nhất)."""
    tap = {m or "?" for m in modes}
    if not tap:
        return mac_dinh
    if tap == {"live"}:
        return "live"
    if "live" in tap:
        return "live + mock (DEMO)"
    return "mock (DEMO)"


def build_alert_data(days: int = 7, chi_live: bool = False) -> Dict:
    """Xếp mục mới vào các nhóm RỜI NHAU (CAPA-20261212-01): mỗi bài một lần, ở nhóm đầu tiên nó
    thuộc theo thứ tự rút bài → cảnh báo chính thức (thuốc / ngoài thuốc) → guideline → actionable
    → tín hiệu FAERS → cần toàn văn. Guideline actionable ở lại mục guideline, mang dấu ✅."""
    items_goc = get_new_items(days=days, chi_live=chi_live)
    mode_theo_luot = run_state.run_modes({r.first_seen_run_id for r in items_goc})
    items, n_trung_gop = khu_trung_theo_dinh_danh(items_goc)
    # Mục DEMO = lượt đưa vào không phải live (kể cả không rõ lượt) HOẶC cờ is_mock.
    demo_ids = {r.id for r in items
                if r.is_mock or mode_theo_luot.get(r.first_seen_run_id) != "live"}
    guidelines, regulatory, actionable, need_ft, drug_signals = [], [], [], [], []
    ngoai_thuoc: List[EvidenceItem] = []
    retracted: List[EvidenceItem] = []
    for r in items:
        # Vá 26/09/2026 (synthesis #4): bài ĐÃ BỊ RÚT không bao giờ vào danh sách guideline/
        # actionable/cảnh báo — liệt kê ở mục đỏ riêng, không xoá im lặng.
        if _la_bai_rut(r):
            retracted.append(r)
            continue
        if r.source_type == "drug_safety" or r.safety_signal:
            if _is_regulatory(r):
                (ngoai_thuoc if loai_canh_bao_ngoai_thuoc(r) else regulatory).append(r)
                continue
            if not r.is_actionable:
                drug_signals.append(r)
                continue
        elif r.study_type == "guideline" and r.classification != "excluded":
            guidelines.append(r)
            continue
        if r.is_actionable:
            actionable.append(r)
        elif r.classification == "need_full_text":
            need_ft.append(r)

    last = run_state.last_live_ok_run() if chi_live else run_state.last_finished_run()
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "days": days,
        "since_date": last.since_date if last else None,
        "run_mode": _mo_ta_che_do([mode_theo_luot.get(r.first_seen_run_id, "") for r in items],
                                  last.mode if last else "—"),
        "total_new": len(items),
        "n_trung_gop": n_trung_gop,
        "guidelines": guidelines, "regulatory": regulatory,
        "ngoai_thuoc": ngoai_thuoc,
        "actionable": actionable, "need_full_text": need_ft,
        "drug_signals": drug_signals,
        "retracted": retracted,
        "chi_live": chi_live,
        "demo_ids": demo_ids, "n_demo": len(demo_ids),
    }


_NHAN_DEMO = "🧪 [DEMO — dữ liệu mẫu, KHÔNG phải tin thật] "


_DAU_ACTIONABLE = "✅ "


def _nhan_hien_thi(r: EvidenceItem) -> str:
    """Nhãn chủ đề để in: cảnh báo ngoài thuốc in loại của nó; bài in nhãn theo tiêu đề khi nhãn
    truy vấn lệch hẳn nội dung (nói rõ nhãn gốc — không đổi im lặng)."""
    if _is_regulatory(r):
        loai = loai_canh_bao_ngoai_thuoc(r)
        if loai:
            return f" _({html_lib.escape(loai)})_"
    nhan, goc = nhan_chu_de_hien_thi(r.clinical_area, r.title or "")
    if not nhan:
        return ""
    if goc:
        return (f" _({html_lib.escape(nhan)} — theo tiêu đề; nhãn truy vấn gốc: "
                f"{html_lib.escape(goc)})_")
    return f" _({html_lib.escape(nhan)})_"


def _bullets(rows: List[EvidenceItem], demo_ids=frozenset(), danh_dau_actionable: bool = False) -> List[str]:
    # 2026-07-11: escape text nguồn NGOÀI (PubMed/RSS/openFDA) trước khi vào Markdown->HTML
    # — chặn XSS nếu title/safety_signal chứa thẻ HTML/script.
    out = []
    for r in rows:
        title = html_lib.escape(r.title or "")
        safety_signal = html_lib.escape(r.safety_signal) if r.safety_signal else ""
        area = _nhan_hien_thi(r)
        nhan = _NHAN_DEMO if r.id in demo_ids else ""
        if danh_dau_actionable and r.is_actionable:
            nhan += _DAU_ACTIONABLE
        if la_ly_do_eoc(r.reason_for_exclusion):
            nhan += "🟠 [Có Expression of Concern] "
        out.append(f"- {nhan}**{title[:110]}**{area}\n"
                   f"  - Mức: {r.operational_evidence_level or '—'} | Tier {r.reliability_tier or '—'}"
                   f"{' | ⚠️ ' + safety_signal[:80] if safety_signal else ''}\n"
                   f"  - Nguồn: {_ref(r)}")
    return out


def render_alert_markdown(data: Dict) -> str:
    L: List[str] = [f"# 🔔 Cảnh báo EBM – Mới trong {data['days']} ngày qua\n",
                    f"*Tạo lúc: {data['generated_at']} | Chế độ: {data['run_mode']}"
                    + (f" | Lấy bài từ: {data['since_date']}" if data['since_date'] else "")
                    + "*\n"]

    if data["total_new"] == 0:
        L.append("> ✅ **Không có cập nhật mới** trong kỳ này. "
                 "Không có nội dung để cảnh báo (hệ thống không bịa tin).\n")
        return "\n".join(L)

    L.append(f"> Tổng **{data['total_new']}** tài liệu mới. Mục dưới đây CHỈ gồm cái mới "
             "lần đầu xuất hiện; không lặp lại kho cũ. Mỗi bài xuất hiện MỘT lần, ở một mục.\n")
    if data.get("n_trung_gop"):
        L.append(f"> 🔁 Đã gộp **{data['n_trung_gop']}** bản ghi trùng PMID/DOI (cùng một bài từ nhiều "
                 "nguồn) — giữ bản mang tín hiệu an toàn (rút bài/EoC) nếu có.\n")
    demo_ids = data.get("demo_ids") or frozenset()
    if demo_ids:
        L.append(f"> 🧪 **{len(demo_ids)} mục là DỮ LIỆU MẪU (DEMO — do lượt chạy mock đưa vào)**: "
                 "chỉ để xem thử giao diện, KHÔNG phải tin thật, KHÔNG bao giờ được gửi "
                 "email/webhook. Các mục này mang nhãn 🧪 [DEMO] bên dưới.\n")

    retracted = data.get("retracted") or []
    if retracted:
        L.append(f"## ⛔ Bài đã bị rút — KHÔNG dùng ({len(retracted)})\n")
        L.append("> Nguồn (PubMed/Europe PMC) gắn nhãn rút bài cho các mục dưới đây: đã LOẠI khỏi "
                 "guideline/actionable/cảnh báo và không đưa sang EBM_MASTER. Liệt kê để bác sĩ "
                 "biết, KHÔNG dùng lâm sàng.\n")
        out_rut = []
        for dong, r in zip(_bullets(retracted, demo_ids), retracted):
            ly_do = html_lib.escape(r.reason_for_exclusion or "")
            out_rut.append(f"{dong}\n  - Lý do: {ly_do[:220]}")
        L.append("\n".join(out_rut))
        L.append("")

    L.append(f"## ⛑️ Cảnh báo an toàn thuốc CHÍNH THỨC mới ({len(data['regulatory'])})\n")
    L.append("\n".join(_bullets(data["regulatory"], demo_ids)) if data["regulatory"]
             else "*Không có cảnh báo cơ quan quản lý mới.*")
    L.append("")

    ngoai_thuoc = data.get("ngoai_thuoc") or []
    if ngoai_thuoc:
        L.append(f"## 🧺 Thu hồi NGOÀI THUỐC — thực phẩm · thiết bị · thú y ({len(ngoai_thuoc)})\n")
        L.append("> Thông báo chính thức của cơ quan quản lý nhưng KHÔNG phải cảnh báo an toàn thuốc ngoại "
                 "trú — tách khỏi mục ⛑️ để cảnh báo thuốc thật không bị chìm. Liệt kê đủ, không lọc bỏ.\n")
        L.append("\n".join(_bullets(ngoai_thuoc, demo_ids)))
        L.append("")

    L.append(f"## 📌 Guideline mới / cập nhật ({len(data['guidelines'])})\n")
    if any(r.is_actionable for r in data["guidelines"]):
        L.append(f"> {_DAU_ACTIONABLE}= guideline đáng cân nhắc thay đổi thực hành (không lặp lại ở mục ✅ "
                 "bên dưới).\n")
    L.append("\n".join(_bullets(data["guidelines"], demo_ids, danh_dau_actionable=True))
             if data["guidelines"] else "*Không có guideline mới.*")
    L.append("")

    L.append(f"## ✅ Đáng cân nhắc thay đổi thực hành – MỚI, ngoài guideline/cảnh báo ở trên "
             f"({len(data['actionable'])})\n")
    L.append("\n".join(_bullets(data["actionable"], demo_ids)) if data["actionable"]
             else "*Chưa có mục actionable mới.*")
    L.append("")

    L.append(f"## 📖 Mới – cần đọc toàn văn trước khi áp dụng ({len(data['need_full_text'])})\n")
    L.append("\n".join(_bullets(data["need_full_text"], demo_ids)) if data["need_full_text"]
             else "*Không có.*")
    L.append("")

    if data["drug_signals"]:
        L.append(f"## 🧪 Tín hiệu an toàn thuốc mới (FAERS – KHÔNG kết luận nhân quả) "
                 f"({len(data['drug_signals'])})\n")
        L.append("\n".join(_bullets(data["drug_signals"], demo_ids)))
        L.append("")
    return "\n".join(L)


# HV-05 (kiểm toàn diện 02/10/2026): email cảnh báo là bản DUMP 162 KB / 379 mục — bác sĩ khó thấy vài cảnh báo thuốc
# thật chìm giữa hàng trăm mục. Thân email nay là BẢN TIN NGẮN; bản đầy đủ (render_alert_markdown) đi kèm dạng TỆP
# ĐÍNH KÈM. Không mục nào bị LỌC BỎ: phần vượt trần mỗi nhóm chỉ chuyển sang tệp đính kèm, kèm dòng «+N mục nữa». Cảnh
# báo an toàn thuốc chính thức và bài bị rút đứng TRƯỚC guideline/actionable, trần riêng cao hơn.
TRAN_BAN_TIN_NGAN = {"retracted": 5, "regulatory": 8, "guidelines": 5, "actionable": 5}


def _dong_ngan(r: EvidenceItem, demo_ids, danh_dau_actionable: bool = False) -> str:
    nhan = _NHAN_DEMO if r.id in demo_ids else ""
    if danh_dau_actionable and r.is_actionable:
        nhan += _DAU_ACTIONABLE
    ref = f"PMID {r.pmid}" if r.pmid else (f"DOI {r.doi}" if r.doi else (lien_ket_cong_khai(r.url) or "—"))
    return f"- {nhan}{html_lib.escape((r.title or '')[:120])} — {html_lib.escape(ref)}"


def render_alert_short(data: Dict, ten_tep_day_du: str = "") -> str:
    """Bản tin NGẮN cho thân email/webhook (HV-05). Mỗi nhóm có trần `TRAN_BAN_TIN_NGAN`; phần còn lại
    nằm trong tệp đính kèm — nói rõ số lượng, không cắt im lặng."""
    L: List[str] = [f"🔔 Cảnh báo EBM — {data['days']} ngày qua · {data['total_new']} tài liệu mới",
                    f"Tạo lúc: {data['generated_at']} | Chế độ: {data['run_mode']}"]
    if data["total_new"] == 0:
        L.append("✅ Không có cập nhật mới (hệ thống không bịa tin).")
        return "\n".join(L)
    demo_ids = data.get("demo_ids") or frozenset()
    for khoa, tieu_de in (("retracted", "⛔ BÀI ĐÃ BỊ RÚT — KHÔNG dùng"),
                          ("regulatory", "⛑️ Cảnh báo an toàn thuốc CHÍNH THỨC"),
                          ("guidelines", "📌 Guideline mới"),
                          ("actionable", "✅ Đáng cân nhắc thay đổi thực hành")):
        ds = data.get(khoa) or []
        if not ds:
            continue
        tran = TRAN_BAN_TIN_NGAN[khoa]
        L.append(f"\n{tieu_de} ({len(ds)})")
        L += [_dong_ngan(r, demo_ids, danh_dau_actionable=(khoa == "guidelines")) for r in ds[:tran]]
        if len(ds) > tran:
            L.append(f"  … +{len(ds) - tran} mục nữa trong tệp đính kèm")
    n_ngoai = len(data.get("ngoai_thuoc") or [])
    if n_ngoai:
        L.append(f"\n(+{n_ngoai} thu hồi ngoài thuốc — thực phẩm/thiết bị/thú y — KHÔNG tính là cảnh báo "
                 "an toàn thuốc; chỉ có trong tệp đính kèm)")
    con_lai = len(data.get("need_full_text") or []) + len(data.get("drug_signals") or [])
    if con_lai:
        L.append(f"\n(+{con_lai} mục «cần đọc toàn văn»/tín hiệu FAERS — chỉ có trong tệp đính kèm)")
    L.append(f"\nBản đầy đủ: tệp đính kèm {ten_tep_day_du or 'Alert_Digest_<ngày>.md'}. Cần bác sĩ kiểm chứng.")
    return "\n".join(L)


def export_alert_digest(days: int = 7) -> Dict[str, Path]:
    data = build_alert_data(days=days)
    md = render_alert_markdown(data)
    md_path = settings.reports_dir / f"Alert_Digest_{_stamp()}.md"
    md_path.write_text(md, encoding="utf-8")
    try:
        import markdown as md_lib
        body = md_lib.markdown(md, extensions=["tables"])
    except Exception:  # pragma: no cover
        body = "<pre>" + md.replace("<", "&lt;") + "</pre>"
    html = (f"<!doctype html><html lang='vi'><head><meta charset='utf-8'>"
            f"<title>Cảnh báo EBM mới</title><style>body{{font-family:system-ui,Arial;"
            f"max-width:1000px;margin:2rem auto;padding:0 1rem;line-height:1.55}}"
            f"blockquote{{background:#eff6ff;border-left:4px solid #3b82f6;padding:.5rem 1rem}}"
            f"h2{{border-bottom:1px solid #e5e7eb;padding-bottom:.2rem}}</style></head>"
            f"<body>{body}</body></html>")
    html_path = settings.reports_dir / f"Alert_Digest_{_stamp()}.html"
    html_path.write_text(html, encoding="utf-8")
    logger.info("Đã xuất bản tin cảnh báo: %s (%d mục mới)", md_path.name, data["total_new"])
    return {"markdown": md_path, "html": html_path, "total_new": data["total_new"]}
