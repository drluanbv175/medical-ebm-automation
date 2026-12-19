# Bộ biến số đề tài (G3-T2) · btm-dtd2-ngoai-tru-BVQY175

<!-- TRANG-THAI:BAT-DAU -->
> **[CẦN PI DUYỆT]** Máy soạn ngày 2026-12-12 từ bộ biến máy của đề tài (`_bo-bien-rieng.csv`, `_bien-phai-sinh.csv`, `_ma-tran-muc-tieu-bien.csv`, `_ma-thieu-theo-bien.csv`). Khi PI đã duyệt, bảng này là NGUỒN NGƯỜI DUYỆT: từ điển nhập liệu G5, mẫu nhập Excel/SPSS và tệp SPSS/R phải khớp bảng này (G5-AUTO-11). Bản nháp CHƯA duyệt KHÔNG được tính là nguồn người duyệt, vì máy so với bảng do chính nó sinh ra là vòng tròn.
>
> **PI làm:** (1) đọc từng dòng — tên, nhãn, loại, giá trị hợp lệ, vai trò, mục tiêu, bắt buộc, điều kiện hiện; (2) sai ở đâu thì sửa thẳng trong tệp này, hoặc yêu cầu sửa bộ biến máy rồi soạn lại; (3) khi đồng ý, ghi vào `study_meta.json` → `gate_params.G3.bo_bien_so_duyet` = `{"reviewed_at": "<ISO-8601>", "dau_van_tay": "<dấu>"}`, dấu lấy từ lệnh `python3 tools/bang_bien_g3.py trang-thai --study btm-dtd2-ngoai-tru-BVQY175` (tính trên nội dung HIỆN TẠI; sửa bảng sau khi ghi thì phải ghi lại). Agent KHÔNG ghi xác nhận này. Khung trạng thái này không tính vào dấu — PI có thể đổi dòng «[CẦN PI DUYỆT]» thành «ĐÃ DUYỆT <ngày>».
<!-- TRANG-THAI:KET-THUC -->

<!-- BANG-BIEN-G3: may-soan ngay=2026-12-12 dau_nguon=dd6927440955fd7f dau_soan=919d3a528eafcf70 dau_khung=db51f93fa281bf6c -->

## 1. Tóm tắt

- **62 trường nhập** trong 7 biểu mẫu: `sang_loc_ho_so` (17), `thong_tin_chung` (8), `dtd_benh_kem` (12), `xet_nghiem_than` (13), `ket_qua_creat` (2), `ket_qua_uacr` (2), `thuoc` (8).
- **40 biến phái sinh** tính ở bước phân tích (không nhập tay).
- **Ma trận mục tiêu → biến:** 23 dòng, 3 mục tiêu.
- Không có trường định danh: đúng.

## 2. Bảng bộ biến (trường nhập)

**Biểu mẫu `sang_loc_ho_so`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `record_id` | Mã nghiên cứu | chữ tự do | chữ tự do | sang_loc_ho_so | — | — | — | có | — | Dạng BTM-001, BTM-002… cấp theo thứ tự mở hồ sơ. KHÔNG dùng mã người bệnh của eHospital | Sàng lọc, chọn mẫu, chất lượng | Nhận dạng bản ghi | — | Khoá bản ghi; nối với sổ chọn mẫu qua số thứ tự ngẫu nhiên |
| `thu_tu_ngau_nhien` | Số thứ tự của hồ sơ trong danh sách đã xếp ngẫu nhiên | số nguyên | 1 – 100000 | sang_loc_ho_so | — | — | — | có | — | Số dòng trong danh sách khung mẫu sau khi xếp ngẫu nhiên (đã ghi hạt giống) | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Chứng minh mở hồ sơ đúng thứ tự ngẫu nhiên (CTQ 2) |
| `nguoi_trich` | Người trích | chọn một | 1, Chủ nhiệm; 2, Người trích lại (kiểm chứng 10%) | sang_loc_ho_so | — | — | — | có | — | Bản trích lại 10% nhập vào một kho nhập liệu riêng dùng chung từ điển này, giữ nguyên mã nghiên cứu | Sàng lọc, chọn mẫu, chất lượng | Kiểm soát chất lượng | — | Đo đồng thuận giữa hai người trích (CTQ 3, R9) |
| `ngay_trich` | Ngày trích hồ sơ | ngày | 2026-12-14 – 2027-12-31 | sang_loc_ho_so | — | — | — | có | — | Không sớm hơn ngày Hội đồng Y đức phê duyệt (T0) | Sàng lọc, chọn mẫu, chất lượng | Kiểm soát chất lượng | — | Truy vết tiến độ trích |
| `thoi_gian_trich_phut` | Thời gian trích hồ sơ này (phút) | số nguyên | 1 – 240 | sang_loc_ho_so | — | — | — | không | — | Bắt buộc ghi ở 10 hồ sơ đầu để ước tổng thời gian trích (sổ rủi ro R8) | Sàng lọc, chọn mẫu, chất lượng | Kiểm soát chất lượng | — | Biện pháp giảm thiểu rủi ro R8 |
| `ho_so_mo_duoc` | Mở được hồ sơ trên eHospital | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | — | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Sơ đồ chọn STROBE/RECORD: lý do «không mở được hồ sơ» |
| `tc_tuoi18` | Từ 18 tuổi trở lên tại lượt khám đầu tiên trong năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn chọn 1 — G1 đã chốt |
| `tc_e11` | Có mã E11 (chẩn đoán chính hoặc kèm theo) ở ít nhất một lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn chọn 2 — G1 đã chốt |
| `tc_2luot` | Có từ 2 lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn chọn 3 — G1 đã chốt |
| `sl_tuoi` | Nếu chỉ có 1 lượt khám: tuổi (năm) tại lượt khám đó | số nguyên | 0 – 110 | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | Chỉ ghi khi câu 9 = Không; so sánh người bị loại với mẫu (SAP §1) | Sàng lọc, chọn mẫu, chất lượng | Mô tả người bị loại | — | So sánh người bị loại vì chỉ có 1 lượt khám với mẫu (SAP §1; G1 «Sai lệch chọn do tiêu chí từ 2 lượt khám») |
| `sl_gioi` | Nếu chỉ có 1 lượt khám: giới | chọn một | 1, Nam; 2, Nữ | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | — | Sàng lọc, chọn mẫu, chất lượng | Mô tả người bị loại | — | Như trên |
| `sl_nhom_doi_tuong` | Nếu chỉ có 1 lượt khám: nhóm đối tượng khám tại lượt khám đó | chọn một | 1, Quân nhân; 2, Bảo hiểm y tế; 3, Dịch vụ; 4, Khác | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | — | Sàng lọc, chọn mẫu, chất lượng | Mô tả người bị loại | — | Như trên |
| `lt_loc_ghep` | Đang lọc máu hoặc đã ghép thận (mã Z49, Z99.2, Z94.0, T86.1 hoặc chỉ định lọc máu trên eHospital) | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn loại 1 — G1 đã chốt |
| `lt_thai` | Có thai trong năm 2026 (mã chương O hoặc Z33) | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn loại 2 — G1 đã chốt |
| `lt_dtd_khac` | Có mã E10, E12 hoặc E13 ở bất kỳ lượt khám nào năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Tiêu chuẩn loại 3 — G1 đã chốt |
| `trung_nguoi` | Người bệnh này đã có trong mẫu dưới một mã nghiên cứu khác | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Chống trùng (R5) — G1 đã chốt |
| `du_tieu_chuan` | Đủ tiêu chuẩn — đưa vào mẫu (máy tự tính) | tính tự động (calc) | công thức: if([ho_so_mo_duoc] = '1' and [tc_tuoi18] = '1' and [tc_e11] = '1' and [tc_2luot] = '1' and [lt_loc_ghep] = '0' and [lt_thai] = '0' and [lt_dtd_khac] = '0' and [trung_nguoi] = '0', 1, 0) | sang_loc_ho_so | — | — | — | không | — | 1 = đưa vào mẫu; 0 = loại, ghi lý do qua các câu trên. Trích tiếp hồ sơ kế tiếp cho tới khi đủ 385 hồ sơ có giá trị 1 | Sàng lọc, chọn mẫu, chất lượng | Chọn mẫu | — | Đếm cỡ mẫu theo G3 và dựng sơ đồ chọn |

