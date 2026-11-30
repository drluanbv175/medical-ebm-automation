# ĐỀ XUẤT cho chủ nhiệm — sửa tại NGUỒN các lỗi A12 của đề tài C1a, theo đúng thứ tự khâu

Đề tài: `hai-long-benh-nhan-C1a-BVQY175` · Ngày soạn: 30/11/2026 · Người soạn: Claude Code (phiên sửa tại nguồn theo
phiếu `PHIEU-SUA-DE-CUONG-A12_20261130.md`, mục C1–C13).

> Máy CHƯA ghi gì vào `study_meta.json`, `_bien-phai-sinh.csv`, SAP G4 hay sổ cái phê duyệt. Các trường dưới đây là
> `gate_params` do chủ nhiệm đã xác nhận ở G1, công thức biến phái sinh do PI hoặc thống kê viên duyệt, và lựa chọn
> phương pháp do thống kê viên quyết, nên máy chỉ soạn đề xuất kèm câu chữ thay thế. Cần bác sĩ kiểm chứng.

## 0. Đã sửa xong ở đề cương nộp Hội đồng (G2)

Đề cương `DE_CUONG_NOP_HOI_DONG_hai-long-benh-nhan-C1a-BVQY175.md` đã sửa đủ C1–C13 của phiếu, xuất lại Word. Lượt
này sửa thêm dòng 623 (trọng số hậu phân tầng [34]): Lumley 2004 (doi:10.18637/jss.v009.i08, mục 2.3) chỉ nêu nguyên lý
«tổng trọng số của mỗi tầng trong mẫu bằng cỡ của tầng đó trong quần thể», không in công thức; câu mới nêu nguyên lý
kèm [34], rồi viết dạng chuẩn hoá về cỡ mẫu wₕ = (Nₕ/N) ÷ (nₕ/n) như phép tính của đề tài.

Kiểm nội dung trích dẫn (A12) trên 20 cặp cần đọc lại: 18 cặp «ủng hộ» (13 theo toàn văn hoặc bản quét, 3 theo tóm
tắt, cộng C012 nâng từ «không đọc được» lên «ủng hộ» theo tóm tắt); 0 «ủng hộ một phần»; 0 «không ủng hộ»; 2 «không đọc
được» (mục 2). Gói G2 đã sinh lại một lần (`run_g2_auto.py --regenerate`); `g2_quality_gate`:
READY_FOR_IRB_SUBMISSION.

**Lượt sau (30/11/2026, theo SAP sửa đổi số 6 — biến cố hiếm):** đề cương nộp ghi đúng MỘT cách tính KTC cho mô hình
có hiệu chỉnh Firth như SAP §5: mục 2.5.1 (dòng 395) bỏ «khoảng tin cậy tính theo hợp lý có phạt», thay bằng «khoảng
tin cậy 95% tính bằng bootstrap theo cụm bàn khám (mục 2.6.6)»; mục 2.6.5 bảng sai số (dòng 596) thêm «bootstrap theo
cụm cho mô hình có hiệu chỉnh Firth»; mục 2.6.6 (dòng 627) thêm cách làm (lấy mẫu lại cả bàn khám 1.000 lần, phân vị
2,5% và 97,5%, quá 5% lần lặp hỏng thì chỉ báo tỷ lệ, dưới 15 bàn khám chỉ là thăm dò) và trích Field & Welsh 2007
[25] (doi:10.1111/j.1467-9868.2007.00593.x). Mục mới chèn đúng thứ tự ABC nên các số từ [25] cũ dời +1 (Heinze [27],
Hu & Bentler [28], Lumley [34], Rubin [44]…); máy đã đối chiếu từng trích dẫn trỏ về đúng tài liệu cũ. Kiểm rút bài:
59/59 định danh «ok» (Retraction Watch nền 07/11/2026 → PubMed/Europe PMC → Crossref). Word xuất lại.

## 1. Lỗi gốc ở G1 — câu «cấu phần bắt buộc» không có nguồn đỡ

**Phát hiện.** Quyết định 56/QĐ-BYT ngày 08/01/2024 [2] đặt chỉ tiêu 100% cơ sở khám bệnh, chữa bệnh **công lập** đo
lường hằng năm (mục I.1.c), còn với y tế **các bộ, ngành** thì chỉ **khuyến khích** triển khai (mục IV.2.b). Bệnh viện
Quân y 175 thuộc Bộ Quốc phòng. Không văn bản nào được dẫn nói đo hài lòng là «cấu phần bắt buộc trong khung quản lý
chất lượng bệnh viện».

**Nguồn của lỗi.** Câu có từ bản đề cương gốc của chủ nhiệm (`De-cuong_Hai-long-C1a_BVQY175.md`, mục 1, dòng 74), rồi
được chép vào `gate_params.G1.background_problem` khi xác nhận G1, và từ đó lan sang:

