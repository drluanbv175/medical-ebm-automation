#!/usr/bin/env python3
"""So sánh ước lượng giữa các phân nhóm định trước (SAP §7) — 23/12/2026.

Khuôn SAP §7 hứa «kiểm định tương tác» cho mọi thiết kế, còn G6 chỉ chạy riêng từng phân nhóm: bản thảo có một ước lượng
cho nam, một ước lượng cho nữ, không có phép so sánh nào giữa hai ước lượng đó, và người đọc dễ kết luận từ việc một
phân nhóm có p < 0,05 còn phân nhóm kia thì không. Mô-đun này so sánh đúng các ước lượng G6 đã ghi trong chỉ mục:

  · hai phân nhóm: z = hiệu hai ước lượng / căn(SE₁² + SE₂²), thang log khi thước đo là tỷ số (Altman & Bland 2003,
    PMID 12543843); báo tỷ số (hoặc hiệu) giữa hai phân nhóm kèm KTC 95% và một p tương tác;
  · từ ba phân nhóm: Cochran Q với k − 1 bậc tự do.

SE lấy từ chính KTC 95% đã báo. Phép so sánh chỉ hợp lệ khi các phân nhóm không chung người ⇒ điều kiện lọc phải loại
trừ nhau và chỉ khác phân tích chính ở MỘT biến; không ghép được thì ghi `khong_so` kèm lý do, không tự chọn cách khác.
SAP hứa «mô hình có số hạng tương tác» là phép KHÁC ⇒ mô-đun không lấy phép so sánh này thế vào.

Hàm `khoi` là hàm DUY NHẤT dựng khối `phan_nhom` của chỉ mục G6; cổng G6-AUTO-05 gọi lại để tính lại rồi so.
Đầu ra hỗ trợ diễn giải thống kê — cần bác sĩ và thống kê viên kiểm chứng.
"""

from __future__ import annotations

import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hop_dong_sap as HD  # noqa: E402  (bộ đọc SAP duy nhất)

#: thước đo tỷ số ⇒ so sánh trên thang log; thước đo cộng ⇒ thang gốc
THANG_LOG = ("OR", "PR", "RR", "HR", "SHR", "IRR")
THANG_CONG = ("β", "MD", "RD")
Z_95 = 1.959963984540054
#: khoá tham số đổi theo phân nhóm một cách hợp lệ: điều kiện lọc và danh sách hiệp biến (bỏ chính biến phân nhóm)
_KHOA_THEO_NHOM = ("loc", "vars", "covariates", "hiep_bien_phan_loai", "hiep_bien_dang_so", "bien_phu_tro")
_KHOA_HIEP_BIEN = ("vars", "covariates")

_NGUYEN_TU = re.compile(r"^\(?\s*([A-Za-z_]\w*)\s*(==|>=|<=|>|<)\s*(-?\d+(?:\.\d+)?|'[^']*'|\"[^\"]*\")\s*\)?$")
_NHAN_MUC = re.compile(r"^(?:nhóm nhỏ|phân nhóm|dưới nhóm)(?:\s+(?:định trước|tiền định))?\s*[:—–-]\s*", re.IGNORECASE)

CACH_KHONG, CACH_SO_SANH, CACH_SO_HANG = "khong", "so_sanh", "so_hang"

#: câu SAP §7 của thiết kế có phân tích chính so sánh hai nhóm — đúng phép `khoi` chạy
CAU_SO_SANH = (
    "So sánh ước lượng giữa các phân nhóm (tương tác nhóm × đặc điểm): kiểm định z cho hiệu của hai ước "
    "lượng độc lập, thang log khi thước đo là tỷ số; từ ba phân nhóm trở lên dùng Cochran Q. Báo tỷ số hoặc hiệu giữa "
    "hai phân nhóm kèm KTC 95% và một giá trị p tương tác; không kết luận từ giá trị p riêng của từng phân nhóm"
)
CAU_KHONG_AP_DUNG = (
    "Không áp dụng — phân tích chính không so sánh hai nhóm nên không có hiệu quả để kiểm định tương tác; ước lượng "
    "của từng phân nhóm được mô tả kèm KTC 95%"
)
#: thiết kế có phân tích chính là so sánh hai nhóm (mã chuỗi)
THIET_KE_SO_SANH = ("rct", "cohort", "case_control", "cross_sectional")


def cau_sap7(design_code: str, mo_ta: bool = False) -> str:
    """Câu «Kiểm định tương tác» của khuôn SAP §7: chỉ hứa phép so sánh mà G6 chạy được."""
    return CAU_SO_SANH if design_code in THIET_KE_SO_SANH and not mo_ta else CAU_KHONG_AP_DUNG


def _thuong(s: Any) -> str:
    t = unicodedata.normalize("NFC", str(s or "")).replace("*", " ").replace("`", " ")
    return re.sub(r"\s+", " ", t).strip().casefold()


def phan_cach(cau: Any) -> Optional[str]:
    """Phép so sánh phân nhóm mà MỘT câu SAP hứa: không áp dụng · so sánh ước lượng · số hạng tương tác · None."""
    t = _thuong(cau)
    if not t:
        return None
    if t.startswith("không") or re.search(r"không (?:kiểm định|so sánh|đánh giá) (?:tương tác|khác biệt|giữa)|"
                                          r"không có (?:phân nhóm|nhóm nhỏ)", t):
        return CACH_KHONG
    if re.search(r"so sánh (?:các |hai )?ước lượng|cochran q|altman|hiệu của hai ước lượng", t):
        return CACH_SO_SANH
    if re.search(r"interaction|tương tác", t):
        return CACH_SO_HANG
    return None


