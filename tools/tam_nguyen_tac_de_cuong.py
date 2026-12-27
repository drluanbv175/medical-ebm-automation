#!/usr/bin/env python3
"""MA TRẬN 8 NGUYÊN TẮC của đề cương: phần cấu trúc × nguyên tắc, mỗi ô là các PHÉP ĐO đã có của hệ (22/11/2026).

VÌ SAO (bác sĩ 22/11/2026): «Đề cương nghiên cứu theo từng tiêu chuẩn và từng tiêu chuẩn trong từng cấu trúc đề cương
nghiên cứu phải Tính trung thực và minh bạch (Integrity), Tính khoa học (Scientific Validity), Tính đạo đức (Ethical
Conduct), Tính khách quan (Objectivity), Tính tái lập (Reproducibility), Tính hợp lệ và tin cậy (Validity &
Reliability), Tôn trọng đối tượng nghiên cứu, Kiểm soát chất lượng liên tục». Nguyên tắc tổng: «Mỗi quyết định trong
nghiên cứu phải dựa trên bằng chứng khoa học, được thực hiện một cách đạo đức, được kiểm chứng khách quan, và chỉ được
chuyển sang bước tiếp theo khi bước hiện tại đã đạt chuẩn xác định trước.» Trước công cụ này hệ đo đề cương theo PHẦN
(K1–K19) và theo MỤC CHUẨN (K17) nhưng không trục nào đo theo 8 nguyên tắc.

CÁCH LÀM (tất định, chỉ đọc `exports/<mã>/`, không gọi mạng, không gọi API trả phí):
  • HÀNG = 18 phần đề cương theo khoá bền `skill_standards.DE_CUONG_SECTION_KEYS` (tiêu đề lấy qua
    `de_cuong_section`, không viết cứng số mục). CỘT = 8 nguyên tắc (`NGUYEN_TAC`, mỗi nguyên tắc có định nghĩa vận hành
    và nguồn chuẩn — PMID đã tra PubMed và kiểm rút bài ngày 22/11/2026; văn bản quy phạm ghi tên, phiên bản, năm).
  • Ô = danh sách PHÉP ĐO đã có, gọi bằng import hàm (không viết lại): K3/K5/K6/K9/K10/K12/K13/K15/K16 và từng mục K17
    của `kiem_de_cuong_nop_hoi_dong`/`kiem_chuan_de_cuong_theo_muc`; các trục `nhat_quan_xuyen_cong`;
    `doi_chieu_sai_lech_sap`, `doi_chieu_bien_de_cuong`, `ma_tran_muc_tieu_bien`, `bien_phai_sinh` (trạng thái duyệt
    công thức); tiêu chí tự động của các cổng chấm SỐNG qua `cong_song.trang_thai_song`; tư vấn số liệu ↔ toàn văn
    `kiem_so_lieu_toan_van`; biên bản Hội đồng Khoa học máy còn hiệu lực (`hoi_dong_khoa_hoc`, đọc tệp). Cộng các phép
    đo MỚI (mã `TN-…`, `PHEP_DO_MOI`) dựng từ dữ kiện máy đọc đã có (study_meta, sổ rủi ro, luật kiểm dữ liệu…).
    Mọi ánh xạ có lý do ghi trong bảng (`ANH_XA_*`): một phép đo chỉ gắn vào ô mà nó thật sự đo.
  • KẾT QUẢ Ô: có phép đo đỏ ⇒ 🔴 · mọi phép đo xanh ⇒ 🟢 · không có phép đo, hoặc còn phép đo «chưa đo được» (kể cả
    khi các phép đo khác xanh — không bao giờ báo xanh khi một phần chưa đo) ⇒ ⚪ · «không áp dụng» chỉ khi phần hoặc
    nguyên tắc không tồn tại với thiết kế theo điều kiện của chính hệ (tổng quan hệ thống không có người tham gia —
    `kiem_chuan_de_cuong_theo_muc._KHONG_NGUOI_THAM_GIA`, `kiem_de_cuong_nop_hoi_dong.KHONG_CAN_DONG_Y`; không có cỡ mẫu
    — `nhat_quan_xuyen_cong.thong_so_bat_buoc`).
  • TRẠNG THÁI TỪNG LOẠI PHÉP ĐO: luật K theo dòng (lỗi «dòng N» rơi vào phần chứa dòng N; không lỗi ⇒ xanh ở các phần
    luật quét); mục K17 đạt/thiếu ⇒ xanh/đỏ, «cảnh báo» (chuẩn chưa đối chiếu bảng gốc) và «chưa đo» ⇒ ⚪; trục nhất
    quán khớp ⇒ xanh, lệch cứng/lệch mềm ⇒ đỏ, cần xem/chưa đủ để so ⇒ ⚪, trục vắng (bộ đối chiếu tự bỏ vì không áp
    dụng) ⇒ không áp dụng, trừ thông số bắt buộc theo thiết kế ⇒ ⚪; tiêu chí cổng PASS ⇒ xanh, BLOCK ⇒ đỏ,
    REVIEW/không đo được ⇒ ⚪, cổng chưa chạy (chưa có checkpoint) ⇒ ⚪ — khâu sau chưa tới không làm đỏ đề cương.

TRỤC TỔNG 5 TIÊU CHÍ (`truc_tong`, in đầu báo cáo): giá trị câu hỏi · phương pháp phù hợp · khả thi · đạo đức · kết
quả kiểm chứng được — mỗi tiêu chí gộp các phép đo của ma trận (bộ lọc có lý do, `TRUC_TONG`) với chốt hệ ngoài ma trận
(FINER G0, cổng chấm sống, xác nhận khả năng tuyển G3, kế hoạch triển khai A13), luật gộp như ô.

K20 (`loi_k20`, nối vào `kiem_de_cuong_nop_hoi_dong.kiem`): ô 🔴 do phép đo mà không khâu nào khác chặn thì chặn — lỗi
của chính K1–K19 đã được các luật đó báo tại chỗ, mục Phụ lục 11 trống đã bị `ho_so_hdd_bvqy175.py kiem` chặn ở khâu
sinh hồ sơ (`nguon_k`), K20 không nhân đôi. Ô ⚪ chỉ BÁO kèm số lượng (`canh_bao_k20`), chưa chặn: chặn ⚪ khi phép đo
chưa xây là làm đỏ giả.

NHÓM H — CỘT ĐẠO ĐỨC VÀ TÔN TRỌNG THEO TỪNG PHẦN (29/11/2026): mục tự đánh giá đạo đức của hồ sơ Hội đồng Đạo đức
BVQY175 (Phụ lục 11, trích sống bằng `ho_so_hdd_bvqy175.trich_du_kien`) ánh xạ vào phần đề cương mà mục đó hỏi
(`ANH_XA_PL11`); mục 4a ↔ cỡ mẫu G3; căn cứ đạo đức và bảo vệ dữ liệu hiện hành, đúng điều (`can_cu_dao_duc`); cam kết
công bố cả kết quả âm tính (Helsinki §36); quy tắc công bố nhóm nhỏ đã cam kết có trong SAP; FINER «đạo đức» của G0.

NHÓM I — ĐỢT PHỦ Ô TRỐNG (01/12/2026): 64/144 ô mỗi đề tài thật chưa có phép đo nào ⇒ thêm phép đo có định nghĩa vận
hành (TN-TON-10/11, TN-KQ-06/07, TN-TL-02, TN-QC-09/10) và 5 tiêu chí cổng đo đúng ô; tiêu chí PASS «nhờ MIỄN TRỪ» tính
⚪, không xanh. Chi tiết, lý do từng phép đo: chú thích đầu nhóm I.

Lệnh:  python3 tools/tam_nguyen_tac_de_cuong.py --study <mã> [--goc <thư mục chứa exports/>] [--json] [--ghi]
       --ghi ghi `MA_TRAN_8_NGUYEN_TAC_<mã>.md/.json` vào thư mục đề tài.
Mã thoát: 0 không 🔴, không ⚪ · 1 có 🔴 · 2 chỉ còn ⚪ · 3 tham số sai.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import du_bao_sai_lech as DBSL  # noqa: E402 — một mẫu «về phía giá trị không» cho mọi luật đọc chiều sai lệch
import skill_standards as S  # noqa: E402
import so_rui_ro as RR  # noqa: E402 — bảng khâu rủi ro dùng chung với G1-AUTO-08

XANH, DO, CHUA_DO, KAD = "xanh", "do", "chua_do", "khong_ap_dung"
BIEU_TUONG = {XANH: "🟢", DO: "🔴", CHUA_DO: "⚪", KAD: "—"}
PHAN: Tuple[str, ...] = tuple(S.DE_CUONG_SECTION_KEYS)


# ═════════════════════════════════ 8 NGUYÊN TẮC — định nghĩa vận hành và nguồn ═════════════════════════════════
@dataclass(frozen=True)
class Nguon:
    ten: str
    phien_ban: str
    nam: str
    pmid: str = ""
    doi: str = ""
    ghi_chu: str = ""


@dataclass(frozen=True)
class NguyenTac:
    khoa: str
    ten_vi: str
    ten_en: str
    dinh_nghia: str
    nguon: Tuple[Nguon, ...]
    goi_y: str  # gợi ý phép đo cần xây cho ô ⚪ của nguyên tắc này


# PMID/DOI dưới đây đã tra PubMed (22/11/2026) và kiểm rút bài bằng tools/check_citation_retraction.py — 6/6 sạch (tầng
# PubMed); hai nguồn của phép đo mới — Gilbert 1996 (PMID 8599488, độ tin cậy giữa người trích hồ sơ) và PRISMA-S
# (PMID 34285662) — tra và kiểm rút bài cùng ngày, sạch. Số đoạn của Tuyên bố Helsinki 2024 đối chiếu trang chính
# thức WMA ngày 22/11/2026 (§16–18 nguy cơ–lợi ích, §19–20 nhóm dễ tổn thương, §21 yêu cầu khoa học,
# §22 nội dung đề cương, §23 hội đồng đạo đức, §24 riêng tư, §26 thông tin cho người tham gia gồm
# quyền từ chối/rút lui, §35 đăng ký, §36 công bố cả kết quả âm tính). Hướng dẫn CIOMS 2016 số 10 và 12 theo
# `can_cu_dao_duc.py` (đã đối chiếu nguyên văn 19/11/2026). Văn bản quy phạm không có PMID: KHÔNG gán định danh.
_HELSINKI = Nguon("Tuyên bố Helsinki (WMA)", "sửa đổi lần thứ 75, Helsinki 10/2024", "2024", pmid="39425955",
                  doi="10.1001/jama.2024.21972")
_SINGAPORE = Nguon("Singapore Statement on Research Integrity (World Conference on Research Integrity)", "2010",
                   "2010", pmid="21390871", doi="10.1080/08989621.2011.557296",
                   ghi_chu="bản đăng lại kèm bình luận: Resnik DB, Shamoo AE. Account Res 2011;18(2):71-5")
_TOP2015 = Nguon("Transparency and Openness Promotion (TOP) Guidelines", "TOP 2015", "2015", pmid="26113702",
                 doi="10.1126/science.aab2374")
_TOP2025 = Nguon("Transparency and Openness Promotion (TOP) Guidelines", "TOP 2025", "2026", pmid="42557573",
                 doi="10.1186/s41073-026-00223-0")
_COSMIN_TAX = Nguon("COSMIN — phân loại và định nghĩa đặc tính đo lường", "Delphi 2010", "2010", pmid="20494804",
                    doi="10.1016/j.jclinepi.2010.02.006")
_COSMIN_CL = Nguon("COSMIN checklist", "2010", "2010", pmid="20169472", doi="10.1007/s11136-010-9606-8")
_CIOMS = Nguon("CIOMS — International Ethical Guidelines for Health-related Research Involving Humans", "2016",
               "2016", ghi_chu="Hướng dẫn 10 (miễn/sửa đổi đồng thuận), Hướng dẫn 12 (dữ liệu)")
_ICH_E6 = Nguon("ICH E6(R3) Good Clinical Practice", "R3 (Step 4)", "2025",
                ghi_chu="chất lượng theo thiết kế, yếu tố trọng yếu chất lượng, quản lý chất lượng dựa trên rủi ro")
_ICH_E9 = Nguon("ICH E9 Statistical Principles for Clinical Trials + phụ lục E9(R1) estimand", "E9 1998; E9(R1) 2019",
                "2019", ghi_chu="định trước kế hoạch phân tích")
_TT43 = Nguon("Thông tư 43/2024/TT-BYT (Hội đồng đạo đức trong nghiên cứu y sinh học)", "ngày 12/12/2024", "2024",
              ghi_chu="Điều 7 khoản 1 điểm b — miễn phiếu tình nguyện; Điều 16 khoản 6 — thẩm định rút gọn")
_LUAT91 = Nguon("Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15", "2025", "2025",
                ghi_chu="kèm Nghị định 356/2025/NĐ-CP hướng dẫn thi hành")

NGUYEN_TAC: Tuple[NguyenTac, ...] = (
    NguyenTac("trung_thuc", "Tính trung thực và minh bạch", "Integrity",
              "Mọi khẳng định và con số có nguồn thật truy được; một thông số mang cùng một giá trị ở mọi hồ sơ trình "
              "các cơ quan; khai kinh phí, xung đột lợi ích, đăng ký; không dẫn bài đã rút.",
              (_SINGAPORE, _HELSINKI, _TOP2025),
              "đối chiếu khẳng định/số liệu của phần này với nguồn có định danh hoặc với cùng thông số ở hồ sơ khác"),
    NguyenTac("khoa_hoc", "Tính khoa học", "Scientific Validity",
              "Câu hỏi dựa trên hiểu biết đầy đủ y văn và khoảng trống thật; thiết kế, cỡ mẫu, kế hoạch phân tích hợp "
              "câu hỏi và mục tiêu; đủ yếu tố của chuẩn báo cáo theo thiết kế (Helsinki §21).",
              (_HELSINKI, _CIOMS),
              "phân xử Hội đồng Khoa học có biên bản còn hiệu lực cho đúng bản đề cương, hoặc tiêu chí chuẩn theo mục"),
    NguyenTac("dao_duc", "Tính đạo đức", "Ethical Conduct",
              "Nghiên cứu chỉ tiến hành sau khi Hội đồng Đạo đức chấp thuận; nguy cơ–gánh nặng được cân với lợi ích và "
              "giảm thiểu; kế hoạch an toàn tương xứng thiết kế (Helsinki §16–18, §23; TT43/2024).",
              (_HELSINKI, _CIOMS, _TT43, _ICH_E6),
              "đối chiếu nội dung đạo đức của phần này với hồ sơ G2 cùng phiên bản"),
    NguyenTac("khach_quan", "Tính khách quan", "Objectivity",
              "Quyết định phân tích và kết cục được định trước, khoá trước dữ liệu, không đổi lén; biện pháp kiểm soát "
              "sai lệch có phân tích tương ứng; vai trò thu thập/giám sát độc lập; khẳng định không khái quát "
              "quá chứng cứ.",
              (_ICH_E9, _TOP2025, _SINGAPORE),
              "kiểm tính định trước: quyết định của phần này đã ghi trước dữ liệu và không đổi giữa các hồ sơ"),
    NguyenTac("tai_lap", "Tính tái lập", "Reproducibility",
              "Người khác làm lại được từ hồ sơ: từ điển biến, công thức phái sinh đã duyệt, đặc tả phân tích máy đọc, "
              "phần mềm và hạt giống, kế hoạch quản lý dữ liệu, tham số cỡ mẫu đủ để tính lại.",
              (_TOP2015, _TOP2025, _ICH_E6),
              "khai đủ tham số/đặc tả máy đọc để người khác làm lại phần này"),
    NguyenTac("hop_le_tin_cay", "Tính hợp lệ và tin cậy", "Validity & Reliability",
              "Biến được định nghĩa và đo đúng khái niệm (giá trị) một cách ổn định (độ tin cậy): công cụ có đặc tính "
              "đo lường, biến khớp công cụ và từ điển, kiểu biến đúng.",
              (_COSMIN_TAX, _COSMIN_CL),
              "đối chiếu định nghĩa đo lường của phần này với công cụ/từ điển (đặc tính đo lường theo COSMIN)"),
    NguyenTac("ton_trong", "Tôn trọng đối tượng nghiên cứu", "Respect for participants",
              "Có đồng thuận tự nguyện hoặc căn cứ miễn hợp pháp; người tham gia được biết quyền từ chối/rút lui không "
              "bị ảnh hưởng chăm sóc; khử định danh, bảo vệ dữ liệu cá nhân (Helsinki §24, §26; CIOMS 2016 HD 10, 12; "
              "TT43/2024; Luật 91/2025/QH15).",
              (_HELSINKI, _CIOMS, _TT43, _LUAT91),
              "đối chiếu biện pháp bảo vệ người tham gia của phần này (đồng thuận, riêng tư, quyền rút lui)"),
    NguyenTac("kiem_soat_cl", "Kiểm soát chất lượng liên tục", "Continuous quality control",
              "Chất lượng theo thiết kế: yếu tố trọng yếu chất lượng, kế hoạch giám sát, sổ rủi ro có biện pháp, CAPA "
              "và người chịu trách nhiệm, luật kiểm dữ liệu — rà lại định kỳ (ICH E6(R3)).",
              (_ICH_E6,),
              "luật kiểm/giới hạn chấp nhận và hành động khắc phục cho hoạt động của phần này"),
)
NT: Tuple[str, ...] = tuple(n.khoa for n in NGUYEN_TAC)
_NT_THEO_KHOA = {n.khoa: n for n in NGUYEN_TAC}


# ═════════════════════════════════ PHẦN của đề cương: nhận theo tiêu đề ═════════════════════════════════
# Thứ tự = ưu tiên. Mẫu ưu tiên chạy TRƯỚC tiêu đề canonical (vd «PHỤ LỤC A. TÓM TẮT KẾ HOẠCH PHÂN TÍCH» là kế hoạch
# phân tích, không phải «Tóm tắt»), tiêu đề canonical của khuôn 18 mục chạy sau, rồi mẫu cho khuôn BVQY175/bản cũ.
_KHONG_PHAN = r"^(?:MỤC LỤC|DANH MỤC)"
_MAU_UU_TIEN: Tuple[Tuple[str, str], ...] = (
    ("tltk", r"TÀI LIỆU THAM KHẢO"),
    ("sap", r"KẾ HOẠCH PHÂN TÍCH|phân tích (số liệu|thống kê)|Xử lý và phân tích"),
    ("dukien_ketqua", r"DỰ KIẾN KẾT QUẢ|Kết quả theo mục tiêu|Đặc điểm đối tượng|bàn luận|khung bảng"),
    ("sailech", r"Hạn chế|Sai số|Sai lệch|khống chế|SƠ ĐỒ NHÂN QUẢ|\bDAG\b|nguy cơ sai lệch"),
)
_MAU_PHAN: Tuple[Tuple[str, str], ...] = (
    ("daoduc", r"Đạo đức|ĐỒNG Ý THAM GIA|ĐỒNG THUẬN|Xung đột lợi ích|PHIẾU ĐỒNG Ý|BẢN THÔNG TIN|An toàn|biến cố"),
    ("quantri_dulieu", r"quản lý dữ liệu|Quản trị dữ liệu|bảo mật"),
    ("phobien", r"phổ biến|Đăng ký nghiên cứu|ứng dụng kết quả"),
    ("tiendo", r"Tiến độ|KẾ HOẠCH THỰC HIỆN|Nhân lực|phân công|kinh phí|nguồn lực|Quản lý rủi ro|CÁN BỘ THAM GIA|"
               r"Tổ chức thực hiện"),
    ("comau", r"Cỡ mẫu"),
    ("doituong", r"chọn mẫu|Tuyển mẫu|Tiêu chuẩn (lựa )?chọn|Tiêu chuẩn loại|Đối tượng nghiên cứu|Nhóm bệnh và nhóm "
                 r"chứng|Lựa chọn nghiên cứu|Sàng lọc"),
    ("bienso", r"Biến số|chỉ số nghiên cứu|Biến kết cục|Biến độc lập|BẢNG BIẾN|MÃ HO[ÁA]|Định nghĩa|Biến dự báo|"
               r"tiêu chuẩn tham chiếu|chuẩn vàng"),
    ("congcu", r"Công cụ|kỹ thuật thu thập|Bộ câu hỏi|Quy trình nghiên cứu|PHIẾU KHẢO SÁT|PHIẾU THU THẬP|"
               r"PHIẾU TRÍCH XUẤT|Cách tính điểm|đặc tính đo lường|Chiến lược tìm|Trích xuất|"
               r"Các bước tiến hành|BỆNH ÁN NGHIÊN CỨU"),
    ("cauhoi", r"Câu hỏi|Giả thuyết"),
    ("muctieu", r"MỤC TIÊU"),
    ("thietke", r"Thiết kế|Địa điểm|Thời gian nghiên cứu|bối cảnh|Ngẫu nhiên|làm mù|giấu phân bổ|Can thiệp|"
                r"ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP|Phương pháp nghiên cứu"),
    ("tongquan", r"TỔNG QUAN|Khung lý thuyết|Khoảng trống"),
    ("datvande", r"ĐẶT VẤN ĐỀ"),
    ("tomtat", r"TÓM TẮT|THÔNG TIN CHUNG|^ĐỀ CƯƠNG"),  # «# ĐỀ CƯƠNG NGHIÊN CỨU…» = khối bìa/tên đề tài
)
_DE_MUC_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_TIEN_TO_DE_MUC = re.compile(r"^\s*(?:PHỤ LỤC\s+[A-Z0-9]+\.?\s*|CHƯƠNG\s+\d+\.?\s*|[\dIVX]+(?:\.\d+)*\.?\s+)",
                             re.IGNORECASE)


def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or ""))


def phan_cua_tieu_de(tieu_de: str) -> Optional[str]:
    """Khoá phần (DE_CUONG_SECTION_KEYS) của MỘT tiêu đề; None khi không nhận ra. «_khong» = mục lục/danh mục."""
    td = re.sub(r"[*_`]", "", _nfc(tieu_de)).strip()
    if re.search(_KHONG_PHAN, td, re.IGNORECASE):
        return "_khong"
    for khoa, mau in _MAU_UU_TIEN:
        if re.search(mau, td, re.IGNORECASE):
            return khoa
    goc = _TIEN_TO_DE_MUC.sub("", td).casefold()
    for khoa in PHAN:
        if goc.startswith(_nfc(S.de_cuong_section(khoa)[1]).casefold()):
            return khoa
    for khoa, mau in _MAU_PHAN:
        if re.search(mau, td, re.IGNORECASE):
            return khoa
    return None


def phan_theo_dong(md: str) -> List[Optional[str]]:
    """Phần của TỪNG dòng (chỉ số 0 = dòng 1). Dòng trước tiêu đề đầu tiên (bìa) thuộc «tomtat».

    Ngữ cảnh: tiêu đề con trong Đặt vấn đề/Tổng quan mang phần của chương (vd «1.2. Công cụ đo lường…» của tổng quan
    KHÔNG phải công cụ của đề tài), trừ «MỤC TIÊU»; trong chương Dự kiến kết quả mang phần của chương, trừ «Hạn chế»;
    nơi khác tiêu đề không nhận ra thì kế thừa tiêu đề cha."""
    dong = _nfc(md).split("\n")
    ra: List[Optional[str]] = []
    ngan: List[Tuple[int, Optional[str]]] = []  # (cấp, phần hiệu lực)
    hien_tai: Optional[str] = "tomtat"
    for d in dong:
        m = _DE_MUC_RE.match(d)
        if m:
            cap = len(m.group(1))
            while ngan and ngan[-1][0] >= cap:
                ngan.pop()
            rieng = phan_cua_tieu_de(m.group(2))
            cha = ngan[-1][1] if ngan else None
            if rieng == "_khong":
                hieu_luc: Optional[str] = None
            elif cha in ("tongquan", "datvande"):
                hieu_luc = "muctieu" if rieng == "muctieu" else cha
            elif cha == "dukien_ketqua":
                hieu_luc = "sailech" if rieng == "sailech" else cha
            else:
                hieu_luc = rieng or cha
            ngan.append((cap, hieu_luc))
            hien_tai = hieu_luc
        ra.append(hien_tai)
    return ra


# ═════════════════════════════════ kết quả phép đo và ngữ cảnh ═════════════════════════════════
@dataclass
class KetQuaDo:
    ma: str
    ten: str
    phan: str
    nguyen_tac: str
    trang_thai: str
    ly_do_anh_xa: str
    chi_tiet: List[str] = field(default_factory=list)
    # True khi lỗi của phép đo ĐÃ bị chặn tại chỗ ở khâu khác — luật K1–K19 của kiem_de_cuong_nop_hoi_dong, hoặc
    # `ho_so_hdd_bvqy175.py kiem` với mục Phụ lục 11 trống — nên K20 chỉ chỉ ra ô, không chặn nhân đôi.
    nguon_k: bool = False


_PLACEHOLDER = re.compile(r"\[(?:CẦN|DỰ THẢO)", re.IGNORECASE)
_DONG_RE = re.compile(r"dòng (\d+)")


def _trong(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, (list, dict)):
        return not v
    return not str(v).strip() or bool(_PLACEHOLDER.search(str(v)))


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


class NguCanh:
    """Dữ kiện của một đề tài, tính lười và giữ lại (mỗi bộ đo chạy MỘT lần cho cả ma trận)."""

    def __init__(self, out_dir: Path, study: str, loi_k: Optional[List[str]] = None):
        self.out_dir = Path(out_dir)
        self.study = study
        self._loi_k = loi_k
        self._dem: Dict[str, Any] = {}
        p = self.out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
        try:
            self.md: Optional[str] = _nfc(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            self.md = None
        self.meta = _doc_json(self.out_dir / "study_meta.json")
        gp = self.meta.get("gate_params") if isinstance(self.meta.get("gate_params"), dict) else {}
        self.gp: Dict[str, Dict[str, Any]] = {k: (v if isinstance(v, dict) else {}) for k, v in gp.items()}
        self.thiet_ke_tho = str(self.gp.get("G1", {}).get("design") or "").strip()
        self.thiet_ke = S.canonical_design_code(self.thiet_ke_tho) or ""

    def _luu(self, khoa: str, ham: Callable[[], Any]) -> Any:
        if khoa not in self._dem:
            try:
                self._dem[khoa] = ham()
            except Exception as e:  # noqa: BLE001 — bộ đo hỏng ⇒ «không đo được», không bao giờ xanh
                self._dem[khoa] = e
        return self._dem[khoa]

    @property
    def phan_dong(self) -> List[Optional[str]]:
        return self._luu("phan_dong", lambda: phan_theo_dong(self.md or ""))

    @property
    def tieu_de_dong(self) -> List[Optional[str]]:
        """Tiêu đề SÂU NHẤT chứa từng dòng (để phân biệt tiêu chuẩn chọn/loại)."""
        def chay() -> List[Optional[str]]:
            ra: List[Optional[str]] = []
            hien: Optional[str] = None
            for d in (self.md or "").split("\n"):
                m = _DE_MUC_RE.match(d)
                if m:
                    hien = m.group(2)
                ra.append(hien)
            return ra
        return self._luu("tieu_de_dong", chay)

    def phan_cua_dong(self, so: int) -> Optional[str]:
        pd = self.phan_dong
        return pd[so - 1] if isinstance(pd, list) and 1 <= so <= len(pd) else None

    def van_phan(self, *khoa: str) -> str:
        """Văn bản các dòng thuộc những phần đã nêu."""
        pd = self.phan_dong
        if not self.md or not isinstance(pd, list):
            return ""
        return "\n".join(d for d, k in zip(self.md.split("\n"), pd) if k in khoa)

    def co_nguoi_tham_gia(self) -> bool:
        import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415
        import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

        return not (self.thiet_ke in KCM._KHONG_NGUOI_THAM_GIA or self.thiet_ke_tho in KDN.KHONG_CAN_DONG_Y)

    def loi_k(self) -> Any:
        if self._loi_k is not None:
            return self._loi_k

        def chay() -> List[str]:
            import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

            global _DANG_TINH
            _DANG_TINH += 1
            try:
                return KDN.kiem(self.out_dir, self.study)
            finally:
                _DANG_TINH -= 1
        return self._luu("loi_k", chay)

    def k17(self) -> Any:
        import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

        return self._luu("k17", lambda: KCM.doi_chieu(self.md or "", self.thiet_ke_tho,
                                                      bien_the=KCM.bien_the_tu_meta(self.meta)))

    def nq(self) -> Any:
        import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

        return self._luu("nq", lambda: NQ.doi_chieu(self.out_dir, self.study))

    def cong(self, gate: str) -> Any:
        def chay() -> Dict[str, Any]:
            import cong_song as CS  # noqa: PLC0415

            return CS.trang_thai_song(gate, self.study, self.out_dir)
        return self._luu("cong_" + gate, chay)

    def g2_da_ky(self) -> Any:
        """Chữ ký Hội đồng Y đức G2 CÒN HIỆU LỰC trên đúng hồ sơ đạo đức hiện hành (`GC.ledger_approved` — cùng tệp
        đích G5 dùng). Lỗi ⇒ trả ngoại lệ (người gọi coi là chưa đo được, không bao giờ xanh)."""
        def chay() -> bool:
            import gate_contract as GC  # noqa: PLC0415

            tep = self.out_dir / TEP_KY_G2.format(study=self.study)
            return bool(GC.ledger_approved("G2", self.study, tep, repo_root=self.out_dir.resolve().parent.parent))
        return self._luu("g2_da_ky", chay)


_DANG_TINH = 0  # >0 khi đang gọi kiem_de_cuong_nop_hoi_dong.kiem từ trong mô-đun này — chặn K20 gọi vòng


def _kq(ma: str, ten: str, phan: str, nt: str, tt: str, ly_do: str, chi_tiet: Sequence[str] = (),
        nguon_k: bool = False) -> KetQuaDo:
    return KetQuaDo(ma, ten, phan, nt, tt, ly_do, [str(x) for x in chi_tiet], nguon_k)


# ═════════════════════════════════ A. LUẬT K1–K19 (kiem_de_cuong_nop_hoi_dong) ═════════════════════════════════
# K theo DÒNG: lỗi «dòng N» rơi vào phần chứa dòng N; không lỗi ⇒ xanh ở các phần luật quét. Khoá: (phần, nguyên tắc).
ANH_XA_K_DONG: Tuple[Tuple[str, str, Tuple[str, ...], str, str], ...] = (
    ("K10", "Số liệu kiểu kết quả có trích dẫn trong cùng mệnh đề", ("datvande", "tongquan", "dukien_ketqua"),
     "trung_thuc", "con số không nguồn là khẳng định không truy được (Singapore: trung thực; bác sĩ 20/11/2026)"),
    ("K12", "Mỗi tài liệu tham khảo đỡ một câu cụ thể, không trích gộp", ("datvande", "tongquan", "dukien_ketqua",
                                                                          "tltk"),
     "trung_thuc", "trích gộp/không trích làm mất truy nguyên từng khẳng định"),
    ("K15", "Khẳng định khái quát/định lượng mơ hồ có trích dẫn", ("datvande", "tongquan", "dukien_ketqua"),
     "khach_quan", "«đa số», «đã được chứng minh» không nguồn là khái quát vượt chứng cứ"),
    ("K16", "Câu nêu đã tra nguồn khớp nhật ký PRISMA-S", ("tongquan",),
     "trung_thuc", "khai đã tra một nguồn mà nhật ký không ghi là khai sai quá trình tìm"),
)
_K3_NHAN = {
    "đặt vấn đề": ("datvande", "khoa_hoc"), "mục tiêu nghiên cứu": ("muctieu", "khoa_hoc"),
    "tổng quan tài liệu": ("tongquan", "khoa_hoc"), "đối tượng và phương pháp": ("thietke", "khoa_hoc"),
    "đạo đức nghiên cứu": ("daoduc", "dao_duc"), "dự kiến kết quả": ("dukien_ketqua", "khoa_hoc"),
    "kế hoạch thực hiện": ("tiendo", "khoa_hoc"), "tài liệu tham khảo": ("tltk", "trung_thuc"),
    "phụ lục bản thông tin/phiếu đồng ý": ("daoduc", "ton_trong"),
    "phụ lục công cụ thu thập": ("congcu", "tai_lap"),
}
ANH_XA_K_CO_DINH: Tuple[Tuple[str, str, str, str, str], ...] = (
    ("K5", "Cỡ mẫu, hiệu ứng thiết kế đã chốt ở G3 có trong đề cương", "comau", "trung_thuc",
     "con số trình Hội đồng phải là con số đã tính và chốt"),
    ("K6", "Mọi PMID nằm trong biên nhận rút bài A12 sạch", "tltk", "trung_thuc", "không dẫn bài đã rút"),
    ("K9", "Biểu bảng dự kiến đúng chuẩn, mỗi mục tiêu có bảng/biểu, ước lượng kèm KTC 95%", "dukien_ketqua",
     "khoa_hoc", "kết quả dự kiến phải trả lời từng mục tiêu bằng ước lượng có độ chính xác"),
    ("K13", "Tài liệu có PMID đúng Vancouver/NLM theo biên nhận A12", "tltk", "tai_lap",
     "trích dẫn đúng định danh để người đọc tìm lại được nguồn"),
)


def do_luat_k(ctx: NguCanh) -> List[KetQuaDo]:
    ra: List[KetQuaDo] = []
    if ctx.md is None:
        return ra
    loi = ctx.loi_k()
    if isinstance(loi, Exception):
        ly = f"bộ kiểm đề cương nộp hỏng: {type(loi).__name__}"
        for ma, ten, ds, nt, ly_do in ANH_XA_K_DONG:
            ra += [_kq(ma, ten, p, nt, CHUA_DO, ly_do, [ly], True) for p in ds]
        return ra
    theo_ma: Dict[str, List[str]] = {}
    for x in loi:
        theo_ma.setdefault(str(x).split(" ", 1)[0], []).append(str(x))
    for ma, ten, ds, nt, ly_do in ANH_XA_K_DONG:
        if ma == "K16":
            import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

            if KDN.nhat_ky_prisma_s(ctx.out_dir) is None:
                ra.append(_kq(ma, ten, "tongquan", nt, KAD, ly_do, ["đề tài không có nhật ký PRISMA-S"], True))
                continue
        theo_phan: Dict[str, List[str]] = {p: [] for p in ds}
        for x in theo_ma.get(ma, []):
            m = _DONG_RE.search(x)
            p = ctx.phan_cua_dong(int(m.group(1))) if m else None
            if p is None:
                p = ds[-1] if ma == "K12" and not m else ds[0]
                if m:
                    x += " (dòng ngoài các phần đã nhận diện)"
            theo_phan.setdefault(p, []).append(x)
        for p, ds_loi in theo_phan.items():
            ra.append(_kq(ma, ten, p, nt, DO if ds_loi else XANH, ly_do, ds_loi[:8], True))
    # K3 — đủ chương mục
    k3 = theo_ma.get("K3", [])
    for nhan, (p, nt) in _K3_NHAN.items():
        if nhan.startswith("phụ lục bản thông tin") and not ctx.co_nguoi_tham_gia():
            continue
        thieu = [x for x in k3 if f"«{nhan}»" in x]
        ra.append(_kq("K3", f"Có chương/mục «{nhan}»", p, nt, DO if thieu else XANH,
                      "thiếu chương thì Hội đồng không thẩm định được nội dung đó", thieu, True))
    for ma, ten, p, nt, ly_do in ANH_XA_K_CO_DINH:
        ds_loi = theo_ma.get(ma, [])
        ra.append(_kq(ma, ten, p, nt, DO if ds_loi else XANH, ly_do, ds_loi[:8], True))
    # K14 — chỉ phần «≥ 50% tài liệu xuất bản trong 10 năm» (hiểu biết y văn hiện hành, Helsinki §21); K14 chỉ áp
    # cho đề cương theo khuôn BVQY175 (có «# CHƯƠNG 1.»)
    ly14 = "nền y văn hiện hành: ≥ 50% tài liệu tham khảo trong 10 năm (Helsinki §21 — hiểu biết đầy đủ y văn)"
    if re.search(r"^# CHƯƠNG 1\.", ctx.md, re.M):
        moi = [x for x in theo_ma.get("K14", []) if "xuất bản trong 10 năm" in x]
        ra.append(_kq("K14", "Tài liệu tham khảo cập nhật (10 năm)", "tltk", "khoa_hoc", DO if moi else XANH, ly14,
                      moi, True))
    else:
        ra.append(_kq("K14", "Tài liệu tham khảo cập nhật (10 năm)", "tltk", "khoa_hoc", KAD, ly14,
                      ["K14 chỉ áp cho khuôn BVQY175"], True))
    return ra


# ═════════════════════════════════ B. TỪNG MỤC K17 (kiem_chuan_de_cuong_theo_muc) ═════════════════════════════════
# Phần đầu tiên mục khai (`MucKiem.phan[0]`) là nơi mục sống ⇒ (phần đề cương, nguyên tắc) với lý do.
ANH_XA_K17_PHAN: Dict[str, Tuple[str, str, str]] = {
    "bia": ("tomtat", "trung_thuc", "thông tin nhận diện đề tài, đăng ký, nhà tài trợ"),
    "dau": ("tomtat", "trung_thuc", "tên đề tài nêu đúng thiết kế"),
    "tom_tat": ("tomtat", "trung_thuc", "tóm tắt nêu đúng thiết kế và nội dung"),
    "dat_van_de": ("datvande", "khoa_hoc", "lý do khoa học của đề tài"),
    "tong_quan": ("tongquan", "khoa_hoc", "nền y văn và khoảng trống"),
    "cau_hoi": ("cauhoi", "khoa_hoc", "câu hỏi/giả thuyết định trước"),
    "muc_tieu": ("muctieu", "khoa_hoc", "mục tiêu cụ thể đo được"),
    "muc_tieu_nc": ("muctieu", "khoa_hoc", "mục tiêu, câu hỏi, giả thuyết của chính đề tài"),
    "thiet_ke": ("thietke", "khoa_hoc", "thiết kế hợp câu hỏi"),
    "dia_diem": ("thietke", "tai_lap", "bối cảnh, thời gian đủ để làm lại"),
    "ngau_nhien": ("thietke", "khach_quan", "ngẫu nhiên hoá/giấu phân bổ/làm mù chống sai lệch"),
    "can_thiep": ("thietke", "tai_lap", "can thiệp mô tả đủ để lặp lại"),
    "tiep_can": ("thietke", "khoa_hoc", "cách tiếp cận định tính hợp câu hỏi"),
    "nhom_nc": ("thietke", "khach_quan", "phản tư/vai trò người thu thập định tính"),
    "doi_tuong": ("doituong", "khoa_hoc", "tiêu chuẩn chọn/loại định nghĩa đúng quần thể"),
    "chon_mau": ("doituong", "khach_quan", "quy trình chọn mẫu chống sai lệch chọn"),
    "chon_nc": ("doituong", "khach_quan", "quy trình chọn nghiên cứu chống sai lệch chọn"),
    "trinh_bay_ca": ("doituong", "khoa_hoc", "mô tả ca đủ thông tin lâm sàng"),
    "co_mau": ("comau", "khoa_hoc", "cỡ mẫu có cơ sở"),
    "bien_so": ("bienso", "hop_le_tin_cay", "biến định nghĩa và đo đúng khái niệm"),
    "phoi_nhiem": ("bienso", "hop_le_tin_cay", "phơi nhiễm định nghĩa và đo đúng"),
    "du_bao": ("bienso", "hop_le_tin_cay", "biến dự báo/kết cục dự báo định nghĩa đúng"),
    "xet_nghiem": ("bienso", "hop_le_tin_cay", "xét nghiệm và chuẩn tham chiếu đo đúng"),
    "bang_bien": ("bienso", "tai_lap", "bảng biến/mã hoá đủ để nhập và phân tích lại"),
    "danh_muc_ma": ("bienso", "tai_lap", "danh mục mã đủ để làm lại"),
    "cong_cu": ("congcu", "hop_le_tin_cay", "công cụ đo có đặc tính đo lường"),
    "phieu": ("congcu", "tai_lap", "phiếu thu thập đính kèm để lặp lại"),
    "quy_trinh": ("congcu", "tai_lap", "quy trình thu thập mô tả đủ"),
    "trich_xuat": ("congcu", "tai_lap", "quy trình trích xuất mô tả đủ"),
    "tim_kiem": ("congcu", "tai_lap", "chiến lược tìm tái lập được"),
    "phu_luc_tim": ("congcu", "tai_lap", "chuỗi tìm đầy đủ trong phụ lục"),
    "quan_ly_dl": ("quantri_dulieu", "tai_lap", "quản lý dữ liệu đủ để truy vết"),
    "phan_tich": ("sap", "khoa_hoc", "phương pháp phân tích hợp mục tiêu"),
    "tong_hop": ("sap", "khoa_hoc", "phương pháp tổng hợp hợp câu hỏi"),
    "kinh_te": ("sap", "khoa_hoc", "phương pháp đánh giá kinh tế"),
    "du_kien_kq": ("dukien_ketqua", "khoa_hoc", "kết quả dự kiến theo mục tiêu"),
    "ban_luan": ("dukien_ketqua", "khach_quan", "bàn luận không vượt chứng cứ"),
    "sai_so": ("sailech", "khach_quan", "nhận diện và khống chế sai lệch"),
    "nguy_co": ("sailech", "khach_quan", "đánh giá nguy cơ sai lệch"),
    "han_che": ("sailech", "trung_thuc", "nêu thẳng hạn chế"),
    "dao_duc": ("daoduc", "dao_duc", "chấp thuận và nội dung đạo đức"),
    "giam_sat": ("daoduc", "kiem_soat_cl", "giám sát an toàn/biến cố"),
    "pho_bien": ("phobien", "trung_thuc", "đăng ký và phổ biến minh bạch"),
    "kinh_phi": ("tiendo", "trung_thuc", "khai nguồn kinh phí"),
    "nhan_luc": ("tiendo", "kiem_soat_cl", "phân công trách nhiệm thực hiện"),
    "tien_do": ("tiendo", "kiem_soat_cl", "tiến độ theo mốc"),
}
# Ghi đè theo CHỦ ĐỀ mục (thắng ánh xạ theo phần): đồng thuận/riêng tư ⇒ tôn trọng đối tượng; kinh phí/xung đột lợi
# ích/đăng ký ⇒ trung thực–minh bạch.
_K17_CHU_DE: Tuple[Tuple[str, str, str], ...] = (
    (r"consent|đồng (ý|thuận)|privacy|confidential|riêng tư|bảo mật|dữ liệu cá nhân|miễn",
     "ton_trong", "đồng thuận/riêng tư của người tham gia"),
    (r"conflict|competing|xung đột lợi ích|fund|tài trợ|kinh phí|sponsor|regist|đăng ký",
     "trung_thuc", "khai kinh phí/xung đột lợi ích/đăng ký"),
)


def do_k17(ctx: NguCanh) -> List[KetQuaDo]:
    if ctx.md is None:
        return []
    kq = ctx.k17()
    if isinstance(kq, Exception):
        return [_kq("K17", "Chuẩn báo cáo theo mục", "thietke", "khoa_hoc", CHUA_DO, "chuẩn theo thiết kế",
                    [f"bộ đối chiếu K17 hỏng: {type(kq).__name__}"], True)]
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    muc_theo_ma: Dict[Tuple[str, str], Any] = {}
    for chuan, _ in kq["chuan"]:
        for m in KCM.danh_sach_muc(chuan, ctx.thiet_ke_tho) or []:
            muc_theo_ma[(m.chuan, m.ma)] = m
    ra: List[KetQuaDo] = []
    for r in kq["ket_qua"]:
        if r.trang_thai in ("khong_ap_dung", "bao_cao"):
            continue
        if KCM.cho_dot_chuan(r.chuan):
            # 22/12/2026: chuẩn thuộc đợt còn dự thảo CHƯA phải chuẩn của khâu — ô ⚪ của nó sẽ chặn khoá lại G1
            # (`chuan_khoa.truc_ma_tran`) trước khi bác sĩ duyệt đợt. K17/`canh_bao_k17` vẫn in đủ mục kèm mã đợt.
            continue
        m = muc_theo_ma.get((r.chuan, r.ma))
        phan_k17 = (m.phan[0] if m and m.phan else "thiet_ke")
        p, nt, ly_do = ANH_XA_K17_PHAN.get(phan_k17, ("thietke", "khoa_hoc", "mục chuẩn theo thiết kế"))
        chu_de = f"{r.chu_de} {r.ma}"
        for mau, nt2, ly2 in _K17_CHU_DE:
            if re.search(mau, chu_de, re.IGNORECASE):
                nt, ly_do = nt2, ly2
                break
        tt = {"dat": XANH, "thieu": DO}.get(r.trang_thai, CHUA_DO)
        chi = list(r.thieu) if r.trang_thai == "thieu" else ([r.ly_do] if r.ly_do else [])
        if r.trang_thai == "canh_bao":
            chi = ["chuẩn chưa đối chiếu bảng gốc — tiêu chí chưa đủ tin cậy để kết luận"] + list(r.thieu)
        ra.append(_kq(f"K17:{r.chuan}:{r.ma}", f"{r.chuan} mục {r.ma} — {r.chu_de}", p, nt, tt,
                      f"{ly_do} (phần K17 «{phan_k17}»)", chi[:6], True))
    return ra


# ═════════════════════════════════ C. TRỤC NHẤT QUÁN XUYÊN CỔNG ═════════════════════════════════
# Trục bao bộ đối chiếu đã gọi thẳng ở mục D (kiem_soat_sai_lech, bien_de_cuong, ma_tran_muc_tieu) KHÔNG lặp ở đây.
ANH_XA_NQ: Dict[str, Tuple[str, str, str]] = {
    "co_mau": ("comau", "trung_thuc", "cỡ mẫu cùng một giá trị ở G3, đăng ký, SAP"),
    "alpha": ("comau", "trung_thuc", "alpha cùng giá trị ở G3 và SAP"),
    "power": ("comau", "trung_thuc", "lực mẫu cùng giá trị ở G3 và SAP"),
    "sai_so_d": ("comau", "trung_thuc", "sai số cho phép cùng giá trị ở G3 và SAP"),
    "co_mau_tinh_lai": ("comau", "tai_lap", "tính lại từ tham số đã ghim ra đúng cỡ mẫu"),
    "co_mau_cho_ket_cuc": ("comau", "khoa_hoc", "cỡ mẫu được tính cho kết cục chính"),
    "tai_lieu_nop_co_mau": ("comau", "trung_thuc", "mọi tài liệu nộp ghi đúng cỡ mẫu"),
    "chon_mau_co_mau": ("doituong", "khoa_hoc", "chọn mẫu cụm khớp hiệu ứng thiết kế của cỡ mẫu"),
    "ky_thuat_chon_mau": ("doituong", "trung_thuc", "kỹ thuật chọn mẫu mô tả giống nhau ở mọi hồ sơ"),
    "thiet_ke": ("thietke", "trung_thuc", "mã thiết kế cùng giá trị ở mọi cổng và đăng ký"),
    "mo_ta_thiet_ke": ("thietke", "trung_thuc", "thiết kế, tuyển mẫu, phiên bản SAP mô tả nhất quán"),
    "chuan_bao_cao": ("thietke", "tai_lap", "cùng bộ chuẩn báo cáo ở mọi hồ sơ"),
    "quan_the": ("doituong", "trung_thuc", "quần thể diễn đạt nhất quán giữa các cổng"),
    "ket_cuc_chinh": ("bienso", "khach_quan", "kết cục chính không đổi giữa các cổng (chống đổi kết cục)"),
    "thoi_diem_ket_cuc": ("bienso", "khach_quan", "thời điểm đo kết cục chính không đổi"),
    "loai_gia_thuyet": ("cauhoi", "khach_quan", "loại giả thuyết định trước, cùng ở G0, G3, SAP"),
    "cau_hoi_gia_thuyet": ("cauhoi", "khoa_hoc", "câu hỏi/giả thuyết phủ mục tiêu"),
    "muc_tieu_phan_tich": ("sap", "khoa_hoc", "mỗi mục tiêu có phân tích trong SAP"),
    "muc_tieu_ho_so_g2": ("muctieu", "trung_thuc", "mục tiêu trình Hội đồng Đạo đức giống mục tiêu đã chốt"),
    "tong_quan_khoang_trong": ("tongquan", "khoa_hoc", "có khoảng trống nghiên cứu"),
    "trich_dan_tong_quan": ("tongquan", "trung_thuc", "danh mục tài liệu khớp trích dẫn trong thân"),
    "ten_de_tai": ("tomtat", "trung_thuc", "tên đề tài giống nhau ở mọi nơi"),
    "cong_cu_tu_dien": ("congcu", "hop_le_tin_cay", "mã đáp án của phiếu khớp từ điển nhập liệu"),
    "cong_cu_do_luong": ("congcu", "hop_le_tin_cay", "đặc tính đo lường của công cụ truy nguyên được"),
    "quy_trinh_du_lieu": ("quantri_dulieu", "kiem_soat_cl", "quyết định quy trình dữ liệu không mâu thuẫn"),
    "de_cuong_nop": ("tomtat", "trung_thuc", "phiên bản, kế hoạch phân tích, phiếu đồng ý, kinh phí khớp hồ sơ"),
    "dac_ta_cho_bo_bien": ("sap", "tai_lap", "đặc tả phân tích dùng đúng bộ biến"),
    "dac_ta_phan_tich": ("sap", "tai_lap", "đặc tả phân tích máy đọc chạy được"),
}
_NQ_MUC = {"khop": XANH, "lech_cung": DO, "lech_mem": DO, "can_xem": CHUA_DO, "chua_du": CHUA_DO}
# Trục đo LẠI đúng điều một luật K đã đo trên đề cương nộp ⇒ đánh dấu nguồn K (K20 không chặn lần hai cùng một lỗi).
NQ_TRUNG_K: Dict[str, str] = {"tai_lieu_nop_co_mau": "K5 (cỡ mẫu G3 có trong đề cương)",
                              "trich_dan_tong_quan": "K6/K12 (PMID trong biên nhận A12, mỗi tài liệu được trích)"}


def do_nhat_quan(ctx: NguCanh) -> List[KetQuaDo]:
    kq = ctx.nq()
    ra: List[KetQuaDo] = []
    if isinstance(kq, Exception) or not isinstance(kq, dict):
        for ma, (p, nt, ly) in ANH_XA_NQ.items():
            ra.append(_kq("NQ:" + ma, "Nhất quán xuyên cổng: " + ma, p, nt, CHUA_DO, ly,
                          [f"bộ đối chiếu nhất quán hỏng: {type(kq).__name__}"]))
        return ra
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    theo_ma = {k.get("ma"): k for k in kq.get("thong_so") or []}
    co_loi_chuoi = "chuoi_loi" in theo_ma
    bat_buoc = set(NQ.thong_so_bat_buoc(ctx.thiet_ke_tho or None))
    for ma, (p, nt, ly) in ANH_XA_NQ.items():
        k = theo_ma.get(ma)
        if k is None:
            if ma in bat_buoc:
                ra.append(_kq("NQ:" + ma, "Nhất quán xuyên cổng: " + ma, p, nt, CHUA_DO, ly,
                              ["thông số bắt buộc theo thiết kế nhưng bộ đối chiếu không trả trục này"]))
            elif co_loi_chuoi and ma in NQ.TRUC_CHUOI:
                ra.append(_kq("NQ:" + ma, "Nhất quán xuyên cổng: " + ma, p, nt, CHUA_DO, ly,
                              ["một trục chuỗi lỗi khi chạy — không biết có phải trục này"]))
            else:
                ra.append(_kq("NQ:" + ma, "Nhất quán xuyên cổng: " + ma, p, nt, KAD, ly,
                              ["bộ đối chiếu không áp dụng trục này cho đề tài"]))
            continue
        tt = _NQ_MUC.get(str(k.get("muc")), CHUA_DO)
        chi = [f"{k.get('muc')}: {str(k.get('ghi_chu') or '')[:300]}"]
        if ma in NQ_TRUNG_K:
            chi.append("cùng điều với " + NQ_TRUNG_K[ma] + " — K20 không chặn lần hai")
        ra.append(_kq("NQ:" + ma, f"Nhất quán xuyên cổng: {k.get('ten') or ma}", p, nt, tt, ly, chi,
                      nguon_k=ma in NQ_TRUNG_K))
    return ra


# ═════════════════════════════════ D. TIÊU CHÍ TỰ ĐỘNG CỦA CỔNG (chấm sống) ═════════════════════════════════
# Chỉ tiêu chí đo NỘI DUNG đề cương/hồ sơ; tiêu chí về chữ ký/cổng trước đã chốt chưa (vd G2-AUTO-02, G3-AUTO-01,
# G4-AUTO-12) hay về dữ liệu thật (G5-AUTO-04…09) KHÔNG thuộc ma trận đề cương.
ANH_XA_CONG: Dict[str, Tuple[str, str, str]] = {
    "G0-AUTO-02": ("datvande", "trung_thuc", "nền bằng chứng là PMID thật từ PubMed"),
    "G0-AUTO-03": ("tongquan", "trung_thuc", "số kết quả tìm dùng để kết luận khoảng trống là số thật"),
    "G0-AUTO-06": ("tongquan", "khoa_hoc", "đã tra sổ đăng ký thử nghiệm trước khi khẳng định tính mới"),
    "G1-AUTO-02d": ("thietke", "khoa_hoc", "thiết kế hợp loại câu hỏi đã chốt"),
    "G1-AUTO-02b": ("thietke", "kiem_soat_cl", "ICH E6(R3) Annex 2: phù hợp mục đích và giám sát"),
    "G1-AUTO-03": ("thietke", "khoa_hoc", "chuẩn báo cáo khớp thiết kế"),
    "G1-AUTO-03b": ("thietke", "khoa_hoc", "chuẩn đề cương khớp thiết kế"),
    "G1-AUTO-04b": ("sailech", "khach_quan", "so sánh phương án và kiểm soát đủ nhóm sai lệch"),
    "G1-AUTO-06": ("tongquan", "trung_thuc", "bằng chứng trong sổ chứng cứ có PMID/DOI"),
    "G2-AUTO-01": ("daoduc", "trung_thuc", "hồ sơ không tự gán số phê duyệt, không PII, không tự xưng đã khoá"),
    "G2-AUTO-02b": ("daoduc", "dao_duc", "Annex 2: hội đồng đạo đức, đồng thuận, riêng tư, quản trị dữ liệu"),
    "G2-AUTO-03": ("daoduc", "ton_trong", "bộ hồ sơ có phiếu đồng ý đủ mục theo thiết kế"),
    "G2-AUTO-04": ("phobien", "trung_thuc", "WHO TRDS đủ 24 mục"),
    "G2-AUTO-07": ("daoduc", "dao_duc", "kế hoạch an toàn tương xứng thiết kế"),
    "G2-AUTO-08": ("phobien", "trung_thuc", "mục khoa học của đăng ký có nội dung thật"),
    "G2-AUTO-11": ("phobien", "trung_thuc", "quyết định đăng ký khớp nghĩa vụ đăng ký (Helsinki §35)"),
    "G2-AUTO-12": ("daoduc", "ton_trong", "bảo vệ bổ sung cho nhóm dễ tổn thương có trong quần thể (CIOMS 15–19)"),
    "G3-AUTO-05": ("comau", "trung_thuc", "effect size có định danh nguồn thật"),
    "G3-AUTO-06": ("comau", "khoa_hoc", "effect size đọc từ toàn văn, không phải số thô"),
    "G3-AUTO-07": ("comau", "khoa_hoc", "alpha/power theo quy ước, đã xử lý đa so sánh"),
    "G3-AUTO-08": ("comau", "trung_thuc", "tham số phụ của công thức có nguồn"),
    "G3-AUTO-12": ("comau", "hop_le_tin_cay", "thiết kế chùm: ICC có nguồn, hiệu ứng thiết kế đúng số học"),
    "G3-AUTO-13": ("comau", "khoa_hoc", "cỡ mẫu chốt đủ lực, có phương pháp"),
    "G3-AUTO-14": ("comau", "tai_lap", "tham số đã ghim đủ để chạy lại ra cùng cỡ mẫu"),
    "G3-AUTO-15": ("comau", "tai_lap", "khai công thức và phần mềm/phiên bản"),
    "G4-AUTO-03": ("sap", "trung_thuc", "số liệu SAP khớp G3 hiện tại"),
    "G4-AUTO-04": ("sap", "hop_le_tin_cay", "phân tích đa biến có EPV/VIF"),
    "G4-AUTO-05": ("sap", "khoa_hoc", "xử lý dữ liệu thiếu có nội dung thật"),
    "G4-AUTO-06": ("sap", "khach_quan", "đa so sánh định trước"),
    "G4-AUTO-07": ("sap", "khach_quan", "phân nhóm nhỏ định trước (chống HARKing)"),
    "G4-AUTO-08": ("sap", "tai_lap", "phần mềm và hạt giống cụ thể"),
    "G4-AUTO-11": ("sap", "khach_quan", "kết cục chính của SAP khớp câu hỏi đã chốt"),
    # Đợt phủ ô trống 01/12/2026 — tiêu chí đang chấm sống mà đo ĐÚNG điều của ô (không chỉ «có liên quan»):
    "G1-AUTO-02c": ("thietke", "khach_quan", "thiết kế do người có thẩm quyền ghim trước, không bị máy thay bằng suy "
                    "luận (định trước, ICH E9)"),
    "G1-AUTO-04": ("thietke", "khach_quan", "thiết kế chốt tường minh, không còn suy luận mơ hồ để chọn lại sau khi "
                   "thấy dữ liệu"),
    "G3-AUTO-18": ("comau", "khach_quan", "tham số cỡ mẫu đã ghim trước khớp giá trị thật đem vào phép tính (không "
                   "chỉnh ngầm để ra N mong muốn)"),
    "G3-AUTO-19": ("muctieu", "tai_lap", "ma trận mục tiêu → biến → câu hỏi → phân tích máy đọc phủ mọi mục tiêu: "
                   "người khác lần lại được từ mục tiêu tới phép phân tích"),
    "G2-AUTO-06b": ("daoduc", "kiem_soat_cl", "kiểm soát thay đổi: hồ sơ đạo đức được sinh lại theo đúng thiết kế "
                    "hiện hành, không trình bản lỗi thời (ICH E6(R3) hồ sơ thiết yếu)"),
    "G5-AUTO-01": ("quantri_dulieu", "tai_lap", "có DMP, từ điển dữ liệu, mã làm sạch/kiểm chất lượng"),
    "G5-AUTO-02": ("quantri_dulieu", "ton_trong", "từ điển dữ liệu không có định danh trực tiếp"),
    "G5-AUTO-03": ("quantri_dulieu", "kiem_soat_cl", "DMP phủ vòng đời dữ liệu theo ICH E6(R3)"),
    "G5-AUTO-11": ("bienso", "hop_le_tin_cay", "từ điển nhập liệu ↔ đề cương ↔ phiếu đồng bộ"),
    "G5-AUTO-12": ("bienso", "tai_lap", "từ điển dựng từ bộ biến riêng, phủ ma trận mục tiêu–biến"),
    "G5-AUTO-13": ("congcu", "trung_thuc", "phiếu trình Hội đồng Đạo đức khớp câu hỏi dùng để nhập liệu"),
    "G5-AUTO-14": ("quantri_dulieu", "kiem_soat_cl",
                   "sai số nhập liệu được ĐO so với ngưỡng khai trước (nhập kép/kiểm mẫu)"),
}
_CONG_MUC = {"PASS": XANH, "BLOCK": DO, "BLOCKED": DO, "FAIL": DO}
_MIEN_TRU_RE = re.compile(r"MIỄN TRỪ", re.IGNORECASE)


def do_cong(ctx: NguCanh) -> List[KetQuaDo]:
    ra: List[KetQuaDo] = []
    theo_cong: Dict[str, List[str]] = {}
    for ma in ANH_XA_CONG:
        theo_cong.setdefault(ma.split("-", 1)[0], []).append(ma)
    for g, ds in theo_cong.items():
        if not (ctx.out_dir / f"{g}_checkpoint.json").is_file():
            for ma in ds:
                p, nt, ly = ANH_XA_CONG[ma]
                ra.append(_kq(ma, f"Tiêu chí {ma}", p, nt, CHUA_DO, ly, [f"cổng {g} chưa chạy (chưa có checkpoint)"]))
            continue
        s = ctx.cong(g)
        bc = s.get("bao_cao") if isinstance(s, dict) else None
        tieu_chi = {c.get("id"): c for c in ((bc or {}).get("automatic_criteria") or []) if isinstance(c, dict)}
        for ma in ds:
            p, nt, ly = ANH_XA_CONG[ma]
            if isinstance(s, Exception) or not bc:
                why = (s.get("ly_do") if isinstance(s, dict) else type(s).__name__)
                ra.append(_kq(ma, f"Tiêu chí {ma}", p, nt, CHUA_DO, ly, [f"cổng {g} không chấm sống được: {why}"]))
                continue
            c = tieu_chi.get(ma)
            if c is None:
                ra.append(_kq(ma, f"Tiêu chí {ma}", p, nt, CHUA_DO, ly, [f"bộ chấm {g} không trả tiêu chí này"]))
                continue
            st = str(c.get("status") or "").upper()
            bc_ev = str(c.get("evidence") or "")
            tt_c = _CONG_MUC.get(st, CHUA_DO)
            chi_c = [f"{st}: {bc_ev[:240]}"]
            if tt_c == XANH and _MIEN_TRU_RE.search(bc_ev):
                # PASS nhờ miễn trừ (luật mới không hạ cấp quyết định đã ký) KHÔNG chứng minh tiêu chí đạt ⇒ ⚪
                tt_c = CHUA_DO
                chi_c.insert(0, "PASS nhờ MIỄN TRỪ — tiêu chí chưa được chứng minh đạt, không tính là xanh")
            ra.append(_kq(ma, f"{ma} — {str(c.get('label') or '')[:110]}", p, nt, tt_c, ly, chi_c))
    return ra


# ═════════════════════════════════ E. BỘ ĐỐI CHIẾU RIÊNG ═════════════════════════════════
def do_doi_chieu(ctx: NguCanh) -> List[KetQuaDo]:
    ra: List[KetQuaDo] = []

    # E1 — biện pháp kiểm soát sai lệch G1 ↔ phân tích SAP
    def e1() -> KetQuaDo:
        import doi_chieu_sai_lech_sap as DSL  # noqa: PLC0415

        ly = "biện pháp khống chế sai lệch đã hứa có phân tích tương ứng trong SAP"
        k = DSL.kiem(ctx.out_dir, ctx.study)
        tt = k.get("trang_thai")
        if tt == DSL.TRANG_THAI_KHONG_CO and k.get("khong_ap_dung"):
            return _kq("DC-SAI-LECH", "Sai lệch G1 ↔ SAP", "sailech", "khach_quan", KAD, ly, [k.get("tom_tat")])
        st = {DSL.TRANG_THAI_DAT: XANH, DSL.TRANG_THAI_CHUA_DAT: DO}.get(tt, CHUA_DO)
        chi = [str(k.get("tom_tat"))] + [f"{x.get('ma')}: {x.get('noi_dung')}" for x in k.get("loi") or []][:6]
        return _kq("DC-SAI-LECH", "Sai lệch G1 ↔ SAP (doi_chieu_sai_lech_sap)", "sailech", "khach_quan", st, ly, chi)

    # E2 — bảng biến của đề cương/bộ biến đã duyệt ↔ bản máy
    def e2() -> KetQuaDo:
        import doi_chieu_bien_de_cuong as DBC  # noqa: PLC0415

        ly = "biến đo đúng như đề cương đã duyệt (mã giá trị, loại biến, biến phái sinh)"
        k = DBC.doi_chieu(ctx.out_dir, ctx.study)
        st = {"DONG_BO": XANH, "LECH": DO}.get(k.trang_thai, CHUA_DO)
        chi = [f"{k.trang_thai}: {k.so_lech} lệch, {len(k.phat_hien) - k.so_lech} cần xem"]
        if k.khong_do_duoc:
            chi.append(str(k.khong_do_duoc))
        chi += [f"{p.luat} {p.bien}: {p.chi_tiet}" for p in k.phat_hien if p.muc == "LECH"][:6]
        return _kq("DC-BIEN", "Biến ↔ đề cương (doi_chieu_bien_de_cuong)", "bienso", "hop_le_tin_cay", st, ly, chi)

    # E3 — ma trận mục tiêu → biến → câu hỏi → phân tích
    def e3() -> KetQuaDo:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        ly = "mỗi yếu tố của mục tiêu có biến, câu hỏi và phân tích tương ứng"
        k = MT.kiem(ctx.out_dir, ctx.study)
        st = {MT.TRANG_THAI_DAT: XANH, MT.TRANG_THAI_CHUA_DAT: DO}.get(k.get("trang_thai"), CHUA_DO)
        chi = [f"{k.get('trang_thai')}: {k.get('tom_tat')}"]
        chi += [f"{x.get('ma')}: {x.get('noi_dung')}" for x in k.get("loi") or []][:6]
        return _kq("DC-MA-TRAN", "Ma trận mục tiêu–biến (ma_tran_muc_tieu_bien)", "muctieu", "khoa_hoc", st, ly, chi)

    # E4 — công thức biến phái sinh: hợp lệ và đã duyệt gắn dấu công thức
    def e4() -> KetQuaDo:
        import bien_phai_sinh as BPS  # noqa: PLC0415

        ly = "biến phái sinh tính tất định theo công thức đã được thống kê viên/PI duyệt đúng dấu"
        ma, ten = "DC-PHAI-SINH", "Công thức biến phái sinh (bien_phai_sinh kiem)"
        if not (ctx.out_dir / BPS.TEP_DAC_TA).is_file():
            return _kq(ma, ten, "bienso", "tai_lap", CHUA_DO, ly, [f"chưa có {BPS.TEP_DAC_TA}"])
        bien = BPS.doc_dac_ta(ctx.out_dir)
        kq = BPS.kiem_dac_ta(bien, BPS.doc_danh_muc_tu_dien(ctx.out_dir, ctx.study))
        dem: Dict[str, int] = {}
        for b in bien:
            dem[kq.trang_thai[b.ten]] = dem.get(kq.trang_thai[b.ten], 0) + 1
        hong = sorted({b.goc for b in bien if kq.trang_thai[b.ten] in ("HET_HIEU_LUC", "SAI_DANG")})
        chi = ["trạng thái: " + ", ".join(f"{k} {n}" for k, n in sorted(dem.items()))]
        if kq.loi:
            return _kq(ma, ten, "bienso", "tai_lap", DO, ly,
                       chi + [f"{k}: {v}" for k, v in list(kq.loi.items())[:6]])
        if hong:
            return _kq(ma, ten, "bienso", "tai_lap", DO, ly,
                       chi + ["công thức đổi sau khi duyệt hoặc dòng duyệt sai dạng: " + ", ".join(hong[:8])])
        if dem and set(dem) <= {"DA_DUYET", "NGOAI_TANG"}:
            return _kq(ma, ten, "bienso", "tai_lap", XANH, ly, chi)
        return _kq(ma, ten, "bienso", "tai_lap", CHUA_DO, ly, chi + ["còn công thức chưa có dòng duyệt"])

    for ham in (e1, e2, e3, e4):
        try:
            ra.append(ham())
        except Exception as e:  # noqa: BLE001
            ten = getattr(ham, "__name__", "?")
            ra.append(_kq("DC-" + ten.upper(), "Bộ đối chiếu " + ten, {"e1": "sailech", "e2": "bienso", "e3": "muctieu",
                                                                      "e4": "bienso"}[ten],
                          {"e1": "khach_quan", "e2": "hop_le_tin_cay", "e3": "khoa_hoc", "e4": "tai_lap"}[ten],
                          CHUA_DO, "bộ đối chiếu hỏng", [f"{type(e).__name__}: {str(e)[:160]}"]))
    return ra


# E5 — tư vấn số liệu ↔ toàn văn (không đọc EndNote: phép đo tất định trên tệp của đề tài)
def do_so_lieu_toan_van(ctx: NguCanh) -> List[KetQuaDo]:
    ma, ten = "DC-SO-LIEU-TOAN-VAN", "Con số có trích dẫn thấy trong toàn văn nguồn (kiem_so_lieu_toan_van)"
    ly = "con số dẫn phải có trong chính tài liệu được dẫn"
    if ctx.md is None:
        return []
    try:
        import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415
        import kiem_so_lieu_toan_van as KSL  # noqa: PLC0415

        van = KSL.khoang_van_ban(ctx.md, "ĐẶT VẤN ĐỀ", "ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP")
        if van is None:
            return [_kq(ma, ten, "tongquan", "trung_thuc", CHUA_DO, ly, ["không thấy khoảng Đặt vấn đề → Phương pháp"])]
        _, muc = KDN._tach_tltk(ctx.md)
        khoa = {so: KSL._khoa_muc(nd, so) for so, nd in muc.items()}
        da_doc: Dict[int, str] = {}
        qua_ocr: List[int] = []  # 07/12/2026: tài liệu đối chiếu trên lớp chữ OCR (bản quét) — nêu rõ, không giấu

        def lay(so: int) -> str:
            if so not in da_doc:
                tep, da_doc[so] = KSL.tep_va_van_toan_van(ctx.out_dir, khoa[so], None)
                if tep is not None and da_doc[so].strip() and KSL.tep_ocr(tep).is_file() \
                        and da_doc[so] == KSL.van_ocr(tep):
                    qua_ocr.append(so)
            return da_doc[so]

        ket = KSL.doi_chieu(van, muc, lay)
    except Exception as e:  # noqa: BLE001
        return [_kq(ma, ten, "tongquan", "trung_thuc", CHUA_DO, ly, [f"bộ đối chiếu hỏng: {type(e).__name__}"])]
    co_van = [so for so, v in da_doc.items() if v.strip()]
    khong_thay = [v for v in ket if v.khong_thay and not v.thieu_toan_van]
    chua = [v for v in ket if v.thieu_toan_van]
    chi = [f"{len(co_van)}/{len(da_doc)} tài liệu được dẫn có toàn văn trên máy; {len(khong_thay)} vế có con số chưa "
           f"thấy; {len(chua)} vế chưa đối chiếu được"]
    if qua_ocr:
        chi.append(f"đối chiếu trên lớp chữ OCR của bản quét (Vision, máy nhận dạng — có thể sai dấu): "
                   f"[{', '.join(map(str, sorted(qua_ocr)))}]")
    chi += [f"[{', '.join(map(str, v.tai_lieu))}] chưa thấy {v.khong_thay}: {v.trich[:120]}" for v in khong_thay[:5]]
    if chua:  # 03/12/2026: ô không đọc EndNote — đưa toàn văn vào thư mục đề tài là việc của máy, có công cụ chủ
        chi.append(f"hướng xử lý: `python3 tools/chep_toan_van_tltk.py --study {ctx.study}` chép toàn văn từ EndNote "
                   "vào toan_van_tltk/ (kiểm định danh, loại bản tóm tắt; chạy khô rồi --ap-dung), rồi đo lại; tệp có "
                   "sẵn mà là bản quét không lớp chữ ⇒ thêm `--ocr` (Vision, macOS) dựng lớp chữ máy ở tệp kèm")
    # Tư vấn có giới hạn đã biết (số viết bằng chữ, số ngắn trùng ngẫu nhiên) ⇒ «chưa thấy» là ⚪ phải đọc đối chiếu,
    # không phải 🔴; chỉ xanh khi mọi vế mang số đều đối chiếu được và thấy đủ.
    if da_doc and co_van and not khong_thay and not chua:
        return [_kq(ma, ten, "tongquan", "trung_thuc", XANH, ly, chi)]
    return [_kq(ma, ten, "tongquan", "trung_thuc", CHUA_DO, ly, chi)]


# ═════════════════════════════════ F. PHÂN XỬ HỘI ĐỒNG KHOA HỌC (biên bản còn hiệu lực) ═════════════════════════════
# Ô cần phán đoán của người (ý nghĩa khoa học, tính hợp lý của phương pháp) đọc biên bản Hội đồng Khoa học máy
# (`tools/hoi_dong_khoa_hoc.py`) — chỉ biên bản có SHA-256 trùng ĐÚNG bản đề cương hiện tại. Mục phiếu nhận xét:
ANH_XA_HDKH: Dict[str, Tuple[Tuple[str, str], ...]] = {
    "1": (("datvande", "khoa_hoc"), ("tongquan", "khoa_hoc")),
    # 01/12/2026 (đợt 2b): mục phiếu 2 chấm CẢ phương pháp — biến số, công cụ, quản trị dữ liệu, kiểm soát sai lệch là
    # phần của phương pháp; trước đó bốn ô «khoa học» này không có phép đo nào.
    "2": (("muctieu", "khoa_hoc"), ("thietke", "khoa_hoc"), ("sap", "khoa_hoc"), ("bienso", "khoa_hoc"),
          ("congcu", "khoa_hoc"), ("quantri_dulieu", "khoa_hoc"), ("sailech", "khoa_hoc")),
    "3": (("dukien_ketqua", "khoa_hoc"),),
    "4": (("tltk", "trung_thuc"),),
}
_TEN_MUC_PHIEU = {"1": "tính cấp thiết, ý nghĩa khoa học và thực tiễn", "2": "mục tiêu và phương pháp",
                  "3": "dự kiến kết quả", "4": "chất lượng văn bản, tài liệu trích dẫn"}


def bien_ban_hdkh_hieu_luc(out_dir: Path, md: str) -> Optional[Dict[str, Any]]:
    """Biên bản Hội đồng Khoa học máy (json) MỚI NHẤT có SHA trùng bản đề cương hiện tại; không có ⇒ None."""
    sha = hashlib.sha256(md.encode("utf-8")).hexdigest()
    ds = sorted((Path(out_dir) / "hoi_dong_khoa_hoc").glob("BIEN_BAN_HDKH_*.json"))
    for p in reversed(ds):
        bb = _doc_json(p)
        if bb.get("sha") == sha and isinstance(bb.get("tong_hop"), dict):
            bb["_tep"] = p.name
            return bb
    return None


def do_hoi_dong(ctx: NguCanh) -> List[KetQuaDo]:
    if ctx.md is None:
        return []
    bb = bien_ban_hdkh_hieu_luc(ctx.out_dir, ctx.md)
    ra: List[KetQuaDo] = []
    for muc, cac_o in ANH_XA_HDKH.items():
        ly = f"phân xử của Hội đồng Khoa học — mục phiếu {muc} ({_TEN_MUC_PHIEU[muc]})"
        for p, nt in cac_o:
            ma, ten = f"HDKH:{muc}", f"Hội đồng Khoa học — {_TEN_MUC_PHIEU[muc]}"
            if bb is None:
                ra.append(_kq(ma, ten, p, nt, CHUA_DO, ly,
                              ["chưa có biên bản Hội đồng Khoa học còn hiệu lực cho đúng bản đề cương này"]))
                continue
            th = bb["tong_hop"]
            nang = [f for f in th.get("van_de") or [] if str(f.get("muc_phieu")) == muc
                    and f.get("muc_do") in ("nghiem_trong", "can_sua")]
            nang_o = [f for f in nang if ctx.phan_cua_dong(int(f.get("dong") or 0)) in (p, None)]
            tv = (th.get("trung_vi") or {}).get(muc)
            if nang_o:
                ra.append(_kq(ma, ten, p, nt, DO, ly, [f"{bb['_tep']}: dòng {f.get('dong')} — {f.get('van_de')}"
                                                       for f in nang_o[:5]]))
            elif isinstance(tv, (int, float)) and tv >= 4:
                ra.append(_kq(ma, ten, p, nt, XANH, ly, [f"{bb['_tep']}: trung vị mục {muc} = {tv}"]))
            else:
                ra.append(_kq(ma, ten, p, nt, CHUA_DO, ly, [f"{bb['_tep']}: trung vị mục {muc} = {tv}; "
                                                             f"{len(nang)} vấn đề ở phần khác"]))
    return ra


# ═════════════════════════════════ G. PHÉP ĐO MỚI (TN-…) từ dữ kiện máy đọc ═════════════════════════════════
_RUT_LUI_RE = re.compile(r"rút (khỏi|lui|lại|tên|phiếu)|ngừng tham gia|dừng (tham gia|lại|bất cứ)|"
                         r"từ chối (tham gia|trả lời)|không (đồng ý )?tham gia (nữa|tiếp)|"
                         r"bất cứ (lúc|thời điểm) nào", re.IGNORECASE)
_KHONG_ANH_HUONG_RE = re.compile(r"không (bị )?ảnh hưởng|không (làm )?thay đổi (việc|quyền|chất lượng)|quyền lợi",
                                 re.IGNORECASE)
_DOC_LAP_RE = re.compile(r"độc lập|ngoài (khoa|nhóm)|không thuộc (khoa|nhóm)|không kiêm nhiệm|người thứ (hai|ba)",
                         re.IGNORECASE)
_TU_TUC_RE = re.compile(r"tự túc|không có (nhà |đơn vị )?tài trợ|không nhận tài trợ|kinh phí (của )?(bệnh viện|đơn vị|"
                        r"đề tài cấp|chủ nhiệm)|nguồn kinh phí", re.IGNORECASE)
_TAI_TRO_RE = re.compile(r"tài trợ|nhà tài trợ|sponsor", re.IGNORECASE)
_XUNG_DOT_RE = re.compile(r"xung đột lợi ích", re.IGNORECASE)
# 01/12/2026 (đợt 2c): «trích hồ sơ»/«người trích»/«trích thử» (không có chữ «xuất/lục») là cách đề tài BTM viết trích
# hồ sơ bệnh án thủ công — mẫu cũ bỏ sót nên TN-KQ-02 chấm nhầm «không áp dụng» cho chính đề tài trích tay.
_TRICH_TAY_RE = re.compile(r"phiếu trích xuất|BỆNH ÁN NGHIÊN CỨU|trích (?:(?:xuất|lục) )?(?:số liệu |dữ liệu )?(?:từ )?"
                           r"(?:hồ sơ|bệnh án)|hồi cứu (?:hồ sơ|bệnh án)|đọc hồ sơ bệnh án|người trích\b|trích thử",
                           re.IGNORECASE)
# 02/12/2026: bản cũ có nhánh «độc lập» trần ⇒ «biến độc lập»/«liên quan độc lập» ở phần biến số làm TN-KQ-02
# XANH GIẢ dù không có người trích lại. Nay «độc lập» chỉ tính khi nói về NGƯỜI (người/nghiên cứu viên … độc lập ·
# độc lập với …).
_TRICH_LAI_RE = re.compile(r"trích (lại|xuất lại|độc lập)|người (trích|nhập|đánh giá|đọc) thứ hai|người thứ hai|"
                           r"hai người (trích|đọc|đánh giá|sàng lọc)|(?:người|nghiên cứu viên)\b[^.\n]{0,40}\bđộc lập|"
                           r"độc lập với (?:chủ nhiệm|người)", re.IGNORECASE)
_DONG_THUAN_HS_RE = re.compile(r"kappa|κ|\bICC\b|tương quan nội lớp|tỷ lệ (đồng thuận|khớp|trùng khớp)|% (đồng "
                               r"thuận|khớp)", re.IGNORECASE)
_RR_TRUONG_BIEN_PHAP = ("giam_thieu", "capa", "chu_nhan")
_RR_TRUONG_DANH_GIA = ("xac_suat", "tac_dong")


def _mien_dong_thuan_trong(van: str) -> bool:
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return KCM.co_dieu_kien(KCM.MIEN_DONG_THUAN, van)


def _can_thiep(ctx: NguCanh) -> bool:
    """Thiết kế can thiệp? 08/12/2026 (khoá hệ G9, nối tiếp): bản cũ chỉ xét mã {rct, non_randomized} ⇒ thử nghiệm một
    nhánh/không ngẫu nhiên (mã chuỗi «cohort») thoát các đòi hỏi của thử nghiệm can thiệp (TN-QC-01/02 theo ICH E6(R3),
    TN-DD-08 quy tắc dừng). nguồn `bien_the_thiet_ke.la_can_thiep` (cùng G9-HUMAN-05, hồ sơ sau chấp thuận); mã
    {rct, non_randomized} vẫn là can thiệp khi đề tài không có meta.

    09/12/2026: không đi qua đối chiếu xuyên cổng — phép so TRDS 15 ở đó phải đổi CÙNG bộ sinh bản đăng ký G2 (PR riêng
    của G2), đổi một phía làm dây chuyền chặn cụt đề tài bán thực nghiệm/một nhánh (CI giả lập 09/12)."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    return BT.la_can_thiep(ctx.meta if isinstance(ctx.meta, dict) else None, ctx.thiet_ke)[0]


