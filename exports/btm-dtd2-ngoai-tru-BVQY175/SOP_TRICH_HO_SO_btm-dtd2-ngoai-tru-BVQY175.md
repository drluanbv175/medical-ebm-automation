# QUY TRÌNH THAO TÁC CHUẨN: LẬP KHUNG MẪU VÀ TRÍCH HỒ SƠ TRÊN eHOSPITAL

**Đề tài:** Thực trạng phát hiện và điều trị bảo vệ thận ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú tại Bệnh viện Quân y 175 theo KDIGO 2022, KDIGO 2024 và ADA 2026 (mã `btm-dtd2-ngoai-tru-BVQY175`)

**Phiên bản:** 1.3, ngày 22/12/2026 · **Trạng thái:** bản dự thảo; ban hành khi Hội đồng Y đức Bệnh viện Quân y 175 phê duyệt đề cương

**Căn cứ:**
- đề cương nghiên cứu của đề tài: mục 2.2 (điều kiện truy cập dữ liệu), mục 2.5 (cỡ mẫu N = 385, chọn mẫu ngẫu nhiên đơn), mục 2.6 (công cụ, quy trình, biến số, sai số), mục 2.7 (đạo đức) và Phụ lục F (kế hoạch quản lý dữ liệu);
- kế hoạch phân tích thống kê của đề tài;
- bảng biến số và mã hoá (Phụ lục D của đề cương) và từ điển dữ liệu `_bo-bien-rieng.csv`;
- phiếu thu thập số liệu (Phụ lục C của đề cương);
- công cụ `cong_cu/xep_ngau_nhien_khung_mau.py`.

Quy trình này hướng dẫn thực hiện đề cương đã được phê duyệt; khi có điểm khác nhau thì theo đề cương.

## 1. Mục đích

Bảo đảm bốn điều:
- mẫu được chọn ngẫu nhiên đúng cách từ danh sách người bệnh trên eHospital;
- mỗi hồ sơ được trích theo cùng một bộ quy tắc;
- phiếu và cơ sở dữ liệu không mang thông tin định danh;
- độ chính xác của việc trích được đo bằng một người thứ hai trích lại độc lập.

## 2. Phạm vi

- **Áp dụng:** người bệnh ĐTĐ típ 2 khám ngoại trú tại Khoa Khám bệnh BVQY175, cửa sổ dữ liệu **01/01/2026–31/12/2026**. Quy trình bao trùm từ lúc lập danh sách khung mẫu đến khi bàn giao dữ liệu để khoá.
- **Mọi truy cập dữ liệu người bệnh, gồm lập khung mẫu, trích thử và trích hồ sơ, chỉ bắt đầu khi đủ cả sáu điều kiện:**
  1. Hội đồng Khoa học đã thông qua và Hội đồng Y đức Bệnh viện Quân y 175 đã phê duyệt đề cương (ngày Hội đồng Y đức phê duyệt là T0);
  2. Bệnh viện đã đồng ý bằng văn bản cho sử dụng hồ sơ bệnh án cho nghiên cứu;
  3. đơn vị phụ trách công tác bảo mật và bảo vệ an ninh của Bệnh viện đã xác nhận bằng văn bản phạm vi dữ liệu về nhóm đối tượng quân nhân;
  4. kế hoạch phân tích thống kê đã khoá, và đề tài đã đăng ký trên OSF Registries;
  5. cửa sổ dữ liệu đã khép (sau 31/12/2026);
  6. bảng ánh xạ tên xét nghiệm (Phụ lục 2) đã được hai người duyệt.

  Ngày của từng điều kiện được ghi vào Sổ khung mẫu (Phụ lục 1) trước khi xuất danh sách.
- **Lịch dự kiến (đề cương mục 2.6.2):** lập khung mẫu, xếp ngẫu nhiên, trích thử và khoá phiên bản phiếu 16–19/02/2027; trích hồ sơ, trích lại và khoá dữ liệu 22/02–02/04/2027. Nếu một điều kiện chưa đủ hoặc thời gian trích dài hơn dự kiến, các mốc sau lùi tương ứng, không giảm cỡ mẫu.

## 3. Vai trò

Người đảm nhận các vai ngoài chủ nhiệm do chủ nhiệm phân công (Phụ lục F của đề cương). Người trích lại và người quản lý dữ liệu phải khác chủ nhiệm.

