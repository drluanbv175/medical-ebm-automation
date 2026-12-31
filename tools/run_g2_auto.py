"""
run_g2_auto.py — TỰ ĐỘNG HÓA CỔNG G2: Đạo đức & Đăng ký nghiên cứu

Đọc G0 + G1 checkpoint → sinh TRỌN BỘ HỒ SƠ G2 (8 tài liệu) sẵn nộp:
  1. Đơn xin phê duyệt IRB
  2. Tóm tắt đề cương cho Hội đồng (lay summary 1 trang)
  3. Bảng rủi ro–lợi ích (phân loại nguy cơ tự động)
  4. Phiếu Đồng thuận Tham gia (ICF tiếng Việt — 7 mục của mẫu, nội dung theo Helsinki §26)
  5. ICF tiếng Anh (dịch trung thành)
  6. Kế hoạch Quản lý Dữ liệu (DMP — Luật 91/2025/QH15 + NĐ 356/2025)
  7. Checklist nộp Hội đồng Đạo đức (TT43/2024/TT-BYT)
  8. Khai báo COI + Tài trợ + AI (ICMJE form rút gọn)
  + Bản nháp 24 mục WHO Trial Registration Data Set 1.3.1
  + Tra thật ClinicalTrials.gov API v2 (prior art + tham khảo NCT) bằng truy vấn
    TIẾNG ANH `base_query` do G0 tính — xem mục 2 để biết vì sao điều đó quan trọng

Bác sĩ chỉ cần: in/ký và nộp Hội đồng → nhận số IRB → cung cấp để mở G2.

Sử dụng:
    python tools/run_g2_auto.py --study "SGLT2-HFpEF-2026"
    python tools/run_g2_auto.py --study "NEW" --topic "..." --design cohort
"""

import argparse
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import can_cu_dao_duc as CCDD  # noqa: E402  (căn cứ miễn đồng thuận đã đối chiếu nguồn — 19/11/2026)
import dau_may_sinh as DMS  # noqa: E402  (dấu SHA-256 bản máy sinh — K6, 14/11/2026)
import g2_quality_gate as G2Q  # noqa: E402  (hợp đồng chất lượng riêng G2)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import hien_chuong_dmc as DMC  # noqa: E402  (DAMOCLES 2005 — hiến chương DSMB/DMC)
import ho_so_g2_da_soan as HSG  # noqa: E402  (văn bản G2 đã soạn — tái lập khi sinh lại, 22/11/2026)
import hon_hop as HH  # noqa: E402  (thiết kế hỗn hợp — cấu phần định tính, 17/11/2026)
import pii_van_ban as PII  # noqa: E402  (bộ dò PII dùng chung — CHUNG-G)
import quet_dien_sai_kieu as QDSK  # noqa: E402  (quy ước số tiếng Việt — K11 nhóm nghìn, 23/11/2026)
import ten_de_tai as TDT  # noqa: E402  (tên đề tài chính thức — 15/11/2026)
import trial_registry as TR  # noqa: E402  (tra ClinicalTrials.gov — dùng chung với G0)
import vn_prose_style as _VNSTYLE  # noqa: E402  (chuẩn hoá văn phong artifact)
import xung_dot_loi_ich as XDLI  # noqa: E402  (COI/tài trợ/quản trị dữ liệu đọc từ study_meta — 22/11/2026)

_TODAY = datetime.now().strftime("%d/%m/%Y")
_YEAR  = datetime.now().strftime("%Y")

DESIGN_DEFAULTS = {
    "rct": ("Thử nghiệm ngẫu nhiên có đối chứng", "CONSORT 2025"),
    "cohort": ("Nghiên cứu đoàn hệ", "STROBE"),
    "case_control": ("Nghiên cứu bệnh-chứng", "STROBE"),
    "cross_sectional": ("Nghiên cứu cắt ngang", "STROBE"),
    "diagnostic": ("Nghiên cứu độ chính xác chẩn đoán", "STARD 2015"),
    "sr_ma": ("Tổng quan hệ thống và phân tích gộp", "PRISMA 2020"),
    "prediction": ("Nghiên cứu mô hình dự báo/tiên lượng", "TRIPOD+AI"),
    "qualitative": ("Nghiên cứu định tính", "COREQ/SRQR"),
}

# ════════════════════════════════════════════════════════════════════════════
# 1. PHÂN LOẠI RỦI RO VÀ LỘ TRÌNH IRB
# ════════════════════════════════════════════════════════════════════════════

# ── K9 (giả lập đề tài RCT 14/11/2026): rủi ro RCT THEO LOẠI CAN THIỆP ──────────────────────────────────────────────
# Bảng cũ dùng MỘT danh sách cho mọi RCT — của thử nghiệm THUỐC có LẤY MÁU («Tác dụng phụ của thuốc thử nghiệm»,
# «Lấy mẫu máu … Cao»). Đề tài giả lập là tin nhắn SMS nhắc uống thuốc (nguy cơ tối thiểu, không lấy máu) mà phiếu đồng
# thuận vẫn chép rủi ro lấy máu ⇒ nói QUÁ nguy cơ trong tài liệu cho người bệnh. Nay: dòng chung cho mọi RCT + dòng
# riêng theo loại can thiệp. Loại lấy theo thứ tự: PI chốt ở `gate_params.G2.intervention_type` → máy suy từ PICO I
# (G1.intervention_or_exposure / G0.intervention, gắn [CẦN PI XÁC NHẬN]) → KHÔNG rõ ⇒ Bảng rủi ro liệt kê mọi loại để PI
# chọn, phiếu đồng thuận để một ô [CẦN] (không chép rủi ro của loại can thiệp chưa xác định vào tài liệu cho người bệnh).
LOAI_CAN_THIEP_RCT = {
    "drug": "thuốc / sản phẩm sinh học / vắc-xin",
    "procedure": "thủ thuật / phẫu thuật",
    "device": "thiết bị y tế",
    "behavioral": "hành vi / giáo dục / tư vấn / tin nhắn (can thiệp số)",
}
_RUI_RO_RCT_CHUNG = [
    ("Rò rỉ thông tin cá nhân", "Rất thấp", "Trung bình",
     "Mã hóa AES-256; bảng liên kết ID–tên lưu riêng, khóa mật khẩu mạnh; quy trình vi phạm 72h"),
    ("Gánh nặng thời gian / bất tiện cho NTG", "Cao", "Nhẹ",
     "Tối giản lịch hẹn; bồi thường chi phí đi lại hợp lý; tái khám kết hợp với chăm sóc thường quy"),
    ("Mất theo dõi / dropout ảnh hưởng kết cục", "Trung bình", "Nhẹ",
     "Liên hệ định kỳ; lịch tái khám linh hoạt; ITT analysis trong SAP"),
]
_RUI_RO_RCT_THEO_LOAI = {
    "drug": [
        ("Tác dụng phụ của thuốc/sản phẩm thử nghiệm", "Trung bình–Cao", "Nhẹ–Trung bình",
         "Giám sát chặt AE/SAE; dừng nghiên cứu nếu xuất hiện SAE nghiêm trọng; DSMB/DMC giám sát"),
        # Sửa sau thẩm định #248: lời dặn người soạn «(CHỈ khi đề cương có)» từng bị chép nguyên vào phiếu đồng thuận
        # mà bộ đếm ô trống G2 không nhận ⇒ nay là nhãn [CẦN…] đếm được, PI trả lời rồi xoá nhãn (hoặc xoá cả dòng).
        ("[CẦN PI XÁC NHẬN: đề cương có lấy máu/xét nghiệm ngoài chăm sóc thường quy? — không có thì xoá dòng này] "
         "Lấy máu / xét nghiệm theo dõi ngoài chăm sóc thường quy", "Cao", "Nhẹ",
         "Nhân viên được đào tạo; vô trùng; gộp với lần lấy máu thường quy khi có thể"),
    ],
    "procedure": [
        ("Biến chứng của thủ thuật/phẫu thuật (đau, chảy máu, nhiễm trùng)", "Thấp–Trung bình", "Nhẹ–Nặng",
         "Người thực hiện đủ năng lực; quy trình vô khuẩn; theo dõi sau thủ thuật; báo cáo AE/SAE"),
        ("[CẦN PI XÁC NHẬN: thủ thuật có gây tê/gây mê? — không có thì xoá dòng này] Rủi ro của gây tê/gây mê",
         "Thấp", "Nhẹ–Nặng",
         "Khám trước gây mê; người gây mê theo dõi; phương tiện cấp cứu sẵn sàng"),
    ],
    "device": [
        ("Trục trặc/hỏng thiết bị hoặc kết quả đo sai", "Thấp", "Nhẹ–Trung bình",
         "Thiết bị đã được cấp phép/kiểm định; hướng dẫn sử dụng; kênh báo sự cố thiết bị"),
        ("Khó chịu/kích ứng khi đeo hoặc dùng thiết bị", "Thấp–Trung bình", "Nhẹ",
         "Hướng dẫn cách dùng; NTG được ngừng dùng bất cứ lúc nào; kiểm tra ở lần tái khám"),
    ],
    "behavioral": [
        ("Nội dung tin nhắn/cuộc gọi bị người khác đọc (điện thoại dùng chung)", "Thấp", "Nhẹ",
         "Nội dung không ghi tên bệnh/chẩn đoán; ngừng nhận được bất cứ lúc nào"),
        ("Phiền hà, áp lực tâm lý do nhắc nhở/tư vấn lặp lại", "Thấp", "Không đáng kể–Nhẹ",
         "Ngừng nhận được bất cứ lúc nào; có đầu mối liên hệ khi thấy phiền"),
        ("Hiểu nhầm can thiệp thay cho chăm sóc thường quy", "Thấp", "Nhẹ–Trung bình",
         "ICF nói rõ NTG vẫn được khám, điều trị, tái khám theo chuẩn; không tự ý đổi hay ngừng thuốc đang dùng"),
    ],
}


def _rui_ro_rct_chua_ro_loai(may_suy: tuple = ()) -> list:
    """Bảng rủi ro khi loại can thiệp CHƯA được PI chốt: dòng chung + MỌI dòng theo loại.

    Dòng của loại máy SUY ra (nếu có) gắn «[CẦN PI XÁC NHẬN — máy suy: …]»; dòng của các loại khác gắn «[CẦN PI CHỌN …]».
    Sửa sau thẩm định #248: bản đầu thu hẹp bảng theo loại máy suy ⇒ «giáo dục sức khoẻ kết hợp aspirin» bị suy thành
    «hành vi» và tác dụng phụ của thuốc BIẾN MẤT khỏi Tài liệu 3. Máy suy chỉ được xếp thứ tự/gợi ý, không được bỏ dòng."""
    dong = list(_RUI_RO_RCT_CHUNG)
    for loai, mo_ta in LOAI_CAN_THIEP_RCT.items():
        nhan = (f"[CẦN PI XÁC NHẬN — máy suy: {mo_ta}]" if loai in may_suy
                else f"[CẦN PI CHỌN — chỉ giữ nếu can thiệp là {mo_ta}]")
        for ten, xs, md, bp in _RUI_RO_RCT_THEO_LOAI[loai]:
            dong.append((f"{nhan} {ten}", xs, md, bp))
    return dong


# Dòng duy nhất phiếu đồng thuận nhận thay cho rủi ro riêng khi loại can thiệp CHƯA được PI chốt (kể cả khi máy SUY được
# loại) — không chép danh mục chọn (gồm cả rủi ro lấy máu/thuốc) hay rủi ro của loại máy đoán vào tài liệu cho người bệnh.
_DONG_ICF_CHUA_RO_LOAI = ("[CẦN PI XÁC NHẬN loại can thiệp]", "—", "—",
                          "Chép đúng rủi ro riêng của loại can thiệp đã chốt từ Tài liệu 3")


def _dong_icf_may_suy(mo_ta: str) -> tuple:
    """Ô [CẦN] của phiếu đồng thuận khi máy SUY được loại nhưng PI chưa chốt — vẫn một ô, chỉ thêm gợi ý loại máy suy."""
    return (f"[CẦN PI XÁC NHẬN loại can thiệp — máy suy: {mo_ta}]", "—", "—",
            "Chép đúng rủi ro riêng của loại can thiệp đã chốt từ Tài liệu 3")


RISK_PROFILES = {
    "rct": {
        "risk_level": "LỚN HƠN TỐI THIỂU",
        "irb_route": "FULL BOARD REVIEW (Toàn Hội đồng)",
        "registration": "BẮT BUỘC (trước tuyển NTG đầu tiên)",
        "register_where": "ClinicalTrials.gov hoặc ANZCTR/ISRCTN",
        "icf_required": True,
        "icf_waiver_eligible": False,
        # K9 (14/11/2026): mặc định = CHƯA rõ loại can thiệp (an toàn): Bảng rủi ro liệt kê để PI chọn, ICF một ô [CẦN].
        # ap_loai_can_thiep() thu hẹp theo loại khi PI đã chốt hoặc máy suy được từ PICO I.
        "risks": _rui_ro_rct_chua_ro_loai(),
        "risks_icf": list(_RUI_RO_RCT_CHUNG) + [_DONG_ICF_CHUA_RO_LOAI],
        # 17/11/2026 (phản biện máy, 5/16 đề tài): lời lợi ích quá đà («cấp độ cao nhất», «hưởng lợi trực tiếp») mâu thuẫn
        # với «không bảo đảm lợi ích» của phiếu đồng ý.
        "benefits": ("Góp phần tạo bằng chứng cho thực hành điều trị; người tham gia có thể có hoặc không có lợi ích "
                     "trực tiếp từ can thiệp"),
    },
    "cohort": {
        "risk_level": "TỐI THIỂU",
        "irb_route": "EXPEDITED REVIEW (Rút gọn — chỉ khi nguy cơ tối thiểu, Thông tư 43/2024/TT-BYT Điều 16 khoản 6)",
        # SỬA 2026-07-17 (phát hiện khi chạy demo thật cho đề tài hài lòng bệnh
        # nhân C1a BVQY175 — cắt ngang TIẾN CỨU tuyển người tham gia mới): dòng
        # cũ "KHUYẾN KHÍCH... không bắt buộc với quan sát thuần túy" SAI với
        # Tuyên ngôn Helsinki (WMA, bản sửa 2024) §35 — đăng ký công khai BẮT
        # BUỘC trước khi tuyển người tham gia ĐẦU TIÊN cho MỌI nghiên cứu con
        # người, không giới hạn RCT/can thiệp, KHÔNG có ngoại lệ cho "quan sát
        # thuần túy" nếu vẫn TUYỂN người mới. Đây là fix CODE khớp với doctrine
        # đã vá ở dao-duc-dang-ky.md round 4 (trước đó chỉ vá doctrine, code
        # RISK_PROFILES ở đây bị bỏ sót — chính là bug lặp lại kiểu "doctrine
        # nói X nhưng code vẫn làm Y" đã gặp nhiều lần trong dự án).
        # SỬA thêm (đóng phát hiện R3 khi chạy demo G10 thật): nhãn trạng thái
        # trong ngoặc vuông phải khớp ĐÚNG bộ 6 nhãn cố định của skill
        # "nghien-cuu-y-khoa-chuan-quoc-te" (skill_standards.VALID_STATUS_TAGS)
        # — không được tự chế nhãn mới, kể cả khi mô tả đúng ý nghĩa.
        "registration": ("BẮT BUỘC nếu TIẾN CỨU tuyển người tham gia mới (Helsinki §35, "
                          "trước NTG đầu tiên) — TÙY CHỌN chỉ khi HỒI CỨU/dữ liệu thứ cấp "
                          "thuần túy không tuyển mới ai — loại hình thu thập [CẦN BỔ SUNG]"),
        # SỬA 2026-07-17 (cùng đợt sửa "registration" ở trên): "hoặc không
        # cần" trơn sai theo cùng lý do Helsinki §35 — nếu tiến cứu tuyển mới,
        # PHẢI có nơi đăng ký thật, không phải "không cần".
        "register_where": "ClinicalTrials.gov hoặc WHO ICTRP primary registry (nếu tiến cứu tuyển mới)",
        "icf_required": True,
        "icf_waiver_eligible": False,
        "risks": [
            ("Lấy mẫu máu / bổ sung ngoài chăm sóc thường quy", "Trung bình", "Nhẹ",
             "Nhân viên được đào tạo; lấy cùng lịch xét nghiệm thường quy nếu có thể"),
            ("Rò rỉ thông tin cá nhân", "Rất thấp", "Trung bình",
             "Mã hóa; khử định danh trước phân tích; bảng liên kết lưu riêng"),
            ("Gánh nặng bộ câu hỏi / phỏng vấn", "Thấp", "Không đáng kể",
             "Bộ câu hỏi ngắn ≤ 20 phút; trả lời tự nguyện từng mục"),
            ("Phát hiện bệnh không mong đợi trong theo dõi", "Thấp", "Nhẹ–Trung bình",
             "Quy trình thông báo kết quả bất thường và chuyển điều trị phù hợp"),
        ],
        "benefits": "Cung cấp dữ liệu thực hành tại cộng đồng/bệnh viện Việt Nam; không có bằng chứng local → hỗ trợ xây dựng guideline địa phương",
    },
    "case_control": {
        "risk_level": "TỐI THIỂU",
        "irb_route": "EXPEDITED REVIEW",
        # SỬA 2026-07-17 (cùng đợt sửa cohort/cross_sectional ở trên — Helsinki
        # §35, xem comment đầy đủ tại "cohort"): "KHUYẾN KHÍCH" trơn sai nếu
        # bệnh-chứng TUYỂN ca/chứng MỚI (thường gặp), chỉ đúng khi hồi cứu
        # thuần túy từ hồ sơ có sẵn.
        "registration": ("BẮT BUỘC nếu TUYỂN ca/chứng mới (Helsinki §35, trước NTG đầu tiên) "
                          "— TÙY CHỌN chỉ khi dùng hồ sơ/dữ liệu đã có sẵn, không tuyển mới ai "
                          "— loại hình thu thập [CẦN BỔ SUNG]"),
        "register_where": "Đăng ký trong nước hoặc ClinicalTrials.gov",
        "icf_required": True,
        "icf_waiver_eligible": False,
        "risks": [
            ("Recall bias trong phỏng vấn hồi cứu", "Thấp", "Không đáng kể",
             "Câu hỏi tiền định; phỏng vấn viên mù với tình trạng ca/chứng"),
            ("Rò rỉ thông tin cá nhân", "Rất thấp", "Trung bình",
             "Khử định danh; bảo mật phiếu phỏng vấn"),
            ("Lo lắng tâm lý từ việc hỏi bệnh sử nhạy cảm", "Thấp", "Nhẹ",
             "Nhân viên được đào tạo hỏi nhạy cảm; NTG có thể bỏ qua câu hỏi"),
        ],
        "benefits": "Xác định yếu tố nguy cơ/phơi nhiễm hiệu quả với chi phí thấp; thiết kế phù hợp kết cục hiếm",
    },
    "cross_sectional": {
        "risk_level": "TỐI THIỂU",
        "irb_route": "EXPEDITED REVIEW (Rút gọn — chỉ khi nguy cơ tối thiểu, Thông tư 43/2024/TT-BYT Điều 16 khoản 6)",
        # SỬA 2026-07-17 — PHÁT HIỆN QUA CHẠY DEMO THẬT cho đề tài hài lòng
        # bệnh nhân C1a BVQY175 (cắt ngang TIẾN CỨU khảo sát bệnh nhân mới đến
        # khám, không phải hồi cứu hồ sơ có sẵn): dòng cũ "KHÔNG BẮT BUỘC" cho
        # MỌI cross_sectional mâu thuẫn thẳng với Helsinki §35 (đăng ký công
        # khai bắt buộc trước NTG đầu tiên cho MỌI NC con người có tuyển mới,
        # không giới hạn RCT) — đúng ngay chính đề tài đã kích hoạt phát hiện
        # này. Doctrine dao-duc-dang-ky.md đã vá round 4 nhưng CODE (dict này)
        # bị bỏ sót cho tới khi chạy demo thật mới lộ ra.
        "registration": ("BẮT BUỘC nếu TIẾN CỨU khảo sát người tham gia mới (Helsinki §35, "
                          "trước NTG đầu tiên) — TÙY CHỌN chỉ khi HỒI CỨU hồ sơ/dữ liệu thứ cấp "
                          "thuần túy, không khảo sát ai mới — loại hình thu thập [CẦN BỔ SUNG]"),
        # SỬA 2026-07-17 (cùng đợt sửa "registration" ở trên): "Không cần" trơn
        # sai theo cùng lý do Helsinki §35 — nếu tiến cứu tuyển mới, PHẢI có
        # nơi đăng ký thật.
        "register_where": "ClinicalTrials.gov hoặc WHO ICTRP primary registry (nếu tiến cứu tuyển mới)",
        "icf_required": True,
        "icf_waiver_eligible": True,
        "risks": [
            # SỬA 15/10/2026 (C1a): hai câu mẫu cũ ghép mọi kịch bản (vừa hứa khuyết danh vừa hứa mã hóa; vừa tự điền
            # vừa hỏi qua điện thoại, thư điện tử) chép thẳng vào ICF thành lời hứa
            # sai bối cảnh với người tham gia. Nay chỉ nêu biện pháp đúng cho mọi khảo sát cắt ngang.
            ("Rò rỉ thông tin từ bộ câu hỏi", "Rất thấp", "Nhẹ",
             "Phiếu không ghi thông tin định danh; liên kết dữ liệu (nếu có) chỉ qua mã nghiên cứu"),
            ("Gánh nặng thời gian", "Thấp", "Không đáng kể",
             "Bộ câu hỏi ngắn, trả lời một lần; dừng được bất cứ lúc nào"),
        ],
        "benefits": "Cung cấp dữ liệu tỷ lệ hiện mắc/tỷ lệ các yếu tố liên quan tại địa phương; chi phí thấp",
    },
    "diagnostic": {
        "risk_level": "TỐI THIỂU ĐẾN LỚN HƠN TỐI THIỂU (tùy loại xét nghiệm)",
        "irb_route": "EXPEDITED hoặc FULL (tùy xét nghiệm tham chiếu có xâm lấn không)",
        "registration": ("BẮT BUỘC nếu TIẾN CỨU tuyển người tham gia mới "
                         "(Helsinki 2024 §35, trước NTG đầu tiên) — TÙY CHỌN nếu "
                         "hồi cứu/dữ liệu thứ cấp không tuyển mới"),
        "register_where": "ClinicalTrials.gov hoặc WHO ICTRP primary registry",
        "icf_required": True,
        "icf_waiver_eligible": False,
        "risks": [
            ("Xét nghiệm tham chiếu (reference standard) có thể xâm lấn", "Trung bình", "Nhẹ–Trung bình",
             "Đánh giá nguy cơ từng xét nghiệm; chỉ làm khi chỉ định lâm sàng độc lập"),
            ("Rò rỉ kết quả xét nghiệm", "Rất thấp", "Trung bình",
             "Kết quả lưu mã hóa; chỉ bác sĩ điều trị biết kết quả thật"),
            ("Trải nghiệm không thoải mái từ index test", "Thấp", "Nhẹ",
             "Mô tả quy trình đầy đủ trong ICF; NTG có thể rút lui"),
        ],
        "benefits": "Cải thiện độ chính xác chẩn đoán; giảm chẩn đoán muộn; cơ sở cho guideline sàng lọc",
    },
    "sr_ma": {
        "risk_level": "TỐI THIỂU (không tiếp xúc người tham gia)",
        "irb_route": ("Hội đồng quyết định có xét hay miễn (dữ liệu đã công bố, không có người tham gia; "
                      "Thông tư 43/2024/TT-BYT không có hạng miễn xét duyệt)"),
        "registration": "BẮT BUỘC đăng ký PROSPERO trước tìm kiếm",
        "register_where": "PROSPERO (https://www.crd.york.ac.uk/prospero/)",
        "icf_required": False,
        "icf_waiver_eligible": True,
        "risks": [
            ("Sai lệch trong tổng hợp bằng chứng → kết luận sai", "Trung bình", "Tiềm tàng cao",
             "Đề cương theo PRISMA-P 2015, đăng ký trước ở PROSPERO; hai người sàng lọc độc lập; công cụ đánh giá "
             "nguy cơ sai lệch phù hợp"),
        ],
        "benefits": "Tổng hợp bằng chứng cấp cao nhất; nền tảng cho guideline; tiết kiệm chi phí nghiên cứu mới",
    },
    # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2, phát hiện HIGH):
    # "prediction" và "qualitative" trước đây KHÔNG có trong bảng này —
    # get_risk_profile() coi internal_code không nhận diện được và fallback
    # về hồ sơ rủi ro "rct" (AE/SAE, DSMB/DMC, lấy mẫu máu bổ sung) — sai bản
    # chất cho 2 thiết kế không có can thiệp thuốc thử nghiệm nào.
    "prediction": {
        "risk_level": "TỐI THIỂU (thường dùng dữ liệu quan sát/thứ cấp sẵn có, không can thiệp)",
        "irb_route": "EXPEDITED REVIEW (Rút gọn — dữ liệu quan sát, không can thiệp)",
        "registration": ("BẮT BUỘC nếu TIẾN CỨU thu thập biến tiên đoán/kết cục mới (Helsinki §35, "
                          "trước NTG đầu tiên) — TÙY CHỌN chỉ khi dùng HOÀN TOÀN dữ liệu thứ cấp/"
                          "hồi cứu đã có sẵn, không tuyển mới ai — loại hình thu thập [CẦN BỔ SUNG]"),
        "register_where": "ClinicalTrials.gov hoặc WHO ICTRP primary registry (nếu tiến cứu thu thập mới)",
        "icf_required": True,
        "icf_waiver_eligible": True,
        "risks": [
            ("Rò rỉ thông tin cá nhân từ dữ liệu quan sát/hồ sơ bệnh án", "Rất thấp", "Trung bình",
             "Khử định danh trước phân tích; bảng liên kết ID lưu riêng, khóa mật khẩu mạnh"),
            ("Mô hình dự báo sai lệch (miscalibration) nếu triển khai lâm sàng trước khi thẩm định đủ",
             "Thấp", "Tiềm tàng cao nếu áp dụng lâm sàng sớm",
             "Kiểm định nội và kiểm định ngoại (quần thể độc lập) trước khi khuyến nghị dùng lâm sàng"),
        ],
        "benefits": "Cung cấp công cụ tiên lượng/dự báo hỗ trợ quyết định lâm sàng; không có can thiệp/thuốc thử nghiệm nên nguy cơ trực tiếp cho NTG rất thấp",
    },
    "qualitative": {
        "risk_level": "TỐI THIỂU ĐẾN THẤP (phỏng vấn/nhóm tiêu điểm, không can thiệp y khoa)",
        "irb_route": "EXPEDITED REVIEW",
        "registration": ("BẮT BUỘC nếu nghiên cứu y khoa TIẾN CỨU tuyển người tham gia "
                         "mới (Helsinki 2024 §35, trước NTG đầu tiên) — có thể dùng "
                         "registry phù hợp/OSF nếu registry thử nghiệm không nhận thiết kế"),
        "register_where": "Registry công khai phù hợp hoặc OSF trước tuyển người tham gia",
        "icf_required": True,
        "icf_waiver_eligible": False,
        "risks": [
            ("Rò rỉ thông tin từ bản ghi âm/bản gỡ băng phỏng vấn", "Thấp", "Trung bình",
             "Khử định danh bản gỡ băng; xóa file âm thanh gốc sau khi gỡ băng theo lịch đã khai; lưu mã hóa"),
            ("Khó chịu/lo lắng tâm lý khi thảo luận chủ đề nhạy cảm (bệnh tật, tuân thủ điều trị...)",
             "Thấp", "Nhẹ–Trung bình",
             "Người phỏng vấn được đào tạo; NTG có thể dừng/bỏ qua câu hỏi/rút lui bất kỳ lúc nào"),
            ("Gánh nặng thời gian phỏng vấn/nhóm tiêu điểm", "Thấp", "Không đáng kể",
             "Thời lượng hợp lý (thường ≤ 60–90 phút); lịch hẹn linh hoạt theo NTG"),
        ],
        "benefits": "Hiểu sâu trải nghiệm/rào cản của người bệnh mà nghiên cứu định lượng không nắm bắt được; định hướng can thiệp phù hợp bối cảnh văn hóa-xã hội",
    },
}


# Từ khóa trong TEXT mô tả thiết kế cho thấy có can thiệp/thuốc/ngẫu nhiên hóa
# — dùng để cross-check khi internal_code không đáng tin hoặc không khớp bảng.
_RCT_TEXT_SIGNALS = [
    "rct", "randomiz", "ngẫu nhiên", "thử nghiệm lâm sàng", "can thiệp",
    "clinical trial", "intervention", "thuốc thử nghiệm", "drug trial",
]


def get_risk_profile(internal_code: str, design_primary: str = "") -> dict:
    """
    Trả về hồ sơ nguy cơ theo internal_code.
    SỬA: trước đây fallback về RISK_PROFILES["cohort"] (nguy cơ TỐI THIỂU —
    lộ trình rút gọn) khi internal_code không nhận diện được — sai HƯỚNG AN
    TOÀN, vì một internal_code hỏng/lỗi chính tả có thể đang mô tả một RCT
    thuốc thật (design_primary nói rõ) nhưng vẫn bị định tuyến Expedited thay
    vì Full Board. Nay: fallback về "rct" (mức nguy cơ CAO nhất, Full Board)
    — hướng an toàn hơn khi không chắc chắn. Đồng thời cross-check text mô
    tả thiết kế: nếu có dấu hiệu can thiệp/RCT nhưng code lại trỏ về mức thấp
    hơn, vẫn nâng lên "rct" và cảnh báo rõ trong artifact.
    """
    # Phòng thủ kép: design_primary có thể là None nếu gọi trực tiếp hàm này
    # từ nơi khác không qua main() (nơi đã coerce None → fallback string).
    # SỬA: cụm "can thiệp" khớp cả câu PHỦ ĐỊNH vô hại như "không có can
    # thiệp nào ngoài theo dõi thường quy" — không phải lỗi ranh giới từ (đây
    # vốn đã là cụm nhiều từ có khoảng trắng phân cách tự nhiên) mà là chưa
    # loại trừ ngữ cảnh phủ định. Thêm kiểm tra: bỏ qua khớp nếu ngay trước
    # đó (trong ~20 ký tự) có từ phủ định — vẫn thiên AN TOÀN (chỉ giảm bớt
    # cảnh báo thừa, các khớp không có phủ định đứng trước vẫn nâng Full
    # Board như cũ).
    _dp = str(design_primary or "").lower()
    # 10/12/2026 (YC-06, trọn vòng `cross_sectional_mr`): «ngẫu nhiên Mendel / Mendelian randomization» là thiết kế
    # QUAN SÁT dùng biến thể di truyền làm biến công cụ — không phân bổ can thiệp; tên thiết kế làm khớp «ngẫu nhiên» và
    # «randomiz» ⇒ đề tài chỉ dùng thống kê tóm tắt công bố bị đẩy lên Toàn Hội đồng như RCT. Bỏ đúng tên thiết kế
    # trước khi dò; mọi tín hiệu can thiệp/thuốc khác trong cùng mô tả vẫn nâng mức như cũ.
    _dp = re.sub(r"ngẫu nhiên mendel|mendelian randomi[sz]ation", " ", _dp)
    _NEGATION_WORDS = ("không có", "không phải", "chưa có", "không dùng", "no ")
    text_suggests_rct = False
    for kw in _RCT_TEXT_SIGNALS:
        for m in re.finditer(re.escape(kw), _dp):
            preceding = _dp[max(0, m.start() - 20):m.start()]
            if not any(neg in preceding for neg in _NEGATION_WORDS):
                text_suggests_rct = True
                break
        if text_suggests_rct:
            break

    if internal_code not in RISK_PROFILES:
        # Code không nhận diện được → luôn fallback AN TOÀN NHẤT, không phải
        # "cohort". Đánh dấu để artifact cảnh báo bác sĩ kiểm tra lại.
        profile = dict(RISK_PROFILES["rct"])
        profile["_fallback_warning"] = (
            f"🔴 internal_code='{internal_code}' KHÔNG nhận diện được trong bảng phân loại "
            "nguy cơ — hệ thống mặc định về mức nguy cơ CAO NHẤT (Full Board Review) để an "
            "toàn. BÁC SĨ PHẢI kiểm tra lại design_code từ G1 và xác nhận lộ trình IRB đúng."
        )
        return profile

    profile = RISK_PROFILES[internal_code]
    if text_suggests_rct and internal_code != "rct":
        # Text mô tả thiết kế gợi ý RCT/can thiệp nhưng code lại trỏ về thiết
        # kế nguy cơ thấp hơn (vd cohort) — không tự động tin code, nâng lên
        # rct và cảnh báo rõ thay vì âm thầm dùng Expedited cho một RCT thật.
        profile = dict(RISK_PROFILES["rct"])
        profile["_fallback_warning"] = (
            f"🔴 design_code='{internal_code}' (mức nguy cơ thấp hơn) NHƯNG mô tả thiết kế "
            f"(\"{design_primary[:80]}\") có dấu hiệu RCT/can thiệp/thuốc thử nghiệm — hệ "
            "thống nâng lên mức nguy cơ CAO NHẤT (Full Board) để an toàn. BÁC SĨ PHẢI xác "
            "nhận lại thiết kế thật trước khi nộp Hội đồng Đạo đức."
        )
    return profile


