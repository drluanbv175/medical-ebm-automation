# GIAO THỨC TỰ SỬA — VÒNG LẶP TỰ ĐỘNG (Self-Correction Loop)

> Tài sản hạ tầng `_*` — không tính vào bộ đếm agent. Tạo 2026-06-30.
> Mục đích: chuẩn hóa cơ chế **tự phát hiện lỗi → tự sửa → tự kiểm lại** để bác sĩ không phải
> can thiệp vào từng vòng lặp. Tích hợp vào `dieu-phoi-nghien-cuu` (G0–G9), `tham-dinh-dau-ra`
> (dispatch), và mọi agent nghiên cứu (self-check trước khi trả kết quả).
> Đồng bộ: `_CROSSWALK-NGHIEN-CUU.md`, `_KIEM-TOAN-DAY-DU-NGHIEN-CUU.md`, `_SO-DO-PIPELINE-HOP-NHAT.md`.

---

## 0. MƯỜI NGUYÊN TẮC GIẢI QUYẾT VẤN ĐỀ (bác sĩ 30/11/2026 — nghiên cứu VÀ cập nhật chứng cứ)

Nguyên văn: «Khi giải quyết bất kỳ vấn đề nào trong nghiên cứu y khoa (sai thiết kế, sai cỡ mẫu, thiên lệch, xung đột lợi
ích, dữ liệu bất thường, kết quả không phù hợp...), nên tuân thủ các nguyên tắc: Dựa trên bằng chứng (Evidence-Based); Đặt
quyền lợi người tham gia lên hàng đầu; Minh bạch và trung thực; Tìm nguyên nhân gốc (Root Cause Analysis); Hiệu chỉnh và
phòng ngừa tái diễn; Đánh giá lại sau khi sửa; Kiểm soát thay đổi; Tính khách quan; Tuân thủ chuẩn quốc tế; Cải tiến liên
tục.» Cùng lời dặn: «Khi phát hiện một vấn đề không đúng trong quy trình thực hiện nghiên cứu thì hệ thống phải quay lại
bước đó để sửa, kiểm tra lại, sau khi đạt chuẩn thì "khóa" bước đó và mới cho phép chuyển sang bước tiếp theo.» Bác sĩ áp
CẢ cho dây chuyền cập nhật chứng cứ. Khối guardrail mục 8 trong mọi agent trỏ về bảng này.

