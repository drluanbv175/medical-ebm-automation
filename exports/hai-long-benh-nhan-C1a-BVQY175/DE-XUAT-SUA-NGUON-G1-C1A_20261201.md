# ĐỀ XUẤT cho chủ nhiệm — nối kịch bản số lượt mời ở NGUỒN G1 (đã khoá) của đề tài C1a

Đề tài: `hai-long-benh-nhan-C1a-BVQY175` · Ngày soạn: 01/12/2026 · Người soạn: Claude Code (phân xử phản biện máy
lượt 01/12/2026, phiếu #30, khoá `PB|367|mau_thuan_so`; trùng ý phản biện người 29/11, mục Y-10 trong
`PHAN_BIEN_DE_CUONG_NOP_20261129_hai-long-benh-nhan-C1a-BVQY175.md`).

> Máy CHƯA ghi gì vào `study_meta.json`. Hai trường dưới đây là `gate_params.G1` mà chủ nhiệm đã xác nhận khi khoá G1
> (PASS_G1_CONFIRMED). Theo nguyên tắc «sửa đúng khâu rồi khoá», máy không sửa khâu đã khoá. Đề xuất này gộp CÙNG LƯỢT
> mở lại G1 với `DE-XUAT-GATE-PARAMS-G1_20261025.json` (áp khi có số liệu HIS); sau khi ghi, dấu vân tay G1 đổi nên PI
> xác nhận lại G1, rồi sinh lại các khâu sau. Cần bác sĩ kiểm chứng.

## 0. Đã sửa ở đề cương nộp Hội đồng (G2, khâu đang mở)

Mục 2.5.2, gạch «Số người cần mời», nay nối kịch bản cơ sở với kịch bản rủi ro: 15% không đáp ứng cho 1.180–1.250
lượt mời; tỷ lệ đồng ý 60% (ngưỡng tối thiểu của buổi chạy thử, Bảng 2.3, tiêu chí 2) cho khoảng 1.700 lượt; nếu thêm
15% phiếu không hợp lệ ở người đã đồng ý thì khoảng 1.960 lượt [1.000/(0,60 × 0,85) ≈ 1.961] (rủi ro số 1, Bảng F.4).
Danh sách cán bộ đủ 14 vai theo Bảng F.1 (phiếu #31; bộ chuyển khuôn nay tự đồng bộ). Bộ kiểm đề cương nộp: 2 lỗi K20
đã có từ trước, thuộc G4 (đặc tả biến phái sinh, đặc tả phân tích lệch SAP). `g2_quality_gate`:
READY_FOR_IRB_SUBMISSION (không đổi).

## 1. `gate_params.G1.risk_register[0].rui_ro` (Bảng F.4, dòng rủi ro số 1)

- Hiện tại: «Tỷ lệ từ chối cao (nếu tỷ lệ đồng ý chỉ khoảng 60% – ngưỡng tối thiểu của buổi chạy thử – cần khoảng
  1.700 lượt mời)»
- Đề xuất: «Tỷ lệ từ chối cao (nếu tỷ lệ đồng ý chỉ khoảng 60% – ngưỡng tối thiểu của buổi chạy thử – cần khoảng
  1.700 lượt mời; tới khoảng 1.960 lượt nếu thêm 15% phiếu không hợp lệ ở người đã đồng ý)»
- Lý do: 1.700 = 1.000/0,60 chưa tính phiếu không hợp lệ ở người đã đồng ý, trong khi cỡ mẫu dự phòng 15% cho phiếu
  không trả lời HOẶC phiếu lỗi (`gate_params.G3.dropout_source`).

## 2. `gate_params.G1.non_response_plan`

- Hiện tại (đoạn): «ở mức 60% cần khoảng 1.700 lượt mời (rủi ro R1)»
- Đề xuất: «ở mức 60% cần khoảng 1.700 lượt mời, tới khoảng 1.960 lượt nếu thêm 15% phiếu không hợp lệ (rủi ro R1)»

## 3. Tuỳ chọn — `gate_params.G1.budget` (Bảng F.3, in ≈ 1.300 bản)

Phiếu khảo sát và phiếu đồng ý chỉ phát cho người đã đồng ý: ≈ 1.000/0,85 ≈ 1.177 người ở cả hai kịch bản
(1.960 × 0,60 ≈ 1.176) ⇒ 1.300 bản vẫn đủ. Chỉ cần sửa nếu mỗi người được MỜI đều nhận một bản thông tin in (đề cương
dòng ~497 chỉ ghi «điều tra viên giải thích theo Bản thông tin (Phụ lục B)»). Khi đó đề xuất: «≈ 1.300 bản (kịch bản
cơ sở); in bổ sung bản thông tin theo đợt nếu tỷ lệ đồng ý thấp (rủi ro số 1)».

## 4. Đồng bộ hồ sơ đơn vị (G2) khi áp mục 1–2

`study_meta.json → ho_so_don_vi.hdd.phu_luc_10.phan_bon.C1_huy_dong_chon_nguoi_tham_gia` và
`ho_so_don_vi.hdd.phu_luc_11.muc.4a` hiện ghi «tới khoảng 1.700 lượt mời nếu tỷ lệ đồng ý chỉ 60%» — không sai, nhưng
nên thành «tới khoảng 1.700–1.960 lượt mời nếu tỷ lệ đồng ý chỉ 60%» cùng lượt, rồi sinh lại hồ sơ G2
(`run_g2_auto.py --regenerate`).
