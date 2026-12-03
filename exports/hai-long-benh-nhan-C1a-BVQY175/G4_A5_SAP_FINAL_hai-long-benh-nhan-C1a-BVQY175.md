# A5, SAP FINAL + SAP LOCK CERTIFICATE (DRAFT, CHỜ BÁC SĨ KÝ)
**Đề tài:** Đánh giá sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh C1a, Trung tâm Khám bệnh và Điều trị theo yêu cầu C1, Bệnh viện Quân y 175  
**Mã:** hai-long-benh-nhan-C1a-BVQY175 | **Phiên bản SAP:** 1.5 | **Ngày sinh:** 2026-07-31 | **Cập nhật:** 2026-11-18
**Chuẩn báo cáo:** STROBE + CROSS + RECORD

> LƯU Ý: **CỔNG G4, SAP LOCK:** SAP này ở trạng thái DRAFT. Bác sĩ phải đọc, điền [CẦN...], KÝ ở Phần 5.
> Sau khi ký: KHÔNG thay đổi kết cục chính / mô hình chính. Phân tích thêm sau khi xem dữ liệu → ghi THĂM DÒ.
>
> **QUAN HỆ VỚI ĐỀ CƯƠNG:** từ 2026-10-17 bản gốc là **đề cương nộp Hội đồng**
> (`DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md`, mục 2.6.6 và Phụ lục A). Đề cương v1.0
> (`De-cuong_Hai-long-C1a_BVQY175.md`, Phụ lục A, DAG ở Phụ lục D) giữ làm lịch sử — bản 1.1 của SAP chép từ
> đó ngày 2026-08-30. Bản 12 mục dưới đây là bản ĐỒNG BỘ máy-đọc phục vụ cổng G4; phát hiện lệch thì đề
> cương nộp Hội đồng là bản gốc và bản này phải sửa theo. Số mục, số bảng và số hình của đề cương viện dẫn ở Phần 1, 3 và 5 theo bản nộp hiện hành (Chương 1–3,
> Phụ lục A–G; đồng bộ lại ngày 02/12/2026); các dòng lịch sử ở Phần 2 và Phần 4 giữ số mục của thời điểm ghi.

---

## PHẦN 1, THÔNG TIN ĐỀ TÀI

| Mục | Nội dung |
|---|---|
| Tên đề tài | Đánh giá sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh C1a, Trung tâm Khám bệnh và Điều trị theo yêu cầu C1, Bệnh viện Quân y 175 |
| Mã nghiên cứu | hai-long-benh-nhan-C1a-BVQY175 |
| Thiết kế | Nghiên cứu Cắt ngang Mô tả có phân tích (Analytical cross-sectional) |
| Chuẩn báo cáo | STROBE + CROSS + RECORD |
| Ngày soạn SAP | 2026-07-31 |
| Phiên bản | 1.5 (sửa đổi sau khoá, TRƯỚC khi có số liệu — đồng bộ tên đề tài và trích dẫn với đề cương nộp, 15/11/2026; cần thống kê viên/PI ký lại G4) |

---

## PHẦN 2, LỊCH SỬ PHIÊN BẢN SAP

