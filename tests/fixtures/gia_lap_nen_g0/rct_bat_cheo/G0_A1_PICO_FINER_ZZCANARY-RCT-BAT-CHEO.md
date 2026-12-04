# A1 — CÂU HỎI NGHIÊN CỨU & PICO | ZZCANARY-RCT-BAT-CHEO
> Tạo tự động: 2026-12-04 19:20 | Truy vấn PubMed thật
> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study ZZCANARY-RCT-BAT-CHEO`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)


**Topic đề tài:** Uống thuốc hạ áp buổi tối so với buổi sáng và huyết áp tâm trương phòng khám ở người tăng huyết áp ổn định điều trị ngoại trú: thử nghiệm ngẫu nhiên bắt chéo
**Truy vấn PubMed:** `("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])`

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
│   → ⚠ Chủ đề đã có nhiều SR/MA → cần biện minh tính mới rõ ràng | ⚠ ClinicalTrials.gov: 2 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 19 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.
│   Sau sàng lọc (G0-T3): [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: 28 | RCT: 69 | Guideline: 0 | Quan sát: 60
│   (số hit THẬT từ PubMed)
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): 2026
│   Khoảng trống:
│     • Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
│     • Có 2 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)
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

> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong `G0_KHOANG_TRONG_ZZCANARY-RCT-BAT-CHEO.json` → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-04)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
> [CẦN `tong-quan-y-van` LẬP `G0_TONG_HOP_BANG_CHUNG_ZZCANARY-RCT-BAT-CHEO.json`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

### 3.1 Systematic Review / Meta-analysis — ~28 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Bedtime dosing of antihypertensive medications: systematic review and consensus statement: International Society of Hypertension position paper endorsed by World Hypertension League and European Socie
     Stergiou G, Brunström M, MacDonald T, Kyriakoulis KG, Bursztyn M (2022). Journal of hypertension
     PMID: 35983870 | URL: https://pubmed.ncbi.nlm.nih.gov/35983870/
  2. Phenotype-Dependent Effect of Bedtime Antihypertensive Dosing on Nocturnal Blood Pressure: A Meta-Analysis Guided by Non-Dipper Prevalence.
     Li M, Zhou Z, Fan F, Ma W, Li J (2026). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 42631975 | URL: https://pubmed.ncbi.nlm.nih.gov/42631975/
  3. Chronotherapy in hypertension: a systematic review and meta-analysis of antihypertensive dosing timing on cardiovascular outcomes.
     Parreira VV, Cheidde L, Silva AD, Megiolaro MDR, Giffoni BN (2026). Journal of human hypertension
     PMID: 42260096 | URL: https://pubmed.ncbi.nlm.nih.gov/42260096/
  4. Timing of antihypertensive medication (bedtime versus morning) and cardiovascular risk: an updated systematic review and meta-analysis.
     Wang T, Lai S, Wang D, Wang X (2026). Frontiers in pharmacology
     PMID: 41982670 | URL: https://pubmed.ncbi.nlm.nih.gov/41982670/
  5. The effect of bedtime vs. morning antihypertensive treatment on cardiovascular events: A meta-analysis.
     Hiruma Y, Shimoda TM, Watanabe A, Iwagami M, Slipczuk L (2026). Journal of cardiology
     PMID: 41605370 | URL: https://pubmed.ncbi.nlm.nih.gov/41605370/
  6. Bedtime Versus Morning Dosing of Anti-hypertensives: A GRADE-Assessed Meta-Analysis of Randomized Controlled Trials with Trial Sequential Evidence.
     Rakab MS, Elsalakawi BH, Shubietah A, Maamoun A, Mattar M (2026). High blood pressure & cardiovascular prevention : the official journal of the Italian Society of Hypertension
     PMID: 41186654 | URL: https://pubmed.ncbi.nlm.nih.gov/41186654/
  7. Improvement in nocturnal blood pressure with bedtime antihypertensive administration in older adults aged 65 and above: a systematic review and meta-analysis.
     Saren J, Lieten S, Petrovic M, Islamaj E, Bautmans I (2025). Clinical autonomic research : official journal of the Clinical Autonomic Research Society
     PMID: 41028404 | URL: https://pubmed.ncbi.nlm.nih.gov/41028404/
  8. Chronotherapy for Hypertension: A Meta-Analysis and Systematic Review of RCTs.
     Kuang H, Li Q, Yi Q, Du H (2025). American journal of cardiovascular drugs : drugs, devices, and other interventions
     PMID: 40251431 | URL: https://pubmed.ncbi.nlm.nih.gov/40251431/
  9. Bedtime vs. morning aspirin intake on the diurnal variability of blood pressure and platelet aggregation for the prevention of coronary artery diseases: a systematic review and meta-analysis.
     Ghazou A, El-Haddad M, Hasan AA, Saleh MA, Mahmoud TA (2025). Acta cardiologica
     PMID: 40065523 | URL: https://pubmed.ncbi.nlm.nih.gov/40065523/
  10. Evening dosing versus morning dosing of antihypertensive medications for nocturnal hypertension: a systematic review and meta-analysis of 107 randomized controlled trials.
     Lee EK, Wang S, Ng WL, Ramdzan SN, Tse E (2024). Journal of hypertension
     PMID: 39196688 | URL: https://pubmed.ncbi.nlm.nih.gov/39196688/
  11. Evening versus morning dosing regimen drug therapy for hypertension.
     Wu C, Zhao P, Xu P, Wan C, Singh S (2024). The Cochrane database of systematic reviews
     PMID: 38353289 | URL: https://pubmed.ncbi.nlm.nih.gov/38353289/
  12. Timing of Antihypertensive Drug Therapy: A Systematic Review and Meta-Analysis of Randomized Clinical Trials.
     Maqsood MH, Messerli FH, Skolnick AH, Newman JD, Berger JS (2023). Hypertension (Dallas, Tex. : 1979)
     PMID: 37212152 | URL: https://pubmed.ncbi.nlm.nih.gov/37212152/
  13. Ingestion-time differences in the pharmacodynamics of dual-combination hypertension therapies: Systematic review and meta-analysis of published human trials.
     Hermida-Ayala RG, Mojón A, Fernández JR, Smolensky MH, Hermida RC (2022). Chronobiology international
     PMID: 34906002 | URL: https://pubmed.ncbi.nlm.nih.gov/34906002/
  14. Systematic review and quality evaluation of published human ingestion-time trials of blood pressure-lowering medications and their combinations.
     Hermida RC, Hermida-Ayala RG, Mojón A, Smolensky MH, Fernández JR (2021). Chronobiology international
     PMID: 34107831 | URL: https://pubmed.ncbi.nlm.nih.gov/34107831/
  15. Chronotherapy for morning blood pressure surge in hypertensive patients: a systematic review and meta-analysis.
     Xie Z, Zhang J, Wang C, Yan X (2021). BMC cardiovascular disorders
     PMID: 34088274 | URL: https://pubmed.ncbi.nlm.nih.gov/34088274/


### 3.2 Randomized Controlled Trials — ~69 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Beyond Mean Blood Pressure Reduction: Distributional and Responder Effects of Bedtime Antihypertensive Dosing in Nondipping Hypertension. A Secondary Analysis of a Randomized Controlled Study.
     Farah R, Bragazzi NL, Ceylan HI, Ballout N, Hanna T (2026). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 42929421 | URL: https://pubmed.ncbi.nlm.nih.gov/42929421/
  2. Efficacy and safety of morning or evening antihypertensive drug administration on albuminuria in hypertensive patients: an open-label pilot randomized controlled trial.
     Trakarnvanich T, Nochaiwong S, Ruengorn C, Koyratkoson K, Ngamvichchukorn T (2026). Scientific reports
     PMID: 42230872 | URL: https://pubmed.ncbi.nlm.nih.gov/42230872/
  3. Effect of Morning versus Bedtime Telmisartan on Ambulatory Blood Pressure and Exercise Response in Diabetic Hypertensive Patients: A Randomised Cross-over Trial.
     Teja NR, Rani TS, Karra KR, Kumar JS, Kumar N (2026). The Nigerian postgraduate medical journal
     PMID: 41766266 | URL: https://pubmed.ncbi.nlm.nih.gov/41766266/
  4. Morning vs Bedtime Dosing and Nocturnal Blood Pressure Reduction in Patients With Hypertension: The OMAN Randomized Clinical Trial.
     Ye R, Yang X, Zhang X, Zuo X, Li Y (2025). JAMA network open
     PMID: 40632538 | URL: https://pubmed.ncbi.nlm.nih.gov/40632538/
  5. Bedtime vs Morning Antihypertensive Medications in Frail Older Adults: The BedMed-Frail Randomized Clinical Trial.
     Garrison SR, Youngson ERE, Perry DA, Campbell FN, Korownyk CS (2025). JAMA network open
     PMID: 40354050 | URL: https://pubmed.ncbi.nlm.nih.gov/40354050/
  6. Antihypertensive Medication Timing and Cardiovascular Events and Death: The BedMed Randomized Clinical Trial.
     Garrison SR, Bakal JA, Kolber MR, Korownyk CS, Green LA (2025). JAMA
     PMID: 40354045 | URL: https://pubmed.ncbi.nlm.nih.gov/40354045/
  7. Tolerability of bedtime diuretics: a prospective cohort analysis.
     Garrison SR, Kelmer M, Korownyk T, Kolber MR, Allan GM (2023). BMJ open
     PMID: 37280022 | URL: https://pubmed.ncbi.nlm.nih.gov/37280022/
  8. Effect of administration of low-dose irbesartan and hydrochlorothiazide combined with levamlodipine at different times on the circadian rhythm of blood pressure and the levels of MMPs and TIMPs in non
     Yan P, Luo Y, Zhang J, Liu H, Chen J (2023). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 36639984 | URL: https://pubmed.ncbi.nlm.nih.gov/36639984/
  9. Cardiovascular outcomes in adults with hypertension with evening versus morning dosing of usual antihypertensives in the UK (TIME study): a prospective, randomised, open-label, blinded-endpoint clinic
     Mackenzie IS, Rogers A, Poulter NR, Williams B, Brown MJ (2022). Lancet (London, England)
     PMID: 36240838 | URL: https://pubmed.ncbi.nlm.nih.gov/36240838/
  10. The impact of acetylsalicylic acid dosed at bedtime on circadian rhythms of blood pressure in the high-risk group of cardiovascular patients-a randomized, controlled trial.
     Krasińska B, Paluszkiewicz L, Miciak-Ławicka E, Krasinski M, Rzymski P (2021). European journal of clinical pharmacology
     PMID: 32959110 | URL: https://pubmed.ncbi.nlm.nih.gov/32959110/
  11. Restoration of nocturnal blood pressure dip and reduction of nocturnal blood pressure with evening anti-hypertensive medication administration in pediatric kidney transplant recipients: A pilot random
     Sethna CB, Grossman LG, Dhanantwari P, Gurusinghe S, Laney N (2020). Pediatric transplantation
     PMID: 33026142 | URL: https://pubmed.ncbi.nlm.nih.gov/33026142/
  12. Randomized Crossover Trial of the Impact of Morning or Evening Dosing of Antihypertensive Agents on 24-Hour Ambulatory Blood Pressure.
     Poulter NR, Savopoulos C, Anjum A, Apostolopoulou M, Chapman N (2018). Hypertension (Dallas, Tex. : 1979)
     PMID: 30354703 | URL: https://pubmed.ncbi.nlm.nih.gov/30354703/
  13. Pharmacist-based antihypertensive medication review and assignment of morning versus evening dosing of once-daily antihypertensive medications: A pilot study to assess feasibility and efficacy in chro
     Smith JR, Hillman L, Drawz PE (2018). Clinical and experimental hypertension (New York, N.Y. : 1993)
     PMID: 29211509 | URL: https://pubmed.ncbi.nlm.nih.gov/29211509/
  14. The Treatment In Morning versus Evening (TIME) study: analysis of recruitment, follow-up and retention rates post-recruitment.
     Rorie DA, Flynn RWV, Mackenzie IS, MacDonald TM, Rogers A (2017). Trials
     PMID: 29169373 | URL: https://pubmed.ncbi.nlm.nih.gov/29169373/
  15. Evaluation of the effect of time dependent dosing on pharmacokinetic and pharmacodynamics of amlodipine in normotensive and hypertensive human subjects.
     Khodadoustan S, Nasri Ashrafi I, Vanaja Satheesh K, Kumar C, Hs S (2017). Clinical and experimental hypertension (New York, N.Y. : 1993)
     PMID: 28598202 | URL: https://pubmed.ncbi.nlm.nih.gov/28598202/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~60 hit (số hit thật); liệt kê đủ 9 bài đã tải
  1. Influence of antihypertensive drug classes on circadian blood pressure patterns and left ventricular remodeling - a retrospective study.
     Ma Q, Wang S, Chen H (2026). European journal of clinical pharmacology
     PMID: 42223692 | URL: https://pubmed.ncbi.nlm.nih.gov/42223692/
  2. Emergency Department and Critical Care Use of Clevidipine for Treatment of Hypertension in Patients With Acute Stroke.
     Brehaut SS, Roche AM (2025). Critical pathways in cardiology
     PMID: 39291839 | URL: https://pubmed.ncbi.nlm.nih.gov/39291839/
  3. The effects of Olmesartan/amlodipine administered in the Morning or At Night on nocturnal blood pressure reduction in Chinese patients with mild-moderate essential hypertension (OMAN Trial): study pro
     Xu M, Zhang X, Ye R, Liu X, Sun L (2023). Trials
     PMID: 38017457 | URL: https://pubmed.ncbi.nlm.nih.gov/38017457/
  4. Impact of timing of antihypertensive treatment on mortality: an observational study from the Spanish Ambulatory Blood Pressure Monitoring Registry.
     de la Sierra A, Ruilope LM, Martínez-Camblor P, Vinyoles E, Gorostidi M (2024). Journal of hypertension
     PMID: 37796235 | URL: https://pubmed.ncbi.nlm.nih.gov/37796235/
  5. What does the TIME study tell us about morning and evening dosing of antihypertensive medication?
     Khong TK, Lin GS (2023). Drug and therapeutics bulletin
     PMID: 36810303 | URL: https://pubmed.ncbi.nlm.nih.gov/36810303/
  6. Significant Correlates of Nocturnal Hypertension in Patients With Hypertension Who Are Treated With Antihypertensive Drugs.
     Maruhashi T, Kinoshita Y, Ozono R, Nakamaru M, Ninomiya M (2023). American journal of hypertension
     PMID: 36806380 | URL: https://pubmed.ncbi.nlm.nih.gov/36806380/
  7. The Controversy of Chronotherapy: Emerging Evidence regarding Bedtime Dosing of Antihypertensive Medications in Non-Arteritic Anterior Ischemic Optic Neuropathy.
     Labowsky MT, Rizzo JF (2023). Seminars in ophthalmology
     PMID: 36625504 | URL: https://pubmed.ncbi.nlm.nih.gov/36625504/
  8. A comparison of country-level data from the VISIONARY study examining treatment outcomes with preservative-free tafluprost/timolol fixed-dose combination therapy.
     Holló G, Kirwan J, Lopez-Lopez F, Zimina M, Fassari C (2022). Current medical research and opinion
     PMID: 35621005 | URL: https://pubmed.ncbi.nlm.nih.gov/35621005/
  9. Diagnosis and treatment of arterial hypertension 2021.
     Ott C, Schmieder RE (2022). Kidney international
     PMID: 34757122 | URL: https://pubmed.ncbi.nlm.nih.gov/34757122/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 338 hit; trong 30 bản ghi lấy về có 19 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~60 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~28 hit (số hit thật); liệt kê đủ 10 bài đã tải
  1. The HOPE Asia network 2022 up-date consensus statement on morning hypertension management.
     Kario K, Wang JG, Chia YC, Wang TD, Li Y (2022). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 36196465 | URL: https://pubmed.ncbi.nlm.nih.gov/36196465/
  2. Bedtime dosing of antihypertensive medications: systematic review and consensus statement: International Society of Hypertension position paper endorsed by World Hypertension League and European Socie
     Stergiou G, Brunström M, MacDonald T, Kyriakoulis KG, Bursztyn M (2022). Journal of hypertension
     PMID: 35983870 | URL: https://pubmed.ncbi.nlm.nih.gov/35983870/
  3. Phenotype-Dependent Effect of Bedtime Antihypertensive Dosing on Nocturnal Blood Pressure: A Meta-Analysis Guided by Non-Dipper Prevalence.
     Li M, Zhou Z, Fan F, Ma W, Li J (2026). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 42631975 | URL: https://pubmed.ncbi.nlm.nih.gov/42631975/
  ... và 7 bài khác (đủ danh sách: G0_pubmed_raw.json)

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  1. [TERMINATED] Management of Uncontrolled Hypertension (HTN)
     NCT02922023 | Pha: NA | Cỡ mẫu dự kiến: 2 | Bắt đầu: 2017-01
     URL: https://clinicaltrials.gov/study/NCT02922023
  2. [UNKNOWN] Effect of Chronotherapy on Blood Pressure - Time of Intake of Blood Pressure Lowering Drugs
     NCT05322967 | Pha: NA | Cỡ mẫu dự kiến: 120 | Bắt đầu: 2022-06-25
     URL: https://clinicaltrials.gov/study/NCT05322967
  3. [WITHDRAWN] Chronotherapy in Children With Chronic Kidney Disease
     NCT05353335 | Pha: NA | Cỡ mẫu dự kiến: 0 | Bắt đầu: 2025-04
     URL: https://clinicaltrials.gov/study/NCT05353335
  4. [UNKNOWN] Losartan/Amlodipine on Hemodynamics Parameters and Arterial Stiffness in Arterial Hypertension
     NCT03626259 | Pha: PHASE4 | Cỡ mẫu dự kiến: 28 | Bắt đầu: 2018-08-06
     URL: https://clinicaltrials.gov/study/NCT03626259
  5. [COMPLETED] Comparison Of Morning And Evening Dosing Of Valsartan And Lisinopril In Patients With Diabetes
     NCT00241124 | Pha: PHASE4 | Cỡ mẫu dự kiến: 1099 | Bắt đầu: 2004-04
     URL: https://clinicaltrials.gov/study/NCT00241124

> **Đã tra ngày 2026-12-04: ~19 hồ sơ khớp, 2 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 40 bài từ 40 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("evening dosing"[tiab] OR "bedtime dosing"[tiab] OR chronotherapy[tiab] OR "dosing time"[tiab] OR "administration time"[tiab]) AND (hypertension[MeSH] OR hypertension[tiab]) AND (antihypertensive[tiab] OR "Antihypertensive Agents"[MeSH])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
• Có 2 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)

**Đối chiếu đăng ký:** ⚠ ClinicalTrials.gov: 2 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 19 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
> [CẦN `khoang-trong-nghien-cuu` LẬP `G0_KHOANG_TRONG_ZZCANARY-RCT-BAT-CHEO.json`] — bảng guideline/văn bản quy phạm (kể cả văn bản trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Nghiên cứu phân tích dưới nhóm / quần thể đặc thù /...
│   Lý do: suy từ 28 SR/MA · 69 RCT · 60 quan sát (số hit, chưa sàng lọc)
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
☑ Truy vấn PubMed đã chạy (40 bài tải về / 40 PMID duy nhất)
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

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study ZZCANARY-RCT-BAT-CHEO --gate G0`):
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study ZZCANARY-RCT-BAT-CHEO` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study ZZCANARY-RCT-BAT-CHEO --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
