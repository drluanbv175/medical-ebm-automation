# PHIẾU THU THẬP SỐ LIỆU

**Đề tài:** Thực trạng phát hiện và điều trị bảo vệ thận ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú tại Bệnh viện Quân y 175 theo KDIGO 2022, KDIGO 2024 và ADA 2026

**Nguồn dữ liệu:** hồ sơ bệnh án điện tử trên eHospital, cửa sổ 01/01/2026–31/12/2026 · **Phiếu dựng từ:** `_bo-bien-rieng.csv` (codebook mục 2.7, chủ nhiệm duyệt B1–B9 ngày 28/10/2026; phiên bản 2 theo QĐ-2 và QĐ-4 ngày 12/12/2026, CAPA-20261212-01) · **Quy trình:** SOP-TR-01

> Phiếu KHÔNG ghi bất kỳ thông tin định danh nào của người bệnh. Chỉ ghi mã nghiên cứu. Bảng nối mã nghiên cứu với mã người bệnh do chủ nhiệm giữ riêng (SOP-TR-01 mục 8). Dữ kiện trích được nhập vào hệ nhập liệu cục bộ dựng theo từ điển này (bệnh viện chưa có REDCap); bản giấy này dùng làm Phụ lục C của đề cương và để tập trích. Cần bác sĩ kiểm chứng.


## A. Sàng lọc hồ sơ (ghi cho MỌI hồ sơ đã mở, kể cả hồ sơ bị loại)

**1. Mã nghiên cứu** `record_id`

   __________

   *Ghi chú: Dạng BTM-001, BTM-002… cấp theo thứ tự mở hồ sơ. KHÔNG dùng mã người bệnh của eHospital*

**2. Số thứ tự của hồ sơ trong danh sách đã xếp ngẫu nhiên** `thu_tu_ngau_nhien`

   __________ (từ 1 đến 100000)

   *Ghi chú: Số dòng trong danh sách khung mẫu sau khi xếp ngẫu nhiên (đã ghi hạt giống)*

**3. Người trích** `nguoi_trich`

   ☐ Chủ nhiệm   ☐ Người trích lại (kiểm chứng 10%)

   *Ghi chú: Bản trích lại 10% nhập vào một kho nhập liệu riêng dùng chung từ điển này, giữ nguyên mã nghiên cứu*

**4. Ngày trích hồ sơ** `ngay_trich`

   ___ / ___ / ______ (ngày/tháng/năm)

**5. Thời gian trích hồ sơ này (phút)** `thoi_gian_trich_phut`

   __________ (từ 1 đến 240)

   *Ghi chú: Bắt buộc ghi ở 10 hồ sơ đầu để ước tổng thời gian trích (sổ rủi ro R8)*

**6. Mở được hồ sơ trên eHospital** `ho_so_mo_duoc`

   ☐ Có   ☐ Không

**7. Từ 18 tuổi trở lên tại lượt khám đầu tiên trong năm 2026** `tc_tuoi18` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**8. Có mã E11 (chẩn đoán chính hoặc kèm theo) ở ít nhất một lượt khám ngoại trú tại Khoa Khám bệnh năm 2026** `tc_e11` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**9. Có từ 2 lượt khám ngoại trú tại Khoa Khám bệnh năm 2026** `tc_2luot` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**9a. Nếu câu 9 = Không — tuổi (năm) tại lượt khám đó** `sl_tuoi`

   ……… năm

**9b. Nếu câu 9 = Không — giới** `sl_gioi`

   ☐ Nam   ☐ Nữ

**9c. Nếu câu 9 = Không — nhóm đối tượng khám tại lượt khám đó** `sl_nhom_doi_tuong`

   ☐ Quân nhân   ☐ Bảo hiểm y tế   ☐ Dịch vụ   ☐ Khác

**10. Đang lọc máu hoặc đã ghép thận (mã Z49, Z99.2, Z94.0, T86.1 hoặc chỉ định lọc máu trên eHospital)** `lt_loc_ghep` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**11. Có thai trong năm 2026 (mã chương O hoặc Z33)** `lt_thai` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**12. Có mã E10, E12 hoặc E13 ở bất kỳ lượt khám nào năm 2026** `lt_dtd_khac` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**13. Người bệnh này đã có trong mẫu dưới một mã nghiên cứu khác** `trung_nguoi` — *chỉ điền khi mở được hồ sơ = Có*

   ☐ Có   ☐ Không

**14. Đủ tiêu chuẩn — đưa vào mẫu (máy tự tính)** `du_tieu_chuan`

   *(máy tự tính theo từ điển — không điền tay)*

   *Ghi chú: 1 = đưa vào mẫu; 0 = loại, ghi lý do qua các câu trên. Trích tiếp hồ sơ kế tiếp cho tới khi đủ 385 hồ sơ có giá trị 1*


