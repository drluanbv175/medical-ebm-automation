# Bộ biến số đề tài (G3-T2) · btm-dtd2-ngoai-tru-BVQY175

<!-- TRANG-THAI:BAT-DAU -->
> **[CẦN PI DUYỆT]** Máy soạn ngày 2026-12-12 từ bộ biến máy của đề tài (`_bo-bien-rieng.csv`, `_bien-phai-sinh.csv`, `_ma-tran-muc-tieu-bien.csv`, `_ma-thieu-theo-bien.csv`). Khi PI đã duyệt, bảng này là NGUỒN NGƯỜI DUYỆT: từ điển nhập liệu G5, mẫu nhập Excel/SPSS và tệp SPSS/R phải khớp bảng này (G5-AUTO-11). Bản nháp CHƯA duyệt KHÔNG được tính là nguồn người duyệt, vì máy so với bảng do chính nó sinh ra là vòng tròn.
>
> **PI làm:** (1) đọc từng dòng — tên, nhãn, loại, giá trị hợp lệ, vai trò, mục tiêu, bắt buộc, điều kiện hiện; (2) sai ở đâu thì sửa thẳng trong tệp này, hoặc yêu cầu sửa bộ biến máy rồi soạn lại; (3) khi đồng ý, ghi vào `study_meta.json` → `gate_params.G3.bo_bien_so_duyet` = `{"reviewed_at": "<ISO-8601>", "dau_van_tay": "<dấu>"}`, dấu lấy từ lệnh `python3 tools/bang_bien_g3.py trang-thai --study btm-dtd2-ngoai-tru-BVQY175` (tính trên nội dung HIỆN TẠI; sửa bảng sau khi ghi thì phải ghi lại). Agent KHÔNG ghi xác nhận này. Khung trạng thái này không tính vào dấu — PI có thể đổi dòng «[CẦN PI DUYỆT]» thành «ĐÃ DUYỆT <ngày>».
<!-- TRANG-THAI:KET-THUC -->

<!-- BANG-BIEN-G3: may-soan ngay=2026-12-12 dau_nguon=dd6927440955fd7f dau_soan=a187e765f6252609 dau_khung=db51f93fa281bf6c -->

## 1. Tóm tắt

- **62 trường nhập** trong 7 biểu mẫu: `sang_loc_ho_so` (17), `thong_tin_chung` (8), `dtd_benh_kem` (12), `xet_nghiem_than` (13), `ket_qua_creat` (2), `ket_qua_uacr` (2), `thuoc` (8).
- **40 biến phái sinh** tính ở bước phân tích (không nhập tay).
- **Ma trận mục tiêu → biến:** 23 dòng, 3 mục tiêu.
- Không có trường định danh: đúng.

## 2. Bảng bộ biến (trường nhập)

