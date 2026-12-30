#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quyet_dinh_da_chot.py — RÚT quyết định ĐÃ CHỐT ở cổng trước để cổng sau (G7 · G9 · G10) không hỏi lại.

Vì sao (bác sĩ 16/11/2026, «Hãy hoàn thiện vấn đề giả lập»): giả lập trọn vòng đề tài thuần tập đo được lỗi lớn nhất còn
lại không phải cổng chặn sai mà là cổng sau HỎI LẠI điều đã chốt — G10 bắt PI khai lại 21 khoá (phân tích chính SAP §4,
dữ liệu thiếu §6, khung bảng §11, miễn ICF và phiên bản đề cương ở G2, quản trị dữ liệu G5, tác giả G7, phơi nhiễm/hiệp
biến/nguồn đo của ma trận…), G7 để trống 14 ô có sẵn ở G1/SAP. Bộ dựng mỗi cổng chỉ đọc khoá cấp cao của study_meta.

Nguyên tắc:
  • chỉ ĐỌC; không ghi study_meta.json, không ghi checkpoint;
  • chỉ LẤP khoá còn TRỐNG — khoá PI đã khai (kể cả để ghi đè có chủ ý) luôn thắng;
  • giá trị còn ô trống («[CẦN…]», ô gạch dưới…) ⇒ bỏ, không chép ô trống sang cổng sau;
  • văn bản mang nhãn nguồn «(… — đã chốt ở …)» để người đọc truy ngược; nguồn từng khoá ở `nguon`.

Nguồn: SAP G4 (§2/§4/§6/§7/§9/§10/§11) · gate_params.G1/G2/G7 · G5 (khoá dữ liệu, hồ sơ vận hành, nhập kép) ·
`_ma-tran-muc-tieu-bien.csv` (G3) · `_quy-trinh-du-lieu.csv` (quy trình dữ liệu đã chốt ở giai đoạn 5) ·
`DE_CUONG_NOP_HOI_DONG_<mã>.md` do người viết (đăng ký, phổ biến kết quả, tài liệu tiếng Việt).

Dùng:
  python3 tools/quyet_dinh_da_chot.py --study <mã> [--json]     # xem khoá sẽ được lấp + nguồn (không ghi gì)
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import chuan_trinh_bay as CTB  # noqa: E402
import hop_dong_sap as HD  # noqa: E402 — bộ đọc SAP duy nhất

KHOA_NGUON = "_nguon_quyet_dinh_da_chot"
# Chú thích soạn thảo mà run_g4_auto gắn sau dòng SAP điền sẵn («*(điền sẵn từ quyết định đã chốt — thống kê viên/PI
# sửa nếu cần)*»). Không phải nội dung kết cục: G7 không chép vào bản nộp, G8 và nhất quán xuyên cổng bỏ khi so — MỘT
# mẫu dùng chung (16/11/2026: G7 bỏ còn G8 so nguyên dòng ⇒ G8-AUTO-05 chặn nhầm «kết cục chính vắng trong bản thảo»).
# 23/11/2026: mẫu sống ở bộ đọc SAP duy nhất (hop_dong_sap) — đây là bí danh.
GHI_CHU_DIEN_SAN_RE = HD.GHI_CHU_DIEN_SAN_RE
#: vai của ma trận G3 mà cột «công cụ» chứa ĐỊNH NGHĨA chứ không phải nguồn đo (`dinh_nghia_thay_the.VAI_TRO`, biến
#: tuân thủ đề cương của RCT)
VAI_MANG_DINH_NGHIA = frozenset({"dinh_nghia_thay_the", "tuan_thu_de_cuong"})
#: biến thể KHÔNG có nhóm chứng đồng thời: «phơi nhiễm/yếu tố chính» của ma trận truy xuất G10 là can thiệp G1 (kèm
#: điều kiện so sánh G1 — lần đo lúc vào của trước–sau, ngưỡng p0 của một nhánh); giá trị = tên dùng trong ghi nguồn
_BIEN_THE_YEU_TO_LA_CAN_THIEP = {"before_after": "trước–sau", "single_arm": "một nhánh"}
#: SAP §4 «Trình bày» nêu khoảng tin cậy ở mức KHÁC 95% («KTC 90%», «CI 90 %»)
_KTC_KHAC_95 = re.compile(r"(?:KTC|CI)\s*(?!95)\d{2}\s*%")


# ─────────────────────────────── tiện ích đọc ───────────────────────────────
def _doc(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def khoang_trong_da_chot(meta: Dict[str, Any]) -> Optional[str]:
    """Khoảng trống nghiên cứu do NGƯỜI viết — cùng thứ tự StudySpec/đề cương G10 (evidence_gap · research_gap ·
    G1.knowledge_gap · G0.novelty_justification); None khi chưa ai viết hoặc chỉ còn ô [CẦN …]."""
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    for v in (meta.get("evidence_gap"), meta.get("research_gap"), (gp.get("G1") or {}).get("knowledge_gap"),
              (gp.get("G0") or {}).get("novelty_justification")):
        if isinstance(v, str) and v.strip() and "[CẦN" not in v:
            return v.strip()
    return None


def khoang_trong_cho_van_ban(meta: Dict[str, Any], khoang_trong_g0: Any) -> List[str]:
    """Danh sách khoảng trống để in vào bản thảo/thư ngỏ (16/11/2026, giả lập 15 kịch bản): khoảng trống NGƯỜI viết
    đứng đầu; khi đã có nó thì bỏ dòng máy suy còn ô chờ điền (vd «hệ KHÔNG suy ra được [CẦN BÁC SĨ TỰ XÁC ĐỊNH …]»),
    giữ tín hiệu máy sạch làm tham khảo. Chưa ai viết ⇒ giữ nguyên danh sách G0 (ô [CẦN …] vẫn hỏi PI)."""
    may = [str(x) for x in (khoang_trong_g0 if isinstance(khoang_trong_g0, list) else [khoang_trong_g0])
           if str(x or "").strip()]
    nguoi = khoang_trong_da_chot(meta)
    return may if nguoi is None else [nguoi] + [x for x in may if "[CẦN" not in x]


def _json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(_doc(p) or "{}")
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def _gp(meta: Mapping[str, Any], cong: str) -> Dict[str, Any]:
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), Mapping) else {}
    v = gp.get(cong) if isinstance(gp, Mapping) else None
    return dict(v) if isinstance(v, Mapping) else {}


def phe_duyet_kem(out_dir: Path) -> str:
    """«, ngày 11/10/2025; Hội đồng Y đức …» đứng ngay sau số phê duyệt đạo đức trong bài và trong thư gửi tạp chí; phần
    chưa khai thì bỏ. Tạp chí đòi đủ tên hội đồng, số và ngày (25/12/2026: bài từng chỉ in số)."""
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", str(_json(Path(out_dir) / "G2_checkpoint.json").get("g2_approval_date")))
    hanh_chinh = _json(Path(out_dir) / "study_meta.json").get("administrative")
    ten = " ".join(str(hanh_chinh.get("irb_name") or "").split()) if isinstance(hanh_chinh, Mapping) else ""
    return (f", ngày {m[3]}/{m[2]}/{m[1]}" if m else "") + (f"; {ten}" if co_noi_dung(ten) else "")


