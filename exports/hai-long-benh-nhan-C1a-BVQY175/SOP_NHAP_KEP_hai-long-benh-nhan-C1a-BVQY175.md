# QUY TRÌNH THAO TÁC CHUẨN: NHẬP KÉP VÀ LÀM SẠCH PHIẾU KHẢO SÁT

**Đề tài:** Đánh giá sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh C1a (mã `hai-long-benh-nhan-C1a-BVQY175`)
**Mã quy trình:** SOP-DL-01 · **Phiên bản:** 1.1 (bản soạn ngày 18/10/2026; sửa ngày 19/12/2026: đổi công cụ nhập liệu sang hệ nhập liệu cục bộ vì bệnh viện chưa có REDCap — quyết định của chủ nhiệm ngày 23/11/2026; luật loại phiếu theo SAP §1 — lĩnh vực nhiều câu A–E; vai nhà thống kê theo phương án B ngày 19/12/2026; thao tác cơ sở dữ liệu giao người giữ dữ liệu độc lập và nơi lưu trữ ngoài Khoa C1a, cho khớp đề cương mục 2.7.1, Bảng F.1 và Phụ lục F «Kế hoạch quản lý dữ liệu»; số mục dẫn theo đề cương nộp Hội đồng) · **Trạng thái:** chủ nhiệm đề tài đã duyệt bản 1.1 ngày 19/12/2026 (nguyên văn «Duyệt theo khuyến nghị» — gói `audit/GOI-XAC-NHAN-C1A-BTM_20261219.md` mục 2); ban hành khi Hội đồng duyệt đề cương
**Căn cứ:** đề cương nộp Hội đồng (`DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md`), mục 2.1.2, 2.6.1.2, 2.6.3 (bước 2, 5, 8–12), 2.6.4.3, 2.7.1, Bảng E.1, Bảng F.1 và Phụ lục F mục «Kế hoạch quản lý dữ liệu» (viết tắt trong quy trình này: «PL F — quản lý dữ liệu»); kế hoạch phân tích thống kê (SAP) phiên bản 1.3 §6; từ điển dữ liệu `_bo-bien-rieng.csv`; danh mục mã thiếu `_ma-thieu-theo-bien.csv`; luật kiểm dữ liệu `_luat-dq.csv`; danh mục quyết định `_quyet-dinh-bo-bien.md`; hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py` (phương án ngang hàng: nhập bằng Excel, `tools/nhap_lieu_excel.py`, hướng dẫn `docs/NHAP-LIEU-EXCEL.md`).

> Cần bác sĩ kiểm chứng. Quy trình hỗ trợ thực hiện đề cương đã duyệt, không thay thế đề cương và không thay quyết định của chủ nhiệm đề tài.

## 1. Mục đích

Bảo đảm mọi phiếu khảo sát giấy được nhập vào cơ sở dữ liệu (CSDL) đúng như phiếu gốc. Mỗi phiếu được hai người nhập độc lập, sai khác được đối chiếu với phiếu gốc, có luật kiểm khoảng giá trị và logic, có nhật ký thay đổi (đề cương 2.6.3 bước 11; PL F — quản lý dữ liệu).

## 2. Phạm vi

- Áp dụng: phiếu khảo sát Phụ lục C của **mẫu chính**, từ khi nhận phiếu từ tổ mở hòm phiếu đến khi khoá CSDL.
- Khảo sát thử (50–100 người bệnh, tách khỏi mẫu chính — 2.6.3 bước 2): dùng cùng quy trình nhưng trên **một kho nhập liệu riêng** (khởi tạo kho thứ hai ở thư mục khác), không gộp vào CSDL mẫu chính.
- Không áp dụng: phiếu đồng ý tham gia. Phiếu đồng ý **không bao giờ** được nhập vào CSDL (2.6.3 bước 11; PL F — quản lý dữ liệu).

## 3. Vai trò và phân quyền

Quyền truy cập được cấp theo bảng phân quyền cố định trong đề cương (PL F — quản lý dữ liệu), do **người giữ dữ liệu độc lập** thực hiện; chủ nhiệm đề tài không cấp, không phê duyệt quyền truy cập. Thư ký đề tài, điều tra viên và nhân viên Khoa C1a không có quyền truy cập CSDL (Bảng F.1). Mỗi người được khai một mã riêng trong hệ nhập liệu cục bộ, gắn đúng một vai (`nhap_lieu_1`, `nhap_lieu_2` hoặc `quan_ly_du_lieu`), có PIN riêng; mọi thao tác ghi mã người vào nhật ký kiểm toán. Đây là quy trách phiên cục bộ, không phải chữ ký điện tử.

| Vai trò (Bảng F.1) | Việc trong quy trình này | Vai trong hệ nhập liệu cục bộ | Yêu cầu độc lập |
|---|---|---|---|
| Người nhập liệu 1 | Nhập lần 1 toàn bộ phiếu của lô | `nhap_lieu_1`: chỉ nhập lượt 1; không xuất dữ liệu | Không thuộc Khoa C1a; khác điều tra viên |
| Người nhập liệu 2 | Nhập lần 2 độc lập toàn bộ phiếu của lô | `nhap_lieu_2`: chỉ nhập lượt 2; không xuất dữ liệu | Như trên; khác người nhập liệu 1 |
| Giám sát chất lượng | Mở niêm phong lô; đối chiếu phiếu gốc cho mọi sai khác và mọi truy vấn; ký nhật ký hoà giải | Không có vai trong hệ; chỉ xem danh sách lệch và truy vấn do người giữ dữ liệu in từ hệ, quyết định trên phiếu gốc và ký nhật ký hoà giải (PL F — quản lý dữ liệu) | Không thuộc Khoa C1a; độc lập với điều tra viên; khác hai người nhập liệu |
| Người giữ dữ liệu độc lập (Phòng CNTT hoặc Phòng QLCL cử bằng văn bản — mục 2.7.1) | Sinh danh sách mã nghiên cứu; khởi tạo và giữ kho; khai người nhập theo bảng phân quyền; ghép lớp HIS; ghi giá trị đúng cho ô lệch theo nhật ký hoà giải đã ký; quét truy vấn; khoá phiếu; sao lưu hằng tuần; lưu nhật ký cấp quyền và nhật ký truy cập; bàn giao CSDL đã khoá cho nhà thống kê | `quan_ly_du_lieu`: khai người, hoà giải, truy vấn, khoá phiếu, xuất, sao lưu | Không thuộc Khoa C1a; không tham gia thu thập số liệu; khác nhân sự giữ phiếu ghép và bảng đối chiếu HIS; không mở niêm phong phiếu giấy |
| Tổ mã hoá câu hỏi mở (2 người + 1 người phân xử) | Nhận bản xuất riêng các ô chữ tự do; mã hoá độc lập | Không truy cập CSDL; chỉ nhận tệp xuất riêng | Cả ba không thuộc Khoa C1a |
| Nhà thống kê (chủ nhiệm đề tài kiêm nhiệm — phương án B) | Chỉ tiếp cận CSDL **đã khoá**, không chứa thông tin định danh, sau khi khoá SAP và CSDL (PL F — quản lý dữ liệu) | Không có vai trong hệ; nhận bản xuất chỉ đọc do người giữ dữ liệu bàn giao sau khoá | Không tham gia thu thập, nhập liệu; không xem phiếu đã điền |
| Chủ nhiệm đề tài | Bố trí người cho các vai nhập liệu, giám sát chất lượng, mở hòm phiếu và mã hoá câu hỏi mở (Bảng F.1); duyệt và ban hành quy trình; không cấp, không phê duyệt quyền truy cập; không tiếp cận phiếu khảo sát đã điền (PL F — quản lý dữ liệu) | Không có vai trong hệ | — |
| Thư ký đề tài | Quản lý hồ sơ, tiến độ và sổ rủi ro; không làm bước nào của quy trình này | Không có quyền truy cập CSDL (Bảng F.1) | — |

## 4. Thiết lập hệ nhập liệu cục bộ (làm một lần, trước phiếu đầu tiên)

Người thực hiện: người giữ dữ liệu độc lập (vai `quan_ly_du_lieu`). Bệnh viện chưa có REDCap, nên phiếu được nhập bằng hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py`, dựng theo đúng từ điển dữ liệu của đề tài (khuôn từ điển REDCap; khi bệnh viện có REDCap thì nạp nguyên từ điển đó để chuyển sang). Hệ và kho chạy trên máy do người giữ dữ liệu độc lập quản lý, đặt ngoài Khoa C1a (máy chủ của Bệnh viện do Phòng CNTT quản lý, hoặc máy có ổ đĩa mã hoá AES-256 tại Phòng QLCL — PL F — quản lý dữ liệu). Giao diện web chỉ mở trong máy đó (127.0.0.1), không mở mạng; người nhập làm việc trực tiếp trên máy đó, hoặc qua máy tính từ xa trong mạng riêng ảo do Phòng CNTT cấp. Không cài hệ hay để bản sao kho trên máy tính, thiết bị của Khoa C1a. Chạy mọi lệnh bằng Python của môi trường dự án.

