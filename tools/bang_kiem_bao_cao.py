#!/usr/bin/env python3
"""Mục của chín bảng kiểm báo cáo mà G7 và G8 in ra: MỘT nguồn cho cả hai cổng.

VÌ SAO CÓ (29/12/2026)
----------------------
Trước đây `run_g7_auto.py` và `run_g8_auto.py` mỗi nơi giữ một bản (bản ở G8 không dấu). Đọc lại cạnh nguyên văn thì
nhiều mục nói khác điều chuẩn đòi: PRISMA 2020 mục 7 chỉ đòi chiến lược của «ít nhất 1 cơ sở dữ liệu» trong khi chuẩn
đòi mọi nguồn; mục 10a nói về «kết quả không đầy đủ» trong khi chuẩn hỏi cách chọn kết quả để thu thập; STROBE mục 1a
bắt nêu thiết kế «ngay trong tiêu đề» trong khi chuẩn cho nêu ở tiêu đề hoặc tóm tắt… Từng mục, câu cũ và chỗ đã lệch
ghi ở `config/doi_chieu_cau_quy_dinh.json`; đổi chữ một mục mà không đối chiếu lại thì
`tools/doi_chieu_cau_quy_dinh.py` báo đỏ.

NGUỒN đã đọc từng mục
---------------------
CONSORT 2025 (PMID 40228833, bảng 1) · STROBE 2007 (PMID 17941714; từng mục ở bài giải thích PMID 17941715) · STARD 2015
(PMID 26511519, bảng 1) · PRISMA 2020 (PMID 33782057, bảng 1) · TRIPOD+AI 2024 (PMID 38626948, bảng 2) · SRQR 2014
(PMID 24979285; đọc ở ba bài truy cập mở in lại nguyên bảng: PMC10252506, PMC8005999, PMC11110345) · CHEERS 2022
(PMID 35022047, bảng 1) · phần mở rộng CONSORT 2010 cho thử nghiệm không kém hơn (PMID 23268518; đọc qua bảng tóm lược
ở PMC11294879).

Câu ở đây diễn lại bằng tiếng Việt, không chép nguyên văn. Phần tử thứ ba là cờ cũ «tự điền», KHÔNG quyết định dấu ☑
(K18 chấm trên bản thảo). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

Muc = Tuple[str, str, bool]


def _strobe(ten_thiet_ke: str, boi_canh: str, nguoi_tham_gia: str, muc_12d: str, muc_13a: str, muc_15: str,
            muc_14c: Tuple[Muc, ...] = ()) -> List[Muc]:
    """22 mục STROBE; chỉ mục 5, 6, 12d, 13a, 14c và 15 khác nhau giữa ba thiết kế."""
    return [
        ("1a", f"Tiêu đề hoặc tóm tắt — nêu thiết kế bằng thuật ngữ thông dụng ({ten_thiet_ke})", False),
        ("1b", "Tóm tắt — đủ thông tin và cân bằng về việc đã làm và kết quả tìm thấy", True),
        ("2", "Bối cảnh và lý do khoa học", True),
        ("3", "Mục tiêu cụ thể, gồm mọi giả thuyết định trước", False),
        ("4", "Thiết kế nghiên cứu — nêu sớm các yếu tố thiết kế chính", True),
        ("5", boi_canh, False),
        ("6", nguoi_tham_gia, False),
        ("7", "Biến số — định nghĩa RÕ kết cục, phơi nhiễm, yếu tố dự báo, yếu tố có thể gây nhiễu, yếu tố điều biến "
              "hiệu ứng; tiêu chuẩn chẩn đoán (nếu có)", False),
        ("8", "Nguồn dữ liệu/đo lường — mỗi biến: nguồn dữ liệu + chi tiết cách đo; có hơn một nhóm thì nêu cách đo so "
              "sánh được giữa các nhóm hay không", False),
        ("9", "Sai lệch (bias) — nỗ lực xử lý nguồn sai lệch tiềm ẩn", False),
        ("10", "Cỡ mẫu — cách đi tới cỡ mẫu của nghiên cứu", True),
        ("11", "Biến định lượng — cách xử lý trong phân tích, nhóm hóa (nếu có) và lý do", False),
        ("12a", "Phương pháp thống kê — TOÀN BỘ, gồm kiểm soát gây nhiễu", False),
        ("12b", "Phương pháp xét phân nhóm và tương tác", False),
        ("12c", "Cách xử lý dữ liệu thiếu", False),
        ("12d", muc_12d, False),
        ("12e", "Phân tích độ nhạy", False),
        ("13a", muc_13a, False),
        ("13b", "Lý do không tham gia ở mỗi giai đoạn", False),
        ("13c", "Cân nhắc dùng sơ đồ dòng người tham gia", False),
        ("14a", "Đặc điểm người tham gia (nhân khẩu/lâm sàng/xã hội) + thông tin về phơi nhiễm và yếu tố có thể gây "
                "nhiễu",
         False),
        ("14b", "Số người thiếu dữ liệu cho MỖI biến quan tâm", False),
        *muc_14c,
        ("15", muc_15, False),
        ("16a", "Ước lượng chưa hiệu chỉnh và ước lượng hiệu chỉnh gây nhiễu (nếu có) + độ chính xác (vd KTC 95%) — "
                "ghi rõ hiệu chỉnh biến nào và tại sao", False),
        ("16b", "Ranh giới nhóm khi biến liên tục được phân nhóm", False),
        ("16c", "Nếu phù hợp, cân nhắc quy đổi nguy cơ tương đối sang nguy cơ tuyệt đối cho khoảng thời gian có ý "
                "nghĩa",
         False),
        ("17", "Phân tích khác — phân nhóm, tương tác, độ nhạy", False),
        ("18", "Kết quả chính — nêu lại theo mục tiêu nghiên cứu", False),
        ("19", "Hạn chế — sai lệch/độ chính xác, CẢ hướng lẫn độ lớn của sai lệch tiềm ẩn", False),
        ("20", "Diễn giải — thận trọng, xét mục tiêu, hạn chế, đa phân tích, nghiên cứu tương tự và chứng cứ "
               "khác", False),
        ("21", "Khả năng khái quát hóa (giá trị bên ngoài) của kết quả", False),
        ("22", "Tài trợ — nguồn tài trợ + vai trò nhà tài trợ của nghiên cứu này và của nghiên cứu gốc mà bài dựa vào "
               "(nếu có)", True),
    ]


#: thiết kế → [(mã mục, chuẩn đòi gì, cờ cũ «tự điền»)]
CHECKLIST_ITEMS: Dict[str, List[Muc]] = {
    # CONSORT 2025: 30 mục, 42 dòng
    "rct": [
        ("1a", "Tiêu đề — nhận diện là thử nghiệm ngẫu nhiên (RCT) ngay trong tiêu đề", False),
        ("1b", "Tóm tắt có cấu trúc về thiết kế/phương pháp/kết quả/kết luận", True),
        ("2", "Đăng ký — tên nơi đăng ký, số đăng ký (kèm URL), ngày đăng ký", True),
        ("3", "Nơi truy cập được đề cương nghiên cứu và kế hoạch phân tích thống kê (SAP)", False),
        ("4", "Nơi và cách truy cập dữ liệu cá nhân đã khử định danh (kèm từ điển dữ liệu), mã thống kê, tài liệu khác",
         False),
        ("5a", "Nguồn tài trợ + hỗ trợ khác (vd cung cấp thuốc); vai trò nhà tài trợ trong thiết kế, thực hiện, phân "
               "tích, báo cáo", False),
        ("5b", "Xung đột lợi ích tài chính và khác của các tác giả bản thảo", False),
        ("6", "Bối cảnh khoa học và lý do nghiên cứu", True),
        ("7", "Mục tiêu cụ thể liên quan lợi ích và tác hại", False),
        ("8", "Chi tiết sự tham gia của bệnh nhân hoặc công chúng khi thiết kế, thực hiện và báo cáo thử "
              "nghiệm", False),
        ("9", "Thiết kế thử nghiệm — loại (song song, bắt chéo…), tỷ lệ phân bổ và khung giả thuyết (vượt trội, tương "
              "đương, không kém hơn, thăm dò)", True),
        ("10", "Thay đổi quan trọng sau khi bắt đầu thử nghiệm, gồm kết cục hoặc phân tích không định trước, kèm lý do",
         False),
        ("11", "Bối cảnh (cộng đồng/bệnh viện) và địa điểm thực hiện thử nghiệm", False),
        ("12a", "Tiêu chí nhận cho người tham gia", False),
        ("12b", "Tiêu chí nhận cho địa điểm và người thực hiện can thiệp (nếu áp dụng)", False),
        ("13", "Can thiệp và nhóm so sánh — đủ chi tiết để tái lập; nơi xem tài liệu mô tả thêm (nếu có)", False),
        ("14", "Kết cục chính/phụ định trước — biến đo, chỉ số phân tích, cách tổng hợp và thời điểm của từng kết cục",
         False),
        ("15", "Cách định nghĩa và đánh giá tác hại (hệ thống hay không hệ thống)", False),
        ("16a", "Xác định cỡ mẫu — gồm mọi giả định của phép tính", True),
        ("16b", "Phân tích trung gian và quy tắc dừng (nếu có)", False),
        ("17a", "Ai tạo chuỗi phân bổ ngẫu nhiên và phương pháp tạo", False),
        ("17b", "Loại ngẫu nhiên hóa + chi tiết ràng buộc (phân tầng, khối và cỡ khối…)", False),
        ("18", "Cơ chế thực hiện chuỗi phân bổ và các bước che giấu chuỗi tới khi phân nhóm (allocation concealment)",
         False),
        ("19", "Người tuyển và người phân nhóm có tiếp cận được chuỗi phân bổ ngẫu nhiên hay không", False),
        ("20a", "Ai được làm mù sau khi phân nhóm can thiệp", False),
        ("20b", "Nếu làm mù: phương pháp làm mù + độ tương đồng can thiệp", False),
        ("21a", "Phương pháp thống kê so sánh nhóm cho kết cục chính và phụ, gồm cả tác hại", False),
        ("21b", "Ai được đưa vào từng phân tích (vd mọi người đã ngẫu nhiên hóa) và ở nhóm nào", False),
        ("21c", "Cách xử lý dữ liệu thiếu trong phân tích", False),
        ("21d", "Phương pháp phân tích thêm (phân nhóm, độ nhạy) — phân biệt định trước với post hoc", False),
        ("22a", "Số người tham gia theo nhóm: được phân bổ, nhận can thiệp dự định, được phân tích kết cục "
                "chính", False),
        ("22b", "Mất/loại trừ sau ngẫu nhiên hóa ở mỗi nhóm, kèm lý do", False),
        ("23a", "Ngày xác định giai đoạn tuyển và giai đoạn theo dõi kết cục lợi ích, tác hại", False),
        ("23b", "Lý do thử nghiệm kết thúc/dừng sớm (nếu có)", False),
        ("24a", "Can thiệp và so sánh như đã thực hiện thực tế", False),
        ("24b", "Chăm sóc đồng thời nhận được trong thử nghiệm cho mỗi nhóm", False),
        ("25", "Bảng đặc điểm nhân khẩu và lâm sàng nền của từng nhóm", False),
        ("26", "Kết cục chính/phụ theo nhóm: số người được phân tích, số người có số liệu, kết quả mỗi nhóm, ước lượng "
               "hiệu quả + độ chính xác; kết cục nhị phân nêu cả hiệu quả tuyệt đối và tương đối", False),
        ("27", "Mọi tác hại hoặc biến cố không mong muốn ở MỖI nhóm", False),
        ("28", "Phân tích khác đã thực hiện (phân nhóm, độ nhạy) — phân biệt định trước với post hoc", False),
        ("29", "Diễn giải nhất quán với kết quả, cân bằng lợi ích và tác hại, có xét chứng cứ liên quan khác", False),
        ("30", "Hạn chế thử nghiệm — nguồn sai lệch, độ chính xác, khả năng khái quát hóa, đa phân tích (nếu "
               "có)", False),
    ],
    # STROBE 2007: 22 mục; ba thiết kế khác nhau ở mục 5, 6, 12d, 13a, 14c và 15
    "cohort": _strobe(
        "nghiên cứu thuần tập",
        "Bối cảnh, địa điểm, mốc thời gian (tuyển/phơi nhiễm/theo dõi/thu thập)",
        "Người tham gia — tiêu chí nhận + nguồn/cách chọn + phương pháp theo dõi (ghép cặp: tiêu chí ghép + số phơi "
        "nhiễm/không)",
        "Cách xử lý mất theo dõi (nếu áp dụng)",
        "Số người ở MỖI giai đoạn (có thể đủ điều kiện, được xét điều kiện, đủ điều kiện, đưa vào nghiên cứu, hoàn tất "
        "theo dõi, phân tích)",
        "Dữ liệu kết cục — số biến cố kết cục hoặc chỉ số đo lường tổng hợp theo thời gian",
        (("14c", "Thời gian theo dõi — vd trung bình và tổng", False),)),
    "case_control": _strobe(
        "nghiên cứu bệnh chứng",
        "Bối cảnh, địa điểm, mốc thời gian (tuyển/phơi nhiễm/thu thập)",
        "Người tham gia — tiêu chí nhận + nguồn/cách xác định ca bệnh + chọn nhóm chứng + lý do chọn ca/chứng (ghép "
        "cặp: tiêu chí ghép + số chứng/ca)",
        "Cách xử lý ghép cặp ca-chứng trong phân tích (nếu áp dụng)",
        "Số người ở MỖI giai đoạn (có thể đủ điều kiện, được xét điều kiện, đủ điều kiện, đưa vào nghiên cứu, phân "
        "tích)",
        "Dữ liệu phơi nhiễm — số người ở mỗi mức phơi nhiễm hoặc chỉ số đo lường tổng hợp phơi nhiễm"),
    "cross_sectional": _strobe(
        "nghiên cứu cắt ngang",
        "Bối cảnh, địa điểm, mốc thời gian (tuyển/phơi nhiễm/thu thập)",
        "Người tham gia — tiêu chí nhận + nguồn/cách chọn người tham gia",
        "Phương pháp phân tích có tính đến CHIẾN LƯỢC CHỌN MẪU (nếu áp dụng — vd mẫu nhiều giai đoạn hoặc theo cụm: "
        "hiệu chỉnh độ chính xác theo hệ số thiết kế)",
        "Số người ở MỖI giai đoạn (có thể đủ điều kiện, được xét điều kiện, đủ điều kiện, đưa vào nghiên cứu, phân "
        "tích)",
        "Dữ liệu kết cục — số biến cố kết cục hoặc chỉ số đo lường tổng hợp"),
    # STARD 2015: 30 mục, 34 dòng
    "diagnostic": [
        ("1", "Tiêu đề hoặc tóm tắt — nhận diện là NC độ chính xác chẩn đoán bằng ít nhất 1 chỉ số đo "
              "(Se/Sp/PPV/NPV/AUC)",
         False),
        ("2", "Tóm tắt có cấu trúc: thiết kế, phương pháp, kết quả, kết luận (theo STARD dành cho tóm tắt)", False),
        ("3", "Bối cảnh khoa học/lâm sàng — mục đích sử dụng và vai trò lâm sàng của xét nghiệm chỉ số (index "
              "test)", True),
        ("4", "Mục tiêu nghiên cứu và giả thuyết", True),
        ("5", "Hướng thu thập dữ liệu — lập kế hoạch trước (tiến cứu) hay sau (hồi cứu) khi thực hiện index "
              "test/reference standard", True),
        ("6", "Tiêu chí chọn người tham gia", True),
        ("7", "Cách xác định người có thể đủ điều kiện (triệu chứng, xét nghiệm trước đó, danh sách đăng ký)", True),
        ("8", "Nơi và thời gian xác định người có thể đủ điều kiện", False),
        ("9", "Tuyển liên tiếp, mẫu ngẫu nhiên, hay mẫu thuận tiện", False),
        ("10a", "Mô tả xét nghiệm chỉ số (index test) đủ chi tiết để người khác lặp lại", False),
        ("10b", "Mô tả tiêu chuẩn tham chiếu (reference standard) đủ chi tiết để người khác lặp lại", False),
        ("11", "Lý do chọn tiêu chuẩn tham chiếu, nếu có nhiều lựa chọn khả dĩ", True),
        ("12a", "Định nghĩa và lý do chọn ngưỡng cắt/phân loại kết quả index test — định trước hay dò tìm sau", False),
        ("12b", "Định nghĩa và lý do chọn ngưỡng cắt/phân loại kết quả reference standard — định trước hay dò tìm sau",
         False),
        ("13a", "Người thực hiện hoặc đọc index test có biết thông tin lâm sàng và kết quả reference standard hay "
                "không (làm mù)", False),
        ("13b", "Người đánh giá reference standard có biết thông tin lâm sàng và kết quả index test hay không (làm mù)",
         False),
        ("14", "Phương pháp ước lượng/so sánh các chỉ số độ chính xác chẩn đoán", True),
        ("15", "Cách xử lý kết quả không xác định (indeterminate) của index test/reference standard", False),
        ("16", "Cách xử lý dữ liệu thiếu của index test/reference standard", True),
        ("17", "Phân tích biến thiên của độ chính xác chẩn đoán — định trước hay dò tìm sau", False),
        ("18", "Cỡ mẫu dự kiến và cách tính", True),
        ("19", "Dòng người tham gia, trình bày bằng sơ đồ (STARD flow diagram)", False),
        ("20", "Đặc điểm nhân khẩu học và lâm sàng nền của người tham gia", False),
        ("21a", "Phân bố mức độ nặng bệnh ở nhóm có bệnh mục tiêu", False),
        ("21b", "Phân bố các chẩn đoán thay thế ở nhóm không có bệnh mục tiêu", False),
        ("22", "Khoảng thời gian và can thiệp lâm sàng xen giữa index test và reference standard", False),
        ("23", "Bảng chéo kết quả index test (hoặc phân bố của chúng) theo kết quả reference standard", False),
        ("24", "Ước lượng độ chính xác chẩn đoán (Se/Sp/PPV/NPV...) kèm độ chính xác (vd KTC 95%)", False),
        ("25", "Biến cố bất lợi khi thực hiện index test hoặc reference standard", False),
        ("26", "Hạn chế nghiên cứu — nguồn sai lệch, bất định thống kê, khả năng khái quát hóa", False),
        ("27", "Ý nghĩa cho thực hành — mục đích sử dụng và vai trò lâm sàng của index test", False),
        ("28", "Số đăng ký và tên cơ quan đăng ký nghiên cứu", True),
        ("29", "Nơi có thể truy cập đề cương nghiên cứu đầy đủ", True),
        ("30", "Nguồn tài trợ và hỗ trợ khác; vai trò của nhà tài trợ", False),
    ],
    # PRISMA 2020: 27 mục, 42 dòng
    "sr_ma": [
        ("1", "Tiêu đề — nhận diện báo cáo là tổng quan hệ thống", False),
        ("2", "Tóm tắt theo bảng kiểm PRISMA 2020 dành cho tóm tắt (12 mục)", False),
        ("3", "Giải thích lý do thực hiện tổng quan trong bối cảnh hiểu biết hiện tại", True),
        ("4", "Nêu rõ mục tiêu hoặc câu hỏi (vd theo PICO) mà tổng quan trả lời", True),
        ("5", "Tiêu chí nhận/loại và cách nhóm nghiên cứu để tổng hợp", True),
        ("6", "Liệt kê mọi cơ sở dữ liệu, sổ đăng ký, trang web, tổ chức, danh mục tham khảo và nguồn khác đã tìm; "
              "ngày tìm cuối của từng nguồn", True),
        ("7", "Trình bày đầy đủ chiến lược tìm của MỌI cơ sở dữ liệu, sổ đăng ký và trang web, gồm bộ lọc và giới hạn "
              "đã dùng", True),
        ("8", "Cách quyết định nghiên cứu đạt tiêu chí nhận — số người sàng lọc mỗi bản ghi và mỗi bài, có độc lập "
              "không, công cụ tự động (nếu có)", False),
        ("9", "Cách thu thập số liệu — số người mỗi bài, có độc lập không, cách xin hoặc xác nhận số liệu với tác giả, "
              "công cụ tự động (nếu có)", False),
        ("10a", "Liệt kê/định nghĩa mọi kết cục cần lấy số liệu; có tìm mọi kết quả hợp với từng kết cục không (mọi "
                "thước đo, thời điểm, phân tích), nếu không thì cách chọn kết quả nào để thu thập", False),
        ("10b", "Liệt kê/định nghĩa các biến khác cần lấy số liệu (đặc điểm người tham gia, can thiệp, nguồn tài "
                "trợ…); giả định về thông tin thiếu hoặc không rõ", False),
        ("11", "Phương pháp và công cụ đánh giá nguy cơ sai lệch từng nghiên cứu, số người đánh giá, có độc lập "
               "không", True),
        ("12", "Thước đo hiệu quả dùng cho từng kết cục (RR, MD...)", True),
        ("13a", "Quy trình quyết định nghiên cứu nào đủ điều kiện cho từng tổng hợp cụ thể", True),
        ("13b", "Các bước chuẩn bị dữ liệu trước tổng hợp (chuyển đổi số liệu, xử lý số thống kê thiếu)", True),
        ("13c", "Phương pháp trình bày bảng/hình vẽ kết quả từng nghiên cứu và tổng hợp", True),
        ("13d", "Phương pháp tổng hợp và lý do chọn; có phân tích gộp thì nêu mô hình, cách nhận diện và lượng hóa độ "
                "không đồng nhất, phần mềm", True),
        ("13e", "Phương pháp khám phá nguyên nhân không đồng nhất (phân nhóm, meta-regression)", True),
        ("13f", "Phân tích độ nhạy kiểm tra độ vững của kết quả tổng hợp", True),
        ("14", "Phương pháp đánh giá nguy cơ sai lệch do thiếu kết quả (sai lệch báo cáo) trong từng tổng hợp", True),
        ("15", "Phương pháp đánh giá độ chắc chắn bằng chứng (vd GRADE) cho từng kết cục", False),
        ("16a", "Kết quả tìm và chọn, từ số bản ghi tìm thấy tới số nghiên cứu đưa vào, lý tưởng có sơ đồ dòng", False),
        ("16b", "Liệt kê nghiên cứu có vẻ đủ điều kiện nhưng bị loại, kèm lý do", False),
        ("17", "Trích dẫn từng nghiên cứu đưa vào và nêu đặc điểm", False),
        ("18", "Trình bày đánh giá nguy cơ sai lệch của từng nghiên cứu đưa vào", False),
        ("19", "Mọi kết cục, từng nghiên cứu: số liệu tóm tắt mỗi nhóm (nếu phù hợp) và ước lượng hiệu quả kèm độ "
               "chính xác",
         False),
        ("20a", "Với mỗi tổng hợp: tóm tắt đặc điểm và nguy cơ sai lệch của các nghiên cứu đóng góp", False),
        ("20b", "Kết quả mọi tổng hợp thống kê: ước lượng gộp, độ chính xác, không đồng nhất; so sánh nhóm thì nêu "
                "chiều hiệu ứng", False),
        ("20c", "Kết quả khám phá nguyên nhân không đồng nhất", False),
        ("20d", "Kết quả mọi phân tích độ nhạy", False),
        ("21", "Trình bày đánh giá nguy cơ sai lệch do thiếu kết quả (sai lệch báo cáo) cho từng tổng hợp đã đánh giá",
         False),
        ("22", "Trình bày độ chắc chắn bằng chứng cho từng kết cục đã đánh giá", False),
        ("23a", "Diễn giải chung kết quả trong bối cảnh bằng chứng khác", False),
        ("23b", "Bàn luận hạn chế của bằng chứng được đưa vào", False),
        ("23c", "Bàn luận hạn chế của chính quy trình tổng quan", False),
        ("23d", "Ý nghĩa đối với thực hành, chính sách, nghiên cứu tương lai", False),
        ("24a", "Tên sổ đăng ký và số đăng ký của tổng quan (PROSPERO...), hoặc nêu nếu không đăng ký", True),
        ("24b", "Nơi truy cập đề cương tổng quan, hoặc nêu nếu không soạn đề cương", False),
        ("24c", "Mô tả/giải thích mọi thay đổi so với đăng ký/đề cương", True),
        ("25", "Nguồn hỗ trợ tài chính hoặc phi tài chính và vai trò của nhà tài trợ", False),
        ("26", "Khai báo xung đột lợi ích của tác giả tổng quan", False),
        ("27", "Nêu những gì công khai và tìm ở đâu: mẫu thu thập số liệu, số liệu trích từ các nghiên cứu, số liệu "
               "dùng cho mọi phân tích, mã phân tích, tài liệu khác", False),
    ],
    # TRIPOD+AI 2024: 27 mục, 52 dòng. D = phát triển mô hình, E = đánh giá mô hình
    "prediction": [
        ("1", "[D;E] Xác định dạng phát triển/đánh giá mô hình, quần thể đích, kết cục dự đoán ngay trong tiêu "
              "đề", False),
        ("2", "[D;E] Tóm tắt theo bảng kiểm TRIPOD+AI dành cho tóm tắt", False),
        ("3a", "[D;E] Bối cảnh lâm sàng (chẩn đoán/tiên lượng), lý do, tham chiếu mô hình có sẵn", True),
        ("3b", "[D;E] Quần thể đích, mục đích sử dụng trong quy trình chăm sóc, người dùng dự kiến", True),
        ("3c", "[D;E] Bất bình đẳng sức khỏe đã biết giữa các nhóm nhân khẩu xã hội", False),
        ("4", "[D;E] Mục tiêu nghiên cứu, nêu rõ đây là phát triển, đánh giá, hay cả hai", True),
        ("5a", "[D;E] Nguồn dữ liệu riêng cho phát triển/đánh giá, lý do dùng, tính đại diện", False),
        ("5b", "[D;E] Ngày bắt đầu và kết thúc tuyển; ngày kết thúc theo dõi (nếu có)", False),
        ("6a", "[D;E] Bối cảnh nghiên cứu, số lượng/vị trí trung tâm", False),
        ("6b", "[D;E] Tiêu chí chọn người tham gia", True),
        ("6c", "[D;E] Điều trị nhận được và cách xử lý trong quá trình phát triển/đánh giá (nếu liên quan)", False),
        ("7", "[D;E] Tiền xử lý và kiểm tra chất lượng dữ liệu, có giống nhau giữa các nhóm nhân khẩu xã hội "
              "không", False),
        ("8a", "[D;E] Định nghĩa kết cục và mốc thời gian, cách và lúc đánh giá, lý do chọn, tính nhất quán giữa các "
               "nhóm nhân khẩu xã hội", False),
        ("8b", "[D;E] Trình độ/đặc điểm nhân khẩu của người đánh giá kết cục (nếu kết cục mang tính chủ quan)", False),
        ("8c", "[D;E] Mọi biện pháp làm mù khi đánh giá kết cục cần dự đoán", False),
        ("9a", "[D] Cách chọn biến tiên đoán ban đầu và mọi tiền-lọc trước khi xây mô hình", False),
        ("9b", "[D;E] Định nghĩa mọi biến tiên đoán, cách/thời điểm đo, làm mù", False),
        ("9c", "[D;E] Trình độ/đặc điểm nhân khẩu của người đánh giá biến tiên đoán (nếu mang tính chủ quan)", False),
        ("10", "[D;E] Cách xác định cỡ mẫu, riêng cho phát triển/đánh giá, lý do cỡ mẫu đủ để trả lời câu hỏi, chi "
               "tiết tính toán", True),
        ("11", "[D;E] Cách xử lý dữ liệu thiếu; lý do nếu có bỏ dữ liệu", True),
        ("12a", "[D] Dữ liệu được dùng thế nào (phát triển, đánh giá hiệu năng), có chia tách hay không, xét theo yêu "
                "cầu cỡ mẫu", False),
        ("12b", "[D] Dạng hàm/chuẩn hóa/biến đổi của biến tiên đoán", False),
        ("12c", "[D] Loại mô hình + lý do, các bước xây dựng, tinh chỉnh siêu tham số, cách kiểm định nội bộ", False),
        ("12d", "[D;E] Có xử lý, lượng hóa độ không đồng nhất của tham số và hiệu năng giữa các cụm (bệnh viện/quốc "
                "gia) không, bằng cách nào; đối chiếu TRIPOD-Cluster", False),
        ("12e", "[D;E] Mọi chỉ số/biểu đồ đánh giá hiệu năng và lý do (phân biệt, hiệu chỉnh, lợi ích lâm sàng); so "
                "sánh nhiều mô hình (nếu có)", False),
        ("12f", "[E] Cập nhật/hiệu chỉnh lại mô hình phát sinh từ đánh giá", False),
        ("12g", "[E] Cách tính dự đoán khi đánh giá (công thức/code/object/API)", False),
        ("13", "[D;E] Nếu có xử lý mất cân bằng lớp: lý do, cách làm, cách hiệu chỉnh lại sau đó", False),
        ("14", "[D;E] Cách tiếp cận bảo đảm công bằng của mô hình và lý do", False),
        ("15", "[D] Loại đầu ra (xác suất/phân loại); lý do phân loại và cách xác định ngưỡng", False),
        ("16", "[D;E] Khác biệt giữa dữ liệu phát triển và đánh giá (bối cảnh, tiêu chí, kết cục, tiên đoán)", False),
        ("17", "[D;E] Tên hội đồng đạo đức/IRB, đồng thuận hoặc quyết định miễn đồng thuận", True),
        ("18a", "[D;E] Nguồn tài trợ và vai trò nhà tài trợ", False),
        ("18b", "[D;E] Xung đột lợi ích/khai báo tài chính của mọi tác giả", False),
        ("18c", "[D;E] Nơi truy cập đề cương nghiên cứu, hoặc nêu nếu không soạn", False),
        ("18d", "[D;E] Tên/số đăng ký, hoặc nêu nếu không đăng ký", True),
        ("18e", "[D;E] Chi tiết khả năng tiếp cận dữ liệu nghiên cứu", False),
        ("18f", "[D;E] Chi tiết khả năng tiếp cận mã phân tích", False),
        ("19", "[D;E] Sự tham gia của bệnh nhân/công chúng khi thiết kế, thực hiện, báo cáo, diễn giải, phổ biến; "
               "không có thì nêu rõ", False),
        ("20a", "[D;E] Luồng người tham gia, số người có và không có kết cục, tóm tắt thời gian theo dõi (nếu "
                "có)", False),
        ("20b", "[D;E] Đặc điểm chung và theo nguồn (mốc thời gian, biến tiên đoán chính, điều trị, cỡ mẫu, số kết "
                "cục, dữ liệu thiếu), gồm khác biệt giữa các nhóm nhân khẩu", False),
        ("20c", "[E] So sánh phân bố biến tiên đoán/kết cục với dữ liệu phát triển", False),
        ("21", "[D;E] Số người tham gia và số kết cục trong từng phân tích (phát triển, tinh chỉnh, đánh giá)", False),
        ("22", "[D] Chi tiết đầy đủ mô hình (công thức/code/object/API) để dự đoán cho người mới và để bên thứ ba đánh "
               "giá, triển khai; hạn chế tiếp cận nếu có", False),
        ("23a", "[D;E] Ước lượng hiệu năng kèm khoảng tin cậy, gồm các phân nhóm quan trọng; cân nhắc biểu đồ", False),
        ("23b", "[D;E] Độ không đồng nhất hiệu năng giữa các cụm (nếu có xét); đối chiếu TRIPOD-Cluster", False),
        ("24", "[E] Kết quả cập nhật mô hình (nếu có), mô hình và hiệu năng sau cập nhật", False),
        ("25", "[D;E] Diễn giải tổng thể, gồm công bằng, so với mục tiêu/nghiên cứu trước", False),
        ("26", "[D;E] Hạn chế nghiên cứu và ảnh hưởng đến sai lệch/bất định/khả năng khái quát", False),
        ("27a", "[D] Cách đánh giá, xử lý dữ liệu đầu vào kém chất lượng/không có khi triển khai mô hình", False),
        ("27b", "[D] Người dùng có phải can thiệp vào dữ liệu đầu vào hay việc dùng mô hình không, cần trình độ chuyên "
                "môn nào",
         False),
        ("27c", "[D;E] Bước tiếp theo cho nghiên cứu tương lai, nhằm vào khả năng áp dụng và khái quát hóa của mô hình",
         False),
    ],
    # SRQR 2014: 21 mục
    "qualitative": [
        ("1", "Tiêu đề — bản chất và chủ đề nghiên cứu; nên nêu rõ là ĐỊNH TÍNH, tên cách tiếp cận (vd hiện tượng học) "
              "hoặc cách thu thập dữ liệu", False),
        ("2", "Tóm tắt — theo khuôn của nơi công bố, thường gồm bối cảnh, mục đích, phương pháp, kết quả, kết "
              "luận", False),
        ("3", "Xác định vấn đề — mô tả và ý nghĩa của vấn đề nghiên cứu, tổng quan lý thuyết và y văn liên "
              "quan", False),
        ("4", "Mục đích nghiên cứu và các mục tiêu hoặc câu hỏi cụ thể", False),
        ("5", "Cách tiếp cận định tính và paradigm — hiện tượng học/grounded theory/nghiên cứu trường hợp..., lý do "
              "chọn",
         False),
        ("6", "Đặc điểm/vai trò nhà nghiên cứu — kinh nghiệm, đào tạo, mối quan hệ với người tham gia, giả định, ảnh "
              "hưởng tới nghiên cứu (reflexivity)", False),
        ("7", "Bối cảnh — cơ sở/địa điểm nghiên cứu, yếu tố bối cảnh nổi bật và lý do chọn", False),
        ("8", "Chiến lược chọn mẫu — chọn người tham gia, tài liệu hay sự kiện thế nào và vì sao; tiêu chí dừng chọn "
              "mẫu (vd bão hòa)", False),
        ("9", "Vấn đề đạo đức — chấp thuận của hội đồng đạo đức và đồng thuận tham gia (không có thì giải thích), bảo "
              "mật, an toàn dữ liệu", False),
        ("10", "Phương pháp thu thập dữ liệu — loại dữ liệu, quy trình, ngày bắt đầu và kết thúc, tính lặp, đối chiếu "
               "nguồn hoặc phương pháp, điều chỉnh quy trình theo phát hiện", False),
        ("11", "Công cụ và thiết bị thu thập dữ liệu — hướng dẫn phỏng vấn, bảng hỏi, máy ghi âm; công cụ có thay đổi "
               "trong quá trình không", False),
        ("12", "Đơn vị nghiên cứu — số lượng và đặc điểm của người tham gia, tài liệu hay sự kiện; mức độ tham "
               "gia", False),
        ("13", "Xử lý dữ liệu — gỡ băng, nhập liệu, quản lý và an toàn dữ liệu, kiểm tra tính toàn vẹn, mã hóa, khử "
               "định danh trích đoạn", False),
        ("14", "Phân tích dữ liệu — suy luận, chủ đề được nhận diện và phát triển thế nào, ai phân tích, theo cách "
               "tiếp cận nào, lý do", False),
        ("15", "Kỹ thuật tăng độ tin cậy (trustworthiness) của phân tích — vd member checking, audit trail, "
               "triangulation; lý do", False),
        ("16", "Tổng hợp và diễn giải — phát hiện chính (diễn giải, suy luận, chủ đề); có thể gồm lý thuyết hoặc mô "
               "hình",
         False),
        ("17", "Liên kết với dữ liệu thực nghiệm — dẫn chứng (trích lời, ghi chú thực địa, trích đoạn, ảnh) làm căn cứ "
               "cho phát hiện", False),
        ("18", "Liên hệ với nghiên cứu trước, hàm ý, khả năng chuyển giao và đóng góp — tóm tắt phát hiện chính, kết "
               "luận ủng hộ, bổ sung hay trái với nghiên cứu trước, phạm vi áp dụng, đóng góp riêng", False),
        ("19", "Độ tin cậy và hạn chế của phát hiện", False),
        ("20", "Xung đột lợi ích — nguồn ảnh hưởng có thể có tới thực hiện và kết luận, cách đã xử lý", False),
        ("21", "Nguồn tài trợ và hỗ trợ khác; vai trò nhà tài trợ trong thu thập, diễn giải và báo cáo dữ liệu", False),
    ],
    # CHEERS 2022: 28 mục
    "economic": [
        ("1", "Tiêu đề — xác định đây là đánh giá kinh tế y tế và nêu rõ các can thiệp được so sánh", False),
        ("2", "Tóm tắt có cấu trúc — nêu bối cảnh, phương pháp chính, kết quả, và các phân tích thay thế", True),
        ("3", "Bối cảnh nghiên cứu, câu hỏi nghiên cứu, và ý nghĩa thực tiễn cho quyết định chính sách/thực "
              "hành", True),
        ("4", "Nêu rõ đã xây dựng kế hoạch phân tích kinh tế y tế (health economic analysis plan) hay chưa, và nơi có "
              "thể truy cập", False),
        ("5", "Mô tả đặc điểm quần thể nghiên cứu (tuổi, nhân khẩu học, kinh tế-xã hội, hoặc đặc điểm lâm "
              "sàng)", False),
        ("6", "Cung cấp thông tin bối cảnh liên quan có thể ảnh hưởng đến kết quả", False),
        ("7", "Mô tả các can thiệp/chiến lược được so sánh và lý do lựa chọn", False),
        ("8", "Nêu rõ góc nhìn (perspective) của nghiên cứu và lý do lựa chọn", False),
        ("9", "Nêu rõ khung thời gian (time horizon) của nghiên cứu và lý do phù hợp", False),
        ("10", "Báo cáo tỷ lệ chiết khấu (discount rate) và lý do lựa chọn", False),
        ("11", "Mô tả kết cục nào được dùng làm thước đo lợi ích/tác hại", False),
        ("12", "Mô tả cách đo lường các kết cục dùng để nắm bắt lợi ích/tác hại", False),
        ("13", "Mô tả quần thể và phương pháp dùng để đo lường và định giá (value) kết cục", False),
        ("14", "Mô tả cách định giá chi phí (nguồn lực sử dụng)", False),
        ("15", "Báo cáo thời điểm ước tính số lượng nguồn lực và đơn giá, cộng đơn vị tiền tệ và năm quy đổi", False),
        ("16", "Nếu có dùng mô hình hóa: mô tả chi tiết và lý do sử dụng; nêu rõ mô hình có công khai không và truy "
               "cập ở đâu",
         False),
        ("17", "Mô tả phương pháp phân tích/biến đổi thống kê dữ liệu, phương pháp ngoại suy, và cách thẩm định mô "
               "hình (nếu có)", False),
        ("18", "Mô tả phương pháp ước tính kết quả nghiên cứu khác nhau thế nào giữa các nhóm nhỏ (subgroups)", False),
        ("19", "Mô tả cách tác động được phân bổ giữa các cá nhân khác nhau hoặc điều chỉnh để phản ánh nhóm ưu "
               "tiên", False),
        ("20", "Mô tả phương pháp mô tả đặc điểm các nguồn bất định (uncertainty) trong phân tích", False),
        ("21", "Mô tả cách tiếp cận để bệnh nhân/người nhận dịch vụ, cộng đồng, hoặc bên liên quan tham gia vào thiết "
               "kế nghiên cứu", False),
        ("22", "Báo cáo mọi tham số đầu vào phân tích (giá trị, khoảng, nguồn trích dẫn) kèm giả định bất định/phân bố",
         False),
        ("23", "Báo cáo giá trị trung bình cho các nhóm chi phí và kết cục chính, tổng hợp bằng thước đo tổng quát phù "
               "hợp nhất", False),
        ("24", "Mô tả bất định về nhận định phân tích/đầu vào/dự phóng ảnh hưởng kết quả thế nào; báo cáo ảnh hưởng "
               "của lựa chọn tỷ lệ chiết khấu và khung thời gian (nếu áp dụng)", False),
        ("25", "Báo cáo sự tham gia của bệnh nhân/người nhận dịch vụ/cộng đồng/bên liên quan đã thay đổi cách tiếp cận "
               "hoặc kết quả nghiên cứu ra sao", False),
        ("26", "Báo cáo phát hiện chính, hạn chế, cân nhắc đạo đức/công bằng chưa nắm bắt được, và ảnh hưởng đến bệnh "
               "nhân/chính sách/thực hành", False),
        ("27", "Mô tả nguồn tài trợ nghiên cứu và vai trò của nhà tài trợ trong xác định/thiết kế/triển khai/báo cáo "
               "phân tích", False),
        ("28", "Báo cáo xung đột lợi ích của tác giả theo yêu cầu tạp chí hoặc ICMJE", False),
    ],
}

#: 22 mục STROBE gộp mục con: G8 in một bảng chung cho ba thiết kế
STROBE_GOP: Dict[str, str] = {
    "1": "Nêu thiết kế bằng thuật ngữ thông dụng ở tiêu đề hoặc tóm tắt; tóm tắt đủ thông tin và cân bằng",
    "2": "Bối cảnh và lý do khoa học",
    "3": "Mục tiêu cụ thể, gồm mọi giả thuyết định trước",
    "4": "Nêu sớm các yếu tố thiết kế chính",
    "5": "Bối cảnh, địa điểm, mốc thời gian (tuyển, phơi nhiễm, theo dõi, thu thập)",
    "6": "Tiêu chí nhận, nguồn và cách chọn người tham gia theo thiết kế; ghép cặp thì nêu tiêu chí ghép",
    "7": "Định nghĩa kết cục, phơi nhiễm, yếu tố dự báo, yếu tố có thể gây nhiễu, yếu tố điều biến hiệu ứng",
    "8": "Nguồn dữ liệu và chi tiết cách đo từng biến; cách đo so sánh được giữa các nhóm hay không",
    "9": "Nỗ lực xử lý nguồn sai lệch tiềm ẩn",
    "10": "Cách đi tới cỡ mẫu của nghiên cứu",
    "11": "Cách xử lý biến định lượng trong phân tích, cách nhóm hóa và lý do",
    "12": "Mọi phương pháp thống kê: kiểm soát gây nhiễu, phân nhóm và tương tác, dữ liệu thiếu, mất theo dõi hoặc "
          "ghép cặp hoặc chiến lược chọn mẫu theo thiết kế, độ nhạy",
    "13": "Số người ở mỗi giai đoạn, lý do không tham gia; cân nhắc sơ đồ dòng",
    "14": "Đặc điểm người tham gia, phơi nhiễm và yếu tố có thể gây nhiễu; số người thiếu dữ liệu ở mỗi biến",
    "15": "Số biến cố kết cục hoặc chỉ số tổng hợp (bệnh chứng: số người ở mỗi mức phơi nhiễm)",
    "16": "Ước lượng chưa hiệu chỉnh và hiệu chỉnh kèm độ chính xác; ranh giới nhóm; cân nhắc nguy cơ tuyệt đối",
    "17": "Phân tích khác — phân nhóm, tương tác, độ nhạy",
    "18": "Kết quả chính theo mục tiêu nghiên cứu",
    "19": "Hạn chế — sai lệch, độ chính xác; hướng và độ lớn của sai lệch tiềm ẩn",
    "20": "Diễn giải thận trọng, xét mục tiêu, hạn chế, đa phân tích, nghiên cứu tương tự và chứng cứ khác",
    "21": "Khả năng khái quát hóa của kết quả",
    "22": "Nguồn tài trợ và vai trò nhà tài trợ, kể cả của nghiên cứu gốc mà bài dựa vào (nếu có)",
}

#: Phần mở rộng CONSORT 2010 cho thử nghiệm không kém hơn và tương đương (Piaggio 2012): 12 mục được sửa hoặc thêm
CONSORT_NI_EXTENSION_ITEMS: List[Muc] = [
    ("1a-NI", "Tiêu đề ghi rõ đây là thử nghiệm không kém hơn hoặc tương đương", False),
    ("1b-NI", "Tóm tắt nêu giả thuyết không kém hơn hoặc tương đương, biên, và diễn giải kết quả theo biên đó", False),
    ("2a-NI", "Bối cảnh: lý do chọn thiết kế không kém hơn hoặc tương đương; bằng chứng điều trị đối chứng đã có hiệu "
              "quả", False),
    ("2b-NI", "Mục tiêu: giả thuyết không kém hơn hoặc tương đương, biên Δ và lý do lâm sàng của biên", False),
    ("4a-NI", "Người tham gia có tương tự quần thể của thử nghiệm đã xác lập hiệu quả của điều trị đối chứng không",
     False),
    ("5-NI", "Điều trị đối chứng có giống (hoặc rất gần) điều trị ở thử nghiệm đã xác lập hiệu quả không", False),
    ("6a-NI", "Kết cục nào kiểm định không kém hơn hoặc tương đương, kết cục nào kiểm định vượt trội; kết cục có giống "
              "thử nghiệm đã xác lập hiệu quả không", False),
    ("7a-NI", "Cỡ mẫu tính theo tiêu chí không kém hơn hoặc tương đương; biên Δ đã dùng và nguồn của biên", False),
    ("7b-NI", "Phân tích giữa kỳ (nếu có): quy tắc dừng áp cho kết cục nào, có theo giả thuyết không kém hơn không",
     False),
    ("12a-NI", "Phương pháp thống kê: dùng khoảng tin cậy một phía hay hai phía để kết luận", False),
    ("17a-NI", "Kết quả: khoảng tin cậy của kết cục so với biên (nên có hình)", False),
    ("22-NI", "Diễn giải theo giả thuyết không kém hơn hoặc tương đương; nếu chuyển sang kết luận vượt trội thì nêu lý "
              "do", False),
]


def kem_mo_ta(thiet_ke: str, ten_muc: List[Tuple[str, str]]) -> List[Tuple[str, str, str]]:
    """[(tên mục tiếng Anh, mã)] → [(tên, mã, chuẩn đòi gì)] cho bảng của G8. Mã lạ ⇒ KeyError, không in ô trống."""
    mo_ta = STROBE_GOP if thiet_ke == "strobe" else {ma: chu for ma, chu, _ in CHECKLIST_ITEMS[thiet_ke]}
    return [(ten, ma, mo_ta[ma]) for ten, ma in ten_muc]
