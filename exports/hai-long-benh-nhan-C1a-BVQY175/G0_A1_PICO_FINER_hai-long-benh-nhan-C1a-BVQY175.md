# A1 — CÂU HỎI NGHIÊN CỨU & PICO | hai-long-benh-nhan-C1a-BVQY175
> Tạo tự động: 2026-12-22 02:50 | Dựng lại văn bản từ lượt tra PubMed thật ngày 2026-10-14 (không tra lại)
> PICO, giả thuyết và FINER ĐÃ được PI chốt — PHẦN 1/1b/2 hiển thị giá trị đã chốt (chỉ đọc); khung soạn lần đầu được ẩn.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study hai-long-benh-nhan-C1a-BVQY175`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (đã chốt — chỉ đọc)

> **Đã ghi trong `study_meta.json → gate_params.G0`** — PI chốt lúc 2026-12-15T14:06:47+07:00 (vai PI; dấu vân tay lúc chốt 362676924e4e9433). Khối này CHỈ ĐỌC; khung bên dưới chỉ dùng khi soạn lần đầu.
>
> - **P — Quần thể:** Người bệnh ngoại trú từ đủ 18 tuổi trở lên (kể cả phụ nữ mang thai), đủ sức khỏe và năng lực nhận thức/ngôn ngữ để trả lời, đã cơ bản hoàn thành quy trình khám tại Khoa Khám bệnh C1a, Trung tâm Khám bệnh và Điều trị theo yêu cầu C1, Bệnh viện Quân y 175, và đồng ý tham gia tự nguyện (mục 4.3.1 đề cương)
> - **I/E — Can thiệp/phơi nhiễm:** Không có can thiệp — nghiên cứu quan sát. Phơi nhiễm trung tâm của Mục tiêu 2 là thời gian chờ khám đo theo mốc HIS/eHospital, báo hiệu ứng theo mỗi 15 phút chờ thêm (mục 4.6.3 đề cương)
> - **C — So sánh:** Không có nhóm so sánh ngoài — thiết kế mô tả cắt ngang có phân tích; Mục tiêu 2 so sánh giữa các mức phơi nhiễm trong cùng một mẫu
> - **O — Kết cục chính:** G1 — mức hài lòng chung, hỏi trực tiếp (biến SHLNBChung_TrucTiep)
> - **Thang/công cụ đo kết cục chính:** Thang thứ hạng Likert 5 mức (1 = Rất không hài lòng ... 5 = Rất hài lòng); phân tích chính bằng hồi quy logistic thứ tự proportional odds, báo tỷ số chênh chung hiệu chỉnh kèm KTC 95%
> - **Thời điểm đo:** Đo một lần, ngay sau khi người bệnh cơ bản hoàn thành quy trình khám trong cùng lần khám
> - **Loại câu hỏi:** descriptive
> - **Loại kiểm định:** descriptive
> - **H0:** Ở người bệnh ngoại trú Khoa C1a, sau hiệu chỉnh các biến gây nhiễu đã khoá theo DAG (SAP §5), thời gian chờ khám theo mốc HIS (mỗi 15 phút) không liên quan với mức hài lòng chung G1: OR chung = 1.
> - **H1:** OR chung khác 1 (kiểm định hai phía, alpha = 0,05).
> - **Chiều kỳ vọng:** Chờ lâu hơn liên quan với G1 thấp hơn: OR chung cho mức G1 cao hơn, mỗi 15 phút chờ thêm, < 1 (Quyen 2021, PMID 34017606 — ngoại trú Việt Nam, bằng chứng gián tiếp).

**Topic đề tài:** Sự hài lòng của bệnh nhân trong hoạt động khám chữa bệnh tại Khoa Khám bệnh theo yêu cầu, bệnh viện quân y tuyến cuối
**Truy vấn PubMed:** `("Patient Satisfaction"[Mesh] OR satisf*[tiab] OR "patient experience"[tiab]) AND ("Outpatients"[Mesh] OR "Ambulatory Care"[Mesh] OR outpatient*[tiab] OR ambulatory[tiab]) AND ("Vietnam"[Mesh] OR vietnam*[tiab] OR "viet nam"[tiab])`

> Sửa PICO thì sửa `study_meta.json → gate_params.G0` rồi PI chốt lại (G0-HUMAN-07).

---

## PHẦN 1b — GIẢ THUYẾT (đã chốt — chỉ đọc)

> H0, H1, loại kiểm định và chiều kỳ vọng đã ghi ở khối PHẦN 1 (`gate_params.G0`).

---

## PHẦN 2 — KIỂM FINER (đã chốt — chỉ đọc)

- **F — Khả thi:** ĐẠT CÓ ĐIỀU KIỆN — các việc còn mở, phải xong trước khi thu thập dữ liệu: dry-run F1–F5 chưa chạy (đúng người thứ k_h từ 80%, đồng ý từ 60%, ghép HIS từ 90%); lưu lượng/hệ số biến thiên theo tầng từ HIS chưa có; nhân lực ngoài khoa (điều tra viên, tổ mở hòm, tổ mã hoá ý kiến mở) chưa ấn định (đề cương §4.4.2, §6.1).
- **I — Có giá trị khoa học:** ĐẠT — thời gian chờ và thủ tục là lĩnh vực hài lòng thấp lặp lại ở người bệnh ngoại trú Việt Nam (PMID 32584904; PMID 31703089) và người chờ lâu hơn ít hài lòng hơn (PMID 34017606).
- **N — Tính mới:** ĐẠT ở mức «nhân rộng có kiểm chứng» — KHÔNG mới về chủ đề: đã có khảo sát hài lòng tại khoa khám theo yêu cầu (doi:10.52163/yhc.v67icd5.5018; doi:10.51298/vmj.v540i1.10302) và tại bệnh viện quân y (doi:10.52163/yhc.v64i1.573); mới ở bối cảnh Khoa C1a và ở cách đo trong phạm vi đã tra (lượt tìm nhắm đúng 2026-10-17): gắn hài lòng với thời gian chờ lấy từ mốc HIS (thời gian chờ từ HIS đơn thuần đã có — PMID 28690831; PMID 29915440) và ICC theo bàn khám trong một khoa (đa mức cấp cơ sở y tế/tỉnh đã có — PMID 34017606); điều kiện hội đồng (DP-G0-2) ĐÃ THOẢ: doi:10.55401/y8fmp830 thu thời gian chờ bằng phỏng vấn trực tiếp qua bộ câu hỏi tự soạn, không lấy từ HIS (đọc toàn văn mục 2.2 ngày 2026-10-17).
- **E — Đạo đức:** ĐẠT CÓ ĐIỀU KIỆN — rủi ro đã cân nhắc, xử lý theo đề cương: riêng tư ở khâu ghép mốc HIS (khử định danh có kiểm soát, bảng ghép do CNTT/QLCL giữ, huỷ trong 30 ngày), xung đột lợi ích cơ cấu khi nhóm nghiên cứu thuộc khoa được đánh giá, áp lực chiều lòng tại chỗ; chưa có phê duyệt Hội đồng Y đức (đề cương §4.11, §4.11.1). Chỉ thu thập dữ liệu sau khi Hội đồng Y đức phê duyệt.
- **R — Liên quan thực hành:** ĐẠT — kết quả dùng trực tiếp cho cải tiến chất lượng của Trung tâm C1/Khoa C1a; đo lường hài lòng là yêu cầu thường quy của quản lý chất lượng bệnh viện (QĐ 56/QĐ-BYT 2024, theo đề cương §1 và §3.2.1).

**Thông tin máy (từ PubMed thật):** mức bằng chứng TRUNG BÌNH — có 1 SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan); SR/MA 1 · RCT 1 · guideline 0 · quan sát 15; năm mới nhất 2025; sau sàng lọc (G0-T3): Sau sàng lọc (mọi nhánh của truy vấn G0 + nguồn bổ sung): bằng chứng liên quan TRỰC TIẾP đều là khảo sát cắt ngang tại Việt Nam (vd PMID 42625778; PMID 42582692; PMID 36613075). SR/MA duy nhất (PMID 22336833) và RCT duy nhất (PMID 29980547) của nền G0 là lạc đề; hai tổng quan hệ thống liên quan ở bối cảnh khác (PMID 32992600 Trung Quốc; PMID 40995744 Ethiopia). Trong phạm vi đã tra chưa thấy RCT hay tổng quan hệ thống về hài lòng người bệnh ngoại trú tại Việt Nam. Dòng «TRUNG BÌNH — có 1 SR/MA» của A1 tính theo số hit, không theo sàng lọc..

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-10-14)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("Patient Satisfaction"[Mesh] OR satisf*[tiab] OR "patient experience"[tiab]) AND ("Outpatients"[Mesh] OR "Ambulatory Care"[Mesh] OR outpatient*[tiab] OR ambulatory[tiab]) AND ("Vietnam"[Mesh] OR vietnam*[tiab] OR "viet nam"[tiab])`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
Nguồn: `G0_TONG_HOP_BANG_CHUNG_hai-long-benh-nhan-C1a-BVQY175.json` — soạn bởi `tong-quan-y-van (agent, theo biên bản G0-DG-20261007T182841-0b213597); bổ sung 2026-10-11 theo biên bản BD-G0-T2: 9 DOI trong nước (Crossref); cập nhật 2026-10-14 sau lượt chạy lại G0 với chuỗi PubMed mới (BD-G0-T2 việc 4): sàng 8 PMID mới của nền, chuyển 40623792 sang nguồn bổ sung, thêm 2 bài mốc gián tiếp — Claude soạn trực tiếp, chưa qua đánh giá chéo; cập nhật 2026-10-17 theo biên bản DP-G0-2 (G0-TB-20261017T100650-0c046ac2): thêm 5 nguồn bổ sung từ lượt tìm nhắm đúng — Claude soạn trực tiếp, chưa qua đánh giá chéo; cập nhật 2026-10-17 theo biên bản G0-DG-20261017T100649-43a39c66 (RQ2–RQ5, RQ8): sàng nhánh KHÔNG lọc, sửa câu tự mâu thuẫn, ghi chú mâu thuẫn nội tại doi:10.52163/yhc.v64i6.841, thêm mức bằng chứng sau sàng lọc — Claude soạn trực tiếp, chưa qua đánh giá chéo` ngày 2026-10-17 (đọc tiêu đề + tóm tắt PubMed (connector PubMed, 2026-10-10) — chưa đọc toàn văn; 9 DOI trong nước (bổ sung 2026-10-11): đọc tiêu đề + tóm tắt Crossref — chưa đọc toàn văn; 8 PMID nền mới (2026-10-14): đọc tiêu đề + tóm tắt Europe PMC — chưa đọc toàn văn; 5 nguồn bổ sung 2026-10-17 (lượt tìm nhắm đúng, §7 G0_TIM_BO_SUNG_PRISMA_S): đọc tiêu đề + tóm tắt; PMID 32244937 đọc toàn văn PMC (CC BY 4.0); doi:10.55401/y8fmp830 đọc toàn văn mục 2.2 ngày 2026-10-17 qua Chrome của bác sĩ theo yêu cầu trực tiếp — tạp chí không công bố chính sách bản quyền/AI, áp uỷ quyền thường trực 2026-10-04; không lưu bản sao; nhánh KHÔNG lọc (13 PMID bộ lọc đã loại + 2 bản ghi vượt trần) sàng 2026-10-17: đọc tiêu đề + tóm tắt PubMed qua connector; 2026-12-14 (CAPA-20261214-02): phân xử kiểm máy toàn văn — doi:10.55401/y8fmp830 xếp lại gián tiếp (công cụ chỉ đo hài lòng về thời gian chờ); 2026-12-15 (CAPA-20261214-02): phân xử lượt kiểm máy API 15/12 — PMID 10948789 (mục 31) và hai bản ghi cùng kiểu lý do loại chỉ theo nơi chốn (PMID 31013464, 28558740) dời sang nguồn bổ sung, gián tiếp (khái niệm gần: chất lượng, trải nghiệm chăm sóc theo góc nhìn người bệnh, bối cảnh Hoa Kỳ — không dùng làm căn cứ của tong_hop); PMID 35880766 ghi lại lý do loại theo khái niệm; 2026-12-16 (CAPA-20261216-01): đối chiếu TOÀN BỘ nhãn mức liên quan với sổ bản ghi nguồn có câu neo lập mù (nguon_g0/BAN_GHI_NGUON_G0_hai-long-benh-nhan-C1a-BVQY175.json) — 6 nhãn lệch thang 18/11 + 21/11 do bác sĩ phân xử 2026-12-16 («Duyệt theo đề xuất»): PMID 32992600, 40995744, 39944421, 16162387 → trực tiếp; doi:10.52163/yhc.v64i6.841 → gián tiếp; PMID 40295132 giữ gián tiếp, đổi lý do; 2026-12-16 (CAPA-20261216-01, lượt kiểm máy Claude API G0-T3/T4 mục 28, bác sĩ «Duyệt mục 28»): doi:10.51298/vmj.v540i1.10302 → gián tiếp (tiêu chuẩn chọn trong toàn văn: chỉ người có chỉ định cận lâm sàng); bản ghi nguồn sửa quan_the → con kèm câu neo tiêu chuẩn chọn/loại trừ; 2026-12-21 (CAPA-20261221-01, luật N5, bác sĩ «Duyệt A — mở CAPA, sửa (Khuyến nghị)»): PMID 39944421 và doi:10.38148/jhds.0706skpt23-064 → gián tiếp (câu tiêu chuẩn chọn trong toàn văn thu hẹp quần thể); bản ghi nguồn sửa quan_the → con kèm câu neo tiêu chuẩn; 2026-12-22 (CAPA-20261221-01, lượt kiểm máy Claude API G0-T3/T4 2026-12-22 phiếu số 30, phân xử máy đúng — trình bác sĩ): PMID 40995744 → gián tiếp (định nghĩa quần thể PECOS trong toàn văn gồm cả người chăm sóc và cha mẹ trẻ, không có số riêng cho người bệnh người lớn tự trả lời); bản ghi nguồn sửa quan_the → rong_khong_so_rieng kèm câu neo). **ĐỀ XUẤT — PI duyệt.**

