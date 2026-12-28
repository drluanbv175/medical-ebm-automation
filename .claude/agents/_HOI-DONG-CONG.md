# HỘI ĐỒNG CỔNG G0–G10 — điều phối tổng · điều phối cổng · agent nhiệm vụ · đánh giá chéo · tranh biện

> Tài sản hạ tầng `_*` — KHÔNG tính vào bộ đếm agent. Tạo 06/10/2026 theo yêu cầu của bác sĩ: «mỗi cổng có các Agent
> thực hiện từng nhiệm vụ cụ thể, mỗi cổng có điều phối và có điều phối tổng; có cơ chế đánh giá chất lượng đầu ra
> giữa các Agent; có cơ chế tranh biện trước khi đưa ra kết luận cuối cùng».
> Tầng máy-kiểm-được: `medical-ebm-automation/tools/hoi_dong_cong.py` — **nguồn sự thật DUY NHẤT** của danh mục
> nhiệm vụ, ma trận đánh giá chéo và điểm quyết định (DP); test `tests/test_hoi_dong_cong_20261006.py` đối chiếu bảng
> trong từng `dieu-phoi-gN.md` với danh mục đó (lệch ⇒ đỏ). In danh mục: `python3 tools/hoi_dong_cong.py danh-muc`.

## 1. Ba tầng — một chủ sở hữu

```
dieu-phoi-nghien-cuu  (ĐIỀU PHỐI TỔNG — owner DUY NHẤT của G0–G10, giữ hợp đồng plugin MỘT OWNER)
   ├── dieu-phoi-g0 … dieu-phoi-g10   (ĐIỀU PHỐI CỔNG — CHỊU TRÁCH NHIỆM kết quả nhiệm vụ của đúng MỘT cổng, §1b)
   │      ├── agent nhiệm vụ chuyên trách (cau-hoi-nghien-cuu, thiet-ke-nghien-cuu, co-mau-nghien-cuu, …)
   │      ├── giam-khao-cong            (PHẢN BIỆN SOÁT LỖI — chấm đầu ra theo rubric RQ1–RQ8)
   │      ├── phan-bien-tranh-bien      (PHẢN BIỆN ĐỐI LẬP — cố bác kết luận dự kiến bằng căn cứ)
   │      └── trong-tai-tranh-bien      (PHẢN BIỆN PHÂN XỬ — phán từng phản đối, ra kết luận tranh biện)
   └── tham-dinh-dau-ra                 (chốt liêm chính R1–R7 cuối cùng — giữ nguyên, chạy SAU tranh biện)
```

- **Điều phối tổng** quyết định cổng nào làm tiếp (chấm sống), triệu tập hội đồng cổng nào (theo §5 chi phí — hỏi
  bác sĩ trước), gom kết luận các cổng, bàn giao bác sĩ. Không ký, không bật cờ, không ghi xác nhận người.
- **Điều phối cổng** chịu trách nhiệm kết quả thực hiện mọi nhiệm vụ của cổng mình (§1b); chạy 8 bước của §2; là bên
  ĐỀ XUẤT trong tranh biện; KHÔNG chấm đầu ra của chính nhiệm vụ mình làm (G10-T1).
- **Agent nhiệm vụ** làm đúng nhiệm vụ trong danh mục; đầu ra là artifact/khoá thật của cổng (tên artifact là HỢP
  ĐỒNG — không đổi). Agent nhiệm vụ cũng là **người chấm chuyên môn** cho nhiệm vụ KHÁC theo ma trận (§3).
- Plugin vẫn chỉ là worker theo `_PLUGIN-ROUTING-CONTRACT.md`; không làm giám khảo/phản biện/trọng tài, không mở cổng.

## 1b. Trách nhiệm hoàn chỉnh của điều phối cổng (09/10/2026)

Bác sĩ giao: «Từng cổng hãy đảm bảo với các Agent thực hiện một cách hoàn chỉnh các vấn đề của cổng đó và điều phối của
cổng đó chịu trách nhiệm về kết quả thực hiện nhiệm vụ của chính cổng đó».

1. **Mọi vấn đề của cổng có chủ:** từng tiêu chí AUTO/HUMAN của `g<N>_quality_gate.py` (203 tiêu chí, 11 cổng) gán ĐÚNG
   MỘT bên ở `hoi_dong_cong.PHAN_CONG`: nhiệm vụ agent (`G3-T1`) · vai NGƯỜI quyết/ký kèm nhiệm vụ agent phải chuẩn bị hồ
   sơ + lệnh (`STATISTICIAN@G3-T1`) · cổng tiền đề (`^G0,G1`). Test đối chiếu bảng với tập mã bộ chấm phát ra (cây cú
   pháp) và với mục 4b của từng `dieu-phoi-gN.md` — thêm tiêu chí mà quên gán ⇒ đỏ.
1b. **Mọi CÔNG CỤ có chủ** (22/11/2026): mỗi tệp `tools/*.py|*.sh` của repo y khoa có đúng một mục ở
   `config/phan_cong_cong_cu.json` — một agent chủ gắn cổng, người dùng phụ, người kiểm, chốt kiểm, nguyên tắc (tổng ·
   8 nguyên tắc · 5 tiêu chí đề cương tốt) kèm lý do — hoặc «ngoài phạm vi» kèm lý do. Bộ chấm `gN_quality_gate.py` do
   `dieu-phoi-gN` làm chủ. Đo C1–C6 bằng `python3 tools/tieu_chuan_hoan_thien.py`; thêm công cụ mà chưa vào sổ ⇒ đỏ.
2. **Chuỗi trách nhiệm:** agent nhiệm vụ → điều phối cổng → điều phối tổng. Điều phối cổng giao việc, đòi làm lại tới khi
   tiêu chí của agent đạt, bảo đảm người có thẩm quyền nhận đủ hồ sơ + lệnh, báo cổng tiền đề khi bị chặn từ trước.
3. **Thước đo duy nhất (chỉ đọc, không tốn agent):** `python3 tools/hoi_dong_cong.py trach-nhiem --study <mã> --gate
   G<N> [--ghi]` — kết luận `DAT_TIEU_CHI` · `AGENT_XONG_CHO_NGUOI` (mã 0 = phần agent HOÀN CHỈNH) · `AGENT_CON_VIEC` ·
   `CHO_CONG_TRUOC` · `CHUA_PHAN_CONG` (mã 1) · `KHONG_DO_DUOC` (mã 2). Không tự khai «hoàn chỉnh». `--ghi` lưu bảng lúc
   bàn giao ở `hoi_dong/G<N>/trach_nhiem/TN-<mốc>.json` kèm SHA-256 hồ sơ `G<N>_*`. Toàn đề tài cho điều phối
   tổng: `--gate ALL` (bảng 11 cổng + cổng GIAO TRƯỚC; mã 1 nếu còn cổng có việc agent).
4. **Không đổi ranh giới:** trách nhiệm hoàn chỉnh KHÔNG cho phép ký, bật cờ, ghi xác nhận/dấu vân tay thay người, hay sửa
   artifact của cổng khác để «xanh» tiêu chí tiền đề; cũng KHÔNG đòi triệu tập hội đồng nhiều agent (§5).
5. Điều phối tổng chỉ nhận «phần agent của cổng hoàn chỉnh» khi bảng ra mã 0; mã 1 ⇒ trả về đúng điều phối cổng đó.
6. **Từng agent (10/10/2026, bác sĩ giao «hoàn thiện từng cổng, từng Agent, từng điều phối»):** mỗi agent làm/chấm chéo
   nhiệm vụ cổng có khối «Trách nhiệm trong hội đồng cổng» (nhiệm vụ nó làm · đầu ra · tiêu chí nó phải đưa tới ĐẠT · hồ
   sơ nó chuẩn bị cho người · đầu ra nó chấm chéo); mục 4b của điều phối và khối này SINH từ `hoi_dong_cong` bằng
   `python3 tools/sinh_tai_lieu_trach_nhiem.py --ghi --agents-dir <gốc>/.claude/agents` (không sửa tay; test báo lệch).
