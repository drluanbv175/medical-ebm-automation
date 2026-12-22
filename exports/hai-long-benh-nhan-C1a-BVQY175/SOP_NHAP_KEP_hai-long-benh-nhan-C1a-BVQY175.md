# QUY TRÌNH THAO TÁC CHUẨN: NHẬP KÉP VÀ LÀM SẠCH PHIẾU KHẢO SÁT

**Đề tài:** Đánh giá sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh C1a (mã `hai-long-benh-nhan-C1a-BVQY175`)
**Phiên bản:** 1.3, ngày 22/12/2026 · **Trạng thái:** bản dự thảo; ban hành khi Hội đồng Y đức Bệnh viện Quân y 175 phê duyệt đề cương

**Căn cứ:**
- đề cương nghiên cứu của đề tài: mục 2.1.2, 2.6.1.2, 2.6.3 (bước 2, 3, 5, 8–12), 2.6.4.3, 2.7.1, Bảng E.1, Bảng F.1 và Phụ lục F, phần “Kế hoạch quản lý dữ liệu” (sau đây gọi tắt là Phụ lục F);
- kế hoạch phân tích thống kê (SAP) phiên bản 1.6, mục 1, 4 và 6;
- từ điển dữ liệu `_bo-bien-rieng.csv`, danh mục mã thiếu `_ma-thieu-theo-bien.csv`, luật kiểm dữ liệu `_luat-dq.csv` và danh mục quyết định về biến số `_quyet-dinh-bo-bien.md`;
- hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py`; phương án thay thế tương đương là nhập bằng Excel, `tools/nhap_lieu_excel.py` (hướng dẫn: `docs/NHAP-LIEU-EXCEL.md`).

Quy trình này hướng dẫn thực hiện đề cương đã được phê duyệt; khi có điểm khác nhau thì theo đề cương.

## 1. Mục đích

Bảo đảm mọi phiếu khảo sát giấy được nhập vào cơ sở dữ liệu (CSDL) đúng như phiếu gốc. Mỗi phiếu được hai người nhập độc lập, sai khác được đối chiếu với phiếu gốc, có luật kiểm khoảng giá trị và logic, có nhật ký thay đổi (đề cương 2.6.3 bước 11; Phụ lục F).

## 2. Phạm vi

- Áp dụng: phiếu khảo sát Phụ lục C của **mẫu chính**, từ khi nhận phiếu từ tổ mở hòm phiếu đến khi khoá CSDL.
- Khảo sát thử (50–100 người bệnh, tách khỏi mẫu chính — 2.6.3 bước 2): dùng cùng quy trình nhưng trên **một kho nhập liệu riêng** (khởi tạo kho thứ hai ở thư mục khác), không gộp vào CSDL mẫu chính. Phiếu khảo sát thử không ghép với HIS nên không có bảng đối chiếu; mục 13 và mục 14 không áp dụng.
- Buổi chạy thử quy trình (tối thiểu 40 lượt mời — 2.5.2): dùng cùng quy trình trên một kho nhập liệu riêng khác, kể cả mục 13 và mục 14. Bảng đối chiếu của buổi này được giữ ít nhất 30 ngày kể từ ngày chạy thử; số phiếu rút ghi vào biên bản đánh giá buổi chạy thử, không ghi vào `_so-rut-du-lieu.csv`.
- Không áp dụng: phiếu đồng ý tham gia. Phiếu đồng ý **không bao giờ** được nhập vào CSDL (2.6.3 bước 11; Phụ lục F).

## 3. Vai trò và phân quyền

Quyền truy cập được cấp theo bảng phân quyền cố định trong đề cương (Phụ lục F), do **người giữ dữ liệu độc lập** thực hiện; chủ nhiệm đề tài không cấp, không phê duyệt quyền truy cập. Thư ký đề tài, điều tra viên và nhân viên Khoa C1a không có quyền truy cập CSDL (Bảng F.1). Mỗi người được khai một mã riêng trong hệ nhập liệu cục bộ, gắn đúng một vai (`nhap_lieu_1`, `nhap_lieu_2`, `quan_ly_du_lieu` hoặc `giam_sat_chat_luong`), có PIN riêng; mọi thao tác ghi mã người vào nhật ký kiểm toán. Đây là quy trách phiên cục bộ, không phải chữ ký điện tử.

| Vai trò (Bảng F.1) | Việc trong quy trình này | Vai trong hệ nhập liệu cục bộ | Yêu cầu độc lập |
|---|---|---|---|
| Người nhập liệu 1 | Nhập lần 1 toàn bộ phiếu của lô | `nhap_lieu_1`: chỉ nhập lượt 1; không xuất dữ liệu | Không thuộc Khoa C1a; khác điều tra viên |
| Người nhập liệu 2 | Nhập lần 2 độc lập toàn bộ phiếu của lô | `nhap_lieu_2`: chỉ nhập lượt 2; không xuất dữ liệu | Như trên; khác người nhập liệu 1 |
| Giám sát chất lượng | Mở niêm phong lô; đối chiếu phiếu gốc cho mọi sai khác và mọi truy vấn; ký nhật ký hoà giải; cùng xác nhận mã và huỷ phiếu giấy khi có yêu cầu rút dữ liệu (mục 13); cùng xác nhận mã và trường được sửa khi có yêu cầu chỉnh sửa (mục 14) | `giam_sat_chat_luong`: chỉ gõ PIN để cùng xác nhận việc rút phiếu; không nhập, không xem phiếu, không xuất dữ liệu trong hệ. Khi hoà giải, chỉ xem danh sách lệch và truy vấn do người giữ dữ liệu in từ hệ, quyết định trên phiếu gốc và ký nhật ký hoà giải (Phụ lục F) | Không thuộc Khoa C1a; độc lập với điều tra viên; khác hai người nhập liệu |
| Người giữ dữ liệu độc lập (Phòng CNTT hoặc Phòng QLCL cử bằng văn bản — mục 2.7.1) | Sinh danh sách mã nghiên cứu; khởi tạo và giữ kho; khai người nhập theo bảng phân quyền; ghép lớp HIS; ghi giá trị đúng cho ô lệch theo nhật ký hoà giải đã ký; quét truy vấn; khoá phiếu; xoá bản ghi theo mã nghiên cứu khi có yêu cầu rút dữ liệu (mục 13); trích hoặc sửa bản ghi theo mã nghiên cứu khi có yêu cầu xem, chỉnh sửa hoặc cung cấp bản sao (mục 14); sao lưu hằng tuần; lưu nhật ký cấp quyền và nhật ký truy cập; bàn giao CSDL đã khoá cho người phân tích số liệu | `quan_ly_du_lieu`: khai người, hoà giải, truy vấn, khoá phiếu, rút phiếu, xuất, sao lưu | Không thuộc Khoa C1a; không tham gia thu thập số liệu; khác nhân sự giữ phiếu ghép và bảng đối chiếu HIS; không mở niêm phong phiếu giấy |
| Tổ mã hoá câu hỏi mở (2 người + 1 người phân xử) | Nhận bản xuất riêng các ô chữ tự do; mã hoá độc lập | Không truy cập CSDL; chỉ nhận tệp xuất riêng | Cả ba không thuộc Khoa C1a |
| Người phân tích số liệu (chủ nhiệm đề tài) | Chỉ tiếp cận CSDL **đã khoá**, không chứa thông tin định danh, sau khi khoá SAP và CSDL (Phụ lục F) | Không có vai trong hệ; nhận bản xuất chỉ đọc do người giữ dữ liệu bàn giao sau khoá | Không tham gia thu thập, nhập liệu; không xem phiếu đã điền |
| Chủ nhiệm đề tài | Bố trí người cho các vai nhập liệu, giám sát chất lượng, mở hòm phiếu và mã hoá câu hỏi mở (Bảng F.1); ban hành quy trình; không cấp, không phê duyệt quyền truy cập; không tiếp cận phiếu khảo sát đã điền (Phụ lục F) | Không có vai trong hệ | — |
| Thư ký đề tài | Quản lý hồ sơ, tiến độ và sổ rủi ro; không làm bước nào của quy trình này | Không có quyền truy cập CSDL (Bảng F.1) | — |

## 4. Thiết lập hệ nhập liệu cục bộ (làm một lần, trước phiếu đầu tiên)

Người thực hiện: người giữ dữ liệu độc lập (vai `quan_ly_du_lieu`). Bệnh viện chưa có REDCap, nên phiếu được nhập bằng hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py`, dựng theo đúng từ điển dữ liệu của đề tài (khuôn từ điển REDCap; khi bệnh viện có REDCap thì nạp nguyên từ điển đó để chuyển sang). Hệ và kho chạy trên máy do người giữ dữ liệu độc lập quản lý, đặt ngoài Khoa C1a (máy chủ của Bệnh viện do Phòng CNTT quản lý, hoặc máy có ổ đĩa mã hoá AES-256 tại Phòng QLCL — Phụ lục F). Giao diện web chỉ mở trong máy đó (127.0.0.1), không mở mạng; người nhập làm việc trực tiếp trên máy đó, hoặc qua máy tính từ xa trong mạng riêng ảo do Phòng CNTT cấp. Không cài hệ hay để bản sao kho trên máy tính, thiết bị của Khoa C1a. Chạy mọi lệnh bằng Python của môi trường dự án.

