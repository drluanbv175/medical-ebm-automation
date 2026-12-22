# Bộ biến số C1a — quyết định của chủ nhiệm và việc còn chờ (cập nhật 18/10/2026, lượt 4)

> Lập theo các biên bản hội đồng G3: đánh giá chéo 17/10 (G3-T2 `G3-DG-20261017T190619-b8357b07`, G3-T3
> `G3-DG-20261017T190628-66a09087`), tranh biện `G3-TB-20261017T190638-43914aa7`, chấm lại 18/10 (QUA:
> `G3-DG-20261018T063835-44c67cf9`, `G3-DG-20261018T063841-8490f642`), biên bản xử lý việc sửa
> `G3-XL-20261018T074332-c8a38393` / `-da995f3b` và lượt 4 cùng ngày. Tài liệu hỗ trợ — không thay quyết định của chủ
> nhiệm, không mở/chặn cổng. Cần bác sĩ kiểm chứng.

## 1. Đã quyết

### 1a. Chủ nhiệm trả lời trong phiên làm việc 17/10/2026

| Trường | Quyết định | Hệ quả |
|---|---|---|
| `rieng_tu`, `g2`, `g3` | Chỉ neo hai đầu thang; mức 2–4 ghi số | Khớp Phụ lục C và Bảng E.1 đã nộp |
| `lydo_chon_theoyeucau` | Phương án (b): checkbox 8 cột nhị phân, `@MAXCHECKED=2` | Khớp Bảng E.1 «1–8 (tối đa 2 lựa chọn)» |
| 7 biến bắt buộc ngoài Likert | Giữ mã theo Bảng E.1; «bỏ trống» phân biệt với «chưa nhập» bằng Missing Data Codes cấp dự án | Bảng E.1 không đổi |
| `kyvong_thoigiancho` | Giữ mã 998 đúng Bảng E.1 | Không dùng `--missing-tokens 998` toàn cục |

### 1b. Theo uỷ quyền của chủ nhiệm 18/10/2026 («giải quyết các việc của bộ biến tốt nhất cho tôi»)

Mỗi lựa chọn dựa trên nguồn đã có trong đề cương nộp; không đổi Bảng E.1 hay gói nộp Hội đồng.

