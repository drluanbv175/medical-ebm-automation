#!/usr/bin/env python3
"""So từng CỤM SỐ của bản thảo cuối với kết quả phân tích G6 (29/12/2026, bác sĩ: «Sửa cổng G7»).

Vì sao có mô-đun này: ngày 28/12/2026 bốn bản thảo diễn tập bị sửa sau khi máy dựng xong (tỷ số 1,33 thành 0,33;
198/1490 ca thành 98/1490; thêm câu «chọn mô hình có p nhỏ nhất»; thêm câu nhân quả ở nghiên cứu thuần tập) vẫn đạt
cổng G7 rồi đi tới bước khoá gói phát hành. Máy chỉ so từng số lúc DỰNG bản thảo; cổng chỉ hỏi N phân tích có mặt không.

CỤM SỐ là các số phải đi cùng nhau: ước lượng + hai cận khoảng tin cậy [+ p] · n/N (%) · n (%) · n/N · trung vị + tứ
phân vị · trung bình ± độ lệch chuẩn. Luật: mọi số của một cụm phải nằm trong CÙNG MỘT bản ghi của kết quả G6 (một ngoặc
nhọn của tệp JSON, một dòng hoặc một cụm của bảng kết quả), so ở đúng số chữ số lẻ mà bản thảo in. So từng số rời thì số
sai vẫn hay trùng một số khác trong tệp, còn số đúng đã làm tròn thì bị báo oan (435/658 số, đo 28/12/2026).

Phạm vi: Tóm tắt (trừ đoạn Đặt vấn đề, Mục tiêu), Kết quả, Bàn luận, Kết luận. Câu Bàn luận dẫn nghiên cứu khác không
xét. Bản gửi đi (`ban_nop_g7`) và bản tiếng Anh `G7_A8_MANUSCRIPT_EN_<mã>.md` xét cùng luật.

GIỚI HẠN: bài lấy ĐÚNG số của một phân tích khác (ước lượng của phân nhóm ghi thành kết quả chính) thì cụm số vẫn khớp;
phần đó do phản biện G8 và thống kê viên phản biện đọc. Một số đứng riêng («giảm 13,3%») không thuộc cụm nào nên không
xét. Máy chỉ so số, không hiểu câu. Cần bác sĩ kiểm chứng.

Chạy riêng: python3 tools/khop_so_ban_thao.py --study <mã>
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

# ── Số, khoảng, nhãn khoảng tin cậy ──────────────────────────────────────────────────────────────────────────────────
_SO = {"vi": r"[-−]?(?:\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:[.,]\d+)?)",
       "en": r"[-−]?(?:\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:[.,]\d+)?)"}
_SO_DEM = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+)(?![.,]?\d)"  # số đếm, có thể có dấu nhóm nghìn
_TRUOC = r"(?<![\d.,/])"
_NOI = r"\s*(?:–|—|-|đến|tới|to|and|và|;|,(?=\s)|~)\s*"
_VIET_TAT = r"(?:\s*[(\[](?:KTC|CI|CrI|PI|IQR)[)\]])?"
_NHAN_KTC = (rf"(?:(?:khoảng\s+(?:tin\s+cậy|dự\s+báo){_VIET_TAT}|KTC|CI|CrI)\s*\d{{2}}(?:[.,]\d+)?\s*%"
             r"|\d{2}(?:[.,]\d+)?\s*%\s*-?\s*(?:KTC|CI|CrI|(?:confidence|credible|prediction)\s+intervals?"
             rf"{_VIET_TAT}))")
_NHAN_TPV = rf"(?:khoảng\s+)?(?:tứ\s+phân\s+vị|IQR|TPV|KTPV|interquartile\s+ranges?|Q1\s*[–-]\s*Q3){_VIET_TAT}"
_NHAN_SD = r"(?:SD|ĐLC|độ\s+lệch\s+chuẩn|standard\s+deviations?)"
_NGUOI_ANH = (r"(?:participants?|patients?|people|persons?|subjects?|cases?|controls?|women|men|children|adults?|"
              r"users?|events?|records?|respondents?)(?!\w)")
_NGUOI = (r"(?:(?:người|bệnh\s+nhân|phụ\s+nữ|trẻ|ca|trường\s+hợp|hồ\s+sơ|bệnh\s+án|đối\s+tượng|lượt|phiếu|biến\s+cố)"
          rf"(?!\w)|{_NGUOI_ANH})")
_TU = r"\s+[^\W\d_][\w'’/+-]*"  # một chữ, không phải số
_THOI_GIAN = r"(?:năm|tháng|tuần|ngày|giờ|phút|tuổi|years?|months?|weeks?|days?|hours?|minutes?)(?!\w)"
#: đứng sau một số thì số ấy là thời gian, liều, số mục của một bảng kiểm…, không phải số người
_DON_VI = (rf"\s*(?:{_THOI_GIAN}|(?:lần|điểm|mục|câu|bước|tiêu\s+chí|m?g|kg|m?l|mmol|mmHg|cm|times?|points?|items?|"
           r"criteria|questions?)(?!\w))")
#: từ số ca tới mẫu số: «198/1490», «198 ca gãy xương trong số 1490», «198 of the 1,490»
_TREN = r"(?:trong(?:\s+(?:tổng\s+)?số)?|trên(?:\s+tổng\s+số)?|(?:out\s+)?of(?:\s+the)?)"
_TOI_MAU = rf"(?:\s*/\s*|(?!{_DON_VI})(?:{_TU}){{0,7}}?\s+{_TREN}\s+)"
#: danh từ sau mẫu số: «1490 người dùng PPI», «1,490 long-term users»
_SAU_MAU = rf"(?:(?:\s+|(?:\s+[A-Za-z-]+){{1,3}}?\s+(?={_NGUOI_ANH})){_NGUOI}(?:{_TU}){{0,7}}?)"
#: chữ dẫn vào phần trăm: «(tỷ lệ 13,3%)», «, chiếm 13,3%»
_DAN_PT = (r"(?:(?:chiếm|tương\s+(?:đương|ứng)|t[ỷỉ]\s+lệ|tức(?:\s+là)?|khoảng|hay|đạt|bằng|là|nguy\s+cơ|or|about|"
           r"[=≈~])\s*){0,3}")
_P_KEM = r"(?:\s*[\])]?\s*[;,]?\s*p\s*(?P<dau{0}>[=<>≤≥])\s*(?P<p{0}>\d*[.,]\d+))?"
_KIEU_P = re.compile(r"(?:^|_)p(?:_|$)|p_?val", re.I)
_KIEU_PT = re.compile(r"pct|percent|phan_tram|ty_le|%", re.I)
#: khoá có thể mang một tỷ lệ lớn hơn 1 (ghi sẵn theo phần trăm); khoá khác (ngưỡng 2,67, OR 1,39) thì không
_CO_THE_PT = re.compile(r"pct|percent|phan_tram|ty_le|%|prop|preval|hien_mac|nguy_co|risk|rate|uoc_luong|estimate|sens|"
                        r"spec|ppv|npv|do_nhay|do_dac_hieu|dong_thuan|gia_tri|value", re.I)
#: số đi cạnh một khoảng tin cậy nhưng không phải ước lượng của khoảng ấy: thống kê kiểm định, sai số chuẩn, cỡ mẫu
_KHONG_UOC = re.compile(r"(?:q|k|n|df|bac_tu_do|se|mcse|var|chi2|tau2?)(?:_\w*)?", re.I)
_KIEU_KHOANG = re.compile(r"(?:^|_)(?:ci|cri|ktc|khoang|iqr|tpv)(?:_|\d|$)", re.I)

#: câu dẫn nghiên cứu khác: số tham khảo [12], số mũ sau dấu câu, PMID, DOI, «và cộng sự», «et al.», «Smith (2019)»
_TRICH = re.compile(r"\[\s*\d+(?:\s*[,;–-]\s*\d+)*\s*\]|<sup>\s*\d|(?<=[.,;:)”\"»])[⁰¹²³⁴-⁹]+|\bPMID\b|\bDOI\b|"
                    r"\bet\s+al\b|và\s+cộng\s+sự|\bvà\s+cs\b|\bcs\.|\([^()\n]{2,60},\s*(?:19|20)\d{2}[a-z]?\)|"
                    r"\w\s*\((?:19|20)\d{2}[a-z]?\)", re.I)
#: câu nói về kết quả của chính nghiên cứu này
_CUA_MINH = re.compile(r"nghiên\s+cứu\s+(?:này|của\s+chúng\s+tôi)|đề\s+tài\s+này|chúng\s+tôi\s+(?:ghi\s+nhận|thấy|"
                       r"tìm\s+thấy|quan\s+sát)|kết\s+quả\s+(?:này|của\s+chúng\s+tôi)|\b(?:our|this|the\s+present)\s+"
                       r"(?:study|trial|cohort|analysis|results?|findings?)\b|\bwe\s+(?:found|observed)\b", re.I)
#: câu nói chiều giảm bằng chữ thì được viết hiệu số không có dấu trừ («giảm 5,2 mmHg»)
_CHIEU_GIAM = re.compile(r"giảm|thấp\s+hơn|ít\s+hơn|nhỏ\s+hơn|ngắn\s+hơn|kém\s+hơn|\bhạ\b|\blower|\bless\b|\bfewer|"
                         r"\bshorter|\bsmaller|\bdecreas|\breduc|\bdeclin|\bfell\b|\bfall|\bdrop", re.I)
#: chữ đứng ngay trước một số nguyên làm nó thành nhãn («tháng 6 (48,3%)»), không phải số người
_NHAN_SO = re.compile(r"(?:tháng|tuần|ngày|năm|giờ|thứ|bậc|độ|mức|nhóm|giai\s+đoạn|vòng|lần|bảng|hình|mục|phần|type|"
                      r"týp|typ|month|week|day|year|hour|group|stage|grade|phase|round|table|figure|item|class|level|"
                      r"\bt)\s*$", re.I)
_NHAN_DOAN = re.compile(r"^\s*(?:#{1,6}\s+)?([^\W\d][^:.\n]{2,40}?)\s*(?::|(?<=\w)\s*$)")
#: nhãn in đậm không có dấu hai chấm, lối JAMA: «**Importance** …», «**Results** …» (dấu ** đã thành khoảng trắng)
_NHAN_DAM = re.compile(r"^\s*(Importance|Context|Rationale|Purpose|Question|Background|Introduction|Objectives?|Aims?|"
                       r"(?:Trial\s+)?Registration|Keywords?|Design[^.\n]{0,30}?|Participants|Interventions?|Exposures?|"
                       r"Main\s+Outcomes?[^.\n]{0,20}?|Methods|Results|Findings|Conclusions?[^.\n]{0,20}?|Meaning|"
                       r"Interpretation)\s{2,}(?=\S)", re.I)
_DOAN_KHONG_XET = re.compile(r"^\s*(?:Importance|Context|Rationale|Purpose|Question|Background|Introduction|"
                             r"Objectives?|Aims?|Registration|Trial\s+registration|Keywords?|Đặt\s+vấn\s+đề|Bối\s+cảnh|Mở\s+đầu|"
                             r"Cơ\s+sở|Mục\s+tiêu|Đăng\s+ký|Từ\s+khoá|Từ\s+khóa)\b", re.I)
_MUC = {"tom_tat": ("Tóm tắt", r"TÓM\s+TẮT|(?:STRUCTURED\s+)?ABSTRACT|SUMMARY"),
        "ket_qua": ("Kết quả", r"KẾT\s+QUẢ|RESULTS|SUPPLEMENTARY\s+RESULTS"),
        "ban_luan": ("Bàn luận", r"BÀN\s+LUẬN|DISCUSSION"),
        "ket_luan": ("Kết luận", r"KẾT\s+LUẬN|CONCLUSIONS?")}
DEM = ("n/N (%)", "n (%)", "n/N")
#: «13 trong 100 người», «2 trên 1000 ca»: tần suất tự nhiên, không phải số người của nghiên cứu
_MAU_TRON = (100, 1000, 10_000, 100_000)


@dataclass(frozen=True)
class Cum:
    """Một cụm số của bản thảo: loại, các chữ số đúng như in, câu chứa nó, mục và số dòng."""
    loai: str
    chu: Tuple[str, ...]
    dau_p: str
    p: str
    muc: str
    dong: int
    cau: str
    goc: str
    nn: str = "vi"
    thay: Tuple[str, ...] = ()


@dataclass(frozen=True)
class BanGhi:
    """Một bản ghi của kết quả G6: mọi số, các số đếm, các số có thể là phần trăm, các giá trị p, tệp, chữ gốc, và nhóm
    (khoá đầu và khoá cuối trong tệp JSON) để ghép «n, N» với tỷ lệ của cùng một nhóm nằm ở ngoặc nhọn khác. `suy`: số
    cộng trừ được từ kết quả, tệp không ghi sẵn; số lớn nhất là mẫu số. `khoang`: các cặp cận đi liền nhau; `uoc`: các
    số có thể là ước lượng của những khoảng ấy."""
    so: Tuple[float, ...]
    dem: Tuple[int, ...]
    pt: Tuple[float, ...]
    p: Tuple[float, ...]
    tep: str
    chu: str
    nhom: str = ""
    suy: bool = False
    khoang: Tuple[Tuple[float, float], ...] = ()
    uoc: Tuple[float, ...] = ()


@dataclass
class KetQuaSo:
    """`lech`: số trái kết quả G6, cổng dừng. `xem`: máy chưa kết luận được, người phải rà. `cum`: các cụm đã báo."""
    lech: List[str] = field(default_factory=list)
    xem: List[str] = field(default_factory=list)
    so_cum: int = 0
    cum: List[Cum] = field(default_factory=list)


def doc_so(chu: str, nn: str = "vi") -> Tuple[float, int]:
    """(giá trị, số chữ số lẻ) của một số viết theo ngôn ngữ của bài: «1.234,5» tiếng Việt, «1,234.5» tiếng Anh."""
    s = chu.replace("−", "-").strip()
    dau, nghin = re.findall(r"[.,]", s), "." if nn == "vi" else ","
    if len(set(dau)) == 2:  # «1.234,5», «1,234.5»: dấu sau cùng là dấu thập phân, ở cả hai cách viết
        s = s.replace("." if dau[-1] == "," else ",", "")
    elif len(dau) > 1 or (dau == [nghin] and re.fullmatch(r"-?[1-9]\d{0,2}[.,]\d{3}", s)):
        s = re.sub(r"[.,]", "", s)
    s = s.replace(",", ".")
    return float(s), len(s.split(".")[1]) if "." in s else 0


# ── Kết quả G6 ───────────────────────────────────────────────────────────────────────────────────────────────────────

#: «95% CI», «KTC 95%» trong tệp kết quả: số 95 là mức tin cậy, không phải kết quả
_MUC_TIN_CAY = re.compile(_NHAN_KTC, re.I)
#: ngày giờ, đường dẫn, mã bài, số mục của SAP: có chữ số nhưng không phải kết quả
_KHONG_PHAI_KQ = re.compile(r"\d{4}-\d{2}(?:-\d{2})?(?:[T ][\d:.+Z-]+)?|\d{1,2}/\d{1,2}/\d{4}|(?:/[\w.~-]+){2,}|"
                            r"\bPMID:?\s*\d+|\bdoi:?\s*\S+|\b10\.\d{4,}/\S+|§\s*\d+|"
                            r"\d+\s+(?:đạt|vi\s+phạm|không\s+áp\s+dụng|chưa\s+đo)\b", re.I)
_S_KQ = r"-?\d+(?:[.,]\d+)?"
_DAU_KQ = r"(?<![\w.,/])"
#: các cách một dòng chữ ghi số đi cùng nhau: n/N (x%) · n (x%) · ước lượng (cận–cận) · trung bình ± độ lệch chuẩn
_CUM_DONG = (re.compile(rf"{_DAU_KQ}(\d+)\s*/\s*(\d+)\s*\(\s*({_S_KQ})\s*%?\s*\)"),
             re.compile(rf"{_DAU_KQ}({_S_KQ})\s*%?\s*[\[(]\s*:?\s*({_S_KQ})\s*%?{_NOI}({_S_KQ})\s*%?\s*[\])]", re.I),
             re.compile(rf"{_DAU_KQ}({_S_KQ})\s*±\s*({_S_KQ})"),
             re.compile(rf"{_DAU_KQ}(\d+)\s*\(\s*({_S_KQ})\s*%?\s*\)"))
#: «0,598–0,778» trong một hàng của bảng kết quả
_KHOANG_DONG = re.compile(rf"{_DAU_KQ}({_S_KQ})\s*%?\s*(?:–|—|đến|tới)\s*({_S_KQ})(?![\w,.]*\d)")
_P_DONG = re.compile(r"(?<![\w.])p\s*[=<>≤≥]?\s*[=<>≤≥]?\s*(\d*[.,]\d+)", re.I)
#: «ALT > 200 U/L»: số sau dấu so sánh là ngưỡng, không phải số người
_NGUONG = re.compile(rf"[<>≤≥]=?\s*{_S_KQ}")
_CHU_SO = re.compile(r"(?<![\w.,])-?\d+(?:[.,]\d+)?(?!\w)")
#: danh sách dài (điểm của đường cong, trị số từng người, từng lần lấy mẫu lại) thì số nào cũng có, không dùng để so
_DAI_NHAT = 8


def _f(x: str) -> float:
    return float(x.replace(",", "."))


def _sach_dong(v: str) -> str:
    return _MUC_TIN_CAY.sub(" ", _KHONG_PHAI_KQ.sub(" ", v)).replace("−", "-")


def _la_so(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _gon(o: Any) -> str:
    return re.sub(r"\s+", " ", o if isinstance(o, str) else json.dumps(o, ensure_ascii=False)).strip()[:170]


def _so_dem(v: float) -> bool:
    return v >= 0 and abs(v - round(v)) < 1e-9


def _tu_chu(chu: str, tep: str, ra: List[BanGhi], p_ngoai: Sequence[float] = ()) -> List[float]:
    """Một dòng chữ của tệp kết quả ⇒ bản ghi. Dòng ghi số theo cụm («308/3267 (9.4%)», «1.33 (1.13–1.57)») thì mỗi cụm
    là một bản ghi, để số của nhóm này không ghép được với số của nhóm kia; dòng khác thì cả dòng là một bản ghi.
    Trả các số của dòng khi nó chỉ gồm số («< 0.001», «1.13–1.57»), để ghép vào ngoặc nhọn chứa nó."""
    v = _sach_dong(chu)
    p = (*(_f(x) for x in _P_DONG.findall(v)), *p_ngoai)
    con, co_cum = v, False
    for k, mau in enumerate(_CUM_DONG):
        for m in mau.finditer(con):
            c = tuple(_f(x) for x in m.groups())
            la_dem = k in (0, 3)
            ra.append(BanGhi(c, tuple(int(x) for x in c[:-1]) if la_dem else (), c[-1:] if la_dem else (), p, tep,
                             _gon(chu)))
            co_cum = True
        con = mau.sub(" ", con)
    if co_cum:
        return []
    chu_so = _CHU_SO.findall(v.replace("%", " "))
    so = tuple(_f(x) for x in chu_so)
    if len(so) >= 2:
        dem = tuple(int(x) for x in _CHU_SO.findall(_NGUONG.sub(" ", v.replace("%", " "))) if x.isdigit())
        khoang = tuple((_f(a), _f(b)) for a, b in _KHOANG_DONG.findall(v))
        ra.append(BanGhi(so, dem, so, p, tep, _gon(chu), khoang=khoang,
                         uoc=tuple(_f(x) for x in _CHU_SO.findall(_KHOANG_DONG.sub(" ", v).replace("%", " ")))))
    con_chu = re.sub(r"\b(?:đến|to|tới|p|n|KTC|CI)\b", "", v)
    return list(so) if len(re.findall(r"[^\W\d_]", con_chu)) <= 3 else []


def _tach_ban_ghi(o: Any, tep: str, ra: List[BanGhi], duong: Tuple[str, ...] = ()) -> None:
    """Mỗi ngoặc nhọn, mỗi danh sách số ngắn và mỗi chuỗi có số của tệp JSON là một bản ghi."""
    if isinstance(o, Mapping):
        tang: List[float] = []
        sau: List[float] = []
        pt: List[float] = []
        p: List[float] = []
        ty_le: List[float] = []
        uoc: List[float] = []
        cap: List[Tuple[float, float]] = []
        for k, v in o.items():  # p trước: «MD=… (95%CI …)» và p thường nằm ở hai khoá của cùng một ngoặc nhọn
            if _KIEU_P.search(str(k)):
                p += [float(v)] if _la_so(v) else [_f(x) for x in _CHU_SO.findall(v)] if isinstance(v, str) else []
        for k, v in o.items():
            khoang, con = bool(_KIEU_KHOANG.search(str(k))), []  # type: bool, List[float]
            if _la_so(v):
                (pt if _KIEU_PT.search(str(k)) else tang).append(float(v))
                ty_le += [float(v)] if _CO_THE_PT.search(str(k)) or 0 < v < 1 else []
                uoc += [] if _KHONG_UOC.fullmatch(str(k)) else [float(v)]
            elif isinstance(v, (list, tuple)) and v and len(v) <= _DAI_NHAT and all(_la_so(x) for x in v):
                # cận của một khoảng không phải tỷ lệ của n: «4 (30,0%)» không khớp nhờ cận dưới 0,29999
                con = list(map(float, v))
                (sau if khoang else pt if _KIEU_PT.search(str(k)) else tang).extend(con)
                ty_le += [] if khoang else con
            elif isinstance(v, str) and len(v) < 200:
                con = _tu_chu(v, tep, ra, p)
                (sau if khoang else tang).extend(con)
                ty_le += [] if khoang else con
                uoc += [] if khoang else con
            elif isinstance(v, Mapping):
                con = [float(x) for x in v.values() if _la_so(x)]
                sau += con if len(con) <= 2 else []  # {"ci": {"thap": …, "cao": …}}; ba số trở lên là bản ghi riêng
            if khoang and len(con) == 2:
                cap.append((con[0], con[1]))
        if p or len(tang) + len(pt) + len(sau) >= 2:
            # bốn ô của bảng 2×2 không phải tử số và mẫu số của nhau; `_cong_bang_2x2` ghi các cặp đúng
            dem = () if _la_2x2(o) else tuple(int(round(x)) for x in tang if _so_dem(x))
            ra.append(BanGhi((*tang, *pt, *sau), dem, tuple(ty_le),
                             tuple(p), tep, _gon(o), f"{duong[0]}|{duong[-1]}" if duong else "", khoang=tuple(cap),
                             uoc=tuple(uoc)))
        _cong_nhom(o.values(), tep, ra, duong)
        _cong_bang_1(o, tep, ra)
        _cong_bang_2x2(o, tep, ra)
        for k, v in o.items():
            if isinstance(v, (Mapping, list, tuple)):
                _tach_ban_ghi(v, tep, ra, (*duong, str(k)))
    elif isinstance(o, (list, tuple)):
        so: List[float] = []
        if len(o) <= 3 * _DAI_NHAT and all(_la_so(x) or isinstance(x, str) for x in o):  # một hàng của bảng
            for v in o:
                so += [float(v)] if _la_so(v) else _tu_chu(v, tep, ra) if len(v) < 200 else []
            if 2 <= len(so) <= _DAI_NHAT:
                dem = tuple(int(round(x)) for x in so if _so_dem(x))
                ra.append(BanGhi(tuple(so), dem, tuple(so), (), tep, _gon(o)))
            return
        _cong_nhom(o, tep, ra, duong)
        for v in o:
            if isinstance(v, str) and len(v) < 200:
                _tu_chu(v, tep, ra)
            elif not _la_so(v):
                _tach_ban_ghi(v, tep, ra, duong)


#: một mức của biến phân loại trong Bảng 1: «2: 144(34%)», «617 (41.4%)»
_MUC_BANG_1 = re.compile(r"(?:^|;)\s*(?:([^;]*):)?\s*(\d+)\s*\(\s*\d+(?:\.\d+)?\s*%\s*\)\s*(?=;|$)")


def _cong_nhom(ds: Iterable[Any], tep: str, ra: List[BanGhi], duong: Tuple[str, ...]) -> None:
    """Các nhóm cùng khuôn {n, số ca} ⇒ thêm bản ghi cộng cả các nhóm: «506/4757 (10,6%)» khi G6 chỉ ghi từng nhóm."""
    khuon: Dict[Tuple[str, ...], List[Mapping[str, Any]]] = {}
    for x in ds:
        if isinstance(x, Mapping) and len(k := tuple(k for k, v in x.items() if type(v) is int and v >= 0)) >= 2:
            khuon.setdefault(k, []).append(x)
    for khoa, nhom in khuon.items():
        if len(nhom) >= 2:
            tong = tuple(sum(x[k] for x in nhom) for k in khoa)
            ra.append(BanGhi(tong, tong, (), (), tep, f"cộng {len(nhom)} nhóm của {'/'.join(duong[-2:])}: "
                                                      f"{dict(zip(khoa, tong))}"[:170], suy=True))


def _cong_bang_1(o: Mapping[str, Any], tep: str, ra: List[BanGhi]) -> None:
    """Số mà người viết cộng trừ được từ Bảng 1: mẫu số của nhóm đặt cạnh số ca («617/1490»), phần còn lại («873 nữ»),
    cả các nhóm («1970/4757»), các mức liền nhau gộp lại («hài lòng và rất hài lòng»). Phép tính sai thì không có ở
    đây."""
    co, hang = o.get("n_per_group"), o.get("rows")
    if not (isinstance(co, Mapping) and isinstance(hang, list) and all(type(x) is int for x in co.values())):
        return
    tong = sum(co.values())
    ra.append(BanGhi((*co.values(), tong), (*co.values(), tong), (), (), tep, f"số người từng nhóm: {dict(co)}"[:170]))
    for h in hang:
        gt = h.get("gia_tri") if isinstance(h, Mapping) else None
        if not isinstance(gt, Mapping):
            continue
        cot: List[Tuple[str, List[int], int]] = []
        ca: Dict[str, int] = {}
        for g, v in gt.items():
            muc = [(a.strip(), int(n)) for a, n in _MUC_BANG_1.findall(str(v))]
            mau = sum(n for _a, n in muc) if len(muc) > 1 else int(co.get(g) or 0)
            if muc and mau:
                cot.append((str(g), [n for _a, n in muc], mau))
                for a, n in muc:
                    ca[a] = ca.get(a, 0) + n
        if len(cot) > 1 and len(cot) == len(gt):
            cot.append(("mọi nhóm", list(ca.values()), sum(x[2] for x in cot)))
        for g, ds, mau in cot:
            for i in range(len(ds)):
                for j in range(i + 1, len(ds) + 1):
                    if (n := sum(ds[i:j])) < mau:
                        ra.append(BanGhi((n, mau, mau - n), (n, mau, mau - n), (), (), tep,
                                         f"Bảng 1, {h.get('variable')}, {g}: {n}/{mau}", suy=True))


def _la_2x2(o: Mapping[str, Any]) -> bool:
    return all(type(o.get(k)) is int for k in ("tp", "fp", "fn", "tn"))


def _cong_bang_2x2(o: Mapping[str, Any], tep: str, ra: List[BanGhi]) -> None:
    """Tử số và mẫu số của các chỉ số chẩn đoán («độ nhạy 17/48 (35,4%)», chuẩn STARD đòi ghi) khi G6 chỉ ghi bốn ô."""
    if not _la_2x2(o):
        return
    tp, fp, fn, tn = (o[k] for k in ("tp", "fp", "fn", "tn"))
    tong = tp + fp + fn + tn
    for n, mau in ((tp, tp + fn), (tn, tn + fp), (tp, tp + fp), (tn, tn + fn), (tp + fn, tong), (tp + fp, tong),
                   (tp + tn, tong)):
        ra.append(BanGhi((n, mau, mau - n), (n, mau, mau - n), (), (), tep, f"bảng 2×2: {n}/{mau}", suy=True))


def tep_ket_qua(out_dir: Path) -> List[Path]:
    """Tệp kết quả phân tích của đề tài: đúng khuôn tên bộ máy G6 ghi ở gốc, và hai thư mục kết quả."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415 — import lười

    d = Path(out_dir)
    goc = [p for p in sorted(d.glob("G6*")) if p.is_file()
           and (DG.TEP_KET_QUA_GOC.fullmatch(p.name) or p.name == "G6_SAP_ket_qua.json")]
    sau = [p for t in DG.THU_MUC_KET_QUA for p in sorted((d / t).rglob("*"))
           if p.is_file() and p.suffix.lower() in DG.DUOI_VAN_BAN]
    return goc + sau