**Biểu mẫu `thong_tin_chung`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `tuoi` | Tuổi (năm) tại lượt khám đầu tiên trong năm 2026 | số nguyên | 18 – 110 | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — | 1. Nhân khẩu học | Biến giải thích MT3; biến của phương trình eGFR | LOINC 30525-0 (tham khảo) | G0 chốt; CKD-EPI 2021 cần tuổi; chỉ ghi tuổi, không ghi dữ kiện gần định danh |
| `gioi` | Giới | chọn một | 1, Nam; 2, Nữ | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — | 1. Nhân khẩu học | Biến giải thích MT3; biến của phương trình eGFR | — | G0 chốt; CKD-EPI 2021 cần giới |
| `nhom_doi_tuong` | Nhóm đối tượng khám tại lượt khám đầu tiên trong năm 2026 | chọn một | 1, Quân nhân; 2, Bảo hiểm y tế; 3, Dịch vụ; 4, Khác | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — | 1. Nhân khẩu học | Biến giải thích MT3 | — | G0 chốt (quân nhân / BHYT / dịch vụ) |
| `so_luot_kham` | Số lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | số nguyên | 2 – 200 | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — | 6. Phơi nhiễm, biến giải thích | Biến giải thích MT3 | — | G0 chốt |
| `ngay_kham_dau` | Ngày lượt khám đầu tiên tại Khoa Khám bệnh năm 2026 | ngày | 2026-01-01 – 2026-12-31 | thong_tin_chung | — | — | — | có | [du_tieu_chuan] = '1' | — | 9. Theo dõi, an toàn | Thời gian quan sát (phân tích độ nhạy) | — | Sai lệch «thời gian quan sát không đều» — độ nhạy: lượt khám đầu trước 01/07/2026 |
| `ngay_kham_cuoi` | Ngày lượt khám cuối cùng tại Khoa Khám bệnh năm 2026 | ngày | 2026-01-01 – 2026-12-31 | thong_tin_chung | — | — | — | có | [du_tieu_chuan] = '1' | — | 9. Theo dõi, an toàn | Mốc xác định thuốc đang dùng (MT2) | — | «Đang dùng» = có đơn tại lượt khám cuối (G1) |
| `phong_kham_chinh` | Nhóm phòng khám theo dõi chính | chọn một | 1, Nội tiết; 2, Nội chung (nội tổng hợp); 3, Khác | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | Nhóm phòng (nội tiết; nội chung, tức nội tổng hợp; khác) có nhiều lượt khám nhất năm 2026; bằng nhau thì lấy nhóm phòng của lượt khám cuối. Mỗi mã phòng khám trên eHospital quy về đúng một nhóm theo bảng ánh xạ mã phòng khám ở sổ khung mẫu (Phụ lục E của đề cương) | 6. Phơi nhiễm, biến giải thích | Biến giải thích MT3 (đồng thời xử lý cụm) | — | G0 chốt; bảng sai lệch G1 (nhiễu và cụm ở MT3) |
| `ma_bs_chinh` | Mã giả danh bác sĩ phụ trách chính | chữ tự do | chữ tự do | thong_tin_chung | cum | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | Bác sĩ có nhiều lượt khám nhất năm 2026; bằng nhau thì bác sĩ của lượt khám cuối. Ghi mã giả danh dạng BS-01, BS-02… theo bảng nối mã giữ riêng tại đơn vị (KHÔNG ghi họ tên hay mã nhân viên); dùng cho sai số chuẩn theo cụm bác sĩ ở MT3 | — | — | — | — |

**Biểu mẫu `dtd_benh_kem`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `nam_chan_doan_dtd` | Năm được chẩn đoán đái tháo đường (theo bệnh án) | số nguyên | 1950 – 2026 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS | 2. Bệnh nền, tiền sử | Biến giải thích MT3 (qua thời gian mắc ĐTĐ) | — | G0 chốt |
| `tha` | Tăng huyết áp: có mã I10–I15 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | yeu_to | 3 | eHospital — mục C | có | [du_tieu_chuan] = '1' | — | 2. Bệnh nền, tiền sử | Biến giải thích MT3; điều kiện chỉ định ACEi/ARB (MT2) | ICD-10 I10–I15 | G0 chốt; KDIGO 2022 (chỉ định ACEi/ARB) |
| `ascvd` | Bệnh tim mạch do xơ vữa: có mã I20–I25, I63–I66, G45, I70, I73.9, Z95.1 hoặc Z95.5 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — | 2. Bệnh nền, tiền sử | Biến giải thích MT3 | ICD-10 (danh mục ở Phụ lục mã) | G0 chốt («bệnh tim mạch do xơ vữa hoặc suy tim») |
| `suy_tim` | Suy tim: có mã I50, I11.0, I13.0 hoặc I13.2 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — | 2. Bệnh nền, tiền sử | Biến giải thích MT3 | ICD-10 I50, I11.0, I13.0, I13.2 | G0 chốt |
| `ma_btm_ghi_nhan` | Có mã bệnh thận mạn hoặc biến chứng thận do ĐTĐ (N18, E11.2, N08.3) ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — | 2. Bệnh nền, tiền sử | Định nghĩa kết cục Phụ 2 (BTM chưa được ghi nhận) | ICD-10 N18, E11.2, N08.3 | Kết cục Phụ 2 (G1) |
| `ma_than_mo_rong` | Có mã thận khác (N19, I12, I13, R80) ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — | 2. Bệnh nền, tiền sử | Phân tích độ nhạy kết cục Phụ 2 | ICD-10 N19, I12, I13, R80 | Danh mục mã mở rộng — phân tích độ nhạy |
| `can_nang` | Cân nặng (kg) tại lượt khám gần nhất có ghi cả cân nặng và chiều cao | số | 25 – 250 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS | 3. Lâm sàng | Biến của BMI (biến giải thích MT3) | LOINC 29463-7 (tham khảo) | G0 chốt BMI |
| `chieu_cao` | Chiều cao (cm) tại cùng lượt khám đó | số | 120 – 220 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS | 3. Lâm sàng | Biến của BMI | LOINC 8302-2 (tham khảo) | G0 chốt BMI |
| `bmi` | BMI (kg/m², máy tự tính) | tính tự động (calc) | công thức: round([can_nang] / (([chieu_cao] / 100) ^ 2), 1) | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | — | 3. Lâm sàng | Biến giải thích MT3 | — | G0 chốt |
| `co_hba1c` | Có kết quả HbA1c trong eHospital năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — | 4. Cận lâm sàng | Biến giải thích MT3 (chỉ báo đã làm HbA1c) | — | HbA1c thiếu không ngẫu nhiên: người không được làm HbA1c nhiều khả năng cũng không được làm UACR |
| `hba1c_gt` | HbA1c gần nhất năm 2026 (%) | số | 3 – 20 | dtd_benh_kem | — | — | — | có | [co_hba1c] = '1' | Kết quả báo theo mmol/mol thì đổi: % = mmol/mol × 0,0915 + 2,15 | 4. Cận lâm sàng | Biến giải thích MT3 | LOINC 4548-4 (tham khảo) | G0 chốt |
| `hba1c_ngay` | Ngày làm HbA1c gần nhất | ngày | 2026-01-01 – 2026-12-31 | dtd_benh_kem | — | — | — | có | [co_hba1c] = '1' | — | 4. Cận lâm sàng | Kiểm soát chất lượng | — | Kiểm kết quả nằm trong cửa sổ |

