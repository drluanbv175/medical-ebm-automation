# Nhật ký thay đổi — medical-ebm-automation

Theo khuôn [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mục mới nhất ở trên.

## [Chưa phát hành]

### Thêm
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
