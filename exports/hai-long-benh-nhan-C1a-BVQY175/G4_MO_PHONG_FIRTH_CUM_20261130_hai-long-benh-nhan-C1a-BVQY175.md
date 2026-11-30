# Mô phỏng — cách tính đến gom cụm khi dùng hồi quy Firth (SAP §5, sửa đổi số 6)

Đề tài: `hai-long-benh-nhan-C1a-BVQY175` · Khâu: G4 (kế hoạch phân tích thống kê) · Ngày chạy: 30/11/2026 · Người làm: Trợ lý tự động (khâu G4),
theo chỉ thị của bác sĩ ngày 30/11/2026 «Với tất cả các công cụ được trang bị hãy thực hiện cách đúng và chuẩn nhất cho
tôi». Tài liệu này là căn cứ kỹ thuật cho lựa chọn ghi ở SAP nháp §2 và §5; thống kê viên xác nhận khi ký sửa đổi SAP.

## 1. Câu hỏi

SAP §5 chọn hồi quy logistic Firth khi biến cố hiếm (EPV < 10). KTC hợp lý phạt hồ sơ của Firth coi mọi người bệnh là
độc lập, còn thiết kế C1a gom người bệnh theo bàn khám (`ma_ban_kham`, khoảng 50 bàn × 20 phiếu). Cần chọn cách tính KTC
95% cho hệ số phơi nhiễm vừa giữ được hiệu chỉnh Firth (biến cố hiếm) vừa tính đến gom cụm, và biết cách đó còn đúng khi số
bàn khám thực tế ít hơn kế hoạch.

## 2. Thiết kế mô phỏng

- **Dữ liệu sinh theo đúng khung C1a:** G bàn khám × m người (n ≈ 1.000); phơi nhiễm `x` = thời gian chờ (đơn vị 15
  phút) có thành phần theo bàn khám (ICC của x ≈ 0,31); 4 hiệp biến liên tục + 15 hiệp biến nhị phân (21 hệ số, gần
  tập hiệu chỉnh bắt buộc của SAP §5); hệ số chặn −2,9 ⇒ biến cố hiếm (EPV quanh 3); hiệu ứng ngẫu nhiên của bàn khám
  trên thang logit với ICC tiềm ẩn ρ ∈ {0; 0,05; 0,10}.
- **Giá trị đúng:** tác động thật của x bằng 0 và x độc lập với hiệu ứng bàn khám của kết cục ⇒ hệ số đúng bằng 0 ở cả
  mức cá thể lẫn mức quần thể, nên độ phủ đo được không lẫn sai khác giữa hai mức diễn giải.
- **Ba cách tính KTC 95% trên CÙNG mỗi bộ dữ liệu:** (1) KTC hợp lý phạt hồ sơ, không hiệu chỉnh cụm (cách SAP nháp ghi
  trước sửa đổi số 6); (2) KTC bootstrap theo cụm — lấy mẫu lại cả bàn khám có hoàn lại, khớp lại Firth, bách phân vị 2,5%–97,5%; (3)
  sai số chuẩn sandwich theo cụm trên hàm điểm đã sửa của Firth, hệ số CR1 và phân vị t(G−1) (cùng quy tắc mô hình chính
  SAP §4). Bộ khớp Firth là `tools/run_stats_analysis.py` (`_firth_toi_uu`, `_firth_ktc_ho_so`) của repo — đúng mã G6 sẽ
  chạy.
- **Số lần lặp:** R = 300 bộ dữ liệu mỗi kịch bản (sai số Monte Carlo của độ phủ 95% ≈ 1,3 điểm phần trăm); B = 1.000
  mẫu bootstrap mỗi bộ; hạt giống mỗi kịch bản ghi trong bảng tái lập (mục 5).

## 3. Kết quả