| PMID | Thiết kế thật | Liên quan | Tóm tắt | Ghi chú |
|---|---|---|---|---|
| 34445940 | Cắt ngang, 3 bệnh viện Hà Nội (n=108), hồi quy tuyến tính đa biến | trực tiếp | 23,2% hoàn toàn hài lòng chung; người bệnh ngoại trú, ở tỉnh khác, dùng dịch vụ theo yêu cầu, không đủ khả năng chi trả có mức hài lòng thấp hơn; tỷ lệ hài lòng thấp nhất là với giá dịch vụ (13,0%). | — |
| 36439278 | Cắt ngang, một phòng khám đa khoa Hà Nội (n=301), kiểm định thang đo (EFA, Cronbach) | trực tiếp | Hài lòng chung 53,5%; 5 nhân tố (cơ sở vật chất, kết quả dịch vụ, minh bạch thông tin–thủ tục, tiếp cận, giao tiếp nhân viên y tế), Cronbach's α > 0,9; người có BHYT hài lòng cao gấp 3,5 lần (KTC 95% 1,9–6,2). | — |
| 36613075 | Cắt ngang, 3 trạm y tế xã tỉnh Tuyên Quang (n=300; 100 người/trạm) | trực tiếp | Hài lòng của người dân với cơ sở vật chất, chuyên môn và thái độ nhân viên trạm y tế xã đối với người bệnh ngoại trú sau chương trình nâng cao năng lực — đo hài lòng người bệnh ngoại trú theo cơ sở vật chất, chuyên môn, thái độ (tương ứng các lĩnh vực của đề tài); trạm y tế xã là khác bối cảnh (toàn văn PMC9819934, Methods: 300 người, 100 người mỗi trạm). | — |
| 16307633 | Khảo sát cắt ngang, 11 trung tâm y tế cộng đồng tại Mỹ (n=2715) | gián tiếp | Người nhập cư gốc Hoa và Việt hạn chế tiếng Anh: so sánh giao tiếp và đánh giá lượt khám khi có phiên dịch với khi bác sĩ nói cùng ngôn ngữ. | Khác quần thể và bối cảnh — rào cản ngôn ngữ của người nhập cư tại Mỹ không áp dụng cho đề tài. |
| 26683779 | Quan sát hồi cứu: khảo sát trải nghiệm gửi thư liên kết dữ liệu bệnh án điện tử, một tổ chức ngoại trú đa chuyên khoa ở Bắc California (2010–2014) | gián tiếp | So sánh thời gian chờ người bệnh tự báo, thời gian chờ ghi trong bệnh án điện tử và mức hài lòng với thời gian chờ theo chủng tộc/sắc tộc — cùng lĩnh vực thời gian chờ, khác bối cảnh (Mỹ). | — |
| 31703089 | Cắt ngang, 8 phòng khám ngoại trú HIV ở Hà Nội và Nam Định (n=1133), hồi quy Tobit + mô hình hỗn hợp | gián tiếp | Lĩnh vực «chất lượng và thuận tiện dịch vụ» (thời gian chờ, thủ tục hành chính) có tỷ lệ hoàn toàn hài lòng thấp nhất; phòng khám tuyến tỉnh liên quan nghịch với hài lòng chung so với tuyến trung ương. | — |
| 32584904 | Cắt ngang, Bệnh viện Tim Hà Nội (n=600, nội trú + ngoại trú), hồi quy Tobit | gián tiếp | Ở ngoại trú, lĩnh vực «thời gian chờ» có điểm thấp nhất (76,6 ± 8,2); người không có BHYT có điểm hài lòng cao hơn người có BHYT. | — |
| 16148334 | Khảo sát qua điện thoại (n=89), Hoa Kỳ | không liên quan | Nhu cầu sức khoẻ tâm thần của bạn đời cựu binh chiến tranh Việt Nam mắc PTSD. | Khớp chữ «Vietnam» trong truy vấn, khác hẳn chủ đề. |
| 22336833 | Tổng quan hệ thống Cochrane (2012) | không liên quan | Hiệu quả của chi trả theo kết quả thực hiện lên cung ứng dịch vụ và kết cục sức khoẻ ở nước thu nhập thấp–trung bình. | Khác chủ đề — cơ chế tài chính cho cơ sở/nhân viên y tế, không phải khảo sát hài lòng người bệnh. |
| 29605829 | Cắt ngang có nhóm so sánh, 4 phòng khám ngoại trú TP.HCM (n=180) | không liên quan | Người sống với HIV được chăm sóc tại nhà có điểm chất lượng sống WHOQOL-BREF cao hơn. | Khác kết cục — chất lượng sống, không phải hài lòng với dịch vụ khám. |
| 29980547 | Thử nghiệm ngẫu nhiên thí điểm, mù người tham gia và người đánh giá (n=48) | không liên quan | Vật lý trị liệu thích ứng văn hoá cho đau cơ xương khớp mạn ở người tự nhận là Mandaean, Assyria hoặc Việt. | Khác chủ đề — can thiệp vật lý trị liệu, không phải hài lòng với dịch vụ khám ngoại trú. |
| 33342367 | Cắt ngang, 3 cơ sở điều trị methadone TP.HCM (n=450) | không liên quan | Mức tuân thủ điều trị methadone và yếu tố liên quan ở người bệnh ngoại trú. | Khác chủ đề — tuân thủ điều trị, không phải hài lòng với dịch vụ khám. |
| 40726017 | Phân tích lặp 8 vòng khảo sát hộ gia đình (VHLSS 2006–2020), mô hình logit đa mức | không liên quan | Người có BHYT ở nông thôn dịch chuyển dần từ trạm y tế xã sang bệnh viện công tuyến trên và cơ sở tư nhân — bối cảnh áp lực lên khoa khám bệnh viện; không đo hài lòng. | Khác khái niệm chính — lựa chọn nơi khám (VHLSS 2006–2020), không đo hài lòng hay thời gian chờ (toàn văn PMC12579517, phần hạn chế); sửa từ «gián tiếp» theo CAPA-20261214-01. |
| 40771771 | Cắt ngang mô tả (n=460), hồi quy logistic đa danh | không liên quan | Chủ đề tư vấn ưa thích của người bệnh ĐTĐ type 2 ngoại trú (dinh dưỡng–lối sống 49%). | Đo sở thích nội dung tư vấn, không đo hài lòng với dịch vụ khám. |
| 41162961 | Nghiên cứu triển khai CÓ CAN THIỆP, tiến cứu, một trung tâm (đánh giá trước–sau) — bộ lọc PubMed xếp nhầm vào nhánh quan sát | không liên quan | 210 người bệnh ĐTĐ type 2 cao tuổi ngoại trú; hài lòng với dịch vụ dược lâm sàng 95,2% — đo hài lòng với MỘT dịch vụ can thiệp, không phải hài lòng với khám ngoại trú. | Khác khái niệm chính — hài lòng với dịch vụ dược lâm sàng của dược sĩ, không phải hài lòng với khám ngoại trú (PMC12574245, Abstract); sửa từ «gián tiếp» theo CAPA-20261214-01. |
| 7612579 | Theo dõi tiến cứu một nhóm phẫu thuật (n=69, 1987–1990) | không liên quan | Kết quả dài hạn phẫu thuật Swenson điều trị bệnh Hirschsprung ở trẻ em Việt Nam. | Khác chủ đề — «out-patient» chỉ là lịch tái khám sau mổ. |

**Nguồn bổ sung ngoài truy vấn G0** (kèm cách tìm — PRISMA-S):

> Thêm/bớt nguồn bổ sung làm đổi dấu vân tay G0 ⇒ xác nhận G0 cũ hết hiệu lực, PI chốt lại (G0-HUMAN-07). Bài lạc đề của nhánh KHÔNG lọc nằm ở khoá riêng, không đổi dấu.

