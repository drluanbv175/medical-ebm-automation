#!/usr/bin/env python3
"""Câu về giới tính theo SAGER 2016 cho đề cương nộp và bản thảo — 26/12/2026.

K17, K18 chấm SAGER 2016 (Heidari 2016, PMID 29451543) khi đề tài tự nêu phân tích theo giới tính. Mô-đun này là nơi DUY
NHẤT soạn các câu mà chuẩn đòi, từ ba nguồn:

  · SUY TỪ PHẦN ĐÃ CHỐT: kế hoạch phân tích §7 đã định trước phân nhóm nam, nữ ⇒ mục tiêu, tiêu chuẩn chọn, cỡ mẫu và
    cách trình bày kết quả nói đúng điều đó. Kế hoạch không định trước thì không câu nào được suy ra: SAGER không khuyến
    khích phân tích theo giới tính khi thiết kế không đủ để kết luận, nên máy không mở thêm phân tích;
  · LỜI KHAI của chủ nhiệm ở `study_meta.json → gate_params.G1.gioi_tinh` (`NOI_DUNG`): khái niệm đang dùng, cách xác
    định, điều nghiên cứu trước đã thấy (kèm PMID), vấn đề đạo đức;
  · KẾT QUẢ G6 trên dữ liệu đã khoá (chỉ bản thảo): G6 đã so sánh, chỉ mô tả riêng, hay không so sánh được nam với nữ
    (`theo_gioi`) ⇒ phần Kết quả và Bàn luận nói đúng điều đó, không nói quá.

Mục nào đề cương đã có thì không viết thêm: đo bằng chính bộ chấm của K17 (`K.cham_muc`). Thiếu lời khai thì để ô trống
cho chủ nhiệm điền, và chỉ khi đợt chuẩn đã có hiệu lực. Mỗi ý một câu riêng để người đọc và máy đều chỉ ra được câu
nào thiếu. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import math
import re
import sys
import unicodedata
from functools import reduce
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

CHUAN = "SAGER 2016"
KHOA = "gioi_tinh"
#: khoá lời khai ở `gate_params.G1.gioi_tinh` → điều chủ nhiệm khai (mỗi giá trị là câu trọn vẹn)
NOI_DUNG: Dict[str, str] = {
    "khai_niem": "khái niệm đang dùng (giới tính sinh học hay giới theo nghĩa xã hội) và khía cạnh được xét",
    "cach_xac_dinh": "giới tính của người tham gia được xác định bằng cách nào",
    "khac_biet_da_biet": "nghiên cứu trước đã thấy khác biệt giữa nam và nữ hay chưa, kèm PMID",
    "nghien_cuu_truoc": "các nghiên cứu trước đã xét tới giới tính ở mức nào",
    "du_kien": "có dự kiến khác biệt giữa nam và nữ hay không",
    "tuyen_chon": "tuyển cả nam và nữ hay chỉ một giới tính, kèm lý do",
    "ly_do_loai_co_thai": "lý do loại người mang thai hoặc cho con bú, khi tiêu chuẩn loại trừ có nêu",
    "co_mau": "cỡ mẫu có đủ để so sánh nam với nữ hay không",
    "dao_duc": "vấn đề đạo đức gắn với giới tính",
}
#: mục SAGER → (chỗ đặt câu trong đề cương, nhãn của ô trống, khoá lời khai thay cho câu suy ra)
_MUC_DE_CUONG: Tuple[Tuple[str, str, str, str], ...] = (
    ("B2.4", "muc_tieu", "Phân tích theo giới tính trong mục tiêu", ""),
    ("B2.5", "tong_quan", "Khác biệt đã biết giữa nam và nữ, kèm trích dẫn", "khac_biet_da_biet"),
    ("B2.6", "tong_quan", "Mức độ các nghiên cứu trước đã xét tới giới tính", "nghien_cuu_truoc"),
    ("B2.9", "doi_tuong", "Tuyển chọn theo giới tính và lý do", "tuyen_chon"),
    ("B2.7", "co_mau", "Cỡ mẫu đối với so sánh nam với nữ", "co_mau"),
    ("B2.2", "bien_so", "Giới tính", "khai_niem"),
    ("B2.10", "bien_so", "Cách xác định giới tính", "cach_xac_dinh"),
    ("B1.7a", "phan_tich", "Cách trình bày số liệu của nam và nữ", ""),
    ("B1.7b", "phan_tich", "Công bố phân tích nam và nữ khi không thấy khác biệt", ""),
    ("B1.7c", "phan_tich", "Số người rút lui ở nam và nữ", ""),
    ("B2.12", "dao_duc", "Vấn đề riêng theo giới tính", "dao_duc"),
)
#: đối tượng so sánh của phân tích phụ, theo mã chuỗi; biến thể có phép phân tích khác thì nêu riêng
_SO_SANH_GI = {"rct": "hiệu quả của can thiệp", "cohort": "mối liên quan giữa phơi nhiễm và kết cục chính",
               "case_control": "mối liên quan giữa phơi nhiễm và kết cục chính", "cross_sectional": "kết cục chính",
               "diagnostic": "độ chính xác chẩn đoán", "prediction": "hiệu năng của mô hình"}
_SO_SANH_GI_BIEN_THE = {
    "quasi_experimental": "hiệu quả của can thiệp",
    "method_agreement": "mức đồng thuận giữa hai phép đo",
    "self_controlled_case_series": "tỷ số tỷ suất của cửa sổ nguy cơ so với thời gian đối chứng",
}

#: một câu: (nhãn khi đứng riêng một gạch đầu dòng, nội dung); nội dung rỗng ⇒ ô trống cho chủ nhiệm điền
Cau = Tuple[str, str]


def loi_khai(meta: Any) -> Dict[str, str]:
    """Lời khai về giới tính của chủ nhiệm: chỉ khoá có trong `NOI_DUNG`, bỏ ô rỗng và ô còn chờ điền."""
    g1 = ((meta or {}).get("gate_params") or {}).get("G1") if isinstance(meta, Mapping) else None
    khai = g1.get(KHOA) if isinstance(g1, Mapping) else None
    if not isinstance(khai, Mapping):
        return {}
    ra = {k: re.sub(r"\s+", " ", str(khai.get(k) or "")).strip() for k in NOI_DUNG}
    return {k: v for k, v in ra.items() if v and "[CẦN" not in v.upper()}


def dong_g1(meta: Any) -> str:
    """Các dòng lời khai in ở mục 0.2 của đề cương lõi G1, để trích dẫn trong đó đi qua kiểm rút bài A12; chưa khai ⇒ ""
    (không thêm ô trống: đề tài không xét giới tính không phải điền)."""
    khai = loi_khai(meta)
    if not khai:
        return ""
    return "\n- Giới tính trong nghiên cứu:" + "".join(
        f"\n  - {NOI_DUNG[k][0].upper()}{NOI_DUNG[k][1:]}: {khai[k].rstrip('.')}." for k in NOI_DUNG if k in khai)


# ─────────────────────────────────────────── phần đã chốt ───────────────────────────────────────────
def _chuoi(v: Any) -> Iterator[str]:
    if isinstance(v, str):
        yield v
    elif isinstance(v, Mapping):
        for w in v.values():
            yield from _chuoi(w)
    elif isinstance(v, (list, tuple)):
        for w in v:
            yield from _chuoi(w)


def _co(mau: str, *van: Any) -> bool:
    return any(re.search(mau, s, re.IGNORECASE | re.MULTILINE) for v in van for s in _chuoi(v))


def phan_nhom_trong(dong: Iterable[str]) -> Optional[Dict[str, bool]]:
    """Các dòng «nhãn: nội dung» của SAP §7 có định trước phân nhóm theo giới tính không: None ⇒ không; có ⇒
    {tham_do: …}."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    dong = [re.sub(r"^\s*[-•]\s*|\*\*", "", unicodedata.normalize("NFC", str(d))) for d in dong]
    tach = [m for d in dong if (m := re.match(r"([^:]{0,80}):\s*(.+)", d))]
    nhom = [m[2] for m in tach if re.search(r"nhóm nhỏ|phân nhóm|dưới nhóm", m[1], re.I)
            and not re.match(r"\W*không\b", m[2], re.I)]
    return {"tham_do": _co(r"thăm dò|exploratory", dong)} if _co(TC.HAI_GIOI, nhom) else None