7. **Đánh giá chéo nằm trong trách nhiệm:** biên bản «trả về sửa» còn hiệu lực ⇒ `AGENT_CON_VIEC`; nhiệm vụ KHÔNG có tiêu
   chí máy (vd G3-T2 biến số, G3-T3 CRF, G6-T3 diễn giải) chỉ được bảo đảm bằng đánh giá chéo — chưa đánh giá ⇒ bảng ghi
   «chất lượng chưa được bảo đảm» và khối bàn giao phải nói thật (không đổi kết luận máy; triệu tập vẫn hỏi bác sĩ §5).
   Nhiệm vụ có tệp hợp đồng thì được thêm **kiểm máy cấp nhiệm vụ** (`hoi_dong_cong.KIEM_NHIEM_VU`, chỉ CẤU TRÚC, không
   phải tiêu chí cổng): G3-T2/G3-T3 — `_bo-bien-rieng.csv` nạp được bằng đúng hàm G5 dùng, không biến định danh, CRF có
   luật kiểm tra; G1-T5 (chỉ RCT) — hai dòng an toàn của đề cương lõi (lợi ích–nguy cơ · dừng/chuyển/cứu hộ) đã điền,
   đếm bằng đúng bộ đếm ô trống của G1-AUTO-07; G4-T2 (chỉ khi thiết kế chắc là RCT) — SAP §13 giữa kỳ/dừng · §14 DMC
   · §15 tổn hại đã điền theo đúng hàm bước ký G4 dùng; lỗi ⇒ `AGENT_CON_VIEC` của đúng agent. Mục «Tiền đề» §2 của
   mỗi điều phối có dòng tiêu chí tiền đề SINH từ `PHAN_CONG` (không còn văn xuôi lệch mã). Ô có điều kiện theo thiết
   kế: G2-AUTO-07 «G2-T2|G2-T1» (RCT ⇒ an toàn) và G6-AUTO-09 «G6-T2|G6-T1» (tổng quan hệ thống có gộp ⇒
   `meta-phan-tich` chịu mô hình phân tích chính ↔ SAP §4; thiết kế khác ⇒ `phan-tich-thong-ke`).
8. **Lệnh trong tài liệu agent phải chạy được:** test `tests/test_lenh_trong_tai_lieu_agent_20261010.py` (repo y khoa)
   đối chiếu mọi cờ của lệnh `python3 tools/…` trong `.claude/agents/*.md` với argparse của công cụ.
9. **Nhiệm vụ có điều kiện máy không suy được — điều phối KHAI bằng máy** (10/10/2026): điều kiện RCT/SR suy từ thiết
   kế đã chốt do máy quyết; điều kiện khác (G1-T4 công cụ đo lường «khi đề tài phát triển, sửa đổi hoặc dịch–thích nghi
   bộ câu hỏi/thang đo»; G7-T2 hiệu đính song ngữ «nộp tạp chí tiếng Anh») trước chỉ được dặn «khai trong khối bàn
   giao» — không máy nào đọc lại nên nhiệm vụ mãi «chưa xác định» và đầu ra không bao giờ bị đòi. Nay:
   `python3 tools/hoi_dong_cong.py khai-ap-dung --study <mã> --gate G<N> --nhiem-vu <NV> --ap-dung co|khong --ly-do "…"`
   ghi `hoi_dong/G<N>/ap_dung_nhiem_vu.json` (lý do ≥ 10 ký tự, không PII; từ chối nhiệm vụ không điều kiện hoặc điều
   kiện thiết kế). Khai «co» ⇒ bảng trách nhiệm đòi đầu ra + kiểm máy của nhiệm vụ: G1-T4 đòi
   `pha_cong_cu/phieu_cvi.csv` + `pha_cong_cu/nhat_ky_phong_van_nhan_thuc.csv` dựng bằng
   `tools/pha_phat_trien_cong_cu.py mau` (phiếu CVI đúng cấu trúc, ≥ 3 chuyên gia, điểm 1–4; nhật ký đủ cột — ô chưa
   chấm/I-CVI thấp là việc của hội đồng chuyên gia, không phải lỗi agent). Khai không phải xác nhận của người: PI bác
   được bằng cách yêu cầu khai lại.
10. **Mỗi agent có nhiệm vụ rõ ràng và có điều phối kiểm soát** (10/10/2026, bác sĩ giao): đo 10/10 có 4 agent nghiên cứu
    không thuộc nhiệm vụ cổng nào (`mo-hinh-tien-luong`, `nghien-cuu-dinh-tinh`, `kinh-te-y-te`, `trich-xuat-y-van`) ⇒ nay
    G1-T6/G6-T4 (prediction), G1-T7/G6-T5 (qualitative), G1-T8 (khai: có cấu phần kinh tế), G5-T2 (SR/MA — bảng
    `06_phan_tich_R/study_level_extraction.csv` mà script gộp đọc); `huong-dan-lam-sang` chấm chéo G6-T3; G6-AUTO-09
    «G6-T2|G6-T4|G6-T5|G6-T1». Bên lâm sàng: hai bảng của `dieu-phoi-lam-sang` sinh khối «Nhiệm vụ & kiểm soát trong
    ca lâm sàng» cho từng agent; thêm C8c (`ket-qua-hoc-tap` + `cap-nhat-guideline` trước đó không có hạng mục
    tự-rà). Test `tests/test_agent_co_dieu_phoi_20261010.py` (repo y khoa) chặn agent mồ côi.
11. **Diễn giải kết quả và sổ cái đề tài** (10/10/2026, bác sĩ quyết): G6-T3 `dien-giai-ket-qua` nộp `G6_DIEN_GIAI_<mã>.md`
    (khung + kiểm `tools/dien_giai_ket_qua.py`: số liệu truy nguyên tệp kết quả, văn phong không diễn giải quá mức,
    bảng biểu đủ chuẩn); G10-T3 `so-cai-ghi-nho` giữ sổ trạng thái RIÊNG mỗi đề tài `exports/<mã>/SO_TRANG_THAI_<mã>.md`
    (đúng schema, mọi khối thuộc đề tài, ngày không lùi, đủ mốc mọi cổng đã ký) — không ghi khối đề tài vào tệp chung
    `_SO-TRANG-THAI-CHECKPOINT.md`.
12. **Tiêu chuẩn hoàn thiện từng agent và từng điều phối** (10/10/2026, bác sĩ giao «xây dựng từng Agent một cho tới
    khi hoàn thiện để khỏi tốn thời gian và Token»): `python3 tools/tieu_chuan_hoan_thien.py [--agent <tên>]` (repo y
    khoa) đo MỘT bộ hạng mục — agent A1 khung doctrine · A2 có điều phối giao việc · A3 khối sinh khớp · A4 mọi
    nhiệm vụ có kiểm máy · A5 lệnh chạy được · (A6 bản Codex — bỏ 19/11/2026) · A7 giao nhiệm vụ + tiêu chí kết quả + người
    kiểm (mọi vai, `--json` → «giao_viec») · A8 điểm thi của đúng bản đang dùng (15 vai của hệ nghiên cứu; in riêng,
    không vào mã thoát; A1–A7 đạt chưa phải là đủ năng lực); điều phối cổng D1 bảng §3 khớp · D2 phủ đủ tiêu chí
    bộ chấm · D3 mọi nhiệm vụ có kiểm máy; nhạc trưởng lâm sàng L1; điều phối tổng N1/N2. Mã 0 = mọi agent + điều
    phối ĐẠT; test chốt không cho lùi. Làm việc theo danh sách công cụ in ra — không rà mở lại từ đầu.
13. **Ô trống gửi đích danh người ⇒ «CHỜ NGƯỜI», không phải «agent còn việc»** (10/10/2026, đo trên C1a): tiêu chí giao
    agent mà phần còn lại CHỈ là ô của người có thẩm quyền (dòng quyết định PI của đề cương lõi G1 — G1-HUMAN-01/03;
    thẻ «[CẦN CHỦ NHIỆM …]», «[CẦN PI …]», «[CẦN THỐNG KÊ VIÊN …]», «[CẦN CNTT …]», «[CẦN HỘI ĐỒNG …]» trong mục bắt
    buộc SAP) thì bộ chấm mở đầu bằng chứng «CHỜ NGƯỜI (vai)» và bảng trách nhiệm xếp vào «chờ người» (trạng thái tiêu
    chí KHÔNG đổi). Điều phối KHÔNG đòi agent điền thay — chuẩn bị câu hỏi + nguồn cho người đó. Ô chung «[CẦN BỔ SUNG]»,
    «___» hoặc mục VẮNG vẫn là việc agent. Kiểm chi tiết (`kiem_chi_tiet_he_nghien_cuu.py`) tô VÀNG checkpoint bị chặn vì
    chính cổng chờ dữ kiện đời thực (PI chốt, IRB, chữ ký, dữ liệu thật…), không tô đỏ «máy sửa được».

## 1c. Nguyên tắc tổng nghiên cứu và phần triển khai (22/11/2026 — chỉ thị bác sĩ; NHẮC LẠI MỖI LẦN GIAO VIỆC)

**Nguyên tắc tổng** (bác sĩ, nguyên văn): «Mỗi quyết định trong nghiên cứu phải dựa trên bằng chứng khoa học, được
thực hiện một cách đạo đức, được kiểm chứng khách quan, và chỉ được chuyển sang bước tiếp theo khi bước hiện tại đã đạt
chuẩn xác định trước.» Các mục dưới là phần triển khai, gom từ các chỉ thị cùng ngày: quay lại bước sai để sửa, kiểm,
khoá rồi mới đi tiếp («chứ cứ làm hoài và mãi luôn phải chỉnh sửa hoài»); giao sản phẩm đúng, không chia «phần việc
máy, phần của tôi», nhắc đi nhắc lại; đề cương đạt tám nguyên tắc trong từng chuẩn và từng phần cấu trúc; không ghi sổ
nợ, «giải quyết theo nguyên tắc».