| Trường | Đã chọn | Căn cứ |
|---|---|---|
| `khunggio_kham` | Mốc HIS = thời điểm **lấy số** thứ tự khám; mỗi buổi chia đôi tại điểm giữa giờ làm việc. Giờ làm việc Khoa C1a (chủ nhiệm cung cấp 18/10/2026): sáng 05:00–11:30, chiều 13:00–16:30 ⇒ **1** = lấy số trước 08:15 (kể cả trước 05:00) · **2** = 08:15 đến trước 11:30 · **3** = 11:30 đến trước 14:45 (kể cả trong giờ nghỉ trưa — khám buổi chiều) · **4** = từ 14:45; CNTT áp CÙNG mốc cho phiếu lẫn Nₕ của tầng | Cùng mốc bắt đầu của thời gian chờ (4.6.3) và cùng dãy số thứ tự dùng để chọn người thứ kₕ (4.4.2); lấy số trong giờ nghỉ trưa được khám ở buổi chiều nên vào khung 3 |
| `NhomTuoi` | 1 = dưới 40 · 2 = 40–59 · 3 = từ 60 trở lên | Trùng nhóm tuổi ước lượng của Sổ chọn mẫu và từ chối ⇒ so sánh được người từ chối với người tham gia (4.4.2) |
| `g2`, `g3`, `xacnhan_kyvong` | Bỏ mã 8/9; chỉ 1–5 | Phiếu in (Phụ lục C) không có ô «không biết», Bảng E.1 ghi «1–5»; bỏ trống ⇒ Missing Data Code |
| Missing Data Codes cấp dự án | `BTR` = người bệnh bỏ trống · `KDD` = không đọc được/không hợp lệ · `998` chỉ cho `kyvong_thoigiancho` — máy đọc được ở `_ma-thieu-theo-bien.csv` | Quyết định 1a; nhập kép phiếu giấy (4.9 bước 11) |
| Trường HIS | Gắn `@NOMISSING` cho mọi trường `lop_his` | 998 phút có thể là giá trị THẬT của `thoigian_cho` |
| Trạng thái ghép HIS | Thêm `trang_thai_ghep_his` (1 ghép được · 2 không ghép được ⇒ mọi trường HIS để trống); Required? của trường HIS chỉ áp khi mã 1 (luật DQ08/DQ09) | Phiếu không bị loại chỉ vì không ghép được HIS (4.3.2); chỉ số «tỷ lệ không ghép được» (Bảng 5.6) |
| Ngày khám | KHÔNG giữ ngày khám trong CSDL nghiên cứu (đã gỡ `ngay_kham` thêm ở lượt 2). Khoá CSDL đối chiếu với Sổ chọn mẫu THEO TẦNG: số phiếu theo ngày trong tuần × khung giờ so với tổng `so_dong_y` của sổ; cần tra một ngày cụ thể ⇒ biên bản mở hòm, Sổ giao nhận phiếu và số phiếu ghép ghi trên phong bì bàn giao (sửa 22/12/2026: bảng đối chiếu chỉ dùng để ghép thời gian chờ và thực hiện yêu cầu của người tham gia về dữ liệu của mình — đề cương 2.6.4.3 bước 5) | G5-AUTO-02 chặn MỌI trường gắn `Identifier?=y`; SAP §4: tầng h = ngày trong tuần × khung giờ, Nₕ tính cho cả kỳ ⇒ phân tích và trọng số không cần ngày; tối thiểu hoá dữ liệu — ngày khảo sát vốn không gắn vào bản ghi người bệnh (Field Annotation `record_id`) |
| Quy tắc mã thiếu chung (mọi trường của phiếu) | Mã nội dung theo Bảng E.1. Phần 2 (30 câu Likert) bỏ trống ⇒ **9** như E.1, không dùng BTR (luật DQ06). Mọi trường khác bỏ trống ⇒ **BTR**; không đọc được/không hợp lệ ⇒ **KDD** (cả Phần 2). Codebook bổ sung 30/08 không còn là nguồn mã thiếu | Bảng E.1 (A1–F1: 9 = bỏ trống); tranh biện G3 chấp nhận P2 (codebook lạc hậu so với E.1); áp đều cho `rieng_tu`, `kenh_datlich`, `co_goikham`, `trinhdohocvan`, `nghenghiep`… |
| Field Note và Field Annotation | Field Note chỉ còn hướng dẫn NHẬP (hiện ngay dưới ô nhập); tài liệu nội bộ (nguồn, tên SPSS, vai trò phân tích, quyết định) ở Field Annotation (không hiện); bảng truy xuất nguồn gốc câu hỏi gộp cả hai | Hội đồng chấm lại 18/10 (G3-T3 RQ2); `pha_phat_trien_cong_cu` gộp Field Annotation (PR #166) |
| Ô chữ tự do (`ykiendonggop`, 5 trường «Khác — ghi rõ») | KHÔNG gắn `Identifier?=y`. Bản xuất phân tích định lượng chọn trường, không gồm 6 trường này; xuất riêng cho hai người mã hoá câu hỏi mở (4.9 bước 11) sau khi sàng thông tin định danh | Gắn cờ thì G5-AUTO-02 chặn; tuỳ chọn «Remove unvalidated Text fields» của REDCap bỏ luôn `ma_ban_kham` (trường chữ không kiểm định dạng) — biến cụm của phân tích |
| Luật kiểm dữ liệu chéo trường | `_luat-dq.csv` — 9 luật DQ01–DQ09 viết bằng logic REDCap (`chan` = giải quyết trước khoá CSDL · `truy_van` = truy vấn mềm); kiểm máy G3-T3 đối chiếu mọi tên biến | Đề cương 4.9 bước 11 (nhập kép có luật logic); hội đồng chấm lại 18/10 (G3-T3 RQ5) |
| KDD ở Phần 2 và ngưỡng loại phiếu (thống kê viên, uỷ quyền 18/10/2026) | KDD **tính như mã 9 (bỏ trống)**: vào ngưỡng loại phiếu «bỏ trống từ 7/30 câu Phần 2» và «bỏ trống trọn một lĩnh vực» (4.3.2), và là thiếu ở quy tắc điểm lĩnh vực ≥ 80% câu hợp lệ (4.5.2). Mã 8 không tính vào ngưỡng loại (là câu trả lời, không phải bỏ trống) nhưng vẫn là thiếu khi tính điểm lĩnh vực. KDD ở G1 = không trả lời G1 ⇒ loại | KDD là câu trả lời không dùng được; coi như bỏ trống là thận trọng, đúng ý ngưỡng loại và quy tắc «tính là thiếu» của SAP §6/4.5.2 — quy tắc xử lý mã nhập liệu, không phải sửa đổi SAP; ghi ở `_ma-thieu-theo-bien.csv` và SOP-DL-01 §9 |
| Tách C6, C9 | Không sửa phiếu nộp Hội đồng. Soạn sẵn phương án cho hội đồng chuyên gia: khuyến nghị tách C6 → C6a (điều dưỡng) + C6b (kỹ thuật viên và NVYT khác), C9 → C9a (bảo vệ) + C9b (hướng dẫn, tiếp đón); hội đồng chấm CVI cả câu gốc lẫn câu tách rồi quyết | Đề cương 4.5.1 bước 2 giao quyết định cho hội đồng chuyên gia (sau phê duyệt); sửa Phụ lục C bây giờ làm lệch gói G10 đã khoá. Tài liệu: `pha_cong_cu/DE_XUAT_TACH_C6_C9.md` + `phieu_cvi_bo_sung_C6_C9.csv` |
| Section Header | Bỏ khoảng trắng thừa ở cuối hai tiêu đề «Nhân khẩu (mô tả)» (`khoangcachnhabv`, `solankham12thang`) | Có từ bản đầu 01/09 không ghi lý do; bộ nạp G5 và bộ dò G6 đều cắt khoảng trắng ⇒ không có tác dụng (bộ dò G6 cho kết quả giống hệt, đã đo) |
| Nhãn trường Phần 1 | Thêm «Câu N.» theo số câu ở Bảng E.1 | Nhập kép đối chiếu phiếu giấy; bộ dò vai trò biến của G6 cho kết quả GIỐNG HỆT trước/sau (đã đo) |
| Con trỏ phụ lục | «Phụ lục A/C.5/C.6.2/C.4» của đề cương v1.0 ⇒ Bảng E.1, Phụ lục C/D, mục 4.5.1, 4.6.1 của đề cương nộp | Đối chiếu từng con trỏ |

### 1c. Chủ nhiệm quyết 15/11/2026 (đồng bộ biến với Bảng 5.1 — MT1)

Câu hỏi trình chủ nhiệm: Bảng 5.1 đề cương dùng nhóm tuổi 4 mức (< 30; 30–44; 45–59; ≥ 60) và học vấn 6 nhóm (gộp «mù
chữ» với «tiểu học»), bản máy chưa có biến; có thêm 2 biến phái sinh chép đúng định nghĩa Bảng 5.1 không. Lựa chọn của
chủ nhiệm (nguyên văn): **«Chỉ nhóm tuổi 4 mức»**.

| Trường | Đã chọn | Căn cứ |
|---|---|---|
| `NhomTuoi_MoTa` | Thêm: 1 = dưới 30 · 2 = 30–44 · 3 = 45–59 · 4 = từ 60 trở lên, tính từ `Tuoi` | Bảng 5.1 đề cương; SAP §11 Bảng 1 «bản đầy đủ là Bảng 5.1 đề cương» (MT1) |
| Học vấn ở Bảng 5.1 | KHÔNG thêm biến gộp; trình bày đủ 7 mức như phiếu (`TrinhDoHocVan`) | Chủ nhiệm chọn. Khi viết kết quả, dòng học vấn của Bảng 5.1 sẽ có 7 mức thay vì 6 nhóm như khung đề cương — ghi chú dưới bảng |
| `NhomTuoi` (3 mức, 1b) | Giữ nguyên, chỉ dùng so sánh người từ chối với người tham gia (Bảng 5.6) | Không đổi |
| Mô hình MT2 | Giữ `Tuoi` liên tục (SAP §5 đã ký) | Không đổi |

Không sửa đề cương nộp, SAP hay gói G10 đã ký. Công thức `NhomTuoi_MoTa` vào `_bien-phai-sinh.csv` ở trạng thái CHƯA DUYỆT
— thống kê viên/PI ghi `nguoi_duyet` như mọi biến phái sinh khác.

## 2. Còn chờ (phải xong TRƯỚC khi G5 nạp dữ liệu)

| Việc | Ai | Ghi chú |
|---|---|---|
| Tạo dự án REDCap: tải từ điển, khai Missing Data Codes, bật nhập kép, dựng 9 luật DQ | Thư ký đề tài + quản trị viên REDCap của bệnh viện | Trợ lý tự động không truy cập được REDCap của bệnh viện. Bộ tệp sẵn ở `redcap_thiet_lap/` (`missing_data_codes.txt`, `data_quality_rules.csv` — sinh từ `_ma-thieu-theo-bien.csv` và `_luat-dq.csv`); làm theo SOP-DL-01 §4, kể cả bước thử trên bản sao |
| Duyệt và ban hành SOP nhập kép | Chủ nhiệm đề tài | `SOP_NHAP_KEP_<mã>.md/.docx` (SOP-DL-01, bản soạn 18/10/2026) |
| Hội đồng chuyên gia quyết tách C6, C9 | Hội đồng chuyên gia (pha phát triển, 4.5.1) | Phương án và phiếu chấm bổ sung ở `pha_cong_cu/`; nếu tách: làm 6 việc ở mục 4 của đề xuất |

## 3. Đã làm (máy, 0 agent)

- Lượt 4 (18/10): điền mốc giờ thật cho 4 khung giờ (choices + Field Annotation của `khunggio_kham`; bộ biến hết nhãn
  `[CẦN…]`); quy tắc KDD ở `_ma-thieu-theo-bien.csv`; bộ thiết lập REDCap `redcap_thiet_lap/`; SOP-DL-01; đề xuất tách
  C6/C9. PI gỡ `chuyenkhoa` khỏi `study_meta.json` (08:48 ngày 18/10). Đo sau sửa: bộ dò G6 giống hệt; kiểm máy
  G1-T4, G3-T2, G3-T3 rỗng.

- `run_g5_auto.py` chép cột Field Annotation sang từ điển REDCap (PR #164) — `@MAXCHECKED`, `@NOMISSING` tới được REDCap.
- `rieng_tu`/`g2`/`g3`: bỏ nhãn thang hài lòng ở mức 2–4 và câu gán nguồn sai «chốt 15/10/2026».
- `duoc_dung_bacsi`: luật nhất quán `co_yeucau_bacsi = 2 ⇒ duoc_dung_bacsi = 7`; `= 1 ⇒ duoc_dung_bacsi ∈ {1, 2}`; trường
  luôn hiện vì là biến forced-in.
- `phuongtiendichuyenkhac`, `nguonthongtinbvkhac`: trường «Khác — ghi rõ» cho câu 21, 22.
- `co_cls`: mã 1/0 theo Bảng E.1 + truy vấn mềm với a3/a4 (mã 7).
- Biến phái sinh: `_bien-phai-sinh.csv` (12 biến; định nghĩa chép từ Bảng E.1, SAP §2/§4/§6, đề cương 4.3.2).
- Sổ theo dõi chọn mẫu và từ chối (4.4.2): khuôn `_so-chon-mau-tu-choi.csv`.
  - `loai_dong` = `tong_hop` (mỗi ngày × khung giờ: `so_duoc_chon`, `so_khong_vao_kham`, `so_khong_du_tieu_chuan`, `so_khong_gap`, `so_moi`, `so_dong_y`, `so_tu_choi`, `ma_dieu_tra_vien` — đủ số theo từng mã kết quả của đề cương 2.5.2 cho bảng đáp ứng SAP §3) hoặc
    `tu_choi` (mỗi người từ chối: `nhom_tuoi_uoc_luong` 1 = dưới 40 · 2 = 40–59 · 3 = từ 60 trở lên; `gioi` 1 = nam ·
    2 = nữ; `ly_do_tu_neu` chỉ ghi khi người bệnh tự nêu, không hỏi thêm).
  - `ngay_khao_sat` dạng YYYY-MM-DD; `khunggio_kham` mã 1–4 như bộ biến. KHÔNG ghi thông tin định danh.
- Công cụ mã thiếu THEO TỪNG BIẾN (PR riêng 18/10): `clean_research_dataset.py` đọc `_ma-thieu-theo-bien.csv` (998 chỉ
  là thiếu ở `kyvong_thoigiancho`; `BTR`/`KDD` ở mọi cột; tệp hỏng ⇒ chặn); script làm sạch/báo cáo do G5 sinh miễn mã
  thiếu của biến khỏi kiểm khoảng; kiểm máy G3-T3 bắt câu «tối đa N» thiếu `@MAXCHECKED` và mã thiếu nằm trong khoảng
  hợp lệ.

- Lượt 3 (18/10, theo chấm lại G3): gỡ `ngay_kham`; tách Field Note/Field Annotation cho 71 trường; quy tắc mã 9 cho
  Phần 2; tệp `_luat-dq.csv`; bỏ khoảng trắng thừa ở hai Section Header. Đo sau sửa: G5 nạp 71 biến, kiểm máy G3-T2/T3
  rỗng, G5-AUTO-02 không còn lỗi, bộ dò G6 giống hệt trước sửa, G3 vẫn `PASS_G3_CONFIRMED`.

## 4. Giữ nguyên có chủ ý

- Vai trò phân tích vẫn ở Section Header và thứ tự trường chưa xếp lại theo phiếu in: bộ dò vai trò của `run_g6_auto.py`
  đọc Section Header và lan xuống các dòng dưới. Nhãn «Câu N.» thay cho việc xếp lại (hội đồng chấm lại 18/10 đề xuất
  cách này). Đã ghi vào SOP-DL-01 §6 bước 4: ở câu 19–22 thứ tự màn hình khác thứ tự phiếu, người nhập dò theo nhãn
  «Câu N.».
