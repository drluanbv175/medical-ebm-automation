# A5, SAP FINAL + SAP LOCK CERTIFICATE (DRAFT, CHỜ BÁC SĨ KÝ)
**Đề tài:** Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú: nghiên cứu cắt ngang mô tả  
**Mã:** ZZCANARY-CAT-NGANG-MO-TA | **Phiên bản SAP:** 1.0 | **Ngày sinh:** 2026-12-23
**Chuẩn báo cáo:** STROBE

> LƯU Ý: **CỔNG G4, SAP LOCK:** SAP này ở trạng thái DRAFT. Bác sĩ phải đọc, điền [CẦN...], KÝ ở Phần 5.
> Sau khi ký: KHÔNG thay đổi kết cục chính / mô hình chính. Phân tích thêm sau khi xem dữ liệu → ghi THĂM DÒ.

---

## PHẦN 1, THÔNG TIN ĐỀ TÀI

| Mục | Nội dung |
|---|---|
| Tên đề tài | Tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú: nghiên cứu cắt ngang mô tả |
| Mã nghiên cứu | ZZCANARY-CAT-NGANG-MO-TA |
| Thiết kế | Nghiên cứu Cắt ngang Mô tả (Cross-sectional / Prevalence) |
| Chuẩn báo cáo | STROBE |
| Ngày soạn SAP | 2026-12-23 |
| Phiên bản | 1.0 |

---

## PHẦN 2, LỊCH SỬ PHIÊN BẢN SAP

| Phiên bản | Ngày | Người soạn | Thay đổi chính |
|---|---|---|---|
| 1.0 | 2026-12-23 | [CẦN TÊN TÁC GIẢ] | Bản đầu tiên (tự động từ G1) |

---

## PHẦN 3, SAP 12 MỤC CUỐI

### §1 QUẦN THỂ PHÂN TÍCH

- **Quần thể chính:** Toàn bộ mẫu đủ tiêu chí  
- **Cỡ mẫu cuối:** N = 428 (độ tin cậy 95%, sai số tuyệt đối d = ±0,05)  
- **Tiêu chí nhận:** Tuổi ≥ 18; Chẩn đoán tăng huyết áp, đang điều trị ngoại trú ≥ 3 tháng *(điền sẵn từ quyết định đã chốt, thống kê viên/PI sửa nếu cần)*  
- **Tiêu chí loại:** Đang mang thai (theo khai báo của người bệnh); Không đồng ý tham gia *(điền sẵn từ quyết định đã chốt, thống kê viên/PI sửa nếu cần)*  

### §2 KẾT CỤC

- **Kết cục chính:** Tỷ lệ người bệnh đạt kiểm soát huyết áp; đo bằng Huyết áp phòng khám trung bình 2 lần đo < 140/90 mmHg; thời điểm: Tại lần khám khảo sát. Biến `kiem_soat_ha` *(điền sẵn từ quyết định đã chốt, thống kê viên/PI sửa nếu cần)*  
- **Đơn vị / ngưỡng:** nhị phân, Huyết áp phòng khám trung bình 2 lần đo < 140/90 mmHg  
- **Kết cục phụ 1:** Đặc điểm điều trị hạ áp hiện tại *(điền sẵn từ quyết định đã chốt, thống kê viên/PI sửa nếu cần)*  
- **Kết cục phụ 2:** Không có. G1 chốt 1 kết cục phụ *(điền sẵn từ quyết định đã chốt, thống kê viên/PI sửa nếu cần)*  
- **Kết cục an toàn:** [CẦN — đặc biệt với RCT]  

### §3 THỐNG KÊ MÔ TẢ

- Biến liên tục: trung bình ± SD (phân phối chuẩn) hoặc trung vị [IQR] (lệch)  
- Biến phân loại: n (%)  
- Mô tả toàn mẫu; kết cục chính trình bày tỷ lệ kèm khoảng tin cậy 95%  
- **Biến mô tả đặc điểm mẫu:** `tuoi` (tuổi), `gioi` (giới), `so_thuoc` (số thuốc hạ áp) *(từ ma trận mục tiêu–biến)*  

### §4 PHÂN TÍCH CHÍNH

- **Phương pháp:** Ước lượng tỷ lệ + KTC 95% (Wilson); tỷ lệ theo phân nhóm tiền định ở §7  
- **Quần thể:** Phân tích đầy đủ  
- **Trình bày:** ước lượng + 95%CI; không báo p-value đơn độc  

### §5 PHÂN TÍCH ĐA BIẾN

- **Biến độc lập đưa vào:** [CẦN BÁC SĨ LIỆT KÊ — kèm lý do lâm sàng / DAG]  
- **Phương pháp chọn biến:** Đưa vào toàn bộ (không stepwise)  
- **Giả định:** [CẦN kiểm tra PH / normality theo thiết kế]  