**Biểu mẫu `sang_loc_ho_so`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `record_id` | Mã nghiên cứu | chữ tự do | chữ tự do | sang_loc_ho_so | — | — | — | có | — | Dạng BTM-001, BTM-002… cấp theo thứ tự mở hồ sơ. KHÔNG dùng mã người bệnh của eHospital |
| `thu_tu_ngau_nhien` | Số thứ tự của hồ sơ trong danh sách đã xếp ngẫu nhiên | số nguyên | 1 – 100000 | sang_loc_ho_so | — | — | — | có | — | Số dòng trong danh sách khung mẫu sau khi xếp ngẫu nhiên (đã ghi hạt giống) |
| `nguoi_trich` | Người trích | chọn một | 1, Chủ nhiệm; 2, Người trích lại (kiểm chứng 10%) | sang_loc_ho_so | — | — | — | có | — | Bản trích lại 10% nhập vào một dự án REDCap riêng dùng chung từ điển này, giữ nguyên mã nghiên cứu |
| `ngay_trich` | Ngày trích hồ sơ | ngày | 2026-12-14 – 2027-12-31 | sang_loc_ho_so | — | — | — | có | — | Không sớm hơn ngày Hội đồng Y đức phê duyệt (T0) |
| `thoi_gian_trich_phut` | Thời gian trích hồ sơ này (phút) | số nguyên | 1 – 240 | sang_loc_ho_so | — | — | — | không | — | Bắt buộc ghi ở 10 hồ sơ đầu để ước tổng thời gian trích (sổ rủi ro R8) |
| `ho_so_mo_duoc` | Mở được hồ sơ trên eHospital | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | — | — |
| `tc_tuoi18` | Từ 18 tuổi trở lên tại lượt khám đầu tiên trong năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `tc_e11` | Có mã E11 (chẩn đoán chính hoặc kèm theo) ở ít nhất một lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `tc_2luot` | Có từ 2 lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `sl_tuoi` | Nếu chỉ có 1 lượt khám: tuổi (năm) tại lượt khám đó | số nguyên | 0 – 110 | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | Chỉ ghi khi câu 9 = Không; so sánh người bị loại với mẫu (SAP §1) |
| `sl_gioi` | Nếu chỉ có 1 lượt khám: giới | chọn một | 1, Nam; 2, Nữ | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | — |
| `sl_nhom_doi_tuong` | Nếu chỉ có 1 lượt khám: nhóm đối tượng khám tại lượt khám đó | chọn một | 1, Quân nhân; 2, Bảo hiểm y tế; 3, Dịch vụ; 4, Khác | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' and [tc_2luot] = '0' | — |
| `lt_loc_ghep` | Đang lọc máu hoặc đã ghép thận (mã Z49, Z99.2, Z94.0, T86.1 hoặc chỉ định lọc máu trên eHospital) | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `lt_thai` | Có thai trong năm 2026 (mã chương O hoặc Z33) | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `lt_dtd_khac` | Có mã E10, E12 hoặc E13 ở bất kỳ lượt khám nào năm 2026 | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `trung_nguoi` | Người bệnh này đã có trong mẫu dưới một mã nghiên cứu khác | chọn một | 1, Có; 0, Không | sang_loc_ho_so | — | — | — | có | [ho_so_mo_duoc] = '1' | — |
| `du_tieu_chuan` | Đủ tiêu chuẩn — đưa vào mẫu (máy tự tính) | tính tự động (calc) | công thức: if([ho_so_mo_duoc] = '1' and [tc_tuoi18] = '1' and [tc_e11] = '1' and [tc_2luot] = '1' and [lt_loc_ghep] = '0' and [lt_thai] = '0' and [lt_dtd_khac] = '0' and [trung_nguoi] = '0', 1, 0) | sang_loc_ho_so | — | — | — | không | — | 1 = đưa vào mẫu; 0 = loại, ghi lý do qua các câu trên. Trích tiếp hồ sơ kế tiếp cho tới khi đủ 385 hồ sơ có giá trị 1 |