| Tệp | Vị trí | Cách sửa |
|---|---|---|
| `study_meta.json` | `gate_params.G1.background_problem` | **Chủ nhiệm ghi** (câu thay thế dưới đây) |
| `G1_A2_PROTOCOL_DESIGN_…md` | dòng 25 | Sinh lại bằng `run_g1_auto.py`, không sửa tay |
| `STUDY_SPEC_…json` | `rationale.problem` | Sinh lại theo G1 |
| `DE_CUONG_THONG_NHAT_…md` | dòng 112 | Máy sửa sau khi G1 khoá lại |
| `Bai-bao-giao-thuc_Hai-long-C1a_BVQY175.md` | dòng 41 | Máy sửa sau khi G1 khoá lại |
| `De-cuong_Hai-long-C1a_BVQY175.md` | mục 1, dòng 74 | Bản gốc của chủ nhiệm — giữ nguyên làm hồ sơ; ghi chú đã thay |

Gói G2 đã sinh (A3, bản đăng ký) và đề cương nộp Hội đồng **không** chứa câu này — đề cương nộp đã dùng câu đúng QĐ 56
(dòng 197).

**Câu thay thế cho `gate_params.G1.background_problem`** — chỉ đổi câu đầu, giữ nguyên phần sau:

- Hiện tại: «Theo đề cương §1: hài lòng người bệnh là chỉ số cốt lõi của chất lượng khám chữa bệnh và là cấu phần bắt
  buộc trong khung quản lý chất lượng bệnh viện tại Việt Nam.»
- Thay bằng: «Theo đề cương §1: hài lòng người bệnh là một trong những chỉ số cốt lõi đánh giá chất lượng khám chữa
  bệnh; Bộ Y tế ban hành phương pháp đo lường thống nhất giai đoạn 2024–2030, đặt chỉ tiêu 100% cơ sở khám bệnh, chữa
  bệnh công lập đo lường hằng năm và khuyến khích y tế các bộ, ngành triển khai (Quyết định 56/QĐ-BYT); Bệnh viện Quân
  y 175 trực thuộc Bộ Quốc phòng nên thuộc nhóm được khuyến khích.»

**Thứ tự sau khi chủ nhiệm ghi trường trên:**
1. `python tools/run_g1_auto.py --study hai-long-benh-nhan-C1a-BVQY175 --dung-lai-ho-tro` (dựng lại hồ sơ G1 từ dữ liệu
   đã lưu, không tra mạng).
2. Kiểm `python tools/g1_quality_gate.py --study hai-long-benh-nhan-C1a-BVQY175`.
3. Chủ nhiệm xác nhận lại G1 ⇒ G1 khoá lại.
4. Máy sửa `DE_CUONG_THONG_NHAT` và `Bai-bao-giao-thuc` theo câu mới; kiểm lại `nhat_quan_xuyen_cong`,
   `g2_quality_gate` (đề cương nộp Hội đồng đã đúng nên gói G2 không đổi nội dung).
5. Mới trình ký G2 (vai Hội đồng Đạo đức).

## 2. Hai cặp A12 chưa đọc được — cần toàn văn qua quyền thư viện

| Cặp | Tài liệu | Vì sao chưa đọc được |
|---|---|---|
| C096 [18] | Browne MW, Cudeck R. Alternative ways of assessing model fit. Sociol Methods Res. 1992;21(2):230–58. doi:10.1177/0049124192021002005 | Tóm tắt không nêu ngưỡng RMSEA 0,08; toàn văn đóng |
| C113 [44] | Rubin DB. Multiple imputation for nonresponse in surveys. New York: Wiley; 1987. doi:10.1002/9780470316696 | Sách, không có toàn văn mở |

Đặt PDF tại `toan_van_tltk/DOI-<doi>.pdf` (sách Rubin: chương quy tắc gộp), rồi máy chạy lại A12 cho hai cặp này. Đề
cương hiện ghi: «RMSEA ≤ 0,08 [18] và CFI, TLI ≥ 0,90 (ngưỡng quy ước thực hành, không do một nghiên cứu mô phỏng
xác lập)» (dòng 470) và «gộp theo quy tắc Rubin [44]» (dòng 631) — [44] chỉ dẫn cho quy tắc gộp.

## 3. Việc của G4 khi mở lại (sau khi G2 ký)

- **SAP ghi đúng nguồn ba điểm** như đề cương đã sửa: ngưỡng lệch 20% của tỷ lệ mẫu theo tầng (dùng trọng số hậu
  phân tầng) là do đề tài đặt trước (dòng 623); CFI/TLI ≥ 0,90 là quy ước thực hành (dòng 470); Rubin [44] chỉ cho
  quy tắc gộp (dòng 631).