1. **Khởi tạo kho.** `nhap_lieu_cuc_bo.py khoi-tao --study hai-long-benh-nhan-C1a-BVQY175 --quan-ly <mã người giữ dữ liệu> --kho <thư mục trên ổ mã hoá> --co-pin`. Kho SQLite đặt ngoài thư mục đồng bộ đám mây và ngoài mọi repo git, trên ổ đĩa mã hoá của máy nói trên (không ghi `--kho` thì mặc định `~/NhapLieu/hai-long-benh-nhan-C1a-BVQY175/` của tài khoản người giữ dữ liệu); hệ từ chối nếu chọn thư mục OneDrive hoặc thư mục trong repo. Kho ràng vào dấu vân tay của từ điển G5 (71 trường, hai biểu mẫu `phieu_khao_sat` và `lop_his`); từ điển đổi thì hệ báo, ghi lại bằng `tu-dien-kho`.
2. **Mã thiếu.** Hệ đọc thẳng `_ma-thieu-theo-bien.csv`, không khai tay:
   - `BTR` = người bệnh bỏ trống câu này trên phiếu;
   - `KDD` = câu trả lời không đọc được hoặc không hợp lệ (đánh nhiều ô ở câu chỉ chọn một, chữ không rõ);
   - `998` = không nghĩ tới/không ước lượng được (chỉ dùng cho câu 11).

   Các trường của lớp HIS gắn `@NOMISSING`, nên không nhận mã thiếu.
