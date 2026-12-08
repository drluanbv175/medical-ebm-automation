# BÁO CÁO CHẤT LƯỢNG G1 — hai-long-benh-nhan-C1a-BVQY175

**Trạng thái:** `DRAFT_READY_NEEDS_HUMAN_REVIEW`

## Kiểm tra tự động
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G1-AUTO-00 | Guardrail liêm chính G1 sạch | PASS | guardrail_passed=True |
| G1-AUTO-01 | Tiền đề G0 có checkpoint và guardrail sạch | REVIEW | G0 chấm sống=DRAFT_READY_NEEDS_HUMAN_REVIEW — câu hỏi nghiên cứu chưa được chốt; bản LƯU=PASS_G0_CONFIRMED |
| G1-AUTO-02 | Mã thiết kế thuộc vocabulary canonical | PASS | internal_code='cross_sectional' |
| G1-AUTO-02c | Thiết kế bác sĩ đã ghim được chuỗi G0–G10 hỗ trợ (không bị thay bằng suy luận) | PASS | không có pin bị từ chối |
| G1-AUTO-02d | Thiết kế hợp với loại câu hỏi đã chốt ở G0 | PASS | thiết kế «cross_sectional» hợp với loại câu hỏi G0 «descriptive» |
| G1-AUTO-02b | ICH E6(R3) Annex 2 Step 4: thiết kế phương pháp mới đủ fitness-for-purpose và giám sát | PASS | status=NOT_APPLICABLE; methods=không áp dụng |
| G1-AUTO-03 | Chuẩn báo cáo khớp thiết kế | PASS | đã chọn='STROBE + CROSS + RECORD'; canon='STROBE' |
| G1-AUTO-03b | Chuẩn đề cương/protocol khớp thiết kế | PASS | đã chọn='Protocol định trước; đăng ký nếu cần minh bạch'; canon='Protocol định trước; đăng ký nếu cần minh bạch' |
| G1-AUTO-04 | Thiết kế không còn suy luận mơ hồ | PASS | ambiguous=false |
| G1-AUTO-04b | So sánh ít nhất ba phương án và kiểm soát đủ nhóm sai lệch/trustworthiness theo thiết kế | PASS | primary_present=True; alternatives_complete=True; rationale_present=True; bias_controls=7 |
| G1-AUTO-04c | SAP không chứa khuôn phân tích mâu thuẫn với thiết kế | PASS | không phát hiện khuôn sai cho cross_sectional |
| G1-AUTO-05 | Đủ bộ A1b/A2/A2b/A13/A13b và các phần bắt buộc | PASS | 5/5 artifact có mặt và qua kiểm cấu trúc |
| G1-AUTO-07 | Đề cương lõi không còn ô trống thuộc phạm vi G1 (dòng hoãn cho cổng sau được bỏ qua) | PASS | mọi dòng thuộc G1 của PHẦN 0 đã có nội dung |
| G1-AUTO-06 | Có định danh PMID/DOI khớp chuỗi trong Evidence Ledger (CHƯA xác minh qua PubMed/Crossref — việc đó thuộc cổng A12 kiem-chung-trich-dan) | PASS | 57 PMID/DOI được thu, ledger_traceable=True (khớp CHUỖI, KHÔNG gọi PubMed để xác minh tồn tại) |
| G1-AUTO-08 | Sổ rủi ro phủ khâu phân tích số liệu và khâu khống chế sai lệch | PASS | «phân tích số liệu»: R8; «khống chế sai lệch»: R4, R9 |

## Xác nhận người thật
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G1-HUMAN-01 | PI/methodologist xác nhận thiết kế | PASS | pin='cross_sectional'; design_confirmed=True |
| G1-HUMAN-02 | Mục tiêu và kết cục chính vận hành đã chốt | PASS | objectives=đủ; outcome_name=có; measure=có; timepoint=có; type=có |
| G1-HUMAN-03 | Quần thể, tiêu chí chọn, tuyển mẫu, bối cảnh và thời gian đã xác định | PASS | population=có; inclusion=có; exclusion=có; recruitment=có; setting=có; study_period=có |
| G1-HUMAN-04 | Can thiệp/phơi nhiễm, đối chứng và lịch theo dõi đã xác định | PASS | intervention_or_exposure=có; comparator=có; follow_up_schedule=có |
| G1-HUMAN-05 | Estimand đủ 5 thuộc tính khi là RCT | PASS | N/A cho thiết kế không phải RCT |
| G1-HUMAN-06 | Đề cương lõi, kiểm soát sai lệch và tính khả thi được xác nhận | PASS | protocol_core_confirmed=True; bias_controls_confirmed=True; feasibility_confirmed=True |
| G1-HUMAN-07 | Khoảng trống và nội dung trích dẫn đã được người thật đọc lại | PASS | evidence_review_confirmed=True; identifiers=57 |
| G1-HUMAN-08 | Có vai trò, thời điểm rà phương pháp và xác nhận gắn đúng nội dung | PASS | reviewed_by_role=pi; reviewed_at=2026-12-08T19:25:57+07:00; xác nhận gắn đúng nội dung hiện tại |