_DONG_SO_SANH = re.compile(r"^\W*(?:kiểm định tương tác|so sánh (?:giữa các )?(?:phân )?nhóm)[^:]*:\W*(.+)$", re.I)


def cach_sap7(hd: Optional[Dict[str, Any]]) -> Optional[str]:
    """Phép so sánh phân nhóm SAP §7 định trước, đọc qua hợp đồng SAP máy đọc."""
    dong = HD.dong(hd, 7)
    for d in dong:
        m = _DONG_SO_SANH.match(_thuong(d))
        if m:
            return phan_cach(m[1])
    for d in dong:  # §7 viết tự do, không theo khuôn nhãn
        t = _thuong(d)
        if re.search(r"tương tác|interaction|so sánh (?:các |hai )?ước lượng", t):
            return phan_cach("không kiểm định tương tác" if re.search(r"không [^.;]*tương tác", t) else t)
    return CACH_KHONG if any(re.search(r"không (?:có )?(?:phân nhóm|nhóm nhỏ)|không áp dụng", _thuong(d))
                             for d in dong) else None


# ───────────────────────────────────────── điều kiện lọc ─────────────────────────────────────────
def _nguyen_tu(loc: Any) -> Optional[List[Tuple[str, str, str]]]:
    """Điều kiện lọc nối bằng `and` ⇒ [(biến, phép, giá trị)]; có `or`/`not`/cú pháp khác ⇒ None."""
    v = str(loc or "").strip()
    if not v:
        return []
    if re.search(r"\bor\b|\||\bnot\b|~|!=", v):
        return None
    ra = []
    for phan in re.split(r"\s+and\s+|\s*&\s*", v):
        m = _NGUYEN_TU.match(phan.strip())
        if not m:
            return None
        gia = m[3].strip("'\"")
        ra.append((m[1], m[2], gia))
    return ra


def _khoang(dk: List[Tuple[str, str, str]]) -> Optional[Dict[str, Any]]:
    """Tập giá trị của MỘT biến theo các điều kiện: {"gia": …} hoặc khoảng số {"tu", "tu_kin", "den", "den_kin"}."""
    bang = {g for _b, p, g in dk if p == "=="}
    if bang:
        return {"gia": bang.pop()} if len(bang) == 1 and len(dk) == 1 else None
    k: Dict[str, Any] = {"tu": -math.inf, "tu_kin": False, "den": math.inf, "den_kin": False}
    for _b, p, g in dk:
        try:
            so = float(g)
        except ValueError:
            return None
        if p in (">", ">="):
            k |= {"tu": so, "tu_kin": p == ">="}
        else:
            k |= {"den": so, "den_kin": p == "<="}
    return k


