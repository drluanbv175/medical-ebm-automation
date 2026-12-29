# Chạy trọn SAP G6 bằng một lệnh (F3)

Bác sĩ chọn ngày 14/11/2026: «F3 Chạy trọn SAP một lệnh». Công cụ: `tools/chay_sap_g6.py`.

## Vì sao cần

SAP thật cam kết nhiều phân tích. Ví dụ:

- **C1a:** tỷ lệ cho mục tiêu 1, mô hình thứ tự chính, logistic nhị phân, phân tích loại phiếu có hỗ trợ ghi…
- **BTM:** tỷ lệ kết cục chính, 3 kết cục phụ, nhóm con, Poisson PR, 9 phân tích độ nhạy.

Trước bản vá có bốn chỗ hở:

1. `run_stats_analysis.py` mỗi lần chỉ chạy một đặc tả, và người dùng phải gõ tay từng bộ tham số.
2. Không lọc được quần thể phân tích.
3. Kết quả kiểm chéo ghi đè nhau vì tên tệp cố định `G6_kiem_cheo.json`.
4. Cầu nối từ chối khi phơi nhiễm là biến liên tục.

## Cách dùng

1. **Soạn đặc tả** `exports/<mã>/G6_DAC_TA_SAP.json` từ SAP đã khoá. Agent soạn, thống kê viên/PI duyệt.
   ```json
   {
     "nguon_sap": "G4_A5_SAP_FINAL_<mã>.md",
     "sha256_sap": "<SHA-256 của SAP lúc soạn>",
     "phan_tich": [
       {"id": "MT2_chinh", "vai": "chinh", "sap_muc": "§4", "mo_ta": "…",
        "tham_so": {"outcome": "g1", "group": "thoigian_cho", "covariates": ["Tuoi", "khunggio_kham"],
                    "hiep_bien_phan_loai": ["khunggio_kham"], "outcome_type": "ordinal",
                    "don_vi_phoi_nhiem": 15, "cot_cum": "ma_ban_kham", "loc": "PhieuHopLe == 1"}},
       {"id": "DN_spline", "vai": "do_nhay", "sap_muc": "§9", "mo_ta": "…", "chua_tu_dong": "spline RCS chưa có công cụ"}
     ],
     "nguoi_duyet": ""
   }
   ```
   - **`vai`** nhận một trong: `chinh` (đúng một mục, chạy với gate `G6`), `phu`, `nhom_con`, `do_nhay`, `mo_ta`. Các mục khác `chinh` chạy với gate `G6_<id>`, nên tệp kết quả riêng, không ghi đè nhau.
   - **`tham_so`** gồm: `outcome`, `group`, `covariates`, `hiep_bien_phan_loai`, `outcome_type` (`binary` · `continuous` · `ordinal` · `poisson_pr`), `don_vi_phoi_nhiem`, `cot_cum`, `ty_le`, `nguong_ty_le`, `vars`, `time`, `event`, `n_imputations`, `loc`, `kc_hieu_so`, `bien_co_hiem`, `bo_ghep`, `bien_ghep`.
   - **`kc_hieu_so`** (23/11/2026) là phương pháp KTC 95% của hiệu số nguy cơ ở kết cục chính nhị phân, ĐÚNG như SAP §4 khai: `newcombe` (Newcombe hybrid score, PMID 9595617) hoặc `wald`. SAP §4 khai một phương pháp thì phân tích chính và mọi phân tích cùng kết cục chính phải khai đúng phương pháp đó, nếu không lệnh `kiem` báo lỗi. SAP khai phương pháp G6 chưa tính (Miettinen–Nurminen, Agresti–Caffo, Newcombe có hiệu chỉnh liên tục…) thì `kiem` chặn, không tự lùi về Wald. Tóm tắt G6 ghi `risk_diff_ci_method`; SPSS (PROPORTIONS) và R (DescTools) tính lại cùng phương pháp; cổng G6-AUTO-09 (phần lượt chạy) đối chiếu SAP §4 với lượt chạy thật.
   - **`n_imputations = 0`** (23/11/2026) là phân tích CA ĐẦY ĐỦ (độ nhạy «complete case» của SAP §9): engine không gán đa trị, khối gán đa trị ghi `ca_day_du: true`, ước lượng là mô hình ca đầy đủ ở Bảng 4. Giá trị âm là lỗi.
   - **`bo_ghep`** (23/11/2026) là cột MÃ BỘ GHÉP của bệnh–chứng ghép cặp cá thể (vai trò `bo_ghep` của ma trận mục tiêu–biến). Engine chạy hồi quy logistic CÓ ĐIỀU KIỆN theo bộ ghép (statsmodels ConditionalLogit, hợp lý có điều kiện chính xác): OR hiệu chỉnh và OR thô có điều kiện trên cùng tập ca, KTC Wald. Biến hằng trong mọi bộ ghép (biến dùng để ghép) không ước lượng được — engine báo lỗi có tên biến, đặc tả bỏ biến đó khỏi `covariates`. R tính lại bằng `survival::clogit(method = "exact")`; SPSS bằng COXREG phân tầng theo bộ ghép (thời gian giả 2 − ca), trùng hợp lý có điều kiện chính xác khi mỗi bộ có đúng một ca. SAP §4 khoá họ có điều kiện thì phân tích chính và mọi phân tích cùng kết cục chính phải khai `bo_ghep` (`kiem` báo lỗi nếu thiếu); khai `bo_ghep` mà SAP không khoá họ đó cũng là lỗi.
  - **`bien_ghep`** (23/11/2026 chiều) là các biến DÙNG ĐỂ GHÉP (vai trò `bien_ghep` của ma trận mục tiêu–biến, vd giới, tuổi). Khai `bo_ghep` thì phải khai `bien_ghep`. Khi dữ liệu ghép cặp có giá trị thiếu, engine gán đa trị giữ cấu trúc ghép: mô hình gán gồm tình trạng ca/chứng, phơi nhiễm, hiệp biến và các biến ghép (Seaman & Keogh 2015, PMID 26237003); trong từng bộ gán là hồi quy logistic có điều kiện theo bộ ghép; gộp luật Rubin (khối `logistic_dk_mi`, Bảng 5). R tính lại bằng mice + survival::clogit + luật Rubin, đối chiếu theo sai số Monte Carlo.
  - **`bien_co_hiem`** (23/11/2026) là phương pháp biến cố hiếm SAP §5 khai, chạy khi rào EPV chặn hồi quy logistic (số biến cố dưới 10 lần số tham số). `mo_ta_chinh_xac` cho số biến cố từng nhóm, KTC 95% chính xác Clopper–Pearson và p chính xác Fisher, ghi vào khối `bien_co_hiem` của tóm tắt và Bảng 4b. SPSS (PROPORTIONS Clopper–Pearson theo nhóm, Fisher của CROSSTABS) và R (binom.test, fisher.test) tính lại cùng phương pháp. SAP §5 khai một phương pháp thì mọi phân tích có kết cục phải khai đúng phương pháp đó (`kiem` báo lỗi nếu thiếu). `firth` (từ 23/11/2026 chiều) chạy hồi quy logistic Firth trên cùng ma trận thiết kế của mô hình đa biến: hợp lý phạt Jeffreys (Firth 1993; Heinze & Schemper 2002, PMID 12210625), KTC 95% hợp lý phạt hồ sơ, p kiểm định tỷ số hợp lý phạt; R tính lại bằng `logistf(pl = TRUE)`; SPSS không có Firth nên đối chiếu SPSS ghi «không đối chiếu được bằng SPSS — đối chiếu bằng R (logistf)», không chấm khớp. Firth không có sai số chuẩn theo cụm: phân tích có `cot_cum` mà SAP khai Firth thì `kiem` báo lỗi. `firth_dk` (23/11/2026 chiều) là bản CÓ ĐIỀU KIỆN cho bệnh–chứng ghép cặp cá thể: hồi quy logistic có điều kiện có phạt Firth theo bộ ghép (Heinze & Puhr 2010, PMID 20213709), KTC hợp lý phạt hồ sơ, p tỷ số hợp lý phạt; R tính lại trên survival::clogit (hợp lý có điều kiện và thông tin tại β, cực đại bằng optim); SPSS ghi không đối chiếu được. Thiết kế ghép cặp cá thể chỉ được khai `firth_dk` (khuôn SAP G4 chỉ đưa lựa chọn này; G4-AUTO-04 và `kiem` chặn phương pháp không điều kiện); `firth_dk` cần `bo_ghep`. Khuôn SAP G4 có sẵn dòng này cho thiết kế có hồi quy nhị phân; G4-AUTO-04 không cho khoá SAP chưa ký khi dòng còn trống.
   - **Bệnh–chứng:** họ mô hình theo KIỂU GHÉP G1 đã chốt (`gate_params.G1.matching_type`). Ghép theo tần suất hoặc không ghép thì dùng logistic không điều kiện, đưa các biến ghép vào `covariates`. Ghép cặp cá thể thì SAP khai logistic có điều kiện theo bộ ghép; engine G6 chưa có đường cho mô hình này nên G6-AUTO-09 chặn, không tự lùi về logistic không điều kiện.
   - **`trung_thoi_diem`**, **`cox_nhieu_nhanh`**, **`cach_gop`** (23/12/2026) là cách tính SAP định trước. `trung_thoi_diem`: `efron` (mặc định) hoặc `breslow`. `cox_nhieu_nhanh: "chung"`: biến nhóm từ ba mức vào một mô hình Cox, báo tỷ số nguy cơ từng cặp. `cach_gop` (chỉ phân tích gộp): `nghich_dao` (mặc định, phương sai giữa các nghiên cứu theo DerSimonian–Laird), `mantel_haenszel` như RevMan, và từ 24/12/2026 `reml` (REML), `reml_hk` (REML, khoảng tin cậy Hartung–Knapp), `dl_hk` (DerSimonian–Laird, khoảng tin cậy Hartung–Knapp). Bản Hartung–Knapp luôn ghi kèm khoảng không hiệu chỉnh (`ci_95_thuong`); khi nó hẹp hơn khoảng đó thì bảng và bản thảo nói ra (`hk_hep_hon`). SAP nêu «REML hoặc DerSimonian–Laird» cho phân tích chính là chưa định trước, `kiem` báo lỗi. Paule–Mandel và Sidik–Jonkman chưa có. SAP §4 phải khai cách đó thì đặc tả mới được khai, và ngược lại; `kiem` báo LỖI khi lệch một trong hai chiều.
   - **`kieu_nhom`**, **`hiep_bien_so`** (23/12/2026) nói biến mã số nhiều mức là phân loại hay là số. Biến nhóm từ ba mức phải khai một trong ba: `kieu_nhom: "phan_loai"` (biến giả, tham chiếu là mã nhỏ nhất, báo từng cặp so với tham chiếu kèm một kiểm định chung), `don_vi_phoi_nhiem` (phơi nhiễm liên tục), hoặc `kieu_nhom: "xu_huong"` (SAP viết xu hướng tuyến tính theo mã); Cox chung mọi nhóm vẫn khai bằng `cox_nhieu_nhanh`. Hiệp biến mã nguyên có 3–10 mức nằm ở `hiep_bien_phan_loai` hoặc `hiep_bien_so`; `kiem` tự nhận dạng số khi từ điển biến hoặc SAP đã ghi rõ. Thiếu khai là LỖI ở `kiem`, `run_stats_analysis.py` dừng trước khi có số, và cổng G6 chặn tóm tắt sinh trước luật này. Kiểm định chung: Wald (χ² hoặc F theo cụm), tỷ số hợp lý phạt với Firth, D1 của Li, Raghunathan và Rubin (1991) khi gán đa trị. Tóm tắt ghi khối `nhom_phan_loai`; R tính lại từng cặp và kiểm định chung (riêng gán đa trị chỉ so từng cặp vì sai số Monte Carlo), SPSS tính lại từng cặp.
   - **Đầu vào của mô hình** (23/12/2026, luật ở `tools/dau_vao_mo_hinh.py`): kết cục nhị phân và biến cố chỉ nhận 0/1 hoặc True/False (1 = có biến cố); mã khác thì khai biến phái sinh 0/1 ở `_bien-phai-sinh.csv`. Biến cố sống còn có cả mã 2 thường là nguy cơ cạnh tranh, khai `loai_dac_thu: "canh_tranh"`. Ma trận dự báo phải đủ hạng: hai biến là tổ hợp tuyến tính của nhau, hoặc một cột chỉ có một giá trị, thì bộ máy dừng và nêu tên các biến đó. Hiệp biến không có trong từ điển biến là LỖI ở `kiem` (đề tài chưa có từ điển thì `kiem` không kết luận), không có trong dữ liệu thì `run_stats_analysis.py` dừng. Chỉ `quy_tac_epv`, `bien_thua` và biến hằng sau `loc` được bỏ hiệp biến khỏi mô hình. Trị số p dưới 0,001 in là «< 0,001»; JSON giữ số.
   - **`loc`** là quần thể phân tích, viết bằng ngôn ngữ công thức (`docs/BIEN-PHAI-SINH.md`). Chỉ giữ ca có giá trị = 1; SPSS và R lọc y hệt.
   - **`chua_tu_dong`** dành cho phân tích SAP cam kết mà hệ chưa có công cụ. Chỉ mục kết quả liệt kê các mục này là «chờ thống kê viên làm tay», không bỏ đi.