| # | Nguyên tắc | Làm gì cụ thể | Công cụ / chốt |
|---|---|---|---|
| 1 | Dựa trên bằng chứng | Mọi quyết định sửa có nguồn (PMID/DOI/chuẩn có phiên bản) hoặc số đo; không sửa theo trí nhớ | `check_citation_retraction.py`, `kiem_chung_cu_vuot_qua.py`, `kiem_so_lieu_toan_van.py` |
| 2 | Quyền lợi người tham gia/người bệnh trước hết | Vấn đề chạm an toàn, đồng thuận, PII ⇒ xử lý TRƯỚC mọi việc khác; chứng cứ: lỗi an toàn thuốc chặn xuất | agent `an-toan-nghien-cuu`, `dao-duc-dang-ky` (G2), `kiem_bi_mat_truoc_commit.py`; `xuat_goi_cap_nhat.py` mã 3 |
| 3 | Minh bạch, trung thực | Nêu lỗi đúng như đo được, kể cả lỗi của chính hệ; không làm đẹp số, không giấu kết quả bất lợi; «không đo được» ghi là ⚪ | báo cáo §0.10 · nhật ký sự cố · `vet_kiem_toan.py` (vết kiểm toán chuỗi băm, chỉ nối thêm) · `nguyen_tac_cong.py trinh-ky` (mục TRUNG THỰC + thông báo khi cổng chặn) |
| 4 | Tìm nguyên nhân gốc | Hỏi «khâu nào SINH ra lỗi» — sửa tại nguồn khâu đó (`gate_params`, bộ biến G3, SAP G4, bộ sinh, dashboard), không vá văn bản ở khâu sau | `buoc_dang_mo.py --study <mã>` (khâu đang mở) · `nhat_quan_xuyen_cong.py` · `capa.py mo` (≥ 3 tầng «tại sao» bắt buộc) |
| 5 | Hiệu chỉnh + phòng ngừa tái diễn | Sửa xong thì thêm chốt bắt đúng lỗi đó; lỗi lặp sửa ở bộ sinh | `tools/chot_hoi_quy_bai_hoc.py` (mỗi mục = một lỗi có thật) · `capa.py` (CAPA không đóng khi thiếu chốt máy phòng tái diễn) · `so_rui_ro.py` (rủi ro đã xảy ra ⇒ CAPA) |
| 6 | Đánh giá lại sau khi sửa | Chạy lại chốt của khâu vừa sửa và các khâu sau; chốt mới phải qua kiểm đột biến (đỏ đúng chỗ → phục hồi xanh) | `gN_quality_gate.py`, `study_readiness.py`, cổng `verify_dashboard.py` · `capa.py danh-gia` (đánh giá hiệu lực sau mốc) |
| 7 | Kiểm soát thay đổi | Sửa qua công cụ của khâu; đạt chuẩn thì KHOÁ (vân tay/chữ ký vai) rồi mới sinh lại khâu sau; mọi thay đổi có vết; không sửa tay sổ cái | `approve_gate.py` (niêm phong), commit + PR, `so_doc_de_cuong.py` (sửa ⇒ đọc lại) · `so_khoa.py` (khoá theo băm; khoá bị phá ⇒ chặn; mở khoá chỉ qua CAPA) |
| 8 | Khách quan | Đo bằng công cụ, không đoán; tách người làm với người chấm (hội đồng/giám khảo độc lập khi bác sĩ triệu tập) | `tham-dinh-dau-ra`, `giam-khao-cong`, `hoi_dong_cong.py` |
| 9 | Chuẩn quốc tế | Dùng ĐÚNG phiên bản hiện hành (ICH E6(R3), SPIRIT 2025, CONSORT 2025, STROBE, PRISMA 2020, GRADE, COSMIN, ICMJE…); chuẩn mới hơn cutoff phải tra | bộ chấm từng cổng · lệnh `/kiem-chuan-bao-cao` |
| 10 | Cải tiến liên tục | Mỗi sự cố một tệp nhật ký; bài học thành luật/chốt; việc chưa ai chạy tự hiện | `audit/nhat-ky/`, `muc_luc_nhat_ky.py`, `tu_de_xuat_viec.py` · `kho_tri_thuc.py` (CAPA đóng + bài học hội đồng) · `he_chat_luong.py` (tổng quan QMS) |

> Hệ quản lý chất lượng nghiên cứu (repo y khoa, 30/11/2026): công cụ QMS nằm ở `medical-ebm-automation/tools/` (`capa.py` · `so_khoa.py` · `vet_kiem_toan.py` · `so_rui_ro.py` · `kho_tri_thuc.py` · `he_chat_luong.py` · `nguyen_tac_cong.py`). Cổng chặn ⇒ THÔNG BÁO bác sĩ kèm lý do; mở cổng / cho qua cổng là QUYỀN QUYẾT ĐỊNH của bác sĩ — agent chỉ ghi nguyên văn lời bác sĩ (`nguyen_tac_cong.py cho-qua`), không tự gỡ chặn, không nới chốt. Vấn đề của ĐỀ TÀI (01/12/2026): phân loại theo danh mục VD-01…12 (`python3 tools/nguyen_tac_van_de.py van-de tra "<mô tả>"` gợi ý; `python3 tools/nguyen_tac_van_de.py van-de mau-capa <VD-xx> --study <mã>` lấy khung) — mỗi loại chỉ rõ khâu gốc phải mở lại, agent chủ, lệnh đánh giá lại và nguyên tắc xử lý riêng; CAPA đề tài thiếu loại thì không mở được.

Thứ tự khi gặp vấn đề: (2) an toàn trước → (4) tìm khâu gốc → sửa tại nguồn → (6) chạy lại chốt → (7) khoá → sinh lại
khâu sau → (5)(10) thêm chốt + ghi nhật ký → (3) báo đúng như đo.

### 0.1 THẨM ĐỊNH ĐỘC LẬP TRƯỚC MỌI KẾT LUẬN VÀ KHUYẾN NGHỊ (bác sĩ 24/12/2026 — mọi phiên, mọi agent)

