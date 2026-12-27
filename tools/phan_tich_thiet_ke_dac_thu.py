#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""phan_tich_thiet_ke_dac_thu.py — phân tích CHÍNH + kiểm chéo SPSS/R cho 4 thiết kế run_stats_analysis chưa có đường.

Vì sao (giả lập trọn vòng 8 thiết kế, bác sĩ 16/11/2026: «nhập vào SPSS và R một cách chi tiết và hoàn thiện»): bộ máy
G6 chỉ có kết cục nhị phân/liên tục/thứ bậc/Poisson/tỷ lệ/sống còn ⇒ đề tài CHẨN ĐOÁN, DỰ BÁO, TỔNG QUAN–GỘP, ĐỊNH TÍNH
qua G6 mà KHÔNG có một con số nào (chay_sap_g6 ghi «không tự động»). Mô-đun này:

  chan_doan  AUC (thống kê Mann–Whitney, KTC Hanley–McNeil) + độ nhạy/độ đặc hiệu/PPV/NPV tại NGƯỠNG SAP (KTC Wilson).
  du_bao     hồi quy logistic: OR từng yếu tố dự báo, C-statistic (AUC của xác suất dự đoán), điểm Brier.
  gop        RR gộp hiệu ứng ngẫu nhiên DerSimonian–Laird (hoặc REML, KTC Hartung–Knapp khi SAP định trước) + RR hiệu
             ứng cố định (nghịch đảo phương sai), τ², Q, I²;
             (22/11/2026, PRISMA 2020 mục 17/19/20c/21) biến cố/số người từng nhánh của từng nghiên cứu, tổng và hiệu
             ứng tuyệt đối trên 1000 người, kiểm định Egger khi k ≥ 10 (SAP §5), phân nhóm tiền định `--phan-nhom`
             (SAP §7: DL riêng từng nhóm + Q giữa nhóm), bảng đặc điểm từng nghiên cứu cho Bảng 1 của tổng quan;
             ô 0 ⇒ cộng 0,5 vào cả bốn ô của nghiên cứu đó (cùng quy ước metafor «only0»).
  dinh_tinh  tần suất từng chủ đề đã mã hoá (mô tả — phân tích chủ đề vẫn là việc của nhóm nghiên cứu).
  kinh_te    (16/11/2026, biến thể khó) đánh giá chi phí–hiệu quả ĐI KÈM thử nghiệm trên dữ liệu cá thể: chi phí và
             hiệu quả trung bình từng nhánh, ΔC, ΔE, ICER + góc phần tư (dùng health_econ_calc.icer), bootstrap phi
             tham số PHÂN TẦNG theo nhánh (B = 2000, seed cố định) cho KTC 95% của ΔC/ΔE/NMB, mặt phẳng chi phí–hiệu
             quả và đường CEAC tại các bội số của ngưỡng WTP SAP khai. Báo cáo theo CHEERS 2022 (PMID 35017145).
  chuoi_thoi_gian  (04/12/2026) chuỗi thời gian ngắt quãng: hồi quy phân đoạn trên chuỗi TỔNG HỢP (một giá trị mỗi
             thời điểm, cách đều) — thay đổi mức β2, thay đổi độ dốc β3, độ dốc trước β1 và sau β1 + β3; REML với sai số
             AR(1) (Prais–Winsten), bậc tự do Satterthwaite (sàn 2) theo Turner 2021 (PMID 34454418), khung Bernal 2017
             (PMID 27283160). Cùng hàm `hoi_quy_phan_doan` với bộ tính cỡ mẫu G3 (một nguồn sự thật). Kiểm chéo: R
             nlme::gls(corAR1, REML) + emmeans(mode = "satterthwaite") và SPSS MIXED /REPEATED COVTYPE(AR1) REML.
  truoc_sau  (05/12/2026, biến thể trước–sau không nhóm chứng) CÙNG người đo hai lần, dữ liệu dạng rộng (một dòng mỗi
             người: cột trước, cột sau; ca thiếu một lần đo bị loại như mọi loại khác — phân tích cặp đủ). Liên tục:
             phép thử t ghép cặp — hiệu trung bình (sau − trước) + KTC 95% theo t, df = n − 1, tương quan trước–sau,
             hiệu chuẩn hoá d_z. Nhị phân (0/1): hiệu hai tỷ lệ (sau − trước) + KTC «square-and-add» của Newcombe
             (phương pháp 10, hai khoảng Wilson + hệ số tương quan cặp có hiệu chỉnh; PMID 9839354); kiểm định
             McNemar tiệm cận (không hiệu chỉnh liên tục) là chính, McNemar mid-p là độ nhạy (Fagerland 2013 PMID
             23848987; 2014 PMID 24648355). Kiểm chéo: R t.test(paired = TRUE) / mcnemar.test(correct = FALSE) +
             prop.test (Wilson) và SPSS T-TEST PAIRS / CROSSTABS MCNEMAR (số đối chiếu tính bằng AGGREGATE/COMPUTE).
  do_lap     (06/12/2026, phần B M1 đánh giá cổng G6) ĐO LẶP dạng dài (một dòng mỗi lần đo: mã người, thời điểm số, kết
             cục; tuỳ chọn nhóm 0/1 hằng theo người): kết cục ~ thời điểm [+ nhóm + nhóm × thời điểm]. «lmm» (mặc định)
             = mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên, REML dạng đóng, bậc tự do Satterthwaite giải tích
             (Laird & Ware 1982 PMID 7168798; Luke 2017 PMID 27620283); «gee» = GEE tương quan trao đổi được, sai số
             chuẩn vững, liên tục hoặc nhị phân–logit (Zeger & Liang 1986 PMID 3719049). Bộ máy ở `mo_hinh_do_lap.py`.
             Ước lượng chính: hiệu độ dốc nhóm × thời điểm (một nhóm: độ dốc). Kiểm chéo: R lme4::lmer +
             pbkrtest::SATmodcomp / geepack::geeglm và SPSS MIXED /RANDOM=INTERCEPT / GENLIN /REPEATED (OXML của OMS).
             Dạng RỘNG (06/12/2026, kịch bản trọn vòng rct_do_lap): một dòng mỗi người, mỗi lần đo một cột —
             `cot_lan_do` (danh sách cột theo lịch) + `moc_lan_do` (thời điểm của từng cột); `outcome`/`thoi_diem` là
             TÊN cột của dạng dài dựng ra. Chuyển sang dạng dài TRƯỚC khi phân tích (`doc_du_lieu_do_lap_rong`): giữ
             mọi lần đo sẵn có của người có mã (và nhóm), không loại người thiếu lần đo (mô hình hỗn hợp hợp lệ dưới
             MAR) — R/SPSS kiểm chéo đọc đúng bảng dài đó. G5 giữ một dòng mỗi người (CONSORT: N là số người).
  canh_tranh (06/12/2026, phần B M2) NGUY CƠ CẠNH TRANH — một dòng mỗi người: thời gian (> 0), mã sự kiện 0 kiểm duyệt
             · 1 biến cố quan tâm · 2 biến cố cạnh tranh, nhóm 0/1, tuỳ chọn hiệp biến số `--covariates` và mốc tỷ lệ
             mắc tích luỹ `--moc-cif`. HR dưới phân phối Fine–Gray (sai số chuẩn vững theo người; Fine & Gray 1999
             doi:10.1080/01621459.1999.10474144) là ước lượng chính, kèm HR theo nguyên nhân cho từng loại biến cố
             (Latouche 2013 PMID 23415868) và tỷ lệ mắc tích luỹ Aalen–Johansen theo nhóm; trùng thời điểm Breslow.
             Bộ máy ở `mo_hinh_canh_tranh.py`. Kiểm chéo: R survival::finegray + coxph(cluster) / coxph theo nguyên
             nhân / survfit / tt() và SPSS COXREG (HR theo nguyên nhân — SPSS không có Fine–Gray gốc).
  ca_thuan_tap (17/12/2026, loại 8/23) CA–THUẦN TẬP (case–cohort): một dòng mỗi người của mẫu ca–thuần tập (tiểu
             thuần tập ngẫu nhiên + mọi ca ngoài nó) — thời gian theo dõi (> 0), biến cố 0/1, cờ tiểu thuần tập 0/1,
             nhóm phơi nhiễm 0/1, số người của thuần tập nguồn `--n-thuan-tap` (mẫu số tỷ lệ chọn), tuỳ chọn hiệp biến
             số `--covariates` và `--phuong-phap-chinh` prentice (mặc định) | barlow. HR của Cox có trọng số Prentice
             và Barlow (Barlow 1999 PMID 10580779), sai số chuẩn vững theo người (Therneau & Li 1999 PMID 10408179),
             trùng thời điểm Breslow, tỷ suất theo nhóm (người–thời gian tiểu thuần tập ÷ tỷ lệ chọn), kiểm hazard tỷ
             lệ bằng nhóm × log t. Bộ máy ở `mo_hinh_ca_thuan_tap.py`. Kiểm chéo: R survival::coxph dạng đếm (weights,
             cluster) và SPSS MATRIX (Newton–Raphson cùng công thức — SPSS không có Cox có trọng số + vững gốc).
  sccs (17/12/2026, loại 10/23) CHUỖI CA TỰ ĐỐI CHỨNG (self-controlled case series): một dòng mỗi ca — độ dài giai đoạn
             quan sát (ngày nguyên ≥ 1), ngày biến cố (1…T), ngày bắt đầu phơi nhiễm; cửa sổ nguy cơ `--cua-so-dau`
             … `--cua-so-cuoi` ngày sau phơi nhiễm (ngày 0 = ngày bắt đầu), tuỳ chọn cửa sổ trước phơi nhiễm
             `--cua-so-truoc` ngày ước lượng riêng. IRR của Poisson có điều kiện theo người, offset log độ dài khoảng
             (Farrington 1995 PMID 7766778; Whitaker 2006 PMID 16220518), KTC Wald; kiểm phơi nhiễm phụ thuộc biến cố
             bằng cửa sổ trước phơi nhiễm. Bộ máy ở `mo_hinh_sccs.py`. Kiểm chéo: R glm Poisson hiệu ứng cố định theo
             người trên dữ liệu dạng khoảng dựng độc lập và SPSS MATRIX (Newton–Raphson cùng công thức).
  sinh_thai (17/12/2026, loại 11/23) NGHIÊN CỨU SINH THÁI (dữ liệu gộp theo khu vực): một dòng mỗi khu vực — số ca
             quan sát (nguyên ≥ 0), số ca kỳ vọng (> 0, chuẩn hoá gián tiếp theo tuổi/giới), phơi nhiễm khu vực (số),
             bậc `--delta` của tỷ số tỷ suất (RR mỗi Δ đơn vị phơi nhiễm), tuỳ chọn hiệp biến khu vực `--covariates`.
             Hồi quy nhị thức âm NB2 với offset log số ca kỳ vọng (Gardner 1995 PMID 7501743), độ nhạy quasi-Poisson,
             kiểm định so với Poisson, VIF, SMR theo tam phân vị phơi nhiễm; lưu ý ngụy biện sinh thái (Morgenstern
             1995 PMID 7639884; Greenland & Robins 1994 PMID 8178788). Bộ máy ở `mo_hinh_sinh_thai.py`. Kiểm chéo: R
             MASS::glm.nb + glm quasipoisson và SPSS GENLIN (NEGBIN(MLE) và POISSON SCALE=PEARSON).
  di_truyen (17/12/2026, loại 12/23) NGHIÊN CỨU LIÊN QUAN DI TRUYỀN (bệnh–chứng, định kiểu gen): một dòng mỗi
             người — nhóm bệnh–chứng (`--nhom`, 0 chứng / 1 ca), kiểu gen (`--kieu-gen`, số bản sao alen thứ yếu
             0/1/2), tuỳ chọn hiệp biến `--covariates` (tuổi, giới, thành phần chính của phân tầng quần thể —
             Price 2006 PMID 16862161). Hồi quy logistic theo mô hình CỘNG TÍNH định trước ⇒ tỷ số chênh mỗi bản
             sao alen thứ yếu; cân bằng Hardy–Weinberg ở nhóm CHỨNG bằng kiểm định chính xác (Wigginton 2005
             PMID 15789306); kiểm định xu hướng Cochran–Armitage trên bảng 2 × 3 (Sasieni 1997 PMID 9423247);
             mô hình trội, lặn và kiểu gen 2 bậc tự do là phân tích bổ sung (STREGA 2009 PMID 19189221). Bộ máy ở
             `mo_hinh_lien_quan_di_truyen.py`. Kiểm chéo: R glm binomial (và kiểm định chính xác Hardy–Weinberg
             cài lại trong R) + SPSS GENLIN BINOMIAL LINK=LOGIT.
  giai_thua (17/12/2026, loại 13/23) THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA 2 × 2, kết cục liên tục: một dòng mỗi người —
             kết cục (`--outcome`), yếu tố A (`--yeu-to-a`, 0/1), yếu tố B (`--yeu-to-b`, 0/1), tuỳ chọn hiệp
             biến `--covariates` (giá trị nền của kết cục — ANCOVA). Phân tích GIAI THỪA định trước: hồi quy tuyến
             tính theo A + B (hiệu chỉnh yếu tố kia) ⇒ hiệu số trung bình của từng yếu tố kèm KTC 95% t; báo kèm
             ước lượng TƯƠNG TÁC A × B + KTC 95% và hiệu ứng mỗi yếu tố khi không có/khi có yếu tố kia (CONSORT
             giai thừa 2023 mục 12a, 17a — Kahan 2023 PMID 38051324), phân tích nhiều nhánh so với chứng kép,
             số người/trung bình theo từng nhóm điều trị (mục 18b) và theo từng so sánh chính (mục 13a, 16).
             Bộ máy ở `mo_hinh_giai_thua.py`. Kiểm chéo: R lm() + SPSS REGRESSION (bảng «Coefficients»).
  diem_xu_huong (06/12/2026, phần B M3) ĐIỂM XU HƯỚNG — trọng số nghịch đảo xác suất điều trị (IPTW): một dòng mỗi
             người — kết cục (`--kieu-ket-cuc` lien_tuc | nhi_phan 0/1), nhóm 0/1, hiệp biến nền số `--covariates`
             (bắt buộc), ước lượng `--uoc-luong` ATE (mặc định) | ATT. Điểm xu hướng bằng hồi quy logistic; hiệu ứng là
             hệ số nhóm của GLM có trọng số (hiệu trung bình; nhị phân: hiệu nguy cơ — chính —, tỷ số nguy cơ, tỷ số
             chênh), sai số chuẩn sandwich HC0; cân bằng bằng hiệu chuẩn hoá trước/sau trọng số (ngưỡng 0,1), chồng lấn
             và cỡ mẫu hiệu dụng (Austin & Stuart 2015 PMID 26238958; Austin 2009 PMID 19757444). Bộ máy ở
             `mo_hinh_diem_xu_huong.py`. Kiểm chéo: R glm + sandwich::sandwich và SPSS LOGISTIC REGRESSION (điểm xu
             hướng) + GENLIN SCALEWEIGHT COVB=ROBUST (hiệu ứng). Ghép cặp điểm xu hướng: ngoài phạm vi (không chạy
             thay).
  nhi_thuc_am (06/12/2026, phần B M4) KẾT CỤC ĐẾM — hồi quy nhị thức âm NB2: một dòng mỗi người — số biến cố (nguyên
             ≥ 0), nhóm 0/1, tuỳ chọn hiệp biến số `--covariates` và cột thời gian phơi nhiễm `--thoi-gian-phoi-nhiem`
             (> 0, offset log). Tỷ số tỷ suất (IRR) của nhóm là ước lượng chính, kèm θ/α, tỷ suất thô từng nhóm, kiểm
             định tỷ số hợp lý so với Poisson (Gardner 1995 PMID 7501743; Keene 2007 PMID 17230434). Bộ máy ở
             `mo_hinh_nhi_thuc_am.py`. Kiểm chéo: R MASS::glm.nb và SPSS GENLIN DISTRIBUTION=NEGBIN(MLE).
  dong_thuan (06/12/2026, phần B M5) ĐỒNG THUẬN hai phương pháp đo: một dòng mỗi đối tượng — giá trị đo bằng
             phương pháp A (`--phuong-phap-a`) và B (`--phuong-phap-b`), tuỳ chọn ngưỡng chấp nhận lâm sàng
             `--nguong-lam-sang` (SAP định trước). Bland–Altman (độ chệch, giới hạn đồng thuận 95% + KTC, chệch tỷ
             lệ — Bland & Altman 1999 PMID 10501650) + ICC(A,1) đồng thuận tuyệt đối (Shrout & Fleiss 1979 PMID
             18839484). Bộ máy ở `mo_hinh_dong_thuan.py`. Kiểm chéo: R lm + shapiro.test + irr::icc và SPSS
             DESCRIPTIVES + REGRESSION + RELIABILITY /ICC=MODEL(RANDOM) TYPE(ABSOLUTE).
  mot_nhanh (08/12/2026, việc 3 đối chiếu yêu cầu hoàn thiện) THỬ NGHIỆM MỘT NHÁNH: một dòng mỗi người — kết cục
             đáp ứng 0/1 (`--outcome`, đã định nghĩa theo ITT ở bộ biến), ngưỡng không chấp nhận `--p0`; thiết kế hai
             giai đoạn Simon khai đủ `--n1 --r1 --n-ke-hoach --r-tong` và cột giai đoạn `--giai-doan` (1/2). Một giai
             đoạn: nhị thức chính xác một phía + KTC Clopper–Pearson 90%/95%. Hai giai đoạn: p, KTC 90% và ước lượng
             không chệch trung vị theo thứ tự giai đoạn (Koyama & Chen 2008, PMID 17960777), kết luận theo quy tắc
             x > r. Bộ máy ở `mo_hinh_mot_nhanh.py`. Kiểm chéo: R base (pbinom/dbinom/uniroot/qbeta) và SPSS
             CDF.BINOM/PDF.BINOM/IDF.BETA + chia đôi — cả ba khớp ví dụ mục 3.4 của bài.
  mr (10/12/2026, YC-06) NGẪU NHIÊN MENDEL HAI MẪU trên thống kê tóm tắt GWAS: một dòng mỗi SNP (alen đã hài hoà) —
             mã SNP `--snp`, hệ số và sai số chuẩn SNP–phơi nhiễm `--beta-x --se-x`, SNP–kết cục `--beta-y --se-y`.
             IVW tác động ngẫu nhiên nhân tính (chính), MR-Egger định hướng + trung vị có trọng số bootstrap (bổ
             sung), F từng SNP, Q Cochran/Rücker, I²GX. Bộ máy ở `mo_hinh_mr.py`. Kiểm chéo: R lm có trọng số và
             SPSS AGGREGATE dạng đóng + SORT/CSUM cho trung vị (ước lượng điểm; sai số chuẩn bootstrap không so).
  ban_do (11/12/2026, YC-06) BẢN ĐỒ CHỨNG CỨ của tổng quan phạm vi: một dòng mỗi nguồn đã đưa vào — biến lập bản đồ
             mã nguyên `--cot`, tuỳ chọn biến bảng chéo `--cot-cheo` và cột mã nguồn `--nhan-nguon` (bảng đặc điểm từng
             nguồn — PRISMA-ScR 17). Tần suất từng nhóm (n, %, KTC 95% Wilson), bảng chéo và ô 0 nguồn (khoảng trống
             chứng cứ) — không gộp hiệu ứng, không kiểm định. Bộ máy ở `mo_hinh_ban_do.py`. Kiểm chéo: R table() và
             SPSS AGGREGATE theo nhóm (dạng dài khoá–số).
  n_cua_1 (11/12/2026, YC-06) LOẠT THỬ NGHIỆM N-of-1: một dòng mỗi người — các cột hiệu B − A theo thứ tự chu kỳ
             `--cot-chu-ky` (trường calc), tuỳ chọn cột mã người `--nhan-nguoi`. Ước lượng TỪNG người (trung bình qua
             chu kỳ, KTC 95% t bậc tự do k − 1 — CENT 17a) và GỘP (t một mẫu trên trung bình từng người, bậc tự do
             m − 1 — Jiang 2025), thành phần tương tác điều trị × người ψ (Senn 2019). Bộ máy ở `mo_hinh_n_cua_1.py`.
             Kiểm chéo: R base (qt/pt) và SPSS MEAN/SD/IDF.T + AGGREGATE (dạng dài khoá–giá trị).
  mo_ta_ca (16/12/2026, loại 3/23) BÁO CÁO CA LÂM SÀNG: MỘT dòng (một người bệnh) — các cột chỉ số chính theo thứ tự
             mốc của dòng thời gian `--cot-moc`, ngày của từng mốc `--ngay-moc` (số ngày từ lần khám đầu, khai ở G1),
             tuỳ chọn cột chỉ số phụ `--cot-phu` (danh sách phẳng, chỉ số này nối chỉ số kia, đủ một cột mỗi mốc).
             Mô tả diễn tiến (đầu, cuối, thay đổi, nhỏ nhất, lớn nhất — CARE 2013 mục 7 và 10), không KTC, không kiểm
             định. Bộ máy ở `mo_hinh_mo_ta_ca.py`. Kiểm chéo: R base và SPSS COMPUTE/MIN/MAX (dạng dài khoá–giá trị).
  delphi (16/12/2026, loại 4/23) ĐỒNG THUẬN CHUYÊN GIA DELPHI: mỗi dòng một thành viên hội đồng đã phản hồi vòng 1 —
             cột điểm chấm 1–9 `--cot-muc` (danh sách phẳng: mục 1 vòng 1…R, mục 2 vòng 1…R, …), số vòng `--so-vong`,
             tuỳ chọn ngưỡng đồng thuận `--nguong-dong-thuan` (mặc định 0,75 — Diamond 2014) và số người được mời
             `--n-moi` (mẫu số tỷ lệ phản hồi). KHÔNG loại listwise: ô trống là không phản hồi vòng đó. Trung vị, tứ
             phân vị, phần trăm chấm 7–9 và 1–3 từng mục từng vòng, phân loại theo ngưỡng (ACCORD 2024 M12, R3, R4),
             không KTC, không kiểm định. Bộ máy ở `mo_hinh_delphi.py`. Kiểm chéo: R base và SPSS AGGREGATE (dạng dài
             khoá–giá trị).
  gop_mang_luoi (11/12/2026, YC-06) PHÂN TÍCH GỘP MẠNG LƯỚI tần suất: một dòng mỗi nghiên cứu hai nhánh — mã nghiên
             cứu `--nhan-nghien-cuu`, can thiệp 1/2 `--can-thiep-1/2`, hiệu ứng 1 so với 2 trên thang cộng được
             `--hieu-ung` (log OR/log RR/MD) và sai số chuẩn `--sai-so`; tuỳ chọn can thiệp tham chiếu
             `--can-thiep-tham-chieu` và hướng tốt `--huong-tot` (nho_tot/lon_tot). Bình phương tối thiểu có trọng số
             trên các so sánh (Rücker 2012), τ² mô men của mạng lưới, mọi cặp hiệu ứng cố định + ngẫu nhiên, thiết kế
             × điều trị (Higgins 2012), tách nút (Dias 2010), P-score (Rücker & Schwarzer 2015). Bộ máy ở
             `mo_hinh_gop_mang_luoi.py`. Kiểm chéo: R ma trận base và SPSS MATRIX (cùng mô hình).

Mỗi lượt: đọc dữ liệu ĐÃ KHOÁ (G5, đúng hàm kiểm khoá của cổng) khi G4 đã khoá → ghi `<gate>_analysis_summary.json`
(ước lượng + đặc tả), `<gate>_ket_qua.md`, và — với `--kiem-cheo` — chạy CÙNG phép tính bằng R (pROC/glm/metafor) và
SPSS (RANK/AGGREGATE/LOGISTIC REGRESSION), so từng đại lượng, ghi `<gate>_kiem_cheo.json/.md`. Cú pháp R/SPSS được lưu
lại trong thư mục đề tài (`r/`, `spss/` — cùng chỗ cầu nối SPSS/R; KHÔNG phải `scripts/` mà dấu vân tay xác nhận G6
tính trên đó) để bác sĩ tự chạy lại trong RStudio/SPSS.

Dùng (thường qua chay_sap_g6 — đặc tả có `loai_dac_thu`):
  python3 tools/phan_tich_thiet_ke_dac_thu.py --study <mã> --gate G6 --loai chan_doan --tham-chieu xo_hoa --chi-so fib4
      --nguong 2.67 [--kiem-cheo]
Mã thoát: 0 xong (kiểm chéo, nếu có, KHOP hoặc KHONG_DO_DUOC — máy không có R/SPSS) · 1 lỗi/lệch
(kiểm chéo LECH/LOI) · 2 tham số sai/chưa khoá. Trạng thái kiểm chéo luôn ghi ở `<gate>_kiem_cheo.json`
(chay_sap_g6 chép vào chỉ mục).
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

CAN_KIEM = "Cần bác sĩ kiểm chứng."
Z = 1.959963984540054
LOAI = {
    "chan_doan": ("tham_chieu", "chi_so", "nguong"),
    "du_bao": ("outcome", "covariates"),
    "gop": ("nhan_nghien_cuu", "su_kien_can_thiep", "n_can_thiep", "su_kien_chung", "n_chung"),
    "dinh_tinh": ("chu_de",),
    "kinh_te": ("nhom", "chi_phi", "hieu_qua", "nguong_wtp"),
    # 04/12/2026: chuỗi thời gian ngắt quãng — cột kết cục (giá trị tổng hợp mỗi thời điểm), cột thời điểm (số, cách
    # đều) và cột 0/1 đánh dấu giai đoạn SAU can thiệp
    "chuoi_thoi_gian": ("outcome", "thoi_diem", "sau_can_thiep"),
    # 05/12/2026: trước–sau ghép cặp — cột lần đo TRƯỚC và cột lần đo SAU của cùng người (dạng rộng)
    "truoc_sau": ("truoc", "sau"),
    # 06/12/2026: đo lặp dạng dài — cột kết cục, cột mã người, cột thời điểm (số)
    "do_lap": ("outcome", "ma_nguoi", "thoi_diem"),
    # 06/12/2026 (M2): nguy cơ cạnh tranh — cột thời gian, cột mã sự kiện 0/1/2, cột nhóm 0/1
    "canh_tranh": ("thoi_gian", "su_kien", "nhom"),
    # 17/12/2026 (loại 8/23): ca–thuần tập — cột thời gian, cột biến cố 0/1, cột cờ tiểu thuần tập 0/1, cột nhóm 0/1 +
    # số người của thuần tập nguồn (số, không phải cột — mẫu số tỷ lệ chọn)
    "ca_thuan_tap": ("thoi_gian", "bien_co", "tieu_thuan_tap", "nhom", "n_thuan_tap"),
    # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — cột độ dài giai đoạn quan sát, cột ngày biến cố, cột ngày bắt đầu
    # phơi nhiễm + ngày đầu và ngày cuối của cửa sổ nguy cơ (số, không phải cột; 0 là giá trị hợp lệ)
    "sccs": ("quan_sat", "bien_co", "phoi_nhiem", "cua_so_dau", "cua_so_cuoi"),
    # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — cột số ca quan sát, cột số ca kỳ vọng (offset log), cột phơi
    # nhiễm khu vực + bậc Δ của tỷ số tỷ suất (số, không phải cột)
    "sinh_thai": ("outcome", "ky_vong", "phoi_nhiem", "delta"),
    # 17/12/2026 (loại 12/23): liên quan di truyền — cột nhóm bệnh–chứng (0/1) và cột kiểu gen (0/1/2)
    "di_truyen": ("nhom", "kieu_gen"),
    # 17/12/2026 (loại 13/23): thử nghiệm giai thừa 2 × 2 — cột kết cục liên tục, cột yếu tố A và cột yếu tố B (0/1)
    "giai_thua": ("outcome", "yeu_to_a", "yeu_to_b"),
    # 06/12/2026 (M3): điểm xu hướng — cột kết cục, cột nhóm 0/1, danh sách hiệp biến nền (bắt buộc)
    "diem_xu_huong": ("outcome", "nhom", "covariates"),
    # 06/12/2026 (M4): kết cục đếm — cột số biến cố (nguyên ≥ 0), cột nhóm 0/1
    "nhi_thuc_am": ("outcome", "nhom"),
    # 06/12/2026 (M5): đồng thuận hai phương pháp đo — cột phương pháp A, cột phương pháp B (hiệu = A − B)
    "dong_thuan": ("phuong_phap_a", "phuong_phap_b"),
    # 08/12/2026 (việc 3): thử nghiệm một nhánh — cột đáp ứng 0/1 + ngưỡng không chấp nhận p0 (số, không phải cột)
    "mot_nhanh": ("outcome", "p0"),
    # 10/12/2026 (YC-06): ngẫu nhiên Mendel hai mẫu — mỗi dòng một SNP: mã SNP + β/SE với phơi nhiễm và với kết cục
    "mr": ("snp", "beta_x", "se_x", "beta_y", "se_y"),
    # 11/12/2026 (YC-06): bản đồ chứng cứ của tổng quan phạm vi — mỗi dòng một nguồn: biến lập bản đồ (mã nguyên)
    "ban_do": ("cot",),
    # 11/12/2026 (YC-06): loạt thử nghiệm N-of-1 — mỗi dòng một người: danh sách cột hiệu B − A theo thứ tự chu kỳ
    "n_cua_1": ("cot_chu_ky",),
    # 16/12/2026 (loại 3/23): báo cáo ca — MỘT dòng: cột chỉ số chính theo thứ tự mốc + ngày của từng mốc (số)
    "mo_ta_ca": ("cot_moc", "ngay_moc"),
    # 16/12/2026 (loại 4/23): đồng thuận Delphi — danh sách cột điểm chấm (mục × vòng, phẳng) + số vòng (số)
    "delphi": ("cot_muc", "so_vong"),
    # 11/12/2026 (YC-06): gộp mạng lưới — mỗi dòng một nghiên cứu hai nhánh: mã nghiên cứu, can thiệp 1, can thiệp 2,
    # hiệu ứng 1 so với 2 (thang cộng được) và sai số chuẩn — cùng tên `mo_hinh_gop_mang_luoi.COT`
    "gop_mang_luoi": ("nhan_nghien_cuu", "can_thiep_1", "can_thiep_2", "hieu_ung", "sai_so"),
}
#: tham số TUỲ CHỌN theo loại (22/11/2026): gộp — biến phân nhóm tiền định của SAP §7 (Q giữa nhóm) và `mo_hinh`
#: («ngau_nhien» mặc định = DerSimonian–Laird của phân tích chính; «co_dinh» = nghịch đảo phương sai — độ nhạy SAP §9
#: «Hiệu ứng cố định so với hiệu ứng ngẫu nhiên»). Cả hai luôn được tính trong MỘT lượt; `mo_hinh` chọn ước lượng báo
#: làm kết quả của mục đặc tả và đại lượng kiểm chéo metafor (method = "DL" hay "FE"). Dự báo — số lần bootstrap hiệu
#: chỉnh lạc quan (SAP §9). `cach_gop` (23/12/2026): trọng số và ước lượng làm tâm của Q, I², τ² — SAP §4 định trước.
LOAI_TUY_CHON = {"gop": ("phan_nhom", "mo_hinh", "cot_tong_quan", "cach_gop"),
                 # 10/12/2026 (YC-06, tổng quan ô): `cot_tong_quan` = danh sách cột 0/1 «nghiên cứu gốc có trong tổng
                 # quan X» ⇒ mức chồng lấn nghiên cứu gốc giữa các tổng quan (CCA — Pieper 2014; PRIOR 2022 mục
                 # 9b, 17), tính trên CÙNG tập nghiên cứu của phân tích (sau lọc)
                 # định tính: cột mã của người mã hoá THỨ HAI (cùng bộ mã, gán độc lập) ⇒ kappa Cohen (SAP §9
                 # confirmability) — số và tỷ lệ cặp trùng báo kèm
                 "dinh_tinh": ("chu_de_nguoi_2",),
                 # 30/11/2026: hạt giống của bootstrap — `chay_sap_g6` điền hạt giống SAP §10 khi đặc tả không khai
                 # 24/12/2026: `nguong_quyet_dinh` = dải ngưỡng xác suất của đường cong quyết định, `kiem_phi_tuyen` =
                 # yếu tố liên tục kiểm quan hệ tuyến tính với logit bằng spline — đều do SAP định trước
                 # 25/12/2026: `hieu_nang_theo` = cột phân nhóm định trước (SAP §7) — hiệu năng của CÙNG mô hình ở từng
                 # mức, không khớp lại
                 "du_bao": ("bootstrap", "hat_giong", "nguong_quyet_dinh", "kiem_phi_tuyen", "hieu_nang_theo"),
                 "kinh_te": ("hat_giong",),
                 # trước–sau: kiểu kết cục (lien_tuc mặc định | nhi_phan 0/1) — chọn t ghép cặp hay McNemar
                 "truoc_sau": ("kieu_ket_cuc",),
                 # đo lặp: cột nhóm 0/1 (hằng theo người), mô hình (lmm mặc định | gee), kiểu kết cục
                 # (lien_tuc | nhi_phan — nhị phân chỉ với gee)
                 # 06/12/2026 (trọn vòng rct_do_lap): dạng RỘNG — cột từng lần đo + thời điểm của từng cột; «vars» =
                 # biến NỀN của Bảng 1 (thống kê viên khai theo vai hiep_bien — CONSORT: chỉ đặc điểm lúc vào, không
                 # biến đo sau phân bổ), không vào mô hình
                 "do_lap": ("nhom", "mo_hinh_do_lap", "kieu_ket_cuc", "cot_lan_do", "moc_lan_do", "vars"),
                 # nguy cơ cạnh tranh: hiệp biến số (danh sách cột) + mốc thời gian của tỷ lệ mắc tích luỹ (danh sách
                 # số, SAP định trước)
                 "canh_tranh": ("covariates", "moc_cif"),
                 # ca–thuần tập: hiệp biến số (danh sách cột) + cách đặt trọng số của phân tích chính (prentice mặc
                 # định | barlow — SAP §4 khai; cách còn lại là độ nhạy)
                 "ca_thuan_tap": ("covariates", "phuong_phap_chinh"),
                 # chuỗi ca tự đối chứng: số ngày của cửa sổ ngay trước phơi nhiễm ước lượng riêng (vắng/0 ⇒ không)
                 "sccs": ("cua_so_truoc",),
                 # nghiên cứu sinh thái: hiệp biến khu vực (danh sách cột)
                 "sinh_thai": ("covariates",),
                 # liên quan di truyền: hiệp biến (tuổi, giới, thành phần chính phân tầng quần thể)
                 "di_truyen": ("covariates",),
                 # thử nghiệm giai thừa: hiệp biến định trước (giá trị nền của kết cục — ANCOVA)
                 "giai_thua": ("covariates", "vars"),
                 # điểm xu hướng: kiểu kết cục (lien_tuc mặc định | nhi_phan 0/1) + ước lượng (ATE mặc định | ATT)
                 "diem_xu_huong": ("kieu_ket_cuc", "uoc_luong"),
                 # kết cục đếm: hiệp biến số (danh sách cột) + cột thời gian phơi nhiễm/theo dõi (> 0, offset log);
                 # 06/12/2026 (trọn vòng rct_nhi_thuc_am): «vars» = biến NỀN của Bảng 1 như đo lặp — mặc định mọi cột
                 # từng đưa thời gian theo dõi, cờ hoàn thành theo dõi và biến cố bất lợi (đo SAU phân bổ) vào bảng
                 # đặc điểm nền
                 "nhi_thuc_am": ("covariates", "thoi_gian_phoi_nhiem", "vars"),
                 # đồng thuận: ngưỡng chấp nhận lâm sàng Δ (số > 0, cùng đơn vị đo — SAP định trước)
                 "dong_thuan": ("nguong_lam_sang",),
                 # một nhánh: thiết kế hai giai đoạn Simon (đủ bốn số hoặc không số nào) + cột giai đoạn 1/2
                 "mot_nhanh": ("giai_doan", "n1", "r1", "n_ke_hoach", "r"),
                 # ngẫu nhiên Mendel: bootstrap trung vị có trọng số (số lần + hạt giống SAP §10) + cột tần số alen
                 # hiệu ứng (R² công cụ khi β_X theo ĐLC phơi nhiễm)
                 "mr": ("so_lan_bootstrap", "hat_giong", "eaf"),
                 # bản đồ chứng cứ: biến bảng chéo (mã nguyên) + cột mã nguồn của bảng đặc điểm từng nguồn
                 "ban_do": ("cot_cheo", "nhan_nguon"),
                 # loạt N-of-1: cột mã người (chỉ để trình bày bảng từng người — CENT 17a); «vars» = biến NỀN của
                 # Bảng 1 (CENT 15: đặc điểm lúc vào) như đo lặp — mặc định mọi cột từng đưa lần đo từng giai đoạn,
                 # thứ tự phân bổ và biến cố bất lợi (đo SAU phân bổ) vào bảng đặc điểm nền
                 "n_cua_1": ("nhan_nguoi", "vars"),
                 # báo cáo ca: cột chỉ số phụ (danh sách phẳng, mỗi chỉ số đủ một cột cho mỗi mốc)
                 "mo_ta_ca": ("cot_phu",),
                 # đồng thuận Delphi: ngưỡng phần trăm đồng ý (số) + số người được mời (số, mẫu số tỷ lệ phản hồi —
                 # khai ở G1 co_mau) + «vars» = đặc điểm thành viên hội đồng của Bảng 1 (ACCORD R3)
                 "delphi": ("nguong_dong_thuan", "n_moi", "vars"),
                 # gộp mạng lưới: tên can thiệp tham chiếu (GIÁ TRỊ — mặc định can thiệp đầu theo thứ tự chữ) +
                 # hướng «tốt» của hiệu ứng cho P-score (SAP khai); 11/12/2026: bốn cột số người/số biến cố từng nhánh
                 # (khai đủ bốn hoặc không cột nào — `mo_hinh_gop_mang_luoi.COT_NHANH`) chỉ để trình bày bảng từng
                 # nghiên cứu (PRISMA 2020 mục 19a) và số người theo so sánh (PRISMA-NMA S4), không vào mô hình
                 "gop_mang_luoi": ("can_thiep_tham_chieu", "huong_tot", "thang_hieu_ung", "ten_hieu_ung", "so_nguoi_1",
                                   "so_nguoi_2", "bien_co_1", "bien_co_2")}
#: 23/12/2026: mọi loại có hiệp biến nhận thêm `hiep_bien_phan_loai` — cột mã nhiều mức (nghề 1–4, thuốc 1–3) mở thành
#: biến giả như phân tích chuẩn. Trước đó mã được tính như SỐ đo mà không báo: giả lập nghề 4 mức cho tỷ số tỷ suất 2,41
#: thay cho 1,49 và điểm xu hướng cân bằng sai. Suy từ `covariates` nên loại mới có hiệp biến tự có tham số này.
LOAI_CO_HIEP_BIEN = tuple(x for x in LOAI if "covariates" in (*LOAI[x], *LOAI_TUY_CHON.get(x, ())))
for _loai in LOAI_CO_HIEP_BIEN:
    LOAI_TUY_CHON[_loai] = (*LOAI_TUY_CHON.get(_loai, ()), "hiep_bien_phan_loai")
MO_HINH_GOP = ("ngau_nhien", "co_dinh")
#: `nghich_dao` (mặc định): cố định nghịch đảo phương sai, Q quanh ước lượng đó. `mantel_haenszel` (kiểu RevMan): cố
#: định Mantel–Haenszel trên số đếm gốc, Q quanh ước lượng Mantel–Haenszel ⇒ I², τ² và hiệu ứng ngẫu nhiên khác theo
#: `reml` · `reml_hk` · `dl_hk` (24/12/2026): τ² theo REML (Langan 2019, PMID 30067315 khuyến nghị thay
#: DerSimonian–Laird); «hk» là KTC Hartung–Knapp, t với k − 1 bậc tự do (IntHout 2014, PMID 24548571). Cố định và Q giữ
#: nghịch đảo phương sai
CACH_GOP = ("nghich_dao", "mantel_haenszel", "reml", "reml_hk", "dl_hk")
CACH_GOP_REML = ("reml", "reml_hk")
CACH_GOP_HK = ("reml_hk", "dl_hk")
#: tham số tuỳ chọn KHÔNG phải tên cột dữ liệu (số lần bootstrap, lựa chọn mô hình gộp) — không vào danh sách cột
THAM_SO_KHONG_PHAI_COT = frozenset({"bootstrap", "nguong_quyet_dinh", "kiem_phi_tuyen",
                                    # dự báo: cột phân nhóm đọc kèm, người thiếu cột này KHÔNG bị loại khỏi mô hình
                                    "hieu_nang_theo",
                                    "mo_hinh", "cach_gop", "hat_giong", "kieu_ket_cuc", "mo_hinh_do_lap",
                                    # tổng quan ô: danh sách cột thành viên (đọc riêng như covariates)
                                    "cot_tong_quan",
                                    # `covariates` LÀ danh sách cột nhưng đã nối riêng (không thêm nguyên danh sách)
                                    "covariates", "hiep_bien_phan_loai", "moc_cif", "uoc_luong", "nguong_lam_sang",
                                    # ca–thuần tập: cỡ thuần tập nguồn (số) + cách đặt trọng số chính (giá trị)
                                    "n_thuan_tap", "phuong_phap_chinh",
                                    # chuỗi ca tự đối chứng: ngày của các cửa sổ (số)
                                    "cua_so_dau", "cua_so_cuoi", "cua_so_truoc",
                                    # nghiên cứu sinh thái: bậc Δ của tỷ số tỷ suất (số)
                                    "delta",
                                    # một nhánh: ngưỡng và tham số thiết kế là SỐ
                                    "p0", "n1", "r1", "n_ke_hoach", "r",
                                    # đo lặp dạng rộng: danh sách cột (đọc riêng) + danh sách thời điểm (số);
                                    # biến nền Bảng 1 (danh sách cột, chỉ Bảng 1 đọc)
                                    "cot_lan_do", "moc_lan_do", "vars",
                                    # ngẫu nhiên Mendel: số lần bootstrap trung vị có trọng số
                                    "so_lan_bootstrap",
                                    # loạt N-of-1: danh sách cột chu kỳ (đọc riêng như cot_tong_quan)
                                    "cot_chu_ky",
                                    # báo cáo ca: danh sách cột mốc/chỉ số phụ (đọc riêng) + ngày mốc (số)
                                    "cot_moc", "ngay_moc", "cot_phu",
                                    # đồng thuận Delphi: danh sách cột điểm chấm (đọc riêng) + số vòng, ngưỡng, số mời
                                    "cot_muc", "so_vong", "nguong_dong_thuan", "n_moi",
                                    # gộp mạng lưới: tên can thiệp tham chiếu và hướng tốt là GIÁ TRỊ, không phải cột
                                    "can_thiep_tham_chieu", "huong_tot", "thang_hieu_ung", "ten_hieu_ung"})
#: trước–sau: kiểu kết cục — liên tục (t ghép cặp) | nhị phân 0/1 (McNemar + KTC Newcombe)
KIEU_KET_CUC_TS = ("lien_tuc", "nhi_phan")
NGUON_TS = {"lien_tuc": ["phép thử t ghép cặp (Student), KTC 95% theo phân phối t, bậc tự do n − 1"],
            "nhi_phan": ["Newcombe RG. Stat Med 1998;17:2635-50 (PMID 9839354) — KTC phương pháp 10",
                         "Fagerland MW và cs. BMC Med Res Methodol 2013;13:91 (PMID 23848987) — McNemar tiệm cận "
                         "và mid-p",
                         "Fagerland MW và cs. Stat Med 2014;33:2850-75 (PMID 24648355)"]}
#: Bootstrap hiệu chỉnh lạc quan (Harrell, Lee & Mark, Stat Med 1996, PMID 8668867): R dùng cùng thuật toán với bộ
#: sinh số của R ⇒ đối chiếu theo sai số Monte Carlo √(Var(lạc quan)/B), lượng tử z(1 − α/2). 30/11/2026: hạt giống
#: là `hat_giong` của đặc tả (= hạt giống SAP §10, do `chay_sap_g6` điền); hằng dưới chỉ dùng khi chạy tay không khai.
HAT_GIONG_BOOT = 20261115
ALPHA_BOOT = 1e-4
DUNG_SAI_CUNG_MAU = 1e-6  # R tự lặp ↔ rms::validate khi rút cùng mẫu bootstrap (xem so_khop_bootstrap)
SO_LAP_KT, HAT_GIONG_KT = 2000, 20261115  # bootstrap kinh tế: số lần lặp + seed mặc định khi chạy tay (như trên)
BOI_SO_WTP = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0)  # CEAC: λ = bội số × ngưỡng WTP SAP khai
NHAN_GOC = {"dong_bac": "Đông Bắc (tốn hơn, hiệu quả hơn)", "dong_nam": "Đông Nam (rẻ hơn, hiệu quả hơn)",
            "tay_bac": "Tây Bắc (tốn hơn, kém hiệu quả hơn)", "tay_nam": "Tây Nam (rẻ hơn, kém hiệu quả hơn)"}
SAI_SO = {"mac_dinh": 1e-6, "brier": 1e-5, "or": 1e-4}
#: Dung sai RIÊNG theo phần mềm (04/12/2026). Chuỗi thời gian ngắt quãng: emmeans tính bậc tự do Satterthwaite từ
#: Hessian SỐ `apVar` của nlme — lệch 0,25–0,3% so với Hessian của Python và SPSS MIXED (hai bên này khớp nhau tới 1e-7,
#: đo 04/12/2026 trên chuỗi tham chiếu của tests/test_co_mau_its_20261204.py); ước lượng, sai số chuẩn và ρ vẫn so 1e-6.
DUNG_SAI_R = {"chuoi_thoi_gian": {"df_muc": 0.02, "df_doc": 0.02, "df_doc_truoc": 0.02}}
#: thời điểm cách đều: sai số tương đối cho phép giữa các khoảng (số thực đọc từ CSV)
DUNG_SAI_KHOANG = 1e-9
#: loại mà SPSS trả kết quả qua OMS dạng OXML (đặt SET OLANG=ENGLISH để nhãn bảng/hàng ổn định) — còn lại xuất CSV
LOAI_OXML = ("chuoi_thoi_gian", "do_lap", "canh_tranh", "diem_xu_huong", "nhi_thuc_am", "dong_thuan", "sinh_thai",
              "di_truyen")
#: 17/12/2026 (loại 13/23): thử nghiệm giai thừa — SPSS REGRESSION trả bảng «Coefficients» qua OMS OXML
LOAI_OXML = LOAI_OXML + ("giai_thua",)
#: GENLIN nhị thức âm: phương pháp ước lượng NEWTON (đo 06/12/2026, SPSS 31). Sai số chuẩn = thông tin QUAN SÁT đồng
#: thời (β, α) — Python `mo_hinh_nhi_thuc_am.se_quan_sat_dong_thoi` khớp tới 1e-12; β, α khớp tới 1e-13. KHÔNG dùng
#: mặc định FISHER(1): mô hình chỉ có biến nhóm (μ = trung bình nhóm) ⇒ sau bước Fisher đầu SPSS không cập nhật α nữa và
#: báo hội tụ ở α sai (lịch sử lặp: α đứng yên 0,138 trong khi hợp lý cực đại 0,405 — R glm.nb và NEWTON cùng cho
#: 0,405). FISHER(500) bị cùng lỗi và cho thông tin kỳ vọng ở khối β–β.
SPSS_NB_PHUONG_PHAP = "NEWTON"


class TuChoi(RuntimeError):
    pass


# ─────────────────────────────── tính toán (Python — engine chính) ───────────────────────────────
def wilson(k: float, n: float) -> List[Optional[float]]:
    if not n:
        return [None, None]
    p = k / n
    mau = 1 + Z * Z / n
    tam = (p + Z * Z / (2 * n)) / mau
    nua = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / mau
    return [0.0 if k == 0 else max(0.0, tam - nua), 1.0 if k == n else min(1.0, tam + nua)]  # hai đầu là số đúng


def _hang(x: Sequence[float]) -> List[float]:
    """Hạng trung bình khi trùng (như RANK /TIES=MEAN của SPSS và pROC)."""
    thu_tu = sorted(range(len(x)), key=lambda i: x[i])
    h = [0.0] * len(x)
    i = 0
    while i < len(thu_tu):
        j = i
        while j + 1 < len(thu_tu) and x[thu_tu[j + 1]] == x[thu_tu[i]]:
            j += 1
        for k in range(i, j + 1):
            h[thu_tu[k]] = (i + j) / 2 + 1
        i = j + 1
    return h


def auc_mann_whitney(y: Sequence[int], x: Sequence[float]) -> Dict[str, Any]:
    h = _hang(x)
    n1 = sum(1 for v in y if v == 1)
    n0 = len(y) - n1
    if not n1 or not n0:
        raise TuChoi("AUC cần cả hai nhóm (có bệnh/không bệnh)")
    auc = (sum(hi for hi, v in zip(h, y) if v == 1) - n1 * (n1 + 1) / 2) / (n1 * n0)
    q1, q2 = auc / (2 - auc), 2 * auc * auc / (1 + auc)
    se = math.sqrt(max(0.0, (auc * (1 - auc) + (n1 - 1) * (q1 - auc * auc) + (n0 - 1) * (q2 - auc * auc)) / (n1 * n0)))
    return {"auc": auc, "ci_95": [max(0.0, auc - Z * se), min(1.0, auc + Z * se)], "se_hanley_mcneil": se,
            "n_co_benh": n1, "n_khong_benh": n0}


def diem_tuyen_tinh(X, b):
    """X·b của mô hình logistic, bỏ nhiễu số học ở chữ số lẻ thứ 11 trở đi (25/12/2026). Hai người cùng giá trị ở mọi
    yếu tố phải cùng hạng; phép nhân ma trận lại có thể cho họ hai số khác nhau ở bit cuối, tuỳ cách xếp ma trận và tuỳ
    máy. Khi mô hình chỉ có biến phân loại, chừng đó đủ làm thống kê C lệch ở chữ số lẻ thứ tư."""
    import numpy as np  # noqa: PLC0415

    return np.round(np.asarray(X, dtype=float) @ np.asarray(b, dtype=float), 10)


def ma_01(gia_tri: Sequence[Any], cot: str, vai: str) -> List[int]:
    """Cột nhị phân ⇒ danh sách 0/1; giá trị khác ⇒ TuChoi nêu mã gặp phải (23/12/2026). Trước đó chuẩn tham chiếu mã
    1/2 (1 = có, 2 = không) vẫn chạy: AUC đảo chiều còn 0,23, độ đặc hiệu trống, không một dòng báo."""
    ra, la = [], set()
    for v in gia_tri:
        try:
            x = float(v)
        except (TypeError, ValueError):
            la.add(str(v))
            continue
        if x in (0.0, 1.0):
            ra.append(int(x))
        else:
            la.add(f"{x:g}")
    if la:
        raise TuChoi(f"{vai} «{cot}» phải mã 0/1 (1 = có); dữ liệu có mã {', '.join(sorted(la)[:5])} — khai biến phái "
                     "sinh 0/1 ở `_bien-phai-sinh.csv` rồi dùng tên biến đó trong đặc tả")
    return ra


def chan_doan(hang: List[Dict[str, Any]], tham_chieu: str, chi_so: str, nguong: float) -> Dict[str, Any]:
    y = ma_01([r[tham_chieu] for r in hang], tham_chieu, "chẩn đoán — chuẩn tham chiếu")
    x = [float(r[chi_so]) for r in hang]
    kq = {"auc": auc_mann_whitney(y, x)}
    tp = sum(1 for a, b in zip(y, x) if a == 1 and b >= nguong)
    fn = sum(1 for a, b in zip(y, x) if a == 1 and b < nguong)
    fp = sum(1 for a, b in zip(y, x) if a == 0 and b >= nguong)
    tn = sum(1 for a, b in zip(y, x) if a == 0 and b < nguong)
    for ten, k, n in (("do_nhay", tp, tp + fn), ("do_dac_hieu", tn, tn + fp), ("ppv", tp, tp + fp),
                      ("npv", tn, tn + fn)):
        kq[ten] = {"uoc_luong": (k / n) if n else None, "ci_95_wilson": wilson(k, n), "k": k, "n": n}
    kq["bang_2x2"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "nguong": nguong}
    se, sp = kq["do_nhay"]["uoc_luong"], kq["do_dac_hieu"]["uoc_luong"]
    kq["lr_duong"] = (se / (1 - sp)) if se is not None and sp not in (None, 1) else None
    kq["lr_am"] = ((1 - se) / sp) if se is not None and sp else None
    kq["lr_duong_ci_95"] = _ktc_ty_so_kha_di(tp, tp + fn, fp, fp + tn)
    kq["lr_am_ci_95"] = _ktc_ty_so_kha_di(fn, tp + fn, tn, fp + tn)
    return kq


def _ktc_ty_so_kha_di(a: int, n1: int, b: int, n0: int) -> Optional[List[float]]:
    """KTC 95% của tỷ số khả dĩ (a/n1)/(b/n0) trên thang log, phương sai 1/a − 1/n1 + 1/b − 1/n0 (Simel 1991, PMID
    1941027) — STARD 2015 mục 24 đòi độ chính xác của mọi ước lượng. Ô bằng 0 ⇒ None, không cộng 0,5 âm thầm."""
    if min(a, b, n1, n0) <= 0:
        return None
    x, s = math.log((a / n1) / (b / n0)), math.sqrt(1 / a - 1 / n1 + 1 / b - 1 / n0)
    return [math.exp(x - Z * s), math.exp(x + Z * s)]


def _auc_nhanh(y, x) -> float:
    """AUC = thống kê Mann–Whitney chuẩn hoá (hạng trung bình cho giá trị trùng) — như auc_mann_whitney, vector hoá."""
    import numpy as np  # noqa: PLC0415
    from scipy.stats import rankdata  # noqa: PLC0415

    y = np.asarray(y)
    r = rankdata(np.asarray(x, dtype=float))
    n1 = float(y.sum())
    n0 = float(len(y) - n1)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _chi_so_hieu_chuan(y, lp) -> tuple:
    """(C, độ dốc hiệu chuẩn, calibration-in-the-large) của dự báo lp (thang logit) trên kết cục y: độ dốc = hệ số của
    logit(P(y)) = a + b·lp; CITL = a khi cố định b = 1 (offset lp)."""
    import numpy as np  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    c = _auc_nhanh(y, lp)
    doc = sm.GLM(y, sm.add_constant(lp, has_constant="add"), family=sm.families.Binomial()).fit(tol=1e-10).params[1]
    citl = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial(), offset=lp).fit(tol=1e-10).params[0]
    return float(c), float(doc), float(citl)


#: vị trí bốn nút của spline khối bị ràng buộc theo phân vị (Harrell, mặc định của rms cho bốn nút)
PHAN_VI_NUT = (0.05, 0.35, 0.65, 0.95)


def co_so_spline(x, nut):
    """Các cột PHI TUYẾN của spline khối bị ràng buộc (Harrell — hai đuôi thẳng) tại các nút đã cho, chuẩn hoá theo bình
    phương khoảng cách hai nút ngoài như Hmisc::rcspline.eval."""
    import numpy as np  # noqa: PLC0415

    x, t = np.asarray(x, dtype=float), [float(v) for v in nut]
    cuoi, kc = t[-1], t[-1] - t[-2]
    khoi = lambda a: np.clip(x - a, 0, None) ** 3  # noqa: E731
    return np.column_stack([(khoi(a) - khoi(t[-2]) * (cuoi - a) / kc + khoi(cuoi) * (t[-2] - a) / kc)
                            / (cuoi - t[0]) ** 2 for a in t[:-2]])


def kiem_phi_tuyen(y, X, covariates: Sequence[str], can: Sequence[str], llf: float) -> Dict[str, Any]:
    """Quan hệ của từng yếu tố LIÊN TỤC với logit có thẳng không (24/12/2026 — SAP §5 «kiểm bằng spline»): tỷ số hợp
    lý giữa mô hình thêm các cột phi tuyến của spline bốn nút và mô hình tuyến tính `llf`; từng yếu tố hai bậc tự do,
    rồi kiểm chung mọi yếu tố. Phép kiểm chỉ BÁO, không tự đổi mô hình đã định trước. Yếu tố ít giá trị khác nhau tới
    mức hai nút trùng ⇒ ghi lý do, không kiểm."""
    import numpy as np  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415
    from scipy import stats  # noqa: PLC0415

    def ty_so(them) -> Dict[str, Any]:
        try:
            m = sm.Logit(y, np.column_stack([X, them])).fit(disp=0, maxiter=200, method="newton", tol=1e-12)
        except Exception as e:  # noqa: BLE001 — mô hình spline không ước lượng được ⇒ ghi lý do, không bịa p
            return {"ly_do": f"mô hình spline không ước lượng được ({type(e).__name__})"}
        if not m.mle_retvals.get("converged", True):
            return {"ly_do": "mô hình spline không hội tụ"}
        chi2, df = 2 * (float(m.llf) - llf), them.shape[1]
        return {"chi2": chi2, "df": df, "p": float(stats.chi2.sf(max(chi2, 0.0), df))}

    tung, moi = [], []
    for b in can:
        x = X[:, 1 + list(covariates).index(b)]
        nut = [float(v) for v in np.quantile(x, PHAN_VI_NUT)]
        if min(np.diff(nut)) <= 0:
            tung.append({"bien": b, "nut": nut, "ly_do": "quá ít giá trị khác nhau để đặt bốn nút"})
            continue
        # đưa về thang độ lệch chuẩn trước khi lập phương: cùng không gian cột nên cùng tỷ số hợp lý, ổn định số hơn
        tb, dl = float(x.mean()), float(x.std())
        cot = co_so_spline((x - tb) / dl, [(v - tb) / dl for v in nut])
        moi.append(cot)
        tung.append({"bien": b, "nut": nut, **ty_so(cot)})
    ra: Dict[str, Any] = {"so_nut": len(PHAN_VI_NUT), "phan_vi_nut": list(PHAN_VI_NUT), "tung_yeu_to": tung}
    if moi:
        ra["chung"] = ty_so(np.column_stack(moi))
    return ra


def bootstrap_lac_quan(y, X, B: int, hat_giong: int = HAT_GIONG_BOOT,
                       nguong: Sequence[float] = ()) -> Dict[str, Any]:
    """Hiệu chỉnh lạc quan bằng bootstrap (Harrell): mỗi lần lấy mẫu lại có hoàn lại n ca, khớp lại mô hình trên mẫu
    bootstrap, lạc quan = chỉ số trên mẫu bootstrap − chỉ số của mô hình đó trên dữ liệu GỐC; chỉ số hiệu chỉnh = chỉ số
    biểu kiến − trung bình lạc quan. Báo C hiệu chỉnh, độ dốc hiệu chuẩn hiệu chỉnh, CITL hiệu chỉnh + sai số Monte
    Carlo √(Var(lạc quan)/B hợp lệ). Lần lấy mẫu chỉ một loại kết cục hoặc không hội tụ ⇒ bỏ, đếm. Có `nguong` (dải
    ngưỡng quyết định) ⇒ lợi ích ròng của mô hình tại từng ngưỡng hiệu chỉnh cùng cách, trong cùng các mẫu bootstrap
    (Vickers 2008, PMID 19036144: lợi ích ròng tính trên chính dữ liệu dựng mô hình cũng lạc quan)."""
    import bieu_do_chan_doan as CD  # noqa: PLC0415 — cùng một phép tính với hình đường cong quyết định
    import numpy as np  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    def chi_so(yy, lp):
        return np.array([*_chi_so_hieu_chuan(yy, lp), *CD.loi_ich_rong(yy, 1 / (1 + np.exp(-lp)), nguong)])

    rng = np.random.default_rng(hat_giong)
    n = len(y)
    m0 = sm.Logit(y, X).fit(disp=0, maxiter=200, method="newton", tol=1e-12)
    bieu_kien = chi_so(y, diem_tuyen_tinh(X, m0.params))
    lq, bo = [], 0
    for _ in range(B):
        idx = rng.integers(0, n, n)
        yb, xb = y[idx], X[idx]
        if yb.sum() in (0, n):
            bo += 1
            continue
        try:
            mb = sm.Logit(yb, xb).fit(disp=0, maxiter=200, method="newton", tol=1e-10)
        except Exception:  # noqa: BLE001 — tách hoàn toàn trên mẫu bootstrap ⇒ bỏ lần đó, đếm
            bo += 1
            continue
        if not mb.mle_retvals.get("converged", True):
            bo += 1
            continue
        lq.append(chi_so(yb, diem_tuyen_tinh(xb, mb.params)) - chi_so(y, diem_tuyen_tinh(X, mb.params)))
    lq = np.asarray(lq)
    tb = lq.mean(axis=0)
    mc = lq.std(axis=0, ddof=1) / np.sqrt(len(lq))
    ten = ("c", "do_doc", "citl")
    return {"B": B, "B_hop_le": int(len(lq)), "bo": bo, "hat_giong": hat_giong,
            "bieu_kien": dict(zip(ten, map(float, bieu_kien))), "lac_quan_tb": dict(zip(ten, map(float, tb))),
            "c_hieu_chinh": float(bieu_kien[0] - tb[0]), "do_doc_hieu_chinh": float(bieu_kien[1] - tb[1]),
            "citl_hieu_chinh": float(bieu_kien[2] - tb[2]), "mcse": dict(zip(ten, map(float, mc))),
            **({"loi_ich_rong_hieu_chinh": [float(a - b) for a, b in zip(bieu_kien[3:], tb[3:])],
                "loi_ich_rong_mcse": [float(v) for v in mc[3:]]} if len(nguong) else {}),
            "phuong_phap": "bootstrap hiệu chỉnh lạc quan Harrell (khớp lại mô hình trên từng mẫu bootstrap)"}


#: số mức tối đa của một biến phân nhóm trong bảng hiệu năng (nhiều hơn là biến số hoặc mã định danh khai nhầm)
MUC_PHAN_NHOM_TOI_DA = 10


def hieu_nang_theo_nhom(hang: Sequence[Dict[str, Any]], y, lp, cot: Sequence[str],
                        yeu_to: Sequence[str] = ()) -> List[Dict[str, Any]]:
    """Hiệu năng của CÙNG một mô hình dự báo ở từng mức của các cột phân nhóm định trước (25/12/2026, TRIPOD+AI 2024
    mục 14, 23a). Trước đó SAP hứa «hiệu năng ở nam và ở nữ» mà G6 lọc rồi KHỚP LẠI mô hình trong từng giới:
    C-statistic in ra là của hai mô hình khác, không phải của mô hình mà bài báo đề xuất.

    `lp` = nguy cơ trên thang logit do mô hình đã khớp tính, giữ nguyên hệ số. Mỗi mức: số người, số biến cố, thống kê
    C (Mann–Whitney, KTC Hanley–McNeil), độ dốc hiệu chuẩn (logistic theo lp, KTC Wald), tỷ số quan sát trên kỳ vọng
    (KTC trên thang log, SE = √((1 − O/n)/O)) và điểm Brier. Mức chỉ có một giá trị kết cục ⇒ `ly_do`, không có chỉ
    số. Đúng hai mức đo được ⇒ `hieu_c` = C của mức sau trừ C của mức trước kèm KTC (hai mẫu độc lập). Ô thiếu ở cột
    phân nhóm chỉ bị bỏ khỏi bảng này (`n_thieu`). `trong_mo_hinh` = cột (hoặc biến giả của nó) là yếu tố dự báo: khi
    đó tổng quan sát bằng tổng kỳ vọng theo cách ước lượng, không phải bằng chứng hiệu chuẩn tốt."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    y, lp = np.asarray(y, dtype=float), np.asarray(lp, dtype=float)
    p, ra = 1 / (1 + np.exp(-lp)), []
    for c in cot:
        ma = np.array([None if (v := r.get(c)) is None or v is pd.NA or v != v or not str(v).strip() else _ma_nhom(v)
                       for r in hang], dtype=object)
        muc = sorted({m for m in ma if m is not None}, key=khoa_ma_nhom)
        if not 2 <= len(muc) <= MUC_PHAN_NHOM_TOI_DA:
            raise TuChoi(f"dự báo — hieu_nang_theo «{c}» có {len(muc)} mức trong dữ liệu phân tích; cần từ 2 đến "
                         f"{MUC_PHAN_NHOM_TOI_DA} mức (biến số thì khai biến phái sinh chia nhóm theo mốc SAP §7)")
        nhom: List[Dict[str, Any]] = []
        for m in muc:
            i = ma == m
            n, o, e = int(i.sum()), int(y[i].sum()), float(p[i].sum())
            mot: Dict[str, Any] = {"muc": m, "n": n, "n_bien_co": o}
            if o in (0, n):
                nhom.append({**mot, "ly_do": "không ai có kết cục" if o == 0 else "mọi người đều có kết cục"})
                continue
            se_oe = math.sqrt((1 - o / n) / o)
            doc = None
            try:
                g = sm.GLM(y[i], sm.add_constant(lp[i], has_constant="add"), family=sm.families.Binomial()).fit(
                    tol=1e-12, maxiter=200)
                b, (lo, hi) = float(g.params[1]), map(float, g.conf_int()[1])
                if g.converged and all(map(math.isfinite, (b, lo, hi))) and abs(b) <= 30:
                    doc = {"uoc_luong": b, "ci_95": [lo, hi]}
            except (np.linalg.LinAlgError, ValueError, IndexError, OverflowError):
                pass  # lp không đổi hoặc tách hoàn toàn trong nhóm ⇒ không có độ dốc, các chỉ số khác vẫn đúng
            nhom.append({**mot, "c_statistic": auc_mann_whitney([int(v) for v in y[i]], [float(v) for v in lp[i]]),
                         "do_doc": doc, "ty_so_o_e": o / e,
                         "ci_95_o_e": [o / e * math.exp(-Z * se_oe), o / e * math.exp(Z * se_oe)],
                         "brier": float(np.mean((y[i] - p[i]) ** 2))})
        do = [x for x in nhom if "c_statistic" in x]
        kq: Dict[str, Any] = {
            "bien": c, "trong_mo_hinh": any(b == c or b.startswith(f"{c}_") and b[len(c) + 1:] in muc for b in yeu_to),
            "n_thieu": int(sum(m is None for m in ma)), "nhom": nhom}
        if len(muc) == 2 and len(do) == 2:
            a, b = (x["c_statistic"] for x in do)
            h, se = b["auc"] - a["auc"], math.hypot(a["se_hanley_mcneil"], b["se_hanley_mcneil"])
            kq["hieu_c"] = {"muc": [do[1]["muc"], do[0]["muc"]], "uoc_luong": h, "ci_95": [h - Z * se, h + Z * se]}
        ra.append(kq)
    return ra


DU_BAO_TACH = ("dự báo — mô hình không hội tụ: một yếu tố dự báo tách hoàn toàn hoặc gần hoàn toàn người có và không "
               "có kết cục; gộp mức thưa hoặc dùng hồi quy phạt theo SAP")


def du_bao(hang: List[Dict[str, Any]], outcome: str, covariates: List[str], B: int = 0,
           hat_giong: int = HAT_GIONG_BOOT, nguong: Sequence[float] = (),
           phi_tuyen: Sequence[str] = (), theo_nhom: Sequence[str] = ()) -> Dict[str, Any]:
    """Mô hình dự báo logistic. `nguong` ⇒ thêm đường cong quyết định (lợi ích ròng của mô hình, của can thiệp tất cả)
    tại đúng dải ngưỡng SAP; `phi_tuyen` ⇒ thêm kiểm quan hệ tuyến tính bằng spline (24/12/2026); `theo_nhom` ⇒ thêm
    hiệu năng của chính mô hình này ở từng phân nhóm định trước (`hieu_nang_theo_nhom`)."""
    import bieu_do_chan_doan as CD  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415
    import statsmodels.api as sm  # noqa: PLC0415

    y = np.array(ma_01([r[outcome] for r in hang], outcome, "dự báo — kết cục"), dtype=float)
    if y.sum() in (0, len(y)):
        raise TuChoi(f"dự báo — kết cục «{outcome}» chỉ có một giá trị trong dữ liệu phân tích")
    X = sm.add_constant(np.array([[float(r[c]) for c in covariates] for r in hang]), has_constant="add")
    if np.linalg.matrix_rank(X) < X.shape[1]:  # 23/12/2026: trước đó KTC trống mà C-statistic vẫn được báo
        raise TuChoi("dự báo — ma trận yếu tố dự báo suy biến (một yếu tố là hằng số hoặc tổ hợp tuyến tính của các "
                     "yếu tố khác)")
    try:
        m = sm.Logit(y, X).fit(disp=0, maxiter=200, method="newton", tol=1e-12)
    except (np.linalg.LinAlgError, OverflowError) as e:
        raise TuChoi(DU_BAO_TACH) from e
    lp = diem_tuyen_tinh(X, m.params)
    p = 1 / (1 + np.exp(-lp))
    ci = m.conf_int()
    if not m.mle_retvals.get("converged", True) or not np.isfinite(ci).all() or np.max(np.abs(lp)) > 30:
        raise TuChoi(DU_BAO_TACH)
    he_so = [{"bien": ten, "beta": float(b), "or": float(math.exp(b)),
              "ci_95": [float(math.exp(lo)), float(math.exp(hi))], "p": float(pv)}
             for ten, b, (lo, hi), pv in zip(["(hằng số)", *covariates], m.params, ci, m.pvalues)]
    c = auc_mann_whitney([int(v) for v in y], [float(v) for v in p])
    ra = {"he_so": he_so, "c_statistic": c, "brier": float(np.mean((y - p) ** 2)), "n": int(len(y)),
          "n_bien_co": int(y.sum()), "epv": round(float(y.sum()) / max(1, len(covariates)), 2),
          "ghi_chu": "C-statistic trong mẫu (lạc quan)"}
    if nguong:
        d = CD.dca(y, {"m": p}, [float(v) for v in nguong])
        ra["duong_cong_quyet_dinh"] = {
            "nguong": d["nguong"], "can_thiep_tat_ca": d["tat_ca"], "mo_hinh": d["mo_hinh"]["m"],
            "so_duong_tinh": [int((p >= v).sum()) for v in d["nguong"]],
            "phuong_phap": "lợi ích ròng = TP/n − FP/n × pt/(1 − pt), dương tính khi nguy cơ ≥ ngưỡng (Vickers & Elkin "
                           "2006, PMID 17099194)"}
    if phi_tuyen:
        la = [b for b in phi_tuyen if b not in covariates]
        if la:
            raise TuChoi(f"dự báo — kiem_phi_tuyen nêu biến không có trong mô hình: {', '.join(la)}")
        ra["phi_tuyen"] = kiem_phi_tuyen(y, X, covariates, list(phi_tuyen), float(m.llf))
    if theo_nhom:
        ra["hieu_nang_theo_nhom"] = hieu_nang_theo_nhom(hang, y, lp, list(theo_nhom), covariates)
    if B:
        ra["bootstrap"] = bootstrap_lac_quan(y, X, int(B), int(hat_giong), [float(v) for v in nguong])
        ra["ghi_chu"] = (f"C-statistic trong mẫu (lạc quan) + hiệu chỉnh lạc quan bằng bootstrap {int(B)} lần "
                         "(Python; kiểm chéo bằng R cùng thuật toán + rms::validate)")
    return ra


def _o_rr(a: float, n1: float, c: float, n0: float):
    if min(a, c) == 0 or a == n1 or c == n0:
        a, c, n1, n0 = a + 0.5, c + 0.5, n1 + 1, n0 + 1
    return math.log((a / n1) / (c / n0)), 1 / a - 1 / n1 + 1 / c - 1 / n0


def _so_dem(v: Any) -> Any:
    """Số đếm chép từ dữ liệu khoá: giá trị nguyên ⇒ int (tóm tắt ghi «77», không «77.0» — G7 chép nguyên văn)."""
    f = float(v)
    return int(f) if f.is_integer() else f


def _ma_nhom(v: Any) -> str:
    """Mã phân nhóm dạng chuỗi, cùng khoá với nhãn lựa chọn của từ điển G5 (pandas đọc mã 2 thành 2.0)."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def rr_mantel_haenszel(tung: Sequence[Dict[str, Any]]) -> tuple:
    """(log RR gộp Mantel–Haenszel, sai số chuẩn Greenland–Robins) trên SỐ ĐẾM GỐC — không cộng 0,5 vào ô 0, như
    metafor::rma.mh và RevMan. Nghiên cứu không cho thông tin về RR (không ai, hoặc mọi người, có biến cố ở CẢ HAI
    nhánh) ⇒ TuChoi nêu tên: RevMan bỏ chúng khỏi phép gộp, bộ máy không tự bỏ — SAP phải định trước rồi lọc."""
    R = S = P = 0.0
    cam = []
    for t in tung:
        a, n1, c, n0 = (float(t[x]) for x in ("su_kien_can_thiep", "n_can_thiep", "su_kien_chung", "n_chung"))
        if (a == 0 and c == 0) or (a == n1 and c == n0):
            cam.append(t["nghien_cuu"])
        N = n1 + n0
        R, S = R + a * n0 / N, S + c * n1 / N
        P += (n1 * n0 * (a + c) - a * c * N) / N ** 2
    if cam:
        raise TuChoi("gộp Mantel–Haenszel kiểu RevMan — nghiên cứu không có biến cố nào, hoặc mọi người đều có biến "
                     f"cố, ở cả hai nhánh: {', '.join(map(str, cam))}. RevMan loại chúng khỏi phép gộp; bộ máy không "
                     "tự loại — SAP định trước cách xử lý rồi khai bộ lọc `loc`")
    if R <= 0 or S <= 0:
        raise TuChoi("gộp Mantel–Haenszel — một nhánh không có biến cố ở mọi nghiên cứu, RR gộp không xác định")
    return math.log(R / S), math.sqrt(P / (R * S))


def _gop_dl(tung: Sequence[Dict[str, Any]], cach_gop: Optional[str] = None) -> Dict[str, Any]:
    """DerSimonian–Laird + nghịch đảo phương sai trên log RR của các nghiên cứu (`log_rr`, `var`). k = 1 ⇒ τ² = 0, Q = 0
    (như metafor::rma). Trả cả μ, se ở thang log để phân nhóm kiểm định khác biệt giữa nhóm trên đúng các số này.

    `cach_gop="mantel_haenszel"` (23/12/2026, SAP định trước): hiệu ứng cố định là RR Mantel–Haenszel; Q = Σ wᵢ(yᵢ −
    ln RR_MH)² với wᵢ nghịch đảo phương sai; I², τ² (DerSimonian–Laird) lấy từ Q đó; hiệu ứng ngẫu nhiên vẫn gộp nghịch
    đảo phương sai với τ² mới — cách RevMan và meta::metabin(method.tau = "DL", Q.Cochrane = TRUE) tính.

    `reml` · `reml_hk` · `dl_hk` (24/12/2026, SAP định trước): τ² REML bằng đúng hàm của biểu đồ
    (`bieu_do_gop.tau2_reml`), I² khi đó suy từ τ² như metafor. Đuôi «hk»: SE nhân căn của Σ wᵢ(yᵢ − μ)²/(k − 1), KTC
    theo t với k − 1 bậc tự do. Bản Hartung–Knapp có thể HẸP hơn KTC thường khi các nghiên cứu gần nhau; khi đó ghi
    `hk_hep_hon` để bảng và bản thảo nói ra (Jackson 2017, PMID 28748567: luôn báo cùng KTC thường làm độ nhạy). k = 1
    không có bản Hartung–Knapp."""
    from scipy import stats  # noqa: PLC0415

    k = len(tung)
    w = [1 / t["var"] for t in tung]
    sw = sum(w)
    mh = rr_mantel_haenszel(tung) if cach_gop == "mantel_haenszel" else None
    tb_co_dinh = mh[0] if mh else sum(wi * t["log_rr"] for wi, t in zip(w, tung)) / sw
    q = 0.0 if mh and k == 1 else sum(wi * (t["log_rr"] - tb_co_dinh) ** 2 for wi, t in zip(w, tung))
    c = sw - sum(wi * wi for wi in w) / sw
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    i2 = (max(0.0, (q - (k - 1)) / q) * 100) if q > 0 else 0.0
    if cach_gop in CACH_GOP_REML and k > 1:
        import bieu_do_gop as GP  # noqa: PLC0415 — cùng một phép với biểu đồ rừng nên hình trùng bảng
        import numpy as np  # noqa: PLC0415

        y, v = (np.array([t[x] for t in tung]) for x in ("log_rr", "var"))
        tau2 = GP.tau2_reml(y, v, np.ones((k, 1)))
        i2 = 100 * tau2 / (tau2 + (k - 1) / c)
    ws = [1 / (t["var"] + tau2) for t in tung]
    sws = sum(ws)
    tb = sum(wi * t["log_rr"] for wi, t in zip(ws, tung)) / sws
    se, se_cd = math.sqrt(1 / sws), mh[1] if mh else math.sqrt(1 / sw)
    z, se_thuong, hk = Z, se, {}
    if cach_gop in CACH_GOP_HK and k > 1:
        he_so = math.sqrt(sum(wi * (t["log_rr"] - tb) ** 2 for wi, t in zip(ws, tung)) / (k - 1))
        if he_so <= 0:
            raise TuChoi("Hartung–Knapp: mọi nghiên cứu cho cùng một ước lượng nên sai số chuẩn bằng 0 — SAP định "
                         "trước cách xử lý, hoặc dùng KTC thường")
        se, z = se * he_so, float(stats.t.ppf(0.975, k - 1))
        hk = {"ci_95_thuong": [math.exp(tb - Z * se_thuong), math.exp(tb + Z * se_thuong)],
              "hk_he_so": he_so, "hk_df": k - 1, "hk_hep_hon": bool(z * se < Z * se_thuong)}
    # 24/12/2026: SAP §5 hứa khoảng dự báo 95% và kiểm định Q mà tóm tắt G6 không có — bản thảo hứa ở Phương pháp rồi im
    # ở Kết quả. t với k − 2 bậc tự do trên √(τ² + SE²) (Higgins 2009, PMID 19381330), cùng phép của `bieu_do_gop.gop`
    rong = float(stats.t.ppf(0.975, k - 2)) * math.sqrt(tau2 + se * se) if k >= 3 else None
    return {"rr_gop_ngau_nhien": math.exp(tb), "ci_95": [math.exp(tb - z * se), math.exp(tb + z * se)], **hk,
            "rr_gop_co_dinh": math.exp(tb_co_dinh), "ci_95_co_dinh": [math.exp(tb_co_dinh - Z * se_cd),
                                                                        math.exp(tb_co_dinh + Z * se_cd)],
            "khoang_du_bao_95": [math.exp(tb - rong), math.exp(tb + rong)] if rong is not None else None,
            "p_q": float(stats.chi2.sf(q, k - 1)) if k > 1 else None,
            "tau2": tau2, "q": q, "df": k - 1, "i2_pct": i2,
            "k": k, "log_rr_gop": tb, "se_log_rr_gop": se_thuong, "trong_so": [100 * wi / sws for wi in ws]}


#: SAP §5 của khuôn tổng quan («biểu đồ phễu + kiểm định Egger khi ≥ 10 nghiên cứu») = Cochrane Handbook 13.3.5.4
EGGER_K_TOI_THIEU = 10


def egger(yi: Sequence[float], vi: Sequence[float]) -> Dict[str, Any]:
    """Kiểm định Egger (Egger 1997, PMID 9310563): hồi quy có trọng số 1/vᵢ của log RR theo sai số chuẩn √vᵢ, kiểm hệ
    số của sai số chuẩn bằng t với k − 2 bậc tự do — cùng phép của metafor::regtest(model = "lm", predictor = "sei") và
    của biểu đồ phễu (`bieu_do_gop.egger`). Chạy khi k ≥ EGGER_K_TOI_THIEU; dưới ngưỡng ⇒ `da_chay` False kèm lý do."""
    from scipy import stats  # noqa: PLC0415

    k = len(yi)
    if k < EGGER_K_TOI_THIEU:
        return {"da_chay": False, "k": k, "nguong_k": EGGER_K_TOI_THIEU,
                "ly_do": f"k = {k} < {EGGER_K_TOI_THIEU} nghiên cứu — SAP §5 chỉ kiểm định Egger khi ≥ "
                         f"{EGGER_K_TOI_THIEU} nghiên cứu (kém lực khi ít hơn, Cochrane Handbook 13.3.5.4)"}
    x = [math.sqrt(v) for v in vi]
    w = [1 / v for v in vi]
    sw, swx, swy = sum(w), sum(a * b for a, b in zip(w, x)), sum(a * b for a, b in zip(w, yi))
    swxx, swxy = sum(a * b * b for a, b in zip(w, x)), sum(a * b * c for a, b, c in zip(w, x, yi))
    d = sw * swxx - swx * swx
    if d <= 1e-12 * sw * swxx:
        return {"da_chay": False, "k": k, "nguong_k": EGGER_K_TOI_THIEU,
                "ly_do": "mọi nghiên cứu cùng sai số chuẩn — không ước lượng được hồi quy Egger"}
    b1 = (sw * swxy - swx * swy) / d
    b0 = (swy - b1 * swx) / sw
    s2 = sum(wi * (y - b0 - b1 * xi) ** 2 for wi, xi, y in zip(w, x, yi)) / (k - 2)
    se_b1 = math.sqrt(s2 * sw / d)
    t = b1 / se_b1
    return {"da_chay": True, "k": k, "nguong_k": EGGER_K_TOI_THIEU, "he_so_bat_doi_xung": b1, "se": se_b1,
            "chan_hoi_quy": b0, "t": t, "df": k - 2, "p": float(2 * stats.t.sf(abs(t), k - 2)),
            "phuong_phap": "Egger: hồi quy có trọng số 1/v của log RR theo sai số chuẩn, kiểm định t (k − 2 bậc tự "
                           "do) hệ số của sai số chuẩn — metafor::regtest(model = \"lm\", predictor = \"sei\")"}


def khoa_ma_nhom(m: str) -> tuple:
    """Thứ tự phân nhóm: mã số theo giá trị (1, 2, …, 10), mã chữ sau — bảng §3b của G7 và forest cùng thứ tự."""
    return (0, float(m), m) if re.fullmatch(r"-?\d+(\.\d+)?", m) else (1, 0.0, m)


def phan_nhom_gop(tung: Sequence[Dict[str, Any]], bien: str, nhan_nhom: Optional[Dict[str, str]] = None,
                  cach_gop: Optional[str] = None) -> Dict[str, Any]:
    """Phân nhóm tiền định (SAP §7): gộp DL RIÊNG từng phân nhóm (τ² riêng, như RevMan và metafor fit từng tập con) rồi
    kiểm định khác biệt giữa nhóm Q = Σ w_g (μ_g − μ̄)², w_g = 1/se_g², df = G − 1 — tương đương metafor::rma(yi = μ_g,
    sei = se_g, method = "FE")$QE. Phân nhóm chỉ một nghiên cứu vẫn vào kiểm định bằng chính ước lượng của nó."""
    from scipy import stats  # noqa: PLC0415

    nhan_nhom = nhan_nhom or {}
    ma = sorted({t["nhom"] for t in tung}, key=khoa_ma_nhom)
    nhom = []
    for m in ma:
        con = [t for t in tung if t["nhom"] == m]
        g = _gop_dl(con, cach_gop)
        nhom.append({"ma": m, "nhan": nhan_nhom.get(m, m), "k": g["k"], "rr": g["rr_gop_ngau_nhien"],
                     "ci_95": g["ci_95"], "tau2": g["tau2"], "q": g["q"], "df": g["df"], "i2_pct": g["i2_pct"],
                     "log_rr": g["log_rr_gop"], "se_log_rr": g["se_log_rr_gop"],
                     "nghien_cuu": [t["nghien_cuu"] for t in con]})
    ra: Dict[str, Any] = {"bien": bien, "nhom": nhom, "so_nhom": len(nhom),
                          "phuong_phap": ("Gộp REML" if cach_gop in CACH_GOP_REML else "Gộp DerSimonian–Laird")
                                         + " riêng từng phân nhóm"
                                         + (" (KTC Hartung–Knapp cho phân nhóm từ hai nghiên cứu; kiểm định khác biệt "
                                            "dùng sai số chuẩn thường)" if cach_gop in CACH_GOP_HK else "")
                                         + (" (τ² từ Q quanh ước lượng Mantel–Haenszel của nhóm)"
                                            if cach_gop == "mantel_haenszel" else "")
                                         + "; kiểm định khác biệt giữa nhóm Q "
                                         "= Σ w_g (μ_g − μ̄)², w_g = 1/se_g², χ² với G − 1 bậc tự do"}
    if len(nhom) < 2:
        return ra | {"ly_do": "chỉ có một phân nhóm trong dữ liệu — không kiểm định khác biệt giữa nhóm"}
    wg = [1 / g["se_log_rr"] ** 2 for g in nhom]
    mbar = sum(w * g["log_rr"] for w, g in zip(wg, nhom)) / sum(wg)
    qb = sum(w * (g["log_rr"] - mbar) ** 2 for w, g in zip(wg, nhom))
    return ra | {"q_giua_nhom": qb, "df_giua_nhom": len(nhom) - 1,
                 "p_giua_nhom": float(stats.chi2.sf(qb, len(nhom) - 1))}


#: Ngưỡng diễn giải tỷ lệ phủ đã hiệu chỉnh (CCA, %) — Pieper D và cs. J Clin Epidemiol 2014;67(4):368-75 (PMID
#: 24581293): 0–5 nhẹ, 6–10 vừa, 11–15 cao, > 15 rất cao.
MUC_CCA = ((5.0, "nhẹ"), (10.0, "vừa"), (15.0, "cao"), (float("inf"), "rất cao"))


def chong_lan_tong_quan(hang: List[Dict[str, Any]], cot: Sequence[str]) -> Dict[str, Any]:
    """Mức chồng lấn nghiên cứu gốc giữa các tổng quan (tổng quan ô — PRIOR 2022 mục 9b, 17): ma trận trích dẫn là các
    cột 0/1 `cot` (mỗi cột một tổng quan, mỗi dòng một nghiên cứu gốc DUY NHẤT). CCA = (N − r) / (r·c − r) với N = tổng
    lượt đưa vào (tổng các ô = 1), r = số nghiên cứu gốc, c = số tổng quan (Pieper 2014, PMID 24581293). Nghiên cứu gốc
    không thuộc tổng quan nào là lỗi dữ liệu của tổng quan ô ⇒ TuChoi (không lặng lẽ đếm)."""
    cot = [str(x) for x in cot]
    if len(cot) < 2:
        raise TuChoi("cot_tong_quan cần ≥ 2 cột (mỗi cột một tổng quan) để đo chồng lấn")
    ma_tran = []
    for r in hang:
        dong = []
        for x in cot:
            v = _so_dem(r.get(x))
            if v not in (0, 1):
                raise TuChoi(f"cot_tong_quan «{x}» phải là 0/1 (gặp {r.get(x)!r})")
            dong.append(int(v))
        if not any(dong):
            raise TuChoi("có nghiên cứu gốc không thuộc tổng quan nào trong ma trận trích dẫn")
        ma_tran.append(dong)
    r_, c_ = len(ma_tran), len(cot)
    n_ = sum(sum(d) for d in ma_tran)
    if r_ < 2:
        raise TuChoi("đo chồng lấn cần ≥ 2 nghiên cứu gốc")
    cca = 100.0 * (n_ - r_) / (r_ * c_ - r_)
    muc = next(t for nguong, t in MUC_CCA if cca <= nguong)
    return {"so_tong_quan": c_, "so_nghien_cuu_goc": r_, "tong_luot_dua_vao": n_, "cca_pct": cca, "muc": muc,
            "theo_tong_quan": [{"cot": x, "so_nghien_cuu": sum(d[j] for d in ma_tran)} for j, x in enumerate(cot)],
            "cach_tinh": "CCA = (N − r) / (r·c − r); N tổng lượt đưa vào, r số nghiên cứu gốc, c số tổng quan",
            "nguon": "Pieper D và cs. J Clin Epidemiol 2014;67(4):368-75 (PMID 24581293)"}


#: câu «cách tính đã dùng» của khâu gộp — in ở bảng G6, tóm tắt và bản thảo
PHUONG_PHAP_GOP = {
    "nghich_dao": "DerSimonian–Laird (ngẫu nhiên) + nghịch đảo phương sai (cố định); RR, log",
    "mantel_haenszel": "Mantel–Haenszel (cố định, sai số chuẩn Greenland–Robins); Q, I² và τ² DerSimonian–Laird tính "
                       "quanh ước lượng Mantel–Haenszel như RevMan; ngẫu nhiên gộp nghịch đảo phương sai với τ² đó; "
                       "RR, log",
    "reml": "REML cho phương sai giữa các nghiên cứu (ngẫu nhiên) + nghịch đảo phương sai (cố định); I² tính từ τ²; "
            "RR, log",
    "reml_hk": "REML cho phương sai giữa các nghiên cứu, khoảng tin cậy Hartung–Knapp (phân phối t, bậc tự do bằng số "
               "nghiên cứu trừ một) + nghịch đảo phương sai (cố định); I² tính từ τ²; RR, log",
    "dl_hk": "DerSimonian–Laird, khoảng tin cậy Hartung–Knapp (phân phối t, bậc tự do bằng số nghiên cứu trừ một) + "
             "nghịch đảo phương sai (cố định); RR, log"}


def gop(hang: List[Dict[str, Any]], nhan: str, a: str, n1: str, c: str, n0: str, phan_nhom: Optional[str] = None,
        nhan_nhom: Optional[Dict[str, str]] = None, cot_tong_quan: Optional[Sequence[str]] = None,
        cach_gop: Optional[str] = None) -> Dict[str, Any]:
    if cach_gop not in (None, "", *CACH_GOP):
        raise TuChoi(f"cach_gop phải thuộc {list(CACH_GOP)}")
    tung = []
    for r in hang:
        yi, vi = _o_rr(float(r[a]), float(r[n1]), float(r[c]), float(r[n0]))
        tung.append({"nghien_cuu": str(r[nhan]), "log_rr": yi, "var": vi, "rr": math.exp(yi),
                     "ci_95": [math.exp(yi - Z * math.sqrt(vi)), math.exp(yi + Z * math.sqrt(vi))],
                     # 22/11/2026 (PRISMA 2020 mục 19): thống kê tóm tắt TỪNG NHÁNH của từng nghiên cứu — số chép
                     # nguyên từ dữ liệu khoá (trước chỉ có log RR/var); hiệu chỉnh 0,5 khi có ô 0 ghi rõ
                     "su_kien_can_thiep": _so_dem(r[a]), "n_can_thiep": _so_dem(r[n1]),
                     "su_kien_chung": _so_dem(r[c]), "n_chung": _so_dem(r[n0]),
                     "hieu_chinh_o_0": bool(min(float(r[a]), float(r[c])) == 0 or float(r[a]) == float(r[n1])
                                            or float(r[c]) == float(r[n0])),
                     **({"nhom": _ma_nhom(r[phan_nhom])} if phan_nhom else {})})
    k = len(tung)
    if k < 2:
        raise TuChoi("phân tích gộp cần ≥ 2 nghiên cứu")
    g = _gop_dl(tung, cach_gop)
    for t, wi in zip(tung, g.pop("trong_so")):
        t["trong_so_ngau_nhien_pct"] = wi
    tong = {x: _so_dem(sum(float(t[x]) for t in tung))
            for x in ("su_kien_can_thiep", "n_can_thiep", "su_kien_chung", "n_chung")}
    tong["nguoi"] = _so_dem(float(tong["n_can_thiep"]) + float(tong["n_chung"]))
    # Hiệu ứng tuyệt đối dự kiến của bảng tóm tắt phát hiện (GRADE, khuôn GRADEpro): nguy cơ nhóm chứng = tỷ lệ gộp thô
    # nhóm chứng; hiệu số trên 1000 người = 1000 · nguy cơ chứng · (RR − 1), KTC từ KTC của RR gộp ngẫu nhiên.
    ncc = float(tong["su_kien_chung"]) / float(tong["n_chung"])
    rr, (lo, hi) = g["rr_gop_ngau_nhien"], g["ci_95"]
    ra = {**{x: v for x, v in g.items() if x not in ("log_rr_gop", "se_log_rr_gop")},
          "phuong_phap": PHUONG_PHAP_GOP[cach_gop or "nghich_dao"],
          **({"cach_gop": cach_gop} if cach_gop not in (None, "", "nghich_dao") else {}),
          "tung_nghien_cuu": tung, "tong": tong,
          "hieu_ung_tuyet_doi": {"nguy_co_nhom_chung": ncc, "bien_co_chung_moi_1000": 1000 * ncc,
                                 "bien_co_can_thiep_moi_1000": 1000 * ncc * rr,
                                 "hieu_so_moi_1000": 1000 * ncc * (rr - 1),
                                 "ci_95_hieu_so_moi_1000": [1000 * ncc * (lo - 1), 1000 * ncc * (hi - 1)],
                                 "cach_tinh": "nguy cơ nhóm chứng = tổng biến cố / tổng người nhánh chứng; hiệu số = "
                                              "1000 × nguy cơ chứng × (RR gộp ngẫu nhiên − 1), KTC theo KTC của RR"},
          "egger": egger([t["log_rr"] for t in tung], [t["var"] for t in tung])}
    if phan_nhom:
        ra["phan_nhom"] = phan_nhom_gop(tung, phan_nhom, nhan_nhom, cach_gop)
    if cot_tong_quan:
        ra["chong_lan"] = chong_lan_tong_quan(hang, cot_tong_quan)
    return ra


#: dấu ngăn các chủ đề của MỘT bản gỡ băng trong ô dữ liệu (24/12/2026)
NGAN_CHU_DE = "|"


def tach_chu_de(o: Any) -> List[str]:
    """Các chủ đề của một bản gỡ băng, bỏ lặp, giữ thứ tự ghi. Một cuộc phỏng vấn thường nói tới nhiều chủ đề; bản cũ
    coi cả ô là một chủ đề nên «A | B» thành chủ đề thứ ba."""
    return list(dict.fromkeys(x.strip() for x in str(o or "").split(NGAN_CHU_DE) if x.strip()))


def dong_thuan_hai_nguoi(hang: List[Dict[str, Any]], a: str, b: str) -> Dict[str, Any]:
    """Kappa Cohen giữa hai người mã hoá trên các bản có CẢ HAI mã — dùng `phan_tich_sap_bo_sung._kappa` (một công thức
    kappa cho mọi đường G6). Có bản mang nhiều chủ đề (24/12/2026) ⇒ đơn vị là từng quyết định «bản gỡ băng × chủ đề»
    (có/không gán), vì hai danh sách chủ đề trùng một phần không phải là lệch hoàn toàn."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    cap = [(str(r.get(a) or "").strip(), str(r.get(b) or "").strip()) for r in hang]
    cap = [(x, y) for x, y in cap if x and y]
    if any(NGAN_CHU_DE in x or NGAN_CHU_DE in y for x, y in cap):
        doi = [(set(tach_chu_de(x)), set(tach_chu_de(y))) for x, y in cap]
        ten = sorted(set().union(*(x | y for x, y in doi)))
        qd = [("1" if t in x else "0", "1" if t in y else "0") for x, y in doi for t in ten]
        return {"cot_nguoi_1": a, "cot_nguoi_2": b, "n_ban": len(cap), "n_cap": len(qd),
                "n_trung": sum(1 for x, y in qd if x == y), "ty_le_trung": sum(1 for x, y in qd if x == y) / len(qd),
                "kappa": PSB._kappa([x for x, _ in qd], [y for _, y in qd]), "don_vi": "ban_x_chu_de",
                "cach_tinh": "kappa Cohen trên từng quyết định có/không gán của mỗi chủ đề ở mỗi bản gỡ băng"}
    k = PSB._kappa([x for x, _ in cap], [y for _, y in cap]) if cap else None
    return {"cot_nguoi_1": a, "cot_nguoi_2": b, "n_cap": len(cap), "n_trung": sum(1 for x, y in cap if x == y),
            "ty_le_trung": (sum(1 for x, y in cap if x == y) / len(cap)) if cap else None, "kappa": k,
            "cach_tinh": "kappa Cohen trên các bản có mã của cả hai người (một mã chính mỗi bản)"}


def chuoi_thoi_gian(hang: List[Dict[str, Any]], outcome: str, thoi_diem: str, sau_can_thiep: str) -> Dict[str, Any]:
    """Hồi quy phân đoạn của chuỗi thời gian ngắt quãng (Bernal 2017, PMID 27283160): Y = β0 + β1·t + β2·X +
    β3·(t − t₁)·X + ε, ε AR(1); ước lượng REML, bậc tự do Satterthwaite sàn 2 (Turner 2021, PMID 34454418) bằng ĐÚNG hàm
    `hoi_quy_phan_doan.hoi_quy_phan_doan` mà bộ tính cỡ mẫu G3 dùng.

    Dữ liệu: MỘT dòng mỗi thời điểm của chuỗi tổng hợp. Từ chối (TuChoi, không đoán) khi: giá trị không phải số; cột
    giai đoạn khác 0/1; hai dòng cùng thời điểm; thời điểm không cách đều (AR(1) giả định khoảng đo bằng nhau); giai
    đoạn không liền mạch (0…0 rồi 1…1); dưới 3 điểm mỗi giai đoạn (EPOC). Độ dốc tính trên MỘT khoảng đo."""
    import hoi_quy_phan_doan as H  # noqa: PLC0415

    dong = []
    for i, r in enumerate(hang, 1):
        try:
            t, x, y = float(r[thoi_diem]), float(r[sau_can_thiep]), float(r[outcome])
        except (TypeError, ValueError) as e:
            raise TuChoi(f"chuỗi thời gian — dòng {i}: «{thoi_diem}», «{sau_can_thiep}», «{outcome}» phải là số "
                         f"({e})") from e
        if x not in (0.0, 1.0):
            raise TuChoi(f"chuỗi thời gian — «{sau_can_thiep}» phải là 0 (trước) hoặc 1 (sau can thiệp); dòng {i} = "
                         f"{x:g}")
        dong.append((t, int(x), y))
    dong.sort()
    tg = [d[0] for d in dong]
    trung = sorted({a for a, b in zip(tg, tg[1:]) if a == b})
    if trung:
        raise TuChoi(f"chuỗi thời gian — nhiều dòng cùng thời điểm ({', '.join(f'{v:g}' for v in trung[:5])}): chuỗi "
                     "tổng hợp có MỘT giá trị mỗi thời điểm")
    kc = [b - a for a, b in zip(tg, tg[1:])]
    if kc and max(kc) - min(kc) > DUNG_SAI_KHOANG * max(1.0, abs(max(kc))):
        raise TuChoi(f"chuỗi thời gian — thời điểm không cách đều (khoảng {min(kc):g} đến {max(kc):g} đơn vị "
                     f"«{thoi_diem}»): sai số AR(1) giả định các điểm cách đều")
    xs = [d[1] for d in dong]
    if xs != sorted(xs):
        raise TuChoi(f"chuỗi thời gian — «{sau_can_thiep}» phải liền mạch theo thời gian (mọi điểm 0 rồi mọi điểm 1); "
                     "có điểm trước can thiệp nằm sau điểm can thiệp đầu tiên")
    n_truoc = xs.count(0)
    try:
        kq = H.hoi_quy_phan_doan([d[2] for d in dong], n_truoc)
    except ValueError as e:
        raise TuChoi(f"chuỗi thời gian — {n_truoc} điểm trước + {len(xs) - n_truoc} điểm sau: {e}") from e
    # trung bình ± SD từng giai đoạn: mức nền để người đọc đặt mức thay đổi vào (25/12/2026)
    mo_ta = {f"{ten}_{g}": tinh([d[2] for d in ds]) for g, ds in (("truoc", dong[:n_truoc]), ("sau", dong[n_truoc:]))
             for ten, tinh in (("tb", statistics.fmean), ("sd", statistics.stdev))}
    san = [k for k in ("muc", "doc", "doc_truoc", "doc_sau") if not kq[k]["df_tho"] >= H.SAN_DF]
    canh_bao = []
    if len(dong) < H.SO_DIEM_TONG_CANH_BAO:
        canh_bao.append(f"chuỗi chỉ có {len(dong)} điểm (< {H.SO_DIEM_TONG_CANH_BAO}) — ước lượng ρ kém chính xác, "
                        "KTC rộng (Turner 2021)")
    if san:
        canh_bao.append("bậc tự do Satterthwaite dưới 2 đã thay bằng 2 (Turner 2021) cho: " + ", ".join(san))
    if abs(kq["rho"]) >= 0.95:
        canh_bao.append(f"ρ ước lượng = {kq['rho']:.3f} sát biên — kiểm tra xu hướng/mùa vụ chưa mô hình hoá")
    return {**kq, **mo_ta, "n": len(dong), "khoang_cach": kc[0] if kc else None, "don_vi_thoi_gian": thoi_diem,
            "thoi_diem_dau": tg[0], "thoi_diem_can_thiep": tg[n_truoc], "thoi_diem_cuoi": tg[-1],
            "san_df": san, "canh_bao": canh_bao,
            "phuong_phap": ("hồi quy phân đoạn; REML với sai số tự tương quan bậc 1 (Prais–Winsten); bậc tự do "
                            "Satterthwaite, sàn 2"),
            "nguon": ["Bernal JL và cs. Int J Epidemiol 2017 (PMID 27283160)",
                      "Turner SL và cs. BMC Med Res Methodol 2021;21:181 (PMID 34454418)"]}


def kc_newcombe_ghep_cap(a: int, b: int, c: int, d: int, hieu_chinh_phi: bool = True) -> Dict[str, Any]:
    """KTC 95% của hiệu hai tỷ lệ GHÉP CẶP θ = p₁ − p₂, p₁ = (a + b)/n, p₂ = (a + c)/n — «square-and-add» của Newcombe
    (Stat Med 1998, PMID 9839354, phương pháp 10): hai khoảng Wilson của từng tỷ lệ biên ghép theo hệ số tương quan cặp
    φ. φ có HIỆU CHỈNH của Newcombe: B = ad − bc; B > n/2 ⇒ C = B − n/2; 0 ≤ B ≤ n/2 ⇒ C = 0; B < 0 ⇒ C = B;
    φ = C/√A với A = (a+b)(c+d)(a+c)(b+d), A = 0 ⇒ φ = 0. Đối chiếu 05/12/2026 với số in của ratesci
    (MOVER-NW, ô 1/1/7/12 ⇒ −0,5069 đến −0,0256) và CAMIS (ô 20/15/6/5 ⇒ 0,0026 đến 0,3699).
    `hieu_chinh_phi=False` chỉ để KIỂM nhánh φ (φ thô = B/√A — MOVER-W của ratesci: −0,5017 đến −0,0361);
    phân tích G6 luôn dùng φ có hiệu chỉnh."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    tich = (a + b) * (c + d) * (a + c) * (b + d)
    if tich == 0:
        phi = 0.0
    else:
        bb = a * d - b * c
        if not hieu_chinh_phi:
            phi = bb / math.sqrt(tich)
        else:
            phi = (bb - n / 2 if bb > n / 2 else 0.0 if bb >= 0 else bb) / math.sqrt(tich)
    th = p1 - p2
    duoi = th - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    tren = th + math.sqrt(max(0.0, (p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2))
    return {"hieu": th, "ci_95": [duoi, tren], "phi": phi}


def truoc_sau(hang: List[Dict[str, Any]], truoc: str, sau: str, kieu_ket_cuc: Optional[str] = None) -> Dict[str, Any]:
    """Trước–sau GHÉP CẶP (cùng người đo hai lần; một dòng mỗi người). Liên tục: t ghép cặp trên hiệu d = sau − trước.
    Nhị phân 0/1: hiệu tỷ lệ sau − trước + KTC Newcombe (`kc_newcombe_ghep_cap`), McNemar tiệm cận
    (χ² = (b − c)²/(b + c), không hiệu chỉnh liên tục) là kiểm định chính, mid-p là độ nhạy (Fagerland 2013,
    PMID 23848987). Từ chối (TuChoi, không đoán) khi: giá trị không phải số; nhị phân mà không phải 0/1; dưới
    2 cặp; liên tục mà mọi hiệu bằng nhau."""
    from scipy import stats  # noqa: PLC0415

    kieu = kieu_ket_cuc or "lien_tuc"
    if kieu not in KIEU_KET_CUC_TS:
        raise TuChoi(f"trước–sau — kieu_ket_cuc phải thuộc {list(KIEU_KET_CUC_TS)}")
    cap = []
    for i, r in enumerate(hang, 1):
        try:
            x, y = float(r[truoc]), float(r[sau])
        except (TypeError, ValueError) as e:
            raise TuChoi(f"trước–sau — dòng {i}: «{truoc}», «{sau}» phải là số ({e})") from e
        if kieu == "nhi_phan" and (x not in (0.0, 1.0) or y not in (0.0, 1.0)):
            raise TuChoi(f"trước–sau nhị phân — «{truoc}»/«{sau}» phải là 0 hoặc 1; dòng {i} = {x:g}/{y:g}")
        cap.append((x, y))
    n = len(cap)
    if n < 2:
        raise TuChoi(f"trước–sau — chỉ có {n} cặp đủ hai lần đo (cần ≥ 2)")
    ra: Dict[str, Any] = {"kieu_ket_cuc": kieu, "n": n, "cot_truoc": truoc, "cot_sau": sau,
                          "nguon": list(NGUON_TS[kieu]), "canh_bao": []}
    if kieu == "lien_tuc":
        d = [y - x for x, y in cap]
        tb = sum(d) / n
        sd = math.sqrt(sum((v - tb) ** 2 for v in d) / (n - 1))
        if sd == 0:
            raise TuChoi("trước–sau — mọi hiệu sau − trước bằng nhau (độ lệch chuẩn của hiệu = 0): phép thử t ghép cặp "
                         "không xác định")
        se, df = sd / math.sqrt(n), n - 1
        t = tb / se
        q = float(stats.t.ppf(0.975, df))
        xs, ys = [c[0] for c in cap], [c[1] for c in cap]
        mx, my = sum(xs) / n, sum(ys) / n
        sx = math.sqrt(sum((v - mx) ** 2 for v in xs) / (n - 1))
        sy = math.sqrt(sum((v - my) ** 2 for v in ys) / (n - 1))
        r_ = (sum((a - mx) * (b - my) for a, b in cap) / ((n - 1) * sx * sy)) if sx > 0 and sy > 0 else None
        # 05/12/2026 (CI #529 — G6-AUTO-15): giả định của t ghép cặp là HIỆU sau − trước phân phối chuẩn; kiểm theo
        # cùng quy ước `run_stats_analysis.detect_normality` (Shapiro–Wilk n < 50, D'Agostino–Pearson n ≥ 50).
        # Dưới 3 cặp Shapiro–Wilk không xác định ⇒ không ghi (cổng báo «chưa đo được», không bao giờ đạt).
        chuan_hieu = None
        if n >= 3:
            phep, kq_c = (("Shapiro–Wilk", stats.shapiro(d[:5000])) if n < 50
                          else ("D'Agostino–Pearson", stats.normaltest(d)))
            chuan_hieu = {"phep": phep, "p": float(kq_c[1])}
        return ra | {"tb_truoc": mx, "tb_sau": my, "sd_truoc": sx, "sd_sau": sy, "hieu_tb": tb, "sd_hieu": sd,
                     "se": se, "t": t, "df": df, "p": float(2 * stats.t.sf(abs(t), df)),
                     "ci_95": [tb - q * se, tb + q * se], "tuong_quan": r_, "d_z": tb / sd, "chuan_hieu": chuan_hieu,
                     "phuong_phap": "phép thử t ghép cặp; hiệu trung bình sau − trước, KTC 95% theo t (df = n − 1)"}
    a = sum(1 for x, y in cap if x == 1 and y == 1)
    b = sum(1 for x, y in cap if x == 1 and y == 0)  # trước dương → sau âm
    c = sum(1 for x, y in cap if x == 0 and y == 1)  # trước âm → sau dương
    dd = n - a - b - c
    kc = kc_newcombe_ghep_cap(a, c, b, dd)  # p₁ = tỷ lệ SAU = (a + c)/n, p₂ = tỷ lệ TRƯỚC = (a + b)/n
    lech = b + c
    if lech:
        chi2 = (b - c) ** 2 / lech
        p = float(stats.chi2.sf(chi2, 1))
        m = min(b, c)
        p_mid = min(1.0, float(2 * (stats.binom.cdf(m, lech, 0.5) - 0.5 * stats.binom.pmf(m, lech, 0.5))))
    else:
        chi2 = p = p_mid = None
        ra["canh_bao"].append("không có cặp bất tương hợp (b + c = 0) — McNemar không kiểm định được")
    return ra | {"bang_cap": {"ca_hai_duong": a, "truoc_duong_sau_am": b, "truoc_am_sau_duong": c,
                              "ca_hai_am": dd},
                 "ty_le_truoc": (a + b) / n, "ty_le_sau": (a + c) / n, "hieu_ty_le": kc["hieu"], "ci_95": kc["ci_95"],
                 "phi_hieu_chinh": kc["phi"], "chi2": chi2, "p": p, "p_mid": p_mid,
                 "phuong_phap": ("hiệu hai tỷ lệ ghép cặp (sau − trước), KTC 95% square-and-add của Newcombe (phương "
                                 "pháp 10); McNemar tiệm cận không hiệu chỉnh liên tục, McNemar mid-p (độ nhạy)")}


def do_lap(hang: List[Dict[str, Any]], outcome: str, ma_nguoi: str, thoi_diem: str, nhom: Optional[str] = None,
           mo_hinh_do_lap: Optional[str] = None, kieu_ket_cuc: Optional[str] = None) -> Dict[str, Any]:
    """Đo lặp dạng dài — ĐÚNG hàm `mo_hinh_do_lap.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒ TuChoi."""
    import mo_hinh_do_lap as MDL  # noqa: PLC0415

    try:
        return MDL.phan_tich(hang, outcome, ma_nguoi, thoi_diem, nhom, mo_hinh_do_lap, kieu_ket_cuc)
    except MDL.TuChoi as e:
        raise TuChoi(str(e)) from e


def canh_tranh(hang: List[Dict[str, Any]], thoi_gian: str, su_kien: str, nhom: str,
               covariates: Optional[List[str]] = None, moc_cif: Optional[List[float]] = None) -> Dict[str, Any]:
    """Nguy cơ cạnh tranh — ĐÚNG hàm `mo_hinh_canh_tranh.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒ TuChoi."""
    import mo_hinh_canh_tranh as MCT  # noqa: PLC0415

    try:
        return MCT.phan_tich(hang, thoi_gian, su_kien, nhom, covariates, moc_cif)
    except MCT.TuChoi as e:
        raise TuChoi(str(e)) from e


def ca_thuan_tap(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Ca–thuần tập — ĐÚNG hàm `mo_hinh_ca_thuan_tap.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒ TuChoi."""
    import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

    try:
        return MCTT.phan_tich(hang, ts["thoi_gian"], ts["bien_co"], ts["tieu_thuan_tap"], ts["nhom"], ts["n_thuan_tap"],
                              list(ts.get("covariates") or []), ts.get("phuong_phap_chinh") or None)
    except MCTT.TuChoi as e:
        raise TuChoi(str(e)) from e


def sccs(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Chuỗi ca tự đối chứng — ĐÚNG hàm `mo_hinh_sccs.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒ TuChoi."""
    import mo_hinh_sccs as MSC  # noqa: PLC0415

    try:
        return MSC.phan_tich(hang, ts["quan_sat"], ts["bien_co"], ts["phoi_nhiem"], ts["cua_so_dau"],
                             ts["cua_so_cuoi"], ts.get("cua_so_truoc") or 0)
    except MSC.TuChoi as e:
        raise TuChoi(str(e)) from e


def sinh_thai(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Nghiên cứu sinh thái — ĐÚNG hàm `mo_hinh_sinh_thai.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒
    TuChoi."""
    import mo_hinh_sinh_thai as MST  # noqa: PLC0415

    try:
        return MST.phan_tich(hang, ts["outcome"], ts["ky_vong"], ts["phoi_nhiem"], ts["delta"],
                             list(ts.get("covariates") or []))
    except MST.TuChoi as e:
        raise TuChoi(str(e)) from e


def di_truyen(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Liên quan di truyền — ĐÚNG hàm `mo_hinh_lien_quan_di_truyen.phan_tich` (một nguồn sự thật); lỗi dữ
    liệu/đặc tả ⇒ TuChoi."""
    import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

    try:
        return MLDT.phan_tich(hang, ts["nhom"], ts["kieu_gen"], list(ts.get("covariates") or []))
    except MLDT.TuChoi as e:
        raise TuChoi(str(e)) from e


def giai_thua(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Thử nghiệm giai thừa 2 × 2 — ĐÚNG hàm `mo_hinh_giai_thua.phan_tich` (một nguồn sự thật); lỗi dữ liệu/đặc tả ⇒
    TuChoi."""
    import mo_hinh_giai_thua as MGT  # noqa: PLC0415

    try:
        return MGT.phan_tich(hang, ts["outcome"], ts["yeu_to_a"], ts["yeu_to_b"], list(ts.get("covariates") or []))
    except MGT.TuChoi as e:
        raise TuChoi(str(e)) from e


def diem_xu_huong(hang: List[Dict[str, Any]], outcome: str, nhom: str, covariates: List[str],
                  kieu_ket_cuc: Optional[str] = None, uoc_luong: Optional[str] = None) -> Dict[str, Any]:
    """Điểm xu hướng (IPTW) — ĐÚNG hàm `mo_hinh_diem_xu_huong.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

    try:
        return MDX.phan_tich(hang, outcome, nhom, covariates, kieu_ket_cuc, uoc_luong)
    except MDX.TuChoi as e:
        raise TuChoi(str(e)) from e


def nhi_thuc_am(hang: List[Dict[str, Any]], outcome: str, nhom: str, covariates: List[str],
                thoi_gian_phoi_nhiem: Optional[str] = None) -> Dict[str, Any]:
    """Kết cục đếm (nhị thức âm) — ĐÚNG hàm `mo_hinh_nhi_thuc_am.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_nhi_thuc_am as MNA  # noqa: PLC0415

    try:
        return MNA.phan_tich(hang, outcome, nhom, covariates, thoi_gian_phoi_nhiem)
    except MNA.TuChoi as e:
        raise TuChoi(str(e)) from e


def dong_thuan(hang: List[Dict[str, Any]], phuong_phap_a: str, phuong_phap_b: str,
               nguong_lam_sang: Optional[float] = None) -> Dict[str, Any]:
    """Đồng thuận hai phương pháp đo — ĐÚNG hàm `mo_hinh_dong_thuan.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_dong_thuan as MDT  # noqa: PLC0415

    try:
        return MDT.phan_tich(hang, phuong_phap_a, phuong_phap_b, nguong_lam_sang)
    except MDT.TuChoi as e:
        raise TuChoi(str(e)) from e


def mot_nhanh(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Thử nghiệm một nhánh — ĐÚNG hàm `mo_hinh_mot_nhanh.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi.

    `p0` bắt buộc (SAP định trước); bốn tham số Simon khai đủ hoặc không khai (bộ máy tự chặn khai thiếu)."""
    import mo_hinh_mot_nhanh as MMN  # noqa: PLC0415

    if ts.get("p0") in (None, ""):
        raise TuChoi("mot_nhanh: thiếu --p0 (tỷ lệ đáp ứng không chấp nhận, định trước ở SAP)")
    so = {k: (None if ts.get(k) in (None, "") else int(ts[k])) for k in ("n1", "r1", "n_ke_hoach", "r")}
    try:
        return MMN.phan_tich(hang, ts["outcome"], float(ts["p0"]), giai_doan=ts.get("giai_doan") or None, **so)
    except MMN.TuChoi as e:
        raise TuChoi(str(e)) from e


def mr(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Ngẫu nhiên Mendel hai mẫu — ĐÚNG hàm `mo_hinh_mr.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_mr as MMR  # noqa: PLC0415

    try:
        return MMR.phan_tich(hang, ts["snp"], ts["beta_x"], ts["se_x"], ts["beta_y"], ts["se_y"],
                             so_lan_bootstrap=ts.get("so_lan_bootstrap"), hat_giong=ts.get("hat_giong"),
                             eaf=ts.get("eaf") or None)
    except MMR.TuChoi as e:
        raise TuChoi(str(e)) from e


def ban_do(hang: List[Dict[str, Any]], ts: Dict[str, Any], nhan: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Bản đồ chứng cứ — ĐÚNG hàm `mo_hinh_ban_do.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi. `nhan`: {biến: {mã:
    nhãn}} của từ điển (chỉ để trình bày)."""
    import mo_hinh_ban_do as MBD  # noqa: PLC0415

    nhan = nhan or {}
    try:
        return MBD.phan_tich(hang, ts["cot"], ts.get("cot_cheo") or None, nhan.get(str(ts["cot"])),
                             nhan.get(str(ts.get("cot_cheo"))) if ts.get("cot_cheo") else None)
    except MBD.TuChoi as e:
        raise TuChoi(str(e)) from e


def gop_mang_luoi(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Gộp mạng lưới — ĐÚNG hàm `mo_hinh_gop_mang_luoi.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

    try:
        return MNM.phan_tich(hang, ts)
    except MNM.TuChoi as e:
        raise TuChoi(str(e)) from e


def n_cua_1(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Loạt thử nghiệm N-of-1 — ĐÚNG hàm `mo_hinh_n_cua_1.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

    try:
        return MN1.phan_tich(hang, list(ts["cot_chu_ky"]), ts.get("nhan_nguoi") or None)
    except MN1.TuChoi as e:
        raise TuChoi(str(e)) from e


def mo_ta_ca(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Báo cáo ca — ĐÚNG hàm `mo_hinh_mo_ta_ca.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

    try:
        return MTC.phan_tich(hang, list(ts["cot_moc"]), list(ts["ngay_moc"]), list(ts.get("cot_phu") or []))
    except MTC.TuChoi as e:
        raise TuChoi(str(e)) from e


def delphi(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> Dict[str, Any]:
    """Đồng thuận Delphi — ĐÚNG hàm `mo_hinh_delphi.phan_tich` (một nguồn sự thật); lỗi ⇒ TuChoi."""
    import mo_hinh_delphi as MDP  # noqa: PLC0415

    try:
        return MDP.phan_tich(hang, list(ts["cot_muc"]), ts["so_vong"], ts.get("nguong_dong_thuan") or 0.75,
                             ts.get("n_moi"))
    except MDP.TuChoi as e:
        raise TuChoi(str(e)) from e


def dinh_tinh(hang: List[Dict[str, Any]], chu_de: str, chu_de_nguoi_2: Optional[str] = None) -> Dict[str, Any]:
    dem: Dict[str, int] = {}
    n = 0  # 24/12/2026: số BẢN GỠ BĂNG có mã, không phải tổng số lần gán chủ đề
    for r in hang:
        ds = tach_chu_de(r.get(chu_de))
        n += bool(ds)
        for v in ds:
            dem[v] = dem.get(v, 0) + 1
    return {"n_ban_go_bang": n, "so_chu_de": len(dem),
            "chu_de": [{"chu_de": k, "n": v, "pct": 100 * v / n, "ty_le": v / n, "ci_95_wilson": wilson(v, n)}
                       for k, v in sorted(dem.items(), key=lambda x: -x[1])],
            "ghi_chu": "Tần suất mô tả các mã đã gán — không thay phân tích chủ đề của nhóm nghiên cứu (COREQ/SRQR)",
            **({"dong_thuan_hai_nguoi": dong_thuan_hai_nguoi(hang, chu_de, chu_de_nguoi_2)} if chu_de_nguoi_2 else {})}


def _phan_vi(xs: Sequence[float], q: float) -> float:
    """Phân vị kiểu 7 (nội suy tuyến tính — mặc định của R `quantile`)."""
    s = sorted(xs)
    h = (len(s) - 1) * q
    lo = math.floor(h)
    return s[lo] + (h - lo) * (s[min(lo + 1, len(s) - 1)] - s[lo])


def kinh_te(hang: List[Dict[str, Any]], nhom: str, chi_phi: str, hieu_qua: str, wtp: float,
            so_lap: int = SO_LAP_KT, hat_giong: int = HAT_GIONG_KT, tra_lap: bool = False) -> Dict[str, Any]:
    """CEA đi kèm thử nghiệm: nhánh 1 = can thiệp, 0 = so sánh. ICER = ΔC/ΔE (đơn vị tiền trên một đơn vị hiệu quả).
    Bất định: bootstrap phân tầng (lấy lại có hoàn lại TRONG từng nhánh), KTC phân vị; CEAC = tỷ lệ lần lặp có
    NMB = λ·ΔE − ΔC > 0 — KHÔNG phải xác suất Bayes, là tần suất trong mẫu bootstrap."""
    import random  # noqa: PLC0415

    import health_econ_calc as HEC  # noqa: PLC0415

    if wtp is None or float(wtp) < 0:
        raise TuChoi("ngưỡng WTP phải là số không âm (SAP khai)")
    c = {g: [float(r[chi_phi]) for r in hang if int(float(r[nhom])) == g] for g in (0, 1)}
    e = {g: [float(r[hieu_qua]) for r in hang if int(float(r[nhom])) == g] for g in (0, 1)}
    if min(len(c[0]), len(c[1])) < 2:
        raise TuChoi("cần ≥ 2 người mỗi nhánh (nhóm mã 0/1)")
    tb = {k: {g: sum(v[g]) / len(v[g]) for g in (0, 1)} for k, v in (("c", c), ("e", e))}
    co_so = HEC.icer(tb["c"][0], tb["e"][0], tb["c"][1], tb["e"][1], wtp=float(wtp))
    rng = random.Random(hat_giong)
    n0, n1 = len(c[0]), len(c[1])
    lap = []
    for _ in range(so_lap):
        i1 = [rng.randrange(n1) for _ in range(n1)]
        i0 = [rng.randrange(n0) for _ in range(n0)]
        dc = sum(c[1][i] for i in i1) / n1 - sum(c[0][i] for i in i0) / n0
        de = sum(e[1][i] for i in i1) / n1 - sum(e[0][i] for i in i0) / n0
        lap.append((dc, de))
    goc = {"dong_bac": sum(dc > 0 and de > 0 for dc, de in lap), "dong_nam": sum(dc <= 0 and de > 0 for dc, de in lap),
           "tay_bac": sum(dc > 0 and de <= 0 for dc, de in lap), "tay_nam": sum(dc <= 0 and de <= 0 for dc, de in lap)}
    nmb = [float(wtp) * de - dc for dc, de in lap]
    ceac = [{"boi_so": b, "wtp": b * float(wtp), "ty_le_chi_phi_hieu_qua": sum(b * float(wtp) * de - dc > 0
                                                                              for dc, de in lap) / so_lap}
            for b in BOI_SO_WTP]
    return {"n": {"can_thiep": n1, "so_sanh": n0},
            "chi_phi_tb": {"can_thiep": tb["c"][1], "so_sanh": tb["c"][0]},
            "hieu_qua_tb": {"can_thiep": tb["e"][1], "so_sanh": tb["e"][0]},
            "delta_c": co_so["delta_cost"], "delta_e": co_so["delta_effect"], "icer": co_so["icer"],
            "goc_phan_tu": co_so["quadrant"], "nguong_wtp": float(wtp),
            "nmb_tai_wtp": co_so["nmb_incremental_at_wtp"],
            "ci_95_delta_c": [_phan_vi([x[0] for x in lap], 0.025), _phan_vi([x[0] for x in lap], 0.975)],
            "ci_95_delta_e": [_phan_vi([x[1] for x in lap], 0.025), _phan_vi([x[1] for x in lap], 0.975)],
            "ci_95_nmb": [_phan_vi(nmb, 0.025), _phan_vi(nmb, 0.975)],
            "mat_phang_bootstrap_pct": {k: 100 * v / so_lap for k, v in goc.items()}, "ceac": ceac,
            "bootstrap": {"so_lap": so_lap, "hat_giong": hat_giong, "kieu": "phi tham số, phân tầng theo nhánh"},
            **({"lap": lap} if tra_lap else {}),  # 21/11/2026: hinh_g6 vẽ mặt phẳng CE từ CÙNG các lần lặp
            "chuan_bao_cao": "CHEERS 2022 (PMID 35017145)",
            "ghi_chu": "CEAC là tần suất NMB > 0 trong mẫu bootstrap — không phải xác suất Bayes; ICER âm phải đọc "
                       "cùng góc phần tư (thống trị/bị thống trị), không xếp hạng như ICER dương."}


def hat_giong_cua(ts: Dict[str, Any], mac_dinh: int) -> int:
    """Hạt giống của thủ tục ngẫu nhiên: `hat_giong` của đặc tả (chay_sap_g6 điền hạt giống SAP §10) — vắng ⇒ hằng mặc
    định của công cụ (chỉ khi chạy tay). Python, R và hình G6 dùng CÙNG hàm này nên rút cùng hạt giống."""
    v = ts.get("hat_giong")
    return mac_dinh if v in (None, "") else int(v)


def tinh(loai: str, hang: List[Dict[str, Any]], ts: Dict[str, Any],
         nhan_nhom: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    if loai == "chan_doan":
        return chan_doan(hang, ts["tham_chieu"], ts["chi_so"], float(ts["nguong"]))
    if loai == "du_bao":
        return du_bao(hang, ts["outcome"], list(ts["covariates"]), int(ts.get("bootstrap") or 0),
                      hat_giong_cua(ts, HAT_GIONG_BOOT), list(ts.get("nguong_quyet_dinh") or []),
                      list(ts.get("kiem_phi_tuyen") or []), list(ts.get("hieu_nang_theo") or []))
    if loai == "gop":
        return gop(hang, ts["nhan_nghien_cuu"], ts["su_kien_can_thiep"], ts["n_can_thiep"], ts["su_kien_chung"],
                   ts["n_chung"], ts.get("phan_nhom") or None, nhan_nhom, list(ts.get("cot_tong_quan") or []),
                   ts.get("cach_gop"))
    if loai == "kinh_te":
        return kinh_te(hang, ts["nhom"], ts["chi_phi"], ts["hieu_qua"], float(ts["nguong_wtp"]),
                       hat_giong=hat_giong_cua(ts, HAT_GIONG_KT))
    if loai == "chuoi_thoi_gian":
        return chuoi_thoi_gian(hang, ts["outcome"], ts["thoi_diem"], ts["sau_can_thiep"])
    if loai == "truoc_sau":
        return truoc_sau(hang, ts["truoc"], ts["sau"], ts.get("kieu_ket_cuc") or None)
    if loai == "do_lap":
        return do_lap(hang, ts["outcome"], ts["ma_nguoi"], ts["thoi_diem"], ts.get("nhom") or None,
                      ts.get("mo_hinh_do_lap") or None, ts.get("kieu_ket_cuc") or None)
    if loai == "canh_tranh":
        return canh_tranh(hang, ts["thoi_gian"], ts["su_kien"], ts["nhom"], list(ts.get("covariates") or []),
                          list(ts.get("moc_cif") or []) or None)
    if loai == "ca_thuan_tap":
        return ca_thuan_tap(hang, ts)
    if loai == "sccs":
        return sccs(hang, ts)
    if loai == "sinh_thai":
        return sinh_thai(hang, ts)
    if loai == "di_truyen":
        return di_truyen(hang, ts)
    if loai == "giai_thua":
        return giai_thua(hang, ts)
    if loai == "diem_xu_huong":
        return diem_xu_huong(hang, ts["outcome"], ts["nhom"], list(ts.get("covariates") or []),
                             ts.get("kieu_ket_cuc") or None, ts.get("uoc_luong") or None)
    if loai == "nhi_thuc_am":
        return nhi_thuc_am(hang, ts["outcome"], ts["nhom"], list(ts.get("covariates") or []),
                           ts.get("thoi_gian_phoi_nhiem") or None)
    if loai == "dong_thuan":
        ng = ts.get("nguong_lam_sang")
        return dong_thuan(hang, ts["phuong_phap_a"], ts["phuong_phap_b"], None if ng in (None, "") else float(ng))
    if loai == "mot_nhanh":
        return mot_nhanh(hang, ts)
    if loai == "mr":
        return mr(hang, ts)
    if loai == "ban_do":
        return ban_do(hang, ts, nhan_nhom)
    if loai == "n_cua_1":
        return n_cua_1(hang, ts)
    if loai == "mo_ta_ca":
        return mo_ta_ca(hang, ts)
    if loai == "delphi":
        return delphi(hang, ts)
    if loai == "gop_mang_luoi":
        return gop_mang_luoi(hang, ts)
    return dinh_tinh(hang, ts["chu_de"], ts.get("chu_de_nguoi_2") or None)


def cac_so_doi_chieu(loai: str, kq: Dict[str, Any]) -> Dict[str, float]:
    """Đại lượng so giữa ba phần mềm (cùng tên khoá với kết quả R/SPSS)."""
    if loai == "chan_doan":
        return {"auc": kq["auc"]["auc"], "do_nhay": kq["do_nhay"]["uoc_luong"],
                "do_dac_hieu": kq["do_dac_hieu"]["uoc_luong"], "tp": kq["bang_2x2"]["tp"], "tn": kq["bang_2x2"]["tn"]}
    if loai == "du_bao":
        dc, pt = kq.get("duong_cong_quyet_dinh") or {}, kq.get("phi_tuyen") or {}
        return {"c_statistic": kq["c_statistic"]["auc"], "brier": kq["brier"],
                **{f"or_{h['bien']}": h["or"] for h in kq["he_so"][1:]},
                **{f"loi_ich_rong_{i}": v for i, v in enumerate(dc.get("mo_hinh") or [], 1)},
                **{f"can_thiep_tat_ca_{i}": v for i, v in enumerate(dc.get("can_thiep_tat_ca") or [], 1)},
                **{f"phi_tuyen_chi2_{h['bien']}": h["chi2"] for h in pt.get("tung_yeu_to") or [] if "chi2" in h},
                **({"phi_tuyen_chi2_chung": pt["chung"]["chi2"]} if "chi2" in (pt.get("chung") or {}) else {}),
                **{f"hn_{k}_{t['bien']}_{m['muc']}": v for t in kq.get("hieu_nang_theo_nhom") or [] for m in t["nhom"]
                   if "c_statistic" in m for k, v in (("c", m["c_statistic"]["auc"]), ("oe", m["ty_so_o_e"]),
                                                      ("brier", m["brier"]),
                                                      ("do_doc", (m["do_doc"] or {}).get("uoc_luong")))
                   if v is not None}}
    if loai == "gop":
        ra = {"rr_gop": kq["rr_gop_ngau_nhien"], "ci_duoi": kq["ci_95"][0], "ci_tren": kq["ci_95"][1],
              "tau2": kq["tau2"], "i2": kq["i2_pct"],
              # hiệu ứng cố định (nghịch đảo phương sai) — metafor::rma(method = "FE"); so ở MỌI lượt gộp
              "rr_gop_co_dinh": kq["rr_gop_co_dinh"], "ci_duoi_co_dinh": kq["ci_95_co_dinh"][0],
              "ci_tren_co_dinh": kq["ci_95_co_dinh"][1],
              **({"ci_duoi_thuong": kq["ci_95_thuong"][0], "ci_tren_thuong": kq["ci_95_thuong"][1]}
                 if kq.get("ci_95_thuong") else {}),
              **({"p_q": kq["p_q"]} if kq.get("p_q") is not None else {}),
              **({"du_bao_duoi": kq["khoang_du_bao_95"][0], "du_bao_tren": kq["khoang_du_bao_95"][1]}
                 if kq.get("khoang_du_bao_95") else {})}
        hu = kq.get("hieu_ung_tuyet_doi") or {}
        if hu:
            ra |= {"nguy_co_chung": hu["nguy_co_nhom_chung"], "hieu_so_1000": hu["hieu_so_moi_1000"]}
        eg = kq.get("egger") or {}
        if eg.get("da_chay"):
            ra |= {"egger_t": eg["t"], "egger_p": eg["p"]}
        pn = kq.get("phan_nhom") or {}
        for g in pn.get("nhom") or []:
            ra[f"rr_nhom_{g['ma']}"] = g["rr"]
        if pn.get("q_giua_nhom") is not None:
            ra |= {"q_giua_nhom": pn["q_giua_nhom"], "p_giua_nhom": pn["p_giua_nhom"]}
        cl = kq.get("chong_lan") or {}
        if cl:  # tổng quan ô: ma trận trích dẫn — R tính lại từ cùng các cột 0/1
            ra |= {"chong_lan_cca": cl["cca_pct"], "chong_lan_n": cl["tong_luot_dua_vao"],
                   "chong_lan_r": cl["so_nghien_cuu_goc"]}
        return ra
    if loai == "kinh_te":  # đại lượng TẤT ĐỊNH — bootstrap phụ thuộc bộ sinh số ngẫu nhiên của từng phần mềm, không so
        ra = {"chi_phi_tb_1": kq["chi_phi_tb"]["can_thiep"], "chi_phi_tb_0": kq["chi_phi_tb"]["so_sanh"],
              "hieu_qua_tb_1": kq["hieu_qua_tb"]["can_thiep"], "hieu_qua_tb_0": kq["hieu_qua_tb"]["so_sanh"],
              "delta_c": kq["delta_c"], "delta_e": kq["delta_e"]}
        return ra | ({"icer": kq["icer"]} if kq["icer"] is not None else {})
    if loai == "chuoi_thoi_gian":  # bậc tự do so bản CHƯA chặn sàn (R/SPSS không áp sàn Turner)
        ra = {"rho": kq["rho"]}
        for k in ("muc", "doc", "doc_truoc"):
            ra |= {f"{k}_uoc": kq[k]["uoc"], f"{k}_se": kq[k]["se"], f"df_{k}": kq[k]["df_tho"]}
        return ra
    if loai == "truoc_sau":  # đại lượng None (McNemar khi b + c = 0, tương quan khi một lần đo hằng) ⇒ không so
        if kq["kieu_ket_cuc"] == "lien_tuc":
            ra = {"n": kq["n"], "tb_truoc": kq["tb_truoc"], "tb_sau": kq["tb_sau"], "hieu_tb": kq["hieu_tb"],
                  "sd_hieu": kq["sd_hieu"], "t": kq["t"], "df": kq["df"], "p": kq["p"], "ci_duoi": kq["ci_95"][0],
                  "ci_tren": kq["ci_95"][1], "tuong_quan": kq["tuong_quan"], "d_z": kq["d_z"]}
        else:
            bc = kq["bang_cap"]
            ra = {"n": kq["n"], "cap_1_0": bc["truoc_duong_sau_am"], "cap_0_1": bc["truoc_am_sau_duong"],
                  "ty_le_truoc": kq["ty_le_truoc"], "ty_le_sau": kq["ty_le_sau"], "hieu_ty_le": kq["hieu_ty_le"],
                  "ci_duoi": kq["ci_95"][0], "ci_tren": kq["ci_95"][1], "chi2": kq["chi2"], "p": kq["p"],
                  "p_mid": kq["p_mid"]}
        return {k: v for k, v in ra.items() if v is not None}
    if loai == "do_lap":  # hệ số trên thang tuyến tính/logit (OR là biến đổi đơn điệu — không so riêng)
        ra = {"n_nguoi": kq["n_nguoi"], "n_quan_sat": kq["n_quan_sat"]}
        for k, h in kq["he_so"].items():
            ra |= {f"{k}_uoc": h["uoc"], f"{k}_se": h["se"]}
            # nghiệm biên REML (σ²ᵤ = 0): bậc tự do là quy ước hồi quy thường của công cụ, R/SPSS xử lý biên khác nhau
            # ⇒ chỉ so ước lượng và sai số chuẩn
            if not kq.get("nghiem_bien"):
                ra |= {f"{k}_p": h["p"], f"{k}_ci_duoi": h["ci_95"][0], f"{k}_ci_tren": h["ci_95"][1]}
                if h["df"] is not None:
                    ra[f"df_{k}"] = h["df"]
        if kq["mo_hinh"] == "lmm":
            ra |= {"sigma2_u": kq["sigma2_u"], "sigma2_e": kq["sigma2_e"], "icc": kq["icc"]}
        else:
            ra |= {"alpha": kq["alpha"]} | ({"scale": kq["scale"]} if kq.get("scale") is not None else {})
        return ra
    if loai == "canh_tranh":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_canh_tranh as MCT  # noqa: PLC0415

        return MCT.so_doi_chieu(kq)
    if loai == "ca_thuan_tap":  # tên khoá do bộ máy quy định (cùng kịch bản R và CSV một dòng của SPSS MATRIX)
        import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

        return MCTT.so_doi_chieu(kq)
    if loai == "sccs":  # tên khoá do bộ máy quy định (cùng kịch bản R và CSV một dòng của SPSS MATRIX)
        import mo_hinh_sccs as MSC  # noqa: PLC0415

        return MSC.so_doi_chieu(kq)
    if loai == "sinh_thai":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_sinh_thai as MST  # noqa: PLC0415

        return MST.so_doi_chieu(kq)
    if loai == "di_truyen":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        return MLDT.so_doi_chieu(kq)
    if loai == "giai_thua":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_giai_thua as MGT  # noqa: PLC0415

        return MGT.so_doi_chieu(kq)
    if loai == "diem_xu_huong":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_diem_xu_huong as MDX  # noqa: PLC0415

        return MDX.so_doi_chieu(kq)
    if loai == "nhi_thuc_am":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_nhi_thuc_am as MNA  # noqa: PLC0415

        return MNA.so_doi_chieu(kq)
    if loai == "dong_thuan":  # tên khoá do bộ máy quy định (cùng kịch bản R và bộ đọc OXML của SPSS)
        import mo_hinh_dong_thuan as MDT  # noqa: PLC0415

        return MDT.so_doi_chieu(kq)
    if loai == "mot_nhanh":  # tên khoá do bộ máy quy định (cùng kịch bản R và tệp CSV của SPSS)
        import mo_hinh_mot_nhanh as MMN  # noqa: PLC0415

        return MMN.so_doi_chieu(kq)
    if loai == "mr":  # tên khoá do bộ máy quy định (cùng kịch bản R và tệp CSV của SPSS)
        import mo_hinh_mr as MMR  # noqa: PLC0415

        return MMR.so_doi_chieu(kq)
    if loai == "ban_do":  # tên khoá do bộ máy quy định (cùng kịch bản R và tệp CSV dạng dài của SPSS)
        import mo_hinh_ban_do as MBD  # noqa: PLC0415

        return MBD.so_doi_chieu(kq)
    if loai == "gop_mang_luoi":  # khoá do bộ máy quy định (can thiệp theo thứ tự tham chiếu trước — cùng R và SPSS)
        import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

        return MNM.so_doi_chieu(kq)
    if loai == "n_cua_1":  # khoá do bộ máy quy định (từng người theo số thứ tự dòng — cùng R và CSV dài của SPSS)
        import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

        return MN1.so_doi_chieu(kq)
    if loai == "mo_ta_ca":  # khoá do bộ máy quy định (chỉ số theo thứ tự khai — cùng R và CSV dài của SPSS)
        import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

        return MTC.so_doi_chieu(kq)
    if loai == "delphi":  # khoá do bộ máy quy định (mục × vòng theo thứ tự khai — cùng R và CSV dài của SPSS)
        import mo_hinh_delphi as MDP  # noqa: PLC0415

        return MDP.so_doi_chieu(kq)
    ra = {f"n_{i}": c["n"] for i, c in enumerate(kq["chu_de"])} | {"n_ban": kq["n_ban_go_bang"]}
    dt = kq.get("dong_thuan_hai_nguoi") or {}
    return ra | ({"kappa": dt["kappa"]} if dt.get("kappa") is not None else {})


# ─────────────────────────────── dữ liệu khoá ───────────────────────────────
def thu_muc_de_tai(study: str) -> Path:
    import run_stats_analysis as RSA  # noqa: PLC0415

    return Path(RSA._thu_muc_de_tai(study))


def _doc_df_khoa(study: str, can: Sequence[str], loc: Optional[str] = None) -> tuple[Any, Path, Dict[str, Any]]:
    """(DataFrame ĐÃ KHOÁ sau phái sinh + lọc quần thể, đường dẫn bản khoá, manifest khoá) — dùng chung cho phân tích
    chính (`doc_du_lieu`) và Bảng 1 (`bang1_dac_thu`, 17/11/2026) để hai bảng tính trên CÙNG quần thể."""
    import bien_phai_sinh as BPS  # noqa: PLC0415
    import cau_noi_spss as S  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    try:
        csv_khoa, manifest = S.tim_du_lieu_khoa(study)
    except Exception as e:  # noqa: BLE001
        raise TuChoi(f"chưa có dữ liệu ĐÃ KHOÁ (G5) dùng được: {e}") from e
    df = pd.read_csv(csv_khoa, encoding="utf-8-sig")
    try:
        cot_loc = BPS.cot_cua_cay(BPS.phan_tich(loc)) if loc else []
        df, _ps = BPS.ap_dung_cho_phan_tich(df, thu_muc_de_tai(study), study, [*can, *cot_loc])
        if loc:
            mat_na, _ngay = BPS.loc_python(df, thu_muc_de_tai(study), study, loc)
            df = df[mat_na.to_numpy()].copy()
            if not len(df):
                raise TuChoi(f"lọc quần thể «{loc}» không còn ca nào")
    except (BPS.TuChoi, BPS.LoiCongThuc) as e:
        raise TuChoi(f"biến phái sinh/lọc — {e}") from e
    return df, csv_khoa, (manifest if isinstance(manifest, dict) else {})


def doc_du_lieu(study: str, can: Sequence[str], loc: Optional[str] = None) -> tuple[List[Dict[str, Any]], Path, int]:
    """Bộ dữ liệu ĐÃ KHOÁ (G5) — đúng hàm kiểm khoá của cổng; biến PHÁI SINH (vd FIB-4, trường «calc») tính bằng ĐÚNG
    công thức đã duyệt của `_bien-phai-sinh.csv` như run_stats_analysis; giữ ca ĐỦ mọi cột cần (listwise, ghi số bị
    loại). `loc` = biểu thức lọc quần thể (nhóm con/độ nhạy) — ĐÚNG bộ lọc của run_stats_analysis (BPS.loc_python)."""
    hang, csv_khoa, bo, _thieu = doc_du_lieu_dem_thieu(study, can, loc)
    return hang, csv_khoa, bo


def doc_du_lieu_dem_thieu(study: str, can: Sequence[str], loc: Optional[str] = None,
                          kem: Sequence[str] = ()) -> tuple[List[Dict[str, Any]], Path, int, Dict[str, int]]:
    """Như `doc_du_lieu`, kèm SỐ CA THIẾU của TỪNG cột cần (đếm trên quần thể sau lọc, TRƯỚC khi loại listwise) —
    07/12/2026 (lượt trọn vòng cat_ngang_dong_thuan l7): tóm tắt G6 chỉ có tổng `n_loai_thieu` nên bản thảo G7 không
    báo được «số người thiếu dữ liệu cho MỖI biến quan tâm» (STROBE 2007 mục 14b; GRRAS 2011 mục 10–13 cho đồng thuận)
    và K18 chặn mục 14b dù G10 đã khoá. Một ca thiếu nhiều cột được đếm ở mỗi cột ⇒ tổng theo cột có thể lớn hơn
    `n_loai_thieu`. `kem` (25/12/2026) = cột đọc kèm không vào mô hình (phân nhóm của bảng hiệu năng): người thiếu cột
    này vẫn ở lại, ô thiếu là None."""
    import pandas as pd  # noqa: PLC0415

    can, kem = list(dict.fromkeys(can)), [c for c in dict.fromkeys(kem) if c not in set(can)]
    df, csv_khoa, _man = _doc_df_khoa(study, [*can, *kem], loc)
    thieu = [c for c in [*can, *kem] if c not in df.columns]
    if thieu:
        raise TuChoi(f"dữ liệu khoá thiếu cột (không có công thức phái sinh đã duyệt): {', '.join(thieu)}")
    bang = df[[*can, *kem]].replace("", pd.NA)
    du = bang.dropna(subset=can)
    if kem:
        du = du.astype({c: object for c in kem})
        du[kem] = du[kem].where(du[kem].notna(), None)
    return (du.to_dict("records"), csv_khoa, len(df) - len(du), {str(c): int(bang[c].isna().sum()) for c in can})


def doc_du_lieu_delphi(study: str, ts: Dict[str, Any]) -> tuple[List[Dict[str, Any]], Path, int, Dict[str, int]]:
    """16/12/2026 (loại 4/23): dữ liệu Delphi — mỗi dòng một thành viên, ô trống = KHÔNG PHẢN HỒI vòng đó. Đọc như
    `doc_du_lieu_dem_thieu` nhưng KHÔNG loại listwise (loại listwise bỏ mọi thành viên vắng một vòng sau ⇒ tỷ lệ phản
    hồi vòng 1 sai và trung vị chỉ tính trên người ở lại tới cuối); chỉ bỏ dòng không có điểm nào. Trả (hàng — ô trống
    là None, tệp khoá, số dòng bỏ, số ô trống theo cột)."""
    import pandas as pd  # noqa: PLC0415

    can = [str(c) for c in ts.get("cot_muc") or []]
    df, csv_khoa, _man = _doc_df_khoa(study, can, ts.get("loc"))
    thieu = [c for c in can if c not in df.columns]
    if thieu:
        raise TuChoi(f"dữ liệu khoá thiếu cột (không có công thức phái sinh đã duyệt): {', '.join(thieu)}")
    bang = df[list(dict.fromkeys(can))].replace("", pd.NA)
    co = bang.notna().any(axis=1)
    du = bang[co].astype(object)
    du = du.where(du.notna(), None)
    return (du.to_dict("records"), csv_khoa, int((~co).sum()), {str(c): int(n) for c, n in bang.isna().sum().items()})


def dang_rong_do_lap(ts: Dict[str, Any]) -> bool:
    """Đặc tả đo lặp khai dạng RỘNG (một dòng mỗi người, mỗi lần đo một cột)."""
    return bool(ts.get("cot_lan_do"))


def kiem_dang_rong_do_lap(ts: Dict[str, Any]) -> List[str]:
    """Lỗi của cặp `cot_lan_do`/`moc_lan_do` (rỗng = hợp lệ): cùng độ dài ≥ 2, cột là tên hợp lệ không trùng, thời điểm
    là số hữu hạn tăng ngặt; tên dạng dài `outcome`/`thoi_diem` không trùng cột nào của dạng rộng (tránh ghi đè)."""
    cot, moc = ts.get("cot_lan_do"), ts.get("moc_lan_do")
    if not cot and not moc:
        return []
    loi: List[str] = []
    if not isinstance(cot, list) or len(cot) < 2 or not all(isinstance(c, str) and c.strip() for c in cot):
        loi.append("cot_lan_do phải là danh sách ≥ 2 tên cột (mỗi lần đo một cột, theo thứ tự lịch đo)")
    elif len(set(cot)) != len(cot):
        loi.append("cot_lan_do có cột trùng — mỗi lần đo một cột riêng")
    if not isinstance(moc, list) or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
                                        for x in moc):
        loi.append("moc_lan_do phải là danh sách thời điểm (số hữu hạn) của từng cột trong cot_lan_do")
    elif isinstance(cot, list) and len(moc) != len(cot):
        loi.append(f"moc_lan_do có {len(moc)} thời điểm nhưng cot_lan_do có {len(cot)} cột — phải bằng nhau")
    elif any(b <= a for a, b in zip(moc, moc[1:])):
        loi.append("moc_lan_do phải tăng ngặt (mỗi cột một thời điểm khác nhau, theo thứ tự lịch đo)")
    if isinstance(cot, list):
        trung = [k for k in ("outcome", "thoi_diem", "ma_nguoi", "nhom") if ts.get(k) in cot]
        if trung:
            loi.append(f"{', '.join(trung)} trùng tên một cột của cot_lan_do — outcome/thoi_diem là tên cột của dạng "
                       "dài dựng ra, ma_nguoi/nhom là cột hằng theo người")
    return loi


def doc_du_lieu_do_lap_rong(study: str, ts: Dict[str, Any]) -> tuple[List[Dict[str, Any]], Path, int, Dict[str, Any]]:
    """Đo lặp dạng RỘNG ⇒ bảng DÀI (một dòng mỗi lần đo có trị số) từ dữ liệu ĐÃ KHOÁ (cùng `_doc_df_khoa`: phái sinh +
    lọc quần thể như mọi phân tích). Người thiếu mã hoặc nhóm (khi khai) không phân tích được; người còn lại giữ MỌI lần
    đo sẵn có — không loại người thiếu lần đo sau (khác listwise của `doc_du_lieu`). Trả (hàng dài, tệp khoá, số người
    bị loại, thống kê dạng rộng {n_nguoi_rong, n_nguoi_khong_lan_do, n_theo_moc})."""
    loi = kiem_dang_rong_do_lap(ts)
    if loi:
        raise TuChoi("đo lặp dạng rộng — " + "; ".join(loi))
    cot = list(ts["cot_lan_do"])
    hang_so = [ts["ma_nguoi"]] + ([ts["nhom"]] if ts.get("nhom") else [])
    df, csv_khoa, _man = _doc_df_khoa(study, [*hang_so, *cot], ts.get("loc"))
    thieu = [c for c in [*hang_so, *cot] if c not in df.columns]
    if thieu:
        raise TuChoi(f"dữ liệu khoá thiếu cột (không có công thức phái sinh đã duyệt): {', '.join(thieu)}")
    hang, bo, tk = dai_tu_df_rong(df, ts)
    return hang, csv_khoa, bo, tk


def dai_tu_df_rong(df: Any, ts: Dict[str, Any]) -> tuple[List[Dict[str, Any]], int, Dict[str, Any]]:
    """Bảng RỘNG (DataFrame đã đọc + lọc quần thể) ⇒ bảng DÀI của phân tích đo lặp — MỘT chỗ cho G6 (`doc_du_lieu_do_lap
    _rong`) và hình quỹ đạo G6 (`hinh_g6`, 06/12/2026) để hai bên tính trên CÙNG quần thể: bỏ người thiếu mã/nhóm và
    người không có lần đo nào; người còn lại giữ MỌI lần đo sẵn có. Trả (hàng dài, số người bị loại, thống kê dạng
    rộng)."""
    import pandas as pd  # noqa: PLC0415

    cot, moc = list(ts["cot_lan_do"]), [float(x) for x in ts["moc_lan_do"]]
    mn, nh, y, t = ts["ma_nguoi"], ts.get("nhom") or None, ts["outcome"], ts["thoi_diem"]
    hang_so = [mn] + ([nh] if nh else [])
    df = df[[*hang_so, *cot]].replace("", pd.NA)
    n0 = len(df)
    df = df.dropna(subset=hang_so)
    if df[mn].astype(str).duplicated().any():
        raise TuChoi(f"đo lặp dạng rộng — mã người `{mn}` trùng: dạng rộng phải là MỘT dòng mỗi người")
    co_do = df[cot].notna().any(axis=1)
    n_khong = int((~co_do).sum())
    df = df[co_do]
    hang: List[Dict[str, Any]] = []
    for r in df.to_dict("records"):
        for c, tm in zip(cot, moc):
            v = r[c]
            if v is None or v is pd.NA or (isinstance(v, float) and v != v):
                continue
            dong = {mn: r[mn], y: v, t: tm}
            if nh:
                dong[nh] = r[nh]
            hang.append(dong)
    tk = {"n_nguoi_rong": n0, "n_nguoi_khong_lan_do": n_khong,
          "n_theo_moc": {format(tm, "g"): int(df[c].notna().sum()) for c, tm in zip(cot, moc)}}
    return hang, n0 - len(df), tk


def hang_rong_do_lap(ts: Dict[str, Any], hang: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Bảng dài (đã phân tích) ⇒ lại dạng RỘNG cho tệp kiểm chéo (06/12/2026): một dòng mỗi người, mỗi lần đo một cột,
    lần đo thiếu để trống. R/SPSS tự chuyển lại sang dài ⇒ hai bên kiểm cả bước chuyển dạng của Python. Chỉ gồm người
    đã vào phân tích (cùng quần thể với Python)."""
    mn, nh, y, t = ts["ma_nguoi"], ts.get("nhom") or None, ts["outcome"], ts["thoi_diem"]
    cot_theo_moc = {float(m): c for c, m in zip(ts["cot_lan_do"], ts["moc_lan_do"])}
    ra: Dict[str, Dict[str, Any]] = {}
    for r in hang:
        dong = ra.setdefault(str(r[mn]), {mn: r[mn], **({nh: r[nh]} if nh else {})})
        dong[cot_theo_moc[float(r[t])]] = r[y]
    return list(ra.values())


def _nhan_nhom(x: Any) -> str:
    """Nhãn nhóm thống nhất: 1 và 1.0 là cùng một nhóm (CSV đọc số nguyên thành số thực khi cột có ô trống)."""
    s = str(x)
    return str(int(float(s))) if s.replace(".", "", 1).isdigit() else s


def mo_ta_theo_moc(hang: List[Dict[str, Any]], outcome: str, thoi_diem: str,
                   nhom: Optional[str] = None) -> List[Dict[str, Any]]:
    """Trung bình kết cục theo (thời điểm × nhóm) của bảng dài: n, trung bình, ĐLC, KTC 95% theo t (n − 1) — mô tả cho
    bảng/hình quỹ đạo (CONSORT 17a mỗi thời điểm), KHÔNG thay ước lượng của mô hình."""
    from scipy import stats  # noqa: PLC0415

    nhom_ds: Dict[tuple, List[float]] = {}
    for r in hang:
        try:
            v, tm = float(r[outcome]), float(r[thoi_diem])
        except (TypeError, ValueError):
            continue
        g = None if not nhom else _nhan_nhom(r[nhom])
        nhom_ds.setdefault((tm, g), []).append(v)
    ra = []
    for (tm, g), xs in sorted(nhom_ds.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        n = len(xs)
        tb = sum(xs) / n
        sd = math.sqrt(sum((x - tb) ** 2 for x in xs) / (n - 1)) if n > 1 else None
        nua = float(stats.t.ppf(0.975, n - 1)) * sd / math.sqrt(n) if sd is not None else None
        ra.append({"thoi_diem": tm, "nhom": g, "n": n, "tb": tb, "sd": sd,
                   "ci_95": [tb - nua, tb + nua] if nua is not None else None})
    return ra


# Bảng 1 theo thiết kế (17/11/2026 — giả lập trọn vòng: tóm tắt G6 của 4 thiết kế đặc thù KHÔNG có `table1` ⇒ G7 không
# chép được Bảng 1, bản thảo chỉ còn ô trống mà nhãn của bộ giả lập che thành «đạt»). Biến chia nhóm theo đúng bảng đặc
# điểm mẫu của chuẩn báo cáo: dự báo — theo có/không kết cục (TRIPOD+AI mục 23a); chẩn đoán — theo chuẩn tham chiếu
# (STARD mục 20); định tính — mô tả người tham gia (COREQ mục 16); tổng quan–gộp — đặc điểm các nghiên cứu đưa vào
# (PRISMA 2020 mục 17). Một nhóm ⇒ không kiểm định.
# 05/12/2026 (kịch bản trọn vòng ITS): chuỗi thời gian ngắt quãng — đặc điểm của chuỗi theo GIAI ĐOẠN (trước/sau mốc
# can thiệp; STROBE mục 14a áp cho đơn vị của chuỗi). Bỏ cột thời điểm (chỉ là chỉ số thứ tự) và kết cục chính (so
# hai giai đoạn của kết cục là hồi quy phân đoạn ở bảng kết quả — trung bình thô trước/sau đặt cạnh nó dễ bị đọc như
# hiệu quả can thiệp); KHÔNG kiểm định: so trung bình hai giai đoạn bỏ qua xu hướng nền và tự tương quan (Bernal
# 2017, PMID 27283160).
# 05/12/2026 (M7): trước–sau ghép cặp — một nhóm (toàn bộ người tham gia, TREND mục 14); bỏ hai cột đo kết cục
# trước/sau: so hai lần đo là bảng kết quả (t ghép cặp/McNemar), không phải đặc điểm nền.
# 06/12/2026 (M1): đo lặp dạng dài — MỘT dòng mỗi người (lần đo SỚM NHẤT trong quần thể phân tích: đủ mọi cột phân
# tích), chia theo nhóm khi có (CONSORT/STROBE bảng đặc điểm nền); bỏ mã người, thời điểm và kết cục (quỹ đạo kết cục
# là bảng kết quả của mô hình đo lặp).
# 06/12/2026 (M3): điểm xu hướng — chia theo nhóm điều trị, KHÔNG trọng số (đặc điểm nền thô của mẫu — STROBE mục 14a);
# bỏ cột kết cục. Cân bằng sau trọng số (hiệu chuẩn hoá) là bảng riêng của kết quả IPTW, không thay Bảng 1.
KHONG_KIEM_DINH_CHUOI = "không kiểm định (chuỗi thời gian — so hai giai đoạn bằng hồi quy phân đoạn)"  # ≤ 80 ký tự
# 17/12/2026 (loại 8/23): ca–thuần tập — Bảng 1 là đặc điểm nền trong TIỂU THUẦN TẬP (mẫu ngẫu nhiên đại diện thuần tập
# nguồn) theo nhóm phơi nhiễm, quần thể = tiểu thuần tập phân tích được (đủ mọi cột phân tích); bỏ thời gian, biến cố,
# cờ tiểu thuần tập; KHÔNG kiểm định (Sharp 2014 PMID 24972092; STROBE mục 14a — mô tả, không suy luận)
KHONG_KIEM_DINH_CT = "không kiểm định (tiểu thuần tập — mô tả nền theo nhóm phơi nhiễm)"  # ≤ 80 ký tự
#: 25/12/2026: cột gồm MỌI người của Bảng 1 có thêm cột phụ — tên mở đầu bằng «Toàn bộ» để bộ che ô nhỏ nhận ra cột tổng
COT_TONG_BANG1 = "Toàn bộ người tham gia"
KHONG_KIEM_DINH_MAT_DAU = "không kiểm định (mô tả nguy cơ sai lệch do mất dấu)"
KHONG_KIEM_DINH_GIAI_DOAN = "không kiểm định (mô tả theo giai đoạn tuyển)"
# 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — Bảng 1 là đặc điểm của CHUỖI CA (một nhóm — mỗi ca tự đối chứng),
# quần thể = ca phân tích được (đủ mọi cột phân tích); bỏ giai đoạn quan sát, ngày biến cố, ngày phơi nhiễm (là dữ liệu
# phân tích, mô tả ở bảng số biến cố theo khoảng)
# 17/12/2026 (loại 11/23): nghiên cứu sinh thái — Bảng 1 là đặc điểm của các KHU VỰC (đơn vị phân tích; một nhóm), quần
# thể = khu vực phân tích được (đủ mọi cột phân tích); bỏ số ca quan sát và số ca kỳ vọng (là dữ liệu phân tích, mô tả ở
# bảng SMR theo tam phân vị); phơi nhiễm và hiệp biến khu vực GIỮ (STROBE 14a — đặc điểm đơn vị nghiên cứu)
# 17/12/2026 (loại 12/23): liên quan di truyền — Bảng 1 là đặc điểm người theo NHÓM bệnh–chứng (STREGA 2009 mục
# 14a), quần thể = người phân tích được (đủ nhóm và kiểu gen, cùng hiệp biến khi khai); bỏ KIỂU GEN (là dữ liệu
# phân tích, mô tả ở bảng tần số kiểu gen theo nhóm — STREGA 13a), hiệp biến GIỮ


def _bien_bang1(df: Any, loai: str, ts: Dict[str, Any], nhom: Optional[str],
                bo_them: Iterable[str] = ()) -> List[str]:
    """Biến mô tả của Bảng 1 — bộ lọc chung `run_stats_analysis.bien_bang1_mo_ta`; bỏ thêm biến chia nhóm, nhãn nghiên
    cứu (gộp) và chính kết cục định tính (chủ đề) — kết cục trình bày ở bảng kết quả, không ở Bảng 1. `bo_them`: cột mà
    ma trận của đề tài cho biết không phải đặc điểm lúc vào (chỉ khi đặc tả không khai `vars`)."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    if ts.get("vars") and "vars" in LOAI_TUY_CHON.get(loai, ()):
        # 06/12/2026 (trọn vòng rct_do_lap, rct_nhi_thuc_am): thống kê viên khai biến nền ⇒ Bảng 1 = lần đo ĐẦU (đo lặp
        # dạng rộng) + đúng các biến đó; mặc định mọi cột từng đưa số đo SAU phân bổ (lần đo cuối, thời gian theo
        # dõi, biến cố bất lợi) vào bảng đặc điểm nền
        dau = [str(ts["cot_lan_do"][0])] if loai == "do_lap" and dang_rong_do_lap(ts) else []
        return RSA.bien_bang1_mo_ta(df, list(dict.fromkeys([*dau, *(str(c) for c in ts["vars"])])), (nhom,))
    bo_chuoi = ((ts.get("thoi_diem"), ts.get("outcome")) if loai == "chuoi_thoi_gian" else
                (ts.get("truoc"), ts.get("sau")) if loai == "truoc_sau" else
                (ts.get("ma_nguoi"), ts.get("thoi_diem"), ts.get("outcome"), *(ts.get("cot_lan_do") or [])[1:])
                if loai == "do_lap" else
                (ts.get("thoi_gian"), ts.get("su_kien")) if loai == "canh_tranh" else
                (ts.get("thoi_gian"), ts.get("bien_co"), ts.get("tieu_thuan_tap")) if loai == "ca_thuan_tap" else
                (ts.get("quan_sat"), ts.get("bien_co"), ts.get("phoi_nhiem")) if loai == "sccs" else
                (ts.get("outcome"), ts.get("ky_vong")) if loai == "sinh_thai" else
                (ts.get("kieu_gen"),) if loai == "di_truyen" else
                (ts.get("outcome"),) if loai == "diem_xu_huong" else
                (ts.get("outcome"),) if loai == "nhi_thuc_am" else
                (ts.get("phuong_phap_a"), ts.get("phuong_phap_b")) if loai == "dong_thuan" else
                # một nhánh: kết cục đáp ứng và giai đoạn tuyển là biến KẾT QUẢ/THIẾT KẾ, không phải đặc điểm nền
                (ts.get("outcome"), ts.get("giai_doan")) if loai == "mot_nhanh" else ())
    # 24/12/2026 (đọc bài định tính): mã của người mã hoá thứ hai từng đứng trong bảng đặc điểm NGƯỜI THAM GIA. Cột văn
    # bản chỉ chứa chủ đề của bộ mã là kết quả mã hoá, không phải đặc điểm của người được phỏng vấn
    if loai == "dinh_tinh" and ts.get("chu_de") in df.columns:
        bo_ma = {c for v in df[ts["chu_de"]].dropna() for c in tach_chu_de(v)}
        bo_chuoi = tuple(c for c in df.columns if c != ts["chu_de"] and bo_ma
                         and (m := {x for v in df[c].dropna() for x in tach_chu_de(v)}) and m <= bo_ma)
    return RSA.bien_bang1_mo_ta(df, list(df.columns), (nhom, ts.get("nhan_nghien_cuu"), ts.get("chu_de"), *bo_chuoi,
                                                       *bo_them))


def _ngoai_bang1(study: str, df: Any, loai: str, ts: Dict[str, Any], nhom: Optional[str]) -> Dict[str, str]:
    """{cột: lý do} không vào Bảng 1 của mô hình chuyên biệt khi đặc tả không khai `vars` (25/12/2026): theo ma trận của
    đề tài, và ở bài định tính thêm ô chọn nhiều mà lựa chọn chính là các chủ đề (kết quả mã hoá, không phải đặc điểm
    của người được phỏng vấn). Bài gộp có bảng đặc điểm từng nghiên cứu riêng ⇒ {}."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    if loai == "gop" or (ts.get("vars") and "vars" in LOAI_TUY_CHON.get(loai, ())):
        return {}
    cot = [str(c) for c in df.columns if c != nhom]
    bo = RSA.bo_ngoai_bang1(df, cot, thu_muc_de_tai(study))[1]
    if loai == "dinh_tinh" and ts.get("chu_de") in df.columns:
        chu_de = {bo_dau_thuong(c) for v in df[ts["chu_de"]].dropna() for c in tach_chu_de(v)}
        for bien, lua in _nhan_lua_chon(study, 2, ("checkbox",)).items():
            ten = {bo_dau_thuong(x) for x in lua.values()}
            if len(ten & chu_de) * 2 >= len(ten):
                bo.update({c: "kết quả mã hoá chủ đề" for c in cot if c.split("___")[0] == bien})
    return bo


def bo_dau_thuong(s: Any) -> str:
    """Tên chủ đề đã chuẩn hoá để so (không dấu, chữ thường)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    return MT.bo_dau(s)


def _ma_thiet_ke_de_tai(study: str) -> Optional[str]:
    """Mã thiết kế chuẩn hoá của đề tài (cùng bộ giải `quyet_dinh_da_chot.ma_thiet_ke`); không đọc được ⇒ None."""
    try:
        import quyet_dinh_da_chot as QD  # noqa: PLC0415

        d = thu_muc_de_tai(study)
        meta_p = d / "study_meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
        return QD.ma_thiet_ke(d, meta if isinstance(meta, dict) else {})
    except Exception:  # noqa: BLE001 — Bảng 1 không được sập vì đọc thiết kế
        return None


def _nhan_lua_chon(study: str, toi_thieu: int = 3,
                   kieu: Tuple[str, ...] = ("radio", "dropdown")) -> Dict[str, Dict[str, str]]:
    """{biến: {mã: nhãn}} của trường radio/dropdown ≥ `toi_thieu` lựa chọn trong từ điển G5 (hoặc bộ biến riêng G3) —
    biến mã hoá nhiều mức (loại thuốc, NYHA) phải là biến PHÂN LOẠI ở Bảng 1, không phải «2.00 [1.00–3.00]»; bảng đặc
    điểm từng nghiên cứu và phân nhóm (gộp) dùng mọi trường có lựa chọn (`toi_thieu` = 2)."""
    d = thu_muc_de_tai(study)
    tep = next((x for x in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if x.is_file()), None)
    if tep is None:
        return {}
    ra: Dict[str, Dict[str, str]] = {}
    with tep.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if (r.get("Field Type") or "").strip() not in kieu:
                continue
            lua = {}
            for muc in str(r.get("Choices, Calculations, OR Slider Labels") or "").split("|"):
                ma, _, nhan = muc.partition(",")
                if ma.strip() and nhan.strip():
                    lua[ma.strip()] = nhan.strip()
            if len(lua) >= toi_thieu:
                ra[str(r.get("Variable / Field Name") or "").strip()] = lua
    return ra


def _nhan_cot_phu_bang1(df: Any, loai: str, ts: Dict[str, Any]) -> Optional[Tuple[Any, List[str], str]]:
    """(nhãn cột của từng người, thứ tự cột, câu thay phép kiểm) khi thiết kế một nhóm cần cột phụ; None ⇒ một cột.

    25/12/2026 (đọc bài trước–sau): kế hoạch phân tích hứa so đặc điểm lúc vào của người thiếu lần đo sau với người đủ
    hai lần đo (TREND 2004 mục 14, STROBE 13c), bản thảo chép lời hứa đó mà Bảng 1 chỉ có một cột cho cả 142 người.
    Khung bảng của đề cương một nhánh cũng chia theo hai giai đoạn tuyển mà bảng thật thì không."""
    import pandas as pd  # noqa: PLC0415

    if loai == "truoc_sau" and {ts.get("truoc"), ts.get("sau")} <= set(df.columns):
        co = df[[ts["truoc"], ts["sau"]]].replace("", pd.NA).notna()
        du = co.all(axis=1)
        if du.all() or not du.any():
            return None
        thieu = "Thiếu lần đo sau" if co[ts["truoc"]].all() else "Thiếu ít nhất một lần đo"
        return (du.map({True: "Đủ hai lần đo", False: thieu}), [COT_TONG_BANG1, "Đủ hai lần đo", thieu],
                KHONG_KIEM_DINH_MAT_DAU)
    if loai == "mot_nhanh" and ts.get("giai_doan") in df.columns:
        gd = pd.to_numeric(df[ts["giai_doan"]], errors="coerce").map({1: "Giai đoạn 1", 2: "Giai đoạn 2"})
        if gd.nunique(dropna=True) == 2:
            return gd, ["Giai đoạn 1", "Giai đoạn 2", COT_TONG_BANG1], KHONG_KIEM_DINH_GIAI_DOAN
    return None


def _bang1_co_cot_tong(df: Any, bien: Sequence[str], phu: Tuple[Any, List[str], str], lua_chon: Dict[str, Any]
                       ) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """(Bảng 1 gồm cột toàn bộ và các cột phụ, {biến bỏ ra: lý do}). Biến chỉ nói lại cách chia cột (vd «có tái khám»)
    hoặc trống hẳn ở một cột không giúp so sánh nên không vào bảng."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    nhan, thu_tu, cau = phu
    chia = [c for c in thu_tu if c != COT_TONG_BANG1]
    bo: Dict[str, str] = {}
    for c in bien:
        muc = [set(df.loc[nhan == g, c].dropna().unique()) for g in chia]
        if all(len(m) == 1 for m in muc) and len(set().union(*muc)) == len(chia):
            bo[c] = "chỉ nói lại cách chia cột của bảng"
        elif not all(muc):
            bo[c] = "không có số liệu ở một cột của bảng"
    t1 = RSA.table1_descriptive(df.assign(_nhom_bang1=nhan), "_nhom_bang1", [c for c in bien if c not in bo],
                                kiem_dinh_nen=False, nhieu_muc=lua_chon, cot_tong=COT_TONG_BANG1, thu_tu=thu_tu)
    for r in t1["rows"]:
        r["test"] = cau
    return t1, bo


def bang1_dac_thu(study: str, loai: str, ts: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Bảng 1 THÔ (khuôn `run_stats_analysis.table1_descriptive` — `chay` đổi sang `bang1_cho_tom_tat` cho tóm tắt mà G7
    chép và `format_table1_text` cho `<gate>_table1_descriptive.txt`) của thiết kế đặc thù; None với loại không có bảng
    đặc điểm mẫu riêng (kinh tế — đi kèm thử nghiệm đã có Bảng 1). Lỗi tính ⇒ {"error": …}, không im lặng."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    if loai == "giai_thua":
        return _bang1_giai_thua(study, ts)
    nhom = {"du_bao": ts.get("outcome"), "chan_doan": ts.get("tham_chieu"),
            "chuoi_thoi_gian": ts.get("sau_can_thiep"), "do_lap": ts.get("nhom") or None,
            "canh_tranh": ts.get("nhom"), "diem_xu_huong": ts.get("nhom"), "nhi_thuc_am": ts.get("nhom"),
            "ca_thuan_tap": ts.get("nhom"), "di_truyen": ts.get("nhom")}.get(loai)
    if loai not in ("du_bao", "chan_doan", "dinh_tinh", "gop", "chuoi_thoi_gian", "truoc_sau", "do_lap", "canh_tranh",
                    "diem_xu_huong", "nhi_thuc_am", "dong_thuan", "mot_nhanh", "n_cua_1", "delphi", "ca_thuan_tap",
                    "sccs", "sinh_thai", "di_truyen"):
        return None
    can = [str(x) for x in (ts.get(k) for k in LOAI[loai]
                            if k not in ("nguong", "covariates") and k not in THAM_SO_KHONG_PHAI_COT) if x]
    if loai == "n_cua_1":  # 11/12/2026: quần thể Bảng 1 = quần thể phân tích (đủ cột chu kỳ, như doc_du_lieu)
        can = [str(c) for c in ts.get("cot_chu_ky") or []]
    rong = loai == "do_lap" and dang_rong_do_lap(ts)
    if rong:  # 06/12/2026: dạng rộng — một dòng mỗi người sẵn; quần thể Bảng 1 = người có mã (và nhóm), như phân tích
        can = [str(ts["ma_nguoi"])]
    if loai == "do_lap" and ts.get("nhom"):
        can.append(str(ts["nhom"]))
    if loai in ("canh_tranh", "diem_xu_huong", "ca_thuan_tap", "sinh_thai", "di_truyen"):
        # quần thể Bảng 1 = quần thể phân tích: đủ hiệp biến
        can += [str(c) for c in ts.get("covariates") or []]
    if loai == "nhi_thuc_am":  # quần thể Bảng 1 = quần thể phân tích: đủ hiệp biến + thời gian phơi nhiễm (STROBE 14c —
        # thời gian theo dõi là biến MÔ TẢ của Bảng 1, chỉ số biến cố là kết cục)
        can += [str(c) for c in [*(ts.get("covariates") or []), ts.get("thoi_gian_phoi_nhiem")] if c]
    try:
        df, _csv, _man = _doc_df_khoa(study, can, ts.get("loc"))
        import pandas as pd  # noqa: PLC0415

        if loai == "do_lap" and rong:  # cùng quần thể với phân tích: có mã (+ nhóm) và ít nhất một lần đo
            cot = [str(c) for c in ts["cot_lan_do"]]
            df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
            if all(c in df.columns for c in cot):
                df = df[df[cot].notna().any(axis=1)]
        elif loai == "do_lap":  # một dòng mỗi người: lần đo sớm nhất trong số các dòng đủ cột phân tích
            df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
            df = (df.assign(_t_bang1=pd.to_numeric(df[ts["thoi_diem"]], errors="coerce"))
                  .sort_values([ts["ma_nguoi"], "_t_bang1"], kind="stable")
                  .drop_duplicates(subset=[ts["ma_nguoi"]], keep="first").drop(columns=["_t_bang1"]))
        elif loai in ("sccs", "sinh_thai", "di_truyen"):
            # 17/12/2026: ca/khu vực/người phân tích được (đủ mọi cột phân tích), như phân tích
            df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
        elif loai == "ca_thuan_tap":  # 17/12/2026: tiểu thuần tập phân tích được (đủ mọi cột phân tích), như phân tích
            df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
            df = df[pd.to_numeric(df[ts["tieu_thuan_tap"]], errors="coerce") == 1]
        elif loai == "delphi":  # 16/12/2026: cùng quần thể với phân tích — thành viên có ít nhất một điểm chấm
            cot = [str(c) for c in ts.get("cot_muc") or [] if str(c) in df.columns]
            if cot:
                df = df[df[cot].replace("", pd.NA).notna().any(axis=1)]
        elif loai == "n_cua_1":  # 11/12/2026 (YC-06): cùng quần thể với phân tích — đủ hiệu ở MỌI chu kỳ
            # (lượt trọn vòng 7: Bảng 1 N = 35 cạnh «Phân tích: N = 33» — người thiếu kết cục một chu kỳ vẫn được đếm)
            df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
        if not nhom:
            df = df.assign(_nhom_bang1=RSA.NHOM_TOAN_BO)
            nhom = "_nhom_bang1"
        lua_chon = _nhan_lua_chon(study)
        for bien, lua in lua_chon.items():
            if bien in df.columns and bien != nhom:
                df[bien] = df[bien].map(lambda v, _l=lua: None if v is None or v != v else _l.get(
                    str(int(v)) if isinstance(v, float) and v.is_integer() else str(v), str(v)))
        chuoi = loai == "chuoi_thoi_gian"
        ct = loai == "ca_thuan_tap"
        # 06/12/2026 (trọn vòng rct_do_lap): đo lặp trong THỬ NGHIỆM NGẪU NHIÊN — không kiểm định đặc điểm nền giữa hai
        # nhóm đã ngẫu nhiên hoá (CONSORT mục 15; cùng luật `kiem_dinh_nen=design_code != "rct"` của run_stats_analysis)
        # 25/12/2026: luật cũ chỉ xét loại đo lặp ⇒ thử nghiệm nhị thức âm (và cạnh tranh, có trọng số) vẫn in cột p
        rct = bool(ts.get("nhom")) and nhom == ts.get("nhom") and _ma_thiet_ke_de_tai(study) == "rct"
        ngoai = _ngoai_bang1(study, df, loai, ts, nhom)
        bien = _bien_bang1(df, loai, ts, nhom, ngoai)
        if phu := _nhan_cot_phu_bang1(df, loai, ts):
            # lần đo trước là đặc điểm lúc vào quan trọng nhất khi xét người mất dấu
            truoc = [str(ts["truoc"])] if loai == "truoc_sau" else []
            t1, trung = _bang1_co_cot_tong(df, [*truoc, *bien], phu, lua_chon)
            if t1["rows"]:
                co = {r["variable"] for r in t1["rows"]}
                bo = {c: v for c, v in {**ngoai, **trung}.items() if c not in co}
                return {**t1, **({"bo_ngoai": bo} if bo else {})}
        ly_do = (KHONG_KIEM_DINH_CHUOI if chuoi else KHONG_KIEM_DINH_CT if ct else RSA.KHONG_KIEM_DINH_NEN_RCT if rct
                 else RSA.KHONG_KIEM_DINH_NEN_SAP)
        # một nhóm (toàn bộ người tham gia) thì không có gì để so nên không ghi lý do; hai nhóm thì theo SAP đã khoá
        kiem = nhom == "_nhom_bang1" or (not (chuoi or rct or ct) and RSA.sap_dinh_kiem_nen(study))
        t1 = RSA.table1_descriptive(df, nhom, bien, kiem_dinh_nen=kiem, nhieu_muc=lua_chon, ly_do_khong_kiem=ly_do)
        if ngoai:
            t1["bo_ngoai"] = ngoai
        return t1
    except (TuChoi, ValueError, ZeroDivisionError, KeyError) as e:
        return {"error": f"không dựng được Bảng 1: {e}"}


#: 17/12/2026 (loại 13/23): nhãn nhóm điều trị của Bảng 1 thử nghiệm giai thừa (mã «AB» theo yếu tố A, yếu tố B)
NHOM_DIEU_TRI_BANG1 = {"00": "Chứng kép (không A, không B)", "10": "Chỉ A", "01": "Chỉ B", "11": "A + B"}


def _bang1_giai_thua(study: str, ts: Dict[str, Any]) -> Dict[str, Any]:
    """Bảng 1 của thử nghiệm giai thừa 2 × 2 (17/12/2026, loại 13/23): đặc điểm nền theo BỐN NHÓM ĐIỀU TRỊ (CONSORT
    giai thừa 2023 mục mới 18b — dữ liệu nền trình bày theo nhóm điều trị; mục 15 theo từng so sánh chính đọc được từ
    hai cặp cột). Quần thể = người phân tích được (đủ kết cục, hai yếu tố và hiệp biến), như phân tích chính; bỏ kết
    cục và hai cột yếu tố (là dữ liệu phân tích/phân bổ); KHÔNG kiểm định đặc điểm nền giữa các nhóm đã ngẫu nhiên hoá
    (CONSORT mục 15). Lỗi ⇒ {"error": …}."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    can = [str(ts[k]) for k in ("outcome", "yeu_to_a", "yeu_to_b")] + [str(c) for c in ts.get("covariates") or []]
    try:
        df, _csv, _man = _doc_df_khoa(study, can, ts.get("loc"))
        import pandas as pd  # noqa: PLC0415

        df = df.replace("", pd.NA).dropna(subset=[c for c in can if c in df.columns])
        ma = (pd.to_numeric(df[ts["yeu_to_a"]], errors="coerce").astype(int).astype(str)
              + pd.to_numeric(df[ts["yeu_to_b"]], errors="coerce").astype(int).astype(str))
        nhom = "_nhom_dieu_tri"
        df = df.assign(**{nhom: ma.map(lambda m: NHOM_DIEU_TRI_BANG1.get(m, m))})
        lua_chon = _nhan_lua_chon(study)
        for bien, lua in lua_chon.items():
            if bien in df.columns and bien != nhom:
                df[bien] = df[bien].map(lambda v, _l=lua: None if v is None or v != v else _l.get(
                    str(int(v)) if isinstance(v, float) and v.is_integer() else str(v), str(v)))
        # thống kê viên khai biến nền (`vars`) ⇒ đúng các biến đó; mặc định mọi cột trừ kết cục và hai cột phân bổ
        ung_vien = [str(c) for c in ts["vars"]] if ts.get("vars") else list(df.columns)
        ngoai = {} if ts.get("vars") else _ngoai_bang1(study, df, "giai_thua", ts, nhom)
        bien = RSA.bien_bang1_mo_ta(df, ung_vien, (nhom, ts.get("outcome"), ts.get("yeu_to_a"), ts.get("yeu_to_b"),
                                                   *ngoai))
        t1 = RSA.table1_descriptive(df, nhom, bien, kiem_dinh_nen=False, nhieu_muc=lua_chon)
        return {**t1, "bo_ngoai": ngoai} if ngoai else t1
    except (TuChoi, ValueError, ZeroDivisionError, KeyError) as e:
        return {"error": f"không dựng được Bảng 1: {e}"}


def _nhan_truong(study: str) -> Dict[str, str]:
    """{biến: nhãn} của từ điển G5 (hoặc bộ biến riêng G3) — tiêu đề cột của bảng đặc điểm từng nghiên cứu."""
    d = thu_muc_de_tai(study)
    tep = next((x for x in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if x.is_file()), None)
    if tep is None:
        return {}
    with tep.open(encoding="utf-8-sig", newline="") as fh:
        return {str(r.get("Variable / Field Name") or "").strip(): str(r.get("Field Label") or "").strip()
                for r in csv.DictReader(fh) if str(r.get("Variable / Field Name") or "").strip()}


def _gia_tri_o(v: Any, lua: Optional[Dict[str, str]]) -> Any:
    """Một ô của bảng đặc điểm: mã lựa chọn ⇒ nhãn từ điển; số nguyên ⇒ int; số thực/chuỗi giữ nguyên; trống ⇒ None."""
    if v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip()):
        return None
    if lua:
        return lua.get(_ma_nhom(v), _ma_nhom(v))
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):  # DataFrame.to_dict("records") trả kiểu Python gốc
        return _so_dem(v)
    return str(v).strip()


def _truong_tu_dien(study: str) -> Dict[str, Tuple[str, Dict[str, str]]]:
    """{biến: (kiểu trường, {mã: nhãn})} của từ điển G5 (hoặc bộ biến riêng G3) — cho bảng đặc điểm từng nghiên cứu.
    `yesno`/`truefalse` không khai danh mục trong từ điển REDCap nên máy đặt nhãn «Có»/«Không»; `calc` không có nhãn."""
    d = thu_muc_de_tai(study)
    tep = next((x for x in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if x.is_file()), None)
    if tep is None:
        return {}
    ra: Dict[str, Tuple[str, Dict[str, str]]] = {}
    with tep.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            kieu = (r.get("Field Type") or "").strip()
            lua: Dict[str, str] = {}
            if kieu in ("yesno", "truefalse"):
                lua = {"1": "Có", "0": "Không"}
            elif kieu in ("radio", "dropdown", "checkbox"):
                for muc in str(r.get("Choices, Calculations, OR Slider Labels") or "").split("|"):
                    ma, _, nhan = muc.partition(",")
                    if ma.strip() and nhan.strip():
                        lua[ma.strip()] = nhan.strip()
            ra[str(r.get("Variable / Field Name") or "").strip()] = (kieu, lua)
    return ra


def _gom_cot_dac_diem(hang: List[Dict[str, Any]], cot: Sequence[str], truong: Dict[str, Tuple[str, Dict[str, str]]],
                      ten: Dict[str, str], lua: Dict[str, Dict[str, str]], giu: Iterable[str]
                      ) -> Tuple[List[Dict[str, str]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(cột, giá trị từng nghiên cứu, cột giống nhau) ở dạng người đọc cần. 24/12/2026: Bảng 1 của bài tổng quan in tên
    biến máy `nguon_so_lieu___1`, mã 0/1 thay «Có»/«Không», và bảy cột tiêu chí chọn mang cùng một giá trị ở mọi dòng.

    - trường nhiều lựa chọn (REDCap `x___1`, `x___2`…) về MỘT cột, liệt kê lựa chọn được đánh dấu;
    - trường có/không ghi «Có»/«Không»;
    - trường có/không (kể cả trường máy tính 0/1) giống nhau ở mọi nghiên cứu rời khỏi bảng, trả riêng để nói một câu.
      Cột `giu` (tham số của phân tích: phân nhóm, «có trong tổng quan X») và miền nguy cơ sai lệch luôn ở lại."""
    giu_set, da_gom = {str(x) for x in giu}, set()
    cot_ra: List[Dict[str, str]] = []
    o: List[Dict[str, Any]] = [{} for _ in hang]
    giong: List[Dict[str, Any]] = []
    for c in map(str, cot):
        goc = c.split("___", 1)[0]
        if "___" in c and truong.get(goc, ("",))[0] == "checkbox":
            if goc in da_gom:
                continue
            da_gom.add(goc)
            muc = [(x, truong[goc][1].get(x.split("___", 1)[1], x.split("___", 1)[1])) for x in map(str, cot)
                   if x.startswith(goc + "___")]
            bien, gt = goc, ["; ".join(n for x, n in muc if _ma_nhom(r[x]) == "1") or None for r in hang]
        else:
            kieu, nhan_co_khong = truong.get(c, ("", {}))
            co_khong = kieu in ("yesno", "truefalse")
            bien, gt = c, [_gia_tri_o(r[c], nhan_co_khong if co_khong else lua.get(c)) for r in hang]
            if (len(hang) > 1 and c not in giu_set and (co_khong or (kieu == "calc" and gt[0] in (0, 1)))
                    and gt[0] is not None and len(set(gt)) == 1):
                giong.append({"bien": c, "nhan": ten.get(c) or c, "gia_tri": gt[0], "kieu": kieu})
                continue
        cot_ra.append({"bien": bien, "nhan": ten.get(bien) or bien})
        for d, x in zip(o, gt):
            d[bien] = x
    return cot_ra, o, giong


def bang_dac_diem_nghien_cuu(study: str, ts: Dict[str, Any], dung: Sequence[str]) -> Dict[str, Any]:
    """Bảng ĐẶC ĐIỂM TỪNG NGHIÊN CỨU được đưa vào tổng hợp (PRISMA 2020 mục 17, 22/11/2026) — thay «Bảng 1. Đặc điểm nền
    người tham gia» (trung bình gộp mọi nghiên cứu, khuôn nghiên cứu gốc) mà G7 từng chép cho tổng quan. Một dòng mỗi
    nghiên cứu ĐÃ VÀO phân tích (`dung` — nhãn nghiên cứu sau khi bỏ ca thiếu), cùng quần thể (`loc`); cột = biến của
    dữ liệu khoá qua bộ lọc Bảng 1 dùng chung, trừ nhãn nghiên cứu và số biến cố (trình bày ở bảng kết quả từng nghiên
    cứu); mã lựa chọn đổi sang nhãn từ điển G5, giá trị chép nguyên. Lỗi ⇒ {"error": …}."""
    import run_stats_analysis as RSA  # noqa: PLC0415

    nhan = ts["nhan_nghien_cuu"]
    # 11/12/2026 (bản đồ chứng cứ): tổng quan phạm vi không có cột biến cố — quần thể = nguồn có biến lập bản đồ
    ban_do = "cot" in ts and "su_kien_can_thiep" not in ts
    # 11/12/2026 (gộp mạng lưới, PRISMA-NMA mục 18): quần thể = thử nghiệm có đủ hai can thiệp + hiệu ứng + sai số
    # chuẩn; hiệu ứng và sai số chuẩn trình bày ở bảng kết quả từng nghiên cứu, không lặp ở bảng đặc điểm
    mang_luoi = "can_thiep_1" in ts and "hieu_ung" in ts
    if mang_luoi:
        can = [str(ts[k]) for k in LOAI["gop_mang_luoi"]]
    elif ban_do:
        can = [str(nhan), str(ts["cot"])]
    else:
        can = [str(ts[k]) for k in LOAI["gop"]] + ([str(ts["phan_nhom"])] if ts.get("phan_nhom") else [])
    try:
        df, _csv, _man = _doc_df_khoa(study, can, ts.get("loc"))
        bo = ((nhan, ts["hieu_ung"], ts["sai_so"]) if mang_luoi else
              (nhan,) if ban_do else (nhan, ts["su_kien_can_thiep"], ts["su_kien_chung"]))
        cot = RSA.bien_bang1_mo_ta(df, [c for c in df.columns if not str(c).startswith("_")], bo)
        lua, ten = _nhan_lua_chon(study, toi_thieu=2), _nhan_truong(study)
        dung_set = {str(x) for x in dung}
        hang_dung = [r for r in df.to_dict("records") if str(r[nhan]) in dung_set]
        giu = [x for v in ts.values() for x in (v if isinstance(v, (list, tuple)) else (v,)) if isinstance(x, str)]
        cot_ra, gia_tri, giong = _gom_cot_dac_diem(hang_dung, cot, _truong_tu_dien(study), ten, lua, giu)
        dong = [{"nghien_cuu": str(r[nhan]), "gia_tri": g} for r, g in zip(hang_dung, gia_tri)]
    except (TuChoi, ValueError, KeyError) as e:
        return {"error": f"không dựng được bảng đặc điểm từng nghiên cứu: {e}"}
    if not dong:
        return {"error": "không còn nghiên cứu nào của phân tích trong dữ liệu khoá"}
    return {"cot": cot_ra, "dong": dong, "k": len(dong), "giong_nhau": giong,
            "nhan_nghien_cuu": {"bien": nhan, "nhan": ten.get(nhan) or nhan},
            "ghi_chu": "Một dòng mỗi nghiên cứu được đưa vào tổng hợp; giá trị chép từ dữ liệu đã khoá, mã lựa chọn "
                       "đổi sang nhãn từ điển G5."}


def _ghi_nguyen_tu(p: Path, noi_dung: str) -> None:
    """Ghi tệp qua tệp tạm cùng thư mục + os.replace (không để tệp dở dang khi lỗi giữa chừng), xuống dòng LF."""
    import os  # noqa: PLC0415

    tam = p.with_name(f".{p.name}.tam")
    with tam.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(noi_dung)
    os.replace(tam, p)


# 08/12/2026 (chip «Hỗ trợ BIA trong SAP §16 và G6»): G6 «kinh_te» là CEA HAI NHÁNH trên dữ liệu bệnh nhân đã khoá
# (ΔC/ΔE, ICER, NMB, bootstrap, CEAC). Phân tích TÁC ĐỘNG NGÂN SÁCH (BIA) không có hai nhánh bệnh nhân để so — nó là mô
# hình tất định từ tham số SAP §16 (quy mô quần thể, mức chấp nhận, đơn giá; ISPOR BIA GPP II, PMID 24438712). Chạy CEA
# trên một đề tài BIA sẽ cho con số trả lời sai câu hỏi ⇒ TỪ CHỐI (fail-closed) và chỉ đúng công cụ.
BIA_TU_CHOI = ("SAP §16 khai phân tích TÁC ĐỘNG NGÂN SÁCH (BIA) — G6 «kinh_te» chỉ chạy CEA hai nhánh trên dữ liệu đã "
               "khoá (ICER/NMB/bootstrap), không áp cho BIA. BIA là mô hình tất định từ tham số SAP §16: chạy "
               "`python3 tools/health_econ_calc.py bia --population … --uptake … --cost-new … --cost-current …` (kèm "
               "--param/--scenario theo SAP §16; ISPOR BIA GPP II, PMID 24438712)")


def sap_bia_thuan(d: Path, study: str, goc_so_cai: Optional[Path] = None) -> bool:
    """SAP khai §16 «Loại phân tích» là BIA thuần (không kèm CEA/CUA/CBA)? Đọc từ HỢP ĐỒNG SAP máy đọc
    (`hop_dong_sap`); hợp đồng vắng/không hợp lệ hay không có §16 ⇒ False (chốt khoá G4 và đối chiếu SAP lo phần đó)."""
    import hop_dong_sap as HD  # noqa: PLC0415
    import run_g4_auto as G4A  # noqa: PLC0415 — một định nghĩa «BIA thuần» dùng chung với khuôn §16

    hd = HD.doc_hop_le(Path(d), study, goc_so_cai)
    if not HD.co_muc(hd, 16):
        return False
    return G4A.la_bia_thuan({"loai_phan_tich": HD.nhan(hd, 16, "Loại phân tích")})


def _g4_da_khoa(study: str) -> None:
    import run_stats_analysis as RSA  # noqa: PLC0415

    ok, ly_do = RSA._g4_khoa_song(study)
    if not ok:
        raise TuChoi(f"SAP (G4) chưa khoá — không chạy phân tích chính: {ly_do}")


# ─────────────────────────────── kịch bản R / SPSS ───────────────────────────────
def _r_loi_ich_rong(y: str, cv: List[str], nguong: Sequence[float], phi_tuyen: Sequence[str]) -> str:
    """R tính lại lợi ích ròng tại từng ngưỡng và tỷ số hợp lý của phần phi tuyến; cơ sở spline do Hmisc dựng nên phép
    kiểm chéo bắt được cả lỗi công thức spline."""
    ra = ("lir <- function(yy, pp, t) mean(pp >= t & yy == 1) - mean(pp >= t & yy == 0) * t / (1 - t)\n"
          f"nguong <- c({', '.join(repr(float(v)) for v in nguong)})\n") if nguong else ""
    if nguong:
        ra += ('for (i in seq_along(nguong)) {\n'
               f'  ghi(paste0("loi_ich_rong_", i), lir(df[["{y}"]], p, nguong[i]))\n'
               f'  ghi(paste0("can_thiep_tat_ca_", i), lir(df[["{y}"]], rep(1, nrow(df)), nguong[i])) }}\n')
    if phi_tuyen:
        pv = ", ".join(map(repr, PHAN_VI_NUT))
        ra += (f"them <- list(); kn <- glm.control(epsilon = 1e-14, maxit = 200); X0 <- model.matrix(m)\n"
               f"for (b in c({', '.join(json.dumps(b) for b in phi_tuyen)})) {{\n"
               "  x <- as.numeric(scale(df[[b]])); nut <- quantile(x, c(" + pv + "), names = FALSE)\n"
               "  if (min(diff(nut)) <= 0) next\n"
               "  them[[b]] <- Hmisc::rcspline.eval(x, knots = nut, inclx = FALSE)\n"
               f'  ghi(paste0("phi_tuyen_chi2_", b), deviance(m) - glm.fit(cbind(X0, them[[b]]), df[["{y}"]], '
               "family = binomial(), control = kn)$deviance) }\n"
               'if (length(them) > 0) ghi("phi_tuyen_chi2_chung", deviance(m) - glm.fit(cbind(X0, '
               f'do.call(cbind, them)), df[["{y}"]], family = binomial(), control = kn)$deviance)\n')
    return ra


def _r_hieu_nang_theo(y: str, theo: Sequence[str]) -> str:
    """R tính lại hiệu năng của mô hình `m` (đã khớp trên mọi người) ở từng mức của các cột phân nhóm: pROC, glm theo
    nguy cơ thang logit, tổng quan sát trên tổng nguy cơ dự báo. Mức chỉ có một giá trị kết cục thì bỏ như Python."""
    if not theo:
        return ""
    return (f'lp0 <- predict(m, type = "link"); y0 <- df[["{y}"]]\n'
            f"for (b in c({', '.join(json.dumps(c) for c in theo)})) {{\n"
            '  g <- sub("\\\\.0+$", "", trimws(as.character(df[[b]]))); g[is.na(g)] <- ""\n'
            '  for (k in setdiff(unique(g), "")) {\n'
            "    i <- g == k; if (length(unique(y0[i])) < 2) next\n"
            '    ghi(paste0("hn_c_", b, "_", k), as.numeric(pROC::auc(pROC::roc(y0[i], lp0[i], levels = c(0, 1), '
            'direction = "<", quiet = TRUE))))\n'
            '    ghi(paste0("hn_oe_", b, "_", k), sum(y0[i]) / sum(p[i]))\n'
            '    ghi(paste0("hn_brier_", b, "_", k), mean((y0[i] - p[i])^2))\n'
            '    ghi(paste0("hn_do_doc_", b, "_", k), coef(glm(y0[i] ~ lp0[i], family = binomial(), '
            "control = glm.control(epsilon = 1e-14, maxit = 200)))[[2]]) } }\n")


def _r_bootstrap(y: str, cv: List[str], B: int, hat: int = HAT_GIONG_BOOT, nguong: Sequence[float] = ()) -> str:
    """R: CÙNG thuật toán bootstrap lạc quan với Python (lặp tay, glm) + rms::validate làm tham chiếu ngoài cho C và độ
    dốc. Ghi chỉ số hiệu chỉnh + sai số Monte Carlo để đối chiếu."""
    ct = f'{y} ~ {" + ".join(cv)}'
    return (
        "# ── Hiệu chỉnh lạc quan bằng bootstrap (Harrell) — cùng thuật toán với Python ──\n"
        "auc_mw <- function(yy, xx) { r <- rank(xx); n1 <- sum(yy == 1); n0 <- length(yy) - n1\n"
        "  (sum(r[yy == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0) }\n"
        "chi_so <- function(yy, lp) c(auc_mw(yy, lp), coef(glm(yy ~ lp, family = binomial()))[2],\n"
        "  coef(glm(yy ~ 1, offset = lp, family = binomial()))[1]"
        + (",\n  sapply(nguong, function(t) lir(yy, plogis(lp), t)))\n" if nguong else ")\n") +
        f"m0 <- glm({ct}, data = df, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 200))\n"
        f"yy <- df[[\"{y}\"]]; X <- model.matrix(m0)\n"
        "bk <- chi_so(yy, as.vector(X %*% coef(m0)))\n"
        f"set.seed({int(hat)}); n <- nrow(df); LQ <- NULL; bo <- 0\n"
        f"for (b in seq_len({B})) {{\n"
        "  idx <- sample.int(n, n, replace = TRUE); yb <- yy[idx]; xb <- X[idx, , drop = FALSE]\n"
        "  if (sum(yb) %in% c(0, n)) { bo <- bo + 1; next }\n"
        "  mb <- tryCatch(suppressWarnings(glm.fit(xb, yb, family = binomial(), control = glm.control(1e-10, 200))),\n"
        "                 error = function(e) NULL)\n"
        "  if (is.null(mb) || !mb$converged) { bo <- bo + 1; next }\n"
        "  LQ <- rbind(LQ, chi_so(yb, as.vector(xb %*% mb$coefficients)) -\n"
        "              chi_so(yy, as.vector(X %*% mb$coefficients)))\n"
        "}\n"
        "tb <- colMeans(LQ); mc <- apply(LQ, 2, sd) / sqrt(nrow(LQ))\n"
        'ghi("c_hieu_chinh", bk[1] - tb[1]); ghi("do_doc_hieu_chinh", bk[2] - tb[2]); '
        'ghi("citl_hieu_chinh", bk[3] - tb[3])\n'
        'ghi("mcse_c", mc[1]); ghi("mcse_do_doc", mc[2]); ghi("mcse_citl", mc[3]); ghi("B_hop_le", nrow(LQ))\n'
        + ('for (i in seq_along(nguong)) { ghi(paste0("loi_ich_rong_hieu_chinh_", i), bk[3 + i] - tb[3 + i])\n'
           '  ghi(paste0("mcse_loi_ich_rong_", i), mc[3 + i]) }\n' if nguong else "") +
        "# Tham chiếu ngoài: rms::validate (bootstrap của rms, cùng B) — C hiệu chỉnh = 0,5 + Dxy/2\n"
        f"set.seed({int(hat)}); v <- rms::validate(rms::lrm({ct}, data = df, x = TRUE, y = TRUE), B = {B})\n"
        'ghi("rms_c_hieu_chinh", 0.5 + v["Dxy", "index.corrected"] / 2); '
        'ghi("rms_do_doc_hieu_chinh", v["Slope", "index.corrected"]); ghi("rms_B_hop_le", v["Dxy", "n"])\n'
        "print(v)\n"
    )


def so_khop_bootstrap(bt: Dict[str, Any], r: Dict[str, float]) -> Dict[str, Any]:
    """Đối chiếu chỉ số bootstrap Python ↔ R theo SAI SỐ MONTE CARLO: hai phía cùng thuật toán, khác bộ sinh số ⇒
    |Py − R| ≤ z(1 − α/2)·√(MCSE_Py² + MCSE_R²).

    R tự lặp ↔ rms::validate: cùng set.seed thì rms rút ĐÚNG các mẫu bootstrap như vòng lặp tay (đo 22/11/2026: C trùng
    tuyệt đối, độ dốc lệch 7e-10 do ngưỡng hội tụ lrm ≠ glm.fit) ⇒ khi CẢ HAI giữ đủ B lần, so TẤT ĐỊNH |Δ| ≤ 1e-6 —
    phép này bắt lỗi cách tính chỉ số (C, độ dốc) của vòng lặp tay, thứ dung sai Monte Carlo để lọt. Có lần bị bỏ (tách
    hoàn toàn, không hội tụ) thì hai bên có thể bỏ khác lần ⇒ mẫu không còn trùng ⇒ dung sai z·√2·MCSE_R."""
    from scipy.stats import norm  # noqa: PLC0415

    z = float(norm.ppf(1 - ALPHA_BOOT / 2))
    lech, chi_tiet = [], []
    for k, kr in (("c", "c"), ("do_doc", "do_doc"), ("citl", "citl")):
        khoa = f"{k}_hieu_chinh"
        if khoa not in r or f"mcse_{kr}" not in r:
            lech.append(f"{khoa}: R thiếu")
            continue
        tol = z * (bt["mcse"][k] ** 2 + r[f"mcse_{kr}"] ** 2) ** 0.5
        d = abs(bt[khoa] - r[khoa])
        chi_tiet.append(f"{khoa}: Python {bt[khoa]:.4f} · R {r[khoa]:.4f} · |Δ| {d:.4f} ≤ {tol:.4f}")
        if d > tol:
            lech.append(f"{khoa}: |Δ| {d:.4f} > dung sai Monte Carlo {tol:.4f}")
    for i, (v, mc) in enumerate(zip(bt.get("loi_ich_rong_hieu_chinh") or [], bt.get("loi_ich_rong_mcse") or []), 1):
        khoa = f"loi_ich_rong_hieu_chinh_{i}"
        if khoa not in r or f"mcse_loi_ich_rong_{i}" not in r:
            lech.append(f"{khoa}: R thiếu")
            continue
        # + 1e-9: ngưỡng thấp tới mức mọi người đều dương tính ở mọi mẫu thì hai sai số Monte Carlo đều gần 0
        tol = z * (mc ** 2 + r[f"mcse_loi_ich_rong_{i}"] ** 2) ** 0.5 + 1e-9
        d = abs(v - r[khoa])
        chi_tiet.append(f"{khoa}: Python {v:.5f} · R {r[khoa]:.5f} · |Δ| {d:.5f} ≤ {tol:.5f}")
        if d > tol:
            lech.append(f"{khoa}: |Δ| {d:.5f} > dung sai Monte Carlo {tol:.5f}")
    cung_mau = (r.get("B_hop_le") is not None and r.get("B_hop_le") == r.get("rms_B_hop_le") == bt.get("B"))
    for k, kr in (("c", "rms_c_hieu_chinh"), ("do_doc", "rms_do_doc_hieu_chinh")):
        if kr in r and f"{k}_hieu_chinh" in r:
            tol = DUNG_SAI_CUNG_MAU if cung_mau else z * 2 ** 0.5 * r[f"mcse_{k}"]
            d = abs(r[f"{k}_hieu_chinh"] - r[kr])
            chi_tiet.append(f"R tự lặp ↔ rms::validate {k} ({'cùng mẫu, tất định' if cung_mau else 'Monte Carlo'}): "
                            f"|Δ| {d:.2g} ≤ {tol:.2g}")
            if d > tol:
                lech.append(f"R tự lặp ↔ rms::validate {k}: |Δ| {d:.4f} > {tol:.4f}")
    return {"trang_thai": "KHOP" if not lech else "LECH", "lech": lech, "chi_tiet": chi_tiet,
            "dung_sai": f"z(1 − {ALPHA_BOOT:g}/2) = {z:.3f} × sai số Monte Carlo"}


#: Mã R tính bảng cặp và KTC 95% square-and-add của Newcombe (phương pháp 10, PMID 9839354) cho hiệu hai tỷ lệ GHÉP CẶP
#: trên hai vectơ 0/1 `x` (trước), `y` (sau) độ dài `n` — đặt `ci_lo`, `ci_hi`. MỘT bản dùng chung cho kịch bản R kiểm
#: chéo (`kich_ban_r`, đã đối chiếu KHOP với `kc_newcombe_ghep_cap`) và 03_analysis.R của gói G6 (`run_g6_auto`,
#: 05/12/2026 — guardrail R6 đòi script phân tích có KTC; trước đó 03 chỉ có McNemar + hiệu tỷ lệ).
R_NEWCOMBE_GHEP_CAP = (
    'a <- sum(x == 1 & y == 1); b <- sum(x == 1 & y == 0); c <- sum(x == 0 & y == 1)\n'
    'dd <- n - a - b - c; p1 <- (a + c) / n; p2 <- (a + b) / n  # p1 = tỷ lệ SAU, p2 = TRƯỚC\n'
    '# KTC square-and-add Newcombe (phương pháp 10): Wilson = prop.test(correct = FALSE)\n'
    'w1 <- suppressWarnings(prop.test(a + c, n, correct = FALSE))$conf.int\n'
    'w2 <- suppressWarnings(prop.test(a + b, n, correct = FALSE))$conf.int\n'
    'A <- (a + b) * (c + dd) * (a + c) * (b + dd); B <- a * dd - b * c\n'
    'C <- if (B > n / 2) B - n / 2 else if (B >= 0) 0 else B; phi <- if (A == 0) 0 else C / sqrt(A)\n'
    'ci_lo <- (p1 - p2) - sqrt(max(0, (p1 - w1[1])^2 - 2 * phi * (p1 - w1[1]) * (w2[2] - p2) + (w2[2] - p2)^2))\n'
    'ci_hi <- (p1 - p2) + sqrt(max(0, (p2 - w2[1])^2 - 2 * phi * (p2 - w2[1]) * (w1[2] - p1) + (w1[2] - p1)^2))\n')

#: đo lặp (06/12/2026) — đọc dữ liệu dài, đổi tên cột về dl_* (cùng tên với SPSS)
R_DO_LAP_DAU = ('d <- data.frame(dl_ma = as.character(df[["{ma}"]]), dl_t = as.numeric(df[["{t}"]]), '
                'dl_y = as.numeric(df[["{y}"]]), stringsAsFactors = FALSE)\n')
#: đo lặp dạng RỘNG (06/12/2026): mỗi lần đo một cột ⇒ R tự xếp chồng thành dạng dài, bỏ ô trống (lần đo thiếu) — cùng
#: quy tắc với doc_du_lieu_do_lap_rong nhưng mã độc lập, nên kiểm chéo bắt được cả lỗi chuyển dạng
R_DO_LAP_RONG = ('cot <- c({cot}); moc <- c({moc})\n'
                 'd <- do.call(rbind, lapply(seq_along(cot), function(i) data.frame(\n'
                 '  dl_ma = as.character(df[["{ma}"]]), dl_t = moc[i], dl_y = as.numeric(df[[cot[i]]]){g},\n'
                 '  stringsAsFactors = FALSE)))\n'
                 'd <- d[!is.na(d$dl_y), ]\n')
#: LMM: lme4::lmer REML (bobyqa, rhoend 1e-12 — mặc định 2e-7 lệch thành phần phương sai ~1e-5) + bậc tự do
#: Satterthwaite của pbkrtest::SATmodcomp (hệ số chặn: mô hình nhỏ «~ . - 1»; ma trận L của SATmodcomp lỗi ở
#: pbkrtest 0.5.5)
R_DO_LAP_LMM = (
    'suppressMessages({library(lme4); library(pbkrtest)})\n'
    'm <- lmer(update(f, . ~ . + (1 | dl_ma)), data = d, REML = TRUE,\n'
    '          control = lmerControl(optimizer = "bobyqa", optCtrl = list(rhoend = 1e-12, maxfun = 1e5)))\n'
    'b <- fixef(m); s <- sqrt(diag(as.matrix(vcov(m))))\n'
    'vc <- as.data.frame(VarCorr(m)); su <- vc$vcov[vc$grp == "dl_ma"]; se2 <- vc$vcov[vc$grp == "Residual"]\n'
    'bien <- isSingular(m)  # σ²ᵤ = 0: Python không so bậc tự do/p/KTC\n'
    'for (k in names(ten)) {\n'
    '  nm <- ten[[k]]; ghi(paste0(k, "_uoc"), b[[nm]]); ghi(paste0(k, "_se"), s[[nm]])\n'
    '  if (!bien) {\n'
    '    dd <- getSAT(SATmodcomp(m, if (nm == "(Intercept)") ~ . - 1 else nm), "ddf"); q <- qt(0.975, dd)\n'
    '    ghi(paste0("df_", k), dd); ghi(paste0(k, "_p"), 2 * pt(-abs(b[[nm]] / s[[nm]]), dd))\n'
    '    ghi(paste0(k, "_ci_duoi"), b[[nm]] - q * s[[nm]]); ghi(paste0(k, "_ci_tren"), b[[nm]] + q * s[[nm]])\n'
    '  }\n}\n'
    'ghi("sigma2_u", su); ghi("sigma2_e", se2); ghi("icc", su / (su + se2))\nprint(summary(m))\n')
#: GEE: geepack::geeglm tương quan trao đổi được, tham số tỷ lệ ước lượng (= statsmodels ddof_scale = 0), sai số chuẩn
#: vững (san.se); epsilon 1e-10 (mặc định 1e-4 lệch hệ số nhị phân ~2e-6). KTC/p theo z như Python.
R_DO_LAP_GEE = (
    'suppressMessages(library(geepack))\n'
    'g <- geeglm(f, id = dl_ma, data = d, family = {ho}, corstr = "exchangeable",\n'
    '            control = geese.control(epsilon = 1e-10, maxit = 200))\n'
    'b <- coef(g); s <- summary(g)$coefficients[, "Std.err"]; names(s) <- names(b)\n'
    'for (k in names(ten)) {{\n'
    '  nm <- ten[[k]]; z <- b[[nm]] / s[[nm]]\n'
    '  ghi(paste0(k, "_uoc"), b[[nm]]); ghi(paste0(k, "_se"), s[[nm]]); ghi(paste0(k, "_p"), 2 * pnorm(-abs(z)))\n'
    '  ghi(paste0(k, "_ci_duoi"), b[[nm]] - qnorm(0.975) * s[[nm]])\n'
    '  ghi(paste0(k, "_ci_tren"), b[[nm]] + qnorm(0.975) * s[[nm]])\n'
    '}}\nghi("alpha", g$geese$alpha)\n{scale}print(summary(g))\n')


#: nguy cơ cạnh tranh (06/12/2026, M2) — survival: finegray + coxph(cluster = id) cho Fine–Gray, coxph theo nguyên
#: nhân, survfit Aalen–Johansen (sai số chuẩn infinitesimal jackknife), tt() cho nhóm × log t. Breslow + timefix =
#: FALSE ở mọi lời gọi (Python so thời điểm bằng nhau tuyệt đối; aeqSurv của survival gộp thời điểm gần trùng).
R_CANH_TRANH = (
    'suppressMessages(library(survival))\n'
    'd <- data.frame(cr_t = as.numeric(df[["{t}"]]), cr_e = as.numeric(df[["{e}"]]), '
    'cr_g = as.numeric(df[["{g}"]]){hb})\n'
    'd$cr_ev <- factor(d$cr_e, 0:2, c("kd", "qt", "ct")); d$cr_id <- seq_len(nrow(d))\n'
    'ten <- c({ten}); vp <- "{vp}"; ghi("n", nrow(d))\n'
    'kd <- coxph.control(timefix = FALSE)\n'
    'hs <- function(tien, m) {{ b <- coef(m); s <- sqrt(diag(vcov(m)))\n'
    '  for (i in seq_along(ten)) {{ ghi(sprintf("%s_%s_uoc", tien, ten[i]), b[i]); '
    'ghi(sprintf("%s_%s_se", tien, ten[i]), s[i]) }} }}\n'
    'fgd <- finegray(Surv(cr_t, cr_ev) ~ ., data = d, etype = "qt", timefix = FALSE)\n'
    'm_fg <- coxph(as.formula(paste("Surv(fgstart, fgstop, fgstatus) ~", vp)), data = fgd, weights = fgwt, '
    'cluster = cr_id, ties = "breslow", control = kd)\n'
    'hs("fg", m_fg); print(summary(m_fg))\n'
    'm1 <- coxph(as.formula(paste("Surv(cr_t, cr_e == 1) ~", vp)), data = d, ties = "breslow", control = kd)\n'
    'hs("cs1", m1); print(summary(m1))\n'
    'if (any(d$cr_e == 2)) {{ m2 <- coxph(as.formula(paste("Surv(cr_t, cr_e == 2) ~", vp)), data = d, '
    'ties = "breslow", control = kd); hs("cs2", m2); print(summary(m2)) }}\n'
    'moc <- {moc}\n'
    'for (gg in 0:1) {{ f <- survfit(Surv(cr_t, cr_ev) ~ 1, data = d[d$cr_g == gg, ], timefix = FALSE)\n'
    '  s <- summary(f, times = moc)\n'
    '  for (j in seq_along(moc)) for (kk in 1:2) {{ cot <- which(f$states == c("qt", "ct")[kk])\n'
    '    ghi(sprintf("cif_%d_%d_%d_uoc", gg, kk, j - 1), s$pstate[j, cot])\n'
    '    ghi(sprintf("cif_%d_%d_%d_se", gg, kk, j - 1), s$std.err[j, cot]) }} }}\n'
    'm_tt <- coxph(as.formula(paste("Surv(fgstart, fgstop, fgstatus) ~", vp, "+ tt(cr_g)")), '
    'tt = function(x, t, ...) x * log(t), data = fgd, weights = fgwt, cluster = cr_id, ties = "breslow", '
    'control = kd)\n'
    'k <- length(coef(m_tt)); ghi("tt_uoc", coef(m_tt)[k]); ghi("tt_se", sqrt(vcov(m_tt)[k, k]))\n')


#: điểm xu hướng (06/12/2026, M3) — glm logistic (điểm xu hướng) rồi glm có trọng số y ~ nhóm, sai số chuẩn
#: sandwich::sandwich (HC0) — gaussian (md/rd), quasipoisson log (rr), quasibinomial logit (or); hiệu chuẩn hoá và cỡ
#: mẫu hiệu dụng cùng công thức mo_hinh_diem_xu_huong. Đo 06/12/2026: khớp Python tới 1e-13.
R_DIEM_XU_HUONG = (
    'suppressMessages(library(sandwich))\n'
    'd <- data.frame(ps_y = as.numeric(df[["{y}"]]), ps_t = as.numeric(df[["{g}"]]){hb})\n'
    'ten <- c({ten}); uoc <- "{uoc}"; ghi("n", nrow(d))\n'
    'm <- glm(as.formula(paste("ps_t ~", paste(names(d)[-(1:2)], collapse = " + "))), family = binomial(), data = d, '
    'control = glm.control(epsilon = 1e-14, maxit = 200))\n'
    'b <- coef(m); s <- sqrt(diag(vcov(m)))\n'
    'for (k in seq_along(b)) {{ ghi(sprintf("ps_%s_uoc", c("hang_so", ten)[k]), b[k]); '
    'ghi(sprintf("ps_%s_se", c("hang_so", ten)[k]), s[k]) }}\n'
    'print(summary(m)); e <- fitted(m)\n'
    'w <- if (uoc == "ATE") ifelse(d$ps_t == 1, 1 / e, 1 / (1 - e)) else ifelse(d$ps_t == 1, 1, e / (1 - e))\n'
    'ho <- {ho}\n'
    'for (nm in names(ho)) tryCatch({{\n'
    '  f <- glm(ps_y ~ ps_t, data = d, weights = w, family = ho[[nm]], '
    'control = glm.control(epsilon = 1e-14, maxit = 200))\n'
    '  V <- sandwich(f); ghi(paste0(nm, "_uoc"), coef(f)[2]); ghi(paste0(nm, "_se"), sqrt(V[2, 2]))\n'
    '}}, error = function(e) message(nm, ": ", conditionMessage(e)))\n'
    'smd <- function(x, w) {{ bin <- all(x %in% c(0, 1))\n'
    '  mv <- function(g) {{ xx <- x[d$ps_t == g]; ww <- w[d$ps_t == g]; mu <- sum(ww * xx) / sum(ww)\n'
    '    v <- if (bin) mu * (1 - mu) else sum(ww) / (sum(ww)^2 - sum(ww^2)) * sum(ww * (xx - mu)^2); c(mu, v) }}\n'
    '  a1 <- mv(1); a0 <- mv(0); (a1[1] - a0[1]) / sqrt((a1[2] + a0[2]) / 2) }}\n'
    'for (j in seq_along(ten)) {{ x <- d[[j + 2]]; ghi(paste0("smd_truoc_", ten[j]), smd(x, rep(1, nrow(d))))\n'
    '  ghi(paste0("smd_sau_", ten[j]), smd(x, w)) }}\n'
    'for (g in 0:1) {{ ww <- w[d$ps_t == g]; ghi(sprintf("ess_%d", g), sum(ww)^2 / sum(ww^2)) }}\n')


#: kết cục đếm (06/12/2026, M4) — MASS::glm.nb (θ hợp lý cực đại, β IRLS; sai số chuẩn summary = thông tin Fisher tại
#: θ̂) + glm Poisson cho log hợp lý của kiểm định tỷ số hợp lý. Đo 06/12/2026: khớp Python tới 1e-12.
R_NHI_THUC_AM = (
    'suppressMessages(library(MASS))\n'
    'd <- data.frame(na_y = as.numeric(df[["{y}"]]), na_t = as.numeric(df[["{g}"]]){hb}{tg})\n'
    'ten <- c("hang_so", "nhom"{ten}); ghi("n", nrow(d))\n'
    'fo <- as.formula("{cong_thuc}")\n'
    'm <- glm.nb(fo, data = d, control = glm.control(epsilon = 1e-14, maxit = 200))\n'
    's <- summary(m)$coefficients\n'
    'for (k in seq_len(nrow(s))) {{ ghi(sprintf("b_%s_uoc", ten[k]), s[k, 1]); ghi(sprintf("b_%s_se", ten[k]), '
    's[k, 2]) }}\n'
    'ghi("theta_uoc", m$theta); ghi("alpha_uoc", 1 / m$theta); ghi("ll_nb", as.numeric(logLik(m)))\n'
    '# SE theo thông tin QUAN SÁT đồng thời (β, α = 1/θ) — công thức SPSS GENLIN; cộng tổng theo j trực tiếp\n'
    'a <- 1 / m$theta; mu <- fitted(m); X <- model.matrix(m); yy <- d$na_y; u <- 1 + a * mu\n'
    'Ibb <- crossprod(X, X * (mu * (1 + a * yy) / u^2)); Iba <- colSums(X * ((yy - mu) * mu / u^2))\n'
    'Sj <- vapply(yy, function(v) {{ j <- seq_len(v) - 1; sum(j^2 / (1 + a * j)^2) }}, numeric(1))\n'
    'Iaa <- sum(Sj + 2 / a^3 * log(u) - 2 / a^2 * mu / u - (yy + 1 / a) * mu^2 / u^2)\n'
    'J <- rbind(cbind(Ibb, Iba), c(Iba, Iaa)); V <- tryCatch(diag(solve(J)), error = function(e) NA)\n'
    'if (all(is.finite(V)) && all(V > 0)) for (k in seq_len(ncol(X))) ghi(sprintf("b_%s_se_qs", ten[k]), '
    'sqrt(V[k]))\n'
    'p <- glm(fo, data = d, family = poisson(), control = glm.control(epsilon = 1e-14, maxit = 200))\n'
    'ghi("ll_poisson", as.numeric(logLik(p)))\n'
    'print(summary(m)); print(exp(cbind(IRR = coef(m), confint.default(m))))\n')


#: đồng thuận (06/12/2026, M5) — Bland–Altman bằng mean/sd/qt + lm(d ~ m) (chệch tỷ lệ), shapiro.test, ICC(A,1)
#: bằng irr::icc(model = "twoway", type = "agreement", unit = "single"). Đo 06/12/2026: khớp Python tới 1e-14.
R_DONG_THUAN = (
    'a <- as.numeric(df[["{a}"]]); b <- as.numeric(df[["{b}"]]); d <- a - b; m <- (a + b) / 2; n <- length(d)\n'
    's <- sd(d); tq <- qt(0.975, n - 1); se <- sqrt(3 * s^2 / n)\n'
    'ghi("n", n); ghi("bias", mean(d)); ghi("dlc", s)\n'
    'ghi("bias_ktc_duoi", mean(d) - tq * s / sqrt(n)); ghi("bias_ktc_tren", mean(d) + tq * s / sqrt(n))\n'
    'for (k in c("duoi", "tren")) {{ g <- mean(d) + ifelse(k == "duoi", -1.96, 1.96) * s; ghi(paste0("loa_", k), g)\n'
    '  ghi(paste0("loa_", k, "_ktc_duoi"), g - tq * se); ghi(paste0("loa_", k, "_ktc_tren"), g + tq * se) }}\n'
    'f <- summary(lm(d ~ m))$coefficients\n'
    'ghi("chech_do_doc", f[2, 1]); ghi("chech_se", f[2, 2]); ghi("chech_p", f[2, 4])\n'
    'ic <- irr::icc(cbind(a, b), model = "twoway", type = "agreement", unit = "single"); ghi("icc", ic$value)\n'
    'if (is.finite(ic$lbound) && is.finite(ic$ubound)) {{ ghi("icc_duoi", ic$lbound); ghi("icc_tren", ic$ubound) }}\n'
    'if (n <= 5000) {{ sw <- shapiro.test(d); ghi("sw_w", unname(sw$statistic)); ghi("sw_p", sw$p.value) }}\n'
    'print(ic); print(summary(lm(d ~ m)))\n')


def kich_ban_r(loai: str, ts: Dict[str, Any], csv_p: Path, ra: Path) -> str:
    dau = (f'# R — {loai} (sinh bởi phan_tich_thiet_ke_dac_thu.py; chạy được trong RStudio)\n'
           f'df <- read.csv("{csv_p.as_posix()}", stringsAsFactors = FALSE, check.names = FALSE)\n'
           f'out <- file("{ra.as_posix()}", "w", encoding = "UTF-8")\n'
           'ghi <- function(k, v) writeLines(sprintf("%s=%.15g", k, v), out)\n')
    if loai == "chan_doan":
        y, x, ng = ts["tham_chieu"], ts["chi_so"], float(ts["nguong"])
        than = (f'r <- pROC::roc(df[["{y}"]], df[["{x}"]], levels = c(0, 1), direction = "<", quiet = TRUE)\n'
                'ghi("auc", as.numeric(pROC::auc(r)))\n'
                f'print(pROC::ci.auc(r))  # KTC DeLong (tham khảo)\n'
                f'duong <- df[["{x}"]] >= {ng!r}\n'
                f'ghi("tp", sum(duong & df[["{y}"]] == 1)); ghi("tn", sum(!duong & df[["{y}"]] == 0))\n'
                f'ghi("do_nhay", mean(duong[df[["{y}"]] == 1])); ghi("do_dac_hieu", mean(!duong[df[["{y}"]] == 0]))\n')
    elif loai == "du_bao":
        y, cv = ts["outcome"], list(ts["covariates"])
        than = (f'm <- glm({y} ~ {" + ".join(cv)}, data = df, family = binomial(), '
                'control = glm.control(epsilon = 1e-14, maxit = 200))\n'
                'p <- fitted(m)\n'
                f'ghi("c_statistic", as.numeric(pROC::auc(pROC::roc(df[["{y}"]], p, levels = c(0, 1), direction = "<", '
                'quiet = TRUE))))\n'
                f'ghi("brier", mean((df[["{y}"]] - p)^2))\n'
                + "".join(f'ghi("or_{c}", exp(coef(m)[["{c}"]]))\n' for c in cv)
                + 'print(summary(m)); print(exp(cbind(OR = coef(m), confint.default(m))))\n'
                + _r_loi_ich_rong(y, cv, ts.get("nguong_quyet_dinh") or [], ts.get("kiem_phi_tuyen") or [])
                + _r_hieu_nang_theo(y, ts.get("hieu_nang_theo") or [])
                + (_r_bootstrap(y, cv, int(ts["bootstrap"]), hat_giong_cua(ts, HAT_GIONG_BOOT),
                                ts.get("nguong_quyet_dinh") or [])
                   if ts.get("bootstrap") else
                   '# Hiệu chỉnh lạc quan (bootstrap 200 lần, seed cố định) — C hiệu chỉnh = Dxy/2 + 0.5:\n'
                   f'set.seed({hat_giong_cua(ts, HAT_GIONG_BOOT)}); v <- rms::validate(rms::lrm({y} ~ '
                   f'{" + ".join(cv)}, data = df, x = TRUE, '
                   'y = TRUE), B = 200)\nprint(v)\n'))
    elif loai == "gop":
        la_mh = ts.get("cach_gop") == "mantel_haenszel"  # 23/12/2026: SAP định trước cách tính kiểu RevMan
        la_hk = ts.get("cach_gop") in CACH_GOP_HK
        # 24/12/2026: REML siết ngưỡng hội tụ (mặc định 1e-5 của metafor lệch τ² ở chữ số thứ sáu)
        pp_r = ('method = "REML", control = list(threshold = 1e-12, maxiter = 1000)'
                if ts.get("cach_gop") in CACH_GOP_REML else 'method = "DL"')
        # một hàm gộp dùng cho cả tổng lẫn từng phân nhóm: RR Mantel–Haenszel trên số đếm gốc, Q quanh nó, τ² DL từ Q đó
        ham_mh = ('gop_mh <- function(i) {\n'
                  '  f <- metafor::rma.mh(measure = "RR", ai = aa[i], n1i = m1[i], ci = cc[i], n2i = m0[i], '
                  'correct = FALSE)\n'
                  '  w <- 1 / es$vi[i]; k <- length(i)\n'
                  '  q <- if (k > 1) sum(w * (es$yi[i] - as.numeric(f$b))^2) else 0\n'
                  '  t2 <- if (k > 1) max(0, (q - (k - 1)) / (sum(w) - sum(w^2) / sum(w))) else 0\n'
                  '  list(co_dinh = f, q = q, m = metafor::rma(yi, vi, data = es[i, ], tau2 = t2)) }\n'
                  f'aa <- df[["{ts["su_kien_can_thiep"]}"]]; m1 <- df[["{ts["n_can_thiep"]}"]]\n'
                  f'cc <- df[["{ts["su_kien_chung"]}"]]; m0 <- df[["{ts["n_chung"]}"]]\n')
        than = (f'es <- metafor::escalc(measure = "RR", ai = df[["{ts["su_kien_can_thiep"]}"]], '
                f'n1i = df[["{ts["n_can_thiep"]}"]], ci = df[["{ts["su_kien_chung"]}"]], '
                f'n2i = df[["{ts["n_chung"]}"]], '
                f'slab = df[["{ts["nhan_nghien_cuu"]}"]])\n'
                + (ham_mh + 'mh <- gop_mh(seq_len(nrow(es))); m <- mh$m\n' if la_mh else
                   f'm0r <- metafor::rma(yi, vi, data = es, {pp_r})\n'
                   + ('m <- update(m0r, test = "knha")\n'
                      'ghi("ci_duoi_thuong", exp(m0r$ci.lb)); ghi("ci_tren_thuong", exp(m0r$ci.ub))\n' if la_hk else
                      'm <- m0r\n')) +
                'ghi("rr_gop", exp(as.numeric(m$b))); ghi("ci_duoi", exp(m$ci.lb)); ghi("ci_tren", exp(m$ci.ub))\n'
                'ghi("tau2", m$tau2); ghi("i2", m$I2)\nprint(m)\n'
                # khoảng dự báo 95% (k ≥ 3, t với k − 2 bậc tự do) và p của Q — SAP §5
                + ('ghi("p_q", pchisq(mh$q, nrow(es) - 1, lower.tail = FALSE))\n' if la_mh else
                   'ghi("p_q", m$QEp)\n') +
                'if (nrow(es) >= 3) { rg <- qt(0.975, nrow(es) - 2) * sqrt(m$tau2 + m$se^2)\n'
                '  ghi("du_bao_duoi", exp(as.numeric(m$b) - rg)); ghi("du_bao_tren", exp(as.numeric(m$b) + rg)) }\n'
                # SAP §9 «hiệu ứng cố định so với ngẫu nhiên»: nghịch đảo phương sai (cùng yi/vi) hoặc Mantel–Haenszel
                + ('mf <- mh$co_dinh\n' if la_mh else 'mf <- metafor::rma(yi, vi, data = es, method = "FE")\n') +
                'ghi("rr_gop_co_dinh", exp(as.numeric(mf$b))); ghi("ci_duoi_co_dinh", exp(mf$ci.lb)); '
                'ghi("ci_tren_co_dinh", exp(mf$ci.ub))\nprint(mf)\n'
                # 22/11/2026: hiệu ứng tuyệt đối của bảng tóm tắt phát hiện (GRADE) — cùng cách tính Python
                f'ncc <- sum(df[["{ts["su_kien_chung"]}"]]) / sum(df[["{ts["n_chung"]}"]])\n'
                'ghi("nguy_co_chung", ncc); ghi("hieu_so_1000", 1000 * ncc * (exp(as.numeric(m$b)) - 1))\n'
                # Egger — SAP §5: chỉ khi ≥ EGGER_K_TOI_THIEU nghiên cứu (Python chỉ so khi đã chạy)
                f'if (nrow(es) >= {EGGER_K_TOI_THIEU}) {{ e <- metafor::regtest(m, model = "lm", predictor = "sei")\n'
                '  ghi("egger_t", e$zval); ghi("egger_p", e$pval); print(e) }\n'
                + (f'g <- as.character(df[["{ts["phan_nhom"]}"]]); g <- sub("\\\\.0+$", "", g)\n'
                   '# Phân nhóm SAP §7: gộp riêng từng phân nhóm (cùng cách ước lượng τ²); '
                   'Q giữa nhóm = QE mô hình cố định trên ước lượng nhóm\n'
                   'mu <- c(); se <- c()\n'
                   + ('for (lv in unique(g)) { mg <- gop_mh(which(g == lv))$m\n' if la_mh else
                      f'for (lv in unique(g)) {{ mg <- metafor::rma(yi, vi, data = es[g == lv, ], {pp_r})\n') +
                   '  mu <- c(mu, as.numeric(mg$b)); se <- c(se, mg$se); ghi(paste0("rr_nhom_", lv), '
                   'exp(as.numeric(mg$b))) }\n'
                   'if (length(mu) >= 2) { mb <- metafor::rma(yi = mu, sei = se, method = "FE")\n'
                   '  ghi("q_giua_nhom", mb$QE); ghi("p_giua_nhom", mb$QEp) }\n'
                   if ts.get("phan_nhom") else "")
                + (f'# Tổng quan ô — ma trận trích dẫn (cột 0/1 mỗi tổng quan): CCA = (N − r)/(r·c − r), Pieper 2014\n'
                   f'mt <- as.matrix(df[, c({", ".join(repr(str(x)) for x in ts["cot_tong_quan"])})])\n'
                   'r0 <- nrow(mt); c0 <- ncol(mt); n0 <- sum(mt)\n'
                   'ghi("chong_lan_cca", 100 * (n0 - r0) / (r0 * c0 - r0)); ghi("chong_lan_n", n0); '
                   'ghi("chong_lan_r", r0)\n'
                   if ts.get("cot_tong_quan") else "")
                + '# metafor::forest(m, atransf = exp)  # biểu đồ rừng\n')
    elif loai == "kinh_te":
        g, cc, ee, lam = ts["nhom"], ts["chi_phi"], ts["hieu_qua"], float(ts["nguong_wtp"])
        boi = ", ".join(repr(b) for b in BOI_SO_WTP)
        than = (f'g <- df[["{g}"]]; cc <- df[["{cc}"]]; ee <- df[["{ee}"]]\n'
                'c1 <- mean(cc[g == 1]); c0 <- mean(cc[g == 0]); e1 <- mean(ee[g == 1]); e0 <- mean(ee[g == 0])\n'
                'ghi("chi_phi_tb_1", c1); ghi("chi_phi_tb_0", c0); ghi("hieu_qua_tb_1", e1); ghi("hieu_qua_tb_0", e0)\n'
                'ghi("delta_c", c1 - c0); ghi("delta_e", e1 - e0); ghi("icer", (c1 - c0) / (e1 - e0))\n'
                '# Bootstrap phân tầng theo nhánh (tham khảo: bộ sinh số của R khác Python nên KTC/CEAC lệch nhỏ)\n'
                f'set.seed({hat_giong_cua(ts, HAT_GIONG_KT)}); B <- {SO_LAP_KT}\n'
                'bt <- replicate(B, { i1 <- sample(which(g == 1), replace = TRUE); '
                'i0 <- sample(which(g == 0), replace = TRUE)\n'
                '  c(mean(cc[i1]) - mean(cc[i0]), mean(ee[i1]) - mean(ee[i0])) })\n'
                'print(quantile(bt[1, ], c(0.025, 0.975))); print(quantile(bt[2, ], c(0.025, 0.975)))\n'
                f'for (b in c({boi})) cat(sprintf("CEAC WTP=%.0f: %.3f\\n", b * {lam!r}, '
                f'mean(b * {lam!r} * bt[2, ] - bt[1, ] > 0)))\n'
                '# plot(bt[2, ], bt[1, ], xlab = "ΔE", ylab = "ΔC")  # mặt phẳng chi phí–hiệu quả\n')
    elif loai == "chuoi_thoi_gian":
        yy, tt, xx = ts["outcome"], ts["thoi_diem"], ts["sau_can_thiep"]
        than = ('suppressMessages({library(nlme); library(emmeans)})\n'
                '# Hồi quy phân đoạn: sắp theo thời điểm, t = 1..n, X = giai đoạn sau, tX = (t − t₁)·X (Bernal 2017)\n'
                f'd <- df[order(df[["{tt}"]]), ]\nd$its_t <- seq_len(nrow(d)); d$its_x <- as.numeric(d[["{xx}"]])\n'
                'n0 <- sum(d$its_x == 0); d$its_tx <- (d$its_t - (n0 + 1)) * d$its_x\n'
                f'd$its_y <- as.numeric(d[["{yy}"]])\n'
                'f <- gls(its_y ~ its_t + its_x + its_tx, data = d, correlation = corAR1(form = ~ its_t), '
                'method = "REML",\n         control = glsControl(maxIter = 500, msMaxIter = 500, tolerance = 1e-10, '
                'msTol = 1e-10))\n'
                '# Satterthwaite (Turner 2021) qua emmeans — tương phản đúng β2, β3, β1\n'
                'tp <- function(spec, at) as.data.frame(summary(pairs(emmeans(f, spec, at = at, '
                'mode = "satterthwaite"), reverse = TRUE)))\n'
                'a <- tp(~its_x, list(its_x = c(0, 1), its_t = n0 + 1, its_tx = 0))\n'
                'b <- tp(~its_tx, list(its_x = 1, its_t = n0 + 1, its_tx = c(0, 1)))\n'
                'c0 <- tp(~its_t, list(its_x = 0, its_t = c(0, 1), its_tx = 0))\n'
                'ghi("muc_uoc", a$estimate); ghi("muc_se", a$SE); ghi("df_muc", a$df)\n'
                'ghi("doc_uoc", b$estimate); ghi("doc_se", b$SE); ghi("df_doc", b$df)\n'
                'ghi("doc_truoc_uoc", c0$estimate); ghi("doc_truoc_se", c0$SE); ghi("df_doc_truoc", c0$df)\n'
                'ghi("rho", coef(f$modelStruct$corStruct, unconstrained = FALSE))\nprint(summary(f))\n')
    elif loai == "truoc_sau":
        xt, yt = ts["truoc"], ts["sau"]
        than = (f'x <- as.numeric(df[["{xt}"]]); y <- as.numeric(df[["{yt}"]]); n <- length(x)\n'
                '# đại lượng không xác định (NA/NaN) không ghi — Python cũng bỏ khoá None\n'
                'ghi2 <- function(k, v) if (is.finite(v)) ghi(k, v)\n')
        if (ts.get("kieu_ket_cuc") or "lien_tuc") == "lien_tuc":
            than += ('tt <- t.test(y, x, paired = TRUE, conf.level = 0.95)  # phép thử t ghép cặp: sau − trước\n'
                     'd <- y - x\nghi("n", n); ghi("tb_truoc", mean(x)); ghi("tb_sau", mean(y))\n'
                     'ghi("hieu_tb", unname(tt$estimate)); ghi("sd_hieu", sd(d)); ghi("t", unname(tt$statistic))\n'
                     'ghi("df", unname(tt$parameter)); ghi("p", tt$p.value)\n'
                     'ghi("ci_duoi", tt$conf.int[1]); ghi("ci_tren", tt$conf.int[2])\n'
                     'ghi2("tuong_quan", suppressWarnings(cor(x, y))); ghi("d_z", mean(d) / sd(d))\nprint(tt)\n')
        else:
            than += (R_NEWCOMBE_GHEP_CAP +
                     'ghi("n", n); ghi("cap_1_0", b); ghi("cap_0_1", c)\n'
                     'ghi("ty_le_truoc", p2); ghi("ty_le_sau", p1); ghi("hieu_ty_le", p1 - p2)\n'
                     'ghi("ci_duoi", ci_lo); ghi("ci_tren", ci_hi)\n'
                     'if (b + c > 0) {\n'
                     '  m <- mcnemar.test(matrix(c(a, c, b, dd), 2), correct = FALSE)  # McNemar tiệm cận\n'
                     '  ghi("chi2", unname(m$statistic)); ghi("p", m$p.value)\n'
                     '  k <- min(b, c)\n'
                     '  ghi("p_mid", min(1, 2 * (pbinom(k, b + c, 0.5) - 0.5 * dbinom(k, b + c, 0.5))))\n'
                     '  print(m)\n}\n')
    elif loai == "do_lap":
        co_nhom = bool(ts.get("nhom"))
        if dang_rong_do_lap(ts):  # 06/12/2026: dạng RỘNG — R tự chuyển sang dài (độc lập với bước chuyển của Python)
            than = R_DO_LAP_RONG.format(
                ma=ts["ma_nguoi"], cot=", ".join(f'"{c}"' for c in ts["cot_lan_do"]),
                moc=", ".join(repr(float(x)) for x in ts["moc_lan_do"]),
                g=f', dl_g = as.numeric(df[["{ts["nhom"]}"]])' if co_nhom else "")
        else:
            than = R_DO_LAP_DAU.format(ma=ts["ma_nguoi"], t=ts["thoi_diem"], y=ts["outcome"])
            if co_nhom:
                than += f'd$dl_g <- as.numeric(df[["{ts["nhom"]}"]])\n'
        than += ('d <- d[order(d$dl_ma, d$dl_t), ]; d$dl_ma <- factor(d$dl_ma, levels = unique(d$dl_ma))\n'
                 'ten <- c(chan = "(Intercept)", thoi_diem = "dl_t"' + (', nhom = "dl_g", nhom_thoi_diem = "dl_t:dl_g"'
                                                                        if co_nhom else '') + ')\n'
                 f'f <- dl_y ~ dl_t{" + dl_g + dl_t:dl_g" if co_nhom else ""}\n'
                 'ghi("n_nguoi", nlevels(d$dl_ma)); ghi("n_quan_sat", nrow(d))\n')
        if (ts.get("mo_hinh_do_lap") or "lmm") == "lmm":
            than += R_DO_LAP_LMM
        else:
            than += R_DO_LAP_GEE.format(ho="binomial" if ts.get("kieu_ket_cuc") == "nhi_phan" else "gaussian",
                                        scale="" if ts.get("kieu_ket_cuc") == "nhi_phan" else
                                        'ghi("scale", g$geese$gamma)\n')
    elif loai == "canh_tranh":
        cv = list(ts.get("covariates") or [])
        moc = [float(h) for h in ts.get("moc_cif") or []]
        than = R_CANH_TRANH.format(
            t=ts["thoi_gian"], e=ts["su_kien"], g=ts["nhom"],
            hb="".join(f', cr_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv)),
            ten=", ".join(f'"{x}"' for x in ["nhom", *cv]),
            vp=" + ".join(["cr_g", *[f"cr_h{i}" for i in range(len(cv))]]),
            # mốc vắng ⇒ hết thời gian theo dõi chung của hai nhóm (cùng quy ước mo_hinh_canh_tranh.phan_tich)
            moc=(f"c({', '.join(repr(h) for h in sorted(set(moc)))})" if moc else
                 "min(tapply(d$cr_t, d$cr_g, max))"))
    elif loai == "ca_thuan_tap":
        import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

        than = MCTT.kich_ban_r(ts)
    elif loai == "sccs":
        import mo_hinh_sccs as MSC  # noqa: PLC0415

        than = MSC.kich_ban_r(ts)
    elif loai == "sinh_thai":
        import mo_hinh_sinh_thai as MST  # noqa: PLC0415

        than = MST.kich_ban_r(ts)
    elif loai == "di_truyen":
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        than = MLDT.kich_ban_r(ts)
    elif loai == "giai_thua":
        import mo_hinh_giai_thua as MGT  # noqa: PLC0415

        than = MGT.kich_ban_r(ts)
    elif loai == "diem_xu_huong":
        cv = list(ts.get("covariates") or [])
        than = R_DIEM_XU_HUONG.format(
            y=ts["outcome"], g=ts["nhom"], uoc=ts.get("uoc_luong") or "ATE",
            hb="".join(f', ps_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv)),
            ten=", ".join(f'"{c}"' for c in cv),
            ho=('list(rd = gaussian(), rr = quasipoisson(), or = quasibinomial())'
                if ts.get("kieu_ket_cuc") == "nhi_phan" else 'list(md = gaussian())'))
    elif loai == "nhi_thuc_am":
        cv, tg = list(ts.get("covariates") or []), ts.get("thoi_gian_phoi_nhiem")
        than = R_NHI_THUC_AM.format(
            y=ts["outcome"], g=ts["nhom"],
            hb="".join(f', na_h{i} = as.numeric(df[["{c}"]])' for i, c in enumerate(cv)),
            tg=f', na_T = as.numeric(df[["{tg}"]])' if tg else "",
            ten="".join(f', "{c}"' for c in cv),
            cong_thuc="na_y ~ " + " + ".join(["na_t", *(f"na_h{i}" for i in range(len(cv))),
                                               *(["offset(log(na_T))"] if tg else [])]))
    elif loai == "dong_thuan":
        than = R_DONG_THUAN.format(a=ts["phuong_phap_a"], b=ts["phuong_phap_b"])
    elif loai == "mot_nhanh":
        import mo_hinh_mot_nhanh as MMN  # noqa: PLC0415

        than = MMN.kich_ban_r(ts)
    elif loai == "mr":
        import mo_hinh_mr as MMR  # noqa: PLC0415

        than = MMR.kich_ban_r(ts)
    elif loai == "ban_do":
        import mo_hinh_ban_do as MBD  # noqa: PLC0415

        than = MBD.kich_ban_r(ts)
    elif loai == "n_cua_1":
        import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

        than = MN1.kich_ban_r(ts)
    elif loai == "mo_ta_ca":
        import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

        than = MTC.kich_ban_r(ts)
    elif loai == "delphi":
        import mo_hinh_delphi as MDP  # noqa: PLC0415

        than = MDP.kich_ban_r(ts)
    elif loai == "gop_mang_luoi":
        import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

        than = MNM.kich_ban_r(ts)
    else:
        cd = ts["chu_de"]
        than = ('# mỗi bản gỡ băng có thể mang nhiều chủ đề, ngăn bằng dấu «|»\n'
                'tach <- function(v) { z <- trimws(strsplit(as.character(v), "|", fixed = TRUE)[[1]]); '
                'unique(z[!is.na(z) & z != ""]) }\n'
                f'x <- df[["{cd}"]]; x <- x[!is.na(x) & trimws(x) != ""]\n'
                'bang <- sort(table(unlist(lapply(x, tach))), decreasing = TRUE)\n'
                'ghi("n_ban", sum(sapply(x, function(v) length(tach(v)) > 0)))\n'
                'for (i in seq_along(bang)) ghi(sprintf("n_%d", i - 1), as.numeric(bang[[i]]))\nprint(bang)\n'
                + (f'a <- trimws(df[["{cd}"]]); b <- trimws(df[["{ts["chu_de_nguoi_2"]}"]])\n'
                   '# Kappa Cohen hai người mã hoá (cặp có cả hai mã)\n'
                   'o <- !is.na(a) & !is.na(b) & a != "" & b != ""; a <- a[o]; b <- b[o]\n'
                   'if (any(grepl("|", c(a, b), fixed = TRUE))) {  # đơn vị: bản gỡ băng × chủ đề\n'
                   '  ten <- sort(unique(unlist(lapply(c(a, b), tach))))\n'
                   '  gan <- function(v) as.character(as.integer(unlist(lapply(v, function(z) ten %in% tach(z)))))\n'
                   '  a <- gan(a); b <- gan(b)\n}\n'
                   'm <- sort(union(a, b)); po <- mean(a == b)\n'
                   'pe <- sum(sapply(m, function(x) mean(a == x) * mean(b == x)))\n'
                   'ghi("kappa", (po - pe) / (1 - pe))\n' if ts.get("chu_de_nguoi_2") else ""))
    return dau + than + "close(out)\n"


def _gia_tri_spss(loai: str, ts: Dict[str, Any]) -> List[tuple[str, str]]:
    if loai == "chan_doan":
        return [(ts["tham_chieu"], "F8.0"), (ts["chi_so"], "F20.10")]
    if loai == "du_bao":
        return [(ts["outcome"], "F8.0"), *[(c, "F20.10") for c in ts["covariates"]],
                # cột phân nhóm của bảng hiệu năng chỉ R dùng — đọc dạng chuỗi cho mọi kiểu mã
                *[(c, "A60") for c in ts.get("hieu_nang_theo") or [] if c not in ts["covariates"]]]
    if loai == "gop":  # biến phân nhóm (tuỳ chọn) chỉ R dùng — đọc dạng chuỗi cho mọi kiểu mã
        return [(ts["nhan_nghien_cuu"], "A60"), *[(ts[k], "F20.6") for k in LOAI["gop"][1:]],
                *([(ts["phan_nhom"], "A60")] if ts.get("phan_nhom") else []),
                *[(str(x), "F8.0") for x in ts.get("cot_tong_quan") or []]]
    if loai == "kinh_te":
        return [(ts["nhom"], "F8.0"), (ts["chi_phi"], "F20.4"), (ts["hieu_qua"], "F20.10")]
    if loai == "chuoi_thoi_gian":
        return [(ts["thoi_diem"], "F20.10"), (ts["sau_can_thiep"], "F8.0"), (ts["outcome"], "F20.10")]
    if loai == "truoc_sau":
        return [(ts["truoc"], "F20.10"), (ts["sau"], "F20.10")]
    if loai == "do_lap" and dang_rong_do_lap(ts):  # 06/12/2026: dạng RỘNG — R/SPSS tự chuyển sang dài (kiểm cả bước đó)
        return [(ts["ma_nguoi"], "A100"), *([(ts["nhom"], "F8.0")] if ts.get("nhom") else []),
                *[(c, "F20.10") for c in ts["cot_lan_do"]]]
    if loai == "do_lap":  # mã người đọc dạng chuỗi cho mọi kiểu mã
        return [(ts["ma_nguoi"], "A100"), (ts["thoi_diem"], "F20.10"), (ts["outcome"], "F20.10"),
                *([(ts["nhom"], "F8.0")] if ts.get("nhom") else [])]
    if loai == "canh_tranh":
        return [(ts["thoi_gian"], "F20.10"), (ts["su_kien"], "F8.0"), (ts["nhom"], "F8.0"),
                *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "ca_thuan_tap":
        return [(ts["thoi_gian"], "F20.10"), (ts["bien_co"], "F8.0"), (ts["tieu_thuan_tap"], "F8.0"),
                (ts["nhom"], "F8.0"), *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "sccs":
        return [(ts["quan_sat"], "F8.0"), (ts["bien_co"], "F8.0"), (ts["phoi_nhiem"], "F8.0")]
    if loai == "di_truyen":  # nhóm bệnh–chứng và kiểu gen nguyên; hiệp biến số thực
        return [(ts["nhom"], "F8.0"), (ts["kieu_gen"], "F8.0"),
                *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "giai_thua":  # hai yếu tố nguyên 0/1; kết cục và hiệp biến số thực
        return [(ts["outcome"], "F20.10"), (ts["yeu_to_a"], "F8.0"), (ts["yeu_to_b"], "F8.0"),
                *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "sinh_thai":  # số ca nguyên; kỳ vọng, phơi nhiễm, hiệp biến số thực
        return [(ts["outcome"], "F8.0"), (ts["ky_vong"], "F20.10"), (ts["phoi_nhiem"], "F20.10"),
                *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "diem_xu_huong":
        return [(ts["outcome"], "F20.10"), (ts["nhom"], "F8.0"), *[(c, "F20.10") for c in ts.get("covariates") or []]]
    if loai == "nhi_thuc_am":
        return [(ts["outcome"], "F20.10"), (ts["nhom"], "F8.0"), *[(c, "F20.10") for c in ts.get("covariates") or []],
                *([(ts["thoi_gian_phoi_nhiem"], "F20.10")] if ts.get("thoi_gian_phoi_nhiem") else [])]
    if loai == "dong_thuan":
        return [(ts["phuong_phap_a"], "F20.10"), (ts["phuong_phap_b"], "F20.10")]
    if loai == "mot_nhanh":
        return [(ts["outcome"], "F8.0"), *([(ts["giai_doan"], "F8.0")] if ts.get("giai_doan") else [])]
    if loai == "mr":  # mã SNP đọc dạng chuỗi; tần số alen (tuỳ chọn) chỉ Python dùng cho R² công cụ
        return [(ts["snp"], "A60"), *[(ts[k], "F24.15") for k in LOAI["mr"][1:]]]
    if loai == "ban_do":  # mã nhóm nguyên; ô trống ⇒ thiếu hệ thống (không vào mẫu số, như Python)
        return [(ts["cot"], "F12.0"), *([(ts["cot_cheo"], "F12.0")] if ts.get("cot_cheo") else [])]
    if loai == "gop_mang_luoi":  # mã nghiên cứu + tên can thiệp đọc dạng chuỗi; hiệu ứng và sai số chuẩn số thực
        return [(ts["nhan_nghien_cuu"], "A60"), (ts["can_thiep_1"], "A60"), (ts["can_thiep_2"], "A60"),
                (ts["hieu_ung"], "F20.10"), (ts["sai_so"], "F20.10")]
    if loai == "n_cua_1":  # hiệu B − A từng chu kỳ (số thực); ô trống ⇒ chu kỳ không hoàn thành (thiếu hệ thống)
        return [(str(c), "F20.10") for c in ts["cot_chu_ky"]]
    if loai == "mo_ta_ca":  # giá trị chỉ số ở từng mốc (số thực) — mọi chỉ số, chỉ số chính trước
        return [(str(c), "F20.10") for c in [*ts["cot_moc"], *(ts.get("cot_phu") or [])]]
    if loai == "delphi":  # điểm chấm nguyên 1–9; ô trống ⇒ không phản hồi vòng đó (thiếu hệ thống)
        return [(str(c), "F8.0") for c in ts["cot_muc"]]
    # định tính: cột người mã hoá thứ hai (tuỳ chọn) cũng vào tệp dữ liệu — R tính kappa trên chính tệp này
    return [(ts["chu_de"], "A400"), *([(ts["chu_de_nguoi_2"], "A400")] if ts.get("chu_de_nguoi_2") else [])]


def _goi_ds_spss(ds: List[str]) -> str:
    """Danh sách mục cú pháp gói nhiều dòng ≤ 200 byte (cùng hàm `cau_noi_spss.goi_ds`)."""
    import cau_noi_spss as S  # noqa: PLC0415

    return S.goi_ds(ds)


def _sps_tau2_reml(c: str, n0: str) -> List[str]:
    """τ² REML trong SPSS: Fisher scoring dạng đóng của mô hình chỉ có hằng số, cùng phép lặp `bieu_do_gop.tau2_reml`
    (P = W − ww'/Σw ⇒ y'PPy = Σw²(y − μ)², tr P = Σw − Σw²/Σw, tr PP = Σw² − 2Σw³/Σw + (Σw²)²/(Σw)²). MATRIX đọc rồi ghi
    lại đúng các cột những dòng sau cần, thêm cột tau2."""
    cot = f"yi vi wi wy k sw swy sw2 q {c} {n0}"
    return ["PRESERVE.", "SET MXLOOPS=1000.", "MATRIX.", f"GET dl /VARIABLES={cot}.",
            "COMPUTE y = dl(:,1).", "COMPUTE v = dl(:,2).", "COMPUTE kk = NROW(dl).", "COMPUTE w = 1 / v.",
            "COMPUTE r = y - MSUM(w &* y) / MSUM(w).",
            "COMPUTE t2 = MMAX({0; MSSQ(r) / (kk - 1) - MSUM(v) / kk}).", "COMPUTE lech = 1.",
            "LOOP IF (lech >= 1E-12).",
            "COMPUTE w = 1 / (v + t2).", "COMPUTE s1 = MSUM(w).", "COMPUTE s2 = MSSQ(w).",
            "COMPUTE s3 = MSUM(w &** 3).", "COMPUTE r = w &* (y - MSUM(w &* y) / s1).",
            "COMPUTE moi = MMAX({0; t2 + (MSSQ(r) - (s1 - s2 / s1)) / (s2 - 2 * s3 / s1 + s2 * s2 / (s1 * s1))}).",
            "COMPUTE lech = ABS(moi - t2).", "COMPUTE t2 = moi.", "END LOOP.",
            f"SAVE {{dl, MAKE(kk, 1, t2)}} /OUTFILE=* /VARIABLES={cot} tau2.", "END MATRIX.", "RESTORE."]


def kich_ban_spss(loai: str, ts: Dict[str, Any], csv_p: Path, ra: Path) -> str:
    bien = _gia_tri_spss(loai, ts)
    dau = ["* SPSS — " + loai + " (sinh bởi phan_tich_thiet_ke_dac_thu.py; mở và Run trong SPSS).",
           *(["SET OLANG=ENGLISH."] if loai in LOAI_OXML else []),  # nhãn OMS
           f"GET DATA /TYPE=TXT /FILE='{csv_p}' /ENCODING='UTF8' /DELIMITERS=',' /QUALIFIER='\"' "
           "/ARRANGEMENT=DELIMITED /FIRSTCASE=2",
           # 16/12/2026 (Delphi 12 mục × 3 vòng = 36 biến): gói dòng ≤ 200 byte — SPSS báo «syntax is incomplete»
           # khi một dòng cú pháp quá ~1024 byte (`cau_noi_spss.goi_ds`); danh sách ngắn vẫn ra một dòng như cũ
           "  /VARIABLES=" + _goi_ds_spss([f"{b} {f}" for b, f in bien]) + ".", "DATASET NAME dl."]
    if loai == "chan_doan":
        y, x, ng = ts["tham_chieu"], ts["chi_so"], float(ts["nguong"])
        than = [f"RANK VARIABLES={x} (A) /RANK INTO r_x /TIES=MEAN /PRINT=NO.",
                f"COMPUTE rd = r_x * {y}.", f"COMPUTE duong = ({x} >= {ng!r}).",
                f"COMPUTE tpv = duong * {y}.", f"COMPUTE tnv = (1 - duong) * (1 - {y}).",
                f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n1=SUM({y}) /nn=N({y}) /sr1=SUM(rd) /tp=SUM(tpv) "
                "/tn=SUM(tnv).",
                "COMPUTE n0 = nn - n1.", "COMPUTE auc = (sr1 - n1 * (n1 + 1) / 2) / (n1 * n0).",
                "COMPUTE do_nhay = tp / n1.", "COMPUTE do_dac_hieu = tn / n0.",
                "ROC " + x + " BY " + y + " (1) /PLOT=CURVE(REFERENCE) /PRINT=SE "
                "/CRITERIA=CUTOFF(INCLUDE) TESTPOS(LARGE).",
                "SELECT IF $CASENUM = 1.", "FORMATS auc do_nhay do_dac_hieu tp tn (F24.15).",
                f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
                "/KEEP=auc do_nhay do_dac_hieu tp tn."]
    elif loai == "du_bao":
        y, cv = ts["outcome"], list(ts["covariates"])
        than = [f"LOGISTIC REGRESSION VARIABLES {y} /METHOD=ENTER {' '.join(cv)} /SAVE=PRED(phat) "
                "/CRITERIA=PIN(.05) POUT(.10) ITERATE(200) BCON(0) LCON(0) CUT(.5) /PRINT=CI(95).",
                "RANK VARIABLES=phat (A) /RANK INTO r_p /TIES=MEAN /PRINT=NO.",
                f"COMPUTE rd = r_p * {y}.", f"COMPUTE b2 = ({y} - phat) ** 2.",
                f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n1=SUM({y}) /nn=N({y}) /sr1=SUM(rd) /brier=MEAN(b2).",
                "COMPUTE n0 = nn - n1.", "COMPUTE c_statistic = (sr1 - n1 * (n1 + 1) / 2) / (n1 * n0).",
                "SELECT IF $CASENUM = 1.", "FORMATS c_statistic brier (F24.15).",
                f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
                "/KEEP=c_statistic brier."]
    elif loai == "gop":
        a, n1, c, n0 = (ts[k] for k in LOAI["gop"][1:])
        co_hk = ts.get("cach_gop") in CACH_GOP_HK
        them_hk = " ci_duoi_thuong ci_tren_thuong" if co_hk else ""
        than = [f"COMPUTE aa = {a}.", f"COMPUTE cc = {c}.", f"COMPUTE m1 = {n1}.", f"COMPUTE m0 = {n0}.",
                "DO IF (MIN(aa, cc) = 0 OR aa = m1 OR cc = m0).",
                "  COMPUTE aa = aa + 0.5.", "  COMPUTE cc = cc + 0.5.",
                "  COMPUTE m1 = m1 + 1.", "  COMPUTE m0 = m0 + 1.",
                "END IF.", "COMPUTE yi = LN((aa / m1) / (cc / m0)).", "COMPUTE vi = 1/aa - 1/m1 + 1/cc - 1/m0.",
                "COMPUTE wi = 1 / vi.", "COMPUTE wy = wi * yi.", "COMPUTE w2 = wi * wi.",
                "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /sw=SUM(wi) /swy=SUM(wy) /sw2=SUM(w2) /k=N(yi).",
                # 23/12/2026: tâm của Q — ước lượng nghịch đảo phương sai (mặc định) hay Mantel–Haenszel trên số đếm gốc
                *([f"COMPUTE mhr = {a} * {n0} / ({n1} + {n0}).", f"COMPUTE mhs = {c} * {n1} / ({n1} + {n0}).",
                   "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /smhr=SUM(mhr) /smhs=SUM(mhs).",
                   "COMPUTE qi = wi * (yi - LN(smhr / smhs)) ** 2."] if ts.get("cach_gop") == "mantel_haenszel" else
                  ["COMPUTE qi = wi * (yi - swy / sw) ** 2."]),
                "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /q=SUM(qi).",
                *(_sps_tau2_reml(c, n0) if ts.get("cach_gop") in CACH_GOP_REML else
                  ["COMPUTE tau2 = MAX(0, (q - (k - 1)) / (sw - sw2 / sw))."]), "COMPUTE ws = 1 / (vi + tau2).",
                "COMPUTE wsy = ws * yi.", "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /sws=SUM(ws) /swsy=SUM(wsy).",
                "COMPUTE tb = swsy / sws.", "COMPUTE se = SQRT(1 / sws).", "COMPUTE rr_gop = EXP(tb).",
                f"COMPUTE zt = {Z!r}.",
                *([f"COMPUTE ci_duoi_thuong = EXP(tb - {Z!r} * se).", f"COMPUTE ci_tren_thuong = EXP(tb + {Z!r} * se).",
                   "COMPUTE qh = ws * (yi - tb) ** 2.", "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /sqh=SUM(qh).",
                   "COMPUTE se = se * SQRT(sqh / (k - 1)).", "COMPUTE zt = IDF.T(0.975, k - 1)."] if co_hk else []),
                "COMPUTE ci_duoi = EXP(tb - zt * se).", "COMPUTE ci_tren = EXP(tb + zt * se).",
                *(["COMPUTE i2 = 100 * tau2 / (tau2 + (k - 1) / (sw - sw2 / sw))."]
                  if ts.get("cach_gop") in CACH_GOP_REML else
                  ["COMPUTE i2 = 0.", "IF (q > 0) i2 = MAX(0, (q - (k - 1)) / q) * 100."]),
                "COMPUTE p_q = 1 - CDF.CHISQ(q, k - 1).",
                "IF (k > 2) rg = IDF.T(0.975, k - 2) * SQRT(tau2 + se ** 2).",
                "COMPUTE du_bao_duoi = EXP(tb - rg).", "COMPUTE du_bao_tren = EXP(tb + rg).",
                # 22/11/2026: hiệu ứng tuyệt đối (GRADE) + Egger dạng đóng của hồi quy có trọng số 1/vi theo √vi
                f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /tc=SUM({c}) /tn0=SUM({n0}).",
                "COMPUTE nguy_co_chung = tc / tn0.", "COMPUTE hieu_so_1000 = 1000 * nguy_co_chung * (rr_gop - 1).",
                "COMPUTE xi = SQRT(vi).", "COMPUTE wx = wi * xi.", "COMPUTE wxx = wi * xi * xi.",
                "COMPUTE wxy = wi * xi * yi.",
                "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /swx=SUM(wx) /swxx=SUM(wxx) /swxy=SUM(wxy).",
                "COMPUTE dd = sw * swxx - swx * swx.", "COMPUTE b1 = (sw * swxy - swx * swy) / dd.",
                "COMPUTE b0 = (swy - b1 * swx) / sw.", "COMPUTE ri = wi * (yi - b0 - b1 * xi) ** 2.",
                "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /rss=SUM(ri).",
                "COMPUTE egger_t = b1 / SQRT(rss / (k - 2) * sw / dd).",
                "COMPUTE egger_p = 2 * (1 - CDF.T(ABS(egger_t), k - 2)).",
                "SELECT IF $CASENUM = 1.",
                "FORMATS rr_gop ci_duoi ci_tren tau2 i2 nguy_co_chung hieu_so_1000 egger_t egger_p p_q du_bao_duoi "
                f"du_bao_tren{them_hk} (F24.15).",
                f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
                "/KEEP=rr_gop ci_duoi ci_tren tau2 i2 nguy_co_chung hieu_so_1000 egger_t egger_p p_q du_bao_duoi "
                f"du_bao_tren{them_hk}."]
    elif loai == "kinh_te":
        g, cc, ee = ts["nhom"], ts["chi_phi"], ts["hieu_qua"]
        than = [f"COMPUTE cc1 = {cc} * ({g} = 1).", f"COMPUTE ee1 = {ee} * ({g} = 1).",
                f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n1=SUM({g}) /nn=N({g}) /sc=SUM({cc}) /sc1=SUM(cc1) "
                f"/se=SUM({ee}) /se1=SUM(ee1).",
                "COMPUTE chi_phi_tb_1 = sc1 / n1.", "COMPUTE chi_phi_tb_0 = (sc - sc1) / (nn - n1).",
                "COMPUTE hieu_qua_tb_1 = se1 / n1.", "COMPUTE hieu_qua_tb_0 = (se - se1) / (nn - n1).",
                "COMPUTE delta_c = chi_phi_tb_1 - chi_phi_tb_0.", "COMPUTE delta_e = hieu_qua_tb_1 - hieu_qua_tb_0.",
                "COMPUTE icer = delta_c / delta_e.", "SELECT IF $CASENUM = 1.",
                "FORMATS chi_phi_tb_1 chi_phi_tb_0 delta_c icer (F24.6) hieu_qua_tb_1 hieu_qua_tb_0 delta_e (F24.15).",
                f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
                "/KEEP=chi_phi_tb_1 chi_phi_tb_0 hieu_qua_tb_1 hieu_qua_tb_0 delta_c delta_e icer."]
    elif loai == "chuoi_thoi_gian":
        tt, xx, yy = ts["thoi_diem"], ts["sau_can_thiep"], ts["outcome"]
        # MIXED một chủ thể + REPEATED AR1 + REML = gls(corAR1, REML); bậc tự do Satterthwaite là mặc định của MIXED.
        # Kết quả đọc từ OXML (OMS) — `ra` là tệp XML, không phải CSV.
        than = [f"SORT CASES BY {tt} (A).", "COMPUTE its_t = $CASENUM.", f"COMPUTE its_x = {xx}.",
                f"COMPUTE its_truoc = ({xx} = 0).", "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /its_n0 = SUM(its_truoc).",
                "COMPUTE its_tx = (its_t - (its_n0 + 1)) * its_x.", "COMPUTE its_s = 1.",
                "OMS /SELECT TABLES /IF COMMANDS=['Mixed'] SUBTYPES=['Parameter Estimates' "
                f"'Covariance Parameter Estimates'] /DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO.",
                f"MIXED {yy} WITH its_t its_x its_tx /FIXED=its_t its_x its_tx /METHOD=REML",
                "  /REPEATED=its_t | SUBJECT(its_s) COVTYPE(AR1)",
                "  /CRITERIA=MXITER(500) SCORING(1) SINGULAR(0.000000000001) HCONVERGE(0, ABSOLUTE) "
                "LCONVERGE(0, ABSOLUTE) PCONVERGE(0.000000000001, ABSOLUTE)",
                "  /PRINT=SOLUTION.", "OMSEND."]
    elif loai == "do_lap":
        # LMM: MIXED hệ số chặn ngẫu nhiên theo người, REML, bậc tự do Satterthwaite (mặc định của MIXED) — hội tụ chặt
        # như ITS. GEE: GENLIN /REPEATED tương quan trao đổi được, ADJUSTCORR=NO (không trừ số tham số = statsmodels
        # ddof_scale = 0, geepack), tham số tỷ lệ MLE, sai số chuẩn vững. Kết quả đọc từ OXML (OMS).
        co_nhom = bool(ts.get("nhom"))
        bien_x = "dl_t dl_g dl_gt" if co_nhom else "dl_t"
        if dang_rong_do_lap(ts):  # 06/12/2026: dạng RỘNG — VARSTOCASES xếp chồng, bỏ ô trống; chỉ số cột ⇒ thời điểm
            giu = " ".join([ts["ma_nguoi"], *([ts["nhom"]] if co_nhom else [])])
            than = [f"VARSTOCASES /MAKE dl_y FROM {' '.join(ts['cot_lan_do'])} /INDEX=dl_k /KEEP={giu} /NULL=DROP.",
                    "RECODE dl_k " + " ".join(f"({i}={float(x)!r})" for i, x in enumerate(ts["moc_lan_do"], 1))
                    + " INTO dl_t.",
                    *([f"COMPUTE dl_g = {ts['nhom']}.", "COMPUTE dl_gt = dl_g * dl_t."] if co_nhom else []),
                    f"SORT CASES BY {ts['ma_nguoi']} (A) dl_t (A)."]
        else:
            than = [f"COMPUTE dl_t = {ts['thoi_diem']}.", f"COMPUTE dl_y = {ts['outcome']}.",
                    *([f"COMPUTE dl_g = {ts['nhom']}.", "COMPUTE dl_gt = dl_g * dl_t."] if co_nhom else []),
                    f"SORT CASES BY {ts['ma_nguoi']} (A) dl_t (A)."]
        if (ts.get("mo_hinh_do_lap") or "lmm") == "lmm":
            than += ["OMS /SELECT TABLES /IF COMMANDS=['Mixed'] SUBTYPES=['Parameter Estimates' "
                     f"'Covariance Parameter Estimates'] /DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO.",
                     f"MIXED dl_y WITH {bien_x} /FIXED={bien_x} /METHOD=REML",
                     f"  /RANDOM=INTERCEPT | SUBJECT({ts['ma_nguoi']}) COVTYPE(VC)",
                     "  /CRITERIA=MXITER(500) SCORING(1) SINGULAR(0.000000000001) HCONVERGE(0, ABSOLUTE) "
                     "LCONVERGE(0, ABSOLUTE) PCONVERGE(0.000000000001, ABSOLUTE)",
                     "  /PRINT=SOLUTION TESTCOV.", "OMSEND."]
        else:
            nhi = ts.get("kieu_ket_cuc") == "nhi_phan"
            # mọi bảng của GENLIN (mã nhóm con OMS của GENLIN viết liền «ParameterEstimates» — lọc ở bộ đọc OXML)
            than += ["OMS /SELECT TABLES /IF COMMANDS=['Generalized Linear Models'] /DESTINATION FORMAT=OXML "
                     f"OUTFILE='{ra}' VIEWER=NO.",
                     f"GENLIN dl_y{' (REFERENCE=FIRST)' if nhi else ''} WITH {bien_x} /MODEL {bien_x} INTERCEPT=YES "
                     + ("DISTRIBUTION=BINOMIAL LINK=LOGIT" if nhi else "DISTRIBUTION=NORMAL LINK=IDENTITY"),
                     "  /CRITERIA " + ("" if nhi else "SCALE=MLE ") + "COVB=ROBUST",
                     f"  /REPEATED SUBJECT={ts['ma_nguoi']} CORRTYPE=EXCHANGEABLE ADJUSTCORR=NO COVB=ROBUST "
                     "MAXITERATIONS=200 PCONVERGE=1E-12(ABSOLUTE) UPDATECORR=1",
                     "  /PRINT SOLUTION WORKINGCORR.", "OMSEND."]
    elif loai == "canh_tranh":
        # HR theo nguyên nhân: COXREG (Breslow — đo 06/12/2026 trùng R ties = "breslow" tới 1e-12) cho biến cố 1 rồi 2,
        # hội tụ chặt; hai bảng «Variables in the Equation» trong OXML theo đúng thứ tự đó. SPSS không có Fine–Gray/
        # Aalen–Johansen gốc ⇒ phần đó chỉ R kiểm (dai_luong_spss).
        bien_x = " ".join(["cr_g", *list(ts.get("covariates") or [])])
        than = [f"COMPUTE cr_t = {ts['thoi_gian']}.", f"COMPUTE cr_g = {ts['nhom']}.",
                f"COMPUTE cr_e1 = ({ts['su_kien']} = 1).", f"COMPUTE cr_e2 = ({ts['su_kien']} = 2).",
                "OMS /SELECT TABLES /IF COMMANDS=['Cox Regression'] SUBTYPES=['Variables in the Equation'] "
                f"/DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO."]
        for e in ("cr_e1", "cr_e2"):
            than += [f"COXREG cr_t /STATUS={e}(1) /METHOD=ENTER {bien_x}",
                     "  /CRITERIA=ITERATE(100) LCON(0) BCON(0) /PRINT=CI(95)."]
        than.append("OMSEND.")
    elif loai == "diem_xu_huong":
        # Điểm xu hướng: LOGISTIC REGRESSION /SAVE=PRED (bảng «Variables in the Equation» của khối 1 = hệ số); hiệu
        # ứng: mỗi đại lượng một GENLIN có SCALEWEIGHT = trọng số, SCALE=1, COVB=ROBUST (= sandwich HC0 — đo 06/12/2026
        # trùng R tới 1e-12). Thứ tự lệnh GENLIN trong OXML = thứ tự đại lượng (bộ đọc ánh xạ theo thứ tự). Kết quả:
        # OXML (OMS).
        nhi = ts.get("kieu_ket_cuc") == "nhi_phan"
        w = ("COMPUTE ps_w = ps_t / ps_e + (1 - ps_t) / (1 - ps_e)." if (ts.get("uoc_luong") or "ATE") == "ATE" else
             "COMPUTE ps_w = ps_t + (1 - ps_t) * ps_e / (1 - ps_e).")
        than = [f"COMPUTE ps_y = {ts['outcome']}.", f"COMPUTE ps_t = {ts['nhom']}.",
                "OMS /SELECT TABLES /IF COMMANDS=['Logistic Regression' 'Generalized Linear Models'] "
                f"/DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO.",
                f"LOGISTIC REGRESSION VARIABLES ps_t /METHOD=ENTER {' '.join(ts.get('covariates') or [])} "
                "/SAVE=PRED(ps_e) /CRITERIA=ITERATE(200) BCON(0) LCON(0).", w]
        for phan_bo, lien_ket in ((("NORMAL", "IDENTITY"), ("POISSON", "LOG"), ("BINOMIAL", "LOGIT")) if nhi else
                                  (("NORMAL", "IDENTITY"),)):
            than += [f"GENLIN ps_y{' (REFERENCE=FIRST)' if phan_bo == 'BINOMIAL' else ''} WITH ps_t /MODEL ps_t "
                     f"INTERCEPT=YES SCALEWEIGHT=ps_w DISTRIBUTION={phan_bo} LINK={lien_ket}",
                     "  /CRITERIA SCALE=1 COVB=ROBUST MAXITERATIONS=200 PCONVERGE=1E-12(ABSOLUTE)",
                     "  /PRINT SOLUTION."]
        than.append("OMSEND.")
    elif loai == "nhi_thuc_am":
        # GENLIN nhị thức âm, α hợp lý cực đại cùng β; OMS bảng ParameterEstimates (β, SE, hàng «(Negative binomial)»
        # = α) sang OXML.
        cv, tg = list(ts.get("covariates") or []), ts.get("thoi_gian_phoi_nhiem")
        than = [f"COMPUTE na_y = {ts['outcome']}.", f"COMPUTE na_t = {ts['nhom']}.",
                *([f"COMPUTE na_lnT = LN({tg})."] if tg else []),
                "OMS /SELECT TABLES /IF COMMANDS=['Generalized Linear Models'] SUBTYPES=['Parameter Estimates'] "
                f"/DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO.",
                f"GENLIN na_y WITH na_t {' '.join(cv)} /MODEL na_t {' '.join(cv)} INTERCEPT=YES"
                + (" OFFSET=na_lnT" if tg else "") + " DISTRIBUTION=NEGBIN(MLE) LINK=LOG",
                f"  /CRITERIA METHOD={SPSS_NB_PHUONG_PHAP} SCALE=1 COVB=MODEL MAXITERATIONS=500 "
                "PCONVERGE=1E-12(ABSOLUTE) HCONVERGE=0",
                "  /PRINT SOLUTION.", "OMSEND."]
    elif loai == "dong_thuan":
        # hiệu và trung bình hai phép đo; DESCRIPTIVES (độ chệch, ĐLC hiệu) · REGRESSION hiệu theo trung bình (chệch
        # tỷ lệ) · RELIABILITY ICC hai chiều ngẫu nhiên, đồng thuận tuyệt đối — OMS ba bảng sang một tệp OXML
        xa, xb = ts["phuong_phap_a"], ts["phuong_phap_b"]
        than = [f"COMPUTE dt_d = {xa} - {xb}.", f"COMPUTE dt_m = ({xa} + {xb}) / 2.",
                "OMS /SELECT TABLES /IF COMMANDS=['Descriptives' 'Regression' 'Reliability'] "
                "SUBTYPES=['Descriptive Statistics' 'Coefficients' 'Intraclass Correlation Coefficient'] "
                f"/DESTINATION FORMAT=OXML OUTFILE='{ra}' VIEWER=NO.",
                "DESCRIPTIVES VARIABLES=dt_d /STATISTICS=MEAN STDDEV.",
                "REGRESSION /DEPENDENT dt_d /METHOD=ENTER dt_m.",
                f"RELIABILITY /VARIABLES={xa} {xb} /SCALE('dong_thuan') ALL /MODEL=ALPHA "
                "/ICC=MODEL(RANDOM) TYPE(ABSOLUTE) CIN=95 TESTVAL=0.",
                "OMSEND."]
    elif loai == "mot_nhanh":  # nhị thức dạng đóng + chia đôi (SPSS không có thủ tục suy luận sau Simon)
        import mo_hinh_mot_nhanh as MMN  # noqa: PLC0415

        than = MMN.kich_ban_spss(ts, str(ra))
    elif loai == "mr":  # dạng đóng qua AGGREGATE (SPSS không có thủ tục ngẫu nhiên Mendel)
        import mo_hinh_mr as MMR  # noqa: PLC0415

        than = MMR.kich_ban_spss(ts, str(ra))
    elif loai == "ban_do":  # AGGREGATE theo nhóm ⇒ CSV dạng dài khoá–số
        import mo_hinh_ban_do as MBD  # noqa: PLC0415

        than = MBD.kich_ban_spss(ts, str(ra))
    elif loai == "gop_mang_luoi":  # MATRIX: bình phương tối thiểu có trọng số + τ² mô men ⇒ CSV một dòng
        import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

        # tên nút (cấu trúc mạng lưới, không phải kết quả) đọc từ chính tệp dữ liệu SPSS sẽ đọc
        with Path(csv_p).open(encoding="utf-8", newline="") as fh:
            nut = {str(r.get(ts[k]) or "").strip() for r in csv.DictReader(fh) for k in ("can_thiep_1", "can_thiep_2")}
        than = MNM.kich_ban_spss(ts, str(ra), sorted(x for x in nut if x))
    elif loai == "n_cua_1":  # MEAN/SD/IDF.T từng người + AGGREGATE gộp ⇒ CSV dạng dài khoá–giá trị
        import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

        than = MN1.kich_ban_spss(ts, str(ra))
    elif loai == "mo_ta_ca":  # COMPUTE đầu/cuối/thay đổi + MIN/MAX/NVALID từng chỉ số ⇒ CSV dạng dài khoá–giá trị
        import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

        than = MTC.kich_ban_spss(ts, str(ra))
    elif loai == "delphi":  # cờ 7–9 / 1–3 + AGGREGATE NU/MEAN/MEDIAN, đếm phân loại vòng cuối ⇒ CSV dạng dài
        import mo_hinh_delphi as MDP  # noqa: PLC0415

        than = MDP.kich_ban_spss(ts, str(ra))
    elif loai == "ca_thuan_tap":  # MATRIX: trọng số Prentice/Barlow + Newton–Raphson + Var vững ⇒ CSV một dòng
        import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

        than = MCTT.kich_ban_spss(ts, str(ra))
    elif loai == "sccs":  # MATRIX: ma trận độ dài/biến cố theo khoảng + Newton–Raphson ⇒ CSV một dòng
        import mo_hinh_sccs as MSC  # noqa: PLC0415

        than = MSC.kich_ban_spss(ts, str(ra))
    elif loai == "sinh_thai":  # GENLIN nhị thức âm (NEWTON) + Poisson SCALE=PEARSON; OMS hai bảng hệ số ⇒ OXML
        import mo_hinh_sinh_thai as MST  # noqa: PLC0415

        kd = None
        if csv_p.is_file():  # khởi đầu α, hằng số từ tổng dữ liệu của chính tệp SPSS đọc (xem MST.khoi_dau_spss)
            with csv_p.open(encoding="utf-8", newline="") as f:
                kd = MST.khoi_dau_spss(list(csv.DictReader(f)), ts)
        than = MST.kich_ban_spss(ts, str(ra), SPSS_NB_PHUONG_PHAP, kd)
    elif loai == "di_truyen":  # GENLIN binomial/logit: mô hình cộng tính rồi mô hình 2 bậc tự do ⇒ OMS OXML
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        than = MLDT.kich_ban_spss(ts, str(ra))
    elif loai == "giai_thua":  # REGRESSION: mô hình chính rồi mô hình tương tác ⇒ OMS OXML «Coefficients»
        import mo_hinh_giai_thua as MGT  # noqa: PLC0415

        than = MGT.kich_ban_spss(ts, str(ra))
    elif loai == "truoc_sau":
        xt, yt = ts["truoc"], ts["sau"]
        luu = (f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
               "/KEEP=")
        if (ts.get("kieu_ket_cuc") or "lien_tuc") == "lien_tuc":
            # T-TEST PAIRS cho bảng xem; số đối chiếu tính dạng đóng (AGGREGATE/COMPUTE) như các loại khác
            giu = "n tb_truoc tb_sau hieu_tb sd_hieu t df p ci_duoi ci_tren tuong_quan d_z"
            than = [f"T-TEST PAIRS={yt} WITH {xt} (PAIRED) /CRITERIA=CI(.95) /MISSING=ANALYSIS.",
                    f"COMPUTE ts_d = {yt} - {xt}.",
                    f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n=N(ts_d) /tb_truoc=MEAN({xt}) /tb_sau=MEAN({yt}) "
                    f"/hieu_tb=MEAN(ts_d) /sd_hieu=SD(ts_d) /ts_sx=SD({xt}) /ts_sy=SD({yt}).",
                    f"COMPUTE ts_cxy = ({xt} - tb_truoc) * ({yt} - tb_sau).",
                    "AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /ts_scxy=SUM(ts_cxy).",
                    "COMPUTE df = n - 1.", "COMPUTE ts_se = sd_hieu / SQRT(n).", "COMPUTE t = hieu_tb / ts_se.",
                    "COMPUTE p = 2 * (1 - CDF.T(ABS(t), df)).", "COMPUTE ts_q = IDF.T(0.975, df).",
                    "COMPUTE ci_duoi = hieu_tb - ts_q * ts_se.", "COMPUTE ci_tren = hieu_tb + ts_q * ts_se.",
                    "COMPUTE tuong_quan = ts_scxy / ((n - 1) * ts_sx * ts_sy).",
                    "COMPUTE d_z = hieu_tb / sd_hieu.", "SELECT IF $CASENUM = 1.",
                    f"FORMATS {giu} (F24.15).", luu + giu + "."]
        else:
            giu = "n cap_1_0 cap_0_1 ty_le_truoc ty_le_sau hieu_ty_le ci_duoi ci_tren chi2 p p_mid"
            z = repr(Z)

            def wilson_sps(ten: str, k: str) -> List[str]:  # khoảng Wilson của tỷ lệ k/n (cùng công thức `wilson`)
                return [f"COMPUTE ts_p = {k} / n.", f"COMPUTE ts_m = 1 + {z}**2 / n.",
                        f"COMPUTE ts_tam = (ts_p + {z}**2 / (2 * n)) / ts_m.",
                        f"COMPUTE ts_nua = {z} * SQRT(ts_p * (1 - ts_p) / n + {z}**2 / (4 * n * n)) / ts_m.",
                        f"COMPUTE ts_l{ten} = MAX(0, ts_tam - ts_nua).",
                        f"COMPUTE ts_u{ten} = MIN(1, ts_tam + ts_nua)."]

            than = [f"CROSSTABS /TABLES={xt} BY {yt} /STATISTICS=MCNEMAR.",
                    f"COMPUTE ts_a = ({xt} = 1 AND {yt} = 1).", f"COMPUTE ts_b = ({xt} = 1 AND {yt} = 0).",
                    f"COMPUTE ts_c = ({xt} = 0 AND {yt} = 1).",
                    f"AGGREGATE /OUTFILE=* MODE=ADDVARIABLES /n=N({xt}) /ts_sa=SUM(ts_a) /cap_1_0=SUM(ts_b) "
                    "/cap_0_1=SUM(ts_c).",
                    "COMPUTE ts_dd = n - ts_sa - cap_1_0 - cap_0_1.",
                    "COMPUTE ty_le_sau = (ts_sa + cap_0_1) / n.", "COMPUTE ty_le_truoc = (ts_sa + cap_1_0) / n.",
                    "COMPUTE hieu_ty_le = ty_le_sau - ty_le_truoc.",
                    *wilson_sps("1", "(ts_sa + cap_0_1)"), *wilson_sps("2", "(ts_sa + cap_1_0)"),
                    "COMPUTE ts_tich = (ts_sa + cap_1_0) * (cap_0_1 + ts_dd) * (ts_sa + cap_0_1) * (cap_1_0 + ts_dd).",
                    "COMPUTE ts_bb = ts_sa * ts_dd - cap_1_0 * cap_0_1.", "COMPUTE ts_cc = ts_bb.",
                    "IF (ts_bb >= 0 AND ts_bb <= n / 2) ts_cc = 0.", "IF (ts_bb > n / 2) ts_cc = ts_bb - n / 2.",
                    "COMPUTE ts_phi = 0.", "IF (ts_tich > 0) ts_phi = ts_cc / SQRT(ts_tich).",
                    "COMPUTE ci_duoi = hieu_ty_le - SQRT(MAX(0, (ty_le_sau - ts_l1)**2 - 2 * ts_phi * (ty_le_sau - "
                    "ts_l1) * (ts_u2 - ty_le_truoc) + (ts_u2 - ty_le_truoc)**2)).",
                    "COMPUTE ci_tren = hieu_ty_le + SQRT(MAX(0, (ty_le_truoc - ts_l2)**2 - 2 * ts_phi * (ty_le_truoc "
                    "- ts_l2) * (ts_u1 - ty_le_sau) + (ts_u1 - ty_le_sau)**2)).",
                    "DO IF (cap_1_0 + cap_0_1 > 0).",
                    "  COMPUTE chi2 = (cap_1_0 - cap_0_1)**2 / (cap_1_0 + cap_0_1).",
                    "  COMPUTE p = SIG.CHISQ(chi2, 1).", "  COMPUTE ts_k = MIN(cap_1_0, cap_0_1).",
                    "  COMPUTE p_mid = MIN(1, 2 * (CDF.BINOM(ts_k, cap_1_0 + cap_0_1, 0.5) - 0.5 * "
                    "PDF.BINOM(ts_k, cap_1_0 + cap_0_1, 0.5))).", "END IF.", "SELECT IF $CASENUM = 1.",
                    f"FORMATS {giu} (F24.15).", luu + giu + "."]
    else:
        cd = ts["chu_de"]
        # 24/12/2026: tách ô «A | B» thành từng chủ đề (tối đa 40 chủ đề mỗi bản), bỏ lặp trong cùng bản rồi mới đếm
        than = [f"SELECT IF ({cd} <> '').", "COMPUTE cd_ban = $CASENUM.", "STRING cd_con (A4000).",
                "VECTOR cd_mot(40,A400).", f"COMPUTE cd_con = CONCAT(RTRIM({cd}), '|').", "LOOP #i = 1 TO 40.",
                "  COMPUTE #vt = CHAR.INDEX(cd_con, '|').", "  DO IF (#vt > 1).",
                "    COMPUTE cd_mot(#i) = LTRIM(RTRIM(CHAR.SUBSTR(cd_con, 1, #vt - 1))).", "  END IF.",
                "  IF (#vt > 0) cd_con = CHAR.SUBSTR(cd_con, #vt + 1).", "END LOOP IF (CHAR.INDEX(cd_con, '|') = 0).",
                "VARSTOCASES /MAKE cd_ten FROM cd_mot1 TO cd_mot40 /KEEP=cd_ban /NULL=DROP.",
                "SELECT IF (cd_ten <> '').", "AGGREGATE /OUTFILE=* /BREAK=cd_ban cd_ten /n_lap=N.",
                "AGGREGATE /OUTFILE=* /BREAK=cd_ten /n=N.", "SORT CASES BY n (D).",
                f"SAVE TRANSLATE /OUTFILE='{ra}' /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
                "/KEEP=n."]
    return "\n".join(dau + than) + "\n"


def _doc_kq_r(p: Path) -> Dict[str, float]:
    ra: Dict[str, float] = {}
    for d in p.read_text(encoding="utf-8").splitlines():
        if "=" in d:
            k, v = d.split("=", 1)
            ra[k.strip()] = float(v)
    return ra


#: chuỗi thời gian — hàng của bảng «Estimates of Fixed Effects» (OXML) ⇒ tiền tố khoá đối chiếu
_HANG_SPSS_ITS = {"its_x": "muc", "its_tx": "doc", "its_t": "doc_truoc"}


def _doc_oxml_its(p: Path) -> Dict[str, float]:
    """Đọc OXML của SPSS MIXED (OMS): ba ô đầu mỗi hàng hệ số là Estimate · Std. Error · df; hàng «AR1 rho» của bảng
    tham số hiệp phương sai là ρ. Thiếu hàng ⇒ không có khoá (so_khop báo «thiếu»), không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    ra: Dict[str, float] = {}
    for bang in ET.parse(p).getroot().iter():
        if ten(bang) != "pivotTable":
            continue
        for hang in (e for e in bang.iter() if ten(e) == "category"):
            o = [float(c.get("number")) for c in hang.iter() if ten(c) == "cell" and c.get("number") is not None]
            k = _HANG_SPSS_ITS.get(str(hang.get("text")))
            if bang.get("subType") == "Parameter Estimates" and k and len(o) >= 3:
                ra |= {f"{k}_uoc": o[0], f"{k}_se": o[1], f"df_{k}": o[2]}
            elif bang.get("subType") == "Covariance Parameter Estimates" and hang.get("text") == "AR1 rho" and o:
                ra["rho"] = o[0]
    return ra


#: đo lặp — hàng hệ số của MIXED/GENLIN (tên biến dl_* của kịch bản SPSS) ⇒ khoá hệ số chung
_HANG_SPSS_DO_LAP = {"Intercept": "chan", "(Intercept)": "chan", "dl_t": "thoi_diem", "dl_g": "nhom",
                     "dl_gt": "nhom_thoi_diem"}


def _doc_oxml_do_lap(p: Path) -> Dict[str, float]:
    """Đọc OXML đo lặp. MIXED «Parameter Estimates»: Estimate · Std. Error · df · t · Sig. · Lower · Upper; «Covariance
    Parameter Estimates»: hàng «Residual» = σ²ₑ, hàng «Variance» (hệ số chặn theo người) = σ²ᵤ ⇒ ICC tính từ hai số đó.
    GENLIN «Parameter Estimates»: B · Std. Error · Lower · Upper · Wald χ² · df · Sig.; hàng «(Scale)» = tham số tỷ lệ;
    ma trận tương quan làm việc: ô ngoài đường chéo của hàng đầu = α. Thiếu hàng ⇒ không có khoá, không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    ra: Dict[str, float] = {}
    for bang in ET.parse(p).getroot().iter():
        if ten(bang) != "pivotTable":
            continue
        loai_bang = str(bang.get("subType"))
        for hang in (e for e in bang.iter() if ten(e) == "category"):
            o = [float(c.get("number")) for c in hang.iter() if ten(c) == "cell" and c.get("number") is not None]
            nhan = str(hang.get("text"))
            k = _HANG_SPSS_DO_LAP.get(nhan)
            if loai_bang == "Parameter Estimates" and k and len(o) >= 7:  # MIXED
                ra |= {f"{k}_uoc": o[0], f"{k}_se": o[1], f"df_{k}": o[2], f"{k}_p": o[4], f"{k}_ci_duoi": o[5],
                       f"{k}_ci_tren": o[6]}
            elif loai_bang == "ParameterEstimates" and k and len(o) >= 7:  # GENLIN
                ra |= {f"{k}_uoc": o[0], f"{k}_se": o[1], f"{k}_ci_duoi": o[2], f"{k}_ci_tren": o[3], f"{k}_p": o[6]}
            elif loai_bang == "ParameterEstimates" and nhan == "(Scale)" and o:
                ra["scale"] = o[0]
            elif loai_bang == "Covariance Parameter Estimates" and o and nhan in ("Residual", "Variance"):
                ra["sigma2_e" if nhan == "Residual" else "sigma2_u"] = o[0]
            elif loai_bang == "WorkingCorrelationMatrix" and len(o) >= 2 and "alpha" not in ra:
                ra["alpha"] = o[1]
    if "sigma2_u" in ra and "sigma2_e" in ra and ra["sigma2_u"] + ra["sigma2_e"] > 0:
        ra["icc"] = ra["sigma2_u"] / (ra["sigma2_u"] + ra["sigma2_e"])
    return ra


def _doc_oxml_canh_tranh(p: Path) -> Dict[str, float]:
    """Đọc OXML của hai COXREG (biến cố 1 rồi 2): bảng «Variables in the Equation», mỗi hàng biến có B · SE · Wald ·
    df · Sig. · Exp(B) · Lower · Upper. Bảng thứ nhất ⇒ cs1_*, thứ hai ⇒ cs2_*; hàng «cr_g» ⇒ «nhom», hiệp biến giữ
    tên cột. Không có bảng thứ hai (không có biến cố cạnh tranh) ⇒ không có khoá cs2_*."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    ra: Dict[str, float] = {}
    bang = [b for b in ET.parse(p).getroot().iter() if ten(b) == "pivotTable"
            and b.get("subType") == "Variables in the Equation"]
    for tien, b in zip(("cs1", "cs2"), bang):
        for hang in (e for e in b.iter() if ten(e) == "category"):
            o = [float(c.get("number")) for c in hang.iter() if ten(c) == "cell" and c.get("number") is not None]
            if len(o) >= 8:
                k = "nhom" if hang.get("text") == "cr_g" else str(hang.get("text"))
                ra |= {f"{tien}_{k}_uoc": o[0], f"{tien}_{k}_se": o[1]}
    return ra


def _doc_oxml_diem_xu_huong(p: Path) -> Dict[str, float]:
    """Đọc OXML điểm xu hướng. Lệnh LOGISTIC REGRESSION: bảng «Variables in the Equation» CUỐI (khối 1 — khối 0 chỉ
    có hằng số), mỗi hàng B · S.E. · …; «Constant» ⇒ ps_hang_so, hiệp biến giữ tên cột. Mỗi lệnh GENLIN theo thứ tự
    (1 lệnh ⇒ md; 3 lệnh ⇒ rd, rr, or): bảng «ParameterEstimates», hàng «ps_t» = B · Std. Error. Lệnh GENLIN không có
    hàng ps_t (không hội tụ) ⇒ không có khoá của đại lượng đó, không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    def hang_so(bang: Any) -> Dict[str, List[float]]:
        return {str(h.get("text")): [float(c.get("number")) for c in h.iter() if ten(c) == "cell"
                                     and c.get("number") is not None]
                for h in bang.iter() if ten(h) == "category"}

    ra: Dict[str, float] = {}
    lenh = [e for e in ET.parse(p).getroot().iter() if ten(e) == "command"]
    for e in lenh:
        if e.get("command") == "Logistic Regression":
            bang = [b for b in e.iter() if ten(b) == "pivotTable" and b.get("subType") == "Variables in the Equation"]
            for nhan, o in (hang_so(bang[-1]) if bang else {}).items():
                if len(o) >= 2:
                    k = "hang_so" if nhan == "Constant" else nhan
                    ra |= {f"ps_{k}_uoc": o[0], f"ps_{k}_se": o[1]}
    genlin = [e for e in lenh if e.get("command") == "Generalized Linear Models"]
    khoa = {1: ("md",), 3: ("rd", "rr", "or")}.get(len(genlin), ())
    for k, e in zip(khoa, genlin):
        for b in (b for b in e.iter() if ten(b) == "pivotTable" and b.get("subType") == "ParameterEstimates"):
            o = hang_so(b).get("ps_t") or []
            if len(o) >= 2:
                ra |= {f"{k}_uoc": o[0], f"{k}_se": o[1]}
    return ra


def _doc_oxml_nhi_thuc_am(p: Path) -> Dict[str, float]:
    """Đọc OXML GENLIN nhị thức âm: bảng «ParameterEstimates» — «(Intercept)» ⇒ b_hang_so, «na_t» ⇒ b_nhom, hiệp biến
    giữ tên cột, «(Negative binomial)» ⇒ alpha_uoc (θ = 1/α). Sai số chuẩn của SPSS là thông tin QUAN SÁT đồng thời
    (β, α) ⇒ khoá `b_<k>_se_qs` (không phải `b_<k>_se` của glm.nb). Hàng thiếu (không hội tụ) ⇒ không có khoá, không
    gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    ra: Dict[str, float] = {}
    for b in (b for b in ET.parse(p).getroot().iter() if ten(b) == "pivotTable"
              and b.get("subType") == "ParameterEstimates"):
        for h in (h for h in b.iter() if ten(h) == "category"):
            o = [float(c.get("number")) for c in h.iter() if ten(c) == "cell" and c.get("number") is not None]
            nhan = str(h.get("text"))
            if nhan == "(Negative binomial)" and o:
                ra |= {"alpha_uoc": o[0], "theta_uoc": 1.0 / o[0]} if o[0] > 0 else {}
            elif len(o) >= 2 and nhan not in ("(Scale)",):
                k = {"(Intercept)": "hang_so", "na_t": "nhom"}.get(nhan, nhan)
                ra |= {f"b_{k}_uoc": o[0], f"b_{k}_se_qs": o[1]}
    return ra


def _doc_oxml_dong_thuan(p: Path) -> Dict[str, float]:
    """Đọc OXML đồng thuận: «Descriptive Statistics» hàng dt_d ⇒ bias (Mean), dlc (Std. Deviation); «Coefficients»
    hàng dt_m ⇒ chech_do_doc (B), chech_se (Std. Error), chech_p (Sig.); «Intraclass Correlation Coefficient» hàng
    «Single Measures» ⇒ icc, icc_duoi, icc_tren. Ô đọc theo NHÃN cột (SET OLANG=ENGLISH), không theo vị trí; ô thiếu ⇒
    không có khoá, không gán 0."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    def ten(e: Any) -> str:
        return str(e.tag).rsplit("}", 1)[-1]

    def o_theo_nhan(h: Any) -> Dict[str, float]:
        ra_: Dict[str, float] = {}
        for c in (c for c in h.iter() if ten(c) == "category" and c is not h):
            so = next((o.get("number") for o in c.iter() if ten(o) == "cell" and o.get("number") is not None),
                      None)
            if so is not None:
                ra_.setdefault(str(c.get("text")), float(so))
        return ra_

    ra: Dict[str, float] = {}
    for b in (b for b in ET.parse(p).getroot().iter() if ten(b) == "pivotTable"):
        loai_bang = b.get("subType")
        for h in (h for h in b.iter() if ten(h) == "category"):
            nhan, o = str(h.get("text")), o_theo_nhan(h)
            if loai_bang == "Descriptive Statistics" and nhan == "dt_d":
                ra |= {k: o[c] for k, c in (("bias", "Mean"), ("dlc", "Std. Deviation")) if c in o}
            elif loai_bang == "Coefficients" and nhan == "dt_m":
                ra |= {k: o[c] for k, c in (("chech_do_doc", "B"), ("chech_se", "Std. Error"),
                                            ("chech_p", "Sig.")) if c in o}
            elif loai_bang == "Intraclass Correlation Coefficient" and nhan == "Single Measures":
                ra |= {k: o[c] for k, c in (("icc", "Intraclass Correlation"), ("icc_duoi", "Lower Bound"),
                                            ("icc_tren", "Upper Bound")) if c in o}
    return ra


def _doc_kq_spss(p: Path, loai: str) -> Dict[str, float]:
    if loai == "chuoi_thoi_gian":
        return _doc_oxml_its(p)
    if loai == "do_lap":
        return _doc_oxml_do_lap(p)
    if loai == "canh_tranh":
        return _doc_oxml_canh_tranh(p)
    if loai == "diem_xu_huong":
        return _doc_oxml_diem_xu_huong(p)
    if loai == "nhi_thuc_am":
        return _doc_oxml_nhi_thuc_am(p)
    if loai == "sinh_thai":
        import mo_hinh_sinh_thai as MST  # noqa: PLC0415

        return MST.doc_kq_spss(p)
    if loai == "di_truyen":
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        return MLDT.doc_kq_spss(p)
    if loai == "giai_thua":
        import mo_hinh_giai_thua as MGT  # noqa: PLC0415

        return MGT.doc_kq_spss(p)
    if loai == "dong_thuan":
        return _doc_oxml_dong_thuan(p)
    if loai == "ban_do":
        import mo_hinh_ban_do as MBD  # noqa: PLC0415

        return MBD.doc_kq_spss(p)
    if loai == "n_cua_1":
        import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

        return MN1.doc_kq_spss(p)
    if loai == "mo_ta_ca":
        import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

        return MTC.doc_kq_spss(p)
    if loai == "delphi":
        import mo_hinh_delphi as MDP  # noqa: PLC0415

        return MDP.doc_kq_spss(p)
    with p.open(encoding="utf-8-sig", newline="") as f:
        dong = list(csv.DictReader(f))
    if loai == "dinh_tinh":
        return {f"n_{i}": float(r["n"]) for i, r in enumerate(dong)}
    ra: Dict[str, float] = {}
    for k, v in dong[0].items():  # ô trống (giá trị thiếu hệ thống, vd ICER khi ΔE = 0) ⇒ không có khoá, không gán 0
        try:
            ra[k.strip()] = float(v)
        except (TypeError, ValueError):
            continue
    return ra


# SPSS chỉ xuất các đại lượng tính được bằng RANK/AGGREGATE (dự báo: C-statistic + Brier — hai số này đã phụ thuộc mọi
# hệ số của mô hình); R so ĐỦ mọi đại lượng kể cả OR từng yếu tố. Gộp (22/11/2026): SPSS so ước lượng chung, hiệu ứng
# tuyệt đối và Egger; phân nhóm (số nhóm thay đổi theo dữ liệu) chỉ R so.
DAI_LUONG_SPSS = {"du_bao": ("c_statistic", "brier")}
# 22/11/2026: hiệu ứng cố định của gộp (metafor method = "FE") và kappa hai người mã hoá (định tính) — chỉ R so.
_CHI_R = ("rr_nhom_", "q_giua_nhom", "p_giua_nhom", "rr_gop_co_dinh", "ci_duoi_co_dinh", "ci_tren_co_dinh", "kappa",
          "n_ban", "chong_lan_")


def dai_luong_spss(loai: str, py: Dict[str, float]) -> Optional[List[str]]:
    if loai == "do_lap":  # số người/số lần đo không có trong bảng OMS đọc lại — R so hai số này
        return [k for k in py if k not in ("n_nguoi", "n_quan_sat")]
    if loai == "canh_tranh":  # SPSS: HR theo nguyên nhân (COXREG); Fine–Gray, CIF, nhóm × log t chỉ R
        return [k for k in py if k.startswith(("cs1_", "cs2_"))]
    if loai == "ca_thuan_tap":  # SPSS: số đếm, tỷ lệ chọn, tỷ suất, HR Prentice/Barlow; nhóm × log t chỉ R
        import mo_hinh_ca_thuan_tap as MCTT  # noqa: PLC0415

        return MCTT.khoa_spss(py)
    if loai == "sccs":  # SPSS: số đếm, người–ngày, log IRR và SE; mô hình phụ cửa sổ trước chỉ R
        import mo_hinh_sccs as MSC  # noqa: PLC0415

        return MSC.khoa_spss(py)
    if loai == "sinh_thai":  # SPSS: hệ số + SE quan sát đồng thời, α/θ, quasi-Poisson; VIF, SMR, log hợp lý, n chỉ R
        import mo_hinh_sinh_thai as MST  # noqa: PLC0415

        return MST.khoa_spss(py)
    if loai == "di_truyen":  # SPSS: hệ số cộng tính + 2 bậc tự do; tần số, MAF, Hardy–Weinberg, xu hướng và
        # mô hình trội/lặn chỉ R kiểm
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        return MLDT.khoa_spss(py)
    if loai == "giai_thua":  # SPSS: hệ số mô hình chính + mô hình tương tác; trung bình nhóm, sigma, nhiều nhánh,
        # ước lượng thô và n chỉ R kiểm
        import mo_hinh_giai_thua as MGT  # noqa: PLC0415

        return MGT.khoa_spss(py)
    if loai == "diem_xu_huong":  # SPSS: hệ số điểm xu hướng + hiệu ứng; hiệu chuẩn hoá, cỡ mẫu hiệu dụng, n chỉ R
        return [k for k in py if k.startswith(("ps_", "md_", "rd_", "rr_", "or_"))]
    if loai == "nhi_thuc_am":  # SPSS: hệ số, SE quan sát đồng thời, α/θ; SE glm.nb, log hợp lý, n chỉ R
        return [k for k in py if (k.startswith("b_") and k.endswith(("_uoc", "_se_qs")))
                or k in ("alpha_uoc", "theta_uoc")]
    if loai == "dong_thuan":  # SPSS: độ chệch, ĐLC hiệu, chệch tỷ lệ, ICC + KTC; giới hạn đồng thuận, Shapiro–Wilk, n
        # chỉ R (giới hạn là hàm của độ chệch, ĐLC, n — SPSS không có thủ tục Bland–Altman gốc)
        return [k for k in ("bias", "dlc", "chech_do_doc", "chech_se", "chech_p", "icc", "icc_duoi", "icc_tren")
                if k in py]
    if loai in ("gop", "dinh_tinh"):
        return [k for k in py if not k.startswith(_CHI_R)]
    if loai == "ban_do":  # SPSS: số nguồn theo nhóm/ô (AGGREGATE); KTC Wilson, số nhóm, số ô trống chỉ R
        import mo_hinh_ban_do as MBD  # noqa: PLC0415

        return MBD.khoa_spss(py)
    if loai == "gop_mang_luoi":  # SPSS: n, Q, τ², Q giữa thiết kế, hiệu ứng ngẫu nhiên; ước lượng trực tiếp chỉ R
        import mo_hinh_gop_mang_luoi as MNM  # noqa: PLC0415

        return MNM.khoa_spss(py)
    if loai == "n_cua_1":  # SPSS: từng người + gộp; thành phần phương sai ψ² chỉ R
        import mo_hinh_n_cua_1 as MN1  # noqa: PLC0415

        return MN1.khoa_spss(py)
    if loai == "mo_ta_ca":  # SPSS: mọi khoá theo chỉ số; số mốc và thời gian theo dõi (khai báo G1) chỉ R
        import mo_hinh_mo_ta_ca as MTC  # noqa: PLC0415

        return MTC.khoa_spss(py)
    if loai == "delphi":  # SPSS: mọi khoá (phản hồi từng vòng, mục × vòng, đếm phân loại cuối)
        import mo_hinh_delphi as MDP  # noqa: PLC0415

        return MDP.khoa_spss(py)
    return list(DAI_LUONG_SPSS[loai]) if loai in DAI_LUONG_SPSS else None


def so_khop(py: Dict[str, float], khac: Dict[str, float], chi: Optional[Sequence[str]] = None,
            dung_sai: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """So từng đại lượng (sai số tương đối theo SAI_SO; `dung_sai` đè riêng từng khoá — xem DUNG_SAI_R)."""
    lech = []
    for k, v in ((k, py[k]) for k in (chi or py)):
        if k not in khac:
            lech.append(f"{k}: thiếu")
            continue
        tol = SAI_SO["brier"] if k == "brier" else SAI_SO["or"] if k.startswith("or_") else SAI_SO["mac_dinh"]
        tol = (dung_sai or {}).get(k, tol)
        if abs(float(v) - float(khac[k])) > tol * max(1.0, abs(float(v))):
            lech.append(f"{k}: Python {v:.10g} ≠ {khac[k]:.10g}")
    return {"trang_thai": "KHOP" if not lech else "LECH", "lech": lech, "so_dai_luong": len(chi or py)}


def kiem_cheo(loai: str, ts: Dict[str, Any], hang: List[Dict[str, Any]], d: Path, gate: str,
              py: Dict[str, float], boot: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    can = [b for b, _ in _gia_tri_spss(loai, ts)]
    tam = Path(tempfile.mkdtemp(prefix="ptdt_"))
    ket: Dict[str, Any] = {}
    try:
        csv_p = tam / "du_lieu.csv"
        with csv_p.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(can)
            w.writerows([[r.get(c, "") for c in can] for r in (
                hang_rong_do_lap(ts, hang) if loai == "do_lap" and dang_rong_do_lap(ts) else hang)])
        (d / "r").mkdir(exist_ok=True)  # KHÔNG ghi vào scripts/ — dấu vân tay xác nhận G6 tính trên scripts/
        (d / "spss").mkdir(exist_ok=True)
        # R
        r_ra = tam / "r_kq.txt"
        ma_r = kich_ban_r(loai, ts, csv_p, r_ra)
        (d / "r" / f"{gate}_{loai}.R").write_text(ma_r.replace(csv_p.as_posix(), "<du_lieu_khoa.csv>")
                                                        .replace(r_ra.as_posix(), "<ket_qua.txt>"),
                                                        encoding="utf-8", newline="\n")
        try:
            import cau_noi_r as CR  # noqa: PLC0415

            (tam / "kb.R").write_text(ma_r, encoding="utf-8", newline="\n")
            kq = subprocess.run([str(CR.tim_r()), str(tam / "kb.R")], capture_output=True, text=True, timeout=900,
                                cwd=str(tam), check=False)
            ket["r"] = (so_khop(py, _doc_kq_r(r_ra), dung_sai=DUNG_SAI_R.get(loai)) if r_ra.is_file() else
                        {"trang_thai": "LOI", "lech": [(kq.stderr or kq.stdout).strip()[-400:]]})
            if boot is not None and r_ra.is_file():  # bootstrap lạc quan — sai số Monte Carlo, không đòi khớp tất định
                kr = _doc_kq_r(r_ra)
                sb = so_khop_bootstrap(boot, kr)
                ket["r"]["bootstrap"] = {**sb, "r": {k: kr[k] for k in kr if "hieu_chinh" in k or k.startswith(
                    ("mcse_", "B_hop_le"))}}
                if sb["trang_thai"] == "LECH" and ket["r"]["trang_thai"] == "KHOP":
                    ket["r"]["trang_thai"] = "LECH"
                    ket["r"]["lech"] = ket["r"].get("lech", []) + sb["lech"]
        except Exception as e:  # noqa: BLE001 — không chạy được R ⇒ KHÔNG ĐO ĐƯỢC, không phải «khớp»
            ket["r"] = {"trang_thai": "KHONG_DO_DUOC", "lech": [f"{type(e).__name__}: {e}"]}
        # SPSS
        try:
            import cau_noi_spss as S  # noqa: PLC0415

            ngan = Path(tempfile.mkdtemp(prefix="ptdt", dir=str(S._goc_tam_ngan())))
            shutil.copy2(csv_p, ngan / "dl.csv")
            sp_ra = ngan / ("kq.xml" if loai in LOAI_OXML else "kq.csv")  # OMS
            ma_sps = kich_ban_spss(loai, ts, ngan / "dl.csv", sp_ra)
            (ngan / "kb.sps").write_text(ma_sps, encoding="utf-8", newline="\n")
            (d / "spss" / f"{gate}_{loai}.sps").write_text(
                ma_sps.replace(str(ngan / "dl.csv"), "<du_lieu_khoa.csv>").replace(str(sp_ra),
                                                                                 f"<ket_qua{sp_ra.suffix}>"),
                encoding="utf-8", newline="\n")
            ma, _out, err = S.chay_spss(S.tim_spss(), ["--cu-phap", str(ngan / "kb.sps")], thu_muc=ngan, thoi_han=900)
            ket["spss"] = (so_khop(py, _doc_kq_spss(sp_ra, loai), dai_luong_spss(loai, py)) if sp_ra.is_file() else
                           {"trang_thai": "LOI", "lech": [str(err)[-400:]]})
            shutil.rmtree(ngan, ignore_errors=True)
        except Exception as e:  # noqa: BLE001
            ket["spss"] = {"trang_thai": "KHONG_DO_DUOC", "lech": [f"{type(e).__name__}: {e}"]}
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    tt = [v["trang_thai"] for v in ket.values()]
    tong = "LECH" if "LECH" in tt else "LOI" if "LOI" in tt else "KHOP" if all(t == "KHOP" for t in tt) else \
        "KHONG_DO_DUOC"
    return {"trang_thai": tong, "phan_mem": ket, "dai_luong_python": py}


# ─────────────────────────────── ghi kết quả ───────────────────────────────
def md_ket_qua(study: str, gate: str, loai: str, kq: Dict[str, Any], kc: Optional[Dict[str, Any]]) -> str:
    def so(v, n=3):
        return "—" if v is None else f"{v:.{n}f}".replace(".", ",")

    luc = datetime.now().isoformat(timespec="seconds")
    dl = [f"# Kết quả phân tích {gate} — {study} ({loai})", "",
          f"_Chạy {luc} · dữ liệu đã khoá (G5) · SAP đã khoá (G4)._", ""]
    if kq.get("hiep_bien_phan_loai"):
        dl += ["- Hiệp biến phân loại vào mô hình bằng biến giả: " + "; ".join(
            f"{c} ({', '.join(v['ten'])}; tham chiếu mã {v['tham_chieu']})"
            for c, v in kq["hiep_bien_phan_loai"].items()), ""]
    if kq.get("hiep_bien_nhieu_muc_tinh_nhu_so"):
        dl += ["- ⚠️ Hiệp biến nhiều mức đang tính như số đo (một hệ số cho mỗi bậc mã): " + ", ".join(
            f"{x['bien']} ({x['so_muc']} mức)" for x in kq["hiep_bien_nhieu_muc_tinh_nhu_so"])
            + ". Chỉ đúng khi SAP định trước dùng làm điểm số; biến danh mục phải khai `hiep_bien_phan_loai`.", ""]
    if loai == "chan_doan":
        a = kq["auc"]
        dl += [f"- AUC = {so(a['auc'])} (KTC 95% {so(a['ci_95'][0])}–{so(a['ci_95'][1])}); có bệnh {a['n_co_benh']}, "
               f"không bệnh {a['n_khong_benh']}", f"- Ngưỡng {kq['bang_2x2']['nguong']}: "]
        for ten, nhan in (("do_nhay", "Độ nhạy"), ("do_dac_hieu", "Độ đặc hiệu"), ("ppv", "PPV"), ("npv", "NPV")):
            x = kq[ten]
            dl.append(f"  - {nhan} = {so(x['uoc_luong'])} ({x['k']}/{x['n']}; KTC 95% Wilson "
                      f"{so(x['ci_95_wilson'][0])}–{so(x['ci_95_wilson'][1])})")
    elif loai == "du_bao":
        c = kq["c_statistic"]
        dl += [f"- C-statistic (trong mẫu) = {so(c['auc'])} (KTC 95% {so(c['ci_95'][0])}–{so(c['ci_95'][1])}); "
               f"Brier = {so(kq['brier'], 4)}; n = {kq['n']}, biến cố = {kq['n_bien_co']}, EPV = {kq['epv']}", "",
               "| Yếu tố | OR | KTC 95% | p |", "|---|---|---|---|"]
        dl += [f"| {h['bien']} | {so(h['or'])} | {so(h['ci_95'][0])}–{so(h['ci_95'][1])} | {so(h['p'], 4)} |"
               for h in kq["he_so"][1:]]
        bt = kq.get("bootstrap")
        if bt:  # 22/11/2026 (việc B): hiệu chỉnh lạc quan — Python và R chạy thật, cùng bảng
            r = bt.get("r") or {}
            dl += ["", f"Hiệu chỉnh lạc quan bằng bootstrap {bt['B']} lần ({bt['B_hop_le']} lần hợp lệ):", "",
                   "| Chỉ số | Biểu kiến | Hiệu chỉnh (Python) | Hiệu chỉnh (R) |", "|---|---|---|---|"]
            for k, nhan in (("c", "C-statistic"), ("do_doc", "Độ dốc hiệu chuẩn"),
                            ("citl", "Calibration-in-the-large")):
                dl.append(f"| {nhan} | {so(bt['bieu_kien'][k])} | {so(bt[k + '_hieu_chinh'])} | "
                          f"{so(r.get(k + '_hieu_chinh'))} |")
            dl += ["", f"Đối chiếu Python ↔ R theo sai số Monte Carlo: {bt.get('kiem_cheo_r') or '—'}"]
        dc = kq.get("duong_cong_quyet_dinh")
        if dc:
            hc = (bt or {}).get("loi_ich_rong_hieu_chinh") or [None] * len(dc["nguong"])
            dl += ["", "Đường cong quyết định — lợi ích ròng tại dải ngưỡng SAP định trước:", "",
                   "| Ngưỡng | Mô hình | Mô hình, sau hiệu chỉnh lạc quan | Can thiệp tất cả |", "|---|---|---|---|"]
            dl += [f"| {so(100 * t, 0)}% | {so(a, 4)} | {so(h, 4)} | {so(b, 4)} |"
                   for t, a, h, b in zip(dc["nguong"], dc["mo_hinh"], hc, dc["can_thiep_tat_ca"])]
        if kq.get("phi_tuyen"):
            pt = kq["phi_tuyen"]
            dl += ["", f"Kiểm quan hệ tuyến tính với logit bằng spline {pt['so_nut']} nút (tỷ số hợp lý):", "",
                   "| Yếu tố | χ² | df | p |", "|---|---|---|---|"]
            dl += [f"| {h['bien']} | {so(h['chi2'], 2)} | {h['df']} | {so(h['p'], 4)} |" if "chi2" in h else
                   f"| {h['bien']} | — | — | {h['ly_do']} |"
                   for h in [*pt["tung_yeu_to"], *([{"bien": "Mọi yếu tố", **pt["chung"]}] if pt.get("chung") else [])]]
        for t in kq.get("hieu_nang_theo_nhom") or []:
            kt = lambda x, n=3: "—" if not x else f"{so(x[0], n)} đến {so(x[1], n)}"  # noqa: E731
            dl += ["", f"Hiệu năng của cùng mô hình, giữ nguyên hệ số, theo `{t['bien']}` (trong mẫu; "
                       f"{t['n_thieu']} người thiếu biến phân nhóm):", "",
                   "| Mức | Số người | Biến cố | C-statistic (KTC 95%) | Độ dốc hiệu chuẩn (KTC 95%) | "
                   "Quan sát/kỳ vọng (KTC 95%) | Brier |", "|---|---|---|---|---|---|---|"]
            for m in t["nhom"]:
                c_, d_ = m.get("c_statistic") or {}, m.get("do_doc") or {}
                dl.append(f"| {m['muc']} | {m['n']} | {m['n_bien_co']} | " + (
                    f"{m['ly_do']} | — | — | — |" if m.get("ly_do") else
                    f"{so(c_['auc'])} ({kt(c_['ci_95'])}) | {so(d_.get('uoc_luong'))} ({kt(d_.get('ci_95'))}) | "
                    f"{so(m['ty_so_o_e'])} ({kt(m['ci_95_o_e'])}) | {so(m['brier'], 4)} |"))
            if t.get("hieu_c"):
                h = t["hieu_c"]
                dl += ["", f"Chênh lệch C-statistic, mức {h['muc'][0]} trừ mức {h['muc'][1]}: {so(h['uoc_luong'])} "
                           f"(KTC 95% {kt(h['ci_95'])})"]
    elif loai == "gop":
        co_dinh = "RR cố định Mantel–Haenszel" if kq.get("cach_gop") == "mantel_haenszel" else "RR cố định"
        dl += [f"- Cách tính: {kq['phuong_phap']}" + (" (SAP định trước)" if kq.get("cach_gop") else ""),
               f"- RR gộp (ngẫu nhiên, {'REML' if kq.get('cach_gop') in CACH_GOP_REML else 'DL'}"
               f"{', Hartung–Knapp' if kq.get('cach_gop') in CACH_GOP_HK else ''}) = {so(kq['rr_gop_ngau_nhien'])} "
               f"(KTC 95% {so(kq['ci_95'][0])}–"
               f"{so(kq['ci_95'][1])}); {co_dinh} = {so(kq['rr_gop_co_dinh'])}; τ² = {so(kq['tau2'], 4)}; "
               f"I² = {so(kq['i2_pct'], 1)}%; Q = {so(kq['q'], 2)} (df {kq['df']}, p = {so(kq.get('p_q'), 3)}); "
               f"k = {kq['k']}",
               *([f"- KTC 95% thường (không hiệu chỉnh Hartung–Knapp) = {so(kq['ci_95_thuong'][0])}–"
                  f"{so(kq['ci_95_thuong'][1])}" + (" — RỘNG hơn KTC Hartung–Knapp, phải báo cả hai" if
                                                     kq.get("hk_hep_hon") else "")] if kq.get("ci_95_thuong") else []),
               *([f"- Khoảng dự báo 95% cho RR của một nghiên cứu mới (t, k − 2 bậc tự do): "
                  f"{so(kq['khoang_du_bao_95'][0])}–{so(kq['khoang_du_bao_95'][1])}"] if kq.get("khoang_du_bao_95")
                 else ["- Khoảng dự báo 95%: không tính khi có dưới 3 nghiên cứu"]), "",
               "| Nghiên cứu | Biến cố/N can thiệp | Biến cố/N chứng | RR | KTC 95% | Trọng số (%) |",
               "|---|---|---|---|---|---|"]
        dl += [f"| {t['nghien_cuu']} | {t.get('su_kien_can_thiep', '—')}/{t.get('n_can_thiep', '—')} | "
               f"{t.get('su_kien_chung', '—')}/{t.get('n_chung', '—')} | {so(t['rr'])} | {so(t['ci_95'][0])}–"
               f"{so(t['ci_95'][1])} | {so(t['trong_so_ngau_nhien_pct'], 1)} |" for t in kq["tung_nghien_cuu"]]
        eg = kq.get("egger") or {}
        if eg.get("da_chay"):
            dl += ["", f"- Kiểm định Egger (k = {eg['k']}): hệ số bất đối xứng {so(eg['he_so_bat_doi_xung'])}, "
                       f"t = {so(eg['t'], 2)} (df {eg['df']}), p = {so(eg['p'], 3)}"]
        elif eg:
            dl += ["", f"- Kiểm định Egger: không chạy — {eg.get('ly_do')}"]
        hu = kq.get("hieu_ung_tuyet_doi") or {}
        if hu:
            dl.append(f"- Hiệu ứng tuyệt đối (trên 1000 người): nhóm chứng {so(hu['bien_co_chung_moi_1000'], 1)}, "
                      f"can thiệp {so(hu['bien_co_can_thiep_moi_1000'], 1)}; hiệu số {so(hu['hieu_so_moi_1000'], 1)} "
                      f"(KTC 95% {so(hu['ci_95_hieu_so_moi_1000'][0], 1)} đến "
                      f"{so(hu['ci_95_hieu_so_moi_1000'][1], 1)})")
        pn = kq.get("phan_nhom") or {}
        if pn:
            dl += ["", f"Phân nhóm theo `{pn['bien']}`:", "", "| Phân nhóm | k | RR | KTC 95% | I² (%) |",
                   "|---|---|---|---|---|"]
            dl += [f"| {g['nhan']} | {g['k']} | {so(g['rr'])} | {so(g['ci_95'][0])}–{so(g['ci_95'][1])} | "
                   f"{so(g['i2_pct'], 1)} |" for g in pn["nhom"]]
            if pn.get("q_giua_nhom") is not None:
                dl += ["", f"- Khác biệt giữa phân nhóm: Q = {so(pn['q_giua_nhom'], 2)} (df {pn['df_giua_nhom']}), "
                           f"p = {so(pn['p_giua_nhom'], 3)}"]
        cl = kq.get("chong_lan") or {}
        if cl:
            dl += ["", f"Chồng lấn nghiên cứu gốc giữa {cl['so_tong_quan']} tổng quan (ma trận trích dẫn): "
                       f"{cl['so_nghien_cuu_goc']} nghiên cứu gốc duy nhất, {cl['tong_luot_dua_vao']} lượt đưa vào; "
                       f"tỷ lệ phủ đã hiệu chỉnh CCA = {so(cl['cca_pct'], 1)}% (mức {cl['muc']} — {cl['nguon']})", "",
                   "| Tổng quan (cột) | Số nghiên cứu gốc |", "|---|---|"]
            dl += [f"| {t['cot']} | {t['so_nghien_cuu']} |" for t in cl["theo_tong_quan"]]
    elif loai == "kinh_te":
        def tien(v):
            return "—" if v is None else f"{v:,.0f}".replace(",", ".")

        dl += [f"- Chi phí trung bình: can thiệp {tien(kq['chi_phi_tb']['can_thiep'])} · so sánh "
               f"{tien(kq['chi_phi_tb']['so_sanh'])}; hiệu quả trung bình: can thiệp "
               f"{so(kq['hieu_qua_tb']['can_thiep'])} · so sánh {so(kq['hieu_qua_tb']['so_sanh'])} "
               f"(n = {kq['n']['can_thiep']} / {kq['n']['so_sanh']})",
               f"- ΔC = {tien(kq['delta_c'])} (KTC 95% bootstrap {tien(kq['ci_95_delta_c'][0])} đến "
               f"{tien(kq['ci_95_delta_c'][1])}); ΔE = {so(kq['delta_e'])} (KTC 95% {so(kq['ci_95_delta_e'][0])} đến "
               f"{so(kq['ci_95_delta_e'][1])})",
               f"- ICER = {tien(kq['icer'])} trên một đơn vị hiệu quả — {kq['goc_phan_tu']}",
               f"- NMB tại ngưỡng WTP {tien(kq['nguong_wtp'])} = {tien(kq['nmb_tai_wtp'])} (KTC 95% "
               f"{tien(kq['ci_95_nmb'][0])} đến {tien(kq['ci_95_nmb'][1])})",
               "- Mặt phẳng chi phí–hiệu quả (% lần lặp bootstrap): " + "; ".join(
                   f"{NHAN_GOC.get(k, k)} {so(v, 1)}%" for k, v in kq["mat_phang_bootstrap_pct"].items()), "",
               "| Ngưỡng WTP (bội số) | WTP | Tỷ lệ lần lặp chi phí–hiệu quả |", "|---|---|---|"]
        dl += [f"| ×{so(x['boi_so'], 2)} | {tien(x['wtp'])} | {so(x['ty_le_chi_phi_hieu_qua'])} |" for x in kq["ceac"]]
        dl += ["", f"_Bootstrap {kq['bootstrap']['kieu']}, B = {kq['bootstrap']['so_lap']}, seed "
                   f"{kq['bootstrap']['hat_giong']}. Báo cáo theo {kq['chuan_bao_cao']}. {kq['ghi_chu']}_"]
    elif loai == "chuoi_thoi_gian":
        def df_(x):
            return so(x["df"], 2) + (f" (sàn; Satterthwaite {so(x['df_tho'], 2)})" if x["df_tho"] != x["df"] else "")

        dl += [f"- Chuỗi {kq['n']} điểm thời gian: {kq['n_truoc']} trước + {kq['n_sau']} sau can thiệp; thời điểm "
               f"«{kq['don_vi_thoi_gian']}» {so(kq['thoi_diem_dau'], 0)}–{so(kq['thoi_diem_cuoi'], 0)}, cách đều "
               f"{so(kq['khoang_cach'], 2)}; can thiệp từ thời điểm {so(kq['thoi_diem_can_thiep'], 0)}",
               f"- Tự tương quan bậc 1: ρ = {so(kq['rho'], 3)}", "",
               "| Hệ số | Ước lượng | Sai số chuẩn | Bậc tự do | KTC 95% | p |", "|---|---|---|---|---|---|"]
        for k, nhan in (("doc_truoc", "Độ dốc trước can thiệp (mỗi khoảng đo)"),
                        ("muc", "Thay đổi mức ngay sau can thiệp"),
                        ("doc", "Thay đổi độ dốc sau can thiệp (mỗi khoảng đo)"),
                        ("doc_sau", "Độ dốc sau can thiệp (mỗi khoảng đo)")):
            x = kq[k]
            dl.append(f"| {nhan} | {so(x['uoc'])} | {so(x['se'])} | {df_(x)} | {so(x['CI_95'][0])} đến "
                      f"{so(x['CI_95'][1])} | {so(x['p'], 3)} |")
        dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
        dl += [f"- Cảnh báo: {c}" for c in kq.get("canh_bao") or []]
    elif loai == "truoc_sau":
        if kq["kieu_ket_cuc"] == "lien_tuc":
            dl += [f"- {kq['n']} người đủ hai lần đo («{kq['cot_truoc']}» → «{kq['cot_sau']}»): trung bình trước "
                   f"{so(kq['tb_truoc'])} (ĐLC {so(kq['sd_truoc'])}), sau {so(kq['tb_sau'])} (ĐLC {so(kq['sd_sau'])})"
                   f"; tương quan trước–sau r = {so(kq['tuong_quan'])}",
                   f"- Hiệu trung bình (sau − trước) = {so(kq['hieu_tb'])} (KTC 95% {so(kq['ci_95'][0])} đến "
                   f"{so(kq['ci_95'][1])}); ĐLC của hiệu {so(kq['sd_hieu'])}; t = {so(kq['t'], 2)} (df {kq['df']}), "
                   f"p = {so(kq['p'], 4)}; hiệu chuẩn hoá d_z = {so(kq['d_z'])}"]
        else:
            bc = kq["bang_cap"]
            dl += [f"- {kq['n']} người đủ hai lần đo («{kq['cot_truoc']}» → «{kq['cot_sau']}»): tỷ lệ trước "
                   f"{so(100 * kq['ty_le_truoc'], 1)}%, sau {so(100 * kq['ty_le_sau'], 1)}%", "",
                   "| Trước \\ Sau | Sau = 1 | Sau = 0 |", "|---|---|---|",
                   f"| Trước = 1 | {bc['ca_hai_duong']} | {bc['truoc_duong_sau_am']} |",
                   f"| Trước = 0 | {bc['truoc_am_sau_duong']} | {bc['ca_hai_am']} |", "",
                   f"- Hiệu tỷ lệ (sau − trước) = {so(100 * kq['hieu_ty_le'], 1)} điểm % (KTC 95% Newcombe "
                   f"{so(100 * kq['ci_95'][0], 1)} đến {so(100 * kq['ci_95'][1], 1)})",
                   f"- McNemar tiệm cận: χ² = {so(kq['chi2'], 3)}, p = {so(kq['p'], 4)}; McNemar mid-p (độ nhạy): "
                   f"p = {so(kq['p_mid'], 4)}"]
        dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
        dl += [f"- Cảnh báo: {c}" for c in kq.get("canh_bao") or []]
    elif loai == "do_lap":
        import mo_hinh_do_lap as MDL  # noqa: PLC0415

        sl, c = kq["so_lan_do"], kq["cot"]
        nn = kq.get("n_nguoi_nhom")
        logit = kq["kieu_ket_cuc"] == "nhi_phan"
        dl += [f"- {kq['n_nguoi']} người, {kq['n_quan_sat']} lần đo (mỗi người {sl['it_nhat']}–{sl['nhieu_nhat']} lần, "
               f"trung vị {so(sl['trung_vi'], 1)}; {sl['so_nguoi_mot_lan']} người chỉ một lần đo)"
               + (f"; nhóm «{c['nhom']}»: 0 = {nn['0']} người, 1 = {nn['1']} người" if nn else "")
               + f"; thời điểm «{c['thoi_diem']}» {so(kq['thoi_diem_khoang'][0], 2)}–"
                 f"{so(kq['thoi_diem_khoang'][1], 2)}"]
        if kq["mo_hinh"] == "lmm":
            dl.append(f"- Phương sai giữa người σ²ᵤ = {so(kq['sigma2_u'], 4)}, "
                      f"trong người σ²ₑ = {so(kq['sigma2_e'], 4)};"
                      f" ICC = {so(kq['icc'])}")
        else:
            dl.append(f"- Tương quan làm việc trao đổi được α = {so(kq['alpha'])}"
                      + (f"; tham số tỷ lệ = {so(kq['scale'], 4)}" if kq.get("scale") is not None else ""))
        nhan = MDL.NHAN_HE_SO if c.get("nhom") else MDL.NHAN_HE_SO_MOT_NHOM
        dl += ["", "| Hệ số | Ước lượng" + (" (logit)" if logit else "") + " | Sai số chuẩn | "
               + ("OR (KTC 95%) | " if logit else "") + ("Bậc tự do | " if kq["mo_hinh"] == "lmm" else "")
               + "KTC 95% | p |", "|---|---|---|" + ("---|" if logit else "")
               + ("---|" if kq["mo_hinh"] == "lmm" else "") + "---|---|"]
        for k, h in kq["he_so"].items():
            chinh = " **(ước lượng chính)**" if k == kq["uoc_luong_chinh"] else ""
            dl.append(f"| {nhan.get(k, k)}{chinh} | {so(h['uoc'], 4)} | {so(h['se'], 4)} | "
                      + (f"{so(h['or'])} ({so(h['or_ci_95'][0])}–{so(h['or_ci_95'][1])}) | " if logit else "")
                      + (f"{so(h['df'], 1)} | " if kq["mo_hinh"] == "lmm" else "")
                      + f"{so(h['ci_95'][0], 4)} đến {so(h['ci_95'][1], 4)} | {so(h['p'], 4)} |")
        dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
        dl += [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]
    elif loai == "canh_tranh":
        c, dm = kq["cot"], kq["dem"]
        nhan_hs = {"nhom": f"Nhóm «{c['nhom']}» (1 so với 0)"}
        dl += [f"- {kq['n']} người; thời gian «{c['thoi_gian']}» {so(kq['thoi_gian_khoang'][0], 2)}–"
               f"{so(kq['thoi_gian_khoang'][1], 2)}; mã sự kiện «{c['su_kien']}» (0 kiểm duyệt · 1 biến cố quan tâm "
               f"· 2 biến cố cạnh tranh); EPV = {so(kq['epv'], 1)}", "",
               "| Nhóm | n | Biến cố quan tâm | Biến cố cạnh tranh | Kiểm duyệt |", "|---|---|---|---|---|"]
        for g_, nhan_g in (("0", f"{c['nhom']} = 0"), ("1", f"{c['nhom']} = 1"), ("tong", "Tổng")):
            x = dm[g_]
            dl.append(f"| {nhan_g} | {kq['n'] if g_ == 'tong' else kq['n_nhom'][g_]} | {x['quan_tam']} | "
                      f"{x['canh_tranh']} | {x['kiem_duyet']} |")

        def bang_hr(tieu: str, bang: Dict[str, Any], ten_hr: str, chinh: bool) -> List[str]:
            ra_ = ["", f"**{tieu}**", "", f"| Hệ số | {ten_hr} | KTC 95% | p |", "|---|---|---|---|"]
            for k, h in bang.items():
                dau = " **(ước lượng chính)**" if chinh and k == "nhom" else ""
                ra_.append(f"| {nhan_hs.get(k, k)}{dau} | {so(h['hr'])} | {so(h['hr_ci_95'][0])}–"
                           f"{so(h['hr_ci_95'][1])} | {so(h['p'], 4)} |")
            return ra_

        dl += bang_hr("Fine–Gray — HR dưới phân phối của biến cố quan tâm (sai số chuẩn vững)", kq["fine_gray"], "sHR",
                      True)
        dl += bang_hr("Cox theo nguyên nhân — biến cố quan tâm", kq["nguyen_nhan"]["quan_tam"], "HR", False)
        if kq["nguyen_nhan"]["canh_tranh"]:
            dl += bang_hr("Cox theo nguyên nhân — biến cố cạnh tranh", kq["nguyen_nhan"]["canh_tranh"], "HR", False)
        else:
            dl += ["", f"- HR theo nguyên nhân của biến cố cạnh tranh: không ước lượng "
                       f"({kq['nguyen_nhan']['ly_do_canh_tranh']})"]
        dl += ["", "**Tỷ lệ mắc tích luỹ (Aalen–Johansen)**" + (" — mốc mặc định: hết theo dõi chung"
                                                                  if kq["cif"]["moc_mac_dinh"] else ""), "",
               "| Nhóm | Mốc | Còn nguy cơ | Biến cố quan tâm (KTC 95%) | Biến cố cạnh tranh (KTC 95%) |",
               "|---|---|---|---|---|"]

        def pt(x: Dict[str, Any]) -> str:
            ci = x["ci_95"]
            return f"{so(100 * x['uoc'], 1)}%" + (f" ({so(100 * ci[0], 1)}–{so(100 * ci[1], 1)})" if ci else "")

        for g_, ds in kq["cif"]["nhom"].items():
            for x in ds:
                dl.append(f"| {c['nhom']} = {g_} | {so(x['moc'], 2)} | {x['n_rui_ro']} | {pt(x['quan_tam'])} | "
                          f"{pt(x['canh_tranh'])} |")
        tl = kq.get("ti_le") or {}
        dl += ["", f"- Hazard dưới phân phối tỷ lệ theo nhóm: hệ số nhóm × log t = {so(tl['uoc'], 4)} "
                   f"(SE {so(tl['se'], 4)}), p = {so(tl['p'], 4)}" if tl.get("uoc") is not None else
               f"- Hazard dưới phân phối tỷ lệ: chưa kiểm được — {tl.get('ly_do')}"]
        dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
        dl += [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]
    elif loai == "ca_thuan_tap":
        dl += md_ca_thuan_tap(kq, so)
    elif loai == "sccs":
        dl += md_sccs(kq, so)
    elif loai == "sinh_thai":
        dl += md_sinh_thai(kq, so)
    elif loai == "di_truyen":
        dl += md_di_truyen(kq, so)
    elif loai == "giai_thua":
        dl += md_giai_thua(kq, so)
    elif loai == "diem_xu_huong":
        dl += md_diem_xu_huong(kq, so)
    elif loai == "nhi_thuc_am":
        dl += md_nhi_thuc_am(kq, so)
    elif loai == "dong_thuan":
        dl += md_dong_thuan(kq, so)
    elif loai == "mot_nhanh":
        dl += md_mot_nhanh(kq, so)
    elif loai == "mr":
        dl += md_mr(kq, so)
    elif loai == "ban_do":
        dl += md_ban_do(kq, so)
    elif loai == "n_cua_1":
        dl += md_n_cua_1(kq, so)
    elif loai == "mo_ta_ca":
        dl += md_mo_ta_ca(kq, so)
    elif loai == "delphi":
        dl += md_delphi(kq, so)
    elif loai == "gop_mang_luoi":
        dl += md_gop_mang_luoi(kq, so)
    else:
        dl += [f"- {kq['n_ban_go_bang']} bản gỡ băng, {kq['so_chu_de']} chủ đề", "", "| Chủ đề | n | % |",
               "|---|---|---|"]
        dl += [f"| {c['chu_de']} | {c['n']} | {so(c['pct'], 1)} |" for c in kq["chu_de"]]
    if kc:
        dl += ["", f"**Kiểm chéo SPSS/R: {kc['trang_thai']}** — "
               + "; ".join(f"{k}: {v['trang_thai']}" for k, v in kc["phan_mem"].items())]
    return "\n".join(dl + ["", CAN_KIEM, ""])


def _dong_ket_cuc_tho(kq: Dict[str, Any], so: Any, nhi: bool) -> str:
    """Dòng kết cục THÔ (chưa trọng số) theo nhóm của IPTW — STROBE 15 (số biến cố theo nhóm); tóm tắt cũ thiếu khoá
    `ket_cuc_tho` ⇒ ghi rõ chưa có, không bịa."""
    th = kq.get("ket_cuc_tho")
    if not isinstance(th, dict):
        return "- Kết cục thô (chưa trọng số): tóm tắt G6 không có — chạy lại bộ máy"
    if nhi:
        return ("- Kết cục thô (chưa trọng số): " + "; ".join(
            f"nhóm {g} {th[g]['bien_co']}/{th[g]['n']} ({so(100 * th[g]['ty_le'], 1)}%)" for g in ("0", "1")))
    return ("- Kết cục thô (chưa trọng số): " + "; ".join(
        f"nhóm {g} trung bình {so(th[g]['trung_binh'])} (độ lệch chuẩn {so(th[g]['do_lech_chuan'])}; n = {th[g]['n']})"
        for g in ("0", "1")))


def md_diem_xu_huong(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả IPTW của `<gate>_ket_qua.md`: mô hình điểm xu hướng · cân bằng trước/sau · chồng lấn và cỡ mẫu
    hiệu dụng · hiệu ứng (ước lượng chính đánh dấu)."""
    c, nhi = kq["cot"], kq["kieu_ket_cuc"] == "nhi_phan"
    dps, tsw = kq["diem_xu_huong"], kq["trong_so"]
    dl = [f"- {kq['n']} người: «{c['nhom']}» = 1 có {kq['n_nhom']['1']}, = 0 có {kq['n_nhom']['0']}; ước lượng "
          f"{kq['uoc_luong']} ({'trên cả quần thể' if kq['uoc_luong'] == 'ATE' else 'trên nhóm được điều trị'}); "
          f"kết cục «{c['outcome']}» ({'nhị phân 0/1' if nhi else 'liên tục'})", "",
          "**Mô hình điểm xu hướng (hồi quy logistic của nhóm theo hiệp biến nền)**", "",
          "| Hệ số | β | SE | p |", "|---|---|---|---|"]
    dl += [f"| {'Hằng số' if k == 'hang_so' else k} | {so(h['uoc'], 4)} | {so(h['se'], 4)} | {so(h['p'], 4)} |"
           for k, h in kq["mo_hinh_ps"].items()]
    dl += ["", f"**Cân bằng hiệp biến — hiệu chuẩn hoá (ngưỡng |SMD| < {so(kq['smd_nguong'], 1)})**", "",
           "| Hiệp biến | Kiểu | SMD trước | SMD sau | Cân bằng sau |", "|---|---|---|---|---|"]
    dl += [f"| {x['bien']} | {'0/1' if x['nhi_phan'] else 'liên tục'} | {so(x['smd_truoc'], 3)} | "
           f"{so(x['smd_sau'], 3)} | {'đạt' if abs(x['smd_sau']) < kq['smd_nguong'] else 'CHƯA'} |"
           for x in kq["can_bang"]]
    dl += ["", f"- Điểm xu hướng: nhóm 0 {so(dps['min']['0'])}–{so(dps['max']['0'])}, nhóm 1 {so(dps['min']['1'])}–"
               f"{so(dps['max']['1'])}; khoảng chung {so(dps['khoang_chung'][0])}–{so(dps['khoang_chung'][1])}, "
               f"{dps['ngoai_khoang']} người ngoài khoảng",
           f"- Trọng số lớn nhất {so(tsw['max'], 2)}; cỡ mẫu hiệu dụng (Kish): nhóm 0 {so(tsw['ess']['0'], 1)}, nhóm 1 "
           f"{so(tsw['ess']['1'], 1)}",
           _dong_ket_cuc_tho(kq, so, nhi),
           "- Kết cục có trọng số: nhóm 0 " + (f"{so(100 * kq['ket_cuc_co_trong_so']['0'], 1)}%, nhóm 1 "
                                               f"{so(100 * kq['ket_cuc_co_trong_so']['1'], 1)}%" if nhi else
                                               f"{so(kq['ket_cuc_co_trong_so']['0'])}, nhóm 1 "
                                               f"{so(kq['ket_cuc_co_trong_so']['1'])}"),
           "", "**Hiệu ứng nhóm 1 so với 0 (GLM có trọng số, sai số chuẩn sandwich)**", "",
           "| Đại lượng | Ước lượng | KTC 95% | p |", "|---|---|---|---|"]
    nhan = {"md": "Hiệu trung bình", "rd": "Hiệu nguy cơ", "rr": "Tỷ số nguy cơ", "or": "Tỷ số chênh"}
    for k, h in kq["hieu_qua"].items():
        dau = " **(ước lượng chính)**" if k == kq["uoc_luong_chinh"] else ""
        if h is None:
            dl.append(f"| {nhan[k]} | không ước lượng ({kq['ly_do_khong_uoc_luong'].get(k)}) | — | — |")
        elif "ty_so" in h:
            dl.append(f"| {nhan[k]}{dau} | {so(h['ty_so'])} | {so(h['ty_so_ci_95'][0])}–{so(h['ty_so_ci_95'][1])} | "
                      f"{so(h['p'], 4)} |")
        else:
            dl.append(f"| {nhan[k]}{dau} | {so(h['uoc'], 4)} | {so(h['ci_95'][0], 4)} đến {so(h['ci_95'][1], 4)} | "
                      f"{so(h['p'], 4)} |")
    rd = kq["hieu_qua"].get("rd") if nhi else None
    if rd:
        # 06/12/2026: hiệu nguy cơ thường được diễn giải theo ĐIỂM PHẦN TRĂM (2,6 điểm % thay vì 0,0260) — bảng diễn
        # giải G6.5 ghi số nào thì tệp kết quả phải có đúng số đó (G6.5 đối chiếu từng số với nguồn)
        dl += ["", f"- Hiệu nguy cơ theo điểm phần trăm: {so(100 * rd['uoc'], 2)} (KTC 95% "
                   f"{so(100 * rd['ci_95'][0], 2)} đến {so(100 * rd['ci_95'][1], 2)})"]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_nhi_thuc_am(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả nhị thức âm của `<gate>_ket_qua.md`: tỷ suất thô từng nhóm · hệ số + tỷ số tỷ suất (ước lượng chính
    đánh dấu) · quá phân tán (θ, α, kiểm định so với Poisson) · số 0 quan sát/kỳ vọng."""
    import math as _m  # noqa: PLC0415

    c, off = kq["cot"], kq["co_offset"]
    don_vi = f"trên một đơn vị «{c['thoi_gian_phoi_nhiem']}»" if off else "trung bình mỗi người"
    dl = [f"- {kq['n']} người: «{c['nhom']}» = 1 có {kq['n_nhom']['1']}, = 0 có {kq['n_nhom']['0']}; kết cục đếm "
          f"«{c['outcome']}»" + (f"; thời gian phơi nhiễm «{c['thoi_gian_phoi_nhiem']}» (offset log)" if off else
                                 "; không offset (mọi người coi như cùng thời gian theo dõi)"), "",
          "| Nhóm | Số biến cố | " + ("Tổng thời gian" if off else "Số người") + f" | Tỷ suất thô ({don_vi}) |",
          "|---|---|---|---|"]
    for g in ("1", "0"):
        t_ = kq["ty_suat_tho"][g]
        dl.append(f"| {g} | {t_['bien_co']} | {so(t_['thoi_gian'], 2) if off else int(t_['thoi_gian'])} | "
                  f"{so(t_['ty_suat'], 4)} |")
    dl += ["", "**Hồi quy nhị thức âm (NB2, liên kết log)**", "",
           "| Hệ số | β | SE | Tỷ số tỷ suất (IRR) | KTC 95% IRR | p |", "|---|---|---|---|---|---|"]
    for k, h in kq["he_so"].items():
        nhan = {"hang_so": "Hằng số", "nhom": f"{c['nhom']} (1 vs 0) **(ước lượng chính)**"}.get(k, k)
        irr = "—" if k == "hang_so" else so(_m.exp(h["uoc"]), 3)
        ktc = "—" if k == "hang_so" else f"{so(_m.exp(h['ci_95'][0]), 3)} đến {so(_m.exp(h['ci_95'][1]), 3)}"
        dl.append(f"| {nhan} | {so(h['uoc'], 4)} | {so(h['se'], 4)} | {irr} | {ktc} | {so(h['p'], 4)} |")
    qp, s0 = kq["qua_phan_tan"], kq["so_0"]
    dl += ["", f"- Tham số quá phân tán: θ = {so(kq['theta']['uoc'], 3)} (SE {so(kq['theta']['se'], 3)}), α = 1/θ = "
               f"{so(kq['alpha'], 4)}; kiểm định tỷ số hợp lý nhị thức âm so với Poisson LR = {so(qp['lr'], 2)}, "
               f"p = {so(qp['p'], 4)} (α = 0 trên biên, ½χ²₁)",
           f"- Số người có 0 biến cố: quan sát {s0['quan_sat']}, kỳ vọng theo mô hình {so(s0['ky_vong'], 1)}",
           f"- Số biến cố mỗi hệ số: {so(kq['epv'], 1)}",
           "", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_dong_thuan(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả đồng thuận của `<gate>_ket_qua.md`: mô tả hai phương pháp · Bland–Altman (độ chệch, giới hạn
    đồng thuận 95% + KTC, chệch tỷ lệ, chuẩn của hiệu) · ICC(A,1) + xếp loại Koo & Li theo KTC · ngưỡng lâm sàng."""
    c, mt = kq["cot"], kq["mo_ta"]
    ci = kq["do_chech"]["ci_95"]
    gd, gt = kq["gioi_han_dong_thuan"]["duoi"], kq["gioi_han_dong_thuan"]["tren"]
    ct, ic, sw = kq["chech_ty_le"], kq["icc"], kq.get("chuan_hieu")
    dl = [f"- {kq['n']} đối tượng, mỗi đối tượng đo bằng cả hai phương pháp; hiệu = {kq['chieu_hieu']}", "",
          "| Phương pháp | Trung bình | ĐLC |", "|---|---|---|",
          f"| A — «{c['phuong_phap_a']}» | {so(mt['a']['tb'], 3)} | {so(mt['a']['dlc'], 3)} |",
          f"| B — «{c['phuong_phap_b']}» | {so(mt['b']['tb'], 3)} | {so(mt['b']['dlc'], 3)} |", "",
          "**Bland–Altman**", "", "| Đại lượng | Ước lượng | KTC 95% |", "|---|---|---|",
          f"| Độ chệch (TB hiệu) **(ước lượng chính)** | {so(kq['do_chech']['uoc'], 3)} | {so(ci[0], 3)} đến "
          f"{so(ci[1], 3)} |",
          f"| Giới hạn đồng thuận dưới (độ chệch − 1,96·ĐLC) | {so(gd['uoc'], 3)} | {so(gd['ci_95'][0], 3)} đến "
          f"{so(gd['ci_95'][1], 3)} |",
          f"| Giới hạn đồng thuận trên (độ chệch + 1,96·ĐLC) | {so(gt['uoc'], 3)} | {so(gt['ci_95'][0], 3)} đến "
          f"{so(gt['ci_95'][1], 3)} |",
          f"| Độ dốc hiệu theo trung bình (chệch tỷ lệ) | {so(ct['do_doc'], 4)} | {so(ct['ci_95'][0], 4)} đến "
          f"{so(ct['ci_95'][1], 4)} (p = {so(ct['p'], 4)}) |", "",
          f"- ĐLC của hiệu: {so(kq['dlc_hieu'], 3)}; {kq['ngoai_gioi_han']['so']}/{kq['n']} hiệu nằm ngoài giới hạn "
          f"đồng thuận",
          (f"- Phân phối chuẩn của hiệu: Shapiro–Wilk W = {so(sw['w'], 4)}, p = {so(sw['p'], 4)}" if sw else
           "- Phân phối chuẩn của hiệu: Shapiro–Wilk không áp dụng (n > 5000) — xem biểu đồ Bland–Altman"),
          (f"- ICC(A,1) đồng thuận tuyệt đối, hai chiều ngẫu nhiên, một lần đo: {so(ic['uoc'], 3)}"
           + (f" (KTC 95% {so(ic['ci_95'][0], 3)} đến {so(ic['ci_95'][1], 3)}); xếp loại Koo & Li theo KTC: "
              f"{ic['xep_loai']['duoi']} đến {ic['xep_loai']['tren']}" if ic["ci_95"] else " (KTC không xác định)"))]
    ng = kq.get("nguong_lam_sang")
    if ng:
        dl.append(f"- Ngưỡng chấp nhận lâm sàng định trước ±{so(ng['delta'], 3)}: giới hạn đồng thuận "
                  f"{'NẰM TRONG' if ng['gioi_han_trong_nguong'] else 'VƯỢT'} ngưỡng; cận ngoài KTC của giới hạn "
                  f"{'nằm trong' if ng['ktc_trong_nguong'] else 'vượt'} ngưỡng (so sánh — kết luận thay thế được "
                  "thuộc người nghiên cứu)")
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_mot_nhanh(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả thử nghiệm một nhánh của `<gate>_ket_qua.md`: số đáp ứng · tỷ lệ · so với p0 theo đúng thiết kế
    (một giai đoạn: nhị thức chính xác; hai giai đoạn Simon: thứ tự giai đoạn) · kết luận theo quy tắc đã khoá."""
    pct = lambda v: so(100 * v, 1)  # noqa: E731
    ci, cp = kq["ci_chinh"], kq["ci_95_clopper_pearson"]
    dl = [f"- {kq['n']} người được phân tích, {kq['x']} người đáp ứng («{kq['cot']['outcome']}» = 1): tỷ lệ đáp ứng "
          f"**{pct(kq['ty_le'])}%**; ngưỡng không chấp nhận p0 = {pct(kq['p0'])}%"]
    if kq["thiet_ke"] == "mot_giai_doan":
        dl += [f"- KTC chính xác Clopper–Pearson 90% (nhất quán với kiểm định một phía α = 0,05): {pct(ci[0])}% đến "
               f"{pct(ci[1])}%; KTC 95%: {pct(cp[0])}% đến {pct(cp[1])}%",
               f"- Phép thử nhị thức chính xác một phía H0: π ≤ p0 — p = {so(kq['p_mot_phia'], 4)} ⇒ "
               + ("bác bỏ H0" if kq["bac_bo_h0"] else "không bác bỏ H0")]
    else:
        tk = kq["tham_so_thiet_ke"]
        dl += ["", "| Thiết kế Simon (đã khoá) | Giai đoạn 1 | Toàn bộ |", "|---|---|---|",
               f"| Cỡ mẫu | n1 = {tk['n1']} | n = {tk['n_ke_hoach']} |",
               f"| Ngưỡng (≤ thì dừng / không bác bỏ) | r1 = {tk['r1']} | r = {tk['r']} |",
               f"| Số đáp ứng quan sát | x1 = {kq['x1']} | x = {kq['x']} |", "",
               ("- Dừng sau giai đoạn 1 vì vô ích (x1 ≤ r1) — không tuyển giai đoạn 2" if kq["dung_giai_doan_1"] else
                "- Giai đoạn 1 vượt ngưỡng (x1 > r1) ⇒ tuyển đủ giai đoạn 2"),
               f"- Kết luận theo quy tắc của thiết kế: {'BÁC BỎ H0 (x > r)' if kq['bac_bo_h0'] else 'không bác bỏ H0'}",
               f"- p theo thứ tự giai đoạn (Koyama & Chen 2008, phương trình 4) = {so(kq['p_thu_tu_giai_doan'], 4)}; "
               f"KTC 90% hai phía theo thứ tự giai đoạn: {pct(ci[0])}% đến {pct(ci[1])}%; ước lượng không chệch "
               f"trung vị {pct(kq['uoc_luong_trung_vi'])}%",
               f"- Báo kèm để so với y văn (KHÔNG dùng kết luận — bỏ qua quy tắc dừng): p quy ước một giai đoạn "
               f"{so(kq['p_quy_uoc'], 4)}; KTC Clopper–Pearson 95% {pct(cp[0])}% đến {pct(cp[1])}%"]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_ban_do(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả bản đồ chứng cứ của `<gate>_ket_qua.md`: tần suất từng nhóm + bảng chéo + ô trống."""
    dl = [f"- {kq['n_nguon']} nguồn có giá trị «{kq['bien']}» ({kq['n_thieu']} nguồn không báo), {kq['so_nhom']} nhóm",
          "", "| Nhóm | Số nguồn | % | KTC 95% Wilson |", "|---|---|---|---|"]
    dl += [f"| {x['nhan']} | {x['n']} | {so(x['pct'], 1)} | {so(100 * x['ci_95_wilson'][0], 1)}–"
           f"{so(100 * x['ci_95_wilson'][1], 1)} |" for x in kq["nhom"]]
    bc = kq.get("bang_cheo")
    if bc:
        dl += ["", f"Bảng chéo với «{bc['bien_cheo']}» ({bc['n']} nguồn có đủ hai giá trị):", "",
               "| | " + " | ".join(bc["nhan_cot"]) + " |", "|---|" + "---|" * len(bc["cot"])]
        dl += [f"| {bc['nhan_hang'][i]} | " + " | ".join(str(v) for v in hang) + " |" for i, hang in enumerate(bc["o"])]
        dl += ["", f"- Ô không có nguồn nào (khoảng trống chứng cứ): {bc['so_o_trong']}/{bc['so_o']}"
               + ("" if not bc["o_trong"] else " — " + "; ".join(f"{o['nhan_hang']} × {o['nhan_cot']}"
                                                                 for o in bc["o_trong"]))]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._", f"_{kq['ghi_chu']}._"]
    return dl


def md_gop_mang_luoi(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả gộp mạng lưới của `<gate>_ket_qua.md`: hình học mạng lưới, không đồng nhất, không nhất quán, bảng
    so với tham chiếu (ngẫu nhiên + cố định), tách nút, P-score (PRISMA-NMA S3–S5)."""
    kd, kn = kq["khong_dong_nhat"], kq["khong_nhat_quan"]
    ref = kq["tham_chieu"]
    co = {(r["can_thiep"], r["doi_chung"]): r for r in kq["co_dinh"]}
    dl = [f"- {kq['n_nghien_cuu']} nghiên cứu hai nhánh, {kq['n_can_thiep']} can thiệp, {kq['n_thiet_ke']} so sánh "
          "trực tiếp: " + "; ".join(f"{k} — {v} nghiên cứu" for k, v in kq["canh"].items()),
          f"- Không đồng nhất: Q = {so(kd['Q'], 2)}, bậc tự do {kd['df']}, p = {so(kd['p'], 4)}; τ² = "
          f"{so(kd['tau2'], 4)} (τ = {so(kd['tau'], 4)}); I² = {so(100 * kd['I2'], 1)}%",
          f"- Không nhất quán (thiết kế × điều trị): Q giữa thiết kế = {so(kn['Q_giua'], 2)}, bậc tự do "
          f"{kn['df_giua']}, p = {so(kn['p_giua'], 4)}; Q trong thiết kế = {so(kn['Q_trong'], 2)}, bậc tự do "
          f"{kn['df_trong']}",
          *(["- Cột hiệu ứng ở thang log ⇒ cột «Tỷ số» là exp(hiệu ứng ngẫu nhiên) và exp(KTC 95%) (HR/OR/RR)"]
            if kq.get("thang") == "log" else []), "",
          f"| So với {ref} | Hiệu ứng ngẫu nhiên (KTC 95%) | p | Hiệu ứng cố định (KTC 95%) | "
          + ("Tỷ số, ngẫu nhiên (KTC 95%) | " if kq.get("thang") == "log" else "") + "P-score |",
          "|---|---|---|---|" + ("---|" if kq.get("thang") == "log" else "") + "---|"]
    for r in kq["ngau_nhien"]:
        if r["doi_chung"] != ref:
            continue
        c = co[(r["can_thiep"], ref)]
        dl.append(f"| {r['can_thiep']} | {so(r['te'])} ({so(r['ci_95'][0])} đến {so(r['ci_95'][1])}) | "
                  f"{so(r['p'], 4)} | {so(c['te'])} ({so(c['ci_95'][0])} đến {so(c['ci_95'][1])}) | "
                  + (f"{so(r['exp'][0])} ({so(r['exp'][1])} đến {so(r['exp'][2])}) | " if r.get("exp") else "")
                  + f"{so(kq['p_score'][r['can_thiep']], 3)} |")
    dl.append(f"| {ref} (tham chiếu) | — | — | — | " + ("— | " if kq.get("thang") == "log" else "")
              + f"{so(kq['p_score'][ref], 3)} |")
    if kn["tach_nut"]:
        dl += ["", "| Tách nút | Trực tiếp | Gián tiếp | Hiệu (trực tiếp − gián tiếp) | p |", "|---|---|---|---|---|"]
        dl += [f"| {t['so_sanh']} ({t['n_nghien_cuu']} nghiên cứu) | {so(t['truc_tiep'])} | {so(t['gian_tiep'])} | "
               f"{so(t['hieu'])} | {so(t['p'], 4)} |" for t in kn["tach_nut"]]
    dl += ["", f"- Xếp hạng theo P-score: {' > '.join(kq['xep_hang'])} (mô tả — không thay khoảng tin cậy)", "",
           f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._", f"_{kq['ghi_chu']}._"]
    return dl


def md_mo_ta_ca(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả báo cáo ca của `<gate>_ket_qua.md`: dòng thời gian từng chỉ số + tóm tắt diễn tiến (CARE 7, 10)."""
    ngay = ", ".join(so(x, 0) for x in kq["ngay_moc"])
    tg = so(kq["thoi_gian_theo_doi"], 0)
    dl = [f"- Một người bệnh; {kq['so_moc']} mốc trên dòng thời gian (ngày {ngay}); thời gian theo dõi {tg} ngày; "
          f"{kq['so_chi_so']} chỉ số", "",
          "| Chỉ số | Đầu (ngày) | Cuối (ngày) | Thay đổi (%) | Nhỏ nhất (ngày) | Lớn nhất (ngày) |",
          "|---|---|---|---|---|---|"]
    for c in kq["chi_so"]:
        pt = f" ({so(c['thay_doi_pt'], 1)}%)" if c.get("thay_doi_pt") is not None else ""
        dl.append(f"| `{c['ten']}` | {so(c['dau'])} ({so(c['ngay_dau'], 0)}) | "
                  f"{so(c['cuoi'])} ({so(c['ngay_cuoi'], 0)}) "
                  f"| {so(c['thay_doi'])}{pt} | {so(c['nho_nhat'])} ({so(c['ngay_nho_nhat'], 0)}) | "
                  f"{so(c['lon_nhat'])} ({so(c['ngay_lon_nhat'], 0)}) |")
    for c in kq["chi_so"]:
        dl += ["", f"Dòng thời gian `{c['ten']}`: "
               + "; ".join(f"ngày {so(x['ngay'], 0)} — {so(x['gia_tri'])}" for x in c["chuoi"])]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._", f"_{kq['ghi_chu']}._"]
    return dl


def md_ca_thuan_tap(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả ca–thuần tập của `<gate>_ket_qua.md`: số người từng phần mẫu theo nhóm (Sharp 2014; STROBE 13a),
    tỷ suất theo nhóm, HR Prentice/Barlow (ước lượng chính đánh dấu), kiểm hazard tỷ lệ."""
    c, dm = kq["cot"], kq["dem"]
    nhan_hs = {"nhom": f"Nhóm «{c['nhom']}» (1 so với 0)"}
    dl = [f"- Thuần tập nguồn {kq['n_thuan_tap']} người; tiểu thuần tập ngẫu nhiên {kq['n_tieu_thuan_tap']} người "
          f"(tỷ lệ chọn α = {so(100 * kq['ty_le_chon'], 2)}%); {kq['n_ca']} ca ({kq['n_ca_trong']} trong, "
          f"{kq['n_ca_ngoai']} ngoài tiểu thuần tập); mẫu phân tích {kq['n']} người; thời gian «{c['thoi_gian']}» "
          f"{so(kq['thoi_gian_khoang'][0], 2)}–{so(kq['thoi_gian_khoang'][1], 2)}; EPV = {so(kq['epv'], 1)}", "",
          "| Nhóm | Mẫu phân tích | Tiểu thuần tập | Ca | Ca trong tiểu thuần tập | Ca ngoài tiểu thuần tập | "
          f"Tỷ suất /{so(kq['he_so_ty_suat'], 0)} người–thời gian |", "|---|---|---|---|---|---|---|"]
    for g_, nhan_g in (("0", f"{c['nhom']} = 0"), ("1", f"{c['nhom']} = 1"), ("tong", "Tổng")):
        x = dm[g_]
        dl.append(f"| {nhan_g} | {x['mau']} | {x['tieu_thuan_tap']} | {x['ca']} | {x['ca_trong']} | {x['ca_ngoai']} | "
                  f"{so(kq['ty_suat'][g_]['ty_suat'], 2)} |")
    for pp in ("prentice", "barlow"):
        chinh = pp == kq["phuong_phap_chinh"]
        dl += ["", f"**Cox có trọng số {pp.capitalize()} — {'phân tích chính' if chinh else 'độ nhạy'} (sai số chuẩn "
                   "vững theo người)**", "", "| Hệ số | HR | KTC 95% | p |", "|---|---|---|---|"]
        for k, h in kq[pp].items():
            dau = " **(ước lượng chính)**" if chinh and k == "nhom" else ""
            dl.append(f"| {nhan_hs.get(k, k)}{dau} | {so(h['hr'])} | {so(h['hr_ci_95'][0])}–{so(h['hr_ci_95'][1])} | "
                      f"{so(h['p'], 4)} |")
    tl = kq.get("ti_le") or {}
    dl += ["", f"- Hazard tỷ lệ theo nhóm: hệ số nhóm × log t = {so(tl['uoc'], 4)} (SE vững {so(tl['se'], 4)}), "
               f"p = {so(tl['p'], 4)}" if tl.get("uoc") is not None else
           f"- Hazard tỷ lệ: chưa kiểm được — {tl.get('ly_do')}"]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    dl += [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]
    return dl


def md_giai_thua(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả thử nghiệm giai thừa 2 × 2 của `<gate>_ket_qua.md` (CONSORT giai thừa 2023, PMID 38051324): số
    người và kết cục theo TỪNG NHÓM điều trị (mục 18b) và theo TỪNG SO SÁNH CHÍNH (mục 13a, 16) · hiệu số trung bình
    của từng yếu tố trong phân tích giai thừa (ước lượng chính, mục 17a) · ước lượng thô (mục 12b) · TƯƠNG TÁC A × B
    kèm KTC 95% và hiệu ứng mỗi yếu tố khi không có/khi có yếu tố kia (mục 17a; hộp 2) · phân tích nhiều nhánh so với
    chứng kép (bổ sung) · giả định mô hình tuyến tính."""
    import mo_hinh_giai_thua as MGT  # noqa: PLC0415

    c = kq["cot"]

    def _ktc(h: Dict[str, Any]) -> str:
        return f"{so(h['uoc'], 3)} (KTC 95% {so(h['ci_95'][0], 3)} đến {so(h['ci_95'][1], 3)}), p = {so(h['p'], 4)}"

    dl = [f"- {kq['n']} người phân tích được; kết cục «{c['outcome']}», yếu tố A «{c['yeu_to_a']}», yếu tố B "
          f"«{c['yeu_to_b']}»" + (f", hiệp biến {', '.join(c['hiep_bien'])}" if c["hiep_bien"] else ""), "",
          "**Theo từng nhóm điều trị (CONSORT giai thừa 2023 mục 18b)**", "",
          "| Nhóm điều trị | n | Trung bình | Độ lệch chuẩn |", "|---|---|---|---|"]
    for m, nhan in MGT.NHOM_DIEU_TRI:
        g = kq["nhom"][m]
        dl.append(f"| {nhan} | {g['n']} | {so(g['trung_binh'], 2)} | {so(g['dlc'], 2)} |")
    dl += ["", "**Theo từng so sánh chính (mục 13a, 16)**", "",
           "| So sánh chính | Nhánh | n | Trung bình | Độ lệch chuẩn |", "|---|---|---|---|---|"]
    for yt, ten in (("a", "Yếu tố A"), ("b", "Yếu tố B")):
        for nh, nhan in (("co", "được phân"), ("khong", "không được phân")):
            g = kq["so_sanh_chinh"][yt][nh]
            dl.append(f"| {ten} | {nhan} | {g['n']} | {so(g['trung_binh'], 2)} | {so(g['dlc'], 2)} |")
    dl += ["", "**Phân tích GIAI THỪA định trước — hồi quy tuyến tính, hiệu chỉnh yếu tố kia**", "",
           "| Hệ số | Ước lượng | SE | KTC 95% | p |", "|---|---|---|---|---|"]
    for k, h in kq["he_so"].items():
        nhan = {"hang_so": "Hằng số", "yeu_to_a": f"{c['yeu_to_a']} — yếu tố A **(ước lượng chính)**",
                "yeu_to_b": f"{c['yeu_to_b']} — yếu tố B **(ước lượng chính)**"}.get(k, k)
        dl.append(f"| {nhan} | {so(h['uoc'], 4)} | {so(h['se'], 4)} | {so(h['ci_95'][0], 3)} đến "
                  f"{so(h['ci_95'][1], 3)} | {so(h['p'], 4)} |")
    if kq.get("tho"):
        th = kq["tho"]["he_so"]
        dl += ["", f"- Ước lượng thô (chỉ hai yếu tố, chưa hiệu chỉnh {', '.join(c['hiep_bien'])}): yếu tố A "
               f"{_ktc(th['yeu_to_a'])}; yếu tố B {_ktc(th['yeu_to_b'])}"]
    tt = kq["tuong_tac"]
    t = tt["tang"]
    dl += ["", "**Tương tác A × B (mục 17a — báo cho kết cục chính dù không có ý nghĩa)**", "",
           f"- Ước lượng tương tác (thang cộng, hiệu số trung bình): {_ktc(tt['uoc'])}",
           f"- Hiệu ứng của A khi KHÔNG có B: {_ktc(t['a_khi_khong_b'])}; khi CÓ B: {_ktc(t['a_khi_co_b'])}",
           f"- Hiệu ứng của B khi KHÔNG có A: {_ktc(t['b_khi_khong_a'])}; khi CÓ A: {_ktc(t['b_khi_co_a'])}",
           "", "**Phân tích bổ sung — nhiều nhánh, từng nhóm so với chứng kép**", "",
           "| Nhóm | Hiệu số so với chứng kép | KTC 95% | p |", "|---|---|---|---|"]
    for k, nhan in (("chi_a", "Chỉ A"), ("chi_b", "Chỉ B"), ("ca_hai", "A + B")):
        h = kq["nhieu_nhanh"][k]
        dl.append(f"| {nhan} | {so(h['uoc'], 3)} | {so(h['ci_95'][0], 3)} đến {so(h['ci_95'][1], 3)} | "
                  f"{so(h['p'], 4)} |")
    gd = kq["gia_dinh"]
    dl += ["", f"- Độ lệch chuẩn phần dư (mô hình chính): {so(kq['sigma'], 3)}; {kq['df']} bậc tự do",
           "- Giả định: phần dư phân phối chuẩn (Shapiro–Wilk p = "
           + (so(gd["shapiro_p"], 4) if gd.get("shapiro_p") is not None else "không tính — quá 5000 người")
           + "); đồng nhất phương sai bốn nhóm (Brown–Forsythe p = "
           + (so(gd["bf_p"], 4) if gd.get("bf_p") is not None else "không tính") + ")",
           f"- Lưu ý: {kq['luu_y']}",
           "", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_di_truyen(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả nghiên cứu liên quan di truyền của `<gate>_ket_qua.md`: số người theo nhóm · bảng tần số kiểu gen
    và tần số alen thứ yếu theo nhóm (STREGA 13a, 2009) · cân bằng Hardy–Weinberg ở nhóm chứng (STREGA 9c) · hệ số
    logistic cộng tính + tỷ số chênh mỗi bản sao alen thứ yếu (ước lượng chính) · ước lượng thô (STROBE 16a) · kiểm
    định xu hướng Cochran–Armitage · mô hình trội, lặn, kiểu gen 2 bậc tự do · lưu ý nhân quả."""
    import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

    c, dem, hwe = kq["cot"], kq["dem_kieu_gen"], kq["hwe_chung"]
    dl = [f"- {kq['n']} người: {kq['n_ca']} ca, {kq['n_chung']} chứng; biến thể «{c['kieu_gen']}» mã theo số bản sao "
          "alen thứ yếu (0/1/2)", "",
          "| Kiểu gen | Ca, n (%) | Chứng, n (%) |", "|---|---|---|"]
    for k in ("0", "1", "2"):
        tl = []
        for nh in ("ca", "chung"):
            t = dem[nh]["0"] + dem[nh]["1"] + dem[nh]["2"]
            tl.append(f"{dem[nh][k]} ({so(100.0 * dem[nh][k] / t, 1)}%)" if t else f"{dem[nh][k]} (—)")
        dl.append(f"| {k} — {MLDT.NHAN_KIEU_GEN[k]} | {tl[0]} | {tl[1]} |")
    mc, mg = kq["maf"]["ca"], kq["maf"]["chung"]
    dl += [f"| **Tần số alen thứ yếu** | **{_maf_txt(mc, so)}** | **{_maf_txt(mg, so)}** |", "",
           f"- Cân bằng Hardy–Weinberg ở nhóm CHỨNG (kiểm định chính xác, Wigginton 2005): p = "
           f"{so(hwe['p_chinh_xac'], 4)}; dị hợp quan sát {hwe['di_hop_quan_sat']} so với kỳ vọng "
           f"{so(hwe['di_hop_ky_vong'], 1)}"
           + (f"; χ² hiệu chỉnh liên tục = {so(hwe['chi_binh_phuong'], 3)}, p = {so(hwe['p_chi_binh_phuong'], 4)}"
              if hwe.get("chi_binh_phuong") is not None else ""),
           "", "**Hồi quy logistic — mô hình CỘNG TÍNH định trước (mỗi bản sao alen thứ yếu)**", "",
           "| Hệ số | β | SE | OR | KTC 95% OR | p |", "|---|---|---|---|---|---|"]
    for k, h in kq["he_so"].items():
        nhan = {"hang_so": "Hằng số",
                "kieu_gen": f"{c['kieu_gen']} **(ước lượng chính)**"}.get(k, k)
        o = "—" if k == "hang_so" else so(math.exp(h["uoc"]), 3)
        ktc = ("—" if k == "hang_so" else
               f"{so(math.exp(h['ci_95'][0]), 3)} đến {so(math.exp(h['ci_95'][1]), 3)}")
        dl.append(f"| {nhan} | {so(h['uoc'], 5)} | {so(h['se'], 5)} | {o} | {ktc} | {so(h['p'], 4)} |")
    xh = kq["xu_huong"]
    dl += ["",
           # STROBE 2007 mục 16a: ước lượng thô (chỉ kiểu gen) cạnh ước lượng hiệu chỉnh
           *([f"- Ước lượng thô (chưa hiệu chỉnh): OR mỗi bản sao alen thứ yếu {so(kq['tho']['or']['uoc'], 3)} "
              f"(KTC 95% {so(kq['tho']['or']['ci_95'][0], 3)} đến {so(kq['tho']['or']['ci_95'][1], 3)}), "
              f"p = {so(kq['tho']['or']['p'], 4)}; hiệu chỉnh theo " + ", ".join(c["hiep_bien"])]
             if kq.get("tho") else []),
           (f"- Kiểm định xu hướng Cochran–Armitage (bảng 2 × 3, điểm 0/1/2): χ² = {so(xh['chi_binh_phuong'], 3)}, "
            f"1 bậc tự do, p = {so(xh['p'], 4)}" if xh.get("chi_binh_phuong") is not None
            else "- Kiểm định xu hướng Cochran–Armitage: không tính được — "
                + str(xh.get("ghi_chu") or "phương sai bằng 0")),
           "", "**Phân tích bổ sung — mô hình di truyền khác**", "",
           "| Mô hình | So sánh | OR | KTC 95% | p |", "|---|---|---|---|---|"]
    mh = kq["mo_hinh_khac"]
    for k, nhan, ss in (("troi", "Trội", "mang ≥ 1 alen thứ yếu so với không mang"),
                        ("lan", "Lặn", "đồng hợp alen thứ yếu so với còn lại")):
        if mh.get(k) is None:
            dl.append(f"| {nhan} | {ss} | — | — | không ước lượng được |")
            continue
        o = mh[k]["or"]
        dl.append(f"| {nhan} | {ss} | {so(o['uoc'], 3)} | {so(o['ci_95'][0], 3)} đến {so(o['ci_95'][1], 3)} | "
                  f"{so(o['p'], 4)} |")
    g2 = mh.get("kieu_gen_2df")
    if g2 is None:
        dl.append("| Kiểu gen (2 bậc tự do) | dị hợp và đồng hợp so với đồng hợp alen chính | — | — | không ước lượng "
                  "được |")
    else:
        for khoa, ss in (("or_di_hop", "dị hợp so với đồng hợp alen chính"),
                         ("or_dong_hop", "đồng hợp alen thứ yếu so với đồng hợp alen chính")):
            o = g2[khoa]
            dl.append(f"| Kiểu gen (2 bậc tự do) | {ss} | {so(o['uoc'], 3)} | {so(o['ci_95'][0], 3)} đến "
                      f"{so(o['ci_95'][1], 3)} | {so(o['p'], 4)} |")
        dl.append(f"| Kiểu gen (2 bậc tự do) | kiểm định tỷ số hợp lý so với mô hình không có kiểu gen | — | — | "
                  f"χ² = {so(g2['lr'], 3)}, {g2['df']} bậc tự do, p = {so(g2['p'], 4)} |")
    dl += ["", f"- Số người mỗi tham số của mô hình cộng tính: {so(kq['n'] / kq['so_tham_so'], 1)}",
           f"- Lưu ý: {kq['luu_y']}",
           "", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def _maf_txt(m: Dict[str, Any], so: Any) -> str:
    """Tần số alen thứ yếu + KTC 95% Wilson của một nhóm (ô bảng tần số); nhóm rỗng ⇒ «—»."""
    if m.get("maf") is None:
        return "—"
    return f"{so(m['maf'], 4)} (KTC 95% {so(m['ci_95'][0], 4)}–{so(m['ci_95'][1], 4)}; {m['so_alen']} alen)"


def md_sinh_thai(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả nghiên cứu sinh thái của `<gate>_ket_qua.md`: số khu vực, phơi nhiễm, SMR toàn bộ và theo tam phân
    vị phơi nhiễm (STROBE 15) · hệ số + tỷ số tỷ suất mỗi Δ (ước lượng chính đánh dấu) · quá phân tán · phân tích bổ
    sung quasi-Poisson · VIF · lưu ý ngụy biện sinh thái."""
    import math as _m  # noqa: PLC0415

    c, pm, tg, d = kq["cot"], kq["phoi_nhiem_mo_ta"], kq["tong"], kq["delta"]
    dl = [f"- {kq['n']} khu vực; số ca quan sát «{c['outcome']}» {tg['o']}, kỳ vọng «{c['ky_vong']}» "
          f"{so(tg['e'], 1)} — SMR toàn bộ {so(tg['smr'], 3)} (KTC 95% {so(tg['ci_95'][0], 3)} đến "
          f"{so(tg['ci_95'][1], 3)}); phơi nhiễm «{c['phoi_nhiem']}» trung vị {so(pm['trung_vi'], 2)} (khoảng "
          f"{so(pm['min'], 2)}–{so(pm['max'], 2)}; trung bình {so(pm['trung_binh'], 2)}, ĐLC {so(pm['dlc'], 2)})", "",
          "| Tam phân vị phơi nhiễm | Khoảng phơi nhiễm | Số khu vực | Ca quan sát | Ca kỳ vọng | SMR | KTC 95% |",
          "|---|---|---|---|---|---|---|"]
    for g, t_ in kq["tam_phan_vi"].items():
        kh = t_.get("phoi_nhiem")
        if not kh:  # tam phân vị rỗng (nhiều khu vực trùng giá trị phơi nhiễm ở điểm cắt)
            dl.append(f"| {g} | — | 0 | — | — | — | — |")
            continue
        dl.append(f"| {g} | {so(kh[0], 2)}–{so(kh[1], 2)} | {t_['n']} | {t_['o']} | {so(t_['e'], 1)} | "
                  f"{so(t_['smr'], 3)} | {so(t_['ci_95'][0], 3)} đến {so(t_['ci_95'][1], 3)} |")
    dl += ["", f"**Hồi quy nhị thức âm (NB2, liên kết log, offset log số ca kỳ vọng) — tỷ số tỷ suất mỗi {d:g} đơn vị "
               "phơi nhiễm**", "",
           f"| Hệ số | β | SE | RR mỗi {d:g} đơn vị | KTC 95% RR | p |", "|---|---|---|---|---|---|"]
    for k, h in kq["he_so"].items():
        nhan = {"hang_so": "Hằng số", "phoi_nhiem": f"{c['phoi_nhiem']} **(ước lượng chính)**"}.get(k, k)
        rr = "—" if k == "hang_so" else so(_m.exp(d * h["uoc"]), 3)
        ktc = ("—" if k == "hang_so" else
               f"{so(_m.exp(d * h['ci_95'][0]), 3)} đến {so(_m.exp(d * h['ci_95'][1]), 3)}")
        dl.append(f"| {nhan} | {so(h['uoc'], 5)} | {so(h['se'], 5)} | {rr} | {ktc} | {so(h['p'], 4)} |")
    qp, qr = kq["qua_phan_tan"], kq["quasi_poisson"]["rr"]
    dl += ["", f"- Tham số quá phân tán: θ = {so(kq['theta']['uoc'], 3)}, α = 1/θ = {so(kq['alpha'], 4)}; kiểm định tỷ "
               f"số hợp lý nhị thức âm so với Poisson LR = {so(qp['lr'], 2)}, p = {so(qp['p'], 4)} (α = 0 trên biên, "
               "½χ²₁)",
           f"- Phân tích bổ sung quasi-Poisson (φ Pearson = {so(kq['quasi_poisson']['phi'], 3)}): RR mỗi {d:g} đơn vị "
           f"{so(qr['uoc'], 3)} (KTC 95% {so(qr['ci_95'][0], 3)} đến {so(qr['ci_95'][1], 3)}), p = {so(qr['p'], 4)}",
           # STROBE 2007 mục 16a: ước lượng thô (chỉ phơi nhiễm, cùng offset) cạnh ước lượng hiệu chỉnh
           *([f"- Ước lượng thô (chưa hiệu chỉnh hiệp biến khu vực, tuổi–giới vẫn chuẩn hoá qua số ca kỳ vọng): RR mỗi "
              f"{d:g} đơn vị {so(kq['tho']['rr']['uoc'], 3)} (KTC 95% {so(kq['tho']['rr']['ci_95'][0], 3)} đến "
              f"{so(kq['tho']['rr']['ci_95'][1], 3)}), p = {so(kq['tho']['rr']['p'], 4)}; hiệu chỉnh theo "
              + ", ".join(c["covariates"])] if kq.get("tho") else []),
           "- Hệ số phóng đại phương sai (VIF): " + "; ".join(f"{k} {so(v, 2)}" for k, v in kq["vif"].items()),
           f"- Số khu vực mỗi tham số: {so(kq['don_vi_moi_tham_so'], 1)}",
           f"- Lưu ý: {kq['luu_y']}",
           "", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def md_sccs(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả chuỗi ca tự đối chứng của `<gate>_ket_qua.md`: số ca, cửa sổ, biến cố và người–ngày theo khoảng
    (STROBE 13a), IRR theo tham số (ước lượng chính đánh dấu), kiểm phơi nhiễm phụ thuộc biến cố."""
    import mo_hinh_sccs as MSC  # noqa: PLC0415

    c, cs, dm = kq["cot"], kq["cua_so"], kq["dem"]
    dl = [f"- Chuỗi ca: {kq['n']} ca ({kq['n_thong_tin']} ca mang thông tin — có cả cửa sổ nguy cơ lẫn thời gian đối "
          f"chứng; {kq['n_khong_phoi_nhiem']} ca không phơi nhiễm trong giai đoạn quan sát); giai đoạn quan sát "
          f"«{c['quan_sat']}» {so(kq['quan_sat_khoang'][0], 0)}–{so(kq['quan_sat_khoang'][1], 0)} ngày (trung vị "
          f"{so(kq['quan_sat_trung_vi'], 0)}); cửa sổ nguy cơ ngày {cs['dau']}–{cs['cuoi']} sau ngày bắt đầu phơi "
          f"nhiễm «{c['phoi_nhiem']}» ({cs['do_dai']} ngày)"
          + (f"; cửa sổ trước phơi nhiễm {cs['truoc']} ngày" if cs["truoc"] else ""), "",
          "| Khoảng | Số biến cố | Người–ngày | Tỷ suất /1000 người–ngày |", "|---|---|---|---|"]
    for nm in (*MSC.KHOANG, "tong"):
        if nm not in dm:
            continue
        x = dm[nm]
        ts_ = 1000 * x["bien_co"] / x["nguoi_ngay"] if x["nguoi_ngay"] else None
        dl.append(f"| {MSC.NHAN_KHOANG.get(nm, 'Tổng').capitalize()} | {x['bien_co']} | {so(x['nguoi_ngay'], 0)} | "
                  f"{so(ts_, 3)} |")
    dl += ["", "**Poisson có điều kiện theo người — tỷ số tỷ suất (IRR) so với thời gian đối chứng**", "",
           "| Khoảng | IRR | KTC 95% | p |", "|---|---|---|---|"]
    for nm, h in kq["bang"].items():
        dau = " **(ước lượng chính)**" if nm == kq["uoc_luong_chinh"] else ""
        dl.append(f"| {MSC.NHAN_KHOANG[nm].capitalize()}{dau} | {so(h['irr'])} | {so(h['irr_ci_95'][0])}–"
                  f"{so(h['irr_ci_95'][1])} | {so(h['p'], 4)} |")
    kt = kq.get("kiem_truoc") or {}
    dl += ["", f"- Kiểm phơi nhiễm phụ thuộc biến cố (cửa sổ {kt.get('do_dai')} ngày ngay trước phơi nhiễm, "
               f"{'mô hình chính' if kt.get('mo_hinh') == 'chinh' else 'mô hình phụ'}): IRR = {so(kt['irr'])} (KTC "
               f"95% {so(kt['irr_ci_95'][0])}–{so(kt['irr_ci_95'][1])}), p = {so(kt['p'], 4)}"
           if kt.get("irr") is not None else f"- Kiểm phơi nhiễm phụ thuộc biến cố: chưa kiểm được — {kt.get('ly_do')}"]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    dl += [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]
    return dl


def md_delphi(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả đồng thuận Delphi của `<gate>_ket_qua.md`: phản hồi từng vòng (ACCORD R3) + bảng từng mục ở vòng
    cuối (R4) + diễn tiến phần trăm chấm 7–9 qua các vòng."""
    import mo_hinh_delphi as MDP  # noqa: PLC0415

    ng = so(100 * kq["nguong"], 0)
    dl = [f"- {kq['n_thanh_vien']} thành viên hội đồng phản hồi ít nhất một vòng"
          + (f" trên {kq['n_moi']} người được mời" if kq.get("n_moi") else "")
          + f"; {kq['so_vong']} vòng; {kq['so_muc']} mục; đồng thuận định trước ≥ {ng}% chấm 7–9 (đưa vào) hoặc ≥ "
          f"{ng}% chấm 1–3 (loại)",
          "- Phản hồi từng vòng: " + "; ".join(
              f"vòng {v['vong']} — {v['n_phan_hoi']} người"
              + (f" ({so(100 * v['ty_le_phan_hoi'], 1)}% số mời)" if v.get("ty_le_phan_hoi") is not None else "")
              + (f", giữ lại {v['giu_lai']} người của vòng trước" if v.get("giu_lai") is not None else "")
              for v in kq["vong"]),
          f"- Vòng cuối: {kq['so_dua_vao']} mục đưa vào, {kq['so_loai']} mục loại, {kq['so_chua_dong_thuan']} mục "
          f"chưa đồng thuận; {kq['so_doi_trang_thai_cuoi']} mục đổi phân loại giữa hai vòng cuối", "",
          "| Mục | n | Trung vị [TPV 1–3] | % chấm 7–9 | % chấm 1–3 | Phân loại | Ổn định từ vòng |",
          "|---|---|---|---|---|---|---|"]
    for m in kq["muc"]:
        c = m["vong"][-1]
        dl.append(f"| {m['muc']} (`{m['ten']}`) | {c['n']} | {so(c['trung_vi'], 1)} "
                  f"[{so(c['q1'], 1)}–{so(c['q3'], 1)}] | {so(100 * c['p_dong_y'], 1)} | {so(100 * c['p_loai'], 1)} | "
                  f"{MDP.NHAN_TRANG_THAI[m['trang_thai_cuoi']]} | {m['vong_on_dinh']} |")
    dl += ["", "Phần trăm chấm 7–9 qua các vòng: " + "; ".join(
        f"mục {m['muc']} — " + " → ".join(so(100 * x["p_dong_y"], 1) for x in m["vong"]) for m in kq["muc"])]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._", f"_{kq['ghi_chu']}._"]
    return dl


def md_n_cua_1(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả loạt N-of-1 của `<gate>_ket_qua.md`: gộp + thành phần phương sai + bảng TỪNG người (CENT 17a)."""
    g, ps, pl = kq["gop"], kq["phuong_sai"], kq["phan_loai"]
    dl = [f"- {kq['n_nguoi']} người có ít nhất một chu kỳ ({kq['n_khong_co_chu_ky']} người không có chu kỳ nào); "
          f"{kq['so_chu_ky_khai']} chu kỳ khai; số chu kỳ hoàn thành: "
          + ", ".join(f"{k} chu kỳ — {v} người" for k, v in kq["phan_bo_so_chu_ky"].items()),
          f"- Gộp (t một mẫu trên trung bình từng người): hiệu B − A = {so(g['tb'])} (KTC 95% {so(g['ci_95'][0])} đến "
          f"{so(g['ci_95'][1])}); t = {so(g['t'], 2)}, bậc tự do {g['df']}, p = {so(g['p'], 4)}; độ lệch chuẩn giữa "
          f"người {so(g['sd_giua'])}",
          f"- Thành phần phương sai: σ trong người {so(ps['sigma'])}, ψ (tương tác điều trị × người) {so(ps['psi'])}",
          f"- Từng người theo KTC 95%: dưới 0 — {pl['duoi_0']}; trên 0 — {pl['tren_0']}; chứa 0 — {pl['chua_0']}; "
          f"một chu kỳ (không có KTC) — {pl['mot_chu_ky']}", "",
          "| Người | Số chu kỳ | Hiệu B − A trung bình | KTC 95% |", "|---|---|---|---|"]
    dl += [f"| {x['nguoi']} | {x['k']} | {so(x['tb'])} | "
           + (f"{so(x['ci_95'][0])} đến {so(x['ci_95'][1])} |" if x["ci_95"] else "— |") for x in kq["tung_nguoi"]]
    dl += ["", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._", f"_{kq['ghi_chu']}._"]
    return dl


def md_mr(kq: Dict[str, Any], so: Any) -> List[str]:
    """Phần kết quả ngẫu nhiên Mendel hai mẫu của `<gate>_ket_qua.md`: IVW (chính) · MR-Egger · trung vị có trọng số ·
    đánh giá giả định (F, Q, hệ số chặn, I²GX)."""
    i, e, w, f = kq["ivw"], kq["egger"], kq["trung_vi"], kq["f"]

    def kt(x: Dict[str, Any], k: str = "ci_95") -> str:
        return f"{so(x[k][0])} đến {so(x[k][1])}"

    dl = [f"- {kq['n_snp']} biến thể di truyền (SNP) làm công cụ; F từng SNP trung bình {so(f['tb'], 1)} (thấp nhất "
          f"{so(f['min'], 1)}; {'không SNP nào' if f['so_duoi_10'] == 0 else str(f['so_duoi_10']) + ' SNP'} có F < 10)"
          + (f"; R² công cụ ≈ {so(100 * kq['r2_cong_cu'], 2)}% phương sai phơi nhiễm" if "r2_cong_cu" in kq else ""),
          "", "| Phương pháp | Ước lượng nhân quả | KTC 95% | p |", "|---|---|---|---|",
          f"| IVW (tác động ngẫu nhiên nhân tính) — chính | {so(i['beta'])} | {kt(i)} | {so(i['p'], 4)} |",
          f"| MR-Egger (độ dốc) | {so(e['beta'])} | {kt(e)} | {so(e['p'], 4)} |",
          f"| Trung vị có trọng số | {so(w['beta'])} | {kt(w)} | {so(w['p'], 4)} |", "",
          f"- Không đồng nhất giữa các SNP: Q Cochran = {so(i['q'], 2)} (df {i['df']}, p = {so(i['p_q'], 4)}), I² = "
          f"{so(i['i2_pct'], 1)}%; Q′ Rücker = {so(e['q_rucker'], 2)} (df {e['df']}, p = {so(e['p_q_rucker'], 4)})",
          f"- Hệ số chặn MR-Egger (đa hiệu có hướng) = {so(e['chan'], 4)} (KTC 95% {kt(e, 'ci_95_chan')}; p = "
          f"{so(e['p_chan'], 4)}); I²GX = {so(e['i2_gx'], 3)}",
          f"- Sai số chuẩn trung vị có trọng số: bootstrap tham số {w['so_lan_bootstrap']} lần, hạt giống "
          f"{w['hat_giong']} (sai số Monte Carlo — kiểm chéo chỉ so ước lượng điểm)",
          "", f"_Phương pháp: {kq['phuong_phap']} — {'; '.join(kq['nguon'])}._"]
    return dl + [f"- Cảnh báo: {c_}" for c_ in kq.get("canh_bao") or []]


def ma_thoat_kiem_cheo(kc: Optional[Dict[str, Any]]) -> int:
    """Mã thoát của một lượt theo kết quả kiểm chéo: LECH/LOI ⇒ 1; KHOP, KHONG_DO_DUOC hoặc không kiểm ⇒ 0.

    23/11/2026: «không đo được» (máy không có R/SPSS — CI) KHÔNG phải lỗi phân tích. Trước đây mã 1 ⇒ chay_sap_g6
    xếp cả phân tích là LỖI ⇒ G7 bỏ kết quả (CI: CHEERS 2022 mục 22 thiếu ở rct_kinh_te; chẩn đoán/dự báo/gộp có
    phân tích chính LỖI mà vẫn xanh). Cùng quy ước kiểm chéo tư vấn của run_stats_analysis; trạng thái kiểm chéo
    vẫn ghi ở `<gate>_kiem_cheo.json` và chỉ mục chay_sap_g6 (không bao giờ đọc thành «khớp»)."""
    return 1 if (kc is not None and kc.get("trang_thai") in ("LECH", "LOI")) else 0


def hiep_bien_hang_sau_loc(hang: Sequence[Dict[str, Any]], ts: Dict[str, Any]) -> List[str]:
    """Hiệp biến HẰNG trong quần thể đã lọc của một phân tích nhóm con (06/12/2026, trọn vòng rct_nhi_thuc_am): nhóm con
    lọc theo chính một hiệp biến («gioi == 1») làm biến đó một mức ⇒ ma trận thiết kế suy biến, nhị thức âm DỪNG cả hai
    nhóm con. Cùng thông lệ của run_stats_analysis (16/11/2026): loại khỏi mô hình CỦA nhóm con đó và ghi lại — tóm tắt
    lưu danh sách, kiểm chéo R/SPSS nhận đúng tập hiệp biến còn lại. Không lọc ⇒ [] (hiệp biến hằng trên toàn bộ dữ liệu
    vẫn DỪNG như cũ — đó là lỗi đặc tả, không phải hệ quả của nhóm con)."""
    if not str(ts.get("loc") or "").strip():
        return []
    return [c for c in (ts.get("covariates") or [])
            if len({r.get(c) for r in hang if r.get(c) not in (None, "")}) <= 1]


def cot_can(loai: str, ts: Dict[str, Any]) -> List[str]:
    """Các cột dữ liệu một phân tích đặc thù đọc (tên GỐC, chưa mở biến giả) — quần thể phân tích là người đủ các cột
    này. `chay` và hình G6 dùng cùng hàm nên cùng tập người, cùng tập mức của biến phân loại."""
    return ([ts[k] for k in LOAI[loai] if k not in ("nguong", "covariates", "nguong_wtp")
             and k not in THAM_SO_KHONG_PHAI_COT]
            + list(ts.get("covariates") or []) + [str(x) for x in ts.get("cot_tong_quan") or []]
            + [str(x) for x in ts.get("cot_chu_ky") or []]
            + [str(x) for x in [*(ts.get("cot_moc") or []), *(ts.get("cot_phu") or [])]]
            + [str(x) for x in ts.get("cot_muc") or []]
            + [ts[k] for k in LOAI_TUY_CHON.get(loai, ()) if ts.get(k) and k not in THAM_SO_KHONG_PHAI_COT])


def mo_hiep_bien(hang: List[Dict[str, Any]], ts: Dict[str, Any]) -> tuple[List[Dict[str, Any]], Dict[str, Any],
                                                                          Dict[str, Any], Dict[str, Any], List[str]]:
    """Hiệp biến đưa vào mô hình (23/12/2026): bỏ biến hằng sau lọc, mở mỗi cột khai `hiep_bien_phan_loai` thành biến
    giả `<cột>_<mã>` (tham chiếu là mã nhỏ nhất có trong dữ liệu phân tích — cùng hàm với phân tích chuẩn). Trả (dữ liệu
    có thêm biến giả, tham số cho mô hình và kiểm chéo R/SPSS, tham số tên gốc để ghi đặc tả, {cột: {tham_chieu, muc,
    ten}}, biến hằng đã bỏ)."""
    cov, pl = list(ts.get("covariates") or []), [str(c) for c in ts.get("hiep_bien_phan_loai") or []]
    ngoai = [c for c in pl if c not in cov]
    if ngoai:
        raise TuChoi(f"hiep_bien_phan_loai phải nằm trong covariates: {', '.join(ngoai)}")
    bo = hiep_bien_hang_sau_loc(hang, ts)
    goc = {k: v for k, v in ts.items() if k != "hiep_bien_phan_loai"}
    if bo:
        goc["covariates"] = [c for c in cov if c not in bo]
    pl = [c for c in dict.fromkeys(pl) if c not in bo]
    if not pl:
        return hang, goc, goc, {}, bo
    import pandas as pd  # noqa: PLC0415
    import run_stats_analysis as RSA  # noqa: PLC0415

    try:
        df, bang = RSA.mo_rong_bien_gia(pd.DataFrame(hang), pl)
    except RSA.LoiBienPhanLoai as e:
        raise TuChoi(f"hiệp biến phân loại — {e}") from e
    ten = [t for v in bang.values() for t in v["ten"]]
    them = df[ten].to_dict("records")
    return ([{**r, **t} for r, t in zip(hang, them)],
            {**goc, "covariates": RSA.mo_rong_hiep_bien(goc["covariates"], bang)}, goc, bang, bo)


def hiep_bien_nhieu_muc_chua_khai(study: str, hang: Sequence[Dict[str, Any]],
                                  ts: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Hiệp biến mà từ điển G5 cho chọn MỘT trong ≥ 3 đáp án, dữ liệu có ≥ 3 mức, đặc tả không khai phân loại ⇒ mô hình
    tính mã như số đo. Đúng khi SAP định trước dùng thang thứ bậc làm điểm số, sai với biến danh mục — máy không biết
    SAP định cách nào nên nêu ra ở kết quả, không im lặng và không tự đổi mô hình."""
    lua, pl = _nhan_lua_chon(study), set(map(str, ts.get("hiep_bien_phan_loai") or []))
    ra = []
    for c in map(str, ts.get("covariates") or []):
        muc = {r.get(c) for r in hang if r.get(c) not in (None, "")}
        if c in lua and c not in pl and len(muc) >= 3:
            ra.append({"bien": c, "so_muc": len(muc)})
    return ra


def n_thuan_tap_nhom_con(ts: Dict[str, Any], hang_loc: Sequence[Dict[str, Any]],
                         hang_chung: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Ca–thuần tập, phân tích NHÓM CON (`loc`, 17/12/2026 — loại 8/23): tiểu thuần tập là mẫu ngẫu nhiên đơn của TOÀN
    thuần tập nguồn nên tỷ lệ chọn trong mọi nhóm con bằng tỷ lệ chọn chung α = s/N (Barlow 1999, PMID 10580779). Bộ
    máy tính α = (số người tiểu thuần tập trong dữ liệu phân tích)/N ⇒ giữ N chung cho dữ liệu đã lọc làm α nhỏ đi đúng
    tỷ lệ nhóm con (trọng số Barlow và tỷ suất sai). Trả `ts` với N của nhóm con ước bằng N·s_con/s (≥ s_con) — cùng α
    với phân tích chung; ghi N gốc ở `n_thuan_tap_chung`. Không có người tiểu thuần tập ⇒ giữ nguyên (bộ máy dừng)."""
    cot = ts["tieu_thuan_tap"]

    def _dem(hang: Sequence[Dict[str, Any]]) -> int:
        n = 0
        for r in hang:
            try:
                n += float(r.get(cot)) == 1.0
            except (TypeError, ValueError):
                continue
        return n

    s_chung, s_con = _dem(hang_chung), _dem(hang_loc)
    if not s_chung or not s_con:
        return ts
    n_chung = int(ts["n_thuan_tap"])
    n_con = max(s_con, round(n_chung * s_con / s_chung))
    print(f"ℹ️  Ca–thuần tập, nhóm con «{ts['loc']}»: N nhóm con ước {n_con} = {n_chung}·{s_con}/{s_chung} (giữ tỷ lệ "
          "chọn tiểu thuần tập chung)")
    return {**ts, "n_thuan_tap": n_con, "n_thuan_tap_chung": n_chung}


def chay(study: str, gate: str, loai: str, ts: Dict[str, Any], kiem_cheo_bat: bool) -> int:
    if loai not in LOAI:
        raise TuChoi(f"--loai phải thuộc {sorted(LOAI)}")
    if loai == "kinh_te" and sap_bia_thuan(thu_muc_de_tai(study), study):
        raise TuChoi(BIA_TU_CHOI)
    thieu = [k for k in LOAI[loai] if ts.get(k) in (None, "", [])]
    if thieu:
        raise TuChoi(f"thiếu tham số: {', '.join(thieu)}")
    if ts.get("mo_hinh") not in (None, *MO_HINH_GOP):
        raise TuChoi(f"mo_hinh phải thuộc {list(MO_HINH_GOP)}")
    if ts.get("cach_gop") not in (None, *CACH_GOP):
        raise TuChoi(f"cach_gop phải thuộc {list(CACH_GOP)}")
    _g4_da_khoa(study)
    can = cot_can(loai, ts)
    tk_rong = None
    thieu_theo_bien: Optional[Dict[str, int]] = None  # dạng rộng đo lặp đếm theo người/lần đo — không có số theo cột
    if loai == "delphi":  # 16/12/2026: KHÔNG loại listwise — ô trống là không phản hồi vòng đó, vẫn là thành viên
        hang, csv_khoa, bo, thieu_theo_bien = doc_du_lieu_delphi(study, ts)
        print(f"✓ Đọc dữ liệu khoá {csv_khoa.name}: {len(hang)} thành viên có ít nhất một điểm chấm (bỏ {bo} dòng "
              "không có điểm nào)")
    elif loai == "do_lap" and dang_rong_do_lap(ts):  # 06/12/2026: dạng rộng ⇒ bảng dài, giữ mọi lần đo sẵn có
        hang, csv_khoa, bo, tk_rong = doc_du_lieu_do_lap_rong(study, ts)
        print(f"✓ Đọc dữ liệu khoá {csv_khoa.name} (dạng rộng): {len(hang)} lần đo của "
              f"{tk_rong['n_nguoi_rong'] - bo} người (loại {bo} người không có mã/nhóm hoặc không có lần đo nào)")
    else:
        hang, csv_khoa, bo, thieu_theo_bien = doc_du_lieu_dem_thieu(study, can, ts.get("loc"),
                                                                    ts.get("hieu_nang_theo") or ())
        print(f"✓ Đọc dữ liệu khoá {csv_khoa.name}: {len(hang)} ca dùng được (loại {bo} ca thiếu dữ liệu)")
    nhu_so = hiep_bien_nhieu_muc_chua_khai(study, hang, ts)
    hang_mh, ts_mh, ts, bien_gia, hang_sau_loc = mo_hiep_bien(hang, ts)
    nhu_so = [x for x in nhu_so if x["bien"] not in hang_sau_loc]
    if bien_gia:
        print("✓ Hiệp biến phân loại (biến giả, tham chiếu = mã nhỏ nhất): " + "; ".join(
            f"{c} → {', '.join(v['ten'])} (tham chiếu {v['tham_chieu']})" for c, v in bien_gia.items()))
    if nhu_so:
        print("⚠️  Mã nhiều mức đang tính như số đo: " + ", ".join(f"{x['bien']} ({x['so_muc']} mức)" for x in nhu_so)
              + " — biến danh mục thì khai ở `hiep_bien_phan_loai`; thang thứ bậc dùng làm điểm số thì SAP phải ghi rõ")
    if hang_sau_loc:
        print(f"ℹ️  Hiệp biến hằng định sau lọc «{ts['loc']}» — loại khỏi mô hình nhóm con: {', '.join(hang_sau_loc)}")
    if loai == "ca_thuan_tap" and str(ts.get("loc") or "").strip():
        ts = n_thuan_tap_nhom_con(ts, hang, doc_du_lieu_dem_thieu(study, can, None)[0])
        ts_mh = {**ts, "covariates": ts_mh["covariates"]}
    nhan_nhom = _nhan_lua_chon(study, toi_thieu=2).get(str(ts["phan_nhom"])) if ts.get("phan_nhom") else None
    if loai == "ban_do":  # 11/12/2026: nhãn của biến lập bản đồ và biến bảng chéo (chỉ để trình bày)
        nhan_nhom = _nhan_lua_chon(study, toi_thieu=2)
    kq = tinh(loai, hang_mh, ts_mh, nhan_nhom)
    if loai == "do_lap":  # mô tả theo thời điểm × nhóm (bảng/hình quỹ đạo) + thống kê dạng rộng
        kq["mo_ta_theo_moc"] = mo_ta_theo_moc(hang, ts["outcome"], ts["thoi_diem"], ts.get("nhom") or None)
        if tk_rong is not None:
            kq["dang_rong"] = {"cot_lan_do": list(ts["cot_lan_do"]), "moc_lan_do": list(ts["moc_lan_do"]), **tk_rong}
    d = thu_muc_de_tai(study)
    py = cac_so_doi_chieu(loai, kq)
    boot = kq.get("bootstrap") if loai == "du_bao" else None
    kc = kiem_cheo(loai, ts_mh, hang_mh, d, gate, py, boot) if kiem_cheo_bat else None
    if bien_gia:  # G7 và cổng so `cot` với đặc tả SAP ⇒ ghi tên GỐC; tên biến giả vào khoá riêng
        kq["hiep_bien_phan_loai"] = bien_gia
        cot_kq = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
        for k in ("hiep_bien", "covariates"):
            if k in cot_kq:
                cot_kq["hiep_bien_mo_hinh"], cot_kq[k] = cot_kq[k], list(ts["covariates"])
    if nhu_so:
        kq["hiep_bien_nhieu_muc_tinh_nhu_so"] = nhu_so
    if boot is not None:  # chỉ số hiệu chỉnh lạc quan của R (chạy thật) vào tóm tắt, cạnh số của Python
        boot["r"] = ((kc or {}).get("phan_mem", {}).get("r", {}).get("bootstrap") or {}).get("r") if kc else None
        boot["kiem_cheo_r"] = ((kc or {}).get("phan_mem", {}).get("r", {}).get("bootstrap") or {}).get("trang_thai") \
            if kc else "CHUA_CHAY"
    import cau_noi_spss as S  # noqa: PLC0415

    man = S.tim_du_lieu_khoa(study)[1] or {}  # cùng hàm kiểm khoá đã dùng khi đọc dữ liệu ở trên
    luc = datetime.now().isoformat(timespec="seconds")
    # 06/12/2026 (trọn vòng rct_do_lap): đo lặp — đơn vị phân tích là NGƯỜI, mỗi dòng của bảng dài là MỘT LẦN ĐO.
    # `n_total` là «N phân tích» mà G7 (Phân tích (G6): N = …, Bảng 1), cổng G7-AUTO-03, sơ đồ luồng (hộp «Đưa vào
    # phân tích») và chỉ mục chay_sap_g6 đọc ⇒ ghi số người; số lần đo ghi riêng ở `n_quan_sat` (lượt trước in
    # «1373 người được đưa vào phân tích» trong khi chỉ 370 người, 1373 lần đo).
    n_phan_tich = int(kq["n_nguoi"]) if loai == "do_lap" else len(hang)
    tom = {"gate": gate, "study": study, "loai_dac_thu": loai, "n_total": n_phan_tich, "n_loai_thieu": bo,
           **({"thieu_theo_bien": thieu_theo_bien} if thieu_theo_bien is not None else {}),
           **({"n_quan_sat": len(hang)} if loai == "do_lap" else {}),
           "dac_thu": kq,
           "dac_ta_phan_tich": {"loai_dac_thu": loai, **ts, **({"hiep_bien_phan_loai": bien_gia} if bien_gia else {})},
           **({"hiep_bien_hang_sau_loc": hang_sau_loc} if hang_sau_loc else {}),
           "du_lieu_khoa": csv_khoa.name, "chay_luc": luc,
           # 17/11/2026: cùng khoá nguồn gốc với tóm tắt run_stats_analysis — G7 (doc_tom_tat_g6_hop_le) chỉ dựng Kết
           # quả từ tóm tắt chứng minh được sinh từ ĐÚNG bản khoá (sha256 trùng manifest); thiếu khoá này G7 fail-closed
           # và bản thảo 4 thiết kế đặc thù luôn là khung trống.
           "generated": luc,
           "data_lock": {"locked_dataset_path": man.get("locked_dataset_path"), "sha256": man.get("sha256"),
                         # 05/12/2026 (G6-AUTO-14): sha256 ĐO LẠI trên chính tệp khoá vừa đọc (tệp không còn ⇒ None;
                         # cổng G6 coi THIẾU ⇒ chặn — không bao giờ chép sha256 của manifest thay cho phép đo)
                         "sha256_do_luc_chay": S.sha256_tep(csv_khoa) if Path(csv_khoa).is_file() else None,
                         "lock_date": man.get("lock_date"), "approved_by": man.get("approved_by"),
                         "sap_version": man.get("sap_version")},
           "disclaimer": CAN_KIEM}
    t1 = bang1_dac_thu(study, loai, ts)
    if t1 is not None:
        import run_stats_analysis as RSA  # noqa: PLC0415

        loi_t1 = t1.get("error")
        tom["table1"] = {"error": loi_t1} if loi_t1 else RSA.bang1_cho_tom_tat(t1)
        _ghi_nguyen_tu(d / f"{gate}_table1_descriptive.txt",
                       f"BẢNG 1 — ĐẶC ĐIỂM MẪU\nLỖI: {loi_t1}\n" if loi_t1 else RSA.format_table1_text(t1) + "\n")
    if loai == "gop":  # PRISMA 2020 mục 17 — đặc điểm TỪNG nghiên cứu (G7 dùng bảng này làm Bảng 1 của tổng quan)
        tom["bang_dac_diem_nghien_cuu"] = bang_dac_diem_nghien_cuu(
            study, ts, [t["nghien_cuu"] for t in kq["tung_nghien_cuu"]])
    if loai == "gop_mang_luoi":  # PRISMA-NMA mục 18 — đặc điểm TỪNG thử nghiệm của mạng lưới
        tom["bang_dac_diem_nghien_cuu"] = bang_dac_diem_nghien_cuu(
            study, ts, [str(r[ts["nhan_nghien_cuu"]]) for r in hang])
    if loai == "ban_do" and ts.get("nhan_nguon"):  # PRISMA-ScR mục 20 — dữ liệu TỪNG nguồn đã lập bản đồ
        tom["bang_dac_diem_nghien_cuu"] = bang_dac_diem_nghien_cuu(
            study, {**ts, "nhan_nghien_cuu": ts["nhan_nguon"]}, [str(r[ts["nhan_nguon"]]) for r in hang])
    _ghi_nguyen_tu(d / f"{gate}_analysis_summary.json", json.dumps(tom, ensure_ascii=False, indent=1))
    _ghi_nguyen_tu(d / f"{gate}_ket_qua.md", md_ket_qua(study, gate, loai, kq, kc))
    if kc is not None:
        _ghi_nguyen_tu(d / f"{gate}_kiem_cheo.json", json.dumps(kc, ensure_ascii=False, indent=1))
        print(f"✓ Kiểm chéo SPSS/R: {kc['trang_thai']} — "
              + "; ".join(f"{k} {v['trang_thai']}" for k, v in kc["phan_mem"].items()))
    print(f"✓ {d / f'{gate}_ket_qua.md'}\n{CAN_KIEM}")
    return ma_thoat_kiem_cheo(kc)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Phân tích chính + kiểm chéo SPSS/R: chẩn đoán · dự báo · gộp · định tính "
                                             "· kinh tế · chuỗi thời gian ngắt quãng · trước–sau ghép cặp · đo lặp "
                                             "· nguy cơ cạnh tranh · điểm xu hướng (IPTW) · kết cục đếm (nhị "
                                             "thức âm) · đồng thuận hai phương pháp đo · thử nghiệm một nhánh "
                                             "(Simon) · ca–thuần tập (Cox có trọng số) · chuỗi ca tự đối "
                                             "chứng (Poisson có điều kiện) · nghiên cứu sinh thái (nhị thức âm "
                                             "theo khu vực) · liên quan di truyền (logistic cộng tính theo "
                                             "kiểu gen) · thử nghiệm giai thừa 2 × 2 (hồi quy tuyến tính)")
    ap.add_argument("--study", required=True)
    ap.add_argument("--gate", default="G6")
    ap.add_argument("--data", default=None, help="(bỏ qua — luôn dùng dữ liệu ĐÃ KHOÁ của đề tài)")
    ap.add_argument("--loai", required=True, choices=sorted(LOAI))
    for k in ("tham_chieu", "chi_so", "outcome", "nhan_nghien_cuu", "su_kien_can_thiep", "n_can_thiep",
              "su_kien_chung", "n_chung", "chu_de", "nhom", "chi_phi", "hieu_qua", "thoi_diem", "sau_can_thiep",
              "truoc", "sau", "ma_nguoi", "thoi_gian", "su_kien", "phuong_phap_a", "phuong_phap_b", "bien_co",
              "tieu_thuan_tap", "quan_sat", "phoi_nhiem", "ky_vong", "kieu_gen", "yeu_to_a", "yeu_to_b"):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, default=None)
    ap.add_argument("--n-thuan-tap", dest="n_thuan_tap", type=int, default=None,
                    help="ca_thuan_tap: số người của thuần tập nguồn (mẫu số tỷ lệ chọn tiểu thuần tập)")
    ap.add_argument("--phuong-phap-chinh", dest="phuong_phap_chinh", default=None, choices=("prentice", "barlow"),
                    help="ca_thuan_tap: cách đặt trọng số của phân tích chính (SAP §4; vắng ⇒ prentice)")
    for k, mo_ta in (("cua_so_dau", "ngày đầu của cửa sổ nguy cơ tính từ ngày bắt đầu phơi nhiễm (0 = ngày đó)"),
                     ("cua_so_cuoi", "ngày cuối của cửa sổ nguy cơ (≥ ngày đầu)"),
                     ("cua_so_truoc", "số ngày của cửa sổ ngay trước phơi nhiễm ước lượng riêng (tuỳ chọn)")):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, type=int, default=None, help=f"sccs: {mo_ta}")
    ap.add_argument("--delta", dest="delta", type=float, default=None,
                    help="sinh_thai: bậc Δ của tỷ số tỷ suất — RR cho mỗi Δ đơn vị phơi nhiễm (SAP §5 định trước)")
    ap.add_argument("--cot-lan-do", dest="cot_lan_do", default="",
                    help="do_lap dạng rộng: cột các lần đo theo thứ tự lịch, phân tách bằng dấu phẩy "
                         "(với --moc-lan-do)")
    ap.add_argument("--moc-lan-do", dest="moc_lan_do", default="",
                    help="do_lap dạng rộng: thời điểm của từng cột lần đo, cách nhau bằng dấu phẩy")
    ap.add_argument("--vars", dest="vars", default="",
                    help="do_lap, nhi_thuc_am: biến NỀN của Bảng 1 (cách nhau bằng dấu phẩy) — đo lặp thêm lần đo đầu; "
                         "không vào mô hình")
    ap.add_argument("--mo-hinh-do-lap", dest="mo_hinh_do_lap", default=None, choices=("lmm", "gee"),
                    help="do_lap: lmm (mô hình hỗn hợp hệ số chặn ngẫu nhiên, mặc định) hoặc gee (tương quan trao đổi "
                         "được, sai số chuẩn vững)")
    ap.add_argument("--phan-nhom", dest="phan_nhom", default=None,
                    help="gop: biến phân nhóm tiền định của SAP §7 — gộp riêng từng nhóm + Q giữa nhóm")
    ap.add_argument("--chu-de-nguoi-2", dest="chu_de_nguoi_2", default=None,
                    help="dinh_tinh: cột mã của người mã hoá thứ hai ⇒ kappa Cohen (SAP §9 confirmability)")
    ap.add_argument("--mo-hinh", dest="mo_hinh", default=None, choices=MO_HINH_GOP,
                    help="gop: ước lượng báo làm kết quả — ngau_nhien (DL, mặc định) hoặc co_dinh "
                         "(nghịch đảo phương sai)")
    ap.add_argument("--cach-gop", dest="cach_gop", default=None, choices=CACH_GOP,
                    help="gop: cách tính SAP §4 định trước — nghich_dao (mặc định: DerSimonian–Laird, KTC thường), "
                         "mantel_haenszel (cố định Mantel–Haenszel; Q, I², τ² quanh ước lượng đó như RevMan), reml, "
                         "reml_hk (REML + KTC Hartung–Knapp), dl_hk")
    ap.add_argument("--nguong", type=float, default=None)
    ap.add_argument("--kieu-ket-cuc", dest="kieu_ket_cuc", default=None, choices=KIEU_KET_CUC_TS,
                    help="truoc_sau: lien_tuc (t ghép cặp, mặc định) hoặc nhi_phan 0/1 (McNemar + KTC Newcombe); "
                         "do_lap: lien_tuc hoặc nhi_phan (chỉ với gee — nhị thức–logit); diem_xu_huong: lien_tuc "
                         "(hiệu trung bình) hoặc nhi_phan (hiệu nguy cơ + tỷ số nguy cơ + tỷ số chênh)")
    ap.add_argument("--uoc-luong", dest="uoc_luong", default=None, choices=("ATE", "ATT"),
                    help="diem_xu_huong: ATE (hiệu ứng trung bình trên cả quần thể, mặc định) hoặc ATT (trên nhóm "
                         "được điều trị) — SAP định trước")
    ap.add_argument("--thoi-gian-phoi-nhiem", dest="thoi_gian_phoi_nhiem", default=None,
                    help="nhi_thuc_am: cột thời gian phơi nhiễm/theo dõi (> 0) — offset log ⇒ tỷ số TỶ SUẤT; vắng ⇒ "
                         "so sánh số biến cố trung bình (mọi người cùng thời gian theo dõi)")
    ap.add_argument("--nguong-lam-sang", dest="nguong_lam_sang", type=float, default=None,
                    help="dong_thuan: ngưỡng chấp nhận lâm sàng Δ (> 0, cùng đơn vị đo — SAP định trước); giới hạn "
                         "đồng thuận và KTC của chúng được so với ±Δ")
    ap.add_argument("--p0", dest="p0", type=float, default=None,
                    help="mot_nhanh: tỷ lệ đáp ứng KHÔNG chấp nhận p0 (H0: π ≤ p0 — SAP định trước)")
    ap.add_argument("--giai-doan", dest="giai_doan", default=None,
                    help="mot_nhanh hai giai đoạn: cột giai đoạn tuyển (1/2)")
    for k, mo_ta in (("n1", "cỡ mẫu giai đoạn 1"), ("r1", "ngưỡng giai đoạn 1 (≤ r1 thì dừng)"),
                     ("n_ke_hoach", "cỡ mẫu toàn bộ theo kế hoạch"), ("r", "ngưỡng cuối (≤ r thì không bác bỏ H0)")):
        ap.add_argument("--r-tong" if k == "r" else "--" + k.replace("_", "-"), dest=k, type=int, default=None,
                        help=f"mot_nhanh — thiết kế Simon: {mo_ta}")
    for k, mo_ta in (("snp", "cột mã SNP"), ("beta_x", "cột β SNP–phơi nhiễm"), ("se_x", "cột SE SNP–phơi nhiễm"),
                     ("beta_y", "cột β SNP–kết cục"), ("se_y", "cột SE SNP–kết cục"),
                     ("eaf", "cột tần số alen hiệu ứng (tuỳ chọn — R² công cụ)")):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, default=None, help=f"mr — {mo_ta}")
    for k, mo_ta in (("cot", "biến lập bản đồ (mã nguyên của biểu mẫu trích dữ liệu)"),
                     ("cot_cheo", "biến bảng chéo (tuỳ chọn — ô 0 nguồn là khoảng trống chứng cứ)"),
                     ("nhan_nguon", "cột mã nguồn (tuỳ chọn — bảng đặc điểm từng nguồn, PRISMA-ScR 17)")):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, default=None, help=f"ban_do — {mo_ta}")
    ap.add_argument("--cot-chu-ky", dest="cot_chu_ky", default="",
                    help="n_cua_1: các cột hiệu B − A theo thứ tự chu kỳ, cách nhau dấu phẩy (mỗi dòng một người)")
    ap.add_argument("--nhan-nguoi", dest="nhan_nguoi", default=None,
                    help="n_cua_1: cột mã người (tuỳ chọn — bảng từng người, CENT 17a)")
    ap.add_argument("--cot-moc", dest="cot_moc", default="",
                    help="mo_ta_ca: cột chỉ số chính theo thứ tự mốc của dòng thời gian, cách nhau dấu phẩy")
    ap.add_argument("--ngay-moc", dest="ngay_moc", default="",
                    help="mo_ta_ca: ngày của từng mốc (số ngày từ lần khám đầu), cách nhau dấu phẩy")
    ap.add_argument("--cot-phu", dest="cot_phu", default="",
                    help="mo_ta_ca: cột chỉ số phụ (tuỳ chọn) — chỉ số này nối chỉ số kia, mỗi chỉ số một cột mỗi mốc")
    ap.add_argument("--cot-muc", dest="cot_muc", default="",
                    help="delphi: cột điểm chấm 1–9, mục 1 vòng 1…R rồi mục 2 vòng 1…R…, cách nhau dấu phẩy")
    ap.add_argument("--so-vong", dest="so_vong", type=int, default=None, help="delphi: số vòng định trước (≥ 2)")
    ap.add_argument("--nguong-dong-thuan", dest="nguong_dong_thuan", type=float, default=None,
                    help="delphi: ngưỡng phần trăm đồng ý định nghĩa đồng thuận (vắng ⇒ 0,75 — Diamond 2014)")
    ap.add_argument("--n-moi", dest="n_moi", type=int, default=None,
                    help="delphi: số người được mời (mẫu số tỷ lệ phản hồi — tuỳ chọn)")
    for k, mo_ta in (("can_thiep_1", "cột can thiệp 1"), ("can_thiep_2", "cột can thiệp 2"),
                     ("hieu_ung", "cột hiệu ứng can thiệp 1 so với 2 (log OR/log RR/MD)"),
                     ("sai_so", "cột sai số chuẩn của hiệu ứng"),
                     ("can_thiep_tham_chieu", "tên can thiệp tham chiếu (giá trị — tuỳ chọn)"),
                     ("huong_tot", "nho_tot | lon_tot — hiệu ứng nhỏ hay lớn là tốt (P-score; tuỳ chọn)"),
                     ("thang_hieu_ung", "cong | log — log HR/OR/RR thì trình bày thêm exp (tuỳ chọn)"),
                     ("ten_hieu_ung", "HR | OR | RR (thang log) hoặc MD | SMD | RD (thang cộng) — chỉ trình bày "
                      "(tuỳ chọn)"),
                     ("so_nguoi_1", "cột số người nhánh 1 (tuỳ chọn, khai đủ bốn cột từng nhánh — chỉ trình bày)"),
                     ("so_nguoi_2", "cột số người nhánh 2 (tuỳ chọn)"),
                     ("bien_co_1", "cột số biến cố nhánh 1 (tuỳ chọn)"),
                     ("bien_co_2", "cột số biến cố nhánh 2 (tuỳ chọn)")):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, default=None, help=f"gop_mang_luoi — {mo_ta}")
    ap.add_argument("--so-lan-bootstrap", dest="so_lan_bootstrap", type=int, default=None,
                    help="mr: số lần bootstrap sai số chuẩn trung vị có trọng số (SAP §10; vắng ⇒ 1000)")
    ap.add_argument("--nguong-wtp", dest="nguong_wtp", type=float, default=None,
                    help="kinh_te: ngưỡng sẵn lòng chi trả cho một đơn vị hiệu quả (SAP khai)")
    ap.add_argument("--covariates", default="")
    ap.add_argument("--hiep-bien-phan-loai", dest="hiep_bien_phan_loai", default="",
                    help="hiệp biến mã nhiều mức (thuộc --covariates, cách nhau dấu phẩy) mở thành biến giả "
                         "<cột>_<mã>, tham chiếu là mã nhỏ nhất — mọi loại có hiệp biến")
    ap.add_argument("--cot-tong-quan", dest="cot_tong_quan", default="",
                    help="gop (tổng quan ô): các cột 0/1 «nghiên cứu gốc có trong tổng quan X», cách nhau dấu phẩy ⇒ "
                         "ma trận trích dẫn và CCA (Pieper 2014)")
    ap.add_argument("--moc-cif", dest="moc_cif", default="",
                    help="canh_tranh: mốc thời gian của tỷ lệ mắc tích luỹ, cách nhau bằng dấu phẩy (SAP định trước); "
                         "vắng ⇒ hết thời gian theo dõi chung của hai nhóm")
    ap.add_argument("--bootstrap", type=int, default=None,
                    help="du_bao: số lần bootstrap hiệu chỉnh lạc quan (SAP §9) — C, độ dốc hiệu chuẩn, CITL")
    ap.add_argument("--nguong-quyet-dinh", dest="nguong_quyet_dinh", default="",
                    help="du_bao: dải ngưỡng xác suất của đường cong quyết định (SAP §4 định trước), số trong (0; 1) "
                         "tăng dần, cách nhau bằng dấu phẩy")
    ap.add_argument("--kiem-phi-tuyen", dest="kiem_phi_tuyen", default="",
                    help="du_bao: yếu tố liên tục kiểm quan hệ tuyến tính với logit bằng spline (SAP §5), cách nhau "
                         "bằng dấu phẩy")
    ap.add_argument("--hieu-nang-theo", dest="hieu_nang_theo", default="",
                    help="du_bao: cột phân nhóm định trước (SAP §7), cách nhau bằng dấu phẩy ⇒ hiệu năng của CÙNG mô "
                         "hình ở từng mức, không khớp lại (TRIPOD+AI mục 14, 23a)")
    ap.add_argument("--hat-giong", dest="hat_giong", type=int, default=None,
                    help="du_bao/kinh_te: hạt giống bootstrap — chay_sap_g6 điền hạt giống SAP §10; vắng ⇒ hằng "
                         "mặc định của công cụ (ghi trong kết quả)")
    ap.add_argument("--loc", default=None, help="biểu thức lọc quần thể (nhóm con/độ nhạy) — như run_stats_analysis")
    ap.add_argument("--kiem-cheo", action="store_true")
    a = ap.parse_args(argv)
    ts = {k: getattr(a, k) for k in LOAI[a.loai] if k not in ("covariates", "cot_chu_ky", "cot_moc", "ngay_moc",
                                                             "cot_muc")}
    ts |= {k: getattr(a, k) for k in LOAI_TUY_CHON.get(a.loai, ()) if getattr(a, k, None)
           and k not in ("covariates", "hiep_bien_phan_loai", "moc_cif", "cot_lan_do", "moc_lan_do", "vars",
                         "cot_tong_quan", "cot_phu", "nguong_quyet_dinh", "kiem_phi_tuyen", "hieu_nang_theo")}
    if a.loai == "du_bao" and a.nguong_quyet_dinh.strip():
        try:
            ts["nguong_quyet_dinh"] = [float(x) for x in a.nguong_quyet_dinh.split(",") if x.strip()]
        except ValueError:
            print(f"✗ DỪNG: --nguong-quyet-dinh phải là các số cách nhau bằng dấu phẩy ({a.nguong_quyet_dinh!r})\n"
                  f"{CAN_KIEM}")
            return 2
    if a.loai == "du_bao" and a.kiem_phi_tuyen.strip():
        ts["kiem_phi_tuyen"] = [c.strip() for c in a.kiem_phi_tuyen.split(",") if c.strip()]
    if a.loai == "du_bao" and a.hieu_nang_theo.strip():
        ts["hieu_nang_theo"] = [c.strip() for c in a.hieu_nang_theo.split(",") if c.strip()]
    if a.loai == "n_cua_1":
        ts["cot_chu_ky"] = [c.strip() for c in a.cot_chu_ky.split(",") if c.strip()]
    if a.loai == "delphi":
        ts["cot_muc"] = [c.strip() for c in a.cot_muc.split(",") if c.strip()]
    if a.loai == "mo_ta_ca":
        ts["cot_moc"] = [c.strip() for c in a.cot_moc.split(",") if c.strip()]
        ts["cot_phu"] = [c.strip() for c in a.cot_phu.split(",") if c.strip()]
        try:
            ts["ngay_moc"] = [float(x) for x in a.ngay_moc.split(",") if x.strip()]
        except ValueError:
            print(f"✗ DỪNG: --ngay-moc phải là các số cách nhau bằng dấu phẩy ({a.ngay_moc!r})\n{CAN_KIEM}")
            return 2
    if a.loai == "gop" and a.cot_tong_quan.strip():
        ts["cot_tong_quan"] = [c.strip() for c in a.cot_tong_quan.split(",") if c.strip()]
    if "vars" in LOAI_TUY_CHON.get(a.loai, ()) and a.vars.strip():
        ts["vars"] = [c.strip() for c in a.vars.split(",") if c.strip()]
    if a.loai == "do_lap" and (a.cot_lan_do.strip() or a.moc_lan_do.strip()):
        ts["cot_lan_do"] = [c.strip() for c in a.cot_lan_do.split(",") if c.strip()]
        try:
            ts["moc_lan_do"] = [float(x) for x in a.moc_lan_do.split(",") if x.strip()]
        except ValueError:
            print(f"✗ DỪNG: --moc-lan-do phải là các số cách nhau bằng dấu phẩy ({a.moc_lan_do!r})\n{CAN_KIEM}")
            return 2
    if a.hat_giong is not None and "hat_giong" in LOAI_TUY_CHON.get(a.loai, ()):  # 0 là hạt giống hợp lệ
        ts["hat_giong"] = a.hat_giong
    if a.loai == "mot_nhanh":  # r1 = 0 là ngưỡng Simon hợp lệ — không lọc theo truthiness
        ts |= {k: getattr(a, k) for k in ("n1", "r1", "n_ke_hoach", "r") if getattr(a, k) is not None}
    if a.loai in LOAI_CO_HIEP_BIEN:
        ts["covariates"] = [c.strip() for c in a.covariates.split(",") if c.strip()]
    if a.hiep_bien_phan_loai.strip():
        if a.loai not in LOAI_CO_HIEP_BIEN:
            print(f"✗ DỪNG: loại «{a.loai}» không có hiệp biến — bỏ --hiep-bien-phan-loai\n{CAN_KIEM}")
            return 2
        ts["hiep_bien_phan_loai"] = [c.strip() for c in a.hiep_bien_phan_loai.split(",") if c.strip()]
    if a.loai == "canh_tranh" and a.moc_cif.strip():
        try:
            ts["moc_cif"] = [float(x) for x in a.moc_cif.split(",") if x.strip()]
        except ValueError:
            print(f"✗ DỪNG: --moc-cif phải là các số cách nhau bằng dấu phẩy ({a.moc_cif!r})\n{CAN_KIEM}")
            return 2
    if a.loc:
        ts["loc"] = a.loc
    try:
        return chay(a.study, a.gate, a.loai, ts, a.kiem_cheo)
    except TuChoi as e:
        print(f"✗ DỪNG: {e}\n{CAN_KIEM}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