_AM_TIET_VIET = CTB.AM_TIET_VIET
#: chất, thuốc, thuật ngữ và từ mượn là danh từ chung dù không viết theo âm tiết tiếng Việt ⇒ giữa câu vẫn viết thường
_TU_MUON_CHUNG = frozenset(
    "natri kali canxi calci clo clorua magie magnesi phospho phosphat bicarbonat oxy acid axit alen alel gen "
    "enzym virus cholesterol glucose lactat creatinin creatinine albumin hematocrit bilirubin troponin fibrinogen "
    "insulin vitamin hormon homocystein procalcitonin amylase lipase transaminase aspirin metformin warfarin "
    "heparin digoxin morphin opioid paracetamol corticoid stress test video laser stent catheter vaccin vaccine "
    "marker biomarker robot internet email online web app smartphone chatbot placebo protocol biopsy palindrome "
    "genotype haplotype odds hazard log risk rate ratio bias logistic spline probit logit bootstrap jackknife "
    "kappa alpha beta gamma delta sigma tau lambda meta baseline propensity score per post intention complete "
    "case control cluster cohort trial crossover washout block run sandwich forest funnel plot nomogram lasso "
    "ridge boosting gradient dataset data software "
    "ure urê uric urat globulin transferrin cortisol testosteron testosterone estradiol progesteron progesterone "
    "prolactin melatonin serotonin dopamin collagen lactate ceton keton ketone glycat glycated prothrombin thrombin "
    "interleukin cytokin cytokine eosinophil neutrophil basophil omega ozon ozone zinc botulinum fructose lactose "
    "sucrose adrenalin noradrenalin sulfonylurea methotrexat methotrexate allopurinol colchicin codein tramadol "
    "gabapentin pregabalin".split())
_DUOI_TEN_CHAT = re.compile(
    r"[a-z]*(?:protein|lipid|glycerid|globine?|ferritin|steroid|statin|sartan|pril|olol|dipine?|gliptin|gliflozin|glutide?"
    r"|prazole?|xaban|gatran|cillin|mycin|floxacin|cycline?|azole?|semide?|thiazide?|parine?|zepam|oxetine?|grel"
    r"|lactone?|darone?|olone?|mab|nib|vir|cyte|kinase|transferase|phosphatase)", re.IGNORECASE)
_HAI_CHU_DAU = re.compile(r"\s*([^\W\d_]+(?:[-–/][^\W\d_]+)*)(?:\s+([^\W\d_]+))?")
#: danh từ đứng trước tên riêng («Miền Bắc», «Người Kinh», «Thứ Hai») ⇒ chính nó là từ thường, giữa câu viết thường
_DANH_TU_DUNG_TRUOC = frozenset(
    "miền vùng phía khu tỉnh thành quận huyện xã phường khoa phòng ban viện trường tuyến nhóm người dân tiếng thuốc "
    "thang điểm bệnh giới loại mức kiểu thứ chủ quý tháng mùa đạo hội".split())


def _la_ten_rieng(dau: str, hai: str) -> bool:
    """Cụm mở đầu bằng tên người, tên loài hay tên nơi. Nhận theo hình: chữ đầu không phải âm tiết tiếng Việt cũng không
    phải từ mượn chung («Charlson», «Helicobacter», «Cox»), hoặc hai âm tiết đầu cùng viết hoa («Việt Nam», «Hoa Kỳ»).
    Chữ lạ thì giữ như người khai đã viết: thừa một chữ hoa nhẹ hơn viết sai tên người."""
    la = [m for m in re.split(r"[-–/]", dau) if not _AM_TIET_VIET.fullmatch(m)]
    if la:
        return not any(m.casefold() in _TU_MUON_CHUNG or _DUOI_TEN_CHAT.fullmatch(m) for m in la)
    return (len(hai) > 1 and hai[0].isupper() and hai[1:].islower() and bool(_AM_TIET_VIET.fullmatch(hai))
            and dau.lower() not in _DANH_TU_DUNG_TRUOC)


def ha_chu_dau(cum: Any) -> str:
    """Hạ chữ đầu để ghép cụm vào giữa câu. GIỮ khi từ đầu là chữ viết tắt hoặc tên riêng có chữ hoa hay chữ số bên
    trong («SMS», «HbA1c», «RoB 2», «McNemar», «ĐN2»), là nhãn một chữ cái («A so với B») hay dạng «T-score», hoặc là
    tên riêng («Charlson», «Việt Nam» — `_la_ten_rieng`).

    25/12/2026 (đọc bài gộp mạng lưới như phản biện: «roB 2 hai người độc lập»): sáu hàm hạ chữ ở năm tệp mỗi hàm một
    luật, năm hàm in «hbA1c», «roB 2»; bảy chỗ khác hạ vô điều kiện nên in cả «sMS». Nay một hàm cho mọi nơi."""
    x = str(cum or "")
    tu = x.split(maxsplit=1)[0] if x.strip() else ""
    chu = _HAI_CHU_DAU.match(unicodedata.normalize("NFC", x[:80]))
    if chu and tu[:1].isupper() and _la_ten_rieng(chu[1], chu[2] or ""):
        return x
    if chu and chu[1][1:].islower() and chu[1].casefold() in _TU_MUON_CHUNG:  # «Omega-3», «Interleukin-6»
        return x[:1].lower() + x[1:]
    giu = any(c.isupper() or c.isdigit() for c in tu[1:]) or (tu[:1].isascii() and not tu[1:2].isalpha())
    return x if giu else x[:1].lower() + x[1:]


_GIUA_CAU = re.compile(r"(?:[\w,;)»%`]|(?:biến|định trước|hiệu chỉnh (?:theo|cho)):) \(?$")


def nhan_giua_cau(nhan: Any, truoc: str) -> str:
    """Nhãn biến chèn vào sau `truoc`: giữa câu và đầu danh sách biến («hiệp biến định trước: …») thì hạ chữ đầu của
    từng nhãn; đầu dòng, đầu ô bảng, sau dấu chấm và dấu hai chấm khác thì giữ nguyên.

    25/12/2026 (đọc bài giai thừa và bài sống còn): «hiệu chỉnh theo các hiệp biến định trước Tuổi (năm), Giới»."""
    x = str(nhan or "")
    return " × ".join(map(ha_chu_dau, x.split(" × "))) if _GIUA_CAU.search(truoc) else x


def co_noi_dung(v: Any) -> bool:
    """Giá trị THẬT: không rỗng, không còn ô trống theo hợp đồng chung (placeholder_contract)."""
    if v is None or v is False:
        return False
    if isinstance(v, (list, tuple)):
        return any(co_noi_dung(x) for x in v)
    if isinstance(v, Mapping):
        return any(co_noi_dung(x) for x in v.values())
    t = str(v).strip()
    if not t:
        return False
    try:
        import placeholder_contract as PC  # noqa: PLC0415

        return bool(PC.chu_sach(t).strip()) and not PC.co_o_trong(t)
    except ImportError:  # pragma: no cover - lưới an toàn
        return "[CẦN" not in t.upper() and "___" not in t


# 24/11/2026: SAP G4 đọc qua HỢP ĐỒNG SAP máy đọc (hop_dong_sap) — mô-đun này không còn bộ cắt mục/dò nhãn SAP
# riêng (nhan/gach/bang/dong_gach_co là accessor của hợp đồng).


#: Nguồn đo là thang đo/bộ câu hỏi/PROM ⇒ PI phải khai công cụ ĐÃ KIỂM ĐỊNH. 04/12/2026: «bậc thang» (thiết kế
#: stepped-wedge, «lịch chuyển bậc thang») KHÔNG phải thang đo — trước đây khớp «thang» làm G10 để trống công cụ đo
#: của thử nghiệm bậc thang ⇒ gói không khoá được.
_THANG_DO = re.compile(r"(?<!bậc )thang|bộ câu hỏi|câu hỏi|phỏng vấn|questionnaire|scale|prom|tự điền|tự báo cáo",
                       re.I)


def nguon_la_thang_do(nguon: str) -> bool:
    return bool(_THANG_DO.search(unicodedata.normalize("NFC", str(nguon or ""))))


