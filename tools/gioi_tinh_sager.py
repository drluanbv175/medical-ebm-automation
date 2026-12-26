#!/usr/bin/env python3
"""Câu về giới tính theo SAGER 2016 cho đề cương nộp và bản thảo — 26/12/2026.

K17, K18 chấm SAGER 2016 (Heidari 2016, PMID 29451543) khi đề tài tự nêu phân tích theo giới tính. Mô-đun này là nơi DUY
NHẤT soạn các câu mà chuẩn đòi, từ hai nguồn:

  · SUY TỪ PHẦN ĐÃ CHỐT: kế hoạch phân tích §7 đã định trước phân nhóm nam, nữ ⇒ mục tiêu, tiêu chuẩn chọn, cỡ mẫu và
    cách trình bày kết quả nói đúng điều đó. Kế hoạch không định trước thì không câu nào được suy ra: SAGER không khuyến
    khích phân tích theo giới tính khi thiết kế không đủ để kết luận, nên máy không mở thêm phân tích;
  · LỜI KHAI của chủ nhiệm ở `study_meta.json → gate_params.G1.gioi_tinh` (`NOI_DUNG`): khái niệm đang dùng, cách xác
    định, điều nghiên cứu trước đã thấy (kèm PMID), vấn đề đạo đức, ý nghĩa khi áp dụng.

Mục nào văn bản đã có thì không viết thêm: đo bằng chính bộ chấm của K17 (`K.cham_muc`). Thiếu lời khai thì để ô trống
cho chủ nhiệm điền, và chỉ khi đợt chuẩn đã có hiệu lực. Mỗi ý một câu riêng để người đọc và máy đều chỉ ra được câu
nào thiếu. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple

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
    "ham_y": "ý nghĩa của giới tính đối với việc áp dụng kết quả",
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
_SO_SANH_GI_BIEN_THE = {"quasi_experimental": "hiệu quả của can thiệp", "method_agreement": "mức đồng thuận giữa hai "
                                                                                           "phép đo"}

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


def phan_nhom_da_chot(sap_text: str) -> Optional[Dict[str, bool]]:
    """Kế hoạch phân tích §7 có định trước phân nhóm theo giới tính không: None ⇒ không; có ⇒ {tham_do: …}."""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415 — nạp trễ: mô-đun đó gọi lại tệp này
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    dong = SDC.muc_sap(sap_text or "").get(7, [])
    nhom = [nd for nh, nd in dong if re.search(r"nhóm nhỏ|phân nhóm", nh or "", re.I)
            and not re.match(r"\W*không\b", nd, re.I)]
    if not _co(TC.HAI_GIOI, nhom):
        return None
    return {"tham_do": _co(r"thăm dò|exploratory", [f"{nh} {nd}" for nh, nd in dong])}


def _hoi_cuu(meta: Any) -> bool:
    g2 = ((meta or {}).get("gate_params") or {}).get("G2") or {}
    return str(g2.get("recruitment_mode") or "").strip().upper() == "RETROSPECTIVE_SECONDARY_DATA"


def _cau_tuyen_chon(n: Any) -> str:
    """«Tuyển cả nam và nữ» suy từ phân nhóm đã chốt; quần thể hay tiêu chuẩn đã nói gì về nam, nữ (ngoài người mang
    thai) thì để chủ nhiệm viết."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    noi = [s for k in ("population", "inclusion_criteria", "exclusion_criteria") for s in _chuoi(n.g1.get(k))
           if not re.search(TC.CO_THAI, s, re.I)]
    if _co(f"{TC._NAM}|{TC._NU}", noi):
        return ""
    return "Nghiên cứu chọn hồ sơ của cả nam và nữ" if _hoi_cuu(n.meta) else "Nghiên cứu tuyển cả nam và nữ"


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
        return [c for c in (_cau_tuyen_chon(n),) if c]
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
    kq = [K.cham_muc(m, md, phan) for m in K.danh_sach_muc(CHUAN, thiet_ke) or []]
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