**Biểu mẫu `xet_nghiem_than`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `so_lan_creat` | Số kết quả creatinin huyết thanh trong eHospital năm 2026 | số nguyên | 0 – 100 | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | Đếm theo bảng ánh xạ tên xét nghiệm đã duyệt; 0 = không có kết quả nào; phải bằng số lần lặp đã nhập ở form ket_qua_creat | 4. Cận lâm sàng | Định nghĩa kết cục chính XN_DU | LOINC 14682-9 / 2160-0 (tham khảo) | Kết cục chính (G1) |
| `creat_don_vi` | Đơn vị creatinin trên eHospital | chọn một | 1, µmol/L; 2, mg/dL | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | — | 4. Cận lâm sàng | Tính eGFR | — | CTQ 5 (đúng đơn vị) |
| `so_lan_uacr` | Số kết quả UACR (tỷ số albumin/creatinin niệu) trong eHospital năm 2026 | số nguyên | 0 – 60 | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | CHỈ dạng tỷ số albumin/creatinin. Nồng độ microalbumin niệu đơn thuần và que nhúng ghi ở câu alb_khac; phải bằng số lần lặp đã nhập ở form ket_qua_uacr | 4. Cận lâm sàng | Định nghĩa kết cục chính XN_DU | LOINC 9318-7 (tham khảo) | Kết cục chính (G1); CTQ 4 |
| `uacr_don_vi` | Đơn vị UACR trên eHospital | chọn một | 1, mg/g; 2, mg/mmol | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | — | 4. Cận lâm sàng | Phân nhóm A | — | Ngưỡng 30 mg/g = 3 mg/mmol |
| `alb_khac` | Có xét nghiệm albumin hoặc protein niệu dạng KHÁC trong eHospital năm 2026 (nồng độ microalbumin niệu, que nhúng…) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy kết cục chính | — | Bảng sai lệch G1: UACR lẫn với microalbumin/que nhúng |
| `alb_khac_loai` | Loại xét nghiệm albumin/protein niệu dạng khác | chọn nhiều | 1, Nồng độ microalbumin niệu; 2, Que nhúng protein niệu; 3, Protein niệu 24 giờ hoặc tỷ số protein/creatinin; 4, Khác | xet_nghiem_than | — | — | — | có | [alb_khac] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy kết cục chính | — | Mô tả dạng xét nghiệm |
| `alb_khac_bat_thuong` | Có ít nhất một kết quả dạng khác vượt giới hạn tham chiếu của phòng xét nghiệm | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [alb_khac] = '1' | — | 4. Cận lâm sàng | Mô tả (độ nhạy) | — | Mô tả kết quả dạng khác |
| `creat_ngoai_vien` | Bệnh án ghi kết quả creatinin làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy kết cục chính | — | Bảng sai lệch G1: xét nghiệm ngoài viện |
| `creat_nv_ngay` | Creatinin ngoài viện gần nhất: ngày | ngày | 2026-01-01 – 2026-12-31 | xet_nghiem_than | — | — | — | có | [creat_ngoai_vien] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy | — | Như trên |
| `creat_nv_gt` | Creatinin ngoài viện gần nhất: giá trị (cùng đơn vị với creat_don_vi) | số | 0.1 – 2000 | xet_nghiem_than | — | — | — | có | [creat_ngoai_vien] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy | — | Như trên |
| `uacr_ngoai_vien` | Bệnh án ghi kết quả UACR làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy kết cục chính | — | Bảng sai lệch G1: xét nghiệm ngoài viện |
| `uacr_nv_ngay` | UACR ngoài viện gần nhất: ngày | ngày | 2026-01-01 – 2026-12-31 | xet_nghiem_than | — | — | — | có | [uacr_ngoai_vien] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy | — | Như trên |
| `uacr_nv_gt` | UACR ngoài viện gần nhất: giá trị (cùng đơn vị với uacr_don_vi) | số | 0 – 10000 | xet_nghiem_than | — | — | — | có | [uacr_ngoai_vien] = '1' | — | 4. Cận lâm sàng | Phân tích độ nhạy | — | Như trên |

**Biểu mẫu `ket_qua_creat`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `creat_ngay` | Creatinin — ngày lấy mẫu | ngày | 2026-01-01 – 2026-12-31 | ket_qua_creat | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | Ghi MỌI kết quả năm 2026, không chọn lọc; thứ tự nhập không quan trọng — máy xếp theo ngày. Số lần lặp phải bằng so_lan_creat | 4. Cận lâm sàng | Định nghĩa BTM (Phụ 1) | — | Quy tắc 2 lần đo cách nhau từ 90 ngày (KDIGO 2024) |
| `creat_gt` | Creatinin — giá trị | số | 0.1 – 2000 | ket_qua_creat | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | — | 4. Cận lâm sàng | Định nghĩa BTM (Phụ 1) | — | Tính eGFR CKD-EPI 2021 |

**Biểu mẫu `ket_qua_uacr`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `uacr_ngay` | UACR — ngày lấy mẫu | ngày | 2026-01-01 – 2026-12-31 | ket_qua_uacr | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | Ghi MỌI kết quả dạng tỷ số albumin/creatinin năm 2026, không chọn lọc; thứ tự nhập không quan trọng — máy xếp theo ngày. Số lần lặp phải bằng so_lan_uacr | 4. Cận lâm sàng | Định nghĩa BTM (Phụ 1) | — | Quy tắc 2 lần đo cách nhau từ 90 ngày (KDIGO 2024) |
| `uacr_gt` | UACR — giá trị | số | 0 – 10000 | ket_qua_uacr | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | — | 4. Cận lâm sàng | Định nghĩa BTM (Phụ 1) | — | Phân nhóm A1–A3 |

**Biểu mẫu `thuoc`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú | Nhóm | Vai trò | Mã chuẩn | Lý do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `thuoc_ha_glucose` | Nhóm thuốc hạ glucose có trong đơn tại lượt khám cuối năm 2026 | chọn nhiều | 1, Metformin; 2, Sulfonylurea; 3, Ức chế DPP-4; 4, Ức chế SGLT2; 5, Đồng vận thụ thể GLP-1; 6, Thiazolidinedion; 7, Ức chế alpha-glucosidase; 8, Insulin; 9, Nhóm khác; 0, Không có thuốc hạ glucose | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Viên phối hợp đánh dấu mọi nhóm thành phần | 6. Phơi nhiễm, biến giải thích | Biến giải thích MT3 (insulin, số nhóm thuốc); kết cục Phụ 3b (SGLT2i) | ATC A10A, A10BA, A10BB, A10BH, A10BK, A10BJ, A10BG, A10BF | G0 chốt; kết cục Phụ 3 (G1) |
| `don_ha_glucose_nam` | Có ít nhất một đơn thuốc hạ glucose ở bất kỳ lượt khám nào năm 2026 | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Xem đơn của mọi lượt khám năm 2026, không chỉ lượt cuối; chỉ ghi có/không, không ghi nhóm thuốc | 6. Phơi nhiễm, biến giải thích | Quần thể độ nhạy ĐN4 của kết cục chính | ATC A10 | G1 «có ít nhất một đơn thuốc hạ glucose trong cửa sổ»; quyết định B10 (18/11/2026) |
| `raasi` | ACEi hoặc ARB có trong đơn tại lượt khám cuối năm 2026 | chọn một | 0, Không; 1, ACEi; 2, ARB; 3, Cả ACEi và ARB | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Kể cả viên phối hợp (ví dụ perindopril/amlodipin) | 8. Kết cục | Kết cục Phụ 3a | ATC C09A, C09B (ACEi); C09C, C09D (ARB) | Kết cục Phụ 3 (G1) |
| `thuoc_ngoai_don` | Bệnh án ghi người bệnh đang dùng nhưng KHÔNG có trong đơn eHospital (thuốc kê hoặc mua ngoài) | chọn nhiều | 1, ACEi hoặc ARB; 2, Ức chế SGLT2; 0, Không có | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — | 8. Kết cục | Phân tích độ nhạy kết cục Phụ 3 | — | Bảng sai lệch G1: thuốc kê hoặc mua ngoài |
| `ccd_raasi` | Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp ACEi/ARB | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — | 8. Kết cục | Loại khỏi mẫu số kết cục Phụ 3a | — | G1: người có chống chỉ định ghi trong hồ sơ loại khỏi mẫu số |
| `ccd_raasi_ly_do` | Lý do được ghi | chọn nhiều | 1, Tăng kali máu; 2, Phù mạch; 3, Hạ huyết áp; 4, Tăng creatinin hoặc tổn thương thận cấp; 5, Có thai hoặc dự định có thai; 6, Khác | thuoc | — | — | — | có | [ccd_raasi] = '1' | — | 8. Kết cục | Mô tả | — | Báo cáo riêng nhóm có chống chỉ định (G1) |
| `ccd_sglt2i` | Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp thuốc ức chế SGLT2 | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — | 8. Kết cục | Loại khỏi mẫu số kết cục Phụ 3b | — | G1: như trên |
| `ccd_sglt2i_ly_do` | Lý do được ghi | chọn nhiều | 1, Nhiễm toan ceton; 2, Nhiễm khuẩn tiết niệu – sinh dục tái diễn; 3, eGFR dưới ngưỡng dùng thuốc; 4, Giảm thể tích hoặc hạ huyết áp; 5, Khác | thuoc | — | — | — | có | [ccd_sglt2i] = '1' | — | 8. Kết cục | Mô tả | — | Báo cáo riêng nhóm có chống chỉ định (G1) |

