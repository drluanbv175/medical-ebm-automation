# A1 — CÂU HỎI NGHIÊN CỨU & PICO | ZZCANARY-NGAU-NHIEN-MENDEL
> Tạo tự động: 2026-12-10 19:36 | Truy vấn PubMed thật
> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study ZZCANARY-NGAU-NHIEN-MENDEL`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)


**Topic đề tài:** Chỉ số khối cơ thể và huyết áp tâm thu ở người trưởng thành: nghiên cứu ngẫu nhiên Mendel hai mẫu trên thống kê tóm tắt GWAS
**Truy vấn PubMed:** `("Mendelian Randomization Analysis"[MeSH] OR "mendelian randomi*"[tiab]) AND ("body mass index"[MeSH] OR "body mass index"[tiab] OR BMI[tiab] OR adiposity[tiab]) AND ("blood pressure"[MeSH] OR "blood pressure"[tiab] OR hypertension[MeSH] OR hypertension[tiab])`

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
│   → ⚠ Chủ đề đã có nhiều SR/MA → cần biện minh tính mới rõ ràng
│   Sau sàng lọc (G0-T3): [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: 45 | RCT: 3 | Guideline: 0 | Quan sát: 95
│   (số hit THẬT từ PubMed)
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): 2026
│   Khoảng trống:
│     • Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Mendelian Randomization Analysis"[MeSH] OR "mendelian randomi*"[tiab]) AND ("body mass index"[MeSH] OR "body mass index"[tiab] OR BMI[tiab] OR adiposity[tiab]) AND ("blood pressure"[MeSH] OR "blood pressure"[tiab] OR hypertension[MeSH] OR hypertension[tiab])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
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

> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong `G0_KHOANG_TRONG_ZZCANARY-NGAU-NHIEN-MENDEL.json` → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-10)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("Mendelian Randomization Analysis"[MeSH] OR "mendelian randomi*"[tiab]) AND ("body mass index"[MeSH] OR "body mass index"[tiab] OR BMI[tiab] OR adiposity[tiab]) AND ("blood pressure"[MeSH] OR "blood pressure"[tiab] OR hypertension[MeSH] OR hypertension[tiab])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
> [CẦN `tong-quan-y-van` LẬP `G0_TONG_HOP_BANG_CHUNG_ZZCANARY-NGAU-NHIEN-MENDEL.json`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

### 3.1 Systematic Review / Meta-analysis — ~45 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Metabolic Dysfunction-Associated Steatotic Liver Disease and Respiratory Disorders: A Systematic Review of Clinical and Pathophysiological Associations.
     Georgakopoulou VE, Steiropoulos P, Androutsakos T, Karabella I, Reppas K (2026). Current obesity reports
     PMID: 41995935 | URL: https://pubmed.ncbi.nlm.nih.gov/41995935/
  2. Underweight and the Risk of Atrial Fibrillation in the Asian Population.
     Zhang M, Deng Y, Tang X, Zhao H, Bai J (2026). Current medicinal chemistry
     PMID: 41863162 | URL: https://pubmed.ncbi.nlm.nih.gov/41863162/
  3. The association between steatotic liver disease and chronic kidney disease: a meta-analysis and Mendelian randomization study highlighting metabolic comorbidities.
     Ji X, Jiang J, Liu Y, Li L, Yang H (2026). Nutrition & diabetes
     PMID: 41730832 | URL: https://pubmed.ncbi.nlm.nih.gov/41730832/
  4. Childhood Obesity and Age-Related Diseases: A Systematic Review and Meta-Analysis of Mendelian Randomization Evidence.
     Zhu H, Yi X, He M, Wu S, Li M (2026). Pediatric obesity
     PMID: 41236085 | URL: https://pubmed.ncbi.nlm.nih.gov/41236085/
  5. Mapping Gastroesophageal Reflux Disease and Coronary Artery Disease: A Comprehensive Analysis of Multivariable Mendelian Randomization and Shared Genetic Etiology.
     Zhen Y, Yuan X, Ruan M, Lu H, Liang D (2025). Clinical cardiology
     PMID: 41117297 | URL: https://pubmed.ncbi.nlm.nih.gov/41117297/
  6. The Genetic Associations Between Kidney Stones, Obesity, Type 2 Diabetes, and Hypertension.
     Zhou LT, Stark IW, Ali AE, Jayachandran M, Haskic Z (2025). Mayo Clinic proceedings
     PMID: 40974350 | URL: https://pubmed.ncbi.nlm.nih.gov/40974350/
  7. Risk Factors of Periodontitis: Evidence From Two-Sample Mendelian Randomization and Meta-Analysis.
     Yan L, Liu Z, Xie B, Huang Y, Wu Y (2025). Journal of periodontal research
     PMID: 40637029 | URL: https://pubmed.ncbi.nlm.nih.gov/40637029/
  8. Linking obstructive sleep apnea with pulmonary hypertension via pooled prevalence and causal association: A systematic review, meta-analysis and Mendelian randomization.
     Du D, Qin J, Hu X, Xu D, Gao L (2025). Heart & lung : the journal of critical care
     PMID: 40609175 | URL: https://pubmed.ncbi.nlm.nih.gov/40609175/
  9. Genome Wide Association Study (GWAS) Identifies Novel Genetic Loci for Second-Generation Antipsychotics (SGA)-Induced Metabolic Syndrome (MetS).
     El Rouby N, Owusu-Obeng A, Preuss MH, Lee S, Shi M (2025). Clinical and translational science
     PMID: 40259522 | URL: https://pubmed.ncbi.nlm.nih.gov/40259522/
  10. Impact of multiple obesity metrics on hypertensive disorders of pregnancy: a meta-analysis and Mendelian randomisation study.
     Sun M, Gao M, Luo M, Wang T, Ruan X (2024). Heart (British Cardiac Society)
     PMID: 39174317 | URL: https://pubmed.ncbi.nlm.nih.gov/39174317/
  11. Risk Factors for Intracerebral Hemorrhage: Genome-Wide Association Study and Mendelian Randomization Analyses.
     Larsson SC, Chen J, Gill D, Burgess S, Yuan S (2024). Stroke
     PMID: 38716647 | URL: https://pubmed.ncbi.nlm.nih.gov/38716647/
  12. Mendelian randomization study on insulin resistance and risk of hypertension and cardiovascular disease.
     Zhang F, Yu Z (2024). Scientific reports
     PMID: 38485964 | URL: https://pubmed.ncbi.nlm.nih.gov/38485964/
  13. Metabolic syndrome, its components, and gastrointestinal cancer risk: a meta-analysis of 31 prospective cohorts and Mendelian randomization study.
     Zhan ZQ, Chen YZ, Huang ZM, Luo YH, Zeng JJ (2024). Journal of gastroenterology and hepatology
     PMID: 38230882 | URL: https://pubmed.ncbi.nlm.nih.gov/38230882/
  14. Mendelian randomization studies on coronary artery disease: a systematic review and meta-analysis.
     Silva S, Fatumo S, Nitsch D (2024). Systematic reviews
     PMID: 38225600 | URL: https://pubmed.ncbi.nlm.nih.gov/38225600/
  15. Bidirectional relationship between type 2 diabetes mellitus and coronary artery disease: Prospective cohort study and genetic analyses.
     Zhang W, Zhang L, Xiao C, Wu X, Cui H (2024). Chinese medical journal
     PMID: 38062574 | URL: https://pubmed.ncbi.nlm.nih.gov/38062574/


### 3.2 Randomized Controlled Trials — ~3 hit (số hit thật); liệt kê đủ 3 bài đã tải
  1. Effect of n-3 polyunsaturated fatty acids on ischemic heart disease and cardiometabolic risk factors: a two-sample Mendelian randomization study.
     Xu B, Xu Z, Xu D, Tan X (2021). BMC cardiovascular disorders
     PMID: 34749668 | URL: https://pubmed.ncbi.nlm.nih.gov/34749668/
  2. Alcohol consumption and cognitive impairment in older men: a mendelian randomization study.
     Almeida OP, Hankey GJ, Yeap BB, Golledge J, Flicker L (2014). Neurology
     PMID: 24553426 | URL: https://pubmed.ncbi.nlm.nih.gov/24553426/
  3. Genetically predicted testosterone and cardiovascular risk factors in men: a Mendelian randomization analysis in the Guangzhou Biobank Cohort Study.
     Zhao J, Jiang C, Lam TH, Liu B, Cheng KK (2014). International journal of epidemiology
     PMID: 24302542 | URL: https://pubmed.ncbi.nlm.nih.gov/24302542/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~95 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Global, Regional and National burden of dementia attributable to metabolic dysregulation from 1990 to 2021, with projections of burden to 2050: An analysis of the global burden of disease study 2021.
     Wang K, Song M, Lu J, Li D, Cui H (2026). Diabetes & metabolic syndrome
     PMID: 42804811 | URL: https://pubmed.ncbi.nlm.nih.gov/42804811/
  2. A study on risk factors for the progression from T2DM to end-stage renal disease based on Mendelian randomization and logistic regression analysis.
     Wang Y, Guo X, Li Y, Fu Q, Zhang C (2026). Renal failure
     PMID: 42556871 | URL: https://pubmed.ncbi.nlm.nih.gov/42556871/
  3. Exploring parental prenatal influences on child health: A multicohort study and data visualisation tool.
     Sharp GC, Lawlor DA, Easey KE, Kundu S, Elhakeem A (2026). PLoS medicine
     PMID: 42490625 | URL: https://pubmed.ncbi.nlm.nih.gov/42490625/
  4. Age-related changes in adiposity and cardiometabolic disease risk: a longitudinal and prospective study in the UK Biobank.
     Rask-Andersen M, Lo Faro V, Karlsson T, Johansson Å (2026). International journal of obesity (2005)
     PMID: 42457939 | URL: https://pubmed.ncbi.nlm.nih.gov/42457939/
  5. Educational attainment and diabetes risk: triangulation evidence from UK Biobank prospective cohort, NHANES 2011-2018, and cross-trait genomics analyses.
     Geng G, Qiu S, Zhang Z, Liu X, Wang X (2026). Frontiers in endocrinology
     PMID: 42434303 | URL: https://pubmed.ncbi.nlm.nih.gov/42434303/
  6. Age at menarche and adverse pregnancy and perinatal outcomes: triangulating evidence from multivariable and Mendelian randomization analyses.
     Aiton E, Borges MC, Gonçalves Soares A, Clayton GL, Bond TA (2026). International journal of epidemiology
     PMID: 42338424 | URL: https://pubmed.ncbi.nlm.nih.gov/42338424/
  7. Hypocholesterolemia is a consequence, not a cause, of kidney cancer: A bidirectional Mendelian randomization study with NHANES 2001-2018.
     Zhang X, Tu Z, Zhao M, Qiu W (2026). Cancer epidemiology
     PMID: 42033882 | URL: https://pubmed.ncbi.nlm.nih.gov/42033882/
  8. Body fat percentage and hypertension risk: A population-based observational and Mendelian randomization study.
     Qu Y, Jiang C, Wang M, Chen Y, Liu Z (2026). Medicine
     PMID: 41961676 | URL: https://pubmed.ncbi.nlm.nih.gov/41961676/
  9. Systematic assessment of obesity-related risk factors in renal cancer etiology: A longitudinal risk and Mendelian randomization analysis.
     Alcala K, Mariosa D, Jacobson S, Coscia-Requena C, Dimou N (2026). PLoS medicine
     PMID: 41666231 | URL: https://pubmed.ncbi.nlm.nih.gov/41666231/
  10. High Body Mass Index as a Causal Risk Factor for Vascular-Related Dementia: A Mendelian Randomization Study.
     Nordestgaard LT, Luo J, Emanuelsson F, Leyden G, Sanderson E (2026). The Journal of clinical endocrinology and metabolism
     PMID: 41568975 | URL: https://pubmed.ncbi.nlm.nih.gov/41568975/
  11. Causal effects of modifiable risk factors on obstructive sleep apnea: A Mendelian randomization study and validation study.
     Li Z (2026). Medicine
     PMID: 41559995 | URL: https://pubmed.ncbi.nlm.nih.gov/41559995/
  12. Proteomics networks linking diet to cardiometabolic risk factors: the Framingham Heart Study.
     Lee S, Joehanes R, Huan T, Liu C, Levy D (2026). The American journal of clinical nutrition
     PMID: 41338326 | URL: https://pubmed.ncbi.nlm.nih.gov/41338326/
  13. Higher Circulating Testosterone Linked to Higher CAD Risk in Men: Mendelian Randomization and Survival Analyses.
     Morbey EJ, Day FR, Butterworth AS, Wareham NJ, Perry JRB (2026). The Journal of clinical endocrinology and metabolism
     PMID: 41131989 | URL: https://pubmed.ncbi.nlm.nih.gov/41131989/
  14. Blood Pressure and Mortality in Mexico City: A Mendelian Randomization Study.
     Turner M, Kuri-Morales P, Alegre-Díaz J, Baca P, Garcilazo-Ávila JA (2025). Hypertension (Dallas, Tex. : 1979)
     PMID: 40959886 | URL: https://pubmed.ncbi.nlm.nih.gov/40959886/
  15. Genetic association and potential mediators between subjective well-being and cardiovascular events: A bidirectional two-sample, two-step Mendelian randomization study.
     Shen R, Lyu Y, Yang C, Zou S, Xu Y (2025). Medicine
     PMID: 40958224 | URL: https://pubmed.ncbi.nlm.nih.gov/40958224/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 576 hit; trong 30 bản ghi lấy về có 27 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~95 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~36 hit (số hit thật); liệt kê đủ 10 bài đã tải
  1. Metabolic Dysfunction-Associated Steatotic Liver Disease and Respiratory Disorders: A Systematic Review of Clinical and Pathophysiological Associations.
     Georgakopoulou VE, Steiropoulos P, Androutsakos T, Karabella I, Reppas K (2026). Current obesity reports
     PMID: 41995935 | URL: https://pubmed.ncbi.nlm.nih.gov/41995935/
  2. Underweight and the Risk of Atrial Fibrillation in the Asian Population.
     Zhang M, Deng Y, Tang X, Zhao H, Bai J (2026). Current medicinal chemistry
     PMID: 41863162 | URL: https://pubmed.ncbi.nlm.nih.gov/41863162/
  3. The association between steatotic liver disease and chronic kidney disease: a meta-analysis and Mendelian randomization study highlighting metabolic comorbidities.
     Ji X, Jiang J, Liu Y, Li L, Yang H (2026). Nutrition & diabetes
     PMID: 41730832 | URL: https://pubmed.ncbi.nlm.nih.gov/41730832/
  ... và 7 bài khác (đủ danh sách: G0_pubmed_raw.json)

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  → Không có hồ sơ đăng ký nào khớp truy vấn

> **Đã tra ngày 2026-12-10: ~0 hồ sơ khớp, 0 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 33 bài từ 33 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Mendelian Randomization Analysis"[MeSH] OR "mendelian randomi*"[tiab]) AND ("body mass index"[MeSH] OR "body mass index"[tiab] OR BMI[tiab] OR adiposity[tiab]) AND ("blood pressure"[MeSH] OR "blood pressure"[tiab] OR hypertension[MeSH] OR hypertension[tiab])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»

**Đối chiếu đăng ký:** ClinicalTrials.gov: 0 hồ sơ đăng ký khớp truy vấn (chỉ phủ thử nghiệm; nghiên cứu quan sát thường không đăng ký).

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
> [CẦN `khoang-trong-nghien-cuu` LẬP `G0_KHOANG_TRONG_ZZCANARY-NGAU-NHIEN-MENDEL.json`] — bảng guideline/văn bản quy phạm (kể cả văn bản trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Nghiên cứu phân tích dưới nhóm / quần thể đặc thù /...
│   Lý do: suy từ 45 SR/MA · 3 RCT · 95 quan sát (số hit, chưa sàng lọc)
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
☑ Truy vấn PubMed đã chạy (33 bài tải về / 33 PMID duy nhất)
☑ Khoảng trống nghiên cứu đã phân tích
☐ T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2) có và đạt kiểm máy (G0-AUTO-09: 1 lỗi T3 · 1 lỗi T4)
☑ Đã tra đăng ký nghiên cứu đang tiến hành

PHẦN CHỈ BÁC SĨ QUYẾT ĐƯỢC (hệ KHÔNG tự điền; ☑ = ĐÃ GHI trong gate_params — đạt hay không do bộ chấm quyết)
☐ PICO/PECO 4 thành phần            → gate_params.G0.population/intervention/comparison/outcomes (khung khác: .khung_cau_hoi = pcc|spider)
☐ Kết cục CHÍNH duy nhất + thang đo + thời điểm → .primary_outcome{,_measure,_timepoint}
☐ Đối chiếu bộ kết cục cốt lõi (COMET) + vì sao quan trọng với người bệnh → .bo_ket_cuc_cot_loi/.ket_cuc_quan_trong_voi_nguoi_benh
☐ Giả thuyết H0/H1 + chiều kỳ vọng  → .hypothesis_h0/.hypothesis_h1/.expected_direction
☐ Loại câu hỏi + loại kiểm định     → .question_type/.test_type
☐ FINER 5 tiêu chí, MỖI khoá một câu «ĐẠT — <lý do>» → .finer_feasible/_interesting/_novel/_ethical/_relevant
☐ Đã đọc lại bằng chứng + biện minh tính mới (bỏ nhãn [DỰ THẢO …]) → .evidence_reviewed_confirmed/.novelty_justification
☐ Tự tra WHO ICTRP, ghi NGÀY tra  → .registry_manual_checked = {"ictrp": "YYYY-MM-DD"}
☐ Chốt PICO (vai trò + thời điểm + dấu nội dung) → .pico_confirmed/.reviewed_by_role/.reviewed_at/.dau_van_tay_chot
```

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study ZZCANARY-NGAU-NHIEN-MENDEL --gate G0`):
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study ZZCANARY-NGAU-NHIEN-MENDEL` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study ZZCANARY-NGAU-NHIEN-MENDEL --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
