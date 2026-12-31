#!/usr/bin/env python3
"""de_xuat_g0_g1.py — agent soạn ĐỦ câu hỏi (G0) và đề cương lõi (G1), máy chấm thử, bác sĩ đọc MỘT phiếu rồi chốt.

VÌ SAO (bác sĩ 22/12/2026, nguyên văn): «G0 Câu hỏi nghiên cứu, tính khả thi và G1 Thiết kế, đề cương lõi phải đạt sự tự
động». Đo cùng ngày trên một đề tài mới: hệ dựng nền bằng chứng (51 PMID) rồi dừng ở G0 với mọi ô PICO, kết cục, giả
thuyết, FINER và hơn hai mươi ô của đề cương lõi ĐỂ TRỐNG cho bác sĩ tự viết.

RANH GIỚI KHÔNG ĐỔI: máy và agent chỉ ĐỀ XUẤT ở tệp riêng `DE_XUAT_G0_G1_<mã>.json`; `gate_params.G0/G1` chỉ được ghi
khi bác sĩ tự chạy `chot` ở terminal, trả lời từng dữ kiện chỉ bác sĩ biết và gõ DONG-Y. Agent không ghi cờ xác nhận,
vai, thời điểm, dấu vân tay, ngày tra sổ đăng ký.

KHUÔN TỆP ĐỀ XUẤT (agent soạn; `mau` in khuôn trống theo đúng khoá của cổng):
  {"schema": "de_xuat_g0_g1/v1", "ngay_soan": "YYYY-MM-DD", "nguoi_soan": "<agent>", "cau_hoi": "<một câu>",
   "diem_quyet_dinh": [{"cau_hoi", "lua_chon": [{"ten", "he_qua"}, …], "khuyen_nghi", "ly_do"}],
   "ly_do_khong_co_diem_quyet_dinh": "<chỉ khi danh sách trên để trống; bác sĩ đọc câu này trên phiếu>",
   "G0": {"<khoá>": {"gia_tri": …, "can_cu": ["PMID 123", "chuẩn: STROBE mục 6", …], "lua_chon_khac": "…",
                     "bac_si_kiem": "<câu hỏi đúng/sai mà chỉ bác sĩ trả lời được>"}, …},
   "G1": {…}}
Căn cứ nhận: `PMID <số>` · `DOI <mã>` (thuộc nền bằng chứng của đề tài, hoặc đã kiểm sạch bằng
`check_citations.py --study`) · `tệp: <đường dẫn có thật>` · `lời bác sĩ: «…»` · `chuẩn: <tên>` · `giả định: <…>` (bắt
buộc kèm `bac_si_kiem`).

BỐN LỆNH:
  mau    in khuôn trống (chỉ đọc).
  kiem   kiểm căn cứ + CHẤM THỬ trên bản sao tạm bằng đúng bộ chấm G0/G1, như thể bác sĩ đã chốt (chỉ đọc).
  phieu  kiem đạt thì ghi phiếu đọc `PHIEU_CHOT_G0_G1_<mã>.md` + `.docx`.
  chot   CHỈ BÁC SĨ tự chạy ở terminal: hỏi từng dữ kiện, ngày tự tra WHO ICTRP (và PROSPERO), rồi DONG-Y. Ghi G0 → dựng
         lại A1 → chấm → ghi G1 → sinh đề cương → chấm. Cổng nào không đạt thì HOÀN NGUYÊN toàn bộ.

Mã thoát: 0 đạt/đã chốt · 1 chưa đạt hoặc bác sĩ không đồng ý · 2 không đo được · 3 tham số sai hoặc không có terminal.
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):  # Windows cp1252 làm hỏng print() tiếng Việt — ép UTF-8
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import doi_chieu_nguon_g0 as DCN  # noqa: E402
import g0_quality_gate as G0Q  # noqa: E402
import g0_tong_hop as GT  # noqa: E402
import g1_quality_gate as G1Q  # noqa: E402
import gate_contract as GC  # noqa: E402
import pii_van_ban as PII  # noqa: E402
import skill_standards as S  # noqa: E402
import xac_nhan_lai_cong as XNL  # noqa: E402

SCHEMA = "de_xuat_g0_g1/v1"
TEP = "DE_XUAT_G0_G1_{study}.json"
PHIEU = "PHIEU_CHOT_G0_G1_{study}.md"
BIEN_NHAN = "CHOT_G0_G1.jsonl"
CAU_DONG_Y = XNL.CAU_DONG_Y
CAN_KIEM = "Cần bác sĩ kiểm chứng."
DAT = {"G0": G0Q.STATUS_CONFIRMED, "G1": G1Q.STATUS_CONFIRMED}

# Khoá chỉ NGƯỜI ghi: cờ xác nhận, vai, thời điểm, dấu vân tay, ngày tự tra sổ đăng ký.
KHOA_CUA_NGUOI = {"G0": G0Q._KHOA_XAC_NHAN_G0 | {"registry_manual_checked"}, "G1": G1Q._KHOA_XAC_NHAN_G1}
CO_XAC_NHAN = {"G0": ("pico_confirmed", "evidence_reviewed_confirmed"),
               "G1": ("design_confirmed", "protocol_core_confirmed", "bias_controls_confirmed", "feasibility_confirmed",
                      "evidence_review_confirmed")}
# Khoá hợp lệ ngoài khuôn `gate_contract._GATE_PARAMS_SKELETON` mà bộ chấm/bộ sinh của cổng có đọc.
KHOA_THEM = {
    "G0": {k for khung in G0Q.KHUNG_CAU_HOI.values() for k, _ in khung} | {
        "khung_cau_hoi", "bo_ket_cuc_cot_loi", "ket_cuc_quan_trong_voi_nguoi_benh"},
    "G1": {"aim", "bias_controls", "association_measures", "non_response_plan", "sampling_design", "matching_type",
           "out_of_scope", "reporting_extensions", "mo_dun_chuyen_biet", "masking", "gioi_tinh"},
}
# Đổi truy vấn là đổi NỀN BẰNG CHỨNG: phải tra lại trước khi soạn, không nằm trong tệp đề xuất.
KHOA_TRUY_VAN = {"query_en", "khai_niem_tim_kiem"}
# Khả thi, đạo đức, nơi thực hiện, thời gian, nhân lực, kinh phí: chỉ bác sĩ biết đúng hay sai tại đơn vị mình.
PHAI_HOI_BAC_SI = {"G0": ("finer_feasible", "finer_ethical"), "G1": ("setting", "study_period", "team_roles", "budget")}
NHAN = {
    "population": "Quần thể (P)", "intervention": "Can thiệp / phơi nhiễm (I/E)", "comparison": "So sánh (C)",
    "outcomes": "Các kết cục (O)", "primary_outcome": "Kết cục chính", "primary_outcome_measure": "Cách đo",
    "primary_outcome_timepoint": "Thời điểm đo", "hypothesis_h0": "Giả thuyết H0", "hypothesis_h1": "Giả thuyết H1",
    "expected_direction": "Chiều kỳ vọng", "test_type": "Loại kiểm định", "question_type": "Loại câu hỏi",
    "descriptive_justification": "Vì sao chỉ mô tả", "finer_feasible": "Khả thi (F)", "finer_interesting": "Đáng quan "
    "tâm (I)", "finer_novel": "Tính mới (N)", "finer_ethical": "Đạo đức (E)", "finer_relevant": "Thiết thực (R)",
    "novelty_justification": "Biện minh tính mới", "registry_overlap_assessment": "Chồng lấn với đề tài đang đăng ký",
    "khung_cau_hoi": "Khung câu hỏi", "bo_ket_cuc_cot_loi": "Bộ kết cục cốt lõi (COMET)",
    "ket_cuc_quan_trong_voi_nguoi_benh": "Vì sao kết cục quan trọng với người bệnh", "design": "Thiết kế",
    "design_rationale": "Lý do chọn thiết kế", "aim": "Mục tiêu chung", "objectives": "Mục tiêu cụ thể",
    "research_question": "Câu hỏi nghiên cứu", "secondary_outcomes": "Kết cục phụ",
    "inclusion_criteria": "Tiêu chuẩn chọn", "exclusion_criteria": "Tiêu chuẩn loại", "setting": "Nơi thực hiện",
    "study_period": "Thời gian", "intervention_or_exposure": "Can thiệp / biến giải thích", "comparator": "Đối chứng",
    "recruitment_strategy": "Cách chọn mẫu", "follow_up_schedule": "Lịch theo dõi", "team_roles": "Nhân lực",
    "data_collection_method": "Cách thu thập", "background_problem": "Đặt vấn đề", "evidence_summary": "Tóm tắt bằng "
    "chứng", "knowledge_gap": "Khoảng trống", "benefit_risk_rationale": "Lợi ích và nguy cơ",
    "study_schema_timeline": "Trình tự và mốc", "critical_to_quality": "Yếu tố then chốt về chất lượng",
    "monitoring_plan": "Giám sát", "risk_register": "Sổ rủi ro", "budget": "Kinh phí", "bias_controls": "Kiểm soát "
    "sai lệch", "sampling_design": "Kiểu lấy mẫu", "association_measures": "Thước đo", "non_response_plan": "Không đáp "
    "ứng", "stopping_rescue_rules": "Quy tắc dừng", "intervention_dose_adherence": "Liều / cách đo phơi nhiễm",
    "estimand": "Estimand", "protocol_version": "Phiên bản đề cương", "gioi_tinh": "Giới tính (SAGER 2016)",
}
LY_DO_KHONG_LUA_CHON = "ly_do_khong_co_diem_quyet_dinh"
_PMID = re.compile(r"\bPMID[:\s]*(\d{5,9})\b", re.IGNORECASE)
_DOI = re.compile(r"\b10\.\d{4,9}/[^\s\"'»,;)\]]+", re.IGNORECASE)
_CAN_CU = re.compile(r"^(?:PMID[:\s]*\d{5,9}|DOI[:\s]*10\.\d{4,9}/\S+|tệp:\s*\S.*|lời bác sĩ:\s*«.+»|chuẩn:\s*\S.*"
                     r"|giả định:\s*\S.*)$", re.IGNORECASE | re.DOTALL)


_GACH = ("-", "–", "—")  # ô «không áp dụng» trong bảng (vd đơn giá của khoản tự túc), không phải ô còn trống


class KhongDoDuoc(RuntimeError):
    """Không đo được (thiếu tệp nền, bộ chấm hỏng) — KHÔNG phải «chưa đạt», càng không phải «đạt»."""


# ─────────────────────────────────────────────────────────────────────────── đọc
def _doc(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def tep_nen(out: Path, study: str) -> List[Path]:
    """Tệp mà đề xuất dựa vào: đổi một tệp ⇒ phiếu cũ, phải chấm thử và in lại."""
    return [out / TEP.format(study=study), out / "study_meta.json", out / "G0_pubmed_raw.json",
            out / GT.TEP_TONG_HOP.format(study=study), out / GT.TEP_KHOANG_TRONG.format(study=study)]


def dau_de_xuat(out: Path, study: str) -> str:
    """Dấu của ĐÚNG bộ nội dung bác sĩ đọc trên phiếu; `chot` so lại dấu này trước khi ghi."""
    h = hashlib.sha256()
    for p in tep_nen(out, study):
        nd = b"-" if not p.is_file() else GC.bam_ho_so(p) if p.name == "study_meta.json" else p.read_bytes()
        h.update(p.name.encode() + b"\0" + nd + b"\0")
    return h.hexdigest()[:16]


def khoa_hop_le(cong: str) -> set:
    khuon = set((GC._GATE_PARAMS_SKELETON.get(cong) or {}).keys())
    return (khuon | KHOA_THEM[cong]) - KHOA_CUA_NGUOI[cong] - KHOA_TRUY_VAN


def nen_bang_chung(out: Path, study: str) -> Tuple[set, set]:
    """(PMID, DOI) được phép viện dẫn: nền bằng chứng đề tài (G0_checkpoint, T3, T4) + bài ngoài nền đã kiểm SẠCH bằng
    `check_citations.py --study` (có thật, chưa bị rút) — vd chuẩn báo cáo, bộ kết cục. Còn lại: chưa ai kiểm."""
    pmid: set = set()
    doi: set = set()
    cp = _doc(out / "G0_checkpoint.json") or {}
    pmid |= {str(x) for x in ((cp.get("pubmed_results") or {}).get("all_pmids") or [])}
    for ten in ("G0_checkpoint.json", GT.TEP_TONG_HOP.format(study=study), GT.TEP_KHOANG_TRONG.format(study=study)):
        d = _doc(out / ten)
        for khoa, v in _duyet(d):
            s = str(v)
            if khoa and "pmid" in khoa.lower() and re.fullmatch(r"\d{5,9}", s.strip()):
                pmid.add(s.strip())
            pmid |= set(_PMID.findall(s))
            doi |= {x.rstrip(".").lower() for x in _DOI.findall(s)}
    rut = (_doc(out / "A12_RETRACTION_RECEIPT.json") or {}).get("results") or {}
    goc = (_doc(out / "A12_METADATA_RECEIPT.json") or {}).get("metadata") or {}
    for p, m in goc.items():
        if m.get("status") == "resolved" and (rut.get(p) or {}).get("status") == "ok":
            pmid.add(str(p))
            doi |= {str(m["doi"]).lower()} if m.get("doi") else set()
    return pmid, doi


def _duyet(v: Any, khoa: str = "") -> List[Tuple[str, Any]]:
    """Mọi giá trị lá kèm tên khoá gần nhất (phần tử danh sách mang khoá của danh sách)."""
    if isinstance(v, Mapping):
        return [x for k, w in v.items() for x in _duyet(w, str(k))]
    if isinstance(v, (list, tuple)):
        return [x for w in v for x in _duyet(w, khoa)]
    return [] if v is None else [(khoa, v)]


# ─────────────────────────────────────────────────────────────────────────── kiểm tĩnh
#: Khoảng ngày là khung nghiên cứu, không phải ngày của một người (cùng luật R2 của run_g0_auto.py).
_KHOANG_NGAY = re.compile(r"\b\d{2}[/-]\d{2}[/-](?:19|20)\d{2}\s*(?:[–—-]|đến)\s*\d{2}[/-]\d{2}[/-](?:19|20)\d{2}\b")


def _iso(ngay: str) -> str:
    n, t, nam = re.split(r"[/-]", ngay)
    return f"{nam}-{t}-{n}"


def kiem_tinh(dx: Any, meta: Mapping[str, Any], out: Path, study: str, can_cong: Sequence[str]) -> List[str]:
    """Lỗi của tệp đề xuất trước khi chấm thử: khoá lạ, khoá của người, đè lời bác sĩ, thiếu căn cứ, nguồn ngoài nền."""
    if not isinstance(dx, Mapping):
        return ["tệp đề xuất không phải đối tượng JSON"]
    loi: List[str] = []
    if dx.get("schema") != SCHEMA:
        loi.append(f"schema phải là «{SCHEMA}»")
    for k in ("ngay_soan", "nguoi_soan", "cau_hoi"):
        if not G0Q._present(dx.get(k)):
            loi.append(f"thiếu «{k}»")
    pmid, doi = nen_bang_chung(out, study)
    for cong in can_cong:
        muc = dx.get(cong)
        if not isinstance(muc, Mapping):
            loi.append(f"chưa có đề xuất cho {cong}")
            continue
        dang_co = XNL._gate_params(dict(meta), cong)
        for khoa, o in muc.items():
            loi += [f"{cong}.{khoa}: {x}" for x in _kiem_o(cong, khoa, o, dang_co, out, pmid, doi)]
        for khoa in PHAI_HOI_BAC_SI[cong]:
            o = muc.get(khoa)
            if isinstance(o, Mapping) and not G0Q._present(o.get("bac_si_kiem")):
                loi.append(f"{cong}.{khoa}: thiếu «bac_si_kiem» — dữ kiện này chỉ bác sĩ biết đúng hay sai")
    # Một câu hỏi duy nhất, không nêu lựa chọn, là máy chọn thay chủ nhiệm mà bác sĩ không thấy (23/12/2026).
    if "G0" in can_cong and not dx.get("diem_quyet_dinh") and not G0Q._present(dx.get(LY_DO_KHONG_LUA_CHON)):
        loi.append("chưa nêu điểm quyết định nào: quần thể, kết cục chính, thiết kế thường có hơn một lựa chọn hợp lý "
                   f"— nêu ở «diem_quyet_dinh», hoặc ghi vì sao không có ở «{LY_DO_KHONG_LUA_CHON}»")
    for i, d in enumerate(dx.get("diem_quyet_dinh") or [], 1):
        lc = d.get("lua_chon") if isinstance(d, Mapping) else None
        du = isinstance(lc, list) and len(lc) >= 2 and all(
            isinstance(x, Mapping) and x.get("ten") and x.get("he_qua") for x in lc)
        if not (du and all(d.get(k) for k in ("cau_hoi", "khuyen_nghi", "ly_do"))):
            loi.append(f"điểm quyết định {i}: cần cau_hoi, ít nhất hai lua_chon (ten + he_qua), khuyen_nghi, ly_do")
    if "G0" in can_cong and isinstance(dx.get("G0"), Mapping):
        # Luật chặn định danh của bộ sinh G0 coi ngày lẻ dd/mm/yyyy là nghi ngày sinh: báo sớm, không đợi chấm thử.
        gt = " ".join(str(v) for o in dx["G0"].values() if isinstance(o, Mapping) for _, v in _duyet(o.get("gia_tri")))
        le = GT._NGAY_DD_MM.search(_KHOANG_NGAY.sub(" ", gt))
        if le:
            loi.append(f"G0: ngày «{le.group(0)}» viết dạng {_iso(le.group(0))}; chỉ khoảng ngày mới giữ dd/mm/yyyy")
    chu = {k: dx.get(k) for k in ("cau_hoi", "diem_quyet_dinh", LY_DO_KHONG_LUA_CHON, *can_cong)}
    # Lịch và cửa sổ dữ liệu là nội dung đề cương ⇒ ngày tháng được phép; số điện thoại, email thì không ở bất kỳ ô nào.
    ph = PII.quet_pii_van_ban(chu, che_do=PII.HO_SO) + [
        x for x in PII.quet_pii_van_ban(chu, che_do=PII.CHAT) if "ngày" not in x.loai]
    if ph:
        loi.append(f"có dấu hiệu thông tin định danh: {PII.tom_tat(ph)}")
    return loi


def _kiem_o(cong: str, khoa: str, o: Any, dang_co: Mapping[str, Any], out: Path, pmid: set, doi: set) -> List[str]:
    if khoa in KHOA_CUA_NGUOI[cong]:
        return ["chỉ bác sĩ ghi (qua «chot»), agent không được đề xuất"]
    if khoa in KHOA_TRUY_VAN:
        return ["đổi truy vấn thì tra lại G0 trước (run_g0_auto.py --query-en), không đặt ở đề xuất"]
    if khoa not in khoa_hop_le(cong):
        return ["khoá không có trong hợp đồng của cổng (gõ sai tên?)"]
    if not isinstance(o, Mapping) or "gia_tri" not in o:
        return ["phải là {gia_tri, can_cu, …}"]
    gt, loi = o["gia_tri"], []
    if gt in (None, "", [], {}) or any(G0Q._con_o_trong(x) for _, x in _duyet(gt) if str(x).strip() not in _GACH):
        return ["giá trị còn trống hoặc còn chỗ chờ điền — bỏ khoá này nếu không áp dụng"]
    cu = dang_co.get(khoa)
    if G0Q._present(cu) and cu != gt:
        loi.append("bác sĩ đã ghi giá trị khác ở study_meta — đề xuất không được đè")
    can_cu = o.get("can_cu")
    if not (isinstance(can_cu, list) and can_cu and all(isinstance(x, str) for x in can_cu)):
        return [*loi, "thiếu căn cứ («can_cu» là danh sách, ít nhất một dòng)"]
    for x in (s.strip() for s in can_cu):
        if not _CAN_CU.match(x):
            loi.append(f"căn cứ không đúng khuôn: «{x[:60]}»")
        elif x.lower().startswith("tệp:"):
            ten = x.split(":", 1)[1].strip().split(" — ")[0].strip()
            goc = [(g / ten).resolve() for g in (out, REPO)]
            if not any(p.is_file() and p.is_relative_to(g.resolve()) for p, g in zip(goc, (out, REPO))):
                loi.append(f"căn cứ trỏ tới tệp không có thật: «{ten}»")
        elif x.lower().startswith("giả định:") and not G0Q._present(o.get("bac_si_kiem")):
            loi.append("dựa trên giả định thì phải có «bac_si_kiem»")
    chu = json.dumps([gt, can_cu], ensure_ascii=False)
    la = sorted(set(_PMID.findall(chu)) - pmid)
    if la:
        loi.append(f"PMID ngoài nền bằng chứng và chưa kiểm: {', '.join(la)} — bằng chứng thì đưa vào T3/T4; chuẩn báo "
                   "cáo hay bộ kết cục thì kiểm bằng check_citations.py --study")
    la = sorted({x.rstrip(".").lower() for x in _DOI.findall(chu)} - doi)
    if la:
        loi.append(f"DOI ngoài nền bằng chứng và chưa kiểm: {', '.join(la)}")
    return loi


# ─────────────────────────────────────────────────────────────────────────── áp và chấm
def ap_vao_meta(out: Path, cong: str, muc: Mapping[str, Any], vai: str, ngay_tra: Mapping[str, str]) -> None:
    """Ghi giá trị đề xuất + cờ xác nhận của MỘT cổng vào study_meta.json (dấu vân tay ghi sau, do bộ chấm tính)."""
    goc, meta = XNL._doc_meta(out)
    g = meta.setdefault("gate_params", {}).setdefault(cong, {})
    for khoa, o in muc.items():
        g[khoa] = o["gia_tri"]
    for khoa in CO_XAC_NHAN[cong]:
        g[khoa] = True
    g["reviewed_by_role"] = vai
    if cong == "G0":
        g["registry_manual_checked"] = {"ictrp": ngay_tra.get("ictrp"), "prospero": ngay_tra.get("prospero")}
    van = json.dumps(meta, ensure_ascii=False, indent=2) + ("\n" if goc.endswith(b"\n") else "")
    (out / "study_meta.json").write_text(van, encoding="utf-8", newline="\n")


def _chay_bo_sinh(lenh: Sequence[str], goc: Path) -> Tuple[int, str]:
    r = subprocess.run([sys.executable, "-B", str(TOOLS / lenh[0]), *lenh[1:], "--repo-root", str(goc)], cwd=REPO,
                       env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}, capture_output=True,
                       timeout=900)
    return r.returncode, (r.stdout + b"\n" + r.stderr).decode("utf-8", "replace")


def ap_va_cham(cong: str, study: str, goc: Path, muc: Mapping[str, Any], vai: str, ngay_tra: Mapping[str, str], *,
               ghi: bool, sinh: Callable[[Sequence[str], Path], Tuple[int, str]] = _chay_bo_sinh) -> Dict[str, Any]:
    """Áp đề xuất của một cổng ở `goc`, dựng lại tài liệu cổng, ghi dấu vân tay do bộ chấm tính, trả báo cáo chấm."""
    out = goc / "exports" / study
    ap_vao_meta(out, cong, muc, vai, ngay_tra)
    lenh = (["run_g0_auto.py", "--study", study, "--dung-lai-a1"] if cong == "G0"
            else ["run_g1_auto.py", "--study", study, *([] if ghi else ["--khong-tra-pubmed"])])
    _ma, ra = sinh(lenh, goc)
    rep = XNL.cham(cong, study, out, goc)
    dau = str(rep.get("dau_van_tay_hien_tai") or "")
    if not re.fullmatch(r"[0-9a-f]{8,64}", dau):
        raise KhongDoDuoc(f"bộ chấm {cong} không nêu dấu vân tay; đầu ra bộ sinh: {ra.strip()[-300:]}")
    XNL.ghi_xac_nhan(out, cong, dau, XNL._thoi_diem_bay_gio())
    return XNL.cham(cong, study, out, goc, ghi=ghi)


def _thieu(rep: Mapping[str, Any]) -> List[Dict[str, str]]:
    return [{k: str(r.get(k) or "") for k in ("id", "label", "evidence", "action")}
            for ds in ("automatic_criteria", "human_criteria") for r in rep.get(ds) or [] if r.get("status") != "PASS"]


def cong_can_chot(study: str, goc: Path) -> List[str]:
    """Cổng chưa đạt trong hai cổng; đã đạt thì không đề xuất lại (đổi nội dung đã chốt đi đường CAPA)."""
    out = goc / "exports" / study
    can = []
    for cong in ("G0", "G1"):
        if cong == "G1" and not (out / "G1_checkpoint.json").is_file():
            can.append(cong)
        elif XNL.cham(cong, study, out, goc).get("status") != DAT[cong]:
            can.append(cong)
    return can


def kiem(study: str, goc: Path = REPO, *, sinh: Callable[[Sequence[str], Path], Tuple[int, str]] = _chay_bo_sinh
         ) -> Dict[str, Any]:
    """Kiểm tĩnh rồi chấm thử trên bản sao tạm như thể bác sĩ đã chốt hôm nay. Không ghi gì vào đề tài."""
    out = goc / "exports" / study
    if not (out / "G0_checkpoint.json").is_file() or not (out / "study_meta.json").is_file():
        raise KhongDoDuoc("chưa có nền bằng chứng G0 (G0_checkpoint.json) — chạy chay_xuyen_suot.py với --topic trước")
    _, meta = XNL._doc_meta(out)
    can = cong_can_chot(study, goc)
    kq: Dict[str, Any] = {"schema": SCHEMA, "study": study, "cong": can, "loi": [], "cham_thu": {}, "dat": False,
                          "dau": dau_de_xuat(out, study), "disclaimer": CAN_KIEM}
    if not can:
        kq.update(dat=True, ghi_chu="G0 và G1 đã chốt — không cần đề xuất")
        return kq
    tep = out / TEP.format(study=study)
    if not tep.is_file():
        kq["loi"] = [f"chưa có tệp {tep.name}"]
        return kq
    dx = _doc(tep)
    kq["loi"] = kiem_tinh(dx, meta, out, study, can)
    if kq["loi"]:
        return kq
    hom_nay = date.today().isoformat()
    _dat_ngay_comet(dx, meta, hom_nay)
    with tempfile.TemporaryDirectory(prefix="de-xuat-g0-g1-") as t:
        tam = Path(t)
        XNL._chep_tam(out, study, tam)
        for cong in can:
            rep = ap_va_cham(cong, study, tam, dx[cong], "chủ nhiệm", dict.fromkeys(("ictrp", "prospero"), hom_nay),
                             ghi=False, sinh=sinh)
            kq["cham_thu"][cong] = {"trang_thai": rep.get("status"), "con_thieu": _thieu(rep)}
            if rep.get("status") != DAT[cong]:
                break  # G1 chấm trên G0 chưa đạt chỉ sinh lỗi giả
    kq["dat"] = all((kq["cham_thu"].get(c) or {}).get("trang_thai") == DAT[c] for c in can)
    return kq


# ─────────────────────────────────────────────────────────────────────────── phiếu
def _chu(v: Any) -> str:
    """Giá trị → chữ trong một ô bảng."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "có" if v else "không"
    if isinstance(v, Mapping):
        return "; ".join(f"{k}: {_chu(w)}" for k, w in v.items() if w not in (None, "", [], {}))
    if isinstance(v, (list, tuple)):
        return "<br>".join(f"{i}. {_chu(x)}" for i, x in enumerate(v, 1)) if len(v) > 1 else _chu(v[0]) if v else ""
    return str(v).replace("|", "/").replace("\n", " ").strip()


