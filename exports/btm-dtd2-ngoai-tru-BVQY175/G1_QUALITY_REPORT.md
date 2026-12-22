# BÁO CÁO CHẤT LƯỢNG G1 — btm-dtd2-ngoai-tru-BVQY175

**Trạng thái:** `PASS_G1_CONFIRMED`

## Kiểm tra tự động
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G1-AUTO-00 | Guardrail liêm chính G1 sạch | PASS | guardrail_passed=True |
| G1-AUTO-01 | Tiền đề G0 có checkpoint và guardrail sạch | PASS | G0 chấm sống=PASS_G0_CONFIRMED |
| G1-AUTO-02 | Mã thiết kế thuộc vocabulary canonical | PASS | internal_code='cross_sectional' |
| G1-AUTO-02c | Thiết kế bác sĩ đã ghim được chuỗi G0–G10 hỗ trợ (không bị thay bằng suy luận) | PASS | không có pin bị từ chối |
| G1-AUTO-02d | Thiết kế hợp với loại câu hỏi đã chốt ở G0 | PASS | thiết kế «cross_sectional» hợp với loại câu hỏi G0 «descriptive» |
| G1-AUTO-02b | ICH E6(R3) Annex 2 Step 4: thiết kế phương pháp mới đủ fitness-for-purpose và giám sát | PASS | status=NOT_APPLICABLE; methods=không áp dụng |
| G1-AUTO-03 | Chuẩn báo cáo khớp thiết kế | PASS | đã chọn='STROBE + RECORD'; canon='STROBE' |
| G1-AUTO-03b | Chuẩn đề cương/protocol khớp thiết kế | PASS | đã chọn='Protocol định trước; đăng ký nếu cần minh bạch'; canon='Protocol định trước; đăng ký nếu cần minh bạch' |
| G1-AUTO-04 | Thiết kế không còn suy luận mơ hồ | PASS | ambiguous=false |
| G1-AUTO-04b | So sánh ít nhất ba phương án và kiểm soát đủ nhóm sai lệch/trustworthiness theo thiết kế | PASS | primary_present=True; alternatives_complete=True; rationale_present=True; bias_controls=7 |
| G1-AUTO-04c | SAP không chứa khuôn phân tích mâu thuẫn với thiết kế | PASS | không phát hiện khuôn sai cho cross_sectional |
| G1-AUTO-05 | Đủ bộ A1b/A2/A2b/A13/A13b và các phần bắt buộc | PASS | 5/5 artifact có mặt và qua kiểm cấu trúc |
| G1-AUTO-07 | Đề cương lõi không còn ô trống thuộc phạm vi G1 (dòng hoãn cho cổng sau được bỏ qua) | PASS | mọi dòng thuộc G1 của PHẦN 0 đã có nội dung |
| G1-AUTO-06 | Có định danh PMID/DOI khớp chuỗi trong Evidence Ledger (CHƯA xác minh qua PubMed/Crossref — việc đó thuộc cổng A12 kiem-chung-trich-dan) | PASS | 92 PMID/DOI được thu, ledger_traceable=True (khớp CHUỖI, KHÔNG gọi PubMed để xác minh tồn tại) |
| G1-AUTO-08 | Sổ rủi ro phủ khâu phân tích số liệu và khâu khống chế sai lệch | PASS | «phân tích số liệu»: R12, R13; «khống chế sai lệch»: R10, R11, R12, R13 |