| Số bàn × người/bàn | ρ | Biến cố trung vị (EPV) | Cách tính KTC | Độ phủ 95% ± SS Monte Carlo | Lỡ dưới / lỡ trên | Độ rộng trung vị (log-OR) | Bộ dữ liệu dùng được |
|---|---|---|---|---|---|---|---|
| 50 × 20 | 0,00 | 59 (3,0) | Hồ sơ phạt, không hiệu chỉnh cụm | **0,953** ± 0,012 | 0,027 / 0,020 | 0,449 | 300/300 |
| 50 × 20 | 0,00 | 59 (3,0) | Bootstrap theo cụm, bách phân vị | **0,947** ± 0,013 | 0,027 / 0,027 | 0,464 | 300/300 |
| 50 × 20 | 0,00 | 59 (3,0) | Sandwich theo cụm CR1 + t(G−1) | **0,937** ± 0,014 | 0,033 / 0,030 | 0,414 | 300/300 |
| | | | *bootstrap: lần lặp không hội tụ trung bình 0,0/1000* | | | | |
| 50 × 20 | 0,05 | 64 (3,2) | Hồ sơ phạt, không hiệu chỉnh cụm | **0,967** ± 0,010 | 0,013 / 0,020 | 0,430 | 300/300 |
| 50 × 20 | 0,05 | 64 (3,2) | Bootstrap theo cụm, bách phân vị | **0,950** ± 0,013 | 0,017 / 0,033 | 0,442 | 300/300 |
| 50 × 20 | 0,05 | 64 (3,2) | Sandwich theo cụm CR1 + t(G−1) | **0,930** ± 0,015 | 0,027 / 0,043 | 0,401 | 300/300 |
| | | | *bootstrap: lần lặp không hội tụ trung bình 0,0/1000* | | | | |
| 50 × 20 | 0,10 | 68 (3,4) | Hồ sơ phạt, không hiệu chỉnh cụm | **0,933** ± 0,014 | 0,023 / 0,043 | 0,420 | 300/300 |
| 50 × 20 | 0,10 | 68 (3,4) | Bootstrap theo cụm, bách phân vị | **0,927** ± 0,015 | 0,030 / 0,043 | 0,442 | 300/300 |
| 50 × 20 | 0,10 | 68 (3,4) | Sandwich theo cụm CR1 + t(G−1) | **0,913** ± 0,016 | 0,037 / 0,050 | 0,406 | 300/300 |
| | | | *bootstrap: lần lặp không hội tụ trung bình 0,0/1000* | | | | |
| 25 × 40 | 0,05 | 64 (3,2) | Hồ sơ phạt, không hiệu chỉnh cụm | **0,933** ± 0,014 | 0,047 / 0,020 | 0,435 | 300/300 |
| 25 × 40 | 0,05 | 64 (3,2) | Bootstrap theo cụm, bách phân vị | **0,933** ± 0,014 | 0,037 / 0,030 | 0,457 | 300/300 |
| 25 × 40 | 0,05 | 64 (3,2) | Sandwich theo cụm CR1 + t(G−1) | **0,937** ± 0,014 | 0,037 / 0,027 | 0,424 | 300/300 |
| | | | *bootstrap: lần lặp không hội tụ trung bình 0,0/1000* | | | | |
| 15 × 67 | 0,05 | 63 (3,1) | Hồ sơ phạt, không hiệu chỉnh cụm | **0,913** ± 0,016 | 0,057 / 0,030 | 0,440 | 300/300 |
| 15 × 67 | 0,05 | 63 (3,1) | Bootstrap theo cụm, bách phân vị | **0,927** ± 0,015 | 0,050 / 0,023 | 0,466 | 300/300 |
| 15 × 67 | 0,05 | 63 (3,1) | Sandwich theo cụm CR1 + t(G−1) | **0,930** ± 0,015 | 0,040 / 0,030 | 0,441 | 300/300 |
| | | | *bootstrap: lần lặp không hội tụ trung bình 0,0/1000* | | | | |

