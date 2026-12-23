#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HỢP ĐỒNG CHẤT LƯỢNG CỔNG G6 — script phân tích ↔ SAP ĐÃ KHOÁ (PHA R LÔ R1, 15/08/2026).

VÌ SAO CÓ — G6 là cổng DUY NHẤT (11 cổng) chưa có lớp quality-gate, trong khi nó
đứng đúng chỗ selective-reporting và HARKing sinh sống: script phân tích lệch SAP
một li là kết quả G6.5/G7 lệch một dặm mà chữ ký G4 không bảo vệ được (chữ ký chỉ
khoá TOÀN VẸN của SAP, không khoá việc script có LÀM THEO SAP hay không).

PHẠM VI THẬT — đối chiếu ba bên: `G6_A7_ANALYSIS_SCRIPTS_<study>.md` (script sinh)
↔ `G4_A5_SAP_FINAL_<study>.md` (SAP đã khoá) ↔ ledger/checkpoint. KHÔNG chấm chất
lượng thống kê học (việc của thống kê viên), KHÔNG phải cổng ký — nhãn đạt là
`PASS_G6_SCRIPTS_CONFIRMED`: lời TỰ KHAI CÓ DẤU VẾT như G3, không phải bảo đảm
mật mã như G2/G4/G5/G8/G9/G10.

4 trạng thái rời nghĩa (khuôn G3):
  BLOCKED                            — lệch SAP/thiếu artifact: phải sửa trước khi đi tiếp
  DRAFT_NEEDS_HUMAN_PARAMETERS       — SAP còn placeholder (seed/alpha), SAP KHÔNG có seed/alpha
                                       máy-đọc-được, hoặc script còn tham số chưa điền (tên
                                       biến cụm/ngưỡng/số mức, biến dự phòng) → kết quả ĐÚNG
                                       của lần chạy tự động đầu, không phải lỗi
  READY_FOR_STATISTICIAN_REVIEW      — máy đối chiếu xong, chờ thống kê viên xác nhận
  PASS_G6_SCRIPTS_CONFIRMED          — đã có xác nhận người trong study_meta.gate_params.G6

VÁ 03/10/2026 (lượt đo ô còn trống 11 cổng — `tools/placeholder_contract.py`): (1) seed SAP §10 từng
được đọc từ CÂU VÍ DỤ nằm TRONG nhãn «[CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026)]» ⇒ cổng báo
«seed khớp SAP» khi SAP chưa hề chốt seed; nay bóc nguyên nhãn trước khi đọc; (2) seed/alpha «không
đọc được» từng chỉ cho pass=None mà vẫn PASS khi có xác nhận người ⇒ nay giữ ở DRAFT (trừ khi SAP
khai rõ «không áp dụng»); (3) §12 của SAP không phải RCT từng kéo tới HẾT tệp nên alpha được đọc từ
hộp chứng nhận khoá, che ô alpha còn trống ở §12 ⇒ nay §12 dừng ở ranh giới «## »/«---»; (4) G6-AUTO-07
soi DANH SÁCH THAM SỐ RIÊNG của khuôn sinh trong script/A7 (không quét chung ngoặc/[CẦN] trên script:
ô bảng khung, ô đánh dấu, cú pháp mã, băng cảnh báo «[CẦN CHÚ Ý …]» là hợp lệ).

THÊM 14/11/2026 (G6-AUTO-11, bác sĩ duyệt ép bằng cổng sau PR #220): SAP §4 GỌI `postStratify(` (cùng điều kiện với bộ
sinh `g6_trong_so_survey.sap_goi_post_stratify`) ⇒ phân tích CHÍNH Mục tiêu 1 là bản có trọng số khi kích hoạt, nên một
script R CHẠY trên chuỗi khoá (nạp 00_setup.R) phải tới được dòng THI HÀNH `svydesign(` + `postStratify(` — trực tiếp
hoặc qua tệp nó `source(` và hàm nó thực sự gọi; chú thích (kể cả chú thích CUỐI DÒNG), hàm không ai gọi, tệp không ai
nạp đều không tính ⇒ CHẶN. Phân tích TĨNH: không xét luồng điều khiển (`if (FALSE) …` vẫn tính là chạy).

THÊM 23/11/2026 (G6-AUTO-09 phần LƯỢT CHẠY, G7 phát hiện hai lệch G6↔SAP): đối chiếu phương pháp SAP §4 với lượt chạy
THẬT của phân tích chính (`G6_analysis_summary.json`), không chỉ với script — gộp vào G6-AUTO-09 để phân công trách
nhiệm cổng giữ một chủ: (1) họ mô hình đã chạy phải thuộc họ SAP khoá — «logistic
có điều kiện» nay là họ riêng (`logistic_dk`), SAP khai nó mà engine chạy logistic không điều kiện ⇒ CHẶN (engine
chạy hồi quy có điều kiện khi đặc tả khai `bo_ghep` — từ 23/11/2026 chiều; không tự lùi); (2) SAP khai phương
pháp KTC hiệu số nguy cơ (Newcombe/Wald) ⇒ tóm tắt phải ghi đúng phương pháp đó (`risk_diff_ci_method`); SAP
khai phương pháp G6 chưa tính (Miettinen–Nurminen, Agresti–Caffo, Newcombe có hiệu chỉnh liên tục…) ⇒ CHẶN, không
tự lùi về Wald.

THÊM 06/12/2026 (phần B, danh sách «ngoài phạm vi» máy đọc): SAP §4 khai phương pháp có tên trong y văn mà bộ máy G6
CHƯA chạy (`hop_dong_sap.NGOAI_PHAM_VI`: zero-inflated/hurdle, NB1, quasi-Poisson, chọn Poisson ↔ nhị thức âm theo kiểm
định, nhị thức âm hỗn hợp, IPTW + nhị thức âm/sống còn/đo lặp, ghép cặp điểm xu hướng, Bland–Altman có lặp, > 2 phương
pháp đo, Passing–Bablok, Deming, CCC Lin, gộp mạng lưới, Bayes — hợp đồng v6 `ngoai_pham_vi`) ⇒ G6-AUTO-09 ĐỎ khi script
không có lời gọi đúng phương pháp (`_NGOAI_PHAM_VI_SCRIPT`) hoặc tóm tắt có lượt chạy của bộ máy (phương pháp gần nhất
không thay phương pháp SAP đã khoá); script CÓ lời gọi ⇒ ⚪ chưa đo được (máy không chạy/đối chiếu được — không bao giờ
xanh, việc hệ phải xây tiếp). chay_sap_g6 từ chối chạy cùng luật.

THÊM 05/12/2026 (bác sĩ duyệt phương án (b) — «Mọi kết quả thống kê phải xuất phát từ dữ liệu đã được xác thực…»):
(1) G6-AUTO-13 — SAP đã chạy TRỌN: chỉ mục `G6_SAP_ket_qua.json` của chay_sap_g6 đối chiếu với đặc tả HIỆN HÀNH bằng
ĐÚNG `chay_sap_g6.kiem_dac_ta` (phủ mọi phân tích SAP bắt buộc, SAP còn khớp, đã duyệt); mọi phân tích phải
DA_CHAY/DA_KIEM — lỗi, chưa chạy, chờ làm tay (đặc tả khai `chua_tu_dong` thì không bao giờ tính là xong) ⇒ bản nháp
(không chặn).
Trước đây G6 có thể PASS khi phân tích phụ/độ nhạy chưa chạy.
(2) G6-AUTO-14 — nguồn gốc dữ liệu: sha256 ĐO LẠI lúc chạy ghi trong từng tóm tắt (`data_lock.sha256_do_luc_chay`) ↔
manifest khoá hiện hành ↔ tệp khoá đo lại bây giờ; lệch hay thiếu ⇒ CHẶN; tệp hỏng không đọc được ⇒ ◌ + bản nháp
(không đo được ≠ vi phạm). Trước đây cổng chỉ đọc mốc locked_at.
Cả hai thuộc NTC-G6-1 (ánh xạ bác sĩ duyệt nguyên văn 05/12/2026, config/nguyen_tac_cong.json → duyet_anh_xa).
(3) G6-AUTO-16 — đa so sánh khớp SAP §8 (NTC-G6-3, cùng lời duyệt): phương pháp đọc từ hợp đồng SAP (`da_so_sanh`);
SAP khai Bonferroni/Holm/FDR ⇒ chỉ mục phải có p hiệu chỉnh của đúng họ đặc tả đánh dấu (`ho_hieu_chinh`) và cổng TÍNH
LẠI ra cùng giá trị; phân tích phụ/nhóm nhỏ có p mà ngoài họ ⇒ phải dán nhãn THĂM DÒ (cả khi SAP khai không hiệu
chỉnh). Sai/thiếu ⇒ CHẶN; §8 chưa đọc được mà có kiểm định ⇒ ◌ + bản nháp. Trước đây SAP cam kết hiệu chỉnh nhưng bộ
máy không tính và cổng không đối chiếu.
(4) G6-AUTO-15 — giả định của mô hình chính được kiểm và xử lý theo SAP (NTC-G6-6 MỚI, cùng lời duyệt; SAMPL PMID
25441757): bộ máy ghi chẩn đoán THẬT vào tóm tắt (Cox: Schoenfeld · thứ bậc: Brant · tuyến tính: Breusch–Pagan + HC3 ·
Poisson vững: phân tán · logistic/dự báo: EPV, hội tụ · gộp: Q · chuỗi thời gian: ρ); `gia_dinh_mo_hinh.khoi` phán theo
cách xử lý ô «Giả định» SAP §5 định trước (hợp đồng `gia_dinh`). Vi phạm mà SAP không định trước cách xử lý, hoặc bộ
máy chưa chạy được cách xử lý đó, hoặc khối chỉ mục lệch tính lại ⇒ CHẶN; chẩn đoán vắng/lỗi ⇒ ◌ + bản nháp. Trước đây
giả định mô hình không phải tiêu chí cổng.
(5) G6-AUTO-17 — tái chạy tất định (NTC-G6-4 «Kết quả tái lập được», cùng lời duyệt; Đ5a): `tai_chay_g6.py chay` chạy
lại ĐÚNG `chay_sap_g6 chay` trên BẢN SAO TẠM (mã nguồn + thư mục đề tài chép ra ngoài cây làm việc), đối chiếu từng số
của mọi tóm tắt với bản đã lưu trong dung sai làm tròn, ghi biên nhận gắn băm chỉ mục + băm từng tóm tắt + dấu mã nguồn
hai lượt; cổng phán bằng ĐÚNG `tai_chay_g6.cham_bien_nhan`. Lệch khi CÙNG mã nguồn ⇒ CHẶN (kết quả đã lưu không tái lập
được); lệch do mã đã đổi sau lượt chạy ⇒ chưa đạt (chạy lại SAP); biên nhận thiếu/cũ ⇒ ◌ + bản nháp. Trước đây trụ tái
lập không có phép chạy lại nào — tóm tắt sửa tay hay nhánh không tất định vẫn qua cổng.

Dùng:  python3 tools/g6_quality_gate.py --study <mã>     (tự chạy cuối run_g6_auto)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = Path(__file__).resolve().parent
EXPORTS = HERE.parent / "exports"
# Phiên bản HỢP ĐỒNG chất lượng G6 (khuôn chung G0–G10, 08/12/2026 — khoá hệ G6): đổi luật chấm theo
# hướng làm đổi phán quyết ⇒ tăng số này; sổ đột biến `config/dot_bien_dinh_ky.json` (mã G6K-*) canh mọi
# dòng quyết định của bộ chấm.
QUALITY_CONTRACT_VERSION = "G6-2026.1"
VERSION = "1.14.0"  # 23/12/2026: G6-AUTO-09, G6-AUTO-13 — kết quả có nhóm nhiều mức phải khai kiểu biến nhóm
# 1.13.0 (23/12/2026): G6-AUTO-09 — cách tính SAP định trước (Breslow, Cox chung, Mantel–Haenszel)
# 1.12.0 (08/12/2026): khoá hệ G6 — hợp đồng G6-2026.1 + sổ đột biến phủ mọi dòng quyết định
# 1.11.0 (08/12/2026): G6-AUTO-06 v2 — thứ tự khoá theo mốc sinh GHI TRONG tệp kết quả (không chỉ mtime)
# 1.10.0 (06/12/2026): G6-AUTO-09 — phương pháp NGOÀI PHẠM VI bộ máy (hợp đồng v6 `ngoai_pham_vi`)
# 1.9.0 (05/12/2026): G6-AUTO-17 (tái chạy tất định trên bản sao tạm — NTC-G6-4; Đ5a)
# 1.8.0 (05/12/2026): G6-AUTO-12 + ý nghĩa lâm sàng (Đ6: MCID khoá ở G3 · nhãn KTC/MCID · hiệu số + NNT)
# 1.6.0 (05/12/2026): G6-AUTO-16 (đa so sánh khớp SAP §8 — NTC-G6-3)
# 1.5.0 (05/12/2026): G6-AUTO-13 (chạy TRỌN SAP) + G6-AUTO-14 (nguồn gốc dữ liệu khoá) — NTC-G6-1
# 1.4.0 (23/11/2026): G6-AUTO-09 thêm phần lượt chạy — phương pháp SAP §4 ↔ tóm tắt G6 đã chạy
# 1.3.0 (14/11/2026): G6-AUTO-11 — SAP §4 gọi postStratify( ⇒ script phải chạy svydesign( + postStratify(

# Test nạp module này bằng spec_from_file_location (không qua sys.path) — tự thêm thư mục tools/ để
# import được hợp đồng ô trống dùng chung.
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
# G6-AUTO-11 dùng CHUNG điều kiện «SAP §4 gọi postStratify(» với bộ sinh g6_trong_so_survey.
import g6_trong_so_survey as TSS  # noqa: E402
import hop_dong_sap as HD  # noqa: E402 — bộ đọc SAP duy nhất + hợp đồng SAP máy đọc
import nhom_nhieu_muc as NM  # noqa: E402 — biến nhóm nhiều mức phải khai là phân loại hay là số
import placeholder_contract as PC  # noqa: E402
import rob_me as ROBME  # noqa: E402 — ROB-ME 2023 (nguy cơ sai lệch do thiếu bằng chứng)

# 24/11/2026: dấu hiệu cũ «[CẦN»/«[can» của seed/α nay do hợp đồng SAP đo (`seed_sap.muc_con_can`,
# `alpha_sap.can_hep/can_rong`) — cùng nghĩa, một bộ đọc.

# SAP khai RÕ tham số không áp dụng (vd không có bước ngẫu nhiên) — không phải ô trống, không giữ DRAFT.
# 03/12/2026 — lớp quy chuẩn (tools/lop_quy_chuan.py Q1): G6 là cổng DUY NHẤT chưa khai cơ sở chuẩn. Hai nguồn dưới đây
# đã có sẵn trong mã (G4); ICH E9(R1) được đối chiếu nguồn chính thức 03/12/2026. Phạm vi chỉ ghi đúng điều G6 kiểm.
STANDARDS_BASIS = (
    {
        # 15/12/2026: thi hành ở rob_me.kiem qua G6-AUTO-18.
        "standard": "ROB-ME 2023",
        "scope": "Nguy cơ sai lệch do thiếu bằng chứng cho từng phép gộp của tổng quan có phân tích gộp (G6-AUTO-18)",
        "pmid": "37984978",
        "doi": "10.1136/bmj-2023-076754",
    },
    {
        "standard": "ICH E9(R1) — Addendum on Estimands and Sensitivity Analysis",
        "scope": "Phân tích chạy theo kế hoạch đã ấn định trước (SAP khoá ở G4) — G6 kiểm G4 khoá trước khi phân tích",
        "url": "https://database.ich.org/sites/default/files/E9-R1_Step4_Guideline_2019_1203.pdf",
    },
    {
        "standard": "Gamble C et al. Guidelines for the Content of Statistical Analysis Plans in Clinical Trials. "
                    "JAMA 2017;318(23):2337-43 (PMID 29260229)",
        "scope": "Seed, mức alpha và phương pháp trong script phân tích phải khớp SAP đã khoá (G6-AUTO-02/03/09)",
        "pmid": "29260229",
    },
    {
        "standard": "ICH E9 — Statistical Principles for Clinical Trials (1998)",
        "scope": "NTC-G6-1/3: phân tích đúng SAP đã khoá; phân tích nhạy",
        "url": "https://www.ema.europa.eu/en/scientific-guidelines/ich-e9-statistical-principles-clinical-trials",
    },
    {
        "standard": "CONSORT 2025",
        "scope": "NTC-G6-2/5: báo cáo đầy đủ và diễn giải kết quả thử nghiệm",
        "pmid": "40228833",
        "doi": "10.1136/bmj-2024-081123",
    },
    {
        "standard": "STROBE (von Elm và cs., 2007)",
        "scope": "NTC-G6-2/5: báo cáo đầy đủ và diễn giải kết quả nghiên cứu quan sát",
        "pmid": "18064739",
        "doi": "10.1016/S0140-6736(07)61602-X",
    },
    {
        "standard": "TOP Guidelines 2025 (Transparency and Openness Promotion)",
        "scope": "NTC-G6-4: mã và kết quả phân tích tái lập được",
        "url": "https://www.cos.io/initiatives/top-guidelines",
    },
    {
        "standard": "ASA Statement on p-Values (Wasserstein & Lazar, 2016)",
        "scope": "NTC-G6-5: diễn giải giá trị p đúng",
        "doi": "10.1080/00031305.2016.1154108",
    },
    {
        "standard": "SAMPL Guidelines (Lang & Altman, 2015)",
        "scope": "NTC-G6-6: báo cáo thống kê cơ bản",
        "pmid": "25441757",
        "doi": "10.1016/j.ijnurstu.2014.09.006",
    },
    {
        "standard": "Singapore Statement on Research Integrity (2010)",
        # 10/12/2026: trục ĐẠO ĐỨC của kiểm cuối năm trục khi khoá G6 (config/nam_truc_khoa.json) — đo bằng G6-AUTO-06
        # (kết quả sinh sau khoá dữ liệu) và G6-AUTO-08 (script chỉ đọc dữ liệu qua chốt khoá).
        "scope": "Trách nhiệm 3 «Research Methods», 4 «Research Records» — phân tích đúng bộ dữ liệu đã khoá, không "
                 "phân tích trước khoá (G6-AUTO-06, G6-AUTO-08)",
        "pmid": "21390871",
        "doi": "10.1080/08989621.2011.557296",
    },
    {
        # 22/12/2026, đọc Công báo số 530 — chỉ khai cơ sở chuẩn, không thêm tiêu chí cổng
        "standard": "Nghị định 363/2026/NĐ-CP",
        "scope": "Phân tích vượt phạm vi dữ liệu được phép; sửa đổi, giả mạo, làm sai lệch mô hình, công thức hoặc kết "
                 "quả phân tích bị xử phạt — Nghị định 363/2026/NĐ-CP, Điều 14 khoản 1 điểm a, c; khoản 3 điểm c",
        "url": "https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-363-2026-nd-cp-470550.htm",
    },
    {
        # 23/12/2026 — nghĩa vụ gốc của mục trên; chỉ khai cơ sở chuẩn
        "standard": "Luật Dữ liệu số 60/2024/QH15",
        "scope": "Chỉ phân tích dữ liệu được phép truy cập, sử dụng — Luật Dữ liệu số 60/2024/QH15, Điều 19 khoản 2",
        "url": "https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-42-vbhn-vpqh-469127.htm",
    },
)
_KHONG_AP_DUNG = HD.KHONG_AP_DUNG_RE
# 18/11/2026 — bước ngẫu nhiên / kiểm định thống kê trong script (R hoặc Python): có một trong hai thì «không áp dụng»
# của đề tài định tính KHÔNG được tự công nhận — vẫn để thống kê viên xác nhận.
_BUOC_NGAU_NHIEN = re.compile(r"set\.seed|\bsample\s*\(|\bsample_n\b|slice_sample|\brunif\b|\brnorm\b|\brbinom\b|"
                              r"np\.random|random\.(?:seed|sample|choice|shuffle|randint)|\bboot\s*\(")