2. **Kiểm đặc tả**: `python3 tools/chay_sap_g6.py kiem --study <mã>`. Lệnh in dấu đặc tả và trạng thái duyệt, đồng thời kiểm SAP có còn khớp `sha256_sap` không.
3. **Duyệt**: thống kê viên/PI ghi `nguoi_duyet` theo dạng `<VAI>:<tham chiếu>:<YYYY-MM-DD>:<dấu>`.
   - Agent không ghi trường này.
   - Sửa đặc tả hoặc sửa SAP thì lần duyệt hết hiệu lực.
4. **Chạy**: `python3 tools/chay_sap_g6.py chay --study <mã> [--kiem-cheo] [--chi id1,id2]`.
   - Chỉ chạy trên dữ liệu ĐÃ KHOÁ (G5), kiểm bằng đúng hàm của cổng.
   - Không bao giờ dùng cờ ghi đè cổng.
   - Kết quả ghi vào `G6_SAP_ket_qua.json` / `.md`, nhật ký từng phân tích ở `G6_SAP_nhat_ky/`.
   - `G6_SAP_ket_qua.md` là trang mở đầu tiên: mỗi phân tích một dòng có ước lượng, khoảng tin cậy và p, kể cả phân tích bổ sung (26/12/2026). Phân tích phụ hoặc nhóm nhỏ có p mà ngoài họ hiệu chỉnh SAP §8 mang nhãn *thăm dò*, kể cả yếu tố nhiều mức báo nhiều p; p của chẩn đoán mô hình không tính. Ô quá dài được cắt ở ranh giới một ý và nói rõ còn nữa.
   - Ô mở đầu bằng tỷ số, hệ số hay hiệu số thì đứng tên biến mà con số nói tới (`x`: PR hiệu chỉnh …); nhãn từ điển ở dòng *Biến* dưới bảng. Đề tài khảo sát nhiều yếu tố lấy yếu tố đầu làm `group`, thiếu tên thì người đọc tưởng đó là hiệu ứng chính. Tỷ lệ, chỉ số đo lường và câu tóm không mang tên biến.
   - Chỉ mục và trang kết quả là bản làm việc nội bộ: số đếm nhỏ chưa che. Số gửi ra ngoài lấy từ bản thảo G7.
   - Bảng đầy đủ của phân tích bổ sung nằm ở `<gate>_ket_qua.md`, dựng bằng cùng hàm với bản thảo G7; số nguyên văn ở cuối trang và ở `<gate>_analysis_summary.json`. Loại phân tích bổ sung mới phải có mặt ở `phan_tich_sap_bo_sung.TOM_CHI_MUC` và `run_g7_auto.KHOI_BO_SUNG_G7` (test khoá).