def ban_ghi_g6(out_dir: Path) -> List[BanGhi]:
    """Mọi bản ghi số của kết quả G6. Tệp JSON mang dấu dữ liệu khác bản đã khoá thì bỏ (G7-AUTO-03 báo riêng)."""
    d, ra = Path(out_dir), []  # type: Tuple[Path, List[BanGhi]]
    khoa = ""
    try:
        khoa = str(json.loads((d / "DATA_LOCK_manifest.json").read_text(encoding="utf-8")).get("sha256") or "").lower()
    except (OSError, ValueError, AttributeError):
        pass
    for p in tep_ket_qua(d):
        try:
            chu = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        ten = p.relative_to(d).as_posix()
        if p.suffix.lower() == ".json":
            try:
                o = json.loads(chu)
            except ValueError:
                continue
            dau = (o.get("data_lock") or {}).get("sha256") if isinstance(o, Mapping) \
                and isinstance(o.get("data_lock"), Mapping) else None
            if khoa and dau and str(dau).lower() != khoa:
                continue
            _tach_ban_ghi(o, ten, ra)
        else:
            for dong in chu.splitlines():
                _tu_chu(dong.replace("|", " "), ten, ra)
    return ra + _so_tuyen_chon(d) + _so_tuan_thu(d)


def _so_tuan_thu(out_dir: Path) -> List[BanGhi]:
    """Số người của phân tích theo đề cương trên số người của phân tích chính, từng nhóm («81/109 người đạt mức tuân thủ
    định trước», CONSORT 2025 mục 24a): cả hai số có trong kết quả G6 nhưng nằm ở hai tệp."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười, tránh vòng import

    return [BanGhi((tu, mau, mau - tu), (tu, mau, mau - tu), (), (), "G6_SAP_ket_qua.json",
                   f"nhóm {ma}: {mau} người, đạt mức tuân thủ của phân tích theo đề cương: {tu}"[:170], suy=True)
            for ma, tu, mau in G7.so_tuan_thu_theo_nhom_g7(out_dir)]


def _cong_nhanh(nhanh: Sequence[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Các hộp của sổ tuyển chọn cộng cả các nhánh, theo vị trí; các nhánh khác số hộp thì chỉ cộng hộp đầu và cuối."""
    if len(nhanh) < 2:
        return []
    if len({tuple(b["loai"] for b in hop) for hop in nhanh}) > 1:
        chinh = [[b for b in hop if b["loai"] == "chinh"] for hop in nhanh]
        nhanh = [[x[0], x[-1]] for x in chinh if x]
    ra = []
    for cung in zip(*nhanh):
        ly: Dict[str, int] = {}
        for b in cung:
            for d in b.get("ly_do") or []:
                ly[d["ly_do"]] = ly.get(d["ly_do"], 0) + (d["n"] or 0)
        ra.append({"buoc": cung[0]["buoc"], "loai": cung[0]["loai"], "n": sum(b["n"] for b in cung),
                   "ly_do": [{"ly_do": k, "n": n} for k, n in ly.items()]})
    return ra