- **Biến cố hiếm — ĐÃ CHỌN (30/11/2026, sửa đổi số 6):** SAP `G4_A5_SAP_FINAL_…md` dòng 107 ghi hồi quy logistic
  Firth (logistf) với KTC 95% bootstrap theo cụm bàn khám (Field & Welsh 2007; mô phỏng theo thiết kế đề tài
  `G4_MO_PHONG_FIRTH_CUM_20261130_…md`: độ phủ 0,927–0,950), dưới 15 bàn khám chỉ là thăm dò; §9 dòng 136 (kịch bản nhị
  phân) ghi cùng cách. Bộ đọc hợp đồng SAP nhận `firth_bootstrap_cum`; cổng G4-AUTO-04 nay chặn SAP chưa ký còn dòng
  Firth ghi KTC hợp lý có phạt, nhất quán xuyên cổng DC-06 bắt đề cương nộp lệch SAP. Thống kê viên ký sửa đổi SAP ⇒
  khoá G4.
- **Đặc tả G6** (`G6_DAC_TA_SAP.json`, 44 phân tích, CHUA_DUYET) đang lệch SAP (`nhat_quan_xuyen_cong`: 1 🟠). Soạn lại
  đặc tả SAU khi SAP khoá, rồi thống kê viên duyệt — không soạn trước.

## 4. Biến phái sinh (G3)

`tools/bien_phai_sinh.py kiem --study hai-long-benh-nhan-C1a-BVQY175`: DA_DUYET 11 · HET_HIEU_LUC 1 · NGOAI_TANG 1.
- `PhieuHopLe` — **HET_HIEU_LUC**: định nghĩa đã đổi sau lần duyệt (dấu hiện tại `1034d6d3d6f3`). PI hoặc thống kê viên
  duyệt lại: `python tools/bien_phai_sinh.py duyet …` (chạy khô mặc định).
- `tang` — **NGOAI_TANG** là đúng thiết kế: công thức `@g6_trong_so_survey`, trọng số do script G6 tính theo SAP §4
  (đề cương 4.10); không phải lỗi cần duyệt lại.

## 5. Thứ tự ký

G1 sửa và khoá lại (mục 1) → G2 ký (Hội đồng Đạo đức; G2-HUMAN-01, G2-HUMAN-02) → G3 duyệt lại `PhieuHopLe` (mục 4)
→ G4 khoá SAP (mục 3) → đặc tả G6. Không ký G2 khi G1 còn câu chưa có nguồn đỡ.

Máy chạy trên cây chính ngay sau khi PR được gộp (có sổ cái, không ký gì): `python tools/hop_dong_sap.py ghi --study
hai-long-benh-nhan-C1a-BVQY175` (lập lại hợp đồng SAP — hết lệch `chon_mau_co_mau`, `hop_dong_sap`) ·
`python tools/kiem_noi_dung_trich_dan.py chuyen-so --study hai-long-benh-nhan-C1a-BVQY175 --ban-cu <đề cương trước
khi đánh số lại> --ghi` (đo trên bản chép sổ: chuyển đúng 27 phán quyết, phủ trở lại 50 cặp như trước) · đọc cặp mới
[25] Field & Welsh (A12) · sinh lại `SO_DINH_DANH_TLTK`. Đo nhất quán trên bản chép tạm sau khi lập lại hợp đồng: 27
trục khớp, 0 lệch cứng, còn 2 lệch mềm (bản ghi rút bài [25] — đã ghi ở lượt này; đặc tả G6 — soạn lại sau khi G4 khoá).

## 6. Chủ nhiệm trả lời

- «Đồng ý câu thay thế» (kèm phần sửa nếu có) ⇒ chủ nhiệm ghi `gate_params.G1.background_problem`, máy chạy lại G1 →
  kiểm → báo khi khoá, rồi sửa hai tài liệu phái sinh ở mục 1.
- Toàn văn [18]/[44] khi có ⇒ máy chạy lại A12 cho C096, C113.

Nguồn đã đối chiếu trong lượt này (Cần bác sĩ kiểm chứng):
- [2] Bộ Y tế. Quyết định 56/QĐ-BYT ngày 08/01/2024 (bản quét, đối chiếu bằng mắt mục I.1.c và IV.2.b).
- [29] PMID 32584904, doi:10.1371/journal.pone.0235333 · [53] PMID 23883565, doi:10.3402/meo.v18i0.21747 ·
  [48] PMID 17161752 · [50] PMID 34445940, doi:10.1080/00185868.2021.1969871 · [28] doi:10.1080/10705519909540118 ·
  [17] doi:10.1037/0033-2909.88.3.588 · [34] doi:10.18637/jss.v009.i08 (số theo danh mục sau khi chèn [25]).
- [25] Field CA, Welsh AH. Bootstrapping clustered data. J R Stat Soc Series B Stat Methodol. 2007;69(3):369-90.
  doi:10.1111/j.1467-9868.2007.00593.x — theo tóm tắt (OpenAlex): bootstrap theo cụm cho ước lượng phương sai nhất
  quán dưới cả mô hình hiệu ứng ngẫu nhiên lẫn mô hình biến đổi; lý thuyết của bài cho mảng một chiều, phần áp cho
  Firth dựa trên mô phỏng của đề tài. [27] Heinze G, Schemper M. Stat Med. 2002;21(16):2409-19. PMID 12210625.

Cần bác sĩ kiểm chứng.