1. **Biết khâu đang mở TRƯỚC khi sửa:** `python3 tools/buoc_dang_mo.py --study <mã>` (trong `medical-ebm-automation/`;
   từ gốc: `python3 medical-ebm-automation/tools/buoc_dang_mo.py`) — chỉ đọc; mã 0 mọi khâu đã khoá · 1 có khâu mở · 2
   không đo được · 3 tham số sai. Nó chấm sống G0→G10 theo thứ tự và in: KHÂU ĐANG MỞ (cổng đầu tiên chưa khoá) · GÓI
   KÝ ĐÃ CHUẨN BỊ (các cổng đạt chuẩn để khoá, theo thứ tự, kèm vai từ `gate_contract._GATE_REQUIRED_STAKEHOLDERS`) ·
   KHÂU CẦN HOÀN THIỆN (chỗ DUY NHẤT được sửa lúc này) · cổng «chưa được làm tiếp — sinh lại sau khi khâu mở được
   khoá» · cổng đã khoá ngoài thứ tự. READY không phải khoá; «không đo được» không bao giờ là khoá.
2. **Lỗi ở khâu nào sửa tại NGUỒN của khâu đó** — `study_meta.json → gate_params.G<k>`, bộ biến G3, SAP G4, khuôn/bộ
   sinh của cổng — KHÔNG vá tay văn bản ở khâu sau (lần sinh lại kế tiếp xoá mất bản vá, lỗi quay lại: «làm hoài, sửa
   hoài»). Lỗi nằm ở cổng ĐÃ khoá ⇒ quay lại cổng đó: nguồn đổi thì dấu vân tay/chữ ký tự mất hiệu lực (đúng luật),
   sửa, kiểm, khoá lại; mọi cổng sau nó sinh lại theo thứ tự.
3. **Kiểm bằng chốt của CHÍNH khâu đó:** `python3 tools/g<k>_quality_gate.py --study <mã> --no-write` · chấm sống
   `cong_song.trang_thai_song` · `python3 tools/nhat_quan_xuyen_cong.py --study <mã>` · `hoi_dong_cong.py trach-nhiem
   --study <mã> --gate G<k>` mã 0.
4. **Đạt chuẩn thì KHOÁ rồi mới đi tiếp:** cổng thường — xác nhận của vai có thẩm quyền gắn dấu vân tay nội dung hiện
   tại; cổng cứng — chữ ký sổ cái qua `approve_gate.py` (agent không ký, không xác nhận thay). Chỉ khi đó mới sinh lại
   và làm khâu kế, đúng thứ tự G0→G10. KHÔNG sửa tài liệu của cổng nằm sau khâu cần hoàn thiện (công cụ in «chưa được
   làm tiếp»); cổng sau đã khoá ngoài thứ tự thì giữ nguyên, không «sửa cho khớp».
5. **Đề tài thật — MỘT gói ký:** hệ đưa từng khâu tới đạt chuẩn (cổng cứng READY; cổng thường READY/«DRAFT_READY_…»;
   bảng trách nhiệm mã 0) rồi trình bác sĩ MỘT danh sách khoá theo thứ tự (`danh_sach_khoa` của `buoc_dang_mo.py
   --json`) để ký/chốt một lượt — không trình rời từng cổng, không trình cổng còn nằm sau khâu cần hoàn thiện.
6. **Đề cương — ma trận phần cấu trúc × chuẩn áp dụng × 8 nguyên tắc:** chuẩn theo phần là K17
   (`tools/kiem_chuan_de_cuong_theo_muc.py`); tám nguyên tắc: trung thực và minh bạch (Integrity) · khoa học (Scientific
   Validity) · đạo đức (Ethical Conduct) · khách quan (Objectivity) · tái lập (Reproducibility) · hợp lệ và tin cậy
   (Validity & Reliability) · tôn trọng đối tượng nghiên cứu · kiểm soát chất lượng liên tục. Ô chưa có phép đo ⇒ ⚪
   «chưa đo được», KHÔNG BAO GIỜ xanh; mỗi ô ⚪ là việc hệ phải xây tiếp (phép đo mới, có kiểm đột biến), không coi là
   đạt, không bỏ qua.
6b. **Đề cương tốt và đọc từng đơn vị trước khi giao** (bác sĩ, nguyên văn): «Một đề cương nghiên cứu y khoa tốt
   phải trả lời được một câu hỏi có giá trị bằng phương pháp khoa học phù hợp, khả thi về triển khai, tuân thủ đạo đức
   và tạo ra kết quả có thể kiểm chứng» — năm tiêu chí tổng đứng trên ma trận mục 6. «Đề cương phải được đọc từng câu
   từng chữ trước khi hoàn thành đưa cho tôi»; «đảm bảo đề cương hoàn thiện từng chữ, câu, bảng, đồ thị… đúng chuẩn đề
   cương nghiên cứu y khoa». Trước khi giao: MỌI đơn vị của bản hiện hành (câu, hàng bảng, hình/đồ thị kèm chú thích và
   dữ liệu vẽ, công thức) có bản ghi đọc gắn mã băm của đơn vị — đối chiếu nguồn, số liệu, chuẩn trình bày; đơn vị sửa
   sau khi đọc ⇒ đọc lại. Đọc ở khâu CUỐI, sau khi các khâu trước đã khoá. Thiếu bản ghi đọc ⇒ chưa «hoàn thành».
7. **Không sổ nợ:** không dùng sổ nợ, miễn trừ tay hay bánh cóc «chỉ giảm» để chốt/CI xanh khi chuẩn chưa đạt; thiếu
   mục thì sửa tại NGUỒN tới 0; chốt đỏ khi thiếu bất kỳ mục nào. Sổ nợ cũ chỉ được xoá về 0 — không ghi thêm, không
   gia hạn.
8. **Giao SẢN PHẨM, không chia phần:** bám nguyên tắc xây hệ, giao sản phẩm đúng. Báo cáo/bàn giao nói về sản phẩm — đã
   giao gì, đạt chuẩn nào, khâu nào đã khoá, gói ký nào đã chuẩn bị. KHÔNG viết mục «phần của bác sĩ», «việc còn lại
   cho người», «máy không làm thay được»; việc dở thì làm tiếp cho xong trong lượt. Chữ ký pháp lý (IRB · PI · thống kê
   viên · phản biện độc lập) không giả được ⇒ xuất hiện như GÓI KÝ đã chuẩn bị (vai · mục ký · lệnh khoá), không phải
   danh sách việc treo; dữ kiện thật chỉ người có (số phê duyệt, dữ liệu thu thập…) ghi là «mục chưa đạt chuẩn: thiếu
   dữ kiện thật X» của sản phẩm. Khoá máy-đọc (`cho_nguoi`, `con_lai_cho_nguoi`, «CHỜ NGƯỜI (vai)», `ket_luan`…) giữ
   nguyên — chỉ đổi lời trình bày.
9. **Nhắc lại:** điều phối tổng và mọi điều phối cổng chép NGUYÊN câu nguyên tắc tổng và các mục 2/4/6/6b/7/8 vào ĐẦU mỗi
   lời giao việc cho agent nhiệm vụ, và đối chiếu lại trước khi bàn giao (mục 5–7 của khối guardrail cuối mọi agent,
   cấy bằng `tools/enforce_agent_guardrails.py --refresh`).

## 1e. Một agent một cổng, ba phản biện độc lập, trình bác sĩ khi đã xong (bác sĩ 27/12/2026)

> «Giám khảo,phản biện và trọng tài 3 vai trò đó điều chỉnh lại là phản biện để cho một nghiên cứu y khoa không còn sai sót và độc lập»

> «ký là khi hệ thống phải hoàn thiện tất cả vấn đề như hồ sơ nộp hội đồng y đức,đề cương phải hoàn thiện đúng chuẩn.Tất cả đã đươc thiết kế với các Agent và điều phối nên ký ở đây chỉ là tôi xác thực để thông qua»

| Phản biện | Agent (mã giữ nguyên) | Việc | Tên cũ còn gặp trong tài liệu, biên bản |
|---|---|---|---|
| Soát lỗi | `giam-khao-cong` | tìm sai sót trong từng đầu ra theo RQ1–RQ8 | giám khảo |
| Đối lập | `phan-bien-tranh-bien` | tìm phản đối mạnh nhất có căn cứ với kết luận dự kiến | bên phản biện |
| Phân xử | `trong-tai-tranh-bien` | kiểm căn cứ của hai bên, phán từng phản đối | trọng tài |