## 3. Biến phái sinh (tính ở bước phân tích)

| Tên | Nhãn | Kiểu | Định nghĩa / công thức | Công thức máy | Biến nguồn | Lặp k | Nhãn giá trị | Người duyệt công thức |
|---|---|---|---|---|---|---|---|---|
| `egfr_k` | eGFR tại từng kết quả creatinin (k = 1…số kết quả, xếp theo ngày) | Định lượng, mL/phút/1,73 m² | CKD-EPI 2021 không hệ số chủng tộc: eGFR = 142 × min(Scr/κ, 1)^α × max(Scr/κ, 1)^(−1,200) × 0,9938^tuổi × 1,012 (nếu nữ); κ = 0,7 (nữ) / 0,9 (nam); α = −0,241 (nữ) / −0,302 (nam); Scr tính bằng mg/dL (µmol/L chia 88,4) | ckd_epi_2021(neu(creat_don_vi == 1, creat_{k}_gt / 88.4, creat_{k}_gt), tuoi, gioi == 2) | creat_k_gt creat_don_vi tuoi gioi | 1-creat | — | PI:PI-BTM-01:2026-12-12:e80e411d183a |
| `egfr_cuoi` | eGFR của kết quả creatinin gần nhất | Định lượng | egfr_k của ô có ngày muộn nhất | gt_moi_nhat(ho("egfr_{k}", 1, "creat"), ho("creat_{k}_ngay", 1, "creat")) | egfr_k creat_k_ngay | — | — | PI:PI-BTM-01:2026-12-12:25f0cbf5d91c |
| `uacr_mg_g_k` | UACR đổi về mg/g tại từng kết quả (k = 1…số kết quả, xếp theo ngày) | Định lượng, mg/g | Giữ nguyên nếu đơn vị là mg/g; nhân 8,84 nếu đơn vị là mg/mmol (hệ số quy đổi mg/mmol sang mg/g) | neu(uacr_don_vi == 2, uacr_{k}_gt * 8.84, uacr_{k}_gt) | uacr_k_gt uacr_don_vi | 1-uacr | — | PI:PI-BTM-01:2026-12-12:424c866c084c |
| `nhom_g` | Nhóm eGFR theo KDIGO | Thứ bậc | G1 ≥ 90; G2 60–89; G3a 45–59; G3b 30–44; G4 15–29; G5 < 15 (theo egfr_cuoi) | nhom(egfr_cuoi, [15, 30, 45, 60, 90], [6, 5, 4, 3, 2, 1]) | egfr_cuoi | — | 1, G1 / 2, G2 / 3, G3a / 4, G3b / 5, G4 / 6, G5 | PI:PI-BTM-01:2026-11-15:17cb7b43cd33 |
| `nhom_a` | Nhóm albumin niệu theo KDIGO | Thứ bậc | A1 < 30; A2 30–300; A3 > 300 mg/g (theo UACR gần nhất) | neu(gt_moi_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr")) > 300, 3, neu(gt_moi_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr")) >= 30, 2, 1)) | uacr_mg_g_k uacr_k_ngay | — | 1, A1 / 2, A2 / 3, A3 | PI:PI-BTM-01:2026-12-12:05b0d917cefa |
| `xn_du` | KẾT CỤC CHÍNH — được xét nghiệm đủ UACR và creatinin năm 2026 | Nhị phân | 1 nếu so_lan_uacr ≥ 1 VÀ so_lan_creat ≥ 1; ngược lại 0 | so_lan_uacr >= 1 and so_lan_creat >= 1 | so_lan_uacr so_lan_creat | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:6ba7e669ce7e |
| `xn_du_nhay_alb` | Kết cục chính — độ nhạy 1: tính cả albumin niệu dạng khác | Nhị phân | 1 nếu (so_lan_uacr ≥ 1 HOẶC alb_khac = 1) VÀ so_lan_creat ≥ 1 | (so_lan_uacr >= 1 or alb_khac == 1) and so_lan_creat >= 1 | so_lan_uacr alb_khac so_lan_creat | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:ecc5af10cf80 |
| `xn_du_nhay_nv` | Kết cục chính — độ nhạy 2: tính cả kết quả ngoài viện bệnh án có ghi | Nhị phân | 1 nếu (so_lan_uacr ≥ 1 HOẶC uacr_ngoai_vien = 1) VÀ (so_lan_creat ≥ 1 HOẶC creat_ngoai_vien = 1) | (so_lan_uacr >= 1 or uacr_ngoai_vien == 1) and (so_lan_creat >= 1 or creat_ngoai_vien == 1) | so_lan_uacr uacr_ngoai_vien so_lan_creat creat_ngoai_vien | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:82db11ea2951 |
| `khong_xn_du` | Không được xét nghiệm đủ (biến phụ thuộc của MT3) | Nhị phân | 1 − xn_du | 1 - xn_du | xn_du | — | 0, Được xét nghiệm đủ / 1, Không | PI:PI-BTM-01:2026-11-15:7344469ab2b9 |
| `egfr_thap_xn` | eGFR dưới 60 đã xác nhận | Nhị phân | Có 2 kết quả eGFR < 60 cách nhau từ 90 ngày | co_hai_lan(ho("egfr_{k}", 1, "creat"), ho("creat_{k}_ngay", 1, "creat"), "<", 60, cach_ngay=90) | egfr_k creat_k_ngay | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-12-12:fff8f0eabb49 |
| `alb_xn` | Albumin niệu đã xác nhận | Nhị phân | Có 2 kết quả UACR ≥ 30 mg/g cách nhau từ 90 ngày | co_hai_lan(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr"), ">=", 30, cach_ngay=90) | uacr_mg_g_k uacr_k_ngay | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-12-12:decf9409d338 |
| `phan_loai_btm` | Phân loại bệnh thận mạn theo xét nghiệm | Định danh | 2 = BTM xác nhận (egfr_thap_xn = 1 hoặc alb_xn = 1); 1 = nghi BTM (có ít nhất 1 kết quả eGFR < 60 hoặc UACR ≥ 30 nhưng chưa xác nhận); 0 = không BTM (xn_du = 1, mọi kết quả trong giới hạn); 9 = không đủ xét nghiệm để phân loại | neu(egfr_thap_xn == 1 or alb_xn == 1, 2, neu(co_it_nhat(ho("egfr_{k}", 1, "creat"), "<", 60) == 1 or co_it_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ">=", 30) == 1, 1, neu(la_thieu(xn_du), 9, neu(xn_du == 1, 0, 9)))) | egfr_thap_xn alb_xn egfr_k uacr_mg_g_k xn_du | — | 0, Không BTM / 1, Nghi BTM / 2, BTM xác nhận / 9, Không đủ xét nghiệm để phân loại | PI:PI-BTM-01:2026-12-12:252c36945a7c |
| `btm_chua_ghi_nhan` | BTM theo xét nghiệm nhưng chưa được ghi nhận bằng mã ICD-10 | Nhị phân | 1 nếu phan_loai_btm = 2 và ma_btm_ghi_nhan = 0 (độ nhạy: thêm điều kiện ma_than_mo_rong = 0) | neu(phan_loai_btm == 2, ma_btm_ghi_nhan == 0, thieu()) | phan_loai_btm ma_btm_ghi_nhan ma_than_mo_rong | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:d0704dca9cfe |
| `chi_dinh_raasi` | Đủ chỉ định ACEi/ARB theo KDIGO 2022 | Nhị phân | 1 nếu tha = 1 và alb_xn = 1 (độ nhạy: tha = 1 và có ít nhất 1 UACR ≥ 30 mg/g) | tha == 1 and alb_xn == 1 | tha alb_xn uacr_mg_g_k | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:e0138e472824 |
| `chi_dinh_sglt2i` | Đủ chỉ định thuốc ức chế SGLT2 theo KDIGO 2022 | Nhị phân | 1 nếu phan_loai_btm = 2 và egfr_cuoi ≥ 20 | phan_loai_btm == 2 and egfr_cuoi >= 20 | phan_loai_btm egfr_cuoi | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:ae1aa202a3f5 |
| `dung_raasi` | Đang dùng ACEi/ARB | Nhị phân | 1 nếu raasi ∈ {1, 2, 3}; độ nhạy: thêm thuoc_ngoai_don(1) = 1 | trong(raasi, [1, 2, 3]) | raasi thuoc_ngoai_don | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:64c6d61bcdd5 |
| `dung_sglt2i` | Đang dùng thuốc ức chế SGLT2 | Nhị phân | 1 nếu thuoc_ha_glucose(4) = 1; độ nhạy: thêm thuoc_ngoai_don(2) = 1 | thuoc_ha_glucose___4 == 1 | thuoc_ha_glucose thuoc_ngoai_don | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:a3eeaa4f7b8c |
| `dung_insulin` | Đang dùng insulin | Nhị phân | 1 nếu thuoc_ha_glucose(8) = 1 | thuoc_ha_glucose___8 == 1 | thuoc_ha_glucose | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:eeb3869f12bb |
| `so_nhom_ha_glucose` | Số nhóm thuốc hạ glucose | Đếm | Số ô 1–9 được đánh dấu ở thuoc_ha_glucose | dem(ho("thuoc_ha_glucose___{k}", 1, 9), [1]) | thuoc_ha_glucose | — | — | PI:PI-BTM-01:2026-11-15:5b103a2939e1 |
| `thoi_gian_mac_dtd` | Thời gian mắc ĐTĐ (năm) | Định lượng | 2026 − nam_chan_doan_dtd | 2026 - nam_chan_doan_dtd | nam_chan_doan_dtd | — | — | PI:PI-BTM-01:2026-11-15:695634b858f0 |
| `tim_mach` | Bệnh tim mạch do xơ vữa hoặc suy tim | Nhị phân | 1 nếu ascvd = 1 hoặc suy_tim = 1 | ascvd == 1 or suy_tim == 1 | ascvd suy_tim | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:15ffe990ce7a |
| `thang_quan_sat` | Số tháng từ lượt khám đầu đến 31/12/2026 | Định lượng | (31/12/2026 − ngay_kham_dau) / 30,44 | (ngay("2026-12-31") - ngay_kham_dau) / 30.44 | ngay_kham_dau | — | — | PI:PI-BTM-01:2026-11-15:de3ff876d6f9 |
| `vao_truoc_0107` | Lượt khám đầu trước 01/07/2026 | Nhị phân | 1 nếu ngay_kham_dau < 01/07/2026 | ngay_kham_dau < ngay("2026-07-01") | ngay_kham_dau | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:5cae1a4acf37 |
| `du_tieu_chuan` | Đủ tiêu chuẩn — đưa vào mẫu | Nhị phân | Bản công thức của trường calc du_tieu_chuan (bộ biến G3 §3): 1 khi mở được hồ sơ, đủ 3 tiêu chí nhận và không vướng 4 tiêu chí loại | neu(trong(ho_so_mo_duoc, [1]) and trong(tc_tuoi18, [1]) and trong(tc_e11, [1]) and trong(tc_2luot, [1]) and trong(lt_loc_ghep, [0]) and trong(lt_thai, [0]) and trong(lt_dtd_khac, [0]) and trong(trung_nguoi, [0]), 1, 0) | ho_so_mo_duoc, tc_tuoi18, tc_e11, tc_2luot, lt_loc_ghep, lt_thai, lt_dtd_khac, trung_nguoi | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:d1fa3c8c3df7 |
| `bmi` | BMI (kg/m²) | Định lượng | Bản công thức của trường calc bmi (bộ biến G3 §3): cân nặng ÷ (chiều cao/100)² | can_nang / ((chieu_cao / 100) * (chieu_cao / 100)) | can_nang, chieu_cao | — | — | PI:PI-BTM-01:2026-11-15:1218fc82ec89 |
| `co_creat` | Có ít nhất một creatinin huyết thanh năm 2026 | Nhị phân | 1 khi so_lan_creat ≥ 1; 0 khi so_lan_creat = 0 | so_lan_creat >= 1 | so_lan_creat | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-15:ac03a017c442 |
| `co_uacr` | Có ít nhất một UACR dạng tỷ số năm 2026 | Nhị phân | 1 khi so_lan_uacr ≥ 1; 0 khi so_lan_uacr = 0 | so_lan_uacr >= 1 | so_lan_uacr | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-15:67a8d8bad77a |
| `hba1c_3muc` | HbA1c 3 mức | Phân loại | 1 = HbA1c gần nhất < 7%; 2 = HbA1c gần nhất ≥ 7%; 3 = không làm HbA1c năm 2026. Tham chiếu trong mô hình = 1 (< 7%), do chủ nhiệm chọn | neu(co_hba1c == 0, 3, neu(hba1c_gt < 7, 1, 2)) | co_hba1c hba1c_gt | — | 1, HbA1c < 7% / 2, HbA1c ≥ 7% / 3, Không làm HbA1c năm 2026 | PI:PI-BTM-01:2026-11-15:a45b2cdb2ca7 |
| `thoi_gian_mac_dtd_5` | Thời gian mắc ĐTĐ (đơn vị 5 năm) | Định lượng | thoi_gian_mac_dtd ÷ 5 — để PR tính cho mỗi 5 năm | thoi_gian_mac_dtd / 5 | thoi_gian_mac_dtd | — | — | PI:PI-BTM-01:2026-11-15:94222b766f89 |
| `bmi_5` | BMI (đơn vị 5 kg/m²) | Định lượng | bmi ÷ 5 — để PR tính cho mỗi 5 kg/m² | bmi / 5 | bmi | — | — | PI:PI-BTM-01:2026-11-15:401b44c5097a |
| `nhom_tuoi_65` | Nhóm tuổi < 65 / ≥ 65 | Phân loại | 1 = dưới 65 tuổi; 2 = từ 65 tuổi trở lên | nhom(tuoi, [65], [1, 2]) | tuoi | — | 1, Dưới 65 / 2, Từ 65 trở lên | PI:PI-BTM-01:2026-11-15:aad3f42221d1 |
| `btm_chua_ghi_nhan_mr` | BTM chưa ghi nhận — danh mục mã thận mở rộng | Nhị phân | Chỉ trên người phan_loai_btm = 2: 1 khi ma_btm_ghi_nhan = 0 VÀ ma_than_mo_rong = 0 (không có cả N18, E11.2, N08.3 lẫn N19, I12, I13, R80) | neu(phan_loai_btm == 2, ma_btm_ghi_nhan == 0 and ma_than_mo_rong == 0, thieu()) | phan_loai_btm ma_btm_ghi_nhan ma_than_mo_rong | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-15:1fae66c64db1 |
| `chi_dinh_raasi_1lan` | Chỉ định ACEi/ARB — albumin niệu chỉ cần một lần | Nhị phân | 1 khi tha = 1 và có ít nhất 1 kết quả UACR ≥ 30 mg/g năm 2026 | tha == 1 and co_it_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ">=", 30) == 1 | tha uacr_mg_g_k | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-12-12:481cc4f001d5 |
| `dn4_co_don` | Quần thể ĐN4 — có đơn thuốc hạ glucose trong năm 2026 | Nhị phân | 1 nếu don_ha_glucose_nam = 1 | don_ha_glucose_nam == 1 | don_ha_glucose_nam | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-18:a8cf1a0c1db8 |
| `chi_dinh_raasi_alb` | Chỉ định ACEi/ARB — albumin niệu xác nhận, không đòi tăng huyết áp | Nhị phân | 1 khi alb_xn = 1 | alb_xn == 1 | alb_xn | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-12-12:a5228b8ec929 |
| `dn11_kham_cuoi_dtd` | Quần thể ĐN11 — lượt khám cuối có ít nhất một nhóm thuốc hạ glucose | Nhị phân | 1 khi so_nhom_ha_glucose ≥ 1 | so_nhom_ha_glucose >= 1 | so_nhom_ha_glucose | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-12-12:48e52370afa5 |
| `nhom_doi_tuong_2` | Nhóm đối tượng 2 mức (quân nhân / khác) | Phân loại | 1 = quân nhân; 2 = BHYT/dịch vụ/khác | nhom(nhom_doi_tuong, [2], [1, 2]) | nhom_doi_tuong | — | 1, Quân nhân / 2, Khác | PI:PI-BTM-01:2026-12-12:5bd3e782b060 |
| `phong_kham_2` | Nhóm phòng khám theo dõi chính 2 mức (nội tiết / khác) | Phân loại | 1 = nội tiết; 2 = nội chung/khác | nhom(phong_kham_chinh, [2], [1, 2]) | phong_kham_chinh | — | 1, Nội tiết / 2, Khác | PI:PI-BTM-01:2026-12-12:584d276b7e21 |
| `dung_raasi_nd` | Đang dùng ACEi/ARB — tính cả thuốc ngoài đơn | Nhị phân | 1 nếu raasi ∈ {1, 2, 3} hoặc thuoc_ngoai_don(1) = 1 | trong(raasi, [1, 2, 3]) or thuoc_ngoai_don___1 == 1 | raasi thuoc_ngoai_don | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-12-12:fc6e4b3ccbff |
| `dung_sglt2i_nd` | Đang dùng thuốc ức chế SGLT2 — tính cả thuốc ngoài đơn | Nhị phân | 1 nếu thuoc_ha_glucose(4) = 1 hoặc thuoc_ngoai_don(2) = 1 | thuoc_ha_glucose___4 == 1 or thuoc_ngoai_don___2 == 1 | thuoc_ha_glucose thuoc_ngoai_don | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-12-12:200e32f2ae92 |