def noi_dung_chot(dx: Mapping[str, Any], meta: Mapping[str, Any], cong: str) -> Dict[str, Any]:
    """Mọi nội dung mà lần chốt này xác nhận: đề xuất của agent + phần đã ghi sẵn trong hồ sơ đề tài."""
    hop_le, ra = khoa_hop_le(cong), dict(dx.get(cong) or {})
    for k, v in XNL._gate_params(dict(meta), cong).items():
        if k in hop_le and k not in ra and G0Q._present(v):
            ra[k] = {"gia_tri": v, "can_cu": ["đã ghi trong hồ sơ đề tài"]}
    return ra


def _bang(muc: Mapping[str, Any]) -> List[str]:
    from run_g1_auto import _DESIGN_LABEL  # noqa: PLC0415

    ra = ["| Mục | Đề xuất | Căn cứ | Phương án khác |", "|---|---|---|---|"]
    for khoa, o in muc.items():
        gt = _DESIGN_LABEL.get(str(o["gia_tri"]), o["gia_tri"]) if khoa == "design" else o["gia_tri"]
        ra.append(f"| {NHAN.get(khoa, khoa)} | {_chu(gt)} | {_chu(o['can_cu'])} | "
                  f"{_chu(o.get('lua_chon_khac')) or '–'} |")
    return ra