## B. Thông tin chung

*Phần B–F chỉ điền cho hồ sơ đủ tiêu chuẩn (phần A: đủ tiêu chuẩn = 1).*

**15. Tuổi (năm) tại lượt khám đầu tiên trong năm 2026** `tuoi`

   __________ (từ 18 đến 110)

**16. Giới** `gioi`

   ☐ Nam   ☐ Nữ

**17. Nhóm đối tượng khám tại lượt khám đầu tiên trong năm 2026** `nhom_doi_tuong`

   ☐ Quân nhân   ☐ Bảo hiểm y tế   ☐ Dịch vụ   ☐ Khác

**18. Số lượt khám ngoại trú tại Khoa Khám bệnh năm 2026** `so_luot_kham`

   __________ (từ 2 đến 200)

**19. Ngày lượt khám đầu tiên tại Khoa Khám bệnh năm 2026** `ngay_kham_dau`

   ___ / ___ / ______ (ngày/tháng/năm)

**20. Ngày lượt khám cuối cùng tại Khoa Khám bệnh năm 2026** `ngay_kham_cuoi`

   ___ / ___ / ______ (ngày/tháng/năm)

**21. Nhóm phòng khám theo dõi chính** `phong_kham_chinh`

   ☐ Nội tiết   ☐ Nội chung (nội tổng hợp)   ☐ Khác

   *Ghi chú: Nhóm phòng (nội tiết; nội chung, tức nội tổng hợp; khác) có nhiều lượt khám nhất năm 2026; bằng nhau thì lấy nhóm phòng của lượt khám cuối. Mỗi mã phòng khám trên eHospital quy về đúng một nhóm theo bảng ánh xạ mã phòng khám ở sổ khung mẫu (Phụ lục E của đề cương)*


**22. Mã giả danh bác sĩ phụ trách chính** `ma_bs_chinh`

   BS-______

   *Ghi chú: Bác sĩ có nhiều lượt khám nhất năm 2026; bằng nhau thì bác sĩ của lượt khám cuối. Ghi mã giả danh dạng BS-01, BS-02… theo bảng nối mã giữ riêng tại đơn vị (KHÔNG ghi họ tên hay mã nhân viên); dùng cho sai số chuẩn theo cụm bác sĩ ở MT3*

## C. Đái tháo đường và bệnh kèm (tra mã ICD-10 ở MỌI lượt khám năm 2026)

**23. Năm được chẩn đoán đái tháo đường (theo bệnh án)** `nam_chan_doan_dtd`

   __________ (từ 1950 đến 2026)

   *Ghi chú: Hồ sơ không ghi ⇒ mã thiếu KGHS*

**24. Tăng huyết áp: có mã I10–I15 ở ít nhất một lượt khám năm 2026** `tha`

   ☐ Có   ☐ Không

**25. Bệnh tim mạch do xơ vữa: có mã I20–I25, I63–I66, G45, I70, I73.9, Z95.1 hoặc Z95.5 ở ít nhất một lượt khám năm 2026** `ascvd`

   ☐ Có   ☐ Không

**26. Suy tim: có mã I50, I11.0, I13.0 hoặc I13.2 ở ít nhất một lượt khám năm 2026** `suy_tim`

   ☐ Có   ☐ Không

**27. Có mã bệnh thận mạn hoặc biến chứng thận do ĐTĐ (N18, E11.2, N08.3) ở ít nhất một lượt khám năm 2026** `ma_btm_ghi_nhan`

   ☐ Có   ☐ Không

**28. Có mã thận khác (N19, I12, I13, R80) ở ít nhất một lượt khám năm 2026** `ma_than_mo_rong`

   ☐ Có   ☐ Không

**29. Cân nặng (kg) tại lượt khám gần nhất có ghi cả cân nặng và chiều cao** `can_nang`

   __________ (từ 25 đến 250)

   *Ghi chú: Hồ sơ không ghi ⇒ mã thiếu KGHS*

**30. Chiều cao (cm) tại cùng lượt khám đó** `chieu_cao`

   __________ (từ 120 đến 220)

   *Ghi chú: Hồ sơ không ghi ⇒ mã thiếu KGHS*

**31. BMI (kg/m², máy tự tính)** `bmi`

   *(máy tự tính theo từ điển — không điền tay)*

**32. Có kết quả HbA1c trong eHospital năm 2026** `co_hba1c`

   ☐ Có   ☐ Không

**33. HbA1c gần nhất năm 2026 (%)** `hba1c_gt` — *chỉ điền khi có HbA1c = Có*

   __________ (từ 3 đến 20)

   *Ghi chú: Kết quả báo theo mmol/mol thì đổi: % = mmol/mol × 0,0915 + 2,15*

