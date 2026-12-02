# Ma trận 8 nguyên tắc của đề cương (K20), trục tổng 5 tiêu chí và sổ đọc từng đơn vị (K21)

Ngày: 22/11/2026. Công cụ: `tools/tam_nguyen_tac_de_cuong.py` (ma trận, trục tổng, K20) và `tools/so_doc_de_cuong.py`
(sổ đọc, K21). Cả hai nối vào `tools/kiem_de_cuong_nop_hoi_dong.py` bằng hook tối thiểu.

## 1. Vì sao

Bác sĩ chủ nhiệm (22/11/2026): «Đề cương nghiên cứu theo từng tiêu chuẩn và từng tiêu chuẩn trong từng cấu trúc đề cương
nghiên cứu phải Tính trung thực và minh bạch (Integrity), Tính khoa học (Scientific Validity), Tính đạo đức (Ethical
Conduct), Tính khách quan (Objectivity), Tính tái lập (Reproducibility), Tính hợp lệ và tin cậy (Validity &
Reliability), Tôn trọng đối tượng nghiên cứu, Kiểm soát chất lượng liên tục». Nguyên tắc tổng: «Mỗi quyết định trong
nghiên cứu phải dựa trên bằng chứng khoa học, được thực hiện một cách đạo đức, được kiểm chứng khách quan, và chỉ được
chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn xác định trước.» Thêm hai luật cùng ngày: trục tổng 5 tiêu
chí («Một đề cương nghiên cứu y khoa tốt phải trả lời được một câu hỏi có giá trị bằng phương pháp khoa học phù hợp, khả
thi về triển khai, tuân thủ đạo đức và tạo ra kết quả có thể kiểm chứng.») và đọc từng đơn vị trước khi giao («Đề cương
phải được đọc từng câu từng chữ trước khi hoàn thành đưa cho tôi»).

## 2. Tám nguyên tắc — định nghĩa vận hành và nguồn

Nguồn có PMID đã tra PubMed và kiểm rút bài bằng `tools/check_citation_retraction.py` ngày 22/11/2026 (8/8 sạch ở tầng
PubMed). Số đoạn Tuyên bố Helsinki 2024 đối chiếu trang chính thức WMA ngày 22/11/2026. Văn bản quy phạm ghi tên, phiên
bản, năm, không gán định danh.

| Khoá | Nguyên tắc | Định nghĩa vận hành | Nguồn |
|---|---|---|---|
| `trung_thuc` | Tính trung thực và minh bạch (Integrity) | Mọi khẳng định và con số có nguồn thật truy được; một thông số mang cùng giá trị ở mọi hồ sơ; khai kinh phí, xung đột lợi ích, đăng ký; không dẫn bài đã rút | Singapore Statement on Research Integrity 2010 (PMID 21390871); Tuyên bố Helsinki 2024 §22, §35, §36 (PMID 39425955); TOP 2025 (PMID 42557573) |
| `khoa_hoc` | Tính khoa học (Scientific Validity) | Câu hỏi dựa trên hiểu biết đầy đủ y văn và khoảng trống thật; thiết kế, cỡ mẫu, phân tích hợp mục tiêu; đủ mục chuẩn báo cáo theo thiết kế | Helsinki 2024 §21; CIOMS 2016 |
| `dao_duc` | Tính đạo đức (Ethical Conduct) | Chỉ tiến hành sau khi Hội đồng Đạo đức chấp thuận; nguy cơ–gánh nặng cân với lợi ích; nhóm dễ tổn thương được bảo vệ; kế hoạch an toàn tương xứng | Helsinki 2024 §16–18, §19–20, §23; CIOMS 2016; Thông tư 43/2024/TT-BYT; ICH E6(R3) |
| `khach_quan` | Tính khách quan (Objectivity) | Quyết định phân tích và kết cục định trước, khoá trước dữ liệu, không đổi; kiểm soát sai lệch có phân tích tương ứng; vai trò độc lập; không khái quát quá chứng cứ | ICH E9 và E9(R1); TOP 2025; Singapore Statement |
| `tai_lap` | Tính tái lập (Reproducibility) | Người khác làm lại được: từ điển biến, công thức phái sinh đã duyệt, đặc tả phân tích máy đọc, phần mềm và hạt giống, DMP, tham số cỡ mẫu, lượt tìm y văn | TOP 2015 (PMID 26113702); TOP 2025; ICH E6(R3); PRISMA-S (PMID 34285662) |
| `hop_le_tin_cay` | Tính hợp lệ và tin cậy (Validity & Reliability) | Biến định nghĩa và đo đúng khái niệm, ổn định; công cụ có đặc tính đo lường; biến khớp công cụ và từ điển | COSMIN taxonomy 2010 (PMID 20494804); COSMIN checklist 2010 (PMID 20169472) |
| `ton_trong` | Tôn trọng đối tượng nghiên cứu | Đồng thuận tự nguyện hoặc căn cứ miễn hợp pháp; quyền từ chối/rút lui không ảnh hưởng chăm sóc; khử định danh; bảo vệ dữ liệu cá nhân | Helsinki 2024 §24, §26; CIOMS 2016 Hướng dẫn 10, 12; Thông tư 43/2024/TT-BYT; Luật 91/2025/QH15 |
| `kiem_soat_cl` | Kiểm soát chất lượng liên tục | Chất lượng theo thiết kế: yếu tố trọng yếu chất lượng, kế hoạch giám sát, sổ rủi ro có CAPA và người chịu trách nhiệm, luật kiểm dữ liệu, rà lại định kỳ | ICH E6(R3) |

Nguồn của phép đo trích hồ sơ: Gilbert EH và cs. Ann Emerg Med 1996;27(3):305-8 (PMID 8599488) — độ tin cậy giữa người
trích hồ sơ.

## 3. Cách đọc ma trận

- **Hàng** = 18 phần đề cương theo khoá bền `skill_standards.DE_CUONG_SECTION_KEYS` (tiêu đề lấy qua
  `de_cuong_section`). Dòng văn bản được gán phần theo tiêu đề sâu nhất chứa nó (`phan_theo_dong`): khuôn 18 mục, khuôn
  BVQY175 và bản cũ đều nhận được; tiêu đề con của Đặt vấn đề/Tổng quan mang phần của chương (trừ «MỤC TIÊU»), tiêu đề
  con của chương Dự kiến kết quả mang phần của chương (trừ «Hạn chế»).
- **Cột** = 8 nguyên tắc.
- **Ô**: 🔴 có phép đo đỏ · 🟢 mọi phép đo áp dụng đều xanh · ⚪ không có phép đo, hoặc còn phép đo «chưa đo được» (kể
  cả khi phép đo khác xanh — không bao giờ báo xanh khi một phần chưa đo) · — không áp dụng theo điều kiện của hệ
  (`nhat_quan_xuyen_cong.thong_so_bat_buoc` cho phần Cỡ mẫu; `kiem_chuan_de_cuong_theo_muc._KHONG_NGUOI_THAM_GIA` và
  `kiem_de_cuong_nop_hoi_dong.KHONG_CAN_DONG_Y` cho cột Tôn trọng đối tượng).
- **Trạng thái từng loại phép đo**: luật K theo dòng (lỗi «dòng N» rơi vào phần chứa dòng N); mục K17 đạt/thiếu ⇒
  xanh/đỏ, «cảnh báo» và «chưa đo» ⇒ ⚪ (mục thiếu của chuẩn K17 còn chỉ cảnh báo vẫn đỏ trong ma trận — đó là mục chuẩn
  còn thiếu thật); trục nhất quán khớp ⇒ xanh, lệch cứng/lệch mềm ⇒ đỏ, cần xem/chưa đủ để so ⇒ ⚪, trục vắng ⇒ không áp
  dụng (trừ thông số bắt buộc theo thiết kế ⇒ ⚪); tiêu chí cổng chấm sống PASS ⇒ xanh, BLOCK ⇒ đỏ, REVIEW ⇒ ⚪, cổng
  chưa có checkpoint ⇒ ⚪ (khâu sau chưa tới không làm đỏ đề cương).
- **Lệnh**: `python3 tools/tam_nguyen_tac_de_cuong.py --study <mã> [--goc <thư mục chứa exports/>] [--json] [--ghi]`;
  mã thoát 0 không 🔴 không ⚪ · 1 có 🔴 · 2 chỉ còn ⚪ · 3 tham số sai.

## 4. K20 — chặn gì, báo gì

- Ô 🔴 do phép đo NGOÀI K1–K19 ⇒ lỗi K20, CHẶN. Lỗi của chính K1–K19 đã được luật đó báo tại chỗ, K20 không nhân đôi;
  hai trục nhất quán đo lại đúng điều của luật K (`tai_lieu_nop_co_mau` ≈ K5, `trich_dan_tong_quan` ≈ K6/K12) cũng
  không chặn lần hai (`NQ_TRUNG_K`).
- Ô ⚪ chỉ BÁO kèm số lượng, CHƯA chặn — chặn ⚪ khi phép đo chưa xây là làm đỏ giả.
- Cảnh báo in TRỤC TỔNG 5 tiêu chí đầu tiên.
- Chốt chống gọi vòng: trong lúc dựng ma trận, mọi lời gọi `kiem()` lồng bên trong trả K20 rỗng (`_DANG_TINH`).

## 5. Trục tổng 5 tiêu chí