1. **Khởi tạo kho.** `nhap_lieu_cuc_bo.py khoi-tao --study hai-long-benh-nhan-C1a-BVQY175 --quan-ly <mã người giữ dữ liệu> --kho <thư mục trên ổ mã hoá> --co-pin`. Kho SQLite đặt ngoài thư mục đồng bộ đám mây và ngoài mọi repo git, trên ổ đĩa mã hoá của máy nói trên (không ghi `--kho` thì mặc định `~/NhapLieu/hai-long-benh-nhan-C1a-BVQY175/` của tài khoản người giữ dữ liệu); hệ từ chối nếu chọn thư mục OneDrive hoặc thư mục trong repo. Kho ràng vào dấu vân tay của từ điển dữ liệu (76 trường, hai biểu mẫu `phieu_khao_sat` và `lop_his`); từ điển đổi thì hệ báo, ghi lại bằng `tu-dien-kho`.
2. **Mã thiếu.** Hệ đọc thẳng `_ma-thieu-theo-bien.csv`, không khai tay:
   - `BTR` = người bệnh bỏ trống câu này trên phiếu;
   - `KDD` = câu trả lời không đọc được hoặc không hợp lệ (đánh nhiều ô ở câu chỉ chọn một, chữ không rõ);
   - `998` = không nghĩ tới/không ước lượng được (chỉ dùng cho câu 11).

   Các trường của lớp HIS gắn `@NOMISSING`, nên không nhận mã thiếu.
