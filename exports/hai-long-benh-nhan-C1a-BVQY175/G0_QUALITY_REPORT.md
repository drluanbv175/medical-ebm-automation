# BÁO CÁO CHẤT LƯỢNG G0 — hai-long-benh-nhan-C1a-BVQY175

**Trạng thái:** `PASS_G0_CONFIRMED`  ·  **Hợp đồng:** `G0-2026.1`

> G0 = cổng CÂU HỎI NGHIÊN CỨU. `DRAFT_READY_NEEDS_HUMAN_REVIEW` là kết quả
> ĐÚNG của một lần chạy tự động — không phải lỗi. Chỉ `PASS_G0_CONFIRMED`
> mới có nghĩa câu hỏi đã được người thật chốt.

## Kiểm tra tự động (máy làm được)
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G0-AUTO-00 | Guardrail liêm chính G0 sạch | PASS | guardrail_passed=True |
| G0-AUTO-01 | Đề tài có chủ đề thật (không rỗng/placeholder) | PASS | topic='Sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh theo' |
| G0-AUTO-02 | Có bằng chứng THẬT làm nền (≥ 1 PMID từ PubMed) | PASS | n_pmids=16 |
| G0-AUTO-03 | Số hit dùng để kết luận khoảng trống là SỐ THẬT | PASS | counts_are_real=True; nhánh không tra được=[] |
| G0-AUTO-04 | Checkpoint đủ trường hợp đồng cho cổng sau đọc | PASS | 10 khóa gốc + 9 khóa pubmed_results đầy đủ |
| G0-AUTO-05 | Artifact A1 có đủ 6 thành phần theo doctrine | PASS | A1 có đủ 7 mục bắt buộc |
| G0-AUTO-06 | Đã tra ClinicalTrials.gov (chủ yếu phủ thử nghiệm can thiệp; ICTRP/PROSPERO ở G0-HUMAN-08) | PASS | ClinicalTrials.gov: 5 hồ sơ khớp, 3 đang tuyển |
| G0-AUTO-07 | Trường bác sĩ điền ở gate_params.G0 không chứa thông tin định danh | PASS | không thấy mẫu PII trong gate_params.G0 + chủ đề |
| G0-AUTO-08 | Truy vấn PubMed và ClinicalTrials.gov phủ khái niệm PICO đã chốt (P · I/E · O) | PASS | đủ khái niệm; P không có trong từ điển — truy vấn PI tự viết (query_en), PI chịu trách nhiệm phủ |

## Xác nhận người thật (bác sĩ phải chốt)
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G0-HUMAN-01 | PICO/PECO đủ 4 thành phần do bác sĩ viết | PASS | P/I/C/O đều có nội dung |
| G0-HUMAN-02 | Kết cục CHÍNH duy nhất, đo được, có thời điểm | PASS | 1 kết cục chính, có thang đo và thời điểm đo |
| G0-HUMAN-03 | Giả thuyết H0/H1 + chiều kỳ vọng + loại kiểm định | PASS | test_type=descriptive; H0=có; H1=có; chiều=có |
| G0-HUMAN-04 | Loại câu hỏi đã xác định | PASS | question_type=descriptive (chuẩn hoá: descriptive) |
| G0-HUMAN-05 | FINER đánh giá đủ từng tiêu chí (5/5), kết luận ĐẠT và có lý do | PASS | 5/5 tiêu chí có kết luận đạt kèm lý do |
| G0-HUMAN-06 | Đã đọc lại bằng chứng G0 và biện minh tính mới | PASS | evidence_reviewed_confirmed=True; novelty_justification=có |
| G0-HUMAN-07 | Chủ nhiệm/nhà phương pháp chốt PICO (vai trò + thời điểm + gắn đúng nội dung) | PASS | pico_confirmed=True; vai trò=pi; reviewed_at=2026-12-08T19:47:47+07:00; xác nhận gắn đúng nội dung hiện tại |
| G0-HUMAN-08 | PI đã tự tra WHO ICTRP (và PROSPERO cho tổng quan) + đánh giá chồng lấn khi có thử nghiệm đang tuyển | PASS | đã ghi ngày tra |

## Chuẩn báo cáo DỰ KIẾN (G1 quyết định chính thức)
- Mã thiết kế suy từ gợi ý G0: `cross_sectional`
- Chuẩn báo cáo: STROBE
- Chuẩn đề cương: Protocol định trước; đăng ký nếu cần minh bạch

## Manifest artifact
| Artifact | Đường dẫn | SHA-256 |
|---|---|---|
| A1 | exports/hai-long-benh-nhan-C1a-BVQY175/G0_A1_PICO_FINER_hai-long-benh-nhan-C1a-BVQY175.md | `593dc89dc247b94d618a434c5af9d7c3ef462758b8b8aa9d827b0f5593b21f5d` |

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

## Giới hạn phán định
PASS_G0_CONFIRMED chỉ xác nhận rằng câu hỏi nghiên cứu ĐÃ ĐƯỢC MỘT NGƯỜI THẬT VIẾT RA VÀ CHỐT, và nền bằng chứng máy dựng là thật. KHÔNG thẩm định chất lượng khoa học của câu hỏi, không thay tổng quan y văn có hệ thống, không thay Hội đồng Đạo đức. Một PICO đầy đủ vẫn có thể là một PICO tồi.

> Cần bác sĩ kiểm chứng.