def phan_nhom_da_chot(sap_text: str) -> Optional[Dict[str, bool]]:
    """`phan_nhom_trong` trên văn bản SAP (đường của đề cương nộp; bản thảo đọc hợp đồng SAP máy đọc)."""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415 — nạp trễ: mô-đun đó gọi lại tệp này

    return phan_nhom_trong(f"{nh}: {nd}" for nh, nd in SDC.muc_sap(sap_text or "").get(7, []))


def _hoi_cuu(meta: Any) -> bool:
    g2 = ((meta or {}).get("gate_params") or {}).get("G2") or {}
    return str(g2.get("recruitment_mode") or "").strip().upper() == "RETROSPECTIVE_SECONDARY_DATA"


def _cau_tuyen_chon(g1: Mapping[str, Any], meta: Any) -> str:
    """«Tuyển cả nam và nữ» suy từ phân nhóm đã chốt; quần thể hay tiêu chuẩn đã nói gì về nam, nữ (ngoài người mang
    thai) thì để chủ nhiệm viết."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    noi = [s for k in ("population", "inclusion_criteria", "exclusion_criteria") for s in _chuoi(g1.get(k))
           if not re.search(TC.CO_THAI, s, re.I)]
    if _co(f"{TC._NAM}|{TC._NU}", noi):
        return ""
    return "Nghiên cứu chọn hồ sơ của cả nam và nữ" if _hoi_cuu(meta) else "Nghiên cứu tuyển cả nam và nữ"


def _cau_co_mau(n: Any, tham_do: bool) -> str:
    """Cỡ mẫu tính cho mục tiêu chính; G3 đã nói tới cỡ mẫu theo giới tính ⇒ không suy (chủ nhiệm khai)."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    if _co(TC.cau_co(TC.HAI_GIOI, TC._SG_DU_MAU), n.g3):
        return ""
    cau = "Cỡ mẫu được tính cho mục tiêu chính trên toàn mẫu và không tính riêng cho so sánh giữa nam và nữ"
    return cau + (" nên so sánh này mang tính thăm dò" if tham_do else "")


