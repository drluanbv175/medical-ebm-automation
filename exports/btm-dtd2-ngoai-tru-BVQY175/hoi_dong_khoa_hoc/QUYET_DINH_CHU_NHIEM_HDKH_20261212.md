# Sổ quyết định chủ nhiệm sau vòng kín Hội đồng Khoa học máy — btm-dtd2-ngoai-tru-BVQY175 (12/12/2026)

- Ngày: 12/12/2026
- Quyết định: bác sĩ chủ nhiệm trả lời gói `audit/GOI-QUYET-DINH-HDKH-BTM-SAU-VONG-KIN_20261212.md` trong phiên Claude Code. Nguyên văn (tin nhắn kết thúc ở đúng chỗ này):
  «QĐ-1 (lùi ngày nộp 14/12), QĐ-2 (phương án a), QĐ-3 (duyệt cả bốn thay đổi SAP) và QĐ-4 («phòng»»
- Đối tượng của quyết định (băm SHA-256 lúc trả lời):
  - Gói quyết định: `d8785b35adda6bb2687d767b222e9c5180bd2d6419d8f37cd86763c4059f7d33`
  - Đề cương nộp Hội đồng (bản vòng 4): `e758d5ee3286550ac9ecc6d147cb7892b999c579e66bbffcf2f912611d6bafb4`
  - Biên bản HĐKH máy vòng 4: `e6dc1a9e0255d4bfb3bb396d18064c68de1be3542f3a003282e638ee7685ab2f`
- Đối tượng đổi thì quyết định hết hiệu lực với phần đổi; quyết định không cho phép thêm số liệu hay trích dẫn mới.

## QĐ-1 · Ngày nộp Hội đồng — phương án (a)

- Lời bác sĩ: «QĐ-1 (lùi ngày nộp 14/12)».
- Nội dung phương án (a) trong gói: lùi ngày nộp tới khi 5 chuyên gia chấm xong và hệ tính I-CVI/S-CVI.
- Chưa có ngày nộp mới. Dòng 342, 343, 345 của đề cương (mốc chấm CVI, hồ sơ sẵn sàng, ngày nộp và thời gian xét duyệt) chỉ được sửa khi có mốc mới, qua vòng biên tập có rào liêm chính. Không tự đặt ngày.
- Thứ tự theo gói: QĐ-2 làm trước khi gửi phiếu chấm CVI.

## QĐ-2 · Mở G3 phiên bản 2 qua một CAPA — phương án (a)

- Lời bác sĩ: «QĐ-2 (phương án a)».
- Nội dung phương án (a): ghi MỌI kết quả creatinin/UACR năm 2026 dạng dài (một dòng mỗi kết quả; máy tính eGFR từng kết quả), cộng trường mã giả danh bác sĩ phụ trách chính (F02 + F05a), trong MỘT CAPA mở G3.
- Thi công: `qms/CAPA/` (mã CAPA ghi ở biên bản thi công dưới đây) → `so_khoa.py mo --cong G3 --nguyen-nhan quyet_dinh_bac_si` kèm nguyên văn lời bác sĩ → sửa tại nguồn G3 → kiểm → khoá v2. G3 v1 giữ nguyên trong `qms/luu_tru/G3/v1`.
- Công thức biến phái sinh mới (eGFR từng kết quả, xếp nhóm bệnh thận mạn trên mọi cặp kết quả) là đặc tả thống kê: trình duyệt công thức (TQ-04) trước khi khoá G3 v2.

## QĐ-3 · Bốn thay đổi kế hoạch phân tích — phương án (a)

- Lời bác sĩ: «QĐ-3 (duyệt cả bốn thay đổi SAP)».
- Duyệt nguyên văn bốn mục ở bảng QĐ-3 của gói:
  - **F11:** giữ trong mẫu số Phụ 3b người đang có SGLT2i trong đơn mà eGFR gần nhất < 20; báo riêng số người này.
  - **F20:** gán dữ liệu thiếu — biến liên tục giữ PMM; biến nhị phân dùng logistic; biến định danh nhiều mức (nhóm đối tượng, phòng khám chính) dùng đa danh; phần mềm gói mice của R.
  - **F22:** thêm phân tích độ nhạy ĐN12 — Phụ 1 chỉ trên người có đủ cả UACR và creatinin, kèm KTC 95% Wilson.
  - **F10 (mức tối thiểu):** đếm người đang dùng ACEi/ARB mà mọi UACR năm 2026 đều < 30 mg/g, tách theo hai biến gộp sẵn có (`ma_btm_ghi_nhan`, `ma_than_mo_rong`); KHÔNG mở rộng phạm vi trích trước 2026.
- Áp ở G4 (SAP), mục 2.6.5, Phụ lục A, Bảng 3.5/3.6 và cột biện pháp dòng 381, 383, 787, 792 của đề cương — sau khi G2 khoá, đúng thứ tự khâu. Đảo được tới khi ký G4.

## QĐ-4 · Nghĩa chữ «phòng» trong quyết định B6 — phương án (a)

- Tin thứ nhất dừng ở «QĐ-4 («phòng»». Tin thứ hai (12/12/2026), nguyên văn: «QĐ-4, «phòng» là (a) nhóm phòng (khuyến nghị);Thứ tự G3 v2 chọn (a) làm trước khi G2 khoá (khuyến nghị)»
- «Phòng» trong B6 là NHÓM phòng (nội tiết / nội chung / khác), khớp biến `phong_kham_chinh` ba mức và đề cương dòng 331, 1155.

### `SOP_TRICH_HO_SO_btm-dtd2-ngoai-tru-BVQY175.md`

- SHA-256 trước: `4636a709c365a1bcc6209e20b0a5987320e8aceb2a2bec5c95c8fe0e8942235b`
- SHA-256 sau: `4af13b573d6d61507ac6acf7a251627aefd1ac20e8c59da7dd1f82094fd449dc`

#### Mục 6.3, phần B

- Cũ: Phòng khám theo dõi chính là phòng có nhiều lượt khám nhất; bằng nhau thì lấy phòng của lượt khám cuối (B6).
- Mới: Phòng khám theo dõi chính là nhóm phòng (nội tiết; nội chung, tức nội tổng hợp; khác) có nhiều lượt khám nhất; bằng nhau thì lấy nhóm phòng của lượt khám cuối (B6). Mỗi mã phòng khám trên eHospital được quy về đúng một nhóm theo bảng ánh xạ mã phòng khám ghi trong sổ khung mẫu (Phụ lục E của đề cương).

- Ghi chú trường `phong_kham_chinh` trong bộ biến G3 («Phòng có nhiều lượt khám nhất…») đổi cùng lượt sinh bộ biến G3 v2 (G3 đang mở theo CAPA-20261212-01).

## Thứ tự G3 v2 so với G2 — phương án (a)

- Lời bác sĩ (tin thứ hai, nguyên văn ở trên): «Thứ tự G3 v2 chọn (a) làm trước khi G2 khoá (khuyến nghị)».
- Căn cứ trình: `phan_tich_tac_dong.py` xếp G2 là hạ nguồn của G3 (hồ sơ đạo đức G2 trích bộ biến G3); `buoc_dang_mo.py` xếp G3 «chưa được làm tiếp» tới khi G2 khoá. Chủ nhiệm chọn sinh nội dung G3 v2 trước, để G2 khoá một lần với bộ biến đúng.

## QĐ-5 · Dữ kiện tổ chức thật

- Chưa có trong tin nhắn. Bốn ô tên cán bộ (dòng 48–51), văn bản bảo mật F27, danh mục mã khoa/phòng eHospital F47 vẫn trống.

## Biên bản thi công

- 12/12/2026 16:00 — ghi sổ này. Chưa sửa đề cương, SOP hay SAP.
- 12/12/2026 16:05 — QĐ-2: mở `qms/CAPA/CAPA-20261212-01.json` (VD-10, mức chính, hạn 11/01/2027); máy tính tác động: gốc G3 (đã khoá ⇒ mở lại), hạ nguồn G2 và G4–G10 (chưa khoá); CAPA chuyển DA_PHAN_TICH (nguyên nhân gốc 5 tại sao).
- 12/12/2026 16:05 — `so_khoa.py mo --cong G3` ⇒ G3 mở phiên bản v2 có kiểm soát theo CAPA-20261212-01, nguyên nhân «quyết định mới của bác sĩ» kèm nguyên văn; v1 giữ trong `qms/luu_tru/G3/v1`. Chưa sửa tệp nào của G3.
- 12/12/2026 — QĐ-4 (a): sửa SOP mục 6.3 B (băm ở trên). Thứ tự (a): ghi nhận; bắt đầu khắc phục 1 của CAPA (mở rộng bộ máy biến lặp dạng dài).

- 12/12/2026 17:00–18:50 — Khắc phục 1 (bộ máy): yk PR #627 gộp squash `a54d8bb1` sau CI 57/57 xanh (bác sĩ: «Gộp»). Bộ máy biến phái sinh hiểu nhóm kết quả lặp dạng dài (`_nhom-lap.csv`: creat tối đa 100, uacr tối đa 60 lần lặp), chốt «mất kết quả», lệnh `xoay`; ma trận nhận cột ảo của nhóm lặp; `bang_bien_g3.py soan --thay-ban-da-luu` thay bảng người soạn chỉ khi G3 mở qua CAPA và bảng trùng bản lưu v1. Phần đường nhập liệu (mẫu nhập Excel, từ điển G5, nhập dữ liệu thật) CHƯA làm — trước G5.
- 12/12/2026 — Khắc phục 2 (bộ biến G3 v2 và đồng bộ tài liệu), theo QĐ-2 (a), QĐ-4 (a):
  - Bộ biến: bỏ creat_1…6 / uacr_1…4; thêm form lặp `ket_qua_creat` (creat_ngay, creat_gt) và `ket_qua_uacr` (uacr_ngay, uacr_gt); thêm `ma_bs_chinh` (mã giả danh BS-01…, bảng nối giữ riêng tại đơn vị); `phong_kham_chinh` = nhóm phòng. 62 trường nhập, 40 biến phái sinh. Tám công thức sang cận nhóm lặp (logic không đổi) ⇒ dấu duyệt cũ HẾT HIỆU LỰC; cột `nguoi_duyet` giữ nguyên.
  - Ma trận mục tiêu–biến: `phong_kham_chinh` bỏ ghi chú «đơn vị cụm»; thêm dòng MT3 `ma_bs_chinh` vai trò cụm (cách ước lượng chốt ở SAP G4 theo QĐ-3).
  - Phiếu thu thập 57 câu (câu 22 `ma_bs_chinh`, câu 37 bảng D1, câu 40 bảng D2); đề cương Phụ lục C, Phụ lục D và câu CVI «44 trong 62 trường… 18 trường còn lại»; SOP trích hồ sơ phiên bản 1.1; gói CVI 44 trường + 18 biến phái sinh sinh lại bằng `cong_cu/bo_ho_so_cvi.py dung` (lịch chấm để ô [CẦN CHỦ NHIỆM ẤN ĐỊNH] theo QĐ-1); nhật ký phỏng vấn nhận thức 20 lượt × 44 mục. Word của phiếu, đề cương, SOP, hồ sơ CVI, bảng G3 dựng lại.
  - Bảng `G3_BO_BIEN_SO` thay bằng bản máy soạn v2 CHƯA DUYỆT, dấu nội dung `83ac4cad3627cbaf`.
  - Đề cương: `e758d5ee…` (sau vòng kín HĐKH) → `c3f0d6eb…`. Biên bản HĐKH e758d5ee không còn khớp bản đề cương hiện hành.
  - Chưa sửa (thuộc G4 sau khi G2 khoá, QĐ-3): đề cương dòng 385, 425, 433, 678, 798 còn ghi phiếu không ghi bác sĩ phụ trách và sai số chuẩn ở cấp người bệnh.
  - SHA-256 trước (bản git `a54d8bb1`) → sau:

| Tệp | Trước | Sau |
|---|---|---|
| `_bo-bien-rieng.csv` | `954038a2ac8019c48862d4f55101b558e3e09eef2d66391772379b0ec793549e` | `bb0544ecd08c96e6012d5b2e52f8f0f64aa374cb0478507cbf367e2b48ea79a3` |
| `_bien-phai-sinh.csv` | `c4d6393fcedc3eb0265df11470f640d6e7846fe274c30443a3b0d7dd47ac7396` | `7eba1e562b503d0436a1a230d72b40fabb9585b8b1862d6d1314e60729bc3eae` |
| `_ma-tran-muc-tieu-bien.csv` | `07c41723eb7f403da8c18ffa61109478ce39260f27ac56498d8ef04d430544d2` | `197724f6bf303eba64fd694dd580739c6ba0c85a20d0c90edc0c629ca7ebdda6` |
| `_nhom-lap.csv` | `(tệp mới)` | `300291376dea7814f3a8506e61270c9ab2c45d2b8104c20306756535687469eb` |
| `G3_BO_BIEN_SO_btm-dtd2-ngoai-tru-BVQY175.md` | `974e057a3efe44e6172b84ec5a887325a4d8df5e695284d31a57ba8e488490c8` | `8cf874542032e1e07050ce3f58f3f170fb4316c7f533cca4dd4f3862747e11eb` |
| `PHIEU_THU_THAP_SO_LIEU_btm-dtd2-ngoai-tru-BVQY175.md` | `2b271579ece22a5c6e1e888aeaf0b5ebe9a026369b76345dfbf4e5d3b6b29858` | `fae1706930b7e51554bb60ab8098b00222a269a6105c7e047672d59efeff09a5` |
| `DE_CUONG_NOP_HOI_DONG_btm-dtd2-ngoai-tru-BVQY175.md` | `d57fcb5fb3e9f54c802d401df8252cd5ced219796629f4e51e12d9574cfb6d4c` | `c3f0d6eb8fe977e96dd693b38beb6c2fbf3788be8fde477ae6afc918cc663e43` |
| `SOP_TRICH_HO_SO_btm-dtd2-ngoai-tru-BVQY175.md` | `4636a709c365a1bcc6209e20b0a5987320e8aceb2a2bec5c95c8fe0e8942235b` | `d749410387150b65a5444a4b76576b04e6454747049b9b170143367f3f3cc36d` |
| `cong_cu/bo_ho_so_cvi.py` | `b5225194fcad30658636c70eb7d89b960d3a84c74d2aa31bf392c47d88e3f118` | `e428d41f509dbf7473f977d805362d2365c8a3aa7f2425e2ef95e6c876360d03` |
| `pha_cong_cu/phieu_cvi.csv` | `b0faca946e497fa118913109cab18560c187c9df70be9f34557bd6c56fed7006` | `ac3d3137ec0a3228e01dc505860ee173eb5e25773f62bb040110ce7dc79b31d0` |
| `pha_cong_cu/bang_truy_xuat_cau_hoi.csv` | `53147cf06c7181da47425bfec4c5e859beb1a6bf018f8d69cf0dfe287e6cacfc` | `17e46daa1a21c52d87f66a0600a10a026df3bf928bc0f2855e0c59efb6f63c48` |
| `pha_cong_cu/nhat_ky_phong_van_nhan_thuc.csv` | `96f980162c89c896f2b34d48a1b4d0d184bbd4645b38dd29310301325e9b1e1e` | `c3d099a56066f4f9f124df135db2ddd8156ec8b44a94d4dafafe6978d079812c` |
| `pha_cong_cu/HO_SO_CHAM_CVI_btm-dtd2-ngoai-tru-BVQY175.md` | `44165b6bca3448efaddeec0502774ab8e7b67ccd39259491fb2d472315df8d80` | `987b7c985fc4711a25594cc3c676561b5246153b734920038d33b75be0f3d2fa` |

- 12/12/2026 18:50 — Kiểm sau thay bảng: `g3_quality_gate --no-write` PASS_G3_CONFIRMED; ma trận ĐẠT (0 lỗi; cảnh báo MT-09 SAP chưa gọi `ma_bs_chinh` — G4; MT-12 bảng chưa duyệt); `doi_chieu_bien_de_cuong` V1 = 0, V5 = 38 (bảng chưa là nguồn người duyệt; giả lập PI xác nhận trên bản sao ⇒ 0 lệch, 2 cần xem `du_tieu_chuan`, `bmi`); `chuan_khoa kiem --cong G3` CHƯA ĐẠT vì CAPA còn mở và 38 V5; `kiem_de_cuong_nop_hoi_dong` 2 lỗi DC-PHAI-SINH, DC-BIEN — cả hai chờ gói TQ-04.
- Khắc phục 3: gói TQ-04 + xác nhận bảng trình chủ nhiệm (`<gốc>/audit/GOI-QUYET-DINH-TQ04-G3V2-BTM_20261212.md`). Agent không ghi `nguoi_duyet`, không ghi `gate_params.G3.bo_bien_so_duyet`.

## TQ-04 · Duyệt 14 công thức phái sinh + xác nhận bảng bộ biến G3 v2 — phương án (a)

- Gói: `<gốc>/audit/GOI-QUYET-DINH-TQ04-G3V2-BTM_20261212.md` (sha gói lúc trình `e1b29def2cbe51d1…`).
- Lời chủ nhiệm (NGUYÊN VĂN, ~19:25 12/12/2026): «Phướng án a và gộp khi xanh».
- 19:54 — chủ nhiệm tự chạy `bien_phai_sinh.py duyet … --ap-dung`: 14 biến ghi `PI:PI-BTM-01:2026-12-12:<dấu>` (sao lưu `_bien-phai-sinh.csv.bak-20261212-195435`) ⇒ 198 dòng DA_DUYET. Cùng lúc ghi xác nhận bảng dấu `83ac4cad3627cbaf`.
- **Đính chính (mục 10 của gói):** bảng `83ac4cad` do máy soạn thay bảng người soạn v1 đã bỏ mất bốn cột Nhóm · Vai trò · Mã chuẩn · Lý do và bảy mục người soạn (quy tắc trích, vai trò MT3, kiểm thiếu/thừa, ánh xạ eHospital, Phụ lục E mã, B1–B10); gói không nêu ⇒ thiếu thông tin khi duyệt. Phát hiện qua CI PR #628 (chốt xlsx dữ liệu thật). Sửa tại nguồn: PR hệ thống yk #629 (bảng máy kế thừa nguyên văn bản lưu bất biến). 14 công thức giữ hiệu lực.
- ~20:15 — chủ nhiệm tự gỡ xác nhận `83ac4cad`; máy soạn lại bảng có phần kế thừa (mục 7–14), sha tệp `8cf874542032e1e0…` ⇒ `2eda0cd496cd155e…`, dấu nội dung **`29bb92a0d611b088`**.
- 20:23:49 — chủ nhiệm tự ghi `gate_params.G3.bo_bien_so_duyet` = dấu `29bb92a0d611b088` ⇒ bảng DA_DUYET.
- Sau xác nhận: `sinh_bo_bien_xlsx ghi` ⇒ xlsx `b52f1ebb84b5142b…` ⇒ `be759d5814ba9c26…` (62 · 40 · 2 · 21 · 4 dòng), `kiem` KHOP từng ô; `bien_phai_sinh kiem` DA_DUYET 198; `doi_chieu_bien_de_cuong` LỆCH 0, cần xem 2 (`bmi`, `du_tieu_chuan` — số trong định nghĩa đặt cạnh); `g3_quality_gate --no-write` PASS_G3_CONFIRMED. `_bien-phai-sinh.csv` sha `c32d92534fa60248…`.

## Sửa dòng 385, 798 và Phụ lục F của đề cương nộp (14/12/2026) — tách khỏi phần G4 của QĐ-3

- Lời bác sĩ (NGUYÊN VĂN, 14/12/2026): «Duyệt sửa Dòng 385 và 798 ,phụ lục F».
- Câu hỏi đã trình: sửa ngay hai câu mô tả phiếu (dòng 385 và 798) cho khớp phiếu câu 22 (`ma_bs_chinh`, G3 v2) và thêm bảng nối mã giả danh bác sĩ vào Phụ lục F. Phần cách ước lượng theo cụm bác sĩ (dòng 425, 433, 678 và SAP) GIỮ ở G4 theo QĐ-3.
- Đã sửa trong `DE_CUONG_NOP_HOI_DONG_btm-dtd2-ngoai-tru-BVQY175.md` (sha256 `565aadebe1bb9f20…` ⇒ `b5b96e669f7335e6…`; sao lưu `_sao_luu_de_cuong/…truoc-ma-bs-phu-luc-f-*.md`):
  - Dòng 385 (bảng 2.6.4, cột biện pháp): bỏ «vì phiếu không ghi bác sĩ phụ trách»; nay ghi phiếu có mã giả danh bác sĩ phụ trách chính (Phụ lục C, câu 22) để tính đến tương quan theo bác sĩ, cách ước lượng chốt khi khoá SAP; KTC 95% của MT3 có thể hẹp hơn thực tế nếu tương quan này không được tính đến.
  - Dòng 798 (bảng 3.7, cột ảnh hưởng): cùng nội dung, giữ lập luận về phòng khám và sai số chuẩn vững cấp người bệnh ở dạng có điều kiện.
  - Phụ lục F, Kế hoạch quản lý dữ liệu: thêm gạch đầu dòng «Bảng mã bác sĩ», khớp phiếu câu 22 và SOP trích hồ sơ v1.1 mục 8.
- Kiểm: `kiem_de_cuong_nop_hoi_dong` ĐẠT; sổ đọc K21 1133/1133, 0 cần sửa; Word thật thân 30 trang (trần 35), cả quyển 135; hồ sơ đề tài cơ sở và hồ sơ Hội đồng Đạo đức sinh lại — đối chiếu khớp 36, lệch 0.
- Mục «Chưa sửa (thuộc G4 sau khi G2 khoá, QĐ-3)» ở trên nay chỉ còn dòng 425, 433, 678 (sai số chuẩn ở cấp người bệnh trong mục 2.6.5 và bảng kết quả).

Cần bác sĩ kiểm chứng.
