#!/usr/bin/env python3
"""Che ô nhỏ khi CÔNG BỐ — thực thi quy tắc «ô có dưới k người» của SAP ở khâu dựng bản thảo G7 (23/12/2026).

Vì sao: SAP có thể định trước rằng mọi bảng và hình công bố phải gộp hoặc che nhóm quá ít người (bảo vệ người tham gia —
Helsinki 2024 §24, Luật 91/2025/QH15). Trước bản này không công cụ nào làm điều đó: bản thảo G7 chép nguyên số của G6
nên vẫn in ô 1–4 người.

Mô-đun này là NGUỒN DUY NHẤT cho cả hai phía:
  • `run_g7_auto` gọi `che_ban_thao` / `che_luong` / `che_dap_ung` để dựng BẢN CÔNG BỐ. Tệp kết quả G6 giữ số đủ;
  • `g7_quality_gate` gọi `kiem_ban_thao` để ĐO LẠI trên chính bản thảo (kể cả phần người viết tay), không tin bộ dựng.

Ngưỡng k chỉ đến từ SAP (`doc_quy_tac`). SAP không ghi quy tắc ⇒ không đổi một con số nào; SAP ghi mà không đọc được
ngưỡng, hoặc ghi hai ngưỡng khác nhau ⇒ «chưa đo được», không tự chọn.

Cách trình bày trong bản công bố:
  «< k»        ô có từ 1 đến k−1 người (số 0 vẫn ghi 0); bảng n/N ghi «< k/N», bỏ tỷ lệ và khoảng tin cậy;
  «không nêu»  ô từ k người trở lên bị ẩn để không tính ngược được ô «< k» từ tổng hàng, tổng cột hay phần trăm;
  gộp          mức quá ít người gộp với mức liền kề (hoặc mức «khác» khi có); lý do loại quá ít người vào «lý do khác».
Chống tính ngược: mọi tổng coi là người đọc ĐÃ BIẾT; hệ phương trình tổng được giải bằng khử Gauss trên phân số rồi siết
khoảng — ô «< k» nào còn đúng MỘT giá trị khả dĩ thì phải ẩn thêm ô.

Bảng chẩn đoán (Se/Sp/giá trị tiên đoán dạng k/n) giải theo quan hệ của bảng 2×2: ước lượng chính là k/n, LR+, LR− và
toán đồ Fagan đều cho tính ngược nên cùng bị ẩn. Hộp của sơ đồ PRISMA, chuỗi thời gian đếm bản ghi, báo cáo, điểm thời
gian — không đếm người — nên không bị che.

Phần còn lại của nhóm (26/12/2026): «17/20 người» cho biết ngay 3 người còn lại. SAP nói rõ quy tắc áp cả cho phần còn
lại (N − n) thì khoá `phan_con_lai` bật: ô có 1 đến k−1 người còn lại ghi «không nêu», bỏ tỷ lệ và khoảng tin cậy, và
bộ giải chống tính ngược coi N − n là một ô ảo dưới k người. SAP không nói, hoặc nói không xét ⇒ giữ như cũ.

Giới hạn (nói rõ, không giả vờ):
  • giá trị p tính từ bảng nhỏ vẫn được giữ;
  • SAP không đòi thì phần còn lại của mẫu số (N − n, gồm âm tính giả, dương tính giả) không phải là ô khi bảng không
    ghi nó; số thiếu cũng vậy;
  • tỷ lệ đứng một mình trong câu, không kèm số đếm hay mẫu số, không được đo;
  • OR, RD thô cạnh tử số đã che được GIỮ (bỏ là mất kết quả tác hại) ⇒ cổng báo «chưa đo được» để người quyết;
  • đối chiếu chéo giữa các bảng chỉ làm với số từng mức của bảng một chiều (tổng của bảng chéo, bảng so các nhóm chia
    trọn mẫu), không làm với mọi cặp bảng; hình có số đếm dưới k không được nhúng, phải gộp mức rồi vẽ lại;
  • cột không nhận ra là cột đếm người thì báo «chưa đo được» chứ không tự coi là sạch.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import unicodedata
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

KHONG_CO, CO, KHONG_DOC_DUOC = "KHONG_CO", "CO", "KHONG_DOC_DUOC"
AN = "không nêu"          # ô ẩn thêm để chống tính ngược
TRONG = "—"               # tỷ lệ, khoảng tin cậy của ô bị che
TEP_NHAT_KY = "G7_CHE_O_NHO_{study}.json"

_SO = r"\d{1,3}(?:\.\d{3})+|\d+"
_SO_CHU = {"hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10}
_NGUOI = (r"(?:người bệnh|người tham gia|người|bệnh nhân|ca bệnh|ca|đối tượng|trường hợp|quan sát|phiếu|hồ sơ|biến cố)")


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 1. ĐỌC QUY TẮC TỪ SAP
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
_NGUONG_RE = re.compile(rf"(?:dưới|nhỏ hơn|ít hơn|<)\s*(\d{{1,3}}|{'|'.join(_SO_CHU)})(?![\d.,]*\s*%|[\d]|"
                        rf"[.,]\d)\s*{_NGUOI}\b")
_GHI_NHO_HON_RE = re.compile(r"ghi\s*(?:là\s*)?[«\"“'`]?\s*<\s*(\d{1,3})\b(?!\s*%)")
_HANH_DONG_RE = re.compile(r"\bgộp|\bẩn\b|\bche\b|\bghi\s*(?:là\s*)?[«\"“'`]?\s*<|"
                           r"\bkhông\s+(?:được\s+)?(?:trình bày|công bố|báo cáo|hiển thị|in|nêu)\b"
                           r"(?!\s+(?:tỷ lệ|tỉ lệ|phần trăm|khoảng|ktc|%|p\b|giá trị p))")
_NGU_CANH_RE = re.compile(r"công bố|(?:mọi|các|trong|khi lập|trước khi lập|lập)\s+bảng|bảng (?:và|hoặc) hình|"
                          r"bảng kết quả|"
                          r"biểu bảng|bản thảo|bài báo")
_KHONG_CONG_BO_RE = re.compile(r"\bkhông\s+(?:được\s+)?(?:trình bày|công bố|báo cáo|hiển thị|nêu)\b")
#: câu nói thẳng việc bảo mật khi công bố; câu chỉ «gộp mức dưới 60 phiếu trước khi lập bảng» có thể là quy tắc của
#: một phép phân tích
_NOI_RO_RE = re.compile(r"công bố|bảo mật|\bẩn\b|\bche\b|\bghi\s*(?:là\s*)?[«\"“'`]?\s*<|" + _KHONG_CONG_BO_RE.pattern)
#: gộp mức thưa của một phép phân tích: chỉ nhìn phân bố của chính biến, làm trước khi lập bảng đơn biến hay vào mô hình
_PHAN_TICH_RE = re.compile(r"phân bố của chính|phân tích (?:đơn biến|độ nhạy|thăm dò)|\bmô hình\b|"
                           r"trước khi xem kết cục")
_NHAC_O_NHO_RE = re.compile(r"\b(?:ô|nhóm|mức)\s+(?:nhỏ|quá ít|ít)\s*(?:người)?|quá ít người|số (?:người )?nhỏ")


def _dong_sap(sap: Any) -> List[str]:
    """Mọi dòng của hợp đồng SAP (dict) hoặc của văn bản SAP — NFC, chữ thường, bỏ dấu in đậm."""
    if isinstance(sap, Mapping):
        nd = sap.get("noi_dung") if isinstance(sap.get("noi_dung"), Mapping) else sap
        muc = nd.get("muc") if isinstance(nd, Mapping) else None
        dong = [str(x) for m in (muc or {}).values() if isinstance(m, Mapping) for x in m.get("dong") or []]
    else:
        dong = str(sap or "").split("\n")
    return [unicodedata.normalize("NFC", d).casefold().replace("**", "") for d in dong]


def _cau(dong: str) -> List[str]:
    """Tách câu/mệnh đề (. ; và xuống dòng); giữ nguyên số thập phân."""
    return [c.strip() for c in re.split(r"(?<!\d)[.;]\s+|(?<=\d)[.;]\s+|;\s*", dong) if c.strip()]


_CHO_GOP_RE = re.compile(r"(?<!không )(?<!không được )\bgộp")
_BO_TONG_RE = re.compile(r"(?:không\s+(?:được\s+)?(?:trình bày|công bố|nêu|in|ghi)|bỏ)\s+(?:cả\s+)?tổng\b")
#: Phần còn lại của nhóm: SAP đòi che cả khi N − n quá ít người, hoặc nói rõ là không xét phần đó
_PHAN_CON_LAI = r"(?:phần (?:còn lại|bù)\b|\bn\s*[−–-]\s*n\b)"
_CON_LAI_RE = re.compile(_PHAN_CON_LAI)
_KHONG_CON_LAI_RE = re.compile(r"\bkhông\s+(?:cần\s+|phải\s+)?(?:xét|áp|tính|gồm|bao gồm|kể|che|bảo vệ)\b[^.;]{0,60}?"
                               + _PHAN_CON_LAI)


def doc_quy_tac(sap: Any) -> Dict[str, Any]:
    """Quy tắc công bố ô nhỏ của SAP: {trang_thai, nguong, cau, ly_do, gop, bo_tong, phan_con_lai}.

    `gop`: SAP cho gộp mức quá ít người (không cho ⇒ chỉ che); `bo_tong`: SAP chọn cách bỏ tổng hàng, tổng cột để ô nhỏ
    không tính ngược được (không nêu ⇒ giữ tổng, ẩn thêm ô chi tiết); `phan_con_lai`: SAP đòi áp ngưỡng cả cho phần còn
    lại của nhóm (N − n). Câu vừa đòi vừa bỏ phần còn lại ⇒ «chưa đo được».

    KHONG_CO        SAP không có câu nào định ngưỡng ô nhỏ khi công bố ⇒ người gọi không đổi gì;
    CO              một ngưỡng k duy nhất (k ≥ 2), kèm nguyên câu SAP;
    KHONG_DOC_DUOC  có nhắc quy tắc mà không ra con số, hoặc hai ngưỡng khác nhau ⇒ «chưa đo được».
    Ngưỡng của MÔ HÌNH («mức có dưới 20 người thì gộp trước khi vào mô hình») không phải quy tắc công bố: đòi ngữ cảnh
    công bố/bảng trong cùng dòng, hoặc chính hành động là «không trình bày/không công bố». Mệnh đề nói về mô hình và
    hàng của bảng (vd lịch sử sửa đổi, một hàng kể nhiều quy tắc) phải tự có ngữ cảnh, không mượn của cả dòng. Cách làm
    (gộp, bỏ tổng) viết ở mệnh đề khác của CÙNG dòng với ngưỡng thì vẫn thuộc quy tắc này.

    27/12/2026 (chạy thử trọn khâu phân tích): nhiều ngưỡng mà chỉ MỘT ngưỡng nằm trong câu nói thẳng việc bảo mật khi
    công bố (`_NOI_RO_RE`) và mọi câu của các ngưỡng còn lại nói việc gộp mức của phân tích (`_PHAN_TICH_RE`) thì ngưỡng
    ấy là quy tắc, các ngưỡng kia kể ở `nguong_khac`. Trước đó SAP vừa có ngưỡng 5 để bảo mật vừa có ngưỡng 20, 60 để
    gộp mức thưa thì không ô nhỏ nào được che."""
    nguong: Dict[int, List[str]] = {}
    noi_ro: Dict[int, List[str]] = {}
    cach: List[str] = []
    nhac: List[str] = []
    con_lai: Dict[bool, List[str]] = {True: [], False: []}
    for d in _dong_sap(sap):
        dong_cong_bo, truoc = bool(_NGU_CANH_RE.search(d)), sum(map(len, nguong.values()))
        la_hang_bang = d.lstrip().startswith("|")
        for c in _cau(d):
            muon = dong_cong_bo and not la_hang_bang and "mô hình" not in c
            ngu_canh = muon or bool(_NGU_CANH_RE.search(c))
            if not _HANH_DONG_RE.search(c) or not (ngu_canh or _KHONG_CONG_BO_RE.search(c)):
                continue
            so = [m.group(1) for m in _NGUONG_RE.finditer(c)] + [m.group(1) for m in _GHI_NHO_HON_RE.finditer(c)]
            for s in so:
                k = _SO_CHU.get(s) or int(s)
                nguong.setdefault(k, []).append(c)
                if _NOI_RO_RE.search(c):
                    noi_ro.setdefault(k, []).append(c)
            if not so and ngu_canh and _NHAC_O_NHO_RE.search(c):
                nhac.append(c)
        co_nguong = sum(map(len, nguong.values())) > truoc
        if co_nguong:
            cach += [c for c in _cau(d) if _CHO_GOP_RE.search(c) or _BO_TONG_RE.search(c)]
        for c in _cau(d):
            khong = bool(_KHONG_CON_LAI_RE.search(c))
            if (_CON_LAI_RE.search(c) and "mô hình" not in c and (not la_hang_bang or _NGU_CANH_RE.search(c))
                    and (co_nguong or khong or _HANH_DONG_RE.search(c))):
                con_lai[not khong].append(c)
    nhac += con_lai[True]       # đòi che phần còn lại mà cả SAP không có con số ⇒ «chưa đo được», không im lặng
    khac: List[int] = []
    if len(nguong) > 1 and len(noi_ro) == 1 and all(_PHAN_TICH_RE.search(c) for k in nguong if k not in noi_ro
                                                    for c in nguong[k]):
        khac = sorted(set(nguong) - set(noi_ro))
        bo = {c for k in khac for c in nguong[k]}
        nguong, cach = noi_ro, [c for c in cach if c not in bo]
    if len(nguong) == 1 and con_lai[True] and con_lai[False]:
        return {"trang_thai": KHONG_DOC_DUOC, "nguong": None, "cau": con_lai[True] + con_lai[False],
                "phan_con_lai": False, "ly_do": "SAP có câu đòi che phần còn lại của nhóm và có câu không xét phần đó"}
    if len(nguong) == 1:
        k, cau = next(iter(nguong.items()))
        cau = [*cau, *cach]
        if k >= 2:
            return {"trang_thai": CO, "nguong": k, "ly_do": "", **({"nguong_khac": khac} if khac else {}),
                    "cau": list(dict.fromkeys([*cau, *con_lai[True], *con_lai[False]])),
                    "gop": any(_CHO_GOP_RE.search(c) for c in cau), "bo_tong": any(_BO_TONG_RE.search(c) for c in cau),
                    "phan_con_lai": bool(con_lai[True])}
        return {"trang_thai": KHONG_DOC_DUOC, "nguong": None, "cau": cau, "ly_do": f"ngưỡng {k} không có nghĩa",
                "phan_con_lai": False}
    if nguong:
        return {"trang_thai": KHONG_DOC_DUOC, "nguong": None, "cau": [c for ds in nguong.values() for c in ds],
                "phan_con_lai": False,
                "ly_do": "SAP ghi nhiều ngưỡng công bố khác nhau: " + ", ".join(map(str, sorted(nguong)))}
    if nhac:
        return {"trang_thai": KHONG_DOC_DUOC, "nguong": None, "cau": nhac, "phan_con_lai": False,
                "ly_do": "SAP nhắc gộp hoặc che nhóm ít người khi công bố nhưng không nêu con số"}
    return {"trang_thai": KHONG_CO, "nguong": None, "cau": [], "ly_do": "", "phan_con_lai": False}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2. CHỐNG TÍNH NGƯỢC — hệ tổng, khử Gauss, siết khoảng
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
VO_CUNG = 10 ** 9
MUC_TOI_DA = 30           # quá số mức này mà còn mức nhỏ thì không kể từng mức
QuanHe = Tuple[Dict[Any, int], int]   # Σ hệ số × ô = hằng số (người đọc biết hằng số và mọi ô không che)


def _con_lai(quan_he: Sequence[QuanHe], hien: Mapping[Any, int], che: Mapping[Any, str]) -> List[QuanHe]:
    """Thay ô đã in vào phương trình; chỉ giữ phần còn ẩn."""
    ra = []
    for he, hang in quan_he:
        an = {o: c for o, c in he.items() if o in che}
        if an:
            ra.append((an, hang - sum(c * hien[o] for o, c in he.items() if o not in che)))
    return ra


def _khu_gauss(pt: Sequence[QuanHe]) -> List[Tuple[Dict[Any, Fraction], Fraction]]:
    """Dạng bậc thang rút gọn của hệ (phân số, không sai số làm tròn)."""
    bien = list(dict.fromkeys(o for he, _ in pt for o in he))
    hang = [([Fraction(he.get(o, 0)) for o in bien], Fraction(h)) for he, h in pt]
    ra, dong = [], 0
    for cot in range(len(bien)):
        truc = next((i for i in range(dong, len(hang)) if hang[i][0][cot]), None)
        if truc is None:
            continue
        hang[dong], hang[truc] = hang[truc], hang[dong]
        a, h = hang[dong]
        c0 = a[cot]
        hang[dong] = ([x / c0 for x in a], h / c0)
        for i in range(len(hang)):
            if i != dong and hang[i][0][cot]:
                c = hang[i][0][cot]
                hang[i] = ([x - c * y for x, y in zip(hang[i][0], hang[dong][0])], hang[i][1] - c * hang[dong][1])
        dong += 1
    for a, h in hang[:dong]:
        ra.append(({o: x for o, x in zip(bien, a) if x}, h))
    return ra


def khoang_kha_di(quan_he: Sequence[QuanHe], hien: Mapping[Any, int], che: Mapping[Any, str],
                 k: int) -> Dict[Any, tuple]:
    """Khoảng giá trị mà người đọc suy ra được cho từng ô ẩn: ô «nho» bắt đầu ở [1, k−1], ô «an» ở [k, ∞) (người đọc
    biết ô ẩn thêm không phải ô nhỏ — nếu nhỏ đã ghi «< k»)."""
    kh = {o: ((1, k - 1) if v == "nho" else (k, VO_CUNG)) for o, v in che.items()}
    pt = _con_lai(quan_he, hien, che)
    he = [({o: Fraction(c) for o, c in a.items()}, Fraction(h)) for a, h in pt] + _khu_gauss(pt)
    for _ in range(60):
        doi = False
        for a, h in he:
            for o, c in a.items():
                lo_k = hi_k = Fraction(0)
                vo_lo = vo_hi = False
                for o2, c2 in a.items():
                    if o2 == o:
                        continue
                    lo, hi = kh[o2]
                    x, y = (c2 * lo, c2 * hi) if c2 > 0 else (c2 * hi, c2 * lo)
                    if hi >= VO_CUNG:
                        if c2 > 0:
                            vo_hi = True
                        else:
                            vo_lo = True
                    lo_k += x
                    hi_k += y
                # c·o = h − phần còn lại
                can_tren = None if vo_lo else (h - lo_k) / c
                can_duoi = None if vo_hi else (h - hi_k) / c
                if c < 0:
                    can_tren, can_duoi = can_duoi, can_tren
                lo, hi = kh[o]
                if can_duoi is not None:
                    lo = max(lo, -((-can_duoi.numerator) // can_duoi.denominator))
                if can_tren is not None:
                    hi = min(hi, can_tren.numerator // can_tren.denominator)
                if (lo, hi) != kh[o]:
                    kh[o] = (lo, hi)
                    doi = True
        if not doi:
            break
    return kh


def o_tinh_nguoc_duoc(quan_he: Sequence[QuanHe], hien: Mapping[Any, int], che: Mapping[Any, str], k: int) -> List[Any]:
    """Ô «< k» mà người đọc tính ra đúng một giá trị."""
    if not any(v == "nho" for v in che.values()) or not quan_he:
        return []
    kh = khoang_kha_di(quan_he, hien, che, k)
    return [o for o, v in che.items() if v == "nho" and kh[o][0] >= kh[o][1]]


def chon_o_che(gia_tri: Mapping[Any, int], quan_he: Sequence[QuanHe], k: int, co_dinh: Iterable[Any] = (),
               gia: Optional[Mapping[Any, float]] = None, hinh_chu_nhat=None,
               an_san: Iterable[Any] = ()) -> Tuple[Dict[Any, str], List[Any]]:
    """Ô nào phải che: mọi ô 1..k−1 («nho») và ít ô ẩn thêm nhất («an») để không ô nhỏ nào tính ngược được.

    `co_dinh`: ô không được ẩn (con số công bố ở chỗ khác); `gia`: cái giá khi ẩn một ô (mặc định 1 — ô càng cần cho
    người đọc thì giá càng cao); cùng giá thì ẩn ô ít người hơn;
    `hinh_chu_nhat(o)`: các bộ ba ô khép hình chữ nhật với `o` trong bảng chéo; `an_san`: ô đã ẩn ở chỗ khác nên ẩn cả ở
    đây. Trả (che, còn tính ngược được)."""
    khoa, gia = set(co_dinh), dict(gia or {})
    che = {o: "nho" for o, v in gia_tri.items() if 1 <= v < k}
    che.update({o: "an" for o in an_san if o not in che and o not in khoa and gia_tri[o] >= k})
    for _ in range(len(gia_tri) + 1):
        ho = o_tinh_nguoc_duoc(quan_he, gia_tri, che, k)
        if not ho:
            return che, []
        ung = [o for o in gia_tri if o not in che and o not in khoa and gia_tri[o] >= k
               and any(o in he and any(x in che for x in he) for he, _ in quan_he)]
        moi_o = [o for o in gia_tri if o not in che and o not in khoa and gia_tri[o] >= k
                 and any(o in he for he, _ in quan_he)]
        bo = [(o,) for o in ung]
        for x in ho:
            bo += [tuple(y for y in b if y not in che) for b in (hinh_chu_nhat(x) if hinh_chu_nhat else [])
                   if all(y in che or (y not in khoa and gia_tri.get(y, 0) >= k) for y in b)]
        if len(moi_o) <= 16:
            bo += [c for r in (2, 3) for c in itertools.combinations(moi_o, r)]
        diem = []
        for b in dict.fromkeys(x for x in bo if x):
            con = o_tinh_nguoc_duoc(quan_he, gia_tri, {**che, **dict.fromkeys(b, "an")}, k)
            diem.append((len(con), sum(gia.get(o, 1) for o in b), sum(gia_tri[o] for o in b), len(diem), b))
        if not diem:
            return che, ho
        tot = min(diem)
        if tot[0] >= len(ho) and not ung:
            return che, ho
        che.update(dict.fromkeys(tot[-1], "an"))
    return che, o_tinh_nguoc_duoc(quan_he, gia_tri, che, k)


_CON = "con:"              # ô ảo «phần còn lại» của ô đếm (hàng, cột, phần) là (hàng, cột, «con:» + phần + số thứ tự)


def con_lai_it_nguoi(n: int, mau: Sequence[int], k: int) -> int:
    """Số người còn lại N − n khi chắc chắn từ 1 đến k−1 với MỌI mẫu số `mau` người đọc suy ra được (lấy mẫu số lớn
    nhất); không chắc, hoặc ô đã dưới k người (có quy tắc riêng) ⇒ 0."""
    return max(mau) - n if n >= k and mau and min(mau) > n and max(mau) - n < k else 0


def _mau_tu_ty_le(n: int, x: Optional[Tuple[float, float]]) -> Sequence[int]:
    """Các mẫu số khớp với «n người» và tỷ lệ in cạnh nó (tỷ lệ, sai số làm tròn); không suy được ⇒ rỗng."""
    if not x or n <= 0 or x[0] <= x[1]:
        return ()
    return range(max(n, math.ceil(n / (x[0] + x[1]))), math.floor(n / (x[0] - x[1])) + 1)


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3. ĐỌC Ô BẢNG
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _i(s: str) -> int:
    return int(s.replace(".", ""))


def _v(n: int) -> str:
    """Số người theo quy ước của bản thảo: từ 5 chữ số thì nhóm nghìn."""
    return f"{n:,}".replace(",", ".") if n >= 10000 else str(n)


def _dem(ten: str) -> str:
    """Mẫu một số đếm trong ô: số, «< k» hoặc «không nêu»."""
    return rf"(?P<{ten}>{_SO}|<\s*\d+|{AN})"


_O_PHAN_SO = re.compile(rf"^{_dem('tu')}\s*/\s*{_dem('mau')}(?P<duoi>\s*\(.*\))?$")
_O_DEM_PT = re.compile(rf"^{_dem('tu')}\s*\((?P<pt>\d+(?:[.,]\d+)?)\s*%(?P<duoi>[^)]*)\)$")
_O_DEM_TY_LE = re.compile(rf"^{_dem('tu')}\s*\((?P<pt>[01][.,]\d+)(?P<duoi>;[^)]*)\)$")
_O_DEM = re.compile(rf"^{_dem('tu')}$")
_O_DEM_THIEU = re.compile(rf"^{_dem('tu')}\s*\({_dem('mau')}\)$")
_MUC_TRONG_O = re.compile(rf"^(?P<ten>.+?):\s*(?:{_dem('tu')}\s*\((?P<pt>\d+(?:[.,]\d+)?)\s*%\)|(?P<che><\s*\d+|"
                          rf"{AN}))$",
                          re.DOTALL)


def _doc_dem(s: str, k: int) -> Tuple[str, Optional[int]]:
    """("so", n) · ("nho", k') cho «< k'» · ("an", None)."""
    s = s.strip()
    if s == AN:
        return "an", None
    if s.startswith("<"):
        return "nho", int(re.sub(r"\D", "", s))
    return "so", _i(s)


def _tach_muc(o: str) -> Optional[List[Dict[str, Any]]]:
    """Ô nhiều mức «Nam: 186 (48%); Nữ: 199 (52%)» ⇒ danh sách mức; không phải dạng này ⇒ None."""
    phan = [p.strip() for p in re.split(rf"(?<=\))\s*;\s*|(?<={AN})\s*;\s*|"
                                        rf"(?<=\d)\s*;\s*(?=\D)", o.strip()) if p.strip()]
    ra = []
    for p in phan:
        m = _MUC_TRONG_O.match(p)
        if not m:
            return None
        ra.append({"ten": m.group("ten").strip(), "dem": m.group("tu") or m.group("che"), "pt": m.group("pt")})
    return ra if ra and (len(ra) > 1 or ra[0]["pt"] is not None) else None


_COT_TONG = re.compile(r"^(?:nhóm\s+)?(?:tổng(?: cộng| số)?|toàn bộ|toàn mẫu|chung|cả hai(?: nhóm)?)\b")
_COT_CO_N = re.compile(rf"\(\s*n\s*=\s*(?P<n>{_SO}|<\s*\d+)\s*\)")
_COT_PHAN_SO = re.compile(r"^(?:[nk]/n|biến cố/n|khớp/tổng)$|/số người|^biến cố/")
_COT_DEM = re.compile(r"^(?:n|cỡ mẫu|số (?:người|ca|biến cố|bệnh nhân|phiếu|hồ sơ|đối tượng|trường hợp|người bệnh|"
                      r"phản hồi|"
                      r"đáp ứng|bản gỡ băng)\b.*|ca|ca bệnh|chứng|biến cố|tham gia|từ chối|n phản hồi|người|o)$")
# cột đếm của bảng chéo không ghi N: «Nhóm bệnh», «Lần đo sau: có kết cục»
_COT_NHOM = re.compile(r"^(?:nhóm|lần đo)\s+\S")
#: «Tuổi (năm) (thiếu 3)» ở nhãn hàng của Bảng 1
_NHAN_THIEU = re.compile(r"\(thiếu (\d{1,3})\)")
_COT_DEM_THIEU = re.compile(r"^n (?:dùng )?\((?:thiếu|loại vì thiếu)\)$")
_COT_TY_LE_DON = re.compile(r"^(?:ước lượng|giá trị|kết quả)$")   # cột số đơn có thể chính là tử/mẫu của hàng
_COT_PHU = re.compile(r"tỷ lệ|tỉ lệ|tỷ suất|tỉ suất|%|\bci\b|\bktc\b")
_COT_KHAC = re.compile(
    r"^p\b|\bp\b|kiểm định|\bor\b|\brr\b|\bhr\b|\bpr\b|\bmd\b|\brd\b|\bsmd\b|β|beta|hệ số|ước lượng|sai số|\bse\b|"
    r"\bdf\b|bậc tự do|"
    r"số (?:câu|mục|nghiên cứu|bản ghi|nguồn|thử nghiệm|điểm|cụm|lần|chu kỳ|vòng|cột|tham số)|^k$|điểm|trung (?:bình|"
    r"vị)|độ lệch|"
    r"\bsd\b|vif|kappa|alpha|omega|\bicc\b|mốc|thời (?:gian|điểm)|ngưỡng|người-|ngày|tháng|năm|chi phí|qaly|icer|"
    r"nguồn|ghi chú|"
    r"cách tính|nội dung|mục|vòng|chu kỳ|phân loại|thay đổi|nhỏ nhất|lớn nhất|kỳ vọng|mong đợi|trọng số|xác suất|"
    r"biến cố (?:quan tâm|"
    r"cạnh tranh)|tứ phân vị|biện pháp|sai lệch|chiều|hướng|kết luận|giá trị|^câu$|giới hạn|đồng thuận|tương quan|"
    r"tác động|"
    r"chênh|hiệu|chạm (?:sàn|trần)|^biến$|tên cột|nghiên cứu|khu vực|khoảng phơi nhiễm|^e$|trên 1000")
_HANG_TONG = re.compile(r"^(?:tổng(?: cộng| số)?|toàn bộ|toàn mẫu|chung|cả hai(?: nhóm)?)$")


#: Bảng độ chính xác chẩn đoán: nhãn hàng → (tử, mẫu) theo bảng 2×2 (dt/at: dương thật, âm thật)
_HANG_CHAN_DOAN = {"độ nhạy": ("dt", "benh"), "độ đặc hiệu": ("at", "khong_benh"),
                   "giá trị tiên đoán dương": ("dt2", "duong"), "giá trị tiên đoán âm": ("at2", "am")}


def _chuan(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).replace("`", "").replace("*", "")).strip().casefold()


def tach_hang(d: str) -> List[str]:
    return [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", d.strip().strip("|"))]


def _ghep_hang(o: Sequence[str]) -> str:
    return "| " + " | ".join(x.replace("|", "\\|") for x in o) + " |"


def _nhom_nhan(nhan: str) -> Optional[str]:
    """Tiền tố biến của một mức «Giới: nam» ⇒ «giới» (các mức cùng tiền tố cộng thành một tổng)."""
    d, sep, _ = nhan.partition(": ")
    return _chuan(d) if sep else None


class Bang:
    """Một bảng Markdown đã đọc: loại từng cột, giá trị đếm từng ô, các tổng người đọc biết."""

    def __init__(self, dong: Sequence[str], k: int, ngu_canh: str = "", kiem: bool = False,
                 n_khoi: Optional[int] = None, con_lai: bool = False):
        self.k, self.kiem, self.ngu_canh, self.n_khoi, self.con_lai = k, kiem, ngu_canh, n_khoi, con_lai
        self.dau = tach_hang(dong[0])
        self.gach = dong[1] if len(dong) > 1 else ""
        self.hang = [tach_hang(d) for d in dong[2:]]
        rong = len(self.dau)
        self.hang = [(h + [""] * rong)[:rong] for h in self.hang]
        self.chuan_cot = [_chuan(x) for x in self.dau]
        self.loai = [self._loai_cot(j) for j in range(rong)]
        self.chua_do: List[str] = []
        self.o: Dict[tuple, Tuple[str, Optional[int]]] = {}   # (hàng, cột, phần) → (kiểu, số)
        self.muc: Dict[tuple, List[Dict[str, Any]]] = {}       # (hàng, cột) → danh sách mức
        self._doc_o()

    # ── loại cột ──
    def _loai_cot(self, j: int) -> str:
        c = self.chuan_cot[j]
        if j == 0:
            return "nhan"
        if _COT_CO_N.search(c):
            return "tong" if _COT_TONG.search(c) and len(self.dau) > 3 else "nhom"
        if _COT_TONG.search(c):
            return "tong"
        if _COT_DEM_THIEU.search(c):
            return "dem_thieu"
        if _COT_PHAN_SO.search(c):
            return "phan_so"
        if _COT_DEM.search(c):
            return "dem"
        o = [h[j] for h in self.hang]
        if any(_O_DEM_PT.match(x) or _O_DEM_TY_LE.match(x) for x in o):
            return "dem"
        if _COT_PHU.search(c):
            return "phu"
        if _COT_KHAC.search(c):
            return "khac"
        return "la"

    def _doc_o(self) -> None:
        for i, h in enumerate(self.hang):
            for j, x in enumerate(h):
                lo = self.loai[j]
                if lo in ("nhan", "phu", "khac") or not x or "[CẦN" in x:
                    continue
                ms = _tach_muc(x) if lo != "dem_thieu" else None
                if ms:
                    self.muc[(i, j)] = ms
                    for t, m in enumerate(ms):
                        self.o[(i, j, f"muc{t}")] = _doc_dem(m["dem"], self.k)
                    continue
                m = _O_PHAN_SO.match(x)
                if m:
                    self.o[(i, j, "tu")], self.o[(i, j, "mau")] = (_doc_dem(m.group(t), self.k) for t in ("tu", "mau"))
                    continue
                m = _O_DEM_PT.match(x) or _O_DEM_TY_LE.match(x)
                if m:
                    self.o[(i, j, "tu")] = _doc_dem(m.group("tu"), self.k)
                    continue
                m = _O_DEM_THIEU.match(x) if lo == "dem_thieu" else None
                if m:
                    self.o[(i, j, "tu")], self.o[(i, j, "thieu")] = (_doc_dem(m.group(t), self.k)
                                                                    for t in ("tu", "mau"))
                    continue
                m = _O_DEM.match(x)
                if not m:
                    continue
                if lo == "la":
                    if any((i2, j, "tu") in self.o or _O_DEM_PT.match(self.hang[i2][j])
                           for i2 in range(len(self.hang))):
                        pass
                    elif not self._cot_la_dem(j):
                        kieu, so = _doc_dem(x, self.k)
                        if kieu != "so" or 1 <= (so or 0) < self.k:
                            self.chua_do.append(f"cột «{self.dau[j]}», hàng «{h[0]}»: chưa biết «{x}» có phải số người")
                        continue
                self.o[(i, j, "thieu" if "thiếu" in _chuan(h[0]) else "tu")] = _doc_dem(x, self.k)

    def _cot_la_dem(self, j: int) -> bool:
        """Cột lạ của bảng chéo ⇒ cột đếm: bảng có cột hoặc hàng tổng cộng, hoặc tên cột là một nhóm người."""
        return (any(lo == "tong" for lo in self.loai) or bool(_COT_NHOM.search(self.chuan_cot[j]))
                or any(_HANG_TONG.match(_chuan(h[0])) for h in self.hang))

    def o_chan_doan(self) -> Dict[str, tuple]:
        """Ô của bảng độ chính xác chẩn đoán (bốn hàng k/n) theo vai trong bảng 2×2; không phải bảng đó ⇒ {}."""
        ra: Dict[str, tuple] = {}
        for i, h in enumerate(self.hang):
            for nhan, (tu, mau) in _HANG_CHAN_DOAN.items():
                if _chuan(h[0]).startswith(nhan):
                    j = next((j for j, lo in enumerate(self.loai) if lo == "phan_so" and (i, j, "mau") in self.o), None)
                    if j is not None:
                        ra[tu], ra[mau] = (i, j, "tu"), (i, j, "mau")
        return ra if len(ra) == 2 * len(_HANG_CHAN_DOAN) else {}

    def _qh_chan_doan(self, o: Mapping[str, tuple]) -> List[QuanHe]:
        """Bốn hàng cùng dựng từ một bảng 2×2: số dương thật ở hai hàng là một, hai cặp mẫu số cùng cộng ra N."""
        n = self.n_khoi or (None if self.kiem else self._hang_so([o["benh"], o["khong_benh"]]))
        qh: List[QuanHe] = [({o["dt"]: 1, o["dt2"]: -1}, 0), ({o["at"]: 1, o["at2"]: -1}, 0),
                            ({o["benh"]: 1, o["khong_benh"]: 1, o["duong"]: -1, o["am"]: -1}, 0),
                            ({o["dt"]: 1, o["khong_benh"]: 1, o["at"]: -1, o["duong"]: -1}, 0)]
        if n:
            qh += [({o["benh"]: 1, o["khong_benh"]: 1}, n), ({o["duong"]: 1, o["am"]: 1}, n)]
        return [(he, h) for he, h in qh if self._kha_di(he, h)]

    # ── các tổng người đọc biết ──
    def quan_he(self) -> List[QuanHe]:
        """Các phương trình tổng. Khi dựng: chỉ nhận tổng KHỚP số gốc. Khi kiểm (đã che): nhận tổng còn khả dĩ."""
        cd = self.o_chan_doan()
        if cd:
            return self._qh_chan_doan(cd)
        ds: List[Tuple[List[tuple], Optional[int], Optional[tuple]]] = []   # (các ô cộng, hằng số, ô tổng)
        dem = [j for j, lo in enumerate(self.loai) if lo in ("dem", "nhom", "la", "phan_so")]
        tong = [j for j, lo in enumerate(self.loai) if lo == "tong"]
        hang_tong = [i for i, h in enumerate(self.hang) if _HANG_TONG.match(_chuan(h[0]))]
        thuong = [i for i in range(len(self.hang)) if i not in hang_tong]
        for i in range(len(self.hang)):
            for jt in tong:
                for phan in ("tu", "mau"):
                    o = [(i, j, phan) for j in dem if (i, j, phan) in self.o]
                    if (i, jt, phan) in self.o and len(o) >= 2:
                        ds.append((o, None, (i, jt, phan)))
                if (i, jt) in self.muc:      # từng mức qua các nhóm
                    for t, m in enumerate(self.muc[(i, jt)]):
                        o = [(i, j, f"muc{t2}") for j in dem for t2, m2 in enumerate(self.muc.get((i, j), []))
                             if m2["ten"] == m["ten"]]
                        if len(o) >= 2:
                            ds.append((o, None, (i, jt, f"muc{t}")))
        for (i, j), ms in self.muc.items():
            ds.append(([(i, j, f"muc{t}") for t in range(len(ms))], self._tong_muc(i, j), None))
        for j in dem + tong:
            for it in hang_tong:
                o = [(i, j, "tu") for i in thuong if (i, j, "tu") in self.o]
                if (it, j, "tu") in self.o and len(o) >= 2:
                    ds.append((o, None, (it, j, "tu")))
            n_cot = self._n_cot(j)
            nhom: Dict[Any, List[int]] = {}
            for i in thuong:
                nhom.setdefault(_nhom_nhan(self.hang[i][0]), []).append(i)
            cum = [ds_i for ten, ds_i in nhom.items() if ten is not None and len(ds_i) >= 2]
            if len(thuong) >= 2 and len(nhom) == 1:
                cum = [thuong]
            for ds_i in cum:
                o = [(i, j, "tu") for i in ds_i if (i, j, "tu") in self.o]
                if len(o) < 2:
                    continue
                if self.loai[j] == "phan_so":
                    # các mức của một biến: tổng tử và tổng mẫu công bố ở nơi khác
                    if self.chuan_cot[0].startswith("mức"):
                        ds += [(o, self._hang_so(o), None), ([(i, j, "mau") for i, _, _ in o],
                                                            self._hang_so([(i, j, "mau") for i, _, _ in o]), None)]
                else:
                    tong_muc = (n_cot - self._so_thieu_in_ra(ds_i, j) if n_cot is not None else
                                self._hang_so(o) if self.loai[j] == "la" else None)
                    mau = self._mau_chung(o)       # tỷ lệ in cạnh nói đúng mẫu số hơn N của cột
                    ds.append((o, tong_muc if mau is None else mau, None))
        # bảng cặp trước–sau: tỷ lệ mỗi lần đo cho ra tổng hàng
        if any(c.startswith("lần đo") for c in self.chuan_cot):
            for i in thuong:
                o = [(i, j, "tu") for j in dem if (i, j, "tu") in self.o]
                if len(o) >= 2:
                    ds.append((o, self._hang_so(o), None))
        ra: List[QuanHe] = []
        for o, hang_so, o_tong in ds:
            if hang_so is None and o_tong is None:
                continue
            he = dict.fromkeys(o, 1)
            if o_tong is not None:
                he[o_tong] = -1
                hang_so = 0
            if self._kha_di(he, hang_so):
                ra.append((he, hang_so))
        return ra if self.kiem else ra + self.bu_nhau()

    def _so_thieu_in_ra(self, hang: Sequence[int], j: int) -> int:
        """Số người thiếu dữ liệu của một biến mà bảng in ra (hàng «…: thiếu dữ liệu»), 0 khi không in hoặc ghi «< k».
        27/12/2026: bảng ghi «Cuối chiều < 5» cạnh 13, 7, 6 người và 59 người thiếu trên N = 87, ai cũng trừ ra 2."""
        o = [self.o[(i, j, "thieu")] for i in hang if (i, j, "thieu") in self.o]
        return sum(so for kieu, so in o if kieu == "so" and so is not None and so >= self.k)

    def _mau_chung(self, o: Sequence[tuple]) -> Optional[int]:
        """Tổng số người của các mức mà tỷ lệ in cạnh số đếm cho biết: 13 (46,4%) và 7 (25,0%) đều trên 28 người, dù N
        của cột là 87. Các tỷ lệ không cùng một mẫu số (tỷ lệ theo hàng, câu chọn nhiều đáp án) ⇒ None."""
        lo, hi = 0, 0
        for i, j, phan in o:
            so = self.o[(i, j, phan)][1]
            ds = _mau_tu_ty_le(so, self._ty_le_canh(i, j)) if so else ()
            if ds:
                lo, hi = max(lo, ds[0]), min(hi or ds[-1], ds[-1])
        if not hi or lo > hi:
            return None
        if self.kiem:
            return lo if lo == hi else None
        tong = self._hang_so(o)
        return tong if tong is not None and lo <= tong <= hi else None

    def bu_nhau(self) -> List[QuanHe]:
        """Hai hàng cùng mẫu số có thể là «có» và «không» của một nhóm: a + b = N. Khi dựng, số thật cho biết đúng hay
        không. Khi kiểm thì chỉ là ĐOÁN: cổng bỏ cặp trái với các tổng, rồi xét riêng từng cặp, không trộn (26/12/2026:
        hai bàn khám cùng 40 người bị đoán là bù nhau ⇒ cổng báo sai trên chính bài đã che đúng)."""
        ra: List[QuanHe] = []
        thuong = [i for i, h in enumerate(self.hang) if not _HANG_TONG.match(_chuan(h[0]))]
        for j in (j for j, lo in enumerate(self.loai) if lo == "phan_so" and not self.o_chan_doan()):
            for a, b in itertools.combinations(thuong, 2):
                ma, mb = self.o.get((a, j, "mau")), self.o.get((b, j, "mau"))
                if ma and ma == mb and ma[0] == "so" and (a, j, "tu") in self.o and (b, j, "tu") in self.o:
                    he: Dict[tuple, int] = {(a, j, "tu"): 1, (b, j, "tu"): 1}
                    if self._kha_di(he, ma[1] or 0):
                        ra.append((he, ma[1] or 0))
        return ra

    def _n_cot(self, j: int) -> Optional[int]:
        """Tổng số người của một cột: N ở đầu cột, hoặc n nêu ở tên bảng."""
        m = _COT_CO_N.search(self.chuan_cot[j])
        if m and not m.group("n").startswith("<"):
            return _i(m.group("n"))
        m = re.search(rf"\bn\s*=\s*({_SO})\b", self.ngu_canh, re.IGNORECASE)
        # n ở tên bảng chỉ là tổng của MỘT cột khi bảng có đúng một cột đếm (bảng chéo thì n là tổng cả bảng)
        return _i(m.group(1)) if m and sum(lo in ("dem", "nhom", "la") for lo in self.loai) == 1 else None

    def _hang_so(self, o: Sequence[tuple]) -> Optional[int]:
        """Khi dựng: tổng của chính các ô (coi như người đọc biết từ bảng khác). Khi kiểm: không biết ⇒ None."""
        gt = [self.o[x][1] for x in o if x in self.o and self.o[x][0] == "so"]
        return None if self.kiem or len(gt) != len(o) else sum(gt)   # type: ignore[arg-type]

    def _tong_muc(self, i: int, j: int) -> Optional[int]:
        if not self.kiem:
            return self._hang_so([(i, j, f"muc{t}") for t in range(len(self.muc[(i, j)]))])
        # khi kiểm: phần trăm của một mức còn in cho ra mẫu số; không suy được thì dùng N của cột
        for m in self.muc[(i, j)]:
            kieu, so = _doc_dem(m["dem"], self.k)
            if kieu == "so" and so and m["pt"] and float(m["pt"].replace(",", ".")) > 0:
                n = self._n_cot(j)
                pt = float(m["pt"].replace(",", "."))
                if n and abs(100 * so / n - pt) <= 0.51 * 10 ** -(len(re.split("[.,]", m["pt"])[1]) if re.search(
                        "[.,]", m["pt"]) else 0):
                    return n
        return self._n_cot(j)

    def _kha_di(self, he: Mapping[tuple, int], hang_so: int) -> bool:
        con, lo, hi, vo = hang_so, 0, 0, False
        for o, c in he.items():
            kieu, so = self.o[o]
            if kieu == "so":
                con -= c * so      # type: ignore[operator]
            elif kieu == "nho":
                lo, hi = (lo + c, hi + c * (self.k - 1)) if c > 0 else (lo + c * (self.k - 1), hi + c)
            elif c > 0:
                lo, vo = lo + c * self.k, True
            else:
                return True        # ô tổng bị ẩn: phương trình không cho biết gì thêm, luôn khả dĩ
        if not any(self.o[o][0] != "so" for o in he):
            return con == 0
        return lo <= con and (vo or con <= hi)

    # ── phần còn lại của nhóm ──
    def _ty_le_canh(self, i: int, j: int) -> Optional[Tuple[float, float]]:
        """(tỷ lệ, sai số làm tròn) in cạnh số đếm: trong chính ô «17 (85%)», hoặc ở cột tỷ lệ khi hàng có một ô đếm."""
        o = self.hang[i][j]
        m = _O_DEM_PT.match(o)
        if m:
            return _so_don(m.group("pt") + "%")
        m = _O_DEM_TY_LE.match(o)
        if m:
            return _so_don(m.group("pt"))
        if sum(x[0] == i and x[2] == "tu" for x in self.o) != 1:
            return None
        ds = [_so_don(x + ("%" if "%" in c and "%" not in x else ""))
              for x, c, lo in zip(self.hang[i], self.chuan_cot, self.loai) if lo == "phu"]
        return next((x for x in ds if x), None)

    def mau_so(self, o: tuple, n: int) -> Sequence[int]:
        """Các mẫu số người đọc suy ra được cho ô đếm «n người»: mẫu số hoặc tỷ lệ in cạnh số đếm, N của cột hay của
        biến. Tỷ lệ in cạnh không khớp N của cột (có người thiếu số liệu) thì theo tỷ lệ."""
        i, j, phan = o
        if phan in ("mau", "thieu"):
            return ()
        if (i, j, "mau") in self.o:
            kieu, so = self.o[(i, j, "mau")]
            return (so,) if kieu == "so" and so else ()
        if phan.startswith("muc"):
            pt, tong = self.muc[(i, j)][int(phan[3:])]["pt"], self._tong_muc(i, j)
            ds = _mau_tu_ty_le(n, _so_don(f"{pt}%") if pt else None)
        else:
            ds, tong = _mau_tu_ty_le(n, self._ty_le_canh(i, j)), self._n_cot(j)
        return (tong,) if tong and (not ds or tong in ds) else ds

    def _tong_ba_muc(self) -> Dict[tuple, List[Tuple[Optional[tuple], int]]]:
        """Ô đếm của bảng chéo → (ô tổng hoặc None, hằng số) của những hàng, cột có từ ba mức cộng thành tổng: 17, 2, 1
        trên tổng 20 vẫn lộ 3 người còn lại dù hai ô kia ghi «< 5». Hai mức thì mức kia đã là một ô, khỏi xét."""
        ra: Dict[tuple, List[Tuple[Optional[tuple], int]]] = {}
        for he, hang in () if self.o_chan_doan() else self.quan_he():
            cong, tru = [o for o, c in he.items() if c > 0], [o for o, c in he.items() if c < 0]
            if len(cong) >= 3 and all(o[2] == "tu" and self.loai[o[1]] != "phan_so" for o in cong):
                for o in cong:
                    ra.setdefault(o, []).append((tru[0] if tru else None, hang))
        return ra

    def cac_nhom(self, o: tuple, n: int,
                 ba_muc: Mapping[tuple, Sequence[Tuple[Optional[tuple], int]]]) -> List[Tuple[Optional[tuple], int]]:
        """(ô tổng hoặc None, số người còn lại) của mỗi nhóm mà ô đếm «n người» để lộ 1 đến k−1 người còn lại."""
        mau = (o[0], o[1], "mau")
        ds: List[Tuple[Optional[tuple], Sequence[int]]] = [(mau if mau in self.o else None, self.mau_so(o, n))]
        for t, hang in ba_muc.get(o, ()):
            kieu, so = self.o[t] if t else ("so", hang)
            ds.append((t, (so,) if kieu == "so" and so else ()))
        return [(t, con) for t, m in ds for con in [con_lai_it_nguoi(n, m, self.k)] if con]

    def _o_con_lai(self, gt: Mapping[tuple, int]) -> Tuple[Dict[tuple, int], List[QuanHe], set]:
        """Ô ảo N − n của mỗi ô đếm mà phần còn lại chỉ có 1 đến k−1 người, kèm phương trình n + (N − n) = N: in n cạnh
        N là người đọc trừ ra ngay, nên bộ giải coi nó như một ô nhỏ không bao giờ được in. Trả thêm các ô đếm đó."""
        ao: Dict[tuple, int] = {}
        qh: List[QuanHe] = []
        vi: set = set()
        ba_muc = self._tong_ba_muc() if self.con_lai else {}
        for o, n in gt.items() if self.con_lai else ():
            for t, con in self.cac_nhom(o, n, ba_muc):
                x = (o[0], o[1], f"{_CON}{o[2]}:{len(ao)}")
                ao[x] = con
                vi.add(o)
                qh.append(({o: 1, x: 1, t: -1}, 0) if t in gt else ({o: 1, x: 1}, n + con))
        return ao, qh, vi

    def hinh_chu_nhat(self, o: tuple) -> List[tuple]:
        """Bộ ba ô khép hình chữ nhật với ô `o` của bảng chéo (giữ nguyên mọi tổng hàng, tổng cột)."""
        i, j, p = o
        if p != "tu":
            return []
        cot = [x for x, lo in enumerate(self.loai) if lo in ("dem", "nhom", "la") and x != j]
        hang = [x for x, h in enumerate(self.hang) if x != i and not _HANG_TONG.match(_chuan(h[0]))]
        return [((i, j2, p), (i2, j, p), (i2, j2, p)) for i2 in hang for j2 in cot
                if all(x in self.o for x in ((i, j2, p), (i2, j, p), (i2, j2, p)))]

    # ════ CHE (chỉ dùng khi dựng) ════
    def _gop_nhom_muc(self, ten: Sequence[str], dem: Sequence[Mapping[str, int]]) -> List[List[str]]:
        """Gộp mức quá ít người, giống nhau ở mọi cột: biến thứ bậc gộp với mức liền kề ít người hơn; biến định danh gộp
        vào mức «khác» (chưa có thì các mức ít người nhất gộp với nhau). Dừng khi hết mức nhỏ hoặc chỉ còn hai mức (khi
        đó che, không gộp nữa vì gộp là mất cả biến)."""
        nhom = [[t] for t in ten]
        thu_bac = la_thu_bac(ten)

        def nho(g: List[str]) -> bool:
            return any(1 <= sum(d.get(t, 0) for t in g) < self.k for d in dem)

        def tong(g: List[str]) -> int:
            return sum(d.get(t, 0) for d in dem for t in g)

        def ngoai(g: List[str]) -> bool:
            return any(_NGOAI_THANG.match(_chuan(t).split(": ")[-1]) for t in g)

        while len(nhom) > 2 and any(map(nho, nhom)):
            i = min((x for x, g in enumerate(nhom) if nho(g)), key=lambda x: tong(nhom[x]))
            khac = [x for x, g in enumerate(nhom)
                    if x != i and any(_LA_KHAC.match(_chuan(t).split(": ")[-1]) for t in g)]
            ung = ([x for x in (i - 1, i + 1) if 0 <= x < len(nhom)] if thu_bac else
                   khac or [x for x in range(len(nhom)) if x != i])
            if not ngoai(nhom[i]):      # «G4» gộp với «G3b», không gộp với «Chưa có creatinin dùng được»
                ung = [x for x in ung if not ngoai(nhom[x])] or ung
            j = min(ung, key=lambda x: tong(nhom[x]))
            a, b = sorted((i, j))
            nhom[a] = nhom[a] + nhom[b]
            del nhom[b]
        return nhom

    def gop(self) -> List[Dict[str, Any]]:
        """Gộp mức ở ô nhiều mức (Bảng 1) và ở bảng một chiều; trả nhật ký."""
        nk: List[Dict[str, Any]] = []
        for i in sorted({i for i, _ in self.muc}):
            cot = [j for x, j in self.muc if x == i]
            if any(self.o[(i, j, f"muc{t}")][0] != "so" for j in cot for t in range(len(self.muc[(i, j)]))):
                continue
            dem = [{m["ten"]: _i(m["dem"]) for m in self.muc[(i, j)]} for j in cot]
            ten = list(dict.fromkeys(m["ten"] for j in cot for m in self.muc[(i, j)]))
            if len(ten) > MUC_TOI_DA and any(1 <= n < self.k for d in dem for n in d.values()):
                # biến gần như mỗi người một mức (mã hồ sơ, ngày): gộp từng cặp không còn nghĩa ⇒ không kể mức nào
                for j, d in zip(cot, dem):
                    self.hang[i][j] = f"{AN} ({len(d)} mức, có mức dưới {self.k} người)"
                nk.append({"hang": self.hang[i][0], "cach": f"{AN} mọi mức", "o": f"{len(ten)} mức"})
                continue
            nhom = self._gop_nhom_muc(ten, dem)
            if len(nhom) == len(ten):
                continue
            for j, d in zip(cot, dem):
                pt = next((m["pt"] for m in self.muc[(i, j)] if m["pt"]), "0")
                n = sum(d.values())
                self.hang[i][j] = "; ".join(f"{_hoac(g)}: {_v(s)} ({_pt_nhu(pt, s / n if n else 0)}%)"
                                            for g in nhom for s in [sum(d.get(t, 0) for t in g)] if s or len(g) > 1
                                            or g[0] in d)
            nk += [{"hang": self.hang[i][0], "cach": "gộp mức", "o": _hoac(g)} for g in nhom if len(g) > 1]
        nk += self._gop_hang() or self._gop_hang_phan_so() or self._gop_bang_cheo()
        if nk:
            self.chuan_cot = [_chuan(x) for x in self.dau]
            self.loai = [self._loai_cot(j) for j in range(len(self.dau))]
            self.o, self.muc, self.chua_do = {}, {}, []
            self._doc_o()
        return nk

    def _gop_hang(self) -> List[Dict[str, Any]]:
        dem = [j for j, lo in enumerate(self.loai) if lo == "dem"]
        if (not self.chuan_cot[0].startswith("mức") or len(dem) != 1 or set(self.loai) - {"nhan", "dem", "phu"}
                or len(self.hang) < 3 or any(_HANG_TONG.match(_chuan(h[0])) for h in self.hang)
                or any(self.o.get((i, dem[0], "tu"), ("", None))[0] != "so" for i in range(len(self.hang)))):
            return []
        j = dem[0]
        ten = [h[0] for h in self.hang]
        if len(set(ten)) != len(ten):
            return []
        d = {h[0]: _i(h[j]) for h in self.hang}
        nhom, n = self._gop_nhom_muc(ten, [d]), sum(d.values())
        if len(nhom) == len(ten):
            return []
        cu, moi, nk = {h[0]: h for h in self.hang}, [], []
        for g in nhom:
            if len(g) == 1:
                moi.append(cu[g[0]])
                continue
            nhan = _nhan_gop(g)
            s = sum(d[t] for t in g)
            h = [nhan]
            for x in range(1, len(self.dau)):
                mau = cu[g[0]][x]
                h.append(_v(s) if x == j else _ty_le_nhu(mau, s / n if n else 0) if _TY_LE_DON.match(mau) else
                         _ktc_gop([(cu[t][x], d[t], n) for t in ten], s, n) if n else TRONG)
            moi.append(h)
            nk.append({"hang": nhan, "cach": "gộp mức", "o": nhan})
        self.hang = moi
        return nk

    def _gop_hang_phan_so(self) -> List[Dict[str, Any]]:
        """Bảng «Mức | n/N | Tỷ lệ | KTC» của một hay nhiều biến: mức có MẪU SỐ dưới k người gộp với mức liền kề (hoặc
        mức «khác») của cùng biến, như ở Bảng 1. 27/12/2026: một mức 4 người làm ba mức kia thành «không nêu» mà nhóm 4
        người vẫn tính ra được từ N của bài. Tử số nhỏ trên mẫu số đủ người thì không gộp, ô đó ghi «< k/N»."""
        cot = [j for j, lo in enumerate(self.loai) if lo == "phan_so"]
        if (not self.chuan_cot[0].startswith("mức") or len(cot) != 1 or set(self.loai) - {"nhan", "phan_so", "phu"}
                or any(_HANG_TONG.match(_chuan(h[0])) for h in self.hang)):
            return []
        so: List[Tuple[int, int]] = []
        for i in range(len(self.hang)):
            tu, mau = (self.o.get((i, cot[0], p), ("", None)) for p in ("tu", "mau"))
            if tu[0] != "so" or mau[0] != "so":
                return []
            so.append((tu[1] or 0, mau[1] or 0))
        moi, nk = [], []
        for _, nhom_hang in itertools.groupby(range(len(self.hang)), key=lambda i: _nhom_nhan(self.hang[i][0])):
            ds = list(nhom_hang)
            vi = {self.hang[i][0]: i for i in ds}
            if len(vi) != len(ds):      # hai hàng cùng nhãn: không biết hàng nào là mức nào
                moi += [self.hang[i] for i in ds]
                continue
            for g in self._gop_nhom_muc(list(vi), [{t: so[i][1] for t, i in vi.items()}]):
                goc = self.hang[vi[g[0]]]
                if len(g) == 1:
                    moi.append(goc)
                    continue
                n, mau = (sum(so[vi[t]][x] for t in g) for x in (0, 1))
                h = [_nhan_gop(g)]
                for j in range(1, len(self.dau)):
                    h.append(f"{_v(n)}/{_v(mau)}" if j == cot[0] else
                             _ty_le_nhu(goc[j], n / mau) if _TY_LE_DON.match(goc[j]) else
                             _ktc_gop([(x[j], *so[i]) for i, x in enumerate(self.hang)], n, mau))
                moi.append(h)
                nk.append({"hang": h[0], "cach": "gộp mức", "o": h[0]})
        self.hang = moi
        return nk

    def _gop_bang_cheo(self) -> List[Dict[str, Any]]:
        """Bảng chéo có hàng và cột tổng: hàng hoặc cột có TỔNG dưới k người gộp với hàng, cột liền kề (27/12/2026: một
        mức 2 người làm 14/20 ô của bảng thành «không nêu» mà vẫn tính ngược được)."""
        tong = [j for j, lo in enumerate(self.loai) if lo == "tong"]
        it = [i for i, h in enumerate(self.hang) if _HANG_TONG.match(_chuan(h[0]))]
        cot = [j for j, lo in enumerate(self.loai) if lo in ("dem", "nhom", "la")]
        if (not self.chuan_cot[0].startswith("mức") or len(tong) != 1 or it != [len(self.hang) - 1] or len(cot) < 2
                or len(cot) + 2 != len(self.dau)):
            return []
        so = {(i, j): self.o.get((i, j, "tu"), ("", None)) for i in range(len(self.hang)) for j in (*cot, tong[0])}
        ten_h, ten_c = [h[0] for h in self.hang[:-1]], [self.dau[j] for j in cot]
        if any(x[0] != "so" for x in so.values()) or len(set(ten_h)) != len(ten_h) or len(set(ten_c)) != len(ten_c):
            return []
        nh = self._gop_nhom_muc(ten_h, [{t: so[(i, tong[0])][1] for i, t in enumerate(ten_h)}])
        nc = self._gop_nhom_muc(ten_c, [{t: so[(it[0], j)][1] for j, t in zip(cot, ten_c)}])
        if len(nh) == len(ten_h) and len(nc) == len(ten_c):
            return []
        n_ca = so[(it[0], tong[0])][1]
        vi_h, vi_c = {t: i for i, t in enumerate(ten_h)}, dict(zip(ten_c, cot))

        def o(gh: Sequence[int], gc: Sequence[int]) -> str:
            if len(gh) == len(gc) == 1:
                return self.hang[gh[0]][gc[0]]
            return _o_gop(self.hang[gh[0]][gc[0]], sum(so[(i, j)][1] for i in gh for j in gc), n_ca)

        hang = [([vi_h[t] for t in g], _nhan_gop(g)) for g in nh] + [([it[0]], self.hang[it[0]][0])]
        cot_moi = [([vi_c[t] for t in g], _nhan_gop(g)) for g in nc] + [([tong[0]], self.dau[tong[0]])]
        moi = [[nhan, *(o(gh, gc) for gc, _ in cot_moi)] for gh, nhan in hang]
        self.dau, self.hang = [self.dau[0], *(nhan for _, nhan in cot_moi)], moi
        self.gach = "|" + "---|" * len(self.dau)
        return [{"hang": _nhan_gop(g), "cach": f"gộp {ten}", "o": _nhan_gop(g)}
                for ds, ten in ((nh, "hàng"), (nc, "cột")) for g in ds if len(g) > 1]

    def tong_da_biet(self, da_in: Mapping[str, int]) -> Dict[tuple, int]:
        """Ô tổng của bảng chéo mà số đã in ở một bảng khác cùng nhãn mức ({nhãn: n}) — bỏ ở đây cũng không giấu
        được. Bảng một cột đếm là nơi in ra các số đó, không phải bảng chéo. Bảng chéo in số trần thì cột nhóm mang
        nhãn lạ («A1»), nhận ra nhờ có từ hai cột như vậy bên cạnh cột tổng (27/12/2026)."""
        ra: Dict[tuple, int] = {}
        la = {j for _, j, phan in self.o if phan == "tu" and self.loai[j] == "la"}
        if sum(lo in ("dem", "nhom", "tong") for lo in self.loai) == 1 and len(la) < 2:
            return ra
        for (i, j, phan) in self.o:
            hang_tong = bool(_HANG_TONG.match(_chuan(self.hang[i][0])))
            if phan == "tu" and (self.loai[j] == "tong") != hang_tong:
                n = da_in.get(self.chuan_cot[j] if hang_tong else _chuan(self.hang[i][0]))
                if n is not None:
                    ra[(i, j, phan)] = n
        return ra

    def tong_qua_nhom(self, da_in: Mapping[str, int]) -> List[QuanHe]:
        """Bảng so các nhóm chia trọn mẫu, không có cột tổng: các nhóm của một mức cộng lại là số người của mức đó ở
        bảng một chiều. 27/12/2026: cột «đủ dữ liệu» in 92 người, Bảng 1 in 94, nên «< 5» ở cột «thiếu dữ liệu» là 2.
        Có một hàng đủ số mà không khớp ⇒ các nhóm không chia trọn mẫu ⇒ []; không hàng nào kiểm được ⇒ []."""
        cot = [j for j, lo in enumerate(self.loai) if lo == "nhom"]
        if len(cot) < 2 or "tong" in self.loai:
            return []
        ra: List[QuanHe] = []
        khop = False
        for i, h in enumerate(self.hang):
            n, o = da_in.get(_chuan(h[0])), [(i, j, "tu") for j in cot if (i, j, "tu") in self.o]
            if n is None or 1 <= n < self.k or len(o) != len(cot):   # tổng dưới k thì bảng một chiều cũng che
                continue
            he = dict.fromkeys(o, 1)
            if not self._kha_di(he, n):
                return []
            khop = khop or all(self.o[x][0] == "so" for x in o)
            ra.append((he, n))
        return ra if khop else []

    def muc_da_in(self) -> Dict[str, int]:
        """{nhãn mức: số người} mà bảng MỘT cột đếm in ra (bảng một chiều, Bảng 1 một nhóm). Chỉ đọc đúng cột đó: bảng
        chéo in số trần từng bị đọc thành bảng một chiều, số của cột cuối đè lên tổng của hàng (27/12/2026)."""
        cot = [j for j, lo in enumerate(self.loai) if lo in ("dem", "nhom", "tong")]
        if len(cot) != 1:
            return {}
        ra = {_chuan(self.hang[i][0]): so for (i, j, phan), (kieu, so) in self.o.items()
              if phan == "tu" and kieu == "so" and j == cot[0]}
        for (i, j), ms in ((o, m) for o, m in self.muc.items() if o[1] == cot[0]):
            ten = _chuan(re.sub(r"\s*\(thiếu[^()]*\)", "", self.hang[i][0]))
            ra.update({f"{ten}: {_chuan(m['ten'])}": self.o[(i, j, f"muc{t}")][1] for t, m in enumerate(ms)
                       if self.o[(i, j, f"muc{t}")][0] == "so"})
        return ra  # type: ignore[return-value]

    def che(self, bo_tong: bool = False, da_in: Optional[Mapping[str, int]] = None
            ) -> Tuple[List[Dict[str, Any]], List[tuple]]:
        """Che ô nhỏ và ô ẩn thêm. `bo_tong`: SAP chọn bỏ tổng hàng, tổng cột; `da_in`: số từng mức đã in ở bảng khác.
        Trả (nhật ký, ô vẫn tính ngược được)."""
        gt = {o: so for o, (kieu, so) in self.o.items() if kieu == "so" and o[2] != "thieu"}
        che = {o: "nho" for o, (kieu, so) in self.o.items()
               if kieu == "so" and o[2] == "thieu" and 1 <= so < self.k}  # type: ignore[operator]
        tong_tran = {j for j, lo in enumerate(self.loai) if lo == "tong" and not _COT_CO_N.search(self.chuan_cot[j])}
        hang_tong = {i for i, h in enumerate(self.hang) if _HANG_TONG.match(_chuan(h[0]))}
        # tổng cả bảng (N) luôn được in; tổng hàng, tổng cột giữ hay bỏ theo SAP
        cd = self.o_chan_doan()
        luon = [o for o in gt if (o[2] == "mau" and not cd) or (o[0] in hang_tong and o[1] in tong_tran)]
        luon += self.tong_da_biet(da_in or {})      # đã in ở bảng khác thì ẩn ở đây không giấu được gì
        co_dinh = luon if bo_tong else [*luon, *(o for o in gt if o[1] in tong_tran or o[0] in hang_tong)]
        # cột tổng có N ở đầu (Bảng 1) rẻ hơn ô của một nhóm: ẩn tổng thì hai nhóm vẫn so được với nhau
        gia = {o: 0.5 for o in gt if self.loai[o[1]] == "tong" or o[0] in hang_tong}
        # bảng chẩn đoán: bỏ số người test dương/âm trước, giữ số người bệnh và không bệnh (STARD 2015 mục 20)
        gia.update({cd[x]: g for x, g in (("duong", 0.5), ("am", 0.5), ("benh", 3), ("khong_benh", 3)) if x in cd})
        ao, qh_ao, vi_con_lai = self._o_con_lai(gt)
        qh, du = self.quan_he() + self.tong_qua_nhom(da_in or {}) + qh_ao, {**gt, **ao}
        an_san = () if cd else vi_con_lai                           # bảng chẩn đoán để bộ giải chọn ô rẻ nhất
        che_so, con = chon_o_che(du, qh, self.k, co_dinh, gia, self.hinh_chu_nhat, an_san)
        if con:     # giữ mọi tổng thì không giấu được ô nhỏ (hàng chỉ còn ô 0) ⇒ bỏ cả tổng hàng, tổng cột
            che_so, con = chon_o_che(du, qh, self.k, luon, gia, self.hinh_chu_nhat, an_san)
        che.update({o: v for o, v in che_so.items() if o not in ao})
        nk = []
        for (i, j, phan), v in sorted(che.items(), key=str):
            nk.append({"hang": self.hang[i][0], "cot": self.dau[j], "cach": f"ghi «< {self.k}»" if v == "nho" else
                       f"ghi «{AN}» vì phần còn lại của nhóm dưới {self.k} người" if (i, j, phan) in vi_con_lai else
                       f"ghi «{AN}» để không tính ngược được ô dưới {self.k} người",
                       **({"o": self.muc[(i, j)][int(phan[3:])]["ten"]} if phan.startswith("muc") else {})})
        for (i, j) in {(i, j) for i, j, _ in che}:
            self.hang[i][j] = self._viet_o(i, j, che)
        for i in {o[0] for o in che if o[2] != "thieu"}:
            if any(self.loai[o[1]] != "tong" or len(self.dau) <= 3 for o in che if o[0] == i):
                for j, lo in enumerate(self.loai):
                    if (lo == "phu" and re.search(r"\d", self.hang[i][j])) or self._la_ty_le_cua_hang(i, j):
                        self.hang[i][j] = TRONG
        for h in self.hang:  # 27/12/2026: câu văn ghi «< 5 người thiếu số đo» mà nhãn hàng còn «(thiếu 3)»
            goc = h[0]
            h[0] = _NHAN_THIEU.sub(lambda m: f"(thiếu < {self.k})" if 1 <= int(m[1]) < self.k else m[0], goc)
            if h[0] != goc:
                nk.append({"hang": h[0], "cot": self.dau[0], "cach": f"ghi «< {self.k}»"})
        return nk, con

    def _la_ty_le_cua_hang(self, i: int, j: int) -> bool:
        """Ô số đơn (vd cột «Ước lượng») chính là tử/mẫu của hàng, hoặc là tỷ số thô của hai nhóm in cùng hàng: ô đếm đã
        che thì con số này trả lại đúng ô đó."""
        x = _so_don(self.hang[i][j]) if self.loai[j] == "khac" else None
        if self.loai[j] == "khac" and _khop_ty_so_tho(self.chuan_cot[j], self.hang[i][j], self._hai_nhom(i), self.k):
            return True
        if x is None:
            return False
        for (i2, j2, phan), (_, tu) in self.o.items():
            mau = self.o.get((i2, j2, "mau"), ("", None))[1]
            if i2 == i and phan == "tu" and tu is not None and mau and abs(x[0] - tu / mau) <= x[1]:
                return True
        return False

    def _hai_nhom(self, i: int) -> List[Tuple[Tuple[str, Optional[int]], Tuple[str, Optional[int]]]]:
        """[(tử, mẫu)] của hàng khi hàng in đúng hai ô «có kết cục/số người»; khác thế ⇒ []."""
        cap = [(self.o[o], self.o[(i, o[1], "mau")]) for o in sorted(self.o, key=str)
               if o[0] == i and o[2] == "tu" and (i, o[1], "mau") in self.o]
        return cap if len(cap) == 2 else []

    def _viet_o(self, i: int, j: int, che: Mapping[tuple, str]) -> str:
        def chu(phan: str) -> Optional[str]:
            v = che.get((i, j, phan))
            return f"< {self.k}" if v == "nho" else AN if v == "an" else None

        cu = self.hang[i][j]
        if (i, j) in self.muc:
            ra = []
            for t, m in enumerate(self.muc[(i, j)]):
                c = chu(f"muc{t}")
                ra.append(f"{m['ten']}: {c}" if c else f"{m['ten']}: {m['dem']} ({m['pt']}%)")
            return "; ".join(ra)
        m = _O_PHAN_SO.match(cu)
        if m:
            return f"{chu('tu') or m.group('tu')}/{chu('mau') or m.group('mau')}"
        m = _O_DEM_THIEU.match(cu) if self.loai[j] == "dem_thieu" else None
        if m:
            return f"{chu('tu') or m.group('tu')} ({chu('thieu') or m.group('mau')})"
        return chu("tu") or chu("thieu") or cu

    def ghi(self) -> List[str]:
        return [_ghep_hang(self.dau), self.gach, *map(_ghep_hang, self.hang)]


_TY_LE_DON = re.compile(r"^\d+(?:[.,]\d+)?\s*%?$")


def _so_don(o: str) -> Optional[Tuple[float, float]]:
    """(tỷ lệ, sai số làm tròn) của một ô chỉ có một số lẻ hoặc phần trăm; không phải ⇒ None."""
    m = re.fullmatch(r"(\d+)(?:[.,](\d+))?\s*(%?)", o.strip())
    if not m or not (m.group(2) or m.group(3)):
        return None
    le, tram = len(m.group(2) or ""), 100 if m.group(3) else 1
    return float(f"{m.group(1)}.{m.group(2) or 0}") / tram, 0.51 * 10 ** -le / tram


def _tu_con_lai(mau: Optional[int], k: int) -> Sequence[int]:
    """Các tử số «không nêu» khả dĩ khi biết phần còn lại của nhóm `mau` người có từ 1 đến k−1 người."""
    return range(max(k, mau - k + 1), mau) if mau else ()


def _tra_lai_o(x: Tuple[float, float], tu: Tuple[str, Optional[int]], mau: Tuple[str, Optional[int]], k: int,
               con_lai: bool = False) -> bool:
    """Tỷ lệ còn in cạnh ô che có trả lại đúng tử hoặc mẫu không (tử, mẫu dạng (kiểu, số) của `_doc_dem`). `con_lai`:
    SAP che cả phần còn lại của nhóm ⇒ xét thêm tử số «không nêu»."""
    p, sai = x
    if not 0 < p <= 1:
        return False
    if tu[0] == "so":
        n = (tu[1] or 0) / p
        return n > 0 and mau[0] != "so" and abs(n - round(n)) <= n * sai / p
    if con_lai and tu[0] == "an" and mau[0] == "so":
        return any(abs(a / (mau[1] or 1) - p) <= sai for a in _tu_con_lai(mau[1], k))
    ds_mau = [mau[1]] if mau[0] == "so" and mau[1] else range(1, k) if mau[0] == "nho" else []
    return any(abs(a / b - p) <= sai for b in ds_mau for a in range(1, k) if a <= b)


_COT_TY_SO_THO = re.compile(r"\b(or|pr|rr|rd)\b")


def _khop_ty_so_tho(cot: str, o: str, cap: Sequence[Tuple[Tuple[str, Optional[int]], Tuple[str, Optional[int]]]],
                    k: int, con_lai: bool = False) -> bool:
    """Ô OR, PR, RR, RD có đúng là tỷ số thô của hai nhóm in cùng hàng không. Ô còn số thì so thẳng; ô đã ghi «< k» thì
    thử mọi số người từ 1 tới k − 1: có giá trị khớp tức là người đọc tính ngược được (24/12/2026: bảng đơn biến gộp
    che «< 5/40» mà để nguyên OR cạnh «30/60»). `con_lai`: tử số «không nêu» cạnh mẫu số đã in cũng được thử, trong
    khoảng phần còn lại có 1 đến k − 1 người."""
    m = _COT_TY_SO_THO.search(cot)
    x = _so_don(o.strip().lstrip("-−–"))
    if not m or x is None or len(cap) != 2 or all(z[0] == "an" for c in cap for z in c):
        return False
    v = -x[0] if o.strip()[:1] in "-−–" else x[0]

    def kha_di(z: Tuple[str, Optional[int]], mau: Optional[Tuple[str, Optional[int]]] = None) -> Sequence[int]:
        if con_lai and mau and z[0] == "an" and mau[0] == "so":
            return _tu_con_lai(mau[1], k)
        return [z[1]] if z[0] == "so" and z[1] is not None else range(1, k) if z[0] == "nho" else []

    for (a, n), (b, l0) in (cap, cap[::-1]):
        for a1 in kha_di(a, n):
            for n1 in kha_di(n):
                for b1 in kha_di(b, l0):
                    for l1 in kha_di(l0):
                        if not (0 < a1 <= n1 and 0 < b1 <= l1):
                            continue
                        if m[1] == "or":
                            if a1 == n1 or b1 == l1:
                                continue
                            t = a1 * (l1 - b1) / (b1 * (n1 - a1))
                        else:
                            t = a1 / n1 - b1 / l1 if m[1] == "rd" else (a1 / n1) / (b1 / l1)
                        if abs(t - v) <= x[1]:
                            return True
    return False


_LA_KHAC = re.compile(r"khác\b")
#: hàng không phải một bậc của thang: «Chưa có creatinin dùng được», «Không phân loại được», «Thiếu»
_NGOAI_THANG = re.compile(r"(?:chưa (?:có|làm|đo|rõ|xác định)|không (?:có|làm|đo|rõ|phân loại|xác định|biết|trả lời|"
                          r"ghi nhận|áp dụng)|thiếu)\b")
_DAU_THU_BAC = re.compile(r"^[\d.,<>≥≤–-]+|\b[ivx]+$|<|≥|≤|>|\b(?:rất|kém|trung bình|khá|tốt|nhẹ|vừa|nặng|thấp|cao|ít|"
                          r"nhiều|dưới|trên|từ|"
                          r"đến|độ|giai đoạn|bậc|mức|tiểu học|trung học|trung cấp|cao đẳng|đại học|hài lòng|đồng ý|"
                          r"bao giờ|đôi khi|"
                          r"thường xuyên|tuổi|lần|năm|tháng)\b")


def la_thu_bac(ten: Sequence[str]) -> bool:
    """Các mức có thứ tự hay không, đoán từ nhãn: ít nhất một nửa mang dấu thứ bậc (số, khoảng, «rất», «nhẹ», «độ»…)."""
    nhan = [_chuan(t).split(": ")[-1] for t in ten]
    return 2 * sum(bool(_DAU_THU_BAC.search(x)) for x in nhan) >= len(nhan)


def _hoac(ds: Sequence[str]) -> str:
    """Tên mức gộp: «A hoặc B»; quá sáu mức thì chỉ nêu số mức đã gộp."""
    if len(ds) > 6:
        return f"{len(ds)} mức gộp lại"
    return ds[0] if len(ds) == 1 else ", ".join(ds[:-1]) + " hoặc " + ds[-1]


def _nhan_gop(g: Sequence[str]) -> str:
    """Nhãn của các mức đã gộp; các mức cùng tiền tố biến thì tiền tố nói một lần: «Giới: nam hoặc khác»."""
    dau = {t.partition(": ")[0] for t in g if ": " in t}
    if len(g) > 1 and len(dau) == 1 and all(": " in t for t in g):
        return f"{next(iter(dau))}: " + _hoac([t.partition(": ")[2] for t in g])
    return _hoac(g)


#: ô khoảng tin cậy của một tỷ lệ: «38,1–51,3%»
_O_KTC = re.compile(r"^(\d+(?:[.,]\d+)?)–(\d+(?:[.,]\d+)?)%$")
_O_DEM_PT_KTC = re.compile(rf"^({_SO}) \((\d+(?:[.,]\d+)?)%(?:; ((?:\d+(?:[.,]\d+)?)–(?:\d+(?:[.,]\d+)?)%))?\)$")


def _ktc_nhu(mau: str, ci: Sequence[Any]) -> str:
    """Khoảng tin cậy viết với đúng số chữ số lẻ và dấu thập phân của ô `mau`."""
    m = _O_KTC.match(mau)
    return f"{_pt_nhu(m[1], ci[0])}–{_pt_nhu(m[2], ci[1])}%" if m and None not in ci else TRONG


def _ktc_gop(cac_o: Sequence[Tuple[str, int, int]], n: int, mau: int) -> str:
    """KTC Wilson của hàng đã gộp, chỉ khi MỌI khoảng đang in ở cột đó đúng là Wilson của n/N cùng hàng; không ⇒ «—»."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415 — chỉ nạp khi phải gộp

    co = [(o, a, b) for o, a, b in cac_o if _O_KTC.match(o) and b]
    if not co or any(_ktc_nhu(o, PSB.wilson(a, b)) != o for o, a, b in co):
        return TRONG
    return _ktc_nhu(co[0][0], PSB.wilson(n, mau))


def _o_gop(mau: str, n: int, n_ca: int) -> str:
    """Ô đếm của bảng chéo sau khi gộp: số người, kèm tỷ lệ trên tổng và KTC Wilson khi ô mẫu in đúng con số đó."""
    m = _O_DEM_PT_KTC.match(mau)
    if not m or not n_ca or _pt_nhu(m[2], _i(m[1]) / n_ca) != m[2]:
        return _v(n)
    ktc = _ktc_gop([(m[3], _i(m[1]), n_ca)], n, n_ca) if m[3] else ""
    return f"{_v(n)} ({_pt_nhu(m[2], n / n_ca)}%" + (f"; {ktc}" if ktc not in ("", TRONG) else "") + ")"


def _pt_nhu(mau: str, p: float) -> str:
    """Viết 100·p với đúng số chữ số lẻ và dấu thập phân của `mau`."""
    m = re.search(r"[.,](\d+)", mau)
    s = f"{100 * p:.{len(m.group(1)) if m else 0}f}"
    return s.replace(".", ",") if m and "," in mau else s


def _ty_le_nhu(mau: str, p: float) -> str:
    if "%" in mau:
        return _pt_nhu(mau, p) + "%"
    m = re.search(r"[.,](\d+)", mau)
    s = f"{p:.{len(m.group(1)) if m else 3}f}"
    return s.replace(".", ",") if "," in mau else s


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4. CÂU VĂN
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
_CAU_PHAN_SO = re.compile(rf"(?<![\w./,<–-])(?P<a>{_SO})\s*/\s*(?P<b>{_SO})(?![\d/]|[.,]\d)"
                          r"(?P<kq>\s*=\s*\d+(?:[.,]\d+)?\s*%?)?(?P<ng>\s*\((?:[^()]|\([^()]*\))*\))?")
# tỷ lệ đứng trước phân số: «85,0% (17/20; KTC 95% 64,0–94,8)»
_CAU_PT_PHAN_SO = re.compile(rf"(?<![\w.,<–-])\d+(?:[.,]\d+)?\s*%\s*\(\s*(?P<a>{_SO})\s*/\s*(?P<b>{_SO})"
                             r"(?![\d/]|[.,]\d)(?:[^()]|\([^()]*\))*\)")
# tử số đã che mà tỷ lệ hoặc khoảng tin cậy của nó còn đứng cạnh
_LA_CON_LAI = re.compile(rf"\(?{AN}")       # chữ thay vì phần còn lại của nhóm: «không nêu/20», «(không nêu số người)»
_CAU_CHE_CON_TY_LE = re.compile(rf"(?:<\s*\d+|{AN})\s*/\s*(?:{_SO})\s*[=(]\s*\d+(?:[.,]\d+)?\s*%|"
                                rf"\d+(?:[.,]\d+)?\s*%\s*\(\s*(?:<\s*\d+|{AN})\s*/\s*(?:{_SO})")
_CAU_DEM_PT = re.compile(rf"(?<![\w./,<–-])(?P<n>{_SO})(?P<dv>\s+{_NGUOI})?\s*\((?P<pt>\d+(?:[.,]\d+)?)\s*%"
                         r"(?!\s*(?:CI|KTC|khoảng|PI))[^()]*\)")
_CAU_NGUOI = re.compile(rf"(?<![\w./,<≥≤>–-])(?P<n>\d+)(?P<dv>\s+(?:số\s+)?{_NGUOI})(?![\w-]|\s+(?:trích|đánh giá|"
                        rf"chấm|thu thập|"
                        r"đọc|rà|nhập|phản biện|lấy mẫu|điều tra|phỏng vấn|trên (?:một|mỗi)))")
_CAU_N = re.compile(r"(?<![\w`])(?P<kh>[nN])\s*=\s*(?P<n>\d+)(?![\d]|[.,]\d|\s*%)")
_CAU_SAU_HAI_CHAM = re.compile(r"(?P<dau>\b[Ss]ố (?:người|biến cố|ca|bệnh nhân|"
                               r"phiếu)[^:|.;\n]{0,60}:\s*)(?P<n>\d+)(?![\d/]|[.,]\d|\s*%)")
_NGOAI_LE_TRUOC = re.compile(r"(?:dưới|trên|mỗi|từ|tối thiểu|tối đa|ít nhất|nhiều nhất|không quá|đến|ngưỡng|"
                             r"trung bình|vượt|[<>≥≤=×]"
                             r"|trong số|cỡ)\s*$", re.IGNORECASE)
#: Chữ đứng ngay trước một phân số không phải số người: ngày tháng, số thứ tự bảng/hình/mục, tỷ lệ phân bổ
_NGAY_TRUOC = re.compile(r"(?:ngày|tháng|năm|quý|tuần|lần|bậc|điều|mục|khoản|phiên bản|tỷ lệ phân bổ|theo|bảng|hình|"
                         r"phụ lục|"
                         r"chương|trang|giai đoạn|pha|loại|độ|nhóm|§)\s*$", re.IGNORECASE)
#: Số thứ tự của một phần: «Phần 3 phiếu» là phần thứ ba của phiếu hỏi, không phải ba phiếu
_SO_THU_TU_TRUOC = re.compile(r"(?<!một )\b(?:phần|mục|câu|bảng|hình|phụ lục|chương|trang|điều|khoản|phiên bản|"
                              r"giai đoạn|pha)\s+$", re.IGNORECASE)
#: Dấu so sánh ngay trước một phân số: ngưỡng trên thang đo («điểm ≥ 4/5»), không phải số người trên tổng
_NGUONG_THANG_TRUOC = re.compile(r"[<>≥≤]\s*$")
#: Tên biến trong ngoặc kép ngay trước: «“Cách hoàn thành phiếu” 2/3» là mã 2 và mã 3 của biến
_MA_MUC_TRUOC = re.compile(r"[”»]\s*$")
_DON_VI_KHONG_NGUOI = re.compile(r"^\s*(?:lần|câu|mục|nghiên cứu|thang|mô hình|biến(?! cố)|phép|tiêu ch|miền|cụm|khoa|"
                                 r"bệnh viện|điểm|"
                                 r"vòng|bước|chu kỳ|mmHg|tháng|năm|tuần|ngày|giờ|bản ghi|nguồn)")
_TRICH_DAN = re.compile(r"\[\d+(?:[–,\-]\s*\d+)*\]|\(\d+(?:[–,\-]\s*\d+)*\)\s*[.,;]?\s*$|PMID|DOI|doi\.org|tác giả|"
                        r"et al|cộng sự", re.IGNORECASE)
_O_CHO = re.compile(r"\[(?:CẦN|CHỜ|ĐIỀN)[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]")
# hàm của độ nhạy và độ đặc hiệu
_TY_SO_KHA_DI = re.compile(r"\bLR\s*\+\s*=\s*[\d.,]*\d\s*;\s*LR\s*[−-]\s*=\s*[\d.,]*\d")
_DAU_PHAN_TICH = re.compile(r"^(?:\*\*(?:`|§)|##)")
_UOC_LUONG_THO = re.compile(r"(?:Ước lượng thô|Hiệu số nguy cơ thô|OR thô|RR thô|RD thô)")
#: đuôi của một khoảng ngày sau «ngày/tháng»: «–31/12/2026», « đến 30/6»
_DUOI_KHOANG_NGAY = re.compile(r"\s*(?:[–-]|đến)\s*\d{1,2}/\d{1,2}(?!\d)")


def _la_ngay(a: str, b: str, duoi: str) -> bool:
    """«01/01–31/12/2026» là ngày tháng, không phải người trên tổng: số có số 0 đứng đầu, hoặc đứng trước một ngày khác
    (27/12/2026: cửa sổ nghiên cứu in thành «< 5/< 5–31/12/2026» ở năm chỗ của bản thảo)."""
    return a[:1] == "0" != a or b[:1] == "0" != b or bool(_DUOI_KHOANG_NGAY.match(duoi))


def _ngoai_o_cho(d: str) -> List[Tuple[int, int]]:
    return [m.span() for m in _O_CHO.finditer(d)]


def _vi_pham_cau(d: str, k: int, con_lai: bool = False) -> List[Tuple[int, int, str, str]]:
    """Các chỗ trong một dòng văn in số người từ 1 đến k−1 (`con_lai`: hoặc in số người mà phần còn lại của nhóm chỉ có
    1 đến k−1 người): (đầu, cuối, chữ cũ, chữ thay)."""
    ra: List[Tuple[int, int, str, str]] = []
    cho = _ngoai_o_cho(d)
    tieu_de = d.startswith("**`")    # tiêu đề một phân tích SAP: nhãn do SAP đặt, chỉ «n = số» là số người

    def nhan(a: int, b: int, moi: str) -> None:
        if any(x < b and a < y for x, y in cho) or any(x < b and a < y for x, y, _, _ in ra):
            return
        ra.append((a, b, d[a:b], moi))

    def phan_so(m: Any) -> Tuple[str, str]:
        """(chữ thay cho a/b, lý do) khi tử số hoặc phần còn lại quá ít người; không phải ⇒ ("", "")."""
        a, b = _i(m.group("a")), _i(m.group("b"))
        if _DON_VI_KHONG_NGUOI.match(d[m.end("b"):]) or _la_ngay(m.group("a"), m.group("b"), d[m.end("b"):]):
            return "", ""
        if 1 <= a < k and a <= b:
            return f"< {k}/" + (f"< {k}" if b < k else m.group("b")), f"ô dưới {k} người"
        if con_lai and con_lai_it_nguoi(a, (b,), k):
            return f"{AN}/{m.group('b')}", f"phần còn lại của nhóm dưới {k} người"
        return "", ""

    for m in _CAU_PT_PHAN_SO.finditer("" if tieu_de else d):
        moi, ly = phan_so(m)
        if moi:
            nhan(m.start(), m.end(), f"{moi} (tỷ lệ và khoảng tin cậy không nêu vì {ly})")
    for m in _CAU_PHAN_SO.finditer("" if tieu_de else d):
        moi, ly = phan_so(m)
        truoc = d[:m.start()]
        if not moi or _NGAY_TRUOC.search(truoc) or _NGUONG_THANG_TRUOC.search(truoc):
            continue
        if _MA_MUC_TRUOC.search(truoc) and _i(m.group("b")) < 10 and not m.group("kq") and not m.group("ng"):
            continue
        ng = m.group("ng") or ""
        uoc = bool(m.group("kq"))
        bo_ng = bool(re.search(r"%|CI|KTC|tin cậy|\d[.,]\d", ng))
        moi += f" (tỷ lệ và khoảng tin cậy không nêu vì {ly})" if uoc else ""
        nhan(m.start(), m.end() if bo_ng else (m.end("kq") if uoc else m.end("b")), moi)
    for m in _CAU_DEM_PT.finditer("" if tieu_de else d):
        n, dv = _i(m.group("n")), m.group("dv") or ""
        if _NGOAI_LE_TRUOC.search(d[:m.start()]):
            continue
        if 1 <= n < k:
            nhan(m.start(), m.end(), f"< {k}{dv}")
        elif con_lai and con_lai_it_nguoi(n, _mau_tu_ty_le(n, _so_don(m.group("pt") + "%")), k):
            nhan(m.start(), m.end(), f"({AN}{' số' + dv if dv else ''})")
    for m in _CAU_NGUOI.finditer("" if tieu_de else d):
        if 1 <= int(m.group("n")) < k and not _NGOAI_LE_TRUOC.search(d[:m.start()]) \
                and not _SO_THU_TU_TRUOC.search(d[:m.start()]):
            nhan(m.start(), m.end(), f"< {k}{m.group('dv')}")
    for m in _CAU_SAU_HAI_CHAM.finditer("" if tieu_de else d):
        if 1 <= int(m.group("n")) < k:
            nhan(m.start("n"), m.end("n"), f"< {k}")
    for m in _CAU_N.finditer(d):
        if 1 <= int(m.group("n")) < k:
            nhan(m.start(), m.end(), f"{m.group('kh')} < {k}")
    return sorted(ra)


def che_cau(d: str, k: int, con_lai: bool = False) -> Tuple[str, List[str]]:
    """Một dòng văn đã che + các chữ cũ dạng tỷ lệ đã thay (để thay cùng chữ ở Bàn luận, Kết luận)."""
    cu = []
    for a, b, truoc, moi in reversed(_vi_pham_cau(d, k, con_lai)):
        d = d[:a] + moi + d[b:]
        cu.append(truoc)
    return d, cu


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 5. LUỒNG NGƯỜI THAM GIA
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
LY_DO_KHAC = "lý do khác"


_HOP_TAI_LIEU = re.compile(r"^(?:các\s+)?(?:bản ghi|báo cáo|nghiên cứu|bài báo|tài liệu|điểm thời gian|records?|"
                           r"reports?|studies)\b")


def luong_dem_nguoi(nhanh: Mapping[str, Sequence[Mapping[str, Any]]]) -> bool:
    """Sơ đồ PRISMA đếm bản ghi và báo cáo, chuỗi thời gian đếm điểm thời gian — không phải người tham gia, quy tắc «ô
    dưới k người» không áp."""
    return not any(b.get("loai") == "chinh" and _HOP_TAI_LIEU.match(_chuan(str(b.get("buoc") or "")))
                   for ds in nhanh.values() for b in ds)


def _gop_ly_do(ly: Sequence[Mapping[str, Any]], k: int) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Lý do loại quá ít người ⇒ «lý do khác» (nhập thêm lý do ít người kế tiếp tới khi đủ k). Gộp hết mọi lý do thì
    tổng đã là số của hộp ⇒ chỉ kể tên lý do, không số."""
    co = [dict(d) for d in ly if d["n"] > 0]
    tap = [d for d in co if d["n"] < k]
    if not tap:
        return [dict(d) for d in ly], []
    tap += [d for d in co if d not in tap and re.match(r"(?:các\s+)?(?:lý do\s+)?khác", _chuan(d["ly_do"]))]
    con = sorted((d for d in co if d not in tap), key=lambda d: d["n"])
    while (len(tap) < 2 or sum(d["n"] for d in tap) < k) and con:
        tap.append(con.pop(0))
    if not con:
        return [{"ly_do": d["ly_do"], "n": None} for d in co], [d["ly_do"] for d in co]   # không số, không phải ô che
    giu = [d for d in co if d not in tap]
    return giu + [{"ly_do": LY_DO_KHAC, "n": sum(d["n"] for d in tap)}], [d["ly_do"] for d in tap]


def _gop_hop_loai(ds: List[Dict[str, Any]], k: int, giu: Iterable[int] = (), da_in: Iterable[int] = ()) -> List[str]:
    """Hộp loại có 1..k−1 người ⇒ nhập vào hộp loại kề trong cùng nhánh, bỏ hộp chính ở giữa (tổng số bị loại vẫn đúng).
    `giu`: chỉ số hộp chính không được bỏ. Trả tên các bước đã nhập.

    `da_in`: số người mà nơi khác của cùng bản thảo đã in hoặc cho tính ra. 27/12/2026: 9 người không nộp phiếu nhập với
    2 người rút phiếu thành «11», trong khi bảng đáp ứng in số đồng ý và số phiếu nhận lại (hiệu là 9) ⇒ trừ ra được 2.
    Nên không nhập với bước đã biết số, không bỏ hộp chính đã in; ưu tiên cặp không phải bỏ hộp chính nào."""
    da_in = set(da_in)
    ten: List[str] = []
    while True:
        loai = [i for i, b in enumerate(ds) if b["loai"] == "loai"]
        nho = [i for i in loai if 1 <= ds[i]["n"] < k]
        cap = [(b - a, a, b) for a, b in zip(loai, loai[1:]) if (a in nho or b in nho) and ds[a]["n"] and ds[b]["n"]
               and all(ds[x]["loai"] == "chinh" and x not in giu for x in range(a + 1, b))
               and not any(ds[x]["n"] in da_in for x in range(a, b + 1) if x not in nho)]
        if not cap:
            return ten
        _, a, b = min(cap)
        ly = [d for i in (a, b) for d in (ds[i]["ly_do"] or [{"ly_do": ds[i]["buoc"], "n": ds[i]["n"]}])]
        ten += [ds[a]["buoc"], ds[b]["buoc"]]
        ds[a] = {**ds[a], "buoc": f"{ds[a]['buoc']}; {ds[b]['buoc'][:1].lower()}{ds[b]['buoc'][1:]}",
                 "n": ds[a]["n"] + ds[b]["n"], "ly_do": ly}
        del ds[a + 1:b + 1]


def _he_luong(nhanh: Mapping[str, Sequence[Mapping[str, Any]]]
              ) -> Tuple[Dict[tuple, int], List[QuanHe], Dict[str, list]]:
    """Ô (hộp, lý do) và các tổng của sổ luồng: n sau = n trước − loại; tổng lý do = hộp loại; tổng nhánh = gốc."""
    gt = {(t, i): b["n"] for t, ds in nhanh.items() for i, b in enumerate(ds)}
    gt.update({(t, i, r): d["n"] for t, ds in nhanh.items() for i, b in enumerate(ds)
               for r, d in enumerate(b.get("ly_do") or []) if d["n"] is not None})
    qh: List[QuanHe] = []
    for t, ds in nhanh.items():
        truoc, giua = None, []
        for i, b in enumerate(ds):
            ly = [(t, i, r) for r, d in enumerate(b.get("ly_do") or []) if d["n"] is not None]
            if ly and len(ly) == len(b["ly_do"]):
                qh.append(({**dict.fromkeys(ly, 1), (t, i): -1}, 0))
            if b["loai"] == "loai":
                giua.append((t, i))
            elif b["loai"] == "chinh":
                if truoc is not None:
                    qh.append(({truoc: 1, **dict.fromkeys(giua, -1), (t, i): -1}, 0))
                truoc, giua = (t, i), []
    chinh = {t: [(t, i) for i, b in enumerate(ds) if b["loai"] == "chinh"] for t, ds in nhanh.items()}
    ten = [t for t in nhanh if t]
    if ten and chinh.get("") and all(chinh[t] for t in ten):
        qh.append(({chinh[""][-1]: -1, **{chinh[t][0]: 1 for t in ten}}, 0))
    return gt, [(he, h) for he, h in qh if sum(c * gt[o] for o, c in he.items()) == h], chinh


def che_luong(nhanh: Mapping[str, Sequence[Mapping[str, Any]]], k: int, so_in: Iterable[int] = (),
              so_an: Iterable[int] = ()) -> Dict[str, Any]:
    """Luồng người tham gia bản công bố từ cấu trúc của `bieu_do_bao_cao.kiem_so_hoc_luong`.

    `so_in`, `so_an`: số tiếp cận đã in hoặc đã ẩn ở bảng đáp ứng của cùng bản thảo (`che_dap_ung`) — hộp mang cùng con
    số thì in hoặc ẩn theo, để hai nơi không bù cho nhau.
    Trả {"nhanh", "nhat_ky", "con", "so_an"}: hộp bị che mang `n: None`, `che` = «nho» (< k) | «an» (không nêu) và
    `nguong` — số thật không còn trong cấu trúc trả về; `so_an` = các số thật đã ẩn (chỉ để cổng dò lại trên bản
    thảo)."""
    moi = {t: [{**b, "ly_do": [dict(d) for d in b.get("ly_do") or []]} for b in ds] for t, ds in nhanh.items()}
    so_in = set(so_in)
    nk: List[Dict[str, Any]] = []
    goc = [b["n"] for ds in moi.values() for b in ds] + [d["n"] for ds in moi.values() for b in ds for d in b["ly_do"]]
    for t, ds in moi.items():
        # hộp chính cuối của trục chung là gốc phân nhánh ⇒ không bỏ; hộp chính đầu và cuối nhánh luôn đứng ngoài cặp
        # loại
        gop_buoc = _gop_hop_loai(ds, k, [i for i, b in enumerate(ds) if b["loai"] == "chinh"][-1:], so_in)
        if gop_buoc:
            nk.append({"hang": "; ".join(dict.fromkeys(gop_buoc)), "cot": t or "chung",
                       "cach": f"gộp hai bước loại vì có bước dưới {k} người"})
        for b in ds:
            b["ly_do"], gop = _gop_ly_do(b["ly_do"], k)
            if gop:
                nk.append({"hang": b["buoc"], "cot": t or "chung", "cach": f"gộp lý do vào «{LY_DO_KHAC}»"
                           if any(d["ly_do"] == LY_DO_KHAC for d in b["ly_do"]) else "kể tên lý do, không nêu số",
                           "o": "; ".join(gop)})
    gt, qh, chinh = _he_luong(moi)
    ten = [t for t in moi if t]
    # N phân tích in ở mọi bảng, N phân bổ của từng nhánh in ở đầu cột Bảng 1 ⇒ không ẩn được
    cuoi = [o for t, ds in chinh.items() if ds and (t or not ten) for o in (ds[-1], *(ds[:1] if t else ()))]
    an_san = set(so_an)
    che, con = chon_o_che(gt, qh, k, [*cuoi, *(o for o, v in gt.items() if v in so_in)],
                          an_san=[o for o, v in gt.items() if v in an_san])
    hien = {v for o, v in gt.items() if o not in che}
    an = sorted(n for n in set(goc) if n >= k and n not in hien)
    for o, v in che.items():
        d = moi[o[0]][o[1]] if len(o) == 2 else moi[o[0]][o[1]]["ly_do"][o[2]]
        d["n"], d["che"], d["nguong"] = None, v, k
        nk.append({"hang": d.get("buoc") or d.get("ly_do"), "cot": o[0] or "chung",
                   "cach": f"ghi «< {k}»" if v == "nho" else f"{AN} số để không tính ngược được ô dưới {k} người"})
    return {"nhanh": moi, "nhat_ky": nk, "con": [moi[o[0]][o[1]]["buoc"] for o in con], "so_an": an}


class SoChe:
    """Số đã che đứng thay số người trong câu văn: in «< k» hoặc «không nêu số», không mang số thật. Cộng, trừ với số
    khác vẫn là số đã che; so sánh với 0 thì là «có người» (ô 0 không bao giờ bị che)."""

    __slots__ = ("chu",)

    def __init__(self, k: Optional[int] = None):
        self.chu = f"< {k}" if k else f"{AN} số"

    def __str__(self) -> str:
        return self.chu

    __repr__ = __str__

    def __format__(self, kieu: str) -> str:
        return self.chu

    def __add__(self, _khac: Any) -> "SoChe":
        return SoChe()

    __radd__ = __sub__ = __rsub__ = __add__

    def __eq__(self, khac: Any) -> bool:
        return self is khac

    __hash__ = object.__hash__

    def __gt__(self, khac: Any) -> bool:
        return khac == 0

    __ge__ = __gt__

    def __lt__(self, khac: Any) -> bool:
        return False

    __le__ = __lt__


def luong_viet_van(nhanh: Mapping[str, Sequence[Mapping[str, Any]]]) -> Dict[str, List[Dict[str, Any]]]:
    """Cấu trúc của `che_luong` cho câu văn: ô che mang `SoChe` thay cho `n: None`; lý do chỉ kể tên giữ `n: None`."""
    def so(d: Mapping[str, Any]) -> Any:
        return d["n"] if not d.get("che") else SoChe(d["nguong"] if d["che"] == "nho" else None)

    return {t: [{**b, "n": so(b), "ly_do": [{**d, "n": so(d)} for d in b.get("ly_do") or []]} for b in ds]
            for t, ds in nhanh.items()}


#: Số người theo kết quả tiếp cận (khảo sát) — mọi con số bản thảo in ra từ phân tích đáp ứng, viết theo số gốc của G6
_DAP_UNG_QH = ({"duoc_chon": 1, "khong_vao_buong_kham": -1, "khong_du_tieu_chuan": -1, "khong_gap_duoc": -1,
                "duoc_moi": -1},
               {"duoc_moi": 1, "dong_y": -1, "tu_choi": -1}, {"dong_y": 1, "phieu_nhan_lai": -1, "phieu_mat": -1},
               {"phieu_nhan_lai": 1, "phieu_hop_le": -1, "phieu_rut": -1, "phieu_loai": -1},
               {"duoc_chon": 1, "duoc_moi": -1, "khong_moi": -1},
               {"duoc_chon": 1, "khong_vao_buong_kham": -1, "vao_kham": -1},
               {"duoc_moi": 1, "khong_gap_duoc": 1, "mau_dap_ung": -1})
#: Tử và mẫu của từng tỷ lệ đáp ứng (`phan_tich_sap_bo_sung.dap_ung`)
TY_LE_DAP_UNG = {"khong_gap_duoc": ("khong_gap_duoc", "vao_kham"), "dong_y": ("dong_y", "duoc_moi"),
                 "hoan_thanh_phieu": ("phieu_nhan_lai", "dong_y"), "phieu_hop_le": ("phieu_hop_le", "phieu_nhan_lai"),
                 "dap_ung_chung": ("phieu_hop_le", "mau_dap_ung")}


def _qh_dap_ung(g: Mapping[str, int]) -> List[QuanHe]:
    return [(dict(he), 0) for he in _DAP_UNG_QH if all(x in g for x in he) and not sum(c * g[x] for x, c in he.items())]


def _con_lai_dap_ung(g: Mapping[Any, int], k: int) -> Tuple[Dict[Any, int], List[QuanHe]]:
    """Ô ảo «phần còn lại» của từng tỷ lệ đáp ứng (mẫu − tử) khi phần đó có 1 đến k−1 người, kèm phương trình."""
    ao: Dict[Any, int] = {}
    qh: List[QuanHe] = []
    for tu, mau in TY_LE_DAP_UNG.values():
        con = con_lai_it_nguoi(g[tu], (g[mau],), k) if tu in g and mau in g else 0
        if con:
            ao[(_CON, tu, mau)] = con
            qh.append(({mau: 1, tu: -1, (_CON, tu, mau): -1}, 0))
    return ao, qh


def che_dap_ung(so: Mapping[str, Any], k: int, con_lai: bool = False) -> Dict[str, Any]:
    """Một mặt nạ chung cho mọi chỗ in số tiếp cận (câu tuyển chọn, bảng kết quả tiếp cận, bảng tỷ lệ đáp ứng).
    `con_lai`: SAP che cả phần còn lại của nhóm ⇒ không tỷ lệ đáp ứng nào để lộ 1 đến k−1 người còn lại.

    Trả {"che": {khoá: «nho»|«an»}, "so": mọi số kể cả số suy ra, "con", "so_an"}. Số suy ra được khi biết đủ vế ⇒ coi
    như người đọc luôn tính được (kể cả khi bản thảo không in). Thiếu số nào thì bỏ các tổng cần số đó."""
    g = {x: v for x, v in so.items() if type(v) is int and v >= 0}
    g.setdefault("phieu_rut", 0)
    for he in _DAP_UNG_QH:
        an = [x for x in he if x not in g]
        if len(an) == 1:
            v = -sum(c * g[x] for x, c in he.items() if x in g) * he[an[0]]
            if v >= 0:
                g[an[0]] = v
    ao, qh_ao = _con_lai_dap_ung(g, k) if con_lai else ({}, [])
    # tỷ lệ đáp ứng chung là kết quả bắt buộc của khảo sát (CROSS 2021 mục 11c) ⇒ giấu mẫu số của nó là lựa chọn cuối
    che, con = chon_o_che({**g, **ao}, _qh_dap_ung(g) + qh_ao, k, ("phieu_hop_le",), {"mau_dap_ung": 4, "duoc_chon": 2})
    che = {x: v for x, v in che.items() if x not in ao}
    hien = {v for x, v in g.items() if x not in che}
    return {"che": che, "so": g, "con": list(con),
            "so_an": sorted({g[x] for x, v in che.items() if v == "an" and g[x] not in hien})}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 6. BẢN THẢO — dựng bản công bố
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
_MUC_KET_QUA = re.compile(r"^##\s+(?:TÓM TẮT|ABSTRACT|(?:III\.?\s*)?KẾT QUẢ|(?:III\.?\s*)?RESULTS)\b", re.IGNORECASE)
_MUC_BAN_LUAN = re.compile(r"^##\s+(?:IV|V)\.", re.IGNORECASE)
_DAU_KET_QUA = re.compile(r"^##\s+(?:III\.?\s*)?(?:KẾT QUẢ|RESULTS)\b", re.IGNORECASE)
_GACH_BANG = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+\s*$")
_DAU_CHO = "[CẦN CHỦ NHIỆM QUYẾT — quy tắc công bố ô nhỏ:"
_BO_DONG = re.compile(r"^(?:#|!\[|<!--|>|\*Số liệu đã vẽ)")
#: Nhãn hàng của hai bảng dựng từ phân tích đáp ứng (`run_g7_auto._TEN_DAP_UNG`) → khoá số tiếp cận
NHAN_DAP_UNG = {"được chọn": "duoc_chon", "không vào buồng khám": "khong_vao_buong_kham",
                "không đủ tiêu chuẩn": "khong_du_tieu_chuan", "không gặp được": "khong_gap_duoc",
                "được mời": "duoc_moi",
                "đồng ý tham gia": "dong_y", "từ chối": "tu_choi", "phiếu nhận lại": "phieu_nhan_lai",
                "phiếu rút theo yêu cầu": "phieu_rut", "phiếu hợp lệ": "phieu_hop_le",
                "hoàn thành phiếu": "hoan_thanh_phieu",
                "đáp ứng chung": "dap_ung_chung"}


def o_cho(ly_do: str) -> str:
    """Ô chờ khi che theo quy tắc mà vẫn không giấu được ô nhỏ — người quyết, máy không tự bỏ bảng hay nhóm."""
    return f"{_DAU_CHO} {ly_do}; gộp nhóm, gộp mức hoặc bỏ phần này khỏi bản công bố]"


def ghi_chu_quy_tac(k: int, con_lai: bool = False) -> str:
    vi = f"ô có phần còn lại của nhóm dưới {k} người hoặc " if con_lai else ""
    return (f"*Theo quy tắc công bố định trước trong kế hoạch phân tích: ô có từ 1 đến {k - 1} người ghi «< {k}» "
            f"hoặc được gộp với mức liền kề; «{AN}» là {vi}ô được ẩn thêm để không tính ngược được ô dưới {k} "
            "người.*  ")


def _khoi(dong: Sequence[str]):
    """Duyệt bản thảo: (loại, chỉ số đầu, chỉ số cuối, ngữ cảnh) với loại «bang» | «van»; chỉ trong phần kết quả và tóm
    tắt («kq») hoặc Bàn luận, Kết luận («bl»)."""
    muc, i, truoc = "", 0, ""
    while i < len(dong):
        d = dong[i]
        if d.startswith("## "):
            muc = "kq" if _MUC_KET_QUA.match(d) else "bl" if _MUC_BAN_LUAN.match(d) else ""
            truoc, i = "", i + 1
            continue
        if muc and d.startswith("|") and i + 1 < len(dong) and _GACH_BANG.match(dong[i + 1]):
            j = i + 2
            while j < len(dong) and dong[j].startswith("|"):
                j += 1
            yield muc, "bang", i, j, truoc
            truoc, i = "", j
            continue
        if muc and d.strip():
            yield muc, "van", i, i + 1, truoc
            truoc = d
        i += 1


def _n_khoi(dong: Sequence[str], i: int) -> Optional[int]:
    """N của phân tích chứa dòng `i`: «… n = 42 …» ở dòng tiêu đề phân tích «**`MÃ`**» gần nhất phía trên."""
    for d in reversed(dong[max(0, i - 12):i]):
        if _DAU_PHAN_TICH.match(d):
            m = re.search(rf"\bn\s*=\s*({_SO})\b", d)
            return _i(m.group(1)) if m else None
    return None


def _che_do_nhay(b: Bang) -> bool:
    """Bảng chẩn đoán có hàng độ nhạy hoặc độ đặc hiệu mang ô đã che ⇒ LR+ và LR− cũng cho tính ngược."""
    cd = b.o_chan_doan()
    return any(re.search(rf"<\s*\d|{AN}", b.hang[cd[x][0]][cd[x][1]]) for x in ("dt", "at") if x in cd)


def _bang_dap_ung(t: List[str]) -> Optional[str]:
    c = [_chuan(x) for x in tach_hang(t[0])]
    return "so" if c[:2] == ["kết quả tiếp cận", "số người"] else "ty_le" if "cách tính" in c and "n/n" in c else None


def _che_bang_dap_ung(t: List[str], loai: str, mn: Mapping[str, Any], k: int) -> List[Dict[str, Any]]:
    """Hai bảng của phân tích đáp ứng dùng CHUNG mặt nạ `che_dap_ung` với câu tuyển chọn (ba nơi in cùng các con số)."""
    dau, nk = tach_hang(t[0]), []

    def chu(khoa: str) -> Optional[str]:
        return {"nho": f"< {k}", "an": AN}.get(mn["che"].get(khoa, ""))

    for r in range(2, len(t)):
        h = tach_hang(t[r])
        khoa = NHAN_DAP_UNG.get(_chuan(h[0]), "")
        if loai == "so":
            moi = [h[0], chu(khoa) or h[1], *h[2:]]
        else:
            c = [_chuan(x) for x in dau].index("n/n")
            tu, mau = TY_LE_DAP_UNG.get(khoa, ("", ""))
            a, _, b = h[c].partition("/")
            if not (chu(tu) or chu(mau)):
                continue
            moi = h[:c] + [f"{chu(tu) or a}/{chu(mau) or b}"] + [TRONG] * (len(h) - c - 1)
        if moi != h:
            t[r] = _ghep_hang(moi)
            nk.append({"hang": h[0], "cot": dau[1] if loai == "so" else "n/N", "cach": "mặt nạ chung của số tiếp cận"})
    return nk


#: tên bảng một chiều nêu biến của các mức: «phân bố Nhóm máu (n = 300)»; lấy lần «phân bố» gần «(n =» nhất
_PHAN_BO_CUA = re.compile(r".*\bphân bố (.+?) \(n\s*=", re.IGNORECASE)


def _da_in(dong: Sequence[str], k: int, gop: bool = True) -> Dict[str, int]:
    """Số người từng mức đã in ở các bảng một chiều của phần kết quả; bảng ghi mức trần («AB») thì thêm khoá có tên biến
    («nhóm máu: ab») như ở bảng so các nhóm. `gop`: đọc SAU khi gộp mức — mức đã gộp thì số riêng của nó không còn ở
    đâu, coi là «đã in» làm bảng chéo giữ đúng con số cho phép tính ngược (27/12/2026)."""
    ra: Dict[str, int] = {}
    for muc, loai, i, j, truoc in _khoi(dong):
        if loai == "bang" and muc == "kq" and not _bang_dap_ung(list(dong[i:j])):
            b = Bang(dong[i:j], k, truoc, kiem=True)
            if gop and not b.o_chan_doan():
                b.gop()
            muc_in, bien = b.muc_da_in(), _PHAN_BO_CUA.match(truoc)
            ra.update(muc_in)
            if bien:
                ra.update({f"{_chuan(bien[1])}: {ten}": n for ten, n in muc_in.items()})
    return ra


def che_ban_thao(md: str, k: int, dap_ung: Optional[Mapping[str, Any]] = None, gop: bool = True,
                 bo_tong: bool = False, da_che_san: bool = False,
                 con_lai: bool = False) -> Tuple[str, List[Dict[str, Any]]]:
    """Bản công bố của bản thảo: che bảng và câu ở Tóm tắt, Kết quả; chữ tỷ lệ đã che mà lặp ở Bàn luận, Kết luận được
    thay theo. `da_che_san`: bộ dựng đã in ô che ở câu luồng người tham gia ⇒ vẫn phải có chú thích. `con_lai`: SAP che
    cả khi phần còn lại của nhóm dưới k người. Trả (bản thảo mới, nhật ký). Không ô nào phải che ⇒ trả nguyên văn, không
    thêm chú thích."""
    dong = md.split("\n")
    nk: List[Dict[str, Any]] = []
    thay: Dict[int, List[str]] = {}
    cu: Dict[str, str] = {}
    da_in = _da_in(dong, k, gop)
    lr_che = False
    for muc, loai, i, j, truoc in _khoi(dong):
        ten = re.sub(r"[*`_]", "", truoc).strip()[:120]
        if loai == "bang" and muc == "kq":
            t = dong[i:j]
            kieu = _bang_dap_ung(t) if dap_ung else None
            if kieu:
                x = _che_bang_dap_ung(t, kieu, dap_ung, k)  # type: ignore[arg-type]
                them: List[str] = []
            else:
                b = Bang(t, k, truoc, n_khoi=_n_khoi(dong, i), con_lai=con_lai)
                x = b.gop() if gop and not b.o_chan_doan() else []
                che, con = b.che(bo_tong, da_in)
                x, them, lr_che = x + che, [], _che_do_nhay(b)
                nho = [d for d, c, lo in zip(b.dau, b.chuan_cot, b.loai) if lo in ("nhom", "tong")
                       and (m := _COT_CO_N.search(c)) and not m.group("n").startswith("<")
                       and 1 <= _i(m.group("n")) < k]
                if x:
                    t = b.ghi()
                if con or nho:
                    ly = (f"nhóm {', '.join(nho)} chỉ có dưới {k} người" if nho else
                          f"bảng trên còn ô dưới {k} người tính ngược được từ các tổng (hàng "
                          + ", ".join(dict.fromkeys(b.hang[o[0]][0] for o in con)) + ")")
                    ly = re.sub(r"\bn\s*=\s*\d+", f"n < {k}", ly, flags=re.IGNORECASE)
                    ly = ly.replace("[", "(").replace("]", ")")
                    them = ["", o_cho(ly) + "  "]
                    x.append({"hang": "cả bảng", "cach": "chờ chủ nhiệm quyết"})
            if x or them:
                thay[i] = [*t, *them]
                thay.update({r: [] for r in range(i + 1, j)})
                nk += [{"bang": ten, **e} for e in x]
        elif loai == "van" and not _BO_DONG.match(dong[i]):
            if muc == "bl":
                continue
            lr_che = lr_che and not _DAU_PHAN_TICH.match(dong[i])
            if lr_che and _TY_SO_KHA_DI.search(dong[i]):
                thay[i] = [_TY_SO_KHA_DI.sub(f"LR+ và LR− không nêu vì cho tính ngược ô dưới {k} người", dong[i])]
                nk.append({"cau": thay[i][0].strip()[:160], "cach": "bỏ tỷ số khả dĩ", "so_cho": 1})
                continue
            m, chu_cu = che_cau(dong[i], k, con_lai)
            if chu_cu:
                goc = _vi_pham_cau(dong[i], k, con_lai)
                cu.update({a: b for _, _, a, b in goc if "/" in a or "%" in a})
                thay[i] = [m]
                nk.append({"cau": m.strip()[:160], "so_cho": len(chu_cu),
                           "cach": f"ghi «{AN}» vì phần còn lại của nhóm dưới {k} người"
                           if all(_LA_CON_LAI.match(x[3]) for x in goc) else f"ghi «< {k}»"})
    if cu:
        for muc, loai, i, j, _ in _khoi(dong):
            if muc == "bl" and loai == "van" and not _TRICH_DAN.search(dong[i]):
                m = dong[i]
                for a, b in cu.items():
                    m = re.sub(rf"(?<![\w./,]){re.escape(a.strip())}", b.strip().replace("\\", r"\\"), m)
                if m != dong[i]:
                    thay[i] = [m]
                    nk.append({"cau": m.strip()[:160], "cach": f"ghi «< {k}»", "so_cho": 1})
    if not nk and not da_che_san:
        return md, []
    ra: List[str] = []
    for i, d in enumerate(dong):
        ra += thay.get(i, [d])
        if _DAU_KET_QUA.match(d) and ghi_chu_quy_tac(k, con_lai) not in dong:
            ra += ["", ghi_chu_quy_tac(k, con_lai)]
    return "\n".join(ra), nk


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 7. ĐO LẠI TRÊN BẢN THẢO (cổng G7)
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _kiem_bang(t: Sequence[str], k: int, truoc: str, da_in: Mapping[str, int],
               n_khoi: Optional[int] = None, con_lai: bool = False) -> Tuple[List[str], List[str], int, bool]:
    """(vi phạm, chưa đo được, số ô đếm, có ô che) của một bảng."""
    b = Bang(t, k, truoc, kiem=True, n_khoi=n_khoi, con_lai=con_lai)
    ten = re.sub(r"[*`_]", "", truoc).strip()[:80] or b.dau[0]
    loi, che = [], {o: v for o, (v, _) in b.o.items() if v != "so"}
    ba_muc = b._tong_ba_muc() if con_lai else {}
    for (i, j, phan), (kieu, so) in b.o.items():
        noi = f"{ten} — hàng «{b.hang[i][0]}», cột «{b.dau[j]}»"
        if kieu == "so" and 1 <= (so or 0) < k:
            loi.append(f"{noi}: in {so} người")
        elif kieu == "nho" and so != k:
            loi.append(f"{noi}: ghi «< {so}» khác ngưỡng {k} của SAP")
        elif con_lai and kieu == "so" and b.cac_nhom((i, j, phan), so or 0, ba_muc):
            loi.append(f"{noi}: in {so} người, phần còn lại của nhóm dưới {k} người")
    loi += [f"{ten} — hàng «{h[0]}»: in số người thiếu dưới {k}" for h in b.hang
            if any(1 <= int(x) < k for x in _NHAN_THIEU.findall(h[0]))]
    for d, c, lo in zip(b.dau, b.chuan_cot, b.loai):
        m = _COT_CO_N.search(c) if lo in ("nhom", "tong") else None
        if m and not m.group("n").startswith("<") and 1 <= _i(m.group("n")) < k:
            loi.append(f"{ten} — nhóm «{d}» có dưới {k} người")
    biet = {o: n for o, n in b.tong_da_biet(da_in).items() if che.get(o) == "an"}   # tổng ẩn ở đây nhưng in ở bảng khác
    b.o.update({o: ("so", n) for o, n in biet.items()})
    che = {o: v for o, v in che.items() if o not in biet}
    qh, hien = b.quan_he() + b.tong_qua_nhom(da_in), {o: s for o, (v, s) in b.o.items() if v == "so"}
    for o, (lo, hi) in khoang_kha_di(qh, hien, che, k).items() if con_lai and che else ():
        if che[o] == "an" and lo == hi and b.cac_nhom(o, lo, ba_muc):
            loi.append(f"{ten} — hàng «{b.hang[o[0]][0]}», cột «{b.dau[o[1]]}»: ô «{AN}» tính ngược được, lộ phần còn "
                       f"lại dưới {k} người")
    doan = [[y] for y in b.bu_nhau() if all(lo <= hi for lo, hi in khoang_kha_di([*qh, y], hien, che, k).values())]
    for o in [x for q in (qh, *doan) for x in o_tinh_nguoc_duoc(q, hien, che, k)]:  # type: ignore[arg-type]
        loi.append(f"{ten} — hàng «{b.hang[o[0]][0]}», cột «{b.dau[o[1]]}»: tính ngược được ô «< {k}» từ các tổng")
    for i in {o[0] for o, v in che.items() if o[2] != "thieu"
              and (v == "nho" or con_lai and (b.loai[o[1]] != "tong" or len(b.dau) <= 3))}:
        con = [b.dau[j] for j, lo in enumerate(b.loai) if lo == "phu" and re.search(r"\d", b.hang[i][j])]
        so_cot = sum(b.loai[o[1]] in ("dem", "nhom", "phan_so", "la") for o in b.o if o[0] == i and o[2] == "tu")
        if con and so_cot == 1:
            loi.append(f"{ten} — hàng «{b.hang[i][0]}»: ô đã che mà còn {', '.join(con)}")
    for i in {o[0] for o in che if o[2] in ("tu", "mau")}:
        cap = [(b.o[o], b.o[(i, o[1], "mau")]) for o in b.o if o[0] == i and o[2] == "tu" and (i, o[1], "mau") in b.o]
        for j, lo in enumerate(b.loai):
            x = _so_don(b.hang[i][j]) if lo == "khac" and _COT_TY_LE_DON.search(b.chuan_cot[j]) else None
            if (x and any(_tra_lai_o(x, tu, mau, k, con_lai) for tu, mau in cap)) or (
                    lo == "khac" and _khop_ty_so_tho(b.chuan_cot[j], b.hang[i][j], b._hai_nhom(i), k, con_lai)):
                loi.append(f"{ten} — hàng «{b.hang[i][0]}»: ô đã che mà «{b.dau[j]}» {b.hang[i][j]} cho tính ngược")
    return loi, [f"{ten} — {c}" for c in b.chua_do], len(b.o), bool(che)


def kiem_ban_thao(md: str, k: int, con_lai: bool = False) -> Dict[str, Any]:
    """Đo bản thảo theo ngưỡng k, độc lập với bộ dựng: {vi_pham, chua_do, so_o, co_che}. `con_lai`: SAP áp ngưỡng cả cho
    phần còn lại của nhóm."""
    dong = md.split("\n")
    loi: List[str] = []
    chua: List[str] = []
    so_o, co_che, che_gan, lr_che, da_in = 0, False, False, False, _da_in(dong, k, gop=False)
    for muc, loai, i, j, truoc in _khoi(dong):
        if loai == "bang":
            if muc == "kq":
                a, b, n, c = _kiem_bang(dong[i:j], k, truoc, da_in, _n_khoi(dong, i), con_lai)
                loi, chua, so_o, co_che = loi + a, chua + b, so_o + n, co_che or c
                lr_che = _che_do_nhay(Bang(dong[i:j], k, truoc, kiem=True))
            che_gan = False
            continue
        d = dong[i]
        if _DAU_CHO in d:
            loi.append("còn ô chờ chủ nhiệm quyết về ô nhỏ: " + d[d.index(_DAU_CHO) + len(_DAU_CHO):].strip()[:160])
        if _BO_DONG.match(d) or (muc == "bl" and _TRICH_DAN.search(d)):
            che_gan = che_gan and not _DAU_PHAN_TICH.match(d)
            continue
        if d.startswith("**"):      # sang phân tích hoặc mục khác
            lr_che = che_gan = False
        if lr_che and _TY_SO_KHA_DI.search(d):
            loi.append(f"câu «{d.strip()[:80]}»: tỷ số khả dĩ cho tính ngược ô đã che của bảng trên")
        loi += [f"câu «…{d[max(0, a - 40):b].strip()}»: "
                + (f"phần còn lại của nhóm dưới {k} người" if _LA_CON_LAI.match(moi) else f"in số người dưới {k}")
                for a, b, _, moi in _vi_pham_cau(d, k, con_lai)]
        loi += [f"câu «…{m.group(0)}…»: tử số đã che mà còn tỷ lệ hoặc khoảng tin cậy"
                for m in _CAU_CHE_CON_TY_LE.finditer(d)]
        so_o += len(_CAU_PHAN_SO.findall(d)) + len(_CAU_DEM_PT.findall(d)) + len(_CAU_NGUOI.findall(d))
        che_o_dong = bool(re.search(rf"(?:<\s*{k}|{AN})/(?:{_SO})", d))
        if che_gan and _UOC_LUONG_THO.search(d) and re.search(r"=\s*[-−]?\d", d):
            chua.append("ước lượng thô đứng cạnh tử số đã che có thể cho tính ngược — người quyết giữ hay bỏ: "
                        f"«{d.strip()[:100]}»")
        che_gan, co_che = che_gan or che_o_dong, co_che or che_o_dong
    return {"vi_pham": list(dict.fromkeys(loi)), "chua_do": list(dict.fromkeys(chua)), "so_o": so_o, "co_che": co_che}


#: Trường mang SỐ NGƯỜI trong JSON cạnh hình; loại hình không đếm người (đếm nghiên cứu, bậc tự do…) thì bỏ qua
_TRUONG_DEM = {"n", "k", "so", "dem", "bien_co", "so_bien_co", "tong_bien_co", "n_nguy_co", "thieu", "m_benh",
               "n_khong_benh", "du_lieu_day_du"}
_HINH_KHONG_DEM_NGUOI = re.compile(r"^(?:forest|pheu|deeks|sroc|dta_|nma_|mr_|rob|tornado|dca|spline|"
                                   r"chuoi_thoi_gian)", re.IGNORECASE)


def _con_lai_trong_hinh(x: Any, k: int, duong: str = "") -> List[str]:
    """Đường dẫn các số đếm mà phần còn lại của nhóm (mẫu số `n`, `N` cùng mục) chỉ có 1 đến k−1 người."""
    ra: List[str] = []
    if isinstance(x, (list, tuple)):
        return [y for i, b in enumerate(x) for y in _con_lai_trong_hinh(b, k, f"{duong}[{i}]")]
    if not isinstance(x, Mapping):
        return ra
    n = x.get("n", x.get("N"))
    if type(n) is int:
        cap = {a: x.get(a) for a in ("k", "bien_co", "so_bien_co", "tong_bien_co", "du_lieu_day_du")}
        cap.update({f"dem.{a}": b for a, b in (x["dem"].items() if isinstance(x.get("dem"), Mapping) else ())})
        cap.update({f"chu_de[{i}].n": d.get("n") for i, d in enumerate(x.get("chu_de") or ()) if isinstance(d, Mapping)}
                   if isinstance(x.get("chu_de"), list) else {})
        ra += [f"{duong + '.' if duong else ''}{a}: phần còn lại" for a, b in cap.items()
               if type(b) is int and con_lai_it_nguoi(b, (n,), k)]
    return ra + [y for a, b in x.items() for y in _con_lai_trong_hinh(b, k, f"{duong}.{a}" if duong else str(a))]


def so_nho_trong_hinh(js: Any, k: int, con_lai: bool = False) -> List[str]:
    """Đường dẫn các trường số người từ 1 đến k−1 trong JSON cạnh hình (`bieu-bang/*.json`); `con_lai`: kể cả số đếm có
    phần còn lại của nhóm từ 1 đến k−1 người."""
    if not isinstance(js, Mapping) or _HINH_KHONG_DEM_NGUOI.match(str(js.get("loai") or "")) or (
            js.get("loai") == "so_do_luong" and isinstance(js.get("nhanh"), Mapping)
            and not luong_dem_nguoi(js["nhanh"])):
        return []
    ra: List[str] = []

    def di(x: Any, duong: str, khoa: str) -> None:
        if isinstance(x, Mapping):
            for a, b in x.items():
                di(b, f"{duong}.{a}" if duong else str(a), khoa if khoa in _TRUONG_DEM else str(a))
        elif isinstance(x, (list, tuple)):
            for i, b in enumerate(x):
                di(b, f"{duong}[{i}]", khoa)
        elif khoa in _TRUONG_DEM and not isinstance(x, bool) and isinstance(x, (int, float)) and float(x).is_integer() \
                and 1 <= x < k:
            ra.append(duong)

    di(js, "", "")
    return ra + (_con_lai_trong_hinh(js, k) if con_lai else [])


def ty_so_da_an(js: Any, out_dir: Path, k: int, con_lai: bool = False) -> List[str]:
    """Toán đồ Fagan mang LR+ và LR− của một phân tích có số dương thật hoặc âm thật dưới k người (hay nhóm bệnh, nhóm
    không bệnh dưới k; `con_lai`: hay số dương giả, âm giả dưới k) — cùng con số mà bản thảo đã bỏ vì cho tính ngược. Dò
    trong các tóm tắt G6 của đề tài."""
    if not isinstance(js, Mapping) or js.get("loai") != "fagan":
        return []
    lr = [(js.get(x) or {}).get("lr") if isinstance(js.get(x), Mapping) else None for x in ("lr_duong", "lr_am")]
    for p in sorted(Path(out_dir).glob("G6_*analysis_summary.json")):
        try:
            dt = json.loads(p.read_text(encoding="utf-8")).get("dac_thu")
        except (OSError, ValueError, AttributeError):
            continue
        b = dt.get("bang_2x2") if isinstance(dt, Mapping) else None
        if not isinstance(b, Mapping) or [dt.get("lr_duong"), dt.get("lr_am")] != lr:
            continue
        o = [b.get(x) for x in ("tp", "fp", "fn", "tn")]
        if all(type(x) is int for x in o):
            tp, fp, fn, tn = o
            if any(1 <= x < k for x in (tp, tn, tp + fn, fp + tn, tp + fp, fn + tn, *((fp, fn) if con_lai else ()))):
                return [f"tỷ số khả dĩ của {p.name}"]
    return []


def kiem_hinh_luong(js: Mapping[str, Any], k: int) -> List[str]:
    """Hình sơ đồ luồng bản công bố: ô «< k» còn tính ngược được từ các hộp khác."""
    nhanh = js.get("nhanh") if isinstance(js.get("nhanh"), Mapping) else {}
    hien, che, qh = {}, {}, []
    for t, ds in nhanh.items():
        truoc, giua = None, []
        for i, b in enumerate(ds):
            o = (t, i)
            if b.get("che"):
                che[o] = b["che"]
            elif isinstance(b.get("n"), int):
                hien[o] = b["n"]
            else:
                continue
            ly = [((t, i, r), d) for r, d in enumerate(b.get("ly_do") or [])]
            for r, d in ly:
                if d.get("che"):
                    che[r] = d["che"]
                elif isinstance(d.get("n"), int):
                    hien[r] = d["n"]
            if ly and all(r in che or r in hien for r, _ in ly):
                qh.append(({**{r: 1 for r, _ in ly}, o: -1}, 0))
            if b.get("loai") == "loai":
                giua.append(o)
            elif b.get("loai") == "chinh":
                if truoc is not None:
                    qh.append(({truoc: 1, **dict.fromkeys(giua, -1), o: -1}, 0))
                truoc, giua = o, []
    return [str(nhanh[o[0]][o[1]].get("buoc")) for o in o_tinh_nguoc_duoc(qh, hien, che, k)]


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 8. THEO ĐỀ TÀI — quy tắc của SAP, mặt nạ chung cho câu văn, bảng, hình; và phép chấm của cổng
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def doc_quy_tac_de_tai(out_dir: Path, study: str) -> Dict[str, Any]:
    """`doc_quy_tac` trên SAP của đề tài, qua hợp đồng SAP máy đọc. Hợp đồng lỗi thời ⇒ hợp đồng tạm lập từ chính SAP
    hiện tại (`hop_dong_sap.doc_de_so`; lỗi hợp đồng do G7-AUTO-05/06/08 báo riêng). Hợp đồng chỉ mang các mục đánh số,
    nên khi nó không có quy tắc thì đọc thẳng văn bản SAP — thà che theo câu nằm ngoài mục còn hơn bỏ sót. Chưa có SAP ⇒
    KHONG_CO."""
    import hop_dong_sap as HD  # noqa: PLC0415 — chỉ nạp khi chấm một đề tài

    hd, _loi = HD.doc_de_so(Path(out_dir), study)
    qt = doc_quy_tac(hd or "")
    if qt["trang_thai"] != KHONG_CO:
        return qt
    try:
        return doc_quy_tac((Path(out_dir) / HD.ten_sap(study)).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return qt


def so_tiep_can(out_dir: Path) -> Dict[str, int]:
    """Số người theo kết quả tiếp cận của phân tích đáp ứng G6 (`bo_sung.so_theo_ma_ket_qua`); không có ⇒ {}."""
    for p in sorted(Path(out_dir).glob("G6_*_analysis_summary.json")):
        try:
            bs = json.loads(p.read_text(encoding="utf-8")).get("bo_sung")
        except (OSError, ValueError, AttributeError):
            continue
        so = bs.get("so_theo_ma_ket_qua") if isinstance(bs, dict) else None
        if isinstance(so, dict) and so:
            return {str(x): v for x, v in so.items() if type(v) is int}
    return {}


def mat_na(out_dir: Path, study: str, nhanh: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """{"quy_tac", "dap_ung", "luong"} — MỘT mặt nạ cho mọi nơi in số luồng và số tiếp cận của cùng bản thảo. `nhanh`:
    sổ luồng đã kiểm số học. SAP không ghi (hoặc không đọc được) quy tắc ⇒ hai mặt nạ None, mọi số giữ nguyên."""
    qt = doc_quy_tac_de_tai(out_dir, study)
    if qt["trang_thai"] != CO:
        return {"quy_tac": qt, "dap_ung": None, "luong": None}
    k, so = qt["nguong"], so_tiep_can(out_dir)
    du = che_dap_ung(so, k, qt["phan_con_lai"]) if so else None
    in_san = {v for x, v in du["so"].items() if x not in du["che"]} if du else set()
    return {"quy_tac": qt, "dap_ung": du,
            "luong": che_luong(nhanh, k, in_san, du["so_an"] if du else ())
            if nhanh and luong_dem_nguoi(nhanh) else None}


def _duy_nhat(qh: Sequence[QuanHe], hien: Mapping[Any, int], an: Iterable[Any]) -> List[Any]:
    """Ô ẩn mà chỉ cần cộng trừ các số đã in là ra (không dùng khoảng — người đọc có thể không biết ô đó dưới k)."""
    return [next(iter(a)) for a, _ in _khu_gauss(_con_lai(qh, hien, dict.fromkeys(an, "an"))) if len(a) == 1]


_DONG_LUONG = re.compile(r"được mời|từ chối|không tham gia|tham gia|phân bổ|sàng lọc|loại trừ|mất theo dõi|"
                         r"nhận can thiệp|đưa vào phân tích|"
                         r"được chọn|không gặp|tiếp cận|đủ (?:tiêu chuẩn|điều kiện)", re.IGNORECASE)
_SO_NGUOI_TRONG_CAU = re.compile(rf"(?<![\w.,/<–-])(?<!<\s)(?P<n>{_SO})(?=\s+(?:số\s+)?{_NGUOI}\b|\s*[/)]|"
                                 rf"\s*[.;,]?\s*$|;)|"
                                 rf"/(?P<m>{_SO})(?![\d/]|[.,]\d)|\b[nN]\s*=\s*(?P<k>{_SO})\b")


def _dong_luong(dong: Sequence[str]) -> List[str]:
    """Các dòng văn của phần Kết quả nói về luồng người tham gia (tuyển chọn, từ chối, mất theo dõi…)."""
    return [dong[i] for muc, loai, i, _, _ in _khoi(dong)
            if muc == "kq" and loai == "van" and not _BO_DONG.match(dong[i]) and _DONG_LUONG.search(dong[i])]


def _tong_buoc_loai_da_in(nhanh: Mapping[str, Sequence[Mapping[str, Any]]], k: int, cua_hop: Set[int],
                          da_in: Set[int]) -> Dict[tuple, int]:
    """{("gộp", nhánh, các bước loại liền nhau): tổng} — bản công bố nhập các bước ấy thành một và in tổng. Chỉ xét
    chuỗi có bước dưới k người và tổng không trùng số của một hộp có sẵn (trùng thì số in ra có thể là của hộp đó)."""
    ra: Dict[tuple, int] = {}
    for t, ds in nhanh.items():
        loai = [i for i, b in enumerate(ds) if b["loai"] == "loai" and b["n"]]
        for a, b in itertools.combinations(range(len(loai) + 1), 2):
            chuoi, tong = tuple(loai[a:b]), sum(ds[i]["n"] for i in loai[a:b])
            if len(chuoi) > 1 and any(ds[i]["n"] < k for i in chuoi) and tong in da_in and tong not in cua_hop:
                ra[("gộp", t, chuoi)] = tong
    return ra


def _doi_chieu_nguon(md: str, k: int, nhanh: Optional[Mapping[str, Any]], so: Mapping[str, int],
                     so_hinh: Iterable[int] = (), con_lai: bool = False) -> List[str]:
    """So bản thảo với số THẬT của sổ luồng và phân tích đáp ứng: hộp dưới k người mà các số NGƯỜI đã in (câu về luồng
    của phần Kết quả, hai bảng đáp ứng, hình luồng) cộng trừ ra được, và lý do loại dưới k người còn in số."""
    dong = md.split("\n")
    van = _dong_luong(dong)
    bang = ["\n".join(dong[i:j]) for muc, loai, i, j, _ in _khoi(dong)
            if loai == "bang" and muc == "kq" and _bang_dap_ung(dong[i:j])]
    dem = Counter(_i(next(x for x in m.groups() if x)) for d in van for m in _SO_NGUOI_TRONG_CAU.finditer(d))
    dem.update(so_hinh := list(so_hinh))
    dem_luong = set(dem)
    dem.update(_i(x) for x in re.findall(rf"(?<![\d.,<])(?<!<\s)(?:{_SO})(?![\d]|[.,]\d)", "\n".join(bang)))
    nhanh = nhanh if nhanh and luong_dem_nguoi(nhanh) else None
    loi: List[str] = []

    def do(gt: Mapping[Any, int], qh: Sequence[QuanHe], luon: Iterable[Any], ten) -> None:
        chung = Counter(gt.values())
        hien = {o: v for o, v in gt.items() if v == 0 or v >= k and dem[v] >= chung[v]}
        hien.update({o: gt[o] for o in luon})
        for o in _duy_nhat(qh, hien, [o for o in gt if o not in hien]):
            if 1 <= gt[o] < k:
                loi.append(f"luồng người tham gia — «{ten(o)}»: tính ngược được số dưới {k} người từ các số đã in")

    if nhanh and van:
        hop = {t: [{**b, "ly_do": []} for b in ds] for t, ds in nhanh.items()}
        gt, qh, chinh = _he_luong(hop)
        co_nhanh = any(t for t in nhanh)
        gop = _tong_buoc_loai_da_in(hop, k, set(gt.values()), dem_luong)
        do({**gt, **gop}, [*qh, *(({o: -1, **{(o[1], i): 1 for i in o[2]}}, 0) for o in gop)],
           [*gop, *(o for t, ds in chinh.items() if ds and (t or not co_nhanh)
                    for o in (ds[-1], *(ds[:1] if t else ())))],
           lambda o: nhanh[o[0]][o[1]]["buoc"])
        for b in (b for ds in nhanh.values() for b in ds):
            for d in b.get("ly_do") or []:
                if 1 <= d["n"] < k and re.search(rf"{re.escape(_chuan(d['ly_do']))}\s*\(?\s*{d['n']}\b(?![.,]\d)",
                                                 _chuan("\n".join(van))):
                    loi.append(f"luồng người tham gia — lý do «{d['ly_do']}»: in {d['n']} người")
    if so and (van or bang):
        g = che_dap_ung(so, k)["so"]
        ao, qh_ao = _con_lai_dap_ung(g, k) if con_lai else ({}, [])
        ten = {x: n for n, x in reversed(NHAN_DAP_UNG.items())}
        do({**g, **ao}, _qh_dap_ung(g) + qh_ao, ["phieu_hop_le"] if "phieu_hop_le" in g else [],
           lambda o: f"phần còn lại của {ten.get(o[1], o[1])}" if o in ao else ten.get(o, o))
    return loi


_ANH = re.compile(r"!\[[^\n]*?\]\((?P<tep>[^()\s]+)\)")


def _kiem_hinh(out_dir: Path, md: str, k: int, con_lai: bool = False) -> Tuple[List[str], List[str], List[int], int]:
    """Hình đã nhúng: (vi phạm, chưa đo được, số in trên hình luồng, số hình) — đọc tệp số liệu JSON cạnh hình."""
    loi: List[str] = []
    chua: List[str] = []
    so: List[int] = []
    tep = list(dict.fromkeys(m.group("tep") for m in _ANH.finditer(md)))
    for t in tep:
        ten = Path(t).name
        try:
            js = json.loads((Path(out_dir) / t).with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            chua.append(f"hình {ten}: không có tệp số liệu cạnh hình")
            continue
        nho = so_nho_trong_hinh(js, k, con_lai)
        loi += [f"hình {ten}: {x} cho tính ngược ô đã che" for x in ty_so_da_an(js, out_dir, k, con_lai)]
        if nho:
            loi.append(f"hình {ten}: còn {len(nho)} số người dưới {k} (vd {nho[0]})")
        if isinstance(js, dict) and js.get("loai") == "so_do_luong":
            loi += [f"hình {ten} — «{b}»: tính ngược được ô «< {k}»" for b in kiem_hinh_luong(js, k)]
            so += [b["n"] for ds in (js.get("nhanh") or {}).values() for b in ds if type(b.get("n")) is int]
    return loi, chua, so, len(tep)


def cham(out_dir: Path, study: str, md: str, nhanh: Optional[Mapping[str, Any]] = None) -> Optional[Dict[str, str]]:
    """Phép đo của cổng G7 (đối chiếu HAI CHIỀU với SAP): {"status", "evidence"}; None khi SAP không ghi quy tắc và bản
    thảo cũng không che ô nào.

      BLOCK   SAP có quy tắc mà bảng, câu hoặc hình công bố còn ô dưới k người (hay tính ngược ra được); hoặc bản thảo
      che
              ô trong khi SAP không ghi quy tắc;
      REVIEW  chưa đo được: SAP nhắc quy tắc mà không ra ngưỡng, cột chưa biết có phải số người, hình thiếu tệp số liệu,
              bản thảo chưa có ô số người nào — không tính là đạt."""
    qt = doc_quy_tac_de_tai(out_dir, study)
    if qt["trang_thai"] == KHONG_CO:
        che = _o_ghi_nho_hon(md)
        return {"status": "BLOCK", "evidence": "SAP không ghi quy tắc công bố ô nhỏ mà bản thảo che ô: "
                + "; ".join(che[:3])} if che else None
    if qt["trang_thai"] == KHONG_DOC_DUOC:
        return {"status": "REVIEW", "evidence": f"quy tắc công bố ô nhỏ: chưa đo được — {qt['ly_do']}"}
    k, con_lai = qt["nguong"], qt["phan_con_lai"]
    kq = kiem_ban_thao(md, k, con_lai)
    loi_hinh, chua_hinh, so_hinh, n_hinh = _kiem_hinh(out_dir, md, k, con_lai)
    loi = kq["vi_pham"] + loi_hinh + _doi_chieu_nguon(md, k, nhanh, so_tiep_can(out_dir), so_hinh, con_lai)
    chua = kq["chua_do"] + chua_hinh
    dau = (f"quy tắc công bố của SAP (ô dưới {k} người phải gộp hoặc che"
           + ("; áp cả cho phần còn lại của nhóm" if con_lai else "") + ")")
    if loi:
        return {"status": "BLOCK", "evidence": f"{dau}: {len(loi)} chỗ vi phạm — " + "; ".join(loi[:4])
                + (f"; và {len(loi) - 4} chỗ khác" if len(loi) > 4 else "")}
    if chua or not kq["so_o"]:
        return {"status": "REVIEW", "evidence": f"{dau}: chưa đo được — "
                + ("; ".join(chua[:4]) if chua else "bản thảo chưa có ô số người nào")}
    return {"status": "PASS", "evidence": f"{dau}: {kq['so_o']} ô số người và {n_hinh} hình không còn ô vi phạm"}


def _o_ghi_nho_hon(md: str) -> List[str]:
    """Ô đếm ghi «< số» trong các bảng kết quả (dấu hiệu bản thảo đã che ô)."""
    dong, ra = md.split("\n"), []
    for muc, loai, i, j, truoc in _khoi(dong):
        if loai == "bang" and muc == "kq":
            b = Bang(dong[i:j], 0, truoc, kiem=True)
            ra += [f"hàng «{b.hang[o[0]][0]}», cột «{b.dau[o[1]]}»" for o, (v, _) in b.o.items() if v == "nho"]
    return ra