3. **Khai người nhập.** `nguoi-them --study hai-long-benh-nhan-C1a-BVQY175 --ma <mã> --vai nhap_lieu_1` (và `--vai nhap_lieu_2`, `--vai giam_sat_chat_luong`) `--boi <mã người giữ dữ liệu> --co-pin`, đúng danh sách người mà chủ nhiệm đã bố trí và đúng bảng phân quyền của đề cương. Hệ chỉ cho người `nhap_lieu_1` nhập lượt 1, người `nhap_lieu_2` nhập lượt 2, và không cho một người nhập cả hai lượt của cùng một phiếu. Giám sát chất lượng tự đặt PIN của mình; người giữ dữ liệu không biết PIN này.
4. **Luật kiểm.** Hệ đọc 9 luật DQ01–DQ09 của `_luat-dq.csv`, không khai tay.
   - Khi lưu mỗi lượt nhập: giá trị sai kiểu hoặc ngoài danh mục của từ điển là lỗi, không lưu được; giá trị trông giống thông tin định danh bị chặn; các bất thường khác hiện cảnh báo.
   - Khi quét truy vấn trên bản đã đối chiếu: hệ kiểm khoảng giá trị, danh mục, trường bắt buộc, logic nhánh, giới hạn số lựa chọn và 9 luật DQ; luật nào máy không đánh giá được thì sinh truy vấn “kiểm tay”, không bao giờ coi là đạt.
   - Người nhập chép đúng phiếu, không được “sửa cho hợp logic”; giám sát chất lượng xử lý các truy vấn nhất quán DQ01–DQ04 sau.
5. **Thử trước khi dùng.** Trên một kho thử riêng, hai người nhập liệu nhập 5 phiếu **giả**. Người giữ dữ liệu đối chiếu nhập kép, hoà giải và quét truy vấn, xác nhận mỗi luật bắt đúng trường hợp đã cài sẵn, rồi cùng giám sát chất lượng rút thử một phiếu giả bằng lệnh `rut-phieu` (mục 13). Lập hồ sơ thẩm định hệ thống bằng `ho-so-tham-dinh` và kèm kết quả thử vào biên bản khởi động nhập liệu. Không thử trên kho thật.

## 5. Tiếp nhận và bảo quản phiếu

1. Tổ mở hòm phiếu (2 người) mở hòm, kiểm đếm, lập biên bản rồi bàn giao cho người nhập liệu (2.6.3 bước 8; Bảng F.1). Chủ nhiệm đề tài không mở hòm phiếu một mình.
2. Mỗi biên bản mở hòm là **một lô**. Ghi vào **Sổ giao nhận phiếu** (mẫu ở Phụ lục 1): số biên bản, ngày mở hòm, số phiếu, người giao, người nhận, ngày niêm phong lại.
3. Phiếu được niêm phong theo từng lô. Chỉ người nhập liệu và giám sát chất lượng được mở niêm phong. Phiếu khảo sát và phiếu đồng ý cất trong tủ có khoá, ở hai vị trí riêng biệt **ngoài Khoa C1a**; chìa khoá tủ phiếu khảo sát do người giữ dữ liệu độc lập quản lý (Phụ lục F).
4. Không viết, đánh dấu hay sửa bất kỳ chữ nào trên phiếu gốc.

## 6. Nhập lần 1 và lần 2 (độc lập)

1. Người nhập liệu 1 nhập toàn bộ phiếu của lô, rồi niêm phong lại. Người nhập liệu 2 nhập lại toàn bộ lô đó. Hai người không xem bản nhập của nhau và không trao đổi về nội dung phiếu.
2. **Nguyên tắc chung:** nhập đúng như phiếu ghi. Không suy đoán, không làm tròn, không “sửa” cho hợp logic, không điền thay người bệnh.
3. **Mã nghiên cứu (`record_id`):** nhập đúng mã in trên phiếu (không phải số thứ tự khám). Nếu mã đã có trong CSDL, dừng phiếu đó và báo giám sát chất lượng (chống trùng — 2.6.3 bước 5).
4. **Thứ tự trên màn hình:** ở các câu 19–22, thứ tự trường trên màn hình khác thứ tự trên phiếu. Luôn dò theo nhãn “Câu N.” ở đầu mỗi trường.
5. **Lớp HIS (`lop_his`):** người nhập liệu **không** nhập. Người giữ dữ liệu ghép từ tệp của Phòng CNTT/QLCL (mục 8).
6. Nhập xong một phiếu thì lưu lượt nhập của mình.

**Bảng 1. Ghi gì khi phiếu có tình huống đặc biệt** (Bảng E.1; `_ma-thieu-theo-bien.csv`; `_quyet-dinh-bo-bien.md`)

| Tình huống trên phiếu | Phần 1 (câu 1–24) và Phần 3 (G1–G3) | Phần 2 (30 câu A1–F1) |
|---|---|---|
| Để trống | Chọn mã thiếu **BTR** | Chọn **9** (“Không trả lời/từ chối” — Bảng E.1: 9 = bỏ trống). **Không** dùng BTR (luật DQ06 chặn) |
| Ghi chú “không biết/không nhớ” | Theo lựa chọn in sẵn của câu (vd câu 16, 17, 24 có mã 8) | Chọn **8** |
| Đánh ô “không sử dụng” (KSD) | — | Chọn **7** (chỉ có ở các câu A3, A4, C8, D2, D3) |
| Đánh nhiều ô ở câu chỉ chọn một, hoặc chữ không đọc được | Chọn mã thiếu **KDD** | Chọn mã thiếu **KDD** |
| Câu 13 đánh quá 2 ô | Chọn mã thiếu **KDD** cho câu 13 (câu chỉ được chọn tối đa 2) | — |
| Câu 11 đánh ô “Không nghĩ tới/không ước lượng được” | Chọn mã thiếu **998** | — |
| Câu 15 bỏ trống dù câu 14 trả lời “Không” | Chọn **BTR** đúng như phiếu, không tự điền 7. Luật DQ01 sẽ tạo truy vấn | — |
| Ô “Khác — ghi rõ” và ý kiến đóng góp (Phần 4) | Chép nguyên văn. Nếu có thông tin định danh (họ tên, số điện thoại, số hồ sơ…) thì **không chép** phần đó mà ghi “(đã lược)” | — |