«Lỡ dưới» = cận dưới > 0; «lỡ trên» = cận trên < 0. Độ phủ danh nghĩa 0,950.

## 4. Kết luận cho SAP

1. **Ở thiết kế kế hoạch (50 bàn khám × 20 phiếu), KTC bootstrap theo cụm phủ gần danh nghĩa:** 0,947 / 0,950 / 0,927
   với ρ = 0 / 0,05 / 0,10 — đều trong khoảng 2 sai số Monte Carlo quanh 0,95 — và cao hơn sandwich CR1 + t(G−1)
   (0,937 / 0,930 / 0,913) từ 1 đến 2 điểm phần trăm ở cả ba mức ICC — nhất quán về chiều, nhưng từng khác biệt nhỏ
   hơn ngưỡng phân biệt chắc chắn ở mục 6. Không lần lặp bootstrap nào hỏng ở biến cố hiếm (EPV trung vị 3,0–3,4), nên ngưỡng «hơn 5% lần lặp không hội tụ» không bị chạm trong khung dữ liệu này.
2. **KTC hồ sơ không hiệu chỉnh cụm không được dùng để kết luận:** độ phủ 0,953 / 0,967 / 0,933 ở 50 bàn khám nhưng giảm
   khi gom cụm mạnh hơn (0,933 ở ρ = 0,10) và khi ít bàn khám (0,913 ở 15 bàn khám). Ở khung này hiệu ứng thiết kế cho
   hệ số phơi nhiễm nhỏ (ICC tiềm ẩn ≤ 0,10 trên thang logit, nhỏ hơn nữa trên thang quan sát khi biến cố hiếm, và x độc
   lập với hiệu ứng bàn khám), nên độ phủ tốt của cách này ở đây không bảo đảm cho số liệu thật — SAP giữ nó làm tham chiếu.
3. **Khi ít bàn khám, không cách nào đã đo tốt hơn rõ rệt:** ρ = 0,05, 25 bàn × 40 phiếu: bootstrap 0,933, sandwich
   0,937, hồ sơ 0,933; 15 bàn × 67 phiếu: 0,927 / 0,930 / 0,913. Khác biệt giữa các cách nhỏ hơn sai số Monte Carlo, nên
   đổi phương pháp khi ít bàn khám không có căn cứ; chiều giảm độ phủ khi ít cụm phù hợp y văn về suy luận theo cụm
   (Cameron, Gelbach & Miller 2008). Bài đó đề xuất bootstrap hoang dã theo cụm cho mô hình tuyến tính; hệ chưa cài đặt
   và chưa mô phỏng cách này cho hồi quy Firth nên không đưa vào lựa chọn. Quy tắc chọn: giữ bootstrap theo cụm từ 15 bàn khám trở lên và ghi
   hạn chế về độ phủ (0,927–0,950 đo được); dưới 15 bàn khám — ngoài vùng đã mô phỏng và là ngưỡng §4 đã dùng để chuyển
   mô hình thứ tự sang hệ số chặn ngẫu nhiên — kết quả Firth của kết cục nhị phân chỉ là thăm dò. Công cụ G6 tự gắn nhãn
   «THĂM DÒ» khi số cụm dưới 15 (`run_stats_analysis.SO_CUM_IT_FIRTH`; phân tích bổ sung `firth` dùng `nguong_cum`
   mặc định 15).
4. **Quyết định ghi vào SAP nháp §2 và §5 (sửa đổi số 6, phương án a):** ước lượng điểm Firth trên toàn bộ dữ liệu; KTC
   95% bootstrap theo cụm bàn khám 1.000 lần, hạt giống §10, bách phân vị 2,5%–97,5%; p hai phía 2 × (k + 1) ÷ (B + 1);
   hơn 5% lần lặp không hội tụ thì chỉ báo tỷ lệ và KTC Wilson; KTC hồ sơ chỉ báo kèm; quy tắc ít bàn khám như mục 3.
   Phương án (b) — KTC hồ sơ không hiệu chỉnh cụm kèm hiệu ứng thiết kế — không chọn vì bỏ qua gom cụm mà SAP bắt buộc ở
   mọi mô hình và độ phủ của nó giảm khi gom cụm mạnh hơn (mục 2). Thống kê viên xác nhận khi ký sửa đổi SAP.