**Biểu mẫu `thong_tin_chung`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `tuoi` | Tuổi (năm) tại lượt khám đầu tiên trong năm 2026 | số nguyên | 18 – 110 | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — |
| `gioi` | Giới | chọn một | 1, Nam; 2, Nữ | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — |
| `nhom_doi_tuong` | Nhóm đối tượng khám tại lượt khám đầu tiên trong năm 2026 | chọn một | 1, Quân nhân; 2, Bảo hiểm y tế; 3, Dịch vụ; 4, Khác | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — |
| `so_luot_kham` | Số lượt khám ngoại trú tại Khoa Khám bệnh năm 2026 | số nguyên | 2 – 200 | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | — |
| `ngay_kham_dau` | Ngày lượt khám đầu tiên tại Khoa Khám bệnh năm 2026 | ngày | 2026-01-01 – 2026-12-31 | thong_tin_chung | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ngay_kham_cuoi` | Ngày lượt khám cuối cùng tại Khoa Khám bệnh năm 2026 | ngày | 2026-01-01 – 2026-12-31 | thong_tin_chung | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `phong_kham_chinh` | Nhóm phòng khám theo dõi chính | chọn một | 1, Nội tiết; 2, Nội chung (nội tổng hợp); 3, Khác | thong_tin_chung | yeu_to | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | Nhóm phòng (nội tiết; nội chung, tức nội tổng hợp; khác) có nhiều lượt khám nhất năm 2026; bằng nhau thì lấy nhóm phòng của lượt khám cuối. Mỗi mã phòng khám trên eHospital quy về đúng một nhóm theo bảng ánh xạ mã phòng khám ở sổ khung mẫu (Phụ lục E của đề cương) |
| `ma_bs_chinh` | Mã giả danh bác sĩ phụ trách chính | chữ tự do | chữ tự do | thong_tin_chung | cum | 3 | eHospital — mục B | có | [du_tieu_chuan] = '1' | Bác sĩ có nhiều lượt khám nhất năm 2026; bằng nhau thì bác sĩ của lượt khám cuối. Ghi mã giả danh dạng BS-01, BS-02… theo bảng nối mã giữ riêng tại đơn vị (KHÔNG ghi họ tên hay mã nhân viên); dùng cho sai số chuẩn theo cụm bác sĩ ở MT3 |

**Biểu mẫu `dtd_benh_kem`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `nam_chan_doan_dtd` | Năm được chẩn đoán đái tháo đường (theo bệnh án) | số nguyên | 1950 – 2026 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS |
| `tha` | Tăng huyết áp: có mã I10–I15 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | yeu_to | 3 | eHospital — mục C | có | [du_tieu_chuan] = '1' | — |
| `ascvd` | Bệnh tim mạch do xơ vữa: có mã I20–I25, I63–I66, G45, I70, I73.9, Z95.1 hoặc Z95.5 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `suy_tim` | Suy tim: có mã I50, I11.0, I13.0 hoặc I13.2 ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ma_btm_ghi_nhan` | Có mã bệnh thận mạn hoặc biến chứng thận do ĐTĐ (N18, E11.2, N08.3) ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ma_than_mo_rong` | Có mã thận khác (N19, I12, I13, R80) ở ít nhất một lượt khám năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `can_nang` | Cân nặng (kg) tại lượt khám gần nhất có ghi cả cân nặng và chiều cao | số | 25 – 250 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS |
| `chieu_cao` | Chiều cao (cm) tại cùng lượt khám đó | số | 120 – 220 | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | Hồ sơ không ghi ⇒ mã thiếu KGHS |
| `bmi` | BMI (kg/m², máy tự tính) | tính tự động (calc) | công thức: round([can_nang] / (([chieu_cao] / 100) ^ 2), 1) | dtd_benh_kem | — | — | — | không | [du_tieu_chuan] = '1' | — |
| `co_hba1c` | Có kết quả HbA1c trong eHospital năm 2026 | chọn một | 1, Có; 0, Không | dtd_benh_kem | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `hba1c_gt` | HbA1c gần nhất năm 2026 (%) | số | 3 – 20 | dtd_benh_kem | — | — | — | có | [co_hba1c] = '1' | Kết quả báo theo mmol/mol thì đổi: % = mmol/mol × 0,0915 + 2,15 |
| `hba1c_ngay` | Ngày làm HbA1c gần nhất | ngày | 2026-01-01 – 2026-12-31 | dtd_benh_kem | — | — | — | có | [co_hba1c] = '1' | — |

**Biểu mẫu `xet_nghiem_than`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `so_lan_creat` | Số kết quả creatinin huyết thanh trong eHospital năm 2026 | số nguyên | 0 – 100 | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | Đếm theo bảng ánh xạ tên xét nghiệm đã duyệt; 0 = không có kết quả nào; phải bằng số lần lặp đã nhập ở form ket_qua_creat |
| `creat_don_vi` | Đơn vị creatinin trên eHospital | chọn một | 1, µmol/L; 2, mg/dL | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | — |
| `so_lan_uacr` | Số kết quả UACR (tỷ số albumin/creatinin niệu) trong eHospital năm 2026 | số nguyên | 0 – 60 | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | CHỈ dạng tỷ số albumin/creatinin. Nồng độ microalbumin niệu đơn thuần và que nhúng ghi ở câu alb_khac; phải bằng số lần lặp đã nhập ở form ket_qua_uacr |
| `uacr_don_vi` | Đơn vị UACR trên eHospital | chọn một | 1, mg/g; 2, mg/mmol | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | — |
| `alb_khac` | Có xét nghiệm albumin hoặc protein niệu dạng KHÁC trong eHospital năm 2026 (nồng độ microalbumin niệu, que nhúng…) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `alb_khac_loai` | Loại xét nghiệm albumin/protein niệu dạng khác | chọn nhiều | 1, Nồng độ microalbumin niệu; 2, Que nhúng protein niệu; 3, Protein niệu 24 giờ hoặc tỷ số protein/creatinin; 4, Khác | xet_nghiem_than | — | — | — | có | [alb_khac] = '1' | — |
| `alb_khac_bat_thuong` | Có ít nhất một kết quả dạng khác vượt giới hạn tham chiếu của phòng xét nghiệm | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [alb_khac] = '1' | — |
| `creat_ngoai_vien` | Bệnh án ghi kết quả creatinin làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `creat_nv_ngay` | Creatinin ngoài viện gần nhất: ngày | ngày | 2026-01-01 – 2026-12-31 | xet_nghiem_than | — | — | — | có | [creat_ngoai_vien] = '1' | — |
| `creat_nv_gt` | Creatinin ngoài viện gần nhất: giá trị (cùng đơn vị với creat_don_vi) | số | 0.1 – 2000 | xet_nghiem_than | — | — | — | có | [creat_ngoai_vien] = '1' | — |
| `uacr_ngoai_vien` | Bệnh án ghi kết quả UACR làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả) | chọn một | 1, Có; 0, Không | xet_nghiem_than | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `uacr_nv_ngay` | UACR ngoài viện gần nhất: ngày | ngày | 2026-01-01 – 2026-12-31 | xet_nghiem_than | — | — | — | có | [uacr_ngoai_vien] = '1' | — |
| `uacr_nv_gt` | UACR ngoài viện gần nhất: giá trị (cùng đơn vị với uacr_don_vi) | số | 0 – 10000 | xet_nghiem_than | — | — | — | có | [uacr_ngoai_vien] = '1' | — |

**Biểu mẫu `ket_qua_creat`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `creat_ngay` | Creatinin — ngày lấy mẫu | ngày | 2026-01-01 – 2026-12-31 | ket_qua_creat | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | Ghi MỌI kết quả năm 2026, không chọn lọc; thứ tự nhập không quan trọng — máy xếp theo ngày. Số lần lặp phải bằng so_lan_creat |
| `creat_gt` | Creatinin — giá trị | số | 0.1 – 2000 | ket_qua_creat | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_creat] >= 1 | — |

**Biểu mẫu `ket_qua_uacr`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `uacr_ngay` | UACR — ngày lấy mẫu | ngày | 2026-01-01 – 2026-12-31 | ket_qua_uacr | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | Ghi MỌI kết quả dạng tỷ số albumin/creatinin năm 2026, không chọn lọc; thứ tự nhập không quan trọng — máy xếp theo ngày. Số lần lặp phải bằng so_lan_uacr |
| `uacr_gt` | UACR — giá trị | số | 0 – 10000 | ket_qua_uacr | — | — | — | có | [du_tieu_chuan] = '1' and [so_lan_uacr] >= 1 | — |

**Biểu mẫu `thuoc`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `thuoc_ha_glucose` | Nhóm thuốc hạ glucose có trong đơn tại lượt khám cuối năm 2026 | chọn nhiều | 1, Metformin; 2, Sulfonylurea; 3, Ức chế DPP-4; 4, Ức chế SGLT2; 5, Đồng vận thụ thể GLP-1; 6, Thiazolidinedion; 7, Ức chế alpha-glucosidase; 8, Insulin; 9, Nhóm khác; 0, Không có thuốc hạ glucose | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Viên phối hợp đánh dấu mọi nhóm thành phần |
| `don_ha_glucose_nam` | Có ít nhất một đơn thuốc hạ glucose ở bất kỳ lượt khám nào năm 2026 | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Xem đơn của mọi lượt khám năm 2026, không chỉ lượt cuối; chỉ ghi có/không, không ghi nhóm thuốc |
| `raasi` | ACEi hoặc ARB có trong đơn tại lượt khám cuối năm 2026 | chọn một | 0, Không; 1, ACEi; 2, ARB; 3, Cả ACEi và ARB | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | Kể cả viên phối hợp (ví dụ perindopril/amlodipin) |
| `thuoc_ngoai_don` | Bệnh án ghi người bệnh đang dùng nhưng KHÔNG có trong đơn eHospital (thuốc kê hoặc mua ngoài) | chọn nhiều | 1, ACEi hoặc ARB; 2, Ức chế SGLT2; 0, Không có | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ccd_raasi` | Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp ACEi/ARB | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ccd_raasi_ly_do` | Lý do được ghi | chọn nhiều | 1, Tăng kali máu; 2, Phù mạch; 3, Hạ huyết áp; 4, Tăng creatinin hoặc tổn thương thận cấp; 5, Có thai hoặc dự định có thai; 6, Khác | thuoc | — | — | — | có | [ccd_raasi] = '1' | — |
| `ccd_sglt2i` | Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp thuốc ức chế SGLT2 | chọn một | 1, Có; 0, Không | thuoc | — | — | — | có | [du_tieu_chuan] = '1' | — |
| `ccd_sglt2i_ly_do` | Lý do được ghi | chọn nhiều | 1, Nhiễm toan ceton; 2, Nhiễm khuẩn tiết niệu – sinh dục tái diễn; 3, eGFR dưới ngưỡng dùng thuốc; 4, Giảm thể tích hoặc hạ huyết áp; 5, Khác | thuoc | — | — | — | có | [ccd_sglt2i] = '1' | — |

## 3. Biến phái sinh (tính ở bước phân tích)

| Tên | Nhãn | Kiểu | Định nghĩa / công thức | Công thức máy | Biến nguồn | Lặp k | Nhãn giá trị | Người duyệt công thức |
|---|---|---|---|---|---|---|---|---|
| `egfr_k` | eGFR tại từng kết quả creatinin (k = 1…số kết quả, xếp theo ngày) | Định lượng, mL/phút/1,73 m² | CKD-EPI 2021 không hệ số chủng tộc: eGFR = 142 × min(Scr/κ, 1)^α × max(Scr/κ, 1)^(−1,200) × 0,9938^tuổi × 1,012 (nếu nữ); κ = 0,7 (nữ) / 0,9 (nam); α = −0,241 (nữ) / −0,302 (nam); Scr tính bằng mg/dL (µmol/L chia 88,4) | ckd_epi_2021(neu(creat_don_vi == 1, creat_{k}_gt / 88.4, creat_{k}_gt), tuoi, gioi == 2) | creat_k_gt creat_don_vi tuoi gioi | 1-creat | — | PI:PI-BTM-01:2026-11-15:550181d244b0 |
| `egfr_cuoi` | eGFR của kết quả creatinin gần nhất | Định lượng | egfr_k của ô có ngày muộn nhất | gt_moi_nhat(ho("egfr_{k}", 1, "creat"), ho("creat_{k}_ngay", 1, "creat")) | egfr_k creat_k_ngay | — | — | PI:PI-BTM-01:2026-11-15:d0c6950d8736 |
| `uacr_mg_g_k` | UACR đổi về mg/g tại từng kết quả (k = 1…số kết quả, xếp theo ngày) | Định lượng, mg/g | Giữ nguyên nếu đơn vị là mg/g; nhân 8,84 nếu đơn vị là mg/mmol (hệ số quy đổi mg/mmol sang mg/g) | neu(uacr_don_vi == 2, uacr_{k}_gt * 8.84, uacr_{k}_gt) | uacr_k_gt uacr_don_vi | 1-uacr | — | PI:PI-BTM-01:2026-11-15:0a75c7be43aa |
| `nhom_g` | Nhóm eGFR theo KDIGO | Thứ bậc | G1 ≥ 90; G2 60–89; G3a 45–59; G3b 30–44; G4 15–29; G5 < 15 (theo egfr_cuoi) | nhom(egfr_cuoi, [15, 30, 45, 60, 90], [6, 5, 4, 3, 2, 1]) | egfr_cuoi | — | 1, G1 / 2, G2 / 3, G3a / 4, G3b / 5, G4 / 6, G5 | PI:PI-BTM-01:2026-11-15:17cb7b43cd33 |
| `nhom_a` | Nhóm albumin niệu theo KDIGO | Thứ bậc | A1 < 30; A2 30–300; A3 > 300 mg/g (theo UACR gần nhất) | neu(gt_moi_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr")) > 300, 3, neu(gt_moi_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr")) >= 30, 2, 1)) | uacr_mg_g_k uacr_k_ngay | — | 1, A1 / 2, A2 / 3, A3 | PI:PI-BTM-01:2026-11-15:a23f43c013e3 |
| `xn_du` | KẾT CỤC CHÍNH — được xét nghiệm đủ UACR và creatinin năm 2026 | Nhị phân | 1 nếu so_lan_uacr ≥ 1 VÀ so_lan_creat ≥ 1; ngược lại 0 | so_lan_uacr >= 1 and so_lan_creat >= 1 | so_lan_uacr so_lan_creat | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:6ba7e669ce7e |
| `xn_du_nhay_alb` | Kết cục chính — độ nhạy 1: tính cả albumin niệu dạng khác | Nhị phân | 1 nếu (so_lan_uacr ≥ 1 HOẶC alb_khac = 1) VÀ so_lan_creat ≥ 1 | (so_lan_uacr >= 1 or alb_khac == 1) and so_lan_creat >= 1 | so_lan_uacr alb_khac so_lan_creat | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:ecc5af10cf80 |
| `xn_du_nhay_nv` | Kết cục chính — độ nhạy 2: tính cả kết quả ngoài viện bệnh án có ghi | Nhị phân | 1 nếu (so_lan_uacr ≥ 1 HOẶC uacr_ngoai_vien = 1) VÀ (so_lan_creat ≥ 1 HOẶC creat_ngoai_vien = 1) | (so_lan_uacr >= 1 or uacr_ngoai_vien == 1) and (so_lan_creat >= 1 or creat_ngoai_vien == 1) | so_lan_uacr uacr_ngoai_vien so_lan_creat creat_ngoai_vien | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:82db11ea2951 |
| `khong_xn_du` | Không được xét nghiệm đủ (biến phụ thuộc của MT3) | Nhị phân | 1 − xn_du | 1 - xn_du | xn_du | — | 0, Được xét nghiệm đủ / 1, Không | PI:PI-BTM-01:2026-11-15:7344469ab2b9 |
| `egfr_thap_xn` | eGFR dưới 60 đã xác nhận | Nhị phân | Có 2 kết quả eGFR < 60 cách nhau từ 90 ngày | co_hai_lan(ho("egfr_{k}", 1, "creat"), ho("creat_{k}_ngay", 1, "creat"), "<", 60, cach_ngay=90) | egfr_k creat_k_ngay | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:4c021894a980 |
| `alb_xn` | Albumin niệu đã xác nhận | Nhị phân | Có 2 kết quả UACR ≥ 30 mg/g cách nhau từ 90 ngày | co_hai_lan(ho("uacr_mg_g_{k}", 1, "uacr"), ho("uacr_{k}_ngay", 1, "uacr"), ">=", 30, cach_ngay=90) | uacr_mg_g_k uacr_k_ngay | — | 0, Không / 1, Có | PI:PI-BTM-01:2026-11-15:065bed7a8a08 |
| `phan_loai_btm` | Phân loại bệnh thận mạn theo xét nghiệm | Định danh | 2 = BTM xác nhận (egfr_thap_xn = 1 hoặc alb_xn = 1); 1 = nghi BTM (có ít nhất 1 kết quả eGFR < 60 hoặc UACR ≥ 30 nhưng chưa xác nhận); 0 = không BTM (xn_du = 1, mọi kết quả trong giới hạn); 9 = không đủ xét nghiệm để phân loại | neu(egfr_thap_xn == 1 or alb_xn == 1, 2, neu(co_it_nhat(ho("egfr_{k}", 1, "creat"), "<", 60) == 1 or co_it_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ">=", 30) == 1, 1, neu(la_thieu(xn_du), 9, neu(xn_du == 1, 0, 9)))) | egfr_thap_xn alb_xn egfr_k uacr_mg_g_k xn_du | — | 0, Không BTM / 1, Nghi BTM / 2, BTM xác nhận / 9, Không đủ xét nghiệm để phân loại | PI:PI-BTM-01:2026-11-15:5c9bdbe68d81 |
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
| `chi_dinh_raasi_1lan` | Chỉ định ACEi/ARB — albumin niệu chỉ cần một lần | Nhị phân | 1 khi tha = 1 và có ít nhất 1 kết quả UACR ≥ 30 mg/g năm 2026 | tha == 1 and co_it_nhat(ho("uacr_mg_g_{k}", 1, "uacr"), ">=", 30) == 1 | tha uacr_mg_g_k | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-15:2d402bf70ebb |
| `dn4_co_don` | Quần thể ĐN4 — có đơn thuốc hạ glucose trong năm 2026 | Nhị phân | 1 nếu don_ha_glucose_nam = 1 | don_ha_glucose_nam == 1 | don_ha_glucose_nam | — | 1, Có / 0, Không | PI:PI-BTM-01:2026-11-18:a8cf1a0c1db8 |
| `chi_dinh_raasi_alb` | Chỉ định ACEi/ARB — albumin niệu xác nhận, không đòi tăng huyết áp | Nhị phân | 1 khi alb_xn = 1 | alb_xn == 1 | alb_xn | — | 1, Có / 0, Không | chưa duyệt |
| `dn11_kham_cuoi_dtd` | Quần thể ĐN11 — lượt khám cuối có ít nhất một nhóm thuốc hạ glucose | Nhị phân | 1 khi so_nhom_ha_glucose ≥ 1 | so_nhom_ha_glucose >= 1 | so_nhom_ha_glucose | — | 1, Có / 0, Không | chưa duyệt |
| `nhom_doi_tuong_2` | Nhóm đối tượng 2 mức (quân nhân / khác) | Phân loại | 1 = quân nhân; 2 = BHYT/dịch vụ/khác | nhom(nhom_doi_tuong, [2], [1, 2]) | nhom_doi_tuong | — | 1, Quân nhân / 2, Khác | chưa duyệt |
| `phong_kham_2` | Nhóm phòng khám theo dõi chính 2 mức (nội tiết / khác) | Phân loại | 1 = nội tiết; 2 = nội chung/khác | nhom(phong_kham_chinh, [2], [1, 2]) | phong_kham_chinh | — | 1, Nội tiết / 2, Khác | chưa duyệt |
| `dung_raasi_nd` | Đang dùng ACEi/ARB — tính cả thuốc ngoài đơn | Nhị phân | 1 nếu raasi ∈ {1, 2, 3} hoặc thuoc_ngoai_don(1) = 1 | trong(raasi, [1, 2, 3]) or thuoc_ngoai_don___1 == 1 | raasi thuoc_ngoai_don | — | 0, Không / 1, Có | chưa duyệt |
| `dung_sglt2i_nd` | Đang dùng thuốc ức chế SGLT2 — tính cả thuốc ngoài đơn | Nhị phân | 1 nếu thuoc_ha_glucose(4) = 1 hoặc thuoc_ngoai_don(2) = 1 | thuoc_ha_glucose___4 == 1 or thuoc_ngoai_don___2 == 1 | thuoc_ha_glucose thuoc_ngoai_don | — | 0, Không / 1, Có | chưa duyệt |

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

- `chi_dinh_raasi_alb`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- `dn11_kham_cuoi_dtd`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- `nhom_doi_tuong_2`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- `phong_kham_2`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- `dung_raasi_nd`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- `dung_sglt2i_nd`: công thức biến phái sinh chưa có người duyệt (thống kê viên/PI — MT-08)
- 54 trường chưa gắn mục tiêu nào trong ma trận (mô tả/sàng lọc?): `thu_tu_ngau_nhien`, `nguoi_trich`, `ngay_trich`, `thoi_gian_trich_phut`, `ho_so_mo_duoc`, `tc_tuoi18`, `tc_e11`, `tc_2luot`, `sl_tuoi`, `sl_gioi`, `sl_nhom_doi_tuong`, `lt_loc_ghep`, `lt_thai`, `lt_dtd_khac`, `trung_nguoi` …

Cần bác sĩ kiểm chứng.