| Phiên bản | Ngày | Người soạn | Thay đổi chính |
|---|---|---|---|
| 1.0 | 2026-07-31 | Hệ thống tự động (G1→G4) | Bản đầu tiên (khung 12 mục, sinh tự động) |
| 1.1 | 2026-08-30 | Trợ lý tự động, đồng bộ từ Phụ lục A đề cương (nội dung chủ nhiệm đã duyệt) | Điền 12 mục từ đề cương: kết cục chính G1 + mô hình logistic thứ tự (proportional odds) + tập biến forced-in theo DAG + kế hoạch dữ liệu thiếu (complete-case chính, MICE nhạy cảm) + gom cụm `ma_ban_kham` + phần mềm R ≥ 4.3. CHƯA ký — chờ chủ nhiệm & nhà thống kê |
| 1.2 | 2026-10-17 | Trợ lý tự động theo yêu cầu bác sĩ; thẩm định độc lập (tham-dinh-dau-ra) | Đồng bộ với đề cương nộp Hội đồng (bản gốc mới): N tối thiểu 808, DE 1,78, CV 1,0 (§1, §12); KTC Wilson trên n hiệu dụng (§3); quy tắc trọng số hậu phân tầng tách Mục tiêu 1/2 + gộp tầng nhỏ + thứ tự ưu tiên (§4); §9, §10, §11 đồng bộ |
| 1.3 | 2026-10-17 | Trợ lý tự động theo biên bản hội đồng G0 DP-G0-1 (G0-TB-20261017T100650-107f4acb) | §12: thêm «Lực cho mục tiêu phụ» (Mục tiêu 2 — logistic thứ tự, Whitehead 1993, có hiệu chỉnh gom cụm) lấy từ G3 A4 PHẦN 2c; dòng Power ghi rõ kết cục chính không dùng power. Thống kê viên kiểm, PI quyết khi chốt G4 |
| 1.4 | 2026-10-26 | Trợ lý tự động theo quyết định của bác sĩ 25/10/2026 (hội đồng G1: biên bản G1-TB-20261025T152106-1ac1bb54 và G1-TB-20261025T152307-267c5105; `hoi_dong/G1/quyet_dinh_bac_si.json`) | SAP AMENDMENT trước khi có số liệu: CV cỡ chùm 1,0 → 0,14 (ước của chủ nhiệm, phương án A; CV 1,0 giữ làm độ nhạy) ⇒ DE 1,78 → 1,39, N tối thiểu 808 → 630, n hiệu dụng mục tiêu 2 ≈ 478 → 612 (§1, §3, §12); quần thể ước lượng = người đã khám xong (§1, §4); phân tích giới hạn định trước cho người bỏ về (§9; DP-G1-1/DP-G1-2 phương án (i)); giả thuyết mục tiêu phụ MT2 H0/H1 (§12; DP-G1-2 phương án (i)); §1 tách luật loại PHIẾU (`PhieuHopLe`) khỏi tiêu chí loại NGƯỜI và ghi đúng tiêu chí «đã tham gia nghiên cứu trước đó» như mục 4.3.2 đề cương (biên bản G1-TB-20261025T152307-267c5105, việc sửa 4); §1/§12 ghi MỘT định nghĩa N = 1.000 phiếu hợp lệ, 850 là kịch bản thận trọng của lực MT2 (biên bản G1-DG-20261025T151536-2f1beb6d). Kết cục chính, mô hình chính, ngưỡng hài lòng KHÔNG đổi. Chờ thống kê viên ký lại G4 |
| 1.5 | 2026-11-15 | Trợ lý tự động theo yêu cầu bác sĩ 15/11/2026 («C1a nếu không đạt sự đồng bộ hãy chỉnh sửa cho đồng bộ»; «nếu không lấy được hãy loại bỏ cho tôi») | (1) Tên đề tài = tên chính thức của đề cương nộp (study_meta.title), thay chuỗi chủ đề tìm y văn G0; (2) bỏ trích dẫn Dean & Pagano 2015 và Solon, Haider & Wooldridge 2015 — không lấy được toàn văn kể cả khi bác sĩ đăng nhập; giữ nguyên phương pháp (KTC Wilson trên cỡ mẫu hiệu dụng; mô hình có trọng số là phân tích độ nhạy); Lumley 2004 giữ và nay có trong TLTK đề cương nộp [50]. (3) §2 gọi đủ tên 6 biến điểm lĩnh vực (trước ghi gộp «A_Mean…F_Mean») cho khớp ma trận mục tiêu → biến. (4) Giai đoạn thiết kế (đồng bộ với G1 và đề cương nộp): nhãn thiết kế «cắt ngang mô tả có phân tích» (MT2 là mục tiêu phân tích); chuẩn báo cáo STROBE + CROSS như đề cương nộp; §3 thêm báo cáo đáp ứng/người từ chối (G1 non_response_plan, đề cương 4.4.2) và đặc tính đo lường của bộ câu hỏi (chép đề cương 4.5.3; §10 thêm gói `psych`, `lavaan`); §5 thêm phân tích thăm dò định trước vai trò trung gian của kỳ vọng (đề cương 4.10, Phụ lục D.3) — phương pháp chờ thống kê viên chọn; tiêu đề ghi đúng phiên bản 1.5; §2 thêm dòng «Thời điểm đo» chép nguyên văn G1 (chuẩn SAP đòi thời điểm đánh giá kết cục chính); §5 điền phương pháp phân tích thăm dò trung gian (PI chọn phương án A ngày 15/11/2026 — thống kê viên xác nhận khi ký), §10 thêm gói `mediation`; chuẩn báo cáo thêm RECORD cho phần dữ liệu HIS (PI chọn 15/11/2026). KHÔNG đổi kết cục, mô hình chính, tập biến hay N. |
| 1.5 (sửa nháp 18/11) | 2026-11-18 | Trợ lý tự động theo lựa chọn của bác sĩ 18/11/2026 («Tỷ lệ ≥ 4/5») | §2: ghi phương pháp phân tích kết cục thứ cấp G2 (ý định quay lại) và G3 (ý định giới thiệu) — mô tả bằng phân bố 5 mức và tỷ lệ có ý định (mức 4–5, cùng ngưỡng khoá trước với G1) kèm KTC 95% Wilson hiệu chỉnh chùm theo bàn khám; không kiểm định giả thuyết. Trước đó §2 nêu G2, G3 là kết cục thứ cấp nhưng chưa định phương pháp. |
| 1.5 (sửa nháp 22/11 — đặc tả G6) | 2026-11-22 | Hội đồng nghiên cứu của hệ (vai G6/G4) | Đặc tả máy đọc G6 chạy được mọi phân tích, không còn mục làm tay: §4 định ngưỡng vi phạm giả định tỷ lệ odds (Brant p < 0,05) và KTC bootstrap theo cụm cho mô hình một phần; §5 phân tích trung gian thực hiện thuật toán quasi-Bayes Imai 2010 bằng mã R của hệ, định đại lượng ước lượng và cách làm phân tích độ nhạy; §9 định điểm ảnh hưởng (Cook > 4/n); §10 gói tương ứng. Không đổi kết cục chính, mô hình chính, tập biến hay cỡ mẫu. |
| 1.5 (sửa nháp 29/11 — bảo mật khi trình bày, biến cố hiếm) | 2026-11-29 | Trợ lý tự động (khâu G4) | §3 và §11: mức hoặc nhóm có dưới 5 người được gộp trước khi công bố, đồng bộ với cam kết bảo mật đã khai cho Hội đồng Đạo đức (Phụ lục 11 mục 2c, 6e, 6f_ii) và đề cương nộp mục 2.6.6, 2.7 (sửa đổi số 5 trong `G4_SAP_SUA_DOI_CHO_KY_20261120_hai-long-benh-nhan-C1a-BVQY175.md`); §5: dòng «Biến cố hiếm» ghi đúng lựa chọn Firth đã có ở §2 và §5 theo khuôn của cổng G4, kèm ô chọn cách tính đến gom cụm khi dùng Firth (Firth không có sai số chuẩn theo cụm — sửa đổi số 6). Không đổi kết cục chính, mô hình chính, tập biến hay cỡ mẫu. Chờ thống kê viên ký cùng các sửa đổi khác. |
| 1.5 (sửa nháp 30/11 — gom cụm khi dùng Firth) | 2026-11-30 | Trợ lý tự động (khâu G4) theo chỉ thị của bác sĩ 30/11/2026 («Với tất cả các công cụ được trang bị hãy thực hiện cách đúng và chuẩn nhất cho tôi») | §2, §5 và §9 (kịch bản nhị phân): chọn cách tính đến gom cụm khi dùng Firth (sửa đổi số 6) — ước lượng điểm Firth trên toàn bộ dữ liệu, KTC 95% bootstrap theo cụm bàn khám (1.000 lần, hạt giống §10, bách phân vị), hơn 5% lần lặp không hội tụ thì chỉ báo tỷ lệ và KTC Wilson; quy tắc khi ít bàn khám. Căn cứ: Field & Welsh 2007 và mô phỏng của hệ (`G4_MO_PHONG_FIRTH_CUM_20261130_hai-long-benh-nhan-C1a-BVQY175.md`). Không đổi kết cục chính, mô hình chính, tập biến hay cỡ mẫu. Chờ thống kê viên ký cùng các sửa đổi khác. |
| 1.5 (sửa nháp 02/12 — đồng bộ đề cương nộp) | 2026-12-02 | Trợ lý tự động (khâu G4) theo yêu cầu bác sĩ 15/11/2026 («C1a nếu không đạt sự đồng bộ hãy chỉnh sửa cho đồng bộ»), sau lượt đọc từng câu đề cương nộp (sổ đọc K21, phát hiện 10 và 11) | (1) Số mục, số bảng, số hình của đề cương viện dẫn ở §1–§12 đổi theo bản nộp hiện hành (Chương 1–3, Phụ lục A–G) — trước đó còn số của khuôn cũ (4.x, A.x, Bảng 5.x, Phụ lục C.6.2); giả thuyết Mục tiêu 2 dẫn mục 2.4.2 (trước ghi 2.3 — mục thiết kế); ghi chú quan hệ với đề cương sửa theo. (2) §3 dòng đơn biến chép đúng đề cương 2.6.6: kiểm định theo từng loại kết cục (G1; điểm lĩnh vực — kết cục thứ cấp liên tục; kết cục nhị phân thứ cấp), độ lớn mối liên quan với G1 là tỷ số chênh chung thô từ hồi quy logistic thứ tự một biến, sai số chuẩn vững theo chùm `ma_ban_kham`. (3) Ghi vào bản nháp hai sửa đổi đã được chủ nhiệm quyết mà bản nháp còn thiếu (`G4_SAP_SUA_DOI_CHO_KY_20261120_hai-long-benh-nhan-C1a-BVQY175.md`): số 1 — §12 khoảng OR độ nhạy CV 1,0 là 1.10–1.22; số 4 — §2 và §3 giả thuyết giá trị hội tụ ρ > 0,50 kèm KTC 95% (cách tính đến gom cụm để thống kê viên ghi khi ký). (4) §3 bỏ trích dẫn Dean & Pagano 2015 còn sót — bản 1.5 đã quyết bỏ vì không lấy được toàn văn; giữ phương pháp. (5) Truy vết: các sửa đổi theo góp ý phản biện ngày 22/11/2026 (thay `duoc_dung_bacsi` bằng `co_yeucau_bacsi` trong bộ hiệu chỉnh bắt buộc, thêm `co_hen_gio` và `uu_tien_kham` kèm quy tắc bỏ biến thưa, mô hình thăm dò riêng cho sáu yếu tố, phân tích tương tác với thời gian chờ dự kiến, các kịch bản độ nhạy mới ở §9) đã vào §1–§11 cùng ngày nhưng chưa có dòng lịch sử riêng, và dòng 22/11 ở trên ghi «không đổi … tập biến» là chưa đúng — đính chính tại đây theo Phụ lục A đề cương (dòng cũ giữ nguyên). Mục (1)–(4) không đổi kết cục chính, mô hình chính, tập biến hay cỡ mẫu. Chờ thống kê viên ký cùng các sửa đổi khác. |
| 1.5 (sửa nháp 02/12 — phần mềm thực chạy, kiểm tra chéo) | 2026-12-02 | Trợ lý tự động (khâu G4) theo chỉ thị của bác sĩ 02/12/2026 («Tiếp tục nâng cấp và hoàn thiện các vấn đề còn lại») | §10: ghi đúng phần mềm thực chạy — thống kê mô tả, độ tin cậy, tương quan, mô hình chính và các mô hình hồi quy phụ bằng Python statsmodels qua công cụ phân tích của hệ thống, R ≥ 4.3 cho các phân tích chuyên dụng (bản trước chỉ ghi R); thêm cam kết kiểm tra chéo mô hình chính bằng phần mềm thứ hai (R `ordinal::clm`, IBM SPSS Statistics PLUM khi sẵn có) trước khi báo cáo (ma trận 8 nguyên tắc, TN-QC-08). Không đổi kết cục chính, mô hình chính, tập biến, cỡ mẫu hay hạt giống. |
| 1.5 (sửa nháp 03/12 — trích dẫn toàn văn) | 2026-12-03 | Trợ lý tự động (khâu G4) theo quyết định của bác sĩ 03/12/2026 («Gộp và duyệt trích dẫn» — gói quyết định trích dẫn khâu trước C1a, phương án A; CAPA-20261203-01) | Thay bốn nguồn không lấy được toàn văn bằng nguồn toàn văn mở đã dùng ở đề cương nộp (PR y khoa #490), theo luật toàn văn của bác sĩ 18/11/2026: Eldridge 2006 → Rutterford 2015, phương trình (17) (§3, §11, §12); Maxwell & Cole 2007 → Goldsmith 2018 (§5); Imai 2010 → Tingley 2014 (§5, §10); VanderWeele 2016 → Tingley 2014 cho giả định nhận diện và Smith & VanderWeele 2019 cho độ nhạy với nhiễu giữa biến trung gian và kết cục (§5). Ghi chú phương pháp cho thống kê viên ở §5: với biến trung gian và kết cục cùng là `polr`, gói `mediation` chỉ ước lượng được bằng bootstrap phi tham số (Tingley 2014, Bảng 1); KTC trung gian chưa tính gom cụm theo bàn khám — [CẦN THỐNG KÊ VIÊN XÁC NHẬN]. Không đổi kết cục chính, mô hình chính, tập biến, cỡ mẫu hay hạt giống. |

---

## PHẦN 3, SAP 12 MỤC CUỐI

### §1 QUẦN THỂ PHÂN TÍCH

- **Quần thể chính:** toàn bộ phiếu HỢP LỆ (`PhieuHopLe` = 1) của người bệnh đủ tiêu chí nhận và không thuộc tiêu chí loại dưới đây  
- **Quần thể ước lượng (cả hai mục tiêu):** người bệnh ngoại trú đã HOÀN THÀNH lượt khám tại Khoa C1a (khung mẫu mục 2.5.2 đề cương). Người bỏ về trước khi vào buồng khám không thuộc quần thể ước lượng; ảnh hưởng của nhóm này đánh giá bằng phân tích giới hạn định trước (§9), không thay ước lượng chính  
- **Cỡ mẫu cuối:** N = 1000 phiếu HỢP LỆ — định nghĩa duy nhất, như mục 2.5.1–2.5.2 đề cương (mời khoảng 1.180–1.250 người với tỷ lệ không đáp ứng dự kiến 15%) (độ tin cậy 95%, sai số tuyệt đối d = ±0.05)  
- **N tối thiểu theo thống kê (từ G3):** 630 (CV cỡ chùm 0,14; độ nhạy CV 1,0: 808). N ở trên là cỡ mẫu KẾ HOẠCH do chủ nhiệm/Hội đồng chốt, lớn hơn mức tối thiểu.  
- **Tiêu chí nhận (mục 2.1.1 đề cương):** người bệnh ngoại trú từ đủ 18 tuổi (gồm phụ nữ mang thai); đủ sức khỏe, tỉnh táo và đủ năng lực nhận thức/ngôn ngữ để trả lời; đã cơ bản hoàn thành quy trình khám tại Khoa C1a (đang chờ thanh toán/nhận thuốc/nhận lại thẻ BHYT); đồng ý tham gia tự nguyện sau khi được giải thích (ICF là tài liệu giấy riêng, Phụ lục B).  
- **Tiêu chí loại (mục 2.1.2 đề cương):** từ chối tham gia; không đủ năng lực trả lời (cấp cứu, suy giảm nhận thức, rào cản ngôn ngữ không khắc phục được); nhân viên y tế của chính khoa/bệnh viện đi khám; đã tham gia nghiên cứu trước đó, kể cả phỏng vấn nhận thức hoặc khảo sát thử ở pha phát triển bộ câu hỏi (chống trùng).  
- **Luật tập phân tích — loại PHIẾU, không phải loại NGƯỜI (mục 2.1.2 đề cương, «Tiêu chuẩn loại phiếu khỏi phân tích»):** biến `PhieuHopLe` = 0 khi phiếu vi phạm ít nhất một trong **ba ngưỡng đã khóa**: (1) thiếu G1; (2) bỏ trống ≥ 7/30 mục Likert Phần 2 (> 20%); (3) bỏ trống trọn một lĩnh vực nhiều câu A–E (lĩnh vực F chỉ có một câu: F1 bỏ trống KHÔNG là lý do loại phiếu, được xử lý là dữ liệu thiếu mã 9 của chỉ số đơn câu theo §6 và vẫn được đếm vào ngưỡng (2) — người tham gia được bỏ qua câu về khả năng chi trả, đề cương 2.7). Số phiếu loại theo TỪNG ngưỡng báo riêng ở sơ đồ luồng STROBE (Hình 3.1 đề cương). KHÔNG loại phiếu chỉ vì thiếu biến nền hoặc thiếu mốc HIS — các trường hợp đó đi theo kế hoạch dữ liệu thiếu (§6).  

### §2 KẾT CỤC

- **Kết cục chính:** G1 — mức hài lòng chung, hỏi trực tiếp (biến SHLNBChung_TrucTiep), Phần 3 phiếu — trường dữ liệu `g1`, thang thứ hạng Likert 1–5; GIỮ nguyên thứ hạng trong mô hình chính (không nhị phân hóa, không coi liên tục ở phân tích chính). Không tính từ điểm trung bình lĩnh vực (chống part-whole bias, mục 2.6.1.2 đề cương).  
- **Thời điểm đo:** Đo MỘT lần ngay sau khi cơ bản hoàn thành quy trình khám — đang chờ thanh toán/nhận thuốc/nhận lại thẻ BHYT (mục 2.1.1 đề cương); cắt ngang, không theo dõi dọc _(nguồn: G1 `primary_outcome.timepoint`; đề cương nộp mục 2.1.1)_  
- **Đơn vị / ngưỡng:** điểm 1–5. Ngưỡng nhị phân hóa cho kết cục thứ cấp KHÓA TRƯỚC: hài lòng = **G1 ≥ 4/5** (tương đương top-two-box của mục đơn G1, mục 2.6.1.2 đề cương); không dùng ngưỡng theo trung vị mẫu; không đổi sau khi nhìn dữ liệu.  
- **Kết cục phụ 1:** `SHLNBChung_NhiPhan` (nhị phân từ G1 ≥ 4/5) — hồi quy logistic nhị phân đa biến với CÙNG bộ biến điều chỉnh bắt buộc của mô hình chính (§5), không rút gọn bộ biến theo dữ liệu ngoài quy tắc bỏ biến thưa định trước của `co_hen_gio`, `uu_tien_kham` (§5); ước lượng hợp lý cực đại khi số trường hợp chưa hài lòng ≥ 10 biến cố/tham số (mô hình 20 tham số ⇒ ≥ 200 trường hợp; 19 hoặc 18 tham số khi bỏ một hoặc cả hai biến thưa ⇒ ≥ 190 hoặc ≥ 180; Peduzzi 1996, PMID 8970487); hợp lý cực đại có hiệu chỉnh Firth (`logistf`, KTC 95% bootstrap theo cụm bàn khám như §5; Heinze & Schemper 2002, PMID 12210625) khi < 10 biến cố/tham số hoặc khi separation — bằng chứng cho ngưỡng 10 còn yếu và Firth cải thiện độ chính xác của hệ số (van Smeden 2016, PMID 27881078); báo số biến cố/tham số thực tế; Firth không ước lượng được → chỉ báo tỷ lệ + KTC 95% Wilson trên cỡ mẫu hiệu dụng (§3) (mô tả).  
- **Kết cục phụ 2:** `SHLNBChung_TinhToan` (trung bình 30 mục A1–F1, loại mã 7/8/9) — đối chiếu hội tụ với G1 theo giả thuyết định trước ρ > 0,50 (§3, «Đặc tính đo lường», điểm 5; sửa đổi số 4); điểm 6 lĩnh vực `A_Mean`, `B_Mean`, `C_Mean`, `D_Mean`, `E_Mean`, `F_Mean` (quy tắc ≥ 80% mục áp dụng); cụm `G2` (ý định quay lại) và `G3` (ý định giới thiệu) — kết cục thứ cấp định trước (mục 2.6.1.2 đề cương; Phần 3 của phiếu, Phụ lục C); phân tích: mô tả bằng phân bố 5 mức và tỷ lệ có ý định (mức 4–5, cùng ngưỡng khoá trước với G1) kèm KTC 95% Wilson hiệu chỉnh chùm theo bàn khám; không kiểm định giả thuyết.  
- **Kết cục an toàn:** không áp dụng — nghiên cứu cắt ngang bằng phiếu khảo sát, tổn hại tối thiểu, không can thiệp, không biến cố an toàn (đề cương 2.7, «Nguy cơ và lợi ích»: nghiên cứu quan sát, không can thiệp, nguy cơ tối thiểu).  

### §3 THỐNG KÊ MÔ TẢ

- Biến liên tục: trung bình ± SD (phân phối chuẩn) hoặc trung vị [IQR] (lệch); điểm hài lòng trình bày CẢ HAI (đề cương 2.6.6, Mục tiêu 1)  
- Biến phân loại: n (%)  
- **Bảo mật khi trình bày (cam kết với Hội đồng Đạo đức; đề cương 2.6.6 và 2.7):** trong mọi bảng và hình được công bố, mức hoặc nhóm có dưới 5 người được gộp với mức liền kề (biến thứ bậc) hoặc vào nhóm «khác» (biến định danh) trước khi công bố, kể cả phân bố 5 mức của G1; vẫn dưới 5 người sau khi gộp ⇒ ô ghi «< 5» và không trình bày tổng hàng hoặc cột cho phép tính ngược ô đó. Quy tắc chỉ đổi cách trình bày, không đổi số liệu dùng trong phân tích (mô hình vẫn theo quy tắc gộp mức G1 ở §9)  
- Tỷ lệ hài lòng chung và theo lĩnh vực (ngưỡng cố định ≥ 4/5) kèm KTC 95% **Wilson score trên cỡ mẫu hiệu dụng** n_hd = n ÷ DE (đề cương 2.6.6, Mục tiêu 1):  
  - DE = hiệu ứng thiết kế của CHÍNH tỷ lệ đó, ước lượng từ số liệu bằng phương sai tuyến tính hoá theo chùm `ma_ban_kham` (`survey::svymean(..., deff = "replace")` — KHÔNG dùng `deff = TRUE`: thiết kế không trọng số cho Inf, có hiệu chỉnh quần thể hữu hạn sau `postStratify`; đường Python cho bản KHÔNG trọng số: `run_stats_analysis.py --ty-le g1 --nguong-ty-le 4 --cot-cum ma_ban_kham`), chặn dưới 1 — gom cụm không được làm KTC hẹp hơn giả định độc lập  
  - Hiệu chỉnh bậc tự do thiết kế: n_hd × (z₀,₉₇₅ ÷ t₀,₉₇₅; K−1)², K = số bàn khám có phiếu (K = 50 ⇒ ×≈0,95)  
  - Báo kèm ICC thực tế, CV cỡ chùm thực tế (độ lệch chuẩn ÷ trung bình số phiếu mỗi bàn) và DE theo ICC = 1 + ((CV² + 1)·m − 1)·ICC (Rutterford 2015, phương trình (17), PMID 26174515) để đối chiếu với giả định lập kế hoạch (G3: DE 1,39 với CV 0,14; độ nhạy CV 1,0: DE 1,78); báo cả KTC Wilson giả định độc lập để thấy mức nới rộng do gom cụm  
  - Khi áp trọng số hậu phân tầng (§4), tỷ lệ và DE lấy từ thiết kế CÓ trọng số (R `survey`, đường Python không hỗ trợ trọng số) nên DE đã gồm cả hiệu ứng trọng số  
- Báo % đạt điểm sàn/trần mỗi lĩnh vực; > 15% (ngưỡng Terwee) → ghi là hạn chế đo lường, ưu tiên trung vị [IQR]  
- **Đáp ứng và người từ chối (G1 `non_response_plan`; đề cương 2.5.2, Hình 3.1, Bảng 3.8):** từ sổ theo dõi chọn mẫu và từ chối (không định danh) báo số người được chọn theo từng mã kết quả (đồng ý tham gia; từ chối; không đủ tiêu chuẩn, kể cả chuyển nhập viện hoặc cấp cứu; không vào buồng khám — ngoài khung mẫu; đã hoàn thành lượt khám nhưng không gặp được để mời — đề cương 2.5.2), số người được mời, đồng ý, từ chối; tỷ lệ không gặp được (số không gặp được ÷ số người được chọn đã hoàn thành lượt khám), tỷ lệ đồng ý, hoàn thành phiếu, phiếu hợp lệ và đáp ứng chung (số phiếu hợp lệ ÷ (số được mời cộng số không gặp được)); so sánh người từ chối với người tham gia theo nhóm tuổi, giới, khung giờ — trình bày n (%) hai nhóm cạnh nhau, chỉ mô tả  
- **Đặc tính đo lường của bộ câu hỏi trong mẫu (đề cương 2.6.1.3; G1 sai lệch «Sai lệch đo lường»):** (1) phân bố điểm từng lĩnh vực, G1 và điểm tổng hợp: TB ± ĐLC, trung vị [IQR], độ lệch, độ nhọn, biểu đồ; (2) độ tin cậy nội tại: Cronbach's alpha cho lĩnh vực A, B, C, D; lĩnh vực E báo kèm cảnh báo và hệ số tương quan Spearman giữa hai câu; lĩnh vực F không tính; alpha và omega cho cụm ba câu G1–G3; (3) hiệu ứng sàn – trần: tỷ lệ đạt điểm thấp nhất và cao nhất ở mỗi lĩnh vực và ở G1 (dòng «Báo % đạt điểm sàn/trần» ở trên); (4) giá trị cấu trúc: sau khi khoá dữ liệu chia ngẫu nhiên hai nửa mẫu, phân tầng theo khung giờ và bàn khám (seed §10); nửa thứ nhất — phân tích nhân tố khám phá trên 29 câu A–E (ma trận tương quan polychoric, số nhân tố theo phân tích song song, phép xoay xiên); nửa thứ hai — phân tích nhân tố khẳng định mô hình năm nhân tố A–E trên cùng 29 câu (ước lượng WLSMV); lĩnh vực F là chỉ số đơn câu. Phù hợp tốt khi CFI ≥ 0,95, TLI ≥ 0,95, RMSEA ≤ 0,06 và SRMR ≤ 0,08; chấp nhận được khi CFI và TLI ≥ 0,90 và RMSEA ≤ 0,08 (nguồn ngưỡng: đề cương 2.6.1.3). Mô hình không đạt ⇒ vẫn báo đủ, ưu tiên kết quả từng câu, trình bày cấu trúc nửa thứ nhất như phát hiện cần kiểm định thêm, KHÔNG sửa mô hình theo chỉ số hiệu chỉnh rồi báo như mô hình định trước. G1 là một câu độc lập nên kết quả này không ảnh hưởng hiệu lực hai mục tiêu; (5) giá trị hội tụ — kiểm định giả thuyết định trước (sửa đổi số 4, chủ nhiệm chọn 21/11/2026): điểm hài lòng tổng hợp `SHLNBChung_TinhToan` và G1 tương quan thuận với hệ số tương quan hạng Spearman ρ > 0,50 (Abma 2016, PMID 27094345; giả thuyết nêu trước theo Terwee 2007, PMID 17161752); báo ρ kèm KTC 95% — đặc tả G6 hiện tính KTC bằng biến đổi Fisher z với phương sai Bonett–Wright, chưa tính đến gom cụm theo bàn khám; thống kê viên ghi cách tính đến gom cụm khi ký sửa đổi số 4; kết quả không phù hợp giả thuyết thì vẫn báo đủ và bàn luận nguyên nhân (bộ câu hỏi, G1 chỉ là một câu, giả định về liên hệ giữa hai điểm)  
- Đơn biến (Bảng 3.5 đề cương; đề cương 2.6.6): với G1 — Mann–Whitney, Kruskal–Wallis hoặc tương quan Spearman, độ lớn mối liên quan là tỷ số chênh chung THÔ từ hồi quy logistic thứ tự một biến, sai số chuẩn vững theo chùm `ma_ban_kham` (biến định lượng theo đơn vị ghi ở Bảng 3.5 đề cương); với điểm lĩnh vực (kết cục thứ cấp liên tục) — t-test/ANOVA hoặc Pearson/Spearman tùy phân bố; với kết cục nhị phân thứ cấp — χ²/Fisher; luôn kèm hiệu ứng + KTC 95% — **chỉ vai trò mô tả, KHÔNG phải bước lọc biến**  

### §4 PHÂN TÍCH CHÍNH

- **Phương pháp:** hồi quy logistic **THỨ TỰ** (ordinal/proportional odds; `MASS::polr`/`rms::orm`/`ordinal::clm`) trên G1 giữ 5 mức; báo tỷ số chênh chung hiệu chỉnh (cOR) + KTC 95%. Exposure chính `thoigian_cho` báo hiệu ứng theo **mỗi 15 phút**; kiểm phi tuyến bằng restricted cubic spline 3 nút hoặc phân tích theo phân vị. Kiểm giả định proportional odds (Brant/so sánh log-likelihood theo ranh giới cắt) TRƯỚC khi diễn giải cOR; vi phạm (kiểm định Brant cho biến đó có p < 0,05, α §12) → partial proportional odds/generalized ordered logit (hệ số riêng từng ngưỡng cho biến vi phạm, các biến khác giữ hệ số chung; KTC 95% bằng bootstrap theo cụm bàn khám 1.000 lần, hạt giống §10), báo hệ số theo từng ranh giới cắt cho biến vi phạm.  
- **Gom cụm theo bàn khám (bắt buộc, mọi kịch bản):** sai số chuẩn robust theo chùm `ma_ban_kham`; số bàn khám < 15 → mô hình thứ tự hệ số chặn ngẫu nhiên trở thành phân tích CHÍNH; báo ICC cho G1 và từng lĩnh vực A–F.  
- **Trọng số theo thiết kế chọn mẫu (quy tắc định trước, đề cương 2.6.6):** tầng h = ngày trong tuần × khung giờ khám, cả hai theo giờ LẤY SỐ trên HIS — cùng mốc với dãy số thứ tự dùng để chọn mẫu (đề cương 2.5.2) và với biến `khunggio_kham` của mô hình; Nₕ = số lượt khám hoàn thành (có giờ gọi vào buồng khám) của tầng trong các ngày thu thập (HIS), nₕ = số phiếu hợp lệ của tầng; phiếu không ghép được HIS không xác định được tầng nên không vào phép kiểm lệch và bản có trọng số, được báo số lượng và vẫn có trong bản không trọng số. Tầng có nₕ < 10 (hoặc trống) được gộp với khung giờ liền kề cùng ngày, chưa đủ thì gộp tiếp với cùng khung giờ của ngày liền kề, TRƯỚC khi tính trọng số. Mẫu phân bổ theo lưu lượng nên tự cân bằng ⇒ mặc định KHÔNG trọng số. Quy tắc kích hoạt: có BẤT KỲ tầng nào lệch quá 20% so với tỷ lệ lưu lượng thực, tức |(nₕ/n) ÷ (Nₕ/N) − 1| > 0,20; phép kiểm chỉ dùng nₕ, Nₕ — làm và ghi bảng nₕ · Nₕ · tỷ số TRƯỚC khi xem kết cục. Khi kích hoạt, trọng số hậu phân tầng wₕ = (Nₕ/N) ÷ (nₕ/n) áp như sau:  
  - **Mục tiêu 1 (tỷ lệ, phân bố mô tả):** bản CÓ trọng số là phân tích CHÍNH — `survey::svydesign(ids = ~ma_ban_kham, data = …)` rồi `postStratify(…, strata = ~tang, population = <Nₕ>)` (Lumley 2004, doi:10.18637/jss.v009.i08; `postStratify` chuẩn hoá Σw = N, ước lượng không đổi so với wₕ chuẩn hoá Σw = n); KTC Wilson trên n_hd với DE từ `deff = "replace"` (§3); bản không trọng số báo song song  
  - **Mục tiêu 2 (mô hình chính):** giữ KHÔNG trọng số — ngày trong tuần và khung giờ (biến tạo tầng) đã nằm trong tập forced-in nên trọng số không cần cho ước lượng vững của cOR hiệu chỉnh; mô hình CÓ trọng số `survey::svyolr` (cùng thiết kế trên) là phân tích độ nhạy định trước (§9). Chênh lệch lớn giữa hai bản là tín hiệu hiệu ứng thay đổi theo tầng, được bàn luận, không chọn bản «đẹp hơn»  
  - Thứ tự ưu tiên: các quy tắc về giả định proportional odds và số bàn khám < 15 ở trên áp cho mô hình chính KHÔNG trọng số; `svyolr` chỉ ước lượng mô hình PO nên khi PO bị vi phạm, bản có trọng số vẫn chỉ là độ nhạy và được diễn giải là cOR trung bình hoá  
- **Quần thể:** phân tích đầy đủ trên phiếu hợp lệ (`PhieuHopLe`, ba ngưỡng loại ở §1)  
- **Quần thể ước lượng:** cOR của thời gian chờ diễn giải cho người bệnh đã khám xong (§1), không cho mọi lượt lấy số; sai lệch chọn lọc do người bỏ về đánh giá ở §9  
- **Giả thuyết kiểm định (Mục tiêu 2):** H0: OR chung = 1; H1: OR chung ≠ 1, hai phía, α = 0,05 (mục 2.4.2 đề cương; §12)  
- **Trình bày:** ước lượng + 95%CI; không báo p-value đơn độc; làm tròn theo quy ước trình bày Chương 3 đề cương (p ba chữ số thập phân, p < 0,001 khi nhỏ hơn) và quy tắc giữ từ Phụ lục A.1 của đề cương v1.0 (tỷ lệ 1 chữ số; Likert 2 chữ số; OR/β 2 chữ số)  

### §5 PHÂN TÍCH ĐA BIẾN

Ba nhóm biến đã KHÓA theo lập luận nhân quả trên DAG (Phụ lục D đề cương) — KHÔNG chọn bằng ngưỡng p đơn biến (lý do ở mục 2.6.4.2 và 2.6.6 đề cương):

- **Exposure chính:** `thoigian_cho` (phút; nguồn ưu tiên mốc HIS/eHospital theo mục 2.6.4.3 đề cương; nguồn dự phòng tự báo cáo phân tích TÁCH BẠCH, không trộn chung một biến).  
- **Biến điều chỉnh bắt buộc (forced-in):** `Tuoi` (giữ liên tục), `GioiTinh`, `NoiCuTru`, `CoBHYT`, `LyDoKham`, `khunggio_kham`, `ngay_trong_tuan`, `suckhoe_tudanhgia`, `co_yeucau_bacsi` (câu 14, xác định khi đăng ký — trước phơi nhiễm; thay `duoc_dung_bacsi` của phiên bản 1.5 vì `duoc_dung_bacsi` có thể chịu ảnh hưởng của chính thời gian chờ — người bệnh đổi bác sĩ khi chờ lâu — nên điều chỉnh nó là điều chỉnh một hậu duệ của phơi nhiễm, gây sai lệch do điều chỉnh quá mức (đề cương mục 2.6.5: không hiệu chỉnh biến trung gian và biến xảy ra sau phơi nhiễm); `duoc_dung_bacsi` chỉ dùng ở kịch bản độ nhạy §9), `co_hen_gio` (được hẹn trước một giờ khám cụ thể, câu 25) và `uu_tien_kham` (được xếp diện ưu tiên thứ tự khám khi lấy số, đăng ký, câu 26) — hai biến sau bỏ khỏi mô hình nếu nhóm “Có” hoặc nhóm “Không” có dưới 20 phiếu hợp lệ, kiểm trên phân bố của chính biến đó trước khi xem kết cục (cùng ngưỡng 20 quan sát của quy tắc gộp mức G1, §9); mô hình chính 20 tham số (1 `thoigian_cho` + 1 `Tuoi` + 1 `GioiTinh` + 1 `NoiCuTru` + 1 `CoBHYT` + 4 `LyDoKham` + 3 `khunggio_kham` + 4 `ngay_trong_tuan` + 1 `suckhoe_tudanhgia` + 1 `co_yeucau_bacsi` + 1 `co_hen_gio` + 1 `uu_tien_kham`), còn 19 hoặc 18 nếu bỏ một hoặc cả hai biến thưa *(PI xác nhận 2026-10-14: Khoa C1a KHÔNG vận hành phân biệt theo chuyên khoa/phòng khám ⇒ `chuyenkhoa` loại khỏi tập forced-in, mô hình chính hiệu chỉnh các biến còn lại; Bảng 2.6 đề cương không có biến này)*.  
- **Biến thăm dò (exploratory, ấn định trước):** `TrinhDoHocVan`, `NgheNghiep`, `ThuNhapHoGD`, `KhoangCachNhaBV`, `PhuongTienDiChuyen`, `NguonThongTinbv`, `so_quay_buoc` (nếu đủ điều kiện), `co_cls`, `kenh_datlich`, `co_goikham`, `rieng_tu`, `SoLanKham12Thang`, `TinhTrangHonNhan` (như đề cương Bảng 2.6); `duoc_dung_bacsi` chỉ dùng ở kịch bản độ nhạy §9.  
- **Mô hình thăm dò riêng cho từng yếu tố khác (định trước, đề cương Phụ lục D.5):** hệ số của biến điều chỉnh trong mô hình chính KHÔNG là mối liên quan toàn phần của biến đó (sai lầm “Bảng 2”: hệ số của hiệp biến trong mô hình của phơi nhiễm dễ bị đọc nhầm thành mối liên quan toàn phần — vì vậy dùng mô hình riêng cho từng hiệp biến). Mỗi yếu tố một mô hình logistic thứ tự trên G1, chỉ điều chỉnh bộ biến nêu sau, KHÔNG điều chỉnh `thoigian_cho` và các biến nằm trên đường từ yếu tố đến hài lòng: `NoiCuTru` ~ `Tuoi` + `GioiTinh`; `KhoangCachNhaBV` ~ `Tuoi` + `GioiTinh` + `NoiCuTru`; `TrinhDoHocVan` ~ `Tuoi` + `GioiTinh`; `ThuNhapHoGD` ~ `Tuoi` + `GioiTinh` + `NoiCuTru` + `TrinhDoHocVan` + `NgheNghiep`; `CoBHYT` ~ `Tuoi` + `GioiTinh` + `NoiCuTru` + `TrinhDoHocVan` + `NgheNghiep` + `ThuNhapHoGD`; `SoLanKham12Thang` ~ `Tuoi` + `GioiTinh` + `NoiCuTru` + `KhoangCachNhaBV` + `CoBHYT` + `suckhoe_tudanhgia`. Cùng quy tắc của mô hình chính về sai số chuẩn vững theo chùm `ma_ban_kham`, kiểm định proportional odds, complete-case (chính) và MICE (độ nhạy). Mức có < 20 quan sát được gộp TRƯỚC khi xem kết cục, chỉ theo phân bố của chính biến: `TrinhDoHocVan` mức 1 vào 2, mức 7 vào 6; `NgheNghiep` vào mức 9 “khác”. Ngân sách tham số: mô hình học vấn 8; lớn nhất (`CoBHYT`) 21 trước khi gộp mức. Báo cOR + KTC 95%, nhãn THĂM DÒ, không hiệu chỉnh đa so sánh, không dùng để kết luận (đề cương Bảng 3.6 phần B; Bảng 2c dưới).  
- **Biến trung gian — KHÔNG hiệu chỉnh trong mô hình chính (tránh over-adjustment):** `xacnhan_kyvong`; phân tích vai trò trung gian là thăm dò định trước, báo cáo riêng. `chenh_kyvong` (= `kyvong_thoigiancho` − `thoigian_cho`) chỉ là biến phái sinh mô tả (đề cương Bảng 3.1), KHÔNG phải biến trung gian và không vào mô hình nào (lý do ở mục thăm dò dưới).  
- **Biến sau-khám KHÔNG hiệu chỉnh:** `co_cls`, `so_quay_buoc` xảy ra sau khi gặp bác sĩ — chỉ dùng mô tả/thăm dò (đề cương Phụ lục D.3).  
- **Phương pháp chọn biến:** đưa vào TOÀN BỘ tập forced-in đồng thời (không stepwise, không sàng lọc p đơn biến). Trần số tham số theo cỡ mẫu: n ≥ 104 + p (tuyến tính); logistic thứ cấp: hợp lý cực đại khi ≥ 10 biến cố/tham số, Firth khi < 10 (§2); không dùng mô hình rút gọn bộ biến theo dữ liệu (ngoài quy tắc bỏ biến thưa định trước của `co_hen_gio`, `uu_tien_kham` — chỉ theo phân bố của chính biến, trước khi xem kết cục). Mô hình chính không có số hạng tương tác (số hạng thời gian chờ × quân/dân của đề cương v1.0 đã gỡ bỏ vì không thu thập `doituong_qd`); tương tác thăm dò định trước `thoigian_cho` × `kyvong_thoigiancho` trình bày riêng (mục thăm dò dưới).  
- **Biến cố hiếm (số biến cố dưới 10 lần số tham số của mô hình):** hồi quy logistic Firth (logistf) với KTC 95% bootstrap theo cụm bàn khám — áp cho mọi phân tích nhị phân của SAP (hồi quy nhị phân thứ cấp ở §2 và kịch bản nhị phân ở §9), dùng cả khi tách biệt hoàn toàn; Firth không ước lượng được ⇒ chỉ báo tỷ lệ và KTC 95% Wilson trên cỡ mẫu hiệu dụng (§3). Dòng này ghi lại đúng lựa chọn đã có ở §2 (Heinze & Schemper 2002, PMID 12210625); nghiên cứu không có kết cục tổn hại (§2). Cách tính đến gom cụm khi dùng Firth (sửa đổi số 6, chọn ngày 30/11/2026): KTC hợp lý có phạt của Firth coi mọi người bệnh là độc lập, trong khi mọi mô hình của SAP hiệu chỉnh gom cụm theo `ma_ban_kham`; vì vậy ước lượng điểm là hệ số Firth trên toàn bộ dữ liệu, còn KTC 95% là KTC bootstrap theo cụm — lấy mẫu lại cả bàn khám có hoàn lại 1.000 lần (hạt giống §10), khớp lại Firth trên mỗi mẫu, lấy bách phân vị 2,5% và 97,5% — cùng cách §4 dùng cho mô hình tỷ số chênh tương xứng một phần (Field & Welsh 2007, doi:10.1111/j.1467-9868.2007.00593.x); p hai phía bằng 2 × (k + 1) ÷ (số lần lặp dùng được + 1), k là số lần lặp có hệ số ở phía kia của 0. Hơn 5% lần lặp không hội tụ ⇒ không báo KTC bootstrap (KTC trên các lần lặp còn lại bị chọn lọc), chỉ báo tỷ lệ và KTC 95% Wilson (§3). KTC hợp lý có phạt không hiệu chỉnh cụm chỉ báo kèm để tham chiếu, không dùng để kết luận. Quy tắc theo số bàn khám thực tế: từ 15 bàn khám trở lên dùng đúng cách trên, báo số bàn khám thực tế và ghi ở phần hạn chế rằng mô phỏng theo thiết kế đề tài đo được độ phủ KTC 95% từ 0,927 đến 0,950 (có thể thấp hơn danh nghĩa khoảng 2 điểm phần trăm khi ít bàn khám hoặc ICC cao); dưới 15 bàn khám (cùng ngưỡng §4 chuyển sang mô hình hệ số chặn ngẫu nhiên, và ngoài vùng đã mô phỏng) thì kết quả Firth của kết cục nhị phân chỉ báo là phân tích thăm dò, không dùng để kết luận xác nhận — công cụ G6 tự gắn nhãn «THĂM DÒ» khi số cụm dưới 15. Căn cứ chọn: y văn nêu trên và mô phỏng của hệ theo đúng thiết kế đề tài (300 bộ dữ liệu × 1.000 mẫu bootstrap mỗi kịch bản, 15–50 bàn khám, EPV ≈ 3: độ phủ KTC 95% của bootstrap theo cụm 0,927–0,950, của sandwich CR1 + t(G−1) 0,913–0,937, không lần lặp bootstrap nào hỏng; `G4_MO_PHONG_FIRTH_CUM_20261130_hai-long-benh-nhan-C1a-BVQY175.md`); thống kê viên xác nhận khi ký sửa đổi SAP.  
- **Giả định:** proportional odds (Brant/log-likelihood theo ranh giới cắt) — vi phạm → partial proportional odds/generalized ordered logit; đa cộng tuyến VIF/GVIF > 10 → xử lý; phi tuyến exposure (RCS 3 nút/phân vị); hiệu chuẩn; nhánh tuyến tính nhạy cảm: phần dư + robust HC3 + Cook's distance (không loại tùy tiện); nhánh logistic nhị phân thứ cấp: Box–Tidwell + calibration plot.  

- **Phân tích thăm dò định trước — vai trò trung gian của đánh giá dịch vụ so với mong đợi (đề cương 2.6.6 và Phụ lục D.3; G1 sai lệch «Nhiễu do tình trạng sức khỏe và kỳ vọng»):** biến trung gian DUY NHẤT là `xacnhan_kyvong` (câu 12, «so với mong đợi»). `chenh_kyvong` (= `kyvong_thoigiancho` − `thoigian_cho`, `_bien-phai-sinh.csv`) KHÔNG dùng làm biến trung gian: với M = K − X, mô hình kết cục chứa X và M chỉ là tham số hoá lại mô hình chứa X và K (β_X·X + β_M·(K − X) = (β_X − β_M)·X + β_M·K); khi cố định X thì M chỉ còn biến thiên theo K (biến trước phơi nhiễm, D.3), nên «tác động gián tiếp» ước lượng được chỉ là −β_M, tức mối liên quan của kỳ vọng với hài lòng, không phải cơ chế trung gian (giả định nhận diện trung gian — «sequential ignorability»: Tingley 2014, doi:10.18637/jss.v059.i05). Biến trước phơi nhiễm để thăm dò: `kyvong_thoigiancho`, `lydo_chon_theoyeucau`. KHÔNG đưa vào mô hình chính; trình bày riêng, không suy nhân quả. Phương pháp ước lượng trung gian (PI chọn 15/11/2026 — phiếu đề xuất C1, phương án A; thống kê viên xác nhận khi ký SAP): trung gian nhân quả dựa trên hồi quy theo khung phản thực (Tingley 2014, doi:10.18637/jss.v059.i05) — mô hình biến trung gian logistic thứ tự cho `xacnhan_kyvong` theo thời gian chờ + bộ hiệu chỉnh D.1; mô hình kết cục logistic thứ tự (`MASS::polr`, cùng dạng mô hình chính) gồm thời gian chờ + `xacnhan_kyvong` + bộ hiệu chỉnh D.1; ước lượng tác động gián tiếp tự nhiên và trực tiếp tự nhiên kèm KTC 95% bằng mô phỏng quasi-Bayes (thuật toán mô phỏng quasi-Bayes mô tả trong Tingley 2014, thực hiện bằng mã R của hệ với `MASS::polr` và `MASS::mvrnorm`, 1.000 lần mô phỏng, hạt giống §10; đại lượng ước lượng là chênh xác suất hài lòng (G1 ≥ 4) khi thời gian chờ tăng 15 phút so với giá trị quan sát của từng người; biến trung gian ở dạng số 1–5 trong mô hình kết cục; báo tác động gián tiếp, trực tiếp, tổng và tỷ lệ trung gian kèm KTC 95% bách phân vị); phân tích độ nhạy với nhiễu không đo giữa biến trung gian và kết cục (Smith & VanderWeele 2019, PMID 31348008) (thu nhỏ dần hệ số của biến trung gian trong mô hình kết cục còn 75%, 50%, 25%, 0% và tính lại tác động gián tiếp); gom cụm theo bàn khám KHÔNG được tính trong ước lượng trung gian ⇒ KTC có thể hẹp hơn thực tế — nêu là hạn chế [CẦN THỐNG KÊ VIÊN XÁC NHẬN khi ký SAP: giữ mô phỏng quasi-Bayes của hệ (KTC không tính gom cụm) hay chuyển sang bootstrap phi tham số lấy mẫu lại theo cụm bàn khám; lưu ý với biến trung gian và kết cục cùng là `polr`, gói `mediation` chỉ ước lượng được bằng bootstrap phi tham số — Tingley 2014, Bảng 1]. **Tương tác thăm dò định trước — kỳ vọng về thời gian chờ như yếu tố điều chỉnh:** mô hình chính + `kyvong_thoigiancho` (mỗi 15 phút) + số hạng `thoigian_cho` × `kyvong_thoigiancho`; báo hệ số tương tác + KTC 95% và cOR của `thoigian_cho` (mỗi 15 phút) tại tứ phân vị 25, 50, 75 của `kyvong_thoigiancho`; phiếu có `kyvong_thoigiancho` = 998 không vào phân tích này và số phiếu đó được báo; sai số chuẩn vững theo chùm `ma_ban_kham` như mô hình chính. Dữ liệu cắt ngang không xác lập trình tự thời gian (Goldsmith 2018, PMID 27647810) ⇒ trình bày là thăm dò; báo cáo theo AGReMA bản ngắn cho phân tích trung gian thứ cấp (Lee 2021, PMID 34546296)  

### §6 DỮ LIỆU THIẾU

- **Chiến lược (đề cương 2.6.6, «Dữ liệu thiếu»):** phân tích CHÍNH là complete-case khi tỷ lệ thiếu rất thấp (< 5%); MICE (m ≥ 20, pmm, quy tắc Rubin) CHỈ cho biến nền/phơi nhiễm khi MAR hợp lý và tỷ lệ thiếu đáng kể — vai trò phân tích nhạy cảm. KHÔNG nội suy trực tiếp biến kết cục; không mean substitution/LOCF.  
- **Giả định:** MAR — đánh giá tính hợp lý theo bối cảnh thu thập; mô tả tỷ lệ + mẫu hình thiếu theo biến, so sánh đặc điểm nhóm có/không thiếu (không thể khẳng định MAR/MNAR chỉ bằng dữ liệu quan sát).  
- **Biến đưa vào mô hình imputation:** toàn bộ biến của mô hình phân tích (exposure + tập forced-in ở §5) + kết cục `G1` đưa vào LÀM PREDICTOR (không tự nội suy outcome) + biến phụ trợ liên quan cơ chế thiếu.  
- **Ba mã thiếu tách riêng (mục 2.6.1.2 đề cương):** 7 = không áp dụng (loại cả tử số LẪN mẫu số) · 8 = không biết/không nhớ · 9 = không trả lời (loại tử số, tính là "thiếu"). Điểm lĩnh vực chỉ tính khi ≥ 80% mục ÁP DỤNG có điểm hợp lệ.  
- **Phân tích hoàn chỉnh (complete case):** báo cáo song song với MI  

### §7 PHÂN TÍCH NHÓM NHỎ (Subgroup Analysis)

- **Nhóm nhỏ tiền định:** KHÔNG CÓ ở phiên bản hiện tại (Phụ lục A đề cương, dòng «Phân nhóm») — phân nhóm theo đối tượng quân/dân của đề cương v1.0 đã gỡ bỏ vì biến `doituong_qd` không được thu thập. Muốn thêm một phân nhóm định trước, phải bổ sung tại Phụ lục A đề cương KÈM lý do trên DAG, TRƯỚC khi khóa SAP và mở dữ liệu.  
- **Kiểm định tương tác:** mô hình chính không có số hạng tương tác; có một tương tác thăm dò định trước `thoigian_cho` × `kyvong_thoigiancho` (§5); mọi tương tác khác chạy sau này dùng interaction term và gắn nhãn thăm dò  
- **Cảnh báo:** mọi phân tích phân nhóm/tương tác chỉ diễn giải thăm dò (exploratory)  

### §8 ĐA SO SÁNH

- **Điều chỉnh:** KHÔNG áp FDR/Holm cho bảng đơn biến (Bảng 3.5 đề cương — chỉ vai trò mô tả, không phải bước lọc; đề cương 2.6.6, «Đa so sánh»). Kết cục chính duy nhất giữ α = 0,05; kết luận dựa vào mô hình đa biến chính + effect size + KTC 95% (nguyên tắc "cấm p đơn độc", đề cương 2.6.6, «Nguyên tắc chung»).  
- **Kết cục được coi là kết cục chính:** chỉ 1 (`G1`)  

### §9 PHÂN TÍCH ĐỘ NHẠY (đề cương 2.6.6, định trước)

- Complete-case (chính) vs MICE cho biến nền/phơi nhiễm  
- Hồi quy tuyến tính trên G1 coi liên tục, sai số chuẩn robust HC3 — song song mô hình chính, không chi phối kết luận  
- Partial proportional odds/generalized ordered logit nếu vi phạm proportional odds  
- Kết cục nhị phân G1 ≥ 4/5 (logistic) song song, cùng bộ biến điều chỉnh của mô hình chính; hợp lý cực đại khi ≥ 10 biến cố/tham số, Firth (`logistf`, KTC 95% bootstrap theo cụm bàn khám như §5) khi < 10 hoặc khi separation; Firth không ước lượng được → chỉ báo tỷ lệ + KTC (§2)  
- Có/không điểm ảnh hưởng (điểm ảnh hưởng là phiếu có khoảng cách Cook > 4/n trong hồi quy tuyến tính tương ứng — G1 coi liên tục, cùng bộ biến, nhánh tuyến tính nhạy cảm §5; chạy lại mô hình chính không có các phiếu đó và báo số phiếu bị bỏ; không có “mô hình rút gọn”: mọi kịch bản giữ nguyên bộ biến điều chỉnh của mô hình chính sau quy tắc bỏ biến thưa §5, trừ hai kịch bản ngay dưới và kịch bản chỉ người không được hẹn trước giờ khám, nơi `co_hen_gio` là hằng số nên được bỏ)  
- **Thay `co_yeucau_bacsi` bằng `duoc_dung_bacsi`** (đặc tả mô hình chính của SAP 1.5) — đo mức thay đổi cOR khi điều chỉnh một biến có thể chịu ảnh hưởng của thời gian chờ; không thay ước lượng chính  
- **Mô hình chính bổ sung `TrinhDoHocVan`** (gộp mức như mục thăm dò §5) — đánh giá nhiễu tồn dư do học vấn, biến có đường gây nhiễu hợp lý (đề cương Phụ lục D.2)  
- **Loại phiếu có hỗ trợ ghi** (`mode_tra_loi` = 2/3), chạy lại trên tập tự điền (`mode_tra_loi` = 1), so sánh chiều và độ lớn cOR  
- **Chỉ người không được hẹn trước giờ khám** (`co_hen_gio` = 2): chạy lại mô hình chính, bỏ `co_hen_gio` khỏi bộ hiệu chỉnh — ở nhóm này khoảng từ lấy số đến khi vào khám đúng là thời gian chờ trải nghiệm  
- Mô hình thứ tự hệ số chặn ngẫu nhiên theo `ma_ban_kham` (đối chiếu sai số chuẩn chùm)  
- Có/không trọng số hậu phân tầng (quy tắc §4): Mục tiêu 1 — bản không phải phân tích chính chạy song song; Mục tiêu 2 — mô hình CÓ trọng số `svyolr` khi quy tắc kích hoạt  
- Ước lượng theo thiết kế (đề cương 2.6.6, kịch bản (5)): chùm `ma_ban_kham` + hậu phân tầng ngày × khung giờ (`postStratify`) — KHÔNG khai `strata =` vì bàn khám không lồng trong tầng (khai `nest = TRUE` tách mỗi bàn thành PSU bàn × tầng, làm sai số chuẩn hẹp giả)  
- Phi tuyến exposure: restricted cubic spline 3 nút / phân tích theo phân vị thời gian chờ  
- **Thời gian chờ hiệu dụng** (`thoigian_cho_hieudung`, Phòng CNTT/QLCL tính từ HIS theo quy tắc ở đề cương 2.6.4.3: giờ gọi vào buồng khám trừ mốc muộn nhất của giờ lấy số, giờ khoa gọi người bệnh đầu tiên của buổi và giờ hẹn nếu HIS có ghi; trừ thời lượng nghỉ trưa với lượt chờ vắt qua): thay `thoigian_cho` trong mô hình chính, giữ nguyên bộ biến hiệu chỉnh, báo cOR mỗi 15 phút  
- **Loại các lượt có cờ cấu trúc giờ làm việc** (`layso_truoc_giokham` = 1 hoặc `cho_qua_nghitrua` = 1): chạy lại mô hình chính trên các lượt còn lại  
- Quy tắc gộp mức G1 khi lệch trần (mức < 20 quan sát, gộp 1→2→3, mức 5 không gộp, không dưới 3 mức; bảng 5 mức gốc vẫn in đủ)  
- **Tập phân tích mở rộng:** mọi phiếu có G1, không áp ngưỡng (2) và (3) của `PhieuHopLe` — tính lại tỷ lệ hài lòng chung (Mục tiêu 1) và cOR thời gian chờ (Mục tiêu 2), so với kết quả trên phiếu hợp lệ  
- **Phân tích giới hạn cho người bỏ về trước khi khám (định trước, v1.4; DP-G1-1/DP-G1-2 phương án (i)):** f = số lượt bỏ về ÷ tổng số lượt lấy số trong kỳ thu thập (HIS, số liệu tổng hợp không định danh; Bảng 3.8 đề cương)  
  - Mục tiêu 1: báo khoảng giới hạn của tỷ lệ hài lòng trên toàn bộ lượt lấy số [p̂·(1 − f); p̂·(1 − f) + f] — giới hạn dưới coi mọi người bỏ về là chưa hài lòng, giới hạn trên coi là hài lòng; p̂ là tỷ lệ chính (§3); báo kèm, không thay ước lượng chính  
  - Mục tiêu 2: so sánh trung vị [IQR] thời gian chờ của nhóm bỏ về với nhóm được khám — mô tả (HIS chỉ cung cấp số liệu tổng hợp của nhóm bỏ về, không kiểm định); nhóm bỏ về chờ lâu hơn rõ ⇒ bàn luận khả năng cOR của mô hình chính bị kéo về 1  

### §10 PHẦN MỀM + SEED

- **Phần mềm:** Python 3.14 (statsmodels, pandas, numpy) qua công cụ phân tích của hệ thống (`tools/run_stats_analysis.py`, `statsmodels.OrderedModel` cho mô hình chính §4) cho thống kê mô tả, độ tin cậy, tương quan, mô hình logistic thứ tự chính và các mô hình hồi quy phụ; R ≥ 4.3 cho các phân tích cần gói chuyên dụng liệt kê dưới đây (đề cương 2.6.6); phiên bản thực chạy ghi trong nhật ký phân tích  
- **Kiểm tra chéo:** trước khi báo cáo, mô hình chính được chạy lại độc lập bằng phần mềm thứ hai trên cùng cơ sở dữ liệu đã khoá — R (`ordinal::clm`, sai số chuẩn vững theo chùm `sandwich::vcovCL`) và IBM SPSS Statistics (PLUM) khi sẵn có (`tools/kiem_cheo_g6.py`); chênh lệch vượt sai số làm tròn được truy nguyên và giải quyết trước khi báo cáo; báo cáo đối chiếu lưu cùng gói tái lập (đề cương 2.6.6)  
- **Packages:** `psych` (tương quan polychoric, phân tích song song, phân tích nhân tố khám phá) và `lavaan` (phân tích nhân tố khẳng định, WLSMV) cho đề cương 2.6.1.3; `MASS` (`polr`, `mvrnorm`) cho mô phỏng quasi-Bayes của phân tích thăm dò trung gian §5 (thuật toán mô phỏng quasi-Bayes mô tả trong Tingley 2014, thực hiện bằng mã R của hệ, không qua gói `mediation` — xem ghi chú cho thống kê viên ở §5; PI chọn phương án A, 15/11/2026); `stats`, `car`, `rms`, `logistf`, `mice` (mô hình phụ trợ); `MASS::polr` / `rms::orm` / `ordinal::clm` (kiểm tra chéo mô hình chính và các biến thể của mô hình thứ tự); `brant`, `VGAM`, `ordinal` (kiểm định & mở rộng proportional odds); `sandwich` + `lmtest` (sai số chuẩn vững theo chùm `vcovCL`); `survey` ≥ 4.5 (DE/n hiệu dụng `deff = "replace"`, hậu phân tầng `postStratify`, `svyolr`; phiên bản chính xác ghi bằng `sessionInfo()` khi chạy)  
- **Random seed:** `set.seed(20260830)` — giá trị ĐỀ XUẤT của bản nháp, dùng chung cho MICE/bootstrap/chia đôi mẫu EFA-CFA; chủ nhiệm/nhà thống kê xác nhận hoặc thay giá trị khi ký (đề cương 2.6.1.3: hạt giống ngẫu nhiên ghi trong kế hoạch phân tích)  

### §11 DUMMY TABLES (Khung bảng kết quả)

> Mọi bảng và hình dưới đây khi công bố áp quy tắc bảo mật ở §3: mức hoặc nhóm có dưới 5 người được gộp trước khi công bố.

**Bảng 1, Đặc điểm nền (khung — bản đầy đủ là Bảng 3.1 đề cương, n = 1000, một mẫu không chia nhóm):**
| Biến | Toàn mẫu |
|---|---|
| Tuổi (năm), TB ± SD | ___ ± ___ |
| Giới nữ, n (%) | ___ (___) |
| Nơi cư trú thành thị, n (%) | ___ (___) |
| Có BHYT còn hiệu lực, n (%) | ___ (___) |
| Lý do khám (4 nhóm + khác), n (%) | ___ |
| Khung giờ khám (4 khung), n (%) | ___ |
| Ngày trong tuần, n (%) | ___ |
| Được xếp diện ưu tiên thứ tự khám, n (%) | ___ (___) |
| Tự đánh giá sức khỏe (5 mức), n (%) | ___ |
| Có yêu cầu bác sĩ cụ thể, n (%) | ___ (___) |
| Được khám đúng bác sĩ đã yêu cầu, n (%) | ___ (___) |
| Được hẹn trước một giờ khám cụ thể, n (%) | ___ (___) |
| Thời gian chờ khám (phút), trung vị [IQR] | ___ [___–___] |

**Bảng 2, Kết cục chính (khung — bản đầy đủ là Bảng 3.4 và phần A Bảng 3.6 đề cương):**
| Kết cục | Kết quả | 95%CI |
|---|---|---|
| Phân bố G1 theo 5 mức, n (%) | ___ | — |
| Tỷ lệ hài lòng chung (G1 ≥ 4/5), % | ___ | ___–___ (Wilson, n hiệu dụng) |
| cOR thời gian chờ mỗi 15 phút (mô hình thô) | ___ | ___–___ |
| cOR thời gian chờ mỗi 15 phút (mô hình chính, hiệu chỉnh đủ tập forced-in) | ___ | ___–___ |

> Chỉ trình bày cOR của thời gian chờ; KHÔNG trình bày cOR của các biến điều chỉnh như “yếu tố liên quan” — trong mô hình của phơi nhiễm, hệ số của hiệp biến không phải ước lượng mối liên quan toàn phần (sai lầm “Bảng 2”). Mối liên quan của các yếu tố khác lấy từ mô hình riêng (§5, Bảng 2c). Biểu đồ đi kèm chỉ vẽ cOR của thời gian chờ ở mô hình thô, mô hình chính và các kịch bản độ nhạy §9 ước lượng cOR.

**Bảng 2b, Gom cụm và trọng số của tỷ lệ hài lòng chung (§3, §4):**
| Chỉ số | Giá trị |
|---|---|
| Số bàn khám K; CV cỡ chùm thực tế | ___; ___ |
| ICC thực tế; DE theo ICC (Rutterford 2015) | ___; ___ |
| DE thiết kế (tuyến tính hoá, chặn dưới 1); n hiệu dụng (đã hiệu chỉnh bậc tự do) | ___; ___ |
| KTC 95% Wilson giả định độc lập | ___–___ |
| Quy tắc trọng số §4 kích hoạt? (tầng lệch lớn nhất, %) | Có/Không (___) |
| Tỷ lệ có trọng số · không trọng số, KTC 95% Wilson n hiệu dụng | ___ (___–___) · ___ (___–___) |
| cOR thời gian chờ có trọng số `svyolr` (độ nhạy) | ___ (___–___) |

**Bảng 2c, Phân tích thăm dò định trước (§5) — bản đầy đủ là phần B và C Bảng 3.6 đề cương:**
| Phân tích | Ước lượng | 95%CI |
|---|---|---|
| cOR của từng yếu tố trong mô hình riêng (`NoiCuTru`, `KhoangCachNhaBV`, `TrinhDoHocVan`, `ThuNhapHoGD`, `CoBHYT`, `SoLanKham12Thang`; bộ điều chỉnh ở §5) | ___ | ___–___ |
| Trung gian qua `xacnhan_kyvong`: tác động gián tiếp; tác động trực tiếp | ___; ___ | ___–___; ___–___ |
| Tương tác `thoigian_cho` × `kyvong_thoigiancho`: hệ số tương tác; cOR của `thoigian_cho` tại tứ phân vị 25, 50, 75 của `kyvong_thoigiancho` | ___; ___ | ___–___ |

### §12 ALPHA + ĐỘ CHÍNH XÁC (cỡ mẫu theo sai số cho phép)

- **Alpha (two-sided):** 0.05 — độ tin cậy 95%  
- **Tỷ lệ ước lượng (p):** 0.5  
- **Sai số tuyệt đối cho phép (d):** ±0.05  
- **Cỡ mẫu:** N = 1000  
- **Power:** kết cục chính không dùng — cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả thuyết; mục tiêu phụ xem dòng «Lực cho mục tiêu phụ»  
- **Giả thuyết mục tiêu phụ (định trước, gate_params.G0.hypothesis_secondary):** MT2: H0: OR chung = 1; H1: OR chung ≠ 1, hai phía, α = 0,05; mô hình logistic thứ tự là mô hình chính; lực theo Whitehead ở n hiệu dụng khoảng 612 (850 phiếu phân tích ÷ DE 1,39, CV cỡ chùm 0,14; độ nhạy CV 1,0: khoảng 478)  
- **Lực cho mục tiêu phụ:** Mục tiêu 2 (hồi quy logistic thứ tự (tỷ số chênh tương xứng) — Whitehead 1993): với N = 1000, α = 0.05 hai phía, lực 80%, OR nhỏ nhất phát hiện được cho mỗi 15 phút thời gian chờ là 1.09–1.20 (chiều giảm 0.84–0.92) ở n hiệu dụng ≈ 612 (sau 150 phiếu dự phòng hỏng, ÷ DE 1.39); chưa gom cụm 1.07–1.15. Giả định phân bố kết cục, ĐLC phơi nhiễm và R² tính lại khi có số liệu khảo sát thử và HIS (G3 A4 PHẦN 2c); độ nhạy CV 1,0 (DE 1.78, n hiệu dụng ≈ 478): 1.10–1.22 (chiều giảm 0.82–0.91; sửa đổi số 1 — cận trên 1,2248, trước ghi 1.23)  
- **Định nghĩa N cho dòng lực ở trên:** N = 1.000 phiếu hợp lệ (§1); dòng lực tính THẬN TRỌNG như thể chỉ 850 phiếu phân tích được (giả định thêm 15% phiếu hỏng/thiếu biến trong 1.000 phiếu). Đủ 1.000 phiếu hợp lệ thì n hiệu dụng ≈ 720 (1.000 ÷ DE 1,39) và lực cao hơn.  
- **Tỷ lệ bỏ cuộc dự kiến:** 0.15  
- **Hiệu ứng thiết kế (DE):** 1.38784 — cỡ cụm không đều, DE = 1 + ((CV² + 1)·m − 1)·ICC (Rutterford, Copas & Eldridge 2015, phương trình (17), doi:10.1093/ije/dyv113, PMID 26174515); độ nhạy CV 1,0: DE 1,78  
- **ICC:** 0.02  
- **Cỡ cụm trung bình (m):** 20  
- **Hệ số biến thiên cỡ cụm (CV):** 0.14 — ước của chủ nhiệm 25/10/2026 (60–100 lượt/bàn/ngày, coi phân bố đều ⇒ CV ≈ 0,14; bác sĩ vai thống kê viên chọn phương án A); CV 1,0 giữ làm phân tích độ nhạy; đối chiếu CV thật từ HIS theo bàn trước khi thu mẫu (cập nhật theo thủ tục sửa đổi nếu khác)  
- **N tối thiểu theo thống kê (G3):** 630 (đã cộng 15% không trả lời; độ nhạy CV 1,0: 808) ≤ N kế hoạch 1000  

---

## PHẦN 4, THAY ĐỔI SAU KHI KHÓA

| Ngày | Mô tả thay đổi | Loại | Người duyệt |
|---|---|---|---|
| 2026-10-26 | Phiên bản 1.3 → 1.4: CV cỡ chùm 1,0 → 0,14 (DE 1,39, N tối thiểu 630; CV 1,0 giữ làm độ nhạy); quần thể ước lượng = người đã khám xong; thêm phân tích giới hạn định trước cho người bỏ về (§9); ghi giả thuyết mục tiêu phụ MT2 (§12); §1 tách luật loại phiếu `PhieuHopLe` khỏi tiêu chí loại người, đúng mục 4.3.2 đề cương; §1/§12 ghi một định nghĩa N (phiếu hợp lệ). Kết cục chính, mô hình chính, ngưỡng hài lòng KHÔNG đổi. Thực hiện TRƯỚC khi có bất kỳ số liệu nào | SAP AMENDMENT (tiền định — chưa xem dữ liệu) | Quyết định của bác sĩ 25/10/2026 (hội đồng G1); chờ thống kê viên ký lại G4 |

> **Quy tắc:** Mọi thay đổi sau khi ký → phân loại TIỀN ĐỊNH / THĂM DÒ / SAP AMENDMENT.  
> Không được thay đổi kết cục chính hoặc mô hình chính sau khi xem dữ liệu.

---

## PHẦN 5, SAP LOCK CERTIFICATE (DRAFT, CHỜ KÝ)

```
╔══════════════════════════════════════════════════════════════╗
║ SAP LOCK CERTIFICATE, PHIÊN BẢN 1.4 ║
╠══════════════════════════════════════════════════════════════╣
║ Đề tài : hai-long-benh-nhan-C1a-BVQY175 ║
║ Ngày soạn : 2026-07-31 ║
║ Cỡ mẫu : N = 1000 ║
║ Alpha : 0.05 (độ tin cậy 95%) ║
║ Sai số d : ±0.05 (p = 0.5) ║
║ KQ chính : G1 hài lòng chung (thứ hạng 1-5), logistic thứ tự ║
║ Phân tích : phiếu hợp lệ (3 ngưỡng loại), cụm ma_ban_kham ║
╠══════════════════════════════════════════════════════════════╣
║ TRẠNG THÁI: DRAFT, CHỜ KÝ ║
╠══════════════════════════════════════════════════════════════╣
║ Chủ nhiệm đề tài: _________________________ Ngày: ___/___/ ║
║ Đồng tác giả: _________________________ Ngày: ___/___/ ║
╚══════════════════════════════════════════════════════════════╝
  → Hợp đồng SAP máy đọc: G4_SAP_CONTRACT_hai-long-benh-nhan-C1a-BVQY175.json · sha256 7fd5c1f32829bdb72cb62d01245999013f8a95c14a27f4ec366d4d2dee72b2b2

 → Sau khi ký: scan + lưu vào exports/<study>/G4_SAP_SIGNED.pdf
 → Cung cấp ngày ký → hệ thống ghi G4_STATUS: LOCKED
 → Chỉ sau khi G4=LOCKED mới được xem dữ liệu (G5→G6)
```

---

## PHẦN 6, TIÊU CHÍ QUA CỔNG G4 + CƠ CHẾ MỞ KHÓA

**Để G4=LOCKED:**
1. Bác sĩ điền TẤT CẢ [CẦN...] trong SAP §2 (kết cục) và §5 (covariates)
2. Bác sĩ ký SAP Lock Certificate (Phần 5)
3. Cung cấp ngày ký cho hệ thống
4. Hệ thống ghi: `G4_STATUS: LOCKED` vào checkpoint

**Chỉ sau G4=LOCKED:**
- Mới được mở dữ liệu (G5)
- Mới được chạy phân tích chính (G6)
- Mọi phân tích trước G4=LOCKED bị coi là 'thăm dò'

---
*Cần bác sĩ kiểm chứng. SAP này chỉ có hiệu lực pháp lý sau khi được ký.*