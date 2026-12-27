#!/usr/bin/env python3
"""Tiêu chí kiểm ĐỀ CƯƠNG theo từng mục cho 12 chuẩn ngoài STROBE/RECORD/CROSS — dùng bởi K17.

VÌ SAO (21/11/2026, bác sĩ): «từng tiêu chuẩn trong từng cấu trúc đề cương nghiên cứu phải đạt tiêu chuẩn và sự tin cậy
cao nhất», cho MỌI thiết kế; «những gì không đạt chuẩn sẽ phải được loại bỏ». PR K17 đầu tiên chỉ có tiêu chí cho
STROBE, RECORD, CROSS và chuẩn Việt Nam; các chuẩn dưới đây báo ⚪ «chưa đo được». Tệp này viết tiêu chí cho:
  SPIRIT 2025 (rct) · PRISMA-P 2015 (systematic_review) · STARD 2015 (diagnostic) · TRIPOD+AI 2024 (prediction) ·
  COREQ 2007 + SRQR 2014 (qualitative) · GRAMMS 2008 (mixed_methods) · SQUIRE 2.0 (quality_improvement) ·
  CHEERS 2022 (economic) · TREND 2004 (non_randomized) · CARE 2013 (case_report) · COSMIN 2021 (kiểm định bộ câu hỏi).

KHUÔN mỗi bảng (giống `_CROSS_TIEU_CHI`): mã → (phần đề cương, mức độ, tiêu chí tiếng Việt, yếu tố, [áp dụng khi,
lý do điều kiện, cùng đoạn]). Mức độ: `bat_buoc` (mục phương pháp phải có trong đề cương) · `ke_hoach` (mục kết quả/bàn
luận — đề cương phải lên kế hoạch) · `bao_cao` (chỉ áp khi viết bài báo). Áp dụng khi bắt đầu bằng «!» = áp dụng khi
biểu thức KHÔNG có trong đề cương; mọi điều kiện đi qua `co_dieu_kien` (bỏ câu phủ định).

NGUYÊN VĂN mục: chuẩn có giấy phép Creative Commons lấy từ `chuan_bao_cao_items.py` (sinh từ XML Europe PMC) hoặc
`protocol_checklist_items.py` (SPIRIT 2025, PRISMA-P 2015). Chuẩn thuộc bản quyền nhà xuất bản (TREND © AJPH, COREQ
© OUP, SRQR © AAMC, GRAMMS — bài không truy cập mở, COSMIN © Springer) KHÔNG lưu nguyên văn: chỉ mã mục, chủ đề ngắn
tiếng Anh và tiêu chí do hệ viết.

TREND 2004 — ĐÃ ĐỐI CHIẾU TỪNG MỤC (22/11/2026) với Bảng 1 của chính bài gốc: HTML toàn văn do PMC phục vụ cho
PMC1448256 (Des Jarlais 2004, © American Journal of Public Health — bài truy cập miễn phí, KHÔNG có giấy phép mở nên
không lưu nguyên văn), tải byte thô qua urllib (sha256 f4704dc62e6db269…; trước đó 21/11 chỉ đọc qua bản tóm lược
WebFetch). Cả 22 mục khớp mã và chủ đề; sau đối chiếu đã bổ sung yếu tố cho mục 4 (cách/đơn vị chuyển tải, nơi chuyển
tải, hoạt động tăng tuân thủ), 6 (biện pháp nâng chất lượng đo) và 11 (phân tích bổ sung) — đúng các ý bảng gốc liệt kê
mà tiêu chí cũ bỏ sót. Gỡ khỏi `CHUAN_CHUA_DOI_CHIEU_GOC`. Hệ CHƯA có văn bản nào của thiết kế non_randomized ⇒
`CHUAN_CHUA_CO_VAN_BAN`.

SQUIRE 2.0 VÀ CARE 2013 — ĐÃ ĐỐI CHIẾU TỪNG MỤC (22/11/2026, tối) với bảng mục của chính bài gốc, nguyên văn lấy qua
Europe PMC fullTextXML sau khi đọc khối giấy phép (`chuan_bao_cao_items.py`): SQUIRE 2.0 — Ogrinc G et al. BMJ Qual Saf
2016;25(12):986-992 (PMID 26369893; PMC5256233; CC BY-NC 4.0), 40 dòng mục 1–18; CARE — Gagnier JJ et al. J Med Case
Rep 2013;7:223 (PMID 24228906; PMC3844611; CC BY 3.0), 23 dòng mục 1–13. `check_citation_retraction.py`: cả hai «ok»
(PubMed, không rút bài). Mã và chủ đề khớp đủ; sau đối chiếu đã bổ sung yếu tố mà nguyên văn liệt kê còn thiếu ở tiêu
chí: SQUIRE 3 (tầm quan trọng của vấn đề), 5 (lý do kỳ vọng can thiệp có hiệu quả), 10a (định nghĩa vận hành, độ tin
cậy/giá trị của thước đo), 10b (đánh giá liên tục); CARE 5c (bệnh kèm, can thiệp trước), 9a (cách dùng, thay đổi can
thiệp kèm lý do), 10a (tuân thủ và dung nạp, biến cố bất lợi/ngoài dự kiến). Tiêu chí chạy trên văn bản mẫu kiểm chứng
(đề cương cải tiến chất lượng, đề cương báo cáo ca) ⇒ rời `CHUAN_CHUA_CO_VAN_BAN`. Hai thiết kế này nằm ngoài 8 mã G1
hỗ trợ (G1-AUTO-02c): kịch bản giả lập trọn vòng chờ quyết định mở rộng danh mục thiết kế.

PHẦN MỞ RỘNG CONSORT 2010 (22/11/2026) — áp cho đề cương RCT theo điều kiện thiết kế (`CHUAN_DIEU_KIEN_RCT` của K17):
  · thử nghiệm cụm (Campbell 2012, BMJ, PMID 22951546; kiểm rút bài OK): đối chiếu từng mục với Bảng 1 «CONSORT 2010
    checklist … cluster randomised trial» do nhóm CONSORT phát hành (tệp checklist .docx ở consort-spirit.org, tải byte
    thô 22/11/2026);
  · thử nghiệm không kém hơn/tương đương (Piaggio 2012, JAMA, PMID 23268518; kiểm rút bài OK): nội dung từng mục mở rộng
    đối chiếu byte thô checklist NI do nhóm CONSORT phát hành (bản 2006, consort-spirit.org); số mục theo CONSORT 2010
    của bản 2012 đọc qua bản tóm lược trang JAMA (byte thô bị 403) — mười mục mở rộng (1a, 2a, 2b, 4a, 5, 6a, 7a, 7b,
    12a, 17a) cùng nội dung với bản 2006, mục 22 diễn giải chỉ áp khi viết bài báo.
  Không lưu nguyên văn (bản quyền BMJ/JAMA): chỉ mã mục, chủ đề ngắn tiếng Anh, tiêu chí do hệ viết.

COREQ 2007 VÀ SRQR 2014 — ĐÃ ĐỐI CHIẾU TỪNG MỤC (22/11/2026) với bản in lại toàn văn bảng gốc trong các bài truy cập mở
CC BY 4.0 (bài gốc OUP/AAMC cần thuê bao; không đối chiếu trực tiếp bài gốc): COREQ — Bảng A1 «COREQ Checklist» của
PMC12567161 (Nurs Rep 2025, DOI 10.3390/nursrep15100347, dẫn Tong 2007) và PMC12731783 (Clin Pract 2025, DOI
10.3390/clinpract15120232): 32 mục, chủ đề + câu hỏi hướng dẫn, hai bản in độc lập trùng chữ; SRQR — Phụ lục A
PMC12027544 (J Clin Med 2025, DOI 10.3390/jcm14082740): 21 mục, tên mục + mô tả + chú thích của biểu mẫu SRQR, trùng mô
tả 21 mục S1–S21 in ở PMC13289893 (PLoS One). Sau đối chiếu đã sửa tiêu chí COREQ 8, 10, 11, 14 và SRQR S11; nhãn chủ đề
khớp cả 53 mục. Bật CHẶN 22/11/2026 sau khi bộ sinh đề cương nộp và bản thảo G7 viết đủ mục cho ba kịch bản có cấu
phần định tính (0 mục thiếu ở cả ba tầng văn bản) — nguồn ghi ở `NGUON_DOI_CHIEU_BAN_IN_LAI`.

CHUẨN BÁO CÁO CỦA BIẾN THỂ THIẾT KẾ (02/12/2026): CONSORT-SW 2018, PRIOR 2022 và CONSORT crossover 2019 (04/12/2026)
lưu nguyên văn (CC BY-NC, qua `chuan_bien_the_items.py`); STROBE-MR 2021 chỉ mã + tên phần + tiêu chí hệ viết (giấy
phép không nhất quán); CENT 2015, SPENT 2019, PRISMA-ScR 2018, PRISMA-NMA 2015 (11/12/2026, TQ-10 «A» — bảng
gốc đọc bằng Chrome của bác sĩ) cũng chỉ mã + tên phần + tiêu chí hệ viết (bản quyền nhà xuất bản). Nối dây theo
`gate_params.G1.bien_the_thiet_ke` ở `kiem_chuan_de_cuong_theo_muc.chuan_ap_dung(…, bien_the=…)`.

GIỚI HẠN (như K17): yếu tố có mặt ≠ nội dung đúng. Bộ kiểm bắt THIẾU một cách tin cậy; ĐẠT chỉ là «có dấu hiệu đủ yếu
tố», người phân xử đọc bằng chứng từng dòng.
"""
from __future__ import annotations

import re
from dataclasses import replace
from typing import Dict, List, Optional, Tuple

import chuan_bao_cao_items as CBC
import chuan_bien_the_items as CBT
import doc_gioi_tinh as DGT
import protocol_checklist_items as PCI
from doc_gioi_tinh import CAU as _SG_CAU
from doc_gioi_tinh import GIOI_TINH, HAI_GIOI, cau_co
from doc_gioi_tinh import NAM as _NAM
from doc_gioi_tinh import NU as _NU
from kiem_chuan_de_cuong_theo_muc import (
    DIEU_KIEN_HAM,
    DINH_TINH_CP,
    KINH_TE,
    MIEN_DONG_THUAN,
    NGAY,
    NOI,
    MucKiem,
    _y,
    cho_dot_chuan,
    co_dieu_kien,
    van_thiet_ke_de_tai,
)

# ───────────────────────────── mẫu dùng chung ─────────────────────────────
TRICH_DAN = r"\[\d+(?:[,–-]\s*\d+)*\]"
MUC_TIEU_CU_THE = (r"^[ \t]*(?:\d[.)]|-|\*)[ \t]*[*_]*[ \t]*(?:MT\d+[ \t]*:[ \t]*)?(?:Mô tả|Xác định|Phân tích|Đánh "
                   r"giá|"
                   # «Ước lượng» cùng nghĩa «Ước tính» (04/12/2026 — mục tiêu của kịch bản ITS từng bị coi là thiếu)
                   r"So sánh|Ước tính|Ước lượng|Khảo sát|Xây dựng|Kiểm định|Tìm hiểu|Khám phá|Tổng hợp|Phát triển)")
TIEU_CHUAN_CHON = r"Tiêu chuẩn (lựa )?chọn"
TIEU_CHUAN_LOAI = r"Tiêu chuẩn loại"
KINH_PHI = r"kinh phí|nguồn (tài trợ|kinh phí)"
VAI_TRO_TAI_TRO = (r"vai trò (của )?(nhà |đơn vị )?tài trợ|không tham gia (vào )?(thiết kế|phân tích)|độc lập với|"
                   r"không can thiệp vào (thiết kế|phân tích|công bố)|tự túc|không có (nhà |đơn vị )?tài trợ|"
                   r"không đề nghị cấp kinh phí")
XUNG_DOT = r"xung đột lợi ích"
#: vai trò trong nhóm nghiên cứu (đề mục «Nhân lực và phân công nhiệm vụ» thường chỉ liệt kê chức danh theo vai trò)
VAI_TRO_NHOM = (r"vai trò|nhiệm vụ|phụ trách|thống kê viên|quản lý dữ liệu|điều tra viên|người (sàng lọc|phỏng vấn|mã "
                r"ho[áa]|"
                r"trích)")
HOI_DONG = r"Hội đồng (Đạo đức|đạo đức)"
DONG_Y = r"đồng (ý|thuận)|tự nguyện"
DU_LIEU_THIEU = r"(dữ liệu|số liệu|giá trị) thiếu|thiếu (dữ liệu|số liệu)|missing"
XU_LY_THIEU = (r"ca đầy đủ|complete case|đa quy|điền khuyết|imputation|MICE|trường hợp đủ dữ liệu|gán|"
               r"loại khỏi|phân tích (độ nhạy|nhạy cảm)|bộ (dữ liệu )?đầy đủ")
PP_THONG_KE = (r"hồi quy|kiểm định|chi bình phương|χ²|Mann|Wilcoxon|Fisher|logistic|Poisson|\bCox\b|khoảng tin cậy|KTC"
               r"|phân tích gộp|hiệu ứng ngẫu nhiên")
CONG_THUC_CO_MAU = r"công thức|Cochran|lực mẫu|độ chính xác|\bpower\b|Riley|\bEPV\b|n\s*=|toàn bộ|bão hoà|bão hòa"
#: «điểm thời gian» (04/12/2026): cỡ mẫu của chuỗi thời gian ngắt quãng đếm điểm của chuỗi, không đếm người
#: 25/12/2026: chuỗi ca đếm theo CA («N = 104 ca bệnh», «188 ca có biến cố»); «3 ca trực» không phải cỡ mẫu
CO_MAU_CUOI = (r"\d[\d.,]*\s*(ca\b(?!\s+(?:trực|làm việc|mổ|kíp)\b)|"
               r"người|bệnh nhân|đối tượng|hồ sơ|lượt|trường hợp|nghiên cứu|phỏng vấn|cặp|điểm thời gian)")
#: 25/12/2026: «nghiên cứu thử nghiệm», «nghiên cứu của chúng tôi» không phải nguồn của một tham số
THAM_SO_NGUON = (r"\[\d+|tham khảo|nghiên cứu (?:trước|thí điểm|thử(?!\s+nghiệm)|"
                 r"của (?!chúng tôi|này|nhóm|đề tài))|PMID\s*:?\s*\d{6,9}|doi\s*:?\s*10\.")
HAN_CHE = r"hạn chế|sai lệch|sai số"
SUY_RONG = r"suy rộng|khái quát|giá trị ngoại|tính đại diện|áp dụng cho|chuyển giao"
SO_DO = r"sơ đồ|lưu đồ"
DE_CUONG_TRUY_CAP = (r"(đề cương|kế hoạch phân tích|\bSAP\b).{0,160}(truy cập|công bố|lưu (trữ|tại)|cung cấp|đăng tải|"
                     r"theo yêu cầu)")
CHIA_SE_DU_LIEU = (r"(dữ liệu (cá nhân|đã khử định danh|ở mức cá nhân|gốc|thô)|bộ dữ liệu|từ điển dữ liệu|mã (phân "
                   r"tích|"
                   r"lệnh|nguồn|lập trình)|script).{0,160}(chia sẻ|cung cấp|truy cập|theo yêu cầu|công bố|lưu)|"
                   r"(không|chưa) chia sẻ (dữ liệu|bộ dữ liệu)")
CHIA_SE_MA = r"(mã (phân tích|lệnh|nguồn|lập trình)|script|code).{0,160}(chia sẻ|cung cấp|công bố|lưu|theo yêu cầu)"
DANG_KY = r"ClinicalTrials\.gov|\bICTRP\b|PROSPERO|\bOSF\b|đăng ký (thử nghiệm|nghiên cứu|đề cương|trên)"
DANG_KY_SO = r"số đăng ký|\bNCT\d|CRD\d|(sẽ|dự kiến) (được )?đăng ký|đăng ký.{0,60}trước khi"
#: 25/12/2026 — tiêu chí của thử nghiệm ngẫu nhiên từng đạt nhờ khớp nhầm câu (đọc bằng chứng ở 14 kịch bản thử nghiệm):
#: «người tạo trình tự» nhận mọi chữ «độc lập»/«người không tham gia», nên câu giấu phân bổ «… do người không tham gia
#: tuyển giữ» là bằng chứng ở 10/14 hồ sơ; «phương pháp tạo» nhận chữ «phần mềm» của phần mềm thống kê; «quần thể phân
#: tích» nhận «theo đề cương (per-protocol)» của danh sách độ nhạy. Nay người, việc TẠO và trình tự phải ở cùng câu.
#: Hai lookbehind vì «độc lập» chứa «lập», «đào tạo» chứa «tạo»; người chỉ GIỮ hay MỞ phong bì không phải người tạo.
_NGUOI_TAO = (r"(?:thống kê viên|nghiên cứu viên|nhân viên|cán bộ|điều phối viên|dược sĩ|kỹ thuật viên|"
              r"chuyên (?:gia|viên)|người (?!tham gia|bệnh|được|dùng|nhận)|bên thứ ba|bộ phận|"
              r"(?:đơn vị|trung tâm|phòng|nhóm) (?:thống kê|điều phối|thử nghiệm|quản lý|nghiên cứu|độc lập)|"
              r"statistician|researcher|investigator|pharmacist|coordinator|programmer|\bstaff\b|\bperson\b|"
              r"trials? unit|(?:coordinating|data|trial) cent(?:re|er))")
_VIEC_TAO = (r"(?:\bsinh\b|(?<!đào )\btạo\b|(?<!độc )\blập\b|chuẩn bị|\bgenerat\w+|\bprepar\w+|"
             r"\bcreat\w+)")
_TRINH_TU = (r"(?:trình tự|danh sách|chuỗi|lịch (?:chuyển|phân bổ|ngẫu nhiên)|mã (?:phân bổ|ngẫu nhiên)|sequence|"
             r"\blist\b|schedule)")
_KHONG_CHI_GIU = r"(?:(?!\bgiữ\b|\bmở\b|\bheld\b|\bkept\b)[^.;\n])"
NGUOI_TAO_TRINH_TU = (
    _NGUOI_TAO + _KHONG_CHI_GIU + r"{0,100}?" + _VIEC_TAO + r"[^.;\n]{0,60}?" + _TRINH_TU + "|"
    + _TRINH_TU + r"[^.;\n]{0,120}?\b(?:do|bởi|được|by)\b[^.;\n]{0,40}?" + _NGUOI_TAO + _KHONG_CHI_GIU + r"{0,80}?"
    + _VIEC_TAO + "|"
    + _TRINH_TU + r"[^.;\n]{0,60}?" + _VIEC_TAO + r"[^.;\n]{0,120}?\b(?:bởi|by)\b[^.;\n]{0,40}?" + _NGUOI_TAO)
_CONG_CU_TAO = (r"(?:phần mềm|máy tính|bảng số ngẫu nhiên|(?:bốc|rút) thăm|computer|software|random[- ]number|"
                r"(?:bằng|dùng) (?:R|SAS|Stata|SPSS|REDCap|Excel)\b)")
_VIEC_NGAU_NHIEN = r"(?:ngẫu nhiên|trình tự|danh sách|chuỗi|phân bổ|lịch chuyển|\brandom\w*|allocation)"
CACH_TAO_TRINH_TU = (_VIEC_NGAU_NHIEN + r"[^.;\n]{0,160}?" + _CONG_CU_TAO + "|"
                     + _CONG_CU_TAO + r"[^.;\n]{0,120}?" + _VIEC_NGAU_NHIEN)
GIAU_PHAN_BO = (r"giấu (?:phân bổ|trình tự|thứ tự)|phong bì|phân bổ trung tâm|"
                r"(?:phân bổ|ngẫu nhiên)[^.;\n]{0,80}?qua (?:điện thoại|hệ thống|mạng|trang web)|"
                r"qua (?:điện thoại|hệ thống)[^.;\n]{0,60}?(?:phân bổ|ngẫu nhiên)|"
                r"(?:thứ tự|trình tự)[^.;\n]{0,60}?được giấu")
#: tên cách phân tích theo quần thể; đứng một mình thì chưa nói đó là phân tích chính hay phân tích độ nhạy
_THEO_QUAN_THE = r"(?:ý định điều trị|\bITT\b|intention[- ]to[- ]treat|theo đề cương|per[- ]protocol)"
_MOI_NGUOI = (r"(?:(?:mọi|tất cả|toàn bộ) (?:những |các )?(?:người|đối tượng|bệnh nhân|cụm|phòng khám|cơ sở)|"
              r"\ball (?:randomi[sz]ed |enrolled )?(?:participants|patients|clusters))")
QUAN_THE_PHAN_TICH = (
    r"quần thể phân tích(?: chính)?[\s*]*(?::|\bgồm\b|\blà\b|\bbao gồm\b)[\s*]*\w|"
    r"(?:phân tích chính|quần thể (?:phân tích )?chính|primary analys[ei]s)[^.;\n]{0,120}?" + _THEO_QUAN_THE + "|"
    + _THEO_QUAN_THE + r"(?:(?!độ nhạy|nhạy cảm|sensitivity)[^.;\n]){0,100}?(?:kết cục chính|phân tích chính|primary)|"
    + _MOI_NGUOI + r"[^.;\n]{0,140}?(?:phân tích|analy[sz]\w+)[^.;\n]{0,80}?(?:theo|ở|trong|\bin\b|\bby\b|according)"
    r"[^.;\n]{0,40}?(?:nhóm|trình tự|điều kiện|thứ tự|nhánh|\bgroups?\b|\barms?\b|sequence)")
PPI = (r"(người bệnh|người dân|cộng đồng|công chúng|đại diện người bệnh).{0,60}(tham gia|góp ý|tư vấn) (vào |trong |"
       r"khi )?"
       r"(thiết kế|xây dựng|soạn|thực hiện|phổ biến|đề cương|bộ câu hỏi|nội dung|nghiên cứu)|\bPPI\b|"
       r"(không có|chưa có|không) (sự )?tham gia của (người bệnh|cộng đồng|công chúng)")
PHO_BIEN_NGUOI_THAM_GIA = (r"(kết quả|tóm tắt).{0,120}(người tham gia|công chúng|cộng đồng|người bệnh)|"
                           r"(người tham gia|công chúng|cộng đồng).{0,120}(kết quả|tóm tắt)|bản tóm tắt (dễ hiểu|phổ "
                           r"thông)|"
                           r"(cập nhật|đăng) kết quả (lên|trên) (ClinicalTrials|cơ quan đăng ký)")
SUA_DOI_DE_CUONG = (r"(sửa đổi|thay đổi|điều chỉnh) (đề cương|quan trọng).{0,160}(thông báo|báo cáo|trình|cập nhật|ghi "
                    r"(nhận|lại)|xin phép|công bố)")
BAO_MAT = r"khử định danh|ẩn danh|mã hoá|mã hóa|mã số (thay|nghiên cứu)|bảo mật"
TRUY_CAP_GIOI_HAN = r"quyền truy cập|phân quyền|mật khẩu|chỉ (nghiên cứu viên|chủ nhiệm|nhóm nghiên cứu)"
CHAT_LUONG_DL = (r"nhập (liệu )?kép|(hai|2) lượt nhập|nhập (hai|2) lần|kiểm tra (phạm vi|khoảng giá trị|logic|nhập "
                 r"liệu)|"
                 r"luật kiểm|làm sạch|đối chiếu")

DINH_LUONG_CP = (r"hồi quy|kiểm định (thống kê|chi bình phương|t\b)|tỷ lệ|khoảng tin cậy|thử nghiệm|phân bổ ngẫu nhiên|"
                 r"cỡ mẫu được tính")

# ───────────────────────── chuẩn chưa đối chiếu bảng gốc (chỉ cảnh báo) ─────────────────────────
#: 17/12/2026 — STREGA 2009 đã RỜI bảng này: Bảng 1 và Bảng 2 là ảnh trong PMC2634792 (bản PLoS Med) nhưng là BẢNG
#: CHỮ trong bản đồng xuất bản Eur J Epidemiol (PMC2764094, đọc toàn văn ngày 17/12/2026) ⇒ đã đối chiếu đủ 12 mục
#: STROBE được STREGA bổ sung (18 mục con) và bật chặn. Bảng phải RỖNG — không còn mức «chỉ cảnh báo» nào.
CHUAN_CHUA_DOI_CHIEU_GOC: Dict[str, str] = {}
#: (22/11/2026) Chuẩn ĐÃ có tiêu chí nhưng CHƯA kiểm chứng trên văn bản nào của hệ — không có đề cương (giả lập hay văn
#: bản mẫu kiểm chứng trong bộ test) nào thuộc thiết kế đó để chạy tiêu chí. K17 báo mọi mục «chưa đo được» (⚪, KHÔNG
#: tính là đạt); chuẩn cơ sở của thiết kế chưa đo ⇒ `loi_k17` không báo đạt. Mỗi dòng ghi văn bản hệ cần để đo.
#: SQUIRE 2.0 và CARE 2013 đã rời tập này (22/11/2026, tối): đối chiếu từng mục với bảng gốc (docstring) và tiêu chí
#: kiểm chứng trên văn bản mẫu đề cương cải tiến chất lượng / báo cáo ca trong `tests/test_chuan_de_cuong_mo_rong_*`.
CHUAN_CHUA_CO_VAN_BAN: Dict[str, str] = {
    "TREND 2004": ("tiêu chí đã đối chiếu Bảng 1 bản gốc, mới kiểm chứng trên đề cương của ba biến thể: trước–sau "
                   "không nhóm chứng, can thiệp có nhóm chứng không ngẫu nhiên và thử nghiệm can thiệp một nhánh (khai "
                   "`bien_the_thiet_ke`) — chưa kiểm chứng trên đề cương mang mã thiết kế non_randomized không khai "
                   "biến thể — cần kịch bản giả lập trọn vòng của đúng thiết kế đó để bộ sinh viết và K17 đo; không "
                   "tính là đạt"),
}
#: (05/12/2026) Chuẩn của `CHUAN_CHUA_CO_VAN_BAN` ĐÃ kiểm chứng trên văn bản của riêng một số BIẾN THỂ thiết kế
#: (`bien_the_thiet_ke`) — K17 đo bình thường khi đề cương khai đúng biến thể đó; thiết kế/biến thể khác vẫn «chưa đo
#: được». TREND 2004 × before_after: đề cương nộp của kịch bản trọn vòng `cohort_truoc_sau`
#: (`gia_lap_bien_the_kho._truoc_sau`) — bộ sinh viết đủ 22 mục, mọi mục bắt buộc/kế hoạch đo đạt ở lượt ts3; mục 4 và 8
#: được đo ở dạng MỘT NHÓM (điều kiện so sánh = lần đo lúc vào, «không phân bổ»), nên chưa phải bằng chứng cho dạng
#: có nhóm chứng. 06/12/2026 (M7): TREND 2004 × quasi_experimental — đề cương nộp của kịch bản trọn vòng `cohort_quasi`
#: (`gia_lap_bien_the_kho._ban_thuc_nghiem`: nhóm chứng đồng thời, phân nhóm xen kẽ theo tuần lịch, đơn vị phân nhóm =
#: đơn vị phân tích = từng người) — dạng CÓ nhóm chứng của mục 4, 8, 10.
#: 08/12/2026 (việc 3): TREND 2004 × single_arm — đề cương nộp của kịch bản trọn vòng `cohort_mot_nhanh`
#: (`gia_lap_bien_the_kho._mot_nhanh`: thử nghiệm một nhánh hai giai đoạn Simon, không phân bổ, đơn vị phân tích = từng
#: người, mẫu số theo ý định điều trị). Đọc tay bằng chứng từng mục đạt + xoá dòng thật (mục 8, 9, 10, 15, 16, 17 đều
#: chuyển «thiếu») — lộ và đã vá xanh giả của mục 8, 10, 15 (khớp chữ tình cờ, câu phủ định) cho CẢ ba biến thể; mục 15
#: ở dạng KHÔNG ÁP DỤNG có lý do («không có nhóm … không đánh giá tương đồng ban đầu»).
DA_KIEM_CHUNG_THEO_BIEN_THE: Dict[str, Tuple[str, ...]] = {
    "TREND 2004": ("before_after", "quasi_experimental", "single_arm"),
}
#: Chuẩn ĐÃ đối chiếu từng mục với bản in lại toàn văn bảng gốc nhưng CHƯA bật chặn (lý do là khoảng hở đo được của
#: bộ sinh). 22/11/2026: COREQ 2007 và SRQR 2014 đã gỡ khỏi tập — bộ sinh đề cương nộp và bản thảo G7 viết đủ mục cho
#: cả ba kịch bản có cấu phần định tính (định tính, định tính chân thực, RCT hỗn hợp: 0 mục thiếu ở đề cương nộp, bản
#: thảo và báo cáo tổng hợp), nên hai chuẩn nay CHẶN như mọi chuẩn đã đối chiếu.
CHUAN_DA_DOI_CHIEU_CHUA_CHAN: Dict[str, str] = {}
#: nguồn đối chiếu của chuẩn bản quyền nhà xuất bản (không lưu nguyên văn) — nói đúng sự thật: bản in lại toàn văn
#: bảng gốc trong bài CC BY, không phải bài gốc
NGUON_DOI_CHIEU_BAN_IN_LAI: Dict[str, str] = {
    "COREQ 2007": ("đối chiếu từng mục với bản in lại toàn văn bảng gốc trong PMC12567161 và PMC12731783 (CC BY 4.0)"),
    "SRQR 2014": ("đối chiếu từng mục với bản in lại toàn văn bảng gốc trong PMC12027544 (CC BY 4.0), trùng mô tả ở "
                  "PMC13289893"),
}

NGUON_CHUAN_THEM: Dict[str, str] = {
    "SPIRIT 2025": "Chan AW et al. JAMA 2025;334(5):435-443 (PMID 40294593); E&E BMJ 2025 (PMID 40294956)",
    "PRISMA-P 2015": "Moher D et al. Syst Rev 2015;4:1 (PMID 25554246)",
    "STARD 2015": "Bossuyt PM et al. BMJ 2015;351:h5527 (PMID 26511519)",
    "TRIPOD+AI 2024": "Collins GS et al. BMJ 2024;385:e078378 (PMID 38626948)",
    "COREQ 2007": "Tong A et al. Int J Qual Health Care 2007;19(6):349-57 (PMID 17872937)",
    "SRQR 2014": "O'Brien BC et al. Acad Med 2014;89(9):1245-51 (PMID 24979285)",
    "GRAMMS 2008": "O'Cathain A et al. J Health Serv Res Policy 2008;13(2):92-8 (PMID 18416914)",
    "SQUIRE 2.0": "Ogrinc G et al. BMJ Qual Saf 2016;25(12):986-992 (PMID 26369893)",
    "StaRI 2017": "Pinnock H et al. BMJ 2017;356:i6795, doi:10.1136/bmj.i6795 (PMID 28264797)",
    "TARGET 2025": ("Cashin AG et al. BMJ 2025;390:e087179, doi:10.1136/bmj-2025-087179 (PMID 40903028); "
                    "JAMA 2025;334(12):1084-93 (PMID 40899949)"),
    "RECORD-PE 2018": "Langan SM et al. BMJ 2018;363:k3532, doi:10.1136/bmj.k3532 (PMID 30429167)",
    "STREGA 2009": ("Little J et al. Eur J Epidemiol 2009;24(1):37-55, doi:10.1007/s10654-008-9302-y (PMID 19189221; "
                    "PMC2764094 — Bảng 1 đã đối chiếu); bản đồng xuất bản PLoS Med 2009;6(2):e22, "
                    "doi:10.1371/journal.pmed.1000022 (PMID 19192942, CC BY)"),
    "ACCORD 2024": "Gattrell WT et al. PLoS Med 2024;21(1):e1004326, doi:10.1371/journal.pmed.1004326 (PMID 38261576)",
    "CHEERS 2022": "Husereau D et al. BMJ 2022;376:e067975 (PMID 35017145)",
    "TREND 2004": "Des Jarlais DC et al. Am J Public Health 2004;94(3):361-6 (PMID 14998794)",
    "CARE 2013": "Gagnier JJ et al. J Med Case Rep 2013;7:223 (PMID 24228906)",
    "COSMIN 2021": "Gagnier JJ et al. Qual Life Res 2021;30(8):2197-2218 (PMID 33818733)",
    "CONSORT Cluster 2012": "Campbell MK et al. BMJ 2012;345:e5661 (PMID 22951546)",
    "CONSORT NI 2012": "Piaggio G et al. JAMA 2012;308(24):2594-604 (PMID 23268518)",
}

# ═════════════════════════════════════ SPIRIT 2025 (rct) ═════════════════════════════════════
#: 24/12/2026 (đọc bài bắt chéo): «Người đo huyết áp và thống kê viên không biết người tham gia đang ở điều kiện nào» là
#: làm mù người đánh giá nhưng không có chữ «làm mù» ⇒ mục cách làm mù từng bị xếp «không áp dụng». Chủ ngữ phải là
#: người đo, người đánh giá hoặc người phân tích: «người tuyển không biết trình tự kế tiếp» là giấu phân bổ, không phải
#: làm mù. «Không làm mù người tham gia và người thực hiện can thiệp» (nhãn mở hoàn toàn) không phải là có làm mù.
LAM_MU = (r"mù (đơn|đôi|ba)|được làm mù|(?<!không )(?<!chưa )làm mù (người|đối tượng|nhân viên|thống kê|bác sĩ)|"
          r"che giấu nhánh|"
          r"(người (đo|đánh giá|phân tích|đọc)|thống kê viên)[^.;\n]{0,80}không biết[^.;\n]{0,60}(nhóm|nhánh|điều kiện|"
          r"giai đoạn|can thiệp)(?![^.;\n]{0,20}(kế tiếp|tiếp theo))")
_SPIRIT: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu thiết kế, quần thể, can thiệp.",
           (_y("thiết kế trong tiêu đề", r"ngẫu nhiên|thử nghiệm", de_muc=True),)),
    "1b": (("tom_tat",), "bat_buoc", "Có tóm tắt có cấu trúc về thiết kế và phương pháp.",
           (_y("tóm tắt mục tiêu", r"mục tiêu"), _y("tóm tắt thiết kế/phương pháp", r"phương pháp|thiết kế"))),
    "2": (("dau", "bia"), "bat_buoc", "Ghi số phiên bản và ngày của đề cương.",
          (_y("phiên bản", r"phiên bản|version"),)),
    "3a": (("bia", "nhan_luc"), "bat_buoc", "Nêu tên, đơn vị và vai trò người soạn đề cương.",
           (_y("người soạn/chủ nhiệm", r"chủ nhiệm|nghiên cứu viên|thành viên"),
            _y("vai trò/nhiệm vụ", VAI_TRO_NHOM))),
    "3b": (("bia", "kinh_phi", "nhan_luc"), "bat_buoc", "Nêu tên và thông tin liên hệ của đơn vị tài trợ/chủ trì.",
           (_y("đơn vị tài trợ/chủ trì", r"nhà tài trợ|đơn vị (tài trợ|chủ trì|thực hiện)|cơ quan chủ trì|tự túc"),
            # K7 của bộ kiểm nộp CẤM email/số điện thoại trong đề cương nộp (PII liên lạc — PI điền tay ngoài hệ thống)
            # ⇒ thông tin liên hệ được nhận là ĐỊA CHỈ của đơn vị, không đòi email/điện thoại.
            _y("địa chỉ liên hệ của đơn vị", r"địa chỉ|trụ sở|liên hệ (qua|tại) (đơn vị|cơ quan|phòng|khoa)"))),
    "3c": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu vai trò nhà tài trợ trong thiết kế, thực hiện, phân tích.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
    "3d": (("nhan_luc", "giam_sat", "quan_ly_dl"), "bat_buoc",
           "Có ban điều phối/ban chỉ đạo/hội đồng thẩm định kết cục: nêu thành phần, vai trò, trách nhiệm.",
           (_y("thành phần/vai trò", r"thành phần|vai trò|trách nhiệm|gồm"),),
           r"ban (điều phối|chỉ đạo|điều hành)|hội đồng thẩm định kết cục|đa trung tâm", "có ban điều phối/đa trung "
                                                                                         "tâm"),
    "4": (("pho_bien", "dao_duc", "bia"), "bat_buoc", "Nêu cơ quan đăng ký và số đăng ký (hoặc nơi dự kiến đăng ký).",
          (_y("cơ quan đăng ký", DANG_KY), _y("số/kế hoạch đăng ký", DANG_KY_SO))),
    "5": (("pho_bien", "quan_ly_dl", "phan_tich"), "bat_buoc", "Nêu nơi truy cập đề cương và kế hoạch phân tích.",
          (_y("truy cập đề cương/SAP", DE_CUONG_TRUY_CAP),)),
    "6": (("pho_bien", "quan_ly_dl"), "bat_buoc",
          "Nêu nơi và cách truy cập dữ liệu cá nhân đã khử định danh, từ điển dữ liệu, mã thống kê.",
          (_y("chia sẻ dữ liệu/mã", CHIA_SE_DU_LIEU),)),
    "7a": (("kinh_phi", "bia"), "bat_buoc", "Nêu nguồn kinh phí và hỗ trợ khác.", (_y("nguồn kinh phí", KINH_PHI),)),
    "7b": (("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Khai xung đột lợi ích của chủ nhiệm và ban chỉ đạo.",
           (_y("xung đột lợi ích", XUNG_DOT),)),
    "8": (("pho_bien",), "bat_buoc", "Nêu kế hoạch phổ biến kết quả tới người tham gia, nhân viên y tế, công chúng.",
          (_y("kênh chuyên môn", r"tạp chí|hội (nghị|thảo)|báo cáo tại|đơn vị|nhân viên y tế"),
           _y("người tham gia/công chúng", PHO_BIEN_NGUOI_THAM_GIA))),
    "9a": (("dat_van_de", "tong_quan"), "bat_buoc",
           "Nêu cơ sở khoa học, tóm tắt nghiên cứu liên quan về cả lợi ích và tác hại của từng can thiệp.",
           (_y("trích dẫn nguồn", TRICH_DAN), _y("lợi ích", r"lợi ích|hiệu quả|cải thiện"),
            _y("tác hại", r"tác hại|nguy cơ|an toàn|bất lợi|tác dụng (phụ|không mong muốn)"))),
    "9b": (("can_thiep", "thiet_ke", "tong_quan"), "bat_buoc", "Giải thích lý do chọn nhóm so sánh.",
           # 04/12/2026: thiết kế bậc thang không có NHÓM — so sánh hai ĐIỀU KIỆN trên cùng cụm (CONSORT-SW 5) ⇒ nhận
           # «điều kiện chứng/can thiệp» là tên đúng của nhóm so sánh, không nới nội dung đòi hỏi
           (_y("lý do chọn nhóm chứng", r"lý do chọn (nhóm |điều kiện )?(chứng|so sánh|đối chứng)|(nhóm chứng|"
                                       r"điều kiện chứng|đối chứng|so sánh).{0,160}"
                                       r"(vì|do|nhằm|là thực hành|cho biết)"),)),
    "10": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục tiêu cụ thể về lợi ích và tác hại.",
           (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE),
            _y("mục tiêu về tác hại/an toàn", r"an toàn|tác hại|biến cố|bất lợi|tác dụng (phụ|không mong muốn)"))),
    "11": (("dao_duc", "quy_trinh", "thiet_ke", "pho_bien"), "bat_buoc",
           "Nêu chi tiết (hoặc kế hoạch) sự tham gia của người bệnh/công chúng vào thiết kế, thực hiện, báo cáo.",
           (_y("sự tham gia của người bệnh/công chúng", PPI),)),
    "12": (("thiet_ke",), "bat_buoc", "Nêu loại thử nghiệm, tỷ lệ phân bổ và khung so sánh (vượt trội/không kém…).",
           (_y("loại thử nghiệm", r"song song|bắt chéo|giai thừa|theo cụm|nhánh"),
            _y("tỷ lệ phân bổ", r"\b\d\s*:\s*\d\b|tỷ lệ (phân bổ|phân nhóm)"),
            _y("khung so sánh", r"vượt trội|không kém|tương đương|thăm dò|superiority|non-inferiority|equivalence"))),
    "13": (("dia_diem", "thiet_ke"), "bat_buoc", "Nêu bối cảnh và địa điểm thực hiện.", (_y("nơi thực hiện", NOI),)),
    "14a": (("doi_tuong",), "bat_buoc", "Nêu tiêu chuẩn chọn và loại người tham gia.",
            (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True), _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI, de_muc=True))),
    "14b": (("doi_tuong", "can_thiep"), "bat_buoc",
            "Nêu tiêu chuẩn chọn cơ sở và người thực hiện can thiệp.",
            (_y("tiêu chuẩn cơ sở/người thực hiện", r"tiêu chuẩn.{0,80}(cơ sở|người thực hiện|điều dưỡng|phẫu thuật "
                                                   r"viên|bác sĩ thực hiện)"),),
            r"phẫu thuật viên|người thực hiện can thiệp|đa trung tâm|nhiều (cơ sở|trung tâm)",
            "can thiệp do người có kỹ năng riêng thực hiện hoặc đa cơ sở"),
    "15a": (("can_thiep",), "bat_buoc",
            "Mô tả can thiệp và nhóm chứng đủ để lặp lại: thực hiện thế nào, khi nào, bởi ai.",
            (_y("nhóm can thiệp", r"nhóm can thiệp|nhánh can thiệp|điều kiện can thiệp"),
             _y("nhóm chứng", r"nhóm (đối )?chứng|nhánh chứng|điều kiện chứng"),
             _y("liều/tần suất/thời gian", r"mỗi (ngày|tuần|tháng)|\d+\s*(lần|tin nhắn|buổi)\s*/|trong \d+ (ngày|tuần|"
                                          r"tháng)|hằng (ngày|tuần)|liều"))),
    "15b": (("can_thiep", "giam_sat", "quy_trinh", "dao_duc"), "bat_buoc",
            "Nêu tiêu chí ngừng hoặc điều chỉnh can thiệp cho từng người tham gia.",
            (_y("tiêu chí ngừng/điều chỉnh", r"(ngừng|dừng|điều chỉnh|rút khỏi)[^|\n]{0,80}\bkhi\b"),)),
    "15c": (("can_thiep",), "bat_buoc", "Nêu chiến lược tăng và cách theo dõi tuân thủ can thiệp.",
            (_y("tuân thủ", r"tuân thủ"),)),
    "15d": (("can_thiep",), "bat_buoc", "Nêu chăm sóc đồng thời được phép hoặc bị cấm.",
            (_y("chăm sóc đồng thời", r"chăm sóc (đồng thời|đi kèm)|điều trị (đi kèm|phối hợp|đồng thời)|được phép|"
                                     r"không cấm|bị cấm"),)),
    "16": (("bien_so", "bang_bien"), "bat_buoc",
           "Nêu kết cục chính và phụ: biến đo, thước đo phân tích, cách tổng hợp, thời điểm.",
           (_y("kết cục chính", r"kết cục chính"), _y("kết cục phụ", r"kết cục phụ"),
            _y("thời điểm đánh giá", r"(tại|sau|ở) (tháng|tuần|ngày|thời điểm)|tháng thứ \d+"))),
    "17": (("bien_so", "giam_sat", "quy_trinh", "dao_duc"), "bat_buoc", "Định nghĩa tác hại và cách đánh giá.",
           (_y("tác hại/biến cố bất lợi", r"biến cố (bất lợi|không mong muốn)|tác dụng (phụ|không mong muốn)|tác hại"),
            _y("cách đánh giá/ghi nhận", r"ghi nhận|đánh giá|theo dõi|thu thập|báo cáo")), None, "", True),
    "18": (("quy_trinh", "cong_cu", "tien_do"), "bat_buoc",
           "Nêu lịch trình tuyển, can thiệp, đánh giá, thăm khám (khuyến nghị có sơ đồ).",
           (_y("lịch trình đánh giá", r"(ban đầu|sàng lọc).{0,120}(tháng|tuần)|lịch (trình|thăm khám|theo dõi)|thời "
                                     r"điểm (thu thập|đánh giá)"),)),
    "19": (("co_mau",), "bat_buoc", "Nêu cách tính cỡ mẫu và mọi giả định.",
           (_y("công thức/phương pháp", CONG_THUC_CO_MAU), _y("tham số có nguồn", THAM_SO_NGUON),
            _y("cỡ mẫu cuối cùng", CO_MAU_CUOI))),
    "20": (("chon_mau", "quy_trinh", "co_mau"), "bat_buoc", "Nêu chiến lược tuyển để đạt cỡ mẫu.",
           (_y("chiến lược tuyển", r"tuyển (liên tiếp|chọn|mộ)|chiến lược tuyển|đạt (đủ )?cỡ mẫu"),)),
    "21a": (("ngau_nhien",), "bat_buoc", "Nêu ai tạo trình tự ngẫu nhiên và bằng phương pháp nào.",
            (_y("phương pháp tạo trình tự", CACH_TAO_TRINH_TU), _y("người tạo", NGUOI_TAO_TRINH_TU))),
    "21b": (("ngau_nhien",), "bat_buoc", "Nêu kiểu ngẫu nhiên hoá (đơn/giới hạn) và yếu tố phân tầng.",
            (_y("kiểu ngẫu nhiên hoá", r"khối|ngẫu nhiên (đơn|giản đơn)|phân tầng|không phân tầng|tối thiểu hoá"),)),
    "22": (("ngau_nhien",), "bat_buoc", "Nêu cơ chế thực hiện và giấu trình tự phân bổ.",
           (_y("giấu phân bổ", GIAU_PHAN_BO),)),
    "23": (("ngau_nhien",), "bat_buoc", "Nêu người tuyển và người phân bổ có tiếp cận trình tự hay không.",
           (_y("kiểm soát tiếp cận trình tự", r"(tiếp cận|biết|giữ) (trình tự|danh sách)|người tuyển.{0,120}(không|"
                                              r"chỉ)|"
                                             r"độc lập (sinh|giữ)"),)),
    "24a": (("ngau_nhien",), "bat_buoc", "Nêu ai được làm mù sau phân bổ (hoặc nêu không làm mù).",
            (_y("làm mù", r"làm mù|che giấu|mù (đơn|đôi)|nhãn mở"),
             _y("đối tượng làm mù", r"người (tham gia|đo|đánh giá)|thống kê viên|người phân tích|bác sĩ"))),
    "24b": (("ngau_nhien", "can_thiep", "sai_so"), "bat_buoc", "Nếu làm mù: nêu cách làm mù và độ tương tự của can "
                                                               "thiệp.",
            (_y("cách làm mù", r"(giống|tương tự) nhau|giả dược|cách làm mù|che (nhãn|mã)|(không|chưa) (tham gia|có "
                               r"mặt)"
                               r".{0,60}(phân bổ|ngẫu nhiên|can thiệp|gửi tin)|tách (biệt|riêng) (vai trò|người)"),),
            LAM_MU, "có làm mù"),
    "24c": (("ngau_nhien", "giam_sat"), "bat_buoc", "Nếu làm mù: nêu hoàn cảnh và quy trình mở mù.",
            (_y("mở mù", r"mở mù|giải mù|phá mù"),), LAM_MU, "có làm mù"),
    "25a": (("cong_cu", "quy_trinh", "quan_ly_dl"), "bat_buoc",
            "Nêu kế hoạch thu thập dữ liệu, biện pháp bảo đảm chất lượng, công cụ và nơi để phiếu thu thập.",
            (_y("biện pháp chất lượng", r"chuẩn hoá|chuẩn hóa|tập huấn|đo (hai|2) lần|đối chiếu|kiểm soát chất lượng"),
             _y("phiếu/công cụ", r"phụ lục|phiếu|công cụ"))),
    "25b": (("quy_trinh", "can_thiep", "cong_cu", "sai_so", "dao_duc"), "bat_buoc",
            "Nêu kế hoạch duy trì người tham gia, theo dõi đầy đủ, kể cả người ngừng can thiệp.",
            (_y("biện pháp duy trì", r"duy trì (người tham gia|theo dõi)|giảm (tỷ lệ )?(mất|bỏ) theo dõi|nhắc (lịch|"
                                     r"hẹn)|"
                                    r"gọi (điện )?nhắc|hỗ trợ (đi lại|chi phí)"),
             _y("theo dõi người ngừng can thiệp", r"(ngừng|rút khỏi|vi phạm|bỏ).{0,120}(vẫn|tiếp tục|sẽ) (được )?(liên "
                                                  r"hệ|"
                                                 r"theo dõi|thu thập)"))),
    "26": (("quan_ly_dl", "cong_cu"), "bat_buoc",
           "Nêu kế hoạch nhập liệu, mã hoá, bảo mật, lưu trữ và biện pháp chất lượng dữ liệu.",
           (_y("nhập liệu/kiểm chất lượng", CHAT_LUONG_DL), _y("bảo mật/lưu trữ", r"bảo mật|lưu (trữ|tại)|mã hoá|mã "
                                                                                  r"hóa"))),
    "27a": (("phan_tich",), "bat_buoc", "Nêu phương pháp thống kê so sánh các nhóm cho kết cục chính và phụ.",
            (_y("phương pháp thống kê", PP_THONG_KE), _y("kết cục chính", r"kết cục chính|phân tích chính"))),
    "27b": (("phan_tich",), "bat_buoc", "Định nghĩa quần thể của từng phân tích (vd theo ý định điều trị).",
            (_y("quần thể phân tích", QUAN_THE_PHAN_TICH),)),
    "27c": (("phan_tich",), "bat_buoc", "Nêu cách xử lý dữ liệu thiếu trong phân tích.",
            (_y("dữ liệu thiếu", DU_LIEU_THIEU), _y("phương pháp xử lý", XU_LY_THIEU)), None, "", True),
    "27d": (("phan_tich", "du_kien_kq"), "bat_buoc", "Nêu phương pháp các phân tích bổ sung (phân nhóm, độ nhạy).",
            (_y("phân tích bổ sung", r"phân tích (độ nhạy|phân nhóm|nhóm nhỏ)"),)),
    "28a": (("giam_sat", "dao_duc", "quan_ly_dl", "nhan_luc"), "bat_buoc",
            "Nêu thành phần, vai trò, tính độc lập của hội đồng giám sát dữ liệu — hoặc giải thích vì sao không cần.",
            (_y("hội đồng giám sát dữ liệu", r"hội đồng (giám sát|theo dõi)|\bDMC\b|\bDSMB\b|ban (giám sát|theo dõi) "
                                             r"(dữ liệu|an toàn)"),
             _y("thành phần/độc lập/lý do không cần", r"độc lập|thành phần|gồm|không (cần|thành lập)|vì"))),
    "28b": (("phan_tich", "giam_sat", "dao_duc"), "bat_buoc", "Nêu phân tích giữa kỳ và quy tắc dừng (hoặc nêu không "
                                                              "có).",
            (_y("giữa kỳ/quy tắc dừng", r"phân tích giữa kỳ|quy tắc dừng|dừng sớm"),)),
    "29": (("giam_sat", "quan_ly_dl", "dao_duc"), "bat_buoc",
           "Nêu tần suất và quy trình giám sát việc thực hiện thử nghiệm (hoặc giải thích nếu không giám sát).",
           (_y("giám sát thực hiện", r"giám sát (việc )?(thực hiện|tuân thủ|chất lượng|thử nghiệm|nghiên cứu)|kiểm tra "
                                    r"(định kỳ|tại chỗ)|monitor|thẩm tra|không (có|thực hiện) giám sát"),
            _y("tần suất/quy trình", r"định kỳ|hằng (tháng|quý|tuần)|mỗi|tần suất|vì")), None, "", True),
    "30": (("dao_duc",), "bat_buoc", "Nêu kế hoạch xin chấp thuận của Hội đồng Đạo đức.", (_y("Hội đồng Đạo "
                                                                                              "đức", HOI_DONG),)),
    "31": (("dao_duc", "quan_ly_dl", "pho_bien"), "bat_buoc",
           "Nêu kế hoạch thông báo các sửa đổi quan trọng của đề cương tới các bên liên quan.",
           (_y("thông báo sửa đổi đề cương", SUA_DOI_DE_CUONG),)),
    "32a": (("dao_duc", "quy_trinh"), "bat_buoc", "Nêu ai lấy đồng thuận và lấy như thế nào.",
            (_y("cách lấy đồng thuận", r"(giải thích|ký) .{0,80}(phiếu|đồng ý|đồng thuận)|phiếu (đồng ý|tình "
                                       r"nguyện)"),)),
    "32b": (("dao_duc",), "bat_buoc", "Nêu đồng thuận bổ sung cho mẫu sinh học/nghiên cứu phụ.",
            (_y("đồng thuận bổ sung", r"đồng (ý|thuận).{0,120}(mẫu|lưu|nghiên cứu (phụ|khác|tương lai))"),),
            r"mẫu sinh học|lưu (trữ )?mẫu|nghiên cứu (phụ|tương lai)", "có mẫu sinh học hoặc nghiên cứu phụ"),
    "33": (("dao_duc", "quan_ly_dl"), "bat_buoc", "Nêu cách thu thập, chia sẻ, lưu giữ thông tin cá nhân để bảo mật.",
           (_y("bảo mật thông tin cá nhân", BAO_MAT), _y("giới hạn truy cập", TRUY_CAP_GIOI_HAN))),
    "34": (("dao_duc",), "bat_buoc", "Nêu chăm sóc sau thử nghiệm và bồi thường khi có tổn hại.",
           (_y("chăm sóc sau thử nghiệm/bồi thường", r"bồi thường|chăm sóc sau (thử nghiệm|nghiên cứu)|bảo hiểm "
                                                     r"(nghiên cứu|"
                                                    r"trách nhiệm)|chi trả.{0,60}(tổn hại|biến cố|điều trị)|(được|sẽ) "
                                                    r"(điều "
                                                    r"trị|xử trí|chăm sóc).{0,60}(miễn phí|không mất phí|do tổn "
                                                    r"hại)"),)),
}

# ═════════════════════════════════════ PRISMA-P 2015 (systematic_review) ═════════════════════════════════════
_PRISMA_P: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu đây là đề cương tổng quan hệ thống.",
           (_y("tổng quan hệ thống trong tiêu đề", r"tổng quan (hệ thống|có hệ thống)|phân tích gộp", de_muc=True),)),
    "1b": (("dau", "bia"), "bat_buoc", "Đề cương cập nhật một tổng quan: nêu rõ.",
           (_y("nêu là bản cập nhật", r"cập nhật"),), r"cập nhật (của |cho )?(một )?tổng quan", "cập nhật tổng quan "
                                                                                                "cũ"),
    "2": (("pho_bien", "dao_duc", "bia"), "bat_buoc", "Nêu cơ quan đăng ký (vd PROSPERO) và số đăng ký.",
          (_y("cơ quan đăng ký", r"PROSPERO|\bOSF\b|INPLASY|đăng ký"), _y("số/kế hoạch đăng ký", DANG_KY_SO))),
    # K7 cấm email/điện thoại trong đề cương nộp ⇒ nhận đơn vị công tác + địa chỉ; email do PI điền ngoài hệ thống.
    "3a": (("bia", "nhan_luc"), "bat_buoc",
           "Nêu tên, đơn vị tác giả; địa chỉ liên hệ (email do PI điền ngoài hệ thống).",
           (_y("tác giả", r"chủ nhiệm|tác giả|nghiên cứu viên"),
            _y("đơn vị/địa chỉ liên hệ", r"địa chỉ|đơn vị (công tác|thực hiện|chủ trì)|cơ quan|trụ sở"))),
    "3b": (("nhan_luc", "bia"), "bat_buoc", "Nêu đóng góp của từng tác giả và người bảo đảm của tổng quan.",
           (_y("đóng góp/phân công", r"đóng góp|" + VAI_TRO_NHOM),
            _y("người bảo đảm", r"bảo đảm|chịu trách nhiệm (chính|chung|toàn bộ)|guarantor"))),
    "4": (("bia", "dao_duc", "pho_bien", "quan_ly_dl"), "bat_buoc",
          "Nêu kế hoạch ghi nhận các sửa đổi quan trọng của đề cương.", (_y("ghi nhận sửa đổi", SUA_DOI_DE_CUONG),)),
    "5a": (("kinh_phi", "bia"), "bat_buoc", "Nêu nguồn kinh phí/hỗ trợ.", (_y("nguồn kinh phí", KINH_PHI),)),
    "5b": (("kinh_phi", "bia"), "bat_buoc", "Nêu tên nhà tài trợ hoặc đơn vị cấp kinh phí.",
           (_y("tên nhà tài trợ/đơn vị", r"nhà tài trợ|đơn vị (cấp|tài trợ|chủ trì)|tự túc|kinh phí (đơn vị|từ|"
                                         r"của)"),)),
    "5c": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu vai trò nhà tài trợ trong xây dựng đề cương.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
    "6": (("dat_van_de", "tong_quan"), "bat_buoc", "Nêu lý do thực hiện tổng quan trong bối cảnh hiểu biết hiện có.",
          (_y("trích dẫn nguồn", TRICH_DAN), _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được)|cần (thiết|"
                                                                      r"có)"))),
    "7": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu câu hỏi của tổng quan theo người tham gia, can thiệp, so sánh, kết "
                                               "cục.",
          (_y("quần thể", r"\bPICO\b|quần thể|người (bệnh|tham gia)|ở người"),
           _y("can thiệp/phơi nhiễm", r"can thiệp|phơi nhiễm|điều trị|thuốc|\bSGLT2"),
           _y("so sánh", r"so (sánh|với)|đối chứng|giả dược|nhóm chứng"),
           _y("kết cục", r"kết cục|tử vong|nhập viện|biến cố"))),
    "8": (("doi_tuong", "chon_nc"), "bat_buoc",
          "Nêu tiêu chuẩn chọn: đặc điểm nghiên cứu (PICO, thiết kế) và đặc điểm báo cáo (năm, ngôn ngữ, tình trạng "
          "xuất "
          "bản).",
          (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True),
           _y("thiết kế nghiên cứu được chọn", r"thử nghiệm|\bRCT\b|thiết kế|loại nghiên cứu"),
           _y("đặc điểm báo cáo", r"ngôn ngữ|năm (xuất bản|công bố)|tình trạng (xuất bản|công bố)|tiếng Anh|"
                                 r"không giới hạn"))),
    "9": (("tim_kiem",), "bat_buoc", "Liệt kê mọi nguồn thông tin dự kiến kèm khoảng thời gian bao phủ.",
          (_y("cơ sở dữ liệu", r"PubMed|MEDLINE|Embase|Cochrane|CENTRAL|Scopus|Web of Science"),
           _y("thời gian bao phủ", r"từ .{0,60}(đến|tới) .{0,30}\d|khởi (đầu|tạo)|từ khi (thành lập|bắt đầu)|không "
                                   r"giới "
                                   r"hạn (thời gian|năm)|thời gian bao phủ"),
           _y("nguồn khác/tài liệu xám", r"tài liệu xám|đăng ký thử nghiệm|ClinicalTrials|ICTRP|liên hệ tác giả|"
                                         r"danh mục tham khảo"))),
    "10": (("tim_kiem", "phu_luc_tim"), "bat_buoc", "Trình bày dự thảo chiến lược tìm cho ít nhất một cơ sở dữ liệu.",
           (_y("câu lệnh tìm", r"\bAND\b|\bOR\b|\[MeSH|\[tiab|\[Mesh|\[pt\]"),)),
    "11a": (("quan_ly_dl", "chon_nc", "tim_kiem"), "bat_buoc", "Nêu cách quản lý hồ sơ và dữ liệu trong tổng quan.",
            (_y("quản lý hồ sơ/dữ liệu", r"EndNote|Zotero|Rayyan|Covidence|ASReview|phần mềm quản lý|quản lý (hồ sơ|"
                                         r"tài "
                                        r"liệu|trích dẫn|dữ liệu)|loại (bản )?trùng"),)),
    "11b": (("chon_nc",), "bat_buoc", "Nêu quy trình chọn nghiên cứu (vd hai người độc lập) qua từng giai đoạn.",
            (_y("người độc lập", r"(hai|2) (người|nghiên cứu viên).{0,60}độc lập|độc lập"),
             _y("các giai đoạn", r"tiêu đề|tóm tắt|toàn văn"))),
    "11c": (("trich_xuat", "phan_tich", "sai_so"), "bat_buoc",
            "Nêu cách trích xuất dữ liệu (thử biểu mẫu, độc lập, lặp đôi) và cách xin dữ liệu từ tác giả.",
            (_y("trích xuất độc lập/lặp đôi", r"độc lập|(hai|2) người|lặp (đôi|lại)|thử (nghiệm )?(biểu mẫu|phiếu)"),
             _y("xin dữ liệu từ tác giả", r"liên hệ (tác giả|nhà nghiên cứu)|xin (thêm )?dữ liệu"))),
    "12": (("trich_xuat", "bien_so", "phan_tich", "bang_bien"), "bat_buoc",
           "Liệt kê và định nghĩa mọi biến cần trích xuất, các giả định định trước.",
           (_y("biến trích xuất", r"(biến|dữ liệu|thông tin) (cần |được )?trích xuất|trích xuất.{0,80}(thiết kế|cỡ mẫu|"
                                  r"đặc điểm|tài trợ)|đặc điểm (các |của )?nghiên cứu.{0,80}(thiết kế|cỡ mẫu|quần thể|"
                                  r"can thiệp)"),)),
    "13": (("bien_so", "trich_xuat"), "bat_buoc", "Liệt kê và định nghĩa kết cục, phân thứ tự ưu tiên kèm lý do.",
           (_y("kết cục chính", r"kết cục chính"), _y("kết cục phụ", r"kết cục phụ"))),
    "14": (("nguy_co",), "bat_buoc",
           "Nêu phương pháp đánh giá nguy cơ sai lệch (mức nghiên cứu/kết cục) và cách dùng trong tổng hợp.",
           (_y("công cụ nguy cơ sai lệch", r"RoB ?2|ROBINS|Newcastle|QUADAS|AMSTAR|nguy cơ sai lệch"),
            _y("dùng trong tổng hợp", r"phân tích độ nhạy|\bGRADE\b|loại (bỏ )?(thử nghiệm|nghiên cứu).{0,40}nguy cơ "
                                      r"sai "
                                     r"lệch|(phân nhóm|theo) (mức )?nguy cơ sai lệch"))),
    "15a": (("tong_hop", "phan_tich"), "bat_buoc", "Nêu tiêu chí quyết định tổng hợp định lượng.",
            (_y("điều kiện gộp", r"(gộp|tổng hợp định lượng|phân tích gộp) (chỉ )?(khi|nếu)|điều kiện (để )?gộp|(đủ|"
                                 r"có) "
                                 r"(tương đồng|đồng nhất) (lâm sàng|về).{0,80}(gộp|phân tích gộp)"),)),
    "15b": (("tong_hop", "phan_tich"), "bat_buoc",
            "Nêu thước đo tổng hợp, phương pháp gộp và cách khảo sát tính nhất quán (vd I²).",
            (_y("thước đo hiệu ứng", r"\bRR\b|\bOR\b|\bHR\b|\bMD\b|\bSMD\b|tỷ số (nguy cơ|chênh|rủi ro)"),
             _y("mô hình gộp", r"hiệu ứng ngẫu nhiên|hiệu ứng cố định|DerSimonian|\bREML\b|Hartung|Mantel"),
             _y("tính không đồng nhất", r"I²|\bI2\b|không đồng nhất|dị biệt|\bτ|tau"))),
    "15c": (("tong_hop", "phan_tich"), "bat_buoc", "Nêu các phân tích bổ sung (độ nhạy, phân nhóm, hồi quy gộp).",
            (_y("phân tích bổ sung", r"phân tích (độ nhạy|phân nhóm|nhóm nhỏ)|hồi quy gộp|meta-regression"),)),
    "15d": (("tong_hop", "phan_tich"), "bat_buoc", "Nêu cách tóm tắt khi không gộp định lượng được.",
            (_y("tổng hợp không định lượng", r"tổng hợp (mô tả|tường thuật|định tính)|\bSWiM\b|không (phù hợp|thể) gộp|"
                                            r"không gộp"),)),
    "16": (("nguy_co", "tong_hop", "phan_tich"), "bat_buoc",
           "Nêu đánh giá sai lệch tổng thể (sai lệch xuất bản, báo cáo chọn lọc).",
           (_y("sai lệch xuất bản/báo cáo chọn lọc", r"sai lệch (xuất bản|công bố)|biểu đồ phễu|funnel|Egger|báo cáo "
                                                     r"chọn "
                                                    r"lọc"),)),
    "17": (("tong_hop", "phan_tich", "nguy_co"), "bat_buoc", "Nêu cách đánh giá độ tin cậy của tập chứng cứ (vd "
                                                             "GRADE).",
           (_y("độ tin cậy tập chứng cứ", r"\bGRADE\b|độ (tin cậy|chắc chắn) (của )?(bằng chứng|chứng cứ)"),)),
}

# ═════════════════════════════════════ STARD 2015 (diagnostic) ═════════════════════════════════════
XET_NGHIEM_DANH_GIA = (r"xét nghiệm (chỉ điểm|được đánh giá|cần đánh giá|đánh giá|đang (được )?đánh giá)|test (chỉ "
                       r"điểm|đánh giá)")
CHUAN_THAM_CHIEU = r"(tiêu )?chuẩn (tham chiếu|vàng)|reference standard"
LY_DO_NGUONG = (r"(ngưỡng|điểm cắt).{0,160}(theo (khuyến cáo|y văn|hướng dẫn)|\[\d+|vì|do|dựa (trên|vào)|được (khuyến "
                r"cáo|"
                r"dùng))|(khuyến cáo|hướng dẫn|y văn).{0,80}(ngưỡng|điểm cắt)")
XAM_LAN = r"sinh thiết|nội soi|chọc (dò|hút)|xâm lấn|thủ thuật|cản quang"
# ── STARD 25: điều kiện «xét nghiệm đánh giá hoặc chuẩn tham chiếu là thủ thuật xâm lấn LÀM TRONG nghiên cứu» ──
# (22/11/2026) Điều kiện cũ = có chữ `XAM_LAN` ở đâu đó ⇒ «sinh thiết» nhắc như lựa chọn đã bỏ («đo đàn hồi gan thay cho
# sinh thiết») hay câu bối cảnh («các nghiên cứu có sinh thiết») cũng kích hoạt mục biến cố bất lợi. Nay chỉ tính khi
# trong CÙNG một mệnh đề, thủ thuật xâm lấn được gắn vào vai trò xét nghiệm của chính nghiên cứu: nhãn «Chuẩn tham
# chiếu: sinh thiết gan…», câu định nghĩa «Chuẩn tham chiếu/Tiêu chuẩn vàng là sinh thiết…», «Nội soi … được dùng làm
# chuẩn tham chiếu». Mệnh đề bác bỏ («cân nhắc», «thay cho», «không dùng»…) và thủ thuật bị phủ định sát bên («không
# xâm lấn», «không cần sinh thiết», «non-invasive», «không cản quang») không kích hoạt. «X là tiêu chuẩn vàng» (câu
# bối cảnh chung) không kích hoạt; «X được dùng làm tiêu chuẩn vàng» thì có.
_XL_THU_THUAT = re.compile(r"sinh thiết|nội soi|chọc (?:dò|hút)|xâm lấn|thủ thuật|cản quang|thông tim|"
                           r"chụp (?:động )?mạch|biops(?:y|ies)|endoscop\w*|invasive|angiograph\w*|"
                           r"catheteri[sz]ation", re.IGNORECASE)
_XL_VAI_TRO_NC = (r"xét nghiệm (?:đánh giá|chỉ điểm|chỉ số|cần đánh giá|được đánh giá)|(?:tiêu )?chuẩn tham chiếu|"
                  r"index test|reference standard")
_XL_VAI_TRO = _XL_VAI_TRO_NC + r"|(?:tiêu )?chuẩn vàng"
_XL_NHAN = re.compile(rf"(?:{_XL_VAI_TRO})\s*[*_]*\s*:", re.IGNORECASE)
_XL_DINH_NGHIA = re.compile(rf"(?:{_XL_VAI_TRO})\b[^:]{{0,60}}?\b(?:là|bằng|dùng|sử dụng|theo|gồm|qua|dựa (?:trên|vào)|"
                            rf"is|was|by)\b", re.IGNORECASE)
_XL_DUNG_LAM = re.compile(rf"^.{{0,80}}?\b(?:(?:được (?:dùng|chọn|sử dụng) )?làm (?:{_XL_VAI_TRO})|"
                          rf"là (?:{_XL_VAI_TRO_NC})|(?:as|was) the (?:{_XL_VAI_TRO_NC}))", re.IGNORECASE)
_XL_BAC_BO = re.compile(r"cân nhắc|xem xét|nhưng (?:không|chưa)|thay (?:cho|vì|thế)|"
                        r"(?:không|chưa) (?:được )?(?:dùng|sử dụng|chọn|thực hiện|làm|áp dụng|tiến hành)|"
                        r"ngoài phạm vi|considered|instead of|rather than|"
                        r"\bnot (?:used|performed|done|chosen)\b", re.IGNORECASE)
_XL_PHU_DINH_GAN = re.compile(r"(?:\bkhông|\bchưa|\bnon-?|\bphi)\s*(?:[\w-]+\s+){0,2}$", re.IGNORECASE)
_XL_MENH_DE = re.compile(r"(?<!\d)\.(?!\d)|[;|\n]")


def xam_lan_trong_nghien_cuu(van: str) -> bool:
    """Điều kiện STARD 25 (§xam_lan_nghien_cuu): xét nghiệm đánh giá hoặc chuẩn tham chiếu của nghiên cứu là thủ thuật
    xâm lấn được làm trong nghiên cứu (chi tiết ở chú thích trên)."""
    for menh_de in _XL_MENH_DE.split(van):
        if not _XL_THU_THUAT.search(menh_de) or _XL_BAC_BO.search(menh_de):
            continue
        for m in _XL_THU_THUAT.finditer(menh_de):
            truoc = menh_de[:m.start()]
            if _XL_PHU_DINH_GAN.search(truoc):
                continue
            if _XL_NHAN.search(truoc) or _XL_DINH_NGHIA.search(truoc) or _XL_DUNG_LAM.search(menh_de[m.start():]):
                return True
    return False


DIEU_KIEN_HAM["xam_lan_nghien_cuu"] = xam_lan_trong_nghien_cuu
XAM_LAN_NGHIEN_CUU = "§xam_lan_nghien_cuu"
_STARD: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề/tóm tắt nêu đây là nghiên cứu độ chính xác chẩn đoán.", ()),
    "2": ((), "bao_cao", "Tóm tắt có cấu trúc bài báo.", ()),
    "3": (("dat_van_de", "tong_quan"), "bat_buoc",
          "Nêu bối cảnh khoa học–lâm sàng, mục đích sử dụng và vai trò lâm sàng của xét nghiệm đánh giá.",
          (_y("trích dẫn nguồn", TRICH_DAN),
           _y("vai trò/mục đích sử dụng xét nghiệm", r"vai trò|(mục đích|vị trí) (sử dụng|của)|sàng lọc|phân loại|thay "
                                                    r"thế|bổ sung|phân tầng"))),
    "4": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục tiêu và giả thuyết (về độ chính xác kỳ vọng).",
          (_y("mục tiêu độ chính xác", r"độ nhạy|độ đặc hiệu|\bAUC\b|giá trị (dự (đoán|báo)|chẩn đoán)|độ chính xác"),
           _y("giả thuyết", r"giả thuyết|kỳ vọng|không thấp hơn|tối thiểu"))),
    "5": (("thiet_ke",), "bat_buoc", "Nêu thu thập dữ liệu được lập kế hoạch trước (tiến cứu) hay sau (hồi cứu).",
          (_y("tiến cứu/hồi cứu", r"tiến cứu|hồi cứu"),)),
    "6": (("doi_tuong",), "bat_buoc", "Nêu tiêu chuẩn chọn và loại.",
          (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True), _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI, de_muc=True))),
    "7": (("doi_tuong", "chon_mau"), "bat_buoc",
          "Nêu căn cứ xác định người đủ tiêu chuẩn (triệu chứng, kết quả trước, sổ đăng ký).",
          (_y("căn cứ xác định", r"triệu chứng|nghi ngờ|được chỉ định|kết quả (xét nghiệm )?trước|sổ đăng ký|danh sách|"
                                 r"đến khám|có chỉ định"),)),
    "8": (("dia_diem", "chon_mau"), "bat_buoc", "Nêu nơi và thời gian xác định người tham gia.",
          (_y("nơi", NOI), _y("thời gian", NGAY))),
    "9": (("chon_mau",), "bat_buoc", "Nêu người tham gia là chuỗi liên tiếp, ngẫu nhiên hay thuận tiện.",
          (_y("kiểu chuỗi", r"liên tiếp|ngẫu nhiên|thuận tiện|toàn bộ"),)),
    "10a": (("xet_nghiem", "cong_cu", "bien_so", "quy_trinh"), "bat_buoc", "Mô tả xét nghiệm đánh giá đủ để lặp lại.",
            (_y("xét nghiệm đánh giá", XET_NGHIEM_DANH_GIA),
             _y("cách thực hiện/tính", r"công thức|tính (theo|bằng|từ)|\bđo\b|thực hiện|máy|bộ (xét nghiệm|thuốc "
                                       r"thử)")),
            None, "", True),
    "10b": (("xet_nghiem", "cong_cu", "bien_so", "quy_trinh"), "bat_buoc", "Mô tả tiêu chuẩn tham chiếu đủ để lặp lại.",
            (_y("tiêu chuẩn tham chiếu", CHUAN_THAM_CHIEU),
             _y("cách thực hiện", r"thực hiện|\bđo\b|sinh thiết|đàn hồi|siêu âm|máy|kỹ thuật")), None, "", True),
    "11": (("xet_nghiem", "thiet_ke", "bien_so", "tong_quan"), "bat_buoc",
           "Nêu lý do chọn tiêu chuẩn tham chiếu (nếu có lựa chọn khác).",
           (_y("lý do chọn chuẩn tham chiếu", r"(tiêu )?chuẩn (tham chiếu|vàng).{0,200}(vì|do|lý do|được (chấp nhận|"
                                              r"khuyến "
                                             r"cáo|dùng rộng rãi)|thay (cho|thế))|lý do chọn"),)),
    "12a": (("xet_nghiem", "bien_so", "phan_tich"), "bat_buoc",
            "Định nghĩa và nêu lý do ngưỡng dương tính của xét nghiệm đánh giá, phân biệt định trước với thăm dò.",
            (_y("ngưỡng/điểm cắt", r"ngưỡng|điểm cắt"),
             _y("định trước hay thăm dò", r"định trước|tiền định|xác định trước|thăm dò|Youden"),
             _y("lý do chọn ngưỡng", LY_DO_NGUONG))),
    "12b": (("xet_nghiem", "bien_so", "phan_tich"), "bat_buoc",
            "Định nghĩa và nêu lý do ngưỡng/phân loại của tiêu chuẩn tham chiếu.",
            (_y("ngưỡng của chuẩn tham chiếu", r"(tiêu )?chuẩn (tham chiếu|vàng).{0,200}(ngưỡng|≥|>|điểm cắt|giai đoạn|"
                                              r"phân độ|\bkPa\b|\bF[0-4]\b)|(ngưỡng|≥|điểm cắt).{0,120}(tiêu )?chuẩn "
                                              r"(tham chiếu|vàng)"),
             _y("lý do chọn ngưỡng", LY_DO_NGUONG))),
    "13a": (("xet_nghiem", "sai_so", "quy_trinh"), "bat_buoc",
            "Nêu người thực hiện/đọc xét nghiệm đánh giá có biết thông tin lâm sàng và kết quả chuẩn tham chiếu không.",
            (_y("làm mù người đọc xét nghiệm đánh giá", r"(người (thực hiện|tính|đọc) |)(xét nghiệm (cần |chỉ điểm|"
                                                        r"được )?đánh"
                                                       r" giá|xét nghiệm chỉ điểm).{0,160}(không biết|che giấu|làm mù|"
                                                       r"trước "
                                                       r"khi có) .{0,60}(tiêu )?chuẩn (tham chiếu|vàng)|(tính|thực "
                                                       r"hiện|đọc)"
                                                       r".{0,80}trước khi (có|biết) kết quả (tiêu )?chuẩn"),)),
    "13b": (("xet_nghiem", "sai_so", "quy_trinh"), "bat_buoc",
            "Nêu người đánh giá chuẩn tham chiếu có biết thông tin lâm sàng và kết quả xét nghiệm đánh giá không.",
            (_y("làm mù người đánh giá chuẩn tham chiếu", r"(tiêu )?chuẩn (tham chiếu|vàng).{0,200}(không biết|che "
                                                          r"giấu|"
                                                          r"làm mù|độc lập)|(không biết|che giấu|làm mù|độc "
                                                          r"lập).{0,200}"
                                                          r"(tiêu )?chuẩn (tham chiếu|vàng)"),)),
    "14": (("phan_tich",), "bat_buoc", "Nêu phương pháp ước lượng/so sánh độ chính xác chẩn đoán.",
           (_y("chỉ số chính xác", r"độ nhạy|độ đặc hiệu|\bAUC\b|giá trị dự (báo|đoán)|tỷ số khả dĩ|\bLR\b"),
            _y("độ chính xác ước lượng", r"khoảng tin cậy|KTC|Wilson|Clopper|DeLong|bootstrap"))),
    "15": (("phan_tich", "xet_nghiem", "du_kien_kq"), "bat_buoc", "Nêu cách xử lý kết quả không xác định.",
           (_y("kết quả không xác định", r"không xác định|không (kết luận|phân loại) được|vùng xám|trung gian|"
                                        r"indeterminate"),)),
    "16": (("phan_tich", "quan_ly_dl"), "bat_buoc", "Nêu cách xử lý dữ liệu thiếu của xét nghiệm đánh giá và chuẩn "
                                                    "tham chiếu.",
           (_y("dữ liệu thiếu", DU_LIEU_THIEU), _y("phương pháp xử lý", XU_LY_THIEU)), None, "", True),
    "17": (("phan_tich",), "bat_buoc", "Nêu phân tích biến thiên độ chính xác, phân biệt định trước với thăm dò.",
           (_y("phân nhóm định trước/thăm dò", r"(nhóm nhỏ|phân nhóm|phân tầng).{0,120}(định trước|tiền định|xác định "
                                               r"trước|"
                                               r"thăm dò)|(định trước|tiền định|thăm dò).{0,120}(nhóm nhỏ|phân "
                                               r"nhóm)"),),
           r"phân (nhóm|tầng)|nhóm nhỏ", "có phân tích phân nhóm"),
    "18": (("co_mau",), "bat_buoc", "Nêu cỡ mẫu dự kiến và cách xác định.",
           (_y("công thức/phương pháp", CONG_THUC_CO_MAU), _y("cỡ mẫu cuối cùng", CO_MAU_CUOI))),
    "19": (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach", "Lên kế hoạch sơ đồ luồng người tham gia.",
           (_y("sơ đồ luồng", SO_DO),)),
    "20": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch bảng đặc điểm nhân khẩu–lâm sàng ban đầu.",
           (_y("bảng đặc điểm", r"Đặc điểm (chung|đối tượng|nền|người tham gia)", de_muc=True),)),
    "21a": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch mô tả phân bố mức độ bệnh ở người có bệnh đích.",
            (_y("phân bố mức độ bệnh", r"mức độ (nặng|bệnh|xơ ho[áa])|giai đoạn|phân độ|\bF[0-4]\b"),)),
    "21b": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch mô tả chẩn đoán khác ở người không có bệnh đích.",
            (_y("chẩn đoán khác", r"chẩn đoán (khác|thay thế)|nguyên nhân khác|bệnh (gan )?khác"),)),
    "22": (("quy_trinh", "xet_nghiem", "doi_tuong"), "bat_buoc",
           "Nêu khoảng thời gian (và can thiệp) cho phép giữa xét nghiệm đánh giá và chuẩn tham chiếu.",
           (_y("khoảng thời gian giữa hai xét nghiệm", r"khoảng (thời gian|cách)|trong (cùng |vòng )?\d+ (ngày|tuần|"
                                                       r"giờ)|"
                                                       r"cùng (ngày|thời điểm|lần|đợt)|không quá \d+|cách nhau"),)),
    "23": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch bảng chéo kết quả xét nghiệm đánh giá với chuẩn tham "
                                                    "chiếu.",
           (_y("bảng chéo", r"bảng (2\s*[x×]\s*2|chéo|tiếp liên|hai chiều)"),)),
    "24": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch trình bày ước lượng độ chính xác kèm khoảng tin cậy.",
           (_y("khoảng tin cậy", r"KTC|khoảng tin cậy|\bCI\b"),)),
    "25": (("du_kien_kq", "dao_duc", "giam_sat"), "ke_hoach",
           "Lên kế hoạch ghi nhận biến cố bất lợi do thực hiện xét nghiệm đánh giá hoặc chuẩn tham chiếu.",
           (_y("biến cố bất lợi", r"biến cố|tai biến|bất lợi|an toàn"),), XAM_LAN_NGHIEN_CUU,
           "xét nghiệm đánh giá hoặc chuẩn tham chiếu là thủ thuật xâm lấn làm trong nghiên cứu"),
    "26": (("han_che", "ban_luan", "sai_so"), "ke_hoach", "Bàn hạn chế: nguồn sai lệch, bất định thống kê, khả năng "
                                                          "suy rộng.",
           (_y("hạn chế/sai lệch", HAN_CHE, de_muc=True), _y("suy rộng", SUY_RONG))),
    "27": (("ban_luan", "han_che", "du_kien_kq"), "ke_hoach", "Bàn ý nghĩa cho thực hành và vai trò lâm sàng của xét "
                                                              "nghiệm.",
           (_y("ý nghĩa thực hành", r"ý nghĩa (thực hành|lâm sàng)|thực hành|vai trò|áp dụng"),)),
    "28": (("pho_bien", "dao_duc", "bia"), "bat_buoc", "Nêu cơ quan và số đăng ký (hoặc kế hoạch đăng ký).",
           (_y("đăng ký", DANG_KY), _y("số/kế hoạch đăng ký", DANG_KY_SO))),
    "29": (("pho_bien", "quan_ly_dl"), "bat_buoc", "Nêu nơi truy cập đề cương đầy đủ.",
           (_y("truy cập đề cương", DE_CUONG_TRUY_CAP),)),
    "30": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
}

# ═════════════════════════════════════ TRIPOD+AI 2024 (prediction) ═════════════════════════════════════
PHAT_TRIEN_MH = r"(xây dựng|phát triển) (một |mới )?(mô hình|thang điểm|công cụ dự báo)"
DANH_GIA_MH_CO_SAN = (r"(kiểm định|đánh giá|thẩm định) (ngoại|bên ngoài|lại)?\s*(mô hình|thang điểm|công cụ).{0,60}"
                      r"(đã có|hiện có|sẵn có|đã công bố|đã được (phát triển|xây dựng))")
_TRIPOD_AI: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề nêu xây dựng/đánh giá mô hình dự báo đa biến, quần thể đích và kết cục.", ()),
    "2": ((), "bao_cao", "Tóm tắt theo TRIPOD+AI for Abstracts.", ()),
    "3a": (("dat_van_de", "tong_quan"), "bat_buoc",
           "Nêu bối cảnh chăm sóc (chẩn đoán hay tiên lượng), lý do xây dựng/đánh giá, dẫn mô hình đã có.",
           (_y("trích dẫn nguồn", TRICH_DAN), _y("chẩn đoán/tiên lượng", r"tiên lượng|chẩn đoán|dự báo"),
            _y("mô hình đã có", r"mô hình (hiện có|đã có|trước|đã công bố)|thang điểm|công cụ (hiện có|sẵn có)"))),
    "3b": (("dat_van_de", "muc_tieu", "doi_tuong", "tong_quan"), "bat_buoc",
           "Nêu quần thể đích và mục đích sử dụng mô hình trong lộ trình chăm sóc, kể cả người dùng dự kiến.",
           (_y("mục đích sử dụng/người dùng", r"người (sử dụng|dùng)|mục đích (sử dụng|của mô hình)|thời điểm (sử dụng|"
                                              r"áp "
                                             r"dụng)|lộ trình (chăm sóc|điều trị)|hỗ trợ (quyết định|phân tầng|bác sĩ)|"
                                             r"để "
                                             r"(bác sĩ|nhân viên y tế|điều dưỡng)"),)),
    "3c": (("dat_van_de", "tong_quan"), "bat_buoc", "Nêu bất bình đẳng sức khoẻ đã biết giữa các nhóm dân số.",
           (_y("bất bình đẳng giữa nhóm", r"bất bình đẳng|công bằng|chênh lệch (giữa|theo)|khác biệt (giữa|theo) (nhóm|"
                                         r"giới|tuổi|vùng)"),)),
    "4": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục tiêu: xây dựng hay đánh giá mô hình (hoặc cả hai).",
          (_y("mục tiêu xây dựng/đánh giá", r"xây dựng|phát triển|kiểm định|đánh giá (hiệu năng|mô hình)"),)),
    "5a": (("cong_cu", "quy_trinh", "doi_tuong", "thiet_ke", "quan_ly_dl"), "bat_buoc",
           "Mô tả nguồn dữ liệu riêng cho tập phát triển và tập đánh giá, lý do chọn và tính đại diện.",
           (_y("nguồn dữ liệu", r"nguồn (dữ liệu|số liệu)|hồ sơ|bệnh án|\bHIS\b|sổ đăng ký|thuần tập"),
            _y("tập phát triển/đánh giá", r"(tập|dữ liệu) (phát triển|huấn luyện|kiểm định|đánh giá)|bootstrap|kiểm "
                                          r"định "
                                         r"(nội|ngoại|chéo)"))),
    "5b": (("dia_diem", "thiet_ke", "doi_tuong"), "bat_buoc", "Nêu mốc thời gian tuyển và kết thúc theo dõi.",
           (_y("mốc ngày", NGAY), _y("tuyển/theo dõi", r"theo dõi|thu thập|tuyển|nhập viện|trích xuất"))),
    "6a": (("dia_diem", "thiet_ke"), "bat_buoc", "Nêu bối cảnh (tuyến chăm sóc), số và vị trí cơ sở.",
           (_y("bối cảnh/cơ sở", NOI),)),
    "6b": (("doi_tuong",), "bat_buoc", "Nêu tiêu chuẩn chọn và loại.",
           (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True), _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI, de_muc=True))),
    "6c": (("doi_tuong", "bien_so", "phan_tich"), "bat_buoc",
           "Nêu điều trị người tham gia nhận và cách xử lý điều trị khi xây dựng/đánh giá mô hình.",
           (_y("điều trị và cách xử lý", r"điều trị.{0,160}(xử lý|tính đến|đưa vào|hiệu chỉnh|không đưa|bỏ qua|biến|"
                                         r"yếu tố"
                                        r" dự báo)"),)),
    "7": (("quan_ly_dl", "phan_tich", "cong_cu"), "bat_buoc",
          "Mô tả tiền xử lý và kiểm tra chất lượng dữ liệu, có tương tự giữa các nhóm/nguồn không.",
          (_y("tiền xử lý/kiểm tra chất lượng", r"tiền xử lý|làm sạch|kiểm (tra )?(chất lượng|logic|phạm vi)|chuẩn hoá|"
                                               r"luật kiểm"),)),
    "8a": (("bien_so", "du_bao"), "bat_buoc",
           "Định nghĩa kết cục dự báo và khoảng thời gian dự báo, cách và thời điểm đánh giá.",
           (_y("kết cục", r"kết cục"), _y("khoảng dự báo", r"(trong|sau) (vòng )?\d+ (ngày|tháng|năm)|khoảng (thời "
                                                           r"gian )?"
                                                          r"dự báo|horizon"),
            _y("cách xác định", r"xác định (bằng|qua|theo|là)|ghi nhận|đánh giá")), None, "", True),
    "8b": (("bien_so", "quy_trinh"), "bat_buoc", "Kết cục cần đánh giá chủ quan: nêu trình độ người đánh giá.",
           (_y("trình độ người đánh giá", r"(bác sĩ|chuyên gia|người đánh giá).{0,80}(chuyên khoa|kinh nghiệm|trình "
                                          r"độ)"),),
           r"hội đồng (thẩm định|xác định) kết cục|đánh giá (chủ quan|lâm sàng) kết cục|adjudicat",
           "kết cục cần đánh giá chủ quan"),
    "8c": (("bien_so", "sai_so", "quy_trinh"), "bat_buoc", "Nêu biện pháp làm mù khi đánh giá kết cục (hoặc nêu "
                                                           "không).",
           (_y("làm mù đánh giá kết cục", r"(không biết|làm mù|che giấu|độc lập|không được (biết|tiếp cận)).{0,160}"
                                          r"(yếu tố dự báo|biến dự báo|kết quả|kết cục)|(không|chưa) (thể )?làm mù"),)),
    "9a": (("du_bao", "bien_so", "phan_tich", "sai_so"), "bat_buoc",
           "Nêu cách chọn yếu tố dự báo ban đầu và mọi bước chọn trước khi dựng mô hình.",
           (_y("căn cứ chọn yếu tố dự báo", r"(chọn|lựa chọn|định trước)[^.;\n]{0,60}(theo|dựa (trên|vào)) (y văn|tổng "
                                            r"quan|mô hình (trước|đã có)|kiến thức|chuyên gia)"),),
           PHAT_TRIEN_MH, "có xây dựng mô hình"),
    "9b": (("du_bao", "bien_so", "bang_bien"), "bat_buoc", "Định nghĩa mọi yếu tố dự báo, cách và thời điểm đo.",
           (_y("yếu tố dự báo", r"yếu tố dự báo|biến dự báo|biến (độc lập|đầu vào)"),
            _y("cách đo/nguồn", r"Nguồn thu thập|đo (bằng|theo)|xét nghiệm|siêu âm|hồ sơ"),
            _y("thời điểm đo", r"(đo|ghi nhận|thu thập|lấy)[^.;\n]{0,80}(tại|lúc|ở|trong) (lần )?(khám tuyển|lúc tuyển|"
                               r"thời điểm (tuyển|ban đầu|vào)|ban đầu|nhập viện)|tại thời điểm (tuyển|ban đầu)"))),
    "9c": (("bien_so", "quy_trinh"), "bat_buoc", "Yếu tố dự báo cần đánh giá chủ quan: nêu trình độ người đánh giá.",
           (_y("trình độ người đánh giá", r"(bác sĩ|chuyên gia|người đánh giá).{0,80}(chuyên khoa|kinh nghiệm|trình "
                                          r"độ)"),),
           r"đọc (phim|hình ảnh)|đánh giá (chủ quan|lâm sàng) (yếu tố|biến)", "yếu tố dự báo cần đánh giá chủ quan"),
    "10": (("co_mau",), "bat_buoc", "Giải thích cách xác định cỡ mẫu (riêng phát triển và đánh giá), chứng minh đủ.",
           (_y("phương pháp cỡ mẫu cho mô hình", r"Riley|\bEPV\b|biến cố (trên|mỗi) (biến|tham số)|pmsampsize|cỡ mẫu "
                                                r"(tối thiểu|cho)|số biến cố"),
            _y("cỡ mẫu cuối cùng", CO_MAU_CUOI))),
    "11": (("phan_tich", "quan_ly_dl"), "bat_buoc", "Mô tả cách xử lý dữ liệu thiếu.",
           (_y("dữ liệu thiếu", DU_LIEU_THIEU), _y("phương pháp xử lý", XU_LY_THIEU)), None, "", True),
    "12a": (("phan_tich",), "bat_buoc", "Mô tả cách dùng dữ liệu (chia tập, bootstrap, kiểm định chéo).",
            (_y("cách dùng dữ liệu", r"(chia|tách) (dữ liệu|tập)|bootstrap|kiểm định chéo|cross-validation|tập (huấn "
                                     r"luyện|phát triển|kiểm định)|kiểm định (nội|ngoại)"),), PHAT_TRIEN_MH,
            "có xây dựng mô hình"),
    "12b": (("phan_tich", "bien_so", "bang_bien"), "bat_buoc",
            "Mô tả cách xử lý yếu tố dự báo trong phân tích (dạng hàm, biến đổi, chuẩn hoá).",
            (_y("dạng hàm/biến đổi", r"dạng (hàm|tuyến tính)|spline|phi tuyến|biến đổi|chuẩn hoá|giữ (nguyên )?(dạng "
                                     r")?liên "
                                     r"tục|phân nhóm|tuyến tính"),), PHAT_TRIEN_MH, "có xây dựng mô hình"),
    "12c": (("phan_tich",), "bat_buoc",
            "Nêu loại mô hình, lý do, các bước dựng mô hình (chọn biến, tinh chỉnh) và phương pháp kiểm định nội.",
            (_y("loại mô hình", r"hồi quy (logistic|Cox|tuyến tính)|LASSO|rừng ngẫu nhiên|học máy|XGBoost"),
             _y("bước dựng/co rút", r"(chọn|lựa chọn) biến|loại (dần|ngược)|co rút|shrinkage|penali|siêu tham số|LASSO|"
                                    r"định trước"),
             _y("kiểm định nội", r"kiểm định nội|bootstrap|kiểm định chéo|cross-validation")), PHAT_TRIEN_MH,
            "có xây dựng mô hình"),
    "12d": (("phan_tich",), "bat_buoc", "Nêu cách đánh giá không đồng nhất của tham số/hiệu năng giữa các cụm (cơ sở).",
            (_y("không đồng nhất giữa cụm", r"không đồng nhất|khác biệt giữa (các )?(cơ sở|trung tâm|bệnh viện)|hiệu "
                                            r"ứng "
                                           r"ngẫu nhiên|internal-external|theo (từng )?(cơ sở|trung tâm)"),),
            r"đa trung tâm|nhiều (cơ sở|bệnh viện|trung tâm)", "dữ liệu nhiều cơ sở"),
    "12e": (("phan_tich",), "bat_buoc",
            "Nêu thước đo và biểu đồ đánh giá hiệu năng: phân biệt, hiệu chuẩn, lợi ích lâm sàng.",
            (_y("phân biệt", r"phân biệt|\bAUC\b|C-statistic|chỉ số C|\bAUROC\b"),
             _y("hiệu chuẩn", r"hiệu chuẩn|calibration|độ dốc hiệu chuẩn"),
             _y("lợi ích lâm sàng", r"lợi ích (lâm sàng|ròng)|đường cong quyết định|decision curve|net benefit|"
                                    r"\bDCA\b"))),
    "12f": (("phan_tich",), "bat_buoc", "Mô tả việc cập nhật mô hình (vd hiệu chuẩn lại) sau đánh giá.",
            (_y("cập nhật mô hình", r"cập nhật mô hình|hiệu chuẩn lại|recalibrat|không cập nhật"),), DANH_GIA_MH_CO_SAN,
            "đánh giá mô hình có sẵn"),
    "12g": (("phan_tich",), "bat_buoc", "Mô tả cách tính dự báo của mô hình khi đánh giá (công thức, mã).",
            (_y("cách tính dự báo", r"công thức|phương trình|hệ số (đã công bố|gốc)|mã (nguồn|"
                                    r"lệnh)"),), DANH_GIA_MH_CO_SAN,
            "đánh giá mô hình có sẵn"),
    "13": (("phan_tich",), "bat_buoc", "Dùng phương pháp xử lý mất cân bằng lớp: nêu lý do, cách và cách hiệu chuẩn "
                                       "lại.",
           (_y("lý do/cách xử lý mất cân bằng", r"mất cân bằng|SMOTE|lấy mẫu (lại|thừa|thiếu)"),),
           r"mất cân bằng (lớp|kết cục)|SMOTE|oversampl|undersampl", "có xử lý mất cân bằng lớp"),
    "14": (("phan_tich", "sai_so"), "bat_buoc", "Mô tả cách tiếp cận tính công bằng của mô hình và lý do.",
           (_y("công bằng của mô hình", r"công bằng|fairness|hiệu năng (theo|giữa|trong) (các )?(nhóm|giới|tuổi)|"
                                        r"(nhóm|giới|tuổi).{0,60}(hiệu năng|hiệu chuẩn|AUC)"),)),
    "15": (("phan_tich", "bien_so"), "bat_buoc", "Nêu đầu ra của mô hình (xác suất, phân loại) và lý do chọn ngưỡng.",
           (_y("đầu ra", r"xác suất|nguy cơ (dự báo|tuyệt đối)|phân loại|nhóm nguy cơ"),
            _y("ngưỡng và lý do", r"ngưỡng.{0,160}(lý do|vì|nhằm|được chọn|dựa)|(lý do|vì|nhằm|dựa).{0,120}ngưỡng|"
                                  r"không "
                                  r"(đặt|chọn) ngưỡng")), PHAT_TRIEN_MH, "có xây dựng mô hình"),
    "16": (("phan_tich", "doi_tuong"), "bat_buoc",
           "Nêu khác biệt giữa dữ liệu phát triển và đánh giá (bối cảnh, tiêu chuẩn, kết cục, yếu tố dự báo).",
           (_y("so sánh tập phát triển–đánh giá", r"khác biệt|so sánh (đặc điểm|phân bố)|tương đồng"),),
           # 22/11/2026: điều kiện chỉ xét MỤC TIÊU — «Bước nghiên cứu tiếp theo: kiểm định bên ngoài…» (TRIPOD+AI
           # 27c) là việc của nghiên cứu SAU, từng làm mục 16 đòi so sánh tập đánh giá mà đề tài không có
           r"@muc_tieu:kiểm định (ngoại|bên ngoài)|tập (kiểm định|đánh giá) (độc lập|bên ngoài)",
           "có dữ liệu đánh giá riêng"),
    "17": (("dao_duc",), "bat_buoc", "Nêu Hội đồng Đạo đức chấp thuận và cách lấy (hoặc miễn) đồng thuận.",
           (_y("Hội đồng Đạo đức", HOI_DONG), _y("đồng thuận/miễn", r"đồng (ý|thuận)|miễn"))),
    "18a": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
            (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
    "18b": (("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Khai xung đột lợi ích.", (_y("xung đột lợi ích", XUNG_DOT),)),
    "18c": (("pho_bien", "quan_ly_dl"), "bat_buoc", "Nêu nơi truy cập đề cương.", (_y("truy cập đề "
                                                                                      "cương", DE_CUONG_TRUY_CAP),)),
    "18d": (("pho_bien", "dao_duc", "bia"), "bat_buoc", "Nêu thông tin đăng ký (cơ quan, số) hoặc nêu không đăng ký.",
            (_y("đăng ký", DANG_KY + r"|không đăng ký"),)),
    "18e": (("pho_bien", "quan_ly_dl"), "bat_buoc", "Nêu khả năng chia sẻ dữ liệu nghiên cứu.",
            (_y("chia sẻ dữ liệu", CHIA_SE_DU_LIEU),)),
    "18f": (("pho_bien", "quan_ly_dl", "phan_tich"), "bat_buoc", "Nêu khả năng chia sẻ mã phân tích.",
            (_y("chia sẻ mã", CHIA_SE_MA),)),
    "19": (("dao_duc", "quy_trinh", "thiet_ke", "pho_bien"), "bat_buoc",
           "Nêu sự tham gia của người bệnh/công chúng (hoặc nêu không có).", (_y("sự tham gia của người bệnh", PPI),)),
    "20a": (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach", "Lên kế hoạch sơ đồ luồng người tham gia, số có/không "
                                                                 "kết cục.",
            (_y("sơ đồ luồng", SO_DO),)),
    "20b": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch mô tả đặc điểm chung, theo từng nguồn dữ liệu.",
            (_y("bảng đặc điểm", r"Đặc điểm (chung|đối tượng|nền|người tham gia)", de_muc=True),)),
    "20c": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch so sánh phân bố yếu tố dự báo giữa tập đánh giá và "
                                                     "phát triển.",
            (_y("so sánh phân bố", r"so sánh (phân bố|đặc điểm)"),), DANH_GIA_MH_CO_SAN, "đánh giá mô hình có sẵn"),
    "21": (("du_kien_kq", "phan_tich", "co_mau"), "ke_hoach", "Lên kế hoạch báo cáo số người và số biến cố của từng "
                                                              "phân tích.",
           (_y("số biến cố", r"số (biến cố|sự kiện)|số (người|đối tượng).{0,60}(biến cố|kết cục)|biến cố \(n\s*="),)),
    "22": (("du_kien_kq", "pho_bien", "phan_tich"), "ke_hoach", "Lên kế hoạch công bố đầy đủ mô hình (công thức, mã).",
           (_y("công bố mô hình", r"(công bố|trình bày|báo cáo) (đầy đủ )?(mô hình|công thức|hệ số|phương trình)|hệ số "
                                  r"(hồi quy|chặn)|phương trình"),), PHAT_TRIEN_MH, "có xây dựng mô hình"),
    "23a": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo hiệu năng kèm khoảng tin cậy, cả theo nhóm "
                                                     "then chốt.",
            (_y("khoảng tin cậy", r"KTC|khoảng tin cậy|\bCI\b"),
             _y("theo nhóm then chốt", r"(theo|trong) (các )?(nhóm|phân nhóm|giới|tuổi)|phân nhóm|nhóm nhỏ"))),
    "23b": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo không đồng nhất hiệu năng giữa các cụm.",
            (_y("không đồng nhất giữa cụm", r"không đồng nhất|giữa (các )?(cơ sở|trung tâm)"),),
            r"đa trung tâm|nhiều (cơ sở|bệnh viện|trung tâm)", "dữ liệu nhiều cơ sở"),
    "24": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo kết quả cập nhật mô hình.",
           (_y("kết quả cập nhật", r"cập nhật|hiệu chuẩn lại"),), DANH_GIA_MH_CO_SAN, "đánh giá mô hình có sẵn"),
    "25": (("ban_luan", "du_kien_kq"), "ke_hoach", "Lên kế hoạch diễn giải kết quả chính, kể cả tính công bằng.",
           (_y("diễn giải", r"diễn giải|bàn luận|ý nghĩa"),)),
    "26": (("han_che",), "ke_hoach", "Bàn hạn chế (mẫu không đại diện, cỡ mẫu, quá khớp, thiếu dữ liệu).",
           (_y("hạn chế", r"hạn chế", de_muc=True),
            _y("hạn chế đặc thù mô hình", r"quá khớp|overfitting|không đại diện|cỡ mẫu|kiểm định (ngoại|ngoài|bên "
                                          r"ngoài)|"
                                         r"một (cơ sở|trung tâm)"))),
    "27a": (("ban_luan", "han_che", "du_kien_kq", "phan_tich"), "ke_hoach",
            "Nêu cách xử lý dữ liệu đầu vào kém chất lượng/không có khi áp dụng mô hình.",
            (_y("dữ liệu đầu vào khi áp dụng", r"(thiếu|không có) (giá trị|dữ liệu)( đầu vào)?.{0,80}(áp dụng|sử dụng) "
                                               r"mô "
                                               r"hình|khi (áp dụng|sử dụng) mô hình"),), PHAT_TRIEN_MH, "có xây dựng "
                                                                                                        "mô hình"),
    "27b": (("ban_luan", "han_che", "du_kien_kq"), "ke_hoach",
            "Nêu người dùng có cần thao tác với dữ liệu đầu vào và trình độ cần có.",
            (_y("tương tác của người dùng", r"người (dùng|sử dụng).{0,100}(nhập|thao tác|kỹ năng|chuyên môn|trình "
                                            r"độ)"),),
            PHAT_TRIEN_MH, "có xây dựng mô hình"),
    "27c": (("ban_luan", "han_che", "du_kien_kq"), "ke_hoach", "Nêu bước nghiên cứu tiếp theo về khả năng áp dụng, suy "
                                                               "rộng.",
            (_y("nghiên cứu tiếp theo", r"nghiên cứu (tiếp theo|trong tương lai|tiếp)|kiểm định (ngoại|bên ngoài)|"
                                        r"hướng "
                                        r"(nghiên cứu )?tiếp"),)),
}

# ═════════════════════════════════════ COREQ 2007 (qualitative — chỉ cảnh báo) ═════════════════════════════════════
_COREQ_CHU_DE = {
    "1": "Interviewer/facilitator", "2": "Credentials", "3": "Occupation", "4": "Gender",
    "5": "Experience and training", "6": "Relationship established", "7": "Participant knowledge of the interviewer",
    "8": "Interviewer characteristics", "9": "Methodological orientation and theory", "10": "Sampling",
    "11": "Method of approach", "12": "Sample size", "13": "Non-participation", "14": "Setting of data collection",
    "15": "Presence of non-participants", "16": "Description of sample", "17": "Interview guide",
    "18": "Repeat interviews", "19": "Audio/visual recording", "20": "Field notes", "21": "Duration",
    "22": "Data saturation", "23": "Transcripts returned", "24": "Number of data coders",
    "25": "Description of the coding tree", "26": "Derivation of themes", "27": "Software", "28": "Participant "
                                                                                                  "checking",
    "29": "Quotations presented", "30": "Data and findings consistent", "31": "Clarity of major themes",
    "32": "Clarity of minor themes",
}
NGUOI_PHONG_VAN = (r"(chủ nhiệm|nghiên cứu viên|tác giả|điều dưỡng|bác sĩ|thành viên)[^.;\n]{0,60}(trực tiếp )?(phỏng "
                   r"vấn|"
                   r"điều phối)|(phỏng vấn|điều phối) (do|bởi) ")
_COREQ: Dict[str, tuple] = {
    "1": (("nhom_nc", "tiep_can", "quy_trinh", "cong_cu", "nhan_luc", "sai_so"), "bat_buoc",
          "Nêu ai trực tiếp phỏng vấn/điều phối nhóm.", (_y("người phỏng vấn", NGUOI_PHONG_VAN),)),
    "2": (("nhom_nc", "nhan_luc", "bia"), "bat_buoc", "Nêu bằng cấp/chức danh của người nghiên cứu.",
          (_y("bằng cấp/chức danh", r"\b(BS|ThS|TS|CKI|CKII|PGS|GS)\b\.?|Bác sĩ|Thạc sĩ|Tiến sĩ|chuyên khoa|cử nhân|"
                                    r"điều dưỡng"),)),
    "3": (("nhom_nc", "nhan_luc", "sai_so", "bia"), "bat_buoc", "Nêu công việc của người phỏng vấn khi làm nghiên cứu.",
          (_y("công việc người phỏng vấn", r"(người phỏng vấn|điều tra viên|nghiên cứu viên).{0,120}(là|không phải) "
                                           r"(bác sĩ|điều dưỡng|nhân viên|cán bộ)"),)),
    "4": (("nhom_nc", "nhan_luc"), "ke_hoach", "Lên kế hoạch nêu giới của người phỏng vấn.",
          (_y("giới người phỏng vấn", r"(người phỏng vấn|điều tra viên).{0,80}(nam|nữ|giới)"),)),
    "5": (("nhom_nc", "nhan_luc", "quy_trinh", "sai_so"), "bat_buoc", "Nêu kinh nghiệm và đào tạo của người phỏng vấn.",
          (_y("kinh nghiệm/đào tạo", r"kinh nghiệm|được (đào tạo|tập huấn)|tập huấn"),)),
    "6": (("nhom_nc", "sai_so", "dao_duc"), "bat_buoc", "Nêu quan hệ có trước giữa người phỏng vấn và người tham gia.",
          (_y("quan hệ có trước", r"quan hệ|không phải bác sĩ điều trị|không (trực tiếp )?điều trị|không quen biết"),)),
    "7": (("nhom_nc", "dao_duc", "quy_trinh", "phieu"), "bat_buoc",
          "Nêu người tham gia được biết gì về người phỏng vấn và mục đích nghiên cứu.",
          (_y("người tham gia biết về người phỏng vấn/mục đích", r"giới thiệu (người phỏng vấn|bản thân|nhóm nghiên "
                                                                 r"cứu)"
                                                                 r"|được (giải thích|thông báo).{0,120}mục đích"),)),
    "8": (("nhom_nc", "sai_so"), "bat_buoc",
          "Nêu đặc điểm được báo cáo về người phỏng vấn: thiên kiến, giả định, lý do và mối quan tâm với chủ đề.",
          (_y("phản tư/thiên kiến", r"phản tư|thiên kiến|giả định|định kiến|ảnh hưởng của người phỏng vấn|"
                                    r"mối quan tâm (với|đến) (chủ đề|đề tài)"),)),
    "9": (("thiet_ke", "tiep_can"), "bat_buoc", "Nêu định hướng phương pháp luận và lý thuyết nền.",
          (_y("định hướng phương pháp luận", r"hiện tượng học|lý thuyết (nền|cơ sở)|grounded|phân tích (chủ đề|nội "
                                             r"dung)|"
                                             r"dân tộc học|nghiên cứu trường hợp|thematic"),)),
    "10": (("chon_mau",), "bat_buoc", "Mô tả cách chọn người tham gia.",
           (_y("cách chọn mẫu", r"có chủ đích|chủ định|quả bóng tuyết|thuận tiện|liên tiếp|lý thuyết|đa dạng"),)),
    "11": (("chon_mau", "quy_trinh", "tiep_can"), "bat_buoc", "Mô tả cách tiếp cận người tham gia (trực tiếp, điện "
                                                              "thoại…).",
           (_y("cách tiếp cận người tham gia", r"(mời|tiếp cận|liên hệ).{0,80}(trực tiếp|điện thoại|thư|email|qua|tại)|"
                                               r"giới thiệu (bởi|qua)"),)),
    "12": (("co_mau",), "bat_buoc", "Nêu số người tham gia dự kiến.", (_y("số người tham gia", CO_MAU_CUOI),)),
    "13": (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach", "Lên kế hoạch ghi số người từ chối/rút lui và lý do.",
           (_y("từ chối/rút lui và lý do", r"(từ chối|rút lui|không tham gia).{0,80}lý do|lý do (từ chối|rút lui)"),)),
    "14": (("dia_diem", "tiep_can", "quy_trinh"), "bat_buoc", "Nêu nơi thu thập dữ liệu.",
           (_y("nơi phỏng vấn", r"(phòng|tại|nơi) (riêng|yên tĩnh|khám|nhà|làm việc)|tại (phòng khám|khoa|nhà|bệnh "
                                r"viện|nơi làm việc)|" + NOI),)),
    "15": (("tiep_can", "quy_trinh", "dao_duc"), "bat_buoc", "Nêu có người khác có mặt khi thu thập dữ liệu không.",
           (_y("người khác có mặt", r"(có|không có) (người )?(khác|thân|người nhà) (có mặt|tham dự)|riêng (tư|biệt)|"
                                    r"chỉ có "
                                    r"người (phỏng vấn|tham gia)"),)),
    "16": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch mô tả đặc điểm mẫu.",
           (_y("đặc điểm mẫu", r"Đặc điểm (người tham gia|chung|đối tượng)", de_muc=True),)),
    "17": (("cong_cu", "phieu", "tiep_can"), "bat_buoc", "Cung cấp bộ hướng dẫn phỏng vấn và nêu đã thử trước chưa.",
           (_y("bộ hướng dẫn phỏng vấn", r"hướng dẫn phỏng vấn|bộ câu hỏi (phỏng vấn|hướng dẫn)|câu hỏi gợi mở"),
            _y("thử trước", r"thử (nghiệm|bộ câu hỏi|trước)|pilot|chạy thử"))),
    "18": (("tiep_can", "cong_cu", "quy_trinh"), "bat_buoc", "Nêu có phỏng vấn lặp lại không, bao nhiêu lần.",
           (_y("phỏng vấn lặp lại", r"phỏng vấn (lại|lặp|lần (hai|2))|một (cuộc|lần) phỏng vấn|không phỏng vấn lại"),)),
    "19": (("tiep_can", "cong_cu", "quy_trinh"), "bat_buoc", "Nêu có ghi âm/ghi hình không.",
           (_y("ghi âm/ghi hình", r"ghi (âm|hình)"),)),
    "20": (("tiep_can", "cong_cu", "quy_trinh"), "bat_buoc", "Nêu có ghi chép thực địa không.",
           (_y("ghi chép thực địa", r"ghi chép (thực địa|hiện trường)|nhật ký (thực địa|phỏng vấn)|field note"),)),
    "21": (("tiep_can", "cong_cu", "quy_trinh"), "bat_buoc", "Nêu thời lượng phỏng vấn/thảo luận.",
           (_y("thời lượng", r"\d+\s*[–-]?\s*\d*\s*phút|thời lượng"),)),
    "22": (("co_mau", "tiep_can", "phan_tich"), "bat_buoc", "Nêu tiêu chí bão hoà dữ liệu.",
           (_y("bão hoà dữ liệu", r"bão ho[àa]"),)),
    "23": (("tiep_can", "phan_tich", "dao_duc", "sai_so"), "bat_buoc", "Nêu có gửi lại bản gỡ băng cho người tham gia "
                                                                       "không.",
           (_y("gửi lại bản gỡ băng", r"(gửi|trả) lại (bản|nội dung) (gỡ băng|ghi chép)|người tham gia (xem|đọc) lại "
                                      r"bản|"
                                     r"không gửi lại"),)),
    "24": (("phan_tich",), "bat_buoc", "Nêu số người mã hoá dữ liệu.",
           (_y("số người mã hoá", r"(\d+|hai|ba|một) người mã ho[áa]|mã ho[áa] (độc lập|song song)"),)),
    "25": (("phan_tich",), "bat_buoc", "Nêu có mô tả cây mã hoá/bộ mã không.",
           (_y("cây mã/bộ mã", r"cây mã|bộ mã|codebook|khung mã"),)),
    "26": (("phan_tich", "tiep_can"), "bat_buoc", "Nêu chủ đề xác định trước hay rút ra từ dữ liệu.",
           (_y("cách hình thành chủ đề", r"rút ra từ dữ liệu|quy nạp|diễn dịch|xác định trước|mở mã|inductive|"
                                         r"deductive"),)),
    "27": (("phan_tich", "quan_ly_dl"), "bat_buoc", "Nêu phần mềm quản lý dữ liệu (nếu có).",
           (_y("phần mềm", r"phần mềm|NVivo|ATLAS|MAXQDA|bảng tính|không dùng phần mềm"),)),
    "28": (("phan_tich", "sai_so", "tiep_can"), "bat_buoc", "Nêu người tham gia có phản hồi kết quả phân tích không.",
           (_y("kiểm tra với người tham gia", r"kiểm tra lại với người tham gia|member check|người tham gia (phản hồi|"
                                              r"góp ý)"),)),
    "29": (("phan_tich", "du_kien_kq"), "ke_hoach", "Lên kế hoạch trích lời người tham gia minh hoạ chủ đề, có định "
                                                    "danh mã.",
           (_y("trích dẫn minh hoạ", r"trích (dẫn|lời)"),)),
    "30": ((), "bao_cao", "Dữ liệu trình bày nhất quán với phát hiện.", ()),
    "31": ((), "bao_cao", "Chủ đề chính trình bày rõ.", ()),
    "32": ((), "bao_cao", "Mô tả trường hợp khác biệt/chủ đề phụ.", ()),
}

# ═════════════════════════════════════ SRQR 2014 (qualitative — chỉ cảnh báo) ═════════════════════════════════════
_SRQR_CHU_DE = {
    "S1": "Title", "S2": "Abstract", "S3": "Problem formulation", "S4": "Purpose or research question",
    "S5": "Qualitative approach and research paradigm", "S6": "Researcher characteristics and reflexivity",
    "S7": "Context", "S8": "Sampling strategy", "S9": "Ethical issues pertaining to human subjects",
    "S10": "Data collection methods", "S11": "Data collection instruments and technologies", "S12": "Units of study",
    "S13": "Data processing", "S14": "Data analysis", "S15": "Techniques to enhance trustworthiness",
    "S16": "Synthesis and interpretation", "S17": "Links to empirical data",
    "S18": "Integration with prior work, implications, transferability, and contribution(s) to the field",
    "S19": "Limitations", "S20": "Conflicts of interest", "S21": "Funding",
}
_SRQR: Dict[str, tuple] = {
    "S1": ((), "bao_cao", "Tiêu đề nêu bản chất, chủ đề; nên nêu là nghiên cứu định tính.", ()),
    "S2": ((), "bao_cao", "Tóm tắt theo khuôn của tạp chí.", ()),
    "S3": (("dat_van_de", "tong_quan"), "bat_buoc", "Mô tả vấn đề và tầm quan trọng, kèm lý thuyết/nghiên cứu liên "
                                                    "quan.",
           (_y("trích dẫn nguồn", TRICH_DAN), _y("tầm quan trọng/khoảng trống", r"khoảng trống|chưa (có|thấy|được)|"
                                                                             r"cần (thiết|có)|quan trọng"))),
    "S4": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục đích và câu hỏi nghiên cứu cụ thể.",
           (_y("mục tiêu/câu hỏi", MUC_TIEU_CU_THE + r"|câu hỏi nghiên cứu"),)),
    "S5": (("thiet_ke", "tiep_can"), "bat_buoc", "Nêu cách tiếp cận định tính, hệ hình nghiên cứu và lý do chọn.",
           (_y("cách tiếp cận", r"hiện tượng học|lý thuyết (nền|cơ sở)|grounded|phân tích (chủ đề|nội dung)|dân tộc "
                                r"học|"
                                r"nghiên cứu trường hợp|thematic"),
            _y("hệ hình/lý do", r"hệ hình|kiến tạo|diễn giải|hậu thực chứng|lý do|phù hợp (với|để)|nhằm"))),
    "S6": (("nhom_nc", "sai_so", "nhan_luc"), "bat_buoc",
           "Mô tả đặc điểm người nghiên cứu có thể ảnh hưởng (trình độ, quan hệ, giả định) và cách xử lý (phản tư).",
           (_y("phản tư/quan hệ", r"phản tư|quan hệ|giả định|không phải bác sĩ điều trị|ảnh hưởng của người phỏng "
                                  r"vấn"),)),
    "S7": (("dia_diem", "tiep_can"), "bat_buoc", "Mô tả bối cảnh/địa điểm và yếu tố bối cảnh nổi bật.",
           (_y("bối cảnh", NOI),)),
    "S8": (("chon_mau", "co_mau"), "bat_buoc", "Giải thích cách, lý do chọn người tham gia và tiêu chí dừng chọn mẫu.",
           (_y("cách chọn mẫu", r"có chủ đích|chủ định|quả bóng tuyết|lý thuyết|đa dạng"),
            _y("tiêu chí dừng", r"bão ho[àa]|dừng"))),
    "S9": (("dao_duc",), "bat_buoc", "Ghi chấp thuận đạo đức, đồng thuận và vấn đề bảo mật.",
           (_y("Hội đồng Đạo đức", HOI_DONG), _y("đồng thuận", DONG_Y), _y("bảo mật", BAO_MAT))),
    "S10": (("tiep_can", "quy_trinh", "cong_cu"), "bat_buoc",
            "Mô tả loại dữ liệu, quy trình thu thập (mốc thời gian, tính lặp, phối hợp nguồn) và lý do.",
            (_y("phương pháp thu thập", r"phỏng vấn|thảo luận nhóm|quan sát|nhóm tiêu điểm"),
             _y("mốc/trình tự", NGAY + r"|song song|lặp|đồng thời"))),
    "S11": (("cong_cu", "tiep_can", "phieu"), "bat_buoc", "Mô tả công cụ (hướng dẫn phỏng vấn) và thiết bị (máy ghi "
                                                          "âm); công cụ có thay đổi trong quá trình nghiên cứu không.",
            (_y("hướng dẫn phỏng vấn", r"hướng dẫn phỏng vấn|bộ câu hỏi"), _y("thiết bị ghi", r"ghi (âm|hình)|máy "
                                                                                              r"ghi"))),
    "S12": (("co_mau", "du_kien_kq", "doi_tuong"), "bat_buoc", "Nêu số và đặc điểm người tham gia (có thể ở Kết quả).",
            (_y("số người tham gia", CO_MAU_CUOI),)),
    "S13": (("phan_tich", "quan_ly_dl", "tiep_can"), "bat_buoc",
            "Mô tả xử lý dữ liệu: gỡ băng, nhập liệu, quản lý–bảo mật, kiểm toàn vẹn, khử định danh trích đoạn.",
            (_y("gỡ băng", r"gỡ băng|phiên âm|chép lời"), _y("bảo mật/khử định danh", BAO_MAT))),
    "S14": (("phan_tich",), "bat_buoc", "Mô tả quá trình phân tích, ai tham gia, gắn với cách tiếp cận.",
            (_y("quá trình phân tích", r"mã ho[áa]|phân tích chủ đề|chủ đề"), _y("người phân tích", r"(\d+|hai|ba) "
                                                                                                    r"người|"
                                                                              r"độc lập|người thứ ba"))),
    "S15": (("phan_tich", "sai_so"), "bat_buoc", "Nêu kỹ thuật tăng độ tin cậy (kiểm với người tham gia, vết kiểm "
                                                 "toán…).",
            (_y("kỹ thuật tăng độ tin cậy", r"member check|kiểm tra lại với người tham gia|audit trail|vết kiểm toán|"
                                            r"nhật ký|phối hợp (nguồn|dữ liệu)|triangulation|credibility|"
                                            r"độ tin cậy của kết quả"),)),
    "S16": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch trình bày phát hiện chính (chủ đề, mô hình).",
            (_y("phát hiện chính", r"chủ đề"),)),
    "S17": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch dẫn chứng (trích lời, ghi chép) cho phát hiện.",
            (_y("dẫn chứng", r"trích (dẫn|lời)|ghi chép"),)),
    "S18": (("phan_tich", "ban_luan", "han_che"), "ke_hoach",
            "Lên kế hoạch liên hệ phát hiện với nghiên cứu trước, phạm vi chuyển giao và đóng góp.",
            (_y("chuyển giao/đóng góp", r"chuyển giao|transferab|đóng góp|so sánh với (nghiên cứu|y văn)|mô tả dày"),)),
    "S19": (("han_che",), "ke_hoach", "Bàn độ tin cậy và hạn chế của phát hiện.",
            (_y("hạn chế", r"hạn chế", de_muc=True),)),
    "S20": (("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Nêu nguồn ảnh hưởng tiềm tàng và cách quản lý (xung đột lợi "
                                                        "ích).",
            (_y("xung đột lợi ích", XUNG_DOT),)),
    "S21": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
            (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
}

# ═══════════════════════════════ GRAMMS 2008 (mixed_methods hoặc có cấu phần hỗn hợp) ═══════════════════════════════
_GRAMMS_CHU_DE = {"1": "Justification for mixed methods", "2": "Design: purpose, priority, sequence",
                  "3": "Each method: sampling, data collection, analysis", "4": "Integration: where, how, who",
                  "5": "Limitations of one method associated with the presence of the other",
                  "6": "Insights gained from mixing or integrating methods"}
_GRAMMS: Dict[str, tuple] = {
    "1": (("thiet_ke", "tong_quan", "tiep_can"), "bat_buoc", "Giải thích vì sao dùng phương pháp hỗn hợp.",
          (_y("lý do dùng hỗn hợp", r"(hỗn hợp|định tính).{0,200}(nhằm|để|vì|giải thích|bổ sung|hiểu)"),)),
    "2": (("thiet_ke", "tiep_can"), "bat_buoc", "Mô tả thiết kế: mục đích, mức ưu tiên và trình tự các phương pháp.",
          (_y("trình tự", r"song song|tuần tự|đồng thời|sau (khi|đó)|hội tụ|giải thích tuần tự|khám phá tuần tự|lồng "
                          r"ghép"),
           _y("mức ưu tiên/mục đích", r"ưu tiên|chính|phụ|bổ sung|giải thích|lồng"))),
    "3": (("chon_mau", "tiep_can", "phan_tich", "cong_cu"), "bat_buoc",
          "Mô tả từng phương pháp (định lượng, định tính): chọn mẫu, thu thập, phân tích.",
          (_y("cấu phần định tính", DINH_TINH_CP), _y("cấu phần định lượng", DINH_LUONG_CP))),
    "4": (("phan_tich", "tiep_can", "thiet_ke"), "bat_buoc", "Nêu tích hợp diễn ra ở đâu, bằng cách nào, ai thực hiện.",
          (_y("tích hợp", r"tích hợp|kết hợp (kết quả|dữ liệu)|đối chiếu (kết quả|hai)|ma trận (kết hợp|tích hợp)|"
                          r"joint display"),)),
    "5": (("han_che",), "ke_hoach", "Nêu hạn chế của một phương pháp phát sinh do có mặt phương pháp kia.",
          (_y("hạn chế do kết hợp", r"hạn chế.{0,200}(định tính|định lượng|kết hợp|hỗn hợp)"),)),
    "6": (("ban_luan", "du_kien_kq", "han_che"), "ke_hoach", "Nêu hiểu biết thu được nhờ kết hợp phương pháp.",
          (_y("hiểu biết từ kết hợp", r"(kết hợp|tích hợp|hỗn hợp).{0,160}(giúp|làm rõ|giải thích|bổ sung|hiểu)"),)),
}

# ═════════════════════════════════════ SQUIRE 2.0 (quality_improvement) ═════════════════════════════════════
_SQUIRE: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề nêu đây là sáng kiến cải tiến chăm sóc.", ()),
    "2a": ((), "bao_cao", "Tóm tắt đủ để tra cứu và lập chỉ mục.", ()),
    "2b": ((), "bao_cao", "Tóm tắt toàn bộ thông tin then chốt.", ()),
    "3": (("dat_van_de",), "bat_buoc", "Mô tả bản chất và tầm quan trọng của vấn đề tại chỗ.",
          (_y("vấn đề tại chỗ", r"tại (đơn vị|khoa|bệnh viện|phòng khám)|của đơn vị|tại cơ sở"),
           _y("tầm quan trọng", r"tầm quan trọng|gánh nặng|hậu quả|ảnh hưởng|chi phí|\d+[,.]?\d*\s*%"))),
    "4": (("dat_van_de", "tong_quan"), "bat_buoc", "Tóm tắt hiểu biết hiện có, nghiên cứu trước liên quan.",
          (_y("trích dẫn nguồn", TRICH_DAN),)),
    "5": (("tong_quan", "dat_van_de"), "bat_buoc", "Nêu khung/mô hình/lý thuyết giải thích vấn đề và lý do can thiệp "
                                                   "có hiệu quả.",
          (_y("khung lý thuyết", r"khung (lý thuyết|khái niệm)|mô hình (PDSA|logic|cải tiến)|lý thuyết|PDSA"),
           _y("lý do kỳ vọng can thiệp có hiệu quả", r"(kỳ vọng|giả định|lý do|vì sao|cơ chế)[^.]{0,160}(hiệu quả|cải "
                                                     r"thiện|giảm|tăng)|(được kỳ vọng|dự kiến) (sẽ )?(cải thiện|giảm|"
                                                     r"tăng)"))),
    "6": (("muc_tieu",), "bat_buoc", "Nêu mục đích của dự án.", (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE),)),
    "7": (("dia_diem", "thiet_ke"), "bat_buoc", "Nêu yếu tố bối cảnh quan trọng lúc bắt đầu can thiệp.",
          (_y("bối cảnh", NOI),)),
    "8a": (("can_thiep",), "bat_buoc", "Mô tả can thiệp đủ chi tiết để người khác lặp lại.",
           (_y("mô tả can thiệp", r"can thiệp|cải tiến|sáng kiến"),)),
    "8b": (("nhan_luc", "can_thiep"), "bat_buoc", "Nêu thành phần đội thực hiện.", (_y("đội thực hiện", r"nhóm|đội|"
                                                                                                        r"thành "
                                                                                                        r"viên"),)),
    "9a": (("thiet_ke", "phan_tich"), "bat_buoc", "Nêu cách đánh giá tác động của can thiệp.",
           (_y("cách đánh giá tác động", r"trước[\s–-]*sau|chuỗi thời gian|biểu đồ (kiểm soát|chạy)|run chart|SPC|so "
                                        r"sánh"),)),
    "9b": (("thiet_ke", "phan_tich", "sai_so"), "bat_buoc", "Nêu cách xác lập kết quả là do can thiệp.",
           (_y("quy kết do can thiệp", r"nhóm (chứng|so sánh)|chuỗi thời gian gián đoạn|xu hướng|nhiễu|hiệu chỉnh"),)),
    "10a": (("bien_so",), "bat_buoc", "Nêu thước đo quá trình và kết cục, lý do chọn, định nghĩa vận hành, độ tin cậy.",
            (_y("thước đo quá trình", r"(chỉ số|thước đo) quá trình"),
             _y("thước đo kết cục", r"(chỉ số|thước đo) kết cục|kết cục"),
             _y("định nghĩa vận hành", r"định nghĩa"),
             _y("độ tin cậy/giá trị của thước đo", r"độ tin cậy|giá trị|kiểm định|chuẩn ho[áa]|đã được dùng"))),
    "10b": (("bien_so", "quy_trinh"), "bat_buoc", "Nêu cách đánh giá liên tục các yếu tố bối cảnh.",
            (_y("đánh giá bối cảnh", r"(yếu tố )?bối cảnh"),
             _y("đánh giá liên tục", r"định kỳ|liên tục|mỗi (chu kỳ|tháng|tuần|quý)|hằng (tháng|tuần|quý)|suốt")),
            None, "", True),  # cùng đoạn: chính việc đánh giá BỐI CẢNH là liên tục (không lấy lịch chu kỳ can thiệp)
    "10c": (("quan_ly_dl", "cong_cu"), "bat_buoc", "Nêu cách đánh giá đầy đủ và chính xác của dữ liệu.",
            (_y("độ đầy đủ/chính xác dữ liệu", CHAT_LUONG_DL + r"|đầy đủ"),)),
    "11a": (("phan_tich",), "bat_buoc", "Nêu phương pháp định tính và định lượng để suy luận từ dữ liệu.",
            (_y("phương pháp phân tích", PP_THONG_KE + r"|biểu đồ (kiểm soát|chạy)"),)),
    "11b": (("phan_tich",), "bat_buoc", "Nêu phương pháp hiểu biến thiên trong dữ liệu, kể cả tác động của thời gian.",
            (_y("biến thiên theo thời gian", r"biến thiên|theo thời gian|xu hướng|biểu đồ (kiểm soát|chạy)|SPC"),)),
    "12": (("dao_duc",), "bat_buoc", "Nêu khía cạnh đạo đức và cách xử lý, kể cả xung đột lợi ích.",
           (_y("đạo đức", HOI_DONG + r"|đạo đức"), _y("xung đột lợi ích", XUNG_DOT))),
    "13a": (("du_kien_kq", "tien_do"), "ke_hoach", "Lên kế hoạch mô tả các bước can thiệp và diễn tiến theo thời gian.",
            (_y("diễn tiến theo thời gian", r"theo thời gian|mốc|giai đoạn|chu kỳ"),)),
    "13b": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo chi tiết thước đo quá trình và kết cục.",
            (_y("thước đo quá trình/kết cục", r"quá trình|kết cục"),)),
    "13c": ((), "bao_cao", "Báo cáo yếu tố bối cảnh tương tác với can thiệp.", ()),
    "13d": ((), "bao_cao", "Báo cáo liên quan quan sát được giữa kết cục, can thiệp và bối cảnh.", ()),
    "13e": (("du_kien_kq", "giam_sat"), "ke_hoach", "Lên kế hoạch ghi nhận hệ quả ngoài ý muốn.",
            (_y("hệ quả ngoài ý muốn", r"ngoài ý muốn|không mong muốn|bất lợi"),)),
    "13f": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo dữ liệu thiếu.",
            (_y("dữ liệu thiếu", DU_LIEU_THIEU),)),
    "14a": ((), "bao_cao", "Phát hiện chính.", ()), "14b": ((), "bao_cao", "Điểm mạnh của dự án.", ()),
    "15a": ((), "bao_cao", "Bản chất liên quan can thiệp–kết cục.", ()),
    "15b": (("ban_luan",), "ke_hoach", "Lên kế hoạch so sánh với y văn.", (_y("so sánh với y văn", r"so sánh|y văn|"
                                                                                                 r"nghiên cứu khác"),)),
    "15c": ((), "bao_cao", "Tác động lên con người và hệ thống.", ()),
    "15d": ((), "bao_cao", "Lý do khác biệt giữa kết quả quan sát và dự kiến.", ()),
    "15e": (("ban_luan", "kinh_phi"), "ke_hoach", "Lên kế hoạch bàn chi phí và đánh đổi.",
            (_y("chi phí", r"chi phí"),)),
    "16a": (("han_che",), "ke_hoach", "Bàn giới hạn suy rộng.", (_y("suy rộng", SUY_RONG),)),
    "16b": (("han_che", "sai_so"), "ke_hoach", "Bàn yếu tố giới hạn giá trị nội (nhiễu, sai lệch, thiếu chính xác).",
            (_y("giá trị nội", r"nhiễu|sai lệch|sai số|thiếu chính xác"),)),
    "16c": (("han_che", "sai_so"), "ke_hoach", "Nêu nỗ lực giảm thiểu và hiệu chỉnh hạn chế.",
            (_y("giảm thiểu hạn chế", r"khống chế|giảm thiểu|hiệu chỉnh|kiểm soát"),)),
    "17a": ((), "bao_cao", "Tính hữu ích.", ()),
    "17b": (("ban_luan", "du_kien_kq", "pho_bien"), "ke_hoach", "Lên kế hoạch bàn tính bền vững.",
            (_y("bền vững", r"bền vững|duy trì"),)),
    "17c": ((), "bao_cao", "Khả năng lan rộng sang bối cảnh khác.", ()),
    "17d": ((), "bao_cao", "Hàm ý cho thực hành và nghiên cứu.", ()),
    "17e": ((), "bao_cao", "Bước tiếp theo.", ()),
    "18": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
}

# ═══════════ StaRI 2017 — nghiên cứu triển khai (Pinnock 2017, PMID 28264797) — biến thể implementation ═══════════
# 16/12/2026 (phạm vi mọi loại nghiên cứu — loại «implementation»): Bảng 1 của Pinnock H và cs. BMJ 2017;356:i6795
# (PMID 28264797; PMC5421438) đọc toàn văn qua PubMed Central 16/12/2026 — 27 mục, HAI CỘT: (a) chiến lược triển khai
# (cách đưa can thiệp vào thực hành) và (b) can thiệp được triển khai (mục 4, 8, 9, 11, 13, 17, 18, 20, 22, 26 đòi cả
# hai cột). Chỉ lưu mã mục + tên phần tiếng Anh của bảng (khoá chủ đề) + tiêu chí tiếng Việt do hệ viết — không chép
# nguyên văn cột mục. StaRI tự dẫn người viết sang chuẩn của thiết kế đánh giá (mục 6) ⇒ phần thiết kế vẫn do chuẩn mã
# chuỗi (STROBE) chấm; ở đây chấm phần ĐẶC THÙ triển khai: hai cột, bối cảnh, trung thành–thích ứng, khả năng mở rộng.
_STARI_CHU_DE = {
    "1": "Title", "2": "Abstract", "3": "Introduction", "4": "Introduction", "5": "Aims and objectives",
    "6": "Methods: description", "7": "Methods: description", "8": "Methods: description",
    "9": "Methods: description", "10": "Methods: description", "11": "Methods: evaluation",
    "12": "Methods: evaluation", "13": "Methods: evaluation", "14": "Methods: evaluation",
    "15": "Methods: evaluation", "16": "Methods: evaluation", "17": "Results", "18": "Results", "19": "Results",
    "20": "Results", "21": "Results", "22": "Results", "23": "Results", "24": "Results", "25": "Discussion",
    "26": "Discussion", "27": "General",
}
#: chiến lược triển khai (implementation strategy — StaRI bảng 2: đào tạo, nhắc, kiểm toán–phản hồi, hỗ trợ…)
CHIEN_LUOC_TK = (r"chiến lược triển khai|implementation strateg|(đào tạo|tập huấn)[^.\n]{0,120}(nhắc|kiểm toán|"
                 r"phản hồi|hỗ trợ|giám sát)|kiểm toán[^.\n]{0,20}phản hồi")
#: khung/lý thuyết khoa học triển khai (CFIR, RE-AIM, PARIHS, TDF, mô hình logic…)
KHUNG_TK = (r"CFIR|RE-?AIM|PARIHS|i-PARIHS|\bTDF\b|EPIS|NPT|khung (lý thuyết|khái niệm|triển khai)|mô hình logic|"
            r"lý thuyết")
#: kết cục TRIỂN KHAI (Proctor 2011: chấp nhận, tiếp nhận, phù hợp, chi phí, khả thi, trung thành, độ bao phủ, bền vững)
KET_CUC_TK = (r"kết cục triển khai|(mức|tỷ lệ) (tiếp nhận|áp dụng|bao phủ|chấp nhận)|độ bao phủ|tính chấp nhận|"
              r"tuân thủ (phác đồ|quy trình)|implementation outcome")
_STARI: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề/từ khoá nêu đây là nghiên cứu triển khai và phương pháp đánh giá.", ()),
    "2": ((), "bao_cao", "Tóm tắt nêu nghiên cứu triển khai, chiến lược triển khai, can thiệp có bằng chứng được triển "
                         "khai, kết cục triển khai và kết cục sức khoẻ chính.", ()),
    "3": (("dat_van_de",), "bat_buoc", "Mô tả vấn đề/thiếu hụt trong chăm sóc mà can thiệp được triển khai nhằm giải "
                                       "quyết.",
          (_y("vấn đề trong chăm sóc", r"khoảng (trống|cách)|thiếu hụt|chưa (đạt|được (áp dụng|thực hiện))|tỷ lệ "
                                       r"(thấp|chưa)|\d+[,.]?\d*\s*%"),)),
    "4": (("tong_quan", "dat_van_de"), "bat_buoc", "Nêu cơ sở và lý do của cả chiến lược triển khai (khung/lý thuyết, "
                                                   "cơ chế, thí điểm) lẫn can thiệp (bằng chứng hiệu quả).",
          (_y("khung/lý thuyết của chiến lược triển khai", KHUNG_TK),
           _y("bằng chứng hiệu quả của can thiệp", TRICH_DAN))),
    "5": (("muc_tieu",), "bat_buoc", "Nêu mục tiêu, phân biệt mục tiêu triển khai với mục tiêu về can thiệp.",
          (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE),
           _y("mục tiêu triển khai", r"triển khai|tiếp nhận|áp dụng|bao phủ|chấp nhận"))),
    "6": (("thiet_ke",), "bat_buoc", "Nêu thiết kế và đặc điểm chính của đánh giá, dẫn chuẩn phương pháp phù hợp.",
          (_y("thiết kế đánh giá", r"chuỗi thời gian|thuần tập|thử nghiệm|trước[\s–-]*sau|hỗn hợp|cắt ngang|"
                                   r"bệnh chứng"),
           _y("chuẩn phương pháp tham chiếu", r"STROBE|CONSORT|TREND|RECORD|chuẩn báo cáo"))),
    "7": (("dia_diem", "thiet_ke"), "bat_buoc", "Mô tả bối cảnh triển khai và rào cản/thuận lợi có thể ảnh hưởng "
                                                "khi triển khai nơi khác.",
          (_y("bối cảnh", NOI), _y("rào cản/thuận lợi", r"rào cản|thuận lợi|yếu tố (bối cảnh|tổ chức)|bối cảnh"))),
    "8": (("dia_diem", "doi_tuong"), "bat_buoc", "Nêu đặc điểm điểm triển khai (nơi, nhân sự, nguồn lực) và quần thể "
                                                 "đích của can thiệp kèm tiêu chuẩn chọn.",
          (_y("điểm triển khai", r"(điểm|đơn vị|cơ sở|phòng khám|khoa)[^.\n]{0,120}(nhân (sự|lực)|bác sĩ|điều dưỡng|"
                                 r"nguồn lực)"),
           _y("quần thể đích", r"tiêu chuẩn (chọn|lựa chọn)|người (bệnh|tăng huyết áp|đái tháo đường)|đối tượng"))),
    "9": (("can_thiep",), "bat_buoc", "Mô tả chiến lược triển khai và can thiệp được triển khai.",
          (_y("chiến lược triển khai", CHIEN_LUOC_TK), _y("can thiệp", r"can thiệp|phác đồ|quy trình"))),
    "10": (("thiet_ke", "doi_tuong"), "ke_hoach", "Mô tả nhóm được tuyển cho nhiệm vụ nghiên cứu bổ sung/nghiên cứu "
                                                  "lồng (hoặc nêu không có).",
           (_y("nghiên cứu lồng/nhóm phụ", r"nghiên cứu lồng|nhóm (phụ|nhỏ)|nhiệm vụ (nghiên cứu )?bổ sung|phỏng vấn|"
                                           r"không (có )?nghiên cứu lồng"),)),
    "11": (("bien_so",), "bat_buoc", "Nêu kết cục định trước của chiến lược triển khai (và của can thiệp nếu đánh "
                                     "giá), cách đo, mục tiêu định trước.",
           (_y("kết cục triển khai", KET_CUC_TK),
            _y("kết cục của can thiệp", r"kết cục (sức khoẻ|lâm sàng|chính)|kiểm soát|tỷ lệ đạt"))),
    "12": (("bien_so", "phan_tich", "quy_trinh"), "bat_buoc", "Nêu mục tiêu và thước đo đánh giá quá trình gắn với "
                                                              "cơ chế mà chiến lược được kỳ vọng tác động.",
           (_y("đánh giá quá trình", r"đánh giá quá trình|(chỉ số|thước đo) quá trình|process evaluation"),)),
    "13": (("kinh_phi", "phan_tich"), "ke_hoach", "Nêu cách đo nguồn lực/chi phí của chiến lược triển khai và của can "
                                                  "thiệp.",
           (_y("nguồn lực/chi phí", r"chi phí|nguồn lực|kinh phí"),)),
    "14": (("co_mau",), "bat_buoc", "Nêu lý do cỡ mẫu (tính toán, giới hạn ngân sách, thực tế, bão hoà).",
           (_y("lý do cỡ mẫu", r"cỡ mẫu|số điểm thời gian|lực thống kê|bão hoà"),)),
    "15": (("phan_tich",), "bat_buoc", "Nêu phương pháp phân tích kèm lý do chọn.",
           (_y("phương pháp phân tích", PP_THONG_KE + r"|hồi quy phân đoạn"),)),
    "16": (("phan_tich",), "ke_hoach", "Nêu phân tích nhóm nhỏ định trước (giữa các điểm, quần thể) hoặc nêu không "
                                       "có.",
           (_y("phân nhóm định trước", r"nhóm (nhỏ|phụ)|phân tầng|theo (từng )?(điểm|đơn vị|cơ sở)|không (có )?phân "
                                       r"tích nhóm"),)),
    "17": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo tỷ lệ tuyển và đặc điểm quần thể nhận chiến lược và can "
                                        "thiệp.",
           (_y("tỷ lệ tuyển/đặc điểm", r"tỷ lệ (tuyển|tham gia)|đặc điểm|số (điểm|đơn vị|người)"),)),
    "18": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo kết cục chính và kết cục khác của chiến lược triển khai "
                                        "và của can thiệp.",
           (_y("kết cục triển khai/can thiệp", r"kết cục|tiếp nhận|bao phủ|kiểm soát"),)),
    "19": (("du_kien_kq", "quy_trinh"), "ke_hoach", "Lên kế hoạch báo cáo dữ liệu quá trình gắn cơ chế của chiến lược.",
           (_y("dữ liệu quá trình", r"quá trình|cơ chế"),)),
    "20": (("du_kien_kq", "kinh_phi"), "ke_hoach", "Lên kế hoạch báo cáo nguồn lực/chi phí của chiến lược và can "
                                                   "thiệp.",
           (_y("chi phí", r"chi phí|nguồn lực"),)),
    "21": ((), "bao_cao", "Báo cáo tính đại diện và kết cục của nhóm nhỏ, kể cả nhóm tuyển cho nhiệm vụ bổ sung.", ()),
    "22": (("giam_sat", "quy_trinh", "du_kien_kq"), "ke_hoach", "Lên kế hoạch đo trung thành với chiến lược/can thiệp "
                                                                "và thích ứng theo bối cảnh.",
           (_y("trung thành", r"trung thành|tuân thủ (phác đồ|quy trình|kế hoạch)|fidelity"),
            _y("thích ứng", r"thích ứng|điều chỉnh|adaptation"))),
    "23": (("du_kien_kq", "giam_sat"), "ke_hoach", "Lên kế hoạch ghi nhận thay đổi bối cảnh có thể ảnh hưởng kết cục.",
           (_y("thay đổi bối cảnh", r"(thay đổi|biến động)[^.\n]{0,80}bối cảnh|bối cảnh[^.\n]{0,80}(thay đổi|biến "
                                    r"động)|sự kiện (đồng thời|bên ngoài)"),)),
    "24": (("du_kien_kq", "giam_sat"), "ke_hoach", "Lên kế hoạch báo cáo mọi tác hại/hệ quả ngoài ý muốn.",
           (_y("tác hại/hệ quả ngoài ý muốn", r"tác hại|ngoài ý muốn|không mong muốn|bất lợi"),)),
    "25": (("han_che", "ban_luan"), "ke_hoach", "Lên kế hoạch bàn điểm mạnh, hạn chế, so sánh với nghiên cứu khác.",
           (_y("hạn chế", r"hạn chế"),)),
    "26": (("ban_luan", "pho_bien", "du_kien_kq"), "ke_hoach", "Lên kế hoạch bàn hàm ý chính sách–thực hành: khả năng "
                                                               "mở rộng của chiến lược, tính bền vững của can thiệp.",
           (_y("mở rộng quy mô", r"mở rộng|nhân rộng|quy mô|scal"), _y("bền vững", r"bền vững|duy trì"))),
    "27": (("dao_duc", "kinh_phi", "bia"), "bat_buoc", "Nêu phê duyệt (đạo đức, dùng dữ liệu thường quy), đăng ký/đề "
                                                       "cương, kinh phí và xung đột lợi ích.",
           (_y("phê duyệt đạo đức", HOI_DONG + r"|đạo đức"), _y("kinh phí", KINH_PHI),
            _y("xung đột lợi ích", XUNG_DOT))),
}

# ═══ RECORD-PE 2018 — dược dịch tễ học, dữ liệu thường quy (Langan 2018, PMID 30429167) — biến thể pharmacoepi_rwd ═══
# 17/12/2026 (phạm vi mọi loại nghiên cứu — loại 6/23 «pharmacoepi_rwd»): Bảng 1 của Langan SM và cs. (BMJ
# 2018;363:k3532, PMC6234471) đọc toàn văn qua PubMed Central 17/12/2026 — 15 mục BỔ SUNG cho RECORD 2015 (13 ở Phương
# pháp, 19.1.a hạn chế, 20.a diễn giải); mục STROBE/RECORD giữ nguyên ở bảng của chúng. Chỉ lưu mã mục + tên phần tiếng
# Anh của bảng (khoá chủ đề) + tiêu chí tiếng Việt do hệ viết — không chép nguyên văn cột mục. 7.1.e chỉ áp khi đề tài
# xét liều thuốc («When examining drug dose…»).
_RECORD_PE_CHU_DE = {
    "4.a": "Methods > Study design", "4.b": "Methods > Study design", "6.1.a": "Methods > Participants",
    **{f"7.1.{c}": "Methods > Variables" for c in "abcdefg"}, "8.a": "Methods > Data sources/measurement",
    "12.1.a": "Methods > Statistical methods", "12.1.b": "Methods > Statistical methods",
    "19.1.a": "Discussion > Limitations", "20.a": "Discussion > Interpretation",
}
#: thiết kế người dùng mới / so sánh hoạt chất (Ray 2003, PMID 14585769; Lund 2015, PMID 26954351)
NGUOI_DUNG_MOI = r"người dùng mới|người mới (khởi trị|dùng)|so sánh hoạt chất|new[- ]user|active comparator"
#: 7.1.e — đề tài xét liều thuốc và quy nguy cơ theo liều
XET_LIEU = (r"(phân tích|ước lượng|đánh giá)[^.\n]{0,60}theo liều|đáp ứng (theo )?liều|liều tích (luỹ|lũy)|"
            r"liều xác định hằng ngày|\bDDD\b")
_RECORD_PE: Dict[str, tuple] = {
    "4.a": (("thiet_ke",), "bat_buoc", "Nêu thiết kế cụ thể và các đặc điểm thiết kế; nêu rõ nếu dùng nhiều thiết kế.",
            (_y("thiết kế dược dịch tễ cụ thể", NGUOI_DUNG_MOI),)),
    "4.b": (("thiet_ke",), "bat_buoc", "Có sơ đồ minh hoạ thiết kế: phơi nhiễm, khoảng rửa thuốc, độ trễ, giai đoạn "
                                       "quan sát, cửa sổ đo hiệp biến.",
            (_y("sơ đồ thiết kế", r"sơ đồ (thiết kế|nghiên cứu)|hình[^.\n]{0,40}thiết kế"),
             _y("khoảng rửa thuốc / cửa sổ", r"khoảng rửa|rửa thuốc|cửa sổ (đo )?(hiệp biến|phơi nhiễm)|washout"))),
    "6.1.a": (("doi_tuong", "chon_mau"), "bat_buoc", "Nêu tiêu chuẩn vào theo thứ tự áp dụng; giới hạn theo chỉ định "
                                                     "hay không; mỗi người vào một lần hay nhiều lần.",
              (_y("thứ tự áp dụng tiêu chuẩn", r"thứ tự|lần lượt|theo trình tự"),
               _y("vào một lần hay nhiều lần", r"(một|1) lần|nhiều lần|lần (khởi trị|dùng) đầu tiên"))),
    "7.1.a": (("phoi_nhiem", "bien_so"), "bat_buoc", "Mô tả cách xây dựng định nghĩa phơi nhiễm thuốc.",
              (_y("định nghĩa phơi nhiễm thuốc", r"(định nghĩa|xác định) phơi nhiễm|phơi nhiễm (thuốc )?được (định "
                                                 r"nghĩa|xác định)"),)),
    "7.1.b": (("phoi_nhiem", "bien_so", "cong_cu"), "bat_buoc", "Nêu nguồn dữ liệu cung cấp thông tin dùng thuốc của "
                                                                "từng người.",
              (_y("nguồn dữ liệu thuốc", r"đơn (thuốc )?(cấp|kê)|cấp phát|mã (thuốc|ATC)|\bATC\b"),)),
    "7.1.c": (("phoi_nhiem", "bien_so", "thiet_ke"), "bat_buoc", "Mô tả cửa sổ thời gian coi là phơi nhiễm và lý do "
                                                                 "chọn; nêu mức cắt trái hoặc kiểm duyệt trái.",
              (_y("cửa sổ phơi nhiễm", r"cửa sổ phơi nhiễm|coi là (đang )?(dùng|phơi nhiễm)|số ngày (cấp )?thuốc"),
               _y("cắt trái / kiểm duyệt trái", r"cắt trái|kiểm duyệt trái|left truncation|người đã dùng (thuốc )?từ "
                                                r"trước"))),
    "7.1.d": (("phoi_nhiem", "bien_so", "phan_tich"), "bat_buoc", "Biện minh cách quy biến cố cho phơi nhiễm hiện tại, "
                                                                  "trước đây, từng dùng hay tích luỹ.",
              (_y("quy biến cố cho phơi nhiễm", r"quy (biến cố|kết cục)|(hiện tại|đang dùng|trước đây|từng dùng|tích "
                                                r"(luỹ|lũy))[^.\n]{0,120}(biến cố|kết cục)"),)),
    "7.1.e": (("phoi_nhiem", "bien_so", "phan_tich"), "bat_buoc", "Khi xét liều thuốc và quy nguy cơ, mô tả cách tính "
                                                                  "dùng hiện tại, quá khứ hay thời gian dùng.",
              (_y("liều và thời gian dùng", r"liều[^.\n]{0,120}(hiện tại|quá khứ|thời gian dùng|tích (luỹ|lũy))"),),
              XET_LIEU, "khi đề tài phân tích theo liều thuốc"),
    "7.1.f": (("phoi_nhiem", "bien_so", "thiet_ke"), "bat_buoc", "Nêu và biện minh nhóm so sánh.",
              (_y("nhóm so sánh", r"nhóm so sánh|thuốc so sánh|so sánh hoạt chất"),
               _y("lý do chọn nhóm so sánh", r"cùng chỉ định|nhiễu do chỉ định|chỉ định tương tự"))),
    "7.1.g": (("phoi_nhiem", "bien_so", "phan_tich"), "bat_buoc", "Nêu cách xử lý người có hơn một phơi nhiễm thuốc "
                                                                  "liên quan trong giai đoạn nghiên cứu.",
              (_y("xử lý nhiều phơi nhiễm", r"(cả hai|hai) thuốc[^.\n]{0,80}(cùng|đồng thời)|đổi (thuốc|nhóm)|chuyển "
                                            r"(thuốc|sang)|thêm thuốc|dùng đồng thời"),)),
    "8.a": (("dia_diem", "quan_ly_dl", "cong_cu", "thiet_ke"), "bat_buoc", "Mô tả hệ thống y tế và cơ chế sinh ra hồ "
                                                                           "sơ phơi nhiễm thuốc; nêu nơi kê đơn.",
            (_y("cơ chế sinh hồ sơ thuốc", r"(kê|cấp phát)[^.\n]{0,120}(hệ thống|HIS|phần mềm|bảo hiểm|khoa dược)|hệ "
                                           r"thống (y tế|thông tin bệnh viện)"),
             _y("nơi kê đơn", r"kê (đơn )?[^.\n]{0,80}(ngoại trú|phòng khám)|(ngoại trú|phòng khám)[^.\n]{0,80}kê "
                              r"đơn"))),
    "12.1.a": (("phan_tich", "thiet_ke"), "bat_buoc", "Mô tả phương pháp kiểm các giả định của phân tích.",
               (_y("kiểm giả định", r"kiểm (tra )?(giả định|tính dương|cân bằng|chồng lấn)|giả định[^.\n]{0,80}(kiểm|"
                                    r"đánh giá)|chồng lấn điểm xu hướng"),)),
    "12.1.b": (("phan_tich", "thiet_ke"), "bat_buoc", "Mô tả và biện minh việc dùng nhiều thiết kế, đặc điểm thiết kế "
                                                      "hoặc cách phân tích.",
               (_y("nhiều cách phân tích có biện minh", r"(phân tích độ nhạy|phân tích bổ sung|ước lượng ATT)[^.\n]{0,"
                                                        r"200}(để|nhằm|đánh giá)|(để|nhằm) đánh giá độ vững"),)),
    "19.1.a": (("han_che", "ban_luan", "sai_so"), "ke_hoach", "Lên kế hoạch bàn mức cơ sở dữ liệu ghi nhận đầy đủ phơi "
                                                              "nhiễm thuốc quan tâm.",
               (_y("mức ghi nhận thuốc của cơ sở dữ liệu", r"thuốc mua (ngoài|ở nhà thuốc)|ghi nhận (đầy đủ )?(phơi "
                                                           r"nhiễm|thuốc)|cấp phát ngoài"),)),
    "20.a": (("han_che", "ban_luan", "sai_so"), "ke_hoach", "Lên kế hoạch bàn nhiễu do chỉ định, chống chỉ định, mức "
                                                            "nặng hoặc sai lệch chọn (người tuân thủ khoẻ mạnh) như "
                                                            "giải thích thay thế.",
             (_y("nhiễu do chỉ định / người tuân thủ khoẻ mạnh",
                 r"nhiễu do (chỉ định|chống chỉ định|mức nặng)|tuân thủ khoẻ mạnh|healthy (adherer|user)"),)),
}

# ═══ TARGET 2025 — mô phỏng thử nghiệm đích (Cashin 2025, PMID 40903028/40899949) — biến thể target_trial_emulation ═══
# 16/12/2026 (phạm vi mọi loại nghiên cứu — loại 5/23 «target_trial_emulation»): Bảng 2 của Cashin AG và cs. (đăng đồng
# thời BMJ 2025;390:e087179, PMID 40903028 và JAMA 2025;334(12):1084-93, PMID 40899949; PMC13084563) đọc toàn văn qua
# PubMed Central 16/12/2026 — 21 mục; mục 6a–h (đặc tả thử nghiệm đích) đặt cạnh mục 7a–h (mô phỏng bằng dữ liệu quan
# sát; 7g, 7h tách i/ii). Chỉ lưu mã mục + tên phần tiếng Anh của bảng (khoá chủ đề) + tiêu chí tiếng Việt do hệ viết
# — không chép nguyên văn cột mục (bảng cấp phép CC BY-ND 4.0). Đề cương chấm phần đặc tả, ánh xạ, kế hoạch phân tích
# và kế hoạch báo cáo; mục chỉ biết sau khi chạy dữ liệu (tóm tắt 1a–c, theo dõi thực tế 10, diễn giải 15) là
# «bao_cao» — bài báo chấm bằng tiêu chí riêng (`tieu_chi_ban_thao._GHI_DE`).
_TARGET_CHU_DE = {
    "1a": "Abstract", "1b": "Abstract", "1c": "Abstract", "2": "Introduction > Background",
    "3": "Introduction > Causal question", "4": "Introduction > Rationale", "5": "Methods > Data sources",
    **{f"6{c}": "Methods > Target trial specification" for c in "abcdefgh"},
    **{f"7{c}": "Methods > Target trial emulation" for c in "abcdef"},
    "7g.i": "Methods > Target trial emulation", "7g.ii": "Methods > Target trial emulation",
    "7h.i": "Methods > Target trial emulation", "7h.ii": "Methods > Target trial emulation",
    "8": "Results > Participant selection", "9": "Results > Baseline data", "10": "Results > Follow-up",
    "11": "Results > Missing data", "12": "Results > Outcomes", "13": "Results > Effect estimates",
    "14": "Results > Additional analyses", "15": "Discussion > Interpretation", "16": "Discussion > Limitations",
    "17": "Other information > Ethics", "18": "Other information > Registration",
    "19": "Other information > Sharing of study materials", "20": "Other information > Funding sources",
    "21": "Other information > Conflicts of interest",
}
#: thuật ngữ «mô phỏng thử nghiệm đích» (target trial emulation) — TARGET 1a dặn tránh «thử nghiệm được mô phỏng»
TTE_TD = r"(mô phỏng|giả lập)[^.\n]{0,40}thử nghiệm đích|thử nghiệm đích|target trial"
#: chiến lược điều trị so sánh (khởi trị / không khởi trị / chăm sóc thường quy)
CHIEN_LUOC_DT = r"chiến lược|khởi trị|không khởi trị|chăm sóc thường quy|so với"
_TARGET: Dict[str, tuple] = {
    "1a": ((), "bao_cao", "Tóm tắt nêu đây là mô phỏng thử nghiệm đích bằng dữ liệu quan sát, mục tiêu và tóm tắt thử "
                          "nghiệm đích.", ()),
    "1b": ((), "bao_cao", "Tóm tắt nêu nguồn dữ liệu dùng để mô phỏng.", ()),
    "1c": ((), "bao_cao", "Tóm tắt nêu giả định chính, phương pháp thống kê, kết quả và kết luận.", ()),
    "2": (("dat_van_de", "tong_quan"), "bat_buoc", "Mô tả nền khoa học và khoảng trống kiến thức.",
          (_y("nền khoa học có trích dẫn", TRICH_DAN),
           _y("khoảng trống kiến thức", r"khoảng trống|chưa (có|rõ)|thiếu (thuần tập|bằng chứng|chứng cứ|thử "
                                        r"nghiệm|dữ liệu)|chưa được (trả lời|đánh giá)"))),
    "3": (("muc_tieu", "cau_hoi"), "bat_buoc", "Tóm tắt câu hỏi nhân quả: quần thể đích, chiến lược điều trị so sánh, "
                                               "mốc kết thúc theo dõi, kết cục.",
          (_y("chiến lược điều trị so sánh", CHIEN_LUOC_DT),
           _y("kết cục và mốc kết thúc theo dõi", r"(kết cục|biến cố|gãy|tử vong)[^.\n]{0,160}\d+\s*(năm|tháng|ngày)|"
                                                  r"\d+\s*(năm|tháng|ngày)[^.\n]{0,160}(kết cục|biến cố|gãy|tử "
                                                  r"vong)"))),
    "4": (("tong_quan", "dat_van_de"), "bat_buoc", "Nêu lý do mô phỏng thử nghiệm đích bằng dữ liệu sẵn có; dẫn thử "
                                                   "nghiệm ngẫu nhiên định hướng thiết kế nếu có.",
          (_y("mô phỏng thử nghiệm đích", TTE_TD),
           _y("lý do dùng dữ liệu sẵn có", r"không (thể|khả thi)|chưa có thử nghiệm|dữ liệu (sẵn có|thường quy)|đạo "
                                           r"đức|tốn kém"))),
    "5": (("thiet_ke", "dia_diem", "quan_ly_dl", "cong_cu"), "bat_buoc", "Nêu nguồn dữ liệu: mục đích thu thập ban "
                                                                         "đầu, loại, địa bàn, bối cảnh, giai đoạn; "
                                                                         "cách liên kết nếu có.",
          (_y("loại và mục đích ban đầu của dữ liệu", r"hồ sơ (bệnh án )?điện tử|dữ liệu thường quy|sổ đăng ký|bảo "
                                                       r"hiểm|thu thập (cho|vì|phục vụ)|mục đích (ban đầu|thu thập)"),
           _y("giai đoạn dữ liệu", r"\d{4}\s*[–-]\s*\d{4}|\d{4}-\d{2}\s*(đến|–|-)\s*\d{4}|từ (năm|tháng) \d"))),
    "6a": (("doi_tuong",), "bat_buoc", "Mô tả tiêu chuẩn chọn của thử nghiệm đích.",
           (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON + r"|tuổi\s*≥|≥\s*\d+\s*tuổi"),)),
    "7a": (("doi_tuong",), "bat_buoc", "Mô tả cách vận hành tiêu chuẩn chọn bằng dữ liệu.",
           (_y("vận hành bằng dữ liệu", r"mã (ICD|chẩn đoán|thuốc)|\bICD\b|khoảng rửa|rửa thuốc|"
                                        r"không có đơn[^.\n]{0,60}trong|trong \d+ (tháng|ngày) trước"),)),
    "6b": (("phoi_nhiem", "can_thiep", "thiet_ke"), "bat_buoc", "Mô tả các chiến lược điều trị so sánh, kể cả quy tắc "
                                                                "khởi trị/ngừng và khoảng ân hạn.",
           (_y("chiến lược điều trị", CHIEN_LUOC_DT),
            _y("quy tắc khởi trị/ngừng hoặc khoảng ân hạn", r"khoảng ân hạn|grace|trong \d+ ngày|ngừng|duy trì"))),
    "7b": (("phoi_nhiem", "can_thiep", "thiet_ke"), "bat_buoc", "Mô tả cách xác định chiến lược điều trị từ dữ liệu.",
           (_y("xác định từ dữ liệu", r"mã (thuốc|ATC)|\bATC\b|đơn (thuốc )?(cấp|kê)|đơn kê"),)),
    "6c": (("thiet_ke", "ngau_nhien"), "bat_buoc", "Nêu thử nghiệm đích phân bổ ngẫu nhiên và người tham gia có thể "
                                                   "biết chiến lược mình nhận.",
           (_y("phân bổ ngẫu nhiên ở thử nghiệm đích", r"(phân bổ|chia) ngẫu nhiên"),
            _y("biết chiến lược / không che dấu", r"biết (chiến lược|nhóm)|không (che|làm) (dấu|mù)|nhãn mở"))),
    "7c": (("thiet_ke",), "bat_buoc", "Mô tả cách phân nhóm vào chiến lược tại mốc khởi đầu theo dõi bằng dữ liệu.",
           (_y("phân nhóm tại mốc 0", r"(xếp|phân loại|phân nhóm)[^.\n]{0,120}(mốc 0|mốc khởi đầu|ngày (bắt đầu|"
                                      r"khởi đầu))"),)),
    "6d": (("thiet_ke", "quy_trinh"), "bat_buoc", "Nêu theo dõi bắt đầu lúc phân nhóm và mốc kết thúc theo dõi.",
           (_y("theo dõi bắt đầu từ lúc phân nhóm", r"mốc (0|khởi đầu)|bắt đầu theo dõi"),
            _y("mốc kết thúc theo dõi", r"kết thúc theo dõi"))),
    "7d": (("thiet_ke", "quy_trinh"), "bat_buoc", "Nêu mốc 0 trùng lúc đủ tiêu chuẩn và lúc phân nhóm; cách xác định "
                                                  "kết thúc theo dõi từ dữ liệu.",
           (_y("mốc 0 trùng lúc đủ tiêu chuẩn và phân nhóm", r"trùng|cùng (lúc|thời điểm|ngày)"),
            _y("xác định kết thúc theo dõi từ dữ liệu",
               r"(tử vong|mất dấu|mất theo dõi)[^.\n]{0,160}(hồ sơ|sổ|dữ liệu)|"
               r"(hồ sơ|sổ)[^.\n]{0,160}(tử vong|mất dấu|mất theo dõi)"))),
    "6e": (("bien_so",), "bat_buoc", "Mô tả kết cục và thời điểm đo trong thử nghiệm đích.",
           (_y("kết cục và thời điểm", r"(kết cục|gãy|biến cố)[^.\n]{0,160}\d+\s*(năm|tháng)"),)),
    "7e": (("bien_so",), "bat_buoc", "Mô tả cách xác định kết cục từ dữ liệu và việc kiểm định cách xác định đó.",
           (_y("cách xác định kết cục từ dữ liệu", r"mã (ICD|chẩn đoán)|\bICD\b|thuật toán|phim|X-quang"),
            _y("kiểm định cách xác định", r"kiểm (định|tra|lại)[^.\n]{0,100}(độ chính xác|giá trị|hồ sơ|phim)|xác "
                                          r"nhận|giá trị dự báo"))),
    "6f": (("thiet_ke", "phan_tich"), "bat_buoc", "Mô tả tương phản nhân quả quan tâm kèm thước đo hiệu ứng tuyệt đối "
                                                  "và tương đối.",
           (_y("tương phản nhân quả", r"ý định điều trị|theo đề cương|intention|per-protocol|\bITT\b"),
            # 26/12/2026: bản gửi đi gọi hai thước đo bằng tên thống nhất «hiệu số nguy cơ», «nguy cơ tương đối»
            _y("thước đo tuyệt đối và tương đối",
               r"hiệu (?:số )?nguy cơ[^\n]{0,300}(?:tỷ số nguy cơ|nguy cơ tương đối)|"
               r"(?:tỷ số nguy cơ|nguy cơ tương đối)[^\n]{0,300}hiệu (?:số )?nguy cơ"))),
    "7f": (("thiet_ke", "phan_tich"), "bat_buoc", "Mô tả cách vận hành tương phản nhân quả bằng dữ liệu.",
           (_y("vận hành tương phản", r"bất kể|dù (có|không)|(so sánh|tương phản)[^.\n]{0,160}mốc (0|khởi đầu)"),)),
    "6g": (("bien_so", "phan_tich", "thiet_ke"), "bat_buoc", "Mô tả giả định định danh từng ước lượng đích và biến "
                                                             "liên quan.",
           (_y("giả định định danh", r"hoán đổi|nhiễu không đo|tính dương|exchangeab"),)),
    "7g.i": (("bien_so", "phan_tich", "thiet_ke"), "bat_buoc", "Mô tả giả định về nhiễu nền do không phân bổ ngẫu "
                                                               "nhiên.",
             (_y("giả định nhiễu nền", r"(không (có )?nhiễu không đo|hoán đổi)[^.\n]{0,160}(nền|mốc 0|biến)|"
                                       r"(biến (gây )?nhiễu|nhiễu)[^.\n]{0,120}(nền|mốc 0|lúc khởi đầu)"),)),
    "7g.ii": (("bien_so", "phan_tich"), "bat_buoc", "Mô tả cách vận hành các biến liên quan giả định bằng dữ liệu.",
              (_y("vận hành biến gây nhiễu", r"(biến gây nhiễu|hiệp biến|gây nhiễu)[^.\n]{0,200}(hồ sơ|mã|đơn|DAG|"
                                             r"chẩn đoán)"),)),
    "6h": (("phan_tich",), "bat_buoc", "Mô tả quy trình phân tích từng ước lượng đích, kể cả xử lý dữ liệu thiếu.",
           (_y("quy trình phân tích", PP_THONG_KE + r"|trọng số|IPTW"), _y("xử lý dữ liệu thiếu", DU_LIEU_THIEU))),
    "7h.i": (("phan_tich",), "bat_buoc", "Mô tả điều chỉnh phân tích do không phân bổ ngẫu nhiên và phần mềm dùng.",
             (_y("điều chỉnh nhiễu", r"điểm xu hướng|trọng số|IPTW|chuẩn hoá|hiệu chỉnh"),
              _y("phần mềm", r"\bR\b|SPSS|Stata|\bSAS\b|Python|phần mềm"))),
    "7h.ii": (("phan_tich", "thiet_ke", "du_kien_kq"), "bat_buoc", "Mô tả phân tích bổ sung đánh giá độ vững "
                                                                   "trước cách vận hành, giả định và phân tích.",
              (_y("phân tích bổ sung", r"độ nhạy|phân tích bổ sung|chứng âm|E-value|sai lệch định lượng"),)),
    "8": (("du_kien_kq", "doi_tuong", "chon_mau"), "ke_hoach", "Lên kế hoạch báo cáo số người được đánh giá, đủ tiêu "
                                                              "chuẩn và được phân vào từng chiến lược, kèm sơ đồ "
                                                              "luồng.",
          (_y("sơ đồ luồng", SO_DO + r"|flow"),)),
    "9": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo đặc điểm nền theo chiến lược (trước và sau "
                                                   "hiệu chỉnh).",
          (_y("đặc điểm nền theo nhóm", r"(đặc điểm|Bảng 1)[^.\n]{0,160}(nhóm|chiến lược)|trước và sau (trọng số|"
                                        r"hiệu chỉnh)"),)),
    "10": ((), "bao_cao", "Báo cáo thời gian theo dõi và lý do kết thúc theo dõi theo từng chiến lược.", ()),
    "11": (("phan_tich", "du_kien_kq", "quan_ly_dl"), "ke_hoach", "Lên kế hoạch báo cáo tần suất dữ liệu thiếu ở mọi "
                                                                  "biến.",
           (_y("dữ liệu thiếu", DU_LIEU_THIEU + r"|số người thiếu"),)),
    "12": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo tần suất từng kết cục theo chiến lược.",
           (_y("tần suất kết cục theo nhóm", r"(tỷ lệ|nguy cơ|số (người|ca))[^.\n]{0,160}(nhóm|chiến lược)"),)),
    "13": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo ước lượng từng tương phản kèm độ chính xác, "
                                                    "cả thước đo tuyệt đối lẫn tương đối.",
           (_y("độ chính xác", r"khoảng tin cậy|\bKTC\b"),)),
    "14": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo kết quả mọi phân tích bổ sung.",
           (_y("kết quả phân tích bổ sung", r"độ nhạy|phân tích bổ sung"),)),
    "15": ((), "bao_cao", "Diễn giải kết quả chính dưới các giả định định danh.", ()),
    "16": (("han_che", "ban_luan"), "ke_hoach", "Lên kế hoạch bàn hạn chế: khác biệt giữa thử nghiệm đích và bản mô "
                                                "phỏng, mức hợp lý của giả định không nhiễu không đo được.",
           (_y("hạn chế", HAN_CHE), _y("nhiễu không đo được", r"nhiễu không đo|không đo được"))),
    "17": (("dao_duc",), "bat_buoc", "Nêu hội đồng đạo đức phê duyệt.", (_y("hội đồng đạo đức", HOI_DONG),)),
    "18": (("pho_bien", "dao_duc", "thiet_ke"), "bat_buoc", "Nêu đề cương có đăng ký hay không, khi nào, ở đâu.",
           (_y("đăng ký đề cương", DANG_KY + "|" + DANG_KY_SO + r"|không đăng ký"),)),
    "19": (("pho_bien", "quan_ly_dl", "dao_duc"), "bat_buoc", "Nêu dữ liệu, mã phân tích và tài liệu có truy cập được "
                                                              "không và cách truy cập.",
           (_y("chia sẻ dữ liệu/mã", CHIA_SE_DU_LIEU + "|" + CHIA_SE_MA),)),
    "20": (("kinh_phi", "bia"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
    "21": (("dao_duc", "kinh_phi", "bia"), "bat_buoc", "Nêu xung đột lợi ích của mọi tác giả.",
           (_y("xung đột lợi ích", XUNG_DOT),)),
}

# ═══════════════════════════════ CHEERS 2022 (economic hoặc có cấu phần kinh tế) ═══════════════════════════════
#: CHEERS 19 — lời khai KHÔNG phân tích phân bố (quyết định đã khai) hoặc CHƯA phân tích kèm lý do: chữ phủ định ở
#: đầu lần khớp ⇒ luật «không cung cấp thông tin» của K17 nhận là bằng chứng (23/11/2026)
_DOI_PB = r"(tác động|ảnh hưởng|phân bố|công bằng|nhóm (thu nhập|kinh tế|xã hội)|vùng)"
_PHAN_BO_KHAI = (r"không (phân tích|ước tính|đánh giá)[^.;]{0,80}?" + _DOI_PB
                 + r"|chưa (phân tích|ước tính|đánh giá)[^.;]{0,80}?" + _DOI_PB + r"[^.]{0,200}\b(vì|do)\b")
_CHEERS: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề nêu đánh giá kinh tế và can thiệp so sánh.", ()),
    "2": ((), "bao_cao", "Tóm tắt có cấu trúc.", ()),
    "3": (("dat_van_de", "tong_quan", "muc_tieu"), "bat_buoc", "Nêu bối cảnh, câu hỏi và ý nghĩa cho quyết định chính "
                                                               "sách.",
          (_y("câu hỏi kinh tế", KINH_TE + r"|chi phí"),)),
    "4": (("kinh_te", "phan_tich", "pho_bien"), "bat_buoc", "Nêu có kế hoạch phân tích kinh tế y tế và nơi truy cập.",
          (_y("kế hoạch phân tích kinh tế", r"kế hoạch phân tích (kinh tế|chi phí)|\bHEAP\b|phân tích kinh tế"),)),
    "5": (("doi_tuong", "kinh_te"), "bat_buoc", "Mô tả đặc điểm quần thể nghiên cứu.",
          (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True),)),
    "6": (("dia_diem", "kinh_te"), "bat_buoc", "Nêu bối cảnh có thể ảnh hưởng kết quả.", (_y("bối cảnh", NOI),)),
    "7": (("can_thiep", "kinh_te"), "bat_buoc", "Mô tả can thiệp/chiến lược so sánh và lý do chọn.",
          (_y("can thiệp so sánh", r"so sánh|nhóm chứng|chiến lược"),)),
    "8": (("kinh_te",), "bat_buoc", "Nêu quan điểm phân tích và lý do.",
          (_y("quan điểm phân tích", r"quan điểm (của )?(hệ thống y tế|xã hội|người (bệnh|chi trả)|bảo hiểm|cơ sở)|"
                                     r"perspective"),)),
    "9": (("kinh_te",), "bat_buoc", "Nêu khung thời gian phân tích và lý do.",
          (_y("khung thời gian", r"khung thời gian|thời gian (phân tích|mô hình)|suốt đời|time horizon|\d+ (tháng|"
                                 r"năm)"),)),
    "10": (("kinh_te",), "bat_buoc", "Nêu tỷ lệ chiết khấu và lý do.",
           (_y("tỷ lệ chiết khấu", r"chiết khấu|discount"),)),
    "11": (("kinh_te", "bien_so"), "bat_buoc", "Nêu kết cục đo lợi ích và tác hại.",
           (_y("kết cục lợi ích", r"\bQALY\b|\bDALY\b|kết cục|năm sống"),)),
    "12": (("kinh_te", "bien_so", "cong_cu"), "bat_buoc", "Nêu cách đo kết cục.",
           # 22/11/2026: «xác định bằng <cách đo>» là cách đề cương nói CÁCH ĐO kết cục (mục 12 «how outcomes … were
           # measured») — bộ sinh viết «Kết cục chính: …, xác định bằng huyết áp phòng khám trung bình 2 lần đo …»
           (_y("cách đo kết cục", r"\bEQ-5D\b|SF-6D|(đo|xác định|đánh giá) (bằng|theo)|thang"),)),
    "13": (("kinh_te",), "bat_buoc", "Nêu quần thể và phương pháp định giá kết cục (vd bộ trọng số thoả dụng).",
           # 22/11/2026: phân tích chi phí–hiệu quả theo ĐƠN VỊ TỰ NHIÊN (thêm một người đạt đích…) không có bước định
           # giá kết cục — nêu rõ đơn vị tự nhiên là trả lời mục 13 («methods used to measure and value outcomes»)
           (_y("định giá kết cục", r"thoả dụng|thỏa dụng|utility|bộ (giá trị|trọng số)|value set|định giá|"
                                   r"đơn vị tự nhiên"),)),
    "14": (("kinh_te",), "bat_buoc", "Nêu cách định giá nguồn lực và chi phí.",
           (_y("định giá chi phí", r"chi phí (trực tiếp|gián tiếp|y tế|đơn vị)|đơn giá|định giá|biểu giá"),)),
    "15": (("kinh_te",), "bat_buoc", "Nêu năm giá, đơn vị tiền tệ và phương pháp quy đổi.",
           (_y("đơn vị tiền tệ/năm giá", r"VNĐ|\bVND\b|đồng|USD|năm (giá|\d{4})|quy đổi|lạm phát"),)),
    "16": (("kinh_te",), "bat_buoc", "Mô hình hoá: mô tả mô hình và lý do dùng.",
           (_y("mô tả mô hình", r"Markov|cây quyết định|vi mô phỏng|cấu trúc mô hình|trạng thái"),),
           r"Markov|cây quyết định|mô hình (kinh tế|mô phỏng)", "có mô hình kinh tế"),
    "17": (("kinh_te", "phan_tich"), "bat_buoc", "Mô tả phương pháp phân tích, ngoại suy, giả định.",
           (_y("phân tích/giả định", r"\bICER\b|giả định|ngoại suy|tỷ số chi phí"),)),
    "18": (("kinh_te", "phan_tich"), "bat_buoc", "Mô tả cách ước lượng khác biệt kết quả theo phân nhóm.",
           (_y("không đồng nhất theo phân nhóm", r"phân nhóm|nhóm nhỏ|không đồng nhất"),)),
    "19": (("kinh_te", "phan_tich"), "bat_buoc", "Mô tả phân bố tác động giữa các cá nhân/nhóm (công bằng).",
           # 23/11/2026 (luật «không cung cấp thông tin»): «không phân tích … theo nhóm/phân bố» là quyết định đã
           # khai, CHEERS 2022 cho phép; «chưa phân tích …» (để sau) chỉ nhận khi kèm lý do (`_PHAN_BO_KHAI`)
           (_y("tác động phân bố", _PHAN_BO_KHAI + r"|phân bố|công bằng|equity|nhóm (thu nhập|kinh tế)"),)),
    "20": (("kinh_te", "phan_tich"), "bat_buoc", "Mô tả phương pháp đặc trưng hoá bất định.",
           (_y("phân tích bất định", r"phân tích độ nhạy|xác suất|\bPSA\b|\bCEAC\b|bất định"),)),
    "21": (("kinh_te", "dao_duc", "pho_bien"), "bat_buoc", "Mô tả cách thu hút người bệnh/cộng đồng tham gia thiết kế.",
           (_y("sự tham gia của người bệnh", PPI),)),
    "22": (("du_kien_kq", "kinh_te"), "ke_hoach", "Lên kế hoạch báo cáo mọi tham số đầu vào kèm bất định và nguồn.",
           # 22/11/2026: siết — «bootstrap phi tham số» từng làm mục 22 «đạt» dù đề cương không có kế hoạch báo cáo
           # tham số đầu vào
           (_y("bảng tham số", r"(?<!phi )tham số|đầu vào"),)),
    "23": (("du_kien_kq", "kinh_te"), "ke_hoach", "Lên kế hoạch báo cáo chi phí, kết cục trung bình và tỷ số chi "
                                                  "phí–hiệu quả.",
           (_y("kết quả chính", r"\bICER\b|chi phí trung bình|tỷ số chi phí"),)),
    "24": (("du_kien_kq", "kinh_te"), "ke_hoach", "Lên kế hoạch mô tả ảnh hưởng của bất định lên kết quả.",
           (_y("ảnh hưởng bất định", r"độ nhạy|bất định|CEAC|tornado"),)),
    "25": ((), "bao_cao", "Báo cáo khác biệt do sự tham gia của người bệnh/cộng đồng.", ()),
    "26": (("ban_luan", "han_che"), "ke_hoach", "Bàn phát hiện, hạn chế, công bằng, khả năng suy rộng.",
           (_y("hạn chế", r"hạn chế", de_muc=True), _y("suy rộng", SUY_RONG))),
    "27": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
    "28": (("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Khai xung đột lợi ích.", (_y("xung đột lợi ích", XUNG_DOT),)),
}

# ═════════════════════════════════════ TREND 2004 (non_randomized — chỉ cảnh báo) ═════════════════════════════════════
_TREND_CHU_DE = {
    "1": "Title and abstract", "2": "Background", "3": "Participants", "4": "Interventions", "5": "Objectives",
    "6": "Outcomes", "7": "Sample size", "8": "Assignment method", "9": "Blinding (masking)", "10": "Unit of analysis",
    "11": "Statistical methods", "12": "Participant flow", "13": "Recruitment", "14": "Baseline data",
    "15": "Baseline equivalence", "16": "Numbers analyzed", "17": "Outcomes and estimation", "18": "Ancillary analyses",
    "19": "Adverse events", "20": "Interpretation", "21": "Generalizability", "22": "Overall evidence",
}
_TREND: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề/tóm tắt nêu cách phân bổ và quần thể.", ()),
    "2": (("dat_van_de", "tong_quan"), "bat_buoc", "Nêu cơ sở khoa học và lý thuyết làm nền cho can thiệp.",
          (_y("trích dẫn nguồn", TRICH_DAN), _y("lý thuyết nền", r"lý thuyết|khung (lý thuyết|khái niệm)|mô hình"))),
    "3": (("doi_tuong", "chon_mau", "dia_diem"), "bat_buoc", "Nêu tiêu chuẩn chọn, cách tuyển, nơi tuyển và thu thập.",
          (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True), _y("cách tuyển", r"tuyển|chọn mẫu|lấy mẫu"),
           _y("nơi", NOI))),
    "4": (("can_thiep",), "bat_buoc",
          "Mô tả can thiệp từng nhóm: nội dung, cách chuyển tải, người thực hiện, liều–thời lượng, hoạt động tăng tuân "
          "thủ.",
          # 05/12/2026 (trước–sau không nhóm chứng): «each study condition» — thiết kế một nhóm mô tả ĐIỀU KIỆN so sánh
          # (lần đo lúc vào / thời kỳ trước), không có nhóm; bậc thang cũng dùng «điều kiện chứng»
          (_y("nội dung can thiệp", r"nhóm can thiệp|can thiệp"),
           _y("nhóm/điều kiện so sánh", r"nhóm (chứng|so sánh)|điều kiện (chứng|so sánh)"),
           _y("liều/thời lượng", r"mỗi (ngày|tuần|tháng)|trong \d+ (ngày|tuần|tháng)|\d+\s*(buổi|lần)|thời lượng"),
           _y("người thực hiện", r"(do|bởi) .{0,60}(thực hiện|chuyển tải)|người thực hiện|điều dưỡng|bác sĩ|nhân "
                                 r"viên"),
           # 22/11/2026 (đối chiếu Bảng 1 bản gốc): cách và đơn vị chuyển tải, nơi chuyển tải, hoạt động tăng tuân thủ
           _y("cách/đơn vị chuyển tải", r"(qua|bằng) (điện thoại|tin nhắn|ứng dụng|tờ|video)|trực tiếp|theo nhóm|"
                                        r"nhóm nhỏ|từng (người|cá nhân)|cá nhân"),
           _y("nơi chuyển tải", NOI),
           _y("hoạt động tăng tuân thủ", r"tuân thủ|khuyến khích|hỗ trợ (đi lại|chi phí)"))),
    "5": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục tiêu cụ thể và giả thuyết.",
          (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE), _y("giả thuyết", r"giả thuyết"))),
    "6": (("bien_so", "cong_cu"), "bat_buoc", "Định nghĩa kết cục chính/phụ, cách thu thập, độ giá trị của công cụ.",
          (_y("kết cục chính", r"kết cục chính"), _y("cách thu thập", r"thu thập|đo|phỏng vấn|hồ sơ"),
           _y("độ giá trị công cụ", r"độ (giá trị|tin cậy)|đã (được )?(kiểm định|chuẩn hoá)|Cronbach|\[\d+"),
           # 22/11/2026 (đối chiếu Bảng 1 bản gốc): biện pháp nâng chất lượng đo
           _y("nâng chất lượng đo", r"kiểm soát chất lượng|bảo đảm chất lượng|chuẩn ho[áa]|hiệu chuẩn|tập huấn|"
                                    r"nhập (liệu )?kép|đối chiếu"))),
    "7": (("co_mau",), "bat_buoc", "Giải thích cách xác định cỡ mẫu (và phân tích giữa kỳ/quy tắc dừng nếu có).",
          (_y("công thức/phương pháp", CONG_THUC_CO_MAU), _y("cỡ mẫu cuối cùng", CO_MAU_CUOI))),
    "8": (("thiet_ke", "chon_mau", "can_thiep"), "bat_buoc",
          "Nêu đơn vị phân bổ, cách phân bổ và biện pháp giảm sai lệch do không ngẫu nhiên hoá.",
          # 08/12/2026 (lượt mn5, đọc tay + xoá dòng thật): «phân nhóm» khớp «giữ dạng liên tục — không phân nhóm»
          # của định nghĩa biến, «theo thời gian» khớp «đặc điểm không đổi theo thời gian», «hiệu chỉnh» khớp «không
          # hiệu chỉnh hiệp biến», «tương đồng» khớp «quần thể tương đồng về tiêu chuẩn chọn» ⇒ xoá dòng phân bổ/giảm
          # sai lệch thật mà mục vẫn đạt (xanh giả). Chỉ nhận câu nêu đơn vị/cách/cơ chế phân bổ, phân nhóm THEO một
          # quy tắc, hoặc biện pháp giảm sai lệch có thật (không đứng sau «không/chưa»).
          (_y("đơn vị/cách phân bổ",
              # 24/12/2026: nhãn đứng trước «không áp dụng» hoặc ô trống không phải là câu nêu cách phân bổ
              r"(đơn vị|cách|cơ chế)[^.;:]{0,30}(phân bổ|phân nhóm)\s*[:(](?![\s*]*(không áp dụng|…|⟨))|"
              r"phân (bổ|nhóm) (không ngẫu nhiên )?"
              r"(theo|xen kẽ)|đơn vị (can thiệp|phân bổ|phân nhóm) là"),
           _y("giảm sai lệch",
              r"ghép cặp|(?<!không )(?<!chưa )hiệu chỉnh|điểm xu hướng|propensity|(?<!không )phân tầng"
              r"|(?<!không )(?<!chưa )(đánh giá|so sánh) (sự )?tương đồng|(mời|tuyển) liên tiếp"
              r"|đối chứng của chính mình"))),
    "9": (("ngau_nhien", "sai_so", "can_thiep"), "bat_buoc", "Nêu ai được làm mù và cách làm mù (hoặc nêu không làm "
                                                             "mù).",
          (_y("làm mù", r"làm mù|che giấu|nhãn mở|không (thể )?làm mù"),)),
    # 08/12/2026 (đọc tay đề cương lượt trọn vòng một nhánh): «hỗn hợp» trần khớp dòng PHẦN MỀM khuôn của MỌI đề cương
    # («R … mô hình hỗn hợp, trọng số…») ⇒ mục 10 luôn xanh giả; chỉ nhận mô hình hỗn hợp có hiệu ứng ngẫu nhiên
    "10": (("phan_tich", "thiet_ke"), "bat_buoc", "Nêu đơn vị phân tích và cách xử lý khi khác đơn vị phân bổ.",
           (_y("đơn vị phân tích", r"đơn vị phân tích|mức (cá nhân|cụm)|hiệu chỉnh (gom )?cụm|\bICC\b|\bGEE\b|hỗn "
                                   r"hợp (với|có) (hệ số chặn|hiệu ứng) ngẫu nhiên"),)),
    "11": (("phan_tich",), "bat_buoc", "Mô tả phương pháp so sánh nhóm, phân tích bổ sung, dữ liệu thiếu, phần mềm.",
           (_y("phương pháp thống kê", PP_THONG_KE), _y("dữ liệu thiếu", DU_LIEU_THIEU),
            _y("phần mềm", r"phần mềm|\bSPSS\b|\bStata\b|\bSAS\b|\bR\b"),
            # 22/11/2026 (đối chiếu Bảng 1 bản gốc): phân tích bổ sung (phân nhóm, hiệu chỉnh)
            _y("phân tích bổ sung", r"phân nhóm|nhóm nhỏ|hiệu chỉnh|phân tích (bổ sung|độ nhạy)"))),
    "12": (("du_kien_kq", "quy_trinh"), "ke_hoach", "Lên kế hoạch sơ đồ luồng người tham gia.", (_y("sơ đồ "
                                                                                                    "luồng", SO_DO),)),
    "13": (("dia_diem", "thiet_ke"), "bat_buoc", "Nêu mốc thời gian tuyển và theo dõi.", (_y("mốc ngày", NGAY),)),
    "14": (("du_kien_kq",), "ke_hoach", "Lên kế hoạch bảng đặc điểm ban đầu theo nhóm.",
           (_y("bảng đặc điểm", r"Đặc điểm (chung|đối tượng|nền|ban đầu)", de_muc=True),)),
    "15": (("phan_tich", "du_kien_kq"), "ke_hoach", "Lên kế hoạch đánh giá tương đồng ban đầu và cách kiểm soát khác "
                                                    "biệt.",
           # 08/12/2026: «hiệu chỉnh» khớp cả «không hiệu chỉnh hiệp biến» (§5 của thiết kế một nhóm) ⇒ xanh giả.
           # Lượt mn5 (đọc tay bằng chứng): bản siết đầu vẫn khớp «không ước lượng hiệu ứng CẦN hiệu chỉnh» và «quần thể
           # tương đồng về tiêu chuẩn chọn» — chữ tình cờ, không phải kế hoạch. Chỉ nhận (a) kế hoạch đánh giá/so sánh
           # tương đồng, cân bằng hay đặc điểm ban đầu (không đứng sau «không/chưa»), hoặc (b) câu nêu KHÔNG ÁP DỤNG
           # kèm lý do «không có nhóm …» (thiết kế một nhóm/một nhánh — TREND cho phép nêu không áp dụng có lý do).
           (_y("tương đồng ban đầu",
               r"(?<!không )(?<!chưa )(đánh giá|so sánh|kiểm tra)( sự)? (tương đồng|cân bằng|khác biệt)"
               r"|(?<!không )(?<!chưa )(so sánh|mô tả) (các )?đặc điểm (nền|ban đầu|lúc vào)"
               r"|khác biệt (đặc điểm )?ban đầu|mất cân bằng|cân bằng (ban đầu|giữa)|\bSMD\b|chênh lệch chuẩn hoá"
               # hiệu chỉnh là cách kiểm soát khác biệt — trừ «không/chưa/cần hiệu chỉnh» và hiệu chỉnh Firth/liên
               # tục (kỹ thuật ước lượng, không phải kiểm soát khác biệt ban đầu)
               r"|(?<!không )(?<!chưa )(?<!cần )hiệu chỉnh(?! Firth)(?! liên tục)"
               r"|không có nhóm[^.;]{0,60}(tương đồng|cân bằng|khác biệt) ban đầu"),)),
    "16": (("phan_tich",), "ke_hoach", "Nêu mẫu số của từng phân tích, có theo ý định điều trị không.",
           (_y("quần thể phân tích", r"ý định điều trị|\bITT\b|theo đề cương|quần thể (chính|phân tích)"),)),
    "17": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo cỡ hiệu ứng kèm khoảng tin cậy.",
           (_y("khoảng tin cậy", r"KTC|khoảng tin cậy|\bCI\b"),)),
    "18": (("phan_tich", "du_kien_kq"), "ke_hoach", "Phân biệt phân tích định trước và thăm dò.",
           (_y("định trước/thăm dò", r"định trước|tiền định|xác định trước|thăm dò"),)),
    "19": (("du_kien_kq", "giam_sat", "dao_duc"), "ke_hoach", "Lên kế hoạch báo cáo tác dụng bất lợi theo nhóm.",
           (_y("bất lợi", r"bất lợi|ngoài ý muốn|không mong muốn"),)),
    "20": ((), "bao_cao", "Diễn giải kết quả so với giả thuyết.", ()),
    "21": (("han_che", "ban_luan"), "ke_hoach", "Bàn tính khái quát.", (_y("suy rộng", SUY_RONG),)),
    "22": ((), "bao_cao", "Diễn giải chung trong bối cảnh chứng cứ.", ()),
}

# ══════ ACCORD 2024 — báo cáo phương pháp đồng thuận (Gattrell 2024, PMID 38261576) — biến thể consensus_delphi ══════
# 16/12/2026 (phạm vi mọi loại nghiên cứu — loại 4/23 «consensus_delphi»): Bảng 4 của Gattrell WT và cs. PLoS Med
# 2024;21(1):e1004326 (PMID 38261576; PMC10805282; CC BY 4.0) đọc toàn văn qua PubMed Central 16/12/2026 — 35 mục: T1,
# I1–I3, M1–M21, R1–R5, D1–D2, O1–O3. Chỉ lưu mã mục + tên phần tiếng Anh của bảng (khoá chủ đề) + tiêu chí tiếng Việt
# do hệ viết. Đề cương chấm mục phương pháp (M) và kế hoạch báo cáo (R3, R4, D1); mục chỉ biết sau khi các vòng kết thúc
# (R2, R5, D2) là «bao_cao» — bài báo chấm bằng tiêu chí riêng (`tieu_chi_ban_thao._GHI_DE`).
_ACCORD_CHU_DE = {
    "T1": "Title", "I1": "Introduction", "I2": "Introduction", "I3": "Introduction",
    "M1": "Methods > Registration", **{f"M{i}": "Methods > Selection of SC and/or panelists" for i in range(2, 6)},
    **{f"M{i}": "Methods > Preparatory research" for i in range(6, 9)},
    **{f"M{i}": "Methods > Assessing consensus" for i in range(9, 20)},
    "M20": "Methods > Participation", "M21": "Methods > Participation",
    **{f"R{i}": "Results" for i in range(1, 6)}, "D1": "Discussion", "D2": "Discussion",
    "O1": "Other information", "O2": "Other information", "O3": "Other information",
}
#: tên phương pháp đồng thuận (ACCORD M9: Delphi, RAND/UCLA, nhóm danh nghĩa)
PP_DONG_THUAN = r"Delphi|RAND|UCLA|nhóm danh nghĩa|nominal group|đồng thuận chuyên gia"
_ACCORD: Dict[str, tuple] = {
    "T1": (("dau", "bia"), "bat_buoc", "Tên đề tài nêu đây là nghiên cứu đồng thuận và phương pháp đồng thuận.",
           (_y("phương pháp đồng thuận", PP_DONG_THUAN),)),
    "I1": (("dat_van_de", "tong_quan"), "bat_buoc", "Giải thích vì sao chọn phương pháp đồng thuận thay cho cách tiếp "
                                                    "cận khác.",
           (_y("phương pháp đồng thuận", PP_DONG_THUAN),
            _y("lý do (thiếu bằng chứng trực tiếp)", r"thiếu (bằng chứng|chứng cứ|hướng dẫn|tiêu chí)|chưa có (bằng "
                                                     r"chứng|chứng cứ|hướng dẫn|tiêu chí|bộ tiêu chí)|không (đủ|có) "
                                                     r"(bằng chứng|chứng cứ|thử nghiệm)"))),
    "I2": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục đích của đồng thuận, đối tượng sử dụng và phạm vi địa lý.",
           (_y("đối tượng sử dụng", r"dành cho|đối tượng sử dụng|người (dùng|sử dụng)|bác sĩ"),
            _y("phạm vi địa lý", r"phạm vi|toàn quốc|quốc gia|khu vực|tỉnh|tuyến|bệnh viện|cơ sở"))),
    "I3": (("dat_van_de", "tong_quan"), "bat_buoc", "Bản cập nhật của văn bản có trước: nêu vì sao cần cập nhật và dẫn "
                                                    "văn bản gốc.",
           (_y("trích dẫn văn bản gốc", TRICH_DAN),),
           r"cập nhật (bộ|hướng dẫn|tiêu chí|văn bản|đồng thuận)",
           "là bản cập nhật của một văn bản đồng thuận có trước"),
    "M1": (("pho_bien", "thiet_ke", "dao_duc"), "bat_buoc", "Nêu nền tảng đăng ký đề cương (đường dẫn, ngày) hoặc nêu "
                                                            "không đăng ký.",
           (_y("đăng ký/không đăng ký", r"đăng ký|không đăng ký"),)),
    "M2": (("thiet_ke", "nhan_luc", "nhom_nc"), "bat_buoc", "Mô tả vai trò và chuyên môn của người điều hành đồng "
                                                            "thuận.",
           (_y("ban điều hành", r"ban (điều hành|chỉ đạo)|chủ trì|nhóm điều phối"),)),
    "M3": (("doi_tuong", "thiet_ke", "chon_mau", "co_mau"), "bat_buoc", "Nêu tiêu chuẩn chọn thành viên hội đồng, lý "
                                                                        "do số thành viên và người chịu trách nhiệm "
                                                                        "chọn.",
           (_y("tiêu chuẩn chọn thành viên", r"tiêu chuẩn (lựa )?chọn|(chuyên gia|thành viên)[^.\n]{0,80}(kinh "
                                             r"nghiệm|chuyên ngành)"),
            _y("lý do số thành viên", r"\d+\s*(chuyên gia|thành viên|người phản hồi)|cỡ (mẫu|hội đồng)"))),
    "M4": (("chon_mau", "thiet_ke", "quy_trinh"), "bat_buoc", "Mô tả quy trình mời và tuyển thành viên.",
           (_y("cách mời", r"mời|thư mời|tuyển"),)),
    "M5": (("thiet_ke", "dao_duc"), "bat_buoc", "Nêu vai trò của người bệnh, người chăm sóc hoặc công chúng (hoặc nêu "
                                                "không có).",
           (_y("người bệnh/công chúng", r"người bệnh|công chúng|người chăm sóc"),)),
    "M6": (("thiet_ke", "tong_quan", "quy_trinh"), "bat_buoc", "Mô tả cách thu thông tin trước khi xây dựng danh sách "
                                                               "mục.",
           (_y("nguồn danh sách mục", r"tổng quan|y văn|phỏng vấn|khảo sát|hướng dẫn"),)),
    "M7": (("thiet_ke", "tong_quan", "quy_trinh"), "bat_buoc", "Mô tả chi tiết tìm y văn có hệ thống: chiến lược tìm "
                                                               "và ngày tìm.",
           (_y("chiến lược tìm", r"chiến lược tìm|từ khoá|từ khóa|cơ sở dữ liệu|PubMed|MEDLINE"),
            _y("ngày tìm", r"ngày tìm|tìm (đến|tới) (ngày|tháng)|\d{1,2}/\d{1,2}/\d{4}|tháng \d{1,2}/\d{4}")),
           r"tìm (kiếm )?(y văn )?có hệ thống|tổng quan hệ thống", "có tìm y văn có hệ thống để xây dựng mục"),
    "M8": (("thiet_ke", "tong_quan", "quy_trinh"), "bat_buoc", "Mô tả cách tóm tắt bằng chứng hiện có và có gửi cho "
                                                               "thành viên hay không.",
           (_y("tóm tắt bằng chứng", r"tóm tắt (bằng chứng|chứng cứ|y văn)|bản tóm tắt"),
            _y("gửi thành viên", r"gửi|cung cấp|kèm (theo )?phiếu"))),
    "M9": (("thiet_ke", "phan_tich", "quy_trinh"), "bat_buoc", "Mô tả phương pháp đồng thuận và điều chỉnh so với "
                                                               "phương pháp gốc.",
           (_y("phương pháp đồng thuận", PP_DONG_THUAN),
            _y("điều chỉnh so với gốc", r"cải biên|điều chỉnh|sửa đổi|modified|giữ nguyên"))),
    "M10": (("cong_cu", "thiet_ke"), "bat_buoc", "Mô tả cách trình bày từng mục, phương án trả lời, được giải thích "
                                                 "hay đề xuất mục mới không.",
            (_y("phương án trả lời", r"thang (điểm )?(\d|1[–-]9)|Likert|phương án trả lời"),
             _y("giải thích/đề xuất mục mới", r"giải thích|bình luận|đề xuất (thêm )?(mục|tiêu chí)|ý kiến (tự do|"
                                              r"thêm)"))),
    "M11": (("thiet_ke", "quy_trinh"), "bat_buoc", "Nêu mục tiêu của từng bước (vòng) đồng thuận.",
            (_y("mục tiêu từng vòng", r"(mỗi|từng) vòng|vòng (1|một|thứ nhất)[^.\n]{0,200}vòng (2|hai)"),)),
    "M12": (("thiet_ke", "phan_tich"), "bat_buoc", "Nêu định nghĩa đồng thuận định trước và lý do chọn định nghĩa đó.",
            (_y("định nghĩa đồng thuận", r"\d+\s*%[^.\n]{0,80}(chấm|đồng ý|7[–-]9)|đồng thuận (khi|là|được định "
                                         r"nghĩa)"),
             _y("lý do định nghĩa", r"Diamond|trung vị|theo (y văn|tổng quan)|lý do"))),
    "M13": (("thiet_ke", "phan_tich"), "bat_buoc", "Nêu mục đã đạt đồng thuận có được chấm lại ở vòng sau hay không.",
            (_y("chấm lại mục đã đạt", r"chấm lại|(không|vẫn) (được )?(đưa|chấm) lại|giữ (lại )?(ở|trong) vòng sau|"
                                       r"loại khỏi vòng sau"),)),
    "M14": (("thiet_ke", "quy_trinh", "cong_cu"), "bat_buoc", "Mô tả cách thu phản hồi ở từng vòng, cá nhân hay theo "
                                                              "nhóm.",
            (_y("hình thức thu", r"trực tuyến|phiếu (điện tử|giấy)|thư điện tử|email|họp"),
             _y("cá nhân/nhóm", r"cá nhân|độc lập|riêng (từng|rẽ)|theo nhóm|họp nhóm"))),
    "M15": (("phan_tich",), "bat_buoc", "Mô tả cách xử lý và tổng hợp phản hồi, kể cả bình luận tự do.",
            (_y("tổng hợp định lượng", r"trung vị|tứ phân vị|phần trăm|tỷ lệ"),
             _y("bình luận tự do", r"bình luận|ý kiến (tự do|mở)|phân tích (nội dung|chủ đề)"))),
    "M16": (("cong_cu", "quy_trinh", "thiet_ke"), "bat_buoc", "Mô tả việc thử trước phiếu và tài liệu (hoặc nêu "
                                                              "không thử).",
            (_y("thử phiếu", r"thử (trước|nghiệm) (phiếu|bộ câu hỏi|tài liệu)|thử phiếu|pilot|không thử"),)),
    "M17": (("thiet_ke", "quy_trinh", "phan_tich"), "bat_buoc", "Mô tả phản hồi cho thành viên sau mỗi vòng, định "
                                                                "lượng và định tính.",
            (_y("phản hồi nhóm", r"phản hồi (nhóm|cho (thành viên|hội đồng)|giữa các vòng)|kết quả (của )?vòng "
                                 r"trước"),
             _y("định lượng/định tính", r"phần trăm|trung vị|tỷ lệ|tóm tắt (bình luận|ý kiến)"))),
    "M18": (("thiet_ke", "dao_duc"), "bat_buoc", "Nêu ẩn danh: áp dụng ở đâu, với ai và cách bảo đảm.",
            (_y("ẩn danh", r"ẩn danh|không (công bố|biết) (danh tính|tên)"),)),
    "M19": (("thiet_ke", "nhan_luc"), "bat_buoc", "Nêu ban điều hành có tham gia quyết định (chấm điểm) của hội đồng "
                                                  "hay không.",
            (_y("ban điều hành có chấm điểm", r"(ban (điều hành|chỉ đạo)|chủ trì)[^.\n]{0,120}(không|có) (tham gia )?"
                                              r"(chấm|bỏ phiếu)"),)),
    "M20": (("thiet_ke", "quy_trinh", "chon_mau"), "bat_buoc", "Mô tả biện pháp khuyến khích phản hồi (nhắc, thù "
                                                               "lao).",
            (_y("nhắc/thù lao", r"nhắc|thù lao|bồi dưỡng"),)),
    "M21": (("thiet_ke", "cong_cu"), "bat_buoc", "Mô tả điều chỉnh để dễ tiếp cận (ngôn ngữ, bản dịch, tóm tắt dễ "
                                                 "hiểu).",
            (_y("ngôn ngữ/tiếp cận", r"tiếng Việt|ngôn ngữ|bản dịch|dễ (đọc|hiểu|tiếp cận)"),)),
    "R1": (("tien_do", "thiet_ke"), "ke_hoach", "Lên kế hoạch thời gian thực hiện từng vòng.",
           (_y("thời gian từng vòng", r"vòng[^.\n]{0,80}(tuần|tháng)|(tuần|tháng)[^.\n]{0,80}vòng"),)),
    "R2": ((), "bao_cao", "Giải thích mọi sai khác so với đề cương và lý do.", ()),
    "R3": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo số thành viên, tỷ lệ phản hồi và đặc điểm "
                                                    "thành viên ở từng vòng.",
           (_y("phản hồi từng vòng", r"(tỷ lệ|phần trăm|số) (thành viên )?phản hồi|phản hồi (từng|mỗi) vòng"),
            _y("đặc điểm thành viên", r"đặc điểm (thành viên|chuyên gia|hội đồng)|chuyên ngành|kinh nghiệm"))),
    "R4": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo kết quả cuối của quá trình đồng thuận "
                                                    "(thống kê tóm tắt, chủ đề tổng hợp).",
           (_y("thống kê tóm tắt", r"trung vị|tứ phân vị|phần trăm"),)),
    "R5": ((), "bao_cao", "Liệt kê mục được sửa hoặc bỏ trong quá trình đồng thuận, lý do và thời điểm.", ()),
    "D1": (("han_che", "ban_luan"), "ke_hoach", "Lên kế hoạch bàn điểm mạnh và hạn chế về phương pháp.",
           (_y("hạn chế", r"hạn chế|điểm mạnh"),)),
    "D2": ((), "bao_cao", "Bàn sự phù hợp của khuyến nghị với y văn sẵn có và lý do nếu khác.", ()),
    "O1": (("dao_duc", "kinh_phi", "bia", "thiet_ke"), "bat_buoc", "Nêu tổ chức bảo trợ hoặc tán thành và vai trò "
                                                                   "của họ (hoặc nêu không có).",
           (_y("tổ chức bảo trợ", r"bảo trợ|tán thành|không có tổ chức"),)),
    "O2": (("dao_duc", "kinh_phi", "bia"), "bat_buoc", "Nêu xung đột lợi ích của người điều hành và thành viên, cách "
                                                       "quản lý.",
           (_y("xung đột lợi ích", XUNG_DOT),)),
    "O3": (("kinh_phi", "bia", "dao_duc"), "bat_buoc", "Nêu nguồn kinh phí và vai trò nhà tài trợ.",
           (_y("nguồn kinh phí", KINH_PHI), _y("vai trò tài trợ", VAI_TRO_TAI_TRO)), None, "", True),
}

# ═════════════════════════════════════ CARE 2013 (case_report) ═════════════════════════════════════
_CARE: Dict[str, tuple] = {
    "1": ((), "bao_cao", "Tiêu đề có chữ «báo cáo ca» và hiện tượng quan tâm.", ()),
    "2": ((), "bao_cao", "Từ khoá.", ()), "3a": ((), "bao_cao", "Tóm tắt — giới thiệu.", ()),
    "3b": ((), "bao_cao", "Tóm tắt — trình bày ca.", ()), "3c": ((), "bao_cao", "Tóm tắt — kết luận.", ()),
    "4": (("dat_van_de", "tong_quan"), "bat_buoc", "Tóm tắt bối cảnh của ca, dẫn y văn liên quan.",
          (_y("trích dẫn nguồn", TRICH_DAN),)),
    "5a": (("trinh_bay_ca", "doi_tuong"), "bat_buoc", "Thông tin nhân khẩu học (khử định danh).",
           (_y("nhân khẩu học", r"tuổi|giới|nghề"),)),
    "5b": (("trinh_bay_ca",), "bat_buoc", "Triệu chứng chính.", (_y("triệu chứng", r"triệu chứng|lý do (vào viện|"
                                                                                   r"khám)"),)),
    "5c": (("trinh_bay_ca",), "bat_buoc", "Tiền sử bệnh, gia đình, tâm lý–xã hội; bệnh kèm và can thiệp trước kèm "
                                          "kết quả.",
           (_y("tiền sử", r"tiền sử"),
            _y("bệnh kèm/can thiệp trước", r"bệnh kèm|bệnh đồng mắc|điều trị trước|can thiệp trước|đã (từng )?(điều "
                                           r"trị|dùng)"))),
    "6": (("trinh_bay_ca",), "bat_buoc", "Phát hiện khám thực thể.", (_y("khám", r"khám"),)),
    "7": (("trinh_bay_ca", "tien_do"), "bat_buoc", "Mốc thời gian quan trọng (bảng/hình).",
          (_y("dòng thời gian", r"dòng thời gian|mốc thời gian|timeline"),)),
    "8a": (("trinh_bay_ca",), "bat_buoc", "Phương pháp chẩn đoán.", (_y("chẩn đoán", r"xét nghiệm|chẩn đoán hình ảnh|"
                                                                                     r"chẩn đoán"),)),
    "8b": (("trinh_bay_ca",), "bat_buoc", "Khó khăn trong chẩn đoán.", (_y("khó khăn chẩn đoán", r"khó khăn|thách "
                                                                                                 r"thức"),)),
    "8c": (("trinh_bay_ca",), "bat_buoc", "Lập luận chẩn đoán, chẩn đoán phân biệt.",
           (_y("chẩn đoán phân biệt", r"chẩn đoán phân biệt"),)),
    "8d": (("trinh_bay_ca",), "bat_buoc", "Đặc điểm tiên lượng (vd giai đoạn).", (_y("tiên lượng", r"tiên lượng|giai "
                                                                                                   r"đoạn"),),
           r"ung thư|giai đoạn|tiên lượng", "có yếu tố tiên lượng"),
    "9a": (("trinh_bay_ca", "can_thiep"), "bat_buoc", "Loại can thiệp, cách dùng, thay đổi can thiệp.",
           (_y("can thiệp/điều trị", r"điều trị|can thiệp"),
            _y("cách dùng (liều, thời gian)", r"liều|cách dùng|đường dùng|thời gian (dùng|điều trị)"),
            _y("thay đổi can thiệp (kèm lý do)", r"thay đổi|điều chỉnh|đổi (thuốc|phác đồ)"))),
    "10a": (("trinh_bay_ca",), "bat_buoc", "Diễn tiến theo dõi, kết cục, tuân thủ, biến cố bất lợi.",
            (_y("theo dõi/kết cục", r"theo dõi|kết cục|tái khám"),
             _y("tuân thủ và dung nạp", r"tuân thủ|dung nạp"),
             _y("biến cố bất lợi/ngoài dự kiến", r"biến cố|bất lợi|ngoài (ý muốn|dự kiến)|tác dụng (phụ|không mong "
                                                 r"muốn)"))),
    "11a": (("ban_luan",), "ke_hoach", "Điểm mạnh và hạn chế của xử trí ca.", (_y("hạn chế", r"hạn chế|điểm mạnh"),)),
    "11b": (("ban_luan",), "ke_hoach", "Y văn liên quan.", (_y("y văn", TRICH_DAN + r"|y văn"),)),
    "11c": (("ban_luan",), "ke_hoach", "Lý do của kết luận (kể cả quan hệ nhân quả).", (_y("lập luận", r"nhân quả|lý "
                                                                                                       r"do"),)),
    "11d": (("ban_luan",), "ke_hoach", "Bài học chính.", (_y("bài học", r"bài học|thông điệp"),)),
    "12": (("trinh_bay_ca", "ban_luan"), "ke_hoach", "Quan điểm của người bệnh.",
           (_y("quan điểm người bệnh", r"quan điểm|trải nghiệm|chia sẻ của người bệnh"),)),
    "13": (("dao_duc",), "bat_buoc", "Người bệnh đồng ý cho công bố.", (_y("đồng ý công bố", DONG_Y),)),
}

# ═════════════════════════════════════ COSMIN 2021 (kiểm định bộ câu hỏi/PROM) ═════════════════════════════════════
_COSMIN_CHU_DE = {
    "I1": "Name and describe the PROM", "I2": "Target population", "I3": "Original development citation",
    "I4": "State of knowledge & rationale", "I6": "Objectives and hypotheses", "GM1": "Study design",
    "GM2": "Participants", "GM3": "PROM administration", "GM4": "Data collection procedures",
    "GM5": "Power/sample size calculation", "GM6": "Statistical analyses", "GM7": "Missing data",
    "D3": "Strengths and limitations", "D4": "Generalizability", "O1": "Conflict of interest",
    "CV1": "Relevance", "CV2": "Comprehensiveness", "CV3": "Comprehensibility", "SV1": "Factor analyses (CTT PROMs)",
    "IC1": "Unit of measurement", "IC2": "Continuous scores", "CCV1": "Comparator group(s)",
    "R1": "PROM administrations", "R2": "Statistical analyses (reliability)", "CriV1": "Criterion",
    "ConV1": "Comparator instrument(s)", "ConV3": "Hypotheses (construct validity)",
}
GIA_TRI_NOI_DUNG = r"giá trị nội dung|\bCVI\b|phỏng vấn nhận thức|chuyên gia (đánh giá|thẩm định)"
PHAN_TICH_NHAN_TO = r"phân tích nhân tố|\bEFA\b|\bCFA\b"
CRONBACH = r"Cronbach|nhất quán nội tại|omega"
# «ICC» trơn KHÔNG dùng làm điều kiện: đề cương khảo sát có chọn mẫu cụm dùng ICC cho hiệu ứng gom cụm (C1a, 21/11/2026)
TEST_RETEST = (r"test[\s–-]*retest|đo lặp lại|độ tin cậy (lặp lại|test)|kappa|\bICC\b.{0,40}(lặp lại|hai lần đo|giữa "
               r"hai lần)")
GIA_TRI_GIA_THUYET = (r"giá trị (hội tụ|phân biệt)|(sự |tính )?hội tụ (với|giữa)|kiểm định giả thuyết (về )?giá trị|"
                      r"construct validity|convergent")
_COSMIN: Dict[str, tuple] = {
    "I1": (("cong_cu", "tong_quan"), "bat_buoc", "Giới thiệu bộ câu hỏi: tên, phiên bản, ngôn ngữ, cấu trúc, cách "
                                                 "chấm.",
           (_y("tên/nguồn bộ câu hỏi", r"bộ câu hỏi|thang|Mẫu số|Quyết định"),
            _y("cấu trúc/cách chấm", r"\d+\s*(câu|mục|phần|lĩnh vực)|thang (Likert|\d)|chấm điểm|cách tính điểm"))),
    "I2": (("cong_cu", "doi_tuong"), "bat_buoc", "Mô tả quần thể đích của bộ câu hỏi.",
           (_y("quần thể đích", r"dành cho|áp dụng (cho|với)|người bệnh|đối tượng"),)),
    "I3": (("cong_cu", "tong_quan"), "bat_buoc", "Dẫn bài phát triển gốc của bộ câu hỏi.", (_y("trích dẫn "
                                                                                               "gốc", TRICH_DAN),)),
    "I4": (("tong_quan", "cong_cu", "dat_van_de"), "bat_buoc",
           "Tóm lược hiểu biết về đặc tính đo lường của đúng phiên bản và lý do nghiên cứu.",
           (_y("đặc tính đo lường đã biết", r"độ (tin cậy|giá trị)|Cronbach|đã (được )?kiểm định|chưa (được )?kiểm "
                                            r"định"),)),
    "I6": (("muc_tieu", "cau_hoi", "cong_cu"), "bat_buoc", "Nêu mục tiêu và giả thuyết liên quan bộ câu hỏi.",
           (_y("mục tiêu về bộ câu hỏi", r"(kiểm định|đánh giá|thích ứng|chuẩn hoá).{0,80}(bộ câu hỏi|thang|công cụ)|"
                                         r"độ "
                                         r"(tin cậy|giá trị)"),)),
    "GM1": (("thiet_ke", "cong_cu"), "bat_buoc", "Nêu yếu tố then chốt của thiết kế kiểm định.",
            (_y("thiết kế kiểm định", r"cắt ngang|test[\s–-]*retest|dọc|kiểm định"),)),
    "GM2": (("doi_tuong", "chon_mau"), "bat_buoc", "Nêu cách chọn người tham gia và tiêu chuẩn chọn/loại.",
            (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True),)),
    "GM3": (("quy_trinh", "cong_cu"), "bat_buoc", "Mô tả bộ câu hỏi được thực hiện khi nào, ở đâu, phương tiện gì.",
            (_y("hình thức thực hiện", r"tự điền|phỏng vấn|giấy|điện tử|trực tuyến"),
             _y("thời điểm/nơi", r"(sau|trước|khi) (khám|ra viện|tư vấn)|tại (khu vực|phòng|quầy|khoa)|thời điểm"))),
    "GM5": (("co_mau", "cong_cu"), "bat_buoc", "Trình bày cỡ mẫu cho phân tích đặc tính đo lường (hoặc quy tắc kinh "
                                               "nghiệm).",
            (_y("cỡ mẫu cho kiểm định", r"(cỡ mẫu|số người).{0,160}(phân tích nhân tố|kiểm định|Cronbach|thử nghiệm|"
                                       r"test[\s–-]*retest)|(\d+|mười) (người|đối tượng|quan sát|phiếu) (cho|mỗi|trên) "
                                       r"(mỗi )?(câu|mục)"),)),
    "GM6": (("phan_tich", "cong_cu"), "bat_buoc", "Mô tả phân tích thống kê cho mọi đặc tính đo lường và ngưỡng đánh "
                                                  "giá.",
            (_y("phân tích đặc tính đo lường", CRONBACH + "|" + PHAN_TICH_NHAN_TO + "|" + GIA_TRI_NOI_DUNG),
             _y("ngưỡng chấp nhận", r"≥\s*0[,.]\d|ngưỡng|tối thiểu"))),
    "GM7": (("phan_tich", "cong_cu"), "bat_buoc", "Nêu cách xử lý dữ liệu thiếu.",
            (_y("dữ liệu thiếu", DU_LIEU_THIEU), _y("phương pháp xử lý", XU_LY_THIEU)), None, "", True),
    "D3": (("han_che",), "ke_hoach", "Bàn điểm mạnh, hạn chế, sai lệch tiềm ẩn của kiểm định.",
           (_y("hạn chế", HAN_CHE, de_muc=True),)),
    "D4": (("han_che", "ban_luan"), "ke_hoach", "Bàn khả năng khái quát sang quần thể khác.",
           (_y("suy rộng", SUY_RONG),)),
    "O1": (("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Khai xung đột lợi ích liên quan bộ câu hỏi.",
           (_y("xung đột lợi ích", XUNG_DOT),)),
    "CV1": (("cong_cu", "quy_trinh"), "bat_buoc", "Nêu cách hỏi người bệnh/chuyên gia về mức liên quan của từng câu.",
            (_y("đánh giá mức liên quan", r"liên quan|\bI-CVI\b|\bCVI\b|chuyên gia (đánh giá|"
                                          r"chấm)"),), GIA_TRI_NOI_DUNG,
            "kiểm định giá trị nội dung"),
    "CV2": (("cong_cu", "quy_trinh"), "bat_buoc", "Nêu cách hỏi về độ bao quát khái niệm then chốt.",
            (_y("độ bao quát", r"bao quát|đầy đủ|thiếu (khía cạnh|nội dung)|bổ sung câu"),), GIA_TRI_NOI_DUNG,
            "kiểm định giá trị nội dung"),
    "CV3": (("cong_cu", "quy_trinh"), "bat_buoc", "Nêu cách đánh giá mức dễ hiểu của câu hỏi, phương án trả lời.",
            (_y("độ dễ hiểu", r"dễ hiểu|hiểu (đúng|câu)|phỏng vấn nhận thức|diễn đạt"),), GIA_TRI_NOI_DUNG,
            "kiểm định giá trị nội dung"),
    "SV1": (("phan_tich", "cong_cu"), "bat_buoc", "Phân tích nhân tố: lý do, mô hình kiểm, giả định, tiêu chí phù hợp.",
            (_y("phân tích nhân tố", PHAN_TICH_NHAN_TO),
             _y("giả định/tiêu chí phù hợp", r"\bKMO\b|Bartlett|\bRMSEA\b|\bCFI\b|\bTLI\b|hệ số tải|eigenvalue|giá trị "
                                            r"riêng")), PHAN_TICH_NHAN_TO, "có phân tích nhân tố"),
    "IC1": (("phan_tich", "cong_cu"), "bat_buoc", "Nêu nhất quán nội tại cho từng thang/tiểu thang đơn chiều.",
            (_y("nhất quán nội tại theo thang", r"(từng|mỗi) (thang|tiểu thang|lĩnh vực|khía cạnh)|tiểu thang"),),
            CRONBACH, "có đánh giá nhất quán nội tại"),
    "IC2": (("phan_tich", "cong_cu"), "bat_buoc", "Nêu thống kê nhất quán nội tại (Cronbach alpha/omega) và ngưỡng.",
            (_y("alpha/omega", r"Cronbach|omega"), _y("ngưỡng", r"≥\s*0[,.]\d|ngưỡng")), CRONBACH,
            "có đánh giá nhất quán nội tại"),
    "CCV1": (("phan_tich", "cong_cu"), "bat_buoc", "Thích ứng văn hoá: mô tả nhóm so sánh và cỡ mẫu từng nhóm.",
             (_y("nhóm so sánh", r"nhóm (so sánh|ngôn ngữ)|đa nhóm|bất biến đo lường|\bDIF\b"),),
             r"thích ứng (văn ho[áa]|xuyên)|bất biến đo lường|\bDIF\b", "có kiểm định xuyên văn hoá"),
    "R1": (("quy_trinh", "cong_cu"), "bat_buoc", "Mô tả số lần đo, khoảng cách giữa các lần đo, điều kiện đo.",
           (_y("khoảng cách giữa lần đo", r"(sau|cách) \d+\s*(ngày|tuần)|khoảng cách"),), TEST_RETEST, "có đo độ tin "
                                                                                                       "cậy lặp lại"),
    "R2": (("phan_tich",), "bat_buoc", "Mô tả và biện minh phân tích độ tin cậy (mô hình ICC, kappa).",
           (_y("mô hình ICC/kappa", r"\bICC\b.{0,60}(mô hình|hai chiều|tuyệt đối|nhất quán)|kappa"),), TEST_RETEST,
           "có đo độ tin cậy lặp lại"),
    "CriV1": (("cong_cu", "phan_tich"), "bat_buoc", "Mô tả tiêu chuẩn đối chiếu và lý do chọn.",
              (_y("tiêu chuẩn đối chiếu", CHUAN_THAM_CHIEU + r"|tiêu chuẩn đối chiếu"),),
              r"giá trị tiêu chuẩn|criterion validity", "có kiểm định giá trị tiêu chuẩn"),
    "ConV1": (("cong_cu", "phan_tich"), "bat_buoc", "Mô tả công cụ so sánh theo khái niệm đo.",
              (_y("công cụ so sánh", r"công cụ (so sánh|đối chiếu)|thang (khác|đối chiếu)|hội tụ với (câu |chỉ số |"
                                     r"thang )?"
                                   r"[A-ZĐ]{0,3}\d|đối chiếu với (câu|thang|chỉ số|công cụ)"),),
              GIA_TRI_GIA_THUYET, "có kiểm định giả thuyết giá trị cấu trúc (hội tụ/phân biệt)"),
    "ConV3": (("cong_cu", "phan_tich", "cau_hoi"), "bat_buoc", "Nêu giả thuyết kèm chiều và độ lớn kỳ vọng.",
              (_y("giả thuyết chiều/độ lớn", r"giả thuyết.{0,160}(tương quan|cao hơn|thấp hơn|≥|r\s*[><=])"),),
              GIA_TRI_GIA_THUYET, "có kiểm định giả thuyết giá trị cấu trúc (hội tụ/phân biệt)"),
}

# ═══════════════════════ CONSORT 2010 mở rộng — thử nghiệm ngẫu nhiên theo cụm (Campbell 2012) ═══════════════════════
#: Chỉ các mục CÓ phần mở rộng cho cụm (mục chuẩn còn lại do SPIRIT 2025 đo). Mục kết quả (13a, 13b, 15, 16, 17a) là
#: `ke_hoach`: đề cương phải lên kế hoạch báo cáo ở cả mức cụm và mức cá nhân.
MUC_CUM = r"mức (cụm|cá nhân|phòng khám|cơ sở)"
_CONSORT_CUM_CHU_DE = {
    "1a": "Title", "1b": "Abstract", "2a": "Background", "2b": "Objectives", "3a": "Trial design",
    "4a": "Participants", "5": "Interventions", "6a": "Outcomes", "7a": "Sample size", "8b": "Sequence generation",
    "9": "Allocation concealment mechanism", "10a": "Implementation", "10b": "Implementation", "10c": "Implementation",
    "12a": "Statistical methods", "13a": "Participant flow", "13b": "Participant flow", "15": "Baseline data",
    "16": "Numbers analysed", "17a": "Outcomes and estimation", "21": "Generalisability",
}
_CONSORT_CUM: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu rõ thử nghiệm ngẫu nhiên theo cụm.",
           (_y("thiết kế cụm trong tiêu đề", r"theo cụm|cluster", de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt theo bảng tóm tắt của phần mở rộng cho thử nghiệm cụm.", ()),
    "2a": (("thiet_ke", "dat_van_de", "tong_quan"), "bat_buoc", "Nêu lý do dùng thiết kế cụm.",
           (_y("lý do thiết kế cụm", r"cụm.{0,200}(vì|do|nhằm|để|tránh|nhiễm chéo)|(nhiễm chéo|triển khai ở (cấp|mức) "
                                     r"(phòng khám|cơ sở|cụm|cộng đồng)).{0,200}cụm"),)),
    "2b": (("muc_tieu", "cau_hoi", "thiet_ke"), "bat_buoc", "Nêu mục tiêu ở mức cụm, mức cá nhân hay cả hai.",
           (_y("mức của mục tiêu", r"mục tiêu.{0,160}" + MUC_CUM + "|" + MUC_CUM + r".{0,160}mục tiêu"),)),
    "3a": (("thiet_ke", "doi_tuong"), "bat_buoc", "Định nghĩa cụm và cách các đặc điểm thiết kế áp vào cụm.",
           (_y("định nghĩa cụm", r"cụm là|mỗi cụm là|đơn vị ngẫu nhiên ho[áa] là"),)),
    "4a": (("doi_tuong", "chon_mau"), "bat_buoc", "Nêu tiêu chuẩn chọn cụm.",
           (_y("tiêu chuẩn chọn cụm", r"tiêu chuẩn (chọn|lựa chọn) (cụm|phòng khám|cơ sở|đơn vị)", de_muc=True),)),
    "5": (("can_thiep", "thiet_ke"), "bat_buoc", "Nêu can thiệp áp ở mức cụm, mức cá nhân hay cả hai.",
          (_y("mức của can thiệp", r"can thiệp.{0,160}" + MUC_CUM + "|" + MUC_CUM + r".{0,160}can thiệp"),)),
    "6a": (("bien_so", "thiet_ke"), "bat_buoc", "Nêu kết cục đo ở mức cụm, mức cá nhân hay cả hai.",
           (_y("mức của kết cục", r"kết cục.{0,160}" + MUC_CUM + "|" + MUC_CUM + r".{0,160}kết cục"),)),
    "7a": (("co_mau",), "bat_buoc",
           "Cỡ mẫu: phương pháp, số cụm, cỡ cụm (đều hay không đều), hệ số tương quan nội cụm (ICC) và bất định "
           "của ICC.",
           (_y("số cụm", r"\d+\s*(cụm|phòng khám|cơ sở)"),
            _y("cỡ cụm", r"\d+\s*người (mỗi|trong mỗi|một) (cụm|phòng khám|cơ sở)|\bm\s*=\s*\d+"),
            _y("cỡ cụm đều hay không đều", r"cỡ (cụm|chùm) (đều|không đều|bằng nhau|khác nhau)|cụm (đều|không đều)"),
            _y("ICC", r"\bICC\b|tương quan nội cụm"),
            _y("bất định của ICC", r"(ICC|tương quan nội cụm)[^.]{0,200}(dao động|khoảng|cận (trên|dưới)|"
                                   r"\d[,.]?\d*\s*[–-]\s*\d)"))),
    "8b": (("ngau_nhien",), "bat_buoc", "Nêu chi tiết phân tầng hoặc ghép cặp cụm.",
           (_y("phân tầng/ghép cặp", r"phân tầng|ghép cặp"),), r"phân tầng|ghép cặp", "có phân tầng hoặc ghép cặp"),
    "9": (("ngau_nhien",), "bat_buoc", "Nêu phân bổ theo cụm và mức giấu phân bổ (cụm, cá nhân hay cả hai).",
          (_y("phân bổ theo cụm", r"(phân bổ|ngẫu nhiên ho[áa]).{0,120}(cụm|phòng khám|cơ sở)"),
           _y("mức giấu phân bổ", r"(giấu|che giấu)[^.]{0,200}(cụm|phòng khám|cơ sở|cá nhân)|(cụm|phòng khám|cơ sở)"
                                  r"[^.]{0,120}trước khi tuyển"))),
    "10a": (("ngau_nhien",), "bat_buoc", "Nêu ai sinh trình tự, ai mời cụm tham gia và ai phân bổ cụm vào nhóm.",
            (_y("người sinh trình tự", r"(sinh|tạo|giữ) (trình tự|danh sách)"),
             _y("người mời/tuyển cụm", r"(mời|tuyển|đưa vào) (các )?(cụm|phòng khám|cơ sở)"),
             _y("người phân bổ cụm", r"(phân bổ|gán|thông báo nhánh)[^.]{0,80}(cụm|phòng khám|cơ sở)|"
                                     r"(cụm|phòng khám|cơ sở)[^.]{0,60}(được phân bổ|nhận nhánh)"))),
    "10b": (("chon_mau", "doi_tuong"), "bat_buoc",
            "Nêu cách đưa người tham gia vào cụm (liệt kê toàn bộ, chọn ngẫu nhiên, tuyển liên tiếp…).",
            (_y("cách đưa người vào cụm", r"(tuyển|chọn|lấy|liệt kê)[^.]{0,40}(liên tiếp|toàn bộ|ngẫu nhiên)[^.]{0,120}"
                                          r"(mỗi|từng|trong) (cụm|phòng khám|cơ sở)"),)),
    "10c": (("dao_duc", "ngau_nhien", "doi_tuong"), "bat_buoc",
            "Nêu xin đồng ý từ ai (đại diện cụm, từng người hay cả hai) và trước hay sau ngẫu nhiên hoá.",
            (_y("đồng ý ở mức cụm/cá nhân", r"(đồng ý|chấp thuận)[^.]{0,160}(cụm|phòng khám|cơ sở|lãnh đạo|đại diện)|"
                                            r"(lãnh đạo|đại diện)[^.]{0,120}(đồng ý|chấp thuận)"),
             _y("thời điểm so với ngẫu nhiên hoá", r"(trước|sau) (khi )?(ngẫu nhiên ho[áa]|phân bổ|được phân bổ)"))),
    "12a": (("phan_tich",), "bat_buoc", "Nêu cách tính đến cấu trúc cụm trong phân tích.",
            (_y("phân tích tính cụm", r"sai số chuẩn theo cụm|hiệu ứng hỗn hợp|\bGEE\b|đa tầng|cluster-robust|"
                                      r"tính (đến )?cấu trúc cụm"),)),
    "13a": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo số cụm được phân bổ, nhận can thiệp và đưa vào phân tích theo nhóm.",
            (_y("số cụm trong sơ đồ luồng", r"số (cụm|phòng khám|cơ sở)[^.]{0,200}(phân bổ|ngẫu nhiên)"),)),
    "13b": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo mất và loại ở cả mức cụm và mức cá nhân.",
            (_y("mất/loại ở hai mức", r"(mất|loại|rút)[^.]{0,160}(cụm|phòng khám|cơ sở)[^.]{0,80}(cá nhân|người)"),)),
    "15": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch mô tả đặc điểm nền ở mức cụm và mức cá nhân.",
           (_y("đặc điểm nền hai mức", r"(đặc điểm|nền)[^.]{0,160}" + MUC_CUM),)),
    "16": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo số cụm đưa vào từng phân tích.",
           (_y("số cụm phân tích", r"số (cụm|phòng khám|cơ sở)[^.]{0,200}(phân tích|đưa vào)"),)),
    "17a": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo kết quả ở mức cá nhân hoặc cụm và ICC ước tính cho kết cục chính.",
            (_y("ICC ước tính", r"(ICC|tương quan nội cụm)[^.]{0,120}(ước tính|ước lượng|kết cục chính)|"
                                r"(báo cáo|ước tính|ước lượng)[^.]{0,120}(ICC|tương quan nội cụm)"),)),
    "21": (("han_che", "ban_luan"), "ke_hoach", "Bàn khả năng suy rộng cho cụm và/hoặc cá nhân.",
           (_y("suy rộng cho cụm/cá nhân", r"(suy rộng|khái quát|áp dụng cho)[^.]{0,260}(cụm|phòng khám|cơ sở)"),)),
}

# ═════════════ CONSORT 2010 mở rộng — thử nghiệm không kém hơn/tương đương (Piaggio 2012) ═════════════
_CONSORT_NI_CHU_DE = {
    "1a": "Title", "1b": "Abstract", "2a": "Background", "2b": "Objectives", "4a": "Participants",
    "5": "Interventions", "6a": "Outcomes", "7a": "Sample size", "7b": "Interim analyses and stopping guidelines",
    "12a": "Statistical methods", "17a": "Outcomes and estimation", "22": "Interpretation",
}
KHONG_KEM = r"không kém hơn|tương đương|non-?inferiority|equivalence"
_CONSORT_NI: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu rõ thử nghiệm không kém hơn hoặc tương đương.",
           (_y("không kém hơn trong tiêu đề", KHONG_KEM, de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt theo bảng tóm tắt của phần mở rộng không kém hơn.", ()),
    "2a": (("thiet_ke", "dat_van_de", "tong_quan"), "bat_buoc", "Nêu lý do dùng thiết kế không kém hơn/tương đương.",
           (_y("lý do thiết kế không kém hơn", r"(không kém hơn|tương đương)[^.]{0,240}(vì|do|nhằm|để|lợi thế|tiện lợi|"
                                               r"giảm (đi lại|chi phí|gánh nặng|tác dụng)|ít (tốn|xâm lấn))"),)),
    "2b": (("muc_tieu", "cau_hoi", "co_mau"), "bat_buoc",
           "Nêu giả thuyết không kém hơn/tương đương, biên và lý do chọn biên.",
           (_y("giả thuyết kèm biên", r"(giả thuyết|H0|H1)[^\n]{0,200}(biên|điểm %|điểm phần trăm|Δ)"),
            _y("lý do chọn biên", r"biên[^.]{0,200}(dựa (trên|vào)|vì|giữ|\bM1\b|\bM2\b|hiệu ứng (của|đã))"))),
    "4a": (("doi_tuong", "thiet_ke", "tong_quan"), "bat_buoc",
           "Nêu người tham gia có tương tự quần thể của thử nghiệm đã xác lập hiệu quả của nhóm chứng không.",
           (_y("tương đồng quần thể", r"(quần thể|người tham gia)[^.]{0,160}(tương tự|tương đồng|giống|khác)"),)),
    "5": (("can_thiep", "thiet_ke"), "bat_buoc",
          "Nêu điều trị của nhóm chứng có giống điều trị trong thử nghiệm đã xác lập hiệu quả không.",
          (_y("tương đồng điều trị nhóm chứng", r"(nhóm chứng|điều trị (tham chiếu|chứng)|phác đồ chứng)[^.]{0,200}"
                                                r"(tương tự|tương đồng|giống|khác)"),)),
    "6a": (("bien_so", "thiet_ke"), "bat_buoc",
           "Nêu kết cục có giống thử nghiệm đã xác lập hiệu quả không và kết cục nào kiểm định không kém hơn hay vượt "
           "trội.",
           (_y("tương đồng kết cục", r"kết cục[^.]{0,160}(tương tự|tương đồng|giống|khác)"),
            _y("loại giả thuyết theo kết cục", r"(không kém hơn|tương đương|vượt trội)[^.]{0,120}kết cục (chính|phụ)|"
                                               r"kết cục (chính|phụ)[^.]{0,160}(không kém hơn|tương đương|vượt trội|"
                                               r"thăm dò)"))),
    "7a": (("co_mau",), "bat_buoc", "Cỡ mẫu tính theo tiêu chí không kém hơn/tương đương, nêu biên.",
           (_y("tiêu chí không kém hơn", r"không kém hơn|tương đương"), _y("biên", r"biên"))),
    "7b": (("phan_tich", "giam_sat", "dao_duc"), "bat_buoc",
           "Nếu có phân tích giữa kỳ: nêu quy tắc dừng áp cho kết cục nào và có liên quan giả thuyết không kém hơn "
           "không.",
           (_y("quy tắc dừng theo giả thuyết", r"(không kém hơn|tương đương)[^.]{0,160}(dừng|giữa kỳ)|(dừng|giữa kỳ)"
                                               r"[^.]{0,160}(không kém hơn|tương đương)"),),
           # «có phân tích giữa kỳ: không» (nhãn–giá trị của bản thảo G7) KHÔNG phải có phân tích giữa kỳ (22/11/2026)
           r"(có|tiến hành|thực hiện|dự kiến) phân tích giữa kỳ(?!\s*:\s*(không|chưa))", "có phân tích giữa kỳ"),
    "12a": (("phan_tich",), "bat_buoc", "Nêu dùng khoảng tin cậy một phía hay hai phía.",
            (_y("một/hai phía", r"(một|hai) phía"),)),
    "17a": (("phan_tich", "du_kien_kq"), "ke_hoach", "Lên kế hoạch trình bày ước lượng và khoảng tin cậy so với biên.",
            (_y("KTC so với biên", r"(khoảng tin cậy|KTC)[^.]{0,120}biên|biên[^.]{0,120}(khoảng tin cậy|KTC)"),)),
    "22": ((), "bao_cao", "Diễn giải theo giả thuyết không kém hơn; biện minh nếu kết luận vượt trội.", ()),
}
# ═══════════════════════ SANRA 2019 (chương TỔNG QUAN TÀI LIỆU của đề cương) ═══════════════════════
# VÌ SAO (22/11/2026, bác sĩ: «Tổng quan tài liệu đã có nền, hãy tiếp tục nâng cấp»): chương tổng quan của đề cương là
# một tổng quan TƯỜNG THUẬT (không hệ thống). Chuẩn đã kiểm định cho loại bài này là SANRA — Baethge C, Goldbeck-Wood
# S, Mertens S. Res Integr Peer Rev 2019;4:5 (PMID 30962953, PMC6434870, doi:10.1186/s41073-019-0064-8); tra PubMed
# 22/11/2026: giấy phép CC BY 4.0; `check_citation_retraction.py --pmid 30962953`: không rút bài. Sáu chủ đề mục chép
# từ phần Phương pháp của bài (được phép theo CC BY, có ghi công); thang chấm 0–2 và tài liệu «explanations and
# instructions» (Hình 1–2 của bài, dạng ảnh) KHÔNG lưu. Tiêu chí tiếng Việt và yếu tố do hệ viết cho ĐỀ CƯƠNG: mục 1
# (tầm quan trọng) tìm ở Đặt vấn đề + Tổng quan, mục 2 (mục tiêu) ở Mục tiêu/Câu hỏi, mục 3–6 ở chương Tổng quan.
# Mục 3 (mô tả tìm kiếm) đối chiếu PRISMA-S — Rethlefsen ML et al. J Med Libr Assoc 2021;109(2):174-200 (PMID 34285662;
# không rút bài 22/11/2026; metadata PMC không ghi giấy phép ⇒ không lưu nguyên văn) — CHỈ ba mục áp dụng được cho tổng
# quan tường thuật: mục 1 (tên nguồn/cơ sở dữ liệu), mục 8 (chiến lược tìm đầy đủ), mục 13 (ngày tìm). Các mục còn lại
# của PRISMA-S (đếm bản ghi, khử trùng, bình duyệt chiến lược…) thuộc tổng quan HỆ THỐNG, đã do PRISMA-P/PRISMA kiểm.
# Điều kiện áp dụng (đề cương có chương «TỔNG QUAN TÀI LIỆU») đăng ký ở `CHUAN_DIEU_KIEN` của bộ kiểm K17.
_SANRA_CHU_DE = {
    "1": "Explanation of the review's importance",
    "2": "Statement of the aims of the review",
    "3": "Description of the literature search",
    "4": "Referencing",
    "5": "Scientific reasoning",
    "6": "Presentation of relevant and appropriate endpoint data",
}
#: nguồn/cơ sở dữ liệu đã tra (PRISMA-S mục 1)
NGUON_TIM = (r"PubMed|MEDLINE|Europe PMC|Embase|Scopus|Web of Science|Cochrane|CINAHL|PsycINFO|LILACS|Crossref|"
             r"Google Scholar|ClinicalTrials\.gov|\bICTRP\b|OpenAlex|Semantic Scholar")
#: chiến lược tìm đầy đủ (PRISMA-S mục 8): thẻ trường của cơ sở dữ liệu, hoặc toán tử Boole VIẾT HOA nối nhóm từ khoá
#: (`(?-i:…)` — «and/or» viết thường trong tiêu đề tiếng Anh của bảng không phải câu tìm)
CAU_TIM = (r"\[(?:mesh|mh|tiab|ti|ab|tw|pt|majr|sh|la|dp)(?::noexp)?\]|(?-i:\b(?:AND|OR)\b)\s*\(|"
           r"\)\s*(?-i:\b(?:AND|OR|NOT)\b)|\"[^\"\n]{2,80}\"\s*(?-i:\b(?:AND|OR)\b)")
#: ngày tìm (PRISMA-S mục 13): ngày cụ thể; «tháng m/yyyy» hoặc khoảng tháng cũng nhận
NGAY_TIM = (r"\b\d{1,2}/\d{1,2}/(?:19|20)\d{2}\b|\btháng\s+\d{1,2}(?:\s*[–-]\s*\d{1,2})?(?:/|\s+năm\s+)(?:19|20)\d{2}"
            r"|\b(?:19|20)\d{2}-\d{2}-\d{2}\b")
#: tầm quan trọng của vấn đề với người đọc/thực hành (SANRA mục 1)
TAM_QUAN_TRONG = (r"gánh nặng|phổ biến|thường gặp|hàng đầu|cốt lõi|bắt buộc|ưu tiên|nguyên nhân (chính|hàng đầu)|"
                  r"tỷ lệ|tử vong|biến chứng|nguy cơ|chi phí|chất lượng (khám|chăm sóc|dịch vụ|điều trị)|khuyến cáo|"
                  r"tác hại|an toàn|rào cản")
#: loại/thiết kế của bằng chứng được dẫn (SANRA mục 5)
LOAI_BANG_CHUNG = (r"tổng quan hệ thống|phân tích gộp|thử nghiệm(?: lâm sàng)? (?:ngẫu nhiên|có đối chứng)|"
                   r"nghiên cứu (?:quan sát|cắt ngang|thuần tập|bệnh[\s–-]*chứng|mô tả|định tính)|cắt ngang|"
                   r"thuần tập|hướng dẫn (?:thực hành|lâm sàng)|đồng thuận|khảo sát (?:đa trung tâm|toàn quốc|tại)")
#: nhận định giới hạn của bằng chứng (SANRA mục 5): gián tiếp, chưa nhất quán, cỡ mẫu nhỏ, phạm vi đã tra
GIOI_HAN_BANG_CHUNG = (r"gián tiếp|chưa (?:nhất quán|thống nhất|đủ|có (?:số liệu|nghiên cứu|bằng chứng))|"
                       r"không nhất quán|cỡ mẫu nhỏ|bối cảnh khác|khác (?:quần thể|bối cảnh)|mức (?:độ )?chắc chắn|"
                       r"chất lượng bằng chứng|\bGRADE\b|chưa được (?:kiểm định|đánh giá)|trong phạm vi (?:đã )?tra")
#: số liệu kết cục (SANRA mục 6): tỷ lệ, ước lượng hiệu ứng, khoảng tin cậy, cỡ mẫu
SO_LIEU_KET_CUC = (r"\d+(?:[,.]\d+)?\s*%|\b(?:a?OR|a?PR|a?RR|a?HR|β|MD|SMD|AUROC|AUC)\s*[=:]?\s*[−-]?\d|"
                   r"(?:C-statistic|chỉ số C)(?:\s+trung bình)?\s*[=:]?\s*0[,.]\d|"
                   r"\bKTC\s*95|khoảng tin cậy|\d[\d.]*\s*(?:người bệnh|bệnh nhân|người tham gia)\b")
#: câu nêu số liệu (tỷ lệ/ước lượng hiệu ứng) — yếu tố CẤM khi câu không dẫn nguồn (SANRA mục 4)
SO_LIEU_CAN_NGUON = r"\d+(?:[,.]\d+)?\s*%|\b(?:a?OR|a?PR|a?RR|a?HR|β)\s*[=:]?\s*[−-]?\d"
_SANRA: Dict[str, tuple] = {
    "1": (("dat_van_de", "tong_quan"), "bat_buoc",
          "Nêu tầm quan trọng của vấn đề với người đọc/thực hành (gánh nặng, nguy cơ, chỉ số chất lượng, quy định) và "
          "đặt vấn đề trên nền y văn có dẫn nguồn.",
          (_y("tầm quan trọng của vấn đề", TAM_QUAN_TRONG), _y("trích dẫn nguồn", TRICH_DAN))),
    "2": (("muc_tieu", "cau_hoi"), "bat_buoc",
          "Nêu mục tiêu cụ thể (câu hỏi) mà đề tài trả lời — phần tổng quan được tổ chức để phục vụ các mục tiêu đó.",
          (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE),)),
    "3": (("tong_quan", "tim_kiem"), "bat_buoc",
          "Mô tả tìm kiếm tài liệu đủ để lặp lại — PRISMA-S phần áp dụng cho tổng quan tường thuật: tên nguồn đã tra "
          "(mục 1), chiến lược/câu tìm đầy đủ (mục 8), ngày tìm (mục 13).",
          (_y("nguồn đã tra (PRISMA-S 1)", NGUON_TIM), _y("chiến lược/câu tìm đầy đủ (PRISMA-S 8)", CAU_TIM),
           _y("ngày tìm (PRISMA-S 13)", NGAY_TIM))),
    "4": (("tong_quan",), "bat_buoc",
          "Nhận định then chốt có trích dẫn: tổng quan dẫn nguồn và không có câu nêu số liệu (tỷ lệ, ước lượng hiệu "
          "ứng) mà không dẫn nguồn.",
          (_y("trích dẫn nguồn", TRICH_DAN), _y("câu nêu số liệu không dẫn nguồn", SO_LIEU_CAN_NGUON, cam=True))),
    "5": (("tong_quan",), "bat_buoc",
          "Lập luận theo mức bằng chứng: nêu loại/thiết kế của nghiên cứu được dẫn và nhận định giới hạn của bằng "
          "chứng (gián tiếp, chưa nhất quán, cỡ mẫu nhỏ, phạm vi đã tra).",
          (_y("loại/thiết kế bằng chứng", LOAI_BANG_CHUNG), _y("giới hạn của bằng chứng", GIOI_HAN_BANG_CHUNG))),
    "6": (("tong_quan",), "bat_buoc",
          "Trình bày số liệu kết cục liên quan của nghiên cứu được dẫn (tỷ lệ, ước lượng hiệu ứng kèm khoảng tin cậy, "
          "cỡ mẫu) gắn với nguồn — cùng đoạn hoặc cùng dòng bảng.",
          (_y("số liệu kết cục", SO_LIEU_KET_CUC), _y("trích dẫn nguồn", TRICH_DAN)), None, "", True),
}
NGUON_CHUAN_THEM["SANRA 2019"] = (
    "Baethge C, Goldbeck-Wood S, Mertens S. Res Integr Peer Rev 2019;4:5 (PMID 30962953); mục 3 đối chiếu PRISMA-S — "
    "Rethlefsen ML et al. J Med Libr Assoc 2021;109(2):174-200 (PMID 34285662)")

# ═════════════════ CHUẨN BÁO CÁO CỦA BIẾN THỂ THIẾT KẾ (02/12/2026 — `bien_the_thiet_ke.BIEN_THE`) ═════════════════
# VÌ SAO (bác sĩ giao việc 02/12/2026: «Viết tiêu chí K17 cho 6 chuẩn báo cáo biến thể thiết kế»): lớp biến thể thiết
# kế (01/12/2026) gắn mỗi biến thể với chuẩn báo cáo riêng, nhưng K17 chỉ đo chuẩn của MÃ CHUỖI (SPIRIT cho
# stepped-wedge, PRISMA-P cho tổng quan ô…) — đề cương stepped-wedge thiếu sơ đồ trình tự hay tổng quan ô thiếu cách xử
# lý chồng lấn nghiên cứu gốc vẫn «đạt». Nay `kiem_chuan_de_cuong_theo_muc.chuan_ap_dung(…, bien_the=…)` cộng chuẩn của
# biến thể như chuẩn CƠ SỞ (lý do «thiết kế … · biến thể …»): đo được thì chặn mục thiếu, chưa đo được thì là lỗi.
# Như phần mở rộng CONSORT cụm: bảng chỉ gồm mục RIÊNG của biến thể — mục chung do chuẩn của mã chuỗi đo.
#
# NGUỒN — đọc toàn văn qua kênh PubMed/PMC được phép (công cụ MCP), giấy phép đọc bằng `get_copyright_status`
# (02/12/2026), lưu ngoài OneDrive ở `~/.ebm-worktrees/_du_lieu_chuan_bao_cao_20261121/`; `check_citation_retraction.py`
# (Retraction Watch + PubMed) 02/12/2026: cả 7 PMID dưới đây «OK».
#   · CONSORT-SW 2018 — Hemming K et al. BMJ 2018;363:k1614 (PMID 30413417; PMC6225589; CC BY-NC 4.0): NGUYÊN VĂN 40
#     dòng Bảng 3 qua `sinh_chuan_bien_the_items.py` → `chuan_bien_the_items.CONSORT_SW_2018_ITEMS`.
#   · PRIOR 2022 — Gates M et al. BMJ 2022;378:e070849 (PMID 35944924; PMC9361065; «Re-use permitted under CC BY-NC»):
#     NGUYÊN VĂN 46 dòng Bảng 2 → `chuan_bien_the_items.PRIOR_2022_ITEMS`.
#   · CONSORT crossover 2019 (thêm 04/12/2026) — Dwan K et al. BMJ 2019;366:l4378 (PMID 31366597; PMC6667942; CC BY-NC
#     4.0): NGUYÊN VĂN 37 dòng Bảng 1 → `chuan_bien_the_items.CONSORT_CROSSOVER_2019_ITEMS`; Retraction Watch + PubMed
#     04/12/2026 «OK».
#   · STROBE-MR 2021 — Skrivankova VW et al. JAMA 2021;326(16):1614-21 (PMID 34698778, © JAMA) và bản E&E BMJ
#     2021;375:n2233 (PMID 34702754; PMC8546498): siêu dữ liệu PMC ghi «CC BY 4.0» nhưng câu bản quyền ghi «No
#     commercial re-use» ⇒ giấy phép KHÔNG nhất quán ⇒ không lưu nguyên văn; đối chiếu từng mục với Bảng 3 của bản E&E,
#     chỉ lưu mã mục + tên phần tiếng Anh của bảng + tiêu chí do hệ viết.
#   · CENT 2015 (PMID 25976398), SPENT 2019 (PMID 32107202), PRISMA-ScR 2018 (PMID 30178033), PRISMA-NMA 2015
#     (PMID 26030634): 02/12 chưa đọc được qua kênh được phép (⚪); 11/12/2026 bác sĩ quyết TQ-10 «A» ⇒ đọc bảng
#     gốc bằng Chrome của bác sĩ, viết tiêu chí (khối «TQ-10» bên dưới) và gỡ khỏi `CHUAN_CHUA_CO_NGUON`.
# Chưa có văn bản đề cương nào của hệ thuộc biến thể (chưa đề tài thật nào khai biến thể); tiêu chí kiểm chứng trên văn
# bản mẫu trong `tests/test_k17_chuan_bien_the_20261202.py` (đạt + bỏ từng yếu tố ⇒ thiếu).

#: Chuẩn báo cáo của biến thể mà hệ CHƯA có nguồn bảng mục gốc đọc qua kênh được phép (chuẩn thuộc bản quyền nhà xuất
#: bản; tải toàn văn bị hook mạng chặn, kênh PubMed/PMC không có toàn văn) — K17 báo «chưa đo được» với lý do này, KHÔNG
#: viết mục từ trí nhớ. Gỡ dòng khi có bảng gốc (bác sĩ tự tải tệp, hoặc duyệt một lượt mạng ra ngoài) và đã viết tiêu
#: chí.
CHUAN_CHUA_CO_NGUON: Dict[str, str] = {}
# 08/12/2026 — phần mở rộng theo cấu phần AI / mô hình ngôn ngữ lớn / công bằng (`kiem_chuan_de_cuong_theo_muc.
# CHUAN_THEO_CAU_PHAN`): kích hoạt như chuẩn CƠ SỞ ⇒ chưa có tiêu chí thì K17 CHẶN (fail-closed). Nguồn đã tra PubMed.
_LY_DO_CHUA_CHEP = ("chưa có tiêu chí theo mục — bảng mục gốc chưa được chép nguyên văn và kiểm chứng vào hệ; "
                    "KHÔNG ĐO ĐƯỢC, không tính là đạt")
CHUAN_CHUA_CO_NGUON.update({
    "STARD-AI 2025": "STARD-AI (Sounderajah V et al. Nat Med 2025, PMID 40954311): " + _LY_DO_CHUA_CHEP,
    "SPIRIT-AI 2020": "SPIRIT-AI (Cruz Rivera S et al. Nat Med 2020, PMID 32908284): " + _LY_DO_CHUA_CHEP,
    "CONSORT-AI 2020": "CONSORT-AI (Liu X et al. Nat Med 2020, PMID 32908283): " + _LY_DO_CHUA_CHEP,
    "TRIPOD-LLM 2025": "TRIPOD-LLM (Gallifant J et al. Nat Med 2025, PMID 39779929): " + _LY_DO_CHUA_CHEP,
    "STROBE-Equity 2025": "STROBE-Equity (Dewidar O et al. BMJ 2025, PMID 40903054): " + _LY_DO_CHUA_CHEP,
})
NGUON_CHUAN_THEM.update({
    "STARD-AI 2025": ("Sounderajah V et al. Nat Med 2025, doi:10.1038/s41591-025-03953-8 (PMID 40954311); Author "
                      "Correction Nat Med 2026;32(9):3493 (PMID 42443516)"),
    "SPIRIT-AI 2020": ("Cruz Rivera S et al. Nat Med 2020, doi:10.1038/s41591-020-1037-7 (PMID 32908284); cùng bản BMJ "
                       "2020;370:m3210 (PMID 32907797)"),
    "CONSORT-AI 2020": ("Liu X et al. Nat Med 2020, doi:10.1038/s41591-020-1034-x (PMID 32908283); cùng bản BMJ "
                        "2020;370:m3164 (PMID 32909959)"),
    "TRIPOD-LLM 2025": "Gallifant J et al. Nat Med 2025, doi:10.1038/s41591-024-03425-5 (PMID 39779929)",
    "STROBE-Equity 2025": ("Dewidar O et al. BMJ 2025, doi:10.1136/bmj-2024-083882 (PMID 40903054); cùng bản JAMA Netw "
                           "Open 2025 (PMID 40899932)"),
})
NGUON_CHUAN_THEM.update({
    "CONSORT-SW 2018": "Hemming K et al. BMJ 2018;363:k1614 (PMID 30413417)",
    "PRIOR 2022": "Gates M et al. BMJ 2022;378:e070849 (PMID 35944924)",
    "CONSORT factorial 2023": ("Kahan BC et al. JAMA 2023;330(21):2106-14, doi:10.1001/jama.2023.19793 "
                               "(PMID 38051324; PMC7617336)"),
    "CONSORT crossover 2019": "Dwan K et al. BMJ 2019;366:l4378 (PMID 31366597)",
    "STROBE-MR 2021": "Skrivankova VW et al. JAMA 2021;326(16):1614-21 (PMID 34698778); E&E BMJ 2021 (PMID 34702754)",
})
NGUON_CHUAN_THEM.update({
    "CENT 2015": "Vohra S et al. BMJ 2015;350:h1738 (PMID 25976398)",
    "SPENT 2019": "Porcino AJ et al. BMJ 2020;368:m122 (PMID 32107202)",
    "PRISMA-ScR 2018": "Tricco AC et al. Ann Intern Med 2018;169(7):467-73 (PMID 30178033)",
    "PRISMA-NMA 2015": "Hutton B et al. Ann Intern Med 2015;162(11):777-84 (PMID 26030634)",
})
# 22/12/2026 — nghiên cứu ước lượng tỷ lệ hiện mắc/mới mắc (`kiem_chuan_de_cuong_theo_muc.CHUAN_THEO_CAU_PHAN`)
NGUON_CHUAN_THEM.update({
    "STROBE-EPIC 2026": ("Murthy S et al. Ann Intern Med 2026;179(9):1280-1289, doi:10.7326/ANNALS-25-02412 (PMID "
                         "42475690; PMC13571762 — Bảng 1 đã đối chiếu); đính chính PMID 42636454, chưa đọc được nội "
                         "dung"),
})
# 13/12/2026 — phần mở rộng có điều kiện (`kiem_chuan_de_cuong_theo_muc.CHUAN_DIEU_KIEN_THIET_KE`; bài báo:
# CONSORT-PRO 2013). Nguồn tra PubMed 13/12/2026 (metadata + tóm tắt), kiểm rút bài OK. Bảng mục gốc chưa chép nguyên
# văn vào hệ ⇒ ⚪ «chưa đo được»; chuẩn có điều kiện nên KHÔNG chặn, và không bao giờ tính là đạt.
CHUAN_CHUA_CO_NGUON.update({
    "SPIRIT-PRO 2018": "SPIRIT-PRO (Calvert M et al. JAMA 2018, PMID 29411037): " + _LY_DO_CHUA_CHEP,
    "CONSORT-PRO 2013": "CONSORT-PRO (Calvert M et al. JAMA 2013, PMID 23443445): " + _LY_DO_CHUA_CHEP,
    "GRIPP2 2017": "GRIPP2 (Staniszewska S et al. BMJ 2017, PMID 28768629): " + _LY_DO_CHUA_CHEP,
    "CHART 2025": "CHART (CHART Collaborative, BMC Med 2025, PMID 40745595): " + _LY_DO_CHUA_CHEP,
})
NGUON_CHUAN_THEM.update({
    "SPIRIT-PRO 2018": "Calvert M et al. JAMA 2018;319(5):483-494, doi:10.1001/jama.2017.21903 (PMID 29411037)",
    "CONSORT-PRO 2013": "Calvert M et al. JAMA 2013;309(8):814-22, doi:10.1001/jama.2013.879 (PMID 23443445)",
    "CONSORT Pilot 2016": "Eldridge SM et al. BMJ 2016;355:i5239, doi:10.1136/bmj.i5239 (PMID 27777223)",
    "SAGER 2016": ("Heidari S et al. Res Integr Peer Rev 2016;1:2, doi:10.1186/s41073-016-0007-6 (PMID 29451543); "
                   "Publisher Correction 2024 (PMID 39707570)"),
    "GRIPP2 2017": "Staniszewska S et al. BMJ 2017;358:j3453, doi:10.1136/bmj.j3453 (PMID 28768629)",
    "CHART 2025": ("CHART Collaborative. BMC Med 2025;23(1):447, doi:10.1186/s12916-025-04274-w (PMID 40745595); "
                   "JAMA Netw Open (PMID 40747871); Artif Intell Med (PMID 40753040); Br J Surg (PMID 40747825)"),
})
NGUON_DOI_CHIEU_BAN_IN_LAI["STROBE-MR 2021"] = (
    "đối chiếu từng mục với Bảng 3 của bản E&E PMC8546498 (giấy phép không nhất quán — không lưu nguyên văn)")

# ─────────────── CONSORT-SW 2018 (thử nghiệm ngẫu nhiên theo cụm bậc thang — biến thể stepped_wedge) ───────────────
#: Mục có nội dung riêng cho thiết kế cụm/bậc thang. Mục chuẩn của thử nghiệm (đăng ký, làm mù, tác hại…) do SPIRIT 2025
#: đo. Mục kết quả là `ke_hoach`: đề cương lên kế hoạch báo cáo theo trình tự và ở cả mức cụm, mức cá nhân.
BAC_THANG = r"bậc thang|stepped[\s-]?wedge"
TRINH_TU_SW = r"trình tự|lượt chuyển|nhóm chuyển"
NOI_CUM = r"(cụm|phòng khám|cơ sở|khoa)"
_CONSORT_SW: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu rõ thử nghiệm ngẫu nhiên theo cụm bậc thang.",
           (_y("thiết kế bậc thang trong tiêu đề", BAC_THANG, de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt theo bảng kiểm tóm tắt riêng của thử nghiệm cụm bậc thang.", ()),
    "2a": (("thiet_ke", "dat_van_de", "tong_quan"), "bat_buoc",
           "Nêu lý do dùng thiết kế cụm và lý do dùng thiết kế bậc thang.",
           (_y("lý do thiết kế cụm", r"cụm[^.]{0,200}(vì|do|nhằm|để|tránh|nhiễm chéo)|(nhiễm chéo|triển khai ở "
                                     r"(cấp|mức) (phòng khám|cơ sở|cụm|khoa|cộng đồng))[^.]{0,200}cụm"),
            _y("lý do thiết kế bậc thang", r"(" + BAC_THANG + r")[^.]{0,240}(vì|do|nhằm|để|cho phép|bảo đảm|không thể)|"
                                           r"(triển khai (dần|lần lượt|theo (giai đoạn|lộ trình))|mọi " + NOI_CUM
                                           + r" (đều )?(được|sẽ) nhận)[^.]{0,240}(" + BAC_THANG + ")"))),
    "3a": (("thiet_ke",), "bat_buoc",
           "Mô tả và vẽ sơ đồ thiết kế: định nghĩa cụm, số trình tự, số cụm ngẫu nhiên vào mỗi trình tự, số giai đoạn, "
           "thời gian giữa các bước, và người được đánh giá ở các giai đoạn là cùng người, người khác hay hỗn hợp.",
           (_y("định nghĩa cụm", r"cụm là|mỗi cụm là|đơn vị ngẫu nhiên ho[áa] là"),
            _y("số trình tự", r"\d+\s*(" + TRINH_TU_SW + ")"),
            _y("số cụm mỗi trình tự", r"\d+\s*" + NOI_CUM + r"\s*(mỗi|cho mỗi|trong mỗi|ở mỗi)\s*(" + TRINH_TU_SW
               + r"|bước)|(mỗi|từng) (" + TRINH_TU_SW + r"|bước)[^.]{0,60}\d+\s*" + NOI_CUM),
            _y("số giai đoạn", r"\d+\s*(giai đoạn|thời kỳ|kỳ đo)"),
            _y("thời gian giữa các bước", r"(mỗi (bước|giai đoạn)|giữa (các|hai) bước)[^.]{0,80}\d+\s*(ngày|tuần"
                                          r"|tháng)|"
                                          r"\d+\s*(ngày|tuần|tháng)\s*(mỗi|một|cho mỗi) (bước|giai đoạn)"),
            _y("cùng người hay khác người giữa các giai đoạn",
               r"cắt ngang lặp lại|đoàn hệ (trong cụm|đóng|mở)|cùng (những )?người[^.]{0,80}(giai đoạn|lần đo)|"
               r"người khác nhau[^.]{0,80}(giai đoạn|lần đo)|(giai đoạn|lần đo)[^.]{0,80}(cùng|khác) (những )?người"),
            _y("sơ đồ thiết kế", r"(" + SO_DO + r"|hình\s*\d|bảng\s*\d)[^.\n]{0,120}(bậc thang|trình tự|giai đoạn"
                                                r"|bước)|"
                                 r"(bậc thang|trình tự|giai đoạn|bước)[^.\n]{0,120}(" + SO_DO + r"|hình\s*\d)"))),
    "4a": (("doi_tuong", "chon_mau"), "bat_buoc", "Nêu tiêu chuẩn chọn cụm và tiêu chuẩn chọn người tham gia.",
           (_y("tiêu chuẩn chọn cụm", r"tiêu chuẩn (chọn|lựa chọn) (cụm|phòng khám|cơ sở|khoa|đơn vị)", de_muc=True),
            _y("tiêu chuẩn chọn người tham gia", r"tiêu chuẩn (chọn|lựa chọn) (người (tham gia|bệnh)|bệnh nhân|đối "
                                                 r"tượng)", de_muc=True))),
    "5": (("can_thiep", "thiet_ke"), "bat_buoc",
          "Mô tả điều kiện can thiệp và điều kiện chứng đủ để lặp lại, nêu can thiệp được duy trì hay lặp lại và áp ở "
          "mức cụm, mức cá nhân hay cả hai.",
          (_y("điều kiện chứng", r"(điều kiện|giai đoạn) (chứng|đối chứng|kiểm soát)|chăm sóc (thường quy|thông thường)"
                                 r"[^.]{0,120}(trước khi|chưa) chuyển"),
           _y("duy trì hay lặp lại", r"(duy trì|lặp lại|tiếp tục)[^.]{0,120}(can thiệp|sau khi chuyển)|"
                                     r"can thiệp[^.]{0,120}(được duy trì|được lặp lại|tiếp tục)"),
           _y("mức của can thiệp", r"can thiệp[^.]{0,160}" + MUC_CUM + "|" + MUC_CUM + r"[^.]{0,160}can thiệp"))),
    "7a": (("co_mau",), "bat_buoc",
           "Cỡ mẫu: cách xác định, phương pháp tính và tham số đủ để lặp lại phép tính; giả định về tương quan kết cục "
           "giữa người tham gia cùng cụm.",
           (_y("phương pháp tính cho bậc thang", r"Hussey|Hemming|Hooper|mô phỏng|(" + BAC_THANG + r")[^.]{0,160}(công "
                                                 r"thức|phương pháp tính|hiệu ứng thiết kế)"),
            _y("số cụm và số bước", r"\d+\s*" + NOI_CUM + r"[^.]{0,160}\d+\s*(bước|" + TRINH_TU_SW + r"|giai đoạn)|"
                                    r"\d+\s*(bước|" + TRINH_TU_SW + r"|giai đoạn)[^.]{0,160}\d+\s*" + NOI_CUM),
            _y("tương quan nội cụm", r"\bICC\b|tương quan nội cụm"))),
    "8a": (("ngau_nhien",), "bat_buoc", "Nêu phương pháp sinh phân bổ ngẫu nhiên các cụm vào các trình tự.",
           (_y("ngẫu nhiên hoá cụm vào trình tự", r"(ngẫu nhiên|bốc thăm|phần mềm|máy tính)[^.]{0,160}(" + TRINH_TU_SW
               + r"|thứ tự chuyển)|(" + TRINH_TU_SW + r"|thứ tự chuyển)[^.]{0,160}(ngẫu nhiên|bốc thăm)"),)),
    "8b": (("ngau_nhien",), "bat_buoc",
           "Nêu loại ngẫu nhiên hoá; chi tiết ngẫu nhiên hoá có ràng buộc hoặc phân tầng nếu dùng.",
           (_y("loại ngẫu nhiên hoá", r"ngẫu nhiên (ho[áa] )?(đơn giản|có ràng buộc|phân tầng|theo khối)|phân tầng|"
                                      r"ràng buộc"),)),
    "9": (("ngau_nhien",), "bat_buoc", "Nêu phân bổ dựa trên cụm và cách giấu phân bổ với các cụm cho tới sau khi"
                                       " tuyển.",
          (_y("phân bổ theo cụm", r"(phân bổ|ngẫu nhiên ho[áa])[^.]{0,120}" + NOI_CUM),
           _y("giấu phân bổ tới sau khi tuyển", r"(giấu|che giấu|không (được )?thông báo|chưa (được )?biết)[^.]{0,200}"
                                                r"(sau khi|đến khi|tới khi|cho đến khi) (tuyển|đã tuyển|hoàn tất"
                                                r" tuyển)"))),
    "10a": (("ngau_nhien",), "bat_buoc", "Nêu ai sinh lịch ngẫu nhiên, ai tuyển cụm và ai gán cụm vào trình tự.",
            (_y("người sinh lịch ngẫu nhiên", r"(sinh|tạo|giữ) (lịch|trình tự|danh sách)"),
             _y("người tuyển cụm", r"(mời|tuyển|đưa vào) (các )?" + NOI_CUM),
             _y("người gán cụm vào trình tự", r"(gán|phân bổ|thông báo)[^.]{0,80}" + NOI_CUM + r"[^.]{0,80}("
                                              + TRINH_TU_SW + ")|" + NOI_CUM + r"[^.]{0,60}(được gán|được phân bổ)[^.]"
                                              r"{0,60}(" + TRINH_TU_SW + ")"))),
    "10b": (("chon_mau", "doi_tuong"), "bat_buoc",
            "Nêu cách đưa người tham gia vào cụm (liệt kê toàn bộ, chọn ngẫu nhiên, tuyển liên tục hay tại một thời "
            "điểm) và ai tuyển hoặc xác định người tham gia.",
            (_y("cách đưa người vào cụm", r"(tuyển|chọn|lấy|liệt kê)[^.]{0,40}(liên tiếp|liên tục|toàn bộ|ngẫu nhiên|"
                                          r"tại (một )?thời điểm)[^.]{0,120}(mỗi|từng|trong) " + NOI_CUM),
             _y("người tuyển/xác định người tham gia", r"(điều tra viên|nhân viên|điều dưỡng|bác sĩ|nghiên cứu viên)"
                                                       r"[^.]{0,80}(tuyển|xác định|sàng lọc|mời)"))),
    "10c": (("dao_duc", "ngau_nhien", "doi_tuong"), "bat_buoc",
            "Nêu có xin đồng ý không, từ ai, khi nào và cho việc gì; có khác nhau giữa điều kiện can thiệp và chứng "
            "không.",
            (_y("đồng ý ở mức cụm/cá nhân", r"(đồng ý|chấp thuận)[^.]{0,160}(cụm|phòng khám|cơ sở|khoa|lãnh đạo|đại "
                                            r"diện|người tham gia)"),
             _y("thời điểm xin đồng ý", r"(trước|sau) (khi )?(ngẫu nhiên ho[áa]|phân bổ|chuyển|tuyển|thu thập)"),
             _y("khác nhau giữa hai điều kiện", r"(giống|như nhau|khác nhau|không khác)[^.]{0,120}(điều kiện|giai đoạn|"
                                                r"can thiệp và chứng)|(cả hai|mọi) (điều kiện|giai đoạn)"))),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp so sánh các điều kiện cho kết cục chính và phụ, kể cả cách tính đến hiệu ứng thời gian, "
            "cấu trúc cụm và đo lặp lại.",
            (_y("hiệu ứng thời gian", r"hiệu ứng (cố định )?(của )?(thời gian|giai đoạn)|xu hướng thời gian|"
                                      r"(điều chỉnh|hiệu chỉnh)[^.]{0,60}(thời gian|giai đoạn)"),
             _y("cấu trúc cụm", r"hiệu ứng ngẫu nhiên[^.]{0,40}cụm|hiệu ứng hỗn hợp|\bGEE\b|đa tầng|cluster-robust|"
                                r"tính (đến )?cấu trúc cụm"),
             _y("đo lặp lại", r"đo lặp lại|lặp lại trên cùng|cụm\s*[×x]\s*giai đoạn|tương quan (trong|theo) (người|cá "
                              r"nhân)", khi=r"đoàn hệ (trong cụm|đóng|mở)|cùng (những )?người[^.]{0,80}(giai đoạn|lần "
                                            r"đo)"))),
    "12b": (("phan_tich",), "bat_buoc", "Nêu phương pháp phân tích bổ sung (phân nhóm, độ nhạy, hiệu chỉnh).",
            (_y("phân tích bổ sung", r"phân tích (dưới nhóm|phân nhóm|độ nhạy|nhạy cảm|hiệu chỉnh|bổ sung)"),)),
    "13a": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo, theo điều kiện hoặc trình tự, số cụm và số người được đánh giá, phân bổ, nhận can "
            "thiệp và phân tích.",
            (_y("số cụm theo trình tự", r"số " + NOI_CUM + r"[^.]{0,200}(" + TRINH_TU_SW + r"|điều kiện|phân bổ)"),
             _y("số người tham gia", r"số (người( tham gia)?|bệnh nhân|đối tượng)[^.]{0,200}(phân tích|đánh giá|"
                                     r"tuyển)"))),
    "13b": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo mất và loại ở cả mức cụm và mức cá nhân kèm lý do.",
            # hai thứ tự: «mất/loại … cụm … cá nhân» hoặc «số cụm rút … và số cá nhân mất» — vẫn đòi đủ hai mức
            (_y("mất/loại ở hai mức", r"(mất|loại|rút)[^.]{0,160}" + NOI_CUM + r"[^.]{0,80}(cá nhân|người)|"
                + NOI_CUM + r"[^.]{0,40}(mất|loại|rút)[^.]{0,160}(cá nhân|người)"),
             _y("lý do mất/loại", r"(mất|loại|rút)[^.]{0,200}(lý do|nguyên nhân)|(lý do|nguyên nhân)[^.]{0,120}"
                r"(mất|loại|rút)"))),
    "14a": (("du_kien_kq", "tien_do", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo ngày của các bước, ngày bắt đầu can thiệp và sai lệch so với lịch dự kiến.",
            (_y("lịch các bước", r"(ngày|thời điểm|lịch)[^.]{0,120}(bước|chuyển|bắt đầu can thiệp)"),
             _y("sai lệch so với lịch", r"(sai lệch|chậm|lệch|thay đổi)[^.]{0,120}(lịch|ngày dự kiến|kế hoạch)"))),
    "15": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch mô tả đặc điểm nền ở mức cá nhân và mức cụm theo điều kiện hoặc trình tự.",
           (_y("đặc điểm nền hai mức", r"(đặc điểm|nền)[^.]{0,160}" + MUC_CUM),)),
    "16": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch báo cáo số quan sát và số cụm trong từng phân tích, và phân tích có theo lịch đã phân bổ"
           " không.",
           (_y("số quan sát/cụm phân tích", r"số (quan sát|" + NOI_CUM[1:-1] + r")[^.]{0,200}(phân tích|đưa vào)"),
            _y("theo lịch đã phân bổ", r"(theo|đúng) (lịch|trình tự) (đã )?(được )?phân bổ|theo phân bổ ban đầu|"
                                       r"ý định điều trị|\bITT\b"))),
    "17a": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo hiệu ứng ước tính kèm độ chính xác, cùng tương quan và hiệu ứng thời gian ước tính "
            "trong phân tích.",
            (_y("tương quan ước tính", r"(ICC|tương quan nội cụm|tương quan)[^.]{0,120}(ước tính|ước lượng)|"
                                       r"(báo cáo|ước tính|ước lượng)[^.]{0,120}(ICC|tương quan nội cụm)"),
             _y("hiệu ứng thời gian ước tính", r"(hiệu ứng|xu hướng) (của )?(thời gian|giai đoạn)[^.]{0,120}(ước tính|"
                                               r"ước lượng|báo cáo)|(báo cáo|ước tính|ước lượng)[^.]{0,120}(hiệu ứng|"
                                               r"xu hướng) (của )?(thời gian|giai đoạn)"))),
    "21": (("han_che", "ban_luan"), "ke_hoach", "Bàn khả năng suy rộng cho cụm và/hoặc cá nhân.",
           (_y("suy rộng cho cụm/cá nhân", r"(suy rộng|khái quát|áp dụng cho)[^.]{0,260}" + NOI_CUM),)),
    "26": (("dao_duc",), "bat_buoc",
           "Nêu hội đồng đạo đức phê duyệt; nếu miễn hoặc điều chỉnh yêu cầu đồng ý thì nêu lý do.",
           (_y("hội đồng đạo đức", HOI_DONG + r"|Hội đồng Y đức|phê duyệt đạo đức"),
            _y("lý do miễn/điều chỉnh đồng ý", r"(miễn|điều chỉnh)[^.]{0,120}đồng (ý|thuận)[^.]{0,240}(vì|do|lý do|"
                                               r"nhằm|bởi)", khi=MIEN_DONG_THUAN))),
}

# ─────────────── CONSORT crossover 2019 (thử nghiệm ngẫu nhiên bắt chéo — biến thể crossover) ───────────────
#: 04/12/2026 — mục ĐÃ SỬA cho thiết kế bắt chéo (dấu † ở Bảng 1 của Dwan 2019: 1a, 1b, 3a, 5, 7a, 10, 12a, 13a, 13b,
#: 15, 16, 17a, 19, 20). Mục chuẩn của thử nghiệm (đăng ký, làm mù, giám sát…) do SPIRIT 2025 đo. Mục kết quả là
#: `ke_hoach`: đề cương lên kế hoạch báo cáo riêng cho từng trình tự và từng giai đoạn, ước lượng từ so sánh trong
#: người.
BAT_CHEO = r"bắt chéo|cross[\s-]?over"
TRINH_TU_BC = r"trình tự|thứ tự (can thiệp|điều trị|dùng thuốc)"
GIAI_DOAN_BC = r"giai đoạn|kỳ điều trị"
TRONG_NGUOI = (r"so sánh trong (cùng )?(một )?(người|cá nhân|đối tượng|bệnh nhân)|trong (cùng )?(một )?(người|cá nhân|"
               r"đối tượng|bệnh nhân)|nội cá thể|within[\s-]?(participant|subject)")
#: «theo từng trình tự và từng giai đoạn» (hai thứ tự)
TRINH_TU_VA_GIAI_DOAN = (r"(" + TRINH_TU_BC + r")[^.]{0,80}(" + GIAI_DOAN_BC + r")|(" + GIAI_DOAN_BC + r")[^.]{0,80}("
                         + TRINH_TU_BC + ")")


def _cung_cau(neo: str, mau: str, xa: int = 200) -> str:
    """`neo` và `mau` trong CÙNG một câu (hai thứ tự) — mục 13a/13b/15 đều đòi «theo trình tự và giai đoạn» nhưng mỗi
    mục phải tự nói điều đó cho nội dung của mình, không mượn câu của mục khác."""
    return r"(" + neo + r")[^.]{0," + str(xa) + r"}(" + mau + r")|(" + mau + r")[^.]{0," + str(xa) + r"}(" + neo + ")"


_CONSORT_CROSSOVER: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu rõ thử nghiệm ngẫu nhiên bắt chéo.",
           (_y("thiết kế bắt chéo trong tiêu đề", BAT_CHEO, de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt nêu thiết kế bắt chéo và đủ thông tin theo bảng kiểm tóm tắt riêng (Bảng 2).", ()),
    "3a": (("thiet_ke",), "bat_buoc",
           "Nêu lý do chọn thiết kế bắt chéo và mô tả đặc điểm thiết kế: tỷ lệ phân bổ, số và độ dài giai đoạn, độ dài "
           "thời gian rửa thải, cách xem xét hiệu ứng mang sang.",
           (_y("lý do chọn thiết kế bắt chéo", r"(" + BAT_CHEO + r")[^.]{0,240}(vì|do|nhằm|để|cho phép|phù hợp)|"
                                               r"(bệnh (mạn|ổn định)|ổn định|hồi phục|hết tác dụng)[^.]{0,240}("
                                               + BAT_CHEO + ")"),
            _y("tỷ lệ phân bổ vào trình tự", r"\d+\s*:\s*\d+|tỷ lệ (phân bổ )?(ngang nhau|bằng nhau|cân bằng)"),
            _y("số giai đoạn", r"(\d+|hai|ba|bốn)\s*(" + GIAI_DOAN_BC + ")"),
            _y("độ dài mỗi giai đoạn", r"(mỗi|từng) (" + GIAI_DOAN_BC + r")[^.]{0,80}\d+\s*(ngày|tuần|tháng)|"
                                       r"\d+\s*(ngày|tuần|tháng)\s*(mỗi|cho mỗi|một) (" + GIAI_DOAN_BC + r")|("
                                       + GIAI_DOAN_BC + r") (kéo dài|dài)\s*\d+\s*(ngày|tuần|tháng)"),
            # thứ tự ngược chỉ nhận «2 tuần (để) rửa thải» liền nhau — «kéo dài 8 tuần; giữa hai giai đoạn có thời gian
            # rửa thải» là độ dài GIAI ĐOẠN, không phải độ dài rửa thải (đột biến bỏ «2 tuần» từng vẫn đạt)
            _y("thời gian rửa thải", r"(rửa thải|washout)[^.]{0,120}\d+\s*(ngày|tuần|tháng)|\d+\s*(ngày|tuần|tháng)"
                                     r"\s*(để |cho )?(rửa thải|washout)"),
            _y("xem xét hiệu ứng mang sang", r"mang sang|carry[\s-]?over"))),
    "5": (("can_thiep", "thiet_ke"), "bat_buoc",
          "Mô tả các can thiệp đủ để lặp lại, gồm cách và thời điểm dùng; mỗi người tham gia nhận lần lượt các can "
          "thiệp theo trình tự được phân bổ (không có «nhóm» nhận riêng một can thiệp).",
          (_y("mỗi người nhận lần lượt các can thiệp",
              r"(mỗi|từng|mọi) (người tham gia|người bệnh|bệnh nhân|đối tượng)[^.]{0,200}(cả hai|lần lượt|hai) (can "
              r"thiệp|phác đồ|chế độ|cách dùng)|(cả hai|lần lượt hai|lần lượt các) (can thiệp|phác đồ|chế độ|cách "
              r"dùng)[^.]{0,200}(mỗi|từng|mọi) (người|bệnh nhân|đối tượng)"),
           _y("cách và thời điểm dùng", r"(liều|thuốc)[^.]{0,160}(buổi (sáng|tối|trưa)|lúc \d|giờ|trước khi ngủ|sau "
                                        r"(khi )?(ăn|thức dậy)|mỗi ngày|hằng ngày)"))),
    "7a": (("co_mau",), "bat_buoc",
           "Nêu cách xác định cỡ mẫu có tính đến biến thiên trong người (so sánh trong người của thiết kế bắt chéo).",
           (_y("phương pháp tính cho bắt chéo", r"Julious|Senn|Jones và Kenward|" + _cung_cau(BAT_CHEO, r"công thức|"
                                                r"phương pháp tính|cỡ mẫu", 160)),
            _y("biến thiên trong người", _cung_cau(r"độ lệch chuẩn|phương sai|biến thiên|\bSD\b|σ", TRONG_NGUOI, 60)))),
    "10": (("ngau_nhien",), "bat_buoc",
           "Nêu ai sinh trình tự phân bổ ngẫu nhiên, ai tuyển người tham gia và ai gán người tham gia vào trình tự can "
           "thiệp.",
           (_y("người sinh trình tự ngẫu nhiên", r"(sinh|tạo|giữ) (lịch|trình tự|danh sách|bảng)"),
            _y("người tuyển người tham gia", r"(tuyển|mời|ghi danh|đưa vào|sàng lọc)[^.]{0,40}(người tham gia|người "
                                             r"bệnh|bệnh nhân|đối tượng)"),
            _y("người gán vào trình tự can thiệp", r"(gán|phân bổ|thông báo|mở phong bì)[^.]{0,120}(" + TRINH_TU_BC
               + r")|(" + TRINH_TU_BC + r")[^.]{0,80}(được gán|được phân bổ|được thông báo)"))),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp thống kê so sánh can thiệp cho kết cục chính và phụ phù hợp thiết kế bắt chéo — dựa trên "
            "so sánh trong người, có tính hiệu ứng giai đoạn.",
            (_y("so sánh trong người", TRONG_NGUOI + r"|(hiệu ứng ngẫu nhiên|sai số chuẩn( vững)? theo cụm|cụm)[^.]"
                                       r"{0,60}(người tham gia|người bệnh|bệnh nhân|cá nhân|đối tượng)|t ghép cặp"),
             _y("hiệu ứng giai đoạn", r"(hiệu ứng|ảnh hưởng)[^.]{0,30}(của )?(" + GIAI_DOAN_BC + r")|(điều chỉnh|hiệu "
                                      r"chỉnh)[^.]{0,60}(" + GIAI_DOAN_BC + r")|(" + GIAI_DOAN_BC + r")[^.]{0,40}("
                                      r"hiệp biến|biến điều chỉnh)"))),
    "13a": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo, riêng cho từng trình tự và từng giai đoạn, số người được phân bổ ngẫu nhiên, nhận "
            "can thiệp dự định và được phân tích kết cục chính.",
            (_y("số người phân bổ/nhận/phân tích", r"số (người( tham gia)?|bệnh nhân|đối tượng)[^.]{0,200}(phân bổ|"
                                                   r"nhận|phân tích)"),
             _y("theo trình tự và giai đoạn", _cung_cau(r"phân bổ|nhận can thiệp|phân tích", TRINH_TU_VA_GIAI_DOAN)))),
    "13b": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo số người bị loại ở mỗi bước kèm lý do, riêng cho từng trình tự và từng giai đoạn.",
            (_y("mất/loại theo trình tự và giai đoạn", _cung_cau(r"loại|mất|rút|bỏ cuộc", TRINH_TU_VA_GIAI_DOAN)),
             _y("lý do mất/loại", r"(loại|mất|rút|bỏ cuộc)[^.]{0,200}(lý do|nguyên nhân)|(lý do|nguyên nhân)[^.]{0,120}"
                                  r"(loại|mất|rút|bỏ cuộc)"))),
    "15": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch bảng đặc điểm nền nhân khẩu và lâm sàng theo trình tự và giai đoạn.",
           (_y("đặc điểm nền theo trình tự và giai đoạn",
               _cung_cau(r"đặc điểm (nền|ban đầu)|nền", TRINH_TU_VA_GIAI_DOAN)),)),
    "16": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch báo cáo số người (mẫu số) trong từng phân tích và phân tích có theo trình tự đã phân bổ ban "
           "đầu không.",
           (_y("số người trong từng phân tích", r"số (người( tham gia)?|bệnh nhân|đối tượng|quan sát)[^.]{0,200}(mỗi|"
                                                r"từng) phân tích|mẫu số"),
            _y("theo trình tự đã phân bổ", r"(theo|đúng) (trình tự|nhóm|lịch) (đã )?(được )?phân bổ|phân bổ ban đầu|"
                                           r"ý định điều trị|\bITT\b"))),
    "17a": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo hiệu ứng ước tính kèm độ chính xác dựa trên so sánh trong người, và (khuyến nghị) "
            "kết quả của từng can thiệp ở từng giai đoạn.",
            (_y("ước lượng từ so sánh trong người kèm độ chính xác",
                _cung_cau(r"khoảng tin cậy|\bKTC\b|\bCI\b|độ chính xác", TRONG_NGUOI)),
             _y("kết quả từng can thiệp ở từng giai đoạn", r"(từng|mỗi) can thiệp[^.]{0,80}(từng|mỗi|cả hai) ("
                                                           + GIAI_DOAN_BC + r")|(từng|mỗi) (" + GIAI_DOAN_BC
                                                           + r")[^.]{0,80}(từng|mỗi|hai) can thiệp|(can thiệp|trình "
                                                             r"tự)\s*[×x]\s*(" + GIAI_DOAN_BC + ")"))),
    "19": (("giam_sat", "du_kien_kq", "quy_trinh"), "ke_hoach",
           "Lên kế hoạch mô tả tác hại theo cách tính đến thiết kế: quy biến cố về can thiệp và giai đoạn xảy ra, kể "
           "cả thời gian rửa thải.",
           (_y("biến cố quy theo giai đoạn/can thiệp", _cung_cau(r"biến cố|tác dụng (không mong muốn|phụ)|tác hại",
                                                                 GIAI_DOAN_BC + r"|rửa thải|can thiệp đang (dùng|"
                                                                 r"nhận)")),)),
    "20": (("han_che", "ban_luan"), "ke_hoach", "Bàn hạn chế của thử nghiệm, gồm khả năng còn hiệu ứng mang sang.",
           (_y("hiệu ứng mang sang trong phần hạn chế", r"mang sang|carry[\s-]?over"),)),
}

# ─────────────── PRIOR 2022 (tổng quan của các tổng quan hệ thống — biến thể umbrella_review) ───────────────
#: Mục riêng của tổng quan ô. Mục chung của đề cương tổng quan hệ thống (đăng ký, nguồn tìm, chiến lược tìm, quy trình
#: chọn, trích xuất, tổng hợp) do PRISMA-P 2015 đo.
TONG_QUAN_O = r"tổng quan ô|tổng quan (của|về) (các )?tổng quan|overview of (systematic )?reviews|umbrella review"
NC_GOC_BO_SUNG = r"nghiên cứu gốc bổ sung|bổ sung (các |thêm )?nghiên cứu gốc"
LAY_TU_TONG_QUAN = (r"(lấy|thu thập|trích|dùng|sử dụng)[^.]{0,80}(từ|theo|của) (các )?tổng quan|đánh giá lại|"
                    r"tự đánh giá|đánh giá mới")
_PRIOR: Dict[str, tuple] = {
    "1": (("dau",), "bat_buoc", "Tiêu đề nêu đây là tổng quan của các tổng quan (tổng quan ô).",
          (_y("tổng quan ô trong tiêu đề", TONG_QUAN_O, de_muc=True),)),
    "2": ((), "bao_cao", "Tóm tắt đầy đủ và chính xác mục đích, phương pháp, kết quả của tổng quan ô.", ()),
    "3": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
          "Nêu lý do thực hiện tổng quan ô trong bối cảnh hiểu biết hiện có.",
          (_y("lý do tổng quan ô", r"(lý do|cần"
                                   r" thiết)[^.]{0,160}(" + TONG_QUAN_O + r")|(" + TONG_QUAN_O + r")[^.]{0,200}"
                                   r"(vì|do|nhằm|để|cần thiết)|(nhiều|các) tổng quan hệ thống[^.]{0,200}(mâu thuẫn"
                                   r"|khác "
                                   r"nhau|không thống nhất|rời rạc|chưa (được )?tổng hợp)"),)),
    "5a": (("doi_tuong", "chon_nc"), "bat_buoc",
           "Nêu tiêu chuẩn chọn và loại; nêu có đưa nghiên cứu gốc bổ sung không, nếu có thì nêu lý do.",
           (_y("tiêu chuẩn chọn", r"Tiêu chuẩn (lựa )?chọn", de_muc=True),
            _y("tiêu chuẩn loại", r"Tiêu chuẩn loại", de_muc=True),
            _y("có/không đưa nghiên cứu gốc bổ sung", NC_GOC_BO_SUNG + r"|chỉ (đưa vào|gồm|tổng hợp) (các )?tổng quan|"
                                                       r"không (đưa|tìm) (thêm )?(các )?nghiên cứu gốc"),
            _y("lý do đưa nghiên cứu gốc bổ sung", r"(" + NC_GOC_BO_SUNG + r")[^.]{0,200}(vì|do|nhằm|để|khi)",
               khi=NC_GOC_BO_SUNG))),
    "5b": (("doi_tuong", "chon_nc"), "bat_buoc",
           "Nêu định nghĩa «tổng quan hệ thống» dùng trong tiêu chuẩn chọn.",
           (_y("định nghĩa tổng quan hệ thống", r"(định nghĩa|được coi là|được xem là|tiêu chí xác định)[^.]{0,160}"
                                                r"tổng quan hệ thống|tổng quan hệ thống[^.]{0,60}(là|được định nghĩa|"
                                                r"khi (có|đáp ứng))"),)),
    "8b": (("chon_nc", "quy_trinh"), "bat_buoc",
           "Nêu cách nhận diện và xử lý chồng lấn về quần thể, can thiệp, so sánh, kết cục giữa các tổng quan khi "
           "chọn.",
           (_y("nhận diện chồng lấn PICO", r"chồng lấn[^.]{0,160}(quần thể|can thiệp|so sánh|kết cục|PICO|câu hỏi)|"
                                           r"(quần thể|can thiệp|kết cục|PICO)[^.]{0,120}chồng lấn"),
            _y("cách xử lý khi chọn", r"(chọn|giữ|ưu tiên)[^.]{0,120}(tổng quan )?(mới nhất|chất lượng (cao|tốt) (nhất|"
                                      r"hơn)|đầy đủ nhất|toàn diện nhất)|giữ (lại )?(tất cả|mọi) tổng quan"))),
    "9b": (("trich_xuat", "phan_tich", "tong_hop"), "bat_buoc",
           "Nêu cách nhận diện, xử lý chồng lấn nghiên cứu gốc giữa các tổng quan, và cách minh hoạ/định lượng mức "
           "chồng lấn cho từng kết cục.",
           (_y("chồng lấn nghiên cứu gốc", r"chồng lấn (các )?nghiên cứu gốc|nghiên cứu gốc[^.]{0,80}chồng lấn"),
            _y("minh hoạ/định lượng chồng lấn", r"ma trận trích dẫn|\bCCA\b|tỷ lệ phủ (đã )?hiệu chỉnh|corrected "
                                                r"covered area|GROOVE"))),
    "9c": (("trich_xuat", "phan_tich"), "bat_buoc",
           "Nêu cách xử lý dữ liệu không thống nhất giữa các tổng quan khi trích xuất.",
           (_y("dữ liệu không thống nhất", r"(dữ liệu|kết quả|số liệu)[^.]{0,80}(không (khớp|thống nhất|nhất quán)"
                                           r"|khác "
                                           r"nhau|mâu thuẫn)[^.]{0,160}(giữa|ở) (các )?tổng quan"),
            _y("cách xử lý", r"(đối chiếu|kiểm tra|tra|quay lại) (với )?(bài|nghiên cứu) gốc|ưu tiên[^.]{0,80}tổng"
                             r" quan"))),
    "11a": (("nguy_co",), "bat_buoc",
            "Nêu phương pháp đánh giá nguy cơ sai lệch/chất lượng phương pháp của các tổng quan đưa vào.",
            (_y("công cụ đánh giá tổng quan", r"AMSTAR[\s-]?2|\bROBIS\b"),
             _y("cách tiến hành", r"(hai|2) (người|nghiên cứu viên)[^.]{0,120}(độc lập|đánh giá)|độc lập|bất đồng"))),
    "11b": (("nguy_co",), "bat_buoc",
            "Nêu cách lấy (từ tổng quan) hoặc đánh giá nguy cơ sai lệch của nghiên cứu gốc; lý do khi không đánh giá "
            "lại đánh giá thiếu hoặc sai sót.",
            (_y("nguy cơ sai lệch nghiên cứu gốc", r"(nguy cơ sai lệch|chất lượng)[^.]{0,80}(của )?(các )?nghiên cứu "
                                                   r"gốc"),
             _y("lấy từ tổng quan hay đánh giá lại", LAY_TU_TONG_QUAN),
             _y("lý do khi không đánh giá lại", r"(không|chưa) đánh giá lại[^.]{0,160}(vì|do|lý do)|(đánh giá lại|tự "
                                                r"đánh giá)[^.]{0,120}khi[^.]{0,80}(thiếu|không đầy đủ|sai sót|không "
                                                r"có)"))),
    "11c": (("nguy_co",), "bat_buoc", "Nêu phương pháp đánh giá nguy cơ sai lệch của nghiên cứu gốc bổ sung.",
            # công cụ phải nói CHO nghiên cứu gốc bổ sung (cùng đoạn) — «công cụ» chung chung hay AMSTAR của tổng quan
            # không tính
            (_y("công cụ cho nghiên cứu gốc", r"RoB[\s-]?2|ROBINS|Newcastle|\bJBI\b|QUADAS|công cụ (đánh giá )?"
                                              r"(nguy cơ sai lệch|chất lượng)"),
             _y("áp cho nghiên cứu gốc bổ sung", NC_GOC_BO_SUNG)),
            NC_GOC_BO_SUNG, "có đưa nghiên cứu gốc bổ sung", True),
    "13": (("nguy_co", "tong_hop", "phan_tich"), "bat_buoc",
           "Nêu cách lấy hoặc đánh giá nguy cơ sai lệch do thiếu kết quả (sai lệch báo cáo) ở mức tổng quan, nghiên"
           " cứu "
           "gốc và nghiên cứu gốc bổ sung.",
           (_y("sai lệch báo cáo", r"sai lệch (do )?(báo cáo|công bố|thiếu kết quả)|thiên lệch (báo cáo|công bố)|"
                                   r"reporting bias|kết quả (bị )?thiếu"),
            _y("các mức đánh giá", r"(mức|cấp|ở) (các )?tổng quan[^.]{0,120}nghiên cứu gốc|nghiên cứu gốc[^.]{0,120}"
                                   r"(mức|cấp|ở) (các )?tổng quan"))),
    "14": (("tong_hop", "nguy_co", "phan_tich"), "bat_buoc",
           "Nêu cách lấy (từ tổng quan) hoặc đánh giá độ chắc chắn của bằng chứng cho từng kết cục.",
           # cùng đoạn: nguồn độ chắc chắn phải nói ở chính đoạn về GRADE (không mượn câu nguồn của nguy cơ sai lệch)
           (_y("độ chắc chắn", r"GRADE|độ chắc chắn|mức (độ )?tin cậy của bằng chứng"),
            _y("lấy từ tổng quan hay đánh giá lại", LAY_TU_TONG_QUAN)), None, "", True),
    "17": (("du_kien_kq", "tong_hop", "phan_tich"), "ke_hoach",
           "Lên kế hoạch mô tả mức chồng lấn nghiên cứu gốc giữa các tổng quan.",
           (_y("mức chồng lấn", r"(mức (độ)?|tỷ lệ) chồng lấn|chồng lấn[^.]{0,120}(trình bày|báo cáo|mô tả|bảng|ma "
                                r"trận)"),)),
    "18a": (("du_kien_kq", "nguy_co"), "ke_hoach",
            "Lên kế hoạch trình bày đánh giá nguy cơ sai lệch/chất lượng của từng tổng quan.",
            (_y("đánh giá từng tổng quan", r"(trình bày|báo cáo|bảng|mô tả)[^.]{0,160}(AMSTAR|ROBIS|chất lượng|nguy cơ "
                                           r"sai lệch)[^.]{0,80}(từng|mỗi) tổng quan|(trình bày|báo cáo|bảng|mô tả)"
                                           r"[^.]{0,80}(từng|mỗi) tổng quan[^.]{0,120}(AMSTAR|ROBIS|chất lượng|nguy cơ "
                                           r"sai lệch)"),)),
    "18b": (("du_kien_kq", "nguy_co"), "ke_hoach",
            "Lên kế hoạch trình bày nguy cơ sai lệch của nghiên cứu gốc (lấy từ tổng quan hoặc đánh giá mới).",
            (_y("nguy cơ sai lệch nghiên cứu gốc", r"(trình bày|báo cáo|bảng|mô tả)[^.]{0,160}(nguy cơ sai lệch|chất "
                                                   r"lượng)[^.]{0,80}nghiên cứu gốc"),)),
    "22a": (("ban_luan", "du_kien_kq", "han_che"), "ke_hoach",
            "Lên kế hoạch bàn các khác biệt kết quả giữa các tổng quan (và nghiên cứu gốc bổ sung).",
            (_y("khác biệt giữa các tổng quan", r"(khác biệt|mâu thuẫn|không thống nhất|bất đồng)[^.]{0,160}(giữa )?"
                                                r"các tổng quan"),)),
    "27": (("pho_bien", "quan_ly_dl"), "bat_buoc",
           "Nêu tài liệu nào được cung cấp (biểu mẫu trích xuất, dữ liệu đã trích, mã phân tích), ở đâu và điều kiện "
           "truy cập.",
           (_y("khả năng truy cập tài liệu", r"(biểu mẫu|dữ liệu (đã )?trích|mã (phân tích|lệnh)|script)[^.]{0,160}"
                                             r"(chia sẻ|cung cấp|công bố|theo yêu cầu|đăng tải|truy cập)"),)),
}

# ─────────────── STROBE-MR 2021 (ngẫu nhiên Mendel — biến thể mendelian_randomization) ───────────────
#: Mục riêng của ngẫu nhiên Mendel; mục chung của nghiên cứu quan sát (bối cảnh, biến số, dữ liệu thiếu…) do STROBE 2007
#: của mã chuỗi đo. Chủ đề = tên phần của Bảng 3 bản E&E (không lưu nguyên văn mục).
NGAU_NHIEN_MENDEL = r"ngẫu nhiên Mendel|Mendelian randomi[sz]ation|\bMR\b"
HAI_MAU = r"hai mẫu|two[\s-]sample"
_STROBE_MR_CHU_DE = {
    "1": "Title and abstract", "2": "Background", "3": "Objectives",
    "4a": "Study design and data sources", "4b": "Study design and data sources", "4c": "Study design and data sources",
    "4d": "Study design and data sources", "4e": "Study design and data sources", "5": "Assumptions",
    "6a": "Statistical methods: main analysis", "6b": "Statistical methods: main analysis",
    "6c": "Statistical methods: main analysis", "6e": "Statistical methods: main analysis",
    "7": "Assessment of assumptions", "8": "Sensitivity analyses and additional analyses",
    "9a": "Software and pre-registration", "9b": "Software and pre-registration",
    "10c": "Descriptive data", "10d": "Descriptive data", "11a": "Main results", "11b": "Main results",
    "12b": "Assessment of assumptions", "15": "Limitations", "16b": "Interpretation", "17": "Generalisability",
    "19": "Data and data sharing",
}
_STROBE_MR: Dict[str, tuple] = {
    "1": (("dau", "tom_tat"), "bat_buoc", "Tiêu đề hoặc tóm tắt nêu ngẫu nhiên Mendel là thiết kế của nghiên cứu.",
          (_y("ngẫu nhiên Mendel trong tiêu đề/tóm tắt", NGAU_NHIEN_MENDEL, de_muc=True),)),
    "2": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
          "Nêu phơi nhiễm, tính hợp lý của liên quan nhân quả phơi nhiễm–kết cục, và lý do ngẫu nhiên Mendel hữu ích "
          "cho câu hỏi.",
          (_y("phơi nhiễm và liên quan nhân quả", r"phơi nhiễm[^.]{0,200}(nhân quả|kết cục)"),
           _y("lý do dùng ngẫu nhiên Mendel", r"(" + NGAU_NHIEN_MENDEL + r")[^.]{0,240}(vì|do|nhằm|để|giúp|khắc phục|"
                                              r"hạn chế|tránh)[^.]{0,120}(nhiễu|nhân quả ngược|nhân quả)|(nhiễu|nhân "
                                              r"quả ngược)[^.]{0,200}(" + NGAU_NHIEN_MENDEL + ")"))),
    "3": (("muc_tieu", "cau_hoi"), "bat_buoc",
          "Nêu mục tiêu cụ thể kèm giả thuyết nhân quả định trước (nếu có) và nêu ngẫu nhiên Mendel chỉ ước tính hiệu "
          "ứng nhân quả dưới các giả định riêng.",
          (_y("mục tiêu cụ thể", MUC_TIEU_CU_THE),
           _y("ước tính nhân quả dưới giả định", r"(dưới|với|khi thoả|nếu thoả|khi thỏa|nếu thỏa) (các |ba )?giả định"
                                                 r"[^.]{0,160}(nhân quả|ước tính)|(nhân quả|ước tính)[^.]{0,160}(dưới|"
                                                 r"khi thoả|nếu thoả|khi thỏa|nếu thỏa) (các |ba )?giả định"))),
    "4a": (("thiet_ke", "dia_diem", "doi_tuong"), "bat_buoc",
           "Với mỗi nguồn dữ liệu: thiết kế và quần thể nền, bối cảnh, thời gian (tốt nhất lập bảng nguồn dữ liệu).",
           (_y("nguồn dữ liệu", r"\bGWAS\b|biobank|ngân hàng sinh học|consortium|liên minh|thống kê tóm tắt|dữ liệu"
                                r" (cá "
                                r"thể|mức cá nhân)"),
            _y("quần thể nền/tổ tiên", r"tổ tiên|châu (Âu|Á|Phi)|người (Việt|châu Á|châu Âu)|quần thể (nền|gốc)"))),
    "4b": (("doi_tuong", "co_mau", "chon_mau"), "bat_buoc",
           "Với mỗi nguồn dữ liệu: tiêu chuẩn chọn, nguồn và cách chọn người tham gia, cỡ mẫu, và có tính lực/cỡ mẫu "
           "trước phân tích chính không.",
           (_y("cỡ mẫu của nguồn", CO_MAU_CUOI),
            _y("tính lực/cỡ mẫu", r"lực (thống kê|mẫu)|\bpower\b|tính (toán )?cỡ mẫu|(không|chưa) tính (lực|cỡ mẫu)|"
                                  r"Brion|mRnd"))),
    "4c": (("bien_so", "cong_cu", "phoi_nhiem", "thiet_ke"), "bat_buoc",
           "Mô tả đo lường, kiểm soát chất lượng và cách chọn biến thể di truyền.",
           (_y("cách chọn biến thể di truyền", r"(chọn|lựa chọn|tiêu chí)[^.]{0,120}(biến thể di truyền|\bSNP|đa hình)|"
                                               r"(biến thể di truyền|\bSNP)[^.]{0,160}(ngưỡng|p\s*<|mất cân bằng liên "
                                               r"kết|clumping)"),
            _y("đo lường/kiểm soát chất lượng", r"kiểm soát chất lượng|\bQC\b|tỷ lệ gọi|call rate|định kiểu gen|"
                                                r"genotyp|tần số alen|\bMAF\b|Hardy"))),
    "4d": (("bien_so", "phoi_nhiem", "bang_bien"), "bat_buoc",
           "Với mỗi phơi nhiễm, kết cục và biến liên quan: phương pháp đánh giá và tiêu chuẩn chẩn đoán bệnh.",
           (_y("đánh giá phơi nhiễm", r"phơi nhiễm[^.]{0,160}(đo|đánh giá|xác định|định nghĩa)"),
            _y("tiêu chuẩn chẩn đoán kết cục", r"(kết cục|bệnh)[^.]{0,160}(tiêu chuẩn chẩn đoán|\bICD|định nghĩa|xác "
                                               r"định)"))),
    "4e": (("dao_duc",), "bat_buoc", "Nêu phê duyệt đạo đức và đồng ý của người tham gia (nếu liên quan).",
           (_y("phê duyệt đạo đức", HOI_DONG + r"|Hội đồng Y đức|phê duyệt đạo đức|đã được (các )?nghiên cứu gốc phê "
                                               r"duyệt"),
            _y("đồng ý của người tham gia", DONG_Y + r"|không cần (xin )?đồng ý|dữ liệu (công khai|tóm tắt)"))),
    "5": (("thiet_ke", "phan_tich", "cau_hoi"), "bat_buoc",
          "Nêu rõ ba giả định biến công cụ của phân tích chính (liên quan, độc lập, loại trừ) và giả định của phân"
          " tích "
          "bổ sung/độ nhạy.",
          (_y("giả định liên quan", r"(giả định|điều kiện)[^.]{0,80}liên quan|liên quan (mạnh |chặt )?(với|đến) phơi "
                                    r"nhiễm|\brelevance\b"),
           _y("giả định độc lập", r"(giả định|điều kiện)[^.]{0,80}độc lập|độc lập (với|khỏi) (các )?(yếu tố )?nhiễu|"
                                  r"\bindependence\b"),
           _y("giả định loại trừ", r"loại trừ|exclusion restriction|(chỉ|duy nhất) (qua|thông qua) phơi nhiễm"),
           _y("giả định của phân tích độ nhạy", r"(MR-Egger|trung vị|weighted median|phân tích (độ nhạy|nhạy cảm))"
                                                r"[^.]{0,200}giả định|giả định[^.]{0,200}(MR-Egger|trung vị|InSIDE"
                                                r"|phân "
                                                r"tích (độ nhạy|nhạy cảm))"))),
    "6a": (("phan_tich", "bien_so"), "bat_buoc", "Mô tả cách xử lý biến định lượng (thang đo, đơn vị, mô hình).",
           (_y("thang/đơn vị", r"(mỗi|trên mỗi|theo) (1 )?(độ lệch chuẩn|\bSD\b|đơn vị|log)|đơn vị (đo|của phơi nhiễm)|"
                               r"thang (log|logarit)|chuẩn hoá|chuẩn hóa"),)),
    "6b": (("phan_tich",), "bat_buoc", "Mô tả cách xử lý biến thể di truyền trong phân tích và cách chọn trọng số.",
           (_y("xử lý biến thể/trọng số", r"trọng số|điểm (nguy cơ )?đa gen|điểm di truyền|allele score|polygenic|"
                                          r"(gộp|kết hợp) (các )?(biến thể|SNP)|từng (biến thể|SNP)"),)),
    "6c": (("phan_tich",), "bat_buoc",
           "Nêu ước lượng ngẫu nhiên Mendel (vd hai giai đoạn, tỷ số Wald, nghịch đảo phương sai) và thống kê liên "
           "quan, các đồng biến; với hai mẫu — có dùng cùng bộ đồng biến ở hai mẫu không.",
           (_y("ước lượng ngẫu nhiên Mendel", r"\bIVW\b|nghịch đảo phương sai|inverse[\s-]variance|tỷ số Wald|Wald "
                                              r"ratio|hai giai đoạn|two[\s-]stage|\b2SLS\b"),
            _y("đồng biến", r"đồng biến|biến (hiệu chỉnh|điều chỉnh)|hiệu chỉnh (theo|cho)|covariate|thành phần chính"),
            _y("cùng bộ đồng biến ở hai mẫu", r"(cùng|giống|khác) (bộ |các )?(đồng biến|biến hiệu chỉnh)[^.]{0,120}("
                                              + HAI_MAU + r")|(" + HAI_MAU + r")[^.]{0,160}(cùng|giống|khác) (bộ |các"
                                                                             r" )?"
                                              r"(đồng biến|biến hiệu chỉnh)", khi=HAI_MAU))),
    "6e": (("phan_tich",), "bat_buoc", "Nêu cách xử lý kiểm định bội.",
           (_y("kiểm định bội", r"Bonferroni|\bFDR\b|tỷ lệ phát hiện sai|kiểm định bội|so sánh bội|multiple testing"),),
           r"nhiều (phơi nhiễm|kết cục)|kiểm định bội|multiple testing", "nhiều phơi nhiễm/kết cục hoặc kiểm định bội"),
    "7": (("phan_tich",), "bat_buoc",
          "Mô tả phương pháp hoặc tri thức có trước dùng để đánh giá các giả định hoặc biện minh tính hợp lệ của"
          " chúng.",
          (_y("đánh giá giả định", r"thống kê F|F-statistic|\bF\s*[>≥]\s*10|độ mạnh (của )?(biến )?công cụ"
                                   r"|PhenoScanner|"
                                   r"đa hiệu|pleiotrop|kiểm định (Cochran|Q)|MR-PRESSO|hệ số chặn"),)),
    "8": (("phan_tich",), "bat_buoc",
          "Mô tả phân tích độ nhạy và phân tích bổ sung (so sánh các cách ước lượng, lặp lại độc lập, kỹ thuật phân "
          "tích sai lệch, kiểm định công cụ, mô phỏng).",
          (_y("phân tích độ nhạy", r"MR-Egger|trung vị có trọng số|weighted median|weighted mode|MR-PRESSO|bỏ (lần "
                                   r"lượt )?từng|leave-one-out|lặp lại (độc lập|trên mẫu)|phân tích (độ nhạy|nhạy"
                                   r" cảm)"),)),
    "9a": (("phan_tich",), "bat_buoc", "Nêu phần mềm, gói thống kê, phiên bản và thiết lập.",
           (_y("phần mềm/gói", r"\bR\s*(phiên bản|version|\d)|Stata|Python|TwoSampleMR|MendelianRandomization|gói "
                               r"(thống kê|R)|package|phần mềm"),
            # số phiên bản phải đi liền tên phần mềm hoặc có tiền tố v — «163.835 người» (dấu nghìn kiểu Việt) không
            # phải phiên bản
            _y("phiên bản", r"phiên bản|version|\bv\d+(\.\d+)+\b|\b(R|Stata|Python|TwoSampleMR|"
                            r"MendelianRandomization)\s*\d+(\.\d+)+"),
            _y("thiết lập", r"thiết lập|tham số (mặc định|của (gói|hàm|phần mềm))|mặc định|cài đặt|\bsettings?\b"))),
    "9b": (("pho_bien", "phan_tich", "dao_duc"), "bat_buoc",
           "Nêu đề cương và chi tiết nghiên cứu có đăng ký trước không (khi nào, ở đâu).",
           (_y("đăng ký trước", DANG_KY + r"|đăng ký trước|pre-?regist|(không|chưa) đăng ký"),)),
    "10c": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Nếu nguồn dữ liệu là phân tích gộp các nghiên cứu trước: lên kế hoạch báo cáo đánh giá không đồng nhất "
            "giữa các nghiên cứu đó.",
            (_y("không đồng nhất giữa nghiên cứu nguồn", r"không đồng nhất|\bI²|\bI2\b|heterogen"),),
            r"phân tích gộp|meta-analys|consortium|liên minh", "nguồn dữ liệu là phân tích gộp/liên minh GWAS"),
    "10d": (("du_kien_kq", "phan_tich", "thiet_ke"), "ke_hoach",
            "Với ngẫu nhiên Mendel hai mẫu: biện minh sự tương đồng của liên quan biến thể–phơi nhiễm giữa hai mẫu và "
            "nêu số người chồng lấn giữa hai mẫu.",
            (_y("tương đồng hai mẫu", r"(tương đồng|tương tự|giống|cùng) (quần thể|tổ tiên)[^.]{0,120}(" + HAI_MAU
                + r")|(" + HAI_MAU + r")[^.]{0,160}(tương đồng|tương tự|cùng (quần thể|tổ tiên))"),
             _y("chồng lấn mẫu", r"chồng lấn (mẫu|người tham gia|cá thể)|(trùng|chung) (người tham gia|mẫu)|sample "
                                 r"overlap")),
            HAI_MAU, "ngẫu nhiên Mendel hai mẫu"),
    "11a": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo liên quan biến thể–phơi nhiễm và biến thể–kết cục trên thang dễ diễn giải.",
            (_y("liên quan biến thể–phơi nhiễm/kết cục", r"(liên quan|hệ số)[^.]{0,80}(biến thể|SNP)[^.]{0,80}(phơi "
                                                         r"nhiễm|kết cục)|(biến thể|SNP)\s*[–-]\s*(phơi nhiễm|kết"
                                                         r" cục)"),)),
    "11b": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo ước lượng ngẫu nhiên Mendel và độ bất định trên thang dễ diễn giải (vd OR mỗi độ "
            "lệch chuẩn).",
            (_y("thang diễn giải", r"(mỗi|trên mỗi) (1 )?(độ lệch chuẩn|\bSD\b|đơn vị)|tỷ số chênh|\bOR\b|nguy cơ"
                                   r" tương "
                                   r"đối"),
             _y("độ bất định", r"khoảng tin cậy|\bKTC\b|95\s*%"))),
    "12b": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo thống kê bổ sung (vd không đồng nhất giữa các biến thể: I², Q, giá trị E).",
            (_y("không đồng nhất giữa các biến thể", r"Cochran|\bQ\b|\bI²|\bI2\b|không đồng nhất (giữa|của) (các"
                                                     r" )?(biến "
                                                     r"thể|SNP)|E[\s-]?value|giá trị E"),)),
    "15": (("han_che", "ban_luan"), "ke_hoach",
           "Bàn hạn chế có xét tính hợp lệ của các giả định biến công cụ, nguồn sai lệch khác và độ không chính xác.",
           (_y("hạn chế do giả định biến công cụ", r"(vi phạm|không thoả|không thỏa|hợp lệ của)[^.]{0,120}giả định|đa "
                                                   r"hiệu|pleiotrop"),)),
    "16b": ((), "bao_cao", "Bàn cơ chế sinh học và dùng ngôn ngữ nhân quả thận trọng.", ()),
    "17": (("han_che", "ban_luan"), "ke_hoach",
           "Bàn khả năng suy rộng sang quần thể khác, thời kỳ phơi nhiễm khác và mức phơi nhiễm khác.",
           (_y("suy rộng", r"(suy rộng|khái quát|áp dụng)[^.]{0,200}(quần thể|tổ tiên|thời (kỳ|điểm) phơi nhiễm|mức "
                           r"(độ )?phơi nhiễm)"),)),
    "19": (("pho_bien", "quan_ly_dl"), "bat_buoc",
           "Nêu dữ liệu dùng cho mọi phân tích (hoặc nơi và cách truy cập) và mã thống kê để tái lập kết quả.",
           (_y("nơi truy cập dữ liệu", r"(dữ liệu|thống kê tóm tắt|GWAS)[^.]{0,160}(công khai|truy cập|tải (về|từ)"
                                       r"|cung "
                                       r"cấp|theo yêu cầu)"),
            _y("mã thống kê", CHIA_SE_MA))),
}

# ─────────────── GRRAS 2011 (độ tin cậy và đồng thuận — biến thể method_agreement) ───────────────
# VÌ SAO (06/12/2026, M5 trọn vòng — bác sĩ duyệt phương án (b) ngày 05/12/2026): biến thể `method_agreement` khai
# GRRAS 2011 là chuẩn báo cáo riêng (`bien_the_thiet_ke._GRRAS`) nhưng K17 chưa có tiêu chí ⇒ «K17 GRRAS 2011 CHƯA ĐO
# ĐƯỢC» chặn đề cương nộp của kịch bản trọn vòng `cat_ngang_dong_thuan`. Như STROBE-MR, bảng chỉ gồm mục RIÊNG của
# nghiên cứu độ tin cậy/đồng thuận; mục chung của nghiên cứu cắt ngang do STROBE 2007 của mã chuỗi đo.
# NGUỒN — Kottner J et al. J Clin Epidemiol 2011;64(1):96-106 (PMID 21130355; bài gốc cần thuê bao). Đối chiếu từng
# mục với bản in lại toàn văn 15 mục ở Bảng 1 của Oster NV et al. BMC Womens Health 2013;13:3 (PMID 23379630;
# PMC3610240; CC BY 2.0 — đọc qua kênh PubMed/PMC được phép ngày 06/12/2026). Bảng đó chèn một mục ĐỀ XUẤT («7. Define
# the Reference Standard diagnosis») nên mục 7–15 của GRRAS bị lùi một số (8–16); số mục gốc kiểm lại bằng PMID
# 30249982 (PMC6316756, CC BY 4.0) trích riêng mục 1, 4, 6, 10, 13 đúng số gốc. Retraction: PubMed 06/12/2026 «OK» cho
# cả ba PMID. Không lưu nguyên văn: chỉ mã mục + tên phần tiếng Anh của bảng + tiêu chí do hệ viết.
# Mục 11–14 (kết quả/bàn luận) là `ke_hoach`: đề cương lên kế hoạch báo cáo; mục 15 (kết quả chi tiết, vd trực
# tuyến) chỉ áp khi viết bài báo. Kiểm chứng trên đề cương nộp của kịch bản trọn vòng `cat_ngang_dong_thuan`
# (`gia_lap_bien_the_kho`) và văn bản mẫu trong `tests/test_tron_vong_dong_thuan_20261206.py`.
DONG_THUAN_TIN_CAY = (r"đồng thuận (giữa|của) (hai|các|\d+)|độ tin cậy (giữa|trong|lặp lại)|tin cậy (giữa|trong) người|"
                      r"\bagreement\b|\breliability\b|Bland|giới hạn đồng thuận")
#: có người đo/đọc/đánh giá — GRRAS 4 «nếu áp dụng» (phép đo hoàn toàn tự động không người vận hành thì không áp)
NGUOI_DO = (r"người (đo|đọc|đánh giá|chấm|quan sát)|điều dưỡng|kỹ thuật viên|bác sĩ (đọc|đo|chấm|đánh giá)|"
            r"giữa (các |hai )?người (đo|đọc|đánh giá)")
SO_NGUOI_DO = (r"(\d+|hai|ba|bốn|năm)\s+(điều dưỡng|người (đo|đọc|đánh giá|chấm|quan sát)|bác sĩ|kỹ thuật viên)|"
               r"(mỗi|một) (điều dưỡng|người (đo|đọc|đánh giá)) (chỉ )?(đo|đọc|đánh giá)")
LAN_DO_LAP = (r"(đo|đọc|đánh giá|chấm)\s+(\d+|hai|ba|bốn)\s+lần|\d+\s+lần (đo|đọc|đánh giá)|"
              r"(một|1) lần (đo|đọc) (cho )?mỗi|không (đo|đọc|đánh giá) lặp lại")
CHI_SO_DONG_THUAN = (r"độ chệch|giới hạn đồng thuận|\bICC\b|tương quan nội (lớp|cụm)|kappa|sai số (đo )?chuẩn|\bSEM\b|"
                     r"hệ số biến thiên|\bCCC\b|tương quan phù hợp")
_GRRAS_CHU_DE = {
    "1": "Title and abstract", "2": "Introduction", "3": "Introduction", "4": "Introduction", "5": "Introduction",
    "6": "Methods", "7": "Methods", "8": "Methods", "9": "Methods", "10": "Methods",
    "11": "Results", "12": "Results", "13": "Results", "14": "Discussion", "15": "Auxiliary material",
}
_GRRAS: Dict[str, tuple] = {
    "1": (("dau", "tom_tat"), "bat_buoc",
          "Tiêu đề hoặc tóm tắt nêu đây là nghiên cứu độ tin cậy (giữa/trong người đánh giá) hoặc đồng thuận.",
          (_y("độ tin cậy/đồng thuận trong tiêu đề/tóm tắt", r"đồng thuận|độ tin cậy|\bagreement\b|\breliability\b",
              de_muc=True),)),
    "2": (("thiet_ke", "cong_cu", "bien_so", "dat_van_de"), "bat_buoc",
          "Nêu tên và mô tả rõ phương pháp/thiết bị đo (hoặc công cụ chẩn đoán) cần đánh giá — cùng một đoạn.",
          (_y("phương pháp/thiết bị cần đánh giá", r"(phương pháp|thiết bị|máy|công cụ|thang( điểm| đo)?|xét nghiệm|"
                                                   r"kỹ thuật)( đo)? (cần|được|đang được) đánh giá"),
           _y("mô tả cách đo của phương pháp đó", r"tư thế|vị trí đo|cách đo|quy trình đo|(đo|đọc) (\d+|hai|ba) lần|"
                                                  r"hiệu chuẩn|kiểm định|\bmodel\b|cỡ băng|ngồi nghỉ|gồm \d+ (mục|câu)"
                                                  r"|cách (chấm|tính) điểm|dao động kế")),
          None, "", True),
    "3": (("doi_tuong",), "bat_buoc", "Nêu quần thể đối tượng (người/mẫu được đo) cần quan tâm.",
          (_y("tiêu chuẩn chọn", TIEU_CHUAN_CHON, de_muc=True), _y("tiêu chuẩn loại", TIEU_CHUAN_LOAI, de_muc=True))),
    "4": (("thiet_ke", "dia_diem", "quy_trinh", "cong_cu", "doi_tuong", "nhan_luc"), "bat_buoc",
          "Nêu quần thể người đánh giá/người đo (nếu áp dụng): số người và đặc điểm (tập huấn, kinh nghiệm).",
          (_y("số người đo/đánh giá", SO_NGUOI_DO),
           _y("đặc điểm người đo (tập huấn/kinh nghiệm)", r"(tập huấn|đào tạo|huấn luyện)|kinh nghiệm|chứng chỉ")),
          NGUOI_DO, "đề cương có người đo/đọc/đánh giá"),
    "5": (("dat_van_de", "tong_quan"), "bat_buoc",
          "Nêu điều đã biết về độ tin cậy/đồng thuận của phép đo (có trích dẫn) và lý do làm nghiên cứu.",
          (_y("bằng chứng đã có về độ tin cậy/đồng thuận", CHI_SO_DONG_THUAN + r"|Bland|đồng thuận|độ tin cậy"),
           _y("trích dẫn nguồn", TRICH_DAN),
           _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được)|thiếu (số liệu|bằng chứng)|cần (thiết|có)"))),
    "6": (("co_mau",), "bat_buoc",
          "Giải thích cách chọn cỡ mẫu và nêu số người đánh giá, số đối tượng và số lần đo lặp lại đã định.",
          (_y("cách chọn cỡ mẫu", CONG_THUC_CO_MAU + r"|lực|độ rộng|giới hạn đồng thuận|Lu 2016|Bonett|Walter"),
           _y("số đối tượng", CO_MAU_CUOI),
           _y("số người đo/đánh giá", SO_NGUOI_DO, NGUOI_DO),
           _y("số lần đo lặp lại", LAN_DO_LAP))),
    "7": (("chon_mau",), "bat_buoc", "Mô tả phương pháp chọn mẫu.",
          (_y("phương pháp chọn mẫu", r"liên tiếp|ngẫu nhiên|thuận tiện|có chủ đích|toàn bộ|phân tầng|hệ thống"),)),
    "8": (("thiet_ke", "quy_trinh", "cong_cu", "dia_diem"), "bat_buoc",
          "Mô tả quy trình đo/đánh giá: khoảng thời gian giữa các lần đo, thông tin có sẵn cho người đo, làm mù.",
          (_y("khoảng thời gian giữa các lần đo", r"cách (nhau )?(không quá |tối đa |trong vòng )?\d+\s*(giây|phút|"
                                                  r"giờ|ngày|tuần)|trong cùng (lần khám|buổi|thời điểm)|cùng (một )?"
                                                  r"mẫu"),
           _y("thông tin có sẵn/làm mù", r"không biết (kết quả|trị số)|làm mù|che (kết quả|thông tin)|không (được )?"
                                         r"xem (kết quả|phiếu)|thông tin lâm sàng"))),
    "9": (("thiet_ke", "quy_trinh", "cong_cu", "dia_diem", "sai_so"), "bat_buoc",
          "Nêu các lần đo/đánh giá có được thực hiện độc lập hay không.",
          (_y("đo độc lập", r"(đo|đọc|đánh giá|chấm|ghi)[^.\n]{0,40}độc lập|độc lập[^.\n]{0,40}(đo|đọc|đánh giá|chấm)|"
                            r"không (biết|xem) (kết quả|trị số|phiếu)[^.\n]{0,30}(kia|của nhau)"),)),
    "10": (("phan_tich",), "bat_buoc",
           "Mô tả phân tích thống kê của độ tin cậy/đồng thuận, kèm cách ước lượng độ bất định.",
           (_y("chỉ số độ tin cậy/đồng thuận", CHI_SO_DONG_THUAN + r"|Bland"),
            _y("độ bất định", r"khoảng tin cậy|\bKTC\b"))),
    "11": (("du_kien_kq",), "ke_hoach",
           "Lên kế hoạch báo cáo số người đánh giá, số đối tượng thực có và số lần đo lặp lại đã thực hiện.",
           (_y("số đối tượng thực có", r"sơ đồ|lưu đồ|N\s*=|n/N"),
            _y("số người đo và số lần đo đã thực hiện", r"(số|\d+) (người đo|điều dưỡng|người đánh giá|người đọc)"
                                                       r"[^.\n]{0,120}(lần đo|phép đo|lần đọc)|(lần đo|phép đo|lần "
                                                       r"đọc)[^.\n]{0,120}(người đo|điều dưỡng|người đánh giá)"))),
    "12": (("du_kien_kq",), "ke_hoach",
           "Lên kế hoạch mô tả đặc điểm mẫu: đối tượng và người đánh giá (vd tập huấn, kinh nghiệm).",
           (_y("bảng đặc điểm đối tượng", r"Đặc điểm (chung|đối tượng|nền)", de_muc=True),
            _y("đặc điểm người đo", r"(đặc điểm|kinh nghiệm|tập huấn|đào tạo)[^.\n]{0,80}(người đo|điều dưỡng|người "
                                    r"đánh giá|người đọc)|(người đo|điều dưỡng|người đánh giá|người đọc)[^.\n]{0,80}"
                                    r"(kinh nghiệm|tập huấn|đào tạo)", NGUOI_DO))),
    "13": (("du_kien_kq",), "ke_hoach",
           "Lên kế hoạch báo cáo ước lượng độ tin cậy/đồng thuận kèm độ bất định — cùng đoạn hoặc cùng dòng bảng.",
           (_y("ước lượng độ tin cậy/đồng thuận", CHI_SO_DONG_THUAN), _y("độ bất định", r"khoảng tin cậy|\bKTC\b")),
           None, "", True),
    "14": (("ban_luan", "du_kien_kq"), "ke_hoach", "Lên kế hoạch bàn ý nghĩa thực hành của kết quả.",
           (_y("ý nghĩa thực hành", r"ý nghĩa (thực hành|lâm sàng|thực tiễn)|đối với thực hành|thay thế (được )?cho "
                                    r"nhau|ngưỡng (chấp nhận|lâm sàng)"),)),
    "15": ((), "bao_cao", "Cung cấp kết quả chi tiết nếu được (vd trực tuyến).", ()),
}
NGUON_CHUAN_THEM["GRRAS 2011"] = "Kottner J et al. J Clin Epidemiol 2011;64(1):96-106 (PMID 21130355)"
NGUON_DOI_CHIEU_BAN_IN_LAI["GRRAS 2011"] = (
    "đối chiếu từng mục với bản in lại toàn văn 15 mục ở Bảng 1 của PMC3610240 (CC BY 2.0; bảng chèn một mục đề "
    "xuất số 7 nên mục 7–15 gốc lùi một số); số mục gốc kiểm lại bằng PMC6316756 (CC BY 4.0, trích mục 1, 4, 6, 10, "
    "13)")

# ─────── TQ-10 (11/12/2026): CENT 2015 · SPENT 2019 · PRISMA-ScR 2018 · PRISMA-NMA 2015 (ba biến thể YC-06) ───────
#: NGUỒN — bác sĩ quyết TQ-10 «A» (11/12/2026): đọc bảng mục GỐC trên trang nhà xuất bản bằng Chrome của bác sĩ
#: (uỷ quyền đọc qua Chrome cho BMJ Publishing Group và American College of Physicians ghi sổ 03/10/2026,
#: `EBM-Dashboards/dieu-khoan-bac-si-uy-quyen.json`):
#:   · CENT 2015 — Vohra S et al. BMJ 2015;350:h1738 (PMID 25976398): Bảng 1, cột «CENT 2015» = 21 mục SỬA/THÊM so với
#:     CONSORT 2010 (mục còn lại giữ nguyên CONSORT ⇒ do chuẩn của mã chuỗi đo);
#:   · SPENT 2019 — Porcino AJ et al. BMJ 2020;368:m122 (PMID 32107202): 11 mục có «SPENT 2019 item» (bỏ các mục ghi
#:     «SPIRIT (no change)» ⇒ SPIRIT 2025 đo);
#:   · PRISMA-ScR 2018 — Tricco AC et al. Ann Intern Med 2018;169(7):467-73 (PMID 30178033, © ACP): bảng PRISMA-ScR
#:     (20 mục thiết yếu + 2 tuỳ chọn; 5 mục «không áp dụng»); ở đây chỉ mục khác PRISMA-P/PRISMA (mục chung do
#:     PRISMA-P 2015 của mã chuỗi sr_ma đo);
#:   · PRISMA-NMA 2015 — Hutton B et al. Ann Intern Med 2015;162(11):777-84 (PMID 26030634, © ACP): Bảng — 5 mục mới
#:     S1–S5 và các mục có phần bổ sung in nghiêng (1, 2, 3, 6, 13, 14, 16, 20, 21, 23, 25).
#: Bản quyền nhà xuất bản ⇒ KHÔNG lưu nguyên văn: chỉ mã mục + tên phần tiếng Anh của bảng + tiêu chí do hệ viết
#: (cách của STROBE-MR). Kiểm rút bài 11/12/2026 (`check_citation_retraction.py`, tầng PubMed; tầng Retraction Watch
#: chưa tải ở worktree): cả bốn «ok». Văn bản mẫu kiểm chứng: `tests/fixtures/k17_bien_the/de_cuong_n_of_1.md`,
#: `de_cuong_tong_quan_pham_vi.md`, `de_cuong_gop_mang_luoi.md` (đạt + bỏ từng yếu tố ⇒ thiếu, `tests/
#: test_k17_bang_kiem_tq10_20261211.py`).
N_OF_1 = r"N[\s-]?of[\s-]?1"
#: chuỗi nhiều thử nghiệm N-of-1 (mục «For series» của CENT/SPENT chỉ áp khi đề cương là một chuỗi)
CHUOI_N1 = (r"(chuỗi|loạt) (các )?thử nghiệm N[\s-]?of[\s-]?1|series of N[\s-]?of[\s-]?1|(gộp|tổng hợp)[^.]{0,80}(các "
            r")?thử nghiệm N[\s-]?of[\s-]?1")
_LY_DO_N1 = (r"(" + N_OF_1 + r")[^.]{0,240}(vì|do|nhằm|để|cho phép|phù hợp)[^.]{0,200}(đáp ứng|khác (biệt|nhau)|cá thể|"
             r"từng người|cá nhân)|(đáp ứng[^.]{0,80}khác (nhau|biệt)|cá thể hoá)[^.]{0,240}(" + N_OF_1 + ")"
             # 11/12/2026 (YC-06, trọn vòng 9): lý do đứng TRƯỚC kết luận «… nên chọn loạt thử nghiệm N-of-1» (câu G1
             # `design_rationale`) — trước đó chỉ khớp câu mục tiêu «N-of-1 … nhằm ước lượng hiệu của từng người»
             r"|(từng người|cá thể|cá nhân|bệnh mạn( tính)?[^.]{0,40}ổn định)[^.]{0,300}\b(nên|vì vậy|do đó|vì thế)\s+"
             r"(chọn|dùng|sử dụng|áp dụng)[^.]{0,40}(" + N_OF_1 + ")")
_SO_GIAI_DOAN_N1 = r"(\d+|hai|ba|bốn|năm|sáu|tám) (chu kỳ|cặp giai đoạn|giai đoạn)"
_DO_DAI_GIAI_DOAN_N1 = (r"(mỗi|từng) (giai đoạn|chu kỳ|kỳ điều trị)[^.]{0,80}\d+\s*(ngày|tuần|tháng)|\d+\s*(ngày|tuần|"
                        r"tháng)\s*(mỗi|cho mỗi|một) (giai đoạn|chu kỳ)|(giai đoạn|chu kỳ) (kéo dài|dài)\s*\d+\s*(ngày|"
                        r"tuần|tháng)")
_RUA_THAI_N1 = (r"(rửa thải|washout|chạy vào|run[\s-]?in)[^.]{0,120}\d+\s*(ngày|tuần)|\d+\s*(ngày|tuần)\s*(để |cho "
                r")?(rửa thải|washout|chạy vào)")
_CA_THE_HOA_N1 = (r"(điều chỉnh|cá thể hoá|thiết kế riêng|tuỳ chỉnh)[^.]{0,160}(từng|mỗi) (người|bệnh nhân|người tham "
                  r"gia)|(cùng một (thiết kế|lịch)|giống nhau|như nhau)[^.]{0,120}(mọi|tất cả|từng|mỗi) (người|bệnh "
                  r"nhân|người tham gia)|(mọi|tất cả|từng|mỗi) (người|bệnh nhân|người tham gia)[^.]{0,120}(cùng một "
                  r"(thiết kế|lịch)|giống nhau|như nhau)")
_CHAN_DOAN_N1 = r"tiêu chuẩn chẩn đoán|chẩn đoán (xác định )?(theo|bằng|dựa)"
_BENH_KEM_N1 = r"bệnh (kèm|đồng mắc|phối hợp)|đồng mắc"
_DIEU_TRI_KEM_N1 = r"(thuốc|điều trị) (đang dùng|đồng thời|kèm theo|nền)|điều trị đồng thời"
_CACH_DUNG_N1 = (r"(liều|thuốc|viên)[^.]{0,160}(buổi (sáng|tối|trưa)|lúc \d|giờ|trước khi ngủ|sau (khi )?(ăn|thức dậy)|"
                 r"mỗi ngày|hằng ngày|\d+ lần/ngày)")
_PHAN_TICH_TUNG_NGUOI = (r"(từng|mỗi) (người|bệnh nhân|người tham gia)[^.]{0,160}(phân tích|ước lượng|so sánh)|(phân "
                         r"tích|ước lượng|so sánh)[^.]{0,120}(cho |riêng cho |trong )?(từng|mỗi) (người|bệnh nhân|cá "
                         r"nhân|người tham gia)")
_TONG_HOP_CHUOI = (r"(gộp|tổng hợp)[^.]{0,160}(các )?thử nghiệm N[\s-]?of[\s-]?1|(gộp|tổng hợp)[^.]{0,120}mô hình (hỗn "
                   r"hợp|phân tầng|đa mức|Bayes)|mô hình (hỗn hợp|phân tầng|đa mức|Bayes)[^.]{0,120}(gộp|tổng hợp)")
_DI_BIET_GIUA_NGUOI = (r"(khác biệt|dị biệt|không đồng nhất|biến thiên)[^.]{0,60}giữa (các )?(người|bệnh nhân|cá nhân|"
                       r"người tham gia)")
_TUONG_QUAN_N1 = (r"tương quan[^.]{0,80}(đo lặp|lặp lại|trong (cùng )?(một )?người|nội cá thể)|tự tương quan|"
                  r"autocorrelation")
_MANG_SANG_N1 = r"mang sang|carry[\s-]?over"
_HIEU_UNG_GD_N1 = r"(hiệu ứng|ảnh hưởng) (của )?(giai đoạn|chu kỳ|trình tự|thứ tự)"
_DU_LIEU_THIEU_N1 = r"dữ liệu (bị )?thiếu|giá trị (bị )?thiếu|quy (gán|nạp)|imputation"
_QUAN_THE_PT_N1 = (r"theo (thứ tự|trình tự|lịch) (đã )?(được )?(phân bổ|ngẫu nhiên)|như đã (được )?ngẫu nhiên|ý định "
                   r"điều trị|\bITT\b|quần thể phân tích")
_THU_TU_NN = (r"thứ tự[^.]{0,80}(được )?(phân bổ )?ngẫu nhiên|ngẫu nhiên (hoá )?(thứ tự|trình tự)|thứ tự (can thiệp|"
              r"điều trị)[^.]{0,80}(bốc thăm|ngẫu nhiên)")
_LY_DO_NN_N1 = (r"ngẫu nhiên[^.]{0,200}(nhằm|để|tránh|giảm|hạn chế|kiểm soát)[^.]{0,120}(xu hướng|thời gian|chệch|sai "
                r"lệch|kỳ vọng|diễn tiến)")
_SINH_THU_TU = r"máy tính|phần mềm|bảng số ngẫu nhiên|hàm ngẫu nhiên|cân bằng thứ tự|counterbalanc"
_RANG_BUOC_N1 = r"theo (cặp|khối)|ghép cặp|(khối|cặp)[^.]{0,60}(ngẫu nhiên|thứ tự)"
#: trình tự viết bằng mã can thiệp (AB/BA, ABBA…) — PHÂN BIỆT HOA THƯỜNG: bộ chấm bật IGNORECASE, mà «ba» là từ
#: tiếng Việt («lần lượt hai, ba, ba tuần» sẽ thành trình tự B-A nếu không phân biệt); câu «trình tự đầy
#: đủ…» không kèm trình tự cụ thể KHÔNG đạt (mục 8c đòi chính trình tự)
_TRINH_TU_DAY_DU = r"(?-i:\b[AB]{2,}(?:\s*(?:/|,|–|-|hoặc|hay)\s*[AB]{2,})+\b|\b[AB]{4,}\b)"
_TAI_LIEU_RIENG_N1 = (r"tài liệu riêng|văn bản riêng|(không|chưa) (công bố|tiết lộ|cho biết)[^.]{0,80}(người|những "
                      r"người) (tuyển|ghi danh|phân bổ|gán)")
_SO_LAN_DO_N1 = (r"(\d+|hai|ba|bốn|năm|bảy) (lần đo|phép đo|quan sát|ngày (đo|ghi))[^.]{0,120}(mỗi|từng|trong mỗi) "
                 r"(giai đoạn|chu kỳ)|(mỗi|từng) (giai đoạn|chu kỳ)[^.]{0,120}(\d+|hai|ba|bốn|năm|bảy) (lần đo|phép đo|"
                 r"quan sát|ngày)")
_GIA_DINH_CO_MAU_N1 = (r"(giả định|giả thiết)[^.]{0,200}(độ lệch chuẩn|tương quan|hiệu|chênh lệch|phương sai)|(chênh "
                       r"lệch|khác biệt|hiệu) (tối thiểu )?có ý nghĩa lâm sàng|\bMCID\b")
_CHUOI_HAY_DON_N1 = (r"(chuỗi|loạt) (các )?thử nghiệm N[\s-]?of[\s-]?1|series of N[\s-]?of[\s-]?1|(một|từng) thử "
                     r"nghiệm N[\s-]?of[\s-]?1 (riêng|đơn lẻ)")
_TY_LE_PB_N1 = (r"\d+\s*:\s*\d+|tỷ lệ (phân bổ )?(ngang nhau|bằng nhau|cân bằng)|số (giai đoạn|chu kỳ) (của )?(mỗi|"
                r"hai) (can thiệp|điều kiện) (bằng|như) nhau")
_KHUNG_GIA_THUYET = (r"vượt trội|tương đương|không kém hơn|thăm dò|superiority|equivalence|non[\s-]?inferiority|"
                     r"exploratory")
_KET_CUC_SO_SANH_N1 = (r"kết cục (chính|phụ)[^.]{0,200}(so sánh|ước lượng|mô hình|kiểm định)|(so sánh|ước lượng|mô "
                       r"hình|kiểm định)[^.]{0,200}kết cục (chính|phụ)")

_CENT_CHU_DE = {
    "1a": "Title and abstract", "1b": "Title and abstract", "2a.2": "Background and objectives", "3a": "Trial design",
    "4a": "Participant(s)", "4c": "Participant(s)", "5": "Interventions", "6a.2": "Outcomes",
    "8a": "Sequence generation", "8b": "Sequence generation", "8c": "Sequence generation",
    "12a": "Statistical methods", "12b": "Statistical methods", "12c": "Statistical methods",
    "13a.1": "Participant flow", "13c": "Participant flow", "14b": "Recruitment", "16": "Numbers analysed",
    "17a.1": "Outcomes and estimation", "18": "Ancillary analyses", "19": "Harms",
}
_KQ_N1 = ("du_kien_kq", "phan_tich", "quy_trinh")
_CENT: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu thử nghiệm N-of-1 (chuỗi: «chuỗi thử nghiệm N-of-1»).",
           (_y("N-of-1 trong tiêu đề", N_OF_1, de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt theo hướng dẫn tóm tắt riêng của CENT (Bảng 2).", ()),
    "2a.2": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc", "Nêu lý do dùng cách tiếp cận N-of-1.",
             (_y("lý do dùng N-of-1", _LY_DO_N1),)),
    "3a": (("thiet_ke", "can_thiep"), "bat_buoc",
           "Mô tả thiết kế, số giai đoạn dự kiến và độ dài mỗi giai đoạn (kể cả chạy vào, rửa thải); chuỗi: thiết kế "
           "có được cá thể hoá cho từng người không.",
           (_y("số giai đoạn/chu kỳ", _SO_GIAI_DOAN_N1), _y("độ dài mỗi giai đoạn", _DO_DAI_GIAI_DOAN_N1),
            _y("rửa thải/chạy vào", _RUA_THAI_N1), _y("cá thể hoá thiết kế (chuỗi)", _CA_THE_HOA_N1, khi=CHUOI_N1))),
    "4a": (("doi_tuong",), "bat_buoc", "Nêu bệnh, tiêu chuẩn chẩn đoán, bệnh kèm và điều trị đang dùng đồng thời.",
           (_y("tiêu chuẩn chẩn đoán", _CHAN_DOAN_N1), _y("bệnh kèm", _BENH_KEM_N1),
            _y("điều trị đồng thời", _DIEU_TRI_KEM_N1))),
    "4c": (("dao_duc",), "bat_buoc", "Nêu thử nghiệm có là nghiên cứu không và nếu có thì phê duyệt đạo đức.",
           (_y("phê duyệt đạo đức", HOI_DONG + r"|\bIRB\b|phê duyệt đạo đức"),)),
    "5": (("can_thiep",), "bat_buoc",
          "Mô tả can thiệp của từng giai đoạn đủ để lặp lại, gồm cách và thời điểm dùng.",
          (_y("can thiệp theo giai đoạn", r"(mỗi|từng) (giai đoạn|chu kỳ)[^.]{0,160}(nhận|dùng|uống)|(nhận|dùng|"
                                          r"uống)[^.]{0,160}(mỗi|từng|trong) (giai đoạn|chu kỳ)"),
           _y("cách và thời điểm dùng", _CACH_DUNG_N1))),
    "6a.2": (("bien_so", "cong_cu"), "bat_buoc",
             "Mô tả công cụ đánh giá kết cục và tính chất đo lường (tính giá trị, độ tin cậy).",
             (_y("công cụ đo kết cục", r"(thang|bộ câu hỏi|công cụ|nhật ký|thiết bị|máy đo)[^.]{0,120}(đo|đánh giá|"
                                       r"ghi)"),
              _y("tính giá trị/độ tin cậy", r"tính giá trị|độ tin cậy|đã (được )?(kiểm định|thẩm định)|validity|"
                                            r"reliability|\bICC\b|Cronbach"))),
    "8a": (("ngau_nhien",), "bat_buoc",
           "Nêu thứ tự các giai đoạn có được ngẫu nhiên hoá không, lý do và phương pháp sinh trình tự.",
           (_y("thứ tự được ngẫu nhiên hoá", _THU_TU_NN), _y("lý do ngẫu nhiên hoá thứ tự", _LY_DO_NN_N1),
            _y("phương pháp sinh trình tự", _SINH_THU_TU))),
    "8b": (("ngau_nhien",), "bat_buoc", "Nêu kiểu ngẫu nhiên hoá và ràng buộc (theo cặp, theo khối) nếu có.",
           (_y("ràng buộc ngẫu nhiên", _RANG_BUOC_N1),)),
    "8c": (("ngau_nhien", "thiet_ke"), "bat_buoc", "Nêu trình tự đầy đủ dự kiến của các giai đoạn.",
           (_y("trình tự đầy đủ", _TRINH_TU_DAY_DU),)),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp tóm tắt dữ liệu và so sánh can thiệp cho kết cục chính và phụ.",
            (_y("so sánh can thiệp cho kết cục", _KET_CUC_SO_SANH_N1),)),
    "12b": (("phan_tich", "tong_hop"), "bat_buoc",
            "Chuỗi: nêu phương pháp tổng hợp định lượng dữ liệu các thử nghiệm và cách đánh giá khác biệt giữa người.",
            (_y("tổng hợp các thử nghiệm", _TONG_HOP_CHUOI), _y("khác biệt giữa người", _DI_BIET_GIUA_NGUOI)),
            CHUOI_N1, "chỉ áp cho chuỗi thử nghiệm N-of-1"),
    "12c": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp xử lý hiệu ứng mang sang, hiệu ứng giai đoạn và tương quan trong người.",
            (_y("hiệu ứng mang sang", _MANG_SANG_N1), _y("hiệu ứng giai đoạn", _HIEU_UNG_GD_N1),
             _y("tương quan trong người", _TUONG_QUAN_N1))),
    "13a.1": (_KQ_N1, "ke_hoach",
              "Lên kế hoạch báo cáo số và trình tự giai đoạn đã hoàn thành, và mọi thay đổi so với kế hoạch kèm lý do.",
              (_y("số và trình tự giai đoạn hoàn thành", r"(số|trình tự)[^.]{0,80}(giai đoạn|chu kỳ)[^.]{0,80}(hoàn "
                                                         r"thành|hoàn tất|đã thực hiện)"),
               _y("thay đổi so với kế hoạch kèm lý do", r"(thay đổi|khác|lệch)[^.]{0,80}(kế hoạch|dự kiến|đề "
                                                        r"cương)[^.]{0,160}lý do"))),
    "13c": (_KQ_N1, "ke_hoach",
            "Chuỗi: lên kế hoạch báo cáo người bị mất/loại sau phân bổ kèm lý do và giai đoạn xảy ra.",
            (_y("mất/loại kèm lý do", r"(loại|mất|rút|bỏ cuộc)[^.]{0,200}(lý do|nguyên nhân)"),
             _y("giai đoạn xảy ra", _cung_cau(r"loại|mất|rút|bỏ cuộc", r"(giai đoạn|chu kỳ) (nào|xảy ra)|tại (giai "
                                              r"đoạn|chu kỳ)"))),
            CHUOI_N1, "chỉ áp cho chuỗi thử nghiệm N-of-1"),
    "14b": (_KQ_N1 + ("giam_sat",), "ke_hoach",
            "Lên kế hoạch báo cáo giai đoạn hay thử nghiệm có dừng sớm không, kèm lý do.",
            (_y("dừng sớm kèm lý do", r"(dừng|ngừng|kết thúc) sớm[^.]{0,200}(lý do|nguyên nhân)|lý do[^.]{0,120}(dừng|"
                                      r"ngừng|kết thúc) sớm"),
             _y("dừng sớm ở mức giai đoạn", _cung_cau(r"(dừng|ngừng|kết thúc) sớm", r"giai đoạn|chu kỳ", 160)))),
    "16": (_KQ_N1, "ke_hoach",
           "Lên kế hoạch báo cáo số giai đoạn được phân tích của từng can thiệp; chuỗi: số thử nghiệm được tổng hợp.",
           (_y("số giai đoạn phân tích theo can thiệp", _cung_cau(r"số (giai đoạn|chu kỳ)", r"(mỗi|từng|theo) (can "
                                                                  r"thiệp|điều kiện)", 160)),
            _y("số thử nghiệm được tổng hợp (chuỗi)", r"số (thử nghiệm|người)[^.]{0,120}(được )?(gộp|tổng hợp)",
               khi=CHUOI_N1))),
    "17a.1": (_KQ_N1, "ke_hoach", "Lên kế hoạch báo cáo kết quả của từng giai đoạn cho mỗi kết cục (khuyến nghị kèm "
                                  "hình).",
              (_y("kết quả từng giai đoạn", r"kết quả[^.]{0,120}(từng|mỗi) (giai đoạn|chu kỳ)|(từng|mỗi) (giai đoạn|"
                                            r"chu kỳ)[^.]{0,120}(kết quả|trung bình|giá trị)"),)),
    "18": (_KQ_N1, "ke_hoach",
           "Lên kế hoạch báo cáo kết quả các phân tích khác, gồm hiệu ứng mang sang, giai đoạn và tương quan trong "
           "người.",
           (_y("báo cáo mang sang/giai đoạn/tương quan", _cung_cau(r"báo cáo|trình bày|kết quả", _MANG_SANG_N1 + "|"
                                                                   + _HIEU_UNG_GD_N1 + "|" + _TUONG_QUAN_N1, 160)),)),
    "19": (_KQ_N1 + ("giam_sat",), "ke_hoach", "Lên kế hoạch báo cáo mọi tác hại theo từng can thiệp.",
           (_y("tác hại theo từng can thiệp", r"(biến cố|tác dụng (không mong muốn|phụ)|tác hại)[^.]{0,160}((từng|mỗi|"
                                              r"theo) (can thiệp|điều kiện|giai đoạn)|quy về (can thiệp|điều "
                                              r"kiện))"),)),
}

# ═══════════ CONSORT 2010 mở rộng — thử nghiệm ngẫu nhiên thí điểm/khả thi (Eldridge 2016, PMID 27777223) ═══════════
# 15/12/2026 (bác sĩ: «Hãy hoàn chỉnh mọi vấn đề của mọi loại nghiên cứu y khoa» — biến thể pilot_feasibility): Bảng 2
# của Eldridge SM và cs. BMJ 2016;355:i5239 (PMID 27777223; PMC5076380) đọc toàn văn qua PubMed Central 15/12/2026. Chỉ
# lưu mã mục + tên phần tiếng Anh của bảng (khoá chủ đề) + tiêu chí tiếng Việt do hệ viết — không chép nguyên văn cột
# «Extension for pilot trials». Chỉ các mục bảng mở rộng SỬA hoặc THÊM so với CONSORT 2010; mục giữ nguyên (4a, 4b, 5,
# 7b, 8a, 9–11, 13b, 14a, 15, 19, 25) do chuẩn cơ sở của RCT chấm. 12b và 17b «Not applicable» — không chấm ở đây.
_CONSORT_PILOT_CHU_DE = {
    "1a": "Title and abstract", "1b": "Title and abstract", "2a": "Background and objectives",
    "2b": "Background and objectives", "3a": "Trial design", "3b": "Trial design", "4c": "Participants",
    "6a": "Outcomes", "6b": "Outcomes", "6c": "Outcomes", "7a": "Sample size", "8b": "Sequence generation",
    "12a": "Analytical methods", "13a": "Participant flow", "14b": "Recruitment", "16": "Numbers analysed",
    "17a": "Outcomes and estimation", "18": "Ancillary analyses", "19a": "Harms", "20": "Limitations",
    "21": "Generalisability", "22": "Interpretation", "22a": "Interpretation", "23": "Registration", "24": "Protocol",
    "26": "Ethical approval",
}
#: tên thiết kế thí điểm/khả thi (tiêu đề, văn bản)
THI_DIEM_KT = r"thí điểm|khả thi|\bpilot\b|feasibility"
#: thử nghiệm XÁC ĐỊNH tương lai mà thí điểm chuẩn bị (definitive trial)
THU_NGHIEM_XAC_DINH = r"thử nghiệm (ngẫu nhiên )?(xác định|đủ lực|chính thức)|definitive (randomi[sz]ed )?trial"
#: chỉ số khả thi (tuyển, giữ chân, tuân thủ, đủ dữ liệu, chấp nhận)
CHI_SO_KHA_THI = (r"tốc độ tuyển|tỷ lệ (tuyển|đồng ý|giữ chân|ở lại|tuân thủ|hoàn thành|đủ dữ liệu|bỏ cuộc|mất theo "
                  r"dõi|chấp nhận)|giữ chân|đủ dữ liệu|đầy đủ dữ liệu|chỉ số khả thi")
#: tiêu chí chuyển tiếp ấn định trước sang thử nghiệm xác định (Avery 2017, PMID 28213598)
TIEU_CHI_CHUYEN_TIEP = (r"tiêu chí (chuyển tiếp|tiến hành|tiến tới)|progression criteria|(tiến hành|tiến tới) thử "
                        r"nghiệm (ngẫu nhiên )?(xác định|đủ lực|chính thức)")
#: ba mức quyết định của tiêu chí chuyển tiếp: tiến hành · tiến hành có sửa đổi · không tiến hành
BA_MUC_CHUYEN_TIEP = r"(tiến hành|tiến tới)[^.\n]{0,40}(có|kèm) (sửa đổi|điều chỉnh)"
KHONG_TIEN_HANH = r"không (tiến hành|tiến tới)"
#: lý do SỐ NGƯỜI của thí điểm theo độ chính xác ước lượng — không theo lực kiểm định hiệu quả
LY_DO_SO_NGUOI_TD = (r"(độ chính xác|nửa độ rộng|độ rộng khoảng tin cậy)[^.\n]{0,200}(chỉ số khả thi|tỷ lệ|ước lượng)|"
                     r"ước lượng (độ lệch chuẩn|tham số)[^.\n]{0,160}(thử nghiệm xác định|cỡ mẫu)")
#: cam kết không kiểm định giả thuyết hiệu quả
KHONG_KIEM_DINH_HQ = (r"không (kiểm định|suy luận|nhằm kiểm định|đủ lực (để )?kiểm định)[^.\n]{0,120}(hiệu quả|giả "
                      r"thuyết)")
_KQ_TD = ("du_kien_kq", "phan_tich", "quy_trinh")
_CONSORT_PILOT: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu là thử nghiệm ngẫu nhiên thí điểm hoặc khả thi.",
           (_y("thí điểm/khả thi trong tiêu đề", THI_DIEM_KT, de_muc=True),
            _y("ngẫu nhiên trong tiêu đề", r"ngẫu nhiên|randomi[sz]ed", de_muc=True))),
    "1b": ((), "bao_cao", "Tóm tắt có cấu trúc của thử nghiệm thí điểm theo phần mở rộng tóm tắt thí điểm.", ()),
    "2a": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
           "Nêu cơ sở cho thử nghiệm xác định tương lai và lý do cần thí điểm ngẫu nhiên trước.",
           (_y("thử nghiệm xác định tương lai", THU_NGHIEM_XAC_DINH),
            _y("lý do thí điểm ngẫu nhiên", _cung_cau(THI_DIEM_KT, r"vì|do|nhằm|để|bất định|chưa (biết|rõ)", 160)))),
    "2b": (("muc_tieu", "cau_hoi"), "bat_buoc", "Nêu mục tiêu hoặc câu hỏi cụ thể của thử nghiệm thí điểm (khả thi).",
           (_y("mục tiêu khả thi", _cung_cau(r"mục tiêu|câu hỏi|xác định|ước lượng|đánh giá", CHI_SO_KHA_THI, 200)),)),
    "3a": (("thiet_ke", "ngau_nhien"), "bat_buoc",
           "Mô tả thiết kế thí điểm (song song, giai thừa…) kèm tỷ lệ phân bổ.",
           (_y("kiểu thiết kế", r"song song|giai thừa|bắt chéo|parallel|factorial"),
            _y("tỷ lệ phân bổ", r"tỷ lệ( phân bổ)?\s*\d\s*:\s*\d|\b\d\s*:\s*\d\b"))),
    "3b": ((), "bao_cao", "Thay đổi quan trọng của phương pháp sau khi thí điểm bắt đầu, kèm lý do.", ()),
    # 15/12/2026 (lượt giả lập rct_thi_diem): câu xác định người tham gia của đề cương nộp nằm ở mục chọn mẫu
    # («Tuyển liên tiếp người bệnh đủ tiêu chuẩn tại phòng khám…») — phạm vi cũ thiếu «chon_mau», biểu thức không nhận
    # «tuyển». «Tuyển» chỉ tính khi nêu CÁCH hoặc NGUỒN tuyển (liên tiếp/thuận tiện/…, tại/từ nơi nào) — «tuyển người đủ
    # tiêu chuẩn» trơn không nói người tham gia được xác định thế nào. Cách lấy đồng ý nhận cả «đồng thuận».
    "4c": (("doi_tuong", "chon_mau", "quy_trinh", "dao_duc"), "bat_buoc",
           "Nêu cách xác định người tham gia và cách lấy đồng ý.",
           (_y("cách xác định người tham gia", r"(sàng lọc|xác định|mời|tiếp cận|rà)[^.\n]{0,160}(người (bệnh|tham "
                                               r"gia)|hồ sơ|danh sách)|tuyển (liên tiếp|thuận tiện|ngẫu nhiên|toàn bộ)"
                                               r"[^.\n]{0,160}(người (bệnh|tham gia)|hồ sơ|danh sách)|tuyển[^.\n]{0,80}"
                                               r"(tại|từ) (phòng khám|khoa|danh sách|sổ)"),
            _y("cách lấy đồng ý", r"(ký|lấy|xin)[^.\n]{0,40}(phiếu |bản )?(đồng ý|chấp thuận|đồng thuận)|"
                                  r"(đồng ý|chấp thuận) tham gia"))),
    "6a": (("bien_so", "muc_tieu", "phan_tich"), "bat_buoc",
           "Định nghĩa đầy đủ chỉ số đo cho từng mục tiêu thí điểm, cách đo và thời điểm đo.",
           (_y("chỉ số khả thi được định nghĩa", CHI_SO_KHA_THI),
            _y("thời điểm đo", _cung_cau(CHI_SO_KHA_THI, r"tháng|tuần|thời điểm|lần khám|cuối", 200)))),
    "6b": ((), "bao_cao", "Thay đổi chỉ số đo của thí điểm sau khi bắt đầu, kèm lý do.", ()),
    "6c": (("thiet_ke", "phan_tich", "du_kien_kq", "muc_tieu"), "bat_buoc",
           "Tiêu chí ấn định trước để quyết định có tiến tới (và cách tiến tới) thử nghiệm xác định.",
           (_y("tiêu chí chuyển tiếp", TIEU_CHI_CHUYEN_TIEP),
            _y("ngưỡng của tiêu chí", _cung_cau(r"ngưỡng|≥|<", CHI_SO_KHA_THI, 200)),
            _y("mức tiến hành có sửa đổi", BA_MUC_CHUYEN_TIEP), _y("mức không tiến hành", KHONG_TIEN_HANH))),
    "7a": (("co_mau",), "bat_buoc", "Nêu lý do số người của thí điểm (độ chính xác ước lượng, không theo lực).",
           (_y("lý do số người theo độ chính xác", LY_DO_SO_NGUOI_TD),)),
    "8b": ((), "bao_cao", "Kiểu ngẫu nhiên hoá và ràng buộc (khối, cỡ khối).", ()),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp cho từng mục tiêu thí điểm (định lượng hoặc định tính); không kiểm định hiệu quả.",
            (_y("phương pháp cho chỉ số khả thi", _cung_cau(CHI_SO_KHA_THI, r"khoảng tin cậy|\bKTC\b|Wilson|tỷ lệ|"
                                                                           r"mô tả", 200)),
             _y("không kiểm định hiệu quả", KHONG_KIEM_DINH_HQ))),
    "13a": (_KQ_TD, "ke_hoach",
            "Lên kế hoạch báo cáo theo nhóm số người được tiếp cận/đánh giá tiêu chuẩn, ngẫu nhiên hoá, nhận can thiệp "
            "và được đánh giá cho từng mục tiêu.",
            (_y("số được tiếp cận/sàng lọc", r"số (người )?(được )?(tiếp cận|sàng lọc|đánh giá (đủ )?tiêu chuẩn)"),
             _y("số được đánh giá cho từng mục tiêu", _cung_cau(r"số (người )?(được )?đánh giá",
                                                                r"(từng|mỗi) mục tiêu", 160)))),
    "14b": ((), "bao_cao", "Lý do thí điểm kết thúc hoặc dừng.", ()),
    "16": (_KQ_TD, "ke_hoach", "Lên kế hoạch báo cáo mẫu số của từng phân tích theo mục tiêu, theo nhóm khi phù hợp.",
           (_y("mẫu số theo mục tiêu",
               _cung_cau(r"mẫu số|số người", r"(từng|mỗi) (mục tiêu|chỉ số|phân tích)", 160)),)),
    "17a": (_KQ_TD, "ke_hoach", "Lên kế hoạch báo cáo kết quả từng mục tiêu kèm khoảng tin cậy, theo nhóm khi phù hợp.",
            (_y("kết quả từng mục tiêu kèm KTC", _cung_cau(r"(từng|mỗi) (mục tiêu|chỉ số)", r"khoảng tin cậy|\bKTC\b",
                                                           200)),)),
    "18": ((), "bao_cao", "Kết quả các phân tích khác có ích cho thử nghiệm xác định.", ()),
    "19a": ((), "bao_cao", "Hệ quả ngoài ý muốn quan trọng khác (nếu có).", ()),
    "20": ((), "bao_cao", "Hạn chế của thí điểm: sai lệch và bất định còn lại về khả thi.", ()),
    "21": ((), "bao_cao", "Khả năng áp dụng phương pháp và kết quả thí điểm cho thử nghiệm xác định.", ()),
    "22": ((), "bao_cao", "Diễn giải phù hợp mục tiêu và kết quả thí điểm, cân nhắc lợi ích–tác hại.", ()),
    "22a": ((), "bao_cao", "Hàm ý chuyển tiếp sang thử nghiệm xác định, kèm sửa đổi đề xuất.", ()),
    "23": ((), "bao_cao", "Số đăng ký của thí điểm và tên cơ sở đăng ký.", ()),
    "24": ((), "bao_cao", "Nơi truy cập đề cương thí điểm.", ()),
    "26": ((), "bao_cao", "Phê duyệt đạo đức kèm số tham chiếu.", ()),
}

_SPENT_CHU_DE = {
    "1a": "Title", "1b": "Abstract", "6a": "Background and rationale", "8": "Trial design",
    "10": "Eligibility criteria", "11a": "Interventions", "14": "Sample size",
    "16a": "Allocation: sequence generation", "20a1": "Statistical methods: outcomes",
    "20a2": "Statistical methods: correlation", "20c": "Statistical methods: additional analyses",
}
_SPENT: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề mô tả có «N-of-1» (chuỗi: «chuỗi thử nghiệm N-of-1») và «đề cương».",
           (_y("N-of-1 trong tiêu đề", N_OF_1, de_muc=True), _y("đề cương trong tiêu đề", r"đề cương|protocol",
                                                                 de_muc=True))),
    "1b": ((), "bao_cao", "Tóm tắt có cấu trúc theo hướng dẫn tóm tắt của SPENT (bảng phụ lục 2).", ()),
    "6a": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
           "Nêu câu hỏi, lý do tiến hành (kèm tóm tắt nghiên cứu liên quan) và lý do dùng thiết kế N-of-1.",
           (_y("lý do dùng N-of-1", _LY_DO_N1),)),
    "8": (("thiet_ke",), "bat_buoc",
          "Nêu là một thử nghiệm hay chuỗi thử nghiệm N-of-1, tỷ lệ phân bổ, khung giả thuyết (vượt trội, tương đương, "
          "không kém hơn, thăm dò); chuỗi: thiết kế có được điều chỉnh cho từng người không.",
          (_y("một thử nghiệm hay chuỗi", _CHUOI_HAY_DON_N1), _y("tỷ lệ phân bổ", _TY_LE_PB_N1),
           _y("khung giả thuyết", _KHUNG_GIA_THUYET), _y("điều chỉnh theo từng người (chuỗi)", _CA_THE_HOA_N1,
                                                         khi=CHUOI_N1))),
    "10": (("doi_tuong",), "bat_buoc", "Nêu bệnh, tiêu chuẩn chẩn đoán, bệnh kèm và điều trị đang dùng đồng thời.",
           (_y("tiêu chuẩn chẩn đoán", _CHAN_DOAN_N1), _y("bệnh kèm", _BENH_KEM_N1),
            _y("điều trị đồng thời", _DIEU_TRI_KEM_N1))),
    "11a": (("can_thiep", "thiet_ke"), "bat_buoc",
            "Mô tả can thiệp từng giai đoạn đủ để lặp lại (cách, thời điểm dùng), số giai đoạn và lượt đổi dự kiến, độ "
            "dài mỗi giai đoạn (kể cả chạy vào, rửa thải).",
            (_y("cách và thời điểm dùng", _CACH_DUNG_N1), _y("số giai đoạn/chu kỳ", _SO_GIAI_DOAN_N1),
             _y("độ dài mỗi giai đoạn", _DO_DAI_GIAI_DOAN_N1), _y("rửa thải/chạy vào", _RUA_THAI_N1))),
    "14": (("co_mau",), "bat_buoc",
           "Nêu số giai đoạn và số lần đo trong mỗi giai đoạn cần cho một thử nghiệm; chuỗi: số người; và cách xác "
           "định kèm giả định lâm sàng, thống kê.",
           (_y("số lần đo mỗi giai đoạn", _SO_LAN_DO_N1), _y("số người (chuỗi)", CO_MAU_CUOI, khi=CHUOI_N1),
            _y("giả định lâm sàng/thống kê", _GIA_DINH_CO_MAU_N1))),
    "16a": (("ngau_nhien",), "bat_buoc",
            "Nêu phương pháp sinh trình tự phân bổ (máy tính, cân bằng thứ tự); chi tiết ràng buộc để ở tài liệu riêng "
            "người tuyển không xem được; chuỗi: yếu tố phân tầng.",
            (_y("phương pháp sinh trình tự", _SINH_THU_TU), _y("ràng buộc để ở tài liệu riêng", _TAI_LIEU_RIENG_N1),
             _y("yếu tố phân tầng (chuỗi)", r"phân tầng", khi=CHUOI_N1))),
    "20a1": (("phan_tich",), "bat_buoc",
             "Nêu phương pháp phân tích kết cục chính và phụ cho từng người; chuỗi: phương pháp tổng hợp định lượng và "
             "cách đánh giá khác biệt giữa người.",
             (_y("phân tích từng người", _PHAN_TICH_TUNG_NGUOI),
              _y("tổng hợp các thử nghiệm (chuỗi)", _TONG_HOP_CHUOI, khi=CHUOI_N1),
              _y("khác biệt giữa người (chuỗi)", _DI_BIET_GIUA_NGUOI, khi=CHUOI_N1))),
    "20a2": (("phan_tich",), "bat_buoc",
             "Nêu phương pháp xử lý tương quan đo lặp, hiệu ứng mang sang, giai đoạn hoặc trình tự.",
             (_y("tương quan đo lặp", _TUONG_QUAN_N1), _y("hiệu ứng mang sang", _MANG_SANG_N1),
              _y("hiệu ứng giai đoạn/trình tự", _HIEU_UNG_GD_N1))),
    "20c": (("phan_tich", "quan_ly_dl"), "bat_buoc",
            "Nêu phương pháp xử lý dữ liệu thiếu; chuỗi: quần thể phân tích khi không tuân thủ đề cương.",
            (_y("dữ liệu thiếu", _DU_LIEU_THIEU_N1), _y("quần thể phân tích (chuỗi)", _QUAN_THE_PT_N1, khi=CHUOI_N1))),
}

TQ_PHAM_VI = r"tổng quan phạm vi|scoping review|tổng quan định phạm vi"
#: (11/12/2026, YC-06 — trọn vòng tổng quan phạm vi) Mục của chuẩn mã chuỗi KHÔNG áp dụng cho một biến thể, theo chính
#: bảng của chuẩn biến thể: PRISMA-ScR 2018 (Tricco 2018, PMID 30178033) bỏ năm mục PRISMA về thước đo tổng hợp (13),
#: sai lệch xuyên nghiên cứu (15, 22) và phân tích bổ sung (16, 23), thay mục nguy cơ sai lệch từng nghiên cứu (12) bằng
#: mục 12 «đánh giá phê bình từng nguồn (tuỳ chọn)» và viết lại mục tổng hợp (14) thành «cách xử lý và tóm tắt dữ liệu
#: đã lập bản đồ». Đề cương tổng quan phạm vi vì vậy không có tiêu chí gộp định lượng (PRISMA-P 15a), thước đo gộp và I²
#: (15b), phân tích bổ sung (15c), sai lệch xuyên nghiên cứu (16) hay chấm mức chắc chắn của tập chứng cứ (17); đòi các
#: mục đó là đòi đề cương viết phép gộp mà thiết kế không làm. Câu hỏi theo PICO (PRISMA-P 7) thay bằng PRISMA-ScR mục
#: 4: tổng quan phạm vi hỏi theo dân số, khái niệm, bối cảnh và không có nhóm so sánh (27/12/2026). Cách tóm tắt dữ liệu
#: vẫn đo ở PRISMA-P 15d và PRISMA-ScR 14; đánh giá phê bình ở PRISMA-ScR 12. Áp ở
#: `kiem_chuan_de_cuong_theo_muc.doi_chieu` (đề cương) và `tieu_chi_ban_thao.doi_chieu_giao_thuc` (bài báo giao
#: thức) theo mã biến thể đã khai ở study_meta.
KHONG_AP_DUNG_THEO_BIEN_THE: Dict[Tuple[str, str], Dict[str, str]] = {
    ("PRISMA-P 2015", "scoping_review"): {
        "7": "thay bằng PRISMA-ScR mục 4 (câu hỏi theo dân số, khái niệm, bối cảnh — không có nhóm so sánh)",
        "14": "thay bằng PRISMA-ScR mục 12 (đánh giá phê bình từng nguồn — tuỳ chọn)",
        "15a": "tổng quan phạm vi không tổng hợp định lượng (PRISMA-ScR mục 14: tóm tắt dữ liệu đã lập bản đồ)",
        "15b": "PRISMA-ScR bỏ mục thước đo tổng hợp — tổng quan phạm vi không ước lượng hiệu ứng",
        "15c": "PRISMA-ScR bỏ mục phân tích bổ sung",
        "16": "PRISMA-ScR bỏ mục sai lệch xuyên nghiên cứu",
        "17": "tổng quan phạm vi không có ước lượng hiệu ứng để chấm mức chắc chắn của tập chứng cứ"},
}
_PRISMA_SCR_CHU_DE = {
    "1": "Title", "2": "Structured summary", "3": "Rationale", "4": "Objectives", "10": "Data charting process",
    "12": "Critical appraisal of individual sources of evidence (optional)", "14": "Synthesis of results",
    "17": "Selection of sources of evidence", "18": "Characteristics of sources of evidence",
    "21": "Synthesis of results", "27": "Funding",
}
_PRISMA_SCR: Dict[str, tuple] = {
    "1": (("dau",), "bat_buoc", "Tiêu đề nêu đây là tổng quan phạm vi.",
          (_y("tổng quan phạm vi trong tiêu đề", TQ_PHAM_VI, de_muc=True),)),
    "2": ((), "bao_cao", "Tóm tắt có cấu trúc: bối cảnh, mục tiêu, tiêu chí chọn, nguồn bằng chứng, cách lập bản đồ dữ "
                         "liệu, kết quả, kết luận.", ()),
    "3": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
          "Nêu lý do tiến hành trong bối cảnh hiểu biết hiện có và vì sao câu hỏi phù hợp cách tiếp cận tổng quan phạm "
          "vi.",
          (_y("lý do chọn tổng quan phạm vi", r"(" + TQ_PHAM_VI + r")[^.]{0,240}(vì|do|nhằm|để|phù hợp|cho phép)[^.]"
                                              r"{0,200}(lập bản đồ|mô tả|khái niệm|khoảng trống|phạm vi|loại (bằng "
                                              r"chứng|chứng cứ))|(lập bản đồ|khoảng trống|loại (bằng chứng|chứng "
                                              r"cứ))[^.]{0,200}(" + TQ_PHAM_VI + ")"),)),
    "4": (("muc_tieu", "cau_hoi"), "bat_buoc",
          "Nêu tường minh câu hỏi và mục tiêu theo các thành tố chính: dân số, khái niệm, bối cảnh.",
          (_y("dân số", r"(dân số|quần thể|Population)\s*(\([^)]*\)\s*)?(là|:|gồm)"),
           _y("khái niệm", r"(khái niệm|Concept)\s*(\([^)]*\)\s*)?(là|:|gồm)"),
           _y("bối cảnh", r"(bối cảnh|Context)\s*(\([^)]*\)\s*)?(là|:|gồm)"))),
    "10": (("trich_xuat", "quan_ly_dl"), "bat_buoc",
           "Mô tả cách lập bản đồ dữ liệu: biểu mẫu được hiệu chuẩn hoặc thử trước, làm độc lập hay lặp đôi, cách lấy "
           "và xác nhận dữ liệu với tác giả.",
           (_y("biểu mẫu thử trước/hiệu chuẩn", r"(biểu mẫu|mẫu)[^.]{0,120}(lập bản đồ|trích xuất|"
                                                r"charting)[^.]{0,160}(thử|hiệu chuẩn|thí điểm)|(thử|hiệu chuẩn|thí "
                                                r"điểm)[^.]{0,120}(biểu mẫu|mẫu) (lập bản đồ|trích xuất)"),
            _y("độc lập/lặp đôi", r"(hai|2) (người|nghiên cứu viên)[^.]{0,80}(độc lập|song song)|lặp đôi|in duplicate"),
            _y("xác nhận dữ liệu với tác giả", r"(liên hệ|liên lạc|hỏi)[^.]{0,80}tác giả|xác nhận[^.]{0,80}(tác giả|"
                                               r"nhà nghiên cứu)"))),
    "12": (("nguy_co",), "bat_buoc",
           "Nêu có đánh giá phê bình từng nguồn bằng chứng không (mục tuỳ chọn) và lý do; nếu có thì phương pháp và "
           "cách dùng kết quả.",
           (_y("có/không đánh giá phê bình kèm lý do",
               r"(không|có) (thực hiện |tiến hành )?đánh giá (phê bình|chất lượng|nguy cơ sai lệch)[^.]{0,200}(vì|do|"
               r"lý do|nhằm)|đánh giá (phê bình|chất lượng|nguy cơ sai lệch)[^.]{0,200}(vì|do|lý do|nhằm|không bắt "
               r"buộc)"),)),
    "14": (("tong_hop", "phan_tich"), "bat_buoc", "Mô tả cách xử lý và tóm tắt dữ liệu đã lập bản đồ.",
           (_y("cách tóm tắt dữ liệu lập bản đồ", r"(tóm tắt|tổng hợp|trình bày)[^.]{0,160}(dữ liệu (đã )?(lập bản đồ|"
                                                  r"trích xuất)|bản đồ (chứng cứ|bằng chứng))|dữ liệu (đã )?(lập bản "
                                                  r"đồ|trích xuất)[^.]{0,160}(tóm tắt|tổng hợp|trình bày|đếm tần suất|"
                                                  r"phân nhóm)"),)),
    "17": (("du_kien_kq", "chon_nc"), "ke_hoach",
           "Lên kế hoạch báo cáo số nguồn được sàng lọc, đánh giá và đưa vào, kèm lý do loại ở mỗi bước (lý tưởng là "
           "sơ đồ luồng).",
           (_y("số nguồn qua từng bước", r"số (nguồn|bản ghi|tài liệu|nghiên cứu)[^.]{0,200}(sàng lọc|đánh giá|đưa "
                                         r"vào)"),
            _y("lý do loại", r"lý do (loại|bị loại)|(loại|bị loại)[^.]{0,80}(kèm|với) lý do"))),
    "18": (("du_kien_kq", "trich_xuat"), "ke_hoach",
           "Lên kế hoạch trình bày, cho từng nguồn, các đặc điểm đã lập bản đồ kèm trích dẫn.",
           (_y("đặc điểm từng nguồn", r"đặc điểm[^.]{0,160}(từng|mỗi) (nguồn|nghiên cứu|tài liệu)|(từng|mỗi) (nguồn|"
                                      r"nghiên cứu|tài liệu)[^.]{0,160}đặc điểm"),
            _y("kèm trích dẫn", _cung_cau(r"đặc điểm", r"trích dẫn|tài liệu tham khảo", 200)))),
    "21": (("du_kien_kq", "tong_hop"), "ke_hoach",
           "Lên kế hoạch tóm tắt kết quả lập bản đồ theo câu hỏi và mục tiêu của tổng quan.",
           (_y("kết quả lập bản đồ theo câu hỏi/mục tiêu",
               _cung_cau(r"kết quả (lập bản đồ|tổng hợp)|bản đồ (chứng cứ|bằng chứng)|dữ liệu (đã )?lập bản đồ",
                         r"câu hỏi|mục tiêu", 200)),)),
    "27": (("trich_xuat", "du_kien_kq"), "ke_hoach",
           "Lên kế hoạch lập bản đồ nguồn tài trợ của các nguồn bằng chứng được đưa vào (tài trợ của chính tổng quan "
           "do PRISMA-P 5a–5c đo).",
           (_y("tài trợ của các nguồn bằng chứng", r"(tài trợ|kinh phí)[^.]{0,120}(của )?(từng |các )?(nguồn|nghiên "
                                                   r"cứu)( bằng chứng| được đưa vào)|(nguồn|nghiên cứu) (bằng chứng "
                                                   r")?(được )?đưa vào[^.]{0,120}(tài trợ|kinh phí)"),)),
}

GOP_MANG_LUOI = (r"phân tích gộp mạng lưới|network meta[\s-]?analys[ie]s|\bNMA\b|so sánh điều trị hỗn hợp|mixed "
                 r"treatment comparison")
BAYES = r"Bayes"
_PRISMA_NMA_CHU_DE = {
    "1": "Title", "2": "Structured summary", "3": "Rationale", "6": "Eligibility criteria", "13": "Summary measures",
    "14": "Planned methods of analysis", "S1": "Geometry of the network", "S2": "Assessment of inconsistency",
    "16": "Additional analyses", "S3": "Presentation of network structure", "S4": "Summary of network geometry",
    "21": "Synthesis of results", "S5": "Exploration for inconsistency", "23": "Results of additional analyses",
    "25": "Limitations",
}
#: mục kết quả chỉ chấm ở chương dự kiến kết quả — phần tổng hợp của Phương pháp cũng nói khoảng khả tín, không nhất
#: quán… nhưng đó là PHƯƠNG PHÁP (S2, 14), không phải kế hoạch báo cáo
_KQ_NMA = ("du_kien_kq",)
_PRISMA_NMA: Dict[str, tuple] = {
    "1": (("dau",), "bat_buoc", "Tiêu đề nêu tổng quan hệ thống có phân tích gộp mạng lưới.",
          (_y("phân tích gộp mạng lưới trong tiêu đề", GOP_MANG_LUOI, de_muc=True),)),
    "2": ((), "bao_cao",
          "Tóm tắt có cấu trúc nêu phương pháp tổng hợp mạng lưới; kết quả có thể kèm xếp hạng điều trị.", ()),
    "3": (("dat_van_de", "tong_quan", "thiet_ke"), "bat_buoc",
          "Nêu lý do tổng quan, kèm vì sao cần phân tích gộp mạng lưới.",
          (_y("lý do phân tích gộp mạng lưới", r"(" + GOP_MANG_LUOI + r")[^.]{0,240}(vì|do|nhằm|để|cho "
                                                                      r"phép)[^.]{0,200}("
                                               r"so sánh (gián tiếp|đồng thời|nhiều)|xếp hạng|chưa (có|được) so sánh "
                                               r"trực tiếp)|(chưa (có|được) so sánh trực tiếp|so sánh gián "
                                               r"tiếp)[^.]{0,200}(" + GOP_MANG_LUOI + ")"),)),
    "6": (("doi_tuong", "chon_nc", "can_thiep"), "bat_buoc",
          "Mô tả rõ các điều trị đủ điều kiện trong mạng lưới và nêu có gộp điều trị nào vào cùng một nút không (kèm "
          "lý do).",
          (_y("các điều trị trong mạng lưới", r"(can thiệp|điều trị|nút)[^.]{0,80}(trong|của) mạng lưới|nút (của "
                                              r")?(mạng lưới|điều trị)"),
           _y("gộp nút kèm lý do", r"(gộp|hợp nhất)[^.]{0,80}(vào )?(cùng )?(một )?nút[^.]{0,160}(vì|do|lý do|khi)|"
                                   r"không gộp[^.]{0,80}nút[^.]{0,160}(vì|do|lý do)"))),
    "13": (("phan_tich", "tong_hop"), "bat_buoc",
           "Nêu thước đo hiệu ứng chính và các thước đo bổ sung (xếp hạng điều trị, SUCRA) nếu dùng.",
           (_y("thước đo hiệu ứng chính", r"tỷ số (chênh|nguy cơ)|hiệu (số )?trung bình|\b(OR|RR|HR|MD|SMD)\b"),
            _y("xếp hạng/SUCRA", r"xếp hạng|SUCRA|P-score|xác suất (là )?tốt nhất"))),
    "14": (("phan_tich", "tong_hop"), "bat_buoc",
           "Nêu cách xử lý dữ liệu và kết hợp kết quả cho mỗi phân tích mạng lưới: thử nghiệm nhiều nhánh, cấu trúc "
           "phương sai, phân phối tiên nghiệm (nếu Bayes), đánh giá độ phù hợp mô hình.",
           (_y("thử nghiệm nhiều nhánh", r"(thử nghiệm|nghiên cứu) (nhiều|đa|ba) nhánh|multi[\s-]?arm"),
            _y("cấu trúc phương sai", r"phương sai[^.]{0,120}(chung|đồng nhất|giữa các so sánh|như nhau)|(không đồng "
                                      r"nhất|τ²?) (chung|như nhau)"),
            _y("phân phối tiên nghiệm (Bayes)", r"tiên nghiệm(?!\s+(thay thế|khác))|\bprior\b(?!\s+(thay thế|khác))",
               khi=BAYES),
            _y("độ phù hợp mô hình", r"độ phù hợp (của )?mô hình|\bDIC\b|độ lệch phần dư|deviance|model fit|tiêu chí "
                                     r"thông tin"))),
    "S1": (("phan_tich", "tong_hop"), "bat_buoc",
           "Mô tả cách khảo sát hình học mạng lưới và sai lệch tiềm tàng liên quan, cùng các đặc điểm dùng để mô tả "
           "tập chứng cứ.",
           (_y("khảo sát hình học mạng lưới", _cung_cau(r"(hình học|cấu trúc) (của )?mạng lưới",
                                                         r"khảo sát|mô tả|biểu diễn|đồ thị", 120)),
            _y("sai lệch liên quan mạng lưới", _cung_cau(r"sai lệch|thiên lệch", r"mạng lưới", 160)),
            _y("đặc điểm mô tả tập chứng cứ", r"số (thử nghiệm|nghiên cứu|người|bệnh nhân)[^.]{0,120}(mỗi|từng|theo) "
                                              r"(can thiệp|nút|so sánh|điều trị)"))),
    "S2": (("phan_tich", "tong_hop"), "bat_buoc",
           "Nêu phương pháp đánh giá sự phù hợp giữa chứng cứ trực tiếp và gián tiếp, và cách xử lý khi có không nhất "
           "quán.",
           (_y("đánh giá không nhất quán", r"(không nhất quán|bất nhất|inconsistency)[^.]{0,200}(tách nút|"
                                           r"node[\s-]?splitting|thiết kế\s*[×x]\s*điều trị|"
                                           r"design[\s-]?by[\s-]?treatment|Bucher|vòng (khép kín|kín|tam giác)|loop)|"
                                           r"(trực tiếp)[^.]{0,80}gián tiếp[^.]{0,120}(so sánh|đối chiếu|phù hợp)"),
            _y("xử lý khi có không nhất quán", r"(khi|nếu) (phát hiện|có|thấy)[^.]{0,40}(không nhất quán|bất "
                                               r"nhất)[^.]{0,200}(kiểm tra|xem xét|loại|phân tích|báo cáo|hồi quy)"))),
    "16": (("phan_tich", "tong_hop"), "bat_buoc",
           "Nêu các phân tích bổ sung, gồm cấu hình mạng lưới thay thế và tiên nghiệm thay thế (nếu Bayes).",
           (_y("cấu hình mạng lưới thay thế", r"(cấu hình|cách gộp|định nghĩa) (của )?(mạng lưới|nút)[^.]{0,120}(khác|"
                                              r"thay thế)|mạng lưới (thay thế|khác)"),
            _y("tiên nghiệm thay thế (Bayes)", r"(tiên nghiệm|\bprior)[^.]{0,80}(khác|thay thế)", khi=BAYES))),
    "S3": (_KQ_NMA, "ke_hoach", "Lên kế hoạch trình bày đồ thị mạng lưới các nghiên cứu được đưa vào.",
           (_y("trình bày đồ thị mạng lưới", _cung_cau(r"trình bày|báo cáo|vẽ|hình",
                                                       r"(đồ thị|sơ đồ) mạng lưới|network (graph|plot)", 120)),)),
    "S4": (_KQ_NMA, "ke_hoach",
           "Lên kế hoạch tóm tắt đặc điểm mạng lưới: số thử nghiệm và người theo can thiệp/so sánh, khoảng trống chứng "
           "cứ.",
           (_y("số thử nghiệm/người theo can thiệp", r"số (thử nghiệm|nghiên cứu|người|bệnh nhân)[^.]{0,120}(mỗi|từng|"
                                                     r"theo) (can thiệp|nút|so sánh|điều trị)"),
            _y("khoảng trống chứng cứ", r"(khoảng trống|thiếu) (chứng cứ|bằng chứng|so sánh trực tiếp)|so sánh (chưa|"
                                        r"không) có (dữ liệu|thử nghiệm)"))),
    "21": (_KQ_NMA, "ke_hoach",
           "Lên kế hoạch trình bày kết quả mỗi phân tích kèm khoảng tin cậy/khả tín; cân nhắc bảng đấu cặp, biểu đồ "
           "rừng.",
           (_y("khoảng tin cậy/khả tín", r"khoảng (tin cậy|khả tín)|\bCrI\b"),
            _y("bảng đấu cặp/biểu đồ rừng", r"bảng (đấu|so sánh) (cặp|từng cặp)|league table|biểu đồ rừng|forest "
                                            r"plot"))),
    "S5": (_KQ_NMA, "ke_hoach", "Lên kế hoạch báo cáo kết quả khảo sát không nhất quán.",
           (_y("báo cáo không nhất quán", _cung_cau(r"báo cáo|trình bày|kết quả", r"không nhất quán|bất nhất|"
                                                                                  r"inconsistency", 120)),)),
    "23": (_KQ_NMA, "ke_hoach",
           "Lên kế hoạch báo cáo kết quả phân tích bổ sung, gồm cấu hình mạng lưới thay thế.",
           (_y("báo cáo cấu hình mạng lưới thay thế", _cung_cau(r"báo cáo|trình bày|kết quả", r"mạng lưới (thay thế|"
                                                                r"khác)|cấu hình (của )?mạng lưới", 160)),)),
    "25": (("han_che", "ban_luan"), "ke_hoach",
           "Lên kế hoạch bàn tính hợp lệ của giả định bắc cầu và nhất quán, cùng các lo ngại về hình học mạng lưới.",
           (_y("giả định bắc cầu", r"bắc cầu|tính chuyển tiếp|transitivity"),
            _y("giả định nhất quán", r"(?<!không )nhất quán|consistency"))),
}


# ───────────────────────────── lắp mục kiểm ─────────────────────────────
# ─────────────── CONSORT factorial 2023 (thử nghiệm ngẫu nhiên giai thừa — biến thể factorial_rct) ───────────────
#: 17/12/2026 (phạm vi mọi loại nghiên cứu — loại 13/23). Kahan BC et al. JAMA 2023;330(21):2106-14 (PMID 38051324;
#: DOI 10.1001/jama.2023.19793; đọc toàn văn qua PubMed Central PMC7617336 ngày 17/12/2026): sửa 16 mục của CONSORT 2010
#: và THÊM mục 18b (dữ liệu theo từng nhóm điều trị). Bài mang giấy phép CC BY-NC-ND 4.0 ⇒ KHÔNG lưu nguyên văn bảng
#: kiểm: chỉ mã mục và chủ đề (nhãn mục của CONSORT 2010), tiêu chí do hệ tự viết. Mục chuẩn của thử nghiệm (đăng ký,
#: làm mù, giám sát…) do SPIRIT 2025 đo. Mục kết quả là `ke_hoach` (đề cương lên kế hoạch báo cáo theo từng so sánh
#: chính VÀ theo từng nhóm điều trị); mục chỉ có ở bài báo (1b, 13b, 14a) là `bao_cao`.
GIAI_THUA_RE = r"giai thừa|factorial"
SO_SANH_CHINH = r"so sánh chính|(hai|2|mỗi|từng) so sánh"
NHOM_DIEU_TRI_GT = (r"(bốn|4|từng|mỗi) nhóm điều trị|chứng kép|chỉ (A|B)\b|A \+ B|nhóm (A|B) đơn thuần|"
                    r"double[\s-]?control")
_CONSORT_GIAI_THUA_CHU_DE = {
    "1a": "Title (factorial)", "1b": "Abstract (factorial)", "2a": "Background and rationale for factorial design",
    "2b": "Objectives and main comparisons", "3a": "Trial design (type of factorial)",
    "4a": "Eligibility criteria for each factor", "7a": "Sample size for each main comparison",
    "7b": "Interim analyses for each main comparison", "8b": "Type of randomization (factors)",
    "12a": "Statistical methods for each main comparison", "13a": "Participant flow by main comparison",
    "13b": "Losses and exclusions by main comparison", "14a": "Recruitment periods for each factor",
    "15": "Baseline data by main comparison", "16": "Numbers analysed by main comparison",
    "17a": "Outcomes, estimation and interaction", "18b": "Additional data summaries by treatment group (new)",
    "19": "Harms by main comparison",
}
_CONSORT_GIAI_THUA: Dict[str, tuple] = {
    "1a": (("dau",), "bat_buoc", "Tiêu đề nêu rõ thử nghiệm ngẫu nhiên giai thừa.",
           (_y("thiết kế giai thừa trong tiêu đề", GIAI_THUA_RE, de_muc=True),)),
    "1b": ((), "bao_cao", "Tóm tắt bài báo theo bảng kiểm tóm tắt riêng của thử nghiệm giai thừa (Bảng 3).", ()),
    "2a": (("dat_van_de", "tong_quan", "thiet_ke", "phan_tich"), "bat_buoc",
           "Nêu lý do dùng thiết kế giai thừa, gồm việc có đặt giả thuyết về tương tác giữa các can thiệp hay không.",
           (_y("lý do chọn thiết kế giai thừa", _cung_cau(GIAI_THUA_RE, r"vì|do|nhằm|để|cho phép|phù hợp|tiết kiệm",
                                                            240)),
            _y("có/không giả thuyết tương tác", r"tương tác|interaction"))),
    "2b": (("muc_tieu", "thiet_ke", "phan_tich"), "bat_buoc",
           "Nêu những nhóm điều trị nào tạo thành từng so sánh chính.",
           (_y("các so sánh chính", SO_SANH_CHINH),
            _y("nhóm tạo thành so sánh", r"(mọi|tất cả|toàn bộ) (người|đối tượng|bệnh nhân)[^.]{0,160}(được phân|nhận)"
                                         r"[^.]{0,160}so (sánh )?với|" + NHOM_DIEU_TRI_GT))),
    "3a": (("thiet_ke", "ngau_nhien", "phan_tich"), "bat_buoc",
           "Mô tả loại thiết kế giai thừa (đầy đủ hay bộ phận), số yếu tố, các mức của từng yếu tố và tỷ lệ phân bổ.",
           (_y("loại giai thừa", r"giai thừa (đầy đủ|bộ phận|toàn phần|một phần)|(đầy đủ|bộ phận)[^.]{0,40}giai thừa|"
                                  r"\b2\s*[×x]\s*2\b"),
            _y("số yếu tố và mức", r"(hai|2|ba|3) (yếu tố|can thiệp)|(hai|2) mức|\b2\s*[×x]\s*2\b"),
            _y("tỷ lệ phân bổ", r"\d+\s*:\s*\d+|tỷ lệ (phân bổ )?(ngang nhau|bằng nhau|cân bằng)"))),
    "4a": (("doi_tuong", "thiet_ke", "phan_tich"), "bat_buoc",
           "Nêu tiêu chuẩn chọn cho từng yếu tố, ghi rõ khác biệt nếu có (giai thừa đầy đủ: một bộ tiêu chuẩn chung).",
           (_y("tiêu chuẩn chọn theo yếu tố",
               _cung_cau(r"tiêu chuẩn (chọn|lựa chọn|tham gia)|đủ điều kiện",
                         r"(cả )?hai yếu tố|(mỗi|từng) yếu tố|cả hai can thiệp", 200)),)),
    "7a": (("co_mau", "phan_tich"), "bat_buoc",
           "Nêu cách xác định cỡ mẫu cho từng so sánh chính, gồm việc có giả định tương tác khi tính hay không.",
           (_y("cỡ mẫu theo so sánh chính", _cung_cau(r"cỡ mẫu|\bn\s*=", SO_SANH_CHINH + r"|(mỗi|từng) yếu tố|"
                                                       r"hiệu ứng chính", 240)),
            _y("giả định về tương tác khi tính cỡ mẫu", _cung_cau(r"giả định|giả thiết|không có", r"tương tác", 120)))),
    "7b": ((), "bao_cao", "Khi có phân tích giữa kỳ: giải thích và quy tắc dừng, nêu khác biệt giữa các so sánh chính.",
           ()),
    "8b": (("ngau_nhien", "thiet_ke", "phan_tich"), "bat_buoc",
           "Nêu loại ngẫu nhiên hoá và các hạn chế (khối, phân tầng), và người tham gia được ngẫu nhiên hoá vào các "
           "yếu tố cùng hay khác thời điểm.",
           (_y("loại ngẫu nhiên hoá và hạn chế", r"khối|phân tầng|block|ngẫu nhiên (đơn|hoá đơn giản)"),
            _y("cùng/khác thời điểm cho các yếu tố", r"(một|cùng một) lần|cùng (một )?(thời điểm|lúc)|khác thời điểm|"
                                                     r"theo từng yếu tố|đồng thời"))),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phương pháp thống kê cho từng so sánh chính: đích ước lượng có/không có yếu tố kia, cách phân tích "
            "(giai thừa hay nhiều nhánh), cách chọn (định trước hay theo tương tác), cách đánh giá tương tác, và có "
            "hiệu chỉnh yếu tố kia không.",
            (_y("cách phân tích giai thừa/nhiều nhánh", r"phân tích (giai thừa|nhiều nhánh)|at[\s-]the[\s-]margins|"
                                                        r"inside[\s-]the[\s-]table"),
             _y("chọn định trước, không theo kiểm định tương tác", r"định trước|không (chọn|đổi)[^.]{0,80}(theo|dựa)"
                                                                   r"[^.]{0,40}(kiểm định )?tương tác"),
             _y("phương pháp đánh giá tương tác", _cung_cau(r"tương tác", r"số hạng|ước lượng|thang|khoảng tin cậy|"
                                                                          r"\bKTC\b", 160)),
             _y("hiệu chỉnh yếu tố kia", r"hiệu chỉnh (cho |theo )?yếu tố kia|hiệu chỉnh[^.]{0,60}yếu tố (A|B|còn "
                                         r"lại)"))),
    "13a": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo, cho từng so sánh chính, số người được phân bổ, nhận can thiệp dự định và được phân "
            "tích kết cục chính.",
            (_y("số người phân bổ/nhận/phân tích", r"số (người( tham gia)?|bệnh nhân|đối tượng)[^.]{0,200}(phân bổ|"
                                                   r"nhận|phân tích)"),
             _y("theo so sánh chính hoặc nhóm điều trị", SO_SANH_CHINH + "|" + NHOM_DIEU_TRI_GT))),
    "13b": ((), "bao_cao", "Báo cáo mất theo dõi và loại khỏi nghiên cứu sau ngẫu nhiên hoá theo từng so sánh chính, "
                           "kèm lý do.", ()),
    "14a": ((), "bao_cao", "Báo cáo thời gian tuyển và theo dõi cho từng yếu tố, nêu khác biệt kèm lý do.", ()),
    "15": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch bảng đặc điểm nền nhân khẩu và lâm sàng theo từng so sánh chính hoặc nhóm điều trị.",
           (_y("đặc điểm nền theo so sánh chính/nhóm điều trị",
               _cung_cau(r"đặc điểm (nền|ban đầu)", SO_SANH_CHINH + "|" + NHOM_DIEU_TRI_GT, 200)),)),
    "16": (("du_kien_kq", "phan_tich"), "ke_hoach",
           "Lên kế hoạch báo cáo, cho từng so sánh chính, số người (mẫu số) trong từng phân tích và phân tích có theo "
           "nhóm đã phân bổ ban đầu không.",
           (_y("số người trong từng phân tích", r"số (người( tham gia)?|bệnh nhân|đối tượng)[^.]{0,200}(mỗi|"
                                                r"từng) (phân tích|so sánh)|mẫu số"),
            _y("theo nhóm đã phân bổ", r"(theo|đúng) nhóm (điều trị )?(đã )?(được )?phân bổ|phân bổ ban đầu|ý định "
                                       r"điều trị|\bITT\b"))),
    "17a": (("du_kien_kq", "phan_tich"), "ke_hoach",
            "Lên kế hoạch báo cáo, cho từng so sánh chính, hiệu ứng ước tính kèm độ chính xác, và ước lượng tương tác "
            "kèm độ chính xác cho kết cục chính.",
            (_y("hiệu ứng từng so sánh chính kèm độ chính xác",
                _cung_cau(r"khoảng tin cậy|\bKTC\b|\bCI\b|độ chính xác", SO_SANH_CHINH + r"|(mỗi|từng) yếu tố|"
                                                                          r"yếu tố (A|B)", 240)),
             _y("ước lượng tương tác kèm độ chính xác",
                _cung_cau(r"tương tác", r"khoảng tin cậy|\bKTC\b|\bCI\b|độ chính xác", 160)))),
    "18b": (("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch trình bày luồng người tham gia, mất/loại, đặc điểm nền và kết cục (chính, phụ, tác hại, tuân "
            "thủ) theo từng nhóm điều trị, bên cạnh theo so sánh chính.",
            (_y("dữ liệu theo từng nhóm điều trị", NHOM_DIEU_TRI_GT),)),
    "19": (("giam_sat", "du_kien_kq", "quy_trinh"), "ke_hoach",
           "Lên kế hoạch báo cáo mọi tác hại quan trọng theo từng so sánh chính.",
           (_y("tác hại theo so sánh chính/nhóm điều trị",
               _cung_cau(r"biến cố|tác dụng (không mong muốn|phụ)|tác hại", SO_SANH_CHINH + "|" + NHOM_DIEU_TRI_GT
                         + r"|(mỗi|từng) yếu tố", 240)),)),
}
#: chuẩn → (bảng tiêu chí, {mã: (chủ đề, nguyên văn|None)})


#: 17/12/2026 (phạm vi mọi loại nghiên cứu — biến thể genetic_association, loại 12/23). STREGA 2009 bổ sung dữ kiện vào
#: 12 trong 22 mục của STROBE (Little 2009, PMID 19189221; bản đồng xuất bản PLoS Med 2009;6(2):e22, PMID 19192942, DOI
#: 10.1371/journal.pmed.1000022, CC BY — đọc toàn văn qua PubMed Central PMC2634792 ngày 17/12/2026). Bảng 1 (bảng kiểm
#: đầy đủ) và Bảng 2 là ẢNH trong PMC2634792 nhưng là BẢNG CHỮ trong bản Eur J Epidemiol (PMC2764094, đọc toàn văn
#: ngày 17/12/2026) ⇒ đối chiếu đủ 18 mục con mà STREGA thêm vào 12 mục STROBE (3, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16,
#: 17). Sáu mục đầu (3, 8b, 12f, 12g, 12h, 13a) là năm vùng đặc biệt của STREGA (lỗi định kiểu gen, phân tầng quần
#: thể, suy luận đơn bội, Hardy–Weinberg, nhân rộng); mười hai mục sau theo Bảng 1: chọn tập con (6a), danh pháp biến
#: thể và biến liên quan phân tầng (7b), sai lệch do điều trị khi kết cục định lượng (9b, 11), phần mềm và tuỳ chọn
#: (12a), nhiều so sánh (12i, 16d), quan hệ họ hàng (12j), thông tin theo kiểu gen (14a, 15), nhiều biến thể (17b,
#: 17c). Mục chỉ đúng với một tình huống (tập con, kết cục định lượng, nhiều biến thể) có điều kiện áp dụng ở mức mục.
#: Chủ đề giữ nhãn tiếng Anh của mục STROBE tương ứng; tiêu chí do hệ tự viết — KHÔNG lưu nguyên văn bảng gốc.
_STREGA_CHU_DE = {
    "3": "Objectives (STREGA: first report or replication)",
    "8b": "Data sources/measurement (STREGA: genotyping methods and errors)",
    "12f": "Statistical methods (STREGA: Hardy–Weinberg equilibrium)",
    "12g": "Statistical methods (STREGA: inferring genotypes or haplotypes)",
    "12h": "Statistical methods (STREGA: population stratification)",
    "13a": "Participants (STREGA: genotyping attempted and successful)",
    "6a": "Participants (STREGA: selection of subsets from a larger study)",
    "7b": "Variables (STREGA: genetic variant nomenclature and stratification variables)",
    "9b": "Bias (STREGA: pharmacotherapy bias for quantitative outcomes)",
    "11": "Quantitative variables (STREGA: effects of treatment)",
    "12a": "Statistical methods (STREGA: software version and options)",
    "12i": "Statistical methods (STREGA: multiple comparisons and false positives)",
    "12j": "Statistical methods (STREGA: relatedness among subjects)",
    "14a": "Descriptive data (STREGA: information by genotype)",
    "15": "Outcome data (STREGA: numbers or outcomes by genotype category)",
    "16d": "Main results (STREGA: adjustments for multiple comparisons)",
    "17b": "Other analyses (STREGA: summary of all analyses of numerous variants)",
    "17c": "Other analyses (STREGA: access to detailed results)",
}
#: Điều kiện áp dụng ở mức mục (văn bản không có điều kiện ⇒ mục «không áp dụng», không phải đạt)
_DT_TAP_CON = (r"(tập con|mẫu con)[^.]{0,120}(nghiên cứu|thuần tập|ngân hàng)|(ngân hàng (mẫu|sinh học)|biobank|"
               r"nghiên cứu (gốc|mẹ))[^.]{0,120}(có sẵn|đã có|lấy (từ|ra)|chọn)")
_DT_KET_CUC_DINH_LUONG = (r"tính trạng định lượng|kiểu hình định lượng|quantitative trait|"
                          r"kết cục (chính )?(là )?(biến )?(định lượng|liên tục)")
_DT_NHIEU_BIEN_THE = (r"(liên quan|nghiên cứu) toàn (hệ|bộ) gen|genome[\s-]?wide|\bGWAS\b|chip (SNP|gen)|"
                      r"(hàng (trăm|nghìn)|nhiều) (biến thể|SNP|đa hình)")
_DT_NHIEU_SO_SANH = (r"(nhiều|đa) so sánh|so sánh bội|dương tính giả|Bonferroni|tỷ lệ phát hiện sai|"
                     r"false discovery|\bFDR\b")
_STREGA: Dict[str, tuple] = {
    "3": (("muc_tieu", "cau_hoi", "thiet_ke"), "bat_buoc",
          "Nêu rõ nghiên cứu là báo cáo đầu tiên về liên quan di truyền này, một nỗ lực nhân rộng, hay cả hai.",
          (_y("báo cáo đầu tiên hay nhân rộng",
              r"(báo cáo|công bố) đầu tiên|lần đầu (được )?(báo cáo|công bố|khảo sát)|nhân rộng|lặp lại (kết quả|phát "
              r"hiện)|khẳng định lại (kết quả|phát hiện|liên quan)|replication"),)),
    # phần chấm 8b gồm cả phơi nhiễm và phân tích: đề cương nộp của mã chuỗi bệnh–chứng in mục biến thể đo phơi nhiễm
    # (định kiểu gen) ở khối «Yếu tố riêng của biến thể thiết kế» của 4.10 (17/12/2026, khi STREGA bật chặn)
    "8b": (("cong_cu", "quy_trinh", "bien_so", "quan_ly_dl", "phoi_nhiem", "phan_tich"), "bat_buoc",
           "Mô tả phương pháp phòng xét nghiệm: nguồn và cách bảo quản DNA, phương pháp và nền tảng định kiểu gen "
           "(kèm thuật toán gọi alen và phiên bản), tỷ lệ lỗi và tỷ lệ gọi được; nêu nơi làm xét nghiệm; so sánh "
           "được giữa các nhóm nếu có hơn một nơi; gán kiểu gen đồng thời cho toàn bộ mẫu hay theo lô.",
           (_y("nguồn và bảo quản DNA", r"\b(DNA|ADN)\b[^.]{0,160}(tách chiết|bảo quản|lưu|máu toàn phần|mẫu)|"
                                        r"(tách chiết|bảo quản|lưu)[^.]{0,80}\b(DNA|ADN)\b"),
            _y("phương pháp/nền tảng định kiểu gen", r"định kiểu gen|kiểu gen hoá|genotyp|\bTaqMan\b|\bPCR\b|"
                                                     r"giải trình tự|nền tảng[^.]{0,60}kiểu gen"),
            _y("tỷ lệ lỗi và tỷ lệ gọi được", r"tỷ lệ (lỗi|gọi được|gọi kiểu gen)|call rate|lặp mù|mẫu lặp|"
                                              r"kiểm tra (lặp|trùng lặp) (mù|ngẫu nhiên)"),
            _y("nơi làm xét nghiệm", r"(phòng xét nghiệm|labo|khoa (xét nghiệm|sinh hoá|huyết học)|trung tâm)"
                                     r"[^.]{0,120}(thực hiện|định kiểu gen|xét nghiệm)|định kiểu gen[^.]{0,120}"
                                     r"(tại|ở) (phòng|khoa|trung tâm)|nơi (làm|thực hiện) (xét nghiệm|định kiểu "
                                     r"gen)"),
            _y("gán kiểu gen đồng thời hay theo lô", r"(đồng thời|cùng một lượt|một lần|theo lô|từng lô|theo mẻ)"
                                                     r"[^.]{0,120}(kiểu gen|mẫu)|kiểu gen[^.]{0,120}(đồng thời|theo "
                                                     r"lô|từng lô|theo mẻ)"))),
    "12f": (("phan_tich",), "bat_buoc",
            "Nêu có xét cân bằng Hardy–Weinberg hay không, và nếu có thì bằng phương pháp nào.",
            (_y("cân bằng Hardy–Weinberg", r"Hardy[–\-\s]?Weinberg"),
             _y("phương pháp kiểm cân bằng", r"Hardy[–\-\s]?Weinberg[^.]{0,200}(kiểm định (chính xác|exact)|chính xác|"
                                             r"khi bình phương|chi bình phương|χ²|ngưỡng p|Wigginton)|"
                                             r"(kiểm định (chính xác|exact)|Wigginton)[^.]{0,200}Hardy"))),
    "12g": (("phan_tich", "bien_so"), "bat_buoc",
            "Nêu phương pháp suy luận kiểu gen hoặc đơn bội (nếu có dùng), hoặc nói rõ là không suy luận.",
            (_y("suy luận kiểu gen/đơn bội hay không", r"(không|chưa) (suy luận|ước lượng|gán|điền khuyết)[^.]{0,80}"
                                                       r"(kiểu gen|đơn bội|haplotype)|"
                                                       r"(suy luận|ước lượng|điền khuyết|imputation)[^.]{0,80}"
                                                       r"(kiểu gen|đơn bội|haplotype)|"
                                                       r"(đơn bội|haplotype)[^.]{0,120}(phương pháp|suy luận|"
                                                       r"không)"),)),
    "12h": (("phan_tich", "sai_so"), "bat_buoc",
            "Nêu phương pháp dùng để đánh giá hoặc xử lý phân tầng quần thể, hoặc nói rõ là không dùng phương pháp "
            "nào.",
            (_y("phân tầng quần thể", r"phân tầng quần thể|population stratification|cấu trúc quần thể"),
             _y("cách đánh giá/xử lý hoặc nêu rõ không dùng",
                r"phân tầng quần thể[^.]{0,240}(thành phần chính|genomic control|kiểm soát bộ gen|"
                r"(không|chưa) (dùng|áp dụng|sử dụng)|cùng dân tộc|cùng (một )?quần thể|ghép theo dân tộc)|"
                r"(thành phần chính|genomic control)[^.]{0,200}phân tầng"))),
    "13a": (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach",
            "Lên kế hoạch báo cáo số người được thử định kiểu gen và số người định kiểu gen thành công.",
            (_y("số người thử và số người thành công",
                r"(số (người|mẫu|đối tượng))[^.]{0,160}(định kiểu gen (thành công|được|thất bại)|không định được kiểu "
                r"gen)|định kiểu gen[^.]{0,160}(thành công|thất bại|không (định )?được)[^.]{0,80}(số|báo cáo|ghi)"),)),
    # ── mười hai mục con còn lại của Bảng 1 (đối chiếu PMC2764094 ngày 17/12/2026) ──
    "6a": (("doi_tuong", "chon_mau"), "bat_buoc",
           "Khi người tham gia là một tập con của một nghiên cứu lớn hơn: nêu tiêu chí và cách chọn tập con.",
           (_y("tiêu chí và cách chọn tập con", r"(tập con|mẫu con)[^.]{0,200}(chọn|tiêu chí|lấy|gồm)|"
                                                r"(chọn|lấy)[^.]{0,160}(tập con|mẫu con)"),),
           _DT_TAP_CON, "người tham gia lấy từ một nghiên cứu hoặc ngân hàng mẫu lớn hơn"),
    "7b": (("bien_so", "phoi_nhiem", "bang_bien"), "bat_buoc",
           "Định nghĩa phơi nhiễm di truyền (biến thể) theo một hệ danh pháp thông dụng; nêu các biến có thể liên quan "
           "tới phân tầng quần thể (nhiễu do nguồn gốc dân tộc).",
           (_y("danh pháp biến thể", r"\brs\d{3,}\b|danh pháp|HGVS|\b[A-Z][A-Z0-9]{2,}\*\d+\b"),
            _y("biến liên quan phân tầng quần thể", r"dân tộc|tổ tiên|nguồn gốc (địa lý|dân tộc)|thành phần chính"))),
    "9b": (("sai_so", "phan_tich"), "bat_buoc",
           "Khi kết cục là biến định lượng: nêu có khảo sát sai lệch do điều trị bằng thuốc hay không (ví dụ người "
           "đang dùng thuốc làm thay đổi chính tính trạng đo), độ lớn và cách xử lý.",
           (_y("sai lệch do điều trị bằng thuốc",
               r"(điều trị|dùng thuốc|thuốc)[^.]{0,200}(sai lệch|hiệu chỉnh|cộng (thêm|lại)|loại|xử lý|thay đổi)"
               r"[^.]{0,120}(kết cục|tính trạng|trị số|giá trị)"),),
           _DT_KET_CUC_DINH_LUONG, "kết cục là tính trạng định lượng"),
    "11": (("phan_tich", "bien_so"), "bat_buoc",
           "Khi kết cục là biến định lượng chịu ảnh hưởng của điều trị: mô tả cách xử lý hiệu ứng điều trị trong phân "
           "tích.",
           (_y("cách xử lý hiệu ứng điều trị",
               r"(hiệu ứng|tác động|ảnh hưởng) (của )?(điều trị|thuốc)[^.]{0,200}(hiệu chỉnh|cộng|thay thế|loại|mô "
               r"hình|xử lý|kiểm duyệt)|(hiệu chỉnh|cộng|thay thế)[^.]{0,120}(giá trị|trị số)[^.]{0,120}"
               r"(điều trị|thuốc)"),),
           _DT_KET_CUC_DINH_LUONG, "kết cục là tính trạng định lượng"),
    "12a": (("phan_tich",), "bat_buoc",
            "Nêu phần mềm và phiên bản dùng để phân tích, cùng các tuỳ chọn (thiết lập) đã chọn.",
            (_y("phần mềm và phiên bản", r"(phần mềm|\bR\b|SPSS|Stata|PLINK|\bSAS\b|Python)[^.]{0,240}"
                                         r"(phiên bản|version|\b\d+\.\d+)"),
             _y("tuỳ chọn/thiết lập", r"tuỳ chọn|tùy chọn|thiết lập|cấu hình|nhật ký phân tích"))),
    "12i": (("phan_tich",), "bat_buoc",
            "Mô tả cách xử lý nhiều so sánh hoặc kiểm soát nguy cơ dương tính giả (kể cả khi quyết định không hiệu "
            "chỉnh, nêu lý do).",
            (_y("nhiều so sánh / dương tính giả", _DT_NHIEU_SO_SANH),)),
    "12j": (("phan_tich", "doi_tuong", "chon_mau"), "bat_buoc",
            "Mô tả cách xử lý quan hệ họ hàng giữa các đối tượng (đánh giá, hiệu chỉnh, hoặc loại trừ khi tuyển và lý "
            "do).",
            (_y("quan hệ họ hàng", r"quan hệ (họ hàng|huyết thống)|họ hàng|cùng (một )?(gia đình|huyết thống)|"
                                   r"relatedness"),)),
    "14a": (("du_kien_kq",), "ke_hoach",
            "Cân nhắc trình bày thông tin theo kiểu gen (đặc điểm hoặc số người theo từng kiểu gen).",
            (_y("thông tin theo kiểu gen", r"theo (từng )?kiểu gen|\|\s*(Đồng hợp|Dị hợp)"),)),
    "15": (("du_kien_kq",), "ke_hoach",
           "Lên kế hoạch báo cáo số người trong từng nhóm kiểu gen (bệnh–chứng) hoặc kết cục theo từng nhóm kiểu gen "
           "(thuần tập, cắt ngang).",
           (_y("số hoặc kết cục theo từng nhóm kiểu gen",
               r"tần số kiểu gen|(số|kết cục)[^.]{0,80}(từng|mỗi|theo) (nhóm )?kiểu gen|"
               r"\|\s*(Đồng hợp|Dị hợp)[^\n]*\|\s*(…|\d)"),)),
    "16d": (("phan_tich", "du_kien_kq"), "ke_hoach",
            "Lên kế hoạch báo cáo kết quả của các hiệu chỉnh cho nhiều so sánh (hoặc nêu không hiệu chỉnh và lý do).",
            (_y("kết quả hiệu chỉnh nhiều so sánh", _DT_NHIEU_SO_SANH),)),
    "17b": (("phan_tich", "du_kien_kq"), "ke_hoach",
            "Khi khảo sát nhiều biến thể di truyền: lên kế hoạch tóm tắt kết quả của mọi phân tích đã làm.",
            (_y("tóm tắt mọi phân tích", r"(mọi|tất cả|toàn bộ) (các )?(phân tích|biến thể|mô hình)[^.]{0,160}"
                                         r"(báo cáo|tóm tắt|trình bày)|(báo cáo|tóm tắt|trình bày)[^.]{0,160}"
                                         r"(mọi|tất cả|toàn bộ) (các )?(phân tích|biến thể|mô hình)"),),
            _DT_NHIEU_BIEN_THE, "khảo sát nhiều biến thể di truyền"),
    "17c": (("pho_bien", "quan_ly_dl", "du_kien_kq", "phan_tich"), "ke_hoach",
            "Khi kết quả chi tiết đặt ở nơi khác (phụ lục điện tử, kho dữ liệu công khai): nêu cách truy cập.",
            (_y("cách truy cập kết quả chi tiết", r"(kết quả|số liệu|thống kê) (chi tiết|tóm tắt|đầy đủ)[^.]{0,200}"
                                                 r"(truy cập|kho|phụ lục|công bố|đăng)"),),
            _DT_NHIEU_BIEN_THE, "khảo sát nhiều biến thể di truyền (kết quả chi tiết thường đặt ở nơi khác)"),
}


# ─────────────── STROBE EPIC 2026 (nghiên cứu ước lượng tỷ lệ hiện mắc/mới mắc) ───────────────
#: 22/12/2026. Murthy S et al. Ann Intern Med 2026;179(9):1280-1289 (PMID 42475690, PMC13571762; doi:10.7326/
#: ANNALS-25-02412), toàn văn và Bảng 1 đọc qua PubMed Central ngày 22/12/2026: 47 mục ở 15/22 miền của STROBE và một
#: tiểu miền mới (23). CỘNG THÊM vào STROBE 2007, không thay. Ba loại mục: thiết yếu · «khi áp dụng/khi liên quan»
#: (điều kiện ở mức mục, dưới đây) · tuỳ ý.
#: ĐÍNH CHÍNH của bài (PMID 42636454, doi:10.7326/ANNALS-26-03339, 25/08/2026): CHƯA đọc được nội dung — PubMed không có
#: tóm tắt, trang tạp chí chặn truy cập tự động. Đọc được thì đối chiếu lại bảng này.
#: Giấy phép dùng lại của bảng chưa xác định ⇒ KHÔNG lưu nguyên văn: chỉ mã mục, chủ đề ngắn, tiêu chí hệ tự viết.
#: Mã mục giữ số của bảng gốc («1·1)» → «1.1», «5·3a)» → «5.3a», «6·2c) i.» → «6.2c-i», «10·1a) a.» → «10.1a-a»).
_STROBE_EPIC_CHU_DE = {
    "1.1": "Title/abstract: prevalence or incidence terms",
    "1.2": "Abstract: selection, population, place, time",
    "1.3": "Abstract: numerators, denominators, uncertainty",
    "2.1": "Background: key previous prevalence/incidence studies",
    "4.1": "Study design: justification for estimating prevalence/incidence",
    "4.2": "Study design: surveillance or data collection activities",
    "4.3": "Study design: calendar dates (month and year)",
    "5.1": "Setting: study site selection",
    "5.2": "Setting: characteristics of location and population",
    "5.3a": "Setting: surveillance locations, type and size",
    "5.3b": "Setting: other providers where care could be sought",
    "5.3c": "Setting: households defined, identified, selected",
    "5.4a": "Setting: sentinel surveillance locations",
    "5.4b": "Setting: healthcare utilisation survey",
    "6.1a": "Participants: denominator population",
    "6.1b": "Participants: migration, births, deaths",
    "6.2a": "Participants: replicable diagnostic criteria",
    "6.2b": "Participants: case definitions (person, place, time)",
    "6.2c-i": "Participants: definitions of complications",
    "6.2c-ii": "Participants: attribution of complication or death",
    "6.3a": "Participants: case ascertainment and completeness",
    "6.3b": "Participants: reasons eligible persons not assessed",
    "7.1": "Variables: non-overlapping age ranges",
    "8.1": "Measurement: quality control of diagnostic methods",
    "10.1a-a": "Study size: design effect (hybrid surveillance)",
    "10.1a-b": "Study size: sampling weights (hybrid surveillance)",
    "11.1a": "Quantitative variables: under-reporting adjustment factors",
    "11.1b": "Quantitative variables: derivation of adjustment factors",
    "12.1": "Statistical methods: prevalence/incidence, uncertainty, software",
    "14.1a": "Descriptive data: circumstances affecting estimates",
    "14.1b": "Descriptive data: population fluctuations",
    "15.1": "Outcome data: whole population and subgroups",
    "15.2": "Outcome data: zero counts versus missing",
    "16.1": "Main results: crude numerators and denominators",
    "16.2": "Main results: unadjusted/adjusted estimates with uncertainty",
    "19.1": "Limitations: biases not addressed",
    "19.2": "Limitations: case ascertainment and diagnostic criteria",
    "19.3": "Limitations: data source and measurement quality",
    "19.4": "Limitations: incomplete coverage",
    "21.1": "Generalisability: person, place, time",
    "21.2": "Generalisability: implications",
    "21.3": "Generalisability: policy implications in context",
    "23.1": "Appendix: methodological details and formulae",
    "23.2a": "Data availability: reproduce estimates",
    "23.2b": "Data availability: re-analysis with newer criteria",
    "23.3": "Data availability: genome sequence data",
    "23.4": "Protocol: registered or appended",
}
_EPIC_BAT_DINH = r"khoảng tin cậy|\bKTC\b|\bCI\b|khoảng khả tín|Wilson|Clopper"
#: điều kiện ở mức mục («where applicable/relevant» của bảng gốc)
_EPIC_CO_SO_Y_TE = r"Bệnh viện|phòng khám|Khoa Khám bệnh|Trạm y tế|Trung tâm Y tế|cơ sở (y tế|khám)"
_EPIC_HO_GIA_DINH = (r"(chọn|khảo sát|điều tra|lấy mẫu|danh sách|khung mẫu)[^.\n]{0,60}hộ gia đình|"
                     r"hộ gia đình[^.\n]{0,60}(được chọn|trong mẫu|được khảo sát)")
_EPIC_GIAM_SAT_DIEM = r"giám sát (trọng điểm|kết hợp|lai)|sentinel|hybrid surveillance"
_EPIC_GIAM_SAT_LAI = r"giám sát (kết hợp|lai)|hybrid surveillance"
#: quần thể DÂN CƯ (có nhập cư, xuất cư, sinh, tử) — không phải chữ «cộng đồng» nhắc tình cờ
_EPIC_DAN_CU = (r"người[\s-]năm|person[\s-]?years|điều tra dân số|giám sát dân số|"
                r"(chọn|mẫu|khảo sát|điều tra)[^.\n]{0,60}(hộ gia đình|cư dân|người dân (đang )?(sống|cư trú|thường "
                r"trú))")
_EPIC_BIEN_CHUNG = r"@muc_tieu:t[ỷỉ] (lệ|suất)[^.;,\n]{0,60}(biến chứng|tử vong)"
_EPIC_CHINH_SACH = (r"(hàm ý|khuyến nghị|kiến nghị|đề xuất)[^.\n]{0,100}(chính sách|quản lý|nhà quản lý|lãnh đạo|"
                    r"Bộ Y tế|Sở Y tế|Bệnh viện)")


def _epic_khao_sat_su_dung_dich_vu(md: str) -> bool:
    """STROBE EPIC 5.4b chỉ áp khi giám sát trọng điểm/lai CÓ điều tra sử dụng dịch vụ y tế — một khảo sát sử dụng dịch
    vụ y tế đứng riêng không phải giám sát trọng điểm."""
    return (co_dieu_kien(_EPIC_GIAM_SAT_DIEM, md)
            and co_dieu_kien(r"(điều tra|khảo sát)[^.\n]{0,40}sử dụng dịch vụ|utili[sz]ation survey", md))


DIEU_KIEN_HAM["epic_khao_sat_su_dung_dich_vu"] = _epic_khao_sat_su_dung_dich_vu
_EPIC_THANG_NAM = (r"\b\d{1,2}/\d{1,2}/(19|20)\d{2}\b|\b\d{1,2}/(19|20)\d{2}\b|\btháng\s+\d{1,2}(/|\s+năm\s+)"
                   r"(19|20)\d{2}")
_EPIC_NOI_KHAC = r"(nơi|cơ sở|bệnh viện|phòng khám|tuyến)( y tế| khám)? (khác|tư nhân|tư|ngoài)"
_EPIC_SUY_RONG = (r"(suy rộng|khái quát hoá|khái quát hóa|giá trị ngoại|đại diện cho|generali[sz]|"
                  r"(kết quả|kết luận|ước lượng)[^.\n]{0,40}áp dụng cho)")
_STROBE_EPIC: Dict[str, tuple] = {
    "1.1": ((), "bao_cao", "Nhan đề hoặc tóm tắt dùng đúng thuật ngữ tỷ lệ hiện mắc/mới mắc khi đó là mục tiêu chính.",
            ()),
    "1.2": ((), "bao_cao", "Tóm tắt nêu cách chọn người tham gia, quần thể, nơi và thời gian.", ()),
    "1.3": ((), "bao_cao", "Tóm tắt nêu tử số, mẫu số, tỷ lệ kèm độ bất định.", ()),
    "2.1": (("dat_van_de", "tong_quan"), "bat_buoc",
            "Tóm tắt các nghiên cứu trước về tỷ lệ hiện mắc/mới mắc liên quan câu hỏi, hoặc nêu là chưa có.",
            (_y("tỷ lệ của nghiên cứu trước kèm trích dẫn",
                r"(t[ỷỉ] lệ|tần suất|prevalence|incidence)[^\n]{0,400}?\d+([.,]\d+)?\s*%[^\n]{0,400}?\[\d+|"
                r"(chưa (có|tìm thấy)|không tìm thấy) (nghiên cứu|số liệu|công bố)[^.\n]{0,160}(t[ỷỉ] lệ|mắc)"),)),
    "4.1": (("thiet_ke",), "bat_buoc", "Nêu lý do chọn thiết kế này để ước lượng tỷ lệ hiện mắc/mới mắc.",
            (_y("lý do chọn thiết kế", _cung_cau(r"thiết kế|cắt ngang", r"phù hợp|thích hợp|cho phép|\bvì\b|lý do|"
                                                 r"(để|nhằm) (ước (lượng|tính)|mô tả|xác định|đo)")),)),
    "4.2": (("thiet_ke", "dia_diem", "quy_trinh", "cong_cu"), "bat_buoc",
            "Mô tả hoạt động giám sát hoặc thu thập dữ liệu và gọi đúng loại: chủ động/thụ động, hồi cứu/tiến cứu, dựa "
            "vào quần thể, dữ liệu hành chính hoặc thường quy.",
            (_y("loại hoạt động thu thập", r"hồi cứu|tiến cứu|giám sát (chủ động|thụ động|trọng điểm)|dựa (vào|trên) "
                                           r"(quần thể|cộng đồng)|(dữ liệu|số liệu)[^.\n]{0,40}(thường quy|hành chính|"
                                           r"sẵn có)|thu (thập )?(mới|trực tiếp)|khám sàng lọc|phỏng vấn trực tiếp"),
             _y("nguồn hoặc cách lấy dữ liệu", r"trích|phỏng vấn|khám|xét nghiệm|bộ câu hỏi|hồ sơ|\bHIS\b|sổ"))),
    "4.3": (("dia_diem",), "bat_buoc", "Ghi ngày theo lịch, ít nhất tới tháng và năm, cho tuyển chọn và thu thập dữ "
                                       "liệu (và theo dõi nếu có).",
            (_y("mốc tới tháng và năm", _EPIC_THANG_NAM),)),
    "5.1": (("dia_diem", "thiet_ke", "chon_mau"), "bat_buoc",
            "Nêu cách chọn hoặc lý do chọn địa điểm nghiên cứu và nơi thu thập dữ liệu trong địa điểm đó.",
            (_y("cách hoặc lý do chọn địa điểm",
                r"(lý do chọn|(lựa )?chọn) (địa điểm|địa bàn|nơi (nghiên cứu|thu thập)|cơ sở|bệnh viện|khoa|phòng khám|"
                r"xã|phường)\b(?! theo dõi)|(địa điểm|địa bàn|nơi nghiên cứu|cơ sở|bệnh viện|khoa|xã|phường)\b"
                r"[^.\n]{0,120}(được (lựa )?chọn|chọn (có chủ đích|thuận tiện|vì|do))"),)),
    "5.2": (("dia_diem", "doi_tuong"), "bat_buoc",
            "Mô tả đặc điểm của nơi nghiên cứu và của quần thể nghiên cứu.",
            (_y("đặc điểm nơi nghiên cứu", r"tuyến (cuối|trung ương|tỉnh|huyện|cơ sở|xã|quân khu)|thành thị|nông thôn|"
                                           r"đô thị|miền núi|mật độ dân|hạ tầng|hạng (đặc biệt|I|II|III|\d)\b|khí hậu|"
                                           r"bệnh viện (đa khoa|chuyên khoa|quân đội)"),
             _y("đặc điểm quần thể", r"người (bệnh|dân)[^.\n]{0,60}(gồm|chủ yếu|phần lớn|đa số)|\bBHYT\b|bảo hiểm y tế|"
                                     r"cơ cấu tuổi|nghề nghiệp|thu nhập|điều kiện kinh tế|dân tộc"))),
    "5.3a": (("dia_diem",), "bat_buoc",
             "Mô tả nơi thu thập dữ liệu theo loại hình (tuyến, nội trú/ngoại trú, công/tư, chuyên khoa) và quy mô "
             "(lượt khám, số giường, số hộ).",
             (_y("loại hình nơi thu thập", r"ngoại trú|nội trú|phòng khám|Khoa Khám bệnh|công lập|tư nhân|chuyên khoa|"
                                           r"hộ gia đình|trạm y tế|tuyến (cuối|trung ương|tỉnh|huyện|cơ sở|xã)"),
              _y("quy mô bằng số", r"\d[\d.,]*\s*lượt( khám)?( bệnh)?\s*(/|mỗi|một|trong|hằng|hàng)\s*(ngày|tuần|tháng|"
                                   r"năm)|\d[\d.,]*\s*(giường|hộ|phòng khám|người dân|dân)\b|"
                                   r"(quy mô|lượng bệnh|số lượt khám|số giường|dân số)[^.\n]{0,80}\d"))),
    "5.3b": (("dia_diem", "sai_so", "han_che"), "bat_buoc",
             "Nghiên cứu tại cơ sở y tế: nêu loại và số nơi khác mà người đủ tiêu chuẩn có thể đã tới khám.",
             (_y("nơi khám khác của người đủ tiêu chuẩn",
                 r"(có thể|cũng|đồng thời|còn|đã|từng)[^.\n]{0,60}(khám|điều trị|theo dõi|chăm sóc|chữa "
                 r"bệnh)[^.\n]{0,40}"
                 r"(ở|tại) (các |những |một )?" + _EPIC_NOI_KHAC + r"|\b\d+ (cơ sở|bệnh viện|phòng khám)[^.\n]{0,60}"
                 r"(trên địa bàn|trong (khu vực|vùng|bán kính)|lân cận)"),),
             _EPIC_CO_SO_Y_TE, "nghiên cứu dựa vào cơ sở y tế"),
    "5.3c": (("chon_mau", "doi_tuong", "dia_diem", "bien_so"), "bat_buoc",
             "Nghiên cứu theo hộ: nêu cách định nghĩa, xác định và chọn hộ gia đình.",
             (_y("định nghĩa hộ",
                 _cung_cau(r"hộ gia đình|\bhộ\b", r"định nghĩa|được hiểu|là (những|nhóm|một)|gồm", 160)),
              _y("cách xác định và chọn hộ", _cung_cau(r"hộ gia đình|\bhộ\b", r"danh sách|khung mẫu|bản đồ|ngẫu "
                                                                              r"nhiên|hệ "
                                                                         r"thống|cụm|bước nhảy", 160))),
             _EPIC_HO_GIA_DINH, "chọn mẫu theo hộ gia đình"),
    "5.4a": (("dia_diem", "chon_mau", "thiet_ke"), "bat_buoc",
             "Giám sát trọng điểm: mô tả các điểm giám sát và cách chọn điểm.",
             (_y("điểm giám sát và cách chọn", _cung_cau(r"điểm giám sát|giám sát trọng điểm|sentinel",
                                                      r"chọn|lý do|tiêu chí|dựa (vào|trên)")),),
             _EPIC_GIAM_SAT_DIEM, "giám sát trọng điểm hoặc giám sát lai"),
    "5.4b": (("dia_diem", "chon_mau", "cong_cu"), "bat_buoc",
             "Có điều tra sử dụng dịch vụ y tế đi kèm: nêu cỡ, thời gian, cách chọn vùng và người, câu hỏi đã dùng.",
             (_y("cỡ và thời gian của điều tra", _cung_cau(r"sử dụng dịch vụ", r"\d[\d.,]*\s*(hộ|người)|" + NGAY, 240)),
              _y("cách chọn và câu hỏi", _cung_cau(r"sử dụng dịch vụ", r"chọn|câu hỏi", 240))),
             "§epic_khao_sat_su_dung_dich_vu", "giám sát trọng điểm/lai có điều tra sử dụng dịch vụ y tế"),
    "6.1a": (("chon_mau", "co_mau", "doi_tuong"), "bat_buoc",
             "Nêu quần thể làm mẫu số: chọn hoặc ước tính người (hay người-năm) thế nào, từ nguồn nào.",
             (_y("nguồn của mẫu số", r"khung mẫu|danh sách (người|bệnh nhân|hộ|toàn bộ|hồ sơ)|tổng điều tra|điều tra "
                                     r"dân "
                                     r"số|(toàn bộ|tất cả) (người|bệnh nhân|hồ sơ)|quần thể (nguồn|đích)"),
              _y("cách chọn người vào nghiên cứu", r"ngẫu nhiên|liên tiếp|thuận tiện|chọn mẫu toàn bộ|lấy toàn bộ|"
                                                   r"chọn mẫu (cụm|hệ thống|phân tầng|nhiều giai đoạn)"))),
    "6.1b": (("dia_diem", "chon_mau", "doi_tuong", "phan_tich"), "bat_buoc",
             "Quần thể dân cư: nêu mức nhập cư, xuất cư, sinh, tử trong thời gian nghiên cứu nếu có số liệu.",
             (_y("nhập cư, xuất cư, sinh, tử", r"nhập cư|xuất cư|di cư|di dân|(tỷ|tỉ) suất (sinh|chết|tử)|biến động "
                                               r"dân "
                                              r"số"),),
             _EPIC_DAN_CU, "mẫu số là quần thể dân cư hoặc người-năm"),
    "6.2a": (("doi_tuong", "bien_so", "bang_bien", "cong_cu"), "bat_buoc",
             "Nêu tiêu chuẩn chẩn đoán đủ chi tiết để người khác lặp lại được: nguồn tiêu chuẩn và ngưỡng.",
             (_y("tiêu chuẩn có nguồn", r"(theo|tiêu chuẩn|định nghĩa|thang|chẩn "
                                        r"đoán)[^.\n]{0,100}(KDIGO|\bADA\b|\bWHO\b|"
                                       r"Tổ chức Y tế|\bDSM|\bICD|Bộ Y tế|\bIDF\b|\bESC\b|\bAHA\b|\bJNC|\bGOLD\b|"
                                       r"hướng dẫn|Hiệp hội|\[\d)"),
              _y("ngưỡng hoặc tiêu chí cụ thể",
                 r"(?:[<>≥≤]|từ) ?\d[\d.,]*\s*(?:mL|mg|g/|mmol|µmol|μmol|mmHg|kg/m|U/|điểm)|điểm cắt|"
                 r"(HbA1c|FEV|T-score|BMI|SpO)[^.\n]{0,40}[<>≥≤]\s*-?\d|"
                 r"ngưỡng(?! (chấp nhận|đồng thuận))[^.\n]{0,30}\d"))),
    "6.2b": (("bien_so", "doi_tuong", "bang_bien"), "bat_buoc",
             "Định nghĩa ca bệnh (và bệnh kèm) theo người, nơi, thời gian.",
             (_y("định nghĩa ca", r"(được )?(xác định|định nghĩa|coi là|tính là|phân "
                                  r"loại)[^.\n]{0,40}(là|khi|bằng|theo|"
                                  r"nếu)\b|ca (nghi ngờ|có thể|xác định)|\bcó (ít nhất |từ )?\d+ (kết quả|lần đo|mã)"),
              _y("khung thời gian của định nghĩa", r"trong (vòng |khoảng )?\d+ (ngày|tuần|tháng|năm|giờ)|cách nhau|"
                                                   r"trong (cửa sổ|thời gian|năm)\b|tại thời điểm|hiện đang|"
                                                   + _EPIC_THANG_NAM))),
    "6.2c-i": (("bien_so", "bang_bien", "doi_tuong"), "bat_buoc", "Ước lượng tỷ lệ biến chứng hoặc tử vong: nêu định "
                                                               "nghĩa của biến chứng/tử vong được đếm.",
               (_y("định nghĩa biến chứng/tử vong", _cung_cau(r"biến chứng|tử vong", r"định nghĩa|xác định|tiêu chuẩn|"
                                                                               r"theo|\bICD", 200)),),
               _EPIC_BIEN_CHUNG, "mục tiêu là tỷ lệ biến chứng hoặc tử vong"),
    "6.2c-ii": (("bien_so", "bang_bien", "phan_tich"), "bat_buoc",
                "Nêu cách quy biến chứng/tử vong cho một nguyên nhân và khoảng thời gian được quy.",
                (_y("quy nguyên nhân và khoảng thời gian", _cung_cau(r"biến chứng|tử vong", r"nguyên nhân|quy "
                                                                                            r"cho|trong "
                                                                  r"(vòng )?\d+ (ngày|tháng|năm)|sau \d+", 200)),),
                _EPIC_BIEN_CHUNG, "mục tiêu là tỷ lệ biến chứng hoặc tử vong"),
    "6.3a": (("quy_trinh", "cong_cu", "chon_mau", "sai_so"), "bat_buoc",
             "Mô tả cách phát hiện ca và biện pháp để không bỏ sót ca.",
             (_y("cách phát hiện ca", r"(rà|trích|tra cứu|lọc|phát hiện|sàng lọc|khám|xét nghiệm|đo)[^.\n]{0,120}(hồ "
                                      r"sơ|"
                                      r"bệnh án|\bHIS\b|ca bệnh|người bệnh|đối tượng|kết quả|\bICD)"),
              _y("biện pháp bảo đảm đủ ca", r"bỏ sót|(mọi|tất cả|toàn bộ) (các )?(ca|hồ sơ|kết quả|lượt khám|người "
                                            r"bệnh|"
                                            r"bệnh nhân)|trích (lại|độc lập)|đối chiếu (chéo|với|giữa)|hai nguồn|"
                                            r"nhắc (lại|hẹn)|đến (lại|lần (hai|2))"))),
    "6.3b": (("doi_tuong", "chon_mau", "quy_trinh", "du_kien_kq", "sai_so"), "bat_buoc",
             "Nêu hoặc lên kế hoạch ghi lý do người đủ tiêu chuẩn không tham gia hay không được đánh giá.",
             (_y("lý do không tham gia/không được đánh giá",
                 _cung_cau(r"không (tham gia|đồng ý|(được )?đánh giá( được)?|trích được|mở được|tìm thấy|đủ dữ liệu)|"
                           r"từ chối|bị loại|(loại|ra) khỏi", r"lý do|đếm|ghi (nhận|lại|rõ)|báo cáo|sơ đồ", 160)),)),
    "7.1": (("bien_so", "bang_bien", "phan_tich", "du_kien_kq"), "bat_buoc",
            "Định nghĩa nhóm tuổi bằng khoảng tuổi cụ thể; các nhóm loại trừ nhau, không chồng lấn.",
            (_y("nhóm tuổi có ranh giới",
                r"(nhóm tuổi|tuổi (chia|theo|phân|được chia)[^.\n]{0,30}(nhóm|khoảng|lớp)|tuổi\s*\()[^.\n]{0,80}?"
                r"([<>≥≤]\s*\d{1,3}\b|\b\d{1,3}\s*[–-]\s*\d{1,3}\b|(từ|dưới|trên) \d{1,3}\b)"),
             _y("nhóm tuổi chồng lấn (ranh giới lặp ở hai nhóm)",
                r"tuổi[^.\n]{0,160}?\b\d{1,3}\s*[–-]\s*(\d{1,3})\b(?: tuổi)?\s*[,;/|]\s*(?:và )?\1\s*[–-]\s*\d{1,3}\b",
                cam=True))),
    "8.1": (("cong_cu", "quy_trinh", "bien_so", "sai_so", "bang_bien"), "bat_buoc",
            "Nêu cách theo dõi và giữ phương pháp chẩn đoán/đo trong ngưỡng chất lượng: hiệu chuẩn, nội kiểm, ngoại "
            "kiểm, "
            "công nhận phòng xét nghiệm; với thang đo là độ tin cậy của thang.",
            (_y("kiểm soát chất lượng phương pháp đo",
                r"nội kiểm|ngoại kiểm|hiệu chuẩn|\bIDMS\b|ISO\s*15189|kiểm soát chất lượng (xét nghiệm|phòng xét "
                r"nghiệm|"
                r"thiết bị|phép đo)|kiểm định (thiết bị|máy|cân|huyết áp kế)|công nhận (phòng )?xét nghiệm|"
                r"(Cronbach|độ tin cậy (nội tại|của thang))(?![^.\n]*(không thuộc phạm vi|không áp dụng))"),)),
    "10.1a-a": (("co_mau",), "bat_buoc", "Giám sát lai: nêu có tính hiệu ứng thiết kế vào cỡ mẫu không và tính thế "
                                         "nào.",
                (_y("hiệu ứng thiết kế", r"hiệu (ứng|quả) thiết kế|design effect|\bDEFF\b"),),
                _EPIC_GIAM_SAT_LAI, "giám sát lai"),
    "10.1a-b": (("co_mau", "chon_mau", "phan_tich"), "bat_buoc", "Giám sát lai: giải thích trọng số mẫu nếu có.",
                (_y("trọng số mẫu", r"trọng số"),), _EPIC_GIAM_SAT_LAI, "giám sát lai"),
    "11.1a": (("phan_tich", "bien_so"), "bat_buoc",
              "Giám sát trọng điểm: nêu hệ số hiệu chỉnh cho báo cáo thiếu, chẩn đoán thiếu.",
              (_y("hệ số hiệu chỉnh", _cung_cau(r"hiệu chỉnh", r"báo cáo thiếu|chẩn đoán thiếu|bỏ sót|độ (bao )?phủ|độ "
                                                               r"nhạy|tỷ lệ tham gia")),),
              _EPIC_GIAM_SAT_DIEM, "giám sát trọng điểm hoặc giám sát lai"),
    "11.1b": (("phan_tich", "bien_so"), "bat_buoc", "Giám sát trọng điểm: nêu cách xác định từng hệ số hiệu chỉnh.",
              (_y("cách xác định hệ số", _cung_cau(r"hệ số hiệu chỉnh", r"lấy từ|ước (tính|lượng)|tính (từ|bằng)|khảo "
                                                                      r"sát|\[\d")),),
              _EPIC_GIAM_SAT_DIEM, "giám sát trọng điểm hoặc giám sát lai"),
    "12.1": (("phan_tich",), "bat_buoc",
             "Nêu cách tính tỷ lệ và khoảng tin cậy (hoặc độ bất định khác), kèm phần mềm và phiên bản.",
             (_y("cách tính tỷ lệ kèm độ bất định", _cung_cau(r"t[ỷỉ] lệ|prevalence|incidence", _EPIC_BAT_DINH, 240)),
              _y("phần mềm kèm phiên bản", r"(\bR\b|SPSS|Stata|\bSAS\b|Python|Epi "
                                           r"?Info|MedCalc|jamovi|JASP)[^\n]{0,60}?"
                                           r"(\b\d+(\.\d+)+\b|phiên bản \d+|\b\d{2}\b)"))),
    "14.1a": (("du_kien_kq", "dia_diem", "han_che", "ban_luan", "sai_so"), "ke_hoach",
              "Lên kế hoạch nêu hoàn cảnh ảnh hưởng tới số ca, hệ thống ghi nhận hoặc quần thể trong thời gian "
              "nghiên cứu "
              "(mùa, dịch khác, đổi danh mục xét nghiệm hay phần mềm…), hoặc nói rõ là không có.",
              (_y("hoàn cảnh ảnh hưởng tới số ca hay việc ghi nhận",
                  _cung_cau(r"(theo|yếu tố) mùa|mùa (dịch|mưa|khô)|dịch (bệnh|khác|COVID|cúm|sốt)|thiên tai|"
                            r"gián đoạn|(thay )?đổi (danh mục|quy trình|phần mềm|mã|hướng dẫn)|ngày bắt đầu triển khai|"
                            r"danh mục xét nghiệm|hoàn cảnh",
                            r"kết quả|t[ỷỉ] lệ|diễn giải|ảnh hưởng|báo cáo|số ca", 240)),)),
    "14.1b": (("du_kien_kq", "dia_diem", "han_che", "phan_tich"), "ke_hoach",
              "Quần thể dân cư: lên kế hoạch nêu biến động dân số có thể làm lệch ước lượng.",
              (_y("biến động dân số", r"biến động dân số|di (cư|dân)|nhập cư|xuất cư|tạm trú"),),
              _EPIC_DAN_CU, "mẫu số là quần thể dân cư hoặc người-năm"),
    "15.1": (("du_kien_kq",), "ke_hoach",
             "Lên kế hoạch báo cáo số ca của toàn bộ quần thể nghiên cứu, rồi theo phân nhóm liên quan.",
             (_y("số ca của toàn mẫu", r"tần số|số (ca|người|lượng|trường hợp)|\bn\s*\(\s*%\s*\)|n/N|\bn/|…\s*/\s*…"),
              _y("theo phân nhóm", r"theo (từng )?(nhóm|tuổi|giới|nơi (ở|cư trú)|phòng khám|địa bàn|khu vực|trình độ)|"
                                   r"(phân tích|kết quả) phân nhóm|nhóm nhỏ|nhóm tuổi"))),
    "15.2": (("du_kien_kq", "phan_tich", "bang_bien", "cong_cu", "phieu"), "ke_hoach",
             "Báo cáo cả ô có số đếm bằng 0 và phân biệt với thiếu số liệu.",
             (_y("số 0 phân biệt với thiếu số liệu",
                 _cung_cau(r"số đếm (bằng )?(0|không)\b|số 0\b|giá trị 0\b|bằng 0\b|\b0 (ca|trường hợp|người)\b",
                           r"thiếu|khuyết|không (đo|ghi|làm|có dữ liệu)", 160)),)),
    "16.1": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch báo cáo tử số và mẫu số thô của mỗi tỷ lệ.",
             (_y("tử số và mẫu số", r"tử số|mẫu số|n/N|…\s*/\s*…|trên tổng số"),)),
    "16.2": (("du_kien_kq", "phan_tich"), "ke_hoach",
             "Lên kế hoạch báo cáo tỷ lệ chưa hiệu chỉnh (và hiệu chỉnh nếu có) kèm độ bất định.",
             (_y("tỷ lệ kèm độ bất định", _cung_cau(r"t[ỷỉ] lệ|%", _EPIC_BAT_DINH, 240)),)),
    "19.1": (("han_che", "sai_so", "ban_luan"), "ke_hoach",
             "Liệt kê sai lệch không khắc phục được và hệ quả lên ước lượng tỷ lệ.",
             (_y("sai lệch và hướng ảnh hưởng", _cung_cau(r"sai lệch|sai số|không (tham gia|đáp ứng)|từ chối",
                                                        r"cao hơn|thấp hơn|ước lượng (quá|thấp|cao|non)|đánh giá (quá|"
                                                        r"thấp|cao)|lệch (về|theo)|làm (tăng|giảm)|ảnh hưởng", 240)),)),
    "19.2": (("han_che", "sai_so", "ban_luan"), "ke_hoach", "Nêu hạn chế của cách phát hiện ca và của tiêu chuẩn chẩn "
                                                            "đoán.",
             (_y("hạn chế của phát hiện ca/chẩn đoán",
                 _cung_cau(r"chẩn đoán|phát hiện|tiêu chuẩn|xét nghiệm|\bICD|sàng lọc",
                           r"hạn chế|bỏ sót|không (đủ|xác nhận|phát hiện|xác định|phân biệt)|phân loại sai|sai phân "
                           r"loại|chưa (xác nhận|đủ)", 240)),)),
    "19.3": (("han_che", "sai_so", "ban_luan"), "ke_hoach", "Nêu vấn đề chất lượng của nguồn dữ liệu và phép đo.",
             (_y("chất lượng nguồn dữ liệu/phép đo",
                 _cung_cau(r"(nguồn |chất lượng )?(dữ liệu|số liệu|hồ sơ|ghi chép)|phép đo|đo lường|tự (báo cáo|khai)",
                           r"hạn chế|thiếu|không (đầy đủ|đồng nhất|ghi|có)|sai (lệch|sót|số)|phụ thuộc", 200)),)),
    "19.4": (("han_che", "sai_so", "ban_luan"), "ke_hoach", "Thừa nhận phần quần thể hoặc ca bệnh mà việc thu thập "
                                                            "không "
                                                            "bao phủ được.",
             (_y("phần không bao phủ được",
                 _cung_cau(r"ngoài (viện|bệnh viện|hệ thống)|" + _EPIC_NOI_KHAC + r"|không (đến|tới|đi) khám|chưa từng "
                           r"khám|độ (bao )?phủ|không bao (phủ|gồm)",
                           r"bỏ sót|không (ghi|có|thấy|phản ánh|được|xuất hiện)|thấp hơn|hạn chế|ước lượng|coi là|"
                           r"đánh giá thấp", 240)),)),
    "21.1": (("han_che", "ban_luan"), "ke_hoach",
             "Bàn khả năng suy rộng theo người, nơi và thời gian (nhất là nghiên cứu một năm hoặc ngắn hơn).",
             (_y("suy rộng theo người", _EPIC_SUY_RONG + r"[^\n]{0,300}(người|quần thể|nhóm)"),
              _y("suy rộng theo nơi", _EPIC_SUY_RONG + r"[^\n]{0,400}(bệnh viện|cơ sở|khoa|phòng khám|địa bàn|tuyến|"
                                                      r"vùng)"),
              _y("suy rộng theo thời gian", _EPIC_SUY_RONG + r"[^\n]{0,600}(năm|giai đoạn|thời gian|cửa sổ|mùa)"))),
    "21.2": (("ban_luan", "han_che", "du_kien_kq"), "ke_hoach",
             "Bàn hàm ý của kết quả cho chăm sóc người bệnh, y tế công cộng, chính sách hoặc nghiên cứu tiếp.",
             (_y("hàm ý của kết quả", _cung_cau(r"hàm ý|ý nghĩa|gợi ý|cơ sở (để|cho)|đề xuất|kiến nghị|khuyến nghị",
                                               r"thực hành|chăm sóc|điều trị|nghiên cứu (tiếp|sau|tới)|chính sách|quản "
                                               r"lý|cải (tiến|thiện)|y tế công cộng|quy trình")),)),
    "21.3": (("ban_luan", "han_che", "du_kien_kq"), "ke_hoach",
             "Có hàm ý chính sách/quản lý: đặt trong giới hạn của nghiên cứu, viết dễ hiểu cho người ra quyết định.",
             (_y("hàm ý đặt trong giới hạn", _cung_cau(r"hạn chế|giới hạn|phạm vi|thận trọng|chỉ (áp "
                                                       r"dụng|dùng|là)|một (cơ "
                                                      r"sở|trung tâm|bệnh viện)",
                                                      r"khuyến nghị|kiến nghị|đề xuất|hàm ý|quản lý|chính sách|quyết "
                                                      r"định", 240)),),
             _EPIC_CHINH_SACH, "có hàm ý hoặc kiến nghị cho quản lý, chính sách"),
    "23.1": (("phan_tich", "bang_bien", "danh_muc_ma", "co_mau"), "bat_buoc",
             "Kèm phụ lục chi tiết phương pháp cần cho việc diễn giải (công thức tính tỷ lệ, danh mục mã, quy tắc).",
             (_y("chi tiết phương pháp kèm theo", r"công thức|phụ lục [A-Z\d]|danh mục mã|\bICD-?1[01]\b|từ điển dữ "
                                                  r"liệu"),)),
    "23.2a": (("pho_bien", "quan_ly_dl"), "bat_buoc",
              "Khi có thể: nêu cách tiếp cận bộ dữ liệu đã khử định danh đủ để tính lại tỷ lệ, hoặc nêu rõ không "
              "chia sẻ.",
              (_y("tiếp cận dữ liệu",
                  _cung_cau(r"dữ liệu|số liệu", r"chia sẻ|theo yêu cầu|kho (dữ liệu|lưu trữ) (mở|công khai)|"
                                                r"cung cấp (cho|khi)|công bố", 160)),)),
    "23.2b": (("quan_ly_dl", "bang_bien", "bien_so", "cong_cu", "phieu"), "bat_buoc",
              "Khi có thể: giữ giá trị đo gốc để phân loại lại theo tiêu chuẩn mới hơn.",
              (_y("giữ giá trị đo gốc", r"(giá trị|trị số|kết quả|số đo) (gốc|thô|dạng số|liên tục|cụ thể|bằng số)|"
                                       r"ghi (nguyên|đúng) (giá trị|trị số|kết quả|số)|"
                                       r"(eGFR|HbA1c|UACR|creatinin|huyết áp|BMI|đường huyết|điểm)[^\n]{0,80}"
                                       r"((giá trị|trị số)(?! nội dung)|định lượng|liên tục|số thập phân)"),)),
    "23.3": (("pho_bien", "quan_ly_dl"), "bat_buoc", "Có giải trình tự gen: nêu nơi gửi dữ liệu trình tự ở dạng mở.",
             (_y("kho dữ liệu trình tự", r"GenBank|\bSRA\b|\bENA\b|GISAID|kho (dữ liệu )?(mở|công khai)"),),
             r"giải trình tự (gen|toàn|hệ gen)|(whole[\s-]?)?genome sequenc", "có giải trình tự gen"),
    "23.4": (("pho_bien", "dao_duc", "quan_ly_dl"), "bat_buoc",
             "Nêu nơi đăng ký đề cương; không đăng ký thì kèm đề cương làm phụ lục.",
             (_y("đăng ký hoặc kèm đề cương", DANG_KY + r"|đề cương[^.\n]{0,120}(phụ lục|đính kèm|đăng tải|công "
                                                        r"bố)"),)),
}


# ─────────────── SAGER 2016 (báo cáo giới tính và giới — đề tài phân tích hoặc so sánh theo giới tính) ───────────────
# 26/12/2026: Heidari 2016 (PMID 29451543, PMC5793986, CC BY 4.0), đọc toàn văn cả hai bảng; đính chính 2024 (PMID
# 39707570) chỉ bổ sung báo cáo phản biện, không đổi mục nào. Bài gốc không đánh số ⇒ mã B1.x/B2.x do hệ đặt theo thứ tự
# (`CBT.SAGER_2016_VI_TRI`). Bảng 2 (Phụ lục 2) viết cho người soạn đề cương ⇒ chấm ở đề cương; Bảng 1 viết cho bài báo
# ⇒ chấm ở bản thảo (`tieu_chi_ban_thao._GHI_DE`), riêng ba ý của phần Kết quả thì đề cương phải lên kế hoạch.
# Chuẩn cộng thêm và chỉ bật khi đề tài tự nêu phân tích theo giới tính (`DGT.phan_tich_theo_gioi`): không mục nào đòi
# mở thêm phân tích, vì bài gốc không khuyến khích phân tích hậu nghiệm theo giới khi thiết kế không đủ để kết luận.
# 27/12/2026: chữ «giới», «nam», «nữ» được đọc theo VAI (`doc_gioi_tinh`). Yếu tố hỏi về phân tích khai
# `che="vai_khac"` (bỏ chữ của biến hiệu chỉnh, ghép cặp, đặc điểm nền), yếu tố đòi đề tài CÓ làm khai `che="phu_dinh"`
# (bỏ thêm chữ trong lời nói không làm); yếu tố khác chỉ bỏ tên riêng.
CO_THAI = r"(?:có|mang) thai|cho con bú|thai phụ|sản phụ|tránh thai|pregnan|breast-?feeding|lactat"
_SG_MOT = rf"(?:(?:những|các|người bệnh|bệnh nhân|người|hồ sơ của|là) )*(?:{_NAM}|{_NU})"
#: không có giới thứ hai trong cùng danh sách: «chỉ báo cáo cho nam và nữ» không phải một giới
_SG_KHONG_HAI = rf"(?!{_SG_CAU}{{0,60}}?(?:{_NAM}|{_NU}))"
#: lời nói đối tượng chỉ gồm một giới: «chỉ tuyển phụ nữ», «tiêu chuẩn chọn: nữ», «không tuyển nam giới vì…»
MOT_GIOI = (
    r"(?<![\w-])(?<!không )chỉ (?:(?:tuyển|chọn|nhận|gồm|bao gồm|đưa vào|mời|lấy|nghiên cứu (?:trên|ở))"
    rf"(?!{_SG_CAU}{{0,80}}(?:nam{_SG_CAU}{{1,40}}nữ|nữ{_SG_CAU}{{1,40}}nam)){_SG_CAU}{{0,60}}?(?:{_NAM}|{_NU}|{CO_THAI})|"
    rf"{_SG_MOT}{_SG_KHONG_HAI})|"
    rf"(?:đối tượng|quần thể)(?: nghiên cứu| đích)* (?:là|gồm|bao gồm) {_SG_MOT}{_SG_KHONG_HAI}|"
    rf"tiêu chuẩn (?:lựa )?(?:chọn|nhận|đưa vào)[^.;|\n:]{{0,20}}:\W*{_SG_MOT}{_SG_KHONG_HAI}|"
    rf"không (?:tuyển|nhận|chọn|mời|đưa vào) {_SG_MOT}"
    rf"(?! (?:(?:đang|đã) )?(?:{CO_THAI}|trong thai kỳ|sau sinh|và|hay|hoặc))")
#: gạch đầu dòng «- Nữ từ 50 tuổi» ngay dưới «Tiêu chuẩn chọn»
_SG_MOT_GIOI_GACH = (rf"tiêu chuẩn (?:lựa )?(?:chọn|nhận)[^\n]*\n+(?:[ \t]*[-*+•][^\n]*\n+){{0,8}}?[ \t]*[-*+•]\s+"
                     rf"(?:giới(?: tính)?:? )?{_SG_MOT}(?![^\n]{{0,80}}(?:{_NAM}|{_NU}|{CO_THAI}))")
_SG_TUYEN_CA_HAI = r"(?:tuyển|chọn|nhận|gồm|mời) (?:cả )?(?:nam (?:và|lẫn) nữ|hai giới)"
_SG_KHAC = (r"khác (?:biệt|nhau)|không khác|(?:cao|thấp|nhiều|ít|tốt|kém|sớm|muộn|lớn|nhỏ) hơn|gấp|tương đương|"
            r"như nhau|tương tự|không (?:thấy|có|tìm thấy|ghi nhận) (?:sự |bằng chứng )?(?:về )?(?:sự )?khác")
#: số của nam và số của nữ trong cùng câu: «ở nữ là 54%, ở nam là 46%»
_SG_SO_HAI = "|".join(rf"{a}[^.;|\n]{{0,40}}?\d{_SG_CAU}{{0,60}}?{b}[^.;|\n]{{0,40}}?\d"
                      for a, b in ((_NAM, _NU), (_NU, _NAM)))
_SG_DAN = r"\[\d+|\([^()\n]{2,60}?,? (?:19|20)\d\d[a-z]?\)|PMID|(?<![\w-])doi(?![\w-])"
#: nghĩa đang dùng của «giới tính» (sinh học) hoặc «giới» (xã hội, văn hoá, bản dạng); nghĩa đứng SAU chữ giới, nên «các
#: yếu tố xã hội gồm nghề nghiệp, học vấn, giới» không phải định nghĩa
_SG_MAT = r"(?:nghĩa|mặt|khía cạnh|phương diện|góc độ|vai trò) (?:văn ho[áa]|văn hóa|xã hội)"
_SG_DINH_NGHIA = (
    rf"(?:{GIOI_TINH}){_SG_CAU}{{0,60}}?(?:sinh học|(?:ghi (?:nhận )?)?(?:khi|lúc) sinh|nhiễm sắc thể|{_SG_MAT}|"
    rf"bản dạng|biological|assigned at birth|identity)|(?:(?:nghĩa|khía cạnh) sinh học|{_SG_MAT}){_SG_CAU}{{0,60}}?"
    rf"(?:{GIOI_TINH})|(?:bản dạng|vai trò|chuẩn mực) giới")
#: «không thu thập giới theo nghĩa xã hội» là lời khai có thật: chữ phủ định nằm trong lần khớp nên vẫn là bằng chứng
_SG_KHONG_XET = r"(?:không|chưa) (?:được )?(?:xét|thu thập|đo|đánh giá|phân tích|khảo sát|hỏi|gồm|bao gồm)"
_SG_CACH_XAC_DINH = (r"tự (?:khai|báo cáo|nhận)|người (?:bệnh|tham gia) (?:khai|trả lời)|hồ sơ|bệnh án|căn cước|"
                     r"giấy tờ|hành chính|thẻ bảo hiểm|chứng minh (?:nhân dân|thư)|hộ chiếu|"
                     r"khám (?:lâm sàng|thực thể|trực tiếp)|xét nghiệm|nhiễm sắc thể|di truyền|"
                     r"phỏng vấn|self-?report|medical records?|genetic")
_SG_GHI = r"(?:xác định|ghi|lấy|trích|khai|hỏi|thu thập)"
#: chữ giới tính là thứ được xác định, không phải biến để phân tích theo
_SG_XAC_DINH = (rf"(?<!theo )(?:{GIOI_TINH})(?:\s*\([^()\n]*\))?{_SG_CAU}{{0,60}}?(?:{_SG_GHI}|theo|từ|qua|determined|"
                rf"recorded)|{_SG_GHI} (?:nhận )?(?:về )?(?:{GIOI_TINH})")
_SG_DINH_TRUOC = (r"định trước|tiền định|trước khi (?:xem|mở|khoá|khóa|phân tích|thu)|thăm dò|hậu nghiệm|bổ sung|"
                  r"phân tích phụ|(?:kế hoạch|dự kiến|ấn định|nêu|đề ra) (?:từ )?trước|"
                  r"từ khi (?:viết|lập|soạn) (?:đề cương|kế hoạch)|pre-?specified|exploratory|post[- ]hoc")
_SG_DU_MAU = (r"đủ (?:lực|mẫu|cỡ mẫu|số|người)|không (?:được )?tính (?:riêng )?(?:cho|để|theo)|tính (?:riêng )?(?:cho|"
              r"theo) (?:từng|mỗi)|thăm dò|độ (?:rộng|chính xác)|định mức|phân tầng khi (?:chọn|lấy) mẫu|"
              r"không cho phép|lực (?:mẫu|thống kê)|cần \d+|phát hiện (?:chênh|khác)")
_SG_VIEC = (r"so sánh|phân nhóm|nhóm nhỏ|dưới nhóm|riêng|(?:từng|mỗi) giới|chênh|khác|kết luận|tương tác|phân tích|"
            r"theo giới")
_SG_SO_SANH = (r"tương tác|khoảng tin cậy|\bKTC\b|so sánh (?:hai |các )?(?:ước lượng|tỷ lệ|hiệu ứng|hệ số|kết quả)|"
               r"hiệu số|chênh lệch|ước lượng (?:riêng|cho|ở|của|theo)|interaction")
#: «Nhóm nhỏ tiền định: Giới (nam/nữ)» rồi dòng kế nêu phép so sánh các phân nhóm: cùng một khối của kế hoạch phân tích
_SG_PHAN_NHOM_SO_SANH = (rf"(?:nhóm nhỏ|phân nhóm)[^\n]{{0,120}}?(?:{GIOI_TINH})[^\n]*\n(?:[^\n]+\n){{0,2}}?[^\n]*?"
                         r"(?:tương tác|so sánh ước lượng)[^\n]*?(?:phân nhóm|nhóm nhỏ)")
#: cam kết báo cáo không phụ thuộc kết quả; «dù cỡ mẫu nhỏ» không phải cam kết ấy
_SG_DU = (r"(?<![\w-])(?:dù|bất kể|bất luận|kể cả|ngay cả|không phụ thuộc)(?![\w-])[^.;|\n]{0,60}?"
          r"(?:khác|ý nghĩa|giá trị p|kết quả|chiều|hướng)|có hay không (?:có |thấy )?(?:khác|ý nghĩa)")
_SG_DAO_DUC_RIENG = (r"riêng tư|kín đáo|tránh thai|ngừa thai|nguy cơ|rủi ro|công bằng|phân biệt|tổn thương|bảo vệ|"
                     r"nhân viên nữ|cùng giới|an toàn")
_SG_DAO_DUC = _SG_DAO_DUC_RIENG + r"|đồng ý|chấp thuận|đồng thuận|đạo đức|(?<![\w-])loại(?: trừ)?(?![\w-])|từ chối"
_SG_RUT_LUI = (r"rút (?:lui|khỏi|đồng ý|chấp thuận)|bỏ (?:cuộc|trị|điều trị|nghiên cứu|theo dõi|dở)|"
               r"mất (?:theo dõi|dấu|liên lạc)|ngừng (?:can thiệp|tham gia|theo dõi|thuốc)|"
               r"không (?:hoàn thành|tái khám|quay lại)|withdr|drop-?outs?|lost to follow")
#: «nghiên cứu này» là chính đề tài; «các nghiên cứu này» là những bài vừa dẫn
_SG_NC_TRUOC = (r"nghiên cứu (?:trước|đã công bố|đã có|vừa dẫn|nêu trên|trong nước|khác)|công bố trước|y văn|"
                r"(?:các|hai|ba|bốn|nhiều|những|một số|phần lớn|hầu hết|đa số|ít|\d+|(?:chưa|không) có) "
                r"(?:nghiên cứu|thử nghiệm|công bố|tổng quan|bài)")
_SG_NC_KHAC = r"nghiên cứu (?:trước|khác|đã công bố)"
#: chưa có nghiên cứu nào thì phải nói đã tìm ở đâu; «chưa tìm thấy» trơn không trả lời câu hỏi của mục
_SG_CHUA_CO = cau_co(r"(?:chưa|không) (?:tìm )?(?:thấy|có) (?:nghiên cứu|công bố|số liệu|bài)", HAI_GIOI,
                     r"PubMed|Embase|Cochrane|Scopus|cơ sở dữ liệu|tra cứu|tìm (?:ngày|đến|tới)|tính đến")


def _sager_mot_gioi(md: str) -> bool:
    """SAGER B1.4 («If only one sex is included»): đề tài tự nói ở phần thiết kế là đối tượng chỉ gồm một giới tính, và
    không câu nào nói tuyển cả nam và nữ. «Nghiên cứu trước chỉ tuyển nam giới» là nói về nghiên cứu khác."""
    van = DGT.che_ten_rieng(van_thiet_ke_de_tai(md))
    mot = cau_co(MOT_GIOI, tru=_SG_NC_KHAC)
    return co_dieu_kien(f"{mot}|{_SG_MOT_GIOI_GACH}", van) and not co_dieu_kien(_SG_TUYEN_CA_HAI, van)


def _sager_co_thai(md: str) -> bool:
    """Phần đề tài tự nêu thiết kế có xét người mang thai, cho con bú."""
    return co_dieu_kien(CO_THAI, van_thiet_ke_de_tai(md))


def _sager_thu_nghiem(md: str) -> bool:
    """SAGER B1.7c («In clinical trials») khi thiết kế đã khai không đủ để biết (`sager_theo_thiet_ke`): đề tài tự nêu
    can thiệp của chính nó. Không dò chữ «ngẫu nhiên»: thử nghiệm ngẫu nhiên đã nhận ra bằng mã thiết kế, còn ở thiết kế
    khác chữ đó là của nghiên cứu được dẫn hoặc của thử nghiệm giả định."""
    return co_dieu_kien(r"nghiên cứu can thiệp|can thiệp nghiên cứu|(?:nhóm|nhánh) can thiệp|"
                        r"thử nghiệm (?:can thiệp|một nhánh|không ngẫu nhiên|không có nhóm chứng)",
                        van_thiet_ke_de_tai(md))


def _sager_can_xet_dao_duc(md: str) -> bool:
    """SAGER B2.12 áp khi đề tài có can thiệp trên người hoặc có xét người mang thai, cho con bú; nghiên cứu quan sát
    trên hồ sơ không có vấn đề đạo đức riêng theo giới tính để nêu."""
    return _sager_co_thai(md) or _sager_thu_nghiem(md)


DIEU_KIEN_HAM["phan_tich_theo_gioi"] = DGT.phan_tich_theo_gioi
DIEU_KIEN_HAM["sager_mot_gioi"] = _sager_mot_gioi
DIEU_KIEN_HAM["sager_can_xet_dao_duc"] = _sager_can_xet_dao_duc
DIEU_KIEN_HAM["sager_thu_nghiem"] = _sager_thu_nghiem
DIEU_KIEN_HAM["sager_co_thai"] = _sager_co_thai
DIEU_KIEN_HAM["khong_bao_gio"] = lambda _md: False


def sager_theo_thiet_ke(muc: List[MucKiem], ma: str, bien_the: Optional[str]) -> List[MucKiem]:
    """Hai mục SAGER chỉ dành cho thử nghiệm (B1.7c) hoặc cho đề tài có can thiệp hay có xét người mang thai (B2.12): mã
    thiết kế và biến thể đã khai quyết định, theo cùng định nghĩa thử nghiệm với G2, G8 (`la_thu_nghiem_icmje`). Biến
    thể còn chờ chủ nhiệm khai, hoặc mã ngoài tám thiết kế của chuỗi ⇒ giữ điều kiện đọc chữ.

    Chỉ đọc chữ thì sai (26/12/2026): bài thuần tập mô phỏng thử nghiệm đích bị đòi số người rút lui theo giới tính vì
    tả «phân bổ ngẫu nhiên» của thử nghiệm giả định."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415 — nạp trễ, tránh vòng nạp
    import skill_standards as S  # noqa: PLC0415

    thu_nghiem = BT.la_thu_nghiem_icmje(ma, None, bien_the)[0]
    if thu_nghiem is None or not (thu_nghiem or ma in S.MA_THIET_KE_CHUOI):
        return muc
    khi = ({"B1.7c": None, "B2.12": None} if thu_nghiem else {"B1.7c": "§khong_bao_gio", "B2.12": "§sager_co_thai"})
    return [replace(m, ap_dung_khi=khi[m.ma]) if m.ma in khi else m for m in muc]


_SG_LY_DO_MOT_GIOI = "đối tượng chỉ gồm một giới tính"
_SG_LY_DO_THU_NGHIEM = "thử nghiệm lâm sàng có phân bổ can thiệp"
_SAGER: Dict[str, tuple] = {
    "B1.1": ((), "bao_cao", "Bài báo dùng «giới tính» (sinh học) và «giới» (xã hội) đúng nghĩa; đề cương đo ở "
                            "B2.2.", ()),
    "B1.2": ((), "bao_cao", "Bài báo cho thấy thiết kế bộc lộ được khác biệt theo giới tính; đề cương đo ở B2.7, B2.8, "
                            "B2.11.", ()),
    "B1.3": ((), "bao_cao", "Bài báo xét thêm giới theo nghĩa xã hội khi đề tài có thu thập; đề cương đo ở B2.2.", ()),
    "B1.4": (("dau", "bia", "tom_tat"), "bat_buoc",
             "Đối tượng chỉ gồm một giới tính: tên đề tài và tóm tắt đều nêu rõ giới tính đó.",
             (_y("tên đề tài nêu giới tính", rf"^#{{1,3}}\s[^\n]*?(?:{_NAM}|{_NU}|{CO_THAI})", de_muc=True,
                 phan=("dau",)),
              _y("tóm tắt nêu giới tính", rf"{_NAM}|{_NU}|{CO_THAI}", phan=("tom_tat",))),
             "§sager_mot_gioi", _SG_LY_DO_MOT_GIOI),
    "B1.5": ((), "bao_cao", "Phần mở đầu của bài báo nêu có dự kiến khác biệt theo giới tính hay không; đề cương đo ở "
                            "B2.4, B2.5.", ()),
    "B1.6": ((), "bao_cao", "Phần phương pháp của bài báo nêu cách tính tới giới tính, tính đại diện của nam và nữ, "
                            "lý do loại; đề cương đo ở B2.7, B2.9, B2.11.", ()),
    "B1.7a": (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch trình bày kết quả tách theo giới tính.",
              # số người rút lui theo giới tính là việc của B1.7c; đặc điểm nền ở Bảng 1 không phải kết quả
              (_y("kết quả tách theo giới tính", che="phu_dinh", mau=cau_co(
                  r"trình bày|báo cáo|\bbảng\b|công bố", HAI_GIOI,
                  r"(?:riêng|tách|theo|từng|cho|của) (?:từng |hai |mỗi |cả )?(?:giới|nam|nữ|nhóm)|"
                  r"cột[^.;|\n]{0,20}(?:nam|nữ)", tru=_SG_RUT_LUI + r"|đặc điểm|bảng 1(?!\d)")),)),
    "B1.7b": (("du_kien_kq", "phan_tich"), "ke_hoach",
              "Cam kết báo cáo phân tích theo giới tính dù có hay không thấy khác biệt.",
              (_y("báo cáo dù có hay không thấy khác biệt", che="phu_dinh", mau=cau_co(
                  HAI_GIOI, r"báo cáo|trình bày|công bố", _SG_DU,
                  tru=_SG_NC_KHAC + r"|không (?:được )?(?:báo cáo|trình bày|công bố)")),)),
    "B1.7c": (("du_kien_kq", "phan_tich", "quy_trinh", "giam_sat"), "ke_hoach",
              "Thử nghiệm: lên kế hoạch báo cáo số người rút lui, bỏ cuộc theo giới tính.",
              (_y("rút lui, bỏ cuộc theo giới tính", che="vai_khac", mau=cau_co(
                  HAI_GIOI, _SG_RUT_LUI, r"báo cáo|trình bày|ghi|đếm|thống kê|nêu|tỷ lệ|"
                                         r"số (?:người|lượng|ca|bệnh nhân)",
                  tru=r"không (?:ghi|báo cáo|trình bày|thống kê|đếm)")),),
              "§sager_thu_nghiem", _SG_LY_DO_THU_NGHIEM),
    "B1.8a": ((), "bao_cao", "Bàn luận nêu ý nghĩa của giới tính đối với kết quả.", ()),
    "B1.8b": ((), "bao_cao", "Không phân tích theo giới tính: bài báo nêu lý do.", ()),
    "B1.8c": ((), "bao_cao", "Không phân tích theo giới tính: bài báo bàn hệ quả đối với việc diễn giải.", ()),
    "B2.1": (("bien_so", "bang_bien", "phieu"), "bat_buoc", "Bộ biến số có biến giới tính hoặc giới.",
             (_y("biến giới tính trong bộ biến số", GIOI_TINH),)),
    "B2.2": (("bien_so", "bang_bien", "thiet_ke", "dat_van_de", "tong_quan"), "bat_buoc",
             "Định nghĩa khái niệm giới tính hoặc giới đang dùng và nêu rõ khía cạnh được xét (sinh học, xã hội).",
             (_y("định nghĩa kèm khía cạnh được xét",
                 cau_co(_SG_DINH_NGHIA, tru=r"không (?:được )?(?:định nghĩa|nêu rõ|phân biệt)")
                 + rf"(?:{_SG_CAU}{{0,80}}?{_SG_KHONG_XET}{_SG_CAU}{{0,120}})?"),)),
    "B2.3": (("han_che", "ban_luan", "sai_so"), "bat_buoc",
             "Đề tài không dùng khái niệm giới tính hay giới: nêu đó có phải hạn chế đáng kể không.",
             (_y("hạn chế do không xét giới tính", cau_co(r"giới tính|nam và nữ", r"hạn chế")),),
             "!" + GIOI_TINH, "đề tài không dùng khái niệm giới tính hay giới"),
    # phần nhận theo đề mục MỞ bằng «Mục tiêu», «Câu hỏi», «Giả thuyết»: hàng «Giới | Nam» của «5.2. Kết quả theo mục
    # tiêu 1» từng làm mục này đạt nên bộ viết bỏ câu của mình (27/12/2026)
    "B2.4": (("muc_tieu_nc",), "bat_buoc",
             "Mục tiêu, câu hỏi hoặc giả thuyết có nói tới so sánh theo giới tính, kể cả khi đó chỉ là phân tích phụ.",
             (_y("giới tính trong mục tiêu, câu hỏi hoặc giả thuyết", DGT.MAU_PHAN_TICH, che="phu_dinh"),)),
    "B2.5": (("tong_quan", "dat_van_de"), "bat_buoc",
             "Tổng quan dẫn nghiên cứu trước cho thấy có hoặc không có khác biệt giữa nam và nữ, hoặc nêu đã tìm ở "
             "đâu mà chưa thấy.",
             (_y("nghiên cứu trước về khác biệt giữa nam và nữ, có trích dẫn", che="vai_khac", mau="|".join((
                 cau_co(HAI_GIOI, _SG_KHAC + r"|liên quan|yếu tố (?:nguy cơ|dự báo|tiên lượng|bảo vệ)", _SG_DAN),
                 cau_co(_SG_SO_HAI, _SG_DAN), _SG_CHUA_CO))),)),
    "B2.6": (("tong_quan", "dat_van_de"), "bat_buoc",
             "Tổng quan nêu các nghiên cứu trước đã xét tới giới tính ở mức nào.",
             (_y("mức độ nghiên cứu trước đã xét tới giới tính",
                 cau_co(_SG_NC_TRUOC, r"(?:báo cáo|phân tích|trình bày|hiệu chỉnh|xét|tách|phân tầng|so sánh|ước lượng)"
                                      rf"{_SG_CAU}{{0,60}}?(?:theo|riêng|tới|đến|cho|với) (?:từng |hai |mỗi |yếu tố )?"
                                      r"(?:giới|nam)")),)),
    "B2.7": (("co_mau", "chon_mau"), "bat_buoc", "Nêu cỡ mẫu có đủ để so sánh theo giới tính hay không.",
             (_y("cỡ mẫu đối với so sánh theo giới tính", cau_co(HAI_GIOI, _SG_DU_MAU, _SG_VIEC), che="vai_khac"),)),
    "B2.8": (("bien_so", "bang_bien", "phieu", "cong_cu"), "bat_buoc",
             "Số liệu tách được theo giới tính: giới tính được ghi cho từng người tham gia.",
             (_y("giới tính ghi cho từng người",
                 cau_co(GIOI_TINH, r"(?:từng|mỗi|mọi) (?:người|đối tượng|bệnh nhân|hồ sơ|ca|cặp|đơn vị)|"
                                   r"(?:phiếu|hồ sơ|bệnh án)[^.;|\n]{0,30}? của (?:người|đối tượng|bệnh nhân)")
                 + rf"|(?:{GIOI_TINH})[^\n]{{0,160}}?(?:\b[012]\s*[=.]\s*(?:nam|nữ)|(?:nam|nữ)\s*=\s*[012]\b)"),)),
    "B2.9": (("doi_tuong", "chon_mau"), "bat_buoc",
             "Tiêu chuẩn chọn và loại được biện minh về giới tính: tuyển cả nam và nữ, hoặc nêu lý do chỉ tuyển một "
             "giới hay loại phụ nữ có thai.",
             (_y("tuyển cả hai giới, hoặc lý do chỉ tuyển một giới",
                 cau_co(r"tuyển|chọn|nhận|gồm|loại|mời|phân biệt|giới hạn|hạn chế",
                        rf"nam (?:và|lẫn) nữ|(?:hai|mọi) giới|không {_SG_CAU}{{0,40}}?theo giới|"
                        rf"không (?:phân biệt|giới hạn|hạn chế|loại)[^.;|\n]{{0,20}}?(?:{GIOI_TINH}|nam(?:,| hay)? nữ)",
                        tru=_SG_NC_KHAC + r"|không (?:tuyển|chọn|nhận|gồm) (?:cả |đủ )?(?:nam|hai)")
                 + "|" + cau_co(MOT_GIOI, r"(?<![\w-])(?:vì|do|lý do|nhằm)(?![\w-])", tru=_SG_NC_KHAC)),
              _y("lý do loại phụ nữ có thai hoặc cho con bú",
                 cau_co(CO_THAI, r"(?<![\w-])(?:vì|do|để|nhằm|tránh|lý do|chống chỉ định|nguy cơ)(?![\w-])"),
                 khi="§sager_loai_co_thai"))),
    "B2.10": (("cong_cu", "bien_so", "bang_bien", "quy_trinh", "thiet_ke"), "bat_buoc",
              "Nêu giới tính được xác định bằng cách nào (tự khai, hồ sơ, khám, xét nghiệm gen).",
              (_y("cách xác định giới tính", cau_co(
                  _SG_XAC_DINH, _SG_CACH_XAC_DINH,
                  tru=rf"không (?:được )?{_SG_GHI} (?:nhận )?(?:{GIOI_TINH})|(?:{GIOI_TINH}) không được {_SG_GHI}")),)),
    "B2.11": (("phan_tich",), "bat_buoc",
              "Nêu cách ước lượng hoặc so sánh theo giới tính (ước lượng từng nhóm kèm khoảng tin cậy, phép thử tương "
              "tác) và nói rõ là định trước hay thăm dò.",
              (_y("cách ước lượng hoặc so sánh theo giới tính",
                  cau_co(HAI_GIOI, _SG_SO_SANH) + "|" + _SG_PHAN_NHOM_SO_SANH, che="phu_dinh"),
               _y("định trước hay thăm dò", cau_co(HAI_GIOI, _SG_DINH_TRUOC), che="phu_dinh"))),
    "B2.12": (("dao_duc", "giam_sat"), "bat_buoc",
              "Nêu vấn đề đạo đức riêng theo giới tính (phụ nữ có thai, cho con bú, tránh thai, riêng tư khi khám).",
              # «mọi người, cả nam và nữ, ký phiếu đồng ý» không phải vấn đề riêng theo giới tính
              (_y("vấn đề đạo đức gắn với giới tính",
                  cau_co(CO_THAI, _SG_DAO_DUC) + "|" + cau_co(f"{HAI_GIOI}|{_NU}", _SG_DAO_DUC_RIENG)),),
              "§sager_can_xet_dao_duc", "đề tài có can thiệp trên người hoặc có xét người mang thai, cho con bú"),
}
_SAGER = {ma: (*tc[:3], tuple(replace(y, che=y.che or "ten_rieng") for y in tc[3]), *tc[4:])
          for ma, tc in _SAGER.items()}
#: Phần của từng mục mà máy KHÔNG xét được: máy chỉ thấy có câu, người đọc phải xét câu đó đúng không. In kèm kết quả đo
#: ở dòng lệnh K17/K18 (`K.phan_nguoi_doc`); không mục nào ở đây được coi là đã xét chỉ vì máy báo «đạt».
SAGER_NGUOI_DOC: Dict[str, str] = {
    "B1.1": "mọi câu của bài có dùng đúng nghĩa «giới tính» và «giới» như đã định nghĩa không",
    "B1.5": "khác biệt dự kiến có đúng với bằng chứng đã dẫn không",
    "B1.6": "nam và nữ trong mẫu có đại diện cho quần thể đích không",
    "B1.8a": "lời bàn về giới tính có vượt quá những gì số liệu cho phép không",
    "B2.5": "nghiên cứu được dẫn có thật sự so sánh nam với nữ và đúng chiều đã viết không",
    "B2.7": "lập luận về cỡ mẫu cho so sánh theo giới tính có đúng không",
    "B2.9": "lý do loại một giới tính hoặc loại phụ nữ có thai có chính đáng không",
    "B2.10": "cách xác định giới tính có hợp với câu hỏi nghiên cứu không",
    "B2.11": "phép so sánh có đúng loại số liệu và không kết luận từ hai giá trị p riêng của nam và nữ không",
    "B2.12": "đã nêu đủ các vấn đề đạo đức riêng theo giới tính của đề tài này chưa",
}
NGUOI_DOC_THEO_CHUAN: Dict[str, Dict[str, str]] = {"SAGER 2016": SAGER_NGUOI_DOC}


def _sager_loai_co_thai(md: str) -> bool:
    """Tiêu chuẩn loại (hoặc câu loại trừ) của đề tài có phụ nữ có thai, cho con bú."""
    return co_dieu_kien(rf"(?:loại(?: trừ)?|không (?:tuyển|nhận|chọn)){_SG_CAU}{{0,80}}?(?:{CO_THAI})|"
                        rf"^[ \t]*[-*+][ \t]+{_SG_CAU}{{0,60}}?(?:(?:có|mang) thai|cho con bú)",
                        van_thiet_ke_de_tai(md))


DIEU_KIEN_HAM["sager_loai_co_thai"] = _sager_loai_co_thai


def _nguon_spirit() -> Dict[str, Tuple[str, Optional[str]]]:
    return {ma: (ma, van) for ma, van, _vt in PCI.SPIRIT_2025_ITEMS}


def _nguon_prisma_p() -> Dict[str, Tuple[str, Optional[str]]]:
    return {ma: (ma, van) for ma, van, _vt in PCI.PRISMA_P_2015_ITEMS}


def _nguon_4(bo) -> Dict[str, Tuple[str, Optional[str]]]:
    return {x[0]: (x[2], x[-1]) for x in bo}


def _chi_chu_de(d: Dict[str, str]) -> Dict[str, Tuple[str, Optional[str]]]:
    return {ma: (cd, None) for ma, cd in d.items()}


BANG: Dict[str, tuple] = {
    "SPIRIT 2025": (_SPIRIT, _nguon_spirit),
    "PRISMA-P 2015": (_PRISMA_P, _nguon_prisma_p),
    "STARD 2015": (_STARD, lambda: _nguon_4(CBC.STARD_2015_ITEMS)),
    "TRIPOD+AI 2024": (_TRIPOD_AI, lambda: _nguon_4(CBC.TRIPOD_AI_2024_ITEMS)),
    "COREQ 2007": (_COREQ, lambda: _chi_chu_de(_COREQ_CHU_DE)),
    "SRQR 2014": (_SRQR, lambda: _chi_chu_de(_SRQR_CHU_DE)),
    "GRAMMS 2008": (_GRAMMS, lambda: _chi_chu_de(_GRAMMS_CHU_DE)),
    "SQUIRE 2.0": (_SQUIRE, lambda: _nguon_4(CBC.SQUIRE_2_0_ITEMS)),
    # 16/12/2026 — biến thể implementation (phạm vi mọi loại nghiên cứu)
    "StaRI 2017": (_STARI, lambda: _chi_chu_de(_STARI_CHU_DE)),
    # 16/12/2026 — biến thể target_trial_emulation (loại 5/23)
    "TARGET 2025": (_TARGET, lambda: _chi_chu_de(_TARGET_CHU_DE)),
    # 17/12/2026 — biến thể pharmacoepi_rwd (loại 6/23): phần mở rộng của RECORD, CỘNG chứ không thay
    "RECORD-PE 2018": (_RECORD_PE, lambda: _chi_chu_de(_RECORD_PE_CHU_DE)),
    # 16/12/2026 — biến thể consensus_delphi (phạm vi mọi loại nghiên cứu, loại 4/23)
    "ACCORD 2024": (_ACCORD, lambda: _chi_chu_de(_ACCORD_CHU_DE)),
    "CHEERS 2022": (_CHEERS, lambda: _nguon_4(CBC.CHEERS_2022_ITEMS)),
    "TREND 2004": (_TREND, lambda: _chi_chu_de(_TREND_CHU_DE)),
    "CARE 2013": (_CARE, lambda: {x[0]: (x[1], x[2]) for x in CBC.CARE_2013_ITEMS}),
    "COSMIN 2021": (_COSMIN, lambda: _chi_chu_de(_COSMIN_CHU_DE)),
    "CONSORT Cluster 2012": (_CONSORT_CUM, lambda: _chi_chu_de(_CONSORT_CUM_CHU_DE)),
    "CONSORT NI 2012": (_CONSORT_NI, lambda: _chi_chu_de(_CONSORT_NI_CHU_DE)),
    "SANRA 2019": (_SANRA, lambda: _chi_chu_de(_SANRA_CHU_DE)),
    # 02/12/2026 — chuẩn báo cáo của biến thể thiết kế (`bien_the_thiet_ke.BIEN_THE`)
    "CONSORT-SW 2018": (_CONSORT_SW, lambda: _nguon_4(CBT.CONSORT_SW_2018_ITEMS)),
    "PRIOR 2022": (_PRIOR, lambda: _nguon_4(CBT.PRIOR_2022_ITEMS)),
    "CONSORT factorial 2023": (_CONSORT_GIAI_THUA, lambda: _chi_chu_de(_CONSORT_GIAI_THUA_CHU_DE)),
    "CONSORT crossover 2019": (_CONSORT_CROSSOVER, lambda: _nguon_4(CBT.CONSORT_CROSSOVER_2019_ITEMS)),
    "STROBE-MR 2021": (_STROBE_MR, lambda: _chi_chu_de(_STROBE_MR_CHU_DE)),
    # 11/12/2026 — TQ-10 «A»: bảng mục gốc đọc bằng Chrome của bác sĩ (chỉ mã + chủ đề, không nguyên văn)
    "CENT 2015": (_CENT, lambda: _chi_chu_de(_CENT_CHU_DE)),
    "CONSORT Pilot 2016": (_CONSORT_PILOT, lambda: _chi_chu_de(_CONSORT_PILOT_CHU_DE)),
    "SPENT 2019": (_SPENT, lambda: _chi_chu_de(_SPENT_CHU_DE)),
    "PRISMA-ScR 2018": (_PRISMA_SCR, lambda: _chi_chu_de(_PRISMA_SCR_CHU_DE)),
    "PRISMA-NMA 2015": (_PRISMA_NMA, lambda: _chi_chu_de(_PRISMA_NMA_CHU_DE)),
    # 06/12/2026 — biến thể method_agreement (M5 trọn vòng)
    "GRRAS 2011": (_GRRAS, lambda: _chi_chu_de(_GRRAS_CHU_DE)),
    # 17/12/2026 — biến thể genetic_association (loại 12/23): phần mở rộng của STROBE, CỘNG chứ không thay
    "STREGA 2009": ({ma: _STREGA[ma] for ma in sorted(_STREGA, key=lambda m: (int(re.match(r"\d+", m)[0]), m))},
                    lambda: _chi_chu_de(_STREGA_CHU_DE)),
    # 22/12/2026 — phần mở rộng của STROBE cho nghiên cứu ước lượng tỷ lệ hiện mắc/mới mắc, CỘNG chứ không thay; mức
    # chặn theo đợt chuẩn (`kiem_chuan_de_cuong_theo_muc.CHUAN_THEO_DOT`)
    "STROBE-EPIC 2026": (_STROBE_EPIC, lambda: _chi_chu_de(_STROBE_EPIC_CHU_DE)),
    # 26/12/2026 — đề tài phân tích theo giới tính: CỘNG chứ không thay; mức chặn theo đợt chuẩn như STROBE-EPIC
    "SAGER 2016": (_SAGER, lambda: _nguon_4(CBT.SAGER_2016_ITEMS)),
}


def danh_sach_muc_them(chuan: str) -> Optional[List[MucKiem]]:
    """Mục kiểm của một chuẩn trong tệp này; None nếu chuẩn không có ở đây."""
    if chuan not in BANG:
        return None
    bang, nguon = BANG[chuan]
    van = nguon()
    cho_dot = cho_dot_chuan(chuan)  # 22/12/2026: chuẩn thuộc đợt còn dự thảo ⇒ mục thiếu chỉ cảnh báo
    chan = (chuan not in CHUAN_CHUA_DOI_CHIEU_GOC and chuan not in CHUAN_DA_DOI_CHIEU_CHUA_CHAN) and not cho_dot
    ly_do_khong_chan = cho_dot or CHUAN_DA_DOI_CHIEU_CHUA_CHAN.get(chuan, "")
    ra = []
    for ma, tc in bang.items():
        phan, muc_do, tieu_chi, yeu_to = tc[:4]
        khi, ly_do = (tc[4], tc[5]) if len(tc) > 4 else (None, "")
        cung = bool(tc[6]) if len(tc) > 6 else False
        chu_de, nguyen_van = van.get(ma, (ma, None))
        ra.append(MucKiem(chuan, ma, chu_de, nguyen_van, tieu_chi, tuple(phan), tuple(yeu_to), muc_do, khi, ly_do, cung,
                          chan, ly_do_khong_chan=ly_do_khong_chan))
    return ra