_KIEM_DINH = re.compile(r"\b(?:t\.test|chisq\.test|wilcox\.test|fisher\.test|kruskal\.test|cor\.test|aov|anova|"
                        r"glm|lm|lmer|glmer|coxph|survdiff|logit|ols)\s*\(|p\.value|p_value|scipy\.stats|statsmodels")

# G6-AUTO-07 — DANH SÁCH THAM SỐ RIÊNG mà khuôn sinh run_g6_auto.py in khi KHÔNG phát hiện được biến/tham
# số (lượt đo 03/10/2026). Cố ý KHÔNG quét chung họ NHAN/ngoặc/dấu lửng trên script/A7: ô bảng khung
# «[CẦN]», ô đánh dấu, cú pháp mã «[col]», băng cảnh báo «[CẦN CHÚ Ý …]», lời nhắc «[CẦN DỮ LIỆU THẬT]» đều
# hợp lệ và sẽ ngập báo động giả. So không phân biệt hoa/thường.
_THAM_SO_KHUON_G6 = (
    "[CẦN TÊN BIẾN",            # biến cụm / phương thức trả lời (03_analysis.R thứ bậc)
    "[CẦN NGƯỠNG",              # ngưỡng gộp nhị phân độ nhạy
    "[CẦN SỐ MỨC",              # số mức kết cục thứ bậc ⇒ levels mặc định c(1, 2, 3, 4, 5)
    "[CẦN — các biến tiên đoán",  # công thức mô hình tiên lượng khi thiếu covariate
    "[CẦN XÁC ĐỊNH THEO SAP]",  # thiết kế lạ — chưa có tên phân tích/mẫu bảng
    "[xem SAP §5]",             # không phát hiện covariate ⇒ script dùng age + sex + bmi … dự phòng
    "Không tự phát hiện exposure",  # tên biến dự phòng 'exposure'
    "Không tự phát hiện outcome",   # tên biến dự phòng 'primary_outcome'
    "[CẦN SEED THEO SAP §10]",       # 00_setup.R khi SAP §10 chưa chốt seed (04/10/2026, G6-09)
    "[CẦN ALPHA THEO SAP §12]",      # 00_setup.R khi SAP §12 chưa đọc được alpha (04/10/2026, G6-09)
)
# Biến thời gian dự phòng 'follow_time' CHỈ là tham số thiếu khi phân tích chính là thời-gian-tới-biến-cố.
_THAM_SO_THOI_GIAN = "Không tự phát hiện time"
_PHAN_TICH_COX = re.compile(r"\*\*Phân tích chính:\*\*[^\n]*Cox proportional hazards")

# VÁ 2026-09-04 (Workflow đối kháng đa-agent vòng 3, HIGH) — mẫu tên file GIẢ ĐỊNH của
# G6-AUTO-06 (*KET_QUA*/*RESULTS*/stats_output*) KHÔNG khớp bất kỳ file thật nào mà
# tools/run_stats_analysis.py — cỗ máy phân tích DUY NHẤT của repo — thực sự ghi ra
# (`{gate}_table1_descriptive.txt`, `{gate}_table2_main_outcome.txt`, …). Kết quả: luật
# sinh ra để bắt "đã chạy phân tích TRƯỚC khi khoá dữ liệu" (đúng kịch bản HARKing/
# p-hacking mà docstring module này khai là lý do tồn tại) là NO-OP VĨNH VIỄN trên dây
# chuyền thật — luôn báo PASS "chưa có file kết quả chạy thật" dù file kết quả THẬT đang
# nằm ngay trên đĩa. Danh sách dưới đây chép ĐÚNG hậu tố mà run_stats_analysis.py::main()
# ghi (khoảng dòng 1483-1586) — không dùng tiền tố `{gate}` cứng vì cổng này phải bắt
# được kết quả bất kể chạy dưới nhãn G6/G7/gate nào khác.
_MAU_KET_QUA_THAT_SU = (
    "*_table1_descriptive.txt", "*_table2_main_outcome.txt", "*_table3_survival.txt",
    "*_table4_multivariate.txt", "*_table5_multiple_imputation.txt",
    "*_missing_data_summary.txt", "*_analysis_summary.json",
    "*_analysis_syntax.R", "*_survival_syntax.R",
)


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


# 24/11/2026: bộ cắt mục của cổng này chuyển về bộ đọc SAP duy nhất (ngữ nghĩa giữ nguyên) — bí danh.
_sec = HD.muc_g6


# 23/11/2026 (hợp đồng SAP máy đọc): bộ đọc SAP DUY NHẤT ở tools/hop_dong_sap.py — tên cũ là bí danh.
_bo_nhan_chua_dien = HD.bo_nhan_chua_dien


_dong_o_trong = HD.dong_con_trong


_MAU_ALPHA = HD.MAU_ALPHA
doc_seed_sap = HD.doc_seed
doc_alpha_sap = HD.doc_alpha
doc_phien_ban_r = HD.doc_phien_ban_r


ket_cuc_phu_sap = HD.ket_cuc_phu_bien


_DRAFT = "DRAFT_NEEDS_HUMAN_PARAMETERS"
_NHAN_POSTHOC = re.compile(r"post[- ]?hoc|tham do|exploratory", re.IGNORECASE)

# G6-AUTO-06 — tệp kết quả của CLI G6 (run_analysis_cli/sensitivity) và đường R (VÁ 04/10/2026, G6-06): mẫu cũ chỉ khớp
# tệp của run_stats_analysis nên kết quả CLI (G6_results_*.xlsx, G6_km_curve.png…) và R (06_phan_tich_R/output/*)
# vô hình.
_MAU_KET_QUA_G6 = (
    "G6_results_*.xlsx", "G6_results*.docx", "G6_km_curve.png", "G6_subgroup*.xlsx", "G6_evalue.xlsx",
    "G6_sensitivity_*.xlsx",
)
_THU_MUC_KET_QUA = ("", "06_ket_qua", "06_phan_tich_R/output")

def _moc_sinh_trong_tep(p: Path) -> float | None:
    """G6-AUTO-06 v2 (08/12/2026): mốc sinh GHI TRONG NỘI DUNG một tệp kết quả (epoch giây) — tóm tắt JSON của
    run_stats_analysis/đường R mang `generated` (hoặc `generated_at`). Không phải JSON/không có/hỏng ⇒ None (dùng
    mtime).
    Mốc không múi giờ hiểu là giờ máy — cùng quy ước với `locked_at` không múi ở trên (`datetime.timestamp()`)."""
    if p.suffix.lower() != ".json":
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    v = d.get("generated") or d.get("generated_at")
    try:
        return datetime.fromisoformat(str(v).strip()).timestamp() if v else None
    except ValueError:
        return None

# G6-AUTO-09 — họ mô hình: từ khoá SAP §4 (đã bỏ dấu, chữ thường) và lời gọi hàm trong script (VÁ 04/10/2026, G6-04).
_HO_SAP = HD.HO_SAP
_HO_SCRIPT = (
    ("pls_sem", re.compile(r"\bestimate_pls\s*\(|\bcsem\s*\(", re.I)),
    # 04/12/2026: hồi quy phân đoạn có sai số AR(1) — nlme::gls(correlation = corAR1) hoặc hàm dùng chung của hệ
    ("its", re.compile(r"\bcorAR1\s*\(|\bhoi_quy_phan_doan\s*\(", re.I)),
    # 05/12/2026 (M7): trước–sau GHÉP CẶP — t.test(..., paired = TRUE) / mcnemar.test / scipy ttest_rel / hàm dùng chung
    # của hệ. Đứng TRƯỚC risk_diff/linear: `t.test(` của bản ghép cặp trùng vị trí với mẫu tuyến tính, nên khi hai họ
    # khớp cùng chỗ thì họ đứng trước trong bảng này thắng (`_ho_mo_hinh_script`).
    ("paired", re.compile(r"\bt\.test\s*\([^)]*\bpaired\s*=\s*(?:TRUE|T)\b|\bmcnemar\.test\s*\(|\bttest_rel\s*\("
                          r"|\btruoc_sau\s*\(", re.I)),
    # 06/12/2026 (M1): ĐO LẶP — mô hình hỗn hợp (lme4::lmer, nlme::lme, statsmodels mixedlm) hoặc GEE (geepack::geeglm/
    # geese, statsmodels GEE) hoặc hàm dùng chung của hệ. `\blmer` không khớp `glmer(` (GLMM chưa có bộ máy kiểm chéo).
    ("do_lap", re.compile(r"\blmer\s*\(|\blme\s*\(|\bmixedlm\s*\(|\bgeeglm\s*\(|\bgeese\s*\(|\bgee\s*\("
                          r"|\bdo_lap\s*\(", re.I)),
    # 06/12/2026 (M2): NGUY CƠ CẠNH TRANH — survival::finegray, cmprsk::crr/cuminc, riskRegression::FGR, lifelines
    # AalenJohansenFitter hoặc hàm dùng chung của hệ. Đứng TRƯỚC cox: `finegray(Surv(…` khớp cả hai họ — họ đứng
    # trước thắng.
    ("canh_tranh", re.compile(r"\bfinegray\s*\(|\bcrr\s*\(|\bcuminc\s*\(|\bFGR\s*\(|AalenJohansen\w*\s*\("
                              r"|\bcanh_tranh\s*\(", re.I)),
    # 06/12/2026 (M3): ĐIỂM XU HƯỚNG có trọng số — WeightIt::weightit, ipw::ipwpoint, PSweight::PSweight hoặc hàm dùng
    # chung của hệ. Đứng TRƯỚC logistic/linear (cùng vị trí thì họ đứng trước thắng). `glm(…, weights = w)` trần không
    # đủ để nhận ra IPTW (trọng số khảo sát/tần suất cũng viết vậy) — script của bộ máy gọi hàm của hệ.
    ("diem_xu_huong", re.compile(r"\bweightit\s*\(|\bipwpoint\s*\(|\bPSweight\s*\(|\bdiem_xu_huong\s*\(", re.I)),
    # 06/12/2026 (M4): NHỊ THỨC ÂM — MASS::glm.nb, family = negative.binomial(θ), statsmodels NegativeBinomial, SPSS
    # NEGBIN hoặc hàm dùng chung của hệ. Đứng TRƯỚC poisson/logistic: script nhị thức âm thường có thêm glm Poisson
    # (kiểm định quá phân tán) phía sau, và `negative.binomial(` chứa `binomial(` (họ logistic) — vị trí sớm nhất thắng,
    # cùng vị trí thì họ đứng trước thắng.
    ("nhi_thuc_am", re.compile(r"\bglm\.nb\s*\(|\bnegative\.binomial\s*\(|\bNegativeBinomial\w*\s*\(|\bnegbin\b"
                               r"|\bnhi_thuc_am\s*\(", re.I)),
    # 06/12/2026 (M5): ĐỒNG THUẬN hai phương pháp đo — gói Bland–Altman (BlandAltmanLeh, blandr), ICC đồng thuận của
    # irr (`type = "agreement"`) / psych::ICC, SPSS RELIABILITY /ICC=MODEL(…), pingouin intraclass_corr hoặc hàm dùng
    # chung của hệ. PHÂN BIỆT HOA–THƯỜNG có chủ ý: `performance::icc(` (ICC của mô hình hỗn hợp/thiết kế cụm) không
    # phải phân tích đồng thuận; `t.test(…, paired = TRUE)` hay `cor(` (không đo đồng thuận) không qua.
    ("dong_thuan", re.compile(r"\bbland\.altman[\w.]*\s*\(|\bblandr\.\w+\s*\(|\bBlandAltman\w*\s*\(|\birr::icc\s*\("
                              r"|\bicc\s*\([^\n]*?type\s*=\s*[\"']agreement|\bICC\s*\(|(?i:/ICC\s*=\s*MODEL)"
                              r"|\bintraclass_corr\s*\(|\bdong_thuan\s*\(")),
    # 08/12/2026 (việc 3): THỬ NGHIỆM MỘT NHÁNH — clinfun::ph2simon, OneArmPhaseTwoStudy, binom.test một phía «greater»
    # (một giai đoạn) hoặc hàm dùng chung của hệ `mot_nhanh(` (00_setup.R). `binom.test(` hai phía trần hay ước lượng
    # tỷ lệ + KTC (họ proportion) KHÔNG qua: bỏ qua quy tắc dừng Simon cho KTC/p chệch (Koyama & Chen 2008).
    ("mot_nhanh", re.compile(r"\bmot_nhanh\s*\(|\bph2simon\s*\(|\bOneArmPhaseTwo\w*\s*\("
                             r"|\bbinom\.test\s*\([^\n]*alternative\s*=\s*[\"']greater")),
    # 10/12/2026 (YC-06): NGẪU NHIÊN MENDEL hai mẫu — TwoSampleMR (mr_ivw, mr_egger_regression, mr_weighted_median),
    # MendelianRandomization (mr_ivw, mr_egger, mr_median) hoặc hàm dùng chung của hệ `mr_hai_mau(` (00_setup.R). Đứng
    # TRƯỚC linear: hồi quy `lm(` của kết cục theo phơi nhiễm quan sát không phải ngẫu nhiên Mendel.
    ("mr", re.compile(r"\bmr_hai_mau\s*\(|\bmr_ivw\s*\(|\bmr_egger\w*\s*\(|\bmr_weighted_median\s*\("
                      r"|\bmr_median\s*\(|\bTwoSampleMR::mr\s*\(")),
    # 11/12/2026 (YC-06): BẢN ĐỒ CHỨNG CỨ — hàm dùng chung của hệ `ban_do_chung_cu(` (00_setup.R: đếm nguồn theo nhóm,
    # KTC Wilson, bảng chéo + ô trống). `metagen(`/`rma(` (gộp hiệu ứng) hay `binom.test(` trần KHÔNG qua.
    ("ban_do", re.compile(r"\bban_do_chung_cu\s*\(")),
    # 11/12/2026 (YC-06): LOẠT N-of-1 — hàm dùng chung của hệ `loat_n_cua_1(` (00_setup.R: trung bình từng người qua
    # chu kỳ + KTC t, gộp t một mẫu trên trung bình từng người). TRƯỚC linear: `t.test(` trần không phải loạt N-of-1.
    ("n_cua_1", re.compile(r"\bloat_n_cua_1\s*\(")),
    # 16/12/2026 (loại 3/23): BÁO CÁO CA — hàm dùng chung của hệ `dien_tien_ca(` (00_setup.R: giá trị từng mốc, đầu,
    # cuối, thay đổi, nhỏ nhất, lớn nhất của MỘT người bệnh). `binom.test(`/`lm(` trần KHÔNG qua.
    ("mo_ta_ca", re.compile(r"\bdien_tien_ca\s*\(")),
    # 16/12/2026 (loại 4/23): ĐỒNG THUẬN DELPHI — hàm dùng chung của hệ `dong_thuan_delphi(` (00_setup.R: trung vị, tứ
    # phân vị, phần trăm chấm 7–9 và 1–3 từng mục ở từng vòng, phân loại theo ngưỡng định trước). `binom.test(`/
    # `prop.test(` trần KHÔNG qua.
    ("delphi", re.compile(r"\bdong_thuan_delphi\s*\(")),
    # 11/12/2026 (YC-06): GỘP MẠNG LƯỚI — hàm dùng chung `gop_mang_luoi(` (00_setup.R: bình phương tối thiểu có trọng
    # số trên các so sánh, τ² mô men, tách Q theo thiết kế). TRƯỚC meta: `metabin(`/`rma(` trần là gộp cặp đôi.
    ("gop_mang_luoi", re.compile(r"\bgop_mang_luoi\s*\(")),
    # 17/12/2026 (loại 8/23): CA–THUẦN TẬP — hàm dùng chung của hệ `cox_ca_thuan_tap(` (00_setup.R: Cox có trọng số
    # Prentice/Barlow trên tiểu thuần tập + mọi ca, sai số chuẩn vững theo người) hoặc survival::cch. Đứng TRƯỚC cox:
    # `coxph(` trần trên mẫu ca–thuần tập coi ca bị chọn thừa như thuần tập đầy đủ ⇒ HR và KTC sai (Barlow 1999).
    ("ca_thuan_tap", re.compile(r"\bcox_ca_thuan_tap\s*\(|\bcch\s*\(")),
    # 17/12/2026 (loại 10/23): CHUỖI CA TỰ ĐỐI CHỨNG — hàm dùng chung của hệ `sccs_poisson_dk(` (00_setup.R: Poisson có
    # điều kiện theo người, offset log số ngày từng khoảng) hoặc SCCS::standardsccs. Đứng TRƯỚC cox/poisson: Poisson
    # giữa người trên mẫu chỉ có ca không so được gì (Whitaker 2006, PMID 16220518).
    ("sccs", re.compile(r"\bsccs_poisson_dk\s*\(|\bstandardsccs\s*\(")),
    # 17/12/2026 (loại 11/23): NGHIÊN CỨU SINH THÁI — hàm dùng chung của hệ `sinh_thai_nb(` (00_setup.R: nhị thức âm
    # theo khu vực, offset log số ca kỳ vọng, kèm Poisson + quasi-Poisson + VIF + SMR). Đứng TRƯỚC nhi_thuc_am/poisson:
    # `glm.nb(` trần theo người không phải phân tích theo khu vực với chuẩn hoá gián tiếp (Morgenstern 1995).
    ("sinh_thai", re.compile(r"\bsinh_thai_nb\s*\(")),
    # 17/12/2026 (loại 13/23): THỬ NGHIỆM GIAI THỪA — hàm dùng chung của hệ `giai_thua_lm(` (00_setup.R: hồi quy
    # tuyến tính theo hai yếu tố, mô hình thô và mô hình có số hạng tích A × B). Đứng TRƯỚC linear: `lm(` trần theo một
    # biến nhóm không chứng minh được hai so sánh chính và ước lượng tương tác mà CONSORT giai thừa 2023 đòi.
    ("giai_thua", re.compile(r"\bgiai_thua_lm\s*\(")),
    # 17/12/2026 (loại 12/23): LIÊN QUAN DI TRUYỀN — hàm dùng chung của hệ `di_truyen_logistic(` (00_setup.R:
    # logistic cộng tính theo số bản sao alen thứ yếu, kèm Hardy–Weinberg chính xác ở nhóm chứng, xu hướng
    # Cochran–Armitage và mô hình trội/lặn/2 bậc tự do). Đứng TRƯỚC logistic: `glm(family = binomial)` trần
    # không chứng minh được phần Hardy–Weinberg và mô hình di truyền mà STREGA 2009 đòi.
    ("di_truyen", re.compile(r"\bdi_truyen_logistic\s*\(")),
    ("cox", re.compile(r"\bcoxph\s*\(|coxphfitter|\bsurv\s*\(", re.I)),
    ("ordinal", re.compile(r"\bpolr\s*\(|\bclmm?\s*\(|\borm\s*\(", re.I)),
    ("poisson", re.compile(r"family\s*=\s*poisson|\bpoisson\s*\(\s*link", re.I)),
    ("logistic_dk", re.compile(r"\bclogit\s*\(|\bConditionalLogit\s*\(", re.I)),
    ("logistic", re.compile(r"family\s*=\s*binomial|\bbinomial\s*\(|\blogit\s*\(|\blrm\s*\(", re.I)),
    ("risk_diff", re.compile(r"\bprop\.test\s*\(|binomdiffci|\bhieu_nguy_co\b", re.I)),
    ("linear", re.compile(r"\blm\s*\(|\bt\.test\s*\(|\bols\s*\(", re.I)),
    ("meta", re.compile(r"\bmetagen\s*\(|\bmetabin\s*\(|\brma\s*\(", re.I)),
    ("roc", re.compile(r"\broc\s*\(|\bauc\s*\(", re.I)),
    ("qualitative", re.compile(r"thematic|ma hoa chu de|mã hóa chủ đề", re.I)),
    ("proportion", re.compile(r"\bBinomCI\s*\(|\bbinom\.confint\s*\(|\bbinconf\s*\(|\bsvyciprop\s*\(|\bepi\.prev\s*\(",
                              re.I)),
)