def _suy_ra(n: Any, ma: str, chot: Optional[Dict[str, bool]]) -> List[str]:
    """Câu suy từ phần đã chốt cho một mục; kế hoạch phân tích không định trước phân nhóm nam, nữ ⇒ không có câu nào."""
    if chot is None or n.thiet_ke in ("sr_ma", "qualitative"):
        return []
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    if ma == "B2.4":
        gi = _SO_SANH_GI_BIEN_THE.get(SDC.ma_bien_the(n)) or _SO_SANH_GI.get(n.thiet_ke, "kết quả chính")
        loai = "một phân tích thăm dò" if chot["tham_do"] else "một phân tích phụ"
        return [f"Kế hoạch phân tích thống kê định trước {loai}: {gi} được ước lượng riêng ở nam và ở nữ",
                "Đây không phải mục tiêu chính của nghiên cứu"]
    if ma == "B2.9":
        return [c for c in (_cau_tuyen_chon(n.g1, n.meta),) if c]
    if ma == "B2.7":
        return [c for c in (_cau_co_mau(n, chot["tham_do"]),) if c]
    return {"B1.7a": ["Kết quả được trình bày riêng cho nam và cho nữ, kèm khoảng tin cậy 95% của từng nhóm"],
            "B1.7b": ["Phân tích định trước này được báo cáo dù có hay không thấy khác biệt giữa nam và nữ"],
            "B1.7c": ["Số người rút lui và mất theo dõi được báo cáo theo nhóm và theo giới tính"]}.get(ma, [])