| Vai trò | Việc trong quy trình này | Yêu cầu |
|---|---|---|
| Chủ nhiệm đề tài | Lập khung mẫu, ghi hạt giống, xếp ngẫu nhiên; mở và trích hồ sơ; giữ bảng nối mã | Người duy nhất giữ bảng nối mã và danh sách khung mẫu |
| Người trích lại | Cùng chủ nhiệm trích thử 10 hồ sơ tập (mục 4); trích lại độc lập các hồ sơ được chọn ngẫu nhiên (10%) và sàng lọc lại 10 hồ sơ bị loại (mục 7) | Khác chủ nhiệm; không xem bản trích của chủ nhiệm |
| Người duyệt thứ hai của bảng ánh xạ | Cùng chủ nhiệm duyệt tên xét nghiệm trên eHospital | Hiểu danh mục xét nghiệm của bệnh viện |
| Quản lý dữ liệu | Khởi tạo hai kho của hệ nhập liệu cục bộ (kho chính và kho “trích lại”); kiểm dữ liệu hằng tuần; chọn hồ sơ trích lại và lưu bản chụp trước khi báo chủ nhiệm (mục 7); so sánh bản trích lại; khoá và giữ cơ sở dữ liệu | Khác chủ nhiệm; chỉ thấy mã nghiên cứu |
| Người phân tích số liệu (chủ nhiệm đề tài) | Chỉ phân tích trên bản xuất của cơ sở dữ liệu đã khoá, theo kế hoạch phân tích thống kê đã khoá | Không phân tích trước khi quản lý dữ liệu khoá cơ sở dữ liệu; không sửa dữ liệu sau khoá |

## 4. Chuẩn bị (làm một lần, trước hồ sơ đầu tiên)

