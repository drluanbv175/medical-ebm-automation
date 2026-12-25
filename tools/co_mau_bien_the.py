#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ tính CỠ MẪU / LỰC riêng cho biến thể thiết kế (G3 của `tools/bien_the_thiet_ke.py`) — 01/12/2026.

VÌ SAO CÓ
=========
Lớp biến thể thiết kế (G1-AUTO-02f) đòi khối `co_mau` cho biến thể có cỡ mẫu RIÊNG (công thức của mã chuỗi ở G3
không đại diện cho thiết kế). Bản đầu chỉ kiểm «có khai» — con số do thống kê viên tính, máy không đo lại được (⚪).
Mô-đun này dựng bộ tính TẤT ĐỊNH cho hai biến thể có công thức chuẩn, để con số khai trong `co_mau.ket_qua` được máy
tính lại:

  • stepped_wedge — Hussey MA, Hughes JP. Contemp Clin Trials 2007;28:182–91 (PMID 16829207): mô hình hiệu ứng cụm
    ngẫu nhiên + hiệu ứng thời gian cố định, cắt ngang lặp lại; phương sai ước lượng hiệu quả θ̂ dạng đóng
        Var(θ̂) = I·σ²·(σ² + T·τ²) / [(I·U − W)·σ² + (U² + I·T·U − T·W − I·V)·τ²]
    với I cụm, T giai đoạn (= số bước + 1), σ² = σ_e²/N (phương sai trung bình cụm–giai đoạn, N người mỗi cụm mỗi giai
    đoạn), τ² phương sai giữa cụm; U = ΣX_ij, W = Σ_j(Σ_i X_ij)², V = Σ_i(Σ_j X_ij)². Từ ICC ρ và độ lệch chuẩn tổng σ:
    τ² = ρ·σ², σ_e² = (1 − ρ)·σ². Lực (hai phía) = Φ(|θ|/SE − z₁₋α/₂). Kết cục nhị phân: σ = √(p̄(1 − p̄)) (xấp xỉ
    chuẩn của cùng bài). Số cụm chia đều cho các bước.
  • single_arm — Simon R. Control Clin Trials 1989;10:1–10 (PMID 2702835): thiết kế hai giai đoạn TỐI ƯU (EN(p0) nhỏ
    nhất) và MINIMAX (n nhỏ nhất, hoà thì EN(p0) nhỏ hơn) — tìm CHÍNH XÁC trên phân phối nhị thức: giai đoạn 1 n1 người,
    ≤ r1 đáp ứng ⇒ dừng; tổng ≤ r đáp ứng trên n người ⇒ không đáng nghiên cứu tiếp. Ràng buộc P(đi tiếp | p0) ≤ α (một
    phía), P(đi tiếp | p1) ≥ 1 − β.
  • mendelian_randomization — Brion MJ, Shakhbazov K, Visscher PM. Int J Epidemiol 2013;42:1497–501 (PMID 24159078):
    2SLS, MỘT công cụ (một SNP hoặc điểm đa SNP), kết cục và phơi nhiễm LIÊN TỤC. Phương trình (3) của bài (tham số hoá
    A8 của phụ lục), chép từ ảnh phương trình bản PMC3807619:
        NCP = [n·ρ²·σx²]·{β_yx + (β_OLS − β_yx)·σx²/(n·ρ²)}² / {σy² − σx²·β_yx·[2β_OLS − β_yx]}
    ρ² = tỷ lệ phương sai phơi nhiễm X do công cụ Z giải thích (quần thể); β_yx = hiệu ứng nhân quả X→Y; β_OLS = giá trị
    tiệm cận của ước lượng OLS (= β_yx khi không có nhiễu XY); σx², σy² = phương sai X, Y. Phương trình (1): lực = 1 − β
    với thống kê kiểm định là χ² KHÔNG trung tâm 1 bậc tự do tham số NCP, ngưỡng là phân vị 1 − α của χ²₁ trung tâm ⇒
    lực = P(χ'²₁(NCP) > χ²₁,₁₋α) = Φ(√NCP − z₁₋α/₂) + Φ(−√NCP − z₁₋α/₂) (hai phía). Kết cục NHỊ PHÂN nằm ngoài phạm vi
    bài (phần Kết luận của bài) ⇒ khai `ket_cuc: "nhi_phan"` thì bộ tính trả ⚪, không chặn, không xanh.
  • crossover (04/12/2026) — Julious SA. Stat Med 2004;23:1921–86 (PMID 15195324): thử nghiệm bắt chéo 2×2 (AB/BA)
    cân bằng, kết cục liên tục, so sánh TRONG người. Ước lượng hiệu can thiệp = nửa hiệu trung bình (giai đoạn 1 −
    giai đoạn 2) giữa hai trình tự ⇒ Var(d̂) = 2σw²/n với σw là độ lệch chuẩn TRONG người (sai số của mô hình bắt chéo),
    n tổng số người (n/2 mỗi trình tự). Lực CHÍNH XÁC theo t không trung tâm, bậc tự do n − 2, NCP = Δ/√(2σw²/n), hai
    phía; n chẵn nhỏ nhất đạt lực. Giả định không có hiệu ứng mang sang (rửa thải đủ). Kiểm bằng mô phỏng (σw = 10,
    Δ = 5 ⇒ 66 người; công thức xấp xỉ chuẩn của cùng bài cho ≈ 63 + hiệu chỉnh t). Cần scipy (nạp trễ); thiếu ⇒ ⚪.
  • interrupted_time_series (04/12/2026) — hồi quy phân đoạn hai giai đoạn (Bernal 2017, PMID 27283160), sai số AR(1),
    ước lượng REML + bậc tự do Satterthwaite (Turner 2021, PMID 34454418 — phương pháp duy nhất giữ độ phủ KTC ≥ danh
    nghĩa trong mô phỏng của bài). Không có công thức đóng cho lực khi ρ phải ước lượng ⇒ lực MÔ PHỎNG tất định (hạt
    cố định) bằng CHÍNH hàm phân tích G6 (`tools/hoi_quy_phan_doan.py` — một nguồn sự thật), báo kèm sai lầm loại I
    thực nghiệm. Đơn vị là ĐIỂM THỜI GIAN của chuỗi tổng hợp, không phải người: cho n_truoc điểm trước sẵn có, tìm số
    điểm SAU nhỏ nhất có lực BẢO THỦ ≥ mục tiêu — khi kiểm định danh nghĩa phóng khoáng (sai lầm loại I thực nghiệm
    > α; Turner 2021: độ phủ dưới danh nghĩa làm lực gây hiểu lầm) lực được hiệu chỉnh kích thước nên không phóng đại
    (`hoi_quy_phan_doan.luc_mo_phong`, `ly_do_chua_dat`). Thay đổi mức có trần lực khi chuỗi trước ngắn ⇒ báo trần và
    số điểm mỗi giai đoạn cần.

  • before_after (05/12/2026) — nghiên cứu trước–sau không nhóm chứng, GHÉP CẶP (cùng người đo trước và sau).
    Kết cục liên tục: phép thử t ghép cặp trên hiệu d = sau − trước (thiết kế ghép cặp, kết cục liên tục của Dupont
    WD, Plummer WD. Control Clin Trials 1990;11:116–28, PMID 2161310); lực CHÍNH XÁC theo t không trung tâm, bậc tự do
    n − 1, NCP = |Δ|/(σ_d/√n), hai phía; n nhỏ nhất đạt lực. σ_d khai thẳng (`sd_hieu`) hoặc suy từ độ lệch chuẩn σ
    chung của hai lần đo và tương quan trước–sau ρ: Var(Y₂ − Y₁) = σ² + σ² − 2ρσ² ⇒ σ_d = σ·√(2(1 − ρ)) (đẳng thức
    phương sai, giả định hai lần đo cùng độ lệch chuẩn). Kết cục nhị phân: phép thử McNemar — Connor RJ. Biometrics
    1987;43:207–11 (PMID 3567305), phương trình (3) (xấp xỉ bảo thủ hơn Miettinen 1968):
        n = [z₁₋α/₂·√ψ + z₁₋β·√(ψ − δ²)]² / δ²
    ψ = p₁₀ + p₀₁ tỷ lệ cặp BẤT TƯƠNG HỢP, δ = p₁₀ − p₀₁ (p₁₀: chỉ có kết cục ở lần đo sau, p₀₁: chỉ ở lần đo trước).
    Dạng tham số hoá theo tỷ số hai ô bất tương hợp (máy tính cỡ mẫu công khai, SAS PROC POWER METHOD=CONNOR) tương
    đương đại số. Bài viết cho một phía; hai phía dùng z₁₋α/₂. Lực của n đã khai: Φ([√n·|δ| − z₁₋α/₂·√ψ]/√(ψ − δ²)).
    Kiểm bằng mô phỏng McNemar tiệm cận (tests/test_co_mau_truoc_sau_20261205.py): lực thực ≥ lực mục tiêu (bảo thủ).
    Hai mẫu KHÁC nhau trước và sau (không ghép cặp) ⇒ ⚪ — đó là so sánh hai nhóm độc lập, không phải bộ tính này.

  • repeated_measures (06/12/2026, phần B M1 đánh giá cổng G6 — kịch bản trọn vòng rct_do_lap) — hai nhóm song song,
    mỗi người đo lặp lại ở CÙNG m thời điểm t₁…t_m; phân tích chính là mô hình hỗn hợp tuyến tính hệ số chặn ngẫu nhiên
    (tương quan trao đổi được ρ giữa các lần đo của một người) và ước lượng chính là HIỆU ĐỘ DỐC nhóm × thời gian δ.
    Công thức dạng đóng của Heo & Leon (J Biopharm Stat 2010;20:787–802, PMID 20496206 — tương tác hai chiều liên quan
    hiệu độ dốc; bản ba tầng của Heo & Leon, Stat Med 2009;28:1017–27, PMID 19153969, rút về hai tầng khi mỗi cụm là
    một người), từ ước lượng hợp lý cực đại với dữ liệu cân bằng, đủ lần đo:
        Var(δ̂) = 2·(1 − ρ)·σ² / (n_g·S_tt),  S_tt = Σ_j (t_j − t̄)²
        n_g = 2·(z₁₋α/₂ + z₁₋β)²·(1 − ρ)·σ² / (S_tt·δ²)   (người mỗi nhóm, làm tròn lên)
    σ là độ lệch chuẩn TOÀN PHẦN của một lần đo, ρ tương quan trong người; hệ số chặn ngẫu nhiên triệt tiêu trong hiệu
    độ dốc nên chỉ phần phương sai trong người (1 − ρ)σ² còn lại (Heo & Leon 2010: cỡ mẫu giảm khi ρ tăng). Xấp xỉ chuẩn
    ĐÚNG như bài; lực của n đã khai: Φ(|δ|·√(n_g·S_tt/(2(1 − ρ)σ²)) − z₁₋α/₂). Bỏ cuộc làm thiếu lần đo — G3 bù bằng
    tỷ lệ bỏ cuộc (bảo thủ: mô hình hỗn hợp vẫn dùng mọi lần đo sẵn có). Kiểm ĐỘC LẬP bằng phương sai GLS chính xác của
    hệ số tương tác (tests/test_tron_vong_do_lap_20261206.py).

  • competing_risks (06/12/2026, phần B M2 đánh giá cổng G6 — kịch bản trọn vòng thuan_tap_canh_tranh) — hai nhóm (phơi
    nhiễm/can thiệp p, còn lại 1 − p), kết cục là thời gian đến biến cố QUAN TÂM khi có biến cố CẠNH TRANH; phân tích
    chính là mô hình hazard dưới phân phối Fine–Gray (ước lượng chính SHR). Công thức kiểu Schoenfeld cho hazard dưới
    phân phối của Latouche, Porcher & Chevret (Stat Med 2004;23:3263–74, PMID 15490425 — hiệp biến nhị phân độc lập),
    viết lại nguyên dạng ở Tanaka (J Epidemiol 2024;34:595–9, PMID 38910129, toàn văn PMC11564069):
        N = (z₁₋α/₂ + z₁₋β)² / (log²(SHR) · ψ · p(1 − p))   (tổng số người, làm tròn lên)
    ψ là tỷ lệ người QUAN SÁT được biến cố quan tâm trong thời gian theo dõi (gộp hai nhóm, đã tính cả kiểm duyệt và
    biến cố cạnh tranh — biến cố cạnh tranh làm ψ nhỏ đi nên N lớn lên); số biến cố quan tâm cần có = N·ψ. Lực của N
    đã khai: Φ(|log SHR|·√(N·ψ·p(1 − p)) − z₁₋α/₂). Xấp xỉ chuẩn ĐÚNG như bài (hazard dưới phân phối tỷ lệ). Kiểm
    ĐỘC LẬP bằng nghịch đảo hàm lực và hằng số tính tay (tests/test_tron_vong_canh_tranh_20261206.py).

  • propensity_weighting (06/12/2026, phần B M3 đánh giá cổng G6 — kịch bản trọn vòng thuan_tap_diem_xu_huong) — thuần
    tập so sánh hai nhóm điều trị/phơi nhiễm, phân tích chính có TRỌNG SỐ NGHỊCH ĐẢO XÁC SUẤT ĐIỀU TRỊ theo điểm xu
    hướng (IPTW, ước lượng ATE hoặc ATT). Austin (Stat Med 2021;40:6150–63, PMID 34510501, toàn văn PMC9293235) bốn
    bước: ước lượng c-statistic của mô hình điểm xu hướng và tỷ lệ điều trị π → hệ số phóng đại phương sai VIF (Zhou) →
    cỡ mẫu thử nghiệm ngẫu nhiên hai nhóm cùng π, cùng loại kết cục → nhân VIF:
        N = ⌈N_RCT(π) × VIF(π, c)⌉   (người phân tích được)
    VIF lấy giá trị LỚN HƠN của (1) giá trị giải tích ở mẫu lớn dưới đúng mô hình mô phỏng chính của bài (X ~ N(0, 1),
    logit e = a₀ + a₁X) và (2) phương trình hồi quy Bảng 1 của bài. N_RCT nhị phân: xấp xỉ chuẩn hai tỷ lệ cỡ mẫu không
    bằng nhau (khái quát của Fleiss, Tytun & Ury 1980, PMID 26625475; không hiệu chỉnh liên tục); liên tục: hai trung
    bình với phân bổ π. Lực báo theo cỡ mẫu hiệu dụng N/VIF. Kiểm ĐỘC LẬP bằng mô phỏng (VIF Zhou trên điểm xu hướng
    thật), ca minh hoạ Bảng 1 của bài và hàm hai tỷ lệ của G3 khi π = 0,5
    (tests/test_tron_vong_diem_xu_huong_20261206.py).

  • count_outcome (06/12/2026, phần B M4 đánh giá cổng G6 — kịch bản trọn vòng rct_nhi_thuc_am) — hai nhóm song song,
    kết cục là SỐ BIẾN CỐ mỗi người trong thời gian theo dõi (có thể khác nhau giữa người), phân tích chính là hồi quy
    nhị thức âm NB2 với offset log thời gian theo dõi; ước lượng chính là tỷ số tỷ suất (IRR). Zhu & Lakkis (Stat Med
    2014;33:376–87, PMID 24038204), kiểm định Wald của log IRR:
        n₀ = (z₁₋α/₂·√V₀ + z₁₋β·√V₁)² / log²(r₁/r₀),  n₁ = θ·n₀
        V₁ = (1/μt)·(1/r₀ + 1/(θ·r₁)) + (1 + θ)·k/θ
    r₀, r₁ tỷ suất biến cố mỗi đơn vị thời gian của nhóm chứng và nhóm can thiệp (r₁ = IRR·r₀), μt thời gian theo dõi
    trung bình mỗi người, θ = n₁/n₀, k tham số phân tán (Var(Y) = μ + k·μ²; k = 0 là Poisson). V₀ là phương sai dưới
    giả thuyết không theo ba cách của bài: (1) r₀ cho cả hai nhóm, (2) V₀ = V₁, (3) tỷ suất gộp r̃ = (r₀ + θ·r₁)/(1 + θ)
    cho cả hai nhóm — bài cho thấy phương pháp 2 và 3 chính xác hơn phương pháp 1 trong mô phỏng; mặc định 3. Công thức
    tái dựng khớp mọi ô đã đối chiếu của Bảng 1 của bài (27 ô M1/M2/M3, kể cả IRR > 1 và k tới 1,5 —
    tests/test_tron_vong_nhi_thuc_am_20261206.py). Lực của N đã khai: Φ([√n₀·|log IRR| − z₁₋α/₂·√V₀]/√V₁).

  • method_agreement (06/12/2026, phần B M5 đánh giá cổng G6 — kịch bản trọn vòng cat_ngang_dong_thuan) — một nhóm
    đối tượng, mỗi người đo bằng HAI phương pháp; phân tích chính Bland–Altman, kết luận đồng thuận khi cả hai cận
    ngoài của KTC (1 − α) của giới hạn đồng thuận γ nằm trong ±Δ định trước — quy tắc của Lu và cs. (Int J Biostat
    2016;12(2), PMID 27838682). Lực CHÍNH XÁC: d̄ ~ N(μ, σ²/n) độc lập với u = (n − 1)s²/σ² ~ χ²ₙ₋₁, nên
        lực = ∫ [Φ((Δ − s·k − μ)/(σ/√n)) − Φ((−Δ + s·k − μ)/(σ/√n))]⁺ dF_χ²ₙ₋₁(u),  s = σ·√(u/(n − 1)),
        k = z₁₋γ/₂ + t₁₋α/₂,ₙ₋₁·c(n)
    với c(n) là hệ số sai số chuẩn của mỗi giới hạn trong quy tắc kết luận: √(3/n) (Bland & Altman 1999, PMID
    10501650 — công thức G6 tính KTC, MẶC ĐỊNH) hoặc √(1/n + z²/(2(n − 1))) (Lu 2016). μ, σ là trung bình và độ lệch
    chuẩn kỳ vọng của hiệu hai phép đo, Δ là ngưỡng chấp nhận lâm sàng; N là n nhỏ nhất đạt lực. Đối chiếu ngoài: với
    c của Lu, tái hiện ví dụ của Lu 2016 mà sổ tay MedCalc in lại (μ 0,001167 · σ 0,001129 · Δ 0,004 ⇒ 83; n = 82
    chỉ đạt 79,98%). Xấp xỉ t không trung tâm β = T(t; τ₁) + T(t; τ₂) của gói R SimplyAgree (`.lu_power`) — bản đầu
    của bộ tính này — cho 79 với chính ví dụ đó (thiếu cỡ mẫu; lực thật của 79 là 78,6%), còn khi μ = 0 thì chỉ
    thừa 1 (σ 3,3 · Δ 8: 145 so với chính xác 144). tests/test_tron_vong_dong_thuan_20261206.py.

  • case_series (08/12/2026, việc 3) — chuỗi ca KHÔNG có nhóm so sánh, không kiểm định giả thuyết ⇒ cỡ mẫu theo ĐỘ
    CHÍNH XÁC thay cho lực (Rothman KJ, Greenland S. Epidemiology 2018;29:599–603, PMID 29912015): N nhỏ nhất để nửa
    độ rộng KTC (1 − α) score Wilson của tỷ lệ kỳ vọng p của kết cục chính không quá d chủ nhiệm ấn định trước,
        nửa độ rộng = z/(1 + z²/n) · √(p(1 − p)/n + z²/(4n²)),
    KTC Wilson là khoảng Newcombe 1998 khuyến nghị cho một tỷ lệ (Stat Med 1998;17:857–72, PMID 9595616) và là khoảng
    G6 báo. Đối chiếu ngoài: khớp `statsmodels.stats.proportion.proportion_confint(method="wilson")` tới mọi chữ số;
    p 0,3 · d 0,1 ⇒ 78 ca (n = 77 cho ±10,03%). tests/test_co_mau_chuoi_ca_20261208.py.

  • n_of_1 (11/12/2026, YC-06) — LOẠT thử nghiệm N-of-1 gộp (mỗi người k chu kỳ, mỗi chu kỳ một cặp giai đoạn A/B thứ
    tự ngẫu nhiên). Mô hình hiệu trong chu kỳ của Jiang S, Arnold SE, Betensky RA. Stat Med 2025;44:e70177 (PMID
    40690192, toàn văn PMC12917751 đọc 11/12/2026, phương trình (1)–(2)): d_ij = τ_i + ε_ij, Var(ε_ij) = 2σ² (σ = độ
    lệch chuẩn sai số TRONG người mỗi giai đoạn), τ_i ~ N(T, ψ²) (ψ = độ lệch chuẩn tương tác điều trị × người — thành
    phần phương sai thứ hai của mô hình Normal–Normal ở Senn S. Stat Methods Med Res 2019;28:372–83, PMID 28882093).
    Hiệu trung bình của người i qua k chu kỳ có Var(d̄_i) = ψ² + 2σ²/k; ước lượng hiệu trung bình quần thể T là trung
    bình của m hiệu từng người (thiết kế cân bằng) ⇒ kiểm định t một mẫu, bậc tự do m − 1, NCP = |Δ|/√((ψ² + 2σ²/k)/m);
    m nhỏ nhất đạt lực (hai phía). Một người (ψ = 0, m = 1): số chu kỳ cố định n = (z₁₋α + z₁₋β)²·2σ²/Δ² (σ biết) — kiểm
    bằng ba ví dụ của Jiang 2025 (7 chu kỳ: σ 3,54, τ − Δ 4,8; 10 chu kỳ: σ 4,2, τ − Δ 4,79; tương đương 3 chu kỳ với
    lực 1 − β₀/2 = 0,9, Δ 11,1 — α một phía 0,05). Đối chiếu ngoài: lực t một mẫu khớp
    `statsmodels.stats.power.TTestPower` (tests/test_co_mau_n_cua_1_20261211.py). Cần scipy (nạp trễ); thiếu ⇒ ⚪.

  • case_report (16/12/2026, phạm vi mọi loại nghiên cứu) — BÁO CÁO CA: n = 1 theo định nghĩa thiết kế (CARE 2013,
    Gagnier 2013, PMID 24228906), không lực, không độ chính xác. Bộ tính chỉ KIỂM khai báo: `n` (vắng ⇒ 1) phải đúng 1
    và lịch `thoi_diem` (ngày các mốc theo dõi định trước, ≥ 2 mốc, ≥ 0, tăng ngặt — G6 dựng dòng thời gian trên đúng
    lịch này). tests/test_bien_the_bao_cao_ca_20261216.py.

  • consensus_delphi (16/12/2026, phạm vi mọi loại nghiên cứu) — ĐỒNG THUẬN DELPHI: không kiểm định giả thuyết nên
    không tính theo lực; N là số thành viên PHẢN HỒI tối thiểu ở VÒNG CUỐI (`n_toi_thieu` — Akins 2005, PMID 16321161:
    hội đồng 23 chuyên gia cùng lĩnh vực cho đặc điểm phản hồi ổn định) và số người MỜI để còn đủ chừng ấy sau tỷ lệ
    phản hồi vòng 1 `p_phan_hoi` và tỷ lệ giữ lại mỗi vòng sau `ty_le_giu` qua `so_vong` vòng: n_moi = ⌈n_toi_thieu /
    (p_phan_hoi · ty_le_giu^(so_vong − 1))⌉ — đúng biểu thức bù bỏ cuộc của G3 với tỷ lệ bỏ cuộc 1 − p_phan_hoi ·
    ty_le_giu^(so_vong − 1). `nguong_dong_thuan` (định nghĩa đồng thuận định trước, Diamond 2014, PMID 24581294) chỉ
    được kiểm phạm vi (0,5; 1] — G6 phân loại mục theo đúng ngưỡng này. tests/test_bien_the_delphi_20261216.py.

  • case_cohort (17/12/2026, phạm vi mọi loại nghiên cứu — loại 8/23) — CA–THUẦN TẬP: một thuần tập nguồn N người đã
    xác định, tiểu thuần tập chọn ngẫu nhiên tỷ lệ p lúc vào cùng MỌI ca; phơi nhiễm hai mức (tỷ lệ phơi nhiễm γ),
    tỷ lệ biến cố p_D trong thuần tập, hiệu ứng HR (θ = log HR). Công thức của Hu, Cai & Zeng (Stat Med
    2014;33:3973–85, PMID 24889145, toàn văn PMC4159408 — công thức (4) và (6) với L = 1 tầng; gốc Cai & Zeng 2004,
    PMID 15606422), c = γ(1 − γ)p_D, k = p_D/(1 − p_D/2):
        lực = Φ(√N·|θ|·√c / √(1 + k(1 − p)/p) − z₁₋α/₂)        (p = 1 ⇒ lực của thuần tập đầy đủ)
        ñ = N·p = N·c·k / (B² − c(1 − k)),  B = √N·|θ|·c / (z₁₋α/₂ + z₁₋β)
    Cỡ mẫu (`n`) là số người phải đo phơi nhiễm = ñ + (N − ñ)·p_D (tiểu thuần tập cùng các ca nằm ngoài); `n` đã khai
    đổi ra p = (n/N − p_D)/(1 − p_D). Thuần tập đầy đủ không đạt lực ⇒ báo lỗi (không tiểu thuần tập nào cứu được).
    Xấp xỉ chuẩn ĐÚNG như bài; kiểm ĐỘC LẬP bằng nghịch đảo hàm lực và Bảng 1 của bài
    (tests/test_bien_the_ca_thuan_tap_20261217.py).

  • self_controlled_case_series (17/12/2026, phạm vi mọi loại nghiên cứu — loại 10/23) — CHUỖI CA TỰ ĐỐI CHỨNG: mỗi
    ca có phơi nhiễm quan sát trọn cửa sổ nguy cơ dài w ngày trong giai đoạn quan sát T ngày (r = w/T), tỷ suất nền
    không đổi trong giai đoạn quan sát, IRR ρ cần phát hiện. Lấy điều kiện theo một biến cố mỗi ca (Farrington 1995,
    PMID 7766778; Whitaker 2006, PMID 16220518): số biến cố trong cửa sổ nguy cơ K ~ Nhị thức(n, π), π = rρ/(rρ + 1 −
    r). Lực tính CHÍNH XÁC bằng liệt kê K với ĐÚNG kiểm định của phân tích (Wald trên log IRR: β̂ = log(K(1 − r)/((n −
    K)r)), SE = √(1/K + 1/(n − K)); K = 0 hoặc K = n ⇒ không bác bỏ). `n_phoi_nhiem` = n nhỏ nhất đạt lực, dò tuần tự
    từ dưới xấp xỉ chuẩn n ≈ (z₁₋α/₂ + z₁₋β)²/(log²ρ·π(1 − π)); tổng số ca `n` = ⌈n_phoi_nhiem / ty_le_phoi_nhiem⌉ (ca
    không phơi nhiễm trong giai đoạn quan sát không mang thông tin). Giả định không hiệu ứng tuổi/mùa trong giai đoạn
    quan sát (hiệu chỉnh tuổi/mùa — ngoài phạm vi bộ máy G6). Kiểm ĐỘC LẬP: xấp xỉ chuẩn và mô phỏng
    (tests/test_bien_the_sccs_20261217.py).

  • ecological (17/12/2026, phạm vi mọi loại nghiên cứu — loại 11/23) — NGHIÊN CỨU SINH THÁI: đơn vị là KHU VỰC, số
    ca quan sát Oᵢ ~ nhị thức âm NB2 với trung bình μᵢ = Eᵢ·exp(β₀ + β₁xᵢ) (offset log số ca kỳ vọng — phân tích
    chính của bộ máy G6 `mo_hinh_sinh_thai`), β₁ = log(RR)/Δ với RR là tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm. Số
    khu vực theo lực của kiểm định Wald trên β₁, phương sai lấy từ thông tin Fisher KỲ VỌNG dưới giả thuyết đối
    (Lyles, Lin & Williamson 2007, PMID 16817148): phơi nhiễm x ~ N(0, σ²) giữa các khu vực, mọi khu vực cùng số ca
    kỳ vọng E, trọng số w(x) = μ/(1 + αμ) (α = hệ số quá phân tán, α = 0 là Poisson);
        I₁₁ = E[w·x²] − E[w·x]²/E[w]   (tích phân hình thang trên x = σz, z ∈ [−9; 9], bước 0,01)
        n = ⌈(z₁₋α/₂ + z₁₋β)² / (β₁²·I₁₁·(1 − R²))⌉
    Hiệp biến cấp khu vực thu nhỏ thông tin của phơi nhiễm theo hệ số phóng đại phương sai 1/(1 − R²), R² của phơi
    nhiễm hồi quy trên hiệp biến (Hsieh, Bloch & Larsen 1998, PMID 9699234 — đề xuất cho hồi quy tuyến tính và
    logistic; ở đây dùng như xấp xỉ cho mô hình log-tuyến tính). Khi α = 0, I₁₁ có dạng đóng E·σ²·exp(β₁²σ²/2) —
    kiểm ĐỘC LẬP cùng mô phỏng (tests/test_bien_the_sinh_thai_20261217.py). Bộ tính KHÔNG xử lý tự tương quan không
    gian (ngoài phạm vi bộ máy G6).

  • genetic_association (17/12/2026, phạm vi mọi loại nghiên cứu — loại 12/23) — LIÊN QUAN DI TRUYỀN bệnh–chứng: cỡ
    mẫu theo lực của KIỂM ĐỊNH XU HƯỚNG Cochran–Armitage trên bảng kiểu gen 2 × 3 với điểm 0, 1, 2 bản sao alen thứ
    yếu (phân tích chính của bộ máy G6 `mo_hinh_lien_quan_di_truyen` là hồi quy logistic cộng tính — cùng điểm, cùng
    1 bậc tự do). Phân tích theo KIỂU GEN, không theo alen: kiểm định theo alen coi hai alen của một người là hai
    quan sát độc lập nên chỉ hợp lệ khi có cân bằng Hardy–Weinberg (Sasieni 1997, PMID 9423247). Tần số kiểu gen ở
    chứng q từ tần số alen thứ yếu f và hệ số nội phối F của Wright (F = 0 là cân bằng), ở ca theo mô hình
    log-cộng-tính pᵢ ∝ qᵢ·OR^xᵢ; với R ca, S = k·R chứng, N = R + S và U = Σxᵢ(aᵢ − nᵢR/N) (Slager & Schaid 2001,
    PMID 11588398 — KHÔNG giả định cân bằng Hardy–Weinberg):
        E[U] = (RS/N)(μ_p − μ_q),  Var₀(U) = (RS/N)·σ²_g,  Var₁(U) = (S/N)²Rσ²_p + (R/N)²Sσ²_q
        R = ⌈((z₁₋α/₂√v₀ + z₁₋β√v₁)/(c·|μ_p − μ_q|))²⌉, c = k/(1 + k), v₀ = Var₀/R, v₁ = Var₁/R
    với g = (p + k·q)/(1 + k) là tần số gộp kỳ vọng dưới giả thuyết không. Kiểm ĐỘC LẬP cùng mô phỏng đa thức
    (tests/test_bien_the_di_truyen_20261217.py). Bộ tính KHÔNG hiệu chỉnh đa so sánh nhiều biến thể (toàn hệ gen),
    KHÔNG xử lý phân tầng quần thể, haplotype, kiểu gen thiếu hay người có họ hàng — ngoài phạm vi bộ máy G6.

  • factorial_rct (17/12/2026, phạm vi mọi loại nghiên cứu — loại 13/23) — THỬ NGHIỆM GIAI THỪA 2 × 2, kết cục
    liên tục: cỡ mẫu theo lực của phân tích GIAI THỪA («at-the-margins» — phân tích chính của bộ máy G6
    `mo_hinh_giai_thua`: hồi quy tuyến tính hiệu chỉnh yếu tố kia). Mỗi so sánh chính dùng MỌI người: N/2 được
    phân A so với N/2 không được phân A, nên với bốn ô bằng nhau Var(β̂_A) = 4σ²(1 − ρ²)/N và
        N = 4(z₁₋α/₂ + z₁₋β)²σ²(1 − ρ²)/Δ²   cho MỖI yếu tố, lấy N lớn hơn, làm tròn lên bội số của 4
    (ρ = tương quan kết cục với giá trị nền khi phân tích ANCOVA — mặc định 0, tức không tính lợi ích ANCOVA).
    GIẢ ĐỊNH KHÔNG TƯƠNG TÁC (CONSORT giai thừa 2023 mục 7a đòi nêu): khi có tương tác, β_A là hiệu ứng TRUNG BÌNH
    và lực ở trên không còn đúng. Ước lượng tương tác β_AB có Var = 16σ²(1 − ρ²)/N — gấp 4 lần — nên phát hiện
    tương tác cùng độ lớn cần khoảng 4N (Montgomery, Peters & Little 2003, PMID 14633287); khai
    `delta_tuong_tac` thì bộ tính BÁO lực cho tương tác (không dùng để quyết định N). Kiểm ĐỘC LẬP cùng mô phỏng
    (tests/test_bien_the_giai_thua_20261217.py). Ngoài phạm vi: kết cục nhị phân/thời gian đến biến cố, giai
    thừa một phần/bộ phận, hơn hai yếu tố, ngẫu nhiên theo cụm, hiệu chỉnh đa so sánh giữa hai yếu tố.

CHƯA ĐO ĐƯỢC (⚪ — việc hệ phải xây tiếp, KHÔNG xanh): MR kết cục nhị phân, và trước–sau KHÔNG ghép cặp — chưa có bộ
tính; `co_mau` của chúng vẫn do thống kê viên tính và khai nguồn.

Chỉ tính toán — không đọc/ghi tệp, không gọi mạng. Effect size, ICC, p0/p1 phải có NGUỒN (khai ở `co_mau.nguon`) — bộ
tính không bịa tham số.

    python3 tools/co_mau_bien_the.py stepped-wedge --buoc 4 --n 20 --icc 0.05 --sd 10 --hieu-ung 4
    python3 tools/co_mau_bien_the.py simon --p0 0.10 --p1 0.30
    python3 tools/co_mau_bien_the.py mr --r2 0.02 --beta 0.1
    python3 tools/co_mau_bien_the.py bat-cheo --sd-trong 10 --hieu-ung 5
    python3 tools/co_mau_bien_the.py its --truoc 24 --sd 1 --rho 0.2 --hieu-ung 0.13 --he-so doc
    python3 tools/co_mau_bien_the.py truoc-sau --hieu-ung 5 --sd 12 --tuong-quan 0.5
    python3 tools/co_mau_bien_the.py truoc-sau --p-chi-sau 0.25 --p-chi-truoc 0.10
    python3 tools/co_mau_bien_the.py do-lap --sd 20 --tuong-quan 0.5 --hieu-ung -1 --thoi-diem 0 2 4 6
    python3 tools/co_mau_bien_the.py canh-tranh --shr 1.33 --psi 0.07 --ty-le-nhom 0.5
    python3 tools/co_mau_bien_the.py iptw --p0 0.08 --p1 0.1064 --ty-le-dieu-tri 0.3 --c 0.70
    python3 tools/co_mau_bien_the.py nhi-thuc-am --r0 0.10 --irr 0.80 --k 1.0 --mu-t 170
    python3 tools/co_mau_bien_the.py dong-thuan --nguong 0.5 --sd-hieu 0.20 --chech 0.05
    python3 tools/co_mau_bien_the.py delphi --n-toi-thieu 23 --so-vong 3 --p-phan-hoi 0.8 --ty-le-giu 0.9
    python3 tools/co_mau_bien_the.py ca-thuan-tap --n-thuan-tap 12000 --p-d 0.08 --ty-le-nhom 0.3 --hr 1.33
    python3 tools/co_mau_bien_the.py sccs --irr 1.43 --cua-so 45 --quan-sat 450
    python3 tools/co_mau_bien_the.py sinh-thai --rr 1.031 --delta 10 --sd-x 12 --ky-vong 60 --qua-phan-tan 0.02 \
        --r2 0.25
    python3 tools/co_mau_bien_the.py di-truyen --or-moi-alen 1.6 --maf 0.12 --ty-le-chung 3
    python3 tools/co_mau_bien_the.py giai-thua --delta-a 5 --delta-b 5 --sd 22
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from statistics import NormalDist
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_N = NormalDist()

#: Biến thể có bộ tính ↔ hàm kiểm khối `co_mau.tham_so` (dùng ở bien_the_thiet_ke.kiem).
BIEN_THE_CO_BO_TINH = ("stepped_wedge", "single_arm", "mendelian_randomization", "crossover", "interrupted_time_series",
                       "before_after", "repeated_measures", "competing_risks", "propensity_weighting",
                       "pilot_feasibility", "count_outcome", "method_agreement", "case_series", "n_of_1")
#: 16/12/2026: báo cáo ca — bộ tính chỉ kiểm n = 1 và lịch mốc theo dõi (không lực, không độ chính xác)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("case_report",)
#: 16/12/2026: biến thể KẾ THỪA bộ máy (`bien_the_thiet_ke.bo_may`) dùng đúng bộ tính của gốc — cải tiến chất lượng
#: (SQUIRE 2.0) đánh giá bằng chuỗi thời gian ngắt quãng ⇒ bộ tính ITS; `tinh`/`n_toi_thieu` đổi mã về gốc (`_goc`).
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("quality_improvement",)
#: 16/12/2026: nghiên cứu triển khai — kế thừa bộ tính chuỗi thời gian ngắt quãng (`bien_the_thiet_ke.bo_may`)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("implementation",)
#: 16/12/2026: mô phỏng thử nghiệm đích — kế thừa bộ tính IPTW (Austin 2021; `bien_the_thiet_ke.bo_may`)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("target_trial_emulation",)
#: 17/12/2026: dược dịch tễ học người dùng mới – so sánh hoạt chất — kế thừa bộ tính IPTW (Austin 2021)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("pharmacoepi_rwd",)
#: 16/12/2026: đồng thuận Delphi — N phản hồi tối thiểu ở vòng cuối + số người mời (Akins 2005; ACCORD 2024)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("consensus_delphi",)
#: 17/12/2026: ca–thuần tập — cỡ tiểu thuần tập theo lực của Cox có trọng số (Hu 2014; Cai & Zeng 2004)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("case_cohort",)
#: 17/12/2026: chuỗi ca tự đối chứng — số ca theo lực chính xác của kiểm định Wald trên log IRR (Farrington 1995;
#: Whitaker 2006)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("self_controlled_case_series",)
#: 17/12/2026: nghiên cứu sinh thái — số khu vực theo lực Wald của nhị thức âm (Lyles 2007; Hsieh 1998)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("ecological",)
#: 17/12/2026: liên quan di truyền — số ca/chứng theo lực của kiểm định xu hướng Cochran–Armitage trên bảng kiểu gen
#: (Slager & Schaid 2001; Sasieni 1997)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("genetic_association",)
#: 17/12/2026: thử nghiệm giai thừa 2 × 2 — N theo lực của phân tích giai thừa cho từng yếu tố (Montgomery 2003)
BIEN_THE_CO_BO_TINH = BIEN_THE_CO_BO_TINH + ("factorial_rct",)
#: 11/12/2026 (YC-06): n_of_1 có bộ tính (Jiang 2025 + Senn 2019) ⇒ không còn biến thể «rieng» nào chưa có bộ tính.
BIEN_THE_CHUA_CO_BO_TINH: tuple = ()
SO_CUM_TOI_DA = 2000
#: Nguồn của từng bộ tính — G3 chép vào «công thức đã dùng» (04/12/2026).
NGUON_BO_TINH = {"stepped_wedge": "Hussey & Hughes 2007, PMID 16829207", "single_arm": "Simon 1989, PMID 2702835",
                 "mendelian_randomization": "Brion 2013, PMID 24159078", "crossover": "Julious 2004, PMID 15195324",
                 # 05/12/2026: không lồng ngoặc — chuỗi này được bọc thêm một cặp ngoặc ở đề cương nộp
                 "interrupted_time_series": "Turner 2021, PMID 34454418; mô hình Bernal 2017, PMID 27283160",
                 "before_after": "Dupont & Plummer 1990, PMID 2161310; Connor 1987, PMID 3567305",
                 "repeated_measures": "Heo & Leon 2010, PMID 20496206; Heo & Leon 2009, PMID 19153969",
                 "competing_risks": "Latouche 2004, PMID 15490425; Tanaka 2024, PMID 38910129",
                 "propensity_weighting": "Austin 2021, PMID 34510501; Fleiss 1980, PMID 26625475",
                 "count_outcome": "Zhu & Lakkis 2014, PMID 24038204",
                 "method_agreement": "Lu 2016, PMID 27838682",
                 # 08/12/2026 (việc 3 — case_series trọn vòng): cỡ mẫu theo ĐỘ CHÍNH XÁC, KTC Wilson
                 "case_series": "Rothman & Greenland 2018, PMID 29912015; KTC Wilson — Newcombe 1998, PMID 9595616",
                 # 11/12/2026 (YC-06): mô hình hiệu trong chu kỳ (Jiang 2025) + tương tác điều trị × người (Senn 2019)
                 "n_of_1": "Jiang 2025, PMID 40690192; Senn 2019, PMID 28882093",
                 # 16/12/2026: báo cáo ca — n = 1 theo định nghĩa thiết kế
                 "case_report": "CARE 2013, PMID 24228906",
                 # 16/12/2026: đồng thuận Delphi — hội đồng tối thiểu ổn định (Akins 2005) + báo phản hồi từng vòng
                 # (ACCORD 2024 mục R3)
                 "consensus_delphi": "Akins 2005, PMID 16321161; ACCORD 2024, PMID 38261576",
                 # 17/12/2026: ca–thuần tập — lực của Cox có trọng số theo cỡ tiểu thuần tập (công thức (4), (6), L = 1)
                 "case_cohort": "Hu 2014, PMID 24889145; Cai & Zeng 2004, PMID 15606422",
                 # 17/12/2026: chuỗi ca tự đối chứng — hợp lý có điều kiện một biến cố mỗi ca ⇒ nhị thức
                 "self_controlled_case_series": "Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518",
                 # 17/12/2026: nghiên cứu sinh thái — thông tin Fisher kỳ vọng của nhị thức âm, hiệp biến qua 1/(1 − R²)
                 "ecological": "Lyles 2007, PMID 16817148; Hsieh 1998, PMID 9699234",
                 # 17/12/2026: liên quan di truyền — lực của kiểm định xu hướng Armitage KHÔNG giả định Hardy–Weinberg,
                 # phân tích theo kiểu gen (điểm 0, 1, 2)
                 "genetic_association": "Slager & Schaid 2001, PMID 11588398; Sasieni 1997, PMID 9423247",
                 # 17/12/2026: thử nghiệm giai thừa — lực của phân tích giai thừa (at-the-margins), giả định không
                 # tương tác; báo cáo theo CONSORT giai thừa 2023
                 "factorial_rct": "Montgomery 2003, PMID 14633287; Kahan 2023, PMID 38051324",
                 # 15/12/2026 — thí điểm/khả thi: cỡ mẫu theo ĐỘ CHÍNH XÁC của chỉ số khả thi, sàn Teare 2014 khi thí
                 # điểm phải ước lượng độ lệch chuẩn của kết cục liên tục cho thử nghiệm xác định
                 "pilot_feasibility": ("Cocks & Torgerson 2013, PMID 23195919; Teare 2014, PMID 24993581; KTC Wilson — "
                                       "Newcombe 1998, PMID 9595616")}
#: Trước–sau: nguồn theo LOẠI kết cục (G3 chép đúng nguồn của công thức đã chạy, không cả hai).
NGUON_TRUOC_SAU = {"lien_tuc": "Dupont & Plummer 1990, PMID 2161310", "nhi_phan": "Connor 1987, PMID 3567305"}
#: Số nhóm so sánh của N bộ tính trả về. Stepped-wedge chia đều cụm cho S bước: cụm của bước g can thiệp T − g giai đoạn
#: ⇒ U = ΣX_ij = I·T/2 — đúng MỘT NỬA số ô cụm–giai đoạn ở mỗi điều kiện, nên N mỗi điều kiện = N/2 (không ước lượng).
#: Bắt chéo: mỗi người nhận CẢ HAI can thiệp — «nhóm» là hai TRÌNH TỰ (AB/BA), n/2 người mỗi trình tự.
#: ITS: một chuỗi, hai GIAI ĐOẠN không cân bằng — không có nhóm; `n` là số ĐIỂM THỜI GIAN (xem DON_VI).
SO_NHOM = {"stepped_wedge": 2, "single_arm": 1, "mendelian_randomization": 1, "crossover": 2,
           "interrupted_time_series": 1, "before_after": 1, "repeated_measures": 2, "competing_risks": 2,
           "propensity_weighting": 2, "count_outcome": 2, "method_agreement": 1, "case_series": 1,
           # N-of-1: mỗi người nhận CẢ HAI điều kiện ở mọi chu kỳ — không có nhóm phân bổ
           "n_of_1": 1,
           # báo cáo ca: một người bệnh
           "case_report": 1,
           # đồng thuận Delphi: một hội đồng chuyên gia, không có nhóm so sánh
           "consensus_delphi": 1,
           # ca–thuần tập: N là tiểu thuần tập cộng mọi ca ở ngoài, không chia theo phơi nhiễm (xem `phan_bo`)
           "case_cohort": 1,
           # chuỗi ca tự đối chứng: một chuỗi ca, mỗi ca tự đối chứng — không có nhóm so sánh
           "self_controlled_case_series": 1,
           # nghiên cứu sinh thái: một tập khu vực, phơi nhiễm liên tục — không có nhóm so sánh
           "ecological": 1,
           # thí điểm/khả thi: hai nhóm phân bổ ngẫu nhiên 1:1 — chỉ số khả thi ước lượng trên CẢ mẫu
           "pilot_feasibility": 2,
           # thử nghiệm giai thừa 2 × 2: BỐN nhóm điều trị (chứng kép, chỉ A, chỉ B, A + B), N chia đều bốn ô
           "factorial_rct": 4}
#: Đơn vị của `n` mà bộ tính trả — mặc định «nguoi»; G3 KHÔNG bù bỏ cuộc cho điểm thời gian của chuỗi tổng hợp.
DON_VI = {"interrupted_time_series": "diem_thoi_gian", "ecological": "khu_vuc"}
#: 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel): bộ tính quyết định N theo LỰC KIỂM ĐỊNH H0 (Brion 2013: lực phát
#: hiện hiệu ứng nhân quả β) dù mã chuỗi là thiết kế MÔ TẢ (cắt ngang tính theo độ chính xác). G3 giữ khung vượt trội
#: G0 đã khai (không ép «mô tả theo độ chính xác»), SAP §12 ký alpha + power — bản cũ ký «d = ±0,05» của một tỷ lệ
#: hiện mắc không ai ước lượng và chặn ký G4 vì loại giả thuyết G0 ≠ G3. Bộ tính đồng thuận (Lu 2016) vẫn đi khung độ
#: chính xác của chuỗi (G0 mô tả, không giả thuyết).
#: 17/12/2026: nghiên cứu sinh thái (mã chuỗi cắt ngang) — N theo LỰC phát hiện tỷ số tỷ suất giữa khu vực, cùng lẽ.
BO_TINH_THEO_LUC_TREN_CHUOI_MO_TA = frozenset({"mendelian_randomization", "ecological"})
#: 24/12/2026: bộ tính KHÔNG dựa trên lực kiểm định — theo độ chính xác của ước lượng, theo số người còn lại ở vòng
#: cuối, hoặc một người theo định nghĩa của thiết kế. Hồ sơ cỡ mẫu không in α và lực cho các biến thể này.
BO_TINH_KHONG_THEO_LUC = frozenset({"case_report", "case_series", "consensus_delphi", "pilot_feasibility"})
N_SIMON_TOI_DA = 400
N_MR_TOI_DA = 100_000_000
N_BAT_CHEO_TOI_DA = 100_000
N_TRUOC_SAU_TOI_DA = 100_000
N_DO_LAP_TOI_DA = 1_000_000
N_CANH_TRANH_TOI_DA = 10_000_000
#: thuần tập nguồn của ca–thuần tập (Hu 2014 mô phỏng tới 10⁵; sổ đăng ký quốc gia cỡ 10⁷)
N_CA_THUAN_TAP_TOI_DA = 100_000_000
#: số ca phơi nhiễm của chuỗi ca tự đối chứng (dò tuần tự — trần giữ thời gian tính dưới vài giây)
N_SCCS_TOI_DA = 200_000
#: số khu vực của nghiên cứu sinh thái (Việt Nam ~10⁴ xã/phường; thế giới ~10⁶ đơn vị hành chính cấp thấp)
N_SINH_THAI_TOI_DA = 1_000_000
#: số ca của nghiên cứu liên quan di truyền (biến thể hiếm với OR gần 1 cần cỡ ngân hàng sinh học)
N_DI_TRUYEN_TOI_DA = 10_000_000
#: tổng số người của thử nghiệm giai thừa (các thử nghiệm giai thừa lớn nhất ~10⁵ người)
N_GIAI_THUA_TOI_DA = 1_000_000
N_CHUOI_CA_TOI_DA = 100_000
N_CUA_1_TOI_DA = 100_000


def n_sau_du_phong(n_total: int, bo_cuoc: Optional[float], so_nhom: int = 1) -> int:
    """Số người phải tuyển sau khi bù mất theo dõi, luôn là bội của số nhóm (24/12/2026, đọc bài bệnh–chứng ghép cặp).

    Bù trên tổng rồi mới chia nhóm thì bài ghi «784 người (262 ca, mỗi ca 2 chứng)» trong khi 262 × 3 = 786, hay «577
    người (chia đều 289 mỗi nhóm)» trong khi 289 × 2 = 578; bộ ghép cuối chỉ có ca mà không có chứng nên không vào được
    phân tích có điều kiện. Bù và làm tròn lên ở TỪNG nhóm (từng bộ ghép) rồi nhân lại. `so_nhom`: 1 = một nhóm, 2 = hai
    nhóm bằng nhau, 1 + M = bệnh–chứng ghép cặp cá thể 1:M (số bộ ghép × số người mỗi bộ) — lấy từ `boi_so(chia)`."""
    so_nhom = max(1, int(so_nhom or 1))
    return so_nhom * math.ceil(n_total / so_nhom / (1 - (bo_cuoc or 0.0)) - 1e-9)


#: 24/12/2026 — cách N chia ra các nhóm, MỘT nơi quyết định cho câu kết luận và bảng của G3, cổng G3, sơ đồ dự kiến ở hồ
#: sơ dữ liệu G5, G10 và đề cương nộp. Trước đó mỗi nơi tự suy từ `n_total / n_per_group` nên ghi «hai nhóm bằng nhau»
#: cho bài tính với 30% phơi nhiễm, «960 người mỗi nhóm (N tổng = 960)» cho bài di truyền 320 ca và 640 chứng, hai ô
#: 87 + 87 cho thử nghiệm 218 người. Kiểu không chia được ⇒ nơi in chỉ nói tổng, không đoán.
KIEU_CHIA = ("deu", "lech", "bo_ghep", "tu_doi_chung", "trinh_tu", "buoc_thang", "ca_chung", "khong_chia")
#: Mã thiết kế chuỗi không chia người ra hai nhóm so sánh lúc lập cỡ mẫu (tổng quan gộp: N là số người cộng dồn).
MA_MOT_NHOM = frozenset({"cross_sectional", "diagnostic", "prediction", "qualitative", "sr_ma"})
#: Bộ tính nhận tỷ lệ nhóm phơi nhiễm/điều trị (mặc định một nửa).
_KHOA_TY_LE_NHOM = {"competing_risks": "ty_le_nhom", "propensity_weighting": "ty_le_dieu_tri"}
_CHU_SO = {3: "ba", 4: "bốn", 5: "năm", 6: "sáu"}


def theo_luc(ma: Any) -> bool:
    """Bộ tính của biến thể `ma` tính N theo lực kiểm định (khác: theo độ chính xác, theo số người còn lại, theo định
    nghĩa thiết kế)."""
    return _goc(str(ma or "")) not in BO_TINH_KHONG_THEO_LUC


def phan_bo(ma: str, tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Cách chia N mà bộ tính của biến thể `ma` đã dùng: {"kieu": …} kèm `so_nhom`, `ty_le` (phần của nhóm phơi nhiễm
    hoặc điều trị) hay `so_chung` (số chứng mỗi ca)."""
    ma = _goc(ma)
    if ma == "crossover":
        return {"kieu": "trinh_tu", "so_nhom": 2}
    if ma == "stepped_wedge":
        return {"kieu": "buoc_thang"}
    if ma == "case_cohort":
        # 26/12/2026: N là tiểu thuần tập cộng mọi ca ở ngoài, nên tỷ lệ phơi nhiễm của N khác `ty_le_nhom` của cả thuần
        # tập (HR khác 1 thì ca phơi nhiễm nhiều hơn hoặc ít hơn); lời bộ tính đã kể số người của hai phần
        return {"kieu": "khong_chia"}
    if ma == "genetic_association":
        k = _so(tham_so.get("ty_le_chung"))
        return {"kieu": "ca_chung", "so_chung": k if k and k > 0 else 1.0}
    ty_le = None
    if ma in _KHOA_TY_LE_NHOM:
        ty_le = _so(tham_so.get(_KHOA_TY_LE_NHOM[ma]))
    elif ma == "count_outcome":
        theta = _so(tham_so.get("ty_le_phan_bo"))  # θ = n₁/n₀
        ty_le = theta / (1 + theta) if theta and theta > 0 else None
    if ty_le is not None and 0 < ty_le < 1 and abs(ty_le - 0.5) > 1e-9:
        return {"kieu": "lech", "ty_le": ty_le}
    so_nhom = SO_NHOM.get(ma, 1)
    return {"kieu": "deu", "so_nhom": so_nhom} if so_nhom > 1 else {"kieu": "khong_chia"}


def cach_chia(bien_the: Optional[Mapping[str, Any]] = None, ghep_ca_the: Optional[Mapping[str, Any]] = None,
              mot_nhom: bool = False, hai_nhom: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Cách chia N của đề tài: bộ tính biến thể quyết trước, rồi ghép cặp cá thể, rồi một nhóm, rồi tỷ lệ hai nhóm đã
    khai (`hai_nhom` — `run_g3_auto.chia_hai_nhom_khai`), còn lại hai nhóm đều.

    `bien_the`: kết quả bộ tính (`n_toi_thieu`, checkpoint `bien_the_co_mau`) — bản cũ chưa mang `phan_bo` ⇒ không chia
    (chỉ nói tổng). `ghep_ca_the`: {"so_chung" | "so_chung_moi_ca": M, "tu_doi_chung": nhãn} — có nhãn tự đối chứng thì
    mỗi NGƯỜI là một bộ ghép, các dòng đối chứng là cửa sổ thời gian của chính người đó."""
    if isinstance(bien_the, Mapping) and not bien_the.get("loi") and bien_the.get("n"):
        pb = bien_the.get("phan_bo")
        return dict(pb) if isinstance(pb, Mapping) and pb.get("kieu") in KIEU_CHIA else {"kieu": "khong_chia"}
    if isinstance(ghep_ca_the, Mapping):
        m = ghep_ca_the.get("so_chung", ghep_ca_the.get("so_chung_moi_ca"))
        if isinstance(m, int) and m >= 1:
            nhan = ghep_ca_the.get("tu_doi_chung")
            return ({"kieu": "tu_doi_chung", "so_chung": m, "nhan": dict(nhan)} if isinstance(nhan, Mapping) and nhan
                    else {"kieu": "bo_ghep", "so_chung": m})
    if mot_nhom:
        return {"kieu": "khong_chia"}
    return dict(hai_nhom) if hai_nhom else {"kieu": "deu", "so_nhom": 2}


def ty_le_nhom_dau(chia: Optional[Mapping[str, Any]]) -> Optional[float]:
    """Phần người thuộc nhóm phơi nhiễm, can thiệp hoặc ca khi hai nhóm lệch nhau ngay trong kế hoạch; None khi hai nhóm
    bằng nhau hoặc thiết kế không chia nhóm. Công thức hai nhóm của G3 đọc số này (26/12/2026)."""
    chia = chia if isinstance(chia, Mapping) else {}
    if chia.get("kieu") == "lech":
        return float(chia["ty_le"])
    return 1 / (1 + float(chia["so_chung"])) if chia.get("kieu") == "ca_chung" else None


def tham_so_chia(chia: Optional[Mapping[str, Any]], design_code: str) -> Optional[tuple]:
    """(nhãn, giá trị) của tỷ lệ hai nhóm lệch nhau ở bảng thông số đầu vào G3; None khi hai nhóm bằng nhau."""
    if ty_le_nhom_dau(chia) is None:
        return None
    if chia["kieu"] == "ca_chung":
        return "Số chứng cho mỗi ca", _vs(float(chia["so_chung"]))
    if chia.get("phan_bo"):
        return "Tỷ lệ phân bổ can thiệp:chứng", ":".join(str(x) for x in chia["phan_bo"])
    return f"Tỷ lệ người thuộc {ten_hai_nhom(design_code)[0]}", phan_tram(float(chia["ty_le"]))


def ve_nhom_lech(chia: Optional[Mapping[str, Any]], design_code: str) -> str:
    """Vế nói hai nhóm lệch nhau bao nhiêu trong câu công thức; rỗng khi hai nhóm bằng nhau."""
    if ty_le_nhom_dau(chia) is None:
        return ""
    if chia["kieu"] == "ca_chung":
        return f"{_vs(float(chia['so_chung']))} chứng cho mỗi ca"
    if chia.get("phan_bo"):
        return "phân bổ can thiệp:chứng là " + ":".join(str(x) for x in chia["phan_bo"])
    return f"{phan_tram(float(chia['ty_le']))} người thuộc {ten_hai_nhom(design_code)[0]}"


def chia_cua_checkpoint(g3: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Cách chia ghi ở `G3_checkpoint.json` (`chia_nhom`); checkpoint sinh trước 24/12/2026 thì suy từ khối biến thể,
    khối ghép cặp và chỗ `n_per_group` bằng `n_total` (thiết kế một nhóm)."""
    g3 = g3 if isinstance(g3, Mapping) else {}
    c = g3.get("chia_nhom")
    if isinstance(c, Mapping) and c.get("kieu") in KIEU_CHIA:
        return dict(c)
    return cach_chia(g3.get("bien_the_co_mau"), g3.get("ghep_ca_the"),
                     mot_nhom=g3.get("design_code") in MA_MOT_NHOM
                     or bool(g3.get("n_total")) and g3.get("n_per_group") == g3.get("n_total"))


def boi_so(chia: Mapping[str, Any]) -> int:
    """N sau dự phòng phải là bội của số này để chia tròn người: số nhóm đều, hoặc số người trong một bộ ghép."""
    kieu, m = chia.get("kieu"), chia.get("so_chung")
    if kieu in ("deu", "trinh_tu"):
        return int(chia.get("so_nhom") or 1)
    if kieu == "bo_ghep" or (kieu == "ca_chung" and m and float(m).is_integer()):
        return 1 + int(m or 0)
    if chia.get("phan_bo"):  # thử nghiệm phân bổ 2:1 ⇒ mỗi vòng phân bổ 3 người
        return sum(int(x) for x in chia["phan_bo"])
    return 1


def ve_lam_tron(chia: Mapping[str, Any]) -> str:
    """Vế «cho …» của câu làm tròn N lên bội số `boi_so` (26/12/2026: phân bổ 2:1 từng ghi «cho chia đều 3 nhóm»)."""
    if chia.get("phan_bo"):
        return "chia đúng tỷ lệ phân bổ " + ":".join(str(x) for x in chia["phan_bo"])
    if chia.get("kieu") in ("bo_ghep", "ca_chung"):
        return f"đủ {_vs(float(chia['so_chung']))} chứng cho mỗi ca"
    return f"chia đều {boi_so(chia)} nhóm"


def so_tung_nhom(chia: Mapping[str, Any], n: int) -> Optional[List[int]]:
    """Số người TỪNG nhóm khi tổng là `n` (cộng lại luôn bằng `n`); None khi thiết kế không chia người ra nhóm so sánh.
    Thứ tự: nhóm phơi nhiễm/can thiệp/ca trước."""
    kieu = chia.get("kieu")
    if not isinstance(n, int) or n <= 0:
        return None
    if kieu in ("deu", "trinh_tu"):
        k = int(chia.get("so_nhom") or 2)
        return [n // k + (1 if i < n % k else 0) for i in range(k)]
    if kieu == "lech":
        dau = round(float(chia["ty_le"]) * n)
    elif kieu in ("bo_ghep", "ca_chung"):
        dau = round(n / (1 + float(chia["so_chung"])))
    else:
        return None
    return [dau, n - dau]


def n_moi_nhom(chia: Mapping[str, Any], n: int) -> Optional[int]:
    """Số ghi ở `n_per_group` của checkpoint: người mỗi nhóm hay mỗi trình tự (làm tròn lên), số ca khi ghép bộ, số
    người quan sát ở mỗi điều kiện khi bậc thang (thiết kế chuẩn: đúng một nửa số ô cụm × giai đoạn), bằng N khi không
    chia.
    None khi hai nhóm lệch nhau ngay trong kế hoạch: một con số «mỗi nhóm» ở đó là sai, đọc `so_tung_nhom`."""
    kieu = chia.get("kieu")
    if kieu in ("deu", "trinh_tu", "bo_ghep"):
        return -(-n // boi_so(chia))
    if kieu == "buoc_thang":
        return -(-n // 2)
    return None if kieu in ("lech", "ca_chung") else n


def ten_hai_nhom(design_code: str) -> tuple:
    """Tên hai nhóm so sánh theo mã thiết kế chuỗi, nhóm phơi nhiễm/can thiệp/ca trước."""
    return {"rct": ("nhóm can thiệp", "nhóm chứng"), "case_control": ("nhóm ca bệnh", "nhóm chứng")}.get(
        design_code, ("nhóm phơi nhiễm", "nhóm không phơi nhiễm"))


def phan_tram(x: float) -> str:
    """Tỷ lệ 0–1 viết thành phần trăm, bỏ phần lẻ khi tròn: 0,29 ⇒ «29%», 0,352 ⇒ «35,2%». Không dùng `int(x * 100)`:
    0,29 × 100 = 28,999… nên in thành 28%."""
    return _pt(x, 0 if abs(100 * x - round(100 * x)) < 1e-9 else 1)


def _hoa(chu: str) -> str:
    return chu[:1].upper() + chu[1:]


def hang_bang_chia(chia: Mapping[str, Any], n: int, design_code: str) -> List[tuple]:
    """(nhãn, số) của các hàng nói N chia ra sao trong bảng kết quả G3; rỗng khi thiết kế không chia nhóm."""
    kieu, so = chia.get("kieu"), so_tung_nhom(chia, n)
    if kieu == "deu":
        return [("N mỗi nhóm" + (f" ({len(so)} nhóm)" if len(so) > 2 else ""), so[0])]
    if kieu == "trinh_tu":
        return [("N mỗi trình tự", so[0])]
    if kieu == "lech":
        a, b = ten_hai_nhom(design_code)
        t = float(chia["ty_le"])
        return [(f"{_hoa(a)} ({phan_tram(t)})", so[0]), (f"{_hoa(b)} ({phan_tram(1 - t)})", so[1])]
    if kieu == "bo_ghep":
        return [("Số ca", so[0]), (f"Số chứng ({int(chia['so_chung'])} chứng mỗi ca)", so[1])]
    if kieu == "ca_chung":
        return [("Số ca", so[0]), ("Số chứng", so[1])]
    if kieu == "tu_doi_chung":
        nh, m = chia["nhan"], int(chia["so_chung"])
        return [(f"Số {nh['dong']} (1 {nh['ca']} và {m} {nh['chung']} mỗi người)", n * (1 + m))]
    if kieu == "buoc_thang":
        return [("Số người quan sát ở mỗi điều kiện", n_moi_nhom(chia, n))]
    return []


def cau_chia(chia: Mapping[str, Any], n: int, design_code: str) -> str:
    """Vế trong ngoặc sau tổng N: chia ra sao. Rỗng khi thiết kế không chia nhóm."""
    kieu, so = chia.get("kieu"), so_tung_nhom(chia, n)
    if kieu == "deu":
        if len(so) > 2:
            return f"chia đều {_nghin(so[0])} mỗi nhóm, {_CHU_SO.get(len(so), len(so))} nhóm"
        dau = "tính theo hai nhóm bằng nhau, " if design_code == "cohort" else "chia đều "
        return f"{dau}{_nghin(so[0])} mỗi nhóm"
    if kieu == "trinh_tu":
        return f"chia đều {_nghin(so[0])} mỗi trình tự"
    if kieu == "lech" and chia.get("phan_bo"):
        a, b = ten_hai_nhom(design_code)
        return f"{ve_nhom_lech(chia, design_code)}, {_nghin(so[0])} người ở {a} và {_nghin(so[1])} người ở {b}"
    if kieu == "lech":
        ty_le = phan_tram(float(chia["ty_le"]))
        return f"tính với {ty_le} thuộc {ten_hai_nhom(design_code)[0]}, khoảng {_nghin(so[0])} người"
    if kieu == "bo_ghep":
        return f"{_nghin(so[0])} ca, mỗi ca {int(chia['so_chung'])} chứng"
    if kieu == "ca_chung":
        return f"{_nghin(so[0])} ca và {_nghin(so[1])} chứng"
    if kieu == "tu_doi_chung":
        nh, m = chia["nhan"], int(chia["so_chung"])
        return f"mỗi người một {nh['ca']} và {m} {nh['chung']}, tổng {_nghin(n * (1 + m))} {nh['dong']}"
    if kieu == "buoc_thang":
        return "mọi cụm lần lượt nhận cả hai điều kiện"
    return ""


def cau_tung_nhom(chia: Mapping[str, Any], n: int, design_code: str) -> str:
    """Số người từng nhóm khi tổng là `n`, đứng trong ngoặc sau N của bài báo (26/12/2026 — CONSORT 2025, bản giải thích
    mục 16a: cỡ mẫu đích của mỗi nhóm so sánh); rỗng khi thiết kế không chia nhóm. Tỷ lệ hai nhóm đã có ở lời công thức
    nên không nhắc lại."""
    kieu, so = chia.get("kieu"), so_tung_nhom(chia, n)
    if not so:
        return ""
    if kieu in ("deu", "trinh_tu"):
        return (f"{'' if len(set(so)) == 1 else 'khoảng '}{_nghin(so[0])} người mỗi "
                + ("nhóm" if kieu == "deu" else "trình tự")
                + (f", {_CHU_SO.get(len(so), len(so))} nhóm" if len(so) > 2 else ""))
    if kieu in ("bo_ghep", "ca_chung"):
        return f"{_nghin(so[0])} ca và {_nghin(so[1])} chứng"
    a, b = ten_hai_nhom(design_code)
    if chia.get("phan_bo"):
        return f"{_nghin(so[0])} người ở {a} và {_nghin(so[1])} người ở {b}"
    return f"khoảng {_nghin(so[0])} người thuộc {a}"


def cau_can(chia: Mapping[str, Any], n: int, design_code: str, don_vi: str = "người") -> str:
    """Câu «cần …» của khối cỡ mẫu dán vào đề cương: số trước dự phòng, nói đúng cách chia."""
    kieu, so = chia.get("kieu"), so_tung_nhom(chia, n)
    if kieu == "deu":
        them = f", {_CHU_SO.get(len(so), len(so))} nhóm" if len(so) > 2 else ""
        return f"cần {_nghin(so[0])} {don_vi} mỗi nhóm{them} (N tổng = {_nghin(n)})."
    if kieu == "trinh_tu":
        return f"cần {_nghin(so[0])} {don_vi} mỗi trình tự (N tổng = {_nghin(n)})."
    if kieu == "bo_ghep":
        return (f"cần {_nghin(so[0])} bộ ghép, mỗi bộ 1 ca và {int(chia['so_chung'])} chứng (N tổng = {_nghin(n)}).")
    ve = cau_chia(chia, n, design_code)
    return f"cần {_nghin(n)} {don_vi}" + (f" ({ve})." if ve else ".")


# ───────────────────────── câu công thức của G3 viết cho người đọc ─────────────────────────
#: chuỗi công thức không kém hơn của G3: tên tham số lệnh («p_test», «margin», «higher_better») không phải chữ
#: của bài báo
_CONG_THUC_NI_RE = re.compile(
    r"^Non-inferiority two-proportion \(one-sided, Wald\): p_test=(\d+[.,]\d+), p_control=(\d+[.,]\d+), "
    r"margin=(\d+[.,]\d+), chiều kết cục=(higher|lower)_better(?: \([^)]*\))?, zα\(một phía\)=\d+[.,]\d+\.?")


def _cong_thuc_ni(m: "re.Match[str]") -> str:
    a, b, bien = (x.replace(".", ",") for x in m.groups()[:3])
    return (f"công thức không kém hơn cho hai tỷ lệ (xấp xỉ chuẩn, một phía), tỷ lệ kỳ vọng {a} ở nhóm can thiệp và "
            f"{b} ở nhóm chứng, biên không kém hơn {bien}, "
            f"tỷ lệ {'cao' if m[4] == 'higher' else 'thấp'} hơn là tốt hơn")


def cong_thuc_viet(f: str) -> str:
    """Câu `formula_used` của G3 viết thành chữ của đề cương và bài báo: tên công thức tiếng Việt, không tên tham số
    lệnh, không ký hiệu ghi chép. Một nguồn cho khối dán đề cương (G3), đề cương nộp và bản thảo (G7): trước 24/12/2026
    chỉ G7 dịch nên khối dán của G3 vẫn in «Two-proportion (rct, RR=1,46 → …≈0,70 vs …=0,48)». Lời dặn «[CẦN …]» do nơi
    gọi xử."""
    s = _CONG_THUC_NI_RE.sub(_cong_thuc_ni, str(f or ""))
    s = re.sub(r"^Two-proportion \([a-z_-]+, ", "công thức so sánh hai tỷ lệ (", s).replace(" vs ", " so với ")
    s = re.sub(r"^Two-proportion z-test: p1=([\d.,]+\d), p2=([\d.,]+\d)(?:(; [^.]*)\.)?",
               lambda m: f"công thức so sánh hai tỷ lệ (kiểm định z), tỷ lệ kỳ vọng {m[1]} và {m[2]}{m[3] or ''}.", s)
    s = re.sub(r"^Two-sample continuous \(([^()]*)\): n=2×\(SD/MD\)²×\(zα/2\+zβ\)² với MD=([\d.,-]+\d), SD=([\d.,]+\d)",
               r"công thức so sánh hai trung bình (\1), n = 2 × (SD/MD)² × (zα/2 + zβ)² với MD = \2, SD = \3", s)
    # «OR=1,84 → tỷ lệ phơi nhiễm ca≈0,25 so với chứng=0,15» là ghi chép của bộ tính, không phải câu văn
    s = re.sub(r"\b(OR|RR|HR)=([\d.,]+\d) → (tỷ lệ [^≈=()]*?)\s+(ca|phơi nhiễm|can thiệp)≈([\d.,]+\d) so với "
               r"([^=()]+?)=([\d.,]+\d)",
               lambda m: f"{m[1]} = {m[2]}; {m[3]} khoảng {m[5]} ở nhóm {m[4]} và {m[7]} ở nhóm "
                         + m[6].split("/")[0], s)  # «chứng/không can thiệp» của bộ tính là nhóm chứng
    # 26/12/2026: «= 425 biến cố → N=4250, N = 4723 người» nêu N hai lần, lần đầu bằng ký hiệu ghi chép
    s = re.sub(r"^Schoenfeld log-rank(.*?): d = (.+? biến cố) → N=(\d+)",
               lambda m: f"phương pháp Schoenfeld cho kiểm định log-rank{m[1]}: cần d = {m[2]}, tương ứng "
                         f"{_nghin(int(m[3]))} người", s)
    for mau, thay in ((r"^Cỡ mẫu ước lượng ", "công thức ước lượng "),
                      (r"^Cỡ thông tin cần thiết ", "cỡ thông tin cần thiết "),
                      (r"^Ca bắt chéo, ", "công thức cho thiết kế ca bắt chéo, "),
                      (r"^Bệnh–chứng ghép cặp ", "công thức cho bệnh–chứng ghép cặp ")):
        s = re.sub(mau, thay, s)
    return s


def _vn(x: float, le: int) -> str:
    """Số thập phân theo văn bản tiếng Việt (dấu phẩy). Mô tả của bộ tính đi thẳng vào SAP §18, A4 và đề cương —
    04/12/2026 kịch bản trọn vòng bậc thang bắt «lực 82.5%» ở SAP (chốt «điền sai kiểu» Q4)."""
    return f"{x:.{le}f}".replace(".", ",")


def _pt(x: float, le: int = 1) -> str:
    return _vn(100 * x, le) + "%"


def _nghin(n: int) -> str:
    """Số nguyên từ 5 chữ số nhóm nghìn bằng dấu chấm (quy ước K11): 38.852."""
    return f"{n:,}".replace(",", ".") if abs(n) >= 10000 else str(n)


def _vs(x: float) -> str:
    """Số ngắn gọn (α, β…) — giữ đủ chữ số có nghĩa: 0,05 · 0,025."""
    return f"{x:g}".replace(".", ",")


def _vs_dau(x: float, chu_so: int = 4) -> str:
    """Như `_vs` (làm tròn `chu_so` chữ số thập phân) nhưng số âm viết bằng dấu trừ «−», không gạch nối."""
    v = _vs(round(x, chu_so))
    return "−" + v[1:] if v.startswith("-") else v


# ───────────────────────────────────────────────────────────────────────────── stepped-wedge (Hussey & Hughes 2007)
def _ma_tran_x(so_cum: int, so_buoc: int) -> List[List[int]]:
    """X_ij = 1 khi cụm i đã chuyển sang can thiệp ở giai đoạn j. Giai đoạn 0: mọi cụm là chứng; nhóm g (1..so_buoc)
    chuyển ở giai đoạn g; số cụm chia đều cho các bước."""
    moi_buoc = so_cum // so_buoc
    return [[1 if j >= 1 + i // moi_buoc else 0 for j in range(so_buoc + 1)] for i in range(so_cum)]


def phuong_sai_stepped_wedge(so_cum: int, so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float) -> float:
    """Var(θ̂) theo Hussey & Hughes 2007 (công thức dạng đóng ở docstring mô-đun)."""
    if so_buoc < 1 or so_cum < so_buoc or so_cum % so_buoc:
        raise ValueError(f"so_cum={so_cum} phải là bội dương của so_buoc={so_buoc} (chia đều cụm cho các bước)")
    if not (n_moi_cum_ky > 0 and sd > 0 and 0 <= icc < 1):
        raise ValueError("cần n_moi_cum_ky > 0, sd > 0, 0 ≤ icc < 1")
    x = _ma_tran_x(so_cum, so_buoc)
    t = so_buoc + 1
    i_ = so_cum
    sigma2 = (1 - icc) * sd * sd / n_moi_cum_ky
    tau2 = icc * sd * sd
    u = sum(map(sum, x))
    w = sum(sum(x[i][j] for i in range(i_)) ** 2 for j in range(t))
    v = sum(sum(hang) ** 2 for hang in x)
    mau = (i_ * u - w) * sigma2 + (u * u + i_ * t * u - t * w - i_ * v) * tau2
    return i_ * sigma2 * (sigma2 + t * tau2) / mau


def luc_stepped_wedge(so_cum: int, so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float, hieu_ung: float,
                      alpha: float = 0.05) -> float:
    """Lực hai phía của thử nghiệm stepped-wedge (Hussey & Hughes 2007)."""
    se = math.sqrt(phuong_sai_stepped_wedge(so_cum, so_buoc, n_moi_cum_ky, icc, sd))
    return _N.cdf(abs(hieu_ung) / se - _N.inv_cdf(1 - alpha / 2))


def so_cum_stepped_wedge(so_buoc: int, n_moi_cum_ky: float, icc: float, sd: float, hieu_ung: float,
                         alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """Số cụm NHỎ NHẤT (bội của số bước) đạt lực mong muốn. Không đạt trong SO_CUM_TOI_DA ⇒ ValueError."""
    for so_cum in range(so_buoc, SO_CUM_TOI_DA + 1, so_buoc):
        p = luc_stepped_wedge(so_cum, so_buoc, n_moi_cum_ky, icc, sd, hieu_ung, alpha)
        if p >= luc:
            return {"so_cum": so_cum, "so_buoc": so_buoc, "so_giai_doan": so_buoc + 1, "luc": p,
                    "tong_nguoi": round(so_cum * (so_buoc + 1) * n_moi_cum_ky)}
    raise ValueError(f"không đạt lực {_pt(luc, 0)} với ≤ {SO_CUM_TOI_DA} cụm — xem lại hiệu ứng/ICC/số người mỗi cụm")


# ───────────────────────────────────────────────────────────────────────────── Simon hai giai đoạn (Simon 1989)
def _pmf(n: int, p: float) -> List[float]:
    return [math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def _cdf(pmf: List[float]) -> List[float]:
    ra, s = [], 0.0
    for x in pmf:
        s += x
        ra.append(min(s, 1.0))
    return ra


def _n_mot_giai_doan(p0: float, p1: float, alpha: float, beta: float) -> int:
    za, zb = _N.inv_cdf(1 - alpha), _N.inv_cdf(1 - beta)
    return math.ceil(((za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2)


def simon_hai_giai_doan(p0: float, p1: float, alpha: float = 0.05, beta: float = 0.20,
                        n_toi_da: Optional[int] = None) -> Dict[str, Dict[str, Any]]:
    """{"toi_uu": thiết kế, "minimax": thiết kế}; mỗi thiết kế {r1, n1, r, n, en_p0, pet_p0, alpha_thuc, luc_thuc}.

    Tìm chính xác: với mỗi (n, n1, r1), r nhỏ nhất thoả P(đi tiếp | p0) ≤ α (giảm dần theo r — tìm nhị phân); lực cũng
    giảm theo r nên r nhỏ nhất đó là ứng viên duy nhất cần kiểm lực."""
    if not (0 < p0 < p1 < 1):
        raise ValueError("cần 0 < p0 < p1 < 1")
    if not (0 < alpha < 0.5 and 0 < beta < 0.5):
        raise ValueError("cần 0 < alpha, beta < 0,5")
    n1_mot = _n_mot_giai_doan(p0, p1, alpha, beta)
    n_toi_da = min(N_SIMON_TOI_DA, n_toi_da or max(2 * n1_mot, n1_mot + 15))
    pmf0 = [_pmf(m, p0) for m in range(n_toi_da + 1)]
    pmf1 = [_pmf(m, p1) for m in range(n_toi_da + 1)]
    cdf0 = [_cdf(x) for x in pmf0]
    cdf1 = [_cdf(x) for x in pmf1]

    def _di_tiep(pmf, cdf, n1: int, r1: int, n2: int, r: int) -> float:
        # P(X1 > r1 và X1 + X2 > r)
        s = 0.0
        for x1 in range(r1 + 1, n1 + 1):
            k = r - x1
            s += pmf[n1][x1] * (1.0 if k < 0 else 0.0 if k >= n2 else 1.0 - cdf[n2][k])
        return s

    toi_uu: Optional[Dict[str, Any]] = None
    minimax: Optional[Dict[str, Any]] = None
    for n in range(2, n_toi_da + 1):
        for n1 in range(1, n):
            n2 = n - n1
            for r1 in range(0, n1):
                pet0 = cdf0[n1][r1]
                en0 = n1 + (1 - pet0) * n2
                if toi_uu is not None and minimax is not None and en0 >= toi_uu["en_p0"]:
                    continue  # không thể tốt hơn tối ưu; minimax đã chốt ở n nhỏ hơn
                lo, hi = r1, n - 1
                if _di_tiep(pmf0, cdf0, n1, r1, n2, hi) > alpha:
                    continue
                while lo < hi:
                    mid = (lo + hi) // 2
                    if _di_tiep(pmf0, cdf0, n1, r1, n2, mid) <= alpha:
                        hi = mid
                    else:
                        lo = mid + 1
                luc_thuc = _di_tiep(pmf1, cdf1, n1, r1, n2, lo)
                if luc_thuc < 1 - beta:
                    continue
                tk = {"r1": r1, "n1": n1, "r": lo, "n": n, "en_p0": en0, "pet_p0": pet0,
                      "alpha_thuc": _di_tiep(pmf0, cdf0, n1, r1, n2, lo), "luc_thuc": luc_thuc}
                if toi_uu is None or (en0, n) < (toi_uu["en_p0"], toi_uu["n"]):
                    toi_uu = tk
                if minimax is None or (n == minimax["n"] and en0 < minimax["en_p0"]):
                    minimax = tk
    if toi_uu is None or minimax is None:
        raise ValueError(f"không tìm được thiết kế với n ≤ {n_toi_da}")
    return {"toi_uu": toi_uu, "minimax": minimax}


def mo_ta_simon(tk: Mapping[str, Any]) -> str:
    return (f"{tk['r1']}/{tk['n1']} → {tk['r']}/{tk['n']} (EN(p0) = {_vn(tk['en_p0'], 1)}; PET(p0) = "
            f"{_vn(tk['pet_p0'], 2)}; α thực = {_vn(tk['alpha_thuc'], 3)}; lực thực = {_vn(tk['luc_thuc'], 3)})")


# ───────────────────────────────────────────────────────────────────────────── ngẫu nhiên Mendel (Brion 2013)
def ncp_mr(n: float, r2_xz: float, beta_yx: float, var_x: float = 1.0, var_y: float = 1.0,
           beta_ols: Optional[float] = None) -> float:
    """NCP của kiểm định b_2SLS = 0 — phương trình (3) Brion 2013 (xem docstring mô-đun). β_OLS mặc định = β_yx
    (không nhiễu XY); biến chuẩn hoá ⇒ σx² = σy² = 1 và NCP = n·ρ²·β²/(1 − β²)."""
    bo = beta_yx if beta_ols is None else beta_ols
    if n <= 0:
        raise ValueError("n phải > 0")
    if not 0 < r2_xz < 1:
        raise ValueError("ρ² (r2_xz) phải trong (0, 1)")
    if var_x <= 0 or var_y <= 0:
        raise ValueError("phương sai X, Y phải > 0")
    mau = var_y - var_x * beta_yx * (2 * bo - beta_yx)
    if mau <= 0:
        raise ValueError("σy² − σx²·β_yx·(2β_OLS − β_yx) phải > 0 — tham số không nhất quán (phần phương sai Y do X "
                         "giải thích vượt σy²)")
    return n * r2_xz * var_x * (beta_yx + (bo - beta_yx) * var_x / (n * r2_xz)) ** 2 / mau


def luc_mr(n: float, r2_xz: float, beta_yx: float, alpha: float = 0.05, var_x: float = 1.0, var_y: float = 1.0,
           beta_ols: Optional[float] = None) -> float:
    """Phương trình (1) Brion 2013: lực = P(χ'²₁(NCP) > χ²₁,₁₋α) — hai phía."""
    if not 0 < alpha < 1:
        raise ValueError("alpha phải trong (0, 1)")
    goc = math.sqrt(ncp_mr(n, r2_xz, beta_yx, var_x, var_y, beta_ols))
    z = _N.inv_cdf(1 - alpha / 2)
    return _N.cdf(goc - z) + _N.cdf(-goc - z)


def co_mau_mr(r2_xz: float, beta_yx: float, alpha: float = 0.05, luc: float = 0.80, var_x: float = 1.0,
              var_y: float = 1.0, beta_ols: Optional[float] = None) -> Dict[str, Any]:
    """Cỡ mẫu nhỏ nhất đạt lực mục tiêu. Có nhiễu XY (β_OLS ≠ β_yx), NCP chỉ TĂNG theo n khi n ≥ |c/β_yx| với
    c = (β_OLS − β_yx)·σx²/ρ² — dưới ngưỡng đó «lực» đến từ độ chệch 2SLS về phía OLS, không phải hiệu ứng nhân quả ⇒
    chỉ tìm trong vùng đơn điệu."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    if beta_yx == 0:
        raise ValueError("β_yx = 0 — không có hiệu ứng nhân quả để phát hiện")
    bo = beta_yx if beta_ols is None else beta_ols
    c = abs((bo - beta_yx) * var_x / r2_xz)
    lo = max(2, math.ceil(c / abs(beta_yx)))

    def _luc(n: int) -> float:
        return luc_mr(n, r2_xz, beta_yx, alpha, var_x, var_y, beta_ols)

    if _luc(lo) >= luc:
        n = lo
    else:
        hi = min(lo * 2, N_MR_TOI_DA)
        while _luc(hi) < luc:
            if hi >= N_MR_TOI_DA:
                raise ValueError(f"cần > {N_MR_TOI_DA:,} người — công cụ quá yếu hoặc hiệu ứng quá nhỏ")
            hi = min(hi * 2, N_MR_TOI_DA)
        while hi - lo > 1:
            giua = (lo + hi) // 2
            if _luc(giua) >= luc:
                hi = giua
            else:
                lo = giua
        n = hi
    return {"n": n, "luc": _luc(n), "ncp": ncp_mr(n, r2_xz, beta_yx, var_x, var_y, beta_ols),
            "n_don_dieu": max(2, math.ceil(c / abs(beta_yx)))}


# ───────────────────────────────────────────────────────────────────────────── bắt chéo 2×2 (Julious 2004)
def luc_bat_cheo(n: int, sd_trong: float, hieu_ung: float, alpha: float = 0.05) -> float:
    """Lực hai phía của thử nghiệm bắt chéo 2×2 cân bằng với `n` người (n/2 mỗi trình tự): t không trung tâm, bậc tự do
    n − 2, NCP = |Δ| / √(2σw²/n). ImportError khi thiếu scipy (người gọi đổi thành ⚪)."""
    from scipy import stats  # noqa: PLC0415 — nạp trễ: bộ tính khác không cần scipy

    if int(n) != n or n < 4 or n % 2:
        raise ValueError("n phải là số nguyên chẵn ≥ 4 (hai trình tự cân bằng)")
    if sd_trong <= 0 or hieu_ung == 0 or not 0 < alpha < 1:
        raise ValueError("sd_trong phải > 0, hieu_ung ≠ 0 và 0 < alpha < 1")
    df = int(n) - 2
    ncp = abs(hieu_ung) / math.sqrt(2 * sd_trong ** 2 / n)
    tc = float(stats.t.ppf(1 - alpha / 2, df))
    return float(stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp))


def co_mau_bat_cheo(sd_trong: float, hieu_ung: float, alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """n chẵn NHỎ NHẤT đạt lực: bắt đầu dưới điểm xấp xỉ chuẩn 2·(z₁₋α/₂ + z₁₋β)²·σw²/Δ² rồi tăng từng 2 (lực đơn điệu
    tăng theo n)."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    if sd_trong <= 0 or hieu_ung == 0:  # chặn TRƯỚC phép chia (ZeroDivisionError lọt qua `except ValueError` của tinh)
        raise ValueError("sd_trong phải > 0 và hieu_ung ≠ 0")
    xap_xi = 2 * (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 * sd_trong ** 2 / hieu_ung ** 2
    n = max(4, 2 * (int(xap_xi) // 2) - 4)
    while luc_bat_cheo(n, sd_trong, hieu_ung, alpha) < luc:
        n += 2
        if n > N_BAT_CHEO_TOI_DA:
            raise ValueError(f"cỡ mẫu vượt {N_BAT_CHEO_TOI_DA} — kiểm lại hiệu ứng/độ lệch chuẩn trong người")
    return {"n": n, "moi_trinh_tu": n // 2, "luc": luc_bat_cheo(n, sd_trong, hieu_ung, alpha)}


# ───────────────────────────────────────────────────────────── trước–sau ghép cặp (Dupont & Plummer 1990; Connor 1987)
def sd_hieu_tu_tuong_quan(sd: float, tuong_quan: float) -> float:
    """σ_d của hiệu (sau − trước) khi hai lần đo cùng độ lệch chuẩn σ và tương quan ρ: Var(Y₂ − Y₁) = 2σ²(1 − ρ)."""
    if sd <= 0 or not -1 < tuong_quan < 1:
        raise ValueError("sd phải > 0 và −1 < tuong_quan < 1")
    return sd * math.sqrt(2 * (1 - tuong_quan))


def luc_truoc_sau_lien_tuc(n: int, sd_hieu: float, hieu_ung: float, alpha: float = 0.05) -> float:
    """Lực hai phía của phép thử t ghép cặp với `n` người (mỗi người hai lần đo): t không trung tâm, bậc tự do n − 1,
    NCP = |Δ| / (σ_d/√n). ImportError khi thiếu scipy (người gọi đổi thành ⚪)."""
    from scipy import stats  # noqa: PLC0415 — nạp trễ: bộ tính khác không cần scipy

    if int(n) != n or n < 2:
        raise ValueError("n phải là số nguyên ≥ 2")
    if sd_hieu <= 0 or hieu_ung == 0 or not 0 < alpha < 1:
        raise ValueError("sd_hieu phải > 0, hieu_ung ≠ 0 và 0 < alpha < 1")
    df = int(n) - 1
    ncp = abs(hieu_ung) / (sd_hieu / math.sqrt(n))
    tc = float(stats.t.ppf(1 - alpha / 2, df))
    return float(stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp))


def co_mau_truoc_sau_lien_tuc(sd_hieu: float, hieu_ung: float, alpha: float = 0.05,
                              luc: float = 0.80) -> Dict[str, Any]:
    """n NHỎ NHẤT đạt lực: bắt đầu dưới điểm xấp xỉ chuẩn (z₁₋α/₂ + z₁₋β)²·σ_d²/Δ² rồi tăng từng 1 (lực đơn điệu tăng
    theo n)."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    if sd_hieu <= 0 or hieu_ung == 0:  # chặn TRƯỚC phép chia
        raise ValueError("sd_hieu phải > 0 và hieu_ung ≠ 0")
    xap_xi = ((_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) * sd_hieu / hieu_ung) ** 2
    n = max(2, int(xap_xi) - 2)
    while luc_truoc_sau_lien_tuc(n, sd_hieu, hieu_ung, alpha) < luc:
        n += 1
        if n > N_TRUOC_SAU_TOI_DA:
            raise ValueError(f"cỡ mẫu vượt {N_TRUOC_SAU_TOI_DA} — kiểm lại hiệu ứng/độ lệch chuẩn của hiệu")
    return {"n": n, "luc": luc_truoc_sau_lien_tuc(n, sd_hieu, hieu_ung, alpha), "sd_hieu": sd_hieu}


def _kiem_cap_bat_tuong_hop(p_chi_sau: float, p_chi_truoc: float) -> tuple:
    """(ψ, δ) sau khi kiểm: hai tỷ lệ trong [0, 1], tổng trong (0, 1], khác nhau, ψ − δ² > 0."""
    if not (0 <= p_chi_sau <= 1 and 0 <= p_chi_truoc <= 1 and 0 < p_chi_sau + p_chi_truoc <= 1):
        raise ValueError("p_chi_sau, p_chi_truoc phải trong [0, 1] và tổng (tỷ lệ cặp bất tương hợp) trong (0, 1]")
    psi, delta = p_chi_sau + p_chi_truoc, p_chi_sau - p_chi_truoc
    if delta == 0:
        raise ValueError("p_chi_sau = p_chi_truoc — không có thay đổi để phát hiện")
    if psi - delta * delta <= 0:
        raise ValueError("ψ − δ² = 0 (mọi cặp bất tương hợp cùng một chiều và chiếm toàn bộ mẫu) — công thức Connor "
                         "không xác định")
    return psi, delta


def luc_truoc_sau_nhi_phan(n: int, p_chi_sau: float, p_chi_truoc: float, alpha: float = 0.05) -> float:
    """Lực hai phía của phép thử McNemar với `n` cặp (Connor 1987): Φ([√n·|δ| − z₁₋α/₂·√ψ] / √(ψ − δ²))."""
    if int(n) != n or n < 1 or not 0 < alpha < 1:
        raise ValueError("n phải là số nguyên ≥ 1 và 0 < alpha < 1")
    psi, delta = _kiem_cap_bat_tuong_hop(p_chi_sau, p_chi_truoc)
    za = _N.inv_cdf(1 - alpha / 2)
    return _N.cdf((math.sqrt(n) * abs(delta) - za * math.sqrt(psi)) / math.sqrt(psi - delta * delta))


def co_mau_truoc_sau_nhi_phan(p_chi_sau: float, p_chi_truoc: float, alpha: float = 0.05,
                              luc: float = 0.80) -> Dict[str, Any]:
    """Số cặp theo phương trình (3) của Connor 1987, hai phía (z₁₋α/₂), làm tròn LÊN."""
    if not 0 < luc < 1 or not 0 < alpha < 1:
        raise ValueError("luc và alpha phải trong (0, 1)")
    psi, delta = _kiem_cap_bat_tuong_hop(p_chi_sau, p_chi_truoc)
    za, zb = _N.inv_cdf(1 - alpha / 2), _N.inv_cdf(luc)
    n = max(1, math.ceil(((za * math.sqrt(psi) + zb * math.sqrt(psi - delta * delta)) / delta) ** 2 - 1e-9))
    if n > N_TRUOC_SAU_TOI_DA:
        raise ValueError(f"cỡ mẫu vượt {N_TRUOC_SAU_TOI_DA} — kiểm lại tỷ lệ cặp bất tương hợp")
    return {"n": n, "luc": luc_truoc_sau_nhi_phan(n, p_chi_sau, p_chi_truoc, alpha), "psi": psi, "delta": delta}


def _khong_ghep_cap(v: Any) -> bool:
    return v is False or str(v).strip().lower() in ("false", "khong", "không", "0", "no")


def _tinh_truoc_sau(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh trước–sau của `tinh`: ghép cặp; kết cục liên tục (t ghép cặp) hoặc nhị phân (McNemar)."""
    if _khong_ghep_cap(tham_so.get("ghep_cap", True)):
        return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                "mo_ta": "⚪ hai mẫu khác nhau trước và sau (không ghép cặp) — bộ tính của hệ chỉ cho thiết kế ghép "
                         "cặp (cùng người đo hai lần); con số ở co_mau do thống kê viên tính và khai nguồn"}
    ket_cuc = str(tham_so.get("ket_cuc") or "lien_tuc")
    if ket_cuc not in NGUON_TRUOC_SAU:
        return {"loi": [f"co_mau.tham_so.ket_cuc phải là «lien_tuc» hoặc «nhi_phan» (đang là «{ket_cuc}»)"],
                "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    loi: List[str] = []
    try:
        if n_khai is not None and (int(n_khai) != n_khai or n_khai < 2):
            raise ValueError("n phải là số nguyên ≥ 2")
        if ket_cuc == "lien_tuc":
            hieu_ung, sd_hieu = _so(tham_so.get("hieu_ung")), _so(tham_so.get("sd_hieu"))
            sd, tq = _so(tham_so.get("sd")), _so(tham_so.get("tuong_quan"))
            if hieu_ung is None:
                loi.append("co_mau.tham_so thiếu/không phải số «hieu_ung» — thay đổi trung bình (sau − trước) cần "
                           "phát hiện")
            cach = ""
            if sd_hieu is not None and (sd is not None or tq is not None):
                loi.append("co_mau.tham_so khai CẢ «sd_hieu» lẫn «sd»/«tuong_quan» — chỉ khai một cách để không có "
                           "hai độ lệch chuẩn của hiệu khác nhau")
            elif sd_hieu is None:
                if sd is None or tq is None:
                    loi.append("co_mau.tham_so cần «sd_hieu» (độ lệch chuẩn của hiệu sau − trước) HOẶC cả «sd» "
                               "(độ lệch chuẩn kết cục mỗi lần đo) và «tuong_quan» (tương quan trước–sau)")
                else:
                    sd_hieu = sd_hieu_tu_tuong_quan(sd, tq)
                    cach = f" = σ·√(2(1 − ρ)) với σ = {_vs(sd)}, ρ = {_vs(tq)}"
            if loi:
                return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
            try:
                kq = co_mau_truoc_sau_lien_tuc(sd_hieu, hieu_ung, alpha, luc)
                if n_khai is not None:
                    luc_khai = luc_truoc_sau_lien_tuc(int(n_khai), sd_hieu, hieu_ung, alpha)
                    if luc_khai < luc:
                        loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (t ghép cặp) — cần ≥ "
                                   f"{kq['n']} người")
                    kq = {**kq, "n": int(n_khai), "luc": luc_khai}
            except ImportError:
                return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                        "mo_ta": "⚪ bộ tính trước–sau liên tục cần scipy (t không trung tâm) — môi trường này thiếu; "
                                 "con số ở co_mau do thống kê viên tính và khai nguồn"}
            # 05/12/2026 (lượt trọn vòng ts2): «lực 80,1%» trơn không nêu PHƯƠNG PHÁP tính ⇒ K17 STROBE 10 «thiếu
            # công thức/phương pháp» trên đề cương nộp; nêu tên công thức và «lực mẫu» như mọi bộ tính khác
            mo_ta = (f"{kq['n']} người, mỗi người đo hai lần (trước và sau); tính theo công thức của Dupont & Plummer "
                     f"1990 cho thiết kế ghép cặp; lực mẫu {_pt(kq['luc'])} phát hiện thay đổi "
                     f"trung bình {_vs(hieu_ung)} với độ lệch chuẩn của hiệu {_vn(sd_hieu, 2)}{cach} (phép thử t ghép "
                     f"cặp — Dupont & Plummer 1990; lực chính xác theo phân phối t không trung tâm, bậc tự do n − 1, "
                     f"α hai phía {_vs(alpha)})")
        else:
            p_sau, p_truoc = _so(tham_so.get("p_chi_sau")), _so(tham_so.get("p_chi_truoc"))
            for khoa, x, nhan in (("p_chi_sau", p_sau, "tỷ lệ cặp CHỈ có kết cục ở lần đo sau (p₁₀)"),
                                  ("p_chi_truoc", p_truoc, "tỷ lệ cặp CHỈ có kết cục ở lần đo trước (p₀₁)")):
                if x is None:
                    loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
            if loi:
                return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
            kq = co_mau_truoc_sau_nhi_phan(p_sau, p_truoc, alpha, luc)
            if n_khai is not None:
                luc_khai = luc_truoc_sau_nhi_phan(int(n_khai), p_sau, p_truoc, alpha)
                if luc_khai < luc:
                    loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (McNemar, Connor 1987) — "
                               f"cần ≥ {kq['n']} người")
                kq = {**kq, "n": int(n_khai), "luc": luc_khai}
            mo_ta = (f"{kq['n']} người (cặp trước–sau); tính theo công thức của Connor 1987 cho phép thử McNemar; lực "
                     f"mẫu {_pt(kq['luc'])} (phép thử McNemar — Connor 1987; tỷ lệ "
                     f"cặp bất tương hợp {_pt(kq['psi'])}: chỉ có kết cục ở lần đo sau {_pt(p_sau)}, chỉ ở lần đo "
                     f"trước {_pt(p_truoc)}; α hai phía {_vs(alpha)})")
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    return {"loi": loi, "ket_qua": {**kq, "ket_cuc": ket_cuc}, "mo_ta": mo_ta, "can_co": [f"{kq['n']} người"]}


# ───────────────────────────────────────────────────────────── đo lặp, hiệu độ dốc nhóm × thời gian (Heo & Leon 2010)
def _thoi_diem_do_lap(thoi_diem: Any) -> List[float]:
    """Danh sách thời điểm đo (số hữu hạn, ≥ 2 giá trị KHÁC nhau, tăng dần) — sai ⇒ ValueError."""
    if isinstance(thoi_diem, (str, bytes)) or not isinstance(thoi_diem, (list, tuple)):
        raise ValueError("thoi_diem phải là danh sách thời điểm đo (số), vd [0, 2, 4, 6]")
    ts = [_so(x) for x in thoi_diem]
    if any(x is None or not math.isfinite(x) for x in ts) or len(ts) < 2:
        raise ValueError("thoi_diem cần ≥ 2 thời điểm đo là số hữu hạn")
    if any(b <= a for a, b in zip(ts, ts[1:])):
        raise ValueError("thoi_diem phải tăng dần, không trùng (mỗi lần đo một thời điểm)")
    return ts


def s_tt(thoi_diem: Any) -> float:
    """S_tt = Σ(t_j − t̄)² của lịch đo (độ phân tán thời điểm — càng rộng, hiệu độ dốc càng chính xác)."""
    ts = _thoi_diem_do_lap(thoi_diem)
    tb = sum(ts) / len(ts)
    return sum((t - tb) ** 2 for t in ts)


def _kiem_do_lap(sd: float, tuong_quan: float, hieu_ung: float, alpha: float) -> None:
    if sd <= 0 or not 0 <= tuong_quan < 1 or hieu_ung == 0 or not 0 < alpha < 1:
        raise ValueError("sd phải > 0, 0 ≤ tuong_quan < 1, hieu_ung ≠ 0 và 0 < alpha < 1")


def luc_do_lap(n_moi_nhom: int, sd: float, tuong_quan: float, hieu_ung: float, thoi_diem: Any,
               alpha: float = 0.05) -> float:
    """Lực hai phía (xấp xỉ chuẩn của Heo & Leon 2010) phát hiện hiệu độ dốc `hieu_ung` với `n_moi_nhom` người mỗi
    nhóm: Φ(|δ|/SE − z₁₋α/₂), SE = √(2(1 − ρ)σ²/(n_g·S_tt))."""
    _kiem_do_lap(sd, tuong_quan, hieu_ung, alpha)
    if int(n_moi_nhom) != n_moi_nhom or n_moi_nhom < 2:
        raise ValueError("số người mỗi nhóm phải là số nguyên ≥ 2")
    se = math.sqrt(2 * (1 - tuong_quan) * sd ** 2 / (n_moi_nhom * s_tt(thoi_diem)))
    return _N.cdf(abs(hieu_ung) / se - _N.inv_cdf(1 - alpha / 2))


def co_mau_do_lap(sd: float, tuong_quan: float, hieu_ung: float, thoi_diem: Any, alpha: float = 0.05,
                  luc: float = 0.80) -> Dict[str, Any]:
    """n_g = ⌈2(z₁₋α/₂ + z₁₋β)²(1 − ρ)σ²/(S_tt·δ²)⌉ người mỗi nhóm (Heo & Leon 2010); n = 2·n_g."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_do_lap(sd, tuong_quan, hieu_ung, alpha)
    stt = s_tt(thoi_diem)
    thuc = 2 * (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 * (1 - tuong_quan) * sd ** 2 / (stt * hieu_ung ** 2)
    n_g = max(2, math.ceil(thuc - 1e-9))
    if n_g > N_DO_LAP_TOI_DA:
        raise ValueError(f"cỡ mẫu vượt {N_DO_LAP_TOI_DA} người mỗi nhóm — kiểm lại hiệu độ dốc/độ lệch chuẩn")
    return {"n": 2 * n_g, "moi_nhom": n_g, "n_thuc": thuc, "s_tt": stt, "so_lan_do": len(thoi_diem),
            "luc": luc_do_lap(n_g, sd, tuong_quan, hieu_ung, thoi_diem, alpha)}


def _tinh_do_lap(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh đo lặp của `tinh` (Heo & Leon 2010): sd, tuong_quan, hieu_ung (hiệu độ dốc mỗi đơn vị thời gian), thoi_diem
    (danh sách), tuỳ chọn n (TỔNG số người, hai nhóm bằng nhau), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("sd", "độ lệch chuẩn TOÀN PHẦN của một lần đo"),
                       ("tuong_quan", "tương quan trong người giữa các lần đo (trao đổi được)"),
                       ("hieu_ung", "hiệu ĐỘ DỐC giữa hai nhóm cần phát hiện (đơn vị kết cục mỗi đơn vị thời gian)")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if "thoi_diem" not in tham_so:
        loi.append("co_mau.tham_so thiếu «thoi_diem» — danh sách thời điểm đo, vd [0, 2, 4, 6]")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    try:
        td = _thoi_diem_do_lap(tham_so["thoi_diem"])
        kq = co_mau_do_lap(so["sd"], so["tuong_quan"], so["hieu_ung"], td, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 4 or int(n_khai) % 2:
                raise ValueError("n (tổng số người) phải là số nguyên chẵn ≥ 4 — hai nhóm bằng nhau")
            n_g = int(n_khai) // 2
            luc_khai = luc_do_lap(n_g, so["sd"], so["tuong_quan"], so["hieu_ung"], td, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Heo & Leon 2010) — cần ≥ "
                           f"{kq['n']} người")
            kq = {**kq, "n": int(n_khai), "moi_nhom": n_g, "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    lich = "; ".join(_vs(t) for t in td)
    mo_ta = (f"{kq['n']} người ({kq['moi_nhom']} mỗi nhóm), mỗi người đo {len(td)} lần ở các thời điểm {lich}; tính "
             f"theo công thức của Heo & Leon 2010 cho tương tác nhóm × thời gian trong mô hình hỗn hợp tuyến tính; lực "
             f"mẫu {_pt(kq['luc'])} phát hiện hiệu độ dốc {_vs(so['hieu_ung']).replace('-', '−')} mỗi đơn vị thời "
             "gian với độ lệch chuẩn "
             f"{_vs(so['sd'])}, tương quan trong người {_vs(so['tuong_quan'])} (Σ(t − t̄)² = {_vs(kq['s_tt'])}; xấp xỉ "
             f"chuẩn của bài, α hai phía {_vs(alpha)})")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['n']} người"]}


# ─────────────────────────────────────────────── nguy cơ cạnh tranh, hazard dưới phân phối Fine–Gray (Latouche 2004)
def _kiem_canh_tranh(shr: float, psi: float, ty_le_nhom: float, alpha: float) -> None:
    if not (shr > 0 and math.isfinite(shr)) or shr == 1 or not 0 < psi < 1 or not 0 < ty_le_nhom < 1 \
            or not 0 < alpha < 1:
        raise ValueError("shr phải > 0 và ≠ 1, 0 < psi < 1, 0 < ty_le_nhom < 1 và 0 < alpha < 1")


def luc_canh_tranh(n: int, shr: float, psi: float, ty_le_nhom: float = 0.5, alpha: float = 0.05) -> float:
    """Lực hai phía (xấp xỉ chuẩn của Latouche 2004) phát hiện `shr` với tổng `n` người: Φ(|log SHR|·√(n·ψ·p(1 − p)) −
    z₁₋α/₂)."""
    _kiem_canh_tranh(shr, psi, ty_le_nhom, alpha)
    if int(n) != n or n < 2:
        raise ValueError("tổng số người phải là số nguyên ≥ 2")
    return _N.cdf(abs(math.log(shr)) * math.sqrt(n * psi * ty_le_nhom * (1 - ty_le_nhom)) - _N.inv_cdf(1 - alpha / 2))


def co_mau_canh_tranh(shr: float, psi: float, ty_le_nhom: float = 0.5, alpha: float = 0.05,
                      luc: float = 0.80) -> Dict[str, Any]:
    """N = ⌈(z₁₋α/₂ + z₁₋β)²/(log²(SHR)·ψ·p(1 − p))⌉ người (Latouche 2004); số biến cố quan tâm cần có = ⌈N·ψ⌉."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_canh_tranh(shr, psi, ty_le_nhom, alpha)
    thuc = (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 / (math.log(shr) ** 2 * psi * ty_le_nhom
                                                                 * (1 - ty_le_nhom))
    n = max(2, math.ceil(thuc - 1e-9))
    if n > N_CANH_TRANH_TOI_DA:
        raise ValueError(f"cỡ mẫu vượt {N_CANH_TRANH_TOI_DA} người — kiểm lại SHR/tỷ lệ biến cố quan tâm")
    return {"n": n, "n_thuc": thuc, "bien_co": math.ceil(n * psi - 1e-9),
            "luc": luc_canh_tranh(n, shr, psi, ty_le_nhom, alpha)}


def _tinh_canh_tranh(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh nguy cơ cạnh tranh của `tinh` (Latouche 2004): shr, psi (tỷ lệ quan sát được biến cố quan tâm), tuỳ chọn
    ty_le_nhom (mặc định 0,5), n (TỔNG số người đã khai), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("shr", "tỷ số hazard dưới phân phối (SHR) cần phát hiện, ≠ 1"),
                       ("psi", "tỷ lệ người quan sát được biến cố QUAN TÂM trong thời gian theo dõi (gộp hai nhóm, đã "
                               "trừ kiểm duyệt và biến cố cạnh tranh)")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    p = _so(tham_so.get("ty_le_nhom"))
    p = 0.5 if p is None else p
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    try:
        kq = co_mau_canh_tranh(so["shr"], so["psi"], p, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 2:
                raise ValueError("n (tổng số người) phải là số nguyên ≥ 2")
            luc_khai = luc_canh_tranh(int(n_khai), so["shr"], so["psi"], p, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Latouche 2004) — cần ≥ "
                           f"{_nghin(kq['n'])} người")
            kq = {**kq, "n": int(n_khai), "bien_co": math.ceil(int(n_khai) * so["psi"] - 1e-9), "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    mo_ta = (f"{_nghin(kq['n'])} người (khoảng {_nghin(kq['bien_co'])} biến cố quan tâm), tính theo công thức của "
             f"Latouche 2004 cho mô hình hazard dưới phân phối Fine–Gray; lực mẫu {_pt(kq['luc'])} phát hiện SHR "
             f"{_vs(so['shr'])} với tỷ lệ quan sát được biến cố quan tâm {_vs(so['psi'])} và tỷ lệ nhóm phơi nhiễm "
             f"{_vs(p)} (xấp xỉ chuẩn của bài, α hai phía {_vs(alpha)})")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ─────────────────────────────── ca–thuần tập, Cox có trọng số (Hu, Cai & Zeng 2014; Cai & Zeng 2004)
def _kiem_ca_thuan_tap(n_thuan_tap: float, p_d: float, ty_le_nhom: float, hr: float, alpha: float) -> None:
    if int(n_thuan_tap) != n_thuan_tap or not 2 <= n_thuan_tap <= N_CA_THUAN_TAP_TOI_DA:
        raise ValueError(f"n_thuan_tap phải là số nguyên trong [2; {_nghin(N_CA_THUAN_TAP_TOI_DA)}]")
    if not (hr > 0 and math.isfinite(hr)) or hr == 1 or not 0 < p_d < 1 or not 0 < ty_le_nhom < 1 \
            or not 0 < alpha < 1:
        raise ValueError("hr phải > 0 và ≠ 1, 0 < p_d < 1, 0 < ty_le_nhom < 1 và 0 < alpha < 1")


def _ck_ca_thuan_tap(p_d: float, ty_le_nhom: float) -> tuple:
    """(c, k) của Hu 2014 với L = 1 tầng: c = γ(1 − γ)p_D, k = p_D/(1 − p_D/2)."""
    return ty_le_nhom * (1 - ty_le_nhom) * p_d, p_d / (1 - p_d / 2)


def luc_ca_thuan_tap(n_thuan_tap: int, p_d: float, ty_le_nhom: float, hr: float, ty_le_tieu: float,
                     alpha: float = 0.05) -> float:
    """Lực hai phía của Cox có trọng số khi tiểu thuần tập chiếm tỷ lệ `ty_le_tieu` (p) của thuần tập N người —
    công thức (4) của Hu 2014 với L = 1: Φ(√N·|θ|·√c / √(1 + k(1 − p)/p) − z₁₋α/₂); p = 1 ⇒ thuần tập đầy đủ."""
    _kiem_ca_thuan_tap(n_thuan_tap, p_d, ty_le_nhom, hr, alpha)
    if not 0 < ty_le_tieu <= 1:
        raise ValueError("tỷ lệ tiểu thuần tập phải trong (0; 1]")
    c, k = _ck_ca_thuan_tap(p_d, ty_le_nhom)
    return _N.cdf(math.sqrt(n_thuan_tap * c) * abs(math.log(hr)) / math.sqrt(1 + k * (1 - ty_le_tieu) / ty_le_tieu)
                  - _N.inv_cdf(1 - alpha / 2))


def co_mau_ca_thuan_tap(n_thuan_tap: int, p_d: float, ty_le_nhom: float, hr: float, alpha: float = 0.05,
                        luc: float = 0.80) -> Dict[str, Any]:
    """Cỡ tiểu thuần tập ñ = ⌈N·c·k/(B² − c(1 − k))⌉, B = √N·|θ|·c/(z₁₋α/₂ + z₁₋β) (công thức (6) của Hu 2014, L = 1);
    `n` = số người phải đo phơi nhiễm = ñ + ⌈(N − ñ)·p_D⌉ (tiểu thuần tập + ca ngoài tiểu thuần tập)."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_ca_thuan_tap(n_thuan_tap, p_d, ty_le_nhom, hr, alpha)
    c, k = _ck_ca_thuan_tap(p_d, ty_le_nhom)
    luc_day_du = luc_ca_thuan_tap(n_thuan_tap, p_d, ty_le_nhom, hr, 1.0, alpha)
    if luc_day_du < luc:
        raise ValueError(f"cả thuần tập {_nghin(n_thuan_tap)} người chỉ đạt lực {_pt(luc_day_du)} < {_pt(luc, 0)} — "
                         "không tiểu thuần tập nào đạt lực; cần thuần tập nguồn lớn hơn hoặc thiết kế khác")
    b2 = n_thuan_tap * math.log(hr) ** 2 * c ** 2 / (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2
    thuc = n_thuan_tap * c * k / (b2 - c * (1 - k))
    n_tieu = min(int(n_thuan_tap), max(2, math.ceil(thuc - 1e-9)))
    ca_ngoai = math.ceil((n_thuan_tap - n_tieu) * p_d - 1e-9)
    return {"n": n_tieu + ca_ngoai, "n_tieu_thuan_tap": n_tieu, "n_tieu_thuc": thuc, "ca_ngoai": ca_ngoai,
            "ty_le_tieu": n_tieu / n_thuan_tap, "n_thuan_tap": int(n_thuan_tap),
            "so_ca": math.ceil(n_thuan_tap * p_d - 1e-9), "luc_day_du": luc_day_du,
            "luc": luc_ca_thuan_tap(n_thuan_tap, p_d, ty_le_nhom, hr, n_tieu / n_thuan_tap, alpha)}


def _tinh_ca_thuan_tap(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh ca–thuần tập của `tinh` (Hu 2014): n_thuan_tap (N thuần tập nguồn), p_d (tỷ lệ biến cố trong thuần tập
    suốt thời gian theo dõi), ty_le_nhom (tỷ lệ phơi nhiễm γ), hr; tuỳ chọn n (TỔNG số người đo phơi nhiễm đã khai —
    tiểu thuần tập + ca ngoài), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("n_thuan_tap", "số người của thuần tập nguồn (N) — nơi chọn tiểu thuần tập và xác định ca"),
                       ("p_d", "tỷ lệ người có biến cố trong thuần tập nguồn suốt thời gian theo dõi"),
                       ("ty_le_nhom", "tỷ lệ người phơi nhiễm trong thuần tập nguồn (γ)"),
                       ("hr", "tỷ số hazard cần phát hiện, ≠ 1")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    big_n, p_d, gam, hr = so["n_thuan_tap"], so["p_d"], so["ty_le_nhom"], so["hr"]
    try:
        kq = co_mau_ca_thuan_tap(big_n, p_d, gam, hr, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or not big_n * p_d < n_khai <= big_n:
                raise ValueError(f"n (tiểu thuần tập + ca ngoài) phải là số nguyên trong ({_vs(big_n * p_d)}; "
                                 f"{_nghin(int(big_n))}] — ít nhất là mọi ca của thuần tập")
            p_khai = (n_khai / big_n - p_d) / (1 - p_d)
            luc_khai = luc_ca_thuan_tap(int(big_n), p_d, gam, hr, p_khai, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Hu 2014) — cần ≥ "
                           f"{_nghin(kq['n'])} người đo phơi nhiễm")
            n_tieu = round(p_khai * big_n)
            kq = {**kq, "n": int(n_khai), "n_tieu_thuan_tap": n_tieu, "ca_ngoai": int(n_khai) - n_tieu,
                  "ty_le_tieu": p_khai, "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    mo_ta = (f"{_nghin(kq['n'])} người đo phơi nhiễm — tiểu thuần tập {_nghin(kq['n_tieu_thuan_tap'])} người (tỷ lệ "
             f"chọn {_pt(kq['ty_le_tieu'])} của thuần tập {_nghin(kq['n_thuan_tap'])} người) cùng khoảng "
             f"{_nghin(kq['ca_ngoai'])} ca ngoài tiểu thuần tập (dự kiến {_nghin(kq['so_ca'])} ca trong thuần tập), "
             f"tính theo công thức của Hu 2014 cho mô hình Cox có trọng số của thiết kế ca–thuần tập; lực mẫu "
             f"{_pt(kq['luc'])} phát hiện HR {_vs(hr)} với tỷ lệ biến cố {_vs(p_d)} và tỷ lệ phơi nhiễm {_vs(gam)} "
             f"(thuần tập đầy đủ đạt lực {_pt(kq['luc_day_du'])}; xấp xỉ chuẩn của bài, α hai phía {_vs(alpha)})")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta,
            "can_co": [f"{_nghin(kq['n'])} người", f"tiểu thuần tập {_nghin(kq['n_tieu_thuan_tap'])}"]}


# ─────────────────────────────── chuỗi ca tự đối chứng (Farrington 1995; Whitaker 2006)
def _kiem_sccs(irr: float, r: float, alpha: float, luc: float) -> None:
    if not (irr > 0 and math.isfinite(irr)) or irr == 1:
        raise ValueError("irr phải > 0 và ≠ 1")
    if not 0 < r < 1:
        raise ValueError("cửa sổ nguy cơ phải ngắn hơn giai đoạn quan sát (0 < cua_so < quan_sat)")
    if not 0 < alpha < 1 or not 0 < luc < 1:
        raise ValueError("0 < alpha < 1 và 0 < luc < 1")


def _pi_sccs(irr: float, r: float) -> float:
    """Xác suất biến cố (một biến cố mỗi ca) rơi vào cửa sổ nguy cơ: π = rρ/(rρ + 1 − r)."""
    return r * irr / (r * irr + 1 - r)


def luc_sccs(n: int, irr: float, r: float, alpha: float = 0.05) -> float:
    """Lực CHÍNH XÁC của kiểm định Wald hai phía trên log IRR với n ca phơi nhiễm (liệt kê K ~ Nhị thức(n, π), chỉ
    trong π·n ± 12 độ lệch chuẩn — phần ngoài < 1e-30): β̂ = log(K(1 − r)/((n − K)r)), SE = √(1/K + 1/(n − K)), bác
    bỏ khi |β̂/SE| > z₁₋α/₂; K = 0 hoặc K = n ⇒ không ước lượng được ⇒ không bác bỏ (bộ máy G6 từ chối)."""
    _kiem_sccs(irr, r, alpha, 0.5)
    n = int(n)
    if n < 2:
        return 0.0
    pi = _pi_sccs(irr, r)
    z = _N.inv_cdf(1 - alpha / 2)
    sd = math.sqrt(n * pi * (1 - pi))
    tu, den = max(1, int(n * pi - 12 * sd) - 1), min(n - 1, int(n * pi + 12 * sd) + 1)
    lg = math.lgamma(n + 1)
    lp, lq = math.log(pi), math.log1p(-pi)
    tong = 0.0
    for k in range(tu, den + 1):
        b = math.log(k * (1 - r) / ((n - k) * r))
        if abs(b) / math.sqrt(1 / k + 1 / (n - k)) > z:
            tong += math.exp(lg - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * lp + (n - k) * lq)
    return min(1.0, tong)


def co_mau_sccs(irr: float, cua_so: float, quan_sat: float, alpha: float = 0.05, luc: float = 0.80,
                ty_le_phoi_nhiem: float = 1.0) -> Dict[str, Any]:
    """Số ca phơi nhiễm nhỏ nhất đạt lực (dò tuần tự từ một điểm có lực < `luc` dưới xấp xỉ chuẩn) và tổng số ca."""
    if not (cua_so > 0 and quan_sat > 0):
        raise ValueError("cua_so và quan_sat (ngày) phải > 0")
    r = cua_so / quan_sat
    _kiem_sccs(irr, r, alpha, luc)
    if not 0 < ty_le_phoi_nhiem <= 1:
        raise ValueError("ty_le_phoi_nhiem phải trong (0; 1]")
    pi = _pi_sccs(irr, r)
    xap_xi = (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 / (math.log(irr) ** 2 * pi * (1 - pi))
    if xap_xi > N_SCCS_TOI_DA:
        raise ValueError(f"cần khoảng {_nghin(math.ceil(xap_xi))} ca phơi nhiễm > trần {_nghin(N_SCCS_TOI_DA)} — "
                         "IRR quá gần 1 hoặc cửa sổ nguy cơ quá ngắn so với giai đoạn quan sát")
    n = max(2, int(0.8 * xap_xi))
    while n > 2 and luc_sccs(n, irr, r, alpha) >= luc:
        n = max(2, n // 2)
    while luc_sccs(n, irr, r, alpha) < luc:
        n += 1
        if n > N_SCCS_TOI_DA:
            raise ValueError(f"không đạt lực {_pt(luc, 0)} dưới trần {_nghin(N_SCCS_TOI_DA)} ca phơi nhiễm")
    return {"n": math.ceil(n / ty_le_phoi_nhiem - 1e-9), "n_phoi_nhiem": n, "ty_le_phoi_nhiem": ty_le_phoi_nhiem,
            "r": r, "pi": pi, "bien_co_nguy_co": n * pi, "n_xap_xi": xap_xi,
            "luc": luc_sccs(n, irr, r, alpha)}


def _tinh_sccs(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh chuỗi ca tự đối chứng của `tinh`: irr (IRR cần phát hiện), cua_so (số ngày cửa sổ nguy cơ), quan_sat (số
    ngày giai đoạn quan sát); tuỳ chọn ty_le_phoi_nhiem (tỷ lệ ca có phơi nhiễm trong giai đoạn quan sát, mặc định 1),
    n (tổng số ca đã khai), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("irr", "tỷ số tỷ suất (IRR) của cửa sổ nguy cơ cần phát hiện, ≠ 1"),
                       ("cua_so", "số ngày của cửa sổ nguy cơ sau ngày bắt đầu phơi nhiễm"),
                       ("quan_sat", "số ngày của giai đoạn quan sát mỗi ca")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    tl = _so(tham_so.get("ty_le_phoi_nhiem"))
    tl = 1.0 if tl is None else tl
    n_khai = _so(tham_so.get("n"))
    irr, w, t = so["irr"], so["cua_so"], so["quan_sat"]
    try:
        kq = co_mau_sccs(irr, w, t, alpha, luc, tl)
        if n_khai is not None:
            if int(n_khai) != n_khai or not 2 <= n_khai <= N_SCCS_TOI_DA / tl:
                raise ValueError("n (tổng số ca) phải là số nguyên ≥ 2 và trong trần của bộ tính")
            n_pn = int(n_khai * tl + 1e-9)
            luc_khai = luc_sccs(n_pn, irr, kq["r"], alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} ca ({n_pn} ca phơi nhiễm) chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} — "
                           f"cần ≥ {_nghin(kq['n'])} ca")
            kq = {**kq, "n": int(n_khai), "n_phoi_nhiem": n_pn, "bien_co_nguy_co": n_pn * kq["pi"], "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    them = "" if tl == 1 else f" ({_nghin(kq['n_phoi_nhiem'])} ca có phơi nhiễm, tỷ lệ {_vs(tl)})"
    mo_ta = (f"{_nghin(kq['n'])} ca{them} cho thiết kế chuỗi ca tự đối chứng — cửa sổ nguy cơ {_vs(w)} ngày trong giai "
             f"đoạn quan sát {_vs(t)} ngày mỗi ca; lực chính xác {_pt(kq['luc'])} của kiểm định Wald trên log IRR "
             f"(như phân tích chính) phát hiện IRR {_vs(irr)}, dự kiến khoảng {_nghin(round(kq['bien_co_nguy_co']))} "
             f"biến cố trong cửa sổ nguy cơ; lấy điều kiện theo một biến cố mỗi ca (Farrington 1995; Whitaker 2006), "
             f"giả định tỷ suất nền không đổi trong giai đoạn quan sát, α hai phía {_vs(alpha)}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [_nghin(kq["n"]) + " ca"]}


# ─────────────────────────────── nghiên cứu sinh thái (Lyles, Lin & Williamson 2007; Hsieh, Bloch & Larsen 1998)
_ST_BUOC = 0.01
_ST_Z = tuple(-9 + i * _ST_BUOC for i in range(int(round(18 / _ST_BUOC)) + 1))
_ST_W = tuple(_N.pdf(z) * _ST_BUOC * (0.5 if i in (0, len(_ST_Z) - 1) else 1.0) for i, z in enumerate(_ST_Z))


def _kiem_sinh_thai(rr: float, delta: float, sd_x: float, ky_vong: float, qua_phan_tan: float, r2: float,
                    alpha: float, luc: float) -> None:
    if not (rr > 0 and math.isfinite(rr)) or rr == 1:
        raise ValueError("rr phải > 0 và ≠ 1")
    for ten, v in (("delta", delta), ("sd_x", sd_x), ("ky_vong", ky_vong)):
        if not (v > 0 and math.isfinite(v)):
            raise ValueError(f"{ten} phải là số > 0")
    if not (qua_phan_tan >= 0 and math.isfinite(qua_phan_tan)):
        raise ValueError("qua_phan_tan (α của nhị thức âm) phải ≥ 0")
    if not 0 <= r2 < 1:
        raise ValueError("r2_hiep_bien phải trong [0; 1)")
    if not 0 < alpha < 1 or not 0 < luc < 1:
        raise ValueError("0 < alpha < 1 và 0 < luc < 1")


def thong_tin_sinh_thai(rr: float, delta: float, sd_x: float, ky_vong: float, qua_phan_tan: float = 0.0) -> float:
    """Thông tin Fisher kỳ vọng của β₁ trên MỘT khu vực (Lyles 2007): I₁₁ = E[w·x²] − E[w·x]²/E[w], x ~ N(0, σ²),
    μ = E·exp(β₁x), w = μ/(1 + αμ); tích phân hình thang trên x = σz."""
    b1 = math.log(rr) / delta
    s0 = s1 = s2 = 0.0
    for z, tr in zip(_ST_Z, _ST_W):
        x = sd_x * z
        mu = ky_vong * math.exp(b1 * x)
        w = tr * mu / (1 + qua_phan_tan * mu)
        s0 += w
        s1 += w * x
        s2 += w * x * x
    return s2 - s1 * s1 / s0


def luc_sinh_thai(n: int, rr: float, delta: float, sd_x: float, ky_vong: float, qua_phan_tan: float = 0.0,
                  r2: float = 0.0, alpha: float = 0.05) -> float:
    """Lực xấp xỉ chuẩn của kiểm định Wald hai phía trên β₁ với n khu vực: Φ(|β₁|·√(n·I₁₁·(1 − R²)) − z₁₋α/₂)."""
    _kiem_sinh_thai(rr, delta, sd_x, ky_vong, qua_phan_tan, r2, alpha, 0.5)
    if n < 1:
        return 0.0
    b1 = math.log(rr) / delta
    i11 = thong_tin_sinh_thai(rr, delta, sd_x, ky_vong, qua_phan_tan)
    return _N.cdf(abs(b1) * math.sqrt(n * i11 * (1 - r2)) - _N.inv_cdf(1 - alpha / 2))


def co_mau_sinh_thai(rr: float, delta: float, sd_x: float, ky_vong: float, qua_phan_tan: float = 0.0,
                     r2: float = 0.0, alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """Số khu vực nhỏ nhất đạt lực: n = ⌈(z₁₋α/₂ + z₁₋β)²/(β₁²·I₁₁·(1 − R²))⌉."""
    _kiem_sinh_thai(rr, delta, sd_x, ky_vong, qua_phan_tan, r2, alpha, luc)
    b1 = math.log(rr) / delta
    i11 = thong_tin_sinh_thai(rr, delta, sd_x, ky_vong, qua_phan_tan)
    can = (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 / (b1 * b1 * i11 * (1 - r2))
    if can > N_SINH_THAI_TOI_DA:
        raise ValueError(f"cần khoảng {_nghin(math.ceil(can))} khu vực > trần {_nghin(N_SINH_THAI_TOI_DA)} — RR quá "
                         "gần 1 hoặc phơi nhiễm quá ít thay đổi giữa khu vực")
    n = max(2, math.ceil(can - 1e-9))
    return {"n": n, "beta1": b1, "thong_tin": i11, "n_lien_tuc": can,
            "luc": luc_sinh_thai(n, rr, delta, sd_x, ky_vong, qua_phan_tan, r2, alpha)}


def _tinh_sinh_thai(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh nghiên cứu sinh thái của `tinh`: rr (tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm, ≠ 1), delta (Δ), sd_x
    (độ lệch chuẩn của phơi nhiễm giữa các khu vực), ky_vong (số ca kỳ vọng trung bình mỗi khu vực); tuỳ chọn
    qua_phan_tan (α của nhị thức âm, mặc định 0 = Poisson), r2_hiep_bien (R² của phơi nhiễm theo hiệp biến, mặc định
    0), n (số khu vực đã khai), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("rr", "tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm cần phát hiện, ≠ 1"),
                       ("delta", "đơn vị chênh phơi nhiễm Δ của tỷ số tỷ suất"),
                       ("sd_x", "độ lệch chuẩn của phơi nhiễm giữa các khu vực"),
                       ("ky_vong", "số ca kỳ vọng trung bình mỗi khu vực trong giai đoạn nghiên cứu")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    a_nb = _so(tham_so.get("qua_phan_tan"))
    a_nb = 0.0 if a_nb is None else a_nb
    r2 = _so(tham_so.get("r2_hiep_bien"))
    r2 = 0.0 if r2 is None else r2
    n_khai = _so(tham_so.get("n"))
    rr, d, sx, e = so["rr"], so["delta"], so["sd_x"], so["ky_vong"]
    try:
        kq = co_mau_sinh_thai(rr, d, sx, e, a_nb, r2, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or not 2 <= n_khai <= N_SINH_THAI_TOI_DA:
                raise ValueError("n (số khu vực) phải là số nguyên ≥ 2 và trong trần của bộ tính")
            luc_khai = luc_sinh_thai(int(n_khai), rr, d, sx, e, a_nb, r2, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} khu vực chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} — cần ≥ "
                           f"{_nghin(kq['n'])} khu vực")
            kq = {**kq, "n": int(n_khai), "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    # «lực mẫu», «công thức» (17/12/2026): STROBE 2007 mục 10 của đề cương nộp đòi nêu tên phương pháp tính
    mo_ta = (f"{_nghin(kq['n'])} khu vực cho nghiên cứu sinh thái — lực mẫu {_pt(kq['luc'])} của kiểm định Wald trên "
             f"hệ số phơi nhiễm của hồi quy nhị thức âm (offset log số ca kỳ vọng, như phân tích chính) phát hiện tỷ "
             f"số tỷ suất {_vs(rr)} cho mỗi {_vs(d)} đơn vị phơi nhiễm; phơi nhiễm giữa khu vực có độ lệch chuẩn "
             f"{_vs(sx)}, trung bình {_vs(e)} ca kỳ vọng mỗi khu vực, hệ số quá phân tán α {_vs(a_nb)}, hiệp biến "
             f"giải thích R² {_vs(r2)} của phơi nhiễm; công thức thông tin Fisher kỳ vọng dưới giả thuyết đối "
             f"(Lyles 2007), hiệu chỉnh hiệp biến bằng 1/(1 − R²) (Hsieh 1998), α hai phía {_vs(alpha)}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [_nghin(kq["n"]) + " khu vực"]}


# ─────────────────────────── nghiên cứu liên quan di truyền (Slager & Schaid 2001; Sasieni 1997; Wigginton 2005)
#: điểm của kiểm định xu hướng Cochran–Armitage theo số bản sao alen thứ yếu (mô hình cộng tính định trước)
GEN_DIEM = (0.0, 1.0, 2.0)


def tan_so_kieu_gen_chung(maf: float, hwe_f: float = 0.0) -> tuple:
    """Tần số kiểu gen (0, 1, 2 bản sao alen thứ yếu) ở nhóm CHỨNG theo tần số alen thứ yếu f và hệ số nội phối F
    (Wright): q₂ = f² + F·f(1 − f), q₁ = 2f(1 − f)(1 − F), q₀ = (1 − f)² + F·f(1 − f). F = 0 là cân bằng
    Hardy–Weinberg; cho phép F ≠ 0 vì kiểm định xu hướng KHÔNG đòi cân bằng (Slager & Schaid 2001)."""
    h = maf * (1 - maf) * hwe_f
    q = ((1 - maf) ** 2 + h, 2 * maf * (1 - maf) - 2 * h, maf * maf + h)
    if min(q) < 0:
        raise ValueError(f"hwe_f={hwe_f} cho tần số kiểu gen âm ở maf={maf} — F phải trong khoảng hợp lệ của Wright")
    return q


def tan_so_kieu_gen_ca(q: Sequence[float], or_moi_alen: float) -> tuple:
    """Tần số kiểu gen ở nhóm CA dưới mô hình log-cộng-tính: pᵢ ∝ qᵢ·OR^xᵢ (xᵢ = số bản sao alen thứ yếu)."""
    w = [q[i] * or_moi_alen ** GEN_DIEM[i] for i in range(3)]
    t = sum(w)
    return tuple(v / t for v in w)


def _moment(f: Sequence[float]) -> tuple:
    """(trung bình, phương sai) của điểm kiểu gen dưới phân phối đa thức f."""
    m = sum(GEN_DIEM[i] * f[i] for i in range(3))
    return m, sum(GEN_DIEM[i] * GEN_DIEM[i] * f[i] for i in range(3)) - m * m


def _kiem_di_truyen(maf: float, or_moi_alen: float, ty_le_chung: float, hwe_f: float, alpha: float,
                    luc: float) -> None:
    if not (0 < maf < 1):
        raise ValueError("maf_chung (tần số alen thứ yếu ở nhóm chứng) phải trong (0; 1)")
    if not (or_moi_alen > 0 and math.isfinite(or_moi_alen)) or or_moi_alen == 1:
        raise ValueError("or_moi_alen phải > 0 và ≠ 1")
    if not (ty_le_chung > 0 and math.isfinite(ty_le_chung)):
        raise ValueError("ty_le_chung (số chứng trên mỗi ca) phải là số > 0")
    if not (math.isfinite(hwe_f) and -1 <= hwe_f <= 1):
        raise ValueError("hwe_f (hệ số nội phối của nhóm chứng) phải trong [−1; 1]")
    if not 0 < alpha < 1 or not 0 < luc < 1:
        raise ValueError("0 < alpha < 1 và 0 < luc < 1")


def _phan_di_truyen(maf: float, or_moi_alen: float, ty_le_chung: float, hwe_f: float) -> Dict[str, Any]:
    """Các đại lượng không phụ thuộc cỡ mẫu của kiểm định xu hướng: tần số kiểu gen hai nhóm, chênh trung bình điểm
    |μ_p − μ_q|, phương sai của U trên MỖI ca dưới giả thuyết không (v0) và dưới giả thuyết đối (v1)."""
    q = tan_so_kieu_gen_chung(maf, hwe_f)
    p = tan_so_kieu_gen_ca(q, or_moi_alen)
    k = ty_le_chung
    g = tuple((p[i] + k * q[i]) / (1 + k) for i in range(3))  # tần số gộp kỳ vọng dưới giả thuyết không
    mu_p, var_p = _moment(p)
    mu_q, var_q = _moment(q)
    _, var_g = _moment(g)
    c = k / (1 + k)
    return {"p_ca": p, "q_chung": q, "g_gop": g, "chenh": abs(mu_p - mu_q), "c": c,
            "v0": c * var_g, "v1": (k * k * var_p + k * var_q) / ((1 + k) ** 2)}


def luc_di_truyen(n_ca: int, maf: float, or_moi_alen: float, ty_le_chung: float = 1.0, hwe_f: float = 0.0,
                  alpha: float = 0.05) -> float:
    """Lực của kiểm định xu hướng Cochran–Armitage hai phía với n_ca ca và ty_le_chung·n_ca chứng (Slager & Schaid
    2001, PMID 11588398): Φ((|E[U]| − z₁₋α/₂·√Var₀(U))/√Var₁(U)), U = Σxᵢ(aᵢ − nᵢR/N)."""
    _kiem_di_truyen(maf, or_moi_alen, ty_le_chung, hwe_f, alpha, 0.5)
    if n_ca < 1:
        return 0.0
    d = _phan_di_truyen(maf, or_moi_alen, ty_le_chung, hwe_f)
    if d["v1"] <= 0 or d["v0"] <= 0:
        raise ValueError("phương sai của thống kê xu hướng bằng 0 — biến thể đơn hình trong mẫu kỳ vọng")
    tu = math.sqrt(n_ca) * d["c"] * d["chenh"] - _N.inv_cdf(1 - alpha / 2) * math.sqrt(d["v0"])
    return _N.cdf(tu / math.sqrt(d["v1"]))


def co_mau_di_truyen(maf: float, or_moi_alen: float, ty_le_chung: float = 1.0, hwe_f: float = 0.0,
                     alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """Số ca nhỏ nhất đạt lực cho kiểm định xu hướng: R ≥ ((z₁₋α/₂·√v₀ + z₁₋β·√v₁)/(c·|μ_p − μ_q|))², c = k/(1 + k);
    số chứng = ⌈k·R⌉ (Slager & Schaid 2001 — KHÔNG giả định cân bằng Hardy–Weinberg)."""
    _kiem_di_truyen(maf, or_moi_alen, ty_le_chung, hwe_f, alpha, luc)
    d = _phan_di_truyen(maf, or_moi_alen, ty_le_chung, hwe_f)
    if d["v1"] <= 0 or d["v0"] <= 0 or d["chenh"] <= 0:
        raise ValueError("phương sai hoặc chênh trung bình điểm bằng 0 — biến thể đơn hình trong mẫu kỳ vọng")
    can = ((_N.inv_cdf(1 - alpha / 2) * math.sqrt(d["v0"]) + _N.inv_cdf(luc) * math.sqrt(d["v1"]))
           / (d["c"] * d["chenh"])) ** 2
    if can > N_DI_TRUYEN_TOI_DA:
        raise ValueError(f"cần khoảng {_nghin(math.ceil(can))} ca > trần {_nghin(N_DI_TRUYEN_TOI_DA)} — OR quá gần 1 "
                         "hoặc alen thứ yếu quá hiếm")
    n_ca = max(2, math.ceil(can - 1e-9))
    n_chung = max(2, math.ceil(ty_le_chung * n_ca - 1e-9))
    return {"n": n_ca + n_chung, "n_ca": n_ca, "n_chung": n_chung, "n_ca_lien_tuc": can,
            "p_ca": d["p_ca"], "q_chung": d["q_chung"], "chenh_diem": d["chenh"],
            "luc": luc_di_truyen(n_ca, maf, or_moi_alen, ty_le_chung, hwe_f, alpha)}


def _tinh_di_truyen(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh nghiên cứu liên quan di truyền của `tinh`: or_moi_alen (tỷ số chênh cho mỗi bản sao alen thứ yếu, ≠ 1),
    maf_chung (tần số alen thứ yếu ở nhóm chứng); tuỳ chọn ty_le_chung (số chứng trên mỗi ca, mặc định 1), hwe_f (hệ
    số nội phối của nhóm chứng, mặc định 0 = cân bằng Hardy–Weinberg), n (tổng số người đã khai), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("or_moi_alen", "tỷ số chênh cho mỗi bản sao alen thứ yếu cần phát hiện, ≠ 1"),
                       ("maf_chung", "tần số alen thứ yếu ở nhóm chứng")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    k = _so(tham_so.get("ty_le_chung"))
    k = 1.0 if k is None else k
    f = _so(tham_so.get("hwe_f"))
    f = 0.0 if f is None else f
    n_khai = _so(tham_so.get("n"))
    orr, maf = so["or_moi_alen"], so["maf_chung"]
    try:
        kq = co_mau_di_truyen(maf, orr, k, f, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or not 4 <= n_khai <= N_DI_TRUYEN_TOI_DA:
                raise ValueError("n (tổng số người) phải là số nguyên ≥ 4 và trong trần của bộ tính")
            n_ca_khai = max(1, math.floor(n_khai / (1 + k)))
            luc_khai = luc_di_truyen(n_ca_khai, maf, orr, k, f, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} người ({_nghin(n_ca_khai)} ca) chỉ đạt lực {_pt(luc_khai)} < "
                           f"{_pt(luc, 0)} — cần ≥ {_nghin(kq['n_ca'])} ca và {_nghin(kq['n_chung'])} chứng")
            kq = {**kq, "n": int(n_khai), "n_ca": n_ca_khai, "n_chung": int(n_khai) - n_ca_khai, "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    # «lực mẫu», «công thức» (17/12/2026): STROBE 2007 mục 10 của đề cương nộp đòi nêu tên phương pháp tính
    mo_ta = (f"{_nghin(kq['n_ca'])} ca và {_nghin(kq['n_chung'])} chứng (tổng {_nghin(kq['n'])} người) cho nghiên cứu "
             f"liên quan di truyền — lực mẫu {_pt(kq['luc'])} của kiểm định xu hướng Cochran–Armitage trên bảng kiểu "
             f"gen (điểm 0, 1, 2 bản sao alen thứ yếu, như phân tích chính) phát hiện tỷ số chênh {_vs(orr)} cho mỗi "
             f"bản sao alen; tần số alen thứ yếu ở nhóm chứng {_vs(maf)}, {_vs(k)} chứng mỗi ca, hệ số nội phối F "
             f"{_vs(f)}; công thức phương sai dưới giả thuyết không và giả thuyết đối của thống kê xu hướng (Slager & "
             f"Schaid 2001, KHÔNG giả định cân bằng Hardy–Weinberg), α hai phía {_vs(alpha)}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta,
            "can_co": [_nghin(kq["n_ca"]) + " ca", _nghin(kq["n_chung"]) + " chứng"]}


# ─────────────────────────────────────────── thử nghiệm giai thừa 2 × 2 (Montgomery 2003; CONSORT giai thừa 2023)
def _kiem_giai_thua(delta_a: float, delta_b: float, sd: float, rho: float, alpha: float, luc: float) -> None:
    for ten, d in (("delta_a", delta_a), ("delta_b", delta_b)):
        if not (math.isfinite(d) and d != 0):
            raise ValueError(f"{ten} (hiệu số trung bình cần phát hiện của yếu tố) phải là số hữu hạn ≠ 0")
    if not (math.isfinite(sd) and sd > 0):
        raise ValueError("sd (độ lệch chuẩn của kết cục) phải > 0")
    if not (math.isfinite(rho) and 0 <= rho < 1):
        raise ValueError("tuong_quan_nen (tương quan kết cục–giá trị nền cho ANCOVA) phải trong [0; 1)")
    if not 0 < alpha < 1 or not 0 < luc < 1:
        raise ValueError("0 < alpha < 1 và 0 < luc < 1")


def luc_giai_thua(n: int, delta: float, sd: float, tuong_quan_nen: float = 0.0, alpha: float = 0.05,
                  he_so_var: float = 4.0) -> float:
    """Lực hai phía (xấp xỉ chuẩn) của một hệ số trong thử nghiệm giai thừa 2 × 2 cân bằng với tổng n người:
    Φ(|Δ|·√n/(σ√(he_so_var·(1 − ρ²))) − z₁₋α/₂). he_so_var = 4 cho hiệu ứng CHÍNH của một yếu tố (phân tích giai
    thừa: N/2 so với N/2), 16 cho TƯƠNG TÁC β_AB (Montgomery 2003)."""
    _kiem_giai_thua(delta, delta, sd, tuong_quan_nen, alpha, 0.5)
    if n < 4:
        return 0.0
    se = sd * math.sqrt(he_so_var * (1 - tuong_quan_nen ** 2) / n)
    return _N.cdf(abs(delta) / se - _N.inv_cdf(1 - alpha / 2))


def co_mau_giai_thua(delta_a: float, delta_b: float, sd: float, tuong_quan_nen: float = 0.0, alpha: float = 0.05,
                     luc: float = 0.80) -> Dict[str, Any]:
    """N nhỏ nhất (bội số của 4, bốn ô bằng nhau) để phân tích giai thừa đạt lực cho CẢ HAI yếu tố:
    N_x = 4(z₁₋α/₂ + z₁₋β)²σ²(1 − ρ²)/Δ_x², N = ⌈max(N_A, N_B)/4⌉·4 — giả định không tương tác."""
    _kiem_giai_thua(delta_a, delta_b, sd, tuong_quan_nen, alpha, luc)
    z = _N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)
    can = {k: 4 * z * z * sd * sd * (1 - tuong_quan_nen ** 2) / (d * d)
           for k, d in (("a", delta_a), ("b", delta_b))}
    lon = max(can.values())
    if lon > N_GIAI_THUA_TOI_DA:
        raise ValueError(f"cần khoảng {_nghin(math.ceil(lon))} người > trần {_nghin(N_GIAI_THUA_TOI_DA)} — hiệu số "
                         "cần phát hiện quá nhỏ so với độ lệch chuẩn")
    n = max(8, 4 * math.ceil(lon / 4 - 1e-9))
    return {"n": n, "moi_o": n // 4, "moi_nhanh_bien": n // 2, "n_a_lien_tuc": can["a"], "n_b_lien_tuc": can["b"],
            "yeu_to_quyet_dinh": "a" if can["a"] >= can["b"] else "b",
            "luc_a": luc_giai_thua(n, delta_a, sd, tuong_quan_nen, alpha),
            "luc_b": luc_giai_thua(n, delta_b, sd, tuong_quan_nen, alpha),
            "luc": min(luc_giai_thua(n, delta_a, sd, tuong_quan_nen, alpha),
                       luc_giai_thua(n, delta_b, sd, tuong_quan_nen, alpha))}


def _tinh_giai_thua(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh thử nghiệm giai thừa 2 × 2 của `tinh`: delta_a, delta_b (hiệu số trung bình cần phát hiện của từng yếu
    tố, đơn vị kết cục), sd (độ lệch chuẩn kết cục); tuỳ chọn tuong_quan_nen (ρ, ANCOVA; mặc định 0), delta_tuong_tac
    (chỉ để BÁO lực cho tương tác), n (tổng số người đã khai, bội số của 4), alpha, luc."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("delta_a", "hiệu số trung bình cần phát hiện của yếu tố A"),
                       ("delta_b", "hiệu số trung bình cần phát hiện của yếu tố B"),
                       ("sd", "độ lệch chuẩn của kết cục")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    rho = _so(tham_so.get("tuong_quan_nen"))
    rho = 0.0 if rho is None else rho
    d_tt = _so(tham_so.get("delta_tuong_tac"))
    n_khai = _so(tham_so.get("n"))
    da, db, sd = so["delta_a"], so["delta_b"], so["sd"]
    try:
        kq = co_mau_giai_thua(da, db, sd, rho, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 8 or int(n_khai) % 4 or n_khai > N_GIAI_THUA_TOI_DA:
                raise ValueError("n (tổng số người) phải là số nguyên ≥ 8, bội số của 4 — bốn ô bằng nhau")
            n_ = int(n_khai)
            la, lb = (luc_giai_thua(n_, d, sd, rho, alpha) for d in (da, db))
            if min(la, lb) < luc:
                loi.append(f"n={n_} chỉ đạt lực {_pt(la)} (yếu tố A) và {_pt(lb)} (yếu tố B) — cần ≥ "
                           f"{_nghin(kq['n'])} người cho lực {_pt(luc, 0)} ở cả hai yếu tố")
            kq = {**kq, "n": n_, "moi_o": n_ // 4, "moi_nhanh_bien": n_ // 2, "luc_a": la, "luc_b": lb,
                  "luc": min(la, lb)}
        if d_tt is not None:
            if not (math.isfinite(d_tt) and d_tt != 0):
                raise ValueError("delta_tuong_tac phải là số hữu hạn ≠ 0")
            kq["luc_tuong_tac"] = luc_giai_thua(kq["n"], d_tt, sd, rho, alpha, he_so_var=16.0)
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    ancova = (f", tương quan kết cục–giá trị nền ρ {_vs(rho)} (ANCOVA, nhân phương sai với 1 − ρ²)" if rho else
              " (không tính lợi ích của hiệu chỉnh giá trị nền)")
    tuong_tac = (f"; lực cho TƯƠNG TÁC cỡ {_vs(abs(d_tt))} chỉ {_pt(kq['luc_tuong_tac'])} — thử nghiệm KHÔNG đủ lực "
                 "phát hiện tương tác" if d_tt is not None else "")
    # «lực mẫu», «công thức» (17/12/2026): CONSORT giai thừa 2023 mục 7a đòi nêu cách tính cỡ mẫu và giả định tương tác
    mo_ta = (f"{_nghin(kq['n'])} người ({_nghin(kq['moi_o'])} mỗi nhóm điều trị trong bốn nhóm, "
             f"{_nghin(kq['moi_nhanh_bien'])} mỗi nhánh của từng so sánh chính) cho thử nghiệm giai thừa 2 × 2 — "
             f"lực mẫu {_pt(kq['luc_a'])} phát hiện hiệu số {_vs(abs(da))} của yếu tố A và {_pt(kq['luc_b'])} "
             f"phát hiện hiệu số {_vs(abs(db))} của yếu tố B trong phân tích giai thừa (hiệu chỉnh yếu tố kia), "
             f"độ lệch chuẩn {_vs(sd)}{ancova}; công thức N = 4(z₁₋α/₂ + z₁₋β)²σ²(1 − ρ²)/Δ² cho mỗi yếu tố, lấy "
             f"N lớn hơn (Montgomery 2003), α hai phía {_vs(alpha)} cho mỗi so sánh chính; giả định không tương "
             f"tác giữa hai yếu tố — phát hiện tương tác cùng độ lớn cần khoảng 4 lần cỡ mẫu{tuong_tac}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [_nghin(kq["n"]) + " người"]}


# ───────────────────────────────────────────────── trọng số nghịch đảo xác suất điều trị theo điểm xu hướng (Austin
#2021) : 06/12/2026 (phần B M3 đánh giá cổng G6 — kịch bản trọn vòng thuan_tap_diem_xu_huong). Lưới tích phân hình thang
#trên : X ~ N(0, 1), [−9; 9], bước 0,01 (đo 06/12/2026: VIF lệch < 1e-5 tương đối so với bước 0,005 khi c ≤ 0,83).
_IPTW_BUOC = 0.01
_IPTW_X = tuple(-9 + i * _IPTW_BUOC for i in range(int(round(18 / _IPTW_BUOC)) + 1))
_IPTW_W = tuple(_N.pdf(x) * _IPTW_BUOC * (0.5 if i in (0, len(_IPTW_X) - 1) else 1.0) for i, x in enumerate(_IPTW_X))
#: Bảng 1 của Austin 2021 (PMID 34510501): hồi quy phân vị log(VIF) = chặn + b₁·c + b₂·c² + hệ số tỷ lệ điều trị (biến
#: phân loại 0,1…0,9, mốc 0,1 = 0); áp dụng cho c trong [0,55; 0,95] (miền mô phỏng của bài).
_AUSTIN_BANG_1 = {
    "ATE": (10.88, -34.53, 28.03, {1: 0.0, 2: -0.16, 3: -0.25, 4: -0.34, 5: -0.36, 6: -0.36, 7: -0.21, 8: -0.18,
                                   9: 0.0}),
    "ATT": (8.65, -29.9, 24.84, {1: 0.0, 2: 0.09, 3: 0.24, 4: 0.36, 5: 0.39, 6: 0.48, 7: 0.55, 8: 0.61, 9: 0.66}),
}
TRONG_SO_IPTW = ("ATE", "ATT")
N_IPTW_TOI_DA = 10_000_000


def _expit(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def _iptw_he_so_chan(he_so_doc: float, ty_le: float) -> List[float]:
    """Điểm xu hướng e(x) = expit(a₀ + a₁·x) trên lưới, a₀ (Newton) sao cho E[e(X)] = tỷ lệ điều trị."""
    a0 = math.log(ty_le / (1 - ty_le))
    e: List[float] = []
    for _ in range(100):
        e = [_expit(a0 + he_so_doc * x) for x in _IPTW_X]
        f = sum(w * ei for w, ei in zip(_IPTW_W, e)) - ty_le
        buoc = f / sum(w * ei * (1 - ei) for w, ei in zip(_IPTW_W, e))
        a0 -= buoc
        if abs(buoc) < 1e-13:
            break
    return [_expit(a0 + he_so_doc * x) for x in _IPTW_X]


def _iptw_c(e: List[float], ty_le: float) -> float:
    """c-statistic THẬT của mô hình điểm xu hướng: P(e của người điều trị > e của người không điều trị)."""
    tich_luy, c = 0.0, 0.0
    for w, ei in zip(_IPTW_W, e):
        m = w * (1 - ei) / (1 - ty_le)
        c += w * ei / ty_le * (tich_luy + m / 2)
        tich_luy += m
    return c


def vif_iptw_bang_1(ty_le_dieu_tri: float, c_statistic: float, trong_so: str = "ATE") -> Optional[float]:
    """VIF theo phương trình hồi quy Bảng 1 của Austin 2021; None khi ngoài miền của bài (c ngoài [0,55; 0,95] hoặc tỷ
    lệ điều trị làm tròn tới 0,1 ra ngoài 0,1…0,9 — bài làm tròn 0,67 thành 0,70 ở ca minh hoạ)."""
    muc = round(ty_le_dieu_tri * 10)
    if trong_so not in _AUSTIN_BANG_1 or not 0.55 <= c_statistic <= 0.95 or muc not in _AUSTIN_BANG_1[trong_so][3]:
        return None
    b0, b1, b2, ty_le = _AUSTIN_BANG_1[trong_so]
    return math.exp(b0 + b1 * c_statistic + b2 * c_statistic ** 2 + ty_le[muc])


def vif_iptw(ty_le_dieu_tri: float, c_statistic: float, trong_so: str = "ATE") -> Dict[str, Any]:
    """Hệ số phóng đại phương sai (VIF, Zhou 2020 — trích ở Austin 2021, PMID 34510501) của phân tích có trọng số điểm
    xu hướng, ước lượng ở pha thiết kế từ TỶ LỆ ĐIỀU TRỊ π và c-STATISTIC dự kiến của mô hình điểm xu hướng.

    Hai cách, lấy giá trị LỚN HƠN (bảo thủ — bài cho thấy hai cách lệch nhau khi c cao):
    (1) giải tích: đúng mô hình mô phỏng chính của bài (§3.1 — một hiệp biến X ~ N(0, 1), logit e(X) = a₀ + a₁X, a₁ chọn
        để c-statistic THẬT bằng c, a₀ để E[e] = π). VIF của Zhou ở mẫu lớn: ATE — π(1 − π)·(E[1/e] + E[1/(1 − e)]);
        ATT — (1 − π) + (1 − π)·E[e²/(1 − e)]/π (suy từ định nghĩa VIF của Zhou với w = 1/e, 1/(1 − e) và w = 1,
        e/(1 − e)); tích phân hình thang trên lưới thay cho mô phỏng 1 000 000 người. c = 0,5 (không nhiễu) ⇒ VIF = 1.
    (2) phương trình hồi quy Bảng 1 của bài (khi trong miền).
    Trả {vif, vif_giai_tich, vif_bang_1, he_so_doc}."""
    if trong_so not in TRONG_SO_IPTW:
        raise ValueError(f"trong_so phải là một trong {TRONG_SO_IPTW} (bộ máy G6 ước lượng ATE/ATT)")
    if not 0.05 <= ty_le_dieu_tri <= 0.95:
        raise ValueError("ty_le_dieu_tri phải trong [0,05; 0,95]")
    if not 0.5 <= c_statistic <= 0.95:
        raise ValueError("c_statistic của mô hình điểm xu hướng phải trong [0,5; 0,95] (miền mô phỏng của Austin 2021)")
    lo, hi = 0.0, 12.0
    if c_statistic > 0.5:
        for _ in range(60):
            giua = (lo + hi) / 2
            lo, hi = (giua, hi) if _iptw_c(_iptw_he_so_chan(giua, ty_le_dieu_tri), ty_le_dieu_tri) < c_statistic \
                else (lo, giua)
    a1 = (lo + hi) / 2 if c_statistic > 0.5 else 0.0
    e = _iptw_he_so_chan(a1, ty_le_dieu_tri)
    p = ty_le_dieu_tri
    if trong_so == "ATE":
        giai_tich = p * (1 - p) * sum(w * (1 / ei + 1 / (1 - ei)) for w, ei in zip(_IPTW_W, e))
    else:
        giai_tich = (1 - p) + (1 - p) * sum(w * ei * ei / (1 - ei) for w, ei in zip(_IPTW_W, e)) / p
    giai_tich = max(1.0, giai_tich)
    bang_1 = vif_iptw_bang_1(p, c_statistic, trong_so)
    return {"vif": max(giai_tich, bang_1 or 0.0), "vif_giai_tich": giai_tich, "vif_bang_1": bang_1, "he_so_doc": a1}


def _kiem_iptw(ket_cuc: str, ts: Mapping[str, float], alpha: float) -> None:
    if not 0 < alpha < 1:
        raise ValueError("alpha phải trong (0, 1)")
    if ket_cuc == "nhi_phan":
        if not (0 < ts["p0"] < 1 and 0 < ts["p1"] < 1) or abs(ts["p1"] - ts["p0"]) < 1e-9:
            raise ValueError("p0, p1 phải trong (0, 1) và khác nhau")
    elif not (ts["sd"] > 0 and ts["hieu_ung"] != 0):
        raise ValueError("sd phải > 0 và hieu_ung ≠ 0")


def n_rct_iptw(ket_cuc: str, ts: Mapping[str, float], ty_le: float, alpha: float = 0.05, luc: float = 0.80) -> float:
    """N (thực, TỔNG) của thử nghiệm ngẫu nhiên hai nhóm cùng tỷ lệ điều trị π — bước 3 của Austin 2021. Nhị phân: xấp
    xỉ chuẩn so sánh hai tỷ lệ độc lập với cỡ mẫu không bằng nhau (khái quát của Fleiss, Tytun & Ury 1980, PMID
    26625475), KHÔNG hiệu chỉnh liên tục — phân tích IPTW là kiểm định Wald của mô hình có trọng số, không phải χ²
        Yates: N = [z₁₋α/₂·√(p̄q̄(1/π + 1/(1 − π))) + z₁₋β·√(p₁q₁/π + p₀q₀/(1 − π))]² / (p₁ − p₀)²,  p̄ = πp₁ + (1 −
    π)p₀ (π = 0,5 ⇒ đúng 2 × n_two_proportion của G3). Liên tục: N = (z₁₋α/₂ + z₁₋β)²·σ²·(1/π + 1/(1 − π))/δ²."""
    _kiem_iptw(ket_cuc, ts, alpha)
    za, zb = _N.inv_cdf(1 - alpha / 2), _N.inv_cdf(luc)
    pi = ty_le
    if ket_cuc == "nhi_phan":
        p0, p1 = ts["p0"], ts["p1"]
        pb = pi * p1 + (1 - pi) * p0
        return ((za * math.sqrt(pb * (1 - pb) * (1 / pi + 1 / (1 - pi)))
                 + zb * math.sqrt(p1 * (1 - p1) / pi + p0 * (1 - p0) / (1 - pi))) ** 2 / (p1 - p0) ** 2)
    return (za + zb) ** 2 * ts["sd"] ** 2 * (1 / pi + 1 / (1 - pi)) / ts["hieu_ung"] ** 2


def luc_rct_iptw(n_hieu_dung: float, ket_cuc: str, ts: Mapping[str, float], ty_le: float,
                 alpha: float = 0.05) -> float:
    """Lực hai phía của N HIỆU DỤNG (= N/VIF) — nghịch đảo đúng công thức của `n_rct_iptw`."""
    _kiem_iptw(ket_cuc, ts, alpha)
    za, pi = _N.inv_cdf(1 - alpha / 2), ty_le
    if ket_cuc == "nhi_phan":
        p0, p1 = ts["p0"], ts["p1"]
        pb = pi * p1 + (1 - pi) * p0
        zb = ((abs(p1 - p0) * math.sqrt(n_hieu_dung) - za * math.sqrt(pb * (1 - pb) * (1 / pi + 1 / (1 - pi))))
              / math.sqrt(p1 * (1 - p1) / pi + p0 * (1 - p0) / (1 - pi)))
    else:
        zb = abs(ts["hieu_ung"]) * math.sqrt(n_hieu_dung) / (ts["sd"] * math.sqrt(1 / pi + 1 / (1 - pi))) - za
    return _N.cdf(zb)


def co_mau_iptw(ket_cuc: str, ts: Mapping[str, float], ty_le_dieu_tri: float, c_statistic: float,
                trong_so: str = "ATE", alpha: float = 0.05, luc: float = 0.80) -> Dict[str, Any]:
    """Austin 2021 (PMID 34510501), bốn bước: c-statistic + tỷ lệ điều trị dự kiến → VIF → N của RCT hai nhóm cùng tỷ
    lệ điều trị → N = ⌈N_RCT × VIF⌉ người phân tích được. Lực báo theo N hiệu dụng N/VIF."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    v = vif_iptw(ty_le_dieu_tri, c_statistic, trong_so)
    n_rct = n_rct_iptw(ket_cuc, ts, ty_le_dieu_tri, alpha, luc)
    thuc = n_rct * v["vif"]
    n = max(4, math.ceil(thuc - 1e-9))
    if n > N_IPTW_TOI_DA:
        raise ValueError(f"cỡ mẫu vượt {N_IPTW_TOI_DA} người — kiểm lại hiệu ứng/c-statistic (VIF {v['vif']:.2f})")
    return {"n": n, "n_thuc": thuc, "n_rct": n_rct, **v, "n_dieu_tri": round(n * ty_le_dieu_tri),
            "luc": luc_rct_iptw(n / v["vif"], ket_cuc, ts, ty_le_dieu_tri, alpha)}


def _tinh_iptw(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh điểm xu hướng IPTW của `tinh`: ket_cuc «nhi_phan» (p0 + p1 hoặc rr) | «lien_tuc» (sd, hieu_ung);
    ty_le_dieu_tri, c_statistic, trong_so (ATE mặc định | ATT), tuỳ chọn n (TỔNG số người đã khai), alpha, luc."""
    ket_cuc = str(tham_so.get("ket_cuc") or "nhi_phan")
    loi: List[str] = []
    if ket_cuc not in ("nhi_phan", "lien_tuc"):
        # báo cùng lượt với khoá số sai/thiếu (một lượt sửa thấy hết lỗi); khoá số kiểm theo kiểu suy từ khoá đã khai
        loi.append(f"co_mau.tham_so.ket_cuc phải là «nhi_phan» hoặc «lien_tuc» (đang là «{ket_cuc}»)")
        ket_cuc = "lien_tuc" if "sd" in tham_so or "hieu_ung" in tham_so else "nhi_phan"
    so: Dict[str, Optional[float]] = {}
    can = [("ty_le_dieu_tri", "tỷ lệ người được điều trị/phơi nhiễm dự kiến trong quần thể nghiên cứu"),
           ("c_statistic", "c-statistic dự kiến của mô hình điểm xu hướng (y văn, nghiên cứu thử hoặc giả định "
                           "ghi rõ)")]
    if ket_cuc == "nhi_phan":
        can.append(("p0", "tỷ lệ kết cục ở nhóm không điều trị"))
        if _so(tham_so.get("p1")) is None and _so(tham_so.get("rr")) is not None and _so(tham_so.get("p0")) is not None:
            tham_so = {**tham_so, "p1": _so(tham_so["p0"]) * _so(tham_so["rr"])}
        can.append(("p1", "tỷ lệ kết cục ở nhóm điều trị (hoặc khai «rr» cùng p0)"))
    else:
        can += [("sd", "độ lệch chuẩn của kết cục"), ("hieu_ung", "hiệu trung bình cần phát hiện")]
    for khoa, nhan in can:
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    trong_so = str(tham_so.get("trong_so") or "ATE").upper()
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    ts = {k: v for k, v in so.items() if k not in ("ty_le_dieu_tri", "c_statistic")}
    try:
        kq = co_mau_iptw(ket_cuc, ts, so["ty_le_dieu_tri"], so["c_statistic"], trong_so, alpha, luc)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 4:
                raise ValueError("n (tổng số người) phải là số nguyên ≥ 4")
            luc_khai = luc_rct_iptw(n_khai / kq["vif"], ket_cuc, ts, so["ty_le_dieu_tri"], alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Austin 2021, VIF "
                           f"{_vn(kq['vif'], 3)}) — cần ≥ {_nghin(kq['n'])} người")
            kq = {**kq, "n": int(n_khai), "n_dieu_tri": round(int(n_khai) * so["ty_le_dieu_tri"]), "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    hieu = (f"tỷ lệ kết cục {_vs(ts['p1'])} so với {_vs(ts['p0'])}" if ket_cuc == "nhi_phan"
            else f"hiệu trung bình {_vs(ts['hieu_ung'])} (độ lệch chuẩn {_vs(ts['sd'])})")
    b1 = f"; bảng tra của bài đó cho {_vn(kq['vif_bang_1'], 3)}" if kq["vif_bang_1"] is not None else \
        "; ngoài miền bảng tra của bài đó"
    canh = (" — cảnh báo: VIF ≥ 2, cỡ mẫu hiệu dụng còn dưới một nửa (Austin 2021 Hình 2)" if kq["vif"] >= 2 else "")
    mo_ta = (f"{_nghin(kq['n'])} người (khoảng {_nghin(kq['n_dieu_tri'])} người điều trị), tính theo Austin 2021: cỡ "
             f"mẫu thử nghiệm ngẫu nhiên hai nhóm cùng tỷ lệ điều trị {_vs(so['ty_le_dieu_tri'])} là "
             f"{_nghin(math.ceil(kq['n_rct'] - 1e-9))} người ({hieu}, α hai phía {_vs(alpha)}), nhân hệ số phóng đại "
             f"phương sai {_vn(kq['vif'], 3)} của trọng số {trong_so} với c-statistic mô hình điểm xu hướng "
             f"{_vs(so['c_statistic'])} (giải tích {_vn(kq['vif_giai_tich'], 3)}{b1}; lấy giá trị lớn hơn); lực "
             f"{_pt(kq['luc'])} theo cỡ mẫu hiệu dụng{canh}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ───────────────────────────────────────────── kết cục đếm, hồi quy nhị thức âm có offset thời gian (Zhu & Lakkis 2014)
#: 06/12/2026 (phần B M4 đánh giá cổng G6 — kịch bản trọn vòng rct_nhi_thuc_am). Ba cách tính phương sai dưới H0 của
#: bài: 1 = tỷ suất nhóm chứng cho cả hai nhóm · 2 = bằng phương sai dưới H1 · 3 = tỷ suất gộp có trọng số phân bổ.
#: Bài khuyên phương pháp 2 hoặc 3 (chính xác hơn phương pháp 1 trong mô phỏng của bài) — mặc định 3.
PHUONG_PHAP_NB = (1, 2, 3)
N_NB_TOI_DA = 10_000_000


def _v_nb(mu_t: float, r_a: float, r_b: float, theta: float, k: float) -> float:
    """Phương sai (nhân n₀) của log tỷ số tỷ suất ước lượng bằng hồi quy nhị thức âm — Zhu & Lakkis 2014:
    V = (1/μt)·(1/r_a + 1/(θ·r_b)) + (1 + θ)·k/θ. r_a, r_b là tỷ suất của nhóm chứng và nhóm can thiệp dùng cho phương
    sai đó; θ = n₁/n₀; k là tham số phân tán (Var(Y) = μ + k·μ²)."""
    return (1 / mu_t) * (1 / r_a + 1 / (theta * r_b)) + (1 + theta) * k / theta


def _kiem_nb(r0: float, irr: float, k: float, mu_t: float, theta: float, alpha: float, phuong_phap: int) -> None:
    if not (r0 > 0 and math.isfinite(r0)) or not (irr > 0 and math.isfinite(irr)) or abs(irr - 1) < 1e-9:
        raise ValueError("r0 phải > 0 và irr phải > 0, ≠ 1")
    if not (k >= 0 and math.isfinite(k)):
        raise ValueError("k (tham số phân tán, Var = μ + kμ²) phải ≥ 0 — k = 0 là Poisson")
    if not (mu_t > 0 and math.isfinite(mu_t)) or not (theta > 0 and math.isfinite(theta)) or not 0 < alpha < 1:
        raise ValueError("mu_t (thời gian theo dõi trung bình) và ty_le_phan_bo (θ = n₁/n₀) phải > 0; 0 < alpha < 1")
    if phuong_phap not in PHUONG_PHAP_NB:
        raise ValueError(f"phuong_phap phải là một trong {PHUONG_PHAP_NB} (Zhu & Lakkis 2014)")


def _v0_v1_nb(r0: float, irr: float, k: float, mu_t: float, theta: float, phuong_phap: int) -> tuple:
    r1 = r0 * irr
    v1 = _v_nb(mu_t, r0, r1, theta, k)
    if phuong_phap == 1:
        v0 = _v_nb(mu_t, r0, r0, theta, k)
    elif phuong_phap == 2:
        v0 = v1
    else:
        r_gop = (r0 + theta * r1) / (1 + theta)
        v0 = _v_nb(mu_t, r_gop, r_gop, theta, k)
    return v0, v1


def luc_nhi_thuc_am(n: float, r0: float, irr: float, k: float, mu_t: float, theta: float = 1.0,
                    alpha: float = 0.05, phuong_phap: int = 3) -> float:
    """Lực hai phía với TỔNG `n` người (n₀ = n/(1 + θ) ở nhóm chứng) — nghịch đảo đúng công thức của Zhu & Lakkis 2014:
    Φ([√n₀·|log IRR| − z₁₋α/₂·√V₀] / √V₁)."""
    _kiem_nb(r0, irr, k, mu_t, theta, alpha, phuong_phap)
    if not n > 0:
        raise ValueError("tổng số người phải > 0")
    v0, v1 = _v0_v1_nb(r0, irr, k, mu_t, theta, phuong_phap)
    n0 = n / (1 + theta)
    return _N.cdf((math.sqrt(n0) * abs(math.log(irr)) - _N.inv_cdf(1 - alpha / 2) * math.sqrt(v0)) / math.sqrt(v1))


def co_mau_nhi_thuc_am(r0: float, irr: float, k: float, mu_t: float, theta: float = 1.0, alpha: float = 0.05,
                       luc: float = 0.80, phuong_phap: int = 3) -> Dict[str, Any]:
    """Zhu & Lakkis 2014 (PMID 24038204): n₀ = ⌈(z₁₋α/₂·√V₀ + z₁₋β·√V₁)² / log²(IRR)⌉ người nhóm chứng,
    n₁ = ⌈θ·n₀⌉ người nhóm can thiệp; N = n₀ + n₁ người PHÂN TÍCH ĐƯỢC. μt là thời gian theo dõi trung bình mỗi
    người (cùng đơn vị thời gian với tỷ suất r0) — người bỏ cuộc sớm vẫn vào phân tích với offset log thời gian
    thực của họ, nên μt đã gồm phần theo dõi ngắn lại; người mất hẳn (không có số liệu) bù riêng ở G3."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_nb(r0, irr, k, mu_t, theta, alpha, phuong_phap)
    v0, v1 = _v0_v1_nb(r0, irr, k, mu_t, theta, phuong_phap)
    thuc = (_N.inv_cdf(1 - alpha / 2) * math.sqrt(v0) + _N.inv_cdf(luc) * math.sqrt(v1)) ** 2 / math.log(irr) ** 2
    n0 = max(2, math.ceil(thuc - 1e-9))
    n1 = max(2, math.ceil(theta * n0 - 1e-9))
    if n0 + n1 > N_NB_TOI_DA:
        raise ValueError(f"cỡ mẫu vượt {N_NB_TOI_DA} người — kiểm lại IRR/tỷ suất/độ phân tán")
    return {"n": n0 + n1, "n0": n0, "n1": n1, "n0_thuc": thuc, "v0": v0, "v1": v1, "r1": r0 * irr,
            "bien_co_ky_vong": (n0 * r0 + n1 * r0 * irr) * mu_t,
            "luc": luc_nhi_thuc_am(n0 + n1, r0, irr, k, mu_t, theta, alpha, phuong_phap)}


def _tinh_nhi_thuc_am(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh kết cục đếm của `tinh` (Zhu & Lakkis 2014): r0 (tỷ suất biến cố nhóm chứng mỗi đơn vị thời gian), irr
    (hoặc r1), k (tham số phân tán), mu_t (thời gian theo dõi trung bình mỗi người, cùng đơn vị với r0); tuỳ chọn
    ty_le_phan_bo θ = n₁/n₀ (mặc định 1), phuong_phap 1|2|3 (mặc định 3), n (TỔNG số người đã khai), alpha, luc."""
    loi: List[str] = []
    if _so(tham_so.get("irr")) is None and _so(tham_so.get("r1")) is not None and _so(tham_so.get("r0")):
        tham_so = {**tham_so, "irr": _so(tham_so["r1"]) / _so(tham_so["r0"])}
    so: Dict[str, Optional[float]] = {}
    for khoa, nhan in (("r0", "tỷ suất biến cố ở nhóm chứng mỗi đơn vị thời gian (y văn/nghiên cứu thử)"),
                       ("irr", "tỷ số tỷ suất cần phát hiện, ≠ 1 (hoặc khai «r1» cùng r0)"),
                       ("k", "tham số phân tán của nhị thức âm (Var = μ + kμ²; y văn, nghiên cứu thử hoặc giả định ghi "
                             "rõ)"),
                       ("mu_t", "thời gian theo dõi trung bình dự kiến mỗi người, cùng đơn vị thời gian với r0")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    pp_raw = tham_so.get("phuong_phap", 3)
    pp = _so(pp_raw)
    if pp is None or int(pp) != pp or int(pp) not in PHUONG_PHAP_NB:
        loi.append(f"co_mau.tham_so.phuong_phap phải là 1, 2 hoặc 3 (Zhu & Lakkis 2014; đang là «{pp_raw}»)")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    pp = int(pp)
    theta = _so(tham_so.get("ty_le_phan_bo"))
    theta = 1.0 if theta is None else theta
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    n_khai = _so(tham_so.get("n"))
    try:
        kq = co_mau_nhi_thuc_am(so["r0"], so["irr"], so["k"], so["mu_t"], theta, alpha, luc, pp)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 4:
                raise ValueError("n (tổng số người) phải là số nguyên ≥ 4")
            luc_khai = luc_nhi_thuc_am(n_khai, so["r0"], so["irr"], so["k"], so["mu_t"], theta, alpha, pp)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Zhu & Lakkis 2014) — cần ≥ "
                           f"{_nghin(kq['n'])} người")
            n0 = round(n_khai / (1 + theta))
            kq = {**kq, "n": int(n_khai), "n0": n0, "n1": int(n_khai) - n0, "luc": luc_khai}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    phan_bo = "phân bổ 1:1" if abs(theta - 1) < 1e-12 else f"tỷ lệ phân bổ can thiệp/chứng {_vs(theta)}"
    mo_ta = (f"{_nghin(kq['n'])} người ({_nghin(kq['n0'])} nhóm chứng, {_nghin(kq['n1'])} nhóm can thiệp), tính theo "
             f"Zhu & Lakkis 2014 cho hồi quy nhị thức âm có offset thời gian theo dõi (phương pháp {pp} của bài cho "
             f"phương sai dưới giả thuyết không); lực mẫu {_pt(kq['luc'])} phát hiện tỷ số tỷ suất {_vs(so['irr'])} "
             f"với tỷ suất nhóm chứng {_vs(so['r0'])} mỗi đơn vị thời gian, thời gian theo dõi trung bình "
             f"{_vs(so['mu_t'])}, tham số phân tán k = {_vs(so['k'])} ({phan_bo}, α hai phía {_vs(alpha)})")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ─────────────────────────────────────────── đồng thuận hai phương pháp đo, Bland–Altman có ngưỡng định trước (Lu 2016)
#: 06/12/2026 (phần B M5 đánh giá cổng G6 — kịch bản trọn vòng cat_ngang_dong_thuan).
N_BA_TOI_DA = 1_000_000


def _kiem_ba(nguong: float, sd_hieu: float, chech: float, alpha: float, muc_dong_thuan: float) -> float:
    """Kiểm tham số và trả z₁₋γ/₂. Giới hạn đồng thuận KỲ VỌNG |μ| + z·σ đã chạm/vượt Δ ⇒ không cỡ mẫu nào cho KTC nằm
    trong ±Δ với lực mong muốn (lực tiến về 0 khi n tăng) — báo lỗi thay vì tìm vô hạn."""
    for ten, x in (("nguong_lam_sang", nguong), ("sd_hieu", sd_hieu), ("chech", chech)):
        if not math.isfinite(x):
            raise ValueError(f"{ten} phải là số hữu hạn")
    if not nguong > 0:
        raise ValueError("nguong_lam_sang (Δ, ngưỡng chấp nhận lâm sàng) phải > 0")
    if not sd_hieu > 0:
        raise ValueError("sd_hieu (độ lệch chuẩn kỳ vọng của hiệu hai phép đo) phải > 0")
    if not 0 < alpha < 1 or not 0 < muc_dong_thuan < 1:
        raise ValueError("0 < alpha < 1 và 0 < muc_dong_thuan < 1")
    z = _N.inv_cdf(1 - (1 - muc_dong_thuan) / 2)
    if abs(chech) + z * sd_hieu >= nguong:
        gh = _vs(round(abs(chech) + z * sd_hieu, 4))
        raise ValueError(f"giới hạn đồng thuận kỳ vọng |μ| + {_vs(round(z, 2))}·σ = {gh} đã chạm/vượt Δ = "
                         f"{_vs(nguong)} — không cỡ mẫu nào kết luận được đồng thuận; xem lại Δ, độ chệch hoặc σ")
    return z


#: Sai số chuẩn của MỖI giới hạn đồng thuận trong quy tắc kết luận (KTC = giới hạn ± t₁₋α/₂,ₙ₋₁·SE) — lực phải tính cho
#: ĐÚNG quy tắc mà phân tích sẽ áp. «bland_altman_1999»: SE ≈ √(3s²/n) (Bland & Altman 1999, PMID 10501650) — công thức
#: G6 tính KTC (`mo_hinh_dong_thuan.bland_altman`), MẶC ĐỊNH. «lu_2016»: SE = s·√(1/n + z²/(2(n − 1))) (Lu 2016, PMID
#: 27838682 — phương sai của d̄ ± z·s).
SE_GIOI_HAN = {"bland_altman_1999": "SE ≈ √(3s²/n), Bland & Altman 1999",
               "lu_2016": "SE = s·√(1/n + z²/(2(n − 1))), Lu 2016"}


def _he_so_se(n: int, z: float, se_gioi_han: str) -> float:
    if se_gioi_han == "bland_altman_1999":
        return math.sqrt(3 / n)
    if se_gioi_han == "lu_2016":
        return math.sqrt(1 / n + z * z / (2 * (n - 1)))
    raise ValueError(f"se_gioi_han phải là một trong {', '.join(SE_GIOI_HAN)} — nhận {se_gioi_han!r}")


def luc_bland_altman(n: int, nguong: float, sd_hieu: float, chech: float = 0.0, alpha: float = 0.05,
                     muc_dong_thuan: float = 0.95, se_gioi_han: str = "bland_altman_1999") -> float:
    """Lực CHÍNH XÁC của quy tắc kết luận đồng thuận Lu 2016 (PMID 27838682): kết luận đồng thuận khi cận ngoài KTC
    1 − α của CẢ HAI giới hạn đồng thuận nằm trong ±Δ, KTC = (d̄ ± z·s) ± t₁₋α/₂,ₙ₋₁·s·c(n). Vì d̄ ~ N(μ, σ²/n) độc lập
    với u = (n − 1)s²/σ² ~ χ²ₙ₋₁: lực = ∫ [Φ((Δ − s·k − μ)/(σ/√n)) − Φ((−Δ + s·k − μ)/(σ/√n))]⁺ dF(u),
    s = σ√(u/(n − 1)), k = z + t·c(n), c theo `se_gioi_han` (SE_GIOI_HAN). Tích phân một chiều trên miền s·k < Δ.

    06/12/2026 (đối chiếu ngoài): với c của Lu, hàm tái hiện đúng ví dụ của Lu 2016 mà sổ tay MedCalc in lại (độ chệch
    0,001167 · σ 0,001129 · Δ 0,004 · α 0,05 · lực 80% ⇒ 83 người; n = 82 chỉ đạt 79,98%). Bản trước dùng xấp xỉ t
    không trung tâm β = T(t; τ₁) + T(t; τ₂) ⇒ 79 người cho chính ví dụ đó (thiếu cỡ mẫu; lực thật của 79 là 78,6%).
    ImportError khi thiếu scipy."""
    from scipy import integrate, stats  # noqa: PLC0415 — nạp trễ: bộ tính khác không cần scipy

    z = _kiem_ba(nguong, sd_hieu, chech, alpha, muc_dong_thuan)
    if int(n) != n or n < 3:
        raise ValueError("n phải là số nguyên ≥ 3")
    n = int(n)
    df = n - 1
    k = z + float(stats.t.ppf(1 - alpha / 2, df)) * _he_so_se(n, z, se_gioi_han)
    sm = sd_hieu / math.sqrt(n)

    def mat_do(u: float) -> float:
        s_k = sd_hieu * math.sqrt(u / df) * k
        p = float(stats.norm.cdf((nguong - s_k - chech) / sm) - stats.norm.cdf((-nguong + s_k - chech) / sm))
        return max(p, 0.0) * float(stats.chi2.pdf(u, df))

    u_max = df * (nguong / (sd_hieu * k)) ** 2  # ngoài miền này s·k ≥ Δ ⇒ không kết luận được đồng thuận
    # điểm ngắt tại mốc phân phối χ² để quad không bỏ sót đỉnh hẹp khi n lớn
    diem = [x for x in (df - 4 * math.sqrt(2 * df), df, df + 4 * math.sqrt(2 * df)) if 0 < x < u_max]
    v, _sai_so = integrate.quad(mat_do, 0.0, u_max, points=diem or None, limit=400)
    return min(max(v, 0.0), 1.0)


def co_mau_bland_altman(nguong: float, sd_hieu: float, chech: float = 0.0, alpha: float = 0.05, luc: float = 0.80,
                        muc_dong_thuan: float = 0.95, se_gioi_han: str = "bland_altman_1999") -> Dict[str, Any]:
    """N nhỏ nhất (đối tượng PHÂN TÍCH ĐƯỢC, mỗi người đủ hai phép đo) có lực ≥ `luc` theo Lu 2016 — gấp đôi tới khi đạt
    rồi chia đôi; xác nhận n − 1 chưa đạt (lực tăng theo n khi giới hạn kỳ vọng nằm trong ±Δ)."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_ba(nguong, sd_hieu, chech, alpha, muc_dong_thuan)

    _he_so_se(3, 1.96, se_gioi_han)  # kiểm tên sớm

    def dat(n_: int) -> bool:
        return luc_bland_altman(n_, nguong, sd_hieu, chech, alpha, muc_dong_thuan, se_gioi_han) >= luc

    thap, cao = 3, 4
    while not dat(cao):
        thap, cao = cao, cao * 2
        if cao > N_BA_TOI_DA:
            raise ValueError(f"cỡ mẫu vượt {N_BA_TOI_DA} người — giới hạn đồng thuận kỳ vọng quá sát Δ")
    if dat(thap):
        cao = thap
    while cao - thap > 1:
        giua = (thap + cao) // 2
        thap, cao = (thap, giua) if dat(giua) else (giua, cao)
    z = _N.inv_cdf(1 - (1 - muc_dong_thuan) / 2)
    return {"n": cao, "luc": luc_bland_altman(cao, nguong, sd_hieu, chech, alpha, muc_dong_thuan, se_gioi_han),
            "se_gioi_han": se_gioi_han,
            "gioi_han_ky_vong": (chech - z * sd_hieu, chech + z * sd_hieu),
            "khoang_dem": nguong - abs(chech) - z * sd_hieu}


def _tinh_dong_thuan(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh đồng thuận hai phương pháp đo của `tinh` (Lu 2016): nguong_lam_sang (Δ, cùng đơn vị phép đo), sd_hieu (σ
    của hiệu), chech (μ kỳ vọng của hiệu — khai 0 nếu không kỳ vọng chệch, KHÔNG mặc định ngầm); tuỳ chọn
    muc_dong_thuan (γ, mặc định 0,95), n (số đối tượng đã khai), alpha (KTC 1 − α của giới hạn), luc, se_gioi_han
    (SE của giới hạn trong quy tắc kết luận — `SE_GIOI_HAN`; mặc định công thức G6 tính)."""
    loi: List[str] = []
    so: Dict[str, Optional[float]] = {}
    for khoa, nhan in (("nguong_lam_sang", "ngưỡng chấp nhận lâm sàng Δ cho hiệu hai phép đo (định trước, có căn cứ)"),
                       ("sd_hieu", "độ lệch chuẩn kỳ vọng của hiệu hai phép đo (y văn/nghiên cứu thử/giả định ghi rõ)"),
                       ("chech", "độ chệch kỳ vọng (trung bình hiệu); khai 0 nếu không kỳ vọng chệch")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    gm = _so(tham_so.get("muc_dong_thuan")) or 0.95
    n_khai = _so(tham_so.get("n"))
    se_k = str(tham_so.get("se_gioi_han") or "bland_altman_1999")
    if se_k not in SE_GIOI_HAN:
        return {"loi": [f"co_mau.tham_so.se_gioi_han phải là một trong {', '.join(SE_GIOI_HAN)} — nhận {se_k!r}"],
                "ket_qua": None, "mo_ta": "", "can_co": []}
    try:
        kq = co_mau_bland_altman(so["nguong_lam_sang"], so["sd_hieu"], so["chech"], alpha, luc, gm, se_k)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 3:
                raise ValueError("n (số đối tượng) phải là số nguyên ≥ 3")
            luc_khai = luc_bland_altman(int(n_khai), so["nguong_lam_sang"], so["sd_hieu"], so["chech"], alpha, gm,
                                        se_k)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Lu 2016) — cần ≥ "
                           f"{_nghin(kq['n'])} người")
            kq = {**kq, "n": int(n_khai), "luc": luc_khai}
    except ImportError:
        return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                "mo_ta": "⚪ bộ tính Bland–Altman cần scipy (tích phân lực chính xác) — môi trường này thiếu; con số ở "
                         "co_mau do thống kê viên tính và khai nguồn"}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    duoi, tren = kq["gioi_han_ky_vong"]
    # cùng lối viết với bộ tính khác («tính theo công thức của …; lực mẫu …») — K17 STROBE 10 đọc «công thức/lực mẫu»
    # để nhận phương pháp tính cỡ mẫu (lượt 4 có mạng 07/12/2026: câu cũ chỉ ghi «lực 80,2%» ⇒ STROBE 10 thiếu)
    mo_ta = (f"{_nghin(kq['n'])} người, mỗi người đo bằng cả hai phương pháp; tính theo công thức lực chính xác của "
             f"quy tắc Lu 2016 cho phân tích Bland–Altman có ngưỡng chấp nhận định trước (KTC giới hạn "
             f"{SE_GIOI_HAN[se_k]}); lực mẫu {_pt(kq['luc'])} để cả hai cận ngoài của KTC {_pt(1 - alpha, 0)} của "
             f"giới hạn đồng thuận {_pt(gm, 0)} nằm trong ±{_vs(so['nguong_lam_sang'])}, với độ chệch kỳ vọng "
             f"{_vs(so['chech'])} và độ lệch chuẩn của hiệu {_vs(so['sd_hieu'])} ⇒ giới hạn đồng thuận kỳ vọng "
             f"{_vs_dau(duoi)} đến {_vs_dau(tren)}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ──────────────────────────────── chuỗi ca (độ chính xác — Rothman & Greenland 2018; KTC Wilson — Newcombe 1998)
def nua_do_rong_wilson(n: int, p: float, alpha: float = 0.05) -> float:
    """Nửa độ rộng KTC (1 − α) score Wilson của tỷ lệ p với n ca: z/(1 + z²/n) · √(p(1 − p)/n + z²/(4n²))."""
    z = _N.inv_cdf(1 - alpha / 2)
    return z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))


def khoang_wilson(n: int, p: float, alpha: float = 0.05) -> tuple:
    """(cận dưới, cận trên) KTC score Wilson kỳ vọng khi tỷ lệ quan sát đúng bằng p — cùng công thức G6 báo."""
    z = _N.inv_cdf(1 - alpha / 2)
    tam = (p + z * z / (2 * n)) / (1 + z * z / n)
    nua = nua_do_rong_wilson(n, p, alpha)
    return max(0.0, tam - nua), min(1.0, tam + nua)


def co_mau_chuoi_ca(p: float, nua_do_rong: float, alpha: float = 0.05) -> Dict[str, Any]:
    """N ca NHỎ NHẤT để nửa độ rộng KTC (1 − α) Wilson của tỷ lệ kỳ vọng p không quá `nua_do_rong` — cỡ mẫu theo độ
    chính xác thay vì lực (Rothman & Greenland 2018, PMID 29912015; Bland 2009, PMID 19808754): chuỗi ca không có nhóm
    so sánh, không kiểm định giả thuyết. KTC score Wilson được khuyến nghị cho một tỷ lệ (Newcombe 1998, PMID 9595616) —
    G6 báo đúng khoảng này. Nửa độ rộng h(n) = z·√(p(1 − p)·n + z²/4)/(n + z²) GIẢM NGẶT theo n: dấu của h′(n) là dấu
    của p(1 − p)(z² − n) − z²/2, luôn âm vì p(1 − p) ≤ 1/4 ⇒ n đầu tiên đạt là n nhỏ nhất (quét tăng dần; đối chiếu
    08/12 với quét «mọi n tới n + 50»: 0/4.851 cặp (p, d) khác nhau — chốt cũ đó là mã chết, đã bỏ)."""
    if not 0 < p < 1:
        raise ValueError("ty_le_ky_vong phải trong (0, 1)")
    if not 0 < nua_do_rong < 0.5:
        raise ValueError("nua_do_rong phải trong (0; 0,5) — ví dụ 0,1 là ±10 điểm phần trăm")
    if not 0 < alpha < 1:
        raise ValueError("alpha phải trong (0, 1)")
    for n in range(2, N_CHUOI_CA_TOI_DA + 1):
        if nua_do_rong_wilson(n, p, alpha) <= nua_do_rong:
            return {"n": n, "nua_do_rong": nua_do_rong_wilson(n, p, alpha), "khoang": khoang_wilson(n, p, alpha)}
    raise ValueError(f"cần hơn {_nghin(N_CHUOI_CA_TOI_DA)} ca — nửa độ rộng quá hẹp")


def _tinh_chuoi_ca(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh chuỗi ca của `tinh`: ty_le_ky_vong (p của kết cục chính — y văn/số liệu cơ sở, ghi nguồn), nua_do_rong (d,
    nửa độ rộng KTC chủ nhiệm chấp nhận); tuỳ chọn n (số ca đã khai — thường là số ca liên tiếp dự kiến trong giai đoạn
    tuyển), alpha. Không có lực: `luc` do G3 truyền bị bỏ qua (không kiểm định giả thuyết)."""
    loi: List[str] = []
    so: Dict[str, Optional[float]] = {}
    for khoa, nhan in (("ty_le_ky_vong", "tỷ lệ kỳ vọng của kết cục chính (y văn/số liệu cơ sở, ghi nguồn)"),
                       ("nua_do_rong", "nửa độ rộng KTC chấp nhận được (vd 0,1 = ±10 điểm phần trăm), chủ nhiệm ấn "
                                       "định trước")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    n_khai = _so(tham_so.get("n"))
    try:
        kq = co_mau_chuoi_ca(so["ty_le_ky_vong"], so["nua_do_rong"], alpha)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 2:
                raise ValueError("n (số ca) phải là số nguyên ≥ 2")
            nua_khai = nua_do_rong_wilson(int(n_khai), so["ty_le_ky_vong"], alpha)
            if nua_khai > so["nua_do_rong"]:
                # hai chữ số thập phân: 77 ca cho ±10,03% — làm tròn một chữ số sẽ in «±10,0% > ±10,0%»
                loi.append(f"n={int(n_khai)} ca chỉ cho nửa độ rộng KTC {_pt(1 - alpha, 0)} ±{_pt(nua_khai, 2)} > "
                           f"±{_pt(so['nua_do_rong'], 2)} (Wilson) — cần ≥ {_nghin(kq['n'])} ca")
            kq = {**kq, "n": int(n_khai), "nua_do_rong": nua_khai,
                  "khoang": khoang_wilson(int(n_khai), so["ty_le_ky_vong"], alpha)}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    duoi, tren = kq["khoang"]
    mo_ta = (f"{_nghin(kq['n'])} ca; tính theo công thức độ chính xác (Rothman & Greenland 2018) thay cho lực mẫu — "
             f"chuỗi ca không có nhóm so sánh, không kiểm định giả thuyết: nửa độ rộng KTC {_pt(1 - alpha, 0)} score "
             f"Wilson (Newcombe 1998) của tỷ lệ kỳ vọng {_pt(so['ty_le_ky_vong'])} là ±{_pt(kq['nua_do_rong'], 2)}, "
             f"không quá ±{_pt(so['nua_do_rong'], 2)} chấp nhận ⇒ KTC kỳ vọng {_pt(duoi)} đến {_pt(tren)}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} ca"]}


# ─────────────────────────────── báo cáo ca lâm sàng (CARE 2013) ───────────────────────────────
def moc_bao_cao_ca(thoi_diem: Any) -> List[float]:
    """Ngày các mốc theo dõi của báo cáo ca: ≥ 2 số hữu hạn, không âm, tăng ngặt (mốc 0 = ngày khám đầu) — sai ⇒
    ValueError. Cùng quy tắc với bộ máy G6 `mo_hinh_mo_ta_ca.phan_tich`."""
    ts = _thoi_diem_do_lap(thoi_diem)
    if ts[0] < 0:
        raise ValueError("thoi_diem không được âm — ngày tính từ mốc 0 (lần khám đầu)")
    return ts


def _tinh_bao_cao_ca(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh báo cáo ca của `tinh`: n (vắng ⇒ 1) phải đúng 1 người bệnh; thoi_diem — ngày các mốc theo dõi định trước.
    Không lực, không độ chính xác: `luc`, `alpha` và hệ số độ nhạy do G3 truyền bị bỏ qua (không có hiệu ứng)."""
    loi: List[str] = []
    n = _so(tham_so.get("n", 1))
    if n is None:
        loi.append(f"co_mau.tham_so.n = {tham_so.get('n')!r} không phải số — báo cáo ca là MỘT người bệnh (CARE 2013)")
    elif n != 1:
        loi.append(f"co_mau.tham_so.n = {tham_so.get('n')!r} — báo cáo ca là MỘT người bệnh (CARE 2013); nhiều người "
                   "bệnh là chuỗi ca (biến thể case_series)")
    try:
        moc = moc_bao_cao_ca(tham_so.get("thoi_diem"))
    except ValueError as exc:
        loi.append(f"co_mau.tham_so.thoi_diem: {exc} — ngày các mốc theo dõi định trước, vd [0, 14, 90, 180]")
        moc = []
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    ngay = ", ".join(_vs(x) for x in moc)
    mo_ta = (f"1 người bệnh — báo cáo ca (CARE 2013): cỡ mẫu một người theo định nghĩa thiết kế, không tính theo lực "
             f"hay độ chính xác vì không kiểm định giả thuyết và không ước lượng cho quần thể; {len(moc)} mốc theo dõi "
             f"định trước ở ngày {ngay} tính từ lần khám đầu")
    return {"loi": [], "ket_qua": {"n": 1, "so_moc": len(moc), "thoi_diem": moc}, "mo_ta": mo_ta,
            "can_co": ["1 người bệnh"]}


# ─────────────────────────────── đồng thuận chuyên gia Delphi (Akins 2005; ACCORD 2024; Diamond 2014)
#: Biên của tham số bộ tính Delphi — dưới 5 thành viên phản hồi ở vòng cuối thì phần trăm đồng ý nhảy bậc 20% (không
#: phân loại được theo ngưỡng 75%); số vòng 2–10 (Diamond 2014: phần lớn nghiên cứu dừng sau số vòng định trước).
DELPHI_N_TOI_THIEU_MIN = 5
DELPHI_VONG_TOI_DA = 10
DELPHI_MOI_TOI_DA = 5000


def co_mau_delphi(n_toi_thieu: int, so_vong: int, p_phan_hoi: float, ty_le_giu: float) -> Dict[str, Any]:
    """Số người MỜI tham gia hội đồng Delphi để vòng cuối còn ít nhất `n_toi_thieu` người phản hồi: vòng 1 phản hồi
    tỷ lệ `p_phan_hoi`, mỗi vòng sau giữ lại tỷ lệ `ty_le_giu` của người phản hồi vòng trước ⇒ tỷ lệ còn lại ở vòng
    cuối c = p_phan_hoi · ty_le_giu^(so_vong − 1), n_moi = ⌈n_toi_thieu / c⌉ (cùng biểu thức bù bỏ cuộc của G3 với
    tỷ lệ bỏ cuộc 1 − c). Trả n_moi, con_lai (c), ky_vong_vong (số người phản hồi kỳ vọng từng vòng, làm tròn xuống —
    thận trọng). ValueError khi tham số ngoài phạm vi."""
    if int(n_toi_thieu) != n_toi_thieu or n_toi_thieu < DELPHI_N_TOI_THIEU_MIN:
        raise ValueError(f"n_toi_thieu phải là số nguyên ≥ {DELPHI_N_TOI_THIEU_MIN}")
    if int(so_vong) != so_vong or not 2 <= so_vong <= DELPHI_VONG_TOI_DA:
        raise ValueError(f"so_vong phải là số nguyên trong [2; {DELPHI_VONG_TOI_DA}] — Delphi cần ít nhất 2 vòng có "
                         "phản hồi nhóm giữa các vòng")
    for ten, x in (("p_phan_hoi", p_phan_hoi), ("ty_le_giu", ty_le_giu)):
        if not 0 < x <= 1:
            raise ValueError(f"{ten} phải trong (0; 1]")
    con_lai = p_phan_hoi * ty_le_giu ** (int(so_vong) - 1)
    n_moi = math.ceil(n_toi_thieu / con_lai - 1e-9)
    if n_moi > DELPHI_MOI_TOI_DA:
        raise ValueError(f"cần mời hơn {_nghin(DELPHI_MOI_TOI_DA)} người — tỷ lệ phản hồi/giữ lại quá thấp")
    ky_vong = [math.floor(n_moi * p_phan_hoi * ty_le_giu ** v + 1e-9) for v in range(int(so_vong))]
    return {"n_moi": n_moi, "con_lai": con_lai, "ky_vong_vong": ky_vong}


def _tinh_delphi(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh đồng thuận Delphi của `tinh`: N = `n_toi_thieu` người phản hồi ở vòng cuối (người phân tích được — G3 bù
    bỏ cuộc 1 − c ra số mời); số mời đã khai `n_moi` (nếu có) không được dưới số bộ tính ra. Không lực: `luc`/`alpha`
    do G3 truyền bị bỏ qua; `nguong_dong_thuan` chỉ kiểm phạm vi (0,5; 1]."""
    loi: List[str] = []
    so = {}
    for khoa, nhan in (("n_toi_thieu", "số thành viên phản hồi tối thiểu ở vòng cuối (Akins 2005: 23)"),
                       ("so_vong", "số vòng Delphi định trước"),
                       ("p_phan_hoi", "tỷ lệ phản hồi vòng 1 kỳ vọng"),
                       ("ty_le_giu", "tỷ lệ giữ lại mỗi vòng sau kỳ vọng"),
                       ("nguong_dong_thuan", "ngưỡng phần trăm đồng ý định nghĩa đồng thuận (Diamond 2014: 75%)")):
        x = _so(tham_so.get(khoa))
        if x is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
        so[khoa] = x
    if not loi and not 0.5 < so["nguong_dong_thuan"] <= 1:
        loi.append(f"co_mau.tham_so.nguong_dong_thuan = {_vs(so['nguong_dong_thuan'])} — phải trong (0,5; 1]: ngưỡng "
                   "không quá một nửa cho phép một mục vừa «đưa vào» vừa «loại»")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    try:
        kq = co_mau_delphi(so["n_toi_thieu"], so["so_vong"], so["p_phan_hoi"], so["ty_le_giu"])
    except ValueError as exc:
        return {"loi": [f"co_mau.tham_so: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    n_khai = _so(tham_so.get("n_moi"))
    if n_khai is not None and n_khai < kq["n_moi"]:
        loi.append(f"co_mau.tham_so.n_moi = {_vs(n_khai)} < {kq['n_moi']} người cần mời để vòng cuối còn ≥ "
                   f"{int(so['n_toi_thieu'])} người phản hồi")
    n, vong = int(so["n_toi_thieu"]), int(so["so_vong"])
    ket_qua = {"n": n, "n_moi": kq["n_moi"], "so_vong": vong, "nguong_dong_thuan": so["nguong_dong_thuan"],
               "p_phan_hoi": so["p_phan_hoi"], "ty_le_giu": so["ty_le_giu"], "con_lai": kq["con_lai"],
               "ky_vong_vong": kq["ky_vong_vong"]}
    mo_ta = (f"Mời {kq['n_moi']} chuyên gia để vòng cuối còn ≥ {n} người phản hồi (Akins 2005): phản hồi vòng 1 "
             f"{_pt(so['p_phan_hoi'], 0)}, giữ lại {_pt(so['ty_le_giu'], 0)} mỗi vòng sau, {vong} vòng ⇒ còn "
             f"{_pt(kq['con_lai'])} số mời ở vòng cuối; kỳ vọng phản hồi từng vòng "
             + ", ".join(str(x) for x in kq["ky_vong_vong"])
             + f"; đồng thuận khi ≥ {_pt(so['nguong_dong_thuan'], 0)} chấm 7–9 (Diamond 2014) — không tính theo lực")
    return {"loi": loi, "ket_qua": ket_qua, "mo_ta": mo_ta,
            "can_co": [f"{kq['n_moi']} chuyên gia được mời", f"{n} người phản hồi ở vòng cuối"]}


# ─────────────────────────────── thử nghiệm ngẫu nhiên thí điểm/khả thi (Cocks & Torgerson 2013; Teare 2014; Wilson)
#: Teare 2014 (PMID 24993581): thí điểm ngoài cần ít nhất 70 người đo được (35 mỗi nhóm) để ước lượng độ lệch chuẩn gộp
#: của kết cục liên tục — mỗi 5 người thêm vào mỗi nhóm sau mức này tăng độ chính xác dưới 10%.
SAN_TEARE_SD = 70
N_THI_DIEM_TOI_DA = 100_000


def co_mau_thi_diem(p: float, nua_do_rong: float, alpha: float = 0.05, uoc_luong_sd: bool = False) -> Dict[str, Any]:
    """N người NGẪU NHIÊN HOÁ nhỏ nhất cho thử nghiệm thí điểm/khả thi hai nhóm 1:1: nửa độ rộng KTC (1 − α) Wilson của
    tỷ lệ khả thi kỳ vọng p (thường là tỷ lệ giữ chân ở mốc cuối, ước lượng trên CẢ mẫu) không quá `nua_do_rong` — cỡ
    mẫu theo khoảng tin cậy thay vì lực (Cocks & Torgerson 2013, PMID 23195919): thí điểm không kiểm định giả thuyết
    hiệu quả. KTC Wilson (Newcombe 1998, PMID 9595616) là khoảng G6 báo. Làm tròn LÊN số chẵn để chia đều hai nhóm.
    `uoc_luong_sd` ⇒ không dưới SAN_TEARE_SD (Teare 2014, PMID 24993581). Trả n, n_moi_nhom, n_wilson, nua_do_rong,
    khoang (KTC kỳ vọng tại n), san_teare (True khi sàn quyết định N)."""
    kq = co_mau_chuoi_ca(p, nua_do_rong, alpha)
    n_wilson = int(kq["n"])
    n = n_wilson + (n_wilson % 2)
    san = bool(uoc_luong_sd and n < SAN_TEARE_SD)
    if san:
        n = SAN_TEARE_SD
    if n > N_THI_DIEM_TOI_DA:
        raise ValueError(f"cần hơn {_nghin(N_THI_DIEM_TOI_DA)} người — nửa độ rộng quá hẹp")
    return {"n": n, "n_moi_nhom": n // 2, "n_wilson": n_wilson, "nua_do_rong": nua_do_rong_wilson(n, p, alpha),
            "khoang": khoang_wilson(n, p, alpha), "san_teare": san}


def _tinh_thi_diem(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh thí điểm/khả thi của `tinh`: ty_le_ky_vong (p của chỉ số khả thi quyết định cỡ mẫu — y văn, ghi nguồn),
    nua_do_rong (d chủ nhiệm ấn định trước); tuỳ chọn uoc_luong_sd (thí điểm ước lượng độ lệch chuẩn cho thử nghiệm xác
    định ⇒ sàn Teare 2014), n (số đã khai), alpha. Không có lực: `luc` do G3 truyền bị bỏ qua."""
    loi: List[str] = []
    so: Dict[str, Optional[float]] = {}
    for khoa, nhan in (("ty_le_ky_vong", "tỷ lệ kỳ vọng của chỉ số khả thi quyết định cỡ mẫu (vd giữ chân — y văn, "
                                         "ghi nguồn)"),
                       ("nua_do_rong", "nửa độ rộng KTC chấp nhận được (vd 0,1 = ±10 điểm phần trăm), chủ nhiệm ấn "
                                       "định trước")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    sd = bool(tham_so.get("uoc_luong_sd"))
    n_khai = _so(tham_so.get("n"))
    try:
        kq = co_mau_thi_diem(so["ty_le_ky_vong"], so["nua_do_rong"], alpha, sd)
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 2 or int(n_khai) % 2:
                raise ValueError("n (số người ngẫu nhiên hoá) phải là số nguyên chẵn ≥ 2 — hai nhóm 1:1")
            if n_khai < kq["n"]:
                loi.append(f"n={int(n_khai)} người < {_nghin(kq['n'])} người bộ tính cần "
                           f"({'sàn Teare 2014' if kq['san_teare'] else 'nửa độ rộng KTC Wilson'})")
            kq = {**kq, "n": int(n_khai), "n_moi_nhom": int(n_khai) // 2,
                  "nua_do_rong": nua_do_rong_wilson(int(n_khai), so["ty_le_ky_vong"], alpha),
                  "khoang": khoang_wilson(int(n_khai), so["ty_le_ky_vong"], alpha)}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    duoi, tren = kq["khoang"]
    mo_ta = (f"{_nghin(kq['n'])} người ngẫu nhiên hoá ({_nghin(kq['n_moi_nhom'])} mỗi nhóm); tính theo khoảng tin cậy "
             f"(Cocks & Torgerson 2013) thay cho lực mẫu — thí điểm không kiểm định giả thuyết hiệu quả: nửa độ rộng "
             f"KTC {_pt(1 - alpha, 0)} score Wilson (Newcombe 1998) của tỷ lệ khả thi kỳ vọng "
             f"{_pt(so['ty_le_ky_vong'])} là ±{_pt(kq['nua_do_rong'], 2)}, không quá ±{_pt(so['nua_do_rong'], 2)} "
             f"chấp nhận ⇒ KTC kỳ vọng {_pt(duoi)} đến {_pt(tren)}"
             + (f"; nâng lên sàn {SAN_TEARE_SD} người để ước lượng độ lệch chuẩn gộp (Teare 2014)" if kq["san_teare"]
                else ""))
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ──────────────────────────────────────────────────────── loạt thử nghiệm N-of-1 (Jiang 2025, PMID 40690192; Senn 2019)
def _kiem_n_cua_1(sd_trong: float, sd_tuong_tac: float, so_chu_ky: float, hieu_ung: float, alpha: float) -> None:
    if sd_trong <= 0 or sd_tuong_tac < 0 or hieu_ung == 0:
        raise ValueError("sd_trong phải > 0, sd_tuong_tac ≥ 0 và hieu_ung ≠ 0")
    if int(so_chu_ky) != so_chu_ky or so_chu_ky < 2:
        raise ValueError("so_chu_ky (số cặp giai đoạn mỗi người) phải là số nguyên ≥ 2")
    if not 0 < alpha < 1:
        raise ValueError("alpha phải trong (0, 1)")


def phuong_sai_moi_nguoi_n_cua_1(sd_trong: float, sd_tuong_tac: float, so_chu_ky: int) -> float:
    """Var(d̄_i) = ψ² + 2σ²/k — phương sai hiệu trung bình (B − A) của MỘT người qua k chu kỳ: hiệu trong chu kỳ
    d_ij = τ_i + ε_ij, Var(ε_ij) = 2σ² (Jiang 2025, phương trình (2)); τ_i dao động quanh T với độ lệch chuẩn ψ."""
    return sd_tuong_tac ** 2 + 2 * sd_trong ** 2 / so_chu_ky


def luc_n_cua_1(m: int, sd_trong: float, sd_tuong_tac: float, so_chu_ky: int, hieu_ung: float,
                alpha: float = 0.05) -> float:
    """Lực hai phía của kiểm định t một mẫu trên m hiệu từng người: t không trung tâm, bậc tự do m − 1,
    NCP = |Δ|/√(Var(d̄_i)/m). ImportError khi thiếu scipy (người gọi đổi thành ⚪)."""
    from scipy import stats  # noqa: PLC0415 — nạp trễ: bộ tính khác không cần scipy

    if int(m) != m or m < 2:
        raise ValueError("m (số người) phải là số nguyên ≥ 2")
    _kiem_n_cua_1(sd_trong, sd_tuong_tac, so_chu_ky, hieu_ung, alpha)
    df = int(m) - 1
    ncp = abs(hieu_ung) / math.sqrt(phuong_sai_moi_nguoi_n_cua_1(sd_trong, sd_tuong_tac, so_chu_ky) / m)
    tc = float(stats.t.ppf(1 - alpha / 2, df))
    return float(stats.nct.sf(tc, df, ncp) + stats.nct.cdf(-tc, df, ncp))


def co_mau_n_cua_1(sd_trong: float, sd_tuong_tac: float, so_chu_ky: int, hieu_ung: float, alpha: float = 0.05,
                   luc: float = 0.80) -> Dict[str, Any]:
    """m người NHỎ NHẤT đạt lực cho hiệu trung bình quần thể của loạt N-of-1: bắt đầu dưới điểm xấp xỉ chuẩn
    (z₁₋α/₂ + z₁₋β)²·(ψ² + 2σ²/k)/Δ² rồi tăng từng 1 (lực đơn điệu tăng theo m)."""
    if not 0 < luc < 1:
        raise ValueError("luc phải trong (0, 1)")
    _kiem_n_cua_1(sd_trong, sd_tuong_tac, so_chu_ky, hieu_ung, alpha)  # chặn TRƯỚC phép chia
    v = phuong_sai_moi_nguoi_n_cua_1(sd_trong, sd_tuong_tac, so_chu_ky)
    xap_xi = (_N.inv_cdf(1 - alpha / 2) + _N.inv_cdf(luc)) ** 2 * v / hieu_ung ** 2
    m = max(2, int(xap_xi) - 2)
    while luc_n_cua_1(m, sd_trong, sd_tuong_tac, so_chu_ky, hieu_ung, alpha) < luc:
        m += 1
        if m > N_CUA_1_TOI_DA:
            raise ValueError(f"cỡ mẫu vượt {N_CUA_1_TOI_DA} — kiểm lại hiệu ứng/độ lệch chuẩn")
    return {"n": m, "so_chu_ky": int(so_chu_ky), "luc": luc_n_cua_1(m, sd_trong, sd_tuong_tac, so_chu_ky, hieu_ung,
                                                                    alpha),
            "phuong_sai_nguoi": v}


def so_chu_ky_mot_nguoi(sd_trong: float, hieu_ung: float, alpha: float = 0.05, luc: float = 0.80,
                        mot_phia: bool = False) -> int:
    """Số chu kỳ của MỘT thử nghiệm N-of-1 thiết kế cố định, σ biết (Jiang 2025, mục 3 — d̄ ~ N(τ, 2σ²/n)):
    n = ⌈(z₁₋α(/2) + z₁₋β)²·2σ²/Δ²⌉. Jiang dùng α MỘT phía (`mot_phia=True`) với Δ là khoảng cách tới ngưỡng
    (τ − Δ của bài)."""
    if sd_trong <= 0 or hieu_ung == 0 or not 0 < alpha < 1 or not 0 < luc < 1:
        raise ValueError("sd_trong phải > 0, hieu_ung ≠ 0, alpha và luc trong (0, 1)")
    z_a = _N.inv_cdf(1 - alpha) if mot_phia else _N.inv_cdf(1 - alpha / 2)
    return math.ceil((z_a + _N.inv_cdf(luc)) ** 2 * 2 * sd_trong ** 2 / hieu_ung ** 2)


def _tinh_n_cua_1(tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """Nhánh N-of-1 của `tinh`: sd_trong (σ — độ lệch chuẩn sai số trong người mỗi giai đoạn), sd_tuong_tac (ψ — độ
    lệch chuẩn tương tác điều trị × người, 0 nếu giả định mọi người đáp ứng như nhau), so_chu_ky (k), hieu_ung (Δ —
    hiệu trung bình quần thể B − A cần phát hiện); tuỳ chọn n (số người đã khai), alpha, luc."""
    loi: List[str] = []
    so: Dict[str, Optional[float]] = {}
    for khoa, nhan in (("sd_trong", "độ lệch chuẩn sai số TRONG người mỗi giai đoạn (σ)"),
                       ("sd_tuong_tac", "độ lệch chuẩn tương tác điều trị × người (ψ; 0 nếu giả định đáp ứng như "
                                        "nhau)"),
                       ("so_chu_ky", "số chu kỳ (cặp giai đoạn A/B) mỗi người"),
                       ("hieu_ung", "hiệu trung bình quần thể B − A cần phát hiện (cùng đơn vị với σ)")):
        so[khoa] = _so(tham_so.get(khoa))
        if so[khoa] is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    alpha = _so(tham_so.get("alpha")) or 0.05
    luc = _so(tham_so.get("luc")) or 0.80
    sd, psi, k, d = so["sd_trong"], so["sd_tuong_tac"], so["so_chu_ky"], so["hieu_ung"]
    try:
        kq = co_mau_n_cua_1(sd, psi, k, d, alpha, luc)
        n_khai = _so(tham_so.get("n"))
        if n_khai is not None:
            if int(n_khai) != n_khai or n_khai < 2:
                raise ValueError("n (số người) phải là số nguyên ≥ 2")
            luc_khai = luc_n_cua_1(int(n_khai), sd, psi, k, d, alpha)
            if luc_khai < luc:
                loi.append(f"n={int(n_khai)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (loạt N-of-1, Jiang 2025) — "
                           f"cần ≥ {kq['n']} người")
            kq = {**kq, "n": int(n_khai), "luc": luc_khai}
    except ImportError:
        return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                "mo_ta": "⚪ bộ tính N-of-1 cần scipy (t không trung tâm) — môi trường này thiếu; con số ở co_mau do "
                         "thống kê viên tính và khai nguồn"}
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    mo_ta = (f"{_nghin(kq['n'])} người, mỗi người {kq['so_chu_ky']} chu kỳ (cặp giai đoạn A/B thứ tự ngẫu nhiên); "
             f"tính theo mô hình hiệu trong chu kỳ của Jiang 2025 với thành phần tương tác điều trị × người của Senn "
             f"2019: độ lệch chuẩn trong người mỗi giai đoạn {_vs(sd)} (σ), độ lệch chuẩn của đáp ứng giữa người "
             f"{_vs(psi)} (ψ), phương sai hiệu từng người ψ² + 2σ²/k = {_vn(kq['phuong_sai_nguoi'], 2)}, kiểm định t "
             f"một mẫu bậc tự do n − 1, α hai phía {_vs(alpha)}; lực mẫu {_pt(kq['luc'])} phát hiện hiệu số "
             f"{_vs(abs(d))}")
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{_nghin(kq['n'])} người"]}


# ───────────────────────────────────────────────────────────────────────────── chuỗi thời gian ngắt quãng (Turner 2021)
def _nap_hqpd():
    """Mô-đun hồi quy phân đoạn dùng chung với G6 (nạp trễ — cần numpy + scipy; thiếu ⇒ ImportError ⇒ ⚪)."""
    import hoi_quy_phan_doan as HQPD  # noqa: PLC0415

    return HQPD


def _ten_he_so(he_so: str) -> str:
    return "mức" if he_so == "muc" else "độ dốc"


# ─────────────────────────────────────────────────────────────────────────── đơn vị trong lời công thức (26/12/2026)
#: đơn vị khai trong ngoặc ở cách đo kết cục («huyết áp tâm thu phòng khám (mmHg)»); chỉ nhận chữ là đơn vị thật
_DON_VI_KHAI = re.compile(r"\((%|điểm|ngày|giờ|phút|giây|mmHg|kPa|cm|mm|m|kg|g|mg|kg/m²|"
                          r"(?:[µumnp]?(?:mol|g|L|U|IU|Eq)|mL|U|IU)/[^\s()]{1,14}(?: m²)?)\)")
_THOI_GIAN_KHAI = re.compile(r"\b(ngày|tuần|tháng|năm|giờ)\b", re.IGNORECASE)
#: con số cần đơn vị: hiệu cần phát hiện và độ lệch chuẩn của kết cục
_SO_CAN_DON_VI = re.compile(
    r"((?:phát hiện (?:hiệu số|hiệu độ dốc|thay đổi (?:mức|độ dốc|trung bình))|hiệu trung bình"
    r"|độ lệch chuẩn(?: của hiệu| của kết cục| trong người(?: mỗi giai đoạn)?| của đáp ứng giữa người)?) )"
    r"([−-]?\d+(?:,\d+)?)(?!\d|,\d| ?%| (?:điểm|mỗi (?:ngày|tuần|tháng|năm|giờ)))")


def don_vi_ket_cuc(ket_cuc: Any) -> Tuple[str, str]:
    """(đơn vị của kết cục liên tục, đơn vị thời gian) theo lời khai ở G1; điều chưa khai thì để rỗng, không đoán."""
    kc = ket_cuc if isinstance(ket_cuc, Mapping) else {}
    do = str(kc.get("measure") or "")
    m = _DON_VI_KHAI.search(do) or _DON_VI_KHAI.search(str(kc.get("name") or ""))
    dv = "" if m is None or "liên tục" not in str(kc.get("type") or "").lower() else m[1]
    moi = re.search(r"\bmỗi (ngày|tuần|tháng|năm|giờ)\b", do)  # tỷ suất: «liều bỏ lỡ mỗi ngày theo dõi»
    tg = moi or _THOI_GIAN_KHAI.search(str(kc.get("timepoint") or ""))
    return "điểm phần trăm" if dv == "%" else dv, tg[1].lower() if tg else ""


def them_don_vi(mo_ta: str, ket_cuc: Any) -> str:
    """Lời công thức mang đơn vị của kết cục và của thời gian.

    26/12/2026 (đọc đoạn Cỡ mẫu của 59 bài thử): bảy bài in «phát hiện hiệu số 5 … độ lệch chuẩn 22», «hiệu độ dốc 1 mỗi
    đơn vị thời gian», «0,1 mỗi đơn vị thời gian, thời gian theo dõi trung bình 170» — thiếu đơn vị thì không tính lại
    được và không biết hiệu số đó lớn hay nhỏ."""
    dv, tg = don_vi_ket_cuc(ket_cuc)
    if isinstance(ket_cuc, Mapping) and "nhị phân" in str(ket_cuc.get("type") or "").lower():
        mo_ta = re.sub(r"(phát hiện hiệu số )(?=0,\d)", r"\1tỷ lệ ", mo_ta)
    if dv:
        cu = mo_ta
        mo_ta = _SO_CAN_DON_VI.sub(lambda m: m[0] if cu.startswith(f" {dv}", m.end()) else f"{m[0]} {dv}", cu)
    if tg:
        mo_ta = mo_ta.replace("mỗi đơn vị thời gian", f"mỗi {tg}")
        mo_ta = re.sub(r"(ở các thời điểm \d+(?:,\d+)?(?:; \d+(?:,\d+)?)+)(?=;)", rf"\1 ({tg})", mo_ta)
        mo_ta = re.sub(r"(thời gian theo dõi trung bình \d+(?:,\d+)?)(?!\d|,\d| (?:ngày|tuần|tháng|năm|giờ))",
                       rf"\1 {tg}", mo_ta)
        if dv:
            mo_ta = re.sub(rf"(thay đổi độ dốc [−-]?\d+(?:,\d+)? {re.escape(dv)})(?! mỗi)", rf"\1 mỗi {tg}", mo_ta)
    return mo_ta


# ───────────────────────────────────────────────────────────────────────────── kiểm khối co_mau.tham_so
_THAM_SO = {
    "stepped_wedge": (("so_buoc", "số bước chuyển"), ("n_moi_cum_ky", "số người mỗi cụm mỗi giai đoạn"),
                      ("icc", "ICC"), ("sd", "độ lệch chuẩn kết cục (nhị phân: √(p̄(1−p̄)))"),
                      ("hieu_ung", "hiệu ứng cần phát hiện (cùng đơn vị với sd)")),
    "single_arm": (("p0", "tỷ lệ đáp ứng không chấp nhận"), ("p1", "tỷ lệ đáp ứng mong muốn")),
    "mendelian_randomization": (("r2_xz", "ρ² — tỷ lệ phương sai phơi nhiễm do công cụ di truyền giải thích"),
                                ("beta_yx", "hiệu ứng nhân quả X→Y cần phát hiện (đơn vị theo σx, σy đã khai)")),
    "crossover": (("sd_trong", "độ lệch chuẩn TRONG người (sai số của mô hình bắt chéo — không phải độ lệch chuẩn giữa "
                               "người)"),
                  ("hieu_ung", "hiệu hai can thiệp cần phát hiện (cùng đơn vị với sd_trong)")),
    "interrupted_time_series": (("n_truoc", "số điểm thời gian TRƯỚC can thiệp sẵn có"),
                                ("sd", "độ lệch chuẩn của sai số đổi mới quanh đường xu hướng (u_t của AR(1)) — từ "
                                       "chuỗi lịch sử"),
                                ("rho", "tự tương quan bậc 1 ρ của sai số — từ chuỗi lịch sử hoặc y văn"),
                                ("hieu_ung", "thay đổi cần phát hiện — MỨC (đơn vị kết cục) khi he_so «muc», ĐỘ DỐC "
                                             "(đơn vị kết cục mỗi khoảng thời gian) khi he_so «doc»")),
}


def _so(v: Any) -> Optional[float]:
    if isinstance(v, bool):
        return None
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _goc(ma: str) -> str:
    """Mã biến thể gốc mà bộ tính hiểu (biến thể kế thừa bộ máy ⇒ gốc; còn lại ⇒ chính nó) — 16/12/2026."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    return BT.bo_may(ma)


def tinh(ma: str, tham_so: Mapping[str, Any]) -> Dict[str, Any]:
    """{loi: [..], ket_qua: dict|None, mo_ta: str, can_co: [chuỗi phải có trong co_mau.ket_qua]} — thêm
    `chua_do: True` khi tham số rơi ngoài phạm vi bộ tính (⚪: không chặn, không xanh)."""
    ma = _goc(ma)
    loi: List[str] = []
    if ma == "before_after":
        return _tinh_truoc_sau(tham_so)
    if ma == "repeated_measures":
        return _tinh_do_lap(tham_so)
    if ma == "competing_risks":
        return _tinh_canh_tranh(tham_so)
    if ma == "propensity_weighting":
        return _tinh_iptw(tham_so)
    if ma == "count_outcome":
        return _tinh_nhi_thuc_am(tham_so)
    if ma == "method_agreement":
        return _tinh_dong_thuan(tham_so)
    if ma == "case_series":
        return _tinh_chuoi_ca(tham_so)
    if ma == "n_of_1":
        return _tinh_n_cua_1(tham_so)
    if ma == "case_report":
        return _tinh_bao_cao_ca(tham_so)
    if ma == "consensus_delphi":
        return _tinh_delphi(tham_so)
    if ma == "case_cohort":
        return _tinh_ca_thuan_tap(tham_so)
    if ma == "self_controlled_case_series":
        return _tinh_sccs(tham_so)
    if ma == "ecological":
        return _tinh_sinh_thai(tham_so)
    if ma == "genetic_association":
        return _tinh_di_truyen(tham_so)
    if ma == "factorial_rct":
        return _tinh_giai_thua(tham_so)
    if ma == "pilot_feasibility":
        return _tinh_thi_diem(tham_so)
    if ma == "mendelian_randomization":
        ket_cuc = str(tham_so.get("ket_cuc") or "lien_tuc")
        if ket_cuc == "nhi_phan":
            return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                    "mo_ta": "⚪ Brion 2013 chỉ cho kết cục liên tục — kết cục nhị phân chưa có bộ tính của hệ; "
                             "con số ở co_mau do thống kê viên tính và khai nguồn"}
        if ket_cuc != "lien_tuc":
            return {"loi": [f"co_mau.tham_so.ket_cuc phải là «lien_tuc» hoặc «nhi_phan» (đang là «{ket_cuc}»)"],
                    "ket_qua": None, "mo_ta": "", "can_co": []}
    so = {}
    for khoa, nhan in _THAM_SO.get(ma, ()):
        x = _so(tham_so.get(khoa))
        if x is None:
            loi.append(f"co_mau.tham_so thiếu/không phải số «{khoa}» — {nhan}")
        so[khoa] = x
    alpha = _so(tham_so.get("alpha")) or 0.05
    if loi:
        return {"loi": loi, "ket_qua": None, "mo_ta": "", "can_co": []}
    try:
        if ma == "stepped_wedge":
            luc = _so(tham_so.get("luc")) or 0.80
            buoc = int(so["so_buoc"])
            if buoc != so["so_buoc"]:
                raise ValueError("so_buoc phải là số nguyên")
            kq = so_cum_stepped_wedge(buoc, so["n_moi_cum_ky"], so["icc"], so["sd"], so["hieu_ung"], alpha, luc)
            so_cum = _so(tham_so.get("so_cum"))
            if so_cum is not None:
                luc_khai = luc_stepped_wedge(int(so_cum), buoc, so["n_moi_cum_ky"], so["icc"], so["sd"],
                                             so["hieu_ung"], alpha)
                if luc_khai < luc:
                    loi.append(f"so_cum={int(so_cum)} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Hussey & Hughes "
                               f"2007) — cần ≥ {kq['so_cum']} cụm")
                kq = {**kq, "so_cum": int(so_cum), "luc": luc_khai,
                      "tong_nguoi": round(int(so_cum) * (buoc + 1) * so["n_moi_cum_ky"])}
            # 26/12/2026: bài bậc thang và bài bắt chéo chỉ nêu lực, không nêu ICC hay độ lệch chuẩn nên người đọc không
            # tính lại được cỡ mẫu (CONSORT 2025 mục 16a; bản mở rộng cho thiết kế bậc thang mục 7a)
            mo_ta = (f"{kq['so_cum']} cụm × {buoc} bước ({kq['so_giai_doan']} giai đoạn), "
                     f"{_vs(so['n_moi_cum_ky'])} người mỗi cụm mỗi giai đoạn, {kq['tong_nguoi']} người; "
                     f"lực {_pt(kq['luc'])} phát hiện hiệu số {_vs(abs(so['hieu_ung']))} với độ lệch chuẩn của kết cục "
                     f"{_vs(so['sd'])} và ICC {_vs(so['icc'])} (Hussey & Hughes 2007, α hai phía {_vs(alpha)})")
            return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['so_cum']} cụm"]}
        if ma == "single_arm":
            beta = _so(tham_so.get("beta")) or 0.20
            loai = str(tham_so.get("loai") or "toi_uu")
            if loai not in ("toi_uu", "minimax"):
                raise ValueError("loai phải là «toi_uu» hoặc «minimax»")
            tk = simon_hai_giai_doan(so["p0"], so["p1"], alpha, beta)[loai]
            mo_ta = f"Simon 1989 {'tối ưu' if loai == 'toi_uu' else 'minimax'}: {mo_ta_simon(tk)}"
            return {"loi": loi, "ket_qua": tk, "mo_ta": mo_ta,
                    "can_co": [f"{tk['r1']}/{tk['n1']}", f"{tk['r']}/{tk['n']}"]}
        if ma == "mendelian_randomization":
            luc = _so(tham_so.get("luc")) or 0.80
            tuy = {}
            for khoa, mac_dinh in (("var_x", 1.0), ("var_y", 1.0), ("beta_ols", None)):
                x = _so(tham_so.get(khoa)) if tham_so.get(khoa) is not None else mac_dinh
                if tham_so.get(khoa) is not None and x is None:
                    raise ValueError(f"«{khoa}» phải là số")
                tuy[khoa] = x
            kq = co_mau_mr(so["r2_xz"], so["beta_yx"], alpha, luc, **tuy)
            n_khai = _so(tham_so.get("n"))
            if n_khai is not None:
                n_khai_nguyen = int(n_khai)
                if n_khai_nguyen != n_khai or n_khai_nguyen < 2:
                    raise ValueError("n phải là số nguyên ≥ 2")
                luc_khai = luc_mr(n_khai_nguyen, so["r2_xz"], so["beta_yx"], alpha, **tuy)
                if n_khai_nguyen < kq["n_don_dieu"]:
                    loi.append(f"n={n_khai_nguyen} nằm trong vùng độ chệch 2SLS về phía OLS (n < {kq['n_don_dieu']}) — "
                               f"«lực» ở đây không phản ánh hiệu ứng nhân quả; cần ≥ {kq['n']} người")
                elif luc_khai < luc:
                    loi.append(f"n={n_khai_nguyen} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Brion 2013) — cần ≥ "
                               f"{kq['n']} người")
                kq = {**kq, "n": n_khai_nguyen, "luc": luc_khai,
                      "ncp": ncp_mr(n_khai_nguyen, so["r2_xz"], so["beta_yx"], tuy["var_x"], tuy["var_y"],
                                    tuy["beta_ols"])}
            # 10/12/2026 (YC-06 lượt 6): «lực 80,0%» trơn ⇒ K17 STROBE 10 không nhận phương pháp; cùng lối viết với
            # bộ tính khác («tính theo công thức của …; lực mẫu …»)
            mo_ta = (f"{_nghin(kq['n'])} người; tính theo công thức của Brion 2013 (2SLS một công cụ, kết cục liên "
                     f"tục, α hai phía {_vs(alpha)}); lực mẫu {_pt(kq['luc'])}, NCP {_vn(kq['ncp'], 2)}")
            return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['n']} người"]}
        if ma == "crossover":
            luc = _so(tham_so.get("luc")) or 0.80
            try:
                kq = co_mau_bat_cheo(so["sd_trong"], so["hieu_ung"], alpha, luc)
                n_khai = _so(tham_so.get("n"))
                if n_khai is not None:
                    n_khai_nguyen = int(n_khai)
                    luc_khai = luc_bat_cheo(n_khai_nguyen if n_khai_nguyen == n_khai else n_khai, so["sd_trong"],
                                            so["hieu_ung"], alpha)
                    if luc_khai < luc:
                        loi.append(f"n={n_khai_nguyen} chỉ đạt lực {_pt(luc_khai)} < {_pt(luc, 0)} (Julious 2004) — "
                                   f"cần ≥ {kq['n']} người")
                    kq = {"n": n_khai_nguyen, "moi_trinh_tu": n_khai_nguyen // 2, "luc": luc_khai}
            except ImportError:
                return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                        "mo_ta": "⚪ bộ tính bắt chéo cần scipy (t không trung tâm) — môi trường này thiếu; con số ở "
                                 "co_mau do thống kê viên tính và khai nguồn"}
            mo_ta = (f"{kq['n']} người ({kq['moi_trinh_tu']} mỗi trình tự AB/BA); lực {_pt(kq['luc'])} phát hiện hiệu "
                     f"số {_vs(abs(so['hieu_ung']))} giữa hai can thiệp với độ lệch chuẩn trong người "
                     f"{_vs(so['sd_trong'])} (Julious 2004 — so sánh trong người; công thức lực chính xác theo phân "
                     f"phối t không trung tâm, bậc tự do n − 2, α hai phía {_vs(alpha)})")
            return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['n']} người"]}
        if ma == "interrupted_time_series":
            return _tinh_its(so, tham_so, alpha, loi)
    except ValueError as exc:
        return {"loi": [f"bộ tính không chạy được: {exc}"], "ket_qua": None, "mo_ta": "", "can_co": []}
    return {"loi": [], "ket_qua": None, "mo_ta": "", "can_co": []}


def _tinh_its(so: Mapping[str, Any], tham_so: Mapping[str, Any], alpha: float, loi: List[str]) -> Dict[str, Any]:
    """Nhánh ITS của `tinh` — số điểm sau tối thiểu (và lực của `n_sau` đã khai nếu có), mô phỏng tất định."""
    luc = _so(tham_so.get("luc")) or 0.80
    he_so = str(tham_so.get("he_so") or "muc")
    if he_so not in ("muc", "doc"):
        raise ValueError("he_so phải là «muc» (thay đổi mức) hoặc «doc» (thay đổi độ dốc)")
    n_truoc = int(so["n_truoc"])
    if n_truoc != so["n_truoc"]:
        raise ValueError("n_truoc phải là số nguyên")
    so_lan = int(_so(tham_so.get("so_lan")) or 0) or None
    try:
        H = _nap_hqpd()
        chung = {"sd": so["sd"], "rho": so["rho"], "alpha": alpha, "so_lan": so_lan or H.SO_LAN_MAC_DINH,
                 "hat": int(_so(tham_so.get("hat")) or H.HAT_MAC_DINH)}
        hu = {"muc": so["hieu_ung"], "doc": 0.0} if he_so == "muc" else {"muc": 0.0, "doc": so["hieu_ung"]}
        kq = H.so_diem_sau_toi_thieu(n_truoc, he_so=he_so, luc=luc, **chung, **hu)
        n_sau_khai = _so(tham_so.get("n_sau"))
        if n_sau_khai is not None:
            n_sau = int(n_sau_khai)
            if n_sau != n_sau_khai:
                raise ValueError("n_sau phải là số nguyên")
            kq_khai = H.luc_mo_phong(n_truoc, n_sau, chung["sd"], chung["rho"], hu["muc"], hu["doc"], he_so, alpha,
                                     chung["so_lan"], chung["hat"])
            chua_dat = H.ly_do_chua_dat(kq_khai, luc, alpha)
            if chua_dat:
                loi.append(f"n_sau={n_sau} chưa đạt chuẩn ({'; '.join(chua_dat)}; mô phỏng REML-AR(1)-Satterthwaite, "
                           f"Turner 2021) — cần ≥ {kq['n_sau']} điểm sau can thiệp")
            kq = {**kq_khai, "canh_bao": H._canh_bao(kq_khai, alpha)}
    except ImportError:
        return {"loi": [], "ket_qua": None, "chua_do": True, "can_co": [],
                "mo_ta": "⚪ bộ tính chuỗi thời gian ngắt quãng cần numpy + scipy — môi trường này thiếu; con số ở "
                         "co_mau do thống kê viên tính và khai nguồn"}
    kq = {**kq, "he_so": he_so, "tong_diem": kq["n_truoc"] + kq["n_sau"]}
    canh = "; ".join(kq.get("canh_bao") or [])
    hc = (f" — đã hiệu chỉnh kích thước, lực danh nghĩa {_pt(kq['luc_danh_nghia'])}" if kq.get("hieu_chinh_kich_thuoc")
          else "")
    mo_ta = (f"{kq['n_truoc']} điểm trước + {kq['n_sau']} điểm sau can thiệp ({kq['tong_diem']} điểm thời gian); lực "
             f"{_pt(kq['luc'])}{hc} phát hiện thay đổi {_ten_he_so(he_so)} {_vs(so['hieu_ung'])} (mô phỏng "
             f"{_nghin(kq['so_lan'])} chuỗi sai số AR(1) ρ = {_vs(so['rho'])}, độ lệch chuẩn {_vs(so['sd'])}; hồi quy "
             f"phân đoạn REML + bậc tự do Satterthwaite — Turner 2021; sai lầm loại I thực nghiệm "
             f"{_pt(kq['alpha_thuc'])}, α hai phía {_vs(alpha)})" + (f" — cảnh báo: {canh}" if canh else ""))
    return {"loi": loi, "ket_qua": kq, "mo_ta": mo_ta, "can_co": [f"{kq['n_sau']} điểm sau can thiệp"]}


#: Khoá «số đã khai» bị bỏ khi tính N TỐI THIỂU (bộ tính tìm số nhỏ nhất đạt lực) · khoá hiệu ứng nhân hệ số độ nhạy.
_KHOA_SO_KHAI = {"stepped_wedge": "so_cum", "mendelian_randomization": "n", "crossover": "n",
                 "interrupted_time_series": "n_sau", "before_after": "n", "repeated_measures": "n",
                 "competing_risks": "n", "propensity_weighting": "n", "count_outcome": "n", "method_agreement": "n",
                 "pilot_feasibility": "n", "case_series": "n", "n_of_1": "n"}
_KHOA_HIEU_UNG = {"stepped_wedge": "hieu_ung", "mendelian_randomization": "beta_yx", "crossover": "hieu_ung",
                  "interrupted_time_series": "hieu_ung", "before_after": "hieu_ung", "repeated_measures": "hieu_ung",
                  "competing_risks": "shr", "propensity_weighting": "hieu_ung", "count_outcome": "irr",
                  "method_agreement": "nguong_lam_sang",
                  # chuỗi ca: «hiệu ứng» của cỡ mẫu theo độ chính xác là nửa độ rộng KTC — hệ số < 1 ⇒ KTC hẹp hơn
                  # ⇒ N lớn hơn, cùng chiều với «hiệu ứng nhỏ hơn» của bộ tính theo lực (thí điểm cùng lý do)
                  "pilot_feasibility": "nua_do_rong",
                  "case_series": "nua_do_rong", "n_of_1": "hieu_ung"}
# 16/12/2026 — báo cáo ca: n luôn là 1 (không bỏ khi tính «tối thiểu» — bộ tính kiểm chính số này); không có hiệu
# ứng nên hệ số độ nhạy G3 không đổi gì (khoá không tồn tại trong tham số)
_KHOA_SO_KHAI["case_report"] = ""
_KHOA_HIEU_UNG["case_report"] = "khong_ap_dung"
# 16/12/2026 — đồng thuận Delphi: «số đã khai» là số mời (bỏ khi tính tối thiểu); N tối thiểu (Akins 2005) không đổi
# theo «hiệu ứng» nên hệ số độ nhạy G3 không áp (không kiểm định giả thuyết)
_KHOA_SO_KHAI["consensus_delphi"] = "n_moi"
_KHOA_HIEU_UNG["consensus_delphi"] = "khong_ap_dung"
# 17/12/2026 — ca–thuần tập: «số đã khai» là tổng người đo phơi nhiễm (bỏ khi tính tối thiểu; N thuần tập GIỮ — tham
# số thiết kế); hiệu ứng HR nhân hệ số trên thang log như SHR
_KHOA_SO_KHAI["case_cohort"] = "n"
_KHOA_HIEU_UNG["case_cohort"] = "hr"
# 17/12/2026 — chuỗi ca tự đối chứng: «số đã khai» là tổng số ca; IRR nhân hệ số trên thang log như HR
_KHOA_SO_KHAI["self_controlled_case_series"] = "n"
_KHOA_HIEU_UNG["self_controlled_case_series"] = "irr"
# 17/12/2026 — nghiên cứu sinh thái: «số đã khai» là số khu vực; tỷ số tỷ suất mỗi Δ nhân hệ số trên thang log
_KHOA_SO_KHAI["ecological"] = "n"
_KHOA_HIEU_UNG["ecological"] = "rr"
# 17/12/2026 — liên quan di truyền: «số đã khai» là tổng số người (ca + chứng); tỷ số chênh cho mỗi bản sao alen thứ
# yếu nhân hệ số trên thang log như HR (OR 0,6 × 0,8 không phải «hiệu ứng nhỏ hơn» khi OR < 1)
_KHOA_SO_KHAI["genetic_association"] = "n"
_KHOA_HIEU_UNG["genetic_association"] = "or_moi_alen"
# 17/12/2026 — thử nghiệm giai thừa: «số đã khai» là tổng số người; HAI hiệu ứng (delta_a, delta_b) cùng nhân hệ số
# trong bảng độ nhạy (nhánh riêng ở n_toi_thieu) — khoá hiệu ứng ghi delta_a cho nhánh chung
_KHOA_SO_KHAI["factorial_rct"] = "n"
_KHOA_HIEU_UNG["factorial_rct"] = "delta_a"


def n_toi_thieu(ma: str, tham_so: Mapping[str, Any], he_so: float = 1.0, luc: Optional[float] = None,
                alpha: Optional[float] = None) -> Dict[str, Any]:
    """N TỐI THIỂU (TRƯỚC bỏ cuộc) theo bộ tính của biến thể — cho G3 (04/12/2026, kịch bản trọn vòng bậc thang).

    Trả {ma, n, so_nhom, so_cum, mo_ta, nguon, loi, chua_do}. `n` = số người PHÂN TÍCH ĐƯỢC (stepped-wedge: số cụm
    nhỏ nhất × giai đoạn × `n_moi_cum_ky` — `n_moi_cum_ky` là số người phân tích được mỗi cụm mỗi giai đoạn; Simon:
    n tối đa của thiết kế; MR, bắt chéo: n nhỏ nhất đạt lực — bắt chéo đếm NGƯỜI, mỗi người hai giai đoạn; ITS: tổng
    ĐIỂM THỜI GIAN n_truoc + n_sau nhỏ nhất, `don_vi` = «diem_thoi_gian», kèm n_truoc/n_sau). Số đã
    khai (`so_cum`, `n`) bị bỏ — đây là mức TỐI THIỂU, việc số khai có đủ hay không thuộc G1-AUTO-02f. `luc`/`alpha`
    (vắng ⇒ theo tham_so) do G3 truyền — G3 là chủ của α/lực. `he_so` nhân hiệu ứng (stepped-wedge, bắt chéo:
    hieu_ung; MR: beta_yx; Simon: p1 − p0) cho bảng độ nhạy. `n` = None khi
    tham số lỗi (`loi`) hoặc nằm ngoài phạm vi bộ tính (`chua_do`)."""
    ma_khai, ma = ma, _goc(ma)  # 16/12/2026: biến thể kế thừa tính bằng bộ tính của gốc, báo lại mã đã khai
    ra: Dict[str, Any] = {"ma": ma, "n": None, "so_nhom": SO_NHOM.get(ma, 1), "so_cum": None, "mo_ta": "",
                          "nguon": NGUON_BO_TINH.get(ma, ""), "loi": [], "chua_do": False,
                          "don_vi": DON_VI.get(ma, "nguoi")}
    ra["ma"] = ma_khai
    if ma not in BIEN_THE_CO_BO_TINH:
        ra["chua_do"] = True
        return ra
    ts = {k: v for k, v in tham_so.items() if k != _KHOA_SO_KHAI.get(ma)}
    ra["phan_bo"] = phan_bo(ma, ts)
    if alpha is not None:
        ts["alpha"] = alpha
    if luc is not None:
        ts["beta" if ma == "single_arm" else "luc"] = round(1 - luc, 10) if ma == "single_arm" else luc
    if ma == "before_after":
        ra["nguon"] = NGUON_TRUOC_SAU.get(str(ts.get("ket_cuc") or "lien_tuc"), ra["nguon"])
    if he_so != 1.0:
        if ma == "single_arm":
            p0, p1 = _so(ts.get("p0")), _so(ts.get("p1"))
            if p0 is not None and p1 is not None:
                ts["p1"] = p0 + (p1 - p0) * he_so
        elif ma == "before_after" and str(ts.get("ket_cuc") or "lien_tuc") == "nhi_phan":
            # Giữ tỷ lệ cặp bất tương hợp ψ, nhân hiệu δ = p₁₀ − p₀₁ (hiệu ứng của McNemar).
            ps, pt = _so(ts.get("p_chi_sau")), _so(ts.get("p_chi_truoc"))
            if ps is not None and pt is not None:
                psi, delta = ps + pt, (ps - pt) * he_so
                ts["p_chi_sau"], ts["p_chi_truoc"] = (psi + delta) / 2, (psi - delta) / 2
        elif ma == "propensity_weighting" and str(ts.get("ket_cuc") or "nhi_phan") == "nhi_phan":
            # giữ p0, nhân HIỆU p1 − p0 (hiệu ứng của phép so sánh hai tỷ lệ); «rr» đổi về p1 trước
            p0, p1 = _so(ts.get("p0")), _so(ts.get("p1"))
            if p1 is None and p0 is not None and _so(ts.get("rr")) is not None:
                p1 = p0 * _so(ts["rr"])
            if p0 is not None and p1 is not None:
                ts["p1"] = p0 + (p1 - p0) * he_so
        elif ma in ("competing_risks", "case_cohort", "self_controlled_case_series", "ecological",
                    "genetic_association"):
            # tỷ số: nhân hệ số trên thang LOG (SHR × 0,8 không phải «hiệu ứng nhỏ hơn» khi SHR < 1)
            k_hr = _KHOA_HIEU_UNG[ma]
            shr = _so(ts.get(k_hr))
            if shr is not None and shr > 0:
                ts[k_hr] = math.exp(math.log(shr) * he_so)
        elif ma == "factorial_rct":
            # hai so sánh chính — nhân CẢ HAI hiệu số (nhân mỗi delta_a thì yếu tố B vẫn quyết định N khi Δ_B nhỏ hơn)
            for k_d in ("delta_a", "delta_b", "delta_tuong_tac"):
                if _so(ts.get(k_d)) is not None:
                    ts[k_d] = _so(ts[k_d]) * he_so
        elif ma == "count_outcome":
            # tỷ số tỷ suất: nhân hệ số trên thang LOG như SHR; «r1» đổi về irr trước
            irr, r0 = _so(ts.get("irr")), _so(ts.get("r0"))
            if irr is None and r0 and _so(ts.get("r1")) is not None:
                irr = _so(ts["r1"]) / r0
            if irr is not None and irr > 0:
                ts["irr"] = math.exp(math.log(irr) * he_so)
                ts.pop("r1", None)
        elif ma == "method_agreement":
            # «hiệu ứng» của Bland–Altman là KHOẢNG ĐỆM Δ − |μ| − z₁₋γ/₂·σ giữa ngưỡng chấp nhận và giới hạn đồng thuận
            # kỳ vọng — nhân hệ số trên khoảng đệm (nhân thẳng Δ × 0,8 dễ làm giới hạn kỳ vọng vượt ngưỡng ⇒ vô nghiệm)
            d, s_, m_ = (_so(ts.get(k_)) for k_ in ("nguong_lam_sang", "sd_hieu", "chech"))
            gm = _so(ts.get("muc_dong_thuan")) or 0.95
            if d is not None and s_ is not None and m_ is not None and 0 < gm < 1:
                gioi_han = abs(m_) + _N.inv_cdf(1 - (1 - gm) / 2) * s_
                ts["nguong_lam_sang"] = gioi_han + (d - gioi_han) * he_so
        elif _so(ts.get(_KHOA_HIEU_UNG[ma])) is not None:
            ts[_KHOA_HIEU_UNG[ma]] = _so(ts[_KHOA_HIEU_UNG[ma]]) * he_so
    kq = tinh(ma, ts)
    ra.update(mo_ta=kq["mo_ta"], loi=list(kq["loi"]), chua_do=bool(kq.get("chua_do")))
    k = kq["ket_qua"]
    if ra["loi"] or not isinstance(k, Mapping):
        return ra
    if ma == "stepped_wedge":
        ra.update(n=int(k["tong_nguoi"]), so_cum=int(k["so_cum"]))
    elif ma == "interrupted_time_series":
        ra.update(n=int(k["tong_diem"]), n_truoc=int(k["n_truoc"]), n_sau=int(k["n_sau"]))
    else:
        ra["n"] = int(k["n"])
    return ra


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bộ tính cỡ mẫu riêng cho biến thể thiết kế (stepped-wedge, Simon, MR, "
                                             "bắt chéo, chuỗi thời gian ngắt quãng, trước–sau ghép cặp, đo lặp, "
                                             "nguy cơ cạnh tranh, điểm xu hướng IPTW, kết cục đếm nhị thức âm).")
    sub = ap.add_subparsers(dest="lenh", required=True)
    sw = sub.add_parser("stepped-wedge", help="Hussey & Hughes 2007")
    sw.add_argument("--buoc", type=int, required=True)
    sw.add_argument("--n", type=float, required=True, help="số người mỗi cụm mỗi giai đoạn")
    sw.add_argument("--icc", type=float, required=True)
    sw.add_argument("--sd", type=float, required=True)
    sw.add_argument("--hieu-ung", type=float, required=True)
    sw.add_argument("--alpha", type=float, default=0.05)
    sw.add_argument("--luc", type=float, default=0.80)
    si = sub.add_parser("simon", help="Simon 1989 hai giai đoạn")
    si.add_argument("--p0", type=float, required=True)
    si.add_argument("--p1", type=float, required=True)
    si.add_argument("--alpha", type=float, default=0.05)
    si.add_argument("--beta", type=float, default=0.20)
    mr = sub.add_parser("mr", help="Brion 2013 — ngẫu nhiên Mendel, kết cục liên tục")
    mr.add_argument("--r2", type=float, required=True, help="ρ² do công cụ di truyền giải thích")
    mr.add_argument("--beta", type=float, required=True, help="hiệu ứng nhân quả β_yx")
    mr.add_argument("--var-x", type=float, default=1.0)
    mr.add_argument("--var-y", type=float, default=1.0)
    mr.add_argument("--beta-ols", type=float, default=None)
    mr.add_argument("--alpha", type=float, default=0.05)
    mr.add_argument("--luc", type=float, default=0.80)
    bc = sub.add_parser("bat-cheo", help="Julious 2004 — bắt chéo 2×2 AB/BA, kết cục liên tục")
    bc.add_argument("--sd-trong", type=float, required=True, help="độ lệch chuẩn trong người σw")
    bc.add_argument("--hieu-ung", type=float, required=True)
    bc.add_argument("--alpha", type=float, default=0.05)
    bc.add_argument("--luc", type=float, default=0.80)
    it = sub.add_parser("its", help="Turner 2021 — chuỗi thời gian ngắt quãng, REML-AR(1)-Satterthwaite (mô phỏng)")
    it.add_argument("--truoc", type=int, required=True, help="số điểm thời gian trước can thiệp sẵn có")
    it.add_argument("--sd", type=float, required=True, help="độ lệch chuẩn sai số đổi mới u_t")
    it.add_argument("--rho", type=float, required=True, help="tự tương quan bậc 1")
    it.add_argument("--hieu-ung", type=float, required=True)
    it.add_argument("--he-so", choices=("muc", "doc"), default="muc")
    it.add_argument("--alpha", type=float, default=0.05)
    it.add_argument("--luc", type=float, default=0.80)
    ts_ = sub.add_parser("truoc-sau", help="trước–sau ghép cặp — t ghép cặp (Dupont & Plummer 1990) hoặc McNemar "
                                            "(Connor 1987)")
    ts_.add_argument("--hieu-ung", type=float, help="liên tục: thay đổi trung bình sau − trước")
    ts_.add_argument("--sd-hieu", type=float, help="liên tục: độ lệch chuẩn của hiệu")
    ts_.add_argument("--sd", type=float, help="liên tục: độ lệch chuẩn mỗi lần đo (cùng --tuong-quan)")
    ts_.add_argument("--tuong-quan", type=float, help="liên tục: tương quan trước–sau")
    ts_.add_argument("--p-chi-sau", type=float, help="nhị phân: tỷ lệ cặp chỉ có kết cục ở lần đo sau")
    ts_.add_argument("--p-chi-truoc", type=float, help="nhị phân: tỷ lệ cặp chỉ có kết cục ở lần đo trước")
    ts_.add_argument("--alpha", type=float, default=0.05)
    ts_.add_argument("--luc", type=float, default=0.80)
    dl = sub.add_parser("do-lap", help="đo lặp hai nhóm — hiệu độ dốc nhóm × thời gian (Heo & Leon 2010)")
    dl.add_argument("--sd", type=float, required=True, help="độ lệch chuẩn toàn phần của một lần đo")
    dl.add_argument("--tuong-quan", type=float, required=True, help="tương quan trong người giữa các lần đo")
    dl.add_argument("--hieu-ung", type=float, required=True, help="hiệu độ dốc mỗi đơn vị thời gian")
    dl.add_argument("--thoi-diem", type=float, nargs="+", required=True, help="các thời điểm đo, vd 0 2 4 6")
    dl.add_argument("--alpha", type=float, default=0.05)
    dl.add_argument("--luc", type=float, default=0.80)
    ct = sub.add_parser("canh-tranh", help="nguy cơ cạnh tranh — SHR Fine–Gray (Latouche 2004)")
    ct.add_argument("--shr", type=float, required=True, help="tỷ số hazard dưới phân phối cần phát hiện")
    ct.add_argument("--psi", type=float, required=True, help="tỷ lệ quan sát được biến cố quan tâm (gộp hai nhóm)")
    ct.add_argument("--ty-le-nhom", type=float, default=0.5, help="tỷ lệ người ở nhóm phơi nhiễm/can thiệp")
    ct.add_argument("--alpha", type=float, default=0.05)
    ct.add_argument("--luc", type=float, default=0.80)
    ip = sub.add_parser("iptw", help="điểm xu hướng IPTW — N RCT × VIF (Austin 2021)")
    ip.add_argument("--p0", type=float, help="nhị phân: tỷ lệ kết cục nhóm không điều trị")
    ip.add_argument("--p1", type=float, help="nhị phân: tỷ lệ kết cục nhóm điều trị")
    ip.add_argument("--sd", type=float, help="liên tục: độ lệch chuẩn kết cục")
    ip.add_argument("--hieu-ung", type=float, help="liên tục: hiệu trung bình cần phát hiện")
    ip.add_argument("--ty-le-dieu-tri", type=float, required=True, help="tỷ lệ người điều trị/phơi nhiễm dự kiến")
    ip.add_argument("--c", type=float, required=True, help="c-statistic dự kiến của mô hình điểm xu hướng")
    ip.add_argument("--trong-so", choices=TRONG_SO_IPTW, default="ATE")
    ip.add_argument("--alpha", type=float, default=0.05)
    ip.add_argument("--luc", type=float, default=0.80)
    nb = sub.add_parser("nhi-thuc-am", help="kết cục đếm — hồi quy nhị thức âm có offset (Zhu & Lakkis 2014)")
    nb.add_argument("--r0", type=float, required=True, help="tỷ suất biến cố nhóm chứng mỗi đơn vị thời gian")
    nb.add_argument("--irr", type=float, required=True, help="tỷ số tỷ suất cần phát hiện")
    nb.add_argument("--k", type=float, required=True, help="tham số phân tán (Var = μ + kμ²)")
    nb.add_argument("--mu-t", type=float, required=True, help="thời gian theo dõi trung bình mỗi người (cùng đơn vị)")
    nb.add_argument("--ty-le-phan-bo", type=float, default=1.0, help="θ = n₁/n₀")
    nb.add_argument("--phuong-phap", type=int, choices=PHUONG_PHAP_NB, default=3)
    nb.add_argument("--alpha", type=float, default=0.05)
    nb.add_argument("--luc", type=float, default=0.80)
    dt = sub.add_parser("dong-thuan", help="đồng thuận hai phương pháp đo — Bland–Altman có ngưỡng Δ (Lu 2016)")
    dt.add_argument("--nguong", type=float, required=True, help="ngưỡng chấp nhận lâm sàng Δ (cùng đơn vị phép đo)")
    dt.add_argument("--sd-hieu", type=float, required=True, help="độ lệch chuẩn kỳ vọng của hiệu hai phép đo")
    dt.add_argument("--chech", type=float, required=True, help="độ chệch kỳ vọng (trung bình hiệu; 0 nếu không chệch)")
    dt.add_argument("--muc-dong-thuan", type=float, default=0.95, help="γ của giới hạn đồng thuận (mặc định 0,95)")
    dt.add_argument("--alpha", type=float, default=0.05, help="KTC 1 − α của giới hạn đồng thuận")
    dt.add_argument("--luc", type=float, default=0.80)
    dt.add_argument("--se-gioi-han", choices=sorted(SE_GIOI_HAN), default="bland_altman_1999",
                    help="SE của giới hạn đồng thuận trong quy tắc kết luận (mặc định: công thức G6 tính)")
    gt = sub.add_parser("giai-thua", help="thử nghiệm giai thừa 2 × 2 — lực phân tích giai thừa (Montgomery 2003)")
    gt.add_argument("--delta-a", type=float, required=True, help="hiệu số trung bình cần phát hiện của yếu tố A")
    gt.add_argument("--delta-b", type=float, required=True, help="hiệu số trung bình cần phát hiện của yếu tố B")
    gt.add_argument("--sd", type=float, required=True, help="độ lệch chuẩn của kết cục")
    gt.add_argument("--tuong-quan-nen", type=float, default=0.0, help="ρ kết cục–giá trị nền (ANCOVA)")
    gt.add_argument("--delta-tuong-tac", type=float, default=None, help="chỉ để báo lực cho tương tác")
    gt.add_argument("--alpha", type=float, default=0.05)
    gt.add_argument("--luc", type=float, default=0.80)
    de = sub.add_parser("delphi", help="đồng thuận chuyên gia Delphi — số mời để vòng cuối đủ hội đồng (Akins 2005)")
    de.add_argument("--n-toi-thieu", type=int, default=23, help="số người phản hồi tối thiểu ở vòng cuối")
    de.add_argument("--so-vong", type=int, required=True)
    de.add_argument("--p-phan-hoi", type=float, required=True, help="tỷ lệ phản hồi vòng 1 kỳ vọng")
    de.add_argument("--ty-le-giu", type=float, required=True, help="tỷ lệ giữ lại mỗi vòng sau kỳ vọng")
    de.add_argument("--nguong", type=float, default=0.75, help="ngưỡng phần trăm đồng ý (Diamond 2014: 0,75)")
    cc = sub.add_parser("ca-thuan-tap", help="ca–thuần tập — cỡ tiểu thuần tập cho Cox có trọng số (Hu 2014)")
    cc.add_argument("--n-thuan-tap", type=int, required=True, help="số người của thuần tập nguồn (N)")
    cc.add_argument("--p-d", type=float, required=True, help="tỷ lệ biến cố trong thuần tập suốt thời gian theo dõi")
    cc.add_argument("--ty-le-nhom", type=float, required=True, help="tỷ lệ người phơi nhiễm (γ)")
    cc.add_argument("--hr", type=float, required=True, help="tỷ số hazard cần phát hiện")
    cc.add_argument("--alpha", type=float, default=0.05)
    cc.add_argument("--luc", type=float, default=0.80)
    sc = sub.add_parser("sccs", help="chuỗi ca tự đối chứng — số ca theo lực chính xác (Farrington 1995)")
    sc.add_argument("--irr", type=float, required=True, help="tỷ số tỷ suất của cửa sổ nguy cơ cần phát hiện")
    sc.add_argument("--cua-so", type=float, required=True, help="số ngày của cửa sổ nguy cơ")
    sc.add_argument("--quan-sat", type=float, required=True, help="số ngày của giai đoạn quan sát mỗi ca")
    sc.add_argument("--ty-le-phoi-nhiem", type=float, default=1.0, help="tỷ lệ ca có phơi nhiễm trong quan sát")
    sc.add_argument("--alpha", type=float, default=0.05)
    sc.add_argument("--luc", type=float, default=0.80)
    st = sub.add_parser("sinh-thai", help="nghiên cứu sinh thái — số khu vực theo lực Wald nhị thức âm (Lyles 2007)")
    st.add_argument("--rr", type=float, required=True, help="tỷ số tỷ suất cho mỗi Δ đơn vị phơi nhiễm cần phát hiện")
    st.add_argument("--delta", type=float, required=True, help="đơn vị chênh phơi nhiễm Δ của tỷ số tỷ suất")
    st.add_argument("--sd-x", type=float, required=True, help="độ lệch chuẩn của phơi nhiễm giữa các khu vực")
    st.add_argument("--ky-vong", type=float, required=True, help="số ca kỳ vọng trung bình mỗi khu vực")
    st.add_argument("--qua-phan-tan", type=float, default=0.0, help="α của nhị thức âm (0 = Poisson)")
    st.add_argument("--r2", type=float, default=0.0, help="R² của phơi nhiễm hồi quy trên hiệp biến")
    st.add_argument("--alpha", type=float, default=0.05)
    st.add_argument("--luc", type=float, default=0.80)
    dt = sub.add_parser("di-truyen", help="liên quan di truyền — số ca theo lực xu hướng Armitage (Slager 2001)")
    dt.add_argument("--or-moi-alen", type=float, required=True, help="tỷ số chênh cho mỗi bản sao alen thứ yếu")
    dt.add_argument("--maf", type=float, required=True, help="tần số alen thứ yếu ở nhóm chứng")
    dt.add_argument("--ty-le-chung", type=float, default=1.0, help="số chứng trên mỗi ca")
    dt.add_argument("--hwe-f", type=float, default=0.0, help="hệ số nội phối F của nhóm chứng (0 = Hardy–Weinberg)")
    dt.add_argument("--alpha", type=float, default=0.05)
    dt.add_argument("--luc", type=float, default=0.80)
    a = ap.parse_args(argv)
    try:
        if a.lenh == "sinh-thai":
            kq = tinh("ecological", {"rr": a.rr, "delta": a.delta, "sd_x": a.sd_x, "ky_vong": a.ky_vong,
                                     "qua_phan_tan": a.qua_phan_tan, "r2_hiep_bien": a.r2, "alpha": a.alpha,
                                     "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Nghiên cứu sinh thái: {kq['mo_ta']}")
        elif a.lenh == "di-truyen":
            kq = tinh("genetic_association", {"or_moi_alen": a.or_moi_alen, "maf_chung": a.maf,
                                              "ty_le_chung": a.ty_le_chung, "hwe_f": a.hwe_f, "alpha": a.alpha,
                                              "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Liên quan di truyền: {kq['mo_ta']}")
        elif a.lenh == "giai-thua":
            ts_gt = {"delta_a": a.delta_a, "delta_b": a.delta_b, "sd": a.sd, "tuong_quan_nen": a.tuong_quan_nen,
                     "alpha": a.alpha, "luc": a.luc}
            if a.delta_tuong_tac is not None:
                ts_gt["delta_tuong_tac"] = a.delta_tuong_tac
            kq = tinh("factorial_rct", ts_gt)
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Thử nghiệm giai thừa: {kq['mo_ta']}")
        elif a.lenh == "sccs":
            kq = tinh("self_controlled_case_series", {"irr": a.irr, "cua_so": a.cua_so, "quan_sat": a.quan_sat,
                                                      "ty_le_phoi_nhiem": a.ty_le_phoi_nhiem, "alpha": a.alpha,
                                                      "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Chuỗi ca tự đối chứng: {kq['mo_ta']}")
        elif a.lenh == "ca-thuan-tap":
            kq = tinh("case_cohort", {"n_thuan_tap": a.n_thuan_tap, "p_d": a.p_d, "ty_le_nhom": a.ty_le_nhom,
                                      "hr": a.hr, "alpha": a.alpha, "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Ca–thuần tập: {kq['mo_ta']}")
        elif a.lenh == "delphi":
            kq = tinh("consensus_delphi", {"n_toi_thieu": a.n_toi_thieu, "so_vong": a.so_vong,
                                           "p_phan_hoi": a.p_phan_hoi, "ty_le_giu": a.ty_le_giu,
                                           "nguong_dong_thuan": a.nguong})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Đồng thuận Delphi: {kq['mo_ta']}")
        elif a.lenh == "dong-thuan":
            kq = tinh("method_agreement", {"nguong_lam_sang": a.nguong, "sd_hieu": a.sd_hieu, "chech": a.chech,
                                           "muc_dong_thuan": a.muc_dong_thuan, "alpha": a.alpha, "luc": a.luc,
                                           "se_gioi_han": a.se_gioi_han})
            if kq["loi"] or kq.get("chua_do"):
                raise ValueError("; ".join(kq["loi"]) or kq["mo_ta"])
            print(f"Đồng thuận hai phương pháp đo (Bland–Altman): {kq['mo_ta']}")
        elif a.lenh == "nhi-thuc-am":
            kq = tinh("count_outcome", {"r0": a.r0, "irr": a.irr, "k": a.k, "mu_t": a.mu_t,
                                        "ty_le_phan_bo": a.ty_le_phan_bo, "phuong_phap": a.phuong_phap,
                                        "alpha": a.alpha, "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Kết cục đếm (nhị thức âm): {kq['mo_ta']}")
        elif a.lenh == "iptw":
            lien = a.sd is not None or a.hieu_ung is not None
            tsx = {"ket_cuc": "lien_tuc" if lien else "nhi_phan", "ty_le_dieu_tri": a.ty_le_dieu_tri,
                   "c_statistic": a.c, "trong_so": a.trong_so, "alpha": a.alpha, "luc": a.luc}
            for k_, v_ in (("p0", a.p0), ("p1", a.p1), ("sd", a.sd), ("hieu_ung", a.hieu_ung)):
                if v_ is not None:
                    tsx[k_] = v_
            kq = tinh("propensity_weighting", tsx)
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Điểm xu hướng IPTW: {kq['mo_ta']}")
        elif a.lenh == "canh-tranh":
            kq = tinh("competing_risks", {"shr": a.shr, "psi": a.psi, "ty_le_nhom": a.ty_le_nhom, "alpha": a.alpha,
                                          "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Nguy cơ cạnh tranh: {kq['mo_ta']}")
        elif a.lenh == "do-lap":
            kq = tinh("repeated_measures", {"sd": a.sd, "tuong_quan": a.tuong_quan, "hieu_ung": a.hieu_ung,
                                            "thoi_diem": a.thoi_diem, "alpha": a.alpha, "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Đo lặp: {kq['mo_ta']}")
        elif a.lenh == "truoc-sau":
            nhi = a.p_chi_sau is not None or a.p_chi_truoc is not None
            tsx = {"ket_cuc": "nhi_phan" if nhi else "lien_tuc", "alpha": a.alpha, "luc": a.luc}
            for k_, v_ in (("hieu_ung", a.hieu_ung), ("sd_hieu", a.sd_hieu), ("sd", a.sd), ("tuong_quan", a.tuong_quan),
                           ("p_chi_sau", a.p_chi_sau), ("p_chi_truoc", a.p_chi_truoc)):
                if v_ is not None:
                    tsx[k_] = v_
            kq = tinh("before_after", tsx)
            if kq["loi"] or kq.get("chua_do"):
                raise ValueError("; ".join(kq["loi"]) or kq["mo_ta"])
            print(f"Trước–sau ghép cặp: {kq['mo_ta']}")
        elif a.lenh == "stepped-wedge":
            kq = so_cum_stepped_wedge(a.buoc, a.n, a.icc, a.sd, a.hieu_ung, a.alpha, a.luc)
            print(f"Stepped-wedge: {kq['so_cum']} cụm × {a.buoc} bước ({kq['so_giai_doan']} giai đoạn), "
                  f"{kq['tong_nguoi']} người; lực {_pt(kq['luc'])} — Hussey & Hughes 2007 (PMID 16829207)")
        elif a.lenh == "bat-cheo":
            kq = co_mau_bat_cheo(a.sd_trong, a.hieu_ung, a.alpha, a.luc)
            print(f"Bắt chéo 2×2: {kq['n']} người ({kq['moi_trinh_tu']} mỗi trình tự); lực {_pt(kq['luc'])} — Julious "
                  "2004 (PMID 15195324)")
        elif a.lenh == "its":
            kq = tinh("interrupted_time_series", {"n_truoc": a.truoc, "sd": a.sd, "rho": a.rho,
                                                  "hieu_ung": a.hieu_ung, "he_so": a.he_so, "alpha": a.alpha,
                                                  "luc": a.luc})
            if kq["loi"]:
                raise ValueError("; ".join(kq["loi"]))
            print(f"Chuỗi thời gian ngắt quãng: {kq['mo_ta']}")
        elif a.lenh == "mr":
            kq = co_mau_mr(a.r2, a.beta, a.alpha, a.luc, a.var_x, a.var_y, a.beta_ols)
            print(f"Ngẫu nhiên Mendel: {kq['n']} người; lực {_pt(kq['luc'])}, NCP {_vn(kq['ncp'], 2)} — Brion 2013 "
                  "(PMID 24159078)")
        else:
            kq = simon_hai_giai_doan(a.p0, a.p1, a.alpha, a.beta)
            print(f"Simon tối ưu : {mo_ta_simon(kq['toi_uu'])}")
            print(f"Simon minimax: {mo_ta_simon(kq['minimax'])}  — Simon 1989 (PMID 2702835)")
    except ValueError as exc:
        print(f"❌ {exc}")
        return 1
    print("Tham số (effect size, ICC, p0/p1, ρ²/β_yx, σ/ρ của chuỗi, tương quan trước–sau, tỷ lệ cặp bất tương hợp, "
          "hiệu độ dốc và tương quan trong người, tỷ lệ điều trị và c-statistic của mô hình điểm xu hướng, tỷ suất "
          "nhóm chứng và tham số phân tán, ngưỡng chấp nhận Δ và độ lệch chuẩn của hiệu hai phép đo) phải có nguồn — "
          "cần bác sĩ kiểm chứng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
