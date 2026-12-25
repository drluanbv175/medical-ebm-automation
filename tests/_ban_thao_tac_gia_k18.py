"""Đồ gá: tác giả viết bản thảo ĐỦ MỤC chuẩn báo cáo của thiết kế (K18 chế độ nộp) cho chuỗi đầu–cuối G7 → G10.

VÌ SAO (08/12/2026, bác sĩ: «G7: chặn bản thảo thiếu mục chuẩn báo cáo (K18 chế độ nộp)» — «nâng fixture e2e/giả lập
cho hợp lệ, KHÔNG nới assertion»): G7-AUTO-04 nay chấm K18 chế độ nộp. Bản thảo «hoàn thiện» cũ của chuỗi test
(`tests/test_g7_hoan_thien_20261004.py::_dien_ban_thao`) chỉ lấp mọi ô [CẦN…] bằng một câu chung và gỡ các dòng khuôn —
đo ngày 08/12 nó thiếu 13–28 mục CONSORT 2025/STROBE 2007/STARD 2015/TRIPOD+AI 2024/PRISMA 2020/COREQ–SRQR (tiêu đề
không nêu thiết kế, tóm tắt không có kết quả, không nêu vai trò nhà tài trợ, không bàn hạn chế…). Một bản thảo như
vậy KHÔNG phải bản nộp được; cổng chặn nó là đúng. Đồ gá này làm việc tác giả thật làm: viết nội dung cho TỪNG mục chuẩn
báo cáo vào đúng chương IMRAD, rồi đo lại bằng chính K18 (`kiem_ban_thao_tap_chi.py --nop`).

Nội dung theo chủ đề tổng hợp của chuỗi test (can thiệp X, điểm số Y, bệnh Z; 6 người được phân tích); số kết cục chính
lấy ĐÚNG bảng `_KQ_CHINH` mà bản diễn giải G6.5 của chuỗi ghi; số đăng ký thử nghiệm là `DANG_KY_THU_RCT` mà G2/G8 của
chuỗi đã ký/khai. Dữ liệu tổng hợp — không phải số liệu bệnh nhân thật. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import re
from typing import Dict, Mapping, Optional

from tests.g5_test_helpers import DANG_KY_THU_RCT

_NCT = DANG_KY_THU_RCT["registration_id"]
_NGAY_DK = "/".join(reversed(DANG_KY_THU_RCT["registration_date"].split("-")))
_TRANG_DK = f"https://clinicaltrials.gov/study/{_NCT}"  # CONSORT 2025 mục 2: nơi đăng ký kèm đường dẫn
_PROSPERO = "CRD420260000001"

# ── Phần dùng chung mọi thiết kế ─────────────────────────────────────────────────────────────────────────────────────
_GIOI_THIEU_CHUNG = (
    "Các tổng quan hệ thống gần đây [1,2] và hướng dẫn hiện hành [3] ghi nhận bệnh Z phổ biến ở người bệnh ngoại trú, "
    "nhưng bằng chứng tại cơ sở ngoại trú trong nước còn hạn chế; khoảng trống này là lý do thực hiện nghiên cứu.")
_TAI_TRO = ("**Kinh phí và vai trò nhà tài trợ:** Nghiên cứu không nhận tài trợ bên ngoài (kinh phí tự túc của nhóm "
            "tác giả); không có đơn vị tài trợ nào tham gia thiết kế, thu thập, phân tích hay công bố.")
_DLCN = ("**Bảo vệ dữ liệu cá nhân:** Dữ liệu được khử định danh trước khi phân tích; mỗi người tham gia mang một mã "
         "số nghiên cứu thay họ tên, tệp liên kết mã được bảo mật riêng theo Luật 91/2025/QH15 và Nghị định "
         "356/2025/NĐ-CP.")
_CHIA_SE = ("**Chia sẻ dữ liệu và mã:** Dữ liệu cá nhân đã khử định danh kèm từ điển dữ liệu và mã phân tích thống kê "
            "được cung cấp theo yêu cầu hợp lý gửi tác giả liên lạc.")
_DE_CUONG = ("**Đề cương và kế hoạch phân tích:** Đề cương và kế hoạch phân tích thống kê (SAP) đã khoá được cung cấp "
             "trong tài liệu bổ sung.")
_PPI = "**Sự tham gia của người bệnh:** Không có sự tham gia của người bệnh hoặc công chúng vào thiết kế nghiên cứu."
_KHAI_BAO_CHUNG = (_TAI_TRO, _DLCN, _CHIA_SE, _DE_CUONG, _PPI)

# STROBE 2007 — dùng chung cho thuần tập / bệnh–chứng / cắt ngang (mục 13b, 16a, 18–21).
_STROBE_KET_QUA = (
    "Người được sàng lọc mà bị loại chủ yếu vì không đủ tiêu chí nhận; người từ chối tham gia do không sắp xếp được "
    "lịch hẹn. Số người và lý do ở từng giai đoạn trình bày trong sơ đồ luồng.\n\n"
    # 25/12/2026 (K18 đòi đúng câu): mục 14b phải nêu SỐ thiếu của từng biến, không chỉ nhắc cách xử lý ở Phương pháp
    "Không có người nào thiếu dữ liệu ở tuổi, điểm Y nền hay kết cục chính.")
_STROBE_HAN_CHE = (
    "Hạn chế: nghiên cứu có thể có sai lệch chọn do tuyển tại một phòng khám và nhiễu chưa đo lường; các sai lệch này "
    "có thể làm ước lượng cao hơn thực tế, còn sai lệch phân loại không phân biệt kéo ước lượng về phía giá trị không.")
_STROBE_SUY_RONG = ("Khả năng suy rộng (giá trị ngoại) giới hạn ở người bệnh ngoại trú có đặc điểm tương tự quần thể "
                    "nghiên cứu.")


# Mục 9 (23/12/2026): bộ sinh G7 không còn viết thay đoạn này bằng câu khuôn, chỉ gợi ý trong ô chờ; tác giả viết.
_STROBE_SAI_LECH = (
    "Các nguồn sai lệch tiềm ẩn và biện pháp kiểm soát: sai lệch chọn được hạn chế bằng cách mời liên tiếp mọi người "
    "đủ tiêu chuẩn; sai lệch thông tin được hạn chế bằng bộ câu hỏi chuẩn hoá và người đo không biết nhóm của người "
    "tham gia; nhiễu được kiểm soát bằng mô hình đa biến định trước.")


def _strobe(ten_tk: str, do: str, uoc: str, so_ket_cuc: str, rieng_pp: str, them_bl: str = "") -> Dict[str, str]:
    return {
        "tieu_de": f"Can thiệp X và điểm số Y sau 12 tuần ở người bệnh Z điều trị ngoại trú: nghiên cứu {ten_tk}",
        "ket_qua_tt": f"6 người tham gia được phân tích; {do} {uoc}.",
        "dang_ky": "Nghiên cứu quan sát, không đăng ký trên cơ quan đăng ký thử nghiệm.",
        "gioi_thieu": _GIOI_THIEU_CHUNG,
        "phuong_phap": f"{rieng_pp}\n\n{_STROBE_SAI_LECH}",
        "ket_qua": "\n\n".join((
            _STROBE_KET_QUA, so_ket_cuc,
            f"Bảng 2 trình bày ước lượng thô (chưa hiệu chỉnh) và ước lượng hiệu chỉnh kèm KTC 95%: {do} {uoc}; mô "
            "hình đa biến hiệu chỉnh theo tuổi và điểm Y nền.")),
        "ban_luan": "\n\n".join(x for x in (
            f"Trong nghiên cứu này, kết quả chính là {do} {uoc} cho kết cục chính.",
            "Kết quả này phù hợp với các nghiên cứu quan sát trước đây [2,3].", them_bl,
            _STROBE_HAN_CHE, _STROBE_SUY_RONG) if x),
    }


_NOI_DUNG: Dict[str, Dict[str, str]] = {
    "cohort": _strobe(
        "thuần tập tiến cứu", "RR hiệu chỉnh", "0,72 (KTC 95% 0,58–0,89)",
        "Thời gian theo dõi trung vị là 12 tuần (khoảng tứ phân vị 12–12), tổng cộng 72 người–tuần. Số biến cố kết cục "
        "chính theo từng nhóm phơi nhiễm trình bày ở Bảng 2.",
        "Đây là nghiên cứu thuần tập tiến cứu. Người mất theo dõi được xử lý bằng gán đa trị theo SAP; thời gian theo "
        "dõi của họ được kiểm duyệt (censor) ở lần liên lạc cuối."),
    "case_control": _strobe(
        "bệnh–chứng", "OR hiệu chỉnh", "2,10 (KTC 95% 1,30–3,40)",
        "Phơi nhiễm gặp ở 2/3 ca (66,7%) và 1/3 chứng (33,3%).",
        "Đây là nghiên cứu bệnh–chứng với ca bệnh mới mắc, hồi cứu phơi nhiễm trước khi mắc bệnh. Tiêu chuẩn chọn: "
        "người từ 18 tuổi điều trị ngoại trú. Ca bệnh được xác định "
        "theo định nghĩa ca (chẩn đoán bệnh Z xác nhận tại phòng khám); nhóm chứng được chọn từ người đến khám cùng cơ "
        "sở không mắc bệnh Z, ghép theo tuổi và giới — lý do chọn chứng từ cùng cơ sở là để bảo đảm nhóm chứng đại "
        "diện cho quần thể sinh ra ca bệnh. Phơi nhiễm được thu thập bằng cùng một bộ câu hỏi cho cả hai nhóm."),
    "cross_sectional": _strobe(
        "cắt ngang", "PR hiệu chỉnh", "1,45 (KTC 95% 1,12–1,88)",
        "Tỷ lệ kết cục trong 6 người được phân tích trình bày ở Bảng 2.",
        "Đây là nghiên cứu cắt ngang tiến cứu: phơi nhiễm và kết cục được thu thập tại cùng một thời điểm.",
        "Do phơi nhiễm và kết cục được đo cùng một thời điểm, thiết kế cắt ngang không cho phép suy luận nhân quả; "
        "mối liên quan chỉ là liên quan thống kê."),
    "rct": {
        "tieu_de": "Can thiệp X so với chăm sóc chuẩn trên điểm số Y sau 12 tuần ở người bệnh Z: thử nghiệm ngẫu "
                   "nhiên có đối chứng",
        "ket_qua_tt": "6 người tham gia được phân bổ ngẫu nhiên và phân tích; MD -2,40 (KTC 95% -3,90 đến -0,90).",
        "dang_ky": f"ClinicalTrials.gov {_NCT}, {_TRANG_DK}, đăng ký ngày {_NGAY_DK}.",
        "gioi_thieu": _GIOI_THIEU_CHUNG,
        "phuong_phap": "\n\n".join((
            "Thiết kế: thử nghiệm ngẫu nhiên song song hai nhánh, tỷ lệ phân bổ 1:1, khung so sánh vượt trội.",
            "Kết cục chính là thay đổi điểm số Y, đánh giá tại tuần 12; đề cương không định trước kết cục phụ.",
            "Trình tự phân bổ ngẫu nhiên do một thống kê viên không tham gia tuyển người bệnh tạo bằng phần mềm máy "
            "tính, "
            "theo khối.",
            "Người đánh giá kết cục được làm mù với nhánh phân bổ; tách riêng vai trò người phân bổ và người đánh giá.",
            "Phân tích chính theo nguyên tắc ý định điều trị (ITT): mọi người được phân bổ ngẫu nhiên được phân tích "
            "trong nhóm đã phân bổ.",
            f"Thử nghiệm được đăng ký trên ClinicalTrials.gov ({_NCT}, {_TRANG_DK}), đăng ký ngày {_NGAY_DK}, trước "
            "khi tuyển người tham gia đầu tiên.")),
        "ket_qua": "\n\n".join((
            "Có 6 người tham gia được phân bổ ngẫu nhiên vào hai nhóm (3 người mỗi nhóm); tất cả nhận can thiệp đúng "
            "nhánh được phân bổ và 6 người được phân tích kết cục chính.",
            "Không có người nào mất theo dõi hoặc rút khỏi nghiên cứu ở cả hai nhóm.",
            "Can thiệp được thực hiện đúng đề cương; tuân thủ can thiệp được ghi nhận ở mọi lần tái khám. Cả hai nhóm "
            "tiếp tục nhận chăm sóc thường quy của phòng khám.",
            "Đặc điểm nền của hai nhóm trình bày ở Bảng 1.",
            "*Bảng 1. Đặc điểm nền của người tham gia theo nhóm phân bổ*\n\n"
            "| Đặc điểm | Can thiệp X (n = 3) | Chăm sóc chuẩn (n = 3) |\n|---|---|---|\n"
            "| Nữ, n (%) | 1 (33,3) | 2 (66,7) |\n| Điểm Y nền từ 10 trở lên, n (%) | 2 (66,7) | 2 (66,7) |",
            "Kết cục chính phân tích trên 6 người (n = 3 mỗi nhóm): MD -2,40 (KTC 95% -3,90 đến -0,90).",
            "Biến cố bất lợi: không ghi nhận biến cố bất lợi nào ở cả hai nhóm (0/3 người mỗi nhóm).",
            "Các phân tích độ nhạy đều được định trước trong SAP; không có phân tích hậu kiểm.")),
        "ban_luan": "\n\n".join((
            "Trong thử nghiệm này, kết quả chính là MD -2,40 (KTC 95% -3,90 đến -0,90) cho kết cục chính.",
            "Lợi ích trên điểm số Y cần được cân nhắc cùng dữ liệu an toàn (không ghi nhận biến cố bất lợi); kết quả "
            "tương tự các thử nghiệm trước [2,3].",
            "Hạn chế gồm nguy cơ sai lệch thông tin còn lại, cỡ mẫu nhỏ nên ước lượng thiếu chính xác, phân tích "
            "phân nhóm chưa hiệu chỉnh đa so sánh nên chỉ có giá trị thăm dò, khả năng suy "
            "rộng giới hạn vì nghiên cứu đơn trung tâm.")),
    },
    "diagnostic": {
        "tieu_de": "Độ chính xác chẩn đoán của xét nghiệm X so với tiêu chuẩn tham chiếu ở người nghi bệnh Z: nghiên "
                   "cứu cắt ngang tiến cứu",
        "ket_qua_tt": "6 người tham gia được phân tích; AUC 0,82 (KTC 95% 0,74–0,90).",
        # G2 của chuỗi khai đăng ký NOT_REQUIRED cho thiết kế chẩn đoán ⇒ bản thảo nói ĐÚNG là không đăng ký (STARD 28
        # đòi nêu tình trạng đăng ký); gắn số NCT mà G2 không ghi nhận là số tự gán — guardrail R2 chặn đúng.
        "dang_ky": "Không đăng ký trên ClinicalTrials.gov hay ICTRP; không có số đăng ký.",
        "gioi_thieu": "\n\n".join((
            _GIOI_THIEU_CHUNG,
            "Xét nghiệm X được đề xuất với vai trò xét nghiệm phân loại trước tiêu chuẩn tham chiếu [1,2].",
            "Mục tiêu là ước lượng độ nhạy, độ đặc hiệu và AUC của xét nghiệm X; giả thuyết là AUC không thấp hơn "
            "0,75.")),
        "phuong_phap": "\n\n".join((
            "Thu thập dữ liệu tiến cứu theo kế hoạch lập trước. Người tham gia là người đến khám có triệu chứng nghi "
            "ngờ bệnh Z, được chỉ định làm tiêu chuẩn tham chiếu.",
            "Tại lần khám tuyển, xét nghiệm đánh giá (xét nghiệm X) được thực hiện trên máy phân tích tự động theo "
            "hướng dẫn của nhà sản xuất.",
            "Tiêu chuẩn tham chiếu được thực hiện bằng kỹ thuật chuẩn tại cùng cơ sở.",
            "Người đọc xét nghiệm đánh giá không biết kết quả tiêu chuẩn tham chiếu.",
            "Người đánh giá tiêu chuẩn tham chiếu không biết kết quả xét nghiệm đánh giá và thông tin lâm sàng.",
            "Hai xét nghiệm được thực hiện cách nhau không quá 7 ngày, không có can thiệp điều trị trong khoảng thời "
            "gian này.",
            "Nghiên cứu độ chính xác chẩn đoán này không thuộc diện bắt buộc đăng ký thử nghiệm và không đăng ký "
            "trên ClinicalTrials.gov hay ICTRP, nên không có số đăng ký; đề cương được Hội đồng Đạo đức duyệt trước "
            "khi tuyển người tham gia.")),
        "ket_qua": "\n\n".join((
            "Sơ đồ luồng người tham gia trình bày số người ở từng bước.",
            "Mức độ bệnh ở người có bệnh Z: mức nhẹ 2 người, mức nặng 1 người.",
            "Bảng chéo 2×2 kết quả xét nghiệm đánh giá theo tiêu chuẩn tham chiếu (dương tính thật, dương tính giả, "
            "âm tính giả, âm tính thật) trình bày ở Bảng 2.",
            "AUC 0,82 (KTC 95% 0,74–0,90).")),
        "ban_luan": "\n\n".join((
            "Trong nghiên cứu này, AUC của xét nghiệm X là 0,82 (KTC 95% 0,74–0,90), phù hợp với các nghiên cứu "
            "trước [2,3].",
            "Hạn chế gồm sai lệch phổ bệnh do tuyển tại một cơ sở; khả năng suy rộng sang quần thể có phổ bệnh khác "
            "còn hạn chế.")),
    },
    "prediction": {
        "tieu_de": "Xây dựng và kiểm định nội mô hình dự báo nguy cơ biến cố trong 12 tuần ở người bệnh Z điều trị "
                   "ngoại trú",
        "muc_tieu_tt": "Nghiên cứu nhằm xây dựng và kiểm định nội mô hình dự báo nguy cơ biến cố.",
        "ket_qua_tt": ("Mô hình hồi quy logistic với kiểm định nội bằng bootstrap được xây dựng trên dữ liệu thuần tập "
                       "gồm 6 người, trong đó 2 người có biến cố (33,3%); mô hình cuối gồm các yếu tố dự báo tuổi và "
                       "điểm Y nền; chỉ số C 0,78 (KTC 95% 0,70–0,86)."),
        "dang_ky": "Đề cương lưu tại kho lưu trữ của đơn vị; mô hình dự báo không thuộc diện đăng ký thử nghiệm.",
        "gioi_thieu": "\n\n".join((
            _GIOI_THIEU_CHUNG,
            "Các mô hình hiện có và thang điểm tiên lượng [1,2] chưa được kiểm định ở quần thể ngoại trú trong nước.",
            "Mục tiêu: xây dựng và kiểm định nội mô hình dự báo.")),
        "phuong_phap": "\n\n".join((
            "Nghiên cứu xây dựng mô hình dự báo. Nguồn dữ liệu là hồ sơ thuần tập tiến cứu tại phòng khám; toàn bộ "
            "dữ liệu là tập phát triển, hiệu năng được kiểm định nội bằng bootstrap.",
            "Kết cục được dự báo là biến cố lâm sàng, khoảng dự báo 12 tuần kể từ lúc vào nghiên cứu, được xác định "
            "bằng hồ sơ tái khám đối chiếu với bệnh án.",
            "Người đánh giá kết cục không biết giá trị các yếu tố dự báo.",
            "Yếu tố dự báo ứng viên được chọn định trước dựa trên y văn và mô hình đã có. Mọi yếu tố dự báo được đo "
            "bằng quy trình chuẩn và ghi nhận tại thời điểm tuyển.",
            "Tuổi và điểm Y nền giữ dạng liên tục trong mô hình; quan hệ phi tuyến được kiểm bằng spline bậc ba giới "
            "hạn.",
            "Mô hình hồi quy logistic với các biến định trước (không chọn biến theo dữ liệu), hệ số co rút theo "
            "bootstrap; kiểm định nội bằng bootstrap 500 lần.",
            "Tính công bằng của mô hình được đánh giá bằng hiệu năng theo nhóm giới và tuổi.")),
        "ket_qua": "\n\n".join((
            "Sơ đồ luồng người tham gia trình bày số người có và không có kết cục.",
            "Tập phát triển có 2 người có biến cố trong 6 người (33,3%); số biến cố trình bày ở Bảng 2.",
            "Chỉ số C 0,78 (KTC 95% 0,70–0,86); theo nhóm giới, chỉ số C là 0,77 ở nữ và 0,79 ở nam.")),
        "ban_luan": "\n\n".join((
            "Trong nghiên cứu này, chỉ số C của mô hình là 0,78 (KTC 95% 0,70–0,86), tương tự các mô hình đã công "
            "bố [2,3].",
            "Về tính công bằng, cỡ mẫu của từng nhóm giới và nhóm tuổi quá nhỏ để kết luận hiệu năng có khác nhau hay "
            "không.",
            "Người dùng chỉ cần nhập hai biến sẵn có tại phòng khám, không cần kỹ năng lập trình.",
            "Hạn chế gồm cỡ mẫu nhỏ nên ước lượng hiệu năng thiếu chính xác và nguy cơ quá khớp; khả năng suy rộng "
            "còn hạn chế. Nghiên cứu tiếp theo cần kiểm định ngoại trên quần thể khác.")),
        "khai_bao_them": "**Chia sẻ mã:** Mã phân tích được chia sẻ theo yêu cầu.",
    },
    "sr_ma": {
        "tieu_de": "Can thiệp X so với chăm sóc chuẩn ở người bệnh Z: tổng quan hệ thống và phân tích gộp",
        "phuong_phap_tt": ("Tìm PubMed, Embase và Cochrane CENTRAL đến ngày 30/06/2026; nguy cơ sai lệch đánh giá bằng "
                           "RoB 2; gộp bằng mô hình hiệu ứng ngẫu nhiên."),
        "ket_qua_tt": ("6 thử nghiệm với tổng cộng 1.200 người tham gia được đưa vào; RR gộp 0,80 (KTC 95% "
                       "0,68–0,94). Hạn chế: số thử nghiệm ít."),
        "tai_tro_tt": "Không nhận tài trợ.",
        "dang_ky": f"PROSPERO {_PROSPERO}.",
        "gioi_thieu": "\n\n".join((
            _GIOI_THIEU_CHUNG + " Tổng quan này cập nhật bằng chứng đến năm 2026.",
            "Mục tiêu: đánh giá hiệu quả của can thiệp X so với chăm sóc chuẩn trên điểm số Y ở người từ 18 tuổi mắc "
            "bệnh Z.")),
        "phuong_phap": "\n\n".join((
            "Tiêu chí nhận: thử nghiệm ngẫu nhiên ở người từ 18 tuổi có bệnh Z; tiêu chí loại: nghiên cứu không có "
            "nhóm chứng. Không giới hạn ngôn ngữ hay năm công bố, gồm cả nghiên cứu chưa công bố; các thử nghiệm được "
            "nhóm theo can thiệp cho tổng hợp.",
            "Chiến lược tìm đầy đủ cho từng cơ sở dữ liệu trình bày ở phụ lục S1; không dùng bộ lọc ngôn ngữ hay giới "
            "hạn năm.",
            "Hai người sàng lọc độc lập tiêu đề, tóm tắt rồi toàn văn; bất đồng được giải quyết bằng thảo luận.",
            "Hai người trích dữ liệu độc lập bằng biểu mẫu chuẩn; liên hệ tác giả để xin dữ liệu thiếu.",
            "Kết cục chính là thay đổi điểm số Y, định nghĩa theo thang điểm đã thẩm định; khi một thử nghiệm báo cáo "
            "nhiều thời điểm, ưu tiên thời điểm gần nhất với 12 tuần.",
            "Hai người đánh giá độc lập nguy cơ sai lệch của từng thử nghiệm bằng công cụ RoB 2.",
            "Thước đo hiệu ứng là RR cho kết cục nhị phân và MD cho kết cục liên tục.")),
        "ket_qua": "\n\n".join((
            "Tìm kiếm xác định 1.250 bản ghi; sau sàng lọc, 6 thử nghiệm được đưa vào (sơ đồ PRISMA).",
            "Hai thử nghiệm có vẻ đạt tiêu chí bị loại vì không có nhóm chứng phù hợp [4,5].",
            "Bảng 1 trình bày đặc điểm các thử nghiệm được đưa vào [1,2,3].",
            "Nguy cơ sai lệch theo RoB 2 của từng thử nghiệm trình bày ở biểu đồ nguy cơ sai lệch: 4 thử nghiệm nguy "
            "cơ thấp, 2 thử nghiệm có lo ngại.",
            "Biểu đồ rừng (forest plot) trình bày ước lượng của từng thử nghiệm kèm KTC 95%; số biến cố/số "
            "người mỗi nhánh ở Bảng 2 (ví dụ 12/100 so với 15/100).",
            "Tổng hợp chính gồm 6 thử nghiệm (k = 6) với 1.200 người tham gia, có đặc điểm tương tự về cỡ mẫu và thời "
            "gian theo dõi; phần lớn có nguy cơ sai lệch thấp theo RoB 2.",
            "RR gộp 0,80 (KTC 95% 0,68–0,94), I² = 12%.",
            "Phân tích phân nhóm theo liều không cho thấy khác biệt giữa các phân nhóm.",
            "Bảng 3 trình bày phân tích độ nhạy bỏ từng nghiên cứu: kết quả không đổi chiều.",
            "Biểu đồ phễu cân đối và kiểm định Egger p = 0,42, không gợi ý sai lệch công bố.",
            "Mức chắc chắn của bằng chứng theo GRADE cho kết cục chính là trung bình.")),
        "ban_luan": "\n\n".join((
            "Trong tổng quan này, RR gộp 0,80 (KTC 95% 0,68–0,94) phù hợp với các tổng quan trước [1,2].",
            "Hạn chế của bằng chứng: số thử nghiệm ít và một phần có nguy cơ sai lệch.",
            "Hạn chế của quy trình tổng quan: tìm kiếm chỉ ở ba cơ sở dữ liệu và chỉ dùng dữ liệu cấp nghiên cứu.")),
        "khai_bao_them": "\n\n".join((
            f"**Đăng ký và đề cương:** Đề cương tổng quan được đăng ký trên PROSPERO ({_PROSPERO}) và được cung cấp "
            "trong tài liệu bổ sung.",
            "**Tài liệu của tổng quan:** Biểu mẫu trích dữ liệu, dữ liệu đã trích và mã phân tích được cung cấp theo "
            "yêu cầu.")),
    },
    "qualitative": {
        "tieu_de": "Trải nghiệm của người bệnh Z với can thiệp X: nghiên cứu định tính",
        "ket_qua_tt": "Ba chủ đề chính được xác định từ phỏng vấn sâu người tham gia.",
        "dang_ky": "Nghiên cứu định tính, không thuộc diện đăng ký thử nghiệm.",
        "gioi_thieu": _GIOI_THIEU_CHUNG + " Hiểu trải nghiệm của người bệnh là quan trọng để điều chỉnh can thiệp.",
        "phuong_phap": "\n\n".join((
            "Phỏng vấn do một nghiên cứu viên (ThS. điều dưỡng) trực tiếp thực hiện. Người phỏng vấn là điều dưỡng "
            "của phòng khám, giới nữ, đã được tập huấn và có kinh nghiệm phỏng vấn sâu; người phỏng vấn không có quan "
            "hệ điều trị trước đó với người tham gia.",
            "Người tham gia được giải thích mục đích nghiên cứu và được giới thiệu người phỏng vấn trước khi bắt đầu. "
            "Người tham gia được mời trực tiếp tại phòng khám.",
            "Chọn mẫu có chủ đích, đa dạng về tuổi và giới; dừng tuyển khi đạt bão hoà dữ liệu.",
            "Phỏng vấn diễn ra trong phòng riêng, không có người khác có mặt. Bộ hướng dẫn phỏng vấn gồm câu hỏi gợi "
            "mở, đã thử trước trên hai người bệnh. Mỗi người tham gia có một cuộc phỏng vấn, không phỏng vấn lại; "
            "thời lượng mỗi cuộc 30–45 phút.",
            # COREQ 26: câu phương pháp máy sinh thôi in «mở mã» cho mọi đề tài (24/12/2026) ⇒ tác giả khai cách hình
            # thành chủ đề
            "Hai người mã hoá độc lập; bộ mã (codebook) được xây dựng và thống nhất qua thảo luận; chủ đề được rút ra "
            "từ dữ liệu (quy nạp). Kết quả được kiểm tra lại với người tham gia (member check).")),
        "ket_qua": "\n\n".join((
            "Hai người từ chối tham gia với lý do bận công việc.",
            "Chủ đề 1 — gánh nặng tái khám: «Tôi phải nghỉ làm mỗi lần tái khám» (NTG-03).")),
        "ban_luan": "\n\n".join((
            "So sánh với y văn [2,3], các chủ đề tương tự nghiên cứu trước; phát hiện có thể chuyển giao cho phòng "
            "khám ngoại trú tương tự.",
            "Hạn chế gồm mẫu chủ đích nhỏ tại một cơ sở.")),
    },
}


def _thay_noi_dung_muc(text: str, tieu_de_muc: str, noi_dung: str) -> str:
    """Thay câu lấp chỗ đầu tiên của mục `## <tieu_de_muc>` bằng nội dung tác giả viết (vd tên bài)."""
    i = text.find(f"## {tieu_de_muc}")
    assert i >= 0, f"đồ gá: bản thảo thiếu mục «{tieu_de_muc}»"
    j = text.find("\n## ", i + 3)
    doan = text[i: j if j > 0 else len(text)]
    moi = doan.replace("nội dung tác giả đã soạn", noi_dung, 1)
    assert moi != doan, f"đồ gá: mục «{tieu_de_muc}» không còn chỗ cho tác giả viết"
    return text[:i] + moi + text[i + len(doan):]


def _chen_dau_chuong(text: str, tieu_de: str, doan: str) -> str:
    """Chèn đoạn tác giả viết ngay sau dòng đề mục chương `## <tieu_de>`."""
    m = re.search(rf"^## {re.escape(tieu_de)}[^\n]*\n", text, flags=re.MULTILINE)
    assert m, f"đồ gá: bản thảo thiếu chương «{tieu_de}»"
    return text[:m.end()] + f"\n{doan}\n" + text[m.end():]


def viet_theo_chuan(text: str, thiet_ke: str, meta: Optional[Mapping] = None) -> str:  # noqa: ARG001
    """Tác giả viết nội dung cho từng mục chuẩn báo cáo của thiết kế vào đúng chương IMRAD (xem docstring mô-đun)."""
    nd = _NOI_DUNG[thiet_ke]
    text = _thay_noi_dung_muc(text, "TIÊU ĐỀ", nd["tieu_de"])
    text = _thay_noi_dung_muc(text, "TÁC GIẢ", "Người Viết A¹, Người Viết B²")  # khung có hai dòng đơn vị công tác
    # Tóm tắt: dòng Kết quả/Kết luận (bộ điền cũ gỡ cả dòng khuôn «[CẦN KẾT QUẢ THẬT]»), đăng ký
    tom = "".join(f"**{nhan}:** {nd[k]}  \n\n" for nhan, k in (
        ("Aim", "muc_tieu_tt"), ("Methods", "phuong_phap_tt"), ("Results", "ket_qua_tt"), ("Funding", "tai_tro_tt"))
        if nd.get(k))
    tom += "**Conclusions:** Tác giả viết kết luận theo kết cục chính.  \n\n"
    assert "**Registration:**" in text, "đồ gá: tóm tắt thiếu dòng Registration"
    text = text.replace("**Registration:**", tom + "**Registration:**", 1)
    text = re.sub(r"(\*\*Registration:\*\*)[^\n]*", lambda m: f"{m.group(1)} {nd['dang_ky']}  ", text, count=1)
    text = _chen_dau_chuong(text, "I. GIỚI THIỆU", nd["gioi_thieu"])
    text = _chen_dau_chuong(text, "II. PHƯƠNG PHÁP", nd["phuong_phap"])
    text = _chen_dau_chuong(text, "III. KẾT QUẢ", nd["ket_qua"])
    text = _chen_dau_chuong(text, "IV. BÀN LUẬN", nd["ban_luan"])
    khai = "\n\n".join(_KHAI_BAO_CHUNG + ((nd["khai_bao_them"],) if nd.get("khai_bao_them") else ()))
    return _chen_dau_chuong(text, "KHAI BÁO", khai)
