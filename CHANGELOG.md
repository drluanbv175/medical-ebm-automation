# Nhật ký thay đổi — medical-ebm-automation

Theo khuôn [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mục mới nhất ở trên.

## [Chưa phát hành]

### Sửa
- 31/12/2026 — **Sửa theo người chấm đọc ba bộ hồ sơ giả lập và 19 kịch bản diễn tập trượt** (bác sĩ: «Hoàn thiện luôn
  giúp tôi»). Không đổi luật cổng nào, không đổi hồ sơ BTM và C1a.
  - Kế hoạch phân tích hứa đường cong bậc ba khi dạng tuyến tính không đạt: bộ máy nay chạy thật và bài nêu kết quả;
    chưa chạy được thì khai là khác kế hoạch. Ngày ký kế hoạch phân tích in theo giờ Việt Nam.
  - Hồ sơ đạo đức: đơn xin miễn phiếu đồng ý chỉ có khi đề tài xin miễn hoặc không gặp người tham gia; bảng rủi ro
    riêng cho đề tài chỉ dùng hồ sơ có sẵn; phiếu tiếng Anh không còn câu tiếng Việt; bỏ chữ điều khiển của phần mềm.
    Hai khoá mới, không bắt buộc: `gate_params.G2.ho_tro_nguoi_tham_gia`, `gate_params.G2.du_lieu_khi_rut_lui`.
  - Đề cương nộp: tiến độ viết bằng mũi tên không còn bị thay bằng dấu chấm; bảng nguồn ghi cả số bài đã sàng.
  - Test: `tests/test_sua_dien_tap_20261231.py`, `tests/test_sua_cham_ba_ho_so_20261231.py`; sổ đột biến
    `config/dot_bien/sua-dien-tap-20261231.json`, `config/dot_bien/sua-cham-ba-ho-so-20261231.json`. Gỡ bỏ: hoàn tác
    các commit từ `498f4edc` tới mục TD v3-58.
- 29/12/2026 — **Ba chỗ hở ở G1 và G3** (bác sĩ: «Sửa ba chỗ hở trước»). Hồ sơ lệch từng qua cổng nay CHỜ NGƯỜI RÀ
  (REVIEW), không chặn cứng; không thêm mã tiêu chí mới.
  - G3-HUMAN-04: loại kết cục chính phải hợp thước đo của cỡ mẫu (điểm số tính bằng RR, OR…; có/không tính bằng MD).
    Loại máy chưa đọc được thì ghi CHƯA SO, không báo đạt. Giải trình: `gate_params.G3.giai_trinh_thuoc_do`.
    Biến thể có bộ tính riêng (ngẫu nhiên Mendel, Delphi…) không so, vì thước đo của mã chuỗi không quyết định N.
  - G3-AUTO-05: PMID, DOI ở các ô `…_source` phải có trong biên nhận `kiem_rut_bai_trich_dan.py`, có bản ghi và chưa
    bị rút. Mã không đọc được, chưa kiểm, không có bản ghi ⇒ chờ; mạng hỏng ⇒ ghi CHƯA ĐO ĐƯỢC. Giải trình cho DOI cấp
    ngoài Crossref hoặc bài có quan ngại: `gate_params.G3.giai_trinh_nguon`; bài đã rút không có đường giải trình.
  - G1-HUMAN-02, G1-HUMAN-03: mục tiêu nhắm biến cố mà không kết cục nào nhắc tới; tiêu chí loại phủ hết tiêu chí nhận;
    thời điểm đo dài hơn nghiên cứu tiến cứu. Giải trình theo từng mã lệch: `gate_params.G1.giai_trinh_lech`.
  - Đề tài đã ký G2, G4 hoặc G10 trước 30/12/2026 không bị hạ cấp, nhưng điều lệch vẫn được nêu; chốt lại sau mốc thì
    luật mới áp dụng.
  - `chay_xuyen_suot.py`: máy tự kiểm nguồn tham số trước khi giao việc G3 cho người.
  - `gia_lap_dinh_ky.py` làm đúng bước máy đó cho đề tài giả lập (kết quả lấy ở kho A12 ghi sẵn); canary đầu–cuối có thêm
    lỗi gài «nguồn đã rút» (`G3-NGUON-DA-RUT`).
  - `kiem_rut_bai_trich_dan.py`: dòng có nhiều mã nay kiểm mọi mã (trước đây một mã bị bỏ, chọn ngẫu nhiên); DOI của
    bài đã gặp dưới PMID vẫn được kiểm riêng.
  - Hai phản biện độc lập. Bản đầu giữ oan 34/78 mục tiêu hợp lệ; bản này giữ 3/107 câu mới (cả ba đều đáng hỏi lại) và
    bắt 34/50 mục tiêu lệch. Phép kiểm chữ không thay người đọc: câu máy không hiểu thì không kết luận.
  - Test: `tests/test_hop_ly_g1_g3_20261229.py`, ngữ liệu `tests/_ngu_lieu_hop_ly_g1.py`; sổ đột biến
    `config/dot_bien/hop-ly-g1-g3-20261229.json`. Gỡ bỏ: hoàn tác commit này.

### Thêm
- 30/12/2026 — **Bước chọn tạp chí đi cùng các cổng** (bác sĩ: «Nối vào các cổng»). `chay_xuyen_suot.py` in phần
  «NHẮC KÈM» mỗi khi dừng chờ người hoặc agent: G0–G4 hỏi đích Q1, Q2 hay không nhắm tạp chí quốc tế; đã khai thì nêu
  việc còn thiếu tính tới cổng đang mở; từ G7 đo bản tiếng Anh theo thể lệ tạp chí đích. Chỉ là chữ: việc kế tiếp, mã
  thoát và mọi cổng giữ nguyên, phần nhắc hỏng thì chuỗi vẫn chạy. `gate_params.CONG_BO.muc_tieu` nhận thêm "KHONG" để
  thôi nhắc. `--json` có thêm khoá `nhac`.
  - Dấu của phiếu chốt G0–G1, gói ký, hồ sơ đơn vị và biên nhận bước máy bỏ qua khối `CONG_BO`: trả lời lời nhắc không làm cũ phiếu
    bác sĩ vừa đọc. Hồ sơ không có khối này thì dấu giữ nguyên.
  - Khuôn `--mau` không điền sẵn "Q1" nữa. Phép đo bản tiếng Anh không còn treo khi bài có nhiều dòng trống liền nhau.
  - Hai lượt phản biện độc lập nêu 12 rồi 9 điểm, mỗi lượt hai điểm phải sửa (phiếu chốt bị hỏng dấu; phiếu chốt cả G0
    lẫn G1 mà chưa nêu việc của G1; bảng có khoảng trắng cứng không được đếm; hồ sơ đơn vị bị hỏng dấu). Chưa thử với agent điều phối thật. Gỡ bỏ: hoàn tác commit này.
- 29/12/2026 — **Lộ trình công bố quốc tế, đích Q1 và Q2** cho đề tài mới (`tools/lo_trinh_cong_bo.py`,
  `tools/the_le_tap_chi_quoc_te.py`, `config/danh_muc_tap_chi_quoc_te.json`, `config/the_le_tap_chi_quoc_te.json`,
  `docs/LO-TRINH-CONG-BO-QUOC-TE.md`). Chỉ tư vấn, chỉ đọc; chỉ chạy khi đề tài khai `gate_params.CONG_BO.muc_tieu`
  = "Q1" hoặc "Q2". Không đổi cổng G0–G10, không đổi hồ sơ BTM và C1a.
  - Thể lệ: 13 tạp chí đọc đủ, 7 đọc một phần, 24 chưa đọc được ở trang chính thức nên bộ đo báo CHƯA ĐO.
  - `tools/thi_nang_luc_agent.py`: bỏ qua khoá `gate_params` không phải tên cổng (trước đây lỗi ValueError).
  - Gỡ bỏ: xoá năm tệp trên cùng hai test, sổ đột biến và hai mục phân công, bỏ hai dòng ở `nop-bai-phan-hoi.md`, rồi
    chạy lại `scripts/regenerate_agent_manifest.py --write`.
  - Chưa nhắc hai công cụ trong tệp của các điều phối cổng: đổi một chữ ở đó là vai ấy phải thi năng lực lại.
  - Test: `tests/test_lo_trinh_cong_bo_20261229.py`, `tests/test_the_le_tap_chi_quoc_te_20261229.py`; sổ đột biến
    `config/dot_bien/lo-trinh-cong-bo-20261229.json`.
- 12/12/2026 — Đầu vào **bảng lọc bản tin** cho hàng chờ cập nhật knowledge pack
  (`app/services/ban_tin_loc.py`; `tools/build_knowledge_pack_update_queue.py --ban-tin-loc <tệp>`).
  - Công tắc tính năng `EBM_KP_QUEUE_BAN_TIN_LOC=1` — **mặc định TẮT**; tắt thì không đọc tệp, hàng chờ giữ khuôn cũ.
  - Chỉ nhận phần **A** (đề xuất cập nhật) và **B** (theo dõi) do bác sĩ lọc; mục phần khác ⇒ chặn cả tệp (mã thoát 2).
  - Cổng kiểm: mã mục, ít nhất một định danh (PMID/DOI/URL https/định danh khác), PMID/DOI đúng dạng, một bài
    chỉ một lần, chặn email/số điện thoại. Chủ đề lấy theo bác sĩ ghi — không qua bộ khớp gói theo từ khoá.
  - Nhãn «[CẦN KIỂM CHỨNG]» giữ nguyên + mã lý do `can_kiem_chung`. Tra engine chỉ gắn `evidence_id`; PMID engine
    cho mục chỉ có DOI ghi ở `pmid_engine_chua_xac_minh`, không thay định danh khai.
  - Mục khớp-gói trùng định danh với mục đã lọc bị thay, mã hàng chờ cũ ghi ở `thay_muc_hang_cho`.
  - Ưu tiên: an toàn thuốc `high` · phần A `medium` · phần B `low`. Mọi mục `auto_apply=False`, chờ bác sĩ duyệt.
  - Test: `tests/test_ban_tin_loc_hang_doi_20261212.py`; sổ đột biến `config/dot_bien/ban-tin-loc-20261212.json`.
- 12/12/2026 — Đầu vào **lịch hội thảo** cho hàng chờ cập nhật knowledge pack
  (`app/services/lich_hoi_thao.py`; `tools/build_knowledge_pack_update_queue.py --lich-hoi-thao <tệp> [--kho-dashboard <kho>]`).
  - Công tắc tính năng `EBM_KP_QUEUE_LICH_HOI_THAO=1` — **mặc định TẮT**; tắt thì hàng chờ giữ nguyên khuôn cũ.
  - Cổng kiểm tệp lịch (YAML/JSON, nằm ngoài git): mã bắt buộc và không trùng, trạng thái `co|noi_tiep|chua_co`,
    ngày `YYYY-MM-DD`, chặn email/số điện thoại; lỗi ⇒ mã thoát 2, không nhận một phần.
  - Trạng thái dashboard do máy đo trên kho EBM-Dashboards (bản mới nhất ở gốc kho, khớp đúng lát cắt);
    khai tay lệch ⇒ `trang_thai_khai_lech_do`. Hạn mặc định = ngày buổi − 2 ngày; chưa rõ ngày ⇒ `chua_ro_ngay_buoi`.
  - Mục `khong_lam_trung` chỉ theo dõi hạn, không giao dựng dashboard. Mọi mục `auto_apply=False`, chờ bác sĩ duyệt.
  - Test: `tests/test_lich_hoi_thao_hang_doi_20261212.py`; sổ đột biến `config/dot_bien/lich-hoi-thao-20261212.json`.