### §6 DỮ LIỆU THIẾU

- **Chiến lược:** Multiple Imputation (MI, m=20, method=pmm)  
- **Giả định:** MAR (missing at random)  
- **Biến đưa vào mô hình imputation:** `kiem_soat_ha` *(mọi biến phân tích của ma trận, thống kê viên xác nhận)*  
- **Phân tích hoàn chỉnh (complete case):** báo cáo song song với MI  

### §7 PHÂN TÍCH NHÓM NHỎ (Subgroup Analysis)

- **Nhóm nhỏ tiền định:** [CẦN BÁC SĨ — phải ghi TRƯỚC khi xem dữ liệu]  
- **Kiểm định tương tác:** Mô hình với interaction term  
- **Cảnh báo:** Phân tích nhóm nhỏ chỉ diễn giải thăm dò  

### §8 ĐA SO SÁNH

- **Điều chỉnh:** [CẦN — Bonferroni / FDR nếu > 3 kết cục chính]  
- **Kết cục được coi là kết cục chính:** chỉ 1  

### §9 PHÂN TÍCH ĐỘ NHẠY

- Định nghĩa thay thế của kết cục chính `kiem_soat_ha`: `kiem_soat_ha_130`. Đích huyết áp tâm thu < 130 mmHg theo hướng dẫn ACC/AHA 2017 (Whelton 2018, PMID 29133356); cùng mô hình phân tích chính, chỉ thay biến (khai ở bộ biến G3, trước khi xem dữ liệu)  
- Complete case vs MI  
- [CẦN BÁC SĨ thêm kịch bản cụ thể]  

### §10 PHẦN MỀM + SEED

- **Phần mềm:** Python 3 (statsmodels, pandas, numpy) qua công cụ phân tích của hệ thống (`tools/run_stats_analysis.py`, `tools/phan_tich_thiet_ke_dac_thu.py`) cho thống kê mô tả và các mô hình đã khai trong kế hoạch này; R ≥ 4.3 cho các phân tích cần gói chuyên dụng khi SAP có (biến thể mô hình thứ tự, hiệu chỉnh Firth, mô hình hỗn hợp, trọng số, trung gian, phân tích nhân tố); phiên bản thực chạy ghi trong nhật ký phân tích  
- **Packages:** [CẦN — survival, lme4, mice, gtsummary...]  
- **Kiểm tra chéo:** trước khi báo cáo, phân tích chính được chạy lại độc lập bằng phần mềm thứ hai (R; IBM SPSS Statistics khi sẵn có) trên cùng cơ sở dữ liệu đã khoá (`tools/kiem_cheo_g6.py`); chênh lệch vượt sai số làm tròn được truy nguyên và giải quyết trước khi báo cáo; báo cáo đối chiếu lưu cùng gói tái lập  
- **Random seed:** [CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026)]  

### §11 DUMMY TABLES (Khung bảng kết quả)

**Bảng 1, Đặc điểm mẫu nghiên cứu (mô tả toàn mẫu):**
| Biến | Toàn mẫu: n (%) hoặc trung bình ± SD |
|---|---|
| [CẦN thêm biến] | |

**Bảng 2, Kết cục chính (ước lượng theo độ chính xác):**
| Kết cục | Tỷ lệ (%) | 95%CI |
|---|---|---|
| [CẦN KẾT QUẢ THẬT] | | |

**Bảng MT1, Kết quả trả lời Mục tiêu 1 (MT1): Xác định tỷ lệ kiểm soát huyết áp ở người tăng huyết áp điều trị ngoại trú**
| Chỉ số | Ước lượng | 95%CI |
|---|---|---|
| [CẦN KẾT QUẢ THẬT — theo §4] | | |

### §12 ALPHA + ĐỘ CHÍNH XÁC (cỡ mẫu theo sai số cho phép)

- **Alpha (two-sided):** 0,05, độ tin cậy 95%  
- **Tỷ lệ ước lượng (p):** 0,5  
- **Sai số tuyệt đối cho phép (d):** ±0,05  
- **Cỡ mẫu:** N = 428  
- **Power:** không dùng, cỡ mẫu theo độ chính xác của ước lượng, không kiểm định giả thuyết  
- **Tỷ lệ bỏ cuộc dự kiến:** 0,1  

### §19 KHUNG QUẢN TRỊ VÀ BÁO CÁO CỦA SAP (Gamble 2017, PMID 29260229; Hiemstra 2019, PMID 31818263)

