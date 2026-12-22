# A6 — KẾ HOẠCH QUẢN LÝ DỮ LIỆU (DRAFT)
**Đề tài:** Đánh giá sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh C1a, Trung tâm Khám bệnh và Điều trị theo yêu cầu C1, Bệnh viện Quân y 175  
**Mã:** hai-long-benh-nhan-C1a-BVQY175 | **Ngày:** 2026-12-22 | **Thiết kế:** cross_sectional | **N dự kiến:** 1000 (cỡ mẫu kế hoạch, G3 confirmed_n; tối thiểu theo thống kê 630)  
**Trạng thái:** DRAFT — CHỜ BÁC SĨ ĐIỀN CÁC Ô CÒN TRỐNG VÀ XÁC NHẬN

> **BẢO MẬT:** KHÔNG đưa PII vào pipeline. Chỉ xử lý bản đã khử định danh trong môi trường cục bộ được đơn vị cho phép; dữ liệu không được gửi tới mô hình AI.
> Tham chiếu: ICH E6(R3) Data Governance; FDA Electronic Records 2024; CDISC CDASH; FAIR Principles (PMID: 26978244; DOI: 10.1038/sdata.2016.18).

> ℹ️ Chuyên khoa nhận diện từ chủ đề: **BỘ BIẾN RIÊNG của đề tài (_bo-bien-rieng.csv — không dùng bundle)** — CRF dưới đây đã chọn field lâm sàng/thuốc/kết cục phù hợp chuyên khoa này. Vẫn cần bác sĩ xác nhận từng biến khớp đúng với PICO/SAP thực tế, đặc biệt khi đề tài có yếu tố khác biệt.

---

## PHẦN 1 — CẤU TRÚC CRF (Case Report Form)

Thiết kế: **cross_sectional** | Chuyên khoa: **BỘ BIẾN RIÊNG của đề tài (_bo-bien-rieng.csv — không dùng bundle)** | Tổng biến CRF: **76 dòng** | N dự kiến: **1000 (cỡ mẫu kế hoạch, G3 confirmed_n; tối thiểu theo thống kê 630)**

### Nhóm: phieu_khao_sat (66 biến)