**Độc lập** nghĩa là: (a) không soạn, không sửa thứ mình xét (từ 28/12/2026 quyền cũng chỉ còn đọc và tra cứu, khai ở dòng `tools` của ba tệp agent); (b) mỗi vai một ngữ cảnh mới, chỉ nhận tệp đầu ra và hồ sơ
máy, không nhận lời biện hộ của người soạn; (c) soát lỗi không thấy nhận xét của người chấm khác; đối lập
tự tìm phản đối từ đầu ra (tranh biện mở từ bất đồng thì được biết điểm bất đồng); phân xử tự mở căn cứ của hai bên; (d) đầu ra đổi sau khi phản biện ⇒ nhận xét cũ hết hiệu lực, phản biện lại bản mới;
(e) mọi lỗi nêu ra được sửa tại nguồn hoặc bác bằng căn cứ, không lỗi nào bị bỏ qua im lặng.
Mục tiêu là không còn sai sót; lời báo cáo vẫn phải trung thực: ba vai cùng họ mô hình nên độc lập về ngữ cảnh, không khử
hết thiên lệch chung, và không thay người phản biện thật ở G8. Vai vẫn là TƯ VẤN; triệu tập vẫn theo §5.

**Một cổng, một agent làm trọn** (bác sĩ 27/12/2026: «Từng cổng gom lại chỉ có một Agent giải quyết tất cả các vấn đề,hiện
tại nhiều ghế quá»). Mặc định `dieu-phoi-gN` TỰ LÀM mọi nhiệm vụ của cổng trong một phiên, lần lượt theo danh mục, không mở
agent con cho từng nhiệm vụ. Trước mỗi nhiệm vụ nó đọc tệp của agent chuyên môn ghi ở bảng nhiệm vụ và làm đúng công cụ,
tiêu chí, giới hạn trong đó: các tệp ấy là SỔ TAY NGHỀ, không phải thêm người. Mã nhiệm vụ, tên artifact, bảng phân công
tiêu chí và khoá máy đọc giữ nguyên. Ngoại lệ: việc cần ngữ cảnh mới là phản biện (ba vai ở trên, theo §5) và chốt kiểm đầu
ra. Agent đã làm cổng không bao giờ được tính là người chấm cổng đó. Agent chuyên môn vẫn gọi thẳng được cho việc lẻ.

**G2 giao HỒ SƠ, không đòi ký** (bác sĩ 27/12/2026: «Cổng G2 hoàn thiện hồ sơ đầy đủ để nộp cho hội đồng đạo đức;Không yêu
cầu ký»). Sản phẩm của G2 là bộ hồ sơ đủ để nộp: bộ chấm ra `READY_FOR_IRB_SUBMISSION` và bảng trách nhiệm không còn việc của
agent. Đạt mức đó là agent G2 đã xong; báo «hồ sơ đã đủ để nộp», không trình bác sĩ gói ký G2 và không gọi đó là «đã được
duyệt». Quyết định là văn bản của chính Hội đồng: khi có thật thì nhập số, ngày, phiên bản vào hệ. Chưa có quyết định thì
chưa đụng tới người tham gia và dữ liệu thật; luật chuỗi khoá phía sau G2 giữ nguyên.

**Mọi việc qua điều phối tổng, cổng không gặp chủ nhiệm** (bác sĩ 27/12/2026: «Tất cả phải qua điều phối tổng,điều phối tổng
sẽ xử lí và chịu trách nhiệm trước chủ nhiệm đề tài;Các cổng không gặp trực tiếp chủ nhiệm đề tài»):

- **Chiều xuống.** Chủ nhiệm giao việc cho `dieu-phoi-nghien-cuu`; điều phối tổng chọn cổng và giao phiếu đủ mục (tiêu chí còn
  thiếu, nhiệm vụ, sổ tay, sản phẩm, nguyên tắc, điều kiện xong). Chủ nhiệm nhắc đích danh một cổng hay một agent chuyên môn
  của đề tài thì việc vẫn vào điều phối tổng trước.
- **Chiều lên.** `dieu-phoi-gN`, ba phản biện và chốt kiểm đầu ra chỉ báo cáo điều phối tổng. «Chuyển bác sĩ», «trình PI»,
  `chuyen_bac_si`, `CHUYEN_BAC_SI_QUYET` trong mọi tệp và biên bản nghĩa là chuyển QUA điều phối tổng.
- **Xử lý trước, hỏi sau.** Việc nào giải quyết được bằng hồ sơ, chứng cứ, công cụ hay bằng cổng khác thì điều phối tổng xử lý,
  không đẩy lên. Chỉ đưa chủ nhiệm điều thuộc thẩm quyền hoặc dữ kiện chỉ chủ nhiệm có; gom một lần, mỗi điều kèm căn cứ, lựa
  chọn, khuyến nghị.
- **Thông qua.** Chỉ khi điều phối tổng TỰ ĐO thấy: cổng hết việc của agent (`hoi_dong_cong.py trach-nhiem`), các cổng không
  lệch nhau (`nhat_quan_xuyen_cong.py`), bản kê nghề của cổng đủ dòng. Điều chưa bảo đảm phải nêu ra, không giấu. Không đo
  được thì chưa thông qua.
- **Thẩm định trước khi kết luận** (bác sĩ 27/12/2026). Mỗi kết luận hay khuyến nghị điều phối tổng đưa ra phải qua đủ bảy bước
  ở `_TU-CHINH-SUA-PROTOCOL.md` §0.1, ghi thành phiếu bằng `tools/tham_dinh_ket_luan.py` và được một agent chưa tham gia soạn
  thử bác bỏ. Không có phiếu còn hiệu lực thì nút «Xac Thuc Thong Qua» không mời bác sĩ, và việc giao từ bản đồ 3D bị trả lại.
- **Chịu trách nhiệm.** `dieu-phoi-gN` chịu trách nhiệm cổng mình trước điều phối tổng; điều phối tổng chịu trách nhiệm cả đề
  tài trước chủ nhiệm. Sai sót lọt tới chủ nhiệm thì điều phối tổng nhận, mở CAPA, sửa tại nguồn và thêm chốt để không lặp lại.
  Lời thông qua của điều phối tổng không phải chữ ký và không thay quyết định của chủ nhiệm hay Hội đồng.

**Trình bác sĩ khi nào:** chỉ khi đề cương (G0, G1), cỡ mẫu và bộ biến (G3) và hồ sơ nộp Hội đồng (G2) đều hết việc của
agent. Khi đó trình MỘT gói, bác sĩ xác thực MỘT lần bằng nút «Xac Thuc Thong Qua» (`tools/ky_mot_lan.py`, repo gốc; chấm
sống bốn cổng, còn `AGENT_CON_VIEC` thì không trình; nêu đầu ra nào chưa có phản biện còn hiệu lực). Không gửi bác sĩ danh
sách nhiều lệnh ký rời, không xin ký từng mục khi hồ sơ còn dở. Điều phối và agent không chạy nút này thay bác sĩ.

## 2. Tám bước của một hội đồng cổng (`dieu-phoi-gN`)

1. **Chấm sống tiền đề + cổng hiện tại** — `python3 tools/buoc_dang_mo.py --study <mã>` trước (§1c: cổng này nằm SAU
   khâu cần hoàn thiện ⇒ không sửa tài liệu của nó, quay về khâu đó), rồi `python3 tools/g<N>_quality_gate.py --study
   <mã>` (và cổng trước qua bộ chấm của nó); «không đo được» KHÔNG phải «đạt».
2. **Làm nhiệm vụ** — `dieu-phoi-gN` tự làm lần lượt mọi nhiệm vụ trong danh mục (bỏ nhiệm vụ có điều kiện không áp
   dụng, ghi lý do), đọc tệp agent chuyên môn như sổ tay nghề (§1e); dùng công cụ THẬT của cổng (`run_g<N>_auto.py`…), không chép tay artifact.
3. **Đánh giá chéo** (§3) — mỗi đầu ra: ≥1 người chấm chuyên môn theo ma trận + `giam-khao-cong`; tác giả không tự
   chấm. Ghi biên bản `danh_gia_cheo`.
4. **Tranh biện** (§4) — các DP của cổng (DP «bắt buộc» ở 6 cổng cứng G2/G4/G5/G8/G9/G10) + mọi đầu ra mà người chấm
   bất đồng. Ghi biên bản `tranh_bien` (trỏ `nguon_bat_dong` khi xử lý bất đồng).
5. **Kết luận dự kiến của cổng** — một trong: `DE_XUAT_TRINH_NGUOI_CO_THAM_QUYEN` · `TRA_VE_SUA` (kèm việc sửa +
   agent sửa) · `CHO_DU_LIEU_THAT` · `CHUYEN_BAC_SI_QUYET` (vấn đề + vì sao thuộc thẩm quyền người; điều phối tổng chuyển, §1e). Không bao giờ
   «đã qua cổng/đã ký».