| Tiêu chí | Thành phần trong ma trận (bộ lọc) | Chốt hệ ngoài ma trận |
|---|---|---|
| Câu hỏi có giá trị | NQ:tong_quan_khoang_trong; G0-AUTO-02/03/06; TN-TL-01; K10 ở Đặt vấn đề/Tổng quan; mục K17 của Đặt vấn đề/Tổng quan; HĐKH mục phiếu 1 | FINER «thú vị», «mới», «phù hợp» (G0); G0 chấm sống |
| Phương pháp khoa học phù hợp | mọi mục K17; mọi trục nhất quán; tiêu chí G1/G3/G4; sai lệch ↔ SAP, ma trận mục tiêu–biến, biến ↔ đề cương; HĐKH mục phiếu 2 | G3, G4 chấm sống |
| Khả thi về triển khai | K3 chương kế hoạch thực hiện; TN-QC-02/03/04/06 | FINER «khả thi»; G3.recruitment_feasibility_confirmed; G1-AUTO-05 (A13/A13b) |
| Tuân thủ đạo đức | mọi phép đo cột Đạo đức và Tôn trọng đối tượng; TN-TT-01, TN-KQ-04 | FINER «đạo đức»; G2 chấm sống |
| Kết quả kiểm chứng được | TN-KQ-01; NQ:ket_cuc_chinh, NQ:thoi_diem_ket_cuc; G4-AUTO-06/07/11; phép đo «Biến số × Hợp lệ–tin cậy»; mọi phép đo cột Tái lập | — |

FINER đọc nguyên văn G0: «ĐẠT» ⇒ xanh, «ĐẠT CÓ ĐIỀU KIỆN» ⇒ ⚪ (điều kiện còn mở), «KHÔNG ĐẠT/CHƯA ĐẠT» ⇒ đỏ. Cổng chấm
sống PASS/READY ⇒ xanh, BLOCKED ⇒ đỏ, còn lại ⇒ ⚪. Trục tổng chỉ báo; chặn vẫn theo ô.

«Cỡ mẫu so khung mẫu» chưa có phép đo số: hệ chưa lưu cỡ khung mẫu máy đọc (G3_checkpoint của hai đề tài thật không có
trường này); thành phần khả thi hiện dựa vào xác nhận khả năng tuyển G3 và FINER khả thi.

## 6. Phép đo mới (mã `TN-…`)

| Mã | Ô | Đỏ khi | ⚪ khi | Nguồn dữ kiện |
|---|---|---|---|---|
| TN-TON-01 | Đạo đức × Tôn trọng | phần đạo đức nói khác G2 về miễn đồng thuận; lấy đồng thuận mà không có bản thông tin/phiếu đồng ý | G2 chưa khai `icf_waiver_requested` | study_meta G2 + văn bản |
| TN-TON-02 | Đạo đức × Tôn trọng | lấy đồng thuận mà không nêu quyền từ chối/rút lui hoặc không nêu «không ảnh hưởng» | G2 chưa khai | văn bản phần đạo đức + phụ lục phiếu đồng ý |
| TN-TON-03 | Quản trị dữ liệu × Tôn trọng | `data_governance` thiếu một trong 4 lớp (khử định danh, truy cập, lưu trữ, sự cố) hoặc còn ô [CẦN…] | chưa có `data_governance` | study_meta |
| TN-TON-05 | Công cụ × Tôn trọng | phiếu có ô định danh trực tiếp mà không nêu tách riêng/giả danh hoá | không có phần công cụ | văn bản |
| TN-DD-01 | Đạo đức × Đạo đức | `benefit_risk_rationale` trống/[CẦN…] | G1 chưa có trường | study_meta G1 |
| TN-DD-02 | Đối tượng × Đạo đức | tiêu chuẩn chọn có nhóm dễ tổn thương mà phần đạo đức thiếu biện pháp đúng loại | không xác định được | văn bản |
| TN-TT-01 | Đạo đức × Trung thực | G2.coi thiếu tóm tắt hoặc đề cương không nêu xung đột lợi ích | G2 chưa có coi | study_meta + văn bản |
| TN-KQ-04 | Đạo đức × Khách quan | có xung đột cơ cấu mà quản lý không giao người độc lập | — | study_meta + văn bản |
| TN-TT-02 | Tiến độ × Trung thực | đề cương không nêu nguồn kinh phí hoặc nói khác G2 | G2 chưa khai `external_funding` | study_meta + văn bản |
| TN-KQ-01 | SAP × Khách quan | có dữ liệu mà SAP chưa khoá hoặc khoá sau dữ liệu | chưa có dữ liệu và SAP chưa khoá | study_meta, G4 chấm sống, G5 |
| TN-KQ-02 | Công cụ × Khách quan | trích hồ sơ không có trích lại độc lập kèm hệ số đồng thuận; tổng quan không có hai người độc lập | — (không áp dụng nếu không trích tay) | văn bản |
| TN-KQ-03 | Tiến độ × Khách quan | không bao giờ đỏ | chưa nêu người kiểm tra độc lập | study_meta G1 |
| TN-QC-01/02 | Thiết kế/Tiến độ × KSCL | thiết kế can thiệp mà CTQ/kế hoạch giám sát trống | thiết kế quan sát chưa khai | study_meta G1 |
| TN-QC-03/04 | Tiến độ × KSCL | sổ rủi ro đã dựng mà thiếu biện pháp/CAPA/người chịu trách nhiệm, hoặc xác suất/tác động trống/[CẦN…] | sổ chưa dựng | study_meta G1.risk_register |
| TN-QC-05 | Quản trị dữ liệu × KSCL | `_luat-dq.csv` trỏ biến không có trong bộ biến | chưa có tệp luật | `_luat-dq.csv`, bộ biến |
| TN-QC-06/07/08 | Công cụ/Đối tượng/SAP × KSCL | không bao giờ đỏ (phép đo có mặt) | đề cương chưa nêu chạy thử / nhật ký tuyển chọn / kiểm tra chéo phân tích | văn bản |
| TN-TL-01 | Tổng quan × Tái lập | `search_provenance` thiếu cơ sở dữ liệu, ngày tra hoặc truy vấn | chưa có G0_pubmed_raw.json | G0 |
| HDKH:1–4 | (xem bảng ánh xạ) | biên bản còn hiệu lực có nhận xét nghiêm trọng/cần sửa ở phần đó | không có biên bản có SHA trùng bản đề cương | `hoi_dong_khoa_hoc/BIEN_BAN_HDKH_*.json` |

### 6.1 Phép đo phủ ô trống — nhóm H đến K (25/11–01/12/2026)

Luật chung của nhóm:
- Chỉ ĐỎ khi văn bản hoặc hồ sơ vi phạm tường minh (nói ngược điều đã chốt, dẫn căn cứ sai, thu định danh mà không tách,
  khẳng định bị nguồn bác…). Vắng một cam kết ⇒ ⚪ «chưa chứng minh được», không đỏ (tiền lệ TN-DD-07): vắng không phải
  vi phạm, nhưng cũng không bao giờ được tính xanh.