def la_thu_nghiem_g2(design_code: str, meta: Optional[dict]) -> bool:
    """Đề tài là THỬ NGHIỆM LÂM SÀNG theo ICMJE (08/12/2026) — RCT hoặc biến thể can thiệp của mã chuỗi cohort.

    Nguồn phân loại DUY NHẤT `g2_quality_gate.thu_nghiem_g2` (→ `bien_the_thiet_ke.phan_loai_de_tai`): một nhánh /
    bán thực nghiệm là thử nghiệm «with or without concurrent comparison or control groups»; trước–sau / chuỗi thời gian
    gián đoạn theo lời khai `gate_params.G1.interventional`. Bộ sinh và bộ chấm G2 dùng CHUNG một hàm ⇒ hồ sơ máy sinh
    không bao giờ lệch luật chấm."""
    return design_code == "rct" or G2Q.thu_nghiem_g2(design_code, meta)[0] is True


#: Ghi chú hồ sơ nguy cơ khi biến thể can thiệp mượn hồ sơ chung của thử nghiệm (thông tin, KHÔNG phải cảnh báo đỏ).
GHI_CHU_HO_SO_THU_NGHIEM = (
    "Thiết kế là thử nghiệm can thiệp KHÔNG ngẫu nhiên ({ma}) — theo định nghĩa ICMJE vẫn là thử nghiệm lâm sàng "
    "(«with or without concurrent comparison or control groups») ⇒ dùng hồ sơ nguy cơ chung của thử nghiệm: đăng ký "
    "TRƯỚC khi tuyển người đầu tiên, phiếu đồng ý đủ mục can thiệp, kế hoạch an toàn AE/SAE. Hội đồng quyết định lộ "
    "trình cuối; can thiệp nguy cơ tối thiểu (theo loại can thiệp chủ nhiệm đã chốt) có thể được xét rút gọn."
)


def ap_thu_nghiem(risk: dict, design_code: str, meta: Optional[dict]) -> dict:
    """Biến thể can thiệp của mã chuỗi cohort ⇒ hồ sơ nguy cơ chung của thử nghiệm (08/12/2026).

    Lỗi gốc: hồ sơ nguy cơ chọn theo MÃ CHUỖI — `single_arm`/`quasi_experimental` chạy trên mã `cohort` ⇒ nhận hồ sơ
    thuần tập quan sát (nguy cơ TỐI THIỂU, rút gọn, đăng ký «khuyến khích», không bảng rủi ro can thiệp) trong khi bộ
    chấm G2 coi là thử nghiệm (đăng ký bắt buộc, tuyển tiến cứu, phiếu đồng ý đủ mục can thiệp). Hàm chỉ NÂNG về hồ sơ
    thử nghiệm — không bao giờ hạ; RCT giữ nguyên chuỗi xử lý cũ."""
    if design_code == "rct" or not la_thu_nghiem_g2(design_code, meta):
        return risk
    ma = ""
    if isinstance(meta, dict):
        import bien_the_thiet_ke as _BTTK  # noqa: PLC0415

        ma = _BTTK.ma_bien_the(meta) or ""
    ra = dict(RISK_PROFILES["rct"])
    for khoa in ("_fallback_warning",):
        if risk.get(khoa):
            ra[khoa] = risk[khoa]
    ra["_ghi_chu_thu_nghiem"] = GHI_CHU_HO_SO_THU_NGHIEM.format(ma=ma or design_code)
    return ra


def _dang_ky_tu_nguyen(g2: dict) -> dict:
    """Quyết định đăng ký TỰ NGUYỆN của PI (`gate_params.G2.dang_ky_tu_nguyen`: noi_dang_ky, thoi_diem, can_cu).

    22/12/2026: BTM hồi cứu nên không bị buộc đăng ký, nhưng chủ nhiệm chốt đăng ký OSF trước khi lập khung mẫu
    (19/12/2026). Quyết định chỉ được chép tay vào gói G2 ⇒ mỗi lần sinh lại, gói quay về «không bắt buộc đăng ký» và
    lệch đề cương. Thiếu nơi đăng ký hoặc thời điểm ⇒ coi như chưa quyết (trả rỗng), không đoán. Nghiên cứu phải đăng ký
    (tiến cứu, hoặc `registration_required` = true) thì «tự nguyện» không áp dụng."""
    if (str(g2.get("recruitment_mode") or "").strip().upper() != "RETROSPECTIVE_SECONDARY_DATA"
            or g2.get("registration_required") is True):
        return {}
    q = g2.get("dang_ky_tu_nguyen")
    q = {k: str(v or "").strip() for k, v in q.items()} if isinstance(q, dict) else {}
    du = all(q.get(k) and "[CẦN" not in q[k].upper() for k in ("noi_dang_ky", "thoi_diem"))
    return q if du else {}


def ap_quyet_dinh_dang_ky(risk: dict, meta: Optional[dict]) -> dict:
    """Quyết định đăng ký PI ĐÃ GHIM ở `gate_params.G2` thắng gợi ý mặc định theo thiết kế (17/10/2026).

    C1a: bác sĩ chọn OSF Registries (13/09/2026, chép tay vào hồ sơ A3) nhưng lựa chọn chưa được ghim thành khoá
    ⇒ bản nháp đăng ký WHO TRDS (sinh lại mỗi lượt) cứ quay về «ClinicalTrials.gov hoặc WHO ICTRP», lệch hồ sơ A3 —
    hai tài liệu nộp cùng bộ nói hai nơi đăng ký khác nhau. Chỉ áp khi khoá ĐÃ ghim (chưa ghim ⇒ giữ gợi ý, không đoán).
    `recruitment_mode` tiến cứu (hoặc `registration_required` = true) ⇒ đăng ký BẮT BUỘC trước người tham gia đầu tiên
    (Helsinki §35 — cùng quy tắc bộ chấm G2 dùng khi ký). `registration_required` = false KHÔNG hạ được nghĩa vụ của
    nghiên cứu tiến cứu."""
    g2 = (((meta or {}).get("gate_params") or {}).get("G2") or {}) if isinstance(meta, dict) else {}
    ra = dict(risk)
    noi = str(g2.get("registration_registry") or "").strip()
    if noi and not noi.upper().startswith("[CẦN"):
        ra["register_where"] = f"{noi} (chủ nhiệm đã chốt)"
    che_do = str(g2.get("recruitment_mode") or "").strip().upper()
    if che_do == "PROSPECTIVE_NEW_PARTICIPANTS" or g2.get("registration_required") is True:
        ra["registration"] = ("BẮT BUỘC — tiến cứu, tuyển người tham gia mới: đăng ký TRƯỚC người tham gia đầu tiên "
                              "(Helsinki §35) (chủ nhiệm đã chốt)")
    elif che_do == "RETROSPECTIVE_SECONDARY_DATA":
        ra["registration"] = ("TÙY CHỌN — hồi cứu dữ liệu thứ cấp, không tuyển người tham gia mới "
                              "(chủ nhiệm đã chốt)")
        tu_nguyen = _dang_ky_tu_nguyen(g2)
        if tu_nguyen:
            ra["register_where"] = tu_nguyen["noi_dang_ky"]
            ra["registration"] = f"{tu_nguyen['thoi_diem']}; hồi cứu dữ liệu thứ cấp, không tuyển người tham gia mới"
            ra["registration_line"] = _dang_ky_tom_tat(meta, ra)
    return ra


# Bí danh PI có thể ghi ở gate_params.G2.intervention_type (K9) → mã loại can thiệp chuẩn.
_BI_DANH_LOAI_CAN_THIEP = {
    "drug": "drug", "thuoc": "drug", "thuốc": "drug", "medication": "drug", "biologic": "drug", "vaccine": "drug",
    "vắc-xin": "drug",
    "procedure": "procedure", "thu_thuat": "procedure", "thủ thuật": "procedure", "surgery": "procedure",
    "phẫu thuật": "procedure",
    "device": "device", "thiet_bi": "device", "thiết bị": "device",
    "behavioral": "behavioral", "behavioural": "behavioral", "hanh_vi": "behavioral", "hành vi": "behavioral",
    "education": "behavioral", "giáo dục": "behavioral", "digital": "behavioral", "sms": "behavioral",
    "tin nhắn": "behavioral",
}
# Từ khoá máy dùng để SUY loại can thiệp từ PICO I (chỉ là gợi ý — luôn gắn [CẦN PI XÁC NHẬN]).
_TU_KHOA_LOAI_CAN_THIEP = {
    "drug": (r"thuốc", r"giả dược", r"\bliều\b", r"vắc[\s-]?xin", r"\bvaccin", r"\btiêm\b", r"kháng sinh",
             r"\bplacebo\b", r"\bdrugs?\b", r"\bdos(?:e|es|ing)\b", r"\bmg\b", r"\btablets?\b", r"\bmedications?\b",
             # Sửa sau thẩm định #248: thuốc gọi bằng TÊN HOẠT CHẤT («giáo dục … kết hợp aspirin», «tập luyện kết hợp
             # metformin», «chế độ ăn và chlorthalidone», «tư vấn kèm bổ sung vitamin D») từng không khớp loại «thuốc»
             # nên bị suy thành can thiệp hành vi. Tên riêng thường gặp + hậu tố INN (WHO) — vẫn chỉ là GỢI Ý.
             r"hoạt chất", r"\bvitamin", r"thực phẩm (?:chức năng|bổ sung)", r"viên (?:uống|nén|nang|sủi|bổ sung)",
             r"bổ sung (?:sắt|canxi|calci|kẽm|magie|acid folic|axit folic)", r"\bsupplement",
             r"\b(?:aspirin|insulin|warfarin|heparin|digoxin|amiodarone|allopurinol|colchicine|levothyroxine|"
             r"paracetamol|acetaminophen|morphine|prednisolone|statins?)\b",
             r"\b[a-z]{2,}(?:pril|sartan|olol|statin|formin|gliptin|gliflozin|glutide|dipine|thiazide|thalidone|semide|"
             r"parin|xaban|gatran|grel|prazole|tidine|cillin|mycin|cycline|floxacin|conazole|vir|mab|nib|lukast|"
             r"buterol|moterol|meterol|sonide|metasone|olone|azepam|oxetine|aline|pramine|profen|fenac|coxib|caine|"
             r"setron|triptan|dronate)s?\b"),
    "procedure": (r"phẫu thuật", r"thủ thuật", r"nội soi", r"đặt stent", r"can thiệp mạch", r"sinh thiết",
                  r"\bsurg", r"\bprocedur", r"endoscop", r"cathet", r"ablation", r"biops", r"\bstent"),
    "device": (r"thiết bị", r"máy đo", r"cảm biến", r"dụng cụ", r"máy thở", r"\bdevices?\b", r"wearable",
               r"\bsensors?\b", r"\bcpap\b"),
    "behavioral": (r"tin nhắn", r"\bsms\b", r"\bzalo\b", r"\bnhắc\b", r"giáo dục", r"tư vấn", r"truyền thông",
                   r"ứng dụng", r"điện thoại", r"cuộc gọi", r"hành vi", r"lối sống", r"tập luyện", r"chế độ ăn",
                   r"từ xa", r"tự quản lý", r"can thiệp số", r"\bapp\b", r"\bmhealth\b", r"telehealth",
                   r"telemedicine", r"educat", r"counsel", r"coach", r"remind", r"text messag", r"behavio",
                   r"lifestyle", r"exercise", r"self-manag"),
}
# Cụm «nhắc/tuân thủ uống thuốc»: thuốc là ĐÍCH của can thiệp hành vi, không phải thuốc thử nghiệm — thay bằng cụm
# hành vi trước khi dò từ khoá (đề tài giả lập «tin nhắn nhắc uống thuốc hạ áp» không được suy thành thử nghiệm thuốc).
_CUM_TUAN_THU_THUOC = (
    r"(?:nhắc(?:\s+nhở)?|tuân\s+thủ)(?:\s+\S+){0,2}?\s+thuốc",
    r"(?:medications?|drugs?|pills?)\s+(?:adherence|reminders?|compliance)",
    r"adherence\s+to\s+(?:\S+\s+)?(?:medications?|drugs?|treatment)",
    r"remind\w*\s+(?:\S+\s+){0,3}?(?:medications?|pills?|drugs?)",
)


def _co_noi_dung(v) -> bool:
    """Giá trị có nội dung thật (không rỗng, không phải ô chờ «[CẦN…]»/«<…>»)."""
    s = str(v or "").strip()
    return bool(s) and not s.startswith(("[", "<"))