5. **Xem lại**: `python3 tools/chay_sap_g6.py ket-qua --study <mã>`.

## Quy tắc định trước của SAP — khoá đặc tả (23/12/2026)

SAP tốt định trước **khi nào** một mô hình được chạy, biến nào phải rời mô hình và bao nhiêu người thì mới báo tỷ lệ. Các khoá dưới đây để máy làm đúng câu đã định, không ai phải quyết lúc nhìn thấy kết quả. Mọi khoá chỉ **đếm người và ô thiếu**, không nhìn mối liên quan.

| Khoá | SAP phải viết gì trước | Máy làm gì |
|---|---|---|
| `quy_tac_epv.nguong` + `buoc` | ngưỡng EPV và thứ tự giảm tham số | mỗi bước `thay` (biến gộp mức) hoặc `bo`; dừng ngay khi EPV đạt ngưỡng |
| `quy_tac_epv.san_it_hon` | số người tối thiểu ở nhóm kết cục ít người hơn | dưới sàn ⇒ `KHONG_CHAY_THEO_SAP`: không khớp mô hình nào, kể cả ước lượng thô. Phân tích ca đủ dữ liệu (không khai `n_imputations`, `poisson_chia_nhom`) đếm lại trên người đủ mọi biến của mô hình đã chọn. Ở tập người hẹp hơn quần thể chọn mô hình, biến có mức không ai ở một nhóm kết cục thì gộp hoặc bỏ CHỈ trong phân tích đó (`dieu_kien.tap_hep`) |
| `quy_tac_epv.thieu_toi_da` | tỷ lệ thiếu tối đa của một biến trong mô hình chính | biến thiếu quá mức rời mô hình và rời cả mô hình gán |
| `quy_tac_epv.them_lai_bien_thieu` | độ nhạy «đưa biến thiếu nhiều trở lại» | thêm đúng các biến vừa rời; không có biến nào ⇒ `KHONG_CHAY_THEO_SAP` |
| `quy_tac_epv.muc_it_nguoi` + `xet_muc` | mức quá ít người hoặc ô bằng 0 thì xử lý ra sao | dùng dạng gộp mức ở `thay`; dạng gộp vẫn vướng thì bỏ biến |
| `quy_tac_epv.chon_tren` | mô hình chọn một lần trên tập người nào | các độ nhạy đổi tập người vẫn dùng cùng mô hình; riêng sàn số người xét trên tập của từng phân tích |
| `quy_tac_epv.bo_sau_chon` | độ nhạy «bỏ biến X» | bỏ X **sau** khi chọn mô hình, nên phần còn lại không đổi |
| `quy_tac_epv.giu_trong_mo_hinh_gan` | biến rời mô hình phân tích có ở lại mô hình gán không | `true` ⇒ biến rời ở bước EPV hoặc `bo_sau_chon` thành biến phụ trợ |
| `quy_tac_cum.kieu = "luon_theo_cum"` | sai số chuẩn theo cụm bất kể số cụm | dùng cho `poisson_pr`; dưới 2 cụm thì không báo KTC |
| `quy_tac_cum.thieu_ma`, `g_toi_thieu_dien_giai`, `ty_le_lon_nhat`, `bien_gan_cum` | người thiếu mã cụm; khi nào KTC phải diễn giải dè dặt; biến gắn với cụm | mỗi người thiếu mã là một cụm riêng; in cảnh báo kèm kết quả |
| `cau_hinh.tham_chieu` `{biến: mã}` (`don_bien` và sáu loại mô hình R) | nhóm tham chiếu của biến phân loại | đưa đúng nhóm đó làm tham chiếu, tên các mức khác giữ mã gốc; mã không có người ⇒ dừng. Biến mã 1 = Có, 2 = Không **phải** khai: không khai thì tỷ số là «Không» so với «Có» và `kiem` báo lỗi |
| `cau_hinh.quy_tac_cum = {"thieu_ma": "cum_rieng"}` (cùng các loại trên) | người thiếu mã cụm có được giữ không | mỗi người là một cụm riêng, không đếm vào ngưỡng ít cụm; không khai ⇒ mô hình loại họ và ghi số người bị loại |
| `thu_tu` với `bien_the = "trong_cum"` | độ nhạy tách phơi nhiễm thành phần trong cụm (người của cùng bác sĩ, cùng phòng khám) và phần giữa các cụm | trừ trung bình cụm tính trên đúng người vào mô hình; báo tỷ số của từng phần và phép so hai phần. Chỉ gồm người có mã cụm nên không khai `quy_tac_cum`; số người thiếu mã được ghi lại. Phơi nhiễm không thay đổi bên trong cụm nào ⇒ dừng |
| `cau_hinh.gop_muc_thua` `{biến: {"toi_thieu": N, "dich": {mã: mã nhận}}}` (`don_bien` từ 26/12/2026, và `thu_tu`) | mức dưới N người gộp vào mức nào; `"*"` = mọi mức khác | đếm trên phân bố của chính yếu tố, gộp theo chuỗi từ mức ngoài cùng (1 → 2 → 3); nhóm tham chiếu bị gộp thì mức nhận làm tham chiếu; mức còn thưa mà không có mức nhận thì ghi rõ. SAP §3 định ngưỡng cho bảng đơn biến mà đặc tả không khai, hoặc khai khác ⇒ `kiem` báo lỗi |
| `xu_ly_gia_dinh = ["or_tung_nguong"]` + `so_lap_nguong` (26/12/2026) | kết cục thứ tự: giữ kiểm định của tỷ số chênh chung bất kể Brant, luôn trình bày kèm tỷ số chênh theo từng ngưỡng và số lần lặp bootstrap | thả ràng buộc của riêng phơi nhiễm ở mọi ngưỡng, khoảng tin cậy lấy lại cả cụm; quá 5% lần lặp hỏng ⇒ không báo. SAP viết luật này mà phân tích chính không khai, sai số lần lặp, hoặc SAP có cả luật «Brant bác bỏ thì đổi mô hình» ⇒ `kiem` báo lỗi |
| `cau_hinh.cum`, `so_lap`, `hat_giong` của `tuong_quan` (26/12/2026) | khoảng tin cậy của hệ số tương quan tính theo cụm | bootstrap lấy lại cả cụm (từ 200 lần lặp), không báo p; SAP viết «theo cụm» mà không khai ⇒ `kiem` báo lỗi |
| `loai_bo_sung = "chan_doan_logistic"` (26/12/2026) | «Box–Tidwell» hoặc hiệu chuẩn của mô hình logistic hai mức | p của thành phần X·ln X từng biến liên tục và bảng, hình hiệu chuẩn trên chính mẫu phân tích; chỉ báo cáo. Khai `nguong_epv` ⇒ dưới ngưỡng thì `KHONG_CHAY_THEO_SAP`. SAP nêu Box–Tidwell mà không phân tích nào làm ⇒ `kiem` báo lỗi |
| `n_imputations_theo_thieu` | số bộ gán tăng theo tỷ lệ người thiếu dữ liệu | m = giá trị lớn hơn giữa `n_imputations` và phần trăm người thiếu, tính trên tập người của từng phân tích |
| `cach_gan = "theo_loai_bien"` (cùng `n_imputations`; phân tích `thu_tu` khai trong `cau_hinh`, cùng `mi`) | biến hai mức gán bằng hồi quy logistic, biến định danh từ ba mức bằng hồi quy đa danh, biến còn lại bằng so khớp trung bình dự đoán | chọn cách gán cho từng cột theo số giá trị quan sát được và `hiep_bien_phan_loai`. Lượt gán chính chạy bằng gói mice của R (script `G6_gan_da_tri.R` lưu cạnh kết quả), Python gán lại cùng cách và hai bên được so theo sai số Monte Carlo ở Bảng 5 và bảng đối chiếu. Máy không có R ⇒ Bảng 5 báo lỗi, không lùi về Python. Mức quá ít người ⇒ dữ liệu tăng cường như hàm `augment` của mice, Bảng 5 ghi số lần phải dùng. Không khai, hoặc khai `"pmm"` ⇒ mọi biến so khớp như trước. `kiem` đối chiếu hai chiều với câu của SAP §6 ở mọi phân tích có gán, kể cả độ nhạy |
| `mat_theo_doi` `[biến]` | người mất theo dõi được gán | cột nguồn chỉ hiện khi «đã tới lần đo» là THIẾU ở người bỏ tái khám và được gán; không khai ⇒ coi là «không áp dụng», không gán. `kiem` đòi khai khi kết cục chính mang cùng nhánh |
| `dich_mnar` `{cot, luong, toi_thieu}` | độ nhạy dịch giá trị gán | cộng `luong` vào ô **được gán**, không dưới `toi_thieu`; ô đo thật giữ nguyên |
| `nguong_do_lech` | biến liên tục «gần chuẩn» theo độ lệch, không theo kiểm định chuẩn | Bảng 1 báo trung bình ± SD khi trị tuyệt đối của độ lệch dưới mốc SAP, ngược lại trung vị [khoảng tứ phân vị]; chỉ dùng kèm `vars` |
| `mau_so_toi_thieu`, `mau_so_mo_ta` | mẫu số nhỏ thì báo gì | dưới sàn thứ nhất chỉ báo n/N; dưới sàn thứ hai báo KTC và ghi «chỉ mô tả» |
| `so_voi` | độ nhạy này so với phân tích nào, lệch bao nhiêu là đáng nói | bảng độ nhạy tính sẵn chênh lệch và so với mốc SAP §9 |
| `ty_le_khau` với `su_kien`, `mau_so` | tỷ lệ của ĐÚNG một mức của biến mã số | đếm người có mã nêu ở `su_kien` («x == 2») trên mẫu số SAP định. Không dùng `nguong_ty_le` cho việc này khi biến có mã ngoài thang (27/12/2026): mã 9 «Không phân loại được» cũng thoả «≥ 2» nên bị đếm là đạt. `kiem` báo lỗi ở `nguong_ty_le`, `nguong_hai_long`, biểu thức của đặc tả và công thức biến phái sinh, viết cách nào cũng nhận ra («2 <= x», «not (x < 2)», `nhom`, `co_it_nhat`, «<= 2» khi mã 0 là «Không áp dụng»); bộ máy dừng trước khi tính. Mã đã bị loại ở `loc` hoặc khai là thiếu của biến thì ngưỡng dùng được |
| biến mã số tính như điểm số (hiệp biến dạng số, kết cục thứ tự, phơi nhiễm «mỗi đơn vị», `tuong_quan`, `phan_bo_diem`, `tin_cay`) | mã không phải một bậc của thang có vào phép tính không | không (27/12/2026): mã 9 «Không trả lời» của thang 1–5 sẽ thành điểm 9, cao hơn mọi câu trả lời thật, nên `kiem` báo lỗi và bộ máy dừng. Khai mã đó là thiếu của biến ở `_ma-thieu-theo-bien.csv`, loại ở `loc`, dùng biến phái sinh `bo_ma(x, [9])`, hoặc `ma_thieu` của `tin_cay`. Biến khai phân loại thì mã đó là một nhóm riêng, không bị báo |
| `ty_le_huu_han` với `mo_duoc`, `du_tieu_chuan` | hiệu chỉnh quần thể hữu hạn | ước tính số người đủ tiêu chuẩn từ khung mẫu, không lấy cả khung |