## Xác nhận người thật
| Mã | Tiêu chí | Trạng thái | Bằng chứng |
|---|---|---|---|
| G1-HUMAN-01 | PI/methodologist xác nhận thiết kế | PASS | pin='cross_sectional'; design_confirmed=True |
| G1-HUMAN-02 | Mục tiêu và kết cục chính vận hành đã chốt | PASS | objectives=đủ; outcome_name=có; measure=có; timepoint=có; type=có |
| G1-HUMAN-03 | Quần thể, tiêu chí chọn, tuyển mẫu, bối cảnh và thời gian đã xác định | PASS | population=có; inclusion=có; exclusion=có; recruitment=có; setting=có; study_period=có |
| G1-HUMAN-04 | Can thiệp/phơi nhiễm, đối chứng và lịch theo dõi đã xác định | PASS | intervention_or_exposure=có; comparator=có; follow_up_schedule=có |
| G1-HUMAN-05 | Estimand đủ 5 thuộc tính khi là RCT | PASS | N/A cho thiết kế không phải RCT |
| G1-HUMAN-06 | Đề cương lõi, kiểm soát sai lệch và tính khả thi được xác nhận | PASS | protocol_core_confirmed=True; bias_controls_confirmed=True; feasibility_confirmed=True |
| G1-HUMAN-07 | Khoảng trống và nội dung trích dẫn đã được người thật đọc lại | PASS | evidence_review_confirmed=True; identifiers=92 |
| G1-HUMAN-08 | Có vai trò, thời điểm rà phương pháp và xác nhận gắn đúng nội dung | PASS | reviewed_by_role=chủ nhiệm; reviewed_at=2026-12-23T04:04:27+07:00; xác nhận gắn đúng nội dung hiện tại |

## Manifest artifact
| Artifact | Đường dẫn | SHA-256 |
|---|---|---|
| A1b | exports/btm-dtd2-ngoai-tru-BVQY175/G1_A1b_PROJECT_CHARTER_btm-dtd2-ngoai-tru-BVQY175.md | `c72f93e573e129de7d032d45be4c95f34a11bcb5171a622ef9c6d269fc527464` |
| A2 | exports/btm-dtd2-ngoai-tru-BVQY175/G1_A2_PROTOCOL_DESIGN_btm-dtd2-ngoai-tru-BVQY175.md | `38cee788fb22e369bb7b76ffe335a0152af615ae5c46b08974cd40cc5006a5c6` |
| A2b | exports/btm-dtd2-ngoai-tru-BVQY175/G1_A2b_EVIDENCE_LEDGER_btm-dtd2-ngoai-tru-BVQY175.md | `09546825d79c40921ac84623d58a5901384d382aa3d7eba3d3743c8c43b2537a` |
| A13 | exports/btm-dtd2-ngoai-tru-BVQY175/G1_A13_IMPLEMENTATION_PLAN_btm-dtd2-ngoai-tru-BVQY175.md | `42b8b1a7229834db7ea0e4fd6781b9e814a6d9458597a970a2cd3995a8e97712` |
| A13b | exports/btm-dtd2-ngoai-tru-BVQY175/G1_A13b_RISK_REGISTER_btm-dtd2-ngoai-tru-BVQY175.md | `e71f2468cba8ee7a218505184c79f15cbc37b9c8c034ef2e1423c2ea58589434` |