Lưu ý thêm cho Bảng 1:
- Câu G1 để trống vẫn nhập phiếu và chọn BTR. Phiếu sẽ bị loại ở bước phân tích (mục 9), không loại ở bước nhập.
- Không bao giờ nhập 998 ở trường khác câu 11 (luật DQ07 chặn).

## 7. So sánh, hoà giải và hợp nhất

1. Khi cả hai lượt nhập của một phiếu đã xong, hệ tự đối chiếu từng ô giữa lượt 1 và lượt 2: ô trùng được chốt, ô lệch hiện trong danh sách lệch của người giữ dữ liệu. Lệnh `bao-cao-lech` cho tỷ lệ lệch theo biến (không chứa giá trị).
2. Với **từng** sai khác, giám sát chất lượng mở niêm phong lô, đọc phiếu gốc và quyết định giá trị đúng theo Bảng 1. Ghi vào **Nhật ký hoà giải** (Phụ lục 2) rồi ký.
3. Người giữ dữ liệu ghi giá trị đúng cho từng ô lệch trong hệ theo đúng nhật ký đã ký, lý do ghi số dòng nhật ký hoà giải. Không giải quyết ô nào chưa có dòng nhật ký.
4. **Chỉ số chất lượng:** tỷ lệ sai khác = số trường khác nhau / số trường được so sánh, tính theo từng người nhập và từng lô; báo cáo trong biên bản khoá CSDL. Mọi sai khác đều được giải quyết bằng phiếu gốc, nên độ đúng của dữ liệu không phụ thuộc vào một ngưỡng tỷ lệ.
5. Nếu thấy lỗi lặp lại có hệ thống (cùng một trường, cùng một kiểu sai ở nhiều phiếu), giám sát chất lượng rà lại toàn bộ lô đó và báo chủ nhiệm để tập huấn lại người nhập.

## 8. Nạp lớp HIS (thời gian chờ và biến vận hành)

1. Phòng CNTT/QLCL ghép mã nghiên cứu với HIS theo mục 2.6.4.3 và chuyển cho nhóm nghiên cứu (người giữ dữ liệu độc lập nhận) một tệp gồm `record_id` và đúng 10 trường của biểu mẫu `lop_his` trong từ điển dữ liệu: `thoigian_cho`, `thoigian_cho_hieudung`, `layso_truoc_giokham`, `cho_qua_nghitrua`, `khunggio_kham`, `ngay_trong_tuan`, `co_cls`, `so_quay_buoc`, `ma_ban_kham`, `trang_thai_ghep_his`. Tệp không có số hồ sơ bệnh án, không có ngày khám theo lịch. Bảng đối chiếu do Phòng CNTT/QLCL giữ, chỉ dùng để ghép và để thực hiện yêu cầu của người tham gia về dữ liệu của mình (mục 13, 14); giữ ít nhất 30 ngày kể từ ngày phát phiếu cuối cùng của mẫu chính; khi đã hết thời hạn này, đã hoàn tất đối chiếu, làm sạch số liệu và đã xử lý xong mọi yêu cầu nhận được của người tham gia (rút, xem, chỉnh sửa, cung cấp bản sao) thì huỷ trong vòng 30 ngày, có biên bản (2.6.3 bước 9; 2.6.4.3).
2. **Khung giờ khám** quy theo giờ **lấy số** thứ tự. Giờ làm việc của Khoa C1a: sáng 05:00–11:30, chiều 13:00–16:30. Mỗi buổi chia đôi tại điểm giữa buổi.

| Mã | Khung | Giờ lấy số |
|---|---|---|
| 1 | Sáng sớm | trước 08:15 (kể cả lấy số trước 05:00) |
| 2 | Cuối sáng | từ 08:15 đến trước 11:30 |
| 3 | Đầu chiều | từ 11:30 đến trước 14:45 (kể cả lấy số trong giờ nghỉ trưa — được khám buổi chiều) |
| 4 | Cuối chiều | từ 14:45 trở đi |

   Phòng CNTT/QLCL áp **cùng** quy tắc này cho phiếu và cho lưu lượng Nₕ của từng tầng.
3. Phiếu không ghép được với HIS thì ghi `trang_thai_ghep_his` bằng 2, và mọi trường HIS khác **để trống**, không nhập mã thiếu. Phiếu này không bị loại (2.1.2).
4. Người giữ dữ liệu khai biểu mẫu `lop_his` một lần bằng lệnh `khai-lop-his`, rồi nạp tệp bằng lệnh `nhap-his`; hệ ghép với dữ liệu phiếu theo `record_id`. Tệp có lỗi thì hệ không ghi ô nào; nạp lại làm đổi giá trị đã nạp thì phải ghi lý do. Nạp xong, chạy ngay luật DQ08 và DQ09. Cả hai phải về 0 trước khi khoá. Bước này được thử trên kho thử riêng bằng phiếu giả (mục 4, bước 5) trước phiếu đầu tiên.

## 9. Kiểm dữ liệu, truy vấn và quy tắc loại phiếu