## 4. Ma trận mục tiêu → biến → câu hỏi → phân tích

| Mục tiêu | Khái niệm | Vai trò | Biến | Kiểu | Câu hỏi | Công cụ | Phân tích SAP |
|---|---|---|---|---|---|---|---|
| 1 | tỷ lệ được xét nghiệm đủ UACR và creatinin huyết thanh | ket_cuc_chinh | xn_du | nhi_phan | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §4 |
| 1 | tỷ lệ bệnh thận mạn theo KDIGO 2024 | ket_cuc_phu | phan_loai_btm | danh_dinh | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §4 |
| 1 | nhóm eGFR theo KDIGO 2024 (G1–G5) | mo_ta | nhom_g | thu_tu | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §4 |
| 1 | nhóm albumin niệu theo KDIGO 2024 (A1–A3) | mo_ta | nhom_a | thu_tu | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §4 |
| 1 | tỷ lệ bệnh thận mạn chưa được ghi nhận chẩn đoán | ket_cuc_phu | btm_chua_ghi_nhan | nhi_phan | eHospital — mục C, D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §4 |
| 2 | điều trị bảo vệ thận — ACEi/ARB | ket_cuc_phu | dung_raasi | nhi_phan | eHospital — mục F | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §4 |
| 2 | điều trị bảo vệ thận — SGLT2i | ket_cuc_phu | dung_sglt2i | nhi_phan | eHospital — mục F | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §4 |
| 2 | người bệnh đủ chỉ định ACEi/ARB theo KDIGO 2022 | mo_ta | chi_dinh_raasi | nhi_phan | eHospital — mục C, D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §1, §4 |
| 2 | người bệnh đủ chỉ định SGLT2i theo KDIGO 2022 | mo_ta | chi_dinh_sglt2i | nhi_phan | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §1, §4 |
| 3 | việc không được xét nghiệm đủ UACR và creatinin | ket_cuc_phu | khong_xn_du | nhi_phan | eHospital — mục D | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §2, §5 |
| 3 | tuổi | yeu_to | tuoi | lien_tuc | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | giới | yeu_to | gioi | nhi_phan | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | nhóm đối tượng | yeu_to | nhom_doi_tuong | danh_dinh | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | thời gian mắc đái tháo đường | yeu_to | thoi_gian_mac_dtd_5 | lien_tuc | eHospital — mục C | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | HbA1c (3 mức) | yeu_to | hba1c_3muc | danh_dinh | eHospital — mục C | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | đang dùng insulin | yeu_to | dung_insulin | nhi_phan | eHospital — mục F | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | số nhóm thuốc hạ glucose | yeu_to | so_nhom_ha_glucose | dem | eHospital — mục F | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | tăng huyết áp | yeu_to | tha | nhi_phan | eHospital — mục C | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | BMI | yeu_to | bmi_5 | lien_tuc | eHospital — mục C | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | bệnh tim mạch do xơ vữa hoặc suy tim | yeu_to | tim_mach | nhi_phan | eHospital — mục C | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | số lượt khám năm 2026 | yeu_to | so_luot_kham | dem | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | phòng khám theo dõi chính | yeu_to | phong_kham_chinh | danh_dinh | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |
| 3 | bác sĩ phụ trách chính | cum | ma_bs_chinh | van_ban | eHospital — mục B | Phiếu trích hồ sơ eHospital (SOP trích hồ sơ) | §5 |