| PMID/DOI | Tiêu đề | Thiết kế thật | Liên quan | Tóm tắt | Cách tìm |
|---|---|---|---|---|---|
| 42625778 | Outpatient satisfaction assessed using a nationally standardized questionnaire: a survey of five health care facilities in Vietnam | Cắt ngang đa trung tâm (5 cơ sở, n=2500), CFA/SEM | trực tiếp | Bộ phiếu chuẩn quốc gia 2024 (31 mục, 5 lĩnh vực) hợp lệ và tin cậy; nhân viên y tế (β = 0,43) và tiếp cận (β = 0,30) gắn mạnh nhất với hài lòng; có BHYT, cư trú nông thôn, tái khám nhiều lần hài lòng cao hơn. | PubMed, truy vấn «patient satisfaction outpatient Vietnam» (đề cương §3.5, tra 2026-08-30); metadata đối chiếu qua PubMed 2026-10-10 |
| 34017606 | Outpatient satisfaction with primary health care services in Vietnam: Multilevel analysis results from The Vietnam Health Facilities Assessment 2015 | Phân tích thứ cấp khảo sát cơ sở y tế quốc gia 2015 (n=4372), logistic ba mức | trực tiếp | Hài lòng 85% ở trạm y tế xã và 73% ở bệnh viện huyện; khi hiệu chỉnh đặc điểm cá nhân, người chờ lâu hơn ít có khả năng hài lòng hơn. | Danh mục tham khảo đề cương [2] (tra PubMed 2026-08-30); metadata đối chiếu qua PubMed 2026-10-10 |
| 28690831 | Patient waiting time in the outpatient clinic at a central surgical hospital of Vietnam: Implications for resource allocation | Cắt ngang hồi cứu dữ liệu phần mềm quản lý bệnh viện (n=137881 lượt) | gián tiếp | Thời gian chờ trung bình từ đăng ký tới chẩn đoán sơ bộ 50,41 phút (2014) và 42,05 phút (2015), dài hơn buổi sáng và ở người có BHYT — tiền lệ đo phơi nhiễm MT2 bằng mốc phần mềm bệnh viện; không đo hài lòng. | Hội đồng G0 (biên bản G0-DG-20261007T182841-0b213597, 2026-10-07): truy vấn gốc G0 chạy KHÔNG bộ lọc loại xuất bản; metadata đối chiếu qua PubMed 2026-10-10 |
| 36292392 | An Assessment of Outpatient Satisfaction with Hospital Pharmacy Quality and Influential Factors in the Context of the COVID-19 Pandemic | Cắt ngang (n=210), SERVQUAL hiệu chỉnh, EFA | gián tiếp | Hài lòng của người bệnh ngoại trú với khâu cấp phát thuốc BHYT tại một bệnh viện trung ương: điểm chung 3,42 (SD 0,79); năm nhân tố SERVQUAL đều liên quan hài lòng. | Hội đồng G0 (biên bản G0-DG-20261007T182841-0b213597, 2026-10-07): truy vấn gốc G0 không bộ lọc loại xuất bản; metadata đối chiếu qua PubMed 2026-10-10 |
| 32992600 | Factors Associated with Outpatient Satisfaction in Tertiary Hospitals in China: A Systematic Review | Tổng quan hệ thống (35 nghiên cứu, 185 bệnh viện), không gộp định lượng | trực tiếp | Hài lòng cao nhất với bác sĩ/điều dưỡng, thấp nhất với vệ sinh và quy trình khám, đặc biệt thời gian chờ dài; phần lớn nghiên cứu dùng bộ câu hỏi tự xây, thiếu công cụ chuẩn hoá — bối cảnh Trung Quốc. | Hội đồng G0 (biên bản G0-DG-20261007T182841-0b213597): truy vấn PubMed MeSH «Patient Satisfaction» × ngoại trú/bệnh viện; metadata đối chiếu qua PubMed 2026-10-10 |
| 40995744 | Patient Satisfaction With Outpatient Department Health Service and Associated Factors at Public Hospitals in Ethiopia | Tổng quan hệ thống + phân tích gộp (mô hình hiệu ứng ngẫu nhiên) | gián tiếp | Tỷ lệ hài lòng gộp với khoa khám ngoại trú 61,95% (KTC 95% 53,00–70,90), không đồng nhất rất cao; tôn trọng riêng tư, sẵn thuốc, được dặn phòng tái phát liên quan hài lòng — bối cảnh Ethiopia. (Định nghĩa quần thể PECOS đối chiếu toàn văn trong kho đề tài — đọc toàn văn 2026-12-22, CAPA-20261221-01.) | Hội đồng G0 (biên bản G0-DG-20261007T182841-0b213597): truy vấn PubMed MeSH «Patient Satisfaction» × ngoại trú; metadata đối chiếu qua PubMed 2026-10-10 |
| 40295132 | Patient satisfaction and its associated factors in selected primary healthcare facilities in Kono District, Sierra Leone: a cross-sectional study | Cắt ngang tại 5 cơ sở chăm sóc ban đầu (n=290), logistic nhị phân đa biến | gián tiếp | Hài lòng tốt 63,8%; học vấn (AOR 0,53; KTC 95% 0,28–0,98), khoảng cách (AOR 0,40) và thời gian chờ (AOR 0,41; KTC 95% 0,22–0,76) liên quan nghịch với hài lòng — tham chiếu danh mục biến, bối cảnh khác. | Danh mục tham khảo đề cương [10]; metadata đối chiếu qua PubMed 2026-10-10 |
| 39944421 | Exploring Patient Satisfaction and Determinants in Outpatient Services: A Cross-Sectional Study | Cắt ngang tại một bệnh viện tuyến ba (n=1298), kiểm định chi bình phương | gián tiếp | Hài lòng chung cao nhưng thời gian chờ và giao tiếp là điểm cần cải thiện — bối cảnh quần đảo Andaman và Nicobar (Ấn Độ). (Số liệu trên và tiêu chuẩn chọn/loại trừ đối chiếu toàn văn trong kho đề tài — đọc toàn văn 2026-12-21, CAPA-20261221-01.) | Danh mục tham khảo đề cương [9]; metadata đối chiếu qua PubMed 2026-10-10 |
| 10.52163/yhc.v67icd5.5018 | Đánh giá hiệu quả của hệ thống đăng ký khám bệnh trực tuyến tại Khoa Khám bệnh theo yêu cầu, Bệnh viện Trung ương Quân đội 108 (Tạp chí Y học Cộng đồng, 2026) | Cắt ngang mô tả, một khoa (n=445, tháng 8–9/2025) | gián tiếp | Khoa khám theo yêu cầu của bệnh viện quân y tuyến trung ương: đăng ký trực tuyến chiếm 48,1%; nhóm đăng ký trực tuyến hài lòng cao hơn rõ rệt nhóm truyền thống (p < 0,05); 21% gặp khó khăn khi dùng. Trọng tâm là hệ thống đăng ký, không phải hài lòng chung theo lĩnh vực; hài lòng đo với dịch vụ đăng ký (Bảng 4, nhị phân) ⇒ gián tiếp (đo hẹp hơn; sửa từ «trực tiếp» theo CAPA-20261214-01). | Crossref — DOI do hội đồng G0 giao (biên bản DP-G0-2 G0-TB-20261007T182841-d50d86e5 và BD-G0-T2 G0-TB-20261007T192719-bb46520a; hội đồng đo 2026-10-07: không có trên PubMed lẫn Europe PMC); metadata + tóm tắt đối chiếu Crossref 2026-10-11 |
| 10.51298/vmj.v540i1.10302 | Một số yếu tố liên quan đến sự hài lòng của người bệnh về dịch vụ khám bệnh yêu cầu tại Khoa Khám bệnh, Bệnh viện Đa khoa tỉnh Thái Bình (Tạp chí Y học Việt Nam, 2024) | Cắt ngang mô tả (n=309, năm 2022) | gián tiếp | Khám bệnh theo yêu cầu: hài lòng chung liên quan với nghề nghiệp, ngày khám (OR=2,59; 95%CI 1,3–5,1) và hài lòng với thời gian chờ đợi trong từng phân đoạn khám (OR=29,5; 95%CI 12,9–67,2). | Crossref — DOI do hội đồng G0 giao (biên bản DP-G0-2 G0-TB-20261007T182841-d50d86e5 và BD-G0-T2 G0-TB-20261007T192719-bb46520a; hội đồng đo 2026-10-07: không có trên PubMed lẫn Europe PMC); metadata + tóm tắt đối chiếu Crossref 2026-10-11 |
| 10.52163/yhc.v64i6.841 | Sự hài lòng của người bệnh với chất lượng dịch vụ theo yêu cầu tại Khoa Khám bệnh Bệnh viện Đa khoa Đống Đa Hà Nội năm 2023 (Tạp chí Y học Cộng đồng, 2023) | Cắt ngang có phân tích (cỡ mẫu không nêu trong tóm tắt), thang 5 khía cạnh kiểu SERVQUAL | gián tiếp | Dịch vụ khám theo yêu cầu: hài lòng chung 62,3%; năm khía cạnh: hữu hình 64,9%, tin tưởng 70,1%, đáp ứng 62,3%, đảm bảo 80,1%, cảm thông 70,1%. Lưu ý: tóm tắt kết luận khía cạnh hữu hình thấp nhất trong khi chính số liệu cho khía cạnh đáp ứng thấp hơn — mâu thuẫn nội tại của nguồn; chỉ trích con số, không trích kết luận xếp hạng. | Crossref, truy vấn «hài lòng người bệnh ngoại trú khoa khám bệnh theo yêu cầu bệnh viện quân y» (20 kết quả đầu) và «sự hài lòng người bệnh Bệnh viện Quân y 175» (15 kết quả đầu), xếp theo liên quan, tra 2026-10-11; chưa kiểm có trên PubMed hay không |
| 10.52163/yhc.v64i1.573 | Sự hài lòng và mối liên quan của người bệnh đến khám bệnh tại Khoa Khám bệnh đa khoa Bệnh viện Trung ương Quân đội 108, năm 2022 (Tạp chí Y học Cộng đồng, 2022) | Cắt ngang mô tả (n=433, tháng 4–7/2022) | trực tiếp | Bệnh viện quân y tuyến trung ương, khối khám đa khoa: điểm hài lòng chung 3,54 ± 0,54 (thang 5 mức); thời gian chờ khám thuộc nhóm chỉ đạt mức chấp nhận được; khác biệt theo học vấn, nghề nghiệp, khoảng cách tới bệnh viện (p < 0,05). | Crossref — DOI do hội đồng G0 giao (biên bản DP-G0-2 G0-TB-20261007T182841-d50d86e5 và BD-G0-T2 G0-TB-20261007T192719-bb46520a; hội đồng đo 2026-10-07: không có trên PubMed lẫn Europe PMC); metadata + tóm tắt đối chiếu Crossref 2026-10-11 |
| 10.51298/vmj.v549i2.13771 | Khảo sát sự hài lòng người bệnh ngoại trú tại khu Khám bệnh AB – Khoa Khám bệnh đa khoa Bệnh viện Trung ương Quân đội 108 (Tạp chí Y học Việt Nam, 2025) | Khảo sát cắt ngang qua Google Form/mã QR (n=303, tháng 9–10/2024) | trực tiếp | Hài lòng tổng thể 85,86%; hài lòng với thời gian chờ làm và trả kết quả xét nghiệm thấp nhất (63,03% và 61,05%). | Crossref, truy vấn «hài lòng người bệnh ngoại trú khoa khám bệnh theo yêu cầu bệnh viện quân y» (20 kết quả đầu) và «sự hài lòng người bệnh Bệnh viện Quân y 175» (15 kết quả đầu), xếp theo liên quan, tra 2026-10-11; chưa kiểm có trên PubMed hay không |
| 10.38148/jhds.0706skpt23-064 | Đánh giá sự hài lòng của người bệnh khám ngoại trú tại khoa khám bệnh Bệnh viện Quân dân Y 16, năm 2023 (Journal of Health and Development Studies, 2023) | Cắt ngang mô tả, phỏng vấn theo bảng kiểm QĐ 3869/QĐ-BYT (n=147) | gián tiếp | 78,9% hài lòng; liên quan với giới nữ, có BHYT và thu nhập ≥ 5 triệu/tháng (p < 0,05). (Số liệu trên và tiêu chuẩn chọn/loại trừ đối chiếu toàn văn trong kho đề tài — đọc toàn văn 2026-12-21, CAPA-20261221-01.) | Crossref, truy vấn «hài lòng người bệnh ngoại trú khoa khám bệnh theo yêu cầu bệnh viện quân y» (20 kết quả đầu) và «sự hài lòng người bệnh Bệnh viện Quân y 175» (15 kết quả đầu), xếp theo liên quan, tra 2026-10-11; chưa kiểm có trên PubMed hay không |
| 10.52163/yhc.v67i7.5934 | Thực trạng thời gian chờ khám bệnh và sự hài lòng của người bệnh tại Khoa Khám bệnh, Bệnh viện Mắt Nghệ An năm 2025 (Tạp chí Y học Cộng đồng, 2026) | Cắt ngang mô tả, phỏng vấn + thời gian chờ trích từ hệ thống bệnh án điện tử (n=250, tháng 4–9/2025), kiểm định χ² | gián tiếp | Thời gian chờ tăng theo số dịch vụ cận lâm sàng (20 → 85 phút); tỷ lệ không hài lòng/bình thường cao hơn ở nhóm khám từ 60 phút trở lên (34,4% so với 14,1%; p < 0,05). Thời gian chờ trích từ hệ thống bệnh án điện tử (toàn văn mục 2.5, tr.223); kết cục là mức hài lòng VỀ THỜI GIAN KHÁM (thang 3 mức), chỉ kiểm định χ², không hiệu chỉnh nhiễu, không tính gom cụm. Tóm tắt của bài viết «đo thời gian chờ khám» — đã đọc toàn văn 2026-12-14 (CAPA-20261214-01). | Crossref, truy vấn «hài lòng người bệnh ngoại trú khoa khám bệnh theo yêu cầu bệnh viện quân y» (20 kết quả đầu) và «sự hài lòng người bệnh Bệnh viện Quân y 175» (15 kết quả đầu), xếp theo liên quan, tra 2026-10-11; chưa kiểm có trên PubMed hay không |
| 10.51403/0868-2836/2021/78 | Sự hài lòng của người bệnh về chất lượng dịch vụ y tế tại Khoa Y học cổ truyền, Bệnh viện Quân Y 175, năm 2020 (Tạp chí Y học Dự phòng, 2021) | Điều tra cắt ngang người bệnh NỘI trú (n=165) | gián tiếp | Cùng bệnh viện (BV Quân y 175) nhưng khoa YHCT, nội trú: điểm trung bình 5 tiêu chí BYT 4,79; không hài lòng nhất ở cơ sở vật chất (nhà vệ sinh) và chi phí dịch vụ. | Crossref — DOI do hội đồng G0 giao (biên bản DP-G0-2 G0-TB-20261007T182841-d50d86e5 và BD-G0-T2 G0-TB-20261007T192719-bb46520a; hội đồng đo 2026-10-07: không có trên PubMed lẫn Europe PMC); metadata + tóm tắt đối chiếu Crossref 2026-10-11 |
| 10.52163/yhc.v66i1.1940 | Hài lòng người bệnh về dịch vụ đông y tại Khoa Y học cổ truyền Bệnh viện Quân Y 175 năm 2024 (Tạp chí Y học Cộng đồng, 2025) | Cắt ngang mô tả (n=340, tháng 2–10/2024) | gián tiếp | Cùng bệnh viện, khoa YHCT: hài lòng chung 85,59%; minh bạch thông tin và thủ tục thấp nhất (75,59%); liên quan với nghề nghiệp và học vấn. | Crossref — DOI do hội đồng G0 giao (biên bản DP-G0-2 G0-TB-20261007T182841-d50d86e5 và BD-G0-T2 G0-TB-20261007T192719-bb46520a; hội đồng đo 2026-10-07: không có trên PubMed lẫn Europe PMC); metadata + tóm tắt đối chiếu Crossref 2026-10-11 |
| 40623792 | Patient experience with cancer care in low- and middle-income Asian countries: a cross-sectional study of patients with advanced cancer (BMJ Glob Health, 2025) | Cắt ngang đa quốc gia, 10 bệnh viện công ở 7 nước châu Á thu nhập thấp–trung bình, có Việt Nam (n=1933) | gián tiếp | Người bệnh ung thư tiến triển: giao tiếp của bác sĩ ảnh hưởng nhiều nhất tới trải nghiệm chung; chăm sóc ngoại trú gắn với điểm giao tiếp cao hơn. | PubMed · chuỗi G0 cũ «patient satisfaction outpatient department Vietnam hospital» · 2026-07-31 (không còn trong nền sau lượt chạy lại 2026-10-14) |
| 32946537 | Determinants of patient satisfaction: Lessons from large-scale inpatient interviews in Vietnam (PLoS One, 2020) | Cắt ngang toàn quốc, phỏng vấn người bệnh nội trú tại 69 bệnh viện công (n=10.143, 2017–2018) | gián tiếp | Người bệnh NỘI TRÚ lớn tuổi, nghèo, nữ, học vấn thấp và ở nông thôn báo mức hài lòng chung cao hơn — cùng nước, khác loại hình (nội trú). | Europe PMC · EPMC-1 (satisfaction OR "patient experience") AND (outpatient* OR ambulatory OR "out-patient") AND (Vietnam OR "Viet Nam") · 2026-10-14 (gói PRISMA-S BD-G0-T2); chuỗi PubMed nền không bắt (đo 2026-10-14) |
| 40432693 | A Cross-Sectional Study of Patients Satisfaction With the Pharmacy Services at the 108 Military Central Hospital: Determinants and Implications (Health Sci Rep, 2025) | Cắt ngang (n=457, 8–10/2023): xây dựng bộ câu hỏi (Cronbach alpha, phân tích nhân tố khám phá) + hồi quy tuyến tính đa biến | gián tiếp | Bộ câu hỏi 22 mục, 4 nhân tố về hài lòng với dịch vụ dược tại BV TƯQĐ 108 — cùng loại hình bệnh viện quân y tuyến cuối, khác dịch vụ (dược). | Europe PMC · EPMC-1 (satisfaction OR "patient experience") AND (outpatient* OR ambulatory OR "out-patient") AND (Vietnam OR "Viet Nam") · 2026-10-14 (gói PRISMA-S BD-G0-T2); chuỗi PubMed nền không bắt (đo 2026-10-14) |
| 32244937 | Outpatient Waiting Time at Vietnam Health Facilities: Policy Implications for Medical Examination Procedure (Healthcare (Basel), 2020) | Cắt ngang, phân tích số liệu thứ cấp khảo sát cơ sở y tế huyện/xã 2015 (6 tỉnh; 4.949 NB bệnh viện huyện, 1.724 NB trạm y tế) | gián tiếp | Thời gian chờ trung bình 32,58 phút ở bệnh viện huyện, 11,58 phút ở trạm y tế; thời gian chờ là thông tin người bệnh tự báo, không đối chiếu nguồn khách quan (toàn văn, CC BY 4.0) — cùng khảo sát với PMID 34017606. | G0_TIM_BO_SUNG_PRISMA_S §7 (lượt tìm nhắm đúng 2026-10-17, hội đồng G0 DP-G0-2) |
| 29915440 | Waiting time in the outpatient clinic at a national hospital in Vietnam (Nagoya J Med Sci, 2018) | Cắt ngang, số liệu từ cơ sở dữ liệu lâm sàng điện tử (BV Thống Nhất, 7.931 NB, 09/2016) | gián tiếp | Thời gian chờ toàn bộ trung bình 104,1 phút lấy từ cơ sở dữ liệu điện tử; tuổi cao, khoa nội, đăng ký sớm và xét nghiệm máu gắn với chờ lâu hơn; không đo hài lòng. | G0_TIM_BO_SUNG_PRISMA_S §7 (lượt tìm nhắm đúng 2026-10-17, hội đồng G0 DP-G0-2) |
| 10.52163/yhc.v67i2.4385 | Thực trạng thời gian chờ khám và xét nghiệm máu thường quy của người bệnh ngoại trú tại Bệnh viện Quân y 103 năm 2024 (Tạp chí Y học Cộng đồng, 2026) | Cắt ngang mô tả, 303 NB ngoại trú, số liệu trích từ hệ thống quản lý bệnh viện | gián tiếp | Thời gian chờ khám trung bình 19,0 phút, tổng thời gian khám 234,9 phút, lấy từ mốc của hệ thống quản lý bệnh viện; không đo hài lòng. | G0_TIM_BO_SUNG_PRISMA_S §7 (lượt tìm nhắm đúng 2026-10-17, hội đồng G0 DP-G0-2) |
| 10.54436/jns.2024.03.766 | Khảo sát thực trạng thời gian chờ khám bệnh tại Khoa Khám bệnh đa khoa – Bệnh viện Trung ương Quân đội 108 (Tạp chí Khoa học Điều dưỡng, 2024) | Cắt ngang mô tả, 800 NB (04–12/2022), số liệu từ phần mềm quản lý khám bệnh | gián tiếp | Toàn bộ quy trình khám trung bình 215,6 phút, chờ kết quả cận lâm sàng dài nhất; thời gian lấy từ phần mềm; không đo hài lòng. | G0_TIM_BO_SUNG_PRISMA_S §7 (lượt tìm nhắm đúng 2026-10-17, hội đồng G0 DP-G0-2) |
| 10.55401/y8fmp830 | Kết quả quản lý thời gian chờ khám bệnh, sự hài lòng của người bệnh ngoại trú và một số yếu tố liên quan tại Bệnh viện Lê Văn Việt (TP HCM) năm 2023 (Tạp chí Khoa học và Công nghệ, ĐH Nguyễn Tất Thành, 2025) | Cắt ngang, 255 NB ngoại trú, một bệnh viện | gián tiếp | Thời gian chờ theo 4 quy trình 26,3–174,8 phút; tỷ lệ hài lòng chung về thời gian chờ 53,7%; thời gian chờ thu bằng phỏng vấn trực tiếp mặt đối mặt qua bộ câu hỏi tự soạn (mục 2.2), KHÔNG lấy từ phần mềm/HIS — đọc toàn văn 2026-10-17. | G0_TIM_BO_SUNG_PRISMA_S §7 (lượt tìm nhắm đúng 2026-10-17, hội đồng G0 DP-G0-2) |
| 42582692 | Perceived Healthcare Service Quality of Patients in the Post COVID-19 Pandemic: A Cross-Sectional Study at a Public District Hospital in Vietnam (Health Sci Rep, 2026) | Cắt ngang, người bệnh ngoại trú một bệnh viện huyện công lập (n=190, 11/2022–06/2023), thang SERVPERF | gián tiếp | 75,3% đánh giá chất lượng dịch vụ «tốt»; Cronbach's alpha 0,96; tuổi, thu nhập, học vấn liên quan với đánh giá; tỷ lệ «tốt» thấp hơn mốc trước đại dịch. | PubMed · nhánh khong_loc của truy vấn G0 (chuỗi PI chọn) · 2026-10-14 |
| 33116425 | Older Patient Satisfaction with Chronic Pain Management in the National Geriatric Hospital in Vietnam (Patient Prefer Adherence, 2020) | Cắt ngang, 495 người cao tuổi đau mạn (BV Lão khoa Trung ương, 05–10/2018), thang PTSS, hồi quy Tobit | gián tiếp | Kém hài lòng nhất với thông tin về đau và hiệu quả thuốc; người bệnh ngoại trú kém hài lòng hơn nội trú về thông tin được cung cấp — hài lòng với quản lý đau, không phải dịch vụ khám ngoại trú chung. | PubMed · nhánh khong_loc của truy vấn G0 (chuỗi PI chọn) · 2026-10-14 |
| 22548036 | Potential collaboration with the private sector for the provision of ambulatory care in the Mekong region, Vietnam (Glob Health Action, 2012) | Phương pháp hỗn hợp: thảo luận nhóm, phỏng vấn sâu, đánh giá cơ sở và khảo sát người bệnh lúc ra về tại cơ sở tư nhân | gián tiếp | 80% người bệnh tìm cơ sở tư nhân trước dù sống gần cơ sở công, chủ yếu vì cảm nhận chất lượng; người dùng cả hai loại cơ sở hài lòng hơn với cơ sở tư. | PubMed · nhánh khong_loc của truy vấn G0 (chuỗi PI chọn) · 2026-10-14 |
| 16162387 | Healthcare in the New Vietnam: comparing patients' satisfaction with outpatient care in a traditional neighborhood clinic and a new, western-style clinic in Ho Chi Minh City (Soc Sci Med, 2005) | Cắt ngang so sánh, phỏng vấn 194 người bệnh tại hai phòng khám tư nhân (kiểu phương Tây và kiểu ngoài giờ truyền thống) | trực tiếp | Người bệnh ở phòng khám kiểu phương Tây có kỳ vọng và mức hài lòng cao hơn ở nhiều khía cạnh, dựa vào cách giao tiếp và cách cung cấp dịch vụ hơn là tay nghề — liên quan tới dịch vụ khám theo yêu cầu/trả phí. | PubMed · nhánh khong_loc của truy vấn G0 — bản ghi vượt trần 30, lấy nốt qua connector PubMed · 2026-10-17 |
| 22961881 | Can we help patients have a better experience? Implementing NICE guidance on patient experience (Evid Based Nurs, 2012) | Xã luận (editorial) — không có tóm tắt trên PubMed | gián tiếp | Bàn về triển khai hướng dẫn của NICE về trải nghiệm người bệnh; chỉ dùng để khai phạm vi rà hướng dẫn quốc tế (dòng «Hướng dẫn quốc tế … PARTIAL» của G0_KHOANG_TRONG), không làm căn cứ số liệu. | PubMed — giám khảo G0-T4 nêu (biên bản G0-DG-20261017T100650-2569dc49, RQ5); xác minh metadata qua connector PubMed 2026-10-17 |
| 10948789 | Patient-centered quality measures for Asian Americans: research in progress (Am J Med Qual, 2000) | Đề cương nghiên cứu (research in progress): phát triển–thẩm định bộ câu hỏi (nhóm tiêu điểm, khảo sát, phỏng vấn sau lượt khám ngoại trú) | gián tiếp | Kế hoạch xây và thẩm định bộ câu hỏi đo chất lượng chăm sóc theo góc nhìn người bệnh cho người Mỹ gốc Hoa/Việt hạn chế tiếng Anh, nhấn mạnh giao tiếp và tiếp cận chăm sóc; phỏng vấn trực tiếp 1 tháng sau lượt khám ngoại trú. Không có số liệu kết quả. Chỉ đọc tóm tắt. | PubMed · nhánh khong_loc của truy vấn G0 — bản ghi vượt trần, lấy nốt qua connector PubMed 2026-10-17; xếp lại 2026-12-15 (CAPA-20261214-02) |
| 31013464 | Patient-Reported Experiences in Discussing Prescribed Medications with a Health Care Provider: Evidence for Racial/Ethnic Disparities in a Large Health Care Delivery System (Popul Health Manag, 2020) | Phân tích khảo sát trải nghiệm người bệnh nối hồ sơ điện tử lượt khám, hệ thống ngoại trú đa chi trả Bắc California 2011–2014 (n=19.006) | gián tiếp | Người bệnh ngoại trú được kê thuốc tăng huyết áp, rối loạn lipid máu hoặc ĐTĐ: hầu hết nhóm chủng tộc/sắc tộc thiểu số, gồm người gốc Việt (OR 0,51 về được tham gia quyết định điều trị; 0,46 về thông tin nhận được về thuốc), báo trải nghiệm kém hơn người da trắng không gốc Tây Ban Nha. Chỉ đọc tóm tắt. | PubMed · nhánh khong_loc của truy vấn G0 (chuỗi PI chọn), sàng 2026-10-17; xếp lại 2026-12-15 (CAPA-20261214-02) |
| 28558740 | Experiences with VHA care: a qualitative study of U.S. women veterans with self-reported trauma histories (BMC Womens Health, 2017) | Định tính, phỏng vấn bán cấu trúc 37 nữ cựu binh (quy trình theo lý thuyết nền) | gián tiếp | Nữ cựu binh có tiền sử sang chấn cảm nhận hệ thống y tế cựu binh chưa đáp ứng nhu cầu, môi trường thiếu thân thiện; ghi nhận tiến bộ trong chăm sóc ngoại trú nhạy cảm giới nhưng vẫn cảm thấy chất lượng chăm sóc kém hơn nam cựu binh. Chỉ đọc tóm tắt. | PubMed · nhánh khong_loc của truy vấn G0 (chuỗi PI chọn), sàng 2026-10-17; xếp lại 2026-12-15 (CAPA-20261214-02) |