1. Người giữ dữ liệu quét truy vấn trong hệ (9 luật DQ01–DQ09 cùng kiểm khoảng giá trị, trường bắt buộc, logic nhánh) **hằng tuần** và **trước khi khoá**.
   - Luật mức `chan` phải được giải quyết trước khi khoá: sửa theo phiếu gốc, hoặc ghi lý do được duyệt.
   - Luật mức `truy_van` (truy vấn mềm): giám sát chất lượng đối chiếu phiếu gốc. Nếu phiếu đúng như đã nhập thì giữ nguyên và ghi “đúng như phiếu”.
2. Mọi truy vấn và cách xử lý ghi vào **Nhật ký truy vấn** (Phụ lục 3). Sau khi khoá CSDL, mọi chỉnh sửa đều phải ghi nhật ký (Phụ lục F).
3. **Quy tắc loại phiếu khỏi phân tích** (đề cương 2.1.2, xác định trước). Phiếu bị loại khi có ít nhất một trong ba điều kiện:
   - không trả lời G1 (BTR hoặc KDD);
   - **bỏ trống** từ 7/30 câu Phần 2 trở lên;
   - **bỏ trống** trọn một lĩnh vực nhiều câu A–E. Lĩnh vực F chỉ có một câu: bỏ trống F1 không là lý do loại phiếu, nhưng vẫn tính vào ngưỡng 7/30 (SAP mục 1).

   Ở hai điều kiện sau, “bỏ trống” là mã 9; **KDD tính như mã 9**. Mã 8 (người bệnh ghi “không biết/không nhớ”) là một câu trả lời, không phải bỏ trống, nên không tính vào ngưỡng loại; nhưng khi tính điểm lĩnh vực thì vẫn tính là thiếu (2.6.1.2). Mã 7 (không sử dụng) không tính là bỏ trống.
   - Lý do tính KDD như mã 9: KDD là câu trả lời không dùng được. Coi nó như bỏ trống là cách thận trọng, đúng ý của ngưỡng loại (phiếu có quá ít câu trả lời dùng được). Cách này cũng khớp quy tắc “tính là thiếu” của SAP mục 6 và đề cương mục 2.6.1.2, và quy tắc điểm lĩnh vực ≥ 80% câu hợp lệ. Quy tắc này được xác định trước khi thu thập số liệu (`_quyet-dinh-bo-bien.md`).
   - Phiếu bị loại vẫn nằm trong CSDL. Cờ loại do kịch bản phân tích tính; số phiếu bị loại theo từng điều kiện được báo cáo trong sơ đồ tuyển chọn (Hình 3.1 của đề cương).

## 10. Câu hỏi mở và ô chữ tự do

1. Bản xuất **phân tích định lượng** chọn trường cụ thể và **không** gồm 6 trường chữ tự do: `ykiendonggop`, `nghenghiepkhac`, `lydokhamkhac`, `lydo_chon_khac`, `phuongtiendichuyenkhac`, `nguonthongtinbvkhac`.
   - Khi lọc bỏ trường chữ tự do, giữ lại `ma_ban_kham` — biến cụm của phân tích.
2. Sáu trường trên được xuất **riêng**, chỉ kèm `record_id`, sau khi giám sát chất lượng rà lại để chắc không còn thông tin định danh. Bản xuất này giao cho tổ mã hoá câu hỏi mở (2 người mã hoá độc lập + 1 người phân xử, cả ba không thuộc Khoa C1a — 2.6.3 bước 11).

## 11. Đối chiếu sổ chọn mẫu và khoá CSDL

CSDL không giữ ngày khám (`_quyet-dinh-bo-bien.md`). Đối chiếu với Sổ theo dõi chọn mẫu và từ chối (`_so-chon-mau-tu-choi.csv`) làm theo **tầng** của SAP mục 4 (ngày trong tuần × khung giờ):

1. Với mỗi tầng: số bản ghi trong CSDL so với tổng `so_dong_y` của các dòng `tong_hop` trong sổ (đổi `ngay_khao_sat` sang ngày trong tuần, dùng cùng mã khung giờ ở mục 8).
2. Cộng toàn kỳ, hai phép cộng phải khớp:
   - tổng số phiếu trong các biên bản mở hòm = số bản ghi + số phiếu đã rút theo yêu cầu (mục 13);
   - tổng số đồng ý = số bản ghi + số người đồng ý nhưng không nộp phiếu + số phiếu đã rút theo yêu cầu.

   Tầng có người không nộp phiếu hoặc có phiếu rút thì số bản ghi thấp hơn số đồng ý; tổng các chênh lệch này phải bằng tổng hai số trên.
3. Tầng nào lệch thì truy theo biên bản mở hòm và Sổ giao nhận phiếu. Cần tra một ngày cụ thể thì đối chiếu thêm số phiếu ghép ghi trên phong bì bàn giao của ngày đó. Không dùng bảng đối chiếu cho việc này: bảng chỉ dùng để ghép thời gian chờ và để thực hiện yêu cầu của người tham gia về dữ liệu của mình (2.6.4.3).

**Điều kiện khoá CSDL** (2.6.3 bước 12):
- mọi phiếu đã được nhập hai lần và đã hợp nhất;
- luật mức `chan` còn 0 trường hợp chưa giải quyết;
- mọi truy vấn mềm đã có kết luận;
- đã ghép lớp HIS và DQ08, DQ09 bằng 0;
- mọi phiếu đã khoá trong hệ và `kiem-nhat-ky` đạt (chuỗi băm của nhật ký kiểm toán nguyên vẹn);
- mọi yêu cầu của người tham gia (rút, xem, chỉnh sửa, cung cấp bản sao) đã xử lý xong, và Phòng CNTT/QLCL đã huỷ bảng đối chiếu, có biên bản;
- đã ghi số phiếu rút vào `_so-rut-du-lieu.csv`, kể cả khi bằng 0 (mục 13);
- đã đối chiếu xong với sổ chọn mẫu;
- đã giao bản xuất câu hỏi mở;
- đã sao lưu bản cuối.

