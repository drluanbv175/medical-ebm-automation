# RISK REGISTER SỐNG (A13b) — ZZCANARY-CAT-NGANG-MO-TA
> [DỰ THẢO] Mức xác suất/tác động phải được nhóm nghiên cứu hiệu chỉnh (thang Thấp · Trung bình · Cao).

| ID | Loại | Rủi ro | Xác suất | Tác động | Giảm thiểu trước | CAPA nếu xảy ra | Chủ nhân | Trạng thái | Ngày rà |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Tuyển mẫu | Không đạt cỡ mẫu kế hoạch trong thời gian thu thập | Trung bình | Trung bình | Theo dõi tiến độ tuyển hằng tháng so với kế hoạch | Kéo dài thời gian thu thập theo sửa đổi đề cương đã được chấp thuận | Chủ nhiệm đề tài | Mở | [CẦN NGƯỜI RÀ] |
| R2 | Sai lệch | Sai lệch chọn hoặc sai lệch thông tin làm lệch ước lượng chính so với giá trị thật | Trung bình | Trung bình | Áp dụng đúng các biện pháp trong bảng kiểm soát sai lệch của đề cương | Phân tích độ nhạy theo kế hoạch; nêu chiều sai lệch ở phần hạn chế | Nhà phương pháp | Mở | [CẦN NGƯỜI RÀ] |
| R3 | Phân tích số liệu | Dữ liệu thiếu vượt mức dự kiến làm sai kết quả phân tích | Trung bình | Trung bình | Báo tỷ lệ thiếu từng biến; xử lý dữ liệu thiếu đúng kế hoạch phân tích đã khoá | Báo cáo song song phân tích trên ca đủ dữ liệu; ghi sai lệch so với kế hoạch | Thống kê viên | Mở | [CẦN NGƯỜI RÀ] |
| R4 | Dữ liệu cá nhân | Lộ dữ liệu người tham gia khi trích xuất hoặc chép tệp | Trung bình | Trung bình | Khử định danh trước phân tích; phân quyền và sao lưu theo kế hoạch quản lý dữ liệu | Báo sự cố theo quy trình đơn vị; đánh giá tác động | Quản lý dữ liệu | Mở | [CẦN NGƯỜI RÀ] |

## Quy tắc cập nhật
- Rà sau mỗi cổng và khi có protocol amendment.
- Ghi mọi thay đổi vào `study_meta.json → gate_params.G1.risk_register` (giữ dòng cũ, cập nhật trạng thái, ngày rà,
  nguyên nhân và CAPA) rồi chạy lại G1 — tệp .md này được SINH LẠI, sửa tay sẽ bị ghi đè (bản sửa tay được sao lưu).

> Cần bác sĩ kiểm chứng.
