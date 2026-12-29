#!/usr/bin/env python3
"""Bộ tính, sổ thang điểm và thẻ chứng cứ bác sĩ đã duyệt có nói CÙNG một điểm cắt không (29/12/2026).

VÌ SAO CÓ. Thẻ EVID-2026-0080 được duyệt theo GOLD 2027: COPD xếp nhóm E từ MỘT đợt cấp trung bình hoặc nặng. Bộ tính
`gold_abe` vẫn xếp từ HAI đợt suốt từ lúc thẻ đổi mà không gì báo. Cùng ngày rà 37 thang thấy thêm bốn chỗ như vậy.
Thẻ nằm ngoài git (OneDrive), bộ tính nằm trong git, nên không bài kiểm nào của CI thấy được cả hai.

CÁCH ĐO. Ba nguồn, mỗi nguồn đọc từ bản đang sống:
  • bộ tính: GỌI hàm thật với điểm tăng dần, chỗ nhãn đổi chính là điểm cắt (không đọc lời chú);
  • sổ `app/clinical_scores/verified.py`: đọc câu ngưỡng bằng biểu thức khai ở KHOA;
  • thẻ `decision=apply` trong EBM_MASTER.json: đọc mọi con số đứng cạnh tên thang.
Quy về một dạng: điểm NHỎ NHẤT thuộc nhóm trên. «từ 2», «≥2», «dưới 2» ⇒ 2; «trên 2», «đến 2», «2 trở xuống» ⇒ 2 + một
bước của thang (1 điểm; 0,01 với FIB-4 và APRI).

KẾT LUẬN
  🔴 (mã 1) thẻ «áp dụng» ghi điểm cắt mà bộ tính hoặc sổ không có; bộ tính lệch sổ; thang mới chưa khai; điểm cắt từng
     có thẻ xác nhận mà nay không còn thẻ «áp dụng» nào nói (thẻ bị thay, bị hạ, hay câu đổi tới mức máy không đọc
     được) ⇒ người phải đọc lại thẻ.
  ⚪ (mã 2) không có sổ cái để đọc: chỉ so được bộ tính với sổ, KHÔNG kết luận về thẻ.
  🟢 (mã 0) mọi điểm cắt đọc được đều khớp. Thang chưa có thẻ «áp dụng» nào ghi điểm cắt thì nêu riêng, không tính khớp.
  Thẻ «cân nhắc» ghi khác chỉ được liệt kê để đọc, không đổi mã.
Công cụ CHỈ ĐỌC. Lệch thì sửa bộ tính và sổ theo thẻ (đổi điểm cắt lâm sàng phải có lời bác sĩ), hoặc khai `ngoai_le`
kèm lý do khi thẻ nói về việc khác. Không sửa thẻ, mức chứng cứ hay quyết định để hết đỏ.
GIỚI HẠN. So CON SỐ, không so việc phải làm ở mỗi mức; chỉ đọc số đứng cạnh tên thang trong cùng một câu.

  python3 tools/doi_chieu_thang_diem_the.py [--so-cai <EBM_MASTER.json>] [--chi-tiet] [--json]
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import ast
import functools
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
import risk_score_calc as RS  # noqa: E402

SO_THANG = ROOT / "app" / "clinical_scores" / "verified.py"

# ───────────────────────────── đọc một điểm cắt trong chữ ─────────────────────────────
_SO = r"\d{1,4}(?:[.,]\d{1,2})?(?![\d]|[.,]\d)"
_SO_NGUYEN = r"\d{1,4}(?![\d]|[.,]\d)"   # thang điểm nguyên: «0,25–0,45» cạnh tên thang là khoảng tin cậy
_DAU = r"từ|ngưỡng|trên|lớn hơn|dưới|nhỏ hơn|đến|tối đa|≥|>=|≤|<=|=|>|<"
_QUA_NGUONG = {"trên", "lớn hơn", "đến", "tối đa", "≤", "<=", ">"}   # «trên 2»: nhóm trên bắt đầu ngay SAU 2
_CHU_SO = {"một": "1", "hai": "2", "ba": "3", "bốn": "4"}
# Số mang đơn vị khác là số của việc khác («Child-Pugh C: tối đa 20 mg», «PREVENT xây trên 3 triệu người»).
_DON_VI_KHAC = (r"(?!\s*(?:m?mol|m?mHg|mg|mcg|µg|μg|g/|kg|m[lL]\b|IU|UI|U/|kPa|người|bệnh nhân|ca\b|tuổi|tuần|tháng|"
                r"năm|ngày|giờ|phút|lần|nghiên cứu|thử nghiệm|viên))")
# Giữa tên thang và con số mà có tên một phép đo khác thì con số là của phép đo ấy («PHQ-9 cao và BMI dưới 23»).
_PHEP_DO_KHAC = (r"PHQ-?2|GAD-?2|HADS|HbA1c|LDL|HDL|eGFR|mức lọc|BNP|SpO|\b(?:ELF|BMI|U?ACR|HA|pH|HR|OR|RR|AUC)\b|"
                 r"[Hh]uyết áp|[Đđ]ộ (?:nhạy|đặc hiệu|cứng)|creatinin|albumin|bilirubin|tiểu cầu|bạch cầu|"
                 r"tuần|tháng|tuổi")


def _cat(dau: str, so: str, buoc: float, tro_xuong: bool = False) -> float:
    """Điểm nhỏ nhất thuộc nhóm TRÊN."""
    v = float(_CHU_SO.get(so.lower(), so).replace(",", "."))
    return round(v + buoc if tro_xuong or dau.lower() in _QUA_NGUONG else v, 2)


class Khoa(NamedTuple):
    """Một thang (hoặc một ngưỡng của thang) đem ra so.

    `so`: biểu thức đọc sổ, mỗi {c} là «dấu + số», mỗi {k} là số mở đầu một khoảng. `goi`: tên thang trong thẻ (đọc mọi
    điểm cắt đứng cạnh); `rieng`: cách đọc riêng, cũng dùng {c}. `mien`: điểm thấp nhất và cao nhất của thang, hai đầu
    mút không phải điểm cắt. `buoc`: nấc nhỏ nhất (0 = coi «trên 10%» và «từ 10%» là một). `anh_em`: thang khác cùng tên
    gọi. `xac_nhan`: điểm cắt ⇒ các thẻ «áp dụng» đã đọc ngày khai. `ngoai_le`: (thẻ, điểm cắt) ⇒ lý do được khác."""
    ma: str
    score_id: str
    nghia: str
    tinh: Optional[Callable[[], Set[float]]]
    so: str
    goi: str = ""
    rieng: Tuple[str, ...] = ()
    mien: Tuple[float, float] = (0, 9999)
    buoc: float = 1
    phan_tram: bool = False
    anh_em: str = ""
    xac_nhan: Dict[float, Tuple[str, ...]] = {}
    ngoai_le: Dict[Tuple[str, float], str] = {}


# ───────────────────────────── quét bộ tính thật ─────────────────────────────

def _doi_nhan(cap: Iterable[Tuple[float, Any]]) -> Set[float]:
    """Các điểm mà nhãn đổi khi điểm tăng dần. Cùng một điểm mà hai nhãn ⇒ báo lỗi, không đoán."""
    nhan: Dict[float, Any] = {}
    for diem, n in cap:
        diem = round(float(diem), 2)
        if nhan.setdefault(diem, n) != n:
            raise ValueError(f"điểm {diem:g} cho hai nhãn: {nhan[diem]!r} và {n!r}")
    ds = sorted(nhan)
    return {b for a, b in zip(ds, ds[1:]) if nhan[a] != nhan[b]}


def _co(ham: Callable[..., Dict], n: int, *them: Tuple[Any, ...], nhan: str = "category") -> Set[float]:
    """Gọi `ham` với mọi tổ hợp n cờ 0/1 (rồi tới từng bộ tham số thêm vào sau)."""
    return _doi_nhan((r["score"], r[nhan]) for co in itertools.product((0, 1), repeat=n) for t in them or ((),)
                     for r in [ham(*co, *t)])


def _muc(ham: Callable[[List[int]], Dict], n: int) -> Set[float]:
    """Bảng hỏi n mục, mỗi mục 0–3: rải tổng điểm từ 0 tới tối đa."""
    return _doi_nhan((r["score"], r["category"]) for t in range(3 * n + 1)
                     for r in [ham([min(3, max(0, t - 3 * i)) for i in range(n)])])


def _chads() -> Set[float]:
    return {c for gioi in ("male", "female") for c in _doi_nhan(
        (r["score"], r["category"]) for f in itertools.product((0, 1), repeat=5) for tuoi in (50, 70, 80)
        for r in [RS.cha2ds2vasc(f[0], f[1], tuoi, f[2], f[3], f[4], gioi)])}


def _hasbled() -> Set[float]:
    return _doi_nhan((r["score"], r["category"]) for f in itertools.product((0, 1), repeat=8) for tuoi in (50, 80)
                     for r in [RS.hasbled(*f[:6], tuoi, *f[6:])])


def _wells_pe() -> Set[float]:
    return _co(RS.wells_pe, 7, nhan="two_tier_category") | _co(RS.wells_pe, 7, nhan="three_tier_category")


def _child_pugh() -> Set[float]:
    return _doi_nhan((r["score"], r["class"]) for b in (1, 2.5, 4) for a in (4, 3, 2) for i in (1, 2, 3)
                     for c in ("none", "mild", "moderate_severe") for n in ("none", "grade_1_2", "grade_3_4")
                     for r in [RS.child_pugh(b, a, i, c, n)])


def _marburg() -> Set[float]:
    return _doi_nhan((r["score"], r["category"]) for f in itertools.product((0, 1), repeat=4) for tuoi in (30, 70)
                     for r in [RS.marburg_heart(tuoi, "male", *f)])


def _audit_c() -> Set[float]:
    return {c for gioi in ("male", "female") for c in _doi_nhan(
        (r["score"], r["category"]) for q in itertools.product(range(5), repeat=3) for r in [RS.audit_c(*q, gioi)])}


def _fib4(tuoi: int, boi_canh: str = "masld") -> Set[float]:
    # ALT 100, tiểu cầu 100 ⇒ FIB-4 = tuổi × AST / 1000, nên chọn AST để ra đúng từng nấc 0,01.
    return _doi_nhan((r["score"], r["category"]) for v in range(1, 500)
                     for r in [RS.fib4(tuoi, v * 10 / tuoi, 100, 100, boi_canh)])


def _apri() -> Set[float]:
    return _doi_nhan((r["score"], r["category"]) for v in range(1, 400) for r in [RS.apri(v * 0.4, 40, 100)])


def _maddrey() -> Set[float]:
    return _doi_nhan((r["score"], r["category"]) for v in range(0, 800) for r in [RS.maddrey_df(12, 12, v / 10)])


def _gold_e() -> Set[float]:
    """Số đợt mà TRUNG BÌNH hay NẶNG, cái nào cũng đủ xếp nhóm E."""
    return _doi_nhan((n, all(RS.gold_abe(*d, mmrc=0)["group"] == "E" for d in ((n, 0), (0, n)))) for n in range(6))


def _chuyen_than_egfr() -> Set[float]:
    return _doi_nhan((e / 10, any("CHUYỂN" in x for x in RS.kdigo_stage(e / 10, 10)["alerts"]))
                     for e in range(20, 1200))


def _chuyen_than_acr() -> Set[float]:
    return _doi_nhan((a, tuple(RS.kdigo_stage(70, a)["alerts"])) for a in range(0, 1001))


# ───────────────────────────── bảng khai ─────────────────────────────
_CHADS = r"CHA.?DS.?-?VA(?:Sc)?"
_WELLS = r"\bWells\b(?! và cộng sự)"
_CP = r"Child[-–— ]?(?:Turcotte[-–— ])?Pugh"
_KHAM_THAN = r"[Cc]huyển (?:thêm )?(?:khi|(?:chuyên khoa |khám )thận)[^.\n]{0,240}?"
KHOA: Tuple[Khoa, ...] = (
    Khoa("copd-nhom-e", "gold_abe", "COPD, xếp nhóm E: số đợt cấp trung bình hoặc nặng trong 12 tháng", _gold_e,
         r"E: {c} đợt cấp trung bình hoặc nặng",
         rieng=(r"[Nn]hóm E\b[^.;\n]{0,40}?{c}\s*đợt", r"{c}\s*đợt cấp[^.;\n]{0,60}?[Nn]hóm E\b"),
         xac_nhan={1: ("EVID-2026-0080",)}),
    Khoa("copd-mmrc", "gold_abe", "COPD, nhiều triệu chứng theo mMRC",
         lambda: _doi_nhan((m, RS.gold_abe(0, 0, mmrc=m)["group"]) for m in range(5)),
         r"nhiều triệu chứng \(mMRC {c}", goi="mMRC", mien=(0, 4), xac_nhan={2: ("EVID-2026-0080",)}),
    Khoa("copd-caat", "gold_abe", "COPD, nhiều triệu chứng theo CAAT (tên cũ CAT)",
         lambda: _doi_nhan((c, RS.gold_abe(0, 0, cat=c)["group"]) for c in range(41)),
         r"hoặc CAAT {c}\)", goi=r"\b(?:CAAT|CAT)\b", mien=(0, 40),
         xac_nhan={10: ("EVID-2026-0080", "EVID-2026-0083", "EVID-2026-0393", "EVID-2026-0513")}),
    Khoa("than-egfr", "ckd_epi", "Bệnh thận mạn, chuyển chuyên khoa thận theo eGFR", _chuyen_than_egfr,
         r"eGFR {c}; ACR", rieng=(_KHAM_THAN + r"(?:mức lọc|eGFR)[^.,;\n]{0,25}?{c}",), buoc=0.1,
         xac_nhan={30: ("EVID-2026-5513",)}),
    Khoa("than-acr", "ckd_epi", "Bệnh thận mạn, chuyển chuyên khoa thận theo albumin niệu (mg/g)", _chuyen_than_acr,
         r"ACR {c} mg/g kèm đái máu kéo dài; ACR {c} mg/g",
         rieng=(_KHAM_THAN + r"(?:albumin niệu|ACR|albumin/creatinin)\s*{c} mg/g",),
         xac_nhan={300: ("EVID-2026-5513",), 701: ("EVID-2026-5513",)}),
    Khoa("fib4-den-65", "fib4", "FIB-4, gan nhiễm mỡ chuyển hoá",
         lambda: _fib4(50) | _fib4(70) | _fib4(50, "hcv"),
         r"chăm sóc ban đầu\): {c} nguy cơ THẤP.*?trên 65 tuổi: {c} nguy cơ THẤP, {c} bước 2; {c} nhiều khả năng.*?"
         r"Sterling 2006\): {c} và {c}", goi=r"FIB-?4", buoc=0.01,
         rieng=(r"FIB-?4[^.;\n]{0,30}?\((?:trên|từ) 65 tuổi:? {c}\)",),
         xac_nhan={1.3: ("EVID-2026-4045", "EVID-2026-4764", "EVID-2026-4765", "EVID-2026-4781"),
                   2.0: ("EVID-2026-4045", "EVID-2026-4764", "EVID-2026-4765"),
                   2.68: ("EVID-2026-4765",)},
         ngoai_le={("EVID-2026-0566", 3.25): "tiêu chí xơ gan ở viêm gan B của AASLD–IDSA 2025 (từ 3,25); bộ tính ghi "
                                             "ngưỡng gốc viêm gan C của Sterling 2006 (trên 3,25)"}),
    Khoa("apri", "apri", "APRI, xơ hoá đáng kể và xơ gan", _apri,
         r"{c} gợi ý xơ hóa đáng kể; {c} gợi ý xơ gan", goi=r"\bAPRI\b", buoc=0.01,
         xac_nhan={0.51: ("EVID-2026-0549",), 1.0: ("EVID-2026-5317",)}),
    Khoa("prevent", "ascvd_pce", "Nguy cơ tim mạch 10 năm theo PREVENT (%)", None,
         r"{c}% thấp, {k}–<5% ranh giới, {k}–<10% trung bình, {c}% cao", goi=r"\bPREVENT\b", mien=(0, 99),
         buoc=0, phan_tram=True,
         rieng=(r"PREVENT rồi xếp: {c}%", r"PREVENT rồi xếp: [^.\n]{0,40}?đến {c}% ranh giới",
                r"PREVENT rồi xếp: [^.\n]{0,70}?đến {c}% trung bình", r"PREVENT rồi xếp: [^.\n]{0,100}?{c}% cao"),
         xac_nhan={3: ("EVID-2026-5076",), 5: ("EVID-2026-5076", "EVID-2026-5083", "EVID-0000-1804"),
                   10: ("EVID-2026-5076", "EVID-2026-5083", "EVID-0000-1804")},
         ngoai_le={("EVID-2026-1713", 7.5): "nguy cơ tim mạch TOÀN BỘ, dùng quyết định thuốc huyết áp (AHA/ACC 2025), "
                                            "không phải nguy cơ xơ vữa dùng cho statin"}),
    Khoa("cha2ds2-va", "cha2ds2_vasc", "Rung nhĩ, kháng đông theo CHA₂DS₂-VA và VASc", _chads,
         r"không phân biệt giới\): {c} khuyến cáo[^;]*; {c} cân nhắc.*?nam {c} / nữ {c} khuyến cáo", goi=_CHADS,
         mien=(0, 9),
         xac_nhan={2: ("EVID-2026-2593", "EVID-2026-2639", "EVID-2026-2454", "EVID-2026-0227", "EVID-2026-6704")}),
    Khoa("wells", "wells_dvt", "Wells, huyết khối tĩnh mạch sâu", lambda: _co(RS.wells_dvt, 10),
         r"^{c}: ít khả năng \(DVT unlikely\)\. {c}: nhiều khả năng", goi=_WELLS, mien=(-2, 9), anh_em="wells-phoi",
         xac_nhan={2: ("EVID-2026-4652",)}),
    Khoa("wells-phoi", "wells_pe", "Wells, thuyên tắc phổi", _wells_pe,
         r"2 mức: {c} = PE unlikely, {c} = PE likely\. 3 mức: {c} thấp, 2–6 trung bình, {c} cao", goi=_WELLS,
         mien=(0, 12.5), buoc=0.5, anh_em="wells"),
    Khoa("child-pugh", "child_pugh", "Xơ gan, Child-Pugh B và C", _child_pugh,
         r"A: 5–6 .*?B: {k}–9 .*?C: {k}–15", goi=_CP, mien=(5, 15),
         xac_nhan={7: ("EVID-2026-0554", "EVID-2026-5319")}),
    Khoa("gad7", "gad7", "Lo âu, GAD-7", lambda: _muc(RS.gad7, 7),
         r"0–4 tối thiểu, {k}–9 nhẹ, {k}–14 trung bình, {k}–21 nặng", goi=r"GAD-?7", mien=(0, 21),
         xac_nhan={10: ("EVID-2026-2977", "EVID-2026-3246", "EVID-2026-4002")}),
    Khoa("phq9", "phq9", "Trầm cảm, PHQ-9", lambda: _muc(RS.phq9, 9),
         r"0–4 tối thiểu, {k}–9 nhẹ, {k}–14 trung bình, {k}–19 trung bình-nặng, {k}–27 nặng", goi=r"PHQ-?9",
         mien=(0, 27)),
    Khoa("curb65", "curb65", "Viêm phổi cộng đồng, CURB-65", lambda: _co(RS.curb65, 4, (40,), (70,)),
         r"0–1 thấp, {k} trung bình, {k}–5 cao", goi=r"CURB-?65", mien=(0, 5)),
    Khoa("crb65", "crb65", "Viêm phổi cộng đồng, CRB-65", lambda: _co(RS.crb65, 3, (40,), (70,)),
         r"0 = nguy cơ.*?; {k}–2 = trung gian.*?; {k}–4 = cao", goi=r"\bCRB-?65", mien=(0, 4)),
    Khoa("has-bled", "has_bled", "Nguy cơ chảy máu, HAS-BLED", _hasbled, r"^{c} = nguy cơ chảy máu cao",
         goi=r"HAS-?BLED", mien=(0, 9)),
    Khoa("qsofa", "qsofa", "Nhiễm khuẩn, qSOFA", lambda: _co(RS.qsofa, 3), r"^{c}: nguy cơ", goi=r"qSOFA", mien=(0, 3)),
    Khoa("centor", "centor_mcisaac", "Viêm họng, McIsaac",
         lambda: _co(RS.centor_mcisaac, 4, (10,), (30,), (50,)),
         r"≤0–1: .*?{k}–3: xét nghiệm nhanh.*?{c}: xét nghiệm", goi=r"McIsaac", mien=(-1, 5)),
    Khoa("marburg", "marburg_heart", "Đau ngực, Marburg", _marburg, r"0–2 điểm = âm tính; {k}–5 điểm = dương tính",
         goi=r"Marburg", mien=(0, 5)),
    Khoa("feverpain", "feverpain", "Viêm họng, FeverPAIN", lambda: _co(RS.feverpain, 5),
         r"0–1 điểm ⇒ .*?; {k}–3 ⇒ .*?; {k}–5 ⇒", goi=r"FeverPAIN", mien=(0, 5)),
    Khoa("audit-c", "audit_c", "Rượu, AUDIT-C nam và nữ", _audit_c, r"{c} \(nam\) / {c} \(nữ\): dương tính",
         goi=r"AUDIT-?C", mien=(0, 12)),
    Khoa("frail", "frail_scale", "Suy yếu, FRAIL", lambda: _co(RS.frail_scale, 5),
         r"0: khỏe \(robust\)\. {k}–2: tiền suy yếu\. {k}–5: suy yếu", goi=r"\bFRAIL\b", mien=(0, 5)),
    Khoa("timi", "timi", "Hội chứng vành cấp, TIMI", lambda: _co(RS.timi_ua_nstemi, 7), r"Điểm cao \({c}\)",
         goi=r"\bTIMI\b", mien=(0, 7)),
    Khoa("maddrey", "maddrey_df", "Viêm gan rượu, Maddrey", _maddrey, r"^{c}: viêm gan rượu NẶNG",
         goi=r"(?:Maddrey|\bmDF\b)", buoc=0.1),
    Khoa("news2", "news2", "Mức nặng cấp tính, NEWS2", None,
         r"0: theo dõi.*?{k}–4: thấp.*?{k}–6: trung bình.*?{c}: cao", goi=r"\bNEWS-?2?\b", mien=(0, 20)),
    Khoa("blatchford", "blatchford", "Chảy máu tiêu hoá trên, Glasgow-Blatchford", None,
         r"GBS = 0: cân nhắc xuất viện.*?{c}: nhập viện", goi=r"(?:Blatchford|\bGBS\b)", mien=(0, 23)),
    Khoa("findrisc", "findrisc", "Nguy cơ đái tháo đường, FINDRISC", None, r"^{c}: nguy cơ cao", goi=r"FINDRISC",
         mien=(0, 26)),
)
# Thang trong sổ mà không có điểm cắt bằng số để so. Thang mới phải vào KHOA hoặc vào đây (test và công cụ cùng chặn).
KHONG_SO: Dict[str, str] = {
    "perc": "quy tắc đủ tám tiêu chí, không có mức điểm",
    "ottawa_ankle": "quy tắc có hoặc không, không cộng điểm",
    "ottawa_knee": "quy tắc có hoặc không, không cộng điểm",
    "anion_gap": "so với khoảng tham chiếu của từng phòng xét nghiệm",
    "homa_ir": "không có ngưỡng chung, theo khoảng tham chiếu địa phương",
    "meld_na": "sổ không ghi ngưỡng, theo trung tâm ghép",
    "kdigo_grid": "ô màu theo G và A; ngưỡng chuyển khám nằm ở mục của ckd_epi",
    "score2": "ngưỡng đổi theo tuổi và vùng, sổ chỉ ghi ví dụ dưới 50 tuổi",
    "score2_diabetes": "sổ không ghi ngưỡng bằng số",
    "nyha": "phân loại lâm sàng, không tính điểm",
    "beers": "bộ tiêu chí thuốc, không tính điểm",
    "stopp_start": "bộ tiêu chí thuốc, không tính điểm",
}


# ───────────────────────────── đọc sổ và đọc thẻ ─────────────────────────────

def doc_so_thang(tep: Path = SO_THANG) -> Dict[str, str]:
    """{score_id: câu ngưỡng}. Đọc bằng AST nên chạy được bằng python3 trần (không cần venv, không mở cơ sở dữ liệu)."""
    for nut in ast.parse(tep.read_text(encoding="utf-8")).body:
        if isinstance(nut, ast.AnnAssign) and getattr(nut.target, "id", "") == "VERIFIED_SCORES":
            return {s["score_id"]: "\n".join(str(s.get(k) or "") for k in ("interpretation", "action_thresholds"))
                    for s in ast.literal_eval(nut.value)}
    raise ValueError(f"{tep}: không thấy VERIFIED_SCORES")


@functools.lru_cache(maxsize=None)
def _dich(mau: str) -> "re.Pattern[str]":
    """{c} ⇒ (dấu)(số, chữ số viết bằng chữ cũng nhận); {k} ⇒ ()(số). Mỗi chỗ luôn góp đúng hai nhóm."""
    so = rf"({_SO}|(?i:{'|'.join(_CHU_SO)})(?!\w))"
    return re.compile(mau.replace("{c}", rf"((?i:{_DAU}))\s*{so}").replace("{k}", rf"()({_SO})"), re.S | re.M)


def _cap(m: "re.Match[str]") -> List[Tuple[str, str]]:
    g = m.groups()
    return [(g[i] or "", g[i + 1]) for i in range(0, len(g), 2)]


def cat_trong_so(k: Khoa, so: Dict[str, str]) -> Optional[Set[float]]:
    """None = câu trong sổ đã đổi, biểu thức không đọc được nữa (không phải «không có ngưỡng»)."""
    m = _dich(k.so).search(so.get(k.score_id, ""))
    return {_cat(d, s, k.buoc) for d, s in _cap(m)} if m else None


@functools.lru_cache(maxsize=None)
def _canh_ten(goi: str, buoc: float, phan_tram: bool) -> "re.Pattern[str]":
    """Con số đứng cạnh tên thang, cùng một câu: «PHQ-9 từ 10», «mMRC 0–1», «PREVENT 5 đến dưới 10%». Khoảng «a–b» chỉ
    nhận khi đứng sát tên thang, vì đứng xa thường là khoảng tin cậy của một con số khác."""
    so = _SO_NGUYEN if buoc == 1 else _SO
    pt = r"\s*%?" if phan_tram else ""
    cuoi = r"\s*%" if phan_tram else rf"(?!\s*%){_DON_VI_KHAC}"
    rao = "|".join([_PHEP_DO_KHAC, *sorted({k.goi for k in KHOA if k.goi})])
    return re.compile(
        rf"(?:{goi})(?:(?:-[A-Z]+)?[^.;\n(\d]{{0,5}}?(?P<a>{so}){pt}\s*(?:đến|[–-])\s*(?P<d2>dưới|<)?\s*(?P<b>{so})"
        rf"|(?:(?!{rao})[^.;\n]){{0,35}}?(?P<d>(?i:{_DAU}))\s*(?P<s>{so})(?P<xuong>\s*(?:điểm\s*)?trở xuống)?){cuoi}")


def cat_trong_the(k: Khoa, chu: str) -> Dict[float, str]:
    """{điểm cắt: câu đọc được}, bỏ số nằm ngoài miền điểm của thang."""
    ra: Dict[float, str] = {}
    if k.goi:
        for m in _canh_ten(k.goi, k.buoc, k.phan_tram).finditer(chu):
            if m["a"] is not None:
                cac = [_cat("", m["a"], k.buoc), _cat("dưới" if m["d2"] else "đến", m["b"], k.buoc)]
            else:
                cac = [_cat(m["d"], m["s"], k.buoc, bool(m["xuong"]))]
            for c in cac:
                ra.setdefault(c, " ".join(m[0].split()))
    for mau in k.rieng:
        for m in _dich(mau).finditer(chu):
            for d, s in _cap(m):
                ra.setdefault(_cat(d, s, k.buoc), " ".join(m[0].split()))
    return {c: cau for c, cau in ra.items() if k.mien[0] < c <= k.mien[1]}


def chu_the(the: Dict[str, Any]) -> str:
    """Mọi trường chữ bác sĩ đọc trên thẻ (không lấy ghi chú nguồn bảng)."""
    o: List[Any] = [the.get("topic"), the.get("recommendation"), the.get("certainty"), the.get("vietnam_context")]
    for nhom in (the.get("critical_appraisal"), the.get("practice")):
        o += list(nhom.values()) if isinstance(nhom, dict) else [nhom]
    return "\n".join(str(x) for x in o if x)


# ───────────────────────────── đối chiếu ─────────────────────────────

def _viet(cac: Iterable[float]) -> str:
    return "; ".join(f"{c:g}".replace(".", ",") for c in sorted(cac)) or "không có"


def _doc_het(k: Khoa, cac_the: Iterable[Tuple[str, str]], anh_em: Optional[Khoa], dung: Dict[str, Set[float]]
             ) -> Dict[float, List[Tuple[str, str]]]:
    """{điểm cắt: [(thẻ, câu)]}, bỏ ngoại lệ đã khai và số đúng với thang anh em cùng tên gọi."""
    ra: Dict[float, List[Tuple[str, str]]] = {}
    for ma, chu in cac_the:
        for c, cau in cat_trong_the(k, chu).items():
            cua_anh_em = (c not in dung[k.ma] and anh_em is not None
                          and bool(dung[anh_em.ma] & set(cat_trong_the(anh_em, cau))))
            if (ma, c) not in k.ngoai_le and not cua_anh_em:
                ra.setdefault(c, []).append((ma, cau))
    return ra


def doi_chieu(cac_the: Optional[List[Dict[str, Any]]], so: Optional[Dict[str, str]] = None,
              khoa: Tuple[Khoa, ...] = KHOA) -> Dict[str, Any]:
    """Phần lõi, không đọc đĩa ngoài sổ thang điểm. `cac_the=None` ⇒ chỉ so bộ tính với sổ, mã thoát thấp nhất là 2."""
    so = doc_so_thang() if so is None else so
    do: List[str] = [f"Thang «{i}» có trong sổ mà chưa khai ở KHOA hoặc KHONG_SO của {Path(__file__).name}"
                     for i in sorted(set(so) - {k.score_id for k in khoa} - set(KHONG_SO))]
    can_nhac: List[str] = []
    bang: List[Dict[str, Any]] = []
    loc = {q: [(str(t.get("id")), chu_the(t)) for t in cac_the or [] if t.get("decision") == q]
           for q in ("apply", "consider")}
    cat_so = {k.ma: cat_trong_so(k, so) for k in khoa}
    cat_tinh = {k.ma: k.tinh() if k.tinh else cat_so[k.ma] for k in khoa}
    # Sổ không đọc được thì đã nêu riêng; lúc đó thẻ so với một mình bộ tính, không đổ lỗi cho mọi thẻ.
    dung = {m: set(t or ()) & set(t or () if cat_so[m] is None else cat_so[m]) for m, t in cat_tinh.items()}
    theo_ma = {k.ma: k for k in khoa}
    for k in khoa:
        trong_so, tinh, anh_em = cat_so[k.ma], cat_tinh[k.ma], theo_ma.get(k.anh_em)
        noi = [] if k.tinh is None else [f"bộ tính cắt tại {_viet(tinh or ())}"]
        if trong_so is None:
            do.append(f"{k.nghia}: không đọc được ngưỡng trong sổ ({k.score_id}); câu đã đổi thì sửa cách đọc ở KHOA")
        else:
            noi.append(f"sổ ghi {_viet(trong_so)}")
            if tinh != trong_so:
                do.append(f"{k.nghia}: {', '.join(noi)}")
        doc = {q: _doc_het(k, ds, anh_em, dung) for q, ds in loc.items()}
        for q, noi_ra in (("apply", do), ("consider", can_nhac)):
            for c, ds in sorted(doc[q].items()):
                if noi and c not in dung[k.ma]:
                    noi_ra.append(f"{k.nghia}: thẻ {', '.join(sorted(m for m, _ in ds))} ghi «{ds[0][1]}» (cắt tại "
                                  f"{_viet([c])}); {', '.join(noi)}")
        if cac_the is not None:
            for c, goc in k.xac_nhan.items():
                if c not in doc["apply"]:
                    do.append(f"{k.nghia}: không còn thẻ «áp dụng» nào nói điểm cắt {_viet([c])}. Đọc lại "
                              f"{', '.join(goc)}: ngưỡng đổi thì sửa bộ tính và sổ (chờ lời bác sĩ); chỉ đổi câu thì "
                              "sửa cách đọc ở KHOA")
        bang.append({"ma": k.ma, "score_id": k.score_id, "nghia": k.nghia, "co_bo_tinh": k.tinh is not None,
                     "bo_tinh": sorted(tinh or ()), "so": sorted(trong_so or ()), "co_the_ghi": bool(doc["apply"]),
                     "the_xac_nhan": {f"{c:g}": sorted(m for m, _ in v) for c, v in sorted(doc["apply"].items())
                                      if c in dung[k.ma]}})
    return {"co_so_cai": cac_the is not None, "so_the": {q: len(v) for q, v in loc.items()}, "do": do,
            "can_nhac_khac": can_nhac, "bang": bang, "khong_so": KHONG_SO,
            "ma": 1 if do else 0 if cac_the is not None else 2}


def doc_so_cai(tep: Optional[Path] = None) -> Optional[List[Dict[str, Any]]]:
    """Thẻ trong EBM_MASTER.json; None khi máy không có sổ cái (CI, Cloud). Tệp hỏng thì ném lỗi, không coi là vắng."""
    if tep is None:
        import so_cong_b
        tep = so_cong_b.hub_mac_dinh() / "EBM_MASTER.json"
    if not tep.is_file():
        return None
    return json.loads(tep.read_text(encoding="utf-8"))["evidence_cards"]


def in_ra(kq: Dict[str, Any], chi_tiet: bool = False) -> None:
    print("Đối chiếu điểm cắt: bộ tính, sổ thang điểm, thẻ bác sĩ đã duyệt «áp dụng».")
    print("«Cắt tại N»: từ N trở lên là sang nhóm trên.")
    for dong in kq["do"]:
        print("🔴", dong)
    trong = [b for b in kq["bang"] if not b["co_the_ghi"]]
    if not kq["co_so_cai"]:
        print(f"⚪ Máy này không có EBM_MASTER.json: mới so bộ tính với sổ ({len(kq['bang'])} mục), CHƯA so với thẻ")
    else:
        if not kq["do"]:
            print(f"🟢 {len(kq['bang']) - len(trong)} mục có thẻ «áp dụng» ghi điểm cắt, tất cả khớp "
                  f"({kq['so_the']['apply']} thẻ đã đọc)")
        print(f"⚪ {len(trong)} mục chưa có thẻ «áp dụng» nào ghi điểm cắt: "
              + "; ".join(b["nghia"].split(", ")[-1] for b in trong))
    if kq["can_nhac_khac"]:
        print(f"🟡 {len(kq['can_nhac_khac'])} chỗ thẻ «cân nhắc» ghi khác, chỉ để đọc"
              + (":" if chi_tiet else " (thêm --chi-tiet để xem)"))
    if chi_tiet:
        for dong in kq["can_nhac_khac"]:
            print("   ", dong)
        for b in kq["bang"]:
            the = "; ".join(f"{c.replace('.', ',')} ← {', '.join(v)}" for c, v in b["the_xac_nhan"].items())
            print(f"  {b['nghia']}: {'bộ tính' if b['co_bo_tinh'] else 'sổ'} cắt tại {_viet(b['bo_tinh'])}"
                  + (f" · thẻ {the}" if the else ""))
    print("Cần bác sĩ kiểm chứng.")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="So điểm cắt của bộ tính, sổ thang điểm với thẻ bác sĩ đã duyệt (chỉ đọc)")
    ap.add_argument("--so-cai", type=Path, default=None, help="tệp EBM_MASTER.json (mặc định: sổ cái của máy)")
    ap.add_argument("--chi-tiet", action="store_true", help="in từng thang và các thẻ «cân nhắc» ghi khác")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.so_cai and not a.so_cai.is_file():
        ap.error(f"không thấy {a.so_cai}")
    kq = doi_chieu(doc_so_cai(a.so_cai))
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2))
    else:
        in_ra(kq, a.chi_tiet)
    return kq["ma"]


if __name__ == "__main__":
    raise SystemExit(main())