Người giữ dữ liệu độc lập lập biên bản khoá CSDL. Biên bản ghi: ngày khoá, số bản ghi, tỷ lệ sai khác theo người nhập và theo lô, số truy vấn theo từng luật, kết quả đối chiếu theo tầng, số phiếu đã rút và số phiếu đã sửa theo yêu cầu, ngày huỷ bảng đối chiếu.

## 12. Bảo mật, sao lưu và lưu trữ

- CSDL không chứa thông tin định danh cá nhân (Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15; Nghị định số 356/2025/NĐ-CP — Phụ lục F).
- CSDL điện tử và bản sao lưu lưu **ngoài Khoa C1a**: trên máy chủ của Bệnh viện do Phòng CNTT quản lý, hoặc trên ổ đĩa mã hoá AES-256 đặt tại Phòng QLCL nếu Phòng CNTT không bố trí được máy chủ; trong cả hai trường hợp, người giữ dữ liệu độc lập quản lý, dữ liệu được mã hoá AES-256, ngoài thư mục đồng bộ đám mây; mỗi người dùng có mã và PIN riêng (Phụ lục F).
- Không lưu bản sao số liệu cấp cá nhân trên máy tính hay thiết bị của Khoa C1a.
- Người giữ dữ liệu độc lập sao lưu hằng tuần thành hai bản độc lập bằng lệnh `sao-luu` (hệ tự kiểm bản sao), lưu nhật ký cấp quyền và nhật ký truy cập để người giám sát độc lập kiểm tra (Phụ lục F).
- Phiếu giấy và dữ liệu điện tử được lưu trong thời gian cần cho mục đích nghiên cứu (không ấn định số năm; rà soát khi công bố và mỗi năm một lần), hết mục đích thì huỷ có biên bản (Phụ lục F).
- **Phương án thay thế tương đương:** nhập kép bằng Excel theo cùng từ điển và cùng bộ kiểm tra (`tools/nhap_lieu_excel.py`, hướng dẫn `docs/NHAP-LIEU-EXCEL.md`). Các bước 5–11, 13 và 14 giữ nguyên: nhập kép độc lập, đối chiếu phiếu gốc, nhật ký, thực hiện yêu cầu của người tham gia về dữ liệu của mình.

## 13. Rút dữ liệu theo yêu cầu của người tham gia

Căn cứ: đề cương 2.6.4.3 bước 6; Nghị định số 356/2025/NĐ-CP, Điều 5. Áp dụng từ khi phiếu vào hòm đến khi bảng đối chiếu được huỷ (bảng được giữ ít nhất 30 ngày kể từ ngày phát phiếu cuối cùng của mẫu chính). Sau khi khoá CSDL không còn trường hợp này, vì bảng đối chiếu đã huỷ trước đó.

1. **Nhận mã.** Phòng CNTT/QLCL tiếp nhận yêu cầu, so giấy tờ tuỳ thân với HIS để xác minh người yêu cầu, tra bảng đối chiếu và chuyển cho người giữ dữ liệu độc lập **chỉ** mã nghiên cứu cùng hạn xoá (20 ngày kể từ ngày phòng nhận được yêu cầu). Người giữ dữ liệu không hỏi, không ghi người yêu cầu là ai; không báo cho chủ nhiệm đề tài hay Khoa C1a biết mã đã rút.
2. **Lập biên bản** theo mẫu ở Phụ lục 4 và ngừng sử dụng ngay phiếu mang mã đó: không nhập tiếp, không đưa vào bản xuất nào.
3. **Xoá trong hệ nhập liệu cục bộ.** Người giữ dữ liệu và giám sát chất lượng cùng đọc lại mã trên biên bản, vì việc xoá không hoàn tác được, rồi mỗi người tự gõ PIN của mình khi chạy: `nhap_lieu_cuc_bo.py rut-phieu --study hai-long-benh-nhan-C1a-BVQY175 --boi <mã người giữ dữ liệu> --giam-sat <mã giám sát chất lượng> --ma-phieu <mã nghiên cứu> --xac-nhan-ma <gõ lại mã> --bien-ban <số biên bản>`.
   - Phiếu đang khoá thì mở khoá trước, lý do ghi số biên bản. Phiếu chưa được nhập thì thêm `--chua-nhap`: hệ chỉ ghi nhận mã để không ai nhập về sau.
   - Hệ xoá hẳn giá trị của phiếu ở kho và nội dung các dòng nhật ký của phiếu, tính lại chuỗi băm, giữ một dòng về việc xoá (mã nghiên cứu, thời điểm, người thực hiện, giám sát chất lượng, số biên bản). Mã đã rút không dùng lại được.
   - Chép vào biên bản đầu chuỗi băm của nhật ký và tên tệp mốc mà lệnh in ra; `kiem-nhat-ky` dùng mốc này để phát hiện thay đổi sau khi rút.
   - Lệnh báo “CHƯA dọn xong tệp kho” thì chưa ký biên bản: giải phóng ổ đĩa, đóng nơi khác đang mở kho, chạy `don-tep-kho --study hai-long-benh-nhan-C1a-BVQY175 --boi <mã người giữ dữ liệu>` tới khi báo đã dọn xong.
   - Nhập bằng Excel: xoá dòng mang mã đó ở cả hai tệp nhập, ở bản đối chiếu và bản hợp nhất, rồi lưu; nhật ký chỉ ghi mã, ngày, người thực hiện và số biên bản.