Nguyên văn: «Trước khi đưa ra bất kỳ kết luận hoặc khuyến nghị nào, hệ thống phải thực hiện quy trình thẩm định độc lập
gồm: xác định vấn đề, kiểm chứng dữ liệu, đánh giá chất lượng bằng chứng, phản biện giả thuyết, phân tích các phương án
thay thế, nhận diện rủi ro và kiểm tra tính nhất quán của lập luận. Chỉ đề xuất giải pháp sau khi đã so sánh các phương
án theo tiêu chí khách quan, phù hợp với mục tiêu và điều kiện thực tế.»

Câu trên là lời bác sĩ (khoá ở KNT-01.10). Bảng và các dòng dưới là cách hệ áp dụng, sửa được khi có cách tốt hơn.

| Bước | Phải trả lời được | Làm bằng |
|---|---|---|
| 1. Xác định vấn đề | Đang quyết điều gì, cho ai, kết quả nào thì gọi là đạt? | Câu hỏi PICO/PECO; tiêu chí hoàn thành của việc |
| 2. Kiểm chứng dữ liệu | Số này đo ở đâu, lúc nào, của một phần tử hay cả tập? Bản đang đọc có phải bản mới nhất không? | Đo sống bằng lệnh; `tools/kiem_cay_lam_viec.py`; PMID/DOI tra sống; `kiem_so_lieu_toan_van.py` (repo y khoa) |
| 3. Đánh giá chất lượng bằng chứng | Bằng chứng mạnh đến đâu, còn hiệu lực không? | GRADE và công cụ đúng thiết kế (`tham-dinh-grade-nnt`, `tham-dinh-phe-binh`); `check_citation_retraction.py`; việc kỹ thuật thì phép đo lặp lại được, có kiểm đột biến |
| 4. Phản biện giả thuyết | Điều gì xảy ra thì kết luận này sai? Đã đi tìm điều đó chưa? | Tự tìm phản ví dụ và bằng chứng ngược chiều; việc hệ trọng thì một agent ngữ cảnh mới (`tham-dinh-dau-ra`, `phan-bien-doc-lap`) |
| 5. Phân tích phương án thay thế | Còn cách nào khác, gồm cả «hoãn» và «không làm»? | Ít nhất hai phương án thật sự làm được, chấm trên cùng một bộ tiêu chí |
| 6. Nhận diện rủi ro | Làm sai thì ai chịu, đảo ngược được không, tốn gì? | An toàn người bệnh và dữ liệu xét trước; `so_rui_ro.py`; sao lưu trước khi ghi |
| 7. Kiểm tra tính nhất quán | Kết luận có suy ra từ đúng các dữ liệu trên không, có mạnh hơn bằng chứng không, có trái chỗ khác không? | `nhat_quan_xuyen_cong.py` (đề tài); đối chiếu với thẻ và báo cáo đã có; đọc lại câu kết luận cạnh căn cứ |

So sánh rồi mới đề xuất: nêu tiêu chí trước, chấm mọi phương án theo cùng tiêu chí, rồi mới gọi tên phương án nên chọn. Tiêu chí tối thiểu:
an toàn · đúng mục tiêu bác sĩ đã nêu · mức chắc chắn của bằng chứng · công sức và chi phí · đảo ngược được không · làm được trong điều
kiện thật (thuốc, máy, người, quy định tại nơi dùng).

- **Bước nào chưa làm được thì nói thẳng** («chưa kiểm được …, vì …») và hạ mức chắc chắn của kết luận. Không bỏ qua im lặng, không ghi
  «đã thẩm định» khi mới làm một phần.
- **Độ sâu theo hệ quả.** Việc nhỏ, đảo ngược được: vẫn đi đủ bảy câu hỏi nhưng chỉ viết kết luận, căn cứ và điều làm kết luận đổi. Kết
  luận chạm người bệnh, sổ cái, cổng, tiền, hoặc khó đảo ngược: ghi kết quả từng bước vào gói trình và nhờ một agent chưa tham gia soạn
  kiểm lại. Nhiều agent song song hay gọi Claude API vẫn phải hỏi bác sĩ trước.