3. **Khai người nhập.** `nguoi-them --study hai-long-benh-nhan-C1a-BVQY175 --ma <mã> --vai nhap_lieu_1` (và `--vai nhap_lieu_2`) `--boi <mã người giữ dữ liệu> --co-pin`, đúng danh sách người mà chủ nhiệm đã bố trí và đúng bảng phân quyền của đề cương. Hệ chỉ cho người `nhap_lieu_1` nhập lượt 1, người `nhap_lieu_2` nhập lượt 2, và không cho một người nhập cả hai lượt của cùng một phiếu.
4. **Luật kiểm.** Hệ đọc 9 luật DQ01–DQ09 của `_luat-dq.csv`, không khai tay.
   - Khi lưu mỗi lượt nhập: giá trị sai kiểu hoặc ngoài danh mục của từ điển là lỗi, không lưu được; giá trị trông giống thông tin định danh bị chặn; các bất thường khác hiện cảnh báo.
   - Khi quét truy vấn trên bản đã đối chiếu: hệ kiểm khoảng giá trị, danh mục, trường bắt buộc, logic nhánh, giới hạn số lựa chọn và 9 luật DQ; luật nào máy không đánh giá được thì sinh truy vấn «kiểm tay», không bao giờ coi là đạt.
   - Người nhập chép đúng phiếu, không được «sửa cho hợp logic»; giám sát chất lượng xử lý các truy vấn nhất quán DQ01–DQ04 sau.