Mẫu (tên cột chỉ để minh hoạ):

```json
{"outcome": "ket_cuc", "group": "tuoi", "covariates": ["gioi", "khu_kham", "bmi"], "outcome_type": "poisson_pr",
 "hiep_bien_phan_loai": ["khu_kham"], "n_imputations": 20, "n_imputations_theo_thieu": true,
 "quy_tac_epv": {"nguong": 10, "buoc": [{"thay": {"khu_kham": "khu_kham_2"}}], "san_it_hon": 60, "thieu_toi_da": 0.5,
                 "muc_it_nguoi": 10, "xet_muc": ["gioi", "khu_kham"], "chon_tren": "du_tieu_chuan == 1"},
 "cot_cum": "ma_nguoi_kham",
 "quy_tac_cum": {"kieu": "luon_theo_cum", "thieu_ma": "cum_mot_nguoi", "g_toi_thieu_dien_giai": 10,
                 "ty_le_lon_nhat": 0.5, "bien_gan_cum": ["khu_kham", "khu_kham_2"]}}
```

Bốn điều phải nhớ:

1. **`KHONG_CHAY_THEO_SAP` không phải lỗi và không phải «chưa làm».** Đó là kết quả đúng của quy tắc đã định. Bản thảo phải báo điều kiện nào không đạt và báo số mô tả thay thế.
2. **Ngưỡng là do SAP chọn, máy không tự đề xuất.** Ngưỡng lấy từ mô phỏng của chính đề tài thì SAP ghi rõ như vậy, không viết như chuẩn đã công bố.
3. **`kiem` so từng con số với SAP, hai chiều.** Ngưỡng EPV, sàn số người, tỷ lệ thiếu, mức ít người, hai mức của mẫu số, quy tắc cụm và số bộ gán đều đọc từ câu SAP. Đặc tả khai con số SAP không viết, hoặc SAP viết con số mà không phân tích nào mang, đều là lỗi. SAP viết theo khuôn: «nhóm kết cục ít người hơn có từ 60 người», «thiếu trên 50%», «mức có dưới 10 người», «mẫu số dưới 10 người … n/N», «từ 10 đến dưới 30 người … mô tả».
4. **Phần máy chưa so được số:** lượng dịch của `dich_mnar` (SAP viết theo đơn vị gốc, đặc tả khai theo đơn vị của cột đã quy đổi) và thứ tự `buoc`. Hai phần này do dấu neo giữ khi SAP đổi câu, và người soạn phải đọc đối chiếu khi đóng dấu.