def _so_tuyen_chon(out_dir: Path) -> List[BanGhi]:
    """Số người ở từng bước của sổ tuyển chọn: chương Kết quả in các số này («428/515 (83,1%) đồng ý tham gia», «102
    trong 1302 người đã phân bổ không có trong tập phân tích») mà G6 không tính. Chỉ ghép một bước với các bước SAU nó
    và với lý do của chính nó: người đã bị loại không nằm trong số còn lại. Sổ còn thiếu số hoặc lệch số học thì không
    dùng."""
    import run_g7_auto as G7  # noqa: PLC0415 — import lười, tránh vòng import

    goc = (G7._so_do_luong_goc_g7(out_dir, out_dir.name) or {}).get("nhanh") or {}
    tep, chung, rieng = f"SO_DO_LUONG_{out_dir.name}.csv", goc.get("", []), [h for t, h in goc.items() if t and h]
    cap: Dict[Tuple[int, int], str] = {}
    loai: Dict[str, int] = {}
    for chuoi in ([*chung, *_cong_nhanh(rieng)], *([*chung, *h] for h in rieng)):
        for k, b in enumerate(chuoi):
            sau = [(d["ly_do"], d["n"]) for d in b.get("ly_do") or []]
            for c in chuoi[k + 1:] if b["loai"] != "loai" else ():
                sau += [(c["buoc"], c["n"]), *((d["ly_do"], d["n"]) for d in c.get("ly_do") or [])]
            for ten, n in sau:
                if type(n) is int and n <= b["n"]:
                    cap.setdefault((n, b["n"]), f"{b['buoc']}: {b['n']}; {ten}: {n}")
    ra = [BanGhi((n, mau, mau - n), (n, mau, mau - n), (), (), tep, chu[:170], suy=True)
          for (n, mau), chu in cap.items()]
    # «66 trong 966 người đã qua các bước chọn khác»: người bị loại vì một lý do so với họ cộng người được phân tích
    for b in (b for hop in goc.values() for b in hop if b["loai"] == "loai"):
        for ten, n in ((b["buoc"], b["n"]), *((d["ly_do"], d["n"]) for d in b.get("ly_do") or [])):
            loai[ten] = loai.get(ten, 0) + (n or 0)
    cuoi = sum(next((b["n"] for b in reversed(hop) if b["loai"] == "chinh"), 0) for hop in rieng or [chung])
    for ten, n in loai.items():
        ra.append(BanGhi((n, n + cuoi), (n, n + cuoi), (), (), tep, f"{ten}: {n}; còn lại để phân tích: {cuoi}"[:170]))
    return ra


