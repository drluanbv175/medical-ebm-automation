# -*- coding: utf-8 -*-
"""Engine «hướng hoàn thiện» ở khâu CÂU HỎI (YC-17): PICO Engine · PECO Engine · Auto Question Refinement.

VÌ SAO (10/12/2026, bác sĩ: «Hoàn thiện hệ thống nghiên cứu với các vấn đề còn lại sau khi khóa các cổng…»). Sổ
`config/yeu_cau_hoan_thien.json` ghi:
- PICO Engine MỘT PHẦN: máy KIỂM đủ thành phần và truy vấn phủ khái niệm, chưa có engine CẤU TRÚC câu hỏi (tách thành
  phần theo đúng khung, đối chiếu câu hỏi nghiên cứu có nhắc từng thành phần) và chưa tách được PICO từ một vấn đề.
- PECO Engine MỘT PHẦN: PECO dùng chung trường «intervention» với PICO — chưa có phép kiểm riêng cho phơi nhiễm.
- Auto Question Refinement CHƯA CÓ: hệ cố ý không viết lại câu hỏi của bác sĩ.

Ranh giới (giữ nguyên quyết định cũ): engine CHỈ ĐỌC và ĐỀ XUẤT. Không ghi `gate_params`, không viết lại câu hỏi —
mỗi đề xuất gọt kèm căn cứ để bác sĩ tự quyết và tự viết. Bản tách PICO từ vấn đề là BẢN NHÁP, không tự điền vào hồ
sơ. Ô không đo được ⇒ `chua_do` (⚪), không bao giờ tính là đạt.

Căn cứ: khung câu hỏi dùng đúng bảng `g0_quality_gate.KHUNG_CAU_HOI` (PICO/PECO; PCC — JBI Manual 2024 §10.2.3,
doi:10.46658/JBIMES-24-01; SPIDER — Cooke 2012, PMID 22829486). Khung PECO cho câu hỏi phơi nhiễm: Morgan RL et al.
Environ Int 2018;121(Pt 1):1027–31 (PMID 30166065, doi:10.1016/j.envint.2018.07.015). Báo cáo phơi nhiễm, nguồn đo,
nhiễu và trình tự thời gian theo STROBE (von Elm E et al. PLoS Med 2007;4(10):e296, PMID 17941714 — mục 7, 8, 12).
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

import g0_quality_gate as G0Q  # noqa: E402
import khung_de_tai as KD  # noqa: E402
import ma_tran_muc_tieu_bien as MT  # noqa: E402
import skill_standards as S  # noqa: E402

DAT, CHUA_DAT, CHUA_DO, KHONG_AP_DUNG = "DAT", "CHUA_DAT", "CHUA_DO", "KHONG_AP_DUNG"
O_DAT, O_CHUA_DAT, O_CHUA_DO = "dat", "chua_dat", "chua_do"
MA_THOAT = {DAT: 0, KHONG_AP_DUNG: 0, CHUA_DAT: 1, CHUA_DO: 2}

#: Khung gợi ý theo loại câu hỏi đã chuẩn hoá (`skill_standards.chuan_hoa_question_type`).
KHUNG_THEO_LOAI = {"treatment": "pico", "screening": "pico", "diagnosis": "pico", "economic": "pico",
                   "harm": "peco", "prognosis": "peco", "qualitative": "spider"}
#: Thiết kế tổng quan phạm vi ⇒ PCC (JBI Manual 2024 §10.2.3).
THIET_KE_PCC = frozenset({"scoping_review"})
TU_CHUNG = frozenset(
    "người bệnh nhân các của và có được tại năm trong với cho những một số theo đã đang này đó từ đến là ở về như khi "
    "nghiên cứu mục tiêu tỷ lệ yếu tố liên quan điều trị không bao nhiêu nào gì the of and in for with to a an on at "
    "by is are does do patients study".split())
TUOI = re.compile(r"\d+\s*tuổi|≥\s*\d+|\btrên \d+|\btừ (đủ )?\d+|người lớn|người cao tuổi|trẻ em|sơ sinh|\badults?\b|"
                  r"\baged?\b|\bchildren\b|\belderly\b|\bolder\b", re.IGNORECASE)
BOI_CANH = re.compile(r"\btại\b|ngoại trú|nội trú|cộng đồng|bệnh viện|phòng khám|\bkhoa\b|trạm y tế|outpatient|"
                      r"inpatient|community|hospital|primary care|clinic", re.IGNORECASE)
SO_SANH_NOI_BO = re.compile(r"so sánh giữa|các mức|mức tham chiếu|nhóm tham chiếu|không phơi nhiễm|\bmỗi\b|\bper\b|"
                            r"reference|unexposed|nhóm (so sánh|chứng)", re.IGNORECASE)
NA = re.compile(r"^\s*(N/?A|không áp dụng|không có)\b", re.IGNORECASE)
THOI_DIEM_CAT_NGANG = re.compile(r"chiều nhân quả|trình tự thời gian|nhân quả ngược|"
                                 r"không (xác lập|suy( ra)?|kết luận) (được )?"
                                 r"(quan hệ )?nhân quả|không phải (là )?(quan hệ )?nhân quả|temporal|reverse causation|"
                                 r"cùng (một )?(thời điểm|lúc)", re.IGNORECASE)
THOI_KY_PHOI_NHIEM = re.compile(r"(thời kỳ|giai đoạn|cửa sổ) phơi nhiễm|trước (ngày )?(chẩn đoán|khởi phát)|exposure "
                                r"window|look-?back|ngày (tham chiếu|chỉ điểm)|index date", re.IGNORECASE)
KHONG_NHAC = "câu hỏi nghiên cứu không nhắc thành phần này"
FINER_KHOA = ("finer_feasible", "finer_interesting", "finer_novel", "finer_ethical", "finer_relevant")
NHIEU = re.compile(r"\bnhiễu\b|confound|\bDAG\b|hiệu chỉnh|điều chỉnh (theo|cho)", re.IGNORECASE)


def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or "")).strip()


def _tu(s: Any) -> set:
    return {t for t in re.findall(r"\w+", _nfc(s).casefold()) if len(t) >= 2 and not t.isdigit() and t not in TU_CHUNG}


def _co(v: Any) -> bool:
    return G0Q._present(v)


def _gp(meta: Mapping[str, Any], cong: str) -> Mapping[str, Any]:
    g = (meta.get("gate_params") or {}).get(cong) if isinstance(meta, Mapping) else None
    return g if isinstance(g, Mapping) else {}


def _o(ket: str, can_cu: str) -> Dict[str, str]:
    return {"ket": ket, "can_cu": can_cu}


def _ket_tong(cac_ket: Sequence[str]) -> str:
    if not cac_ket:
        return CHUA_DO
    if any(k in (CHUA_DAT, O_CHUA_DAT) for k in cac_ket):
        return CHUA_DAT
    if any(k in (CHUA_DO, O_CHUA_DO) for k in cac_ket):
        return CHUA_DO
    return DAT


def _van(v: Any) -> str:
    if isinstance(v, (list, tuple)):
        return "; ".join(_nfc(x) for x in v if _nfc(x))
    return _nfc(v)


def _thiet_ke(meta: Mapping[str, Any]) -> str:
    return S.canonical_design_code(str(_gp(meta, "G1").get("design") or "")) or ""


def _cau_hoi_nghien_cuu(meta: Mapping[str, Any]) -> str:
    return _van(KD.gia_tri(meta, "research_question")[0])


# ═════════════════════════════════════════════ PICO Engine ═════════════════════════════════════════════════════════
def khung_goi_y(meta: Mapping[str, Any]) -> Optional[str]:
    """Khung câu hỏi hợp loại đề tài: tổng quan phạm vi ⇒ PCC; còn lại theo loại câu hỏi G0. None = không suy được."""
    if _thiet_ke(meta) in THIET_KE_PCC:
        return "pcc"
    return KHUNG_THEO_LOAI.get(S.chuan_hoa_question_type(_gp(meta, "G0").get("question_type")) or "")


def cau_truc_cau_hoi(meta: Mapping[str, Any]) -> Dict[str, Any]:
    """Cấu trúc câu hỏi theo khung đã khai (`G0.khung_cau_hoi`, mặc định PICO): từng thành phần có nội dung chưa, và
    câu hỏi nghiên cứu có NHẮC thành phần đó không. Thành phần so sánh ghi «N/A — lý do» được nhận là có (thiết kế
    mô tả), nhưng không đòi câu hỏi nhắc."""
    g0 = _gp(meta, "G0")
    if not g0:
        return {"ket": CHUA_DO, "khung": None, "thanh_phan": [], "tom_tat": "chưa có gate_params.G0"}
    khung = str(g0.get("khung_cau_hoi") or G0Q.KHUNG_MAC_DINH).strip().lower()
    truong = G0Q.KHUNG_CAU_HOI.get(khung)
    if not truong:
        return {"ket": CHUA_DAT, "khung": khung, "thanh_phan": [],
                "tom_tat": f"khung_cau_hoi «{khung}» không thuộc {', '.join(G0Q.KHUNG_CAU_HOI)}"}
    cau_hoi = _cau_hoi_nghien_cuu(meta)
    tu_ch = _tu(cau_hoi)
    tp: List[Dict[str, Any]] = []
    for khoa, nhan in truong:
        v = g0.get(khoa)
        if khoa == "outcomes" and _co(g0.get("primary_outcome")):
            v = g0.get("primary_outcome")  # câu hỏi phải nhắc KẾT CỤC CHÍNH, không đòi nhắc mọi kết cục phụ
        gia_tri = _van(v)
        if not _co(v):
            tp.append({"nhan": nhan, "khoa": khoa, "gia_tri": gia_tri, **_o(O_CHUA_DAT, "thành phần còn trống")})
            continue
        if NA.search(gia_tri):
            tp.append({"nhan": nhan, "khoa": khoa, "gia_tri": gia_tri,
                       **_o(O_DAT, "khai «không áp dụng» kèm lý do — không đòi câu hỏi nhắc")})
            continue
        if not cau_hoi:
            tp.append({"nhan": nhan, "khoa": khoa, "gia_tri": gia_tri, **_o(O_CHUA_DO, "chưa có câu hỏi nghiên cứu")})
            continue
        chung = _tu(gia_tri) & tu_ch
        tp.append({"nhan": nhan, "khoa": khoa, "gia_tri": gia_tri,
                   **(_o(O_DAT, "câu hỏi nhắc: " + ", ".join(sorted(chung)[:4])) if chung
                      else _o(O_CHUA_DAT, KHONG_NHAC))})
    goi_y = khung_goi_y(meta)
    ket = _ket_tong([x["ket"] for x in tp])
    tom = (f"khung {khung.upper()}: {sum(1 for x in tp if x['ket'] == O_DAT)}/{len(tp)} thành phần có nội dung và "
           "khớp câu hỏi" + (f"; khung gợi ý theo loại đề tài: {goi_y.upper()}" if goi_y and goi_y != khung else ""))
    return {"ket": ket, "khung": khung, "khung_goi_y": goi_y, "thanh_phan": tp, "tom_tat": tom}


_MAU_TACH = (
    ("pico", re.compile(r"^(?:ở|trên)\s+(?P<P>.+?),\s*(?P<I>.+?)\s+so với\s+(?P<C>.+?)\s+có\s+(?:làm\s+)?(?:giảm|tăng|"
                        r"cải thiện|ảnh hưởng (?:đến|tới)|thay đổi)\s+(?P<O>.+?)(?:\s+(?:hay\s+)?không)?\s*\??$",
                        re.IGNORECASE)),
    ("peco", re.compile(r"^(?:ở|trên)\s+(?P<P>.+?),\s*(?P<I>.+?)\s+có\s+liên quan (?:đến|với|tới)\s+(?P<O>.+?)"
                        r"(?:\s+(?:hay\s+)?không)?\s*\??$", re.IGNORECASE)),
    ("pico", re.compile(r"^in\s+(?P<P>.+?),\s*(?:does|do|is|are|will|can)?\s*(?P<I>.+?)\s+(?:compared (?:with|to)|"
                        r"versus|vs\.?)\s+(?P<C>.+?)\s+(?:reduce|improve|increase|affect|lower|change|prevent)\s+"
                        r"(?P<O>.+?)\s*\??$", re.IGNORECASE)),
    ("peco", re.compile(r"^in\s+(?P<P>.+?),\s*(?:is|are)\s+(?P<I>.+?)\s+associated with\s+(?P<O>.+?)\s*\??$",
                        re.IGNORECASE)),
    ("mo_ta", re.compile(r"^(?P<O>tỷ lệ .+?)\s+(?:ở|trong|của)\s+(?P<P>.+?)\s+(?:là\s+)?bao nhiêu\s*\??$",
                         re.IGNORECASE)),
)


def tach_tu_van_de(van_de: str) -> Dict[str, Any]:
    """BẢN NHÁP tách P/I(E)/C/O từ một câu vấn đề theo mẫu câu thường gặp (Việt/Anh). Không khớp mẫu nào ⇒ trả rỗng
    kèm hướng dẫn — máy KHÔNG đoán. Không bao giờ ghi vào hồ sơ: bác sĩ đọc, sửa, tự điền G0."""
    van = _nfc(van_de)
    for khung, mau in _MAU_TACH:
        m = mau.search(van)
        if m:
            tp = {k: _nfc(v) for k, v in m.groupdict().items() if v}
            return {"khop": True, "khung": khung, "thanh_phan": tp,
                    "ghi_chu": "BẢN NHÁP theo mẫu câu — bác sĩ đọc, sửa và tự điền gate_params.G0; máy không ghi"}
    return {"khop": False, "khung": None, "thanh_phan": {},
            "ghi_chu": "câu vấn đề không theo mẫu nhận được (vd «Ở <P>, <I> so với <C> có làm giảm <O> không?») — "
                       "máy không đoán thành phần"}


# ═════════════════════════════════════════════ PECO Engine ═════════════════════════════════════════════════════════
def _van_de_cuong(out_dir: Path) -> str:
    """Văn bản đề cương nộp/thiết kế của đề tài (nếu có) — nơi giới hạn thiết kế thường được viết."""
    tep = sorted(Path(out_dir).glob("DE_CUONG_NOP_HOI_DONG_*.md")) + sorted(
        Path(out_dir).glob("G1_A2_PROTOCOL_DESIGN_*.md"))
    for p in tep:
        try:
            return _nfc(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
    return ""


def _dong_phoi_nhiem(out_dir: Path) -> Optional[List[Mapping[str, str]]]:
    dong, loi = MT.doc_ma_tran(out_dir)
    if loi or dong is None:
        return None
    return [r for r in dong if str(r.get("vai_tro") or "").strip() == "phoi_nhiem"]


def ap_dung_peco(meta: Mapping[str, Any], out_dir: Path) -> bool:
    khung = str(_gp(meta, "G0").get("khung_cau_hoi") or "").strip().lower()
    loai = S.chuan_hoa_question_type(_gp(meta, "G0").get("question_type"))
    return khung == "peco" or loai in ("harm", "prognosis") or bool(_dong_phoi_nhiem(out_dir))


def kiem_peco(meta: Mapping[str, Any], out_dir: Path) -> Dict[str, Any]:
    """Phép kiểm RIÊNG cho phơi nhiễm (STROBE 7/8/12): định nghĩa · đo lường · mức tham chiếu · thời điểm phơi nhiễm
    theo thiết kế · kiểm soát nhiễu. Đề tài không có câu hỏi/biến phơi nhiễm ⇒ KHONG_AP_DUNG."""
    out_dir = Path(out_dir)
    if not ap_dung_peco(meta, out_dir):
        return {"ket": KHONG_AP_DUNG, "chieu": {}, "tom_tat": "không có câu hỏi phơi nhiễm (khung PECO, loại harm/"
                                                               "prognosis, hay biến vai trò phoi_nhiem)"}
    g0, g1 = _gp(meta, "G0"), _gp(meta, "G1")
    dong = _dong_phoi_nhiem(out_dir)
    bo_bien, loi_bb = MT.doc_bo_bien(out_dir)
    phai_sinh = MT.doc_phai_sinh(out_dir)
    ch: Dict[str, Dict[str, str]] = {}
    e_van = _van(g1.get("intervention_or_exposure") or g0.get("intervention"))
    if dong is None:
        ch["E1_dinh_nghia"] = _o(O_CHUA_DO, f"chưa có {MT.TEP_MA_TRAN} — chưa biết biến phơi nhiễm")
    elif not dong:
        ch["E1_dinh_nghia"] = _o(O_CHUA_DAT, "câu hỏi phơi nhiễm nhưng ma trận không có biến vai trò phoi_nhiem")
    elif not e_van:
        ch["E1_dinh_nghia"] = _o(O_CHUA_DAT, "G1.intervention_or_exposure / G0.intervention trống")
    else:
        ch["E1_dinh_nghia"] = _o(O_DAT, f"{len(dong)} biến phơi nhiễm: " + ", ".join(str(r.get('bien')) for r in dong))
    if not dong:
        ch["E2_do_luong"] = _o(O_CHUA_DO if dong is None else O_CHUA_DAT, "không có biến phơi nhiễm để kiểm cách đo")
    else:
        thieu = [str(r.get("bien")) for r in dong
                 if not str(r.get("cong_cu") or "").strip() or not str(r.get("cau_hoi") or "").strip()]
        vang = ([] if bo_bien is None or loi_bb else
                [str(r.get("bien")) for r in dong
                 if not MT._co_bien_nguon(str(r.get("bien") or ""), bo_bien, phai_sinh)])
        if thieu:
            ch["E2_do_luong"] = _o(O_CHUA_DAT, "biến phơi nhiễm thiếu công cụ đo hoặc nguồn dữ liệu: "
                                   + ", ".join(thieu))
        elif vang:
            ch["E2_do_luong"] = _o(O_CHUA_DAT, "biến phơi nhiễm không có trong bộ biến/sổ phái sinh: "
                                   + ", ".join(vang))
        elif bo_bien is None or loi_bb:
            ch["E2_do_luong"] = _o(O_CHUA_DO, f"chưa đọc được {MT.TEP_BO_BIEN}")
        else:
            ch["E2_do_luong"] = _o(O_DAT, "mọi biến phơi nhiễm có công cụ đo, nguồn dữ liệu và có trong bộ biến")
    c_van = _van(g1.get("comparator") or g0.get("comparison"))
    if not c_van:
        ch["E3_tham_chieu"] = _o(O_CHUA_DAT, "chưa khai mức/nhóm tham chiếu của phơi nhiễm (comparator)")
    elif NA.search(c_van) and not SO_SANH_NOI_BO.search(c_van):
        ch["E3_tham_chieu"] = _o(O_CHUA_DAT, "comparator «N/A» nhưng không nêu so sánh giữa các mức phơi nhiễm")
    else:
        ch["E3_tham_chieu"] = _o(O_DAT, "có mức/nhóm tham chiếu: " + c_van[:120])
    tk = _thiet_ke(meta)
    van_g1 = " ".join(_van(g1.get(k)) for k in ("design_rationale", "bias_controls", "case_definition",
                                                   "follow_up_schedule", "study_schema_timeline"))
    van_g1 += " " + _van_de_cuong(out_dir)
    if tk == "cohort":
        ch["E4_thoi_diem"] = (_o(O_DAT, "đoàn hệ: có lịch theo dõi (phơi nhiễm đo trước kết cục)")
                              if _co(g1.get("follow_up_schedule")) else
                              _o(O_CHUA_DAT, "đoàn hệ: chưa có lịch theo dõi (follow_up_schedule)"))
    elif tk == "case_control":
        ch["E4_thoi_diem"] = (_o(O_DAT, "bệnh–chứng: có khai thời kỳ phơi nhiễm / ngày tham chiếu")
                              if THOI_KY_PHOI_NHIEM.search(van_g1) else
                              _o(O_CHUA_DAT, "bệnh–chứng: chưa khai thời kỳ phơi nhiễm trước ngày chẩn đoán/"
                                             "tham chiếu"))
    elif tk == "cross_sectional":
        ch["E4_thoi_diem"] = (_o(O_DAT, "cắt ngang: G1/đề cương có nêu giới hạn trình tự thời gian/nhân quả")
                              if THOI_DIEM_CAT_NGANG.search(van_g1) else
                              _o(O_CHUA_DAT, "cắt ngang: G1 và đề cương chưa nêu giới hạn trình tự thời gian phơi "
                                             "nhiễm–kết cục (chỉ kết luận liên quan, không suy nhân quả)"))
    else:
        ch["E4_thoi_diem"] = _o(O_CHUA_DO, f"chưa có quy tắc thời điểm phơi nhiễm cho thiết kế «{tk or 'chưa khai'}»")
    dong_all, loi_mt = MT.doc_ma_tran(out_dir)
    co_hiep_bien = bool(dong_all) and any(str(r.get("vai_tro") or "").strip() == "hiep_bien" for r in dong_all)
    if co_hiep_bien or NHIEU.search(van_g1):
        ch["E5_nhieu"] = _o(O_DAT, "có biến hiệp biến trong ma trận" if co_hiep_bien else "G1 nêu kiểm soát nhiễu")
    elif dong_all is None or loi_mt:
        ch["E5_nhieu"] = _o(O_CHUA_DO, "chưa có ma trận để kiểm biến nhiễu")
    else:
        ch["E5_nhieu"] = _o(O_CHUA_DAT, "chưa khai biến nhiễu (vai trò hiep_bien) hay cách kiểm soát nhiễu")
    ket = _ket_tong([v["ket"] for v in ch.values()])
    return {"ket": ket, "chieu": ch,
            "tom_tat": f"PECO: {sum(1 for v in ch.values() if v['ket'] == O_DAT)}/{len(ch)} chiều phơi nhiễm đạt"}


# ═══════════════════════════════════ Auto Question Refinement (CHỈ ĐỀ XUẤT) ═══════════════════════════════════════
def _doc_khoang_trong(out_dir: Path, study: str) -> Optional[Dict[str, Any]]:
    try:
        d = json.loads((Path(out_dir) / f"G0_KHOANG_TRONG_{study}.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return d if isinstance(d, dict) else None


def de_xuat_got_cau_hoi(meta: Mapping[str, Any], out_dir: Path, study: str) -> Dict[str, Any]:
    """Đề xuất gọt câu hỏi — KHÔNG viết lại. Mỗi đề xuất {ma, van_de, de_xuat, can_cu}; bác sĩ quyết và tự sửa.
    Không có đề xuất ⇒ DAT (câu hỏi không vướng quy tắc nào); chưa có G0 ⇒ CHUA_DO."""
    g0 = _gp(meta, "G0")
    if not g0:
        return {"ket": CHUA_DO, "de_xuat": [], "tom_tat": "chưa có gate_params.G0"}
    dx: List[Dict[str, str]] = []

    def them(ma: str, van_de: str, de_xuat: str, can_cu: str) -> None:
        dx.append({"ma": ma, "van_de": van_de, "de_xuat": de_xuat, "can_cu": can_cu})

    p_van = _van(KD.gia_tri(meta, "population")[0] or g0.get("population"))
    if p_van:
        thieu = [t for t, mau in (("tuổi", TUOI), ("bối cảnh", BOI_CANH)) if not mau.search(p_van)]
        if thieu:
            them("GQ-01", "quần thể chưa nêu " + " và ".join(thieu), "bổ sung " + " / ".join(thieu) + " vào quần thể",
                 "P: " + p_van[:160])
    kc = KD.ket_cuc_chinh(meta)
    thieu_kc = [t for k, t in (("measure", "cách đo"), ("timepoint", "thời điểm đo"), ("type", "loại dữ liệu"))
                if not _co(kc.get(k))]
    if _co(kc.get("name")) and thieu_kc:
        them("GQ-02", "kết cục chính thiếu " + ", ".join(thieu_kc),
             "chốt " + ", ".join(thieu_kc) + " của kết cục chính",
             "O: " + _van(kc.get("name"))[:160])
    loai = S.chuan_hoa_question_type(g0.get("question_type"))
    c_van = _van(g0.get("comparison"))
    c_trong = not c_van or (NA.search(c_van) and not SO_SANH_NOI_BO.search(c_van))
    if loai in G0Q._QUESTION_TYPES_CO_GIA_THUYET and c_trong:
        them("GQ-03", f"câu hỏi loại «{loai}» có so sánh nhưng chưa nêu nhóm so sánh", "nêu rõ C (nhóm/mức so sánh)",
             f"question_type={loai}; C={c_van or 'trống'}")
    ct = cau_truc_cau_hoi(meta)
    vang = [x["nhan"] for x in ct.get("thanh_phan") or [] if x["can_cu"] == KHONG_NHAC]
    if vang:
        them("GQ-04", "câu hỏi nghiên cứu không nhắc thành phần " + ", ".join(vang),
             "viết lại câu hỏi để nêu đủ " + ", ".join(vang), "câu hỏi: " + _cau_hoi_nghien_cuu(meta)[:160])
    goi_y = ct.get("khung_goi_y")
    if goi_y and ct.get("khung") and goi_y != ct["khung"]:
        them("GQ-05", f"khung {str(ct['khung']).upper()} không hợp loại đề tài", f"cân nhắc khung {goi_y.upper()}",
             f"question_type={loai}; thiết kế={_thiet_ke(meta) or 'chưa khai'}")
    tk_ky_vong = G0Q._THIET_KE_THEO_LOAI_CAU_HOI.get(loai or "")
    tk = _thiet_ke(meta)
    if tk_ky_vong and tk and tk != tk_ky_vong:
        them("GQ-06", f"thiết kế «{tk}» khác thiết kế thường dùng cho loại câu hỏi «{loai}» («{tk_ky_vong}»)",
             "đối chiếu lại loại câu hỏi với thiết kế, hoặc ghi lý do chọn thiết kế khác",
             f"G1.design={tk}; G0.question_type={loai}")
    am = [k for k in FINER_KHOA if G0Q._FINER_AM.search(_van(g0.get(k)))]
    if am:
        them("GQ-07", "FINER có kết luận phủ định ở " + ", ".join(am),
             "gọt phạm vi để đạt tiêu chí đó, hoặc đổi câu hỏi",
             "; ".join(f"{k}: {_van(g0.get(k))[:80]}" for k in am))
    kt = _doc_khoang_trong(Path(out_dir), study)
    muc = str(((kt or {}).get("muc_novelty") or {}).get("muc") or "")
    if muc in ("cap_nhat", "trung_lap"):
        dac = (kt or {}).get("dac_trung_picos") or {}
        huong = "; ".join(f"{k}: {_nfc(v)[:80]}" for k, v in dac.items() if _nfc(v)) if isinstance(dac, dict) else ""
        them("GQ-08", f"mức tính mới «{muc}»", "cân nhắc thu hẹp câu hỏi về phần còn trống của y văn"
             + (f" ({huong})" if huong else ""), f"G0_KHOANG_TRONG_{study}.json → muc_novelty")
    ket = CHUA_DAT if dx else DAT
    return {"ket": ket, "de_xuat": dx,
            "tom_tat": (f"{len(dx)} đề xuất gọt câu hỏi — bác sĩ quyết, máy không viết lại" if dx
                        else "không có điểm cần gọt theo các quy tắc GQ-01…GQ-08")}


# ═══════════════════════════════════════════════════ CLI ═══════════════════════════════════════════════════════════
def _in(kq: Dict[str, Any], tieu_de: str) -> None:
    dau = {DAT: "🟢", CHUA_DAT: "🔴", CHUA_DO: "⚪", KHONG_AP_DUNG: "—"}.get(kq.get("ket", ""), "·")
    print(f"{dau} {tieu_de}: {kq.get('ket', '')} — {kq.get('tom_tat', '')}")
    for x in kq.get("thanh_phan") or []:
        if x["ket"] != O_DAT:
            print(f"   {x['nhan']}: {x['ket']} — {x['can_cu']}")
    for ma, x in (kq.get("chieu") or {}).items():
        if x["ket"] != O_DAT:
            print(f"   {ma}: {x['ket']} — {x['can_cu']}")
    for x in kq.get("de_xuat") or []:
        print(f"   {x['ma']} {x['van_de']} ⇒ {x['de_xuat']} [{x['can_cu']}]")
    print("Cần bác sĩ kiểm chứng.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Engine khâu câu hỏi: PICO · PECO · đề xuất gọt câu hỏi (chỉ đề xuất)")
    ap.add_argument("engine", choices=("pico", "tach", "peco", "got"))
    ap.add_argument("--study")
    ap.add_argument("--van-de", help="câu vấn đề để tách PICO nháp (engine tach)")
    ap.add_argument("--exports", default=str(BASE / "exports"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.engine == "tach":
        if not a.van_de:
            print("engine tach cần --van-de", file=sys.stderr)
            return 3
        kq = tach_tu_van_de(a.van_de)
        print(json.dumps(kq, ensure_ascii=False, indent=1))
        print("Cần bác sĩ kiểm chứng.")
        return 0 if kq["khop"] else 2
    if not a.study:
        print("cần --study", file=sys.stderr)
        return 3
    out_dir = Path(a.exports) / a.study
    if not out_dir.is_dir():
        print(f"Không có thư mục đề tài: {out_dir.as_posix()}", file=sys.stderr)
        return 3
    meta = MT.doc_meta(out_dir)
    if a.engine == "pico":
        kq, td = cau_truc_cau_hoi(meta), "Cấu trúc câu hỏi"
    elif a.engine == "peco":
        kq, td = kiem_peco(meta, out_dir), "PECO"
    else:
        kq, td = de_xuat_got_cau_hoi(meta, out_dir, a.study), "Đề xuất gọt câu hỏi"
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        _in(kq, td)
    return MA_THOAT.get(kq["ket"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