## Ô dưới k người khi công bố (khâu G7, 23/12/2026)

SAP có thể định trước rằng bảng và hình công bố không được nêu nhóm quá ít người. G6 vẫn tính và lưu số đủ; khâu dựng bản thảo G7 (`tools/che_o_nho.py`) mới gộp hoặc che, và cổng G7 (G7-AUTO-08) đo lại trên chính bản thảo.

Mẫu câu máy đọc được (con số là ví dụ, người soạn SAP chọn):

> Mọi bảng và hình công bố gộp mức có dưới 5 người với mức liền kề, hoặc ghi «< 5».

| Trong SAP | Trong bản thảo |
|---|---|
| Không có câu nào | Không đổi con số nào |
| Có một ngưỡng k | Ô 1 đến k−1 người ghi «< k»; số 0 ghi 0; n/N ghi «< k/N», bỏ tỷ lệ và khoảng tin cậy |
| Có chữ «gộp» | Mức ít người gộp với mức liền kề (biến thứ bậc) hoặc với mức «khác»; lý do loại ít người vào «lý do khác» |
| Có chữ «gộp», mức có MẪU SỐ dưới k (bảng n/N theo mức; hàng hoặc cột của bảng chéo) | Gộp cả mức đó với mức liền kề rồi tính lại n/N, tỷ lệ, khoảng tin cậy Wilson (27/12/2026); hàng «Không phân loại được» không nhận gộp. Tử số nhỏ trên mẫu số đủ người thì không gộp, ghi «< k/N» |
| Có câu áp cả cho phần còn lại của nhóm (N − n) | «17/20» thành «không nêu/20», bỏ tỷ lệ và khoảng tin cậy, vì 3 người còn lại dưới ngưỡng; hình có số đếm như vậy không được nhúng |
| Ghi rõ không xét phần còn lại, hoặc không nói gì về nó | «17/20» giữ nguyên |
| Có câu bỏ tổng hàng, tổng cột | Chống tính ngược bằng cách bỏ tổng; không có câu này thì ẩn thêm ô («không nêu») và giữ tổng |
| Hai ngưỡng khác nhau, nhắc ô nhỏ mà không có số, hoặc vừa đòi vừa bỏ phần còn lại | Không che; cổng ghi «chưa đo được» |

