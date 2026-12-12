"""Nhãn chủ đề HIỂN THỊ theo nội dung tiêu đề (CAPA-20261212-01, hướng 3).

Vì sao cần: trường `EvidenceItem.clinical_area` mang nhãn của TRUY VẤN đã tìm ra bản ghi
(`app/services/ingestion.py::_fetch` gọi `client.search(query, clinical_area=area)` theo kế hoạch
`CLINICAL_AREAS`), KHÔNG phải chủ đề của bài. Nguồn tìm mờ (Crossref, Europe PMC, OpenAlex,
ClinicalTrials.gov) trả cả bài lệch chủ đề, nên bản tin 12/12/2026 in «Hepatocellular Carcinoma
Guidelines» và «ASCO Biliary Tract Cancer» dưới nhãn Tim mạch, «ACG Clinical Guideline: Preventive
Care for Patients With Cirrhosis» dưới nhãn Cơ xương khớp.

Trường lưu GIỮ NGUYÊN nghĩa «truy vấn nào tìm ra bài» (độ phủ quét, giám sát theo chủ đề đọc nó).
Hàm ở đây chỉ quyết nhãn để IN cho bác sĩ đọc:

- Nhãn lưu không thuộc bảng từ khoá (vd «An toàn thuốc», «Tạp chí hàng đầu», trống) ⇒ giữ nguyên.
- Tiêu đề khớp từ khoá của chính nhãn lưu ⇒ giữ nguyên (bài đa chủ đề vẫn đúng nhãn truy vấn).
- Tiêu đề KHÔNG khớp nhãn lưu nhưng khớp chủ đề khác ⇒ in chủ đề khớp, kèm nhãn truy vấn gốc
  (minh bạch: không đổi im lặng).
- Không khớp chủ đề nào ⇒ giữ nguyên (không đủ căn cứ thì không đổi).
"""
from __future__ import annotations

import re
from typing import Dict, Optional, Tuple

# Từ khoá tiêu đề (tiếng Anh — y văn quốc tế) cho từng chủ đề của `app.config.CLINICAL_AREAS`.
# Cố ý hẹp: chỉ từ đặc hiệu cho chủ đề; từ dùng chung nhiều chủ đề (metabolic, vascular, mortality)
# bị bỏ để không kéo bài sang chủ đề sai.
TU_KHOA_CHU_DE: Dict[str, "re.Pattern[str]"] = {
    "Tim mạch": re.compile(
        r"\b(heart|cardi\w*|coronary|atrial fibrillation|myocard\w*|(?<!portal )hypertensi\w*|"
        r"arrhythmi\w*|aortic|angina|dyslipid\w*|cholesterol|statins?|anticoagula\w*)\b", re.I),
    "Thần kinh/Đột quỵ": re.compile(
        r"\b(stroke|cerebrovascular|neurolog\w*|epilep\w*|seizures?|parkinson\w*|dementia|"
        r"alzheimer\w*|migraine|headache|multiple sclerosis|neuropath\w*)\b", re.I),
    "Nội tiết - Chuyển hóa": re.compile(
        r"\b(diabet\w*|glyc\w*|insulin|obesity|obese|thyroid\w*|glp-1|sglt2\w*|adrenal|"
        r"endocrin\w*)\b", re.I),
    "Thận": re.compile(
        r"\b(kidney|renal|nephr\w*|dialysis|ckd|glomerul\w*|albuminuria)\b", re.I),
    "Hô hấp": re.compile(
        r"\b(copd|asthma|pneumon\w*|pulmonary|lungs?|respirator\w*|bronch\w*|pleural)\b", re.I),
    "Tiêu hóa - Gan mật": re.compile(
        r"\b(liver|hepat\w*|cirrho\w*|biliary|bile|cholang\w*|pancrea\w*|gastro\w*|colorectal|"
        r"colitis|crohn\w*|inflammatory bowel|irritable bowel|esophag\w*|oesophag\w*|gastric|"
        r"dyspeps\w*|pylori|masld|mash|nafld|nash|steato\w*|varic\w*|hcc)\b", re.I),
    "Cơ xương khớp - Thấp khớp": re.compile(
        r"\b(arthritis|rheumat\w*|gout|lupus|spondyl\w*|osteoporo\w*|vasculitis|"
        r"musculoskeletal|fibromyalgia)\b", re.I),
    "Nhiễm khuẩn": re.compile(
        r"\b(infect\w*|antibiot\w*|antimicrob\w*|bacter\w*|sepsis|septic|hiv|tuberculo\w*|"
        r"influenza|covid\w*|vaccin\w*)\b", re.I),
    "Lão khoa - Đa bệnh lý": re.compile(
        r"\b(older adults?|elderly|frail\w*|geriatric\w*|deprescrib\w*|polypharmacy|"
        r"multimorbid\w*|nursing homes?)\b", re.I),
    "Cấp cứu ban đầu": re.compile(
        r"\b(anaphyla\w*|emergency|resuscitat\w*|shock|sepsis|triage)\b", re.I),
    "Tâm thần": re.compile(
        r"\b(depress\w*|anxiety|psychiatr\w*|psychos[ie]s|psychotic|schizophren\w*|bipolar|"
        r"suicid\w*|insomnia|mental health)\b", re.I),
}


def chu_de_khop_tieu_de(tieu_de: str) -> list:
    """Các chủ đề có từ khoá khớp tiêu đề, theo thứ tự của bảng (tất định)."""
    tieu_de = tieu_de or ""
    return [chu_de for chu_de, mau in TU_KHOA_CHU_DE.items() if mau.search(tieu_de)]


def nhan_chu_de_hien_thi(nhan_luu: Optional[str], tieu_de: str) -> Tuple[Optional[str], Optional[str]]:
    """Trả (nhãn để in, nhãn truy vấn gốc nếu đã đổi — ngược lại None).

    Chỉ đổi khi nhãn lưu là một chủ đề trong bảng, tiêu đề KHÔNG khớp nhãn đó, VÀ khớp ít nhất một
    chủ đề khác. Mọi trường hợp còn lại giữ nguyên nhãn lưu."""
    if not nhan_luu or nhan_luu not in TU_KHOA_CHU_DE:
        return nhan_luu, None
    khop = chu_de_khop_tieu_de(tieu_de)
    if not khop or nhan_luu in khop:
        return nhan_luu, None
    return " · ".join(khop), nhan_luu
