#!/usr/bin/env python3
"""Sinh ĐỀ CƯƠNG NỘP HỘI ĐỒNG `exports/<mã>/DE_CUONG_NOP_HOI_DONG_<mã>.md` + `.docx` từ quyết định ĐÃ CHỐT (16/11/2026).

Vì sao có: bác sĩ đọc đề cương của các đề tài giả lập và chê «không đúng với một đề cương hoàn chỉnh vì những câu chữ,
từ ngữ không phù hợp» — bản lắp máy `DE_CUONG_THONG_NHAT_<mã>` là hồ sơ TRUY XUẤT nội bộ (bảng cổng, ma trận 24 thành
phần, chú thích nguồn «(G1 — đã chốt)», «SAP §4», tên biến trong văn xuôi, đường dẫn máy), còn bản nộp Hội đồng trước
nay chỉ có cách viết TAY (C1a). Công cụ này dựng bản nộp theo cấu trúc đề cương tiếng Việt chuẩn (đặt vấn đề → mục tiêu
→ tổng quan → đối tượng và phương pháp → dự kiến kết quả → kế hoạch → tài liệu tham khảo → phụ lục) bằng văn xuôi, chỉ
từ dữ kiện đã chốt: StudySpec (study_meta + checkpoint), khối cỡ mẫu G3, SAP đã khoá, phiếu đồng ý G2, từ điển dữ liệu,
biên nhận trích dẫn A12. Không bịa: thiếu dữ kiện ⇒ dòng chấm «………» cho chủ nhiệm điền tay.

Lớp làm sạch `lam_sach()` gỡ mọi dấu vết nội bộ (chú thích nguồn, mã cổng, «§», nhãn giả lập, mã vai trò, tên biến
trong ngoặc, cảnh báo ⚠). Văn bản ra phải qua `kiem_de_cuong_nop_hoi_dong.kiem()` (K1–K7) — công cụ tự chạy và báo.

KHÔNG GHI ĐÈ bản người đã sửa: dấu bản máy sinh nằm NGOÀI văn bản (`_dau_may_sinh/<tệp>.json`, sha256 — công cụ
`dau_may_sinh`); tệp hiện có khớp dấu ⇒ chưa ai sửa, được sinh lại; lệch dấu hoặc không có dấu ⇒ bản người viết/sửa ⇒
từ chối (mã 4). Văn bản nộp KHÔNG mang dấu vết máy/bản nháp nào (bác sĩ 17/11/2026; luật K8). Bản sinh ra là bản cho chủ
nhiệm biên tập — không phải văn bản đã duyệt.

Lệnh:  python3 tools/sinh_de_cuong_nop_hoi_dong.py --study <mã> [--ghi] [--json]
Mã thoát: 0 đã sinh và K1–K7 đạt · 1 đã sinh nhưng còn lỗi K · 2 thiếu dữ liệu nền (study_meta) · 4 từ chối ghi đè
bản viết tay. Không có --ghi ⇒ chạy khô: in đường dẫn + số dòng, không ghi tệp.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import chuan_trinh_bay as CTB  # noqa: E402

TEN = "DE_CUONG_NOP_HOI_DONG_{study}"
DAU_MAY = "<!-- sinh-de-cuong-nop-hoi-dong: bản máy soạn từ quyết định đã chốt — chủ nhiệm biên tập trước khi nộp -->"
CHAM = "………"
TIEN_TO_TONG_HOP = "ZZCANARY"

# ══════════════════════════════════════════════════════════════════════════════════════════════════ làm sạch câu chữ
# Chú thích nguồn/nhãn nội bộ bị GỠ HẲN (kèm khoảng trắng đứng trước).
_BO_HAN = [re.compile(x, re.IGNORECASE) for x in (
    r"\s*\*\([^()]*\)\*",                                                  # ghi chú nghiêng *(điền sẵn …)* của SAP
    r"\s*\([^()]*\bgiả lập\b[^()]*\)",                                      # (chủ nhiệm —, giả lập)
    r"\s*\(khớp khai báo COI[^()]*\)",
    r"\s*\((?:GIẢ LẬP|GIA LAP)\b[^()]*\)",  # (GIẢ LẬP CANARY — …), (GIẢ LẬP — chưa có)
    r"\s*\(giả lập\b[^()]*\)",
    r"\s*\((?:G\d{1,2}|SAP)(?:\s*§\s*\d+)?\s*[—–-][^()]*\)",                # (G1 — đã chốt), (SAP §4 — đã chốt ở G4)
    r"\s*\((?:PI|bác sĩ|chủ nhiệm)\s+đã\s+chốt[^()]*\)",                  # (PI đã chốt — gate_params.G2.…)
    # 18/11/2026: ghi chú nguồn gốc quyết định mà K8 nay bắt (đề cương BTM + 22/24 đề cương giả lập mang «(quy trình dữ
    # liệu đã chốt)» do quyet_dinh_da_chot gắn để truy vết) — giữ ở dữ kiện, gỡ khi in văn bản nộp.
    r"\s*\([^()]{0,24}\bđã\s+(?:chốt|duyệt)\s*\)",                         # (quy trình dữ liệu đã chốt), (PICO đã chốt)
    r"\s*\(SPIRIT(?:\s+2025)?(?:\s+mục)?\s+\d+[a-z]?(?:\s*[,;]\s*\d+[a-z]?)*\)",
    r"\s*\((?:hồ sơ vận hành G5|xác nhận lúc khoá G5|từ ma trận mục tiêu[–-]biến)[^()]*\)",
    r"\s*\(nguồn đo từng biến[^()]*\)",
    r"\s*\*?\(điền sẵn[^()]*\)\*?",
    r"\s*\(tự động từ G\d+\)",
    r"\s*\([^()]*\b[A-Z][A-Z0-9]*_[A-Za-z0-9_]+(?:-[A-Za-z0-9-]+)?\.md\b[^()]*\)",   # (G2_SAFETY_PLAN_X.md — …)
    r"\s*\(`[^`()]+`\)",                                                      # (`nhom`)
    r"⚠️?\s*",
    r"\s*\(DRAFT[^()]*\)",
    # 17/11/2026 (đề cương BTM): cụm dẫn TỆP NỘI BỘ mở đầu câu «Theo G0 §3.0:», «Theo G0_KHOANG_TRONG (25/10/2026):»
    # — từng thành «Theo:» hoặc lộ nguyên tên tệp; tên biến trong ngoặc «(biến XN_DU)» thuộc bảng biến số, không thuộc
    # văn xuôi.
    r"\bTheo\s+(?:G\d{1,2}(?:\s*§\s*[\d.]*\d)?|[A-Z][A-Z0-9]*_[A-Z0-9_]+)(?:\s*\([^()]*\))?\s*:\s*",
    r"\s*\(biến\s+[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\)",
    # 17/11/2026 (phản biện máy Claude API trên đề cương BTM — dấu vết K1–K8 bỏ sót): chỉ dẫn tệp nội bộ «(xem
    # G0_KHOANG_TRONG)», dấu quyết định «(quyết ở G2)», lời ghi nguồn gốc quyết định «(chủ nhiệm duyệt C1–C3)»,
    # «, chủ nhiệm chọn tham chiếu 15/11/2026», trỏ phiếu đề xuất nội bộ «xem điểm S6 của phiếu đề xuất», và câu nói
    # về công cụ máy «qua công cụ phân tích của hệ thống (`…`)».
    r"\s*\(xem\s+[A-Z][A-Z0-9]*_[A-Z0-9_]+[^()]*\)",
    r"\s*\((?:quyết|chốt|duyệt)(?:\s+(?:ở|tại)\s+(?:cổng\s+)?G\d{1,2})?\)",
    r"\s*\((?:PI|chủ nhiệm)(?:\s+đề tài)?\s+(?:chọn|chốt|duyệt|quyết)[^()]*\)",
    r",\s*(?:PI|chủ nhiệm)(?:\s+đề tài)?\s+(?:chọn|chốt|duyệt|quyết)[^,;()]*?\d{1,2}/\d{1,2}/\d{4}",
    r"[;,]?\s*(?:cách đo\s+)?xem điểm\s+S\d+\s+của phiếu đề xuất",
    r"\s*qua công cụ phân tích của hệ thống(?:\s*\([^()]*\))?",
)]
# Thay cụm nội bộ bằng cách nói của văn bản nộp.
# 17/11/2026 (đề cương BTM): khoá trường đã chốt «gate_params.G0.intervention» từng thành «như.intervention»; mã cổng
# làm tân ngữ «cho thống nhất với G3;» từng thành «với;». Đổi sang cách nói của văn bản nộp thay vì xoá.
_NHAN_KHOA_DA_CHOT = {"intervention": "các yếu tố khảo sát liệt kê ở Phụ lục D", "population": "quần thể nghiên cứu",
                      "comparison": "nhóm so sánh", "outcomes": "các kết cục nghiên cứu"}
_NHAN_CONG = {"0": "câu hỏi nghiên cứu", "1": "thiết kế nghiên cứu", "2": "hồ sơ đạo đức", "3": "cách tính cỡ mẫu",
              "4": "kế hoạch phân tích thống kê", "5": "kế hoạch quản lý dữ liệu"}
_THAY = [(re.compile(a, re.IGNORECASE), b) for a, b in (
    (r"\bgate_params\.G\d{1,2}\.([a-z_]+)",
     lambda m: _NHAN_KHOA_DA_CHOT.get(m.group(1).lower(), "các nội dung đã chốt")),
    (r"\b((?:so\s+)?với|cho)\s+G([0-5])\b(?!\s*[–-]\s*G)", lambda m: f"{m.group(1)} {_NHAN_CONG[m.group(2)]}"),
    (r"\s*\(bảng RACI ở A13[^()]*\)", " (mục 6.1)"),
    # 18/11/2026: bác sĩ xác nhận «mã quy trình nội bộ chưa định nghĩa» là lỗi thật (phản biện máy BTM, mục 19) ⇒ in
    # bằng lời, không giữ mã SOP-… (K8 nay bắt mã này). Cùng lượt: «mục 4.5» không có danh sách yếu tố (mục 11).
    (r"\(\s*(SOP-[A-Z]+-\d+)\s*\)", "(theo quy trình chuẩn của đề tài)"),
    (r"Tài liệu\s+4\s*[–-]\s*5\s+hồ sơ\s+G2", "Phụ lục B"),
    (r"\bhồ sơ\s+G2\b", "hồ sơ đạo đức"),
    (r"\bkế hoạch an toàn G2\b", "kế hoạch an toàn"),
    (r"\bKế hoạch quản lý dữ liệu G5\b", "Kế hoạch quản lý dữ liệu"),
    (r"\s+(?:ở|tại|theo)\s+§\s*\d+(?:\.\d+)*", ""),
    (r"\bSAP\s*§\s*\d+(?:\.\d+)*", "kế hoạch phân tích thống kê"),
    (r"\bđề cương thống nhất\s*§\s*[\d.]+[^,.;]*", "mục can thiệp của đề cương"),
    (r"§\s*\d+(?:\.\d+)*", ""),
    (r"§", ""),
    (r"\bSAP\b", "kế hoạch phân tích thống kê"),
    (r"\bPI-REF-\d+\b", "chủ nhiệm đề tài"),
    (r"\bmã vai trò\b", ""),
    (r"\s*\bG\d{1,2}\s*[–-]\s*G\d{1,2}\b", ""),  # «liêm chính G8–G9 (…)» (17/11/2026, lịch trình BTM)
    (r"\bN/A\b", "Không áp dụng"),
    (r"\s+(?:ở|tại|theo)\s+(?:cổng\s+)?G\d{1,2}\b", ""),
    (r"\bcổng\s+G\d{1,2}\b", "bước thẩm định"),
    (r"\bG(?:0|[1-9]|10)\b(?!\s*[–-]\s*G)", ""),
    (r"\bITT analysis\b", "phân tích theo ý định điều trị"),
    (r"\bin SAP\b", "theo kế hoạch phân tích"),
    (r"\b95%\s*CI\b", "khoảng tin cậy 95%"),
    (r"\bp-value\b", "giá trị p"),
    (r"\bComplete case vs MI\b", "So sánh phân tích ca đầy đủ với gán đa trị"),
    (r"\(complete case\)", "(phân tích ca đầy đủ)"),
    (r"\bMultiple Imputation \(MI, m=(\d+), method=pmm\)",
     r"gán đa trị (multiple imputation, MI) với \1 bộ dữ liệu, phương pháp so khớp trung bình dự báo"),
    (r"\bMAR \(missing at random\)", "thiếu ngẫu nhiên (missing at random, MAR)"),
    (r"\binteraction term\b", "số hạng tương tác"),
    (r"chiến lược\s+treatment-policy", "chiến lược theo chính sách điều trị (treatment-policy)"),
    (r"(?<!\()\bTreatment-policy\b(?!\))", "chiến lược theo chính sách điều trị (treatment-policy)"),
    (r"\bPI\b", "chủ nhiệm đề tài"),
    (r"\bICF\b", "phiếu đồng ý"),
    # «+» giữa hai từ ⇒ «và»; không đổi trong biểu thức toán («ψ² + 2σ²/k», «τ_i + ε_ij») — 11/12/2026 (YC-06):
    # công thức phương sai của cỡ mẫu loạt N-of-1 từng in «ψ² và 2σ²/k = 58,67» ở đề cương nộp
    (r"(?<![\d¹²³⁰-⁹)\u0370-\u03ff])(?<!_[a-z])(?<!_[a-z]{2})\s\+\s(?![\d\u0370-\u03ff])", " và "),
    # 30/12/2026: Hội đồng đọc «mã băm», «trường bắt buộc» không hiểu ⇒ nói việc nó làm
    (r"\bcó manifest SHA-256\b", "kèm mã kiểm tra để phát hiện mọi thay đổi về sau (SHA-256)"),
    (r"\bmanifest SHA-256\b", "mã kiểm tra tệp SHA-256"),
    (r"\bkiểm checksum\b", "kiểm tra bản phục hồi giống bản gốc"),
    (r"\s*(?:trong|bằng|của|theo)\s+(?:công cụ|tệp|lệnh|kịch bản)\s+[\w./-]+\.(?:py|R|sps|json|md|csv)\b", ""),
    (r"\s*\b[\w-]+\.(?:py|sps|json)\b", ""),
    # một nghĩa một chữ viết tắt (bảng khung dùng ĐLC, KTPV)
    (r"(?<![\w(])SD(?![\w)])", "ĐLC"), (r"(?<![\w(])IQR(?![\w)])", "KTPV"),
    # 31/12/2026: công thức «n = 2 × (SD/MD)² … ĐLC = 20,00» từng lẫn hai chữ tắt vì luật trên chừa chữ đứng sau ngoặc
    # mở (ngoặc «(SD)» là chỗ giải nghĩa chữ tắt, giữ nguyên)
    (r"(?<=\()SD(?=\s*/)", "ĐLC"),
    (r"\bhigher_better\b", "(giá trị cao hơn là tốt hơn)"),
    (r"\blower_better\b", "(giá trị thấp hơn là tốt hơn)"),
    (r"\bvnd\b", "đồng"),
    (r"\s*⇒\s*", " → "),
    (r"\bRandom/Fixed effects meta-analysis\b", "phân tích gộp theo mô hình hiệu ứng ngẫu nhiên hoặc cố định"),
    (r"\bmeta-regression\b", "hồi quy gộp (meta-regression)"),
    (r",?\s*lấy từ\s*:?\s*$", ""),
    (r"\s*→\s*RR\b", " để ước lượng tỷ số nguy cơ (RR)"),
    (r"\s*→\s*OR\b", " để ước lượng tỷ số chênh (OR)"),
    (r"\s*→\s*HR\b", " để ước lượng tỷ số rủi ro (HR)"),
    (r"\bvs\b", "so với"),
    (r"\bNTG\b", "người tham gia"),
)]
_TEN_BIEN_TRONG_NGOAC = re.compile(r"`([a-z][a-z0-9_]*)`\s*\(([^()]+)\)")
NHAN_BIEN: Dict[str, str] = {}  # tên biến → nhãn (Nguon nạp từ từ điển dữ liệu)
_TEN_BIEN_TRAN = re.compile(r"`([a-z][a-z0-9_]*)`")
#: (22/11/2026) điều kiện mã của SAP «chỉ người có `tuan_thu_de_cuong` = 1» (dòng phân tích theo đề cương, chèn tự
#: động ở G4) ⇒ văn xuôi «chỉ người có tuân thủ đề cương …»: mã 1 của biến Có/Không là «có» — giữ «= 1» là dấu vết mã
#: trong văn xuôi (K8 chặn mọi RCT có biến tuân thủ).
_BIEN_BANG_MOT = re.compile(r"`([a-z][a-z0-9_]*)`\s*=\s*1\b(?![.,]?\d)")


def _nhan_giua_cau(nhan: str) -> str:
    """Nhãn biến lồng vào giữa câu: hạ chữ đầu thường, GIỮ từ viết tắt (17/11/2026 — bản cũ `.lower()` cả nhãn ⇒
    «acei/arb theo kdigo 2022», «uacr», «mt3» trong đề cương BTM)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(str(nhan or "").strip())


def lam_sach(x: Any) -> str:
    """Chuỗi sạch dấu vết nội bộ — dùng cho MỌI giá trị đi vào văn xuôi của đề cương nộp."""
    if x is None:
        return ""
    if isinstance(x, (list, tuple)):
        x = "; ".join(str(v) for v in x if str(v).strip())
    s = unicodedata.normalize("NFC", str(x))
    if "[CẦN" in s.upper() or "[TO BE COMPLETED" in s.upper():
        s = re.sub(r"\[(?:CẦN|TO BE COMPLETED)[^\]]*\]?", CHAM, s, flags=re.IGNORECASE)
    for _ in range(2):  # chú thích lồng («(… (GIẢ LẬP …))») lộ ra sau lượt đầu
        for bt in _BO_HAN:
            s = bt.sub("", s)
    s = _TEN_BIEN_TRONG_NGOAC.sub(lambda m: m.group(2), s)
    s = _BIEN_BANG_MOT.sub(lambda m: _nhan_giua_cau(NHAN_BIEN.get(m.group(1), "")) or m.group(0), s)
    s = _TEN_BIEN_TRAN.sub(lambda m: _nhan_giua_cau(NHAN_BIEN.get(m.group(1), "")), s)
    # định danh máy dạng ten_bien còn trần trong câu (vd «chiều kết cục higher_better» của SAP): nhãn biến nếu có
    # trong từ điển, không thì bỏ — tên biến chỉ được ở bảng/phụ lục (K4)
    s = re.sub(r"(?:,\s*){2,}", ", ", s)
    for bt, moi in _THAY:
        s = bt.sub(moi, s)
    for cu in ("(GIẢ LẬP — hồ sơ chưa có)", "chưa có thông tin"):  # ô hồ sơ chưa có ⇒ dòng chấm điền tay
        s = s.replace(cu, CHAM)
    s = re.sub(r"(?<![\w./`-])([a-z][a-z0-9]*_[a-z0-9_]+)(?![\w`])",
               lambda m: _nhan_giua_cau(NHAN_BIEN.get(m.group(1), "")), s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\(\s*[,;]\s*", "(", s)  # «(G10, từ 29/04/2027)» sau khi bỏ ký hiệu cổng
    s = re.sub(r"\s*[,;]\s*\)", ")", s)  # «(thiết kế theo độ chính xác,)» sau khi bỏ tham chiếu mục
    s = re.sub(r"\s*\(\s*\)", "", s)
    s = re.sub(r"\s+([,;.:)])", r"\1", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"([,;])\1+", r"\1", s)
    s = re.sub(r"\.{2,}(?!\.)", ".", s) if "…" not in s else s
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip(" ;,—–-")


_GIU_HOA = {"RCT", "ITT", "RR", "OR", "HR", "SMS", "MAR", "DAG", "VIF", "ICC", "KTC", "ROC", "AUC", "SD", "IQR",
            "MI", "CI", "PPI", "NSAID", "ĐTĐ", "HA", "SR", "MA", "TSA", "RIS", "ICER", "NMB", "CEAC", "WTP", "QALY",
            "AES-256", "SHA-256", "CRF", "SGLT2", "FIB-4", "COREQ", "SRQR", "STROBE", "STARD", "TRIPOD", "PRISMA",
            "CONSORT", "SPIRIT", "CHEERS", "TIDIER", "BHYT", "BVDLCN"}


def _ha_hoa_nhan_manh(s: str) -> str:
    """Chữ IN HOA nhấn mạnh của khuôn máy («KHÔNG kiểm định», «Quần thể CHÍNH») → chữ thường trong văn xuôi;
    giữ từ viết tắt và tên chuẩn quốc tế."""
    def _mot(m: re.Match) -> str:
        w = m.group(0)
        # 18/11/2026: cụm IN HOA có chữ số là MÃ (ĐN2, MT1…), không phải chữ nhấn mạnh — bản cũ hạ «ĐN2» (có «Đ» ngoài
        # ASCII) thành «Đn2» trong đề cương BTM, lệch nhãn «ĐN2» của kế hoạch phân tích.
        viet_tat = any(CTB.giu_hoa_viet_tat(m.string, m.start(), p) for p in w.split("-") if p)
        return w if viet_tat or w.isascii() or any(c.isdigit() for c in w) else w.lower()
    return re.sub(r"(?<![\w-])[A-ZÀ-ỸĐ][A-ZÀ-ỸĐ0-9-]+(?![\w-])",
                  lambda m: _mot(m) if m.group(0) == m.group(0).upper() and m.group(0) != m.group(0).lower()
                  else m.group(0), CTB.ha_ve_khong_dau(s))


def _cau(x: Any) -> str:
    """Câu hoàn chỉnh: sạch + bỏ in hoa nhấn mạnh + viết hoa chữ đầu + dấu chấm cuối (rỗng ⇒ chuỗi rỗng)."""
    s = _ha_hoa_nhan_manh(lam_sach(x))
    if not s:
        return ""
    s = CTB.hoa_dau(s)
    return s if s[-1] in ".!?…" else s + "."


def _thuong(x: Any) -> str:
    """Hạ chữ cái đầu để lồng cụm vào giữa câu (giữ từ viết tắt)."""
    return _nhan_giua_cau(_ha_hoa_nhan_manh(lam_sach(x)).rstrip("."))


def _hoa_dau(s: str) -> str:
    return CTB.hoa_dau(s)


def _co(x: Any) -> bool:
    s = lam_sach(x)
    return bool(s) and s != CHAM and bool(re.search(r"\w{2}", s))


def _so(v: Any, nd: int = 2) -> str:
    """Số kiểu Việt Nam: dấu phẩy thập phân, bỏ số 0 thừa (0.05 → «0,05», 1.4583 → «1,46»)."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    s = f"{f:.{nd}f}".rstrip("0").rstrip(".") if nd else str(int(round(f)))
    return s.replace(".", ",")


def _pt(v: Any) -> str:
    try:
        return f"{_so(float(v) * 100, 1)}%"
    except (TypeError, ValueError):
        return str(v)


def _n(v: Any) -> str:
    """Số nguyên có dấu chấm ngăn nghìn (4396 → «4.396»)."""
    try:
        return f"{int(round(float(v))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(v)


_KHOANG_THANG_RE = re.compile(r"(?<![\w/])(?:từ\s+)?(\d{4})-(\d{2})(?:-\d{2})?\s*(?:đến|–|-|tới)\s*"
                              r"(\d{4})-(\d{2})(?:-\d{2})?(?![\w/])")
_THANG_ISO_RE = re.compile(r"(?<![\w/-])(\d{4})-(\d{2})(?![\w/-])")


def _thoi_gian(x: Any) -> str:
    """«2027-03 đến 2028-03» → «từ tháng 03/2027 đến tháng 03/2028», kể cả khi khoảng nằm giữa câu («Dữ liệu 2020-01
    đến 2025-12; phân tích 2027-03 đến 2027-09» — 21/11/2026: bản cũ chỉ đổi khi CẢ chuỗi là một khoảng, nên thời gian
    của thuần tập hồi cứu in nguyên «2020-01», không phải mốc ngày kiểu Việt Nam và K17 STROBE 5 không nhận)."""
    s = lam_sach(x)
    s = _KHOANG_THANG_RE.sub(lambda m: f"từ tháng {m.group(2)}/{m.group(1)} đến tháng {m.group(4)}/{m.group(3)}", s)
    return _THANG_ISO_RE.sub(lambda m: f"tháng {m.group(2)}/{m.group(1)}", s)


# ══════════════════════════════════════════════════════════════════════════════════════════════════ trích dẫn
class TrichDan:
    """Đánh số trích dẫn Vancouver theo thứ tự xuất hiện; chỉ PMID đã phân giải (A12) và KHÔNG bị rút."""

    def __init__(self, metadata: Dict[str, dict], sach: Iterable[str]) -> None:
        self.md = metadata
        self.cho_phep = {str(p) for p in sach if str(p) in metadata}
        self.thu_tu: List[str] = []

    def so(self, pmid: Any) -> Optional[int]:
        pmid = str(pmid)
        if pmid not in self.cho_phep:
            return None
        if pmid not in self.thu_tu:
            self.thu_tu.append(pmid)
        return self.thu_tu.index(pmid) + 1

    def thay(self, text: str) -> str:
        """Đổi «(Tác giả năm, PMID n)» / «PMID: n» trong câu thành số [k]; PMID ngoài phạm vi kiểm chứng ⇒ bỏ số."""
        # 05/12/2026 (lượt trọn vòng ITS 4): đánh số theo THỨ TỰ ĐỌC trước khi thay — phép thay bên dưới xử lý ngoặc
        # TRONG CÙNG trước, nên «(Turner 2021, PMID a (… Bernal 2017, PMID b))» từng cho Bernal số nhỏ hơn Turner dù
        # đứng sau ⇒ đề cương nộp lệch thứ tự Vancouver (trục trich_dan_tong_quan LỆCH MỀM, G10-AUTO-11 REVIEW)
        for p in re.findall(r"PMID:?\s*(\d{5,9})", text):
            self.so(p)

        def _ngoac(m: re.Match) -> str:
            k = self.so(m.group(2))
            truoc = m.group(1).strip(" ,;")
            # 17/11/2026 (kiểm nội dung trích dẫn bằng Claude API, đề cương BTM): «(Ogundimu 2016, PMID 26964707: <lời
            # giải thích>)» từng thành «[41]» trần — mất lời giải thích, câu đọc như
            # bài [41] ủng hộ ngưỡng cứng mà bài phản đối. Lời sau dấu «:»/«—» là NỘI DUNG, phải giữ.
            duoi = re.sub(r"^\s*[,;]?\s*(?:DOI|doi)\s*:?\s*10\.\d{4,9}/\S+?(?=[:;—–]|$)", "", m.group(3) or "")
            # 05/12/2026: «(Bernal 2017, PMID a; Turner 2021, PMID b)» — PMID sau dấu «;»/«,» nằm ở phần đuôi và từng
            # bị BỎ cùng phần đuôi (câu phương pháp ITS của đề cương nộp mất Turner 2021) ⇒ đánh số đủ, gộp một ngoặc
            them: List[int] = []
            # 30/12/2026: «(PMID a, b)» — số thứ hai không có chữ PMID từng bị bỏ
            if re.match(r"^\s*[;,]", duoi) and re.search(r"PMID:?\s*\d{5,9}|^\s*[;,]\s*\d{7,8}\b", duoi):
                them = [x for x in (self.so(p) for p in re.findall(
                    r"(?<!\d)(\d{7,8}|(?<=PMID )\d{5,6}|(?<=PMID: )\d{5,6})(?!\d)", duoi)) if x]
                duoi = ""
            ghi = re.sub(r"^\s*[:—–]\s*", "", duoi).strip(" ,;") if re.match(r"^\s*[:—–]", duoi) else ""
            so = list(dict.fromkeys(x for x in (k, *them) if x))
            if not so:
                noi = "; ".join(x for x in (truoc, ghi) if x)
                return f" ({noi})" if noi else ""
            nhan = ", ".join(str(x) for x in so)
            return f" ({ghi} [{nhan}])" if ghi else f" [{nhan}]"

        text = re.sub(r"\s*\(([^()]*?)[,;]?\s*PMID:?\s*(\d{5,9})([^()]*)\)", _ngoac, text)

        def _tran(m: re.Match) -> str:
            k = self.so(m.group(1))
            return f"[{k}]" if k else ""

        # 17/11/2026 (đề cương BTM): «PMID n, DOI 10.x/…» — DOI đi kèm cùng một bài ⇒ thay/bỏ cả cụm; bỏ PMID chưa kiểm
        # để lại khoảng trắng trước dấu câu ⇒ dọn (chỉ khi thực sự có PMID bị thay, không đụng văn bản khác).
        moi = re.sub(r"PMID:?\s*(\d{5,9})(?:\s*[,;]?\s*(?:DOI|doi)\s*:?\s*10\.\d{4,9}/[^\s,;)]*[^\s,;).])?", _tran,
                     text)
        if moi != text:
            moi = re.sub(r"[ \t]+([,.;:)])", r"\1", moi)
            moi = re.sub(r"\([ \t]+", "(", moi)
            moi = re.sub(r"[ \t]{2,}", " ", moi)
        return moi

    def nguon(self, s: Any) -> Tuple[str, str]:
        """Tách chuỗi nguồn «PMID: n (Nhãn) — mô tả» thành (cụm nhắc nguồn có số [k], mô tả đã sạch)."""
        s = str(s or "")
        m = re.match(r"\s*PMID:?\s*(\d{5,9})\s*(?:\(([^()]+)\))?\s*[—–-]?\s*(.*)$", s)
        if not m:
            return "", lam_sach(self.thay(s))
        k = self.so(m.group(1))
        nhan = lam_sach(m.group(2) or "")
        cum = (f"{nhan} [{k}]" if nhan else f"[{k}]") if k else nhan
        return cum, lam_sach(self.thay(m.group(3)))

    def danh_muc(self) -> List[str]:
        import run_g10_assemble as G10A  # noqa: PLC0415

        ra = []
        for i, pmid in enumerate(self.thu_tu, 1):
            dong = G10A._vancouver(pmid, self.md.get(pmid) or {})
            if dong:
                ra.append(f"{i}. {dong}")
        return ra


def _trich_dan(out_dir: Path) -> Tuple[Dict[str, dict], set]:
    """Metadata A12 đã phân giải + tập PMID «sạch» (đã kiểm rút bài, không bị rút). Vắng biên nhận ⇒ rỗng."""
    try:
        md = json.loads((out_dir / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8")).get("metadata") or {}
    except (OSError, ValueError, AttributeError):
        md = {}
    md = {str(k): v for k, v in md.items() if isinstance(v, dict) and v.get("status") == "resolved"}
    try:
        rc = json.loads((out_dir / "A12_RETRACTION_RECEIPT.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rc = {}
    kq = rc.get("results") or {}
    sach = set()
    for p in rc.get("pmids_checked") or []:
        r = kq.get(str(p)) or {}
        if str(r.get("status", "ok")).lower() in ("ok", "clean", "not_retracted"):
            sach.add(str(p))
    return md, sach


# ══════════════════════════════════════════════════════════════════════════════════════════════════ dữ liệu nguồn
def _doc_json(p: Path) -> dict:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def _doc_csv(p: Path) -> List[Dict[str, str]]:
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f)]
    except (OSError, csv.Error):
        return []


_TIEU_DE_CHUAN = {"GRAMMS": "QUALITY OF MIXED METHODS STUDIES", "RECORD": "(RECORD)"}


def nap_nhan_bien_phai_sinh(out_dir: Path) -> None:
    """Nhãn biến PHÁI SINH (xn_du, phan_loai_btm…) từ `_bien-phai-sinh.csv` vào NHAN_BIEN (không đè nhãn từ điển thô).

    17/11/2026 (đề cương BTM): biến phái sinh không có trong từ điển thô ⇒ tên biến trong văn xuôi bị xoá trơn
    («người có khác 9»). Bỏ tiền tố vai trò «KẾT CỤC CHÍNH —» của nhãn."""
    for r in _doc_csv(Path(out_dir) / "_bien-phai-sinh.csv"):
        ten, nhan = str(r.get("ten_bien") or "").strip(), str(r.get("nhan") or "").strip()
        if ten and nhan:
            NHAN_BIEN.setdefault(ten, re.sub(r"^\s*kết\s+cục\s+(?:chính|phụ)[^—–]*[—–]\s*", "", nhan, flags=re.I))


class _TruongTrichDan(dict):
    """Trường G1 do PI viết: `.get` đổi trích dẫn liền «PMID n» thành số Vancouver (PMID đã qua A12) hoặc bỏ (chưa
    qua) NGAY lúc đọc — tức theo đúng thứ tự xuất hiện trong văn bản như mọi trích dẫn khác (17/11/2026). Đo trên BTM:
    22 chỗ in trường G1 tự do (lý do thiết kế, thời điểm kết cục…) từng in PMID thô vào văn bản nộp (K6). Chuỗi không
    có «PMID» và giá trị không phải chuỗi giữ nguyên."""

    def __init__(self, goc: Any, nguon: "Nguon") -> None:
        super().__init__(goc if isinstance(goc, dict) else {})
        self._nguon = nguon

    def get(self, k: Any, mac_dinh: Any = None) -> Any:
        v = super().get(k, mac_dinh)
        td = getattr(self._nguon, "td", None)
        return td.thay(v) if isinstance(v, str) and td is not None and "PMID" in v else v


class Nguon:
    """Gom dữ kiện đã chốt của một đề tài (chỉ đọc)."""

    def __init__(self, out_dir: Path, study: str) -> None:
        import research_study_spec as RS  # noqa: PLC0415
        import run_g10_assemble as G10A  # noqa: PLC0415

        self.out, self.study = Path(out_dir), study
        self.cps = G10A.load_checkpoints(self.out)
        self.meta = G10A.load_meta(self.out)
        try:
            sap = RS.sap_song(study, self.out, repo_root=BASE)
        except Exception:  # noqa: BLE001 — SAP chưa có/không đọc được: StudySpec vẫn dựng được từ checkpoint
            sap = None
        self.spec = RS.build_study_spec(study, self.cps, self.meta, sap=sap)
        gp = self.meta.get("gate_params") or {}
        self.g0, self.g1, self.g2, self.g3 = (gp.get(g) or {} for g in ("G0", "G1", "G2", "G3"))
        self.g1 = _TruongTrichDan(self.g1, self)
        self.g3cp = self.cps.get("G3") or {}
        self.thiet_ke = str(self.g1.get("design") or (self.spec.get("design") or {}).get("code") or
                            self.g3cp.get("design_code") or "").strip()
        self.sap_text = self._doc(f"G4_A5_SAP_FINAL_{study}.md")
        self.g0raw = _doc_json(self.out / "G0_pubmed_raw.json")
        self.g2_text = self._doc(f"G2_A3_ETHICS_PACKAGE_{study}.md")
        tu_dien = self.out / f"G5_REDCap_dictionary_{study}.csv"
        self.tu_dien = _doc_csv(tu_dien) if tu_dien.is_file() else _doc_csv(self.out / "_bo-bien-rieng.csv")
        self.ma_tran = _doc_csv(self.out / "_ma-tran-muc-tieu-bien.csv")
        NHAN_BIEN.clear()
        NHAN_BIEN.update({r.get("Variable / Field Name", ""): re.sub(r"\s*\([^()]*\)$", "", r.get("Field Label") or "")
                          for r in self.tu_dien if r.get("Variable / Field Name")})
        nap_nhan_bien_phai_sinh(self.out)
        md, sach = _trich_dan(self.out)
        self.td = TrichDan(md, sach)
        self.ung_vien = self._ung_vien()
        #: câu theo SAGER 2016 còn thiếu, theo chỗ đặt — `dung_de_cuong` đo sau lượt dựng đầu (`gioi_tinh_sager`)
        self.gioi: Dict[str, List[Tuple[str, str]]] = {}

    def _ung_vien(self) -> List[str]:
        """PMID mà TLTK đề cương nộp phải phủ: tài liệu của đề tài (StudySpec), nguồn dẫn ở SAP, đề cương lắp G10, tham
        số G3 (*_source) và danh mục trích dẫn — trừ bài chủ nhiệm đã LOẠI; DOI tài liệu chuẩn quy về PMID. Chỉ giữ
        PMID đã phân giải và sạch rút bài (A12) — nguồn chưa kiểm chứng không vào đề cương nộp."""
        import danh_muc_trich_dan as DMT  # noqa: PLC0415

        ds = [str(x) for x in (self.s("references", "pmids") or [])]
        if _hh().khoi(self.meta):
            ds += list(_hh().PMID_CHUAN)  # GRAMMS + COREQ — vẫn chỉ giữ khi A12 đã xác nhận sạch (lọc ở cuối hàm)
        # 17/11/2026: văn bản cổng dùng CHUNG với trục trich_dan_tong_quan (thêm thiết kế G1 A2 + bộ biến G3 — trước chỉ
        # SAP, đề cương lắp G10 và G3 *_source); DOI tài liệu chuẩn quy về PMID qua cặp đã xác minh.
        ds += DMT.pmid_cua_van_ban(*DMT.van_ban_nguon_cong(self.out, self.study, self.meta))
        loai: set = set()
        try:
            for k, v in (DMT.trich_dan(self.out, self.study) or {}).items():
                if str(k).startswith("pmid:"):
                    ds.append(str(k).split(":", 1)[1])
            loai = {str(k).split(":", 1)[1] for k in (DMT.loai_bo(self.out, self.study) or {}) if
                    str(k).startswith("pmid:")}
        except Exception:  # noqa: BLE001 — danh mục vắng/hỏng: dùng các nguồn còn lại
            pass
        return [p for p in dict.fromkeys(ds) if p in self.td.cho_phep and p not in loai]

    def chuan(self, ten: str) -> str:
        """« [k]» cho chuẩn báo cáo tên `ten` (vd «SPIRIT 2025») khi nó là nguồn đã kiểm chứng của đề tài. Chuẩn mà
        tiêu đề bài gốc không mang tên viết tắt (GRAMMS — O'Cathain 2008) khớp qua `_TIEU_DE_CHUAN`."""
        khoa = _TIEU_DE_CHUAN.get(ten.upper(), ten.upper())
        for p in self.ung_vien:
            if khoa in str((self.td.md.get(p) or {}).get("title") or "").upper():
                k = self.td.so(p)
                return f" [{k}]" if k else ""
        return ""

    def _doc(self, ten: str) -> str:
        try:
            return (self.out / ten).read_text(encoding="utf-8")
        except OSError:
            return ""

    def s(self, *duong: str) -> Any:
        cur: Any = self.spec
        for k in duong:
            cur = cur.get(k) if isinstance(cur, dict) else None
        return cur

    @property
    def tong_hop(self) -> bool:
        return self.study.upper().startswith(TIEN_TO_TONG_HOP) or self.meta.get("study_kind") == "synthetic_test"


# ══════════════════════════════════════════════════════════════════════════════════════════════════ SAP
_MUC_SAP_RE = re.compile(r"^###\s*§\s*(\d+)\s+([^\n]*)$", re.MULTILINE)


def muc_sap(sap_text: str) -> Dict[int, List[Tuple[str, str]]]:
    """Các mục §n của SAP → danh sách (nhãn, nội dung) của từng gạch đầu dòng (dòng con gộp vào nhãn cha)."""
    ra: Dict[int, List[Tuple[str, str]]] = {}
    vi_tri = list(_MUC_SAP_RE.finditer(sap_text))
    for i, m in enumerate(vi_tri):
        than = sap_text[m.end(): vi_tri[i + 1].start() if i + 1 < len(vi_tri) else len(sap_text)]
        than = than.split("\n---", 1)[0].split("\n## ", 1)[0]
        dong: List[Tuple[str, str]] = []
        for ln in than.splitlines():
            mm = re.match(r"^(\s*)-\s+(.*\S)\s*$", ln)
            if not mm:
                continue
            noi = mm.group(2)
            nhan = ""
            m2 = re.match(r"\*\*([^*]+?):?\*\*:?\s*(.*)$", noi)
            if m2:
                nhan, noi = m2.group(1).strip().rstrip(":"), m2.group(2)
            if mm.group(1) and dong:
                dong.append(("•", noi))
            else:
                dong.append((nhan, noi))
        ra[int(m.group(1))] = dong
    return ra


def tieu_de_sap(sap_text: str) -> Dict[int, str]:
    """Tên mục §n của SAP đổi sang chữ thường câu («TỔNG HỢP ĐỊNH LƯỢNG (thay …)» → «Tổng hợp định lượng»).
    Mục «KHÔNG ÁP DỤNG» trả rỗng (bỏ)."""
    ra: Dict[int, str] = {}
    for m in _MUC_SAP_RE.finditer(sap_text):
        t = re.sub(r"\s*\(.*$", "", m.group(2)).replace("+ SEED", "").strip()
        if t.upper().startswith("KHÔNG ÁP DỤNG") or t.upper().startswith("KHÔNG KIỂM ĐỊNH"):
            ra[int(m.group(1))] = ""
            continue
        t = {"TRUSTWORTHINESS": "Độ tin cậy của kết quả định tính"}.get(t.upper(), t)
        if t.isupper():
            t = _hoa_dau(re.sub(r"[\wÀ-ỹ]+", lambda x: x[0] if x[0] in _GIU_HOA else x[0].lower(), t))
        ra[int(m.group(1))] = t
    return ra


def bang_sap(sap_text: str) -> List[Tuple[str, List[str]]]:
    """Khung bảng kết quả (§11) của SAP: [(tiêu đề, các dòng bảng markdown)]."""
    m = re.search(r"^###\s*§\s*11\b[^\n]*\n(.*?)(?=^###\s*§|\Z)", sap_text, re.MULTILINE | re.DOTALL)
    if not m:
        return []
    ra: List[Tuple[str, List[str]]] = []
    tieu_de, bang = "", []
    for ln in m.group(1).splitlines():
        t = re.match(r"^\*\*(.+?)\*\*\s*$", ln.strip())
        if t:
            if bang:
                ra.append((tieu_de, bang))
            tieu_de, bang = t.group(1).rstrip(":"), []
        elif ln.lstrip().startswith("|"):
            bang.append(ln.strip())
        elif bang and not ln.strip():
            ra.append((tieu_de, bang))
            tieu_de, bang = "", []
    if bang:
        ra.append((tieu_de, bang))
    return [(t, b) for t, b in ra if len(b) >= 2]


def _o_bang(o: str) -> str:
    o = re.sub(r"\[(?:CẦN|CẦN)[^\]]*\]", "", o)
    o = re.sub(r"_{2,}", "…", o)
    o = re.sub(r"\(\s*_\s*\)", "(…)", o)
    return lam_sach(o) if o.strip() else ""


# ══════════════════════════════════════════════════════════════════════════════════════════════════ phiếu & biến số
_NHOM_VAI = (
    ("PHẦN 1. THÔNG TIN HÀNH CHÍNH", ("hanh_chinh", "dinh_danh")),
    ("PHẦN 2. ĐẶC ĐIỂM CHUNG CỦA ĐỐI TƯỢNG", ("hiep_bien", "mo_ta", "yeu_to", "nhieu", "dieu_chinh")),
    ("PHẦN 3. CAN THIỆP / PHƠI NHIỄM", ("phoi_nhiem", "can_thiep", "du_bao", "xet_nghiem")),
    # 05/12/2026: biến tổn hại (vai «ton_hai») là kết cục an toàn, không phải đặc điểm chung của đối tượng
    ("PHẦN 4. KẾT CỤC", ("ket_cuc_chinh", "ket_cuc_phu", "ton_hai", "su_kien", "thoi_gian", "thoi_gian_den_su_kien",
                         "chi_phi", "tham_chieu", "ket_cuc")),
)


def _lua_chon(chuoi: str) -> List[Tuple[str, str]]:
    ra = []
    for phan in str(chuoi or "").split("|"):
        m = re.match(r"\s*([^,]+?)\s*,\s*(.+?)\s*$", phan)
        if m:
            ra.append((m.group(1), m.group(2)))
    return ra


def _so_hien(s: str) -> str:
    """Số trong phiếu/bảng biến số theo kiểu Việt Nam (soát 20/11/2026): thập phân dấu phẩy («0.1» → «0,1»), nhóm nghìn
    bằng dấu chấm từ 5 chữ số («10000» → «10.000»; số 4 chữ số giữ nguyên để không nhầm năm «1950–2026»); ngày ISO
    «2026-01-01» → «01/01/2026». Chuỗi khác giữ nguyên."""
    s = (s or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m[3]}/{m[2]}/{m[1]}"
    m = re.fullmatch(r"(-?)(\d+)(?:\.(\d+))?", s)
    if not m:
        return s
    nguyen = f"{int(m[2]):,}".replace(",", ".") if len(m[2]) >= 5 else m[2]
    return m[1] + nguyen + (f",{m[3]}" if m[3] else "")


_TU_THU_BAC = re.compile(r"\b(?:rất|hoàn toàn|mức|bình thường|trung lập|nhẹ|vừa|nặng|thấp|cao|kém|tốt)\b", re.I)


def _o_tra_loi(r: Dict[str, str]) -> str:
    kieu = (r.get("Field Type") or "").strip()
    if kieu in ("radio", "dropdown", "checkbox"):
        return "  ".join(f"☐ {ma}. {nhan}" for ma, nhan in _lua_chon(r.get("Choices, Calculations, OR Slider Labels")))
    if kieu in ("yesno", "truefalse"):
        return "☐ 1. Có  ☐ 0. Không"
    kiem = (r.get("Text Validation Type OR Show Slider Number") or "").strip()
    if kiem.startswith("date"):
        return "…… /…… /…………"
    lo, hi = (r.get("Text Validation Min") or "").strip(), (r.get("Text Validation Max") or "").strip()
    if kiem in ("integer", "number") or lo or hi:
        return f"{CHAM}" + (f" (từ {_so_hien(lo)} đến {_so_hien(hi)})" if lo and hi else "")
    if kieu == "calc":
        return "(tính từ các câu trên)"
    return CHAM


def _loai_bien(r: Dict[str, str]) -> str:
    kieu = (r.get("Field Type") or "").strip()
    kiem = (r.get("Text Validation Type OR Show Slider Number") or "").strip()
    if kieu == "calc":
        return "Tính toán"
    if kieu in ("radio", "dropdown", "checkbox", "yesno", "truefalse"):
        lc = _lua_chon(r.get("Choices, Calculations, OR Slider Labels"))
        if kieu == "checkbox":
            return "Định danh (chọn nhiều)"
        if (len(lc) or 2) == 2:
            return "Nhị phân"
        # «Định danh/thứ bậc» (trước 20/11/2026) bỏ lửng cho người đọc: thang có thứ tự (Likert «Rất … / Bình thường /
        # …») là thứ bậc, còn lại là định danh.
        return "Thứ bậc" if sum(1 for _ma, nhan in lc if _TU_THU_BAC.search(nhan)) >= 2 else "Định danh"
    if kiem.startswith("date"):
        return "Ngày tháng"
    if kiem in ("integer", "number"):
        return "Định lượng"
    return "Chuỗi ký tự"


def _vai(n: Nguon) -> Dict[str, Dict[str, str]]:
    return {r.get("bien", ""): r for r in n.ma_tran if r.get("bien")}


def phieu_thu_thap(n: Nguon) -> List[str]:
    """Phiếu thu thập số liệu dựng từ từ điển dữ liệu (đã chốt ở G3/G5), chia phần theo vai trò biến."""
    if not n.tu_dien:
        return [f"Phiếu thu thập số liệu: {CHAM}"]
    vai = _vai(n)
    nhom: Dict[str, List[Dict[str, str]]] = {t: [] for t, _ in _NHOM_VAI}
    for r in n.tu_dien:
        ten = r.get("Variable / Field Name") or ""
        v = (vai.get(ten) or {}).get("vai_tro", "")
        mac_dinh = _NHOM_VAI[3][0] if re.search(r"tháng\s*\d|tuần\s*\d|năm\s*\d|sau\s+\d|tại thời điểm",
                                                 r.get("Field Label") or "") else _NHOM_VAI[1][0]
        tieu_de = next((t for t, cac in _NHOM_VAI if v in cac), mac_dinh)
        if ten == "record_id" or ten.startswith("ngay") and not v:
            tieu_de = _NHOM_VAI[0][0]
        nhom[tieu_de].append(r)
    dong: List[str] = []
    stt = 0
    so_phan = 0
    for tieu_de, ds in nhom.items():
        if not ds:
            continue
        # 17/11/2026 (phản biện máy Claude API): phần rỗng bị bỏ mà số giữ nguyên ⇒ «PHẦN 2 → PHẦN 4»; mã biến bọc
        # dấu ` đọc như mã phần mềm. Đánh số liên tục; mã biến để trần (cột «Mã biến» là của người nhập liệu).
        so_phan += 1
        # ngoài f-string: Python 3.11 cấm «\» trong biểu thức f-string
        ten_phan = re.sub(r"^PHẦN \d+\.", f"PHẦN {so_phan}.", tieu_de)
        dong += [f"**{ten_phan}**", "",
                 "| Câu | Nội dung | Trả lời | Mã biến |", "|---|---|---|---|"]
        for r in ds:
            stt += 1
            nhan = lam_sach(r.get("Field Label") or "") or CHAM
            dong.append(f"| {stt} | {nhan} | {_o_tra_loi(r)} | {r.get('Variable / Field Name')} |")
        dong.append("")
    dong.append("Người thu thập: ……………………………   Ngày thu thập: …… /…… /…………")
    return dong


def cong_thuc_doc(calc: Any) -> str:
    """Công thức biến tính toán (trường calc REDCap) dạng người đọc: bỏ ngoặc vuông tên biến, tách round(…, k) thành
    «làm tròn k chữ số thập phân», mũ 2 ⇒ «²». 17/11/2026: trước đó công thức đi qua bộ tách lựa chọn «mã, nhãn» ⇒
    dấu phẩy của round() bị cắt thành «round(([tuoi]*[ast])/(…)) = 2)» (FIB-4 giả lập, BMI của BTM)."""
    t = re.sub(r"\s+", " ", str(calc or "")).strip()
    lam_tron = None
    m = re.fullmatch(r"round\((.*),\s*(\d+)\s*\)", t, re.I)
    if m:
        t, lam_tron = m.group(1).strip(), m.group(2)
    t = re.sub(r"\[([A-Za-z_][A-Za-z0-9_]*)\]", r"\1", t)
    t = re.sub(r"\s*\^\s*2\b", "²", t)
    if not t:
        return "Tính toán từ các biến khác"
    return f"= {t}" + (f" (làm tròn {lam_tron} chữ số thập phân)" if lam_tron else "")


def bang_bien_so(n: Nguon) -> List[str]:
    if not n.tu_dien:
        return [f"Bảng biến số: {CHAM}"]
    vai = _vai(n)
    dong = ["| Mã biến | Tên biến | Loại biến | Giá trị/cách mã hoá | Nguồn thu thập |", "|---|---|---|---|---|"]
    for r in n.tu_dien:
        ten = r.get("Variable / Field Name") or ""
        la_calc = (r.get("Field Type") or "").strip() == "calc"
        lc = [] if la_calc else _lua_chon(r.get("Choices, Calculations, OR Slider Labels"))
        if la_calc:
            ma = cong_thuc_doc(r.get("Choices, Calculations, OR Slider Labels"))
        elif lc:
            ma = "; ".join(f"{a} = {lam_sach(b)}" for a, b in lc)
        elif (r.get("Field Type") or "") in ("yesno", "truefalse"):
            ma = "1 = Có; 0 = Không"
        else:
            lo, hi = (r.get("Text Validation Min") or "").strip(), (r.get("Text Validation Max") or "").strip()
            ma = f"{_so_hien(lo)}–{_so_hien(hi)}" if lo and hi else ("dd/mm/yyyy" if "date" in (r.get(
                "Text Validation Type OR Show Slider Number") or "") else "Giá trị ghi nhận")
        nguon = lam_sach((vai.get(ten) or {}).get("cong_cu", "")) or "Phiếu thu thập số liệu"
        nguon = CTB.hoa_dau(nguon)
        dong.append(f"| {ten} | {lam_sach(r.get('Field Label') or '')} | {_loai_bien(r)} | {ma} | {nguon} |")
    return dong


# ══════════════════════════════════════════════════════════════════════════════════════════════════ phiếu đồng ý
def _khoi_icf(g2_text: str) -> str:
    m = re.search(r"^##\s*TÀI LIỆU 4\b[^\n]*\n(.*?)(?=^##\s*TÀI LIỆU [5-9]\b|\Z)", g2_text, re.MULTILINE | re.DOTALL)
    if not m:
        return ""
    k = re.search(r"```\s*\n(.*?)\n```", m.group(1), re.DOTALL)
    return k.group(1) if k else ""


def _la_tieu_de_hoa(chu: str) -> bool:
    """Từ IN HOA của tiêu đề mục (kể cả từ ngắn «Ý», «RO», «KỲ», «HỖ»)."""
    chu = re.sub(r"[^\wÀ-ỹ]", "", chu)
    return bool(chu) and chu == chu.upper() and chu != chu.lower()


# Từ nối cuối dòng ⇒ dòng sau là phần tiếp của câu dù mở đầu bằng chữ hoa («… được bảo vệ theo» ⏎ «Luật …»).
_TU_NOI_CUOI = re.compile(r"(?:\b(?:theo|của|và|với|tại|cho|từ|trong|khi|là|được|các|những|có|không|hoặc|nếu|về|"
                          r"đến|vì|do|bởi|như|mà|thì|để)|[,/(–—-])$", re.IGNORECASE)


def phieu_dong_y(n: Nguon) -> List[str]:
    """Bản thông tin và phiếu đồng ý (Tài liệu 4 của hồ sơ đạo đức) chuyển sang văn bản liền mạch, đã làm sạch.

    Khuôn G2 là khối chữ đơn cách (khung ═/│, dòng ngắt cứng): mục «1. MỤC ĐÍCH…» thành tiêu đề đậm; dòng nối
    (bắt đầu chữ thường) gộp vào đoạn; mỗi câu/ý bắt đầu chữ hoa thành đoạn riêng; ô tích «☐» và các bước thành danh
    sách; mục chỉ để ghi «không áp dụng» (vd mẫu sinh học) và bước «không áp dụng» bị bỏ, các bước đánh số lại."""
    tho = _khoi_icf(n.g2_text)
    if not tho:
        return [f"Bản thông tin và phiếu đồng ý tham gia: {CHAM}"]
    ra: List[str] = []
    # dòng THÔ: làm sạch từng dòng rồi mới nối thì mất dấu phẩy, dấu chấm phẩy ở chỗ ngắt (31/12/2026); chỗ xuống đoạn
    # vẫn quyết theo dòng đã làm sạch (`dong_truoc`) nên bố cục đoạn không đổi
    doan: List[str] = []
    dong_truoc = ""
    y_tho = ""  # lời thô của gạch đầu dòng cuối, cùng lẽ
    buoc = 0
    bo_muc = bo_ngoac = False

    def _xa() -> None:
        if doan:
            ra.extend([lam_sach(" ".join(doan)), ""])
            doan.clear()

    for ln in tho.splitlines():
        t = ln.strip().strip("│").strip()
        if bo_ngoac:  # đuôi ghi chú ngoặc của tiêu đề mục («… (đề tài có lấy mẫu máu/mô/dịch» ⏎ «cơ thể)»)
            bo_ngoac = ")" not in t
            continue
        if not t or re.fullmatch(r"[─━═\-–—┌┐└┘│\s]+", t):
            _xa()
            continue
        if re.search(r"do AI hỗ trợ soạn thảo|Cần chủ nhiệm kiểm chứng và HĐ|^\"?Tài liệu này", t):
            continue
        if re.search(r"\bDRAFT\b", t):
            t = re.sub(r"\bDRAFT\s*", "", t).strip(" ,—")
        if re.search(r"số IRB|Số phê duyệt", t, re.IGNORECASE):
            t = f"Số phê duyệt của Hội đồng Đạo đức: {CHAM}"
        t = t.replace("(GIẢ LẬP — hồ sơ chưa có)", CHAM).replace("chưa có thông tin", CHAM)
        mt = re.match(r"^(\d+[a-h]?)\.\s+(.+)$", t)
        if mt:
            tu = mt.group(2).split()
            hoa = []
            for w in tu:
                if not _la_tieu_de_hoa(w) and not re.fullmatch(r"[/&–—-]+", w):
                    break
                hoa.append(w)
            if len(hoa) >= 2:
                _xa()
                bo_muc = False
                ra += [f"**{mt.group(1)}. {' '.join(hoa).rstrip(',(')}**", ""]
                du = " ".join(tu[len(hoa):]).strip()
                if du.startswith("(") and ")" not in du:
                    bo_ngoac = True
                elif du and not du.startswith("("):
                    doan.append(du)
                    dong_truoc = lam_sach(du)
                continue
        if re.fullmatch(r"PHẦN [A-ZÀ-ỸĐ ,]+(?:\(.*\))?", t) or t.startswith("PHIẾU ĐỒNG Ý THAM GIA"):
            _xa()
            bo_muc = False
            ra += [f"**{t}**", ""]
            continue
        if bo_muc:
            continue
        if re.search(r"Không áp dụng\s*[—–-]", t):
            if re.match(r"☐\s*Bước", t):
                continue
            k = len(ra) - 1
            while k >= 0 and not ra[k].startswith("**"):
                k -= 1
            if k >= 0 and re.match(r"\*\*\d+[a-h]?\.", ra[k]):  # mục con chỉ ghi «không áp dụng» ⇒ bỏ cả mục
                del ra[k:]
                doan.clear()
                bo_muc = True
                continue
        mb = re.match(r"☐\s*Bước\s*\d+\s*:\s*(.*)$", t)
        if mb:
            _xa()
            buoc += 1
            y_tho = f"Bước {buoc}: {mb.group(1)}"
            ra.append("- " + lam_sach(y_tho))
            continue
        if t.startswith("☐"):
            _xa()
            ra.append(f"- {t}")
            continue
        if ra and ra[-1].startswith("- ") and not doan and t[:1].islower():
            # dòng ngắt cứng của một gạch đầu dòng (rủi ro dài) — nối lại rồi làm sạch cả dòng
            y_tho += " " + t
            ra[-1] = ra[-1] + " " + t if ra[-1].startswith("- ☐") else "- " + lam_sach(y_tho)
            continue
        if re.match(r"^[•✅∎]\s*", t):
            _xa()
            y_tho = re.sub(r"^[•✅∎]\s*", "", t)
            ra.append("- " + lam_sach(y_tho))
            continue
        if re.match(r"^(?:Họ tên|Ký tên|Ngày)\b", t):
            _xa()
            ra += [re.sub(r"_{3,}", "……………………", lam_sach(t)), ""]
            continue
        sach = lam_sach(t)
        tu_dau = sach.split(" ", 1)[0]
        nhan_manh = len(tu_dau) > 1 and tu_dau == tu_dau.upper() and tu_dau != tu_dau.lower()
        if doan and (sach[:1].isupper() or sach[:1].isdigit()) and dong_truoc[-1:] in ".:;)" + "…":
            _xa()  # câu/ý mới
        elif doan and sach[:1].isupper() and not nhan_manh and not _TU_NOI_CUOI.search(dong_truoc):
            _xa()  # ý mới của khuôn (gạch đầu dòng đã mất ký hiệu) — trừ dòng nối sau từ nối / chữ in hoa nhấn mạnh
        doan.append(t)
        dong_truoc = sach
    _xa()
    gon, truoc = [], ""
    for d in ra:
        if d == "" and truoc == "":
            continue
        if d and not d.startswith("- ") and truoc.startswith("- "):
            gon.append("")  # kết thúc danh sách trước đoạn/tiêu đề — không để Markdown gộp vào gạch đầu dòng cuối
        gon.append(d)
        truoc = d
    return gon


def _luc_huy_bang_noi(out_dir: Path) -> str:
    """Thời điểm huỷ bảng nối mã theo quy trình dữ liệu ĐÃ CHỐT (`_quy-trinh-du-lieu.csv`, mục huy_bang_noi) — vd «sau
    khi khoá dữ liệu». Chưa chốt ⇒ câu khuôn chung «sau khi kết thúc nghiên cứu».

    17/11/2026 (giả lập dữ liệu trên khung BTM): đơn miễn đồng thuận ghi cứng «huỷ sau khi kết thúc nghiên cứu» trong
    khi mục bảo mật và DMP của CÙNG đề cương in quy trình đã chốt «huỷ sau khi khoá dữ liệu» ⇒ hai thời điểm khác
    nhau."""
    import quy_trinh_du_lieu as QT  # noqa: PLC0415

    dong, _, _ = QT.doc_bang(Path(out_dir))
    for r in dong or []:
        if r.get("muc") == "huy_bang_noi":
            m = re.search(r"h(?:uỷ|ủy)\s+(sau khi [^;.,]+)", unicodedata.normalize("NFC", r.get("gia_tri") or ""))
            if m:
                return m.group(1).strip()
    return "sau khi kết thúc nghiên cứu"


def don_mien_dong_thuan(n: Nguon) -> List[str]:
    hoi_cuu = "RETRO" in str(n.g2.get("recruitment_mode") or "").upper() or "hồi cứu" in lam_sach(
        n.g1.get("design_rationale")).lower()
    ly_do = ("Đề tài chỉ sử dụng dữ liệu hồi cứu trích từ hồ sơ bệnh án; dữ liệu được khử định danh trước khi phân "
             "tích. Việc liên lạc lại từng người bệnh để xin đồng ý là không khả thi, và nghiên cứu không làm thay đổi "
             "chăm sóc của người bệnh nên nguy cơ là tối thiểu.") if hoi_cuu else f"Lý do đề nghị: {CHAM}"
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    # 10/12/2026 (YC-06): biến thể chỉ dùng dữ liệu TỔNG HỢP công bố (ngẫu nhiên Mendel trên thống kê tóm tắt GWAS)
    # khai lý do riêng — câu «hồi cứu hồ sơ bệnh án» sai sự thật, ô [CẦN] để trống đơn nộp Hội đồng
    ly_do_bt = (BTTK.BIEN_THE.get(str((BTTK.khoi(n.meta) or {}).get("ma") or "")) or {}).get("ly_do_mien_dong_thuan")
    if ly_do_bt:  # lời khai của biến thể thắng suy đoán «hồi cứu hồ sơ bệnh án»
        ly_do = f"Lý do đề nghị: {ly_do_bt}"
    import can_cu_dao_duc as CCDD  # noqa: PLC0415

    ll = n.g2.get("mien_icf_lap_luan") if isinstance(n.g2.get("mien_icf_lap_luan"), dict) else {}
    khoa, nhan = CCDD.DIEU_KIEN_TT43
    doi_chieu = lam_sach(ll.get(khoa)) or CHAM  # Hội đồng cần biết đề tài thuộc trường hợp miễn nào của Thông tư 43
    return [ly_do, "", f"{nhan}. {doi_chieu}", "",
            f"Căn cứ đề nghị: {CCDD.CAN_CU_MIEN_DONG_THUAN_VAN_BAN_NOP}", "",
            "Nhóm nghiên cứu cam kết: chỉ trích những thông tin cần cho mục tiêu nghiên cứu; không ghi họ tên, địa "
            "chỉ, số điện thoại của người bệnh vào phiếu; bảng đối chiếu mã nghiên cứu với hồ sơ được lưu riêng, có "
            f"phân quyền và huỷ {_luc_huy_bang_noi(n.out)}; kết quả chỉ công bố ở dạng tổng hợp.", "",
            "Kính đề nghị Hội đồng Đạo đức xem xét cho phép miễn thủ tục đồng thuận tham gia nghiên cứu.", "",
            "Chủ nhiệm đề tài (ký, ghi rõ họ tên): ……………………………   Ngày: …… /…… /…………"]


# ══════════════════════════════════════════════════════════════════════════════════════════════════ các chương
_TEN_THIET_KE = {
    "rct": "thử nghiệm lâm sàng ngẫu nhiên có đối chứng, song song hai nhánh",
    "cohort": "nghiên cứu thuần tập",
    "case_control": "nghiên cứu bệnh – chứng",
    "cross_sectional": "nghiên cứu cắt ngang mô tả",
    "diagnostic": "nghiên cứu đánh giá độ chính xác chẩn đoán",
    "prediction": "nghiên cứu phát triển và kiểm định mô hình dự báo",
    "sr_ma": "tổng quan hệ thống và phân tích gộp",
    "qualitative": "nghiên cứu định tính",
}
def ten_thiet_ke(n: "Nguon") -> str:
    """Tên thiết kế cho văn xuôi: cắt ngang có mục tiêu PHÂN TÍCH ⇒ «cắt ngang mô tả có phân tích» (17/11/2026 — trục
    mo_ta_thiet_ke TK-01 báo đề cương BTM ghi «cắt ngang mô tả» dù MT3 phân tích yếu tố liên quan)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import skill_standards as SK  # noqa: PLC0415

    # 04/12/2026: đề tài khai biến thể thiết kế (gate_params.G1.bien_the_thiet_ke) chạy trên đúng mã chuỗi ⇒ tên của
    # BIẾN THỂ — kịch bản trọn vòng bậc thang cho thấy đề cương nộp ghi «song song hai nhánh» cho stepped-wedge.
    bt = BTTK.tra(getattr(n, "meta", None))  # nguồn tối thiểu (test, công cụ khác) có thể không mang meta
    if bt and n.thiet_ke in bt.get("ma_chuoi", ()):
        return str(bt["ten"])
    ten = _TEN_THIET_KE.get(n.thiet_ke, "")
    if la_thu_nghiem_cum(n):  # ngẫu nhiên hoá theo CỤM — «song song hai nhánh» trơn đọc như ngẫu nhiên từng người
        ten = "thử nghiệm lâm sàng ngẫu nhiên có đối chứng theo cụm, song song hai nhánh"
    if n.thiet_ke == "cross_sectional" and SK.co_muc_tieu_phan_tich(n.g1.get("objectives")):
        ten = "nghiên cứu cắt ngang mô tả có phân tích"
    return ten


_CHUAN = {
    "rct": ("SPIRIT 2025", "CONSORT 2025"), "cohort": ("STROBE", "STROBE"), "case_control": ("STROBE", "STROBE"),
    "cross_sectional": ("STROBE", "STROBE"), "diagnostic": ("STARD 2015", "STARD 2015"),
    "prediction": ("TRIPOD+AI", "TRIPOD+AI"), "sr_ma": ("PRISMA-P 2015", "PRISMA 2020"),
    "qualitative": ("SRQR", "COREQ"),
}
_VIET_TAT = {
    "KTC": "Khoảng tin cậy", "RR": "Tỷ số nguy cơ (risk ratio)", "OR": "Tỷ số chênh (odds ratio)",
    "HR": "Tỷ số rủi ro (hazard ratio)", "ITT": "Phân tích theo ý định điều trị (intention-to-treat)",
    "ICC": "Hệ số tương quan nội cụm (intraclass correlation coefficient)", "DE": "Hiệu ứng thiết kế (design effect)",
    "MI": "Gán đa trị (multiple imputation)", "MAR": "Thiếu ngẫu nhiên (missing at random)",
    "TB": "Trung bình", "ĐLC": "Độ lệch chuẩn", "KTPV": "Khoảng tứ phân vị",
    "SMS": "Tin nhắn văn bản (short message service)", "PPI": "Thuốc ức chế bơm proton (proton pump inhibitor)",
    "NSAID": "Thuốc chống viêm không steroid", "AUC": "Diện tích dưới đường cong ROC",
    "ROC": "Đường cong đặc tính hoạt động của bộ thu nhận", "ICER": "Tỷ số chi phí – hiệu quả gia tăng",
    "NMB": "Lợi ích ròng tính bằng tiền (net monetary benefit)", "CEAC": "Đường cong chấp nhận chi phí – hiệu quả",
    "WTP": "Ngưỡng sẵn lòng chi trả (willingness to pay)", "ĐTĐ": "Đái tháo đường", "HA": "Huyết áp",
    "SGLT2": "Đồng vận chuyển natri–glucose 2", "FIB-4": "Chỉ số xơ hoá gan FIB-4", "RIS": "Cỡ thông tin cần thiết",
    "TSA": "Phân tích tuần tự thử nghiệm (trial sequential analysis)",
    "RCT": "Thử nghiệm lâm sàng ngẫu nhiên có đối chứng (randomised controlled trial)",
    "SR/MA": "Tổng quan hệ thống/phân tích gộp", "DAG": "Đồ thị nhân quả có hướng không chu trình",
    "VIF": "Hệ số phóng đại phương sai", "SD": "Độ lệch chuẩn", "IQR": "Khoảng tứ phân vị",
    "CRF": "Phiếu thu thập số liệu (case report form)", "TIDieR": "Hướng dẫn mô tả can thiệp TIDieR",
    # 17/11/2026 (phản biện máy, BTM): từ viết tắt dùng trong văn bản mà danh mục thiếu
    "UACR": "Tỷ số albumin/creatinin niệu (urine albumin-to-creatinine ratio)",
    "eGFR": "Mức lọc cầu thận ước tính (estimated glomerular filtration rate)", "BTM": "Bệnh thận mạn",
    "BHYT": "Bảo hiểm y tế", "HIS": "Hệ thống thông tin bệnh viện (hospital information system)",
    "PR": "Tỷ số tỷ lệ hiện mắc (prevalence ratio)", "ACEi": "Thuốc ức chế men chuyển angiotensin",
    "ARB": "Thuốc chẹn thụ thể angiotensin II", "RAASi": "Thuốc ức chế hệ renin–angiotensin–aldosteron",
    "KDIGO": "Tổ chức Cải thiện kết cục toàn cầu về bệnh thận (Kidney Disease: Improving Global Outcomes)",
    "ADA": "Hiệp hội Đái tháo đường Hoa Kỳ (American Diabetes Association)",
    "EPV": "Số biến cố trên mỗi tham số (events per variable)", "BMI": "Chỉ số khối cơ thể (body mass index)",
    "HbA1c": "Huyết sắc tố gắn glucose (glycated haemoglobin)",
    # 21/11/2026 (phản biện máy C1a + chốt K11 chiều ngược): tên chuẩn báo cáo/thẩm định dùng trong văn bản phải có
    # trong danh mục — bộ sinh trích STROBE/CONSORT/PRISMA… ở mục thiết kế mà danh mục bỏ sót.
    "AGReMA": "Hướng dẫn báo cáo phân tích trung gian (A Guideline for Reporting Mediation Analyses)",
    "AGREE": "Công cụ thẩm định hướng dẫn thực hành lâm sàng (Appraisal of Guidelines for Research and Evaluation)",
    "AMSTAR": "Công cụ đánh giá chất lượng tổng quan hệ thống (A MeaSurement Tool to Assess systematic Reviews)",
    "CARE": "Hướng dẫn báo cáo ca lâm sàng (CAse REport guidelines)",
    "CHEERS": "Chuẩn báo cáo đánh giá kinh tế y tế (Consolidated Health Economic Evaluation Reporting Standards)",
    "CONSORT": "Hướng dẫn báo cáo thử nghiệm ngẫu nhiên có đối chứng (Consolidated Standards of Reporting Trials)",
    "COREQ": "Tiêu chí hợp nhất báo cáo nghiên cứu định tính (Consolidated Criteria for Reporting Qualitative "
             "Research)",
    "COSMIN": "Hướng dẫn chọn lựa công cụ đo lường sức khỏe dựa trên đồng thuận (COnsensus-based Standards for the "
              "selection of health Measurement INstruments)",
    "CROSS": "Bảng kiểm báo cáo nghiên cứu khảo sát (Consensus-Based Checklist for Reporting of Survey Studies)",
    "GRADE": "Hệ thống phân hạng chất lượng chứng cứ và độ mạnh khuyến cáo (Grading of Recommendations, Assessment, "
             "Development and Evaluations)",
    "GRIPP2": "Hướng dẫn báo cáo sự tham gia của người bệnh và công chúng (Guidance for Reporting Involvement of "
              "Patients and the Public, phiên bản 2)",
    "MOOSE": "Hướng dẫn báo cáo phân tích gộp nghiên cứu quan sát (Meta-analysis Of Observational Studies in "
             "Epidemiology)",
    "PRISMA": "Hướng dẫn báo cáo tổng quan hệ thống và phân tích gộp (Preferred Reporting Items for Systematic "
              "Reviews and Meta-Analyses)",
    "PRISMA-P": "Hướng dẫn báo cáo đề cương tổng quan hệ thống (PRISMA for systematic review Protocols)",
    "PROBAST": "Công cụ đánh giá nguy cơ sai lệch của nghiên cứu mô hình dự báo (Prediction model Risk Of Bias "
               "ASsessment Tool)",
    "QUADAS": "Công cụ đánh giá chất lượng nghiên cứu độ chính xác chẩn đoán (Quality Assessment of Diagnostic "
              "Accuracy Studies)",
    "RECORD": "Hướng dẫn báo cáo nghiên cứu dùng dữ liệu y tế thu thập thường quy (REporting of studies Conducted "
              "using Observational Routinely-collected health Data)",
    "ROBINS-I": "Công cụ đánh giá nguy cơ sai lệch của nghiên cứu can thiệp không ngẫu nhiên (Risk Of Bias In "
                "Non-randomised Studies of Interventions)",
    "SPIRIT": "Hướng dẫn soạn đề cương thử nghiệm lâm sàng (Standard Protocol Items: Recommendations for "
              "Interventional Trials)",
    "SQUIRE": "Hướng dẫn báo cáo cải tiến chất lượng (Standards for QUality Improvement Reporting Excellence)",
    "SRQR": "Chuẩn báo cáo nghiên cứu định tính (Standards for Reporting Qualitative Research)",
    "STARD": "Hướng dẫn báo cáo nghiên cứu độ chính xác chẩn đoán (Standards for Reporting of Diagnostic Accuracy "
             "Studies)",
    "STROBE": "Hướng dẫn báo cáo nghiên cứu quan sát (Strengthening the Reporting of Observational Studies in "
              "Epidemiology)",
    "TRIPOD": "Hướng dẫn báo cáo mô hình dự báo đa biến (Transparent Reporting of a multivariable prediction model "
              "for Individual Prognosis Or Diagnosis)",
}


def _hh():
    import hon_hop  # noqa: PLC0415 — thiết kế hỗn hợp (17/11/2026)

    return hon_hop


def _danh_sach(x: Any) -> List[str]:
    if isinstance(x, (list, tuple)):
        return [lam_sach(v) for v in x if _co(v)]
    s = lam_sach(x)
    if not s:
        return []
    return [p.strip() for p in re.split(r"\s*;\s*", s) if p.strip()]


def _muc_tieu(n: Nguon) -> List[str]:
    ds = n.g1.get("objectives") or n.s("objectives", "specific") or []
    ds = [_cau(v) for v in (ds if isinstance(ds, list) else [ds]) if _co(v)]
    return ds or [_cau(n.s("objectives", "general"))]


def chuong_dat_van_de(n: Nguon) -> List[str]:
    td = n.td
    van_de = _cau(td.thay(str(n.g1.get("background_problem") or n.s("rationale", "problem") or "")))
    khoang = _cau(td.thay(str(n.g1.get("knowledge_gap") or n.s("rationale", "evidence_gap") or "")))
    dong = ["# 1. ĐẶT VẤN ĐỀ", ""]
    dong_thuan = _cau(td.thay(str(n.s("literature", "consensus") or "")))
    for d in (van_de, dong_thuan, khoang):
        if d:
            dong += [d, ""]
    # 22/11/2026 (STARD 2015 mục 3 — bối cảnh lâm sàng gồm mục đích sử dụng và vai trò của xét nghiệm đánh giá): đề tài
    # chẩn đoán có lời khai của PI (`index_test_role`) ⇒ đặt vấn đề nêu vai trò dự kiến; báo cáo tổng hợp nghiệm thu lấy
    # đặt vấn đề từ đây nên trước đó thiếu mục 3 dù bản thảo G7 đã có
    vai_tro = _thuong(td.thay(str(n.meta.get("index_test_role") or ""))) if n.thiet_ke == "diagnostic" else ""
    if _co(vai_tro):
        dong += [f"Vai trò dự kiến của xét nghiệm đánh giá trong lộ trình chẩn đoán: {vai_tro}.", ""]
    # 22/11/2026 (SPIRIT 2025 mục 9a — lợi ích VÀ tác hại của can thiệp): cân nhắc lợi ích–nguy cơ chủ nhiệm chốt ở G1
    if n.thiet_ke == "rct":
        br = n.g1.get("benefit_risk_rationale")
        dong += [f"Cân nhắc lợi ích – nguy cơ của can thiệp: {_thuong(td.thay(str(br))) if _co(br) else CHAM}.", ""]
    # 22/11/2026 (TRIPOD+AI 2024 mục 3b, 3c): mục đích sử dụng mô hình và người dùng; bất bình đẳng sức khoẻ đã biết
    if n.thiet_ke == "prediction":
        for nhan, k in (("Mục đích sử dụng mô hình trong lộ trình chăm sóc và người dùng dự kiến",
                         "model_intended_use"),
                        ("Bất bình đẳng sức khoẻ đã biết giữa các nhóm dân số", "health_inequalities")):
            v = _khai(n, k)
            dong += [f"{nhan}: {_thuong(td.thay(str(v))) if _co(v) else CHAM}.", ""]
    ten = lam_sach(n.meta.get("title") or n.s("title"))
    dong += [f"Xuất phát từ thực tế trên, chúng tôi tiến hành đề tài «{ten}» với các mục tiêu sau:", ""]
    dong += [f"{i}. {m}" for i, m in enumerate(_muc_tieu(n), 1)] + [""]
    return dong


def chuong_muc_tieu(n: Nguon) -> List[str]:
    dong = ["# 2. MỤC TIÊU NGHIÊN CỨU", "", "## 2.1. Mục tiêu", ""]
    chung = _cau(n.g1.get("aim") or n.s("objectives", "general"))
    cu_the = _muc_tieu(n)
    if chung and len(cu_the) > 1:
        dong += [f"**Mục tiêu chung:** {chung}", "", "**Mục tiêu cụ thể:**", ""]
    dong += [f"{i}. {m}" for i, m in enumerate(cu_the, 1)] + [""]
    # 22/11/2026 (SPIRIT 2025 mục 10 — mục tiêu về lợi ích VÀ tác hại): thử nghiệm có định nghĩa tổn hại ở kế hoạch phân
    # tích đã khoá (SAP §15) ⇒ nêu mục tiêu mô tả tác hại (cùng câu bản thảo G7 dùng); SAP chưa định nghĩa ⇒ không nói
    if n.thiet_ke == "rct" and co_dinh_nghia_ton_hai(n):
        don_vi = "điều kiện can thiệp" if ma_bien_the(n) in ("crossover", "n_of_1") else "nhóm"
        dong += [f"Bên cạnh mục tiêu trên, nghiên cứu mô tả tác hại (biến cố bất lợi) ở từng {don_vi} theo định nghĩa "
                 "định trước trong kế hoạch phân tích thống kê.", ""]
    dong += _cau_gioi(n, "muc_tieu")
    cau_hoi = _cau(n.g1.get("research_question") or n.s("question", "text"))
    if cau_hoi:
        dong += ["## 2.2. Câu hỏi nghiên cứu", "", cau_hoi, ""]
        # 11/12/2026 (PRISMA-ScR mục 4): khung câu hỏi riêng của biến thể (PCC của tổng quan phạm vi) đứng cạnh câu hỏi
        dong += [x for d in dong_muc_bien_the(n, "muc_tai_cau_hoi", gach_dau=False) for x in (d, "")]
    h0, h1 = _cau(n.g0.get("hypothesis_h0")), _cau(n.g0.get("hypothesis_h1"))
    gt = str(n.g3.get("hypothesis_type") or n.g3cp.get("hypothesis_type") or "")
    dong += ["## 2.3. Giả thuyết nghiên cứu", ""]
    import pls_sem as PLS  # noqa: PLC0415

    # 23/11/2026: cắt ngang PHÂN TÍCH bằng PLS-SEM (G1 chốt mô hình lý thuyết, G0 khai H0/H1 cho hệ số đường dẫn) có
    # giả thuyết định trước (STROBE mục 3) — không phải nghiên cứu mô tả.
    # 01/12/2026 (ma trận 8 nguyên tắc, TN-TL-09): mở rộng cho MỌI cắt ngang phân tích — G0 đã chốt H1 và G3 tính cỡ
    # mẫu cho kiểm định (không «descriptive») thì in H0/H1; trước đây chỉ PLS-SEM được in, cắt ngang so sánh hai nhóm
    # bị ghi «không kiểm định giả thuyết», trái với chính G0/G3 của đề tài.
    pls_gt = n.thiet_ke == "cross_sectional" and PLS.khoi_g1(n.meta) and h1 and not gt.startswith("descriptive")
    phan_tich_gt = pls_gt or (n.thiet_ke == "cross_sectional" and h1 and not gt.startswith("descriptive"))
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    # 11/12/2026 (YC-06, tổng quan phạm vi): biến thể KHÔNG có cỡ mẫu thì không có «độ chính xác định trước» — câu mặc
    # định của nghiên cứu mô tả nói sai về chính thiết kế
    if gt.startswith("descriptive") and ma_bien_the(n) and BTTK.ly_do_khong_co_mau(n.meta):
        dong += [f"Đây là {BTTK.BIEN_THE[ma_bien_the(n)]['ten']}, mô tả, không kiểm định giả thuyết thống kê và không "
                 "tính cỡ mẫu nên không đặt độ chính xác định trước cho ước lượng nào; mục tiêu là lập bản đồ chứng cứ "
                 "theo câu hỏi ở mục 2.2.", ""]
    elif gt.startswith("descriptive") and ma_bien_the(n) and BTTK.BIEN_THE[ma_bien_the(n)].get("cau_gia_thuyet"):
        # 15/12/2026: thí điểm/khả thi là thử nghiệm ngẫu nhiên, không phải «nghiên cứu mô tả»
        dong += [f"Đây là {BTTK.BIEN_THE[ma_bien_the(n)]['cau_gia_thuyet']}.", ""]
    elif (n.thiet_ke in ("cross_sectional", "qualitative") and not phan_tich_gt) or gt.startswith("descriptive"):
        dong += ["Đây là nghiên cứu " + ("định tính" if n.thiet_ke == "qualitative" else "mô tả") +
                 ", không kiểm định giả thuyết thống kê; mục tiêu là "
                 + ("tìm hiểu sâu hiện tượng nghiên cứu." if n.thiet_ke == "qualitative" else
                    "ước lượng chỉ số nghiên cứu với độ chính xác định trước."), ""]
    elif h1:
        dong += [f"- Giả thuyết không (H0): {h0}" if h0 else "", f"- Giả thuyết đối (H1): {h1}", ""]
    else:
        dong += [CHAM, ""]
    return [d for d in dong if d is not None]


_LOAI_BAI = (("sr_ma", "Tổng quan hệ thống/phân tích gộp"), ("guideline", "Hướng dẫn thực hành"),
             ("rct", "Thử nghiệm ngẫu nhiên"), ("observational", "Nghiên cứu quan sát"))


# Dấu hiệu MẠNH của văn bản hướng dẫn/đồng thuận ở tiêu đề (17/11/2026, đề cương BTM): ADA «Standards of Care» nằm ở
# nhánh tổng quan của G0 (PubMed gắn «Review») mà vẫn là hướng dẫn; ngược lại một nghiên cứu quan sát «… according to
# … guidelines …» KHÔNG phải hướng dẫn — chỉ nhắc chữ «guideline» không đủ.
_HUONG_DAN_MANH = re.compile(r"standards of (?:medical )?care|clinical practice guideline|\bguidelines? (?:for|on)\b|"
                             r"recommendations? (?:for|on)\b", re.I)
# 17/11/2026 (kiểm nội dung trích dẫn bằng Claude API): báo cáo hội nghị/đồng thuận — «KDIGO Summit Recommendations
# on …» (PubMed: Journal Article) — từng bị xếp «Hướng dẫn thực hành». Có khuyến nghị nhưng không phải hướng dẫn chính
# thức ⇒ loại riêng, vẫn vào bảng 3.1. Xét TRƯỚC `_HUONG_DAN_MANH` («recommendations on» nằm trong tiêu đề summit).
_DONG_THUAN = re.compile(r"consensus (?:statement|report|recommendations?)|position statement|"
                         r"\bsummit (?:recommendations?|report)|controversies conference", re.I)
LOAI_DONG_THUAN = "Đồng thuận chuyên môn/báo cáo hội nghị"
# Nghiên cứu ĐO sự tuân thủ hướng dẫn («Concordance With … Guidelines for …», «adherence to guidelines») không phải
# hướng dẫn — từng lọt vào suất «hướng dẫn» của bảng 3.1 khi bản summit chuyển sang loại đồng thuận (17/11/2026).
_DO_TUAN_THU = re.compile(r"\b(?:concordance|adherence|compliance|uptake|guideline-directed|according to|"
                          r"in line with)\b", re.I)


#: thiết kế quan sát tiêu đề tự khai: sau dấu «:»/«.» (phụ đề) hoặc ở đầu tiêu đề
_QUAN_SAT_TU_KHAI = re.compile(
    r"(?:[:.]\s*|^\s*)(?:an?\s+)?(?:(?:prospective|retrospective|multicent(?:er|re)|population-based|nationwide|"
    r"serial|hospital-based|community-based|longitudinal)\s+)*(?:cross-sectional|cohort|case-control|observational)"
    r"\s+(?:study|analysis|survey)\b", re.I)


#: 24/12/2026: tiêu đề chứa chữ «randomised/trial» mà không phải thử nghiệm ngẫu nhiên
_KHONG_NGAU_NHIEN = re.compile(r"\bnon-?\s?randomi[sz]ed|mendelian randomi[sz]ation|"
                               r"(?:target|hypothetical) trial emulation|"
                               r"emulat\w+ (?:an? |the )?(?:\w+ )?target trial", re.I)
_BAI_DE_CUONG = re.compile(r"\b(?:study|trial|review) protocol\b|\bprotocol (?:for|of) (?:an? |the )|"
                           r"\bdesign and rationale\b|\brationale and design\b|\bstatistical analysis plan for\b|"
                           # 25/12/2026: «… Study Design of the TAMIS T…», «Design of the … Trial»
                           r"\b(?:study|trial) design of (?:an? |the )|"
                           r"(?:^|[:.]\s*)(?:rationale,? )?(?:and )?design of (?:an? |the )[^:.]{0,80}"
                           r"\b(?:trial|study)\b", re.I)
LOAI_DE_CUONG = "Đề cương nghiên cứu (chưa có kết quả)"


def la_bai_de_cuong(tieu_de: Any) -> bool:
    """Tên bài tự nói là đề cương, kế hoạch phân tích hoặc mô tả thiết kế: chưa có kết quả để làm bằng chứng."""
    return bool(_BAI_DE_CUONG.search(str(tieu_de or "")))


def la_quan_sat_tu_khai(tieu_de: Any) -> bool:
    """Tên bài tự khai thiết kế quan sát hoặc không ngẫu nhiên. PubMed gắn «Randomized Controlled Trial» cả cho phân
    tích thứ cấp và số liệu nền của thử nghiệm, nên nhãn đó không đủ để gọi bài «… : a cohort study» là thử nghiệm."""
    t = str(tieu_de or "")
    return bool(_QUAN_SAT_TU_KHAI.search(t) or _KHONG_NGAU_NHIEN.search(t))


#: tên bài tự nói là tài liệu phương pháp hoặc chuẩn báo cáo. Không dò tên viết tắt của chuẩn (TARGET, CARE, RECORD…)
#: vì nhiều thử nghiệm lâm sàng cũng mang các tên ấy
_TIEU_DE_PHUONG_PHAP = re.compile(
    r"statistical analysis plans\b|\bsample sizes?\b|\bstatistical power\b|\bpower calculations?\b|"
    r"risk[- ]of[- ]bias\b[^:]{0,60}\btool\b|\btool\b[^:]{0,60}\brisk[- ]of[- ]bias\b|critical appraisal tool|"
    r"\breporting (?:guidelines?|standards?|checklists?|items)\b|"
    r"\bguid(?:elines?|ance) (?:for|on) (?:the )?reporting\b|"
    r"explanation and elaboration", re.I)
GHI_CHU_LOAI_NGHIEN_CUU = ("*Ghi chú: cột “Loại nghiên cứu” ghi theo phân loại xuất bản của PubMed hoặc theo tên bài, "
                           "chưa đối chiếu với toàn văn.*")


def la_tai_lieu_phuong_phap(n: Any, pmid: Any) -> bool:
    """Tài liệu PHƯƠNG PHÁP hoặc chuẩn báo cáo, không phải bằng chứng của chủ đề (24/12/2026): PMID hệ dẫn trong các
    mô-đun phương pháp, hoặc tên bài tự nói. Các bài này đứng ở mục cỡ mẫu và phương pháp, không vào bảng bằng chứng."""
    p = str(pmid)
    return p in _pmid_phuong_phap_hoc() or bool(
        _TIEU_DE_PHUONG_PHAP.search(str((n.td.md.get(p) or {}).get("title") or "")))


_TU_TONG_HOP = re.compile(r"review|meta-?\s?(?:analy|regress)|metaanaly|pooled|synthes|overview|umbrella|tổng quan|"
                          r"phân tích gộp|evidence|update", re.I)


def _loai_bai(n: Nguon, pmid: str) -> str:
    """Loại tài liệu: dấu hiệu hướng dẫn MẠNH ở tiêu đề trước, rồi nhánh tìm của G0 (lọc publication type của PubMed);
    ngoài các nhánh ⇒ suy từ tiêu đề."""
    tieu_de = str((n.td.md.get(pmid) or {}).get("title") or "")
    if _BAI_DE_CUONG.search(tieu_de):
        return LOAI_DE_CUONG
    if _DONG_THUAN.search(tieu_de):
        return LOAI_DONG_THUAN
    if _HUONG_DAN_MANH.search(tieu_de) and not _DO_TUAN_THU.search(tieu_de):
        return _LOAI_BAI[1][1]
    # 22/11/2026 (SANRA mục 5 — lập luận theo mức bằng chứng): tiêu đề TỰ KHAI thiết kế quan sát («…: a cross-sectional
    # study», «A prospective cohort study of…», «…: A Cross-sectional Analysis from the … Trial») thắng nhánh tìm của
    # G0. Đo trên giả lập cắt ngang: phân tích số liệu nền của một thử nghiệm (PubMed gắn «Randomized Controlled Trial»)
    # từng bị bảng 3.1 ghi «Thử nghiệm ngẫu nhiên» — sai mức bằng chứng của chính bài được dẫn.
    if _QUAN_SAT_TU_KHAI.search(tieu_de):
        return _LOAI_BAI[3][1]
    if _KHONG_NGAU_NHIEN.search(tieu_de) and not re.search(r"systematic review|meta-analys|umbrella review", tieu_de,
                                                           re.I):
        return _LOAI_BAI[3][1]
    for k, nhan in _LOAI_BAI:
        if any(isinstance(x, dict) and str(x.get("pmid")) == pmid for x in n.g0raw.get(k) or []):
            # 30/12/2026: PubMed gắn «Meta-Analysis» cho phân tích gộp hậu nghiệm vài thử nghiệm của một thuốc ⇒ tên bài
            # không nói tổng hợp bằng chứng thì không xếp vào bảng tổng quan hệ thống
            if nhan == _LOAI_BAI[0][1] and tieu_de and not _TU_TONG_HOP.search(tieu_de):
                return "Nghiên cứu khác"
            return nhan
    t = str((n.td.md.get(pmid) or {}).get("title") or "").lower()
    if re.search(r"systematic review|meta-analys|umbrella review", t):
        return _LOAI_BAI[0][1]
    if _HUONG_DAN_MANH.search(t) and not _DO_TUAN_THU.search(t):
        return _LOAI_BAI[1][1]
    if re.search(r"randomi[sz]ed|randomi[sz]ation|\btrial\b", t):
        return _LOAI_BAI[2][1]
    if re.search(r"cohort|case-control|cross-sectional|observational", t):
        return _LOAI_BAI[3][1]
    return "Nghiên cứu khác"


def tai_lieu_bang_31(n: Any, loai_nhan: Sequence[str]) -> List[str]:
    """Ứng viên bảng 3.1: đúng loại tài liệu, TRỪ tài liệu chuẩn/phương pháp (SPIRIT 2025, CONSORT, Piaggio…)
    — 17/11/2026 (phản biện máy, 6/16 đề tài): chúng không phải bằng chứng của chủ đề mà từng chiếm suất «hướng dẫn»."""
    return [p for p in n.ung_vien if _loai_bai(n, p) in loai_nhan and not la_tai_lieu_phuong_phap(n, p)]


def _tac_gia_to_chuc(tieu_de: str) -> str:
    """Tác giả TỔ CHỨC khi metadata PubMed không có tác giả cá nhân (17/11/2026 — bảng 3.1 từng ghi «Tác giả và cộng
    sự» cho ADA/KDIGO): suy từ tiêu đề; không suy được ⇒ «Nhóm tác giả»."""
    if re.search(r"standards of (?:medical )?care in diabetes", tieu_de, re.I):
        return "Hiệp hội Đái tháo đường Hoa Kỳ (ADA)"
    m = re.match(r"\s*([A-Z]{3,}(?:/[A-Z]{2,})?)\b", tieu_de)
    return m.group(1) if m else "Nhóm tác giả"


def _ngay_vn(x: Any) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(x or ""))
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def _o_bang(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).replace("|", "/").strip()


def _phieu_ictrp(n: Nguon) -> List[Tuple[str, str]]:
    """Lượt tra của phiếu tra WHO ICTRP mới nhất trong hồ sơ G0 (`G0_TRA_ICTRP_<ngày>.md`, bảng «| # | Trường tra |
    Trạng thái tuyển | Kết quả |»): [(trường tra, kết quả)]. Vắng phiếu ⇒ rỗng."""
    tep = sorted(n.out.glob("G0_TRA_ICTRP_*.md"))
    if not tep:
        return []
    try:
        van = tep[-1].read_text(encoding="utf-8")
    except OSError:
        return []
    ra = []
    for d in van.splitlines():
        m = re.match(r"^\|\s*\d+\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", d)
        if m:
            ra.append((m.group(1).replace("`", ""), m.group(3)))
    return ra


def _cach_tim_nguon(cach: str) -> Tuple[str, str]:
    """(nguồn, câu tìm) của một dòng «cách tìm» do agent G0-T3 ghi (PRISMA-S): nhánh không lọc thiết kế của chiến
    lược chính ⇒ nêu đúng như vậy, không chép lại câu tìm; dòng khác ⇒ bỏ tên tệp/giao diện máy và mã cổng (K4) khỏi
    lời ghi, giữ nguyên câu tìm."""
    s = re.sub(r"\s*\([^()]*(?:\.json|E-utilities|esearch|→)[^()]*\)", "", cach)
    s = re.sub(r"\s*[—–-]\s*ngày\s+(?:19|20)\d{2}-\d{2}-\d{2}|,?\s*tra\s+(?:19|20)\d{2}-\d{2}-\d{2}", "", s)
    nguon = next((x for x in ("PubMed", "Europe PMC", "Crossref", "Scopus", "Embase", "Cochrane", "OpenAlex",
                              "Google Scholar") if x.lower() in s.lower()), "Tra bổ sung")
    if re.search(r"không lọc thiết kế", s, re.I):
        return f"{nguon} (tra bổ sung)", "Cùng câu tìm ở hàng PubMed, không thêm bộ lọc loại xuất bản"
    s = re.sub(r"truy vấn G0", "chiến lược tìm chính", s)
    s = re.sub(r"\bG\d{1,2}(?:-T\d)?\b", "bước xác định câu hỏi", s)
    return f"{nguon} (tra bổ sung)", _o_bang(s)


def hang_tim_kiem(n: Nguon) -> List[str]:
    """Hàng bảng «Nguồn và chiến lược tìm kiếm tài liệu» — SANRA mục 3 đối chiếu PRISMA-S mục 1 (nguồn), 8 (câu tìm
    đầy đủ), 13 (ngày tìm) (22/11/2026). Mọi ô lấy từ dữ kiện G0 đã chạy: nền PubMed (`G0_pubmed_raw.json →
    search_provenance`), nguồn bổ sung của tổng hợp G0-T3 (`cach_tim`), tra ClinicalTrials.gov (`G0_checkpoint →
    registry_check`) và WHO ICTRP (phiếu tra `G0_TRA_ICTRP_*.md` hoặc ngày tra
    `gate_params.G0.registry_manual_checked`). Nguồn chưa có dữ kiện thì không có hàng — không bịa câu tìm hay ngày."""
    import g0_tong_hop as GTH  # noqa: PLC0415

    prov = n.g0raw.get("search_provenance") or {}
    ra: List[str] = []
    if _co(prov.get("truy_van_goc")):
        dem = n.g0raw.get("true_counts") or {}
        kq = "; ".join(f"{_n(int(dem[k]))} {nhan.lower()}" for k, nhan in _LOAI_BAI
                       if isinstance(dem.get(k), (int, float)) and int(dem[k]) > 0)
        loc = "" if not (prov.get("nhanh") or {}) else " Mỗi nhánh thêm bộ lọc loại xuất bản của PubMed."
        ra.append(f"| {_o_bang(prov.get('co_so_du_lieu') or 'PubMed')} | `{_o_bang(prov['truy_van_goc'])}`{loc} | "
                  f"{_ngay_vn(prov.get('ngay_tra')) or CHAM} | {kq or 'theo các nhánh lọc'} |")
    th, _loi = GTH.doc(n.out, GTH.TEP_TONG_HOP, n.study)
    cach: Dict[str, int] = {}
    for x in ((th or {}).get("nguon_bo_sung") or []) if isinstance(th, dict) else []:
        if isinstance(x, dict) and _co(x.get("cach_tim")):
            k = _o_bang(x["cach_tim"])
            cach[k] = cach.get(k, 0) + 1
    # 31/12/2026 (người chấm mới, điểm 40): bài đã sàng mà loại của nhánh không lọc nằm ở khoá riêng ⇒ bảng chỉ in số
    # giữ lại (82) trong khi câu tổng ghi 280 bài được sàng lọc. In cả hai số thì người đọc cộng khớp được.
    loai = {str(x.get("pmid") or "").strip() for x in ((th or {}).get("sang_loc_khong_loc") or [])
            if isinstance(x, dict)} - {""} if isinstance(th, dict) else set()
    khong_loc = [k for k in cach if re.search(r"không lọc thiết kế", k, re.I)]
    for k, so in cach.items():
        ngay = re.search(r"(?:19|20)\d{2}-\d{2}-\d{2}", k)
        nguon, cau = _cach_tim_nguon(k)
        da_sang = f"{_n(so + len(loai))} bài được sàng lọc thêm, " if loai and khong_loc == [k] else ""
        ra.append(f"| {nguon} | {cau} | {_ngay_vn(ngay.group(0)) if ngay else CHAM} | "
                  f"{da_sang}{_n(so)} bài được giữ lại |")
    rc = (n.cps.get("G0") or {}).get("registry_check") or {}
    if rc.get("checked") and isinstance(rc.get("n_trials"), int):
        import trial_registry as TR  # noqa: PLC0415 — sổ đăng ký nhận câu đã bỏ thẻ trường của PubMed (PRISMA-S 8)

        gui = rc.get("query_gui_ctgov") or TR.truy_van_ctgov(str(rc.get("query") or ""))
        gui = re.sub(r"\s+\)", ")", str(gui))
        cau = f"`{_o_bang(gui)}`" if _co(gui) else "cùng chiến lược tìm của PubMed"
        ra.append(f"| {_o_bang(rc.get('registry') or 'ClinicalTrials.gov')} | {cau} | "
                  f"{_ngay_vn(rc.get('checked_at')) or CHAM} | {_n(rc['n_trials'])} hồ sơ đăng ký, "
                  f"{_n(rc.get('n_active') or 0)} đang hoặc sắp tuyển |")
    tay = (n.g0.get("registry_manual_checked") or {}) if isinstance(n.g0.get("registry_manual_checked"), dict) else {}
    phieu = _phieu_ictrp(n)
    if phieu or _co(tay.get("ictrp")):
        cau = "; ".join(f"{_o_bang(t)} ({_o_bang(k)})" for t, k in phieu) or "tra trên cổng ICTRP theo khái niệm chính"
        kq = _o_bang(tay.get("ictrp_ket_qua") or n.g0.get("registry_overlap_assessment") or "")
        ra.append(f"| WHO ICTRP | {cau} | {_ngay_vn(tay.get('ictrp')) or CHAM} | {kq or CHAM} |")
    return ra


def cau_bang_chung_g0(n: Nguon) -> List[str]:
    """Câu bằng chứng dựng từ tổng hợp G0-T3 (`G0_TONG_HOP_BANG_CHUNG_<mã>.json`) cho SANRA mục 5–6 (22/11/2026):
    (1) mức liên quan của bằng chứng đã sàng — số bài liên quan trực tiếp/gián tiếp với câu hỏi; (2) đoạn tóm lược của
    G0-T3 (`tong_hop`), chỉ giữ CÂU có dẫn PMID mà MỌI PMID trong câu đã qua kiểm chứng A12 (đổi thành số [k]) — câu dẫn
    PMID chưa kiểm chứng bị bỏ cả câu, không để lại số liệu mất nguồn. Vắng tệp ⇒ rỗng."""
    import g0_tong_hop as GTH  # noqa: PLC0415

    if getattr(n, "out", None) is None:  # nguồn dựng tay (kiểm thử bảng) không có thư mục đề tài
        return []
    th, _loi = GTH.doc(n.out, GTH.TEP_TONG_HOP, n.study)
    if not isinstance(th, dict):
        return []
    ra: List[str] = []
    muc: Dict[str, str] = {}
    lan_dau = 0  # số bài của lần tìm chính; phần còn lại thuộc các lần tra bổ sung ghi ở bảng nguồn
    for khoa in ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc"):
        for x in th.get(khoa) or []:
            if isinstance(x, dict) and x.get("lien_quan") in GTH.LIEN_QUAN and str(x.get("pmid") or "").strip():
                muc.setdefault(str(x["pmid"]).strip(), x["lien_quan"])
        if khoa == "sang_loc":
            lan_dau = len(muc)
    tt, gt = (sum(1 for v in muc.values() if v == k) for k in ("truc_tiep", "gian_tiep"))
    if tt or gt:
        cach = str(th.get("cach_doc") or "").lower()  # in đúng cách đã đọc, không khai đã đọc tóm tắt khi chưa
        theo = (" theo tiêu đề và tóm tắt" if "tiêu đề và tóm tắt" in cach or "toàn văn" in cach else
                " theo tiêu đề, chưa đọc tóm tắt," if "tiêu đề" in cach else "")
        gom = (f" ({_n(lan_dau)} bài từ lần tìm chính, {_n(len(muc) - lan_dau)} bài từ lần tra bổ sung)"
               if 0 < lan_dau < len(muc) else "")
        ra += [f"Trong {_n(len(muc))} bài được sàng lọc{gom}{theo} ở bước xác định câu hỏi nghiên cứu, "
               f"{_n(tt)} bài liên quan trực tiếp và {_n(gt)} bài chỉ liên quan gián tiếp (khác quần thể, bối cảnh "
               "hoặc kết cục) với câu hỏi của đề tài; bằng chứng gián tiếp chỉ dùng để đối chiếu, không thay cho số "
               "liệu tại chỗ.", ""]
    giu = []
    for menh_de in re.split(r"(?<=\.)\s+(?=[A-ZĐÀ-Ỹ])", str(th.get("tong_hop") or "")):
        pm = re.findall(r"PMID:?\s*(\d{5,9})", menh_de)
        # câu chỉ kể mã số («Bài tiêu biểu: [20]; [16]; [3].») không nói bài thấy gì ⇒ không phải bằng chứng
        chu = re.findall(r"[^\W\d_]{2,}", re.sub(r"PMID:?\s*\d+", " ", menh_de))
        if pm and len(chu) >= 8 and all(p in n.td.cho_phep for p in pm):
            giu.append(n.td.thay(menh_de).strip())
    if giu:
        ra += [_cau(" ".join(giu)), ""]
    return ra


def chuong_tong_quan(n: Nguon, con_lai: Sequence[str] = ()) -> List[str]:
    """Tổng quan: chiến lược tìm kiếm (nguồn, ngày, truy vấn, số kết quả theo loại — PRISMA-S), các bằng chứng hiện có
    + bảng tài liệu chính (tổng quan hệ thống, hướng dẫn, thử nghiệm đã kiểm chứng), khoảng trống + đối chiếu sổ đăng
    ký thử nghiệm, khung lý thuyết. Mọi dữ kiện lấy từ G0/G1 đã chạy — không viết thêm điều nguồn không nói."""
    td = n.td
    dong = ["# 3. TỔNG QUAN TÀI LIỆU", ""]
    so = [0]
    so_bang = [0]

    def muc(ten: str) -> None:
        so[0] += 1
        dong.extend([f"## 3.{so[0]}. {ten}", ""])

    def bang() -> str:
        so_bang[0] += 1
        return f"3.{so_bang[0]}"

    prov = n.g0raw.get("search_provenance") or {}
    if _co(prov.get("truy_van_goc")):
        muc("Chiến lược tìm kiếm tài liệu")
        hang = hang_tim_kiem(n)
        # 22/11/2026: câu tìm đầy đủ nằm ở bảng nguồn tìm kiếm (PRISMA-S 8) — không chép lặp thành khối trích dẫn
        dong += [f"Tài liệu được tìm trên {lam_sach(prov.get('co_so_du_lieu')) or 'PubMed'} ngày "
                 f"{_ngay_vn(prov.get('ngay_tra')) or CHAM}" + (":" if not hang else " (câu tìm ở bảng dưới)."), ""]
        if not hang:
            dong += [f"> {str(prov.get('truy_van_goc')).strip()}", ""]
        dem = n.g0raw.get("true_counts") or {}
        phan = [f"{int(dem[k])} {nhan.lower()}" for k, nhan in _LOAI_BAI if isinstance(dem.get(k), (int, float))
                and int(dem[k]) > 0]
        if phan:
            khong = [nhan.lower() for k, nhan in _LOAI_BAI if dem.get(k) == 0]
            dong += [f"Kết quả gồm {', '.join(phan)}" + (f"; không có {', '.join(khong)} được PubMed đánh chỉ mục"
                                                         if khong else "") + ".", ""]
        if hang:
            sb = bang()
            dong += [f"Các nguồn đã tra, câu tìm và ngày tra được ghi ở Bảng {sb} để người đọc lặp lại được việc tìm "
                     "kiếm.", "", f"**Bảng {sb}. Nguồn và chiến lược tìm kiếm tài liệu**", "",
                     "| Nguồn | Câu tìm | Ngày tra | Kết quả |", "|---|---|---|---|"] + hang + [""]
        dong += ["Mọi tài liệu được trích dẫn trong đề cương đã được đối chiếu thông tin thư mục với PubMed và kiểm "
                 "tra tình trạng rút bài trước khi sử dụng.", ""]
    if _co(n.s("rationale", "local_context")):
        muc("Bối cảnh của vấn đề nghiên cứu")
        dong += [_cau(td.thay(str(n.s("rationale", "local_context")))), ""]
    muc("Các bằng chứng hiện có")
    for x in (n.g1.get("evidence_summary") or n.s("literature", "summary"), n.s("literature", "disagreements")):
        if _co(x):
            dong += [_cau(td.thay(str(x))), ""]
    dong += cau_bang_chung_g0(n) + _cau_gioi(n, "tong_quan")
    thu_tu = [_LOAI_BAI[0][1], _LOAI_BAI[1][1], LOAI_DONG_THUAN, _LOAI_BAI[2][1], _LOAI_BAI[3][1], "Nghiên cứu khác"]
    chinh = tai_lieu_bang_31(n, thu_tu[:4])
    chinh.sort(key=lambda p: (thu_tu.index(_loai_bai(n, p)),
                              -int(str((td.md.get(p) or {}).get("year") or "0")[:4] or 0)))
    if chinh:
        ten_loai = {_LOAI_BAI[0][1]: "tổng quan hệ thống", _LOAI_BAI[1][1]: "hướng dẫn",
                    LOAI_DONG_THUAN: "đồng thuận chuyên môn", _LOAI_BAI[2][1]: "thử nghiệm"}
        co = [ten_loai[x] for x in thu_tu[:4] if any(_loai_bai(n, p) == x for p in chinh)]
        tieu = ", ".join(co[:-1]) + (" và " if len(co) > 1 else "") + co[-1]
        dong += [f"**Bảng {bang()}. Các {tieu} chính liên quan đến đề tài**", "",
                 "| Tài liệu | Năm | Loại nghiên cứu | Tên bài (nguyên văn) |", "|---|---|---|---|"]
        tran = {_LOAI_BAI[0][1]: 5, _LOAI_BAI[1][1]: 3, LOAI_DONG_THUAN: 2, _LOAI_BAI[2][1]: 4}  # cân đối các loại
        dem_loai: Dict[str, int] = {}
        chon = []
        to_chuc_da_co: set = set()
        for p in chinh:
            lb = _loai_bai(n, p)
            m = td.md.get(p) or {}
            # 17/11/2026: mỗi tổ chức tác giả một dòng — ba chương ADA Standards từng chiếm cả ba suất «hướng dẫn», đẩy
            # KDIGO 2024 (hướng dẫn trung tâm của đề tài BTM) ra khỏi bảng
            to_chuc = "" if str(m.get("authors") or "").strip() else _tac_gia_to_chuc(str(m.get("title") or ""))
            if to_chuc and to_chuc != "Nhóm tác giả" and to_chuc in to_chuc_da_co:
                continue
            if dem_loai.get(lb, 0) < tran.get(lb, 0):
                if to_chuc:
                    to_chuc_da_co.add(to_chuc)
                dem_loai[lb] = dem_loai.get(lb, 0) + 1
                chon.append(p)
        for p in chon:
            m = td.md.get(p) or {}
            tg = str(m.get("authors") or "").split(",")[0].strip()
            k = td.so(p)
            ten_tg = f"{tg.split(' ')[0]} và cộng sự" if tg else _tac_gia_to_chuc(str(m.get("title") or ""))
            dong.append(f"| {ten_tg} [{k}] | {str(m.get('year') or '')[:4]} | {_loai_bai(n, p)} | "
                        f"{lam_sach(str(m.get('title') or '')).rstrip('.')} |")
        dong += ["", GHI_CHU_LOAI_NGHIEN_CUU, ""]
    # 20/11/2026 (bác sĩ: hoàn thiện tổng quan; phản biện BTM mục O13): câu cũ dồn mọi tài liệu còn lại vào một ngoặc
    # («… [15–36]») là khối trích dẫn gộp — không tài liệu nào đỡ một câu cụ thể, Hội đồng
    # coi là trích dẫn độn (K12 chặn). Máy không đọc bài nên không viết thay nhận định; mỗi tài liệu còn lại vì vậy đứng
    # MỘT dòng bảng kèm tên bài nguyên văn — người viết đề cương thay dần bằng câu có số liệu hoặc bỏ tài liệu đó.
    dong_con = []
    for p in con_lai:
        k = n.td.so(p)
        if not k:
            continue
        m = td.md.get(p) or {}
        tg = str(m.get("authors") or "").split(",")[0].strip()
        ten_tg = f"{tg.split(' ')[0]} và cộng sự" if tg else _tac_gia_to_chuc(str(m.get("title") or ""))
        dong_con.append(f"| {ten_tg} [{k}] | {str(m.get('year') or '')[:4]} | {_loai_bai(n, p)} | "
                        f"{lam_sach(str(m.get('title') or '')).rstrip('.')} |")
    if dong_con:
        sb = bang()
        dong += [f"Các tài liệu liên quan khác đã được rà soát khi xây dựng đề cương được liệt kê ở Bảng {sb}.",
                 "",
                 f"**Bảng {sb}. Các tài liệu liên quan khác đã được rà soát**", "",
                 "| Tài liệu | Năm | Loại nghiên cứu | Tên bài (nguyên văn) |", "|---|---|---|---|"] + dong_con + [""]
        if not chinh:
            dong += [GHI_CHU_LOAI_NGHIEN_CUU, ""]
    muc("Khoảng trống nghiên cứu và đóng góp của đề tài")
    moi = n.g0.get("novelty_justification")
    for x in ((moi,) if _co(moi) else (n.g1.get("knowledge_gap") or n.s("rationale", "evidence_gap"),)):
        if _co(x):
            dong += [_cau(td.thay(str(x))), ""]
    rc = (n.cps.get("G0") or {}).get("registry_check") or {}
    if rc.get("checked") and isinstance(rc.get("n_trials"), int):
        dong += [f"Tra cứu {rc.get('registry') or 'ClinicalTrials.gov'} ngày {_ngay_vn(rc.get('checked_at')) or CHAM} "
                 f"với cùng chiến lược ghi nhận {_n(rc['n_trials'])} hồ sơ đăng ký, trong đó "
                 f"{_n(rc.get('n_active') or 0)} nghiên cứu đang hoặc sắp tuyển người tham gia."
                 + (f" {_cau(n.g0.get('registry_overlap_assessment'))}" if _co(n.g0.get("registry_overlap_assessment"))
                    else ""), ""]
    ly_thuyet = n.s("theory", "framework") or n.s("theory", "not_applicable_rationale")
    # 16/12/2026 (SQUIRE 2.0 mục 5 — K17 chấm ở Tổng quan/Đặt vấn đề): mục biến thể khai `muc_tai_tong_quan` (khung lý
    # thuyết của sáng kiến cải tiến và lý do kỳ vọng can thiệp có hiệu quả) in ở đây, không ở 4.1
    bt_tq = [x for d in dong_muc_bien_the(n, "muc_tai_tong_quan", gach_dau=False) for x in (d, "")]
    if _co(ly_thuyet) or bt_tq:
        muc("Khung lý thuyết của nghiên cứu")
        dong += ([_cau(td.thay(str(ly_thuyet))), ""] if _co(ly_thuyet) else []) + bt_tq
    return dong


#: 22/11/2026 (COREQ 2007, SRQR 2014): ba tiểu mục của mục phương pháp định tính, mỗi tiểu mục mang tên đúng phần
#: đề cương mà chuẩn đặt mục đó (nhóm nghiên cứu/phản tư · chọn mẫu, tiếp cận, thu thập · xử lý và phân tích). Trước
#: đây mọi dòng nằm dưới một tiêu đề «Cấu phần định tính…» mà bộ đo theo mục không nhận là phần nào ⇒ đề tài hỗn hợp
#: có đủ dữ kiện vẫn thiếu ~30 mục COREQ/SRQR. (khoá cơ bản, nhãn) theo thứ tự in; khoá quy trình lấy ở
#: `hon_hop.KHOA_QUY_TRINH_DINH_TINH`.
_TIEU_MUC_DINH_TINH = (
    ("Người phỏng vấn và phản tư của nhóm nghiên cứu",
     ("interviewer", "participant_information", "researcher_reflexivity")),
    ("Chọn mẫu, tiếp cận và thu thập dữ liệu định tính",
     ("central_phenomenon", "qualitative_approach", "research_paradigm", "chon_mau", "co_mau_du_kien",
      "participant_approach", "non_participation", "interview_setting", "interview_guide_pilot",
      "data_collection_method", "repeat_interviews", "recording_field_notes", "saturation_criterion",
      "transcript_return")),
    ("Xử lý và phân tích dữ liệu định tính", ("phan_tich", "coding_process")),
)
_NHAN_CO_BAN_DINH_TINH = {"central_phenomenon": "Hiện tượng trung tâm", "qualitative_approach": "Cách tiếp cận",
                          "chon_mau": "Chọn người tham gia", "co_mau_du_kien": "Cỡ mẫu dự kiến",
                          "data_collection_method": "Phương pháp thu thập", "saturation_criterion": "Tiêu chí bão hoà",
                          "phan_tich": "Phân tích dữ liệu định tính"}
#: khoá cơ bản đề tài định tính in cả khi trống (ô «………» chủ nhiệm điền) — cấu phần hỗn hợp chỉ in khoá đã khai
_KHOA_DINH_TINH_LUON_IN = ("central_phenomenon", "qualitative_approach", "data_collection_method",
                           "saturation_criterion")


def khoi_quy_trinh_dinh_tinh(g: Dict[str, Any], so: str, cham: bool,
                             them_cuoi: Sequence[str] = ()) -> List[str]:
    """Ba tiểu mục «### <so>.k.» của mục phương pháp định tính từ khối khai `g` (`gate_params.G1` của đề tài định
    tính hoặc `mixed_methods.cau_phan_dinh_tinh` của đề tài hỗn hợp). `cham` ⇒ khoá chưa khai in ô «………» (đề tài định
    tính: chủ nhiệm điền trước khi nộp); không ⇒ bỏ dòng. `them_cuoi`: dòng nối vào tiểu mục phân tích (tích hợp)."""
    nhan = {**_NHAN_CO_BAN_DINH_TINH, **{k: nh for k, nh, _v, _c in _hh().KHOA_QUY_TRINH_DINH_TINH}}
    ra: List[str] = []
    for i, (ten, khoa) in enumerate(_TIEU_MUC_DINH_TINH, 1):
        dong = [f"- {nhan[k]}: {_cau(g.get(k)) or CHAM}" for k in khoa
                if _co(g.get(k)) or (cham and (k in _KHOA_DINH_TINH_LUON_IN or k not in _NHAN_CO_BAN_DINH_TINH))]
        if i == len(_TIEU_MUC_DINH_TINH):
            dong += list(them_cuoi)
        if dong:
            ra += [f"### {so}.{i}. {ten}", ""] + dong + [""]
    return ra


def huong_dan_phong_van(n: Nguon, g: Optional[Dict[str, Any]] = None) -> List[str]:
    """Hướng dẫn phỏng vấn sâu bán cấu trúc (COREQ mục 14). Nguồn: `gate_params.G1` (đề tài định tính) hoặc
    `gate_params.G1.mixed_methods.cau_phan_dinh_tinh` (cấu phần định tính của đề tài hỗn hợp), truyền qua `g`.
    Chủ nhiệm khai `interview_guide` (danh sách {chu_de, cau_hoi, goi_mo[]}) ⇒ in đúng bộ câu hỏi đó; chưa khai ⇒ bộ
    câu hỏi dựng từ hiện tượng trung tâm (mỗi khía cạnh nối bằng «và» thành một câu hỏi chính). Văn bản nộp không
    mang nhãn «bản nháp» — chủ nhiệm sửa trực tiếp; nguồn gốc máy ghi ở dấu `_dau_may_sinh/`."""
    g = n.g1 if g is None else g
    khai = g.get("interview_guide")
    cau: List[Dict[str, Any]] = []
    if isinstance(khai, list):
        for x in khai:
            if isinstance(x, dict) and _co(x.get("cau_hoi")):
                cau.append({"chu_de": lam_sach(x.get("chu_de")), "cau_hoi": _cau(x.get("cau_hoi")),
                            "goi_mo": [_cau(g) for g in (x.get("goi_mo") or []) if _co(g)]})
            elif isinstance(x, str) and _co(x):
                cau.append({"chu_de": "", "cau_hoi": _cau(x), "goi_mo": []})
    nhap = not cau
    if nhap:
        ht = lam_sach(g.get("central_phenomenon") or n.s("outcomes", "primary", "name"))
        m = re.match(r"(.+?)\s+(khi|trong|ở|của)\s+(.+)$", ht)
        khia, boi = ((m.group(1), f"{m.group(2)} {m.group(3)}") if m else (ht, ""))
        mo_dau = f"Anh/chị có thể kể lại câu chuyện của mình {boi}?".replace("  ", " ").replace(" ?", "?")
        cau.append({"chu_de": "Mở đầu", "cau_hoi": mo_dau, "goi_mo": ["Lúc đó anh/chị nghĩ gì, cảm thấy thế nào?"]})
        for k in [x.strip() for x in re.split(r"\s+và\s+|,\s*", khia) if x.strip()]:
            cau.append({"chu_de": CTB.hoa_dau(k), "cau_hoi": f"Anh/chị có thể chia sẻ về {_thuong(k)} {boi}?",
                        "goi_mo": ["Anh/chị có thể cho một ví dụ cụ thể không?",
                                   "Điều gì khiến anh/chị cảm thấy như vậy?"]})
        cau.append({"chu_de": "Kết thúc", "cau_hoi": "Còn điều gì anh/chị muốn chia sẻ thêm mà chúng tôi chưa hỏi?",
                    "goi_mo": []})
    tl = re.search(r"(\d+\s*[–-]\s*\d+|\d+)\s*phút", lam_sach(g.get("data_collection_method")))
    dong = ["**HƯỚNG DẪN PHỎNG VẤN SÂU BÁN CẤU TRÚC**", ""]
    dong += ["**A. Mở đầu buổi phỏng vấn**", "",
             "- Giới thiệu người phỏng vấn, mục đích nghiên cứu và thời lượng dự kiến"
             + (f" ({tl.group(1)} phút)." if tl else "."),
             "- Nhắc lại quyền từ chối trả lời bất kỳ câu hỏi nào và dừng phỏng vấn bất kỳ lúc nào.",
             "- Xin phép ghi âm; chỉ ghi âm khi người tham gia đồng ý.", "",
             "**B. Câu hỏi chính và câu hỏi gợi mở**", ""]
    for i, c in enumerate(cau, 1):
        dong.append(f"{i}. " + (f"*{c['chu_de']}.* " if c["chu_de"] else "") + c["cau_hoi"])
        dong += [f"   - Gợi mở: {g}" for g in c["goi_mo"]]
    dong += ["", "**C. Kết thúc**", "", "- Tóm tắt lại các ý chính để người tham gia xác nhận hoặc bổ sung.",
             "- Cảm ơn người tham gia; nhắc cách liên hệ nhóm nghiên cứu khi cần.", ""]
    pilot = n.s("data_collection", "pilot") or n.meta.get("pilot")
    if _co(pilot):
        dong += [f"Bộ câu hỏi được thử nghiệm trước: {_thuong(pilot)}.", ""]
    return dong


def _gia_dinh_bat_cheo(n: Nguon, bt: Dict[str, Any]) -> List[str]:
    """Câu giả định của bộ tính bắt chéo (CONSORT mở rộng cho thử nghiệm bắt chéo 2019 mục 7a — cỡ mẫu phải tính tới
    biến thiên TRONG người): độ lệch chuẩn trong người và hiệu cần phát hiện lấy từ `co_mau.tham_so` G3 đã tính lại,
    căn cứ là `co_mau.nguon` PI khai (PMID ⇒ số trích dẫn). Không phải bắt chéo hoặc thiếu tham số ⇒ []."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    if str(bt.get("ma") or "") != "crossover":
        return []
    cm = BTTK.khoi(n.meta).get("co_mau")
    cm = cm if isinstance(cm, dict) else {}
    ts = bt.get("tham_so") if isinstance(bt.get("tham_so"), dict) else cm.get("tham_so")
    ts = ts if isinstance(ts, dict) else {}
    sd, hq = ts.get("sd_trong"), ts.get("hieu_ung")
    if not isinstance(sd, (int, float)) or not isinstance(hq, (int, float)):
        return []
    cau = (f"Giả định độ lệch chuẩn trong người của kết cục chính bằng {_so(sd, 3)} và hiệu cần phát hiện giữa hai "
           f"điều kiện bằng {_so(hq, 3)} (cùng đơn vị đo của kết cục chính)")
    nguon = lam_sach(str(cm.get("nguon") or "")).rstrip(".")
    return [n.td.thay(cau + (f"; căn cứ: {nguon}." if nguon else "."))]


def _gia_dinh_mot_nhanh(n: Nguon, bt: Dict[str, Any]) -> List[str]:
    """Câu giả định của bộ tính Simon (08/12/2026 — trọn vòng single_arm; STROBE/TREND mục 10: cỡ mẫu phải nêu phương
    pháp và tham số): tỷ lệ đáp ứng không chấp nhận p0, mong muốn p1, α một phía và lực mẫu đích lấy từ
    `co_mau.tham_so` G3 đã tính lại; căn cứ là `co_mau.nguon` PI khai (PMID ⇒ số trích dẫn). Không phải một nhánh hoặc
    thiếu p0/p1 ⇒ []."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    if str(bt.get("ma") or "") != "single_arm":
        return []
    cm = BTTK.khoi(n.meta).get("co_mau")
    cm = cm if isinstance(cm, dict) else {}
    ts = bt.get("tham_so") if isinstance(bt.get("tham_so"), dict) else cm.get("tham_so")
    ts = ts if isinstance(ts, dict) else {}
    p0, p1 = ts.get("p0"), ts.get("p1")
    if not isinstance(p0, (int, float)) or not isinstance(p1, (int, float)):
        return []
    a = ts.get("alpha") if isinstance(ts.get("alpha"), (int, float)) else 0.05
    b = ts.get("beta") if isinstance(ts.get("beta"), (int, float)) else 0.20
    loai = "tối ưu (kỳ vọng cỡ mẫu nhỏ nhất khi π = p0)" if ts.get("loai", "toi_uu") == "toi_uu" else \
        "minimax (cỡ mẫu tối đa nhỏ nhất)"
    cau = (f"Thiết kế hai giai đoạn {loai}, giả định tỷ lệ đáp ứng không chấp nhận p0 = {_so(p0, 3)} và mong muốn p1 = "
           f"{_so(p1, 3)}, α một phía = {_so(a, 3)}, lực mẫu đích {_so(100 * (1 - b), 1)}%")
    nguon = lam_sach(str(cm.get("nguon") or "")).rstrip(".")
    return [n.td.thay(cau + (f"; căn cứ: {nguon}." if nguon else "."))]


def _gia_dinh_n_cua_1(n: Nguon, bt: Dict[str, Any]) -> List[str]:
    """Câu giả định của bộ tính loạt N-of-1 (11/12/2026 — YC-06; SPENT 2019 mục 14 «cách xác định kèm giả định lâm
    sàng, thống kê», SPIRIT 2025 mục 19 «tham số có nguồn»): độ lệch chuẩn trong người σ, độ lệch chuẩn tương tác điều
    trị × người ψ, số chu kỳ k và hiệu quần thể cần phát hiện lấy từ `co_mau.tham_so` G3 đã tính lại (Jiang 2025, PMID
    40690192); căn cứ là `co_mau.nguon` PI khai (PMID ⇒ số trích dẫn). Không phải N-of-1 hoặc thiếu tham số ⇒ []."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    if str(bt.get("ma") or "") != "n_of_1":
        return []
    cm = BTTK.khoi(n.meta).get("co_mau")
    cm = cm if isinstance(cm, dict) else {}
    ts = bt.get("tham_so") if isinstance(bt.get("tham_so"), dict) else cm.get("tham_so")
    ts = ts if isinstance(ts, dict) else {}
    sd, psi, k, hq = (ts.get(x) for x in ("sd_trong", "sd_tuong_tac", "so_chu_ky", "hieu_ung"))
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (sd, psi, k, hq)):
        return []
    cau = (f"Giả định độ lệch chuẩn trong người của kết cục chính ở một giai đoạn σ = {_so(sd, 3)}, độ lệch chuẩn "
           f"tương tác điều trị × người ψ = {_so(psi, 3)} và hiệu trung bình quần thể cần phát hiện giữa hai điều kiện "
           f"bằng {_so(hq, 3)} (cùng đơn vị đo của kết cục chính), mỗi người {int(k)} chu kỳ; mỗi giai đoạn có 1 "
           "quan sát kết cục (giá trị đo ở lần khám cuối giai đoạn)")
    nguon = lam_sach(str(cm.get("nguon") or "")).rstrip(".")
    return [n.td.thay(cau + (f"; căn cứ: {nguon}." if nguon else "."))]


def doan_co_mau(n: Nguon) -> List[str]:
    """Đoạn cỡ mẫu tiếng Việt dựng từ con số G3 đã chốt (không chép khối «dán đề cương» còn lời dặn dòng lệnh)."""
    c, g3, td = n.g3cp, n.g3, n.td
    loai = str(c.get("effect_type") or g3.get("effect_type") or "").upper()
    an = _so(c.get("alpha") or g3.get("alpha") or 0.05, 3)  # 22/11/2026: α = 0,025 từng in «0,03» (làm tròn 2 chữ số)
    luc = _pt(c.get("power") or g3.get("power") or 0.8)
    chot = c.get("confirmed_n") or g3.get("confirmed_n")
    n_dc = c.get("n_adjusted")
    bo = c.get("dropout")
    # 06/12/2026 (trọn vòng thuan_tap_canh_tranh lượt 5): ĐÁNH SỐ trích dẫn của nguồn hiệu ứng / nguồn p0 đúng lúc IN.
    # Trước bản vá hai nguồn được đánh số ngay đầu hàm (hiệu ứng trước p0) dù nhánh biến thể thiết kế không in nguồn
    # hiệu ứng và nhánh RR/OR in p0 TRƯỚC hiệu ứng ⇒ đề cương nộp lệch thứ tự Vancouver («[15, 14]»: Tanaka 2024 trong
    # nguồn hiệu ứng nhận số trước Latouche 2004 của câu phương pháp), trục trich_dan_tong_quan LỆCH MỀM, G10-AUTO-11.
    _da_danh_so: Dict[str, Tuple[str, str]] = {}

    def _ng(khoa: str) -> Tuple[str, str]:
        """(cụm nhắc nguồn có số [k], mô tả) của g3[khoa] — đánh số ở lần gọi đầu, tức lúc câu chứa nó được dựng."""
        if khoa not in _da_danh_so:
            _da_danh_so[khoa] = td.nguon(g3.get(khoa))
        return _da_danh_so[khoa]

    def _hq() -> str:
        return _ng("effect_source")[0]

    def _hq_mo_ta() -> str:
        return _ng("effect_source")[1]

    def _p0() -> str:
        return _ng("p0_source")[0]

    def _p0_gia_dinh() -> str:
        """Nguồn của tỷ lệ nền không phải bài báo: in đúng bản chất ấy. 30/12/2026: câu cũ im lặng, nên «8% … dựa trên
        Zhou 2016» gán cho bài báo một con số do nhóm nghiên cứu giả định."""
        if _p0() or not _co(g3.get("p0_source")):
            return ""
        mo_ta = lam_sach(str(g3.get("p0_source"))).rstrip(".")
        if not mo_ta.lower().startswith("giả định"):
            return f" ({_thuong(mo_ta)})"
        duoi = re.split(r"\s[—–]\s", mo_ta, maxsplit=1)
        return " (giả định của nhóm nghiên cứu" + (f", {_thuong(duoi[1])}" if len(duoi) > 1 else "") + ")"

    ket_cuc = _thuong((n.g1.get("primary_outcome") or {}).get("name") if isinstance(n.g1.get("primary_outcome"), dict)
                      else n.s("outcomes", "primary", "name"))
    dong: List[str] = []
    if n.thiet_ke == "qualitative":
        quy_tac = _thuong(g3.get("saturation_stopping_rule") or n.g1.get("saturation_criterion"))
        dong.append(f"Nghiên cứu định tính không tính cỡ mẫu theo công thức. Số người tham gia được quyết định theo "
                    f"nguyên tắc bão hoà dữ liệu: {quy_tac}. Dự kiến phỏng vấn khoảng {_n(chot)} người."
                    if quy_tac else f"Dự kiến phỏng vấn khoảng {_n(chot)} người, dừng khi đạt bão hoà dữ liệu.")
        return dong
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ly_kcm = BTTK.ly_do_khong_co_mau(n.meta) if ma_bien_the(n) else None
    if n.thiet_ke == "sr_ma" and ly_kcm:
        # 11/12/2026 (YC-06): biến thể không tính cỡ mẫu (tổng quan phạm vi) — lý do của sổ biến thể là câu duy nhất;
        # câu chung «tổng quan hệ thống… cỡ thông tin cần thiết» và lời chốt G3 chép cùng lý do từng in «Không tính cỡ
        # mẫu» hai lần
        return [_cau(n.td.thay(ly_kcm))]
    if n.thiet_ke == "sr_ma":
        dong.append("Tổng quan hệ thống không tính cỡ mẫu cho một nghiên cứu đơn lẻ; mọi nghiên cứu đáp ứng tiêu chuẩn "
                    "lựa chọn đều được đưa vào. " + _cau(g3.get("confirmed_n_method") or "") +
                    (f" Cỡ thông tin cần thiết cho kết cục chính là {_n(chot)} người." if chot else ""))
        return [d.replace("  ", " ") for d in dong]
    bt = c.get("bien_the_co_mau") if isinstance(c.get("bien_the_co_mau"), dict) else {}
    # 04/12/2026: ITS đếm ĐIỂM THỜI GIAN của chuỗi tổng hợp — không «người phân tích được», không bù mất theo dõi
    diem = co_mau_bien_the_dung(n) and bt.get("don_vi") == "diem_thoi_gian"
    khu = don_vi_khu_vuc(n)  # 17/12/2026: sinh thái đếm KHU VỰC — không «người phân tích được»
    if co_mau_bien_the_dung(n):
        # 04/12/2026: G3 tính N bằng bộ tính của biến thể thiết kế (stepped-wedge: Hussey & Hughes) — câu «công thức so
        # sánh hai tỷ lệ … N mỗi nhóm» của mã chuỗi sẽ khai SAI phương pháp cho hội đồng (CONSORT-SW mục 7a).
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        ten = str((BTTK.BIEN_THE.get(str(bt.get("ma") or "")) or {}).get("ten") or bt.get("ma") or "")
        nguon_bt = str(bt.get("nguon") or "")
        dong.append(td.thay(
            f"Cỡ mẫu được tính theo phương pháp dành riêng cho {ten}" + (f" ({nguon_bt})" if nguon_bt else "")
            + f": {lam_sach(str(bt.get('mo_ta') or '')).rstrip('.')}. "
            + (f"Chuỗi cần tối thiểu {_n(bt.get('n'))} điểm thời gian ({_n(bt.get('n_truoc'))} trước và "
               f"{_n(bt.get('n_sau'))} sau can thiệp); đơn vị là điểm của chuỗi tổng hợp, không phải người, nên không "
               "bù mất theo dõi." if diem else
               f"Đơn vị phân tích là khu vực, không phải người; cần tối thiểu {_n(bt.get('n'))} khu vực có đủ số liệu."
               if khu else
               f"Số người phân tích được (trước khi bù mất theo dõi) là {_n(bt.get('n'))} người.")))
        # CONSORT cụm/bậc thang mục 7a: giả định tương quan kết cục giữa người cùng cụm phải nằm NGAY ở đoạn cỡ mẫu
        # (lời khai `tuong_quan` của khối biến thể; vắng ⇒ ICC trong tham_so của bộ tính)
        tq = BTTK.khoi(n.meta).get("tuong_quan")
        icc = ((BTTK.khoi(n.meta).get("co_mau") or {}).get("tham_so") or {}).get("icc") \
            if isinstance(BTTK.khoi(n.meta).get("co_mau"), dict) else None
        if _co(tq):
            dong.append(td.thay(f"Giả định về tương quan kết cục giữa người tham gia cùng cụm: "
                                f"{lam_sach(str(tq)).rstrip('.')}."))
        elif isinstance(icc, (int, float)):
            dong.append(f"Giả định hệ số tương quan nội cụm (ICC) bằng {_so(icc, 3)}.")
        dong += _gia_dinh_bat_cheo(n, bt)
        dong += _gia_dinh_mot_nhanh(n, bt)
        dong += _gia_dinh_n_cua_1(n, bt)
        # 06/12/2026 (GRRAS 2011 mục 6, M5 trọn vòng): đoạn cỡ mẫu nêu số người đánh giá và số lần đo lặp đã định —
        # lời khai `nguoi_do_lap_lai` của khối biến thể (PI khai; vắng thì không viết, K17 GRRAS 6 báo thiếu)
        nd = BTTK.khoi(n.meta).get("nguoi_do_lap_lai")
        if _co(nd):
            dong.append(td.thay(f"Người đo và số lần đo lặp lại đã định: {_thuong(nd)}."))
    elif n.thiet_ke == "prediction" or (chot and not c.get("n_total") and g3.get("confirmed_n_method")):
        cach = _cau(td.thay(str(g3.get("confirmed_n_method") or "")))
        dong.append(f"{cach} Cỡ mẫu được chốt là {_n(chot)} người." if cach else
                    f"Cỡ mẫu được chốt là {_n(chot)} người.")
    elif isinstance(c.get("ghep_ca_the"), dict) and c.get("p0") and c.get("n_total"):
        dong.append(_co_mau_ghep_ca_the(n, c, an, luc, _p0, _hq))
    elif loai in ("RR", "OR") and c.get("p0"):
        p0 = float(c["p0"])
        hq = float(c.get("effect_val") or g3.get("effect_size") or 0)
        p1 = p0 * hq if loai == "RR" else hq * p0 / (1 - p0 + hq * p0)
        ten_hq = "tỷ số nguy cơ" if loai == "RR" else "tỷ số chênh"
        nhom = "nhóm can thiệp" if n.thiet_ke == "rct" else ("nhóm bệnh" if n.thiet_ke == "case_control"
                                                             else "nhóm phơi nhiễm")
        nhom0 = "nhóm chứng" if n.thiet_ke in ("rct", "case_control") else "nhóm không phơi nhiễm"
        chi_so = ("tỷ lệ phơi nhiễm" if n.thiet_ke == "case_control" else
                  (ket_cuc if ket_cuc.startswith("tỷ lệ") else f"tỷ lệ {ket_cuc}") if ket_cuc else "tỷ lệ kết cục")
        cung_nguon = re.findall(r"\d{5,9}", str(g3.get("p0_source"))) == re.findall(r"\d{5,9}", str(
            g3.get("effect_source")))
        nguon_nen = "" if cung_nguon else (f" theo {_p0()}" if _p0() else _p0_gia_dinh())
        # nguồn của tỷ lệ nền và của độ lớn hiệu quả đứng cạnh đúng con số của nó; chung một bài thì nói một lần
        dong.append(
            f"Cỡ mẫu được tính theo công thức so sánh hai tỷ lệ{_cong_thuc_hai_ty_le(n, c)}, với mức ý nghĩa α = {an} "
            f"(hai phía) và lực mẫu {luc}. Giả định {chi_so} ở {nhom0} là {_pt(p0)}{nguon_nen}"
            + f" và {ten_hq} kỳ vọng là {_so(hq)}, tương ứng {_pt(p1)} ở {nhom}"
            + (f", {'cả hai số' if cung_nguon else 'tỷ số này'} dựa trên {_hq()}" if _hq() else "")
            + (f" ({_boi_canh_nguon(_hq_mo_ta())})" if _hq() and _boi_canh_nguon(_hq_mo_ta()) else "") + ". "
            + _co_mau_tinh_duoc(n, c))
    elif loai == "NI_PROPORTION":
        # 17/11/2026 (phản biện máy): «tỷ lệ tỷ lệ …» khi tên kết cục đã mở đầu bằng «tỷ lệ»
        ty_le_kc = ket_cuc if ket_cuc.startswith("tỷ lệ") else "tỷ lệ " + (ket_cuc or "kết cục")
        dong.append(
            f"Cỡ mẫu được tính cho giả thuyết không kém hơn của hai tỷ lệ, với mức ý nghĩa α = {an} (một phía), lực "
            f"mẫu {luc}, {ty_le_kc} kỳ vọng ở cả hai nhóm là {_pt(c.get('p0'))} và biên không kém "
            f"hơn Δ = {_so(float(c.get('margin') or 0) * 100, 1)} điểm phần trăm"
            + (f" (căn cứ {_hq()})" if _hq() else "") + ". "
            # CONSORT mở rộng NI mục 2b/7a: lý do chọn biên do thống kê viên/chủ nhiệm chốt ở G3
            + (f"Lý do chọn biên: {_thuong(td.thay(str(g3.get('margin_justification'))))}. "
               if _co(g3.get("margin_justification")) else "")
            + _co_mau_tinh_duoc(n, c))
    elif loai == "HR":
        dong.append(
            f"Cỡ mẫu được tính theo phương pháp Schoenfeld cho kiểm định log-rank, với α = {an} (hai phía), lực mẫu "
            f"{luc}, tỷ số rủi ro kỳ vọng HR = {_so(c.get('effect_val'))}"
            + (f" dựa trên {_hq()}" if _hq() else "")
            + f" và tỷ lệ biến cố dự kiến trong thời gian theo dõi là {_pt(c.get('p_event'))}"
            + (f". {_co_mau_tinh_duoc(n, c)}" if _hai_nhom_lech(n, c) else
               f", tính theo hai nhóm bằng nhau. Cỡ mẫu tính được là {_n(c.get('n_total'))} người."))
    elif loai in ("PREVALENCE", "PROPORTION") or c.get("precision"):
        p = c.get("prevalence") or c.get("effect_val") or 0.5
        # 24/11/2026 (đề tài đối chứng công khai): p ≠ 0,5 lấy từ y văn ⇒ in nguồn đã chốt ở G3 (prevalence_source) như
        # các nhánh khác in nguồn hiệu quả — STROBE 10 «tham số có nguồn»; nguồn không phải PMID ⇒ in mô tả nguồn.
        nguon_p, mo_ta_p = td.nguon(g3.get("prevalence_source"))
        theo_p = f" theo {nguon_p}" if nguon_p else (f" ({_thuong(mo_ta_p)})" if _co(mo_ta_p) else "")
        dong.append(
            f"Cỡ mẫu được tính theo công thức ước lượng một tỷ lệ: n = Z²(1−α/2) × p(1 − p) / d², với độ tin cậy 95%, "
            f"tỷ lệ ước tính p = {_so(p)} (chọn p = 0,5 để có cỡ mẫu lớn nhất khi chưa có số liệu tại cơ sở) và sai "
            f"số tuyệt đối cho phép d = {_so(c.get('precision'))}. Cỡ mẫu tính được là {_n(c.get('n_total'))} người."
            if float(p) == 0.5 else
            f"Cỡ mẫu được tính theo công thức ước lượng một tỷ lệ: n = Z²(1−α/2) × p(1 − p) / d², với độ tin cậy 95%, "
            f"tỷ lệ ước tính p = {_so(p)}{theo_p} và sai số tuyệt đối cho phép d = {_so(c.get('precision'))}. Cỡ mẫu "
            f"tính được là {_n(c.get('n_total'))} người.")
    elif loai == "PLS_PATH":
        # 23/11/2026: PLS-SEM — căn bậc hai nghịch đảo (Kock & Hadaya 2018); |β_min| phải có nguồn (STROBE mục 10).
        # 24/11/2026: số in bằng hàm chung `quet_dien_sai_kieu.viet_so` (chốt K11/K22 dùng cùng quy ước)
        import quet_dien_sai_kieu as QDSK  # noqa: PLC0415

        dong.append(
            "Cỡ mẫu được tính theo phương pháp căn bậc hai nghịch đảo cho mô hình PLS-SEM (Kock và Hadaya 2018, "
            "doi:10.1111/isj.12131): n > ((z₁₋α/₂ + z₁₋β)/|β_min|)², với α = " + an + " (hai phía), lực mẫu " + luc
            + " và hệ số đường dẫn nhỏ nhất cần phát hiện |β_min| = "  # hai chữ số như G3/SAP («0,20»)
            + QDSK.viet_so(abs(float(c.get('effect_val') or g3.get('effect_size') or 0)), 2)
            + (f", dựa trên {_hq()}" if _hq() else "") + (f" ({_hq_mo_ta().rstrip('.')})" if _co(_hq_mo_ta()) else "")
            + f". Cỡ mẫu tính được là {_n(c.get('n_total'))} người.")
    elif loai == "AUC":
        dong.append(
            f"Cỡ mẫu được tính theo phương pháp Hanley và McNeil để kiểm định diện tích dưới đường cong ROC kỳ vọng "
            f"AUC = {_so(c.get('effect_val'))} so với 0,5, với α = {an} (hai phía), lực mẫu {luc} và tỷ lệ hiện mắc "
            f"{_pt(c.get('prevalence'))}" + (f", theo {_hq()}" if _hq() else "") + ". "
            + f"Cần {_n(c.get('n_benh'))} người bệnh và {_n(c.get('n_khong_benh'))} người không bệnh "
            f"(tổng {_n(c.get('n_total'))} người).")
    else:
        import co_mau_bien_the as CMB  # noqa: PLC0415

        cong_thuc = lam_sach(CMB.cong_thuc_viet(re.sub(r"\[CẦN[^\]]*\]\.?", "", str(c.get("formula_used") or ""))))
        dong.append(f"Cỡ mẫu được tính theo {_thuong(cong_thuc)}, với α = {an} và lực mẫu {luc}."
                    if cong_thuc else f"Cỡ mẫu: {CHAM}")
    dong += _cau_ty_le_nhom(n, c)
    de = c.get("design_effect")
    if isinstance(de, (int, float)) and float(de) > 1:
        nguon_icc, mo_ta_icc = td.nguon(g3.get("icc_source"))
        deu = g3.get("equal_cluster_sizes")
        # 22/11/2026 (CONSORT mở rộng cụm mục 7a): cỡ cụm đều hay không đều và bất định của ICC — từ G3 đã chốt
        dong.append(
            f"Do phân bổ theo cụm, cỡ mẫu được nhân với hiệu ứng thiết kế DE = 1 + (m − 1) × ICC = {_so(de)}, với "
            f"m = {_n(c.get('cluster_size'))} người mỗi cụm và ICC = {_so(c.get('icc'))}"
            + (f" theo {nguon_icc}" if nguon_icc else "") + (f" ({mo_ta_icc.rstrip('.')})" if _co(mo_ta_icc) else "")
            + ("; giả định cỡ cụm đều" if deu is True else "; cỡ cụm không đều" if deu is False else "") + ".")
    if bo and n_dc and khu:
        dong.append(f"Dự trù {_pt(bo)} khu vực thiếu số liệu, cỡ mẫu tối thiểu là {_n(n_dc)} khu vực.")
    elif bo and n_dc and not diem:
        # 30/12/2026: khảo sát một lần không có «mất theo dõi»; hồi cứu hồ sơ không có «phiếu»
        tuyen = (getattr(n, "g2", None) or {}).get("recruitment_mode")
        mat = ("phiếu không dùng được" if n.thiet_ke == "cross_sectional" else
               "hồ sơ thiếu dữ liệu" if tuyen == "RETROSPECTIVE_SECONDARY_DATA" else
               "mất theo dõi hoặc phiếu không dùng được")
        dong.append(f"Dự trù {_pt(bo)} {mat}, cỡ mẫu tối thiểu là {_n(n_dc)} người.")
    if diem and chot and n_dc and int(chot) != int(n_dc):
        dong.append(f"Nhóm nghiên cứu chốt chuỗi {_n(chot)} điểm thời gian, không thấp hơn số điểm tối thiểu.")
    elif khu and chot and n_dc and int(chot) != int(n_dc):
        dong.append(f"Nhóm nghiên cứu chốt {_n(chot)} khu vực, không thấp hơn số khu vực tối thiểu.")
    elif chot and n_dc and int(chot) != int(n_dc):
        cum = ""
        if c.get("cluster_size") and int(chot) % int(c["cluster_size"]) == 0:
            cum = f" ({_n(int(chot) // int(c['cluster_size']))} cụm × {_n(c['cluster_size'])} người)"
        dong.append(f"Nhóm nghiên cứu chốt cỡ mẫu {_n(chot)} người{cum}, không thấp hơn cỡ mẫu tối thiểu.")
    elif chot and not n_dc and n.thiet_ke != "prediction":
        dong.append(f"Cỡ mẫu được chốt là {_n(chot)} người.")
    return [" ".join(dong)]


def _boi_canh_nguon(mo_ta: str) -> str:
    """Bối cảnh của con số lấy từ bài báo («70% so với 48% sau 3 tháng»), bỏ phần suy ra và lời ghi của người tra."""
    s = re.split(r"\s*(?:⇒|→|≈|để ước lượng|\((?:số liệu|đã đối chiếu))", str(mo_ta or ""), maxsplit=1)[0].strip(" .;,")
    return _thuong(s) if re.search(r"\d", s) else ""


def _cong_thuc_hai_ty_le(n: "Nguon", c: Dict[str, Any]) -> str:
    """Công thức mà G3 đã dùng, để Hội đồng tính lại ra đúng số (30/12/2026: câu cũ không nói đã hiệu chỉnh liên tục,
    tính lại ra 78 người mỗi nhóm thay vì 87). Nhóm không bằng nhau: nêu tên phương pháp thay công thức hai nhóm đều."""
    hc = "hiệu chỉnh liên tục" in str(c.get("formula_used") or "")
    if _hai_nhom_lech(n, c):
        return (" có hiệu chỉnh liên tục" if hc else "") + " cho hai nhóm không bằng nhau (Fleiss, Tytun và Ury 1980)"
    if not isinstance(c.get("n_per_group"), int):
        return " có hiệu chỉnh liên tục" if hc else ""
    ct = (": n = [Z(1−α/2) × √(2p̄(1 − p̄)) + Z(1−β) × √(p₁(1 − p₁) + p₂(1 − p₂))]² / (p₁ − p₂)² cho mỗi nhóm, "
          "trong đó p̄ = (p₁ + p₂)/2")
    return ct + ("; sau đó hiệu chỉnh liên tục theo Fleiss: n′ = n/4 × [1 + √(1 + 4/(n × |p₁ − p₂|))]²" if hc else "")


def _hai_nhom_lech(n: "Nguon", c: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Cách chia khi N của công thức chung tính theo hai nhóm không bằng nhau (26/12/2026); None ở mọi trường hợp khác,
    gồm bộ tính của biến thể và ghép cặp cá thể (hai loại đó đã nói tỷ lệ trong câu phương pháp của mình)."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    if c.get("bien_the_co_mau") or c.get("ghep_ca_the"):
        return None
    chia = CMB.chia_cua_checkpoint({"design_code": n.thiet_ke, **c})
    return chia if CMB.ty_le_nhom_dau(chia) is not None else None


def _cau_ty_le_nhom(n: "Nguon", c: Dict[str, Any]) -> List[str]:
    """Câu nói tỷ lệ hai nhóm mà công thức đã dùng, kèm nguồn hoặc lý do (CONSORT 2025, bản giải thích, mục 16a: phân bổ
    không bằng nhau phải nêu lý do; STROBE 6b, 10: số chứng cho mỗi ca, tham số của phép tính)."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    chia = _hai_nhom_lech(n, c)
    if not chia:
        return []
    if chia["kieu"] == "ca_chung":
        return [f"Phép tính dùng {CMB.ve_nhom_lech(chia, n.thiet_ke)}."]
    trich, mo_ta = n.td.nguon(n.g3.get("ty_le_nhom_source"))
    can_cu = trich or (_thuong(mo_ta).rstrip(".") if _co(mo_ta) else CHAM)
    if chia.get("phan_bo"):
        return [f"Lý do phân bổ can thiệp:chứng theo tỷ lệ {':'.join(str(x) for x in chia['phan_bo'])}: {can_cu}."]
    ten = CMB.ten_hai_nhom(n.thiet_ke)[0]
    return [f"Tỷ lệ người thuộc {ten} dự kiến là {CMB.phan_tram(float(chia['ty_le']))}, căn cứ: {can_cu}."]


def _co_mau_tinh_duoc(n: "Nguon", c: Dict[str, Any]) -> str:
    """Câu «Cỡ mẫu tính được là …» theo đúng cách chia N của bộ tính (`co_mau_bien_the.chia_cua_checkpoint`)."""
    import co_mau_bien_the as CMB  # noqa: PLC0415

    chia, tong = CMB.chia_cua_checkpoint({"design_code": n.thiet_ke, **c}), c.get("n_total")
    so = CMB.so_tung_nhom(chia, tong) if isinstance(tong, int) else None
    if chia.get("kieu") == "deu" and so and len(so) == 2:
        return f"Cỡ mẫu tính được là {_n(so[0])} người mỗi nhóm (tổng {_n(tong)} người)."
    ve = CMB.cau_chia(chia, tong, n.thiet_ke) if so or chia.get("kieu") == "tu_doi_chung" else ""
    ve = re.sub(r"(?<![\d.,:])\d{4}(?![\d:]|[.,]\d)", lambda m: _n(m[0]), ve)  # cùng cách viết số với tổng: 1.498
    return f"Cỡ mẫu tính được là {_n(tong)} người" + (f" ({ve})." if ve else ".")


def _co_mau_ghep_ca_the(n: "Nguon", c: Dict[str, Any], an: str, luc: str, nguon_p0: Any, nguon_hq: Any) -> str:
    """Đoạn cỡ mẫu của bệnh–chứng ghép cặp cá thể và ca bắt chéo (24/12/2026). G3 tính theo Dupont 1988 (số chứng mỗi
    ca, tương quan phơi nhiễm trong bộ ghép φ) mà đề cương nộp hội đồng viết «công thức so sánh hai tỷ lệ … 248 người
    mỗi nhóm»: khai sai phương pháp và bỏ mất tham số φ (STROBE mục 10)."""
    ghep = c["ghep_ca_the"]
    tu = ghep.get("tu_doi_chung") if isinstance(ghep.get("tu_doi_chung"), dict) else {}
    p0, hq = float(c["p0"]), float(c.get("effect_val") or n.g3.get("effect_size") or 0)
    ten = (f"nghiên cứu ca bắt chéo, coi mỗi {tu['nguoi']} là một bộ ghép" if tu else
           "nghiên cứu bệnh–chứng ghép cặp cá thể")
    cau = n.td.thay(f"Cỡ mẫu được tính theo công thức cho {ten} (Dupont 1988, PMID 3233252)")
    cum_phi, mo_ta_phi = n.td.nguon(n.g3.get("phi_source"))
    # «Giả định φ = 0,2 (lý do) — …»: câu trước đã nêu φ bằng bao nhiêu ⇒ câu này chỉ nói lý do
    ly_do = re.sub(r"^giả định\s+φ\s*=\s*\d+(?:[.,]\d+)?\s*(?:\(([^()]*)\))?", r"\1", mo_ta_phi.strip(), flags=re.I)
    ly_do = re.sub(r"\s+[—–]\s+", "; ", ly_do).strip(" .;")
    mo_dau = "Giá trị φ là giả định" if re.match(r"\s*giả định\b", mo_ta_phi, re.I) else "Cơ sở của φ"
    so_chung = f"{_n(ghep.get('so_chung_moi_ca'))} {tu.get('chung', 'chứng')} cho mỗi {tu.get('ca', 'ca')}"
    cho = f"các {tu['chung']}" if tu else "nhóm chứng"
    return (f"{cau}, với mức ý nghĩa α = {an} (hai phía), lực mẫu {luc}, {so_chung} và hệ số tương quan phơi nhiễm "
            f"trong bộ ghép φ = {_so(ghep.get('phi'))}" + (f" theo {cum_phi}" if cum_phi else "") + ". "
            + (f"{mo_dau}: {_thuong(ly_do)}. " if ly_do else "") +
            f"Giả định tỷ lệ phơi nhiễm ở {cho} là {_pt(p0)}" + (f" theo {nguon_p0()}" if nguon_p0() else "")
            + f" và tỷ số chênh kỳ vọng là {_so(hq)}" + (f", dựa trên {nguon_hq()}" if nguon_hq() else "") + ". "
            + _co_mau_tinh_duoc(n, c))


def bang_sai_lech(ds: Any) -> List[str]:
    """Bảng «nguồn sai lệch · chiều ảnh hưởng · biện pháp khống chế» từ sổ kiểm soát sai lệch G1 đã chốt
    (`gate_params.G1.bias_controls` = [{sai_lech, bien_phap, chieu, …}]). 17/11/2026: bộ sinh chỉ đọc khoá cấp ngoài
    cùng của study_meta ⇒ mục sai số của đề cương BTM để trống dù PI đã chốt 11 nguồn sai lệch. Không có sổ ⇒ []."""
    hang = [x for x in (ds if isinstance(ds, list) else []) if isinstance(x, dict) and _co(x.get("sai_lech"))]
    if not hang:
        return []
    ra = ["| Nguồn sai lệch | Chiều ảnh hưởng dự kiến | Biện pháp khống chế |", "|---|---|---|"]
    for x in hang:
        ra.append(f"| {_cau(x.get('sai_lech')).rstrip('.')} | {_cau(x.get('chieu')) or CHAM} | "
                  f"{_cau(x.get('bien_phap')) or CHAM} |")
    return ra + [""]


# ══════════════════════════════════════════════════════════════════════════ mục chuẩn báo cáo theo từng mục (K17)
# 21/11/2026 (bác sĩ: «mọi đề tài, mọi thiết kế phải đạt từng mục chuẩn quốc tế và Việt Nam»). Đo K17 trên 8 đề cương
# giả lập: dữ kiện ĐÃ CHỐT có sẵn (G1 control_source ghi tiêu chí ghép và tỷ lệ chứng/ca, critical_to_quality ghi «cùng
# bộ câu hỏi cho ca và chứng», SAP §7 ghi nhóm nhỏ tiền định, G9 ghi vai trò nhà tài trợ…) nhưng bộ sinh không in ra
# hoặc in vào mục mà chuẩn không tìm. Mỗi hàm dưới đây dựng MỘT mục từ quyết định đã chốt; thiếu dữ kiện ⇒ ô «………»
# cho chủ nhiệm (K17 không nhận dòng còn ô trống là có yếu tố — `kiem_chuan_de_cuong_theo_muc.o_trong_quanh`).
_NHOM_SO_SANH = {"rct": ("nhóm can thiệp", "nhóm chứng"), "cohort": ("nhóm phơi nhiễm", "nhóm không phơi nhiễm"),
                 "case_control": ("nhóm bệnh", "nhóm chứng")}
# Mệnh đề lý do do PI viết trong trường mô tả («…, tỷ lệ 2 chứng : 1 ca, để nhóm chứng đại diện cho…»). Không nhận «vì»,
# «do» — hai từ này trong câu mô tả thường là nguyên nhân/tác nhân («nhập viện vì nôn máu»), không phải lý do chọn.
_LY_DO_RE = re.compile(r"(?:,\s*|\s+[—–]\s+|\s+)((?:để|nhằm|với lý do|lý do là)\s[^;.]*)", re.I)
_TU_CSDL_RE = re.compile(r"cơ sở dữ liệu|\bHIS\b|bệnh án điện tử|eHospital|phần mềm quản lý|trích (?:toàn bộ |xuất )?"
                         r"hồ sơ|khung mẫu", re.I)


def _tach_ly_do(s: str) -> Tuple[str, str]:
    """(phần mô tả, mệnh đề lý do) — lý do chỉ khi PI đã viết («để/nhằm/với lý do…»)."""
    m = _LY_DO_RE.search(s or "")
    if not m:
        return s or "", ""
    return s[:m.start()].rstrip(" ,;—–"), m.group(1).strip()


def nhom_benh_chung(n: "Nguon") -> List[str]:
    """STROBE 6a/6b (bệnh–chứng): định nghĩa và cách xác định ca, nguồn và cách chọn chứng (gồm tiêu chí ghép, số chứng
    mỗi ca), lý do chọn — từ G1 case_definition/control_source. Lý do chỉ lấy khi PI đã viết; không có ⇒ ô trống.

    Thiết kế tự đối chứng (24/12/2026 — ca bắt chéo): đối chứng là các cửa sổ thời gian của chính người bệnh, không gọi
    là «nhóm chứng»."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    chung, ly_do = _tach_ly_do(lam_sach(n.td.thay(str(n.g1.get("control_source") or ""))))
    if not ly_do:
        _, ly_do = _tach_ly_do(lam_sach(n.g1.get("case_definition")))
    tu = BTTK.tu_doi_chung(getattr(n, "meta", None))
    if tu:
        return [f"- Ca bệnh (định nghĩa và cách xác định ca): {_cau(n.g1.get('case_definition')) or CHAM}",
                f"- {CTB.hoa_dau(tu['chung'])} (nguồn và cách chọn): {_cau(chung) or CHAM}",
                f"- Lý do chọn {tu['chung']}: {_cau(ly_do) or CHAM}"]
    return [f"- Nhóm bệnh (định nghĩa và cách xác định ca): {_cau(n.g1.get('case_definition')) or CHAM}",
            f"- Nhóm chứng (nguồn và cách chọn): {_cau(chung) or CHAM}",
            f"- Lý do chọn nhóm bệnh và nhóm chứng: {_cau(ly_do) or CHAM}"]


def giai_doan_thu_thap(n: "Nguon") -> str:
    """STROBE 5 «giai đoạn tuyển chọn/thu thập»: cách và lịch thu thập đã chốt ở G1 (data_collection_method,
    follow_up_schedule); mốc ngày nằm ở dòng thời gian nghiên cứu ngay trên. Không có ⇒ ô trống."""
    cach = re.sub(r"^thu mới\s*:\s*", "", _thuong(n.g1.get("data_collection_method")), flags=re.I)
    lich = _thuong(n.g1.get("follow_up_schedule"))
    phan = [x for x in (cach, lich) if x and not x.lower().startswith("không áp dụng")]
    if not phan:
        return f"- Giai đoạn thu thập số liệu: {CHAM}"
    return f"- Giai đoạn thu thập số liệu: trong thời gian nghiên cứu, {'; '.join(phan)}."


def dieu_kien_loc(n: "Nguon") -> List[str]:
    """RECORD 6.1: quần thể lấy từ cơ sở dữ liệu ⇒ nêu điều kiện lọc hồ sơ = tiêu chuẩn chọn/loại đã chốt (kèm mã ICD
    nếu PI đã ghi). Đề tài tuyển mới không có dòng này."""
    nguon = " ".join(lam_sach(n.g1.get(k)) for k in ("recruitment_strategy", "data_collection_method"))
    if n.thiet_ke in ("sr_ma", "qualitative") or not _TU_CSDL_RE.search(nguon) or re.search(r"thu mới", nguon, re.I):
        return []
    chon = [_thuong(x) for x in _danh_sach(n.g1.get("inclusion_criteria") or n.s("population", "inclusion"))]
    loai = [_thuong(x) for x in _danh_sach(n.g1.get("exclusion_criteria") or n.s("population", "exclusion"))]
    if not chon:
        return [f"- Điều kiện lọc hồ sơ trên cơ sở dữ liệu: {CHAM}"]
    return ["- Điều kiện lọc hồ sơ trên cơ sở dữ liệu: " + "; ".join(chon)
            + (f"; loại hồ sơ có: {'; '.join(loai)}" if loai else "") + "."]


DAU_DOI_CHIEU_MA = "@@DOI_CHIEU_MA@@"


def kiem_dinh_ma(n: "Nguon", van: str) -> List[str]:
    """RECORD 6.2: đề tài dùng dữ liệu thường quy và xác định quần thể/biến bằng mã (ICD…) — đo trên TOÀN văn bằng CHÍNH
    điều kiện của K17 (21/11/2026: giả lập thuần tập sống còn có sổ sai lệch «sai lệch thông tin do mã chẩn đoán» nên
    K17 đòi mục này, còn bộ sinh chỉ tìm mã ở quần thể/cách đo kết cục) ⇒ nêu bước đối chiếu mã với hồ sơ gốc mà PI đã
    chốt: khoá `routine_code_validation` trả lời đúng câu này (bản thảo G7 cũng đọc nó; 31/12/2026: đã khai mà đề cương
    vẫn để ô trống), rồi tới G1 critical_to_quality / monitoring_plan / biện pháp trong sổ sai lệch có «kiểm/đối chiếu …
    hồ sơ/phim/xét nghiệm». Không có ⇒ ô trống."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    van = van.replace(DAU_DOI_CHIEU_MA, "").replace(DAU_THUONG_QUY, "")
    if n.thiet_ke in ("sr_ma", "qualitative") or not du_lieu_thuong_quy(n, van) or not KCM.co_dieu_kien(
            KCM.dieu_kien_muc("RECORD 2015", "6.2"), van):
        return []
    rieng = n.meta.get("design_specific") if isinstance(n.meta.get("design_specific"), dict) else {}
    khai = lam_sach(n.meta.get("routine_code_validation") or rieng.get("routine_code_validation")).rstrip(" .")
    if _co(khai):
        return [f"- Đối chiếu cách xác định bằng mã với hồ sơ gốc: {_thuong(khai)}."]
    cum_ds = [c for k in ("critical_to_quality", "monitoring_plan") for c in _danh_sach(n.g1.get(k))]
    cum_ds += [c for x in (n.g1.get("bias_controls") or []) if isinstance(x, dict)
               for c in _danh_sach(x.get("bien_phap"))]
    for cum in cum_ds:
        if re.search(r"\b(kiểm|đối chiếu|xác nhận|thẩm định)\b.{0,60}(hồ sơ|phim|xét nghiệm|bệnh án)", cum, re.I):
            return [f"- Đối chiếu cách xác định bằng mã với hồ sơ gốc: {_thuong(cum)}."]
    return [f"- Đối chiếu cách xác định bằng mã với hồ sơ gốc: {CHAM}"]


def nhom_nho_tien_dinh(n: "Nguon") -> str:
    """Nội dung «nhóm nhỏ tiền định» của SAP §7 đã khoá; '' khi SAP không có hoặc khai không phân tích nhóm nhỏ."""
    for nh, nd in muc_sap(n.sap_text).get(7, []):
        s = lam_sach(nd)
        if re.search(r"nhóm nhỏ|phân nhóm", nh or "", re.I) and _co(s) and not re.match(r"không\b", s, re.I):
            return re.sub(r"\s*[—–-]\s*ghi trước khi xem dữ liệu\.?$", "", s)
    return ""


def bien_dieu_chinh_tac_dong(n: "Nguon") -> List[str]:
    """STROBE 7 «effect modifiers»: biến phân nhóm tiền định của SAP §7 (+ biến vai trò phân nhóm/điều chỉnh tác động
    của ma trận mục tiêu – biến). Không có nhóm nhỏ tiền định ⇒ không có dòng."""
    ds = [x for x in (nhom_nho_tien_dinh(n),) if x]
    ds += [lam_sach(r.get("khai_niem")) for r in n.ma_tran if r.get("vai_tro") in ("phan_nhom", "dieu_chinh")]
    ds = list(dict.fromkeys(x for x in ds if x))
    if not ds:
        return []
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    # 23/12/2026: nói đúng phép SAP §7 định trước; «Không áp dụng» thì không nhận là có đánh giá tương tác
    cach = next((SPN.phan_cach(nd) for nh, nd in muc_sap(n.sap_text).get(7, [])
                 if re.search(r"tương tác|interaction|so sánh", str(nh), re.I)), None)
    cau = {SPN.CACH_SO_HANG: ", đánh giá bằng số hạng tương tác",
           SPN.CACH_SO_SANH: ", đánh giá bằng so sánh ước lượng giữa các phân nhóm"}.get(cach or "", "")
    return [f"- Biến điều chỉnh tác động (phân nhóm tiền định{cau}): " + "; ".join(ds) + "."]


def do_luong_nhu_nhau(n: "Nguon") -> List[str]:
    """STROBE 8: chất lượng đo lường PI đã chốt (G1 critical_to_quality, monitoring_plan) + tương đồng cách đo giữa các
    nhóm so sánh — một phiếu, một từ điển biến và một lịch thu thập dùng chung cho mọi nhóm (cấu trúc của chính đề
    cương: Phụ lục C, Phụ lục D)."""
    ra = []
    for nhan, k in (("Bảo đảm chất lượng đo lường", "critical_to_quality"), ("Giám sát chất lượng", "monitoring_plan")):
        if k == "monitoring_plan" and n.thiet_ke == "rct":
            continue  # thử nghiệm: kế hoạch giám sát in ở mục quản lý dữ liệu (SPIRIT 2025 mục 29)
        if _co(n.g1.get(k)):
            ra.append(f"- {nhan}: {_cau(n.g1.get(k))}")
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    # 05/12/2026 (trước–sau không nhóm chứng): không có nhóm phơi nhiễm/không phơi nhiễm — tương đồng cách đo là giữa
    # HAI LẦN ĐO (ghép cặp) hoặc hai mẫu của hai thời kỳ
    do_bt = BTTK.de_cuong_nop(n.meta, "do_luong") if ma_bien_the(n) else None
    if do_bt:
        nhan = "hai lần đo" if BTTK.truoc_sau_ghep_cap(n.meta) else "hai thời kỳ"
        ra.append(f"- Đo lường như nhau giữa {nhan}: {_cau(do_bt)}")
    elif n.thiet_ke in _NHOM_SO_SANH:
        # 06/12/2026 (M7, `cohort_quasi`): can thiệp có nhóm chứng không ngẫu nhiên chạy trên mã chuỗi thuần tập nhưng
        # hai nhóm là nhóm can thiệp và nhóm chứng (cùng tên mục «Can thiệp và nhóm chứng»), không phải phơi nhiễm
        a, b = _NHOM_SO_SANH["rct" if ma_bien_the(n) == "quasi_experimental" else n.thiet_ke]
        tu = BTTK.tu_doi_chung(n.meta)  # ca bắt chéo: so các cửa sổ của cùng một người, không có nhóm chứng
        if tu:
            a, b = tu["ca"], tu["chung"]
        ra.append(f"- Đo lường như nhau giữa {'các cửa sổ' if tu else 'các nhóm'}: {a} và {b} được thu thập bằng "
                  "cùng một phiếu (Phụ lục C), cùng định nghĩa biến (Phụ lục D) và theo cùng lịch thu thập.")
    elif n.thiet_ke != "sr_ma":
        # 11/12/2026 (YC-06, gộp mạng lưới): tổng quan hệ thống không có người tham gia — vai «phoi_nhiem» của gộp mạng
        # lưới là CỘT can thiệp của từng so sánh, không phải nhóm người; câu STROBE 8 «mọi người tham gia… cùng phiếu»
        # sai với tổng quan. Độ đồng nhất của trích xuất đã in ở «Bảo đảm chất lượng đo lường» (trích xuất kép).
        # 24/11/2026 (đề tài đối chứng công khai): cắt ngang có mục tiêu phân tích khai biến «phoi_nhiem» ⇒ bảng biến in
        # «Phơi nhiễm/nhóm so sánh» và STROBE 8 đòi tính tương đồng cách đo giữa các nhóm — dựng từ CHÍNH biến đã khai.
        pn = [_thuong(r.get("khai_niem")) for r in n.ma_tran if r.get("vai_tro") == "phoi_nhiem"
              and _co(r.get("khai_niem"))]
        if pn:
            ra.append(f"- Đo lường như nhau giữa các nhóm so sánh theo {'; '.join(dict.fromkeys(pn))}: mọi người "
                      "tham gia được thu thập bằng cùng một phiếu (Phụ lục C), cùng định nghĩa biến (Phụ lục D) "
                      "và theo cùng lịch thu thập.")
    return ra


def xu_ly_mat_theo_doi(n: "Nguon") -> List[str]:
    """STROBE 12d (thuần tập) / TRIPOD+AI: cách xử lý mất theo dõi ghép từ quyết định đã chốt — câu SAP nói thẳng về mất
    theo dõi/kiểm duyệt; tiêu chí loại liên quan thời gian theo dõi (G1); kết cục chính thiếu do mất theo dõi khi SAP §6
    đưa chính biến kết cục vào kế hoạch dữ liệu thiếu; phân tích độ nhạy theo thời gian theo dõi (SAP §9). Không có ⇒ ô
    trống."""
    if n.thiet_ke not in ("cohort", "prediction"):
        return []
    muc = muc_sap(n.sap_text)
    phan: List[str] = []
    for so in (4, 5, 6, 9):
        for nh, nd in muc.get(so, []):
            if re.search(r"mất theo dõi|mất dấu|kiểm duyệt|censor", f"{nh} {nd}", re.I):
                phan.append(_thuong(f"{nh}: {nd}" if nh and nh != "•" else nd))
    # chỉ tiêu chí loại VỀ thời gian theo dõi («Theo dõi <6 tháng») — không lấy «gãy xương trong 12 tháng trước ngày bắt
    # đầu theo dõi» (tiêu chí bệnh trước đó, chỉ tình cờ chứa chữ «theo dõi»)
    loai = [_thuong(x) for x in _danh_sach(n.g1.get("exclusion_criteria"))
            if re.match(r"(?:thời gian\s+)?theo dõi\s*(?:<|≤|dưới|ít hơn|không đủ|ngắn hơn)", x, re.I)
            or re.search(r"mất (?:theo dõi|dấu)", x, re.I)]
    if loai:
        phan.append("loại khỏi mẫu: " + "; ".join(loai))
    # 27/12/2026: tiêu chuẩn chọn đã đòi đủ các lần đo thì người bỏ lần sau không vào mẫu; viết «xử lý như dữ liệu
    # thiếu» là sai việc sẽ làm. «Lần khám» không tính: có mặt ở lần khám chưa phải đã có số đo
    du_lan_do = any(re.search(r"\b(?:hai|ba|bốn|năm|\d+) lần đo\b", str(x), re.I)
                    for x in _danh_sach(n.g1.get("inclusion_criteria")))
    if du_lan_do:
        phan.append("tiêu chuẩn chọn đòi đủ các lần đo, nên người không có lần đo sau không vào mẫu và được đếm ở "
                    "sơ đồ luồng")
    kc = [r.get("bien") for r in n.ma_tran if r.get("vai_tro") == "ket_cuc_chinh" and r.get("bien")]
    s6 = muc.get(6, []) if not du_lan_do else []
    chien_luoc = next((lam_sach(nd) for nh, nd in s6 if re.search(r"chiến lược", nh or "", re.I) and _co(nd)), "")
    if chien_luoc and kc and any(re.search(rf"\b{re.escape(b)}\b", n.sap_text) for b in kc) and any(
            re.search(rf"\b{re.escape(b)}\b", nd) for b in kc for _nh, nd in s6):
        phan.append("kết cục chính chưa xác định được do mất theo dõi trước thời điểm đánh giá được xử lý như dữ liệu "
                    f"thiếu theo kế hoạch ở trên ({_thuong(chien_luoc)})")
    phan += ["phân tích độ nhạy: " + _thuong(nd) for _nh, nd in muc.get(9, []) if re.search(r"theo dõi", nd, re.I)]
    phan = list(dict.fromkeys(x for x in phan if x))
    return [f"- Xử lý mất theo dõi: {'; '.join(phan)}." if phan else f"- Xử lý mất theo dõi: {CHAM}"]


def _g9(n: "Nguon") -> Dict[str, Any]:
    return _doc_json(n.out / "G9_PUBLICATION_READINESS.json")


def kinh_phi_tai_tro(n: "Nguon") -> str:
    """STROBE 22: nguồn kinh phí và vai trò của đơn vị tài trợ — khai báo của PI (G9 coi_funding, G7 funding_declared,
    kinh phí đã khai ở study_meta). Thiếu vai trò ⇒ ô trống."""
    cf = _g9(n).get("coi_funding") or {}
    g7 = (n.meta.get("gate_params") or {}).get("G7") or {}
    nguon = next((x for x in (cf.get("funding_statement"), g7.get("funding_declared"), n.meta.get("funding"))
                  if _co(x)), "")
    vai = cf.get("sponsor_role_statement")
    return (f"- Nguồn kinh phí và vai trò của đơn vị tài trợ: {_thuong(nguon) or CHAM}; "
            f"{_thuong(vai) if _co(vai) else CHAM}.")


def chia_se_tai_lieu(n: "Nguon") -> str:
    """RECORD 22.1: cách tiếp cận đề cương, dữ liệu và mã phân tích — khai báo của PI (G9 data_availability, G7
    data_sharing_statement). Không có ⇒ ô trống."""
    da = _g9(n).get("data_availability") or {}
    g7 = (n.meta.get("gate_params") or {}).get("G7") or {}
    noi = [_thuong(x) for x in (da.get("what_data"), da.get("access_criteria"), da.get("access_mechanism"),
                                da.get("available_from"), g7.get("data_sharing_statement")) if _co(x)]
    noi = list(dict.fromkeys(noi))
    return ("- Khả năng tiếp cận đề cương, dữ liệu và mã phân tích: " + ("; ".join(noi) + "." if noi else CHAM))


def _kiem_tra_tu_dien(n: "Nguon") -> Tuple[List[str], str]:
    """Phần kiểm tra số liệu ĐÃ có thật trong hồ sơ: (các mục đếm từ từ điển dữ liệu G5 — miền giá trị, trường bắt
    buộc, logic nhánh —, bước kiểm chứng nhập liệu đã chốt ở `_quy-trinh-du-lieu.csv`)."""
    td = n.tu_dien or []
    gioi_han = sum(1 for r in td if _co(r.get("Text Validation Min")) or _co(r.get("Text Validation Max")))
    bat_buoc = sum(1 for r in td if str(r.get("Required Field?") or "").strip().lower() in ("y", "yes"))
    nhanh = sum(1 for r in td if str(r.get("Branching Logic (Show field only if...)") or "").strip())
    kiem = ""
    try:
        import quy_trinh_du_lieu as QT  # noqa: PLC0415

        dong, _, _ = QT.doc_bang(n.out)
        kiem = next((lam_sach(r.get("gia_tri")) for r in dong or [] if r.get("muc") == "kiem_chung"), "")
    except Exception:  # noqa: BLE001 — chưa chốt quy trình dữ liệu: vẫn dựng được phần từ điển
        kiem = ""
    phan = ([f"miền giá trị hợp lệ của {gioi_han} biến"] if gioi_han else []) + (
        [f"{bat_buoc} mục bắt buộc phải điền"] if bat_buoc else []) + (
        [f"logic nhánh của {nhanh} trường"] if nhanh else [])
    return phan, kiem


def lam_sach_so_lieu(n: "Nguon") -> str:
    """RECORD 12.2: phương pháp làm sạch số liệu — đếm từ CHÍNH từ điển dữ liệu G5 (miền giá trị, trường bắt buộc, logic
    nhánh) mà công cụ làm sạch áp khi khoá dữ liệu, cộng bước kiểm chứng nhập liệu đã chốt
    (`_quy-trinh-du-lieu.csv`)."""
    phan, kiem = _kiem_tra_tu_dien(n)
    if not phan and not kiem:
        return f"- Làm sạch số liệu: {CHAM}"
    cau = ("trước khi khoá dữ liệu, kiểm tra " + ", ".join(phan) + " theo từ điển dữ liệu (Phụ lục D); giá trị ngoài "
           "phạm vi hoặc để trống được tạo truy vấn") if phan else ""
    # 01/12/2026 (TN-TT-03): cam kết vết thay đổi = đúng điều kiện cổng G5 đang chặn (g5_quality_gate: thiếu nhật ký
    # truy vấn, truy vấn chưa đóng hoặc mã băm nhật ký không khớp ⇒ không khoá được dữ liệu) — không hứa thêm điều gì
    vet = ("mọi truy vấn được ghi vào nhật ký truy vấn kèm trạng thái xử lý; dữ liệu chỉ được khoá khi mọi truy vấn đã "
           "đóng, nhật ký được lưu cùng hồ sơ khoá dữ liệu và có mã kiểm tra để phát hiện mọi sửa đổi về sau")
    return "- Làm sạch số liệu: " + "; ".join(x for x in (cau, _thuong(kiem), vet) if x) + "."


def nguon_so_lieu(n: "Nguon") -> List[str]:
    """Nguồn số liệu đã chốt, bỏ mục nằm trọn trong mục khác («Hồ sơ» khi đã có «Hồ sơ và phim X-quang»)."""
    ds = list(dict.fromkeys(x for x in _danh_sach(n.s("data_collection", "source")) if x))
    return [x for x in ds if not any(x != y and x.lower() in y.lower() for y in ds)]


def nguon_do_chinh(n: "Nguon") -> str:
    """Nguồn số liệu của các biến ĐƯỢC ĐO (01/12/2026, ma trận 8 nguyên tắc cột hợp lệ–tin cậy, TN-HL-03/06/11): nguồn
    đã chốt ở `data_collection.source`; chưa chốt thì công cụ của dòng kết cục/phơi nhiễm trong ma trận mục tiêu – biến.
    Người đọc tóm tắt, phần thiết kế và Hội đồng Đạo đức biết số liệu được đo từ đâu (Helsinki §26: phương pháp, thủ
    tục với người tham gia)."""
    ds = nguon_so_lieu(n)
    if not ds:
        ds = list(dict.fromkeys(
            lam_sach(r.get("cong_cu")) for r in (n.ma_tran or [])
            if (str(r.get("vai_tro") or "").startswith("ket_cuc") or r.get("vai_tro") == "phoi_nhiem")
            and _co(r.get("cong_cu"))))
    return "; ".join(x for x in ds if x)


def du_lieu_thuong_quy(n: "Nguon", van: str) -> bool:
    """Đề tài dùng dữ liệu thu thập thường quy (RECORD 2015) — cùng biểu thức với K17 để hai nơi không lệch nhau."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return KCM.co_dieu_kien(KCM.DU_LIEU_THUONG_QUY, van)


#: 08/12/2026 (biến thể chuỗi ca, lượt trọn vòng 5 — đề tài HỖN HỢP: nhóm nghiên cứu thu mới + khai thác dữ liệu có sẵn,
#: vd C1a «phiếu khảo sát người bệnh» + «lớp dữ liệu HIS/eHospital»). RECORD 2015 áp cho PHẦN dữ liệu thường quy, không
#: cho phần nhóm tự thu. Bản cũ viết MỌI nguồn đã chốt là «được ghi nhận cho mục đích lâm sàng, không được thu thập cho
#: câu hỏi nghiên cứu này» — sai với phiếu khảo sát do chính nhóm phát — và đếm «hồ sơ», bỏ «người từ chối», cho đề tài
#: tuyển người tiến cứu. Nguồn CÓ SẴN: tên nguồn khớp biểu thức dữ liệu thường quy của K17 hoặc gọi tên hệ thống/hồ sơ
#: lâm sàng có sẵn. Nguồn THU MỚI: tên nguồn khớp biểu thức khảo sát của K17 (phiếu tự điền, bảng hỏi, phỏng vấn…) hoặc
#: nói thu mới/đo trực tiếp — và không phải nguồn có sẵn.
_NGUON_CO_SAN = r"eHospital|hồ sơ|bệnh án|sổ (khám|theo dõi|đăng ký)|đơn thuốc|cấp phát"
_NGUON_THU_MOI = r"thu mới|đo trực tiếp|phiếu (khảo sát|điều tra)"


def _hoi_cuu_thu_cap(n: "Nguon") -> bool:
    """G2 đã chốt đề tài hồi cứu trên dữ liệu thứ cấp (không tuyển người mới) ⇒ mọi nguồn số liệu là dữ liệu có sẵn."""
    g2 = ((n.meta or {}).get("gate_params") or {}).get("G2") or {}
    return str(g2.get("recruitment_mode") or "").strip() == "RETROSPECTIVE_SECONDARY_DATA"


def _tuyen_nguoi(n: "Nguon") -> bool:
    """Đề tài TUYỂN NGƯỜI (người có thể từ chối): G2 chốt tuyển người tham gia mới, hoặc có nguồn số liệu thu mới."""
    g2 = ((n.meta or {}).get("gate_params") or {}).get("G2") or {}
    if str(g2.get("recruitment_mode") or "").strip() == "PROSPECTIVE_NEW_PARTICIPANTS":
        return True
    return bool(phan_nguon_thuong_quy(n)[1])


def phan_nguon_thuong_quy(n: "Nguon") -> Tuple[Optional[List[str]], List[str]]:
    """(nguồn dữ liệu thường quy, nguồn thu mới) trong các nguồn số liệu đã chốt (`nguon_so_lieu`).

    * Đề tài hồi cứu trên dữ liệu thứ cấp, hoặc không nguồn nào là thu mới ⇒ mọi nguồn là thường quy (như trước).
    * Có nguồn thu mới ⇒ chỉ các nguồn nhận diện được là có sẵn; không nhận diện được nguồn nào ⇒ ``None`` — câu RECORD
      để ô trống cho chủ nhiệm, không khẳng định nguồn nào «không được thu thập cho câu hỏi nghiên cứu»."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    ds = nguon_so_lieu(n)
    if _hoi_cuu_thu_cap(n):
        return ds, []
    co_san = re.compile(KCM.DU_LIEU_THUONG_QUY + "|" + _NGUON_CO_SAN, re.IGNORECASE)
    thu_moi = re.compile(KCM.KHAO_SAT + "|" + _NGUON_THU_MOI, re.IGNORECASE)
    moi = [x for x in ds if not co_san.search(x) and thu_moi.search(x)]
    if not moi:
        return ds, []
    return ([x for x in ds if co_san.search(x)] or None), moi


def _ten_nguon_thuong_quy(n: "Nguon") -> str:
    """Tên các nguồn dữ liệu thường quy cho câu RECORD; đề tài hỗn hợp không nhận diện được nguồn có sẵn ⇒ ô trống."""
    tq, _moi = phan_nguon_thuong_quy(n)
    return CHAM if tq is None else "; ".join(_thuong(x) for x in tq)


DAU_CHON_THUONG_QUY = "@@CHON_QUAN_THE_THUONG_QUY@@"
#: lý do loại/tiêu chuẩn loại trừ nói về ĐỘ SẴN CÓ hay CHẤT LƯỢNG của dữ liệu (không có số đo, số đo không hợp lệ, kết
#: quả không xác định, hồ sơ thiếu/trùng, mất dấu) — khác tiêu chuẩn lâm sàng («không đủ tiêu chuẩn», «thiếu máu»,
#: «không có điện thoại» không phải lọc dữ liệu)
_DL = r"(dữ liệu|số liệu|kết cục|kết quả|thông tin|số đo|xét nghiệm|hồ sơ|giá trị|tiêu chuẩn tham chiếu)"
_LOC_DU_LIEU_RE = re.compile(r"\bthiếu " + _DL + r"|\bkhông (đủ|có) " + _DL + r"|\bkhông (đo|làm|xác định|đọc|ghép|tìm)"
                             r"\b|hợp lệ|trùng lặp|mất (theo dõi|dấu|liên lạc)", re.IGNORECASE)


def so_do_chon(n: "Nguon") -> Tuple[List[str], List[str]]:
    """(các bước chính, các lý do loại) của sơ đồ chọn CỦA ĐỀ TÀI: sổ `SO_DO_LUONG_<mã>.csv` khi đã có, không thì khuôn
    sơ đồ của thiết kế (`ve_bieu_do.mau_so_do_luong`, khuôn hồ sơ có sẵn theo `la_hoi_cuu`) — đúng các hộp G6 vẽ ở
    Hình sơ đồ chọn. Chỉ lấy NHÃN bước và nhãn lý do; không lấy số."""
    import csv  # noqa: PLC0415

    import ve_bieu_do as VB  # noqa: PLC0415

    p = n.out / f"SO_DO_LUONG_{n.study}.csv"
    hang: List[Dict[str, str]] = []
    if p.is_file():
        with p.open(encoding="utf-8", newline="") as fh:
            hang = list(csv.DictReader(fh))
    else:
        # 05/12/2026: biến thể có khuôn sơ đồ riêng (trước–sau: «không có lần đo sau») ⇒ đúng khuôn G6 sẽ tạo
        # (`hinh_g6._so_do_luong` đọc `bien_the_thiet_ke.thiet_ke_hinh`), không khuôn của mã chuỗi
        import bien_the_thiet_ke as BT  # noqa: PLC0415

        tk = BT.thiet_ke_hinh(n.meta) or n.thiet_ke
        try:
            hang = VB.mau_so_do_luong(tk, hoi_cuu=VB.la_hoi_cuu(n.meta), ghep_cap=VB.ghep_cap_luong(tk, n.meta),
                                      bien_the=BT.mau_so_do_luong(n.meta))
        except SystemExit:  # thiết kế chưa có khuôn sơ đồ
            hang = []
    # 05/12/2026: sổ CÓ NHÁNH (CONSORT, bệnh–chứng, ITS trước/sau can thiệp) — bước thứ i của các nhánh gộp thành MỘT
    # bước («điểm thời gian trước can thiệp / điểm thời gian sau can thiệp»). Trước đó gộp trùng theo thứ tự gặp nên
    # bước đầu của nhánh sau đứng SAU «đưa vào phân tích» của nhánh đầu (chuỗi bước sai thứ tự).
    truc: List[str] = []
    theo_nhanh: Dict[str, List[str]] = {}
    for r in hang:
        b = lam_sach(r.get("buoc"))
        if r.get("loai") == "chinh" and b:
            (theo_nhanh.setdefault(str(r.get("nhanh") or "").strip(), []) if str(r.get("nhanh") or "").strip()
             else truc).append(b)
    cot = list(theo_nhanh.values())
    # phần sau dấu « / » viết thường chữ đầu (câu dùng nhãn giữa dòng: «… / điểm thời gian sau can thiệp»)
    gop = [" / ".join(x if j == 0 else _nhan_giua_cau(x)
                      for j, x in enumerate(dict.fromkeys(c[i] for c in cot if i < len(c))))
           for i in range(max(map(len, cot), default=0))]
    chinh = list(dict.fromkeys(truc + gop))
    ly_do = list(dict.fromkeys(lam_sach(x.split(":")[0]) for r in hang if r.get("loai") in ("loai", "ghi_nhan")
                               for x in str(r.get("ly_do") or "").split(";") if lam_sach(x.split(":")[0])))
    return chinh, ly_do


def chon_quan_the_thuong_quy(n: "Nguon", van: str) -> List[str]:
    """RECORD 2015 mục 13.1 (22/11/2026, giả lập 8 kịch bản nền: chẩn đoán và dự báo thiếu mục này): đề tài dùng dữ liệu
    thường quy ⇒ kế hoạch mô tả chọn quần thể, gồm lọc theo độ sẵn có và chất lượng dữ liệu — lấy từ quyết định đã chốt:
    nguồn số liệu (G1), tiêu chuẩn loại trừ nói về dữ liệu, lý do loại trên sơ đồ chọn của đề tài (`so_do_chon`). Cùng
    cách đề tài thật hồi cứu HIS viết («Sơ đồ chọn: … số bị loại theo từng lý do …»). Không có điều kiện lọc nào về dữ
    liệu ⇒ ô trống (không chèn câu chung). Đo trên TOÀN văn bằng cùng biểu thức với K17 (thay ở `dung_de_cuong`)."""
    van = van.replace(DAU_CHON_THUONG_QUY, "")
    if n.thiet_ke in ("sr_ma", "qualitative") or not du_lieu_thuong_quy(n, van):
        return []
    loai_tru = [_thuong(x) for x in _danh_sach(n.g1.get("exclusion_criteria") or n.s("population", "exclusion"))]
    chinh, ly_do = so_do_chon(n)
    loc: List[str] = []
    for x in loai_tru + [_thuong(y) for y in ly_do]:
        if _LOC_DU_LIEU_RE.search(x) and x.lower() not in {y.lower() for y in loc}:
            loc.append(x)
    if not loc:
        return [f"- Lọc theo độ sẵn có và chất lượng dữ liệu khi chọn quần thể: {CHAM}"]
    nguon = _ten_nguon_thuong_quy(n)  # 08/12/2026: đề tài hỗn hợp chỉ gọi tên nguồn có sẵn, không gọi phiếu thu mới
    ra = ["- Chọn quần thể từ dữ liệu thường quy" + (f" ({nguon})" if nguon else "") + ": áp tiêu chuẩn lựa chọn và "
          "loại trừ ở mục đối tượng nghiên cứu, rồi lọc theo độ sẵn có và chất lượng dữ liệu — " + "; ".join(loc) + "."]
    if chinh:
        import bien_the_thiet_ke as BT  # noqa: PLC0415

        # 05/12/2026: chuỗi thời gian ngắt quãng đếm điểm thời gian của chuỗi tổng hợp, không đếm người
        doi = "điểm thời gian" if BT.thiet_ke_hinh(n.meta) == "its" else "người"
        ra.append(f"- Sơ đồ chọn ghi số {doi} ở từng bước (" + " → ".join(_thuong(c) for c in chinh)
                  + ") và số bị loại theo từng lý do.")
    return ra


def _mo_ta_chon_mau(n: "Nguon") -> str:
    ma = [str(x) for x in (n.g1.get("sampling_design") or [])]
    if "toan_bo" in ma:
        return "lấy toàn bộ đối tượng đủ tiêu chuẩn trong thời gian nghiên cứu"
    if any("ngau_nhien" in x or "ngẫu nhiên" in x for x in ma):
        return "chọn ngẫu nhiên từ khung mẫu"
    khac = [x.split(":", 1)[1].strip() for x in ma if x.startswith("khac:") and "không áp dụng" not in x]
    return khac[0] if khac else ""


DAU_THUONG_QUY = "@@HE_QUA_DU_LIEU_THUONG_QUY@@"


def he_qua_thuong_quy(n: "Nguon", van: str) -> List[str]:
    """RECORD 19.1 — chỉ khi đề tài dùng dữ liệu thu thập thường quy (đo trên TOÀN văn bằng cùng biểu thức với K17):
    nguồn dữ liệu đã chốt, biến xác định bằng mã chẩn đoán/đơn thuốc (nếu văn bản có), dữ liệu thiếu, nhiễu chưa đo."""
    if n.thiet_ke in ("sr_ma", "qualitative") or not du_lieu_thuong_quy(n, van.replace(DAU_THUONG_QUY, "")):
        return []
    # 08/12/2026: đề tài hỗn hợp — chỉ nguồn có sẵn mang hệ quả này; phiếu nhóm tự thu không «được ghi nhận cho mục đích
    # lâm sàng». Không nhận diện được nguồn có sẵn ⇒ ô trống (`phan_nguon_thuong_quy`)
    nguon = _ten_nguon_thuong_quy(n)
    ma = [r for r, bt in (("mã chẩn đoán", r"\bICD"), ("đơn thuốc", r"đơn thuốc|cấp phát")) if re.search(bt, van)]
    # 01/12/2026 (K20 TN-HL-10): sai lệch phân loại được NÊU thì phải kèm biện pháp — chỉ nêu biện pháp ĐÃ có thật trong
    # hồ sơ (kiểm tra theo từ điển dữ liệu ở Phụ lục D, bước kiểm chứng nhập liệu đã chốt); không có ⇒ không bịa, câu
    # giữ nguyên và K20 chỉ ra ô thiếu biện pháp.
    phan, kiem = _kiem_tra_tu_dien(n)
    bp = "; ".join(x for x in ((("kiểm tra " + ", ".join(phan) + " theo từ điển dữ liệu (Phụ lục D) trước khi khoá dữ "
                                 "liệu") if phan else ""), _thuong(kiem)) if x)
    giam = f" (giảm thiểu bằng {bp})" if bp else ""
    return ["- Hệ quả của dữ liệu thu thập thường quy: dữ liệu " + (f"từ {nguon} " if nguon else "")
            + "được ghi nhận cho mục đích lâm sàng, không được thu thập cho câu hỏi nghiên cứu này, nên có thể "
            + ("phân loại sai các biến xác định bằng " + " và ".join(ma) + giam + ", " if ma
               else "phân loại sai" + giam + ", ")
            + "có dữ liệu thiếu ở các biến ghi chép không đầy đủ (xử lý theo kế hoạch dữ liệu thiếu) và nhiễu chưa đo "
              "được do các yếu tố không được ghi trong hồ sơ."]


def han_che_suy_rong(n: "Nguon") -> List[str]:
    """STROBE 19/21 · RECORD 19.1: hạn chế (PI khai ở study_meta/StudySpec), sai lệch kèm chiều ảnh hưởng (bảng ở mục
    sai số), hệ quả của dữ liệu thường quy (dấu `DAU_THUONG_QUY`, thay ở `dung_de_cuong` khi đã có toàn văn), phạm vi
    suy rộng (quần thể · nơi · cách chọn mẫu đã chốt)."""
    ra: List[str] = []
    hc = n.meta.get("limitations") or n.s("bias", "limitations")
    if _co(hc):
        ra.append(f"- Hạn chế đã xác định: {_thuong(n.td.thay(str(hc)))}.")
    # 22/11/2026 (GRAMMS 2008 mục 5): đề tài hỗn hợp — hạn chế phát sinh do kết hợp hai cấu phần, PI khai ở tích hợp
    hc_hh = _hh().tich_hop(n.meta).get("han_che")
    if _co(hc_hh):
        ra.append(f"- {_cau(n.td.thay(str(hc_hh)))}")
    if any(isinstance(x, dict) and _co(x.get("chieu")) for x in (n.g1.get("bias_controls") or [])):
        ra.append("- Sai lệch và chiều ảnh hưởng dự kiến: các nguồn sai lệch, chiều tác động có thể có lên ước lượng "
                  "và biện pháp khống chế đã nêu ở bảng của mục sai số; kết quả được diễn giải có tính đến các "
                  "chiều lệch này.")
    ra.append(DAU_THUONG_QUY)
    pop = _thuong(n.g1.get("population") or n.s("population", "description"))
    noi = _thuong(n.g1.get("setting") or n.s("design", "setting"))
    if n.thiet_ke == "sr_ma":
        # 11/12/2026 (YC-06): mức áp dụng theo đúng khung chấm của biến thể — gộp mạng lưới chấm bằng CINeMA
        # (PRISMA-NMA; Nikolakopoulou 2020, PMID 32243458), tổng quan phạm vi không chấm mức chắc chắn (PRISMA-ScR bỏ
        # mục đó)
        ap = {"network_meta_analysis": "độ tin cậy của chứng cứ theo CINeMA cho từng so sánh là một căn cứ khi cân "
                                       "nhắc áp dụng vào thực hành, cùng với cân bằng lợi ích và tác hại",
              "scoping_review": "tổng quan phạm vi mô tả chứng cứ đang có và khoảng trống, không đánh giá hiệu quả nên "
                                "không dùng làm căn cứ áp dụng một can thiệp"}.get(
            ma_bien_the(n), "mức chắc chắn của bằng chứng theo GRADE là một căn cứ khi cân nhắc áp dụng vào thực "
                             "hành, cùng với cân bằng lợi ích và tác hại")
        ra.append(f"- Phạm vi suy rộng: kết luận áp dụng cho quần thể của các nghiên cứu được gộp ({pop or CHAM}); "
                  f"{ap}.")
    elif n.thiet_ke == "qualitative":
        ra.append(f"- Phạm vi suy rộng: kết quả định tính không nhằm suy rộng thống kê; tính chuyển giao sang bối cảnh "
                  f"khác dựa trên mô tả chi tiết người tham gia ({pop or CHAM}) và bối cảnh ({noi or CHAM}).")
    elif pop or noi:
        cm = _mo_ta_chon_mau(n)
        ra.append(f"- Phạm vi suy rộng: kết quả phản ánh {pop or CHAM} tại {noi or CHAM}" + (f" ({cm})" if cm else "")
                  + "; áp dụng cho cơ sở hoặc quần thể khác cần cân nhắc khác biệt về đặc điểm người bệnh và cách "
                    "chăm sóc.")
    else:
        ra.append(f"- Phạm vi suy rộng: {CHAM}")
    return ra


def ban_luan_du_kien(n: "Nguon", dong_chuong: Sequence[str], so: int) -> List[str]:
    """STROBE 18: khung bàn luận theo TỪNG mục tiêu — nêu đúng bảng/biểu đồ trả lời mục tiêu đó (chú thích «(Mục tiêu
    k)» của khung biểu bảng) và tài liệu đã dẫn ở bằng chứng nền (G1 evidence_summary/background_problem); ý bàn luận
    chính để chủ nhiệm bổ sung."""
    ra = [f"## 5.{so}. Dự kiến bàn luận", ""]
    nen = " ".join(str(n.g1.get(k) or "") for k in ("evidence_summary", "background_problem", "knowledge_gap"))
    so_tl = sorted({n.td.thu_tu.index(p) + 1 for p in re.findall(r"\d{5,9}", nen) if p in n.td.thu_tu})
    ref = ("[" + ", ".join(map(str, so_tl)) + "]") if so_tl else ""
    for k, ten in enumerate(_muc_tieu(n), 1):
        bb = [f"{m.group(1)} {m.group(2)}" for d in dong_chuong
              for m in [re.match(r"^\*\*(Bảng|Hình|Biểu đồ) (5\.\d+)\. (.+)\*\*$", d.strip())]
              if m and re.search(rf"\(Mục tiêu {k}(?!\d)", m.group(3))]
        ra += [f"### 5.{so}.{k}. Bàn luận theo mục tiêu {k}", "",
               f"Bàn luận kết quả trả lời mục tiêu {k} ({_thuong(ten).rstrip('.')})"
               + (f", trình bày ở {', '.join(bb)}" if bb else "")
               + ": so sánh với các nghiên cứu trong nước và quốc tế đã tổng quan" + (f", trước hết là {ref}" if ref
                                                                                     else "")
               + ", nêu điểm giống, điểm khác và lý giải sự khác biệt; diễn giải ý nghĩa của kết quả đối với thực hành "
                 "tại đơn vị.", "", f"Các ý bàn luận chính do chủ nhiệm bổ sung: {CHAM}", ""]
    # 16/12/2026 (SQUIRE 2.0 mục 13e, 15e, 17b — K17 chấm ở Dự kiến kết quả/bàn luận): hệ quả ngoài ý muốn, chi phí và
    # tính bền vững của biến thể khai `muc_tai_ban_luan` — một tiểu mục sau các mục tiêu
    rieng = dong_muc_bien_the(n, "muc_tai_ban_luan")
    if rieng:
        ra += [f"### 5.{so}.{len(_muc_tieu(n)) + 1}. Nội dung bàn luận riêng của thiết kế", ""] + rieng + [""]
    return ra


# ═══════════════════════ khai báo theo chuẩn của từng thiết kế (22/11/2026 — gỡ miễn chặn K17) ═══════════════════════
# Bộ sinh viết ĐỦ mục SPIRIT 2025 (RCT), PRISMA-P 2015 (tổng quan), STARD 2015 (chẩn đoán), TRIPOD+AI 2024 (dự báo),
# CHEERS 2022 (kinh tế) và phần mở rộng CONSORT cho thử nghiệm cụm/không kém hơn — từ quyết định ĐÃ CHỐT ở G1/G3/G4/
# G7/G9 và lời khai của chủ nhiệm trong study_meta. Thiếu lời khai ở thiết kế mà chuẩn đòi ⇒ dòng nhãn + ô «………» (K17
# vẫn báo thiếu đúng mục); thiết kế khác chỉ in khi đã khai. Không câu nào dựng thay quyết định của người.
_KHUNG_SO_SANH = {"superiority": "vượt trội (superiority)", "non_inferiority": "không kém hơn (non-inferiority)",
                  "equivalence": "tương đương (equivalence)",
                  # 15/12/2026 (thí điểm/khả thi — G3 khung `descriptive_precision`): thử nghiệm ước lượng chỉ số theo
                  # độ chính xác, không kiểm định giả thuyết so sánh (SPIRIT 2025 mục 12; Thabane 2010, PMID 20053272).
                  # Trước ngày này đề cương thí điểm in «- Khung so sánh: ………» ⇒ K17 SPIRIT 2025 mục 12 thiếu.
                  "descriptive_precision": "thăm dò ước lượng (exploratory) — ước lượng theo độ chính xác, không kiểm "
                                           "định giả thuyết so sánh giữa nhóm"}


def _khai(n: "Nguon", *khoa: str) -> Any:
    """Giá trị khai đầu tiên có mặt: `gate_params.G1.<khoá>` rồi `study_meta.<khoá>` (đặc tả chủ nhiệm khai ở G10)."""
    for k in khoa:
        for v in (n.g1.get(k), n.meta.get(k)):
            if _co(v):
                return v
    return None


def _cau_gioi(n: "Nguon", cho: str) -> List[str]:
    """Đoạn văn về giới tính đặt ở `cho` (SAGER 2016 — `gioi_tinh_sager.cau_de_cuong`); không còn thiếu câu nào ⇒ []."""
    muc = (getattr(n, "gioi", None) or {}).get(cho) or []
    van = " ".join(_cau(n.td.thay(c)) if c else f"{nhan}: {CHAM}" for nhan, c in muc)
    return [van, ""] if van else []


def _dong_gioi(n: "Nguon", cho: str, nhan: str) -> List[str]:
    """Như `_cau_gioi`, in thành một gạch đầu dòng mang nhãn chung `nhan`; mỗi ô trống đứng riêng một dòng."""
    muc = (getattr(n, "gioi", None) or {}).get(cho) or []
    van = " ".join(_cau(n.td.thay(c)) for _nhan, c in muc if c)
    return ([f"- {nhan}: {van}"] if van else []) + [f"- {nh}: {CHAM}" for nh, c in muc if not c]


def _dong_khai(n: "Nguon", nhan: str, v: Any, bat_buoc: bool) -> List[str]:
    """«- <nhãn>: <câu>» khi đã khai; chưa khai ⇒ ô «………» nếu chuẩn của thiết kế đòi, không thì bỏ dòng."""
    if _co(v):
        return [f"- {nhan}: {_cau(n.td.thay(str(v)) if isinstance(v, str) else v)}"]
    return [f"- {nhan}: {CHAM}"] if bat_buoc else []


def khung_so_sanh(n: "Nguon") -> str:
    """Khung so sánh của thử nghiệm (SPIRIT 2025 mục 12) từ loại giả thuyết đã chốt ở G3 (dự phòng: G0 test_type)."""
    gt = str(n.g3.get("hypothesis_type") or n.g3cp.get("hypothesis_type") or n.g0.get("test_type") or "")
    return _KHUNG_SO_SANH.get(gt.strip().lower(), "")


def la_thu_nghiem_cum(n: "Nguon") -> bool:
    """Thử nghiệm ngẫu nhiên theo cụm: G3 đã chốt ICC và cỡ cụm (hoặc hiệu ứng thiết kế > 1)."""
    if n.thiet_ke != "rct":
        return False
    de = n.g3cp.get("design_effect")
    return (n.g3.get("icc") is not None and n.g3.get("cluster_size") is not None) or (
        isinstance(de, (int, float)) and float(de) > 1)


def co_dinh_nghia_ton_hai(n: "Nguon") -> bool:
    """SAP §15 đã khoá định nghĩa tổn hại (thử nghiệm)."""
    return any(re.search(r"định nghĩa tổn hại", (nh or "") + " " + nd[:40], re.IGNORECASE) and _co(nd)
               for nh, nd in muc_sap(n.sap_text).get(15, []))


def nguoi_bao_dam_tong_quan(n: "Nguon") -> str:
    """PRISMA-P mục 3b: người bảo đảm của tổng quan — lời khai `review_guarantor`, không thì tác giả mà phiếu liêm chính
    G9 ghi là guarantor (`authorship.guarantor_author_ref` «AUTHOR-0k» ⇒ tác giả thứ k trong danh sách tác giả G7)."""
    v = _khai(n, "review_guarantor")
    if _co(v):
        return lam_sach(v)
    ref = str((_g9(n).get("authorship") or {}).get("guarantor_author_ref") or "")
    m = re.fullmatch(r"AUTHOR-0*(\d+)", ref.strip())
    tac_gia = str(((n.meta.get("gate_params") or {}).get("G7") or {}).get("authors") or "")
    ds = [x.strip() for x in re.split(r"\s*·\s*", re.split(r"\s+[—–]\s+", tac_gia)[0]) if x.strip()]
    if m and 0 < int(m.group(1)) <= len(ds):
        return lam_sach(ds[int(m.group(1)) - 1])
    return ""


def _g1(n: Nguon, k: str) -> str:
    # 17/11/2026: trường G1 do PI viết có thể chứa trích dẫn liền («KDIGO 2024 (PMID 38490803)») ⇒ đổi thành số
    # Vancouver khi PMID đã qua A12, bỏ khi chưa (đề cương nộp không in PMID thô — K6, đo trên BTM).
    v = n.g1.get(k)
    return lam_sach(n.td.thay(str(v)) if isinstance(v, str) else v)


#: Nhãn mục so sánh theo biến thể thiết kế (04/12/2026): bậc thang so sánh GIAI ĐOẠN can thiệp với giai đoạn chứng
#: trong cùng cụm — không có «nhóm» người cố định (CONSORT-SW mục 5 «điều kiện can thiệp/điều kiện chứng»).
_NHAN_SO_SANH = {"": ("Can thiệp và nhóm chứng", "Nhóm can thiệp", "Nhóm chứng", "Lý do chọn nhóm chứng"),
                 "stepped_wedge": ("Can thiệp và điều kiện chứng", "Điều kiện can thiệp",
                                   "Điều kiện chứng", "Lý do chọn điều kiện chứng")}
# bắt chéo (04/12/2026): mỗi người nhận CẢ HAI điều kiện theo trình tự — cũng không có «nhóm» nhận riêng một can thiệp
# (CONSORT mở rộng cho thử nghiệm bắt chéo 2019, mục 5)
_NHAN_SO_SANH["crossover"] = _NHAN_SO_SANH["stepped_wedge"]
# loạt N-of-1 (11/12/2026, YC-06): mỗi người nhận cả hai điều kiện qua nhiều chu kỳ (CENT 2015 mục 5)
_NHAN_SO_SANH["n_of_1"] = _NHAN_SO_SANH["stepped_wedge"]


def co_mau_bien_the_dung(n: "Nguon") -> bool:
    """G3 đã tính N bằng bộ tính của biến thể thiết kế (checkpoint `bien_the_co_mau` có N, không lỗi)."""
    bt = n.g3cp.get("bien_the_co_mau")
    return isinstance(bt, dict) and not bt.get("loi") and bool(bt.get("n"))


def don_vi_khu_vuc(n: "Nguon") -> bool:
    """17/12/2026 (loại 11/23, nghiên cứu sinh thái): G3 tính N bằng bộ tính biến thể với đơn vị là KHU VỰC (`don_vi`
    «khu_vuc») — cỡ mẫu, sơ đồ chọn nói «khu vực», không «người». Nguồn rút gọn không có checkpoint G3 (gọi từ
    `dem_khong_tham_gia` với nguồn chỉ có thiết kế) ⇒ không phải khu vực."""
    if not isinstance(getattr(n, "g3cp", None), dict):
        return False
    return co_mau_bien_the_dung(n) and n.g3cp["bien_the_co_mau"].get("don_vi") == "khu_vuc"


def ma_bien_the(n: "Nguon") -> str:
    """Mã biến thể thiết kế đề tài khai (thuộc sổ VÀ chạy trên đúng mã chuỗi) — rỗng khi không có."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    meta = getattr(n, "meta", None)
    bt = BTTK.tra(meta)
    return str(BTTK.khoi(meta).get("ma") or "") if bt and n.thiet_ke in bt.get("ma_chuoi", ()) else ""


def cau_phan_bo(n: "Nguon") -> str:
    """Câu «ai được phân bổ ngẫu nhiên» ở mục chọn mẫu của thử nghiệm (04/12/2026). Bản cũ luôn ghi «người tham gia …
    phân bổ ngẫu nhiên vào hai nhóm» — sai với thử nghiệm cụm (ngẫu nhiên hoá CỤM) và bậc thang (không ngẫu nhiên
    hoá người; người tham gia nhận điều kiện của giai đoạn cụm đang ở)."""
    if ma_bien_the(n) == "crossover":
        return ("Người tham gia đủ tiêu chuẩn và đồng ý tham gia được phân bổ ngẫu nhiên vào một trong hai trình tự "
                "can thiệp (điều kiện can thiệp ở giai đoạn 1 rồi điều kiện chứng ở giai đoạn 2, hoặc ngược lại); mỗi "
                "người nhận cả hai điều kiện nên là đối chứng của chính mình (mục ngẫu nhiên hoá dưới đây).")
    if ma_bien_the(n) == "n_of_1":
        # 11/12/2026 (YC-06): loạt N-of-1 không chia người vào nhóm — ngẫu nhiên hoá THỨ TỰ hai điều kiện trong từng chu
        # kỳ của từng người (CENT 2015 mục 8a)
        return ("Người tham gia đủ tiêu chuẩn và đồng ý tham gia không được chia vào nhóm: mỗi người nhận cả hai điều "
                "kiện qua các chu kỳ, thứ tự hai điều kiện trong từng chu kỳ được phân bổ ngẫu nhiên (mục ngẫu nhiên "
                "hoá dưới đây).")
    if ma_bien_the(n) == "stepped_wedge":
        return ("Người tham gia không được phân bổ ngẫu nhiên từng người: mỗi người nhận điều kiện (can thiệp hay "
                "chứng) theo giai đoạn mà cụm của mình đang ở tại thời điểm vào nghiên cứu; thứ tự chuyển sang can "
                "thiệp của các cụm được ngẫu nhiên hoá (mục ngẫu nhiên hoá dưới đây).")
    if la_thu_nghiem_cum(n):
        return ("Đơn vị ngẫu nhiên hoá là cụm: các cụm được phân bổ ngẫu nhiên vào hai nhánh, người tham gia nhận "
                "điều kiện của cụm mình (mục ngẫu nhiên hoá dưới đây).")
    return ("Người tham gia đủ tiêu chuẩn và đồng ý tham gia được phân bổ ngẫu nhiên vào hai nhóm (mục ngẫu nhiên hoá "
            "dưới đây).")


def so_do_bac_thang(so_cum: Any, so_buoc: Any, nhan: Optional[str] = "Bảng 4.1") -> List[str]:
    """Bảng sơ đồ thiết kế bậc thang (CONSORT-SW mục 3a «vẽ sơ đồ thiết kế») từ số cụm và số bước đã khai ở
    `co_mau.tham_so` — mỗi trình tự chuyển sang can thiệp ở đầu một giai đoạn và duy trì tới hết; số cụm chia đều,
    phần dư dồn cho các trình tự đầu. Thiếu hoặc sai số ⇒ [] (không vẽ sơ đồ bịa). `nhan` là số bảng của tài liệu
    (05/12/2026: bản thảo G7 dùng lại bảng này với `nhan=None` — không chen «Bảng 4.1» của đề cương vào chuỗi đánh số
    bảng của bài báo)."""
    try:
        cum, buoc = int(so_cum), int(so_buoc)
    except (TypeError, ValueError):
        return []
    if buoc < 1 or cum < buoc:
        return []
    chia = [cum // buoc + (1 if i < cum % buoc else 0) for i in range(buoc)]
    dau = "| Trình tự (số cụm) | " + " | ".join(f"Giai đoạn {j}" for j in range(buoc + 1)) + " |"
    # ô ghi chữ đầy đủ (không «C/CT»: chữ viết tắt mới phải vào danh mục chữ viết tắt của đề cương)
    dong = ["", f"**{nhan + '. ' if nhan else ''}Sơ đồ thiết kế bậc thang: {buoc} trình tự × {buoc + 1} giai đoạn, "
                f"{cum} cụm — điều kiện của từng trình tự ở mỗi giai đoạn**", "", dau, "|" + "---|" * (buoc + 2)]
    for i in range(buoc):
        o = ("Can thiệp" if j > i else "Chứng" for j in range(buoc + 1))
        dong.append(f"| {i + 1} ({chia[i]} cụm) | " + " | ".join(o) + " |")
    return dong + [""]


def so_do_bat_cheo(n_phan_tich: Any = None) -> List[str]:
    """Bảng sơ đồ thiết kế bắt chéo hai trình tự × hai giai đoạn (CONSORT mở rộng cho thử nghiệm bắt chéo 2019 mục 3a:
    đặc điểm thiết kế gồm trình tự, giai đoạn, rửa thải). `n_phan_tich` là số người phân tích được G3 đã chốt bằng bộ
    tính (chẵn, phân bổ 1:1) — vắng hoặc lẻ ⇒ không ghi số người mỗi trình tự (không chia bịa). Độ dài giai đoạn và
    rửa thải nằm ở lời khai PI phía trên bảng, bảng không chép lại số."""
    try:
        moi = int(n_phan_tich) // 2 if int(n_phan_tich) > 0 and int(n_phan_tich) % 2 == 0 else None
    except (TypeError, ValueError):
        moi = None
    so = f" ({moi} người phân tích được)" if moi else ""
    return ["", "**Bảng 4.1. Sơ đồ thiết kế bắt chéo: 2 trình tự × 2 giai đoạn, rửa thải giữa hai giai đoạn — điều "
                "kiện của từng trình tự ở mỗi giai đoạn**", "",
            "| Trình tự | Giai đoạn 1 | Giữa hai giai đoạn | Giai đoạn 2 |", "|---|---|---|---|",
            f"| 1 — can thiệp trước{so} | Điều kiện can thiệp | Rửa thải | Điều kiện chứng |",
            f"| 2 — chứng trước{so} | Điều kiện chứng | Rửa thải | Điều kiện can thiệp |", ""]


# Mục của sổ biến thể thuộc PHÂN TÍCH (mô hình, hiệu chỉnh, tổng hợp…): in ở phần «Xử lý và phân tích số liệu» qua bản
# chép §18 của SAP đã khoá (CONSORT-SW 12a đòi ở phần phân tích), không in ở 4.1 — tránh lặp cùng một nội dung hai nơi.
_MUC_PHAN_TICH_BIEN_THE = frozenset({"mo_hinh", "phuong_phap_chinh", "tong_hop", "hieu_chinh", "tu_tuong_quan",
                                     "xep_hang", "khong_nhat_quan", "mau_thuan", "do_chac_chan",
                                     "hoi_quy_trung_binh"})


def _muc_phan_tich(bt: Dict[str, Any]) -> frozenset:
    """Mục của biến thể in ở phần PHÂN TÍCH (qua bản chép §18 SAP) thay vì 4.1: tập chung + mục biến thể tự khai
    `muc_phan_tich` (10/12/2026, tổng quan ô: chồng lấn, đánh giá chất lượng — PRIOR 2022 chấm ở phần phân tích)."""
    return _MUC_PHAN_TICH_BIEN_THE | frozenset(bt.get("muc_phan_tich", ()))


def dong_tieu_chuan_bien_the(n: "Nguon") -> List[str]:
    """Dòng thêm vào 4.x.1 «Tiêu chuẩn lựa chọn» từ mục biến thể khai `muc_tieu_chuan_chon` (10/12/2026, tổng quan ô:
    tiêu chí chọn tổng quan, định nghĩa tổng quan hệ thống, có/không đưa nghiên cứu gốc — PRIOR 2022 mục 5a, 5b, 8b chấm
    ở phần tiêu chuẩn chọn). Không khai biến thể hoặc mục để trống ⇒ []."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ma = ma_bien_the(n)
    if not ma:
        return []
    bt, k = BTTK.BIEN_THE[ma], BTTK.khoi(n.meta)
    nhan = dict(bt.get("muc", ()))
    dong: List[str] = []
    for khoa in bt.get("muc_tieu_chuan_chon", ()):
        if khoa in nhan and _co(k.get(khoa)):  # nhãn sổ là lời dặn PI — chỉ giữ phần tên mục (như khối 4.1)
            ten_muc = re.sub(r",?\s*kèm nguồn$", "", nhan[khoa].split(":")[0]).strip()
            dong.append(f"- {ten_muc}: {_cau(n.td.thay(str(k[khoa])))}")
    return dong


def _sap_co_muc_18(n: "Nguon") -> bool:
    return bool(muc_sap(getattr(n, "sap_text", "") or "").get(18))


def loc_muc_18_da_in(n: "Nguon", muc18: Sequence[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """§18 của SAP chép vào phần phân tích (04/12/2026): khi `khoi_bien_the_thiet_ke` đã in khối biến thể ở 4.1 thì bỏ
    các dòng đã in — biến thể, lý do, mục thiết kế, chuẩn báo cáo, cỡ mẫu (đã ở 4.4 khi G3 dùng bộ tính) — chỉ giữ phần
    phân tích. Dòng con «•» theo số phận dòng cha. Không khai biến thể ⇒ giữ nguyên."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ma = ma_bien_the(n)
    if not ma:
        return list(muc18)
    bt = BTTK.BIEN_THE[ma]
    da_in = {"biến thể", BTTK._LY_DO[1].lower(), "chuẩn báo cáo của biến thể"}
    da_in |= {nhan.lower() for khoa, nhan in bt.get("muc", ()) if khoa not in _muc_phan_tich(bt)}
    if co_mau_bien_the_dung(n):
        da_in |= {"cỡ mẫu theo thiết kế biến thể", "bộ tính của hệ tính lại (tools/co_mau_bien_the.py)"}
    if bt.get("co_mau") == "chuoi":  # 24/12/2026: «theo công thức của mã chuỗi» là chữ của hệ; cỡ mẫu đã có mục riêng
        da_in.add("cỡ mẫu")
    ra: List[Tuple[str, str]] = []
    bo_cha = False
    for nh, nd in muc18:
        if (nh or "").strip().rstrip(":").lower() == "nguồn phương pháp":
            # 24/12/2026: SAP chép trọn thư mục, đề cương đã có danh mục tài liệu ⇒ chỉ giữ tên ngắn kèm số trích dẫn
            gon = [f"{ten} (PMID {pmid})" for ten, _mo_ta, pmid in bt.get("nguon_phuong_phap", ()) if str(pmid) in nd]
            nd = "; ".join(gon) or nd
        if nh == "•":
            if not bo_cha:
                ra.append((nh, nd))
            continue
        bo_cha = (nh or "").strip().rstrip(":").lower() in da_in
        if not bo_cha:
            ra.append((nh, nd))
    return ra


def chuan_bao_cao_ket_qua(n: "Nguon", bao_cao: str) -> str:
    """Chuẩn báo cáo KẾT QUẢ của đề cương: chuẩn bài báo của biến thể thay chuẩn của mã chuỗi khi K18 cũng thay
    (`tieu_chi_ban_thao.THAY_BAI_BAO_BOI_BIEN_THE`, 11/12/2026 — tổng quan phạm vi báo cáo theo PRISMA-ScR 2018, không
    theo PRISMA 2020). Câu «kết quả sẽ được báo cáo theo …» của 4.1 trước đó nói PRISMA 2020 trái với bản thảo G7."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    ma = ma_bien_the(n)
    if not ma or not bao_cao:
        return bao_cao
    for ten, _trich, _pmid in BTTK.BIEN_THE[ma].get("chuan_bao_cao", ()):
        if any(bao_cao.startswith(x) for x in TB.THAY_BAI_BAO_BOI_BIEN_THE.get(ten, ())):
            return ten
    return bao_cao


#: Nhóm khoá của sổ `bien_the_thiet_ke.BIEN_THE[ma]` khai mục biến thể in NGOÀI khối 4.1 «Thiết kế» — mỗi nhóm một
#: phần của đề cương nơi chuẩn báo cáo chấm mục đó: tiêu chuẩn lựa chọn 4.x.1 (`dong_tieu_chuan_bien_the`), câu hỏi
#: 2.2, mục công cụ (11/12/2026); khung lý thuyết 3.x của Tổng quan, mục phơi nhiễm/can thiệp, mục biến số, tiểu mục
#: bàn luận riêng của 5.x (16/12/2026 — SQUIRE 2.0 của biến thể cải tiến chất lượng).
#: 16/12/2026 (báo cáo ca — CARE 2013): «Trình bày ca» là tiểu mục riêng của chương 4 (CARE 5a–10a, 12 chấm ở phần
#: trình bày ca) và đồng ý cho công bố ở mục Đạo đức (CARE 13).
NHOM_NGOAI_4_1 = ("muc_tieu_chuan_chon", "muc_tai_cau_hoi", "muc_tai_cong_cu", "muc_tai_tong_quan",
                  "muc_tai_phoi_nhiem", "muc_tai_bien_so", "muc_tai_ban_luan", "muc_tai_trinh_bay_ca",
                  "muc_tai_dao_duc")


def dong_muc_bien_the(n: "Nguon", nhom: str, gach_dau: bool = True) -> List[str]:
    """Các mục của biến thể thiết kế mà sổ `bien_the_thiet_ke.BIEN_THE[ma][nhom]` đặt ngoài khối 4.1 (11/12/2026 —
    tổng quan phạm vi: khung PCC ở 2.2 cho PRISMA-ScR mục 4, biểu mẫu lập bản đồ ở mục công cụ cho PRISMA-ScR mục 10 và
    PRISMA-P mục 12). Chỉ mục PI đã khai; nhãn sổ bỏ phần lời dặn sau dấu «:»."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ma = ma_bien_the(n)
    if not ma:
        return []
    bt, k = BTTK.BIEN_THE[ma], BTTK.khoi(n.meta)
    nhan = dict(bt.get("muc", ()))
    ra = []
    for khoa in bt.get(nhom, ()):
        v = _cau(n.td.thay(str(k.get(khoa)))) if _co(k.get(khoa)) else ""
        if v:
            ten = re.sub(r",?\s*kèm nguồn$", "", str(nhan.get(khoa, khoa)).split(":")[0]).strip()
            ra.append(f"{'- ' if gach_dau else ''}{ten}: {v}")
    return ra


def khoi_bien_the_thiet_ke(n: "Nguon") -> List[str]:
    """Phần 4.1 riêng của BIẾN THỂ thiết kế (04/12/2026): lý do chọn biến thể, từng mục của sổ
    `bien_the_thiet_ke.BIEN_THE[ma]["muc"]` PI đã khai, chuẩn báo cáo riêng kèm số trích dẫn (PMID đã qua A12) và sơ đồ
    thiết kế khi là bậc thang. Không khai biến thể ⇒ []. Vì sao: kịch bản trọn vòng bậc thang cho thấy đề cương nộp
    bỏ qua toàn bộ khối biến thể — thiếu lý do thiết kế, lịch chuyển, ICC và chuẩn CONSORT-SW (K17 báo 10 mục)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ma = ma_bien_the(n)
    if not ma:
        return []
    bt, k = BTTK.BIEN_THE[ma], BTTK.khoi(n.meta)

    def _gia_tri(v: Any) -> str:
        return _cau(n.td.thay(str(v))) if _co(v) else ""

    dong: List[str] = []
    ly = _gia_tri(k.get("ly_do"))
    if ly:
        dong.append(f"- Lý do chọn {bt['ten']}: {ly}")
    sap18 = _sap_co_muc_18(n)
    for khoa, nhan in bt.get("muc", ()):
        if khoa == "tuong_quan" and co_mau_bien_the_dung(n):
            continue  # in ở đoạn cỡ mẫu (CONSORT-SW 7a) — không chép hai lần
        if khoa in _muc_phan_tich(bt) and sap18:
            continue  # in ở phần phân tích qua bản chép §18 của SAP (`loc_muc_18_da_in`)
        if any(khoa in bt.get(nhom, ()) for nhom in NHOM_NGOAI_4_1):
            continue  # in ở 4.x.1 «Tiêu chuẩn lựa chọn» / 2.2 / 3.x / mục công cụ, can thiệp, biến số, bàn luận
        v = _gia_tri(k.get(khoa))
        if v:  # nhãn sổ là lời dặn PI («…: chi tiết», «…, kèm nguồn») — đề cương chỉ giữ phần tên mục
            ten_muc = re.sub(r",?\s*kèm nguồn$", "", nhan.split(":")[0]).strip()
            dong.append(f"- {ten_muc}: {v}")
    chuan = []
    for ten, _trich, pmid in bt.get("chuan_bao_cao", ()):
        so = n.td.so(pmid)
        chuan.append(f"{ten} [{so}]" if so else ten)
    if chuan:
        dong.append(f"- Chuẩn báo cáo riêng của thiết kế: {'; '.join(chuan)}.")
    if ma == "stepped_wedge":
        ts = (k.get("co_mau") or {}).get("tham_so") if isinstance(k.get("co_mau"), dict) else None
        ts = ts if isinstance(ts, dict) else {}
        dong += so_do_bac_thang(ts.get("so_cum"), ts.get("so_buoc"))
    elif ma == "crossover":
        dong += so_do_bat_cheo(n.g3cp.get("bien_the_co_mau", {}).get("n") if co_mau_bien_the_dung(n) else None)
    return dong + ([""] if dong and dong[-1] else [])


def khoi_can_thiep_rct(n: "Nguon") -> Tuple[str, List[str]]:
    """Mục 4.5 của thử nghiệm: (tên mục, các dòng). Bậc thang so sánh hai ĐIỀU KIỆN trên cùng cụm, không có nhóm
    (CONSORT-SW 5) ⇒ nhãn «điều kiện can thiệp/chứng» theo `_NHAN_SO_SANH` (04/12/2026)."""
    nh = _NHAN_SO_SANH.get(ma_bien_the(n), _NHAN_SO_SANH[""])
    ct = n.g1.get("intervention_or_exposure") or n.s("exposure_intervention", "description")
    dong = [f"- {nh[1]}: {_cau(ct)}"]
    if ma_bien_the(n) == "crossover":
        # CONSORT mở rộng cho thử nghiệm bắt chéo 2019 mục 5: can thiệp theo từng giai đoạn, không theo «nhóm»
        dong.append("- Trình tự nhận can thiệp: mỗi người tham gia nhận lần lượt cả hai can thiệp, mỗi điều kiện trong "
                    "một giai đoạn theo trình tự được phân bổ, giữa hai giai đoạn có thời gian rửa thải (mục 4.1).")
    elif ma_bien_the(n) == "n_of_1":
        # CENT 2015 mục 5: can thiệp của TỪNG giai đoạn qua các chu kỳ
        dong.append("- Trình tự nhận can thiệp: mỗi người tham gia nhận cả hai điều kiện trong mỗi chu kỳ, mỗi điều "
                    "kiện một giai đoạn theo thứ tự được phân bổ ngẫu nhiên của chu kỳ đó (mục 4.1).")
    if _co(n.g1.get("intervention_dose_adherence")):
        dong.append(f"- Liều lượng và tuân thủ can thiệp: {_cau(n.g1.get('intervention_dose_adherence'))}")
    dong.append(f"- {nh[2]}: {_cau(n.g1.get('comparator') or n.s('exposure_intervention', 'comparator'))}")
    for nhan, k in ((nh[3], ("exposure_intervention", "comparator_rationale")),
                    ("Chăm sóc đồng thời", ("exposure_intervention", "concomitant_care"))):
        if _co(n.s(*k)):
            dong.append(f"- {nhan}: {_cau(n.s(*k))}")
    return nh[0], dong + [""]


def khoi_can_thiep_truoc_sau(n: "Nguon") -> List[str]:
    """Mục can thiệp của nghiên cứu trước–sau không nhóm chứng (05/12/2026 — M7 bước 3, lượt trọn vòng ts2).

    Khuôn thuần tập in «Nhóm phơi nhiễm / Nhóm không phơi nhiễm» — sai với thiết kế một nhóm (không có nhóm không phơi
    nhiễm; điều kiện so sánh là lần đo lúc vào) và bỏ trống các yếu tố TREND 2004 mục 4 (nội dung, người thực hiện,
    cách và nơi chuyển tải, liều–thời lượng, hoạt động tăng tuân thủ), mục 8 (đơn vị và cách phân bổ) và mục 9 (làm
    mù). Câu phân bổ là sự thật cấu trúc của biến thể (`bien_the_thiet_ke.de_cuong_nop`); mọi yếu tố còn lại do chủ
    nhiệm khai ở G1 — chưa khai ⇒ ô «………» (K17 báo đúng mục), không câu nào dựng thay quyết định của người.

    08/12/2026 (việc 3 — lượt trọn vòng single_arm): thử nghiệm MỘT NHÁNH dùng cùng khối — cũng một nhóm, điều kiện so
    sánh là ngưỡng p0 định trước (không phải nhóm không phơi nhiễm); trước đó rơi vào khuôn thuần tập và in «Nhóm không
    phơi nhiễm: Không có nhóm chứng», bỏ trống TREND 2004 mục 4 và 9."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ct = n.g1.get("intervention_or_exposure") or n.s("exposure_intervention", "description")
    ss = n.g1.get("comparator") or n.s("exposure_intervention", "comparator")
    dong = [f"- Can thiệp: {_cau(ct) or CHAM}", f"- Điều kiện so sánh: {_cau(ss) or CHAM}"]
    phan_bo = BTTK.de_cuong_nop(n.meta, "phan_bo")
    if phan_bo:
        dong.append(f"- Đơn vị và cách phân bổ: {_cau(phan_bo)}")
    return dong + _dong_chuyen_tai_can_thiep(n) + [""]


def _dong_chuyen_tai_can_thiep(n: "Nguon") -> List[str]:
    """TREND 2004 mục 4 (người thực hiện, cách–đơn vị–nơi chuyển tải, liều–thời lượng, hoạt động tăng tuân thủ) và mục 9
    (làm mù) — lời chủ nhiệm khai ở G1; chưa khai ⇒ ô «………» (K17 báo đúng mục)."""
    dong: List[str] = []
    for nhan, k in (("Người thực hiện can thiệp", "intervention_provider"),
                    ("Cách và đơn vị chuyển tải", "intervention_delivery"),
                    ("Nơi chuyển tải", "intervention_setting"),
                    ("Liều lượng, thời lượng và hoạt động tăng tuân thủ", "intervention_dose_adherence"),
                    ("Làm mù", "blinding")):
        dong += _dong_khai(n, nhan, _khai(n, k), True)
    return dong


def khoi_can_thiep_co_nhom_chung(n: "Nguon") -> List[str]:
    """Mục can thiệp của nghiên cứu can thiệp có nhóm chứng không ngẫu nhiên (06/12/2026 — M7, `cohort_quasi`).

    Khuôn thuần tập in «Nhóm phơi nhiễm / Nhóm không phơi nhiễm» — sai tên cho thiết kế can thiệp (nhóm can thiệp và
    nhóm chứng) và bỏ trống TREND 2004 mục 4 (chi tiết can thiệp của TỪNG nhóm), mục 8 (đơn vị, cách phân bổ và biện
    pháp giảm sai lệch do không phân bổ ngẫu nhiên) và mục 9 (làm mù). Cách phân nhóm và phương pháp hiệu chỉnh là lời
    chủ nhiệm khai ở G1 `bien_the_thiet_ke` (`phan_nhom`, `hieu_chinh`); chưa khai ⇒ ô «………», máy không dựng thay."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    k = BTTK.khoi(n.meta)
    ct = n.g1.get("intervention_or_exposure") or n.s("exposure_intervention", "description")
    ss = n.g1.get("comparator") or n.s("exposure_intervention", "comparator")
    dong = [f"- Nhóm can thiệp: {_cau(ct) or CHAM}", f"- Nhóm chứng: {_cau(ss) or CHAM}"]
    dong += _dong_khai(n, "Đơn vị và cách phân bổ", k.get("phan_nhom"), True)
    dong += _dong_khai(n, "Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên", k.get("hieu_chinh"), True)
    return dong + _dong_chuyen_tai_can_thiep(n) + [""]


def chuong_phuong_phap(n: Nguon) -> List[str]:
    tk = n.thiet_ke
    dong = ["# 4. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU", ""]
    so = [0]

    def muc(ten: str) -> None:
        so[0] += 1
        dong.extend([f"## 4.{so[0]}. {ten}", ""])

    # 4.x Thiết kế
    muc("Thiết kế nghiên cứu")
    ly_do = _g1(n, "design_rationale")
    ly_do = re.sub(r"^.*?Lý do của PI:\s*", "", ly_do)
    ly_do = re.sub(r"^Câu hỏi [^—]*—\s*", "", ly_do)
    de_cuong, bao_cao = _CHUAN.get(tk, ("", ""))
    bao_cao = chuan_bao_cao_ket_qua(n, bao_cao)
    cau = f"Nghiên cứu được thiết kế theo phương pháp {ten_thiet_ke(n) or lam_sach(n.s('design', 'label'))}."
    tu_tk = set(re.findall(r"\w+", cau.lower()))
    tu_ld = re.findall(r"\w+", ly_do.lower())
    if ly_do and sum(t in tu_tk for t in tu_ld) < 0.6 * len(tu_ld):
        cau += f" {_cau(ly_do)}"
    record = ""
    if bao_cao.startswith("STROBE") and n.g2.get("recruitment_mode") == "RETROSPECTIVE_SECONDARY_DATA":
        record = f" cùng phần mở rộng RECORD cho dữ liệu thu thập thường quy{n.chuan('RECORD')}"
    if de_cuong:
        cau += (f" Đề cương được xây dựng theo hướng dẫn {de_cuong}{n.chuan(de_cuong)}; kết quả sẽ được báo cáo theo "
                f"{bao_cao}{n.chuan(bao_cao)}{record}." if de_cuong != bao_cao else
                f" Đề cương và báo cáo kết quả tuân theo hướng dẫn {bao_cao}{n.chuan(bao_cao)}{record}.")
    HH = _hh()
    hon_hop = bool(HH.khoi(n.meta))
    if hon_hop:
        mt = HH.mo_ta(n.meta)
        ly = _cau(HH.khoi(n.meta).get("ly_do"))
        cau += (f" Nghiên cứu sử dụng thiết kế hỗn hợp định lượng – định tính theo mô hình {mt['ten']}: "
                f"{mt['mo_ta']}; {mt['uu_tien']}." + (f" {ly}" if ly else "")
                + f" Cấu phần định tính được báo cáo theo COREQ{n.chuan('COREQ')} và toàn bộ nghiên cứu hỗn hợp theo "
                  f"GRAMMS{n.chuan('GRAMMS')}.")
    dong += [cau, ""] + khoi_bien_the_thiet_ke(n)
    # STROBE 4 (21/11/2026): hướng thời gian thu thập — chế độ tuyển PI đã khai ở G2
    huong = {"PROSPECTIVE_NEW_PARTICIPANTS": "tiến cứu — tuyển mới người tham gia và thu thập số liệu mới trong thời "
                                             "gian nghiên cứu",
             "RETROSPECTIVE_SECONDARY_DATA": "hồi cứu — sử dụng dữ liệu đã có, không tuyển mới người tham gia"}.get(
        str(n.g2.get("recruitment_mode") or "").upper())
    if huong and tk != "sr_ma":
        dong += [f"Hướng thu thập số liệu: {huong}.", ""]
    if nguon_do_chinh(n):
        dong += [f"Nguồn số liệu của các biến được đo: {nguon_do_chinh(n)}.", ""]
    if tk == "rct":
        khung = khung_so_sanh(n)
        ni = "không kém hơn" in khung or "tương đương" in khung
        # SPIRIT 2025 mục 12 (khung so sánh); CONSORT mở rộng NI mục 2a, 4a, 5, 6a; mở rộng cụm mục 2b, 3a, 5, 6a
        dong += ([f"- Khung so sánh: thử nghiệm {khung}." if khung else f"- Khung so sánh: {CHAM}"]
                 + (_dong_khai(n, "Lý do chọn thiết kế không kém hơn", _khai(n, "ni_rationale"), True)
                    + _dong_khai(n, "Tương đồng với thử nghiệm đã xác lập hiệu quả của nhóm chứng",
                                 _khai(n, "ni_constancy"), True) if ni else [])
                 + (_dong_khai(n, "Định nghĩa cụm và mức áp dụng", _khai(n, "cluster_definition"), True)
                    if la_thu_nghiem_cum(n) else []) + [""])
    # Địa điểm, thời gian
    muc("Địa điểm và thời gian nghiên cứu")
    dong += [f"- Địa điểm: {_cau(n.g1.get('setting') or n.s('design', 'setting')) or CHAM}",
             f"- Thời gian nghiên cứu: {_thoi_gian(n.g1.get('study_period') or n.s('design', 'period')) or CHAM}."]
    if tk != "sr_ma":
        dong.append(giai_doan_thu_thap(n))
    dong.append("")
    # Đối tượng
    muc("Đối tượng nghiên cứu" if tk != "sr_ma" else "Tiêu chuẩn lựa chọn nghiên cứu")
    if tk != "sr_ma":
        dong += [_cau(n.g1.get("population") or n.s("population", "description")) or CHAM, ""]
        dong += _cau_gioi(n, "doi_tuong")
    # 04/12/2026 (CONSORT cụm/bậc thang mục 4a): thử nghiệm cụm có HAI bộ tiêu chuẩn — tiêu đề phải nói rõ bộ nào
    dong += [f"### 4.{so[0]}.1. Tiêu chuẩn lựa chọn" + (" người tham gia" if la_thu_nghiem_cum(n) else ""), ""]
    dong += [f"- {_cau(x)}" for x in _danh_sach(n.g1.get("inclusion_criteria") or n.s("population", "inclusion"))]
    dong += dong_tieu_chuan_bien_the(n)
    dong += ["", f"### 4.{so[0]}.2. Tiêu chuẩn loại trừ", ""]
    dong += [f"- {_cau(x)}" for x in _danh_sach(n.g1.get("exclusion_criteria") or n.s("population", "exclusion"))]
    dong.append("")
    if la_thu_nghiem_cum(n):
        tc_cum = _danh_sach(_khai(n, "cluster_eligibility"))
        dong += ([f"### 4.{so[0]}.3. Tiêu chuẩn chọn cụm", ""] + [f"- {_cau(x)}" for x in tc_cum] + [""] if tc_cum
                 else [f"- Tiêu chuẩn chọn cụm: {CHAM}", ""])
    if tk == "case_control":  # STROBE 6a/6b thuộc mục đối tượng (trước 21/11/2026 nằm ở mục riêng, chuẩn không tìm)
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        tu = BTTK.tu_doi_chung(n.meta)
        dong += [f"### 4.{so[0]}.3. " + (f"Ca bệnh và {tu['chung']}" if tu else "Nhóm bệnh và nhóm chứng"), ""] + \
            nhom_benh_chung(n) + [""]
    # Cỡ mẫu
    muc("Cỡ mẫu và phương pháp chọn mẫu")
    dong += [f"### 4.{so[0]}.1. Cỡ mẫu", ""] + doan_co_mau(n) + [""] + _cau_gioi(n, "co_mau") + _cau_phuong_phap_hoc(n)
    chon = "" if tk == "sr_ma" else _cau(n.g1.get("recruitment_strategy") or n.s("population", "recruitment")
                                         or n.s("population", "sampling"))
    if tk == "rct":
        chon = (chon + " " if chon else "") + cau_phan_bo(n)
    if tk != "sr_ma":
        loc = dieu_kien_loc(n)
        dong += [f"### 4.{so[0]}.2. Phương pháp chọn mẫu", "", chon or CHAM, ""] + (loc + [""] if loc else [])
        dong += [DAU_CHON_THUONG_QUY, ""]  # RECORD 13.1 — thay khi đã có toàn văn (`chon_quan_the_thuong_quy`)
    # Khối riêng theo thiết kế
    if tk == "rct":
        ten_45, dong_45 = khoi_can_thiep_rct(n)
        muc(ten_45)
        dong += dong_45
        muc("Ngẫu nhiên hoá, giấu phân bổ và làm mù")
        for nhan, x in (("Tạo trình tự ngẫu nhiên", n.g1.get("randomisation") or
                         n.s("design_specific", "randomization")),
                        ("Kiểu ngẫu nhiên hoá", n.s("design_specific", "randomization_type")),
                        ("Giấu phân bổ", n.g1.get("allocation_concealment") or n.s("design_specific",
                                                                                     "allocation_concealment")),
                        ("Kiểm soát tiếp cận trình tự", n.s("design_specific", "allocation_access")),
                        ("Làm mù", n.g1.get("blinding") or n.s("design_specific", "blinding")),
                        ("Mở mù", n.s("design_specific", "unblinding_procedure"))):
            if _co(x):
                dong.append(f"- {nhan}: {_cau(x)}")
        if _co(n.g1.get("blinding") or n.s("design_specific", "blinding")):
            dong += _dong_khai(n, "Cách làm mù", n.s("design_specific", "blinding_how") or _khai(n, "blinding_how"),
                               True)
        if la_thu_nghiem_cum(n):
            dong += _dong_khai(n, "Đồng ý tham gia ở mức cụm và mức cá nhân", _khai(n, "cluster_consent"), True)
        dong.append("")
    elif tk == "cohort" and ma_bien_the(n) in ("before_after", "single_arm"):  # một nhóm — 08/12/2026 thêm một nhánh
        muc("Can thiệp và điều kiện so sánh")
        dong += khoi_can_thiep_truoc_sau(n)
    elif tk == "cohort" and ma_bien_the(n) == "quasi_experimental":
        muc("Can thiệp và nhóm chứng")
        dong += khoi_can_thiep_co_nhom_chung(n)
    elif tk == "cohort":
        muc("Phơi nhiễm và nhóm so sánh")
        pn = n.g1.get("intervention_or_exposure") or n.s("exposure_intervention", "description")
        ss = n.g1.get("comparator") or n.s("exposure_intervention", "comparator")
        dong += [f"- Nhóm phơi nhiễm: {_cau(pn)}", f"- Nhóm không phơi nhiễm: {_cau(ss)}"]
        # 16/12/2026 (SQUIRE 2.0 mục 8a — K17 chấm ở mục can thiệp): mô tả can thiệp cải tiến của biến thể kế thừa
        dong += dong_muc_bien_the(n, "muc_tai_phoi_nhiem") + [""]
    elif tk == "case_control":
        muc("Phơi nhiễm quan tâm")
        dong += [f"- Phơi nhiễm: {_cau(n.g1.get('intervention_or_exposure')) or CHAM}"]
        if _co(n.g1.get("comparator")):
            dong.append(f"- Mức so sánh: {_cau(n.g1.get('comparator'))}")
        dong.append("")
    elif tk == "diagnostic":
        muc("Xét nghiệm cần đánh giá và tiêu chuẩn tham chiếu")
        dong += [f"- Bệnh đích: {_cau(n.g1.get('target_condition')) or CHAM}",
                 f"- Xét nghiệm cần đánh giá: {_cau(n.g1.get('intervention_or_exposure')) or CHAM}",
                 f"- Tiêu chuẩn tham chiếu: {_cau(n.g1.get('reference_standard')) or CHAM}"]
        for nhan, k in (("Lý do chọn tiêu chuẩn tham chiếu", "reference_standard_rationale"),
                        ("Ngưỡng dương tính của xét nghiệm đánh giá và lý do chọn", "index_threshold_rationale"),
                        ("Ngưỡng của tiêu chuẩn tham chiếu và lý do chọn", "reference_threshold_rationale"),
                        ("Che giấu kết quả giữa xét nghiệm đánh giá và tiêu chuẩn tham chiếu", "blinding")):
            dong += _dong_khai(n, nhan, _khai(n, k), True)
        dong.append("")
    elif tk == "prediction":
        muc("Biến dự báo và kết cục dự báo")
        dong += [f"- Các biến dự báo ứng viên: {_cau(n.g1.get('candidate_predictors')) or CHAM}",
                 f"- Khoảng thời gian dự báo: {_cau(n.g1.get('prediction_horizon')) or CHAM}"]
        dong += _dong_khai(n, "Cách chọn yếu tố vào mô hình", _khai(n, "predictor_selection"), False)
        dong += _dong_khai(n, "Cách đo và thời điểm đo yếu tố dự báo", _khai(n, "predictor_measurement_timing"),
                           True) + [""]
    elif tk == "sr_ma":
        muc("Nguồn dữ liệu, chiến lược tìm kiếm và chọn lọc nghiên cứu")
        for nhan, k in (("Nguồn dữ liệu", "information_sources"), ("Chiến lược tìm kiếm", "search_strategy"),
                        ("Ngày tìm kiếm cuối", "search_last_date"), ("Quy trình chọn lọc", "study_selection_process")):
            dong.append(f"- {nhan}: {_cau(n.g1.get(k)) or CHAM}")
        dong += _dong_khai(n, "Khoảng thời gian bao phủ", _khai(n, "search_period"), True)
        cau_lenh = _khai(n, "search_strings_full")
        # câu lệnh tìm giữ nguyên chữ (toán tử, thẻ trường) — không qua `_cau`; dòng có thẻ [MeSH] được K11 bỏ qua
        dong.append(f"- Dự thảo câu lệnh tìm: {lam_sach(n.td.thay(str(cau_lenh))).rstrip('.')}." if _co(cau_lenh)
                    else f"- Dự thảo câu lệnh tìm: {CHAM}")
        dong += _dong_khai(n, "Quản lý hồ sơ tìm kiếm", _khai(n, "records_management"), True)
        dong.append("")
    elif tk == "qualitative":
        muc("Cách tiếp cận và phương pháp thu thập dữ liệu định tính")
        dong += khoi_quy_trinh_dinh_tinh(n.g1, f"4.{so[0]}", cham=True)
    if hon_hop:
        muc("Cấu phần định tính và tích hợp dữ liệu")
        th = HH.tich_hop(n.meta)
        tich_hop = [f"- {nhan}: {_cau(th.get(k))}" for nhan, k in (
            ("Thời điểm tích hợp", "thoi_diem"), ("Cách tích hợp", "cach"), ("Người thực hiện tích hợp", "nguoi"))
            if _co(th.get(k))]
        dong += khoi_quy_trinh_dinh_tinh(HH.dinh_tinh(n.meta), f"4.{so[0]}", cham=False, them_cuoi=tich_hop)
        dong += ["Hướng dẫn phỏng vấn trình bày ở Phụ lục C; khung bảng tích hợp kết quả trình bày ở mục 5.", ""]
    # 16/12/2026 (báo cáo ca — CARE 2013 mục 5a–10a, 12): thông tin người bệnh, khám, dòng thời gian, chẩn đoán, điều
    # trị và theo dõi là một tiểu mục riêng — K17 chấm các mục này ở phần «Trình bày ca»
    ca = dong_muc_bien_the(n, "muc_tai_trinh_bay_ca")
    if ca:
        muc("Trình bày ca")
        dong += ca + [""]
    # Biến số
    muc("Biến số và chỉ số nghiên cứu")
    kc = n.g1.get("primary_outcome") if isinstance(n.g1.get("primary_outcome"), dict) else {}
    ten_kc = lam_sach(n.td.thay(str(kc.get("name") or n.s("outcomes", "primary", "name") or "")))
    do_kc = lam_sach(n.td.thay(str(kc.get("measure") or n.s("outcomes", "primary", "definition") or "")))
    tg_kc = lam_sach(n.td.thay(str(kc.get("timepoint") or n.s("outcomes", "primary", "timepoint") or "")))
    nhan_kc = "Hiện tượng nghiên cứu" if tk == "qualitative" else "Kết cục chính"
    tg = _thuong(tg_kc)
    tg = tg if re.match(r"(?:tại|trong|sau|vào|lúc|khi|ở)\b", tg) else f"tại {tg}"  # không «tại trong 3 tháng»
    dong.append(f"- {nhan_kc}: {ten_kc}" + (f", xác định bằng {_thuong(do_kc)}" if do_kc else "")
                + (f", đánh giá {tg}" if tg_kc else "") + ".")
    # 30/12/2026: kết cục PI khai không phân tích từng in chung với kết cục phụ, thành lời hứa với Hội đồng. Tra lý do
    # theo tên THÔ, vì làm sạch bỏ PMID và tên biến khỏi tên
    import khung_de_tai as KD  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    tho = n.g1.get("secondary_outcomes")
    tho = [v for v in tho if _co(v)] if isinstance(tho, (list, tuple)) else KD.danh_sach(tho)
    tho = tho or [(x or {}).get("name") for x in (n.s("outcomes", "secondary") or []) if isinstance(x, dict)]
    bo = MT.khong_phan_tich(n.meta)
    ten = {str(x): lam_sach(n.td.thay(lam_sach(x))) for x in tho if x}
    lam = [v for x, v in ten.items() if v and MT.bo_dau(x).strip() not in bo]
    thoi = [(v or x, bo[MT.bo_dau(x).strip()]) for x, v in ten.items() if MT.bo_dau(x).strip() in bo]
    if lam:
        dong.append("- Kết cục phụ: " + "; ".join(_thuong(x) for x in lam) + ".")
    if thoi:
        # 30/12/2026: đề cương là kế hoạch, phiếu chưa thu ⇒ nói «không đưa vào kế hoạch», không kể như việc đã rồi
        dong.append(("- Kết cục phụ nêu lúc thiết kế nhưng không đưa vào kế hoạch phân tích, kèm lý do: " if lam else
                     "- Kết cục phụ: đề tài chỉ lập kế hoạch phân tích kết cục chính. Kết cục phụ nêu lúc thiết kế và "
                     "lý do không đưa vào kế hoạch phân tích: ")
                    + "; ".join(f"{_thuong(x)} ({_thuong(lam_sach(ly_do))})" for x, ly_do in thoi) + ".")
    # 21/11/2026 (STROBE 7): cắt ngang có mục tiêu phân tích ⇒ nêu biến độc lập (phơi nhiễm/yếu tố khảo sát) của ma trận
    # mục tiêu – biến; thiết kế có nhóm so sánh đã có mục phơi nhiễm riêng.
    if tk == "cross_sectional":
        doc_lap = list(dict.fromkeys(lam_sach(r.get("khai_niem")) for r in n.ma_tran
                                     if r.get("vai_tro") in ("phoi_nhiem", "yeu_to") and _co(r.get("khai_niem"))))
        if doc_lap:
            dong.append("- Biến độc lập (phơi nhiễm, yếu tố khảo sát): " + "; ".join(doc_lap) + ".")
    # 06/12/2026 (M7, trọn vòng `cohort_quasi` 3 — K17 STROBE 7): can thiệp có nhóm chứng không ngẫu nhiên in mục «Can
    # thiệp và nhóm chứng» thay mục «Phơi nhiễm…» của thuần tập ⇒ biến so sánh chính phải được định nghĩa ở mục Biến số
    # (biến vai trò phơi nhiễm của ma trận mục tiêu – biến là biến nhóm can thiệp/nhóm chứng)
    elif tk == "cohort" and ma_bien_the(n) == "quasi_experimental":
        doc_lap = list(dict.fromkeys(lam_sach(r.get("khai_niem")) for r in n.ma_tran
                                     if r.get("vai_tro") == "phoi_nhiem" and _co(r.get("khai_niem"))))
        if doc_lap:
            dong.append("- Biến độc lập (nhóm can thiệp so với nhóm chứng): " + "; ".join(doc_lap) + ".")
    # 05/12/2026 (SPIRIT 2025 mục 17, CONSORT 2025 mục 27): biến tổn hại nêu riêng — không gộp vào «đặc điểm chung»
    ton_hai = list(dict.fromkeys(re.sub(r"\s*\(tổn hại\)\s*$", "", lam_sach(r.get("khai_niem")))
                                 for r in n.ma_tran if r.get("vai_tro") == "ton_hai" and _co(r.get("khai_niem"))))
    if ton_hai:
        dong.append("- Tổn hại (biến cố bất lợi được theo dõi): " + "; ".join(_thuong(x) for x in ton_hai) + ".")
    hiep = [lam_sach(r.get("khai_niem")) for r in n.ma_tran if r.get("vai_tro") in ("hiep_bien", "nhieu", "mo_ta")]
    hiep = list(dict.fromkeys(x for x in hiep if x))
    # 05/12/2026 (M7 bước 3): biến thể kiểm soát nhiễu BẰNG THIẾT KẾ (ITS, trước–sau ghép cặp — sự thật cấu trúc ở
    # `bien_the_thiet_ke.nhieu_g10`, cùng câu đề cương thống nhất G10 dùng) ⇒ nêu cách xử lý yếu tố nhiễu (STROBE 7) và
    # không gọi biến mô tả mẫu là «biến hiệu chỉnh» khi ma trận không có biến vai trò hiệp biến/nhiễu nào.
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    nhieu_bt = BTTK.nhieu_g10(n.meta) if ma_bien_the(n) else None
    if hiep:
        co_hieu_chinh = not nhieu_bt or any(r.get("vai_tro") in ("hiep_bien", "nhieu") for r in n.ma_tran)
        dong.append(("- Đặc điểm người tham gia: " if tk == "qualitative" else
                     "- Các biến khác (đặc điểm chung, biến hiệu chỉnh): " if co_hieu_chinh else
                     "- Các biến khác (đặc điểm chung, mô tả mẫu): ") + "; ".join(hiep) + ".")
    if nhieu_bt:
        dong.append(f"- Yếu tố nhiễu: {_cau(nhieu_bt)}")
    dong += bien_dieu_chinh_tac_dong(n)
    # 16/12/2026 (SQUIRE 2.0 mục 10a, 10b — K17 chấm ở Biến số): thước đo quá trình–kết cục–cân bằng và cách đánh giá
    # bối cảnh liên tục của biến thể kế thừa
    dong += dong_muc_bien_the(n, "muc_tai_bien_so") + _dong_gioi(n, "bien_so", "Giới tính")
    if tk == "prediction":
        dong += _dong_khai(n, "Điều trị của người tham gia và cách xử lý khi xây dựng mô hình",
                           _khai(n, "model_treatment_handling"), True)
        dong += _dong_khai(n, "Che giấu khi xác định kết cục", _khai(n, "outcome_assessment_blinding"), True)
    dong += ["- Định nghĩa, loại biến và cách mã hoá của từng biến trình bày ở Phụ lục D.", ""]
    # Công cụ & kỹ thuật thu thập
    muc("Công cụ và kỹ thuật thu thập số liệu")
    for nhan, x in (("Công cụ", n.s("data_collection", "instrument", "name")),
                    ("Nguồn số liệu", "; ".join(nguon_so_lieu(n))),
                    ("Thời điểm thu thập", n.g1.get("follow_up_schedule") or
                     n.s("data_collection", "measurement_times")),
                    ("Kiểm soát chất lượng", n.s("data_collection", "quality_control")),
                    ("Thử nghiệm công cụ", n.s("data_collection", "pilot") or n.meta.get("pilot"))):
        if _co(x):
            ten_phieu = "Phiếu trích xuất dữ liệu" if tk == "sr_ma" else "Phiếu thu thập số liệu"
            x = re.sub(r"(?i)^Phiếu trích hồ sơ \(CRF\) dựng từ bộ biến đã duyệt.*$",
                       f"{ten_phieu} (Phụ lục C), xây dựng từ bộ biến số của đề tài", str(x))
            dong.append(f"- {nhan}: {_cau(x)}")
    dong += dong_muc_bien_the(n, "muc_tai_cong_cu")  # 11/12/2026: biểu mẫu lập bản đồ (PRISMA-ScR 10, PRISMA-P 12)
    dong += do_luong_nhu_nhau(n)
    dong.append(DAU_TRICH_LAI)  # TN-KQ-02 — thay ở `dung_de_cuong` khi đã có toàn văn (`trich_lai_doc_lap`)
    dong.append("")
    # Quy trình
    so_do = n.g1.get("study_schema_timeline") or n.s("design_specific", "schedule")
    if _co(so_do):
        muc("Quy trình nghiên cứu")
        buoc = [b.strip() for b in re.split(r"\s*→\s*", lam_sach(so_do)) if b.strip()]
        dong += ([f"{i}. {_cau(b)}" for i, b in enumerate(buoc, 1)] if len(buoc) > 1 else [_cau(so_do)]) + [""]
    # Sai số
    muc("Sai số và biện pháp khống chế sai số")
    bang_sl = bang_sai_lech(n.g1.get("bias_controls"))
    # RECORD 6.2 — bước đối chiếu mã khống chế sai lệch phân loại (dấu, thay ở `dung_de_cuong` khi đã có toàn văn)
    if bang_sl:
        dong += bang_sl + [DAU_DOI_CHIEU_MA, ""]
    else:
        dong.append(DAU_DOI_CHIEU_MA)
        rui = n.meta.get("bias_risks") or n.s("bias", "risks")
        kiem = n.meta.get("bias_controls") or n.s("bias", "mitigations")
        # 21/11/2026 (STROBE 19): chưa có sổ sai lệch {sai_lech, bien_phap, chieu} ⇒ dòng chiều ảnh hưởng để trống cho
        # chủ nhiệm — không đoán chiều lệch thay PI.
        dong += [f"- Nguồn sai số có thể gặp: {_thuong(rui)}." if _co(rui) else f"- Nguồn sai số: {CHAM}",
                 f"- Biện pháp khống chế: {_thuong(kiem)}." if _co(kiem) else f"- Biện pháp khống chế: {CHAM}",
                 f"- Chiều ảnh hưởng dự kiến của từng nguồn sai lệch: {CHAM}", ""]
    # Phân tích
    muc("Xử lý và phân tích số liệu")
    dong += phan_tich(n)
    dong += xu_ly_mat_theo_doi(n) + bo_sung_phan_tich_theo_chuan(n) + [""]
    kt = kinh_te_y_te(n)
    if kt:
        muc("Đánh giá kinh tế y tế")
        dong += kt + [""]
    # Đạo đức
    muc("Đạo đức trong nghiên cứu")
    # 16/12/2026 (CARE 2013 mục 13): đồng ý cho công bố của báo cáo ca in ở mục Đạo đức
    dong += dao_duc(n) + dong_muc_bien_the(n, "muc_tai_dao_duc") + [""]
    # Hạn chế: chuyển sang chương 5 cùng phạm vi suy rộng (21/11/2026 — STROBE 19/21 thuộc phần bàn luận)
    return dong


_TEN_MUC_SAP = {1: "Quần thể phân tích", 3: "Thống kê mô tả", 4: "Phân tích chính", 5: "Phân tích đa biến",
                6: "Xử lý dữ liệu thiếu", 7: "Phân tích nhóm nhỏ", 8: "Kiểm soát đa so sánh", 9: "Phân tích độ nhạy",
                10: "Phần mềm", 16: "Đánh giá kinh tế",
                # 01/12/2026: §18 yếu tố riêng của biến thể thiết kế ngoài 8 mã (tools/bien_the_thiet_ke.py) — đề cương
                # nộp mô tả đúng thiết kế thật (stepped-wedge, ITS, tổng quan phạm vi…), không chỉ mã chuỗi
                18: "Yếu tố riêng của thiết kế"}
_BO_NHAN_SAP = re.compile(r"^(?:Mô tả can thiệp|Cỡ mẫu cuối|Tiêu chí nhận|Tiêu chí loại|Packages|Random seed|"
                          r"Kết cục được coi là kết cục chính|Cảnh báo)", re.IGNORECASE)


def phan_tich(n: Nguon) -> List[str]:
    muc = muc_sap(n.sap_text)
    td = n.td
    dong: List[str] = []
    if not muc:
        pp = n.s("analysis", "primary_method")
        return [f"- Phương pháp phân tích chính: {_cau(pp) or CHAM}"]
    pb = lam_sach(n.s("analysis", "sap_version"))
    dong.append(f"Kế hoạch phân tích thống kê{f' (phiên bản {pb})' if re.fullmatch(r'[0-9.]+', pb) else ''} được khoá "
                "trước khi mở dữ liệu để phân tích; tóm tắt các phân tích trình bày ở Phụ lục A.")
    dong.append("")
    ten_sap = tieu_de_sap(n.sap_text)
    for so, ten in _TEN_MUC_SAP.items():
        if so not in muc or so == 16:  # §16 kinh tế y tế: mục riêng của đề cương (`kinh_te_y_te`)
            continue
        if so in ten_sap:
            if not ten_sap[so]:
                continue
            ten = ten_sap[so] if so not in (10,) else ten
        if so == 18:
            ten = _ten_muc_bien_the(n) or ten
        cac = _ve_muc_sap(td, loc_muc_18_da_in(n, muc[so]) if so == 18 else muc[so])
        if not cac:
            continue
        dong += [f"**{ten}.**", ""] + cac + [""]
    return dong


def _ten_muc_bien_the(n: "Nguon") -> str:
    """Tiêu đề khối yếu tố riêng của biến thể trong đề cương nộp (24/12/2026): lấy tên từ sổ biến thể để giữ chữ hoa
    của tên riêng (Mendel, Delphi, N-of-1). Trước đó tiêu đề SAP viết HOA bị hạ thường và gạch ngang thành dấu chấm:
    «Yếu tố riêng của biến thể thiết kế. ca bắt chéo.»"""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ma = ma_bien_the(n)
    ten = str(BTTK.BIEN_THE[ma]["ten"]).split(" (")[0].replace(" — ", ", ").strip() if ma else ""
    return f"Yếu tố riêng của thiết kế: {ten}" if ten else ""


_NHAN_BIEN_CAU_TRUC = "Biến cấu trúc của phân tích"


def bien_cau_truc_van_xuoi(nd: str) -> str:
    """«biến cụm `ma_pk` (phòng khám (cụm ngẫu nhiên hoá))» của SAP §4 ⇒ «biến cụm là phòng khám (cụm ngẫu nhiên hoá)»
    (24/12/2026). SAP giữ mã biến cho thống kê viên; đề cương nộp thay mã bằng nhãn nên từng in lặp «Biến bộ ghép mã
    bộ ghép (Bộ ghép (…))», «Biến thời gian theo dõi Tháng thứ của chuỗi»."""
    than = re.sub(r"\s*\*\([^*]*\)\*\s*$", "", str(nd).strip()).rstrip(". ")
    muc, sau, dau = [], 0, 0
    for i, ch in enumerate(than):
        sau += {"(": 1, ")": -1}.get(ch, 0)
        if ch == ";" and sau == 0:
            muc.append(than[dau:i])
            dau = i + 1
    ra = []
    for x in [*muc, than[dau:]]:
        m = re.match(r"^([^`]+?)\s*`([^`]+)`\s*\((.*)\)$", x.strip(), re.S)
        if not m or m[2] == m[3]:
            ra.append(x.strip())
            continue
        nhan, kn = m[1].strip(), _thuong(m[3])
        danh = re.sub(r"^biến\s+", "", nhan)
        if kn.lower() in (nhan.lower(), danh.lower()):
            ra.append(nhan)
        elif kn.lower().startswith(f"{danh.lower()} (") and kn.endswith(")"):
            ra.append(nhan + kn[len(danh):])
        else:
            ra.append(f"{nhan} là {kn}")
    return "; ".join(x for x in ra if x)


def _ve_muc_sap(td: "TrichDan", muc_so: Sequence[Tuple[str, str]]) -> List[str]:
    """Các dòng gạch đầu dòng của một mục SAP đã khoá (bỏ nhãn máy, bỏ ô trống không có mục con)."""
    cac = [(nh, nd) for nh, nd in muc_so if not _BO_NHAN_SAP.match(nh or "")]
    cac = [(nh, nd) for i, (nh, nd) in enumerate(cac) if _co(nd) or (
        nh and nh != "•" and i + 1 < len(cac) and cac[i + 1][0] == "•")]
    dong: List[str] = []
    for nh, nd in cac:
        noi = _cau(td.thay(bien_cau_truc_van_xuoi(nd) if nh == _NHAN_BIEN_CAU_TRUC else nd))
        if nh == "•":
            dong.append(f"  - {noi}")
        elif nh and not _co(nd):
            dong.append(f"- {_cau(td.thay(nh)).rstrip('.')}:")
        elif nh:
            dong.append(f"- {_cau(td.thay(nh)).rstrip('.')}: {noi}")
        else:
            dong.append(f"- {noi}")
    return dong


def kinh_te_y_te(n: "Nguon") -> List[str]:
    """Mục «Đánh giá kinh tế y tế» của đề cương (22/11/2026 — CHEERS 2022): kế hoạch §16 của SAP đã khoá thành một mục
    có đề mục riêng (trước là đoạn in đậm trong mục phân tích, bộ đo theo mục không nhận là phần kinh tế ⇒ đề cương
    rct_kinh_te thiếu 9 mục CHEERS dù SAP có đủ dữ kiện), kèm kế hoạch báo cáo tham số đầu vào (CHEERS mục 22). SAP
    không có §16 ⇒ []."""
    muc = muc_sap(n.sap_text).get(16)
    if not muc:
        return []
    dong = _ve_muc_sap(n.td, muc)
    if not dong:
        return []
    return dong + ["- Báo cáo tham số đầu vào: đơn giá, lượng sử dụng của từng hạng mục chi phí và nguồn của từng tham "
                   "số được trình bày cùng kết quả, kèm khoảng bất định theo phương pháp ước lượng bất định nêu trên."]


def bo_sung_phan_tich_theo_chuan(n: "Nguon") -> List[str]:
    """Dòng bổ sung mục phân tích theo chuẩn của thiết kế (22/11/2026):
    - dự báo — tính công bằng của mô hình (TRIPOD+AI 14), đầu ra và ngưỡng (15) theo lời khai của chủ nhiệm;
    - chẩn đoán — kế hoạch mô tả phân bố mức độ bệnh và chẩn đoán khác (STARD 21a, 21b) theo biến chủ nhiệm khai;
    - thử nghiệm cụm — kế hoạch báo cáo theo phần mở rộng cho thử nghiệm cụm (CONSORT mục 13a, 13b, 15, 16, 17a)."""
    ra: List[str] = []
    if n.thiet_ke == "prediction":
        ra += _dong_khai(n, "Tính công bằng của mô hình", _khai(n, "model_fairness_approach"), True)
        ra += _dong_khai(n, "Đầu ra của mô hình và ngưỡng phân loại", _khai(n, "model_output_threshold"), True)
    elif n.thiet_ke == "diagnostic":
        for nhan, k in (("Ở người có bệnh đích, mô tả phân bố mức độ bệnh theo", "disease_severity_variable"),
                        ("Ở người không có bệnh đích, mô tả các chẩn đoán khác theo",
                         "alternative_diagnosis_variable")):
            bien = str(_khai(n, k) or "").strip()
            ten = _nhan_giua_cau(NHAN_BIEN.get(bien, "")) if re.fullmatch(r"\w+", bien) else ""
            ra.append(f"- {nhan} {ten}." if ten else f"- {nhan} biến: {CHAM}")
    if la_thu_nghiem_cum(n):
        ra.append("- Báo cáo theo phần mở rộng cho thử nghiệm cụm: sơ đồ luồng nêu số cụm và số người được phân "
                  "bổ, nhận can thiệp, mất theo dõi hoặc bị loại ở cả mức cụm và mức cá nhân, và được đưa vào phân "
                  "tích theo từng nhóm; đặc điểm nền trình bày ở mức cụm và mức cá nhân; báo cáo hệ số tương quan nội "
                  "cụm ước tính cho kết cục chính.")
    return ra + _dong_gioi(n, "phan_tich", "Báo cáo phân nhóm")


def _muc_nguy_co(x: Any) -> str:
    s = lam_sach(x)
    if not s:
        return ""
    muc = re.split(r"\s*\(", s, maxsplit=1)[0].strip().lower()
    return f"Nguy cơ {muc}; Hội đồng Đạo đức quyết định mức nguy cơ cuối cùng."


def _lo_trinh(x: Any) -> str:
    s = str(x or "").upper()
    # 29/12/2026: rút gọn chỉ cho nguy cơ tối thiểu (Thông tư 43 Điều 16 khoản 6) ⇒ «EXPEDITED hoặc FULL» in cả hai ngả
    if ("RÚT GỌN" in s or "EXPEDITED" in s) and "FULL" in s:
        return ("Đề nghị xét duyệt theo quy trình rút gọn; nếu Hội đồng không chấp nhận, đề cương được xét tại phiên "
                "họp toàn Hội đồng.")
    if "RÚT GỌN" in s or "EXPEDITED" in s:  # 17/11/2026: «EXPEDITED REVIEW» từng in nguyên tiếng Anh
        return "Đề nghị xét duyệt theo quy trình rút gọn."
    if "MIỄN" in s or "EXEMPT" in s:
        return "Đề nghị Hội đồng quyết định đề tài có phải xét duyệt hay không."
    if "FULL" in s or "TOÀN HỘI ĐỒNG" in s:
        return "Xét duyệt tại phiên họp toàn Hội đồng."
    return _cau(x)


def _muc_an_toan(muc: Dict[int, List[Tuple[str, str]]]) -> List[str]:
    """§13–§15 của SAP thử nghiệm thành câu: giữa kỳ, hội đồng theo dõi dữ liệu, tổn hại và tuân thủ."""
    def _gt(so: int, mau: str) -> str:
        for nh, nd in muc.get(so, []):
            if re.search(mau, (nh or "") + " " + nd[:40], re.IGNORECASE) and _co(nd):
                return lam_sach(re.sub(r"^[^:]{0,60}:\s*", "", nd) if not nh else nd)
        return ""

    ra = []
    co_gk, ly_gk, dung = _gt(13, r"có phân tích giữa kỳ"), _gt(13, r"nếu không có phân tích"), _gt(13, r"quy tắc dừng")
    if co_gk.lower().startswith("không"):
        ra.append("- Phân tích giữa kỳ: không thực hiện" + (f" vì {_thuong(ly_gk)}" if ly_gk else "") + "."
                  + (f" {_cau(dung)}" if dung else ""))
    elif co_gk:
        ra.append(f"- Phân tích giữa kỳ: {_cau(co_gk)}" + (f" Quy tắc dừng: {_thuong(dung)}." if dung else ""))
    co_dmc, ly_dmc = _gt(14, r"có dmc|có dsmb"), _gt(14, r"nếu không cần")
    if co_dmc.lower().startswith("không"):
        ra.append("- Hội đồng theo dõi dữ liệu và an toàn: không thành lập" + (f" vì {_thuong(ly_dmc)}" if ly_dmc
                                                                               else "") + ".")
    elif co_dmc:
        tp = _gt(14, r"thành phần")
        ra.append(f"- Hội đồng theo dõi dữ liệu và an toàn: {_cau(co_dmc)}" + (f" {_cau(tp)}" if tp else ""))
    th, cach, ngung, tt = (_gt(15, r"định nghĩa tổn hại"), _gt(15, r"cách đánh giá"), _gt(15, r"tiêu chí ngừng"),
                           _gt(15, r"tuân thủ"))
    if th:
        ra.append(f"- Tổn hại: {_cau(th)}" + (f" Cách ghi nhận: {_thuong(cach)}." if cach else ""))
    if ngung:
        ra.append(f"- Ngừng can thiệp ở từng người tham gia: {_cau(ngung)}")
    if tt:
        ra.append(f"- Theo dõi tuân thủ can thiệp: {_cau(tt)}")
    return ra


def _bao_cao_an_toan(n: Nguon) -> List[str]:
    """Mốc báo cáo biến cố nghiêm trọng và biểu mẫu ghi nhận, chép từ kế hoạch an toàn G2 (30/12/2026). SPIRIT 2025 mục
    tổn hại đòi cách thu thập và báo cáo; hồ sơ có kế hoạch riêng mà đề cương không nói thì Hội đồng không thấy. Chưa có
    kế hoạch hoặc mục còn ô trống ⇒ không in (không bịa)."""
    import doi_chieu_ho_so_g2 as DHS  # noqa: PLC0415

    ra = []
    for so, nhan in ((2, "Báo cáo an toàn"), (5, "Biểu mẫu ghi nhận biến cố bất lợi")):
        v = DHS.muc_an_toan_g2(n.out, n.study, so)
        if v:
            ra.append(f"- {nhan}: {_cau(lam_sach(n.td.thay(v)))}")
    return ra


def dao_duc(n: Nguon) -> List[str]:
    td = n.td
    dong = ["Nghiên cứu tuân thủ Tuyên bố Helsinki và các quy định hiện hành của Việt Nam về đạo đức trong nghiên "
            "cứu y sinh học; đề cương được trình Hội đồng Đạo đức xét duyệt và chỉ triển khai sau khi được chấp "
            "thuận.", ""]
    if n.thiet_ke == "sr_ma":
        dong.append("- Tổng quan chỉ sử dụng dữ liệu đã công bố, không tiếp cận người tham gia hay hồ sơ bệnh án nên "
                    "không cần thủ tục đồng thuận.")
    else:
        dong.append(f"- Mức nguy cơ: {_muc_nguy_co(n.s('ethics', 'risk_level')) or CHAM}")
        dong.append(f"- Hình thức xét duyệt: {_lo_trinh(n.s('ethics', 'irb_route')) or CHAM}")
        # 01/12/2026 (TN-KH-03; CIOMS 2016 hướng dẫn 1): giá trị khoa học–xã hội biện minh gánh nặng của người tham
        # gia — chỉ nêu khi chủ nhiệm đã chốt khoảng trống bằng chứng ở G1; không có thì không in dòng (không bịa)
        gap = n.g1.get("knowledge_gap") or n.s("rationale", "evidence_gap")
        if _co(gap):
            dong.append("- Giá trị khoa học và xã hội: kết quả trả lời khoảng trống bằng chứng đã nêu ở phần tổng quan "
                        f"tài liệu — {_thuong(td.thay(str(gap))).rstrip('.')}.")
        # 21/11/2026 (chuẩn Việt Nam, K17): xin miễn ⇒ nêu đúng căn cứ đã đối chiếu nguyên văn (`can_cu_dao_duc.py`)
        dong.append("- Quy trình đồng thuận: " + ("đề nghị Hội đồng Đạo đức chấp thuận miễn lấy bản cung cấp thông tin "
                                                  "nghiên cứu và phiếu tình nguyện tham gia theo Thông tư "
                                                  "43/2024/TT-BYT, Điều 7 khoản 1 điểm b; lý do và căn cứ trình bày "
                                                  "trong đơn đề nghị (Phụ lục B)." if
                                                  n.g2.get("icf_waiver_requested") else
                                                  "người tham gia được giải thích đầy đủ và ký phiếu đồng ý trước khi "
                                                  "tham gia (Phụ lục B)."))
        if nguon_do_chinh(n):
            dong.append(f"- Thông tin thu thập về người tham gia: {nguon_do_chinh(n)}.")
    for nhan, x in (("Bảo mật thông tin", n.s("ethics", "privacy")),
                    ("An toàn người tham gia", n.s("ethics", "safety") or n.meta.get("safety_plan")),
                    ("Đăng ký nghiên cứu", n.s("registration_dissemination", "plan"))):
        if _co(x):
            dong.append(f"- {nhan}: {_thuong(td.thay(str(x)))}.")
    dong += _muc_an_toan(muc_sap(n.sap_text)) + _bao_cao_an_toan(n) + _dong_gioi(
        n, "dao_duc", "Vấn đề riêng theo giới tính")
    # 22/11/2026 (hội đồng đề tài, F35): câu cũ in cứng «nhóm nghiên cứu cam kết không có xung đột lợi ích» cho MỌI
    # đề tài — tức khai thay người ký, trái hồ sơ khi chủ nhiệm là bác sĩ của đơn vị được đánh giá. Nay đọc xung đột
    # theo hồ sơ + biện pháp quản lý từ study_meta (tools/xung_dot_loi_ich.py, cùng nguồn với hồ sơ G2).
    import xung_dot_loi_ich as XDLI  # noqa: PLC0415

    dong += XDLI.cau_de_cuong(XDLI.doc(n.meta))
    return dong


def chuong_du_kien(n: Nguon) -> List[str]:
    """Chương 5 — biểu bảng chuẩn (19/11/2026, bác sĩ: «phần trình bày biểu bảng chưa có và chưa đúng chuẩn»): dựng từ
    ma trận mục tiêu – biến + bộ biến + đặc tả phân tích qua `khung_bieu_bang` (sơ đồ chọn đối tượng theo chuẩn báo cáo,
    bảng đặc điểm, bảng và biểu đồ cho TỪNG mục tiêu, nhóm nhỏ/độ nhạy, an toàn). Chưa có ma trận (đề tài cũ) ⇒ chép
    khung bảng của kế hoạch phân tích như trước."""
    if n.ma_tran:
        import khung_bieu_bang as KBB  # noqa: PLC0415

        ngu_canh = KBB.nap_ngu_canh(n.out, n.study, thiet_ke=n.thiet_ke, muc_tieu=_muc_tieu(n), tu_dien=n.tu_dien,
                                    ma_tran=n.ma_tran)
        cac_muc = KBB.dung_khung(ngu_canh)
        HH = _hh()
        if HH.khoi(n.meta):
            dong_hh = [[_hoa_dau(lam_sach(r["chu_de"])), _hoa_dau(lam_sach(r["dinh_luong"])) or "…",
                        _hoa_dau(lam_sach(r["dinh_tinh"])) or "…", "Hội tụ / bổ sung / bất đồng"]
                       for r in HH.chu_de_tich_hop(n.meta)]
            cac_muc.append(KBB.Muc("Tích hợp kết quả định lượng và định tính", [KBB.Khung(
                "bang", "Khung bảng tích hợp kết quả định lượng và định tính",
                ["Nội dung tích hợp", "Kết quả định lượng", "Kết quả định tính", "Nhận định tích hợp"],
                dong_hh or [["Nội dung tích hợp", "…", "…", "Hội tụ / bổ sung / bất đồng"]],
                ["Mỗi nội dung được đối chiếu kết quả của hai cấu phần và kết luận là hội tụ, bổ sung cho nhau hoặc "
                 "bất đồng; trường hợp bất đồng được phân tích trong phần bàn luận."]
                # 22/11/2026 (GRAMMS 2008 mục 6): hiểu biết dự kiến thu được nhờ kết hợp, PI khai ở tích hợp
                + ([_cau(HH.tich_hop(n.meta).get("hieu_biet_du_kien"))]
                   if _co(HH.tich_hop(n.meta).get("hieu_biet_du_kien")) else []))]))
        dong, loi_ve = KBB.ve_chuong(cac_muc, 5, n.out, ve_anh=getattr(n, "ve_anh", False),
                                     mo_dau=KBB.gioi_thieu(ngu_canh))
        n.loi_ve_bieu_bang = loi_ve
        return dong + [""] + _ban_luan_han_che(n, dong)
    dong = ["# 5. DỰ KIẾN KẾT QUẢ", ""]
    muc = _muc_tieu(n)
    bang = bang_sap(n.sap_text)
    if not bang:
        for i, ten in enumerate(n.s("expected_results", "table_shells") or [], 1):
            dong += [f"**Bảng 5.{i}. {lam_sach(ten)}**", "", "| Nội dung | Kết quả |", "|---|---|", "| … | … |", ""]
    for i, (tieu_de, dong_bang) in enumerate(bang, 1):
        tieu = re.sub(r"^Bảng\s+[\w.]+[,.:]?\s*", "", lam_sach(tieu_de))
        dong += [f"**Bảng 5.{i}. {tieu}**", ""]
        for j, ln in enumerate(dong_bang):
            o = [x.strip() for x in ln.strip().strip("|").split("|")]
            if j == 1 and all(re.fullmatch(r":?-{2,}:?", x) for x in o):
                dong.append(ln)
                continue
            o = [_o_bang(x) for x in o]
            if j >= 2 and ";" in o[0] and not any(o[1:]):
                continue  # dòng liệt kê nhãn biến (tuổi; giới) của khung máy — không phải hàng của bảng
            if j >= 2 and not o[0]:
                o[0] = "…"
            dong.append("| " + " | ".join(x or "…" for x in o) + " |")
        dong.append("")
    HH = _hh()
    if HH.khoi(n.meta):
        so_bang = sum(1 for x in dong if x.startswith("**Bảng 5.")) + 1
        dong += [f"**Bảng 5.{so_bang}. Khung bảng tích hợp kết quả định lượng và định tính (joint display)**", "",
                 "| Nội dung tích hợp | Kết quả định lượng | Kết quả định tính | Nhận định tích hợp |",
                 "|---|---|---|---|"]
        for r in HH.chu_de_tich_hop(n.meta):
            dong.append(f"| {_hoa_dau(lam_sach(r['chu_de']))} | {_hoa_dau(lam_sach(r['dinh_luong'])) or '…'} | "
                        f"{_hoa_dau(lam_sach(r['dinh_tinh'])) or '…'} | Hội tụ / bổ sung / bất đồng |")
        dong += ["", "Mỗi nội dung được đối chiếu kết quả của hai cấu phần và kết luận là hội tụ, bổ sung cho nhau "
                     "hoặc bất đồng; trường hợp bất đồng được phân tích và trình bày trong phần bàn luận.", ""]
    dong += ["Kết quả sẽ được trình bày và bàn luận theo từng mục tiêu nghiên cứu"
             + (f" ({len(muc)} mục tiêu)" if len(muc) > 1 else "")
             + ", đối chiếu với các nghiên cứu đã công bố và nêu rõ ý nghĩa thực hành cũng như hạn chế của nghiên "
               "cứu.", ""]
    return dong + _ban_luan_han_che(n, dong)


def _ban_luan_han_che(n: "Nguon", dong_chuong: Sequence[str]) -> List[str]:
    """Hai mục cuối chương 5 (21/11/2026 — STROBE 18/19/21, RECORD 19.1): «Dự kiến bàn luận» theo từng mục tiêu và
    «Hạn chế của nghiên cứu và phạm vi suy rộng kết quả». Bộ chuyển khuôn BVQY175 giữ nguyên hai mục này (không thêm
    bản thứ hai)."""
    so = 1 + max([int(m.group(1)) for d in dong_chuong for m in [re.match(r"^## 5\.(\d+)\.", d)] if m] or [0])
    return (ban_luan_du_kien(n, dong_chuong, so)
            + [f"## 5.{so + 1}. Hạn chế của nghiên cứu và phạm vi suy rộng kết quả", ""] + han_che_suy_rong(n)
            + ap_dung_mo_hinh(n) + [""])


def ap_dung_mo_hinh(n: "Nguon") -> List[str]:
    """TRIPOD+AI 2024 mục 27a–c (22/11/2026): khả năng áp dụng mô hình trong chăm sóc hiện hành — xử lý dữ liệu đầu
    vào khi dùng mô hình, thao tác và trình độ người dùng cần có, bước nghiên cứu tiếp theo — theo lời khai của chủ
    nhiệm."""
    if n.thiet_ke != "prediction":
        return []
    return (_dong_khai(n, "Dữ liệu đầu vào khi áp dụng mô hình", _khai(n, "model_input_handling"), True)
            + _dong_khai(n, "Thao tác của người dùng với dữ liệu đầu vào", _khai(n, "model_user_interaction"), True)
            + _dong_khai(n, "Bước nghiên cứu tiếp theo", _khai(n, "model_next_steps"), True))


# Chặng của cả đề tài; lịch của MỘT người tham gia (sàng lọc → ngẫu nhiên hoá → can thiệp → đo) không có các chặng này.
_CHANG_DE_TAI = (r"hội đồng|phê duyệt|đạo đức", r"thu thập|trích (?:hồ sơ|số liệu|dữ liệu)",
                 r"kh(?:oá|óa) (?:dữ liệu|số liệu|sổ)", r"phân tích", r"bản thảo|viết bài", r"nghiệm thu|công bố|nộp ")


def _la_tien_do_de_tai(s: str) -> bool:
    """Chuỗi mũi tên có phải tiến độ của đề tài không: nêu tháng/năm dương lịch, hoặc từ hai chặng của đề tài trở lên
    (31/12/2026: tiến độ BTM và C1a viết bằng mũi tên, luật «có → là sơ đồ» thay cả đoạn bằng dấu chấm)."""
    return bool(re.search(r"(?<!\d)(?:0?[1-9]|1[0-2])/20\d{2}(?!\d)", s)) or \
        sum(bool(re.search(m, s, re.IGNORECASE)) for m in _CHANG_DE_TAI) >= 2


def _tien_do(chuoi: str) -> List[str]:
    s = lam_sach(chuoi)
    # sơ đồ các bước của một người tham gia không phải tiến độ ⇒ để trống cho chủ nhiệm lập lịch
    if not re.search(r"[0-9]", s) or ("→" in chuoi and not _la_tien_do_de_tai(s)):
        return [f"- Tiến độ: {CHAM}"]
    phan = re.findall(r"([^;:→]+?)\s+(\d+)\s*tháng", s.split(":", 1)[-1])
    if len(phan) < 2:
        return [f"- Tiến độ: {_cau(s)}"]
    dong = ["| Giai đoạn | Thời gian | Tháng thực hiện |", "|---|---|---|"]
    bat_dau = 1
    for ten, so in phan:
        so_i = int(so)
        dong.append(f"| {_cau(ten).rstrip('.')} | {so_i} tháng | {bat_dau}–{bat_dau + so_i - 1} |")
        bat_dau += so_i
    return dong


def chuong_ke_hoach(n: Nguon) -> List[str]:
    dong = ["# 6. KẾ HOẠCH THỰC HIỆN", "", "## 6.1. Nhân lực và phân công nhiệm vụ", ""]
    doi = n.meta.get("team") or n.s("resources", "team")
    dong += [_cau(doi) or CHAM, ""]
    if n.thiet_ke == "sr_ma":
        dong += _dong_khai(n, "Đóng góp của từng tác giả", _khai(n, "author_contributions") or (
            (n.meta.get("gate_params") or {}).get("G7") or {}).get("author_contributions"), True)
        bd = nguoi_bao_dam_tong_quan(n)
        dong += [f"- Người bảo đảm của tổng quan (chịu trách nhiệm toàn bộ nội dung): {bd or CHAM}", ""]
    dong += ["## 6.2. Tiến độ thực hiện", ""]
    dong += _tien_do(str(n.meta.get("timeline") or n.s("resources", "timeline") or "")) + [""]
    # 01/12/2026 (TN-HL-13): bước thử công cụ/tập huấn đặt TRƯỚC thu thập chính thức trên tiến độ — độ tin cậy của phép
    # đo được bảo đảm trước khi đo thật (đã khai ở `data_collection.pilot`, trước đây chỉ in ở mục công cụ)
    thu = n.s("data_collection", "pilot") or n.meta.get("pilot")
    if _co(thu):
        dong += [f"- Trước thu thập chính thức (thử nghiệm công cụ): {_cau(thu)}", ""]
    dong += ["## 6.3. Dự trù kinh phí", "", kinh_phi_tai_tro(n), "",
             _cau(n.meta.get("budget") or n.s("resources", "budget")) or CHAM, ""]
    kp = [r for r in (n.g1.get("budget") or []) if isinstance(r, dict) and _co(r.get("nhom"))]
    if kp:
        dong += ["| STT | Khoản chi | Số lượng | Đơn giá | Thành tiền |", "|---|---|---|---|---|"]
        dong += [f"| {i} | {lam_sach(r.get('nhom'))} | {lam_sach(r.get('so_luong')) or CHAM} | "
                 f"{lam_sach(r.get('don_gia')) or CHAM} | {lam_sach(r.get('thanh_tien')) or CHAM} |"
                 for i, r in enumerate(kp, 1)]
    else:
        dong.append(f"Dự toán chi tiết theo biểu mẫu của đơn vị: {CHAM}")
    dong.append("")
    dong += ["## 6.4. Kế hoạch quản lý dữ liệu", ""]
    for nhan, k in (("Lưu trữ", "storage"), ("Phân quyền truy cập", "access"), ("Thời hạn lưu", "retention"),
                    ("Khử định danh", "deidentification")):
        if _co(n.s("data_governance", k)):
            dong.append(f"- {nhan}: {_cau(n.s('data_governance', k))}")
    if n.thiet_ke != "sr_ma":
        dong.append(lam_sach_so_lieu(n))
    if n.thiet_ke == "rct":
        dong += _dong_khai(n, "Kế hoạch giám sát", n.g1.get("monitoring_plan"), True)
    dong += ["", "## 6.5. Đăng ký nghiên cứu và phổ biến kết quả", ""]
    for x in (n.s("registration_dissemination", "plan"), n.meta.get("dissemination_plan") or
              n.s("registration_dissemination", "dissemination")):
        if _co(x):
            dong.append(f"- {_cau(x)}")
    dong += cam_ket_cong_bo_moi_ket_qua(n, dong)
    dong += _dong_khai(n, "Sự tham gia của người bệnh và công chúng",
                       n.s("design_specific", "ppi_plan") or _khai(n, "ppi_plan"), n.thiet_ke in ("rct", "prediction"))
    dong += _dong_khai(n, "Sửa đổi đề cương", _khai(n, "protocol_amendment_plan"), n.thiet_ke in ("rct", "sr_ma"))
    dong += cam_ket_pham_vi_duyet(n, dong)
    dong.append(chia_se_tai_lieu(n))
    # 01/12/2026 (TN-TL-07): nơi lưu mã phân tích = đúng quy trình cổng G6 (kịch bản đối chiếu với SAP đã khoá) và G10
    # (kịch bản nằm trong bản kê gói phát hành); điều kiện chia sẻ mã là khai báo của chủ nhiệm, máy không tự hứa
    if n.thiet_ke != "qualitative":
        dong.append("- Mã phân tích: kịch bản phân tích được sinh từ kế hoạch phân tích đã khoá, đối chiếu với kế "
                    "hoạch đó trước khi chạy và lưu trong bản kê gói phát hành của đề tài.")
    dong.append("")
    return dong


# 29/11/2026 (K20 TN-DD-07): Tuyên bố Helsinki 2024 đoạn 36 đòi công bố hoặc công khai cả kết quả âm
# tính, chưa kết luận được lẫn dương tính. Đề tài BTM thiếu câu này (ô ⚪ «chưa chứng minh được») vì bộ sinh
# chỉ chép kế hoạch phổ biến của nguồn — đề tài mới có người tham gia nay mang cam kết mặc định; nguồn đã tự
# cam kết (khớp ĐÚNG luật đo của K20) thì không chép trùng. Tổng quan hệ thống không có người tham gia ⇒
# không áp (K20 xếp «không áp dụng»).
CAM_KET_CONG_BO = ("Công bố kết quả: mọi kết cục đã định trước trong kế hoạch phân tích được báo cáo đầy"
                   " đủ, bất kể kết quả có ủng hộ giả thuyết hay không, kể cả kết quả âm tính hoặc không có"
                   " ý nghĩa thống kê; mọi khác biệt so với kế hoạch đã khoá được nêu rõ và giải thích"
                   " (Tuyên bố Helsinki 2024, đoạn 36).")
_VE_GIA_THUYET = ("bất kể kết quả có ủng hộ giả thuyết hay không, kể cả kết quả âm tính hoặc không có"
                  " ý nghĩa thống kê")
_VE_MO_TA = "bất kể kết quả cao hay thấp hơn dự kiến, kể cả kết quả không thuận lợi hoặc chưa kết luận được"
CAM_KET_CONG_BO_DINH_TINH = ("Công bố kết quả: mọi phát hiện được báo cáo đầy đủ, bất kể kết quả có phù hợp"
                             " với giả định ban đầu hay không, kể cả các chủ đề trái chiều; mọi thay đổi so"
                             " với đề cương được nêu rõ và giải thích (Tuyên bố Helsinki 2024, đoạn 36).")


CAM_KET_PHAM_VI_DUYET = ("Phạm vi sử dụng dữ liệu: dữ liệu chỉ được dùng cho các mục tiêu đã nêu trong đề cương; mọi"
                         " sửa đổi đề cương hoặc kế hoạch phân tích và mọi phân tích ngoài các mục tiêu này chỉ thực"
                         " hiện sau khi Hội đồng Đạo đức chấp thuận.")


def cam_ket_pham_vi_duyet(n: Nguon, da_co: Sequence[str]) -> List[str]:
    """01/12/2026 (K20 TN-DD-10, đợt 2c): dòng cam kết dùng dữ liệu trong phạm vi Hội đồng Đạo đức chấp thuận cho mục
    6.5 (Helsinki 2024 §23; CIOMS 2016 HD 12) — rỗng khi không có người tham gia hoặc nguồn đã cam kết đúng luật đo."""
    if n.thiet_ke == "sr_ma":
        return []
    from tam_nguyen_tac_de_cuong import _cam_ket_pham_vi_duyet  # noqa: PLC0415 — một luật đo duy nhất (K20)

    if _cam_ket_pham_vi_duyet("\n".join(da_co)):
        return []
    return [f"- {CAM_KET_PHAM_VI_DUYET}"]


def cam_ket_cong_bo_moi_ket_qua(n: Nguon, da_co: Sequence[str]) -> List[str]:
    """Dòng cam kết công bố mọi kết quả cho mục 6.5 — rỗng khi không có người tham gia hoặc nguồn đã cam kết."""
    if n.thiet_ke == "sr_ma":
        return []
    from tam_nguyen_tac_de_cuong import _CONG_BO_MOI_KET_QUA_RE  # noqa: PLC0415 — một luật đo duy nhất (K20)

    if _CONG_BO_MOI_KET_QUA_RE.search("\n".join(da_co)):
        return []
    if n.thiet_ke == "qualitative":
        return [f"- {CAM_KET_CONG_BO_DINH_TINH}"]
    # đề tài chỉ mô tả không có giả thuyết hay kiểm định để nói «ủng hộ giả thuyết», «không có ý nghĩa thống kê»
    mo_ta = n.thiet_ke == "cross_sectional" and str(n.g3.get("hypothesis_type") or "").startswith("descriptive")
    return [f"- {CAM_KET_CONG_BO.replace(_VE_GIA_THUYET, _VE_MO_TA) if mo_ta else CAM_KET_CONG_BO}"]


#: Vai trò biến (`ma_tran_muc_tieu_bien.VAI_TRO`) ⇒ (tên vai, cách phân tích) ở Phụ lục A. 24/12/2026: chỉ nửa số vai có
#: tên nên khoảng 45 đề cương giả lập in «Biến khác, Theo kế hoạch phân tích» cho mã cụm, mã bộ ghép, biến dùng để ghép,
#: định nghĩa thay thế, lần đo trước…; phép thử nay đòi MỌI vai có tên. Cách phân tích rỗng ⇒ phương pháp chính của SAP.
VAI_PHU_LUC_A: Dict[str, Tuple[str, str]] = {
    "ket_cuc_chinh": ("Kết cục chính", ""),
    "ket_cuc_phu": ("Kết cục phụ", "Theo mục Xử lý và phân tích số liệu; diễn giải thăm dò"),
    "phoi_nhiem": ("Phơi nhiễm/nhóm so sánh", "Biến so sánh của mô hình chính"),
    "yeu_to": ("Yếu tố liên quan", "Đưa vào mô hình yếu tố liên quan"),
    "hiep_bien": ("Biến hiệu chỉnh", "Đưa vào mô hình hiệu chỉnh"),
    "mo_ta": ("Biến mô tả", "Thống kê mô tả"),
    "ton_hai": ("Tổn hại (biến cố bất lợi)", "Số và tỷ lệ người có biến cố theo từng nhóm (mô tả)"),
    "tuan_thu_de_cuong": ("Tuân thủ đề cương", "Xác định quần thể phân tích theo đề cương (phân tích độ nhạy)"),
    "dinh_nghia_thay_the": ("Định nghĩa thay thế", "Thay định nghĩa chính ở phân tích độ nhạy"),
    "phan_tang": ("Biến phân tầng", "Phân tích theo tầng (nhóm nhỏ hoặc độ nhạy)"),
    "thoi_gian": ("Biến thời gian", "Đưa vào mô hình chính (thời gian hoặc mẫu số của tỷ suất)"),
    "su_kien": ("Biến cố", "Chỉ báo biến cố của phân tích sống còn"),
    "cum": ("Cụm", "Tính tương quan giữa người cùng cụm vào sai số của ước lượng"),
    "trong_so": ("Trọng số", "Trọng số của từng người trong ước lượng"),
    "bo_ghep": ("Mã bộ ghép", "Điều kiện hoá mô hình chính theo bộ ghép"),
    "bien_ghep": ("Biến dùng để ghép", "Không vào mô hình có điều kiện; dùng khi gán đa trị và mô tả mẫu"),
    "do_truoc": ("Lần đo trước", "So với lần đo sau của cùng người"),
    "lan_do": ("Lần đo sớm hơn của kết cục", "Phân tích cùng kết cục theo thứ tự các lần đo"),
    "phep_do_so_sanh": ("Giá trị đo bằng phương pháp so sánh",
                        "Hiệu số với phương pháp cần đánh giá trên cùng người (Bland–Altman)"),
    "giai_doan": ("Giai đoạn tuyển", "Áp quy tắc dừng của thiết kế hai giai đoạn"),
    "ma_bien_the": ("Mã biến thể di truyền", "Khoá ghép hai bộ thống kê tóm tắt; không vào mô hình"),
    "sai_so_phoi_nhiem": ("Sai số chuẩn của liên quan với phơi nhiễm", "Tính thống kê F và trọng số"),
    "sai_so_ket_cuc": ("Sai số chuẩn của kết cục", "Trọng số nghịch đảo phương sai"),
    "tieu_thuan_tap": ("Cờ tiểu thuần tập", "Dựng tập nguy cơ có trọng số của mô hình Cox"),
    # tên vai của ma trận cũ (trước khi chuẩn hoá VAI_TRO) vẫn đọc được
    "phan_nhom": ("Biến phân nhóm", "Phân tích nhóm nhỏ"),
    "thoi_gian_den_su_kien": ("Thời gian đến biến cố", "Theo kế hoạch phân tích"),
    "chi_phi": ("Chi phí", "Theo kế hoạch phân tích"), "du_bao": ("Biến dự báo", "Theo kế hoạch phân tích"),
    "tham_chieu": ("Tiêu chuẩn tham chiếu", "Theo kế hoạch phân tích"),
    "xet_nghiem": ("Xét nghiệm đánh giá", "Theo kế hoạch phân tích"),
    "nhieu": ("Biến nhiễu", "Đưa vào mô hình hiệu chỉnh"),
    "dieu_chinh": ("Biến điều chỉnh tác động", "Theo kế hoạch phân tích"),
}


def phu_luc_a(n: Nguon) -> List[str]:
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    dong = ["# PHỤ LỤC A. TÓM TẮT KẾ HOẠCH PHÂN TÍCH THỐNG KÊ", ""]
    if not n.ma_tran:
        return dong + [f"Tóm tắt kế hoạch phân tích: {CHAM}", ""]
    ten_vai = {k: v[0] for k, v in VAI_PHU_LUC_A.items()}
    pp_chinh = _hoa_dau(_thuong(n.s("analysis", "primary_method")))
    # 11/12/2026 (YC-06): loạt N-of-1 — hiệp biến chỉ mô tả (không có mô hình hiệu chỉnh), chu kỳ sớm hơn là phần của
    # kết cục chính, tác hại theo điều kiện (CENT 2015 mục 19); khuôn chung in «Đưa vào mô hình hiệu chỉnh»
    rieng: Dict[str, str] = {}
    if ma_bien_the(n) == "n_of_1":
        ten_vai.update({"hiep_bien": "Đặc điểm nền", "lan_do": "Kết cục chính — chu kỳ sớm hơn"})
        rieng = {"hiep_bien": "Mô tả đặc điểm lúc vào; không đưa vào mô hình (mỗi người là đối chứng của chính mình)",
                 "lan_do": "Hiệu B − A của chu kỳ, gộp vào ước lượng từng người và ước lượng quần thể",
                 "ton_hai": "Số và tỷ lệ người có biến cố theo từng điều kiện (mô tả)"}
    elif ma_bien_the(n) == "ecological":
        ten_vai["thoi_gian"] = "Mẫu số của tỷ suất"
        rieng = {"thoi_gian": "Đưa vào mô hình chính làm mẫu số của tỷ suất"}
    elif BTTK.tu_doi_chung(getattr(n, "meta", None)):
        ten_vai["bien_ghep"] = "Đặc điểm không đổi của người bệnh"
        rieng = {"bo_ghep": "Điều kiện hoá mô hình chính theo từng người bệnh",
                 "bien_ghep": "Tự triệt tiêu trong mô hình có điều kiện; dùng khi gán đa trị và mô tả mẫu"}
    dong += ["| Mục tiêu | Biến | Vai trò | Cách phân tích |", "|---|---|---|---|"]
    for r in n.ma_tran:
        vai, ten_bien = r.get("vai_tro", ""), lam_sach(r.get("khai_niem"))
        cach = (rieng.get(vai) or VAI_PHU_LUC_A.get(vai, ("", "Theo kế hoạch phân tích"))[1] or pp_chinh
                or "Mô hình chính")
        if vai == "dinh_nghia_thay_the":  # cùng khái niệm với định nghĩa chính ⇒ nêu biến nào thay (24/12/2026)
            nhan = lam_sach(NHAN_BIEN.get(str(r.get("bien") or "").strip()))
            ten_bien += f": {nhan}" if nhan and nhan.casefold() not in ten_bien.casefold() else ""
        dong.append(f"| {lam_sach(r.get('muc_tieu'))} | {ten_bien} | {ten_vai.get(vai, 'Biến khác')} | {cach} |")
    return dong + [""]


def thong_tin_chung(n: Nguon) -> List[str]:
    ten = lam_sach(n.meta.get("title") or n.s("title"))
    adm = n.meta.get("administrative") or {}
    pi = lam_sach(adm.get("principal_investigator")) or CHAM
    pi_cd = lam_sach(adm.get("pi_title"))
    thoi_gian = _hoa_dau(_thoi_gian(n.g1.get("study_period") or n.s("design", "period")))
    phien_ban = re.sub(r"-?canary$", "", lam_sach(n.g1.get("protocol_version") or n.s("document", "version")),
                       flags=re.IGNORECASE)
    nam = (re.findall(r"20\d{2}", lam_sach(n.s("document", "date"))) or ["……"])[0]
    # lệ «Đồng bộ đề cương nộp» (viet-ban-thao, 15/11/2026): phiên bản = protocol_version; ngày để dòng chấm cho PI điền
    dong = ["# ĐỀ CƯƠNG NGHIÊN CỨU KHOA HỌC", "", f"## {ten.upper()}", "",
            f"**Phiên bản đề cương:** {phien_ban or '1.0'}, ngày ……/……/{nam}", ""]
    dong += ["## THÔNG TIN CHUNG VỀ ĐỀ TÀI", "", "| Mục | Nội dung |", "|---|---|",
             f"| Tên đề tài | {ten} |",
             f"| Chủ nhiệm đề tài | {pi}{', ' + pi_cd if pi_cd else ''} |",
             f"| Đơn vị thực hiện | {lam_sach(n.g1.get('setting') or n.s('design', 'setting')) or CHAM} |",
             # 22/11/2026 (SPIRIT 2025 mục 3b): địa chỉ liên hệ của đơn vị chủ trì — địa chỉ tổ chức, không phải PII
             *([f"| Địa chỉ liên hệ của đơn vị chủ trì | {lam_sach(adm.get('dia_chi_don_vi_chu_tri')) or CHAM} |"]
               if _co(adm.get("dia_chi_don_vi_chu_tri")) or n.thiet_ke == "rct" else []),
             f"| Thiết kế | {_hoa_dau(_ha_hoa_nhan_manh(ten_thiet_ke(n))) or CHAM} |",
             *([f"| Nguồn số liệu | {_hoa_dau(nguon_do_chinh(n))} |"] if nguon_do_chinh(n) else []),
             f"| Thời gian thực hiện | {thoi_gian or CHAM} |",
             f"| Kinh phí | {lam_sach(n.meta.get('budget') or n.s('resources', 'budget')) or CHAM} |",
             f"| Phiên bản đề cương | {phien_ban or '1.0'} |", ""]
    return dong


def tom_tat(n: Nguon) -> List[str]:
    tt = n.meta.get("summary") or n.s("summary")
    if not _co(tt):
        return []
    return ["## TÓM TẮT ĐỀ CƯƠNG", "", _cau(n.td.thay(str(tt))), ""]


def _bo_tltk(van: str) -> str:
    """Bỏ danh mục tài liệu tham khảo (tên tác giả «Nguyen HA», «SD» trong tên tạp chí… không phải chữ viết tắt của
    văn bản) — 20/11/2026, K11 bắt mục «HA», «SD», «DE» thừa ở đề cương máy sinh."""
    m = re.search(r"^#{1,2}\s+(?:\d+\.\s*)?TÀI LIỆU THAM KHẢO.*$", van, re.M)
    if not m:
        return van
    j = re.search(r"^#{1,2}\s+PHỤ LỤC", van[m.end():], re.M)
    return van[:m.start()] + (van[m.end() + j.start():] if j else "")


def _khoa_van_viet(k: str) -> str:
    return k.upper().replace("Đ", "D~")


def viet_tat(than: str) -> List[str]:
    """Bảng chữ viết tắt: chỉ mục DÙNG trong văn bản (ngoài danh mục tài liệu tham khảo; «ĐN1», «MT2» tính là dùng),
    xếp theo bảng chữ cái tiếng Việt (K11 của kiem_de_cuong_nop_hoi_dong)."""
    # 06/12/2026 (M5 trọn vòng, đọc từng chữ đề cương nộp): câu tìm PubMed trong ô mã (`…`) có toán tử «OR» — bản cũ
    # coi là chữ viết tắt «OR = tỷ số chênh» cho đề tài không có tỷ số chênh nào
    van = re.sub(r"`[^`\n]*`", " ", _bo_tltk(than))
    co = [(k, v) for k, v in _VIET_TAT.items()
          if re.search(rf"(?<![\w-]){re.escape(k)}(?:\d|(?![\w-]))", van)]
    if not co:
        return []
    # ICC của độ tin cậy/đồng thuận là «nội LỚP»; «nội cụm» chỉ đúng cho thiết kế cụm (đề cương đồng thuận viết «hệ số
    # tương quan nội lớp» ở phần phân tích mà bảng viết tắt ghi «nội cụm»)
    if re.search(r"tương quan nội lớp", van, re.I) and not re.search(r"tương quan nội cụm|theo cụm|mẫu cụm", van, re.I):
        co = [(k, "Hệ số tương quan nội lớp (intraclass correlation coefficient)" if k == "ICC" else v) for k, v in co]
    return ["## DANH MỤC CHỮ VIẾT TẮT", "", "| Viết tắt | Nghĩa |", "|---|---|"] + [
        f"| {k} | {v} |" for k, v in sorted(co, key=lambda kv: _khoa_van_viet(kv[0]))] + [""]


def _pmid_phuong_phap_hoc() -> set:
    """PMID tài liệu phương pháp/chuẩn mà hệ dẫn: bảng căn cứ G3 (`cap_doi_pmid_he_thong`) và mọi mô-đun phương pháp
    (`pmid_phuong_phap_cua_he`, 24/12/2026)."""
    try:
        import protocol_checklist_items as PCI  # noqa: PLC0415

        return {str(v) for v in PCI.cap_doi_pmid_he_thong().values()} | PCI.pmid_phuong_phap_cua_he()
    except ImportError:
        return set()


def _cau_phuong_phap_hoc(n: Nguon) -> List[str]:
    """Một câu dẫn tài liệu PHƯƠNG PHÁP (cỡ mẫu, chuẩn báo cáo…) mà văn bản cổng dẫn nhưng thân đề cương chưa nhắc tự
    nhiên — đặt ở mục cỡ mẫu thay vì dồn vào phần tổng quan bằng chứng (17/11/2026)."""
    # 20/11/2026 (K12): mỗi tài liệu phương pháp gắn với TÊN BÀI của nó thay vì một ngoặc gộp «[a–b]» — đọc được tài
    # liệu nào đỡ việc gì, và không có khối trích dẫn độn.
    muc = []
    for p in getattr(n, "pp_con_lai", ()) or ():
        ten = lam_sach(str((n.td.md.get(p) or {}).get("title") or "")).rstrip(".")
        # tài liệu tự nói dành cho loại nghiên cứu khác (SAP của thử nghiệm, sai lệch của nghiên cứu quan sát) thì bỏ
        ghi = ""
        tk = getattr(n, "thiet_ke", "")
        if tk and tk != "rct" and re.search(r"statistical analysis plan", ten, re.I) and re.search(
                r"clinical trial", ten, re.I):
            ghi = " (viết cho thử nghiệm; đề tài áp dụng các mục không riêng cho thử nghiệm)"
        elif (re.search(r"observational|non-?randomi", ten, re.I) if tk == "rct" else
                tk in ("cohort", "case_control", "cross_sectional", "diagnostic", "prediction", "qualitative")
                and not ma_bien_the(n) and re.search(r"clinical trial|randomi[sz]ed", ten, re.I)):
            continue
        k = n.td.so(p)
        if k:
            muc.append(f"“{ten}” [{k}]{ghi}" if ten else f"tài liệu [{k}]")
    if not muc:
        return []
    # 17/11/2026 (phản biện máy vòng 3, 3/16 đề tài): danh sách gồm cả CHUẨN BÁO CÁO (SPIRIT 2025, CONSORT) — câu cũ
    # gọi chung là «hướng dẫn phương pháp học» cho cỡ mẫu nên bị bắt là trích không đúng ngữ cảnh.
    return [f"Việc xác định cỡ mẫu, lập kế hoạch phân tích và trình bày đề cương tham khảo các tài liệu phương pháp "
            f"học và chuẩn báo cáo sau: {'; '.join(muc)}.", ""]


def _than(n: Nguon, con_lai: Sequence[str]) -> List[str]:
    return (chuong_dat_van_de(n) + chuong_muc_tieu(n) + chuong_tong_quan(n, con_lai) + chuong_phuong_phap(n)
            + chuong_du_kien(n) + chuong_ke_hoach(n))


def dung_de_cuong(n: Nguon) -> str:
    """Toàn văn Markdown của bản đề cương nộp.

    Hai lượt: lượt 1 biết nguồn nào được nhắc tự nhiên trong văn; nguồn ứng viên còn lại (SAP, đề cương lắp, tham số
    G3, danh mục trích dẫn) được dẫn MỘT câu cuối phần bằng chứng ở lượt 2 — số Vancouver theo thứ tự xuất hiện."""
    import gioi_tinh_sager as GTS  # noqa: PLC0415 — nạp trễ: mô-đun đó đọc lại tệp này

    nhap = TrichDan(n.td.md, n.td.cho_phep)
    that, n.td = n.td, nhap
    n.pp_con_lai, n.gioi = (), {}
    than = _than(n, ())
    tu_nhien = set(nhap.thu_tu)
    # 26/12/2026 (SAGER 2016): đề cương có phân tích theo giới tính mà lượt đầu còn thiếu câu nào của chuẩn thì viết câu
    # đó đúng chỗ; đo bằng chính bộ chấm K17. Câu thêm có thể mang trích dẫn ⇒ gom lại nguồn được nhắc trong văn
    n.gioi = GTS.cau_de_cuong(n, "\n".join([*than, "# PHỤ LỤC D. BẢNG BIẾN SỐ VÀ MÃ HOÁ", "", *bang_bien_so(n)]))
    if n.gioi:
        n.td, ve, n.ve_anh = TrichDan(that.md, that.cho_phep), getattr(n, "ve_anh", False), False
        _than(n, ())
        tu_nhien, n.ve_anh = set(n.td.thu_tu), ve
    n.td = TrichDan(that.md, that.cho_phep)
    con_lai = [p for p in n.ung_vien if p not in tu_nhien]
    n.pp_con_lai = [p for p in con_lai if la_tai_lieu_phuong_phap(n, p)]  # tài liệu phương pháp ⇒ mục cỡ mẫu (chương 4)
    than = _than(n, [p for p in con_lai if p not in n.pp_con_lai])
    tltk = n.td.danh_muc()
    than += ["# 7. TÀI LIỆU THAM KHẢO", ""] + (tltk or [f"Danh mục tài liệu tham khảo: {CHAM}"]) + [""]
    than += phu_luc_a(n)
    if n.thiet_ke != "sr_ma":
        if n.g2.get("icf_waiver_requested"):
            than += ["# PHỤ LỤC B. ĐƠN ĐỀ NGHỊ MIỄN ĐỒNG THUẬN THAM GIA NGHIÊN CỨU", ""] + don_mien_dong_thuan(n) + [""]
        else:
            than += ["# PHỤ LỤC B. BẢN THÔNG TIN VÀ PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU", ""] + phieu_dong_y(n) + [""]
    hon_hop = bool(_hh().khoi(n.meta))
    ten_c = ("PHIẾU TRÍCH XUẤT DỮ LIỆU" if n.thiet_ke == "sr_ma" else
             "BỘ CÂU HỎI PHỎNG VẤN VÀ PHIẾU THU THẬP THÔNG TIN" if n.thiet_ke == "qualitative" else
             "PHIẾU THU THẬP SỐ LIỆU VÀ HƯỚNG DẪN PHỎNG VẤN" if hon_hop else
             "PHIẾU THU THẬP SỐ LIỆU")
    than += [f"# PHỤ LỤC C. {ten_c}", ""]
    if n.thiet_ke == "qualitative":
        than += huong_dan_phong_van(n) + ["**PHIẾU THÔNG TIN NGƯỜI THAM GIA**", ""]
    if hon_hop:
        than += ["**C1. PHIẾU THU THẬP SỐ LIỆU (CẤU PHẦN ĐỊNH LƯỢNG)**", ""]
    than += phieu_thu_thap(n) + [""]
    if hon_hop:
        than += ["**C2. CẤU PHẦN ĐỊNH TÍNH**", ""] + huong_dan_phong_van(n, _hh().dinh_tinh(n.meta))
    than += ["# PHỤ LỤC D. BẢNG BIẾN SỐ VÀ MÃ HOÁ", ""] + bang_bien_so(n) + [""]
    dau = thong_tin_chung(n) + tom_tat(n)
    van = "\n".join(dau + viet_tat("\n".join(than)) + than)
    # RECORD 19.1 cần TOÀN văn (phụ lục, phiếu) để biết đề tài có dùng dữ liệu thường quy không — cùng phép đo của K17
    van = van.replace(DAU_THUONG_QUY, "\n".join(he_qua_thuong_quy(n, van)))
    van = van.replace(DAU_DOI_CHIEU_MA, "\n".join(kiem_dinh_ma(n, van)))
    chon = chon_quan_the_thuong_quy(n, van)
    van = van.replace(DAU_CHON_THUONG_QUY, "\n".join(chon + dem_khong_tham_gia(n, van + "\n" + "\n".join(chon))))
    van = van.replace(DAU_TRICH_LAI, "\n".join(trich_lai_doc_lap(n, van)))
    return don_cuoi(van)


DAU_TRICH_LAI = "@@TRICH_LAI_DOC_LAP@@"
# 02/12/2026: KHÔNG viết tắt «ICC» trong hai câu dưới. Lượt giả lập cắt ngang đo được: chữ «ICC» làm điều kiện CUM của
# K17 (`kiem_chuan_de_cuong_theo_muc.CUM` có `\bICC\b`) tưởng đề tài chọn mẫu cụm ⇒ đòi STROBE 12d «phân tích tính
# chiến lược chọn mẫu» cho đề tài không có cụm; bảng chữ viết tắt của bộ sinh cũng định nghĩa ICC là «tương quan nội
# CỤM» (_VIET_TAT) ⇒ sai nghĩa với ICC độ tin cậy. Thuật ngữ đầy đủ «hệ số tương quan nội lớp» vẫn được K20 nhận.
TRICH_LAI_DAY_DU = ("- Độ tin cậy giữa người trích: một người thứ hai, độc lập với người trích chính và không"
                    " xem bản trích chính, trích lại một mẫu hồ sơ chọn ngẫu nhiên theo cùng phiếu và quy tắc trích;"
                    " đồng thuận giữa hai người trích được báo bằng hệ số kappa (biến phân loại) hoặc hệ số tương quan"
                    " nội lớp (biến liên tục) kèm khoảng tin cậy 95%, tính trên bản trích trước hoà giải; bất đồng"
                    " được hoà giải theo quy tắc trích viết sẵn.")
TRICH_LAI_HE_SO = ("- Đồng thuận giữa hai người trích được báo bằng hệ số kappa (biến phân loại) hoặc hệ số tương quan"
                   " nội lớp (biến liên tục) kèm khoảng tin cậy 95%, tính trên bản trích trước hoà giải.")


def trich_lai_doc_lap(n: "Nguon", van: str) -> List[str]:
    """02/12/2026 (TN-KQ-02, CI #464 đỏ 11 kịch bản giả lập): đề tài trích hồ sơ bệnh án thủ công mà nguồn chưa nêu
    người thứ hai trích lại độc lập kèm hệ số đồng thuận ⇒ bộ sinh viết phần còn thiếu vào mục công cụ (đo độ tin cậy
    giữa người trích — Gilbert 1996, PMID 8599488). Đo bằng CHÍNH luật của K20 (`thieu_trich_lai_ho_so`, trên toàn văn
    đã chia phần) nên câu chèn và chốt không bao giờ lệch nhau. Không trích tay hoặc nguồn đã đủ ⇒ rỗng; tổng quan hệ
    thống theo nhánh PRISMA-P riêng ⇒ rỗng. Không tự đặt tỷ lệ hồ sơ trích lại (không có nguồn) — chủ nhiệm khai ở
    nguồn khi cần."""
    if n.thiet_ke == "sr_ma":
        return []
    from tam_nguyen_tac_de_cuong import thieu_trich_lai_ho_so  # noqa: PLC0415 — một luật đo duy nhất (K20)

    thieu = thieu_trich_lai_ho_so(van.replace(DAU_TRICH_LAI, ""))
    if not thieu:
        return []
    return [TRICH_LAI_HE_SO if thieu == ["hệ số đồng thuận"] else TRICH_LAI_DAY_DU]


def dem_khong_tham_gia(n: "Nguon", van: str) -> List[str]:
    """01/12/2026 (K20 TN-DD-09, đợt 2c): người từ chối hoặc người/hồ sơ bị loại không cho dữ liệu vào nghiên cứu —
    thông tin về họ (sơ đồ chọn theo STROBE 2007 mục 13 / RECORD 2015 mục 13.1; đánh giá sai lệch chọn) chỉ là số đếm
    theo lý do, không định danh. Đề tài nguồn đã viết câu đạt ĐÚNG luật đo của K20 (đo trên toàn văn) thì không chép
    trùng. Tổng quan hệ thống không có người tham gia ⇒ rỗng."""
    if n.thiet_ke == "sr_ma":
        return []
    from tam_nguyen_tac_de_cuong import (  # noqa: PLC0415 — một luật đo duy nhất (K20)
        _KHONG_DINH_DANH_RE,
        _KHONG_THAM_GIA_RE,
        _THU_NGUOI_TU_CHOI_RE,
        _TONG_HOP_RE,
        _cau,
    )

    for c in _cau(van):
        if (_THU_NGUOI_TU_CHOI_RE.search(c) or _KHONG_THAM_GIA_RE.search(c)) and (
                _KHONG_DINH_DANH_RE.search(c) or (_KHONG_THAM_GIA_RE.search(c) and _TONG_HOP_RE.search(c))):
            return []
    # 08/12/2026: đề tài HỖN HỢP/tiến cứu có dùng thêm dữ liệu thường quy vẫn tuyển NGƯỜI — người có thể từ chối; chỉ
    # đề tài toàn dữ liệu có sẵn mới đếm hồ sơ
    doi = "hồ sơ" if du_lieu_thuong_quy(n, van) and not _tuyen_nguoi(n) else "người"
    if don_vi_khu_vuc(n):
        doi = "khu vực"  # 17/12/2026: sinh thái — sơ đồ chọn đếm khu vực (STROBE 2007 mục 13 cho đơn vị phân tích)
    tu_choi = "" if doi == "hồ sơ" else " từ chối hoặc"
    return [f"- Sơ đồ chọn ghi số {doi} ở từng bước và số {doi}{tu_choi} không đủ tiêu chuẩn theo từng lý do, chỉ ở "
            "dạng số liệu tổng hợp, không định danh.", ""]


def don_cuoi(van: str) -> str:
    """Lượt dọn cuối trên TOÀN văn bản. 17/11/2026 (phản biện máy, BTM): «… 28/02/2027..» — câu nguồn đã có dấu chấm,
    khuôn thêm một dấu nữa. Không đụng «...» hay dòng chấm «………» để chủ nhiệm điền tay."""
    van = re.sub(r"\n{3,}", "\n\n", van)
    van = re.sub(r"(?<![.…])\.\.(?![.…])", ".", van)
    return _chuan_viet(van).rstrip() + "\n"


_NGAY_ISO_VAN_RE = re.compile(r"(?<![\w-])((?:19|20)\d{2})-([01]\d)-([0-3]\d)(?![\w-])")
_SO_0_CHAM_RE = re.compile(r"(?<![\w.,])0\.(\d+)(?![\d.])")
_DONG_TIM_KIEM_RE = re.compile(r"\[(?:Mesh|tiab|pt|ti|tw|majr|dp)\]", re.I)


def _chuan_viet(van: str) -> str:
    """Chuẩn trình bày tiếng Việt (K11, 20/11/2026) trên văn bản máy sinh: ngoặc kép “…” thay «…», ngày dd/mm/yyyy thay
    ISO. Không đụng danh mục tài liệu tham khảo (giữ nguyên văn), mã trong `…`, dòng chuỗi tìm kiếm."""
    ra, trong_tltk = [], False
    for d in van.split("\n"):
        if re.match(r"^#{1,2}\s", d):
            trong_tltk = "TÀI LIỆU THAM KHẢO" in d.upper()
        if trong_tltk or _DONG_TIM_KIEM_RE.search(d):
            ra.append(d)
            continue
        manh = re.split(r"(`[^`]*`)", d)
        for i in range(0, len(manh), 2):
            x = manh[i].replace("«", "“").replace("»", "”")
            x = _SO_0_CHAM_RE.sub(r"0,\1", x)  # «biên Δ = 0.1» (giá trị G3 chèn thô) ⇒ «0,1» (giả lập RCT NI)
            manh[i] = _NGAY_ISO_VAN_RE.sub(r"\3/\2/\1", x)
        ra.append("".join(manh))
    return "\n".join(ra)


# ══════════════════════════════════════════════════════════════════════════════════════════════════ ghi + kiểm
def la_ban_may(p: Path) -> bool:
    """Tệp hiện có là bản máy CHƯA ai sửa: nội dung khớp sha256 trong dấu `_dau_may_sinh/` (hoặc còn dòng dấu cũ
    `DAU_MAY` trong văn bản — bản sinh trước 17/11/2026)."""
    try:
        noi = p.read_text(encoding="utf-8")
    except OSError:
        return False
    if DAU_MAY in noi[:2000]:
        return True
    import dau_may_sinh as DMS  # noqa: PLC0415

    dau = DMS.doc_dau(p)
    return bool(dau) and dau.get("sha256") == DMS.bam_noi_dung(noi)


def xuat_word(out_dir: Path, study: str, van: str, n: Optional[Nguon] = None) -> Optional[str]:
    """Xuất bản Word của đề cương nộp từ chuỗi Markdown `van` (trang bìa từ study_meta). Dùng chung cho `sinh` và lệnh
    thay chương của `khung_bieu_bang` (19/11/2026). Không có python-docx ⇒ None."""
    out_dir = Path(out_dir)
    n = n or Nguon(out_dir, study)
    docx_p = out_dir / (TEN.format(study=study) + ".docx")
    try:
        import md2docx_vn  # noqa: PLC0415
    except ImportError:
        return None
    # 19/11/2026: văn bản đã tự mang bìa/tiêu đề («# ĐỀ CƯƠNG NGHIÊN CỨU KHOA HỌC», dòng cơ quan chủ quản) ⇒ KHÔNG thêm
    # trang bìa máy — bản cũ thêm cả bìa máy lẫn mục lục tự động TRƯỚC bìa của chính văn bản (hai bìa; C1a/BTM đều xuất
    # lại tay không bìa máy để tránh).
    # 21/11/2026: văn bản theo khuôn hướng dẫn chung BVQY175 (có «# CHƯƠNG 1.») ⇒ chế độ khuôn của md2docx (14pt, giãn
    # 1,5, lề 3,5/2/3/3 cm, bìa không số trang, phần đầu số La Mã, từ Đặt vấn đề số Ả rập, mục lục tự động)
    # 13/12/2026: bản Word NỘP dàn trang thân ≤ trần số trang (dời nguyên văn chi tiết sang phụ lục) — một đường xuất
    # duy nhất ở `khuon_de_cuong_bvqy175.xuat_word`; bản .md giữ đầy đủ.
    if re.search(r"^# CHƯƠNG 1\.", van, re.M):
        import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415

        KDC.xuat_word(van, docx_p)
        return str(docx_p)
    dau = "\n".join(van.lstrip().splitlines()[:14]).upper()
    if "ĐỀ CƯƠNG NGHIÊN CỨU" in dau or "BỘ QUỐC PHÒNG" in dau or "BỘ Y TẾ" in dau:
        md2docx_vn.markdown_to_docx(van, docx_p)
        return str(docx_p)
    tieu_de = lam_sach(n.meta.get("title") or n.s("title"))
    chu_nhiem = lam_sach((n.meta.get("administrative") or {}).get("principal_investigator"))
    trang_bia = {"org_lines": [lam_sach(x) for x in (n.meta.get("org_lines") or []) if _co(x)],
                 "doc_type": "ĐỀ CƯƠNG NGHIÊN CỨU KHOA HỌC", "title": tieu_de,
                 "meta_lines": [f"Chủ nhiệm đề tài: {chu_nhiem or CHAM}"],
                 "place_year": lam_sach(n.meta.get("place_year")) or ""}
    md2docx_vn.markdown_to_docx(van, docx_p, title_page=trang_bia)
    return str(docx_p)


def dung_khuon(study: str, ep: Optional[bool] = None) -> bool:
    """Có dựng theo khuôn hướng dẫn chung BVQY175 không: cờ dòng lệnh thắng; không cờ ⇒ đề tài mang mã «…BVQY175» (quy
    ước đặt mã đề tài của bệnh viện) dùng khuôn, đề tài khác giữ cấu trúc cũ."""
    return ep if ep is not None else study.upper().endswith("BVQY175")


def sinh(out_dir: Path, study: str, ghi: bool = False, khuon: Optional[bool] = None) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    md_p = out_dir / (TEN.format(study=study) + ".md")
    if not (out_dir / "study_meta.json").is_file():
        return {"ma": 2, "loi": ["thiếu study_meta.json"], "md": str(md_p)}
    if md_p.is_file() and not la_ban_may(md_p):
        return {"ma": 4, "loi": [f"{md_p.name} là bản VIẾT TAY (không mang dấu máy) — không ghi đè"], "md": str(md_p)}
    n = Nguon(out_dir, study)
    n.ve_anh = ghi  # hình/biểu đồ của chương 5 chỉ vẽ ra đĩa khi ghi thật
    van = dung_de_cuong(n)
    khuon_bao_cao: List[str] = []
    if dung_khuon(study, khuon):
        import khuon_de_cuong_bvqy175 as KDC  # noqa: PLC0415

        # 22/11/2026: khối ký bìa phụ theo đơn vị của chủ nhiệm khai trong hồ sơ (Viện/Trung tâm/trực thuộc bệnh viện)
        ket = KDC.chuyen(van, don_vi=KDC.don_vi_ho_so(n.meta))
        van, khuon_bao_cao = ket.md, ket.bao_cao + [f"⚠ {x}" for x in ket.canh_bao]

    # cửa ra Markdown chung (06/12/2026): cùng lõi chuẩn chữ K11 với Word — .md, dấu bản máy và .docx dựng từ MỘT bản
    van = CTB.chuan_hoa_chu_vn(van)
    kq: Dict[str, Any] = {"md": str(md_p), "so_dong": van.count("\n"), "trich_dan": len(n.td.thu_tu), "ghi": ghi}
    if khuon_bao_cao:
        kq["khuon_bvqy175"] = khuon_bao_cao
    if getattr(n, "loi_ve_bieu_bang", None):
        kq["loi_ve_bieu_bang"] = n.loi_ve_bieu_bang
    if not ghi:
        kq["ma"] = 0
        return kq
    CTB.luu_md(md_p, van)  # luỹ đẳng — van đã chuẩn hoá ở trên
    import dau_may_sinh as DMS  # noqa: PLC0415 — dấu bản máy NGOÀI văn bản (văn bản nộp không mang dấu vết máy)

    DMS.ghi_dau(md_p, van, {"study": study}, "sinh_de_cuong_nop_hoi_dong.py")
    kq["docx"] = xuat_word(out_dir, study, van, n)
    import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

    kq["loi"] = KDN.kiem(out_dir, study)
    # 30/12/2026: K23 chỉ nhắc (không vào `loi`): nói phần tổng quan còn thiếu gì và ai soạn
    kq["canh_bao"] = KDN.canh_bao_k23(out_dir, study)
    kq["ma"] = 0 if not kq["loi"] else 1
    return kq


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sinh đề cương nộp Hội đồng từ quyết định đã chốt.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--exports-root", default=str(BASE / "exports"))
    ap.add_argument("--ghi", action="store_true", help="ghi tệp (mặc định chạy khô)")
    ap.add_argument("--json", action="store_true")
    kh = ap.add_mutually_exclusive_group()
    kh.add_argument("--khuon-bvqy175", dest="khuon", action="store_true", default=None,
                    help="dựng theo khuôn hướng dẫn chung BVQY175 (mặc định cho mã đề tài …BVQY175)")
    kh.add_argument("--khong-khuon", dest="khuon", action="store_false", help="giữ cấu trúc cũ 1–7")
    ap.set_defaults(khuon=None)
    a = ap.parse_args(argv)
    kq = sinh(Path(a.exports_root) / a.study, a.study, ghi=a.ghi, khuon=a.khuon)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2))
    else:
        print(("Đã ghi" if kq.get("ghi") else "Chạy khô") + f": {kq.get('md')} ({kq.get('so_dong', 0)} dòng, "
              f"{kq.get('trich_dan', 0)} trích dẫn)")
        for d in kq.get("khuon_bvqy175") or []:
            print(f"  • khuôn hướng dẫn chung BVQY175: {d}")
        for d in kq.get("loi") or []:
            print(f"  ✗ {d}")
        for d in kq.get("canh_bao") or []:
            print(f"  ⚠ {d}")
        if kq.get("ghi") and not kq.get("loi"):
            print("  ✓ K1–K7 đạt")
    return int(kq.get("ma", 1))


if __name__ == "__main__":
    raise SystemExit(main())