def tn_ton_01(ctx: NguCanh) -> KetQuaDo:
    """Căn cứ đồng thuận của đề cương khớp quyết định đã khai ở G2 (icf_waiver_requested)."""
    ma, ten, p, nt = "TN-TON-01", "Đồng thuận/miễn đồng thuận của đề cương khớp hồ sơ G2", "daoduc", "ton_trong"
    ly = "đề cương và hồ sơ G2 phải nói cùng một con đường đồng thuận (CIOMS 2016 HD 10; TT43/2024 Điều 7.1b)"
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    mien = ctx.gp.get("G2", {}).get("icf_waiver_requested")
    if not isinstance(mien, bool):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G2 chưa khai icf_waiver_requested (đúng/sai)"])
    van = ctx.van_phan("daoduc")
    if not van.strip():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["đề cương không có phần đạo đức để đối chiếu"])
    co_mien = _mien_dong_thuan_trong(van)
    if mien and not co_mien:
        return _kq(ma, ten, p, nt, DO, ly, ["G2 xin miễn đồng thuận nhưng phần đạo đức của đề cương không nêu miễn"])
    if not mien and co_mien:
        return _kq(ma, ten, p, nt, DO, ly, ["G2 không xin miễn nhưng phần đạo đức của đề cương nêu miễn đồng thuận"])
    if not mien and not re.search(r"phiếu (đồng ý|tình nguyện|chấp thuận)|bản thông tin", van, re.IGNORECASE):
        return _kq(ma, ten, p, nt, DO, ly, ["G2 lấy đồng thuận nhưng phần đạo đức không có bản thông tin/phiếu đồng ý"])
    return _kq(ma, ten, p, nt, XANH, ly, ["miễn đồng thuận" if mien else "có bản thông tin và phiếu đồng ý"])


