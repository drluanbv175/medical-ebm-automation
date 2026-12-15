# BÁO CÁO CHẤT LƯỢNG G0 — ZZCANARY-RCT-THI-DIEM

**Trạng thái:** `DRAFT_READY_NEEDS_HUMAN_REVIEW`  ·  **Hợp đồng:** `G0-2026.2`

> G0 = cổng CÂU HỎI NGHIÊN CỨU. `DRAFT_READY_NEEDS_HUMAN_REVIEW` là kết quả
> ĐÚNG của một lần chạy tự động — không phải lỗi. Chỉ `PASS_G0_CONFIRMED`
> mới có nghĩa câu hỏi đã được người thật chốt.

## Kiểm tra tự động (máy làm được)
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G0-AUTO-00 | Guardrail liêm chính G0 sạch | PASS | guardrail_passed=True |
| G0-AUTO-01 | Đề tài có chủ đề thật (không rỗng/placeholder) | PASS | topic='Tuyển chọn, giữ chân và tuân thủ tin nhắn nhắc uống thuốc ở người tăng huyết áp ' |
| G0-AUTO-02 | Có bằng chứng THẬT làm nền (≥ 1 PMID từ PubMed) | PASS | n_pmids=21 |
| G0-AUTO-03 | Số hit dùng để kết luận khoảng trống là SỐ THẬT | PASS | counts_are_real=True; nhánh không tra được=[] |
| G0-AUTO-04 | Checkpoint đủ trường hợp đồng cho cổng sau đọc | PASS | 10 khóa gốc + 9 khóa pubmed_results đầy đủ |
| G0-AUTO-05 | Artifact A1 có đủ 6 thành phần theo doctrine | PASS | A1 có đủ 7 mục bắt buộc |
| G0-AUTO-06 | Đã tra ClinicalTrials.gov (chủ yếu phủ thử nghiệm can thiệp; ICTRP/PROSPERO ở G0-HUMAN-08) | PASS | ClinicalTrials.gov: 90 hồ sơ khớp, 18 đang tuyển |
| G0-AUTO-07 | Trường bác sĩ điền ở gate_params.G0 không chứa thông tin định danh | PASS | không thấy mẫu PII trong gate_params.G0 + chủ đề |
| G0-AUTO-08 | Truy vấn PubMed và ClinicalTrials.gov phủ khái niệm PICO đã chốt (P · I/E · O) | PASS | PICO chưa chốt — đối chiếu khi PI chốt PICO |
| G0-AUTO-09 | Tổng hợp bằng chứng (T3) và phân tích khoảng trống (T4) có và đạt kiểm máy; khoảng trống nêu lý do | REVIEW | T3 1 lỗi: thiếu G0_TONG_HOP_BANG_CHUNG_ZZCANARY-RCT-THI-DIEM.json (G0-T3 — agent tong-quan-y-van) / T4 1 lỗi: thiếu G0_KHOANG_TRONG_ZZCANARY-RCT-THI-DIEM.json (G0-T4 — agent khoang-trong-nghien-cuu) |

## Xác nhận người thật (bác sĩ phải chốt)
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G0-HUMAN-01 | Khung câu hỏi phù hợp loại đề tài (PICO/PECO, PCC, SPIDER) đủ thành phần, do bác sĩ viết | REVIEW | thiếu: population, intervention, comparison, outcomes |
| G0-HUMAN-02 | Kết cục CHÍNH duy nhất, đo được, có thời điểm | REVIEW | primary_outcome=thiếu; thang đo=thiếu; thời điểm đo=thiếu |
| G0-HUMAN-03 | Giả thuyết H0/H1 + chiều kỳ vọng + loại kiểm định | REVIEW | test_type=thiếu; H0=thiếu; H1=thiếu; chiều=thiếu |
| G0-HUMAN-04 | Loại câu hỏi đã xác định | REVIEW | question_type=thiếu |
| G0-HUMAN-05 | FINER đánh giá đủ từng tiêu chí (5/5), kết luận ĐẠT và có lý do | REVIEW | thiếu: feasible, interesting, novel, ethical, relevant |
| G0-HUMAN-06 | Đã đọc lại bằng chứng G0 và biện minh tính mới | REVIEW | evidence_reviewed_confirmed=False; novelty_justification=thiếu |
| G0-HUMAN-07 | Chủ nhiệm/nhà phương pháp chốt PICO (vai trò + thời điểm + gắn đúng nội dung) | REVIEW | pico_confirmed=False; vai trò=thiếu; reviewed_at=thiếu; `reviewed_at` không phải ISO-8601 hợp lệ hoặc ở tương lai |
| G0-HUMAN-08 | PI đã tự tra WHO ICTRP (và PROSPERO cho tổng quan) + đánh giá chồng lấn khi có thử nghiệm đang tuyển | REVIEW | thiếu ngày tra (ISO, không ở tương lai): ictrp; ClinicalTrials.gov có 18 thử nghiệm đang tuyển khớp — thiếu registry_overlap_assessment |
| G0-HUMAN-09 | Kết cục chính đối chiếu bộ kết cục cốt lõi (COMET) và quan trọng với người bệnh | REVIEW | thiếu bo_ket_cuc_cot_loi (chưa ghi kết quả tra COMET) |