- Ranh giới ĐỎ/⚪ — một định nghĩa cho MỌI phép đo (chốt 01/12/2026 sau CI #463):
  - ĐỎ (a): phép đo CHỈ RA ĐƯỢC một vị trí có thật (câu, dòng tiêu chí, ô bảng, trường từ điển) mà nội dung của nó sai —
    viện dẫn chuẩn ngoài không nguồn, tiêu chí chẩn đoán của người tham gia không neo đo, sai lệch có tên mà không có biện
    pháp, trường nhập tự do, phiên bản xung đột, thiết kế khác bản đã chốt, thu định danh người từ chối.
  - ĐỎ (b): bản nộp BỎ điều mà một bước ĐÃ KHOÁ cam kết — G0 (H1), G1 (câu hỏi, phiên bản, sai lệch đã chốt), G2 (đồng
    thuận, tài trợ, xung đột cơ cấu), thiết kế (chuẩn báo cáo), ma trận mục tiêu–biến (kết cục chính, cách đo), SAP (hệ số
    tin cậy thang đo).
  - ⚪ mọi trường hợp còn lại chỉ là «phép đo không tìm thấy»: chưa chứng minh được — không đỏ, KHÔNG BAO GIỜ xanh. Phép
    khớp từ ngữ trượt cách diễn đạt khác không phải bằng chứng vi phạm (CLAUDE.md §0.2: «không đo được» ≠ «có vấn đề»).
  - Chốt canh gác `tests/test_ma_tran_8nt_ranh_gioi_do_20261201.py`: chạy mọi phép đo trên đề cương TRUNG TÍNH (giữ tiêu
    đề, mỗi phần một câu «đang soạn») — phép đo nào đỏ phải có trong `DO_CO_CAN_CU` kèm căn cứ (a)/(b). Phép đo mới
    đỏ-khi-vắng làm chốt này đỏ.
- Phép đo không áp dụng cho thiết kế/đề tài trả «—» cho riêng nó. Ô mà mọi phép đo đều «—» vẫn là ⚪ «chưa có phép đo»
  (`goi_y_o_trang`) — không tự thành xanh, là việc hệ phải xây tiếp (§10).
- `nguon_k=True` khi lỗi đã có khâu K khác chặn tại chỗ — K20 chỉ chỉ ra ô, không chặn lần hai (ví dụ TN-DD-08 với thử
  nghiệm ngẫu nhiên: SPIRIT 2025 mục 28b của K17 đã chặn).
- Văn bản đưa vào phép đo đã bỏ dòng nhãn còn ô trống (`_bo_nhan_trong`: «Nhãn: …», «Nhãn: [CẦN …]», «Nhãn: [DỰ THẢO …]»)
  — nhãn của khung mẫu không được tính là đã viết nội dung. Dòng nhãn dẫn vào một danh sách (không có ký hiệu trống) được
  giữ.

| Mã | Ô (phần × nguyên tắc) | Nội dung đo |
|---|---|---|
| TN-DD-03 | Đạo đức nghiên cứu × Tính đạo đức | Mục tự đánh giá đạo đức (Phụ lục 11) của phần đã trả lời cho Hội đồng |
| TN-DD-04 | Câu hỏi nghiên cứu và giả thuyết × Tính đạo đức | Câu hỏi nghiên cứu đạt FINER «đạo đức» (G0) |
| TN-DD-05 | Cỡ mẫu × Tính đạo đức | Số người tham gia khai cho Hội đồng đúng cỡ mẫu G3 |
| TN-DD-06 | Tài liệu tham khảo Vancouver/NLM × Tính đạo đức | Căn cứ đạo đức hiện hành, đúng điều khoản |
| TN-DD-07 | Kế hoạch phổ biến kết quả/ứng dụng × Tính đạo đức | Cam kết công bố cả kết quả âm tính/không có ý nghĩa |
| TN-TON-08 | Tài liệu tham khảo Vancouver/NLM × Tôn trọng đối tượng nghiên cứu | Căn cứ bảo vệ dữ liệu cá nhân hiện hành, đúng điều |
| TN-TON-09 | Kế hoạch phân tích thống kê × Tôn trọng đối tượng nghiên cứu | Quy tắc công bố nhóm nhỏ đã cam kết có trong kế hoạch phân tích |
| TN-TON-10 | mọi phần văn bản × Tôn trọng đối tượng nghiên cứu | Văn bản không lộ định danh trực tiếp (SĐT, CCCD, email) — không in lại giá trị bắt được |
| TN-TON-11 | Biến số và kết cục × Tôn trọng đối tượng nghiên cứu | Bộ biến không thu định danh trực tiếp (tối thiểu hoá dữ liệu) |
| TN-KQ-06 | Tóm tắt × Tính khách quan | Tóm tắt không khái quát vượt chứng cứ |
| TN-KQ-07 | Mục tiêu × Tính khách quan | Mục tiêu viết trung tính, không định trước kết luận |
| TN-TL-02 | mọi phần có trích dẫn × Tính tái lập | Mỗi trích dẫn [n] có mục và định vị (PMID/DOI/URL) trong danh mục |
| TN-QC-09 | mọi phần × Kiểm soát chất lượng liên tục | Mọi đơn vị văn bản của phần đã đọc đúng băm hiện hành (sổ đọc K21) |
| TN-QC-10 | các phần có khâu trong sổ rủi ro × Kiểm soát chất lượng liên tục | Sổ rủi ro có rủi ro của khâu đó, kèm phòng ngừa, CAPA, người chịu trách nhiệm |
| TN-HL-01 | Mục tiêu × Tính hợp lệ và tin cậy | Mục tiêu được vận hành hoá bằng biến có thật, đúng kiểu |
| TN-HL-02 | Câu hỏi nghiên cứu và giả thuyết × Tính hợp lệ và tin cậy | Kết cục của câu hỏi được vận hành hoá (công cụ, câu hỏi, biến) |
| TN-HL-03 | Tóm tắt × Tính hợp lệ và tin cậy | Tóm tắt nêu đúng nguồn dữ liệu đo đã khai |
| TN-HL-04 | Đặt vấn đề × Tính hợp lệ và tin cậy | Đặt vấn đề nói đúng khái niệm sẽ đo, có nguồn |
| TN-HL-05 | Tổng quan tài liệu và khung lý thuyết × Tính hợp lệ và tin cậy | Tổng quan có cách đo khái niệm kết cục chính, có nguồn |
| TN-HL-06 | Thiết kế và bối cảnh × Tính hợp lệ và tin cậy | Thiết kế nêu đủ nguồn dữ liệu đo đã khai |
| TN-HL-07 | Đối tượng nghiên cứu × Tính hợp lệ và tin cậy | Tiêu chuẩn chọn/loại đo được (mã, tiêu chuẩn, ngưỡng) |
| TN-HL-08 | Quản trị dữ liệu và bảo mật × Tính hợp lệ và tin cậy | Biến kết cục ràng buộc miền giá trị khi nhập |
| TN-HL-09 | Dự kiến kết quả và khung bảng trống × Tính hợp lệ và tin cậy | Kết quả dự kiến báo chất lượng đo (dữ liệu thiếu, hệ số tin cậy thang đo) |
| TN-HL-10 | Sai lệch, hạn chế và kiểm soát × Tính hợp lệ và tin cậy | Sai lệch đo lường được nhận diện và kiểm soát |
| TN-HL-11 | Đạo đức nghiên cứu × Tính hợp lệ và tin cậy | Hồ sơ đạo đức mô tả đúng cách đo đã khai |
| TN-HL-12 | Kế hoạch phổ biến kết quả/ứng dụng × Tính hợp lệ và tin cậy | Kết cục chính đăng ký công khai đúng biến và cách đo |
| TN-HL-13 | Tiến độ và nguồn lực × Tính hợp lệ và tin cậy | Tiến độ có bước thử công cụ/tập huấn trước thu thập |
| TN-HL-14 | Tài liệu tham khảo Vancouver/NLM × Tính hợp lệ và tin cậy | Nguồn kiểm định công cụ/định nghĩa đo có trong danh mục, tra lại được |
| TN-KH-01 | Kế hoạch phổ biến kết quả/ứng dụng × Tính khoa học | Kết quả sẽ báo cáo theo đúng chuẩn báo cáo của đề tài |
| TN-KH-02 | Tóm tắt × Tính khoa học | Tóm tắt nêu đúng thiết kế đã chốt |
| TN-KH-03 | Đạo đức nghiên cứu × Tính khoa học | Giá trị khoa học/xã hội biện minh cho gánh nặng của người tham gia |
| TN-TL-03 | Tóm tắt × Tính tái lập | Đề cương mang định danh phiên bản khớp bản đã chốt |
| TN-TL-04 | Đối tượng nghiên cứu × Tính tái lập | Đủ yếu tố để chọn lại đúng quần thể |
| TN-TL-05 | Sai lệch, hạn chế và kiểm soát × Tính tái lập | Mọi biện pháp kiểm soát sai lệch đã chốt được mô tả trong đề cương |
| TN-TL-06 | Đạo đức nghiên cứu × Tính tái lập | Quy trình đạo đức đủ để làm lại: hội đồng, đồng thuận/căn cứ miễn, mẫu phiếu |
| TN-TL-07 | Kế hoạch phổ biến kết quả/ứng dụng × Tính tái lập | Khai cách tiếp cận mã phân tích và dữ liệu |
| TN-TL-08 | Tiến độ và nguồn lực × Tính tái lập | Tiến độ có các mốc định thời |
| TN-TL-09 | Câu hỏi nghiên cứu và giả thuyết × Tính tái lập | Giả thuyết kiểm định nêu tường minh (H0/H1) hoặc nêu rõ không kiểm định |
| TN-TT-03 | Quản trị dữ liệu và bảo mật × Tính trung thực và minh bạch | Mọi thay đổi dữ liệu để lại vết (nhật ký thay đổi/truy vấn) |
| TN-TT-04 | Câu hỏi nghiên cứu và giả thuyết × Tính trung thực và minh bạch | Câu hỏi nghiên cứu trình Hội đồng là câu đã chốt |
| TN-TT-05 | Biến số và kết cục × Tính trung thực và minh bạch | Định nghĩa biến viện dẫn chuẩn ngoài có nguồn |
| TN-KQ-08 | Quản trị dữ liệu và bảo mật × Tính khách quan | Làm sạch theo luật định trước, khoá dữ liệu trước khi phân tích |
| TN-KQ-09 | Kế hoạch phổ biến kết quả/ứng dụng × Tính khách quan | Cam kết nêu và giải thích mọi khác biệt so với kế hoạch đã khoá |
| TN-KQ-10 | Tài liệu tham khảo Vancouver/NLM × Tính khách quan | Khẳng định không vượt điều nguồn trích dẫn nói |
| TN-TL-10 | Dự kiến kết quả và khung bảng trống × Tính tái lập | Bảng/hình dự kiến có ghi chú phương pháp |
| TN-TT-06 | Sai lệch, hạn chế và kiểm soát × Tính trung thực và minh bạch | Nêu chiều tác động của sai lệch |
| TN-KQ-11 | Đối tượng nghiên cứu × Tính khách quan | Đưa đối tượng vào mẫu không theo lựa chọn của người thu thập |
| TN-DD-08 | Kế hoạch phân tích thống kê × Tính đạo đức | Phân tích giữa kỳ/quy tắc dừng vì an toàn (thiết kế can thiệp) |
| TN-DD-09 | Sai lệch, hạn chế và kiểm soát × Tính đạo đức | Thông tin người từ chối/bị loại chỉ tối thiểu, không định danh |
| TN-TON-12 | Tiến độ và nguồn lực × Tôn trọng đối tượng nghiên cứu | Không tiếp cận người tham gia/hồ sơ của họ trước khi được phê duyệt |
| TN-KQ-12 | Công cụ thu thập dữ liệu × Tính khách quan | Thu thập/đo chuẩn hoá, không phụ thuộc người thu thập |
| TN-DD-10 | Kế hoạch phân tích thống kê × Tính đạo đức | Phân tích và dùng dữ liệu trong phạm vi Hội đồng Đạo đức chấp thuận |
| TN-TT-07 | Biến số và kết cục × Tính trung thực và minh bạch | Mỗi biến khai nguồn dữ liệu |

Quyết định thiết kế của đợt 2b (01/12/2026):
- TN-TL-09: loại giả thuyết đọc từ G3 `hypothesis_type` (study_meta, dự phòng `G3_checkpoint.json`). Có cả H0 và H1 ⇒ xanh.
  Câu «không kiểm định giả thuyết» chỉ xanh khi không có H1 hoặc loại giả thuyết là mô tả; có H1 kiểm định mà lại ghi
  «không kiểm định» ⇒ ⚪; có H1 mà thiếu H0 ⇒ đỏ.
- TN-TT-05: «theo trên/dưới/mục…» là dẫn chiếu nội bộ, không tính là viện dẫn chuẩn ngoài. Tên chuẩn trần (KDIGO, ADA,
  WHO, ESC, JNC, AHA) chỉ coi là có nguồn khi cả đề cương dùng đúng MỘT phiên bản của chuẩn đó; dùng hai phiên bản thì mỗi
  chỗ phải ghi năm (BTM: «KDIGO 2024» cho phân nhóm eGFR/albumin niệu, «KDIGO 2022» cho chỉ định thuốc).
- TN-KH-03: «lợi ích … cho bệnh viện/khoa» không tính là giá trị xã hội — chỉ «xã hội, cộng đồng, người bệnh sau/khác».
- TN-TL-06: tiêu đề phụ lục phiếu đồng ý so khớp chữ HOA; cụm «phiếu đồng ý tham gia» trong văn xuôi không thay được phụ lục.
- Sửa sau CI #463 (23 làn giả lập đỏ — phép đo trái ranh giới đỏ/⚪ ở trên; đọc đúng câu bị bắt trong hồ sơ cuối làn
  trước khi phán):
  - Vắng ⇒ ⚪ (trước trả đỏ): TN-HL-04/05 (không thấy mệnh đề kèm trích dẫn), TN-HL-09 (khung dữ liệu thiếu — hệ số tin cậy
    SAP đã định vẫn đỏ), TN-HL-10 (chưa nhận diện sai lệch đo lường nào), TN-HL-12 (mục 19 chưa có cách đo — kết cục KHÁC
    vẫn đỏ), TN-HL-13, TN-HL-14 (bộ câu hỏi chưa dẫn nguồn), TN-TL-03 (chưa có phiên bản khi G1 chưa chốt; G1 đã chốt mà bỏ
    ⇒ đỏ), TN-TL-04.
  - Khớp nhầm câu không vi phạm: TN-HL-02 «Thời gian đến gãy xương đầu tiên» ↔ «nguy cơ tức thời gãy xương» — gỡ khung đo
    dùng CHUNG `g7_quality_gate._co_nhac` (một nguồn sự thật); TN-HL-07 tổng quan (tiêu chuẩn chọn NGHIÊN CỨU, PRISMA 2020
    mục 5 ⇒ ⚪ kèm lý do) và dòng tiêu chí của cơ sở/cụm («Phòng khám … có bác sĩ quản lý tăng huyết áp»); TN-HL-14 mệnh
    đề mang PMID/DOI hoặc tên–năm tại chỗ («… ACC/AHA 2017 (Whelton 2018, PMID 29133356)») không phải «không dẫn nguồn» ⇒
    ⚪ «chưa thành mục đánh số»; TN-TT-05 «theo định nghĩa của từng thử nghiệm», «theo hướng dẫn tại phòng khám» là dẫn
    chiếu không phải chuẩn ngoài; TN-DD-09 «ghi số người từ chối và lý do» là đếm tổng hợp ⇒ xanh, chỉ đỏ khi thu định
    danh tường minh (họ tên, điện thoại, địa chỉ, mã bệnh nhân, CCCD, ngày sinh…).
  - Sửa tại nguồn fixture: kịch bản suy tim ghi «tiêu chuẩn ESC» không phiên bản (đỏ ĐÚNG) ⇒ «ESC 2021».