# ── So một cụm với kho bản ghi ───────────────────────────────────────────────────────────────────────────────────────
#: các kiểu quy đổi được nhận; cả cụm phải cùng một kiểu: số G6 ghi · phần trăm của tỷ lệ · phần trăm thay đổi của tỷ
#: số («giảm 25%» từ RR 0,75). Số tính theo cách khác thì phải tính trong G6 rồi mới viết vào bài.
_QUY_DOI = {"tho": lambda v: v,
            "phan_tram": lambda v: v * 100 if abs(v) <= 1 else None,
            "doi_pt": lambda v: (v - 1) * 100 if 0 < v <= 10 else None}


def _bang(kieu: str, v: float, x: float, le: int) -> bool:
    """Số `v` của kết quả, quy đổi theo `kieu`, làm tròn tới `le` chữ số lẻ thì ra `x`."""
    y = _QUY_DOI[kieu](v)
    return y is not None and abs(y - x) <= 0.5 * 10 ** -le + 1e-6


class KhoSo:
    """Chỉ mục các bản ghi theo (kiểu quy đổi, số chữ số lẻ), để so hàng trăm cụm trong vài giây."""

    def __init__(self, bg: Sequence[BanGhi]):
        self.bg = list(bg)
        self._cm: Dict[Tuple[str, int], Dict[int, Set[int]]] = {}
        self._nguyen: Dict[int, Set[int]] = {}
        self._nhom: Dict[Tuple[str, str], List[int]] = {}
        for i, b in enumerate(self.bg):
            for v in b.dem:
                self._nguyen.setdefault(v, set()).add(i)
            if b.nhom:
                self._nhom.setdefault((b.tep, b.nhom), []).append(i)
        self.moi_p = sorted({x for b in self.bg for x in b.p})

    def _chi_muc(self, kieu: str, le: int) -> Dict[int, Set[int]]:
        if (kieu, le) not in self._cm:
            cm: Dict[int, Set[int]] = {}
            f, he = _QUY_DOI[kieu], 10 ** le
            for i, b in enumerate(self.bg):
                for v in b.so:
                    x = f(v)
                    if x is None:
                        continue
                    for k in {math.floor(x * he + 0.5 + 1e-6), math.ceil(x * he - 0.5 - 1e-6)}:
                        cm.setdefault(k, set()).add(i)
            self._cm[(kieu, le)] = cm
        return self._cm[(kieu, le)]

    def chua(self, kieu: str, dau: int, so: Sequence[Tuple[float, int]]) -> Set[int]:
        """Các bản ghi chứa MỌI số của `so` (đã nhân dấu), theo một kiểu quy đổi."""
        ra: Optional[Set[int]] = None
        for x, le in so:
            t = self._chi_muc(kieu, le).get(int(round(dau * x * 10 ** le)), set())
            ra = set(t) if ra is None else ra & t
            if not ra:
                return set()
        # mỗi số in ra ứng với một số KHÁC nhau của bản ghi: «0,989 (0,999–0,999)», «0,05 (0,0095–0,0505)» thì không
        return {i for i in ra or () if len(so) < 2 or any(len(set(c)) == len(so) for c in itertools.product(
            *([j for j, v in enumerate(self.bg[i].so) if _bang(kieu, v, dau * x, le)][:len(so)] for x, le in so)))}

    def _dung_khoang(self, i: int, kieu: str, dau: Tuple[int, int], so: Sequence[Tuple[float, int]]) -> bool:
        """Hai số cuối có phải hai cận của CÙNG một khoảng trong bản ghi `i` không, và số đầu có phải ước lượng không:
        một ngoặc nhọn thường giữ cả khoảng tin cậy, khoảng dự báo lẫn thống kê Q. Bản ghi không khai khoảng nào, hoặc
        cả hai cận đều nằm ngoài các khoảng đã khai, thì máy không biết cặp nào đi với nhau nên cho qua."""
        b, (c, d) = self.bg[i], [(dau[1] * x, le) for x, le in so[-2:]]
        if not b.khoang:
            return True
        if len(so) > 2 and not any(_bang(kieu, v, dau[0] * so[0][0], so[0][1]) for v in b.uoc):
            return False
        return any((_bang(kieu, x, *c) and _bang(kieu, y, *d)) or (_bang(kieu, x, *d) and _bang(kieu, y, *c))
                   for x, y in b.khoang) or not any(_bang(kieu, v, *z) for k in b.khoang for v in k for z in (c, d))

    def tim(self, so: Sequence[Tuple[float, int]], giam: bool = False, co_khoang: bool = False) -> Set[int]:
        """Các bản ghi chứa mọi số theo CÙNG một kiểu quy đổi. Câu nói «giảm», «thấp hơn» thì được bỏ dấu trừ, ở cả cụm
        («giảm 5,2 (3,3–7,1)») hoặc chỉ ở ước lượng («giảm 5,2 (−7,1 đến −3,3)»). `co_khoang`: hai số cuối là hai
        cận."""
        ra: Set[int] = set()
        for kieu in _QUY_DOI:
            ung = [((1, 1), self.chua(kieu, 1, so))]
            if giam:
                ung.append(((-1, -1), self.chua(kieu, -1, so)))
                ung += [((-1, 1), self.chua(kieu, -1, so[:1]) & self.chua(kieu, 1, so[1:]))] if len(so) > 2 else []
            for dau, t in ung:
                ra |= {i for i in t if self._dung_khoang(i, kieu, dau, so)} if co_khoang else t
        return ra

    def dung_p(self, bg: Optional[Iterable[int]], dau: str, chu: str) -> bool:
        """p in ra có đúng với p của một trong các bản ghi `bg` không. Không bản ghi nào mang p (hoặc `bg` là None) thì
        hỏi p ấy có ở bất kỳ kết quả nào."""
        x, le = _f(chu), len(re.split(r"[.,]", chu)[1])
        nguon = [v for i in bg or () for v in self.bg[i].p] or self.moi_p
        if dau in "<≤":
            return any(v <= x + 1e-12 for v in nguon)
        if dau in ">≥":
            return any(v >= x - 1e-12 for v in nguon)
        return any(abs(v - x) <= 0.5 * 10 ** -le + 1e-9 for v in nguon)

    def co_so_dem(self, n: int) -> bool:
        return n in self._nguyen

    def co_dem(self, n: int, mau: Optional[int], pt: float, le: int) -> bool:
        """«n/N (x%)» hoặc «n (x%)» có trong một bản ghi, và phần trăm đúng với n và N ấy."""
        sai = 0.5 * 10 ** -le + 1e-6
        co_n = self._nguyen.get(n, set())
        if n == 0 and pt > sai:
            return False
        if mau is None:
            return any(self._co_pt(i, n, pt, sai) for i in co_n)
        co_mau = self._nguyen.get(mau, set())
        if not mau or n > mau or pt > 100:
            return False
        if abs(100 * n / mau - pt) > sai and n and pt <= sai:
            return False
        if abs(100 * n / mau - pt) > sai:
            # nguy cơ tích luỹ Kaplan–Meier, tỷ lệ có trọng số: không bằng n/N, nhưng phải là tỷ lệ G6 ghi cho CÙNG nhóm
            return any(abs(v - pt) <= sai or (0 < v < 1 and abs(100 * v - pt) <= sai) for i in co_n & co_mau
                       for j in {i, *self._nhom.get((self.bg[i].tep, self.bg[i].nhom), ())}
                       for v in self.bg[j].pt if v not in (n, mau))
        # số cộng trừ được (`suy`): mẫu số là số lớn nhất, «26/600» không đúng dù 26 và 600 cùng cộng thành 626
        cung = [b for b in map(self.bg.__getitem__, (co_n | self._nguyen.get(mau - n, set())) & co_mau)
                if not b.suy or mau == max(b.dem)]
        if any(n != mau or b.dem.count(n) > 1 or 0 in b.dem for b in cung):
            return True
        tep = {self.bg[i].tep for i in co_mau}
        return any(self.bg[i].tep in tep and self._co_pt(i, n, pt, sai) for i in co_n)

    def _co_pt(self, i: int, n: int, pt: float, sai: float) -> bool:
        """Bản ghi `i` có phần trăm `pt` (hoặc tỷ lệ tương ứng), hoặc có mẫu số cho đúng phần trăm ấy. Mẫu số phải lớn
        hơn n: 1 nam và 5 nữ thì «5 (20,0%)» là sai, dù 1/5 = 20%."""
        b = self.bg[i]
        # `pt` của ngoặc nhọn gồm cả chính n; «27 (27,0%)» thì phần trăm bằng n thật
        khac = [v for v in b.pt if v != n or len(b.pt) == 1 or b.pt.count(v) > 1]
        return any(abs(v - pt) <= sai or (0 < v <= 1 and abs(100 * v - pt) <= sai) for v in khac) or \
            any(abs(100 * n / v - pt) <= sai for v in ((max(b.dem),) if b.suy else b.dem) if v > n)

    def gan_nhat(self, cum: Cum) -> str:
        """Bản ghi giống cụm nhất, để người viết thấy số đúng; "" khi không có bản ghi nào gần."""
        for nn in _hai_cach_doc(cum.nn):
            so = [doc_so(x, nn) for x in cum.chu]
            ung: Set[int] = set()
            if cum.loai in DEM:  # cùng mẫu số (hoặc cùng phần trăm), số ca viết gần giống nhất
                ung = self._nguyen.get(int(so[1][0]), set()) if len(so) == 3 else self.tim(so[1:])
            else:
                for bo in range(len(so)):  # bỏ lần lượt từng số, xem các số còn lại có ở cùng một bản ghi không
                    ung = ung or self.tim(so[:bo] + so[bo + 1:], giam=True)
                if not ung and cum.p and cum.dau_p == "=":  # sai cả ba số: tìm theo p
                    ung = {i for i in range(len(self.bg)) if self.bg[i].p and self.dung_p([i], "=", cum.p)}
            diem = [(max((SequenceMatcher(None, str(int(so[0][0])), str(v)).ratio() for v in self.bg[i].dem
                          if v not in {int(x) for x, _le in so[1:]}), default=0.0) if cum.loai in DEM
                     else float(len(self.bg[i].so) >= len(so)), not self.bg[i].suy, -len(self.bg[i].so), -i)
                    for i in ung]
            if diem and max(diem)[0] >= 0.5:
                b = self.bg[-max(diem)[3]]
                return f"kết quả G6 gần nhất: {b.chu} ({b.tep})"
        return ""