4. **Thay bản sao lưu, xoá ở tệp HIS và bản in.** Chạy `sao-luu` để có bản mới, rồi huỷ mọi bản sao lưu và tệp xuất được tạo trước khi rút (hệ in tên các tệp này). Mã đã rút còn trong Nhật ký hoà giải hay Nhật ký truy vấn thì gạch bỏ hẳn phần giá trị ở dòng đó. Bản xuất câu hỏi mở đã giao thì tổ mã hoá xoá dòng mang mã đó và xác nhận. Xoá dòng mang mã đó ở mọi tệp HIS đã nhận (mục 8); Phòng CNTT/QLCL xoá dòng này ở bản lưu của tệp đã chuyển. Huỷ bản in danh sách ô lệch và danh sách truy vấn có mã đó. Ghi từng tệp, từng bản in đã xử lý vào biên bản.
5. **Huỷ phiếu giấy.** Giám sát chất lượng mở niêm phong lô, lấy phiếu mang mã đó, huỷ bằng máy huỷ tài liệu, niêm phong lại và ghi vào cột ghi chú của Sổ giao nhận phiếu: “rút 1 phiếu, biên bản số …”.
6. **Hoàn tất.** Hai người ký biên bản; người giữ dữ liệu báo Phòng CNTT/QLCL ngày đã xoá để phòng trả lời người yêu cầu và huỷ phiếu ghép cùng dòng tương ứng của bảng đối chiếu.
7. **Tổng hợp trước khi khoá CSDL.** Ghi tổng số phiếu đã rút vào tệp `_so-rut-du-lieu.csv` (hai cột `chi_so,gia_tri`; một dòng `so_phieu_rut`), kể cả khi bằng 0. Phòng CNTT/QLCL xác nhận bằng văn bản tổng số yêu cầu rút đã chuyển, không nêu người yêu cầu. Bốn số phải bằng nhau: số ghi trong tệp, số biên bản rút, số do lệnh `trang-thai` in ra và số Phòng CNTT/QLCL xác nhận. Số này đi vào sơ đồ tuyển chọn (Hình 3.1). Tệp không chứa mã nghiên cứu.

## 14. Xem, chỉnh sửa hoặc cung cấp bản sao dữ liệu theo yêu cầu

Căn cứ: đề cương 2.6.4.3 bước 7; Nghị định số 356/2025/NĐ-CP, Điều 5. Áp dụng trong cùng thời gian với mục 13.

1. **Nhận yêu cầu.** Phòng CNTT/QLCL nhận văn bản yêu cầu (Phụ lục 5, phần A), xác minh người yêu cầu và tra mã như mục 13 bước 1, rồi chuyển cho người giữ dữ liệu độc lập **chỉ** mã nghiên cứu, loại yêu cầu (xem, chỉnh sửa hay cung cấp bản sao) và hạn thực hiện: 10 ngày kể từ ngày phòng nhận được yêu cầu. Cần thêm thời gian thì người giữ dữ liệu báo phòng lý do trước khi hết hạn, để phòng báo người yêu cầu; chỉ gia hạn một lần, không quá 10 ngày.
2. **Nội dung cần sửa.** Người yêu cầu ghi lên tờ riêng không ghi tên (Phụ lục 5, phần B), tự bỏ vào phong bì và dán kín. Nhân viên của phòng không đọc tờ này, chỉ ghi mã nghiên cứu lên phong bì và chuyển nguyên niêm phong cho người giữ dữ liệu. Người không tự viết được có thể nhờ người thân; nếu nhờ nhân viên của phòng thì nhân viên báo trước rằng mình sẽ biết nội dung sửa và chỉ ghi khi người yêu cầu đồng ý.
3. **Đưa phiếu về trạng thái thực hiện được.** Phiếu chưa nhập hoặc chưa hoà giải xong thì người giữ dữ liệu đưa cả lô chứa phiếu đó lên nhập kép và hoà giải trước; chỉ báo số lô, không báo mã. Phiếu đang khoá thì mở khoá, lý do ghi “yêu cầu của người tham gia” và ngày nhận mã; làm xong thì khoá lại. Không kịp hạn thì gia hạn như bước 1.
4. **Xem hoặc cung cấp bản sao.** Người giữ dữ liệu mở bản ghi mang mã đó trong hệ, không mở phiếu giấy; in câu hỏi kèm câu trả lời và các trường HIS, trừ `ma_ban_kham` (người yêu cầu biết bàn khám của mình, nên mã này sẽ làm lộ bảng khoá bàn khám). Bản in không ghi tên; cho vào phong bì niêm phong, ghi mã nghiên cứu ngoài phong bì, giao Phòng CNTT/QLCL. Không giữ bản in, không gửi qua thư điện tử.
5. **Chỉnh sửa.** Chỉ sửa câu trả lời trên phiếu khảo sát.
   - Người giữ dữ liệu và giám sát chất lượng cùng mở phong bì, đọc lại mã và trường được sửa, rồi ký vào tờ ghi nội dung sửa.
   - Người giữ dữ liệu sửa bằng chức năng sửa bản chốt, lý do ghi “theo yêu cầu của người tham gia” và ngày nhận mã; hệ ghi giá trị trước và sau vào nhật ký.
   - Nhập bằng Excel: sửa ở bản hợp nhất, giữ nguyên hai tệp nhập; ghi mã, trường, giá trị trước, giá trị sau, lý do, ngày và người thực hiện vào Nhật ký truy vấn (Phụ lục 3).
   - Phiếu giấy giữ nguyên. Giám sát chất lượng ghi vào cột ghi chú của Sổ giao nhận phiếu: “sửa 1 phiếu theo yêu cầu, ngày …”. Trường đã sửa không đối chiếu ngược về phiếu giấy ở mục 7 và mục 9.
   - Trường lấy từ HIS không sửa ở cơ sở dữ liệu này: Phòng CNTT/QLCL kiểm tra lại trên HIS và chuyển lại nếu có sai.