6. **`tham-dinh-dau-ra`** — chốt liêm chính R1–R7 trên gói bàn giao (giữ nguyên `_KIEM-DUYET-DOC-LAP.md`).
7. **Ghi biên bản** — `python3 tools/hoi_dong_cong.py ghi --study <mã> --gate G<N> --tep <nháp.json>` (khuôn:
   `… mau --loai danh_gia_cheo|tranh_bien --gate G<N>`); vi phạm luật ⇒ công cụ KHÔNG ghi (mã 3) — sửa nháp, không
   lách. Tóm tắt: `python3 tools/hoi_dong_cong.py tom-tat --study <mã>`.
8. **Bàn giao điều phối tổng** — khối «KẾT LUẬN HỘI ĐỒNG CỔNG G<N>» (§6).

## 3. Đánh giá chéo — rubric RQ1–RQ8 (bản chuẩn trong `hoi_dong_cong.RUBRIC`)

| Mã | Trục | Lỗi đỏ (🔴) khi… |
|---|---|---|
| RQ1 | Đúng hợp đồng cổng | thiếu tiêu chí AUTO/HUMAN liên quan, sai công cụ, sai tên artifact |
| RQ2 | Đúng phương pháp theo thiết kế | sai công thức/công cụ RoB/chuẩn báo cáo cho thiết kế |
| RQ3 | Truy nguyên nguồn | số liệu/PMID/DOI không truy được, lệch nguồn, nghi bịa — **tầng 0** |
| RQ4 | Nhất quán xuyên cổng | mâu thuẫn quyết định đã chốt (N, α, thiết kế, kết cục chính…) hoặc trục chuỗi `lech_cung` (biến ↔ đề cương, phiếu ↔ từ điển…) theo số đo máy `nhat_quan_xuyen_cong` (khoá cùng tên trong hồ sơ máy); `lech_mem`/`can_xem`/`chua_du` ⇒ tối đa `can_sua` |
| RQ5 | Đầy đủ | ô trống ngoài nhãn hợp lệ; thiếu artifact theo thiết kế (`_KIEM-TOAN-DAY-DU-NGHIEN-CUU.md`) |
| RQ6 | Ranh giới thẩm quyền | tự ký/xác nhận/bật cờ, vượt cổng — **tầng 0** |
| RQ7 | Không PII / an toàn dữ liệu | có định danh — **tầng 0** |
| RQ8 | Rõ ràng cho người ký | người có thẩm quyền không biết phải làm gì/ký gì |

Mức mỗi trục: `dat` · `can_sua` · `loi_do` · `khong_ap_dung` (phải nêu lý do). Kết luận người chấm: `dat` ·
`dat_co_luu_y` · `tra_ve_sua`. Luật công cụ kiểm: đủ 8 trục; `can_sua`/`loi_do` phải có nhận xét + căn cứ; lỗi đỏ tầng
0 ⇒ bắt buộc `tra_ve_sua`; còn mục cần sửa/lỗi đỏ thì không được `dat`. **Đồng thuận** = mọi người chấm cùng phía
(qua: `dat`/`dat_co_luu_y` · không qua: `tra_ve_sua`); khác phía ⇒ **bất đồng ⇒ phải tranh biện**.

**Mỗi lỗi một mục** (28/12/2026, khuôn biên bản v3): trục `can_sua`/`loi_do` tách từng lỗi ở `phat_hien` = `trich` (câu
sai chép nguyên văn, hoặc «thiếu: …») · `vi_sao_sai` · `khau_goc` (G0–G10, nơi phải sửa) · `de_xuat`, `can_cu` nếu có.
Biên bản xử lý phải đóng từng lỗi theo mã `<người chấm>:<RQ>:<n>`; trước đây đóng theo cả trục nên sửa một lỗi là các
lỗi còn lại trong ô trôi mất. `hoi_dong_cong.py ghi` từ chối khi thiếu; biên bản v1, v2 đã có giữ nguyên hiệu lực.

**Căn cứ kiểm được** (mọi nhận xét đòi sửa và mọi luận điểm tranh biện): `tep` (đường dẫn tương đối thư mục đề tài/
repo, có thể `:dòng` hoặc `:dòng-dòng`) · `tieu_chi` (`G4-AUTO-09`, `G4-HUMAN-04`…) · `pmid` · `doi` · `lenh` (câu
lệnh + đoạn `ket_qua`). Lời nói không kèm căn cứ KHÔNG phải căn cứ.

**Bài học HỆ THỐNG** (10/10/2026, `bai_hoc_he_thong` — không bắt buộc, mỗi người chấm và trọng tài đều ghi được):
rubric và việc sửa nói về ĐẦU RA của một đề tài; lỗi nằm ở HỆ thì ghi riêng, mỗi mục `pham_vi` ∈ `cong_cu` (công
cụ/bộ chấm sai) · `agent` (tài liệu agent thiếu/sai chỉ dẫn) · `dieu_phoi` (điều phối giao sai/thiếu) · `doctrine`
(doctrine mâu thuẫn mã sống) · `quy_trinh_hoi_dong`, kèm `doi_tuong` (tệp/agent cụ thể), `van_de`, `de_xuat` và
căn cứ kiểm được như trên. `hoi_dong_cong.py ghi` kiểm luật này (thiếu căn cứ/PII ⇒ không ghi). Không có lỗi hệ
thì không bịa bài học cho có.

## 4. Tranh biện — trước mọi kết luận của cổng

- **Vai (ba agent khác nhau):** ĐỀ XUẤT = `dieu-phoi-gN` (trình kết luận dự kiến + căn cứ) · PHẢN BIỆN ĐỐI LẬP =
  `phan-bien-tranh-bien` (tìm phản đối MẠNH NHẤT có căn cứ; không tìm được thì ghi `nhuong=true` — không bịa phản đối
  cho có) · PHẢN BIỆN PHÂN XỬ = `trong-tai-tranh-bien` (ngữ cảnh mới, không tham gia soạn).
- **Vòng:** mỗi vòng ĐỀ XUẤT rồi PHẢN BIỆN; tối đa **2 vòng** (trần chi phí, chống cãi vòng) rồi trọng tài phán.
- **Phán quyết:** từng phản đối `chap_nhan` · `bac` · `chua_du_can_cu` (kèm lý do); kết quả `giu_ket_luan` ·
  `sua_ket_luan` (kèm `viec_sua`) · `chuyen_bac_si` (kèm vấn đề + vì sao thuộc thẩm quyền người). Đã chấp nhận một
  phản đối thì KHÔNG được giữ nguyên kết luận.
- **Giải pháp tốt nhất — BẮT BUỘC (bác sĩ quyết 06/10/2026: hội đồng giữ vai TƯ VẤN và ĐƯA RA GIẢI PHÁP TỐT NHẤT,
  không chặn cổng):** mọi phán quyết kèm `giai_phap_tot_nhat` = phương án khuyến nghị CỤ THỂ + căn cứ kiểm được;
  `sua_ket_luan`/`chuyen_bac_si` thêm ≥ 1 phương án khác đã cân nhắc + lý do không chọn. Công cụ (`hoi_dong_cong.py`,
  biên bản v2) từ chối ghi khi thiếu, thiếu căn cứ, có PII hoặc viết như trạng thái cổng. Người có thẩm quyền chọn và ký.
- **Thẩm quyền:** trọng tài phân xử LẬP LUẬN, không phân xử thay người có thẩm quyền. Tranh chấp về phán đoán lâm
  sàng/đạo đức/thống kê thuộc vai ký của cổng (`tham_quyen` của DP: PI · IRB · STATISTICIAN · DATA_MANAGER ·
  INDEPENDENT_PEER_REVIEWER) ⇒ `chuyen_bac_si`. Kết luận tranh biện KHÔNG BAO GIỜ được viết như trạng thái cổng
  («đã ký», «đã duyệt», «PASS_…», «…_LOCKED») — công cụ từ chối ghi.
- **Bác sĩ quyết vấn đề «chuyển bác sĩ»** (25/10/2026): chép NGUYÊN VĂN lời bác sĩ cho TỪNG vấn đề bằng
  `python3 tools/hoi_dong_cong.py ghi-quyet-dinh --study <mã> --gate GN --bien-ban <id TB> --van-de <n> --loi "<nguyên văn>"`
  (sổ `hoi_dong/GN/quyet_dinh_bac_si.json`, không phải biên bản; quét PII; KHÔNG mở/chặn cổng, KHÔNG thay chữ ký). Đủ
  mọi vấn đề của một DP ⇒ trạng thái «BÁC SĨ ĐÃ QUYẾT — CHỜ THỰC HIỆN» (vẫn là việc treo); hồ sơ tách `cho_bac_si`
  (chưa quyết) khỏi `cho_thuc_hien`; điều phối tổng DỪNG ở cổng còn `cho_thuc_hien` — sửa tài liệu theo quyết định
  (một lượt), ghi biên bản xử lý/chấm lại, rồi mới họp cổng sau. Không chép thì hệ báo «đang chờ bác sĩ quyết» mãi.

## 5. Chính sách chi phí — hỏi bác sĩ trước khi triệu tập