**34. Ngày làm HbA1c gần nhất** `hba1c_ngay` — *chỉ điền khi có HbA1c = Có*

   ___ / ___ / ______ (ngày/tháng/năm)


## D. Xét nghiệm thận — chỉ kết quả có trong eHospital năm 2026 (kết quả ngoài viện ghi ở mục E)

**35. Số kết quả creatinin huyết thanh trong eHospital năm 2026** `so_lan_creat`

   __________ (từ 0 đến 100)

   *Ghi chú: Đếm theo bảng ánh xạ tên xét nghiệm đã duyệt; 0 = không có kết quả nào; phải bằng số dòng ghi ở câu 37*

**36. Đơn vị creatinin trên eHospital** `creat_don_vi` — *chỉ điền khi số kết quả creatinin ≥ 1*

   ☐ µmol/L   ☐ mg/dL

**37. Creatinin — MỌI kết quả năm 2026 trong eHospital (một dòng cho mỗi kết quả)** `creat_ngay` `creat_gt` — *chỉ điền khi số kết quả creatinin ≥ 1*

   | Lần | Ngày lấy mẫu `creat_ngay` | Giá trị `creat_gt` (từ 0.1 đến 2000) |
   |---|---|---|
   | 1 | ___ / ___ / 2026 | __________ |
   | 2 | ___ / ___ / 2026 | __________ |
   | 3 | ___ / ___ / 2026 | __________ |
   | 4 | ___ / ___ / 2026 | __________ |
   | 5 | ___ / ___ / 2026 | __________ |
   | 6 | ___ / ___ / 2026 | __________ |
   | 7 | ___ / ___ / 2026 | __________ |
   | 8 | ___ / ___ / 2026 | __________ |
   | 9 | ___ / ___ / 2026 | __________ |
   | 10 | ___ / ___ / 2026 | __________ |

   *Ghi chú: Ghi MỌI kết quả năm 2026, không chọn lọc; thứ tự ghi không quan trọng — máy xếp theo ngày. Số dòng đã ghi phải bằng câu 35. Hết dòng thì ghi tiếp vào tờ nối D1 cùng mẫu, đầu tờ nối ghi mã nghiên cứu (câu 1).*

**38. Số kết quả UACR (tỷ số albumin/creatinin niệu) trong eHospital năm 2026** `so_lan_uacr`

   __________ (từ 0 đến 60)

   *Ghi chú: CHỈ dạng tỷ số albumin/creatinin. Nồng độ microalbumin niệu đơn thuần và que nhúng ghi ở câu alb_khac; phải bằng số dòng ghi ở câu 40*

**39. Đơn vị UACR trên eHospital** `uacr_don_vi` — *chỉ điền khi số kết quả UACR ≥ 1*

   ☐ mg/g   ☐ mg/mmol

**40. UACR — MỌI kết quả dạng tỷ số năm 2026 trong eHospital (một dòng cho mỗi kết quả)** `uacr_ngay` `uacr_gt` — *chỉ điền khi số kết quả UACR ≥ 1*

   | Lần | Ngày lấy mẫu `uacr_ngay` | Giá trị `uacr_gt` (từ 0 đến 10000) |
   |---|---|---|
   | 1 | ___ / ___ / 2026 | __________ |
   | 2 | ___ / ___ / 2026 | __________ |
   | 3 | ___ / ___ / 2026 | __________ |
   | 4 | ___ / ___ / 2026 | __________ |
   | 5 | ___ / ___ / 2026 | __________ |
   | 6 | ___ / ___ / 2026 | __________ |

   *Ghi chú: Ghi MỌI kết quả dạng tỷ số albumin/creatinin năm 2026, không chọn lọc; thứ tự ghi không quan trọng — máy xếp theo ngày. Số dòng đã ghi phải bằng câu 38. Hết dòng thì ghi tiếp vào tờ nối D2 cùng mẫu, đầu tờ nối ghi mã nghiên cứu (câu 1).*

**41. Có xét nghiệm albumin hoặc protein niệu dạng KHÁC trong eHospital năm 2026 (nồng độ microalbumin niệu, que nhúng…)** `alb_khac`

   ☐ Có   ☐ Không

**42. Loại xét nghiệm albumin/protein niệu dạng khác** `alb_khac_loai` — *chỉ điền khi có albumin niệu dạng khác = Có*

   ☐ Nồng độ microalbumin niệu   ☐ Que nhúng protein niệu   ☐ Protein niệu 24 giờ hoặc tỷ số protein/creatinin   ☐ Khác  *(chọn nhiều)*

**43. Có ít nhất một kết quả dạng khác vượt giới hạn tham chiếu của phòng xét nghiệm** `alb_khac_bat_thuong` — *chỉ điền khi có albumin niệu dạng khác = Có*

   ☐ Có   ☐ Không