#: 27/12/2026 (hai đề tài diễn tập có kết cục là số đo): ô «công cụ» của biến máy tính ra mang QUY TẮC TÍNH («Tính từ
#: huyết áp tâm thu tháng 6, ngưỡng 140 mmHg»), không phải nguồn đo. Đề cương từng in quy tắc ấy vào câu «Nguồn số liệu»
#: và câu chọn quần thể từ dữ liệu thường quy; số liệu gốc của biến đã có dòng riêng trong ma trận
_QUY_TAC_TINH = re.compile(r"^\s*(?:máy\s+)?(?:tự\s+)?tính\s+(?:từ|bằng|theo)\b", re.IGNORECASE)


def nguon_la_quy_tac_tinh(nguon: Any) -> bool:
    return bool(_QUY_TAC_TINH.match(unicodedata.normalize("NFC", str(nguon or ""))))


def ma_tran(out_dir: Path, study: str) -> List[Dict[str, str]]:
    """Dòng của ma trận mục tiêu–biến — CHỈ khi ma trận ĐẠT (G3 đã duyệt); vắng/chưa đạt ⇒ []."""
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        if MT.vai_tro_bien(Path(out_dir), study) is None:
            return []
        p = Path(out_dir) / MT.TEP_MA_TRAN
    except Exception:  # noqa: BLE001 — bộ kiểm hỏng ⇒ coi như chưa có ma trận (không đoán)
        return []
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f)]
    except OSError:
        return []


def ngay_duyet(out_dir: Path, cong: str) -> Optional[str]:
    """Ngày (YYYY-MM-DD) của bản ghi APPROVED mới nhất của `cong` trong sổ cái — chỉ ĐỌC, không xác minh chữ ký (đó là
    việc của gate_contract); dùng làm NGÀY hiển thị, không làm bằng chứng phê duyệt."""
    try:
        so = json.loads(_doc(Path(out_dir) / "approval_ledger.json") or "[]")
    except ValueError:
        return None
    ngay = [str(r.get("timestamp_utc") or "")[:10] for r in so if isinstance(r, Mapping)
            and r.get("gate_id") == cong and r.get("decision") == "APPROVED"]
    ngay = [n for n in ngay if re.fullmatch(r"\d{4}-\d{2}-\d{2}", n)]
    return max(ngay) if ngay else None


def quy_trinh(out_dir: Path) -> Dict[str, List[str]]:
    """Quyết định quy trình dữ liệu đã chốt theo mục (`_quy-trinh-du-lieu.csv`); chỉ giá trị không còn ô trống."""
    try:
        import quy_trinh_du_lieu as QT  # noqa: PLC0415

        dong, _loi, _ = QT.doc_bang(Path(out_dir))
    except Exception:  # noqa: BLE001
        return {}
    ra: Dict[str, List[str]] = {}
    for d in dong or []:
        v = str(d.get("gia_tri") or "").strip()
        if co_noi_dung(v):
            ra.setdefault(str(d.get("muc") or "").strip(), []).append(v)
    return ra


# ─────────────────────────────── rút quyết định ───────────────────────────────
def cong_cu_rob(tieu_chi_chon: Any) -> Optional[str]:
    """Công cụ nguy cơ sai lệch theo LOẠI nghiên cứu được đưa vào tổng quan (tiêu chuẩn chọn G1) — chuẩn Cochrane: RCT
    ⇒ RoB 2, chẩn đoán ⇒ QUADAS-3, quan sát ⇒ ROBINS-I/E. Không suy được ⇒ None (để PI chọn). Dùng chung cho phụ lục
    PROSPERO G2 và đề cương G10 (16/11/2026)."""
    ds = tieu_chi_chon if isinstance(tieu_chi_chon, (list, tuple)) else [tieu_chi_chon]
    loai = next((str(x) for x in ds if re.search(r"thử nghiệm|ngẫu nhiên|\bRCT\b|thuần tập|bệnh chứng|quan sát|"
                                                 r"cắt ngang|chẩn đoán", str(x or ""), re.I)), "")
    if re.search(r"ngẫu nhiên|\bRCT\b", loai, re.I):
        return "RoB 2 (Cochrane) cho thử nghiệm ngẫu nhiên"
    if re.search(r"chẩn đoán", loai, re.I):
        return "QUADAS-3"
    if re.search(r"thuần tập|bệnh chứng|quan sát|cắt ngang", loai, re.I):
        return "ROBINS-I (can thiệp) / ROBINS-E (phơi nhiễm)"
    return None


def ma_thiet_ke(out_dir: Path, meta: Mapping[str, Any]) -> Optional[str]:
    """Mã thiết kế chuẩn hoá (cùng bộ giải của StudySpec): khoá PI ghim → G1 → G3 checkpoint."""
    import skill_standards as S  # noqa: PLC0415

    g1 = _json(Path(out_dir) / "G1_checkpoint.json")
    thiet_ke = g1.get("design") if isinstance(g1.get("design"), Mapping) else {}
    tho = (meta.get("design_code") or thiet_ke.get("internal_code") or g1.get("design_code")
           or _json(Path(out_dir) / "G3_checkpoint.json").get("design_code"))
    return S.canonical_design_code(tho) if tho else None


# Thiết kế KHÔNG ước lượng hiệu ứng nhân quả ⇒ «yếu tố nhiễu» không áp dụng (sự thật cấu trúc theo thiết kế, cùng khuôn
# design_specific.not_applicable_rationale của StudySpec). Đề cương G10 từng in «Yếu tố nhiễu: [CẦN BỔ SUNG]» cho chẩn
# đoán/dự báo/tổng quan/định tính/cắt ngang mô tả ⇒ G10-AUTO-09 chặn mà PI không có gì đúng để điền (16/11/2026).
KHONG_NHIEU = {
    "diagnostic": "Không áp dụng — nghiên cứu độ chính xác chẩn đoán không ước lượng hiệu ứng nhân quả; nguồn sai lệch "
                  "(phổ bệnh, xác minh, đọc không mù) trình bày ở mục sai lệch theo QUADAS",
    "prediction": "Không áp dụng — mô hình dự báo dùng yếu tố dự báo định trước, không hiệu chỉnh nhiễu",
    "systematic_review": "Không áp dụng — gộp ở cấp nghiên cứu; nguy cơ sai lệch của từng nghiên cứu đánh giá bằng "
                         "công cụ RoB đã chốt",
    "qualitative": "Không áp dụng — nghiên cứu định tính không ước lượng hiệu ứng",
}


def _kiem_soat_nhieu_pls(hd: Optional[Dict[str, Any]]) -> str:
    """Dòng «Kiểm soát nhiễu» của SAP §5 khi hợp đồng SAP mang khối PLS-SEM — '' khi không có (đọc HỢP ĐỒNG)."""
    if not HD.truong(hd, "pls_sem", "mo_hinh"):
        return ""
    return re.sub(r"^Kiểm soát nhiễu:\s*", "", HD.dong_gach_co(hd, (5,), r"Kiểm soát nhiễu"))


def _tien_to_pls(hd: Optional[Dict[str, Any]]) -> str:
    """Các cấu trúc có đường dẫn ĐI RA trong mô hình cấu trúc PLS-SEM của hợp đồng SAP (tên, mã, chỉ báo) — '' khi
    hợp đồng không mang khối PLS-SEM hợp lệ."""
    mh = HD.truong(hd, "pls_sem", "mo_hinh")
    if not isinstance(mh, dict):
        return ""
    nguon = {a for a, _b in mh.get("duong_dan") or []}
    return "; ".join(f"{c['ten']} (`{c['ma']}`: {', '.join(f'`{m}`' for m in c['muc'])})"
                     for c in mh.get("cau_truc") or [] if c["ma"] in nguon)


