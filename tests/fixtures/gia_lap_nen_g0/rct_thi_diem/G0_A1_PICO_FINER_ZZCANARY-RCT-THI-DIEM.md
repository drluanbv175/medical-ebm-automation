# A1 — CÂU HỎI NGHIÊN CỨU & PICO | ZZCANARY-RCT-THI-DIEM
> Tạo tự động: 2026-12-15 20:04 | Truy vấn PubMed thật
> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study ZZCANARY-RCT-THI-DIEM`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)


**Topic đề tài:** Tuyển chọn, giữ chân và tuân thủ tin nhắn nhắc uống thuốc ở người tăng huyết áp điều trị ngoại trú trước thử nghiệm xác định: thử nghiệm ngẫu nhiên thí điểm khả thi
**Truy vấn PubMed:** `("text messaging"[tiab] OR "text message"[tiab] OR SMS[tiab] OR "short message"[tiab] OR "Text Messaging"[MeSH]) AND (hypertension[MeSH] OR hypertension[tiab] OR hypertensive[tiab]) AND (pilot[tiab] OR feasibility[tiab] OR "Pilot Projects"[MeSH] OR "Feasibility Studies"[MeSH])`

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
│   → ⚠ Chủ đề đã có nhiều SR/MA → cần biện minh tính mới rõ ràng | ⚠ ClinicalTrials.gov: 18 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 90 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.
│   Sau sàng lọc (G0-T3): [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: 3 | RCT: 21 | Guideline: 0 | Quan sát: 4
│   (số hit THẬT từ PubMed)
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): 2026
│   Khoảng trống:
│     • Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("text messaging"[tiab] OR "text message"[tiab] OR SMS[tiab] OR "short message"[tiab] OR "Text Messaging"[MeSH]) AND (hypertension[MeSH] OR hypertension[tiab] OR hypertensive[tiab]) AND (pilot[tiab] OR feasibility[tiab] OR "Pilot Projects"[MeSH] OR "Feasibility Studies"[MeSH])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
│     • Có 18 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)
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

> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong `G0_KHOANG_TRONG_ZZCANARY-RCT-THI-DIEM.json` → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-15)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("text messaging"[tiab] OR "text message"[tiab] OR SMS[tiab] OR "short message"[tiab] OR "Text Messaging"[MeSH]) AND (hypertension[MeSH] OR hypertension[tiab] OR hypertensive[tiab]) AND (pilot[tiab] OR feasibility[tiab] OR "Pilot Projects"[MeSH] OR "Feasibility Studies"[MeSH])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
> [CẦN `tong-quan-y-van` LẬP `G0_TONG_HOP_BANG_CHUNG_ZZCANARY-RCT-THI-DIEM.json`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

### 3.1 Systematic Review / Meta-analysis — ~3 hit (số hit thật); liệt kê đủ 3 bài đã tải
  1. eHealth and Hypertensive Disorders of Pregnancy: Systematic Review.
     Hu H, Noori N, Lee V, Chow C, Cheung NW (2025). Journal of medical Internet research
     PMID: 40929717 | URL: https://pubmed.ncbi.nlm.nih.gov/40929717/
  2. Effectiveness, reach, uptake, and feasibility of digital health interventions for adults with hypertension: a systematic review and meta-analysis of randomised controlled trials.
     Siopis G, Moschonis G, Eweka E, Jung J, Kwasnicka D (2023). The Lancet. Digital health
     PMID: 36828607 | URL: https://pubmed.ncbi.nlm.nih.gov/36828607/
  3. Use of Short Messaging Service for Hypertension Management: A Systematic Review.
     Vargas G, Cajita MI, Whitehouse E, Han HR (2017). The Journal of cardiovascular nursing
     PMID: 27111819 | URL: https://pubmed.ncbi.nlm.nih.gov/27111819/


### 3.2 Randomized Controlled Trials — ~21 hit (số hit thật); liệt kê đủ 15 bài đã tải
  1. Impact of behavioral economics to improve antihypertensive therapy adherence, a pilot randomized controlled trial in Los Angeles.
     Linnemayr S, Ghai I, Palimaru A, Barajas D, Vallejo R (2025). Scientific reports
     PMID: 41188444 | URL: https://pubmed.ncbi.nlm.nih.gov/41188444/
  2. Automated Text Message-Based Program to Improve Uncontrolled Blood Pressure in Primary Care Patients: A Randomized Clinical Trial.
     Bressman E, Profka K, Norton L, Clark K, Mahraj K (2025). Journal of general internal medicine
     PMID: 39633105 | URL: https://pubmed.ncbi.nlm.nih.gov/39633105/
  3. Educational Program with Text Messaging for Community-Dwelling Patients with Hypertension: A Pilot Randomized Controlled Trial.
     Tam HL, Wong EML, Cheung K (2023). Asian nursing research
     PMID: 37295501 | URL: https://pubmed.ncbi.nlm.nih.gov/37295501/
  4. Reach Out Emergency Department: A Randomized Factorial Trial to Determine the Optimal Mobile Health Components to Reduce Blood Pressure.
     Skolarus LE, Dinh M, Kidwell KM, Lin CC, Buis LR (2023). Circulation. Cardiovascular quality and outcomes
     PMID: 37192282 | URL: https://pubmed.ncbi.nlm.nih.gov/37192282/
  5. Feasibility and outcomes from using a commitment device and text message reminders to increase adherence to time-restricted eating: A randomized trial.
     Fanaroff AC, Coratti S, Halaby R, Sanghavi M, O'Quinn RP (2023). American heart journal
     PMID: 36640862 | URL: https://pubmed.ncbi.nlm.nih.gov/36640862/
  6. Effectiveness and Acceptability of a Mobile Phone Text Messaging Intervention to Improve Blood Pressure Control (TEXT4BP) among Patients with Hypertension in Nepal: A Feasibility Randomised Controlled
     Bhandari B, Narasimhan P, Jayasuriya R, Vaidya A, Schutte AE (2022). Global heart
     PMID: 35342691 | URL: https://pubmed.ncbi.nlm.nih.gov/35342691/
  7. Feasibility and Short-Term Effects of a Multi-Component Emergency Department Blood Pressure Intervention: A Pilot Randomized Trial.
     Spieker AJ, Nelson LA, Rothman RL, Roumie CL, Kripalani S (2022). Journal of the American Heart Association
     PMID: 35195015 | URL: https://pubmed.ncbi.nlm.nih.gov/35195015/
  8. User preferences for and engagement with text messages to support antihypertensive medication adherence: Findings from a pilot study evaluating an emergency department-based behavioral intervention.
     Nelson LA, Spieker AJ, Kripalani S, Rothman RL, Roumie CL (2022). Patient education and counseling
     PMID: 34690012 | URL: https://pubmed.ncbi.nlm.nih.gov/34690012/
  9. The Retail Outlet Health Kiosk Hypertension Trial (ROKHYT): Pilot Results.
     Shea S, Thompson JLP, Schwartz JE, Chen Y, de Ferrante M (2022). American journal of hypertension
     PMID: 34382648 | URL: https://pubmed.ncbi.nlm.nih.gov/34382648/
  10. Randomized feasibility trial of a digital intervention for hypertension self-management.
     Muldoon MF, Einhorn J, Yabes JG, Burton D, Irizarry T (2022). Journal of human hypertension
     PMID: 34239050 | URL: https://pubmed.ncbi.nlm.nih.gov/34239050/
  11. Supplement study update for Reach Out: a multi-arm randomized trial of behavioral interventions for hypertension initiated in the emergency department: Reach Out Cognition.
     Skolarus LE, Dinh M, Kidwell KM, Farhan Z, Whitfield C (2021). Trials
     PMID: 34819115 | URL: https://pubmed.ncbi.nlm.nih.gov/34819115/
  12. Text Message Medication Adherence Reminders Automated and Delivered at Scale Across Two Institutions: Testing the Nudge System: Pilot Study.
     Luong P, Glorioso TJ, Grunwald GK, Peterson P, Allen LA (2021). Circulation. Cardiovascular quality and outcomes
     PMID: 33993727 | URL: https://pubmed.ncbi.nlm.nih.gov/33993727/
  13. A Mobile Health Intervention to Increase Physical Activity in Pulmonary Arterial Hypertension.
     Hemnes AR, Silverman-Lloyd LG, Huang S, MacKinnon G, Annis J (2021). Chest
     PMID: 33878341 | URL: https://pubmed.ncbi.nlm.nih.gov/33878341/
  14. Feasibility of a Digital Health Intervention to Improve Diet Quality Among Women With High Blood Pressure: Randomized Controlled Feasibility Trial.
     Steinberg DM, Kay MC, Svetkey LP, Askew S, Christy J (2020). JMIR mHealth and uHealth
     PMID: 33284116 | URL: https://pubmed.ncbi.nlm.nih.gov/33284116/
  15. Text Messaging Adherence Intervention for Adolescents and Young Adults with Chronic Kidney Disease: Pilot Randomized Controlled Trial and Stakeholder Interviews.
     Eaton C, Comer M, Pruette C, Psoter K, Riekert K (2020). Journal of medical Internet research
     PMID: 32795983 | URL: https://pubmed.ncbi.nlm.nih.gov/32795983/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~4 hit (số hit thật); liệt kê đủ 3 bài đã tải
  1. A prospective longitudinal interventional cohort study on maternal nutrition and pregnancy outcomes in urban Cameroon (CAMELIA): study protocol.
     Zemsi S, Ekwoge D, Saha B, Kalla V, Minkam A (2026). BMC pregnancy and childbirth
     PMID: 42366411 | URL: https://pubmed.ncbi.nlm.nih.gov/42366411/
  2. Identifying Medication-Related Intents From a Bidirectional Text Messaging Platform for Hypertension Management Using an Unsupervised Learning Approach: Retrospective Observational Pilot Study.
     Davoudi A, Lee NS, Luong T, Delaney T, Asch E (2022). Journal of medical Internet research
     PMID: 35767327 | URL: https://pubmed.ncbi.nlm.nih.gov/35767327/
  3. Implementation of a text-based postpartum blood pressure monitoring program at 3 different academic sites.
     Janssen MK, Demers S, Srinivas SK, Bailey SC, Boggess KA (2021). American journal of obstetrics & gynecology MFM
     PMID: 34329800 | URL: https://pubmed.ncbi.nlm.nih.gov/34329800/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 77 hit; trong 29 bản ghi lấy về có 21 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~4 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~15 hit (số hit thật); liệt kê đủ 10 bài đã tải
  1. eHealth and Hypertensive Disorders of Pregnancy: Systematic Review.
     Hu H, Noori N, Lee V, Chow C, Cheung NW (2025). Journal of medical Internet research
     PMID: 40929717 | URL: https://pubmed.ncbi.nlm.nih.gov/40929717/
  2. Effectiveness, reach, uptake, and feasibility of digital health interventions for adults with hypertension: a systematic review and meta-analysis of randomised controlled trials.
     Siopis G, Moschonis G, Eweka E, Jung J, Kwasnicka D (2023). The Lancet. Digital health
     PMID: 36828607 | URL: https://pubmed.ncbi.nlm.nih.gov/36828607/
  3. Impact of behavioral economics to improve antihypertensive therapy adherence, a pilot randomized controlled trial in Los Angeles.
     Linnemayr S, Ghai I, Palimaru A, Barajas D, Vallejo R (2025). Scientific reports
     PMID: 41188444 | URL: https://pubmed.ncbi.nlm.nih.gov/41188444/
  ... và 7 bài khác (đủ danh sách: G0_pubmed_raw.json)

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  1. [COMPLETED] Delivering a Digital Health Intervention to Improve Food Access and Dietary Quality Among Adults With Hypertension
     NCT06743191 | Pha: NA | Cỡ mẫu dự kiến: 67 | Bắt đầu: 2025-02-27
     URL: https://clinicaltrials.gov/study/NCT06743191
  2. [COMPLETED] Text Message Intervention for Prevention of Cardiovascular Disease in Primary Care Patients With Hypertension
     NCT03442257 | Pha: NA | Cỡ mẫu dự kiến: 59 | Bắt đầu: 2018-03-19
     URL: https://clinicaltrials.gov/study/NCT03442257
  3. [ACTIVE_NOT_RECRUITING] Cognitive-Behavioral Intervention to Increase Tummy Time Practice and Maintain Healthy Weight in Infants
     NCT06616467 | Pha: NA | Cỡ mẫu dự kiến: 144 | Bắt đầu: 2024-09-02
     URL: https://clinicaltrials.gov/study/NCT06616467
  4. [RECRUITING] Community Expecting: Exercise During Pregnancy
     NCT07343700 | Pha: NA | Cỡ mẫu dự kiến: 228 | Bắt đầu: 2025-05-30
     URL: https://clinicaltrials.gov/study/NCT07343700
  5. [COMPLETED] A Text Message Intervention to Promote Health Behaviors in Cardiac Risk Conditions
     NCT04382521 | Pha: NA | Cỡ mẫu dự kiến: 69 | Bắt đầu: 2020-09-22
     URL: https://clinicaltrials.gov/study/NCT04382521

> **Đã tra ngày 2026-12-15: ~90 hồ sơ khớp, 18 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 21 bài từ 21 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** MẠNH — có SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("text messaging"[tiab] OR "text message"[tiab] OR SMS[tiab] OR "short message"[tiab] OR "Text Messaging"[MeSH]) AND (hypertension[MeSH] OR hypertension[tiab] OR hypertensive[tiab]) AND (pilot[tiab] OR feasibility[tiab] OR "Pilot Projects"[MeSH] OR "Feasibility Studies"[MeSH])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
• Có 18 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)

**Đối chiếu đăng ký:** ⚠ ClinicalTrials.gov: 18 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 90 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
> [CẦN `khoang-trong-nghien-cuu` LẬP `G0_KHOANG_TRONG_ZZCANARY-RCT-THI-DIEM.json`] — bảng guideline/văn bản quy phạm (kể cả văn bản trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Nghiên cứu phân tích dưới nhóm / quần thể đặc thù /...
│   Lý do: suy từ 3 SR/MA · 21 RCT · 4 quan sát (số hit, chưa sàng lọc)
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
☑ Truy vấn PubMed đã chạy (21 bài tải về / 21 PMID duy nhất)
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

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study ZZCANARY-RCT-THI-DIEM --gate G0`):
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study ZZCANARY-RCT-THI-DIEM` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study ZZCANARY-RCT-THI-DIEM --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