def tn_ton_02(ctx: NguCanh) -> KetQuaDo:
    """Người tham gia được biết quyền từ chối/rút lui mà không ảnh hưởng chăm sóc (Helsinki §26)."""
    ma, ten, p, nt = "TN-TON-02", "Quyền từ chối/rút lui không ảnh hưởng chăm sóc", "daoduc", "ton_trong"
    ly = "người tham gia phải được biết quyền từ chối hoặc rút lui bất cứ lúc nào không bị ảnh hưởng (Helsinki §26)"
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    mien = ctx.gp.get("G2", {}).get("icf_waiver_requested")
    if mien is True:
        return _kq(ma, ten, p, nt, KAD, ly, ["miễn đồng thuận — không tiếp xúc người tham gia"])
    if mien is not False:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G2 chưa khai icf_waiver_requested"])
    van = ctx.van_phan("daoduc")
    thieu = [t for t, rx in (("quyền từ chối/rút lui", _RUT_LUI_RE), ("không ảnh hưởng quyền lợi/chăm sóc",
                                                                       _KHONG_ANH_HUONG_RE)) if not rx.search(van)]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, ["phần đạo đức/phiếu đồng ý thiếu: " + "; ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, ["có quyền từ chối/rút lui và cam kết không ảnh hưởng"])


def tn_ton_03(ctx: NguCanh) -> KetQuaDo:
    """Quản trị dữ liệu máy đọc (study_meta.data_governance) đủ bốn lớp bảo vệ dữ liệu cá nhân."""
    ma, ten, p, nt = "TN-TON-03", "Bảo vệ dữ liệu cá nhân khai trong quản trị dữ liệu", "quantri_dulieu", "ton_trong"
    ly = ("dữ liệu người tham gia được khử định danh, giới hạn truy cập, lưu an toàn, có quy trình sự cố "
          "(Helsinki §24; Luật 91/2025/QH15)")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    dg = ctx.meta.get("data_governance")
    if not isinstance(dg, dict) or not dg:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["study_meta chưa có data_governance máy đọc"])
    gop = " ".join(f"{k}: {v}" for k, v in dg.items() if not _trong(v))
    lop = (("khử định danh/giả danh/mã hoá", r"khử định danh|ẩn danh|nặc danh|khuyết danh|giả danh|mã (hoá|hóa)|mã "
                                              r"(số )?nghiên cứu|deidentif"),
           ("giới hạn truy cập", r"truy cập|phân quyền|mật khẩu|access"),
           ("nơi lưu trữ/sao lưu", r"lưu (trữ|tại)|máy chủ|ổ đĩa|sao lưu|backup|storage"),
           ("xử lý sự cố lộ dữ liệu", r"sự cố|vi phạm|breach|lộ (thông tin|dữ liệu)"))
    thieu = [t for t, rx in lop if not re.search(rx, gop, re.IGNORECASE)]
    oc = [k for k, v in dg.items() if isinstance(v, str) and _PLACEHOLDER.search(v)]
    if thieu or oc:
        chi = (["thiếu lớp: " + "; ".join(thieu)] if thieu else []) + ([f"ô [CẦN…]: {', '.join(oc)}"] if oc else [])
        return _kq(ma, ten, p, nt, DO, ly, chi)
    return _kq(ma, ten, p, nt, XANH, ly, [f"đủ 4 lớp ({len(dg)} trường)"])


def tn_dd_01(ctx: NguCanh) -> KetQuaDo:
    """Cân nhắc nguy cơ–gánh nặng–lợi ích đã khai (Helsinki §16–18)."""
    ma, ten, p, nt = "TN-DD-01", "Đánh giá nguy cơ–gánh nặng–lợi ích", "daoduc", "dao_duc"
    ly = "nguy cơ và gánh nặng phải được đánh giá, giảm thiểu và cân với lợi ích (Helsinki §16–18)"
    g1 = ctx.gp.get("G1", {})
    if "benefit_risk_rationale" not in g1:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G1 chưa có trường benefit_risk_rationale"])
    if _trong(g1.get("benefit_risk_rationale")):
        return _kq(ma, ten, p, nt, DO, ly, ["G1.benefit_risk_rationale trống hoặc còn ô [CẦN…]"])
    return _kq(ma, ten, p, nt, XANH, ly, [str(g1["benefit_risk_rationale"])[:160]])


def tn_tt_01(ctx: NguCanh) -> List[KetQuaDo]:
    """Xung đột lợi ích: khai ở G2, quản lý khi có xung đột cơ cấu, nêu trong đề cương; quản lý bằng vai trò độc lập."""
    p = "daoduc"
    ly_tt = "đề cương phải nêu xung đột lợi ích (Helsinki §22) và hồ sơ G2 khai cùng nội dung"
    ly_kq = "xung đột cơ cấu phải được quản lý bằng vai trò độc lập với người có xung đột"
    coi = ctx.gp.get("G2", {}).get("coi")
    if coi is None:
        return [_kq("TN-TT-01", "Khai xung đột lợi ích", p, "trung_thuc", CHUA_DO, ly_tt, ["G2 chưa có khoá coi"]),
                _kq("TN-KQ-04", "Quản lý xung đột lợi ích bằng vai trò độc lập", p, "khach_quan", CHUA_DO, ly_kq,
                    ["G2 chưa có khoá coi"])]
    tom = coi.get("summary") if isinstance(coi, dict) else coi
    van = ctx.van_phan("daoduc")
    ra: List[KetQuaDo] = []
    loi_tt = []
    if _trong(tom):
        loi_tt.append("G2.coi chưa có tóm tắt (summary)")
    if not _XUNG_DOT_RE.search(van):
        loi_tt.append("phần đạo đức của đề cương không nêu xung đột lợi ích")
    ra.append(_kq("TN-TT-01", "Khai xung đột lợi ích", p, "trung_thuc", DO if loi_tt else XANH, ly_tt,
                  loi_tt or [str(tom)[:160]]))
    co_cau = coi.get("structural") if isinstance(coi, dict) else None
    if _trong(co_cau):
        ra.append(_kq("TN-KQ-04", "Quản lý xung đột lợi ích bằng vai trò độc lập", p, "khach_quan", KAD, ly_kq,
                      ["G2 không khai xung đột cơ cấu"]))
    else:
        ql = coi.get("management") if isinstance(coi, dict) else None
        loi = []
        if _trong(ql):
            loi.append("có xung đột cơ cấu nhưng G2.coi.management trống")
        elif not _DOC_LAP_RE.search(str(ql)):
            loi.append("biện pháp quản lý không giao việc cho người độc lập/ngoài đơn vị")
        if not _DOC_LAP_RE.search(van):
            loi.append("phần đạo đức của đề cương không nêu vai trò độc lập")
        ra.append(_kq("TN-KQ-04", "Quản lý xung đột lợi ích bằng vai trò độc lập", p, "khach_quan",
                      DO if loi else XANH, ly_kq, loi or [str(ql)[:160]]))
    return ra


def tn_tt_02(ctx: NguCanh) -> KetQuaDo:
    """Nguồn kinh phí khai ở G2 và nêu trong đề cương, hai bên cùng chiều."""
    ma, ten, p, nt = "TN-TT-02", "Nguồn kinh phí khai rõ và khớp G2", "tiendo", "trung_thuc"
    ly = "đề cương phải nêu nguồn kinh phí (Helsinki §22) và khớp khai báo tài trợ ở G2"
    ext = ctx.gp.get("G2", {}).get("external_funding")
    if not isinstance(ext, bool):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G2 chưa khai external_funding (đúng/sai)"])
    van = ctx.van_phan("tiendo", "tomtat", "daoduc")
    if ext and not _TAI_TRO_RE.search(van):
        return _kq(ma, ten, p, nt, DO, ly, ["G2 khai có tài trợ ngoài nhưng đề cương không nêu nhà tài trợ"])
    if not ext and not _TU_TUC_RE.search(van):
        return _kq(ma, ten, p, nt, DO, ly, ["G2 khai không tài trợ ngoài nhưng đề cương không nêu nguồn kinh phí"])
    return _kq(ma, ten, p, nt, XANH, ly, ["có tài trợ ngoài" if ext else "kinh phí không từ tài trợ ngoài"])


def _ngay_iso(v: Any) -> Optional[str]:
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(v or ""))
    return m.group(1) if m else None


def tn_kq_01(ctx: NguCanh) -> KetQuaDo:
    """SAP khoá TRƯỚC dữ liệu (ICH E9; TOP 2025 — đăng ký trước kế hoạch phân tích)."""
    ma, ten, p, nt = "TN-KQ-01", "Kế hoạch phân tích khoá trước dữ liệu", "sap", "khach_quan"
    ly = "kế hoạch phân tích được định trước và khoá trước khi có dữ liệu"
    cp4 = _doc_json(ctx.out_dir / "G4_checkpoint.json")
    ngay_sap = _ngay_iso(ctx.meta.get("sap_lock_date")) or _ngay_iso(cp4.get("g4_lock_date"))
    ngay_dl = _ngay_iso(ctx.meta.get("data_lock_date"))
    g5 = _doc_json(ctx.out_dir / "G5_QUALITY_REPORT.json")
    co_dl = bool(ngay_dl) or g5.get("real_data_present") is True
    s4 = ctx.cong("G4") if (ctx.out_dir / "G4_checkpoint.json").is_file() else None
    khoa = isinstance(s4, dict) and str(s4.get("status") or "").upper() == "PASS_G4_SAP_LOCKED"
    if co_dl:
        if not ngay_sap:
            return _kq(ma, ten, p, nt, DO, ly, ["đã có dữ liệu thật nhưng không có ngày khoá SAP"])
        if ngay_dl and ngay_sap > ngay_dl:
            return _kq(ma, ten, p, nt, DO, ly, [f"SAP khoá {ngay_sap} SAU ngày khoá dữ liệu {ngay_dl}"])
        return _kq(ma, ten, p, nt, XANH, ly, [f"SAP khoá {ngay_sap}" + (f" ≤ dữ liệu {ngay_dl}" if ngay_dl else "")])
    if khoa:
        return _kq(ma, ten, p, nt, XANH, ly, [f"SAP đã khoá (chấm sống G4){' ngày ' + ngay_sap if ngay_sap else ''}; "
                                               "chưa có dữ liệu thật"])
    st = s4.get("status") if isinstance(s4, dict) else "chưa chạy"
    return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa có dữ liệu; G4 chấm sống: {st} — chưa tới mốc so"])


_PHAN_TRICH_LAI = ("congcu", "quantri_dulieu", "sailech", "bienso", "doituong")


def thieu_trich_lai_ho_so(md: str) -> Optional[List[str]]:
    """TN-KQ-02 cho đề tài trích hồ sơ bệnh án thủ công — MỘT luật đo dùng chung cho chốt và bộ sinh đề cương.

    None = đề cương không có trích xuất thủ công (không áp dụng). Danh sách rỗng = đã có trích lại độc lập kèm hệ số
    đồng thuận ở các phần công cụ/quản trị dữ liệu/sai số/biến số/đối tượng; còn lại = những mục còn thiếu (Gilbert
    1996, PMID 8599488: đo độ tin cậy giữa người trích)."""
    md = _nfc(md)
    if not _TRICH_TAY_RE.search(md):
        return None
    van = "\n".join(d for d, k in zip(md.split("\n"), phan_theo_dong(md)) if k in _PHAN_TRICH_LAI)
    return [t for t, rx in (("trích lại/đánh giá độc lập", _TRICH_LAI_RE), ("hệ số đồng thuận", _DONG_THUAN_HS_RE))
            if not rx.search(van)]


def tn_kq_02(ctx: NguCanh) -> KetQuaDo:
    """Trích xuất thủ công (hồ sơ bệnh án, tổng quan hệ thống) có trích lại độc lập kèm hệ số đồng thuận."""
    ma, ten, p, nt = "TN-KQ-02", "Trích xuất thủ công có trích lại độc lập kèm hệ số đồng thuận", "congcu", "khach_quan"
    ly = ("dữ liệu trích tay phải được người thứ hai trích lại độc lập và báo hệ số đồng thuận (Gilbert 1996, PMID "
          "8599488); tổng quan hệ thống: hai người độc lập (PRISMA-P 11b/11c)")
    if ctx.md is None:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa có đề cương nộp"])
    if ctx.thiet_ke == "systematic_review":
        # PRISMA-P 2015 mục 11b/11c: chọn nghiên cứu và trích xuất do HAI người ĐỘC LẬP — hệ số đồng thuận không
        # bắt buộc
        if _TRICH_LAI_RE.search(ctx.van_phan(*_PHAN_TRICH_LAI)):
            return _kq(ma, ten, p, nt, XANH, ly, ["chọn/trích xuất do hai người độc lập (PRISMA-P 11b/11c)"])
        return _kq(ma, ten, p, nt, DO, ly, ["tổng quan hệ thống không nêu hai người độc lập chọn/trích xuất"])
    thieu = thieu_trich_lai_ho_so(ctx.md)
    if thieu is None:
        return _kq(ma, ten, p, nt, KAD, ly, ["đề cương không có trích xuất thủ công từ hồ sơ/nghiên cứu"])
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, ["thiếu: " + "; ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, ["có trích lại độc lập và hệ số đồng thuận"])


def tn_kq_03(ctx: NguCanh) -> KetQuaDo:
    """Kế hoạch giám sát giao kiểm tra cho người độc lập với người thu thập."""
    ma, ten, p, nt = "TN-KQ-03", "Giám sát/kiểm tra do người độc lập với người thu thập", "tiendo", "khach_quan"
    ly = "người kiểm tra chất lượng độc lập với người thu thập để đánh giá khách quan"
    g1 = ctx.gp.get("G1", {})
    gop = " ".join(str(g1.get(k) or "") for k in ("monitoring_plan", "team_roles"))
    # Không bao giờ ĐỎ: chuẩn không đòi chung mọi thiết kế giao kiểm tra cho người độc lập — vắng thì «chưa chứng minh».
    if _trong(g1.get("monitoring_plan")):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G1 chưa khai monitoring_plan"])
    if not _DOC_LAP_RE.search(gop):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["kế hoạch giám sát/phân công chưa nêu người kiểm tra độc lập"])
    return _kq(ma, ten, p, nt, XANH, ly, ["có vai trò kiểm tra độc lập"])


def _truong_g1_cl(ctx: NguCanh, khoa: str, ma: str, ten: str, p: str, ly: str) -> KetQuaDo:
    v = ctx.gp.get("G1", {}).get(khoa)
    if _trong(v):
        if _can_thiep(ctx):
            return _kq(ma, ten, p, "kiem_soat_cl", DO, ly, [f"thiết kế can thiệp mà G1.{khoa} trống"])
        return _kq(ma, ten, p, "kiem_soat_cl", CHUA_DO, ly, [f"G1.{khoa} chưa khai (ICH E6(R3) bắt buộc với thử "
                                                              "nghiệm can thiệp; thiết kế quan sát chưa đo)"])
    return _kq(ma, ten, p, "kiem_soat_cl", XANH, ly, [str(v)[:160]])


def tn_qc_01(ctx: NguCanh) -> KetQuaDo:
    return _truong_g1_cl(ctx, "critical_to_quality", "TN-QC-01", "Yếu tố trọng yếu chất lượng đã xác định", "thietke",
                         "chất lượng theo thiết kế bắt đầu từ yếu tố trọng yếu chất lượng (ICH E6(R3))")


def tn_qc_02(ctx: NguCanh) -> KetQuaDo:
    return _truong_g1_cl(ctx, "monitoring_plan", "TN-QC-02", "Kế hoạch giám sát", "tiendo",
                         "giám sát dựa trên rủi ro theo kế hoạch định trước (ICH E6(R3))")


def tn_qc_03(ctx: NguCanh) -> List[KetQuaDo]:
    """Sổ rủi ro A13b: mỗi rủi ro có biện pháp, CAPA, người chịu trách nhiệm; và được đánh giá xác suất × tác động."""
    p, nt = "tiendo", "kiem_soat_cl"
    ly_a = "mỗi rủi ro có biện pháp phòng ngừa, hành động khắc phục (CAPA) và người chịu trách nhiệm (ICH E6(R3))"
    ly_b = "đánh giá rủi ro gồm khả năng xảy ra và tác động (ICH E6(R3) — đánh giá rủi ro)"
    rr = ctx.gp.get("G1", {}).get("risk_register")
    if not isinstance(rr, list) or not rr:
        # sổ CHƯA dựng ⇒ chưa đo được; sổ đã dựng mà còn ô trống/[CẦN…] mới là sản phẩm chưa hoàn thành (đỏ)
        why = ["G1.risk_register chưa khai (sổ rủi ro máy đọc chưa dựng)"]
        return [_kq("TN-QC-03", "Sổ rủi ro có biện pháp, CAPA, người chịu trách nhiệm", p, nt, CHUA_DO, ly_a, why),
                _kq("TN-QC-04", "Sổ rủi ro đánh giá xác suất × tác động", p, nt, CHUA_DO, ly_b, why)]
    thieu_a, thieu_b = [], []
    for r in rr:
        if not isinstance(r, dict):
            continue
        a = [k for k in _RR_TRUONG_BIEN_PHAP if _trong(r.get(k))]
        b = [k for k in _RR_TRUONG_DANH_GIA if _trong(r.get(k))]
        if a:
            thieu_a.append(f"{r.get('id', '?')}: {', '.join(a)}")
        if b:
            thieu_b.append(f"{r.get('id', '?')}: {', '.join(b)}")
    return [_kq("TN-QC-03", "Sổ rủi ro có biện pháp, CAPA, người chịu trách nhiệm", p, nt, DO if thieu_a else XANH,
                ly_a, thieu_a[:9] or [f"{len(rr)} rủi ro đủ biện pháp, CAPA, người chịu trách nhiệm"]),
            _kq("TN-QC-04", "Sổ rủi ro đánh giá xác suất × tác động", p, nt, DO if thieu_b else XANH, ly_b,
                (["ô trống/[CẦN…]: " + "; ".join(thieu_b[:9])] if thieu_b else [f"{len(rr)} rủi ro đã đánh giá"]))]


def tn_qc_05(ctx: NguCanh) -> KetQuaDo:
    """Luật kiểm dữ liệu (`_luat-dq.csv`) đọc được và chỉ trỏ tới biến có trong bộ biến."""
    ma, ten, p, nt = "TN-QC-05", "Luật kiểm dữ liệu trỏ đúng biến", "quantri_dulieu", "kiem_soat_cl"
    ly = "kiểm dữ liệu liên tục bằng luật range/logic định trước trên đúng biến của đề tài"
    tep = ctx.out_dir / "_luat-dq.csv"
    if not tep.is_file():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa có _luat-dq.csv (bộ luật kiểm dữ liệu dựng ở khâu dữ liệu)"])
    try:
        with open(tep, encoding="utf-8-sig", newline="") as f:
            dong = list(csv.DictReader(f))
    except (OSError, ValueError, csv.Error) as e:
        return _kq(ma, ten, p, nt, DO, ly, [f"_luat-dq.csv không đọc được: {e}"])
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    bo_bien, _ = MT.doc_bo_bien(ctx.out_dir)
    phai_sinh = MT.doc_phai_sinh(ctx.out_dir)
    if not dong:
        return _kq(ma, ten, p, nt, DO, ly, ["_luat-dq.csv không có luật nào"])
    if not bo_bien:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{len(dong)} luật; chưa đọc được bộ biến để đối chiếu"])
    ten_bien = {k.casefold() for k in bo_bien} | {k.casefold() for k in phai_sinh}
    la = []
    for r in dong:
        for b in re.findall(r"\[([A-Za-z][A-Za-z0-9_]*)(?:\(\d+\))?\]", r.get("bieu_thuc_redcap") or ""):
            if b.casefold() not in ten_bien:
                la.append(f"{r.get('ma_luat')}: [{b}]")
    if la:
        return _kq(ma, ten, p, nt, DO, ly, ["luật trỏ biến không có trong bộ biến: " + "; ".join(la[:8])])
    import nhap_lieu_excel as NLE  # noqa: PLC0415 — import lười

    # 02/12/2026: luật có tham số (vd {{T0}}) chưa có giá trị thật thì chưa chạy được trên dữ liệu ⇒ chưa đo, không xanh
    chua = [f"{r['ma_luat']}: {r['khong_ho']}" for r in NLE.doc_luat_dq(tep) if r.get("khong_ho")]
    if chua:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{len(dong)} luật trỏ đúng biến; luật chưa chạy được: "
                                                 + "; ".join(chua[:4])])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(dong)} luật, mọi biến được trỏ có trong bộ biến"])


def tn_tl_01(ctx: NguCanh) -> KetQuaDo:
    """Lượt tìm y văn của G0 ghi đủ để lặp lại: cơ sở dữ liệu, ngày tra, truy vấn nguyên văn (PRISMA-S)."""
    ma, ten, p, nt = "TN-TL-01", "Lượt tìm y văn ghi đủ để lặp lại", "tongquan", "tai_lap"
    ly = "tổng quan tái lập được khi ghi cơ sở dữ liệu, ngày tra và truy vấn nguyên văn (PRISMA-S, PMID 34285662)"
    raw = ctx.out_dir / "G0_pubmed_raw.json"
    if not raw.is_file():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa có G0_pubmed_raw.json"])
    sp = _doc_json(raw).get("search_provenance")
    sp = sp if isinstance(sp, dict) else {}
    thieu = [t for t, k in (("cơ sở dữ liệu", "co_so_du_lieu"), ("ngày tra", "ngay_tra"), ("truy vấn", "truy_van_goc"))
             if _trong(sp.get(k))]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, ["search_provenance thiếu: " + ", ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{sp.get('co_so_du_lieu')} · {str(sp.get('ngay_tra'))[:10]}"])


# Hai nhóm dễ tổn thương có biện pháp bảo vệ KHÁC nhau: (a) thiếu năng lực đồng ý (trẻ em, suy giảm nhận thức) cần
# người đại diện hợp pháp và sự ưng thuận (Helsinki §29–30); (b) phụ nữ mang thai, người bị giam giữ cần nêu nguy cơ với
# chính nhóm đó (nghiên cứu nguy cơ tối thiểu/không can thiệp) — đòi «người đại diện» cho thai phụ là đỏ giả.
_THIEU_NANG_LUC_RE = re.compile(r"trẻ em|dưới 18 tuổi|<\s*18 tuổi|vị thành niên|suy giảm (nhận thức|trí nhớ)|"
                                r"sa sút trí tuệ|không đủ năng lực", re.IGNORECASE)
_NHOM_KHAC_RE = re.compile(r"phụ nữ (có thai|mang thai)|thai phụ|tù nhân|người bị giam giữ", re.IGNORECASE)
_TU_18_RE = re.compile(r"(≥|từ|trên|đủ)\s*18\s*tuổi|18 tuổi trở lên", re.IGNORECASE)
_BAO_VE_NANG_LUC_RE = re.compile(r"người giám hộ|đại diện hợp pháp|người đại diện|ưng thuận", re.IGNORECASE)
_BAO_VE_NHOM_KHAC_RE = re.compile(r"nguy cơ tối thiểu|không (có )?nguy cơ (cho|với|đến) (thai|thai nhi)|"
                                  r"không can thiệp|bảo vệ (đặc biệt|bổ sung)", re.IGNORECASE)


def tn_dd_02(ctx: NguCanh) -> KetQuaDo:
    """Nhóm dễ tổn thương: không đưa vào, hoặc đưa vào thì có biện pháp bảo vệ đúng loại (Helsinki §19–20, §29–30)."""
    ma, ten, p, nt = "TN-DD-02", "Nhóm dễ tổn thương được loại hoặc được bảo vệ", "doituong", "dao_duc"
    ly = "nhóm dễ tổn thương chỉ được đưa vào khi có biện pháp bảo vệ đúng loại (Helsinki §19–20, §29–30)"
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    tieu_de = ctx.tieu_de_dong
    chon, loai = [], []
    for so, (d, k) in enumerate(zip((ctx.md or "").split("\n"), ctx.phan_dong), 1):
        if k != "doituong" or not isinstance(tieu_de, list):
            continue
        td = tieu_de[so - 1] or ""
        if re.search(r"loại", td, re.IGNORECASE):
            loai.append(d)
        elif re.search(r"chọn", td, re.IGNORECASE):
            chon.append(d)
    dao_duc = ctx.van_phan("daoduc")
    chi: List[str] = []
    for rx, bao_ve, nhom in ((_THIEU_NANG_LUC_RE, _BAO_VE_NANG_LUC_RE, "thiếu năng lực đồng ý"),
                             (_NHOM_KHAC_RE, _BAO_VE_NHOM_KHAC_RE, "thai phụ/người bị giam giữ")):
        co = [d for d in chon if rx.search(d) and not re.search(r"\b(không|loại)\b", d, re.IGNORECASE)]
        if not co:
            continue
        if not bao_ve.search(dao_duc):
            return _kq(ma, ten, p, nt, DO, ly, [f"tiêu chuẩn chọn có nhóm {nhom} nhưng phần đạo đức không nêu biện "
                                                 f"pháp bảo vệ tương ứng: {co[0].strip()[:120]}"])
        chi.append(f"có nhóm {nhom}, phần đạo đức nêu biện pháp bảo vệ tương ứng")
    if chi:
        return _kq(ma, ten, p, nt, XANH, ly, chi)
    if any(_TU_18_RE.search(d) for d in chon) or any(_THIEU_NANG_LUC_RE.search(d) or _NHOM_KHAC_RE.search(d)
                                                     for d in loai):
        return _kq(ma, ten, p, nt, XANH, ly, ["không đưa nhóm dễ tổn thương vào (tuổi ≥ 18 hoặc loại trừ rõ)"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["không xác định được tiêu chuẩn chọn/loại về nhóm dễ tổn thương"])


_DINH_DANH_TRUC_TIEP_RE = re.compile(r"(?:Họ (?:và )?tên|Số điện thoại|Điện thoại|Địa chỉ(?: nhà| liên hệ)?|Số CCCD|"
                                     r"CCCD|CMND|Căn cước|Số thẻ BHYT|Email)\s*(?:người bệnh|bệnh nhân|người tham gia)?"
                                     r"\s*(?::|…|\.{3,}|\|)", re.IGNORECASE)
_TACH_DINH_DANH_RE = re.compile(r"bảng (nối|ghép) mã|lưu riêng|tách riêng|tách biệt|giả danh", re.IGNORECASE)


def tn_ton_05(ctx: NguCanh) -> KetQuaDo:
    """Công cụ thu thập không có ô định danh trực tiếp, hoặc định danh được tách riêng khỏi dữ liệu nghiên cứu."""
    ma, ten, p, nt = "TN-TON-05", "Phiếu thu thập không gắn định danh trực tiếp", "congcu", "ton_trong"
    ly = ("chỉ thu dữ liệu cần thiết; định danh trực tiếp (nếu cần) tách khỏi dữ liệu nghiên cứu (Helsinki §24; "
          "Luật 91/2025/QH15)")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    van = ctx.van_phan("congcu")
    if not van.strip():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["đề cương không có phần công cụ/phiếu để đối chiếu"])
    o = [d.strip()[:100] for d in van.split("\n") if _DINH_DANH_TRUC_TIEP_RE.search(d)
         and not re.search(r"không (ghi|thu|có ô|chứa|hỏi)", d, re.IGNORECASE)]
    if not o:
        return _kq(ma, ten, p, nt, XANH, ly, ["công cụ không có ô định danh trực tiếp"])
    if _TACH_DINH_DANH_RE.search(ctx.van_phan("quantri_dulieu", "daoduc")):
        return _kq(ma, ten, p, nt, XANH, ly, [f"{len(o)} ô định danh, có tách/giả danh hoá ở quản trị dữ liệu"])
    return _kq(ma, ten, p, nt, DO, ly, [f"ô định danh trực tiếp mà không nêu tách riêng: {o[0]}"])


def _co_mau(ctx: NguCanh, ma: str, ten: str, p: str, ly: str, rx: "re.Pattern[str]", phan: Tuple[str, ...],
            them: str = "") -> KetQuaDo:
    """Phép đo CÓ MẶT (xanh hoặc ⚪): vắng không phải lỗi theo mọi chuẩn, nhưng chưa chứng minh được."""
    van = ctx.van_phan(*phan) + ("\n" + them if them else "")
    m = rx.search(van)
    if m:
        return _kq(ma, ten, p, "kiem_soat_cl", XANH, ly, [f"có: «{m.group(0)}»"])
    return _kq(ma, ten, p, "kiem_soat_cl", CHUA_DO, ly, ["đề cương chưa nêu — chưa chứng minh được"])


def tn_qc_06(ctx: NguCanh) -> KetQuaDo:
    return _co_mau(ctx, "TN-QC-06", "Thử nghiệm trước công cụ/quy trình (pilot, chạy thử)", "congcu",
                   "công cụ và quy trình được thử trước khi thu thập chính thức để phát hiện lỗi sớm",
                   re.compile(r"thử nghiệm (trước|bộ câu hỏi|phiếu|công cụ)|chạy thử|pilot|tiền kiểm|"
                              r"thử (phiếu|công cụ)|dry-run|thử trích", re.IGNORECASE),
                   ("congcu", "thietke", "quantri_dulieu"), str(ctx.meta.get("pilot") or ""))


def tn_qc_07(ctx: NguCanh) -> KetQuaDo:
    return _co_mau(ctx, "TN-QC-07", "Nhật ký tuyển/chọn mẫu và tỷ lệ đáp ứng được theo dõi", "doituong",
                   "theo dõi tuân thủ chọn mẫu và tỷ lệ đáp ứng trong khi thu thập để sửa kịp",
                   re.compile(r"nhật ký (từ chối|chọn mẫu|sàng lọc|tuyển)|sổ (theo dõi|nhật ký) (tuyển|chọn|sàng lọc)|"
                              r"sơ đồ (chọn mẫu|luồng|tuyển|chọn hồ sơ|PRISMA)|tỷ lệ (đáp ứng|tham gia|từ chối)",
                              re.IGNORECASE),
                   ("doituong", "congcu", "dukien_ketqua", "sailech"))


def tn_qc_08(ctx: NguCanh) -> KetQuaDo:
    return _co_mau(ctx, "TN-QC-08", "Kiểm tra chéo kết quả phân tích", "sap",
                   "kết quả phân tích được kiểm tra chéo (phân tích lại độc lập/hai phần mềm) trước khi báo cáo",
                   re.compile(r"kiểm tra chéo|phân tích lại độc lập|hai phần mềm|đối chiếu kết quả giữa|"
                              r"chạy lại độc lập", re.IGNORECASE),
                   ("sap",))


# 02/12/2026 (bác sĩ: «Tiếp tục nâng cấp và hoàn thiện các vấn đề còn lại») — khi sửa ô TN-QC-08, agent đọc đặc tả G6
# của C1a và thấy đề cương + SAP §10 khai phần mềm «R ≥ 4.3» trong khi mô hình chính và thống kê mô tả chạy bằng Python
# statsmodels (`run_stats_analysis.py`, OrderedModel), R chỉ chạy các loại `LOAI_R` và phân tích nhân tố. Không phép đo
# nào so câu phần mềm của đề cương với động cơ THẬT của đặc tả ⇒ lệch không ai thấy. Phép đo này đóng khe đó.
_DONG_PHAN_MEM_RE = re.compile(r"^\s*(?:[-*+]\s*)?(?:\*\*)?Phần mềm(?:\s+(?:dự kiến|phân tích|thống kê))?\s*[:.]",
                               re.IGNORECASE)