def _hai_cach_doc(nn: str) -> Tuple[str, str]:
    """Đọc số theo ngôn ngữ của bài trước, rồi theo cách viết kia («1.33» trong bài tiếng Việt)."""
    return (nn, "en" if nn == "vi" else "vi")


# ── Cụm số của bản thảo ──────────────────────────────────────────────────────────────────────────────────────────────
_TRUNG_VI = re.compile(r"trung\s+vị|\bmedian", re.I)
_THANG_NAM = re.compile(r"(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}(?!\d)")
#: «huyết áp ≥ 140/90», «BP of 120/80»: dấu gạch chéo không phải số ca trên mẫu số
_LA_PHAN_SO = re.compile(r"[<>≤≥]\s*$|(?:huyết\s+áp|\bHA|blood\s+pressure|\bBP|thị\s+lực|visual\s+acuity)"
                         r"(?:\s+[^\W\d_]+){0,3}\s*$", re.I)
#: số ca và phần trăm ở hai cột liền nhau: «Nhóm bệnh, n | Tỷ lệ (%)», lối trình bày hay gặp ở tạp chí trong nước
_COT_SO_CA = re.compile(r"(?:.*[\s,;:(/–-])?(?:n|SL|số\s+lượng|tần\s+số|số\s+(?:ca|người|bệnh\s+nhân|trường\s+hợp)|"
                        r"no\.?|number|count|frequency)\W*", re.I)
_COT_PHAN_TRAM = re.compile(r"(?!.*(?:KTC|\bCI\b|khoảng|thiếu|missing|thay\s+đổi|change))"
                            r"(?:.*%|.*phần\s+trăm|.*percent)", re.I)
_LA_NGUOI = re.compile(_SAU_MAU, re.I)
#: đứng ngay trước một số thì số ấy là độ lệch chuẩn hay sai số chuẩn, không phải ước lượng của khoảng đứng sau
_NHAN_PHU = re.compile(rf"(?:±|\+/-|{_NHAN_SD}|\bSEM?|sai\s+số\s+chuẩn|standard\s+errors?)\s*[:=]?\s*$", re.I)
#: «Mean (SD) systolic blood pressure was 150.6 (21.5)», «trung bình (ĐLC)», cột «Trung bình ± SD»
_TB_SD = re.compile(rf"(?:trung\s+bình|\bmeans?|\bTB)\s*(?:[\[(]\s*(?:±\s*)?{_NHAN_SD}\s*[\])]|"
                    rf"(?:±|\+/-|,|and|và)\s*{_NHAN_SD})", re.I)
_O_CHO = re.compile(r"\[CẦN[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]|`[^`\n]*`")
_PHANG = str.maketrans({"*": " ", "_": " ", "\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2010": "-",
                        "\u2011": "-"})
_HET_CAU = re.compile(r"[.;!?](?:\s*(?:\[[\d\s,;–-]+\]|<sup>[^<\n]*</sup>|[⁰¹²³⁴-⁹⁻˒]+))*[)”\"»]?\s+[(“\"«]?"
                      r"(?=[^\W\d])")
#: phần được đứng sau tên mục: «KẾT QUẢ NGHIÊN CỨU», «BÀN LUẬN VÀ KẾT LUẬN», «TÓM TẮT (ABSTRACT)»
_DUOI_MUC = (r"(?=\s*(?:$|[(\[:—–/&-]|(?:nghiên\s+cứu|có\s+cấu\s+trúc|bổ\s+sung|chính)\s*(?:$|[(\[:—–-])|"
             r"(?:và|and|,)\s))")
_DAU_MUC = re.compile(r"^(#{1,6})[ \t]+(?:(?:[IVXLC]+|\d+(?:\.\d+)*)[.)][ \t]+)?(.+?)[ \t]*$", re.M)
_HANG_GACH = re.compile(r"^\s*\|?\s*:?-{2,}")
#: cột đứng giữa ước lượng và khoảng tin cậy của nó: «Trung bình | SD | 95% CI», «Ước lượng | Sai số chuẩn | 95% CI»
_COT_PHU = re.compile(rf"\W*(?:{_NHAN_SD}|SEM?|sai\s+số\s+chuẩn|standard\s+errors?|std\.?\s*(?:err\w*|dev\w*)|"
                      r"df|bậc\s+tự\s+do|degrees?\s+of\s+freedom|[nptzFQ]|χ2|χ²|(?:số|no\.|number\s+of)\s*(?:người|"
                      r"ca|biến\s+cố|quan\s+sát|events?|participants?|patients?)|events?)\W*(?:\([^)]*\)\s*)?", re.I)


def _mau(nn: str) -> Dict[str, "re.Pattern[str]"]:
    s, d = _SO[nn], _SO_DEM
    mau = {
        "nhan": rf"(?P<nhan>{_NHAN_KTC}|{_NHAN_TPV})\s*(?:của\s+\S+\s+)?[:=,;]?\s*(?:(?:trải\s+|nằm\s+)?từ\s+|"
                rf"(?:ranging\s+)?from\s+|là\s+|of\s+)?[\[(]?\s*(?P<a>{s})\s*%?{_NOI}(?P<b>{s})(?!\d)\s*%?"
                + _P_KEM.format(""),
        "tron": rf"{_TRUOC}(?P<e>{s})(?P<pt>\s*%)?(?:{_TU}){{0,5}}?\s*[\[(]\s*(?P<a>{s})\s*%?{_NOI}(?P<b>{s})\s*%?"
                + _P_KEM.format("") + r"\s*[\])]" + _P_KEM.format("2"),
        "n_N": rf"{_TRUOC}(?P<n>{d}){_TOI_MAU}(?P<N>{d})(?!{_DON_VI}){_SAU_MAU}?"
               rf"(?:\s*[(,;:]\s*{_DAN_PT}|\s+chiếm\s+(?:t[ỷỉ]\s+lệ\s+)?)(?P<x>{s})\s*%",
        "n_pt_N": rf"{_TRUOC}(?P<n>{d})(?:{_TU}){{0,7}}?\s*[(\[]\s*(?P<x>{s})\s*%\s*[)\]]\s+{_TREN}\s+(?P<N>{d})"
                  rf"(?!{_DON_VI})(?={_SAU_MAU}|\s*[.,;)\]]|\s*$)",
        # không kèm phần trăm: «169/3066», «122 of 1,657 users»; viết bằng chữ thì sau mẫu số phải là người
        "n_N_tran": rf"{_TRUOC}(?P<n>{d})(?:\s*/\s*(?P<N>{d})(?!\s*/)(?!{_DON_VI})"
                    rf"(?={_SAU_MAU}|\s*[(\[,;.:)\]|]|\s*$)|(?!{_DON_VI})(?:{_TU}){{0,7}}?\s+{_TREN}\s+(?P<N2>{d})"
                    rf"(?!{_DON_VI}){_SAU_MAU})",
        "pt_n_N": rf"{_TRUOC}(?P<x>{s})\s*%(?!\s*-?\s*(?:KTC|CI|CrI)\b)(?:(?:{_TU}){{0,7}}?\s*[(\[]|\s*[;,])\s*"
                  rf"(?:n\s*=\s*)?(?P<n>{d}){_TOI_MAU}(?P<N>{d})(?!{_DON_VI})",
        "n": rf"{_TRUOC}(?P<n>{d})(?P<ng>{_SAU_MAU}(?:\s+{_TREN}\s+\d+\s+{_THOI_GIAN})?)?\s*[(\[]\s*{_DAN_PT}"
             rf"(?P<x>{s})\s*(?P<pt>%)?\s*[)\]]",
        "pt_n": rf"{_TRUOC}(?P<x>{s})\s*%(?!\s*-?\s*(?:KTC|CI|CrI)\b)(?:{_TU}){{0,7}}?\s*[(\[]\s*"
                rf"(?:n\s*=\s*(?P<n>{d})|(?P<n2>{d})\s+{_NGUOI})",
        "sd": rf"{_TRUOC}(?P<e>{s})(?:\s*%|(?:{_TU}){{0,3}}?)\s*(?:(?:±|\+/-)\s*|[(;,]\s*{_NHAN_SD}\s*[:=]?\s*)"
              rf"(?P<a>{s})",
        "cap": rf"{_TRUOC}(?P<e>{s})(?:{_TU}){{0,2}}?\s*[\[(]\s*(?P<a>{s})\s*[\])]",
        "p": r"(?<![\w.])p(?:\s*[-–]?\s*values?)?(?:\s+(?:for\s+)?(?:tương\s+tác|xu\s+hướng|hiệu\s+chỉnh|interaction|"
             r"trend))?\s*(?:=|là|bằng|is|was|of)\s*(?P<p>\d*[.,]\d+)",
        "o_so": rf"^\s*(?P<e>{s})\s*%?\s*$",
        "o_khoang": rf"^\s*(?:{_NHAN_KTC}\s*:?\s*)?[\[(]?\s*(?P<a>{s})\s*%?{_NOI}(?P<b>{s})\s*%?\s*[\])]?\s*$",
        "o_p": r"^\s*(?:p\s*)?(?P<dau>[=<>≤≥])?\s*(?P<p>0?[.,]\d+|1[.,]0+)\s*$",
        "so": rf"{_TRUOC}{s}",
    }
    return {k: re.compile(v, re.I) for k, v in mau.items()}


