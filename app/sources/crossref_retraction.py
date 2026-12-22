# -*- coding: utf-8 -*-
"""Kiểm RÚT BÀI theo DOI qua Crossref — bịt điểm mù chỉ-kiểm-PMID.

VÌ SAO CÓ (14/08/2026, vòng lặp kiểm tra–hoàn thiện vòng 4)
============================================================
Chuỗi 3 tầng dựng ngày 14/08 (`retraction_chain.py`) chỉ nhận **PMID**. Sổ xác minh
vì thế chưa từng kiểm rút bài cho **540 DOI** trong kho — gần một nửa số định danh.

Điểm mù này KHÔNG phải lý thuyết. Nó bị chạm vào ngay trong ngày: một mục trích
PMID 30267080 (đã rút) được sửa thành trích DOI `10.1001/jamaoncol.2018.4070`. Tra
Crossref thì **đó chính là bài đã rút** (`updated-by: retraction →
10.1001/jamaoncol.2019.0576`), nhưng vì cổng chỉ soi PMID nên cảnh báo TẮT trong khi
rủi ro còn nguyên. Một đèn đỏ tắt đi mà nguy cơ không mất là tệ hơn không có đèn.

VÌ SAO CROSSREF ĐỦ THẨM QUYỀN Ở ĐÂY
====================================
Quan hệ `update-to` / `updated-by` là siêu dữ liệu do CHÍNH nhà xuất bản nộp, đúng
kênh mà JAMA/Elsevier/Springer dùng để công bố thông báo rút bài. Không cần khoá,
không hạn mức thực tế. Đây là nguồn SỐNG (lấy được bản ghi thật), khác Retraction
Watch ngoại tuyến vốn không bao giờ được phép nói "ok".

LUẬT GỘP — GIỮ NGUYÊN BẤT ĐỐI XỨNG của retraction_chain.py
===========================================================
  • DƯƠNG TÍNH (`retraction` · `expression_of_concern`) ⇒ nhận ngay.
  • ÂM TÍNH ("ok") chỉ phát khi ĐÃ LẤY ĐƯỢC bản ghi Crossref và bản ghi đó không mang
    quan hệ rút bài nào.
  • Không lấy được bản ghi ⇒ KHÔNG BIẾT (`unknown_fetch_error`), fail-closed. Tuyệt
    đối không đổi im lặng thành lời bảo đảm (BH08/BH27/BH31).

Giữ ĐÚNG bộ khoá trạng thái của `PubMedClient.check_retraction_status()` để mọi nơi
tiêu thụ đọc được mà không phải đổi cách đọc.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, Iterable, List

from app.core.retry_policy import RetryPolicy, retryable_status_codes
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

API = "https://api.crossref.org/works/"
# Diễn tập C1a 22/12/2026: MỘT lần 429 ở MỘT DOI làm mất kết luận của DOI đó và giữ gói G10 lại. 429/5xx/mất mạng là
# lỗi tạm thời ⇒ chờ rồi hỏi lại; 404 là câu trả lời thật, không hỏi lại.
THU_LAI = RetryPolicy(max_attempts=3, base_delay_seconds=2.0, max_delay_seconds=20.0)
# Crossref dùng nhiều nhãn cho cùng một việc; gom về 2 mức nặng của hợp đồng chung.
NHAN_RUT = {"retraction", "retracted", "withdrawal", "withdrawn", "removal",
            # Rút MỘT PHẦN (vá 26/09/2026, phát hiện #12): trước đây rơi xuống nhánh
            # mặc định «ok» — tín hiệu DƯƠNG bị đảo thành ÂM. Rút một phần vẫn là rút:
            # xếp `retracted`, KHÔNG đặt tên trạng thái mới (whitelist
            # `TRANG_THAI_DOI_DA_BIET` của sổ xác minh sẽ coi tên lạ là «chưa kiểm»
            # và các nơi so `== "retracted"` sẽ bỏ sót).
            "partial_retraction"}
NHAN_QUAN_NGAI = {"expression_of_concern", "expression of concern", "concern"}
# `correction`/`corrigendum`/`erratum` CỐ Ý không nằm ở đây: đính chính là chuyện
# bình thường của xuất bản, gộp nó vào "rút bài" sẽ tạo báo động giả hàng loạt và
# làm bác sĩ quen bỏ qua cảnh báo thật.


def la_nhan_rut(nhan: str) -> bool:
    """Nhãn `updated-by` (ĐÃ chuẩn hoá bằng `_chuan_hoa`) có phải một kiểu RÚT BÀI không?

    Ngoài tập `NHAN_RUT` đã liệt kê, MỌI nhãn lạ chứa «retract»/«withdraw» cũng coi là
    rút (vá 26/09/2026, phát hiện #12): Crossref có thể thêm kiểu cập nhật mới, và luật
    bất đối xứng đòi nghiêng về DƯƠNG TÍNH — một nhãn rút bài chưa từng thấy KHÔNG BAO
    GIỜ được rơi xuống nhánh «ok».
    """
    return nhan in NHAN_RUT or "retract" in nhan or "withdraw" in nhan


# Nhà xuất bản gắn "RETRACTED:"/"WITHDRAWN:" vào TIÊU ĐỀ CỦA CHÍNH BÀI bị rút — khác thông báo
# rút bài (có DOI riêng, tiêu đề "Retraction Note: ..."). Đo thật 20/09/2026: DOI gốc của
# Wakefield (Lancet 1998) mang tiêu đề "RETRACTED: ...". Chuyển về TẦNG SOURCES ngày 26/09/2026
# (phát hiện #12) để `CrossrefRetraction.check()` dùng chung với
# `app/services/fallback_verification.py` (tầng services import từ đây — KHÔNG làm chiều
# ngược lại, tầng sources không được import tầng services). Regex đòi dấu phân cách NGAY sau
# từ khoá, nên «Retraction of …», «Withdrawal symptoms of …» KHÔNG khớp.
TIEU_DE_BAI_BI_RUT_RE = re.compile(
    r"^\s*\[?\s*(?:retracted|withdrawn)\s*[:\]\-\u2013\u2014]\s*", re.IGNORECASE)


def la_tieu_de_bai_bi_rut(tieu_de: str) -> bool:
    """Tiêu đề CỦA CHÍNH BÀI có mang tiền tố RETRACTED/WITHDRAWN của nhà xuất bản không?"""
    return bool(TIEU_DE_BAI_BI_RUT_RE.match(tieu_de or ""))


# Dấu hiệu "RÚT RỒI ĐĂNG LẠI BẢN ĐÃ SỬA" — KHÁC HẲN rút bỏ hẳn, và phải nói khác.
# Ở dạng này bài đã được sửa rồi công bố lại, thường ở CÙNG DOI/PMID; PubMed không
# gắn publication type 'Retracted Publication' và không có dòng 'RIN'. Gọi nó là
# "đã bị rút — không dùng" là NÓI SAI về một trích dẫn hợp lệ, và mỗi lần cảnh báo
# sai như vậy lại dạy người đọc bỏ qua cảnh báo thật.
# Việc cần làm ở dạng này là ĐỐI CHIẾU số liệu với bản đã sửa, không phải bỏ mục.
_RUT_VA_THAY = ("retraction and replacement", "retract and replace",
                "retracted and replaced", "retract-and-replace")


def la_rut_va_thay(*van_ban: str) -> bool:
    """Có phải dạng rút-rồi-đăng-lại không? Đọc tiêu đề thông báo / lý do Retraction Watch."""
    gop = " ".join(v or "" for v in van_ban).lower()
    return any(k in gop for k in _RUT_VA_THAY)


# THÔNG BÁO ĐÍNH CHÍNH BỊ RÚT — thêm 20/09/2026, ca thật `TienLuongSuyTim_20260914` ITEM-11.
# Guideline CCS/CHFS 2025 (PMID 41110921) mang cờ «Retracted Publication» chỉ vì NLM gắn thông
# báo rút bài (PMID 41422828) vào NÓ, trong khi thứ bị rút là MỘT BẢN ĐÍNH CHÍNH TRÙNG LẶP
# («WITHDRAWN: Corrigendum to …», nguyên văn: «accidental duplication of an article that has
# already been published… The duplicate article has therefore been withdrawn»). Chuỗi 3 tầng
# không độc lập với lỗi này — cả ba đọc cùng một liên kết NLM nên cùng nói «đã rút».
# ĐÂY LÀ NHẬN DIỆN CÂU CHỮ, KHÔNG PHẢI PHÁN QUYẾT: trạng thái vẫn là `retracted` (cổng vẫn chặn),
# cờ chỉ đổi thông điệp thành «cần bác sĩ xem» và cho phép sổ miễn trừ DO BÁC SĨ KÝ (xem
# `verify_dashboard.kiem_nguon_da_rut`). Chặt có chủ ý: chỉ nhận tiêu đề dạng «WITHDRAWN|RETRACTED:
# <Corrigendum|Erratum|Correction|Addendum> to/for …» hoặc «Author/Publisher Correction» — một bài
# nghiên cứu tình cờ tên «Correction of hypertension…» KHÔNG khớp «correction to/for».
_TB_SUA_LOI_BI_RUT = re.compile(
    r"^\s*(?:withdrawn|retracted)\s*:\s*"
    r"(?:(?:corrigendum|erratum|correction|addendum)\s+(?:to|for)\b"
    r"|(?:author|publisher)\s+correction\b)",
    re.IGNORECASE)


def la_thong_bao_sua_loi_bi_rut(tieu_de: str) -> bool:
    """Tiêu đề thông báo rút bài có phải của MỘT BẢN ĐÍNH CHÍNH bị rút (không phải của bài chính)?"""
    return bool(_TB_SUA_LOI_BI_RUT.match(tieu_de or ""))


def _chuan_hoa(nhan: str) -> str:
    return (nhan or "").strip().lower().replace("-", "_")


def _tieu_de_dau(m: dict) -> str:
    """Tiêu đề đầu tiên của bản ghi Crossref (`title` là list; chịu cả dạng chuỗi trần)."""
    t = m.get("title")
    if isinstance(t, str):
        return t
    if isinstance(t, list) and t and isinstance(t[0], str):
        return t[0]
    return ""


class CrossrefRetraction:
    """Tra trạng thái rút bài cho DOI. Một lời gọi mạng cho mỗi DOI."""

    def __init__(self, mailto: str = "", timeout: int = 25) -> None:
        self.mailto = mailto
        self.timeout = timeout

    # ------------------------------------------------------------------
    def _lay(self, doi: str) -> dict | None:
        url = API + urllib.parse.quote(doi, safe="")
        if self.mailto:
            url += "?mailto=" + urllib.parse.quote(self.mailto)
        req = urllib.request.Request(
            url, headers={"User-Agent": "EBM-Copilot/1.0 (retraction check)"})
        lan = 0
        while True:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode("utf-8", "replace")).get("message")
            except urllib.error.HTTPError as e:
                if e.code not in retryable_status_codes() or not THU_LAI.should_retry(lan):
                    raise
                cho = max(THU_LAI.delays()[lan], self._cho_theo_may_chu(e))
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if not THU_LAI.should_retry(lan):
                    raise
                cho = THU_LAI.delays()[lan]
            logger.info("Crossref bận hoặc mất mạng, hỏi lại sau %.0f giây (lần %d)", cho, lan + 2)
            time.sleep(cho)
            lan += 1

    @staticmethod
    def _cho_theo_may_chu(e: urllib.error.HTTPError) -> float:
        """Số giây máy chủ xin chờ (`Retry-After`), không quá trần của chính sách; thiếu hoặc không đọc được ⇒ 0."""
        try:
            giay = float((e.headers or {}).get("Retry-After") or 0)
        except ValueError:
            return 0.0
        return min(max(giay, 0.0), THU_LAI.max_delay_seconds)

    # ------------------------------------------------------------------
    def check(self, dois: Iterable[str]) -> Dict[str, dict]:
        ra: Dict[str, dict] = {}
        for doi in dois:
            d = str(doi).strip()
            if not d:
                continue
            try:
                m = self._lay(d)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    # Crossref TRẢ LỜI và nói không có bản ghi ⇒ nghi định danh ma,
                    # khác hẳn "không hỏi được". Dùng đúng khoá của hợp đồng chung.
                    ra[d] = {"status": "unresolved",
                             "reason": "Crossref không có bản ghi cho DOI này",
                             "source": "crossref"}
                    continue
                ra[d] = {"status": "unknown_fetch_error",
                         "reason": f"Crossref lỗi HTTP {e.code}", "source": None}
                continue
            except Exception as e:  # noqa: BLE001 — mọi lỗi mạng đều là "chưa biết"
                ra[d] = {"status": "unknown_fetch_error",
                         "reason": f"không hỏi được Crossref: {type(e).__name__}",
                         "source": None}
                continue

            if not m:
                ra[d] = {"status": "unknown_fetch_error",
                         "reason": "Crossref trả rỗng", "source": None}
                continue

            nang: List[tuple[str, str]] = []
            for u in (m.get("updated-by") or []):
                nhan = _chuan_hoa(u.get("type", ""))
                if la_nhan_rut(nhan):
                    nang.append(("retracted", u.get("DOI", "")))
                elif nhan in NHAN_QUAN_NGAI:
                    nang.append(("expression_of_concern", u.get("DOI", "")))
            tieu_de_bai = _tieu_de_dau(m)

            if any(t == "retracted" for t, _ in nang):
                thong_bao = next(x for t, x in nang if t == "retracted")
                # Đọc TIÊU ĐỀ thông báo để phân biệt "rút bỏ hẳn" với "rút rồi đăng lại
                # bản đã sửa". Chỉ tốn thêm MỘT lời gọi, và chỉ khi đã có tín hiệu rút
                # bài — tức rất hiếm. Không đọc tiêu đề thì hệ nói sai về một trích dẫn
                # hợp lệ, và cảnh báo sai làm hỏng giá trị của cảnh báo đúng.
                tieu_de_tb = ""
                try:
                    tb = self._lay(thong_bao) or {}
                    tieu_de_tb = (tb.get("title") or [""])[0]
                except Exception:  # noqa: BLE001 — không đọc được thì giữ mức chung
                    pass
                # Tập MỌI thông báo rút (để dấu vân tay của sổ miễn trừ phủ đủ) — và chỉ
                # đánh cờ «bản đính chính bị rút» khi có ĐÚNG MỘT thông báo và tiêu đề khớp:
                # đã đọc tiêu đề của mỗi thông báo thì mới nói được «tất cả đều là đính chính».
                cac_tb = sorted({x.lower() for t, x in nang if t == "retracted" and x})
                ra[d] = {"status": "retracted", "source": "crossref",
                         "reason": "Crossref: updated-by retraction",
                         "notice_doi": thong_bao,
                         "notice_dois": cac_tb,
                         "notice_title": tieu_de_tb,
                         "retract_and_replace": la_rut_va_thay(tieu_de_tb),
                         "withdrawn_correction_notice": (
                             len(cac_tb) == 1 and la_thong_bao_sua_loi_bi_rut(tieu_de_tb)),
                         "title": tieu_de_bai}
            elif la_tieu_de_bai_bi_rut(tieu_de_bai):
                # CHỈ có tiền tố tiêu đề, không có quan hệ `updated-by` rút bài (vá
                # 26/09/2026, phát hiện #12). Với DOI không có PMID, Crossref là nguồn DUY
                # NHẤT — trả «ok» ở đây là đảo tín hiệu dương thành âm. Đứng TRƯỚC nhánh EoC:
                # tiêu đề nói «đã rút» nặng hơn một quan ngại.
                # `withdrawn_correction_notice` LUÔN False: không có DOI thông báo thì không
                # có dấu vân tay (`thong_bao_ids` rỗng) — sổ miễn trừ do bác sĩ ký sẽ không
                # gắn được vào bằng chứng cụ thể nào, nên không được mở đường miễn trừ.
                ra[d] = {"status": "retracted", "source": "crossref",
                         "reason": ("Crossref: tiêu đề bài mang tiền tố RETRACTED/WITHDRAWN "
                                    "(không có quan hệ updated-by)"),
                         "notice_doi": "",
                         "notice_dois": [],
                         "notice_title": "",
                         "retract_and_replace": False,
                         "withdrawn_correction_notice": False,
                         "title_marker": True,
                         "title": tieu_de_bai}
            elif nang:
                ra[d] = {"status": "expression_of_concern", "source": "crossref",
                         "reason": "Crossref: updated-by expression of concern",
                         "notice_doi": nang[0][1],
                         "title": tieu_de_bai}
            else:
                ra[d] = {"status": "ok", "source": "crossref",
                         "title": tieu_de_bai}
        return ra