_PYTHON_RE = re.compile(r"(?<![\w])Python(?![\w])")
_R_RE = re.compile(r"(?<![\w])R(?![\w])")  # `\w` của Python đã gồm «²» ⇒ «R²» không khớp
_CHO_TRONG_RE = re.compile(r"\[CẦN|………|\.\.\.\.\.")


def _dong_co_dac_ta(dac_ta: Dict[str, Any]) -> Dict[str, List[str]]:
    """{«Python»|«R»: [mã phân tích]} — động cơ mà `chay_sap_g6.py` sẽ dùng cho từng phân tích của đặc tả G6."""
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415 — chỉ cần hằng LOAI_R (một nguồn sự thật)

    ra: Dict[str, List[str]] = {"Python": [], "R": []}
    for pt in dac_ta.get("phan_tich") or []:
        if not isinstance(pt, dict) or pt.get("chua_tu_dong"):
            continue
        ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
        pid = str(pt.get("id") or "?")
        if ts.get("bang_chung"):
            continue  # tổng hợp bằng chứng định tính — không có động cơ thống kê
        if ts.get("phan_tich_nhan_to") or ts.get("pls_sem") or ts.get("loai_bo_sung") in PSB.LOAI_R:
            ra["R"].append(pid)
        else:  # run_stats_analysis.py · loại bổ sung Python · phan_tich_thiet_ke_dac_thu.py
            ra["Python"].append(pid)
    return ra


def tn_tt_08(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Câu «Phần mềm» của phần phân tích trong đề cương nêu ĐỦ các phần mềm mà đặc tả G6 sẽ thực chạy (Python cho
    `run_stats_analysis`/loại Python, R cho loại `LOAI_R`/phân tích nhân tố/PLS-SEM). Không có đặc tả G6 hoặc câu phần
    mềm còn để trống ⇒ không tạo kết quả (chưa có đối tượng để so)."""
    ma, ten, p, nt = "TN-TT-08", "Phần mềm khai trong đề cương đúng phần mềm thực chạy", "sap", "trung_thuc"
    ly = ("đề cương phải khai đúng công cụ sẽ tạo ra con số được báo cáo (Singapore: trung thực, minh bạch; SAP — mục "
          "phần mềm thống kê); khai một phần mềm mà chạy phần mềm khác là mô tả sai phương pháp")
    try:
        dac_ta = json.loads((ctx.out_dir / "G6_DAC_TA_SAP.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(dac_ta, dict):
        return None
    dong = [d for d in ctx.van_phan(p).split("\n") if _DONG_PHAN_MEM_RE.match(d)]
    khai = " ".join(dong)
    if not khai.strip() or _CHO_TRONG_RE.search(khai) or not (_PYTHON_RE.search(khai) or _R_RE.search(khai)):
        return None
    can = {k: v for k, v in _dong_co_dac_ta(dac_ta).items() if v}
    co = {"Python": bool(_PYTHON_RE.search(khai)), "R": bool(_R_RE.search(khai))}
    thieu = [k for k in can if not co[k]]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly,
                   # ý chính đứng đầu: thông điệp K20 bị cắt cụt (đo trên CI 02/12/2026) — câu khai để cuối
                   [f"câu phần mềm không nêu {k} — đặc tả G6 chạy {len(can[k])} phân tích bằng {k} "
                    f"(vd {', '.join(can[k][:3])}); câu khai: «{khai.strip()[:160]}»" for k in thieu])
    return _kq(ma, ten, p, nt, XANH, ly,
               ["câu phần mềm nêu đủ động cơ thực chạy: "
                + " · ".join(f"{k} {len(v)} phân tích" for k, v in can.items())])


# ═════════════════════════════ H. CỘT ĐẠO ĐỨC VÀ TÔN TRỌNG THEO TỪNG PHẦN (29/11/2026) ═════════════════════════════
# Đo sống 29/11/2026 (C1a, BTM): cột Đạo đức chỉ có phép đo ở 2/18 phần, cột Tôn trọng ở 4/18 phần — đạo đức bị đo như
# MỘT chương, trong khi mỗi phần đề cương đều có câu hỏi đạo đức riêng (chọn người tham gia công bằng ở «đối tượng», bảo
# mật ở «quản trị dữ liệu», không nhận diện được người tham gia ở «dự kiến kết quả»…). Ba nguồn dữ kiện, không nguồn nào
# viết tay trong mô-đun này:
#   (1) Phụ lục 11 của hồ sơ Hội đồng Đạo đức BVQY175 — bản tự đánh giá đạo đức chủ nhiệm trả lời cho Hội đồng, mỗi mục
#       một câu hỏi đạo đức cụ thể (nhãn ở `ho_so_hdd_bvqy175.MUC_PHU_LUC_11`). Trích SỐNG trong bộ nhớ bằng
#       `trich_du_kien` (cùng hàm lệnh `trich` dùng), không đọc JSON trên đĩa vì JSON có thể cũ hơn nguồn.
#   (2) Văn bản đề cương đối chiếu với cam kết đã khai cho Hội đồng (cỡ mẫu, quy tắc công bố nhóm nhỏ) và với căn cứ
#       pháp lý đã kiểm (`can_cu_dao_duc`).
#   (3) FINER «đạo đức» do G0 chốt.
# Mục Phụ lục 11 trống/còn [CẦN…] thì ô đỏ nhưng KHÔNG chặn ở K20 (nguon_k): `ho_so_hdd_bvqy175.py kiem` đã chặn đúng
# ô đó ở khâu sinh hồ sơ (dung_goi_ky khâu 5) — K20 chỉ chỉ ra ô trống thuộc phần đề cương nào.
# (phần, nguyên tắc, mục Phụ lục 11, lý do ánh xạ). Chỉ trích nguồn đã đối chiếu: Helsinki 2024, CIOMS 2016, TT43/2024.
ANH_XA_PL11: Tuple[Tuple[str, str, Tuple[str, ...], str], ...] = (
    ("tomtat", "dao_duc", ("1a",), "dự án trình Hội đồng được mô tả đúng bản chất ngay từ đầu (Helsinki §23)"),
    ("datvande", "dao_duc", ("3b", "3c"),
     "nghiên cứu phải có giá trị xã hội và đóng góp khoa học mới biện minh được gánh nặng cho người tham gia "
     "(CIOMS 2016 HD 1)"),
    ("tongquan", "dao_duc", ("10",), "nghiên cứu phải dựa trên hiểu biết đầy đủ y văn liên quan (Helsinki §21)"),
    ("muctieu", "dao_duc", ("1c",),
     "mục đích/giả thuyết khai cho Hội đồng là căn cứ cân nguy cơ–lợi ích (Helsinki §23)"),
    ("thietke", "dao_duc", ("1b", "1e", "2e", "2f", "2g"),
     "quy trình, địa điểm và nguy cơ thủ thuật/mẫu sinh học/thông tin gen do thiết kế gây ra (Helsinki §16–18)"),
    ("thietke", "ton_trong", ("1f",),
     "nghiên cứu tại nơi người tham gia làm việc/được chăm sóc tạo quan hệ lệ thuộc (Helsinki §26)"),
    ("doituong", "dao_duc", ("1d", "4a", "4b", "4c", "4d", "4h", "4i", "4j"),
     "lựa chọn người tham gia công bằng, có lý do khoa học, không dồn gánh nặng lên nhóm yếu thế (CIOMS 2016 HD 3)"),
    ("doituong", "ton_trong", ("4e", "4f", "4g", "4k", "4l"),
     "quan hệ lệ thuộc, rào cản ngôn ngữ, đồng thuận cộng đồng, chi trả cho người tham gia (Helsinki §26)"),
    ("congcu", "dao_duc", ("6a",),
     "cách thu thập trực tiếp từ người tham gia là nguồn gánh nặng/nguy cơ (Helsinki §16–18)"),
    ("bienso", "dao_duc", ("6d",),
     "biến chứa thông tin nhạy cảm phải được khai để Hội đồng cân nguy cơ (Helsinki §24; CIOMS 2016 HD 12)"),
    ("quantri_dulieu", "dao_duc", ("6f", "6f_i_dia_diem", "6f_i_ai_tiep_can", "6f_i_kiem_soat"),
     "lưu trữ, người tiếp cận và kiểm soát dữ liệu trong nghiên cứu (CIOMS 2016 HD 12)"),
    ("quantri_dulieu", "ton_trong", ("6b", "6c", "6e", "6g", "6g_i", "6g_ii", "6g_iii"),
     "tiếp cận thông tin cá nhân, bảo mật và dữ liệu xác định được (Helsinki §24)"),
    ("dukien_ketqua", "dao_duc", ("3a", "3d"), "lợi ích dự kiến và cân nguy cơ–lợi ích (Helsinki §16–18)"),
    ("dukien_ketqua", "ton_trong", ("6f_ii_dia_diem", "6f_ii_ai_tiep_can", "6f_ii_kiem_soat"),
     "kết quả công bố không nhận diện được người tham gia (Helsinki §24)"),
    ("daoduc", "dao_duc", ("2a", "2b", "2c", "2d", "9"),
     "nguy cơ, mức nguy cơ, biện pháp giảm thiểu và xử lý khi xảy ra (Helsinki §16–17)"),
    ("daoduc", "ton_trong", ("5",), "quy trình xin chấp thuận tình nguyện (Helsinki §26)"),
    ("phobien", "ton_trong", ("4m",), "cách báo cáo và công bố kết quả liên quan tới người tham gia"),
    ("tiendo", "dao_duc", ("7a", "7b", "7c"),
     "nghiên cứu chỉ chạy trong khung thời gian Hội đồng chấp thuận (TT43/2024)"),
)
_MA_PL11 = {"dao_duc": "TN-DD-03", "ton_trong": "TN-TON-07"}


def _co_ho_so_hdd(ctx: NguCanh) -> bool:
    """Đề tài có dùng hồ sơ Hội đồng Đạo đức BVQY175 (khối dữ kiện riêng hoặc thư mục hồ sơ đã sinh)."""
    hs = ctx.meta.get("ho_so_don_vi")
    return bool(isinstance(hs, dict) and isinstance(hs.get("hdd"), dict)) or (ctx.out_dir / "ho_so_hdd").is_dir()


def _muc_pl11(ctx: NguCanh) -> Tuple[Optional[Dict[str, Any]], str]:
    """(mục Phụ lục 11 trích sống, lý do khi không có) — giữ lại cho cả ma trận."""
    if not _co_ho_so_hdd(ctx):
        return None, "đề tài không dùng hồ sơ Hội đồng Đạo đức BVQY175 (không có khối ho_so_don_vi.hdd)"

    def chay() -> Dict[str, Any]:
        import ho_so_hdd_bvqy175 as H  # noqa: PLC0415

        du_lieu, _ghi_chu = H.trich_du_kien(ctx.out_dir.parent, ctx.study)
        muc = ((du_lieu.get("phu_luc_11") or {}).get("muc")) if isinstance(du_lieu, dict) else None
        if not isinstance(muc, dict):
            raise ValueError("bản trích không có phu_luc_11.muc")
        return muc
    v = ctx._luu("pl11", chay)
    if isinstance(v, Exception):
        return None, f"không trích được Phụ lục 11: {type(v).__name__}: {str(v)[:140]}"
    return v, ""


def _nhan_pl11(k: str) -> str:
    try:
        import ho_so_hdd_bvqy175 as H  # noqa: PLC0415

        return f"{k} ({str(H.MUC_PHU_LUC_11.get(k, ''))[:60]})"
    except Exception:  # noqa: BLE001 — nhãn chỉ để đọc, thiếu nhãn không làm hỏng phép đo
        return k


def tn_pl11(ctx: NguCanh) -> List[KetQuaDo]:
    """TN-DD-03 / TN-TON-07: mục tự đánh giá đạo đức (Phụ lục 11) ứng với từng phần đã được trả lời cho Hội đồng.

    Đo việc câu hỏi đạo đức của phần đã được KHAI cho Hội đồng (có nội dung thật, không còn [CẦN…]); mức đầy đủ của câu
    trả lời là phán đoán của Hội đồng, không phải của máy."""
    ten = {"dao_duc": "Câu hỏi đạo đức của phần đã trả lời cho Hội đồng (Phụ lục 11)",
           "ton_trong": "Câu hỏi tôn trọng người tham gia của phần đã trả lời cho Hội đồng (Phụ lục 11)"}
    co_ntg = ctx.co_nguoi_tham_gia()
    muc, ly_do_khong = _muc_pl11(ctx) if co_ntg else (None, "")
    ra: List[KetQuaDo] = []
    for p, nt, ds, ly in ANH_XA_PL11:
        ma = _MA_PL11[nt]
        if not co_ntg:
            ra.append(_kq(ma, ten[nt], p, nt, KAD, ly, ["thiết kế không có người tham gia"]))
        elif muc is None:
            ra.append(_kq(ma, ten[nt], p, nt, CHUA_DO, ly, [ly_do_khong]))
        else:
            trong = [k for k in ds if _trong(muc.get(k))]
            if trong:
                ra.append(_kq(ma, ten[nt], p, nt, DO, ly,
                              ["mục Phụ lục 11 trống/còn [CẦN…]: " + "; ".join(_nhan_pl11(k) for k in trong)
                               + " — ho_so_hdd_bvqy175.py kiem chặn tại khâu sinh hồ sơ"], nguon_k=True))
            else:
                ra.append(_kq(ma, ten[nt], p, nt, XANH, ly, [f"đã trả lời mục {', '.join(ds)}"]))
    return ra


# Ô «ĐẠT CÓ ĐIỀU KIỆN» của FINER «đạo đức» (G0) khép bằng CHÍNH chữ ký Hội đồng Y đức ở G2 (`chuan_khoa.KHAU_PHEP_DO`).
# 21/12/2026 — vòng khoá chết có thật: chuẩn khoá gói ký G2 (`--truoc-ky`) đòi ô này đạt TRƯỚC khi trình, mà ô chỉ đạt
# SAU khi Hội đồng ký ⇒ gói G2 C1a không bao giờ «đạt chuẩn khoá» để trình (NTD-00), và kể cả khi đã ký, ô vẫn ⚪ vì
# phép đo chỉ đọc chữ G0. Tiền tố dưới đây là HỢP ĐỒNG với `chuan_khoa`: chỉ ⚪ mang đúng «<tiền tố> G2» mới được coi là
# «chờ chính chữ ký của khâu» khi kiểm gói TRƯỚC khi ký; mọi ⚪ khác (G0 chưa chốt, giá trị lạ, lỗi đo) vẫn chặn.
CHO_CHU_KY_KHAU = "chờ chính chữ ký khâu"
TEP_KY_G2 = "G2_A3_ETHICS_PACKAGE_{study}.md"


def tn_dd_04(ctx: NguCanh) -> KetQuaDo:
    """FINER «đạo đức» của câu hỏi nghiên cứu do G0 chốt — câu hỏi phải trả lời được một cách đạo đức.

    «ĐẠT CÓ ĐIỀU KIỆN» = rủi ro đã cân nhắc, biện pháp nằm trong đề cương ⇒ điều kiện khép khi Hội đồng Y đức duyệt
    biện pháp: chữ ký G2 còn hiệu lực ⇒ 🟢; chưa ký ⇒ ⚪ «chờ chính chữ ký khâu G2»; không kiểm được chữ ký ⇒ ⚪."""
    ma, ten, p, nt = "TN-DD-04", "Câu hỏi nghiên cứu đạt FINER «đạo đức» (G0)", "cauhoi", "dao_duc"
    ly = "câu hỏi chỉ đáng hỏi khi trả lời được mà không đặt người tham gia vào nguy cơ không biện minh được (FINER)"
    f = _finer(ctx, "finer_ethical", "đạo đức")
    gia_tri = ctx.gp.get("G0", {}).get("finer_ethical")
    if (f["trang_thai"] != CHUA_DO or isinstance(gia_tri, bool)
            or not _nfc(gia_tri).strip().upper().startswith("ĐẠT CÓ ĐIỀU KIỆN")):
        return _kq(ma, ten, p, nt, f["trang_thai"], ly, f["chi_tiet"])
    ky = ctx.g2_da_ky()
    if isinstance(ky, Exception):
        return _kq(ma, ten, p, nt, CHUA_DO, ly,
                   [f"không kiểm được chữ ký G2 ({type(ky).__name__}: {str(ky)[:80]})", *f["chi_tiet"]])
    if ky is True:
        return _kq(ma, ten, p, nt, XANH, ly, ["điều kiện đã khép: chữ ký Hội đồng Y đức G2 còn hiệu lực trên đúng hồ "
                                              "sơ đạo đức hiện hành", *f["chi_tiet"]])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{CHO_CHU_KY_KHAU} G2 — điều kiện khép khi Hội đồng Y đức duyệt biện "
                                             "pháp", *f["chi_tiet"]])


def _so_n_trong(n: int, van: str) -> bool:
    """Cùng luật khớp cỡ mẫu với `ho_so_nguon_chung.doi_chieu` (1.000 viết kiểu Việt; < 1.000 cho phép số trần)."""
    import ho_so_nguon_chung as HSC  # noqa: PLC0415

    return bool(re.search(rf"(?<![\d.,]){re.escape(HSC.so_viet(n))}(?![\d,]|\.\d)", van)
                or (n < 1000 and re.search(rf"(?<![\d.,]){n}(?![\d.,])", van)))


def tn_dd_05(ctx: NguCanh) -> KetQuaDo:
    """Số người tham gia khai cho Hội đồng (Phụ lục 11 mục 4a) đúng cỡ mẫu đã chốt ở G3.

    Đối chiếu hồ sơ ↔ nguồn chung (`doi_chieu`, mục cỡ mẫu) ghép cả `meta.co_mau_du_kien` vào văn bản so nên xanh dù mục
    4a nói số khác; phép đo này nhìn RIÊNG mục 4a — câu Hội đồng đọc khi cân nguy cơ."""
    ma, ten, p, nt = "TN-DD-05", "Số người tham gia khai cho Hội đồng đúng cỡ mẫu G3", "comau", "dao_duc"
    ly = "Hội đồng cân nguy cơ trên đúng số người sẽ chịu nguy cơ (Helsinki §23); số khai phải là cỡ mẫu đã chốt"
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    muc, ly_do_khong = _muc_pl11(ctx)
    if muc is None:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [ly_do_khong])
    import ho_so_nguon_chung as HSC  # noqa: PLC0415

    n = ctx._luu("co_mau_g3", lambda: HSC.NguonDeTai(ctx.out_dir.parent, ctx.study, so={}).co_mau)
    if isinstance(n, Exception) or not n:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa có cỡ mẫu G3 đã chốt"])
    v4a = muc.get("4a")
    if _trong(v4a):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["mục 4a chưa có nội dung (TN-DD-03 báo ở phần đối tượng)"])
    if _so_n_trong(n, _nfc(v4a)):
        return _kq(ma, ten, p, nt, XANH, ly, [f"mục 4a có N = {HSC.so_viet(n)}"])
    return _kq(ma, ten, p, nt, DO, ly, [f"mục 4a không có N = {HSC.so_viet(n)} (G3): «{_nfc(v4a)[:120]}»"])


_HELSINKI_RE = re.compile(r"Helsinki", re.IGNORECASE)
_HELSINKI_MOI_RE = re.compile(r"2024|lần thứ 75|75th", re.IGNORECASE)
_HELSINKI_CU_RE = re.compile(r"\b(?:2013|2008|2000)\b")
_TT43_RE = re.compile(r"43/2024/TT-BYT|Thông tư (?:số )?43/2024", re.IGNORECASE)
# Số điều SAI đã biết làm căn cứ miễn chấp thuận (`can_cu_dao_duc.DAU_HIEU_CAN_CU_SAI`) — văn bản nộp viết «đoạn» thay
# «§» (luật K4), nên khớp cả hai cách, và chỉ trên dòng nói về miễn chấp thuận.
_CAN_CU_MIEN_SAI_RE = re.compile(r"(?:Helsinki[^\n]{0,120}?(?:§\s*|đoạn\s+)29(?!\d))|"
                                 r"(?:43/2024[^\n]{0,80}?Điều\s+15(?!\d))|(?:Điều\s+15(?!\d)[^\n]{0,80}?43/2024)",
                                 re.IGNORECASE)


def tn_dd_06(ctx: NguCanh) -> KetQuaDo:
    """Căn cứ đạo đức của đề cương là bản HIỆN HÀNH và đúng điều: Helsinki 2024, TT43/2024; không dẫn số điều sai."""
    ma, ten, p, nt = "TN-DD-06", "Căn cứ đạo đức hiện hành, đúng điều khoản", "tltk", "dao_duc"
    ly = ("đề cương phải dựa trên khung đạo đức hiện hành — Tuyên bố Helsinki sửa đổi lần thứ 75 (10/2024), Thông tư "
          "43/2024/TT-BYT — và dẫn đúng điều khoản làm căn cứ (can_cu_dao_duc)")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    van = ctx.van_phan("tltk", "daoduc")
    if not van.strip():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["đề cương không có phần tài liệu tham khảo/đạo đức để đối chiếu"])
    sai = [d.strip()[:120] for d in van.split("\n") if _CAN_CU_MIEN_SAI_RE.search(d) and _mien_dong_thuan_trong(d)]
    if sai:
        return _kq(ma, ten, p, nt, DO, ly, [f"căn cứ miễn chấp thuận dẫn số điều sai (TT43 Điều 15/Helsinki đoạn 29): "
                                             f"{sai[0]}"])
    dong_h = [d for d in van.split("\n") if _HELSINKI_RE.search(d)]
    co_moi = any(_HELSINKI_MOI_RE.search(d) for d in dong_h)
    if dong_h and not co_moi and any(_HELSINKI_CU_RE.search(d) for d in dong_h):
        return _kq(ma, ten, p, nt, DO, ly, ["Tuyên bố Helsinki chỉ được dẫn bản cũ (2013/2008/2000), không có bản "
                                             "2024"])
    thieu = [t for t, ok in (("Tuyên bố Helsinki 2024", co_moi),
                             ("Thông tư 43/2024/TT-BYT", bool(_TT43_RE.search(van)))) if not ok]
    if thieu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa dẫn: " + "; ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, ["dẫn Helsinki 2024 và TT43/2024; không có căn cứ miễn chấp thuận sai điều"])


_LUAT_91_RE = re.compile(r"91/2025/QH15|Luật (?:số )?91/2025", re.IGNORECASE)


def tn_ton_08(ctx: NguCanh) -> KetQuaDo:
    """Căn cứ bảo vệ dữ liệu cá nhân là Luật 91/2025/QH15; không dẫn căn cứ sai đã biết (TT38/2018, NĐ 356 Điều 23)."""
    ma, ten, p, nt = "TN-TON-08", "Căn cứ bảo vệ dữ liệu cá nhân hiện hành, đúng điều", "tltk", "ton_trong"
    ly = ("bảo vệ dữ liệu người tham gia phải dựa trên luật hiện hành — Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (hiệu "
          "lực 01/01/2026) — không dẫn căn cứ sai đã biết (can_cu_dao_duc)")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    import can_cu_dao_duc as CCDD  # noqa: PLC0415

    van = ctx.van_phan("tltk", "quantri_dulieu", "daoduc")
    if not van.strip():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["đề cương không có phần tài liệu tham khảo/quản trị dữ liệu/đạo đức"])
    sai = CCDD.can_cu_du_lieu_sai(van)
    if sai:
        return _kq(ma, ten, p, nt, DO, ly, ["căn cứ dữ liệu sai đã biết: " + "; ".join(sai)])
    if _LUAT_91_RE.search(van):
        return _kq(ma, ten, p, nt, XANH, ly, ["dẫn Luật 91/2025/QH15; không có căn cứ dữ liệu sai đã biết"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa dẫn Luật 91/2025/QH15"])


_CONG_BO_MOI_KET_QUA_RE = re.compile(
    r"(?:bất kể|dù)\s+kết quả|(?:kể cả|cả)\s+kết quả\s+(?:bất lợi|âm tính|trung tính|không có ý nghĩa|không (?:ủng hộ|"
    r"như))|kết quả (?:âm tính|trung tính|không có ý nghĩa thống kê|không (?:ủng hộ|như) (?:giả thuyết|kỳ vọng|mong "
    r"đợi))|không (?:chỉ|riêng) công bố (?:kết quả )?(?:dương tính|có ý nghĩa)|không lược bỏ kết quả",
    re.IGNORECASE)


def tn_dd_07(ctx: NguCanh) -> KetQuaDo:
    """Cam kết công bố mọi kết quả, kể cả âm tính/không có ý nghĩa thống kê (Helsinki §36). Phép đo CÓ MẶT."""
    ma, ten, p, nt = "TN-DD-07", "Cam kết công bố cả kết quả âm tính/không có ý nghĩa", "phobien", "dao_duc"
    ly = ("kết quả âm tính, chưa kết luận được cũng như dương tính đều phải được công bố hoặc công khai (Helsinki §36) "
          "— không công bố chọn lọc làm phí gánh nặng người tham gia đã chịu")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    m = _CONG_BO_MOI_KET_QUA_RE.search(ctx.van_phan("phobien", "daoduc"))
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["phần phổ biến kết quả chưa cam kết công bố cả kết quả âm tính/không có "
                                              "ý nghĩa thống kê — chưa chứng minh được"])


_SO_CHU = {1: "một", 2: "hai", 3: "ba", 4: "bốn", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám", 9: "chín", 10: "mười"}
_NGUONG_CAM_KET_RE = re.compile(r"(?:dưới|<|nhỏ hơn|ít hơn)\s*(\d{1,3})(?![\d.,%])\s*(?:người|ca|đối tượng|quan sát|"
                                r"phiếu)", re.IGNORECASE)
_NGU_CANH_CONG_BO_RE = re.compile(r"công bố|trình bày|báo cáo|gộp", re.IGNORECASE)
_HANH_DONG_AN_RE = r"(?:gộp|ẩn|che|không (?:trình bày|công bố|báo cáo|hiển thị))"


def _nguong_nhom_nho(van: str) -> Optional[int]:
    """Ngưỡng nhóm nhỏ trong cam kết công bố (vd «nhóm dưới 5 người được gộp» ⇒ 5); không có ⇒ None."""
    for d in van.split("\n"):
        if _NGU_CANH_CONG_BO_RE.search(d):
            m = _NGUONG_CAM_KET_RE.search(d)
            if m:
                return int(m.group(1))
    return None


def tn_ton_09(ctx: NguCanh) -> KetQuaDo:
    """Quy tắc công bố nhóm nhỏ đã cam kết với Hội đồng có trong kế hoạch phân tích/biểu bảng.

    Cam kết «không công bố nhóm dưới N người» chỉ bảo vệ người tham gia khi người lập bảng làm theo — tức là quy tắc
    phải nằm trong SAP hoặc phần dự kiến kết quả, nơi quy định cách trình bày bảng."""
    ma, ten, p, nt = "TN-TON-09", "Quy tắc công bố nhóm nhỏ đã cam kết có trong kế hoạch phân tích", "sap", "ton_trong"
    ly = ("kết quả công bố không được nhận diện người tham gia (Helsinki §24; Luật 91/2025/QH15); quy tắc gộp/ẩn nhóm "
          "nhỏ đã cam kết với Hội đồng phải có trong SAP/biểu bảng để bảng kết quả làm đúng")
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    muc, _ = _muc_pl11(ctx)
    cam_ket = [ctx.van_phan("daoduc", "quantri_dulieu")]
    if muc:
        cam_ket += [_nfc(muc.get(k) or "") for k in ("6f_ii_kiem_soat", "6e", "2c")]
    n = _nguong_nhom_nho("\n".join(cam_ket))
    if n is None:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["cam kết bảo mật khi công bố không nêu ngưỡng nhóm nhỏ — chưa đối "
                                                  "chiếu được với SAP"])
    so = rf"(?:{n}|{_SO_CHU[n]})" if n in _SO_CHU else str(n)
    nguong = rf"(?:dưới|<|nhỏ hơn|ít hơn)\s*{so}(?![\d.,%])"
    rx = re.compile(rf"{nguong}[^.;\n]{{0,80}}?{_HANH_DONG_AN_RE}|{_HANH_DONG_AN_RE}[^.;\n]{{0,80}}?{nguong}",
                    re.IGNORECASE)
    van = ctx.van_phan("sap", "dukien_ketqua")
    m = rx.search(van)
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"cam kết nhóm < {n}; SAP/biểu bảng có: «{m.group(0)[:100]}»"])
    return _kq(ma, ten, p, nt, DO, ly, [f"đã cam kết với Hội đồng không công bố nhóm dưới {n} người nhưng SAP/biểu "
                                         f"bảng không có quy tắc gộp/ẩn nhóm dưới {n}"])


# ═════════════════════════════════ I. ĐỢT PHỦ Ô TRỐNG (01/12/2026) ═════════════════════════════════
# Đo sống 01/12/2026: C1a và BTM mỗi đề tài còn 64/144 ô KHÔNG có phép đo nào (cộng 14 ô ⚪ chờ người/khâu sau). Bác sĩ
# 30/11: «ô chưa có phép đo ⇒ ⚪ "chưa đo được", không bao giờ xanh — việc hệ phải xây tiếp». Đợt này xây các phép đo có
# định nghĩa vận hành rõ, đọc dữ kiện đã có, đỏ/xanh có căn cứ in ra; KHÔNG khai «không áp dụng» cho ô nào.
#   TN-TON-10  riêng tư theo phần (Helsinki §24; Luật 91/2025/QH15): văn bản phần không chứa SĐT/CCCD/email. Không quét
#              phần có định danh hợp lệ của chính nghiên cứu (liên hệ nghiên cứu viên/Hội đồng ở «đạo đức», «phổ biến»,
#              «tiến độ»; DOI/ISSN ở «tài liệu tham khảo»; ô trống nhập liệu ở «công cụ», «quản trị dữ liệu») — quét
#              ở đó cho đỏ giả.
#   TN-TON-11  bộ biến máy đọc không có biến định danh trực tiếp, có thì tách riêng (tối thiểu hoá — Luật 91/2025/QH15).
#   TN-KQ-06   tóm tắt không khái quát vượt chứng cứ (bộ từ mơ hồ của K15 — K15 chỉ quét đặt vấn đề/tổng quan/
#              bàn luận).
#   TN-KQ-07   mục tiêu viết trung tính, không định trước kết luận («chứng minh», «khẳng định»…) — ICH E9, Singapore.
#   TN-TL-02   (chỉ phần mang khẳng định dựa trên nguồn) mỗi trích dẫn [n] của phần tra lại được: có mục n trong
#              danh mục và mục đó mang định vị (PMID/DOI/URL/
#              ISBN/NCT, số văn bản quy phạm, hoặc nơi xuất bản: nhà xuất bản; năm) — TOP «Citation».
#   TN-QC-09   phần thuần văn bản (không mô tả quy trình vận hành): mọi đơn vị đã được đọc đúng băm hiện hành trong
#              sổ đọc (`so_doc_de_cuong`), không còn đơn vị «cần sửa» — kiểm soát chất lượng nội dung, sửa ⇒ đọc lại.
#   TN-QC-10   phần mô tả quy trình vận hành: sổ rủi ro A13b có rủi ro của khâu đó, mỗi rủi ro đủ biện pháp, CAPA, người
#              chịu trách nhiệm — quản lý chất lượng dựa trên rủi ro theo khâu (ICH E6(R3)).
_PHAN_RIENG_TU: Tuple[str, ...] = ("tomtat", "datvande", "tongquan", "cauhoi", "muctieu", "thietke", "doituong",
                                   "bienso", "comau", "sap", "dukien_ketqua", "sailech")
# Định vị thư mục (DOI, URL, PMID, ISBN) không phải định danh người tham gia: bỏ trước khi dò. 01/12/2026 — DOI
# «10.1108/EJM-02-2019-0189» ở ngưỡng PLS-SEM của kế hoạch phân tích bị nhận là SĐT («02-2019-0189»).
_DINH_VI_THU_MUC_RE = re.compile(r"https?://\S+|\bdoi:\s*\S+|\b10\.\d{4,9}/\S+|\bPMID:?\s*\d+|\bISBN[:\s]*[\dXx-]+",
                                 re.IGNORECASE)


def tn_ton_10(ctx: NguCanh) -> List[KetQuaDo]:
    """Văn bản từng phần không làm lộ định danh trực tiếp của người tham gia.

    KHÔNG in giá trị bắt được (chỉ loại + dòng) — báo cáo không được thành nơi chép lại định danh."""
    import clinical_checkpoint as CC  # noqa: PLC0415

    ten = "Văn bản phần không làm lộ định danh người tham gia (SĐT, CCCD, email)"
    ly = ("bảo vệ riêng tư người tham gia ở mọi phần của hồ sơ trình (Helsinki §24; Luật 91/2025/QH15) — đề cương "
          "không được mang giá trị định danh")
    ra: List[KetQuaDo] = []
    if not ctx.md or not isinstance(ctx.phan_dong, list):
        return ra
    for p in _PHAN_RIENG_TU:
        dong = [(i + 1, d) for i, (d, k) in enumerate(zip(ctx.md.split("\n"), ctx.phan_dong)) if k == p]
        if not dong:
            continue
        bat = [f"dòng {so}: {nhan}" for so, d in dong for nhan, mau in CC._PII_PATTERNS
               if mau.search(_DINH_VI_THU_MUC_RE.sub(" ", d))]
        ra.append(_kq("TN-TON-10", ten, p, "ton_trong", DO if bat else XANH, ly,
                      bat[:8] or [f"không thấy SĐT/CCCD/email trong {len(dong)} dòng"]))
    return ra


def tn_ton_11(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Bộ biến máy đọc không chứa biến định danh trực tiếp; có thì phải được tách riêng (tối thiểu hoá dữ liệu)."""
    import g5_quality_gate as G5  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ma, ten, p, nt = "TN-TON-11", "Bộ biến không thu định danh trực tiếp (tối thiểu hoá dữ liệu)", "bienso", "ton_trong"
    ly = ("chỉ thu biến cần cho mục tiêu; định danh trực tiếp (họ tên, SĐT, CCCD, mã bệnh án…) không nằm trong bộ biến "
          "nghiên cứu, hoặc được tách riêng có kiểm soát (Luật 91/2025/QH15 — tối thiểu hoá; Helsinki §24)")
    if not ctx.van_phan(p).strip():
        return None
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    bo_bien, loi = MT.doc_bo_bien(ctx.out_dir)
    if not bo_bien:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa đọc được bộ biến máy đọc ({loi or 'chưa dựng'})"])
    dd = sorted(k for k, r in bo_bien.items() if G5._la_ten_bien_dinh_danh(k)
                or str(r.get("Identifier?") or "").strip().lower() in ("y", "yes", "có"))
    if not dd:
        return _kq(ma, ten, p, nt, XANH, ly, [f"{len(bo_bien)} biến, không biến nào là định danh trực tiếp"])
    if _TACH_DINH_DANH_RE.search(ctx.van_phan("quantri_dulieu", "daoduc")):
        return _kq(ma, ten, p, nt, XANH, ly, [f"{len(dd)} biến định danh ({', '.join(dd[:4])}), có tách/giả danh hoá"])
    return _kq(ma, ten, p, nt, DO, ly, [f"biến định danh trực tiếp mà không nêu tách riêng: {', '.join(dd[:6])}"])


def _menh_de_khong_nguon(van: str, rx: "re.Pattern[str]") -> List[str]:
    """Mệnh đề (tách như K10/K15) mang mẫu `rx` mà không tự mang trích dẫn [n]; bỏ hàng bảng, đề mục, chú thích hình."""
    import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

    ra: List[str] = []
    for dong in van.split("\n"):
        s = dong.strip()
        if not s or s.startswith(("|", "!", "```", ">", "<!--", "#") + KDN._CHU_THICH_BB):
            continue
        for cau in KDN._HET_CAU_RE.split(s):
            for md_ in KDN._menh_de(cau):
                m = rx.search(md_)
                if m and not KDN._TRICH_DAN_RE.search(md_):
                    ra.append(f"«{m.group(0)}» — «{md_[:90]}»")
    return ra


def tn_kq_06(ctx: NguCanh) -> Optional[KetQuaDo]:
    import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415

    ma, ten, p, nt = "TN-KQ-06", "Tóm tắt không khái quát vượt chứng cứ", "tomtat", "khach_quan"
    ly = ("tóm tắt là phần người duyệt đọc trước: khẳng định khái quát/định lượng mơ hồ không nguồn («đa số», «đã được "
          "chứng minh»…) là khái quát vượt chứng cứ (Singapore; cùng bộ từ của K15)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    loi = _menh_de_khong_nguon(van, KDN._MO_HO_RE)
    return _kq(ma, ten, p, nt, DO if loi else XANH, ly,
               loi[:8] or [f"không có mệnh đề khái quát mơ hồ không nguồn ({van.count(chr(10)) + 1} dòng)"])


_DINH_TRUOC_KET_LUAN_RE = re.compile(
    r"(?<![\wÀ-ỹ])(chứng minh|khẳng định|chứng tỏ|xác nhận (?:hiệu quả|lợi ích|tác dụng|giả thuyết)|cho thấy)"
    r"(?![\wÀ-ỹ])",
    re.IGNORECASE)


def tn_kq_07(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-KQ-07", "Mục tiêu viết trung tính, không định trước kết luận", "muctieu", "khach_quan"
    ly = ("mục tiêu nêu điều cần ƯỚC LƯỢNG/MÔ TẢ/SO SÁNH, không nêu kết luận mong muốn («chứng minh», «khẳng định»…) — "
          "định trước câu hỏi chứ không định trước câu trả lời (ICH E9; Singapore: khách quan)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    loi = [f"dòng có «{m.group(0)}»: «{d.strip()[:90]}»" for d in van.split("\n")
           for m in [_DINH_TRUOC_KET_LUAN_RE.search(d)] if m and not d.lstrip().startswith("#")]
    return _kq(ma, ten, p, nt, DO if loi else XANH, ly, loi[:6] or ["mọi mục tiêu viết bằng động từ trung tính"])


_MUC_TLTK_RE = re.compile(r"^\s*(?:\[(\d+)\]|(\d+)\.)\s+(\S.*)$")
_DINH_VI_RE = re.compile(
    r"PMID|\bdoi\b|10\.\d{4,9}/|https?://|ISBN|NCT\d{8}|"
    r"(?:Quyết định|Thông tư|Nghị định|Luật|Công văn|Chỉ thị|Nghị quyết)\s+(?:số\s+)?\d+|"
    r"[A-ZÀ-Ỹ][^.:;\n]{1,60}:\s*[^.:;\n]{3,100};\s*(?:19|20)\d{2}", re.IGNORECASE)
_SO_TRICH_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
# Định vị nguồn TẠI CHỖ trong mệnh đề (chưa thành mục đánh số): PMID, DOI.
_DINH_VI_TAI_CHO_RE = re.compile(r"\bPMID\s*:?\s*\d{5,9}\b|\bdoi\s*:|\b10\.\d{4,9}/\S+", re.IGNORECASE)
# Chỉ phần mà nội dung là KHẲNG ĐỊNH dựa trên nguồn: ở đó «làm lại được» nghĩa là kiểm lại được từng khẳng định. Phần mô
# tả quy trình (đối tượng, biến, công cụ, cỡ mẫu, SAP…) «làm lại được» nghĩa là làm lại QUY TRÌNH — một trích dẫn tra
# được không chứng minh điều đó, gắn vào sẽ thành xanh giả.
_PHAN_KHANG_DINH: Tuple[str, ...] = ("tomtat", "datvande", "tongquan", "cauhoi", "muctieu", "dukien_ketqua", "phobien")


def _so_trich(van: str) -> List[int]:
    ra: List[int] = []
    for m in _SO_TRICH_RE.finditer(van):
        for doan in re.split(r"\s*,\s*", m.group(1)):
            ab = re.split(r"\s*[-–]\s*", doan)
            if len(ab) == 2 and ab[0].isdigit() and ab[1].isdigit() and 0 < int(ab[1]) - int(ab[0]) < 100:
                ra += list(range(int(ab[0]), int(ab[1]) + 1))
            elif ab[0].isdigit():
                ra.append(int(ab[0]))
    return ra


def tn_tl_02(ctx: NguCanh) -> List[KetQuaDo]:
    ten = "Mỗi trích dẫn của phần tra lại được nguồn"
    ly = ("người khác kiểm lại được từng khẳng định: trích dẫn [n] có mục n trong danh mục, mục đó mang định vị (PMID/"
          "DOI/URL/ISBN/NCT, số văn bản quy phạm, hoặc nơi xuất bản: nhà xuất bản; năm) — TOP «Citation»")
    ra: List[KetQuaDo] = []
    if not ctx.md or not isinstance(ctx.phan_dong, list):
        return ra
    muc: Dict[int, str] = {}
    for d in ctx.van_phan("tltk").split("\n"):
        m = _MUC_TLTK_RE.match(d)
        if m:
            muc.setdefault(int(m.group(1) or m.group(2)), m.group(3))
    for p in _PHAN_KHANG_DINH:
        so = sorted(set(_so_trich(ctx.van_phan(p))))
        if not so:
            continue  # phần không trích dẫn nguồn nào: phép đo không có đối tượng (không tạo xanh giả)
        if not muc:
            ra.append(_kq("TN-TL-02", ten, p, "tai_lap", CHUA_DO, ly,
                          [f"{len(so)} trích dẫn; chưa nhận diện được danh mục tài liệu đánh số"]))
            continue
        vang = [n for n in so if n not in muc]
        khong_dv = [n for n in so if n in muc and not _DINH_VI_RE.search(muc[n])]
        chi = ([f"trích [{n}] nhưng danh mục không có mục {n}" for n in vang[:5]]
               + [f"mục {n} không có định vị: «{muc[n][:80]}»" for n in khong_dv[:5]])
        ra.append(_kq("TN-TL-02", ten, p, "tai_lap", DO if chi else XANH, ly,
                      chi or [f"{len(so)} tài liệu được trích đều có mục và định vị trong danh mục"]))
    return ra


# Phần thuần văn bản (không mô tả quy trình vận hành nào để quản lý rủi ro): chất lượng = nội dung đã được đọc đối
# chiếu.
_PHAN_THUAN_VAN_BAN: Tuple[str, ...] = ("tomtat", "datvande", "tongquan", "cauhoi", "muctieu", "dukien_ketqua",
                                        "phobien", "tltk")


def tn_qc_09(ctx: NguCanh) -> List[KetQuaDo]:
    import so_doc_de_cuong as SD  # noqa: PLC0415

    ten = "Nội dung phần đã được đọc đối chiếu đúng bản hiện hành (sổ đọc)"
    ly = ("kiểm soát chất lượng nội dung: từng câu/hàng bảng/hình/công thức/tài liệu có bản ghi đọc gắn đúng băm hiện "
          "hành; sửa ⇒ băm đổi ⇒ phải đọc lại (bác sĩ 22/11/2026; K21)")
    ra: List[KetQuaDo] = []
    if not ctx.md or not isinstance(ctx.phan_dong, list):
        return ra
    dv = SD.tach_don_vi(ctx.md, ctx.out_dir)
    so = SD.doc_so(ctx.out_dir, ctx.study)["ban_ghi"]
    for p in _PHAN_THUAN_VAN_BAN:
        cua = [x for x in dv if ctx.phan_cua_dong(x.dong) == p]
        if not cua:
            continue
        tt = [SD.trang_thai_don_vi(x, so.get(x.ma)) for x in cua]
        sua = [x.ma for x, t in zip(cua, tt) if t == "can_sua"]
        doc = sum(1 for t in tt if t == "da_doc")
        if sua:
            ra.append(_kq("TN-QC-09", ten, p, "kiem_soat_cl", DO, ly,
                          [f"{len(sua)} đơn vị đọc thấy CẦN SỬA chưa xử lý: " + ", ".join(sua[:5])]))
        elif doc == len(cua):
            ra.append(_kq("TN-QC-09", ten, p, "kiem_soat_cl", XANH, ly, [f"{doc}/{len(cua)} đơn vị đã đọc đúng băm"]))
        else:
            ra.append(_kq("TN-QC-09", ten, p, "kiem_soat_cl", CHUA_DO, ly,
                          [f"đã đọc {doc}/{len(cua)} đơn vị đúng băm hiện hành — chưa chứng minh được; đọc bằng "
                           f"`so_doc_de_cuong.py tach --study {ctx.study}` rồi `ghi`"]))
    return ra


# Khâu vận hành của phần ↔ rủi ro trong sổ A13b — bảng đã dời về `so_rui_ro.KHAU_RUI_RO` (03/12/2026, nguồn duy nhất
# dùng chung với tiêu chí cổng G1-AUTO-08). Phần không có trong bảng: kiểm soát chất lượng đã đo bằng phép đo khác
# (tiến độ: TN-QC-02/03/04) hoặc là phần thuần văn bản (TN-QC-09).
_KHAU_RUI_RO = RR.KHAU_RUI_RO


def tn_qc_10(ctx: NguCanh) -> List[KetQuaDo]:
    ten = "Sổ rủi ro có rủi ro của khâu thuộc phần, đủ biện pháp, CAPA, người chịu trách nhiệm"
    rr = ctx.gp.get("G1", {}).get("risk_register")
    ra: List[KetQuaDo] = []
    for p, _mau, khau in _KHAU_RUI_RO:
        if not ctx.van_phan(p).strip():
            continue
        ly = (f"quản lý chất lượng dựa trên rủi ro theo khâu «{khau}»: rủi ro trọng yếu được nhận diện, có biện pháp "
              "phòng ngừa, hành động khắc phục và người chịu trách nhiệm (ICH E6(R3))")
        if not isinstance(rr, list) or not rr:
            ra.append(_kq("TN-QC-10", ten, p, "kiem_soat_cl", CHUA_DO, ly, ["G1.risk_register chưa khai"]))
            continue
        khop = RR.rui_ro_cua_khau(rr, p)
        if not khop:
            ra.append(_kq("TN-QC-10", ten, p, "kiem_soat_cl", CHUA_DO, ly,
                          [f"sổ rủi ro ({len(rr)} dòng) chưa có rủi ro nào của khâu «{khau}» — chưa chứng minh được "
                           "khâu này đã được xét rủi ro"]))
            continue
        thieu = [f"{r.get('id', '?')}: thiếu {', '.join(k for k in _RR_TRUONG_BIEN_PHAP if _trong(r.get(k)))}"
                 for r in khop if any(_trong(r.get(k)) for k in _RR_TRUONG_BIEN_PHAP)]
        ra.append(_kq("TN-QC-10", ten, p, "kiem_soat_cl", DO if thieu else XANH, ly,
                      thieu[:6] or [f"{', '.join(str(r.get('id', '?')) for r in khop)}: đủ biện pháp, CAPA, "
                                    "người chịu trách nhiệm"]))
    return ra


# ═══════════════════ NHÓM J — CỘT HỢP LỆ–TIN CẬY: PHỦ Ô TRỐNG (01/12/2026, đợt 2) ═══════════════════
# Bác sĩ 30/11: «ô chưa có phép đo ⇒ ⚪ chưa đo được, không bao giờ xanh — việc hệ phải xây tiếp». Cột «hợp lệ và tin
# cậy» (COSMIN: đo đúng khái niệm, ổn định) còn 14 phần chưa có phép đo. Mỗi phép đo dưới đây kiểm MỘT tính chất hẹp,
# gọi đúng tên, trên dữ liệu có cấu trúc của đề tài (ma trận mục tiêu–khái niệm–biến–công cụ, bộ biến REDCap, biến
# phái sinh, bản đăng ký WHO TRDS) hoặc trên mệnh đề có trích dẫn — không đếm từ khoá trống nghĩa. Phần vắng ⇒ None
# (không tạo kết quả); không đọc được dữ kiện ⇒ «chưa đo được» (không bao giờ xanh).
_DO_LAM_SANG = (r"xét nghiệm|máy đo|thiết bị đo|huyết áp kế|điện tim|\bECG\b|siêu âm|nội soi|"
                r"\bđo (?:huyết áp|cân nặng|chiều cao|vòng|nhịp|đường huyết|SpO2|chức năng|độ)")
_CACH_DO: Tuple[Tuple[str, str, "re.Pattern[str]", "re.Pattern[str]"], ...] = (
    # (mã cách đo, nhãn, mẫu nhận ở CỘT CÔNG CỤ của ma trận, mẫu nhận ở VĂN BẢN của phần). Thứ tự = ưu tiên phân loại:
    # «Phiếu trích hồ sơ» là trích hồ sơ, không phải khảo sát. Mẫu văn bản CHẶT hơn mẫu cột công cụ: «phiếu đồng ý»,
    # «hồ sơ đạo đức», «trích dẫn» là chữ thường của mọi đề cương, không phải mô tả cách đo.
    ("ho_so", "trích hồ sơ/HIS",
     re.compile(r"hồ sơ|bệnh án|eHospital|\bHIS\b|trích", re.IGNORECASE),
     re.compile(r"hồ sơ (?:bệnh án|bệnh|khám|y tế|ngoại trú|nội trú|điện tử)|bệnh án|eHospital|\bHIS\b|"
                r"trích (?:xuất|lục|hồ sơ|dữ liệu|thông tin|số liệu)|dữ liệu (?:có sẵn|thứ cấp|thường quy)|"
                # 01/12/2026 (lane giả lập dự báo): «Nguồn số liệu: Hồ sơ và giấy ra viện» là nêu cách đo bằng hồ sơ
                r"giấy ra viện|nguồn (?:số|dữ) liệu[^.\n]{0,80}?\bhồ sơ\b",
                re.IGNORECASE)),
    ("xet_nghiem", "xét nghiệm/đo lâm sàng",
     re.compile(_DO_LAM_SANG, re.IGNORECASE),
     re.compile(_DO_LAM_SANG, re.IGNORECASE)),
    ("khao_sat", "phiếu/bộ câu hỏi/phỏng vấn",
     re.compile(r"khảo sát|bộ câu hỏi|bảng hỏi|thang đo|phỏng vấn|tự điền|Likert|\bPROM|"
                r"\bthang\b[^,;()]{0,40}?\d+\s*câu", re.IGNORECASE),
     re.compile(r"khảo sát|bộ câu hỏi|bảng hỏi|phỏng vấn|tự điền|thang đo|"
                r"phiếu (?:khảo sát|điều tra|hỏi|câu hỏi|tự điền|đánh giá)", re.IGNORECASE)),
)
_TU_CHUNG_KC = frozenset({"ty", "le", "muc", "do", "chung", "duoc", "so", "nguoi", "benh", "nhan", "cac", "mot"})
_DO_LUONG_RE = re.compile(
    r"thang đo|bộ câu hỏi|công cụ|phiếu|Cronbach|độ tin cậy|hiệu lực|giá trị|đo lường|xét nghiệm|tiêu chuẩn|"
    r"định nghĩa|ngưỡng|phân loại|KDIGO|kiểm định|chuẩn hoá|chuẩn hóa|xác định (?:bằng|theo|khi)|[<>≤≥]\s*\d",
    re.IGNORECASE)
_BIEN_CO_DO_RE = re.compile(
    r"sai lệch (?:thông tin|đo lường|nhớ lại|hồi tưởng|tự khai|người phỏng vấn|phân loại|mong (?:đợi|muốn) xã hội)|"
    r"sai số (?:đo|thông tin|hệ thống)|mong (?:đợi|muốn) xã hội|phân loại sai|information bias|measurement bias|"
    r"recall bias|social desirability", re.IGNORECASE)
# «hạn chế»/«độc lập» trần là danh từ («Hạn chế của nghiên cứu», «biến độc lập») ⇒ chỉ nhận dạng động từ có tân ngữ.
_KIEM_SOAT_RE = re.compile(r"kiểm soát|hạn chế (?:bằng|nhờ|qua|sai lệch|tối đa)|khắc phục|giảm thiểu|tập huấn|"
                           r"ẩn danh|khống chế|làm mù|kiểm tra chéo|trích hai lần|nhập kép|hai người", re.IGNORECASE)
# Cột biện pháp của bảng sai lệch (Nguồn sai lệch | Biểu hiện | Biện pháp khống chế).
_COT_BIEN_PHAP_RE = re.compile(r"biện pháp|kiểm soát|khống chế|khắc phục|giảm thiểu|xử lý|phòng ngừa", re.IGNORECASE)
# Câu viện dẫn chuẩn/công cụ BÊN NGOÀI (phải có nguồn): «theo tiêu chuẩn/hướng dẫn…», tên chuẩn, thang có tên riêng.
_CHUAN_NGOAI_RE = re.compile(r"theo (?:tiêu chuẩn|hướng dẫn|khuyến cáo|phân loại|định nghĩa|thang)|tiêu chuẩn [A-ZĐ]|"
                             r"KDIGO|\bADA\b|\bWHO\b|\bESC\b|\bJNC|\bAHA\b|thang (?:điểm|đo) [A-ZĐ]|"
                             r"bộ câu hỏi [A-ZĐ]{2,}")
_THU_CONG_CU_RE = re.compile(r"thử nghiệm (?:phiếu|bộ câu hỏi|công cụ)|thử phiếu|khảo sát thử|trích thử|thử trích|"
                             r"\bpilot\b|tiền kiểm|tập huấn|chuẩn ho[áa] (?:điều tra viên|người thu thập|người trích)",
                             re.IGNORECASE)
# Kết quả dự kiến báo chất lượng đo trên chính mẫu. Dữ liệu thiếu theo biến: mọi cách đo (STROBE 14b, CONSORT) —
# «đầy đủ»/«thiếu» trần là chữ thường («ghi đầy đủ», «thiếu máu») nên phải đi cùng dữ liệu/số liệu/giá trị.
# Hệ số tin cậy: thang đo.
_BAO_THIEU_RE = re.compile(r"(?:số|dữ liệu|số liệu|giá trị|tỷ lệ)\s+thiếu|thiếu (?:dữ liệu|số liệu|giá trị|thông tin)|"
                           r"\bmissing\b|bỏ trống|không ghi nhận|độ đầy đủ|"
                           r"đầy đủ (?:của )?(?:dữ liệu|số liệu|hồ sơ|thông tin)", re.IGNORECASE)
_BAO_TIN_CAY_THANG_RE = re.compile(r"Cronbach|McDonald|\bomega\b|ω|độ tin cậy|nhất quán nội tại", re.IGNORECASE)
_THANG_DO_RE = re.compile(r"thang đo|Likert|\bPROM|Cronbach|McDonald|\bomega\b|ω|nhất quán nội tại|"
                          r"phân tích nhân tố|\bEFA\b|\bCFA\b", re.IGNORECASE)
_CHAN_DOAN_RE = re.compile(r"chẩn đoán|\bmắc\b|bệnh (?:thận|lý|mạn)|đái tháo đường|ĐTĐ|tăng huyết áp|suy (?:tim|thận)|"
                           r"có thai|mang thai|lọc máu|ghép (?:thận|tạng)", re.IGNORECASE)
_NEO_DO_RE = re.compile(r"ICD|\bmã\b|\btheo\b|tiêu chuẩn|KDIGO|\bADA\b|\bWHO\b|hồ sơ|xét nghiệm|eGFR|UACR|HbA1c|\d|"
                        r"tự khai|khai báo", re.IGNORECASE)
# Chủ ngữ của dòng tiêu chí là CƠ SỞ/CỤM, không phải người tham gia.
_DONG_CO_SO_RE = re.compile(r"\s*[-*+]\s+(?:Phòng khám|Cơ sở|Trạm y tế|Bệnh viện|Khoa|Cụm|Trung tâm|Đơn vị|Xã|"
                            r"Phường)\b", re.IGNORECASE)
_TRUONG_RANG_BUOC = frozenset({"radio", "dropdown", "yesno", "truefalse", "calc", "slider", "checkbox"})


# Định tính (Lincoln–Guba: đáng tin, nhất quán; COREQ) và tổng quan hệ thống (trích xuất dữ liệu, RoB) có khái niệm «tin
# cậy» riêng. Phép đo nào chỉ đúng cho đo lường định lượng thì ở các thiết kế này trả «chưa đo được» KÈM lý do — ô ⚪
# là việc hệ còn phải xây phép đo riêng, không phải «không áp dụng» và không bao giờ xanh.
_THIET_KE_KHONG_DINH_LUONG = frozenset({"qualitative", "systematic_review"})


def _chi_dinh_luong(ctx: NguCanh, ma: str, ten: str, p: str, ly: str) -> Optional[KetQuaDo]:
    if ctx.thiet_ke in _THIET_KE_KHONG_DINH_LUONG:
        return _kq(ma, ten, p, "hop_le_tin_cay", CHUA_DO, ly,
                   [f"phép đo dành cho đo lường định lượng; thiết kế «{ctx.thiet_ke}» cần phép đo độ tin cậy riêng "
                    "(định tính: Lincoln–Guba/COREQ; tổng quan: trích xuất kép, RoB) — chưa xây"])
    return None


def _ma_tran_hl(ctx: NguCanh) -> Any:
    """(dòng ma trận, bộ biến, biến phái sinh, lỗi đọc) — đọc một lần cho cả nhóm J."""
    def chay() -> Tuple[List[Dict[str, str]], Dict[str, Dict[str, str]], Dict[str, Dict[str, str]], Optional[str]]:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        dong, loi = MT.doc_ma_tran(ctx.out_dir)
        bo_bien, loi_bb = MT.doc_bo_bien(ctx.out_dir)
        loi_doc = None if dong else (loi[0] if loi else "chưa có ma trận mục tiêu–biến")
        if dong and not bo_bien:
            loi_doc = f"chưa đọc được bộ biến ({loi_bb or 'chưa dựng'})"
        return dong or [], bo_bien or {}, MT.doc_phai_sinh(ctx.out_dir), loi_doc
    return ctx._luu("ma_tran_hl", chay)


def _loi_ma_tran(mt: Any) -> Optional[str]:
    if isinstance(mt, Exception):
        return f"{type(mt).__name__}: {str(mt)[:120]}"
    return mt[3]


def _cach_do_ma_tran(dong: Sequence[Dict[str, str]]) -> Dict[str, str]:
    """Cách đo đã khai ở CỘT CÔNG CỤ của ma trận cho các dòng ĐƯỢC ĐO của câu hỏi (kết cục, phơi nhiễm, yếu tố khảo
    sát): {mã: nhãn}. Hiệp biến/mô tả không quyết định cách đo (phiếu CRF ghi tuổi không đòi hệ số tin cậy của thang
    đo). 01/12/2026: «yeu_to» là biến được đo của câu hỏi phân tích (PLS-SEM: mọi chỉ báo của mô hình) — bỏ qua thì đề
    tài đo bằng bộ câu hỏi bị xếp «không rõ cách đo»."""
    ra: Dict[str, str] = {}
    for r in dong:
        vt = str(r.get("vai_tro") or "").strip()
        if not (vt.startswith("ket_cuc") or vt in ("phoi_nhiem", "yeu_to")):
            continue
        cc = str(r.get("cong_cu") or "")
        for m, nhan, rx, _ in _CACH_DO:
            if rx.search(cc):
                ra[m] = nhan
                break
    return ra


def _ket_cuc_chinh(dong: Sequence[Dict[str, str]]) -> List[Dict[str, str]]:
    return [r for r in dong if str(r.get("vai_tro") or "").strip() == "ket_cuc_chinh"]


def _tu_kc(khai_niem: str) -> set:
    """Từ đặc trưng của khái niệm kết cục (bỏ dấu, bỏ phần trong ngoặc, bỏ từ chung «tỷ lệ/mức độ/người bệnh…»)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    return set(MT._tu(re.sub(r"\([^)]*\)", " ", khai_niem))) - _TU_CHUNG_KC


def _bi_danh_kc(khai_niem: str) -> List[set]:
    """Bí danh trong NGOẶC của khái niệm kết cục — thường là định nghĩa vận hành:
    «Nhiễm lao tiềm ẩn (QuantiFERON-TB Gold Plus dương tính)». `_tu_kc` bỏ ngoặc để đơn vị/ghi chú không pha loãng
    tên; nhưng văn bản gọi kết cục bằng chính định nghĩa vận hành là ĐÃ nêu kết cục (CI #463, kịch bản lao tiềm ẩn:
    HL-02/HL-12 đỏ giả). Chỉ nhận bí danh ≥ 2 từ đặc trưng và đòi văn bản chứa ĐỦ mọi từ — chặt hơn ngưỡng 50 % của
    tên chính, để ghi chú trong ngoặc («kiểm duyệt khi tử vong/mất dấu») không thành xanh giả."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ra: List[set] = []
    for nd in re.findall(r"\(([^)]*)\)", khai_niem or ""):
        t = set(MT._tu(nd)) - _TU_CHUNG_KC
        if len(t) >= 2:
            ra.append(t)
    return ra


def _neu_bi_danh(van: str, khai_niem: str) -> bool:
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    tv = set(MT._tu(van))
    return any(t <= tv for t in _bi_danh_kc(khai_niem))


def _neu_khai_niem(van: str, khai_niem: str) -> bool:
    """Văn bản có nêu khái niệm kết cục không: ≥ 50 % từ đặc trưng của cả tên, HOẶC đủ từ CỐT LÕI sau khi gỡ khung
    đo/cửa sổ/phạm vi («thời gian đến», «đầu tiên», «trong thời gian theo dõi»…). Ca thật (CI #463, kịch bản sống còn):
    «Thời gian đến gãy xương đầu tiên» ↔ câu hỏi «nguy cơ tức thời gãy xương» — 2/7 từ, đỏ giả. Bộ gỡ khung dùng CHUNG
    với cổng G7 (`g7_quality_gate._co_nhac`, một nguồn sự thật), không chép lại."""
    import g7_quality_gate as G7Q  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    t = _tu_kc(khai_niem)
    if t and len(t & set(MT._tu(van))) / len(t) >= 0.5:
        return True
    if _neu_bi_danh(van, khai_niem):
        return True
    return G7Q._co_nhac(van, khai_niem)


def _cau(van: str) -> List[str]:
    return [c.strip() for c in re.split(r"(?<=[.!?;])\s+|\n+", van) if c.strip() and not c.lstrip().startswith("#")]


def _dung_cach_do(ctx: NguCanh, ma: str, ten: str, p: str, ly: str) -> Optional[KetQuaDo]:
    """Phần `p` mô tả ĐỦ các cách đo đã khai ở ma trận (phiếu/hồ sơ/xét nghiệm) — không thiếu nguồn dữ liệu đo nào."""
    nt = "hop_le_tin_cay"
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    cach = _cach_do_ma_tran(mt[0])
    if not cach:
        return _kq(ma, ten, p, nt, CHUA_DO, ly,
                   ["cột công cụ của ma trận không cho biết cách đo (phiếu/hồ sơ/xét nghiệm)"])
    rx = {m: r for m, _, _, r in _CACH_DO}
    thieu = [nhan for m, nhan in cach.items() if not rx[m].search(van)]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, [f"không nêu cách đo đã khai ở ma trận: {', '.join(thieu)}"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"nêu đủ {len(cach)} cách đo đã khai: {', '.join(cach.values())}"])


def _kc_co_nguon(ctx: NguCanh, ma: str, ten: str, p: str, ly: str, *, can_do_luong: bool = True
                 ) -> Optional[KetQuaDo]:
    """Phần `p` có ≥ 1 mệnh đề về khái niệm kết cục chính mang trích dẫn [n]; `can_do_luong` ⇒ mệnh đề đó phải nêu CÁCH
    ĐO/ĐỊNH NGHĨA (thang đo, tiêu chuẩn, ngưỡng…)."""
    import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    nt = "hop_le_tin_cay"
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    kc = _ket_cuc_chinh(mt[0])
    tu = set().union(*(_tu_kc(str(r.get("khai_niem") or "")) for r in kc)) if kc else set()
    if not tu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["ma trận chưa khai khái niệm kết cục chính"])
    nguong = min(2, len(tu))
    bi_danh = [t for r in kc for t in _bi_danh_kc(str(r.get("khai_niem") or ""))]
    dat = [c for c in _cau(van) if KDN._TRICH_DAN_RE.search(c) and (not can_do_luong or _DO_LUONG_RE.search(c))
           and (len(set(MT._tu(c)) & tu) >= nguong or any(t <= set(MT._tu(c)) for t in bi_danh))]
    if dat:
        return _kq(ma, ten, p, nt, XANH, ly, [f"{len(dat)} mệnh đề có nguồn, ví dụ: «{dat[0][:110]}»"])
    viec = "nêu cách đo/định nghĩa khái niệm kết cục chính" if can_do_luong else "nói về khái niệm kết cục chính"
    # §6.1: «không tìm thấy» mệnh đề không phải vi phạm tường minh — không có bước đã khoá nào cam kết câu này, và
    # phép khớp từ đặc trưng có thể trượt cách diễn đạt khác ⇒ ⚪ «chưa chứng minh được», không đỏ, không xanh.
    return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa chứng minh được: không tìm thấy mệnh đề {viec} kèm trích dẫn "
                                             f"(từ đặc trưng: {', '.join(sorted(tu)[:6])})"])


