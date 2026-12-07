# A1 — CÂU HỎI NGHIÊN CỨU & PICO | ZZCANARY-CAT-NGANG-DONG-THUAN
> Tạo tự động: 2026-12-07 04:12 | Truy vấn PubMed thật
> **Hệ KHÔNG suy ra PICO.** Mọi ô P/I/C/O bên dưới là chỗ TRỐNG — bác sĩ phải tự viết.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study ZZCANARY-CAT-NGANG-DONG-THUAN`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (khung trống — bác sĩ tự viết)


**Topic đề tài:** Đồng thuận huyết áp tâm thu đo bằng máy cổ tay tự động và máy bắp tay tự động đã kiểm định ở người tăng huyết áp điều trị ngoại trú: nghiên cứu cắt ngang
**Truy vấn PubMed:** `("blood pressure monitors"[MeSH] OR "blood pressure monitor*"[tiab] OR "blood pressure device*"[tiab] OR sphygmomanomet*[tiab]) AND wrist[tiab] AND (hypertension[MeSH] OR hypertens*[tiab]) AND (agreement[tiab] OR "Bland-Altman"[tiab] OR accuracy[tiab] OR validation[tiab] OR comparison[tiab])`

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
│   Evidence level hiện có: CÓ HẠN — có RCT nhưng chưa có SR (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)
│   → Có thể làm SR/MA tổng hợp các RCT này | ⚠ ClinicalTrials.gov: 14 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 55 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.
│   Sau sàng lọc (G0-T3): [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]
├─────────────────────────────────────────────────────────────┤
│ N — NOVEL (Tính mới) — DỰA TRÊN PUBMED THẬT              │
│   SR/MA: 0 | RCT: 6 | Guideline: 1 | Quan sát: 16
│   (số hit THẬT từ PubMed)
│   Năm công bố mới nhất trong các bài đã tải (mọi nhánh): 2026
│   Khoảng trống:
│     • Không thấy SR/MA trong PubMed, truy vấn G0 «("blood pressure monitors"[MeSH] OR "blood pressure monitor*"[tiab] OR "blood pressure device*"[tiab] OR sphygmomanomet*[tiab]) AND wrist[tiab] AND (hypertension[MeSH] OR hypertens*[tiab]) AND (agreement[tiab] OR "Bland-Altman"[tiab] OR accuracy[tiab] OR validation[tiab] OR comparison[tiab])» — chỉ trong phạm vi một truy vấn, KHÔNG phải kết luận «chưa có tổng quan»
│     • Có 14 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)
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

> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong `G0_KHOANG_TRONG_ZZCANARY-CAT-NGANG-DONG-THUAN.json` → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-12-07)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("blood pressure monitors"[MeSH] OR "blood pressure monitor*"[tiab] OR "blood pressure device*"[tiab] OR sphygmomanomet*[tiab]) AND wrist[tiab] AND (hypertension[MeSH] OR hypertens*[tiab]) AND (agreement[tiab] OR "Bland-Altman"[tiab] OR accuracy[tiab] OR validation[tiab] OR comparison[tiab])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
> [CẦN `tong-quan-y-van` LẬP `G0_TONG_HOP_BANG_CHUNG_ZZCANARY-CAT-NGANG-DONG-THUAN.json`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

### 3.1 Systematic Review / Meta-analysis — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed


### 3.2 Randomized Controlled Trials — ~6 hit (số hit thật); liệt kê đủ 6 bài đã tải
  1. Choice of home blood pressure monitoring device: the role of device characteristics among Alaska Native and American Indian peoples.
     Railey AF, Dillard DA, Fyfe-Johnson A, Todd M, Schaefer K (2022). BMC cardiovascular disorders
     PMID: 35090399 | URL: https://pubmed.ncbi.nlm.nih.gov/35090399/
  2. Validation of the SCIAN LD-735 wrist blood pressure monitor for home blood pressure monitoring according to the European Society of Hypertension International Protocol revision 2010.
     Kang YY, Chen Q, Li Y, Wang JG (2016). Blood pressure monitoring
     PMID: 27093702 | URL: https://pubmed.ncbi.nlm.nih.gov/27093702/
  3. Ambulatory blood pressure monitoring: importance of sampling rate and duration--48 versus 24 hours--on the accurate assessment of cardiovascular risk.
     Hermida RC, Ayala DE, Fontao MJ, Mojón A, Fernández JR (2013). Chronobiology international
     PMID: 23077972 | URL: https://pubmed.ncbi.nlm.nih.gov/23077972/
  4. Validation of the A&D wrist-cuff UB-511 (UB-512) device for self-measurement of blood pressure.
     Angeli F, Sardone M, Angeli E, Repaci S, Gattobigio R (2006). Blood pressure monitoring
     PMID: 17106320 | URL: https://pubmed.ncbi.nlm.nih.gov/17106320/
  5. Accuracy and 'range of uncertainty' of oscillometric blood pressure monitors around the upper arm and the wrist.
     Dieterle T, Battegay E, Bucheli B, Martina B (1998). Blood pressure monitoring
     PMID: 10212375 | URL: https://pubmed.ncbi.nlm.nih.gov/10212375/
  6. Accuracy of a new wrist cuff oscillometric blood pressure device: comparisons with intraarterial and mercury manometer measurements.
     Watson S, Wenzel RR, di Matteo C, Meier B, Lüscher TF (1998). American journal of hypertension
     PMID: 9880129 | URL: https://pubmed.ncbi.nlm.nih.gov/9880129/


### 3.3 Guideline / Khuyến cáo — ~1 hit (số hit thật); liệt kê đủ 1 bài đã tải
  1. Japanese society of hypertension (JSH) guidelines for self-monitoring of blood pressure at home.
     Imai Y, Otsuka K, Kawano Y, Shimada K, Hayashi H (2003). Hypertension research : official journal of the Japanese Society of Hypertension
     PMID: 14621179 | URL: https://pubmed.ncbi.nlm.nih.gov/14621179/

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~16 hit (số hit thật); liệt kê đủ 14 bài đã tải
  1. Evaluation of Alysis-001 cuffless blood pressure estimation algorithm against the European Society of Hypertension awake/asleep test criteria in hypertensive patients.
     Hongyo K, Hirayama A, Shimizu K, Ueno T, Fujimoto T (2026). Hypertension research : official journal of the Japanese Society of Hypertension
     PMID: 42629488 | URL: https://pubmed.ncbi.nlm.nih.gov/42629488/
  2. Photoplethysmography based remote cardiac blood pressure monitoring compared with 24-h ambulatory blood pressure monitoring.
     van Vliet M, Aalberts JJJ, Hamelinck C, Hauer AD, Hoftijzer D (2026). Blood pressure monitoring
     PMID: 42274189 | URL: https://pubmed.ncbi.nlm.nih.gov/42274189/
  3. Clinical reliability of a wrist-worn oscillometric ambulatory blood pressure monitor: an independent agreement evaluation.
     Seoane-Casqueiro Ó, Vázquez-Agra N, Cruces-Sande A, López-Prado E, López-Paz JE (2026). Revista clinica espanola
     PMID: 41881377 | URL: https://pubmed.ncbi.nlm.nih.gov/41881377/
  4. [Latent class analysis of ICU-acquired weakness in mechanically ventilated patients and its influencing factors].
     Zhang J, Du Z, Wang J, Li M (2026). Zhonghua wei zhong bing ji jiu yi xue
     PMID: 41833354 | URL: https://pubmed.ncbi.nlm.nih.gov/41833354/
  5. Accuracy and Reduced Sleep Disruption of a Wearable Smartwatch for Nocturnal Blood Pressure Monitoring: A Validation Study.
     Liu Y, Lu Y, Wu J, Zhang T, Wang B (2025). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 41263383 | URL: https://pubmed.ncbi.nlm.nih.gov/41263383/
  6. Accuracy of wearable electronic device compared to manual and automatic methods of blood pressure determination.
     Lins LFTS, do Nascimento EGC, da Silva Júnior JA, de Medeiros Fernandes TAA, de Andrade MF (2023). Medical & biological engineering & computing
     PMID: 37405672 | URL: https://pubmed.ncbi.nlm.nih.gov/37405672/
  7. Home Blood Pressure Monitoring Devices: Device Performance in an Alaska Native and American Indian Population.
     Schaefer KR, Fyfe-Johnson AL, Noonan CJ, Todd MR, Umans JG (2021). Journal of aging and health
     PMID: 34167348 | URL: https://pubmed.ncbi.nlm.nih.gov/34167348/
  8. Comparison of nighttime measurement schedules using a wrist-type nocturnal home blood pressure monitoring device.
     Tomitani N, Kanegae H, Kario K (2021). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 33724674 | URL: https://pubmed.ncbi.nlm.nih.gov/33724674/
  9. Comparison of a tonometric with an oscillometric blood pressure monitoring device over 24 hours of ambulatory use.
     Miranda Hurtado M, Reyes Vasquez J, Rodriguez-Fernandez M (2021). Blood pressure monitoring
     PMID: 33470646 | URL: https://pubmed.ncbi.nlm.nih.gov/33470646/
  10. Validation of two watch-type wearable blood pressure monitors according to the ANSI/AAMI/ISO81060-2:2013 guidelines: Omron HEM-6410T-ZM and HEM-6410T-ZL.
     Kuwabara M, Harada K, Hishiki Y, Kario K (2019). Journal of clinical hypertension (Greenwich, Conn.)
     PMID: 30803128 | URL: https://pubmed.ncbi.nlm.nih.gov/30803128/
  11. Blood Pressure Recording Practices Among Dental Hygiene Students.
     Sutton JD, Elledge SA, Scott JM, Rice CD (2018). Journal of dental hygiene : JDH
     PMID: 30385600 | URL: https://pubmed.ncbi.nlm.nih.gov/30385600/
  12. Impact of atrial fibrillation on the accuracy of oscillometric blood pressure monitoring.
     Pagonas N, Schmidt S, Eysel J, Compton F, Hoffmann C (2013). Hypertension (Dallas, Tex. : 1979)
     PMID: 23897073 | URL: https://pubmed.ncbi.nlm.nih.gov/23897073/
  13. Measuring accuracy of sphygmomanometers in the medical practices of Swiss primary care physicians.
     Zuber M, Schäfer HH, Kaiser W, Erne P (2013). The European journal of general practice
     PMID: 23822652 | URL: https://pubmed.ncbi.nlm.nih.gov/23822652/
  14. [Systolic blood pressures are not comparable when home blood pressure is measured with a wrist or an arm validated monitor].
     Dourmap-Collas C, Girerd X, Begasse F, Marquand A, Asplanato M (2005). Archives des maladies du coeur et des vaisseaux
     PMID: 16220746 | URL: https://pubmed.ncbi.nlm.nih.gov/16220746/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 124 hit; trong 30 bản ghi lấy về có 22 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~16 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~1 hit (số hit thật); liệt kê đủ 2 bài đã tải
  1. Wearable wrist-watch type cuff oscillometric blood pressure monitors: consensus statement by the European Society of Hypertension Working Group on blood pressure monitoring.
     Stergiou GS, Menti A, Asayama K, Kollias A, Parati G (2026). Journal of hypertension
     PMID: 42644439 | URL: https://pubmed.ncbi.nlm.nih.gov/42644439/
  2. Choice of home blood pressure monitoring device: the role of device characteristics among Alaska Native and American Indian peoples.
     Railey AF, Dillard DA, Fyfe-Johnson A, Todd M, Schaefer K (2022). BMC cardiovascular disorders
     PMID: 35090399 | URL: https://pubmed.ncbi.nlm.nih.gov/35090399/

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  1. [COMPLETED] Efficacy of Educational Nutrition and Exercise on the Regulation of Appetite Through Exosomes in Type 2 Diabetics
     NCT05259449 | Pha: NA | Cỡ mẫu dự kiến: 146 | Bắt đầu: 2022-03-10
     URL: https://clinicaltrials.gov/study/NCT05259449
  2. [COMPLETED] Accuracy of Non-invasive Non-oscillometric Blood Pressure Wristband
     NCT03629535 | Pha: NA | Cỡ mẫu dự kiến: 8 | Bắt đầu: 2019-04-01
     URL: https://clinicaltrials.gov/study/NCT03629535
  3. [NOT_YET_RECRUITING] NR and Exercise for Blood Pressure
     NCT07475208 | Pha: NA | Cỡ mẫu dự kiến: 112 | Bắt đầu: 2026-04
     URL: https://clinicaltrials.gov/study/NCT07475208
  4. [COMPLETED] Clinical Calibration & Validation of a Next-Generation Blood Pressure Monitor for Patient Management
     NCT03015363 | Pha: — | Cỡ mẫu dự kiến: 20 | Bắt đầu: 2013-11
     URL: https://clinicaltrials.gov/study/NCT03015363
  5. [RECRUITING] Effect of a Grape Seed Proanthocyanidin Extract (GSPE) on LDL Cholesterol Levels in Rotating Night Shift Workers
     NCT06422741 | Pha: NA | Cỡ mẫu dự kiến: 22 | Bắt đầu: 2024-10-28
     URL: https://clinicaltrials.gov/study/NCT06422741

> **Đã tra ngày 2026-12-07: ~55 hồ sơ khớp, 14 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 22 bài từ 22 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** CÓ HẠN — có RCT nhưng chưa có SR (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** [CẦN tong-quan-y-van NÊU trong G0_TONG_HOP]

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy SR/MA trong PubMed, truy vấn G0 «("blood pressure monitors"[MeSH] OR "blood pressure monitor*"[tiab] OR "blood pressure device*"[tiab] OR sphygmomanomet*[tiab]) AND wrist[tiab] AND (hypertension[MeSH] OR hypertens*[tiab]) AND (agreement[tiab] OR "Bland-Altman"[tiab] OR accuracy[tiab] OR validation[tiab] OR comparison[tiab])» — chỉ trong phạm vi một truy vấn, KHÔNG phải kết luận «chưa có tổng quan»
• Có 14 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)

**Đối chiếu đăng ký:** ⚠ ClinicalTrials.gov: 14 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 55 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật.

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
> [CẦN `khoang-trong-nghien-cuu` LẬP `G0_KHOANG_TRONG_ZZCANARY-CAT-NGANG-DONG-THUAN.json`] — bảng guideline/văn bản quy phạm (kể cả văn bản trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`.

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   SR/Meta-analysis (tổng hợp RCT hiện có) — ⚠ NHƯNG có...
│   Lý do: suy từ 0 SR/MA · 6 RCT · 16 quan sát (số hit, chưa sàng lọc)
│   Hạn chế: [CẦN BÁC SĨ NÊU — khả thi tại đơn vị?]         │
├─────────────────────────────────────────────────────────────┤
│ Ưu tiên 2 (phương án thay thế): [CẦN BÁC SĨ ẤN ĐỊNH]     │
│   Lý do: [CẦN BÁC SĨ NÊU]                                 │
│   Hạn chế: [CẦN BÁC SĨ NÊU]                               │
└─────────────────────────────────────────────────────────────┘
```

**Chuẩn báo cáo DỰ KIẾN** (theo ưu tiên 1; G1 chốt lại theo thiết kế thật):
- Mã thiết kế suy được: `[chưa suy được từ gợi ý]`
- Chuẩn báo cáo: [CẦN XÁC ĐỊNH Ở G1] — tra EQUATOR Network theo thiết kế thật
- Chuẩn đề cương: [CẦN XÁC ĐỊNH Ở G1]

*(Chuyển `thiet-ke-nghien-cuu` quyết định chi tiết ở G1)*

---

## PHẦN 6 — TIÊU CHÍ QUA CỔNG G0

Hệ chấm bằng `tools/g0_quality_gate.py`; báo cáo đầy đủ ở `G0_QUALITY_REPORT.md`.
**Ô tick dưới đây chỉ để đọc — nơi hệ ĐỌC THẬT là `study_meta.json → gate_params.G0`.**

```
PHẦN MÁY LÀM ĐƯỢC (tự động)
☑ Topic đề tài đã có
☑ Truy vấn PubMed đã chạy (22 bài tải về / 22 PMID duy nhất)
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

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study ZZCANARY-CAT-NGANG-DONG-THUAN --gate G0`):
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study ZZCANARY-CAT-NGANG-DONG-THUAN` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study ZZCANARY-CAT-NGANG-DONG-THUAN --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