5. **Thử trước khi dùng.** Trên một kho thử riêng, hai người nhập liệu nhập 5 phiếu **giả**. Người giữ dữ liệu đối chiếu nhập kép, hoà giải và quét truy vấn, xác nhận mỗi luật bắt đúng trường hợp đã cài sẵn. Lập hồ sơ thẩm định hệ thống bằng `ho-so-tham-dinh` và kèm kết quả thử vào biên bản khởi động nhập liệu. Không thử trên kho thật.
## 5. Tiếp nhận và bảo quản phiếu

1. Tổ mở hòm phiếu (2 người) mở hòm, kiểm đếm, lập biên bản rồi bàn giao cho người nhập liệu (2.6.3 bước 8; Bảng F.1). Chủ nhiệm đề tài không mở hòm phiếu một mình.
2. Mỗi biên bản mở hòm là **một lô**. Ghi vào **Sổ giao nhận phiếu** (mẫu ở Phụ lục 1): số biên bản, ngày mở hòm, số phiếu, người giao, người nhận, ngày niêm phong lại.
3. Phiếu được niêm phong theo từng lô. Chỉ người nhập liệu và giám sát chất lượng được mở niêm phong. Phiếu khảo sát và phiếu đồng ý cất trong tủ có khoá, ở hai vị trí riêng biệt **ngoài Khoa C1a**; chìa khoá tủ phiếu khảo sát do người giữ dữ liệu độc lập quản lý (PL F — quản lý dữ liệu).
4. Không viết, đánh dấu hay sửa bất kỳ chữ nào trên phiếu gốc.

## 6. Nhập lần 1 và lần 2 (độc lập)

1. Người nhập liệu 1 nhập toàn bộ phiếu của lô, rồi niêm phong lại. Người nhập liệu 2 nhập lại toàn bộ lô đó. Hai người không xem bản nhập của nhau và không trao đổi về nội dung phiếu.
2. **Nguyên tắc chung:** nhập đúng như phiếu ghi. Không suy đoán, không làm tròn, không «sửa» cho hợp logic, không điền thay người bệnh.
3. **Mã nghiên cứu (`record_id`):** nhập đúng mã in trên phiếu (không phải số thứ tự khám). Nếu mã đã có trong CSDL, dừng phiếu đó và báo giám sát chất lượng (chống trùng — 2.6.3 bước 5).
4. **Thứ tự trên màn hình:** ở các câu 19–22, thứ tự trường trên màn hình khác thứ tự trên phiếu. Luôn dò theo nhãn «Câu N.» ở đầu mỗi trường.
5. **Lớp HIS (`lop_his`):** người nhập liệu **không** nhập. Người giữ dữ liệu ghép từ tệp của Phòng CNTT/QLCL (mục 8).
6. Nhập xong một phiếu thì lưu lượt nhập của mình.

**Bảng 1. Ghi gì khi phiếu có tình huống đặc biệt** (Bảng E.1; `_ma-thieu-theo-bien.csv`; `_quyet-dinh-bo-bien.md`)

| Tình huống trên phiếu | Phần 1 (câu 1–24) và Phần 3 (G1–G3) | Phần 2 (30 câu A1–F1) |
|---|---|---|
| Để trống | Chọn mã thiếu **BTR** | Chọn **9** («Không trả lời/từ chối» — Bảng E.1: 9 = bỏ trống). **Không** dùng BTR (luật DQ06 chặn) |
| Ghi chú «không biết/không nhớ» | Theo lựa chọn in sẵn của câu (vd câu 16, 17, 24 có mã 8) | Chọn **8** |
| Đánh ô «không sử dụng» (KSD) | — | Chọn **7** (chỉ có ở A3, A4, C8, D2, D3) |
| Đánh nhiều ô ở câu chỉ chọn một, hoặc chữ không đọc được | Chọn mã thiếu **KDD** | Chọn mã thiếu **KDD** |
| Câu 13 đánh quá 2 ô | Chọn mã thiếu **KDD** cho câu 13 (câu chỉ được chọn tối đa 2) | — |
| Câu 11 đánh ô «Không nghĩ tới/không ước lượng được» | Chọn mã thiếu **998** | — |
| Câu 15 bỏ trống dù câu 14 = «Không» | Chọn **BTR** đúng như phiếu, không tự điền 7. Luật DQ01 sẽ tạo truy vấn | — |
| Ô «Khác — ghi rõ» và ý kiến đóng góp (Phần 4) | Chép nguyên văn. Nếu có thông tin định danh (họ tên, số điện thoại, số hồ sơ…) thì **không chép** phần đó mà ghi «(đã lược)» | — |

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

