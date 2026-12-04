# A1 — CÂU HỎI NGHIÊN CỨU & PICO | ZZCANARY-THUAN-TAP-ITS
> Tạo tự động: 2026-12-04 22:12 | Truy vấn PubMed thật
> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study ZZCANARY-THUAN-TAP-ITS`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)


**Topic đề tài:** Chương trình chuẩn hoá kiểm soát tăng huyết áp và tỷ lệ kiểm soát huyết áp hằng tháng tại phòng khám ngoại trú: nghiên cứu chuỗi thời gian ngắt quãng
**Truy vấn PubMed:** `("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] OR "hypertension registry"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab] OR "controlled blood pressure"[tiab])`

```
═══════════════════════════════════════════════════════
CÂU HỎI NGHIÊN CỨU (dự thảo — bác sĩ điều chỉnh):
"Ở [P — điền], [I/E — điền] có liên quan đến / dẫn đến
 [C — điền] về [O — điền] không?"
═══════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────┐
│ P — POPULATION (Dân số/Bệnh nhân)                      │
│   Đặc điểm: [CẦN BÁC SĨ VIẾT — hệ KHÔNG suy từ topic]    │
│   Tiêu chí chọn: [CẦN BÁC SĨ XÁC NHẬN]               │
│   Tiêu chí loại: [CẦN BÁC SĨ XÁC NHẬN]               │
│   Bối cảnh: Ngoại trú / Nội trú / Cộng đồng           │
├─────────────────────────────────────────────────────────┤
│ I — INTERVENTION / E — EXPOSURE                         │
│   Can thiệp/Phơi nhiễm: [CẦN BÁC SĨ VIẾT]             │
│   Liều/thời gian: [CẦN BÁC SĨ XÁC NHẬN]              │
├─────────────────────────────────────────────────────────┤
│ C — COMPARISON (So sánh)                               │
│   Từ evidence tìm được: [xem §3 bên dưới]             │
│   [CẦN BÁC SĨ XÁC NHẬN]                              │
├─────────────────────────────────────────────────────────┤
│ O — OUTCOMES (Kết cục)                                 │
│   Kết cục CHÍNH — CHỈ ĐƯỢC 1:                          │
│     Tên kết cục: [CẦN BÁC SĨ ẤN ĐỊNH]                │
│     Định nghĩa/công cụ đo: [CẦN BÁC SĨ ẤN ĐỊNH]      │
│     Đơn vị/thang đo: [CẦN BÁC SĨ ẤN ĐỊNH]            │
│     Thời điểm đo: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Kết cục PHỤ 1: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Kết cục PHỤ 2: [CẦN BÁC SĨ ẤN ĐỊNH]               │
│   Căn cứ chọn kết cục: PMIDs bên dưới                 │
└─────────────────────────────────────────────────────────┘
```

> Ba dòng "định nghĩa · đơn vị · thời điểm" của kết cục chính là bắt buộc: cổng G1
> sẽ CHẶN nếu thiếu, và cỡ mẫu ở G3 không tính được nếu không biết thang đo.

**Loại câu hỏi:** ☐ Điều trị  ☐ Chẩn đoán  ☐ Tiên lượng  ☐ Tác hại  ☐ Mô tả
**Loại kiểm định:** ☐ Superiority  ☐ Non-inferiority  ☐ Equivalence  ☐ Mô tả

> Ô tick ở trên chỉ để bác sĩ suy nghĩ. Giá trị được HỆ ĐỌC nằm ở
> `study_meta.json → gate_params.G0.question_type` và `.test_type` — ô tick trong
> file .md này không có mã nào đọc lại (đã kiểm 2026-07-28).

---

## PHẦN 1b — GIẢ THUYẾT (THÀNH PHẦN 3 của doctrine — trước đây THIẾU HẲN)

```
┌─────────────────────────────────────────────────────────────┐
│ H0 (giả thuyết vô hiệu): [CẦN BÁC SĨ ẤN ĐỊNH]            │
│ H1 (giả thuyết nghiên cứu): [CẦN BÁC SĨ ẤN ĐỊNH]         │
│ Chiều kỳ vọng: ☐ tăng ☐ giảm ☐ liên quan dương ☐ âm       │
│   Căn cứ chiều kỳ vọng: PMID/DOI ___ hoặc [CẦN KIỂM CHỨNG]│
│ Nghiên cứu MÔ TẢ thuần: ☐ đúng → không cần H0/H1           │
└─────────────────────────────────────────────────────────────┘
```
> Điền vào `gate_params.G0.hypothesis_h0/hypothesis_h1/expected_direction`.
> Không có giả thuyết định trước thì mọi kiểm định ở G6 đều là thăm dò.

---

## PHẦN 2 — KIỂM FINER (tự động + bác sĩ hoàn thiện)

```
┌─────────────────────────────────────────────────────────────┐
│ F — FEASIBLE (Khả thi) [CẦN BÁC SĨ XÁC NHẬN]            │
│   Cỡ mẫu đủ trong thời gian dự kiến? [CẦN XÁC NHẬN]     │
│   Nguồn lực đủ? [CẦN XÁC NHẬN]                           │
│   Chuyên môn nhóm NC phù hợp? [CẦN XÁC NHẬN]            │
├─────────────────────────────────────────────────────────────┤
│ I — INTERESTING (Có giá trị khoa học)                      │
│   Evidence level hiện có: MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)
│   → ⚠ Chủ đề đã có nhiều SR/MA → cần biện minh tính mới rõ ràng | ⚠ ClinicalTrials.gov: 28 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 130 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.
│   Sau sàng lọc (G0-T3): [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: 11 | RCT: 34 | Guideline: 0 | Quan sát: 66
│   (số hit THẬT từ PubMed)
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): 2026
│   Khoảng trống:
│     • Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] OR "hypertension registry"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab] OR "controlled blood pressure"[tiab])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
│     • Có 28 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)
│
├─────────────────────────────────────────────────────────────┤
│ E — ETHICAL (Đạo đức) [CẦN BÁC SĨ XÁC NHẬN]             │
│   Rủi ro người tham gia: ☐ Tối thiểu  ☐ Nhỏ  ☐ Lớn     │
│   Cần ICF: ☐ Có  ☐ Không                                 │
│   Nhóm dễ tổn thương: ☐ Có (biện pháp: ___)  ☐ Không    │
│   Cần đăng ký trước: ☐ Có (can thiệp)  ☐ Không           │
├─────────────────────────────────────────────────────────────┤
│ R — RELEVANT (Liên quan thực hành)                         │
│   Ảnh hưởng thực hành lâm sàng: [CẦN BÁC SĨ XÁC NHẬN] │
│   Phù hợp ưu tiên đơn vị/quốc gia: [CẦN XÁC NHẬN]      │
└─────────────────────────────────────────────────────────────┘
Đánh giá FINER: ☐ ĐẠT  ☐ CẦN SỬA [điểm: ___]  ☐ KHÔNG KHẢ THI
```

> Nơi hệ ĐỌC: `gate_params.G0.finer_feasible/_interesting/_novel/_ethical/_relevant` — MỖI khoá một câu
> «ĐẠT — <lý do>» (cờ true trơn KHÔNG đủ — G0-HUMAN-05). F và E chỉ PI đánh giá được.

> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong `G0_KHOANG_TRONG_ZZCANARY-THUAN-TAP-ITS.json` → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-04)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] OR "hypertension registry"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab] OR "controlled blood pressure"[tiab])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
> [CẦN `tong-quan-y-van` LẬP `G0_TONG_HOP_BANG_CHUNG_ZZCANARY-THUAN-TAP-ITS.json`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

### 3.1 Systematic Review / Meta-analysis — ~11 hit (số hit thật); liệt kê đủ 11 bài đã tải
  1. Clinical characteristics, diagnostic modalities, and therapeutic strategies of spontaneous renal artery dissection: A systematic review and diagnostic analysis.
     Zhu J, Xu Z, Geng Y, Jiang M, Xu C (2026). PloS one
     PMID: 41575944 | URL: https://pubmed.ncbi.nlm.nih.gov/41575944/
  2. Economics of Team-Based Care for Blood Pressure Control: Updated Community Guide Systematic Review.
     Jacob V, Reynolds JA, Chattopadhyay SK, Nowak K, Hopkins DP (2023). American journal of preventive medicine
     PMID: 37121447 | URL: https://pubmed.ncbi.nlm.nih.gov/37121447/
  3. Impact of pharmacist intervention for blood pressure control in patients with chronic kidney disease: A meta-analysis of randomized clinical trials.
     Nakanishi M, Mizuno T, Mizokami F, Koseki T, Takahashi K (2021). Journal of clinical pharmacy and therapeutics
     PMID: 32949161 | URL: https://pubmed.ncbi.nlm.nih.gov/32949161/
  4. Comparative Effectiveness of Implementation Strategies for Blood Pressure Control in Hypertensive Patients: A Systematic Review and Meta-analysis.
     Mills KT, Obst KM, Shen W, Molina S, Zhang HJ (2018). Annals of internal medicine
     PMID: 29277852 | URL: https://pubmed.ncbi.nlm.nih.gov/29277852/
  5. Quality Improvement for Cardiovascular Disease Care in Low- and Middle-Income Countries: A Systematic Review.
     Lee ES, Vedanthan R, Jeemon P, Kamano JH, Kudesia P (2016). PloS one
     PMID: 27299563 | URL: https://pubmed.ncbi.nlm.nih.gov/27299563/
  6. Economics of Team-based Care in Controlling Blood Pressure: A Community Guide Systematic Review.
     Jacob V, Chattopadhyay SK, Thota AB, Proia KK, Njie G (2015). American journal of preventive medicine
     PMID: 26477804 | URL: https://pubmed.ncbi.nlm.nih.gov/26477804/
  7. Team-based care and improved blood pressure control: a community guide systematic review.
     Proia KK, Thota AB, Njie GJ, Finnie RK, Hopkins DP (2014). American journal of preventive medicine
     PMID: 24933494 | URL: https://pubmed.ncbi.nlm.nih.gov/24933494/
  8. Improving blood pressure control through pharmacist interventions: a meta-analysis of randomized controlled trials.
     Santschi V, Chiolero A, Colosimo AL, Platt RW, Taffé P (2014). Journal of the American Heart Association
     PMID: 24721801 | URL: https://pubmed.ncbi.nlm.nih.gov/24721801/
  9. Effectiveness of quality improvement strategies on the management of diabetes: a systematic review and meta-analysis.
     Tricco AC, Ivers NM, Grimshaw JM, Moher D, Turner L (2012). Lancet (London, England)
     PMID: 22683130 | URL: https://pubmed.ncbi.nlm.nih.gov/22683130/
  10. Systematic review: comparative effectiveness of angiotensin-converting enzyme inhibitors and angiotensin II receptor blockers for treating essential hypertension.
     Matchar DB, McCrory DC, Orlando LA, Patel MR, Patel UD (2008). Annals of internal medicine
     PMID: 17984484 | URL: https://pubmed.ncbi.nlm.nih.gov/17984484/
  11. Quality improvement strategies for hypertension management: a systematic review.
     Walsh JM, McDonald KM, Shojania KG, Sundaram V, Nayak S (2006). Medical care
     PMID: 16799359 | URL: https://pubmed.ncbi.nlm.nih.gov/16799359/


### 3.2 Randomized Controlled Trials — ~34 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Multifaceted Strategies for Hypertension Control in Low-Income Patients.
     Mills KT, Krousel-Wood M, Peacock EM, Chen J, Allouch F (2026). The New England journal of medicine
     PMID: 41950472 | URL: https://pubmed.ncbi.nlm.nih.gov/41950472/
  2. Effectiveness of Mailed Patient Activation Letters for Blood Pressure Control: A Randomized Quality Improvement Trial.
     Cheng MKW, Eseigbe MO, Orozco JH, Park S, Modrow MF (2026). Journal of general internal medicine
     PMID: 41186866 | URL: https://pubmed.ncbi.nlm.nih.gov/41186866/
  3. Wearable Devices as Tools for Better Hypertension Management in Elderly Patients.
     Wang Y, Tan J, Zhao J, Wang T, Ma T (2025). Medical science monitor : international medical journal of experimental and clinical research
     PMID: 40045544 | URL: https://pubmed.ncbi.nlm.nih.gov/40045544/
  4. Low-Dose Triple-Pill vs Standard-Care Protocols for Hypertension Treatment in Nigeria: A Randomized Clinical Trial.
     Ojji DB, Salam A, Sani MU, Ogah OS, Schutte AE (2024). JAMA
     PMID: 39215620 | URL: https://pubmed.ncbi.nlm.nih.gov/39215620/
  5. Process Evaluation of a Double-Blind Randomized Controlled Trial to Assess the Efficacy and Safety of a Quadruple Ultra-Low-Dose Treatment for Hypertension Within a Federally Qualified Health Center N
     Sanuade OA, Jacobson TA, Quintana A, Flowers FM, Abbasi H (2024). Journal of the American Heart Association
     PMID: 38156601 | URL: https://pubmed.ncbi.nlm.nih.gov/38156601/
  6. Improvement in Blood Pressure Control in Safety Net Clinics Receiving 2 Versions of a Scalable Quality Improvement Intervention: BP MAP A Pragmatic Cluster Randomized Trial.
     Fontil V, Modrow MF, Cooper-DeHoff RM, Wozniak G, Rakotz M (2023). Journal of the American Heart Association
     PMID: 36695297 | URL: https://pubmed.ncbi.nlm.nih.gov/36695297/
  7. Disparities in Socioeconomic Context and Association With Blood Pressure Control and Cardiovascular Outcomes in ALLHAT.
     Shahu A, Herrin J, Dhruva SS, Desai NR, Davis BR (2019). Journal of the American Heart Association
     PMID: 31362591 | URL: https://pubmed.ncbi.nlm.nih.gov/31362591/
  8. Assessing quality improvement capacity in primary care practices.
     Parchman ML, Anderson ML, Coleman K, Michaels LA, Schuttner L (2019). BMC family practice
     PMID: 31345167 | URL: https://pubmed.ncbi.nlm.nih.gov/31345167/
  9. Quality of Cardiovascular Disease Care in Small Urban Practices.
     Shelley D, Blechter B, Siman N, Jiang N, Cleland C (2018). Annals of family medicine
     PMID: 29632222 | URL: https://pubmed.ncbi.nlm.nih.gov/29632222/
  10. Pharmacist Intervention for Blood Pressure Control in Patients with Diabetes and/or Chronic Kidney Disease.
     Anderegg MD, Gums TH, Uribe L, MacLaughlin EJ, Hoehns J (2018). Pharmacotherapy
     PMID: 29331037 | URL: https://pubmed.ncbi.nlm.nih.gov/29331037/
  11. Extracorporeal Shockwave Lithotripsy Could Lead to a Prolonged Increase in the Renal Fibrotic Process of Up to 2 Years.
     Ng CF, Luke S, Yee CH, Leung SCH, Teoh JYC (2018). Journal of endourology
     PMID: 29205049 | URL: https://pubmed.ncbi.nlm.nih.gov/29205049/
  12. Race-ethnicity on blood pressure control after ischemic stroke: a prospective cohort study.
     Nguyen-Huynh MN, Hills NK, Sidney S, Klingman JG, Johnston SC (2017). Journal of the American Society of Hypertension : JASH
     PMID: 27988356 | URL: https://pubmed.ncbi.nlm.nih.gov/27988356/
  13. Evaluation of Pharmacists' Work in a Physician-Pharmacist Collaborative Model for the Management of Hypertension.
     Isetts BJ, Buffington DE, Carter BL, Smith M, Polgreen LA (2016). Pharmacotherapy
     PMID: 26893135 | URL: https://pubmed.ncbi.nlm.nih.gov/26893135/
  14. Physician-pharmacist collaboration versus usual care for treatment-resistant hypertension.
     Smith SM, Carris NW, Dietrich E, Gums JG, Uribe L (2016). Journal of the American Society of Hypertension : JASH
     PMID: 26852290 | URL: https://pubmed.ncbi.nlm.nih.gov/26852290/
  15. Improving management of resistant hypertension: Rationale and protocol for a cluster randomized trial addressing physician managers in primary care.
     Weltermann B, Viehmann A, Kersting C (2016). Contemporary clinical trials
     PMID: 26718095 | URL: https://pubmed.ncbi.nlm.nih.gov/26718095/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~66 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Quality of patient-centered care for individuals with uncontrolled hypertension: findings from the Mexican e-Cohort.
     Doubova SV, Guzmán Medina E, Paredes-Cruz M, Pérez Moran D, García Méndez RC (2026). BMC health services research
     PMID: 43104417 | URL: https://pubmed.ncbi.nlm.nih.gov/43104417/
  2. Health system competence and care continuity in patients with hypertension: electronic cohort in Uruguay.
     Guglielmino M, Roberti J, Mazzoni A, Prado C, Gutiérrez L (2026). Blood pressure
     PMID: 42560143 | URL: https://pubmed.ncbi.nlm.nih.gov/42560143/
  3. Hypertension Control Rates Before and After Implementation of a Multicomponent Quality Improvement Program in Medicare Beneficiaries Primarily of Hispanic Origin in a Large Health System in South Flor
     Chaves PHM, DeSoria M, Roque L, Mas RJ (2026). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 42552813 | URL: https://pubmed.ncbi.nlm.nih.gov/42552813/
  4. Blood pressure control in pediatric hemodialysis: data from the SCOPE collaborative.
     Brunson C, Mitsnefes M, Grills N, Richardson T, Anaya A (2026). Pediatric nephrology (Berlin, Germany)
     PMID: 42397420 | URL: https://pubmed.ncbi.nlm.nih.gov/42397420/
  5. Assessing gaps in blood pressure control: results from a quality improvement program implemented at Cook County Health.
     Zasadzinski L, Khan T, Sutherland SE, Sachdev N, Cleveland-Manchanda EC (2026). American journal of hypertension
     PMID: 42301923 | URL: https://pubmed.ncbi.nlm.nih.gov/42301923/
  6. The Association Between Federally Qualified Health Centers' Payer Mix and Clinical Outcomes Pre- and Post-COVID-19.
     Upadhye D, Alzeen M, Zuparova D, Cendoma P, Borkowski N (?). The Journal of ambulatory care management
     PMID: 42265816 | URL: https://pubmed.ncbi.nlm.nih.gov/42265816/
  7. Contextual and landscape analysis of team-based care practices for hypertension management in Ghana, West Africa.
     Hinneh T, Ahadzi D, Byiringiro S, Metlock FE, Ogungbe O (2026). BMC health services research
     PMID: 42015102 | URL: https://pubmed.ncbi.nlm.nih.gov/42015102/
  8. Telehealth intervention by pharmacists collaboratively enhances hypertension management and outcomes.
     Wolverton D, Liang D, Zhao L, Hill D, Henderson R (2026). The American journal of managed care
     PMID: 41592209 | URL: https://pubmed.ncbi.nlm.nih.gov/41592209/
  9. Heart Healthy Ohio Initiative: A Statewide Cooperative to Improve Cardiovascular Risk.
     Bolen SD, Einstadter D, Fiegl J, Love TE, Wright JT (2026). Journal of general internal medicine
     PMID: 41586873 | URL: https://pubmed.ncbi.nlm.nih.gov/41586873/
  10. Importance of Adherence Versus Intensification in Attaining Blood Pressure Control.
     Sabharwal P, Rothberg MB, Pfoh ER (2026). Hypertension (Dallas, Tex. : 1979)
     PMID: 41287963 | URL: https://pubmed.ncbi.nlm.nih.gov/41287963/
  11. A Mixed-Methods Evaluation of a Primary Care Remote Blood Pressure Monitoring Quality Improvement Pilot.
     Bakhshandeh H, Tehal S, Fayanju O, Kodam SP, Rokicki-Parashar J (2025). Journal of primary care & community health
     PMID: 40698458 | URL: https://pubmed.ncbi.nlm.nih.gov/40698458/
  12. Blood Pressure Control and Anthropometric Differences in Afro-Descendants and Other Ethnic Groups in Hypertensive Brazilian Populations.
     Euzébio MB, de Oliveira Vitorino PV, Brandão AA, Barbosa ECD, Feitosa ADM (2025). Global heart
     PMID: 40655031 | URL: https://pubmed.ncbi.nlm.nih.gov/40655031/
  13. Blood pressure control, hypertension phenotypes, and albuminuria: outcomes of the comprehensive Basel Postpartum Hypertension Registry.
     Hotz LN, Burkard T, Rana A, Wenker CA, Jalanthiran S (2025). Hypertension research : official journal of the Japanese Society of Hypertension
     PMID: 40281211 | URL: https://pubmed.ncbi.nlm.nih.gov/40281211/
  14. Nurse-Managed Hypertension Care in Primary Health Care Centers in Region Stockholm and Its Association With Blood Pressure Control and Key Indicators for Contractual Follow-Up.
     Ivarsson C, Wändell P, Bergqvist M, Norrman A, Eriksson J (2025). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 40127412 | URL: https://pubmed.ncbi.nlm.nih.gov/40127412/
  15. Improving follow-up visits among individuals with hypertension: Quality Improvement project in the District Hospital, Seoni, Madhya Pradesh, India, 2021-2022.
     Bharadwaj R, Kaviprawin M, Neelkanth N, Navkar VK, Azarudeen MJ (2025). BMJ open quality
     PMID: 39947739 | URL: https://pubmed.ncbi.nlm.nih.gov/39947739/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 362 hit; trong 30 bản ghi lấy về có 22 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~66 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~9 hit (số hit thật); liệt kê đủ 9 bài đã tải
  1. Clinical characteristics, diagnostic modalities, and therapeutic strategies of spontaneous renal artery dissection: A systematic review and diagnostic analysis.
     Zhu J, Xu Z, Geng Y, Jiang M, Xu C (2026). PloS one
     PMID: 41575944 | URL: https://pubmed.ncbi.nlm.nih.gov/41575944/
  2. Economics of Team-Based Care for Blood Pressure Control: Updated Community Guide Systematic Review.
     Jacob V, Reynolds JA, Chattopadhyay SK, Nowak K, Hopkins DP (2023). American journal of preventive medicine
     PMID: 37121447 | URL: https://pubmed.ncbi.nlm.nih.gov/37121447/
  3. Impact of pharmacist intervention for blood pressure control in patients with chronic kidney disease: A meta-analysis of randomized clinical trials.
     Nakanishi M, Mizuno T, Mizokami F, Koseki T, Takahashi K (2021). Journal of clinical pharmacy and therapeutics
     PMID: 32949161 | URL: https://pubmed.ncbi.nlm.nih.gov/32949161/
  ... và 6 bài khác (đủ danh sách: G0_pubmed_raw.json)

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  1. [RECRUITING] Digital Health Platform Blood Pressure Management Study
     NCT07147413 | Pha: NA | Cỡ mẫu dự kiến: 1726 | Bắt đầu: 2025-09-01
     URL: https://clinicaltrials.gov/study/NCT07147413
  2. [COMPLETED] Resistant Arterial Hypertension Cohort Study
     NCT01083017 | Pha: — | Cỡ mẫu dự kiến: 74 | Bắt đầu: 2011-04
     URL: https://clinicaltrials.gov/study/NCT01083017
  3. [COMPLETED] Hypertension and Diabetes Initiative - Improving Hypertension Control in Individuals With Diabetes
     NCT00743808 | Pha: — | Cỡ mẫu dự kiến: 11510 | Bắt đầu: 2006-12
     URL: https://clinicaltrials.gov/study/NCT00743808
  4. [COMPLETED] Efficacy and Safety of Aliskiren Administered in Combination With Amlodipine Versus Amlodipine Alone in African American Patients With Stage 2 Hypertension
     NCT00853957 | Pha: PHASE4 | Cỡ mẫu dự kiến: 443 | Bắt đầu: 2009-02
     URL: https://clinicaltrials.gov/study/NCT00853957
  5. [COMPLETED] Program for Research on the Outcomes of VA Education
     NCT01677533 | Pha: NA | Cỡ mẫu dự kiến: 5000 | Bắt đầu: 2009-09-01
     URL: https://clinicaltrials.gov/study/NCT01677533

> **Đã tra ngày 2026-12-04: ~130 hồ sơ khớp, 28 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 41 bài từ 41 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Quality Improvement"[MeSH] OR "quality improvement"[tiab] OR "treatment protocol*"[tiab] OR "hypertension registry"[tiab] OR "team-based care"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND ("blood pressure control"[tiab] OR "hypertension control"[tiab] OR "controlled blood pressure"[tiab])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
• Có 28 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)