def cau_hoi_bac_si(dx: Mapping[str, Any], can: Sequence[str]) -> List[Tuple[str, str]]:
    """[(mục, câu hỏi đúng/sai)] — đúng những dữ kiện chỉ bác sĩ trả lời được, mỗi câu hỏi một lần."""
    ra: List[Tuple[str, str]] = []
    for cong in can:
        for khoa, o in (dx.get(cong) or {}).items():
            c = _chu(o.get("bac_si_kiem")) if isinstance(o, Mapping) else ""
            if c and c not in [x[1] for x in ra]:
                ra.append((f"{cong} · {NHAN.get(khoa, khoa)}", c))
    return ra


def can_prospero(dx: Mapping[str, Any], meta: Mapping[str, Any]) -> bool:
    tk = ((dx.get("G1") or {}).get("design") or {}).get("gia_tri") or XNL._gate_params(dict(meta), "G1").get("design")
    return isinstance(tk, str) and S.ma_thiet_ke_chuoi(tk) == "sr_ma"


def can_comet(dx: Mapping[str, Any], meta: Mapping[str, Any]) -> bool:
    """Tra COMET là việc của bác sĩ (G0-HUMAN-09, máy không gọi COMET) ⇒ lệnh chốt hỏi ngày bác sĩ tra, trừ khi hồ sơ
    đã có hoặc khung câu hỏi không có kết cục để đối chiếu. Trước 27/12/2026 ngày agent tra thay trên PubMed vào hồ sơ
    dưới tên «tra COMET»."""
    gt = ((dx.get("G0") or {}).get("bo_ket_cuc_cot_loi") or {}).get("gia_tri")
    return (isinstance(gt, Mapping) and gt.get("ket_qua") != "khong_ap_dung"
            and not G0Q._present(XNL._gate_params(dict(meta), "G0").get("bo_ket_cuc_cot_loi")))


