# A1 — CÂU HỎI NGHIÊN CỨU & PICO | btm-dtd2-ngoai-tru-BVQY175
> Tạo tự động: 2026-12-22 04:49 | Dựng lại văn bản từ lượt tra PubMed thật ngày 2026-10-25 (không tra lại)
> PICO, giả thuyết và FINER ĐÃ được PI chốt — PHẦN 1/1b/2 hiển thị giá trị đã chốt (chỉ đọc); khung soạn lần đầu được ẩn.
> Thứ G0 làm được là dựng NỀN BẰNG CHỨNG (PHẦN 3) và chỉ ra khoảng trống (PHẦN 4) để bác sĩ
> viết PICO có căn cứ. (Câu cũ ở dòng này ghi "xác nhận hoặc chỉnh PICO, không điền
> lại từ đầu" — đã bỏ 2026-07-28 vì mô tả sai việc hệ thật sự làm.)
>
> ⚠️ **NƠI CHỐT chính thức KHÔNG phải file này** mà là `study_meta.json →
> gate_params.G0` (file .md này bị GHI ĐÈ mỗi lần chạy lại G0). Sau khi điền, chạy:
> `python tools/g0_quality_gate.py --study btm-dtd2-ngoai-tru-BVQY175`
> Cần bác sĩ kiểm chứng.

---

## PHẦN 1 — PICO / PECO (đã chốt — chỉ đọc)

> **Đã ghi trong `study_meta.json → gate_params.G0`** — PI chốt lúc 2026-12-15T14:07:28+07:00 (vai chủ nhiệm đề tài; dấu vân tay lúc chốt f1c3b968ecef9dea). Khối này CHỈ ĐỌC; khung bên dưới chỉ dùng khi soạn lần đầu.
>
> - **P — Quần thể:** Người từ 18 tuổi, chẩn đoán đái tháo đường típ 2 (ICD-10 E11), quản lý ngoại trú tại Khoa Khám bệnh BVQY175, có ít nhất 2 lượt khám trong cửa sổ hồi cứu 01/01/2026–31/12/2026; loại trừ: lọc máu hoặc ghép thận, có thai, đái tháo đường típ 1 hoặc thể khác.
> - **I/E — Can thiệp/phơi nhiễm:** Không có can thiệp — nghiên cứu quan sát hồi cứu. Biến giải thích cho mục tiêu phụ 4: tuổi, giới, nhóm đối tượng khám (quân nhân / BHYT / dịch vụ); thời gian mắc ĐTĐ, HbA1c gần nhất, đang dùng insulin, số thuốc hạ glucose; tăng huyết áp, BMI, bệnh tim mạch do xơ vữa hoặc suy tim; số lượt khám trong cửa sổ, phòng khám theo dõi chính (nội tiết / nội chung).
> - **C — So sánh:** Không có nhóm so sánh ngoài — thiết kế mô tả cắt ngang có phân tích.
> - **O — Kết cục chính:** Tỷ lệ người ĐTĐ típ 2 ngoại trú được xét nghiệm đủ UACR + creatinin trong 12 tháng
> - **Thang/công cụ đo kết cục chính:** Biến nhị phân trích từ kết quả xét nghiệm trong HIS (có/không có cả hai xét nghiệm trong cửa sổ); báo cáo tỷ lệ % kèm KTC 95%
> - **Thời điểm đo:** Cửa sổ hồi cứu 12 tháng: 01/01/2026–31/12/2026
> - **Loại câu hỏi:** descriptive
> - **Loại kiểm định:** descriptive

**Topic đề tài:** Thực trạng phát hiện và điều trị bảo vệ thận ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú tại Bệnh viện Quân y 175 theo KDIGO 2022, KDIGO 2024 và ADA 2026
**Truy vấn PubMed:** `("Diabetes Mellitus, Type 2"[Mesh] OR "type 2 diabetes"[tiab]) AND ("Renal Insufficiency, Chronic"[Mesh] OR "Diabetic Nephropathies"[Mesh] OR "chronic kidney disease"[tiab] OR albuminuria[tiab]) AND ("Guideline Adherence"[Mesh] OR "Practice Patterns, Physicians'"[Mesh] OR "care gap"[tiab] OR "albuminuria testing"[tiab] OR "albuminuria screening"[tiab] OR undiagnosed[tiab] OR underdiagnos*[tiab] OR underuse[tiab] OR underutili*[tiab]) AND (outpatient*[tiab] OR "Ambulatory Care"[Mesh] OR "Primary Health Care"[Mesh] OR "primary care"[tiab]) AND 2019:2026[dp]`

> Sửa PICO thì sửa `study_meta.json → gate_params.G0` rồi PI chốt lại (G0-HUMAN-07).

---

## PHẦN 1b — GIẢ THUYẾT (đã chốt — chỉ đọc)

> H0, H1, loại kiểm định và chiều kỳ vọng đã ghi ở khối PHẦN 1 (`gate_params.G0`).

---

## PHẦN 2 — KIỂM FINER (đã chốt — chỉ đọc)

- **F — Khả thi:** ĐẠT có điều kiện — điều kiện: chủ nhiệm tự trích dữ liệu bằng cách mở từng hồ sơ trên phần mềm eHospital (HIS của BVQY175) và lập được danh sách người bệnh có mã E11 khám ngoại trú năm 2026 làm khung chọn mẫu; hồ sơ eHospital có kết quả creatinin, UACR, mã ICD-10 và đơn thuốc của cửa sổ 01/01/2026–31/12/2026; cỡ mẫu ngẫu nhiên theo G3 để khối lượng trích thủ công nằm trong thời gian thu thập. Rủi ro đã biết: UACR làm ở cơ sở khác không có trong eHospital ⇒ ghi là hạn chế và phân tích độ nhạy.
- **I — Có giá trị khoa học:** ĐẠT — trả lời trực tiếp mức bỏ sót xét nghiệm và điều trị bảo vệ thận tại Khoa Khám bệnh; y văn nước ngoài cho thấy chỉ 24,9% đến 43,3% được làm UACR (PMID 38922613, 33722396).
- **N — Tính mới:** ĐẠT ở mức «mở rộng bối cảnh» — không mới trên thế giới; trong nước chủ yếu đo tỷ lệ BTM hoặc kê đơn ở người đã có BTM; trong phạm vi PubMed + Crossref đã tra (2026-10-25) chưa thấy bài đo cả chuỗi xét nghiệm → ghi nhận → điều trị ở ĐTĐ típ 2 ngoại trú bệnh viện quân đội.
- **E — Đạo đức:** ĐẠT — hồi cứu hồ sơ, không can thiệp, rủi ro tối thiểu; khử định danh ngay khi trích xuất, chỉ dùng mã nghiên cứu ẩn danh, không lấy trường định danh nào; hình thức đồng thuận (miễn hay rút gọn) do Hội đồng Y đức Bệnh viện Quân y 175 quyết định.
- **R — Liên quan thực hành:** ĐẠT — phục vụ cải tiến chất lượng chăm sóc bệnh mạn ngoại trú tại chính BVQY175; tạp chí đích là Tạp chí Y Dược Thực hành 175; là số liệu nền cho nghiên cứu can thiệp nhắc xét nghiệm tiếp nối.

**Thông tin máy (từ PubMed thật):** mức bằng chứng YẾU — mới 1 RCT (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan); SR/MA 0 · RCT 1 · guideline 0 · quan sát 27; năm mới nhất 2026; sau sàng lọc (G0-T3): Sau sàng lọc 62 bản ghi PubMed: 0 bài liên quan trực tiếp trong nền G0 (đếm lại 2026-12-14 sau đọc toàn văn, CAPA-20261214-01 và CAPA-20261214-02; đếm lại 2026-12-15 sau hai lượt kiểm máy API; đếm lại 2026-12-16 theo CAPA-20261216-01 — PMID 40667713 chuyển gián tiếp); liên quan gián tiếp có nghiên cứu quan sát hồi cứu trên dữ liệu chăm sóc ban đầu ở Úc (PMID 40667713 — BTM xác nhận theo KDIGO, tỷ lệ kê SGLT2i tính trên mọi người BTM ở mọi mức eGFR và trên nhóm đủ tiêu chuẩn thử nghiệm eGFR ≥ 20 kèm UACR ≥ 22,6 mg/mmol, khác mẫu số của kết cục phụ 3b), các nghiên cứu hồi cứu ở Hoa Kỳ đo xét nghiệm creatinin + UACR ở quần thể chưa biết BTM (PMID 38922613, 33722396) và nghiên cứu ở Tây Ban Nha, Kenya và Thái Lan (PMID 41741270, 32111192, 39507052), một nghiên cứu cắt ngang chăm sóc ban đầu ở Girona Sud, Catalonia cho số trái chiều — 95,91% trong 16.404 người ĐTĐ típ 2 được làm CẢ eGFR và UACR ít nhất một lần, không theo cửa sổ 12 tháng (PMID 41276836) — và 1 RCT can thiệp nhắc xét nghiệm (PMID 42031191); bổ sung 1 tổng quan hệ thống + phân tích gộp tỷ lệ xét nghiệm albumin niệu (PMID 41345917). Trong nước (Crossref): nhiều nghiên cứu cắt ngang về TỶ LỆ BTM ở ĐTĐ típ 2 ngoại trú (1 bài liên quan trực tiếp: doi:10.32895/hcjm.m.2025.11.21; doi:10.34071/jmp.2026.5.914 chuyển gián tiếp 2026-12-21 theo CAPA-20261221-01 — tiêu chuẩn loại trừ thu hẹp quần thể, kết cục bệnh thận ĐTĐ hẹp hơn) và vài nghiên cứu mô tả kê đơn; một nghiên cứu nội trú đo tỷ lệ làm UACR (PMID 41916900). G0 không chấm GRADE cho tập này..

---

## PHẦN 3 — BẰNG CHỨNG HIỆN CÓ (THẬT — từ PubMed — 2026-10-25)

> **Lưu ý:** Danh sách dưới đây là kết quả THẬT từ PubMed E-utilities — PMID được xác minh TỒN TẠI trên PubMed. Trạng thái rút bài KHÔNG được khẳng định ở đây: xem §3.0 (nếu agent đã kiểm) và guardrail R1C trong G0_checkpoint.json; không kiểm được là «chưa kiểm», không phải «chưa bị rút».
> Bác sĩ cần đọc toàn văn để kiểm chứng nội dung.
> Mỗi tiêu đề mục ghi RỜI hai con số: ~số hit (toàn kho PubMed) và số bài hệ đã tải
> về (bị chặn bởi `--max-results`) — trước 2026-07-28 hai số này bị trộn làm một.
> Phạm vi: MỘT truy vấn PubMed `("Diabetes Mellitus, Type 2"[Mesh] OR "type 2 diabetes"[tiab]) AND ("Renal Insufficiency, Chronic"[Mesh] OR "Diabetic Nephropathies"[Mesh] OR "chronic kidney disease"[tiab] OR albuminuria[tiab]) AND ("Guideline Adherence"[Mesh] OR "Practice Patterns, Physicians'"[Mesh] OR "care gap"[tiab] OR "albuminuria testing"[tiab] OR "albuminuria screening"[tiab] OR undiagnosed[tiab] OR underdiagnos*[tiab] OR underuse[tiab] OR underutili*[tiab]) AND (outpatient*[tiab] OR "Ambulatory Care"[Mesh] OR "Primary Health Care"[Mesh] OR "primary care"[tiab]) AND 2019:2026[dp]`; xếp nhánh theo BỘ LỌC PubMed, không phải đọc bài —
> mức liên quan và thiết kế thật ở §3.0.

### 3.0 Sàng lọc mức liên quan và tóm lược (agent `tong-quan-y-van` đọc bài)
Nguồn: `G0_TONG_HOP_BANG_CHUNG_btm-dtd2-ngoai-tru-BVQY175.json` — soạn bởi `tong-quan-y-van (phiên Claude Code, điều phối trực tiếp — CHƯA qua đánh giá chéo hội đồng cổng)` ngày 2026-10-25 (đọc tiêu đề + tóm tắt PubMed (connector PubMed) cho 62 PMID của lượt tìm G0 và tóm tắt Crossref cho nguồn trong nước; CHƯA đọc toàn văn; 2026-12-14 (CAPA-20261214-01): đọc TOÀN VĂN các nguồn PMID 41345917, 30238781, 40428801, 42541306, 32111192, 35101868 và bốn nguồn trong nước đổi mức liên quan; 2026-12-14 (CAPA-20261214-02): phân xử kiểm máy toàn văn — PMID 39507052, 40335370, doi:10.51298/vmj.v545i1.12165 xếp lại gián tiếp; PMID 32105769 (chỉ tóm tắt) dời sang nguồn bổ sung, gián tiếp; 2026-12-15 (CAPA-20261214-02): phân xử lượt kiểm máy API 15/12 — PMID 41741270 xếp lại gián tiếp (đọc toàn văn giấy phép CC BY 4.0, phần hạn chế); câu xếp lại 14/12 trong tong_hop thôi nêu tên PMID 38958872, 37712156 (hai nguồn không thực nghiệm ở nhánh không lọc, gián tiếp, nguồn bổ sung — ghi sổ sách, không là căn cứ); 2026-12-16 (CAPA-20261216-01): đối chiếu TOÀN BỘ nhãn mức liên quan với sổ bản ghi nguồn có câu neo lập mù (nguon_g0/BAN_GHI_NGUON_G0_btm-dtd2-ngoai-tru-BVQY175.json) — 2 nhãn lệch do bác sĩ phân xử 2026-12-16 («Duyệt theo đề xuất»): PMID 40667713 → gián tiếp, doi:10.52389/ydls.v0i0.879 → không liên quan; PMID 41358900 (ADA 2026 mục 9) chưa neo được — toàn văn ADA chỉ đọc qua làn Chrome có phiên bác sĩ mở; doi:10.59354/ydth175.2023.227 — PDF lưu theo lời bác sĩ «Duyệt cả hai» 2026-12-16, đọc toàn văn: Bảng 3 đo chọn SGLT2-i hoặc đồng vận GLP-1 ở người kèm bệnh thận mạn ⇒ xếp lại gián tiếp (khác cách thao tác hoá kết cục phụ 3, quần thể con)). **ĐỀ XUẤT — PI duyệt.**

| PMID | Thiết kế thật | Liên quan | Tóm tắt | Ghi chú |
|---|---|---|---|---|
| 30238781 | Cắt ngang trên số liệu nền cohort PROVALID, chăm sóc ban đầu 5 nước châu Âu | gián tiếp | 34,8% có bằng chứng bệnh thận do ĐTĐ, xác định ở MỘT thời điểm lúc tuyển (eGFR ≤ 60 ml/phút/1,73 m² hoặc albumin niệu ≥ 30 mg/g creatinin trên một mẫu nước tiểu buổi sáng; không đòi tồn tại ≥ 3 tháng); tỷ lệ dùng thuốc chẹn hệ renin–angiotensin là 76,0% trên TOÀN BỘ người ĐTĐ típ 2 (66,7% đến 87,4% giữa các nước) và 84,6% ở người có albumin niệu A2–A3 (73,9% đến 94,9%; Bảng 5) — đo tuân thủ ADA/KDIGO ở chăm sóc ban đầu. Đọc toàn văn 2026-11-30. | Bệnh thận do ĐTĐ xác định ở một lần đo lúc tuyển; tỷ lệ dùng thuốc chẹn hệ renin–angiotensin đo trên toàn mẫu và nhóm A2–A3 không giới hạn tăng huyết áp ⇒ khác cách thao tác hoá kết cục phụ. [phân xử 2026-12-14 theo thang bác sĩ chốt 2026-11-18, nguyên tắc 21/11; CAPA-20261214-01] |
| 32111192 | Cắt ngang, phòng khám ngoại trú bệnh viện hạt (Kenya) | gián tiếp | 385 người ĐTĐ típ 2 ngoại trú chưa có chẩn đoán BTM hoặc suy tim trong hồ sơ: 39,0% (KTC 95%: 34,3–44,2) có eGFR < 60 mL/phút/1,73 m² (Cockcroft–Gault, một lần đo creatinin; giai đoạn 3–5 theo KDIGO) và 32,7% có albumin niệu (một mẫu nước tiểu, que bán định lượng); các trường hợp này trước đó chưa được nhận biết — bối cảnh nước thu nhập thấp-trung bình. Đọc toàn văn PMC7048110 2026-12-14. | BTM xác định bằng một lần đo creatinin và một mẫu nước tiểu, không xác nhận ≥ 3 tháng ⇒ đo hẹp hơn kết cục BTM theo KDIGO. [phân xử 2026-12-14 theo thang bác sĩ chốt 2026-11-18, nguyên tắc 21/11; CAPA-20261214-01] |
| 33722396 | Cohort hồi cứu, CSDL bảo hiểm có kết quả xét nghiệm (Hoa Kỳ) | gián tiếp | 1.881.447 người ĐTĐ típ 2: 84,8% có ít nhất một xét nghiệm creatinin trong năm theo dõi nhưng chỉ 43,3% có UACR; dưới một nửa có đủ cả hai — tuân thủ sàng lọc mang tính chọn lọc. | Loại người đã có bệnh thận lúc nền ⇒ quần thể con (đề tài gồm cả người đã có BTM); kết cục đo theo LỆNH xét nghiệm creatinin + albumin niệu trong năm theo dõi ⇒ gián tiếp. [phân xử 2026-12-15 lượt kiểm máy API lần 2, nguyên tắc 21/11; CAPA-20261214-02] |
| 35177470 | Cắt ngang, trích xuất EMR phòng khám đa khoa (Úc) | gián tiếp | Chỉ 17% người có nguy cơ được xét nghiệm chẩn đoán BTM đúng khuyến cáo; 6,7% có xét nghiệm gợi ý BTM nhưng chưa được mã hoá chẩn đoán — cách đo BTM chưa ghi nhận từ dữ liệu thường quy. | — |
| 35606699 | Cắt ngang, EMR chăm sóc ban đầu (Bắc Alberta, Canada) | gián tiếp | Một phần tư bệnh nhân có chỉ định tim–thận cho SGLT2i/GLP-1 RA; dùng SGLT2i ở nhóm này thấp hơn nhóm không có chỉ định (14,9% so với 21,2%). | — |
| 36066519 | Cắt ngang, kho dữ liệu Veterans Health Administration (Hoa Kỳ) | gián tiếp | Khác biệt chủng tộc trong kê SGLT2i/GLP-1 RA ở ĐTĐ típ 2 có ít nhất 2 lượt khám chăm sóc ban đầu; bối cảnh hệ thống y tế cựu quân nhân nhưng không đo xét nghiệm thận. | — |
| 36352203 | Cohort hồi cứu, 23 cơ sở chăm sóc ban đầu (Bronx, Hoa Kỳ) | gián tiếp | 7199 bệnh nhân bệnh thận ĐTĐ: 80,3% có khoảng trống kê SGLT2i và 42,0% có khoảng trống kê RAASi; người đạt đích HbA1c dễ có khoảng trống kê SGLT2i hơn (aOR 2,32), người đạt đích huyết áp dễ có khoảng trống kê RAASi hơn (aOR 1,34). | Bệnh thận ĐTĐ xác định bằng MỘT lần protein/albumin niệu dương tính (chưa xác nhận ≥ 3 tháng); khoảng trống RAASi tính trên mọi người bệnh thận ĐTĐ, không giới hạn THA + albumin niệu ⇒ khác cách thao tác hoá phụ 1 và phụ 3 ⇒ gián tiếp. [phân xử 2026-12-15 lượt kiểm máy API lần 2, nguyên tắc 21/11; CAPA-20261214-02] |
| 38647229 | Hồi cứu hồ sơ bệnh án điện tử (Atrius Health, Hoa Kỳ) | gián tiếp | 10.631 người ĐTĐ típ 2 kèm ASCVD, BTM hoặc suy tim (Atrius Health, Hoa Kỳ): chỉ 354 người (3,3%) được khởi trị SGLT2i trong thời gian nghiên cứu; số lượt khởi trị trung bình tăng từ 5 lên 7 mỗi tuần sau khi ADA 2022 công bố. | — |
| 38719510 | Nghiên cứu triển khai thí điểm (hiệu quả–triển khai), hệ thống y tế học thuật | gián tiếp | Tư vấn điện tử chủ động đa chuyên ngành để tăng kê SGLT2i/RAASi cho ĐTĐ típ 2 + BTM — gợi ý can thiệp cho giai đoạn sau. | — |
| 38922613 | Cohort hồi cứu, 20 hệ thống y tế mạng PCORnet (Hoa Kỳ) | gián tiếp | Trong 316 234 người lớn ĐTĐ típ 2 chưa biết BTM, chỉ 24,9% được làm cả creatinin lẫn UACR, 18,6% không có xét nghiệm nào; phân tích riêng việc kê ACEi/ARB và SGLT2i — khung đo gần nhất với đề tài. | Nhóm sàng lọc chỉ gồm người CHƯA biết BTM (loại eGFR < 60 trong 12 tháng trước) ⇒ quần thể con (đề tài gồm cả người đã có BTM); khung 15 tháng quanh lượt khám chỉ mục; nhóm điều trị giới hạn eGFR 30–90 và UACR 200–5000 mg/g ⇒ khác cách thao tác hoá phụ 3 ⇒ gián tiếp — áp nhất quán cùng lý do với PMID 33722396. [phân xử 2026-12-15 lượt kiểm máy API lần 2 (phát hiện ngoài phiếu, đọc toàn văn CC BY-NC-ND), nguyên tắc 21/11; CAPA-20261214-02] |
| 39487060 | Cắt ngang hồi cứu lặp lại 2019–2023, CSDL Intego (chăm sóc ban đầu Bỉ) | gián tiếp | BTM chiếm 23,7% người ĐTĐ típ 2 năm 2023. Trong 9.088 người ĐTĐ típ 2 có bệnh tim mạch do xơ vữa, suy tim hoặc BTM (41,8%), 1.632 người được kê SGLT2i hoặc GLP-1 RA, tức 18,0% — tính lại theo đúng cách tính trên nhóm mẹ mà bài tự khai; con số «7,5%» bài nêu bằng 1.632 chia cho toàn bộ 21.764 người ĐTĐ típ 2 (lỗi mẫu số của bài; riêng SGLT2i đã 9,6–15,5% và riêng GLP-1 RA 9,2–11,5% ở từng nhóm). Đọc toàn văn 2026-11-30. | — |
| 39507052 | Cắt ngang lặp lại 2013/14–2021/22, chăm sóc ban đầu (Thái Lan) | gián tiếp | Chín chỉ số chất lượng chăm sóc ĐTĐ, có xét nghiệm albumin niệu và kê ACEi/ARB; năm 2021/22 chỉ 3/9 chỉ số đạt từ 70% — bằng chứng Đông Nam Á gần bối cảnh Việt Nam. | Chỉ số xét nghiệm là que nhúng VÀ/HOẶC UACR hằng năm (không kèm creatinin) ⇒ khác cách thao tác hoá kết cục chính; kê ACEi/ARB tính ở người BTM hoặc có albumin niệu, không giới hạn tăng huyết áp; không đo SGLT2i ⇒ gián tiếp (tiền lệ PMID 30238781). [phân xử 2026-12-14 kiểm máy toàn văn, nguyên tắc 21/11; CAPA-20261214-02] |
| 40037768 | Cohort hồi cứu, CPRD (Anh) | gián tiếp | Tuân thủ chuẩn chăm sóc ở người có ít nhất 2 trong 3 bệnh suy tim, BTM, ĐTĐ típ 2; ở nhóm BTM + ĐTĐ típ 2, tỷ lệ kê ức chế hệ renin-angiotensin là 64,1%. | — |
| 40057872 | Cắt ngang, EHR phòng khám ngoại trú (Virginia) | gián tiếp | Tỷ lệ kê SGLT2i/GLP-1 RA theo chuyên khoa tim mạch, nội tiết, chăm sóc ban đầu ở ĐTĐ típ 2 kèm ASCVD, suy tim hoặc BTM. | — |
| 40667713 | Cohort hồi cứu, CSDL MedicineInsight (chăm sóc ban đầu Úc) | gián tiếp | Trong 114 499 người ĐTĐ típ 2, 32,1% có BTM; SGLT2i được kê cho 14,4% người có BTM và 13,6% người không BTM — khoảng trống điều trị không phụ thuộc tình trạng BTM. | Gián tiếp — khác cách thao tác hoá (thang 21/11 (2)): tỷ lệ kê SGLT2i tính trên MỌI người BTM ở mọi mức eGFR (14,4%) và trên nhóm đủ tiêu chuẩn thử nghiệm eGFR ≥ 20 KÈM UACR ≥ 22,6 mg/mmol (17,8%) — khác mẫu số «BTM có eGFR ≥ 20» của kết cục phụ 3b (toàn văn PMC12409226); BTM xác nhận theo KDIGO (hai lần cách ≥ 90 ngày) nên vẫn liên quan; sửa từ «trực tiếp» — phân xử bác sĩ 2026-12-16 (CAPA-20261216-01, đối chiếu bản ghi nguồn có câu neo — doi_chieu_nguon_g0). |
| 40902917 | Hồi cứu + can thiệp giáo dục trước–sau, một bệnh viện cộng đồng (Hoa Kỳ) | gián tiếp | Mô tả kê RAASi/SGLT2i ở BTM + ĐTĐ típ 2 tại chăm sóc ban đầu; tăng kali máu và eGFR dưới 30 là rào cản khởi trị RAASi; có UACR trong năm liên quan tỷ lệ kê SGLT2i cao hơn; sau giáo dục, sàng lọc UACR hằng năm tăng 44%. | Kê RAASi/SGLT2i tính trên mọi người BTM + ĐTĐ típ 2 (không giới hạn THA + albumin niệu như phụ 3a, không giới hạn eGFR ≥ 20 như phụ 3b), sàng lọc chỉ UACR (hẹp hơn kết cục chính UACR + creatinin); toàn văn là bản thuê bao không đọc được ⇒ không chứng minh được khớp phụ 3 ⇒ gián tiếp (fail-closed). [phân xử 2026-12-15 lượt kiểm máy API lần 2, nguyên tắc 21/11; CAPA-20261214-02] |
| 41220901 | Cắt ngang, EMR 60 phòng khám chăm sóc ban đầu (Michigan) | gián tiếp | 19,9% người mới chẩn đoán ĐTĐ típ 2 được kê SGLT2i hoặc GLP-1 RA trong 3 tháng; có phân tích nhóm nguy cơ tim–thận. | — |
| 41276836 | Cắt ngang, hồ sơ điện tử chăm sóc ban đầu Girona Sud (Catalonia) | gián tiếp | Đánh giá thực hành sàng lọc BTM bằng eGFR + UACR trên 230.922 người; sàng lọc thường gặp hơn ở người ĐTĐ típ 2 và tăng huyết áp: 95,91% trong 16.404 người ĐTĐ típ 2 được làm CẢ eGFR và UACR ít nhất một lần (trái chiều với các nghiên cứu Hoa Kỳ); ở người ĐTĐ típ 2, 37,1% đủ tiêu chuẩn xét nghiệm của BTM nhưng 19,8% có chẩn đoán BTM; thuốc bảo vệ thận chủ yếu dùng ở giai đoạn sớm. Đọc toàn văn 2026-12-22. | Có số riêng ĐTĐ típ 2 về làm cả eGFR và UACR, nhưng tính «ít nhất một lần», không theo cửa sổ 12 tháng; BTM theo một lần đo, không xác nhận tồn tại ≥ 3 tháng ⇒ khác cách thao tác hoá kết cục chính và phụ 1–2. [bổ sung 2026-12-22, đọc toàn văn; CAPA-20261221-01] |
| 41358900 | Hướng dẫn thực hành (ADA Standards of Care 2026, mục 9) | gián tiếp | Hướng dẫn chọn thuốc hạ glucose theo bệnh kèm tim–thận — đọc cùng mục 11 (PMID 41358881). | — |
| 41741270 | Cắt ngang đa trung tâm, phân tích thứ cấp có kế hoạch của DIAMOND2 (chăm sóc ban đầu Tây Ban Nha) | gián tiếp | BTM theo KDIGO 2024 (eGFR dưới 60 và/hoặc uACR từ 30 mg/g): tỷ lệ thật 32,0%, trong đó 54% chưa được chẩn đoán; SGLT2i kê cho 45,2% BTM đã chẩn đoán và 40,0% BTM chưa chẩn đoán; dùng hồi quy Poisson phương sai vững — mẫu thiết kế để đối chiếu. BTM xếp theo eGFR và/hoặc uACR MỘT thời điểm (lần khám ĐTĐ cuối năm 2022), không xác nhận tồn tại ≥ 3 tháng (bài tự nêu ở phần hạn chế); người thiếu eGFR hoặc uACR xếp riêng «thiếu dữ liệu». | BTM xếp theo một lần đo, chưa xác nhận ≥ 3 tháng ⇒ khác cách thao tác hoá kết cục phụ 1 (BTM xác nhận bằng hai lần đo cách ≥ 90 ngày) và phụ 2; không đo tỷ lệ làm đủ UACR + creatinin ⇒ gián tiếp (tiền lệ PMID 40335370). [phân xử 2026-12-15 lượt kiểm máy API (phát hiện ngoài phiếu, đọc toàn văn CC BY), nguyên tắc 21/11; CAPA-20261214-02] |
| 41905685 | Cắt ngang, dữ liệu EHR phòng khám ngoại trú (Virginia, Hoa Kỳ) | gián tiếp | So sánh tỷ lệ kê SGLT2i/GLP-1 RA giữa phòng khám chăm sóc ban đầu có và không có dược sĩ, ở người ĐTĐ típ 2 kèm bệnh tim mạch hoặc BTM. Chạm trục điều trị bảo vệ thận nhưng trọng tâm là mô hình dược sĩ. | — |
| 42031191 | RCT (bác sĩ được ngẫu nhiên nhận cảnh báo điện tử), CKD-DETECT | gián tiếp | 400 người ĐTĐ típ 2 ngoại trú chưa làm UACR trong 12 tháng: UACR được chỉ định ở 36,0% nhóm cảnh báo so với 11,5% nhóm chứng (OR 5,71); không có kê mới thuốc liên quan BTM — cơ sở cho bài can thiệp tiếp nối. | — |
| 42575755 | Cohort hồi cứu đa vùng (Tây Ban Nha), bộ 15 chỉ số chất lượng | gián tiếp | 30.111 người ĐTĐ típ 2; đa số chỉ số quá trình dưới 70%; 60% người có bệnh tim mạch hoặc BTM dùng SGLT2i hoặc GLP-1 RA — mẫu cách dựng chỉ số chất lượng từ dữ liệu thường quy. | — |
| 42838586 | Cắt ngang quan sát, phòng khám nội khoa ngoại trú tuyến cuối (Trung Âu) | gián tiếp | 1933 người ngoại trú nội khoa có nguy cơ được sàng lọc: tỷ lệ BTM 32,5%; cứ 5,2 người sàng lọc phát hiện 1 ca mới; dùng SGLT2i 42% — bối cảnh nội khoa ngoại trú tuyến cuối gần với BVQY175. | — |
| 30136354 | Cohort hồi cứu đa trung tâm (DARWIN-T2D, Ý) | không liên quan | Hiệu quả của dapagliflozin so với thuốc hạ glucose khác lên albumin niệu và eGFR trong thực hành. | Đo hiệu quả thuốc, không đo khoảng trống chăm sóc. |
| 32799429 | Cắt ngang đa trung tâm (Qatar) | không liên quan | Tỷ lệ bệnh thần kinh ngoại biên do ĐTĐ ở chăm sóc ban đầu và thứ cấp. | Kết cục là bệnh thần kinh, không phải BTM hay chăm sóc thận. |
| 32900590 | Quan sát tiến cứu, phòng khám ĐTĐ một bệnh viện đại học | không liên quan | Tầm soát rung nhĩ im lặng bằng máy ghi điện tim ở người ĐTĐ. | Chủ đề rung nhĩ/đột quỵ, không liên quan chăm sóc thận. |
| 37922316 | Cohort, mô hình đa trạng thái, CPRD Aurum (Anh) | không liên quan | Tiến triển đa bệnh theo đặc điểm xã hội trên dữ liệu chăm sóc ban đầu. | Đo tiến triển đa bệnh, không đo xét nghiệm, ghi nhận hay điều trị thận. |
| 41358893 | Hướng dẫn thực hành (ADA Standards of Care 2026, mục 2) | không liên quan | Tiêu chuẩn chẩn đoán và phân loại ĐTĐ — dùng cho định nghĩa ca ĐTĐ típ 2 khi chọn mẫu. | Hướng dẫn chẩn đoán và phân loại ĐTĐ — khái niệm khác chuỗi chăm sóc thận; vẫn là tài liệu phương pháp cho định nghĩa ca. [phân xử 2026-12-14 theo thang bác sĩ chốt 2026-11-18, nguyên tắc 21/11; CAPA-20261214-01] |
| 41494416 | Cắt ngang hồi cứu, CSDL chăm sóc ban đầu SIDIAP (Catalonia) | không liên quan | Quản lý ĐTĐ típ 2 ở người suy yếu so với hướng dẫn trên 594.777 bệnh nhân; BTM chỉ là một tiêu chí phụ của suy yếu. | quần thể con (người suy yếu), khác khái niệm chính (điều trị hạ glucose) [phân xử 2026-11-21 theo thang mức liên quan bác sĩ chốt 2026-11-18] |

**Nguồn bổ sung ngoài truy vấn G0** (kèm cách tìm — PRISMA-S):

> Thêm/bớt nguồn bổ sung làm đổi dấu vân tay G0 ⇒ xác nhận G0 cũ hết hiệu lực, PI chốt lại (G0-HUMAN-07). Bài lạc đề của nhánh KHÔNG lọc nằm ở khoá riêng, không đổi dấu.

| PMID/DOI | Tiêu đề | Thiết kế thật | Liên quan | Tóm tắt | Cách tìm |
|---|---|---|---|---|---|
| 42723263 | The SGLT2i Treatment Gap in UK Primary Care: A Cross-Sectional RWE Study of Prescribing in Clinical Practice | Cắt ngang, CSDL OPCRD (chăm sóc ban đầu Anh) | gián tiếp | Trong 9,8 triệu người lớn, chỉ 17,5% người đủ điều kiện SGLT2i đang được kê; thấp nhất ở nhóm chỉ có BTM (3,8%). | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0 (G0_pubmed_raw.json → khong_loc), tra 2026-10-25 |
| 42541306 | Current attitudes of primary care providers toward albuminuria testing in patients with diabetes in the United States | Khảo sát cắt ngang nhân viên y tế (DocStyles, Hoa Kỳ) | không liên quan | Khảo sát 1.236 nhân viên y tế chăm sóc ban đầu (khám ≥ 1 người ĐTĐ mỗi tuần): 90,0% ủng hộ xét nghiệm albumin niệu, nhưng tỷ lệ TỰ BÁO CÁO tuân thủ từng thành phần chỉ 52–68% (xét nghiệm định lượng 68%, đo kèm creatinin niệu 52%, hằng năm 64–65%); không có hệ thống nhắc xét nghiệm liên quan với tuân thủ thấp hơn. Đọc toàn văn 2026-12-14. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 42134923 | The SGLT2 inhibitor gap: why are we missing opportunities in primary care? | Tổng quan tường thuật (Anh) | gián tiếp | Phân tích rào cản kê SGLT2i ở phòng khám đa khoa Anh. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 41541781 | From Evidence to Action: Advancing Timely Implementation of Triple Therapy in Type 2 Diabetes Mellitus and CKD | Tổng quan (Kidney Int Rep) | gián tiếp | Khoảng trống triển khai từ thiếu xét nghiệm albumin niệu đến chậm khởi trị phối hợp RASi, SGLT2i, nsMRA ở ĐTĐ típ 2 + BTM. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 41512580 | Discrepancies in the perception of chronic kidney disease detection and proper management among medical specialties in Spain | Khảo sát mô tả đa trung tâm (Tây Ban Nha) | không liên quan | Nhận thức của bác sĩ thận, nội tiết, chăm sóc ban đầu về áp dụng đồng thuận BTM; đa số cho rằng BTM bị chẩn đoán thiếu. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 40492893 | Audit and Feedback Supporting New Guideline Implementation in Chronic Kidney Disease | Trước–sau, phòng khám thận (kiểm tra–phản hồi) | gián tiếp | Kiểm tra–phản hồi định kỳ để tăng kê SGLT2i ở ĐTĐ típ 2 + BTM — mô hình cải tiến cho bước sau. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 40428801 | The Underdiagnosis of Chronic Kidney Disease in Patients with a Documented Estimated Glomerular Filtration Rate and/or Urine Albumin-Creatinine Ratio in Germany | Cắt ngang, CSDL IQVIA Disease Analyzer (758 phòng khám đa khoa Đức) | gián tiếp | 113.996 người có ít nhất 2 giá trị eGFR/UACR bất thường cách nhau từ 60 ngày: chẩn đoán BTM chỉ được ghi ở 46,9%; ở người ĐTĐ típ 2 là 52,7% — mẫu cách định nghĩa BTM bằng 2 lần đo và đo BTM chưa ghi nhận. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 40335370 | Evaluating risk stratification according to Type 2 diabetes guidelines in primary care - Insights from the Danish DIAGRAM project | Khảo sát bác sĩ + rà soát hồ sơ (Đan Mạch) | gián tiếp | Rà 1.964 hồ sơ người ĐTĐ típ 2 ở chăm sóc ban đầu (Đan Mạch): bác sĩ xếp 19% vào nhóm BTM trong khi 30% hồ sơ có xét nghiệm gợi ý BTM — BTM có thể bị chẩn đoán thiếu; thuốc hạ glucose bảo vệ cơ quan dùng ở 57%. Nhóm «có thể BTM» xác định bằng MỘT giá trị UACR hoặc eGFR gần nhất, chưa xác nhận bằng lần đo thứ hai (bài tự nêu ở phần hạn chế). | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 39986337 | Encouraging the prescribing of SGLT2i and GLP-1RA medications to reduce cardiovascular and renal risk in patients with type 2 diabetes: Rationale and design of a randomized controlled trial | Đề cương RCT thực dụng | gián tiếp | Thiết kế thử nghiệm can thiệp tăng kê SGLT2i/GLP-1 RA hợp lý ở chăm sóc ban đầu. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 39162984 | Early Identification and Management of Chronic Kidney Disease: A Narrative Review of the Crucial Role of Primary Care Practitioners | Tổng quan tường thuật | gián tiếp | Vai trò bác sĩ chăm sóc ban đầu: đo eGFR, UACR và huyết áp định kỳ cho người nguy cơ cao để phát hiện sớm BTM. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 39156845 | Using eGFR and Albumin Creatinine Ratio as an Initial Screening Tool in Trinidadian Primary Care to Identify High-risk Population for CKD | Cắt ngang, 3 phòng khám bệnh mạn (Trinidad) | gián tiếp | Sàng lọc bằng ACR + eGFR ở người ĐTĐ típ 2 và/hoặc tăng huyết áp chưa có chẩn đoán BTM: 92% thuộc nhóm nguy cơ cao. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 38712604 | Making treatment guideline recommendations in chronic kidney disease and type 2 diabetes more accessible to primary care providers in the United States | Tổng quan | gián tiếp | Công cụ giúp bác sĩ chăm sóc ban đầu tiếp cận khuyến cáo BTM + ĐTĐ típ 2, khắc phục trì trệ lâm sàng. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 36593152 | Positive Kidney Health: Implementation and design of a pharmacist-led intervention for patients at risk for development or progression of chronic kidney disease | Thí điểm khả thi can thiệp do dược sĩ dẫn dắt (n = 20) | gián tiếp | Giáo dục sức khoẻ thận, chỉ định xét nghiệm và đề xuất điều chỉnh thuốc cho người nguy cơ hoặc BTM sớm. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 35101868 | Improving annual albuminuria testing for individuals with diabetes | Dự án cải tiến chất lượng (phòng khám ĐTĐ Vanderbilt) | gián tiếp | Dự án cải tiến chất lượng ở phòng khám ĐTĐ: tỷ lệ xét nghiệm albumin niệu hằng năm thấp hơn mong muốn; nhóm cải tiến nhận định nguyên nhân nhiều khả năng là thiếu quy trình xét nghiệm có hệ thống; sau 6 tháng can thiệp (nhắc trong hồ sơ khi phân loại + nhắc hằng ngày của lãnh đạo phòng khám), tỷ lệ tăng từ 69% lên 82% — mô hình cho bài can thiệp tiếp nối. Đọc toàn văn 2026-12-14. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 42485647 | From guidelines to practice: general practitioners' consensus on indicators for managing selected multimorbidity in primary care in Western Australia | Đồng thuận Delphi (bác sĩ đa khoa Tây Úc) | gián tiếp | Xây bộ chỉ số tuân thủ hướng dẫn cho ĐTĐ típ 2, BTM và bệnh kèm — tham khảo khi chọn chỉ số. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25 |
| 41345917 | Underutilization of albuminuria screening in adults with diabetes mellitus or hypertension: a systematic review and meta-analysis | Tổng quan hệ thống + phân tích gộp tỷ lệ (nghiên cứu quan sát) | gián tiếp | Tổng quan hệ thống 30 nghiên cứu; phân tích gộp 6 đoàn hệ chăm sóc thường quy (29.008.890 người): tỷ lệ xét nghiệm uACR gộp khoảng 22% (mô hình cố định, bị chi phối bởi một bộ dữ liệu lớn của Hoa Kỳ) và 49% (KTC 95%: 7–93%, mô hình ngẫu nhiên; I² khoảng 100%); thấp nhất ở nhóm tăng huyết áp. Đọc toàn văn 2026-12-14. | PubMed — albuminuria testing[Title/Abstract] AND (diabetes OR hypertension) AND (underuse OR testing rates OR care gap OR low), tra 2026-10-25 |
| 39023418 | Suboptimal monitoring and management in patients with unrecorded stage 3 chronic kidney disease in real-world settings: Insights from REVEAL-CKD | Cohort quan sát đa quốc gia (REVEAL-CKD) | gián tiếp | Phần lớn người BTM giai đoạn 3 không có mã chẩn đoán; ở nhóm không mã hoá, theo dõi và quản lý theo hướng dẫn chưa tối ưu. | PubMed — cùng truy vấn albuminuria testing ở trên, tra 2026-10-25 |
| 41916900 | Diagnostic Testing Patterns Influence the Detected Burden of Hypertension-Mediated Organ Damage in Hospitalized Hypertensive Patients | Cắt ngang hồi cứu, bệnh viện tuyến cuối Việt Nam (BV Đại học Y Dược TP.HCM) | gián tiếp | 315 người tăng huyết áp nội trú: UACR chỉ được làm ở 34,3%; trong số được làm, tỷ lệ phát hiện albumin niệu là 68,5% — bằng chứng trong nước về khoảng trống xét nghiệm (bối cảnh nội trú, tăng huyết áp). | PubMed — (Vietnam[Title/Abstract] OR Vietnamese[Title/Abstract]) AND (SGLT2 OR sodium-glucose OR albuminuria screening OR urine albumin OR UACR) AND (outpatient* OR prescribing OR testing OR guideline adherence), tra 2026-10-25 |
| 41950426 | Large-scale AI analysis reveals missed opportunities in albuminuria testing and disease-modifying therapy implementation | Cohort hồi cứu, khoa tim mạch bệnh viện tuyến cuối | gián tiếp | Bỏ lỡ xét nghiệm UACR và điều trị thay đổi diễn tiến bệnh ở người bệnh tim–thận–chuyển hoá khám tim mạch. | PubMed — cùng truy vấn albuminuria testing ở trên, tra 2026-10-25 |
| 37153973 | Practical considerations for the use of SGLT-2 inhibitors in the Asia-Pacific countries-An expert consensus statement | Đồng thuận chuyên gia châu Á–Thái Bình Dương | gián tiếp | Tỷ lệ sử dụng SGLT2i thấp hơn kỳ vọng ở nhiều nước dù khuyến cáo mạnh; nêu cân nhắc thực hành trong khu vực. | PubMed — (Vietnam OR Vietnamese) AND (chronic kidney disease OR albuminuria OR diabetic kidney disease) AND type 2 diabetes, tra 2026-10-25 |
| 42746991 | Association Between Serum Homocysteine and Chronic Kidney Disease Severity in Vietnamese Outpatients With Type 2 Diabetes: A Cross-Sectional Study | Cắt ngang, ngoại trú ĐTĐ típ 2 (BV Đại học Y Dược TP.HCM cơ sở 2) | không liên quan | Liên quan homocystein với mức độ BTM — nghiên cứu dấu ấn sinh học, không đo khoảng trống chăm sóc. | PubMed — (Vietnam OR Vietnamese) AND (chronic kidney disease OR albuminuria OR diabetic kidney disease) AND type 2 diabetes, tra 2026-10-25 |
| 39391521 | Optimising antidiabetic medication management for type 2 diabetes and renal dysfunction in Can Tho City, Vietnam | Mô tả sử dụng thuốc, một bệnh viện ở Cần Thơ | không liên quan | Sử dụng thuốc hạ glucose ở ĐTĐ típ 2 có suy thận: tính phù hợp, tương tác thuốc và liên quan với đạt đích HbA1c. | PubMed — (Vietnam OR Vietnamese) AND (chronic kidney disease OR albuminuria OR diabetic kidney disease) AND type 2 diabetes, tra 2026-10-25 |
| 40814615 | Kidney Disease: Improving Global Outcomes Summit Recommendations on Implementation of Diabetes Management in CKD: From Primary to Data-Driven Collaborative Care | Báo cáo hội nghị chuyên đề KDIGO | gián tiếp | Khuyến nghị triển khai đánh giá có cấu trúc và chăm sóc phối hợp dựa trên dữ liệu cho ĐTĐ trong BTM, từ chăm sóc ban đầu. | PubMed — (Vietnam OR Vietnamese) AND (chronic kidney disease OR albuminuria OR diabetic kidney disease) AND type 2 diabetes, tra 2026-10-25 |
| 10.34071/jmp.2026.5.914 | Nghiên cứu tỷ lệ, đặc điểm và các yếu tố liên quan của bệnh thận đái tháo đường ở bệnh nhân đái tháo đường típ 2 đang điều trị ngoại trú (Tạp chí Y Dược Huế, 2026) | Cắt ngang mô tả, Trung tâm Y tế Phú Vang | gián tiếp | 381 người ĐTĐ típ 2 ngoại trú: tỷ lệ bệnh thận ĐTĐ 24,4% theo KDIGO 2022; không dùng ACEi/ARB là một yếu tố liên quan. (Số liệu trên và tiêu chuẩn chọn/loại trừ đối chiếu toàn văn trong kho đề tài — đọc toàn văn 2026-12-21, CAPA-20261221-01.) | Crossref (công cụ paper-search) — bệnh thận mạn đái tháo đường típ 2 điều trị ngoại trú, lọc từ 2018, journal-article, tra 2026-10-25 |
| 10.51298/vmj.v556i3.16531 | Khảo sát tỉ lệ bệnh nhân mắc bệnh thận mạn và yếu tố nguy cơ bệnh thận mạn ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú (Tạp chí Y học Việt Nam, 2025) | Cắt ngang | gián tiếp | 248 người ĐTĐ típ 2 ngoại trú: tỷ lệ BTM 15,32% (BTM chỉ theo eGFR < 60, hai lần đo cách > 3 tháng); tuổi là yếu tố nguy cơ. | Crossref (công cụ paper-search) — bệnh thận mạn đái tháo đường típ 2 điều trị ngoại trú, lọc từ 2018, journal-article, tra 2026-10-25 |
| 10.32895/hcjm.m.2025.11.21 | Khảo sát tỷ lệ bệnh thận mạn và các yếu tố liên quan ở bệnh nhân đái tháo đường típ 2 điều trị ngoại trú tại Bệnh viện Lê Văn Thịnh năm 2025 (Y học TP. Hồ Chí Minh) | Cắt ngang mô tả | trực tiếp | 341 người ĐTĐ típ 2 ngoại trú: tỷ lệ BTM 31,1%; yếu tố nguy cơ độc lập gồm tuổi, huyết áp tâm thu, LDL-c và tổng liều insulin. | Crossref (công cụ paper-search) — bệnh thận mạn đái tháo đường típ 2 điều trị ngoại trú, lọc từ 2018, journal-article, tra 2026-10-25 |
| 10.51298/vmj.v531i1b.7074 | Tỷ lệ đái tháo đường týp 2 có biến chứng thận và thực trạng phòng, chống biến chứng thận ở bệnh nhân đái tháo đường týp 2 tại Bệnh viện Đa khoa Cái Nước năm 2022-2023 (Tạp chí Y học Việt Nam) | Cắt ngang mô tả | gián tiếp | 399 người ĐTĐ típ 2 ngoại trú: biến chứng thận 28,57%, chủ yếu giai đoạn 3 theo KDIGO 2012. | Crossref (công cụ paper-search) — ức chế SGLT2 bệnh thận mạn đái tháo đường típ 2 thực trạng sử dụng, lọc từ 2018, tra 2026-10-25 |
| 10.56283/1859-0381/390 | Nồng độ microalbumin niệu và một số yếu tố liên quan ở bệnh nhân đái tháo đường týp 2 điều trị ngoại trú (Tạp chí Dinh dưỡng và Thực phẩm, 2023) | Cắt ngang, Bệnh viện Quân y 103 | gián tiếp | 136 người ĐTĐ típ 2 ngoại trú ĐÃ được làm microalbumin niệu: 24,3% có albumin niệu cao — mẫu chỉ gồm người đã được xét nghiệm nên không đo được tỷ lệ được xét nghiệm (bệnh viện quân đội). | Crossref (công cụ paper-search) — albumin niệu bệnh nhân đái tháo đường típ 2 ngoại trú, lọc từ 2018, tra 2026-10-25 |
| 10.51298/vmj.v548i3.13725 | So sánh các phương pháp chẩn đoán bệnh thận mạn trên bệnh nhân đái tháo đường: nghiên cứu thực hiện trong cộng đồng (Tạp chí Y học Việt Nam, 2025) | Cắt ngang có phân tích, cộng đồng Cần Thơ | gián tiếp | 791 người ĐTĐ: tỷ lệ BTM 19,2%; so sánh chẩn đoán bằng một lần đo eGFR và/hoặc ACR — liên quan quyết định định nghĩa BTM bằng một hay hai lần đo. | Crossref (công cụ paper-search) — ức chế SGLT2 bệnh thận mạn đái tháo đường típ 2 thực trạng sử dụng, lọc từ 2018, tra 2026-10-25 |
| 10.51298/vmj.v534i2.8190 | Kiểm soát đường huyết trên người bệnh đái tháo đường type 2 điều trị ngoại trú tại Bệnh viện Nhân dân Gia Định (Tạp chí Y học Việt Nam, 2024) | Cắt ngang mô tả | gián tiếp | 454 người ĐTĐ típ 2 ngoại trú: tỷ lệ BTM 8,1%; SGLT2i được chỉ định ở 1,1%, không dùng GLP-1 RA. | Crossref (công cụ paper-search) — albumin niệu bệnh nhân đái tháo đường típ 2 ngoại trú, lọc từ 2018, tra 2026-10-25 |
| 10.52389/ydls.v20i0.2832 | Phân tích thực trạng sử dụng thuốc trong điều trị đái tháo đường típ 2 tại Bệnh viện Thanh Nhàn 2024 (Tạp chí Y Dược lâm sàng 108, 2025) | Hồi cứu hồ sơ kê đơn ngoại trú | gián tiếp | 396 người ĐTĐ típ 2 tái khám: tỷ lệ kê SGLT2i ở người có yếu tố cần kê chưa cao. | Crossref (công cụ paper-search) — ức chế SGLT2 bệnh thận mạn đái tháo đường típ 2 thực trạng sử dụng, lọc từ 2018, tra 2026-10-25 |
| 10.51298/vmj.v545i1.12165 | Khảo sát tình hình sử dụng thuốc trên bệnh nhân đái tháo đường typ 2 mắc kèm bệnh thận mạn tại Bệnh viện Nội tiết Trung ương (Tạp chí Y học Việt Nam, 2024) | Mô tả hồi cứu | gián tiếp | 525 người ĐTĐ típ 2 có BTM: 42,09% (221/525) được kê SGLT2i; trong 475 người được phân tích thuốc kiểm soát huyết áp, 94,73% được kê ACEi hoặc ARB đơn độc hay phối hợp (bài không định nghĩa nhóm 475) — tuyến chuyên khoa; BTM theo MLCT < 60 mL/phút/1,73 m² trong 3 tháng liên tiếp (mục 2.1), không xét albumin niệu; 158/178 (88,77%) người có protein niệu dương tính được kê ACEi/ARB (Bảng 4). Đọc toàn văn 2026-11-30. | Crossref (công cụ paper-search) — ức chế SGLT2 bệnh thận mạn đái tháo đường típ 2 thực trạng sử dụng, lọc từ 2018, tra 2026-10-25 |
| 10.51298/vmj.v542i3.11221 | Tỷ lệ các loại thuốc được kê cho bệnh nhân suy thận mạn có đái tháo đường điều trị ngoại trú tại Bệnh viện Đa khoa tỉnh Long An năm 2023 (Tạp chí Y học Việt Nam) | Mô tả cắt ngang | gián tiếp | Bệnh nhân suy thận mạn có ĐTĐ ngoại trú: các phối hợp hạ huyết áp có ACEi/ARB chiếm 56,9%. | Crossref (công cụ paper-search) — bệnh thận mạn đái tháo đường típ 2 điều trị ngoại trú, lọc từ 2018, tra 2026-10-25 |
| 10.52389/ydls.v0i0.879 | Khảo sát thực trạng giám sát HbA1c và lựa chọn thuốc điều trị đái tháo đường cho bệnh nhân đái tháo đường típ 2 được quản lý ngoại trú tại Bệnh viện Trung ương Quân đội 108 | Mô tả hồi cứu hồ sơ ngoại trú | không liên quan | 284 người ĐTĐ típ 2 ngoại trú: 62,3% có tần suất xét nghiệm HbA1c trong 6 tháng không phù hợp — tiền lệ đo tuân thủ giám sát từ hồ sơ ngoại trú ở bệnh viện quân đội. | Crossref (công cụ paper-search) — albumin niệu bệnh nhân đái tháo đường típ 2 ngoại trú, lọc từ 2018, tra 2026-10-25 |
| 10.59354/ydth175.2023.227 | Khảo sát tình hình sử dụng thuốc điều trị đái tháo đường týp 2 ở bệnh nhân cao tuổi ngoại trú tại Bệnh viện Quân y 175 (Tạp chí Y Dược Thực hành 175, 2024) | Hồi cứu | gián tiếp | 102 người ĐTĐ típ 2 từ 60 tuổi, mới chẩn đoán, ngoại trú tại BVQY175 (hồi cứu bệnh án): metformin (41,2%) là hoạt chất dùng nhiều nhất; Bảng 3 ghi 16/16 người kèm bệnh thận mạn được chọn SGLT2-i hoặc đồng vận GLP-1 lúc kê đầu (gộp hai nhóm thuốc) — cùng bệnh viện và cùng tạp chí đích. (Đọc toàn văn 2026-12-16 — PDF lưu theo lời bác sĩ «Duyệt cả hai», CAPA-20261216-01.) | Crossref (công cụ paper-search) — lọc prefix:10.59354 (Tạp chí Y Dược Thực hành 175), truy vấn đái tháo đường ngoại trú SGLT2 thuốc ức chế men chuyển, tra 2026-10-25 |
| 10.51298/vmj.v556i1.16273 | Tỷ số albumin/creatinine niệu ở người bệnh đái tháo đường type 2 tại Bệnh viện Đại học Y Hà Nội 2025 (Tạp chí Y học Việt Nam) | Mô tả cắt ngang | gián tiếp | 243 người ĐTĐ típ 2 được xét nghiệm: 21,4% UACR dương tính. | Crossref (công cụ paper-search) — tỷ số albumin creatinin niệu xét nghiệm tầm soát bệnh thận đái tháo đường, lọc từ 2018, tra 2026-10-25 |
| 10.52389/ydls.v19incs.2358 | Mối liên quan giữa một số yếu tố nguy cơ tim mạch với tổn thương thận theo tỷ lệ albumin/creatinin ở bệnh nhân đái tháo đường típ 2 tại Bệnh viện Quân y 103 | Cắt ngang tiến cứu | gián tiếp | 192 người ĐTĐ típ 2 ngoại trú: ACR liên quan tuổi, triglycerid, glucose và HbA1c. | Crossref (công cụ paper-search) — tỷ số albumin creatinin niệu xét nghiệm tầm soát bệnh thận đái tháo đường, lọc từ 2018, tra 2026-10-25 |
| 38958872 | Finerenone: Who should prescribe it for CKD? The physician associate's perspective. | Tổng quan tường thuật (quan điểm), Hoa Kỳ | gián tiếp | Bàn vai trò trợ lý bác sĩ trong chăm sóc bệnh thận ĐTĐ: xét nghiệm creatinin huyết thanh và UACR mỗi 3–12 tháng, kê finerenone cùng thuốc bảo vệ thận; tuyến ban đầu kê finerenone ít hơn chuyên khoa. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25; xếp lại 2026-12-14 (CAPA-20261214-01) |
| 37712156 | [SGLT2 inhibitors : on the borders of diabetology, cardiology, nephrology and… primary care]. | Tổng quan tường thuật (tiếng Pháp, Bỉ) | gián tiếp | SGLT2i có lợi ích tim–thận ở ĐTĐ típ 2, suy tim và BTM nhưng còn ít được dùng ở chăm sóc ban đầu, kể cả ở người nguy cơ cao — một phần do tiêu chí hoàn trả phức tạp ở Bỉ. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25; xếp lại 2026-12-14 (CAPA-20261214-01) |
| 32105769 | Impact on guidelines: The general practitioner point of view. | Tuyên bố quan điểm / đồng thuận (Primary Care Diabetes Europe), Diabetes Res Clin Pract 2020 | gián tiếp | Tuyên bố quan điểm của Primary Care Diabetes Europe nhằm giúp bác sĩ tránh quán tính điều trị; nêu khuyến cáo chọn thuốc hạ glucose cho người ĐTĐ típ 2 có bệnh tim mạch xơ vữa, suy tim và BTM — không đo khoảng trống chăm sóc thận. Chỉ đọc tóm tắt. | PubMed — nhánh KHÔNG lọc thiết kế của truy vấn G0, tra 2026-10-25; xếp lại 2026-12-14 (CAPA-20261214-02) |

**Nhánh KHÔNG lọc của truy vấn G0 — đã sàng, lạc đề (14):** PMID 32245636 (Xu hướng kê DPP-4i sau cảnh báo FDA — lạc đề.); PMID 32506471 (Insulin là điều trị đầu tay — lạc đề.); PMID 33190216 (Dự báo nguy cơ ĐTĐ chưa chẩn đoán — không phải BTM.); PMID 34561213 (Ảnh hưởng COVID-19 lên tỷ lệ mới mắc bệnh ở chăm sóc ban đầu — không đo chăm sóc thận ở ĐTĐ.); PMID 34741455 (Ca lâm sàng bệnh thận oxalat — lạc đề.); PMID 36969120 (Loãng xương ở nam cao tuổi — lạc đề.); PMID 37312231 (Ca lâm sàng hoại tử cơ do ĐTĐ — lạc đề.); PMID 38173786 (Vận tốc sóng mạch và bệnh động mạch ngoại biên — lạc đề.); PMID 39606498 (Tầm soát suy tim tiềm ẩn bằng NT-proBNP — lạc đề.); PMID 40082634 (Ngưng thở khi ngủ ở ĐTĐ típ 2 — lạc đề.); PMID 40611530 (Mô hình AI dự báo bệnh không lây — lạc đề.); PMID 41209442 (Hội chứng chuyển hoá và dấu ấn tự miễn — lạc đề.); PMID 42394388 (Tăng cortisol và tăng huyết áp — lạc đề.); PMID 42772884 (Chuỗi thời gian mức thuốc sau mở rộng chỉ định suy tim; không đo ở người ĐTĐ/BTM cụ thể.)

**Mức bằng chứng SAU sàng lọc:** Sau sàng lọc 62 bản ghi PubMed: 0 bài liên quan trực tiếp trong nền G0 (đếm lại 2026-12-14 sau đọc toàn văn, CAPA-20261214-01 và CAPA-20261214-02; đếm lại 2026-12-15 sau hai lượt kiểm máy API; đếm lại 2026-12-16 theo CAPA-20261216-01 — PMID 40667713 chuyển gián tiếp); liên quan gián tiếp có nghiên cứu quan sát hồi cứu trên dữ liệu chăm sóc ban đầu ở Úc (PMID 40667713 — BTM xác nhận theo KDIGO, tỷ lệ kê SGLT2i tính trên mọi người BTM ở mọi mức eGFR và trên nhóm đủ tiêu chuẩn thử nghiệm eGFR ≥ 20 kèm UACR ≥ 22,6 mg/mmol, khác mẫu số của kết cục phụ 3b), các nghiên cứu hồi cứu ở Hoa Kỳ đo xét nghiệm creatinin + UACR ở quần thể chưa biết BTM (PMID 38922613, 33722396) và nghiên cứu ở Tây Ban Nha, Kenya và Thái Lan (PMID 41741270, 32111192, 39507052), một nghiên cứu cắt ngang chăm sóc ban đầu ở Girona Sud, Catalonia cho số trái chiều — 95,91% trong 16.404 người ĐTĐ típ 2 được làm CẢ eGFR và UACR ít nhất một lần, không theo cửa sổ 12 tháng (PMID 41276836) — và 1 RCT can thiệp nhắc xét nghiệm (PMID 42031191); bổ sung 1 tổng quan hệ thống + phân tích gộp tỷ lệ xét nghiệm albumin niệu (PMID 41345917). Trong nước (Crossref): nhiều nghiên cứu cắt ngang về TỶ LỆ BTM ở ĐTĐ típ 2 ngoại trú (1 bài liên quan trực tiếp: doi:10.32895/hcjm.m.2025.11.21; doi:10.34071/jmp.2026.5.914 chuyển gián tiếp 2026-12-21 theo CAPA-20261221-01 — tiêu chuẩn loại trừ thu hẹp quần thể, kết cục bệnh thận ĐTĐ hẹp hơn) và vài nghiên cứu mô tả kê đơn; một nghiên cứu nội trú đo tỷ lệ làm UACR (PMID 41916900). G0 không chấm GRADE cho tập này.

**Tóm lược:** Ở các hệ thống y tế có dữ liệu thường quy, chuỗi chăm sóc thận cho người ĐTĐ típ 2 thường hụt ở cả ba khâu xét nghiệm, ghi nhận chẩn đoán và điều trị, nhưng mức độ khác nhau rất nhiều giữa các hệ thống. Xét nghiệm: chỉ 24,9% được làm cả creatinin lẫn UACR (PMID 38922613); UACR chỉ 43,3% trong khi creatinin 84,8% (PMID 33722396); phân tích gộp 6 đoàn hệ chăm sóc thường quy ước tỷ lệ xét nghiệm uACR khoảng 22% theo mô hình cố định và 49% (KTC 95%: 7–93%; I² khoảng 100%) theo mô hình ngẫu nhiên, dao động rất rộng giữa các hệ thống (PMID 41345917). Số liệu trái chiều: tại chăm sóc ban đầu Girona Sud (Catalonia), 95,91% trong 16.404 người ĐTĐ típ 2 được làm CẢ eGFR và UACR ít nhất một lần, nhưng bài không giới hạn trong cửa sổ 12 tháng nên không so trực tiếp được với kết cục chính của đề tài (PMID 41276836). Ghi nhận: 54% BTM theo tiêu chuẩn xét nghiệm chưa được chẩn đoán (PMID 41741270); chẩn đoán chỉ được ghi ở 46,9% người có hai giá trị eGFR/UACR bất thường cách ≥ 60 ngày (PMID 40428801). Điều trị: khoảng trống kê SGLT2i 80,3% và RAASi 42,0% ở bệnh thận ĐTĐ (PMID 36352203). Bối cảnh nội khoa ngoại trú tuyến cuối cũng ghi nhận BTM 32,5% và SGLT2i 42% (PMID 42838586). Cảnh báo điện tử làm tăng chỉ định UACR (PMID 42031191). Ở Việt Nam, các nghiên cứu tìm được đo tỷ lệ BTM trong mẫu ĐTĐ típ 2 ngoại trú (15,32% đến 31,1%; liên quan trực tiếp: 31,1%, doi:10.32895/hcjm.m.2025.11.21; gián tiếp: bệnh thận ĐTĐ 24,4% theo KDIGO 2022 sau khi loại bệnh thận mạn do nguyên nhân khác, doi:10.34071/jmp.2026.5.914) hoặc mô tả kê đơn ở người đã có BTM; trong phạm vi đã tra chỉ thấy một nghiên cứu đo tỷ lệ làm UACR, ở người tăng huyết áp nội trú (34,3%, PMID 41916900). Bổ sung 2026-12-14 (CAPA-20261214-01, đọc toàn văn): PMID 30238781 — 66,7–87,4% dùng thuốc chẹn hệ renin–angiotensin là trên TOÀN BỘ người ĐTĐ típ 2, ở nhóm albumin niệu A2–A3 là 84,6% (từ 73,9% đến 94,9% giữa các nước), một lần đo; PMID 41345917 — 30 nghiên cứu trong tổng quan nhưng chỉ 6 đoàn hệ (29.008.890 người) được gộp; PMID 42541306 — 52–68% là tuân thủ TỰ BÁO CÁO của nhân viên y tế (chuyển «không liên quan»); PMID 32111192 — mẫu đã loại người có chẩn đoán BTM/suy tim, một lần đo. Mức liên quan xếp lại theo thang 18/11: PMID 32111192, 30238781, 40428801 và bốn nguồn trong nước → gián tiếp; PMID 41358893, 42541306 → không; hai nguồn không thực nghiệm ở nhánh không lọc → gián tiếp (nguồn bổ sung, xem cach_doc). Bổ sung 2026-12-14 (CAPA-20261214-02, phân xử kiểm máy toàn văn): PMID 39507052 — chỉ số xét nghiệm là que nhúng và/hoặc UACR, không kèm creatinin; PMID 40335370 — nhóm «có thể BTM» theo một giá trị gần nhất, chưa xác nhận; doi:10.51298/vmj.v545i1.12165 — BTM chỉ theo MLCT < 60 trong 3 tháng liên tiếp; ba nguồn này → gián tiếp; một tuyên bố quan điểm ở nhánh không lọc chuyển sang nguồn bổ sung, gián tiếp (xem cach_doc). Bổ sung 2026-12-15 (CAPA-20261214-02, phân xử lượt kiểm máy API): PMID 41741270 — BTM (và 54% chưa được chẩn đoán) xếp theo eGFR và/hoặc uACR một thời điểm, không xác nhận tồn tại ≥ 3 tháng (bài tự nêu ở phần hạn chế) → gián tiếp. Bổ sung 2026-12-15 (CAPA-20261214-02, phân xử lượt kiểm máy API lần 2): PMID 33722396 — loại người đã có bệnh thận lúc nền, đo theo lệnh xét nghiệm; PMID 38922613 — chỉ người chưa biết BTM, khung 15 tháng (áp nhất quán cùng lý do); PMID 36352203 — bệnh thận ĐTĐ theo một lần protein/albumin niệu dương tính; PMID 40902917 — kê thuốc trên mọi người BTM + ĐTĐ típ 2, không giới hạn theo chỉ định của phụ 3; bốn bài này → gián tiếp. Bổ sung 2026-12-16 (CAPA-20261216-01, bác sĩ phân xử theo bản ghi nguồn có câu neo): PMID 40667713 — tỷ lệ kê SGLT2i tính trên mọi người BTM ở mọi mức eGFR và trên nhóm đủ tiêu chuẩn thử nghiệm (eGFR ≥ 20 kèm UACR ≥ 22,6 mg/mmol), khác mẫu số của kết cục phụ 3b → gián tiếp; doi:10.52389/ydls.v0i0.879 — chỉ đo giám sát HbA1c và lựa chọn thuốc hạ đường huyết → không liên quan. Sàng lọc PubMed không còn bài trực tiếp; còn 2 nguồn trong nước xác định BTM bằng hai lần xét nghiệm cách ≥ 3 tháng. Bổ sung 2026-12-16 (CAPA-20261216-01) — toàn văn doi:10.59354/ydth175.2023.227 cho thấy bài cùng bệnh viện ghi 16/16 người kèm bệnh thận mạn được chọn SGLT2-i hoặc đồng vận GLP-1 lúc kê đầu — gộp hai nhóm thuốc, quần thể từ 60 tuổi mới chẩn đoán, nên chỉ là bằng chứng gián tiếp. Bổ sung 2026-12-21 (CAPA-20261221-01, luật N5 — câu neo tiêu chuẩn chọn/loại trừ lấy từ toàn văn): doi:10.34071/jmp.2026.5.914 loại người có bệnh thận mạn do nguyên nhân khác, suy tim mất bù, tiểu máu, nhiễm trùng và đo bệnh thận ĐTĐ ⇒ chuyển «gián tiếp»; nguồn trong nước liên quan trực tiếp còn 1 (doi:10.32895/hcjm.m.2025.11.21). Bổ sung 2026-12-22 (CAPA-20261221-01, đọc toàn văn): thêm số trái chiều của PMID 41276836 và ước lượng mô hình ngẫu nhiên của PMID 41345917; câu mở đầu sửa cho khớp. doi:10.32895/hcjm.m.2025.11.21 chỉ chọn người đã có kết quả creatinin, uACR và HbA1c trong 3 tháng gần nhất ⇒ 31,1% là tỷ lệ ở người ĐÃ được xét nghiệm, dùng đối chiếu kết cục phụ 1 (cũng tính trên người được xét nghiệm đủ), không nói gì về tỷ lệ được xét nghiệm.

**Kiểm rút bài:** 56 PMID đã kiểm (30 PMID nền G0, 15 PMID nguồn bổ sung từ nhánh không lọc, 8 PMID tra bổ sung, 3 guideline): không phát hiện rút bài hay expression of concern. 14 nguồn trong nước chỉ có DOI (không có PMID): CHƯA kiểm rút bài. 17 PMID lạc đề của nhánh không lọc không đưa vào kết luận nên không kiểm. (ngày 2026-10-25; công cụ tools/check_citation_retraction.py (chuỗi Retraction Watch ngoại tuyến → PubMed))

### 3.1 Systematic Review / Meta-analysis — ~0 hit (số hit thật); liệt kê đủ 2 bài đã tải
  1. 2. Diagnosis and Classification of Diabetes: Standards of Care in Diabetes-2026.
     tác giả: xem trang PubMed (2026). Diabetes care
     PMID: 41358893 | URL: https://pubmed.ncbi.nlm.nih.gov/41358893/
  2. 9. Pharmacologic Approaches to Glycemic Treatment: Standards of Care in Diabetes-2026.
     tác giả: xem trang PubMed (2026). Diabetes care
     PMID: 41358900 | URL: https://pubmed.ncbi.nlm.nih.gov/41358900/


### 3.2 Randomized Controlled Trials — ~1 hit (số hit thật); liệt kê đủ 1 bài đã tải
  1. Electronic alert-based computerized decision support for detection of chronic kidney disease in type 2 diabetes mellitus: CKD-DETECT.
     Goldhaber SZ, Rashedi S, Pfeferman M, Leyva H, Bacare B (2026). The American journal of medicine
     PMID: 42031191 | URL: https://pubmed.ncbi.nlm.nih.gov/42031191/


### 3.3 Guideline / Khuyến cáo — ~0 hit (số hit thật); liệt kê đủ 0 bài đã tải
  → Không tìm thấy bài nào trên PubMed

> ⚠️ Chỉ soi guideline được PubMed đánh chỉ mục. KHÔNG thay việc quét trang chính thống
> (WHO · NICE · USPSTF · hiệp hội chuyên khoa · Bộ Y tế) — nhiều khuyến cáo không nằm
> trên PubMed. Dòng «không thấy guideline» ở PHẦN 4 chỉ đúng trong phạm vi PubMed; văn bản quy phạm
> trong nước nằm ở bảng PHẦN 4b.

### 3.4 Nghiên cứu QUAN SÁT (cohort/bệnh-chứng/cắt ngang — theo bộ lọc PubMed) — ~27 hit (số hit thật); liệt kê đủ 27 bài đã tải
  1. Prevalence, risk factors and renoprotective treatment of chronic kidney disease among internal medicine outpatients at a Central European tertiary care centre: a cross-sectional study.
     Zahradka I, Petr V, Tichanek F, Chroma A, Neskudla T (2026). BMJ open
     PMID: 42838586 | URL: https://pubmed.ncbi.nlm.nih.gov/42838586/
  2. A cross-regional initiative for improving type 2 diabetes mellitus care quality measurement in Spain - The Diabetes Lighthouse project.
     Arzuaga A, García-Casanovas A, Mas-Morán A, Megia-Colet A, Adam-Ruiz D (2026). Primary care diabetes
     PMID: 42575755 | URL: https://pubmed.ncbi.nlm.nih.gov/42575755/
  3. A cross-sectional study of prescribing rates for SGLT2 inhibitors and GLP-1 receptor agonists among primary care clinics with and without embedded pharmacists.
     Dixon DL, Salgado TM, Robinson A, Carbone S, Wagner TD (2026). Journal of the American Pharmacists Association : JAPhA
     PMID: 41905685 | URL: https://pubmed.ncbi.nlm.nih.gov/41905685/
  4. Undiagnosed chronic kidney disease in people with type 2 diabetes in Spain: Prevalence, treatment patterns and associated factors in a multicentre cross-sectional study.
     Cebrián Cuenca A, Cornejo Martin J, Álvarez Guisasola F, Orozco Beltrán D, Quesada JA (2026). Primary care diabetes
     PMID: 41741270 | URL: https://pubmed.ncbi.nlm.nih.gov/41741270/
  5. [Management of type 2 diabetes mellitus in frail patients from the Perspective of Real-World Clinical Practice].
     Miñana-Castellanos M, Ramon Granés M, Fernández Camins B, Navas Méndez E, Barrot de la Puente J (2026). Atencion primaria
     PMID: 41494416 | URL: https://pubmed.ncbi.nlm.nih.gov/41494416/
  6. Chronic kidney disease screening in primary care: a descriptive analysis of the Girona Sud health region.
     Barrot-de la Puente J, Lopez Arpí C, Ramon Granes M, Escribà Planes M, Fernandez-Camins B (2025). BMC primary care
     PMID: 41276836 | URL: https://pubmed.ncbi.nlm.nih.gov/41276836/
  7. SGLT2 Inhibitor and GLP-1 Receptor Agonist Prescriptions in Newly Diagnosed Type 2 Diabetes Patients With Cardiorenal Risks: A Cross-Sectional Study.
     Müller F, Bouthillier MJ, Alshaarawy O, Azhary H, Holman HT (2025). Journal of diabetes research
     PMID: 41220901 | URL: https://pubmed.ncbi.nlm.nih.gov/41220901/
  8. Optimizing guideline-directed medical therapy in chronic kidney disease and type 2 diabetes mellitus patients in primary care.
     Santana R, Umana CD, Oo ZT, Kolli ST, Bejugam VR (2026). The American journal of medicine
     PMID: 40902917 | URL: https://pubmed.ncbi.nlm.nih.gov/40902917/
  9. Prevalence of SGLT2 inhibitor and GLP1 receptor agonist prescriptions in type 2 diabetes patients with and without chronic kidney disease: Analysis of an Australian primary care dataset.
     Wallace H, Wick J, Neuen BL, Buizen L, Badve SV (2025). Diabetes, obesity & metabolism
     PMID: 40667713 | URL: https://pubmed.ncbi.nlm.nih.gov/40667713/
  10. Prescribing Patterns of SGLT2 Inhibitors and GLP-1 Receptor Agonists in Patients With Type 2 Diabetes at Cardiology, Endocrinology, and Primary Care Visits.
     Dixon DL, Salgado TM, Robinson A, Carbone S, Wagner TD (2025). Mayo Clinic proceedings
     PMID: 40057872 | URL: https://pubmed.ncbi.nlm.nih.gov/40057872/
  11. Missed opportunities to manage complex comorbidity of heart failure, type 2 diabetes mellitus and chronic kidney disease: a retrospective cohort study.
     Pasea L, Mohamed M, Dashtban A, Bhuva A, Mizani MA (2025). Heart (British Cardiac Society)
     PMID: 40037768 | URL: https://pubmed.ncbi.nlm.nih.gov/40037768/
  12. Temporal trend in quality indicators of diabetes care performance among persons with type 2 diabetes in primary care practice: a serial cross-sectional analytical study, 2013/14 to 2021/22.
     Awiphan R, Kowatcharakul W, Ruengorn C, Noppakun K, Thavorn K (2024). Frontiers in endocrinology
     PMID: 39507052 | URL: https://pubmed.ncbi.nlm.nih.gov/39507052/
  13. Trends in type 2 diabetes medication use and guideline adherence in Belgian primary care (2019-2023).
     Raat W, Mamouris P, Mathieu C, Goderis G, Vaes B (2025). Primary care diabetes
     PMID: 39487060 | URL: https://pubmed.ncbi.nlm.nih.gov/39487060/
  14. Concordance With Screening and Treatment Guidelines for Chronic Kidney Disease in Type 2 Diabetes.
     Edmonston D, Lydon E, Mulder H, Chiswell K, Lampron Z (2024). JAMA network open
     PMID: 38922613 | URL: https://pubmed.ncbi.nlm.nih.gov/38922613/
  15. Multidisciplinary proactive e-consults to improve guideline-directed medical therapies for patients with diabetes and chronic kidney disease: an implementation study.
     Rikin S, Bauman L, Arnaoudova I, DiPalo K, Suda N (2024). BMJ open diabetes research & care
     PMID: 38719510 | URL: https://pubmed.ncbi.nlm.nih.gov/38719510/
  16. Impact of American Diabetes Association 2022 Guidelines on Prescribing Rates of Sodium-Glucose Cotransporter-2 Inhibitors in Ambulatory Care Organization Patients With Type 2 Diabetes.
     Bogannam AR, McNicol E, DeLeonardo K, Ranade A, Zaiken K (2024). Journal of pharmacy practice
     PMID: 38647229 | URL: https://pubmed.ncbi.nlm.nih.gov/38647229/
  17. Sociodemographic characteristics and longitudinal progression of multimorbidity: A multistate modelling analysis of a large primary care records dataset in England.
     Chen S, Marshall T, Jackson C, Cooper J, Crowe F (2023). PLoS medicine
     PMID: 37922316 | URL: https://pubmed.ncbi.nlm.nih.gov/37922316/
  18. Care Gaps in Sodium-Glucose Cotransporter-2 Inhibitor and Renin Angiotensin System Inhibitor Prescriptions for Patients with Diabetic Kidney Disease.
     Rikin S, Deccy S, Zhang C, Crandall J, Deng Y (2023). Journal of general internal medicine
     PMID: 36352203 | URL: https://pubmed.ncbi.nlm.nih.gov/36352203/
  19. Association of Race and Ethnicity With Prescription of SGLT2 Inhibitors and GLP1 Receptor Agonists Among Patients With Type 2 Diabetes in the Veterans Health Administration System.
     Lamprea-Montealegre JA, Madden E, Tummalapalli SL, Peralta C, Neilands TB (2022). JAMA
     PMID: 36066519 | URL: https://pubmed.ncbi.nlm.nih.gov/36066519/
  20. Underuse of cardiorenal protective agents in high-risk diabetes patients in primary care: a cross-sectional study.
     Hao R, Myroniuk T, McGuckin T, Manca D, Campbell-Scherer D (2022). BMC primary care
     PMID: 35606699 | URL: https://pubmed.ncbi.nlm.nih.gov/35606699/
  21. Using electronic medical record data to assess chronic kidney disease, type 2 diabetes and cardiovascular disease testing, recognition and management as documented in Australian general practice: a cr
     Jones JL, Lumsden NG, Simons K, Ta'eed A, de Courten MP (2022). Family medicine and community health
     PMID: 35177470 | URL: https://pubmed.ncbi.nlm.nih.gov/35177470/
  22. Adherence to Chronic Kidney Disease Screening Guidelines Among Patients With Type 2 Diabetes in a US Administrative Claims Database.
     Folkerts K, Petruski-Ivleva N, Comerford E, Blankenburg M, Evers T (2021). Mayo Clinic proceedings
     PMID: 33722396 | URL: https://pubmed.ncbi.nlm.nih.gov/33722396/
  23. Silent atrial fibrillation detected by home-monitoring: Cardiovascular disease and stroke prevention in patients with diabetes.
     Højager A, Tingsgaard JK, Andersen D, Søholm H, Taskiran M (2020). Journal of diabetes and its complications
     PMID: 32900590 | URL: https://pubmed.ncbi.nlm.nih.gov/32900590/
  24. Prevalence and risk factors for diabetic neuropathy and painful diabetic neuropathy in primary and secondary healthcare in Qatar.
     Ponirakis G, Elhadd T, Chinnaiyan S, Hamza AH, Sheik S (2021). Journal of diabetes investigation
     PMID: 32799429 | URL: https://pubmed.ncbi.nlm.nih.gov/32799429/
  25. The burden of unrecognised chronic kidney disease in patients with type 2 diabetes at a county hospital clinic in Kenya: implications to care and need for screening.
     Otieno FCF, Ogola EN, Kimando MW, Mutai K (2020). BMC nephrology
     PMID: 32111192 | URL: https://pubmed.ncbi.nlm.nih.gov/32111192/
  26. Guidelines and clinical practice at the primary level of healthcare in patients with type 2 diabetes mellitus with and without kidney disease in five European countries.
     Eder S, Leierer J, Kerschbaum J, Rosivall L, Wiecek A (2019). Diabetes & vascular disease research
     PMID: 30238781 | URL: https://pubmed.ncbi.nlm.nih.gov/30238781/
  27. Effectiveness of dapagliflozin versus comparators on renal endpoints in the real world: A multicentre retrospective study.
     Fadini GP, Solini A, Manca ML, Penno G, Gatti A (2019). Diabetes, obesity & metabolism
     PMID: 30136354 | URL: https://pubmed.ncbi.nlm.nih.gov/30136354/


> 🔎 Nhánh KHÔNG lọc thiết kế (đối chiếu recall): 60 hit; trong 60 bản ghi lấy về có 32 bản ghi các nhánh có bộ lọc ở trên KHÔNG giữ — danh sách ở `G0_pubmed_raw.json` → `khong_loc`; PI rà xem có bài liên quan bị bộ lọc loại không.
> ⚠️ Con số ~27 là SỐ HIT của bộ lọc quan sát và CÓ CHỒNG LẤN
> với RCT/SR (mức chồng lấn tuỳ chủ đề — chưa đo cho truy vấn này). Dùng để biết "lĩnh vực
> này đã có nền quan sát hay chưa", KHÔNG dùng làm số nghiên cứu quan sát thuần, và CHƯA sàng
> lọc mức liên quan (xem §3.0).

### 3.5 SR/MA · RCT · guideline gần đây 2021-2026 — ~1 hit (số hit thật); liệt kê đủ 3 bài đã tải
  1. 2. Diagnosis and Classification of Diabetes: Standards of Care in Diabetes-2026.
     tác giả: xem trang PubMed (2026). Diabetes care
     PMID: 41358893 | URL: https://pubmed.ncbi.nlm.nih.gov/41358893/
  2. 9. Pharmacologic Approaches to Glycemic Treatment: Standards of Care in Diabetes-2026.
     tác giả: xem trang PubMed (2026). Diabetes care
     PMID: 41358900 | URL: https://pubmed.ncbi.nlm.nih.gov/41358900/
  3. Electronic alert-based computerized decision support for detection of chronic kidney disease in type 2 diabetes mellitus: CKD-DETECT.
     Goldhaber SZ, Rashedi S, Pfeferman M, Leyva H, Bacare B (2026). The American journal of medicine
     PMID: 42031191 | URL: https://pubmed.ncbi.nlm.nih.gov/42031191/

> ⚠️ Nhánh này chạy với bộ lọc SR/MA·RCT·guideline, nên nó KHÔNG trả lời "có nghiên cứu
> nào mới không" nói chung — nghiên cứu quan sát mới không xuất hiện ở đây.

### 3.6 ĐĂNG KÝ NGHIÊN CỨU — đã có ai ĐANG LÀM chưa? (ClinicalTrials.gov)
  → Không có hồ sơ đăng ký nào khớp truy vấn

> **Đã tra ngày 2026-10-25: ~0 hồ sơ khớp, 0 đang/sắp tuyển.**
> PubMed chỉ biết cái ĐÃ CÔNG BỐ; mục này mới trả lời "đang có ai làm".
> ClinicalTrials.gov chủ yếu phủ THỬ NGHIỆM CAN THIỆP. Còn phải tự tra thủ công:
> · Tổng quan hệ thống → PROSPERO: https://www.crd.york.ac.uk/prospero/
> · Đăng ký quốc tế khác → WHO ICTRP: https://trialsearch.who.int/
> (hai nguồn này không có API mở miễn phí — hệ KHÔNG tra, đừng coi là đã tra)
> ☐ Bác sĩ đã tự tra PROSPERO   ☐ Bác sĩ đã tự tra WHO ICTRP
> Nơi hệ ĐỌC: `gate_params.G0.registry_manual_checked = {"ictrp": "YYYY-MM-DD"}`
> (ngày tự tra, không ở tương lai — G0-HUMAN-08); có thử nghiệm đang tuyển khớp ⇒ thêm `registry_overlap_assessment`.

**Tổng PMIDs thật tìm được:** 30 bài từ 30 PMID duy nhất

---

## PHẦN 4 — PHÂN TÍCH KHOẢNG TRỐNG (tự động từ evidence thật)

**Mức độ bằng chứng hiện có:** YẾU — mới 1 RCT (theo số hit của bộ lọc, CHƯA sàng lọc mức liên quan)

**Mức bằng chứng SAU sàng lọc (agent `tong-quan-y-van`):** Sau sàng lọc 62 bản ghi PubMed: 0 bài liên quan trực tiếp trong nền G0 (đếm lại 2026-12-14 sau đọc toàn văn, CAPA-20261214-01 và CAPA-20261214-02; đếm lại 2026-12-15 sau hai lượt kiểm máy API; đếm lại 2026-12-16 theo CAPA-20261216-01 — PMID 40667713 chuyển gián tiếp); liên quan gián tiếp có nghiên cứu quan sát hồi cứu trên dữ liệu chăm sóc ban đầu ở Úc (PMID 40667713 — BTM xác nhận theo KDIGO, tỷ lệ kê SGLT2i tính trên mọi người BTM ở mọi mức eGFR và trên nhóm đủ tiêu chuẩn thử nghiệm eGFR ≥ 20 kèm UACR ≥ 22,6 mg/mmol, khác mẫu số của kết cục phụ 3b), các nghiên cứu hồi cứu ở Hoa Kỳ đo xét nghiệm creatinin + UACR ở quần thể chưa biết BTM (PMID 38922613, 33722396) và nghiên cứu ở Tây Ban Nha, Kenya và Thái Lan (PMID 41741270, 32111192, 39507052), một nghiên cứu cắt ngang chăm sóc ban đầu ở Girona Sud, Catalonia cho số trái chiều — 95,91% trong 16.404 người ĐTĐ típ 2 được làm CẢ eGFR và UACR ít nhất một lần, không theo cửa sổ 12 tháng (PMID 41276836) — và 1 RCT can thiệp nhắc xét nghiệm (PMID 42031191); bổ sung 1 tổng quan hệ thống + phân tích gộp tỷ lệ xét nghiệm albumin niệu (PMID 41345917). Trong nước (Crossref): nhiều nghiên cứu cắt ngang về TỶ LỆ BTM ở ĐTĐ típ 2 ngoại trú (1 bài liên quan trực tiếp: doi:10.32895/hcjm.m.2025.11.21; doi:10.34071/jmp.2026.5.914 chuyển gián tiếp 2026-12-21 theo CAPA-20261221-01 — tiêu chuẩn loại trừ thu hẹp quần thể, kết cục bệnh thận ĐTĐ hẹp hơn) và vài nghiên cứu mô tả kê đơn; một nghiên cứu nội trú đo tỷ lệ làm UACR (PMID 41916900). G0 không chấm GRADE cho tập này.

**Khoảng trống nghiên cứu cụ thể:**
• Không thấy SR/MA trong PubMed, truy vấn G0 «("Diabetes Mellitus, Type 2"[Mesh] OR "type 2 diabetes"[tiab]) AND ("Renal Insufficiency, Chronic"[Mesh] OR "Diabetic Nephropathies"[Mesh] OR "chronic kidney disease"[tiab] OR albuminuria[tiab]) AND ("Guideline Adherence"[Mesh] OR "Practice Patterns, Physicians'"[Mesh] OR "care gap"[tiab] OR "albuminuria testing"[tiab] OR "albuminuria screening"[tiab] OR undiagnosed[tiab] OR underdiagnos*[tiab] OR underuse[tiab] OR underutili*[tiab]) AND (outpatient*[tiab] OR "Ambulatory Care"[Mesh] OR "Primary Health Care"[Mesh] OR "primary care"[tiab]) AND 2019:2026[dp]» — chỉ trong phạm vi một truy vấn, KHÔNG phải kết luận «chưa có tổng quan»
• Không thấy guideline được PubMed đánh chỉ mục (PubMed, truy vấn G0 «("Diabetes Mellitus, Type 2"[Mesh] OR "type 2 diabetes"[tiab]) AND ("Renal Insufficiency, Chronic"[Mesh] OR "Diabetic Nephropathies"[Mesh] OR "chronic kidney disease"[tiab] OR albuminuria[tiab]) AND ("Guideline Adherence"[Mesh] OR "Practice Patterns, Physicians'"[Mesh] OR "care gap"[tiab] OR "albuminuria testing"[tiab] OR "albuminuria screening"[tiab] OR undiagnosed[tiab] OR underdiagnos*[tiab] OR underuse[tiab] OR underutili*[tiab]) AND (outpatient*[tiab] OR "Ambulatory Care"[Mesh] OR "Primary Health Care"[Mesh] OR "primary care"[tiab]) AND 2019:2026[dp]») — văn bản quy phạm trong nước (Bộ Y tế…) và trang hiệp hội KHÔNG nằm trên PubMed: phải rà trước khi kết luận «chưa có»

**Đối chiếu đăng ký:** ClinicalTrials.gov: 0 hồ sơ đăng ký khớp truy vấn (chỉ phủ thử nghiệm; nghiên cứu quan sát thường không đăng ký).

> Các dòng trên do MÁY suy từ số hit của một truy vấn — mỗi dòng phủ định đã ghi phạm vi. Phát biểu khoảng trống
> có đọc bài nằm ở PHẦN 4b; nơi chốt là `gate_params.G0.novelty_justification`.

## PHẦN 4b — ĐỐI CHIẾU GUIDELINE, PHÁT BIỂU KHOẢNG TRỐNG, TÍNH MỚI (agent `khoang-trong-nghien-cuu`)
Nguồn: `G0_KHOANG_TRONG_btm-dtd2-ngoai-tru-BVQY175.json` — soạn bởi `khoang-trong-nghien-cuu (phiên Claude Code, điều phối trực tiếp — CHƯA qua đánh giá chéo hội đồng cổng); 2026-12-09 nâng lên lược đồ g0/khoang_trong/v2 theo chuẩn G0-2026.2 (Claude soạn CHỈ từ T3 G0_TONG_HOP_BANG_CHUNG + T4 v1 + phiếu G0_TRA_ICTRP_20261028.md, không thêm nguồn ngoài) — PI quyết ở G0-HUMAN-05/06` ngày 2026-12-09. **ĐỀ XUẤT — PI duyệt; nơi chốt là `gate_params.G0.novelty_justification`.**

**Guideline / văn bản quy phạm liên quan:**

| Văn bản / guideline | Năm | Nguồn | Nội dung liên quan | Mức/phân hạng theo nguồn |
|---|---|---|---|---|
| KDIGO 2024 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease | 2024 | Kidney Int 2024;105(4S):S117-S314 · PMID 38490803 · DOI 10.1016/j.kint.2023.10.018 | Định nghĩa và phân loại BTM theo eGFR (G1–G5) và albumin niệu (A1–A3), bất thường kéo dài trên 3 tháng; đánh giá bằng eGFR + UACR ở người có nguy cơ (gồm ĐTĐ). Là chuẩn định nghĩa ca BTM của đề tài. | nguồn có phân hạng riêng từng khuyến cáo — CẦN PI đối chiếu nguyên văn khi trích |
| KDIGO 2022 Clinical Practice Guideline for Diabetes Management in Chronic Kidney Disease | 2022 | Kidney Int 2022;102(5S):S1-S127 · PMID 36272764 · DOI 10.1016/j.kint.2022.06.008 | Khuyến cáo SGLT2i cho người ĐTĐ típ 2 + BTM có eGFR từ 20 mL/phút/1,73 m²; ACEi/ARB cho người ĐTĐ có tăng huyết áp và albumin niệu — căn cứ định nghĩa 'đủ chỉ định' cho mục tiêu điều trị. | KDIGO tự phân hạng: SGLT2i 1A; ACEi/ARB 1B — CẦN PI đối chiếu nguyên văn |
| ADA Standards of Care in Diabetes—2026, mục 11: Chronic Kidney Disease and Risk Management | 2026 | Diabetes Care 2026;49(Suppl 1):S246-S260 · PMID 41358881 · DOI 10.2337/dc26-S011 | Đánh giá UACR và eGFR ít nhất mỗi năm ở người ĐTĐ típ 2; quản lý nguy cơ thận — căn cứ chỉ số 'được xét nghiệm trong 12 tháng'. | ADA có hệ phân hạng A/B/C/E — CẦN PI đối chiếu cấp của khuyến cáo nguyên văn |
| ADA Standards of Care in Diabetes—2026, mục 9: Pharmacologic Approaches to Glycemic Treatment | 2026 | PMID 41358900 | Chọn thuốc hạ glucose theo bệnh kèm tim–thận, gồm SGLT2i. | CẦN PI đối chiếu nguyên văn |
| Bộ Y tế — Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2 (Quyết định 5481/QĐ-BYT ký 2020-12-30; sửa đổi bởi Quyết định 1353/QĐ-BYT ký 2021-02-23) | 2020 | Văn bản quy phạm trong nước, không lập chỉ mục PubMed; số hiệu xác nhận qua tra web 2026-10-25 (caselaw.vn, hoatieu.vn) — CHƯA đọc toàn văn | Hướng dẫn quốc gia về chẩn đoán và điều trị ĐTĐ típ 2 — chuẩn thực hành áp dụng tại bệnh viện Việt Nam; CẦN PI đọc mục theo dõi biến chứng thận và chỉ định SGLT2i, ACEi/ARB để đối chiếu với KDIGO/ADA. | nguồn không phân hạng |

**Phát biểu khoảng trống:** Y văn quốc tế cho thấy chuỗi chăm sóc thận cho người ĐTĐ típ 2 thường hụt ở xét nghiệm UACR, ghi nhận BTM và kê thuốc bảo vệ thận, mức độ rất khác nhau; ở Việt Nam, các nghiên cứu tìm được (PubMed + Crossref, tra 2026-10-25; chưa tra Google Scholar, thư viện luận văn và tạp chí không có DOI) chủ yếu ước tính tỷ lệ BTM ở người đã được xét nghiệm với định nghĩa không thống nhất (từ đủ tiêu chuẩn KDIGO, xác nhận sau 3 tháng, đến chỉ dùng eGFR hoặc chỉ một lần đo albumin niệu — chưa đủ tiêu chuẩn BTM) hoặc mô tả kê đơn ở người đã có BTM; trong phạm vi đã tra chưa thấy nghiên cứu đo đồng thời cả chuỗi xét nghiệm → phát hiện → ghi nhận → điều trị ở người ĐTĐ típ 2 ngoại trú tại bệnh viện quân đội.

**Loại khoảng trống:** boi_canh, ket_cuc, quan_the

**Mức tính mới:** mo_rong_boi_canh — Câu hỏi không mới trên thế giới; điểm mới nằm ở (1) đo cả chuỗi chăm sóc thận thay vì chỉ tỷ lệ BTM, (2) bối cảnh Khoa Khám bệnh một bệnh viện quân đội tuyến cuối phía Nam, (3) tạo số liệu nền cho dự án cải tiến (nhắc xét nghiệm trong HIS) tại chính BVQY175. Phạm vi tra: PubMed + Crossref; chưa tra Google Scholar, thư viện luận văn, tạp chí không đăng ký DOI.

**Trạng thái nguồn đã tra:** pubmed=day_du · clinicaltrials_gov=partial · who_ictrp=partial · crossref_tap_chi_trong_nuoc=partial · tap_chi_y_duoc_thuc_hanh_175=partial · prospero=khong_ap_dung

**Khoảng trống nằm ở (PICOS + bối cảnh — Robinson 2011):** quan_the: Người ĐTĐ típ 2 ngoại trú nói chung, kể cả người CHƯA được xét nghiệm — nghiên cứu Việt Nam tìm được chủ yếu ước tính tỷ lệ BTM ở người ĐÃ được xét nghiệm, hoặc mô tả kê đơn ở người đã có BTM. · ket_cuc: Cả chuỗi chăm sóc thận đo đồng thời: được xét nghiệm đủ UACR + creatinin trong 12 tháng → phát hiện BTM theo KDIGO 2024 (xác nhận sau 3 tháng) → ghi nhận chẩn đoán (mã ICD) → điều trị bảo vệ thận ở người đủ chỉ định theo KDIGO 2022. · boi_canh: Khoa Khám bệnh một bệnh viện quân đội tuyến cuối phía Nam (BVQY175) — trong phạm vi đã tra (PubMed, Crossref tiếng Việt, tiền tố DOI Tạp chí Y Dược Thực hành 175, ClinicalTrials.gov, WHO ICTRP) chưa thấy nghiên cứu cùng câu hỏi.

**Lý do khoảng trống (bốn nhóm của Robinson 2011, PMID 21937195):**

- thông tin thiếu hoặc không chính xác (insufficient or imprecise information): Chưa có số liệu Việt Nam về tỷ lệ người ĐTĐ típ 2 ngoại trú được xét nghiệm đủ UACR + creatinin; tổng quan hệ thống có gộp (PMID 41345917: tổng quan 30 nghiên cứu, gộp định lượng 6 đoàn hệ chăm sóc thường quy — đọc toàn văn 2026-12-14) cho tỷ lệ xét nghiệm uACR không đồng nhất rất cao (49%, KTC 95% 7–93%, I² khoảng 100%), nên không mượn được ước lượng của hệ thống y tế khác.
- không đúng thông tin cần (not the right information): Nghiên cứu trong nước dùng định nghĩa BTM không thống nhất (chỉ eGFR hoặc một lần đo albumin niệu — chưa đủ tiêu chuẩn KDIGO) và mỗi nghiên cứu chỉ đo MỘT khâu (tỷ lệ BTM hoặc kê đơn), không đo cả chuỗi xét nghiệm → phát hiện → ghi nhận → điều trị cần cho dự án cải tiến tại BVQY175.

**Tổng quan hệ thống làm nền (Lund 2016, PMID 27797786):** PMID 41345917

**Ghi chú nguồn:** PubMed: lấy đủ 60/60 bản ghi nhánh không lọc của truy vấn G0 + 3 truy vấn bổ sung. ClinicalTrials.gov: bộ G0 gửi chuỗi cú pháp PubMed nên kết quả 0 hồ sơ không có giá trị kết luận; tra lại qua connector (type 2 diabetes chronic kidney disease, địa điểm Vietnam) ngày 2026-10-25: 2 thử nghiệm thuốc (NCT07662135, NCT02540993), không có nghiên cứu về chuỗi chăm sóc. WHO ICTRP: «partial» — máy tra hộ 2026-10-28 (G0_TRA_ICTRP_20261028.md: 3 lượt theo tiêu đề/điều kiện tiếng Anh, chưa mở từng hồ sơ; không thấy hồ sơ cùng câu hỏi), chủ nhiệm đã xác nhận (gate_params.G0.registry_manual_checked.ictrp = 2026-10-28). Crossref: 5 truy vấn tiếng Việt, không phủ tạp chí không đăng ký DOI. Tạp chí Y Dược Thực hành 175: tra Crossref theo tiền tố DOI 10.59354 — không thấy bài về chuỗi chăm sóc thận ở ĐTĐ; có 1 bài mô tả dùng thuốc ĐTĐ ở người cao tuổi ngoại trú BVQY175 (DOI 10.59354/ydth175.2023.227).

---

## PHẦN 5 — THIẾT KẾ GỢI Ý SƠ BỘ (G1 quyết định chính thức)

> ✅ **Đã có quyết định thiết kế:** `cross_sectional` theo thiết kế đã ghim ở G1 — dòng «Ưu tiên 1» bên dưới theo quyết định đó, KHÔNG suy từ số hit; mục này chỉ còn giá trị lịch sử.
```
┌─────────────────────────────────────────────────────────────┐
│ Ưu tiên 1 (hệ gợi ý từ bằng chứng thật):                   │
│   Thiết kế `cross_sectional` theo thiết kế đã ghim ở G1...
│   Lý do: suy từ 0 SR/MA · 1 RCT · 27 quan sát (số hit, chưa sàng lọc)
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
☑ Truy vấn PubMed đã chạy (30 bài tải về / 30 PMID duy nhất)
☑ Khoảng trống nghiên cứu đã phân tích
☑ T3 (G0_TONG_HOP) và T4 (G0_KHOANG_TRONG v2) có và đạt kiểm máy (G0-AUTO-09)
☑ Đã tra đăng ký nghiên cứu đang tiến hành

PHẦN CHỈ BÁC SĨ QUYẾT ĐƯỢC (hệ KHÔNG tự điền; ☑ = ĐÃ GHI trong gate_params — đạt hay không do bộ chấm quyết)
☑ PICO/PECO 4 thành phần            → gate_params.G0.population/intervention/comparison/outcomes (khung khác: .khung_cau_hoi = pcc|spider)
☑ Kết cục CHÍNH duy nhất + thang đo + thời điểm → .primary_outcome{,_measure,_timepoint}
☑ Đối chiếu bộ kết cục cốt lõi (COMET) + vì sao quan trọng với người bệnh → .bo_ket_cuc_cot_loi/.ket_cuc_quan_trong_voi_nguoi_benh
☐ Giả thuyết H0/H1 + chiều kỳ vọng  → .hypothesis_h0/.hypothesis_h1/.expected_direction
☑ Loại câu hỏi + loại kiểm định     → .question_type/.test_type
☑ FINER 5 tiêu chí, MỖI khoá một câu «ĐẠT — <lý do>» → .finer_feasible/_interesting/_novel/_ethical/_relevant
☑ Đã đọc lại bằng chứng + biện minh tính mới (bỏ nhãn [DỰ THẢO …]) → .evidence_reviewed_confirmed/.novelty_justification
☑ Tự tra WHO ICTRP, ghi NGÀY tra  → .registry_manual_checked = {"ictrp": "YYYY-MM-DD"}
☑ Chốt PICO (vai trò + thời điểm + dấu nội dung) → .pico_confirmed/.reviewed_by_role/.reviewed_at/.dau_van_tay_chot
```

**Hành động tiếp theo của bác sĩ** (danh sách SỐNG luôn ở `python3 tools/hoi_dong_cong.py cham-song --study btm-dtd2-ngoai-tru-BVQY175 --gate G0`):
> PI đã chốt G0 lúc 2026-12-15T14:07:28+07:00. Nếu bộ chấm báo dấu vân tay lệch (G0-HUMAN-07) thì chỉ cần chốt lại; các bước 1–4 dưới đây là quy trình lần đầu.
1. Đọc ĐỦ danh sách bài ở PHẦN 3 (bảng sàng lọc §3.0 nếu có) và hồ sơ đăng ký ở §3.6
2. Mở `study_meta.json`, điền khối `gate_params.G0` theo bảng trên
3. Chạy `python tools/g0_quality_gate.py --study btm-dtd2-ngoai-tru-BVQY175` — bộ chấm in `dau_van_tay_chot` của nội dung HIỆN TẠI;
   xác nhận SAU CÙNG (sửa quyết định hay dựng lại A1 sau khi xác nhận làm dấu đổi ⇒ phải xác nhận lại)
4. Khi trạng thái đạt `PASS_G0_CONFIRMED` thì mới chạy G1 (`thiet-ke-nghien-cuu`)

Dựng lại A1 sau khi agent cập nhật hai tệp ở §3.0/PHẦN 4b (không tra lại PubMed):
`python3 tools/run_g0_auto.py --study btm-dtd2-ngoai-tru-BVQY175 --dung-lai-a1`

> G0 KHÔNG tự kích hoạt G1. Bác sĩ tự chạy G1 sau khi chốt câu hỏi.

---

*Cần bác sĩ kiểm chứng. Artifact này [BẢN NHÁP TỰ ĐỘNG] — bác sĩ xác nhận trước khi tiến G1.*