# ─────────────────────────────────────────── đề cương nộp ───────────────────────────────────────────
def muc_con_thieu(md: str, thiet_ke: str, bien_the: Optional[str] = None) -> Optional[Dict[str, List[str]]]:
    """{mã mục: các ý thiếu} của SAGER trên `md`, đo bằng bộ chấm K17; None ⇒ chuẩn không áp dụng cho văn bản này."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415

    if CHUAN not in {c for c, _ in K.chuan_ap_dung(thiet_ke, md, bien_the)}:
        return None
    phan = K.tach_phan(md)
    kq = [K.cham_muc(m, md, phan) for m in K.danh_sach_muc(CHUAN, thiet_ke, bien_the) or []]
    return {r.ma: r.thieu for r in kq if r.trang_thai in ("thieu", "canh_bao")}


def cau_de_cuong(n: Any, van: str) -> Dict[str, List[Cau]]:
    """Câu còn thiếu theo chỗ đặt trong đề cương nộp. `n` là `sinh_de_cuong_nop_hoi_dong.Nguon`, `van` là bản dựng lượt
    đầu (chưa có câu nào của mô-đun này). SAGER không áp dụng ⇒ {}. Câu còn nguyên «PMID n»: nơi in đổi thành số thứ
    tự trích dẫn đúng lúc viết, để số Vancouver theo thứ tự đọc."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415

    thieu = muc_con_thieu(van, n.thiet_ke, K.bien_the_tu_meta(n.meta))
    if not thieu:
        return {}
    khai, chot = loi_khai(n.meta), phan_nhom_da_chot(n.sap_text)
    de_trong = not K.cho_dot_chuan(CHUAN)
    ra: Dict[str, List[Cau]] = {}
    for ma, cho, nhan, khoa in _MUC_DE_CUONG:
        if ma not in thieu:
            continue
        cau = [khai[khoa]] if khai.get(khoa) else _suy_ra(n, ma, chot)
        if ma == "B2.9":  # hai ý: tuyển cả hai giới tính, và lý do loại người mang thai (khi tiêu chuẩn loại có nêu)
            hai_gioi, co_thai = (any(y.startswith(d) for y in thieu[ma]) for d in ("tuyển", "lý do loại"))
            cau = (cau if hai_gioi else []) + ([khai["ly_do_loai_co_thai"]] if co_thai and
                                               khai.get("ly_do_loai_co_thai") else [])
        if ma == "B2.6" and khai.get("du_kien"):
            cau = [*cau, khai["du_kien"]]
        if cau or de_trong:
            ra.setdefault(cho, []).extend([(nhan, c) for c in cau] or [(nhan, "")])
    return ra


# ─────────────────────────────────────────── bản thảo ───────────────────────────────────────────
HAI = ("nam", "nữ")
#: khoá `gate_params.G7`: số người rút lui theo giới tính, {tên nhóm: {"nam": n, "nu": n}}; sổ không chia nhóm ⇒ khoá ""
KHOA_RUT_LUI = "withdrawals_by_sex"
#: hộp mất theo dõi, ngừng, rút, bỏ cuộc của sổ sơ đồ dòng người (dò cả tên hộp lẫn lý do của hộp)
_HOP_RUT_LUI = re.compile(r"mất (?:theo dõi|liên lạc|dấu)|bỏ cuộc|rút (?:lui|khỏi|đồng ý)|(?<![\w-])ngừng", re.I)


def dong_ban_thao(meta: Any, dong_sap7: Iterable[str], o_cho: Callable[[str], str]) -> Dict[str, str]:
    """{chỗ đặt: đoạn văn} của phần Giới thiệu và phần Đối tượng, từ lời khai và phần đã chốt. SAP không định trước phân
    nhóm nam, nữ mà chủ nhiệm cũng không khai ⇒ {}. Thiếu lời khai ⇒ ô `o_cho`, chỉ khi đợt chuẩn đã có hiệu lực."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    khai, chot = loi_khai(meta), phan_nhom_trong(dong_sap7)
    g1 = ((meta or {}).get("gate_params") or {}).get("G1") or {}
    khai.setdefault("tuyen_chon", _cau_tuyen_chon(g1, meta) if chot else "")
    can = {"du_kien", "khai_niem", *(("ly_do_loai_co_thai",) if _co(TC.CO_THAI, g1.get("exclusion_criteria")) else ())}
    de_trong = chot is not None and not K.cho_dot_chuan(CHUAN)

    def _doan(*khoa: str) -> str:
        cau = [khai.get(k) or (o_cho(NOI_DUNG[k]) if de_trong and k in can else "") for k in khoa]
        # lời khai viết cho đề cương: «Đề tài dự kiến…» ở bài báo là «Nghiên cứu này dự kiến…»
        return " ".join(re.sub(r"^Đề tài(?= )", "Nghiên cứu này", c.rstrip(".")) + "." for c in cau if c)

    ra = {"gioi_thieu": _doan("khac_biet_da_biet", "du_kien"),
          "doi_tuong": _doan("khai_niem", "cach_xac_dinh", "tuyen_chon", "ly_do_loai_co_thai")}
    return {k: v for k, v in ra.items() if v}


def gioi_cua(ten: Any) -> str:
    """«nam» hoặc «nữ» khi tên phân nhóm chỉ nói một giới tính; tên khác ⇒ chuỗi rỗng."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    nam, nu = (bool(re.search(m, str(ten or ""), re.IGNORECASE)) for m in (TC._NAM, TC._NU))
    return "" if nam == nu else HAI[nu]