**Nhánh KHÔNG lọc của truy vấn G0 — đã sàng, lạc đề (8):** PMID 17932796 (chương trình đào tạo sau đại học y học gia đình); PMID 20619211 (can thiệp chăm sóc giảm nhẹ trong phòng khám HIV); PMID 24926310 (lọc máu và chất lượng dịch lọc); PMID 30881090 (dịch tễ đau; hài lòng với kết quả điều trị đau, không phải dịch vụ khám ngoại trú); PMID 34163271 (niềm tin về vắc-xin COVID-19, không đo hài lòng dịch vụ); PMID 35880766 (cựu binh Hoa Kỳ (VHA) — khớp chữ «Vietnam»; khái niệm khác: cảm giác thuộc về và việc giữ lịch hẹn/tham gia chăm sóc, không đo hài lòng hay chất lượng chăm sóc theo góc nhìn người bệnh [ghi lại 2026-12-15, CAPA-20261214-02]); PMID 38903303 (dược lâm sàng từ xa (telepharmacy), khác chủ đề); PMID 40453044 (dược lâm sàng từ xa (telepharmacy), khác chủ đề)

**Bản ghi vượt trần của nhánh KHÔNG lọc** (lấy nốt 2026-10-17, connector PubMed (E-utilities), cùng chuỗi PI chọn, 35/35 bản ghi — 3/5 đã có trong hồ sơ): 16307633, 16162387, 16148334, 10948789, 7612579