1. **Khởi tạo hai kho nhập liệu** (quản lý dữ liệu). Bệnh viện chưa có REDCap, nên dùng hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py`, dựng theo đúng từ điển của đề tài (khuôn từ điển REDCap; khi bệnh viện có REDCap thì nạp nguyên từ điển đó để chuyển sang):
   - kho chính và kho “trích lại” riêng, cùng ràng vào từ điển dữ liệu dựng từ `_bo-bien-rieng.csv` (74 trường, 5 biểu mẫu); kho đặt ngoài thư mục đồng bộ đám mây và ngoài mọi repo git, do quản lý dữ liệu giữ;
   - mã thiếu đọc thẳng từ `_ma-thieu-theo-bien.csv`: `KGHS` = hồ sơ không ghi; `KDD` = không đọc được hoặc mâu thuẫn;
   - mỗi người một mã và PIN riêng; người trích lại không được khai vào kho chính; chủ nhiệm không được khai vào kho “trích lại” cho tới khi quản lý dữ liệu tính xong đồng thuận; sau khi khoá dữ liệu chỉ quản lý dữ liệu giữ quyền trên các kho, chủ nhiệm không còn quyền sửa;
   - biểu mẫu lặp: mỗi kết quả creatinin là một lần lặp của `ket_qua_creat`, mỗi kết quả UACR là một lần lặp của `ket_qua_uacr`; hệ nhập liệu kiểm ngày, giá trị, số lần lặp so với `so_lan_creat`, `so_lan_uacr` và chỉ cho khoá phiếu khi khớp;
   - cách nhập: nhập thẳng vào hệ khi trích. Phiếu giấy (Phụ lục C của đề cương) chỉ dùng khi hệ không hoạt động, rồi nhập lại và đối chiếu từng ô với phiếu;
   - **điều kiện trước hồ sơ chính thức đầu tiên:** quản lý dữ liệu lập hồ sơ thẩm định của hệ nhập liệu (lệnh `ho-so-tham-dinh`), gồm cả biểu mẫu lặp, và thử đủ các bước nhập, sửa có lý do, khoá, xuất, sao lưu và phục hồi trên dữ liệu giả lập trên chính máy sẽ dùng. Có mục không đạt thì chưa trích hồ sơ chính thức.
2. **Hoàn thành bảng ánh xạ tên xét nghiệm (Phụ lục 2).**
   - Chủ nhiệm ghi tên xét nghiệm đúng như trên eHospital cho creatinin, UACR, các dạng albumin hoặc protein niệu khác, HbA1c, kèm đơn vị và vị trí xem kết quả.
   - Chủ nhiệm xác nhận với bộ phận xét nghiệm các loại xét nghiệm albumin niệu có trong danh mục năm 2026 và ngày bắt đầu triển khai UACR dạng tỷ số (thông tin danh mục kỹ thuật, không phải dữ liệu người bệnh), ghi vào Phụ lục 2.
   - Người duyệt thứ hai đối chiếu; hai người ký.
3. **Kiểm khả năng lập danh sách trên eHospital, chỉ sau khi đủ các điều kiện ở mục 2, trước hết là Hội đồng Y đức phê duyệt.** Trước thời điểm đó không tra cứu, không lập danh sách và không mở hồ sơ người bệnh nào cho đề tài; nếu cần ước lượng khả thi, chỉ nhận số đếm tổng hợp (một con số tổng, không danh sách, không mã người bệnh) từ bộ phận phụ trách thống kê hoặc công nghệ thông tin của Bệnh viện. Sau khi đủ điều kiện, nếu chức năng tra cứu của eHospital không xuất được danh sách người bệnh theo mã E11 của Khoa Khám bệnh năm 2026, đề nghị bộ phận công nghệ thông tin xuất danh sách một cột mã người bệnh theo đúng tiêu chí ở mục 5, bàn giao trực tiếp cho chủ nhiệm và không lưu bản sao. Nếu vẫn không lập được danh sách, hoặc hồ sơ không có kết quả creatinin, UACR, mã ICD-10, đơn thuốc, thì **dừng**, không mở thêm hồ sơ nào, và nộp sửa đổi đề cương (cách chọn mẫu hoặc nguồn dữ liệu) để Hội đồng Y đức chấp thuận trước khi làm tiếp (quy tắc dừng của đề cương).
4. **Trích thử trên 10 hồ sơ tập.**
   - Làm ngay sau khi xếp ngẫu nhiên (mục 5), trước hồ sơ chính thức đầu tiên. Hồ sơ thử là 10 người ở **10 vị trí cuối** của danh sách đã xếp: đánh dấu “hồ sơ tập” trong bảng nối mã, không đưa vào mẫu, ghi trong sơ đồ chọn và Sổ khung mẫu.
   - Chủ nhiệm và người trích lại cùng trích độc lập 10 hồ sơ thử, nhập vào một kho thử riêng, rồi so sánh từng biến.
   - Mỗi người ghi nhật ký vấn đề theo từng trường của phiếu, mã hoá một trong bốn loại: định nghĩa hoặc quy tắc mơ hồ; khó tìm dữ kiện trên eHospital; hồ sơ không rõ, phải phán đoán; dữ kiện có nhưng khó ghi vào phương án hoặc đơn vị có sẵn. Ghi thêm số phút trích mỗi hồ sơ (tệp mẫu ở `pha_cong_cu/`, mã lượt NT01–NT20; không ghi dữ kiện nhận ra người bệnh).
   - Ngưỡng vận hành (đề cương mục 2.6.1):
     - mục có vấn đề ở từ 10% lượt trích (từ 2/20): bắt buộc xem lại và viết rõ quy tắc vào mục 6;
     - từ 3 mục có vấn đề ở từ 20% lượt trích: sửa rồi trích thử vòng hai trên 10 hồ sơ tập kế tiếp ở cuối danh sách (tối đa 20 hồ sơ tập);
     - bất kỳ bất đồng nào ở phần A, `so_lan_creat` hoặc `so_lan_uacr` (quy về có/không) trên cùng hồ sơ: bàn và sửa quy tắc trước hồ sơ chính thức đầu tiên.
   - Mọi sai khác được bàn, và quy tắc chưa rõ được viết thêm vào mục 6 trước khi trích chính thức.
   - **Khoá phiên bản:** sau tập trích, nâng phiên bản quy trình này và phiếu thu thập (ví dụ phiên bản 2.0), ghi ngày khoá vào Biên bản tập trích. Chỉ sau khi khoá mới mở hồ sơ chính thức đầu tiên. Sửa câu chữ quy tắc là thay đổi thủ tục nội bộ; thêm, bỏ hoặc đổi định nghĩa biến là sửa đổi đề cương — báo Hội đồng Y đức trước khi áp dụng.
   - Hồ sơ thử **không** đưa vào mẫu. Ghi kết quả vào Biên bản tập trích (Phụ lục 3).

## 5. Lập khung mẫu và xếp ngẫu nhiên

1. **Lập danh sách khung mẫu** trên eHospital: người bệnh có mã E11 (chẩn đoán chính hoặc kèm theo) ở ít nhất một lượt khám ngoại trú tại Khoa Khám bệnh từ 01/01/2026 đến 31/12/2026.
   - Xuất ra tệp CSV hoặc Excel. Tệp phải có một cột mã người bệnh.
   - Lưu thẳng vào thư mục mã hoá trên máy, **không** lưu vào OneDrive hay thư mục đồng bộ nào (mục 8).
2. **Đếm riêng người chỉ có mã E14** (không có E11) trong cùng điều kiện lọc. Số này chỉ dùng cho sơ đồ chọn; những người này không vào khung mẫu.
3. **Ghi hạt giống trước khi xếp.**
   - Chủ nhiệm chọn một số làm hạt giống (ví dụ ngày lập khung dạng 20270216).
   - Ghi hạt giống vào Sổ khung mẫu (Phụ lục 1) **trước** khi chạy công cụ, rồi không đổi nữa.
4. **Xếp ngẫu nhiên** bằng công cụ (lệnh ở Phụ lục 5).
   - Công cụ gộp các dòng trùng của cùng một người, nên mỗi người chỉ có một dòng. Sau đó xếp thứ tự theo hạt giống.
   - Kết quả là **bảng nối mã**, gồm thứ tự ngẫu nhiên và mã người bệnh, có sẵn cột trống cho mã nghiên cứu, ngày mở và kết quả sàng lọc.
   - Công cụ từ chối ghi vào thư mục đồng bộ đám mây và từ chối ghi đè bảng nối mã đã có.
5. **Ghi vào Sổ khung mẫu** các số công cụ in ra: số dòng đọc được, số người sau gộp, số người có nhiều dòng, hạt giống, dấu thứ tự (SHA-256). Các số này không có mã người bệnh.
   - Dấu thứ tự cho phép người kiểm tra chạy lại công cụ với cùng danh sách và cùng hạt giống, rồi xác nhận thứ tự không bị sửa.

## 6. Mở và trích từng hồ sơ

### 6.1 Thứ tự và mã nghiên cứu
1. Mở hồ sơ **đúng thứ tự** `thu_tu_ngau_nhien` tăng dần. Không bỏ qua, không chọn, không quay lại xếp lại.
2. Mỗi hồ sơ đã mở, kể cả hồ sơ sẽ bị loại, nhận **một mã nghiên cứu** theo thứ tự mở: BTM-001, BTM-002…
   - Ghi ngay vào bảng nối mã ở các cột `ma_nghien_cuu` và `ngay_mo`, rồi tạo bản ghi trong kho chính với `record_id` là mã đó.
   - **Không** nhập mã người bệnh hay bất kỳ thông tin định danh nào vào hệ nhập liệu.
3. Điền phần A (sàng lọc) cho mọi hồ sơ đã mở:
   - Câu `trung_nguoi` (“đã có trong mẫu dưới mã khác”): tra bảng nối mã trước khi trả lời.
   - Hồ sơ có `du_tieu_chuan` = 0 thì dừng ở phần A, ghi kết quả vào cột `ket_qua_sang_loc` của bảng nối mã, rồi mở hồ sơ kế tiếp.
   - Hồ sơ có câu 9 (`tc_2luot`) = Không: ghi thêm tuổi, giới, nhóm đối tượng tại lượt khám đó (câu 9a–9c) trước khi đóng phần A, để so sánh người bị loại vì chỉ có 1 lượt khám với mẫu (SAP mục 1).
4. **Dừng trích** khi đủ **385** hồ sơ có `du_tieu_chuan` = 1. Nếu hết danh sách trước khi đủ 385, dừng và ghi cỡ mẫu thực tế. Không lấy thêm hồ sơ ngoài khung mẫu.

### 6.2 Quy tắc trích chung
- Chỉ chép dữ kiện có trong eHospital: mã ICD-10, kết quả xét nghiệm, đơn thuốc, lượt khám. Không suy diễn, không “sửa cho hợp lý” (đề cương mục 2.6.4).
- Chỉ tính lượt khám ngoại trú tại Khoa Khám bệnh từ 01/01/2026 đến 31/12/2026.
- **Lượt khám đầu** là lượt sớm nhất trong cửa sổ; **lượt khám cuối** là lượt muộn nhất.
- Mã ICD-10: xét **mọi** lượt khám trong cửa sổ, cả chẩn đoán chính lẫn chẩn đoán kèm theo. Danh mục mã ở Phụ lục E của đề cương.
- Hồ sơ không ghi thì dùng mã thiếu `KGHS`. Không đọc được hoặc mâu thuẫn thì dùng `KDD`.
- Không có kết quả xét nghiệm thì ghi **số lượng bằng 0**, không dùng mã thiếu.

### 6.3 Quy tắc riêng từng phần
- **Phần B (thông tin chung).**
  - Tuổi và nhóm đối tượng lấy tại lượt khám đầu.
  - Phòng khám theo dõi chính là nhóm phòng (nội tiết; nội chung, tức nội tổng hợp; khác) có nhiều lượt khám nhất; bằng nhau thì lấy nhóm phòng của lượt khám cuối. Mỗi mã phòng khám trên eHospital được quy về đúng một nhóm theo bảng ánh xạ mã phòng khám ghi trong sổ khung mẫu (Phụ lục E của đề cương).
  - Bác sĩ phụ trách chính là bác sĩ có nhiều lượt khám nhất năm 2026; bằng nhau thì lấy bác sĩ của lượt khám cuối. Ghi mã giả danh `ma_bs_chinh` dạng BS-01, BS-02… theo **bảng mã bác sĩ** (mục 8). Không ghi họ tên hay mã nhân viên lên phiếu hoặc hệ nhập liệu.
- **Phần C (ĐTĐ và bệnh kèm).**
  - Tăng huyết áp chỉ theo mã I10–I15.
  - Cân nặng và chiều cao lấy ở **cùng** lượt khám gần nhất có ghi cả hai.
  - HbA1c lấy kết quả gần nhất trong cửa sổ. Kết quả báo bằng mmol/mol thì đổi sang % theo ghi chú trên phiếu.
- **Phần D (xét nghiệm thận).**
  - Chỉ tính xét nghiệm có tên trong bảng ánh xạ đã duyệt (Phụ lục 2).
  - Đếm **mọi** kết quả creatinin huyết thanh và mọi kết quả UACR **dạng tỷ số** trong cửa sổ.
  - Ghi **mọi** kết quả đã đếm, không chọn lọc: mỗi kết quả creatinin là một lần lặp của form `ket_qua_creat`, mỗi kết quả UACR là một lần lặp của form `ket_qua_uacr` (một dòng ở Bảng D1/D2 trên phiếu giấy; hết dòng thì dùng tờ nối).
  - Số lần lặp phải bằng số kết quả đã đếm (`so_lan_creat`, `so_lan_uacr`). Thứ tự nhập không quan trọng vì máy xếp theo ngày.
  - Nồng độ microalbumin niệu đơn thuần và que nhúng **không** phải UACR: ghi ở câu `alb_khac`.
  - Không tự tính eGFR khi trích; eGFR tính ở bước phân tích theo CKD-EPI 2021.
- **Phần E (kết quả ngoài viện).** Chỉ ghi khi bệnh án ghi rõ **cả ngày lẫn kết quả**. Các kết quả này chỉ dùng cho phân tích độ nhạy.
- **Phần F (thuốc).**
  - Đọc đơn của **lượt khám cuối**. Viên phối hợp được đánh dấu cho mọi nhóm thành phần.
  - Riêng câu `don_ha_glucose_nam`: xem đơn của **mọi lượt khám năm 2026**; có ít nhất một đơn có thuốc hạ glucose thì ghi “Có”. Câu này dùng cho phân tích độ nhạy ĐN4.
  - Thuốc bệnh án ghi “đang dùng” nhưng không có trong đơn eHospital thì ghi ở câu `thuoc_ngoai_don`.
  - Chống chỉ định hoặc không dung nạp chỉ ghi khi hồ sơ **ghi rõ**; không tự suy từ kết quả xét nghiệm.

### 6.4 Đo thời gian
- Ghi `thoi_gian_trich_phut` cho 10 hồ sơ đủ tiêu chuẩn đầu tiên.
- Sau hồ sơ thứ 10, nhân thời gian trung bình với 385 (cộng thêm phần hồ sơ bị loại) để ước tổng thời gian.
- Nếu vượt thời gian dự kiến, kéo dài giai đoạn trích và lùi các mốc sau tương ứng; không giảm cỡ mẫu.

## 7. Trích lại 10% để đo độ chính xác

1. **Chọn hồ sơ trích lại** (quản lý dữ liệu làm, không phải chủ nhiệm) bằng công cụ (lệnh `trich-lai`, Phụ lục 5), từ tệp xuất của kho chính chỉ gồm hai cột `record_id` và `du_tieu_chuan`. Ngay khi chọn, quản lý dữ liệu xuất và lưu bản chụp các bản ghi được chọn của kho chính (bản chụp dùng ở bước 4), rồi mới báo danh sách mã nghiên cứu cho chủ nhiệm để bàn giao; chủ nhiệm không biết trước hồ sơ nào được trích lại.
   - Mỗi đợt dùng một hạt giống riêng, ghi vào Sổ khung mẫu trước khi chạy.
   - Cần trích lại 10% của 385 hồ sơ, tức **39 hồ sơ**, chia **hai đợt**: đợt 1 chọn 10 hồ sơ trong 100 hồ sơ đủ tiêu chuẩn đầu tiên, ngay khi có đủ 100 hồ sơ; đợt 2 chọn 29 hồ sơ trong số còn lại khi trích xong.
   - **Sàng lọc lại hồ sơ bị loại**: khi trích xong, chọn ngẫu nhiên **10 hồ sơ** trong số hồ sơ bị loại (`du_tieu_chuan` = 0) bằng lệnh `trich-lai --bi-loai` (Phụ lục 5), hạt giống riêng ghi vào Sổ khung mẫu trước khi chạy. Người trích lại chỉ trích lại phần A (tiêu chuẩn chọn và loại) của các hồ sơ này.
2. **Bàn giao cho người trích lại:**
   - Chủ nhiệm đưa người trích lại danh sách mã nghiên cứu được chọn và mã người bệnh tương ứng (tra từ bảng nối mã).
   - Bàn giao trực tiếp, không gửi qua tin nhắn hay thư điện tử.
3. **Trích lại độc lập.** Người trích lại mở các hồ sơ đó trên eHospital và trích theo đúng quy trình này vào kho “trích lại”, giữ nguyên mã nghiên cứu. Người trích lại không xem bản trích của chủ nhiệm. Quản lý dữ liệu xuất kho “trích lại” (chỉ mã nghiên cứu) và nối vào tệp `trich_lai/ban_trich_lai.csv` ở thư mục đề tài; bản chụp kho chính lưu ở bước 1 được nối vào `trich_lai/ban_chup_chinh.csv` — hai tệp là đầu vào của Bảng S1 (SAP §3).
4. **So sánh** (quản lý dữ liệu):
   - Mọi chỉ số đồng thuận tính trên bản chụp kho chính đã lưu ngay khi chọn hồ sơ (bước 1), trước mọi hoà giải; không tính trên bản đã sửa sau hoà giải.
   - Đối chiếu từng biến của hai bản và tính tỷ lệ đồng thuận tuyệt đối kèm KTC 95% Wilson cho mọi biến.
   - Tính kappa kèm KTC 95%, tỷ lệ đồng thuận dương và âm, chỉ số tỷ lệ hiện mắc và chỉ số lệch cho các biến phân loại chính: `co_creat`, `co_uacr`, `xn_du`, `alb_khac`, `tha`, `ma_btm_ghi_nhan`, `dung_raasi`, `dung_sglt2i`, `ccd_raasi`, `ccd_sglt2i`, `phan_loai_btm`, `chi_dinh_raasi`, `chi_dinh_sglt2i` (biến phái sinh tính từ mỗi bản bằng cùng công thức).
   - Tính ICC(2,1) và giới hạn đồng thuận 95% cho biến đếm `so_lan_creat`, `so_lan_uacr`, `so_luot_kham`.
   - Với 10 hồ sơ bị loại sàng lọc lại: đối chiếu `du_tieu_chuan` và lý do loại.
   - Cách tính chi tiết theo kế hoạch phân tích thống kê mục 3 (Bảng S1).
5. **Ngưỡng chấp nhận:** đồng thuận ở kết cục chính `xn_du` **từ 95%**.
   - Nếu thấp hơn ngưỡng: dừng trích, tìm nguyên nhân, sửa quy tắc ở mục 6, rồi rà lại biến bị ảnh hưởng ở mọi hồ sơ đã trích.
   - Biến phân loại khác có đồng thuận dưới 90%: xem lại quy tắc trích của biến đó ở mục 6 (ngưỡng cảnh báo).
6. **Giải quyết bất đồng.** Mỗi sai khác được giải quyết bằng cách mở lại hồ sơ gốc. Giá trị đúng được sửa trong kho chính và ghi vào Nhật ký hoà giải (Phụ lục 4), có chữ ký hai người.

## 8. Bảo mật

- **Hai tệp có mã người bệnh:** danh sách khung mẫu xuất từ eHospital và bảng nối mã.
  - Hai tệp chỉ nằm trong thư mục **mã hoá** trên máy của chủ nhiệm, không nằm trong OneDrive hay bất kỳ thư mục đồng bộ đám mây nào.
  - Bản dự phòng lưu trên một ổ USB mã hoá, cất có khoá.
  - Chỉ chủ nhiệm giữ.
- **Bảng mã bác sĩ** (nối mã giả danh BS-01, BS-02… với bác sĩ của Khoa Khám bệnh): lưu, giữ và huỷ như bảng nối mã; không đưa vào hệ nhập liệu hay tệp phân tích.
- Hệ nhập liệu và mọi tệp xuất chỉ có mã nghiên cứu và mã giả danh bác sĩ.
- Ngày lượt khám và ngày xét nghiệm có trong dữ liệu. Trước khi chia sẻ, mọi ngày tuyệt đối được đổi thành số ngày tương đối so với một mốc chung và nhóm tuổi cao có dưới 5 người được gộp (Phụ lục F của đề cương).
- Không chụp màn hình eHospital. Không in danh sách có mã người bệnh. Đăng xuất eHospital khi rời máy.
- **Sự cố lộ thông tin** (ví dụ tệp có mã người bệnh bị gửi đi hay đồng bộ lên đám mây): người phát hiện báo ngay cho chủ nhiệm và quản lý dữ liệu; hai người khoanh vùng sự cố và lập biên bản; chủ nhiệm báo ngay bộ phận phụ trách bảo vệ dữ liệu cá nhân của Bệnh viện và báo cáo Hội đồng Y đức (Phụ lục F của đề cương).
- **Sau khi khoá dữ liệu:** huỷ danh sách khung mẫu, bảng nối mã và bảng mã bác sĩ, có biên bản huỷ.

## 9. Kiểm chất lượng trong khi trích

- **Hằng tuần, quản lý dữ liệu:**
  - quét truy vấn trên hệ nhập liệu: trường bắt buộc còn trống, giá trị ngoài khoảng, ngày nằm ngoài cửa sổ, mã nghiên cứu trùng;
  - gửi truy vấn cho chủ nhiệm; mọi sửa đổi ghi vào nhật ký truy vấn.
- **Hằng tuần, chủ nhiệm:** đối chiếu số lượng hồ sơ đã mở trong bảng nối mã với số bản ghi trong kho chính (hai số phải bằng nhau), và theo dõi số lượng hồ sơ đủ tiêu chuẩn so với 385.
- **Sơ đồ chọn (STROBE và RECORD)** dựng từ phần A của kho chính và Sổ khung mẫu, gồm:
  - số người trong khung và số người chỉ có E14;
  - số lượng hồ sơ đã mở;
  - số lượng hồ sơ bị loại theo từng lý do;
  - số lượng hồ sơ đưa vào phân tích.

## 10. Lịch sử phiên bản

| Phiên bản | Ngày | Nội dung thay đổi |
|---|---|---|
| 1.0 | 28/10/2026 | Bản đầu tiên. Hồ sơ tập lấy ở 10 vị trí cuối của danh sách đã xếp ngẫu nhiên; trích lại hai đợt (10 và 29 hồ sơ); bảng nối mã lưu trong thư mục mã hoá, dự phòng trên USB mã hoá |
| 1.1 | 12/12/2026 | Thêm kiểm định phiếu trích, sàng lọc lại 10 hồ sơ bị loại và ngưỡng vận hành (20/11/2026); ghi mọi kết quả creatinin và UACR bằng biểu mẫu lặp; thêm mã giả danh bác sĩ phụ trách chính |
| 1.2 | 19/12/2026 | Dùng hệ nhập liệu cục bộ thay REDCap; chủ nhiệm phụ trách phân tích số liệu |
| 1.3 | 22/12/2026 | Đồng bộ với đề cương: đủ sáu điều kiện trước khi truy cập dữ liệu, lịch trích, xử lý sự cố dữ liệu, cách đổi ngày khi chia sẻ; cập nhật biểu mẫu lặp và cách nhập liệu; ghi ngày của từng điều kiện vào Sổ khung mẫu. Không đổi tiêu chuẩn chọn, biến số, cỡ mẫu hay ngưỡng đồng thuận |

---

## Phụ lục 1. Sổ khung mẫu (không ghi mã người bệnh)

| Mục | Giá trị |
|---|---|
| Ngày Hội đồng Y đức phê duyệt (T0) | |
| Ngày Bệnh viện đồng ý cho sử dụng hồ sơ bệnh án | |
| Ngày xác nhận phạm vi dữ liệu về nhóm đối tượng quân nhân | |
| Ngày khoá kế hoạch phân tích thống kê; số và ngày đăng ký OSF | |
| Ngày lập danh sách khung mẫu | |
| Điều kiện lọc đã dùng trên eHospital (mã, khoa, khoảng ngày) | |
| Số dòng đọc được trong danh sách | |
| Số người sau khi gộp dòng trùng (N khung mẫu) | |
| Số người có nhiều hơn một dòng (đã gộp) | |
| Số người chỉ có mã E14 (đếm riêng, không vào khung) | |
| Hạt giống xếp thứ tự (ghi TRƯỚC khi chạy) | |
| Dấu thứ tự SHA-256 do công cụ in ra | |
| Vị trí 10 hồ sơ tập (10 vị trí cuối của danh sách) | |
| Ngày bắt đầu và ngày kết thúc trích | |
| Hồ sơ đã mở · đủ tiêu chuẩn · bị loại (số lượng) | |
| Hạt giống và dấu danh sách trích lại — đợt 1 | |
| Hạt giống và dấu danh sách trích lại — đợt 2 | |
| Ngày huỷ danh sách khung mẫu và bảng nối mã (sau khi khoá dữ liệu) | |

Các số trong bảng trên (không có mã người bệnh) được ghi thêm vào tệp `so_khung_mau.csv` ở thư mục đề tài, hai cột `chi_so`, `gia_tri`; dòng `N_khung_mau` là số người sau khi gộp dòng trùng. Tệp này dùng để dựng sơ đồ chọn và KTC có hiệu chỉnh quần thể hữu hạn (SAP §4).

## Phụ lục 2. Bảng ánh xạ tên xét nghiệm trên eHospital

| Xét nghiệm của đề tài | Tính là | Không tính là | Tên xét nghiệm trên eHospital | Đơn vị | Vị trí xem kết quả trên eHospital |
|---|---|---|---|---|---|
| Creatinin huyết thanh | Creatinin máu (huyết thanh hoặc huyết tương) | Creatinin niệu; độ thanh thải creatinin | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |
| UACR | Tỷ số albumin/creatinin niệu | Nồng độ microalbumin niệu đơn thuần; que nhúng | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |
| Albumin/protein niệu dạng khác | Nồng độ microalbumin niệu; que nhúng protein; protein niệu 24 giờ; tỷ số protein/creatinin niệu | — | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |
| HbA1c | HbA1c | Glucose máu; fructosamin | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |

Loại xét nghiệm albumin niệu có trong danh mục năm 2026 và ngày bắt đầu triển khai UACR dạng tỷ số: ____________

Chủ nhiệm (ký, ngày): ____________   Người duyệt thứ hai (vai, ký, ngày): ____________

## Phụ lục 3. Biên bản tập trích 10 hồ sơ thử

| Ngày | Số lượng hồ sơ thử | Số biến so sánh | Số biến có sai khác | Quy tắc được viết thêm hoặc sửa (ghi số mục) | Hai người ký |
|---|---|---|---|---|---|
| | | | | | |

## Phụ lục 4. Nhật ký hoà giải trích lại

| Mã nghiên cứu | Biến | Giá trị chủ nhiệm | Giá trị người trích lại | Giá trị đúng sau khi mở lại hồ sơ | Nguyên nhân | Ngày | Hai người ký |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## Phụ lục 5. Lệnh chạy công cụ `cong_cu/xep_ngau_nhien_khung_mau.py`

Công cụ chỉ dùng Python 3 (đọc tệp Excel cần thư viện `openpyxl`), chạy được trên Mac và Windows. Trên Windows dùng `python` thay cho `python3`.

Xếp ngẫu nhiên khung mẫu. Tệp ra phải nằm trong thư mục mã hoá, ngoài OneDrive:

```bash
python3 cong_cu/xep_ngau_nhien_khung_mau.py xep --khung "<tệp danh sách eHospital>" --cot-ma "<tên cột mã người bệnh>" --hat-giong <hạt giống> --ra "<thư mục mã hoá>/bang_noi_ma.csv"
```

Trích lại đợt 1 (10 hồ sơ):

```bash
python3 cong_cu/xep_ngau_nhien_khung_mau.py trich-lai --ds "<tệp xuất kho chính>.csv" --hat-giong <hạt giống đợt 1> --so 10 --ra trich_lai_dot1.csv
```

Trích lại đợt 2 (29 hồ sơ, không chọn lại hồ sơ của đợt 1):

```bash
python3 cong_cu/xep_ngau_nhien_khung_mau.py trich-lai --ds "<tệp xuất kho chính>.csv" --hat-giong <hạt giống đợt 2> --so 29 --loai-tru trich_lai_dot1.csv --ra trich_lai_dot2.csv
```

Sàng lọc lại 10 hồ sơ bị loại (khi trích xong; chọn trong số `du_tieu_chuan` = 0):

```bash
python3 cong_cu/xep_ngau_nhien_khung_mau.py trich-lai --ds "<tệp xuất kho chính>.csv" --hat-giong <hạt giống đợt bị loại> --so 10 --bi-loai --ra trich_lai_bi_loai.csv
```

Tuỳ chọn `--bi-loai` thử ngày 20/11/2026 trên dữ liệu giả: chỉ chọn bản ghi bị loại; thiếu bản ghi thì báo lỗi (mã 2); mặc định vẫn chọn bản ghi đủ tiêu chuẩn.

Công cụ đã được thử ngày 28/10/2026 trên dữ liệu giả (không dùng mã người bệnh thật):
- chặn ghi vào thư mục đồng bộ đám mây;
- tệp CSV, CSV UTF-16 và Excel cho cùng một thứ tự;
- đổi hạt giống thì đổi thứ tự;
- không ghi đè bảng nối mã đã có;
- báo lỗi khi sai tên cột;
- hai đợt trích lại không chọn trùng hồ sơ.