## Việc còn lại trước khi được ghi PASS_G0_CONFIRMED
1. Agent tong-quan-y-van soạn/sửa G0_TONG_HOP_BANG_CHUNG_<mã>.json (T3); agent khoang-trong-nghien-cuu soạn/sửa G0_KHOANG_TRONG_<mã>.json theo g0/khoang_trong/v2 (dac_trung_picos · ly_do_khoang_trong theo Robinson 2011 · tong_quan_lam_nen); kiểm bằng tools/g0_tong_hop.py rồi dựng lại A1: python3 tools/run_g0_auto.py --study <mã> --dung-lai-a1.
2. Điền gate_params.G0.population/intervention/comparison/outcomes trong study_meta.json (ghi 'không có nhóm so sánh — mô tả' nếu đúng vậy).
3. Điền primary_outcome (1 kết cục) + primary_outcome_measure + primary_outcome_timepoint.
4. Điền test_type (superiority/non_inferiority/equivalence/descriptive); nếu không phải nghiên cứu mô tả thì điền cả hypothesis_h0/h1 và expected_direction.
5. Điền question_type: treatment (≡ therapy)/diagnosis/prognosis/harm/descriptive/qualitative/prediction_model/economic (kinh tế y tế — CHEERS 2022)/measurement (thuộc tính đo lường — COSMIN)/screening (sàng lọc).
6. Viết cho mỗi khoá finer_* một câu kết luận + lý do (F và E máy KHÔNG thể tự đánh giá). Tiêu chí KHÔNG ĐẠT ⇒ đổi câu hỏi nghiên cứu, hoặc ghi rõ vì sao vẫn chấp nhận.
7. Đọc danh sách PMID ở §3 của A1, rồi đặt evidence_reviewed_confirmed=true và viết novelty_justification.
8. Đặt pico_confirmed=true, reviewed_by_role (PI/chủ nhiệm/methodologist), reviewed_at dạng ISO-8601 (không ở tương lai) và dau_van_tay_chot="6607c9cca8bc84a3" (dấu của nội dung đang chốt). Không cần lưu danh tính.
9. Tự tra WHO ICTRP (trialsearch.who.int) — và PROSPERO nếu là tổng quan hệ thống — rồi ghi gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD", "prospero": "YYYY-MM-DD"}; có thử nghiệm đang tuyển khớp ⇒ viết registry_overlap_assessment (khác biệt/chồng lấn).
10. Tra COMET Database (comet-initiative.org) theo bệnh + can thiệp rồi ghi gate_params.G0.bo_ket_cuc_cot_loi = {"ngay_tra": "YYYY-MM-DD", "ket_qua": "co_dung|co_khong_dung|chua_co|khong_ap_dung", "ten_bo": "…", "nguon": "PMID/DOI/URL", "ly_do_khong_dung": "…", "ly_do": "…"} và ket_cuc_quan_trong_voi_nguoi_benh (vì sao kết cục chính quan trọng với người bệnh).

## Chuẩn báo cáo DỰ KIẾN (G1 quyết định chính thức)
- Mã thiết kế suy từ gợi ý G0: `rct`
- Chuẩn báo cáo: CONSORT 2025
- Chuẩn đề cương: SPIRIT 2025; đăng ký trial TRƯỚC tuyển mẫu; ICH-GCP nếu áp dụng

## Manifest artifact
| Artifact | Đường dẫn | SHA-256 |
|---|---|---|
| A1 | exports/ZZCANARY-RCT-THI-DIEM/G0_A1_PICO_FINER_ZZCANARY-RCT-THI-DIEM.md | `20004d4709bb18b394681274e0e4f1e9aba0aed2ad6da03772a7cca2e91fa8d4` |