def _ket_qua_comet(dx: Mapping[str, Any]) -> str:
    kq = dx["G0"]["bo_ket_cuc_cot_loi"]["gia_tri"].get("ket_qua")
    return G0Q.KET_QUA_COT_LOI.get(kq) or "chưa ghi kết quả"


def _dat_ngay_comet(dx: Mapping[str, Any], meta: Mapping[str, Any], ngay: Optional[str]) -> None:
    """Thay ngày agent ghi bằng ngày bác sĩ tra; None ⇒ bỏ hẳn, để phiếu không in ngày của máy."""
    if can_comet(dx, meta):
        gt = dx["G0"]["bo_ket_cuc_cot_loi"]["gia_tri"]
        gt.pop("ngay_tra", None)
        if ngay:
            gt["ngay_tra"] = ngay


def lenh_chot(study: str, goc: Path = REPO) -> str:
    return f"python3 \"{TOOLS / Path(__file__).name}\" chot --study {study}" + (
        "" if goc == REPO else f" --goc \"{goc}\"")


def dung_phieu(study: str, goc: Path, kq: Mapping[str, Any]) -> str:
    out = goc / "exports" / study
    dx, meta = _doc(out / TEP.format(study=study)), _doc(out / "study_meta.json") or {}
    t3, t4 = (_doc(out / t.format(study=study)) or {} for t in (GT.TEP_TONG_HOP, GT.TEP_KHOANG_TRONG))
    can, so = kq["cong"], iter(range(1, 20))
    _dat_ngay_comet(dx, meta, None)

    def muc(ten: str) -> str:
        return f"## {next(so)}. {ten}"

    d = [f"# Phiếu chốt câu hỏi và đề cương lõi — {meta.get('title') or study}", "",
         f"Dấu của bản đang đọc: `{kq['dau']}`. Soạn {dx.get('ngay_soan')} bởi {dx.get('nguoi_soan')}. Đây là đề xuất; "
         "chưa có gì được ghi vào đề tài.", "", muc("Câu hỏi nghiên cứu"), "", f"**{_chu(dx.get('cau_hoi'))}**", ""]
    dq = dx.get("diem_quyet_dinh") or []
    if dq:
        d += [muc("Điểm cần bác sĩ quyết"), "", "| Câu hỏi | Các lựa chọn và hệ quả | Khuyến nghị | Lý do |",
              "|---|---|---|---|"]
        for x in dq:
            lc = "<br>".join(f"{_chu(y['ten'])}: {_chu(y['he_qua'])}" for y in x["lua_chon"])
            d.append(f"| {_chu(x['cau_hoi'])} | {lc} | {_chu(x['khuyen_nghi'])} | {_chu(x['ly_do'])} |")
        d += ["", "Muốn chọn khác khuyến nghị: nói với Claude, đề xuất và phiếu được soạn lại trước khi chốt.", ""]
    elif G0Q._present(dx.get(LY_DO_KHONG_LUA_CHON)):
        d += [muc("Điểm cần bác sĩ quyết"), "", f"Không có. Lý do: {_chu(dx.get(LY_DO_KHONG_LUA_CHON))}", ""]
    hoi = cau_hoi_bac_si(dx, can)
    if hoi:
        d += [muc("Dữ kiện chỉ bác sĩ biết"), "", "Lệnh chốt sẽ hỏi lại từng câu; sai một câu thì không ghi gì.", "",
              "| # | Mục | Câu hỏi |", "|---|---|---|"]
        d += [*[f"| {i} | {a} | {b} |" for i, (a, b) in enumerate(hoi, 1)], ""]
    d += [muc("Bằng chứng và khoảng trống"), ""]
    # 27/12/2026: bỏ sót nhánh tìm không lọc nên phiếu ghi «4 không liên quan» trong khi hồ sơ đã sàng 107 bài.
    sang = [x for k, x in _duyet({k: t3.get(k) for k in DCN.NHOM_BANG}) if k == "lien_quan" and x in GT.LIEN_QUAN]
    if sang:
        d.append("Bài đã sàng: " + ", ".join(f"{sang.count(k)} {GT.NHAN_LIEN_QUAN[k]}" for k in GT.LIEN_QUAN) + ".")
    d += [f"Khoảng trống: {_chu(t4.get('phat_bieu_khoang_trong')) or 'chưa có'}", ""]
    gl = [x for x in t4.get("guideline_lien_quan") or [] if isinstance(x, Mapping)]
    if gl:
        d += ["| Hướng dẫn liên quan | Năm | Nguồn |", "|---|---|---|",
              *[f"| {_chu(x.get('ten'))} | {_chu(x.get('nam'))} | {_chu(x.get('nguon'))} |" for x in gl[:12]], ""]
    if "G0" in can:
        d += [muc("Câu hỏi nghiên cứu (G0)"), "", *_bang(noi_dung_chot(dx, meta, "G0")), ""]
    if "G1" in can:
        d += [muc("Thiết kế và đề cương lõi (G1)"), "", *_bang(noi_dung_chot(dx, meta, "G1")), ""]
    if "G0" in can:
        d += [muc("Bác sĩ tự tra trước khi chốt"), "",
              "- WHO ICTRP (https://trialsearch.who.int/): có đề tài trùng đang chạy không. Lệnh chốt hỏi ngày tra.",
              *(["- PROSPERO (https://www.crd.york.ac.uk/prospero/): có tổng quan trùng không. Lệnh chốt hỏi ngày tra."]
                if can_prospero(dx, meta) else []),
              *([f"- COMET (https://www.comet-initiative.org/Studies): bệnh này đã có bộ kết cục cốt lõi chưa. Đề xuất "
                 f"đang ghi «{_ket_qua_comet(dx)}»; tra ra khác thì nói với Claude, đừng chốt. Lệnh chốt hỏi ngày tra."]
                if can_comet(dx, meta) else []), ""]
    d += [muc("Chốt"), "", "Máy đã chấm thử bằng bộ chấm của cổng: " + ", ".join(
        f"{c} đạt" for c in can) + " nếu mọi dữ kiện chỉ bác sĩ biết đều đúng. "
          "Bác sĩ chốt ngay trên bản đồ 3D bằng nút «Điền phiếu chốt», hoặc tự chạy ở Terminal:", "",
          "```bash", lenh_chot(study, goc), "```", "", CAN_KIEM, ""]
    return "\n".join(d)