6. **Trả kết quả.** Phòng CNTT/QLCL trao phong bì tận tay người yêu cầu sau khi so giấy tờ tuỳ thân, có ký nhận trên văn bản yêu cầu. Phong bì không có người nhận thì huỷ cùng bảng đối chiếu, ghi vào biên bản huỷ.
7. **Hoàn tất.** Ghi mã nghiên cứu, loại yêu cầu, ngày nhận và ngày giao vào nhật ký truy cập; không ghi người yêu cầu là ai. Tờ ghi nội dung sửa do người giữ dữ liệu giữ và huỷ cùng phiếu giấy.

## Phụ lục 1. Sổ giao nhận phiếu (không ghi thông tin người bệnh)

| Số biên bản mở hòm | Ngày mở hòm | Số phiếu | Người giao (tổ mở hòm) | Người nhận (nhập liệu) | Ngày nhập lần 1 xong | Ngày nhập lần 2 xong | Ngày niêm phong lại | Ghi chú |
|---|---|---|---|---|---|---|---|---|

## Phụ lục 2. Nhật ký hoà giải nhập kép

| record_id | Trường | Giá trị lần 1 | Giá trị lần 2 | Giá trị đúng theo phiếu gốc | Người đối chiếu (giám sát chất lượng) | Ngày | Người ghi vào hệ (người giữ dữ liệu) |
|---|---|---|---|---|---|---|---|

## Phụ lục 3. Nhật ký truy vấn dữ liệu

| Mã luật | record_id | Mô tả | Kết luận (sửa theo phiếu / đúng như phiếu / lý do khác) | Người xử lý | Ngày |
|---|---|---|---|---|---|

## Phụ lục 4. Biên bản rút dữ liệu theo yêu cầu (không ghi thông tin người bệnh)

| Số biên bản | Mã nghiên cứu | Ngày nhận mã | Hạn xoá | Ngày ngừng sử dụng | Ngày xoá khỏi CSDL | Đầu chuỗi băm và tệp mốc sau khi rút | Ngày thay bản sao lưu | Tệp HIS và bản in đã xử lý | Ngày huỷ phiếu giấy | Người giữ dữ liệu (ký) | Giám sát chất lượng (ký) |
|---|---|---|---|---|---|---|---|---|---|---|---|

## Phụ lục 5. Mẫu yêu cầu của người tham gia

**Phần A. Văn bản yêu cầu** (nộp và lưu tại Phòng CNTT/QLCL, không chuyển cho nhóm nghiên cứu hay Khoa C1a; huỷ cùng bảng đối chiếu)

| Mục | Nội dung |
|---|---|
| Ngày khám; số thứ tự khám | |
| Người yêu cầu | |
| Loại yêu cầu | ☐ Rút (xoá) số liệu   ☐ Xem   ☐ Nhận bản sao   ☐ Sửa câu trả lời (nội dung ghi ở phần B) |
| Ngày nộp; chữ ký hoặc điểm chỉ | |
| Phòng ghi: đã so giấy tờ tuỳ thân; ngày nhận; hạn thực hiện; ngày trả kết quả; ký nhận | |

Không ghi câu trả lời khảo sát hay lý do yêu cầu vào phần này.

**Phần B. Tờ ghi nội dung sửa** (không ghi tên; người yêu cầu tự bỏ vào phong bì và dán kín)

| Câu số | Câu trả lời mới |
|---|---|
| | |

Ghi khi mở phong bì: mã nghiên cứu; trường đã sửa; ngày; chữ ký của người giữ dữ liệu và của giám sát chất lượng.

## Phụ lục 6. Lịch sử phiên bản

| Phiên bản | Ngày | Nội dung thay đổi |
|---|---|---|
| 1.0 | 18/10/2026 | Bản soạn đầu tiên |
| 1.1 | 19/12/2026 | Đổi công cụ nhập liệu sang hệ nhập liệu cục bộ vì Bệnh viện chưa có REDCap; luật loại phiếu theo lĩnh vực nhiều câu A–E; giao thao tác trên CSDL cho người giữ dữ liệu độc lập và lưu trữ ngoài Khoa C1a, khớp đề cương mục 2.7.1, Bảng F.1 và Phụ lục F |
| 1.2 | 22/12/2026 | Dẫn chiếu SAP phiên bản 1.6; bổ sung cách nạp lớp HIS bằng hệ nhập liệu cục bộ (mục 8); chỉnh câu chữ; không đổi quy tắc nhập liệu, đối chiếu và loại phiếu |
| 1.3 | 22/12/2026 | Thêm mục 13 và Phụ lục 4 (rút dữ liệu theo yêu cầu của người tham gia khi bảng đối chiếu còn, theo đề cương 2.6.4.3 bước 6), có giám sát chất lượng cùng xác nhận; thêm mục 14 và Phụ lục 5 (xem, chỉnh sửa hoặc cung cấp bản sao dữ liệu, đề cương 2.6.4.3 bước 7; mẫu yêu cầu của người tham gia); thời hạn giữ tối thiểu của bảng đối chiếu; phép đối chiếu số phiếu ở mục 11; thêm điều kiện khoá CSDL tương ứng; không đổi quy tắc nhập liệu, hoà giải và loại phiếu |
