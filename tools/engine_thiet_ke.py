# -*- coding: utf-8 -*-
"""Engine «hướng hoàn thiện» ở khâu THIẾT KẾ (YC-17): SMART Validator · Objective Alignment Score · CONSORT Engine.

VÌ SAO (10/12/2026, bác sĩ: «Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng…»). Sổ
`config/yeu_cau_hoan_thien.json` ghi ba engine này ở trạng thái MỘT PHẦN:
- SMART Validator: G1 chỉ kiểm CÓ mục tiêu và kết cục chính đủ bốn thành phần, chưa chấm TỪNG mục tiêu theo S-M-A-R-T.
- Objective Alignment Score: `ma_tran_muc_tieu_bien.kiem` trả ĐẠT/CHƯA ĐẠT + lỗi, chưa có ĐIỂM khớp theo mục tiêu.
- CONSORT Engine: đề cương RCT chấm theo SPIRIT 2025 (đúng chuẩn đề cương); CONSORT 2025 chỉ áp ở bản thảo — chưa có
  phép kiểm đề cương đã LÊN KẾ HOẠCH đủ những gì CONSORT 2025 sẽ đòi báo cáo ở phần Phương pháp.

Ranh giới (giữ nguyên thẩm quyền): CHỈ ĐỌC, tư vấn — không mở/chặn cổng, không ghi `study_meta`, không viết lại mục
tiêu của bác sĩ. Mỗi ô có căn cứ in ra; ô không đo được ⇒ `chua_do` (⚪), KHÔNG BAO GIỜ tính là đạt. Quy tắc tất định,
dựa trên dữ liệu đã chốt của đề tài (G1 · ma trận mục tiêu–biến · bộ biến REDCap · báo cáo G3 · SAP) — không gọi mạng.

Căn cứ phương pháp:
- SMART: Doran GT. «There's a S.M.A.R.T. way to write management's goals and objectives». Manage Rev 1981;70(11):35–6
  (nguồn gốc khái niệm; không có PMID). Năm chiều cụ thể–đo được–khả thi–liên quan–có thời hạn được hiện thực hoá
  bằng phép đo trên hồ sơ đề tài như mô tả ở từng hàm — đây là quy tắc vận hành của hệ, không phải thang đã kiểm định.
- CONSORT 2025: Hopewell S et al. PLoS Med 2025;22(4):e1004587 (PMID 40228477) — bảng mục lấy từ kho nguyên văn
  `chuan_bao_cao_items.CONSORT_2025_ITEMS` và tiêu chí `tieu_chi_ban_thao._muc_consort` (cùng nguồn với K18).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

try:  # stdout UTF-8 trên Windows
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, ValueError):
    pass

BASE = Path(__file__).resolve().parent.parent
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import khung_de_tai as KD  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402

DAT, CHUA_DAT, CHUA_DO, KHONG_AP_DUNG = "DAT", "CHUA_DAT", "CHUA_DO", "KHONG_AP_DUNG"
O_DAT, O_CHUA_DAT, O_CHUA_DO = "dat", "chua_dat", "chua_do"
CHIEU_SMART = ("S", "M", "A", "R", "T")
MA_THOAT = {DAT: 0, KHONG_AP_DUNG: 0, CHUA_DAT: 1, CHUA_DO: 2}

#: Động từ hành động cụ thể (đầu mục tiêu, sau nhãn «MTn:»). Động từ mơ hồ bị bắt riêng để báo lý do rõ.
DONG_TU_CU_THE = re.compile(
    r"^(mô tả|xác định|ước (tính|lượng)|so sánh|đánh giá|phân tích|khảo sát|kiểm định|xây dựng|phát triển|thẩm định|"
    r"đo lường|nhận diện|tổng hợp|describe|estimate|determine|compare|assess|evaluate|analy[sz]e|identify|develop|"
    r"validate|measure|quantify|synthes[iz]e)\b", re.IGNORECASE)
DONG_TU_MO_HO = re.compile(r"^(tìm hiểu|nghiên cứu về|biết|nắm được|understand|know|learn|explore about)\b",
                           re.IGNORECASE)
#: Tham chiếu ngược tới quần thể / thời gian của mục tiêu trước — hợp lệ cho S (ai) và T (khi nào).
THAM_CHIEU_QUAN_THE = re.compile(r"cùng (quần thể|đối tượng|nhóm|mẫu)|quần thể (trên|này|nói trên)|same (population|"
                                 r"cohort|sample)", re.IGNORECASE)
THAM_CHIEU_THOI_GIAN = re.compile(r"cùng (quần thể|thời gian|giai đoạn|cửa sổ|thời kỳ|mẫu)|same (period|population|"
                                  r"cohort|sample)", re.IGNORECASE)
MOC_THOI_GIAN = re.compile(
    r"\b(19|20)\d{2}\b|\btháng\b|\bgiai đoạn\b|thời (gian|điểm) (theo dõi|đo)|\b(sau|trong|tại) \d+\s*(ngày|tuần|tháng|"
    r"năm)|\btừ\b[^.;]{0,60}\bđến\b|\btuần (thứ )?\d+|\bngày (thứ )?\d+|\bweeks?\b|\bmonths?\b|\byears?\b",
    re.IGNORECASE)
#: Từ chung không mang thông tin phân biệt khi so trùng giữa mục tiêu và quần thể / câu hỏi nghiên cứu.
TU_CHUNG = frozenset(
    "người bệnh nhân các của và có được tại năm trong với cho những một số theo đã đang này đó từ đến là ở về như khi "
    "nghiên cứu mục tiêu tỷ lệ yếu tố liên quan điều trị mô tả phân tích đánh giá xác định thực trạng the of and in "
    "for with to a an on at by patients study".split())
VAI_TRO_NOI_DUNG = frozenset({"ket_cuc_chinh", "ket_cuc_phu", "mo_ta", "phoi_nhiem", "yeu_to", "ton_hai"})


def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or "")).strip()


def _bo_nhan(muc_tieu: str) -> str:
    """Bỏ nhãn «MTn:» / «MTn (mô tả):» / «Mục tiêu n:» đầu câu."""
    return re.sub(r"^\s*(MT|mục tiêu)\s*\d+\s*(\([^)]{0,40}\))?\s*[:.–—-]?\s*", "", _nfc(muc_tieu),
                  flags=re.IGNORECASE)


def _tu(s: Any) -> set:
    """Tập từ nội dung (chữ thường, ≥ 2 ký tự, bỏ từ chung)."""
    return {t for t in re.findall(r"\w+", _nfc(s).casefold()) if len(t) >= 2 and not t.isdigit() and t not in TU_CHUNG}


def _o(ket: str, can_cu: str) -> Dict[str, str]:
    return {"ket": ket, "can_cu": can_cu}


def _gp(meta: Mapping[str, Any], cong: str) -> Mapping[str, Any]:
    g = (meta.get("gate_params") or {}).get(cong) if isinstance(meta, Mapping) else None
    return g if isinstance(g, Mapping) else {}


def _so_muc_tieu(gia_tri: Any) -> Optional[int]:
    m = re.search(r"\d+", str(gia_tri or ""))
    return int(m.group()) if m else None


def _dong_theo_muc_tieu(dong: Sequence[Mapping[str, str]]) -> Dict[int, List[Mapping[str, str]]]:
    ra: Dict[int, List[Mapping[str, str]]] = {}
    for r in dong:
        so = _so_muc_tieu(r.get("muc_tieu"))
        if so is not None:
            ra.setdefault(so, []).append(r)
    return ra


def _doc_g3(out_dir: Path) -> Optional[Dict[str, Any]]:
    try:
        d = json.loads((Path(out_dir) / "G3_QUALITY_REPORT.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return d if isinstance(d, dict) else None


def _ket_tong(cac_ket: Sequence[str]) -> str:
    if not cac_ket:
        return CHUA_DO
    if any(k in (CHUA_DAT, O_CHUA_DAT) for k in cac_ket):
        return CHUA_DAT
    if any(k in (CHUA_DO, O_CHUA_DO) for k in cac_ket):
        return CHUA_DO
    return DAT


# ═══════════════════════════════════════════ SMART Validator ═══════════════════════════════════════════════════════
def _chieu_s(van: str, tu_quan_the: set) -> Dict[str, str]:
    if DONG_TU_MO_HO.search(van):
        return _o(O_CHUA_DAT, "động từ mơ hồ ở đầu mục tiêu — dùng động từ đo được (mô tả, ước tính, so sánh…)")
    if not DONG_TU_CU_THE.search(van):
        return _o(O_CHUA_DAT, "mục tiêu không mở đầu bằng động từ hành động cụ thể (mô tả, ước tính, so sánh, "
                              "xác định…)")
    if THAM_CHIEU_QUAN_THE.search(van):
        return _o(O_DAT, "động từ cụ thể + tham chiếu «cùng quần thể» của mục tiêu trước")
    if not tu_quan_the:
        return _o(O_CHUA_DO, "G1 chưa có population/setting để đối chiếu đối tượng của mục tiêu")
    chung = _tu(van) & tu_quan_the
    if len(chung) >= 2:
        return _o(O_DAT, "động từ cụ thể + nêu đối tượng/bối cảnh (trùng: " + ", ".join(sorted(chung)[:5]) + ")")
    return _o(O_CHUA_DAT, "mục tiêu không nêu đối tượng/bối cảnh (không trùng population/setting của G1, không có "
                          "«cùng quần thể»)")


def _co_bien(ten: str, bo_bien: Mapping[str, Any], phai_sinh: Mapping[str, Any]) -> bool:
    """Biến có trong bộ biến REDCap HOẶC sổ biến phái sinh (cùng luật `ma_tran_muc_tieu_bien` — kể cả tên mẫu «_k»)."""
    return MT._co_bien_nguon(str(ten or "").strip(), bo_bien, phai_sinh)


def _chieu_m(dong: Optional[List[Mapping[str, str]]], bo_bien: Optional[Mapping[str, Any]],
             phai_sinh: Mapping[str, Any]) -> Dict[str, str]:
    if dong is None:
        return _o(O_CHUA_DO, f"chưa có {MT.TEP_MA_TRAN} — chưa nối mục tiêu với biến đo")
    if not dong:
        return _o(O_CHUA_DAT, "ma trận không có dòng nào cho mục tiêu này — chưa có biến đo")
    noi_dung = [r for r in dong if str(r.get("vai_tro") or "").strip() in VAI_TRO_NOI_DUNG]
    if not noi_dung:
        return _o(O_CHUA_DAT, "mục tiêu chỉ có biến phụ trợ, không có biến kết cục/mô tả/phơi nhiễm để đo")
    thieu_cc = [str(r.get("bien")) for r in noi_dung if not str(r.get("cong_cu") or "").strip()]
    if thieu_cc:
        return _o(O_CHUA_DAT, "biến chưa có công cụ đo: " + ", ".join(thieu_cc[:5]))
    if bo_bien is None:
        return _o(O_CHUA_DO, f"chưa có {MT.TEP_BO_BIEN} — chưa kiểm được biến có trong bộ biến")
    vang = [str(r.get("bien")) for r in noi_dung if not _co_bien(r.get("bien"), bo_bien, phai_sinh)]
    if vang:
        return _o(O_CHUA_DAT, "biến không có trong bộ biến REDCap hay sổ biến phái sinh: " + ", ".join(vang[:5]))
    return _o(O_DAT, f"{len(noi_dung)} biến nội dung có công cụ đo và có trong bộ biến/sổ phái sinh")


def _chieu_a(g3: Optional[Mapping[str, Any]], meta: Mapping[str, Any], la_chinh: bool) -> Dict[str, str]:
    if g3 is None:
        return _o(O_CHUA_DO, "chưa có G3_QUALITY_REPORT.json — chưa có cỡ mẫu để xét khả thi")
    st = str(g3.get("status") or "")
    if not st.startswith("PASS_G3"):
        return _o(O_CHUA_DAT, f"G3 chưa đạt (status={st or 'trống'}) — cỡ mẫu/giả định chưa xác nhận")
    g3p, g1p = _gp(meta, "G3"), _gp(meta, "G1")
    if g3p.get("recruitment_feasibility_confirmed") is not True:
        return _o(O_CHUA_DAT, "G3.recruitment_feasibility_confirmed chưa xác nhận khả năng tuyển đủ cỡ mẫu")
    if g1p.get("feasibility_confirmed") is not True:
        return _o(O_CHUA_DAT, "G1.feasibility_confirmed chưa xác nhận khả thi triển khai")
    if la_chinh and not str(g3p.get("powered_for_outcome") or "").strip():
        return _o(O_CHUA_DAT, "mục tiêu chính: G3 chưa ghi kết cục được tính cỡ mẫu (powered_for_outcome)")
    return _o(O_DAT, f"G3 {st}; tuyển mẫu và triển khai đã xác nhận khả thi")


def _chieu_r(van: str, la_chinh: bool, tu_cau_hoi: set) -> Dict[str, str]:
    if la_chinh:
        return _o(O_DAT, "mục tiêu mang kết cục chính (dòng ket_cuc_chinh của ma trận)")
    if not tu_cau_hoi:
        return _o(O_CHUA_DO, "chưa có câu hỏi nghiên cứu (G1/G0) để đối chiếu")
    chung = _tu(van) & tu_cau_hoi
    if len(chung) >= 2:
        return _o(O_DAT, "trả lời một phần câu hỏi nghiên cứu (trùng: " + ", ".join(sorted(chung)[:5]) + ")")
    return _o(O_CHUA_DAT, "mục tiêu không nối được với câu hỏi nghiên cứu (không trùng khái niệm)")


def _chieu_t(van: str, truoc_dat_t: bool, co_thoi_gian_de_tai: bool) -> Dict[str, str]:
    m = MOC_THOI_GIAN.search(van)
    if m:
        return _o(O_DAT, f"có mốc thời gian «{m.group().strip()}»")
    if THAM_CHIEU_THOI_GIAN.search(van) and truoc_dat_t:
        return _o(O_DAT, "kế thừa mốc thời gian của mục tiêu trước («cùng quần thể/giai đoạn»)")
    ghi = " (đề cương có study_period — nêu mốc trong câu mục tiêu)" if co_thoi_gian_de_tai else ""
    return _o(O_CHUA_DAT, "mục tiêu không nêu mốc thời gian" + ghi)


def cham_smart(meta: Mapping[str, Any], out_dir: Path) -> Dict[str, Any]:
    """Chấm TỪNG mục tiêu G1 theo S-M-A-R-T. Trả {ket, muc_tieu: [{so, van, chieu: {S..T: {ket, can_cu}}, diem,
    ket}], tom_tat}. Không có mục tiêu ⇒ CHUA_DO."""
    out_dir = Path(out_dir)
    ds = MT.muc_tieu_g1(meta)
    if not ds:
        return {"ket": CHUA_DO, "muc_tieu": [], "tom_tat": "G1 chưa có mục tiêu đã chốt (objectives)"}
    dong, loi = MT.doc_ma_tran(out_dir)
    theo_mt = _dong_theo_muc_tieu(dong) if dong is not None and not loi else None
    bo_bien, loi_bb = MT.doc_bo_bien(out_dir)
    if loi_bb:
        bo_bien = None
    phai_sinh = MT.doc_phai_sinh(out_dir)
    g1 = _gp(meta, "G1")
    tu_quan_the = _tu(KD.gia_tri(meta, "population")[0]) | _tu(g1.get("setting"))
    tu_cau_hoi = _tu(KD.gia_tri(meta, "research_question")[0])
    g3 = _doc_g3(out_dir)
    co_tg = bool(str(g1.get("study_period") or "").strip())
    ra: List[Dict[str, Any]] = []
    truoc_dat_t = False
    for i, mt in enumerate(ds, 1):
        van = _bo_nhan(mt)
        dong_mt = None if theo_mt is None else theo_mt.get(i, [])
        la_chinh = bool(dong_mt) and any(str(r.get("vai_tro") or "").strip() == "ket_cuc_chinh" for r in dong_mt)
        chieu = {
            "S": _chieu_s(van, tu_quan_the),
            "M": _chieu_m(dong_mt, bo_bien, phai_sinh),
            "A": _chieu_a(g3, meta, la_chinh),
            "R": _chieu_r(van, la_chinh, tu_cau_hoi),
            "T": _chieu_t(van, truoc_dat_t, co_tg),
        }
        truoc_dat_t = chieu["T"]["ket"] == O_DAT
        diem = sum(1 for c in chieu.values() if c["ket"] == O_DAT)
        ra.append({"so": i, "van": mt, "chieu": chieu, "diem": diem,
                   "ket": _ket_tong([c["ket"] for c in chieu.values()])})
    ket = _ket_tong([x["ket"] for x in ra])
    tom = f"{sum(1 for x in ra if x['ket'] == DAT)}/{len(ra)} mục tiêu đạt đủ S-M-A-R-T; " + " · ".join(
        f"MT{x['so']} {x['diem']}/5" for x in ra)
    return {"ket": ket, "muc_tieu": ra, "tom_tat": tom}


# ═══════════════════════════════════════ Objective Alignment Score ═════════════════════════════════════════════════
LIEN_KET = (
    ("co_dong", "mục tiêu có dòng trong ma trận mục tiêu–biến"),
    ("bien_trong_bo", "mọi biến của mục tiêu có trong bộ biến REDCap hoặc sổ biến phái sinh"),
    ("nguon_du_lieu", "mọi dòng có nguồn dữ liệu / câu hỏi (cột cau_hoi)"),
    ("cong_cu", "mọi dòng có công cụ đo (cột cong_cu)"),
    ("muc_sap", "mọi dòng trỏ tới mục SAP (cột phan_tich_sap)"),
    ("sap_goi_ten", "SAP gọi tên mục tiêu (MTn / mục tiêu n)"),
)


def _sap_cua(out_dir: Path, study: str) -> Optional[str]:
    p = Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md"
    try:
        return _nfc(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None


def diem_khop_muc_tieu(out_dir: Path, study: str, meta: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Điểm khớp mục tiêu → biến → bộ biến → SAP (0–100) cho từng mục tiêu và cả đề tài. Điểm chỉ tính trên liên kết
    ĐO ĐƯỢC; `phu` = tỷ lệ liên kết đo được. ĐẠT chỉ khi mọi liên kết đo được và đạt (100 điểm, phủ 100%)."""
    out_dir = Path(out_dir)
    meta = dict(meta) if meta is not None else MT.doc_meta(out_dir)
    ds = MT.muc_tieu_g1(meta)
    if not ds:
        return {"ket": CHUA_DO, "diem": None, "phu": 0.0, "muc_tieu": [], "tom_tat": "G1 chưa có mục tiêu"}
    dong, loi = MT.doc_ma_tran(out_dir)
    if loi:
        return {"ket": CHUA_DAT, "diem": None, "phu": 0.0, "muc_tieu": [], "tom_tat": "; ".join(loi)}
    if dong is None:
        return {"ket": CHUA_DO, "diem": None, "phu": 0.0, "muc_tieu": [],
                "tom_tat": f"chưa có {MT.TEP_MA_TRAN} — chưa đo được khớp mục tiêu"}
    theo_mt = _dong_theo_muc_tieu(dong)
    bo_bien, loi_bb = MT.doc_bo_bien(out_dir)
    if loi_bb:
        bo_bien = None
    phai_sinh = MT.doc_phai_sinh(out_dir)
    sap = _sap_cua(out_dir, study)
    ra: List[Dict[str, Any]] = []
    for i, mt in enumerate(ds, 1):
        d = theo_mt.get(i, [])
        lk: Dict[str, Dict[str, str]] = {}
        lk["co_dong"] = _o(O_DAT, f"{len(d)} dòng") if d else _o(O_CHUA_DAT, "không có dòng nào")
        if not d:
            for ma, _ten in LIEN_KET[1:5]:
                lk[ma] = _o(O_CHUA_DAT, "không có dòng để nối")
        else:
            if bo_bien is None:
                lk["bien_trong_bo"] = _o(O_CHUA_DO, f"chưa có {MT.TEP_BO_BIEN}")
            else:
                vang = [str(r.get("bien")) for r in d if not _co_bien(r.get("bien"), bo_bien, phai_sinh)]
                lk["bien_trong_bo"] = (_o(O_CHUA_DAT, "thiếu trong bộ biến/sổ phái sinh: " + ", ".join(vang[:5]))
                                       if vang else _o(O_DAT, f"{len(d)}/{len(d)} biến có trong bộ biến/sổ phái sinh"))
            for ma, cot in (("nguon_du_lieu", "cau_hoi"), ("cong_cu", "cong_cu"), ("muc_sap", "phan_tich_sap")):
                trong = [str(r.get("bien")) for r in d if not str(r.get(cot) or "").strip()]
                lk[ma] = (_o(O_CHUA_DAT, f"cột {cot} trống ở: " + ", ".join(trong[:5])) if trong
                          else _o(O_DAT, f"{len(d)}/{len(d)} dòng có {cot}"))
        if sap is None:
            lk["sap_goi_ten"] = _o(O_CHUA_DO, f"chưa có G4_A5_SAP_FINAL_{study}.md")
        elif re.search(rf"\b(MT\s*{i}|mục tiêu\s*{i})\b", sap, re.IGNORECASE):
            lk["sap_goi_ten"] = _o(O_DAT, f"SAP nhắc MT{i}")
        else:
            lk["sap_goi_ten"] = _o(O_CHUA_DAT, f"SAP không gọi tên MT{i}")
        do = [v for v in lk.values() if v["ket"] != O_CHUA_DO]
        diem = round(100 * sum(1 for v in do if v["ket"] == O_DAT) / len(do), 1) if do else None
        ra.append({"so": i, "van": mt, "lien_ket": lk, "diem": diem, "phu": round(len(do) / len(LIEN_KET), 3),
                   "ket": _ket_tong([v["ket"] for v in lk.values()])})
    co_diem = [x["diem"] for x in ra if x["diem"] is not None]
    diem = round(sum(co_diem) / len(co_diem), 1) if co_diem else None
    phu = round(sum(x["phu"] for x in ra) / len(ra), 3)
    ket = _ket_tong([x["ket"] for x in ra])
    tom = (f"điểm khớp {diem if diem is not None else '—'}/100 trên phần đo được (phủ {round(phu * 100)}%); "
           + " · ".join(f"MT{x['so']} {x['diem'] if x['diem'] is not None else '—'}" for x in ra))
    return {"ket": ket, "diem": diem, "phu": phu, "muc_tieu": ra, "tom_tat": tom}