def ghi_phieu(study: str, goc: Path, kq: Mapping[str, Any]) -> List[Path]:
    out = goc / "exports" / study
    p = out / PHIEU.format(study=study)
    van = dung_phieu(study, goc, kq)
    p.write_text(van, encoding="utf-8", newline="\n")
    ra = [p]
    try:
        import md2docx_vn  # noqa: PLC0415

        md2docx_vn.markdown_to_docx(van, p.with_suffix(".docx"))
        ra.append(p.with_suffix(".docx"))
    except Exception as exc:  # noqa: BLE001 — thiếu python-docx ⇒ vẫn có bản .md, nói rõ
        print(f"ⓘ không xuất được bản Word của phiếu ({type(exc).__name__}); bản .md vẫn đủ")
    return ra


# ─────────────────────────────────────────────────────────────────────────── chốt (chỉ người)
def _chup(out: Path) -> Dict[Path, bytes]:
    return {p: p.read_bytes() for p in out.glob("*") if p.is_file() and (p.name == "study_meta.json"
                                                                         or p.name.startswith(("G0_", "G1_")))}


def _hoan_nguyen(out: Path, cu: Mapping[Path, bytes]) -> None:
    for p in _chup(out):
        if p not in cu:
            p.unlink()
    for p, d in cu.items():
        p.write_bytes(d)


