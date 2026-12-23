# Bộ biến số đề tài (G3-T2) · ZZCANARY-CAT-NGANG-MO-TA

<!-- TRANG-THAI:BAT-DAU -->
> **[CẦN PI DUYỆT]** Máy soạn ngày 2026-12-23 từ bộ biến máy của đề tài (`_bo-bien-rieng.csv`, `_bien-phai-sinh.csv`, `_ma-tran-muc-tieu-bien.csv`, `_ma-thieu-theo-bien.csv`). Khi PI đã duyệt, bảng này là NGUỒN NGƯỜI DUYỆT: từ điển nhập liệu G5, mẫu nhập Excel/SPSS và tệp SPSS/R phải khớp bảng này (G5-AUTO-11). Bản nháp CHƯA duyệt KHÔNG được tính là nguồn người duyệt, vì máy so với bảng do chính nó sinh ra là vòng tròn.
>
> **PI làm:** (1) đọc từng dòng — tên, nhãn, loại, giá trị hợp lệ, vai trò, mục tiêu, bắt buộc, điều kiện hiện; (2) sai ở đâu thì sửa thẳng trong tệp này, hoặc yêu cầu sửa bộ biến máy rồi soạn lại; (3) khi đồng ý, ghi vào `study_meta.json` → `gate_params.G3.bo_bien_so_duyet` = `{"reviewed_at": "<ISO-8601>", "dau_van_tay": "<dấu>"}`, dấu lấy từ lệnh `python3 tools/bang_bien_g3.py trang-thai --study ZZCANARY-CAT-NGANG-MO-TA` (tính trên nội dung HIỆN TẠI; sửa bảng sau khi ghi thì phải ghi lại). Agent KHÔNG ghi xác nhận này. Khung trạng thái này không tính vào dấu — PI có thể đổi dòng «[CẦN PI DUYỆT]» thành «ĐÃ DUYỆT <ngày>».
<!-- TRANG-THAI:KET-THUC -->

<!-- BANG-BIEN-G3: may-soan ngay=2026-12-23 dau_nguon=e9d5fbaff767db33 dau_soan=e43849df5c859e24 dau_khung=9097322b213d8c18 -->

## 1. Tóm tắt

- **9 trường nhập** trong 1 biểu mẫu: `phieu` (9).
- **0 biến phái sinh** tính ở bước phân tích (không nhập tay).
- **Ma trận mục tiêu → biến:** 5 dòng, 1 mục tiêu.
- Không có trường định danh: đúng.

## 2. Bảng bộ biến (trường nhập)

**Biểu mẫu `phieu`**

| Tên biến | Nhãn | Loại | Giá trị hợp lệ | Biểu mẫu | Vai trò (ma trận) | Mục tiêu | Câu hỏi | Bắt buộc | Hiện khi | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|
| `record_id` | Mã nghiên cứu | chữ tự do | chữ tự do | phieu | — | — | — | có | — | — |
| `ngay_kham` | Ngày khám khảo sát | ngày | ngày hợp lệ (YYYY-MM-DD) | phieu | — | — | — | có | — | — |
| `tuoi` | Tuổi (năm) | số nguyên | 18 – 110 | phieu | mo_ta | 1 | A1 | có | — | — |
| `gioi` | Giới | chọn một | 1, Nam; 2, Nữ | phieu | mo_ta | 1 | A2 | có | — | — |
| `so_thuoc` | Số thuốc hạ áp đang dùng | số nguyên | 0 – 10 | phieu | mo_ta | 1 | B1 | có | — | — |
| `ha_tt_tb` | Huyết áp tâm thu trung bình 2 lần đo (mmHg) | số nguyên | 60 – 260 | phieu | — | — | — | có | — | — |
| `kiem_soat_ha` | Đạt kiểm soát huyết áp (< 140/90 mmHg) | chọn một | 0, Không; 1, Có | phieu | ket_cuc_chinh | 1 | C1 | có | — | — |
| `kiem_soat_ha_130` | Đạt đích huyết áp tâm thu < 130 mmHg (máy tự tính) | tính tự động (calc) | công thức: if([ha_tt_tb] < 130, 1, 0) | phieu | dinh_nghia_thay_the | 1 | C2 | có | — | — |
| `thuoc_khac` | Thuốc khác đang dùng, ghi rõ | chữ tự do | chữ tự do | phieu | — | — | — | có | — | — |

## 3. Biến phái sinh (tính ở bước phân tích)

Không có (`_bien-phai-sinh.csv` vắng hoặc rỗng).

## 4. Ma trận mục tiêu → biến → câu hỏi → phân tích

| Mục tiêu | Khái niệm | Vai trò | Biến | Kiểu | Câu hỏi | Công cụ | Phân tích SAP |
|---|---|---|---|---|---|---|---|
| 1 | tỷ lệ kiểm soát huyết áp | ket_cuc_chinh | kiem_soat_ha | nhi_phan | C1 | đo huyết áp chuẩn hoá | SAP §4 tỷ lệ + KTC 95% |
| 1 | tỷ lệ kiểm soát huyết áp | dinh_nghia_thay_the | kiem_soat_ha_130 | nhi_phan | C2 | Đích huyết áp tâm thu < 130 mmHg theo hướng dẫn ACC/AHA 2017 (Whelton 2018, PMID 29133356) | SAP §9 định nghĩa thay thế |
| 1 | tuổi | mo_ta | tuoi | lien_tuc | A1 | phiếu | SAP §3 mô tả |
| 1 | giới | mo_ta | gioi | nhi_phan | A2 | phiếu | SAP §3 mô tả |
| 1 | số thuốc hạ áp | mo_ta | so_thuoc | dem | B1 | hồ sơ | SAP §3 mô tả |

## 5. Mã thiếu theo biến

Không khai (`_ma-thieu-theo-bien.csv` vắng) — ô trống là dữ liệu thiếu.

## 6. Điểm PI cần xem tay

- 3 trường chưa gắn mục tiêu nào trong ma trận (mô tả/sàng lọc?): `ngay_kham`, `ha_tt_tb`, `thuoc_khac`

Cần bác sĩ kiểm chứng.