def theo_gioi(cm: Any, ten_muc: Callable[[str, str], str]) -> Dict[str, Any]:
    """G6 đã làm gì với nam và nữ, đọc từ chỉ mục SAP (`G6_SAP_ket_qua.json`). `ten_muc(biến, mã)` đổi mã của biến ra
    nhãn («1» ⇒ «Nam»).

      {"cach": "so_sanh", "khac": bool}     có phép so sánh nam với nữ mà SAP §7 định trước;
      {"cach": "hieu_nang", "khac": bool}   một mô hình dự báo, hiệu năng đo riêng ở nam và nữ kèm chênh lệch;
      {"cach": "khong_so", "ly_do": …, "uoc_luong": …}   SAP định trước mà số liệu không cho so sánh;
      {"cach": "mo_ta", "uoc_luong": …}     SAP chỉ mô tả riêng từng giới tính.

    `uoc_luong` = {thước đo: (của nam, của nữ)}: những số cùng thước đo mà cả nam và nữ đều có.

    Không có phân nhóm theo giới tính ⇒ {}."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    cm = cm if isinstance(cm, Mapping) else {}
    kh = cm.get("phan_nhom") if isinstance(cm.get("phan_nhom"), Mapping) else {}
    alpha = (cm.get("da_so_sanh") or {}).get("alpha")
    ss = [x for x in kh.get("so_sanh") or [] if {gioi_cua(m.get("ten")) for m in x.get("muc") or []} >= set(HAI)]
    if ss:
        return {"cach": "so_sanh", "khac": any(SPN.khac_nhau(x, alpha) for x in ss)}
    rieng: Dict[str, List[Mapping[str, Any]]] = {}
    for x in cm.get("phan_tich") or []:
        if not isinstance(x, Mapping) or x.get("vai") != "nhom_con":
            continue
        for h in ((x.get("uoc_luong") or {}).get("du_bao") or {}).get("hieu_nang_theo_nhom") or []:
            ci = (h.get("hieu_c") or {}).get("ci_95")
            muc = {gioi_cua(ten_muc(str(h.get("bien")), str(m.get("muc")))) for m in h.get("nhom") or []}
            if ci and muc >= set(HAI):
                return {"cach": "hieu_nang", "khac": not ci[0] <= 0 <= ci[1]}
        if gioi := gioi_cua(SPN.ten_muc(dict(x))):
            rieng.setdefault(gioi, []).append(x)
    if not rieng:
        return {}
    tat_ca = [x for ds in rieng.values() for x in ds]
    ma = {str(x.get("id")) for x in tat_ca}
    ly_do = [k.get("ly_do") for k in kh.get("khong_so") or [] if ma & {str(i) for i in k.get("id") or []}]
    ly_do += [x.get("ly_do") or "có phân tích không chạy được" for x in tat_ca if x.get("trang_thai") != "DA_CHAY"]
    ly_do += ["chỉ có số liệu của một giới tính"] if len(rieng) < 2 else []
    ra: Dict[str, Tuple[Any, Any]] = {}
    for ket_cuc, x_nam, x_nu in _cap_nam_nu(*(rieng.get(g) or [] for g in HAI)):
        nam, nu = _uoc_luong_rieng(x_nam), _uoc_luong_rieng(x_nu)
        chung = [do for do in nam if do in nu]
        # hiệu quả, mối liên quan: chỉ nêu MỘT loại ước lượng, loại theo kế hoạch đứng trước số thô
        loai = next((nam[do][2] for do in chung if nam[do][2]), "")
        for do in chung:
            if nam[do][2] in ("", loai):
                ra[do + (f" ({ket_cuc})" if ket_cuc else "")] = (nam[do][:2], nu[do][:2])
    if ly_do:
        return {"cach": "khong_so", "ly_do": str(ly_do[0]), "uoc_luong": ra}
    return {"cach": "mo_ta", "uoc_luong": ra}


def _cap_nam_nu(nam: List[Mapping[str, Any]], nu: List[Mapping[str, Any]]) \
        -> List[Tuple[str, Mapping[str, Any], Mapping[str, Any]]]:
    """[(kết cục, phân tích của nam, phân tích của nữ)]: mỗi giới tính một phân tích thì ghép thẳng, kết cục để rỗng;
    nhiều phân tích thì ghép theo phần tên còn lại sau khi bỏ giới tính («nam — biến cố bất lợi»)."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    if len(nam) == len(nu) == 1:
        return [("", nam[0], nu[0])]

    def _ten(x: Mapping[str, Any]) -> str:
        return re.sub(rf"{TC._NAM}|{TC._NU}", "", SPN.ten_muc(dict(x)), flags=re.IGNORECASE).strip(" ,;:–—-")

    theo = {_ten(x): x for x in nu}
    return [(_ten(x), x, theo[_ten(x)]) for x in nam if _ten(x) in theo]