**Mức bằng chứng SAU sàng lọc:** Sau sàng lọc (mọi nhánh của truy vấn G0 + nguồn bổ sung): bằng chứng liên quan TRỰC TIẾP đều là khảo sát cắt ngang tại Việt Nam (vd PMID 42625778; PMID 42582692; PMID 36613075). SR/MA duy nhất (PMID 22336833) và RCT duy nhất (PMID 29980547) của nền G0 là lạc đề; hai tổng quan hệ thống liên quan ở bối cảnh khác (PMID 32992600 Trung Quốc; PMID 40995744 Ethiopia). Trong phạm vi đã tra chưa thấy RCT hay tổng quan hệ thống về hài lòng người bệnh ngoại trú tại Việt Nam. Dòng «TRUNG BÌNH — có 1 SR/MA» của A1 tính theo số hit, không theo sàng lọc.

**Tóm lược:** Trong phạm vi một truy vấn PubMed G0 (chạy lại 2026-10-14 bằng chuỗi PI chọn) cộng các nguồn bổ sung ở bảng trên — KHÔNG phải tổng quan hệ thống: bằng chứng tại Việt Nam là các khảo sát cắt ngang có đo hài lòng của người bệnh ngoại trú (PMID 36439278; PMID 32584904; PMID 31703089; PMID 34017606; PMID 42625778) — PMID 32584904 ở người bệnh tim mạch, gồm cả người bệnh nội trú, và PMID 31703089 ở người bệnh HIV. Thời gian chờ là lĩnh vực hài lòng thấp nhất ở người bệnh ngoại trú (PMID 32584904) và cùng thủ tục hành chính có tỷ lệ hoàn toàn hài lòng thấp nhất ở người bệnh HIV (PMID 31703089) và người chờ lâu hơn ít có khả năng hài lòng hơn (PMID 34017606). Chiều liên quan của BHYT không nhất quán giữa các nghiên cứu (PMID 36439278 và PMID 42625778 ngược với PMID 32584904). Thời gian chờ đã được đo từ phần mềm quản lý bệnh viện ở quy mô lớn (PMID 28690831). Hai tổng quan hệ thống tìm được đều ở bối cảnh khác (Trung Quốc PMID 32992600; Ethiopia PMID 40995744); trong phạm vi truy vấn PubMed G0 chưa thấy tổng quan riêng cho Việt Nam; nghiên cứu tại khoa khám theo yêu cầu của bệnh viện quân y chỉ thấy ở tạp chí trong nước (Crossref, xem phần bổ sung 2026-10-11 dưới đây). 9/16 bài của nền G0 (các nhánh có lọc thiết kế) lạc đề (khớp chữ, khác chủ đề); nhánh KHÔNG lọc thêm 11 bài lạc đề (sang_loc_khong_loc) và 4 bài liên quan đưa vào nguồn bổ sung (2026-10-17); bộ lọc thiết kế loại cả ba bài mốc trong nước có trên PubMed (PMID 36292392; PMID 28690831; PMID 34017606 — chỉ nhánh KHÔNG lọc bắt được) nên chúng nằm ở bảng nguồn bổ sung. Y văn tiếng Việt không lập chỉ mục PubMed chưa được rà. Bổ sung 2026-10-11 (Crossref, tiếng Việt): đã có khảo sát hài lòng tại khoa khám theo yêu cầu (doi:10.52163/yhc.v67icd5.5018 tại BV TƯQĐ 108 — trọng tâm đăng ký trực tuyến; doi:10.51298/vmj.v540i1.10302; doi:10.52163/yhc.v64i6.841), tại bệnh viện quân y (doi:10.52163/yhc.v64i1.573; doi:10.51298/vmj.v549i2.13771; doi:10.38148/jhds.0706skpt23-064) và tại chính BV Quân y 175 ở khoa Y học cổ truyền (doi:10.51403/0868-2836/2021/78; doi:10.52163/yhc.v66i1.1940); một nghiên cứu 2026 tại bệnh viện chuyên khoa mắt gắn thời gian chờ trích từ hệ thống bệnh án điện tử với mức hài lòng về thời gian khám (thang 3 mức, chỉ kiểm định χ²) (doi:10.52163/yhc.v67i7.5934). Trong phạm vi đã tra chưa thấy bài tại khối khám ngoại trú theo yêu cầu của BV Quân y 175, cũng chưa thấy bài trong nước gắn mức hài lòng chung với thời gian chờ lấy từ mốc HIS có hiệu chỉnh yếu tố nhiễu và tính gom cụm theo bàn khám. Lượt tìm nhắm đúng 2026-10-17 (§7 G0_TIM_BO_SUNG_PRISMA_S): thời gian chờ lấy từ phần mềm/HIS đã có ở nghiên cứu trong nước (PMID 28690831; PMID 29915440; doi:10.52163/yhc.v67i2.4385; doi:10.54436/jns.2024.03.766) nhưng các bài này không đo hài lòng; các bài gắn thời gian chờ với hài lòng dùng thời gian chờ tự báo (PMID 34017606 — cách đo nêu ở PMID 32244937) hoặc trích từ bệnh án điện tử nhưng chỉ đo hài lòng về thời gian khám (doi:10.52163/yhc.v67i7.5934) hoặc phỏng vấn bằng bộ câu hỏi (doi:10.55401/y8fmp830 — toàn văn đọc 2026-10-17). Phân tích đa mức hài lòng ngoại trú đã có ở cấp cơ sở y tế và tỉnh (PMID 34017606); chưa thấy ước lượng ICC theo bàn khám. Sàng nhánh KHÔNG lọc 2026-10-17 (hội đồng G0, G0-DG-20261017T100649-43a39c66): thêm một khảo sát cắt ngang ngoại trú tại bệnh viện huyện (PMID 42582692) và ba bài khác (PMID 33116425 và PMID 22548036 gián tiếp; PMID 16162387 trực tiếp — sửa nhãn 2026-12-16, CAPA-20261216-01); không bài nào lấy thời gian chờ từ mốc HIS. Các tỷ lệ hài lòng nêu trên đến từ công cụ khác nhau (mẫu phiếu QĐ 3869/QĐ-BYT, SERVQUAL/SERVPERF, bộ phiếu chuẩn 2024) — không so trực tiếp với nhau hay với kết quả của đề tài. Bổ sung 2026-12-03 (CAPA-20261203-01): bài «Improving Hospital's Quality of Service in Vietnam» (Hospital Topics, 2023) giữ ở bảng sàng lọc làm vết tìm kiếm (sàng theo tiêu đề + tóm tắt) nhưng KHÔNG dùng làm căn cứ — không lấy được toàn văn (luật toàn văn của bác sĩ 2026-11-18; bác sĩ 2026-12-03 thay các nguồn không có toàn văn); mệnh đề từng dựa vào bài này dựa vào nguồn khác như đề cương nộp. Bổ sung 2026-12-14 (CAPA-20261214-01, đọc toàn văn): [doi:10.52163/yhc.v67i7.5934] lấy thời gian chờ từ bệnh án điện tử (không phải đo trực tiếp) và kết cục là hài lòng về thời gian khám; PMID 40726017 và PMID 41162961 chuyển sang «không liên quan» (khác khái niệm chính); PMID 36613075 sửa cỡ mẫu n=300 và chuyển «trực tiếp»; doi:10.52163/yhc.v67icd5.5018 chuyển «gián tiếp» (hài lòng với dịch vụ đăng ký). Khoảng trống về thời gian chờ viết hẹp lại: hài lòng CHUNG + thời gian chờ từ mốc HIS + hiệu chỉnh nhiễu + tính gom cụm theo bàn khám. Bổ sung 2026-12-14 (CAPA-20261214-02, phân xử kiểm máy toàn văn): doi:10.55401/y8fmp830 chuyển «gián tiếp» — bộ câu hỏi chỉ đo mức hài lòng về thời gian chờ (23 câu), không đo hài lòng chung. Bổ sung 2026-12-16 (CAPA-20261216-01, phân xử kiểm máy Claude API mục 28): doi:10.51298/vmj.v540i1.10302 chuyển «gián tiếp» — chỉ nhận người bệnh có ít nhất một chỉ định cận lâm sàng (quần thể con). Bổ sung 2026-12-21 (CAPA-20261221-01, luật N5 — câu neo tiêu chuẩn chọn/loại trừ lấy từ toàn văn): PMID 39944421 (chỉ nhận người đã khám ngoại trú ít nhất hai lần trong sáu tháng trước) và doi:10.38148/jhds.0706skpt23-064 (chỉ nhận người bệnh hệ dân sự) chuyển «gián tiếp» — quần thể con. Bổ sung 2026-12-22 (CAPA-20261221-01, phân xử lượt kiểm máy Claude API G0 2026-12-22): PMID 40995744 chuyển «gián tiếp» — quần thể phân tích gộp gồm cả người chăm sóc và cha mẹ trẻ trả lời thay, không có số riêng cho người bệnh người lớn tự trả lời (quần thể rộng hơn không có số riêng).