def phan_loai_can_thiep(meta: Optional[dict], topic: str = "") -> dict:
    """Loại can thiệp của RCT (K9, 14/11/2026) — PI chốt thắng máy suy; không chắc thì nói KHÔNG rõ, không đoán.

    Trả {"loai": [mã…] (rỗng = chưa rõ), "nguon": str, "da_chot": bool, "ung_vien": [mã…], "canh_bao": str}.
    - `gate_params.G2.intervention_type` (chuỗi hoặc danh sách; nhận bí danh Việt/Anh) ⇒ da_chot=True.
    - Không ghim: suy từ G1.intervention_or_exposure → G0.intervention → tên đề tài; đúng MỘT loại khớp mới nhận
      (da_chot=False — nơi dùng phải gắn [CẦN PI XÁC NHẬN]); 0 hoặc ≥2 loại ⇒ chưa rõ."""
    gp = ((meta or {}).get("gate_params") or {}) if isinstance(meta, dict) else {}
    g0 = gp.get("G0") if isinstance(gp.get("G0"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}
    g2 = gp.get("G2") if isinstance(gp.get("G2"), dict) else {}
    canh_bao = ""
    ghim = g2.get("intervention_type")
    gia_tri = [x for x in (ghim if isinstance(ghim, list) else [ghim]) if _co_noi_dung(x)]
    if gia_tri:
        ma = [_BI_DANH_LOAI_CAN_THIEP.get(str(x).strip().casefold()) for x in gia_tri]
        if all(ma):
            return {"loai": sorted(set(ma)), "nguon": "chủ nhiệm đã chốt",
                    "da_chot": True, "ung_vien": sorted(set(ma)), "canh_bao": ""}
        canh_bao = (f"gate_params.G2.intervention_type={ghim!r} có giá trị không nhận ra — dùng "
                    f"{'/'.join(LOAI_CAN_THIEP_RCT)}; tạm bỏ qua bản ghim, máy suy từ PICO I")
    for nguon, gia in (("PICO I — gate_params.G1.intervention_or_exposure", g1.get("intervention_or_exposure")),
                       ("PICO I — gate_params.G0.intervention", g0.get("intervention")),
                       ("tên đề tài", topic)):
        if _co_noi_dung(gia):
            van = str(gia).casefold()
            break
    else:
        return {"loai": [], "nguon": "không có mô tả can thiệp", "da_chot": False, "ung_vien": [],
                "canh_bao": canh_bao}
    for mau in _CUM_TUAN_THU_THUOC:
        van = re.sub(mau, " nhắc tuân thủ ", van)
    ung_vien = [loai for loai, cac_mau in _TU_KHOA_LOAI_CAN_THIEP.items()
                if any(re.search(m, van) for m in cac_mau)]
    return {"loai": ung_vien if len(ung_vien) == 1 else [], "nguon": f"máy suy từ {nguon}", "da_chot": False,
            "ung_vien": ung_vien, "canh_bao": canh_bao}


_CAN_QT = "[CẦN"


def _gia_tri_qt(quy_trinh: Optional[list], *muc: str) -> list:
    """Giá trị các dòng `_quy-trinh-du-lieu.csv` thuộc các mục đã cho (giữ thứ tự bảng)."""
    return [str(r.get("gia_tri") or "").strip() for r in (quy_trinh or [])
            if r.get("muc") in muc and str(r.get("gia_tri") or "").strip()]


def _dang_ky_tom_tat(meta: Optional[dict], risk: dict) -> str:
    """Dòng «Đăng ký nghiên cứu» của đơn trình Hội đồng (17/11/2026 — G2 BTM): PI đã chốt KHÔNG bắt buộc đăng ký
    (`gate_params.G2.registration_required=false`, vd hồi cứu dữ liệu thứ cấp) mà khuôn vẫn hỏi «[CẦN — ClinicalTrials.gov
    …]»; đã có sổ đăng ký + mã ⇒ in đúng; chưa quyết ⇒ giữ ô cho PI."""
    g2 = (((meta or {}).get("gate_params") or {}).get("G2") or {}) if isinstance(meta, dict) else {}
    tu_nguyen = _dang_ky_tu_nguyen(g2)
    if tu_nguyen:
        ma = str(g2.get("registration_id") or "").strip()
        can_cu = f" ({tu_nguyen['can_cu']})" if tu_nguyen.get("can_cu") else ""
        return (f"{tu_nguyen['noi_dang_ky']}, {tu_nguyen['thoi_diem']}{can_cu}; "
                + (f"mã đăng ký {ma}" if ma and "[" not in ma else "mã đăng ký cập nhật sau khi đăng ký"))
    if g2.get("registration_required") is False:
        ly_do = {"RETROSPECTIVE_SECONDARY_DATA": "nghiên cứu hồi cứu trên dữ liệu thứ cấp, không tuyển mới người tham gia"}
        return ("Không bắt buộc đăng ký thử nghiệm — "
                + ly_do.get(str(g2.get("recruitment_mode") or "").upper(), "chủ nhiệm đã quyết định không đăng ký"))
    so, ma = str(g2.get("registration_registry") or "").strip(), str(g2.get("registration_id") or "").strip()
    if so and ma and "[" not in so + ma:
        return f"{so} — {ma}"
    return f"[CẦN — {risk['register_where']}]"


def _thoi_gian_luu(quy_trinh: Optional[list]) -> str:
    """«Thời gian lưu» của kế hoạch quản lý dữ liệu từ quy trình đã chốt (`_quy-trinh-du-lieu.csv` mục luu_tru).

    22/12/2026: chủ nhiệm có thể chốt KHÔNG ấn định số năm (C1a, 19/12/2026). Trước đây hàm chỉ hiểu «N năm» nên mỗi
    lần sinh lại gói G2 thì quyết định ấy biến thành ô trống «___ năm»."""
    import re as _re  # noqa: PLC0415

    luu = " ".join(_gia_tri_qt(quy_trinh, "luu_tru"))
    if _re.search(r"không ấn định số năm", luu, _re.I):
        ra_soat = _re.search(r"rà soát[^,;.]*", luu, _re.I)
        return ("trong thời gian cần cho mục đích nghiên cứu, không ấn định số năm"
                + (f", {ra_soat.group(0).strip()}" if ra_soat else ""))
    m = _re.search(r"(\d+)\s*năm", luu)
    return f"{m.group(1)} năm sau kết thúc nghiên cứu" if m else "___ năm sau kết thúc nghiên cứu"


def _huy_dinh_danh(quy_trinh: Optional[list]) -> str:
    """Cách huỷ dữ liệu nhận dạng (bảng nối mã) từ quy trình đã chốt (mục huy_bang_noi); chưa chốt ⇒ ô cho PI."""
    huy = "; ".join(_gia_tri_qt(quy_trinh, "huy_bang_noi"))
    return huy.rstrip(".") + "." if huy else "xóa/hủy vật lý trong ___ tháng"


def _icf_du_lieu_nhan_dang(quy_trinh: Optional[list]) -> str:
    """Dòng «dữ liệu nhận dạng» của phiếu đồng ý (mục 5) từ quy trình đã chốt (huy_bang_noi + luu_tru).

    17/11/2026: khuôn cũ chỉ có ô «trong vòng [CẦN] năm» ⇒ PI phải viết lại điều quy trình dữ liệu đã chốt, và người
    điền theo quy trình đã nhét cả câu huỷ bảng nối vào ô số năm («… trong vòng Bảng nối … huỷ sau khi khoá dữ liệu năm
    sau khi kết thúc nghiên cứu» — câu vỡ trong văn bản cho người bệnh, 11/16 đề tài giả lập). Chưa chốt ⇒ giữ ô cho PI."""
    huy = "; ".join(_gia_tri_qt(quy_trinh, "huy_bang_noi")).strip().rstrip(".")
    if not huy:
        return ("   ✅ Dữ liệu nhận dạng được xóa/ẩn danh hóa trong vòng [CẦN] năm\n"
                "      sau khi kết thúc nghiên cứu theo quy định lưu trữ y tế")
    dong = [f"   ✅ Dữ liệu nhận dạng: {huy[0].upper() + huy[1:]}."]
    if _gia_tri_qt(quy_trinh, "luu_tru"):
        dong.append(f"   ✅ Số liệu nghiên cứu được lưu {_thoi_gian_luu(quy_trinh)}, theo quy định lưu trữ y tế")
    return "\n".join(dong)


def _icf_quyen_du_lieu(quy_trinh: Optional[list], co_muc_6g: bool = False) -> str:
    """Quyền xem, sửa, xoá dữ liệu trong phiếu đồng ý. 30/12/2026: đề tài CÓ bảng nối mã với danh tính thì còn bảng là
    còn tìm lại được phiếu; câu «không thể tìm lại phiếu của từng người» từng in cho mọi đề tài làm mất quyền ấy.
    31/12/2026: phiếu của thử nghiệm có mục 6g (`co_muc_6g`) nói dữ liệu đã thu thập được xử lý thế nào khi rút; hứa «xóa»
    ở đây rồi nói «giữ lại» ở 6g là hai quy tắc trái nhau ⇒ việc xoá chỉ theo mục 6g."""
    if co_muc_6g:
        if _gia_tri_qt(quy_trinh, "huy_bang_noi"):
            return ("   Khi bảng nối mã số với tên chưa bị huỷ, anh/chị có quyền yêu cầu xem\n"
                    "   hoặc sửa dữ liệu của mình; yêu cầu xóa dữ liệu được giải quyết như nêu\n"
                    "   ở mục 6g. Sau khi bảng nối bị huỷ, chúng tôi không còn tìm lại được\n"
                    "   phiếu của từng người.")
        return ("   Với dữ liệu còn liên kết được với anh/chị, anh/chị có quyền yêu cầu xem\n"
                "   hoặc sửa; yêu cầu xóa dữ liệu được giải quyết như nêu ở mục 6g.")
    if _gia_tri_qt(quy_trinh, "huy_bang_noi"):
        return ("   Khi bảng nối mã số với tên chưa bị huỷ, anh/chị có quyền yêu cầu xem,\n"
                "   sửa hoặc xóa dữ liệu của mình. Sau khi bảng nối bị huỷ, chúng tôi không\n"
                "   còn tìm lại được phiếu của từng người.")
    return ("   Với dữ liệu còn liên kết được với anh/chị, anh/chị có quyền yêu cầu xem,\n"
            "   sửa hoặc xóa (trước khi chúng tôi tiến hành phân tích); với phiếu không\n"
            "   ghi tên, sau khi đã nộp thì không thể tìm lại phiếu của từng người.")


def dam_bao_bao_mat_mien_icf(quy_trinh: Optional[list]) -> tuple:
    """(dòng «Mã hóa», dòng «Kế hoạch hủy») của đề nghị miễn ICF — lấy từ quy trình dữ liệu ĐÃ CHỐT.

    SỬA 15/11/2026 (chạy G2 cho BTM): khuôn cũ in cứng «Mã hóa: Không cần (không có PII)» và «Kế hoạch hủy: Lưu trữ 5
    năm sau công bố theo quy định» cho MỌI đề tài xin miễn ICF — BTM trích hồ sơ có bảng nối mã ↔ người bệnh (có dữ
    liệu cá nhân cho tới khi khử định danh) và PI CHƯA quyết thời hạn lưu trữ. Chưa chốt ⇒ ô [CẦN…], không khẳng định.
    """
    ma_hoa = _gia_tri_qt(quy_trinh, "an_danh", "huy_bang_noi")
    huy = _gia_tri_qt(quy_trinh, "luu_tru", "huy_du_lieu")
    return (
        "; ".join(ma_hoa) if ma_hoa else
        "[CẦN BÁC SĨ MÔ TẢ — cách khử định danh/mã hóa; hồ sơ có sẵn vẫn là dữ liệu cá nhân cho tới khi khử định danh]",
        "; ".join(huy) if huy else "[CẦN PI QUYẾT — thời hạn lưu trữ và cách hủy dữ liệu]",
    )


def dieu_kien_mien_icf(quy_trinh: Optional[list]) -> Optional[tuple]:
    """(4 điều kiện miễn ICF, dòng «Loại dữ liệu») theo quy trình dữ liệu ĐÃ CHỐT; None ⇒ giữ khuôn chung.

    SỬA 15/11/2026 (phiếu đề xuất BTM, mục B2): khuôn đánh dấu sẵn «☑ … không truy ngược cá nhân» và «dữ liệu đã ẩn
    danh» cho mọi đề tài, trong khi BTM có BẢNG NỐI mã nghiên cứu ↔ mã người bệnh tới khi khoá dữ liệu — dữ liệu là
    GIẢ DANH HOÁ. Hội đồng phải quyết miễn ICF trên mô tả đúng, nên điều kiện 1 và 3 lấy nguyên văn cam kết đã chốt.
    """
    if not quy_trinh or not _gia_tri_qt(quy_trinh, "huy_bang_noi"):
        return None
    cam_ket = "; ".join(_gia_tri_qt(quy_trinh, "an_danh", "huy_bang_noi"))
    thu_thap = "; ".join(_gia_tri_qt(quy_trinh, "thu_thap"))
    return (
        f"☑ Dùng hồ sơ có sẵn, GIẢ DANH HOÁ (chưa ẩn danh hoàn toàn cho tới khi huỷ bảng nối): {cam_ket}\n"
        "☑ Không có can thiệp/thủ thuật bổ sung lên người tham gia\n"
        "☑ Rủi ro không vượt nguy cơ tối thiểu nhờ giả danh hoá và các biện pháp bảo mật nêu trên\n"
        "☑ Không khả thi yêu cầu ICF đầy đủ (hồi cứu hồ sơ đã có sẵn, không tiếp xúc người bệnh)",
        thu_thap or "[CẦN BÁC SĨ MÔ TẢ — nguồn hồ sơ có sẵn]",
    )


def khoi_quy_trinh_g2(quy_trinh: Optional[list]) -> str:
    """Khối quy trình dữ liệu ĐÃ CHỐT in đầu TÀI LIỆU 6 (DMP) — cùng nguồn với PHẦN 1B của DMP G5 (15/11/2026)."""
    if not quy_trinh:
        return ""
    import quy_trinh_du_lieu as QTD  # noqa: PLC0415

    dong = [f"- **{QTD.NHAN[muc]}:** {r.get('gia_tri', '')} _(nguồn: {r.get('nguon', '') or '—'})_"
            for muc in QTD.NHAN for r in quy_trinh if r.get("muc") == muc]
    return ("**Quy trình dữ liệu đã chốt** (`_quy-trinh-du-lieu.csv` — nguyên văn quyết định ở đề cương/G1/SOP; khuôn "
            "bên dưới chỉ là phần bổ sung, chỗ nào trái với khối này thì theo khối này):\n\n" + "\n".join(dong) + "\n\n")


def ap_nguon_du_lieu(risk: dict, design_code: str, meta: Optional[dict]) -> dict:
    """Bảng rủi ro cắt ngang CHỈ dùng dữ liệu thường quy có sẵn (hồi cứu hồ sơ) — không có «bộ câu hỏi» (15/11/2026).

    Khuôn cắt ngang mặc định giả định khảo sát bằng phiếu («Rò rỉ thông tin từ bộ câu hỏi», «Gánh nặng thời gian —
    bộ câu hỏi ngắn») — sai với đề tài chỉ trích hồ sơ (BTM). Nguồn dữ liệu đọc từ G1 `data_collection_method`.
    31/12/2026 (người chấm độc lập): áp cho cả thuần tập, bệnh chứng, dự báo — thuần tập hồi cứu từng khai rủi ro «lấy mẫu
    máu», «gánh nặng bộ câu hỏi» của một nghiên cứu khác.
    """
    if design_code not in ("cross_sectional", "cohort", "case_control", "prediction") or not _chi_dung_ho_so_co_san(meta):
        return risk
    ra = dict(risk)
    ra["risks"] = [
        ("Rò rỉ thông tin cá nhân từ dữ liệu trích hồ sơ", "Rất thấp", "Nhẹ",
         "Phiếu trích chỉ mang mã nghiên cứu, không ghi trường định danh; bảng nối mã lưu riêng, chỉ người được giao "
         "giữ bảng mở được"),
        ("Gánh nặng cho người bệnh", "Không có", "Không có",
         "Không tiếp xúc người bệnh; chỉ trích hồ sơ có sẵn"),
    ]
    return ra


#: Lợi ích cộng đồng của cắt ngang CHỈ MÔ TẢ (không có mục tiêu phân tích yếu tố/mối liên quan).
LOI_ICH_CAT_NGANG_MO_TA = "Cung cấp số liệu tại cơ sở"  # 30/12/2026: không phải đề tài mô tả nào cũng đo hiện mắc


def ap_loi_ich_theo_muc_tieu(risk: dict, design_code: str, meta: Optional[dict]) -> dict:
    """Câu lợi ích của cắt ngang chỉ nhắc «yếu tố liên quan» khi đề tài THẬT SỰ có mục tiêu phân tích (22/11/2026).

    Khuôn cắt ngang in «tỷ lệ các yếu tố liên quan» cho mọi đề tài, kể cả đề tài chỉ mô tả — Tài liệu 2/3 hứa một phân
    tích mà đề cương không có. Điều kiện dùng CHUNG với nhãn thiết kế G1/G2/SAP và đề cương nộp:
    `skill_standards.co_muc_tieu_phan_tich(gate_params.G1.objectives)`. Không đổi bảng gốc (trả bản sao).
    """
    if design_code != "cross_sectional":
        return risk
    import skill_standards as _S  # noqa: PLC0415

    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    if _S.co_muc_tieu_phan_tich(g1.get("objectives")):
        return risk
    kc = g1.get("primary_outcome")
    kc = str((kc.get("name") if isinstance(kc, dict) else kc) or "").strip().rstrip(".")
    ve = f" về {_chu_thuong_dau(kc)}" if kc and "[" not in kc else ""
    return {**risk, "benefits": f"{LOI_ICH_CAT_NGANG_MO_TA}{ve}, làm cơ sở cải thiện chăm sóc người bệnh"}


def _pi_xin_mien_icf(design_code: str, meta: Optional[dict]) -> bool:
    """PI đã chọn xin miễn phiếu đồng ý (`gate_params.G2.icf_waiver_requested` = true) — không bao giờ cho thử nghiệm
    (RCT hay biến thể can thiệp theo ICMJE — 08/12/2026: bộ chấm G2 cũng không miễn)."""
    if not isinstance(meta, dict) or la_thu_nghiem_g2(design_code, meta):
        return False
    g2 = ((meta.get("gate_params") or {}).get("G2") or {}) if isinstance(meta.get("gate_params"), dict) else {}
    return g2.get("icf_waiver_requested") is True


def _chi_dung_ho_so_co_san(meta: Optional[dict]) -> bool:
    """Đề tài chỉ dùng hồ sơ, dữ liệu có sẵn: cách thu thập ở G1 nói vậy, hoặc chủ nhiệm khai hồi cứu ở G2."""
    gp = (meta.get("gate_params") or {}) if isinstance(meta, dict) and isinstance(meta.get("gate_params"), dict) else {}
    if str((gp.get("G2") or {}).get("recruitment_mode") or "").strip().upper() == "RETROSPECTIVE_SECONDARY_DATA":
        return True
    import skill_standards as _S  # noqa: PLC0415

    nguon = _S.nguon_du_lieu((gp.get("G1") or {}).get("data_collection_method"))
    return bool(nguon["thuong_quy"] and not nguon["thu_moi"])


#: cách thu thập có gặp người tham gia: hỏi, phát phiếu, đo, khám, lấy mẫu
_GAP_NGUOI_THAM_GIA = re.compile(r"phỏng vấn|khảo sát|bộ câu hỏi|phát phiếu|tự điền|\bđo\b|\bkhám\b|lấy mẫu", re.IGNORECASE)


def _can_don_mien_icf(meta: Optional[dict]) -> bool:
    """Có in ĐỀ NGHỊ MIỄN ICF không: chủ nhiệm xin miễn thì in; chưa xin thì chỉ in (kèm ô hỏi) khi đề tài không gặp
    người tham gia. 31/12/2026 (người chấm độc lập): đề tài phỏng vấn, đo huyết áp và lấy chữ ký từng người
    vẫn nhận đơn xin miễn với lý do «không tiếp xúc người bệnh», trái ngay hồ sơ của nó."""
    gp = (meta.get("gate_params") or {}) if isinstance(meta, dict) and isinstance(meta.get("gate_params"), dict) else {}
    if (gp.get("G2") or {}).get("icf_waiver_requested") is True or _chi_dung_ho_so_co_san(meta):
        return True
    import skill_standards as _S  # noqa: PLC0415

    cach = str((gp.get("G1") or {}).get("data_collection_method") or "")
    return not (str((gp.get("G2") or {}).get("recruitment_mode") or "").strip().upper() == "PROSPECTIVE_NEW_PARTICIPANTS"
                or _S.nguon_du_lieu(cach)["thu_moi"] or _GAP_NGUOI_THAM_GIA.search(cach))


def ap_xin_mien_icf(risk: dict, design_code: str, meta: Optional[dict]) -> dict:
    """PI xin miễn ICF ⇒ đề tài có TÀI LIỆU 9 dù hồ sơ nguy cơ TĨNH của thiết kế không gắn cờ (15/11/2026).

    Giả lập trọn vòng: thuần tập hồi cứu từ hồ sơ (PI khai RETROSPECTIVE_SECONDARY_DATA + xin miễn) không có đơn xin miễn
    vì `icf_waiver_eligible` cố định theo thiết kế (chỉ cắt ngang/dự báo/tổng quan) — trong khi lại nhận phiếu đồng ý
    đủ bước lấy máu/tái khám. Quyết định thuộc PI và Hội đồng; máy chỉ không chặn đường xin miễn."""
    if not _pi_xin_mien_icf(design_code, meta) or risk.get("icf_waiver_eligible"):
        return risk
    return dict(risk, icf_waiver_eligible=True)


# Dấu mà `thu_gon_icf_khi_xin_mien` để lại thay cho phiếu đồng ý — guardrail R6/R6b đọc nó (17/11/2026).
GHI_CHU_MIEN_ICF = "KHÔNG ÁP DỤNG — chủ nhiệm xin MIỄN phiếu đồng ý"
# bước làm sạch văn bản đổi «— chủ nhiệm» thành «. Chủ nhiệm» trước khi guardrail đọc ⇒ so bằng mẫu, không so nguyên văn
_GHI_CHU_MIEN_ICF_RE = re.compile(r"KHÔNG ÁP DỤNG\W+chủ nhiệm xin MIỄN phiếu đồng ý", re.I)
_TAI_LIEU_9_MIEN_ICF = re.compile(r"^## TÀI LIỆU 9\b[^\n]*MIỄN ICF", re.M)


def la_ho_so_xin_mien_icf(van: str) -> bool:
    """Hồ sơ G2 đã thay phiếu đồng ý bằng ghi chú xin miễn VÀ có đơn xin miễn (TÀI LIỆU 9) — dùng CHUNG cho guardrail
    R6/R6b và bộ kiểm máy G2-T1 của hội đồng cổng (17/11/2026: cả hai từng đòi nội dung phiếu đồng ý ở đề tài xin miễn)."""
    return bool(_GHI_CHU_MIEN_ICF_RE.search(van or "") and _TAI_LIEU_9_MIEN_ICF.search(van or ""))


def thu_gon_icf_khi_xin_mien(text: str, design_code: str, meta: Optional[dict]) -> str:
    """PI xin miễn ICF ⇒ TÀI LIỆU 4/5 (phiếu đồng ý tiếng Việt/Anh) thành ghi chú «không áp dụng» (15/11/2026).

    Trước đây hồ sơ của đề tài ĐÃ chọn xin miễn (BTM, mục B2 phiếu quyết định 15/11; thuần tập hồi cứu của giả lập) vẫn
    in nguyên ~220 dòng phiếu đồng ý với hàng chục ô [CẦN] — bắt chủ nhiệm điền một văn bản chính họ đã xin miễn. Hội
    đồng KHÔNG chấp thuận miễn ⇒ PI đặt `icf_waiver_requested` = false rồi chạy lại run_g2_auto để có phiếu đầy đủ."""
    if not _pi_xin_mien_icf(design_code, meta):
        return text
    m = re.search(r"(## TÀI LIỆU 4\b[^\n]*\n)(.*?)(?=## TÀI LIỆU 6\b)", text, re.S)
    if not m:
        return text
    m5 = re.search(r"## TÀI LIỆU 5\b[^\n]*", m.group(2))
    tieu_de_5 = m5.group(0) if m5 else "## TÀI LIỆU 5 — ICF TIẾNG ANH"
    thay = (f"{m.group(1)}\n{GHI_CHU_MIEN_ICF} (đơn xin miễn ở TÀI LIỆU 9). Nếu Hội đồng Đạo đức KHÔNG chấp thuận "
            "miễn, nhóm nghiên cứu soạn phiếu đồng ý đầy đủ và trình lại trước khi thu thập dữ liệu.\n\n---\n\n"
            f"{tieu_de_5}\n\nNOT APPLICABLE — informed consent waiver requested (see Document 9).\n\n---\n\n")
    return text[:m.start()] + thay + text[m.end():]


def ap_loai_can_thiep(risk: dict, design_code: str, meta: Optional[dict], topic: str = "") -> dict:
    """Thu hẹp bảng rủi ro RCT theo loại can thiệp (K9). Chỉ áp cho design_code == "rct".

    PI đã CHỐT loại ⇒ dòng chung + dòng của đúng loại đó, cho cả Bảng rủi ro lẫn phiếu đồng thuận.
    Máy SUY được loại (PI chưa chốt) ⇒ Bảng vẫn liệt kê MỌI loại (loại máy suy gắn [CẦN PI XÁC NHẬN — máy suy], loại khác
    [CẦN PI CHỌN]); phiếu đồng thuận một ô [CẦN] kèm gợi ý loại máy suy (sửa sau thẩm định #248).
    Chưa rõ ⇒ giữ mặc định an toàn (Bảng liệt kê mọi loại để PI chọn, phiếu đồng thuận một ô [CẦN]). Mức nguy cơ/lộ trình
    IRB CHỈ đổi khi PI đã chốt loại — máy suy không được hạ mức nguy cơ trình Hội đồng.
    08/12/2026: áp cho MỌI thử nghiệm theo ICMJE (`la_thu_nghiem_g2`), không chỉ mã chuỗi «rct»."""
    if not la_thu_nghiem_g2(design_code, meta):
        return risk
    pl = phan_loai_can_thiep(meta, topic)
    ra = dict(risk)
    loai = pl["loai"]
    if loai:
        mo_ta = " + ".join(LOAI_CAN_THIEP_RCT[ma] for ma in loai)
        if pl["da_chot"]:
            # CHỈ khi PI đã chốt mới thu hẹp — cả Bảng rủi ro lẫn phiếu đồng thuận.
            ra["risks"] = list(_RUI_RO_RCT_CHUNG) + [d for ma in loai for d in _RUI_RO_RCT_THEO_LOAI[ma]]
            ra["risks_icf"] = list(ra["risks"])
        else:
            # Sửa sau thẩm định #248 (mục «cao»): máy SUY ⇒ KHÔNG thu hẹp. Tài liệu 3 giữ mọi loại (loại máy suy gắn
            # [CẦN PI XÁC NHẬN], loại khác [CẦN PI CHỌN]); phiếu đồng thuận một ô [CẦN] để bộ đếm ô trống G2 bắt — không
            # để phiếu cho người bệnh nói THIẾU nguy cơ chỉ vì bộ từ khoá đoán sai (vd «giáo dục … kết hợp aspirin»).
            ra["risks"] = _rui_ro_rct_chua_ro_loai(tuple(loai))
            ra["risks_icf"] = list(_RUI_RO_RCT_CHUNG) + [_dong_icf_may_suy(mo_ta)]
        if pl["da_chot"]:
            ghi_chu = f"Loại can thiệp: **{mo_ta}** ({pl['nguon']}); bảng chỉ gồm rủi ro chung và rủi ro của loại này."
            if set(loai) == {"behavioral"}:
                ra["risk_level"] = ("TỐI THIỂU (can thiệp hành vi/giáo dục/tin nhắn — PI đã chốt loại can thiệp; "
                                    "Hội đồng quyết định mức cuối)")
                ra["irb_route"] = ("Theo quyết định Hội đồng — thử nghiệm can thiệp nguy cơ tối thiểu có thể được xét "
                                   "RÚT GỌN; Hội đồng không chấp nhận thì FULL BOARD REVIEW (Toàn Hội đồng)")
            elif set(loai) == {"device"} or set(loai) == {"behavioral", "device"}:
                ra["risk_level"] = ("TỐI THIỂU ĐẾN LỚN HƠN TỐI THIỂU (tùy thiết bị có xâm lấn hay không — PI đã chốt "
                                    "loại can thiệp)")
        else:
            ghi_chu = (f"Loại can thiệp máy SUY từ {pl['nguon'].removeprefix('máy suy từ ')}: **{mo_ta}** — "
                       "`[CẦN PI XÁC NHẬN loại can thiệp: ghi gate_params.G2.intervention_type]`. Bảng dưới vẫn liệt kê "
                       "rủi ro riêng của MỌI loại (máy chỉ gợi ý, không bỏ dòng); phiếu đồng thuận chỉ chép rủi ro riêng "
                       "khi PI đã chốt. Mức nguy cơ/lộ trình IRB giữ mặc định an toàn của thử nghiệm can thiệp tới khi "
                       "PI chốt.")
    else:
        ung = ", ".join(LOAI_CAN_THIEP_RCT[ma] for ma in pl["ung_vien"]) if pl["ung_vien"] else "không khớp loại nào"
        ghi_chu = ("`[CẦN PI XÁC NHẬN loại can thiệp: ghi gate_params.G2.intervention_type]` — máy CHƯA xác định được "
                   f"loại can thiệp ({pl['nguon']}; ứng viên: {ung}). Bảng dưới liệt kê rủi ro riêng của từng loại để PI "
                   "chọn; phiếu đồng thuận chỉ chép rủi ro của loại đã chốt.")
    if pl["canh_bao"]:
        ghi_chu += f" ⚠ {pl['canh_bao']}."
    ra["_ghi_chu_can_thiep"] = ghi_chu
    ra["_loai_can_thiep"] = {"loai": loai, "nguon": pl["nguon"], "da_chot": pl["da_chot"],
                             "ung_vien": pl["ung_vien"]}
    return ra


# ════════════════════════════════════════════════════════════════════════════
# 2. TRA CLINICALTRIALS.GOV — PRIOR ART CHO HỒ SƠ ĐẠO ĐỨC
# ════════════════════════════════════════════════════════════════════════════
#
# ★ VÁ 2026-07-28 (hai lỗi cùng chỗ, đều đo được thật):
#
#   (1) TRUY VẤN SAI NGÔN NGỮ. Hàm cũ `search_clinicaltrials(topic, design_code)`
#       nhận `topic` TIẾNG VIỆT thô, cắt 4 từ dài rồi BÓC DẤU bằng regex (không
#       dịch) và gửi thẳng chuỗi đó lên `query.term`. Đề tài "Sự hài lòng của người
#       bệnh ngoại trú tại Khoa Khám bệnh" biến thành `"long nguoi benh ngoai"`
#       → totalCount = 0. Trong khi đó G0 ĐÃ tính truy vấn TIẾNG ANH và ĐÃ ghi sẵn
#       vào `G0_checkpoint.json → base_query`: `"outpatient patient satisfaction
#       hospital"` → totalCount = 1422, trong đó 241 hồ sơ đang tuyển (đo ngày
#       2026-07-28, API v2). G2 chỉ việc ĐỌC khóa đó thay vì tự bịa lại truy vấn.
#
#   (2) TRA THẤT BẠI = "KHÔNG CÓ NGHIÊN CỨU TRÙNG". Hàm cũ nuốt mọi lỗi
#       (timeout 10s/mất mạng/SSL) rồi `return []`, và `_ct_table([])` in đúng một
#       câu cho CẢ HAI trường hợp: "Không tìm thấy thử nghiệm tương tự /
#       ClinicalTrials.gov không truy cập được." Checkpoint thì ghi
#       `clinicaltrials_found: 0`. Hội đồng Đạo đức đọc thành "chưa ai làm" — một
#       khẳng định về prior art mà hệ thống KHÔNG có bằng chứng để đưa ra.
#
# Cả hai nay do `tools/trial_registry.py` xử lý (dùng chung với G0), theo hợp đồng
# 3 trạng thái: CHƯA TRA ĐƯỢC ≠ đã tra & 0 hồ sơ ≠ đã tra & có prior art.


def lookup_prior_art(base_query: str, max_results: int = 8) -> dict:
    """Tra prior art trên ClinicalTrials.gov bằng truy vấn TIẾNG ANH của G0.

    Trả về dict registry theo hợp đồng `trial_registry` (KHÔNG phải list) — nơi gọi
    bắt buộc phải phân biệt `checked=False` với `n_trials == 0`.
    """
    return TR.check_trial_registry(base_query, max_results=max_results)


def _ct_table(registry: Optional[dict]) -> str:
    """Khối prior art in vào hồ sơ G2 — phân biệt đủ 3 trạng thái."""
    return TR.format_prior_art_table(registry)


# ════════════════════════════════════════════════════════════════════════════
# 3. SINH TOÀN BỘ HỒ SƠ G2
# ════════════════════════════════════════════════════════════════════════════

def _risk_table(risks: list) -> str:
    rows = []
    for i, (risk, prob, severity, control) in enumerate(risks, 1):
        rows.append(f"| {i} | {risk} | {prob} | {severity} | {control} |")
    header  = "| # | Rủi ro tiềm tàng | Xác suất | Mức độ | Biện pháp giảm thiểu |\n"
    divider = "|---|-----------------|----------|--------|----------------------|\n"
    return header + divider + "\n".join(rows)


def _meta_or_blank(meta: Optional[dict], *path: str, blank: str = "[CẦN BỔ SUNG]") -> str:
    """Lấy giá trị đã có trong study_meta.json, không có thì trả nhãn chờ điền.

    THÊM 2026-07-31: trước đây G2 chỉ đọc G1/G3 checkpoint (thiết kế + cỡ mẫu),
    nên hồ sơ IRB để trống hàng loạt "[CẦN BỔ SUNG]" cho những thứ ĐÃ ĐƯỢC chốt
    và lưu ở study_meta.gate_params từ G0/G1: chủ nhiệm, dân số, mục tiêu, tiêu
    chí chọn/loại, nơi thực hiện. Bác sĩ phải gõ lại bằng tay những gì hệ thống
    đã biết, và mỗi lần gõ lại là một cơ hội sai lệch giữa đề cương và hồ sơ IRB.
    """
    if not meta:
        return blank
    cur: object = meta
    for key in path:
        if not isinstance(cur, dict):
            return blank
        cur = cur.get(key)
    if cur is None or cur == "" or cur == []:
        return blank
    if isinstance(cur, list):
        return "; ".join(str(x) for x in cur)
    return str(cur)



def _khoi_prospero(meta: Optional[dict]) -> str:
    """Phụ lục bản đăng ký PROSPERO (SR/MA) lấy từ PICO/đề cương ĐÃ CHỐT ở G0/G1 (16/11/2026).

    Trước đây khối này là khuôn tĩnh: hỏi lại câu hỏi/PICO/kết cục/nguồn tìm/thời gian đã chốt ở G0/G1 và để 4 ô mẫu
    chung («[topic in English]», «[RCT / Observational…]», «[RoB 2 / ROBINS-I…]», «[sẽ bổ sung sau]») ⇒ approve_gate từ
    chối ký G2 của MỌI đề tài SR/MA. Nay: lấy điều đã chốt; điều chưa có (tiêu đề tiếng Anh, họ tên đồng nghiên cứu,
    tài trợ, xung đột lợi ích) là ô [CẦN …] rõ ràng; công cụ đánh giá sai lệch suy từ loại nghiên cứu được đưa vào."""
    gp = ((meta or {}).get("gate_params") or {}) if isinstance(meta, dict) else {}
    g0 = gp.get("G0") if isinstance(gp.get("G0"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}

    def co(v: Any) -> bool:
        return bool(v) and not str(v).strip().upper().startswith(("[CẦN", "NONE"))

    def ds(v: Any, mac_dinh: str) -> str:
        if isinstance(v, (list, tuple)):
            v = "; ".join(str(x).strip() for x in v if co(x))
        return str(v).strip() if co(v) else mac_dinh

    po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), dict) else {}
    tieu_chi = g1.get("inclusion_criteria") if isinstance(g1.get("inclusion_criteria"), list) else []
    import quyet_dinh_da_chot as QD  # noqa: PLC0415 — cùng luật suy công cụ RoB với đề cương G10

    loai = next((str(x) for x in tieu_chi if re.search(r"thử nghiệm|ngẫu nhiên|\bRCT\b|thuần tập|bệnh chứng|"
                                                       r"quan sát|cắt ngang|chẩn đoán", str(x), re.I)), "")
    rob = QD.cong_cu_rob(tieu_chi) or "[CẦN — công cụ đánh giá nguy cơ sai lệch theo loại nghiên cứu được đưa vào]"
    ky = str(g1.get("study_period") or "")
    bat_dau, _, ket_thuc = ky.partition(" đến ")
    nguon = ds(g1.get("information_sources"), "PubMed, Cochrane CENTRAL, Embase, Web of Science, grey literature")
    # 17/11/2026: tiêu đề tiếng Anh khai MỘT lần ở G2 (title_en, hoặc icf_en.title) — không hỏi lại ở từng tài liệu
    g2 = gp.get("G2") if isinstance(gp.get("G2"), dict) else {}
    ten_en = next((str(x).strip() for x in (g2.get("title_en"), (g2.get("icf_en") or {}).get("title")) if co(x)), "")
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415 — kết cục phụ PI khai không phân tích thì không đăng ký

    phu = MT.ket_cuc_phu_dang_ky(g1.get("secondary_outcomes"), meta or {})
    return f"""
---

## PHỤ LỤC — BẢN ĐĂNG KÝ PROSPERO (SR/MA — bắt buộc)

> PROSPERO: https://www.crd.york.ac.uk/prospero/ | Đăng ký TRƯỚC khi bắt đầu tìm kiếm. Nội dung lấy từ PICO/đề cương
> đã chốt ở G0/G1; ô còn trống là thông tin chưa có trong hồ sơ.

```
PROSPERO Registration Draft
═══════════════════════════
Tiêu đề (tiếng Anh): {ten_en or "[CẦN — tiêu đề tiếng Anh của tổng quan]"}
Ngôn ngữ cung cấp: English

Review question: {ds(g1.get("research_question"), "[CẦN — từ PICO G0]")}
Searches: {nguon}
Types of study included: {loai or "[CẦN — loại nghiên cứu được đưa vào]"}
Population: {ds(g1.get("population") or g0.get("population"), "[CẦN — PICO P]")}
Intervention/Exposure: {ds(g1.get("intervention_or_exposure") or g0.get("intervention"), "[CẦN — PICO I/E]")}
Comparator: {ds(g1.get("comparator") or g0.get("comparison"), "[CẦN — PICO C]")}
Outcomes: Primary — {ds(po.get("name") or g0.get("primary_outcome"), "[CẦN — PICO O]")} | Secondary — \
{ds(phu, "[CẦN]")}
Risk of bias: {rob}
Reporting standard: PRISMA 2020
Start date: {bat_dau.strip() if co(bat_dau) else "[CẦN]"}
Expected completion: {ket_thuc.strip() if co(ket_thuc) else "[CẦN]"}
Co-investigators: [CẦN — họ tên đồng nghiên cứu (chỉ khai trên PROSPERO)]
Funding: [CẦN]
Conflicts of interest: [CẦN]
Link to protocol (pre-print): Chưa có — cập nhật trên PROSPERO khi đăng pre-print
```
"""