## Nền chuẩn
| Chuẩn | Phạm vi | PMID/DOI/URL |
|---|---|---|
| EQUATOR Network | Bản đồ guideline theo loại nghiên cứu | https://www.equator-network.org/library/ |
| SPIRIT 2025 | Protocol thử nghiệm ngẫu nhiên | PMID:40294593; DOI:10.1001/jama.2025.4486 |
| CONSORT 2025 | Báo cáo kết quả thử nghiệm ngẫu nhiên | DOI:10.1136/bmj-2024-081123 |
| CONSORT-Outcomes 2022 | Kết cục chính thử nghiệm đủ biến đo · chỉ số phân tích · cách tổng hợp · thời điểm | PMID:36511921; DOI:10.1001/jama.2022.21022 |
| ICH E6(R3) Annex 2 Step 4 | Thử nghiệm có yếu tố phi tập trung, pragmatic và/hoặc RWD | https://database.ich.org/sites/default/files/ICH_E6%28R3%29_Annex%202_Guideline_Step%204_2026_0603_0.pdf |
| PRECIS-2 2015 | Mức thực dụng–giải thích của thiết kế thử nghiệm (chín miền) khi khai yếu tố pragmatic | PMID:25956159; DOI:10.1136/bmj.h2147 |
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
| RECORD 2015 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:26440803; DOI:10.1371/journal.pmed.1001885 |
| CONSORT-ROUTINE 2021 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:33926904; DOI:10.1136/bmj.n857 |
| CROSS 2021 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:33886027; DOI:10.1007/s11606-021-06737-1 |
| COSMIN 2021 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:33818733; DOI:10.1007/s11136-021-02822-4 |
| COREQ 2007 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:17872937; DOI:10.1093/intqhc/mzm042 |
| SRQR 2014 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:24979285; DOI:10.1097/ACM.0000000000000388 |
| SQUIRE 2.0 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:26369893; DOI:10.1136/bmjqs-2015-004411 |
| StaRI 2017 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:28264797; DOI:10.1136/bmj.i6795 |
| TARGET 2025 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:40903028; DOI:10.1136/bmj-2025-087179 |
| RECORD-PE 2018 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:30429167; DOI:10.1136/bmj.k3532 |
| ACCORD 2024 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:38261576; DOI:10.1371/journal.pmed.1004326 |
| CHEERS 2022 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:35017145; DOI:10.1136/bmj-2021-067975 |
| TREND 2004 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:14998794; DOI:10.2105/ajph.94.3.361 |
| CARE 2013 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:24228906; DOI:10.1186/1752-1947-7-223 |
| CONSORT Cluster 2012 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:22951546; DOI:10.1136/bmj.e5661 |
| CONSORT NI 2012 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:23268518; DOI:10.1001/jama.2012.87802 |
| STARD-AI 2025 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:40954311; DOI:10.1038/s41591-025-03953-8 |
| SPIRIT-AI 2020 | đề cương thử nghiệm có can thiệp AI (K17) | PMID:32908284; DOI:10.1038/s41591-020-1037-7 |
| TRIPOD-LLM 2025 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:39779929; DOI:10.1038/s41591-024-03425-5 |
| STROBE-Equity 2025 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:40903054; DOI:10.1136/bmj-2024-083882 |
| STROBE-EPIC 2026 | đề cương cắt ngang ước lượng tỷ lệ hiện mắc/mới mắc (K17, cộng thêm vào STROBE) | PMID:42475690; DOI:10.7326/ANNALS-25-02412 |
| SPIRIT-PRO 2018 | đề cương thử nghiệm có kết cục do người bệnh báo cáo (K17, có điều kiện) | PMID:29411037; DOI:10.1001/jama.2017.21903 |
| CONSORT Pilot 2016 | thử nghiệm ngẫu nhiên thí điểm/khả thi (K17, có điều kiện) | PMID:27777223; DOI:10.1136/bmj.i5239 |
| SAGER 2016 | phân tích/so sánh theo giới tính và giới (K17, có điều kiện) | PMID:29451543; DOI:10.1186/s41073-016-0007-6 |
| GRIPP2 2017 | người bệnh/công chúng tham gia vào nghiên cứu (K17, có điều kiện) | PMID:28768629; DOI:10.1136/bmj.j3453 |
| CHART 2025 | nghiên cứu chatbot AI tư vấn sức khoẻ (K17, có điều kiện) | PMID:40745595; DOI:10.1186/s12916-025-04274-w |
| SANRA 2019 | chương tổng quan tài liệu của đề cương (tổng quan tường thuật) | PMID:30962953; DOI:10.1186/s41073-019-0064-8 |
| PRISMA-S 2021 | mục mô tả tìm kiếm của chương tổng quan tài liệu | PMID:34285662; DOI:10.5195/jmla.2021.962 |
| CONSORT-SW 2018 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:30413417; DOI:10.1136/bmj.k1614 |
| PRIOR 2022 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:35944924; DOI:10.1136/bmj-2022-070849 |
| CONSORT crossover 2019 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:31366597; DOI:10.1136/bmj.l4378 |
| CONSORT factorial 2023 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:38051324; DOI:10.1001/jama.2023.19793 |
| STROBE-MR 2021 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:34698778; DOI:10.1001/jama.2021.18236 |
| GRRAS 2011 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:21130355; DOI:10.1016/j.jclinepi.2010.03.002 |
| CENT 2015 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:25976398; DOI:10.1136/bmj.h1738 |
| SPENT 2019 | đề cương thử nghiệm N-of-1 (biến thể thiết kế) | PMID:32107202; DOI:10.1136/bmj.m122 |
| PRISMA-ScR 2018 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:30178033; DOI:10.7326/M18-0850 |
| PRISMA-NMA 2015 | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:26030634; DOI:10.7326/M14-2385 |
| JBI 2015 (umbrella reviews) | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:26360830; DOI:10.1097/XEB.0000000000000055 |
| JBI 2020 (scoping reviews) | chuẩn báo cáo hệ thi hành ở đề cương (K17 · biến thể thiết kế) | PMID:33038124; DOI:10.11124/JBIES-20-00167 |
| HARPER 2023 | mẫu đề cương nghiên cứu dữ liệu thực (bảng mục gốc) | PMID:36215113; DOI:10.1002/pds.5507 |
| CHERRIES 2004 | họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục) | PMID:15471760; DOI:10.2196/jmir.6.3.e34 |
| STREGA 2009 | họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục) | PMID:19189221; DOI:10.1007/s10654-008-9302-y |
| MOOSE 2000 | họ chuẩn báo cáo nhận diện khi PI khai chuẩn mở rộng (chưa có bảng mục) | PMID:10789670; DOI:10.1001/jama.283.15.2008 |
| TIDieR 2014 | mô tả can thiệp trong danh mục chuẩn theo thiết kế | PMID:24609605; DOI:10.1136/bmj.g1687 |
| RoB 2 (2019) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:31462531; DOI:10.1136/bmj.l4898 |
| ROBINS-I (2016) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:27733354; DOI:10.1136/bmj.i4919 |
| ROBINS-E (2024) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:38555664; DOI:10.1016/j.envint.2024.108602 |
| AMSTAR 2 (2017) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:28935701; DOI:10.1136/bmj.j4008 |
| Murad 2018 | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:29420178; DOI:10.1136/bmjebm-2017-110853 |
| ROBIS (2016) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:26092286; DOI:10.1016/j.jclinepi.2015.06.005 |
| QUADAS-3 (2026) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:41698208; DOI:10.7326/ANNALS-25-02104 |
| QUADAS-2 (2011) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:22007046; DOI:10.7326/0003-4819-155-8-201110180-00009 |
| QUADAS-C (2021) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:34698503; DOI:10.7326/M21-2234 |
| PROBAST+AI (2025) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:40127903; DOI:10.1136/bmj-2024-082505 |
| CINeMA (2020) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:32243458; DOI:10.1371/journal.pmed.1003082 |
| JBI case series checklist (2020) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:33038125; DOI:10.11124/JBISRIR-D-19-00099 |
| COSMIN Risk of Bias (2020) | công cụ thẩm định nguy cơ sai lệch/độ tin cậy ghi trong kế hoạch đề cương (biến thể thiết kế) | PMID:33267819; DOI:10.1186/s12874-020-01179-5 |
| Cochrane EPOC — Suggested risk of bias criteria for EPOC reviews (2017) | tiêu chí nguy cơ sai lệch cho chuỗi thời gian ngắt quãng (biến thể thiết kế) | https://epoc.cochrane.org/sites/epoc.cochrane.org/files/uploads/Resources-for-authors2017/suggested_risk_of_bias_criteria_for_epoc_reviews.pdf |

## Giới hạn phán định
PASS_G1_CONFIRMED chỉ xác nhận thiết kế/reporting map và bộ artifact G1 theo bằng chứng đã ghi; không thay IRB, khóa SAP, dữ liệu thật hoặc thẩm định khoa học độc lập. Checklist báo cáo đánh giá tính đầy đủ của mô tả, không tự chứng minh chất lượng thiết kế hay thực hiện.

> Cần bác sĩ kiểm chứng.