**Kiểm rút bài:** 16/16 PMID nền (2026-10-14) + 11/11 PMID bổ sung (2026-10-14) không phát hiện rút bài/expression of concern theo PubMed; 9/9 DOI trong nước bổ sung 2026-10-11: Crossref không có thông báo rút (updated-by) và Retraction Watch ngoại tuyến không có bản ghi (ngày 2026-10-14; công cụ tools/check_citation_retraction.py (PubMed: PublicationType + CommentsCorrections RetractionIn); kiểm theo mã DOI bằng app/sources/crossref_retraction.py + app/sources/retraction_watch.py (2026-10-11); 2026-10-14: R1C của run_g0_auto (16 PMID nền) + tools/check_citation_retraction.py (11 PMID bổ sung))

### 3.1 Systematic Review / Meta-analysis — ~1 hit (số hit thật); liệt kê đủ 1 bài đã tải
  1. Paying for performance to improve the delivery of health interventions in low- and middle-income countries .
     Witter S, Fretheim A, Kessy FL, Lindahl AK (2012). The Cochrane database of systematic reviews
     PMID: 22336833 | URL: https://pubmed.ncbi.nlm.nih.gov/22336833/


### 3.2 Randomized Controlled Trials — ~1 hit (số hit thật); liệt kê đủ 1 bài đã tải
  1. Integrating culturally informed approaches into physiotherapy assessment and treatment of chronic pain: a pilot randomised controlled trial.
     Brady B, Veljanova I, Schabrun S, Chipchase L (2018). BMJ open
     PMID: 29980547 | URL: https://pubmed.ncbi.nlm.nih.gov/29980547/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~15 hit (số hit thật); liệt kê đủ 14 bài đã tải
  1. Implementation and evaluation of clinical pharmacy services in elderly outpatients with poorly controlled type 2 diabetes: a single-center experience from Vietnam.
     Dong PTX, Nguyen TT, Duong HTT, Nguyen TTT, Le AV (2025). BMC health services research
     PMID: 41162961 | URL: https://pubmed.ncbi.nlm.nih.gov/41162961/
  2. Counseling Preferences Among Patients With Type 2 Diabetes: Implications for Personalized Care.
     Nguyen TNP, Thi CN, Phuong TPT, Ngoc QN, Pham HT (2025). Journal of diabetes research
     PMID: 40771771 | URL: https://pubmed.ncbi.nlm.nih.gov/40771771/
  3. Temporal Trends in Patient Choice of Outpatient Care Provider Among Vietnam's Insured Rural Residents, 2006-2020.
     Sepehri A, Minh KN, Vu PH, Pham TM (2025). The International journal of health planning and management
     PMID: 40726017 | URL: https://pubmed.ncbi.nlm.nih.gov/40726017/
  4. Positive Impact on Public Perception toward Commune Health Stations (CHSs) in Rural Areas of Tyuen Quang Province, Vietnam, Following the Application of the Development Program for the Capacity-Buildi
     Jeong YJ, Bajgai J, Kim JK, Ahn DW, Kim YJ (2022). International journal of environmental research and public health
     PMID: 36613075 | URL: https://pubmed.ncbi.nlm.nih.gov/36613075/
  5. Patient Satisfaction With Healthcare Service Quality and Its Associated Factors at One Polyclinic in Hanoi, Vietnam.
     Duc Thanh N, My Anh BT, Xiem CH, Quynh Anh P, Tien PH (2022). International journal of public health
     PMID: 36439278 | URL: https://pubmed.ncbi.nlm.nih.gov/36439278/
  6. Improving Hospital's Quality of Service in Vietnam: The Patient Satisfaction Evaluation in Multiple Health Facilities.
     Thach Phuong N, Vu Hoang P, Mac Dang T, Nguyen Thi Huyen T, Ngo Thi T (2023). Hospital topics
     PMID: 34445940 | URL: https://pubmed.ncbi.nlm.nih.gov/34445940/
  7. Methadone maintenance treatment in Ho Chi Minh City, Vietnam: Multidimensional measure of adherence and associated factors.
     Le UTN, Tran TT, Le GT, Thai TT (2022). Global public health
     PMID: 33342367 | URL: https://pubmed.ncbi.nlm.nih.gov/33342367/
  8. Measuring satisfaction with health care services for Vietnamese patients with cardiovascular diseases.
     Hwang J, Vu GT, Tran BX, Nguyen THT, Nguyen BV (2020). PloS one
     PMID: 32584904 | URL: https://pubmed.ncbi.nlm.nih.gov/32584904/
  9. Patient satisfaction with HIV services in Vietnam: Status, service models and association with treatment outcome.
     Tran BX, Dang AK, Vu GT, Tran TT, Latkin CA (2019). PloS one
     PMID: 31703089 | URL: https://pubmed.ncbi.nlm.nih.gov/31703089/
  10. Home-Based Care and Perceived Quality of Life Among People Living with HIV in Ho Chi Minh City, Viet Nam.
     Bui QTT, Brickley DB, Tieu VTT, Hills NK (2018). AIDS and behavior
     PMID: 29605829 | URL: https://pubmed.ncbi.nlm.nih.gov/29605829/
  11. Clocks Moving at Different Speeds: Cultural Variation in the Satisfaction With Wait Time for Outpatient Care.
     Chung S, Johns N, Zhao B, Romanelli R, Pu J (2016). Medical care
     PMID: 26683779 | URL: https://pubmed.ncbi.nlm.nih.gov/26683779/
  12. Interpreter services, language concordance, and health care quality. Experiences of Asian Americans with limited English proficiency.
     Green AR, Ngo-Metzger Q, Legedza AT, Massagli MP, Phillips RS (2005). Journal of general internal medicine
     PMID: 16307633 | URL: https://pubmed.ncbi.nlm.nih.gov/16307633/
  13. Mental health needs of cohabiting partners of Vietnam veterans with combat-related PTSD.
     Sherman MD, Sautter F, Lyons JA, Manguno-Mire GM, Han X (2005). Psychiatric services (Washington, D.C.)
     PMID: 16148334 | URL: https://pubmed.ncbi.nlm.nih.gov/16148334/
  14. The long-term follow-up result of Swenson's operation in the treatment of Hirschsprung's disease in Vietnamese children.
     Liem NT, Hau BD, Thu NX (1995). European journal of pediatric surgery : official journal of Austrian Association of Pediatric Surgery ... [et al] = Zeitschrift fur Kinderchirurgie
     PMID: 7612579 | URL: https://pubmed.ncbi.nlm.nih.gov/7612579/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 35 hit; trong 30 bản ghi lấy về có 17 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~15 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  1. [COMPLETED] Evaluation of an Integrated Microfinance and Depression Care Program for Women
     NCT02069301 | Pha: NA | Cỡ mẫu dự kiến: 166 | Bắt đầu: 2014-02
     URL: https://clinicaltrials.gov/study/NCT02069301
  2. [COMPLETED] Prolonged Exposure (PE) for Post Traumatic Stress Disorder (PTSD): Telemedicine Versus In Person
     NCT01102764 | Pha: NA | Cỡ mẫu dự kiến: 150 | Bắt đầu: 2010-10
     URL: https://clinicaltrials.gov/study/NCT01102764
  3. [NOT_YET_RECRUITING] Effectiveness of Enhanced Recovery After Surgery (ERAS) Protocols for Arthroscopic Anterior Cruciate Ligament Reconstruction in an Ambulatory Surgery Setting
     NCT07602231 | Pha: NA | Cỡ mẫu dự kiến: 115 | Bắt đầu: 2026-05-18
     URL: https://clinicaltrials.gov/study/NCT07602231
  4. [NOT_YET_RECRUITING] Remote App-based Rehabilitation After Rotator Cuff Repair
     NCT07555704 | Pha: NA | Cỡ mẫu dự kiến: 102 | Bắt đầu: 2026-10-01
     URL: https://clinicaltrials.gov/study/NCT07555704
  5. [RECRUITING] Assessment of Treatment Adherence and Associated Factors in Chronic HepB Patients Supported by HBVCare
     NCT07540637 | Pha: NA | Cỡ mẫu dự kiến: 70 | Bắt đầu: 2026-04-15
     URL: https://clinicaltrials.gov/study/NCT07540637