Giới hạn: máy xét từng bảng và từng câu. Lấy số của một bảng trừ số của bảng khác, hoặc của hai phân tích trên hai tập người gần nhau, vẫn có thể ra một nhóm dưới k người. Trước khi công bố phải trừ thử bằng tay các bảng cùng nhóm người.

Mẫu câu cho phần còn lại của nhóm, viết ngay sau câu có ngưỡng ở trên (26/12/2026):

> Che cả số đếm khi phần còn lại của nhóm dưới 5 người.

Tỷ lệ và khoảng tin cậy đi kèm số đếm ấy cũng được bỏ, như bảng trên.

Cân nhắc trước khi chọn câu này: kết cục có tỷ lệ cao thì nhóm nhỏ thường bị ẩn. Với tỷ lệ 85%, nhóm 20 người có khoảng 79% khả năng còn lại 1 đến 4 người, nhóm 50 người còn khoảng 11%. Vì vậy nên định trước luôn cách gộp nhóm nhỏ.

Chỗ không giấu được bằng cách nào (ví dụ hai ô nhỏ có tổng đã in ở bảng khác) thì bản thảo có ô `[CẦN CHỦ NHIỆM QUYẾT — quy tắc công bố ô nhỏ: …]`. Nhật ký `G7_CHE_O_NHO_<mã>.json` ghi ô nào bị gộp hay che và câu SAP làm căn cứ, không ghi số thật.