#: số của một phân nhóm mà hình rừng không vẽ: (tên như bài đã in, khối ở chỉ mục G6, khoá của số, khoá của khoảng tin
#: cậy 95%, hệ số đổi sang phần trăm)
_NGOAI_HINH_RUNG: Tuple[Tuple[str, str, str, str, int], ...] = (
    ("AUC", "chan_doan", "auc", "ci_95", 1),
    ("độ chệch giữa hai phép đo", "dong_thuan", "do_chech", "ci_95", 1),
    ("tỷ lệ đáp ứng", "mot_nhanh", "ty_le", "ci_95_cp", 100),
    ("hiệu tỷ lệ ghép cặp (sau − trước)", "truoc_sau", "hieu_ty_le", "ci_95", 1),
    ("hiệu trung bình ghép cặp (sau − trước)", "truoc_sau", "hieu_tb", "ci_95", 1),
    ("thay đổi mức ngay sau can thiệp", "chuoi_thoi_gian.muc", "uoc_luong", "ci_95", 1),
    ("thay đổi độ dốc sau can thiệp (mỗi khoảng đo)", "chuoi_thoi_gian.doc", "uoc_luong", "ci_95", 1),
    ("hiệu trung bình quần thể B − A", "n_cua_1", "tb", "ci_95", 1),
    ("RR gộp", "gop", "rr", "ci_95", 1),
    ("ước lượng nhân quả theo IVW (β)", "mr.ivw", "beta", "ci_95", 1),
)


def _so_mo_ta(ul: Mapping[str, Any]) -> Iterator[Tuple[str, Any, Any, int]]:
    """(tên, số, khoảng tin cậy 95%, hệ số đổi sang phần trăm) của một phân nhóm, ngoài các dòng của hình rừng. Tên bắt
    đầu bằng «tỷ lệ» thì bài in số kèm dấu phần trăm."""
    for t in ul.get("ty_le") or []:  # chỉ mục G6 đã ghi phần trăm
        yield f"tỷ lệ `{t.get('cot')}`", t.get("ty_le"), t.get("ci_95"), 1
    for ten, khoi, so, ci, nhan in _NGOAI_HINH_RUNG:
        k = reduce(lambda d, khoa: d.get(khoa) or {}, khoi.split("."), ul)
        yield ten, k.get(so), k.get(ci), nhan
    for d in (ul.get("pls_sem") or {}).get("duong_dan") or []:
        yield f"hệ số đường dẫn {str(d.get('duong_dan')).replace('->', '→')}", d.get("he_so"), d.get("ktc"), 1
    for d in (ul.get("bo_sung") or {}).get("dong") or []:
        if not d.get("phu"):
            ten, pt = str(d.get("nhan")), d.get("kieu") == "phan_tram"
            yield (f"tỷ lệ {ten}" if pt and not ten.startswith("tỷ lệ") else ten, d.get("uoc_luong"), d.get("ci_95"),
                   100 if pt else 1)


