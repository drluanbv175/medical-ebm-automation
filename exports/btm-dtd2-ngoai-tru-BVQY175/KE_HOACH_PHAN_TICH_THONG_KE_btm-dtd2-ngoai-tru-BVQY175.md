# KẾ HOẠCH PHÂN TÍCH THỐNG KÊ

| Mục | Nội dung |
|---|---|
| Tên đề tài | Thực trạng phát hiện và điều trị bảo vệ thận ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú tại Bệnh viện Quân y 175 theo KDIGO 2022, KDIGO 2024 và ADA 2026 |
| Mã nghiên cứu | `btm-dtd2-ngoai-tru-BVQY175` |
| Thiết kế | Nghiên cứu cắt ngang mô tả trên hồ sơ bệnh án điện tử, có phân tích yếu tố liên quan thăm dò |
| Chuẩn báo cáo | STROBE và RECORD |
| Phiên bản | 1.0, ngày 22/12/2026 |
| Trạng thái | Xác định trước khi có số liệu; chờ Hội đồng Y đức Bệnh viện Quân y 175 phê duyệt cùng đề cương |
| Căn cứ | Đề cương phiên bản 1.0; bảng biến số và mã hoá (Phụ lục D của đề cương); quy trình trích hồ sơ của đề tài, phiên bản 1.3 |

Ba mục tiêu của đề tài được viết tắt là MT1 (thực trạng phát hiện), MT2 (thực trạng điều trị bảo vệ thận) và MT3 (yếu tố liên quan với việc không được xét nghiệm đủ, thăm dò).

## 1. Quần thể phân tích

- **Quần thể chính:** mọi hồ sơ có `du_tieu_chuan` = 1, chọn theo thứ tự ngẫu nhiên từ khung mẫu eHospital (quy trình trích hồ sơ của đề tài). Không tính các hồ sơ tập trích (10 hồ sơ; tối đa 20 nếu phải trích thử vòng hai theo quy trình trích hồ sơ của đề tài).
- **Cỡ mẫu cuối:** N = 385 (độ tin cậy 95%, sai số tuyệt đối d = ±0,05)
- **Tiêu chí nhận:** từ 18 tuổi tại lượt khám đầu tiên năm 2026; có mã ICD-10 E11 (chẩn đoán chính hoặc kèm theo) ở ít nhất một lượt khám ngoại trú tại Khoa Khám bệnh BVQY175 từ 01/01/2026 đến 31/12/2026; có từ 2 lượt khám ngoại trú tại Khoa Khám bệnh trong cùng cửa sổ.
- **Tiêu chí loại:** đang lọc máu hoặc đã ghép thận (Z49, Z99.2, Z94.0, T86.1 hoặc chỉ định lọc máu); có thai trong cửa sổ (chương O, Z33); có mã E10, E12 hoặc E13 ở bất kỳ lượt khám nào; trùng người đã có trong mẫu. Người chỉ có mã E14 không vào khung mẫu, chỉ được đếm trong sơ đồ chọn.
- **Quần thể con theo từng kết cục:**
  - kết cục chính và MT3: toàn bộ N;
  - Phụ 1 (phân loại BTM): người được xét nghiệm đủ (`xn_du` = 1) — mẫu số xác định không phụ thuộc kết quả xét nghiệm; người chỉ có creatinin hoặc chỉ có UACR được báo số người theo từng mức `phan_loai_btm`, riêng;
  - Phụ 2 (BTM chưa ghi nhận): người có `phan_loai_btm` = 2;
  - Phụ 3a (ACEi/ARB): người có `chi_dinh_raasi` = 1, trừ người có `ccd_raasi` = 1 (báo cáo riêng);
  - Phụ 3b (SGLT2i): người có `chi_dinh_sglt2i` = 1, trừ người có `ccd_sglt2i` = 1 (báo cáo riêng).
- **Sơ đồ chọn (STROBE, RECORD):** số người trong khung mẫu, số người chỉ có E14, số lượng hồ sơ đã mở, bị loại theo từng lý do (phần A của phiếu), hồ sơ tập và đưa vào phân tích; đếm riêng người bị loại vì chỉ có 1 lượt khám và so sánh tuổi, giới, nhóm đối tượng khám của nhóm này (ghi ở phần A của phiếu cho hồ sơ có `tc_2luot` = 0: `sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`) với mẫu nghiên cứu (sai lệch chọn do tiêu chí từ 2 lượt khám) — trình bày n (%) hoặc trung vị [khoảng tứ phân vị] hai nhóm cạnh nhau, chỉ mô tả.

## 2. Kết cục

- **Liên hệ với mục tiêu:** MT1 = kết cục chính + kết cục phụ 1 + kết cục phụ 2 · MT2 = kết cục phụ 3 · MT3 = kết cục phụ 4. Mỗi kết cục dưới đây ghi rõ mục tiêu nó trả lời.
- **Kết cục chính (MT1):** Được xét nghiệm đủ UACR và creatinin huyết thanh trong cửa sổ 12 tháng — biến `xn_du` nhận giá trị 1 khi trong 01/01–31/12/2026 có ít nhất một kết quả UACR dạng tỷ số và ít nhất một kết quả creatinin huyết thanh trong eHospital, nhận giá trị 0 khi thiếu một hoặc cả hai. Không thể thiếu dữ liệu (không có kết quả thì nhận giá trị 0).
- **Đơn vị / ngưỡng:** tỷ lệ phần trăm (%) kèm KTC 95%; UACR ngưỡng 30 mg/g (3 mg/mmol); eGFR (CKD-EPI 2021 không hệ số chủng tộc, PMID 34554658) ngưỡng 60 mL/phút/1,73 m²; tuổi trong phương trình là `tuoi` (tuổi tại lượt khám đầu tiên năm 2026; chênh với tuổi tại ngày xét nghiệm không quá 1 năm, eGFR lệch dưới 1%), creatinin µmol/L chia 88,4 để đổi sang mg/dL (`egfr_k`).
- **Kết cục phụ 1 (MT1):** phân loại BTM theo KDIGO 2024 (PMID 38490803) — `phan_loai_btm`: BTM xác nhận (2 kết quả eGFR < 60, hoặc 2 kết quả UACR ≥ 30 mg/g, cách nhau từ 90 ngày, tức `egfr_thap_xn` = 1 hoặc `alb_xn` = 1; kết quả bình thường của cùng dấu ấn nằm giữa hai lần bất thường không làm mất xác nhận), nghi BTM (có ít nhất 1 kết quả eGFR < 60 hoặc UACR ≥ 30 mg/g nhưng chưa xác nhận, kể cả khi hai dấu ấn bất thường ở hai lần đo khác nhau), không BTM (đủ xét nghiệm, mọi kết quả trong giới hạn); phân bố nhóm G (`nhom_g`: G1–G5, theo eGFR gần nhất) × nhóm A (`nhom_a`: A1–A3, theo UACR gần nhất).
- **Kết cục phụ 2 (MT1):** BTM chưa được ghi nhận — `btm_chua_ghi_nhan`: BTM xác nhận nhưng không có mã N18, E11.2, N08.3 ở bất kỳ lượt khám nào trong cửa sổ.
- **Kết cục phụ 3 (MT2):** điều trị bảo vệ thận ở người đủ chỉ định theo KDIGO 2022 (PMID 36272764) — (a) `dung_raasi` ở người có tăng huyết áp và albumin niệu đã xác nhận; (b) `dung_sglt2i` ở người có BTM xác nhận và eGFR gần nhất từ 20. “Đang dùng” là có đơn tại lượt khám cuối năm 2026.
- **Kết cục phụ 4 (MT3):** yếu tố liên quan với việc không được xét nghiệm đủ — biến phụ thuộc `khong_xn_du` = 1 − `xn_du`.
- **Kết cục an toàn:** không áp dụng (không can thiệp, không tiếp xúc người bệnh).