def tn_hl_01(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Mục tiêu đo bằng biến có thật, đúng kiểu — tập con luật HỢP LỆ của ma_tran_muc_tieu_bien (MT-03/06/07/08/10)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ma, ten, p, nt = "TN-HL-01", "Mục tiêu được vận hành hoá bằng biến có thật, đúng kiểu", "muctieu", "hop_le_tin_cay"
    ly = ("mỗi mục tiêu có dòng ma trận; biến có trong bộ biến/phái sinh và từ điển G5; kiểu khai khớp kiểu trường; "
          "phái sinh lấy từ biến có thật (COSMIN: đo đúng khái niệm)")
    if not ctx.van_phan(p).strip():
        return None
    k = MT.kiem(ctx.out_dir, ctx.study)
    if k.get("trang_thai") not in (MT.TRANG_THAI_DAT, MT.TRANG_THAI_CHUA_DAT):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{k.get('trang_thai')}: {k.get('tom_tat')}"])
    loi = [x for x in k.get("loi") or [] if x.get("ma") in ("MT-03", "MT-06", "MT-07", "MT-08", "MT-10")]
    if loi:
        return _kq(ma, ten, p, nt, DO, ly, [f"{x.get('ma')}: {x.get('noi_dung')}" for x in loi[:6]])
    return _kq(ma, ten, p, nt, XANH, ly, ["mọi mục tiêu có biến có thật, đúng kiểu (MT-03/06/07/08/10 không lỗi)"])


def tn_hl_02(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Câu hỏi nêu đúng khái niệm kết cục chính, và kết cục đó được vận hành hoá (công cụ + câu/mục + biến có thật)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ma, ten = "TN-HL-02", "Kết cục của câu hỏi được vận hành hoá (công cụ, câu hỏi, biến)"
    p, nt = "cauhoi", "hop_le_tin_cay"
    ly = "khái niệm kết cục của câu hỏi = kết cục chính của ma trận, đo bằng công cụ + câu/mục + biến có trong bộ biến"
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    dong, bo_bien, ps, _ = mt
    kc = _ket_cuc_chinh(dong)
    if not kc:
        return _kq(ma, ten, p, nt, DO, ly, ["ma trận không khai dòng kết cục chính (vai_tro = ket_cuc_chinh)"])
    co = {k.casefold() for k in bo_bien} | {k.casefold() for k in ps}
    chi: List[str] = []
    for r in kc:
        thieu = [c for c in ("cong_cu", "cau_hoi", "bien") if MT._trong(r.get(c))]
        if thieu:
            chi.append(f"kết cục chính «{r.get('khai_niem')}» thiếu cột: {', '.join(thieu)}")
        elif str(r.get("bien")).strip().casefold() not in co:
            chi.append(f"biến kết cục chính «{r.get('bien')}» không có trong bộ biến/phái sinh")
    khop = [r for r in kc if _neu_khai_niem(van, str(r.get("khai_niem") or ""))]
    if not khop:
        chi.append("câu hỏi không nêu khái niệm kết cục chính của ma trận: «"
                   + "; ".join(str(r.get("khai_niem")) for r in kc)[:120] + "»")
    if chi:
        return _kq(ma, ten, p, nt, DO, ly, chi)
    return _kq(ma, ten, p, nt, XANH, ly, [f"«{khop[0].get('khai_niem')}» ↔ biến {khop[0].get('bien')} · "
                                         f"{str(khop[0].get('cong_cu'))[:60]}"])


def tn_hl_03(ctx: NguCanh) -> Optional[KetQuaDo]:
    return _dung_cach_do(ctx, "TN-HL-03", "Tóm tắt nêu đúng nguồn dữ liệu đo đã khai", "tomtat",
                         "người đọc tóm tắt biết kết quả đo từ đâu (phiếu/hồ sơ/xét nghiệm) — khớp ma trận công cụ")


def tn_hl_04(ctx: NguCanh) -> Optional[KetQuaDo]:
    return _kc_co_nguon(ctx, "TN-HL-04", "Đặt vấn đề nói đúng khái niệm sẽ đo, có nguồn", "datvande",
                        "vấn đề được đặt ra là chính khái niệm kết cục chính của ma trận (đo đúng cái cần đo — COSMIN "
                        "construct validity), và mệnh đề về nó có trích dẫn", can_do_luong=False)


def tn_hl_05(ctx: NguCanh) -> Optional[KetQuaDo]:
    if not ctx.van_phan("tongquan").strip():
        return None
    chan = _chi_dinh_luong(ctx, "TN-HL-05", "Tổng quan có cách đo khái niệm kết cục chính, có nguồn", "tongquan", "")
    if chan:
        return chan
    return _kc_co_nguon(ctx, "TN-HL-05", "Tổng quan có cách đo khái niệm kết cục chính, có nguồn", "tongquan",
                        "tổng quan rà cách khái niệm kết cục đã được đo/định nghĩa ở y văn (COSMIN — chọn công cụ có "
                        "căn cứ)")


def tn_hl_06(ctx: NguCanh) -> Optional[KetQuaDo]:
    return _dung_cach_do(ctx, "TN-HL-06", "Thiết kế nêu đủ nguồn dữ liệu đo đã khai", "thietke",
                         "thiết kế xác định cách thu thập cho mọi biến đo (phiếu/hồ sơ/xét nghiệm) — khớp ma trận")


def tn_hl_07(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Tiêu chuẩn chọn/loại có định nghĩa vận hành: tiêu chí chẩn đoán có mã/tiêu chuẩn/ngưỡng; tuổi có con số."""
    ma, ten, p, nt = "TN-HL-07", "Tiêu chuẩn chọn/loại đo được (mã, tiêu chuẩn, ngưỡng)", "doituong", "hop_le_tin_cay"
    ly = "tiêu chuẩn chẩn đoán/tình trạng nêu cách xác định (ICD, tiêu chuẩn, xét nghiệm, hồ sơ); tuổi có ngưỡng số"
    if not ctx.van_phan(p).strip():
        return None
    if ctx.thiet_ke == "systematic_review":
        # Tiêu chuẩn chọn của tổng quan là tiêu chuẩn chọn NGHIÊN CỨU (PRISMA 2020 mục 5): «Báo cáo nhập viện vì suy
        # tim» là điều kiện về kết cục được báo cáo, không phải chẩn đoán của một người (CI #463 — đỏ giả).
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["tổng quan hệ thống: tiêu chuẩn chọn là của NGHIÊN CỨU (PRISMA 2020 "
                                                  "mục 5) — phép đo định nghĩa vận hành chẩn đoán dành cho người tham "
                                                  "gia; phép đo riêng cho tổng quan chưa xây"])
    if not ctx.md or not isinstance(ctx.phan_dong, list) or not isinstance(ctx.tieu_de_dong, list):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa tách được dòng của đề cương"])
    # Dòng tiêu chí của CƠ SỞ/CỤM (thử nghiệm cụm, đa trung tâm) không phải chẩn đoán của người tham gia: «Phòng khám
    # … có bác sĩ quản lý tăng huyết áp» (CI #463 — đỏ giả).
    dong = [d.strip() for d, k, t in zip(ctx.md.split("\n"), ctx.phan_dong, ctx.tieu_de_dong)
            if k == p and t and re.search(r"Tiêu chuẩn", t, re.IGNORECASE) and re.match(r"\s*[-*+]\s+\S", d)
            and not _DONG_CO_SO_RE.match(d)]
    if not dong:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["không nhận diện được dòng tiêu chuẩn chọn/loại dạng liệt kê"])
    loi = [d[:110] for d in dong if (_CHAN_DOAN_RE.search(d) and not _NEO_DO_RE.search(d))
           or (re.search(r"tuổi", d, re.IGNORECASE) and not re.search(r"\d", d))]
    if loi:
        return _kq(ma, ten, p, nt, DO, ly, [f"chưa vận hành hoá: «{x}»" for x in loi[:6]])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(dong)} tiêu chí, tiêu chí chẩn đoán/tuổi đều có mã/tiêu chuẩn/ngưỡng"])


def tn_hl_08(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Biến kết cục được ràng buộc khi nhập (miền giá trị/mã hoá/kiểm định kiểu) hoặc tính bằng công thức."""
    ma, ten, p, nt = "TN-HL-08", "Biến kết cục ràng buộc miền giá trị khi nhập", "quantri_dulieu", "hop_le_tin_cay"
    ly = ("dữ liệu kết cục ổn định nhờ ràng buộc khi nhập: trường lựa chọn có mã, ô số/ngày có kiểm định kiểu, hoặc "
          "biến phái sinh có công thức — không ô chữ tự do")
    if not ctx.van_phan(p).strip():
        return None
    chan = _chi_dinh_luong(ctx, ma, ten, p, ly)
    if chan:
        return chan
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    dong, bo_bien, ps, _ = mt
    bb = {k.casefold(): v for k, v in bo_bien.items()}
    pss = {k.casefold(): v for k, v in ps.items()}
    kc = sorted({str(r.get("bien")).strip() for r in dong
                 if str(r.get("vai_tro") or "").startswith("ket_cuc") and str(r.get("bien") or "").strip()})
    if not kc:
        return _kq(ma, ten, p, nt, DO, ly, ["ma trận không khai biến kết cục"])
    chi: List[str] = []
    for b in kc:
        r = bb.get(b.casefold())
        if r is not None:
            ft = str(r.get("Field Type") or "").strip().lower()
            kd = str(r.get("Text Validation Type OR Show Slider Number") or "").strip()
            if ft not in _TRUONG_RANG_BUOC and not (ft == "text" and kd):
                chi.append(f"«{b}»: trường {ft or '?'} không ràng buộc")
        elif b.casefold() in pss:
            if not str(pss[b.casefold()].get("cong_thuc") or "").strip():
                chi.append(f"«{b}»: biến phái sinh chưa có công thức")
        else:
            chi.append(f"«{b}»: không có trong bộ biến/phái sinh")
    if chi:
        return _kq(ma, ten, p, nt, DO, ly, chi[:8])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(kc)} biến kết cục đều ràng buộc khi nhập hoặc tính bằng công thức"])


def tn_hl_09(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Kết quả dự kiến báo chất lượng đo trên chính mẫu: dữ liệu thiếu theo biến (mọi cách đo); hệ số tin cậy khi đo
    bằng thang đo (cột công cụ nói thang đo, hoặc kế hoạch phân tích đã định tính hệ số tin cậy/phân tích nhân tố)."""
    ma, ten = "TN-HL-09", "Kết quả dự kiến báo chất lượng đo (dữ liệu thiếu, hệ số tin cậy thang đo)"
    p, nt = "dukien_ketqua", "hop_le_tin_cay"
    ly = ("trình bày chất lượng đo trên chính mẫu: số/tỷ lệ thiếu theo biến (STROBE 14b; CONSORT), hệ số tin cậy cho "
          "thang đo mà kế hoạch phân tích đã định (COSMIN) — phân tích đã định thì phải có khung bảng")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    chan = _chi_dinh_luong(ctx, ma, ten, p, ly)
    if chan:
        return chan
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    cach = _cach_do_ma_tran(mt[0])
    if not cach:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["cột công cụ của ma trận không cho biết cách đo"])
    # §6.1 (ranh giới đỏ/⚪ — 01/12/2026): ĐỎ chỉ khi bản nộp BỎ một cam kết của bước đã khoá — kế hoạch phân tích
    # hoặc ma trận (G3/G4) đã định hệ số tin cậy cho thang đo mà kết quả dự kiến không có khung báo. Khung báo dữ liệu
    # thiếu theo biến không do bước khoá nào cam kết ⇒ vắng là ⚪ «chưa chứng minh được».
    lech_khoa: List[str] = []
    vang: List[str] = []
    if not _BAO_THIEU_RE.search(van):
        vang.append("số/tỷ lệ dữ liệu thiếu theo biến")
    if "khao_sat" in cach:
        cc = " ".join(str(r.get("cong_cu") or "") for r in mt[0])
        sap = ctx.van_phan("sap")
        if (_THANG_DO_RE.search(cc) or _BAO_TIN_CAY_THANG_RE.search(sap)) and not _BAO_TIN_CAY_THANG_RE.search(van):
            lech_khoa.append("hệ số tin cậy của thang đo (kế hoạch phân tích/thang đo đã định, chưa có khung bảng)")
    if lech_khoa:
        return _kq(ma, ten, p, nt, DO, ly, [f"chưa dự kiến báo: {'; '.join(lech_khoa + vang)}"])
    if vang:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa chứng minh được — chưa thấy khung báo: {'; '.join(vang)}"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"có khung báo chất lượng đo cho {', '.join(cach.values())}"])


def _o_bang(dong: str) -> List[str]:
    return [o.strip() for o in dong.strip().strip("|").split("|")]


def _don_vi_sai_lech(van: str) -> List[Tuple[str, bool]]:
    """(mô tả, có biện pháp) cho từng sai lệch đo lường/thông tin được nêu — đọc theo CẤU TRÚC.

    Bảng: mỗi DÒNG nêu sai lệch là một đơn vị; có biện pháp ⇔ ô ở cột tiêu đề «Biện pháp/kiểm soát/khống chế…» có nội
    dung (khớp chữ ở dòng khác của bảng KHÔNG tính). Bảng không có cột biện pháp ⇒ chính dòng đó phải nêu biện pháp.
    Văn xuôi: mỗi đoạn là một đơn vị, biện pháp nêu trong cùng đoạn. Dòng TIÊU ĐỀ không thuộc đơn vị nào (01/12/2026):
    tiêu đề «Sai số và biện pháp khống chế» dính liền đoạn văn từng làm chữ «khống chế» của tiêu đề tính là
    biện pháp."""
    ra: List[Tuple[str, bool]] = []
    for khoi in re.split(r"\n\s*\n", van):
        dong = [d for d in khoi.split("\n") if d.strip() and not _DE_MUC_RE.match(d)]
        if not dong:
            continue
        if all(d.lstrip().startswith("|") for d in dong):
            tieu_de = _o_bang(dong[0])
            cot = next((i for i, o in enumerate(tieu_de) if _COT_BIEN_PHAP_RE.search(o)), None)
            for d in dong[1:]:
                if re.fullmatch(r"\s*\|?[\s:|-]*", d) or not _BIEN_CO_DO_RE.search(d):
                    continue
                o = _o_bang(d)
                if cot is not None:
                    bp = o[cot] if cot < len(o) else ""
                    co = len(bp) >= 8 and not re.search(r"\[CẦN|^(?:—|–|-|chưa|không)\W*$", bp, re.IGNORECASE)
                else:
                    co = bool(_KIEM_SOAT_RE.search(d))
                ra.append((o[0][:90], co))
        else:
            van_khoi = "\n".join(dong)
            if _BIEN_CO_DO_RE.search(van_khoi):
                ra.append((van_khoi.strip()[:90].replace("\n", " "), bool(_KIEM_SOAT_RE.search(van_khoi))))
    return ra


def tn_hl_10(ctx: NguCanh) -> Optional[KetQuaDo]:
    """MỌI sai lệch đo lường/thông tin được nêu đều có biện pháp kiểm soát (đọc theo dòng bảng/đoạn văn)."""
    ma, ten, p, nt = "TN-HL-10", "Sai lệch đo lường được nhận diện và kiểm soát", "sailech", "hop_le_tin_cay"
    ly = ("sai lệch thông tin/đo lường (nhớ lại, mong đợi xã hội, phân loại sai) nào được nêu cũng có biện pháp kiểm "
          "soát — ở cột biện pháp của đúng dòng bảng, hoặc trong cùng đoạn văn")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    dv = _don_vi_sai_lech(van)
    if not dv:
        # §6.1: vắng ⇒ ⚪. Sai lệch ĐÃ CHỐT ở G1 mà bản nộp bỏ thì TN-TL-05 đỏ; ở đây không có vị trí nào sai để chỉ ra
        # (CI #463: tổng quan, thử nghiệm cụm — đỏ giả).
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được: phần sai lệch chưa nhận diện sai lệch đo "
                                                  "lường/thông tin nào"])
    thieu = [m for m, co in dv if not co]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, [f"«{m}» không có biện pháp kiểm soát" for m in thieu[:6]])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(dv)} sai lệch đo lường/thông tin đều có biện pháp kiểm soát, ví dụ "
                                         f"«{dv[0][0][:60]}»"])


def tn_hl_11(ctx: NguCanh) -> Optional[KetQuaDo]:
    if not ctx.van_phan("daoduc").strip():
        return None
    if ctx.thiet_ke == "systematic_review":  # không có người tham gia để mô tả cách đo
        return _chi_dinh_luong(ctx, "TN-HL-11", "Hồ sơ đạo đức mô tả đúng cách đo đã khai", "daoduc", "")
    return _dung_cach_do(ctx, "TN-HL-11", "Hồ sơ đạo đức mô tả đúng cách đo đã khai", "daoduc",
                         "Hội đồng Đạo đức và người tham gia được biết đúng cách đo thật (phiếu/hồ sơ/xét nghiệm) — "
                         "chấp thuận không hợp lệ cho phép đo không được mô tả")


def tn_hl_12(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Bản đăng ký (WHO TRDS mục 19) khai kết cục chính đúng biến của ma trận, có mô tả cách đo."""
    ma, ten, p, nt = "TN-HL-12", "Kết cục chính đăng ký công khai đúng biến và cách đo", "phobien", "hop_le_tin_cay"
    ly = "WHO TRDS v1.3.1 mục 19: kết cục chính đăng ký = biến kết cục chính của ma trận, kèm cách đo (measure)"
    if not ctx.van_phan(p).strip():
        return None
    chan = _chi_dinh_luong(ctx, ma, ten, p, ly)
    if chan:
        return chan
    tep = ctx.out_dir / f"G2_REGISTRATION_DRAFT_{ctx.study}.json"
    reg = _doc_json(tep)
    muc = reg.get("items")
    ds = muc if isinstance(muc, list) else list(muc.values()) if isinstance(muc, dict) else []
    m19 = next((x for x in ds if isinstance(x, dict) and str(x.get("number")) == "19"), None)
    if not m19:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa có mục 19 trong {tep.name}"])
    mt = _ma_tran_hl(ctx)
    loi = _loi_ma_tran(mt)
    if loi:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [loi])
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    dong, bo_bien, _, _ = mt
    v = m19.get("value")
    ten_dk = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    do = str(v.get("measure") or "") if isinstance(v, dict) else ""
    kc = _ket_cuc_chinh(dong)
    # 01/12/2026: bản đăng ký công khai gọi kết cục bằng TÊN KHÁI NIỆM («Tuân thủ điều trị thuốc hạ áp»), không bằng mã
    # biến nội bộ (diem_tt) — khớp khái niệm theo cùng từ đặc trưng HL-04/05, thiếu tối đa một từ khi có ≥ 3 từ
    tu = set().union(*(_tu_kc(str(r.get("khai_niem") or "")) for r in kc)) if kc else set()
    can_tu = len(tu) if len(tu) <= 2 else len(tu) - 1
    khop_kn = (bool(tu) and len(set(MT._tu(ten_dk)) & tu) >= can_tu) or any(
        _neu_bi_danh(ten_dk, str(r.get("khai_niem") or "")) for r in kc)
    ten_bien = set()
    for r in kc:
        b = str(r.get("bien") or "").strip()
        if b:
            ten_bien.add(b)
            spss = MT._ten_spss(bo_bien.get(b) or {})
            if spss:
                ten_bien.add(spss)
    chi: List[str] = []
    if not kc:
        chi.append("ma trận không khai kết cục chính để đối chiếu")
    elif not khop_kn and not any(re.search(rf"(?<![A-Za-z0-9_]){re.escape(b)}(?![A-Za-z0-9_])", ten_dk, re.IGNORECASE)
                                 for b in ten_bien):
        chi.append(f"mục 19 không nêu kết cục chính (biến {', '.join(sorted(ten_bien))}; từ đặc trưng "
                   f"{', '.join(sorted(tu)[:6])})")
    if chi:  # mục 19 có nội dung nhưng nêu kết cục KHÁC kết cục chính đã khoá — vị trí sai chỉ ra được
        them = [] if do.strip() else ["mục 19 không có mô tả cách đo (measure)"]
        return _kq(ma, ten, p, nt, DO, ly, chi + them)
    if not do.strip():  # §6.1: vắng mô tả cách đo ⇒ ⚪, không đỏ
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được: mục 19 chưa có mô tả cách đo (measure)"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"mục 19 nêu kết cục chính ({', '.join(sorted(ten_bien))}) kèm cách đo: "
                                         f"«{do[:80]}»"])