- TN-KQ-10: đọc sổ `SO_KIEM_NOI_DUNG_TRICH_DAN_<mã>.json` (gitignore — chỉ có ở cây chính, worktree luôn thấy 0 cặp đã
  phán). Có cặp «không ủng hộ / ủng hộ một phần» ⇒ đỏ; còn cặp chưa đọc ⇒ ⚪.
- Bộ sinh đề cương đổi theo: cắt ngang có H1 phân tích (không mô tả) không còn ghi «không kiểm định»; làm sạch số liệu cam
  kết nhật ký truy vấn kèm trạng thái và mã băm nhật ký trong báo cáo làm sạch/hồ sơ khoá; phổ biến khai nơi lưu mã phân
  tích; đạo đức nêu giá trị khoa học–xã hội từ khoảng trống bằng chứng G1.

Quyết định thiết kế của đợt 2c (01/12/2026) — ô chỉ có phép đo «—» trên hai đề tài thật về 0:
- TN-KQ-12 (Công cụ × Khách quan) áp dụng cho MỌI cách thu thập, thay cho TN-KQ-02 chỉ đo trích xuất thủ công: xanh khi
  đề cương nêu ít nhất một biện pháp chuẩn hoá (tập huấn, kịch bản/quy trình/hướng dẫn chuẩn, SOP, tự điền, hiệu chuẩn,
  trích thử, làm mù người đánh giá); không nêu ⇒ ⚪. Căn cứ: SPIRIT 2025 mục 18a; STROBE 2007 mục 8; Gilbert 1996
  (PMID 8599488) cho trích xuất hồ sơ.
- TN-DD-10 (SAP × Đạo đức) cho thiết kế quan sát: xanh khi có một câu đủ ba ý — phạm vi chung (mọi sửa đổi đề cương/kế
  hoạch phân tích, phân tích ngoài mục tiêu) + Hội đồng Đạo đức + «chấp thuận/phê duyệt». «Báo Hội đồng» không đủ: thông
  báo không phải chấp thuận (Helsinki 2024 §23; CIOMS 2016 HD 12; ICH E6(R3); TT43/2024). Không có người tham gia ⇒ «—».
- TN-TT-07 (Biến số × Trung thực): đọc bảng biến của phần biến số; mỗi biến phải có ô nguồn dữ liệu (cột «nguồn …» hoặc
  «phương pháp/cách/công cụ thu thập»). Thiếu nguồn, không có cột nguồn, không có bảng biến ⇒ ⚪ (SPIRIT 2025 mục 25a; STROBE
  mục 8; RECORD 7.1).
- TN-DD-09 mở rộng sang người/hồ sơ BỊ LOẠI (không chỉ người từ chối): đếm theo lý do ở dạng tổng hợp, không định danh ⇒
  xanh; ghi chép kèm mã người bệnh ⇒ ⚪ (STROBE mục 13; RECORD 13.1).
- TN-KQ-02 nhận cả cách viết «trích hồ sơ/bệnh án» không có chữ «xuất» — trước đây BTM (trích bệnh án thủ công có trích
  lại độc lập và kappa) bị đo «—» nhầm; nay xanh.
- Bộ sinh đề cương: thêm câu phạm vi phân tích sau dòng «Sửa đổi đề cương» (mục 6.5) và dòng đếm người/hồ sơ bị loại theo
  lý do trong sơ đồ chọn (mỗi câu chỉ chèn khi đề cương chưa có câu đạt — chung MỘT luật đo với ma trận). Tổng quan–gộp
  không chèn. Đề cương C1a và BTM thêm đoạn «Phạm vi phân tích» trước mục 2.7; câu biến số của BTM đổi «báo Hội đồng»
  thành «trình Hội đồng Đạo đức chấp thuận trước khi áp dụng».
- Đo ma trận PHẢI chạy ngoài pytest: nạp pytest (kể cả gián tiếp qua mô-đun phép thử) làm bộ khoá ký từ chối khoá thật
  (`KhoaThatKhiKiemThuError`, đúng thiết kế an toàn) ⇒ cổng G4 không chấm sống được ⇒ 2 ô SAP (Trung thực, Hợp lệ) ⚪ giả.

## 7. Sổ đọc từng đơn vị (K21)

- Đơn vị: câu (tách câu tiếng Việt, không cắt ở số thập phân, viết tắt, chữ cái đầu tên, số thứ tự lựa chọn, số hiệu
  mục), tiêu đề, hàng bảng (băm gồm tên bảng + hàng tiêu đề cột + hàng), hình (băm gồm chú thích, đường dẫn, băm tệp
  ảnh, băm tệp dữ liệu vẽ cùng tên nếu có), công thức, mục tài liệu tham khảo (`tltk:<số>`).
- Mã ổn định: loại + mục + thứ tự; mã băm nội dung 16 hex. Bản ghi `dat` mang băm khác băm hiện hành ⇒ chưa đọc.
- K21: có `G10_checkpoint.json` và G10 chấm sống READY/PASS mà phủ < 100% hoặc còn đơn vị «sua» ⇒ CHẶN; chưa trình ⇒
  chỉ báo tỷ lệ phủ.
- Lệnh: `so_doc_de_cuong.py tach|trang-thai|ghi --study <mã> [--goc …] [--tu <json>]`; sổ
  `SO_DOC_DE_CUONG_<mã>.json`.

## 8. Bảng ánh xạ phép đo → ô (sinh từ `bang_anh_xa()`)

