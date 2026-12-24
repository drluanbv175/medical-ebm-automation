# -*- coding: utf-8 -*-
"""BẢN ĐĂNG SONG SONG — cảnh báo gắn ở bản này, bản kia vẫn «ok» (24/12/2026).

VÌ SAO CÓ
=========
Hướng dẫn của các hội lớn thường đăng CÙNG MỘT văn bản ở hai, ba tạp chí, mỗi bản một PMID. Thông báo quan ngại
hay rút bài lại chỉ gắn vào MỘT PMID. Ca thật: hướng dẫn cơ tim phì đại 2026 — bản Circulation (PMID 43186068) mang
Expression of Concern PMID 43233291 từ 23/12/2026, bản J Am Coll Cardiol (PMID 43191139) không mang gì, nên công cụ
kiểm rút bài báo «✅ OK» cho cùng một văn bản đang bị quan ngại. Đo cùng ngày trên 29 hướng dẫn: 18 có bản song song.

CÁCH DÒ
=======
Không dò «bài này có bản song song nào» (mỗi PMID một câu tìm, hàng nghìn câu mỗi tuần). Hỏi NGƯỢC: «trong các bài
ĐANG mang tín hiệu rút/quan ngại, có bài nào trùng tiêu đề không» — một câu esearch gộp cho `CO_LO` tiêu đề.

Hai bản được coi là một văn bản khi đủ CẢ BA: cùng tập từ ở tiêu đề (không kể thứ tự: mỗi hội đặt tên mình lên trước),
năm lệch không quá 1, và có tác giả chung (cá nhân hoặc tập thể) khi cả hai bản ghi đều có tác giả. Tiêu đề quá ngắn
(«Reply», «Hypertension») không đủ để nhận dạng nên không dò.

LUẬT KẾT LUẬN
=============
  • Bản kia mang quan ngại ⇒ bản này 'expression_of_concern'.
  • Bản kia ĐÃ RÚT ⇒ bản này cũng 'expression_of_concern', KHÔNG phải 'retracted': rút vì đăng trùng thì bản gốc còn
    nguyên giá trị, nên phải có người đọc thông báo. Hai ngoại lệ giữ «ok» kèm `ghi_chu`: Retraction Watch ghi lý do
    đăng trùng, hoặc bản này vào PubMed SAU thông báo rút (bản đã sửa rồi đăng lại).
  • Không hỏi được ⇒ giữ «ok» của chính bản ghi (đã đọc thật) và ghi `ban_song_song.ket_luan = 'chua_do_duoc'` để nơi
    in ra nói rõ; KHÔNG BAO GIỜ im lặng như đã dò và không thấy.

Thuần stdlib: chuỗi kiểm rút bài phải nạp được dưới python3 hệ thống. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Tuple

CO_LO = 15  # số tiêu đề gộp trong một câu esearch (đo 24/12/2026: 15 tiêu đề ≈ 1 giây)
SO_TU_TIM = 8  # số từ của mỗi tiêu đề đưa vào câu tìm: dài nhất trước, đủ hẹp vì đã lọc theo tín hiệu rút/quan ngại
TU_TOI_THIEU = 6  # tiêu đề ít từ hơn chừng này không nhận dạng được một văn bản
LECH_NAM = 1

LOC_TIN_HIEU = (
    '(hasretractionin OR hasexpressionofconcernin OR "retracted publication"[pt] OR "expression of concern"[pt])'
)
_TU_BO = frozenset("a an and as at by for from in into is of on or the to with without versus vs".split())
CO_TIN_HIEU, KHONG_THAY, CHUA_DO_DUOC = "co_tin_hieu", "khong_thay", "chua_do_duoc"


def _bo_dau(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()


def khoa_tieu_de(tieu_de: Optional[str]) -> Optional[Tuple[str, ...]]:
    """Tiêu đề → khoá so sánh: các từ (bỏ từ nối, dấu câu) xếp theo bảng chữ cái. None = quá ngắn để nhận dạng."""
    tu = [x for x in re.findall(r"[a-z0-9]+", _bo_dau(tieu_de or "")) if x not in _TU_BO]
    return tuple(sorted(tu)) if len(set(tu)) >= TU_TOI_THIEU else None


def cau_tim_tieu_de(tieu_de: str) -> str:
    """Phần câu esearch cho MỘT tiêu đề. Bỏ từ có dấu nháy hay ký tự lạ: một từ PubMed tách khác đi là cả câu rỗng."""
    tu = [
        x
        for x in re.findall(r"[^\s/,;:().\[\]–—-]+", _bo_dau(tieu_de))
        if re.fullmatch(r"[a-z]{4,}", x) and x not in _TU_BO
    ]
    tu = sorted(dict.fromkeys(tu), key=lambda x: (-len(x), x))[:SO_TU_TIM]
    return "(" + " AND ".join(f"{x}[ti]" for x in tu) + ")" if len(tu) >= 3 else ""


def _nam(md: Dict[str, Any]) -> Optional[int]:
    m = re.search(r"\b(?:19|20)\d\d\b", str(md.get("year") or ""))
    return int(m.group(0)) if m else None


def _tac_gia(md: Dict[str, Any]) -> set:
    ten = list(md.get("authors_6") or []) + str(md.get("authors") or "").split(",") + list(md.get("nhom_tac_gia") or [])
    return {re.sub(r"\s+", " ", _bo_dau(str(x))).strip() for x in ten if str(x).strip()}


def cung_van_ban(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """Hai bản ghi metadata PubMed có phải một văn bản đăng ở hai nơi không."""
    ka, kb = khoa_tieu_de(a.get("title")), khoa_tieu_de(b.get("title"))
    if ka is None or ka != kb:
        return False
    na, nb = _nam(a), _nam(b)
    if na is not None and nb is not None and abs(na - nb) > LECH_NAM:
        return False
    ta, tb = _tac_gia(a), _tac_gia(b)
    return not ta or not tb or bool(ta & tb)


def _la_metadata(md: Any) -> bool:
    return isinstance(md, dict) and md.get("status") == "resolved" and bool(md.get("title"))


def _so(pmid: Any) -> Optional[int]:
    return int(str(pmid)) if str(pmid or "").isdigit() else None


def do_ban_song_song(pmids: List[str], pubmed: Any, ly_do_rut: Callable[[str], str] = lambda _p: "") -> Dict[str, dict]:
    """{pmid: {'ket_luan': …}} cho các PMID mà chính bản ghi của nó đã «ok».

    `pubmed` cần `fetch_metadata`, `tim_ban_co_tin_hieu`, `check_retraction_status`; thiếu một phép là «chưa dò được».
    `ly_do_rut(pmid)` = lý do rút theo Retraction Watch ('' khi không biết)."""

    def chua(ds: List[str], ly_do: str) -> Dict[str, dict]:
        return {p: {"ket_luan": CHUA_DO_DUOC, "ly_do": ly_do} for p in ds}

    if not pmids:
        return {}
    if not all(
        callable(getattr(pubmed, t, None)) for t in ("fetch_metadata", "tim_ban_co_tin_hieu", "check_retraction_status")
    ):
        return chua(pmids, "tầng PubMed không có phép dò theo tiêu đề")
    md = pubmed.fetch_metadata(pmids)
    md = md if isinstance(md, dict) else {}
    ra: Dict[str, dict] = {}
    can: List[Tuple[str, str]] = []
    for p in pmids:
        if not _la_metadata(md.get(p)):
            ra.update(chua([p], "không lấy được tiêu đề từ PubMed"))
        elif khoa_tieu_de(md[p]["title"]) is None or not cau_tim_tieu_de(md[p]["title"]):
            ra.update(chua([p], "tiêu đề quá ngắn để nhận dạng bản song song"))
        else:
            can.append((p, cau_tim_tieu_de(md[p]["title"])))

    ung_vien: List[str] = []
    for i in range(0, len(can), CO_LO):
        lo = can[i : i + CO_LO]
        ids = pubmed.tim_ban_co_tin_hieu("(" + " OR ".join(dict.fromkeys(c for _p, c in lo)) + f") AND {LOC_TIN_HIEU}")
        if ids is None:
            ra.update(chua([p for p, _c in lo], "PubMed không trả lời câu tìm bản song song"))
        else:
            ung_vien += [str(x) for x in ids]
    ung_vien = list(dict.fromkeys(ung_vien))
    con = [p for p, _c in can if p not in ra]
    if not ung_vien:
        ra.update({p: {"ket_luan": KHONG_THAY} for p in con})
        return ra

    uv_md, uv_tt = pubmed.fetch_metadata(ung_vien), pubmed.check_retraction_status(ung_vien)
    uv_md, uv_tt = (x if isinstance(x, dict) else {} for x in (uv_md, uv_tt))
    hong = [u for u in ung_vien if not _la_metadata(uv_md.get(u)) or not isinstance(uv_tt.get(u), dict)]
    for p in con:
        kq: dict = {"ket_luan": KHONG_THAY}
        for u in ung_vien:
            tt = (uv_tt.get(u) or {}).get("status") if isinstance(uv_tt.get(u), dict) else None
            if (
                u == p
                or u in hong
                or tt not in ("retracted", "expression_of_concern")
                or not cung_van_ban(md[p], uv_md[u])
            ):
                continue
            tb = uv_tt[u].get("retraction_notice" if tt == "retracted" else "expression_of_concern_notice") or {}
            ban = {
                "pmid": u,
                "journal": uv_md[u].get("journal"),
                "doi": uv_md[u].get("doi"),
                "trang_thai": tt,
                "thong_bao": tb,
            }
            if tt == "retracted":
                if "duplicat" in (ly_do_rut(u) or "").lower():
                    kq.setdefault(
                        "ghi_chu",
                        f"bản song song PMID {u} đã bị rút vì đăng trùng (Retraction Watch); bản này là bản còn lại",
                    )
                    continue
                if p in (uv_tt[u].get("dang_lai_o") or ()):  # PubMed ghi thẳng «RetractedandRepublishedIn»
                    kq.setdefault("ghi_chu", f"đây là bản đã sửa và đăng lại của PMID {u} (bản {u} đã bị rút)")
                    continue
                so_p, so_tb = _so(p), _so(tb.get("pmid"))
                if so_p is not None and so_tb is not None and so_p > so_tb:
                    kq.setdefault(
                        "ghi_chu",
                        f"bản cùng tên PMID {u} đã bị rút trước khi bản này đăng; đối chiếu xem đây có phải bản đã sửa",
                    )
                    continue
            kq = {"ket_luan": CO_TIN_HIEU, **ban}
            break
        if kq["ket_luan"] == KHONG_THAY and hong and "ghi_chu" not in kq:
            kq = {"ket_luan": CHUA_DO_DUOC, "ly_do": f"không đọc được {len(hong)} bản nghi song song"}
        ra[p] = kq
    return ra