## 5. Tái lập

- Kịch bản: `mo_phong_firth_cum_20261130/mo_phong_firth_cum.py` (SHA-256 `dd54e33186280d5ea6a0e6d18ced41b0d6c50beaac1abd71b3f476456581af06`); bộ
  khớp Firth lấy từ `tools/run_stats_analysis.py` của repo ở commit `586a01a8`.
- Lệnh (chạy từ thư mục chứa kịch bản; đối số cuối là thư mục `tools/` của repo):
  `python -B mo_phong_firth_cum.py <G> <m> <ρ> 300 1000 <hạt giống> mp_<G>_<ρ>.json <repo>/tools` với (G, m, ρ, hạt
  giống) = (50, 20, 0, 11) · (50, 20, 0,05, 12) · (50, 20, 0,10, 13) · (25, 40, 0,05, 15) · (15, 67, 0,05, 14).
- Kết quả thô: `mo_phong_firth_cum_20261130/mp_50_0.json` (SHA-256 `c7cddf16b79b2a2c…`) · `mo_phong_firth_cum_20261130/mp_50_0.05.json` (SHA-256 `5a95a85013d23231…`) · `mo_phong_firth_cum_20261130/mp_50_0.10.json` (SHA-256 `00ce1d59196b844f…`) · `mo_phong_firth_cum_20261130/mp_25_0.05.json` (SHA-256 `e12464ebd6053be3…`) · `mo_phong_firth_cum_20261130/mp_15_0.05.json` (SHA-256 `f5a2fdf477cfd906…`).

## 6. Giới hạn

- Chỉ đo dưới giả thuyết không (hệ số đúng = 0) — đủ cho câu hỏi «KTC có phủ đúng và p có giữ mức α không»; không đo
  độ chệch của ước lượng điểm khi có tác động thật.
- Một khung sinh dữ liệu theo thiết kế C1a; số liệu thật có thể khác (phân bố thời gian chờ, cỡ bàn khám không đều).
- R = 300 ⇒ khác biệt độ phủ dưới khoảng 2,5 điểm phần trăm giữa hai cách không phân biệt được chắc chắn.
- Hiệu ứng thiết kế cho hệ số phơi nhiễm ở khung này nhỏ (ICC tiềm ẩn của kết cục ≤ 0,10; x độc lập với hiệu ứng bàn
  khám); theo lý thuyết hiệu ứng thiết kế, khi nó lớn hơn thì cách không hiệu chỉnh cụm phủ thấp hơn nữa — chưa đo ở đây.
- Không đo dưới 15 bàn khám — vì vậy quy tắc ít bàn khám coi kết quả Firth dưới ngưỡng này là thăm dò.

## 7. Nguồn

- Field CA, Welsh AH. Bootstrapping clustered data. J R Stat Soc Series B Stat Methodol. 2007;69(3):369–390.
  doi:10.1111/j.1467-9868.2007.00593.x (đối chiếu Crossref).
- Cameron AC, Gelbach JB, Miller DL. Bootstrap-based improvements for inference with clustered errors. Rev Econ Stat.
  2008;90(3):414–427. doi:10.1162/rest.90.3.414 (đối chiếu Crossref).
- Heinze G, Schemper M. A solution to the problem of separation in logistic regression. Stat Med. 2002;21(16):2409–19.
  PMID 12210625, doi:10.1002/sim.1047 (theo PubMed).

Cần bác sĩ kiểm chứng.