| Phép đo | Nguồn | Phần | Nguyên tắc | Lý do |
|---|---|---|---|---|
| K10 | Số liệu kiểu kết quả có trích dẫn trong cùng mệnh đề | Đặt vấn đề | Tính trung thực và minh bạch | con số không nguồn là khẳng định không truy được (Singapore: trung thực; bác sĩ 20/11/2026) |
| K10 | Số liệu kiểu kết quả có trích dẫn trong cùng mệnh đề | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | con số không nguồn là khẳng định không truy được (Singapore: trung thực; bác sĩ 20/11/2026) |
| K10 | Số liệu kiểu kết quả có trích dẫn trong cùng mệnh đề | Dự kiến kết quả và khung bảng trống | Tính trung thực và minh bạch | con số không nguồn là khẳng định không truy được (Singapore: trung thực; bác sĩ 20/11/2026) |
| K12 | Mỗi tài liệu tham khảo đỡ một câu cụ thể, không trích gộp | Đặt vấn đề | Tính trung thực và minh bạch | trích gộp/không trích làm mất truy nguyên từng khẳng định |
| K12 | Mỗi tài liệu tham khảo đỡ một câu cụ thể, không trích gộp | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | trích gộp/không trích làm mất truy nguyên từng khẳng định |
| K12 | Mỗi tài liệu tham khảo đỡ một câu cụ thể, không trích gộp | Dự kiến kết quả và khung bảng trống | Tính trung thực và minh bạch | trích gộp/không trích làm mất truy nguyên từng khẳng định |
| K12 | Mỗi tài liệu tham khảo đỡ một câu cụ thể, không trích gộp | Tài liệu tham khảo Vancouver/NLM | Tính trung thực và minh bạch | trích gộp/không trích làm mất truy nguyên từng khẳng định |
| K15 | Khẳng định khái quát/định lượng mơ hồ có trích dẫn | Đặt vấn đề | Tính khách quan | «đa số», «đã được chứng minh» không nguồn là khái quát vượt chứng cứ |
| K15 | Khẳng định khái quát/định lượng mơ hồ có trích dẫn | Tổng quan tài liệu và khung lý thuyết | Tính khách quan | «đa số», «đã được chứng minh» không nguồn là khái quát vượt chứng cứ |
| K15 | Khẳng định khái quát/định lượng mơ hồ có trích dẫn | Dự kiến kết quả và khung bảng trống | Tính khách quan | «đa số», «đã được chứng minh» không nguồn là khái quát vượt chứng cứ |
| K16 | Câu nêu đã tra nguồn khớp nhật ký PRISMA-S | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | khai đã tra một nguồn mà nhật ký không ghi là khai sai quá trình tìm |
| K3 | Có chương «đặt vấn đề» | Đặt vấn đề | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «mục tiêu nghiên cứu» | Mục tiêu | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «tổng quan tài liệu» | Tổng quan tài liệu và khung lý thuyết | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «đối tượng và phương pháp» | Thiết kế và bối cảnh | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «đạo đức nghiên cứu» | Đạo đức nghiên cứu | Tính đạo đức | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «dự kiến kết quả» | Dự kiến kết quả và khung bảng trống | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «kế hoạch thực hiện» | Tiến độ và nguồn lực | Tính khoa học | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «tài liệu tham khảo» | Tài liệu tham khảo Vancouver/NLM | Tính trung thực và minh bạch | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «phụ lục bản thông tin/phiếu đồng ý» | Đạo đức nghiên cứu | Tôn trọng đối tượng nghiên cứu | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K3 | Có chương «phụ lục công cụ thu thập» | Công cụ và quy trình thu thập | Tính tái lập | thiếu chương thì Hội đồng không thẩm định được nội dung đó |
| K5 | Cỡ mẫu, hiệu ứng thiết kế đã chốt ở G3 có trong đề cương | Cỡ mẫu | Tính trung thực và minh bạch | con số trình Hội đồng phải là con số đã tính và chốt |
| K6 | Mọi PMID nằm trong biên nhận rút bài A12 sạch | Tài liệu tham khảo Vancouver/NLM | Tính trung thực và minh bạch | không dẫn bài đã rút |
| K9 | Biểu bảng dự kiến đúng chuẩn, mỗi mục tiêu có bảng/biểu, ước lượng kèm KTC 95% | Dự kiến kết quả và khung bảng trống | Tính khoa học | kết quả dự kiến phải trả lời từng mục tiêu bằng ước lượng có độ chính xác |
| K13 | Tài liệu có PMID đúng Vancouver/NLM theo biên nhận A12 | Tài liệu tham khảo Vancouver/NLM | Tính tái lập | trích dẫn đúng định danh để người đọc tìm lại được nguồn |
| K17 (mục có phần «bia») | mục chuẩn theo thiết kế | Tóm tắt | Tính trung thực và minh bạch | thông tin nhận diện đề tài, đăng ký, nhà tài trợ |
| K17 (mục có phần «dau») | mục chuẩn theo thiết kế | Tóm tắt | Tính trung thực và minh bạch | tên đề tài nêu đúng thiết kế |
| K17 (mục có phần «tom_tat») | mục chuẩn theo thiết kế | Tóm tắt | Tính trung thực và minh bạch | tóm tắt nêu đúng thiết kế và nội dung |
| K17 (mục có phần «dat_van_de») | mục chuẩn theo thiết kế | Đặt vấn đề | Tính khoa học | lý do khoa học của đề tài |
| K17 (mục có phần «tong_quan») | mục chuẩn theo thiết kế | Tổng quan tài liệu và khung lý thuyết | Tính khoa học | nền y văn và khoảng trống |
| K17 (mục có phần «cau_hoi») | mục chuẩn theo thiết kế | Câu hỏi nghiên cứu và giả thuyết | Tính khoa học | câu hỏi/giả thuyết định trước |
| K17 (mục có phần «muc_tieu») | mục chuẩn theo thiết kế | Mục tiêu | Tính khoa học | mục tiêu cụ thể đo được |
| K17 (mục có phần «thiet_ke») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính khoa học | thiết kế hợp câu hỏi |
| K17 (mục có phần «dia_diem») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính tái lập | bối cảnh, thời gian đủ để làm lại |
| K17 (mục có phần «ngau_nhien») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính khách quan | ngẫu nhiên hoá/giấu phân bổ/làm mù chống sai lệch |
| K17 (mục có phần «can_thiep») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính tái lập | can thiệp mô tả đủ để lặp lại |
| K17 (mục có phần «tiep_can») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính khoa học | cách tiếp cận định tính hợp câu hỏi |
| K17 (mục có phần «nhom_nc») | mục chuẩn theo thiết kế | Thiết kế và bối cảnh | Tính khách quan | phản tư/vai trò người thu thập định tính |
| K17 (mục có phần «doi_tuong») | mục chuẩn theo thiết kế | Đối tượng nghiên cứu | Tính khoa học | tiêu chuẩn chọn/loại định nghĩa đúng quần thể |
| K17 (mục có phần «chon_mau») | mục chuẩn theo thiết kế | Đối tượng nghiên cứu | Tính khách quan | quy trình chọn mẫu chống sai lệch chọn |
| K17 (mục có phần «chon_nc») | mục chuẩn theo thiết kế | Đối tượng nghiên cứu | Tính khách quan | quy trình chọn nghiên cứu chống sai lệch chọn |
| K17 (mục có phần «trinh_bay_ca») | mục chuẩn theo thiết kế | Đối tượng nghiên cứu | Tính khoa học | mô tả ca đủ thông tin lâm sàng |
| K17 (mục có phần «co_mau») | mục chuẩn theo thiết kế | Cỡ mẫu | Tính khoa học | cỡ mẫu có cơ sở |
| K17 (mục có phần «bien_so») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính hợp lệ và tin cậy | biến định nghĩa và đo đúng khái niệm |
| K17 (mục có phần «phoi_nhiem») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính hợp lệ và tin cậy | phơi nhiễm định nghĩa và đo đúng |
| K17 (mục có phần «du_bao») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính hợp lệ và tin cậy | biến dự báo/kết cục dự báo định nghĩa đúng |
| K17 (mục có phần «xet_nghiem») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính hợp lệ và tin cậy | xét nghiệm và chuẩn tham chiếu đo đúng |
| K17 (mục có phần «bang_bien») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính tái lập | bảng biến/mã hoá đủ để nhập và phân tích lại |
| K17 (mục có phần «danh_muc_ma») | mục chuẩn theo thiết kế | Biến số và kết cục | Tính tái lập | danh mục mã đủ để làm lại |
| K17 (mục có phần «cong_cu») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính hợp lệ và tin cậy | công cụ đo có đặc tính đo lường |
| K17 (mục có phần «phieu») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính tái lập | phiếu thu thập đính kèm để lặp lại |
| K17 (mục có phần «quy_trinh») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính tái lập | quy trình thu thập mô tả đủ |
| K17 (mục có phần «trich_xuat») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính tái lập | quy trình trích xuất mô tả đủ |
| K17 (mục có phần «tim_kiem») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính tái lập | chiến lược tìm tái lập được |
| K17 (mục có phần «phu_luc_tim») | mục chuẩn theo thiết kế | Công cụ và quy trình thu thập | Tính tái lập | chuỗi tìm đầy đủ trong phụ lục |
| K17 (mục có phần «quan_ly_dl») | mục chuẩn theo thiết kế | Quản trị dữ liệu và bảo mật | Tính tái lập | quản lý dữ liệu đủ để truy vết |
| K17 (mục có phần «phan_tich») | mục chuẩn theo thiết kế | Kế hoạch phân tích thống kê | Tính khoa học | phương pháp phân tích hợp mục tiêu |
| K17 (mục có phần «tong_hop») | mục chuẩn theo thiết kế | Kế hoạch phân tích thống kê | Tính khoa học | phương pháp tổng hợp hợp câu hỏi |
| K17 (mục có phần «kinh_te») | mục chuẩn theo thiết kế | Kế hoạch phân tích thống kê | Tính khoa học | phương pháp đánh giá kinh tế |
| K17 (mục có phần «du_kien_kq») | mục chuẩn theo thiết kế | Dự kiến kết quả và khung bảng trống | Tính khoa học | kết quả dự kiến theo mục tiêu |
| K17 (mục có phần «ban_luan») | mục chuẩn theo thiết kế | Dự kiến kết quả và khung bảng trống | Tính khách quan | bàn luận không vượt chứng cứ |
| K17 (mục có phần «sai_so») | mục chuẩn theo thiết kế | Sai lệch, hạn chế và kiểm soát | Tính khách quan | nhận diện và khống chế sai lệch |
| K17 (mục có phần «nguy_co») | mục chuẩn theo thiết kế | Sai lệch, hạn chế và kiểm soát | Tính khách quan | đánh giá nguy cơ sai lệch |
| K17 (mục có phần «han_che») | mục chuẩn theo thiết kế | Sai lệch, hạn chế và kiểm soát | Tính trung thực và minh bạch | nêu thẳng hạn chế |
| K17 (mục có phần «dao_duc») | mục chuẩn theo thiết kế | Đạo đức nghiên cứu | Tính đạo đức | chấp thuận và nội dung đạo đức |
| K17 (mục có phần «giam_sat») | mục chuẩn theo thiết kế | Đạo đức nghiên cứu | Kiểm soát chất lượng liên tục | giám sát an toàn/biến cố |
| K17 (mục có phần «pho_bien») | mục chuẩn theo thiết kế | Kế hoạch phổ biến kết quả/ứng dụng | Tính trung thực và minh bạch | đăng ký và phổ biến minh bạch |
| K17 (mục có phần «kinh_phi») | mục chuẩn theo thiết kế | Tiến độ và nguồn lực | Tính trung thực và minh bạch | khai nguồn kinh phí |
| K17 (mục có phần «nhan_luc») | mục chuẩn theo thiết kế | Tiến độ và nguồn lực | Kiểm soát chất lượng liên tục | phân công trách nhiệm thực hiện |
| K17 (mục có phần «tien_do») | mục chuẩn theo thiết kế | Tiến độ và nguồn lực | Kiểm soát chất lượng liên tục | tiến độ theo mốc |
| K17 (ghi đè theo chủ đề) | chủ đề khớp /consent|đồng (ý|thuận)|privacy|confidential|riêng …/ | (phần của mục) | Tôn trọng đối tượng nghiên cứu | đồng thuận/riêng tư của người tham gia |
| K17 (ghi đè theo chủ đề) | chủ đề khớp /conflict|competing|xung đột lợi ích|fund|tài trợ|k…/ | (phần của mục) | Tính trung thực và minh bạch | khai kinh phí/xung đột lợi ích/đăng ký |
| NQ:co_mau | nhat_quan_xuyen_cong | Cỡ mẫu | Tính trung thực và minh bạch | cỡ mẫu cùng một giá trị ở G3, đăng ký, SAP |
| NQ:alpha | nhat_quan_xuyen_cong | Cỡ mẫu | Tính trung thực và minh bạch | alpha cùng giá trị ở G3 và SAP |
| NQ:power | nhat_quan_xuyen_cong | Cỡ mẫu | Tính trung thực và minh bạch | lực mẫu cùng giá trị ở G3 và SAP |
| NQ:sai_so_d | nhat_quan_xuyen_cong | Cỡ mẫu | Tính trung thực và minh bạch | sai số cho phép cùng giá trị ở G3 và SAP |
| NQ:co_mau_tinh_lai | nhat_quan_xuyen_cong | Cỡ mẫu | Tính tái lập | tính lại từ tham số đã ghim ra đúng cỡ mẫu |
| NQ:co_mau_cho_ket_cuc | nhat_quan_xuyen_cong | Cỡ mẫu | Tính khoa học | cỡ mẫu được tính cho kết cục chính |
| NQ:tai_lieu_nop_co_mau | nhat_quan_xuyen_cong | Cỡ mẫu | Tính trung thực và minh bạch | mọi tài liệu nộp ghi đúng cỡ mẫu |
| NQ:chon_mau_co_mau | nhat_quan_xuyen_cong | Đối tượng nghiên cứu | Tính khoa học | chọn mẫu cụm khớp hiệu ứng thiết kế của cỡ mẫu |
| NQ:ky_thuat_chon_mau | nhat_quan_xuyen_cong | Đối tượng nghiên cứu | Tính trung thực và minh bạch | kỹ thuật chọn mẫu mô tả giống nhau ở mọi hồ sơ |
| NQ:thiet_ke | nhat_quan_xuyen_cong | Thiết kế và bối cảnh | Tính trung thực và minh bạch | mã thiết kế cùng giá trị ở mọi cổng và đăng ký |
| NQ:mo_ta_thiet_ke | nhat_quan_xuyen_cong | Thiết kế và bối cảnh | Tính trung thực và minh bạch | thiết kế, tuyển mẫu, phiên bản SAP mô tả nhất quán |
| NQ:chuan_bao_cao | nhat_quan_xuyen_cong | Thiết kế và bối cảnh | Tính tái lập | cùng bộ chuẩn báo cáo ở mọi hồ sơ |
| NQ:quan_the | nhat_quan_xuyen_cong | Đối tượng nghiên cứu | Tính trung thực và minh bạch | quần thể diễn đạt nhất quán giữa các cổng |
| NQ:ket_cuc_chinh | nhat_quan_xuyen_cong | Biến số và kết cục | Tính khách quan | kết cục chính không đổi giữa các cổng (chống đổi kết cục) |
| NQ:thoi_diem_ket_cuc | nhat_quan_xuyen_cong | Biến số và kết cục | Tính khách quan | thời điểm đo kết cục chính không đổi |
| NQ:loai_gia_thuyet | nhat_quan_xuyen_cong | Câu hỏi nghiên cứu và giả thuyết | Tính khách quan | loại giả thuyết định trước, cùng ở G0, G3, SAP |
| NQ:cau_hoi_gia_thuyet | nhat_quan_xuyen_cong | Câu hỏi nghiên cứu và giả thuyết | Tính khoa học | câu hỏi/giả thuyết phủ mục tiêu |
| NQ:muc_tieu_phan_tich | nhat_quan_xuyen_cong | Kế hoạch phân tích thống kê | Tính khoa học | mỗi mục tiêu có phân tích trong SAP |
| NQ:muc_tieu_ho_so_g2 | nhat_quan_xuyen_cong | Mục tiêu | Tính trung thực và minh bạch | mục tiêu trình Hội đồng Đạo đức giống mục tiêu đã chốt |
| NQ:tong_quan_khoang_trong | nhat_quan_xuyen_cong | Tổng quan tài liệu và khung lý thuyết | Tính khoa học | có khoảng trống nghiên cứu |
| NQ:trich_dan_tong_quan | nhat_quan_xuyen_cong | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | danh mục tài liệu khớp trích dẫn trong thân |
| NQ:ten_de_tai | nhat_quan_xuyen_cong | Tóm tắt | Tính trung thực và minh bạch | tên đề tài giống nhau ở mọi nơi |
| NQ:cong_cu_tu_dien | nhat_quan_xuyen_cong | Công cụ và quy trình thu thập | Tính hợp lệ và tin cậy | mã đáp án của phiếu khớp từ điển nhập liệu |
| NQ:cong_cu_do_luong | nhat_quan_xuyen_cong | Công cụ và quy trình thu thập | Tính hợp lệ và tin cậy | đặc tính đo lường của công cụ truy nguyên được |
| NQ:quy_trinh_du_lieu | nhat_quan_xuyen_cong | Quản trị dữ liệu và bảo mật | Kiểm soát chất lượng liên tục | quyết định quy trình dữ liệu không mâu thuẫn |
| NQ:de_cuong_nop | nhat_quan_xuyen_cong | Tóm tắt | Tính trung thực và minh bạch | phiên bản, kế hoạch phân tích, phiếu đồng ý, kinh phí khớp hồ sơ |
| NQ:dac_ta_cho_bo_bien | nhat_quan_xuyen_cong | Kế hoạch phân tích thống kê | Tính tái lập | đặc tả phân tích dùng đúng bộ biến |
| NQ:dac_ta_phan_tich | nhat_quan_xuyen_cong | Kế hoạch phân tích thống kê | Tính tái lập | đặc tả phân tích máy đọc chạy được |
| G0-AUTO-02 | tiêu chí cổng (chấm sống) | Đặt vấn đề | Tính trung thực và minh bạch | nền bằng chứng là PMID thật từ PubMed |
| G0-AUTO-03 | tiêu chí cổng (chấm sống) | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | số kết quả tìm dùng để kết luận khoảng trống là số thật |
| G0-AUTO-06 | tiêu chí cổng (chấm sống) | Tổng quan tài liệu và khung lý thuyết | Tính khoa học | đã tra sổ đăng ký thử nghiệm trước khi khẳng định tính mới |
| G1-AUTO-02d | tiêu chí cổng (chấm sống) | Thiết kế và bối cảnh | Tính khoa học | thiết kế hợp loại câu hỏi đã chốt |
| G1-AUTO-02b | tiêu chí cổng (chấm sống) | Thiết kế và bối cảnh | Kiểm soát chất lượng liên tục | ICH E6(R3) Annex 2: phù hợp mục đích và giám sát |
| G1-AUTO-03 | tiêu chí cổng (chấm sống) | Thiết kế và bối cảnh | Tính khoa học | chuẩn báo cáo khớp thiết kế |
| G1-AUTO-03b | tiêu chí cổng (chấm sống) | Thiết kế và bối cảnh | Tính khoa học | chuẩn đề cương khớp thiết kế |
| G1-AUTO-04b | tiêu chí cổng (chấm sống) | Sai lệch, hạn chế và kiểm soát | Tính khách quan | so sánh phương án và kiểm soát đủ nhóm sai lệch |
| G1-AUTO-06 | tiêu chí cổng (chấm sống) | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | bằng chứng trong sổ chứng cứ có PMID/DOI |
| G2-AUTO-01 | tiêu chí cổng (chấm sống) | Đạo đức nghiên cứu | Tính trung thực và minh bạch | hồ sơ không tự gán số phê duyệt, không PII, không tự xưng đã khoá |
| G2-AUTO-02b | tiêu chí cổng (chấm sống) | Đạo đức nghiên cứu | Tính đạo đức | Annex 2: hội đồng đạo đức, đồng thuận, riêng tư, quản trị dữ liệu |
| G2-AUTO-03 | tiêu chí cổng (chấm sống) | Đạo đức nghiên cứu | Tôn trọng đối tượng nghiên cứu | bộ hồ sơ có phiếu đồng ý đủ mục theo thiết kế |
| G2-AUTO-04 | tiêu chí cổng (chấm sống) | Kế hoạch phổ biến kết quả/ứng dụng | Tính trung thực và minh bạch | WHO TRDS đủ 24 mục |
| G2-AUTO-07 | tiêu chí cổng (chấm sống) | Đạo đức nghiên cứu | Tính đạo đức | kế hoạch an toàn tương xứng thiết kế |
| G2-AUTO-08 | tiêu chí cổng (chấm sống) | Kế hoạch phổ biến kết quả/ứng dụng | Tính trung thực và minh bạch | mục khoa học của đăng ký có nội dung thật |
| G2-AUTO-11 | tiêu chí cổng (chấm sống) | Kế hoạch phổ biến kết quả/ứng dụng | Tính trung thực và minh bạch | quyết định đăng ký khớp nghĩa vụ đăng ký (Helsinki §35) |
| G3-AUTO-05 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính trung thực và minh bạch | effect size có định danh nguồn thật |
| G3-AUTO-06 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính khoa học | effect size đọc từ toàn văn, không phải số thô |
| G3-AUTO-07 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính khoa học | alpha/power theo quy ước, đã xử lý đa so sánh |
| G3-AUTO-08 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính trung thực và minh bạch | tham số phụ của công thức có nguồn |
| G3-AUTO-12 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính hợp lệ và tin cậy | thiết kế chùm: ICC có nguồn, hiệu ứng thiết kế đúng số học |
| G3-AUTO-13 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính khoa học | cỡ mẫu chốt đủ lực, có phương pháp |
| G3-AUTO-14 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính tái lập | tham số đã ghim đủ để chạy lại ra cùng cỡ mẫu |
| G3-AUTO-15 | tiêu chí cổng (chấm sống) | Cỡ mẫu | Tính tái lập | khai công thức và phần mềm/phiên bản |
| G4-AUTO-03 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính trung thực và minh bạch | số liệu SAP khớp G3 hiện tại |
| G4-AUTO-04 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính hợp lệ và tin cậy | phân tích đa biến có EPV/VIF |
| G4-AUTO-05 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính khoa học | xử lý dữ liệu thiếu có nội dung thật |
| G4-AUTO-06 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính khách quan | đa so sánh định trước |
| G4-AUTO-07 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính khách quan | phân nhóm nhỏ định trước (chống HARKing) |
| G4-AUTO-08 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính tái lập | phần mềm và hạt giống cụ thể |
| G4-AUTO-11 | tiêu chí cổng (chấm sống) | Kế hoạch phân tích thống kê | Tính khách quan | kết cục chính của SAP khớp câu hỏi đã chốt |
| G5-AUTO-01 | tiêu chí cổng (chấm sống) | Quản trị dữ liệu và bảo mật | Tính tái lập | có DMP, từ điển dữ liệu, mã làm sạch/kiểm chất lượng |
| G5-AUTO-02 | tiêu chí cổng (chấm sống) | Quản trị dữ liệu và bảo mật | Tôn trọng đối tượng nghiên cứu | từ điển dữ liệu không có định danh trực tiếp |
| G5-AUTO-03 | tiêu chí cổng (chấm sống) | Quản trị dữ liệu và bảo mật | Kiểm soát chất lượng liên tục | DMP phủ vòng đời dữ liệu theo ICH E6(R3) |
| G5-AUTO-11 | tiêu chí cổng (chấm sống) | Biến số và kết cục | Tính hợp lệ và tin cậy | từ điển nhập liệu ↔ đề cương ↔ phiếu đồng bộ |
| G5-AUTO-12 | tiêu chí cổng (chấm sống) | Biến số và kết cục | Tính tái lập | từ điển dựng từ bộ biến riêng, phủ ma trận mục tiêu–biến |
| G5-AUTO-13 | tiêu chí cổng (chấm sống) | Công cụ và quy trình thu thập | Tính trung thực và minh bạch | phiếu trình Hội đồng Đạo đức khớp câu hỏi dùng để nhập liệu |
| DC-SAI-LECH | bộ đối chiếu | Sai lệch, hạn chế và kiểm soát | Tính khách quan | biện pháp khống chế sai lệch có phân tích SAP |
| DC-BIEN | bộ đối chiếu | Biến số và kết cục | Tính hợp lệ và tin cậy | biến đo đúng như đề cương đã duyệt |
| DC-MA-TRAN | bộ đối chiếu | Mục tiêu | Tính khoa học | mỗi yếu tố của mục tiêu có biến và phân tích |
| DC-PHAI-SINH | bộ đối chiếu | Biến số và kết cục | Tính tái lập | công thức phái sinh hợp lệ, đã duyệt đúng dấu |
| DC-SO-LIEU-TOAN-VAN | bộ đối chiếu | Tổng quan tài liệu và khung lý thuyết | Tính trung thực và minh bạch | con số dẫn có trong toàn văn nguồn |
| HDKH:1 | biên bản Hội đồng Khoa học còn hiệu lực | Đặt vấn đề | Tính khoa học | phán đoán của hội đồng — mục phiếu 1 |
| HDKH:1 | biên bản Hội đồng Khoa học còn hiệu lực | Tổng quan tài liệu và khung lý thuyết | Tính khoa học | phán đoán của hội đồng — mục phiếu 1 |
| HDKH:2 | biên bản Hội đồng Khoa học còn hiệu lực | Mục tiêu | Tính khoa học | phán đoán của hội đồng — mục phiếu 2 |
| HDKH:2 | biên bản Hội đồng Khoa học còn hiệu lực | Thiết kế và bối cảnh | Tính khoa học | phán đoán của hội đồng — mục phiếu 2 |
| HDKH:2 | biên bản Hội đồng Khoa học còn hiệu lực | Kế hoạch phân tích thống kê | Tính khoa học | phán đoán của hội đồng — mục phiếu 2 |
| HDKH:3 | biên bản Hội đồng Khoa học còn hiệu lực | Dự kiến kết quả và khung bảng trống | Tính khoa học | phán đoán của hội đồng — mục phiếu 3 |
| HDKH:4 | biên bản Hội đồng Khoa học còn hiệu lực | Tài liệu tham khảo Vancouver/NLM | Tính trung thực và minh bạch | phán đoán của hội đồng — mục phiếu 4 |