def _theo_thiet_ke(out_dir: Path, study: str, meta: Mapping[str, Any], hd: Optional[Dict[str, Any]],
                   dat: Any) -> None:
    """Quyết định ĐẶC THÙ thiết kế đã chốt ở G1/G4 ⇒ khoá StudySpec đòi (X01 · S01 · Q01/Q02 · M01 · D10 · D13) và dòng
    yếu tố nhiễu — PI không khai lại ở G10 (16/11/2026, giả lập trọn vòng 8 thiết kế)."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415
    import gate_contract as GC  # noqa: PLC0415

    ma = ma_thiet_ke(out_dir, meta)
    g1 = _gp(meta, "G1")
    mt = ma_tran(out_dir, study)
    # 05/12/2026: biến thể thiết kế kiểm soát nhiễu bằng thiết kế (ITS) — đi trước mã chuỗi (cohort) vì `dat` giữ giá
    # trị ĐẦU TIÊN; trước bản vá đề cương G10 của ITS còn «Yếu tố nhiễu: [CẦN BỔ SUNG]»
    if BT.nhieu_g10(meta):
        dat("confounders", [BT.nhieu_g10(meta)], "biến thể thiết kế G1 (sự thật cấu trúc)")
    # 05/12/2026 (trước–sau không nhóm chứng, lượt trọn vòng ts2): ma trận không có biến vai trò phơi nhiễm — «yếu tố
    # chính» của ma trận truy xuất G10 là CAN THIỆP, điều kiện so sánh là lần đo lúc vào (G1 đã chốt cả hai); trước bản
    # vá ô này in «[CẦN BỔ SUNG]» (G10-AUTO-09)
    # 08/12/2026 (thử nghiệm một nhánh, lượt trọn vòng mn9): cùng lẽ — không có nhóm chứng, «yếu tố chính» là CAN THIỆP
    # và điều kiện so sánh là ngưỡng không chấp nhận p0 định trước (G1 đã chốt cả hai); trước bản vá ô này in
    # «[CẦN BỔ SUNG]» và gói G10 không khoá được (G10-AUTO-09)
    ma_bt = str(BT.khoi(meta).get("ma") or "")
    if ma_bt in _BIEN_THE_YEU_TO_LA_CAN_THIEP and co_noi_dung(g1.get("intervention_or_exposure")):
        ss = g1.get("comparator")
        dat("exposure", f"Can thiệp: {str(g1['intervention_or_exposure']).rstrip('. ')}"
            + (f" — điều kiện so sánh: {str(ss).rstrip('. ')}" if co_noi_dung(ss) else ""),
            f"G1 (can thiệp và điều kiện so sánh — biến thể {_BIEN_THE_YEU_TO_LA_CAN_THIEP[ma_bt]})")
    # 07/12/2026 (đồng thuận hai phương pháp đo, lượt trọn vòng l5): không có phơi nhiễm — «yếu tố chính» của ma trận
    # truy xuất G10 là PHƯƠNG PHÁP SO SÁNH (vai `phep_do_so_sanh` của ma trận G3); trước bản vá ô này in «[CẦN BỔ SUNG]»
    # (G10-AUTO-09)
    if str(BT.khoi(meta).get("ma") or "") == "method_agreement":
        ss = [r for r in mt if r.get("vai_tro") == "phep_do_so_sanh" and r.get("bien")]
        dat("exposure", "Không có phơi nhiễm — đối chiếu hai phương pháp đo trên cùng người"
            + ("; phương pháp so sánh: " + "; ".join(f"{r.get('khai_niem') or r['bien']} (`{r['bien']}`)" for r in ss)
               if ss else ""), "biến thể đồng thuận G1 + ma trận mục tiêu–biến G3 (phép đo so sánh)")
    if ma == "prediction":
        yt = [r for r in mt if r.get("vai_tro") in ("yeu_to", "hiep_bien") and r.get("khai_niem")]
        dat("confounders", [KHONG_NHIEU[ma] + (f" (yếu tố dự báo: {', '.join(r['khai_niem'] for r in yt)})"
                                               if yt else "")], "thiết kế dự báo (sự thật cấu trúc) + ma trận G3")
        if yt:  # ma trận truy xuất G10: «phơi nhiễm/yếu tố chính» của mô hình dự báo là bộ yếu tố dự báo
            dat("exposure", "Yếu tố dự báo: " + "; ".join(f"{r['khai_niem']} (`{r.get('bien')}`)" for r in yt),
                "ma trận mục tiêu–biến G3 (yếu tố dự báo)")
    elif ma in KHONG_NHIEU:
        dat("confounders", [KHONG_NHIEU[ma]], f"thiết kế {ma} (sự thật cấu trúc)")
    elif ma == "cross_sectional" and _kiem_soat_nhieu_pls(hd):
        # 23/11/2026 (PLS-SEM): cách kiểm soát nhiễu đã chốt ở SAP §5 (G4) — đề cương G10 không để «[CẦN BỔ SUNG]»
        dat("confounders", [_kiem_soat_nhieu_pls(hd)], "SAP §5 (PLS-SEM — kiểm soát nhiễu, đã chốt ở G4)")
        tien_to = _tien_to_pls(hd)
        if tien_to:  # «phơi nhiễm/yếu tố chính» của ma trận truy xuất = các cấu trúc tiền tố của mô hình cấu trúc
            dat("exposure", "Các cấu trúc tiền tố của mô hình cấu trúc: " + tien_to,
                "SAP §4 (PLS-SEM — mô hình cấu trúc đã chốt ở G4)")
    elif ma == "cross_sectional" and GC.sap_declares_proportion(out_dir, study):
        dat("confounders", ["Không áp dụng — mục tiêu mô tả tỷ lệ (SAP §4), không so sánh nhóm"],
            "SAP §4 (ước lượng tỷ lệ — cắt ngang mô tả)")
        mo_ta = [r.get("khai_niem") for r in mt if r.get("vai_tro") == "mo_ta" and r.get("khai_niem")]
        dat("exposure", "Không áp dụng — mục tiêu mô tả tỷ lệ, không có phơi nhiễm so sánh"
            + (f" (biến mô tả: {', '.join(mo_ta)})" if mo_ta else ""), "SAP §4 + ma trận G3 (biến mô tả)")
    ds: Dict[str, str] = {}
    if ma == "diagnostic":
        ng = HD.dong_gach_co(hd, (4, 5), r"ngưỡng|threshold|cut-?off")
        if ng and re.search(r"\d", ng):
            ds["threshold"] = f"{ng} (SAP — đã chốt ở G4)"
    if ma == "systematic_review":
        chon, loai = g1.get("inclusion_criteria"), g1.get("exclusion_criteria")
        if co_noi_dung(chon):
            ds["eligibility"] = ("Tiêu chuẩn chọn: " + "; ".join(map(str, chon if isinstance(chon, list) else [chon]))
                                 + (("; tiêu chuẩn loại: " + "; ".join(map(str, loai if isinstance(loai, list)
                                                                            else [loai]))) if co_noi_dung(loai) else "")
                                 + " (G1 — đã chốt)")
        rob = cong_cu_rob(chon)
        if rob:
            ds["risk_of_bias"] = f"{rob} — suy từ loại nghiên cứu được đưa vào (G1)"
        dat("sampling_sufficiency", "Không tính cỡ mẫu — số nghiên cứu do tìm kiếm hệ thống quyết định (PRISMA 2020); "
                                    "chỉ gộp khi đủ nghiên cứu đồng nhất về lâm sàng–phương pháp",
            "thiết kế tổng quan hệ thống (sự thật cấu trúc)")
    if ma == "qualitative":
        ht = g1.get("central_phenomenon")
        if co_noi_dung(ht):
            dat("exposure", f"Hiện tượng trung tâm: {ht} (G1 — đã chốt; định tính không có phơi nhiễm)",
                "G1 (central_phenomenon)")
        pp_thu = g1.get("data_collection_method")
        if co_noi_dung(pp_thu):
            dat("instrument", {"name": f"Hướng dẫn phỏng vấn theo phương pháp đã chốt ở G1: {pp_thu}",
                               "source": "Bản ghi âm và bản gỡ băng phỏng vấn",
                               "note": "Công cụ định tính (hướng dẫn phỏng vấn), không phải thang đo/PROM — không áp "
                                       "dụng kiểm định COSMIN; câu hỏi cụ thể do nhóm nghiên cứu soạn và thử trước"},
                "G1 (data_collection_method)")
        cm = HD.nhan(hd, 7, "Chiến lược chọn mẫu")
        if cm:
            dat("sampling_strategy", f"{cm} (SAP §7 — đã chốt ở G4)", "SAP §7 (chọn mẫu)")
        at = HD.nhan(hd, 9, "Dependability")
        if at:
            ds["audit_trail"] = f"{at} (SAP §9 — đã chốt ở G4)"
        dat("missing_data_analysis", "Không áp dụng — dữ liệu là bản gỡ băng phỏng vấn, không có biến thiếu cần "
                                     "gán; SAP §6 thay bằng tiêu chí bão hoà dữ liệu",
            "thiết kế định tính (sự thật cấu trúc)")
    if ma == "prediction":
        pp = HD.nhan(hd, 4, "Phương pháp")
        if re.search(r"c-?statistic|discrimination|auc", pp, re.I):
            ds["discrimination"] = "C-statistic (AUC) + KTC 95% (SAP §4 — đã chốt ở G4)"
        hc = HD.dong_gach_co(hd, (4, 5, 9), r"calibration|hiệu chuẩn")
        if hc:
            ds["calibration"] = f"{hc} (SAP — đã chốt ở G4)"
        kd = HD.dong_gach_co(hd, (9, 4), r"bootstrap|validation|kiểm định nội")
        if kd:
            ds["validation"] = f"{kd} (SAP — đã chốt ở G4)"
    pm = HD.nhan(hd, 10, "Phần mềm")
    if pm:
        dat("analysis_software", f"{pm} (SAP §10 — đã chốt ở G4)", "SAP §10")
    if ds:
        dat("design_specific", ds, "G1/SAP G4 (quyết định đặc thù thiết kế)")


def _cau_dau(van: Any, toi_thieu: int = 160) -> str:
    """Các câu ĐẦU của một đoạn văn tới khi đủ `toi_thieu` ký tự — cắt ở dấu kết câu, không cắt giữa câu."""
    ra = ""
    for cau in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-ỸĐ«\"])", " ".join(str(van or "").split())):
        ra = f"{ra} {cau}".strip()
        if len(ra) >= toi_thieu:
            break
    return ra


def tom_tat_de_cuong(out_dir: Path, meta: Mapping[str, Any], hd: Optional[Dict[str, Any]]) -> Optional[str]:
    """Tóm tắt đề cương dựng từ quyết định ĐÃ CHỐT: bối cảnh · mục tiêu · thiết kế · quần thể (G1), cỡ mẫu (G3), kết
    cục chính (G1), phân tích chính (SAP §4). None khi G1 chưa đủ mục tiêu/quần thể/thiết kế — không tóm tắt nửa vời.

    22/12/2026 (diễn tập trọn chuỗi BTM): G10 để «[CẦN BỔ SUNG] tóm tắt» dù mọi vế đã chốt ở cổng trước ⇒ G10-AUTO-09
    chặn gói phát hành và hỏi lại chủ nhiệm."""
    g1 = _gp(meta, "G1")
    cp1, cp3 = _json(Path(out_dir) / "G1_checkpoint.json"), _json(Path(out_dir) / "G3_checkpoint.json")
    muc_tieu = [str(x).strip().rstrip(".") for x in (g1.get("objectives") or []) if co_noi_dung(x)] \
        if isinstance(g1.get("objectives"), (list, tuple)) else []
    tk = cp1.get("design") if isinstance(cp1.get("design"), Mapping) else {}
    if not (muc_tieu and co_noi_dung(g1.get("population")) and co_noi_dung(tk.get("primary"))):
        return None
    phan = []
    if co_noi_dung(g1.get("background_problem")):
        phan.append(f"Bối cảnh: {_cau_dau(g1['background_problem'])}")
    phan.append("Mục tiêu: " + "; ".join(muc_tieu))
    phan.append(f"Thiết kế: {tk['primary']}" + (f", tại {g1['setting']}" if co_noi_dung(g1.get("setting")) else ""))
    phan.append(f"Quần thể: {g1['population']}")
    n = cp3.get("confirmed_n") or cp3.get("n_adjusted")
    if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0:
        phan.append(f"Cỡ mẫu: {int(n)}")
    kc = g1.get("primary_outcome")
    ten_kc = kc.get("name") if isinstance(kc, Mapping) else kc
    if co_noi_dung(ten_kc):
        phan.append(f"Kết cục chính: {ten_kc}")
    pp = HD.nhan(hd, 4, "Phương pháp")
    if co_noi_dung(pp):
        phan.append(f"Phân tích chính: {pp}")
    return " ".join(x.rstrip(" .;") + "." for x in phan)


def _da_khai(meta: Mapping[str, Any], khoi: str, *truong: str) -> bool:
    """Chủ nhiệm đã khai một trong `truong` ở khối `khoi` của study_meta (vd `bias.risks`) — máy không lấp khoá cấp cao
    cùng nghĩa: bộ dựng đề cương đọc khoá cấp cao TRƯỚC nên lấp vào là đè lời chủ nhiệm."""
    v = meta.get(khoi)
    return isinstance(v, Mapping) and any(co_noi_dung(v.get(t)) for t in truong)


def _tu_g1_cho_studyspec(out_dir: Path, meta: Mapping[str, Any], g1: Mapping[str, Any], cong_cu: List[str],
                         hd: Optional[Dict[str, Any]], dat: Any) -> None:
    """Sai lệch · hạn chế · tiến độ · khung lý thuyết · tóm tắt — StudySpec (D14/D16/D17) và G10 đọc khoá cấp cao, nội
    dung đã chốt ở `gate_params.G1`/G3 (22/12/2026, diễn tập trọn chuỗi BTM: G10-AUTO-06 chặn vì hỏi lại đúng các mục
    này)."""
    sl = [x for x in (g1.get("bias_controls") or []) if isinstance(x, Mapping) and co_noi_dung(x.get("sai_lech"))] \
        if isinstance(g1.get("bias_controls"), (list, tuple)) else []
    if sl and not _da_khai(meta, "bias", "risks"):
        dat("bias_risks", "; ".join(str(x["sai_lech"]).strip() for x in sl), "G1 (bias_controls)")
    kc = [f"{str(x['sai_lech']).strip()}: {str(x['bien_phap']).strip().rstrip('.')}" for x in sl
          if co_noi_dung(x.get("bien_phap"))]
    # biện pháp phải phủ MỌI nguồn sai lệch — thiếu một dòng thì để trống, không báo «đã có biện pháp»
    if sl and len(kc) == len(sl) and not _da_khai(meta, "bias", "mitigations"):
        dat("bias_controls", "; ".join(kc), "G1 (bias_controls)")
    hc = [str(x["sai_lech"]).strip() + (f" ({str(x['chieu']).strip().rstrip('.')})" if co_noi_dung(x.get("chieu"))
                                        else "")
          for x in sl if "hạn chế" in str(x.get("trang_thai") or "").lower()]
    if hc and not _da_khai(meta, "bias", "limitations"):
        dat("limitations", "; ".join(hc), "G1 (bias_controls — dòng còn là hạn chế mở)")
    if not _da_khai(meta, "resources", "timeline"):
        dat("timeline", g1.get("study_schema_timeline"), "G1 (study_schema_timeline)")
    # Khung lý thuyết: CHỈ nói «không áp dụng» khi G3 chốt mục tiêu ước lượng độ chính xác VÀ không nguồn đo nào là
    # thang đo/bộ câu hỏi (đo khái niệm tiềm ẩn thì phải có khung — chủ nhiệm khai).
    gt = _gp(meta, "G3").get("hypothesis_type") or _json(Path(out_dir) / "G3_checkpoint.json").get("hypothesis_type")
    if (gt == "descriptive_precision" and cong_cu and not any(nguon_la_thang_do(c) for c in cong_cu)
            and not co_noi_dung(meta.get("theoretical_framework")) and not co_noi_dung(meta.get("conceptual_framework"))
            and not _da_khai(meta, "theory", "framework", "not_applicable_rationale")):
        dat("theoretical_framework_not_applicable",
            "Mục tiêu chính là ước lượng một tỷ lệ với độ chính xác định trước, đo từ hồ sơ có sẵn; đề tài không đo "
            "khái niệm tiềm ẩn bằng thang đo và không kiểm định một giả thuyết giải thích nên không dựa trên khung lý "
            "thuyết. Các yếu tố đưa vào phân tích được chọn trước theo ma trận mục tiêu – biến.",
            "G3 (hypothesis_type=descriptive_precision, nguồn đo đều là hồ sơ)")
    dat("summary", tom_tat_de_cuong(out_dir, meta, hd), "G1 + G3 + SAP §4 (tóm tắt dựng từ quyết định đã chốt)")


#: Câu nêu ĐÚNG một kênh phổ biến; câu cam kết «mọi kết cục được báo cáo» đứng một mình chưa phải kế hoạch phổ biến.
_KENH_PHO_BIEN = re.compile(r"tạp chí|tập san|hội nghị|hội thảo|luận văn|luận án|báo cáo (?:kết quả )?(?:cho|tại) ",
                            re.I)


def _de_cuong_nop(out_dir: Path, study: str) -> str:
    """Đề cương nộp Hội đồng do NGƯỜI viết hoặc đã sửa — "" khi vắng hoặc còn là bản máy (bản máy chỉ chép study_meta,
    lấy ngược lại là lấy của chính mình)."""
    p = Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
    if not p.is_file():
        return ""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    return "" if SDC.la_ban_may(p) else _doc(p)


def _muc_de_cuong(van: str, mau: str) -> Tuple[str, List[str]]:
    """(tiêu đề, các câu của thân mục) — mục ĐẦU TIÊN có tiêu đề khớp `mau`, tới tiêu đề hoặc đường kẻ kế tiếp; tham
    chiếu số mục của đề cương bị bỏ vì tài liệu khác đánh số khác."""
    m = re.search(rf"^#{{1,6}} +([^\n]*(?:{mau})[^\n]*)\n(.*?)(?=^#{{1,6}} |^---+ *$|\Z)", van, re.M | re.S | re.I)
    if not m:
        return "", []
    than = " ".join(d.strip().lstrip("-*").strip() for d in m.group(2).splitlines() if d.strip())
    than = re.sub(r" *\(mục [\d., và]+\)|[;,] mục [\d., và]+(?=\))", "", than)
    return m.group(1).strip(), [c.strip() for c in re.split(r"(?<=[.!?]) +(?=[^\W\d_a-zà-ỹ])", than) if c.strip()]


def _tu_de_cuong_nop(out_dir: Path, study: str, meta: Mapping[str, Any], g2: Mapping[str, Any], dat: Any) -> None:
    """Đăng ký · phổ biến kết quả · tài liệu tiếng Việt đã viết trong đề cương nộp (22/12/2026, diễn tập trọn chuỗi BTM:
    G10-AUTO-09 chặn vì gói phát hành hỏi lại ba mục mà đề cương trình Hội đồng đã có)."""
    van = _de_cuong_nop(out_dir, study)
    tieu_de, cau = _muc_de_cuong(van, "phổ biến")
    nguon = f"đề cương nộp Hội đồng, mục «{tieu_de}»"
    pb = [c for c in cau if _KENH_PHO_BIEN.search(c)]
    if pb and not _da_khai(meta, "registration", "dissemination") \
            and not co_noi_dung(meta.get("knowledge_translation_plan")):
        dat("dissemination_plan", " ".join(pb).rstrip("."), nguon)
    dk = [c for c in cau if re.search(r"đăng ký trên ", c, re.I)]
    if dk and g2.get("registration_required") is False:
        dat("registration_plan", f"Không bắt buộc đăng ký (PI chốt ở G2); đề tài tự nguyện đăng ký. {' '.join(dk)}"
            .rstrip("."), f"G2 (registration_required) + {nguon}")
    if not any(co_noi_dung(meta.get(k)) for k in ("tai_lieu_tieng_viet", "vietnamese_references_not_applicable",
                                                  "tai_lieu_tieng_viet_khong_ap_dung")):
        m = re.search(r"^\*\*Tài liệu tiếng Việt\*\* *\n(.*?)(?=^\*\*|^#|\Z)", van, re.M | re.S)
        dat("vietnamese_references", re.findall(r"^\d+\. +(\S.*?) *$", m.group(1), re.M) if m else None,
            "đề cương nộp Hội đồng, danh mục «Tài liệu tiếng Việt»")


def _gia_thuyet(out_dir: Path, meta: Mapping[str, Any], dat: Any) -> None:
    """Đề tài chốt «mô tả» ở G0 (và G3 không nói khác) thì nói thẳng là không kiểm định giả thuyết, thay ô trống. Có
    H0/H1, hay G0 và G3 không cùng loại ⇒ máy không nói thay; biến thể có câu riêng thì dùng câu của biến thể."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import skill_standards as SS  # noqa: PLC0415

    g0 = _gp(meta, "G0")
    if co_noi_dung(g0.get("hypothesis_h0")) or co_noi_dung(g0.get("hypothesis_h1")) \
            or BTTK.tra(meta).get("cau_gia_thuyet"):
        return
    g3 = _gp(meta, "G3").get("hypothesis_type") or _json(Path(out_dir) / "G3_checkpoint.json").get("hypothesis_type")
    if SS.chuan_hoa_hypothesis_type(g0.get("test_type")) != "descriptive_precision" \
            or SS.chuan_hoa_hypothesis_type(g3) not in (None, "descriptive_precision"):
        return
    if SS.ma_thiet_ke_chuoi(ma_thiet_ke(out_dir, meta)) in SS.THIET_KE_KHONG_KHUNG_GIA_THUYET:
        cau = "Không áp dụng — thiết kế này không dùng khung kiểm định giả thuyết (loại câu hỏi đã chốt ở G0)"
    else:
        cau = ("Không kiểm định giả thuyết thống kê — nghiên cứu mô tả, kết quả là các ước lượng kèm khoảng tin cậy "
               "(loại câu hỏi đã chốt ở G0)")
    dat("hypothesis", cau, "G0 (test_type=descriptive)")