#: 06/12/2026 — lời gọi script CHỨNG MINH phương pháp NGOÀI PHẠM VI bộ máy (`hop_dong_sap.NGOAI_PHAM_VI`) đã được viết
#: (mọi mẫu của một mục phải khớp trên DÒNG THI HÀNH). Khớp ⇒ G6-AUTO-09 ⚪ (máy không chạy/đối chiếu được lượt chạy —
#: không bao giờ xanh); thiếu ⇒ ĐỎ: mô hình gần nhất (glm.nb thay zero-inflated, coxph không trọng số thay IPTW + Cox…)
#: không phải phương pháp SAP đã khoá.
#: đối số của một lời gọi R (cho phép MỘT tầng ngoặc lồng — `coxph(Surv(tg, su) ~ t, weights = w)`)
_DOI_SO = r"(?:[^()\n]|\([^()\n]*\))*?"
#: lời gọi tạo trọng số IPTW (WeightIt / ipw / PSweight) — dùng chung cho các mục IPTW kết hợp
_IPTW_GOI = re.compile(r"\b(?:weightit|ipwpoint|PSweight)\s*\(")
_NGOAI_PHAM_VI_SCRIPT = {
    "zero_inflated": (re.compile(r"\bzeroinfl\s*\(|\bziformula\s*=|\bZeroInflated\w*\s*\("),),
    "hurdle": (re.compile(r"\bhurdle\s*\(|\btruncated_nbinom|\btruncated_poisson"),),
    "nb1": (re.compile(r"\bnbinom1\b|\bNegativeBinomialP\s*\([^)]*\bp\s*=\s*1\b"),),
    "quasi_poisson": (re.compile(r"\bquasipoisson\b"),),
    "chon_poisson_nb": (re.compile(r"family\s*=\s*poisson|\bpoisson\s*\(\s*link", re.I),
                        re.compile(r"\bglm\.nb\s*\(|\bnegative\.binomial\s*\(|\bNegativeBinomial\w*\s*\(")),
    "nb_hon_hop": (re.compile(r"\bglmer\.nb\s*\(|\bnbinom2\b"),),
    "iptw_nb": (_IPTW_GOI,
                re.compile(r"\bglm\.nb\s*\(" + _DOI_SO + r"\bweights\s*=|\bnegative\.binomial\s*\(")),
    "ghep_cap_ps": (re.compile(r"\bmatchit\s*\(|\bMatch\s*\(|\bpairmatch\s*\(|\bmatch_on\s*\("),),
    "iptw_song_con": (_IPTW_GOI,
                      re.compile(r"\b(?:coxph|survfit|finegray|crr)\s*\(" + _DOI_SO + r"\bweights\s*=")),
    "iptw_do_lap": (_IPTW_GOI,
                    re.compile(r"\b(?:geeglm|geese|gee|lmer|lme|mixedlm)\s*\(" + _DOI_SO + r"\bweights\s*=")),
    "bland_altman_lap": (re.compile(r"\bagree_(?:reps|nest)\s*\(|\bloa_mixed\s*\(|\bba_rep\w*\s*\("),),
    "dong_thuan_nhieu_pp": (re.compile(r"\bICC\s*\(|\birr::icc\s*\(|\bicc\s*\(|\bkappam\.fleiss\s*\("),),
    "passing_bablok": (re.compile(r"\bPaBa\b|passing[._]?bablok", re.I),),
    "deming": (re.compile(r"\bdeming\s*\(|[\"']Deming[\"']"),),
    "ccc_lin": (re.compile(r"\bepi\.ccc\s*\(|\bCCC\s*\(|\blins?_ccc\s*\(|\bconcordance_correlation\w*\s*\("),),
    "gop_mang_luoi_nhieu_nhanh": (re.compile(r"\bnetmeta\s*\(|\bset_agd_\w+\s*\(|\bnma\s*\("),),
    "bayes": (re.compile(r"\bbrm\s*\(|\bstan_\w+\s*\(|\bstan\s*\(|\bjags\w*\s*\(|\binla\s*\(|\bMCMCglmm\s*\("
                         r"|\bbayesmeta\s*\(|\bpm\.sample\s*\("),),
    # 08/12/2026: thử nghiệm một nhánh > 2 giai đoạn — gsDesign::gsBinomialExact (biên nhị thức chính xác nhiều giai
    # đoạn) hoặc gói ph2mult; bộ máy mot_nhanh chỉ suy luận 1–2 giai đoạn (Koyama & Chen 2008, PMID 17960777)
    # 24/12/2026: mô hình dự báo Cox — phải có cả mô hình và thẩm định nội bộ (độ phân biệt, độ hiệu chuẩn)
    "du_bao_song_con": (re.compile(r"\b(?:cph|coxph)\s*\("),
                        re.compile(r"\b(?:validate|calibrate|Score|val\.surv|pec)\s*\(")),
    "mot_nhanh_nhieu_giai_doan": (re.compile(r"\bgsBinomialExact\s*\(|\bph2mult\w*\s*\("),),
    # 17/12/2026 (ca–thuần tập, loại 8/23) — khớp gợi ý `hop_dong_sap.GOI_Y_NGOAI_PHAM_VI`: tiểu thuần tập phân tầng
    # ⇒ survival::cch(…, stratum = …) (Borgan 2000) hoặc survey::twophase(strata = …) rồi svycoxph; nguy cơ cạnh tranh
    # ⇒ finegray/crr/CSC kèm coxph/crr/FGR/CSC có trọng số tiểu thuần tập (weights = …)
    "ca_thuan_tap_phan_tang": (re.compile(r"\bcch\s*\(" + _DOI_SO + r"\bstratum\s*=|\btwophase\s*\("
                                          + _DOI_SO + r"\bstrata\s*="),),
    "ca_thuan_tap_canh_tranh": (re.compile(r"\b(?:finegray|crr|FGR|CSC)\s*\("),
                                re.compile(r"\b(?:coxph|crr|FGR|CSC)\s*\(" + _DOI_SO + r"\bweights\s*=")),
    # 17/12/2026 (chuỗi ca tự đối chứng, loại 10/23) — khớp gợi ý `hop_dong_sap.GOI_Y_NGOAI_PHAM_VI`: khoảng tuổi/mùa
    # ⇒ SCCS::standardsccs(…, agegrp = …/seasongrp = …); nhiều đợt phơi nhiễm ⇒ adrug/aedrug = cbind(…); giai đoạn
    # quan sát kết thúc phụ thuộc biến cố ⇒ SCCS::eventdepenobs(…)
    "sccs_tuoi_mua": (re.compile(r"\bstandardsccs\s*\(" + _DOI_SO + r"\b(?:agegrp|seasongrp)\s*="),),
    "sccs_nhieu_dot": (re.compile(r"\bstandardsccs\s*\(" + _DOI_SO + r"\ba?e?drug\s*=\s*cbind\s*\("),),
    "sccs_ket_thuc_phu_thuoc": (re.compile(r"\beventdepenobs\s*\("),),
    # 17/12/2026 (nghiên cứu sinh thái, loại 11/23) — khớp gợi ý `hop_dong_sap.GOI_Y_NGOAI_PHAM_VI`: không gian ⇒
    # spdep/CARBayes (S.CARbym, moran.test, nb2listw); đa mức ⇒ glmer.nb/glmmTMB có hiệu ứng ngẫu nhiên theo khu vực;
    # chuỗi thời gian ⇒ dlnm::crossbasis
    "sinh_thai_khong_gian": (re.compile(r"\bS\.CAR\w*\s*\(|\bmoran\.(?:test|mc)\s*\(|\blm\.morantest\s*\("
                                        r"|\bnb2listw\s*\(|\bbym2?\s*\("),),
    "sinh_thai_da_muc": (re.compile(r"\bglmer\.nb\s*\(|\bglmmTMB\s*\(" + _DOI_SO + r"\(\s*1\s*\|"),),
    "sinh_thai_chuoi_thoi_gian": (re.compile(r"\bcrossbasis\s*\(|\bcrosspred\s*\("),),
    # 17/12/2026 (liên quan di truyền, loại 12/23) — khớp gợi ý `hop_dong_sap.GOI_Y_NGOAI_PHAM_VI`: toàn hệ
    # gen ⇒ PLINK --assoc/--logistic hoặc GWAS trong R (qqman); đơn bội ⇒ haplo.stats; gán kiểu gen ⇒
    # IMPUTE2/Minimac; gia đình ⇒ TDT hoặc mô hình hỗn hợp theo quan hệ họ hàng (GCTA/GEMMA)
    "di_truyen_toan_he_gen": (re.compile(r"--(?:assoc|logistic|linear)\b|\bqqman\b|\bmanhattan\s*\("
                                         r"|\bGenomeWideAssociation\w*\s*\("),),
    "di_truyen_don_boi": (re.compile(r"\bhaplo\.(?:glm|em|score)\s*\(|\bhaplo\.stats\b|\bPHASE\b"
                                     r"|\b(?:LD|ld)\.?(?:heatmap|plot)\s*\("),),
    "di_truyen_gan_kieu_gen": (re.compile(r"\bIMPUTE2?\b|\b[Mm]inimac\d*\b|\bimpute2?\s*\(|\bdosage\b"),),
    "di_truyen_gia_dinh": (re.compile(r"\btdt\s*\(|--tdt\b|\bGCTA\b|\bGEMMA\b|\bgrm\b|\bkinship2?\b"),),
    # 17/12/2026 (thử nghiệm giai thừa, loại 13/23) — khớp gợi ý `hop_dong_sap.GOI_Y_NGOAI_PHAM_VI`: bộ phận ⇒ FrF2;
    # theo cụm ⇒ lmer; nhiều yếu tố ⇒ lm/glm có công thức nối ≥ ba yếu tố bằng «*»; kết cục khác ⇒ glm(family =
    # binomial/poisson) hoặc coxph có số hạng tương tác «*»
    "giai_thua_bo_phan": (re.compile(r"\bFrF2\b|\bfrac\.design\s*\(|\bFrF2\s*\("),),
    "giai_thua_cum": (re.compile(r"\blmer\s*\(" + _DOI_SO + r"\(\s*1\s*\|"),),
    "giai_thua_nhieu_yeu_to": (re.compile(r"\b(?:lm|glm)\s*\([^~\n]*~[^,\n]*\*[^,\n]*\*"),),
    "giai_thua_ket_cuc_khac": (re.compile(r"\bglm\s*\([^~\n]*~[^,\n]*\*" + _DOI_SO
                                          + r"\bfamily\s*=\s*(?:\w+::)?(?:binomial|poisson|quasipoisson)"
                                          r"|\bcoxph\s*\([^~\n]*~[^,\n]*\*"),),
}


def phuong_phap_npv_thieu_trong_script(npv: list, script: str) -> list[str]:
    """Tên các phương pháp NGOÀI PHẠM VI (mục hợp đồng `ngoai_pham_vi`) mà `script` (đã lọc dòng thi hành) KHÔNG có đủ
    lời gọi chứng minh; mục không có mẫu nhận diện ⇒ coi như thiếu (fail-closed)."""
    thieu = []
    for x in npv or []:
        mau = _NGOAI_PHAM_VI_SCRIPT.get(x.get("ma") if isinstance(x, dict) else None)
        if not mau or not all(m.search(script or "") for m in mau):
            thieu.append(str(x.get("ten") if isinstance(x, dict) else x))
    return thieu


def _goc_repo(thu_muc: Path, repo_root: Path | None) -> Path:
    """Gốc repo chứa exports/<study>: tham số tường minh > suy từ out_dir (…/exports/<study>) > repo của công cụ."""
    if repo_root is not None:
        return Path(repo_root)
    if thu_muc.parent.name == "exports":
        return thu_muc.parent.parent
    return HERE.parent


def _g4_da_khoa(study: str, sap_p: Path, root: Path) -> tuple[bool, str]:
    """(G4 khoá THẬT?, nguồn) — chữ ký sổ cái đúng vai khớp SAP hiện tại VÀ G4 chấm trực tiếp PASS_G4_SAP_LOCKED.

    VÁ 04/10/2026 (soát từng cổng, G6-01): bản cũ rơi về `g4_was_locked` TỰ KHAI trong G6_checkpoint (trường lấy từ
    g4_status mà run_g4_auto không bao giờ ghi LOCKED) và cho PASS; lại gọi ledger_approved KHÔNG truyền repo_root nên
    đề tài ngoài repo (thư mục tạm, --exports-root) luôn bị đọc sổ cái của repo thật."""
    try:
        import gate_contract as gc  # noqa: PLC0415 — import lười, tránh vòng import lúc nạp
        if not gc.ledger_approved("G4", study, sap_p, repo_root=root):
            return False, "sổ cái không có chữ ký G4 hợp lệ khớp SAP hiện tại"
        if not gc.g4_quality_contract_satisfied(study, repo_root=root):
            return False, "có chữ ký nhưng G4 chấm trực tiếp KHÔNG phải PASS_G4_SAP_LOCKED"
    except Exception as exc:  # noqa: BLE001 — không đo được không phải «đã khoá»
        return False, f"không đo được ({type(exc).__name__})"
    return True, "sổ cái (chữ ký thật) + G4 chấm trực tiếp PASS_G4_SAP_LOCKED"


