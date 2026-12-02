# ĐỀ CƯƠNG NGHIÊN CỨU NGẪU NHIÊN MENDEL HAI MẪU: CHỈ SỐ KHỐI CƠ THỂ VÀ BỆNH THẬN MẠN

## THÔNG TIN CHUNG VỀ ĐỀ TÀI

| Kinh phí | Nguồn kinh phí của bệnh viện chủ trì |

# 1. ĐẶT VẤN ĐỀ

Nghiên cứu quan sát cho thấy phơi nhiễm béo phì liên quan với kết cục bệnh thận mạn, nhưng chưa rõ quan hệ nhân quả [1]. Thiết kế ngẫu nhiên Mendel được dùng vì biến thể di truyền phân bố ngẫu nhiên khi thụ thai, giúp hạn chế nhiễu và nhân quả ngược.

# 2. MỤC TIÊU

1. Ước tính tác động nhân quả của chỉ số khối cơ thể lên nguy cơ bệnh thận mạn dưới ba giả định của biến công cụ.

# 3. PHƯƠNG PHÁP

## 3.1. Thiết kế nghiên cứu

Ngẫu nhiên Mendel hai mẫu dùng thống kê tóm tắt GWAS công khai của quần thể tổ tiên châu Á. Ba giả định: giả định liên quan (biến thể liên quan mạnh với phơi nhiễm), giả định độc lập (biến thể độc lập với các yếu tố nhiễu) và giả định loại trừ (biến thể chỉ tác động lên kết cục qua phơi nhiễm).

## 3.2. Đối tượng nghiên cứu

Dữ liệu GWAS phơi nhiễm gồm 163.835 người châu Á; dữ liệu kết cục gồm 47.000 người châu Á. Lực thống kê được tính bằng công cụ mRnd.

## 3.3. Biến số nghiên cứu

Tiêu chí chọn biến thể di truyền: SNP liên quan với phơi nhiễm ở ngưỡng p < 5×10⁻⁸, loại mất cân bằng liên kết bằng clumping; chỉ giữ biến thể có MAF trên 0,01 sau kiểm soát chất lượng. Phơi nhiễm được đo bằng chỉ số khối cơ thể chuẩn hoá. Kết cục bệnh thận mạn xác định theo mã ICD-10 N18.

## 3.4. Phân tích số liệu

Ước tính chính bằng IVW (nghịch đảo phương sai), tác động tính trên mỗi độ lệch chuẩn của chỉ số khối cơ thể; các SNP được kết hợp với trọng số theo sai số chuẩn. Hai mẫu dùng cùng bộ đồng biến (tuổi, giới, thành phần chính). Độ mạnh công cụ đánh giá bằng thống kê F; đa hiệu đánh giá bằng hệ số chặn MR-Egger. Phân tích độ nhạy gồm MR-Egger, trung vị có trọng số và bỏ lần lượt từng SNP; MR-Egger dựa trên giả định InSIDE. Phân tích bằng gói TwoSampleMR phiên bản 0.6.8 trên R 4.4.1, giữ thiết lập mặc định của gói.

## 3.5. Đạo đức nghiên cứu

Đề tài dùng dữ liệu tóm tắt công khai, các nghiên cứu gốc đã được Hội đồng Đạo đức phê duyệt và người tham gia đã đồng ý; đề cương vẫn trình Hội đồng Đạo đức của bệnh viện.

# 4. DỰ KIẾN KẾT QUẢ

Hai mẫu tương đồng quần thể tổ tiên châu Á; mức chồng lấn mẫu giữa hai nguồn được ước tính. Bảng liệt kê hệ số liên quan của từng SNP với phơi nhiễm và kết cục. Kết quả trình bày tỷ số chênh trên mỗi độ lệch chuẩn kèm khoảng tin cậy 95%. Không đồng nhất giữa các biến thể đánh giá bằng thống kê Cochran Q.

# 5. HẠN CHẾ

Vi phạm giả định loại trừ do đa hiệu có thể làm sai lệch ước tính. Kết quả khó khái quát cho quần thể có tổ tiên khác.

# 6. ĐĂNG KÝ NGHIÊN CỨU VÀ PHỔ BIẾN KẾT QUẢ

Đề cương đăng ký trên OSF. Dữ liệu GWAS tải từ cổng công khai; mã phân tích được chia sẻ trên kho lưu trữ công khai.