**Đối chiếu đăng ký:** ⚠ ClinicalTrials.gov: 28 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 130 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
> [CẦN `khoang-trong-nghien-cuu` LẬP `G0_KHOANG_TRONG_ZZCANARY-THUAN-TAP-ITS.json`] — bảng guideline/văn bản quy phạm (kể cả văn bản trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Nghiên cứu phân tích dưới nhóm / quần thể đặc thù /...
│   Lý do: suy từ 11 SR/MA · 34 RCT · 66 quan sát (số hit, chưa sàng lọc)
│   Hạn chế: [CẦN BÁC SĨ NÊU — khả thi tại đơn vị?]         │
├─────────────────────────────────────────────────────────────┤
│ Ưu tiên 2 (phương án thay thế): [CẦN BÁC SĨ ẤN ĐỊNH]     │
│   Lý do: [CẦN BÁC SĨ NÊU]                                 │
│   Hạn chế: [CẦN BÁC SĨ NÊU]                               │
└─────────────────────────────────────────────────────────────┘
```

**Chuẩn báo cáo DỰ KIẾN** (theo ưu tiên 1; G1 chốt lại theo thiết kế thật):
- Mã thiết kế suy được: `rct`
- Chuẩn báo cáo: CONSORT 2025
- Chuẩn đề cương: SPIRIT 2025; đăng ký trial TRƯỚC tuyển mẫu; ICH-GCP nếu áp dụng

*(Chuyển `thiet-ke-nghien-cuu` quyết định chi tiết ở G1)*

---

## PHẦN 6 — TIÊU CHÍ QUA CỔNG G0

Hệ chấm bằng `tools/g0_quality_gate.py`; báo cáo đầy đủ ở `G0_QUALITY_REPORT.md`.
**Ô tick dưới đây chỉ để đọc — nơi hệ ĐỌC THẬT là `study_meta.json → gate_params.G0`.**

```
PHẦN MÁY LÀM ĐƯỢC (tự động)
☑ Topic đề tài đã có
☑ Truy vấn PubMed đã chạy (41 bài tải về / 41 PMID duy nhất)
☑ Khoảng trống nghiên cứu đã phân tích
☑ Đã tra đăng ký nghiên cứu đang tiến hành

PHẦN CHỈ BÁC SĨ QUYẾT ĐƯỢC (hệ KHÔNG tự điền; ☑ = ĐÃ GHI trong gate_params — đạt hay không do bộ chấm quyết)
☐ PICO/PECO 4 thành phần            → gate_params.G0.population/intervention/comparison/outcomes
☐ Kết cục CHÍNH duy nhất + thang đo + thời điểm → .primary_outcome{,_measure,_timepoint}
☐ Giả thuyết H0/H1 + chiều kỳ vọng  → .hypothesis_h0/.hypothesis_h1/.expected_direction
☐ Loại câu hỏi + loại kiểm định     → .question_type/.test_type
☐ FINER 5 tiêu chí, MỖI khoá một câu «ĐẠT — <lý do>» → .finer_feasible/_interesting/_novel/_ethical/_relevant
☐ Đã đọc lại bằng chứng + biện minh tính mới (bỏ nhãn [DỰ THẢO …]) → .evidence_reviewed_confirmed/.novelty_justification
☐ Tự tra WHO ICTRP, ghi NGÀY tra  → .registry_manual_checked = {"ictrp": "YYYY-MM-DD"}
☐ Chốt PICO (vai trò + thời điểm + dấu nội dung) → .pico_confirmed/.reviewed_by_role/.reviewed_at/.dau_van_tay_chot
```

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study ZZCANARY-THUAN-TAP-ITS --gate G0`):
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study ZZCANARY-THUAN-TAP-ITS` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study ZZCANARY-THUAN-TAP-ITS --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