def _chu_thuong_dau(x: str) -> str:
    """Hạ chữ cái đầu (để lồng cụm đã chốt vào giữa câu) — giữ nguyên từ viết tắt (SMS, HbA1c…)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(str(x or "").strip().rstrip("."))


#: Bước 2 của phiếu đồng ý cho thử nghiệm KHÔNG ngẫu nhiên (08/12/2026) — tiếng Việt / tiếng Anh cùng nghĩa.
BUOC2_THU_NGHIEM_MOT_NHOM = ("Trả lời phỏng vấn ban đầu và được đo các chỉ số theo phiếu thu thập số liệu, sau đó nhận "
                             "can thiệp của nghiên cứu (mọi người tham gia đều nhận cùng một can thiệp — nghiên cứu "
                             "không có nhóm đối chứng).")
BUOC2_THU_NGHIEM_CO_NHOM_CHUNG = ("Trả lời phỏng vấn ban đầu và được đo các chỉ số theo phiếu thu thập số liệu, sau đó "
                                  "vào nhóm can thiệp hoặc nhóm đối chứng theo cách phân nhóm KHÔNG ngẫu nhiên đã nêu "
                                  "trong đề cương.")
STEP2_TRIAL_SINGLE_GROUP = ("Answer a baseline interview and have measurements taken using the case report form, then "
                            "receive the study intervention (all participants receive the same intervention — there is "
                            "no control group).")
STEP2_TRIAL_NONRANDOM_GROUPS = ("Answer a baseline interview and have measurements taken using the case report form, "
                                "then join the intervention group or the control group by the NON-random allocation "
                                "described in the protocol.")


def _mot_nhom(meta: Optional[dict]) -> bool:
    """Thử nghiệm một nhánh (không có nhóm đối chứng đồng thời) — theo biến thể thiết kế đã ghim ở G1."""
    import bien_the_thiet_ke as _BTTK  # noqa: PLC0415

    return _BTTK.ma_bien_the(meta) == "single_arm"


def _icf_tu_g1(meta: Optional[dict], design_code: str) -> Dict[str, str]:
    """Nội dung phiếu đồng ý suy THẲNG từ quyết định đã chốt ở G1 (16/11/2026, giả lập 15 kịch bản).

    Trước đây mục đích, các bước, tổng thời gian, số lần đến, tên nhóm, xác suất vào mỗi nhóm, làm mù và lựa chọn thay
    thế đều để ô [CẦN …] dù G1 đã chốt can thiệp/đối chứng, tỷ lệ ngẫu nhiên, làm mù và lịch theo dõi — PI phải gõ lại
    (và gõ lại là cơ hội lệch giữa đề cương với phiếu). Chỉ trả khoá khi G1 có giá trị THẬT (không phải ô [CẦN …]);
    khoá vắng ⇒ khuôn giữ ô cho PI. Lời cuối vẫn do chủ nhiệm và Hội đồng duyệt."""
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}

    def _that(v: Any) -> str:
        v = "; ".join(map(str, v)) if isinstance(v, list) else str(v or "")
        v = v.strip()
        return "" if (not v or "[CẦN" in v.upper() or v.upper().startswith("[TO BE")) else v

    ra: Dict[str, str] = {}
    can_thiep, doi_chung = _that(g1.get("intervention_or_exposure")), _that(g1.get("comparator"))
    ket_cuc = g1.get("primary_outcome")
    ket_cuc = _that(ket_cuc.get("name") if isinstance(ket_cuc, dict) else ket_cuc)
    muc_tieu = g1.get("objectives") or []
    muc_tieu = _that(muc_tieu[0] if isinstance(muc_tieu, list) and muc_tieu else muc_tieu)
    g3 = (((meta or {}).get("gate_params") or {}).get("G3") or {}) if isinstance(meta, dict) else {}
    gia_thuyet = str(g3.get("hypothesis_type") or "").lower()
    if design_code == "rct" and can_thiep and ket_cuc and doi_chung:
        if gia_thuyet in ("non_inferiority", "noninferiority", "equivalence"):
            # không kém hơn/tương đương: KHÔNG hứa «cải thiện» — câu hỏi là có giữ được hiệu quả như cách đang làm
            ra["muc_dich"] = (f"tìm hiểu xem {_chu_thuong_dau(can_thiep)} có cho {_chu_thuong_dau(ket_cuc)} "
                              f"không kém so với {_chu_thuong_dau(doi_chung)} hay không.")
        else:
            ra["muc_dich"] = (f"tìm hiểu xem {_chu_thuong_dau(can_thiep)} có giúp cải thiện "
                              f"{_chu_thuong_dau(ket_cuc)} hay không, so với {_chu_thuong_dau(doi_chung)}.")
    elif muc_tieu:
        ra["muc_dich"] = _chu_thuong_dau(muc_tieu) + "."
    lich = _that(g1.get("follow_up_schedule"))
    # Chỉ đếm «số lần đến» khi lịch là DANH SÁCH MỐC thời gian («Ban đầu, tháng 3 và tháng 6»); lịch viết thành câu
    # («theo dõi qua hồ sơ tới biến cố hoặc 3 năm», «một cuộc phỏng vấn») không phải các lần đến cơ sở y tế.
    moc = [x.strip() for x in re.split(r"[,;]|\s+và\s+", lich) if x.strip()]
    _MOC = re.compile(r"(?:thời điểm\s+)?(?:ban đầu|nền|lúc vào|(?:tuần|tháng|năm)(?: thứ)? \d+|\d+ (?:tuần|tháng|năm))",
                      re.IGNORECASE)
    if len(moc) >= 2 and all(_MOC.fullmatch(x) for x in moc):
        ra["so_lan_den"] = f"{len(moc)} lần ({_chu_thuong_dau(lich)})"
        ra["buoc_tai_kham"] = f"Quay lại tái khám và đo kết quả theo lịch: {_chu_thuong_dau(lich)}."
        thang = [int(x) for x in re.findall(r"(\d+)", " ".join(m for m in moc if "tháng" in m.lower()))]
        if thang:
            ra["tong_thoi_gian"] = f"khoảng {max(thang)} tháng"
    if design_code == "rct" and can_thiep and doi_chung:
        def _phang(x: str) -> str:  # ngoặc trong tên nhánh thành dấu phẩy — tránh ngoặc lồng ngoặc
            return re.sub(r"\s*\(([^()]*)\)", r", \1", _chu_thuong_dau(x))

        ra["nhom"] = f"nhóm can thiệp ({_phang(can_thiep)}) hoặc nhóm đối chứng ({_phang(doi_chung)})"
        ra["thay_the"] = _chu_thuong_dau(doi_chung)
        tl = re.search(r"(\d+)\s*:\s*(\d+)", _that(g1.get("randomisation")))
        if tl:
            a, b = int(tl.group(1)), int(tl.group(2))
            ra["xac_suat"] = ("1/2 (50%) mỗi nhóm" if a == b else
                              f"{a}/{a + b} vào nhóm can thiệp và {b}/{a + b} vào nhóm đối chứng")
        mu = _that(g1.get("blinding")).lower()
        if re.search(r"không (?:làm |được làm )?mù được|nhãn mở|open[- ]label|người tham gia không", mu):
            ra["biet_nhom"] = "sẽ biết anh/chị ở nhóm nào"
            if re.search(r"người đo|đánh giá|thống kê viên", mu):
                ra["biet_nhom"] += "; người đo kết quả và người phân tích số liệu thì không được biết"
        elif re.search(r"mù đôi|mù ba|double[- ]blind|triple[- ]blind", mu):
            ra["biet_nhom"] = "sẽ không biết anh/chị ở nhóm nào cho tới khi kết thúc nghiên cứu"
    # 08/12/2026: thử nghiệm KHÔNG ngẫu nhiên (một nhánh / bán thực nghiệm — ICMJE) cũng phải nói người tham gia nhận can
    # thiệp gì và vào nhóm thế nào (ICH E6(R3) 2.8.10); không có xác suất ngẫu nhiên nên không có mục 2b.
    tn_khong_nn = design_code != "rct" and la_thu_nghiem_g2(design_code, meta)
    # Lựa chọn thay thế (6b) KHÔNG chép nhánh chứng: nhánh chứng của thử nghiệm không ngẫu nhiên là một nhánh NGHIÊN CỨU
    # (vd «tuần chẵn»), không phải điều trị sẵn có ngoài nghiên cứu ⇒ để ô [CẦN] cho chủ nhiệm.
    mot_nhom = tn_khong_nn and _mot_nhom(meta)
    buoc2 = {
        "rct": "Trả lời phỏng vấn ban đầu và được đo các chỉ số theo phiếu thu thập số liệu, sau đó được phân nhóm "
               "ngẫu nhiên (mục 2b).",
        "cohort": "Trả lời phỏng vấn và được khám, đo các chỉ số theo phiếu thu thập số liệu ở lần đầu.",
        "cross_sectional": "Trả lời một lần bộ câu hỏi theo phiếu thu thập số liệu.",
        "case_control": "Trả lời phỏng vấn về tiền sử và cho phép nhóm nghiên cứu trích thông tin từ hồ sơ bệnh án.",
        "diagnostic": "Trả lời phỏng vấn và cho phép nhóm nghiên cứu trích kết quả xét nghiệm từ hồ sơ bệnh án.",
        "prediction": "Cho phép nhóm nghiên cứu trích thông tin từ hồ sơ bệnh án và theo dõi kết cục sau đó.",
        "qualitative": "Tham gia một buổi phỏng vấn sâu với nghiên cứu viên; buổi phỏng vấn chỉ được ghi âm khi "
                       "anh/chị đồng ý.",
    }.get(design_code)
    if tn_khong_nn:
        buoc2 = BUOC2_THU_NGHIEM_MOT_NHOM if mot_nhom else BUOC2_THU_NGHIEM_CO_NHOM_CHUNG
    if buoc2:
        ra["buoc_1"] = "Ký phiếu đồng ý này sau khi được giải thích đầy đủ và có thời gian đặt câu hỏi."
        ra["buoc_2"] = buoc2
        # 30/12/2026: phiếu của đề tài cắt ngang chỉ nói «trả lời bộ câu hỏi» trong khi đề cương đo huyết áp và xem hồ
        # sơ ⇒ nêu đúng cách thu thập đã chốt ở G1 (lời chủ nhiệm), cùng việc xử trí khi phát hiện bất thường.
        cach = _that(g1.get("data_collection_method")).rstrip(".")
        if cach and design_code != "qualitative":
            ra["buoc_2"] += f" Cách thu thập: {_chu_thuong_dau(cach)}."
        xu_tri = re.search(r"([^;.]*\bchuyển\b[^;.]*)", _that(g1.get("stopping_rescue_rules")))
        if xu_tri:
            ra["buoc_2"] += f" Khi phát hiện bất thường: {_chu_thuong_dau(xu_tri[1].strip())}."
    if design_code == "rct" and can_thiep and doi_chung:
        ra["buoc_3"] = (f"Nếu vào nhóm can thiệp: {_chu_thuong_dau(can_thiep).rstrip('.')}. Nếu vào nhóm đối chứng: "
                        f"{_chu_thuong_dau(doi_chung).rstrip('.')}.")
        if re.search(r"tin nhắn|\bsms\b|điện thoại|gọi", can_thiep, re.I):
            ra["buoc_3"] += (" Nhóm nghiên cứu lưu số điện thoại của anh/chị để liên hệ theo can thiệp này; số điện "
                             "thoại được bảo vệ như thông tin nhận dạng ở mục 5.")
    if design_code == "cross_sectional" and re.search(r"một lần", f"{lich} {_that(g1.get('data_collection_method'))}"):
        ra.setdefault("so_lan_den", "1 lần (lần khám khảo sát)")
    return ra


def _buoc_phong_van_hon_hop(meta: Optional[dict], en: bool = False) -> str:
    """Bước phỏng vấn sâu của đề tài HỖN HỢP (17/11/2026): chỉ một số người được mời, chỉ ghi âm khi đồng ý, từ chối
    phần phỏng vấn vẫn tiếp tục tham gia. Thời lượng lấy từ phương pháp thu thập đã chốt; rỗng khi đề tài không khai
    `gate_params.G1.mixed_methods`."""
    if not HH.khoi(meta):
        return ""
    dt = HH.dinh_tinh(meta)
    tl = re.search(r"(\d+\s*[–-]\s*\d+|\d+)\s*phút", str(dt.get("data_collection_method") or ""))
    if en:
        g2 = ((meta or {}).get("gate_params") or {}).get("G2") or {}
        rieng = str(((g2.get("icf_en") or {}) if isinstance(g2.get("icf_en"), dict) else {}).get("interview_step") or "")
        return rieng.strip() or (
            "Some participants will be invited to one additional in-depth interview"
            + (f" (about {tl.group(1).replace('–', '-')} minutes)" if tl else "")
            + ". The interview is audio-recorded only with your permission, and you may decline the interview and "
              "still take part in the study.")
    ht = str(dt.get("central_phenomenon") or "").strip().rstrip(".")
    return ("Một số anh/chị sẽ được mời tham gia thêm một buổi phỏng vấn sâu"
            + (f" khoảng {tl.group(1)} phút" if tl else "")
            + (f" về {_chu_thuong_dau(ht)}" if ht else "")
            + "; buổi phỏng vấn chỉ được ghi âm khi anh/chị đồng ý, và anh/chị có thể từ chối phần phỏng vấn mà vẫn "
              "tiếp tục tham gia nghiên cứu.")


#: Dòng rủi ro CHUNG viết cho Hội đồng ⇒ lời dành cho người tham gia (30/12/2026: phiếu từng in «Mã hóa AES-256», «quy
#: trình vi phạm 72h» và xếp «mất theo dõi ảnh hưởng kết cục», rủi ro của NGHIÊN CỨU, vào rủi ro của người bệnh).
_RUI_RO_LOI_THUONG = {
    "Rò rỉ thông tin cá nhân": "Phiếu nghiên cứu chỉ mang mã số; danh sách nối mã số với tên được giữ riêng, có khoá; "
                               "nếu thông tin bị lộ, anh/chị sẽ được báo",
    "Gánh nặng thời gian / bất tiện cho NTG": "Các lần hẹn được xếp trùng lần tái khám thường quy khi có thể; anh/chị "
                                              "dừng được bất cứ lúc nào",
}
_RUI_RO_CUA_NGHIEN_CUU = re.compile(r"^(?:Mất theo dõi|Recall bias|Mô hình dự báo sai lệch|Sai lệch trong tổng hợp)")


def rui_ro_cho_nguoi_tham_gia(risks: list) -> list:
    """Danh sách rủi ro in trong phiếu đồng ý: bỏ rủi ro của chính nghiên cứu, đổi dòng chung sang lời thường."""
    def _noi_voi_nguoi_doc(s: str) -> str:  # người tham gia không biết «NTG», «ICF» là gì
        s = re.sub(r"^NTG\b|(?<=\. )NTG\b", "Anh/chị", re.sub(r"\s*(?:/ bất tiện )?cho NTG$", "", str(s)))
        return re.sub(r"\bICF nói rõ\b", "Phiếu này nói rõ", s).replace("NTG", "anh/chị")

    return [(_noi_voi_nguoi_doc(r[0]), r[1], r[2], _noi_voi_nguoi_doc(_RUI_RO_LOI_THUONG.get(r[0], r[3])))
            for r in risks if not _RUI_RO_CUA_NGHIEN_CUU.match(str(r[0]))]


#: Bản tiếng Anh của tên rủi ro và biện pháp KHUÔN (31/12/2026: phiếu tiếng Anh từng in «Rò rỉ thông tin cá nhân (Rất thấp
#: probability / Trung bình severity)»). Khoá là lời đã đổi cho người tham gia (`rui_ro_cho_nguoi_tham_gia`); dòng do đề tài
#: tự viết không có ở đây thì giữ nguyên chữ của đề tài, máy không dịch câu tự do.
_RUI_RO_EN = {
    "Rò rỉ thông tin cá nhân": "Disclosure of personal information",
    "Gánh nặng thời gian": "Time burden",
    "Lấy mẫu máu / bổ sung ngoài chăm sóc thường quy": "Blood sampling or extra tests beyond routine care",
    "Gánh nặng bộ câu hỏi / phỏng vấn": "Burden of questionnaires or interviews",
    "Phát hiện bệnh không mong đợi trong theo dõi": "Unexpected findings during follow-up",
    "Lo lắng tâm lý từ việc hỏi bệnh sử nhạy cảm": "Distress from sensitive questions about medical history",
    "Rò rỉ thông tin từ bộ câu hỏi": "Disclosure of questionnaire data",
    "Xét nghiệm tham chiếu (reference standard) có thể xâm lấn": "The reference test may be invasive",
    "Rò rỉ kết quả xét nghiệm": "Disclosure of test results",
    "Trải nghiệm không thoải mái từ index test": "Discomfort from the test being evaluated",
    "Rò rỉ thông tin cá nhân từ dữ liệu quan sát/hồ sơ bệnh án": "Disclosure of personal information from medical records",
    "Rò rỉ thông tin cá nhân từ dữ liệu trích hồ sơ": "Disclosure of personal information extracted from records",
    "Gánh nặng cho người bệnh": "Burden on patients",
    "Rò rỉ thông tin từ bản ghi âm/bản gỡ băng phỏng vấn": "Disclosure of interview recordings or transcripts",
    "Khó chịu/lo lắng tâm lý khi thảo luận chủ đề nhạy cảm (bệnh tật, tuân thủ điều trị...)":
        "Discomfort or distress when discussing sensitive topics",
    "Gánh nặng thời gian phỏng vấn/nhóm tiêu điểm": "Time needed for interviews or focus groups",
    "Tác dụng phụ của thuốc/sản phẩm thử nghiệm": "Side effects of the study drug or product",
    "Biến chứng của thủ thuật/phẫu thuật (đau, chảy máu, nhiễm trùng)":
        "Complications of the procedure (pain, bleeding, infection)",
    "Trục trặc/hỏng thiết bị hoặc kết quả đo sai": "Device failure or wrong readings",
    "Khó chịu/kích ứng khi đeo hoặc dùng thiết bị": "Discomfort or irritation from wearing or using the device",
    "Nội dung tin nhắn/cuộc gọi bị người khác đọc (điện thoại dùng chung)":
        "Messages or calls seen by someone else (shared phone)",
    "Phiền hà, áp lực tâm lý do nhắc nhở/tư vấn lặp lại": "Annoyance or pressure from repeated reminders or advice",
    "Hiểu nhầm can thiệp thay cho chăm sóc thường quy": "Mistaking the intervention for usual care",
}
_BIEN_PHAP_EN = {
    "Phiếu nghiên cứu chỉ mang mã số; danh sách nối mã số với tên được giữ riêng, có khoá; nếu thông tin bị lộ, anh/chị sẽ "
    "được báo": "study forms carry only a code number; the list linking codes to names is kept separately and locked; you "
                "will be told if your information is disclosed",
    "Các lần hẹn được xếp trùng lần tái khám thường quy khi có thể; anh/chị dừng được bất cứ lúc nào":
        "study visits are combined with routine visits where possible; you may stop at any time",
    "Nhân viên được đào tạo; lấy cùng lịch xét nghiệm thường quy nếu có thể":
        "trained staff; samples are taken with routine tests where possible",
    "Bộ câu hỏi ngắn ≤ 20 phút; trả lời tự nguyện từng mục": "short questionnaire (20 minutes or less); you may skip any item",
    "Quy trình thông báo kết quả bất thường và chuyển điều trị phù hợp":
        "you will be told about abnormal results and referred for suitable care",
    "Nhân viên được đào tạo hỏi nhạy cảm; anh/chị có thể bỏ qua câu hỏi": "trained interviewers; you may skip any question",
    "Phiếu không ghi thông tin định danh; liên kết dữ liệu (nếu có) chỉ qua mã nghiên cứu":
        "the form carries no identifying information; any data linkage uses the study code only",
    "Bộ câu hỏi ngắn, trả lời một lần; dừng được bất cứ lúc nào": "short questionnaire answered once; you may stop at any time",
    "Đánh giá nguy cơ từng xét nghiệm; chỉ làm khi chỉ định lâm sàng độc lập":
        "the risk of each test is assessed; it is done only when clinically indicated",
    "Kết quả lưu mã hóa; chỉ bác sĩ điều trị biết kết quả thật":
        "results are stored in coded form; only the treating doctor knows the actual result",
    "Mô tả quy trình đầy đủ trong ICF; anh/chị có thể rút lui": "the procedure is fully described in this form; you may withdraw",
    "Khử định danh trước phân tích; bảng liên kết ID lưu riêng, khóa mật khẩu mạnh":
        "data are de-identified before analysis; the linking list is kept separately with a strong password",
    "Phiếu trích chỉ mang mã nghiên cứu, không ghi trường định danh; bảng nối mã lưu riêng, chỉ người được giao giữ bảng mở "
    "được": "extraction forms carry only the study code; the linking list is kept separately and opened only by its keeper",
    "Không tiếp xúc người bệnh; chỉ trích hồ sơ có sẵn": "no contact with patients; existing records only",
    "Khử định danh bản gỡ băng; xóa file âm thanh gốc sau khi gỡ băng theo lịch đã khai; lưu mã hóa":
        "transcripts are de-identified; audio files are deleted after transcription as scheduled; storage is encrypted",
    "Người phỏng vấn được đào tạo; anh/chị có thể dừng/bỏ qua câu hỏi/rút lui bất kỳ lúc nào":
        "trained interviewers; you may pause, skip questions or withdraw at any time",
    "Thời lượng hợp lý (thường ≤ 60–90 phút); lịch hẹn linh hoạt theo anh/chị":
        "reasonable length (usually 60 to 90 minutes or less); appointments fit your schedule",
    "Giám sát chặt AE/SAE; dừng nghiên cứu nếu xuất hiện SAE nghiêm trọng; DSMB/DMC giám sát":
        "adverse events are closely monitored; the study stops if serious safety problems appear; an independent data "
        "monitoring committee oversees safety",
    "Người thực hiện đủ năng lực; quy trình vô khuẩn; theo dõi sau thủ thuật; báo cáo AE/SAE":
        "qualified operators; sterile technique; monitoring after the procedure; adverse events are reported",
    "Thiết bị đã được cấp phép/kiểm định; hướng dẫn sử dụng; kênh báo sự cố thiết bị":
        "the device is licensed and calibrated; you will be shown how to use it and how to report a fault",
    "Hướng dẫn cách dùng; anh/chị được ngừng dùng bất cứ lúc nào; kiểm tra ở lần tái khám":
        "you will be shown how to use it; you may stop using it at any time; it is checked at follow-up visits",
    "Nội dung không ghi tên bệnh/chẩn đoán; ngừng nhận được bất cứ lúc nào":
        "messages do not name your illness or diagnosis; you may stop receiving them at any time",
    "Ngừng nhận được bất cứ lúc nào; có đầu mối liên hệ khi thấy phiền":
        "you may stop receiving them at any time; a contact person is available",
    "Phiếu này nói rõ anh/chị vẫn được khám, điều trị, tái khám theo chuẩn; không tự ý đổi hay ngừng thuốc đang dùng":
        "you will still receive standard examinations, treatment and follow-up; do not change or stop your medicines on your "
        "own",
}
_MUC_EN = {"Rất thấp": "very low", "Thấp": "low", "Trung bình": "moderate", "Cao": "high", "Nhẹ": "mild", "Nặng": "severe",
           "Không đáng kể": "negligible", "Không có": "none"}


def _rui_ro_en(r: tuple) -> Optional[tuple]:
    """(tên, xác suất, mức độ, biện pháp) bằng tiếng Anh của một dòng khuôn; thiếu bất kỳ phần nào ⇒ None."""
    muc = ["–".join(_MUC_EN.get(x, "") for x in str(v).split("–")) for v in r[1:3]]
    ten, bp = _RUI_RO_EN.get(str(r[0])), _BIEN_PHAP_EN.get(str(r[3]))
    return (ten, *muc, bp) if ten and bp and all(m and not re.search(r"^–|–$|––", m) for m in muc) else None


def _dong_rui_ro(risks: list, en: bool = False) -> str:
    """Dòng rủi ro của phiếu đồng ý — ngắt dòng theo TỪ (trước đây cắt cứng 80 ký tự ⇒ «quy trình vi» giữa chữ)."""
    import textwrap  # noqa: PLC0415

    ra = []
    for r in risks:
        if en:
            r = _rui_ro_en(r) or r
        dau = (f"• {r[0]} ({r[1]} probability, {r[2]} severity): " if en else f"• {r[0]}: {r[2]} → ")
        dong = dau + str(r[3])
        if "[" in dong:  # ô [CẦN …] phải nằm trọn một dòng — bộ đếm ô trống G2 đọc theo dòng
            ra.append(dong)
            continue
        ra.extend(textwrap.wrap(dong, width=96, subsequent_indent="     ", break_long_words=False) or [dau])
    return "\n   ".join(ra)


_MOC_EN = ((r"\bban đầu\b|\bnền\b|\blúc vào\b", "baseline"), (r"\btháng(?: thứ)?\s*(\d+)", r"month \1"),
           (r"\btuần(?: thứ)?\s*(\d+)", r"week \1"), (r"\bnăm(?: thứ)?\s*(\d+)", r"year \1"), (r"\s+và\s+", " and "))


def _lich_en(lich: str) -> str:
    """Lịch theo dõi dạng danh sách mốc → tiếng Anh bằng bảng từ cố định (không dịch máy câu tự do)."""
    s = str(lich or "").strip().rstrip(".")
    for mau, thay_the in _MOC_EN:
        s = re.sub(mau, thay_the, s, flags=re.IGNORECASE)
    return s


def _icf_en(meta: Optional[dict], design_code: str, n_display: str) -> Dict[str, str]:
    """Nội dung ICF TIẾNG ANH (17/11/2026): phần SUY ĐƯỢC không cần dịch (tên chủ nhiệm, số người tham gia, xác suất vào
    nhóm, lịch/tổng thời gian/số lần đến bằng bảng từ cố định, làm mù, bước chuẩn theo thiết kế, «no external
    funding») + phần CHỮ TỰ DO lấy từ `gate_params.G2.icf_en` (bản dịch do chủ nhiệm hoặc agent `hieu-dinh-song-ngu`
    soạn — máy KHÔNG dịch máy câu tiếng Việt). Khoá vắng ⇒ khuôn giữ ô [TO BE COMPLETED]."""
    gp = ((meta or {}).get("gate_params") or {}) if isinstance(meta, dict) else {}
    g1, g2 = gp.get("G1") or {}, gp.get("G2") or {}
    adm = ((meta or {}).get("administrative") or {}) if isinstance(meta, dict) else {}
    en = {k: str(v).strip() for k, v in (g2.get("icf_en") or {}).items()
          if isinstance(v, (str, int, float)) and str(v).strip() and "[" not in str(v)}
    vi = _icf_tu_g1(meta, design_code)
    ra: Dict[str, str] = dict(en)
    if str(adm.get("principal_investigator") or "").strip() and "[" not in str(adm.get("principal_investigator")):
        ra.setdefault("pi", str(adm["principal_investigator"]).strip())
    if n_display and str(n_display).isdigit():
        # 23/11/2026: phiếu TIẾNG ANH nhóm nghìn kiểu Anh («about 25,462»), không để dãy số trần (K11)
        ra.setdefault("participants", f"about {int(n_display):,}")
    if str(adm.get("sponsor") or "").strip().lower() in ("không có tài trợ bên ngoài", "không có tài trợ ngoài",
                                                         "no external funding"):
        ra.setdefault("funding", "no external funding")
    tl = re.search(r"(\d+)\s*:\s*(\d+)", str(g1.get("randomisation") or ""))
    if design_code == "rct" and tl:
        a, b = int(tl.group(1)), int(tl.group(2))
        ra.setdefault("probability", "1 in 2 (50%) for each group" if a == b else
                      f"{a} in {a + b} for the intervention group and {b} in {a + b} for the control group")
    if (vi.get("so_lan_den") or "").startswith("1 lần"):
        ra.setdefault("visits", "1 visit (the study visit)")
    elif vi.get("so_lan_den"):
        lich = _lich_en(str(g1.get("follow_up_schedule") or ""))
        n_lan = vi["so_lan_den"].split(" ", 1)[0]
        ra.setdefault("visits", f"{n_lan} visits ({lich})")
        ra.setdefault("follow_up_step", f"Return for follow-up visits and outcome measurements at: {lich}.")
    if vi.get("tong_thoi_gian"):
        ra.setdefault("time", "about " + re.sub(r"khoảng\s*(\d+)\s*tháng", r"\1 months", vi["tong_thoi_gian"]))
    if vi.get("biet_nhom"):
        ra.setdefault("blinding", "will know your group; the people measuring outcomes and analysing the data will "
                                  "not" if vi["biet_nhom"].startswith("sẽ biết") else
                      "will not know your group until the end of the study")
    buoc2 = {
        "rct": "Answer a baseline interview and have measurements taken using the case report form, then be "
               "randomly assigned to a group (section 2b).",
        "cohort": "Answer an interview and have examinations and measurements taken using the case report form at the "
                  "first visit.",
        "cross_sectional": "Answer the questionnaire once" + (
            ", and have the study measurements taken at the same visit." if re.search(
                r"\bđo\b|khám", str(g1.get("data_collection_method") or ""), re.I) else "."),
        "case_control": "Answer an interview about your medical history and allow the study team to extract "
                        "information from your medical records.",
        "diagnostic": "Answer an interview and allow the study team to extract test results from your medical records.",
        "prediction": "Allow the study team to extract information from your medical records and follow your outcomes.",
        "qualitative": "Take part in one in-depth interview with a researcher; the interview is audio-recorded only "
                       "with your agreement.",
    }.get(design_code)
    if design_code != "rct" and la_thu_nghiem_g2(design_code, meta):
        buoc2 = STEP2_TRIAL_SINGLE_GROUP if _mot_nhom(meta) else STEP2_TRIAL_NONRANDOM_GROUPS
    if buoc2:
        ra.setdefault("step1", "Sign this consent form after a full explanation and time to ask questions.")
        ra.setdefault("step2", buoc2)
    return ra


def icf_chia_se_du_lieu(meta: Optional[dict]) -> tuple:
    """(câu tiếng Việt, câu tiếng Anh) hỏi riêng việc dùng lại dữ liệu đã khử nhận dạng; rỗng khi chủ nhiệm chưa chọn in.

    30/12/2026: nhiều tạp chí đòi tuyên bố chia sẻ dữ liệu, mà phiếu không hỏi trước thì về sau không chia sẻ được. Chỉ
    in khi `gate_params.G2.chia_se_du_lieu.hoi_trong_phieu` = true: phiếu đã duyệt không tự đổi. Khai ở G2 chứ không ở
    CONG_BO, vì lời hứa với người tham gia đổi thì dấu của hồ sơ G2 phải đổi theo. Câu chữ do Hội đồng duyệt."""
    g2 = ((meta or {}).get("gate_params") or {}).get("G2") if isinstance(meta, dict) else None
    cs = g2.get("chia_se_du_lieu") if isinstance(g2, dict) else None
    if not isinstance(cs, dict) or cs.get("hoi_trong_phieu") is not True:
        return "", ""

    def o(k: str, nhan: str, mau: str) -> str:
        return (str(cs.get(k) or "").strip().rstrip(".") or f"[{nhan} — {mau}]")
    # ba ô này là lời hứa với người tham gia: chủ nhiệm chưa khai thì để ô chờ điền, máy không hứa thay
    vi = {k: o(k, "CẦN BỔ SUNG", mau) for k, mau in (
        ("cho_ai", "ai được dùng, theo điều kiện nào; ví dụ: nghiên cứu đã được Hội đồng Đạo đức chấp thuận"),
        ("luu_o_dau", "kho lưu và người quản lý"), ("bao_lau", "thời gian lưu"))}
    en = {k: o(k + "_en", "TO BE COMPLETED", mau) for k, mau in (
        ("cho_ai", "who may use the data and under what conditions"),
        ("luu_o_dau", "repository and data custodian"), ("bao_lau", "retention period"))}
    dg = meta.get("data_governance")  # type: ignore[union-attr]
    lech = isinstance(dg, dict) and dg.get("sharing_choice") == "khong"
    vi["lech"] = "\n   [CẦN SỬA — Tài liệu 6 đang chọn «không chia sẻ», trái với câu hỏi này]" if lech else ""
    en["lech"] = "\n   [TO BE CORRECTED — Document 6 currently says data will not be shared]" if lech else ""
    return (f"""

   DÙNG LẠI DỮ LIỆU ĐÃ BỎ THÔNG TIN NHẬN DẠNG{vi['lech']}
   Đây là câu hỏi riêng: anh/chị không đồng ý thì vẫn tham gia nghiên cứu này
   như thường. Sau nghiên cứu, dữ liệu đã bỏ thông tin nhận dạng có thể được
   chia sẻ cho nghiên cứu khác.
   - Ai được dùng: {vi['cho_ai']}.
   - Lưu ở đâu: {vi['luu_o_dau']}.
   - Lưu bao lâu: {vi['bao_lau']}.
   - Dù đã bỏ thông tin nhận dạng, vẫn còn một khả năng nhỏ nhận ra anh/chị.
   - Anh/chị đổi ý được chừng nào dữ liệu chưa chia sẻ và chúng tôi còn tìm
     lại được phần của anh/chị. Phần đã chia sẻ thì không lấy lại được, kể cả
     khi anh/chị rút lui khỏi nghiên cứu.
   ☐ Tôi đồng ý      ☐ Tôi không đồng ý""", f"""

   REUSE OF DE-IDENTIFIED DATA{en['lech']}
   This is a separate question: if you do not agree, you can still take part in this study.
   After the study, de-identified data may be shared for other research.
   - Who may use the data: {en['cho_ai']}.
   - Where the data are kept: {en['luu_o_dau']}.
   - How long the data are kept: {en['bao_lau']}.
   - Although identifying information is removed, a small chance of re-identification remains.
   - You may change your mind as long as the data have not been shared and we can still find
     your part. Data already shared cannot be taken back, even if you withdraw from the study.
   ☐ I agree      ☐ I do not agree""")


def _icf_en_cho_khoi(meta: Optional[dict], design_code: str) -> Dict[str, str]:
    """Khoá dùng cho các khối en_* (1b/2b/4b/4c/5b/6b–6h): _icf_en + câu ghép sẵn (chủ nhiệm + đơn vị, nhóm, làm mù)."""
    e = _icf_en(meta, design_code, "")
    if e.get("pi"):
        e.setdefault("pi_line", e["pi"] + (f", {e['pi_qualifications']}" if e.get("pi_qualifications") else "")
                     + (f", {e['institution']}" if e.get("institution") else ""))
    if e.get("intervention") and e.get("comparator"):
        e.setdefault("arms", f"the intervention group ({e['intervention']}) or the control group ({e['comparator']})")
    if e.get("blinding"):
        e.setdefault("blinding_choice", e["blinding"].split(";")[0].replace("will know your group", "will")
                     .replace("will not know your group until the end of the study", "will not"))
    return e


def generate_g2_full_package(
    topic: str, study_name: str, design_code: str, design_primary: str,
    reporting_std: str, n_sr: int, n_rct: int, evidence_level: str,
    registry: Optional[dict], risk: dict, run_date: str, n_adjusted: int = 0,
    specialist_modules: Optional[list] = None, meta: Optional[dict] = None,
    quy_trinh: Optional[list] = None, bao_ve: Optional["HSG.BaoVe"] = None,
) -> str:
    """Sinh toàn bộ hồ sơ G2 — 8 tài liệu + 24 mục WHO TRDS 1.3.1.

    `registry` là kết quả `lookup_prior_art()` (dict theo hợp đồng
    `trial_registry`), KHÔNG còn là list thử nghiệm như trước 2026-07-28: một list
    rỗng không nói được hệ đã tra hay chưa tra được. `None` = chưa tra.

    22/11/2026 (tính tái lập): văn bản đã soạn và dữ kiện nguyên văn đọc từ study_meta (`tools/ho_so_g2_da_soan.py`)
    được đặt bằng MÃ GIỮ CHỖ. Truyền `bao_ve` (main làm vậy) ⇒ trả văn bản còn mã, người gọi chuẩn hoá văn phong rồi
    `bao_ve.chen(...)`; không truyền ⇒ hàm tự thay mã trước khi trả (văn bản không qua chuẩn hoá).
    """
    _tu_chen = bao_ve is None
    bv = HSG.BaoVe() if bao_ve is None else bao_ve
    _ds = HSG.khoi_da_soan(meta)

    def _nv(x: str) -> str:
        """Dữ kiện nguyên văn (không phải ô chờ điền) ⇒ mã giữ chỗ; ô chờ điền giữ nguyên để bộ đếm ô trống thấy."""
        return bv.nguyen_van(x) if x and not x.lstrip().startswith("[") else x
    # 15/11/2026: TÊN ĐỀ TÀI in trên hồ sơ = tên chính thức (study_meta.title), không phải chuỗi chủ đề G0 hay MÃ đề tài
    # (tools/ten_de_tai.py); chưa khai tên ⇒ chuỗi chủ đề như cũ.
    ten_dt = TDT.ten_chinh_thuc(meta, topic)
    risk = ap_loi_ich_theo_muc_tieu(risk, design_code, meta)  # gọi trực tiếp cũng đúng (không qua main)

    specialist_modules = specialist_modules or []

    # Dữ liệu đã chốt ở G0/G1 — điền thẳng vào hồ sơ thay vì bắt gõ lại.
    _pi        = _meta_or_blank(meta, "administrative", "principal_investigator")
    _pi_title  = _meta_or_blank(meta, "administrative", "pi_title")
    _pi_unit   = _meta_or_blank(meta, "administrative", "pi_unit")
    # 17/11/2026: số điện thoại/email là PII liên lạc — không đưa vào hồ sơ trong git (doctrine G10: dòng để PI điền tay
    # trên bản in). Chưa khai ⇒ dòng gạch điền tay (g2_quality_gate che như chỗ ký), không phải ô [CẦN] hỏi đi hỏi lại.
    _pi_phone  = _meta_or_blank(meta, "administrative", "pi_phone", blank="_______________")
    _pi_email  = _meta_or_blank(meta, "administrative", "pi_email", blank="_______________")
    _irb_name  = _meta_or_blank(meta, "administrative", "irb_name", blank="[TÊN ĐƠN VỊ — CẦN BỔ SUNG]")
    _sponsor   = _meta_or_blank(meta, "administrative", "sponsor",
                                blank='[CẦN BỔ SUNG / "Không có tài trợ bên ngoài"]')
    # 22/11/2026 (hội đồng đề tài): xung đột lợi ích theo hồ sơ, kế hoạch quản lý, tài trợ, người giữ dữ liệu, phân quyền
    # và người giám sát ĐỌC TỪ study_meta (tools/xung_dot_loi_ich.py) — trước đây chỉ là chữ vá trên văn bản, sinh lại
    # là mất. Quan hệ cá nhân (Tài liệu 8 mục A, B) người ký tự khai: không bao giờ tích sẵn.
    _coi = XDLI.doc(meta)
    _ngay_pb, _ngay_pb_vn = HSG.ngay_phien_ban(meta, run_date)
    _gtr = (lambda *k: HSG.gia_tri(meta, "gate_params", "G2", *k))  # noqa: E731
    _tap_chi = _gtr("tap_chi_du_kien")
    _g2_dk = (((meta or {}).get("gate_params") or {}).get("G2") or {}) if isinstance(meta, dict) else {}
    _ai = _g2_dk.get("ai") if isinstance(_g2_dk.get("ai"), dict) else {}
    _dg = (meta or {}).get("data_governance") if isinstance((meta or {}).get("data_governance"), dict) else {}
    _population = _meta_or_blank(meta, "gate_params", "G0", "population",
                                 blank="[CẦN BỔ SUNG — từ PICO P]")
    _setting    = _meta_or_blank(meta, "gate_params", "G1", "setting",
                                 blank="[CẦN — Đơn vị/bệnh viện]")
    _incl       = _meta_or_blank(meta, "gate_params", "G1", "inclusion_criteria",
                                 blank="[CẦN — từ PICO P, G0]")
    _excl       = _meta_or_blank(meta, "gate_params", "G1", "exclusion_criteria",
                                 blank="[CẦN — từ G1 SAP §1]")
    _objectives = (meta or {}).get("gate_params", {}).get("G1", {}).get("objectives") or []
    # 16/11/2026 (giả lập 15 kịch bản: hai ô G2 hỏi lại điều G1 ĐÃ CHỐT ở MỌI đề tài) — thời gian nghiên cứu và khoảng
    # trống/lý do nghiên cứu tại Việt Nam lấy từ G1; vắng mới để ô [CẦN …] cho PI.
    _study_period = _meta_or_blank(meta, "gate_params", "G1", "study_period",
                                   blank=f"[CẦN — từ ___/___/{_YEAR} đến ___/___/____]")
    _gap_vn = _meta_or_blank(meta, "gate_params", "G1", "knowledge_gap",
                             blank="[CẦN BỔ SUNG: lý do cần nghiên cứu thêm tại bối cảnh Việt Nam]")
    # 20/11/2026 (kiểm toàn hệ nghiên cứu, BTM): tóm tắt TL2 chỉ có hai ô {_obj1}/{_obj2} ⇒ đề tài 3 mục tiêu mất MT3
    # trong hồ sơ trình Hội đồng, kể cả khi sinh lại. Nay liệt kê ĐỦ mục tiêu G1 đã chốt, NGUYÊN VĂN; vắng thì giữ hai ô.
    _muc_tieu_ds = [" ".join(str(o).split()) for o in _objectives if str(o).strip()]
    _khoi_muc_tieu = ("\n".join(f"   2.{i} {o}" for i, o in enumerate(_muc_tieu_ds, 1)) if _muc_tieu_ds else
                      "   2.1 [CẦN — Mục tiêu 1, từ PICO G0]\n   2.2 [CẦN — Mục tiêu 2 nếu có]")
    # 16/11/2026: câu «Nghiên cứu do [đơn vị] thực hiện … tại [nơi thực hiện]» của ICF lấy đơn vị/nơi thực hiện ĐÃ CHỐT
    # (administrative.pi_unit, G1.setting) — trước là ô mẫu chung không nhãn, PI phải gõ lại điều G1 đã có.
    # 22/11/2026: «Nghiên cứu do [đơn vị] thực hiện» là ĐƠN VỊ CHỦ TRÌ (`administrative.don_vi_chu_tri`); vắng thì đơn vị
    # công tác của chủ nhiệm (`pi_unit`) như cũ.
    _don_vi_chu_tri = _meta_or_blank(meta, "administrative", "don_vi_chu_tri", blank=_pi_unit)
    _don_vi_icf = (f"Nghiên cứu do {_don_vi_chu_tri} thực hiện tại {_setting}" if not _don_vi_chu_tri.startswith("[")
                   else f"Nghiên cứu được thực hiện tại {_setting}")
    risk_table_str = _risk_table(risk["risks"])
    # K9 (14/11/2026): phiếu đồng thuận (tài liệu cho NGƯỜI BỆNH) dùng danh sách riêng — khi loại can thiệp RCT chưa rõ,
    # không chép danh mục chọn (gồm rủi ro lấy máu/thuốc) vào ICF; ghi chú loại can thiệp in ngay dưới Bảng rủi ro.
    _risks_icf = rui_ro_cho_nguoi_tham_gia(risk.get("risks_icf") or risk["risks"])
    _icf = _icf_tu_g1(meta, design_code)
    _ien = _icf_en(meta, design_code, str(n_adjusted) if n_adjusted and n_adjusted > 0 else "")
    _gp2 = (((meta or {}).get("gate_params") or {}).get("G2") or {}) if isinstance(meta, dict) else {}
    icf_chia_se, en_chia_se = icf_chia_se_du_lieu(meta)
    # 16/11/2026: sơ đồ tiến trình đã chốt ở G1 (study_schema_timeline) là «quy trình» của bản tóm tắt cho Hội đồng.
    _quy_trinh_g1 = _meta_or_blank(meta, "gate_params", "G1", "study_schema_timeline", blank="")
    _quy_trinh_g1 = "" if "[CẦN" in _quy_trinh_g1.upper() else _quy_trinh_g1
    # 30/12/2026: thử nghiệm có mục 6g trả lời riêng việc này ⇒ mục 6 trỏ tới đó, không hỏi lại bằng hai ô trái nhau
    _rut_lui = ("   ✅ Nếu rút lui, dữ liệu đã thu thập được xử lý như nêu ở mục 6g" if la_thu_nghiem_g2(design_code, meta)
                else f"   ✅ Nếu rút lui, dữ liệu đã thu thập {_nv(_gtr('du_lieu_khi_rut_lui'))}"
                if _gtr("du_lieu_khi_rut_lui") else
                "   ✅ Nếu rút lui, dữ liệu đã thu thập: ☐ sẽ bị xóa ☐ vẫn được dùng ở dạng đã ẩn danh\n"
                "      [CẦN XÁC NHẬN]")
    _rui_ro_vi, _rui_ro_en = _dong_rui_ro(_risks_icf), _dong_rui_ro(_risks_icf, en=True)
    ghi_chu_can_thiep = f"\n\n{risk['_ghi_chu_can_thiep']}" if risk.get("_ghi_chu_can_thiep") else ""
    ct_table_str   = _ct_table(registry)

    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện MEDIUM):
    # thêm dòng rủi ro/đồng thuận riêng khi đề tài có cấu phần economic/
    # qualitative BỔ SUNG (specialist_modules từ G1) — khớp cách G7/G8/G9 đã
    # nối phụ lục CHEERS/COREQ cho cùng tín hiệu này.
    specialist_risk_note = ""
    if "economic" in specialist_modules and design_code != "economic":
        specialist_risk_note += (
            "\n\n**⚠️ Cấu phần KINH TẾ Y TẾ bổ sung** (specialist_modules "
            "phát hiện ở G1): đề tài có thu thập thêm dữ liệu chi phí/khả "
            "năng chi trả (vd bảng câu hỏi chi phí túi tiền, EQ-5D) — cần bổ "
            "sung vào ICF mục 2 (Quy trình) + mục 3 (Rủi ro): thời gian trả "
            "lời thêm, khả năng câu hỏi về thu nhập/chi phí gây khó chịu; "
            "và vào DMP: nguồn đơn giá dùng, có PII tài chính không.")
    if "qualitative" in specialist_modules and design_code != "qualitative":
        specialist_risk_note += (
            "\n\n**⚠️ Cấu phần ĐỊNH TÍNH/PHỎNG VẤN bổ sung** (specialist_modules "
            "phát hiện ở G1): đề tài có phỏng vấn sâu/nhóm tiêu điểm bổ sung "
            "— cần bổ sung vào ICF mục 2+3: có ghi âm không (nêu rõ trong "
            "đồng thuận, không ngầm định), thời lượng phỏng vấn, quyền từ "
            "chối trả lời từng câu; và vào DMP: nơi lưu bản ghi âm/gỡ băng, "
            "thời hạn hủy sau khi mã hóa/phân tích xong.")
    # SỬA 2026-07-17 (bình duyệt agent `dao-duc-dang-ky` cho đề tài hài lòng
    # bệnh nhân C1a phát hiện thật): dòng "irb_required" cũ tự tính RIÊNG,
    # KHÔNG dùng risk["registration"] (nguồn đã vá đúng Helsinki §35 ở
    # RISK_PROFILES) — bảng TỔNG QUAN G2 vẫn in "KHUYẾN KHÍCH" trơn cho MỌI
    # thiết kế không phải rct, mâu thuẫn thẳng với mục ĐĂNG KÝ NGHIÊN CỨU chi
    # tiết cùng tài liệu (đã đúng điều kiện BẮT BUỘC/TÙY CHỌN theo tiến
    # cứu/hồi cứu). Cùng loại bug "sửa 1 nơi, quên nơi khác đọc cùng khái
    # niệm" đã gặp nhiều lần trong dự án — nay dùng CHUNG risk["registration"].
    # SỬA (tự động hóa thêm — G2 và G3 chạy song song theo thiết kế, nhưng
    # nếu bác sĩ đã chạy G3 TRƯỚC G2, N thật đã có sẵn — không cần để cứng
    # [CẦN] trong khi dữ liệu đã có trong tay): hiển thị N thật nếu đã có,
    # nếu chưa vẫn giữ nguyên placeholder [CẦN] như cũ.
    # 23/11/2026 (K11): văn bản tiếng Việt in N nhóm nghìn kiểu Việt («25.462»); bản đăng ký JSON giữ số nguyên
    n_display = QDSK.viet_so(n_adjusted) if n_adjusted and n_adjusted > 0 else "[CẦN — chờ kết quả G3]"
    n_display_inline = QDSK.viet_so(n_adjusted) if n_adjusted and n_adjusted > 0 else "[CẦN — từ G3]"
    # 11/12/2026 (YC-06, trọn vòng tổng quan phạm vi): biến thể KHÔNG tính cỡ mẫu (sổ biến thể — một nguồn với G3/G4/G7)
    # ⇒ nói thẳng lý do; ô «[CẦN — chờ kết quả G3]» từng hỏi điều G3 đã chốt là không có, hai lần trong cùng gói
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    _ly_kcm = BTTK.ly_do_khong_co_mau(meta)
    if _ly_kcm and not (n_adjusted and n_adjusted > 0):
        n_display = n_display_inline = "Không áp dụng — " + _ly_kcm.split("—", 1)[-1].strip()

    # SỬA 2026-07-17 (bình duyệt agent `dao-duc-dang-ky` cho đề tài hài lòng
    # bệnh nhân C1a phát hiện thật): ICF trước đây LUÔN in sẵn "Bước 3: ví dụ
    # lấy 5 mL máu tĩnh mạch" + "Bước 4: tái khám sau 3-6 tháng" + "lợi ích:
    # tiếp cận thuốc/can thiệp mới" cho MỌI thiết kế — kể cả khảo sát cắt
    # ngang một lần không xâm lấn, không can thiệp. Nguy cơ thật: bác sĩ chỉ
    # điền vào chỗ trống theo mẫu mà quên XÓA HẲN các dòng không áp dụng,
    # khiến ICF cuối cùng ngụ ý sai bản chất nghiên cứu (có lấy máu/tái khám/
    # biến cố y khoa) — đúng loại lỗi hội đồng đạo đức thật rất hay bắt và
    # trả hồ sơ về. Chỉ hiện các dòng này cho thiết kế THẬT SỰ có thể có lấy
    # mẫu sinh học/theo dõi nhiều lần (rct, cohort) — designs khác (khảo sát/
    # hồi cứu một lần) dùng mẫu 2 bước đơn giản.
    # VÁ 04/10/2026 (soát từng cổng, G2-10 / QĐ-5): nghiên cứu CHẨN ĐOÁN (và mô hình tiên lượng TUYỂN MỚI tiến cứu)
    # thường có thủ thuật/mẫu sinh học cho xét nghiệm đang đánh giá hoặc tiêu chuẩn tham chiếu — trước đây ICF của chúng
    # dùng mẫu 2 bước «không có thủ thuật thêm», ngụ ý sai bản chất nghiên cứu. Máy chỉ chèn khung [CẦN … XÓA nếu
    # không áp dụng]; lời cuối do chủ nhiệm và Hội đồng quyết định.
    _g2_meta_icf = ((meta or {}).get("gate_params") or {}).get("G2") or {} if isinstance(meta, dict) else {}
    _tuyen_moi = str((_g2_meta_icf or {}).get("recruitment_mode") or "").upper() == "PROSPECTIVE_NEW_PARTICIPANTS"
    # 08/12/2026: `_tn` = thử nghiệm theo ICMJE (RCT hoặc biến thể can thiệp) — cùng hàm với bộ chấm G2.
    _tn = la_thu_nghiem_g2(design_code, meta)
    co_thu_thuat = (design_code in ("rct", "cohort", "diagnostic") or (design_code == "prediction" and _tuyen_moi)
                    or _tn)
    _icf_buoc4 = _icf_tu_g1(meta, design_code).get("buoc_tai_kham")
    if design_code == "diagnostic":
        icf_extra_steps = (
            "   ☐ Bước 3: [CẦN — xét nghiệm/kỹ thuật chẩn đoán đang đánh giá (index test): mô tả cách làm, "
            "thời gian, có lấy mẫu máu/mô hay không]\n"
            "   ☐ Bước 4: [CẦN — tiêu chuẩn tham chiếu (reference standard), vd sinh thiết/chụp chuẩn/theo dõi "
            "lâm sàng — XÓA dòng này nếu chỉ dùng kết quả thường quy có sẵn]\n"
        )
        icf_benefit_direct = (
            "[CẦN — ví dụ: được làm thêm xét nghiệm chẩn đoán và được báo kết quả theo quy trình của đơn vị; "
            "KHÔNG hứa lợi ích chẩn đoán khi xét nghiệm đang đánh giá chưa được kiểm định]"
        )
    elif co_thu_thuat:
        # 30/12/2026: can thiệp đã chốt ở G1 thì bước 3 nói đúng điều người tham gia sẽ nhận; ô lấy mẫu chỉ còn cho
        # can thiệp không thuần hành vi (tin nhắn, giáo dục sức khoẻ không kèm lấy mẫu)
        _hanh_vi = str((_g2_meta_icf or {}).get("intervention_type") or "") == "behavioral"
        _o_mau = ("[CẦN — ví dụ: lấy 5 mL máu tĩnh mạch/khám lâm sàng bổ sung "
                  "— XÓA dòng này nếu nghiên cứu không lấy mẫu sinh học]\n")
        _b3 = _icf.get("buoc_3")
        icf_extra_steps = (
            (f"   ☐ Bước 3: {_b3}\n" + ("" if _hanh_vi else f"   ☐ Xét nghiệm hoặc khám thêm: {_o_mau}")
             if _b3 else f"   ☐ Bước 3: {_o_mau}")
            + ("   ☐ Bước 4: " + _icf_buoc4 + "\n" if _icf_buoc4 else
               "   ☐ Bước 4: [CẦN — ví dụ: tái khám sau 3 tháng / 6 tháng — XÓA dòng này "
               "nếu chỉ có MỘT lần tiếp xúc với người tham gia]\n")
        )
        icf_benefit_direct = (
            "[CẦN — ví dụ: được theo dõi sức khỏe sát hơn, được tiếp cận thuốc/can "
            "thiệp mới (nếu RCT)]"
        )
    else:
        icf_extra_steps = ""
        icf_benefit_direct = (
            "[CẦN — ví dụ: không có lợi ích y khoa trực tiếp; góp ý giúp cải thiện "
            "chất lượng dịch vụ — KHÔNG có can thiệp/thủ thuật y khoa nào thực hiện "
            "thêm ngoài quy trình khám/chăm sóc thường quy]"
        )

    _pv_hh = _buoc_phong_van_hon_hop(meta)
    if _pv_hh:  # đề tài hỗn hợp: bước phỏng vấn sâu riêng cho người được mời
        icf_extra_steps += f"   ☐ Phỏng vấn sâu (chỉ những người được mời): {_pv_hh}\n"

    # SỬA 15/10/2026 (C1a): câu «cố gắng lên lịch hẹn trùng với lần tái khám thường quy» chỉ đúng khi có tiếp xúc
    # NHIỀU lần (thủ thuật/tái khám/theo dõi) — khảo sát một lần (cắt ngang…) chép nó vào ICF là sai bối cảnh.
    icf_lich_hen = ("   Chúng tôi sẽ cố gắng lên lịch hẹn trùng với lần tái khám\n"
                    "   thường quy để giảm bất tiện cho anh/chị.\n") if co_thu_thuat else ""

    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện HIGH):
    # ICF do hàm này sinh ra trước đây chỉ có 7 mục GỐC (1-7), thiếu 7 mục con
    # BẮT BUỘC mà doctrine `dao-duc-dang-ky.md` đã thêm từ 2026-07-17 (1b/4b/
    # 4c/6b/6c/6d/6e — Helsinki §26, ICH-GCP E6(R3) 2.8.10(h)/(i), SPIRIT 2025
    # mục 32b/34) — guardrail_check_g2() vẫn báo "✅ đủ 7 mục Helsinki" dù
    # thiếu các khoản này, để lọt hồ sơ ICF không đủ chuẩn ra Hội đồng thật.
    # 1b/4b/4c/6c là nghĩa vụ CHUNG cho MỌI thiết kế (Helsinki §26 không giới
    # hạn RCT). 6b (lựa chọn thay thế)/6d (chăm sóc sau NC) chỉ áp dụng khi có
    # can thiệp thật (rct) — quan sát không "thay thế" phác đồ nào. 6e (mẫu
    # sinh học) dùng CHUNG điều kiện với icf_extra_steps ở trên (rct/cohort —
    # thiết kế thật sự có thể lấy mẫu/theo dõi nhiều lần).
    icf_1b = """