## Manifest artifact
| Artifact | Đường dẫn | SHA-256 |
|---|---|---|
| A1b | exports/hai-long-benh-nhan-C1a-BVQY175/G1_A1b_PROJECT_CHARTER_hai-long-benh-nhan-C1a-BVQY175.md | `63c7d7f9a29f276d3d3bcd9536264e66ff72912492b765045e9abea5ed710653` |
| A2 | exports/hai-long-benh-nhan-C1a-BVQY175/G1_A2_PROTOCOL_DESIGN_hai-long-benh-nhan-C1a-BVQY175.md | `f67c2469eb74901f4ff4973661e542e7ac102cabdc4168c5f3e12b15a90ec982` |
| A2b | exports/hai-long-benh-nhan-C1a-BVQY175/G1_A2b_EVIDENCE_LEDGER_hai-long-benh-nhan-C1a-BVQY175.md | `c6cc00faadf195d5fa68e03f86070eabb42e557093aea80a2f8cfc599f1bd2dc` |
| A13 | exports/hai-long-benh-nhan-C1a-BVQY175/G1_A13_IMPLEMENTATION_PLAN_hai-long-benh-nhan-C1a-BVQY175.md | `b5447450de68773cb6885835d25b55247f24293ae6b1caf21890f6d667e99b9d` |
| A13b | exports/hai-long-benh-nhan-C1a-BVQY175/G1_A13b_RISK_REGISTER_hai-long-benh-nhan-C1a-BVQY175.md | `233a0584ae77bccb1a2ca20550f07dbb9084da631cb6b44b99f74a135100f2bb` |

## Nền chuẩn
| Chuẩn | Phạm vi | PMID/DOI/URL |
|---|---|---|
| EQUATOR Network | Bản đồ guideline theo loại nghiên cứu | https://www.equator-network.org/library/ |
| SPIRIT 2025 | Protocol thử nghiệm ngẫu nhiên | PMID:40294593; DOI:10.1001/jama.2025.4486 |
| CONSORT 2025 | Báo cáo kết quả thử nghiệm ngẫu nhiên | DOI:10.1136/bmj-2024-081123 |
| ICH E6(R3) Annex 2 Step 4 | Thử nghiệm có yếu tố phi tập trung, pragmatic và/hoặc RWD | https://database.ich.org/sites/default/files/ICH_E6%28R3%29_Annex%202_Guideline_Step%204_2026_0603_0.pdf |
| PRISMA-P 2015 | Protocol tổng quan hệ thống | DOI:10.1186/2046-4053-4-1 |
| ICH E6(R3) | Quality-by-design và GCP cho thử nghiệm lâm sàng | https://www.ema.europa.eu/en/ich-e6-good-clinical-practice-scientific-guideline |
| ICH E8(R1) — General considerations for clinical studies | NTC-G1-1/2: thiết kế phù hợp mục đích, chất lượng từ khâu thiết kế | https://www.ema.europa.eu/en/scientific-guidelines/ich-e8-general-considerations-clinical-studies |
| ICH E9(R1) — Addendum on Estimands and Sensitivity Analysis | NTC-G1-3: estimand và biến cố xen giữa định trước trong đề cương | https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf |
| STROBE (von Elm và cs., 2007) | NTC-G1-4: chuẩn báo cáo cho thiết kế quan sát | PMID:18064739; DOI:10.1016/S0140-6736(07)61602-X |
| STARD 2015 | NTC-G1-4: chuẩn báo cáo cho nghiên cứu độ chính xác chẩn đoán | PMID:26511519; DOI:10.1136/bmj.h5527 |
| TRIPOD+AI (2024) | NTC-G1-4: chuẩn báo cáo cho mô hình dự báo | PMID:38626948; DOI:10.1136/bmj-2023-078378 |
| PRISMA 2020 | NTC-G1-4: chuẩn báo cáo cho tổng quan hệ thống | PMID:33782057; DOI:10.1136/bmj.n71 |
| GRAMMS (O'Cathain và cs., 2008) | NTC-G1-4: chuẩn báo cáo cho nghiên cứu hỗn hợp định tính–định lượng | PMID:18416914; DOI:10.1258/jhsrp.2007.007074 |
| Singapore Statement on Research Integrity (2010) | NTC-G1-5: trung thực trong trích dẫn và trình bày | PMID:21390871; DOI:10.1080/08989621.2011.557296 |
| ICMJE Recommendations (Updated January 2026) | NTC-G1-5: trích dẫn chính xác, nguồn kiểm chứng được | https://www.icmje.org/recommendations/ |

## Giới hạn phán định
PASS_G1_CONFIRMED chỉ xác nhận thiết kế/reporting map và bộ artifact G1 theo bằng chứng đã ghi; không thay IRB, khóa SAP, dữ liệu thật hoặc thẩm định khoa học độc lập. Checklist báo cáo đánh giá tính đầy đủ của mô tả, không tự chứng minh chất lượng thiết kế hay thực hiện.

> Cần bác sĩ kiểm chứng.