def _hoi_ngay(nhap: Callable[[str], str], ten: str) -> Optional[str]:
    s = str(nhap(f"Ngày bác sĩ tự tra {ten} (YYYY-MM-DD, hoặc «hom nay»; bỏ trống = chưa tra): ")).strip().lower()
    s = date.today().isoformat() if s in ("hom nay", "hôm nay") else s
    try:
        return s if date.fromisoformat(s) <= date.today() else None
    except ValueError:
        return None


def chot(study: str, goc: Path = REPO, *, vai: str = "chủ nhiệm", nhap: Callable[[str], str] = input,
         sinh: Callable[[Sequence[str], Path], Tuple[int, str]] = _chay_bo_sinh) -> int:
    """Luồng bác sĩ tự chạy: phiếu còn đúng → chấm thử lại → trả lời từng dữ kiện → DONG-Y → ghi → chấm → hoàn nguyên
    nếu chưa đạt."""
    out = goc / "exports" / study
    if vai not in G0Q._REVIEW_ROLES or vai not in G1Q._REVIEW_ROLES:
        print(f"Vai «{vai}» không được chốt G0–G1; dùng «chủ nhiệm» hoặc «nhà phương pháp».")
        return 3
    p = out / PHIEU.format(study=study)
    if not p.is_file() or f"`{dau_de_xuat(out, study)}`" not in p.read_text(encoding="utf-8"):
        print("Phiếu chưa có hoặc đã cũ so với đề xuất ⇒ chưa chốt. Dựng lại phiếu, đọc bản mới rồi chốt.")
        return 1
    print("Đang chấm thử lại…")
    kq = kiem(study, goc, sinh=sinh)
    if not kq["cong"]:
        print("G0 và G1 đã chốt từ trước — không có gì để ghi.")
        return 0
    if not kq["dat"]:
        in_ket_qua(kq)
        return 1
    dx, meta, can = _doc(out / TEP.format(study=study)), _doc(out / "study_meta.json"), kq["cong"]
    print(f"\nPhiếu đã đọc: {p}\nCâu hỏi: {_chu(dx.get('cau_hoi'))}\n")
    tra_loi = []
    for i, (muc, cau) in enumerate(cau_hoi_bac_si(dx, can), 1):
        t = str(nhap(f"{i}. [{muc}] {cau}\n   gõ «dung» hoặc «sai»: ")).strip().lower()
        if t not in ("dung", "đúng"):
            print("Chưa đúng ⇒ KHÔNG ghi gì. Nói lại cho Claude dữ kiện đúng để soạn lại đề xuất và phiếu.")
            return 1
        tra_loi.append({"muc": muc, "cau_hoi": cau, "tra_loi": "đúng"})
    ngay: Dict[str, str] = {}
    if "G0" in can:
        for khoa, ten in (("ictrp", "WHO ICTRP"), *((("prospero", "PROSPERO"),) if can_prospero(dx, meta) else ()),
                          *((("comet", "COMET"),) if can_comet(dx, meta) else ())):
            n = _hoi_ngay(nhap, ten)
            if not n:
                print(f"Chưa có ngày tra {ten} hợp lệ ⇒ KHÔNG ghi gì. Tra xong rồi chạy lại lệnh này.")
                return 1
            ngay[khoa] = n
    if str(nhap(f"\nTôi ({vai}) đã đọc phiếu, gồm phần bằng chứng và khoảng trống, và chốt {' + '.join(can)}. Gõ "
                f"{CAU_DONG_Y} để ghi: ")).strip() != CAU_DONG_Y:
        print("Không gõ đúng câu xác nhận ⇒ KHÔNG ghi gì.")
        return 1
    _dat_ngay_comet(dx, meta, ngay.get("comet"))
    cu, dau = _chup(out), {}
    try:
        for cong in can:
            rep = ap_va_cham(cong, study, goc, dx[cong], vai, ngay, ghi=True, sinh=sinh)
            if rep.get("status") != DAT[cong]:
                raise KhongDoDuoc(f"{cong} chấm trên tệp thật chưa đạt: " + "; ".join(
                    f"{x['id']} {x['evidence']}" for x in _thieu(rep)[:4]))
            dau[cong] = rep.get("dau_van_tay_hien_tai")
    except BaseException as exc:
        _hoan_nguyen(out, cu)
        if not isinstance(exc, (KhongDoDuoc, XNL.KhongDoDuoc, OSError, subprocess.SubprocessError)):
            raise
        print(f"⛔ {exc}\n⇒ ĐÃ HOÀN NGUYÊN toàn bộ tệp G0/G1 và study_meta.json.")
        return 1
    bien = {"thoi_diem": XNL._thoi_diem_bay_gio(), "cong": can, "vai": vai, "dau_de_xuat": kq["dau"],
            "dau_van_tay": dau, "tra_loi": tra_loi, "ngay_tra": ngay, "nguoi_soan": dx.get("nguoi_soan"),
            "khai_bao_ai": "agent Claude soạn đề xuất câu hỏi và đề cương lõi; bác sĩ đọc, trả lời từng dữ kiện "
                           "và chốt", "cong_cu": "tools/de_xuat_g0_g1.py"}
    with (out / BIEN_NHAN).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(bien, ensure_ascii=False) + "\n")
    print(f"✅ Đã chốt {' + '.join(can)}. Biên nhận: exports/{study}/{BIEN_NHAN}.\nBước kế: python3 "
          f"\"{TOOLS / 'chay_xuyen_suot.py'}\" chay --study {study}\n{CAN_KIEM}")
    return 0