def tn_hl_13(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Tiến độ có bước thử công cụ/tập huấn người thu thập TRƯỚC thu thập chính thức."""
    ma, ten, p, nt = "TN-HL-13", "Tiến độ có bước thử công cụ/tập huấn trước thu thập", "tiendo", "hop_le_tin_cay"
    ly = "độ tin cậy của phép đo được bảo đảm trước khi đo thật: thử công cụ (pilot/trích thử) hoặc tập huấn chuẩn hoá"
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    m = _THU_CONG_CU_RE.search(van)
    if not m:  # §6.1: vắng ⇒ ⚪ (không bước khoá nào cam kết mốc này trong tiến độ)
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được: tiến độ chưa có bước thử công cụ hay tập huấn "
                                                  "người thu thập"])
    trich = re.sub(r"\s+", " ", van[max(0, m.start() - 50):m.end() + 60]).strip()
    return _kq(ma, ten, p, nt, XANH, ly, [f"«…{trich}…»"])


def tn_hl_14(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Nguồn định nghĩa/kiểm định công cụ đo (phần công cụ + biến số) có mục tra được trong danh mục TLTK."""
    ma, ten, p, nt = "TN-HL-14", "Nguồn kiểm định công cụ/định nghĩa đo có trong danh mục, tra lại được", "tltk", \
        "hop_le_tin_cay"
    ly = ("COSMIN I3: công cụ/định nghĩa đo phải dẫn nguồn phát triển/kiểm định; nguồn đó là mục có định vị (PMID/DOI/"
          "URL/văn bản quy phạm) trong danh mục tài liệu tham khảo")
    if not ctx.van_phan(p).strip():
        return None
    chan = _chi_dinh_luong(ctx, ma, ten, p, ly)
    if chan:
        return chan
    muc: Dict[int, str] = {}
    for d in ctx.van_phan("tltk").split("\n"):
        mm = _MUC_TLTK_RE.match(d)
        if mm:
            muc.setdefault(int(mm.group(1) or mm.group(2)), mm.group(3))
    if not muc:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nhận diện được danh mục tài liệu đánh số"])
    cau_do = [c for c in _cau(ctx.van_phan("congcu", "bienso")) if _DO_LUONG_RE.search(c)]
    cau = [c for c in cau_do if _SO_TRICH_RE.search(c)]
    # Viện dẫn chuẩn/công cụ NGOÀI (bỏ dẫn chiếu nội bộ — cùng `_vien_dan_ngoai` với TN-TT-05) mà mệnh đề không mang
    # định vị nào TẠI CHỖ ⇒ vị trí sai chỉ ra được ⇒ đỏ. Ca thật CI #463: «… theo hướng dẫn ACC/AHA 2017 (Whelton 2018,
    # PMID 29133356)» mang PMID tại chỗ mà bị báo «không dẫn nguồn» — đỏ giả.
    ngoai = [c for c in cau_do if _vien_dan_ngoai(c)]
    khong_nguon = [c for c in ngoai if not _SO_TRICH_RE.search(c) and not _DINH_VI_TAI_CHO_RE.search(c)
                   and not _CO_NGUON_DONG_RE.search(c)]
    loi_ngoai = [f"viện dẫn chuẩn/công cụ bên ngoài mà không dẫn nguồn: «{c[:100]}»" for c in khong_nguon[:4]]
    if not cau:
        # 01/12/2026: chỉ đòi nguồn khi CÓ thứ cần nguồn — bộ câu hỏi/thang đo (COSMIN), hoặc câu viện dẫn chuẩn/công cụ
        # bên ngoài. Đo bằng hồ sơ/xét nghiệm theo định nghĩa vận hành riêng (nhập viện đối chiếu giấy ra viện) không
        # có công cụ nào để dẫn nguồn kiểm định ⇒ không áp dụng, nêu lý do (trước đó đỏ giả ở đề tài dự báo).
        mt = _ma_tran_hl(ctx)
        cach = {} if _loi_ma_tran(mt) else _cach_do_ma_tran(mt[0])
        if loi_ngoai:
            return _kq(ma, ten, p, nt, DO, ly, loi_ngoai)
        if ngoai:  # mọi viện dẫn có định vị tại chỗ nhưng chưa thành mục đánh số của danh mục
            return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa chứng minh được: {len(ngoai)} mệnh đề viện dẫn chuẩn ngoài "
                                                      f"có định vị tại chỗ nhưng chưa thành mục đánh số của danh mục, "
                                                      f"ví dụ «{ngoai[0][:90]}»"])
        if "khao_sat" in cach:  # §6.1: vắng nguồn ⇒ ⚪, không đỏ
            return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được: đo bằng bộ câu hỏi/thang đo nhưng phần "
                                                      "công cụ/biến số chưa dẫn nguồn phát triển/kiểm định"])
        if not cach:
            return _kq(ma, ten, p, nt, CHUA_DO, ly, ["cột công cụ của ma trận không cho biết cách đo — chưa biết có "
                                                     "công cụ cần nguồn kiểm định hay không"])
        return _kq(ma, ten, p, nt, KAD, ly, [f"đo bằng {', '.join(cach.values())} theo định nghĩa vận hành của đề "
                                             "cương — không dùng bộ câu hỏi/thang đo hay chuẩn bên ngoài cần dẫn "
                                             "nguồn kiểm định"])
    so = sorted({n for c in cau for n in _so_trich(c)})
    vang = [n for n in so if n not in muc]
    khong_dv = [n for n in so if n in muc and not _DINH_VI_RE.search(muc[n])]
    chi = ([f"trích [{n}] nhưng danh mục không có mục {n}" for n in vang[:5]]
           + [f"mục {n} không có định vị: «{muc[n][:80]}»" for n in khong_dv[:5]] + loi_ngoai)
    if chi:
        return _kq(ma, ten, p, nt, DO, ly, chi)
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(so)} nguồn đo lường được trích ({len(cau)} mệnh đề) đều tra được"])


# ═════════════════════════════════ K. ĐỢT 2b PHỦ Ô TRỐNG (01/12/2026) ═════════════════════════════════
# Đo sống 01/12/2026 sau đợt 2: C1a còn 22 ô, BTM còn 24 ô KHÔNG có phép đo nào. Mỗi phép đo dưới đây có định nghĩa vận
# hành rõ và đọc dữ kiện đã có (văn bản theo phần, gate_params G0/G1, sổ kiểm nội dung trích dẫn). Luật chung theo
# tiền lệ TN-DD-07: cam kết VẮNG trong văn bản ⇒ ⚪ «chưa chứng minh được» (vắng không phải lỗi theo mọi chuẩn);
# ĐỎ chỉ khi có vi phạm tường minh — mâu thuẫn với dữ kiện đã chốt, thiếu yếu tố bắt buộc, hoặc khẳng định không
# được nguồn ủng hộ.
# Bốn ô «khoa học» của phương pháp (biến số, công cụ, quản trị dữ liệu, sai lệch) đo bằng phân xử Hội đồng Khoa học mục
# phiếu 2 (`ANH_XA_HDKH`) — đúng cách đo đã định nghĩa cho nguyên tắc Tính khoa học.
# Dòng «Nhãn: ………» / «Nhãn: [CẦN …]» chỉ là chỗ trống chờ điền — nhãn không phải lời khai (một dòng «Giá trị khoa học
# và xã hội: ………» đủ làm TN-KH-03 xanh). Bỏ các dòng đó trước khi dò cam kết. Dòng nhãn KHÔNG có ký hiệu chỗ trống
# («**Tiêu chuẩn lựa chọn:**» mở đầu danh sách ở dòng sau) được GIỮ — xoá nó làm TN-TL-04 đỏ oan.
_NHAN_TRONG_RE = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?(?:\*\*)?[^:\n|]{1,90}:(?:\*\*)?[ \t]*"
                            r"(?:…+|\.{3,}|\[(?:CẦN|DỰ THẢO)[^\]\n]*\])[ \t]*\.?[ \t]*$", re.MULTILINE)


def _bo_nhan_trong(van: str) -> str:
    """Văn bản bỏ các dòng chỉ có nhãn và chỗ trống chờ điền."""
    return _NHAN_TRONG_RE.sub("", van)


def _van_tru_tltk(ctx: NguCanh) -> str:
    """Văn bản đề cương trừ danh mục tài liệu tham khảo (tên bài trong danh mục không phải cam kết của đề tài)."""
    return _bo_nhan_trong(ctx.van_phan(*[p for p in PHAN if p != "tltk"]))


def chuan_thay_theo_bien_the(gp: Optional[Dict[str, Any]]) -> Dict[str, str]:
    """Token chuẩn chính → token chuẩn của biến thể THAY nó (11/12/2026, YC-06). Tổng quan phạm vi chạy trên mã
    chuỗi sr_ma nhưng báo cáo theo PRISMA-ScR 2018, không theo PRISMA 2020 (Tricco 2018, PMID 30178033) — cùng bảng
    thay mà K18 dùng (`tieu_chi_ban_thao.THAY_BAI_BAO_BOI_BIEN_THE`), để đề cương và bản thảo không đòi hai chuẩn khác
    nhau. Không khai biến thể hoặc biến thể không thay chuẩn ⇒ {} (đòi chuẩn chính như trước)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415 — nạp trễ, tránh vòng nạp
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    ra: Dict[str, str] = {}
    for ten, _trich, _pmid in BTTK.tra({"gate_params": gp or {}}).get("chuan_bao_cao", ()):
        moi = S.chuan_trong_dong(ten)[:1]
        for goc in TB.THAY_BAI_BAO_BOI_BIEN_THE.get(ten, ()):
            for t in S.chuan_trong_dong(goc)[:1]:
                if moi:
                    ra[t] = moi[0]
    return ra


def tn_kh_01(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Đề cương gọi tên chuẩn báo cáo CỦA ĐỀ TÀI (chính theo thiết kế + mở rộng PI đã khai) cho việc công bố kết quả."""
    ma, ten, p, nt = "TN-KH-01", "Kết quả sẽ báo cáo theo đúng chuẩn báo cáo của đề tài", "phobien", "khoa_hoc"
    ly = ("công bố đầy đủ, chính xác theo chuẩn báo cáo của thiết kế (Helsinki §36; mạng EQUATOR): chuẩn chính theo "
          "thiết kế và chuẩn mở rộng PI đã khai ở G1.reporting_extensions (skill_standards.chuan_bao_cao_de_tai)")
    if ctx.md is None:
        return None
    cb = S.chuan_bao_cao_de_tai(ctx.thiet_ke_tho or None, ctx.gp.get("G1"))
    if not cb["chinh"]:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"thiết kế «{ctx.thiet_ke_tho or 'chưa chốt'}» chưa có chuẩn báo cáo "
                                                  "chính trong bản đồ thiết kế"])
    co: set = set()
    for d in _van_tru_tltk(ctx).split("\n"):
        co.update(S.chuan_trong_dong(d))
    thay = chuan_thay_theo_bien_the(ctx.gp)
    can = [thay.get(c, c) for c in cb["chinh"]] + (list(cb["mo_rong"]) if cb["pi_khai"] else [])
    thieu = [c for c in can if c not in co]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, [f"đề cương không gọi tên chuẩn báo cáo {', '.join(thieu)} của đề tài "
                                             f"(cần: {', '.join(can)})"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"đề cương gọi tên {', '.join(can)}"])


# Họ từ khoá nhận diện thiết kế (theo mã canonical) — dùng trên DÒNG khai thiết kế của tóm tắt.
_HO_THIET_KE: Dict[str, str] = {
    "cross_sectional": r"cắt ngang",
    "cohort": r"thuần tập|đoàn hệ",
    "case_control": r"bệnh\s*[–-]?\s*chứng",
    "rct": r"thử nghiệm[^.|\n]{0,40}ngẫu nhiên|ngẫu nhiên có đối chứng",
    "diagnostic": r"chính xác[^.|\n]{0,25}chẩn đoán|giá trị chẩn đoán",
    "prediction": r"mô hình (?:dự báo|tiên lượng)|dự báo nguy cơ",
    "systematic_review": r"tổng quan hệ thống|phân tích gộp",
    "qualitative": r"định tính",
}
_DONG_THIET_KE_RE = re.compile(r"^\|\s*(?:\*\*)?(?:Thiết kế|Loại hình nghiên cứu)[^|]*\|\s*([^|]+)\|",
                               re.IGNORECASE | re.MULTILINE)


def tn_kh_02(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Tóm tắt nêu đúng thiết kế đã chốt ở G1 (đọc dòng «Thiết kế/Loại hình nghiên cứu»; không có dòng thì cả phần)."""
    ma, ten, p, nt = "TN-KH-02", "Tóm tắt nêu đúng thiết kế đã chốt", "tomtat", "khoa_hoc"
    ly = ("tóm tắt là phần người duyệt đọc trước: thiết kế trình bày ở đó phải là thiết kế đã chốt ở G1 — thiết kế hợp "
          "câu hỏi chỉ có giá trị khi được trình đúng")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    mau = _HO_THIET_KE.get(ctx.thiet_ke)
    if not mau:
        tk = ctx.thiet_ke or ctx.thiet_ke_tho or "chưa chốt"
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa có từ khoá nhận diện thiết kế «{tk}»"])
    dong = [m.group(1).strip() for m in _DONG_THIET_KE_RE.finditer(van)]
    if any(re.search(mau, x, re.IGNORECASE) for x in (dong or [van])):
        return _kq(ma, ten, p, nt, XANH, ly,
                   [f"tóm tắt nêu: «{dong[0][:90]}»" if dong else "tóm tắt nêu đúng thiết kế"])
    khac = sorted(k for k, m in _HO_THIET_KE.items()
                  if k != ctx.thiet_ke and any(re.search(m, x, re.IGNORECASE) for x in dong))
    if khac:
        return _kq(ma, ten, p, nt, DO, ly, [f"dòng thiết kế của tóm tắt «{dong[0][:90]}» thuộc {', '.join(khac)}, khác "
                                             f"thiết kế đã chốt «{ctx.thiet_ke}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["tóm tắt chưa nêu thiết kế nhận diện được — chưa chứng minh được"])


_PHIEN_BAN_RE = re.compile(r"(?:^|\|)\s*(?:\*\*)?Phiên bản(?: đề cương)?(?:\*\*)?\s*(?::\s*(?:\*\*)?|\|)\s*"
                           r"(?:v(?:ersion)?\.?\s*)?(\d+(?:\.\d+)*)", re.IGNORECASE | re.MULTILINE)


def _chuan_pb(v: str) -> str:
    """«1.0» ≡ «1» ≡ «1.0.0»: bỏ các đuôi «.0»."""
    s = str(v).strip().lstrip("vV").strip()
    while s.endswith(".0"):
        s = s[:-2]
    return s


def tn_tl_03(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-TL-03", "Đề cương mang định danh phiên bản khớp bản đã chốt", "tomtat", "tai_lap"
    ly = ("mỗi bản đề cương mang định danh phiên bản để người khác biết đang làm lại theo bản nào và mọi sửa đổi "
          "truy vết được (SPIRIT 2025 mục 2; ICH E6(R3) hồ sơ thiết yếu)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    pb = sorted({_chuan_pb(m.group(1)) for m in _PHIEN_BAN_RE.finditer(van)})
    g1 = str(ctx.gp.get("G1", {}).get("protocol_version") or "").strip()
    if not pb:
        # §6.1: chỉ ĐỎ khi bước đã khoá đã chốt phiên bản (G1.protocol_version) mà bản nộp bỏ nó; còn lại ⇒ ⚪.
        if g1 and not _PLACEHOLDER.search(g1):
            return _kq(ma, ten, p, nt, DO, ly, [f"G1 đã chốt phiên bản {g1} nhưng trang bìa/tóm tắt không có định "
                                                 "danh phiên bản đề cương"])
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được: trang bìa/tóm tắt chưa có định danh phiên bản "
                                                  "đề cương (G1 chưa chốt protocol_version)"])
    if len(pb) > 1:
        return _kq(ma, ten, p, nt, DO, ly, [f"nhiều định danh phiên bản khác nhau trong cùng bản: {', '.join(pb)}"])
    if g1 and not _PLACEHOLDER.search(g1) and _chuan_pb(g1) != pb[0]:
        return _kq(ma, ten, p, nt, DO, ly, [f"đề cương ghi phiên bản {pb[0]}, G1.protocol_version = {g1}"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"phiên bản {pb[0]}" + (" = G1.protocol_version" if g1 else
                                                                  " (G1 chưa khai protocol_version)")])


def _chuan_cau(s: Any) -> str:
    t = re.sub(r"[^\w\s]", " ", _nfc(s).casefold())
    return " ".join(t.split())


def tn_tt_04(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-TT-04", "Câu hỏi nghiên cứu trình Hội đồng là câu đã chốt", "cauhoi", "trung_thuc"
    ly = ("câu hỏi trong đề cương phải đúng câu đã chốt ở G1 — đổi câu hỏi ngoài kiểm soát thay đổi là khai không "
          "trung thực về điều nghiên cứu trả lời (Singapore: trung thực)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    cq = ctx.gp.get("G1", {}).get("research_question")
    if _trong(cq):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G1.research_question chưa chốt — chưa đối chiếu được"])
    a, b = _chuan_cau(cq), _chuan_cau(van)
    if a and a in b:
        return _kq(ma, ten, p, nt, XANH, ly, ["câu hỏi đã chốt có nguyên văn trong phần câu hỏi"])
    ta, tb = set(a.split()), set(b.split())
    ty = len(ta & tb) / len(ta) if ta else 0.0
    if ty >= 0.85:
        return _kq(ma, ten, p, nt, XANH, ly, [f"khớp {ty:.0%} từ của câu đã chốt (khác cách viết)"])
    return _kq(ma, ten, p, nt, DO, ly, [f"chỉ {ty:.0%} từ của câu hỏi đã chốt (G1.research_question) có trong phần câu "
                                         f"hỏi: «{_nfc(cq)[:110]}»"])


_GIA_THUYET_RE = re.compile(r"H\s*[₀0]|giả thuyết (?:không|H0)", re.IGNORECASE)
_GIA_THUYET_DOI_RE = re.compile(r"H\s*[₁1]|giả thuyết (?:đối|thay thế|H1)", re.IGNORECASE)
_KHONG_KIEM_DINH_RE = re.compile(r"không (?:đặt|kiểm định|có) giả thuyết|không kiểm định giả thuyết", re.IGNORECASE)


def tn_tl_09(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Giả thuyết định trước tường minh: H0/H1 khi có kiểm định, hoặc tuyên bố rõ đề tài mô tả không kiểm định."""
    ma, ten, p, nt = "TN-TL-09", "Giả thuyết kiểm định nêu tường minh (H0/H1) hoặc nêu rõ không kiểm định", "cauhoi", \
        "tai_lap"
    ly = ("người khác chỉ kiểm định lại được giả thuyết đã nêu tường minh trước dữ liệu (TOP 2025 — đăng ký giả "
          "thuyết; ICH E9)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    co0, co1 = bool(_GIA_THUYET_RE.search(van)), bool(_GIA_THUYET_DOI_RE.search(van))
    if co0 and co1:
        return _kq(ma, ten, p, nt, XANH, ly, ["nêu cả H0 và H1"])
    h1 = not _trong(ctx.gp.get("G0", {}).get("hypothesis_h1"))
    # Loại giả thuyết: G3 ghim (gate_params) hoặc checkpoint G3 — cùng nguồn bộ sinh đề cương dùng.
    loai = str(ctx.gp.get("G3", {}).get("hypothesis_type")
               or _doc_json(ctx.out_dir / "G3_checkpoint.json").get("hypothesis_type") or "")
    if _KHONG_KIEM_DINH_RE.search(van):
        if not h1 or loai.startswith("descriptive"):
            return _kq(ma, ten, p, nt, XANH, ly, ["nêu rõ đề tài không kiểm định giả thuyết"])
        # Không chắc bên nào đúng (G3 có thể chỉ tính cỡ mẫu cho phép so sánh) ⇒ ⚪ kèm lý do, không đoán đỏ.
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"đề cương nói không kiểm định nhưng G3 khai «{loai or '?'}» và G0 có "
                                                  "H1 — chưa đối chiếu được"])
    if h1:
        thieu = [t for t, c in (("H0", co0), ("H1", co1)) if not c]
        ds = ", ".join(thieu)
        return _kq(ma, ten, p, nt, DO, ly, [f"G0 đã chốt giả thuyết kiểm định nhưng phần câu hỏi thiếu {ds} "
                                             "và không tuyên bố không kiểm định"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu giả thuyết kiểm định hay tuyên bố không kiểm định"])


_CHON_KHACH_QUAN_RE = re.compile(r"ngẫu nhiên|chọn mẫu hệ thống|hệ thống (?:phân tầng|có khoảng cách)|khoảng cách mẫu|"
                                 r"liên tiếp|chọn (?:mẫu )?toàn bộ|lấy toàn bộ|tất cả (?:người|hồ sơ|bệnh nhân)|"
                                 r"mọi (?:người|hồ sơ)[^.\n]{0,40}(?:đủ|thoả|thỏa) (?:tiêu chuẩn|điều kiện)",
                                 re.IGNORECASE)
_CHON_CHU_QUAN_RE = re.compile(r"thuận tiện|tiện lợi", re.IGNORECASE)
_SANG_LOC_DOC_LAP_RE = re.compile(r"hai (?:người|nghiên cứu viên|thành viên)[^.\n]{0,80}độc lập|"
                                  r"độc lập[^.\n]{0,80}hai (?:người|nghiên cứu viên|thành viên)", re.IGNORECASE)


def tn_kq_11(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten = "TN-KQ-11", "Đưa đối tượng vào mẫu không theo lựa chọn của người thu thập"
    p, nt = "doituong", "khach_quan"
    ly = ("chọn mẫu xác suất/liên tiếp/toàn bộ — hoặc sàng lọc độc lập hai người ở tổng quan hệ thống — để người thu "
          "thập không tự chọn ai vào mẫu (sai lệch chọn; Singapore: khách quan)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    if ctx.thiet_ke == "qualitative":
        return _kq(ma, ten, p, nt, KAD, ly, ["nghiên cứu định tính chọn mẫu có chủ đích theo thiết kế"])
    if ctx.thiet_ke == "systematic_review":
        m = _SANG_LOC_DOC_LAP_RE.search(van + "\n" + ctx.van_phan("congcu"))
        if m:
            return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)[:90]}»"])
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu sàng lọc độc lập hai người — chưa chứng minh được"])
    m = _CHON_KHACH_QUAN_RE.search(van)
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)}»"])
    if _CHON_CHU_QUAN_RE.search(van):
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chọn mẫu thuận tiện — người thu thập quyết định ai vào mẫu; chưa "
                                                  "chứng minh khách quan"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["phần đối tượng chưa nêu cách đưa người vào mẫu"])


_TC_CHON_RE = re.compile(r"tiêu (?:chuẩn|chí) (?:lựa )?chọn|tiêu chuẩn đưa vào|đủ điều kiện", re.IGNORECASE)
_TC_LOAI_RE = re.compile(r"tiêu (?:chuẩn|chí) loại|loại trừ|loại khỏi", re.IGNORECASE)
_CACH_CHON_RE = re.compile(r"chọn mẫu|cách chọn|kỹ thuật chọn|tuyển (?:chọn|mẫu|người)|khung mẫu", re.IGNORECASE)
_BOI_CANH_RE = re.compile(r"địa điểm|bối cảnh|tại (?:Khoa|Bệnh viện|Trung tâm|Phòng khám|các cơ sở)|cơ sở dữ liệu",
                          re.IGNORECASE)
_THOI_GIAN_RE = re.compile(r"thời gian (?:nghiên cứu|thu thập|tìm kiếm)|\b\d{1,2}/(?:19|20)\d{2}\b|"
                           r"(?:từ|trong) (?:năm|tháng) |năm (?:19|20)\d{2}|đến (?:ngày|tháng|nay)", re.IGNORECASE)