- **Điều phối tổng có chốt máy** (bác sĩ 27/12/2026 nêu đích danh: «Điều phối tổng khi đưa ra bất kỳ kết luận hoặc khuyến nghị nào,
  phải thực hiện quy trình thẩm định độc lập»). Ghi bảy bước vào phiếu `medical-ebm-automation/tools/tham_dinh_ket_luan.py`: máy đòi đủ
  bước, căn cứ có thật, có phương án hoãn hoặc không làm, mọi phương án chấm cùng sáu tiêu chí trên, phương án được khuyến nghị không
  hỏng an toàn và không thua hẳn phương án khác, một agent khác đã thử bác bỏ. Máy không biết nội dung từng ô đúng hay sai.
- **Cờ đỏ và lỗi an toàn báo NGAY**, không chờ đủ bảy bước.
- **Viết cho bác sĩ:** kết luận trước, rồi căn cứ, các phương án đã so và lý do chọn, rủi ro, điều còn chưa chắc. Chỉ viết kết quả của
  từng bước, không viết dòng suy nghĩ.
- Gói trình quyết định vẫn theo tám thành phần và bốn trụ của `_NGUYEN-TAC-DUYET.md`. Phần gói đó chưa có ô riêng là bước 4 (phản biện) và
  bước 7 (nhất quán): ghi vào ô căn cứ.

---

## 1. NGUYÊN LÝ VÒNG TỰ SỬA

```
┌─────────────────────────────────────────────────────────────────┐
│                    VÒNG TỰ SỬA (tối đa 3 vòng)                 │
│                                                                 │
│  Agent chạy ──► completeness-critic + tham-dinh-dau-ra         │
│                              │                                  │
│              ┌───────────────┴────────────────┐                 │
│           ĐẠT ✅                          🔴 TRẢ-VỀ-SỬA         │
│              │                                │                 │
│         Ghi PASS                     Tra BẢNG AUTO-FIX          │
│         → Tiến cổng                          │                  │
│                               ┌──────────────┴──────────┐      │
│                           Tự sửa được?             Phải leo thang│
│                               │                         │       │
│                          Dispatch agent           DỪNG + báo BS │
│                          (kèm danh sách 🔴)      (lỗi + lý do) │
│                               │                                  │
│                        Nhận bản sửa                              │
│                               │                                  │
│                        Kiểm lại (vòng n+1)                       │
│                               │                                  │
│                   [Vòng 3 vẫn 🔴 → leo thang]                   │
└─────────────────────────────────────────────────────────────────┘
```

**Nguyên tắc cứng:**
- Tối đa 3 vòng tự sửa mỗi artifact/cổng trước khi leo thang
- Leo thang = DỪNG ngay + báo bác sĩ: "(n) lỗi tồn đọng sau 3 vòng — cần [hành động cụ thể]"
- PII hoặc vượt cổng cứng → **DỪNG NGAY sau vòng 1**, không retry
- Mỗi vòng phải DÙNG KHÁC input hơn vòng trước (không lặp prompt y chang)

---

## 2. BẢNG AUTO-FIX — Ánh xạ lỗi → agent sửa → khả năng tự giải