def rut(out_dir: Path, study: str, meta: Mapping[str, Any]) -> Dict[str, Tuple[Any, str]]:
    """{khoá study_meta cấp cao: (giá trị, nguồn)} — mọi quyết định đã chốt rút được (chưa so với khoá PI đã khai)."""
    out_dir = Path(out_dir)
    hd = HD.doc_hop_le(out_dir, study)  # SAP G4 đã chốt — qua hợp đồng máy đọc; thiếu/lệch ⇒ None (không lấp từ SAP)
    g1, g2, g7 = _gp(meta, "G1"), _gp(meta, "G2"), _gp(meta, "G7")
    mt = ma_tran(out_dir, study)
    qt = quy_trinh(out_dir)
    ops = _json(out_dir / "G5_OPERATIONAL_READINESS.json")
    khoa_dl = _json(out_dir / "DATA_LOCK_manifest.json")
    ra: Dict[str, Tuple[Any, str]] = {}

    def dat(khoa: str, v: Any, nguon: str) -> None:
        if co_noi_dung(v) and khoa not in ra:
            ra[khoa] = (v, nguon)

    # ── đặc thù thiết kế (đi TRƯỚC ma trận: dự báo không gọi yếu tố dự báo là «yếu tố nhiễu»)
    _theo_thiet_ke(out_dir, study, meta, hd, dat)

    # ── ma trận mục tiêu–biến (G3): kết cục chính (nguồn đo, tên biến) · phơi nhiễm · hiệp biến
    kc = next((r for r in mt if r.get("vai_tro") == "ket_cuc_chinh"), None)
    po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), Mapping) else None
    if po and kc and co_noi_dung(po.get("name")):
        dat("primary_outcome", {**dict(po), "source": kc.get("cong_cu") or po.get("source"),
                                "variable_name": kc.get("bien") or po.get("variable_name")},
            "G1 (kết cục chính) + ma trận G3 (nguồn đo, tên biến)")
    pn = [r for r in mt if r.get("vai_tro") == "phoi_nhiem"]
    if pn:
        dat("exposure", "; ".join(f"{r.get('khai_niem')} (`{r.get('bien')}`)" for r in pn),
            "ma trận mục tiêu–biến G3 (phơi nhiễm)")
    hb = [r.get("khai_niem") for r in mt if r.get("vai_tro") == "hiep_bien" and r.get("khai_niem")]
    if hb:
        dat("confounders", hb, "ma trận mục tiêu–biến G3 (hiệp biến)")
    # 22/11/2026: dòng vai `dinh_nghia_thay_the`/`tuan_thu_de_cuong` mang ĐỊNH NGHĨA (biến đổi, ngưỡng thay thế, tiêu
    # chí tuân thủ) ở cột công cụ, không phải nguồn đo — «thang liên tục», «thang đo gốc» trong định nghĩa thay thế từng
    # làm luật thang đo bên dưới tưởng đề tài có thang đo/PROM ⇒ G10 để trống công cụ đo (thuần tập, dự báo giả lập)
    cong_cu = list(dict.fromkeys(str(r.get("cong_cu") or "").strip() for r in mt if co_noi_dung(r.get("cong_cu"))
                                 and r.get("vai_tro") not in VAI_MANG_DINH_NGHIA
                                 and not nguon_la_quy_tac_tinh(r.get("cong_cu"))))
    if cong_cu:
        dat("data_source", "; ".join(cong_cu) + " (nguồn đo từng biến — ma trận mục tiêu–biến G3)",
            "ma trận mục tiêu–biến G3 (cột công cụ)")
        # Mọi nguồn là hồ sơ/đơn thuốc/xét nghiệm (không thang đo, bộ câu hỏi, phỏng vấn) ⇒ công cụ = phiếu trích hồ sơ
        # dựng từ bộ biến G3; đề tài có thang đo/PROM thì PI khai công cụ ĐÃ KIỂM ĐỊNH — máy không điền thay.
        if not any(nguon_la_thang_do(c) for c in cong_cu):
            dat("instrument", {"name": "Phiếu trích hồ sơ (CRF) dựng từ bộ biến đã duyệt ở G3 — từ điển dữ liệu G5",
                               "source": "; ".join(cong_cu),
                               "note": "Không phải thang đo/PROM nên không cần kiểm định COSMIN (ma trận G3)."},
                "ma trận G3 (nguồn đo đều là hồ sơ)")

    # ── SAP G4: phân tích chính · dữ liệu thiếu · khung bảng · câu hỏi sẽ trả lời
    pp = HD.nhan(hd, 4, "Phương pháp")
    dat("primary_analysis", f"{pp} (SAP §4 — đã chốt ở G4)" if pp else None, "SAP §4")
    # 08/12/2026: KTC chính ở mức khác 95% (một nhánh Simon: KTC 90% hai phía, nhất quán α một phía) — ma trận truy
    # xuất G10 từng ghi cứng «95% CI/KTC 95%»; chỉ rút khi SAP §4 «Trình bày» nêu mức KTC khác 95% (cùng luật câu
    # trình bày của G7 `khung_theo_thiet_ke_g7`)
    tb = HD.nhan(hd, 4, "Trình bày")
    dat("estimate_presentation", tb if tb and _KTC_KHAC_95.search(tb) else None, "SAP §4 (Trình bày)")
    cl = HD.nhan(hd, 6, "Chiến lược")
    dat("missing_data_analysis", f"{cl} (SAP §6 — đã chốt ở G4)" if cl else None, "SAP §6")
    dat("table_shells", HD.bang(hd) or None, "SAP §11")
    if pp:
        cau = [f"ước lượng chính theo SAP §4 ({pp})"]
        nn = HD.nhan(hd, 7, "Nhóm nhỏ tiền định")
        if nn:
            cau.append(f"nhóm nhỏ tiền định: {nn}")
        dn = HD.gach(hd, 9)
        if dn:
            cau.append("độ nhạy: " + "; ".join(dn))
        dat("expected_results", "Câu hỏi sẽ trả lời (không số): " + " · ".join(cau) + " (SAP đã chốt ở G4)",
            "SAP §4/§7/§9")

    # ── G1: mục tiêu
    muc_tieu = g1.get("objectives")
    if isinstance(muc_tieu, list) and len(muc_tieu) == 1:
        dat("aim", f"{muc_tieu[0]} (G1 — đã chốt)", "G1 (mục tiêu duy nhất)")

    # ── G1/G3: sai lệch · hạn chế · tiến độ · khung lý thuyết · tóm tắt đề cương
    _tu_g1_cho_studyspec(out_dir, meta, g1, cong_cu, hd, dat)

    # ── G0: đề tài mô tả không kiểm định giả thuyết · đề cương nộp: đăng ký, phổ biến kết quả, tài liệu tiếng Việt
    _gia_thuyet(out_dir, meta, dat)
    _tu_de_cuong_nop(out_dir, study, meta, g2, dat)

    # ── y văn: điểm đồng thuận · khác nhau (agent tong-quan-y-van soạn từ các bài G0-T3 đã sàng; tệp chưa đạt ⇒ trống)
    import g0_tong_hop as GT  # noqa: PLC0415

    chung, _ = GT.diem_chung(out_dir, study)
    if not _da_khai(meta, "literature", "consensus"):
        dat("literature_consensus", chung.get("dong_thuan"), "DIEM_CHUNG_Y_VAN (G0-T3)")
    if not co_noi_dung(meta.get("conflicting_evidence")) and not _da_khai(meta, "literature", "disagreements"):
        dat("literature_disagreements", chung.get("bat_dong"), "DIEM_CHUNG_Y_VAN (G0-T3)")

    # ── G2: phiên bản đề cương · đồng thuận/miễn · đăng ký · nguy cơ–lợi ích
    dat("protocol_version", g2.get("protocol_version"), "G2 (gate_params.G2.protocol_version)")
    if g2.get("icf_waiver_requested") is True:
        cam = "; ".join(qt.get("an_danh", []) + qt.get("huy_bang_noi", []))
        dat("consent_plan", "Xin miễn phiếu đồng ý (Tài liệu 9 hồ sơ G2)" + (f" — {cam}" if cam else "")
            + " (G2 — PI đã chốt)", "G2 (icf_waiver_requested)")
    elif g2:
        dat("consent_plan", "Phiếu thông tin và đồng ý tham gia theo Tài liệu 4–5 hồ sơ G2 (G2 — đã chốt)",
            "G2 (hồ sơ phiếu đồng ý)")
    ngay_g2 = ngay_duyet(out_dir, "G2")
    if ngay_g2 and co_noi_dung(g2.get("protocol_version")):
        dat("version_date", ngay_g2, "sổ cái phê duyệt (ngày Hội đồng duyệt G2)")
    muc_nguy_co = _json(out_dir / "G2_checkpoint.json").get("risk_level")
    if co_noi_dung(muc_nguy_co):
        tl3 = "Bảng rủi ro–lợi ích" in "".join(_doc(p) for p in out_dir.glob("G2_A3_ETHICS_PACKAGE_*.md")
                                                 if ".bak-" not in p.name)
        dat("risk_benefit", f"Nguy cơ {str(muc_nguy_co).lower()} (G2 — mức nguy cơ đã chốt)"
            + ("; chi tiết rủi ro–lợi ích ở Tài liệu 3 hồ sơ G2" if tl3 else ""), "G2 (risk_level)")
    if g2.get("registration_required") is False:
        dat("registration_plan", "Không bắt buộc đăng ký (PI chốt ở G2)", "G2 (registration_required)")
    elif g2.get("registration_required") is True and co_noi_dung(g2.get("registration_registry")):
        # 11/12/2026 (YC-06): tổng quan không tuyển người — mốc đăng ký là trước khi bắt đầu sàng lọc nguồn (PRISMA 2020
        # mục 24a; PRISMA-ScR mục 5) — đề cương tổng quan phạm vi từng ghi «trước khi tuyển người tham gia đầu tiên»
        moc = ("trước khi bắt đầu sàng lọc nguồn" if ma_thiet_ke(out_dir, meta) in ("sr_ma", "systematic_review")
               else "trước khi tuyển người tham gia đầu tiên")
        dat("registration_plan", f"Đăng ký trên {g2['registration_registry']} {moc} (G2 — đã chốt)",
            "G2 (registration_registry)")

    # ── G5: thu thập · kiểm soát chất lượng · khử định danh · quản trị dữ liệu
    thu = qt.get("thu_thap", []) + qt.get("nhap_lieu", [])
    if thu:
        dat("data_collection_procedure", "; ".join(thu) + " (quy trình dữ liệu đã chốt)", "_quy-trinh-du-lieu.csv")
    sdv = (ops.get("source_data_verification") or {}) if isinstance(ops.get("source_data_verification"), Mapping) \
        else {}
    if co_noi_dung(sdv.get("method")):
        dat("data_collection_procedure", f"{sdv['method']} (hồ sơ vận hành G5)", "G5_OPERATIONAL_READINESS")
    qc = qt.get("kiem_chung", [])
    if qc or co_noi_dung(sdv.get("method")) or khoa_dl.get("status") == "LOCKED_FOR_ANALYSIS":
        phan = list(qc) + ([str(sdv["method"])] if co_noi_dung(sdv.get("method")) and not qc else [])
        if khoa_dl.get("status") == "LOCKED_FOR_ANALYSIS":
            phan.append("luật kiểm phạm vi/logic khi làm sạch; khoá dữ liệu có manifest SHA-256")
        dat("quality_control", "; ".join(phan) + " (G5 — đã chốt)", "G5 (quy trình kiểm chứng, làm sạch, khoá)")
    khu = qt.get("an_danh", []) + qt.get("huy_bang_noi", [])
    if khu:
        dat("deidentification_plan", "; ".join(khu) + " (quy trình dữ liệu đã chốt)", "_quy-trinh-du-lieu.csv")
    elif khoa_dl.get("status") == "LOCKED_FOR_ANALYSIS":
        dat("deidentification_plan", "Khử định danh trước khi phân tích; bộ dữ liệu khoá không chứa thông tin định "
                                     "danh (xác nhận lúc khoá G5)", "G5 (DATA_LOCK_manifest)")
    luu = qt.get("luu_tru", []) + qt.get("huy_du_lieu", [])
    ret = (ops.get("retention_plan") or {}).get("retention_rule") if isinstance(ops.get("retention_plan"), Mapping) \
        else None
    acc = ops.get("access_control_review") if isinstance(ops.get("access_control_review"), Mapping) else {}
    bak = ops.get("backup_restore_test") if isinstance(ops.get("backup_restore_test"), Mapping) else {}
    if ops or luu:
        dg = {}
        if luu or co_noi_dung(ret):
            dg["retention"] = "; ".join(luu) if luu else str(ret)
        if acc.get("least_privilege_confirmed"):
            dg["access"] = "Phân quyền tối thiểu theo vai trò, có rà soát quyền truy cập (hồ sơ vận hành G5)"
        if bak.get("restore_verified"):
            # đề cương là kế hoạch: nêu việc phải làm, không kể như đã làm xong
            dg["storage"] = ("Lưu có sao lưu; thử phục hồi bản sao lưu và kiểm checksum trước khi khoá dữ liệu (hồ sơ "
                             "vận hành G5)")
        if dg:
            dg["plan"] = f"Kế hoạch quản lý dữ liệu G5 (G5_A6_DATA_MGMT_{study}.md)"
            dat("data_governance", dg, "G5 (hồ sơ vận hành + quy trình dữ liệu)")
    if khu or khoa_dl.get("status") == "LOCKED_FOR_ANALYSIS":
        dat("privacy_plan", (("; ".join(khu) + "; ") if khu else "")
            + "chỉ phân tích bộ dữ liệu đã khử định danh (G5 — đã chốt)", "G5 / quy trình dữ liệu")

    # ── G7: tác giả
    dat("authors", g7.get("authors"), "G7 (gate_params.G7.authors)")
    return ra