1. Phòng CNTT/QLCL ghép mã nghiên cứu với HIS theo mục 2.6.4.3 và chuyển cho nhóm nghiên cứu (người giữ dữ liệu độc lập nhận) một tệp gồm `record_id` và đúng 10 trường của biểu mẫu `lop_his` trong từ điển G5: `thoigian_cho`, `thoigian_cho_hieudung`, `layso_truoc_giokham`, `cho_qua_nghitrua`, `khunggio_kham`, `ngay_trong_tuan`, `co_cls`, `so_quay_buoc`, `ma_ban_kham`, `trang_thai_ghep_his`. Tệp không có số hồ sơ bệnh án, không có ngày khám theo lịch. Bảng đối chiếu do Phòng CNTT/QLCL giữ và huỷ trong vòng 30 ngày sau khi hoàn tất đối chiếu và làm sạch số liệu, có biên bản (2.6.3 bước 9; 2.6.4.3).
2. **Khung giờ khám** quy theo giờ **lấy số** thứ tự. Giờ làm việc của Khoa C1a: sáng 05:00–11:30, chiều 13:00–16:30. Mỗi buổi chia đôi tại điểm giữa buổi.

| Mã | Khung | Giờ lấy số |
|---|---|---|
| 1 | Sáng sớm | trước 08:15 (kể cả lấy số trước 05:00) |
| 2 | Cuối sáng | từ 08:15 đến trước 11:30 |
| 3 | Đầu chiều | từ 11:30 đến trước 14:45 (kể cả lấy số trong giờ nghỉ trưa — được khám buổi chiều) |
| 4 | Cuối chiều | từ 14:45 trở đi |

   Phòng CNTT/QLCL áp **cùng** quy tắc này cho phiếu và cho lưu lượng Nₕ của từng tầng.
3. Phiếu không ghép được với HIS thì `trang_thai_ghep_his = 2`, và mọi trường HIS khác **để trống**, không nhập mã thiếu. Phiếu này không bị loại (2.1.2).
4. Người giữ dữ liệu ghép tệp này với dữ liệu phiếu theo `record_id`, rồi chạy ngay luật DQ08 và DQ09. Cả hai phải về 0 trước khi khoá. Hệ nhập liệu cục bộ chưa có lệnh ghép lớp HIS: công cụ ghép (kèm kiểm DQ08, DQ09) được dựng và thẩm định ở giai đoạn G5, trước phiếu đầu tiên.

## 9. Kiểm dữ liệu, truy vấn và quy tắc loại phiếu

1. Người giữ dữ liệu quét truy vấn trong hệ (9 luật DQ01–DQ09 cùng kiểm khoảng giá trị, trường bắt buộc, logic nhánh) **hằng tuần** và **trước khi khoá**.
   - Luật mức `chan` phải được giải quyết trước khi khoá: sửa theo phiếu gốc, hoặc ghi lý do được duyệt.
   - Luật mức `truy_van` (truy vấn mềm): giám sát chất lượng đối chiếu phiếu gốc. Nếu phiếu đúng như đã nhập thì giữ nguyên và ghi «đúng như phiếu».