## 5. Mã thiếu theo biến

| Biến (hoặc mẫu) | Mã | Nhãn |
|---|---|---|
| * | KGHS | Hồ sơ không ghi thông tin này |
| * | KDD | Không đọc được hoặc thông tin mâu thuẫn trong hồ sơ |

## 6. Điểm PI cần xem tay

- 54 trường chưa gắn mục tiêu nào trong ma trận (mô tả/sàng lọc?): `thu_tu_ngau_nhien`, `nguoi_trich`, `ngay_trich`, `thoi_gian_trich_phut`, `ho_so_mo_duoc`, `tc_tuoi18`, `tc_e11`, `tc_2luot`, `sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`, `lt_loc_ghep`, `lt_thai`, `lt_dtd_khac`, `trung_nguoi` …
- 4 trường form lặp lấy Nhóm/Vai trò/Mã chuẩn/Lý do của ô 1 ở bảng v1: `creat_ngay`←`creat_1_ngay`, `creat_gt`←`creat_1_gt`, `uacr_ngay`←`uacr_1_ngay`, `uacr_gt`←`uacr_1_gt` — PI xem lại cho dạng dài
- 1 trường không có ở bảng v1 nên Nhóm/Vai trò/Mã chuẩn/Lý do để «—»: `ma_bs_chinh` — PI điền
- 20 trường của bảng v1 không còn trong bộ biến: `creat_1_ngay`, `creat_1_gt`, `creat_2_ngay`, `creat_2_gt`, `creat_3_ngay`, `creat_3_gt`, `creat_4_ngay`, `creat_4_gt`, `creat_5_ngay`, `creat_5_gt`, `creat_6_ngay`, `creat_6_gt`, `uacr_1_ngay`, `uacr_1_gt`, `uacr_2_ngay`, `uacr_2_gt`, `uacr_3_ngay`, `uacr_3_gt`, `uacr_4_ngay`, `uacr_4_gt`
- 7 mục chép NGUYÊN VĂN từ bảng v1 (cuối bảng) — quyết định sau khi khoá v1 có thể đã thay một phần; PI đối chiếu và sửa

