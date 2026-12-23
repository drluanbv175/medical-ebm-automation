#!/usr/bin/env python3
"""Căn cứ đạo đức/pháp lý dùng CHUNG cho đề nghị miễn thủ tục đồng thuận tham gia nghiên cứu.

Vì sao có tệp này (19/11/2026): hai bộ sinh `tools/run_g2_auto.py` (TÀI LIỆU 9 của gói G2) và
`tools/ho_so_hdd_bvqy175.py` (Đơn đề nghị miễn đồng thuận nộp Hội đồng Đạo đức BVQY175) cùng ghi cứng một căn cứ
SAI: «TT43/2024/TT-BYT Điều 15 · Helsinki (WMA, bản sửa 2024) §29». Đối chiếu nguồn chính thức cho thấy Điều 15
là chuyên gia tư vấn độc lập và §29 là sự ưng thuận (assent) của người không đủ năng lực — không điều nào nói về
miễn chấp thuận. Hai bộ sinh nay đọc CÙNG một hằng số ở đây, sửa một nơi là đúng cả hai.

Đã tự đối chiếu ngày 19/11/2026 (đọc trực tiếp, không trích từ trí nhớ):

- Tuyên bố Helsinki, bản thông qua tại Đại hội đồng WMA lần thứ 75, Helsinki, tháng 10/2024 — trang chính thức
  https://www.wma.net/policies-post/wma-declaration-of-helsinki/ :
  §24 (mục «Privacy and Confidentiality») — mọi biện pháp bảo vệ riêng tư và bảo mật thông tin cá nhân của người
  tham gia; §32 (mục «Free and Informed Consent») — chấp thuận cho việc thu thập, lưu trữ, sử dụng lại dữ liệu và
  vật liệu sinh học xác định được; khi chấp thuận là không thể hoặc không thực tế (impossible or impracticable)
  thì chỉ được tiến hành sau khi hội đồng đạo đức xem xét và chấp thuận. Chỉ §32 chứa cụm này.
  §29 — sự ưng thuận của người không đủ năng lực (KHÔNG phải căn cứ miễn).
- CIOMS 2016, «International Ethical Guidelines for Health-related Research Involving Humans» — bản PDF chính thức
  https://cioms.ch/wp-content/uploads/2017/01/WEB-CIOMS-EthicalGuidelines.pdf :
  Hướng dẫn 10 «Modifications and waivers of informed consent» (tr. 37–39) — hội đồng đạo đức có thể chấp thuận
  sửa đổi hoặc miễn khi đủ CẢ BA điều kiện: nghiên cứu không khả thi/không thực hiện được nếu không miễn; có giá
  trị xã hội quan trọng; nguy cơ không vượt mức tối thiểu. Hướng dẫn 12 «Collection, storage and use of data in
  health-related research» (tr. 47–52).
- Thông tư 43/2024/TT-BYT ngày 12/12/2024 (hiệu lực 01/02/2025) — nguyên văn tiếng Việt trên caselaw.vn, mã văn
  bản 413160 (https://caselaw.vn/van-ban-phap-luat/413160-thong-tu-so-43-2024-tt-byt-ngay-12-12-2024-cua-bo-truong
  -bo-y-te-quy-dinh-viec-thanh-lap-to-chuc-va-hoat-dong-cua-hoi-dong-dao-duc-trong-nghien-cuu-y-sinh-hoc — nối
  liền hai dòng), đối chiếu thêm bản dịch tiếng Anh của văn bản: Điều 7 «Quyền hạn của Hội đồng đạo đức»,
  khoản 1 điểm b — chấp thuận hoặc không chấp thuận việc miễn lấy bản cung cấp thông tin nghiên cứu và phiếu
  tình nguyện tham gia nghiên cứu «trong trường hợp cần bảo mật thông tin tuyệt đối cho người tham gia nghiên cứu
  hoặc không thể lấy sự chấp thuận từ người tham gia nghiên cứu hoặc người đại diện hợp pháp», trên cơ sở cân nhắc
  lợi ích, nguy cơ và biện pháp bảo vệ (đọc lại 22/12/2026: bản cũ của tệp này bỏ mất vế điều kiện, nên đơn miễn chỉ
  lập luận CIOMS mà không nói đề tài thuộc trường hợp nào của Thông tư); Điều 16 «Nguyên tắc hoạt động của Hội đồng
  đạo đức», khoản 6 — thẩm định theo quy trình rút gọn chỉ áp dụng cho nghiên cứu có nguy cơ tối thiểu; Điều 15 —
  chuyên gia tư vấn độc lập (KHÔNG phải căn cứ miễn).

Không tự đổi các câu dưới đây khi chưa đọc lại nguồn; văn bản hết hiệu lực/bị thay ⇒ ghi «[CẦN ĐỐI CHIẾU NGUYÊN
VĂN]» thay vì đoán số điều.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

NGAY_DOI_CHIEU = "19/11/2026"

#: Căn cứ đầy đủ — in vào Đơn đề nghị miễn thủ tục đồng thuận nộp Hội đồng.
CAN_CU_MIEN_DONG_THUAN = (
    "Tuyên bố Helsinki (Hiệp hội Y khoa Thế giới, bản sửa đổi tháng 10/2024) §32 (dữ liệu, vật liệu sinh học xác "
    "định được: khi không thể hoặc không thực tế xin chấp thuận, chỉ tiến hành sau khi hội đồng đạo đức xem xét và "
    "chấp thuận) và §24 (bảo vệ riêng tư, bảo mật thông tin cá nhân); CIOMS 2016, Hướng dẫn 10 (sửa đổi và miễn "
    "chấp thuận — đủ cả ba điều kiện) và Hướng dẫn 12 (thu thập, lưu trữ và sử dụng dữ liệu trong nghiên cứu liên "
    "quan đến sức khoẻ); Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm b (Hội đồng đạo đức chấp thuận việc miễn lấy "
    "bản cung cấp thông tin nghiên cứu và phiếu tình nguyện tham gia nghiên cứu khi cần bảo mật thông tin tuyệt đối "
    "cho người tham gia hoặc không thể lấy sự chấp thuận)."
)

#: Cùng căn cứ cho VĂN BẢN NỘP Hội đồng (đề cương, đơn trong phụ lục): «đoạn 32» thay «§32» — luật K4 của đề cương nộp
#: coi «§» là ký hiệu nội bộ (21/11/2026; đề cương BTM viết tay theo cùng cách).
CAN_CU_MIEN_DONG_THUAN_VAN_BAN_NOP = CAN_CU_MIEN_DONG_THUAN.replace("§", "đoạn ")

#: Căn cứ rút gọn một dòng — dùng trong khối TÀI LIỆU 9 của gói G2.
CAN_CU_MIEN_DONG_THUAN_NGAN = (
    "Helsinki (WMA, bản sửa đổi 10/2024) §32 + §24 · CIOMS 2016 Hướng dẫn 10 (ba điều kiện) + Hướng dẫn 12 · "
    "TT43/2024/TT-BYT Điều 7 khoản 1 điểm b"
)

#: Thẩm định rút gọn (Phụ lục 10) — chỉ cho nghiên cứu nguy cơ tối thiểu.
CAN_CU_QUY_TRINH_RUT_GON = (
    "Thông tư 43/2024/TT-BYT, Điều 16 khoản 6: thẩm định theo quy trình rút gọn chỉ áp dụng cho nghiên cứu có nguy "
    "cơ tối thiểu"
)

#: Ba điều kiện của CIOMS 2016 Hướng dẫn 10 — (khoá JSON, nhãn in ra).
BA_DIEU_KIEN_CIOMS = (
    ("i_khong_kha_thi", "(i) Nghiên cứu không khả thi hoặc không thực hiện được nếu không miễn"),
    ("ii_gia_tri_xa_hoi", "(ii) Nghiên cứu có giá trị xã hội quan trọng"),
    ("iii_nguy_co_toi_thieu", "(iii) Nguy cơ không vượt mức tối thiểu đối với người tham gia và nhóm của họ"),
)

#: Đơn phải nói rõ đề tài thuộc trường hợp nào của Thông tư 43 — (khoá trong `mien_icf_lap_luan`, nhãn in ra).
DIEU_KIEN_TT43 = ("doi_chieu_tt43", "Đối chiếu trường hợp miễn theo Điều 7 khoản 1 điểm b Thông tư 43/2024/TT-BYT")

#: Dữ liệu xác định được KHÔNG tự động buộc lấy chấp thuận — đúng CIOMS 2016 Hướng dẫn 10 và Helsinki §32.
LUU_Y_DU_LIEU_XAC_DINH_DUOC = (
    "Có dữ liệu xác định được hoặc tái xác định được (dữ liệu giả danh hoá, còn bảng nối mã). Theo CIOMS 2016 "
    "Hướng dẫn 10 và Tuyên bố Helsinki 2024 §32, đây không phải lý do tự động buộc lấy chấp thuận: Hội đồng xét "
    "miễn theo ba điều kiện nêu trên, kèm các biện pháp bảo mật."
)

LUU_Y_TIEP_XUC_NGUOI_THAM_GIA = (
    "Có tiếp xúc trực tiếp người tham gia để thu dữ liệu mới — thông thường phải xin chấp thuận (có thể sửa đổi thủ "
    "tục); chỉ đề nghị miễn khi lập luận được điều kiện (i) — không khả thi nếu không miễn."
)

# ── Bảo vệ dữ liệu cá nhân trong kế hoạch quản lý dữ liệu (TÀI LIỆU 6 của gói G2) — 22/11/2026 ───────────────────────
# Hội đồng đề tài (vòng 22/11/2026, hai đề tài BVQY175) đọc nguyên văn:
# - Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 (Công báo số 971+972 ngày 24/7/2025; hiệu lực 01/01/2026, Điều 38):
#   Điều 23 khoản 1 — thông báo cơ quan chuyên trách bảo vệ dữ liệu cá nhân chậm nhất 72 giờ kể từ khi phát hiện vi
#   phạm; bên xử lý báo kịp thời cho bên kiểm soát. Điều 3 khoản 3 — dữ liệu cá nhân «được lưu trữ trong khoảng thời
#   gian phù hợp với mục đích xử lý dữ liệu cá nhân, trừ trường hợp pháp luật có quy định khác» (câu chữ khoản 3 đối
#   chiếu thêm qua trích đoạn thuvienphapluat.vn ngày 22/11/2026).
# - Nghị định 356/2025/NĐ-CP (Công báo số 18 ngày 18/01/2026): Điều 28 — nội dung thông báo vi phạm.
# Khuôn cũ ghi «Theo NĐ 356/2025/NĐ-CP Điều 23: báo cáo nội bộ trong 24 giờ · thông báo cơ quan trong 72 giờ · thông
# báo người tham gia ngay» là SAI: Điều 23 của Nghị định là trách nhiệm tổ chức kinh doanh dịch vụ xử lý dữ liệu; mốc
# 72 giờ nằm ở Điều 23 khoản 1 của LUẬT; «24 giờ nội bộ» và «thông báo người tham gia ngay» không có trong hai văn bản.

#: Hạn thông báo cơ quan chuyên trách khi có vi phạm.
HAN_THONG_BAO_VI_PHAM = (
    "Thông báo cơ quan chuyên trách bảo vệ dữ liệu cá nhân chậm nhất 72 giờ kể từ khi phát hiện "
    "(Luật 91/2025/QH15, Điều 23 khoản 1)"
)
#: Nơi quy định nội dung thông báo vi phạm.
NOI_DUNG_THONG_BAO_VI_PHAM = "nội dung thông báo theo Nghị định 356/2025/NĐ-CP, Điều 28"
#: Căn cứ cho thời hạn lưu trữ đã chốt của đề tài.
CAN_CU_THOI_HAN_LUU = "chỉ lưu trong thời gian phù hợp với mục đích xử lý — Luật 91/2025/QH15, Điều 3 khoản 3"
#: Căn cứ SAI cho lưu trữ đã từng ghi cứng: Thông tư 38/2018/TT-BYT là thông tư hướng dẫn công tác thi đua, khen
#: thưởng ngành y tế (hội đồng tra ngày 22/11/2026), không quy định thời hạn lưu trữ hồ sơ hay dữ liệu nghiên cứu.
DAU_HIEU_CAN_CU_LUU_TRU_SAI = ("TT38/2018", "38/2018/TT-BYT")
#: Căn cứ SAI cho thông báo vi phạm đã từng ghi cứng (Điều 23 của Nghị định 356, không phải của Luật 91).
DAU_HIEU_CAN_CU_VI_PHAM_SAI = ("NĐ 356/2025/NĐ-CP Điều 23", "NĐ 356 Điều 23", "72 giờ theo NĐ 356")

# Chuỗi căn cứ SAI đã từng ghi cứng — dùng để nhận diện và thay khi nâng cấp hồ sơ cũ.
DAU_HIEU_CAN_CU_SAI = ("Điều 15", "§29", "§ 29")


def can_cu_sai(van_ban: str) -> bool:
    """True khi chuỗi căn cứ còn mang số điều SAI đã biết (TT43 Điều 15 hoặc Helsinki §29)."""
    return any(d in (van_ban or "") for d in DAU_HIEU_CAN_CU_SAI)


def can_cu_du_lieu_sai(van_ban: str) -> list:
    """Các căn cứ SAI đã biết về lưu trữ (TT38/2018) và thông báo vi phạm (NĐ 356 Điều 23) còn trong văn bản."""
    return [d for d in DAU_HIEU_CAN_CU_LUU_TRU_SAI + DAU_HIEU_CAN_CU_VI_PHAM_SAI if d in (van_ban or "")]


# ── Luật số 54/2026/QH16 và Nghị định 330/2026/NĐ-CP — 22/12/2026 ────────────────────────────────────────────────────
# Đọc BẢN GỐC (tệp ký số trên datafiles.chinhphu.vn, Công báo số 498 ngày 04/09/2026), không qua nguồn thứ cấp:
# - Luật số 54/2026/QH16 (21/11/2026) sửa sáu luật; Điều 3 (12 khoản) sửa Luật Khám bệnh, chữa bệnh số 15/2023/QH15:
#   các Điều 28, 48, 51, 54, 61, 77, 81, 93, 94, 110, 113 và bãi bỏ điểm b, c khoản 2 Điều 53. KHÔNG sửa Điều 69 (khai
#   thác hồ sơ bệnh án). Hiệu lực 01/03/2027 (Điều 7 khoản 1).
# - Văn bản hợp nhất 26/VBHN-VPQH (26/02/2026) của Luật 15/2023/QH15: TRƯỚC Luật 54 đã có hai luật ngày 10/12/2025 sửa
#   luật này. Điểm c khoản 1 Điều 5 thay một cụm từ, từ 01/03/2026 — Luật số 112/2025/QH15.
#   Khoản 1 Điều 34 thêm điểm d, từ 01/07/2026 — Luật số 113/2025/QH15.
#   Điều 69 không có chú thích sửa đổi nào. Phần căn cứ của Luật 54 dẫn Luật 15/2023 kèm ĐỦ các luật đã sửa nó ⇒ câu
#   dẫn của hệ cũng nêu đủ, không chỉ nêu Luật 54.
# - Nghị định 330/2026/NĐ-CP, Điều 7 khoản 1: Mục 6 Chương II (dữ liệu cá nhân) là mức phạt của TỔ CHỨC, cá nhân bằng
#   một nửa; ban hành và hiệu lực 19/08/2026. Nghị định không đặt nghĩa vụ mới cho đề tài: nó chỉ rõ hành vi nào trái
#   nghĩa vụ ĐÃ CÓ (Luật 91/2025, Nghị định 356/2025) thì bị phạt ⇒ dùng làm danh sách rà đề cương.
# Mọi hàm ở khối này chỉ CẢNH BÁO: không chặn nộp, không đổi tiêu chí cổng.

#: Tháng Luật 54/2026 bắt đầu có hiệu lực (năm, tháng).
HIEU_LUC_LUAT_54 = (2027, 3)
#: Điều của Luật 15/2023 bị Luật 54/2026 sửa hoặc bãi bỏ một phần — đề cương dẫn các điều này thì phải đọc lại.
DIEU_KBCB_BI_SUA = ("28", "48", "51", "53", "54", "61", "77", "81", "93", "94", "110", "113")
#: MỌI luật đã sửa Luật 15/2023/QH15, theo ngày hiệu lực: (số hiệu, tháng hiệu lực, ngày hiệu lực, điều bị sửa, căn cứ).
#: Có luật sửa đổi mới ⇒ thêm MỘT dòng ở đây: câu dẫn, cảnh báo thiếu và cảnh báo đọc lại đều đọc từ bảng này.
LUAT_SUA_KBCB = (
    ("112/2025/QH15", (2026, 3), "01/03/2026", ("5",), "Luật số 112/2025/QH15, Điều 55 khoản 9; Điều 57 khoản 1"),
    ("113/2025/QH15", (2026, 7), "01/07/2026", ("34",), "Luật số 113/2025/QH15, Điều 29 khoản 4; Điều 30 khoản 1"),
    ("54/2026/QH16", HIEU_LUC_LUAT_54, "01/03/2027", DIEU_KBCB_BI_SUA,
     "Luật số 54/2026/QH16, Điều 3; Điều 7 khoản 1"),
)


def dan_luat_kbcb(tu_01_03_2027: bool = False) -> str:
    """Câu dẫn Luật Khám bệnh, chữa bệnh kèm đủ các luật đã sửa nó — cách Quốc hội dẫn ở phần căn cứ Luật 54/2026.

    Đề tài còn hoạt động từ 01/03/2027 (`tu_01_03_2027`) thì nêu thêm Luật 54/2026, kèm ngày hiệu lực."""
    ds = [f"Luật số {so}" + (f" (hiệu lực từ {ngay})" if thang == HIEU_LUC_LUAT_54 else "")
          for so, thang, ngay, *_ in LUAT_SUA_KBCB if tu_01_03_2027 or thang < HIEU_LUC_LUAT_54]
    return ("Luật Khám bệnh, chữa bệnh số 15/2023/QH15, được sửa đổi, bổ sung bởi "
            + ", ".join(ds[:-1]) + " và " + ds[-1])


#: Câu dẫn hiện hành, và câu dẫn cho đề tài còn hoạt động từ 01/03/2027.
CAN_CU_LUAT_KBCB = dan_luat_kbcb()
CAN_CU_LUAT_KBCB_TU_01_03_2027 = dan_luat_kbcb(tu_01_03_2027=True)

#: «xoá/xóa», «huỷ/hủy» — hai cách đặt dấu đều gặp trong đề cương thật.
_XOA = r"(?:xo[áa]|xóa)"
_HUY = r"(?:hu[ỷy]|hủy)"
#: Đề cương có xử lý dữ liệu của từng người.
_CO_DU_LIEU_CA_NHAN = r"dữ liệu cá nhân|khử định danh|ẩn danh|bệnh án|mã hoá|mã hóa"
_MIEN = r"miễn (lấy |thu thập )?(sự |phiếu )?(đồng (ý|thuận)|chấp thuận)|khi không có sự đồng ý"
#: (mã, nội dung hồ sơ nên nêu, hành vi bị phạt tương ứng, dấu hiệu nhận, "mien" | "dong_thuan" | "" = khi nào áp)
NOI_DUNG_THEO_ND_330 = (
    ("tac_dong", "gửi hồ sơ đánh giá tác động xử lý dữ liệu cá nhân cho cơ quan chuyên trách trong 60 ngày kể từ ngày "
                 "đầu xử lý, hoặc nêu căn cứ không phải lập",
     "Nghị định 330/2026/NĐ-CP, Điều 55 khoản 1 điểm a, b",
     r"đánh giá tác động[^\n]{0,900}(60 ngày|(gửi|nộp)[^.\n]{0,80}(Bộ Công an|cơ quan chuyên trách|Cục An ninh mạng)|"
     r"không (thuộc|phải lập))", ""),
    ("tai_nhan_dang", "cam kết không tái nhận dạng dữ liệu đã khử nhận dạng",
     "Nghị định 330/2026/NĐ-CP, Điều 51 khoản 3 điểm b",
     r"(không|cấm|nghiêm cấm)[^.\n]{0,60}(tái (nhận dạng|định danh)|nhận dạng lại|định danh (lại|ngược)|"
     r"truy (ngược|lại) danh tính)", ""),
    ("vi_pham_72_gio", "thông báo cơ quan chuyên trách khi có vi phạm dữ liệu, chậm nhất 72 giờ",
     "Nghị định 330/2026/NĐ-CP, Điều 54 khoản 3",
     r"72 giờ|thông báo[^.\n]{0,40}cơ quan chuyên trách|Điều 23 Luật (Bảo vệ dữ liệu|(số )?91/2025)", ""),
    ("rut_dong_y", "ngừng xử lý khi người tham gia rút đồng ý, trong thời hạn nêu rõ",
     "Nghị định 330/2026/NĐ-CP, Điều 44 khoản 3 điểm a; Điều 45 khoản 1 điểm b",
     rf"rút (lại|khỏi|lui)?[^.\n]{{0,160}}(\d+ ngày|ngừng|dừng|{_XOA}|{_HUY})", "dong_thuan"),
    # Điều 44 đặt thời hạn RIÊNG cho từng quyền (xem, chỉnh sửa, cung cấp: 10 ngày; xoá: 20 ngày) ⇒ dò riêng: đề cương
    # chỉ nêu quy trình xoá thì phần xem, chỉnh sửa vẫn còn thiếu.
    ("quyen_xem_sua", "cách gửi yêu cầu xem, chỉnh sửa, cung cấp dữ liệu và thời hạn trả lời",
     "Nghị định 330/2026/NĐ-CP, Điều 44 khoản 1 điểm a, d, đ; khoản 3 điểm b",
     r"(yêu cầu|đề nghị)[^.\n]{0,80}(xem(?! xét)|chỉnh sửa|cung cấp)[^.\n]{0,160}\d+ ngày|"
     r"(xem(?! xét)|chỉnh sửa|cung cấp)[^.\n]{0,60}\d+ ngày[^.\n]{0,80}nhận (được )?yêu cầu", "dong_thuan"),
    ("quyen_xoa", "cách gửi yêu cầu xoá dữ liệu và thời hạn thực hiện",
     "Nghị định 330/2026/NĐ-CP, Điều 44 khoản 1 điểm a, d; khoản 3 điểm c",
     rf"(yêu cầu|đề nghị)[^.\n]{{0,80}}{_XOA}[^.\n]{{0,160}}\d+ ngày|"
     rf"{_XOA}[^.\n]{{0,60}}\d+ ngày[^.\n]{{0,80}}nhận (được )?yêu cầu", "dong_thuan"),
    ("kiem_tra_dinh_ky", "kiểm tra, đánh giá định kỳ việc tuân thủ quy trình xử lý dữ liệu",
     "Nghị định 330/2026/NĐ-CP, Điều 47 khoản 1 điểm b",
     r"(kiểm tra|đánh giá|rà soát) (định kỳ|(hằng|hàng|mỗi) (tuần|tháng|quý))[^.\n]{0,120}(truy cập|bảo mật|dữ liệu cá "
     r"nhân|tuân thủ quy)|(truy cập|bảo mật|dữ liệu cá nhân)[^.\n]{0,120}(kiểm tra|rà soát) (định kỳ|(hằng|hàng|mỗi) "
     r"(tuần|tháng|quý))", "mien"),
    ("tiep_nhan_phan_anh", "nơi tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu",
     "Nghị định 330/2026/NĐ-CP, Điều 47 khoản 1 điểm c",
     r"(tiếp nhận|nhận|gửi)[^.\n]{0,40}(phản ánh|kiến nghị|khiếu nại)", "mien"),
    ("danh_gia_rui_ro", "đánh giá rủi ro trong quá trình xử lý dữ liệu",
     "Nghị định 330/2026/NĐ-CP, Điều 47 khoản 2 điểm b",
     r"đánh giá rủi ro|rủi ro và biện pháp|(nguy cơ|rủi ro)[^.\n]{0,40}(lộ|mất) (thông tin|dữ liệu)", "mien"),
    ("can_cu_mien", "căn cứ pháp luật của việc xử lý dữ liệu không cần đồng ý (Điều 19 Luật Bảo vệ dữ liệu cá nhân)",
     "Nghị định 330/2026/NĐ-CP, Điều 47 khoản 3 điểm b",
     r"Điều 19[^.\n]{0,80}(Bảo vệ dữ liệu|91/2025)|(Bảo vệ dữ liệu cá nhân|91/2025/QH15)[^.\n]{0,60}Điều 19\b", "mien"),
)


def moc_tu_thang(van_ban: str, tu: tuple = HIEU_LUC_LUAT_54) -> str:
    """Mốc thời gian SỚM NHẤT trong văn bản rơi vào hoặc sau tháng `tu` («05/2027», «02/04/2027», «tháng 5 năm
    2027»); "" khi không có."""
    ra = []
    for m in re.finditer(r"(?<!\d)(?:\d{1,2}/)?(\d{1,2})/(20\d{2})(?!\d)|tháng (\d{1,2}) năm (20\d{2})", van_ban or ""):
        thang, nam = int(m.group(1) or m.group(3)), int(m.group(2) or m.group(4))
        if 1 <= thang <= 12 and (nam, thang) >= tu:
            ra.append((nam, thang, m.group(0)))
    return min(ra)[2] if ra else ""


#: Từ «Điều N» tới tên Luật Khám bệnh, chữa bệnh: không đi qua tên văn bản khác («Điều 5 Thông tư 43/2024/TT-BYT, Luật
#: Khám bệnh, chữa bệnh …» là Điều 5 của THÔNG TƯ). Nhìn trước, không nuốt ⇒ «Điều 5 và Điều 34 Luật …» bắt được cả hai.
_TOI_LUAT_KBCB = (r"\b(?=(?:(?!Thông tư|Nghị định|Quyết định|Tuyên ngôn|Luật )[^.;\n]){0,60}"
                  r"Luật (?:Khám bệnh, chữa bệnh|(?:số )?15/2023))")


def canh_bao_luat_kbcb(vb: str) -> list:
    """Đề cương dẫn Luật Khám bệnh, chữa bệnh: còn thiếu luật sửa đổi nào, và điều nào đã dẫn thì bị sửa.

    Luật 112/2025 và 113/2025 đã có hiệu lực nên áp cho mọi đề cương; Luật 54/2026 chỉ áp khi đề tài có mốc từ
    01/03/2027."""
    if not re.search(r"15/2023/QH15|Luật Khám bệnh, chữa bệnh", vb):
        return []
    moc = moc_tu_thang(vb)
    ap = [x for x in LUAT_SUA_KBCB if moc or x[1] < HIEU_LUC_LUAT_54]
    ra = []
    thieu = [so for so, *_ in ap if not re.search(rf"Luật (?:số )?{so.rsplit('/', 1)[0]}(?!\d)|{so}", vb)]
    if thieu:
        vi_moc = f" (đề tài có mốc {moc}, từ 01/03/2027 trở đi)" if "54/2026/QH16" in thieu else ""
        ra.append(f"dẫn Luật Khám bệnh, chữa bệnh mà chưa nêu luật sửa đổi {', '.join(thieu)}{vi_moc} — nên ghi "
                  f"«{dan_luat_kbcb(bool(moc))}»; chỉ bổ sung câu dẫn, Điều 69 về khai thác hồ sơ bệnh án không đổi")
    for _so, _thang, ngay, dieu, can_cu in ap:
        ra += [f"Điều {n} Luật Khám bệnh, chữa bệnh bị sửa đổi từ {ngay} ({can_cu}) — đọc lại nội dung mới"
               for n in dict.fromkeys(re.findall(rf"Điều ({'|'.join(dieu)}){_TOI_LUAT_KBCB}", vb))]
    return ra


def canh_bao_van_ban_moi(van_ban: str) -> list:
    """Cảnh báo đề cương chưa theo các luật sửa Luật Khám bệnh, chữa bệnh và Nghị định 330/2026 — chỉ báo, không
    chặn."""
    vb = unicodedata.normalize("NFC", van_ban or "")
    ra = canh_bao_luat_kbcb(vb)
    if not re.search(_CO_DU_LIEU_CA_NHAN, vb):
        return ra
    mien = bool(re.search(_MIEN, vb, re.IGNORECASE))
    for _ma, noi_dung, can_cu, mau, khi in NOI_DUNG_THEO_ND_330:
        if khi and (khi == "mien") != mien:
            continue
        if not re.search(mau, vb, re.IGNORECASE):
            ra.append(f"chưa nêu {noi_dung} — {can_cu}")
    return ra


# ── Luật Dữ liệu số 60/2024/QH15 và danh mục dữ liệu cốt lõi, quan trọng — 23/12/2026 ────────────────────────────────
# Đọc BẢN GỐC, không qua nguồn thứ cấp:
# - Văn bản hợp nhất 42/VBHN-VPQH (16/03/2026, Công báo số 173 ngày 01/04/2026) của Luật Dữ liệu. Mọi chủ sở hữu, chủ
#   quản dữ liệu phải phân loại dữ liệu cốt lõi, quan trọng, dữ liệu khác: cơ quan nhà nước theo khoản 1, bên còn lại
#   theo khoản 2 của Điều 13. Luật không có quy định riêng cho nghiên cứu y khoa.
# - Đã có hai luật sửa nó: Luật An ninh mạng 2025 (chỉ thay, bỏ cụm từ) và Luật An ninh dữ liệu 2026 (sửa, bổ
#   sung bốn điều, bãi bỏ Điều 23 về chuyển dữ liệu ra nước ngoài; tự đặt năm cấp độ rủi ro) ⇒ câu dẫn nêu đủ như với
#   Luật Khám bệnh, chữa bệnh.
# - Danh mục kèm Quyết định 20 năm 2025, Mục I khoản 15: dữ liệu chưa công khai về cán bộ, công chức, viên chức nhà
#   nước, lực lượng vũ trang nhân dân là dữ liệu CỐT LÕI, không nêu ngưỡng số người. Có áp cho thông tin nghề nghiệp,
#   đối tượng ghi trong phiếu khảo sát hay hồ sơ bệnh án hay không: đơn vị bảo mật, pháp chế xác định, máy không
#   kết luận.
# - Ranh giới: dữ liệu cá nhân vẫn theo Luật 91/2025 (ban hành trước ngày Luật Dữ liệu có hiệu lực); đã lập hồ sơ đánh
#   giá tác động theo luật đó thì không lập thêm bộ thứ hai — Luật 91/2025/QH15, Điều 5 khoản 4.
# Hàm ở khối này chỉ CẢNH BÁO: không chặn nộp, không đổi tiêu chí cổng, không thuộc phép đo của đợt chuẩn nào.

#: Tháng Luật An ninh dữ liệu số 39/2026/QH16 bắt đầu có hiệu lực (năm, tháng).
HIEU_LUC_LUAT_39 = (2027, 7)
#: MỌI luật đã sửa Luật Dữ liệu, theo ngày hiệu lực: (tên, số hiệu, tháng hiệu lực, ngày hiệu lực, căn cứ).
LUAT_SUA_DU_LIEU = (
    ("Luật An ninh mạng", "116/2025/QH15", (2026, 7), "01/07/2026",
     "Luật An ninh mạng số 116/2025/QH15, Điều 43 khoản 5 điểm a, c"),
    ("Luật An ninh dữ liệu", "39/2026/QH16", HIEU_LUC_LUAT_39, "01/07/2027",
     "Luật An ninh dữ liệu số 39/2026/QH16, Điều 26 khoản 2; Điều 27 khoản 1"),
)
#: Nhóm người mà danh mục nêu ở Mục I khoản 15 («nhân viên chức năng» không phải «viên chức»).
_NHOM_NHA_NUOC = r"quân nhân|sĩ quan|lực lượng vũ trang|công chức|(?<!nhân )viên chức"


def dan_luat_du_lieu(tu_01_07_2027: bool = False) -> str:
    """Câu dẫn Luật Dữ liệu kèm các luật đã sửa nó; đề tài còn hoạt động từ 01/07/2027 thì nêu thêm Luật 39/2026."""
    ds = [f"{ten} số {so}" + (f" (hiệu lực từ {ngay})" if thang == HIEU_LUC_LUAT_39 else "")
          for ten, so, thang, ngay, _ in LUAT_SUA_DU_LIEU if tu_01_07_2027 or thang < HIEU_LUC_LUAT_39]
    return "Luật Dữ liệu số 60/2024/QH15, được sửa đổi, bổ sung bởi " + " và ".join(ds)


def _da_dan_luat(vb: str, ten: str, so: str) -> bool:
    """Đề cương đã nêu luật này; văn bản khác trùng số («Nghị định 39/2026/NĐ-CP») không tính."""
    return bool(re.search(rf"(?:{ten}|Luật) (?:số )?{so.rsplit('/', 1)[0]}(?!\d)|{so}", vb))


def canh_bao_luat_du_lieu(van_ban: str) -> list:
    """Cảnh báo đề cương chưa theo Luật Dữ liệu và danh mục dữ liệu cốt lõi, quan trọng — chỉ báo, không chặn."""
    vb = unicodedata.normalize("NFC", van_ban or "")
    moc = moc_tu_thang(vb, HIEU_LUC_LUAT_39)
    ra = []
    (ten_116, so_116, *_), (ten_39, so_39, *_) = LUAT_SUA_DU_LIEU
    if re.search(r"Luật Dữ liệu|60/2024/QH15", vb) and not _da_dan_luat(vb, ten_116, so_116):
        ra.append(f"dẫn Luật Dữ liệu mà chưa nêu luật sửa đổi {so_116} — nên ghi «{dan_luat_du_lieu(bool(moc))}»")
    if not re.search(_CO_DU_LIEU_CA_NHAN, vb):
        return ra
    if not re.search(r"dữ liệu (cốt lõi|quan trọng)|20/2025/QĐ-TTg", vb, re.IGNORECASE):
        ra.append("chưa nêu dữ liệu của đề tài được đơn vị chủ quản phân loại là cốt lõi, quan trọng hay dữ liệu khác "
                  "— Luật Dữ liệu số 60/2024/QH15, Điều 13 khoản 1 điểm b; khoản 2; danh mục ở Quyết định "
                  "20/2025/QĐ-TTg")
    thu = re.sub(r"không (hỏi|thu thập|ghi nhận|khai thác)[^.;\n]*", "", vb, flags=re.IGNORECASE)
    nhom = list(dict.fromkeys(x.lower() for x in re.findall(_NHOM_NHA_NUOC, thu, re.IGNORECASE)))
    if nhom and not re.search(r"khoản 15\b[^.;\n]{0,60}20/2025/QĐ-TTg|20/2025/QĐ-TTg[^.;\n]{0,60}khoản 15\b", vb):
        ra.append(f"có nhắc {', '.join(nhom)}: nếu đề tài ghi thông tin này của người bệnh thì đơn vị bảo mật và pháp "
                  "chế xác định dữ liệu đó có phải dữ liệu cốt lõi không — Quyết định 20/2025/QĐ-TTg, Mục I khoản 15 "
                  "(dữ liệu chưa công khai về cán bộ, công chức, viên chức nhà nước, lực lượng vũ trang nhân dân, "
                  "không nêu ngưỡng số người)")
    if moc and not _da_dan_luat(vb, ten_39, so_39):
        ra.append(f"đề tài có mốc {moc}, từ 01/07/2027 trở đi: nêu việc rà lại kế hoạch quản lý dữ liệu theo năm cấp "
                  "độ rủi ro trước ngày này — Luật An ninh dữ liệu số 39/2026/QH16, Điều 9 khoản 1; Điều 27 khoản 1")
    return ra


# ── Thông tư 230/2026/TT-BQP — dữ liệu cá nhân thuộc phạm vi quản lý của Bộ Quốc phòng — 23/12/2026 ──────────────────
# Đọc BẢN GỐC: bản quét có chữ ký số trên Cổng thông tin điện tử Bộ Quốc phòng (bqp.vn), đủ 20 trang, 32 điều. Ký
# 16/12/2026, hiệu lực 01/02/2027, thay Thông tư số 04 năm 2025 của Bộ Quốc phòng.
# - Phạm vi: danh sách «cá nhân thuộc phạm vi quản lý» không có người bệnh dân sự, và dữ liệu thuộc phạm vi là dữ liệu
#   được xử lý khi thực hiện chức năng quân sự, quốc phòng, cơ yếu. Hồ sơ khám chữa bệnh hay phiếu khảo sát của bệnh
#   viện quân đội có thuộc phạm vi này không: đơn vị bảo mật và pháp chế xác định, máy không kết luận.
# - Dữ liệu sức khoẻ: Thông tư không có điều riêng, dẫn về dữ liệu nhạy cảm của Nghị định 356/2025. Nghề nghiệp, đơn vị
#   công tác, số thẻ bảo hiểm y tế do Bảo hiểm xã hội Quân đội quản lý thì xếp vào dữ liệu đặc thù quân sự.
# - Không có điều nào về nghiên cứu khoa học hay thẩm quyền cho phép dùng dữ liệu để nghiên cứu. Phần Thông tư không
#   quy định thì theo pháp luật chung về bảo vệ dữ liệu cá nhân.
# - Khác luật chung ở hai thời hạn: chỉnh sửa dữ liệu 05 ngày làm việc (Nghị định 356: 10 ngày), báo vi phạm 48 giờ cho
#   cơ quan chuyên trách trong quân đội (Luật 91: 72 giờ).
# Hàm ở khối này chỉ CẢNH BÁO, chỉ khi đề tài làm tại đơn vị quân đội và còn mốc từ 01/02/2027.

#: Tháng Thông tư 230/2026/TT-BQP bắt đầu có hiệu lực (năm, tháng).
HIEU_LUC_TT_230 = (2027, 2)
_DON_VI_QUAN_DOI = r"Bệnh viện (?:Trung ương )?Quân (?:y|đội)|BVQY|Quân y viện|Bộ Quốc phòng"
#: Trường dữ liệu mà Thông tư xếp vào dữ liệu đặc thù quân sự và hay có trong phiếu nghiên cứu («quân nhân» là nghề
#: nghiệp). «Bệnh», «đạo đức», «lợi ích» nghề nghiệp không phải trường dữ liệu; «đơn vị công tác» trong đề cương thường
#: là của người làm nghiên cứu nên chỉ tính khi nói rõ của người bệnh.
_TRUONG_DAC_THU = (r"quân nhân|sĩ quan|(?<!bệnh )(?<!đạo đức )(?<!lợi ích )nghề nghiệp|"
                   r"đơn vị công tác(?= của (?:người bệnh|người tham gia|quân nhân))|"
                   r"số thẻ (?:bảo hiểm y tế|BHYT)|số bảo hiểm xã hội")
#: (mã, nội dung hồ sơ nên nêu, căn cứ, dấu hiệu đã nêu, "dong_thuan" = chỉ áp khi có lấy đồng ý | "" = luôn áp)
NOI_DUNG_THEO_TT_230 = (
    ("bao_48_gio", "báo vi phạm dữ liệu bằng văn bản cho Bộ Tư lệnh 86 và Cục Bảo vệ an ninh Quân đội trong 48 giờ",
     "Thông tư 230/2026/TT-BQP, Điều 12 khoản 1",
     r"(vi phạm|sự cố)[^.\n]{0,160}48 giờ|48 giờ[^.\n]{0,160}(vi phạm|sự cố)", ""),
    ("noi_nhan_ho_so", "nơi nhận hồ sơ đánh giá tác động khi cơ quan chuyên trách là của Bộ Quốc phòng (Bộ Tư lệnh 86 "
                       "thẩm định, phê duyệt hồ sơ đối với hệ thống thông tin quân sự)",
     "Thông tư 230/2026/TT-BQP, Điều 17 khoản 1; Điều 25 khoản 5",
     r"đánh giá tác động[^\n]{0,900}Bộ Tư lệnh 86|Bộ Tư lệnh 86[^.\n]{0,160}đánh giá tác động", ""),
    ("chinh_sua_5_ngay", "chỉnh sửa dữ liệu theo yêu cầu của người tham gia trong 05 ngày làm việc",
     "Thông tư 230/2026/TT-BQP, Điều 7 khoản 2",
     r"chỉnh sửa[^.\n]{0,160}(?<!\d)0?5 ngày làm việc|(?<!\d)0?5 ngày làm việc[^.\n]{0,160}chỉnh sửa", "dong_thuan"),
)


def canh_bao_tt_230_bqp(van_ban: str) -> list:
    """Cảnh báo đề tài tại đơn vị quân đội, còn mốc từ 01/02/2027, chưa theo Thông tư 230/2026/TT-BQP — chỉ báo, không
    chặn. Đề cương đã ghi kết luận «không thuộc phạm vi» của Thông tư thì hết cảnh báo."""
    vb = unicodedata.normalize("NFC", van_ban or "")
    moc = moc_tu_thang(vb, HIEU_LUC_TT_230)
    if not (moc and re.search(_DON_VI_QUAN_DOI, vb, re.IGNORECASE) and re.search(_CO_DU_LIEU_CA_NHAN, vb)):
        return []
    if re.search(r"không thuộc[^.;\n]{0,80}230/2026|230/2026[^.;\n]{0,80}không (thuộc|áp dụng)", vb):
        return []
    ra = []
    if "230/2026" not in vb:
        ra.append(f"đề tài tại đơn vị quân đội có mốc {moc}, từ 01/02/2027 trở đi: đơn vị bảo mật và pháp chế xác định "
                  "dữ liệu của đề tài (người bệnh là quân nhân, người bệnh dân sự) có thuộc phạm vi quản lý của Bộ "
                  "Quốc phòng không, rồi ghi kết luận — Thông tư 230/2026/TT-BQP, Điều 3 khoản 1; Điều 5 khoản 1; "
                  "Điều 31 khoản 1")
    dau = "nếu dữ liệu thuộc phạm vi Thông tư 230: "
    thu = re.sub(r"không (ghi|hỏi|thu thập|khai thác|chứa|nhập|có ô)[^.;\n]*", "", vb, flags=re.IGNORECASE)
    truong = list(dict.fromkeys(x.lower().replace("bhyt", "BHYT")
                                for x in re.findall(_TRUONG_DAC_THU, thu, re.IGNORECASE)))
    if truong and not re.search(r"dữ liệu (cá nhân )?đặc thù", vb, re.IGNORECASE):
        ra.append(f"{dau}có nhắc {', '.join(truong)} mà chưa nêu người có thẩm quyền thu thập, phân tích, chuyển giao; "
                  "nghề nghiệp, đơn vị công tác, số thẻ bảo hiểm y tế do Bảo hiểm xã hội Quân đội quản lý là dữ liệu "
                  "đặc thù quân sự — Thông tư 230/2026/TT-BQP, Điều 3 khoản 4 điểm c; Điều 10 khoản 1, 2")
    mien = bool(re.search(_MIEN, vb, re.IGNORECASE))
    ra += [f"{dau}chưa nêu {noi_dung} — {can_cu}" for _ma, noi_dung, can_cu, mau, khi in NOI_DUNG_THEO_TT_230
           if not (khi and mien) and not re.search(mau, vb, re.IGNORECASE)]
    return ra


def do_tac_dong_van_ban_moi(study: str, gate: str, out_dir: Path, ban_luu: str) -> dict:
    """Phép đo của đợt chuẩn DC-20261222-LUAT-54-ND-330 cho `dot_chuan.py tac-dong`. Chỉ đọc; đo trên đề cương nộp hiện
    hành (ngoài nội dung khoá) nên không bao giờ trả KHONG_DAT — mục thiếu là việc sửa hồ sơ, không phải căn cứ mở
    khoá."""
    tep = Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
    if not tep.is_file():
        return {"ket": "CHUA_DO", "chi_tiet": [f"không thấy {tep.name}"]}
    thieu = canh_bao_van_ban_moi(tep.read_text(encoding="utf-8"))
    dau = f"đo trên {tep.name} hiện hành (ngoài nội dung khoá {ban_luu} của {gate})"
    return {"ket": "CHUA_DO" if thieu else "DAT", "chi_tiet": [f"{dau}: {len(thieu)} điểm cần rà", *thieu]}
