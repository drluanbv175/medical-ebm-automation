# Kế hoạch phân tích thống kê — ZZCANARY-BANG-HOI (đề tài mẫu giả lập)

## 1. Quần thể phân tích
- Phiếu hợp lệ: `PhieuHopLe` = 1.

## 3. Phân tích mô tả
- **Đặc tính đo lường của bộ câu hỏi:** (1) phân bố điểm từng lĩnh vực; (2) Cronbach's alpha từng lĩnh vực; (3) giá trị cấu trúc: chia ngẫu nhiên hai nửa mẫu, phân tầng theo khung giờ và bàn khám; nửa thứ nhất — phân tích nhân tố khám phá trên 29 câu A–E (tương quan polychoric, số nhân tố theo phân tích song song, phép xoay xiên); nửa thứ hai — phân tích nhân tố khẳng định mô hình năm nhân tố A–E trên cùng 29 câu (ước lượng WLSMV). Phù hợp tốt khi CFI ≥ 0,95, TLI ≥ 0,95, RMSEA ≤ 0,06 và SRMR ≤ 0,08; chấp nhận được khi CFI và TLI ≥ 0,90 và RMSEA ≤ 0,08. Không sửa mô hình theo chỉ số hiệu chỉnh.

## 10. Tái lập
- Hạt giống ngẫu nhiên: `set.seed(20260830)`.