def _loai_tru(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """Hai tập giá trị không có phần chung."""
    if "gia" in a and "gia" in b:
        try:
            return float(a["gia"]) != float(b["gia"])
        except ValueError:
            return a["gia"] != b["gia"]
    if "gia" in a or "gia" in b:
        return False  # một bên là giá trị, một bên là khoảng: không đoán
    return any(x["den"] < y["tu"] or (x["den"] == y["tu"] and not (x["den_kin"] and y["tu_kin"]))
               for x, y in ((a, b), (b, a)))


def _la_nhom_con(pt: Any) -> bool:
    ts = pt.get("tham_so") if isinstance(pt, dict) else None
    if not isinstance(ts, dict) or pt.get("vai") != "nhom_con" or pt.get("chua_tu_dong"):
        return False
    # phân nhóm của phân tích gộp có phép kiểm riêng (Q giữa nhóm của chính lượt gộp)
    return bool(str(ts.get("loc") or "").strip()) and ts.get("loai_dac_thu") != "gop"


def co_so_sanh_hai_nhom(ts: Dict[str, Any]) -> bool:
    """Phân tích này ước lượng hiệu quả giữa hai nhóm (có thể so giữa các phân nhóm) — không phải tỷ lệ, AUC, mô tả."""
    if ts.get("ty_le") or ts.get("loai_bo_sung"):
        return False
    return bool(ts.get("group") or ts.get("nhom") or ts.get("phoi_nhiem")
                or ts.get("loai_dac_thu") in ("sccs", "di_truyen", "giai_thua", "sinh_thai", "ca_thuan_tap"))


def _khong_so(bien: Optional[str], ids: List[Any], do: str, ly_do: str) -> Dict[str, Any]:
    """Một họ phân nhóm không so sánh được. `do`: dac_ta (sửa đặc tả hoặc SAP) · he (lượt chạy thiếu) · du_lieu."""
    return {"bien": bien, "id": list(ids), "do": do, "ly_do": ly_do}


def nhom_dac_ta(ds: List[Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(các họ phân nhóm so được, các phân nhóm không ghép được kèm lý do) từ ĐẶC TẢ G6.

    Một họ = cùng biến phân nhóm và cùng phép phân tích, mỗi mức một phân tích."""
    chinh = next((p for p in ds if isinstance(p, dict) and p.get("vai") == "chinh"), {})
    goc = _nguyen_tu((chinh.get("tham_so") or {}).get("loc"))
    ho: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    le: List[Dict[str, Any]] = []
    for pt in ds:
        if not _la_nhom_con(pt) or not co_so_sanh_hai_nhom(pt["tham_so"]):
            continue
        ts = pt["tham_so"]
        dk = _nguyen_tu(ts.get("loc"))
        them = [] if dk is None or goc is None else [x for x in dk if x not in goc]
        bien = sorted({x[0] for x in them})
        khoang = _khoang(them) if len(bien) == 1 else None
        if khoang is None:
            le.append(_khong_so(None, [pt.get("id")], "dac_ta", f"điều kiện lọc «{ts.get('loc')}» phải khác quần thể "
                                                                "phân tích chính ở đúng một biến"))
            continue
        chung = {k: v for k, v in ts.items() if k not in _KHOA_THEO_NHOM}
        ho.setdefault((bien[0], json.dumps(chung, sort_keys=True, ensure_ascii=False)), []).append({
            "id": pt.get("id"), "khoang": khoang, "mo_ta": pt.get("mo_ta"),
            "dieu_kien": " and ".join(" ".join(x) for x in them),
            "hiep_bien": json.dumps({k: sorted(b for b in ts.get(k) or [] if b != bien[0]) for k in _KHOA_HIEP_BIEN},
                                    sort_keys=True)})
    ra: List[Dict[str, Any]] = []
    for (bien_pn, _chung), muc in ho.items():
        tach: Dict[str, List[Dict[str, Any]]] = {}
        for m in muc:
            tach.setdefault(m["hiep_bien"], []).append(m)
        # cùng biến phân nhóm mà hai bộ hiệp biến (thô và hiệu chỉnh), mỗi bộ đủ các mức ⇒ hai họ
        for nhom in (tach.values() if all(len(v) > 1 for v in tach.values()) else [muc]):
            ids = [m["id"] for m in nhom]
            if len(nhom) < 2:
                le.append(_khong_so(bien_pn, ids, "dac_ta", "biến này chỉ có một phân nhóm trong đặc tả"))
            elif not all(_loai_tru(x["khoang"], y["khoang"]) for i, x in enumerate(nhom) for y in nhom[i + 1:]):
                le.append(_khong_so(bien_pn, ids, "dac_ta", "điều kiện lọc của các phân nhóm không loại trừ nhau (có "
                                                            "thể chung người)"))
            else:
                ra.append({"bien": bien_pn, "muc": nhom})
    return ra, le


# ───────────────────────────────────────── phép tính ─────────────────────────────────────────
def p_chi2(q: float, df: int) -> float:
    """P(χ²_df > q) bằng công thức đóng (df nguyên dương)."""
    x = q / 2.0
    if df % 2 == 0:
        so, tong = 1.0, 1.0
        for i in range(1, df // 2):
            so *= x / i
            tong += so
        return math.exp(-x) * tong
    tong, so = 0.0, 0.0
    for i in range(1, (df - 1) // 2 + 1):
        so = math.exp(-x) * math.sqrt(x) / math.gamma(1.5) if i == 1 else so * x / (i - 0.5)
        tong += so
    return math.erfc(math.sqrt(x)) + tong


def so_sanh(thuoc_do: str, muc: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Q, df, p và (hai phân nhóm) tỷ số/hiệu kèm KTC 95%. Mỗi mức: uoc_luong, ci_95. Không tính được ⇒ {"ly_do"}."""
    log = thuoc_do in THANG_LOG
    b, se = [], []
    for m in muc:
        u, (lo, hi) = float(m["uoc_luong"]), (float(v) for v in m["ci_95"])
        if not all(map(math.isfinite, (u, lo, hi))) or (log and min(u, lo, hi) <= 0) or not lo < hi:
            return {"ly_do": f"KTC của phân nhóm «{m.get('ten')}» không dùng được cho phép so sánh ({m['ci_95']})"}
        b.append(math.log(u) if log else u)
        se.append(((math.log(hi) - math.log(lo)) if log else hi - lo) / (2 * Z_95))
    w = [1 / s**2 for s in se]
    tb = sum(x * y for x, y in zip(w, b)) / sum(w)
    q = sum(x * (y - tb) ** 2 for x, y in zip(w, b))
    ra: Dict[str, Any] = {"q": round(q, 6), "df": len(muc) - 1, "p": round(p_chi2(q, len(muc) - 1), 6)}
    if len(muc) == 2:  # phân nhóm thứ hai so với phân nhóm thứ nhất
        d, s = b[1] - b[0], math.hypot(*se)
        ci = [d - Z_95 * s, d + Z_95 * s]
        ra |= {"kieu": "ty_so" if log else "hieu", "uoc_luong": round(math.exp(d) if log else d, 6),
               "ci_95": [round(math.exp(v) if log else v, 6) for v in ci]}
    return ra


def _hang(x: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Các dòng ước lượng của MỘT phân tích trong chỉ mục, cùng nguồn với bảng thô và hiệu chỉnh của hình G6."""
    import hinh_g6 as HG  # noqa: PLC0415 — hinh_g6 nạp mô-đun này gián tiếp qua chay_sap_g6

    ma = str(x.get("id"))
    ra = []
    ul = x.get("uoc_luong") or {}
    # 30/12/2026: thử nghiệm và thuần tập báo RR; mục so sánh phân nhóm vẫn in «PR» vì đọc tên bảng của hình
    ten_pr = str((ul.get("poisson_pr") or {}).get("ten_ty_so") or "PR") if isinstance(ul.get("poisson_pr"), dict) \
        else "PR"
    for do, dong in HG._bang_tho_hieu_chinh({"phan_tich": [{**x, "mo_ta": ma}]}).items():
        for r in dong:
            if "tương tác" in r["bien"]:
                continue  # giai thừa: tương tác A × B của chính phân nhóm, không phải hiệu quả cần so
            ra.append({"thuoc_do": ten_pr if do == "PR" else do, "co_p": bool(r["p"]),
                       "mo_hinh": r["mo_hinh"].replace(" (gán đa trị)", "").replace(", gán đa trị", ""),
                       "cap": r["bien"][len(ma):].strip(" :—"), "uoc_luong": float(r["uoc_luong"]),
                       "ci_95": [float(r["duoi"]), float(r["tren"])]})
    dl = (x.get("uoc_luong") or {}).get("do_lap") or {}
    if dl.get("or") is not None and dl.get("or_ci_95"):
        ra.append({"thuoc_do": "OR", "mo_hinh": "Đo lặp", "co_p": True, "cap": "", "uoc_luong": float(dl["or"]),
                   "ci_95": [float(v) for v in dl["or_ci_95"]]})
    elif dl.get("uoc_luong") is not None and dl.get("ci_95") and None not in dl["ci_95"]:
        ra.append({"thuoc_do": "β", "mo_hinh": "Đo lặp", "co_p": True, "cap": "", "uoc_luong": float(dl["uoc_luong"]),
                   "ci_95": [float(v) for v in dl["ci_95"]]})
    return ra


def _hang_uu_tien(r: Dict[str, Any]) -> int:
    """Mô hình của SAP trước (có p, không phải ca đầy đủ hay ước lượng thô); chỉ có ước lượng thô thì dùng thô."""
    if "ca đầy đủ" in r["mo_hinh"] or not r["co_p"]:
        return 2
    return 1 if r["mo_hinh"].startswith("Thô") else 0


def _phia(r: Dict[str, Any]) -> int:
    """Khoảng tin cậy nằm trên (1), dưới (−1) hay chứa (0) giá trị không có liên quan của thước đo."""
    moc = 1.0 if r["thuoc_do"] in THANG_LOG else 0.0
    return 1 if r["ci_95"][0] > moc else -1 if r["ci_95"][1] < moc else 0


def _hang_dac_thu(x: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Ước lượng của ba thiết kế mà `_hang` không có dòng (loạt thử nghiệm n-của-1, trước–sau, chuỗi thời gian gián
    đoạn). Chỉ để đối chiếu độ nhạy; `_hang` giữ nguyên vì nó còn quyết định họ phân nhóm nào được kiểm tương tác."""
    ul = x.get("uoc_luong") or {}
    n1, ts, its = (ul.get(k) or {} for k in ("n_cua_1", "truoc_sau", "chuoi_thoi_gian"))
    ung = [("Hiệu trung bình", "", n1.get("tb"), n1.get("ci_95")),
           ("Hiệu số tỷ lệ", "", ts.get("hieu_ty_le"), ts.get("ci_95")),
           ("Hiệu trung bình", "", ts.get("hieu_tb"), ts.get("ci_95"))]
    ung += [("β", ten, (its.get(k) or {}).get("uoc_luong"), (its.get(k) or {}).get("ci_95"))
            for k, ten in (("muc", "thay đổi mức"), ("doc", "thay đổi độ dốc"))]
    return [{"thuoc_do": do, "mo_hinh": "Đặc thù", "co_p": True, "cap": cap, "uoc_luong": float(u),
             "ci_95": [float(c) for c in ci]}
            for do, cap, u, ci in ung if u is not None and ci and len(ci) == 2 and None not in ci]


def _hang_bo_sung(x: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Tỷ số của phơi nhiễm ở phân tích SAP bổ sung (gán đa trị của mô hình thứ tự, hệ số chặn ngẫu nhiên, trọng số
    khảo sát, bỏ điểm ảnh hưởng…), làm tròn ba chữ số lẻ như phân tích thường. Chỉ để đối chiếu độ nhạy. 27/12/2026: câu
    đối chiếu ghi «cả 6 phân tích» trong khi bài còn nhiều phân tích loại này: chúng bị bỏ im, một phân tích đổi kết
    luận thì bài không nói ra."""
    import chay_sap_g6 as CSG  # noqa: PLC0415 — chay_sap_g6 nạp mô-đun này

    ts = CSG._ty_so_bo_sung(x.get("uoc_luong") or {}, x.get("vai"))
    if not ts or not ts[2] or len(ts[2]) != 2 or None in ts[2]:
        return []
    do, dv = str(ts[0]).split(" ", 1)[0], re.search(r"\(mỗi (\d+(?:,\d+)?) đơn vị\)", str(ts[0]))
    return [{"thuoc_do": do if do in THANG_LOG else "OR", "mo_hinh": "Bổ sung", "co_p": True, "cap": "",
             "uoc_luong": round(float(ts[1]), 3), "ci_95": [round(float(c), 3) for c in ts[2]],
             **({"don_vi": float(dv[1].replace(",", "."))} if dv else {})}]


def _cap_so_duoc(chinh: List[Dict[str, Any]], dn: List[Dict[str, Any]]) -> List[Any]:
    """Cặp (dòng của phân tích chính, dòng của phân tích độ nhạy) so được: mỗi bên một dòng thì ghép thẳng; nhiều dòng
    (hai yếu tố của thử nghiệm giai thừa, nhiều mức phơi nhiễm) thì ghép theo tên cặp so sánh, tên lặp ⇒ không so."""
    a, b = ([r for r in h if _hang_uu_tien(r) == min(map(_hang_uu_tien, h))] for h in (chinh, dn))
    if len(a) == 1 == len(b):
        return [(a[0], b[0])]
    theo = {r["cap"]: r for r in a}
    if len(theo) != len(a) or len({r["cap"] for r in b}) != len(b):
        return []
    return [(theo[r["cap"]], r) for r in b if r["cap"] in theo]


def doi_chieu_do_nhay(ds: List[Any], ket: List[Any]) -> Dict[str, Any]:
    """Đặt mỗi phân tích độ nhạy cạnh phân tích chính của CÙNG kết cục: khoảng tin cậy có cùng phía không.

    24/12/2026 (đọc bài bệnh–chứng như phản biện): phân tích chính OR 1,66 (1,08–2,54), còn ở định nghĩa phơi nhiễm khác
    OR 1,11 (0,93–1,31); cả Kết quả lẫn Bàn luận đều không nhắc, đó là báo cáo chọn lọc. Trả {tong, khac: [{id, mo_ta,
    cap, chinh, do_nhay}]}; `khac` có một mục cho mỗi cặp so sánh. Phân tích không có ước lượng so được (tỷ lệ mô tả…)
    không tính vào tổng mà đếm ở `khac_dang` (khoá chỉ có khi > 0), để câu «cả N phân tích» không bị đọc là mọi phân
    tích của bài. `deu_chua` (khoá chỉ có khi đúng): mọi khoảng tin cậy đem so, của phân tích chính lẫn độ nhạy, đều
    chứa giá trị không có liên quan (27/12/2026: câu «cùng phía với phân tích chính» vô nghĩa khi không khoảng nào nằm
    về một phía). Phân tích cho đúng ước lượng và khoảng tin cậy của phân tích chính (phân tích chính vốn đã dùng
    ca đầy đủ) là một phép tính in hai lần, không phải bằng chứng về độ vững ⇒ cũng không tính. Kết cục khác nhau mà dấu
    ngược nhau (tỷ lệ kiểm soát tăng, huyết áp trung bình giảm) thì dấu không so được ⇒ cũng không tính."""
    ts = {str(p.get("id")): p.get("tham_so") or {} for p in ds or [] if isinstance(p, dict)}

    def _kc(ma: str) -> str:
        t = ts.get(ma) or {}
        return str(next((t[k] for k in ("outcome", "event", "bien_co", "su_kien") if t.get(k)), ""))

    def _dong(x: Dict[str, Any]) -> List[Dict[str, Any]]:
        return _hang(x) or _hang_dac_thu(x) or _hang_bo_sung(x)

    co = [x for x in ket or [] if isinstance(x, dict) and x.get("trang_thai") == "DA_CHAY"]
    chinh = [(x, _dong(x)) for x in co if x.get("vai") == "chinh"]
    ra: Dict[str, Any] = {"tong": 0, "khac": []}
    phia = set()
    for x in co:
        if x.get("vai") != "do_nhay":
            continue
        kc = _kc(str(x.get("id")))
        c = [(p, h) for p, h in chinh if h and (len(chinh) == 1 or _kc(str(p.get("id"))) == kc)]
        cap = _cap_so_duoc(c[0][1], _dong(x)) if len(c) == 1 and _dong(x) else []
        if not cap:
            ra["khac_dang"] = ra.get("khac_dang", 0) + 1
        cung_kc, nhieu = len(c) == 1 and _kc(str(c[0][0].get("id"))) == kc, len(cap) > 1
        cap = [(a, b) for a, b in cap if any(a[k] != b[k] for k in ("thuoc_do", "uoc_luong", "ci_95"))
               and (cung_kc or _phia(a) * _phia(b) >= 0)]
        ra["tong"] += bool(cap)
        phia |= {_phia(r) for c in cap for r in c}
        # 25/12/2026: phơi nhiễm liên tục thì ước lượng là cho mỗi k đơn vị; câu đối chiếu phải mang theo k
        dv_c, dv = (({"don_vi": k} if (k := (y.get("uoc_luong") or {}).get("don_vi_phoi_nhiem")) else {})
                    for y in (c[0][0] if cap else {}, x))
        ra["khac"] += [{"id": x.get("id"), "mo_ta": x.get("mo_ta") or "", "cap": b["cap"] if nhieu else "",
                        "chinh": a | dv_c, "do_nhay": b | dv} for a, b in cap if _phia(a) != _phia(b)]
    return ra | ({"deu_chua": True} if phia == {0} else {})


def ten_muc(m: Dict[str, Any]) -> str:
    """Tên một phân nhóm cho người đọc: phần sau «Nhóm nhỏ tiền định:» của mô tả, không có thì điều kiện lọc."""
    ten = re.sub(r"\s+", " ", str(m.get("mo_ta") or "")).strip()
    gon = _NHAN_MUC.sub("", ten)
    return gon if gon and (gon != ten or len(ten) <= 60) else str(m.get("dieu_kien") or "")


def _ten_mo_hinh_chung(mo_hinh: str) -> str:
    """Tên mô hình bỏ chữ chỉ yếu tố. Thử nghiệm giai thừa 2 × 2 có hai ước lượng chính từ CÙNG một mô hình, mỗi yếu tố
    một dòng. 25/12/2026: so khớp nguyên tên nên chỉ yếu tố A được so giữa các phân nhóm, yếu tố B bị bỏ im."""
    return re.sub(r"yếu tố [AB]\b", "yếu tố", mo_hinh)


def khoi(cach: Optional[str], ds: List[Any], ket: List[Any]) -> Dict[str, Any]:
    """Khối `phan_nhom` của chỉ mục G6: phép SAP §7 định trước, kết quả từng họ phân nhóm, họ không so được và lý do."""
    ho, le = nhom_dac_ta([p for p in ds or [] if isinstance(p, dict)])
    ra: Dict[str, Any] = {"nguon": "SAP §7 — so sánh ước lượng giữa các phân nhóm", "cach_sap": cach,
                          "so_sanh": [], "khong_so": []}
    if not ho and not le:
        return ra | {"trang_thai": "KHONG_CO_PHAN_NHOM"}
    if cach != CACH_SO_SANH:  # SAP không định trước phép này ⇒ không tính p (p ngoài SAP là phân tích chọn sau)
        return ra | {"trang_thai": {CACH_KHONG: "SAP_KHONG_KIEM_DINH", CACH_SO_HANG: "SAP_HUA_SO_HANG_TUONG_TAC"}
                     .get(cach or "", "CHUA_DOC_DUOC_SAP")}
    theo_ma = {str(x.get("id")): x for x in ket or [] if isinstance(x, dict)}
    chay = {i: x for i, x in theo_ma.items() if x.get("trang_thai") == "DA_CHAY"}
    n_chinh = next((n for x in chay.values() if x.get("vai") == "chinh"
                    and isinstance(n := (x.get("uoc_luong") or {}).get("n_total"), int)), None)
    for h in ho:
        ids = [str(m["id"]) for m in h["muc"]]
        ten = {i: ten_muc(m) or i for i, m in zip(ids, h["muc"])}  # người đọc bài không biết mã phân tích
        thieu = [i for i in ids if i not in chay]
        if thieu:
            theo_sap = all((theo_ma.get(i) or {}).get("trang_thai") == "KHONG_CHAY_THEO_SAP" for i in thieu)
            le.append(_khong_so(h["bien"], ids, "du_lieu" if theo_sap else "he",
                                f"không có kết quả của phân nhóm {', '.join(ten[i] for i in thieu)}"
                                + (" (không chạy theo điều kiện SAP định trước)" if theo_sap else "")))
            continue
        hang = {i: _hang(chay[i]) for i in ids}
        tat_ca = sorted((r for v in hang.values() for r in v), key=_hang_uu_tien)
        if not tat_ca:
            le.append(_khong_so(h["bien"], ids, "he", "không phân nhóm nào có ước lượng hiệu quả kèm KTC 95%"))
            continue
        chon = (tat_ca[0]["thuoc_do"], _ten_mo_hinh_chung(tat_ca[0]["mo_hinh"]))
        lay = {i: {r["cap"]: r for r in v if (r["thuoc_do"], _ten_mo_hinh_chung(r["mo_hinh"])) == chon}
               for i, v in hang.items()}
        for cap in dict.fromkeys(c for v in lay.values() for c in v):
            ten_mh = next(v[cap]["mo_hinh"] for v in lay.values() if cap in v)
            vang = [i for i in ids if cap not in lay[i]]
            if vang:
                le.append(_khong_so(h["bien"], ids, "du_lieu", f"không có ước lượng {chon[0]} "
                                    f"{HD._ha_chu_dau(ten_mh)} ở phân nhóm "
                                    f"{', '.join(ten[i] for i in vang)}"))
                continue
            muc = [{"id": m["id"], "ten": ten_muc(m), "dieu_kien": m["dieu_kien"],
                    "n": (chay[i].get("uoc_luong") or {}).get("n_total"), **{k: lay[i][cap][k] for k in
                                                                           ("uoc_luong", "ci_95")}}
                   for i, m in zip(ids, h["muc"])]
            n = [m["n"] for m in muc]
            if n_chinh is not None and all(isinstance(v, int) for v in n) and sum(n) > n_chinh:
                le.append(_khong_so(h["bien"], ids, "he", f"tổng số người của các phân nhóm ({sum(n)}) lớn hơn phân "
                                                          f"tích chính ({n_chinh}) — có thể chung người"))
                continue
            kq = so_sanh(chon[0], muc)
            if "ly_do" in kq:
                le.append(_khong_so(h["bien"], ids, "du_lieu", kq["ly_do"]))
                continue
            cum = any((chay[i].get("uoc_luong") or {}).get("quy_tac_cum") for i in ids)
            ra["so_sanh"].append({"bien": h["bien"], "thuoc_do": chon[0], "mo_hinh": ten_mh,
                                  **({"cap": cap} if cap else {}), "muc": muc, **kq,
                                  **({"chung_cum": True} if cum else {})})
    ra["khong_so"] = le
    return ra | {"trang_thai": "DA_SO_SANH" if ra["so_sanh"] and not le else
                 "SO_SANH_MOT_PHAN" if ra["so_sanh"] else "KHONG_SO_DUOC"}


# ───────────────────────────────────────── đặc tả ↔ SAP và cổng ─────────────────────────────────────────
def _chu_khong_so(x: Dict[str, Any]) -> str:
    return f"{', '.join(map(str, x['id']))}: {x['ly_do']}"


def kiem_dac_ta(ds: List[Any], hd: Optional[Dict[str, Any]]) -> Tuple[List[str], List[str]]:
    """(lỗi, cảnh báo): SAP §7 hứa phép nào thì đặc tả phải chạy được phép đó — báo trước khi chạy, không đợi cổng."""
    ds = [p for p in ds if isinstance(p, dict)]
    con = [p for p in ds if _la_nhom_con(p) and co_so_sanh_hai_nhom(p["tham_so"])]
    cach = cach_sap7(hd)
    if not con:
        mo_ta = [str(p.get("id")) for p in ds if _la_nhom_con(p)]
        return [], ([f"SAP §7 hứa kiểm định tương tác nhưng các phân nhóm ({', '.join(mo_ta)}) chỉ ước lượng mô tả, "
                     "không có hiệu quả giữa hai nhóm để so — SAP §7 nên ghi «Không áp dụng»"]
                    if mo_ta and cach in (CACH_SO_SANH, CACH_SO_HANG) else [])
    ids = ", ".join(str(p.get("id")) for p in con)
    if cach is None:
        return [], [f"SAP §7 không nói cách so sánh ước lượng giữa các phân nhóm ({ids}) — máy không tự tính p tương "
                    "tác; bản thảo chỉ mô tả từng phân nhóm"]
    if cach == CACH_SO_SANH:
        return [f"SAP §7 định trước so sánh ước lượng giữa các phân nhóm nhưng không so được {_chu_khong_so(x)}"
                for x in nhom_dac_ta(ds)[1]], []
    if cach == CACH_SO_HANG and not any(
            (p.get("tham_so") or {}).get("loai_dac_thu") == "giai_thua"
            or ((p.get("tham_so") or {}).get("cau_hinh") or {}).get("bien_the") == "tuong_tac"
            or (p.get("chua_tu_dong") and re.search(r"tương tác|interaction", str(p.get("mo_ta") or ""), re.IGNORECASE))
            for p in ds):
        return [f"SAP §7 hứa mô hình có số hạng tương tác nhưng đặc tả chỉ chạy riêng từng phân nhóm ({ids}), không "
                "phân tích nào kiểm định tương tác. Trước khi khoá dữ liệu, sửa SAP §7 thành «so sánh ước lượng hiệu "
                "quả giữa các phân nhóm» (máy chạy được), hoặc thêm mục chua_tu_dong cho mô hình có số hạng tương tác "
                "do thống kê viên chạy"], []
    return [], []


def _bang(a: Any, b: Any) -> bool:
    """So hai khối; số thực cho phép sai khác làm tròn giữa các hệ điều hành."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-4, abs_tol=2e-6)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_bang(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(map(_bang, a, b))
    return a == b


def cham(hd: Optional[Dict[str, Any]], ds: List[Any], chi_muc: Dict[str, Any]) -> Tuple[bool, str]:
    """G6-AUTO-05: (đạt, chi tiết). Tính lại khối từ ước lượng trong chỉ mục rồi so với khối đã ghi; SAP hứa so sánh mà
    khối thiếu, lệch, hoặc không so được vì đặc tả/lượt chạy ⇒ không đạt. Không so được vì dữ liệu ⇒ nêu rõ, bản thảo
    phải nói (G7)."""
    can = khoi(cach_sap7(hd), ds, (chi_muc or {}).get("phan_tich") or [])
    ghi = (chi_muc or {}).get("phan_nhom")
    tt = can["trang_thai"]
    if tt in ("KHONG_CO_PHAN_NHOM", "SAP_KHONG_KIEM_DINH", "SAP_HUA_SO_HANG_TUONG_TAC", "CHUA_DOC_DUOC_SAP"):
        if isinstance(ghi, dict) and ghi.get("so_sanh"):
            return False, "chỉ mục có p tương tác trong khi SAP §7 không định trước phép so sánh ước lượng"
        return True, {"SAP_KHONG_KIEM_DINH": "SAP §7 không kiểm định tương tác",
                      "SAP_HUA_SO_HANG_TUONG_TAC": "SAP §7 kiểm tương tác bằng số hạng trong mô hình",
                      "CHUA_DOC_DUOC_SAP": "SAP §7 không nêu phép so sánh giữa các phân nhóm, chỉ mô tả"}.get(tt, "")
    if not isinstance(ghi, dict):
        return False, ("SAP §7 định trước so sánh ước lượng giữa các phân nhóm nhưng chỉ mục chưa có khối so sánh — "
                       "chạy lại `python3 tools/chay_sap_g6.py chay --study <mã>`")
    can_so = json.loads(json.dumps(can))
    for a, b in zip(can_so["so_sanh"], ghi.get("so_sanh") or []):  # chỉ mục trước 30/12/2026 gọi RR là PR: chỉ khác tên
        if isinstance(b, dict) and (a["thuoc_do"], b.get("thuoc_do")) == ("RR", "PR"):
            a["thuoc_do"] = "PR"
    if not _bang(can_so, ghi):
        return False, "khối so sánh phân nhóm trong chỉ mục khác kết quả tính lại từ ước lượng của chính chỉ mục"
    hong = [x for x in can["khong_so"] if x["do"] != "du_lieu"]
    if hong:
        return False, "SAP §7 định trước so sánh nhưng không so được — " + "; ".join(map(_chu_khong_so, hong[:3]))
    return True, (f"{len(can['so_sanh'])} phép so sánh ước lượng giữa các phân nhóm khớp kết quả tính lại"
                  + "".join(f"; không so được vì dữ liệu — {_chu_khong_so(x)}" for x in can["khong_so"]))


# ───────────────────────────────────────── trình bày ─────────────────────────────────────────
TIEU_DE_BAN_THAO = "So sánh ước lượng giữa các phân nhóm"


def cau_phuong_phap(hd: Optional[Dict[str, Any]], co_hieu_qua: bool = True, gop: bool = False) -> str:
    """Câu Phương pháp của bản thảo (STROBE 12b, CONSORT 2025 mục 21d): phân nhóm nào, so sánh bằng phép nào. SAP không
    định trước phân nhóm ⇒ chuỗi rỗng. `co_hieu_qua` False ⇒ phân nhóm chỉ ước lượng mô tả, không có gì để so sánh.
    `gop` ⇒ phân nhóm của phân tích gộp: G6 kiểm định Q giữa nhóm (24/12/2026: bài gộp từng ghi «không kiểm định tương
    tác» trong khi bảng phân nhóm in Q và p)."""
    ten = next((re.sub(r"\s*[—–-]\s*ghi trước khi xem dữ liệu.*$", "", m[1]).strip(" .;*") for d in HD.dong(hd, 7)
                if (m := re.match(r"^\W*(?:nhóm nhỏ|phân nhóm)[^:]*:[\s*]*(.+)$", unicodedata.normalize("NFC", d),
                                  re.IGNORECASE))), "")
    if not ten or "[CẦN" in ten.upper() or re.match(r"không\b", ten, re.IGNORECASE):
        return ""
    if gop:
        return (f"Phân tích phân nhóm định trước theo {HD._ha_chu_dau(ten)}: mỗi phân nhóm được gộp riêng bằng "
                "cùng mô hình, khác biệt giữa các phân nhóm được kiểm định bằng Q giữa nhóm (một giá trị p), không kết "
                "luận từ giá trị p riêng của từng phân nhóm. ")
    cach = cach_sap7(hd) if co_hieu_qua else CACH_KHONG
    if cach is None:
        # 27/12/2026: SAP §7 không nói cách so sánh mà bài viết «không kiểm định tương tác» như điều đã định trước
        cau = next((re.sub(r"[*`]", "", m[1]).strip(" .;") for d in HD.dong(hd, 7)
                    if (m := _DONG_SO_SANH.match(re.sub(r"[*`]", "", unicodedata.normalize("NFC", d))))), "")
        them = (f"[CẦN THỐNG KÊ VIÊN — SAP §7 ghi cách so sánh giữa các phân nhóm là «{cau}», chưa nhận ra phép nào]"
                if cau else "kế hoạch phân tích không định trước phép so sánh giữa các phân nhóm nên không kiểm định "
                            "tương tác")
        return (f"Phân tích phân nhóm định trước theo {HD._ha_chu_dau(ten)}; chỉ mô tả ước lượng của từng phân nhóm; "
                f"{them}. ")
    sau = {CACH_SO_SANH: ". Ước lượng giữa các phân nhóm được so sánh bằng kiểm định z cho hiệu của hai ước "
                         "lượng độc lập, trên thang log khi thước đo là tỷ số, hoặc Cochran Q khi có từ ba phân nhóm "
                         "trở lên; báo một giá trị p tương tác cho mỗi đặc điểm, không kết luận từ giá trị p riêng của "
                         "từng phân nhóm",
           CACH_SO_HANG: "; tương tác được kiểm định bằng số hạng tương tác trong mô hình",
           CACH_KHONG: "; chỉ mô tả ước lượng của từng phân nhóm, không kiểm định tương tác"}[cach]
    return f"Phân tích phân nhóm định trước theo {HD._ha_chu_dau(ten)}{sau}. "


def chu_p(p: float) -> str:
    """«= 0,428» hoặc «< 0,001» — một cách in p tương tác cho bộ sinh bản thảo và cho cổng đối chiếu lại."""
    return "< 0,001" if p < 0.001 else f"= {p:.3f}".replace(".", ",")


def khac_nhau(s: Dict[str, Any], alpha: Any = None) -> bool:
    """Phép so sánh có p dưới mức ý nghĩa của SAP (mặc định 0,05)."""
    return s["p"] < (float(alpha) if isinstance(alpha, float) and 0 < alpha < 1 else 0.05)


def cau_dien_giai(s: Dict[str, Any], alpha: Any = None) -> str:
    """Diễn giải thăm dò của MỘT phép so sánh: không coi p lớn là bằng chứng hai phân nhóm như nhau."""
    if khac_nhau(s, alpha):
        return ("ước lượng có thể khác nhau giữa các phân nhóm; kết quả thăm dò, cần nghiên cứu khác xác nhận trước "
                "khi áp dụng khác nhau cho từng phân nhóm")
    return ("chưa thấy bằng chứng ước lượng khác nhau giữa các phân nhóm; phép so sánh có lực thấp nên không chứng "
            "minh các phân nhóm như nhau")


def md_khoi(kh: Optional[Dict[str, Any]], so, ktc, p) -> List[str]:
    """Mục «So sánh giữa các phân nhóm (SAP §7)» của chỉ mục Markdown; `so`, `ktc`, `p` = hàm định dạng của G6."""
    if not isinstance(kh, dict) or kh.get("trang_thai") in (None, "KHONG_CO_PHAN_NHOM"):
        return []
    dong = ["", "## So sánh ước lượng giữa các phân nhóm (SAP §7)", ""]
    cau = {"SAP_KHONG_KIEM_DINH": "SAP §7 không định trước kiểm định tương tác — chỉ mô tả ước lượng từng phân nhóm.",
           "SAP_HUA_SO_HANG_TUONG_TAC": "SAP §7 kiểm tương tác bằng số hạng trong mô hình — xem phân tích tương ứng.",
           "CHUA_DOC_DUOC_SAP": "SAP §7 không nêu phép so sánh giữa các phân nhóm — máy không tự tính p tương tác."}
    if kh["trang_thai"] in cau:
        return [*dong, cau[kh["trang_thai"]]]
    if kh.get("so_sanh"):
        dong += ["| Biến phân nhóm | Mô hình | Ước lượng từng phân nhóm (KTC 95%) | Giữa các phân nhóm (KTC 95%) | "
                 "p tương tác |", "|---|---|---|---|---|"]
        for s in kh["so_sanh"]:
            tung = "; ".join(f"{m['ten']}: {s['thuoc_do']} {so(m['uoc_luong'])}{ktc(m['ci_95'])}" for m in s["muc"])
            giua = (f"{'Tỷ số' if s['kieu'] == 'ty_so' else 'Hiệu'} {so(s['uoc_luong'])}{ktc(s['ci_95'])}"
                    if "kieu" in s else f"Cochran Q = {so(s['q'])}, {s['df']} bậc tự do")
            bien = s["bien"] + (f" — {s['cap']}" if s.get("cap") else "")
            dong.append(f"| {bien} | {s['mo_hinh']} | {tung} | {giua} | {re.sub('^p (?:= )?', '', p(s['p']))} |")
        dong += ["", "*Ghi chú:* tỷ số hoặc hiệu là của phân nhóm thứ hai so với phân nhóm thứ nhất; phép so sánh coi "
                     "các phân nhóm độc lập và chỉ mang tính thăm dò, p lớn không chứng minh các phân nhóm như nhau."
                 + (" Các phân nhóm có chung cụm, tương quan giữa hai ước lượng chưa được tính tới."
                    if any(s.get("chung_cum") for s in kh["so_sanh"]) else ""), ""]
    return dong + [f"- ⚠ Không so sánh được {_chu_khong_so(x)}." for x in kh.get("khong_so") or []]
