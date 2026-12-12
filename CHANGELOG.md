# Nhật ký thay đổi — medical-ebm-automation

Theo khuôn [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mục mới nhất ở trên.

## [Chưa phát hành]

### Thêm
- 12/12/2026 — Đầu vào **lịch hội thảo** cho hàng chờ cập nhật knowledge pack
  (`app/services/lich_hoi_thao.py`; `tools/build_knowledge_pack_update_queue.py --lich-hoi-thao <tệp> [--kho-dashboard <kho>]`).
  - Công tắc tính năng `EBM_KP_QUEUE_LICH_HOI_THAO=1` — **mặc định TẮT**; tắt thì hàng chờ giữ nguyên khuôn cũ.
  - Cổng kiểm tệp lịch (YAML/JSON, nằm ngoài git): mã bắt buộc và không trùng, trạng thái `co|noi_tiep|chua_co`,
    ngày `YYYY-MM-DD`, chặn email/số điện thoại; lỗi ⇒ mã thoát 2, không nhận một phần.
  - Trạng thái dashboard do máy đo trên kho EBM-Dashboards (bản mới nhất ở gốc kho, khớp đúng lát cắt);
    khai tay lệch ⇒ `trang_thai_khai_lech_do`. Hạn mặc định = ngày buổi − 2 ngày; chưa rõ ngày ⇒ `chua_ro_ngay_buoi`.
  - Mục `khong_lam_trung` chỉ theo dõi hạn, không giao dựng dashboard. Mọi mục `auto_apply=False`, chờ bác sĩ duyệt.
  - Test: `tests/test_lich_hoi_thao_hang_doi_20261212.py`; sổ đột biến `config/dot_bien/lich-hoi-thao-20261212.json`.