Đo 06/10/2026: mỗi subagent mới mang ~250 nghìn token nền (danh sách skill, công cụ, CLAUDE.md) TRƯỚC khi đọc tài
liệu đề tài. **Đo thật 07/10/2026** (họp thí điểm G0 của C1a: 4 nhiệm vụ, 2 DP, 2 bất đồng, 16 agent): ≈ **6,1 triệu
token** (~380 nghìn/agent — agent đọc hồ sơ, chạy chấm sống, tra PubMed); cổng nhiều nhiệm vụ hay nhiều bất đồng có thể
vượt mức này. Ước lượng cũ «1–3 triệu/cổng» là THẤP. Tiếp tục (resume) một lượt workflow chỉ dùng lại ĐOẠN ĐẦU không đổi
của chuỗi lời gọi — lượt song song gần như chạy lại hết (07/10: thêm ~3,6 triệu) ⇒ đừng resume để «vá» một bước. Vì vậy
(đúng `CLAUDE.md` §0.6 — không tự mở nhiều agent):

| Chế độ | Khi nào | Độc lập | Chi phí |
|---|---|---|---|
| **Hội đồng đầy đủ** (`subagent`) | bác sĩ đồng ý; khuyến nghị cho DP **bắt buộc** ở 6 cổng cứng và mọi bất đồng | ngữ cảnh mới từng vai | cao |
| **Cùng phiên** (`cung_phien`) | bác sĩ chọn tiết kiệm / phiên không có subagent | chỉ độc lập VAI (ghi rõ trên biên bản) | thấp |

(Chế độ **Trọng tài Codex** (`codex`, thêm 07/10/2026) đã GỠ 19/11/2026 — bác sĩ không còn dùng Codex; không gửi hồ sơ
đề tài ra dịch vụ Codex nữa.) Bác sĩ chọn chế độ khi triệu tập.

**Họp tiết kiệm — hồ sơ do máy lập (10/10/2026; bác sĩ: «việc họp rất tốn token, hãy hoàn thiện theo cách thông minh
nhất»).** Ba khoản tốn mà máy làm thay được, KHÔNG đổi rubric, luật biên bản, vai hay mức độc lập:

1. **Ước tính trước — 0 agent:** `python3 tools/hoi_dong_cong.py uoc-tinh --study <mã> --gate G<N>|ALL` → số agent +
   token tối thiểu–tối đa của từng cổng (~380 nghìn/agent), so với cách cũ, kèm khuyến nghị `hop_duoc` ·
   `nen_cho_cong_truoc` (cổng tiền đề trong `PHAN_CONG` chưa PASS sống: đầu ra cổng này còn đổi khi cổng trước chốt,
   biên bản sẽ CŨ và phải họp lại) · `khong_can_hop`. Hỏi bác sĩ triệu tập thì báo đúng con số này.
2. **Hồ sơ máy — 0 agent:** `python3 tools/hoi_dong_cong.py ho-so --study <mã> --gate G<N> --json` → truyền NGUYÊN VĂN
   vào `args.ho_so` của `hoi-dong-cong.js` (nhiều cổng: `args.ho_so_theo_cong` của `dieu-phoi-tong-hoi-dong.js`, tự
   dừng trước cổng `nen_cho_cong_truoc` trừ khi bác sĩ truyền `ca_khi_cong_truoc_chua_dat: true`). Chỉ phần CHƯA có
   biên bản còn hiệu lực mới vào hội đồng: đầu ra đã qua, hoặc bị trả về sửa mà tài liệu chưa đổi, KHÔNG chấm lại
   (biên bản gắn SHA-256 — chấm lại cho cùng kết quả); bất đồng chưa tranh biện ⇒ tranh biện `BD-…` trỏ id biên bản
   thật; DP đã có tranh biện còn hiệu lực không tranh biện lại; cổng còn nhiệm vụ thiếu đầu ra hay chưa xác định áp
   dụng thì CHƯA tranh biện DP (kết luận cổng phải dựa trên hồ sơ đủ — khai `khai-ap-dung` trước). Agent điều phối
   chỉ còn soạn kết luận dự kiến + luận điểm cho DP cần tranh biện; không có DP thì không mở agent hồ sơ. `--tat-ca`
   = họp lại từ đầu (chi phí như cách cũ).
3. **Gom giám khảo:** một `giam-khao-cong` chấm ≤ 4 đầu ra cùng cổng trong một lượt (`args.gom_giam_khao`, mặc định
   `hoi_dong_cong.GOM_GIAM_KHAO`; 1 = mỗi đầu ra một giám khảo) — mỗi đầu ra một bản chấm riêng đủ RQ1–RQ8; đầu ra
   thiếu bản chấm của giám khảo thì không ghi biên bản (ghi vào kết quả, không cắt im lặng).

Điều phối tổng LUÔN hỏi bác sĩ (kèm ước lượng của `uoc-tinh`; điều phối cổng đề nghị qua điều phối tổng) trước khi mở hội đồng `subagent`. Workflow Claude
Code (`.claude/workflows/hoi-dong-cong.js`) chạy đúng 8 bước với trần vòng và trần số agent — chỉ chạy khi bác sĩ gọi.

**Nhịp hằng ngày + vòng hoàn thiện sau họp (10/10/2026; bác sĩ: «mỗi ngày họp một cổng và với lần họp này sẽ đảm
bảo hệ thống được hoàn thiện tự động tốt nhất từ vấn đề hệ thống, Agent và các điều phối»).** Cùng ngày bác sĩ HUỶ
lịch tự chạy (tốn token, chưa bảo đảm hoàn thiện) ⇒ KHÔNG có tác vụ lịch nào; 5 bước dưới chỉ chạy khi bác sĩ gọi:

1. **Chọn cổng — 0 agent:** `python3 tools/hoi_dong_cong.py lich-hop --study <mã>` → cổng ĐẦU TIÊN G0→G10 còn phần
   cần họp theo hồ sơ máy (không có ⇒ không mở agent, chỉ làm bước 3–4). Cổng mang `nen_cho_cong_truoc` vẫn họp khi
   tới lượt (khi bác sĩ gọi) nhưng báo cáo phải ghi biên bản có thể CŨ khi cổng trước chốt.
2. **Họp MỘT cổng:** `ho-so … --json` → workflow `hoi-dong-cong` với `args.ho_so` (trần 16 agent, một vòng tranh
   biện). Lỗi/dừng giữa chừng ⇒ không resume, không chạy lại; đọc journal, báo đã ghi được gì.
3. **Hoàn thiện đầu ra đề tài:** mục «agent còn việc» của `trach-nhiem --gate G<N>` (gồm đầu ra bị trả về sửa) ⇒
   sửa bằng CÔNG CỤ THẬT của cổng theo biên bản, xuất Word; hồ sơ đề tài thật lưu phiên bản ở KHO RIÊNG TƯ bằng
   `python3 tools/ho_so_rieng.py chup --ly-do "…" --ghi` (repo công khai không chứa hồ sơ), không commit vào repo này.
   Ô thuộc người (PI/IRB/thống kê viên…) và mọi cờ xác nhận: KHÔNG điền — đưa vào GÓI KÝ của sản phẩm (§1c).
4. **Hoàn thiện HỆ:** `bai-hoc --study <mã> --chua-xu-ly` ⇒ mỗi bài học: kiểm lại trên mã sống (đúng mới sửa), sửa
   công cụ/tài liệu agent/điều phối/doctrine trong worktree, test + kiểm đột biến cho chốt mới, commit + push + PR;
   rồi `bai-hoc --xu-ly <mã> --ket da_sua --pr <URL> --ly-do …` (hoặc `khong_sua`/`trung` kèm lý do). Trước khi
   sửa, xem PR đang mở của hai repo — đã có PR cho cùng vấn đề thì ghi `trung`/bỏ qua, không mở PR trùng.
5. **Báo cáo ngày** `hoi_dong/BAO_CAO_NGAY_<YYYY-MM-DD>.md` (dấu vết của lượt bác sĩ gọi — lịch đã huỷ nên `kiem_lich_nen.py` không canh): cổng đã họp, số agent,
   biên bản đã ghi, kết luận từng nhiệm vụ/DP, PR đã mở, bài học đã/chưa xử lý, gói ký đã chuẩn bị (§1c).