| Biến | Loại | Nhãn | Bắt buộc | Phạm vi |
|------|------|------|----------|---------|
| `record_id` | text | Mã số phiếu (mã nghiên cứu) | ✓ | — |
| `mode_tra_loi` | radio | Câu 1. Cách hoàn thành phiếu | ✓ | — |
| `tuoi` | text | Câu 2. Tuổi (năm) | ✓ | 18–120 |
| `gioitinh` | radio | Câu 3. Giới tính | ✓ | — |
| `trinhdohocvan` | dropdown | Câu 4. Trình độ học vấn |  | — |
| `nghenghiep` | dropdown | Câu 5. Nghề nghiệp |  | — |
| `nghenghiepkhac` | text | Câu 5. Nghề nghiệp — ghi rõ nếu chọn Khác |  | — |
| `tinhtranghonnhan` | radio | Câu 6. Tình trạng hôn nhân |  | — |
| `noicutru` | radio | Câu 7. Nơi cư trú | ✓ | — |
| `khoangcachnhabv` | radio | Câu 20. Khoảng cách nhà–viện |  | — |
| `thunhaphogd` | dropdown | Câu 8. Thu nhập hộ gia đình/tháng |  | — |
| `cobhyt` | radio | Câu 9. Có thẻ BHYT còn hiệu lực | ✓ | — |
| `lydokham` | dropdown | Câu 10. Lý do khám lần này | ✓ | — |
| `lydokhamkhac` | text | Câu 10. Lý do khám — ghi rõ nếu chọn Khác |  | — |
| `solankham12thang` | radio | Câu 19. Số lần khám tại khoa trong 12 tháng qua |  | — |
| `phuongtiendichuyen` | dropdown | Câu 21. Phương tiện di chuyển đến viện |  | — |
| `phuongtiendichuyenkhac` | text | Câu 21. Phương tiện di chuyển — ghi rõ nếu chọn Kh |  | — |
| `nguonthongtinbv` | dropdown | Câu 22. Nguồn thông tin biết đến viện |  | — |
| `nguonthongtinbvkhac` | text | Câu 22. Nguồn thông tin biết đến viện — ghi rõ nếu |  | — |
| `kyvong_thoigiancho` | text | Câu 11. Trước khi đến khám, Ông/Bà nghĩ mình sẽ ph |  | 0–600 |
| `xacnhan_kyvong` | radio | Câu 12. So với mong đợi trước khi đến, dịch vụ hôm |  | — |
| `lydo_chon_theoyeucau` | checkbox | Câu 13. Lý do chính chọn khám theo yêu cầu (chọn t |  | — |
| `lydo_chon_khac` | text | Câu 13. Lý do chọn khám theo yêu cầu — ghi rõ nếu  |  | — |
| `co_yeucau_bacsi` | radio | Câu 14. Có yêu cầu khám với một bác sĩ cụ thể khôn | ✓ | — |
| `duoc_dung_bacsi` | radio | Câu 15. Được khám đúng bác sĩ đã yêu cầu | ✓ | — |
| `kenh_datlich` | dropdown | Câu 16. Kênh đăng ký khám |  | — |
| `co_goikham` | radio | Câu 17. Sử dụng gói khám |  | — |
| `rieng_tu` | radio | Câu 18. Mức riêng tư khi trao đổi với bác sĩ |  | — |
| `suckhoe_tudanhgia` | radio | Câu 23. Tự đánh giá sức khỏe hiện tại | ✓ | — |
| `hoan_vi_chiphi` | radio | Câu 24. Hoãn/không làm dịch vụ được chỉ định vì ch |  | — |
| `co_hen_gio` | radio | Câu 25. Được hẹn trước một giờ khám cụ thể | ✓ | — |
| `uu_tien_kham` | radio | Câu 26. Được xếp diện ưu tiên về thứ tự khám khi l | ✓ | — |
| `a1` | radio | A1. Thời gian chờ đợi để làm thủ tục đăng ký khám |  | — |
| `a2` | radio | A2. Thời gian chờ đợi để được vào gặp bác sĩ khám |  | — |
| `a3` | radio | A3. Thời gian chờ đợi để thực hiện các dịch vụ cận |  | — |
| `a4` | radio | A4. Thời gian chờ đợi để nhận kết quả cận lâm sàng |  | — |
| `a5` | radio | A5. Sự dễ dàng và thuận tiện của thủ tục đăng ký k |  | — |
| `a6` | radio | A6. Sự rõ ràng và đầy đủ của việc được hướng dẫn v |  | — |
| `b1` | radio | B1. Sự sạch sẽ, vệ sinh của khu vực chờ khám |  | — |
| `b2` | radio | B2. Sự sạch sẽ, vệ sinh của phòng khám bác sĩ |  | — |
| `b3` | radio | B3. Sự sạch sẽ, vệ sinh của nhà vệ sinh dành cho n |  | — |
| `b4` | radio | B4. Sự đầy đủ và tiện nghi của ghế ngồi chờ |  | — |
| `b5` | radio | B5. Điều kiện không khí tại khu vực chờ |  | — |
| `b6` | radio | B6. Sự sẵn có của nước uống phục vụ người bệnh |  | — |
| `b7` | radio | B7. Sự rõ ràng, dễ thấy của biển báo, sơ đồ chỉ dẫ |  | — |
| `b8` | radio | B8. Cảm nhận về sự hiện đại, đầy đủ của trang thiế |  | — |
| `c1` | radio | C1. Thái độ ân cần, tôn trọng, lịch sự của bác sĩ |  | — |
| `c2` | radio | C2. Sự giải thích của bác sĩ về tình trạng bệnh |  | — |
| `c3` | radio | C3. Sự giải thích của bác sĩ về phương pháp điều t |  | — |
| `c4` | radio | C4. Thời gian bác sĩ dành để khám và tư vấn |  | — |
| `c5` | radio | C5. Sự tin tưởng vào năng lực chuyên môn của bác s |  | — |
| `c6` | radio | C6. Thái độ niềm nở, nhiệt tình, sẵn sàng giúp đỡ  |  | — |
| `c7` | radio | C7. Sự hướng dẫn rõ ràng, cụ thể về các thủ tục |  | — |
| `c8` | radio | C8. Sự cẩn thận, nhẹ nhàng và tôn trọng sự riêng t |  | — |
| `c9` | radio | C9. Thái độ lịch sự, thân thiện của nhân viên bảo  |  | — |
| `c10` | radio | C10. Sự sẵn sàng chỉ dẫn, giúp đỡ khi cần |  | — |
| `d1` | radio | D1. Sự công khai, rõ ràng về giá các dịch vụ y tế |  | — |
| `d2` | radio | D2. Sự giải thích về các khoản chi phí phải trả |  | — |
| `d3` | radio | D3. Sự hướng dẫn rõ ràng, đầy đủ về cách sử dụng t |  | — |
| `e1` | radio | E1. Mức độ đáp ứng nhu cầu khám chữa bệnh |  | — |
| `e2` | radio | E2. Sự tin tưởng vào kết quả chẩn đoán và điều trị |  | — |
| `f1` | radio | F1. Sự phù hợp của chi phí khám chữa bệnh so với c |  | — |
| `g1` | radio | G1. Nói chung, Ông/Bà hài lòng ở mức độ nào với tấ | ✓ | — |
| `g2` | radio | G2. Ý định quay lại khoa khám |  | — |
| `g3` | radio | G3. Ý định giới thiệu cho người thân/bạn bè |  | — |
| `ykiendonggop` | notes | Ý kiến đóng góp khác |  | — |

### Nhóm: lop_his (10 biến)

| Biến | Loại | Nhãn | Bắt buộc | Phạm vi |
|------|------|------|----------|---------|
| `thoigian_cho` | text | Thời gian chờ khám (phút) | ✓ | 0–1440 |
| `thoigian_cho_hieudung` | text | Thời gian chờ hiệu dụng (phút) |  | 0–1440 |
| `layso_truoc_giokham` | radio | Lấy số trước giờ khoa gọi người bệnh đầu tiên của  |  | — |
| `cho_qua_nghitrua` | radio | Thời gian chờ vắt qua giờ nghỉ trưa |  | — |
| `khunggio_kham` | radio | Khung giờ khám | ✓ | — |
| `ngay_trong_tuan` | radio | Ngày trong tuần khám | ✓ | — |
| `co_cls` | radio | Có làm cận lâm sàng |  | — |
| `so_quay_buoc` | text | Số bước/quầy phải qua |  | 0–30 |
| `ma_ban_kham` | text | Mã bàn khám/bác sĩ khám (đã giả danh) | ✓ | — |
| `trang_thai_ghep_his` | radio | Trạng thái ghép dữ liệu HIS | ✓ | — |

---

## PHẦN 1B — QUY TRÌNH THU THẬP, NHẬP LIỆU VÀ LƯU TRỮ (đã chốt — `_quy-trinh-du-lieu.csv`)

> Lấy nguyên văn quyết định đã chốt ở đề cương/G1/SOP; sửa quy trình thì sửa nguồn rồi sửa bảng, không sửa tay khối này.

- **Cách thu thập:** Phiếu tự điền khuyết danh, bỏ vào hòm phiếu kín; điều tra viên không thuộc Khoa C1a phát và thu phiếu ngay trong lượt khám _(nguồn: đề cương nộp 4.7 + Bảng 4.6; G1 data_collection_method)_
- **Ẩn danh / định danh:** Phiếu khảo sát không ghi họ tên, số điện thoại, địa chỉ, số thẻ BHYT hay số hồ sơ; phiếu đồng ý cất giữ riêng, không gắn với phiếu khảo sát _(nguồn: đề cương nộp 6.5; phiếu thông tin G2)_
- **Nhập liệu:** Nhập kép toàn bộ phiếu, người nhập không thuộc Khoa C1a, có luật kiểm tra khoảng giá trị và logic; phiếu đồng ý không nhập vào cơ sở dữ liệu phân tích _(nguồn: đề cương nộp 4.7 bước 11 + Bảng 4.6)_
- **Kiểm chứng chất lượng thu thập:** Mở hòm phiếu bằng tổ hai người (một điều tra viên ngoài khoa và một đại diện Phòng Kế hoạch tổng hợp hoặc Phòng QLCL), lập biên bản; kiểm tra ngẫu nhiên việc tuân thủ quy trình chọn mẫu, phát và thu phiếu _(nguồn: đề cương nộp 4.7 bước 10 + Bảng 4.6)_
- **Ghép dữ liệu từ nguồn khác:** Mốc thời gian chờ và số liệu tổng hợp người bỏ về do Phòng CNTT/QLCL trích xuất từ HIS/eHospital, ghép với phiếu qua mã bàn khám giả danh _(nguồn: đề cương nộp 4.6.3; G1 data_collection_method)_
- **Tệp số tổng hợp HIS (không định danh) cho G6:** `his_tong_hop/N_tang_HIS.csv` — cột `ngay_trong_tuan`, `khunggio_kham`, `N_h` (số lượt khám hoàn thành có giờ gọi vào buồng khám của từng ô ngày trong tuần × khung giờ trong các ngày thu thập; SAP §4); `his_tong_hop/bo_ve_HIS.csv` — một dòng, cột `luot_lay_so`, `luot_bo_ve`, `cho_trung_vi`, `cho_p25`, `cho_p75` (thời gian chờ của nhóm bỏ về trước khi vào buồng khám, phút; SAP §9). Phòng CNTT/QLCL lập từ HIS cho đúng kỳ thu thập và bàn giao cùng mốc thời gian chờ.
- **Bảng nối / đối chiếu mã:** Bảng đối chiếu do Phòng CNTT/QLCL giữ ít nhất 30 ngày kể từ ngày phát phiếu cuối cùng của mẫu chính; khi đã hết thời hạn này, đã hoàn tất đối chiếu, làm sạch số liệu và đã xử lý xong mọi yêu cầu nhận được thì hủy trong vòng 30 ngày, có biên bản hủy; chỉ dùng để ghép thời gian chờ và để thực hiện yêu cầu của người tham gia về dữ liệu của mình (rút, xem, chỉnh sửa, cung cấp bản sao) _(nguồn: đề cương nộp 2.6.4.3 bước 5; phiếu thông tin G2)_
- **Thời hạn lưu trữ:** Không ấn định số năm; lưu trong thời gian cần cho mục đích nghiên cứu (phân tích, công bố kết quả, kiểm tra xác minh kết quả đã công bố), rà soát khi công bố và mỗi năm một lần, hết mục đích thì hủy _(nguồn: quyết định chủ nhiệm 19/12/2026; Luật 91/2025/QH15 Điều 3 khoản 3; CIOMS 2016 Hướng dẫn 12; đề cương nộp 6.5; phiếu thông tin G2)_
- **Hủy dữ liệu:** Phiếu giấy hủy bằng máy hủy tài liệu, tệp điện tử xóa an toàn, có biên bản _(nguồn: đề cương nộp 6.5)_
- **Mã hoá câu hỏi mở:** Câu hỏi mở do hai người không thuộc Khoa C1a mã hóa độc lập; bất đồng do người thứ ba ngoài khoa phân xử; chủ nhiệm không tham gia _(nguồn: đề cương nộp 4.7 bước 11 + Bảng 4.6)_
- **Khác:** Rút dữ liệu theo yêu cầu: khi bảng đối chiếu chưa hủy, người tham gia gửi yêu cầu tới Phòng CNTT/QLCL; phòng chỉ chuyển mã nghiên cứu cho người giữ dữ liệu độc lập để xóa khỏi cơ sở dữ liệu, nhật ký, bản sao lưu và tệp HIS đã nhận; giám sát chất lượng cùng xác nhận mã và hủy phiếu giấy; có biên bản; tổng số phiếu rút ghi ở _so-rut-du-lieu.csv _(nguồn: đề cương nộp 2.6.4.3 bước 6; phiếu thông tin G2 mục 6; quyết định chủ nhiệm 22/12/2026)_
- **Khác:** Xem, chỉnh sửa, cung cấp bản sao theo yêu cầu: khi bảng đối chiếu chưa hủy, gửi tới Phòng CNTT/QLCL như yêu cầu rút; nội dung cần sửa do người yêu cầu ghi lên tờ không tên và tự dán kín; người giữ dữ liệu độc lập thực hiện theo mã nghiên cứu, có nhật ký, giám sát chất lượng cùng xác nhận mã và trường được sửa; phản hồi 02 ngày làm việc, thực hiện trong 10 ngày, gia hạn một lần không quá 10 ngày và báo lý do _(nguồn: đề cương nộp 2.6.4.3 bước 7; phiếu thông tin G2 mục 6; quyết định chủ nhiệm 22/12/2026)_
- **Khác:** Hồ sơ đánh giá tác động xử lý dữ liệu cá nhân: chủ nhiệm (bên kiểm soát dữ liệu) lập cùng pháp chế Bệnh viện, gửi 01 bản chính cho cơ quan chuyên trách trong 60 ngày kể từ ngày đầu tiên xử lý dữ liệu; pháp chế xác định Bệnh viện là bên kiểm soát thì bổ sung vào hồ sơ của Bệnh viện; không phải lập thì ghi căn cứ bằng văn bản _(nguồn: Luật 91/2025/QH15 Điều 21 khoản 1, 2, 5, 6; đề cương nộp Phụ lục F; quyết định chủ nhiệm 22/12/2026)_
- **Khác:** Không tái nhận dạng: nhóm nghiên cứu và người giữ dữ liệu độc lập không tìm cách tái nhận dạng người tham gia hay nhân viên y tế, kể cả bằng đối chiếu HIS hay lịch phân công _(nguồn: Luật 91/2025/QH15 Điều 14 khoản 6 điểm b; đề cương nộp Phụ lục F; quyết định chủ nhiệm 22/12/2026)_
- **Tệp số phiếu rút (không định danh) cho sơ đồ luồng G6:** `_so-rut-du-lieu.csv` — cột `chi_so`, `gia_tri`; một dòng `so_phieu_rut`, ghi 0 khi không ai rút. Người giữ dữ liệu độc lập ghi ngay trước khi khoá cơ sở dữ liệu, sau khi Phòng CNTT/QLCL đã huỷ bảng đối chiếu (SOP nhập kép mục 13).

---

## PHẦN 2 — REDCAP DATA DICTIONARY

File CSV: `G5_REDCap_dictionary_hai-long-benh-nhan-C1a-BVQY175.csv` (**76 dòng**)
Biến số (numeric): 5
Biến ngày: 0
Biến bắt buộc: 18

Tóm tắt 10 biến đầu:
| Variable | Form | Type | Label | Bắt buộc |
|----------|------|------|-------|----------|
| `record_id` | phieu_khao_sat | text | Mã số phiếu (mã nghiên cứu) | ✓ |
| `mode_tra_loi` | phieu_khao_sat | radio | Câu 1. Cách hoàn thành phiếu | ✓ |
| `tuoi` | phieu_khao_sat | text | Câu 2. Tuổi (năm) | ✓ |
| `gioitinh` | phieu_khao_sat | radio | Câu 3. Giới tính | ✓ |
| `trinhdohocvan` | phieu_khao_sat | dropdown | Câu 4. Trình độ học vấn |  |
| `nghenghiep` | phieu_khao_sat | dropdown | Câu 5. Nghề nghiệp |  |
| `nghenghiepkhac` | phieu_khao_sat | text | Câu 5. Nghề nghiệp — ghi rõ nếu chọn Khác |  |
| `tinhtranghonnhan` | phieu_khao_sat | radio | Câu 6. Tình trạng hôn nhân |  |
| `noicutru` | phieu_khao_sat | radio | Câu 7. Nơi cư trú | ✓ |
| `khoangcachnhabv` | phieu_khao_sat | radio | Câu 20. Khoảng cách nhà–viện |  |
| ... | ... | ... | ... | ... |
| *(+66 dòng — xem file CSV)* | | | | |

---

## PHẦN 3 — LUẬT KIỂM TRA DỮ LIỆU (Validation Rules)

Dựng từ CHÍNH từ điển REDCap của đề tài — đúng các ràng buộc công cụ làm sạch áp khi khoá dữ liệu.

| Biến | Loại | Phạm vi | Quy tắc | Hành động |
|------|------|---------|---------|-----------|
| `record_id` | text | — | Mã số phiếu (mã nghiên cứu); bắt buộc | query nếu trống; Báo lỗi trùng ID — hệ nhập liệu tự phát hiện |
| `mode_tra_loi` | radio | mã 1, 2, 3 | Câu 1. Cách hoàn thành phiếu; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `tuoi` | integer | 18–120 | Câu 2. Tuổi (năm); bắt buộc | query nếu ngoài phạm vi; query nếu trống |
| `gioitinh` | radio | mã 1, 2 | Câu 3. Giới tính; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `trinhdohocvan` | dropdown | mã 1, 2, 3, 4, 5, 6, 7 | Câu 4. Trình độ học vấn | query nếu mã ngoài danh sách |
| `nghenghiep` | dropdown | mã 1, 2, 3, 4, 5, 6, 7, 8, 9 | Câu 5. Nghề nghiệp | query nếu mã ngoài danh sách |
| `tinhtranghonnhan` | radio | mã 1, 2, 3, 4 | Câu 6. Tình trạng hôn nhân | query nếu mã ngoài danh sách |
| `noicutru` | radio | mã 1, 2 | Câu 7. Nơi cư trú; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `khoangcachnhabv` | radio | mã 1, 2, 3 | Câu 20. Khoảng cách nhà–viện | query nếu mã ngoài danh sách |
| `thunhaphogd` | dropdown | mã 1, 2, 3, 4 | Câu 8. Thu nhập hộ gia đình/tháng | query nếu mã ngoài danh sách |
| `cobhyt` | radio | mã 1, 2 | Câu 9. Có thẻ BHYT còn hiệu lực; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `lydokham` | dropdown | mã 1, 2, 3, 4, 5 | Câu 10. Lý do khám lần này; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `solankham12thang` | radio | mã 1, 2, 3 | Câu 19. Số lần khám tại khoa trong 12 tháng qua | query nếu mã ngoài danh sách |
| `phuongtiendichuyen` | dropdown | mã 1, 2, 3, 4, 5, 6 | Câu 21. Phương tiện di chuyển đến viện | query nếu mã ngoài danh sách |
| `nguonthongtinbv` | dropdown | mã 1, 2, 3, 4, 5, 6 | Câu 22. Nguồn thông tin biết đến viện | query nếu mã ngoài danh sách |
| `kyvong_thoigiancho` | integer | 0–600 | Câu 11. Trước khi đến khám, Ông/Bà nghĩ mình sẽ phải chờ khoảng bao lâu (phút)? | query nếu ngoài phạm vi |
| `xacnhan_kyvong` | radio | mã 1, 2, 3, 4, 5 | Câu 12. So với mong đợi trước khi đến, dịch vụ hôm nay như thế nào? | query nếu mã ngoài danh sách |
| `lydo_chon_theoyeucau` | checkbox | 0/1 mỗi cột `lydo_chon_theoyeucau___<mã>` (mã 1, 2, 3, 4, 5, 6, 7, 8) | Câu 13. Lý do chính chọn khám theo yêu cầu (chọn tối đa 2) | query nếu khác 0/1 |
| `co_yeucau_bacsi` | radio | mã 1, 2 | Câu 14. Có yêu cầu khám với một bác sĩ cụ thể không?; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `duoc_dung_bacsi` | radio | mã 1, 2, 7 | Câu 15. Được khám đúng bác sĩ đã yêu cầu; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `kenh_datlich` | dropdown | mã 1, 2, 3, 4, 8 | Câu 16. Kênh đăng ký khám | query nếu mã ngoài danh sách |
| `co_goikham` | radio | mã 1, 2, 8 | Câu 17. Sử dụng gói khám | query nếu mã ngoài danh sách |
| `rieng_tu` | radio | mã 1, 2, 3, 4, 5 | Câu 18. Mức riêng tư khi trao đổi với bác sĩ | query nếu mã ngoài danh sách |
| `suckhoe_tudanhgia` | radio | mã 1, 2, 3, 4, 5 | Câu 23. Tự đánh giá sức khỏe hiện tại; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `hoan_vi_chiphi` | radio | mã 1, 2, 8, 9 | Câu 24. Hoãn/không làm dịch vụ được chỉ định vì chi phí | query nếu mã ngoài danh sách |
| `co_hen_gio` | radio | mã 1, 2 | Câu 25. Được hẹn trước một giờ khám cụ thể; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `uu_tien_kham` | radio | mã 1, 2 | Câu 26. Được xếp diện ưu tiên về thứ tự khám khi lấy số, đăng ký; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `a1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | A1. Thời gian chờ đợi để làm thủ tục đăng ký khám | query nếu mã ngoài danh sách |
| `a2` | radio | mã 1, 2, 3, 4, 5, 8, 9 | A2. Thời gian chờ đợi để được vào gặp bác sĩ khám | query nếu mã ngoài danh sách |
| `a3` | radio | mã 1, 2, 3, 4, 5, 7, 8, 9 | A3. Thời gian chờ đợi để thực hiện các dịch vụ cận lâm sàng | query nếu mã ngoài danh sách |
| `a4` | radio | mã 1, 2, 3, 4, 5, 7, 8, 9 | A4. Thời gian chờ đợi để nhận kết quả cận lâm sàng | query nếu mã ngoài danh sách |
| `a5` | radio | mã 1, 2, 3, 4, 5, 8, 9 | A5. Sự dễ dàng và thuận tiện của thủ tục đăng ký khám bệnh | query nếu mã ngoài danh sách |
| `a6` | radio | mã 1, 2, 3, 4, 5, 8, 9 | A6. Sự rõ ràng và đầy đủ của việc được hướng dẫn về quy trình khám bệnh | query nếu mã ngoài danh sách |
| `b1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B1. Sự sạch sẽ, vệ sinh của khu vực chờ khám | query nếu mã ngoài danh sách |
| `b2` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B2. Sự sạch sẽ, vệ sinh của phòng khám bác sĩ | query nếu mã ngoài danh sách |
| `b3` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B3. Sự sạch sẽ, vệ sinh của nhà vệ sinh dành cho người bệnh | query nếu mã ngoài danh sách |
| `b4` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B4. Sự đầy đủ và tiện nghi của ghế ngồi chờ | query nếu mã ngoài danh sách |
| `b5` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B5. Điều kiện không khí tại khu vực chờ | query nếu mã ngoài danh sách |
| `b6` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B6. Sự sẵn có của nước uống phục vụ người bệnh | query nếu mã ngoài danh sách |
| `b7` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B7. Sự rõ ràng, dễ thấy của biển báo, sơ đồ chỉ dẫn trong khoa | query nếu mã ngoài danh sách |
| `b8` | radio | mã 1, 2, 3, 4, 5, 8, 9 | B8. Cảm nhận về sự hiện đại, đầy đủ của trang thiết bị y tế được sử dụng | query nếu mã ngoài danh sách |
| `c1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C1. Thái độ ân cần, tôn trọng, lịch sự của bác sĩ | query nếu mã ngoài danh sách |
| `c2` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C2. Sự giải thích của bác sĩ về tình trạng bệnh | query nếu mã ngoài danh sách |
| `c3` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C3. Sự giải thích của bác sĩ về phương pháp điều trị/xét nghiệm | query nếu mã ngoài danh sách |
| `c4` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C4. Thời gian bác sĩ dành để khám và tư vấn | query nếu mã ngoài danh sách |
| `c5` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C5. Sự tin tưởng vào năng lực chuyên môn của bác sĩ | query nếu mã ngoài danh sách |
| `c6` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C6. Thái độ niềm nở, nhiệt tình, sẵn sàng giúp đỡ của điều dưỡng/kỹ thuật viên/NVYT khác | query nếu mã ngoài danh sách |
| `c7` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C7. Sự hướng dẫn rõ ràng, cụ thể về các thủ tục | query nếu mã ngoài danh sách |
| `c8` | radio | mã 1, 2, 3, 4, 5, 7, 8, 9 | C8. Sự cẩn thận, nhẹ nhàng và tôn trọng sự riêng tư của nhân viên khi thực hiện thủ thuật/y lệnh (nếu có) | query nếu mã ngoài danh sách |
| `c9` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C9. Thái độ lịch sự, thân thiện của nhân viên bảo vệ/hướng dẫn/tiếp đón | query nếu mã ngoài danh sách |
| `c10` | radio | mã 1, 2, 3, 4, 5, 8, 9 | C10. Sự sẵn sàng chỉ dẫn, giúp đỡ khi cần | query nếu mã ngoài danh sách |
| `d1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | D1. Sự công khai, rõ ràng về giá các dịch vụ y tế | query nếu mã ngoài danh sách |
| `d2` | radio | mã 1, 2, 3, 4, 5, 7, 8, 9 | D2. Sự giải thích về các khoản chi phí phải trả | query nếu mã ngoài danh sách |
| `d3` | radio | mã 1, 2, 3, 4, 5, 7, 8, 9 | D3. Sự hướng dẫn rõ ràng, đầy đủ về cách sử dụng thuốc | query nếu mã ngoài danh sách |
| `e1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | E1. Mức độ đáp ứng nhu cầu khám chữa bệnh | query nếu mã ngoài danh sách |
| `e2` | radio | mã 1, 2, 3, 4, 5, 8, 9 | E2. Sự tin tưởng vào kết quả chẩn đoán và điều trị tại khoa | query nếu mã ngoài danh sách |
| `f1` | radio | mã 1, 2, 3, 4, 5, 8, 9 | F1. Sự phù hợp của chi phí khám chữa bệnh so với chất lượng dịch vụ nhận được | query nếu mã ngoài danh sách |
| `g1` | radio | mã 1, 2, 3, 4, 5 | G1. Nói chung, Ông/Bà hài lòng ở mức độ nào với tất cả các dịch vụ đã nhận được tại Khoa Khám bệnh trong lần khám này?; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |
| `g2` | radio | mã 1, 2, 3, 4, 5 | G2. Ý định quay lại khoa khám | query nếu mã ngoài danh sách |
| `g3` | radio | mã 1, 2, 3, 4, 5 | G3. Ý định giới thiệu cho người thân/bạn bè | query nếu mã ngoài danh sách |
| `thoigian_cho` | number | 0–1440 | Thời gian chờ khám (phút); bắt buộc (khi được hiện); chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu ngoài phạm vi; query nếu trống |
| `thoigian_cho_hieudung` | number | 0–1440 | Thời gian chờ hiệu dụng (phút); chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu ngoài phạm vi |
| `layso_truoc_giokham` | radio | mã 1, 0 | Lấy số trước giờ khoa gọi người bệnh đầu tiên của buổi; chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu mã ngoài danh sách |
| `cho_qua_nghitrua` | radio | mã 1, 0 | Thời gian chờ vắt qua giờ nghỉ trưa; chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu mã ngoài danh sách |
| `khunggio_kham` | radio | mã 1, 2, 3, 4 | Khung giờ khám; bắt buộc (khi được hiện); chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu mã ngoài danh sách; query nếu trống |
| `ngay_trong_tuan` | radio | mã 1, 2, 3, 4, 5, 6, 7 | Ngày trong tuần khám; bắt buộc (khi được hiện); chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu mã ngoài danh sách; query nếu trống |
| `co_cls` | radio | mã 1, 0 | Có làm cận lâm sàng; chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu mã ngoài danh sách |
| `so_quay_buoc` | integer | 0–30 | Số bước/quầy phải qua; chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu ngoài phạm vi |
| `ma_ban_kham` | text | — | Mã bàn khám/bác sĩ khám (đã giả danh); bắt buộc (khi được hiện); chỉ hiện khi [trang_thai_ghep_his] = '1' | query nếu trống |
| `trang_thai_ghep_his` | radio | mã 1, 2 | Trạng thái ghép dữ liệu HIS; bắt buộc | query nếu mã ngoài danh sách; query nếu trống |

6 biến văn bản tự do không có ràng buộc phạm vi/mã — kiểm PII ở bước khử định danh.

---

## PHẦN 4 — SƠ ĐỒ THAM GIA NGHIÊN CỨU (STROBE/CONSORT Flowchart)

```
┌─────────────────────────────────────────────────────────────────┐
│        BIỂU ĐỒ THAM GIA NGHIÊN CỨU (STROBE Flowchart)         │
│                      Đề tài: hai-long-benh-nhan-C1a-BVQY175     │
└─────────────────────────────────────────────────────────────────┘

  ┌──────────────────────────────────────────┐
  │  Đánh giá đủ tiêu chuẩn (Assessed):     │
  │  N = [CẦN — BÁC SĨ ĐIỀN từ sổ bệnh]   │
  └────────────────┬─────────────────────────┘
                   │
        ┌──────────▼──────────────────┐
        │  Loại trừ (Excluded):        │
        │  N = [CẦN]                   │
        │  • 4 tiêu chuẩn loại trừ đã chốt ở G1
        │    (xem Chú thích 1 dưới sơ đồ)
        │  • Ghi N theo từng tiêu chuẩn khi có dữ liệu thật
        └─────────────────────────────┘
                   │
  ┌────────────────▼─────────────────────────┐
  │  TUYỂN VÀO (Enrolled):                   │
  │  N = 1000 (cỡ mẫu kế hoạch, tối thiểu theo thống kê 630)│
  └────────────────┬─────────────────────────┘
                   │
  ┌────────────────▼─────────────────────────┐
  │  MẪU NGHIÊN CỨU (một thời điểm):         │
  │  Phơi nhiễm/biến giải thích và kết cục   │
  │  đo cùng lúc — xem Chú thích 2.          │
  │  N = [CẦN]                               │
  └────────────────┬─────────────────────────┘
                   │
  ┌────────────────▼─────────────────────────┐
  │  PHÂN TÍCH (Analysed):                   │
  │  N = 1000 → [CẦN điều chỉnh thực tế]│
  │  Phân tích chính: N = [CẦN — sau loại trừ] (cần tối thiểu 535 theo G3)│
  └──────────────────────────────────────────┘

  Ghi chú: Điền N=[CẦN] SAU khi thu thập dữ liệu thật.
  Tham chiếu: STROBE 2007 (PMID: 18064739). Cần bác sĩ kiểm chứng.

  Chú thích 1 — Tiêu chuẩn loại trừ đã chốt ở G1:
    1. Từ chối tham gia
    2. Không đủ năng lực trả lời (cấp cứu, suy giảm nhận thức, rào cản ngôn ngữ không khắc phục được)
    3. Nhân viên y tế của chính khoa/bệnh viện đi khám (nguy cơ xung đột/thiên lệch đánh giá)
    4. Đã tham gia nghiên cứu trước đó (kể cả phỏng vấn nhận thức hoặc khảo sát thử ở pha phát triển bộ câu hỏi; chống trùng — mục 4.3.2 đề cương)

  Chú thích 2 — Phơi nhiễm / biến giải thích đã chốt ở G1: Không can thiệp. Phơi nhiễm trung tâm của MT2: thời gian chờ khám theo mốc HIS/eHospital, báo hiệu ứng theo mỗi 15 phút chờ thêm; kiểm phi tuyến bằng restricted cubic spline 3 nút (mục 4.6.3, 4.10)

```

---

## PHẦN 5 — SCRIPTS TỰ ĐỘNG (Sinh từ CRF Dictionary)

**Thư mục:** `exports/hai-long-benh-nhan-C1a-BVQY175/scripts/`

| Script | Mô tả | Đầu vào | Đầu ra |
|--------|-------|---------|--------|
| `data_cleaning.py` | Làm sạch REDCap export; ép kiểu; kiểm range | `data/raw/redcap_export.csv` | `data/processed/df_clean.csv` |
| `data_quality_report.py` | Báo cáo N, % complete, vi phạm, trùng ID | `data/processed/df_clean.csv` | `data_quality_report.txt` |

Chạy theo thứ tự:
```bash
cd exports/hai-long-benh-nhan-C1a-BVQY175/
python scripts/data_cleaning.py --input data/raw/redcap_export.csv
python scripts/data_quality_report.py --input data/processed/df_clean.csv
```

---

## PHẦN 6 — QUẢN TRỊ DỮ LIỆU THIẾU VÀ SAI LỆCH

- G5 chỉ lập hồ sơ mức độ/mẫu hình thiếu và mở query; **không tự nội suy**.
- Phương pháp complete-case, multiple imputation hoặc phân tích nhạy cảm phải được định trước ở SAP G4 theo cơ chế thiếu và estimand.
- Mọi loại trừ người tham gia/điểm dữ liệu và protocol deviation phải có lý do, người xác nhận, thời điểm và audit trail.
- [CẦN ĐỐI CHIẾU] Ngưỡng cảnh báo thiếu cho từng biến trọng yếu theo protocol/SAP.

---

## PHẦN 7 — CẤU TRÚC GÓI TÁI LẶP

```
exports/hai-long-benh-nhan-C1a-BVQY175/
├── data/             # KHÔNG commit — chứa dữ liệu thật
│   ├── raw/          # dữ liệu thô từ REDCap export
│   └── processed/    # df_clean.csv + data_quality_report.txt
├── scripts/          # Python scripts tự động — có thể commit
│   ├── data_cleaning.py        # làm sạch REDCap export
│   └── data_quality_report.py  # báo cáo chất lượng
├── output/           # bảng kết quả, hình (generate — không commit binary)
├── docs/             # SAP, đề cương, các artifact G0-G4
│   ├── G4_A5_SAP_FINAL_hai-long-benh-nhan-C1a-BVQY175.md
│   └── G2_A3_ETHICS_PACKAGE_hai-long-benh-nhan-C1a-BVQY175.md
└── README.md         # Hướng dẫn tái lặp đầy đủ
```

**`.gitignore` bắt buộc:**
```
data/raw/
data/processed/
*.csv
*.xlsx
.env
```

---

## PHẦN 7B — VÒNG ĐỜI, BẢO MẬT VÀ AUDIT TRAIL

- **Provenance:** bản raw đã khử định danh được copy chỉ đọc, gắn SHA-256; mọi bản clean phải truy ngược được về raw và đúng phiên bản dictionary.
- **Audit trail/correction:** lưu giá trị ban đầu, thay đổi, lý do, thời điểm và vai trò thực hiện; không sửa/xóa giá trị lâm sàng chỉ vì nằm ngoài khoảng.
- **Khử định danh:** tách bảng ánh xạ khỏi dataset phân tích; không đưa họ tên, ngày sinh đầy đủ, số hồ sơ, điện thoại, địa chỉ hoặc mã định danh trực tiếp vào G5.
- **Phân quyền:** least privilege theo vai trò; rà quyền định kỳ; người phân tích chỉ nhận dataset đã khóa và không nhận bảng ánh xạ.
- **Sao lưu:** backup mã hóa theo quy định đơn vị và phải có bằng chứng thử phục hồi.
- **Lưu trữ/hủy (đã chốt — `_quy-trinh-du-lieu.csv`):** Không ấn định số năm; lưu trong thời gian cần cho mục đích nghiên cứu (phân tích, công bố kết quả, kiểm tra xác minh kết quả đã công bố), rà soát khi công bố và mỗi năm một lần, hết mục đích thì hủy; Phiếu giấy hủy bằng máy hủy tài liệu, tệp điện tử xóa an toàn, có biên bản.
- **Sự cố:** ghi nhận vi phạm bảo mật, đánh giá ảnh hưởng và báo bên có thẩm quyền.

Tham chiếu: ICH E6(R3) §4.2–4.3; FDA Electronic Systems/Records/Signatures 2024.

---

## PHẦN 7C — CHIA SẺ DỮ LIỆU VÀ METADATA

- Xác định dữ liệu/metadata/code được chia sẻ, thời điểm, repository, thời hạn bảo tồn và người giám sát theo DMP/IRB/consent.
- Dữ liệu người tham gia chỉ chia sẻ khi quyền riêng tư, phạm vi đồng thuận và kiểm soát truy cập phù hợp; ghi rõ lý do đạo đức/pháp lý/kỹ thuật nếu hạn chế.
- Kèm protocol, data dictionary, README, mã phân tích và điều kiện tái sử dụng để hỗ trợ FAIR, nhưng FAIR không đồng nghĩa dữ liệu nhạy cảm phải mở công khai.

---

## PHẦN 8 — CHECKLIST KHÓA CƠ SỞ DỮ LIỆU

Thực hiện TRƯỚC khi chạy phân tích chính (G6):
- [ ] Tất cả data queries đã được giải quyết (trả lời đủ)
- [ ] Mức thiếu và protocol deviation đã đối chiếu theo SAP, không dùng ngưỡng chung tùy tiện
- [ ] Audit trail REDCap đầy đủ (không có chỉnh sửa không có lý do)
- [ ] Backup database kiểm tra thành công (restore test OK)
- [ ] Dual-entry hoặc 10% spot-check xác nhận
- [ ] Script `data_quality_report.py` chạy PASS (không có lỗi đỏ)
- [ ] Ngày khóa DB: [CẦN BÁC SĨ ĐIỀN]
- [ ] Người khóa DB (chữ ký): [CẦN]
- [ ] Người chứng kiến (chữ ký): [CẦN]

---

## PHẦN 9 — TIÊU CHÍ QUA CỔNG G5

- [ ] **[CẦN BÁC SĨ]** Điền tất cả ô còn trống trong CRF (biến phơi nhiễm/kết cục cụ thể)
- [ ] **[CẦN BÁC SĨ]** Nhập liệu theo đúng từ điển G5: import vào REDCap cơ sở, hoặc (chưa có REDCap) hệ nhập liệu cục bộ `tools/nhap_lieu_cuc_bo.py` / Excel-SPSS `tools/nhap_lieu_excel.py`
- [ ] **[CẦN BÁC SĨ + ĐỘI NC]** Thu thập dữ liệu thật (chỉ sau G2 = LOCKED)
- [ ] **[CẦN BÁC SĨ]** Spot-check 10% phiếu CRF
- [ ] **[CẦN BÁC SĨ]** Chạy `data_cleaning.py` + `data_quality_report.py` → PASS
- [ ] **[CẦN BÁC SĨ]** Ký biên bản khóa DB

---

*Cần bác sĩ kiểm chứng. KHÔNG đưa PII vào hệ thống.*
*Chỉ chạy pipeline dữ liệu thật khử định danh trong môi trường cục bộ được đơn vị cho phép.*