## Nền chuẩn
| Chuẩn | Phạm vi | PMID/DOI/URL |
|---|---|---|
| PICO framework | Khung câu hỏi lâm sàng/nghiên cứu 4 thành phần | PMID:7582737 |
| FINER criteria (Hulley, Designing Clinical Research) | Sàng lọc câu hỏi nghiên cứu: Feasible/Interesting/Novel/Ethical/Relevant | PMID:31462805; DOI:10.4103/ija.IJA_198_19 |
| EQUATOR Network | Bản đồ chuẩn báo cáo theo loại thiết kế (dùng cho chuẩn dự kiến ở G0) | https://www.equator-network.org/library/ |
| ICMJE Recommendations | Đăng ký nghiên cứu trước khi tuyển người tham gia đầu tiên | https://www.icmje.org/recommendations/ |
| SPIRIT 2025 | NTC-G0-1: mục tiêu và kết cục chính đo được, có thời điểm | PMID:40294953; DOI:10.1136/bmj-2024-081477 |
| ICH E9(R1) — Addendum on Estimands and Sensitivity Analysis | NTC-G0-1: câu hỏi khoa học định trước, giả thuyết và loại kiểm định | https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf |
| Lancet REWARD 2014 — Increasing value, reducing waste (Macleod và cs.) | NTC-G0-2: chống lãng phí nghiên cứu — tính mới chứng minh bằng y văn thật | PMID:24411643; DOI:10.1016/S0140-6736(13)62329-6 |
| TOP Guidelines 2025 (Transparency and Openness Promotion) | NTC-G0-2: truy vấn tìm y văn tái lập được | https://www.cos.io/initiatives/top-guidelines |
| WMA Declaration of Helsinki 2024 | NTC-G0-3: tránh nghiên cứu không cần thiết; đăng ký trước | https://www.wma.net/policies-post/wma-declaration-of-helsinki/ |
| WHO ICTRP — International Clinical Trials Registry Platform | NTC-G0-3: tra nghiên cứu đang/đã đăng ký để tránh lặp lại | https://www.who.int/tools/clinical-trials-registry-platform |
| Luật 91/2025/QH15 — Luật Bảo vệ dữ liệu cá nhân | NTC-G0-5: bảo vệ dữ liệu cá nhân ngay từ câu hỏi nghiên cứu | https://vanban.chinhphu.vn/?classid=1&docid=214590&pageid=27160&typegroup= |
| Singapore Statement on Research Integrity (2010) | NTC-G0-5: trung thực và trách nhiệm trong nghiên cứu | PMID:21390871; DOI:10.1080/08989621.2011.557296 |
| Robinson KA và cs. 2011 — khung xác định và đặc trưng khoảng trống nghiên cứu | NTC-G0-2 / G0-AUTO-09: khoảng trống đặc trưng theo PICOS + bối cảnh, lý do theo bốn nhóm | PMID:21937195; DOI:10.1016/j.jclinepi.2011.06.009 |
| Lund H và cs. 2016 — Towards evidence based research | NTC-G0-2 / G0-AUTO-09: câu hỏi mới dựa trên tổng quan hệ thống hiện có | PMID:27797786; DOI:10.1136/bmj.i5440 |
| JBI Manual for Evidence Synthesis 2024 — §10.2.3 (PCC: population, concept, context) | NTC-G0-1 / G0-HUMAN-01: khung câu hỏi của tổng quan phạm vi | DOI:10.46658/JBIMES-24-01 |
| SPIDER (Cooke và cs. 2012) | NTC-G0-1 / G0-HUMAN-01: khung câu hỏi nghiên cứu định tính/hỗn hợp | PMID:22829486; DOI:10.1177/1049732312452938 |
| COMET Handbook v1.0 (Williamson và cs. 2017) | NTC-G0-6 / G0-HUMAN-09: đối chiếu bộ kết cục cốt lõi; kết cục quan trọng với người bệnh | PMID:28681707; DOI:10.1186/s13063-017-1978-4 |

## Giới hạn phán định
PASS_G0_CONFIRMED chỉ xác nhận rằng câu hỏi nghiên cứu ĐÃ ĐƯỢC MỘT NGƯỜI THẬT VIẾT RA VÀ CHỐT, và nền bằng chứng máy dựng là thật. KHÔNG thẩm định chất lượng khoa học của câu hỏi, không thay tổng quan y văn có hệ thống, không thay Hội đồng Đạo đức. Một PICO đầy đủ vẫn có thể là một PICO tồi.

> Cần bác sĩ kiểm chứng.