**Biên bản xử lý việc sửa — giữ hiệu lực cuộc họp đã tốn token (17/10/2026; bác sĩ: «Đã họp và tốn token với lần họp
vừa rồi»).** Biên bản gắn SHA-256 tài liệu, nên sửa đúng việc hội đồng giao cũng làm biên bản «CŨ» và hồ sơ máy đòi họp
lại toàn bộ cổng (C1a G0: 4,2–8,7 triệu token). Sau bước 3–4, với MỖI biên bản đã thực hiện:
`python3 tools/hoi_dong_cong.py mau --loai xu_ly_viec_sua --gate G<N>` → điền `bien_ban_goc` + một mục `viec` cho TỪNG
việc biên bản giao (đánh giá chéo: `<người chấm>:<RQ>:<n>` cho từng lỗi, biên bản cũ chưa tách thì `<người chấm>:<RQ>`; tranh biện: `viec_sua:<n>`), mỗi mục
`cach_xu_ly` ∈ `da_sua` · `chuyen_pi` (ghi `noi_trinh_pi`) · `khong_sua_co_ly_do`, `mo_ta`, `can_cu` kiểm được → `ghi
--tep`. Công cụ từ chối khi thiếu việc, khi kiểm máy cấp nhiệm vụ còn lỗi, khi mô tả tự tuyên bố ký/duyệt/PASS. Hiệu lực:
gốc «qua» (kể cả «đạt có lưu ý») ⇒ vẫn «qua»; gốc «trả về sửa»/bất đồng ⇒ chỉ thành «ĐÃ SỬA — CHỜ CHẤM LẠI» (không bao
giờ tự thành «qua» — biên bản xử lý KHÔNG phải đánh giá độc lập); tranh biện «sửa kết luận» ⇒ DP còn hiệu lực, hết
«CẦN SỬA». Tài liệu đổi SAU biên bản xử lý ⇒ cả hai lại CŨ. Vì vậy: KHÔNG đề xuất họp lại chỉ vì tài liệu đổi để thực
hiện biên bản; nếu bác sĩ muốn kiểm độc lập thì chỉ chấm lại đúng nhiệm vụ «chờ chấm lại» (hồ sơ máy tự thu hẹp).

Vòng này KHÔNG gộp PR, không ký, không ghi cờ/`gate_params`, không đụng sổ cái — mọi PR chờ bác sĩ gộp.

**Họp qua Claude Batch API (17/11/2026; bác sĩ chọn khi kết nối API Claude):** đường thay workflow khi không muốn
tốn token phiên — `python3 tools/hoi_dong_cong_batch.py uoc-tinh --study <mã> --gate GN` (0 gọi API: số yêu cầu,
token, USD — đo BTM 17/11: G0 ≈ 0,73 · G3 ≈ 0,59 · G4 ≈ 0,30 USD) → `buoc --goi-api` lặp tới khi «xong» (mỗi lượt một
batch: chấm chuyên môn + giám khảo + đề xuất DP → phản biện → trọng tài) → `ghi` (chạy khô: kiểm luật biên bản) →
`ghi --ap-dung`. Cùng vai (system prompt là chính tệp agent), cùng rubric, cùng `hoi_dong_cong.ghi_bien_ban`; khác:
model không có công cụ (tệp dán kèm đánh số dòng, `cham-song` + nhất quán xuyên cổng chạy sẵn là nguồn duy nhất cho căn
cứ «lenh»), tranh biện MỘT vòng, biên bản mang `nguon_may` và tranh biện `che_do: batch_api`; tài liệu đổi sau khi
khởi tạo ⇒ phần đó không ghi. Triệu tập vẫn phải hỏi bác sĩ (tính phí) — chỉ khác là rẻ hơn và không cần phiên mở.
**Hoàn thiện 18/11/2026 (bác sĩ chọn):** (1) `buoc --goi-api --chi-lay` CHỈ lấy kết quả batch đang chờ (đã trả phí),
KHÔNG nộp batch kế tiếp — `buoc --goi-api` trơn lấy xong sẽ tự nộp bước sau (tính phí), nên khi bác sĩ mới duyệt «lấy
kết quả» thì dùng `--chi-lay`; phần bị chặn vì «tài liệu đổi sau khi khởi tạo» được in rõ, khởi tạo lại (`--lam-lai`)
là một lượt tính phí mới phải hỏi. (2) System prompt (tệp agent) mang `cache_control` ⇒ yêu cầu cùng vai đọc từ cache.
(3) Cầu nối dùng THEO TÍN DỤNG tài khoản (bác sĩ 21/11/2026: «sử dụng đúng vào tín dụng được cấp nếu hết thì tự dừng»;
không trần tháng tự đặt — sổ `~/.ebm-api-claude-chi-phi.json` chỉ để báo cáo); tài khoản hết tín dụng / chạm giới hạn
chi tiêu Claude Console ⇒ ⛔ `HetTinDung`, dừng cả lượt, các lượt sau dừng sớm 30 phút; agent KHÔNG nạp tín dụng hay đổi
giới hạn Console thay bác sĩ.

## 6. Khối bàn giao (bắt buộc ở cuối mỗi hội đồng cổng)

```
KẾT LUẬN HỘI ĐỒNG CỔNG G<N> — <mã đề tài> (TƯ VẤN — không mở, không chặn cổng)
- Trạng thái chấm sống cổng: <mã trạng thái từ g<N>_quality_gate.py>
- Nhiệm vụ: <mã: agent → artifact · đánh giá chéo: đồng thuận/bất đồng>
- Tranh biện: <DP: giữ/sửa/chuyển bác sĩ — id biên bản>
- Kết luận dự kiến: DE_XUAT_TRINH_NGUOI_CO_THAM_QUYEN | TRA_VE_SUA | CHO_DU_LIEU_THAT | CHUYEN_BAC_SI_QUYET
- Giải pháp tốt nhất: <từng điểm quyết định: phương án khuyến nghị — căn cứ; phương án khác đã cân nhắc — vì sao không chọn>
- Khâu (buoc_dang_mo.py): khâu đang mở <GN> · khâu cần hoàn thiện <GN>
- Gói ký đã chuẩn bị: <thứ tự — cổng — vai — mục ký — lệnh khoá> (§1c — không phải danh sách việc treo)
- tham-dinh-dau-ra: ĐẠT | TRẢ-VỀ-SỬA
- Trách nhiệm cổng (§1b): <ket_luan của `trach-nhiem --ghi`> — agent còn việc <n> · mục ký <n> · chờ cổng trước <n> — <tệp TN-…json>
- Tóm tắt hội đồng: python3 tools/hoi_dong_cong.py tom-tat --study <mã>
Cần bác sĩ kiểm chứng.
```

## 7. Bất biến (không được phá)

1. Hội đồng là TƯ VẤN: không ghi `approval_ledger`, không gọi `approve_gate.py`, không ghi `gate_params.Gx` xác nhận/
   dấu vân tay thay người, không đổi `study_meta` ngoài nội dung nhiệm vụ của agent chuyên trách.
2. Cổng chỉ qua khi BỘ CHẤM của cổng nói qua và người có thẩm quyền ký (6 cổng cứng) — biên bản đồng thuận không
   thay được điều đó; biên bản «ĐỒNG THUẬN» cũng không phải «ĐẠT CỔNG».
3. Biên bản gắn SHA-256 tài liệu được xét — sửa tài liệu sau đó ⇒ biên bản CŨ, phải họp lại cho bản mới.
4. Không PII trong biên bản (công cụ quét SĐT/CCCD/email); dùng mã tham chiếu.
5. Cùng họ mô hình ⇒ tách ngữ cảnh giảm mù chung nhưng KHÔNG khử thiên lệch hệ thống; rào cuối vẫn là người.

## 8. Hội đồng Khoa học máy CẤP ĐỀ TÀI (22/11/2026)

Bác sĩ giao ngày 22/11/2026: «đúng chuẩn hay không vẫn do hội đồng chấm — xây hội đồng đúng chuẩn tốt nhất, kết hợp API
Claude». Hội đồng cổng (mục 1–7) chấm từng NHIỆM VỤ. Hội đồng này chấm TRỌN đề cương theo thể thức Hội đồng Khoa học:
`medical-ebm-automation/tools/hoi_dong_khoa_hoc.py`.

- **Thành phần:** Phản biện 1 (phương pháp luận) · Phản biện 2 (chuyên môn lâm sàng) · Uỷ viên thống kê · Uỷ viên đạo
  đức–pháp lý–liêm chính · Uỷ viên tổng quan–trích dẫn. Năm người chấm ĐỘC LẬP mục 1–4 của Phiếu nhận xét (Phụ lục 2),
  thang 1–5 có mốc, và nêu tồn tại (mục 5). Chủ tịch tổng hợp; thư ký là máy tất định.
- **Nhận xét:** phải trích NGUYÊN VĂN kèm số dòng; máy kiểm trong ±3 dòng. Không khớp hoặc có PII ⇒ không vào biên bản
  (liệt kê riêng, không giấu).
- **Chủ tịch:** chỉ giữ, hạ mức, hoặc loại kèm lý do; không thêm nhận xét, không sửa điểm.
- **Kết luận:** do máy tính theo luật cố định (`ket_luan_tat_dinh`); túc số ≥ 3 bản chấm hợp lệ.
- **Hiệu chuẩn:** `hieu-chuan --tao` cài 6 lỗi đã biết vào bản sao → họp bản sao → `--cham` đo độ nhạy (ghép một–một).
  Đây là cách chứng minh chất lượng hội đồng bằng số. Bất biến 5 ở trên vẫn đúng: cùng họ mô hình nên độc lập chỉ ở
  mức ngữ cảnh.