_MAU = {nn: _mau(nn) for nn in _SO}


def phang(text: str) -> str:
    """Chữ để dò số, giữ nguyên vị trí từng ký tự và số dòng: bỏ dấu in đậm, ô chờ, đoạn mã; «1·33» thành «1.33»."""
    t = unicodedata.normalize("NFC", text or "")
    t = _O_CHO.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), t)
    return re.sub(r"(?<=\d)·(?=\d)", ".", t).translate(_PHANG)


def cac_muc(t: str, nn: str) -> List[Tuple[str, str, int, int]]:
    """[(mã mục, ngôn ngữ, đầu, cuối)] của Tóm tắt, Kết quả, Bàn luận, Kết luận. Mục con «Kết quả chính» trong Bàn luận
    vẫn thuộc Bàn luận; mục con «Kết luận» trong Bàn luận hay Tóm tắt thì tách riêng. Tên bài «Kết quả điều trị viêm
    phổi…» không phải mục Kết quả."""
    ra: List[Tuple[str, str, int, int]] = []
    dang: Optional[Tuple[str, str, int, int]] = None  # (mã, ngôn ngữ, đầu, cấp) của mục đang mở
    chinh = 0  # cấp của mục chính đang mở
    for m in _DAU_MUC.finditer(t):
        cap, ten = len(m[1]), m[2]
        co = [(ma, x) for ma, (_n, mau) in _MUC.items() if (x := re.match(rf"(?:{mau}){_DUOI_MUC}", ten, re.I))]
        ma = "ban_luan" if co and re.search(_MUC["ban_luan"][1], ten, re.I) else co[0][0] if co else ""
        if dang and cap > chinh and ma != "ket_luan":
            continue  # mục con: vẫn thuộc mục đang mở
        if dang:
            ra.append((*dang[:3], m.start()))
        chinh = cap if not (dang and cap > chinh) else chinh
        dang = (ma, "en" if re.match(r"[A-Za-z\s]+$", co[0][1][0]) else nn, m.end(), cap) if co else None
    if dang:
        ra.append((*dang[:3], len(t)))
    return ra


def _cat_cau(t: str, a: int, b: int) -> List[Tuple[int, int]]:
    """Vị trí từng câu trong t[a:b]. Dấu chấm phẩy trước nhãn khoảng tin cậy hoặc p không kết thúc câu."""
    ra, dau = [], a
    for m in _HET_CAU.finditer(t, a, b):
        sau = t[m.end():m.end() + 40]
        if not sau[:1].isupper() or (m[0][0] == ";" and re.match(rf"{_NHAN_KTC}|{_NHAN_TPV}|[A-Zp]{{1,5}}\b", sau)):
            continue
        ra.append((dau, m.end()))
        dau = m.end()
    ra.append((dau, b))
    return ra


class _Nhat:
    """Nhặt cụm số trong một câu hoặc một ô bảng; chỗ nào đã thuộc một cụm thì không nhặt lại."""

    def __init__(self, t: str, muc: str, nn: str):
        self.t, self.muc, self.nn, self.m = t, muc, nn, _MAU[nn]
        self.ra: List[Cum] = []
        self.dung: List[Tuple[int, int]] = []
        self.tb_sd = False  # câu trước trong cùng đoạn đã báo «mean (SD)»

    def _ban(self, a: int, b: int) -> bool:
        return any(a < y and x < b for x, y in self.dung)

    def them(self, loai: str, chu: Sequence[str], a: int, b: int, cau: Tuple[int, int], dau: str = "", p: str = "",
             thay: Sequence[str] = ()) -> None:
        self.dung.append((a, b))
        self.ra.append(Cum(loai, tuple(chu), dau or "=", p or "", self.muc, self.t.count("\n", 0, a) + 1,
                           " ".join(self.t[cau[0]:cau[1]].split())[:400], " ".join(self.t[a:b].split())[:110], self.nn,
                           tuple(thay)))

    def _trung_binh(self, a: int, b: int, nhan: Optional[str]) -> None:
        """Trung bình đi với độ lệch chuẩn của nó: «23,4 ± 3,1», «137,2 (SD 20,3)», «mean (SD) … 150.6 (21.5)». `nhan`:
        tên hàng và tên cột của ô bảng."""
        t, m = self.t, self.m
        for x in m["sd"].finditer(t, a, b):
            self.them("trung bình và độ lệch chuẩn", (x["e"], x["a"]), x.start(), x.end(), (a, b))
        co = bool(_TB_SD.search(t, a, b) if nhan is None else _TB_SD.search(nhan))
        for x in m["cap"].finditer(t, a, b) if co or (self.tb_sd and nhan is None) else ():
            # câu sau câu «mean (SD)» thì chỉ nhận cặp số lẻ: «in 5 (12)» có thể là số trích dẫn
            if not self._ban(x.start(), x.end()) and (co or all(re.search(r"[.,]\d+$", x[g]) for g in "ea")):
                self.them("trung bình và độ lệch chuẩn", (x["e"], x["a"]), x.start(), x.end(), (a, b))
        self.tb_sd = self.tb_sd or (co and nhan is None)

    def cau(self, a: int, b: int, bang: bool = False, nhan: Optional[str] = None) -> None:
        t, m = self.t, self.m
        self._trung_binh(a, b, nhan)
        phu = [y for x, y in self.dung if a <= x < b]  # độ lệch chuẩn đứng cuối cặp của nó
        truoc = a
        for x in m["nhan"].finditer(t, a, b):
            uv = [y for y in m["so"].finditer(t, truoc, x.start()) if not self._la_nhan(y.start(), a)
                  and not _NHAN_PHU.search(t[max(a, y.start() - 30):y.start()])
                  and not any(y.end() <= z <= y.end() + 2 for z in phu)]
            gan = uv[-1] if uv and x.start() - uv[-1].end() <= 60 else None
            ktc = re.fullmatch(_NHAN_KTC, x["nhan"], re.I)
            loai = "ước lượng và khoảng tin cậy" if ktc else "trung vị và tứ phân vị"
            # số nguyên không đứng sát nhãn («RR 1,33 ở nhóm 2 của nam (KTC 95% …)») có thể là nhãn: thử số lẻ ở trước
            thay = [y[0] for y in reversed(uv[:-1]) if re.search(r"[.,]\d+$", y[0])][:6] \
                if gan and gan[0].isdigit() and re.search(r"\w", t[gan.end():x.start()]) else ()
            self.them(loai, ([gan[0]] if gan else []) + [x["a"], x["b"]], gan.start() if gan else x.start(), x.end(),
                      (a, b), x["dau"], x["p"], thay)
            truoc = x.end()
        for x in (y for k in ("n_N", "n_pt_N", "pt_n_N") for y in m[k].finditer(t, a, b)):
            if not self._ban(x.start(), x.end()) and not _LA_PHAN_SO.search(t[max(a, x.start("n") - 30):x.start("n")]) \
                    and not _THANG_NAM.match(t, x.start("n")):
                self.them(DEM[0], (x["n"], x["N"], x["x"]), x.start(), x.end(), (a, b))
        for x in m["n_N_tran"].finditer(t, a, b):
            mau, nguoi = x["N"] or x["N2"], bool(x["N2"] or _LA_NGUOI.match(t, x.end()))
            n, N = (int(doc_so(y, self.nn)[0]) for y in (x["n"], mau))
            if self._ban(x.start(), x.end()) or self._la_nhan(x.start(), a) or _THANG_NAM.match(t, x.start("n")) \
                    or _LA_PHAN_SO.search(t[max(a, x.start("n") - 30):x.start("n")]) \
                    or (n > N and not nguoi) or N <= 10 or (n == 1 and x["N2"]) or 1900 <= n <= N <= 2100:
                continue  # «140/90», «2/3 số người», «cứ 1 trong 30 người», «2025/2026»: không phải số ca trên mẫu số
            self.them(DEM[2], (x["n"], mau, f"{100 * n / N:.1f}"), x.start(), x.end(), (a, b))
        for x in m["tron"].finditer(t, a, b):
            if self._ban(x.start(), x.end()) or self._la_nhan(x.start(), a):
                continue
            le = [re.search(r"[.,]\d+$", x[g]) for g in "eab"]
            vuong = bang and t[x.end("e"):x.start("a")].strip() == "["  # ô bảng «72 [66–76]»
            if not (all(le) or x["pt"] or vuong or _TRUNG_VI.search(t[a:x.start()])):
                continue
            self.them("ước lượng kèm khoảng", (x["e"], x["a"], x["b"]), x.start(), x.end(), (a, b),
                      x["dau"] or x["dau2"] or "", x["p"] or x["p2"] or "")
        for x in m["n"].finditer(t, a, b):
            if self._ban(x.start(), x.end()) or (not x["ng"] and self._la_nhan(x.start(), a)):
                continue
            if not x["pt"] and not (bang and re.search(r"[.,]\d{1,2}$", x["x"]) and doc_so(x["x"], self.nn)[0] <= 100):
                continue  # «15 (79.845)» là số nghiên cứu và số người, không phải số ca và phần trăm
            self.them(DEM[1], (x["n"], x["x"]), x.start(), x.end(), (a, b))
        for x in m["pt_n"].finditer(t, a, b):
            if not self._ban(x.start(), x.end()):
                self.them(DEM[1], (x["n"] or x["n2"], x["x"]), x.start(), x.end(), (a, b))
        for x in m["p"].finditer(t, a, b):
            if not self._ban(x.start(), x.end()):
                self.them("p", (), x.start(), x.end(), (a, b), "=", x["p"])

    def _la_nhan(self, i: int, a: int) -> bool:
        """Số ở vị trí `i` là nhãn («tháng 6», «≥ 12», «60–69»), không phải số người hay ước lượng."""
        truoc = self.t[max(a, i - 24):i]
        return bool(_NHAN_SO.search(truoc) or re.search(r"[<>≤≥]\s*$|\d\s*[–—-]\s*$", truoc))

    def hang(self, a: int, b: int, tieu_de: Sequence[str]) -> None:
        """Một hàng bảng: từng ô như một câu, rồi các ô liền nhau «ước lượng | khoảng | p»."""
        o: List[Tuple[int, int]] = []
        dau = a
        for i in range(a, b + 1):
            if i == b or self.t[i] == "|":
                o.append((dau, i))
                dau = i + 1
        t, m = self.t, self.m
        for k in range(1, len(o)):
            kh, i = m["o_khoang"].match(t[o[k][0]:o[k][1]]), k - 1
            while kh and 0 < i < len(tieu_de) and _COT_PHU.fullmatch(tieu_de[i]) \
                    and m["o_so"].match(t[o[i][0]:o[i][1]]):
                i -= 1  # qua các cột phụ để tới cột ước lượng
            e = m["o_so"].match(t[o[i][0]:o[i][1]]) if kh else None
            if not (e and kh) or (e["e"].isdigit() and not t[a:o[i][0]].strip(" |")):
                continue  # số nguyên ở ô đầu hàng là nhãn: «2 | 15,2–26,6» là tam phân vị thứ 2 và khoảng của nó
            q = m["o_p"].match(t[o[k + 1][0]:o[k + 1][1]]) if k + 1 < len(o) else None
            if q and k + 1 < len(tieu_de) and not re.match(r"\W*p(?:\W|$)", tieu_de[k + 1], re.I):
                q = None
            self.them("ước lượng và khoảng tin cậy", (e["e"], kh["a"], kh["b"]), o[i][0], o[k + 1][1] if q else o[k][1],
                      (a, b), (q["dau"] or "=") if q else "", q["p"] if q else "")
            for z in range(i + 1, k):  # «Trung bình | SD | 95% CI»: độ lệch chuẩn cũng phải đúng dòng
                if re.match(rf"\W*{_NHAN_SD}", tieu_de[z], re.I) and (d := m["o_so"].match(t[o[z][0]:o[z][1]])):
                    self.them("trung bình và độ lệch chuẩn", (e["e"], d["e"]), o[i][0], o[z][1], (a, b))
        for k in range(1, min(len(o), len(tieu_de)) - 1):
            n, x = (m["o_so"].match(t[o[z][0]:o[z][1]]) for z in (k, k + 1))
            if n and x and _COT_SO_CA.fullmatch(tieu_de[k]) and _COT_PHAN_TRAM.match(tieu_de[k + 1]) \
                    and not doc_so(n["e"], self.nn)[1] and 0 <= doc_so(x["e"], self.nn)[0] <= 100:
                self.them(DEM[1], (n["e"], x["e"]), o[k][0], o[k + 1][1], (a, b))
        ten = next((t[x:y] for x, y in o if t[x:y].strip()), "")
        for k, (x, y) in enumerate(o):
            if not self._ban(x, y):
                self.cau(x, y, bang=True, nhan=f"{ten} | {tieu_de[k] if k < len(tieu_de) else ''}")


