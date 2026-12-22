# Báo cáo chất lượng G5

- Hợp đồng: `G5-2026.3`
- Trạng thái: **DRAFT_READY_NEEDS_REAL_DATA**
- Sinh lúc: 2026-12-22T09:00:43.323567+00:00
- Vai đã ký G5: chưa có

## Tiêu chí tự động

| ID | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| G5-AUTO-00 | Guardrail liêm chính G5 sạch | PASS | guardrail='✅ PASS' |
| G5-AUTO-01 | Đủ DMP, data dictionary và script QC tái lập | PASS | DMP=True, dictionary=True, cleaning_script=True, quality_script=True |
| G5-AUTO-02 | Data dictionary là CSV có cấu trúc, tên biến duy nhất và không có định danh trực tiếp | PASS | rows=76; placeholder=False |
| G5-AUTO-03 | DMP phủ vòng đời dữ liệu theo ICH E6(R3), có NỘI DUNG thật dưới mỗi mục; hoàn tất khi khoá dữ liệu | PASS | đủ 11 nhãn, mỗi mục có tiêu đề riêng và nội dung thật (capture/QC/audit/privacy/access/backup/retention/lock/sharing) |
| G5-AUTO-04 | Hồ sơ vận hành xác minh access, backup/restore, retention và deviation | REVIEW | valid=False; issues=['schema_version_khong_phai_G5-OPS-2026.3', 'status_not_verified', 'access_control_not_verified', 'backup_restore_not_verified', 'retention_plan_not_confirmed', 'protocol_deviations_not_reconciled', 'audit_trail_not_reviewed', 'thieu_bang_chung:access_control_review.evidence_ref', 'thieu_bang_chung:backup_restore_test.evidence_ref', 'thieu_bang_chung:protocol_deviations.log_ref', 'thieu_bang_chung:audit_trail_review.evidence_ref', 'invalid_reviewer_role', 'missing_reviewer_ref', 'invalid_reviewed_at', 'invalid_tested_at', 'invalid_audit_reviewed_at', 'unresolved_placeholder']; sha256=ee6eb2c94494e32d938c62fad4c0fa2ce61863906a2a7976effd2b89713bbaa3 |
| G5-AUTO-04b | Kế hoạch kiểm dữ liệu nguồn (SDV/spot-check) đã khai và hoàn tất, hoặc khai không áp dụng kèm lý do | REVIEW | sdv_chua_khai_hoac_chua_xong: khai source_data_verification {method, fraction_or_n, completed, evidence_ref} hoặc not_applicable_reason |
| G5-AUTO-05 | G2 và G4 đã khóa bằng phê duyệt hợp lệ trước xử lý dữ liệu thật | REVIEW | G2=False; G4=False |
| G5-AUTO-05b | Dữ liệu được nạp/làm sạch SAU khi G2 (IRB) và G4 (SAP) được ký | PASS | chưa có dữ liệu |
| G5-AUTO-06 | Bản raw khử định danh có checksum và chỉ đọc | REVIEW | status=None; hash_match=chưa có; readonly=False |
| G5-AUTO-07 | Làm sạch có provenance, dictionary và checksum khớp | REVIEW | status=None; output_hash_match=chưa có; source_matches_intake=chưa có; dictionary_loaded=None |
| G5-AUTO-07b | Mọi cột của bộ dữ liệu có trong data dictionary và đủ biến bắt buộc | PASS | chưa có dữ liệu |
| G5-AUTO-08 | Query log tồn tại, mọi query đã đóng và hash khớp | REVIEW | rows=0; open=0; issues=['missing_query_log']; hash_match=chưa có; giai_quyet_khop=True |
| G5-AUTO-09 | Manifest khóa liên kết toàn bộ hồ sơ và dataset chỉ đọc | REVIEW | status=None; checksum=chưa có; readonly=False; reviewer_group=None; confirmations=False; checkpoint_hashes=chưa có |
| G5-AUTO-10 | Định tính: bản gỡ băng có TRANSCRIPT_manifest (băm, khử định danh, chỉ đọc, không còn mẫu PII) | PASS | không áp dụng (không phải định tính hoặc chưa có dữ liệu) |
| G5-AUTO-11 | Từ điển nhập liệu ↔ đề cương/bộ biến đã duyệt ↔ phiếu thu thập đồng bộ (máy đo, không chỉ người xác nhận) | PASS | Biến ↔ đề cương/bộ biến đã duyệt: khop — 84 biến của DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md, G3_BO_BIEN_SO_hai-long-benh-nhan-C1a-BVQY175.md khớp bản máy; Công cụ thu thập ↔ từ điển nhập liệu: khop — 24 câu chọn đáp án của phiếu khớp mã từ điển (kể cả ô KSD) |
| G5-AUTO-12 | Từ điển G5 dựng từ bộ biến riêng và phủ đủ ma trận mục tiêu–biến (không từ bộ mẫu chung) | PASS | từ điển từ bộ biến riêng; ma trận ĐẠT (45 dòng, 2 mục tiêu) và mọi biến ma trận có trong từ điển |
| G5-AUTO-13 | Phiếu nộp Hội đồng Đạo đức (G2) khớp các câu hỏi dùng để nhập liệu | PASS | 9 mã câu hỏi có trong G2_A3_ETHICS_PACKAGE_hai-long-benh-nhan-C1a-BVQY175.md, DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md |
| G5-AUTO-14 | Sai số nhập liệu được đo (nhập kép/kiểm mẫu) và nằm trong ngưỡng chấp nhận khai trước | REVIEW | chưa đo được — chưa có tóm tắt nhập kép hay số kiểm mẫu; chưa khai gate_params.G5.nguong_sai_nhap_lieu |
| G5-AUTO-15 | Thiết kế có làm mù: rà soát và khoá dữ liệu TRƯỚC khi gỡ mù, ghi mốc gỡ mù, SAP hoàn tất trước gỡ mù | PASS | không áp dụng — thiết kế cross_sectional không phân bổ can thiệp mù |
| G5-AUTO-16 | Hệ thống thu thập dữ liệu (eCRF/REDCap/nhập liệu cục bộ) được thẩm định trước khi dùng | REVIEW | system_validation chưa đủ: completed=true, system, version, evidence_ref, validated_at (invalid) |
| G5-AUTO-17 | Hội đồng giám sát dữ liệu (DAMOCLES 2005): sổ khuyến nghị lưu trước khi khoá dữ liệu | PASS | không áp dụng — không phải thử nghiệm can thiệp |
| G5-HUMAN-01 | Người quản trị dữ liệu/PI phê duyệt G5 gắn với hash checkpoint | REVIEW | approval_ledger_G5=False |