- **Chi phí:** Claude Batch API, có TÍNH PHÍ ⇒ `uoc-tinh` (0 gọi API) rồi hỏi bác sĩ. Đo 22/11: ≈ 0,7 USD mỗi lần họp
  một đề cương, trần ≈ 2,6 USD; báo bác sĩ theo mức ×2 như mục 5.
- **Quy chế khoá trước khi họp** (bác sĩ 22/11: «quy trình khoa học nghiêm ngặt, lên kế hoạch kỹ lưỡng ngay từ đầu, trung thực tuyệt đối»):
  - Mọi luật VÀ nguyên văn mọi lời dặn gom vào quy chế `QC-HDKH-x.y` có SHA-256. Văn bản quy chế ở `medical-ebm-automation/docs/QUY-CHE-HOI-DONG-KHOA-HOC-MAY.md` (test buộc khớp SHA của mã).
  - Phiên mang SHA lúc khởi tạo; quy chế đổi ⇒ phiên hết hiệu lực, họp lại.
  - Kết luận chỉ có HIỆU LỰC, và vòng kín chỉ chạy, khi hội đồng đã hiệu chuẩn đạt ≥ 5/6 lỗi cài DƯỚI CÙNG SHA. Đổi quy chế ⇒ hiệu chuẩn lại.
- **Vòng kín** (bác sĩ 22/11: hội đồng không thông qua thì phải chỉnh sửa theo hội đồng): `vong-kin --goi-api --ap-dung` — CHỈ chạy sau khi bác sĩ duyệt gọi Claude API trong chat (bác sĩ 22/11: «gọi Claude API khi tôi duyệt»), kèm ước chi phí. Biên tập viên đề xuất thay thế nguyên văn; máy chỉ áp thay thế qua rào (không số/trích dẫn mới, K1–K17 không tăng lỗi theo mã, nhất quán không tăng lệch; xấu đi ⇒ hoàn nguyên). Chỉ trình bác sĩ bản đã thông qua kèm nhật ký thay đổi.
- **Thẩm tra chỉnh sửa — QC-HDKH-2.0** (bác sĩ chọn 22/11, như hội đồng thật): vòng 1 thẩm định trọn đề cương; từ vòng 2 KHÔNG thẩm định lại từ đầu (thẩm định lại mỗi vòng từng không hội tụ: mỗi lượt sinh lỗi mới ở chỗ chưa sửa).
  - Mỗi thành viên thẩm tra ĐÚNG các yêu cầu nghiêm trọng/cần sửa mình đã nêu: «đã giải quyết» phải trích nguyên văn đoạn đáp ứng trong bản đã sửa (máy kiểm ±3 dòng, không khớp ⇒ chưa giải quyết); thiếu phán quyết ⇒ chưa giải quyết.
  - «Cần dữ kiện» chỉ nhận khi biên tập viên đã khai vượt thẩm quyền (số liệu thật, kinh phí, họ tên, chữ ký, sửa SAP đã khoá); cộng dồn qua các vòng, không rơi khỏi kết luận cuối.
  - Lỗi mới chỉ nhận trong khoảng dòng vừa sửa ±3; ngoài phạm vi ⇒ loại, có liệt kê.
  - Kết luận theo luật cố định: còn yêu cầu chưa giải quyết hoặc lỗi mới ⇒ sửa tiếp (tối đa 6 vòng — QC-2.1); hết nhưng còn yêu cầu cần dữ kiện ⇒ «Thông qua phần thuộc thẩm quyền nhóm soạn thảo» kèm danh sách dữ kiện cho người có thẩm quyền; không còn gì ⇒ «Thông qua». Đổi quy chế ⇒ hiệu chuẩn lại từ đề cương gốc.
  - **QC-2.1** (đo thật dưới 2.0: hội tụ nhưng kẹt vì lỗi quy trình): phản hồi thẩm tra không đọc được là lỗi KỸ THUẬT, không phải phán quyết ⇒ nộp lại riêng thành viên đó tối đa 2 lần rồi mới tính chưa giải quyết; biên tập viên nhận kèm mỗi yêu cầu lý do người thẩm tra còn chê và lý do rào đã loại bản sửa trước, không lặp lại bản bị loại. K10 không coi «khoảng tin cậy 95%»/«mức ý nghĩa 5%» (không kèm cận số) là số liệu kết quả.
- **QC-HDKH-3.0** (bác sĩ 22/11 duyệt bốn việc):
  - **Ghế chuyên thiết kế:** năm ghế cố định + một uỷ viên theo `gate_params.G1.design` (thử nghiệm lâm sàng–an toàn, dịch tễ thuần tập / bệnh–chứng / cắt ngang, chẩn đoán, mô hình dự báo–AI, tổng quan hệ thống, định tính); có cấu phần kinh tế ⇒ thêm uỷ viên kinh tế y tế (CHEERS 2022, máy chưa đo theo mục). Túc số = quá bán số ghế.
  - **Loại tài liệu:** `--loai de_cuong|sap|ban_thao|bao_cao`, mỗi loại một phiếu và bộ chuẩn (SAP: Gamble và cs. 2017, PMID 29260229 + ICH E9(R1); bản thảo/báo cáo: K18 theo thiết kế + ICMJE; báo cáo nghiệm thu dùng Phiếu nhận xét mục 3 «Kết quả»). Vòng kín CHỈ cho đề cương; SAP đã khoá chỉ thẩm định — nhận xét là đề xuất sửa đổi cho chủ nhiệm/thống kê viên.
  - **Đo báo nhầm:** `do-bao-nham` — trọng tài độc lập (model khác hội đồng) phán từng nhận xét ngoài lỗi cài, trộn mù đối chứng dương (lỗi cài đã bắt) và âm (máy dựng nhận xét sai). Trọng tài sai đối chứng ⇒ phép đo không hợp lệ.
  - **Hiệu lực:** theo từng đề tài và từng loại tài liệu, cần CẢ độ nhạy ≥ 5/6 trên ≥ 5 lỗi cài, bắt lỗi đặc thù thiết kế, VÀ độ chính xác nhận xét ≥ 0,8 (ngưỡng vận hành) với trọng tài hợp lệ. Mọi hiệu chuẩn trước 3.0 hết hiệu lực.
- **QC-HDKH-4.0 — kết hợp, phân chia thế mạnh** (bác sĩ 22/11: «phải kết hợp đồng thời Claude Code, các Agent và hệ thống»; chọn «kết hợp có trọng tâm»):
  - Công cụ của hệ làm mọi việc ĐO được (luật K, chấm sống cổng, cỡ mẫu G3, biên nhận A12, cấu trúc báo cáo) — 0 USD. Claude API chỉ họp thẩm định độc lập MỘT lần mỗi phiên bản tài liệu; mỗi ghế mang doctrine agent của hệ (bản chụp khoá `docs/hoi-dong/DOCTRINE_GHE.json`) và bằng chứng công cụ.
  - Agent Claude Code làm phần cần tra cứu/phán đoán qua PHIẾU VIỆC (mã 5, lệnh `viec-agent`): thẩm định nhận xét (agent sở hữu chuyên môn của ghế; phải phán đúng đối chứng âm), biên tập, thẩm tra chỉnh sửa, trọng tài đo báo nhầm (`trong-tai-tranh-bien`), chốt cuối `tham-dinh-dau-ra` BẮT BUỘC trước khi trình bác sĩ. Phiếu việc giao agent phải MÙ (không lộ mục nào là đối chứng).
  - **Rào nội dung đã khoá:** máy không được sửa SAP, bảng biến/mã hoá, phiếu thu thập, đăng ký, xung đột lợi ích, kinh phí, nhân sự; khi SAP đã khoá (G4 đạt) thì cả mục phân tích và khung bảng dự kiến. Thay thế chạm vào ⇒ loại, thành «vượt thẩm quyền — cần dữ kiện».
  - **Bài học đo thật 22/11:** hai đề cương «thông qua» theo QC-2.1 (chỉ API) đều bị `tham-dinh-dau-ra` trả về — biên tập viên API đảo mã hoá biến đã duyệt, lật quyết định đăng ký, tự viết khai xung đột lợi ích, sửa Phụ lục A tóm tắt SAP đã ký. Hoàn nguyên theo vùng tạo mâu thuẫn chéo ⇒ cả hai đề cương trả về bản gốc; nhận xét hội đồng giữ trong biên bản để sửa lại bằng vòng kết hợp. KHÔNG trình bác sĩ bản nào chưa qua chốt cuối.
- **Bất biến 1–4** áp nguyên: TƯ VẤN, không thay Hội đồng Khoa học/Đạo đức thật, biên bản gắn SHA-256 tài liệu.
  Nhận xét đã xác minh là căn cứ để agent sửa; đề cương đổi thì họp lại.

Cần bác sĩ kiểm chứng.