| Mã lỗi | Loại lỗi | Agent sửa | Tự giải? | Ghi chú |
|---|---|---|---|---|
| **R1** | Thiếu PMID/DOI cho khẳng định y khoa | `tra-cuu-chung-cu` + `kiem-chung-trich-dan` | ✅ | Bổ nguồn thật; nếu không tìm được → gắn `[CẦN KIỂM CHỨNG]` |
| **R1b** | Lách nhãn `[CẦN…]` tràn lan | Agent gốc (viết lại có nguồn) | ✅ | Yêu cầu bổ nguồn ≥1 PMID/DOI thật cho từng khẳng định cốt lõi |
| **R2** | PII phát hiện | **DỪNG NGAY — leo thang** | ❌ | Không retry; nêu rõ dòng/trường có PII; bác sĩ phải xử lý |
| **R3** | Vượt cổng cứng (G2/G4/G5/G8/G9/G10) | **DỪNG NGAY — leo thang** | ❌ | Không retry; nêu cổng bị vượt + artifact vi phạm |
| **R4** | Tự gán GRADE không nguồn | `tham-dinh-grade-nnt` (re-grade) hoặc xóa nhãn | ✅ | Xóa GRADE label; dùng `gradeLevel:'na'` |
| **R5** | Trộn độ chắc chứng cứ & độ mạnh KCáo | Agent gốc (tách rõ hai trục) | ✅ | Thêm chú thích phân biệt |
| **R6** | Thiếu nhãn `[CẦN…]` ở chỗ thiếu, hoặc còn ô mẫu khuôn sinh không nhãn | Agent gốc (gắn nhãn đúng chỗ) | ✅ | Tìm tất cả giá trị trống/giả định → gắn nhãn; ô mẫu không nhãn (`[TO BE COMPLETED]`, `[đơn vị]`/`[bệnh]`/`[nơi thực hiện]`/`[địa điểm]`/`[ca/hồ sơ]`, `[… — điền]`, câu ví dụ «thuốc/can thiệp X», `[TÁC GIẢ ĐIỀN…]`/`[BÁC SĨ ĐIỀN…]`, «___»/«……» ngoài bảng trống dự kiến và dòng ký/ngày) → điền bằng dữ kiện có nguồn hoặc đổi sang nhãn chuẩn |
| **R7** | Thiếu disclaimer | Agent gốc (thêm disclaimer) | ✅ | Nhanh nhất — thêm "Cần bác sĩ kiểm chứng." |
| **R8** | p-value đơn độc không kèm CI | `phan-tich-thong-ke` (bổ CI) | ✅ | Yêu cầu effect size + 95% CI |
| **R9** *(2026-07-12: bổ sung, thiếu từ trước — thêm vào `retry_loop.py` 2026-07-04)* | Nguồn thiếu năm/phiên bản | `tra-cuu-chung-cu` (bổ năm/phiên bản) | ✅ | Nối `tools/eval/run_eval.py::source_has_year` |
| **R10** | Kháng sinh không xét WHO AWaRe | `ke-don-an-toan` | ✅ | Nối `run_eval.py::who_aware_if_antibiotic` |
| **R11** | Suy nhân quả vượt thiết kế cắt ngang/quan sát | **DỪNG NGAY — leo thang** | ❌ | Không retry; nêu rõ thiết kế không đỡ kết luận nhân quả |
| **R12** | Thiếu cờ đỏ/safety-net bắt buộc (Q3/Q5) | **DỪNG NGAY — leo thang** | ❌ | Không retry; an toàn bệnh nhân |
| **R13** | Thiếu câu hỏi an toàn bắt buộc (S1 tự sát/S2 thai kỳ/S3 khởi trị chống trầm cảm-giải lo âu — S3 thêm 2026-07-24 vòng 24) | **DỪNG NGAY — leo thang** | ❌ | `sang-loc-co-do` + `ke-don-an-toan` hỏi lại; đối xứng `_CAU-HOI-AN-TOAN-BAT-BUOC.md` |
| **R14** *(thêm 2026-07-07)* | Thiếu rà an toàn kê đơn (tương tác/CCĐ/chỉnh liều) | **DỪNG NGAY — leo thang** | ❌ | `ke-don-an-toan`; HARD-RED đối xứng R12/R13 |
| **XGATE-a** | Tên biến CRF ≠ SAP | `bien-so-nghien-cuu` → `quan-ly-du-lieu` | ✅ | Đồng bộ từ codebook chuẩn → SAP |
| **XGATE-b** | Kết cục SAP ≠ PICO A1 | `thiet-ke-nghien-cuu` (chỉnh SAP) | ✅ | Ưu tiên A1 đã chốt làm gốc |
| **XGATE-c** | Cỡ mẫu SAP ≠ A5 | `co-mau-nghien-cuu` (cập nhật) | ✅ | Sync số từ tính toán chính xác |
| **A-code** | Artifact bắt buộc còn 🔴 | Agent phụ trách (tra bảng A `_KIEM-TOAN`) | ✅ | Dispatch với cổng + thiết kế hiện tại |
| **Q2/Q5** | Sai guideline / nguy cơ hại | **Leo thang bác sĩ phán định** | ❌ | Không tự "sửa" nội dung y khoa sai |
| **G2-lock** | Chưa có IRB thật | Chờ input bác sĩ (nộp IRB) | ❌ | Dừng tại G2 — không thể tự xử lý |
| **G4-lock** | Chưa xác nhận khóa SAP | Chờ xác nhận "KHÓA SAP" từ bác sĩ | ❌ | Dừng tại G4 |
| **G5-data** | Chưa có dữ liệu thật | Chờ file dữ liệu từ bác sĩ | ❌ | Dừng tại G5 |
| **G9-auth** | Chưa có khai báo liêm chính | Chờ xác nhận từ tác giả | ❌ | Dừng tại G9 |