def _cac_khoi(t: str, ma: str, a: int, b: int) -> Iterable[Tuple[str, int, int, List[str]]]:
    """Chia một mục thành khối: ("bảng", đầu, cuối, tiêu đề cột) cho từng hàng bảng, ("chữ", đầu, cuối, []) cho từng
    đoạn. Ở Tóm tắt, đoạn Đặt vấn đề, Mục tiêu, Đăng ký, Từ khoá không phải kết quả nên bỏ."""
    khoi: Optional[int] = None
    bo_qua = False
    tieu_de: List[str] = []
    dong = [(a + m.start(), a + m.end()) for m in re.finditer(r"[^\n]*", t[a:b])]
    dong = [(x, y) for k, (x, y) in enumerate(dong) if y > x or k == 0 or dong[k - 1][1] != x]
    for k, (x, y) in enumerate(dong):
        d = t[x:y]
        bang, trang = d.lstrip().startswith("|"), not d.strip()
        nhan = (_NHAN_DOAN.match(d) or _NHAN_DAM.match(d)) if ma == "tom_tat" else None
        if khoi is not None and (bang or trang or nhan or re.match(r"\s*(?:[-+•]|\d+[.)]|#{1,6}|>)\s", d)):
            yield "chữ", khoi, x, []
            khoi = None
        if nhan:
            bo_qua = bool(_DOAN_KHONG_XET.match(nhan[1]))
        if trang or bo_qua:
            continue
        if not bang:
            khoi = x if khoi is None else khoi
        elif _HANG_GACH.match(d):
            continue
        elif k + 1 < len(dong) and _HANG_GACH.match(t[dong[k + 1][0]:dong[k + 1][1]]):
            tieu_de = [z.strip() for z in d.split("|")]
        else:
            yield "bảng", x, y, tieu_de
    if khoi is not None:
        yield "chữ", khoi, b, []


def cac_cum(text: str, nn: str = "vi") -> Tuple[List[Cum], List[Cum], Set[str]]:
    """(cụm phải khớp, cụm trong câu có trích dẫn mà nói về kết quả của chính nghiên cứu, mã các mục nhận ra được)."""
    t = phang(text)
    phai: List[Cum] = []
    dan: List[Cum] = []
    muc = cac_muc(t, nn)
    for ma, ngu, a, b in muc:
        nhat, trich = _Nhat(t, _MUC[ma][0], ngu), _Nhat(t, _MUC[ma][0], ngu)
        for loai, x, y, tieu_de in _cac_khoi(t, ma, a, b):
            if loai == "bảng":
                if not (ma == "ban_luan" and _TRICH.search(t, x, y)):
                    nhat.hang(x, y, tieu_de)
                continue
            nhat.tb_sd = trich.tb_sd = False
            for c, d in _cat_cau(t, x, y):
                if ma != "ban_luan" or not _TRICH.search(t, c, d):
                    nhat.cau(c, d)
                elif _CUA_MINH.search(t, c, d):
                    trich.cau(c, d)
        phai += nhat.ra
        dan += trich.ra
    return phai, dan, {x[0] for x in muc}


# ── Câu chữ: chọn kết quả theo p, câu nhân quả ───────────────────────────────────────────────────────────────────────
_P_NHO = r"(?:giá\s+trị\s+)?p\s*(?:[-–]?\s*value\s*)?(?:nhỏ|thấp|bé)\s+nhất"
_P_NHO_ANH = r"(?:smallest|lowest)\s+p(?:\s*[-–]?\s*values?)?\b"
_CHON = r"(?:chọn|lấy|ưu\s+tiên|giữ\s+lại|báo\s+cáo)"
_CHON_ANH = r"(?:select|chos|choos|pick|retain|report|prefer)\w*"
_CHON_THEO_P = re.compile(
    rf"{_CHON}[^.\n;]{{0,80}}?(?:{_P_NHO}|(?:nhỏ|thấp|bé)\s+nhất\s+(?:về|của|theo)\s+(?:giá\s+trị\s+)?p\b|"
    rf"có\s+ý\s+nghĩa(?:\s+thống\s+kê)?\s+nhất|kết\s+quả\s+đẹp\s+nhất)|{_P_NHO}[^.\n;]{{0,60}}?{_CHON}|"
    rf"{_CHON_ANH}[^.\n;]{{0,80}}?(?:{_P_NHO_ANH}|most\s+(?:statistically\s+)?significant)|"
    rf"(?:{_P_NHO_ANH}|most\s+(?:statistically\s+)?significant)[^.\n;]{{0,60}}?{_CHON_ANH}", re.I)
_KHONG_CHON = re.compile(r"\b(?:không|chưa|tránh|cấm|thay\s+vì|not|never|without|rather\s+than|avoid\w*)\b", re.I)
#: «làm tăng nguy cơ» là câu nhân quả; «nguy cơ tăng», «liên quan với nguy cơ cao hơn», «an increased risk» thì không
_NGUY_CO_ANH = (r"(?:[\w'’-]+\s+){0,3}?(?:risks?|odds|hazards?|rates?|incidence|mortality)\b"
                r"(?!\s+(?:ratios?|differences?|scores?|estimates?)\b)")
_LAM_TANG = re.compile(
    r"\blàm\s+(?:tăng|giảm)\s+(?!(?:t[ỷỉ]|hiệu)\s+số\b)(?:[^\s.;,]+\s+){0,2}(?:nguy\s+cơ|t[ỷỉ]\s+lệ|tử\s+vong)|"
    rf"\b(?:increases|reduces|decreases|raises|lowers)\s+{_NGUY_CO_ANH}|"
    rf"\b(?:increased|reduced|decreased|raised|lowered)\s+(?:the|their)\s+{_NGUY_CO_ANH}|"
    r"\bcaus(?:es|ed)\s+(?!of\b|by\b)|\b(?:is|was|are|were)\s+(?:a|the)\s+cause\s+of\b", re.I)
#: câu nói rõ là chưa kết luận được, câu hỏi, giả thuyết: không phải lời khẳng định
_CHUA_KHANG_DINH = re.compile(
    r"(?:không|chưa)\s+(?:[^\s.;,]+\s+){0,3}?(?:kết\s+luận|chứng\s+minh|khẳng\s+định|suy\s+ra|xác\s+định|"
    r"bằng\s+chứng|có\s+nghĩa|rõ|biết)|giả\s+thuyết|hay\s+không|\bliệu\b|\?|\b(?:cannot|can\s+not|does\s+not|do\s+not|"
    r"did\s+not|no\s+evidence|not\s+(?:possible|known|clear)|whether|hypothes\w+)\b", re.I)