## 7. Nội dung kế thừa từ bảng đã duyệt v1

Các mục 8–14 chép NGUYÊN VĂN từ bản lưu bất biến `qms/luu_tru/G3/v1/G3_BO_BIEN_SO_btm-dtd2-ngoai-tru-BVQY175.md` (SHA-256 `974e057a3efe44e6…`); máy không sửa chữ nào, chỉ đánh lại số mục và bỏ chân trang «Cần bác sĩ kiểm chứng» của bảng cũ. Quyết định sau khi khoá v1 — nhất là quyết định của CAPA-20261212-01, CAPA đang mở G3 — có thể đã thay một phần: PI đối chiếu và sửa trước khi duyệt.

## 8. Ghi chú duyệt của bảng trước

> **CHỦ NHIỆM ĐÃ DUYỆT THÊM 8 BIẾN PHÁI SINH Ở MỤC 4 (15/11/2026, lựa chọn «Duyệt, tham chiếu < 7%» — `G3_BO_BIEN_SO_QUYET_DINH_20261115.md`).**
>
> **CHỦ NHIỆM ĐÃ DUYỆT B1–B9 (28/10/2026, nguyên văn «Áp dụng B1–B9»).** Còn bảng ánh xạ tên xét nghiệm trên eHospital (mục 7), làm cùng quy trình trích ở mục 2.8. Máy soạn ngày 28/10/2026 từ các quyết định đã chốt: G0 (dấu 858fd91d6edbd8eb), G1 (dấu 91fc5cdaaa5a689c), G3 (dấu e86410f1846a5b43, N = 385). Không biến nào là định danh người bệnh. Cần bác sĩ kiểm chứng.

## 9. Quy tắc trích chung
1. Cửa sổ dữ liệu: 01/01/2026–31/12/2026. Chỉ lượt khám ngoại trú tại Khoa Khám bệnh BVQY175.
2. Mở hồ sơ đúng thứ tự danh sách ngẫu nhiên. **Mọi hồ sơ đã mở đều có một mã nghiên cứu** và được trả lời phần A. Hồ sơ bị loại dừng ở phần A. Trích tiếp cho tới khi đủ 385 hồ sơ có `du_tieu_chuan` = 1.
3. Chỉ chép dữ kiện có trong hồ sơ: mã ICD-10, kết quả xét nghiệm, đơn thuốc. Không suy diễn.
4. Không ghi bất kỳ trường định danh nào. Bảng nối mã nghiên cứu với mã người bệnh lưu riêng (chỉ chủ nhiệm giữ).
5. Ngày lượt khám và ngày xét nghiệm được ghi vì cần cho quy tắc «2 lần đo cách nhau từ 90 ngày». Trước khi chia sẻ, tệp phân tích đổi ngày thành «ngày thứ mấy trong năm 2026».
6. Không có kết quả xét nghiệm thì ghi số lượng = 0, không dùng mã thiếu.

## 10. Vai trò biến ở MT3 và lưu ý cho kế hoạch phân tích (G4)
- MT3 là phân tích **thăm dò**: không có một phơi nhiễm chính nên không dựng tập biến hiệu chỉnh tối thiểu theo DAG. Mọi biến giải thích G0 đã chốt cùng vào mô hình; kết quả diễn giải là mối liên quan, không phải nhân quả (G1).
- Biến giải thích (12, theo G0): tuổi, giới, nhóm đối tượng, thời gian mắc ĐTĐ, HbA1c gần nhất, insulin, số nhóm thuốc hạ glucose, tăng huyết áp, BMI, tim mạch (xơ vữa hoặc suy tim), số lượt khám, phòng khám theo dõi chính.
- **Cảnh báo 1 — HbA1c thiếu không ngẫu nhiên:** người không được làm HbA1c nhiều khả năng cũng không được làm UACR. Vì vậy codebook ghi riêng `co_hba1c`. SAP (G4) cần quyết cách xử lý: biến chỉ báo, hoặc phân tích trên người có HbA1c. Không nên chỉ phân tích trên những người có đủ dữ liệu.
- **Cảnh báo 2 — số lượt khám:** số lượt khám nhiều làm tăng cơ hội được xét nghiệm, nên mối liên quan một phần là do cấu trúc. Cần diễn giải thận trọng.
- **Đếm tham số của mô hình đa biến (bàn giao cho G3/G4):** 16 tham số, khớp SAP và đề cương mục 4.9. Một biến phân loại k mức tính k−1 tham số: nhóm đối tượng 4 mức ⇒ 3, HbA1c gần nhất 3 mức ⇒ 2, phòng khám 3 mức ⇒ 2, mỗi biến còn lại ⇒ 1.
  - Nếu tỷ lệ xét nghiệm đủ là 25%, nhóm kết cục ít hơn có khoảng 96 người, tức 6,0 người cho mỗi tham số — dưới ngưỡng 10, nên SAP giảm tham số theo thứ tự định trước (đề cương mục 4.9).
  - Nếu tỷ lệ xét nghiệm đủ là 50%, nhóm kết cục ít hơn có khoảng 192 người, tức 12,0 người cho mỗi tham số.
  - Ngưỡng «10 biến cố mỗi tham số» chỉ là kiểm tra sơ bộ. SAP (G4) quyết có cần gộp mức hay giảm biến hay không.

## 11. Kiểm chống thiếu và chống thừa
**Chống thiếu (cắt ngang):**
- [x] Kết cục chính đo được: hai số lượng xét nghiệm và quy tắc trong `xn_du`.
- [x] Đủ biến cho mọi kết cục phụ: BTM xác nhận hoặc nghi; nhóm G và A; BTM chưa ghi nhận; chỉ định và sử dụng ACEi/ARB, SGLT2i; chống chỉ định.
- [x] Đủ 12 biến giải thích MT3 mà G0 đã chốt.
- [x] Biến chọn mẫu và «không đáp ứng»: phần A ghi cho mọi hồ sơ đã mở, nên dựng được sơ đồ chọn STROBE/RECORD.
- [x] Biến cho các phân tích độ nhạy G1: albumin niệu dạng khác; xét nghiệm và thuốc ngoài viện; lượt khám đầu trước 01/07; danh mục mã thận mở rộng.
- [x] Biến nguồn cho ĐN4 (kết cục chính chỉ trên người có đơn thuốc hạ glucose): `don_ha_glucose_nam` xem đơn của mọi lượt khám năm 2026 (B10, 18/11/2026); `thuoc_ha_glucose` vẫn chỉ ghi đơn của lượt khám cuối.
- [x] Biến kiểm soát chất lượng: người trích, ngày trích, thời gian trích.
- [ ] **Chưa có:** tên xét nghiệm đúng như trên eHospital (mục 7). Đã có tên UACR «Albumin niệu/Creatinin niệu – ACR» (chủ nhiệm cung cấp 22/11/2026); còn đơn vị của UACR và tên, đơn vị của creatinin huyết thanh, albumin/protein niệu dạng khác, HbA1c. Chủ nhiệm điền; hai người duyệt trước khi trích (làm cùng quy trình trích, mục 2.8).

**Chống thừa:** không đề xuất loại biến nào. Ba biến cần chủ nhiệm cân nhắc vì tăng khối lượng trích:
- `thoi_gian_trich_phut`: chỉ bắt buộc ở 10 hồ sơ đầu.
- `alb_khac_loai`, `ccd_raasi_ly_do`, `ccd_sglt2i_ly_do`: chỉ để mô tả; có thể bỏ nếu muốn gọn.

## 12. Bảng ánh xạ tên xét nghiệm trên eHospital (chủ nhiệm điền)
Bảng sai lệch G1 yêu cầu bảng này do hai người duyệt trước khi trích (CTQ 4). Máy không biết tên xét nghiệm trên eHospital, nên để trống.