def tn_tl_04(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Đủ yếu tố để người khác chọn lại đúng quần thể: tiêu chuẩn chọn, loại, cách chọn mẫu, bối cảnh, thời gian."""
    ma, ten, p, nt = "TN-TL-04", "Đủ yếu tố để chọn lại đúng quần thể", "doituong", "tai_lap"
    ly = ("người khác chỉ chọn lại đúng quần thể khi có tiêu chuẩn chọn, tiêu chuẩn loại, cách chọn mẫu, bối cảnh và "
          "thời gian (STROBE 5–6; SPIRIT 2025 mục 9–10; TOP 2025)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    rong = van + "\n" + ctx.van_phan("thietke")
    yc = [("tiêu chuẩn chọn", _TC_CHON_RE, van), ("tiêu chuẩn loại", _TC_LOAI_RE, van),
          ("bối cảnh", _BOI_CANH_RE, rong), ("thời gian", _THOI_GIAN_RE, rong)]
    if ctx.co_nguoi_tham_gia():
        yc.insert(2, ("cách chọn mẫu", _CACH_CHON_RE, rong))
    thieu = [t for t, rx, v in yc if not rx.search(v)]
    if thieu:  # §6.1: phép khớp không thấy yếu tố ⇒ ⚪ «chưa chứng minh được», không đỏ
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa chứng minh được — chưa thấy: " + ", ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, ["có đủ: " + ", ".join(t for t, _, _ in yc)])


_CO_NGUON_DONG_RE = re.compile(r"\[\d+(?:\s*[-–,]\s*\d+)*\]|\b[A-ZĐ][A-Za-zĐ+-]{1,}\s*(?:19|20)\d{2}\b|\bICD[- "
                               r"]?1[01]\b|(?:Quyết định|Thông tư|Nghị định|Luật)\s+(?:số\s+)?\d+")
# «theo định nghĩa trên/ở mục…» là dẫn chiếu NỘI BỘ của đề cương, không phải chuẩn bên ngoài.
_DAN_NOI_BO_RE = re.compile(r"\s*(?:ở\s+|đã\s+)?(?:trên|dưới|này|nêu|tại mục|ở mục|của đề tài|vận hành)"
                            # CI #463: «theo định nghĩa của từng thử nghiệm» (tổng quan — nguồn là chính các nghiên cứu
                            # được gộp) và «theo hướng dẫn tại phòng khám» (thực hành tại chỗ) không phải chuẩn ngoài.
                            r"|\s*(?:của|trong)\s+(?:từng|mỗi|các)\s+(?:thử nghiệm|nghiên cứu)"
                            r"|\s*(?:tại|của)\s+(?:phòng khám|bệnh viện|khoa|đơn vị|cơ sở)\b", re.IGNORECASE)
_TEN_CHUAN_RE = re.compile(r"\b(KDIGO|ADA|WHO|ESC|JNC|AHA)\b")


def _vien_dan_ngoai(c: str) -> bool:
    """Mệnh đề có ít nhất một viện dẫn chuẩn ngoài không phải dẫn chiếu nội bộ («theo định nghĩa trên»)."""
    return any(not (m.group(0).startswith("theo ") and _DAN_NOI_BO_RE.match(c, m.end()))
               for m in _CHUAN_NGOAI_RE.finditer(c))


def tn_tt_05(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Mỗi mệnh đề định nghĩa biến viện dẫn chuẩn/hướng dẫn bên ngoài phải mang nguồn (trích dẫn, tên chuẩn kèm năm,
    mã ICD, số văn bản quy phạm) — định nghĩa «theo tiêu chuẩn» không nói chuẩn nào là khẳng định không truy được.

    Tên chuẩn trần («theo KDIGO») được tính là có nguồn khi trong phần chỉ có ĐÚNG MỘT phiên bản của chuẩn đó được nêu
    kèm năm (người đọc lần ra duy nhất một tài liệu); có từ hai phiên bản trở lên (KDIGO 2022 và 2024) thì tên trần mơ
    hồ — đỏ."""
    ma, ten, p, nt = "TN-TT-05", "Định nghĩa biến viện dẫn chuẩn ngoài có nguồn", "bienso", "trung_thuc"
    ly = ("định nghĩa biến dựa trên chuẩn/hướng dẫn bên ngoài phải nêu đúng nguồn (phiên bản/năm) để người duyệt kiểm "
          "được (Singapore: trung thực; COSMIN — định nghĩa vận hành có nguồn)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    cau = [c for c in _cau(van) if _vien_dan_ngoai(c)]
    if not cau:
        return _kq(ma, ten, p, nt, KAD, ly, ["phần biến số không viện dẫn chuẩn/hướng dẫn bên ngoài"])
    phien_ban = {t: {m.group(1) for m in re.finditer(rf"\b{t}\s*((?:19|20)\d{{2}})\b", van)}
                 for t in {m.group(1) for m in _TEN_CHUAN_RE.finditer(van)}}

    def co_nguon(c: str) -> bool:
        if _CO_NGUON_DONG_RE.search(c):
            return True
        ten_chuan = {m.group(1) for m in _TEN_CHUAN_RE.finditer(c)}
        return bool(ten_chuan) and all(len(phien_ban.get(t, ())) == 1 for t in ten_chuan)

    thieu = [c for c in cau if not co_nguon(c)]
    if thieu:
        return _kq(ma, ten, p, nt, DO, ly, [f"viện dẫn chuẩn ngoài không nêu nguồn: «{c[:110]}»" for c in thieu[:5]])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(cau)} mệnh đề viện dẫn chuẩn ngoài đều có nguồn"])


_VET_THAY_DOI_RE = re.compile(r"nhật ký (?:thay đổi|sửa|chỉnh|truy vấn|nhập)|truy vết|ALCOA|audit trail|"
                              r"lịch sử (?:thay đổi|chỉnh sửa)|"
                              r"ghi (?:lại|vào nhật ký) mọi (?:truy vấn|thay đổi|chỉnh sửa)",
                              re.IGNORECASE)


def tn_tt_03(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-TT-03", "Mọi thay đổi dữ liệu để lại vết (nhật ký thay đổi/truy vấn)", "quantri_dulieu", \
        "trung_thuc"
    ly = ("dữ liệu trung thực khi mọi chỉnh sửa truy được ai sửa, khi nào, giá trị cũ/mới, lý do (ALCOA+; ICH E6(R3) "
          "audit trail)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    m = _VET_THAY_DOI_RE.search(van)
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu nhật ký thay đổi/truy vấn dữ liệu — chưa chứng minh được"])


_KHOA_TRUOC_PHAN_TICH_RE = re.compile(
    r"trước khi (?:khoá|khóa)[^.\n]{0,20}(?:dữ liệu|cơ sở dữ liệu)|(?:khoá|khóa) (?:cơ sở )?dữ liệu[^.\n]{0,80}"
    r"trước khi phân tích|chỉ (?:tiếp cận|phân tích|nhận)[^.\n]{0,60}(?:đã khoá|đã khóa)|"
    r"phân tích[^.\n]{0,60}(?:cơ sở dữ liệu|dữ liệu|bộ dữ liệu) đã (?:khoá|khóa)", re.IGNORECASE)


_BUOC_QUY_TRINH_RE = re.compile(r"^\s{0,3}(\d{1,2})[.)]\s+(?:\*\*)?\s*(\S.*)$")
_BUOC_KHOA_RE = re.compile(r"(?:khoá|khóa)\s+(?:cơ sở |bộ )?dữ liệu", re.IGNORECASE)
_BUOC_PHAN_TICH_RE = re.compile(r"phân tích (?:số liệu|dữ liệu|thống kê)", re.IGNORECASE)


def _khoa_truoc_phan_tich_theo_buoc(van: str) -> str:
    """Quy trình đánh số có bước khoá dữ liệu đứng trước bước phân tích đầu tiên ⇒ trích hai bước; không có thì rỗng.

    26/12/2026: có đề cương nêu hai việc đó thành hai bước liền nhau ở mục quy trình, nên phép đo chỉ tìm câu chữ ở phần
    quản trị dữ liệu ghi «chưa chứng minh được». Chỉ xét chữ MỞ ĐẦU bước, và hai bước phải cùng một
    danh sách (số chạy lại hoặc gặp tiêu đề ⇒ danh sách mới)."""
    truoc, khoa, bo = 0, "", False
    for dong in van.split("\n"):
        m = _BUOC_QUY_TRINH_RE.match(dong)
        if dong.lstrip().startswith("#") or (m and int(m.group(1)) <= truoc):
            truoc, khoa, bo = 0, "", False
        if not m:
            continue
        truoc = int(m.group(1))
        ten = m.group(2).replace("*", "")
        if _BUOC_KHOA_RE.match(ten):
            khoa = khoa or f"{truoc}. {ten[:40]}"
        elif _BUOC_PHAN_TICH_RE.match(ten):
            if khoa and not bo:
                return f"{khoa}… → {truoc}. {ten[:40]}…"
            bo = True  # phân tích đứng trước khoá: danh sách này không chứng minh được
    return ""


def tn_kq_08(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-KQ-08", "Làm sạch theo luật định trước, khoá dữ liệu trước khi phân tích", "quantri_dulieu", \
        "khach_quan"
    ly = ("quyết định làm sạch được đưa ra và dữ liệu được khoá TRƯỚC khi phân tích — tránh sửa dữ liệu theo kết quả "
          "mong muốn (ICH E9 §5; ICH E6(R3))")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    m = _KHOA_TRUOC_PHAN_TICH_RE.search(van)
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)[:90]}»"])
    buoc = _khoa_truoc_phan_tich_theo_buoc(_van_tru_tltk(ctx))
    if buoc:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có, theo thứ tự bước của quy trình: «{buoc}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu khoá dữ liệu trước phân tích — chưa chứng minh được"])


_NEU_SAI_KHAC_RE = re.compile(
    r"(?:khác biệt|thay đổi|sai khác|sửa đổi)[^.|\n]{0,40}(?:so với|của) (?:kế hoạch|đề cương|SAP)[^.\n]{0,120}"
    r"(?:nêu|báo cáo|giải thích|cập nhật|công bố|lý do)|(?:nêu|báo cáo|giải thích|công bố|cập nhật)[^.\n]{0,160}"
    r"(?:khác biệt|thay đổi|sai khác|sửa đổi)[^.|\n]{0,40}(?:so với|của) (?:kế hoạch|đề cương|SAP)", re.IGNORECASE)


def tn_kq_09(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-KQ-09", "Cam kết nêu và giải thích mọi khác biệt so với kế hoạch đã khoá", "phobien", \
        "khach_quan"
    ly = ("khác biệt giữa điều đã làm và điều đã định trước phải được công khai kèm lý do — không đổi lén (ICH E9(R1); "
          "TOP 2025; Helsinki §36)")
    if ctx.md is None:
        return None
    m = _NEU_SAI_KHAC_RE.search(_van_tru_tltk(ctx))
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)[:100]}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly,
               ["chưa cam kết nêu khác biệt so với kế hoạch đã khoá — chưa chứng minh được"])


_NHAN_TIEP_CAN_RE = re.compile(r"(?:\*\*)?Khả năng tiếp cận[^:]{0,60}:(?:\*\*)?", re.IGNORECASE)
_MA_PHAN_TICH_RE = re.compile(r"mã (?:phân tích|lệnh|nguồn)|\bscript\b|cú pháp (?:phân tích|lệnh)|tệp lệnh",
                              re.IGNORECASE)
_DU_LIEU_TIEP_CAN_RE = re.compile(r"(?:bộ )?(?:dữ liệu|số liệu)[^.\n]{0,160}(?:chia sẻ|cung cấp|công khai|lưu trữ|"
                                  r"tiếp cận|gửi)|chia sẻ[^.\n]{0,60}(?:dữ liệu|số liệu)", re.IGNORECASE)


def tn_tl_07(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Khai nơi/cách tiếp cận mã phân tích và dữ liệu (kể cả khi chỉ chia sẻ có điều kiện). Nhãn mục «Khả năng tiếp cận
    đề cương, dữ liệu và mã phân tích:» bị bỏ trước khi đo — nhãn không phải lời khai."""
    ma, ten, p, nt = "TN-TL-07", "Khai cách tiếp cận mã phân tích và dữ liệu", "phobien", "tai_lap"
    ly = ("tái lập cần biết mã phân tích ở đâu và dữ liệu có được chia sẻ không, với điều kiện nào (TOP 2025 — dữ "
          "liệu, mã; ICMJE chia sẻ dữ liệu)")
    if ctx.md is None:
        return None
    van = _NHAN_TIEP_CAN_RE.sub(" ", _van_tru_tltk(ctx))
    thieu = [t for t, rx in (("mã phân tích", _MA_PHAN_TICH_RE), ("dữ liệu", _DU_LIEU_TIEP_CAN_RE))
             if not rx.search(van)]
    if thieu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa khai cách tiếp cận {', '.join(thieu)} — chưa chứng minh được"])
    return _kq(ma, ten, p, nt, XANH, ly, ["khai cách tiếp cận mã phân tích và dữ liệu"])


_MOC_THOI_GIAN_RE = re.compile(r"\b\d{1,2}/(?:19|20)\d{2}\b|\b\d{1,2}\s*[–-]\s*\d{1,2}/(?:19|20)\d{2}\b|"
                               r"\btháng\s+(?:thứ\s+)?\d{1,2}\b|\|\s*\d{1,2}\s*[–-]\s*\d{1,2}\s*\||\bT0\s*[+–-]\s*\d+|"
                               r"\bquý\s+(?:[IV]+|\d)\b|\btuần\s+(?:thứ\s+)?\d+", re.IGNORECASE)
_DAN_MUC_RE = re.compile(r"mục\s+(\d+(?:\.\d+)+)")


def _van_muc_so(md: str, so: str) -> str:
    """Văn bản dưới tiêu đề đánh số `so` (vd «2.6.2») tới tiêu đề cùng cấp hoặc cao hơn kế tiếp."""
    ra: List[str] = []
    cap: Optional[int] = None
    for d in md.split("\n"):
        m = _DE_MUC_RE.match(d)
        if m:
            if cap is not None and len(m.group(1)) <= cap:
                break
            if cap is None and re.match(rf"(?:\*\*)?{re.escape(so)}\.?\s", m.group(2)):
                cap = len(m.group(1))
                continue
        if cap is not None:
            ra.append(d)
    return "\n".join(ra)


def tn_tl_08(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Tiến độ có ≥ 3 mốc định thời (tháng/năm, khoảng tháng, T0+n, quý, tuần) — đọc cả mục được tiến độ dẫn chiếu."""
    ma, ten, p, nt = "TN-TL-08", "Tiến độ có các mốc định thời", "tiendo", "tai_lap"
    ly = ("kế hoạch có mốc định thời để người khác làm lại cùng trình tự và người giám sát đối chiếu được tiến độ "
          "(SPIRIT 2025 mục 13; ICH E6(R3))")
    van = ctx.van_phan(p)
    if not van.strip() or ctx.md is None:
        return None
    gop = van + "".join("\n" + _van_muc_so(ctx.md, s) for s in dict.fromkeys(_DAN_MUC_RE.findall(van)))
    moc = [d for d in gop.split("\n") if _MOC_THOI_GIAN_RE.search(d)]
    if len(moc) >= 3:
        return _kq(ma, ten, p, nt, XANH, ly, [f"{len(moc)} dòng mốc định thời"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chỉ {len(moc)} dòng mốc định thời (cần ≥ 3) — chưa chứng minh được"])


_TRUOC_PHE_DUYET_RE = re.compile(
    r"không (?:được )?(?:thu thập|truy cập|tiếp cận|tuyển|trích|mời|tiếp xúc|mở)[^.\n]{0,80}trước khi[^.\n]{0,80}"
    r"(?:phê duyệt|chấp thuận)|chỉ (?:được )?(?:triển khai|tiến hành|bắt đầu|thu thập|tuyển)[^.\n]{0,80}sau "
    r"khi[^.\n]{0,80}(?:phê duyệt|chấp thuận)|chỉ bắt đầu khi[^.\n]{0,80}(?:phê duyệt|chấp thuận)|"
    r"Trước T0[^.\n]{0,80}không",
    re.IGNORECASE)


def tn_ton_12(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-TON-12", "Không tiếp cận người tham gia/hồ sơ của họ trước khi được phê duyệt", "tiendo", \
        "ton_trong"
    ly = ("người tham gia không bị mời, hồ sơ của họ không bị mở trước khi Hội đồng Đạo đức thẩm định nguy cơ cho "
          "chính họ (Helsinki §23; CIOMS 2016 HD 23; TT43/2024)")
    if ctx.md is None:
        return None
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    m = _TRUOC_PHE_DUYET_RE.search(_van_tru_tltk(ctx))
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)[:100]}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa cam kết chỉ tiếp cận người tham gia/hồ sơ sau phê duyệt — chưa "
                                              "chứng minh được"])


_HOI_DONG_DD_RE = re.compile(r"Hội đồng (?:Đạo đức|Y đức)|\bIRB\b|\bIEC\b", re.IGNORECASE)
_QUY_TRINH_DONG_Y_RE = re.compile(r"(?:phiếu|bản) (?:đồng ý|đồng thuận|chấp thuận)|đồng ý (?:tham gia|bằng văn "
                                  r"bản|bằng lời)|ký (?:phiếu|xác nhận) đồng ý|miễn (?:lấy |thu thập )?(?:sự |phiếu "
                                  r")?đồng (?:ý|thuận)", re.IGNORECASE)
# Tiêu đề phụ lục VIẾT HOA phân biệt hoa thường: văn xuôi «ký phiếu đồng ý tham gia» KHÔNG phải mẫu phiếu ở phụ lục
# (bẫy xanh giả bắt bằng test đợt 2b); «Phụ lục B» thì nhận mọi kiểu chữ.
_PHU_LUC_DD_RE = re.compile(r"(?i:Phụ lục\s+[A-Z0-9]+)|PHIẾU ĐỒNG Ý|BẢN THÔNG TIN|ĐỒNG Ý THAM GIA")


def tn_tl_06(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-TL-06", "Quy trình đạo đức đủ để làm lại: hội đồng, đồng thuận/căn cứ miễn, mẫu phiếu", \
        "daoduc", "tai_lap"
    ly = ("người khác làm lại được quy trình đạo đức khi biết hội đồng thẩm định, cách lấy đồng thuận (hoặc căn cứ "
          "miễn) và có mẫu bản thông tin/phiếu đồng ý (SPIRIT 2025 mục 26, 32; CIOMS 2016 HD 9)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    thieu = [t for t, rx in (("hội đồng thẩm định", _HOI_DONG_DD_RE), ("cách lấy đồng thuận/căn cứ miễn",
                                                                       _QUY_TRINH_DONG_Y_RE),
                             ("mẫu bản thông tin/phiếu đồng ý (phụ lục)", _PHU_LUC_DD_RE)) if not rx.search(van)]
    if thieu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu: " + ", ".join(thieu)])
    return _kq(ma, ten, p, nt, XANH, ly, ["có hội đồng, cách lấy đồng thuận/căn cứ miễn và mẫu phiếu"])


_GIA_TRI_XH_RE = re.compile(r"giá trị (?:khoa học|xã hội|thực tiễn)|ý nghĩa (?:khoa học|thực tiễn|xã hội)|"
                            r"góp phần[^.\n]{0,80}(?:cải tiến|cải thiện|nâng cao|phát hiện|xây dựng)|"
                            r"lợi ích[^.\n]{0,40}(?:cho|đối với) (?:xã hội|cộng đồng|người bệnh (?:sau|khác)|những "
                            r"người bệnh)|làm căn cứ cho", re.IGNORECASE)


def tn_kh_03(ctx: NguCanh) -> Optional[KetQuaDo]:
    ma, ten, p, nt = "TN-KH-03", "Giá trị khoa học/xã hội biện minh cho gánh nặng của người tham gia", "daoduc", \
        "khoa_hoc"
    ly = ("nghiên cứu trên người chỉ chính đáng khi có giá trị khoa học và xã hội (CIOMS 2016 HD 1; Helsinki §14–15) — "
          "phần đạo đức phải nêu giá trị đó")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    m = _GIA_TRI_XH_RE.search(van)
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)[:90]}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["phần đạo đức chưa nêu giá trị khoa học/xã hội — chưa chứng minh được"])


def _tu_ten(s: Any) -> set:
    """Từ đặc trưng của tên sai lệch (bỏ dấu, bỏ «sai lệch/sai số/do/của»)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    return set(MT._tu(re.sub(r"\([^)]*\)", " ", _nfc(s)))) - {"sai", "lech", "so", "do", "cua", "va", "trong", "khi"}


def tn_tl_05(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Mỗi sai lệch đã chốt kèm biện pháp ở G1.bias_controls có mặt trong phần sai lệch của đề cương."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ma, ten, p, nt = "TN-TL-05", "Mọi biện pháp kiểm soát sai lệch đã chốt được mô tả trong đề cương", "sailech", \
        "tai_lap"
    ly = ("người khác chỉ áp lại được biện pháp kiểm soát sai lệch khi đề cương mô tả đủ các sai lệch đã chốt ở G1 "
          "(G1.bias_controls) — STROBE 9; TOP 2025")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    bc = ctx.gp.get("G1", {}).get("bias_controls")
    if not isinstance(bc, list) or not bc:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["G1.bias_controls chưa khai — chưa đối chiếu được"])
    tu_van = set(MT._tu(van))
    vang: List[str] = []
    for x in bc:
        ten_sl = x.get("sai_lech") if isinstance(x, dict) else x
        tu = _tu_ten(ten_sl)
        if not tu:
            continue
        can = len(tu) if len(tu) <= 2 else -(-len(tu) * 2 // 3)
        if len(tu & tu_van) < can:
            vang.append(_nfc(ten_sl)[:70])
    if vang:
        return _kq(ma, ten, p, nt, DO, ly,
                   [f"sai lệch đã chốt ở G1 không có trong phần sai lệch: «{v}»" for v in vang[:6]])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(bc)} sai lệch đã chốt đều có trong phần sai lệch"])


_THU_NGUOI_TU_CHOI_RE = re.compile(r"(?:ghi|thu thập|ghi nhận|ghi lại)[^.\n]{0,80}(?:người|những người|người bệnh) "
                                   r"(?:từ chối|không đồng ý)|"
                                   r"thông tin[^.\n]{0,60}(?:của )?người (?:từ chối|không đồng ý)",
                                   re.IGNORECASE)
_KHONG_DINH_DANH_RE = re.compile(r"không (?:định danh|ghi tên|nhận diện|có thông tin nhận diện)|khuyết danh|ẩn danh|"
                                 r"không (?:ghi|thu|lưu) (?:họ (?:và )?tên|thông tin định danh|danh tính)|"
                                 r"(?:số liệu|dạng) tổng hợp", re.IGNORECASE)
# Thu ở dạng ĐẾM/TỔNG HỢP («ghi số người từ chối và lý do») tự nó không định danh (CI #463 — đỏ giả).
_TONG_HOP_TU_CHOI_RE = re.compile(r"(?:số|số lượng|tỷ lệ|đếm)\s+(?:người|những người|người bệnh)\s+(?:từ chối|không "
                                  r"đồng ý)", re.IGNORECASE)
# Thu TƯỜNG MINH thông tin định danh — vị trí sai chỉ ra được ⇒ đỏ.
_DINH_DANH_RE = re.compile(r"họ (?:và )?tên|số điện thoại|địa chỉ|mã (?:bệnh nhân|người bệnh|hồ sơ)|số hồ sơ|"
                           r"CCCD|CMND|căn cước|ngày sinh|mã BHYT|số thẻ BHYT", re.IGNORECASE)
# Người/hồ sơ bị loại hoặc được chọn mà không tham gia (KHÔNG gồm «người không tham gia tuyển/chấm…» — nhân sự độc lập)
_KHONG_THAM_GIA_RE = re.compile(r"(?:hồ sơ|người bệnh|trường hợp|bệnh nhân|đối tượng|lượt khám)[^.;\n]{0,25}(?:bị loại|"
                                r"không đủ tiêu chuẩn)|số (?:người |hồ sơ |trường hợp )?bị loại|"
                                r"(?:người|đối tượng) (?:được chọn|đủ tiêu chuẩn)[^.;\n]{0,20}không tham gia",
                                re.IGNORECASE)
_TONG_HOP_RE = re.compile(r"\bđếm\b|số (?:lượng|người|hồ sơ|trường hợp|bị loại)|tỷ lệ|theo (?:từng )?lý do|tổng hợp",
                          re.IGNORECASE)


def tn_dd_09(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Thông tin về người từ chối hoặc người/hồ sơ bị loại (dùng đánh giá sai lệch không đáp ứng, sai lệch chọn) chỉ ở
    mức tối thiểu, không định danh."""
    ma, ten, p, nt = "TN-DD-09", "Thông tin người từ chối/bị loại chỉ tối thiểu, không định danh", "sailech", \
        "dao_duc"
    ly = ("người từ chối không đồng ý tham gia nên dữ liệu về họ (để đánh giá sai lệch không đáp ứng) chỉ được là "
          "thông tin quan sát tối thiểu, không định danh (Helsinki §24–25; CIOMS 2016 HD 12)")
    if ctx.md is None:
        return None
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    ke = _nfc(ctx.gp.get("G1", {}).get("non_response_plan") or "")
    van = ke + "\n" + _van_tru_tltk(ctx)
    m = _THU_NGUOI_TU_CHOI_RE.search(van)
    if m:
        cau = [c for c in _cau(van) if _THU_NGUOI_TU_CHOI_RE.search(c)]
        # §6.1: ĐỎ chỉ khi văn bản thu tường minh thông tin định danh của người từ chối (vị trí sai chỉ ra được).
        dinh_danh = [c for c in cau if _DINH_DANH_RE.search(c) and not _KHONG_DINH_DANH_RE.search(c)]
        if dinh_danh:
            return _kq(ma, ten, p, nt, DO, ly, [f"thu thông tin định danh của người từ chối: «{dinh_danh[0][:110]}»"])
        if any(_KHONG_DINH_DANH_RE.search(c) or _TONG_HOP_TU_CHOI_RE.search(c) for c in cau):
            return _kq(ma, ten, p, nt, XANH, ly, ["thu thông tin người từ chối ở dạng không định danh/đếm tổng hợp"])
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"chưa chứng minh được: thu thông tin người từ chối mà chưa nêu dạng "
                                                  f"không định danh: «{cau[0][:110]}»"])
    # 01/12/2026 (đợt 2c): người/hồ sơ BỊ LOẠI hoặc được chọn mà không tham gia cũng không cho dữ liệu vào nghiên cứu —
    # thông tin về họ (sơ đồ chọn, đánh giá sai lệch chọn) cùng luật: chỉ số đếm/tổng hợp, không định danh (STROBE 2007
    # mục 13; RECORD 2015 mục 13.1). Vắng câu tổng hợp ⇒ ⚪, không đỏ (§6.1: vắng không phải vi phạm).
    cau_loai = [c for c in _cau(van) if _KHONG_THAM_GIA_RE.search(c)]
    if cau_loai:
        tong = [c for c in cau_loai if _KHONG_DINH_DANH_RE.search(c) or _TONG_HOP_RE.search(c)]
        if tong:
            return _kq(ma, ten, p, nt, XANH, ly,
                       [f"người/hồ sơ không tham gia chỉ được đếm, tổng hợp: «{tong[0][:110]}»"])
        return _kq(ma, ten, p, nt, CHUA_DO, ly,
                   [f"có người/hồ sơ bị loại nhưng chưa nêu chỉ ghi số tổng hợp, không định danh: "
                    f"«{cau_loai[0][:110]}»"])
    return _kq(ma, ten, p, nt, KAD, ly, ["đề tài không thu thông tin về người từ chối hay người/hồ sơ bị loại"])


# ═════════ Nhóm L (01/12/2026, đợt 2c) — ô mà mọi phép đo đều «—» trên đề tài thật hoặc đề cương sinh ═════════
_CHUAN_HOA_THU_RE = re.compile(
    r"tập huấn|huấn luyện|kịch bản (?:mời |hỏi |phỏng vấn )?(?:thống nhất|chuẩn)|"
    r"quy trình (?:thao tác )?(?:chuẩn|thống nhất)|\bSOP\b|"
    r"hướng dẫn (?:trích xuất |thu thập |đo |chấm )?(?:chuẩn|thống nhất)|tự điền|tự trả lời|hiệu chuẩn|"
    r"trích thử|thử nghiệm (?:trước )?(?:phiếu|biểu mẫu|bộ câu hỏi)|(?:phiếu|biểu mẫu)[^.\n]{0,30}thử nghiệm trước|"
    r"làm mù người (?:đánh giá|đọc|đo|chấm)|người (?:đánh giá|đọc|đo|chấm)[^.\n]{0,40}(?:không biết|được che|làm mù)",
    re.IGNORECASE)


def tn_kq_12(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Cách thu thập/đo được chuẩn hoá để kết quả không phụ thuộc người thu thập — áp cho MỌI cách thu thập (phỏng vấn,
    tự điền, trích hồ sơ, đo lâm sàng, trích xuất của tổng quan)."""
    ma, ten, p, nt = "TN-KQ-12", "Thu thập/đo chuẩn hoá, không phụ thuộc người thu thập", "congcu", "khach_quan"
    ly = ("kết quả đo không được phụ thuộc người thu thập: tập huấn người thu thập/đánh giá, quy trình hay kịch bản "
          "chuẩn, bộ câu hỏi tự điền, hiệu chuẩn thiết bị, trích thử phiếu hoặc làm mù người đánh giá (SPIRIT 2025 mục "
          "25a — quy trình bảo đảm chất lượng dữ liệu, tập huấn người đánh giá; tổng quan: PRISMA-P 2015 mục 11c — thử "
          "biểu mẫu trích xuất; trích hồ sơ: Gilbert 1996, PMID 8599488)")
    if ctx.md is None:
        return None
    van = _bo_nhan_trong(ctx.van_phan("congcu", "doituong", "sailech", "quantri_dulieu"))
    if not van.strip():
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["không nhận diện được phần công cụ/thu thập"])
    co = list(dict.fromkeys(m.group(0).lower() for m in _CHUAN_HOA_THU_RE.finditer(van)))
    if co:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có biện pháp chuẩn hoá thu thập: {', '.join(co[:5])}"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu biện pháp chuẩn hoá thu thập (tập huấn, quy trình/kịch bản "
                                              "chuẩn, tự điền, hiệu chuẩn, trích thử phiếu, làm mù người đánh giá)"])


# Cam kết dùng dữ liệu trong phạm vi đã duyệt: một câu nêu PHẠM VI CHUNG (mọi/bất kỳ sửa đổi, hoặc ngoài mục tiêu đã
# nêu) + Hội đồng Đạo đức + CHẤP THUẬN. «Báo Hội đồng» (thông báo) và sửa đổi riêng một chi tiết không đủ.
_PHAM_VI_CHUNG_RE = re.compile(r"(?:mọi|bất kỳ|các|mỗi) (?:sửa đổi|thay đổi)[^.\n]{0,80}(?:đề cương|kế hoạch phân tích|"
                               r"phân tích|dữ liệu)|ngoài (?:các |những )?(?:mục tiêu|phạm vi|mục đích)|"
                               r"mục đích (?:khác|mới)", re.IGNORECASE)
# Tên chính thức của hội đồng thẩm định đạo đức khác nhau theo đơn vị: BVQY175 là «Hội đồng Y đức» (irb_name trong
# study_meta của cả hai đề tài thật) — không nhận tên này thì đề cương ghi đúng tên đơn vị lại bị đo ⚪
# (K21 01/12/2026).
_HDDD_RE = re.compile(r"Hội đồng (?:[Đđ]ạo|[Yy]) đức|\bHĐĐĐ\b|\bHĐYĐ\b|\bIRB\b", re.IGNORECASE)
_CHAP_THUAN_RE = re.compile(r"chấp thuận|phê duyệt|thông qua", re.IGNORECASE)


def _cam_ket_pham_vi_duyet(van: str) -> Optional[str]:
    """Câu đầu tiên cam kết: sửa đổi đề cương/kế hoạch phân tích hay dùng dữ liệu ngoài mục tiêu chỉ sau khi Hội đồng
    Đạo đức chấp thuận. Dùng chung cho phép đo TN-DD-10 và bộ sinh đề cương (một luật đo duy nhất)."""
    for c in _cau(van):
        if _PHAM_VI_CHUNG_RE.search(c) and _HDDD_RE.search(c) and _CHAP_THUAN_RE.search(c):
            return c
    return None


def tn_dd_10(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Kế hoạch phân tích và việc dùng dữ liệu nằm trong phạm vi Hội đồng Đạo đức đã chấp thuận — áp cho mọi thiết kế
    có người tham gia (phân tích giữa kỳ của thiết kế can thiệp đo riêng ở TN-DD-08)."""
    ma, ten, p, nt = "TN-DD-10", "Phân tích và dùng dữ liệu trong phạm vi Hội đồng Đạo đức chấp thuận", "sap", "dao_duc"
    ly = ("dữ liệu người tham gia chỉ dùng cho mục tiêu đã được Hội đồng Đạo đức chấp thuận; sửa đổi đề cương/kế hoạch "
          "phân tích hay phân tích cho mục đích mới chỉ làm sau khi Hội đồng xem xét và chấp thuận (Helsinki 2024 §23; "
          "CIOMS 2016 HD 12; ICH E6(R3) — sửa đổi đề cương; Thông tư 43/2024/TT-BYT)")
    if ctx.md is None:
        return None
    if not ctx.co_nguoi_tham_gia():
        return _kq(ma, ten, p, nt, KAD, ly, ["thiết kế không có người tham gia"])
    c = _cam_ket_pham_vi_duyet(_van_tru_tltk(ctx))
    if c:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có cam kết: «{c[:120]}»"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa cam kết: mọi sửa đổi đề cương/kế hoạch phân tích và mọi phân tích "
                                              "ngoài mục tiêu chỉ làm sau khi Hội đồng Đạo đức chấp thuận"])


_COT_NGUON_RE = re.compile(r"^(?:nguồn(?: (?:thu thập|số liệu|dữ liệu))?|(?:phương pháp|cách|công cụ) thu thập)$",
                           re.IGNORECASE)
_COT_BIEN_RE = re.compile(r"biến|mã biến|tên biến|chỉ số", re.IGNORECASE)