def lop_phu(meta: Mapping[str, Any], out_dir: Path,
            study: Optional[str] = None) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """(bản SAO study_meta đã lấp khoá TRỐNG bằng quyết định đã chốt, {khoá: nguồn}). Không đổi `meta` gốc."""
    out_dir = Path(out_dir)
    study = study or out_dir.name
    moi = dict(meta)
    nguon: Dict[str, str] = {}
    for khoa, (v, ng) in rut(out_dir, study, meta).items():
        cu = moi.get(khoa)
        if not co_noi_dung(cu):
            moi[khoa] = v
            nguon[khoa] = ng
        elif isinstance(cu, Mapping) and isinstance(v, Mapping):  # khối PI khai thiếu trường ⇒ chỉ bổ sung trường trống
            them = {k: x for k, x in v.items() if not co_noi_dung(cu.get(k)) and co_noi_dung(x)}
            if them:
                moi[khoa] = {**dict(cu), **them}
                nguon[khoa] = f"{ng} (bổ sung {', '.join(sorted(them))})"
    if nguon:
        moi[KHOA_NGUON] = nguon
    return moi, nguon


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Xem quyết định đã chốt mà G7/G9/G10 lấy thay vì hỏi lại (chỉ đọc).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    meta = _json(out_dir / "study_meta.json")
    _moi, nguon = lop_phu(meta, out_dir, a.study)
    if a.json:
        print(json.dumps(nguon, ensure_ascii=False, indent=1))
    else:
        print(f"Quyết định đã chốt sẽ được lấp cho {a.study} ({len(nguon)} khoá còn trống trong study_meta):")
        for k, v in nguon.items():
            print(f"  - {k} ← {v}")
        print("Cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
