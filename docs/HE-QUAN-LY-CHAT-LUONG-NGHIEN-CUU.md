# Hệ quản lý chất lượng nghiên cứu (QMS) — CAPA · Khoá · Vết kiểm toán · Rủi ro · Kho tri thức · Nguyên tắc cổng

> Xây 30/11/2026 theo lệnh bác sĩ: «Xây dựng CAPA, Locking, Audit Trail, Risk Management và Knowledge Base giúp hệ
> thống nghiên cứu y khoa tự động, chuẩn hóa và có khả năng kiểm soát chất lượng.» và «Duyệt nguyên tắc các cổng …
> sự trung thực tuyệt đối và việc xác nhận chỉ là bước giúp vấn đề được thông qua». Cùng ngày: «Khi cổng chặn hãy
> thông báo, việc mở cổng, cho qua cổng là quyền quyết định của tôi».

Hệ này là lớp **kiểm soát chất lượng** đặt cạnh dây chuyền G0–G10. Nó **không** thay hợp đồng cổng
(`tools/gate_contract.py`), bộ chấm cổng cứng (`tools/gN_quality_gate.py`) hay sổ cái niêm phong
(`tools/approve_gate.py` + `runtime/approval_ledger.py`). Các lớp đó vẫn fail-closed như cũ. PASS kỹ thuật của hệ không
thay IRB, PI, thống kê viên hay phản biện thật.

## 1. Thành phần

| Thành phần | Công cụ | Làm gì | Căn cứ |
|---|---|---|---|
| Vết kiểm toán | `tools/vet_kiem_toan.py` | Sổ sự kiện **chỉ nối thêm**, mỗi sự kiện ký `prev` + băm nội dung; chuỗi gãy ⇒ không ghi tiếp; chặn PII trước khi ghi. Loại sự kiện gồm `QUYET_DINH_BAC_SI` | ICH E6(R3) 2025 (hồ sơ, dữ liệu); ALCOA+ |
| CAPA | `tools/capa.py` | Vòng đời MO → … → DONG. Bắt buộc: căn cứ kiểm được, nguyên nhân gốc ≥ 3 tầng «tại sao», khắc phục tại khâu gốc, **ít nhất một chốt máy** phòng tái diễn, đánh giá hiệu lực SAU mốc sửa; CAPA nghiêm trọng cần PI xác nhận (`xac-nhan-pi` — chỉ PI chạy); mã nguyên tắc nêu trong phạm vi phải có thật | ICH Q10 §3.2.2; ISO 9001:2015 §10.2 |
| Sổ khoá | `tools/so_khoa.py` | Chụp băm nội dung đầu ra + `gate_params` của cổng đã đạt. Đổi nội dung mà không có CAPA ⇒ **KHOÁ BỊ PHÁ**; mở khoá chỉ qua CAPA nêu đúng cổng; cổng sau phải chấm lại | ICH E6(R3) (kiểm soát thay đổi) |
| Rủi ro | `tools/so_rui_ro.py` + `qms/SO_RUI_RO_HE_THONG.json` | Sổ đề tài (`gate_params.G1.risk_register`) + sổ hệ thống RH01–RH10; mức P×I, rủi ro cao cần ≥ 2 biện pháp + CAPA; rủi ro đã xảy ra ⇒ CAPA; biện pháp phải là công cụ có thật | ICH Q9(R1) 2023 |
| Kho tri thức | `tools/kho_tri_thuc.py` | Gom bài học từ CAPA đã đóng, biên bản hội đồng, nhật ký sự cố; tra **trước** khi sửa | ICH Q10 §2.3 (quản lý tri thức) |
| Tổng quan | `tools/he_chat_luong.py --study <mã>` | Một màn hình: vết, CAPA, khoá, rủi ro, tri thức | — |
| Nguyên tắc cổng | `config/nguyen_tac_cong.json` + `tools/nguyen_tac_cong.py` | 58 nguyên tắc riêng G0–G10 (duyệt NGUYÊN VĂN 30/11) + 8 nguyên tắc chung + NTC-XN; chấm màu từng nguyên tắc từ tiêu chí sống của bộ chấm; trình ký; thông báo cổng chặn; ghi quyết định cho qua | CIOMS 2016 hướng dẫn 15–19; Helsinki 2024; ICH E6(R3) |

Hạ tầng chung: `tools/qms_chung.py` (băm, ghi nguyên tử, chặn PII — che token băm hex để không nhận nhầm số căn cước).

## 2. Luồng chuẩn khi gặp một vấn đề chất lượng

1. `kho_tri_thuc.py tim "<vấn đề>"` — đã từng gặp chưa, đã sửa ở đâu.
2. `buoc_dang_mo.py --study <mã>` — khâu nào SINH ra lỗi.
3. `capa.py mo --study <mã> --tu-tep <hồ sơ.json>` — căn cứ + ≥ 3 tầng «tại sao» + kế hoạch khắc phục tại khâu gốc.
4. Sửa tại nguồn khâu đó → chạy lại chốt của khâu → `capa.py danh-gia` (sau mốc sửa).
5. Thêm chốt máy phòng tái diễn (mục `chot_hoi_quy_bai_hoc.py` hoặc test có đột biến) → `capa.py dong`.
6. `so_khoa.py chup --ghi` khâu đã đạt → sinh lại khâu sau.