> **Đã tra ngày 2026-10-14: ~5 hồ sơ khớp, 3 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 16 bài từ 16 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** TRUNG BÌNH — có 1 SR/MA (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** Sau sàng lọc (mọi nhánh của truy vấn G0 + nguồn bổ sung): bằng chứng liên quan TRỰC TIẾP đều là khảo sát cắt ngang tại Việt Nam (vd PMID 42625778; PMID 42582692; PMID 36613075). SR/MA duy nhất (PMID 22336833) và RCT duy nhất (PMID 29980547) của nền G0 là lạc đề; hai tổng quan hệ thống liên quan ở bối cảnh khác (PMID 32992600 Trung Quốc; PMID 40995744 Ethiopia). Trong phạm vi đã tra chưa thấy RCT hay tổng quan hệ thống về hài lòng người bệnh ngoại trú tại Việt Nam. Dòng «TRUNG BÌNH — có 1 SR/MA» của A1 tính theo số hit, không theo sàng lọc.

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Patient Satisfaction"[Mesh] OR satisf*[tiab] OR "patient experience"[tiab]) AND ("Outpatients"[Mesh] OR "Ambulatory Care"[Mesh] OR outpatient*[tiab] OR ambulatory[tiab]) AND ("Vietnam"[Mesh] OR vietnam*[tiab] OR "viet nam"[tiab])») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»
• Không có SR/MA, RCT hay guideline mới trong 5 năm gần đây (2021-2026) — nhánh này KHÔNG soi nghiên cứu quan sát
• Có 3 nghiên cứu đang/sắp tuyển trên ClinicalTrials.gov — cần đối chiếu để tránh trùng lặp (xem §3.6 của G0_A1)

**Đối chiếu đăng ký:** ⚠ ClinicalTrials.gov: 3 nghiên cứu ĐANG/SẮP TUYỂN cho truy vấn này (tổng 5 hồ sơ đăng ký). 'Chưa công bố' KHÔNG có nghĩa 'chưa ai làm' — đọc các hồ sơ ở §3.6 trước khi biện minh tính mới; nguy cơ trùng đề tài thật. — PI ĐÃ ĐÁNH GIÁ chồng lấn (gate_params.G0.registry_overlap_assessment): Không chồng lấn với câu hỏi đề tài: NCT07602231 (Anterior Cruciate Ligament Rupture, Enhanced Recovery After Surgery (ERAS) Protocol, Ambulatory Surgery); NCT07555704 (Rotator Cuff Tear, Telemedecine, Rotator Cuff Injuries); NCT07540637 (Chronic Hepatitis B) — theo tiêu đề và bệnh/tình trạng đăng ký, đều là thử nghiệm can thiệp cho vấn đề khác, không phải khảo sát hài lòng với dịch vụ khám ngoại trú theo yêu cầu.

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
Nguồn: `G0_KHOANG_TRONG_hai-long-benh-nhan-C1a-BVQY175.json` — soạn bởi `khoang-trong-nghien-cuu (agent, theo biên bản G0-DG-20261007T182841-79f9a227); sửa 2026-10-11 theo biên bản BD-G0-T2 (gộp 9 DOI trong nước — bản trước bỏ sót); cập nhật 2026-10-17 theo biên bản DP-G0-2 (G0-TB-20261017T100650-0c046ac2) — Claude soạn trực tiếp, chưa qua đánh giá chéo; PI quyết ở G0-HUMAN-05/06; 2026-12-09 nâng lên lược đồ g0/khoang_trong/v2 theo chuẩn G0-2026.2 (Claude soạn CHỈ từ T3 G0_TONG_HOP_BANG_CHUNG + T4 v1, không thêm nguồn ngoài) — PI quyết ở G0-HUMAN-05/06` ngày 2026-12-09. **ĐỀ XUẤT — PI duyệt; nơi chốt là `gate_params.G0.novelty_justification`.**

**Guideline / văn bản quy phạm liên quan:**

| Văn bản / guideline | Năm | Nguồn | Nội dung liên quan | Mức/phân hạng theo nguồn |
|---|---|---|---|---|
| Quyết định 56/QĐ-BYT — Hướng dẫn phương pháp đo lường sự hài lòng của người dân đối với dịch vụ y tế công giai đoạn 2024–2030 (Mẫu số 2: phiếu ngoại trú) | 2024 (ngày 2024-01-08) | Bộ Y tế — văn bản quy phạm, không lập chỉ mục PubMed; trích theo đề cương §3.2.1 (PI đối chiếu bản gốc) | Văn bản hiện hành thay mẫu phiếu ngoại trú của QĐ 3869/QĐ-BYT 2019; năm lĩnh vực (tiếp cận · minh bạch thông tin và thủ tục · cơ sở vật chất · thái độ ứng xử và năng lực chuyên môn · kết quả cung cấp dịch vụ), Likert 5 mức, người bệnh từ đủ 18 tuổi đã cơ bản hoàn thành khám — khung khái niệm đối chiếu; đề tài tự xây bộ câu hỏi, thêm lĩnh vực chi phí và mục hài lòng chung độc lập | nguồn không phân hạng |
| Quyết định 3869/QĐ-BYT — bộ mẫu phiếu và hướng dẫn khảo sát hài lòng người bệnh và nhân viên y tế | 2019 (ngày 2019-08-28) | Bộ Y tế — văn bản quy phạm; trích theo đề cương §3.2.1 | Mẫu phiếu ngoại trú đã bị thay thế bởi QĐ 56/QĐ-BYT 2024 — chỉ để đối chiếu lịch sử, không dùng làm chuẩn hiện hành | nguồn không phân hạng |
| Guideline được PubMed đánh chỉ mục | — | PubMed, chuỗi G0 PI chọn (MeSH + từ tự do, chạy lại 2026-10-14 — §5.2 và §6 của G0_TIM_BO_SUNG_PRISMA_S), nhánh guideline | 0 hit (2026-10-14) — chỉ trong phạm vi một chuỗi; trang hiệp hội và văn bản trong nước nằm ở hai dòng trên | nguồn không phân hạng |
| Hướng dẫn quốc tế về trải nghiệm/hài lòng người bệnh (WHO, NICE…) | — | CHƯA rà có hệ thống (ghi 2026-10-17); NICE có hướng dẫn về trải nghiệm người bệnh — bài xã luận về triển khai: PMID 22961881 (Evid Based Nurs 2012); trang NICE có lúc trả 403 với IP VPN | PARTIAL — chưa đọc văn bản hướng dẫn quốc tế; đề tài đo hài lòng theo khung QĐ 56/QĐ-BYT nên kết luận tính mới không dựa vào hướng dẫn quốc tế | nguồn không phân hạng |

**Phát biểu khoảng trống:** Trong phạm vi đã tra (PubMed tới 2026-10-17, Europe PMC, Crossref tiếng Việt — §7 G0_TIM_BO_SUNG_PRISMA_S), đã có khảo sát hài lòng ngoại trú tại khoa khám theo yêu cầu (doi:10.52163/yhc.v67icd5.5018), tại bệnh viện quân y (doi:10.52163/yhc.v64i1.573) và tại BV Quân y 175 ở khoa YHCT (doi:10.52163/yhc.v66i1.1940), nhưng chưa thấy nghiên cứu tại Khoa C1a. Thời gian chờ từ HIS đã có (PMID 28690831; PMID 29915440) và đã được gắn với hài lòng về thời gian khám chỉ bằng χ² (doi:10.52163/yhc.v67i7.5934); chưa thấy nghiên cứu gắn hài lòng chung với thời gian chờ từ mốc HIS có hiệu chỉnh nhiễu và tính gom cụm (bài đa mức dùng tự báo, PMID 34017606), chưa thấy ICC theo bàn khám.

**Loại khoảng trống:** boi_canh, cong_cu_do, phuong_phap

**Mức tính mới:** nhan_rong_co_kiem_chung — Không mới về chủ đề: đã có khảo sát tại Việt Nam, kể cả tại khoa khám theo yêu cầu và tại bệnh viện quân y (PMID 42625778; doi:10.52163/yhc.v67icd5.5018; doi:10.52163/yhc.v64i1.573). Giá trị nằm ở: dữ liệu nền tại chính Khoa C1a để cải tiến chất lượng và đối chiếu các kỳ sau; gắn mức hài lòng CHUNG với thời gian chờ lấy từ mốc HIS, có hiệu chỉnh yếu tố nhiễu và tính gom cụm theo bàn khám (thời gian chờ từ HIS đơn thuần đã có — PMID 28690831; PMID 29915440; thời gian chờ từ bệnh án điện tử đã được gắn với hài lòng về thời gian khám, chỉ kiểm định χ² — doi:10.52163/yhc.v67i7.5934); ước lượng ICC theo bàn khám trong một khoa (phân tích đa mức cấp cơ sở y tế/tỉnh đã có — PMID 34017606); kiểm định cấu trúc lĩnh vực có bổ sung chi phí (đề cương §3.5).

**Trạng thái nguồn đã tra:** pubmed=partial · clinicaltrials_gov=day_du · who_ictrp=day_du · prospero=khong_ap_dung · nguon_trong_nuoc=partial

**Khoảng trống nằm ở (PICOS + bối cảnh — Robinson 2011):** boi_canh: Khoa C1a (khám theo yêu cầu), Bệnh viện Quân y 175 — trong phạm vi đã tra chưa thấy khảo sát hài lòng ngoại trú tại khoa này; khảo sát cùng loại đã có ở khoa khám theo yêu cầu khác (doi:10.52163/yhc.v67icd5.5018), ở bệnh viện quân y (doi:10.52163/yhc.v64i1.573) và ở khoa YHCT của BV Quân y 175 (doi:10.52163/yhc.v66i1.1940). · can_thiep_phoi_nhiem: Thời gian chờ đo khách quan từ mốc HIS gắn với mức hài lòng — bài gắn hai yếu tố đã có dùng thời gian tự báo (PMID 34017606) hoặc phỏng vấn trực tiếp (doi:10.55401/y8fmp830); thời gian chờ lấy từ HIS đơn thuần đã có (PMID 28690831; PMID 29915440). · thiet_ke: Phân tích đa mức ước lượng ICC theo bàn khám trong một khoa — phân tích đa mức ở cấp cơ sở y tế/tỉnh đã có (PMID 34017606), chưa thấy ở cấp bàn khám.

**Lý do khoảng trống (bốn nhóm của Robinson 2011, PMID 21937195):**

- thông tin thiếu hoặc không chính xác (insufficient or imprecise information): Chưa có dữ liệu hài lòng ngoại trú tại chính Khoa C1a để làm nền cải tiến chất lượng và đối chiếu các kỳ sau; tổng quan hệ thống có gộp (PMID 40995744) cho tỷ lệ hài lòng ngoại trú không đồng nhất rất cao (I² 98,61%), nên không mượn được ước lượng của bối cảnh khác.
- không đúng thông tin cần (not the right information): Bằng chứng gắn hài lòng với thời gian chờ dùng thời gian tự báo hoặc phỏng vấn (PMID 34017606; doi:10.55401/y8fmp830); bài duy nhất lấy thời gian chờ từ bệnh án điện tử chỉ đo hài lòng về thời gian khám, so hai nhóm bằng χ², không hiệu chỉnh nhiễu, không tính gom cụm (doi:10.52163/yhc.v67i7.5934); phân tích đa mức ở cấp cơ sở/tỉnh, không ở cấp bàn khám; tổng quan hệ thống (PMID 32992600) ghi phần lớn nghiên cứu dùng bộ câu hỏi tự xây, thiếu công cụ chuẩn hoá — đề tài kiểm định cấu trúc lĩnh vực theo khung QĐ 56/QĐ-BYT có bổ sung chi phí.

**Tổng quan hệ thống làm nền (Lund 2016, PMID 27797786):** PMID 32992600, PMID 40995744

**Ghi chú nguồn:** PubMed «partial»: một chuỗi MeSH + từ tự do PI chọn (chạy lại 2026-10-14) kèm nhánh KHÔNG lọc thiết kế để đối chiếu recall; Europe PMC 3 nhánh (2026-10-14, gói G0_TIM_BO_SUNG_PRISMA_S) + nguồn bổ sung — chưa phải tổng quan hệ thống. ClinicalTrials.gov: tra lại 2026-10-14 bằng chuỗi PubMed đã bỏ thẻ trường — 5 hồ sơ khớp chữ, 3 đang/sắp tuyển (NCT07602231, NCT07555704, NCT07540637); theo tiêu đề cả 5 khác chủ đề (phẫu thuật dây chằng, phục hồi chóp xoay, viêm gan B, trầm cảm, PTSD) — PI đánh giá chồng lấn ở G0-HUMAN-08 (chủ yếu phủ thử nghiệm can thiệp). WHO ICTRP không có API — PI đã tự tra 2026-10-11 (gate_params.G0.registry_manual_checked.ictrp). Nguồn trong nước (Tạp chí Y học Việt Nam, Y Dược học Quân sự…): bản nháp cũ De-cuong_Hai-long-C1a_BVQY175.md (dòng 154, §3.5) còn ô [CẦN CHỦ NHIỆM GHI]; bản nộp Hội đồng DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md Bảng 3.1 đã điền đủ chiến lược tìm. Bổ sung 2026-10-11: nguồn trong nước tra qua Crossref (2 truy vấn tiếng Việt) — «partial»: chỉ phủ tạp chí có DOI; WHO ICTRP PI đã tự tra 2026-10-11. Bổ sung 2026-10-17: lượt tìm nhắm đúng thời gian chờ × hài lòng và ICC/đa mức trên PubMed, Europe PMC, Crossref tiếng Việt (§7 G0_TIM_BO_SUNG_PRISMA_S).

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

> ✅ **Đã có quyết định thiết kế:** `cross_sectional` theo thiết kế đã ghim ở G1 — dòng «Ưu tiên 1» bên dưới theo quyết định đó, KHÔNG suy từ số hit; mục này chỉ còn giá trị lịch sử.
```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Thiết kế `cross_sectional` theo thiết kế đã ghim ở G1...
│   Lý do: suy từ 1 SR/MA · 1 RCT · 15 quan sát (số hit, chưa sàng lọc)
│   Hạn chế: [CẦN BÁC SĨ NÊU — khả thi tại đơn vị?]         │
├─────────────────────────────────────────────────────────────┤
│ Ưu tiên 2 (phương án thay thế): [CẦN BÁC SĨ ẤN ĐỊNH]     │
│   Lý do: [CẦN BÁC SĨ NÊU]                                 │
│   Hạn chế: [CẦN BÁC SĨ NÊU]                               │
└─────────────────────────────────────────────────────────────┘
```

**Chuẩn báo cáo DỰ KIẾN** (theo ưu tiên 1; G1 chốt lại theo thiết kế thật):
- Mã thiết kế suy được: `cross_sectional`
- Chuẩn báo cáo: STROBE
- Chuẩn đề cương: Protocol định trước; đăng ký nếu cần minh bạch

*(Chuyển `thiet-ke-nghien-cuu` quyết định chi tiết ở G1)*

---

## PHẦN 6 — TIÊU CHÍ QUA CỔNG G0

Hệ chấm bằng `tools/g0_quality_gate.py`; báo cáo đầy đủ ở `G0_QUALITY_REPORT.md`.
**Ô tick dưới đây chỉ để đọc — nơi hệ ĐỌC THẬT là `study_meta.json → gate_params.G0`.**

```
PHẦN MÁY LÀM ĐƯỢC (tự động)
☑ Topic đề tài đã có
☑ Truy vấn PubMed đã chạy (16 bài tải về / 16 PMID duy nhất)
☑ Khoảng trống nghiên cứu đã phân tích
☑ T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2) có và đạt kiểm máy (G0-AUTO-09)
☑ Đã tra đăng ký nghiên cứu đang tiến hành

PHẦN CHỈ BÁC SĨ QUYẾT ĐƯỢC (hệ KHÔNG tự điền; ☑ = ĐÃ GHI trong gate_params — đạt hay không do bộ chấm quyết)
☑ PICO/PECO 4 thành phần            → gate_params.G0.population/intervention/comparison/outcomes (khung khác: .khung_cau_hoi = pcc|spider)
☑ Kết cục CHÍNH duy nhất + thang đo + thời điểm → .primary_outcome{,_measure,_timepoint}
☑ Đối chiếu bộ kết cục cốt lõi (COMET) + vì sao quan trọng với người bệnh → .bo_ket_cuc_cot_loi/.ket_cuc_quan_trong_voi_nguoi_benh
☑ Giả thuyết H0/H1 + chiều kỳ vọng  → .hypothesis_h0/.hypothesis_h1/.expected_direction
☑ Loại câu hỏi + loại kiểm định     → .question_type/.test_type
☑ FINER 5 tiêu chí, MỖI khoá một câu «ĐẠT — <lý do>» → .finer_feasible/_interesting/_novel/_ethical/_relevant
☑ Đã đọc lại bằng chứng + biện minh tính mới (bỏ nhãn [DỰ THẢO …]) → .evidence_reviewed_confirmed/.novelty_justification
☑ Tự tra WHO ICTRP, ghi NGÀY tra  → .registry_manual_checked = {"ictrp": "YYYY-MM-DD"}
☑ Chốt PICO (vai trò + thời điểm + dấu nội dung) → .pico_confirmed/.reviewed_by_role/.reviewed_at/.dau_van_tay_chot
```

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study hai-long-benh-nhan-C1a-BVQY175 --gate G0`):
> PI đã chốt G0 lúc 2026-12-15T14:06:47+07:00. Nếu bộ chấm báo dấu vân tay lệch (G0-HUMAN-07) thì chỉ cần chốt lại; các bước 1–4 dưới đây là quy trình lần đầu.
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study hai-long-benh-nhan-C1a-BVQY175` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study hai-long-benh-nhan-C1a-BVQY175 --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