def tn_tt_07(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Mỗi biến trong bảng biến số khai nguồn dữ liệu (phiếu, HIS, hồ sơ, xét nghiệm…) — người duyệt truy được từng con
    số về nơi nó sinh ra."""
    ma, ten, p, nt = "TN-TT-07", "Mỗi biến khai nguồn dữ liệu", "bienso", "trung_thuc"
    ly = ("mỗi biến phải nêu nguồn dữ liệu để con số truy được về nơi sinh ra (STROBE 2007 mục 8 — «for each "
          "variable of interest, give sources of data»; RECORD 2015 mục 7.1; Singapore: trung thực)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    bang: List[Tuple[int, int]] = []  # (số dòng biến, số dòng thiếu nguồn) cho từng bảng có cột nguồn
    co_bang_bien = False
    for khoi in re.split(r"\n(?!\|)", van):
        dong = [d for d in khoi.split("\n") if d.lstrip().startswith("|")]
        if len(dong) < 3:
            continue
        tieu_de = [_nfc(o).strip("* ") for o in _o_bang(dong[0])]
        if not any(_COT_BIEN_RE.search(o) for o in tieu_de):
            continue
        co_bang_bien = True
        cot = [i for i, o in enumerate(tieu_de) if _COT_NGUON_RE.match(o)]
        if not cot:
            continue
        hang = [_o_bang(d) for d in dong[1:] if not re.fullmatch(r"[\s|:\-]+", d)]
        thieu = [h for h in hang if cot[0] >= len(h) or _trong(h[cot[0]]) or re.fullmatch(r"[…. ]+", h[cot[0]])]
        bang.append((len(hang), len(thieu)))
    if not bang:
        ly_do = "bảng biến số không có cột nguồn dữ liệu" if co_bang_bien else "không nhận diện được bảng biến số"
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [ly_do])
    tong, thieu = sum(b[0] for b in bang), sum(b[1] for b in bang)
    if thieu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{thieu}/{tong} biến chưa khai nguồn dữ liệu"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{tong} biến đều khai nguồn dữ liệu"])


_GIUA_KY_RE = re.compile(r"phân tích giữa kỳ|quy tắc dừng|dừng sớm|\bDSMB\b|\bDMC\b|ban giám sát (?:dữ liệu|an toàn)",
                         re.IGNORECASE)


def tn_dd_08(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Can thiệp: kế hoạch phân tích có phân tích giữa kỳ/quy tắc dừng vì an toàn, hoặc nêu rõ không có và lý do."""
    ma, ten, p, nt = "TN-DD-08", "Phân tích giữa kỳ/quy tắc dừng vì an toàn (thiết kế can thiệp)", "sap", "dao_duc"
    ly = ("thử nghiệm can thiệp phải dừng được khi nguy cơ vượt lợi ích — phân tích giữa kỳ, quy tắc dừng hoặc ban "
          "giám sát dữ liệu (Helsinki §18; SPIRIT 2025 mục 28b; ICH E9 §4.1)")
    if ctx.md is None:
        return None
    if not _can_thiep(ctx):
        return _kq(ma, ten, p, nt, KAD, ly, [f"thiết kế «{ctx.thiet_ke or 'chưa chốt'}» không can thiệp"])
    m = _GIUA_KY_RE.search(ctx.van_phan("sap", "daoduc", "thietke"))
    if m:
        return _kq(ma, ten, p, nt, XANH, ly, [f"có: «{m.group(0)}»"])
    # Thử nghiệm ngẫu nhiên: SPIRIT 2025 mục 28b (K17) đã chặn tại chỗ — K20 chỉ chỉ ra ô, không chặn lần hai.
    return _kq(ma, ten, p, nt, DO, ly,
               ["thiết kế can thiệp mà không có phân tích giữa kỳ/quy tắc dừng hay ban giám sát"],
               nguon_k=ctx.thiet_ke == "rct")


def tn_kq_10(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Khẳng định có trích dẫn được nguồn ủng hộ — đọc sổ kiểm nội dung trích dẫn trên ĐÚNG bản hiện hành."""
    import cap_trich_dan as KN  # noqa: PLC0415 — phần thuần, không kéo API vào chuỗi cổng

    ma, ten, p, nt = "TN-KQ-10", "Khẳng định không vượt điều nguồn trích dẫn nói", "tltk", "khach_quan"
    ly = ("khẳng định không được khái quát quá điều nguồn nói (Singapore: khách quan; COPE — trích dẫn sai lệch): "
          "mỗi cặp câu–tài liệu được đọc và phán «ủng hộ» trên đúng bản đề cương hiện hành")
    if ctx.md is None:
        return None
    t = KN.trang_thai_so(ctx.out_dir, ctx.study, ctx.out_dir / f"DE_CUONG_NOP_HOI_DONG_{ctx.study}.md")
    if not t["tong"]:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nhận diện cặp câu–trích dẫn nào"])
    lech = t["khong_ung_ho"] + t["ung_ho_mot_phan"]
    if lech:
        return _kq(ma, ten, p, nt, DO, ly,
                   [f"{x.get('ma')}: nguồn {'không' if x in t['khong_ung_ho'] else 'chỉ một phần'}"
                                             f" ủng hộ — {str(x.get('ly_do') or '')[:100]}" for x in lech[:5]])
    if t["chua_doc"] or t["khong_doc_duoc"]:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, [f"{t['da_phan']}/{t['tong']} cặp đã phán; {t['chua_doc']} chưa đọc; "
                                                  f"{len(t['khong_doc_duoc'])} không đọc được nguồn"])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{t['tong']}/{t['tong']} cặp câu–trích dẫn được nguồn ủng hộ"])



_CHU_THICH_BB_RE = re.compile(r"^\*\*(?:Bảng|Hình|Biểu đồ|Sơ đồ)\s+\d+(?:\.\d+)*\.?", re.MULTILINE)
_GHI_CHU_BB_RE = re.compile(r"^\*Ghi chú:?\*", re.MULTILINE)


def tn_tl_10(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Mỗi bảng/hình dự kiến có dòng «*Ghi chú:*» (chữ viết tắt, cách tính, đơn vị) trước bảng/hình kế tiếp — người
    khác dựng lại được đúng bảng từ dữ liệu. Thiếu ghi chú là thiếu cam kết ⇒ ⚪ (không phải vi phạm tường minh)."""
    ma, ten, p, nt = "TN-TL-10", "Bảng/hình dự kiến có ghi chú phương pháp", "dukien_ketqua", "tai_lap"
    ly = ("bảng/hình dự kiến phải kèm ghi chú chữ viết tắt, cách tính và đơn vị để người khác dựng lại đúng bảng từ dữ "
          "liệu (Singapore: tái lập; SPIRIT 20 — kế hoạch trình bày kết quả)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    moc = [m.start() for m in _CHU_THICH_BB_RE.finditer(van)]
    if not moc:
        return _kq(ma, ten, p, nt, CHUA_DO, ly, ["phần dự kiến kết quả chưa có bảng/hình đánh số"])
    thieu = []
    for i, a in enumerate(moc):
        b = moc[i + 1] if i + 1 < len(moc) else len(van)
        if not _GHI_CHU_BB_RE.search(van, a, b):
            thieu.append(van[a:van.find("\n", a) if van.find("\n", a) > 0 else b].strip("* ")[:80])
    if thieu:
        return _kq(ma, ten, p, nt, CHUA_DO, ly,
                   [f"{len(thieu)}/{len(moc)} bảng/hình chưa có ghi chú: " + "; ".join(thieu[:3])])
    return _kq(ma, ten, p, nt, XANH, ly, [f"{len(moc)}/{len(moc)} bảng/hình dự kiến có ghi chú"])


# Chiều tác động của sai lệch lên ước lượng — kể cả tuyên bố «không xác định được chiều».
_CHIEU_SAI_LECH_RE = re.compile(
    r"(?:ước lượng|đánh giá)\s+(?:quá\s+)?(?:cao|thấp)|(?:cao|thấp) hơn (?:thực tế|giá trị thật|giá trị thực)|"
    r"phóng đại|" + DBSL.VE_GIA_TRI_KHONG + r"|lệch về phía|"
    r"chiều (?:lệch|tác động|ảnh hưởng)[^.|\n]{0,40}(?:không xác định|chưa xác định|cả hai (?:chiều|phía)|về phía)",
    re.IGNORECASE)


def tn_tt_06(ctx: NguCanh) -> Optional[KetQuaDo]:
    """Phần sai lệch nêu CHIỀU tác động dự kiến của sai lệch lên ước lượng (phóng đại / kéo về giá trị không / không
    xác định) — người duyệt biết kết quả có thể lệch về đâu. Nhãn cột trần không tính."""
    ma, ten, p, nt = "TN-TT-06", "Nêu chiều tác động của sai lệch", "sailech", "trung_thuc"
    ly = ("trung thực về giới hạn: nêu sai lệch có thể đẩy ước lượng theo chiều nào, không chỉ liệt kê tên sai lệch "
          "(Singapore: trung thực; STROBE 19 — thảo luận chiều và độ lớn của sai lệch tiềm tàng)")
    van = ctx.van_phan(p)
    if not van.strip():
        return None
    van = _bo_nhan_trong(van)
    co = [m.group(0) for m in _CHIEU_SAI_LECH_RE.finditer(van)]
    if co:
        them = f" (+{len(co) - 1})" if len(co) > 1 else ""
        return _kq(ma, ten, p, nt, XANH, ly, [f"nêu chiều tác động: «{co[0]}»{them}"])
    return _kq(ma, ten, p, nt, CHUA_DO, ly, ["chưa nêu chiều tác động của sai lệch lên ước lượng"])

PHEP_DO_MOI: Tuple[Tuple[str, Callable[[NguCanh], Any]], ...] = (
    ("TN-TON-01", tn_ton_01), ("TN-TON-02", tn_ton_02), ("TN-TON-03", tn_ton_03), ("TN-DD-01", tn_dd_01),
    ("TN-TT-01", tn_tt_01), ("TN-TT-02", tn_tt_02), ("TN-KQ-01", tn_kq_01), ("TN-KQ-02", tn_kq_02),
    ("TN-KQ-03", tn_kq_03), ("TN-QC-01", tn_qc_01), ("TN-QC-02", tn_qc_02), ("TN-QC-03", tn_qc_03),
    ("TN-QC-05", tn_qc_05), ("TN-TL-01", tn_tl_01), ("TN-DD-02", tn_dd_02), ("TN-TON-05", tn_ton_05),
    ("TN-QC-06", tn_qc_06), ("TN-QC-07", tn_qc_07), ("TN-QC-08", tn_qc_08),
    ("TN-DD-03", tn_pl11), ("TN-DD-04", tn_dd_04), ("TN-DD-05", tn_dd_05), ("TN-DD-06", tn_dd_06),
    ("TN-DD-07", tn_dd_07), ("TN-TON-08", tn_ton_08), ("TN-TON-09", tn_ton_09),
    ("TN-TON-10", tn_ton_10), ("TN-TON-11", tn_ton_11), ("TN-KQ-06", tn_kq_06), ("TN-KQ-07", tn_kq_07),
    ("TN-TL-02", tn_tl_02), ("TN-QC-09", tn_qc_09), ("TN-QC-10", tn_qc_10),
    ("TN-HL-01", tn_hl_01), ("TN-HL-02", tn_hl_02), ("TN-HL-03", tn_hl_03), ("TN-HL-04", tn_hl_04),
    ("TN-HL-05", tn_hl_05), ("TN-HL-06", tn_hl_06), ("TN-HL-07", tn_hl_07), ("TN-HL-08", tn_hl_08),
    ("TN-HL-09", tn_hl_09), ("TN-HL-10", tn_hl_10), ("TN-HL-11", tn_hl_11), ("TN-HL-12", tn_hl_12),
    ("TN-HL-13", tn_hl_13), ("TN-HL-14", tn_hl_14),
    ("TN-KH-01", tn_kh_01), ("TN-KH-02", tn_kh_02), ("TN-KH-03", tn_kh_03), ("TN-TL-03", tn_tl_03),
    ("TN-TL-04", tn_tl_04), ("TN-TL-05", tn_tl_05), ("TN-TL-06", tn_tl_06), ("TN-TL-07", tn_tl_07),
    ("TN-TL-08", tn_tl_08), ("TN-TL-09", tn_tl_09), ("TN-TT-03", tn_tt_03), ("TN-TT-04", tn_tt_04),
    ("TN-TT-05", tn_tt_05), ("TN-KQ-08", tn_kq_08), ("TN-KQ-09", tn_kq_09), ("TN-KQ-10", tn_kq_10),
    ("TN-TL-10", tn_tl_10), ("TN-TT-06", tn_tt_06),
    ("TN-KQ-11", tn_kq_11), ("TN-DD-08", tn_dd_08), ("TN-DD-09", tn_dd_09), ("TN-TON-12", tn_ton_12),
    ("TN-KQ-12", tn_kq_12), ("TN-DD-10", tn_dd_10), ("TN-TT-07", tn_tt_07), ("TN-TT-08", tn_tt_08),
)
# Vị trí tĩnh của phép đo mới (để in bảng ánh xạ và báo khi một phép đo hỏng).
VI_TRI_PHEP_DO_MOI: Dict[str, Tuple[str, str]] = {
    "TN-TON-01": ("daoduc", "ton_trong"), "TN-TON-02": ("daoduc", "ton_trong"),
    "TN-TON-03": ("quantri_dulieu", "ton_trong"), "TN-DD-01": ("daoduc", "dao_duc"),
    "TN-TT-01": ("daoduc", "trung_thuc"), "TN-KQ-04": ("daoduc", "khach_quan"), "TN-TT-02": ("tiendo", "trung_thuc"),
    "TN-KQ-01": ("sap", "khach_quan"), "TN-KQ-02": ("congcu", "khach_quan"), "TN-KQ-03": ("tiendo", "khach_quan"),
    "TN-QC-01": ("thietke", "kiem_soat_cl"), "TN-QC-02": ("tiendo", "kiem_soat_cl"),
    "TN-QC-03": ("tiendo", "kiem_soat_cl"), "TN-QC-04": ("tiendo", "kiem_soat_cl"),
    "TN-QC-05": ("quantri_dulieu", "kiem_soat_cl"), "TN-TL-01": ("tongquan", "tai_lap"),
    "TN-DD-02": ("doituong", "dao_duc"), "TN-TON-05": ("congcu", "ton_trong"),
    "TN-QC-06": ("congcu", "kiem_soat_cl"), "TN-QC-07": ("doituong", "kiem_soat_cl"),
    "TN-QC-08": ("sap", "kiem_soat_cl"),
    # TN-DD-03/TN-TON-07 rải theo ANH_XA_PL11 (bảng ánh xạ in riêng); vị trí dưới đây chỉ dùng khi phép đo hỏng.
    "TN-DD-03": ("daoduc", "dao_duc"), "TN-TON-07": ("daoduc", "ton_trong"),
    "TN-DD-04": ("cauhoi", "dao_duc"), "TN-DD-05": ("comau", "dao_duc"), "TN-DD-06": ("tltk", "dao_duc"),
    "TN-DD-07": ("phobien", "dao_duc"), "TN-TON-08": ("tltk", "ton_trong"), "TN-TON-09": ("sap", "ton_trong"),
    # Đợt phủ ô trống 01/12/2026 — TN-TON-10/TN-TL-02/TN-QC-09/TN-QC-10 rải theo phần; vị trí dưới đây chỉ dùng
    # khi phép đo hỏng.
    "TN-TON-10": ("tomtat", "ton_trong"), "TN-TON-11": ("bienso", "ton_trong"),
    "TN-KQ-06": ("tomtat", "khach_quan"), "TN-KQ-07": ("muctieu", "khach_quan"),
    "TN-TL-02": ("datvande", "tai_lap"), "TN-QC-09": ("tomtat", "kiem_soat_cl"), "TN-QC-10": ("bienso", "kiem_soat_cl"),
    # Nhóm J (01/12/2026, đợt 2) — cột hợp lệ–tin cậy, mỗi phép đo đúng một ô.
    "TN-HL-01": ("muctieu", "hop_le_tin_cay"), "TN-HL-02": ("cauhoi", "hop_le_tin_cay"),
    "TN-HL-03": ("tomtat", "hop_le_tin_cay"), "TN-HL-04": ("datvande", "hop_le_tin_cay"),
    "TN-HL-05": ("tongquan", "hop_le_tin_cay"), "TN-HL-06": ("thietke", "hop_le_tin_cay"),
    "TN-HL-07": ("doituong", "hop_le_tin_cay"), "TN-HL-08": ("quantri_dulieu", "hop_le_tin_cay"),
    "TN-HL-09": ("dukien_ketqua", "hop_le_tin_cay"), "TN-HL-10": ("sailech", "hop_le_tin_cay"),
    "TN-HL-11": ("daoduc", "hop_le_tin_cay"), "TN-HL-12": ("phobien", "hop_le_tin_cay"),
    "TN-HL-13": ("tiendo", "hop_le_tin_cay"), "TN-HL-14": ("tltk", "hop_le_tin_cay"),
    # Nhóm K (01/12/2026, đợt 2b) — phủ 24 ô còn trống sau đợt 2, mỗi phép đo đúng một ô.
    "TN-KH-01": ("phobien", "khoa_hoc"), "TN-KH-02": ("tomtat", "khoa_hoc"), "TN-KH-03": ("daoduc", "khoa_hoc"),
    "TN-TL-03": ("tomtat", "tai_lap"), "TN-TL-04": ("doituong", "tai_lap"), "TN-TL-05": ("sailech", "tai_lap"),
    "TN-TL-06": ("daoduc", "tai_lap"), "TN-TL-07": ("phobien", "tai_lap"), "TN-TL-08": ("tiendo", "tai_lap"),
    "TN-TL-09": ("cauhoi", "tai_lap"), "TN-TT-03": ("quantri_dulieu", "trung_thuc"),
    "TN-TT-04": ("cauhoi", "trung_thuc"), "TN-TT-05": ("bienso", "trung_thuc"),
    "TN-KQ-08": ("quantri_dulieu", "khach_quan"), "TN-KQ-09": ("phobien", "khach_quan"),
    "TN-KQ-10": ("tltk", "khach_quan"), "TN-TL-10": ("dukien_ketqua", "tai_lap"),
    "TN-TT-06": ("sailech", "trung_thuc"), "TN-KQ-11": ("doituong", "khach_quan"), "TN-DD-08": ("sap", "dao_duc"),
    "TN-DD-09": ("sailech", "dao_duc"), "TN-TON-12": ("tiendo", "ton_trong"),
    # Nhóm L (01/12/2026, đợt 2c) — ô mà mọi phép đo đều «—»: Công cụ × Khách quan · SAP × Đạo đức · Biến số × Trung
    # thực
    "TN-KQ-12": ("congcu", "khach_quan"), "TN-DD-10": ("sap", "dao_duc"), "TN-TT-07": ("bienso", "trung_thuc"),
    # 02/12/2026 — phần mềm khai ↔ động cơ thật của đặc tả G6
    "TN-TT-08": ("sap", "trung_thuc"),
}


def do_phep_do_moi(ctx: NguCanh) -> List[KetQuaDo]:
    ra: List[KetQuaDo] = []
    for ma, ham in PHEP_DO_MOI:
        try:
            k = ham(ctx)
        except Exception as e:  # noqa: BLE001
            p, nt = VI_TRI_PHEP_DO_MOI[ma]
            k = _kq(ma, ma, p, nt, CHUA_DO, "phép đo hỏng", [f"{type(e).__name__}: {str(e)[:160]}"])
        if k is None:  # phép đo không có đối tượng trong đề cương (vd phần vắng) — không tạo kết quả
            continue
        ra += k if isinstance(k, list) else [k]
    return ra


# ═════════════════════════════════ TRỤC TỔNG 5 TIÊU CHÍ (đứng trên ma trận) ═════════════════════════════════
# Bác sĩ 22/11/2026: «Một đề cương nghiên cứu y khoa tốt phải trả lời được một câu hỏi có giá trị bằng phương pháp khoa
# học phù hợp, khả thi về triển khai, tuân thủ đạo đức và tạo ra kết quả có thể kiểm chứng.» Mỗi tiêu chí là phép đo
# TỔNG HỢP: chọn các phép đo của ma trận (bộ lọc có lý do) + chốt hệ đã có ngoài ma trận (FINER G0, cổng chấm sống,
# xác nhận khả năng tuyển G3, đủ kế hoạch triển khai A13). Luật gộp như ô: có thành phần đỏ ⇒ 🔴; mọi thành phần xanh ⇒
# 🟢; còn lại ⇒ ⚪. Trục tổng chỉ BÁO (in đầu báo cáo K20); chặn vẫn theo ô ma trận để không nhân đôi lỗi.
def _co_ma(*ma: str) -> Callable[[KetQuaDo], bool]:
    return lambda k: k.ma in ma


def _tien_to(*tt: str) -> Callable[[KetQuaDo], bool]:
    return lambda k: k.ma.startswith(tt)


TRUC_TONG: Tuple[Tuple[str, str, str, Tuple[Tuple[str, Callable[[KetQuaDo], bool]], ...]], ...] = (
    ("gia_tri", "Câu hỏi có giá trị", "câu hỏi đáng trả lời: khoảng trống có nguồn, nền y văn truy được, FINER",
     (("khoảng trống nghiên cứu có mặt và nhất quán", _co_ma("NQ:tong_quan_khoang_trong")),
      ("nền bằng chứng là PMID thật, số kết quả tìm thật, đã tra sổ đăng ký", _co_ma("G0-AUTO-02", "G0-AUTO-03",
                                                                                   "G0-AUTO-06")),
      ("lượt tìm y văn tái lập được", _co_ma("TN-TL-01")),
      ("số liệu nền có trích dẫn", lambda k: k.ma == "K10" and k.phan in ("datvande", "tongquan")),
      ("mục chuẩn của đặt vấn đề/tổng quan", lambda k: k.ma.startswith("K17:") and k.phan in ("datvande", "tongquan")),
      ("Hội đồng Khoa học — tính cấp thiết, ý nghĩa", _tien_to("HDKH:1")))),
    ("phuong_phap", "Phương pháp khoa học phù hợp", "thiết kế, cỡ mẫu, biến, phân tích hợp câu hỏi và nhất quán",
     (("mọi mục chuẩn báo cáo theo thiết kế (K17)", _tien_to("K17:")),
      ("nhất quán xuyên cổng", _tien_to("NQ:")),
      ("tiêu chí G1/G3/G4 về thiết kế, cỡ mẫu, SAP", _tien_to("G1-AUTO-", "G3-AUTO-", "G4-AUTO-")),
      ("sai lệch ↔ SAP, ma trận mục tiêu–biến, biến ↔ đề cương", _co_ma("DC-SAI-LECH", "DC-MA-TRAN", "DC-BIEN")),
      ("Hội đồng Khoa học — mục tiêu và phương pháp", _tien_to("HDKH:2")))),
    ("kha_thi", "Khả thi về triển khai", "đủ người, thời gian, kế hoạch, rủi ro được quản lý, công cụ đã thử",
     (("có chương kế hoạch thực hiện", lambda k: k.ma == "K3" and k.phan == "tiendo"),
      ("kế hoạch giám sát, sổ rủi ro, thử trước công cụ", _co_ma("TN-QC-02", "TN-QC-03", "TN-QC-04", "TN-QC-06")))),
    ("dao_duc", "Tuân thủ đạo đức", "chấp thuận, nguy cơ–lợi ích, đồng thuận, riêng tư, xung đột lợi ích",
     (("mọi phép đo cột Đạo đức và Tôn trọng đối tượng", lambda k: k.nguyen_tac in ("dao_duc", "ton_trong")),
      ("khai và quản lý xung đột lợi ích", _co_ma("TN-TT-01", "TN-KQ-04")))),
    ("kiem_chung", "Kết quả kiểm chứng được", "kết cục định trước, đo được, phân tích khoá trước và tái lập được",
     (("SAP khoá trước dữ liệu, kết cục chính không đổi", _co_ma("TN-KQ-01", "NQ:ket_cuc_chinh", "NQ:thoi_diem_ket_cuc",
                                                                 "G4-AUTO-11", "G4-AUTO-06", "G4-AUTO-07")),
      ("kết cục/biến đo được, hợp lệ", lambda k: k.nguyen_tac == "hop_le_tin_cay" and k.phan == "bienso"),
      ("mọi phép đo cột Tái lập", lambda k: k.nguyen_tac == "tai_lap"))),
)


def _finer(ctx: NguCanh, khoa: str, nhan: str) -> Dict[str, Any]:
    v = ctx.gp.get("G0", {}).get(khoa)
    ly = f"FINER «{nhan}» do G0 chốt (gate_params.G0.{khoa})"
    if isinstance(v, bool):
        return {"nguon": f"G0.{khoa}", "trang_thai": XANH if v else DO, "ly_do": ly, "chi_tiet": [str(v)]}
    t = _nfc(v).strip().upper()
    if not t or _PLACEHOLDER.search(t):
        return {"nguon": f"G0.{khoa}", "trang_thai": CHUA_DO, "ly_do": ly, "chi_tiet": ["chưa chốt"]}
    if t.startswith(("KHÔNG ĐẠT", "CHƯA ĐẠT")):
        tt = DO
    elif t.startswith("ĐẠT CÓ ĐIỀU KIỆN"):
        tt = CHUA_DO  # điều kiện còn mở ⇒ chưa chứng minh xong
    elif t.startswith("ĐẠT"):
        tt = XANH
    else:
        tt = CHUA_DO
    return {"nguon": f"G0.{khoa}", "trang_thai": tt, "ly_do": ly, "chi_tiet": [_nfc(v)[:160]]}


def _cong_song_tp(ctx: NguCanh, g: str, ly: str) -> Dict[str, Any]:
    if not (ctx.out_dir / f"{g}_checkpoint.json").is_file():
        return {"nguon": f"{g} chấm sống", "trang_thai": CHUA_DO, "ly_do": ly, "chi_tiet": ["cổng chưa chạy"]}
    s = ctx.cong(g)
    muc = s.get("muc") if isinstance(s, dict) else None
    tt = {"PASS": XANH, "READY": XANH, "BLOCKED": DO}.get(str(muc), CHUA_DO)
    st = s.get("status") if isinstance(s, dict) else type(s).__name__
    return {"nguon": f"{g} chấm sống", "trang_thai": tt, "ly_do": ly, "chi_tiet": [str(st)]}


def _xac_nhan(ctx: NguCanh, g: str, khoa: str, ly: str) -> Dict[str, Any]:
    v = ctx.gp.get(g, {}).get(khoa)
    tt = XANH if v is True else (DO if v is False else CHUA_DO)
    return {"nguon": f"{g}.{khoa}", "trang_thai": tt, "ly_do": ly, "chi_tiet": [str(v)]}


def _tieu_chi_cong(ctx: NguCanh, ma: str, ly: str) -> Dict[str, Any]:
    g = ma.split("-", 1)[0]
    if not (ctx.out_dir / f"{g}_checkpoint.json").is_file():
        return {"nguon": ma, "trang_thai": CHUA_DO, "ly_do": ly, "chi_tiet": ["cổng chưa chạy"]}
    s = ctx.cong(g)
    bc = s.get("bao_cao") if isinstance(s, dict) else None
    c = next((x for x in ((bc or {}).get("automatic_criteria") or []) if x.get("id") == ma), None)
    if c is None:
        return {"nguon": ma, "trang_thai": CHUA_DO, "ly_do": ly, "chi_tiet": ["không có tiêu chí trong bộ chấm"]}
    st = str(c.get("status") or "").upper()
    return {"nguon": ma, "trang_thai": _CONG_MUC.get(st, CHUA_DO), "ly_do": ly, "chi_tiet": [st]}


def _ngoai_ma_tran(ctx: NguCanh, khoa: str) -> List[Dict[str, Any]]:
    """Chốt hệ đã có, nằm ngoài ma trận, cho từng tiêu chí."""
    if khoa == "gia_tri":
        return [_finer(ctx, "finer_interesting", "thú vị"), _finer(ctx, "finer_novel", "mới"),
                _finer(ctx, "finer_relevant", "phù hợp"),
                _cong_song_tp(ctx, "G0", "cổng câu hỏi nghiên cứu chấm sống")]
    if khoa == "phuong_phap":
        return [_cong_song_tp(ctx, "G3", "cỡ mẫu chấm sống"), _cong_song_tp(ctx, "G4", "SAP chấm sống")]
    if khoa == "kha_thi":
        return [_finer(ctx, "finer_feasible", "khả thi"),
                _xac_nhan(ctx, "G3", "recruitment_feasibility_confirmed",
                          "khả năng tuyển đủ cỡ mẫu trong thời gian/khung mẫu đã được xác nhận ở G3"),
                _tieu_chi_cong(ctx, "G1-AUTO-05", "đủ kế hoạch triển khai A13 và sổ rủi ro A13b")]
    if khoa == "dao_duc":
        # FINER «đạo đức» nằm trong ma trận (TN-DD-04, cột Đạo đức) nên đã có trong «mọi phép đo cột Đạo đức».
        return [_cong_song_tp(ctx, "G2", "hồ sơ đạo đức chấm sống")]
    return []


def truc_tong(ctx: NguCanh, do: Sequence[KetQuaDo]) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    for khoa, ten, mo_ta, bo_loc in TRUC_TONG:
        tp: List[Dict[str, Any]] = []
        for nhan, loc in bo_loc:
            ds = [k for k in do if loc(k) and k.trang_thai != KAD]
            if not ds:
                tp.append({"nguon": nhan, "trang_thai": CHUA_DO, "ly_do": nhan, "chi_tiet": ["không có phép đo"]})
                continue
            dem = {t: sum(1 for k in ds if k.trang_thai == t) for t in (XANH, DO, CHUA_DO)}
            tt = DO if dem[DO] else (XANH if dem[XANH] == len(ds) else CHUA_DO)
            chi = [f"{len(ds)} phép đo: 🟢 {dem[XANH]} · 🔴 {dem[DO]} · ⚪ {dem[CHUA_DO]}"]
            chi += [f"{k.ma}: {(k.chi_tiet or [''])[0][:100]}" for k in ds if k.trang_thai == DO][:3]
            tp.append({"nguon": nhan, "trang_thai": tt, "ly_do": nhan, "chi_tiet": chi})
        tp += _ngoai_ma_tran(ctx, khoa)
        tt = DO if any(x["trang_thai"] == DO for x in tp) else (
            XANH if tp and all(x["trang_thai"] == XANH for x in tp) else CHUA_DO)
        ra.append({"khoa": khoa, "ten": ten, "mo_ta": mo_ta, "trang_thai": tt, "thanh_phan": tp})
    return ra


# ═════════════════════════════════ TỔNG HỢP MA TRẬN ═════════════════════════════════
BO_DO: Tuple[Callable[[NguCanh], List[KetQuaDo]], ...] = (do_luat_k, do_k17, do_nhat_quan, do_cong, do_doi_chieu,
                                                          do_so_lieu_toan_van, do_hoi_dong, do_phep_do_moi)


def phan_khong_ap_dung(ctx: NguCanh) -> Dict[str, str]:
    """{phần: lý do} không tồn tại với thiết kế — theo điều kiện của hệ (không danh sách tay)."""
    import nhat_quan_xuyen_cong as NQ  # noqa: PLC0415

    ra: Dict[str, str] = {}
    if ctx.thiet_ke_tho and "co_mau" not in NQ.thong_so_bat_buoc(ctx.thiet_ke_tho):
        ra["comau"] = f"thiết kế {ctx.thiet_ke_tho} không có cỡ mẫu tính theo công thức (nhat_quan.thong_so_bat_buoc)"
    return ra


def nguyen_tac_khong_ap_dung(ctx: NguCanh) -> Dict[str, str]:
    if ctx.thiet_ke_tho and not ctx.co_nguoi_tham_gia():
        return {"ton_trong": f"thiết kế {ctx.thiet_ke_tho} không có người tham gia"}
    return {}


def gop_o(ds: Sequence[KetQuaDo]) -> str:
    """Luật ô: đỏ nếu có phép đo đỏ; xanh chỉ khi MỌI phép đo áp dụng đều xanh; còn lại ⚪."""
    ap = [k for k in ds if k.trang_thai != KAD]
    if any(k.trang_thai == DO for k in ap):
        return DO
    if ap and all(k.trang_thai == XANH for k in ap):
        return XANH
    return CHUA_DO


def tinh(out_dir: Path, study: str, *, loi_k: Optional[List[str]] = None) -> Dict[str, Any]:
    """Ma trận đầy đủ của một đề tài (chỉ đọc). Giữ trong bộ nhớ theo (thư mục, mã, SHA đề cương)."""
    out_dir = Path(out_dir)
    ctx = NguCanh(out_dir, study, loi_k)
    khoa_dem = (str(out_dir.resolve()), study, hashlib.sha256((ctx.md or "").encode("utf-8")).hexdigest(),
                json.dumps(ctx.meta, sort_keys=True, ensure_ascii=False, default=str))
    if khoa_dem in _DEM_KQ:
        return _DEM_KQ[khoa_dem]
    do: List[KetQuaDo] = []
    global _DANG_TINH
    _DANG_TINH += 1  # mọi lời gọi kiem_de_cuong_nop_hoi_dong.kiem lồng bên trong ⇒ K20 trả rỗng (không gọi vòng)
    try:
        for bo in BO_DO:
            try:
                do += bo(ctx)
            except Exception as e:  # noqa: BLE001
                do.append(_kq("BO-DO-HONG", bo.__name__, "tomtat", "trung_thuc", CHUA_DO, "bộ đo hỏng",
                              [f"{type(e).__name__}: {str(e)[:200]}"]))
    finally:
        _DANG_TINH -= 1
    pkad, nkad = phan_khong_ap_dung(ctx), nguyen_tac_khong_ap_dung(ctx)
    o: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for p in PHAN:
        o[p] = {}
        for n in NT:
            ds = [k for k in do if k.phan == p and k.nguyen_tac == n]
            if p in pkad or n in nkad:
                o[p][n] = {"trang_thai": KAD, "ly_do": pkad.get(p) or nkad.get(n), "phep_do": [asdict(k) for k in ds]}
                continue
            o[p][n] = {"trang_thai": gop_o(ds), "phep_do": [asdict(k) for k in ds]}
    tong = {t: sum(1 for p in PHAN for n in NT if o[p][n]["trang_thai"] == t) for t in (XANH, DO, CHUA_DO, KAD)}
    try:
        tong5 = truc_tong(ctx, do)
    except Exception as e:  # noqa: BLE001
        tong5 = [{"khoa": k, "ten": t, "mo_ta": m, "trang_thai": CHUA_DO,
                  "thanh_phan": [{"nguon": "trục tổng", "trang_thai": CHUA_DO, "ly_do": "lỗi",
                                  "chi_tiet": [f"{type(e).__name__}: {e}"]}]} for k, t, m, _ in TRUC_TONG]
    kq = {"study": study, "thiet_ke": ctx.thiet_ke_tho, "co_de_cuong": ctx.md is not None, "o": o, "tong": tong,
          "truc_tong": tong5, "phan_khong_ap_dung": pkad, "nguyen_tac_khong_ap_dung": nkad, "so_phep_do": len(do)}
    _DEM_KQ[khoa_dem] = kq
    return kq


_DEM_KQ: Dict[Tuple[str, str, str, str], Dict[str, Any]] = {}


def ma_thoat(kq: Dict[str, Any]) -> int:
    if kq["tong"][DO]:
        return 1
    if kq["tong"][CHUA_DO]:
        return 2
    return 0


def o_theo_trang_thai(kq: Dict[str, Any], tt: str) -> List[Tuple[str, str, Dict[str, Any]]]:
    return [(p, n, kq["o"][p][n]) for p in PHAN for n in NT if kq["o"][p][n]["trang_thai"] == tt]


def ten_phan(p: str) -> str:
    return S.de_cuong_section(p)[1]


def goi_y_o_trang(p: str, n: str, o: Dict[str, Any]) -> str:
    """Gợi ý phép đo cần xây cho ô ⚪ (không phép đo / còn phép đo chưa đo được)."""
    ds = [k for k in o["phep_do"] if k["trang_thai"] == CHUA_DO]
    if not o["phep_do"] or all(k["trang_thai"] == KAD for k in o["phep_do"]):
        return f"chưa có phép đo — xây: {_NT_THEO_KHOA[n].goi_y}"
    return "; ".join(f"{k['ma']}: {(k['chi_tiet'] or [''])[0][:140]}" for k in ds[:3])


# ═════════════════════════════════ K20 (nối vào kiem_de_cuong_nop_hoi_dong) ═════════════════════════════════
def loi_k20(out_dir: Path, study: str, loi_truoc: List[str]) -> List[str]:
    """Lỗi K20: ô 🔴 do phép đo chưa bị khâu nào khác chặn (`nguon_k` sai — K1–K19 và hồ sơ Hội đồng tự chặn lỗi của
    mình tại chỗ, không nhân đôi). ⚪ không chặn."""
    if _DANG_TINH:
        return []
    if not (Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").is_file():
        return []
    kq = tinh(out_dir, study, loi_k=list(loi_truoc))
    ra: List[str] = []
    for p, n, o in o_theo_trang_thai(kq, DO):
        do = [k for k in o["phep_do"] if k["trang_thai"] == DO and not k["nguon_k"]]
        if not do:
            continue
        chi = "; ".join(f"{k['ma']} ({(k['chi_tiet'] or [''])[0][:120]})" for k in do[:3])
        ra.append(f"K20 phần «{ten_phan(p)}» × {_NT_THEO_KHOA[n].ten_vi}: {chi}")
    return ra


def canh_bao_k20(out_dir: Path, study: str) -> List[str]:
    """Cảnh báo K20 (không chặn): số ô ⚪ «chưa đo được» theo nguyên tắc — đo chi tiết bằng chính công cụ này."""
    if not (Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").is_file():
        return []
    kq = tinh(out_dir, study)
    ra = ["K20 trục tổng: " + " · ".join(f"{t['ten']} {BIEU_TUONG[t['trang_thai']]}"
                                         for t in kq.get("truc_tong") or [])]
    trang = o_theo_trang_thai(kq, CHUA_DO)
    if trang:
        dem = {n: sum(1 for _, x, _ in trang if x == n) for n in NT}
        tom = ", ".join(f"{_NT_THEO_KHOA[n].ten_vi} {c}" for n, c in dem.items() if c)
        ra.append(f"K20 {len(trang)} ô ⚪ chưa đo được của ma trận 8 nguyên tắc ({tom}) — chưa chặn; chi tiết: "
                  f"tools/tam_nguyen_tac_de_cuong.py --study {study}")
    return ra


# ═════════════════════════════════ ĐẦU RA ═════════════════════════════════
def bang_anh_xa() -> List[Dict[str, str]]:
    """Bảng ánh xạ TĨNH (phép đo → ô, lý do) — K17 theo phần nên in theo luật phần → ô."""
    ra: List[Dict[str, str]] = []
    for ma, ten, ds, nt, ly in ANH_XA_K_DONG:
        ra += [{"phep_do": ma, "ten": ten, "phan": p, "nguyen_tac": nt, "ly_do": ly} for p in ds]
    for nhan, (p, nt) in _K3_NHAN.items():
        ra.append({"phep_do": "K3", "ten": f"Có chương «{nhan}»", "phan": p, "nguyen_tac": nt,
                   "ly_do": "thiếu chương thì Hội đồng không thẩm định được nội dung đó"})
    for ma, ten, p, nt, ly in ANH_XA_K_CO_DINH:
        ra.append({"phep_do": ma, "ten": ten, "phan": p, "nguyen_tac": nt, "ly_do": ly})
    for k, (p, nt, ly) in ANH_XA_K17_PHAN.items():
        if ly:
            ra.append({"phep_do": f"K17 (mục có phần «{k}»)", "ten": "mục chuẩn theo thiết kế", "phan": p,
                       "nguyen_tac": nt, "ly_do": ly})
    for mau, nt, ly in _K17_CHU_DE:
        ra.append({"phep_do": "K17 (ghi đè theo chủ đề)", "ten": f"chủ đề khớp /{mau[:50]}…/", "phan": "(phần của mục)",
                   "nguyen_tac": nt, "ly_do": ly})
    for ma, (p, nt, ly) in ANH_XA_NQ.items():
        ra.append({"phep_do": "NQ:" + ma, "ten": "nhat_quan_xuyen_cong", "phan": p, "nguyen_tac": nt, "ly_do": ly})
    for ma, (p, nt, ly) in ANH_XA_CONG.items():
        ra.append({"phep_do": ma, "ten": "tiêu chí cổng (chấm sống)", "phan": p, "nguyen_tac": nt, "ly_do": ly})
    for ma, p, nt, ly in (("DC-SAI-LECH", "sailech", "khach_quan", "biện pháp khống chế sai lệch có phân tích SAP"),
                          ("DC-BIEN", "bienso", "hop_le_tin_cay", "biến đo đúng như đề cương đã duyệt"),
                          ("DC-MA-TRAN", "muctieu", "khoa_hoc", "mỗi yếu tố của mục tiêu có biến và phân tích"),
                          ("DC-PHAI-SINH", "bienso", "tai_lap", "công thức phái sinh hợp lệ, đã duyệt đúng dấu"),
                          ("DC-SO-LIEU-TOAN-VAN", "tongquan", "trung_thuc", "con số dẫn có trong toàn văn nguồn")):
        ra.append({"phep_do": ma, "ten": "bộ đối chiếu", "phan": p, "nguyen_tac": nt, "ly_do": ly})
    for muc, cac_o in ANH_XA_HDKH.items():
        ra += [{"phep_do": f"HDKH:{muc}", "ten": "biên bản Hội đồng Khoa học còn hiệu lực", "phan": p,
                "nguyen_tac": nt, "ly_do": f"phán đoán của hội đồng — mục phiếu {muc}"} for p, nt in cac_o]
    for p, nt, ds, ly in ANH_XA_PL11:
        ra.append({"phep_do": _MA_PL11[nt], "ten": f"Phụ lục 11 mục {', '.join(ds)}", "phan": p, "nguyen_tac": nt,
                   "ly_do": ly})
    for ma, (p, nt) in VI_TRI_PHEP_DO_MOI.items():
        if ma in _MA_PL11.values():
            continue
        ra.append({"phep_do": ma, "ten": "phép đo mới", "phan": p, "nguyen_tac": nt, "ly_do": "xem docstring hàm"})
    return ra


def markdown(kq: Dict[str, Any]) -> str:
    L: List[str] = [f"# Ma trận 8 nguyên tắc của đề cương — {kq['study']}", "",
                    f"Thiết kế: {kq['thiet_ke'] or 'chưa ghi'} · {kq['so_phep_do']} kết quả phép đo · "
                    f"🟢 {kq['tong'][XANH]} · 🔴 {kq['tong'][DO]} · ⚪ {kq['tong'][CHUA_DO]} · không áp dụng "
                    f"{kq['tong'][KAD]}", "",
                    "## Trục tổng 5 tiêu chí", "",
                    "«Một đề cương nghiên cứu y khoa tốt phải trả lời được một câu hỏi có giá trị bằng phương pháp "
                    "khoa học phù hợp, khả thi về triển khai, tuân thủ đạo đức và tạo ra kết quả có thể kiểm chứng.»",
                    ""] + [f"- {BIEU_TUONG[t['trang_thai']]} **{t['ten']}** — {t['mo_ta']}: "
                           + "; ".join(f"{BIEU_TUONG[x['trang_thai']]} {x['nguon']}" for x in t["thanh_phan"])
                           for t in kq.get("truc_tong") or []] + ["", "## Ma trận phần × nguyên tắc", "",
                    "Luật ô: 🔴 có phép đo đỏ · 🟢 mọi phép đo xanh · ⚪ không có phép đo hoặc còn phép đo chưa "
                    "đo được (không bao giờ báo xanh khi một phần chưa đo) · — không áp dụng theo điều kiện "
                    "của hệ.", ""]
    L.append("| Phần | " + " | ".join(_NT_THEO_KHOA[n].ten_vi for n in NT) + " |")
    L.append("|---|" + "---|" * len(NT))
    for p in PHAN:
        so = S.de_cuong_section(p)[0]
        L.append(f"| {so}. {ten_phan(p)} | "
                 + " | ".join(BIEU_TUONG[kq["o"][p][n]["trang_thai"]] for n in NT) + " |")
    L += ["", "## Ô 🔴", ""]
    do = o_theo_trang_thai(kq, DO)
    if not do:
        L.append("Không có.")
    for p, n, o in do:
        L.append(f"- **{ten_phan(p)} × {_NT_THEO_KHOA[n].ten_vi}**")
        for k in o["phep_do"]:
            if k["trang_thai"] == DO:
                L.append(f"  - {k['ma']} — {k['ten']}: {' | '.join(k['chi_tiet'][:3])}")
    L += ["", "## Ô ⚪ và phép đo cần xây", ""]
    trang = o_theo_trang_thai(kq, CHUA_DO)
    if not trang:
        L.append("Không có.")
    for p, n, o in trang:
        L.append(f"- {ten_phan(p)} × {_NT_THEO_KHOA[n].ten_vi}: {goi_y_o_trang(p, n, o)}")
    L += ["", "## Tám nguyên tắc — định nghĩa vận hành và nguồn", ""]
    for nt in NGUYEN_TAC:
        nguon = "; ".join(f"{x.ten}, {x.phien_ban}" + (f", PMID {x.pmid}" if x.pmid else "")
                          + (f", doi:{x.doi}" if x.doi else "") for x in nt.nguon)
        L.append(f"- **{nt.ten_vi} ({nt.ten_en})** — {nt.dinh_nghia} Nguồn: {nguon}.")
    L.append("")
    return "\n".join(L)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Ma trận 8 nguyên tắc của đề cương (phần × nguyên tắc).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--goc", type=Path, default=BASE, help="thư mục chứa exports/ (mặc định: repo này)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ghi", action="store_true", help="ghi MA_TRAN_8_NGUYEN_TAC_<mã>.md/.json vào thư mục đề tài")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", a.study):
        print(f"Mã đề tài không hợp lệ: {a.study!r}")
        return 3
    out_dir = Path(a.goc) / "exports" / a.study
    if not out_dir.is_dir():
        print(f"Không có thư mục đề tài: {out_dir}")
        return 3
    kq = tinh(out_dir, a.study)
    if a.ghi:
        ten = f"MA_TRAN_8_NGUYEN_TAC_{a.study}"
        (out_dir / f"{ten}.md").write_text(markdown(kq), encoding="utf-8", newline="\n")
        (out_dir / f"{ten}.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                             newline="\n")
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=1))
    else:
        print(markdown(kq))
    return ma_thoat(kq)


if __name__ == "__main__":
    raise SystemExit(main())