> Mỗi dòng ứng với một mục trong danh mục nội dung SAP của Gamble 2017 (Hiemstra 2019 cho nghiên cứu quan sát) mà §1–§18 chưa có chỗ. Mục bắt buộc: điền mọi ô, không xoá dòng nào.

- **Số đăng ký nghiên cứu (Gamble 1b):** [CẦN số đăng ký (ClinicalTrials.gov / WHO ICTRP / đăng ký trong nước) từ hồ sơ G2]  
- **Phiên bản đề cương tham chiếu (Gamble 3):** đề cương phiên bản 1.0 (theo hồ sơ G1 (`protocol_version`))
- **Người soạn SAP (Gamble 5, 6a):** [CẦN họ tên, đơn vị, vai trò của từng người soạn/góp ý SAP; bản nháp do máy sinh từ G1–G3 thì ghi rõ ai rà và chịu trách nhiệm nội dung]  
- **Bối cảnh và lý do (Gamble 7):** Câu hỏi nghiên cứu (G1): Tỷ lệ người tăng huyết áp điều trị ngoại trú đạt kiểm soát huyết áp là bao nhiêu? Tóm tắt bối cảnh và lý do: [CẦN 2–4 câu: bối cảnh, khoảng trống bằng chứng, lý do tiến hành — từ đề cương]  
- **Phân tích giữa kỳ (Gamble 13a, 13b, 13c):** [CẦN khai «không có phân tích giữa kỳ», hoặc thời điểm, điều chỉnh mức ý nghĩa và quy tắc dừng sớm]  
- **Thời điểm phân tích cuối (Gamble 14):** chỉ sau khi SAP được ký khoá (G4) và dữ liệu được khoá (G5); mốc kết thúc thu dữ liệu: [CẦN vd khi người tham gia cuối cùng hoàn tất lần đánh giá cuối]  
- **Sai lệch đề cương (Gamble 19c, 19d):** định nghĩa sai lệch quan trọng: [CẦN]; trình bày: số và tỷ lệ người tham gia có sai lệch theo loại  
- **Dữ liệu sàng lọc (Gamble 21):** [CẦN có ghi số người được sàng lọc, đủ tiêu chuẩn, được mời, đồng ý không; cách dùng để mô tả tính đại diện]  
- **Sơ đồ dòng người tham gia (Gamble 23):** Hình 1 theo STROBE: số được đánh giá đủ tiêu chuẩn, được chọn vào mẫu, được theo dõi và được phân tích, kèm số và lý do loại ở từng bước  
- **Rút khỏi và mất theo dõi (Gamble 24a, 24b, 24c):** mức rút: [CẦN phân biệt ngừng can thiệp/ngừng theo dõi/rút đồng ý, hoặc khai không áp dụng cho thiết kế một lần đo]; trình bày: số, thời điểm và lý do  
- **Biến phái sinh của kết cục (Gamble 26c):** [CẦN công thức tính biến phái sinh của kết cục (điểm thang đo, biến gộp, biến đổi), hoặc khai «không có biến phái sinh»]  
- **Phương án khi giả định không đạt (Gamble 27d):** [CẦN giả định nào được kiểm, ngưỡng coi là vi phạm, phương pháp thay thế khi vi phạm]  
- **Tổn hại (Gamble 30):** [CẦN biến cố bất lợi có được thu thập không; nếu có: định nghĩa, cách đánh giá và cách tóm tắt]  
- **Tài liệu tham chiếu cho phương pháp không chuẩn (Gamble 32a):** [CẦN trích dẫn (PMID/DOI) cho mỗi phương pháp không chuẩn, hoặc khai «không có»]  
- **Tài liệu tham chiếu: kế hoạch quản lý dữ liệu (Gamble 32b):** kế hoạch quản lý dữ liệu (DMP) trong hồ sơ G2 và bộ khoá dữ liệu G5 của đề tài, lưu tại `exports/ZZCANARY-CAT-NGANG-MO-TA/`  
- **Tài liệu tham chiếu: hồ sơ gốc đề tài (Gamble 32c):** `exports/ZZCANARY-CAT-NGANG-MO-TA/`, sổ cái phê duyệt có niêm phong và sản phẩm của từng cổng G0–G10  
- **Tài liệu tham chiếu: quy trình thao tác chuẩn (Gamble 32d):** [CẦN quy trình thao tác chuẩn (SOP) thống kê/quản lý dữ liệu của đơn vị, hoặc khai «không có SOP riêng»]  


---

## PHẦN 4, THAY ĐỔI SAU KHI KHÓA

| Ngày | Mô tả thay đổi | Loại | Người duyệt |
|---|---|---|---|
| (chưa có) | | | |