1b. NGƯỜI THỰC HIỆN NGHIÊN CỨU
   Nghiên cứu do [CẦN — họ tên chủ nhiệm], [CẦN — chức danh/trình độ chuyên
   môn, vd Bác sĩ CKII/Thạc sĩ Y học], công tác tại [CẦN — đơn vị], chủ trì
   thực hiện."""

    # 16/11/2026: hành chính PI đã khai (administrative) điền thẳng — trước đây khuôn luôn để ba ô [CẦN].
    if not _pi.startswith("["):
        icf_1b = icf_1b.replace("[CẦN — họ tên chủ nhiệm]", _pi)
    if not _pi_title.startswith("["):
        icf_1b = re.sub(r"\[CẦN — chức danh/trình độ chuyên\s+môn, vd Bác sĩ CKII/Thạc sĩ Y học\]",
                        lambda _m: _pi_title, icf_1b)
    _noi_lam = _pi_unit if not _pi_unit.startswith("[") else (_setting if not _setting.startswith("[") else "")
    if _noi_lam:
        icf_1b = icf_1b.replace("công tác tại [CẦN — đơn vị]", f"công tác tại {_noi_lam}")

    icf_4bc = """
4b. NGUỒN TÀI TRỢ VÀ XUNG ĐỘT LỢI ÍCH
   Nghiên cứu này được tài trợ bởi: [CẦN — tên nguồn tài trợ, hoặc "không có
   tài trợ ngoài" nếu đúng]. Nhóm nghiên cứu [CẦN — có/không] có xung đột
   lợi ích liên quan đến chủ đề nghiên cứu (khớp khai báo COI ở Tài liệu 8).

4c. HỖ TRỢ/BỒI DƯỠNG KHI THAM GIA
   ☐ Không có hỗ trợ/bồi dưỡng nào ngoài chăm sóc y tế thường quy.
   ☐ Có hỗ trợ: [CẦN — mô tả cụ thể, vd hỗ trợ chi phí đi lại/thời gian;
     PHẢI ở mức hợp lý, không mang tính ép buộc/dụ dỗ tham gia]."""
    if _gtr("ho_tro_nguoi_tham_gia"):  # 31/12/2026: phiếu in hai ô trống nên người ký không biết có được hỗ trợ không
        icf_4bc = re.sub(r"   ☐ Không có hỗ trợ/bồi dưỡng nào.*\Z", lambda _m: XDLI.boc(
            _nv(_gtr("ho_tro_nguoi_tham_gia")), dau="   ", thut="   ", rong=100), icf_4bc, count=1, flags=re.S)
    if _coi["icf"]:  # 22/11/2026: câu mục 4b đã soạn cho người tham gia (gate_params.G2.icf_coi_statement)
        icf_4bc = re.sub(r"(4b\. NGUỒN TÀI TRỢ VÀ XUNG ĐỘT LỢI ÍCH\n).*?(?=\n\n4c\.)",
                         lambda _m: _m.group(1) + XDLI.boc(_coi["icf"], dau="   ", thut="   ", rong=100),
                         icf_4bc, count=1, flags=re.S)

    if _tn:
        icf_6b = """
6b. LỰA CHỌN THAY THẾ
   Nếu không tham gia, anh/chị vẫn có thể tiếp tục điều trị theo phác đồ
   chuẩn hiện có: [CẦN — mô tả phương pháp/điều trị thay thế sẵn có ngoài
   nghiên cứu]. Quyết định tham gia hay không không làm mất đi lựa chọn
   điều trị chuẩn này."""
        _tt = _icf_tu_g1(meta, design_code).get("thay_the")
        if _tt:
            icf_6b = re.sub(r"\[CẦN — mô tả phương pháp/điều trị thay thế sẵn có ngoài\s+nghiên cứu\]",
                            lambda _m: _tt, icf_6b)
        icf_6d = """
6d. CHĂM SÓC BỔ TRỢ VÀ SAU NGHIÊN CỨU
   [CẦN CHỦ NHIỆM XÁC NHẬN]: Sau khi kết thúc tham gia/kết thúc nghiên cứu,
   anh/chị [CẦN CHỦ NHIỆM CHỌN — sẽ / sẽ không] tiếp tục được tiếp cận can thiệp đang thử nghiệm
   (nếu chứng minh có lợi); các vấn đề sức khỏe phát sinh cần chăm sóc thêm
   ngoài phạm vi nghiên cứu sẽ được [CẦN — mô tả, vd chuyển tuyến điều trị
   theo phác đồ chuẩn]."""
    else:
        icf_6b = ""
        icf_6d = ""

    # SỬA 16/11/2026 (giả lập trọn vòng 8 thiết kế): bộ sinh BIẾT thiết kế và có thủ thuật hay không ⇒ viết luôn bản
    # đúng, không để lời dặn soạn thảo «mục này có thể rút gọn… KHÔNG được bỏ hẳn» cho PI tự cắt (G2-AUTO-05 và
    # approve_gate đếm nó là ô mẫu chưa xử lý ⇒ mọi thiết kế có ICF bị từ chối ký G2).
    if design_code == "rct" or co_thu_thuat:
        icf_6c = """
6c. BỒI THƯỜNG KHI CÓ TỔN HẠI
   Nếu xảy ra tổn hại liên quan trực tiếp đến việc tham gia nghiên cứu,
   [CẦN — đơn vị/chủ nhiệm] sẽ [CẦN CHỦ NHIỆM XÁC NHẬN — mô tả chính sách
   chi trả điều trị/bồi thường cụ thể và nguồn kinh phí]."""
    else:
        icf_6c = """
6c. BỒI THƯỜNG KHI CÓ TỔN HẠI
   Nghiên cứu không thực hiện thủ thuật hay can thiệp nào ngoài thực hành
   thường quy. Nếu vẫn xảy ra tổn hại liên quan trực tiếp đến việc tham gia
   nghiên cứu, [CẦN — đơn vị/chủ nhiệm] sẽ [CẦN CHỦ NHIỆM XÁC NHẬN — mô tả
   cách chi trả điều trị/bồi thường và nguồn kinh phí]."""

    if co_thu_thuat:
        icf_6e = """
6e. ĐỒNG THUẬN THU THẬP/SỬ DỤNG MẪU SINH HỌC (đề tài có lấy mẫu máu/mô/dịch
    cơ thể)
   [CẦN CHỦ NHIỆM XÁC NHẬN]: Mẫu sinh học thu thập sẽ được dùng cho: [CẦN —
   mục đích cụ thể trong đề tài này].
   ☐ Mẫu sẽ được hủy sau khi phân tích xong.
   ☐ Mẫu sẽ được lưu trữ để dùng cho nghiên cứu khác trong tương lai — nếu
     chọn mục này, PHẢI xin đồng thuận RIÊNG cho việc lưu trữ/dùng lại,
     không gộp chung vào đồng thuận tham gia nghiên cứu hiện tại."""
    else:
        icf_6e = ""

    # VÁ 04/10/2026 (soát từng cổng, G2-04 / QĐ-5): ICF của RCT thiếu các yếu tố đồng thuận bắt buộc của thử nghiệm can
    # thiệp theo ICH E6(R3) mục 2.8.10 — phân nhóm ngẫu nhiên + xác suất, truy cập hồ sơ gốc của giám sát/kiểm tra/Hội
    # đồng/cơ quan quản lý, thông tin mới, theo dõi khi ngừng/rút, các trường hợp chấm dứt — và mục 5 còn câu «Chỉ nhóm
    # nghiên cứu được phép truy cập» trái với yếu tố truy cập hồ sơ gốc. Máy chỉ chèn khung [CẦN]; đối chiếu nguyên văn
    # ICH và lời cuối do chủ nhiệm/Hội đồng quyết định. Nhãn mục khớp g2_quality_gate.NHAN_ICF_RCT.
    if _tn:
        icf_2b = """
2b. PHÂN NHÓM NGẪU NHIÊN
   Anh/chị sẽ được phân vào một trong các nhóm: [CẦN — tên các nhóm can
   thiệp/đối chứng] một cách NGẪU NHIÊN (như rút thăm), không do anh/chị
   hay bác sĩ chọn. Khả năng vào mỗi nhóm: [CẦN — vd 1/2 (50%) mỗi nhóm].
   Anh/chị và bác sĩ điều trị [CẦN — có/không] biết anh/chị ở nhóm nào."""
        _g = _icf_tu_g1(meta, design_code)
        if _g.get("nhom"):
            icf_2b = re.sub(r"\[CẦN — tên các nhóm can\s+thiệp/đối chứng\]", lambda _m: _g["nhom"], icf_2b)
        if _g.get("xac_suat"):
            icf_2b = icf_2b.replace("[CẦN — vd 1/2 (50%) mỗi nhóm]", _g["xac_suat"])
        if _g.get("biet_nhom"):
            icf_2b = icf_2b.replace("[CẦN — có/không] biết anh/chị ở nhóm nào", _g["biet_nhom"])
        if design_code != "rct":
            # thử nghiệm không ngẫu nhiên: không có phân nhóm ngẫu nhiên/xác suất (nhãn 2b chỉ đòi ở RCT); các mục
            # 5b/6b/6d/6f–6h vẫn bắt buộc (g2_quality_gate.NHAN_ICF_THU_NGHIEM).
            icf_2b = ""
        icf_truy_cap = (
            "   ✅ Chỉ nhóm nghiên cứu được phép truy cập dữ liệu danh tính — NGOẠI LỆ ở mục 5b\n"
            "      (giám sát viên, kiểm tra viên, Hội đồng Đạo đức, cơ quan quản lý)"
        )
        icf_5b = """
5b. QUYỀN TRUY CẬP HỒ SƠ GỐC
   Để kiểm tra nghiên cứu được làm đúng và dữ liệu chính xác, giám sát
   viên, kiểm tra viên của [CẦN — nhà tài trợ/đơn vị], Hội đồng Đạo đức và
   cơ quan quản lý có thể được xem trực tiếp hồ sơ y tế gốc của anh/chị,
   với cam kết giữ bí mật. Ký phiếu này là anh/chị đồng ý cho việc truy cập
   đó. [CẦN CHỦ NHIỆM XÁC NHẬN phạm vi truy cập]"""
        icf_6fgh = """
6f. THÔNG TIN MỚI TRONG QUÁ TRÌNH NGHIÊN CỨU
   Nếu có thông tin mới có thể ảnh hưởng đến quyết định tiếp tục tham gia
   của anh/chị (vd tác dụng không mong muốn mới phát hiện), chúng tôi sẽ
   thông báo kịp thời [CẦN — cách thông báo, vd gọi điện/tái khám].

6g. THEO DÕI KHI NGỪNG CAN THIỆP HOẶC RÚT KHỎI NGHIÊN CỨU
   [CẦN CHỦ NHIỆM XÁC NHẬN]: Nếu anh/chị ngừng can thiệp hoặc rút khỏi
   nghiên cứu, chúng tôi [CẦN — sẽ/sẽ không] liên hệ theo dõi tình trạng
   sức khỏe vì an toàn của anh/chị, và dữ liệu đã thu thập sẽ được [CẦN —
   xử lý thế nào, kể cả khi anh/chị yêu cầu xóa].

6h. CÁC TRƯỜNG HỢP CHẤM DỨT SỰ THAM GIA
   Sự tham gia của anh/chị có thể bị dừng mà không cần anh/chị đồng ý khi:
   [CẦN — vd vì lý do an toàn, không còn đủ tiêu chuẩn, nghiên cứu bị dừng
   theo quyết định của Hội đồng/nhà tài trợ/cơ quan quản lý]."""
    else:
        icf_2b = ""
        icf_truy_cap = "   ✅ Chỉ nhóm nghiên cứu được phép truy cập dữ liệu danh tính"
        icf_5b = ""
        icf_6fgh = ""

    # ICF TIẾNG ANH (G2-11): cùng tập mục với ICF tiếng Việt (1b/4b/4c/6c mọi thiết kế; 6e khi có thủ thuật; các mục RCT).
    # Trước 04/10/2026 bản tiếng Anh là khung 7 mục rút gọn — không phải bản dịch trung thành.
    en_steps = ""
    if design_code == "diagnostic":
        en_steps = ("   ☐ Step 3: [TO BE COMPLETED — index test being evaluated]\n"
                    "   ☐ Step 4: [TO BE COMPLETED — reference standard; DELETE if only routine results are used]\n")
    elif co_thu_thuat:
        en_steps = ("   ☐ Step 3: [TO BE COMPLETED — e.g. blood sample/extra examination; DELETE if none]\n"
                    "   ☐ Step 4: [TO BE COMPLETED — e.g. follow-up visits; DELETE if single contact]\n")
    en_1b = """
1b. INVESTIGATORS
   The study is led by [TO BE COMPLETED — principal investigator, qualifications, institution]."""
    en_4bc = """
4b. FUNDING AND CONFLICTS OF INTEREST
   Funding: [TO BE COMPLETED — funder or "no external funding"]. Conflicts of interest of the study team:
   [TO BE COMPLETED — yes/no, matching Document 8].

4c. PAYMENT OR REIMBURSEMENT
   [TO BE COMPLETED — none beyond routine care / description of reasonable, non-coercive reimbursement]."""
    en_6c = """
6c. COMPENSATION FOR INJURY
   [TO BE COMPLETED — treatment/compensation policy for study-related injury and its funding source]."""
    if _tn:
        en_2b = """
2b. RANDOM ASSIGNMENT
   You will be assigned by chance (randomly) to one of: [TO BE COMPLETED — study arms]. Probability of each
   group: [TO BE COMPLETED — e.g. 1 in 2]. You and your doctor [TO BE COMPLETED — will/will not] know your group."""
        en_5b = """
5b. ACCESS TO SOURCE RECORDS
   Monitors, auditors, the Ethics Committee and regulatory authorities may directly access your original medical
   records to verify the study, under confidentiality. [TO BE COMPLETED — scope confirmed by the investigator]"""
        en_6b = """
6b. ALTERNATIVES
   If you do not take part, standard care remains available: [TO BE COMPLETED — available alternatives]."""
        en_6d = """
6d. CARE DURING AND AFTER THE STUDY
   [TO BE COMPLETED — post-trial access to the intervention and care for problems arising outside the study]."""
        en_6fgh = """
6f. NEW INFORMATION
   You will be told in a timely manner about new information that may affect your willingness to continue:
   [TO BE COMPLETED — how].

6g. FOLLOW-UP AFTER STOPPING THE INTERVENTION OR WITHDRAWAL
   [TO BE COMPLETED — whether follow-up contact for safety will occur and how collected data are handled].

6h. TERMINATION OF PARTICIPATION
   Your participation may be ended without your consent when: [TO BE COMPLETED — e.g. safety reasons, no longer
   eligible, study stopped by the Ethics Committee/sponsor/regulator]."""
        if design_code != "rct":
            en_2b = ""
    else:
        en_2b = en_5b = en_6b = en_6d = en_6fgh = ""
    _e = _icf_en_cho_khoi(meta, design_code)
    for _khoa, _mau in (("pi_line", "principal investigator, qualifications, institution"),
                        ("funding", 'funder or "no external funding"'), ("coi", "yes/no, matching Document 8"),
                        ("reimbursement", "none beyond routine care / description of reasonable, non-coercive "
                                          "reimbursement"),
                        ("injury_compensation", "treatment/compensation policy for study-related injury and its "
                                                "funding source"),
                        ("arms", "study arms"), ("probability", "e.g. 1 in 2"), ("blinding_choice", "will/will not"),
                        ("source_access_scope", "scope confirmed by the investigator"),
                        ("alternative", "available alternatives"),
                        ("post_trial_care", "post-trial access to the intervention and care for problems arising "
                                            "outside the study"),
                        ("new_info_how", "how"),
                        ("follow_up_after_withdrawal", "whether follow-up contact for safety will occur and how "
                                                       "collected data are handled"),
                        ("termination", "e.g. safety reasons, no longer\n   eligible, study stopped by the Ethics "
                                        "Committee/sponsor/regulator")):
        if _e.get(_khoa):
            _e[_khoa] = str(_e[_khoa]).strip().rstrip(".")  # khuôn đã có dấu chấm sau ô
            _mau_re = re.escape("[TO BE COMPLETED — " + _mau.replace("\\n", "\n") + "]").replace("\\\n", "\\s+")
            en_1b, en_4bc, en_6c, en_2b, en_5b, en_6b, en_6d, en_6fgh = (
                re.sub(_mau_re, lambda _m: _e[_khoa], x)
                for x in (en_1b, en_4bc, en_6c, en_2b, en_5b, en_6b, en_6d, en_6fgh))
    if _coi["icf_en"]:  # 22/11/2026: bản tiếng Anh của câu mục 4b (gate_params.G2.icf_en.coi_statement)
        en_4bc = re.sub(r"(4b\. FUNDING AND CONFLICTS OF INTEREST\n).*?(?=\n\n4c\.)",
                        lambda _m: _m.group(1) + XDLI.boc(_coi["icf_en"], dau="   ", thut="   ", rong=100),
                        en_4bc, count=1, flags=re.S)
    if _e.get("follow_up_step") and "Step 4: [TO BE COMPLETED — e.g. follow-up visits" in en_steps:
        en_steps = re.sub(r"\[TO BE COMPLETED — e\.g\. follow-up visits; DELETE if single contact\]",
                          lambda _m: _e["follow_up_step"], en_steps)
    for _khoa, _mau_s in (("index_test", r"\[TO BE COMPLETED — index test being evaluated\]"),
                          ("reference_standard", r"\[TO BE COMPLETED — reference standard; DELETE if only routine "
                                                 r"results are used\]")):
        if _e.get(_khoa):
            en_steps = re.sub(_mau_s, lambda _m, _k=_khoa: _e[_k], en_steps)
    if _e.get("extra_step"):
        en_steps = re.sub(r"\[TO BE COMPLETED — e\.g\. blood sample/extra examination; DELETE if none\]",
                          lambda _m: _e["extra_step"], en_steps)
    if HH.khoi(meta):
        en_steps += f"   ☐ In-depth interview (invited participants only): {_buoc_phong_van_hon_hop(meta, en=True)}\n"
    en_6e = """
6e. BIOLOGICAL SAMPLES (DELETE this section if no samples are collected)
   [TO BE COMPLETED — purpose of samples; destroyed after analysis or stored for future research with SEPARATE
   consent]""" if co_thu_thuat else ""
    if en_6e and _e.get("samples"):
        en_6e = re.sub(r"\[TO BE COMPLETED — purpose of samples;[^\]]*\]", lambda _m: _e["samples"], en_6e)

    # ICF waiver flag
    # SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2, phát hiện MEDIUM):
    # điều kiện cũ `and design_code == "sr_ma"` khóa cứng TÀI LIỆU 9 chỉ cho
    # SR/MA — cờ risk["icf_waiver_eligible"]=True của cross_sectional (và nay
    # cả prediction) trở thành dead value, không bao giờ sinh artifact dù hệ
    # thống tự đánh giá đủ điều kiện miễn ICF. Bỏ vế thiết kế, dùng CHUNG cờ;
    # nội dung mẫu đơn diễn giải theo ĐÚNG bản chất từng thiết kế thay vì luôn
    # giả định "dữ liệu đã công bố" (chỉ đúng cho SR/MA).
    waiver_section = ""
    if risk["icf_waiver_eligible"] and _can_don_mien_icf(meta):
        if design_code == "sr_ma":
            activation_note = "Kích hoạt vì thiết kế SR/MA không tiếp xúc người tham gia trực tiếp."
            waiver_criteria = (
                "☑ SR/MA dùng dữ liệu đã công bố — không truy ngược cá nhân\n"
                "☑ Không có can thiệp/thủ thuật bổ sung lên người tham gia\n"
                "☑ Rủi ro không vượt nguy cơ tối thiểu từ dữ liệu đã ẩn danh\n"
                "☑ Không khả thi yêu cầu ICF từ tác giả gốc (nghiên cứu đã công bố)"
            )
            data_type_line = "Tóm tắt/bảng đã công bố trong y văn — không có PII"
        else:
            activation_note = (
                f"Kích hoạt vì hồ sơ nguy cơ của thiết kế '{design_code}' được hệ thống đánh giá "
                "đủ điều kiện miễn ICF (dữ liệu thứ cấp/ẩn danh hoàn toàn, không can thiệp) — BÁC "
                "SĨ PHẢI tự xác nhận nghiên cứu THẬT SỰ không thu thập dữ liệu định danh mới nào."
            )
            waiver_criteria = (
                "☑ Dùng dữ liệu thứ cấp/hồ sơ có sẵn hoặc khảo sát ẩn danh hoàn toàn — không truy ngược cá nhân\n"
                "☑ Không có can thiệp/thủ thuật bổ sung lên người tham gia\n"
                "☑ Rủi ro không vượt nguy cơ tối thiểu từ dữ liệu đã ẩn danh\n"
                "☑ Không khả thi/không cần thiết yêu cầu ICF đầy đủ (khảo sát nặc danh hoặc dữ liệu đã có sẵn)"
            )
            data_type_line = "[CẦN BÁC SĨ MÔ TẢ — dữ liệu thứ cấp/hồ sơ có sẵn hoặc khảo sát nặc danh]"
            _dk = dieu_kien_mien_icf(quy_trinh)
            if _dk:
                waiver_criteria, data_type_line = _dk
        _g2m = (((meta or {}).get("gate_params") or {}).get("G2") or {}) if isinstance(meta, dict) else {}
        xac_nhan_mien_line = (
            "PI đã chọn xin miễn ICF — Hội đồng Đạo đức quyết định."
            if _g2m.get("icf_waiver_requested") is True else
            "`[CẦN BÁC SĨ XÁC NHẬN: nghiên cứu của tôi đủ điều kiện miễn ICF không?]`")
        # SỬA 19/11/2026 (hồ sơ Hội đồng Đạo đức BVQY175, đối chiếu nguồn chính thức): căn cứ cũ ghi cứng «TT43/2024
        # Điều 15 · Helsinki §29» là SAI (Điều 15 = chuyên gia tư vấn độc lập; §29 = ưng thuận của người không đủ năng
        # lực) và khối «CỜ ĐỎ: có dữ liệu nhận dạng được → ICF bắt buộc» trái CIOMS 2016 Hướng dẫn 10 (miễn được khi
        # đủ ba điều kiện) và Helsinki 2024 §32 (chính là điều khoản cho dữ liệu xác định được). Căn cứ + ba điều kiện
        # lấy CHUNG từ `can_cu_dao_duc.py` với `ho_so_hdd_bvqy175.py`; nguồn và ngày đọc ở docstring tệp đó.
        # 22/11/2026: lập luận từng điều kiện đã soạn (đơn đề nghị miễn ở đề cương) — `gate_params.G2.mien_icf_lap_luan`;
        # vắng thì ô [CẦN LẬP LUẬN].
        _lap_luan = _g2_dk.get("mien_icf_lap_luan") if isinstance(_g2_dk.get("mien_icf_lap_luan"), dict) else {}
        _ba_dieu_kien = "\n".join(
            bv.sinh(XDLI.boc(f"☐ {nhan} — Lập luận: {HSG._chu(_lap_luan.get(_k))}", thut=" "))
            if HSG._chu(_lap_luan.get(_k)) else f"☐ {nhan} — [CẦN LẬP LUẬN]"
            for _k, nhan in (*CCDD.BA_DIEU_KIEN_CIOMS, CCDD.DIEU_KIEN_TT43))
        waiver_section = """
---

## TÀI LIỆU 9 — ĐỀ NGHỊ MIỄN ICF (ICF Waiver — cho thiết kế đủ điều kiện)

> {activation_note}
> {xac_nhan_mien_line}

```
YÊU CẦU MIỄN THỦ TỤC ĐỒNG THUẬN (ICF Waiver Request) — DRAFT Phiên bản 1.0
═══════════════════════════════════════════════════════════════
Căn cứ: {can_cu}
Tên đề tài: {ten_dt}
Chủ nhiệm: {chu_nhiem}
Ngày: {run_date_short}

ĐIỀU KIỆN MIỄN (CIOMS 2016 Hướng dẫn 10 — phải thoả CẢ BA; kèm trường hợp miễn của Thông tư 43; Hội đồng quyết):
{ba_dieu_kien}

ĐẶC ĐIỂM DỮ LIỆU VÀ CAN THIỆP (mô tả đúng để Hội đồng xét):
{waiver_criteria}

ĐẢM BẢO BẢO MẬT:
Loại dữ liệu: {data_type_line}
Mã hóa: {ma_hoa_line}
Quyền truy cập: Chỉ nhóm nghiên cứu
Kế hoạch hủy: {ke_hoach_huy_line}

LƯU Ý (CIOMS 2016 Hướng dẫn 10; Helsinki 2024 §32):
• Dữ liệu xác định được/giả danh hoá (còn bảng nối mã) KHÔNG tự động buộc lấy chấp thuận —
  Hội đồng xét theo ba điều kiện trên, kèm biện pháp bảo mật.
• Có tiếp xúc trực tiếp người tham gia để thu dữ liệu mới ⇒ thông thường phải xin chấp thuận
  (có thể sửa đổi thủ tục); chỉ đề nghị miễn khi lập luận được điều kiện (i).

Chữ ký chủ nhiệm: [CẦN KÝ]   |   Ngày: ___/___/{year}
"DRAFT — Cần Hội đồng Đạo đức phê duyệt."
═══════════════════════════════════════════════════════════════
```
""".format(
            can_cu=CCDD.CAN_CU_MIEN_DONG_THUAN_NGAN,
            ba_dieu_kien=_ba_dieu_kien,
            ten_dt=ten_dt, chu_nhiem=_nv(_pi), run_date_short=_ngay_pb, year=_YEAR,
            activation_note=activation_note, waiver_criteria=waiver_criteria,
            data_type_line=data_type_line, xac_nhan_mien_line=xac_nhan_mien_line,
            ma_hoa_line=dam_bao_bao_mat_mien_icf(quy_trinh)[0],
            ke_hoach_huy_line=dam_bao_bao_mat_mien_icf(quy_trinh)[1],
        )

    if "tl9_khong_nop" in _ds:
        # 22/11/2026: chủ nhiệm đã quyết KHÔNG xin miễn phiếu đồng ý — Tài liệu 9 ghi quyết định đó (khối đã soạn), không
        # in đơn xin miễn có ô [CẦN BÁC SĨ XÁC NHẬN] trái với quyết định.
        waiver_section = ("\n---\n\n## TÀI LIỆU 9 — ĐỀ NGHỊ MIỄN ICF" + bv.nguyen_van(" — KHÔNG NỘP") + "\n\n"
                          + bv.nguyen_van(_ds["tl9_khong_nop"]) + "\n")

    # WHO Trial Registration Data Set 1.3.1 hiện có 24 mục. VÁ 04/10/2026 (soát từng cổng, G2-07): hai bảng
    # design type/primary purpose riêng của tệp này (lệch bảng của bản JSON: cohort «Observational» ≠ «Epidemiology»;
    # «Blinded» in cứng cho mọi RCT) đã bị bỏ — các mục khoa học 9/12/13/14/15/19/20 của khối .md dựng từ CHÍNH giá trị
    # của bản JSON (g2_quality_gate.who_trds_values + render_who_trds_khoa_hoc). Lịch sử bảng cũ: git log tệp này.
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    _bo = MT.ket_cuc_phu_bo(meta or {})
    _phu_bo = ("  Kết cục phụ PI khai không phân tích: " + "; ".join(f"«{t}» (lý do: {ld})" for t, ld in _bo)
               + ".\n  Đã được Hội đồng Đạo đức duyệt thì trình sửa đổi; đã đăng ký công khai thì nêu ở lần cập nhật, "
                 "đều kèm ngày và lý do.\n" if _bo else "")
    _trds = G2Q.render_who_trds_khoa_hoc(G2Q.who_trds_values(
        topic=topic, design_code=design_code, design_primary=design_primary,
        n_target=n_adjusted or None, meta=meta))
    ten_kh = TDT.ten_khoa_hoc_dang_ky(meta, topic)

    # VÁ 2026-07-28: chuỗi cũ "[Không tìm được thử nghiệm tương tự]" in ra Y HỆT
    # nhau cho "đã tra, 0 hồ sơ" và "không tra được" — nay tách hẳn 2 câu.
    ncts_for_ref = TR.format_prior_art_refs(registry)

    # PROSPERO template (chỉ SR/MA)
    prospero_section = _khoi_prospero(meta) if design_code == "sr_ma" else ""

    khoi_quy_trinh_tl6 = khoi_quy_trinh_g2(quy_trinh)

    # ── 22/11/2026 (tính tái lập): văn bản ĐÃ SOẠN và dữ kiện nguyên văn từ study_meta — tools/ho_so_g2_da_soan.py ──
    def _khoi(ten: str, mac_dinh: str) -> str:
        return bv.nguyen_van(_ds[ten]) if ten in _ds else mac_dinh

    _dang_ky_dong = _khoi("tl1_dang_ky", _dang_ky_tom_tat(meta, risk))
    _dang_ky_hang = risk.get("registration_line") or f"{risk['registration']} — {risk['register_where']}"
    _kem_theo_them = "".join("\n  ☐ " + bv.nguyen_van(str(x)) for x in (_g2_dk.get("tl1_kem_theo_extra") or [])
                             if isinstance(x, str) and x.strip())
    _tl2_van_de = _khoi("tl2_van_de", f"   {topic}")
    _tl2_bang_chung = _khoi("tl2_bang_chung",
                            f"   Bằng chứng hiện có (từ PubMed): {n_sr} SR/MA · {n_rct} RCT (số bài tìm được,\n   chưa sàng lọc; không phải mức chứng cứ).\n"
                            f"   Lý do cần nghiên cứu tại bối cảnh Việt Nam: {_gap_vn}")
    # mục tiêu G1 in NGUYÊN VĂN (bộ chuẩn hoá văn phong không được đổi «—» trong mục tiêu đã chốt)
    _khoi_muc_tieu_in = bv.sinh(_khoi_muc_tieu) if _muc_tieu_ds else _khoi_muc_tieu
    _tl2_quy_trinh = _khoi("tl2_quy_trinh", f"   Quy trình: {_quy_trinh_g1 or '[CẦN MÔ TẢ ngắn gọn theo PICO]'}")
    _tl2_bao_mat = _khoi("tl2_bao_mat", "   Dữ liệu mã hóa, khử định danh theo Luật 91/2025/QH15.\n"
                                        "   Phiếu nghiên cứu chỉ mang mã số; thông tin nhận dạng (tên, số điện thoại nếu có)\n"
                                        "   chỉ nằm ở bảng liên kết lưu riêng, có mật khẩu.")
    _tl2_tap_chi = (f"   Tạp chí mục tiêu: {bv.nguyen_van(_tap_chi)}" if _tap_chi
                    else "   [CẦN BỔ SUNG tạp chí/hội nghị mục tiêu]")
    _bang_rui_ro = _khoi("tl3_bang_rui_ro", f"{risk_table_str}{ghi_chu_can_thiep}")
    _loi_ich_truc_tiep = (_nv(_gtr("loi_ich_truc_tiep"))
                          or "[CẦN BỔ SUNG — xác định xem có lợi ích trực tiếp không]")
    _loi_ich_cong_dong = _nv(_gtr("loi_ich_cong_dong")) or risk["benefits"]
    _rui_ro_xac_nhan = _nv(_gtr("rui_ro_xac_nhan")) or "`[CẦN BÁC SĨ XÁC NHẬN bảng rủi ro phù hợp với đề tài thật]`"
    _tl6_loai = _khoi("tl6_loai_du_lieu", "   [CẦN BÁC SĨ LIỆT KÊ CỤ THỂ theo đề tài]")
    _tl6_cong_cu = _khoi("tl6_cong_cu", "            ☐ [CẦN XÁC NHẬN]")
    _tl6_khu = _khoi("tl6_khu_dinh_danh",
                     "   Phương pháp: Thay thế tên/CMND bằng ID nghiên cứu (vd: PT001)\n"
                     "   Bảng liên kết ID–tên: Lưu riêng, mã hóa AES-256, mật khẩu\n"
                     "   mạnh (≥ 12 ký tự), chỉ chủ nhiệm giữ\n"
                     "   Ngưỡng k-ẩn danh: ≥ 5 (nhóm nhỏ sẽ nhóm lại trước công bố)")
    _tl6_chia_se = bv.sinh(XDLI.dong_chia_se(_coi)) + (
        "\n" + bv.nguyen_van(_ds["tl6_chia_se_ghi_chu"]) if "tl6_chia_se_ghi_chu" in _ds else "")
    _tl6_quy_trinh_vp = (f"   Quy trình: {bv.nguyen_van(_coi['vi_pham_quy_trinh'])}" if _coi.get("vi_pham_quy_trinh")
                         else "   Quy trình: [CẦN BỔ SUNG quy trình cụ thể của đơn vị]")
    _tl6_cuoi = _khoi("tl6_cuoi_nghien_cuu",
                      f"   ∎ Dữ liệu nhận dạng: {_huy_dinh_danh(quy_trinh)}\n"
                      "   ∎ Dữ liệu ẩn danh hóa: lưu theo quy định lưu trữ y tế\n"
                      "   ∎ Backup: xóa an toàn (overwrite 3 lần tiêu chuẩn DoD)")
    _so_ban_nop = _nv(_gtr("so_ban_nop")) or "[CẦN XÁC NHẬN tại Hội đồng đạo đức cơ sở]"
    _tl7_thu_cap = _khoi("tl7_du_lieu_thu_cap", "☐ [Dữ liệu thứ cấp]: Văn bản chấp thuận cung cấp dữ liệu")
    _ai_co = "☑" if _ai.get("co_su_dung") is True else "☐"
    _ai_khong = "☑" if _ai.get("co_su_dung") is False else "☐"
    _ai_them = _nv(HSG._chu(_ai.get("cong_cu_khac"))) or "[CẦN BỔ SUNG thêm nếu có]"
    _ai_nguoi = _nv(HSG._chu(_ai.get("nguoi_kiem_tra"))) or "[CẦN — tên nghiên cứu viên phụ trách]"
    _tra_khac = _nv(_gtr("tra_dang_ky_khac")) or "[CẦN BÁC SĨ TỰ TRA]"
    _hoi_dong_trds = (bv.nguyen_van(f"Hội đồng Đạo đức Nghiên cứu Y sinh — {_irb_name}") if not _irb_name.startswith("[")
                      else "[CẦN mã/tên đơn vị; không lưu PII cá nhân]")
    # THÊM 30/11/2026 (NTC-G2-6): Tài liệu 3b — bảo vệ bổ sung cho nhóm dễ tổn thương có trong quần thể G1; nội dung
    # nguyên văn từ gate_params.G2.bao_ve_nhom_de_ton_thuong (giữ «—», tiêu đề «###» khỏi bộ chuẩn hoá văn phong).
    # Khối 3b giữ nguyên văn (tiêu đề có «—»), nhưng đường kẻ «---» cuối khối để NGOÀI token để «## TÀI LIỆU 4» vẫn
    # đứng đầu dòng — HSG.thay_than_tai_lieu (phiếu đồng ý đã soạn) neo vào ^## TÀI LIỆU 4.
    _khoi_3b = G2Q.khoi_bao_ve_nhom(meta).rstrip().removesuffix("---").rstrip()
    _tl3b_nhom_de_ton_thuong = (bv.nguyen_van(_khoi_3b) + "\n\n---\n\n") if _khoi_3b else ""
    doc = f"""# A3 — HỒ SƠ ĐẠO ĐỨC & ĐĂNG KÝ NGHIÊN CỨU | {study_name}
> Tạo tự động: {run_date} | Theo Helsinki (WMA, bản sửa 2024) · ICH-GCP E6(R3) · TT43/2024/TT-BYT · Luật 91/2025/QH15
> [BẢN NHÁP TỰ ĐỘNG — DRAFT Phiên bản 1.0 chờ phê duyệt]
> Cần bác sĩ/chủ nhiệm kiểm chứng, chỉnh sửa và ký trước khi nộp Hội đồng đạo đức.

---

## TỔNG QUAN G2

| Mục | Thông tin |
|-----|-----------|
| Thiết kế | {design_primary} |
| Mức nguy cơ | **{risk["risk_level"]}** |
| Lộ trình IRB | **{risk["irb_route"]}** |
| Đăng ký nghiên cứu | {_dang_ky_hang} |
| ICF bắt buộc | {"✅ Có" if risk["icf_required"] else "⚠ Có thể miễn — xem Tài liệu 9"} |
| Chuẩn báo cáo | {reporting_std} |

{f"> {risk['_fallback_warning']}" + chr(10) + chr(10) if risk.get("_fallback_warning") else ""}{f"> ℹ {risk['_ghi_chu_thu_nghiem']}" + chr(10) + chr(10) if risk.get("_ghi_chu_thu_nghiem") else ""}---

## TÀI LIỆU 1 — ĐƠN XIN PHÊ DUYỆT IRB

```
══════════════════════════════════════════════════════════════
     ĐƠN XIN PHÊ DUYỆT NGHIÊN CỨU Y SINH HỌC
     (DRAFT Phiên bản 1.0 — {_ngay_pb})
══════════════════════════════════════════════════════════════

Kính gửi: Hội đồng Đạo đức Nghiên cứu Y sinh
          {_nv(_irb_name)}

Từ:  Chủ nhiệm đề tài: {_nv(_pi)}
     Chức vụ: {_nv(_pi_title)}
     Đơn vị: {_nv(_pi_unit)}
     Điện thoại: {bv.nguyen_van(_pi_phone)} | Email: {bv.nguyen_van(_pi_email)}

TÊN ĐỀ TÀI: {ten_dt}

THÔNG TIN TỔNG QUAN:
  Loại nghiên cứu: {design_primary}
  Mức nguy cơ (tự đánh giá): {risk["risk_level"]}
  Lộ trình xét duyệt đề nghị: {risk["irb_route"]}
  Dân số tham gia: {_population}
  Cỡ mẫu dự kiến: {n_display}
  Thời gian nghiên cứu: {_study_period}
  Nguồn tài trợ: {_nv(_sponsor)}
  Xung đột lợi ích (COI): {bv.sinh(XDLI.dong_coi_don(_coi))}
  Đăng ký nghiên cứu: {_dang_ky_dong}

CAM KẾT:
  Chúng tôi cam kết thực hiện nghiên cứu theo Tuyên ngôn Helsinki
  (WMA, bản sửa 2024), ICH-GCP E6(R3), TT43/2024/TT-BYT, Luật BVDLCN
  91/2025/QH15 và NĐ 356/2025/NĐ-CP.

Kèm theo hồ sơ:
  ☐ Tài liệu 1: Đơn xin phê duyệt (file này)
  ☐ Tài liệu 2: Tóm tắt đề cương (lay summary ≤ 1 trang)
  ☐ Tài liệu 3: Bảng rủi ro–lợi ích
  ☐ Tài liệu 4: ICF tiếng Việt
  ☐ Tài liệu 5: ICF tiếng Anh
  ☐ Tài liệu 6: Kế hoạch Quản lý Dữ liệu (DMP)
  ☐ Tài liệu 7: Checklist nộp Hội đồng
  ☐ Tài liệu 8: Khai báo COI + Tài trợ + AI
  ☐ Đề cương đầy đủ (từ G1)
  ☐ CV chủ nhiệm + nghiên cứu viên chính{_kem_theo_them}

Chủ nhiệm đề tài:
___________________________  Ký, ghi rõ họ tên     Ngày: ___/___/{_YEAR}

Xác nhận Trưởng đơn vị:
___________________________  Ký, ghi rõ họ tên     Ngày: ___/___/{_YEAR}

"DRAFT — Chưa nộp — Cần chỉnh sửa và ký trước khi nộp Hội đồng."
══════════════════════════════════════════════════════════════
```

---

## TÀI LIỆU 2 — TÓM TẮT ĐỀ CƯƠNG CHO HỘI ĐỒNG (lay summary ≤ 1 trang A4)

```
TÓM TẮT ĐỀ CƯƠNG (DRAFT — ngôn ngữ hành chính)
─────────────────────────────────────────────────────────────

1. VẤN ĐỀ NGHIÊN CỨU VÀ LÝ DO CẦN THIẾT:
{_tl2_van_de}
{_tl2_bang_chung}

2. MỤC TIÊU CỤ THỂ:
{_khoi_muc_tieu_in}

3. ĐỐI TƯỢNG THAM GIA:
   Tiêu chí chọn: {_incl}
   Tiêu chí loại: {_excl}
   Cỡ mẫu dự kiến: {n_display}

4. PHƯƠNG PHÁP VÀ QUY TRÌNH:
   Thiết kế: {design_primary}
   Chuẩn báo cáo: {reporting_std}
   Nơi thực hiện: {_setting}
{_tl2_quy_trinh}

5. RỦI RO TIỀM TÀNG VÀ BIỆN PHÁP BẢO VỆ:
   Mức nguy cơ tổng thể: {risk["risk_level"]}
   [Chi tiết xem Bảng rủi ro–lợi ích — Tài liệu 3]

6. LỢI ÍCH MONG ĐỢI:
   {risk["benefits"]}

7. BẢO MẬT DỮ LIỆU:
{_tl2_bao_mat}

8. KẾT QUẢ ĐẦU RA DỰ KIẾN:
   ☐ Bài báo đăng tạp chí quốc tế/trong nước có phản biện
   ☐ Luận văn/báo cáo nghiên cứu
   ☐ Báo cáo khuyến nghị cho đơn vị/chính sách
{_tl2_tap_chi}
─────────────────────────────────────────────────────────────
"DRAFT — Cần bác sĩ/chủ nhiệm kiểm chứng trước khi nộp."
```

---

## TÀI LIỆU 3 — BẢNG ĐÁNH GIÁ RỦI RO–LỢI ÍCH

**Phân loại nguy cơ tổng thể: {risk["risk_level"]}**
**Lộ trình xét duyệt đề nghị: {risk["irb_route"]}**

{_bang_rui_ro}

| | **Lợi ích bù đắp** |
|---|---|
| Trực tiếp với NTG | {_loi_ich_truc_tiep} |
| Cộng đồng/y tế | {_loi_ich_cong_dong} |

**Kết luận:** Lợi ích dự kiến của nghiên cứu **vượt trội** nguy cơ tiềm tàng.
Mọi rủi ro đều được giảm thiểu bằng biện pháp cụ thể.
{_rui_ro_xac_nhan}
{specialist_risk_note}

---

{_tl3b_nhom_de_ton_thuong}## TÀI LIỆU 4 — PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU (ICF — Tiếng Việt)

```
══════════════════════════════════════════════════════════════
   PHIẾU ĐỒNG Ý THAM GIA NGHIÊN CỨU
   DRAFT Phiên bản 1.0 — Ngày soạn: {_ngay_pb}
   [Phiên bản phê duyệt sẽ có số IRB — CẦN BỔ SUNG]
══════════════════════════════════════════════════════════════

TÊN ĐỀ TÀI: {ten_dt}
Đơn vị thực hiện: {_setting if not _setting.startswith('[') else '[CẦN BỔ SUNG]'}
Chủ nhiệm đề tài: {_pi}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHẦN THÔNG TIN CHO NGƯỜI THAM GIA
(Xin đọc kỹ trước khi quyết định tham gia)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. MỤC ĐÍCH NGHIÊN CỨU
   Chúng tôi kính mời anh/chị tham gia nghiên cứu nhằm:
   {_icf.get('muc_dich') or '[CẦN MÔ TẢ bằng ngôn ngữ đơn giản, không dùng thuật ngữ khó — vd «Tìm hiểu xem … có giúp cải thiện … ở người bệnh như anh/chị không»]'}

   {_don_vi_icf}. Cỡ mẫu dự kiến: khoảng {n_display_inline} người tham gia
   (nguồn tài trợ: mục 4b).

   THAM GIA LÀ HOÀN TOÀN TỰ NGUYỆN. Quyết định không tham gia
   KHÔNG ảnh hưởng đến chất lượng chăm sóc y tế của anh/chị.
{icf_1b}

2. QUY TRÌNH THỰC HIỆN NẾU ĐỒNG Ý THAM GIA
   Nếu anh/chị đồng ý, chúng tôi sẽ yêu cầu:
   ☐ Bước 1: {_icf.get('buoc_1') or '[CẦN MÔ TẢ — ví dụ: ký phiếu đồng thuận này]'}
   ☐ Bước 2: {_icf.get('buoc_2') or '[CẦN — ví dụ: trả lời bộ câu hỏi ~20 phút]'}
{icf_extra_steps}

   Tổng thời gian tham gia ước tính: {_icf.get('tong_thoi_gian') or '[CẦN — ví dụ: 12 tháng]'}
   Số lần đến cơ sở y tế: {_icf.get('so_lan_den') or '[CẦN — ví dụ: 3 lần]'}

{icf_lich_hen}{icf_2b}

3. RỦI RO VÀ BẤT TIỆN CÓ THỂ XẢY RA
   {_rui_ro_vi}

   Nếu có bất kỳ vấn đề sức khỏe nào liên quan đến nghiên cứu,
   xin liên hệ ngay chủ nhiệm đề tài (số điện thoại bên dưới).
   Chi phí điều trị biến cố liên quan nghiên cứu: [CẦN XÁC NHẬN].

4. LỢI ÍCH KỲ VỌNG
   Lợi ích trực tiếp: {icf_benefit_direct}
   Lợi ích cộng đồng: {risk["benefits"]}

   Chúng tôi KHÔNG đảm bảo lợi ích cá nhân từ việc tham gia.
   Khi nghiên cứu hoàn tất, anh/chị muốn biết kết quả chung thì hỏi chủ nhiệm đề tài
   (số điện thoại bên dưới).
{icf_4bc}

5. BẢO MẬT THÔNG TIN CÁ NHÂN
   Thông tin cá nhân của anh/chị được bảo vệ theo
   Luật BVDLCN 91/2025/QH15:

   ✅ Dữ liệu được mã hóa và lưu tại [CẦN — máy chủ bảo mật/
      ổ cứng mã hóa tại đơn vị]
{icf_truy_cap}
   ✅ Kết quả công bố dùng dữ liệu TỔNG HỢP — KHÔNG tiết lộ danh tính
{_icf_du_lieu_nhan_dang(quy_trinh)}
   ✅ Trong trường hợp rò rỉ, anh/chị sẽ được thông báo NGAY KHI XÁC NHẬN
      (cơ quan chuyên trách được báo chậm nhất 72 giờ theo Luật 91/2025/QH15)

{_icf_quyen_du_lieu(quy_trinh, bool(icf_6fgh))}{icf_chia_se}
{icf_5b}

6. QUYỀN TỰ NGUYỆN VÀ RÚT LUI
   ✅ Tham gia là HOÀN TOÀN TỰ NGUYỆN
   ✅ Anh/chị có thể KHÔNG ĐỒNG Ý tham gia mà KHÔNG ảnh hưởng
      đến dịch vụ y tế đang nhận
   ✅ Anh/chị có thể RÚT LUI bất kỳ lúc nào, không cần giải thích
{_rut_lui}
{icf_6b}
{icf_6c}
{icf_6d}
{icf_6e}
{icf_6fgh}

7. THÔNG TIN LIÊN HỆ
   ┌─────────────────────────────────────────────────────────┐
   │ Thắc mắc về nghiên cứu:                                │
   │   Chủ nhiệm đề tài: {_pi}                     │
   │   Điện thoại: {_pi_phone}  Email: {_pi_email}     │
   │                                                        │
   │ Thắc mắc về quyền của người tham gia:                  │
   │   Hội đồng Đạo đức: {_irb_name if not _irb_name.startswith('[') else '[CẦN — Tên HĐ cơ sở]'}              │
   │   Điện thoại: _______________                           │
   └─────────────────────────────────────────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHẦN KÝ — LẬP HAI BẢN: ANH/CHỊ GIỮ MỘT BẢN, NHÓM NGHIÊN CỨU LƯU MỘT BẢN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Tôi đã đọc / được giải thích thông tin bên trên và có đủ thời
gian để đặt câu hỏi. Tôi ĐỒNG Ý TỰ NGUYỆN tham gia nghiên cứu.

Họ tên người tham gia: _______________
Ký tên: _______________  Ngày: ___/___/{_YEAR}

Họ tên người chứng kiến (nếu cần): _______________
Ký tên: _______________  Ngày: ___/___/{_YEAR}

Họ tên nghiên cứu viên: _______________
Ký tên: _______________  Ngày: ___/___/{_YEAR}

"Tài liệu này do AI hỗ trợ soạn thảo [DRAFT Phiên bản 1.0].
 Cần chủ nhiệm kiểm chứng và HĐ đạo đức phê duyệt trước khi dùng."
══════════════════════════════════════════════════════════════
```

---

## TÀI LIỆU 5 — ICF TIẾNG ANH (English Translation — for journal submission)

```
══════════════════════════════════════════════════════════════
   INFORMED CONSENT FORM (ENGLISH TRANSLATION)
   DRAFT Version 1.0 — Date: {_ngay_pb}
   "English translation of Vietnamese ICF — for journal submission only."
══════════════════════════════════════════════════════════════

STUDY TITLE: {_ien.get('title') or _gp2.get('title_en') or topic}
Institution: {_ien.get('institution') or '[TO BE COMPLETED]'}
Principal Investigator: {_ien.get('pi') or '[TO BE COMPLETED]'}

1. PURPOSE
   You are invited to participate in a study that aims to:
   {_ien.get('purpose') or '[TO BE COMPLETED — plain language, no jargon]'}
   Estimated participants: {_ien.get('participants') or '[TO BE COMPLETED — from G3]'}
   Location: {_ien.get('location') or '[TO BE COMPLETED]'}
   PARTICIPATION IS ENTIRELY VOLUNTARY.
{en_1b}

2. PROCEDURES
   ☐ Step 1: {_ien.get('step1') or '[TO BE COMPLETED]'}
   ☐ Step 2: {_ien.get('step2') or '[TO BE COMPLETED]'}
{en_steps}   Estimated time commitment: {_ien.get('time') or '[TO BE COMPLETED]'}
   Number of visits: {_ien.get('visits') or '[TO BE COMPLETED]'}
{en_2b}

3. RISKS AND DISCOMFORTS
   {_rui_ro_en}

4. POTENTIAL BENEFITS
   {_ien.get('benefits') or '[TO BE COMPLETED — include both direct and community benefits]'}
{en_4bc}

5. CONFIDENTIALITY
   Data encrypted per Vietnamese Personal Data Protection Law
   No. 91/2025/QH15. Results published in aggregate form only.{en_chia_se}
{en_5b}

6. VOLUNTARY PARTICIPATION AND WITHDRAWAL
   Participation is voluntary. You may withdraw at any time
   without affecting your medical care.
{en_6b}
{en_6c}
{en_6d}
{en_6e}
{en_6fgh}

7. CONTACTS
   Investigator: {_ien.get("pi") or "[TO BE COMPLETED]"} | Phone: _______________ | Email: _______________
   Ethics Committee: {_ien.get("irb") or "[TO BE COMPLETED]"}

──────────────────────────────────────────────────────────────
CONSENT SIGNATURE (PARTICIPANT'S COPY)
I have read the above and agree to participate voluntarily.

Participant: _______________  Date: ___/___/{_YEAR}
Witness (if applicable): _______________ Date: ___/___/{_YEAR}
Investigator: _______________  Date: ___/___/{_YEAR}
══════════════════════════════════════════════════════════════
```

---

## TÀI LIỆU 6 — KẾ HOẠCH QUẢN LÝ DỮ LIỆU (DMP — Luật 91/2025/QH15)

{khoi_quy_trinh_tl6}```
KẾ HOẠCH QUẢN LÝ DỮ LIỆU — Cấp IRB
Đề tài: {ten_dt} | Phiên bản: 1.0 | Ngày: {_ngay_pb}
─────────────────────────────────────────────────────────────

1. LOẠI DỮ LIỆU THU THẬP:
   ☐ Nhân khẩu học (tuổi, giới, dân tộc) — phiếu nghiên cứu KHÔNG ghi tên/CMND
   ☐ Thông tin liên lạc (số điện thoại, địa chỉ) nếu cần để can thiệp, hẹn khám — chỉ ở bảng liên kết
   ☐ Lâm sàng (bệnh sử, kết quả khám) — mã hóa theo ID
   ☐ Cận lâm sàng (xét nghiệm, hình ảnh) — mã hóa
   ☐ Kết quả điều tra/khảo sát — ẩn danh hoặc giả danh
   ☐ Dữ liệu thứ cấp (hồ sơ bệnh án) — mã giả danh
{_tl6_loai}

2. THU THẬP:
   Công cụ: ☐ REDCap ☐ Google Forms (institutional) ☐ Phiếu giấy
{_tl6_cong_cu}
{bv.sinh(XDLI.dong_phan_quyen(_coi))}

3. KHỬ ĐỊNH DANH:
{_tl6_khu}

4. LƯU TRỮ:
{bv.sinh(XDLI.dong_luu_tru(_coi, _thoi_gian_luu(quy_trinh), bool(_gia_tri_qt(quy_trinh, 'luu_tru')), CCDD.CAN_CU_THOI_HAN_LUU))}

5. CHIA SẺ / MỞ DỮ LIỆU:
{_tl6_chia_se}

6. XỬ LÝ VI PHẠM DỮ LIỆU:
{bv.sinh(XDLI.dong_vi_pham(_coi, CCDD.HAN_THONG_BAO_VI_PHAM, CCDD.NOI_DUNG_THONG_BAO_VI_PHAM))}
{_tl6_quy_trinh_vp}

7. CUỐI NGHIÊN CỨU:
{_tl6_cuoi}
─────────────────────────────────────────────────────────────
"DRAFT — Cần chủ nhiệm kiểm chứng và DMP Luật 91/2025 hoàn chỉnh."
```

---

## TÀI LIỆU 7 — CHECKLIST NỘP HỘI ĐỒNG ĐẠO ĐỨC (theo TT43/2024/TT-BYT)

```
CHECKLIST HỒ SƠ NỘP HỘI ĐỒNG ĐẠO ĐỨC
Đề tài: {ten_dt} | Ngày chuẩn bị: {_ngay_pb}
─────────────────────────────────────────────────────────────

HỒ SƠ BẮT BUỘC:
☐ Đơn xin phê duyệt (Tài liệu 1) — ký tên chủ nhiệm + trưởng đơn vị
☐ Tóm tắt đề cương ≤ 1 trang (Tài liệu 2)
☐ Đề cương đầy đủ (từ G1 — A2 Protocol Design)
☐ Bảng rủi ro–lợi ích (Tài liệu 3) — với phân loại mức nguy cơ
☐ ICF tiếng Việt (Tài liệu 4) — 7 mục đủ
☐ CV chủ nhiệm đề tài (cập nhật ≤ 2 năm)
☐ CV nghiên cứu viên chính (nếu có)
☐ Khai báo COI + AI (Tài liệu 8)
☐ Kế hoạch Quản lý Dữ liệu (Tài liệu 6){bv.sinh(XDLI.dong_ho_so_kem(_coi)) if _coi.get("ho_so_kem") else ""}

HỒ SƠ BỔ SUNG (theo loại NC):
☐ [RCT / can thiệp]: Hồ sơ an toàn DSMB (an-toan-nghien-cuu)
☐ [RCT]: Bằng chứng đã đăng ký / kế hoạch đăng ký trước tuyển
☐ [Can thiệp thuốc]: Thông tin sản phẩm / IB (Investigator Brochure)
{_tl7_thu_cap}
☐ [Nhóm dễ tổn thương — trẻ em, thai phụ, người mất NLHV]:
    ICF người giám hộ + biện pháp bảo vệ đặc biệt
☐ [Dùng dữ liệu di truyền/nhạy cảm]: ICF đặc biệt

SỐ BẢN NỘP: {_so_ban_nop}
HÌNH THỨC: ☐ Bản cứng ☐ Điện tử ☐ Cả hai

LỘ TRÌNH XÉT DUYỆT DỰ KIẾN: {risk["irb_route"]}
  Full review: thường 4–8 tuần
  Expedited: thường 2–4 tuần
  Exempt: thường 1–2 tuần (xác nhận từ Hội đồng)

SAU KHI NHẬN SỐ PHÊ DUYỆT:
  ∎ Cập nhật số IRB vào ICF (ICF sẽ có phiên bản 1.0 chính thức)
  ∎ Lưu quyết định phê duyệt (số, ngày, hiệu lực, phiên bản được duyệt) vào hồ sơ đề tài
  ∎ Chỉ bắt đầu thu thập dữ liệu thật sau khi có quyết định phê duyệt
─────────────────────────────────────────────────────────────
```

---

## TÀI LIỆU 8 — KHAI BÁO COI + TÀI TRỢ + AI

```
KHAI BÁO XUNG ĐỘT LỢI ÍCH, TÀI TRỢ VÀ SỬ DỤNG AI
(Dựa theo ICMJE Form — phiên bản rút gọn cho IRB)
─────────────────────────────────────────────────────────────
Tên chủ nhiệm: {_nv(_pi)}
Chức vụ: {_nv(_pi_title)} | Đơn vị: {_nv(_pi_unit)}
Ngày khai báo: {_ngay_pb_vn}

{bv.sinh(XDLI.MUC_A)}

{bv.sinh(XDLI.MUC_B)}

{bv.sinh(XDLI.muc_b2(_coi))}

{bv.sinh(XDLI.muc_c(_coi))}

{bv.sinh(XDLI.muc_d(_coi))}

E. SỬ DỤNG CÔNG CỤ AI TRONG NGHIÊN CỨU:
  {_ai_khong} Không sử dụng công cụ AI nào
  {_ai_co} Có sử dụng:
    Tên công cụ: Claude AI (EBM Copilot) · {_ai_them}
    Mục đích: Hỗ trợ soạn hồ sơ G2 · tổng quan y văn · thống kê
    Người kiểm tra đầu ra: {_ai_nguoi}

  XÁC NHẬN (bắt buộc): "Tôi đã kiểm chứng TOÀN BỘ nội dung AI
  hỗ trợ. Mọi số liệu, trích dẫn và kết quả đã được xác minh
  từ nguồn gốc. AI KHÔNG được liệt kê là tác giả. Nội dung do
  AI sinh KHÔNG được trích dẫn như nguồn gốc." [ICMJE Mục V, bản 1/2026]

{bv.sinh(XDLI.cam_ket_khai_bo_sung(_coi, HSG.ten_ngan_hoi_dong(_irb_name)))}

Chữ ký chủ nhiệm: _______________  Ngày: ___/___/{_YEAR}
{bv.sinh(XDLI.ghi_chu_thanh_vien(_coi))}
─────────────────────────────────────────────────────────────
"DRAFT — Cần chủ nhiệm điền và ký trước khi nộp."
```
{waiver_section}
---

## ĐĂNG KÝ NGHIÊN CỨU — 24 MỤC WHO TRIAL REGISTRATION DATA SET 1.3.1

**Nơi đăng ký đề nghị:** {risk["register_where"]}
**Thời điểm:** {risk["registration"]}

**Nghiên cứu tương tự đã đăng ký (prior art — tra thật trên ClinicalTrials.gov API v2):**
{ct_table_str}
*(Tham chiếu NCT: {ncts_for_ref})*

> ClinicalTrials.gov KHÔNG bao phủ mọi đăng ký. Dù mục trên có kết quả hay không,
> WHO ICTRP, PROSPERO (nếu SR/MA) và đăng ký trong nước vẫn cần bác sĩ tự tra —
> hệ thống không tra được hai nguồn đầu vì không có API mở. {_tra_khac}

```
WHO Trial Registration Data Set 1.3.1 — DRAFT Phiên bản 1.0
═══════════════════════════════════════════════════════════════

Trường 1  — Primary registry & Trial ID:
            [CẦN — sẽ có sau khi đăng ký: NCT_______ / ANZCTR_____]

Trường 2  — Date of registration in primary registry:
            [CẦN — ngày đăng ký thành công]

Trường 3  — Secondary IDs (nếu có):
            Số phê duyệt IRB: [CẦN sau khi nhận]
            PROSPERO (nếu SR): [CẦN]

Trường 4  — Source(s) of monetary or material support:
            [CẦN BỔ SUNG — tên tổ chức tài trợ hoặc "None"]

Trường 5  — Primary sponsor:
            [CẦN — tên pháp nhân/tổ chức chịu trách nhiệm]

Trường 6  — Secondary sponsor(s) (nếu có):
            [CẦN BỔ SUNG]

Trường 7  — Contact for public queries:
            [ĐIỀN TRỰC TIẾP TRÊN REGISTRY — không lưu PII trong hệ thống]

Trường 8  — Contact for scientific queries:
            [ĐIỀN TRỰC TIẾP TRÊN REGISTRY — không lưu PII trong hệ thống]

Trường 9  — Public title (tiêu đề công khai, dễ hiểu):
            {_trds[9]}

Trường 10 — Scientific title (tiêu đề khoa học):
            {ten_kh}

Trường 11 — Countries of recruitment:
            Vietnam (VN) [CẦN BỔ SUNG tỉnh/tỉnh thành]

Trường 12 — Health condition(s) studied:
            {_trds[12]}

Trường 13 — Intervention(s):
            {_trds[13]}

Trường 14 — Key inclusion and exclusion criteria:
            {_trds[14]}

Trường 15 — Study type:
            {_trds[15]}

Trường 16 — Date of first enrolment:
            [CẦN — chỉ tuyển sau phê duyệt và đăng ký: ___/___/{_YEAR}]

Trường 17 — Target sample size:
            {n_display}

Trường 18 — Recruitment status:
            Not yet recruiting

Trường 19 — Primary outcome(s):
            {_trds[19]}

Trường 20 — Key secondary outcomes:
            {_trds[20]}

Trường 21 — Ethics review:
            Status: Not approved
            Approval date: [CẦN sau quyết định IRB]
            Ethics committee: {_hoi_dong_trds}

Trường 22 — Completion date:
            [CẦN — ngày hoàn tất dự kiến; cập nhật ngày thật khi kết thúc]

Trường 23 — Summary results:
            Chưa có — cập nhật khi có kết quả (chỉ điền sau khi kết thúc nghiên cứu:
            ngày đăng kết quả/tác phẩm, protocol URL + phiên bản, participant flow, AE, outcomes)

Trường 24 — IPD sharing statement:
            Plan to share de-identified IPD: [CẦN — Yes/No]
            What/when/how/with whom/purpose: [CẦN — kế hoạch cụ thể]

GHI CHÚ CHUYỂN ĐỔI:
  Bản mẫu cũ 18 trường đã ngừng dùng. WHO TRDS 1.3.1 có 24 mục;
  tiêu chí nhận/loại cùng nằm trong mục 14 và kết cục chính/phụ là mục 19/20.
  Trường 16, 18 và 21 ghi tình trạng LÚC SOẠN, trước khi Hội đồng duyệt. Duyệt rồi
  thì lấy theo phụ lục phê duyệt và cập nhật ngay trên trang đăng ký trước khi tuyển.
{_phu_bo}═══════════════════════════════════════════════════════════════
"DRAFT — Điền trường còn [CẦN] trước khi gửi đăng ký."
```
{prospero_section}
---

## CƠ CHẾ MỞ KHÓA G2

```
ĐỂ MỞ CỔNG G2 — phải đủ CẢ HAI LỚP:

LỚP 1 — HỒ SƠ SẴN SÀNG
  1. Không còn placeholder khoa học/vận hành trọng yếu.
  2. Protocol + ICF + DMP + rủi ro/an toàn nhất quán.
  3. WHO TRDS 1.3.1 đủ 24 mục.
  4. G1 đã được PI/methodologist xác nhận.

LỚP 2 — SỰ KIỆN THẬT
  1. IRB/IEC cấp số quyết định, ngày, phạm vi và hiệu lực.
  2. Phiên bản protocol/ICF hiện hành khớp đúng bản được duyệt.
  3. Nếu tuyển mới: đã đăng ký công khai trước người đầu tiên.
  4. Người có thẩm quyền IRB tự ghi approval ledger đúng vai trò.

Chỉ khi G2_QUALITY_REPORT = PASS_G2_APPROVED mới ghi G2_STATUS = LOCKED.
Agent không được tự chạy lệnh phê duyệt. HMAC cục bộ không tự chứng minh
tính độc lập của Hội đồng; phải đối chiếu quyết định gốc.
```

---

## YÊU CẦU ÁP DỤNG KHI QUA CỔNG G2

```
• 8 tài liệu IRB đã soạn đầy đủ (Tài liệu 1–8)
• ICF tiếng Việt đủ 7 mục của mẫu (nội dung theo Helsinki 2024 §26)
• ICF tiếng Anh (dịch trung thành)
• Bảng rủi ro–lợi ích có phân loại mức nguy cơ
• DMP theo Luật 91/2025/QH15 (7 mục)
• Khai báo COI + AI đầy đủ
• 24 mục WHO Trial Registration Data Set 1.3.1 soạn sẵn
• Thử nghiệm đã đăng ký cùng chủ đề: kết quả tra ở phần ĐĂNG KÝ NGHIÊN CỨU
• Không PII trong bất kỳ tài liệu nào
• Không bịa số phê duyệt/mã đăng ký
• Mọi tài liệu đánh dấu "DRAFT — chờ phê duyệt"
• Disclaimer cuối mỗi tài liệu
☐ Số IRB thật → bác sĩ nộp + nhận [CHỜ BÁC SĨ]
☐ Số đăng ký NCT/PROSPERO → bác sĩ đăng ký [CHỜ BÁC SĨ]
☐ G2_STATUS: LOCKED → sau khi nhận số IRB thật [CHỜ BÁC SĨ]
```
> Kết quả kiểm THẬT của lần chạy này (guardrail R1-R7) nằm ở
> `G2_QUALITY_REPORT.md`, sinh SAU khối này — không phải chính khối trên.

**Bước tiếp theo:**
1. In hồ sơ, ký → nộp Hội đồng Đạo đức (lộ trình: {risk["irb_route"]})
2. Đăng ký nghiên cứu: {_dang_ky_tom_tat(meta, risk).replace("[CẦN — ", "").rstrip("]")}
3. Khi nhận quyết định IRB/IEC → người có thẩm quyền tự ghi ledger; hệ thống
   kiểm số/ngày/hiệu lực/phiên bản/đăng ký rồi mới có thể ghi G2 LOCKED
4. Chạy G3 song song: `python tools/run_g3_auto.py --study {study_name}`

---

*[BẢN NHÁP TỰ ĐỘNG — DRAFT Phiên bản 1.0] · Cần bác sĩ kiểm chứng.*
"""
    # 22/11/2026 (tính tái lập): giá trị WHO TRDS đã soạn và phiếu đồng ý đã soạn (toàn thân Tài liệu 4/5) từ study_meta
    doc = HSG.ap_trds(doc, HSG.trds_md(meta), bv)
    for _so, _ten in ((4, "tl4"), (5, "tl5")):
        if _ten in _ds:
            doc = HSG.thay_than_tai_lieu(doc, _so, _ds[_ten], bv)
    return bv.chen(doc, gop_khoang_trang=False) if _tu_chen else doc


# ════════════════════════════════════════════════════════════════════════════
# 4. GUARDRAIL R1-R7 CHO G2
# ════════════════════════════════════════════════════════════════════════════

def guardrail_check_g2(artifact: str) -> dict:
    errors, warnings = [], []

    # R1 — Không PII. VÁ 04/10/2026 (CHUNG-G): dùng bộ dò PII DÙNG CHUNG ở chế độ hồ sơ (số căn cước, thẻ BHYT, «ngày
    # sinh» + ngày cụ thể, nhãn tên người bệnh + tên) — cùng bộ mà g2_quality_gate chấm lại trên nội dung hiện hành.
    # Mẫu cũ «\d{9,12}» báo nhầm số điện thoại liên hệ HỢP LỆ của nghiên cứu viên/Hội đồng.
    pii_found = PII.quet_pii_van_ban(artifact, che_do=PII.HO_SO)
    if pii_found:
        errors.append(f"R1 🔴 Phát hiện PII tiềm năng — kiểm tra và xóa: {PII.tom_tat(pii_found)}")
    else:
        warnings.append("R1 ✅ Không phát hiện PII")

    # R2 — Không bịa số phê duyệt (chỉ flag nếu số xuất hiện dưới dạng "đã được cấp", không phải trong bảng prior art)
    # NCT từ ClinicalTrials.gov search là THẬT → không flag; chỉ flag nếu có vẻ tự gán cho đề tài này
    # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện LOW): regex
    # cũ chỉ khớp nhãn "Mã nghiên cứu:" — template ICF thật do
    # generate_g2_full_package() sinh ra KHÔNG dùng nhãn này (dùng "[Phiên bản
    # phê duyệt sẽ có số IRB — CẦN BỔ SUNG]"), nên R2 chưa từng có cơ hội khớp
    # với chính artifact nó bảo vệ — kiểm tra "chết". Nay khớp CẢ 2 nhãn thật
    # đang dùng trong template ("Mã nghiên cứu"/"số IRB"/"Số IRB").
    fake_irb = re.search(
        r'(?:Mã nghiên cứu|[Ss]ố IRB)[:\s]+(?!.*\[CẦN)([A-Z0-9][A-Z0-9\-/\.]{3,})',
        artifact)
    if fake_irb:
        errors.append(f"R2 🔴 Số nghiên cứu có vẻ bịa đặt: '{fake_irb.group(1)}' — dùng [CẦN BỔ SUNG]")
    else:
        warnings.append("R2 ✅ Không phát hiện số phê duyệt bịa (NCT trong bảng prior art là THẬT từ API)")

    # R3 — Không ghi APPROVED_EXTERNALLY; không tự claim đã LOCKED thật
    # G2_STATUS: LOCKED trong template hướng dẫn là hợp lệ; chỉ flag nếu claim thật
    if "APPROVED_EXTERNALLY" in artifact:
        errors.append("R3 🔴 Không được ghi APPROVED_EXTERNALLY — cần bằng chứng ngoài hệ thống")
    elif re.search(r'Trạng\s*thái\s*hiện\s*tại:\s*LOCKED', artifact, re.IGNORECASE):
        errors.append("R3 🔴 Không được tự claim G2 đã LOCKED — cần số IRB thật từ bác sĩ")
    else:
        # G2_STATUS: LOCKED trong khối hướng dẫn/template là hợp lệ — không flag
        warnings.append("R3 ✅ Không tự claim APPROVED/LOCKED (LOCKED trong template là hướng dẫn bác sĩ)")

    # LƯU Ý PHẠM VI CHUNG CHO R4/R5/R6/R6b (audit toàn diện G0-G10, 2026-07-30,
    # G2-F2): generate_g2_full_package() luôn in các nhãn/tiêu đề dưới đây VÔ
    # ĐIỀU KIỆN (không phụ thuộc design_code/dữ liệu bác sĩ) — 4 luật này CHỈ
    # có ý nghĩa thật khi văn bản bị XÓA/CẮT sau khi sinh (hand-edit làm mất
    # một mục), KHÔNG thể tự phát hiện "nội dung có đủ chất lượng cho đề tài
    # này hay không". "✅ PASS" ở đây = "cấu trúc còn nguyên", không phải "hồ
    # sơ đã sẵn sàng nộp Hội đồng" — xem g2_quality_gate.py (lớp kiểm chất
    # lượng riêng, có phân biệt DRAFT/READY/APPROVED) cho đánh giá đó.

    # R4/R5 — CHỈ THÔNG TIN (SỬA 17/10/2026): đòi ≥5 nhãn DRAFT và ≥10 ô [CẦN] phạt chính việc hoàn thiện hồ sơ — C1a
    # đã điền đến chỉ còn 8 ô chờ dữ kiện sau phê duyệt ⇒ guardrail FAIL ⇒ kiem_chi_tiet_he_nghien_cuu trục ① 🔴.
    # g2_quality_gate đã bỏ hai luật này khỏi G2-AUTO-01 từ 04/10/2026 (CHUNG-H); nay bộ sinh nhất quán. Độ sẵn sàng của
    # hồ sơ (ô trống thật, attestation, số phê duyệt) do g2_quality_gate chấm trên nội dung hiện hành.
    draft_count = artifact.count("DRAFT")
    can_count = artifact.count("[CẦN")
    warnings.append(f"R4 ℹ️ {draft_count} nhãn DRAFT (thông tin — hồ sơ hoàn thiện có thể ít nhãn hơn khuôn)")
    warnings.append(f"R5 ℹ️ còn {can_count} ô [CẦN...] chờ dữ kiện thật (thông tin — độ sẵn sàng do g2_quality_gate chấm)")

    # R6 — 7 mục ICF gốc đủ
    # 17/11/2026: đề tài XIN MIỄN phiếu đồng ý — thu_gon_icf_khi_xin_mien (15/11) thay phiếu bằng ghi chú «không áp dụng»
    # nhưng R6/R6b vẫn đòi đủ mục ⇒ MỌI đề tài xin miễn bị báo đỏ giả (đo trên BTM sinh lại 17/11). Có ghi chú miễn VÀ
    # có đơn xin miễn (TÀI LIỆU 9) ⇒ R6/R6b không áp dụng; ghi chú miễn mà KHÔNG có đơn ⇒ lỗi (phiếu bị bỏ không lý do).
    if _GHI_CHU_MIEN_ICF_RE.search(artifact):
        if la_ho_so_xin_mien_icf(artifact):
            warnings.append("R6/R6b ℹ️ không áp dụng — chủ nhiệm xin miễn phiếu đồng ý (đơn xin miễn ở TÀI LIỆU 9; Hội "
                            "đồng Đạo đức quyết định)")
        else:
            errors.append("R6 🔴 Phiếu đồng ý được thay bằng ghi chú xin miễn nhưng hồ sơ KHÔNG có đơn xin miễn "
                          "(TÀI LIỆU 9)")
        icf_sections = []
    else:
        icf_sections = ["MỤC ĐÍCH", "QUY TRÌNH", "RỦI RO", "LỢI ÍCH", "BẢO MẬT", "TỰ NGUYỆN", "LIÊN HỆ"]
    missing = [s for s in icf_sections if s not in artifact.upper()]
    if not icf_sections:
        pass
    elif missing:
        errors.append(f"R6 🔴 ICF thiếu mục: {', '.join(missing)}")
    else:
        warnings.append("R6 ✅ ICF đủ 7 mục của mẫu (nội dung theo Helsinki §26)")

    # R6b — 4 mục con BẮT BUỘC (Helsinki §26, MỌI thiết kế — không giới hạn
    # RCT) mà check R6 gốc bỏ sót (SỬA 2026-07-24, vòng lặp kiểm tra-hoàn
    # thiện vòng 15, phát hiện HIGH — trước đây R6 báo "✅ đủ 7 mục" dù ICF
    # thiếu hoàn toàn công khai COI/tài trợ, bồi thường tổn hại. Không kiểm
    # 6b/6d/6e ở đây vì 2 mục đó chỉ áp dụng khi thiết kế = rct — thiếu ở
    # cohort/cross_sectional/... là ĐÚNG chủ định, không phải lỗi).
    icf_subsections = {
        "1b. NGƯỜI THỰC HIỆN NGHIÊN CỨU": "trình độ chuyên môn người nghiên cứu (Helsinki §26)",
        "4b. NGUỒN TÀI TRỢ VÀ XUNG ĐỘT LỢI ÍCH": "công khai tài trợ/COI trong ICF (Helsinki §26)",
        "4c. HỖ TRỢ/BỒI DƯỠNG": "công khai hỗ trợ/bồi dưỡng khi tham gia (Helsinki §26)",
        "6c. BỒI THƯỜNG KHI CÓ TỔN HẠI": "bồi thường tổn hại (Helsinki §26)",
    }
    missing_sub = [label for marker, label in icf_subsections.items() if marker not in artifact]
    if _GHI_CHU_MIEN_ICF_RE.search(artifact):
        pass  # xin miễn phiếu đồng ý — đã xử lý ở R6
    elif missing_sub:
        errors.append(f"R6b 🔴 ICF thiếu mục con bắt buộc (Helsinki §26): {', '.join(missing_sub)}")
    else:
        warnings.append("R6b ✅ ICF đủ 4 mục con bắt buộc Helsinki §26 (1b/4b/4c/6c)")

    # R7 — Disclaimer
    # SỬA 2026-07-31 (audit tautology vòng 2): generate_g2_full_package() in
    # 'cần bác sĩ'/'kiểm chứng' VÔ ĐIỀU KIỆN ở nhiều vị trí cố định (header,
    # cuối Tài liệu 2, cuối ICF, footer) — không phụ thuộc design_code/topic/
    # risk hay bất kỳ dữ liệu bác sĩ nào (đã xác nhận thực nghiệm 3 bộ input
    # rct/cross_sectional/sr_ma đều PASS như nhau). R7 KHÔNG BAO GIỜ có thể
    # BLOCK qua pipeline thật; phạm vi thật chỉ là bắt tampering/truncation
    # SAU khi sinh — disclaimer LẼ RA phải luôn cố định (không nên biến
    # thiên theo đề tài), nên giữ nguyên hành vi. Cùng khuôn R7 đã đóng ở
    # G0/G1/G3/G6/G8/G9 trong đợt audit này.
    if "cần bác sĩ" not in artifact.lower() or "kiểm chứng" not in artifact.lower():
        errors.append("R7 🔴 Thiếu disclaimer")
    else:
        warnings.append("R7 ✅ Có disclaimer")

    return {"passed": len(errors) == 0, "errors": errors, "warnings": warnings}


# ════════════════════════════════════════════════════════════════════════════
# 5. XUẤT DOCX
# ════════════════════════════════════════════════════════════════════════════

def export_docx_g2(artifact_md: str, study_name: str, out_dir: Path) -> Optional[Path]:
    """Xuất Word của A3 qua CỬA RA WORD CHUNG.

    06/12/2026 — thay bộ dựng riêng của cổng (in nguyên «>», «**», «`», «[x]», bảng Markdown thành chữ, đề mục không
    mang cấp ⇒ Mục lục/ngăn Điều hướng trống) — nguyên nhân gốc Word artifact chưa đạt chuẩn trình bày; mọi cổng nay
    ra Word qua MỘT đường `xuat_docx_chuan.xuat_word`."""
    try:
        import xuat_docx_chuan as XDC  # noqa: PLC0415

        return XDC.xuat_word(artifact_md, Path(out_dir) / f"G2_A3_ETHICS_PACKAGE_{study_name}.docx")
    except ImportError:
        print("  ⚠ python-docx không cài — bỏ qua xuất DOCX")
        return None
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠ Lỗi xuất DOCX: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# 6. CHECKPOINT G2
# ════════════════════════════════════════════════════════════════════════════

def write_g2_checkpoint(study_name: str, out_dir: Path, design_code: str,
                         risk: dict, registry: Optional[dict], guardrail: dict,
                         artifact_path: Path, docx_path: Optional[Path],
                         registration_path: Path,
                         design_ambiguous: bool = False,
                         sinh_lai: Optional[dict] = None) -> Path:
    cp = {
        "study": study_name, "gate": "G2",
        "gate_status": "DRAFT — CHỜ BÁC SĨ NỘP IRB VÀ NHẬN SỐ PHÊ DUYỆT",
        "generated_at": datetime.now().isoformat(),
        "quality_contract_version": G2Q.QUALITY_CONTRACT_VERSION,
        "g2_status": "PENDING",
        "g2_irb_number": None,
        "g2_approval_date": None,
        "g2_icf_version": None,
        "g2_registration": None,
        # Audit 2026-07-11: truyền tiếp cờ "thiết kế chưa xác nhận" từ G1 (đã có ở G3
        # từ 2026-07-08) — để G4/G9 hoặc bác sĩ đọc checkpoint biết mức nguy cơ/lộ
        # trình IRB ở trên có thể cần tính lại nếu thiết kế đổi.
        "design_ambiguous": design_ambiguous,
        "design_code": design_code,
        "risk_level": risk["risk_level"],
        "irb_route": risk["irb_route"],
        "registration_required": risk["registration"],
        "register_where": risk["register_where"],
        "icf_required": risk["icf_required"],
        # K9 (14/11/2026): loại can thiệp RCT dùng để chọn bảng rủi ro — PI chốt hay máy suy (khi máy suy: cần PI xác nhận).
        **({"loai_can_thiep": risk["_loai_can_thiep"]} if risk.get("_loai_can_thiep") else {}),
        # VÁ 2026-07-28: khối MÁY-ĐỌC-ĐƯỢC đầy đủ, giữ nguyên 3 trạng thái của hợp
        # đồng `trial_registry` (CHƯA TRA ĐƯỢC ≠ đã tra & 0 hồ sơ ≠ có prior art).
        "clinicaltrials": TR.checkpoint_block(registry),
        # Hai khóa cũ giữ lại cho tương thích ngược, nhưng KHÔNG còn nói dối:
        # `clinicaltrials_found` trước đây là `len(ct_trials)` nên tra thất bại ghi
        # thành 0 — không phân biệt được với "đã tra, không có". Nay None = CHƯA TRA.
        "clinicaltrials_found": (registry or {}).get("n_trials") if (registry or {}).get("checked") else None,
        "clinicaltrials_checked": bool((registry or {}).get("checked")),
        "clinicaltrials_samples": [
            {"nct_id": t.get("nct_id"), "title": (t.get("title") or "")[:80], "url": t.get("url")}
            for t in ((registry or {}).get("trials") or [])[:5]
        ],
        "guardrail": {"passed": guardrail["passed"], "errors": guardrail["errors"]},
        "artifacts": {
            "A3_markdown": str(artifact_path),
            "A3_docx": str(docx_path) if docx_path else None,
            "registration_draft": str(registration_path),
        },
        "documents_generated": [
            "TL1 — Đơn xin phê duyệt IRB",
            "TL2 — Tóm tắt đề cương (lay summary)",
            "TL3 — Bảng rủi ro–lợi ích",
            "TL4 — ICF tiếng Việt (7 mục, nội dung theo Helsinki §26)",
            "TL5 — ICF tiếng Anh",
            "TL6 — DMP (Luật 91/2025/QH15)",
            "TL7 — Checklist nộp Hội đồng",
            "TL8 — Khai báo COI + Tài trợ + AI",
            "WHO TRDS 1.3.1 — bản nháp đủ 24 mục",
        ],
        "pending_doctor_actions": [
            "Điền [CẦN BỔ SUNG] trong tất cả tài liệu (tên, đơn vị, liên lạc, cỡ mẫu...)",
            "Ký Đơn xin phê duyệt (Tài liệu 1) + Trưởng đơn vị xác nhận",
            "Nộp hồ sơ lên Hội đồng Đạo đức (lộ trình: " + risk["irb_route"] + ")",
            "Đăng ký nghiên cứu: " + risk["register_where"],
            "Người có thẩm quyền IRB tự ghi số/ngày/hiệu lực + phiên bản protocol/ICF "
            "+ trạng thái đăng ký vào approval ledger",
        ],
        "lock_instruction": (
            "Chỉ mở khi G2_QUALITY_REPORT=PASS_G2_APPROVED; agent không được "
            "tự chạy tools/approve_gate.py."
        ),
        "next_gate": "G3 (Cỡ mẫu) — chạy SONG SONG với G2 (không cần chờ G2 LOCKED)",
        "note": "G5 (thu thập dữ liệu THẬT) chỉ mở sau khi G2 LOCKED",
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    if sinh_lai:
        # 14/11/2026 (K6): khối MÁY-ĐỌC-ĐƯỢC cho biết lượt này sinh lại hay GIỮ bản đã biên tập, vì sao, và cờ cần dùng —
        # chỉ để báo (KHÔNG phải needs_input: giữ bản đã biên tập là trạng thái bình thường của đề tài thật).
        cp["sinh_lai"] = sinh_lai
    cp_path = out_dir / "G2_checkpoint.json"
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return cp_path


# ════════════════════════════════════════════════════════════════════════════
# 7. MAIN
# ════════════════════════════════════════════════════════════════════════════

def _quy_trinh_de_tai(out_dir: Path) -> list:
    """Các dòng `_quy-trinh-du-lieu.csv` của đề tài ([] nếu chưa có hoặc đọc lỗi)."""
    try:
        import quy_trinh_du_lieu as QTD  # noqa: PLC0415
        dong, _cot, loi = QTD.doc_bang(Path(out_dir))
    except Exception:  # noqa: BLE001
        return []
    return [] if loi or not dong else list(dong)


def _thu_muc_de_tai(study: str) -> Path:
    """Thư mục đề tài exports/<study>/ — neo theo GỐC REPO y khoa (_REPO_ROOT), KHÔNG theo thư mục đang đứng.

    06/10/2026: bản cũ dùng Path("exports")/study ⇒ chạy `python medical-ebm-automation/tools/run_gN_auto.py` từ repo
    gốc (đúng lệnh vài agent hướng dẫn) đẻ exports/ ở repo gốc, trong khi G3–G10 (BASE/"exports") đọc
    medical-ebm-automation/exports/ ⇒ hồ sơ MỘT đề tài tách làm hai nơi. Test cô lập bằng cách vá _REPO_ROOT.
    """
    return _REPO_ROOT / "exports" / study


def main():
    parser = argparse.ArgumentParser(
        description="G2 Auto — Tự động hóa cổng G2: Đạo đức & Đăng ký nghiên cứu"
    )
    parser.add_argument("--study",  required=True,
                        help="Mã đề tài (cùng với --study ở G0/G1)")
    parser.add_argument("--topic",  default=None,
                        help="Chủ đề nghiên cứu (nếu không có G0 checkpoint)")
    parser.add_argument("--design", default=None,
                        choices=list(RISK_PROFILES.keys()),
                        help="Loại thiết kế (mặc định: đọc từ G1 checkpoint)")
    # Đối xứng với run_g0_auto.py: cho phép chạy hoàn toàn offline. Hồ sơ vẫn sinh
    # ra, nhưng mục prior art được dán nhãn CHƯA TRA ĐƯỢC (không giả vờ đã tra).
    # THÊM 2026-09-01: rào chống đè hồ sơ đạo đức đã biên tập (xem khối trước
    # md_path.write_text). Ca thật cùng ngày: tái sinh G2 trên C1a đè mất 45 dòng
    # ICF/mô tả nghiên cứu đã biên tập tay — cùng nguy cơ đã chặn ở G4.
    # 14/11/2026 (K6): thêm bí danh CHUNG «--regenerate» (G4 nhận cùng tên) — giữ nguyên cờ cũ.
    parser.add_argument("--regenerate-artifact", "--regenerate", dest="regenerate_artifact", action="store_true",
                        help="Ép sinh lại hồ sơ đạo đức từ template dù bản đang có đã được sửa tay "
                             "(bản cũ vẫn được sao lưu .bak-* trước khi đè). Bí danh chung với G4: --regenerate")
    parser.add_argument("--skip-registry", action="store_true",
                        help="Bỏ qua tra ClinicalTrials.gov (offline). Hồ sơ sẽ ghi rõ "
                             "CHƯA TRA ĐƯỢC, không được đọc thành 'chưa ai làm'.")
    parser.add_argument("--repo-root", default=None,
                        help="Gốc repo chứa exports/ (mặc định: repo y khoa chứa công cụ này — KHÔNG theo thư mục đang "
                             "đứng). Dùng cho test cô lập hoặc bản sao đo thử.")
    args = parser.parse_args()
    if args.repo_root:
        global _REPO_ROOT
        _REPO_ROOT = Path(args.repo_root).resolve()

    run_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    print(f"\n{'='*65}")
    print(f"  G2 AUTO — {study}")
    print(f"  Thời gian: {run_date}")
    print(f"{'='*65}\n")

    out_dir = _thu_muc_de_tai(study)
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out_dir, "G2")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out_dir, "G2")
    out_dir.mkdir(parents=True, exist_ok=True)

    # ── Bước 1: Đọc G0 + G1 checkpoint ──
    topic = args.topic or study
    base_query = ""  # truy vấn TIẾNG ANH do G0 tính — dùng để tra đăng ký
    design_code = args.design or "cohort"
    design_primary, reporting_std = DESIGN_DEFAULTS[design_code]
    n_sr, n_rct = 0, 0
    evidence_level = ""

    print("📂 Bước 1/7: Đọc G0 + G1 checkpoints...")
    g0_cp_path = out_dir / "G0_checkpoint.json"
    if g0_cp_path.exists():
        g0 = json.loads(g0_cp_path.read_text(encoding="utf-8"))
        topic = g0.get("topic", topic) or topic
        # SỬA: g0.get("pubmed_results", {}) chỉ dùng default {} khi KHÔNG có
        # key — nếu checkpoint có "pubmed_results": null, .get() vẫn trả
        # None, rồi .get("n_sr") trên None crash AttributeError.
        pub_results = g0.get("pubmed_results") or {}
        n_sr  = pub_results.get("n_sr", 0)
        n_rct = pub_results.get("n_rct", 0)
        evidence_level = g0.get("evidence_level", "")
        # ★ VÁ 2026-07-28: đọc `base_query` — truy vấn TIẾNG ANH mà G0 ĐÃ tính và ĐÃ
        # ghi sẵn vào checkpoint này. Trước đây G2 bỏ qua khóa đó và tự bóc dấu
        # `topic` tiếng Việt để tra ClinicalTrials.gov, nên gần như luôn trả 0 hồ sơ
        # (đo thật: "long nguoi benh ngoai" → 0 vs "outpatient patient satisfaction
        # hospital" → 1422). Hồ sơ đạo đức vì thế khẳng định sai là "chưa ai làm".
        base_query = (g0.get("base_query") or "").strip()
        print(f"  → G0: topic='{topic[:50]}', {n_sr} SR, {n_rct} RCT")
        if base_query:
            print(f"  → G0 base_query (EN, dùng để tra đăng ký): '{base_query[:70]}'")
        else:
            print("  ⚠ G0 checkpoint KHÔNG có `base_query` (checkpoint cũ hoặc G0 dừng "
                  "sớm) — lùi về dùng topic để tra đăng ký. Nếu topic là tiếng Việt, "
                  "kết quả gần như chắc chắn là 0: chạy lại G0 (có --query-en) để có "
                  "truy vấn tiếng Anh thật.")

    g1_cp_path = out_dir / "G1_checkpoint.json"
    design_ambiguous = False
    specialist_modules: list = []
    if g1_cp_path.exists():
        g1 = json.loads(g1_cp_path.read_text(encoding="utf-8"))
        # SỬA 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 15, phát hiện
        # MEDIUM): G7/G8/G9 đều đọc lại cờ specialist_modules do
        # run_g1_auto.py::detect_specialist_modules() gắn vào G1 checkpoint để
        # bổ sung yêu cầu báo cáo (CHEERS/COREQ) — G2 là cổng DUY NHẤT trong
        # chuỗi G0-G10 bỏ qua tín hiệu này, nên Bảng rủi ro–lợi ích/ICF/DMP
        # không phản ánh gánh nặng/rủi ro riêng của cấu phần kinh tế/định tính
        # bổ sung (vd câu hỏi chi phí nhạy cảm, ghi âm phỏng vấn).
        specialist_modules = g1.get("specialist_modules") or []
        design_code_raw    = g1.get("design", {}).get("internal_code")
        design_primary_raw = g1.get("design", {}).get("primary")
        reporting_std_raw  = g1.get("design", {}).get("reporting_standard")
        # Audit 2026-07-11: G1 gán design_code làm PLACEHOLDER TẠM khi lĩnh vực bão hòa
        # cả RCT lẫn SR/MA (bác sĩ CHƯA xác nhận), gắn cờ "ambiguous" trong checkpoint —
        # G3 đã đọc cờ này và cảnh báo (2026-07-08); G2 trước đây KHÔNG đọc, nên phân
        # loại rủi ro/lộ trình IRB có thể chạy trên thiết kế chưa xác nhận mà không ai biết.
        design_ambiguous = bool(g1.get("design", {}).get("ambiguous", False))
        # SỬA: dict.get(key, default) chỉ dùng default khi KHÔNG có key —
        # nếu checkpoint có key nhưng giá trị là null (JSON "null"/Python
        # None — thường gặp khi ghi checkpoint dở dang/lỗi), .get() vẫn trả
        # None chứ không phải default, khiến design_primary.lower()/[:50]
        # crash với TypeError ngay bước đọc checkpoint, chưa kịp tính toán gì.
        # SỬA: --design CLI trước đây luôn thắng design_code_raw (từ G1) mà
        # không cảnh báo gì nếu 2 giá trị khác nhau — nếu bác sĩ gõ nhầm cờ
        # --design, hồ sơ IRB sẽ định tuyến sai lộ trình mà không có tín hiệu
        # nào để phát hiện. Nay cảnh báo rõ khi có chênh lệch.
        if args.design and design_code_raw and args.design != design_code_raw:
            print(f"  ⚠️  --design={args.design} (tham số) KHÁC với thiết kế G1 đã suy luận "
                  f"({design_code_raw}) — đang dùng --design theo yêu cầu. Kiểm tra lại nếu "
                  "đây không phải chủ đích (vd gõ nhầm cờ).")
        design_code    = args.design or design_code_raw or design_code
        design_primary = design_primary_raw or design_primary
        reporting_std  = reporting_std_raw or reporting_std
        print(f"  → G1: design_code={design_code}, design='{design_primary[:50]}'")
    else:
        print(f"  → Không tìm thấy G1 checkpoint; dùng design_code={design_code}")
        if not args.design:
            # VÁ 04/10/2026 (CHUNG-F): «cohort» là mặc định MÁY, không phải quyết định — đánh dấu mơ hồ để G2-AUTO-06
            # giữ REVIEW thay vì chấm hồ sơ như thể thiết kế đã chốt.
            design_ambiguous = True
            print("  ⚠️  Không có G1 và không có --design — «cohort» chỉ là mặc định máy; thiết kế bị đánh dấu MƠ HỒ.")

    # SỬA (tự động hóa thêm): G2 và G3 chạy song song theo thiết kế, nhưng
    # nếu bác sĩ đã chạy G3 TRƯỚC (thứ tự hoàn toàn hợp lệ), N thật đã có
    # sẵn — trước đây G2 chỉ đọc G0+G1, luôn để "[CẦN — chờ G3]" cứng dù dữ
    # liệu đã có trong tay. Nay đọc thêm G3 nếu tồn tại, không bắt buộc.
    n_adjusted = 0
    g3_cp_path = out_dir / "G3_checkpoint.json"
    if g3_cp_path.exists():
        try:
            g3 = json.loads(g3_cp_path.read_text(encoding="utf-8"))
            # SỬA 2026-07-31: dùng confirmed_n khi chủ nhiệm/Hội đồng đã chốt N —
            # cùng lỗi vừa vá ở run_g4_auto.py. Hồ sơ IRB và ICF phải ghi cỡ mẫu
            # THẬT SẼ TUYỂN, không phải N tối thiểu theo công thức: người tham gia
            # đọc ICF cần biết quy mô thật, và Hội đồng duyệt trên số thật.
            _confirmed = int(g3.get("confirmed_n") or 0)
            n_adjusted = _confirmed or int(g3.get("n_adjusted") or 0)
            if n_adjusted > 0:
                _src = "confirmed_n (chủ nhiệm/Hội đồng chốt)" if _confirmed else "n_adjusted"
                print(f"  → G3: đã có cỡ mẫu thật N={n_adjusted} từ {_src} — tự điền vào ICF/đăng ký")
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            n_adjusted = 0

    # study_meta.json giữ những gì G0/G1 đã chốt (chủ nhiệm, PICO, tiêu chí,
    # bối cảnh) — đọc để hồ sơ IRB không bắt bác sĩ gõ lại thứ hệ thống đã biết.
    _study_meta_for_g2 = None
    _meta_path = out_dir / "study_meta.json"
    if _meta_path.exists():
        try:
            _study_meta_for_g2 = json.loads(_meta_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            _study_meta_for_g2 = None

    # ── Bước 2: Risk profile ──
    print("\n⚖️  Bước 2/7: Xác định mức nguy cơ và lộ trình IRB...")
    risk = get_risk_profile(design_code, design_primary)
    # 15/11/2026 (bác sĩ chọn «G2 thôi gieo + ghim cần dấu người», thẩm định #277): KHÔNG gieo `design_code` nữa —
    # đó là ô «bác sĩ ghim» của G1; thiết kế máy suy nằm ở đó làm G1 chạy lại tự gỡ cờ thiết kế mơ hồ mà không ai xác
    # nhận. Bản sao thiết kế G2 dùng nằm ở G2_checkpoint.json → design_code (tra cứu ở đó).
    # Thẩm định #281 (Đ2): KHÔNG ghi thêm khoá máy nào vào study_meta.json — đổi byte tệp này làm biên bản hội đồng
    # băm study_meta thành «cũ» (C1a: 2 biên bản xử lý G1 còn hiệu lực) dù nội dung PI không đổi.
    _study_meta_for_g2 = GC.ensure_study_meta(
        out_dir,
        seed={"title": topic},
    )
    risk = ap_thu_nghiem(risk, design_code, _study_meta_for_g2)
    risk = ap_quyet_dinh_dang_ky(risk, _study_meta_for_g2)
    risk = ap_loai_can_thiep(risk, design_code, _study_meta_for_g2, topic)
    risk = ap_nguon_du_lieu(risk, design_code, _study_meta_for_g2)
    risk = ap_xin_mien_icf(risk, design_code, _study_meta_for_g2)
    risk = ap_loi_ich_theo_muc_tieu(risk, design_code, _study_meta_for_g2)
    print(f"  → Mức nguy cơ: {risk['risk_level']}")
    print(f"  → Lộ trình IRB: {risk['irb_route']}")
    print(f"  → Đăng ký: {risk['registration']}")
    if risk.get("_fallback_warning"):
        print(f"  {risk['_fallback_warning']}")
    if risk.get("_loai_can_thiep"):
        _lct = risk["_loai_can_thiep"]
        _mo_ta_lct = " + ".join(LOAI_CAN_THIEP_RCT[m] for m in _lct["loai"]) or "CHƯA RÕ — Bảng rủi ro liệt kê để PI chọn"
        print(f"  → Loại can thiệp (RCT): {_mo_ta_lct} ({_lct['nguon']}"
              + ("" if _lct["da_chot"] else " — [CẦN PI XÁC NHẬN: gate_params.G2.intervention_type]") + ")")
    if design_ambiguous:
        print(f"  ⚠️  [CẦN BÁC SĨ XÁC NHẬN THIẾT KẾ TRƯỚC KHI DÙNG] — G1 gán `{design_code}` "
              "làm PLACEHOLDER TẠM (lĩnh vực bão hòa cả RCT lẫn SR/MA, bác sĩ CHƯA xác nhận "
              "— xem G1 A2 §khoảng trống). Mức nguy cơ/lộ trình IRB/loại đăng ký ở trên có "
              "thể phải tính LẠI nếu bác sĩ chọn thiết kế khác.")

    # ── Bước 3: Tra ClinicalTrials.gov (prior art) ──
    print("\n🔍 Bước 3/7: Tra ClinicalTrials.gov (prior art)...")
    registry_query = base_query or topic
    if args.skip_registry:
        # 22/11/2026 (tính tái lập): đã từng tra THẬT (kết quả lưu ở G2_checkpoint) ⇒ dùng lại kết quả đó, ghi đúng ngày
        # tra — không lùi hồ sơ về «CHƯA TRA ĐƯỢC» chỉ vì lượt sinh lại chạy ngoại tuyến.
        try:
            _cp_cu = json.loads((out_dir / "G2_checkpoint.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cp_cu = {}
        # 19/12/2026: checkpoint cũ thiếu cỡ mẫu/năm/pha ⇒ lấy lại từ bản hồ sơ hiện có (cùng lần tra thật), không được
        # thì bảng ghi rõ «chưa lưu» — không lặng lẽ thành «? | ? | —».
        try:
            _ho_so_cu = (out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md").read_text(encoding="utf-8")
        except OSError:
            _ho_so_cu = ""
        registry = (HSG.dang_ky_tu_checkpoint(_cp_cu, _ho_so_cu)
                    or TR.empty_registry(registry_query, "bị bỏ qua bằng --skip-registry"))
        print("  ⏭  Bỏ qua theo yêu cầu (--skip-registry)"
              + (f" — dùng lại lần tra thật {str(registry.get('checked_at'))[:10]}" if registry.get("checked") else ""))
    else:
        print(f"  → Truy vấn: '{registry_query[:70]}'")
        registry = lookup_prior_art(registry_query)
    for line in TR.console_summary(registry):
        print(line)

    # ── Bước 4: Sinh hồ sơ G2 ──
    print("\n✍️  Bước 4/7: Sinh trọn bộ hồ sơ G2 (8 tài liệu)...")
    artifact_md = generate_g2_full_package(
        topic=topic, study_name=study, design_code=design_code,
        design_primary=design_primary, reporting_std=reporting_std,
        n_sr=n_sr, n_rct=n_rct, evidence_level=evidence_level,
        registry=registry, risk=risk, run_date=run_date,
        n_adjusted=n_adjusted, specialist_modules=specialist_modules,
        meta=_study_meta_for_g2, quy_trinh=_quy_trinh_de_tai(out_dir), bao_ve=(_bv := HSG.BaoVe()),
    )
    # Hồ sơ này in ra để nộp Hội đồng, nên phải đọc như văn bản khoa học do
    # người viết: bỏ dấu ngắt kiểu máy và ký tự vẽ khung, GIỮ nguyên ô trống chờ
    # điền và mọi số liệu (tools/vn_prose_style.py).
    artifact_md = thu_gon_icf_khi_xin_mien(artifact_md, design_code, _study_meta_for_g2)
    artifact_md = _VNSTYLE.clean_generated_prose(artifact_md)
    # 22/11/2026: văn bản đã soạn/dữ kiện nguyên văn vào SAU chuẩn hoá — giữ đúng từng ký tự (tools/ho_so_g2_da_soan.py)
    artifact_md = _bv.chen(artifact_md)
    for _la in HSG.khoi_la(_study_meta_for_g2):
        print(f"  ⚠ gate_params.G2.da_soan có khối lạ «{_la}» — không dùng (tên hợp lệ: tools/ho_so_g2_da_soan.KHOI)")
    md_path = out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md"
    # ★ BẢN NHÁP ĐĂNG KÝ WHO TRDS DỰNG TRƯỚC RÀO CHỐNG ĐÈ (vá 27/09/2026): bản nháp sinh HOÀN TOÀN từ dữ kiện PI đã ghim
    # trong study_meta (G0/G1) + nguy cơ/cỡ mẫu vừa tính, không chứa văn bản bác sĩ biên tập. Trước đây nó nằm SAU rào,
    # nên khi hồ sơ đạo đức đã được biên tập (rào từ chối, mã 2) bản nháp không bao giờ được làm mới: C1a giữ bản 31/07
    # với mục #13/14/19/20 trống dù study_meta đã ghim đủ từ 02/09 ⇒ G2-AUTO-08 REVIEW mãi. Nội dung mục đổi ⇒ sao lưu
    # bản cũ .bak-* trước (bỏ qua dấu thời gian để không đẻ bản sao mỗi lượt chạy).
    registration_path = out_dir / f"G2_REGISTRATION_DRAFT_{study}.json"
    try:
        dk_cu = json.loads(registration_path.read_text(encoding="utf-8")) if registration_path.exists() else None
    except (OSError, ValueError):
        dk_cu = None
    dk_cu_tho = registration_path.read_text(encoding="utf-8") if registration_path.exists() else None
    registration_path = G2Q.build_registration_draft(
        study=study,
        topic=topic,
        design_code=design_code,
        design_primary=design_primary,
        risk=risk,
        n_target=n_adjusted or None,
        out_dir=out_dir,
        generated_at=datetime.now().isoformat(),
        meta=_study_meta_for_g2,
    )
    dk_moi = json.loads(registration_path.read_text(encoding="utf-8"))
    if dk_cu_tho is not None and (not isinstance(dk_cu, dict) or dk_cu.get("items") != dk_moi.get("items")):
        bak_dk = registration_path.with_name(
            registration_path.name + f".bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        bak_dk.write_text(dk_cu_tho, encoding="utf-8", newline="\n")
        print(f"  → Sao lưu bản nháp đăng ký cũ: {bak_dk.name}")
    print(f"  → WHO TRDS 24 mục: {registration_path}")
    # ★ RÀO CHỐNG ĐÈ MẤT HỒ SƠ ĐẠO ĐỨC ĐÃ BIÊN TẬP (01/09/2026) — cùng luật với
    # SAP ở G4: bản đang có ĐẦY ĐỦ HƠN bản máy sắp sinh (ít nhãn [CẦN hơn) → TỪ
    # CHỐI đè, mã 2; muốn sinh lại có chủ đích → --regenerate-artifact; mọi lần
    # đè đều sao lưu .bak-* trước. Ca thật: tái sinh G2 trên C1a đè mất 45 dòng
    # ICF/mô tả nghiên cứu/khảo sát PubMed đã biên tập tay — file vẫn hợp lệ,
    # guardrail vẫn PASS, chỉ có người đọc kỹ mới thấy nội dung đã bay.
    # SỬA 11/10/2026 (G10 trước dữ liệu trên C1a): nhánh từ chối cũ thoát NGAY, trước Bước 7 ⇒ hồ sơ đã biên tập (luôn
    # có ở đề tài thật: PI phải điền ô trống) làm G2_checkpoint.json không bao giờ làm tươi được ⇒ pipeline_freshness
    # xếp G2 «cũ hơn thượng nguồn» vĩnh viễn ⇒ G10-AUTO-03 CHẶN mọi gói G10 (kể cả gói trình Hội đồng). Nay GIỮ
    # NGUYÊN hồ sơ từng byte và vẫn thoát mã 2, nhưng chấm guardrail + bộ chấm G2 trên CHÍNH bản đã biên tập và ghi lại
    # checkpoint theo thượng nguồn hiện hành; nội dung lệch thượng nguồn vẫn bị bắt bằng phép chấm SỐNG.
    # SỬA 14/11/2026 (K6, giả lập đề tài RCT): phép ĐẾM nhãn coi hồ sơ máy sinh cho thiết kế CŨ (chưa ai sửa) là «bác
    # sĩ đã biên tập» chỉ vì hồ sơ RCT nhiều mục hơn (91 vs 92 nhãn) ⇒ từ chối sinh lại sau khi PI đổi thiết kế. Nay nhận
    # biết «đã sửa tay» bằng DẤU SHA-256 của bản máy ghi lần trước (tools/dau_may_sinh.py): khớp ⇒ sinh lại; lệch ⇒
    # giữ; chưa có dấu (hồ sơ cũ, vd C1a) ⇒ luật đếm cũ, hành vi cũ nguyên vẹn.
    giu_ban_bien_tap = False
    quyet_dinh_de: dict = {}
    dau_vao_sinh = {"design_code": design_code, "n": n_adjusted or None}
    if md_path.exists():
        ban_cu = md_path.read_text(encoding="utf-8")
        bak = md_path.with_name(md_path.name + f".bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        bak.write_text(ban_cu, encoding="utf-8", newline="\n")
        print(f"  → Sao lưu hồ sơ đạo đức hiện có: {bak.name}")
        # 04/10/2026: OR thêm tổng ô trống theo hợp đồng chung (G2Q.placeholder_total — gồm «___», «[TÊN ĐƠN VỊ —
        # CẦN BỔ SUNG]», «[sẽ/sẽ không]»…): bác sĩ điền «Thời gian lưu: ___ năm» không đổi số «[CẦN» nên rào cũ không
        # thấy và đè mất. Giữ nguyên điều kiện cũ ⇒ rào chỉ CHẶT hơn. (Từ 14/11/2026 chỉ dùng khi hồ sơ CHƯA có dấu.)
        tong_cu, tong_moi = G2Q.placeholder_total(ban_cu), G2Q.placeholder_total(artifact_md)
        try:
            _cp_g2_cu = json.loads((out_dir / "G2_checkpoint.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cp_g2_cu = {}
        quyet_dinh_de = DMS.quyet_dinh_ghi_de(
            md_path, ban_cu, dau_vao_sinh,
            ep_sinh_lai=bool(getattr(args, "regenerate_artifact", False)),
            cu_day_du_hon_theo_luat_cu=(ban_cu.count("[CẦN") < artifact_md.count("[CẦN") or tong_cu < tong_moi),
            chi_tiet_luat_cu=(f"{ban_cu.count('[CẦN')} vs {artifact_md.count('[CẦN')} nhãn [CẦN...]; "
                              f"{tong_cu} vs {tong_moi} ô trống theo hợp đồng chung"),
            # «Không hạ cấp quyết định đã ký»: chữ ký xác minh được HOẶC (chiều bảo toàn, máy thiếu khoá/niêm phong
            # hỏng) bản ghi APPROVED trùng SHA-256 nội dung hiện tại ⇒ GIỮ (sửa sau thẩm định #248).
            da_ky=lambda: (GC.ledger_approved("G2", study, md_path, repo_root=_REPO_ROOT)
                           or DMS.so_cai_co_duyet_trung_noi_dung(
                               _REPO_ROOT / "exports" / study / "approval_ledger.json", "G2", md_path)),
            thiet_ke_cu_checkpoint=(_cp_g2_cu.get("design_code") if isinstance(_cp_g2_cu, dict) else None),
        )
        if quyet_dinh_de["giu"]:
            print(f"⛔ TỪ CHỐI đè hồ sơ đạo đức: {quyet_dinh_de['ly_do']}.")
            if quyet_dinh_de["doi"]:
                print(f"   ⚠ Đầu vào đã đổi kể từ lần máy sinh: {quyet_dinh_de['mo_ta_doi']} — bản đã biên tập có thể "
                      "KHÔNG còn khớp thiết kế/cỡ mẫu hiện hành; PI rà lại hoặc sinh lại có chủ đích.")
            print(f"   Muốn sinh lại từ template CÓ CHỦ ĐÍCH: python3 tools/run_g2_auto.py --study {study} --regenerate "
                  "(bí danh cũ --regenerate-artifact; bản cũ vẫn được sao lưu .bak-* ở trên).")
            print("   Chỉ cần bản .docx CHUẨN TRÌNH BÀY từ bản đã biên tập (không sinh lại nội dung):\n"
                  f"     python3 tools/xuat_docx_chuan.py --study {study}")
            print("   ↻ Giữ NGUYÊN hồ sơ đã biên tập; vẫn làm mới G2_checkpoint.json theo thượng nguồn hiện hành.")
            giu_ban_bien_tap = True
            artifact_md = ban_cu
        elif quyet_dinh_de["ghi_chu"]:
            print(f"  ↻ {quyet_dinh_de['ghi_chu']}.")
    if not giu_ban_bien_tap:
        md_path.write_text(artifact_md, encoding="utf-8", newline="\n")
        print(f"  → Lưu: {md_path} ({len(artifact_md)//1000}KB)")
        DMS.ghi_dau(md_path, artifact_md, dau_vao_sinh, "run_g2_auto.py")
    # VÁ 04/10/2026 (soát từng cổng, G2-03 / QĐ-4): thử nghiệm can thiệp cần kế hoạch an toàn RIÊNG. Máy chỉ dựng KHUNG
    # (tiêu đề + ô [CẦN]) khi tệp chưa có — KHÔNG BAO GIỜ ghi đè bản chủ nhiệm đã điền.
    if G2Q.can_ke_hoach_an_toan(design_code, _study_meta_for_g2):
        ke_hoach = out_dir / G2Q.ten_ke_hoach_an_toan(study)
        if not ke_hoach.exists():
            ke_hoach.write_text(G2Q.khung_ke_hoach_an_toan(study), encoding="utf-8", newline="\n")
            print(f"  → Dựng khung kế hoạch an toàn (chủ nhiệm điền): {ke_hoach}")
        else:
            print(f"  → Giữ nguyên kế hoạch an toàn đã có: {ke_hoach.name}")
        # 15/12/2026 — DAMOCLES 2005: mục 4 khai CÓ lập hội đồng giám sát dữ liệu ⇒ dựng khung hiến chương (chỉ khi
        # chưa có tệp; không bao giờ ghi đè bản đã điền).
        if DMC.lap_dmc_theo_ke_hoach(out_dir, study) is True:
            hien_chuong = out_dir / DMC.ten_hien_chuong(study)
            if not hien_chuong.exists():
                hien_chuong.write_text(DMC.khung_hien_chuong(study), encoding="utf-8", newline="\n")
                print(f"  → Dựng khung hiến chương hội đồng giám sát dữ liệu (chủ nhiệm điền): {hien_chuong}")

    # ── Bước 5: Guardrail ──
    print("\n🛡️  Bước 5/7: Kiểm guardrail R1-R7...")
    guardrail = guardrail_check_g2(artifact_md)
    for msg in guardrail["warnings"]:
        print(f"  {msg}")
    for err in guardrail["errors"]:
        print(f"  {err}")
    status = "✅ PASS" if guardrail["passed"] else f"⚠ {len(guardrail['errors'])} LỖI"
    print(f"  → Guardrail: {status}")

    # ── Bước 6: DOCX ──
    print(f"\n📄 Bước 6/7: Xuất DOCX ({len(artifact_md.split(chr(10)))} dòng)...")
    if giu_ban_bien_tap:
        # Bản đã biên tập: .docx chuẩn do xuat_docx_chuan.py dựng — không đè bằng khuôn máy.
        docx_path = md_path.with_suffix(".docx") if md_path.with_suffix(".docx").exists() else None
        print("  → Giữ .docx hiện có (hồ sơ đã biên tập)")
    else:
        docx_path = export_docx_g2(artifact_md, study, out_dir)
    if docx_path:
        print(f"  → Lưu: {docx_path}")

    # ── Bước 7: Checkpoint ──
    print("\n💾 Bước 7/7: Ghi checkpoint G2...")
    cp_path = write_g2_checkpoint(
        study, out_dir, design_code, risk, registry, guardrail, md_path, docx_path,
        registration_path,
        design_ambiguous=design_ambiguous,
        sinh_lai=DMS.khoi_checkpoint(quyet_dinh_de, giu_ban_bien_tap, dau_vao_sinh),
    )
    print(f"  → Lưu: {cp_path}")
    quality_gate = G2Q.evaluate_study(
        study,
        out_dir,
        repo_root=_REPO_ROOT,
        write=True,
    )
    print(f"  → G2 quality status: {quality_gate['status']}")
    print(f"  → Báo cáo: {out_dir / 'G2_QUALITY_REPORT.md'}")

    # ── Tóm tắt ──
    print(f"\n{'='*65}")
    if quality_gate["status"] == G2Q.STATUS_APPROVED:
        print(f"  ✅ G2 ĐÃ ĐƯỢC PHÊ DUYỆT THẬT — {study}")
    elif quality_gate["status"] == G2Q.STATUS_READY:
        print(f"  🟡 HỒ SƠ G2 SẴN SÀNG NỘP IRB — {study}")
    elif quality_gate["status"] == G2Q.STATUS_BLOCKED:
        print(f"  🚧 G2 BỊ CHẶN BỞI LỖI CHẤT LƯỢNG — {study}")
    else:
        print(f"  🟠 G2 LÀ BẢN NHÁP/CHỜ PHÊ DUYỆT THẬT — {study}")
    print(f"{'='*65}")
    print(f"\n  📁 Đầu ra: {out_dir}/")
    print(f"  📝 A3 Markdown: {md_path.name}")
    if docx_path:
        print(f"  📄 A3 DOCX:     {docx_path.name}")
    print("\n  8 TÀI LIỆU ĐÃ SOẠN:")
    print("  TL1 — Đơn xin phê duyệt IRB")
    print("  TL2 — Tóm tắt đề cương (lay summary)")
    print(f"  TL3 — Bảng rủi ro–lợi ích ({risk['risk_level']})")
    print("  TL4 — ICF tiếng Việt (7 mục, nội dung theo Helsinki §26)")
    print("  TL5 — ICF tiếng Anh")
    print("  TL6 — DMP (Luật 91/2025/QH15)")
    print(f"  TL7 — Checklist nộp Hội đồng ({risk['irb_route']})")
    print("  TL8 — Khai báo COI + Tài trợ + AI")
    print("  + WHO TRDS 1.3.1 đủ 24 mục (JSON + bản đọc trong A3)")
    if design_code == "sr_ma":
        print("  + PROSPERO registration draft")
    if registry.get("checked"):
        print(f"  🔍 ClinicalTrials.gov: đã tra thật — {registry.get('n_trials')} hồ sơ khớp, "
              f"{registry.get('n_active')} đang/sắp tuyển")
    else:
        print(f"  🔍 ClinicalTrials.gov: {TR.NOT_CHECKED_LABEL} "
              f"({registry.get('error') or 'không rõ lý do'}) — hồ sơ CHƯA có bằng chứng "
              "prior art, KHÔNG được đọc thành 'chưa ai làm'")
    print(f"  🔴 Guardrail: {status}")
    print(f"  🧭 G2 quality: {quality_gate['status']}")
    print("\n  VIỆC CÒN LẠI CỦA BÁC SĨ:")
    print("  1. Mở file DOCX, điền tất cả [CẦN BỔ SUNG]")
    print("  2. Ký + Trưởng đơn vị ký → nộp Hội đồng Đạo đức")
    print(f"  3. Đăng ký: {risk['register_where']}")
    print("  4. Người có thẩm quyền IRB tự ghi quyết định bằng tools/approve_gate.py")
    print(f"  5. Chạy G3 song song: python tools/run_g3_auto.py --study {study}")
    print("\n  Cần bác sĩ kiểm chứng.")
    print(f"{'='*65}\n")

    # Vá 2026-07-11 (vòng 9): trước đây banner "HOÀN THÀNH" in vô điều kiện + exit code
    # luôn 0 dù guardrail có lỗi thật — checkpoint ĐÃ ghi đúng, nhưng process exit code
    # không phản ánh, nên chạy trực tiếp (không qua run_pipeline.py) sẽ tưởng nhầm là
    # xong. Đối xứng cách G3/G4/G9 đã làm.
    if giu_ban_bien_tap:
        # Mã 2 giữ nguyên hợp đồng «từ chối đè»: không sinh nội dung mới; guardrail/chất lượng của bản người viết đã in ở
        # trên và do bộ chấm SỐNG (g2_quality_gate) báo.
        # 14/11/2026 (K6): run_pipeline lấy 6 dòng CUỐI stdout làm lời giải thích khi cổng thoát mã 2 (dòng đầu in cạnh
        # tên cổng) — bản cũ để 6 dòng cuối là «5. Chạy G3 song song…» không liên quan. Nay 6 dòng cuối là LÝ DO + CỜ.
        for dong in DMS.dong_cuoi_giu_ban_bien_tap("G2", study, quyet_dinh_de, "tools/run_g2_auto.py"):
            print(dong)
        raise SystemExit(GC.EXIT_BLOCKED)
    if not guardrail["passed"] or quality_gate["status"] == G2Q.STATUS_BLOCKED:
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    main()