Mọi bước ghi vào vết kiểm toán.

## 3. Nguyên tắc cổng và quyền quyết định của bác sĩ

- **Nội dung đã duyệt bị ghim băm** (`BAM_DA_DUYET`). Đổi một chữ ⇒ `nguyen_tac_cong.py kiem-phu` và test đỏ cho tới
  khi bác sĩ duyệt lại.
- **Chấm màu** (`cham`): 🟢 mọi tiêu chí đạt · 🟡 chờ người xác nhận / cần xem · 🔴 có tiêu chí BLOCK · ⚪ chưa có phép
  đo hoặc chưa đo được. ⚪ **không bao giờ** là xanh. Tiêu chí chỉ phát với thiết kế đặc thù
  (`TIEU_CHI_CO_DIEU_KIEN`, vd G1-AUTO-02e cho thiết kế hỗn hợp) được ghi «không áp dụng» thay vì ⚪.
- **Trình ký** (`trinh-ky --study <mã> --cong GN`) chặn khi:
  - còn việc của agent / cổng trước chưa đạt / hội đồng treo;
  - có nguyên tắc 🔴 hoặc ⚪;
  - vết kiểm toán gãy hoặc sổ khoá đỏ;
  - còn CAPA chính/nghiêm trọng mở ở cổng này hoặc cổng trước.

  Mục **TRUNG THỰC** (sổ khoá chưa khởi tạo, chất lượng chưa đánh giá chéo) luôn in ra, không giấu.
- **Cổng chặn ⇒ thông báo** (`thong-bao [--study <mã>]`, mã 3 khi có cổng chặn): nêu cổng, lý do chặn và hai lựa chọn — hệ làm tiếp, hoặc bác sĩ cho qua.
  Báo cổng chờ ký, khâu cần hoàn thiện, và cả cổng **ĐÃ KHOÁ mà nay bị chặn** (hội đồng còn «HỎNG», khoá bị phá, CAPA mở).
  Cổng chưa tới lượt (chặn vì cổng trước) không báo riêng.
- **Mở cổng / cho qua cổng là quyền của bác sĩ.**
  - Bác sĩ nói «cho qua» trong chat ⇒ agent chỉ ghi NGUYÊN VĂN:
    ```bash
    python3 tools/nguyen_tac_cong.py cho-qua --study <mã> --cong GN --ma <mã-bác-sĩ> --loi "<nguyên văn>"
    ```
  - Lệnh này ghi sự kiện `QUYET_DINH_BAC_SI` gắn băm bộ lý do chặn. Nếu lý do chặn đổi, quyết định cũ hết hiệu lực và phải hỏi lại.
  - Agent không tự cho qua, không nới chốt.
- **Phạm vi của «cho qua»:** chỉ ở tầng trình ký nguyên tắc. Chữ ký cổng G vẫn qua `approve_gate.py` với khoá đúng vai.
  Bộ chấm `gN_quality_gate.py` vẫn fail-closed. Lệnh cho qua ở tầng này KHÔNG mở được hai lớp đó.

### Bốn nguyên tắc chưa có phép đo (⚪ — đang xây chốt)

| Mã | Nguyên tắc | Chốt cần xây |
|---|---|---|
| NTC-G2-6 | Bảo vệ bổ sung cho nhóm dễ tổn thương | G2-AUTO-12: nhóm dễ tổn thương lấy từ quần thể/tiêu chí nhận G1 (CIOMS 15–19) ⇒ hồ sơ G2 phải có mục bảo vệ tương ứng |
| NTC-G5-6 | Sai số nhập liệu được đo, không chỉ được tin | Tỉ lệ sai nhập kép so với ngưỡng khai trước |
| NTC-G6-5 | Diễn giải không nói quá | Đối chiếu khẳng định diễn giải với ước lượng + KTC |
| NTC-G7-6 | Không «spin» ở tóm tắt và kết luận | Đối chiếu tóm tắt/kết luận với kết cục chính |

Khi các chốt này chưa có, cổng tương ứng **chặn trình ký** và được thông báo cho bác sĩ.

## 4. Lệnh

```bash
python3 tools/he_chat_luong.py --study <mã>
python3 tools/nguyen_tac_cong.py kiem-phu
python3 tools/nguyen_tac_cong.py cham --study <mã> --cong G2
python3 tools/nguyen_tac_cong.py trinh-ky --study <mã> --cong G2
python3 tools/nguyen_tac_cong.py thong-bao --study <mã>
python3 tools/capa.py ds --study <mã> --mo
python3 tools/so_khoa.py kiem --study <mã>
python3 tools/so_rui_ro.py --he-thong
python3 tools/kho_tri_thuc.py tim "<vấn đề>"
```

## 5. Kiểm

- Test: `tests/test_qms_he_chat_luong_20261130.py`, `tests/test_nguyen_tac_cong_20261130.py`.
- Kiểm đột biến 50/50 bị bắt, phục hồi xanh (30/11/2026).
- Khối dạy agent sinh tự động bằng `tools/sinh_tai_lieu_trach_nhiem.py` vào 11 `dieu-phoi-gN`, `giam-khao-cong`, `dieu-phoi-nghien-cuu`.
- `tools/sinh_tai_lieu_trach_nhiem.py` (không `--ghi`) báo lệch nếu ai sửa tay.

Cần bác sĩ kiểm chứng.