def _uoc_luong_rieng(x: Mapping[str, Any]) -> Dict[str, Tuple[Any, Any, Any]]:
    """{thước đo: (ước lượng, khoảng tin cậy 95%, loại)} của một phân nhóm đã chạy; loại rỗng là số mô tả, còn lại là
    ước lượng hiệu quả hoặc mối liên quan, lấy cùng nguồn với hình rừng. Hiệu thô ở chỉ mục không kèm khoảng tin cậy
    (khoảng đó in ở khối của chính phân nhóm)."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    ul = x.get("uoc_luong") if x.get("trang_thai") == "DA_CHAY" and isinstance(x.get("uoc_luong"), Mapping) else {}
    ra: Dict[str, Tuple[Any, Any, Any]] = {
        ten: (nhan * so, [nhan * c for c in ci], "") for ten, so, ci, nhan in _so_mo_ta(ul)
        if so is not None and ci and None not in ci}
    hang = [h for h in SPN._hang({**x, "uoc_luong": ul}) if all(map(math.isfinite, (h["uoc_luong"], *h["ci_95"])))]
    for h in sorted(hang, key=SPN._hang_uu_tien):
        # «Giai thừa 2 × 2 — hiệu ứng chính yếu tố A» ⇒ «MD hiệu ứng chính yếu tố A»; «IPTW (ATE)» giữ chữ hoa
        mh = h["mo_hinh"].split(" — ")[-1]
        ten = f"{h['thuoc_do']} {mh[:1].lower() + mh[1:] if mh[1:2].islower() else mh}"
        loai = (h["thuoc_do"], SPN._hang_uu_tien(h))  # hai yếu tố của thử nghiệm giai thừa là cùng một loại
        ra[ten + (f" ({h['cap']})" if h["cap"] and h["cap"] not in ten else "")] = (h["uoc_luong"], h["ci_95"], loai)
    if (tho := (ul.get("md_tho") or {}).get("uoc_luong")) is not None:
        ra["hiệu số trung bình thô"] = (tho, None, "thô")
    return ra


def cau_mo_ta_rieng(so: Iterable[Tuple[str, str, str]], dinh_truoc: bool = False) -> str:
    """Hai câu cuối phần phân nhóm khi không có phép so sánh: số của nam và nữ cạnh nhau, và cách đọc. `so`: (tên thước
    đo, số của nam đã định dạng, số của nữ đã định dạng); `dinh_truoc`: SAP có định trước phép so sánh mà số liệu không
    cho làm (câu nêu lý do đã đứng ngay trước)."""
    cau = "; ".join(f"{ten} là {nam} ở nam và {nu} ở nữ" for ten, nam, nu in so)
    vi = "Các" if dinh_truoc else "Kế hoạch phân tích không định trước phép so sánh giữa nam và nữ, nên các"
    return (f"Theo giới tính, {cau}. {vi} ước lượng này chỉ để mô tả, chưa đủ để kết luận có khác biệt hay "
            "không.") if cau else ""


def cau_ap_dung(tg: Mapping[str, Any]) -> str:
    """Câu Bàn luận về phạm vi áp dụng theo giới tính, suy từ điều G6 đã làm (`theo_gioi`)."""
    if tg.get("cach") == "khong_so":
        return (f"Về giới tính, không so sánh được ước lượng giữa nam và nữ vì {tg['ly_do'].rstrip('.')}, nên chưa "
                "biết kết quả có áp dụng như nhau cho nam và nữ hay không.")
    if tg.get("cach") == "mo_ta":
        return ("Về giới tính, nghiên cứu chỉ mô tả ước lượng riêng ở nam và ở nữ, không định trước phép so sánh, nên "
                "chưa kết luận được kết quả có áp dụng như nhau cho nam và nữ hay không.")
    if not tg:
        return ""
    gi = "hiệu năng của mô hình" if tg["cach"] == "hieu_nang" else "ước lượng"
    if tg["khac"]:
        return (f"Về giới tính, {gi} có thể khác nhau giữa nam và nữ, nên cần thận trọng khi áp dụng kết quả chung cho "
                "từng giới tính cho tới khi có nghiên cứu khác xác nhận.")
    return (f"Về giới tính, phép so sánh chưa cho thấy {gi} khác nhau giữa nam và nữ, nhưng điều đó không chứng minh "
            "hai nhóm như nhau, nên cần thận trọng khi áp dụng kết quả chung cho từng giới tính.")


def tong_rut_lui(nhanh: Mapping[str, Any]) -> Dict[str, int]:
    """{nhóm: số người mất theo dõi hoặc ngừng tham gia} theo sổ dòng người `nhanh` = {nhóm: các hộp}. Sổ có chia nhóm
    thì chỉ xét hộp của từng nhóm: hộp chung đứng trước khi phân bổ. Sổ không có hộp nào loại này ⇒ {}."""
    tong: Dict[str, int] = {}
    for ten, ds in nhanh.items():
        for b in ds if ten or len(nhanh) == 1 else ():
            chu = "; ".join(str(x) for x in (b.get("buoc"), *(d.get("ly_do") for d in b.get("ly_do") or [])))
            if b.get("loai") != "chinh" and _HOP_RUT_LUI.search(chu):
                tong[ten] = tong.get(ten, 0) + int(b["n"])
    return tong


def rut_lui(nhanh: Mapping[str, Any], khai: Any) -> Dict[str, Any]:
    """Số người rút lui theo giới tính của từng nhóm (B1.7c): sổ ghi 0 ở mọi nhóm ⇒ 0 nam, 0 nữ; còn lại lấy lời khai
    `KHOA_RUT_LUI`, tổng nam và nữ của từng nhóm phải bằng số của sổ (`tong_rut_lui`). Sổ không có hộp nào loại này (can
    thiệp có nhóm chứng không ngẫu nhiên: sơ đồ một trục, không chia nhóm) ⇒ nhóm và số đều theo lời khai.

    Trả {"so": {nhóm: (nam, nữ)}} · {"lech": …} khi lời khai sai dạng hoặc không khớp sổ · {"thieu": True} khi chưa
    khai."""
    tong = tong_rut_lui(nhanh)
    if tong and not any(tong.values()):
        return {"so": dict.fromkeys(tong, (0, 0))}
    if not isinstance(khai, Mapping) or not khai:
        return {"thieu": True}
    so: Dict[str, Tuple[int, int]] = {}
    for ten in tong or khai:
        d, n = khai.get(ten) if isinstance(khai.get(ten), Mapping) else {}, tong.get(ten)
        nam, nu = d.get("nam"), d.get("nu")
        if type(nam) is not int or type(nu) is not int or min(nam, nu) < 0 or n not in (None, nam + nu):
            can = "hai số người phải là số nguyên không âm" if n is None else f"trong khi sổ dòng người có {n}"
            return {"lech": f"{f'nhóm «{ten}» ' if ten else ''}khai nam {nam}, nữ {nu}{';' * (n is None)} {can}"}
        so[ten] = (nam, nu)
    return {"so": so}


def cau_rut_lui(so: Mapping[str, Tuple[int, int]], nguong: Optional[int] = None) -> str:
    """Câu Kết quả về số người rút lui theo giới tính; `so` = {tên nhóm viết trong câu: (nam, nữ)}. `nguong`: SAP cấm
    in ô dưới bấy nhiêu người. Có ô như vậy thì không nêu số nào: tổng của nhóm đã in ở sơ đồ dòng người, nên nêu số
    của một giới tính là lộ số của giới tính kia."""
    dau = "Số người mất theo dõi hoặc ngừng tham gia theo giới tính"
    if not any(sum(c) for c in so.values()):
        return f"{dau}: 0 người nam và 0 người nữ."
    if nguong and any(0 < v < nguong for c in so.values() for v in c):
        return f"{dau} không nêu ở đây vì có ô dưới {nguong} người (quy tắc công bố của kế hoạch phân tích)."
    ve = [f"{f'{ten} có ' if ten else ''}{nam} người nam và {nu} người nữ" for ten, (nam, nu) in so.items()]
    return f"{dau}: {', '.join(ve)}."