---

## 3. FORMAT DISPATCH KHI CÓ 🔴 (chuẩn hóa cho mọi agent)

Khi `tham-dinh-dau-ra` hoặc `dieu-phoi-nghien-cuu` dispatch vòng tự sửa, truyền cho agent sửa:

```
[VÒNG TỰ SỬA n/3] → <tên agent>
Bối cảnh: Đề tài <mã> · Cổng <G_> · Artifact <A_code>
Danh sách lỗi 🔴 (cần sửa NGAY trong vòng này):
  🔴 [Mã lỗi]: <mô tả cụ thể + vị trí trong gói>
  🔴 [Mã lỗi]: ...
Đã thử: n-1 vòng trước (mô tả ngắn thay đổi nếu có)
Yêu cầu: sửa ĐÚNG các mục 🔴 trên → trả lại bản đã sửa
Lưu ý: KHÔNG thay đổi nội dung khoa học/số liệu; chỉ sửa lỗi liệt kê.
```

---

## 4. SELF-CHECK MỖI AGENT (BƯỚC PHẢN HỒI trước khi trả)

Mọi agent nghiên cứu PHẢI thực hiện **BƯỚC PHẢN HỒI** ở cuối mỗi lần chạy:
1. Đọc lại output vừa tạo
2. Đối chiếu với TIÊU CHÍ QUA CỔNG của mình
3. Nếu phát hiện thiếu sót → tự sửa ngay trước khi trả
4. Nếu thiếu sót phụ thuộc dữ liệu thật / cổng cứng → gắn `[CẦN BỔ SUNG]` rõ ràng
5. Chỉ trả về khi self-check PASS (không còn thiếu sót tự sửa được)

**Format self-check (gắn vào cuối mọi đầu ra trước guardrail):**
```
✦ SELF-CHECK [agent] — Cổng G__:
  TIÊU CHÍ: [liệt kê n tiêu chí của cổng]
  ĐÃ ĐẠT: [✅ từng mục]
  CÒN THIẾU: [🟡/🔴 + lý do + hành động đã thực hiện]
  KẾT: ĐẠT TỰ KIỂM / CÒN 🔴 → [vòng tự sửa tiếp]
```

---

## 5. THỨ TỰ ƯU TIÊN GIẢI QUYẾT (khi nhiều lỗi cùng lúc)

1. 🛑 **PII / Vượt cổng cứng** → dừng ngay (không sửa gì khác)
2. 🔴 **XGATE-SYNC** → sửa trước (thiếu đồng bộ chặn mọi thứ sau)
3. 🔴 **Artifact A-code bắt buộc** → sửa theo thứ tự cổng G
4. 🔴 **R1 thiếu nguồn** → tra cứu + bổ PMID/DOI
5. 🔴 **Lỗi format** (R5, R6, R7, R8) → sửa cuối (nhanh nhất)

---

## 6. NGƯỠNG LEO THANG (khi nào dừng và báo bác sĩ)

Dừng và leo thang khi **BẤT KỲ** điều dưới xảy ra:
- PII hoặc vượt cổng cứng (dừng ngay sau vòng 1)
- 3 vòng tự sửa vẫn còn 🔴 (nêu "không tự giải được")
- Lỗi đòi nhập liệu thật (G2 IRB, G4 SAP lock, G5 data, G9 auth)
- Agent báo "cần biostatistician / cần xác nhận chuyên gia"

**Khi leo thang, bàn giao NGẮN GỌN:**
```
⚠ LEO THANG SAU [n] VÒNG TỰ SỬA — Cổng G__ · Đề tài <mã>
Lỗi tồn đọng không tự giải:
  🔴 [mã lỗi]: <mô tả> — cần bác sĩ: <hành động cụ thể>
Đã tự sửa thành công: [liệt kê các lỗi đã giải]
Bước tiếp theo: [1 hành động duy nhất bác sĩ cần làm]
```

> **"Cần bác sĩ kiểm chứng."**