Năm giới hạn: giá trị p tính từ bảng nhỏ vẫn được giữ; phần còn lại của mẫu số (N − n) chỉ được bảo vệ khi SAP đòi; tỷ lệ đứng một mình trong câu, không kèm số đếm, không được đo; OR và hiệu số nguy cơ thô cạnh ô đã che được giữ và cổng ghi «chưa đo được» để người quyết; hình còn nhóm dưới k người không được nhúng, phải gộp mức rồi vẽ lại.

## Những gì đổi kèm F3

- **`run_stats_analysis.py --loc "<biểu thức>"`** lọc quần thể.
  - Biến phái sinh mà biểu thức dùng tới cũng được tính, và cũng phải qua duyệt.
  - Lọc chạy trước khi mở rộng biến giả.
- **Phơi nhiễm liên tục hoặc nhiều mức**: Python, SPSS và R đều **bỏ có chủ đích** phép so thô hai nhóm, kèm lý do.
  - Đây là đổi hợp đồng: trước đây Python ghi «lỗi» và SPSS từ chối cả cú pháp.
  - Ước lượng của phơi nhiễm nằm ở mô hình đa biến.
- **Kiểm chéo theo gate**: tệp kết quả là `<gate>_kiem_cheo.json`; gate `G6` giữ tên cũ.
  - Lượt chỉ mô tả (tỷ lệ) được ghi «không áp dụng» kèm lý do, vì hai cầu nối chưa có bản kiểm chéo cho dạng này.