| Xét nghiệm của đề tài | Tính là | KHÔNG tính là | Tên xét nghiệm trên eHospital | Đơn vị trên eHospital |
|---|---|---|---|---|
| Creatinin huyết thanh | Creatinin máu (huyết thanh hoặc huyết tương) | Creatinin niệu; độ thanh thải creatinin | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |
| UACR | Tỷ số albumin/creatinin niệu (mg/g hoặc mg/mmol) | Nồng độ microalbumin niệu đơn thuần; que nhúng | Albumin niệu/Creatinin niệu – ACR (chủ nhiệm cung cấp 22/11/2026) | [CẦN CHỦ NHIỆM ĐIỀN] |
| Albumin/protein niệu dạng khác | Nồng độ microalbumin niệu; que nhúng protein; protein niệu 24 giờ; tỷ số protein/creatinin niệu | — | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |
| HbA1c | HbA1c (%, hoặc mmol/mol) | Glucose máu; fructosamin | [CẦN CHỦ NHIỆM ĐIỀN] | [CẦN CHỦ NHIỆM ĐIỀN] |

## 13. Danh mục mã dùng để trích (Phụ lục E của đề cương)

| Dùng cho | Nội dung | Mã | Hệ mã |
|---|---|---|---|
| Chọn vào | ĐTĐ típ 2 | E11 (mọi mã con) | ICD-10 (WHO) |
| Loại trừ | ĐTĐ típ 1, thể liên quan suy dinh dưỡng, thể xác định khác | E10, E12, E13 | ICD-10 (WHO) |
| Sơ đồ chọn | ĐTĐ không xác định típ (đếm, không vào mẫu) | E14 | ICD-10 (WHO) |
| Loại trừ | Lọc máu, ghép thận | Z49, Z99.2, Z94.0, T86.1 | ICD-10 (WHO); G1 cho phép bổ sung |
| Loại trừ | Có thai | Chương O (O00–O99), Z33 | ICD-10 (WHO); G1 |
| Tăng huyết áp | Bệnh tăng huyết áp | I10–I15 | ICD-10 (WHO) |
| Tim mạch do xơ vữa | Bệnh tim thiếu máu cục bộ; nhồi máu não, đột quỵ, hẹp tắc động mạch não/trước não; cơn thiếu máu não thoáng qua; xơ vữa động mạch; bệnh mạch máu ngoại biên; tình trạng sau bắc cầu hoặc can thiệp mạch vành | I20–I25, I63–I66, G45, I70, I73.9, Z95.1, Z95.5 | ICD-10 (WHO) |
| Suy tim | Suy tim; bệnh tim do tăng huyết áp có suy tim; bệnh tim và thận do tăng huyết áp có suy tim | I50, I11.0, I13.0, I13.2 | ICD-10 (WHO) |
| BTM đã ghi nhận (Phụ 2) | Bệnh thận mạn; ĐTĐ típ 2 có biến chứng thận; bệnh cầu thận trong ĐTĐ | N18, E11.2, N08.3 | ICD-10 (WHO) |
| BTM — danh mục mở rộng (độ nhạy) | Suy thận không xác định; bệnh thận do tăng huyết áp; bệnh tim và thận do tăng huyết áp; protein niệu đơn độc | N19, I12, I13, R80 | ICD-10 (WHO) |
| Thuốc | Metformin | A10BA02 | ATC (WHO) |
| Thuốc | Sulfonylurea | A10BB | ATC (WHO) |
| Thuốc | Ức chế DPP-4 | A10BH | ATC (WHO) |
| Thuốc | Ức chế SGLT2 | A10BK | ATC (WHO) |
| Thuốc | Đồng vận thụ thể GLP-1 | A10BJ | ATC (WHO) |
| Thuốc | Thiazolidinedion | A10BG | ATC (WHO) |
| Thuốc | Ức chế alpha-glucosidase | A10BF | ATC (WHO) |
| Thuốc | Insulin | A10A | ATC (WHO) |
| Thuốc | Phối hợp thuốc hạ glucose uống (đánh dấu mọi nhóm thành phần) | A10BD | ATC (WHO) |
| Thuốc | ACEi đơn chất / phối hợp | C09A / C09B | ATC (WHO) |
| Thuốc | ARB đơn chất / phối hợp | C09C / C09D | ATC (WHO) |

Mã ICD-10 theo bảng WHO mà eHospital đang dùng; viên phối hợp (A10BD, C09B, C09D) được tính cho mọi nhóm thành phần. Mã LOINC ghi ở bảng biến chỉ để tham khảo, cần đối chiếu trên loinc.org trước khi dùng.

## 14. Điểm cần chủ nhiệm quyết

**Quyết định của chủ nhiệm (28/10/2026, nguyên văn): «Áp dụng B1–B9»** — áp dụng toàn bộ phương án ở cột «Máy đề xuất».

| Mã | Câu hỏi | Máy đề xuất (đã duyệt) | Lựa chọn khác |
|---|---|---|---|
| B1 | Số ô kết quả xét nghiệm cho mỗi người | 6 ô creatinin, 4 ô UACR. Nhiều hơn thì ghi kết quả ĐẦU TIÊN + các kết quả GẦN NHẤT | Ghi mọi kết quả (khối lượng trích tăng) |
| B2 | Định nghĩa tăng huyết áp | Có mã I10–I15. Không dùng «đang dùng thuốc hạ áp» vì ACEi/ARB là kết cục | Thêm huyết áp đo được từ 140/90 mmHg ở 2 lượt khám |
| B3 | Mã «BTM đã được ghi nhận» (Phụ 2) | N18, E11.2, N08.3; độ nhạy thêm N19, I12, I13, R80 | Gộp cả danh mục mở rộng vào phân tích chính |
| B4 | Mã bệnh tim mạch do xơ vữa và suy tim | Như mục 8; gộp thành một biến `tim_mach` như G0 | Tách hai biến |
| B5 | Albumin niệu dùng để xác định chỉ định ACEi/ARB | Albumin niệu đã xác nhận (2 lần cách nhau từ 90 ngày); độ nhạy: chỉ cần một lần UACR từ 30 | Chỉ cần một lần UACR từ 30 ở phân tích chính |
| B6 | Phòng khám theo dõi chính | Phòng có nhiều lượt nhất; bằng nhau thì lấy lượt cuối | Phòng của lượt khám cuối |
| B7 | Tuổi dùng cho eGFR | Tuổi tại lượt khám đầu (sai lệch tối đa 1 tuổi) | Ghi năm sinh để tính tuổi tại từng lần xét nghiệm (tăng dữ kiện gần định danh) |
| B8 | Ghi ngày lượt khám và ngày xét nghiệm | Ghi, rồi đổi thành «ngày thứ trong năm» trước khi chia sẻ tệp | Chỉ ghi tháng (không áp được quy tắc 90 ngày chính xác) |
| B9 | Mã thiếu | KGHS (hồ sơ không ghi), KDD (không đọc được hoặc mâu thuẫn) | Chủ nhiệm ấn định |

**Quyết định của chủ nhiệm (18/11/2026, nguyên văn): «đồng ý bỏ Hiệu chỉnh quần thể hữu hạn; ĐN4 (B10) cho a»** — B10 áp dụng phương án ở cột «Đề xuất».

| Mã | Câu hỏi | Đề xuất | Lựa chọn khác |
|---|---|---|---|
| B10 | Biến nguồn cho ĐN4 (kết cục chính chỉ trên người có đơn thuốc hạ glucose) | Thêm một trường chọn một «Có đơn thuốc hạ glucose ở bất kỳ lượt khám nào năm 2026» (1, Có; 0, Không) và biến phái sinh cờ ĐN4; chỉ ghi có/không, không ghi nhóm thuốc, nên khối lượng trích tăng ít | Đổi định nghĩa ĐN4 trong đề cương và SAP thành «có thuốc hạ glucose tại lượt khám cuối» (dùng ngay `thuoc_ha_glucose`, không thêm trường) |

Đổi một quyết định ở trên về sau thì sửa codebook, chạy lại bộ nạp G5 và ghi lời chủ nhiệm vào phiếu quyết định.

Cần bác sĩ kiểm chứng.