## Hành động còn lại

- Hoàn tất G5_OPERATIONAL_READINESS.json bằng bằng chứng vận hành và người quản trị dữ liệu/PI xác nhận.
- Ghi source_data_verification trong G5_OPERATIONAL_READINESS.json (QĐ-10).
- Hoàn tất G2 IRB/IEC và G4 SAP trong approval ledger trước intake/lock.
- Nạp dữ liệu qua import_real_dataset.py; không khóa file ngoài provenance intake.
- Chạy clean_research_dataset.py trên raw readonly với đúng data dictionary G5.
- Đối chiếu nguồn rồi ghi tệp giải quyết query (clean_research_dataset.py --query-resolutions: mã da_sua/xac_nhan_dung/khong_ap_dung_co_ly_do + lý do + người đóng + thời điểm ISO); không tự sửa giá trị.
- Khóa lại qua lock_analysis_dataset.py sau khi mọi điều kiện đã đủ.
- Khai gate_params.G5.nguong_sai_nhap_lieu {ty_le_toi_da, khai_luc} TRƯỚC khi nhập; đo bằng nhap_lieu_excel.py so-sanh hoặc nhap_lieu_cuc_bo.py bao-cao-lech (hoặc kiểm mẫu: source_data_verification.{so_o_kiem, so_o_sai, kiem_luc}); vượt ngưỡng ⇒ nhập lại rồi đo lại.
- Khai system_validation {completed=true, system, version, validated_at, evidence_ref} trong G5_OPERATIONAL_READINESS.json — thẩm định TRƯỚC lần nạp đầu; hệ nhập liệu cục bộ: evidence_ref trỏ hồ sơ `nhap_lieu_cuc_bo.py ho-so-tham-dinh`; không dùng hệ máy tính ⇒ not_applicable_reason kèm lý do.
- Người có thẩm quyền tự chạy approve_gate.py cho G5 sau khi đọc DATA_LOCK_memo và G5_QUALITY_REPORT; agent không tự phê duyệt.

Cần bác sĩ kiểm chứng.