def _g5_da_khoa(study: str, thu_muc: Path, root: Path) -> tuple[bool, dict]:
    """(dữ liệu đã khoá + G5 đã ký thật?, manifest) — mốc khoá lấy từ DATA_LOCK_manifest, không từ mtime checkpoint."""
    try:
        manifest = json.loads((thu_muc / "DATA_LOCK_manifest.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        manifest = {}
    if not isinstance(manifest, dict) or manifest.get("status") != "LOCKED_FOR_ANALYSIS":
        return False, manifest if isinstance(manifest, dict) else {}
    try:
        import gate_contract as gc  # noqa: PLC0415
        return bool(gc.ledger_approved("G5", study, thu_muc / "G5_checkpoint.json", repo_root=root)), manifest
    except Exception:  # noqa: BLE001
        return False, manifest


def _dong_thi_hanh(text: str) -> list[str]:
    """Các dòng THI HÀNH (bỏ dòng chú thích «#…» và dòng định nghĩa hàm «def …») — chốt phải khớp dòng chạy thật."""
    ra = []
    for d in text.splitlines():
        s = d.strip()
        if not s or s.startswith("#") or s.startswith("def "):
            continue
        ra.append(s)
    return ra


def _co_dong_thi_hanh(text: str, mau: str) -> bool:
    bt = re.compile(mau)
    return any(bt.search(d) for d in _dong_thi_hanh(text))


# ── G6-AUTO-11: đường chạy thật của trọng số hậu phân tầng (THÊM 14/11/2026) ──────────────────────────────────────────
_RE_SVYDESIGN = r"\bsvydesign\s*\("
_RE_POSTSTRATIFY = r"\bpostStratify\s*\("
# Định nghĩa hàm R CẤP CAO: tên ở CỘT 0, «<-» hoặc «=», rồi function( — khuôn của bộ sinh và phong cách tidyverse.
_RE_HAM_R_CAP_CAO = re.compile(r"^([A-Za-z.][\w.]*)\s*(?:<-|=)\s*function\s*\(")


def _bo_chu_thich_r(dong: str) -> str:
    """Một dòng R đã cắt CHÚ THÍCH: bỏ từ dấu «#» đầu tiên nằm NGOÀI chuỗi '…', "…" hoặc tên `…` (có thoát «\\»).

    SỬA 14/11/2026 (người duyệt PR #228): `_dong_thi_hanh` chỉ bỏ dòng BẮT ĐẦU bằng «#», nên chú thích CUỐI DÒNG
    (`tk_w <- tk0  # survey::postStratify(`) vẫn bị tính là lời gọi ⇒ G6-AUTO-11 xanh giả (§0.8). Chỉ dùng cho
    G6-AUTO-11 — các check khác giữ nguyên nghĩa. Chuỗi nhiều dòng và chuỗi thô r"(…)" không được theo dõi qua dòng:
    phần nằm trong chuỗi ở các dòng sau có thể bị cắt (chỉ có thể làm MẤT lời gọi ⇒ nghiêng về chặn, không xanh giả)."""
    nhay = ""
    i = 0
    while i < len(dong):
        c = dong[i]
        if nhay:
            if c == "\\":
                i += 2
                continue
            if c == nhay:
                nhay = ""
        elif c in "'\"`":
            nhay = c
        elif c == "#":
            return dong[:i].rstrip()
        i += 1
    return dong


def _bo_chu_thich_tep_r(noi_dung: str) -> str:
    """Cả script R sau khi cắt chú thích từng dòng (`_bo_chu_thich_r`) — giữ nguyên số dòng và thụt lề."""
    return "\n".join(_bo_chu_thich_r(d) for d in noi_dung.splitlines())


def _tach_ham_r(noi_dung: str) -> tuple[list[str], dict[str, list[str]]]:
    """(dòng CẤP CAO, {tên hàm cấp cao: dòng thân}) của một script R — dòng thô, chưa lọc chú thích.

    Thân hàm nhiều dòng = từ dòng `ten <- function(… {` ở cột 0 tới dòng `}` đứng một mình ở cột 0; hàm một dòng (không
    mở «{» chưa đóng) coi cả dòng là thân. Thân không đóng tới hết tệp ⇒ trả phần đó về CẤP CAO (không đoán chặn)."""
    cap_cao: list[str] = []
    ham: dict[str, list[str]] = {}
    ten: str | None = None
    than: list[str] = []
    dong_mo: str = ""
    for d in noi_dung.splitlines():
        if ten is not None:
            if d.rstrip() == "}":
                ham.setdefault(ten, []).extend(than)
                ten, than = None, []
            else:
                than.append(d)
            continue
        m = _RE_HAM_R_CAP_CAO.match(d)
        if not m:
            cap_cao.append(d)
        elif d.count("{") > d.count("}"):
            ten, than, dong_mo = m.group(1), [], d
        else:
            ham.setdefault(m.group(1), []).append(d[m.end():])
    if ten is not None:
        cap_cao += [dong_mo, *than]
    return cap_cao, ham


def _chuoi_nap_r(goc: str, scripts: dict[str, str]) -> list[str]:
    """Tệp R mà `goc` nạp bằng `source(…<tên tệp>…)` trên DÒNG THI HÀNH — bắc cầu, gồm cả `goc`, giữ thứ tự gặp.

    `source(` chỉ nằm trong chú thích cuối dòng không tính là nạp (`_bo_chu_thich_r`)."""
    r_tep = [t for t in scripts if t.lower().endswith(".r")]
    chuoi, hang = [goc], [goc]
    while hang:
        t = hang.pop(0)
        sach = _bo_chu_thich_tep_r(scripts[t])
        for khac in r_tep:
            if khac not in chuoi and _co_dong_thi_hanh(sach, rf"source\([^)]*{re.escape(khac)}"):
                chuoi.append(khac)
                hang.append(khac)
    return chuoi


def _dong_chay_that_r(chuoi: list[str], scripts: dict[str, str]) -> list[str]:
    """Dòng THI HÀNH thật sự chạy của một chuỗi tệp R: dòng cấp cao + thân các hàm GỌI ĐƯỢC từ đó (bắc cầu).

    Hàm định nghĩa mà không dòng chạy nào gọi tới ⇒ thân của nó không tính (dòng «thi hành» trong hàm chết không chạy).
    Chú thích (kể cả CUỐI DÒNG) bị cắt TRƯỚC khi tách hàm và dò lời gọi (`_bo_chu_thich_r`): `x <- list()  # f(` không
    gọi f, và `}  # hết hàm` vẫn đóng thân hàm.

    Giới hạn của phân tích TĨNH: không xét luồng điều khiển — dòng chạy trong nhánh không bao giờ vào (`if (FALSE) …`,
    sau `stop(`/`return(`) vẫn tính là chạy; cổng chỉ bắt các cách tắt bằng xoá/chú thích/không nạp/không gọi.
    """
    cap_cao: list[str] = []
    ham: dict[str, list[str]] = {}
    for t in chuoi:
        cc, h = _tach_ham_r(_bo_chu_thich_tep_r(scripts[t]))
        cap_cao += _dong_thi_hanh("\n".join(cc))
        for ten, than in h.items():
            ham.setdefault(ten, []).extend(_dong_thi_hanh("\n".join(than)))
    chay, da_goi = list(cap_cao), set()
    while True:
        moi = [ten for ten in ham if ten not in da_goi
               and any(re.search(rf"(?<![\w.]){re.escape(ten)}\s*\(", d) for d in chay)]
        if not moi:
            return chay
        for ten in moi:
            da_goi.add(ten)
            chay += ham[ten]


#: Tệp Python «dẫn đường» run_g6_auto sinh cho thiết kế không có thời gian-đến-biến-cố (F14, 16/10/2026).
_TEP_DAN_DUONG = ("run_analysis_cli.py", "sensitivity_analysis.py")
_DAU_DAN_DUONG = "— DẪN ĐƯỜNG (đề tài "
_RE_PHAN_TICH_PY = re.compile(r"read_csv\(|read_excel\(|read_parquet\(|\bopen\(|\bexec\(|\beval\(|subprocess|"
                              r"^(?:import|from)\s+(?:pandas|numpy|lifelines|statsmodels|scipy|sklearn)\b")


def _la_tep_dan_duong(ten: str, noi_dung: str) -> bool:
    """Tệp dẫn đường của bộ sinh G6: chỉ in lệnh đúng phương pháp rồi thoát — không đọc dữ liệu, không phân tích.

    THÊM 16/10/2026 (F14, diễn tập C1a). Nhận diện bằng ĐÚNG tên tệp + dòng mô tả của bộ sinh + KHÔNG có dòng thi hành
    nào đọc tệp/nạp thư viện phân tích — đổi tên script phân tích thật hay chép dòng mô tả vào script có pandas đều
    không lọt. Tệp dẫn đường không vào G6-AUTO-08 (không đọc dữ liệu) và G6-AUTO-10 (không có kết quả để tái lập)."""
    if ten not in _TEP_DAN_DUONG or _DAU_DAN_DUONG not in noi_dung:
        return False
    return not any(_RE_PHAN_TICH_PY.search(d) for d in _dong_thi_hanh(noi_dung))


ket_cuc_chinh_sap = HD.ket_cuc_chinh_bien


def _la_dinh_tinh(thu_muc: Path, hd_nd: dict) -> bool:
    """Đề tài ĐỊNH TÍNH? — bộ giải thiết kế dùng chung (G2 > G1); không giải được thì theo họ phương pháp SAP §4 của
    HỢP ĐỒNG SAP (`hd_nd` = phần nội dung)."""
    try:
        import gate_contract as gc  # noqa: PLC0415 — import lười, tránh vòng import lúc nạp

        ma, _ = gc.resolve_design_code(thu_muc, default="")
        if ma:
            return str(ma).strip().lower() == "qualitative"
    except Exception:  # noqa: BLE001 — không giải được thì dùng tín hiệu SAP
        pass
    return "qualitative" in ((hd_nd or {}).get("phan_tich_chinh") or {}).get("ho_mo_hinh", [])


def _alpha_khong_ap_dung(add, thu_muc: Path, hd_nd: dict, art: str) -> None:
    """G6-AUTO-03 khi SAP §12 khai alpha «không áp dụng» (18/11/2026).

    Đề tài ĐỊNH TÍNH (thiết kế đã chốt) mà script không có kiểm định/mô hình thống kê nào ⇒ ĐẠT (đo được). Còn lại —
    thiết kế định lượng, hoặc script vẫn có kiểm định — để thống kê viên xác nhận như cũ."""
    if _la_dinh_tinh(thu_muc, hd_nd) and not _KIEM_DINH.search(art):
        add("G6-AUTO-03", True, "SAP §12 khai alpha KHÔNG ÁP DỤNG — đề tài định tính (thiết kế đã chốt) và script "
                                "không có kiểm định thống kê nào")
    else:
        add("G6-AUTO-03", None, "SAP §12 khai alpha KHÔNG ÁP DỤNG — thống kê viên xác nhận (không "
                                "suy đoán hộ)")


def _la_gia_tri_tung_lan_do(thu_muc: Path, ten: str, art_bd: str) -> bool:
    """`ten` là công thức cho TỪNG LẦN ĐO (`lap_k` ở _bien-phai-sinh.csv, vd `egfr_k` ⇒ egfr_1…egfr_12), không phải
    kết cục của một người, và có biến mức người dựng từ nó đang nằm trong script. 22/12/2026 (diễn tập BTM): dòng «Đơn
    vị / ngưỡng» của SAP §2 nhắc `egfr_k` ⇒ cổng tưởng một kết cục bị bỏ. Không có biến mức người nào ⇒ vẫn là vắng."""
    import bien_phai_sinh as BPS  # noqa: PLC0415 — chỉ cần khi có tên vắng

    try:
        bien = BPS.doc_dac_ta(Path(thu_muc))
    except (BPS.TuChoi, BPS.LoiCongThuc, OSError, ValueError):
        return False
    goc = _bo_dau(ten)
    cong_thuc = {b.goc: b for b in bien if b.lap_k and _bo_dau(b.goc) == goc}
    if not cong_thuc:
        return False
    # «egfr_k» ⇒ mẫu ô «egfr_{k}» trong công thức của biến mức người
    mau = re.compile("[\"']" + re.escape(re.sub(r"_k(?=_|$)", "_{k}", next(iter(cong_thuc)), count=1)) + "[\"']")
    return any(not b.lap_k and mau.search(b.cong_thuc) and _bo_dau(b.goc) in art_bd for b in bien)


def _nhom_con_trong_script(noi_dung: str) -> list[tuple[str, bool]]:
    """[(tên biến nhóm con, đã dán nhãn post-hoc CÙNG khối)] trong một script (VÁ 04/10/2026, G6-03).

    Nhận: khai `subgroup_var = x` / chú thích «# Subgroup: x»; vòng lặp `for sg in ['a', 'b']`; ngưỡng tuổi cứng
    («age>=70», `AGE_CUT = 70`). Nhãn post-hoc/thăm dò chỉ miễn trừ khi nằm TRÊN CÙNG dòng hoặc hai dòng ngay trước —
    bản cũ dùng cờ TOÀN CỤC: một chữ «exploratory» ở tệp khác miễn trừ mọi nhóm con ngoài SAP."""
    ra: list[tuple[str, bool]] = []
    dong = noi_dung.splitlines()
    for i, d in enumerate(dong):
        bd = _bo_dau(d)
        nhan = bool(_NHAN_POSTHOC.search(" ".join(_bo_dau(x) for x in dong[max(0, i - 2):i + 1])))
        for m in re.finditer(r"subgroup[_ ]?(?:var|bien)?\s*(?:=|:|<-)\s*['\"]?([a-z][a-z0-9_]{1,})", bd):
            if bd[:m.start()].rstrip()[-1:] in ("(", ","):
                continue  # đối số từ khoá «Subgroup=…» của dict(...)/lời gọi = nhãn cột kết quả, không phải lời khai
            ra.append((m.group(1), nhan))
        m = re.search(r"for\s+(?:sg|sub|subgroup|nhom_con)\s+in\s+\[([^\]]*)\]", bd)
        if m:
            ra.extend((t, nhan) for t in re.findall(r"['\"]([a-z][a-z0-9_]*)['\"]", m.group(1)))
        if re.search(r"['\"](?:age|tuoi)\s*>=\s*\d+['\"]|\bage_cut\s*=\s*\d+", bd):
            ra.append(("age", nhan))
    return ra


_bo_dau_d = HD.bo_dau_d
_ho_mo_hinh_sap = HD.ho_mo_hinh


# ── G6-AUTO-09 phần LƯỢT CHẠY (23/11/2026): phương pháp SAP §4 ↔ phương pháp ĐÃ CHẠY (G6_analysis_summary.json) ──
# G6-AUTO-09 chỉ đọc SCRIPT; lượt chạy thật của engine (chay_sap_g6 → run_stats_analysis) có thể khác script. Hai lệch
# G7 phát hiện: bệnh–chứng SAP «logistic có điều kiện» mà engine chạy logistic không điều kiện; thử nghiệm không kém hơn
# SAP «KTC Newcombe» mà engine tính KTC Wald, không ghi tên phương pháp.
_DONG_HIEU_SO = HD.DONG_HIEU_SO
KC_HIEU_SO_HO_TRO = HD.KC_HIEU_SO_HO_TRO
KC_HIEU_SO_CHUA_HO_TRO = HD.KC_HIEU_SO_CHUA_HO_TRO
phuong_phap_kc_hieu_so_sap = HD.phuong_phap_kc_hieu_so


_HO_DAC_THU = {"chan_doan": {"roc"}, "gop": {"meta"}, "dinh_tinh": {"qualitative"}, "du_bao": {"logistic"},
               "chuoi_thoi_gian": {"its"}, "truoc_sau": {"paired"}, "do_lap": {"do_lap"}, "canh_tranh": {"canh_tranh"},
               "diem_xu_huong": {"diem_xu_huong"}, "nhi_thuc_am": {"nhi_thuc_am"},
               "dong_thuan": {"dong_thuan"}, "mot_nhanh": {"mot_nhanh"}, "mr": {"mr"},
               "ban_do": {"ban_do"}, "n_cua_1": {"n_cua_1"},
               "gop_mang_luoi": {"gop_mang_luoi"}, "mo_ta_ca": {"mo_ta_ca"},
               "delphi": {"delphi"}, "ca_thuan_tap": {"ca_thuan_tap"},
               "sccs": {"sccs"}, "sinh_thai": {"sinh_thai"},
               "di_truyen": {"di_truyen"}, "giai_thua": {"giai_thua"}}


def ho_mo_hinh_tom_tat(tom: dict) -> set[str]:
    """Họ mô hình engine ĐÃ CHẠY theo tóm tắt G6 (khối có ước lượng, không tính khối lỗi). Rỗng = không nhận ra."""
    ho: set[str] = set()
    if not isinstance(tom, dict):
        return ho
    mv = tom.get("multivariate")
    if isinstance(mv, dict) and mv.get("model") and not mv.get("error"):
        m = str(mv["model"]).lower()
        if m.startswith("logistic_dk") or "conditional" in m or "clogit" in m:
            ho.add("logistic_dk")
        elif m.startswith("logistic"):
            ho.add("logistic")
        elif m.startswith("linear"):
            ho.add("linear")
    for khoa, ten in (("poisson_pr", "poisson"), ("ordinal", "ordinal")):
        k = tom.get(khoa)
        if isinstance(k, dict) and k.get("model") and not k.get("error"):
            ho.add(ten)
    sv = tom.get("survival")
    if isinstance(sv, dict) and sv and not sv.get("error"):
        ho.add("cox")
    if isinstance(tom.get("ty_le"), list) and tom["ty_le"]:
        ho.add("proportion")
    po = tom.get("primary_outcome")
    if isinstance(po, dict) and not po.get("error"):
        if po.get("risk_diff") is not None:
            ho.add("risk_diff")
        if po.get("outcome_type") == "continuous" and po.get("md_crude") is not None:
            ho.add("linear")
    ho |= _HO_DAC_THU.get(str(tom.get("loai_dac_thu") or ""), set())
    pls = tom.get("pls_sem")
    if isinstance(pls, dict) and pls.get("danh_gia") and not (pls.get("loi") or {}).get("seminr"):
        ho.add("pls_sem")
    return ho


def _doi_chieu_luot_chay_vao_auto09(ket: list[dict], thu_muc: Path, hd_nd: dict, trang_thai: str) -> str:
    """Ghép kết quả đối chiếu SAP §4 (HỢP ĐỒNG SAP — `hd_nd` là phần nội dung) ↔ lượt chạy thật vào mục G6-AUTO-09 vừa
    thêm; trả trạng thái cổng mới."""
    k9 = next(k for k in reversed(ket) if k["id"] == "G6-AUTO-09")
    tom_p = thu_muc / "G6_analysis_summary.json"
    tom = None
    if tom_p.is_file():
        try:
            tom = json.loads(tom_p.read_text(encoding="utf-8"))
        except ValueError:
            k9.update(detail=k9["detail"] + " · LƯỢT CHẠY: G6_analysis_summary.json hỏng — chưa đối chiếu được "
                                             "phương pháp đã chạy với SAP §4",
                      **({"pass": None} if k9["pass"] is True else {}))
            return _DRAFT if trang_thai != "BLOCKED" else trang_thai
    dat, chi_tiet = doi_chieu_hop_dong_da_chay(hd_nd, tom if isinstance(tom, dict) else None,
                                               NM.loai_bien_tu_dien(thu_muc, thu_muc.name))
    k9["detail"] = f"{k9['detail']} · LƯỢT CHẠY: {chi_tiet}"
    if dat is False:
        k9.update({"pass": False, "blocking": True})
    elif dat is None and co_khoi_phan_tich(tom) and k9["pass"] is True:
        # tóm tắt CÓ khối phân tích chính mà không nhận ra họ (vd mô hình chính lỗi) ⇒ chưa đối chiếu được ⇒ không PASS
        k9["pass"] = None
        return _DRAFT
    return trang_thai


#: khối phân tích chính trong G6_analysis_summary.json (run_stats_analysis / phan_tich_thiet_ke_dac_thu)
KHOI_PHAN_TICH = ("primary_outcome", "multivariate", "poisson_pr", "ordinal", "survival", "ty_le", "loai_dac_thu",
                  "dac_thu", "pls_sem")


def co_khoi_phan_tich(tom) -> bool:
    """Tóm tắt có ít nhất một khối phân tích chính — tóm tắt chỉ có siêu dữ liệu (N, khoá dữ liệu) chưa ghi lượt chạy
    nào để đối chiếu: giữ kết quả theo script, ghi rõ «chưa đo lượt chạy» (như khi chưa có tóm tắt)."""
    return isinstance(tom, dict) and any(tom.get(k) not in (None, {}, []) for k in KHOI_PHAN_TICH)


def doi_chieu_phuong_phap_da_chay(sap4: str, tom: dict | None, sap5: str = "") -> tuple[bool | None, str]:
    """Bản nhận CHỮ của §4/§5 (kiểm đơn vị): dựng phần hợp đồng tương ứng bằng bộ đọc SAP duy nhất rồi đối chiếu."""
    kc = HD.phuong_phap_kc_hieu_so(sap4)
    nd = {"phan_tich_chinh": {"ho_mo_hinh": sorted(HD.ho_mo_hinh(sap4))},
          "khoang_tin_cay": {"hieu_so_nguy_co": kc["phuong_phap"], "hieu_so_chua_ho_tro": kc["chua_ho_tro"]},
          "bien_co_hiem": HD.phuong_phap_bien_co_hiem(sap5) if sap5 else {},
          "cach_tinh": HD.cach_tinh_sap(sap4, sap5),
          "ngoai_pham_vi": HD.phuong_phap_ngoai_pham_vi(sap4)}
    return doi_chieu_hop_dong_da_chay(nd, tom)


def loi_cach_tinh_da_chay(hd_nd: dict, tom: dict) -> list[str]:
    """Cách tính SAP định trước ↔ cách lượt CHÍNH đã chạy (23/12/2026), HAI CHIỀU: SAP khai Breslow, mô hình Cox chung
    hay Mantel–Haenszel mà lượt chạy dùng cách khác, hoặc lượt chạy dùng cách khác mặc định mà SAP không khai ⇒ không
    đạt. Đọc cách đã chạy từ `dac_ta_phan_tich` của tóm tắt; tóm tắt cũ không ghi ⇒ mặc định (bộ máy cũ chỉ có mặc
    định)."""
    import chay_sap_g6 as CS6  # noqa: PLC0415 — import lười (chay_sap_g6 import lười cổng này)

    ct = hd_nd.get("cach_tinh") or {}
    da_chay = tom.get("dac_ta_phan_tich") if isinstance(tom.get("dac_ta_phan_tich"), dict) else {}
    loi = []
    for k in CS6.ap_dung_cach_tinh(da_chay):
        if k in (ct.get("mo_ho") or []):
            loi.append(f"SAP §4/§5 khai hai cách trái nhau cho «{k}» — không biết lượt chạy đúng cách nào")
            continue
        can = CS6.cach_tinh_hieu_luc(k, (ct.get("chinh") or {}).get(k))
        chay = CS6.cach_tinh_hieu_luc(k, da_chay.get(k))
        if can != chay:
            loi.append(f"SAP định trước {CS6.ten_cach_tinh(k, can)} nhưng phân tích chính đã chạy "
                       f"{CS6.ten_cach_tinh(k, chay)}")
    return loi


def doi_chieu_hop_dong_da_chay(hd_nd: dict, tom: dict | None, loai_bien: dict | None = None
                               ) -> tuple[bool | None, str]:
    """Phần «lượt chạy» của G6-AUTO-09: (đạt?, chi tiết) — phương pháp HỢP ĐỒNG SAP (họ mô hình §4, KTC hiệu số nguy
    cơ, biến cố hiếm §5) ↔ tóm tắt G6 đã chạy, và biến nhóm nhiều mức đã khai kiểu (`loai_bien`: từ điển của đề tài,
    `NM.loai_bien_tu_dien`). None = không đo được (chưa có tóm tắt / không nhận ra họ / không biết số nhóm)."""
    if not tom:
        return None, ("chưa có G6_analysis_summary.json (phân tích chính chưa chạy) — chưa đối chiếu được phương pháp "
                      "SAP §4 với lượt chạy thật")
    if not co_khoi_phan_tich(tom):
        return None, ("G6_analysis_summary.json chưa có khối phân tích chính (chỉ siêu dữ liệu) — chưa đối chiếu được "
                      "phương pháp SAP §4 với lượt chạy thật")
    ho_sap = set((hd_nd.get("phan_tich_chinh") or {}).get("ho_mo_hinh") or [])
    ho_chay = ho_mo_hinh_tom_tat(tom)
    npv = [x for x in hd_nd.get("ngoai_pham_vi") or [] if isinstance(x, dict)]
    if npv:
        # 06/12/2026: SAP §4 khai phương pháp NGOÀI PHẠM VI bộ máy ⇒ mọi lượt chạy của bộ máy là phương pháp GẦN NHẤT,
        # không phải phương pháp SAP đã khoá (chay_sap_g6 từ chối chạy; tóm tắt có khối phân tích chính ⇒ chạy lệch)
        return False, (f"SAP §4 khai «{'», «'.join(str(x.get('ten')) for x in npv)}» — ngoài phạm vi bộ máy G6; lượt "
                       f"chạy của bộ máy (họ {sorted(ho_chay) or 'không nhận ra'}) không phải phương pháp SAP đã khoá, "
                       "không dùng làm phân tích chính")
    ktc = hd_nd.get("khoang_tin_cay") or {}
    kc = {"phuong_phap": ktc.get("hieu_so_nguy_co"), "chua_ho_tro": ktc.get("hieu_so_chua_ho_tro") or []}
    loi = []
    # 23/11/2026: rào EPV chặn hồi quy logistic ⇒ lượt chạy phải dùng ĐÚNG phương pháp biến cố hiếm SAP §5 khai (định
    # trước) — chạy đúng thì coi là chạy đúng họ SAP; thiếu/khác ⇒ CHẶN (bảng không được trống im lặng).
    mv = tom.get("multivariate") if isinstance(tom.get("multivariate"), dict) else {}
    if hd_nd.get("bien_co_hiem") and (mv.get("rao_epv") or "EPV" in str(mv.get("warning") or "")):
        import g4_quality_gate as G4Q  # noqa: PLC0415 — danh mục tên phương pháp

        pp = (hd_nd.get("bien_co_hiem") or {}).get("phuong_phap")
        b = tom.get("bien_co_hiem") if isinstance(tom.get("bien_co_hiem"), dict) else {}
        if pp and (b.get("phuong_phap") != pp or b.get("error")):
            loi.append(f"rào EPV chặn hồi quy logistic nhưng lượt chạy không có phương pháp biến cố hiếm SAP §5 khai "
                       f"(«{G4Q.BIEN_CO_HIEM[pp][0]}»): {b.get('error') or 'thiếu khối bien_co_hiem'}")
        elif pp:
            ho_chay = ho_chay | ho_sap
    if kc["chua_ho_tro"]:
        loi.append(f"SAP §4 khai KTC hiệu số nguy cơ theo {', '.join(kc['chua_ho_tro'])} — G6 CHƯA tính được phương "
                   "pháp này (hỗ trợ: Newcombe hybrid score, Wald); không tự lùi về Wald")
    loi += loi_cach_tinh_da_chay(hd_nd, tom)
    # 23/12/2026: kết quả của bộ máy cũ coi nhóm mã 0/1/2 là MỘT con số mà không cảnh báo ⇒ thiếu khai kiểu biến nhóm
    # thì chặn; không biết số mức thì chưa đối chiếu được
    khai_nhom = NM.loi_tom_tat_cu(tom, loai_bien)
    if khai_nhom and khai_nhom[0] is False:
        loi.append(khai_nhom[1])
    if not ho_sap or not ho_chay:
        if loi:
            return False, "; ".join(loi)
        thieu = "SAP §4" if not ho_sap else "tóm tắt phân tích chính"
        return None, f"không nhận ra họ mô hình ở {thieu} — chưa đối chiếu được (SAP {sorted(ho_sap)} · đã chạy " \
                     f"{sorted(ho_chay)})"
    if not ho_sap & ho_chay:
        them = (" — hồi quy logistic CÓ ĐIỀU KIỆN chạy khi đặc tả G6 khai bo_ghep (cột mã bộ ghép); không tự lùi về "
                "logistic không điều kiện" if "logistic_dk" in ho_sap else
                " — PLS-SEM chạy khi đặc tả G6 khai tham_so.pls_sem (pls_sem.py: seminr + cSEM); không thay bằng hồi "
                "quy trên điểm tổng" if "pls_sem" in ho_sap else
                " — SAP §4 không khai PLS-SEM; lượt chạy PLS-SEM là phương pháp ngoài SAP" if "pls_sem" in ho_chay
                else "")
        loi.append(f"SAP §4 khoá họ {sorted(ho_sap)} nhưng phân tích chính ĐÃ CHẠY họ {sorted(ho_chay)}{them}")
    po = tom.get("primary_outcome") if isinstance(tom.get("primary_outcome"), dict) else {}
    if kc["phuong_phap"]:
        if po.get("risk_diff") is None:
            loi.append(f"SAP §4 khai KTC {kc['phuong_phap']} cho hiệu số nguy cơ nhưng tóm tắt phân tích chính "
                       "không có hiệu số nguy cơ")
        elif po.get("risk_diff_ci_method") != kc["phuong_phap"]:
            loi.append(f"SAP §4 khai KTC hiệu số nguy cơ theo «{kc['phuong_phap']}» nhưng G6 tính theo "
                       f"«{po.get('risk_diff_ci_method') or 'không ghi phương pháp (Wald cũ)'}»")
    if loi:
        return False, "; ".join(loi)
    if khai_nhom:
        return None, khai_nhom[1]
    kc_ghi = (f"; KTC hiệu số nguy cơ «{po.get('risk_diff_ci_method')}» đúng SAP" if kc["phuong_phap"] else
              (f"; SAP không khai phương pháp KTC hiệu số — G6 ghi «{po.get('risk_diff_ci_method')}»"
               if po.get("risk_diff") is not None else ""))
    return True, f"phân tích chính đã chạy họ {sorted(ho_chay & ho_sap)} thuộc SAP §4 {sorted(ho_sap)}{kc_ghi}"


_DAU_SCRIPT_G5 = {
    "data_cleaning.py": re.compile(r"^data_cleaning\.py — Lam sach du lieu REDCap cho de tai:", re.MULTILINE),
    "data_quality_report.py": re.compile(r"^data_quality_report\.py — Bao cao chat luong du lieu cho de tai:",
                                         re.MULTILINE),
}


def _la_script_lam_sach_g5(ten: str, noi_dung: str) -> bool:
    """Script làm sạch do run_g5_auto sinh: đúng tên VÀ đúng dòng mô tả bộ sinh G5 ghi trong docstring đầu tệp."""
    mau = _DAU_SCRIPT_G5.get(Path(ten).name)
    return bool(mau and mau.search(noi_dung[:600]))


def _ho_mo_hinh_script(text: str) -> list[str]:
    """Họ mô hình theo THỨ TỰ xuất hiện đầu tiên trong script (phần tử đầu = phân tích chính). Hai họ khớp CÙNG vị trí
    (05/12/2026: `t.test(…, paired = TRUE)` khớp cả mẫu ghép cặp lẫn mẫu tuyến tính) ⇒ họ đứng trước trong `_HO_SCRIPT`
    (cụ thể hơn) đứng trước — trước đây hoà được phân xử theo bảng chữ cái."""
    vi_tri = []
    for thu_tu, (ten, bt) in enumerate(_HO_SCRIPT):
        m = bt.search(text)
        if m:
            vi_tri.append((m.start(), thu_tu, ten))
    return [ten for *_r, ten in sorted(vi_tri)]


def dau_van_tay_script(thu_muc: Path, study: str) -> str:
    """Dấu vân tay NỘI DUNG scripts/*.R|*.r|*.py (theo tên) + A7 — xác nhận G6-HUMAN-01 gắn vào đây (G6-10)."""
    import cong_song as CS  # noqa: PLC0415
    tep = sorted(p for p in (thu_muc / "scripts").glob("*") if p.suffix in (".R", ".r", ".py"))
    return CS.dau_van_tay_tep(*tep, thu_muc / f"G6_A7_ANALYSIS_SCRIPTS_{study}.md")


def evaluate_study(study: str, out_dir: Path | None = None, write: bool = True,
                   repo_root: Path | None = None) -> dict:
    """`out_dir`: thư mục đề tài — mặc định EXPORTS/study (đề tài thật). Truyền rõ
    khi gọi từ công cụ kiểm dùng --exports-root khác (vd
    tools/kiem_chi_tiet_he_nghien_cuu.py) — thiếu tham số này trước đây khiến G6
    là cổng DUY NHẤT trong 11 cổng luôn đọc exports/<study> THẬT bất kể caller
    muốn kiểm thư mục nào (Workflow đối kháng đa-agent vòng 2, 2026-09-04).
    `repo_root` (04/10/2026): gốc chứa exports/ để tra sổ cái — mặc định suy từ out_dir."""
    thu_muc = Path(out_dir) if out_dir is not None else EXPORTS / study
    root = _goc_repo(thu_muc, repo_root)
    ket: list[dict] = []
    trang_thai = "READY_FOR_STATISTICIAN_REVIEW"

    def add(ma: str, dat: bool | None, chi_tiet: str, chan: bool = False) -> None:
        ket.append({"id": ma, "pass": dat, "detail": chi_tiet, "blocking": chan})

    art_p = thu_muc / f"G6_A7_ANALYSIS_SCRIPTS_{study}.md"
    sap_p = thu_muc / f"G4_A5_SAP_FINAL_{study}.md"
    cp_p = thu_muc / "G6_checkpoint.json"

    # ── G6-AUTO-00: đủ bộ ba đầu vào ─────────────────────────────────────────
    thieu = [p.name for p in (art_p, sap_p, cp_p) if not p.exists()]
    if thieu:
        add("G6-AUTO-00", False, f"thiếu {', '.join(thieu)} — không có gì để đối chiếu", True)
        return _finish(study, thu_muc, "BLOCKED", ket, write)
    art = art_p.read_text(encoding="utf-8", errors="replace")
    # Script thân nằm ở exports/<study>/scripts/*.R|*.py — artifact md chỉ là bìa.
    # Bản đầu chỉ đọc md nên báo «không set.seed» trong khi template R có
    # `SEED <- 2026` (bắt được khi chạy trên đề tài sống 15/08 — bug #2 của gate).
    art_md = art  # riêng bìa A7 (G6-AUTO-07 đọc dòng «Phân tích chính»)
    scripts: dict[str, str] = {}
    for sf in sorted((thu_muc / "scripts").glob("*")):
        if sf.suffix in (".R", ".py", ".r"):
            noi_dung_sf = sf.read_text(encoding="utf-8", errors="replace")
            art += "\n" + noi_dung_sf
            if not _la_tep_dan_duong(sf.name, noi_dung_sf):   # F14: tệp dẫn đường không phải script phân tích
                scripts[sf.name] = noi_dung_sf
    # 24/11/2026 (hợp đồng SAP máy đọc): mọi điều SAP khai mà cổng này đối chiếu (seed §10, α §12, kết cục §2, nhóm con
    # §7, họ mô hình/KTC/biến cố hiếm §4–§5, postStratify §4) đọc từ HỢP ĐỒNG G4_SAP_CONTRACT_<mã>.json — cổng không
    # tự dò chữ SAP. Hợp đồng thiếu/cũ/lệch văn bản SAP ⇒ G6-AUTO-09 CHẶN, các tiêu chí dựa SAP «chưa đo được».
    hop_dong, loi_hop_dong = HD.doc(thu_muc, study)
    hd_nd = (hop_dong or {}).get("noi_dung") if not loi_hop_dong else None
    hd_nd = hd_nd if isinstance(hd_nd, dict) else {}
    try:
        cp = json.loads(cp_p.read_text(encoding="utf-8"))
    except ValueError as exc:
        add("G6-AUTO-00", False, f"G6_checkpoint hỏng: {exc}", True)
        return _finish(study, thu_muc, "BLOCKED", ket, write)
    if not isinstance(cp, dict):
        add("G6-AUTO-00", False, "G6_checkpoint không phải đối tượng JSON", True)
        return _finish(study, thu_muc, "BLOCKED", ket, write)
    add("G6-AUTO-00", True, "artifact + SAP + checkpoint đọc được")

    # ── G6-AUTO-01: SAP phải ĐÃ KHOÁ THẬT trước khi sinh/chạy script ─────────
    g4_ok, g4_nguon = _g4_da_khoa(study, sap_p, root)
    if g4_ok:
        add("G6-AUTO-01", True, f"G4 đã khoá — nguồn: {g4_nguon}")
    elif cp.get("g4_was_locked"):
        add("G6-AUTO-01", None, f"checkpoint TỰ KHAI g4_was_locked nhưng {g4_nguon} — tự khai không phải bằng chứng "
                                "khoá SAP; ký G4 thật bằng approve_gate.py")
        trang_thai = _DRAFT
    else:
        add("G6-AUTO-01", False,
            f"KHÔNG có bằng chứng G4 đã khoá ({g4_nguon}) — script phân tích sinh trước khi SAP khoá "
            "là mở cửa HARKing", True)

    # ── G6-AUTO-02: SEED script ↔ SAP §10 ────────────────────────────────────
    # VÁ 03/10/2026: đọc seed trên §10 ĐÃ BÓC nhãn chưa điền (câu ví dụ trong nhãn không phải seed đã
    # chốt); «seed»/«hạt giống» không phân biệt hoa/thường. Dòng seed còn ô trống theo MỌI họ ⇒ DRAFT.
    # Seed không đọc được ⇒ DRAFT (không còn đường PASS khi chưa đối chiếu seed), trừ khi SAP khai rõ
    # «không áp dụng». Lệch seed vẫn BLOCKED như cũ — ô trống chỉ được hạ một kết quả ĐẠT xuống DRAFT.
    # `draft_cu_seed` = điều kiện DRAFT của bản cũ, giữ nguyên để cổng không bao giờ yếu hơn bản cũ.
    # VÁ 04/10/2026 (G6-12): seed tới 12 chữ số, có ranh giới số — «Seed: 20260830» từng bị cắt thành 202608.
    sd = hd_nd.get("seed_sap") or {}
    seed_sap = sd.get("gia_tri")
    draft_cu_seed = bool(sd.get("muc_con_can")) and not sd.get("tho")
    seed_art = re.findall(r"set\.seed\((\d+)\)", art) + re.findall(r"SEED\s*(?:<-|=)\s*(\d+)", art)
    seed_o_trong = list(sd.get("dong_con_trong") or [])
    if loi_hop_dong:
        add("G6-AUTO-02", None, "chưa đối chiếu được seed — hợp đồng SAP máy đọc không dùng được (xem G6-AUTO-09)")
        trang_thai = _DRAFT
    elif not seed_sap:
        if seed_o_trong or sd.get("muc_con_can"):
            add("G6-AUTO-02", None, "SAP §10 seed còn ô chưa điền "
                f"({'; '.join(seed_o_trong[:2]) or '[CẦN …]'}) — chưa đối chiếu được; câu ví dụ trong nhãn "
                "KHÔNG phải seed đã chốt")
            trang_thai = _DRAFT
        elif sd.get("khong_ap_dung"):
            if _la_dinh_tinh(thu_muc, hd_nd) and not _BUOC_NGAU_NHIEN.search(art):
                # 18/11/2026 (đo 24 đề tài giả lập): đề tài ĐỊNH TÍNH (thiết kế đã chốt ở G1/G2) và script không có
                # bước ngẫu nhiên nào ⇒ «không áp dụng» là sự thật đo được, không phải suy đoán — trước đây mục này
                # treo «cần xem» vĩnh viễn vì không có chỗ ghi xác nhận của thống kê viên.
                add("G6-AUTO-02", True, "SAP §10 khai seed KHÔNG ÁP DỤNG — đề tài định tính (thiết kế đã chốt) và "
                                        "script không có bước ngẫu nhiên nào cần tái lập")
            else:
                add("G6-AUTO-02", None, "SAP §10 khai seed KHÔNG ÁP DỤNG — thống kê viên xác nhận script "
                                        "không có bước ngẫu nhiên cần tái lập (không suy đoán hộ)")
        else:
            add("G6-AUTO-02", None, "SAP §10 không có seed máy-đọc-được (`set.seed(N)` hoặc «seed: N») — "
                                    "chưa đối chiếu được nên KHÔNG được PASS; ghi seed vào SAP §10 hoặc khai "
                                    "«không áp dụng»")
            trang_thai = _DRAFT
    else:
        so = seed_sap
        if seed_art and all(s == so for s in seed_art):
            if seed_o_trong or draft_cu_seed:
                add("G6-AUTO-02", None, f"seed {so} khớp script nhưng SAP §10 còn ô chưa điền "
                                        f"({'; '.join(seed_o_trong[:2]) or '[CẦN …]'}) — seed chưa chốt")
                trang_thai = _DRAFT
            else:
                add("G6-AUTO-02", True, f"seed {so} khớp SAP ở {len(seed_art)} chỗ trong script")
        elif not seed_art:
            add("G6-AUTO-02", False, f"SAP ấn định seed {so} nhưng script KHÔNG set.seed", True)
        else:
            add("G6-AUTO-02", False,
                f"seed LỆCH: SAP={so}, script={sorted(set(seed_art))} — kết quả sẽ không tái lập "
                "đúng SAP", True)

    # ── G6-AUTO-03: ALPHA script ↔ SAP §12 ───────────────────────────────────
    # VÁ 03/10/2026: §12 cắt ĐÚNG (dừng ở «## »/«---» — không còn đọc alpha của hộp chứng nhận khoá);
    # đọc trên bản đã bóc nhãn; nhận cả «α». Dòng alpha còn ô trống theo MỌI họ ⇒ DRAFT; alpha không đọc
    # được ⇒ DRAFT. Giữ làm lưới hai điều kiện của bản cũ (đọc tới hết tệp): (a) alpha đọc được ở chỗ
    # khác §12 mà script khác ⇒ vẫn BLOCKED; (b) «[can» + không đọc được alpha ⇒ vẫn DRAFT.
    # VÁ 04/10/2026 (G6-05): regex cũ `\D{0,15}` không vượt « (two-sided):** » (16 ký tự) ⇒ KHÔNG đọc được alpha của
    # MỌI SAP do G4 sinh; nay cho tới 40 ký tự KHÔNG phải số trên CÙNG dòng.
    al = hd_nd.get("alpha_sap") or {}
    a_sap = al.get("chu_so")  # chữ số sau «0.» của α đã chốt ở dòng alpha §12 (phạm vi hẹp, đã bóc nhãn chưa điền)
    a_art = set(re.findall(r"alpha\s*(?:=|:|<-)\s*0[\.,](\d+)", _bo_dau(art)))
    alpha_o_trong = list(al.get("dong_con_trong") or [])
    a_cu = al.get("chu_so_rong")  # lưới không-yếu-hơn: phạm vi CŨ của §12
    draft_cu_alpha = bool(al.get("can_rong")) and not a_cu
    if loi_hop_dong:
        add("G6-AUTO-03", None, "chưa đối chiếu được alpha — hợp đồng SAP máy đọc không dùng được (xem G6-AUTO-09)")
        trang_thai = _DRAFT
    elif a_sap and a_art and a_sap not in a_art:
        add("G6-AUTO-03", False,
            f"alpha LỆCH: SAP=0.{a_sap}, script=0.{'/0.'.join(sorted(a_art))}", True)
    elif not a_sap and a_cu and a_art and a_cu not in a_art:
        add("G6-AUTO-03", False,
            f"alpha LỆCH: SAP=0.{a_cu} (đọc ngoài dòng alpha §12 — §12 còn trống), "
            f"script=0.{'/0.'.join(sorted(a_art))}", True)
    elif not a_sap and not alpha_o_trong and al.get("khong_ap_dung"):
        # VÁ 04/10/2026: §12 (phạm vi hẹp) KHAI RÕ alpha không áp dụng (SAP định tính) là câu trả lời dứt khoát — lưới
        # cũ đọc tới hết tệp từng giữ DRAFT vì ô [CẦN] hợp lệ của nhật ký sửa đổi SAP (PHẦN 4), ngoài §12.
        _alpha_khong_ap_dung(add, thu_muc, hd_nd, art)
    elif not a_sap or draft_cu_alpha:
        if alpha_o_trong or draft_cu_alpha or al.get("can_hep"):
            add("G6-AUTO-03", None, "SAP §12 alpha còn placeholder "
                f"({'; '.join(alpha_o_trong[:2]) or '[CẦN …]'}) — chưa đối chiếu được")
            trang_thai = _DRAFT
        elif al.get("khong_ap_dung"):
            _alpha_khong_ap_dung(add, thu_muc, hd_nd, art)
        else:
            add("G6-AUTO-03", None, "không đọc được alpha từ SAP §12 — chưa đối chiếu được nên KHÔNG được PASS. "
                                    "SAP ĐÃ KÝ thì KHÔNG sửa tay (lệch dấu chữ ký G4): sửa đổi SAP có dòng «SAP "
                                    "AMENDMENT» rồi ký lại G4 qua approve_gate.py; SAP chưa ký thì sinh lại bằng "
                                    "run_g4_auto.py")
            trang_thai = _DRAFT
    elif alpha_o_trong:
        add("G6-AUTO-03", None, f"alpha 0.{a_sap} đọc được nhưng dòng alpha SAP §12 còn ô chưa "
                                f"điền ({'; '.join(alpha_o_trong[:2])})")
        trang_thai = _DRAFT
    else:
        add("G6-AUTO-03", True, f"alpha 0.{a_sap} nhất quán"
            + ("" if a_art else " (script không hardcode alpha — dùng mặc định, chấp nhận)"))

    # ── G6-AUTO-04: KẾT CỤC SAP §2 phải có mặt trong script (chống bỏ kết cục) ──
    # VÁ 04/10/2026 (G6-08): kết cục CHÍNH được rút riêng (backtick / ngoặc đơn sau «biến» / snake·CamelCase) và phải
    # TRÙNG biến kết cục script phân tích (G6_checkpoint.variables_detected.outcome); không rút được ⇒ DRAFT (bản cũ
    # cho PASS khi SAP ghi tên biến chính ngoài backtick — đúng như SAP C1a).
    kc_sap = hd_nd.get("ket_cuc_sap") or {}
    art_bd = _bo_dau(art)
    ten_kc = set(kc_sap.get("ten_trong_muc_2") or [])
    kc_chinh = kc_sap.get("bien_chinh")
    bien_kc = str((cp.get("variables_detected") or {}).get("outcome") or "").strip().lower()
    vang = sorted(t for t in ten_kc | ({kc_chinh} if kc_chinh else set()) if _bo_dau(t) not in art_bd)
    vang = [t for t in vang if t == kc_chinh or not _la_gia_tri_tung_lan_do(thu_muc, t, art_bd)]
    if loi_hop_dong:
        add("G6-AUTO-04", None, "chưa đối chiếu được kết cục SAP §2 — hợp đồng SAP máy đọc không dùng được")
        trang_thai = _DRAFT
    elif vang:
        add("G6-AUTO-04", False,
            f"kết cục trong SAP VẮNG MẶT trong script: {vang[:4]} — mầm selective reporting", True)
    elif kc_chinh and bien_kc and _bo_dau(bien_kc) != _bo_dau(kc_chinh):
        add("G6-AUTO-04", False,
            f"kết cục CHÍNH của SAP §2 là `{kc_chinh}` nhưng script phân tích `{bien_kc}` — lệch kết cục chính", True)
    elif not kc_chinh and _la_dinh_tinh(thu_muc, hd_nd):
        # 06/10/2026: nghiên cứu ĐỊNH TÍNH không có BIẾN kết cục — «kết cục chính» SAP §2 là hiện tượng/câu hỏi nghiên
        # cứu, phân tích là mã hoá chủ đề. Đòi tên biến trong backtick là ép người làm bịa một biến.
        add("G6-AUTO-04", True, "định tính — «kết cục chính» SAP §2 là hiện tượng/câu hỏi nghiên cứu (không có biến "
                                "kết cục để đối chiếu với script); phân tích là mã hoá chủ đề")
    elif not kc_chinh:
        add("G6-AUTO-04", None, "SAP §2 không rút được kết cục CHÍNH máy-đọc-được (ghi tên biến trong backtick ở dòng "
                                "«Kết cục chính») — thống kê viên đối chiếu tay; chưa được PASS")
        trang_thai = _DRAFT
    else:
        add("G6-AUTO-04", True, f"kết cục chính `{kc_chinh}` khớp script; {len(ten_kc)} kết cục SAP §2 đều có mặt")

    # ── G6-AUTO-05: SUBGROUP script ⊆ SAP §7 (chống HARKing) ────────────────
    # VÁ 04/10/2026 (G6-03): soi TOÀN BỘ script (bản cũ loại sensitivity_* — nơi khuôn cứng sex/dm/htn/tuổi≥70), nhận
    # vòng lặp `for sg in [...]` và ngưỡng tuổi cứng; nhãn post-hoc chỉ miễn trừ CÙNG khối (bỏ cờ toàn cục).
    sap7 = HD.chu_muc_bo_dau(hop_dong if not loi_hop_dong else None, 7)
    nhom_con = [(ten, nhan, tep) for tep, nd in scripts.items() for ten, nhan in _nhom_con_trong_script(nd)]
    ngoai = sorted({(ten, tep) for ten, nhan, tep in nhom_con
                    if ten not in sap7 and not (ten == "age" and "tuoi" in sap7) and not nhan})
    co_nhan = sorted({ten for ten, nhan, _ in nhom_con if nhan and ten not in sap7})
    # 23/12/2026: SAP §7 hứa so sánh ước lượng giữa các phân nhóm ⇒ chỉ mục phải có phép so sánh, đúng số tính lại
    pn_dat, pn_chu = (True, "") if loi_hop_dong else _so_sanh_phan_nhom(thu_muc, hop_dong)
    pn_chu = f"; {pn_chu}" if pn_chu else ""
    if loi_hop_dong:
        add("G6-AUTO-05", None, "chưa đối chiếu được nhóm con SAP §7 — hợp đồng SAP máy đọc không dùng được")
        trang_thai = _DRAFT
    elif ngoai:
        add("G6-AUTO-05", False,
            f"script phân tích nhóm con NGOÀI SAP §7 mà không dán nhãn post-hoc cùng khối: "
            f"{[f'{t} ({f})' for t, f in ngoai][:4]} — HARKing", True)
    elif not pn_dat:
        add("G6-AUTO-05", False, pn_chu[2:], True)
        trang_thai = _DRAFT
    elif co_nhan:
        add("G6-AUTO-05", True, f"{len(co_nhan)} nhóm con ngoài SAP nhưng ĐÃ dán nhãn post-hoc cùng khối "
                                f"— hợp lệ, phải giữ nhãn tới tận bản thảo{pn_chu}")
    else:
        add("G6-AUTO-05", True,
            (f"nhóm con trong script ({len({t for t, _, _ in nhom_con})}) đều thuộc SAP §7" if nhom_con
             else "script không có phân tích nhóm con — khớp khi SAP §7 trống") + pn_chu)

    # ── G6-AUTO-06: kỷ luật DATA LOCK khi ĐÃ có kết quả chạy thật ───────────
    # VÁ 04/10/2026 (G6-06): mốc khoá lấy từ DATA_LOCK_manifest (LOCKED_FOR_ANALYSIS + locked_at) và chữ ký G5 thật —
    # bản cũ coi SỰ TỒN TẠI của G5_checkpoint (kể cả bản nháp PENDING) là mốc khoá, so mtime nghiêm ngặt (mtime bằng
    # nhau sau clone/giải nén ⇒ «SAU khoá») và không thấy tệp kết quả của chính script G6.
    kq = sorted({p for tm in _THU_MUC_KET_QUA for mau in (*_MAU_KET_QUA_THAT_SU, *_MAU_KET_QUA_G6)
                 for p in (thu_muc / tm).glob(mau) if p.is_file()}
                | {p for p in (thu_muc / "06_phan_tich_R" / "output").glob("*") if p.is_file()})
    if not kq:
        add("G6-AUTO-06", True, "chưa có file kết quả chạy thật — chưa áp kiểm thứ tự khoá "
                                "(script viết TRƯỚC khoá dữ liệu là đúng tiền đăng ký)")
    else:
        g5_ok, manifest = _g5_da_khoa(study, thu_muc, root)
        try:
            moc_khoa = datetime.fromisoformat(str(manifest.get("locked_at") or "")).timestamp()
        except ValueError:
            moc_khoa = None
        if not g5_ok:
            add("G6-AUTO-06", False,
                f"ĐÃ có kết quả ({kq[0].name}) mà dữ liệu CHƯA khoá + ký G5 thật (DATA_LOCK_manifest "
                "LOCKED_FOR_ANALYSIS "
                "và chữ ký G5) — chạy phân tích trước khoá dữ liệu", True)
        elif moc_khoa is None:
            add("G6-AUTO-06", None, "manifest khoá không có locked_at đọc được — không so được thứ tự; chưa được PASS")
            trang_thai = _DRAFT
        else:
            try:
                import pipeline_freshness as PF  # noqa: PLC0415
                mtime_ngo = PF.mtime_khong_tin_duoc(thu_muc)
            except Exception:  # noqa: BLE001
                mtime_ngo = None
            # 08/12/2026 (G6 phương án b — AUTO-06 v2): tệp MANG mốc sinh trong nội dung (tóm tắt JSON `generated`)
            # so mốc đó — bản clone/giải nén/OneDrive đổi mtime chứ không đổi nội dung; chỉ tệp không có mốc nội tại
            # (bảng .txt, .xlsx, hình, đầu ra R) mới dùng mtime. Không suy mốc của tệp này từ tệp khác: một tệp cũ
            # trước khoá mà lượt sau không ghi đè sẽ bị che nếu mượn mốc của tóm tắt cùng tiền tố.
            noi_tai = {k: t for k in kq if (t := _moc_sinh_trong_tep(k)) is not None}
            truoc = [k.name for k in kq if (noi_tai[k] if k in noi_tai else k.stat().st_mtime) < moc_khoa]
            theo_mtime = [k for k in kq if k not in noi_tai]
            nguon = f"{len(noi_tai)} theo mốc sinh ghi trong tệp, {len(theo_mtime)} theo mtime"
            if truoc:
                add("G6-AUTO-06", False,
                    f"kết quả có TRƯỚC thời điểm khoá dữ liệu: {truoc[:3]} — vi phạm DATA LOCK ({nguon})", True)
            elif mtime_ngo and theo_mtime:
                add("G6-AUTO-06", None, f"mtime không tin được ({mtime_ngo}) — {len(theo_mtime)} tệp không có mốc sinh "
                                        f"trong nội dung ({theo_mtime[0].name}…): không kết luận được thứ tự khoá")
                trang_thai = _DRAFT
            else:
                add("G6-AUTO-06", True, f"{len(kq)} file kết quả đều SAU khoá dữ liệu (G5 đã ký) — {nguon}")

    # ── G6-AUTO-07: tham số script còn trống theo DANH SÁCH RIÊNG của khuôn sinh (VÁ 03/10/2026) ──
    # Lượt đo 03/10: script cắt ngang thứ bậc còn «[CẦN TÊN BIẾN CỤM …]», covariate dự phòng «age + sex +
    # bmi», tên biến dự phòng 'exposure'/'primary_outcome' mà cổng vẫn PASS — chỉ seed/alpha/kết cục/nhóm
    # con được đối chiếu. Không chặn (script là khung chờ dữ liệu), nhưng không được PASS khi còn.
    them_ts = _THAM_SO_KHUON_G6 + ((_THAM_SO_THOI_GIAN,) if _PHAN_TICH_COX.search(art_md) else ())
    tham_so_trong = PC.dong_con_trong(art, ho=(), them=them_ts)
    if tham_so_trong:
        add("G6-AUTO-07", None,
            f"script/A7 còn {len(tham_so_trong)} dòng tham số chưa điền (tên biến cụm/ngưỡng/số mức, "
            f"covariate hoặc tên biến dự phòng): {' | '.join(d[:110] for d in tham_so_trong[:3])} — bổ sung "
            "biến vào G5 dictionary rồi chạy lại run_g6_auto.py, hoặc sửa tay script và dòng log A7")
        trang_thai = _DRAFT
    else:
        add("G6-AUTO-07", True, "không còn tham số khuôn sinh chưa điền trong script/A7 (danh sách riêng: "
                                "tên biến cụm/ngưỡng/số mức, covariate & tên biến dự phòng)")

    # ── G6-AUTO-08: mọi script ĐỌC DỮ LIỆU phải đi qua chốt khoá (VÁ 04/10/2026, G6-02) ──
    # Đường R từng không có chốt nào (đọc data/raw chung, làm sạch lại, chạy khi G4/G5 chưa ký). Script R đọc dữ liệu
    # (kể cả dòng mẫu còn chú thích) phải NẠP 00_setup.R và 00_setup.R phải GỌI tools/kiem_khoa_phan_tich.py rồi
    # stop() khi bị chặn; script Python đọc dữ liệu phải GỌI _check_sap_db_locked( và _require_locked_dataset(. Khớp
    # DÒNG THI HÀNH — chú thích cùng chuỗi không tính.
    doc_r = [t for t, nd in scripts.items() if t.lower().endswith(".r") and t != "00_setup.R"
             and re.search(r"readRDS\(|read_csv\(|read\.csv\(|LOCKED_DATA", nd)]
    # F12 (16/10/2026, diễn tập C1a): hai script LÀM SẠCH do run_g5_auto sinh (chạy TRƯỚC khoá dữ liệu, trên bản sạch
    # đang làm) không phải script phân tích — bản cũ đòi chúng gọi chốt «dữ liệu đã khoá» nên G6-AUTO-08 chặn sai mọi
    # đề tài. Chỉ miễn khi ĐÚNG tên VÀ đúng dòng đầu do bộ sinh G5 ghi (đổi tên một script phân tích không lọt được).
    doc_py = [t for t, nd in scripts.items() if t.endswith(".py") and re.search(r"read_csv\(|--data", nd)
              and not _la_script_lam_sach_g5(t, nd)]
    thieu_chot = []
    if doc_r:
        setup = scripts.get("00_setup.R", "")
        if not (_co_dong_thi_hanh(setup, r"kiem_khoa_phan_tich\.py") and _co_dong_thi_hanh(setup, r"\bstop\(")):
            thieu_chot.append("00_setup.R không gọi tools/kiem_khoa_phan_tich.py + stop()")
        thieu_chot += [f"{t} không nạp 00_setup.R" for t in doc_r
                       if not _co_dong_thi_hanh(scripts[t], r"source\([^)]*00_setup\.R")]
    thieu_chot += [f"{t} không gọi _check_sap_db_locked/_require_locked_dataset" for t in doc_py
                   if not (_co_dong_thi_hanh(scripts[t], r"_check_sap_db_locked\(")
                           and _co_dong_thi_hanh(scripts[t], r"_require_locked_dataset\("))]
    if thieu_chot:
        add("G6-AUTO-08", False, "script đọc dữ liệu KHÔNG qua chốt khoá: " + "; ".join(thieu_chot[:4])
            + " — phân tích chạy được trên dữ liệu chưa khoá/không phải bản khoá", True)
    else:
        add("G6-AUTO-08", True, f"{len(doc_r) + len(doc_py)} script đọc dữ liệu đều qua chốt khoá (G2/G4/G5 + "
                                "checksum dataset khoá)" if doc_r or doc_py else "không script nào đọc dữ liệu")

    # ── G6-AUTO-09: họ mô hình của phân tích chính ↔ SAP §4 (VÁ 04/10/2026, G6-04) ──
    # RCT/cohort kết cục nhị phân (RR/OR/ARR%) từng bị sinh âm thầm thành Cox + KM; cổng không đối chiếu phương pháp.
    # 23/11/2026 (hợp đồng SAP máy đọc, bác sĩ duyệt): họ mô hình, KTC hiệu số nguy cơ và biến cố hiếm đọc từ HỢP ĐỒNG
    # G4_SAP_CONTRACT_<mã>.json (cùng nguồn với chay_sap_g6 `kiem` và G7) — hợp đồng thiếu/cũ/lệch văn bản SAP ⇒ CHẶN.
    ho_sap = set((hd_nd.get("phan_tich_chinh") or {}).get("ho_mo_hinh") or [])
    nguon_mo_hinh = (scripts.get("03_analysis.R")
                     or "\n".join(nd for t, nd in scripts.items() if t.lower().endswith(".r")))
    # F15 (16/10/2026, diễn tập C1a): chỉ DÒNG THI HÀNH mới chứng minh script chạy mô hình chính — bộ sinh để công thức
    # mô hình ở dạng chú thích (thống kê viên hoàn thiện); bản cũ đọc cả chú thích nên G6 xác nhận «khớp SAP» khi script
    # chưa chạy mô hình nào (luật §0.8). Mô hình chỉ có trong chú thích ⇒ chưa PASS, chỉ rõ việc phải làm.
    ho_script = _ho_mo_hinh_script("\n".join(_dong_thi_hanh(nguon_mo_hinh)))
    ho_chu_thich = _ho_mo_hinh_script(nguon_mo_hinh) if not ho_script else []
    npv = [x for x in hd_nd.get("ngoai_pham_vi") or [] if isinstance(x, dict)]
    npv_thieu = phuong_phap_npv_thieu_trong_script(npv, "\n".join(_dong_thi_hanh(nguon_mo_hinh)))
    if loi_hop_dong:
        add("G6-AUTO-09", False, "hợp đồng SAP máy đọc không dùng được — " + " | ".join(loi_hop_dong[:3])
            + " — chưa đối chiếu được phương pháp phân tích chính với SAP", True)
    elif npv_thieu:
        # 06/12/2026: phương pháp NGOÀI PHẠM VI bộ máy (`hop_dong_sap.NGOAI_PHAM_VI`) mà script không có lời gọi đúng
        # phương pháp ⇒ script chạy phương pháp gần nhất/khác — sai so với SAP đã khoá
        add("G6-AUTO-09", False,
            f"SAP §4 khai «{'», «'.join(npv_thieu)}» — NGOÀI PHẠM VI bộ máy G6; script không có lời gọi đúng "
            f"phương pháp này (mô hình chính của script: «{ho_script[0] if ho_script else 'không nhận ra'}») — phương "
            "pháp gần nhất không thay được phương pháp SAP đã khoá", True)
    elif npv:
        add("G6-AUTO-09", None,
            f"script có lời gọi «{'», «'.join(str(x.get('ten')) for x in npv)}» (NGOÀI PHẠM VI bộ máy G6) — máy không "
            "chạy/đối chiếu được lượt chạy: cần lượt chạy thật của thống kê viên + kiểm chéo độc lập trên phần mềm thứ "
            "hai; chưa được PASS bằng máy")
        trang_thai = _DRAFT
    elif not ho_sap:
        add("G6-AUTO-09", None, "SAP §4 không rút được họ mô hình (Cox/logistic/Poisson/thứ bậc/tuyến tính/meta/ROC/"
                                "định tính) — thống kê viên đối chiếu tay; chưa được PASS")
        trang_thai = _DRAFT
    elif not ho_script and ho_chu_thich:
        add("G6-AUTO-09", None, f"mô hình chính «{ho_chu_thich[0]}» CHỈ có trong dòng chú thích — thống kê viên bật "
                                "(bỏ dấu #) dòng nạp dữ liệu khoá + mô hình chính theo SAP §4 rồi mới xác nhận G6")
        trang_thai = _DRAFT
    elif not ho_script:
        add("G6-AUTO-09", None, "không nhận ra mô hình phân tích chính trong script — chưa đối chiếu được với SAP §4")
        trang_thai = _DRAFT
    elif ho_script[0] not in ho_sap:
        add("G6-AUTO-09", False,
            f"phân tích chính của script là «{ho_script[0]}» nhưng SAP §4 khoá {sorted(ho_sap)} — sai phương pháp so "
            "với SAP đã khoá", True)
    else:
        add("G6-AUTO-09", True, f"mô hình chính «{ho_script[0]}» thuộc phương pháp SAP §4 {sorted(ho_sap)}")
    # 23/11/2026 (G7 phát hiện hai lệch G6↔SAP): CÙNG tiêu chí còn đối chiếu SAP §4 với lượt chạy THẬT của phân tích
    # chính (G6_analysis_summary.json — chay_sap_g6 → run_stats_analysis), không chỉ với script. Lệch ⇒ CHẶN; tóm tắt có
    # mà hỏng/không nhận ra họ ⇒ không được PASS (DRAFT); chưa có tóm tắt ⇒ giữ kết quả theo script, ghi rõ chưa đo lượt
    # chạy. Gộp vào G6-AUTO-09 (không mở mã mới) để phân công trách nhiệm cổng giữ nguyên một chủ.
    if not loi_hop_dong:
        trang_thai = _doi_chieu_luot_chay_vao_auto09(ket, thu_muc, hd_nd, trang_thai)

    # ── G6-AUTO-10: ghi phiên bản môi trường để tái lập (VÁ 04/10/2026, G6-11) ──
    r_tep = [t for t in scripts if t.lower().endswith(".r")]
    # F14 (16/10/2026): tệp dẫn đường đã loại khi nạp; script LÀM SẠCH của G5 chạy trước khoá, không sinh kết quả phân
    # tích để tái lập ⇒ không tính (trước đây CLI Cox có sys.version che việc này).
    py_tep = [t for t in scripts if t.endswith(".py") and not _la_script_lam_sach_g5(t, scripts[t])]
    co_r = any(_co_dong_thi_hanh(scripts[t], r"sessionInfo\(|session_info\(") for t in r_tep)
    co_py = any(_co_dong_thi_hanh(scripts[t], r"ghi_moi_truong\(|sys\.version") for t in py_tep)
    if (r_tep and not co_r) or (py_tep and not co_py):
        add("G6-AUTO-10", None, "script không ghi phiên bản môi trường (R: sessionInfo(); Python: sys.version + "
                                "phiên bản gói) — kết quả không tái lập được; chưa được PASS")
        trang_thai = _DRAFT
    else:
        add("G6-AUTO-10", True, "script ghi phiên bản môi trường khi chạy" if scripts else "không có script")

    # ── G6-AUTO-11: SAP §4 GỌI postStratify( ⇒ script phải CHẠY svydesign( + postStratify( (THÊM 14/11/2026) ──
    # PR #220 cho run_g6_auto sinh 04_trong_so_va_gioi_han.R + 04a_ham_trong_so.R khi SAP §4 gọi postStratify(; bác sĩ
    # duyệt ép bằng cổng: SAP khoá phân tích CHÍNH là bản có trọng số khi kích hoạt mà script không chạy trọng số là
    # lệch SAP (sinh trước PR #220, xoá/tắt bằng #, hoặc không ai nạp/gọi). Điều kiện SAP dùng CHUNG hàm của bộ sinh.
    # «Chạy» = script R nạp 00_setup.R (chuỗi khoá như G6-AUTO-08) tới được dòng THI HÀNH svydesign( + postStratify(
    # trực tiếp hoặc qua tệp nó source( và hàm nó thực sự gọi — chú thích, hàm chết, tệp không ai nạp không tính.
    if loi_hop_dong:
        add("G6-AUTO-11", None, "chưa biết SAP §4 có gọi postStratify( — hợp đồng SAP máy đọc không dùng được")
    elif not (hd_nd.get("khai_bao") or {}).get("post_stratify"):
        add("G6-AUTO-11", True, "SAP §4 không gọi postStratify( — không đòi trọng số hậu phân tầng (không áp dụng)")
    else:
        # Chú thích CUỐI DÒNG cũng bị cắt (SỬA 14/11/2026, người duyệt PR #228) — chỉ trong check này.
        r_sach = {t: _bo_chu_thich_tep_r(nd) for t, nd in scripts.items() if t.lower().endswith(".r")}
        r_chay = [t for t, nd in r_sach.items() if t != "00_setup.R"
                  and _co_dong_thi_hanh(nd, r"source\([^)]*00_setup\.R")]
        dat = []
        for t in r_chay:
            chuoi = _chuoi_nap_r(t, scripts)
            chay = "\n".join(_dong_chay_that_r(chuoi, scripts))
            if re.search(_RE_SVYDESIGN, chay) and re.search(_RE_POSTSTRATIFY, chay):
                dat.append((t, chuoi))
        co_dong = sorted(t for t, nd in r_sach.items()
                         if _co_dong_thi_hanh(nd, _RE_SVYDESIGN) or _co_dong_thi_hanh(nd, _RE_POSTSTRATIFY))
        if dat:
            t, chuoi = dat[0]
            add("G6-AUTO-11", True, f"SAP §4 gọi postStratify( và `{t}` (nạp 00_setup.R) chạy svydesign( + "
                                    f"postStratify( qua {' → '.join(chuoi)}")
        else:
            ly_do = (f"có dòng svydesign/postStratify ở {co_dong[:3]} nhưng không script R nào nạp 00_setup.R vừa nạp "
                     "tệp đó vừa gọi tới hàm chứa CẢ HAI dòng" if co_dong else
                     "không script R nào có dòng THI HÀNH svydesign( + postStratify( (chú thích không tính)")
            add("G6-AUTO-11", False,
                f"SAP §4 GỌI postStratify( (phân tích CHÍNH Mục tiêu 1 là bản có trọng số khi kích hoạt) nhưng {ly_do} "
                f"— chạy lại run_g6_auto.py để sinh scripts/{TSS.TEP_CHAY} + {TSS.TEP_HAM} (hoặc bỏ dấu # / nạp lại "
                "tệp, gọi lại hàm đã tắt); không sửa SAP đã khoá để né", True)

    # ── G6-HUMAN-01: thống kê viên xác nhận (study_meta.gate_params.G6) ─────
    # VÁ 04/10/2026 (G6-10): xác nhận GẮN DẤU nội dung scripts + A7 (dau_van_tay_chot) — sinh lại/sửa script sau khi
    # xác nhận thì xác nhận hết hiệu lực; reviewed_at phải là ISO thật, không tương lai, không trước ngày sinh G6.
    meta_p = thu_muc / "study_meta.json"
    g6p = {}
    if meta_p.exists():
        try:
            g6p = (json.loads(meta_p.read_text(encoding="utf-8"))
                   .get("gate_params", {}).get("G6", {}) or {})
        except ValueError:
            pass
    dau = dau_van_tay_script(thu_muc, study)
    ly_do_nguoi = []
    if not g6p.get("scripts_match_sap_confirmed"):
        ly_do_nguoi.append("scripts_match_sap_confirmed chưa bật")
    if g6p.get("reviewed_by_role") not in ("STATISTICIAN", "PI"):
        ly_do_nguoi.append("reviewed_by_role phải là STATISTICIAN|PI")
    import cong_song as CS  # noqa: PLC0415
    if not CS.iso_khong_tuong_lai(g6p.get("reviewed_at")):
        ly_do_nguoi.append("reviewed_at không phải ISO-8601 hoặc ở tương lai")
    elif str(g6p.get("reviewed_at"))[:10] < str(cp.get("run_date") or "")[:10]:
        ly_do_nguoi.append("reviewed_at sớm hơn ngày sinh script (run_date) — xác nhận bản cũ")
    if g6p.get("dau_van_tay_chot") != dau:
        ly_do_nguoi.append(f"dau_van_tay_chot không khớp nội dung script hiện tại ({dau})")
    nguoi_ok = bool(g6p) and not ly_do_nguoi
    add("G6-HUMAN-01", bool(nguoi_ok) if g6p else None,
        ("thống kê viên/PI đã xác nhận script khớp SAP "
         f"({g6p.get('reviewed_by_role')} @ {g6p.get('reviewed_at')}, dấu {dau})") if nguoi_ok else
        ("xác nhận chưa hợp lệ: " + "; ".join(ly_do_nguoi) if g6p else
         "chờ xác nhận người: study_meta.json → gate_params.G6 {scripts_match_sap_confirmed, reviewed_by_role: "
         f"STATISTICIAN|PI, reviewed_at, dau_van_tay_chot: \"{dau}\"}}"))

    # ── G6-AUTO-12: diễn giải không nói quá (NTC-G6-5, bác sĩ duyệt nguyên văn 30/11/2026) ──
    # Chấm bản diễn giải G6_DIEN_GIAI_<mã>.md bằng ĐÚNG tools/dien_giai_ket_qua.kiem mà agent dien-giai-ket-qua dùng:
    # ước lượng + KTC 95% truy nguyên tệp kết quả, tách ý nghĩa thống kê/lâm sàng, không ngôn ngữ nhân quả với thiết kế
    # quan sát, không «gần có ý nghĩa». Chưa có bản ⇒ ◌ «chưa đo được» (không bao giờ ✅). Lỗi VĂN PHONG (nói quá) là
    # lỗi liêm chính ⇒ chặn; lỗi số liệu/bảng ⇒ chưa đạt, cổng ở bản nháp.
    # 05/12/2026 (Đ6, phương án (b) bác sĩ duyệt — mở rộng phép kiểm, NTC-G6-5 đã ánh xạ): + ý nghĩa lâm sàng — MCID
    # trùng ngưỡng khoá ở G3 (giá trị + PMID/DOI), nhãn KTC so với MCID, kết cục nhị phân chính có hiệu số nguy cơ + KTC
    # và NNT trùng số engine ghi (dien_giai_ket_qua.kiem_y_nghia_lam_sang).
    trang_thai = _cham_dien_giai(study, thu_muc, add, trang_thai)

    # ── G6-AUTO-13 + G6-AUTO-14 (NTC-G6-1; bác sĩ duyệt phương án (b) nguyên văn 05/12/2026) ──
    # 13: SAP đã chạy TRỌN theo đặc tả đã duyệt (chỉ mục chay_sap_g6) — thiếu/lỗi/chờ làm tay ⇒ chưa đạt (bản nháp).
    # 14: mọi kết quả xuất phát từ ĐÚNG bộ dữ liệu đã khoá — sha256 đo lúc chạy ↔ manifest ↔ tệp khoá hiện tại; lệch hay
    #     thiếu ⇒ CHẶN (kết quả không truy nguyên được về dữ liệu đã xác thực là lỗi liêm chính, không phải việc dở).
    trang_thai = _cham_chay_tron_sap(thu_muc, add, trang_thai, co_ket_qua=bool(kq))
    trang_thai = _cham_nguon_goc_du_lieu(thu_muc, add, trang_thai)
    # ── G6-AUTO-16 (NTC-G6-3; cùng lời duyệt 05/12/2026): đa so sánh khớp SAP §8 — p hiệu chỉnh tính lại khớp chỉ mục,
    #     phân tích phụ/nhóm nhỏ có p ngoài họ dán nhãn thăm dò. Sai/thiếu ⇒ CHẶN; §8 chưa đọc được ⇒ ◌ bản nháp.
    trang_thai = _cham_da_so_sanh(thu_muc, add, trang_thai, hop_dong if not loi_hop_dong else None)
    # ── G6-AUTO-15 (NTC-G6-6 MỚI; cùng lời duyệt 05/12/2026): giả định của mô hình chính được kiểm và xử lý theo SAP §5
    #     — chẩn đoán THẬT trong tóm tắt lượt chính, phán lại bằng ĐÚNG gia_dinh_mo_hinh.khoi, so với khối chỉ mục.
    trang_thai = _cham_gia_dinh(thu_muc, add, trang_thai, hop_dong if not loi_hop_dong else None)
    # ── G6-AUTO-17 (NTC-G6-4; cùng lời duyệt 05/12/2026 — Đ5a): tái chạy tất định trên bản sao tạm — các ước lượng
    #     trùng tóm tắt đã lưu trong dung sai làm tròn. Lệch khi cùng mã nguồn ⇒ CHẶN; biên nhận thiếu/cũ ⇒ ◌ bản nháp.
    trang_thai = _cham_tai_chay(thu_muc, add, trang_thai)
    # ── G6-AUTO-18 (15/12/2026 — ROB-ME 2023, PMID 37984978): tổng quan có gộp cặp đôi khai phán xét nguy cơ sai lệch
    #     do thiếu bằng chứng cho từng phép gộp (hai vế kết quả đã biết vắng / chưa biết vắng + mức + lý do).
    trang_thai = _cham_rob_me(thu_muc, add, trang_thai)

    if any(k["blocking"] and k["pass"] is False for k in ket):
        trang_thai = "BLOCKED"
    elif trang_thai != _DRAFT and nguoi_ok:
        trang_thai = "PASS_G6_SCRIPTS_CONFIRMED"
    return _finish(study, thu_muc, trang_thai, ket, write)


#: Trạng thái một phân tích trong chỉ mục chay_sap_g6 được coi là ĐÃ XONG (DA_KIEM = bằng chứng định tính đủ).
TRANG_THAI_XONG = ("DA_CHAY", "DA_KIEM")
#: Nơi bộ máy G6 ghi tóm tắt phân tích ngoài gốc đề tài (đường CLI cũ và đường R `03_analysis.R`).
TOM_TAT_PHU = ("06_ket_qua/G6_analysis_summary.json", "06_phan_tich_R/output/G6_analysis_summary.json")
TOM_TAT_R = "06_phan_tich_R/output/G6_analysis_summary.json"


def _cham_chay_tron_sap(thu_muc: Path, add, trang_thai: str, co_ket_qua: bool) -> str:
    """G6-AUTO-13 — SAP đã chạy TRỌN theo đặc tả đã duyệt. Trả trạng thái cổng (hạ về _DRAFT khi chưa đạt).

    Đọc chỉ mục `G6_SAP_ket_qua.json` (chay_sap_g6 `chay`) và đối chiếu với đặc tả HIỆN HÀNH bằng ĐÚNG hàm
    `chay_sap_g6.kiem_dac_ta` (cấu trúc · SAP còn khớp · phủ mọi phân tích SAP bắt buộc — chính, phụ, nhóm con, độ nhạy
    §9, dữ liệu thiếu §6 — · trạng thái duyệt). Đạt khi: đặc tả không lỗi và DA_DUYET; chỉ mục chạy đúng dấu đặc tả đó
    với đặc tả đã duyệt; MỌI phân tích của đặc tả có trong chỉ mục ở trạng thái DA_CHAY/DA_KIEM, hoặc
    KHONG_CHAY_THEO_SAP có căn cứ (23/12/2026: `chay_sap_g6.khong_chay_co_can_cu` — quy tắc nằm trong đặc tả đã
    duyệt, không phải phân tích chính, tóm tắt của lượt ghi cùng lý do). Không bao giờ chặn:
    phân tích lỗi, chưa chạy, chờ làm tay hay thiếu bằng chứng là việc DỞ (cổng ở bản nháp, không đi tiếp được), không
    phải vi phạm — kết quả từ dữ liệu sai là việc của G6-AUTO-14."""
    import chay_sap_g6 as CS6  # noqa: PLC0415 — import lười (chay_sap_g6 import lười cổng này)

    lenh_chay = "python3 tools/chay_sap_g6.py chay --study <mã>"
    cm_p = thu_muc / CS6.TEP_KQ_JSON
    if not cm_p.is_file():
        add("G6-AUTO-13", None, ("có tệp kết quả phân tích nhưng " if co_ket_qua else "")
            + f"chưa có chỉ mục {CS6.TEP_KQ_JSON} — chưa chứng minh được đã chạy TRỌN SAP (chính · phụ · nhóm con · độ "
              f"nhạy §9 · dữ liệu thiếu §6); chạy `{lenh_chay}` trên dữ liệu đã khoá")
        return _DRAFT
    try:
        cm = json.loads(cm_p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        add("G6-AUTO-13", None, f"{CS6.TEP_KQ_JSON} không đọc được ({type(exc).__name__}) — chạy lại `{lenh_chay}`")
        return _DRAFT
    try:
        dt = CS6.doc_dac_ta(thu_muc)
        k = CS6.kiem_dac_ta(thu_muc, dt)
    except Exception as exc:  # noqa: BLE001 — không đọc/kiểm được đặc tả ≠ đạt
        add("G6-AUTO-13", None, f"không kiểm được đặc tả {CS6.TEP_DAC_TA}: {exc}"[:400])
        return _DRAFT
    if not isinstance(cm, dict):
        add("G6-AUTO-13", None, f"{CS6.TEP_KQ_JSON} không phải đối tượng JSON — chạy lại `{lenh_chay}`")
        return _DRAFT
    van_de: list[str] = []
    if k["loi"]:
        van_de.append(f"đặc tả hiện hành còn {len(k['loi'])} lỗi (SAP đổi/phân tích SAP chưa vào đặc tả…): "
                      + " | ".join(str(x)[:120] for x in k["loi"][:3]))
    if k["duyet"] != "DA_DUYET":
        van_de.append(f"đặc tả {k['duyet']} — thống kê viên/PI duyệt bằng `chay_sap_g6.py duyet` rồi chạy lại")
    cm_dt = cm.get("dac_ta") if isinstance(cm.get("dac_ta"), dict) else {}
    if cm_dt.get("dau") != k["dau"]:
        van_de.append(f"lượt chạy theo đặc tả dấu {cm_dt.get('dau')} nhưng đặc tả hiện hành dấu {k['dau']} — chạy lại")
    elif cm_dt.get("duyet") != "DA_DUYET":
        van_de.append(f"lượt chạy dùng đặc tả {cm_dt.get('duyet')} (chưa duyệt lúc chạy) — chạy lại sau khi duyệt")
    ds = [pt for pt in k["phan_tich"] or [] if isinstance(pt, dict)]
    theo_id = {str(x.get("id")): x for x in cm.get("phan_tich") or [] if isinstance(x, dict)}
    nhom: dict[str, list[str]] = {}
    khong_chay: list[str] = []
    loai_bien = NM.loai_bien_tu_dien(thu_muc, thu_muc.name)
    thieu_khai: list[str] = []
    for pt in ds:
        pid = str(pt.get("id"))
        tom_pt = CS6._doc_json(thu_muc / f"{CS6.gate_cua(pt)}_analysis_summary.json") if pt.get("id") else {}
        if (theo_id.get(pid) or {}).get("trang_thai") == "DA_CHAY" and NM.loi_tom_tat_cu(tom_pt, loai_bien):
            thieu_khai.append(pid)
        tt = (theo_id.get(pid) or {}).get("trang_thai") if pid in theo_id else "CHUA_CHAY"
        if pt.get("chua_tu_dong"):  # đặc tả khai «chờ làm tay» ⇒ không bao giờ là xong, dù chỉ mục ghi gì
            tt = "CHUA_TU_DONG"
        if tt == CS6.KHONG_CHAY_THEO_SAP:
            ly = CS6.khong_chay_co_can_cu(thu_muc, pt, theo_id[pid])
            if ly is None:
                khong_chay.append(pid)
                continue
            nhom.setdefault(str(tt), []).append(f"{pid} ({ly})")
            continue
        if tt not in TRANG_THAI_XONG:
            nhom.setdefault(str(tt), []).append(f"{pid} ({pt.get('vai')}, {pt.get('sap_muc') or '?'})")
        else:  # 23/12/2026: SAP định gán đa trị mà lượt chạy chỉ ra được ca đầy đủ ⇒ chưa làm đúng SAP
            mi = ((theo_id[pid].get("uoc_luong") or {}).get("mi_khong_chay") or "").strip()
            if mi:
                nhom.setdefault("MI_KHONG_CHAY", []).append(f"{pid} ({mi[:120]})")
    ten = {"CHUA_CHAY": "chưa có trong lượt chạy (lượt --chi?)", "LOI": "chạy LỖI",
           "CHUA_TU_DONG": "chờ thống kê viên làm tay — chưa có kết quả máy đọc",
           "THIEU_BANG_CHUNG": "thiếu bằng chứng thủ tục định tính",
           "MI_KHONG_CHAY": "SAP định gán đa trị nhưng bộ gán không chạy được, chỉ có ước lượng ca đầy đủ",
           CS6.KHONG_CHAY_THEO_SAP: "ghi «không chạy theo SAP» mà không đủ căn cứ"}
    van_de += [f"{len(v)} phân tích {ten.get(t, f'trạng thái {t}')}: {', '.join(v[:4])}" for t, v in nhom.items()]
    if thieu_khai:
        van_de.append(f"{len(thieu_khai)} phân tích có biến nhóm nhiều mức mà kết quả không ghi là phân loại hay là số "
                      f"({', '.join(thieu_khai[:4])}) — khai kieu_nhom/don_vi_phoi_nhiem rồi chạy lại")
    if van_de:
        add("G6-AUTO-13", False, "SAP chưa chạy TRỌN: " + "; ".join(van_de)[:900])
        return _DRAFT
    dem: dict[str, int] = {}
    for pt in ds:
        vai = str(pt.get("vai"))
        dem[vai] = dem.get(vai, 0) + 1
    add("G6-AUTO-13", True, f"chạy TRỌN SAP: {len(ds)} phân tích của đặc tả đã duyệt (dấu {k['dau']}) đều xong — "
                            + ", ".join(f"{v} {n}" for v, n in sorted(dem.items()))
        + (f"; {len(khong_chay)} phân tích không chạy theo điều kiện SAP định trước: {', '.join(khong_chay[:6])}"
           if khong_chay else ""))
    return trang_thai


def _cham_rob_me(thu_muc: Path, add, trang_thai: str) -> str:
    """G6-AUTO-18 — ROB-ME cho chuỗi sr_ma có gộp cặp đôi (rob_me.ap_dung). Chưa khai ⇒ ◌ bản nháp (chưa đo được, không
    bao giờ đạt); khai sai mức ⇒ ❌ chặn; không áp dụng ⇒ ✅ kèm lý do. Máy không tự phán xét."""
    try:
        meta = json.loads((thu_muc / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        meta = {}
    meta = meta if isinstance(meta, dict) else {}
    try:
        import gate_contract as gc  # noqa: PLC0415 — import lười, tránh vòng import lúc nạp

        thiet_ke = str(gc.resolve_design_code(thu_muc, default="")[0] or "").strip().lower()
    except Exception:  # noqa: BLE001 — không giải được thiết kế ⇒ coi như không phải sr_ma
        thiet_ke = ""
    if not ROBME.ap_dung(meta, thiet_ke):
        add("G6-AUTO-18", True, f"{ROBME.VERSION}: không áp dụng — thiết kế «{thiet_ke or 'chưa rõ'}» không phải tổng "
                                "quan có gộp cặp đôi")
        return trang_thai
    van_de = ROBME.kiem(meta)
    if not van_de:
        add("G6-AUTO-18", True, f"{ROBME.VERSION}: {len(ROBME.khai_bao(meta))} phép gộp có phán xét nguy cơ sai "
                                "lệch do thiếu bằng chứng")
        return trang_thai
    if ROBME.khai_bao(meta) is None:
        add("G6-AUTO-18", None, f"{ROBME.VERSION}: " + "; ".join(van_de))
    else:
        add("G6-AUTO-18", False, f"{ROBME.VERSION}: " + "; ".join(van_de), True)
    return _DRAFT


def _cham_tai_chay(thu_muc: Path, add, trang_thai: str) -> str:
    """G6-AUTO-17 — tái chạy tất định trên bản sao tạm (NTC-G6-4). Trả trạng thái cổng (_DRAFT khi chưa đạt/chưa đo).

    Phán bằng ĐÚNG `tai_chay_g6.cham_bien_nhan` (lệnh `tai_chay_g6.py kiem` dùng cùng hàm): biên nhận phải thuộc ĐÚNG
    chỉ mục hiện hành (băm) và đúng từng tóm tắt hiện có (băm), mọi phân tích đã xong đều KHỚP với số đối chiếu > 0.
    Lệch khi dấu mã nguồn hai lượt trùng nhau ⇒ CHẶN (kết quả đã lưu không tái lập được); lệch do mã đổi ⇒ chưa đạt."""
    import tai_chay_g6 as TC  # noqa: PLC0415 — import lười (tai_chay_g6 nạp chay_sap_g6)

    dat, chan, chi_tiet = TC.cham_bien_nhan(thu_muc)
    add("G6-AUTO-17", dat, chi_tiet, chan)
    return trang_thai if dat is True else _DRAFT


def _so_sanh_phan_nhom(thu_muc: Path, hop_dong: dict | None) -> tuple[bool, str]:
    """(đạt, chi tiết) của phép so sánh ước lượng giữa các phân nhóm SAP §7 — tính lại bằng ĐÚNG `SPN.khoi`. Chưa có chỉ
    mục (SAP chưa chạy) ⇒ không áp dụng; đọc hỏng ⇒ không đạt."""
    import chay_sap_g6 as CS6  # noqa: PLC0415 — import lười (chay_sap_g6 import lười cổng này)

    cm_p = thu_muc / CS6.TEP_KQ_JSON
    if not cm_p.is_file():
        return True, ""
    try:
        cm = json.loads(cm_p.read_text(encoding="utf-8"))
        ds = [pt for pt in CS6.doc_dac_ta(thu_muc).get("phan_tich") or [] if isinstance(pt, dict)]
    except Exception as exc:  # noqa: BLE001 — không đọc được chỉ mục/đặc tả ≠ đạt
        return False, f"không đọc được chỉ mục/đặc tả ({type(exc).__name__}) — chưa đo được so sánh phân nhóm SAP §7"
    return CS6.SPN.cham(hop_dong, ds, cm if isinstance(cm, dict) else {})


def _cham_da_so_sanh(thu_muc: Path, add, trang_thai: str, hop_dong: dict | None) -> str:
    """G6-AUTO-16 — đa so sánh khớp SAP §8. Trả trạng thái cổng (_DRAFT khi chưa đạt/chưa đo được).

    Tính lại khối đa so sánh bằng ĐÚNG `chay_sap_g6.khoi_da_so_sanh` từ ước lượng trong chỉ mục + đặc tả hiện hành +
    trường `da_so_sanh` của hợp đồng SAP, rồi so với khối chỉ mục đã ghi (`chay_sap_g6.cham_da_so_sanh`). Lệch/thiếu ⇒
    CHẶN: báo p thô cho họ SAP đã cam kết hiệu chỉnh, hoặc kết cục phụ có p mà không ghi thăm dò, là lỗi báo cáo kết quả
    (ICH E9 §5.6; CONSORT 2025 mục 18). Hợp đồng không dùng được (G6-AUTO-09 đã chặn) hoặc chưa có chỉ mục ⇒ ◌."""
    import chay_sap_g6 as CS6  # noqa: PLC0415 — import lười (chay_sap_g6 import lười cổng này)

    cm_p = thu_muc / CS6.TEP_KQ_JSON
    if not cm_p.is_file():
        add("G6-AUTO-16", None, f"chưa có chỉ mục {CS6.TEP_KQ_JSON} — chưa đo được p hiệu chỉnh và nhãn thăm dò theo "
                                "SAP §8")
        return _DRAFT
    if hop_dong is None:
        add("G6-AUTO-16", None, "hợp đồng SAP máy đọc không dùng được (G6-AUTO-09 báo chi tiết) — chưa đo được đa so "
                                "sánh theo SAP §8")
        return _DRAFT
    try:
        cm = json.loads(cm_p.read_text(encoding="utf-8"))
        dt = CS6.doc_dac_ta(thu_muc)
    except Exception as exc:  # noqa: BLE001 — không đọc được chỉ mục/đặc tả ≠ đạt
        add("G6-AUTO-16", None, f"không đọc được chỉ mục/đặc tả ({type(exc).__name__}) — chưa đo được đa so sánh")
        return _DRAFT
    if not isinstance(cm, dict):
        add("G6-AUTO-16", None, f"{CS6.TEP_KQ_JSON} không phải đối tượng JSON — chưa đo được đa so sánh")
        return _DRAFT
    ds = [pt for pt in dt.get("phan_tich") or [] if isinstance(pt, dict)]
    alpha = ((hop_dong.get("noi_dung") or {}).get("gia_thuyet") or {}).get("alpha")
    dat, chi_tiet = CS6.cham_da_so_sanh(CS6.dss_hop_dong(hop_dong), ds, cm, alpha)
    add("G6-AUTO-16", dat, chi_tiet, dat is False)
    return trang_thai if dat else _DRAFT


def _cham_gia_dinh(thu_muc: Path, add, trang_thai: str, hop_dong: dict | None) -> str:
    """G6-AUTO-15 — giả định của mô hình chính được kiểm và xử lý theo SAP (NTC-G6-6). Trả trạng thái cổng.

    Tính lại khối `gia_dinh` bằng ĐÚNG `gia_dinh_mo_hinh.khoi` từ tóm tắt lượt chính `G6_analysis_summary.json` (chẩn
    đoán THẬT bộ máy tính trên dữ liệu đã khoá) + hợp đồng SAP (ô «Giả định» §5, phương pháp biến cố hiếm §5), rồi so
    với khối chỉ mục đã ghi. Vi phạm không có cách xử lý SAP định trước/bộ máy chưa chạy được cách xử lý, khối thiếu hay
    lệch ⇒ CHẶN — ước lượng của mô hình vi phạm giả định không được báo như hợp lệ (SAMPL, PMID 25441757). Chưa có tóm
    tắt/chỉ mục, hợp đồng không dùng được (G6-AUTO-09 đã chặn), chẩn đoán vắng ⇒ ◌ + bản nháp."""
    import chay_sap_g6 as CS6  # noqa: PLC0415 — import lười (chay_sap_g6 import lười cổng này)
    import gia_dinh_mo_hinh as GD  # noqa: PLC0415

    tom_p, cm_p = thu_muc / CS6.TEP_TOM_TAT_CHINH, thu_muc / CS6.TEP_KQ_JSON
    if not cm_p.is_file():
        add("G6-AUTO-15", None, f"chưa có chỉ mục {CS6.TEP_KQ_JSON} (SAP chưa chạy) — chưa đo được giả định của mô "
                                "hình chính")
        return _DRAFT
    if hop_dong is None:
        add("G6-AUTO-15", None, "hợp đồng SAP máy đọc không dùng được (G6-AUTO-09 báo chi tiết) — chưa đối chiếu được "
                                "cách xử lý giả định theo SAP §5")
        return _DRAFT
    try:
        cm = json.loads(cm_p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        add("G6-AUTO-15", None, f"không đọc được chỉ mục ({type(exc).__name__}) — chưa đo được giả định")
        return _DRAFT
    if not isinstance(cm, dict):
        add("G6-AUTO-15", None, "chỉ mục không phải đối tượng JSON — chưa đo được giả định")
        return _DRAFT
    # phân tích chính định tính (kiểm bằng chứng thủ tục) không có mô hình thống kê, không sinh tóm tắt ⇒ không áp dụng
    dinh_tinh = GD.chinh_dinh_tinh(cm.get("phan_tich"))
    tom = None
    if not dinh_tinh:
        if not tom_p.is_file():
            add("G6-AUTO-15", None, f"chưa có {CS6.TEP_TOM_TAT_CHINH} (phân tích chính chưa chạy) — chưa đo được giả "
                                    "định của mô hình chính")
            return _DRAFT
        try:
            tom = json.loads(tom_p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            add("G6-AUTO-15", None, f"không đọc được {CS6.TEP_TOM_TAT_CHINH} ({type(exc).__name__}) — chưa đo được giả "
                                    "định")
            return _DRAFT
        if not isinstance(tom, dict):
            add("G6-AUTO-15", None, f"{CS6.TEP_TOM_TAT_CHINH} không phải đối tượng JSON — chưa đo được giả định")
            return _DRAFT
    dat, chi_tiet = GD.cham(cm.get("gia_dinh"), tom, hop_dong, dinh_tinh=dinh_tinh)
    add("G6-AUTO-15", dat, chi_tiet, dat is False)
    return trang_thai if dat else _DRAFT


def _manifest_khoa(thu_muc: Path) -> tuple[Path, dict]:
    """(đường dẫn, nội dung) manifest khoá dữ liệu — tôn trọng `study_meta.real_data_lock.manifest` như
    gate_contract.locked_analysis_dataset_blockers (không tự mặc định khi đề tài đã ghim đường khác)."""
    try:
        meta = json.loads((thu_muc / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        meta = {}
    rel = ((meta.get("real_data_lock") or {}) if isinstance(meta, dict) else {}).get("manifest")
    p = thu_muc / rel if rel else thu_muc / "DATA_LOCK_manifest.json"
    try:
        man = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        man = {}
    return p, man if isinstance(man, dict) else {}


def _sha256_tep(p: Path) -> str:
    import hashlib  # noqa: PLC0415

    h = hashlib.sha256()
    with p.open("rb") as f:
        for khoi in iter(lambda: f.read(1024 * 1024), b""):
            h.update(khoi)
    return h.hexdigest()


def _cham_nguon_goc_du_lieu(thu_muc: Path, add, trang_thai: str) -> str:
    """G6-AUTO-14 — mọi kết quả G6 xuất phát từ ĐÚNG bộ dữ liệu đã khoá.

    Ba bên phải trùng: (1) sha256 mỗi tệp kết quả ĐO LẠI lúc chạy — `data_lock.sha256_do_luc_chay` của tóm tắt
    `G6*_analysis_summary.json` (bộ máy Python đo trên chính tệp đã đọc), `locked_data_sha256` của tóm tắt đường R (do
    kiem_khoa_phan_tich.py đo lại lúc chạy), `du_lieu_khoa.sha256` của chỉ mục chay_sap_g6; (2) sha256 trong manifest
    khoá HIỆN HÀNH; (3) sha256 tệp khoá đo lại NGAY BÂY GIỜ. Tóm tắt còn mang sha256 manifest lúc chạy
    (`data_lock.sha256`) thì cũng phải trùng (khoá lại dữ liệu sau khi chạy ⇒ kết quả cũ). Lệch hay thiếu ⇒ CHẶN. Chưa
    có kết quả nào ⇒ ◌.
    Tệp kết quả/chỉ mục hỏng KHÔNG đọc được ⇒ ◌ «chưa đo được» + bản nháp (CLAUDE.md §0.2: không đo được ≠ vi phạm),
    trừ khi tệp khác đã lệch/thiếu (chặn). Trả trạng thái cổng."""
    tom = sorted(p for p in thu_muc.glob("G6*_analysis_summary.json") if p.is_file())
    tom += [thu_muc / rel for rel in TOM_TAT_PHU if (thu_muc / rel).is_file()]
    cm_p = thu_muc / "G6_SAP_ket_qua.json"
    if not tom and not cm_p.is_file():
        add("G6-AUTO-14", None, "chưa có kết quả phân tích — chưa đo được nguồn gốc dữ liệu của kết quả")
        return trang_thai
    man_p, man = _manifest_khoa(thu_muc)
    sha_man = str(man.get("sha256") or "").strip().lower()
    if man.get("status") != "LOCKED_FOR_ANALYSIS" or not re.fullmatch(r"[0-9a-f]{64}", sha_man):
        add("G6-AUTO-14", False, f"đã có kết quả phân tích mà {man_p.name} không ở LOCKED_FOR_ANALYSIS kèm sha256 "
                                 "hợp lệ — kết quả không truy nguyên được về bộ dữ liệu đã khoá", True)
        return trang_thai
    rel = str(man.get("locked_dataset_path") or "")
    tep = Path(rel) if rel and Path(rel).is_absolute() else thu_muc / rel
    if not rel or not tep.is_file():
        add("G6-AUTO-14", False, f"manifest khoá trỏ tới «{rel}» nhưng tệp không còn — không đo lại được bộ dữ liệu đã "
                                 "khoá mà kết quả dựa vào", True)
        return trang_thai
    sha_nay = _sha256_tep(tep)
    if sha_nay != sha_man:
        add("G6-AUTO-14", False, f"tệp khoá {tep.name} đo lại sha256 {sha_nay[:12]}… KHÁC manifest {sha_man[:12]}… "
                                 "— dữ liệu đã đổi sau khi khoá; mọi kết quả G6 mất căn cứ", True)
        return trang_thai
    lech: list[str] = []
    thieu: list[str] = []
    hong: list[str] = []
    for p in tom:
        ten = p.relative_to(thu_muc).as_posix()
        try:
            tt = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            tt = None
        if not isinstance(tt, dict):
            hong.append(ten)
            continue
        dl = tt.get("data_lock") if isinstance(tt.get("data_lock"), dict) else {}
        do = tt.get("locked_data_sha256") if ten == TOM_TAT_R else dl.get("sha256_do_luc_chay")
        do = str(do or "").strip().lower()
        if not do:
            thieu.append(ten)
        elif do != sha_man or (dl.get("sha256") and str(dl["sha256"]).strip().lower() != sha_man):
            lech.append(ten)
    if cm_p.is_file():
        try:
            cm = json.loads(cm_p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            cm = None
        sha_cm = str((cm.get("du_lieu_khoa") or {}).get("sha256") or "").strip().lower() \
            if isinstance(cm, dict) and isinstance(cm.get("du_lieu_khoa"), dict) else ""
        if not isinstance(cm, dict):
            hong.append(cm_p.name)
        elif not sha_cm:
            thieu.append(cm_p.name)
        elif sha_cm != sha_man:
            lech.append(cm_p.name)
    if lech or thieu:
        add("G6-AUTO-14", False, "kết quả không chứng minh được xuất phát từ bộ dữ liệu khoá hiện hành "
                                 f"(sha256 {sha_man[:12]}…): "
            + (f"LỆCH ở {', '.join(lech[:5])}" if lech else "")
            + ("; " if lech and thieu else "")
            + (f"THIẾU sha256 đo lúc chạy ở {', '.join(thieu[:5])} (sinh bởi bộ máy cũ)" if thieu else "")
            + (f"; không đọc được {', '.join(hong[:5])}" if hong else "")
            + " — chạy lại `python3 tools/chay_sap_g6.py chay --study <mã>` trên dữ liệu đã khoá, "
              "bỏ tệp kết quả cũ", True)
        return trang_thai
    if hong:
        add("G6-AUTO-14", None, f"không đọc được {', '.join(hong[:5])} — chưa đo được nguồn gốc dữ liệu của kết quả đó "
                                "(tệp hỏng/ghi dở); chạy lại `python3 tools/chay_sap_g6.py chay --study <mã>`")
        return _DRAFT
    them_cm = " + chỉ mục chạy SAP" if cm_p.is_file() else ""
    add("G6-AUTO-14", True, f"{len(tom)} tệp tóm tắt{them_cm} ghi sha256 đo lúc "
                            f"chạy = manifest khoá = tệp khoá đo lại ({sha_man[:12]}…)")
    return trang_thai


def _cham_dien_giai(study: str, thu_muc: Path, add, trang_thai: str) -> str:
    """G6-AUTO-12 — xem lời gọi trong evaluate_study. Trả trạng thái (hạ về _DRAFT khi bản diễn giải chưa đạt)."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    if not DG.duong_dan(study, thu_muc).is_file():
        add("G6-AUTO-12", None, f"chưa có {DG.TEN_TEP.format(study=study)} — diễn giải chưa đo được (dựng khung: "
                                "python3 tools/dien_giai_ket_qua.py mau --study <mã>)")
        return trang_thai
    try:
        import skill_standards as SK  # noqa: PLC0415

        tk = SK.dac_ta_thiet_ke(thu_muc).get("design_code")
    except Exception:  # noqa: BLE001 — không suy được thiết kế ⇒ báo, KHÔNG coi là đạt
        add("G6-AUTO-12", None, "không suy được thiết kế đã chốt ⇒ không kiểm được ngôn ngữ nhân quả — chưa đo được")
        return trang_thai
    loi = DG.kiem(study, thu_muc, tk)
    if not tk:
        # «không xác định được thiết kế» là KHÔNG ĐO ĐƯỢC, không phải lỗi của bản diễn giải (không báo đỏ giả).
        loi = [x for x in loi if not x.startswith("không xác định được thiết kế")]
    if not loi and not tk:
        add("G6-AUTO-12", None, "bản diễn giải qua kiểm số liệu · văn phong · bảng biểu, nhưng chưa suy được thiết kế "
                                "đã chốt ⇒ chưa kiểm ngôn ngữ nhân quả — chưa đo được trọn")
        return trang_thai
    if not loi:
        add("G6-AUTO-12", True, f"bản diễn giải qua đủ kiểm số liệu · văn phong · bảng biểu · ý nghĩa lâm sàng (thiết "
                                f"kế {tk})")
        return trang_thai
    noi_qua = [x for x in loi if x.startswith("văn phong:")]
    add("G6-AUTO-12", False, f"{len(loi)} lỗi bản diễn giải: " + "; ".join(loi[:6]) + (" …" if len(loi) > 6 else ""),
        bool(noi_qua))
    return _DRAFT


def _finish(study: str, thu_muc: Path, trang_thai: str, ket: list[dict],
            write: bool) -> dict:
    bao = {"gate": "G6_QUALITY", "version": VERSION, "contract_version": QUALITY_CONTRACT_VERSION,
           "study": study,
           "status": trang_thai, "checks": ket, "standards_basis": list(STANDARDS_BASIS),
           "generated_at": datetime.now().isoformat(timespec="seconds"),
           "disclaimer": "Tự khai có dấu vết — KHÔNG phải cổng ký; không thay "
                         "thống kê viên. Cần bác sĩ kiểm chứng."}
    if write and thu_muc.exists():
        (thu_muc / "G6_QUALITY_REPORT.json").write_text(
            json.dumps(bao, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        dong = [f"# G6 QUALITY — {study}: **{trang_thai}**", ""]
        for k in ket:
            dau = {True: "✅", False: "❌", None: "◌"}[k["pass"]]
            dong.append(f"- {dau} `{k['id']}`{' 🔴' if k['blocking'] and k['pass'] is False else ''}: {k['detail']}")
        dong.append(f"\n> {bao['disclaimer']}")
        (thu_muc / "G6_QUALITY_REPORT.md").write_text("\n".join(dong) + "\n",
                                                      encoding="utf-8", newline="\n")
        cpp = thu_muc / "G6_checkpoint.json"
        if cpp.exists():
            try:
                cp = json.loads(cpp.read_text(encoding="utf-8"))
                cp["quality_gate"] = {"status": trang_thai, "version": VERSION,
                                      "contract_version": QUALITY_CONTRACT_VERSION,
                                      "at": bao["generated_at"]}
                # VÁ 04/10/2026 (G6-07): bộ CHẤM không được làm mtime checkpoint nhảy lên «bây giờ» — xoá dấu G6 lỗi
                # thời so với G4/G5 (mọi bộ chấm khác đã dùng hàm giữ mốc sinh từ 27/09).
                import pipeline_freshness as PF  # noqa: PLC0415
                PF.ghi_checkpoint_giu_moc_sinh(cpp, json.dumps(cp, ensure_ascii=False, indent=1))
            except ValueError:
                pass
    return bao


def main() -> int:
    ap = argparse.ArgumentParser(description="Hợp đồng chất lượng cổng G6")
    ap.add_argument("--study", required=True)
    a = ap.parse_args()
    bao = evaluate_study(a.study)
    print(f"G6 QUALITY [{a.study}]: {bao['status']}")
    for k in bao["checks"]:
        dau = {True: "✅", False: "❌", None: "◌"}[k["pass"]]
        print(f"  {dau} {k['id']}: {k['detail'][:110]}")
    print("Cần bác sĩ kiểm chứng.")
    return {"BLOCKED": 3, "DRAFT_NEEDS_HUMAN_PARAMETERS": 2,
            "READY_FOR_STATISTICIAN_REVIEW": 2,
            "PASS_G6_SCRIPTS_CONFIRMED": 0}[bao["status"]]


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