# ═════════════════════════════════════ CONSORT Engine (đề cương RCT) ═══════════════════════════════════════════════
#: Chương bản thảo KHÔNG có ở đề cương (số liệu, bàn luận, tóm tắt kết quả) — mục chỉ thuộc các chương này là việc của
#: bản thảo (K18), không đòi ở đề cương.
CHUONG_CHI_BAN_THAO = frozenset({"ket_qua", "ban_luan", "tom_tat", "tieu_de"})


def kiem_consort_de_cuong(md: str, thiet_ke: str, bien_the: Optional[str] = None) -> Dict[str, Any]:
    """Đề cương RCT đã LÊN KẾ HOẠCH đủ nội dung Phương pháp mà CONSORT 2025 sẽ đòi báo cáo chưa (kể cả phần mở rộng
    cụm/không kém hơn qua `bien_the`). Mục chỉ thuộc chương kết quả/bàn luận/tóm tắt/tiêu đề ⇒ `chi_ban_thao`. Thiết
    kế không phải RCT ⇒ KHONG_AP_DUNG. Yếu tố số liệu bị bỏ qua (đề cương chưa có số liệu)."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415 — nạp trễ: mô-đun nặng
    import skill_standards as S  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    if (S.canonical_design_code(thiet_ke) or "") != "rct":
        return {"ket": KHONG_AP_DUNG, "muc": [], "tom_tat": f"thiết kế «{thiet_ke}» không phải RCT — CONSORT không áp"}
    md = unicodedata.normalize("NFC", md or "")
    van = K.van_thiet_ke_de_tai(md)
    if not van.strip():
        return {"ket": CHUA_DO, "muc": [], "tom_tat": "đề cương không có phần thiết kế/phương pháp để đối chiếu"}
    khoi = [K.Phan(tieu_de="⟦phuong_phap⟧", dong_dau=1, van=van)]
    cac_phan = K.tach_phan(md)
    ra: List[Dict[str, Any]] = []
    for m in TB._muc_consort(bien_the):
        phan = set(m.phan)
        if not phan - CHUONG_CHI_BAN_THAO:
            ra.append({"ma": m.ma, "chu_de": m.chu_de, "ket": "chi_ban_thao", "thieu": [],
                       "can_cu": "mục thuộc chương " + "/".join(sorted(phan)) + " — chấm ở bản thảo (K18)"})
            continue
        kq = K.cham_muc(m, md, cac_phan, khoi_fn=lambda _p, _k=khoi: _k, co_so_lieu=False)
        ket = {"dat": O_DAT, "khong_ap_dung": "khong_ap_dung", "thieu": O_CHUA_DAT}.get(kq.trang_thai, O_CHUA_DO)
        ra.append({"ma": m.ma, "chu_de": m.chu_de, "ket": ket, "thieu": list(kq.thieu),
                   "can_cu": "; ".join(kq.bang_chung[:2]) or (kq.ly_do or "")})
    cham = [x for x in ra if x["ket"] in (O_DAT, O_CHUA_DAT, O_CHUA_DO)]
    ket = _ket_tong([x["ket"] for x in cham])
    tom = (f"CONSORT 2025 (Phương pháp) trên đề cương: {sum(1 for x in cham if x['ket'] == O_DAT)}/{len(cham)} mục "
           f"đã lên kế hoạch; {sum(1 for x in ra if x['ket'] == 'chi_ban_thao')} mục chỉ chấm ở bản thảo")
    return {"ket": ket, "muc": ra, "tom_tat": tom, "bien_the": bien_the or ""}


def _tep_de_cuong(out_dir: Path, study: str) -> Optional[Path]:
    for ten in (f"DE_CUONG_NOP_HOI_DONG_{study}.md", f"G1_A2_PROTOCOL_DESIGN_{study}.md"):
        p = Path(out_dir) / ten
        if p.is_file():
            return p
    return None


# ═══════════════════════════════════════════════════ CLI ═══════════════════════════════════════════════════════════
def _in(kq: Dict[str, Any], tieu_de: str) -> None:
    dau = {DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪", KHONG_AP_DUNG: "—"}.get(kq["ket"], "?")
    print(f"{dau} {tieu_de}: {kq['ket']} — {kq['tom_tat']}")
    for x in kq.get("muc_tieu") or []:
        ds = x.get("chieu") or x.get("lien_ket") or {}
        for ma, o in ds.items():
            if o["ket"] != O_DAT:
                print(f"   MT{x['so']} {ma}: {o['ket']} — {o['can_cu']}")
    for x in kq.get("muc") or []:
        if x["ket"] in (O_CHUA_DAT, O_CHUA_DO):
            print(f"   CONSORT {x['ma']} {x['chu_de']}: {x['ket']}" + (f" — thiếu {', '.join(x['thieu'])}"
                                                                         if x["thieu"] else ""))
    print("Cần bác sĩ kiểm chứng.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Engine khâu thiết kế: SMART · điểm khớp mục tiêu · CONSORT đề cương")
    ap.add_argument("engine", choices=("smart", "khop", "consort"))
    ap.add_argument("--study", required=True)
    ap.add_argument("--exports", default=str(BASE / "exports"))
    ap.add_argument("--tep", help="đề cương .md (consort; mặc định DE_CUONG_NOP_HOI_DONG_/G1_A2_PROTOCOL_DESIGN_)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out_dir = Path(a.exports) / a.study
    if not out_dir.is_dir():
        print(f"Không có thư mục đề tài: {out_dir.as_posix()}", file=sys.stderr)
        return 3
    meta = MT.doc_meta(out_dir)
    if a.engine == "smart":
        kq, td = cham_smart(meta, out_dir), "SMART"
    elif a.engine == "khop":
        kq, td = diem_khop_muc_tieu(out_dir, a.study, meta), "Điểm khớp mục tiêu"
    else:
        import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415

        tep = Path(a.tep) if a.tep else _tep_de_cuong(out_dir, a.study)
        if tep is None or not tep.is_file():
            kq = {"ket": CHUA_DO, "muc": [], "tom_tat": "không tìm thấy tệp đề cương .md"}
        else:
            kq = kiem_consort_de_cuong(tep.read_text(encoding="utf-8"), str(_gp(meta, "G1").get("design") or ""),
                                       K.bien_the_tu_meta(meta) or None)
        td = "CONSORT 2025 trên đề cương"
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        _in(kq, td)
    return MA_THOAT.get(kq["ket"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