2. Mọi truy vấn và cách xử lý ghi vào **Nhật ký truy vấn** (Phụ lục 3). Sau khi khoá CSDL, mọi chỉnh sửa đều phải ghi nhật ký (PL F — quản lý dữ liệu).
3. **Quy tắc loại phiếu khỏi phân tích** (đề cương 2.1.2, xác định trước). Phiếu bị loại khi có ít nhất một trong ba điều kiện:
   - không trả lời G1 (BTR hoặc KDD);
   - **bỏ trống** từ 7/30 câu Phần 2 trở lên;
   - **bỏ trống** trọn một lĩnh vực nhiều câu A–E. Lĩnh vực F chỉ có một câu: bỏ trống F1 không là lý do loại phiếu, nhưng vẫn tính vào ngưỡng 7/30 (SAP §1).

   Ở hai điều kiện sau, «bỏ trống» là mã 9; **KDD tính như mã 9**. Mã 8 (người bệnh ghi «không biết/không nhớ») là một câu trả lời, không phải bỏ trống, nên không tính vào ngưỡng loại; nhưng khi tính điểm lĩnh vực thì vẫn tính là thiếu (2.6.1.2). Mã 7 (không sử dụng) không tính là bỏ trống.
   - Việc tính KDD như mã 9 đã chốt ngày 18/10/2026 theo uỷ quyền của chủ nhiệm, kiêm thống kê viên (`_quyet-dinh-bo-bien.md`).
   - Lý do: KDD là câu trả lời không dùng được. Coi nó như bỏ trống là cách thận trọng, đúng ý của ngưỡng loại (phiếu có quá ít câu trả lời dùng được). Cách này cũng khớp quy tắc «tính là thiếu» của SAP §6 và mục 2.6.1.2, và quy tắc điểm lĩnh vực ≥ 80% câu hợp lệ. Đây là quy tắc xử lý mã nhập liệu, không phải sửa đổi SAP.
   - Phiếu bị loại vẫn nằm trong CSDL. Cờ loại do kịch bản phân tích tính; số phiếu bị loại theo từng điều kiện được báo cáo trong sơ đồ tuyển chọn (Hình 3.1 của đề cương).

## 10. Câu hỏi mở và ô chữ tự do

1. Bản xuất **phân tích định lượng** chọn trường cụ thể và **không** gồm 6 trường chữ tự do: `ykiendonggop`, `nghenghiepkhac`, `lydokhamkhac`, `lydo_chon_khac`, `phuongtiendichuyenkhac`, `nguonthongtinbvkhac`.
   - Khi lọc bỏ trường chữ tự do, giữ lại `ma_ban_kham` — biến cụm của phân tích.
2. Sáu trường trên được xuất **riêng**, chỉ kèm `record_id`, sau khi giám sát chất lượng rà lại để chắc không còn thông tin định danh. Bản xuất này giao cho tổ mã hoá câu hỏi mở (2 người mã hoá độc lập + 1 người phân xử, cả ba không thuộc Khoa C1a — 2.6.3 bước 11).

## 11. Đối chiếu sổ chọn mẫu và khoá CSDL

CSDL không giữ ngày khám (`_quyet-dinh-bo-bien.md`). Đối chiếu với Sổ theo dõi chọn mẫu và từ chối (`_so-chon-mau-tu-choi.csv`) làm theo **tầng** của SAP §4 (ngày trong tuần × khung giờ):

1. Với mỗi tầng: số bản ghi trong CSDL so với tổng `so_dong_y` của các dòng `tong_hop` trong sổ (đổi `ngay_khao_sat` sang ngày trong tuần, dùng cùng mã khung giờ ở mục 8).
2. Cộng toàn kỳ: tổng số bản ghi so với tổng số đồng ý, và so với tổng số phiếu trong các biên bản mở hòm.
3. Tầng nào lệch thì truy theo biên bản mở hòm và Sổ giao nhận phiếu. Cần tra một ngày cụ thể thì nhờ Phòng CNTT/QLCL tra bảng ghép khi bảng còn giữ (huỷ trong vòng 30 ngày sau khi hoàn tất đối chiếu và làm sạch — 2.6.4.3).