## 3. Thống kê mô tả

- Biến liên tục: trung bình ± SD nếu phân phối gần chuẩn, ngược lại trung vị [khoảng tứ phân vị]; quyết định theo biểu đồ và độ lệch, không theo kiểm định chuẩn.
- Biến phân loại: n (%), mẫu số ghi rõ ở từng dòng.
- Mọi tỷ lệ của kết cục (chính và phụ) trình bày kèm KTC 95% theo phương pháp khoảng điểm Wilson (Wilson score interval).
- Báo cáo số và tỷ lệ thiếu dữ liệu của từng biến (Bảng 1).
- Mô tả thời gian quan sát: phân bố số tháng từ lượt khám đầu đến 31/12/2026 (`thang_quan_sat`).
- **Độ tin cậy giữa hai người trích (chỉ số chất lượng dữ liệu, không phải kết cục nghiên cứu):** trên 39 hồ sơ trích lại (quy trình trích hồ sơ của đề tài, mục 7) và 10 hồ sơ bị loại được sàng lọc lại, so bản chụp của chủ nhiệm trước hoà giải với bản của người trích lại. (i) Mọi trường nhập tay: tỷ lệ đồng thuận tuyệt đối kèm KTC 95% Wilson; trường giá trị đồng thuận khi trùng khớp sau khi quy về cùng đơn vị; trường chọn nhiều so theo từng phương án. (ii) Biến phân loại chính `co_creat`, `co_uacr`, `xn_du`, `alb_khac`, `tha`, `ma_btm_ghi_nhan`, `dung_raasi`, `dung_sglt2i`, `ccd_raasi`, `ccd_sglt2i`, `phan_loai_btm`, `chi_dinh_raasi`, `chi_dinh_sglt2i` (biến phái sinh tính từ mỗi bản bằng cùng công thức `_bien-phai-sinh.csv`): kappa Cohen không trọng số kèm KTC 95% bootstrap bách phân vị (2.000 lần, hạt giống 20261028), tỷ lệ đồng thuận dương và âm, chỉ số tỷ lệ hiện mắc và chỉ số lệch (Feinstein và Cicchetti 1990, PMID 2348207; Cicchetti và Feinstein 1990, PMID 2189948; Byrt 1993, PMID 8501467); kappa không xác định khi cả hai người cùng một giá trị ở mọi hồ sơ — khi đó chỉ báo tỷ lệ đồng thuận. (iii) Biến đếm `so_lan_creat`, `so_lan_uacr`, `so_luot_kham`: ICC(2,1) — hai chiều ngẫu nhiên, đồng thuận tuyệt đối, một người đo — kèm KTC 95% (Koo và Li 2016, PMID 27330520), chênh trung bình và giới hạn đồng thuận 95% (Bland và Altman 1986, PMID 2868172). (iv) Ngưỡng: đồng thuận `xn_du` từ 95%; biến phân loại khác dưới 90% thì xem lại quy tắc trích. Không kiểm định giả thuyết; báo cáo theo GRRAS (Kottner 2011, PMID 21130355).

## 4. Phân tích chính (MT1 kết cục chính; kết cục phụ 1–2 cho MT1, phụ 3 cho MT2)