## 9. Kết quả đo ngày 22/11/2026

Hai đề tài thật đo ở `~/.ebm-worktrees/hdkh-du-lieu-20261122` (chỉ đọc); tám đề cương giả lập ở
`~/.ebm-worktrees/gia-lap-hop-20261122/<kịch bản>/repo`.

| Đề tài | 🟢 | 🔴 | ⚪ | — | Trục tổng (giá trị · phương pháp · khả thi · đạo đức · kiểm chứng) | Lỗi K20 |
|---|---|---|---|---|---|---|
| C1a (cắt ngang) | 45 | 3 | 96 | 0 | ⚪ · 🔴 · 🔴 · ⚪ · 🔴 | 3 |
| BTM (cắt ngang hồi cứu) | 41 | 1 | 102 | 0 | ⚪ · 🔴 · ⚪ · ⚪ · 🔴 | 1 |
| Bệnh chứng | 38 | 0 | 106 | 0 | ⚪ cả 5 | 0 |
| Cắt ngang mô tả | 38 | 0 | 106 | 0 | ⚪ cả 5 | 0 |
| Chẩn đoán | 39 | 3 | 102 | 0 | 🔴 · 🔴 · ⚪ · ⚪ · 🔴 | 0 |
| Định tính | 33 | 0 | 103 | 8 | ⚪ cả 5 | 0 |
| Dự báo | 32 | 6 | 106 | 0 | 🔴 · 🔴 · ⚪ · 🔴 · 🔴 | 0 |
| RCT | 36 | 8 | 100 | 0 | 🔴 · 🔴 · ⚪ · 🔴 · ⚪ | 0 |
| Thuần tập | 39 | 0 | 105 | 0 | ⚪ cả 5 | 0 |
| Tổng quan–gộp | 28 | 6 | 85 | 25 | ⚪ · 🔴 · ⚪ · ⚪ · 🔴 | 0 |

