# ĐỀ XUẤT cho chủ nhiệm — căn mốc «90 ngày» của định nghĩa bệnh thận mạn theo đúng KDIGO 2024

Đề tài: `btm-dtd2-ngoai-tru-BVQY175` · Ngày soạn: 30/11/2026 · Người soạn: Claude Code (phiên sửa tại nguồn theo
phiếu `PHIEU-SUA-DE-CUONG-A12_20261130.md`, mục B9/B10).

> Máy CHƯA ghi gì vào `study_meta.json`, `_bien-phai-sinh.csv` hay hồ sơ CVI đã gửi chuyên gia. Mốc này nằm trong
> `gate_params` do chủ nhiệm đã xác nhận ở G0/G1, và công thức biến phái sinh do PI/thống kê viên duyệt, nên máy chỉ
> soạn đề xuất kèm câu chữ thay thế. Cần bác sĩ kiểm chứng.

## 1. Phát hiện (A12, đối chiếu toàn văn)

- **KDIGO 2024** (Kidney Int 2024;105(4S):S117–S314; PMID 38490803;
  [doi:10.1016/j.kint.2023.10.018](https://doi.org/10.1016/j.kint.2023.10.018)) định nghĩa tính mạn là tồn tại
  **tối thiểu 3 tháng (> 90 ngày)**.
- **KDIGO 2022** về ĐTĐ trong bệnh thận mạn (Kidney Int 2022;102(5S):S1–S127; PMID 36272764;
  [doi:10.1016/j.kint.2022.06.008](https://doi.org/10.1016/j.kint.2022.06.008)) ghi albumin niệu/eGFR giảm kéo dài
  **hơn 3 tháng**.
- Đề tài đang dùng **«cách nhau từ 90 ngày»** (công thức `co_hai_lan(..., cach_ngay=90)` so `>=`), tức đếm cả cặp đo
  cách nhau ĐÚNG 90 ngày — cặp này chưa đạt «> 90 ngày» của KDIGO.
- Yêu cầu «hai lần bất thường của CÙNG một dấu ấn» là định nghĩa vận hành của đề tài, không phải câu chữ của KDIGO.

Trạng thái hiện tại của đề cương (đã sửa trung thực, không đổi định nghĩa): dòng 256, 355, 357, 376 ghi «ít nhất 90
ngày» và nói rõ KDIGO đòi > 90 ngày, còn mốc ít nhất 90 ngày là định nghĩa vận hành của đề tài.

## 2. Hai phương án

| | Phương án | Hệ quả |
|---|---|---|
| **A (đề xuất)** | Căn đúng KDIGO: «cách nhau **trên** 90 ngày» (`cach_ngay=91`, giữ phép so `>=`) | Định nghĩa trùng khuyến cáo được dẫn; phản biện không bắt được độ lệch. Chạm G0 → G1 → G2 → G3 (chi tiết mục 3). |
| B | Giữ «ít nhất 90 ngày», ghi là định nghĩa vận hành | Không phải mở lại khâu nào; đề cương đã ghi trung thực như vậy. Độ lệch so với KDIGO vẫn còn (một ngày). |

Lý do đề xuất A: đề tài tự nhận «theo KDIGO 2024» ở kết cục phụ 1 và ở biện pháp kiểm soát sai lệch; dẫn một
khuyến cáo thì định nghĩa phải khớp nguyên văn khuyến cáo đó. Dữ liệu chưa thu (G5 chưa chạy), nên sửa bây giờ không
làm hỏng số liệu nào.

## 3. Nếu chọn A — sửa tại NGUỒN theo đúng thứ tự khâu

**G0 — `study_meta.json → gate_params.G0.outcomes[1]`** (chủ nhiệm ghi):
- Hiện tại: «…xác nhận bằng 2 lần đo cách nhau từ 90 ngày…»
- Thay bằng: «…xác nhận bằng 2 lần đo cách nhau trên 90 ngày (KDIGO 2024: tối thiểu 3 tháng, > 90 ngày)…»
- Sau đó: `python tools/run_g0_auto.py --study btm-dtd2-ngoai-tru-BVQY175 --dung-lai-a1 --chi-van-ban` → chủ nhiệm
  xác nhận lại G0 → khoá.

**G1 — `gate_params.G1.secondary_outcomes[0]` và `gate_params.G1.bias_controls[5].bien_phap`** (chủ nhiệm ghi):
- «bất thường ở 2 lần đo cách nhau từ 90 ngày» → «bất thường ở 2 lần đo cách nhau trên 90 ngày»
- «Xác nhận tính mạn bằng 2 lần đo bất thường cách nhau từ 90 ngày theo KDIGO 2024» → «… cách nhau trên 90 ngày theo
  KDIGO 2024»
- Sau đó: `python tools/run_g1_auto.py --study btm-dtd2-ngoai-tru-BVQY175 --dung-lai-ho-tro` → kiểm `g1_quality_gate`
  → khoá lại G1.

**G2 — đề cương nộp Hội đồng** (máy làm sau khi G0/G1 khoá lại): dòng 256, 355, 357, 376 đổi «ít nhất 90 ngày» →
«trên 90 ngày» và bỏ câu giải thích độ lệch; xuất lại Word; kiểm `kiem_de_cuong_nop_hoi_dong`, A12.

**G3 — `_bien-phai-sinh.csv`** (đã khoá ngoài thứ tự, phải kiểm và khoá lại):
- `egfr_thap_xn`, `alb_xn`: mô tả «cách nhau trên 90 ngày», công thức `cach_ngay=91`.
- Đổi công thức ⇒ cột `nguoi_duyet` của hai biến chuyển `HET_HIEU_LUC`; PI hoặc thống kê viên duyệt lại bằng
  `tools/bien_phai_sinh.py`. Ba biến phụ thuộc cần xem lại cùng lúc: `phan_loai_btm`, `chi_dinh_raasi`,
  `chi_dinh_raasi_alb`.
- `G3_BO_BIEN_SO` có 14 chỗ «cách nhau từ 90 ngày» — sinh lại từ nguồn, không sửa tay.

**Kiểm định nội dung (CVI)**: hồ sơ đã gửi chuyên gia ngày 23/11 (`pha_cong_cu/`, mục 9 `egfr_thap_xn` và mục 10
`alb_xn`) giữ nguyên làm hồ sơ lịch sử. Ở vòng 2 (02–09/12/2026) đưa hai mục này vào chấm lại với định nghĩa mới, ghi
lý do đổi.

**G4 — SAP** (chưa được làm tiếp; sinh lại sau khi G2 khoá): dòng 37 và 64 «từ 90 ngày» theo định nghĩa mới.

## 4. Việc G4 phải theo khi mở lại (không phụ thuộc lựa chọn A/B)

- **B12 — dữ liệu thiếu**: đề cương nay ghi m = 20, nâng m bằng tỷ lệ ca có thiếu (làm tròn lên) khi tỷ lệ này vượt
  20% (quy tắc của White, Royston & Wood 2011 [61]); PMM dùng cho mọi biến, kể cả nhị phân và phân loại, là **lựa
  chọn của đề tài** (khớp bộ phân tích đã kiểm: `run_stats_analysis.BoGanPMM` và hàm `mice.impute.pmmboot` của
  cầu nối R — PMM kiểu 1 tham số bootstrap, k = 10 người cho). SAP G4 phải ghi đúng hai điểm này.
- **B16(b) — ba trường `sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`**: đề cương xếp vào «ô lặp của một định nghĩa đã
  chấm»; ghi lại cách xếp này trong biên bản CVI vòng 2.

## 5. Chủ nhiệm trả lời

- «Chọn A» (kèm phần sửa nếu có) ⇒ chủ nhiệm ghi ba trường `gate_params` ở mục 3, máy chạy lại G0 → G1 → G2 → G3 theo
  thứ tự và báo từng khâu đã khoá.
- «Chọn B» ⇒ giữ nguyên; đề cương đã ghi trung thực.

Cần bác sĩ kiểm chứng.
