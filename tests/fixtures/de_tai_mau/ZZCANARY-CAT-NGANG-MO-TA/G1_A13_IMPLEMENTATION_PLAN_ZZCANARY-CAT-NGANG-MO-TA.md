# KẾ HOẠCH TRIỂN KHAI (A13) — ZZCANARY-CAT-NGANG-MO-TA
> [DỰ THẢO] Đơn giá, nhân sự và thời lượng thật do chủ nhiệm/đơn vị xác nhận.

## RACI
Vai trò đã khai (`gate_params.G1.team_roles`): Chủ nhiệm (PI), thống kê viên, quản lý dữ liệu — vai trò, không ghi danh tính

## GANTT theo cổng
| Chặng | Phụ thuộc | Thời lượng | Mốc nghiệm thu |
|---|---|---|---|
| G0–G1 | Không | theo lịch đã khai | Thiết kế + protocol map |
| G2 | G1 | theo lịch đã khai | IRB/registration — ★ mốc cứng, chữ ký: G2 (IRB) |
| G3–G4 | G1 | theo lịch đã khai | Cỡ mẫu + SAP lock — ★ mốc cứng, chữ ký: G4 (STATISTICIAN/PI) |
| G5 | G2/G4 | theo lịch đã khai | Pilot/SOP/data tools — ★ mốc cứng, chữ ký: G5 (DATA_MANAGER/PI) |
| G6–G10 | Data lock | theo lịch đã khai | Analysis/report/review/closeout — ★ mốc cứng, chữ ký: G8 (INDEPENDENT_PEER_REVIEWER), G9 (PI), G10 (PI) |

Lịch đã khai (`gate_params.G1.study_schema_timeline`): Sàng lọc → đồng ý tham gia → đo huyết áp và phỏng vấn một lần tại lần khám

## KINH PHÍ
| Nhóm chi phí | Số lượng | Đơn giá có nguồn | Thành tiền | Trạng thái |
|---|---:|---:|---:|---|
| Nhân công | [CẦN] | [CẦN CHỦ NHIỆM ẤN ĐỊNH] | [CẦN] | Dự thảo |
| Thu thập dữ liệu (in phiếu, nhập liệu, đi lại…) | [CẦN] | [CẦN] | [CẦN] | Dự thảo |
| Xét nghiệm/cận lâm sàng (chỉ khi đề cương có) | [CẦN] | [CẦN] | [CẦN] | Dự thảo |
| Dữ liệu/phần mềm | [CẦN] | [CẦN] | [CẦN] | Dự thảo |
| Công bố/lưu trữ | [CẦN] | [CẦN] | [CẦN] | Dự thảo |

> Khai kinh phí ở `gate_params.G1.budget` (mỗi dòng: nhom/so_luong/don_gia/thanh_tien/trang_thai) rồi chạy lại G1 — máy không tự đặt đơn giá.

## QUALITY-BY-DESIGN
- Critical-to-quality factors và quality tolerance limits đã khai (`gate_params.G1.critical_to_quality`): Đo huyết áp chuẩn hoá (máy đã hiệu chuẩn, 2 lần đo)
- Monitoring và escalation đã khai (`gate_params.G1.monitoring_plan`): Giám sát chất lượng dữ liệu hằng tháng

> Cần bác sĩ kiểm chứng.