- Ô 🔴 của tám giả lập đều do mục chuẩn K17 còn chỉ cảnh báo (`CHUAN_CHO_BO_SINH`: STARD, TRIPOD+AI, SPIRIT, PRISMA-P)
  — mục chuẩn còn thiếu thật của bộ sinh; K20 không chặn lần hai vì K17 đã báo. Không ô đỏ nào của giả lập đến từ phép
  đo ngoài K1–K19.
- C1a: (1) TN-QC-04 — 9 rủi ro R1–R9 của sổ rủi ro máy đọc còn ô xác suất «[CẦN]»; (2) DC-PHAI-SINH — công thức
  PhieuHopLe đổi theo quyết định hội đồng 22/11 nên dòng duyệt thống kê viên hết hiệu lực; (3) NQ:dac_ta_phan_tich — đặc
  tả G6 có 70 «tham số không hỗ trợ». Thay thế cho (1) và gói ký cho (2): `scratchpad/hoi_dong_de_tai/
  hai-long-benh-nhan-C1a-BVQY175_tam_nguyen_tac.json` (chạy khô `ap_hoi_dong.py`: 9 thay thế áp được, 0 hỏng; thử trên
  bản sao: ô chuyển xanh). (3) đang do phiên khác sửa (G6_DAC_TA_SAP.json và run_stats_analysis.py).