- **R tham chiếu của khối bổ sung SPSS** (mô hình hỗn hợp, trọng số) nay dựng đủ ba bước: biến phái sinh → lọc → biến giả.
  - Trước đây phần này tính trên dữ liệu chưa lọc và trên cột mã số, nên báo «LỆCH» giả.

## Giới hạn đã biết

- **Mô hình hỗn hợp:** GENLINMIXED của SPSS dùng giả khả dĩ, khác `ordinal::clmm` (Laplace) của R.
  - Khi ít ca hoặc ít cụm, khác biệt có thể vượt ngưỡng «lệch nhỏ». Ví dụ đo được: 403 ca, 20 cụm, OR 0,838 so với 0,824.
  - Ngưỡng giữ nguyên; thống kê viên đọc dòng này.
- **Mô hình dự báo logistic** (24/12/2026): `nguong_quyet_dinh` nhận danh sách xác suất trong (0; 1), tăng ngặt, đúng dải «Dải ngưỡng quyết định (DCA)» của SAP §4.
  - Kết quả là bảng lợi ích ròng của mô hình và của cách can thiệp cho tất cả; cùng lượt `bootstrap` thì có thêm lợi ích ròng sau hiệu chỉnh lạc quan.
  - `kiem_phi_tuyen` nhận tên các yếu tố dự báo liên tục và kiểm quan hệ tuyến tính với logit bằng spline bốn nút. Phép này chỉ báo, không đổi mô hình.
  - `hieu_nang_theo` (25/12/2026) nhận tên các biến phân nhóm định trước ở SAP §7 (từ hai tới mười mức) và đo hiệu năng của CHÍNH mô hình đó, giữ nguyên hệ số, ở từng mức: C-statistic, độ dốc hiệu chuẩn, tỷ số quan sát/kỳ vọng, Brier. Hai mức thì có thêm chênh lệch C-statistic kèm khoảng tin cậy. Khai ở MỘT phân tích vai `nhom_con`; không dùng `subset` để lọc rồi khớp lại, vì khi đó số đo thuộc về một mô hình khác.
  - SAP hứa mà đặc tả thiếu, hoặc đặc tả khai mà SAP không hứa, đều là LỖI.
- **Chưa có công cụ** cho: spline RCS ngoài mô hình dự báo, partial PO, phân tích giới hạn người bỏ về, bảng chéo G × A. Các mục này khai `chua_tu_dong` trong đặc tả.
- **Bệnh–chứng ghép cặp cá thể (`bo_ghep`):** bộ ghép có hơn một ca thì SPSS COXREG dùng Breslow, khác hợp lý chính xác của Python/R; dòng đối chiếu SPSS ghi rõ lý do. Firth có điều kiện liệt kê mọi tập con của bộ ghép nhiều ca; bộ quá lớn (hơn 20.000 tập con) thì engine báo lỗi.

Cần bác sĩ kiểm chứng.
