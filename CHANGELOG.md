# Nhật ký thay đổi — medical-ebm-automation

Theo khuôn [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mục mới nhất ở trên.

## [Chưa phát hành]

### Thêm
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