> **Quy tắc:** Mọi thay đổi sau khi ký → phân loại TIỀN ĐỊNH / THĂM DÒ / SAP AMENDMENT.  
> Không được thay đổi kết cục chính hoặc mô hình chính sau khi xem dữ liệu.

---

## PHẦN 5, SAP LOCK CERTIFICATE (DRAFT, CHỜ KÝ)

```
╔══════════════════════════════════════════════════════════════╗
║ SAP LOCK CERTIFICATE, PHIÊN BẢN 1.0 ║
╠══════════════════════════════════════════════════════════════╣
║ Đề tài : ZZCANARY-CAT-NGANG-MO-TA ║
║ Ngày soạn : 2026-12-23 ║
║ Cỡ mẫu : N = 428 ║
║ Alpha : 0,05 (độ tin cậy 95%) ║
║ Sai số d : ±0,05 (p = 0,5) ║
║ KQ chính : Tỷ lệ người bệnh đạt kiểm soát huyết áp; đo bằng Huyết áp phòng khám trung bình 2 lần đo < 140/90 mmHg; thời điểm: Tại lần khám khảo sát, biến `kiem_soat_ha` ║
║ Phân tích : [CẦN BÁC SĨ ĐIỀN — quần thể phân tích] ║
╠══════════════════════════════════════════════════════════════╣
║ TRẠNG THÁI: DRAFT, CHỜ KÝ ║
╠══════════════════════════════════════════════════════════════╣
║ Chủ nhiệm đề tài: _________________________ Ngày: ___/___/ ║
║ Đồng tác giả: _________________________ Ngày: ___/___/ ║
╚══════════════════════════════════════════════════════════════╝
  → Hợp đồng SAP máy đọc: G4_SAP_CONTRACT_ZZCANARY-CAT-NGANG-MO-TA.json · sha256 ffb0fd10320cb2b132bdeb8cb677d8802ad1620a6f9953f0699e73c06f3cd6c9

 → Ký số: thống kê viên/PI TỰ chạy approve_gate.py --gate G4 (sổ cái phê duyệt có niêm phong)
 → Bản giấy có chữ ký (nếu đơn vị yêu cầu): scan lưu exports/<study>/G4_SAP_SIGNED.pdf
 → Chỉ khi sổ cái có phê duyệt G4 hợp lệ mới được xem dữ liệu (G5→G6)
```

---

## PHẦN 6, TIÊU CHÍ QUA CỔNG G4 + CƠ CHẾ MỞ KHÓA

**Để G4 đạt PASS_G4_SAP_LOCKED:**
1. Điền TẤT CẢ ô [CẦN...] ở các mục bắt buộc §1/§2/§4/§5/§9/§10/§19 và ở chứng chỉ khoá (Phần 5); không xoá mục bắt buộc nào
2. Chạy `python3 tools/hop_dong_sap.py ghi --study ZZCANARY-CAT-NGANG-MO-TA` sau khi điền xong (lập hợp đồng SAP máy đọc G4_SAP_CONTRACT_ZZCANARY-CAT-NGANG-MO-TA.json, ghi băm vào chứng chỉ khoá), rồi `python3 tools/g4_quality_gate.py --study ZZCANARY-CAT-NGANG-MO-TA`. Trạng thái phải là READY_FOR_SIGNATURE (G3 đã chốt PASS_G3_CONFIRMED, số liệu ký khớp G3)
3. Thống kê viên/PI ghi xác nhận vào study_meta.json → gate_params.G4 (epv_vif_reviewed, missing_data_mechanism_confirmed, subgroup_multiplicity_predefined_confirmed, reviewed_by_role, reviewed_at ISO-8601, dau_van_tay_chot = dấu nội dung SAP mà bộ chấm in)
4. Thống kê viên/PI TỰ ký: `python3 tools/approve_gate.py --study ZZCANARY-CAT-NGANG-MO-TA --gate G4 --artifact exports/ZZCANARY-CAT-NGANG-MO-TA/G4_A5_SAP_FINAL_ZZCANARY-CAT-NGANG-MO-TA.md --reviewer-role <METHODS_STATISTICS_REVIEWER / BIOSTATISTICIAN / STATISTICIAN HOẶC PI / PI_PROJECT_OWNER / PRINCIPAL_INVESTIGATOR> --reviewer-ref <mã người duyệt>`, hệ thống KHÔNG tự ghi trạng thái khoá

**Chỉ sau khi G4 được ký trên sổ cái:**
- Mới được mở dữ liệu (G5)
- Mới được chạy phân tích chính (G6)
- Mọi phân tích trước khi ký bị coi là 'thăm dò'

---
*Cần bác sĩ kiểm chứng. SAP này chỉ có hiệu lực pháp lý sau khi được ký.*