_HET_THAN_BAI = re.compile(r"^#+\s+(?:TÀI LIỆU THAM KHẢO|REFERENCES|PHỤ LỤC|APPENDI)", re.M | re.I)


def cau_chon_theo_p(text: str) -> List[str]:
    """Câu của thân bài nói chọn mô hình, biến hay kết quả vì p nhỏ nhất. Câu «không chọn theo p» thì không tính."""
    t = _HET_THAN_BAI.split(phang(text), maxsplit=1)[0]
    ra = []
    for m in _CHON_THEO_P.finditer(t):
        dau = max(t.rfind(".", 0, m.start()), t.rfind("\n", 0, m.start())) + 1
        if not _KHONG_CHON.search(t, dau, m.end()):
            ra.append(f"«{' '.join(m[0].split())[:140]}» (dòng {t.count(chr(10), 0, m.start()) + 1})")
    return ra


def cau_nhan_qua(text: str, nn: str = "vi") -> List[str]:
    """Câu khẳng định «làm tăng», «làm giảm» nguy cơ ở Tóm tắt (trừ đoạn Đặt vấn đề, Mục tiêu) và Kết luận."""
    t = phang(text)
    ra = []
    for ma, _ngu, a, b in cac_muc(t, nn):
        if ma not in ("tom_tat", "ket_luan"):
            continue
        for _loai, x, y, _td in _cac_khoi(t, ma, a, b):
            for c, d in _cat_cau(t, x, y):
                m = _LAM_TANG.search(t, c, d)
                if m and not _CHUA_KHANG_DINH.search(t, c, d):
                    ra.append(f"«{' '.join(m[0].split())}» ({_MUC[ma][0]}, dòng {t.count(chr(10), 0, m.start()) + 1})")
    return list(dict.fromkeys(ra))


def _dung_thu_tu(so: Sequence[Tuple[float, int]]) -> bool:
    """Ước lượng nằm giữa hai cận, cận nhỏ viết trước: ba số đúng của một dòng mà đảo chỗ thì vẫn sai. «giảm 5,2 (−7,1
    đến −3,3)» là đúng; khoảng của số âm được viết từ −3,3 đến −7,1."""
    if len(so) < 3:
        return True
    e, a, b = (x for x, _le in so)
    return (a <= b or b < 0) and (min(a, b) <= e <= max(a, b) or min(a, b) <= -e <= max(a, b))


# ── Kết luận cho một bản thảo ────────────────────────────────────────────────────────────────────────────────────────
def _khop(c: Cum, kho: KhoSo) -> Optional[Tuple[bool, str]]:
    """None khi cụm khớp một bản ghi hoặc không phải cụm kết quả; còn lại là (có phải lệch không, lý do)."""
    for nn in _hai_cach_doc(c.nn):
        so = [doc_so(x, nn) for x in c.chu]
        if c.loai in DEM:
            if kho.co_dem(int(so[0][0]), int(so[1][0]) if len(so) == 3 else None, *so[-1]) \
                    or (c.loai == DEM[2] and so[1][0] in _MAU_TRON and not kho.co_so_dem(int(so[1][0]))):
                return None
            continue
        giam = bool(_CHIEU_GIAM.search(c.cau))
        for uv in (c.chu[0], *c.thay):
            ba = [doc_so(uv, nn), *so[1:]]
            bg = kho.tim(ba, giam, "lệch chuẩn" not in c.loai) if _dung_thu_tu(ba) else set()
            if bg and (not c.p or kho.dung_p(bg, c.dau_p, c.p)):
                return None
            if "|" in c.goc and not _dung_thu_tu(ba) and (cung := kho.tim(ba, giam)):  # cột phụ máy chưa biết tên
                return False, f"số đứng trước khoảng không nằm trong khoảng, xem lại tên cột: {kho.bg[min(cung)].chu}"
            if bg:
                co_p = [i for i in bg if kho.bg[i].p]
                return bool(co_p), (f"p {c.dau_p} {c.p} không phải p của dòng kết quả này" if co_p else
                                    f"p {c.dau_p} {c.p} không có trong kết quả G6") + f": {kho.bg[min(co_p or bg)].chu}"
        if c.loai == "ước lượng kèm khoảng" and not min(so[1][0], so[2][0]) <= so[0][0] <= max(so[1][0], so[2][0]) \
                and not any(kho.tim(x, giam) for x in (so[1:], so[:2], so[::2])):
            return None  # ngoặc sau một số, không phải ước lượng kèm khoảng của nó
    gan = kho.gan_nhat(c)
    return True, "không khớp dòng kết quả nào của G6" + (f"; {gan}" if gan else "")


def _da_bao(c: Cum, ds: Sequence[Cum]) -> bool:
    """`c` là số đã báo ở bản làm việc, chỉ khác vì làm tròn hoặc đổi dấu phẩy sang dấu chấm."""
    so = [doc_so(x, c.nn) for x in c.chu]
    return any(len(d.chu) == len(so) and all(abs(doc_so(y, d.nn)[0] - x) <= 0.5 * 10 ** -le + 1e-9
                                             for y, (x, le) in zip(d.chu, so)) for d in ds)


def so_ban_thao(text: str, kho: KhoSo, nn: str = "vi", da_bao: Sequence[Cum] = ()) -> KetQuaSo:
    """So mọi cụm số của một bản thảo với kho bản ghi G6; cụm trùng một cụm trong `da_bao` thì không báo lại."""
    phai, dan, muc = cac_cum(text, nn)
    kq = KetQuaSo(so_cum=sum(c.loai != "p" for c in phai))
    if thieu := [_MUC[m][0] for m in ("tom_tat", "ket_qua") if m not in muc] if nn == "en" else []:
        kq.xem.append(f"không nhận ra mục {', '.join(thieu)} nên chưa đo được các con số ở đó")
    if not kho.bg:
        if kq.so_cum:
            kq.xem.append(f"có {kq.so_cum} cụm số mà chưa có tệp kết quả G6 để so, chưa đo được")
        return kq
    for c in phai:
        noi = f"«{c.goc}» ({c.muc}, dòng {c.dong})"
        if c.loai == "p":
            if not kho.dung_p(None, "=", c.p):
                kq.xem.append(f"p đứng riêng {noi} không có trong kết quả G6")
        elif (sai := _khop(c, kho)) and not _da_bao(c, da_bao):
            (kq.lech if sai[0] else kq.xem).append(f"{noi} {sai[1]}")
            kq.cum.append(c)
    for c in dan:
        if c.loai != "p" and _khop(c, kho):
            kq.xem.append(f"«{c.goc}» ({c.muc}, dòng {c.dong}): câu có trích dẫn nhưng nói về kết quả của nghiên cứu "
                          "này, số không khớp G6")
    return kq


def _bo_dong(x: str) -> str:
    return re.sub(r", dòng \d+|\(dòng \d+\)", "", x)


def _hai_ban_kia(out_dir: Path, study: str, gui: str) -> List[Tuple[str, str, str]]:
    """[(tên bản, chữ, ngôn ngữ)] của bản gửi đi và bản tiếng Anh, bỏ bản chưa có."""
    anh = Path(out_dir) / f"G7_A8_MANUSCRIPT_EN_{study}.md"
    chu = anh.read_text(encoding="utf-8") if anh.is_file() else ""
    return [x for x in (("bản gửi đi", gui, "vi"), ("bản tiếng Anh", chu, "en")) if x[1].strip()]


def soat(out_dir: Path, study: str, text: str, gui: str = "") -> KetQuaSo:
    """Số và câu chọn theo p của bản làm việc `text`, bản gửi đi `gui` và bản tiếng Anh. Hai bản sau dựng từ bản làm
    việc nên chỉ báo chỗ bản làm việc chưa bị báo (tóm tắt tiếng Anh, câu viết riêng cho tạp chí, số sai khi dịch)."""
    kho = KhoSo(ban_ghi_g6(out_dir))
    kq = so_ban_thao(text, kho)
    kq.xem += [f"câu chọn kết quả theo p: {x}" for x in cau_chon_theo_p(text)]
    da_co = {_bo_dong(x) for x in kq.xem}
    for ten, chu, nn in _hai_ban_kia(out_dir, study, gui):
        them = so_ban_thao(chu, kho, nn, kq.cum)
        them.xem += [f"câu chọn kết quả theo p: {x}" for x in cau_chon_theo_p(chu)]
        kq.so_cum += them.so_cum
        kq.lech += [f"({ten}) {x}" for x in them.lech]
        kq.xem += [f"({ten}) {x}" for x in them.xem if _bo_dong(x) not in da_co]
    return kq


def soat_nhan_qua(out_dir: Path, study: str, text: str, gui: str = "") -> List[str]:
    """Câu «làm tăng», «làm giảm» nguy cơ ở Tóm tắt, Kết luận của cả ba bản; người gọi quyết theo thiết kế."""
    ra = cau_nhan_qua(text)
    da_co = {_bo_dong(x) for x in ra}
    return ra + [f"({ten}) {x}" for ten, chu, nn in _hai_ban_kia(out_dir, study, gui)
                 for x in cau_nhan_qua(chu, nn) if _bo_dong(x) not in da_co]


def main() -> int:
    ap = argparse.ArgumentParser(description="So từng cụm số của bản thảo G7 với kết quả phân tích G6.")
    ap.add_argument("--study", required=True, help="Mã đề tài")
    ap.add_argument("--exports-dir", default=str(Path(__file__).resolve().parents[1] / "exports"))
    a = ap.parse_args()
    d = Path(a.exports_dir) / a.study
    bai = d / f"G7_A8_MANUSCRIPT_{a.study}.md"
    if not bai.is_file():
        print(f"chưa có {bai.name}")
        return 1
    import g7_quality_gate as Q7  # noqa: PLC0415 — import lười, tránh vòng import

    text = bai.read_text(encoding="utf-8")
    kq = soat(d, a.study, text, Q7.dung_ban_gui(d, a.study, text)[0])
    print(f"{kq.so_cum} cụm số đã so; {len(kq.lech)} lệch kết quả G6; {len(kq.xem)} chỗ cần người rà")
    for nhan, ds in (("LỆCH", kq.lech), ("RÀ", kq.xem)):
        for x in ds:
            print(f"  {nhan}: {x}")
    print("Cần bác sĩ kiểm chứng.")
    return 2 if kq.lech else 1 if kq.xem else 0


if __name__ == "__main__":
    raise SystemExit(main())