- BTM: NQ:dac_ta_phan_tich (41 lỗi cùng loại, cùng nguyên nhân với C1a (3)).
- Sổ đọc: C1a 1.545 đơn vị (842 câu · 67 tiêu đề · 570 hàng bảng · 4 hình · 3 công thức · 59 tài liệu tham khảo); BTM
  1.087 đơn vị (498 câu · 56 tiêu đề · 466 hàng bảng · 5 hình · 0 công thức tách dòng riêng — công thức cỡ mẫu nằm trong
  câu · 62 tài liệu tham khảo). Cả hai chưa ở trạng thái trình (C1a: G10 chấm sống BLOCKED; BTM: chưa có G10) nên K21
  chỉ báo tỷ lệ phủ 0%.

### Đo lại ngày 01/12/2026 (sau đợt 2b và bản sửa CI #463, đo NGOÀI pytest trên worktree của PR)

| Đề tài | 🟢 | 🔴 | ⚪ | — | Ô không có phép đo nào | Ô chỉ có phép đo «—» |
|---|---|---|---|---|---|---|
| C1a (cắt ngang) | 114 | 1 | 29 | 0 | 0 | 3 |
| BTM (cắt ngang hồi cứu) | 110 | 0 | 34 | 0 | 0 | 3 |
| Thử nghiệm ngẫu nhiên (sinh) | 62 | 0 | 82 | 0 | 0 | 4 |
| Cắt ngang (sinh) | 63 | 0 | 81 | 0 | 0 | 5 |
| Thuần tập (sinh) | 62 | 0 | 82 | 0 | 0 | 5 |
| Bệnh chứng (sinh) | 62 | 0 | 82 | 0 | 0 | 5 |
| Chẩn đoán (sinh) | 62 | 0 | 82 | 0 | 0 | 5 |
| Dự báo (sinh) | 60 | 0 | 84 | 0 | 0 | 7 |
| Tổng quan–gộp (sinh) | 39 | 0 | 80 | 25 | 0 | 19 |

- Ô không có phép đo nào: 0 trên cả 9 đề cương (22/11: C1a 85 ô).
- Ô đỏ duy nhất: C1a «Biến số × Tái lập» (DC-PHAI-SINH) — công thức PhieuHopLe đổi sau khi duyệt nên lời duyệt hết hiệu
  lực; thẩm quyền thống kê viên/PI đọc thay đổi rồi duyệt lại.
- Bản sửa CI #463 không đổi ô nào của C1a/BTM. Tổng quan–gộp giảm một ô xanh: «Đối tượng × Hợp lệ» trước «xanh» vì phép
  đo chẩn đoán của NGƯỜI THAM GIA bị áp lên tiêu chuẩn chọn NGHIÊN CỨU — xanh giả; nay ⚪ «phép đo riêng cho tổng quan
  chưa xây».
- Đề cương sinh có nhiều ⚪ hơn hai đề tài thật vì hồ sơ giả lập không có sổ đọc K21, biên bản Hội đồng Khoa học, G5 — phép
  đo có, dữ kiện chưa có.

### Đo lại ngày 01/12/2026 (sau đợt 2c, đo ngoài pytest trên worktree của PR)

| Đề tài | 🟢 | 🔴 | ⚪ | — | Ô không có phép đo nào | Ô chỉ có phép đo «—» |
|---|---|---|---|---|---|---|
| C1a (cắt ngang) | 117 | 1 | 26 | 0 | 0 | 0 |
| BTM (cắt ngang hồi cứu) | 113 | 0 | 31 | 0 | 0 | 0 |
| Thử nghiệm ngẫu nhiên (sinh) | 64 | 0 | 80 | 0 | 0 | 2 |
| Cắt ngang (sinh) | 66 | 0 | 78 | 0 | 0 | 2 |
| Thuần tập (sinh) | 65 | 0 | 79 | 0 | 0 | 2 |
| Bệnh chứng (sinh) | 65 | 0 | 79 | 0 | 0 | 2 |
| Chẩn đoán (sinh) | 65 | 0 | 79 | 0 | 0 | 2 |
| Dự báo (sinh) | 64 | 0 | 80 | 0 | 0 | 3 |
| Tổng quan–gộp (sinh) | 40 | 0 | 79 | 25 | 0 | 19 |

- So với đợt 2b: C1a +3 xanh (Biến số × Trung thực, Công cụ × Khách quan, SAP × Đạo đức), BTM +3 xanh (Công cụ × Khách
  quan, SAP × Đạo đức, Sai lệch × Đạo đức); 0 ô mất xanh trên cả 9 đề cương.

## 10. Ô ⚪ còn lại (01/12/2026)

C1a còn 26 ô ⚪ (sau đợt 2c); không ô nào thiếu phép đo hoàn toàn. Theo lý do:
- 11 ô «HDKH» (Đặt vấn đề, Tổng quan, Mục tiêu, Thiết kế, Biến số, Công cụ, Quản trị dữ liệu, SAP, Dự kiến kết quả, Sai lệch
  × Khoa học; Tài liệu tham khảo × Trung thực): chưa có biên bản Hội đồng Khoa học còn hiệu lực cho đúng bản đề cương — cần
  phiên họp thật của Hội đồng.
- 8 ô TN-QC-09 (× Kiểm soát chất lượng): sổ đọc K21 chưa đọc đơn vị nào đúng băm hiện hành — đọc khi đề cương chốt bản trình
  (`so_doc_de_cuong.py tach` rồi `ghi`).
- 1 ô DC-SO-LIEU-TOAN-VAN (Tổng quan × Trung thực): 0/25 tài liệu được dẫn có toàn văn trên máy ở thư mục đề tài.
- 1 ô TN-DD-04 (Câu hỏi × Đạo đức): FINER «đạo đức» của G0 là «ĐẠT CÓ ĐIỀU KIỆN».
- 1 ô G5-AUTO-14 (Quản trị dữ liệu × KSCL): chưa có tóm tắt nhập kép — tới G5.
- 4 ô SAP/TLTK: TN-KQ-01 chưa tới mốc so (chưa có dữ liệu, G4 READY_FOR_SIGNATURE); NQ:dac_ta_phan_tich (đặc tả G6
  CHUA_DUYET); TN-QC-08 (đề cương chưa nêu kiểm tra chéo kết quả phân tích); TN-KQ-10 (sổ kiểm nội dung trích dẫn: cây chính
  53/186 cặp đã phán, còn lại chưa đọc).
- 0 ô chỉ có phép đo «—» (đợt 2b còn 3: Biến số × Trung thực, Công cụ × Khách quan, SAP × Đạo đức — đợt 2c đã đo).

**Việc hệ xây tiếp (sau đợt 2c) — ô chỉ có phép đo «—» chỉ còn trên đề cương SINH** (hai đề tài thật: 0):
- Câu hỏi × Khách quan (7/7 đề cương sinh, NQ:loai_gia_thuyet) và Tài liệu tham khảo × Khoa học (7/7, K14): hồ sơ giả
  lập thiếu dữ kiện đầu vào (loại giả thuyết G3, danh mục tài liệu đã kiểm) — sửa tại FIXTURE giả lập, không nới phép đo.
- Tài liệu tham khảo × Hợp lệ–tin cậy (dự báo, TN-HL-14).
- Tổng quan–gộp: 19 ô Đạo đức theo phần (TN-DD-03 «—» vì không có người tham gia) — cần định nghĩa vận hành «đạo đức»
  của tổng quan: đăng ký PROSPERO trước khi tìm, khai xung đột lợi ích, kiểm rút bài/liêm chính của nghiên cứu gốc, cam
  kết công bố mọi kết quả (PRISMA-P 2015; PRISMA 2020).