**Điều kiện khoá CSDL** (2.6.3 bước 12):
- mọi phiếu đã được nhập hai lần và đã hợp nhất;
- luật mức `chan` còn 0 trường hợp chưa giải quyết;
- mọi truy vấn mềm đã có kết luận;
- đã ghép lớp HIS và DQ08, DQ09 bằng 0;
- mọi phiếu đã khoá trong hệ và `kiem-nhat-ky` đạt (chuỗi băm của nhật ký kiểm toán nguyên vẹn);
- đã đối chiếu xong với sổ chọn mẫu;
- đã giao bản xuất câu hỏi mở;
- đã sao lưu bản cuối.

Việc khoá đi theo cổng G5 của hệ thống quản lý nghiên cứu. Người có vai theo quy định của cổng tự ký; trợ lý tự động không ký. Biên bản khoá ghi: số bản ghi, tỷ lệ sai khác theo người nhập và theo lô, số truy vấn theo từng luật, kết quả đối chiếu theo tầng.

## 12. Bảo mật, sao lưu và lưu trữ

- CSDL không chứa thông tin định danh cá nhân (Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15; Nghị định số 356/2025/NĐ-CP — PL F — quản lý dữ liệu).
- CSDL điện tử và bản sao lưu lưu **ngoài Khoa C1a**: trên máy chủ của Bệnh viện do Phòng CNTT quản lý, hoặc trên ổ đĩa mã hoá AES-256 đặt tại Phòng QLCL nếu Phòng CNTT không bố trí được máy chủ; trong cả hai trường hợp, người giữ dữ liệu độc lập quản lý, dữ liệu được mã hoá AES-256, ngoài thư mục đồng bộ đám mây; mỗi người dùng có mã và PIN riêng (PL F — quản lý dữ liệu).
- Không lưu bản sao số liệu cấp cá nhân trên máy tính hay thiết bị của Khoa C1a.
- Người giữ dữ liệu độc lập sao lưu hằng tuần thành hai bản độc lập bằng lệnh `sao-luu` (hệ tự kiểm bản sao), lưu nhật ký cấp quyền và nhật ký truy cập để người giám sát độc lập kiểm tra (PL F — quản lý dữ liệu).
- Phiếu giấy và dữ liệu điện tử được lưu trong thời gian cần cho mục đích nghiên cứu (không ấn định số năm; rà soát khi công bố và mỗi năm một lần), hết mục đích thì huỷ có biên bản (PL F — quản lý dữ liệu).
- **Phương án ngang hàng:** nhập kép bằng Excel theo cùng từ điển và cùng bộ kiểm tra (`tools/nhap_lieu_excel.py`, hướng dẫn `docs/NHAP-LIEU-EXCEL.md`). Các bước 5–11 giữ nguyên: nhập kép độc lập, đối chiếu phiếu gốc, nhật ký.

## Phụ lục 1. Sổ giao nhận phiếu (không ghi thông tin người bệnh)

| Số biên bản mở hòm | Ngày mở hòm | Số phiếu | Người giao (tổ mở hòm) | Người nhận (nhập liệu) | Ngày nhập lần 1 xong | Ngày nhập lần 2 xong | Ngày niêm phong lại | Ghi chú |
|---|---|---|---|---|---|---|---|---|

## Phụ lục 2. Nhật ký hoà giải nhập kép

| record_id | Trường | Giá trị lần 1 | Giá trị lần 2 | Giá trị đúng theo phiếu gốc | Người đối chiếu (giám sát chất lượng) | Ngày | Người ghi vào hệ (người giữ dữ liệu) |
|---|---|---|---|---|---|---|---|

## Phụ lục 3. Nhật ký truy vấn dữ liệu

| Mã luật | record_id | Mô tả | Kết luận (sửa theo phiếu / đúng như phiếu / lý do khác) | Người xử lý | Ngày |
|---|---|---|---|---|---|

---

*Cần bác sĩ kiểm chứng. Bản soạn do trợ lý tự động lập ngày 18/10/2026, sửa ngày 19/12/2026 (phiên bản 1.1), theo đề cương nộp Hội đồng và các quyết định đã ghi trong `_quyet-dinh-bo-bien.md`. Chủ nhiệm đề tài duyệt, ký ban hành và phổ biến cho người thực hiện.*