- **Phương pháp:** ước lượng tỷ lệ `xn_du` trên toàn bộ N kèm KTC 95% Wilson; không kiểm định giả thuyết (thiết kế theo độ chính xác). Không áp hiệu chỉnh quần thể hữu hạn ở phân tích chính, cho thống nhất với cách tính cỡ mẫu; báo thêm KTC có hiệu chỉnh quần thể hữu hạn như một thông tin phụ (Wilson trên cỡ mẫu hiệu dụng n·(N − 1)/(N − n), N là số người trong khung mẫu ghi ở Sổ khung mẫu, tệp `so_khung_mau.csv`, dòng `N_khung_mau`).
- **Quần thể:** toàn bộ hồ sơ đủ tiêu chuẩn (mục 1).
- **Trình bày:** tỷ lệ (%) + KTC 95%; kèm hai thành phần: tỷ lệ có ít nhất một creatinin và tỷ lệ có ít nhất một UACR dạng tỷ số. Không báo p-value đơn độc.
- **Kết cục phụ 1–3 (phụ 1–2: MT1; phụ 3: MT2):** tỷ lệ + KTC 95% Wilson trên đúng quần thể con ở mục 1; bảng chéo G × A theo KDIGO 2024. Mẫu số: ba mức của Phụ 1 (`phan_loai_btm` = 0, 1, 2) tính trên người được xét nghiệm đủ (`xn_du` = 1); người chỉ có một trong hai xét nghiệm (`xn_du` = 0 và `co_creat` = 1 hoặc `co_uacr` = 1) được báo số người ở từng mức `phan_loai_btm`, tách người chỉ có creatinin và người chỉ có UACR; dòng “không đủ xét nghiệm để phân loại” (`phan_loai_btm` = 9) tính trên toàn bộ N; phân bố nhóm G tính trên người có ít nhất một creatinin (`co_creat` = 1); phân bố nhóm A tính trên người có ít nhất một UACR (`co_uacr` = 1); bảng chéo G × A tính trên người có ít nhất một trong hai xét nghiệm, phần lõi G1–G5 × A1–A3 là người có cả hai (`xn_du` = 1), thêm cột “chưa có UACR” và dòng “chưa có creatinin” để không người nào có xét nghiệm bị bỏ khỏi bảng. Phụ 2 được báo riêng theo dấu ấn xác nhận BTM: chỉ eGFR (`egfr_thap_xn` = 1, `alb_xn` = 0), chỉ albumin niệu (`alb_xn` = 1, `egfr_thap_xn` = 0), cả hai; mỗi nhóm n/N và KTC 95% Wilson, chỉ mô tả. Người bị loại khỏi mẫu số Phụ 3a, Phụ 3b vì chống chỉ định hoặc không dung nạp ghi trong hồ sơ được báo số lượng (n/N trên người đủ chỉ định).
- **Chuỗi chăm sóc thận trên cùng người bệnh (MT1–MT2, mô tả):** báo số người qua từng khâu, mỗi khâu kèm n, mẫu số, tỷ lệ và KTC 95% Wilson: (1) được xét nghiệm đủ (`xn_du` = 1), mẫu số N; (2) BTM xác nhận (`phan_loai_btm` = 2), mẫu số N, tách số người được xét nghiệm đủ và số người chỉ có creatinin; (3) đã được ghi nhận bằng mã ICD-10 (`btm_chua_ghi_nhan` = 0), mẫu số là khâu (2); (4) đủ chỉ định SGLT2i và không có chống chỉ định ghi trong hồ sơ (`chi_dinh_sglt2i` = 1, `ccd_sglt2i` khác 1), mẫu số là khâu (2); (5) đang dùng SGLT2i (`dung_sglt2i` = 1), mẫu số là khâu (4). Nhánh ACEi/ARB: (2') albumin niệu xác nhận (`alb_xn` = 1), mẫu số N; (3') có tăng huyết áp và không có chống chỉ định ghi trong hồ sơ (`chi_dinh_raasi` = 1, `ccd_raasi` khác 1), mẫu số là khâu (2'); (4') đang dùng ACEi/ARB (`dung_raasi` = 1), mẫu số là khâu (3'). BTM có thể được xác nhận chỉ bằng eGFR nên khâu (2) không nằm trọn trong khâu (1); vì vậy mỗi khâu ghi rõ mẫu số.
- **Điều trị theo tình trạng ghi nhận mã (MT2, mô tả):** trong đúng mẫu số của Phụ 3a và Phụ 3b, tỷ lệ đang dùng ACEi/ARB và SGLT2i được báo riêng cho người đã có mã bệnh thận mạn (`ma_btm_ghi_nhan` = 1) và chưa có mã (`ma_btm_ghi_nhan` = 0), mỗi nhóm kèm KTC 95% Wilson; không kiểm định giả thuyết, không suy nhân quả. Mọi người trong mẫu số Phụ 3a và Phụ 3b đều có BTM xác nhận (`alb_xn` = 1 kéo theo `phan_loai_btm` = 2) nên tình trạng ghi nhận mã xác định được cho mọi người.

## 5. Phân tích đa biến

- **Mục tiêu:** MT3 — phân tích thăm dò, không kiểm định giả thuyết định trước, không suy nhân quả.
- **Mô hình:** hồi quy Poisson liên kết log với phương sai vững (sandwich) để ước lượng trực tiếp tỷ số tỷ lệ hiện mắc (PR) của `khong_xn_du` (Barros và Hirakata 2003, PMID 14567763). Báo PR thô (từng biến) và PR hiệu chỉnh (mô hình đầy đủ), kèm KTC 95%. Không dùng hồi quy logistic vì kết cục phổ biến, OR sẽ phóng đại PR.
- **Biến độc lập đưa vào:** 12 biến giải thích xác định trước — tuổi (mỗi 10 năm), giới, nhóm đối tượng (quân nhân / BHYT / dịch vụ / khác), thời gian mắc ĐTĐ (mỗi 5 năm; `thoi_gian_mac_dtd_5`), HbA1c dạng 3 mức (< 7% — mức tham chiếu / ≥ 7% / không làm HbA1c năm 2026; biến `hba1c_3muc`), đang dùng insulin, số nhóm thuốc hạ glucose, tăng huyết áp, BMI (mỗi 5 kg/m²), bệnh tim mạch do xơ vữa hoặc suy tim (`tim_mach`), số lượt khám năm 2026, phòng khám theo dõi chính (nội tiết / nội chung / khác).
- **Lý do mã hoá HbA1c 3 mức:** người không làm HbA1c thiếu giá trị vì không được xét nghiệm (thiếu có cấu trúc, liên quan trực tiếp tới kết cục), nên không thay bằng giá trị gán; mức “không làm” giữ thông tin đó.
- **Lý do chọn tập biến (STROBE 16a):** 12 biến được xác định trước khi có dữ liệu, theo bốn nhóm: đặc điểm người bệnh và hành chính (tuổi, giới, nhóm đối tượng); mức độ bệnh và điều trị ĐTĐ (thời gian mắc ĐTĐ, HbA1c, insulin, số nhóm thuốc hạ glucose); bệnh kèm và thể trạng (tăng huyết áp, BMI, bệnh tim mạch do xơ vữa hoặc suy tim); mức tiếp xúc với hệ thống chăm sóc (số lượt khám, phòng khám theo dõi chính). Bệnh kèm và đặc điểm nơi khám đã được ghi nhận liên quan với việc được xét nghiệm bệnh thận mạn (Edmonston 2024, PMID 38922613; Miyamoto 2026, PMID 42541306). MT3 không ước lượng tác động nhân quả của một phơi nhiễm chính nên không biến nào được chọn với vai trò biến nhiễu; PR hiệu chỉnh của mỗi biến được đọc là mối liên quan sau khi đã tính đến các biến còn lại. Bảng 6 kèm số và tỷ lệ không được xét nghiệm đủ theo từng mức của biến để người đọc thấy mức tuyệt đối (STROBE 16c).
- **Phương pháp chọn biến:** đưa vào toàn bộ, không stepwise, không chọn theo p-value.
- **Số tham số và EPV:** mô hình đầy đủ có 16 tham số (biến phân loại k mức tính k−1). Số người ở nhóm kết cục ít hơn của `xn_du` chia cho số tham số là số biến cố trên mỗi tham số (EPV); ngưỡng sơ bộ EPV ≥ 10 chỉ là mức tham khảo, không phải quy tắc cứng (van Smeden 2016, PMID 27881078; Ogundimu 2016, PMID 26964707). Nếu EPV < 10, giảm tham số theo thứ tự định trước, dừng ngay khi EPV ≥ 10: (1) gộp nhóm đối tượng thành 2 mức (quân nhân / khác; biến phái sinh `nhom_doi_tuong_2`); (2) gộp phòng khám thành 2 mức (nội tiết / khác; `phong_kham_2`); (3) bỏ số nhóm thuốc hạ glucose (giữ insulin). Nếu sau bước (3) EPV vẫn dưới 10, giữ mô hình sau bước (3) (12 tham số), báo EPV thực tế và diễn giải thận trọng; không giảm thêm biến vì EPV ≥ 10 chỉ là mức tham khảo. Báo cáo rõ mô hình nào được dùng và vì sao.
- **Đa cộng tuyến:** tính VIF cho mọi biến; mọi biến có VIF > 5 được báo cáo kèm giá trị VIF. Quy tắc chung cho mọi cặp biến: không loại thêm biến vì VIF (tập biến đã chốt trước, MT3 thăm dò); KTC 95% rộng của biến có VIF > 5 được nêu khi diễn giải. Cặp insulin – số nhóm thuốc chỉ được xử lý bằng bước (3) của quy tắc EPV ở trên.
- **Giả định:** dạng tuyến tính của biến liên tục (tuổi, thời gian mắc, BMI, số lượt khám) được xem bằng đồ thị phần dư; mô hình với biến chia nhóm theo tứ phân vị luôn được trình bày như phân tích độ nhạy (ĐN9), không đổi mô hình chính.
- **Cụm:** phòng khám theo dõi chính là biến trong mô hình. Tương quan theo bác sĩ: sai số chuẩn vững theo cụm (cluster-robust), cụm là `ma_bs_chinh` (người thiếu mã bác sĩ là một cụm riêng); mã chỉ dùng xác định cụm, không ước lượng hay trình bày kết quả theo từng bác sĩ. Quy tắc khi có ít cụm: dưới 20 cụm, hoặc một cụm chiếm hơn một nửa mẫu, thì dùng sai số chuẩn vững ở cấp người bệnh, báo số cụm và cỡ cụm lớn nhất, nêu hạn chế. Áp như nhau cho mô hình gán đa trị, ca đủ dữ liệu (ĐN8), ĐN9 và ĐN11.

## 6. Dữ liệu thiếu

- **Kết cục chính và kết cục phụ:** không thể thiếu theo định nghĩa (không có kết quả xét nghiệm thì nhận giá trị 0 hoặc “không phân loại được” = 9); không gán giá trị. Kết quả xét nghiệm có trong eHospital nhưng giá trị được nhập là KDD (không đọc được hoặc mâu thuẫn) vẫn được đếm vào `so_lan_creat`, `so_lan_uacr` nên không làm đổi `xn_du`, nhưng không được dùng để tính eGFR, đổi đơn vị UACR hay xếp nhóm G, nhóm A và `phan_loai_btm`; số người có ít nhất một kết quả xét nghiệm thận nhập là KDD được báo cáo.
- **Biến giải thích của MT3 có thể thiếu:** thời gian mắc ĐTĐ (không ghi năm chẩn đoán, nhập là KGHS), BMI (cân nặng hoặc chiều cao không ghi), và các biến có giá trị nhập là KDD. HbA1c: mức “không làm HbA1c năm 2026” (`co_hba1c` = 0) là giá trị thật, không gán (mục 5); riêng người có làm HbA1c nhưng giá trị không đọc được hoặc mâu thuẫn (nhập là KDD) thì `hba1c_3muc` thiếu, đúng quy tắc mã thiếu của biến này ở `_bien-phai-sinh.csv`, và được xử lý bằng gán giá trị HbA1c (`hba1c_gt`) chỉ trong nhóm có làm HbA1c rồi tính lại `hba1c_3muc`, nên giá trị gán chỉ là < 7% hoặc ≥ 7%.
- **Chiến lược:** gán đa trị (Multiple Imputation by Chained Equations, m = 20, so khớp trung bình dự đoán — predictive mean matching — cho mọi biến có thiếu; giá trị gán luôn là một giá trị quan sát được, lấy từ người có giá trị dự đoán gần nhất, nên biến nhị phân và biến phân loại chỉ nhận đúng các mức hiện có), gộp theo quy tắc Rubin (Sterne 2009, PMID 19564179; White 2011, PMID 21225900).
- **Giả định:** MAR (missing at random) có điều kiện trên các biến đưa vào mô hình gán; nêu rõ khả năng MNAR (người ít được theo dõi thì vừa thiếu BMI vừa ít được xét nghiệm) trong phần hạn chế.
- **Biến đưa vào mô hình imputation:** biến phụ thuộc `khong_xn_du` và cả 12 biến giải thích ở mục 5 (dạng như trong mô hình phân tích), cộng `vao_truoc_0107`.
- **Phân tích hoàn chỉnh (complete case):** báo cáo song song với MI. Nếu mọi biến giải thích thiếu dưới 5% thì MI vẫn chạy cho nhất quán, kết luận dựa trên MI.
- **Báo cáo:** số và tỷ lệ thiếu từng biến; so sánh đặc điểm người thiếu với người đủ dữ liệu.
- **Làm sạch dữ liệu trước khoá (RECORD 12.2):** kiểm giá trị ngoài miền hợp lệ của từng trường (bảng biến số của đề cương), mâu thuẫn logic (ngày xét nghiệm hoặc ngày khám ngoài cửa sổ 01/01–31/12/2026; ngày khám cuối trước ngày khám đầu; số ô kết quả có ngày nhiều hơn số kết quả đã khai ở `so_lan_creat`, `so_lan_uacr`) và trùng người bệnh; giá trị nghi vấn được đối chiếu lại với eHospital và ghi nhật ký truy vấn; số truy vấn và số giá trị được sửa sau đối chiếu được báo cáo cùng sơ đồ chọn.

## 7. Phân tích nhóm nhỏ

- **Nhóm nhỏ tiền định (chỉ cho kết cục chính, ghi trước khi xem dữ liệu):** (1) phòng khám theo dõi chính (nội tiết / nội chung / khác); (2) nhóm đối tượng (quân nhân / BHYT / dịch vụ / khác); (3) nhóm tuổi (< 65 / ≥ 65).
- **Cách trình bày:** tỷ lệ `xn_du` + KTC 95% Wilson trong từng nhóm; mô tả, không kiểm định tương tác (mối liên quan của các biến này đã ước lượng ở MT3).
- **Chọn mẫu:** chọn mẫu ngẫu nhiên đơn từ toàn bộ khung; không có phân tầng hay chọn chủ đích.
- **Cảnh báo:** phân tích nhóm nhỏ chỉ diễn giải thăm dò; nhóm nào ít hơn 30 người thì báo số đếm, không diễn giải tỷ lệ.

## 8. Đa so sánh

- **Kết cục được coi là kết cục chính:** chỉ 1 (`xn_du`), và là ước lượng theo độ chính xác, không kiểm định — không cần hiệu chỉnh đa so sánh.
- **Kết cục phụ:** ước lượng tỷ lệ kèm KTC 95%, không kiểm định giả thuyết, không hiệu chỉnh. Chuỗi chăm sóc thận, Phụ 2 theo dấu ấn xác nhận và tỷ lệ điều trị theo tình trạng ghi nhận mã (mục 4) cũng chỉ mô tả, không kiểm định.
- **MT3:** thăm dò; báo PR + KTC 95% cho mọi biến định trước, không chọn biến theo p-value, không hiệu chỉnh đa so sánh. Nêu rõ trong bài rằng các khoảng tin cậy không được hiệu chỉnh cho số lượng ước lượng.

## 9. Phân tích độ nhạy

Mỗi phân tích độ nhạy được định trước; không thay kết quả chính.
- **ĐN1 — dạng albumin niệu:** kết cục chính tính cả albumin hoặc protein niệu dạng khác (`xn_du_nhay_alb`).
- **ĐN2 — xét nghiệm ngoài viện:** kết cục chính tính cả kết quả ngoài BVQY175 mà bệnh án ghi rõ ngày và kết quả (`xn_du_nhay_nv`).
- **ĐN3 — thời gian quan sát:** kết cục chính chỉ trên người có lượt khám đầu trước 01/07/2026 (`vao_truoc_0107` = 1).
- **ĐN4 — định nghĩa quần thể:** kết cục chính chỉ trên người có ít nhất một đơn thuốc hạ glucose ở bất kỳ lượt khám nào năm 2026, đo bằng trường `don_ha_glucose_nam` (biến phái sinh `dn4_co_don`).
- **ĐN5 — BTM chưa ghi nhận:** Phụ 2 với danh mục mã thận mở rộng (thêm N19, I12, I13, R80).
- **ĐN6 — chỉ định ACEi/ARB:** Phụ 3a với albumin niệu chỉ cần một lần UACR ≥ 30 mg/g.
- **ĐN7 — thuốc ngoài đơn:** Phụ 3 tính cả thuốc bệnh án ghi “đang dùng” nhưng không có trong đơn eHospital (`thuoc_ngoai_don`; biến phái sinh `dung_raasi_nd`, `dung_sglt2i_nd`), trên đúng mẫu số của Phụ 3a, Phụ 3b.
- **ĐN8 — dữ liệu thiếu:** MT3 complete case so với MI.
- **ĐN9 — dạng biến liên tục:** MT3 với tuổi, thời gian mắc, BMI, số lượt khám chia theo tứ phân vị của giá trị quan sát (điểm cắt trùng thì gộp; nhóm thấp nhất làm tham chiếu), cùng bộ biến của mô hình MT3 sau quy tắc EPV (mục 5), so với mô hình tuyến tính trên cùng tập ca đầy đủ (complete case, như ĐN8); luôn chạy, độc lập với đồ thị phần dư (mục 5).
- **ĐN10 — chỉ định ACEi/ARB không dựa vào mã tăng huyết áp:** Phụ 3a trên mọi người có albumin niệu đã xác nhận (`alb_xn` = 1), trừ người có `ccd_raasi` = 1, không đòi điều kiện tăng huyết áp (biến phái sinh `chi_dinh_raasi_alb`); kèm số người có albumin niệu xác nhận nhưng không có mã I10–I15. Lý do: tăng huyết áp chỉ được nhận diện qua mã ICD-10 nên có thể bị ghi thiếu, làm hẹp mẫu số của Phụ 3a; KDIGO 2022 cho phép cân nhắc ACEi/ARB ở người ĐTĐ có albumin niệu và huyết áp bình thường (điểm thực hành 1.2.1; PMID 36272764), nên ước lượng này vẫn có nghĩa lâm sàng dù mã tăng huyết áp được ghi đủ hay thiếu.
- **ĐN11 — lượt khám cuối là lượt kê đơn điều trị ĐTĐ:** Phụ 3a, Phụ 3b và mô hình đa biến MT3 (mục 5) chỉ trên người có ít nhất một nhóm thuốc hạ glucose trong đơn của lượt khám cuối (`so_nhom_ha_glucose` ≥ 1; biến phái sinh `dn11_kham_cuoi_dtd`); kèm số người có lượt khám cuối không có thuốc hạ glucose trong khi có đơn thuốc hạ glucose ở lượt khám khác (`so_nhom_ha_glucose` = 0 và `don_ha_glucose_nam` = 1). Lý do: “đang dùng” đọc ở đơn của lượt khám cuối, mà lượt khám cuối có thể là lượt khám cấp hoặc khám chuyên khoa khác không kê thuốc mạn; giới hạn ở người có lượt khám cuối là lượt kê đơn ĐTĐ cho ước lượng không phụ thuộc tỷ lệ lượt khám cuối không kê thuốc mạn tại Khoa. Với MT3, `dung_insulin` và `so_nhom_ha_glucose` cũng đọc ở đơn lượt khám cuối, nên ĐN11 cho mô hình không bị phân loại sai hai biến này.

## 10. Phần mềm và hạt giống ngẫu nhiên

- **Phần mềm:** Python 3.14.6 (statsmodels 0.14.6, pandas 2.3.3, numpy 2.4.6) qua công cụ phân tích `tools/run_stats_analysis.py` và mã phân tích lưu cùng gói tái lặp; ghi lại phiên bản thật lúc chạy vào nhật ký phân tích.
- **Gói phần mềm:** `statsmodels`: mô hình Poisson có phương sai vững (`cov_type="HC0"`), khoảng Wilson (`proportion_confint`, `method="wilson"`), gán đa trị (`MICEData`, `MICE`), hệ số phóng đại phương sai (`variance_inflation_factor`); `pandas`; `numpy`.
- **Hạt giống ngẫu nhiên:** `20261028`, dùng chung cho gán đa trị và bootstrap
- **Độ tin cậy giữa hai người trích:** kappa Cohen bằng `statsmodels.stats.inter_rater.cohens_kappa`; KTC bootstrap bằng numpy (hạt giống 20261028); ICC(2,1) bằng hàm `icc_2_1` của `tools/kiem_tin_cay_thang_do.py`.

## 11. Khung bảng kết quả

**Hình 1, Sơ đồ chọn (STROBE, RECORD):** các ô theo thứ tự: người có mã E11 hoặc chỉ có mã E14 (ô bên: người chỉ có mã E14, đếm riêng, không vào khung mẫu); khung mẫu (E11); hồ sơ đã mở; hồ sơ bị loại theo lý do; hồ sơ tập; N phân tích.

**Bảng 1, Đặc điểm mẫu nghiên cứu (mô tả toàn mẫu):**
| Biến | Toàn mẫu (N = 385): n (%) hoặc trung bình ± SD / trung vị [IQR] | Số thiếu (%) |
|---|---|---|
| Tuổi; nhóm tuổi < 65 / ≥ 65 | | |
| Giới nữ | | |
| Nhóm đối tượng (quân nhân / BHYT / dịch vụ / khác) | | |
| Thời gian mắc ĐTĐ (năm) | | |
| HbA1c: không làm / < 7% / ≥ 7% | | |
| Đang dùng insulin; số nhóm thuốc hạ glucose | | |
| Tăng huyết áp; bệnh tim mạch do xơ vữa hoặc suy tim | | |
| BMI (kg/m²) | | |
| Số lượt khám năm 2026; phòng khám theo dõi chính | | |
| Số tháng quan sát | | |

**Bảng 2, Kết cục chính — MT1 (ước lượng theo độ chính xác):**
| Kết cục | n/N | Tỷ lệ (%) | KTC 95% (Wilson) |
|---|---|---|---|
| Có ít nhất một creatinin huyết thanh | | | |
| Có ít nhất một UACR dạng tỷ số | | | |
| Được xét nghiệm đủ UACR và creatinin (`xn_du`) | | | |
| Theo phòng khám / nhóm đối tượng / nhóm tuổi (mục 7) | | | |

**Bảng 3, Phân loại BTM theo KDIGO 2024 — MT1 (người đủ xét nghiệm để phân loại):** BTM xác nhận / nghi BTM / không BTM, n (%) + KTC 95%; dòng riêng “không đủ xét nghiệm để phân loại” với mẫu số là toàn bộ N; bảng chéo G1–G5 × A1–A3 trên người có cả hai xét nghiệm, thêm cột “chưa có UACR” và dòng “chưa có creatinin” (mẫu số theo mục 4).

**Bảng 4, BTM chưa được ghi nhận — MT1:** n/N (%) + KTC 95% trên người có BTM xác nhận; cột độ nhạy với danh mục mã mở rộng; dòng theo dấu ấn xác nhận (chỉ eGFR, chỉ albumin niệu, cả hai).

**Bảng 5, Điều trị bảo vệ thận ở người đủ chỉ định (KDIGO 2022) — MT2:**
| Chỉ định | N đủ chỉ định | Loại vì chống chỉ định ghi trong hồ sơ | Đang dùng: n (%) | KTC 95% |
|---|---|---|---|---|
| ACEi/ARB (tăng huyết áp + albumin niệu xác nhận) | | | | |
| SGLT2i (BTM xác nhận + eGFR ≥ 20) | | | | |

**Bảng 5b, Chuỗi chăm sóc thận trên cùng người bệnh và điều trị theo tình trạng ghi nhận mã — MT1–MT2 (mô tả, mục 4):**
| Khâu | Mẫu số | n/N | Tỷ lệ (%) | KTC 95% (Wilson) |
|---|---|---|---|---|
| Được xét nghiệm đủ (`xn_du` = 1) | Toàn bộ N | | | |
| BTM xác nhận (`phan_loai_btm` = 2) | Toàn bộ N | | | |
| – trong đó được xét nghiệm đủ / chỉ có creatinin | BTM xác nhận | | | |
| Đã được ghi nhận bằng mã ICD-10 | BTM xác nhận | | | |
| Đủ chỉ định SGLT2i, không có chống chỉ định ghi trong hồ sơ | BTM xác nhận | | | |
| Đang dùng SGLT2i | Dòng liền trên | | | |
| Albumin niệu xác nhận (`alb_xn` = 1) | Toàn bộ N | | | |
| Có tăng huyết áp, không có chống chỉ định ACEi/ARB ghi trong hồ sơ | Albumin niệu xác nhận | | | |
| Đang dùng ACEi/ARB | Dòng liền trên | | | |
| Đang dùng ACEi/ARB, theo `ma_btm_ghi_nhan` (1 / 0) | Mẫu số Phụ 3a, từng nhóm | | | |
| Đang dùng SGLT2i, theo `ma_btm_ghi_nhan` (1 / 0) | Mẫu số Phụ 3b, từng nhóm | | | |

**Bảng 6, Yếu tố liên quan với việc không được xét nghiệm đủ (MT3):**
| Biến | Không xét nghiệm đủ: n (%) | PR thô (KTC 95%) | PR hiệu chỉnh (KTC 95%), MI | PR hiệu chỉnh (KTC 95%), complete case |
|---|---|---|---|---|
| (12 biến ở mục 5) | | | | |

**Bảng 7, Phân tích độ nhạy:** ĐN1–ĐN11, mỗi dòng: ước lượng + KTC 95% so với phân tích chính.

**Bảng S1, Đồng thuận giữa hai người trích (chỉ số chất lượng dữ liệu; 39 hồ sơ trích lại, 10 hồ sơ bị loại sàng lọc lại ở dòng riêng):**
| Biến | Loại | Số cặp | Đồng thuận n (%) [KTC 95% Wilson] | Kappa [KTC 95%] | Đồng thuận dương / âm | Chỉ số tỷ lệ hiện mắc / chỉ số lệch | ICC(2,1) [KTC 95%] | Chênh trung bình (giới hạn đồng thuận 95%) |
|---|---|---|---|---|---|---|---|---|
| `xn_du` (kết cục chính) | Nhị phân | | | | | | — | — |
| (các biến phân loại chính khác ở mục 3) | | | | | | | — | — |
| `so_lan_creat`, `so_lan_uacr`, `so_luot_kham` | Đếm | | | — | — | — | | |
| (mọi trường còn lại) | | | | — | — | — | — | — |
| Sàng lọc lại 10 hồ sơ bị loại: `du_tieu_chuan` | Nhị phân | | | — | — | — | — | — |

## 12. Mức ý nghĩa và độ chính xác (cỡ mẫu theo sai số cho phép)

- **Mức ý nghĩa α (hai phía):** 0,05, độ tin cậy 95%
- **Tỷ lệ ước lượng (p):** 0,5
- **Sai số tuyệt đối cho phép (d):** ±0,05
- **Cỡ mẫu:** N = 385
- **Lực thống kê:** không dùng, cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả thuyết
- **Tỷ lệ bỏ cuộc dự kiến:** 0
- **Độ chính xác của kết cục phụ (quần thể con, không có cỡ mẫu riêng):** nửa độ rộng KTC 95% Wilson ở tỷ lệ quan sát 50% khoảng 16,8 điểm phần trăm với 30 người, 13,4 điểm với 50 người, 9,6 điểm với 100 người; Phụ 3a, Phụ 3b có mẫu số dưới 30 người chỉ diễn giải mô tả.

## 13. Khung quản trị và báo cáo

Các mục dưới đây theo danh mục nội dung kế hoạch phân tích thống kê của Gamble 2017 (PMID 29260229), mở rộng cho nghiên cứu quan sát theo Hiemstra 2019 (PMID 31818263); số trong ngoặc là số mục của danh mục.
- **Số đăng ký nghiên cứu (Gamble 1b):** chưa có số đăng ký: đề tài được đăng ký công khai trên OSF Registries (https://osf.io/registries) sau khi khoá kế hoạch phân tích này và trước khi lập khung mẫu, tức trước lần truy cập đầu tiên vào dữ liệu người bệnh; số và ngày đăng ký được ghi vào bảng thay đổi ở cuối tài liệu và hồ sơ đề tài khi có
- **Phiên bản đề cương tham chiếu (Gamble 3):** đề cương phiên bản 1.0
- **Người soạn SAP (Gamble 5, 6a):** người chịu trách nhiệm thống kê và phân tích: BS.CKI Nguyễn Hà Luân, Khoa Khám bệnh C1a, Trung tâm Khám bệnh và Điều trị theo yêu cầu C1, Bệnh viện Quân y 175, chủ nhiệm đề tài; đề tài không có nhà thống kê độc lập với chủ nhiệm. Bản thảo kế hoạch phân tích được soạn với sự hỗ trợ của công cụ trí tuệ nhân tạo dưới sự kiểm soát của chủ nhiệm; nội dung từng lần sửa ghi ở bảng lịch sử phiên bản. Biện pháp hạn chế sai lệch: khoá kế hoạch phân tích trước khi trích hồ sơ, chỉ phân tích cơ sở dữ liệu đã được người quản lý dữ liệu khoá, lưu mã phân tích và nhật ký chạy
- **Bối cảnh và lý do (Gamble 7):** bệnh thận mạn thường gặp ở người đái tháo đường típ 2; ADA 2026 và KDIGO 2024 khuyến cáo đánh giá cả UACR và eGFR, KDIGO 2022 khuyến cáo ACEi/ARB và thuốc ức chế SGLT2 cho người đủ chỉ định. Trong phạm vi đã tra (PubMed và Crossref, tháng 10/2026) chưa tìm thấy nghiên cứu tại Việt Nam đo đồng thời cả chuỗi xét nghiệm, phát hiện, ghi nhận chẩn đoán và điều trị ở người đái tháo đường típ 2 ngoại trú, và Khoa Khám bệnh chưa có số liệu tại chỗ. Kế hoạch phân tích này trả lời ba mục tiêu: thực trạng phát hiện (MT1), thực trạng điều trị bảo vệ thận (MT2), yếu tố liên quan với việc không được xét nghiệm đủ (MT3, thăm dò)
- **Phân tích giữa kỳ (Gamble 13a, 13b, 13c):** không có phân tích giữa kỳ: nghiên cứu hồi cứu trên hồ sơ có sẵn, không can thiệp, nên không điều chỉnh mức ý nghĩa và không có quy tắc dừng theo kết cục. Đồng thuận giữa hai người trích ở đợt 1 (10 hồ sơ) được tính trong lúc trích để kiểm chất lượng dữ liệu; quy tắc dừng trích khi đồng thuận `xn_du` dưới 95% là quy tắc chất lượng, không dựa vào giá trị của kết cục
- **Thời điểm phân tích cuối (Gamble 14):** một lần, sau khi kế hoạch phân tích đã khoá, đã đủ 385 hồ sơ đủ tiêu chuẩn (hoặc hết khung mẫu), đã trích lại xong và người quản lý dữ liệu đã khoá cơ sở dữ liệu; mọi kết cục được phân tích cùng một lần. Dự kiến trích hồ sơ 22/02–02/04/2027, phân tích 05–16/04/2027, lùi tương ứng nếu trích kéo dài
- **Sai lệch đề cương (Gamble 19c, 19d):** định nghĩa sai lệch quan trọng, lấy từ các quy tắc bắt buộc của đề cương và quy trình trích hồ sơ của đề tài: (1) truy cập dữ liệu người bệnh trước khi đủ các điều kiện ở mục 2.2 của đề cương; (2) mở hồ sơ không theo thứ tự ngẫu nhiên, bỏ qua hoặc thay hồ sơ; (3) đưa vào mẫu hồ sơ tập trích, hồ sơ không đủ tiêu chuẩn hoặc người đã có trong mẫu; (4) chủ nhiệm xem bản trích lại, hoặc người trích lại xem bản trích chính, trước khi tính xong đồng thuận; (5) sửa dữ liệu sau khi khoá. Trình bày: số lượng theo từng loại, thời điểm, cách xử lý, kèm sơ đồ chọn; không loại hồ sơ khỏi phân tích vì sai lệch ngoài các tiêu chí ở mục 1
- **Dữ liệu sàng lọc (Gamble 21):** có: phần A của phiếu ghi cho mọi hồ sơ đã mở, kể cả hồ sơ bị loại; báo số người trong khung mẫu, số người chỉ có mã E14, số hồ sơ đã mở, số bị loại theo từng lý do; người bị loại vì chỉ có 1 lượt khám được so sánh mô tả với mẫu nghiên cứu về tuổi, giới, nhóm đối tượng
- **Sơ đồ dòng người tham gia (Gamble 23):** Hình 1 (STROBE, RECORD): khung mẫu, hồ sơ đã mở, hồ sơ bị loại theo từng lý do, hồ sơ tập và hồ sơ đưa vào phân tích, kèm số lượng ở từng bước; người chỉ có mã E14 đếm riêng ngoài khung mẫu
- **Rút khỏi và mất theo dõi (Gamble 24a, 24b, 24c):** không áp dụng: cắt ngang hồi cứu trên hồ sơ có sẵn, không can thiệp, không theo dõi tiến cứu, không tiếp xúc người bệnh. Người ngừng khám tại Khoa trong năm 2026 vẫn thuộc mẫu nếu đủ tiêu chuẩn; thời gian quan sát khác nhau được mô tả bằng `thang_quan_sat` và xét ở ĐN3
- **Biến phái sinh của kết cục (Gamble 26c):** có: `xn_du` từ `so_lan_creat` và `so_lan_uacr`; `egfr_k` theo CKD-EPI 2021 từ creatinin, tuổi, giới; `egfr_thap_xn`, `alb_xn` theo hai kết quả bất thường cách nhau từ 90 ngày; `phan_loai_btm`, `btm_chua_ghi_nhan`; chỉ định và điều trị `chi_dinh_raasi`, `chi_dinh_sglt2i`, `dung_raasi`, `dung_sglt2i`; `khong_xn_du` = 1 − `xn_du`; công thức máy đọc của mọi biến phái sinh ở `_bien-phai-sinh.csv` của đề tài
- **Phương án khi giả định không đạt (Gamble 27d):** dưới 10 biến cố mỗi tham số: giảm tham số theo ba bước định trước, sau bước (3) vẫn thiếu thì giữ mô hình 12 tham số và báo EPV thực tế; VIF > 5: báo giá trị, không loại biến; quan hệ không tuyến tính của biến liên tục: mô hình theo tứ phân vị (ĐN9), luôn trình bày; dưới 20 cụm bác sĩ hoặc một cụm chiếm hơn một nửa mẫu: sai số chuẩn vững ở cấp người bệnh; kappa không xác định khi cả hai người cùng một giá trị: chỉ báo tỷ lệ đồng thuận; biến liên tục lệch: trung vị và khoảng tứ phân vị
- **Tổn hại (Gamble 30):** không thu thập biến cố bất lợi làm biến số: nghiên cứu hồi cứu trên hồ sơ, không can thiệp, không tiếp xúc người bệnh. Nguy cơ chính là lộ thông tin cá nhân; sự cố dữ liệu được lập biên bản, báo bộ phận bảo vệ dữ liệu cá nhân của Bệnh viện và Hội đồng Y đức, không đưa vào phân tích thống kê
- **Tài liệu tham chiếu cho phương pháp không chuẩn (Gamble 32a):** Poisson phương sai vững ước lượng PR: Barros và Hirakata 2003 (PMID 14567763); EPV: van Smeden 2016 (PMID 27881078), Ogundimu 2016 (PMID 26964707); gán đa trị: Sterne 2009 (PMID 19564179), White 2011 (PMID 21225900); kappa và các chỉ số đi kèm: Feinstein và Cicchetti 1990 (PMID 2348207), Cicchetti và Feinstein 1990 (PMID 2189948), Byrt 1993 (PMID 8501467); ICC: Koo và Li 2016 (PMID 27330520); giới hạn đồng thuận: Bland và Altman 1986 (PMID 2868172); báo cáo độ tin cậy GRRAS: Kottner 2011 (PMID 21130355)
- **Tài liệu tham chiếu: kế hoạch quản lý dữ liệu (Gamble 32b):** kế hoạch quản lý dữ liệu của đề tài, Phụ lục F của đề cương
- **Tài liệu tham chiếu: hồ sơ gốc đề tài (Gamble 32c):** hồ sơ gốc của đề tài gồm đề cương, phiếu thu thập số liệu, bảng biến số và mã hoá, kế hoạch phân tích đã khoá, mã phân tích và nhật ký chạy, lưu trong hồ sơ đề tài (mã `btm-dtd2-ngoai-tru-BVQY175`)
- **Tài liệu tham chiếu: quy trình thao tác chuẩn (Gamble 32d):** quy trình thao tác chuẩn của đề tài “Lập khung mẫu và trích hồ sơ trên eHospital”, phiên bản 1.3; đây không phải quy trình của đơn vị. Bệnh viện Quân y 175 chưa có quy trình thao tác chuẩn riêng về thống kê hoặc quản lý dữ liệu để viện dẫn; công cụ phân tích ở mục 10

## 14. Lịch sử phiên bản và thay đổi

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 1.0 | 28/10/2026 | Bản đầu tiên |
| 1.0, bổ sung | 15/11–22/12/2026 | Trước khi có số liệu: thêm độ tin cậy giữa hai người trích (mục 3), chuỗi chăm sóc thận (mục 4), quy tắc khi có ít biến cố và sai số chuẩn theo cụm bác sĩ (mục 5), phân tích độ nhạy ĐN10 và ĐN11 (mục 9), khung quản trị và báo cáo (mục 13); viết rõ quy tắc xếp nhóm bệnh thận mạn và mẫu số của kết cục phụ (mục 1, 2, 4). Không đổi kết cục chính, mô hình chính, tập biến hay cỡ mẫu |

Mọi thay đổi sau khi khoá kế hoạch được ghi thêm vào bảng này kèm ngày, lý do và phân loại (định trước, thăm dò hoặc sửa đổi kế hoạch). Không thay đổi kết cục chính hoặc mô hình chính sau khi xem dữ liệu.