## E. Kết quả làm ngoài BVQY175 mà bệnh án có ghi (chỉ dùng cho phân tích độ nhạy)

**44. Bệnh án ghi kết quả creatinin làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả)** `creat_ngoai_vien`

   ☐ Có   ☐ Không

**45. Creatinin ngoài viện gần nhất: ngày** `creat_nv_ngay` — *chỉ điền khi có creatinin ngoài viện = Có*

   ___ / ___ / ______ (ngày/tháng/năm)

**46. Creatinin ngoài viện gần nhất: giá trị (cùng đơn vị với creat_don_vi)** `creat_nv_gt` — *chỉ điền khi có creatinin ngoài viện = Có*

   __________ (từ 0.1 đến 2000)

**47. Bệnh án ghi kết quả UACR làm NGOÀI BVQY175 năm 2026 (có ghi rõ ngày và kết quả)** `uacr_ngoai_vien`

   ☐ Có   ☐ Không

**48. UACR ngoài viện gần nhất: ngày** `uacr_nv_ngay` — *chỉ điền khi có UACR ngoài viện = Có*

   ___ / ___ / ______ (ngày/tháng/năm)

**49. UACR ngoài viện gần nhất: giá trị (cùng đơn vị với uacr_don_vi)** `uacr_nv_gt` — *chỉ điền khi có UACR ngoài viện = Có*

   __________ (từ 0 đến 10000)


## F. Thuốc — theo đơn eHospital tại lượt khám cuối cùng năm 2026 (kể cả viên phối hợp)

**50. Nhóm thuốc hạ glucose có trong đơn tại lượt khám cuối năm 2026** `thuoc_ha_glucose`

   ☐ Metformin   ☐ Sulfonylurea   ☐ Ức chế DPP-4   ☐ Ức chế SGLT2   ☐ Đồng vận thụ thể GLP-1   ☐ Thiazolidinedion   ☐ Ức chế alpha-glucosidase   ☐ Insulin   ☐ Nhóm khác   ☐ Không có thuốc hạ glucose  *(chọn nhiều)*

   *Ghi chú: Viên phối hợp đánh dấu mọi nhóm thành phần*

**51. Có ít nhất một đơn thuốc hạ glucose ở bất kỳ lượt khám nào năm 2026** `don_ha_glucose_nam`

   ☐ Có   ☐ Không

   *Ghi chú: Xem đơn của mọi lượt khám năm 2026, không chỉ lượt cuối; chỉ ghi có/không, không ghi nhóm thuốc*

**52. ACEi hoặc ARB có trong đơn tại lượt khám cuối năm 2026** `raasi`

   ☐ Không   ☐ ACEi   ☐ ARB   ☐ Cả ACEi và ARB

   *Ghi chú: Kể cả viên phối hợp (ví dụ perindopril/amlodipin)*

**53. Bệnh án ghi người bệnh đang dùng nhưng KHÔNG có trong đơn eHospital (thuốc kê hoặc mua ngoài)** `thuoc_ngoai_don`

   ☐ ACEi hoặc ARB   ☐ Ức chế SGLT2   ☐ Không có  *(chọn nhiều)*

**54. Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp ACEi/ARB** `ccd_raasi`

   ☐ Có   ☐ Không

**55. Lý do được ghi** `ccd_raasi_ly_do` — *chỉ điền khi có chống chỉ định ACEi/ARB = Có*

   ☐ Tăng kali máu   ☐ Phù mạch   ☐ Hạ huyết áp   ☐ Tăng creatinin hoặc tổn thương thận cấp   ☐ Có thai hoặc dự định có thai   ☐ Khác  *(chọn nhiều)*

**56. Hồ sơ ghi rõ chống chỉ định hoặc không dung nạp thuốc ức chế SGLT2** `ccd_sglt2i`

   ☐ Có   ☐ Không

**57. Lý do được ghi** `ccd_sglt2i_ly_do` — *chỉ điền khi có chống chỉ định SGLT2i = Có*

   ☐ Nhiễm toan ceton   ☐ Nhiễm khuẩn tiết niệu – sinh dục tái diễn   ☐ eGFR dưới ngưỡng dùng thuốc   ☐ Giảm thể tích hoặc hạ huyết áp   ☐ Khác  *(chọn nhiều)*


---

Người trích (vai): ☐ Chủ nhiệm   ☐ Người trích lại        Ngày trích: ___ / ___ / ______

*Mã thiếu: KGHS = hồ sơ không ghi; KDD = không đọc được hoặc mâu thuẫn. Không có kết quả xét nghiệm thì ghi số lượng = 0, không dùng mã thiếu.*
