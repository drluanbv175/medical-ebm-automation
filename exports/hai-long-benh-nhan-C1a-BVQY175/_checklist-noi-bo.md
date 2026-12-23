# Danh mục việc còn mở của đề tài C1a — đối chiếu lại với hồ sơ ngày 23/12/2026

_Hồ sơ nội bộ, không nộp Hội đồng. Bản này thay danh mục soạn ngày 07/07/2026 (35 ô, phần lớn đã xong hoặc đã được thay bằng quyết định mới). Bản cũ giữ nguyên văn ở `_luu_tru_20261222/_checklist-noi-bo_ban-07-07_luu-20261223.md`._

> Quyết định khoa học đang có hiệu lực nằm ở đề cương nộp `DE_CUONG_NOP_HOI_DONG_*.md`, kế hoạch phân tích `G4_A5_SAP_FINAL_*.md` và `study_meta.json`. Danh mục này chỉ ghi việc, không ghi lại quyết định. Cần bác sĩ kiểm chứng.

## 1. Trước khi nộp Hội đồng Y đức

- [ ] Ngày ban hành phiên bản 1.0 của đề cương và của hai bản thông tin – phiếu đồng ý (đề cương, trang bìa và Phụ lục B).
- [ ] Danh sách người thực hiện đủ các vai ở trang nhân sự của đề cương, trong đó có người giữ dữ liệu độc lập, người giám sát độc lập và người quản lý nơi cất phiếu đồng ý; kèm chữ ký.
- [ ] Số điện thoại liên hệ của nghiên cứu, của Hội đồng Y đức và nơi nhận yêu cầu rút số liệu trong bản thông tin (Phụ lục B, B1).
- [ ] Đơn giá và thành tiền ở Bảng F.3 (nguồn tự túc).
- [ ] Văn bản cử người giữ dữ liệu độc lập và văn bản đồng ý tiếp nhận lưu trữ của Phòng CNTT hoặc Phòng QLCL, nộp kèm hồ sơ (đề cương, Kế hoạch quản lý dữ liệu).
- [ ] Đọc lại kế hoạch phân tích phiên bản hiện hành rồi xác nhận lại G4: nội dung đã đổi sau lần xác nhận 19/12/2026, gồm cả hạt giống ngẫu nhiên đề xuất 20260830.

## 2. Sau quyết định phê duyệt, trước người tham gia đầu tiên

- [ ] Số và ngày quyết định phê duyệt, bao trùm cả pha phát triển bộ câu hỏi lẫn mẫu chính; điền vào Phụ lục B và nhập ở cổng G2.
- [ ] Mã đăng ký trên OSF Registries (đề cương mục 2.7 và Phụ lục F).
- [ ] Phòng CNTT/QLCL xác nhận bằng văn bản: cấp mã bàn khám giả danh, trích hai mốc giờ và tự giữ bảng ghép mã. Không trích được thì dùng thời gian chờ tự báo cáo theo phương án dự phòng của đề cương.
- [ ] Số liệu lưu lượng theo ngày, khung giờ và bàn khám theo `du_lieu_his/PHIEU-DE-NGHI-TRICH-SO-LIEU-HIS.docx`, để tính bước nhảy chọn mẫu từng tầng.

## 3. Pha phát triển bộ câu hỏi (sau phê duyệt, trước mẫu chính)

- [ ] Hội đồng chuyên gia 6–10 người chấm `pha_cong_cu/phieu_cvi.csv`; tính I-CVI, S-CVI; kết luận có tách câu C6 và C9 hay không (`pha_cong_cu/DE_XUAT_TACH_C6_C9.md`).
- [ ] Phỏng vấn nhận thức 10–15 người bệnh, ghi vào `pha_cong_cu/nhat_ky_phong_van_nhan_thuc*.csv`.
- [ ] Khảo sát thử 50–100 người, đo lại thời lượng điền phiếu và cập nhật bản thông tin.
- [ ] Khoá phiên bản cuối của phiếu (số phiên bản, ngày khoá), trình Hội đồng Y đức chấp thuận rồi mới in.
- [ ] Tập huấn điều tra viên và chạy thử quy trình phát phiếu đồng ý trước, phiếu khảo sát sau.

## 4. Đối chiếu các mục của danh mục cũ không còn mở

| Mục cũ (07/07/2026) | Tình trạng khi đối chiếu 23/12/2026 | Căn cứ |
|---|---|---|
| Tên, chức danh chủ nhiệm | Xong | Trang bìa đề cương nộp |
| Bảng truy xuất nguồn gốc câu hỏi | Xong: 60 mục, không ô trống | `pha_cong_cu/bang_truy_xuat_cau_hoi.csv` |
| Hai tài liệu tách biệt: phiếu đồng ý và phiếu khảo sát | Xong phần soạn; in sau khi khoá phiên bản cuối | Đề cương nộp, Phụ lục B, B1, C |
| Khung thời gian thu thập | Xong ở mức kế hoạch: 05–10/2027 | Đề cương nộp, Bảng F.2 |
| Biến `chuyenkhoa` | Không còn áp dụng: chủ nhiệm xác nhận 14/10/2026 khoa không tách chuyên khoa; đã bỏ khỏi đề cương, mô hình và mẫu nhập liệu | SAP §5; Bảng 2.6 đề cương |
| Mã hoá câu chọn nhiều đáp án `lydo_chon_theoyeucau` | Xong: tám cột nhị phân | `nhap_lieu/MAU_NHAP_LIEU_*.xlsx`, trang `phieu_khao_sat` |
| Thêm 12 biến vào tệp SPSS | Xong: mẫu nhập liệu sinh ngày 22/12/2026 đã có đủ | `nhap_lieu/MAU_NHAP_LIEU_*.sav`, `.sps` |
| Bệnh viện có REDCap hay không | Xong: không có (23/11/2026); dùng hệ nhập liệu cục bộ, phương án ngang hàng Excel | Đề cương nộp, Kế hoạch quản lý dữ liệu |
| Chống trùng người tham gia | Đã đổi cách làm: điều tra viên hỏi trước khi mời | Đề cương nộp, mục chọn mẫu |
| Nơi lưu và chuẩn mã hoá dữ liệu | Xong: ngoài Khoa C1a, máy chủ do Phòng CNTT quản lý hoặc ổ AES-256 tại Phòng QLCL; người giữ dữ liệu độc lập quản lý | Đề cương nộp, Kế hoạch quản lý dữ liệu; `study_meta.json#data_governance` |
| Phần mềm phân tích | Đã đổi: Python là phần mềm chính, R kiểm tra chéo | SAP §10 |
| Tập biến hiệu chỉnh bắt buộc, có đưa học vấn vào hay không | Xong: học vấn không thuộc mô hình chính, có phân tích nhạy cảm thêm biến này | SAP §5, §9 |
| Phân tích nhóm nhỏ | Xong: không định trước nhóm nhỏ nào | SAP, mục nhóm nhỏ tiền định |
| Kiểm giả định tỷ số chênh tỷ lệ | Không phải việc chuẩn bị: máy tự chạy ở G6 khi có dữ liệu | SAP §4 |
| Điền `gate_params.G4` | Đã xác nhận 19/12/2026; nay cần xác nhận lại (mục 1) | `study_meta.json` |
| Bộ công cụ G5 | Xong phần dựng, chờ dữ liệu thật | `G5_A6_DATA_MGMT_*.md` |
