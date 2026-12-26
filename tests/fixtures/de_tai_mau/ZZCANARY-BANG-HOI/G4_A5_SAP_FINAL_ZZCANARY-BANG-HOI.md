# Kế hoạch phân tích thống kê — ZZCANARY-BANG-HOI (đề tài mẫu giả lập)

## 1. Quần thể phân tích
- Phiếu hợp lệ: `PhieuHopLe` = 1.

## 3. Phân tích mô tả
- **Kiểm cấu trúc bộ câu hỏi:** giá trị cấu trúc xét qua hai bước. Phiếu được chia ngẫu nhiên hai nửa, phân tầng theo khung giờ và bàn khám. Bước đầu, nửa thứ nhất: phân tích nhân tố khám phá, 29 câu thuộc A–E, tương quan polychoric, số nhân tố theo phân tích song song, phép xoay xiên. Bước sau, nửa còn lại: phân tích nhân tố khẳng định với mô hình năm nhân tố, ước lượng WLSMV. Mức tốt: CFI ≥ 0,95, TLI ≥ 0,95, RMSEA ≤ 0,06, SRMR ≤ 0,08. Mức dùng được: CFI và TLI ≥ 0,90, RMSEA ≤ 0,08.

## 10. Tái lập
- Hạt giống ngẫu nhiên: `set.seed(20260830)`.