# ─────────────────────────────────────────────────────────────────────────── in, CLI
def khuon(study: str) -> Dict[str, Any]:
    o = {"gia_tri": None, "can_cu": [], "lua_chon_khac": ""}
    ra: Dict[str, Any] = {"schema": SCHEMA, "ngay_soan": date.today().isoformat(), "nguoi_soan": "", "cau_hoi": "",
                          "diem_quyet_dinh": [], LY_DO_KHONG_LUA_CHON: ""}
    for cong in ("G0", "G1"):
        ra[cong] = {k: ({**o, "bac_si_kiem": ""} if k in PHAI_HOI_BAC_SI[cong] else dict(o))
                    for k in [*(x for x in GC._GATE_PARAMS_SKELETON[cong] if x in khoa_hop_le(cong)),
                              *sorted(KHOA_THEM[cong] - set(GC._GATE_PARAMS_SKELETON[cong]))]}
    return ra


def in_ket_qua(kq: Mapping[str, Any]) -> None:
    if kq.get("ghi_chu"):
        print(f"✅ {kq['ghi_chu']}")
    for x in kq["loi"]:
        print(f"🔴 {x}")
    for cong, c in kq["cham_thu"].items():
        print(f"{'✅' if c['trang_thai'] == DAT[cong] else '🔴'} chấm thử {cong}: {c['trang_thai']}")
        for x in c["con_thieu"]:
            print(f"   - {x['id']} {x['label']}: {x['evidence']}")
    print(CAN_KIEM)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đề xuất, chấm thử, in phiếu và (bác sĩ) chốt G0–G1. " + CAN_KIEM)
    sub = ap.add_subparsers(dest="lenh", required=True)
    for ten, mo_ta in (("mau", "in khuôn tệp đề xuất"), ("kiem", "kiểm căn cứ và chấm thử, không ghi"),
                       ("phieu", "chấm thử đạt thì ghi phiếu"), ("chot", "CHỈ bác sĩ tự chạy ở terminal")):
        p = sub.add_parser(ten, help=mo_ta)
        p.add_argument("--study", required=True)
        p.add_argument("--goc", type=Path, default=REPO, help="thư mục chứa exports/ (mặc định: repo này)")
        if ten == "kiem":
            p.add_argument("--json", action="store_true")
        if ten == "chot":
            p.add_argument("--vai", default="chủ nhiệm", help="«chủ nhiệm» (mặc định) hoặc «nhà phương pháp»")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 3 if e.code else 0
    goc = a.goc.expanduser().resolve()
    if not re.fullmatch(r"[\w\-]+", a.study):
        print("Mã đề tài chỉ gồm chữ, số, «-», «_».", file=sys.stderr)
        return 3
    if a.lenh == "mau":
        print(json.dumps(khuon(a.study), ensure_ascii=False, indent=1))
        return 0
    try:
        if a.lenh == "chot":
            if not sys.stdin.isatty():
                print("Từ chối: «chot» chỉ chạy ở terminal có người gõ (agent/pipe không được chốt thay bác sĩ).",
                      file=sys.stderr)
                return 3
            return chot(a.study, goc, vai=a.vai)
        kq = kiem(a.study, goc)
        if a.lenh == "phieu" and kq["dat"] and kq["cong"]:
            print("📄 Phiếu chốt: " + " · ".join(str(x) for x in ghi_phieu(a.study, goc, kq)))
    except (KhongDoDuoc, XNL.KhongDoDuoc, subprocess.TimeoutExpired) as e:
        print(f"⚪ KHÔNG ĐO ĐƯỢC: {e}. «Không đo được» không phải «đạt». {CAN_KIEM}", file=sys.stderr)
        return 2
    if getattr(a, "json", False):
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        in_ket_qua(kq)
    return 0 if kq["dat"] else 1


if __name__ == "__main__":
    import moi_truong_venv as _MV  # thiếu thư viện ⇒ chạy lại bằng ~/.ebm-venv

    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
