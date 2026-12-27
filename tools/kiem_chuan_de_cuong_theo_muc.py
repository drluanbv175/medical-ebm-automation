#!/usr/bin/env python3
"""Đối chiếu ĐỀ CƯƠNG với TỪNG MỤC của mọi chuẩn áp dụng cho thiết kế — quốc tế và Việt Nam (K17).

VÌ SAO (21/11/2026, bác sĩ): «đề cương nghiên cứu theo từng tiêu chuẩn và từng tiêu chuẩn trong từng cấu trúc đề cương
nghiên cứu phải đạt tiêu chuẩn và sự tin cậy cao nhất»; «những gì không đạt chuẩn sẽ phải được loại bỏ»; «xây dựng hệ
thống cho tất cả các đề tài nghiên cứu y khoa chứ không riêng nghiên cứu mô tả cắt ngang». Trước đó kho chỉ có danh mục
theo mục cho RCT (SPIRIT 2025) và tổng quan hệ thống (PRISMA-P 2015). `protocol_checklist_items.items_for_design` trả
None cho thiết kế quan sát, nên các mục phương pháp STROBE 4–12 chưa từng được kiểm ở đề cương — đúng loại thiết kế
của cả hai đề tài thật.

CÁCH KIỂM (tất định, không gọi mạng):
  1. Chọn chuẩn theo thiết kế (`CHUAN_CO_SO`) + chuẩn có điều kiện (RECORD khi dùng dữ liệu thường quy; CROSS khi
     khảo sát bằng bộ câu hỏi; COSMIN khi phát triển/kiểm định công cụ) + chuẩn Việt Nam (mọi thiết kế).
  2. Mỗi mục gắn với PHẦN của đề cương (nhận theo tên đề mục, chạy được với khuôn BVQY175 lẫn khuôn 18 mục) và một danh
     sách YẾU TỐ bắt buộc (biểu thức). ĐẠT chỉ khi MỌI yếu tố có mặt TRONG phần đó; báo số dòng làm bằng chứng.
  3. Mục «if applicable» chỉ xét khi đề cương có điều kiện tương ứng (vd 12d cắt ngang khi có chọn mẫu cụm/gom cụm).
  4. Chuẩn chưa có tiêu chí tự động ⇒ «chua_do» (⚪), KHÔNG BAO GIỜ tính là đạt.
  5. (21/11/2026, tối) 12 chuẩn còn lại — SPIRIT, PRISMA-P, STARD, TRIPOD+AI, COREQ, SRQR, GRAMMS, SQUIRE, CHEERS,
     TREND, CARE, COSMIN — có tiêu chí ở `tieu_chi_chuan_de_cuong.py`. Chuẩn chưa đối chiếu được bảng gốc (TREND) báo
     «canh_bao» (⚠), không làm K17 đỏ; COREQ, SRQR đối chiếu bản in lại toàn văn bảng gốc và chặn từ 22/11/2026.
     ⚪ chỉ còn cho mã thiết kế ngoài bảng và ISPOR BIA GPP II 2014.
     Phân xử trên 8 đề cương giả lập + 2 đề cương thật: `docs/K17-PHAN-XU-12-CHUAN-20261121.md`.
  6. (22/11/2026) Bộ sinh đề cương nộp viết đủ mục SPIRIT 2025, PRISMA-P 2015, STARD 2015, TRIPOD+AI 2024, CHEERS
     2022 cho các kịch bản giả lập ⇒ gỡ tập miễn chặn «chờ bộ sinh phủ»: mục thiếu của mọi chuẩn đã đối chiếu là lỗi
     chặn (COREQ, SRQR, GRAMMS cũng chặn — `CHUAN_DA_DOI_CHIEU_CHUA_CHAN` rỗng). TREND 2004 đối chiếu từng mục với
     Bảng 1 bản gốc. SQUIRE 2.0, CARE 2013, TREND 2004 chưa có văn bản nào trong hệ để kiểm chứng tiêu chí ⇒ ⚪ «chưa
     đo được» (`CHUAN_CHUA_CO_VAN_BAN`), chuẩn cơ sở chưa đo ⇒ không báo đạt (05/12/2026: TREND 2004 đo bình thường
     khi đề cương khai biến thể trước–sau — `DA_KIEM_CHUNG_THEO_BIEN_THE`). Thêm phần mở rộng CONSORT 2010 cho thử
     nghiệm cụm và không kém hơn (`CHUAN_DIEU_KIEN_RCT`) — điều kiện chỉ đọc phần đề tài tự nêu thiết kế
     (`van_thiet_ke_de_tai`: bỏ Đặt vấn đề/Tổng quan, tài liệu tham khảo, phụ lục, bàn luận).
  7. (06/12/2026) Mọi điều kiện không phạm vi (điều kiện mục, điều kiện yếu tố, chuẩn có điều kiện) bỏ danh mục tài
     liệu tham khảo (`van_bo_tai_lieu_tham_khao`): tên bài «… matched samples» từng làm STROBE 6b (ghép cặp) áp cho
     thuần tập trọng số điểm xu hướng.

MỨC ĐỘ: `bat_buoc` (mục phương pháp phải có trong đề cương) · `ke_hoach` (mục kết quả/bàn luận — đề cương phải lên kế
hoạch: khung bảng, sơ đồ chọn mẫu, phần hạn chế) · `bao_cao` (chỉ áp khi viết bài báo, vd tiêu đề/tóm tắt — liệt kê,
không chấm ở đề cương).

GIỚI HẠN (nói thẳng): yếu tố có mặt ≠ nội dung đúng. Bộ kiểm bắt THIẾU một cách tin cậy, còn ĐẠT là «có dấu hiệu đủ
yếu tố» — người phân xử (agent kiem-chung-trich-dan/binh-duyet) đọc bằng chứng từng dòng trước khi kết luận chất lượng.
Nội dung SAI (số không nguồn, câu mơ hồ, trích sai) do K10/K15/A12 bắt và phải loại bỏ.

Bản quyền: nguyên văn STROBE/RECORD (CC BY) lấy từ `chuan_bao_cao_items.py`; CROSS (© Society of General Internal
Medicine 2021) KHÔNG lưu nguyên văn — chỉ mã mục, chủ đề và tiêu chí do hệ viết.

Lệnh:  python3 tools/kiem_chuan_de_cuong_theo_muc.py --study <mã> [--tep <md>] [--chi-tiet] [--json]
       [--che-do ban_thao [--nop]]   (K18: đối chiếu BẢN THẢO bài báo — xem `tieu_chi_ban_thao.py`)
Mã thoát: 0 không thiếu mục bắt buộc/kế hoạch · 1 có mục thiếu · 2 thiếu đề cương · 3 tham số sai.
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import chuan_bao_cao_items as CBC  # noqa: E402
import du_bao_sai_lech as DBSL  # noqa: E402 — một mẫu «về phía giá trị không» cho mọi luật đọc chiều sai lệch
import skill_standards as S  # noqa: E402

_C = re.IGNORECASE | re.MULTILINE

# ───────────────────────────── phần của đề cương (nhận theo tên đề mục) ─────────────────────────────
PHAN: Dict[str, str] = {
    "bia": r"",  # chữ trước đề mục đầu tiên + «Thông tin chung»/«Tóm tắt»
    "dat_van_de": r"ĐẶT VẤN ĐỀ",
    # 27/12/2026: «Kết quả theo mục tiêu 1» của chương dự kiến kết quả từng tính là chương Mục tiêu
    "muc_tieu": r"(?<!theo )MỤC TIÊU",
    # đề mục MỞ bằng «Mục tiêu», «Câu hỏi», «Giả thuyết»; không lấy «Kết quả theo mục tiêu 1», «Bàn luận theo…»
    "muc_tieu_nc": r"^(?:[\dIVX]+(?:\.\d+)*\.?\s+)?(?:MỤC TIÊU|Câu hỏi|Giả thuyết)",
    "cau_hoi": r"Câu hỏi|Giả thuyết",
    "tong_quan": r"TỔNG QUAN",
    "thiet_ke": r"Thiết kế",
    "dia_diem": r"Địa điểm|Thời gian nghiên cứu|bối cảnh",
    # đề mục BẮT ĐẦU bằng «Đối tượng nghiên cứu» (không lấy «5.1. Đặc điểm đối tượng nghiên cứu» của chương kết quả —
    # từng làm STROBE 6a nhận «lý do loại» của ghi chú sơ đồ là «lý do chọn ca và chứng», 21/11/2026)
    "doi_tuong": r"^(?:[\dIVX]+(?:\.\d+)*\.?\s+)?Đối tượng nghiên cứu|Tiêu chuẩn (lựa )?chọn|Tiêu chuẩn loại|"
                 r"Nhóm bệnh và nhóm chứng|Ca bệnh và cửa sổ đối chứng",
    "co_mau": r"Cỡ mẫu",
    "chon_mau": r"chọn mẫu|Tuyển mẫu",
    "phoi_nhiem": r"Phơi nhiễm|nhóm so sánh",
    "bien_so": r"Biến số|chỉ số nghiên cứu|Biến kết cục|Biến độc lập",
    "cong_cu": r"Công cụ|kỹ thuật thu thập|Bộ câu hỏi",
    "quy_trinh": r"Quy trình nghiên cứu|Các bước tiến hành",
    "sai_so": r"Sai số|Sai lệch|khống chế",
    "phan_tich": r"phân tích số liệu|phân tích thống kê|Xử lý và phân tích|KẾ HOẠCH PHÂN TÍCH",
    "dao_duc": r"Đạo đức|ĐỒNG Ý THAM GIA|MIỄN ĐỒNG THUẬN|Xung đột lợi ích",
    "du_kien_kq": r"DỰ KIẾN KẾT QUẢ|Kết quả theo mục tiêu|Đặc điểm đối tượng|Phân tích độ nhạy",
    "ban_luan": r"^(?!.*KẾT QUẢ).*bàn luận",
    "han_che": r"Hạn chế",
    "quan_ly_dl": r"quản lý dữ liệu|Quản trị dữ liệu",
    "kinh_phi": r"kinh phí|nguồn lực|THÔNG TIN CHUNG",
    "pho_bien": r"Đăng ký nghiên cứu|phổ biến",
    "phieu": r"PHIẾU (KHẢO SÁT|THU THẬP)|BỘ CÂU HỎI",
    "bang_bien": r"BẢNG BIẾN SỐ|MÃ HO[ÁA]",
    "danh_muc_ma": r"DANH MỤC MÃ",
    # 21/11/2026 (12 chuẩn thêm, `tieu_chi_chuan_de_cuong.py`)
    "dau": r"^ĐỀ CƯƠNG",  # khối mở đầu chứa tên đề tài; cộng với (bìa) trong `khoi_cua`
    "can_thiep": r"(^|\.\s+)Can thiệp|nhóm chứng|nhóm so sánh",
    "ngau_nhien": r"Ngẫu nhiên|giấu phân bổ|làm mù|Phân bổ",
    "nhan_luc": r"Nhân lực|phân công|Tổ chức thực hiện|Nhóm nghiên cứu",
    "tien_do": r"Tiến độ|KẾ HOẠCH THỰC HIỆN",
    "tiep_can": r"Cách tiếp cận|thu thập dữ liệu định tính",
    "nhom_nc": r"Nhóm nghiên cứu|phản tư|Người phỏng vấn|Nhân lực",
    "giam_sat": r"Giám sát|An toàn|biến cố",
    "tim_kiem": r"Chiến lược tìm|Nguồn (dữ liệu|thông tin)|tìm kiếm",
    "phu_luc_tim": r"PHỤ LỤC.*(TÌM KIẾM|CHIẾN LƯỢC)",
    "chon_nc": r"chọn lọc nghiên cứu|Lựa chọn nghiên cứu|Tiêu chuẩn lựa chọn nghiên cứu|Sàng lọc",
    "trich_xuat": r"Trích xuất|Công cụ và kỹ thuật thu thập|Quy trình nghiên cứu|Biến số",
    "nguy_co": r"nguy cơ sai lệch|Đánh giá chất lượng|Sai số|phân tích số liệu|phân tích thống kê",
    "tong_hop": r"Tổng hợp|phân tích gộp|Xử lý và phân tích|phân tích số liệu",
    "xet_nghiem": r"Xét nghiệm|tiêu chuẩn tham chiếu|chuẩn vàng",
    "kinh_te": r"kinh tế|chi phí",
    "trinh_bay_ca": r"Trình bày ca|Thông tin (người bệnh|bệnh nhân)|Ca lâm sàng|Bệnh sử",
    "du_bao": r"Biến dự báo|Yếu tố dự báo|kết cục dự báo",
    "tom_tat": r"^TÓM TẮT",
}
_DE_MUC_RE = re.compile(r"^(#{1,4})\s+(.*\S)\s*$", re.M)
#: Mục phương pháp không lấy bằng chứng ở Đặt vấn đề/Tổng quan (vd «1.2. Công cụ đo lường…» của tổng quan KHÔNG phải
#: công cụ của đề tài — từng làm CROSS 7a «đạt» nhờ đoạn tổng quan về SERVQUAL, 21/11/2026).
#: 02/12/2026: thêm «dau» — đề mục tên đề cương cấp 1 «# ĐỀ CƯƠNG TỔNG QUAN Ô/TỔNG QUAN HỆ THỐNG…» từng bị coi là
#: chương «Tổng quan tài liệu» (khớp `_CHUONG_MO_DAU`) nên rơi khỏi khối tiêu đề ⇒ mục «tiêu đề nêu thiết kế» của
#: PRIOR/PRISMA-P báo thiếu dù tiêu đề có ghi.
_PHAN_MO_DAU = frozenset({"bia", "dau", "dat_van_de", "tong_quan", "muc_tieu", "muc_tieu_nc"})
_CHUONG_MO_DAU = re.compile(r"ĐẶT VẤN ĐỀ|TỔNG QUAN", re.IGNORECASE)


@dataclass
class Phan:
    """Một khối của đề cương: từ đề mục tới đề mục cùng cấp hoặc cao hơn kế tiếp."""

    tieu_de: str
    dong_dau: int  # số dòng (1-based) của đề mục
    van: str
    chuong: str = ""  # tiêu đề cấp 1 bao ngoài (để loại Đặt vấn đề/Tổng quan khỏi mục phương pháp)
    ten_de_tai: bool = False  # đề mục là TÊN ĐỀ TÀI (đứng trước Thông tin chung/Đặt vấn đề) — không phải một phần


def tach_phan(md: str) -> List[Phan]:
    """Mọi khối đề mục của đề cương (cả khối lồng nhau)."""
    dong = md.split("\n")
    de_muc = [(i, len(m.group(1)), m.group(2)) for i, d in enumerate(dong) for m in [_DE_MUC_RE.match(d)] if m]
    ra = []
    chuong = ""
    for k, (i, cap, td) in enumerate(de_muc):
        if cap == 1:
            chuong = td
        het = len(dong)
        for j, cap2, _ in de_muc[k + 1:]:
            if cap2 <= cap:
                het = j
                break
        ra.append(Phan(td, i + 1, "\n".join(dong[i:het]), chuong))
    dau = de_muc[0][0] if de_muc else len(dong)
    # 21/11/2026: tên đề tài viết thành đề mục cấp 2 («## … THỬ NGHIỆM LÂM SÀNG NGẪU NHIÊN…», «… PHÂN TÍCH GỘP…») từng
    # bị nhận là phần «Ngẫu nhiên hoá»/«Tổng hợp» của phương pháp. Đề mục cấp ≥ 2 đứng trước đề mục mở đầu đầu tiên
    # là tên.
    for p in ra:
        if re.search(r"THÔNG TIN CHUNG|TÓM TẮT|ĐẶT VẤN ĐỀ|MỤC TIÊU|CHƯƠNG|DANH MỤC", p.tieu_de, re.IGNORECASE):
            break
        if not p.tieu_de.lstrip().upper().startswith("ĐỀ CƯƠNG") and p.chuong != p.tieu_de:
            p.ten_de_tai = True
    ra.insert(0, Phan("(bìa)", 1, "\n".join(dong[:dau])))
    return ra


def khoi_cua(cac_phan: Sequence[Phan], khoa: Sequence[str]) -> List[Phan]:
    """Các khối thuộc những phần đã nêu (không trùng lặp, bỏ khối nằm trọn trong khối đã chọn)."""
    chon: List[Phan] = []
    for k in khoa:
        if k == "bia":
            # «^TÓM TẮT»: «PHỤ LỤC A. TÓM TẮT KẾ HOẠCH PHÂN TÍCH» KHÔNG phải bìa (21/11/2026 — từng làm SPIRIT 3a lấy
            # bằng chứng «vai trò» từ bảng biến của phụ lục).
            chon += [p for p in cac_phan if p.tieu_de == "(bìa)"
                     or re.search(r"THÔNG TIN CHUNG|^TÓM TẮT", p.tieu_de, re.IGNORECASE)]
            continue
        if k == "dau":
            chon += [p for p in cac_phan if p.tieu_de == "(bìa)"]
        mau = re.compile(PHAN[k], re.IGNORECASE)
        mo_dau = k in _PHAN_MO_DAU
        chon += [p for p in cac_phan if p.tieu_de != "(bìa)" and mau.search(p.tieu_de) and not p.ten_de_tai
                 and (mo_dau or not _CHUONG_MO_DAU.search(p.chuong))]
    ra: List[Phan] = []
    for p in sorted(chon, key=lambda x: (x.dong_dau, -len(x.van))):
        het = p.dong_dau + p.van.count("\n")
        if any(q.dong_dau <= p.dong_dau and het <= q.dong_dau + q.van.count("\n") for q in ra):
            continue
        ra.append(p)
    return ra


# ───────────────────────────── mô hình mục kiểm ─────────────────────────────
@dataclass(frozen=True)
class YeuTo:
    """Một yếu tố phải có. `khi`: chỉ đòi khi biểu thức này khớp ở CẢ đề cương."""

    ten: str
    mau: str
    khi: Optional[str] = None
    de_muc: bool = False  # yếu tố «có tiểu mục» — được khớp cả dòng đề mục (vd «2.1.2. Tiêu chuẩn loại trừ»)
    #: (K18, bản thảo) yếu tố là SỐ LIỆU KẾT QUẢ — bản thảo chưa có số liệu thì bỏ qua và mục báo «chưa đo được»
    so_lieu: bool = False
    #: (K18) yếu tố CẤM: biểu thức không được xuất hiện trong câu khẳng định không trích dẫn, không rào đón
    #: (vd câu suy nhân quả từ thiết kế cắt ngang). Có ⇒ mục thiếu, kèm dòng bằng chứng.
    cam: bool = False
    #: (K18) NHÃN CẤU TRÚC («**Kết quả:**» của tóm tắt) — khớp cả khi nội dung sau nhãn còn ô trống; nội dung do yếu tố
    #: khác đo (vd `so_lieu`)
    nhan: bool = False
    #: (26/12/2026) chỉ tìm ở những phần này của mục. Mục đòi một ý ở NHIỀU chỗ cùng lúc (SAGER 2016: tên bài VÀ tóm tắt
    #: đều nêu giới tính) thì mỗi chỗ là một yếu tố; để trống ⇒ tìm ở mọi phần của mục
    phan: Tuple[str, ...] = ()
    #: (27/12/2026) che chữ chỉ giới tính giữ vai khác trước khi dò (`doc_gioi_tinh.CHE`), để «đã hiệu chỉnh tuổi, giới»
    #: không làm bằng chứng cho mục hỏi về phân tích theo giới tính; bằng chứng in ra vẫn là chữ gốc
    che: str = ""


@dataclass(frozen=True)
class MucKiem:
    chuan: str
    ma: str
    chu_de: str
    nguyen_van: Optional[str]
    tieu_chi: str
    phan: Tuple[str, ...]
    yeu_to: Tuple[YeuTo, ...]
    muc_do: str = "bat_buoc"
    ap_dung_khi: Optional[str] = None
    ly_do_dieu_kien: str = ""
    cung_doan: bool = False  # mọi yếu tố phải cùng một đoạn văn hoặc một dòng bảng
    chan: bool = True  # False = chuẩn chưa đối chiếu bảng gốc: mục thiếu chỉ báo `canh_bao`, không làm K17 đỏ
    #: lý do không chặn khác «chưa đối chiếu bảng gốc» (K18: mục chuẩn ghi «Consider…» — khuyến nghị, không bắt buộc)
    ly_do_khong_chan: str = ""


@dataclass
class KetQua:
    chuan: str
    ma: str
    chu_de: str
    tieu_chi: str
    muc_do: str
    trang_thai: str  # dat · thieu · canh_bao · khong_ap_dung · chua_do · bao_cao  (chua_do theo mục: K18 bản thảo)
    bang_chung: List[str] = field(default_factory=list)
    thieu: List[str] = field(default_factory=list)
    vi_tri: List[str] = field(default_factory=list)
    ly_do: str = ""
    nguyen_van: Optional[str] = None
    noi_bao_cao: str = ""  # (K18) chương và đoạn báo cáo mục này — cột của bảng kiểm nộp kèm bài


# ───────────────────────────── mẫu dùng chung ─────────────────────────────
NGAY = (r"(?:\b\d{1,2}/\d{1,2}/(?:19|20)\d{2}\b|\b\d{1,2}/(?:19|20)\d{2}\b|"
        r"\btháng\s+\d{1,2}(?:/|\s+năm\s+)(?:19|20)\d{2}"
        r"|\b(?:19|20)\d{2}\s*[–-]\s*(?:19|20)?\d{2}\b|\bnăm\s+(?:19|20)\d{2}\b)")
NOI = r"(?:Bệnh viện|\bKhoa\b|phòng khám|Trung tâm|Trạm y tế|cơ sở y tế|địa bàn)"
PHAN_TICH = (r"yếu tố liên quan|mối liên quan|liên quan (với|đến)|so sánh|hồi quy|tỷ số chênh|\bOR\b|\bPR\b|\bRR\b|"
             r"\bHR\b")
#: Tiền tố «@muc_tieu:» ⇒ điều kiện chỉ xét trong phần MỤC TIÊU / CÂU HỎI của đề cương (21/11/2026). Đo trên giả lập
#: cắt ngang MÔ TẢ: `PHAN_TICH` xét trên cả văn bản khớp chữ «OR» của chuỗi tìm PubMed, «liên quan đến» của câu đạo đức
#: và «so sánh» của phân tích độ nhạy ⇒ bộ kiểm đòi phơi nhiễm, giả thuyết, ước lượng thô/hiệu chỉnh cho một đề tài chỉ
#: ước lượng tỷ lệ. «Mục tiêu phân tích liên quan» (STROBE 3) là điều MỤC TIÊU nói, không phải điều văn bản nhắc tới.
MUC_TIEU_PHAN_TICH = "@muc_tieu:" + PHAN_TICH + r"|ảnh hưởng (đến|tới|của)|yếu tố nguy cơ"
DU_LIEU_THUONG_QUY = (r"\bHIS\b|bệnh án điện tử|hồ sơ bệnh án|phần mềm quản lý bệnh viện|dữ liệu (thu thập )?thường quy"
                      r"|cơ sở dữ liệu (quốc gia|bảo hiểm (y tế|xã hội))|trích xuất (dữ liệu|số liệu)")
KHAO_SAT = (r"tự điền|phát phiếu|phiếu khảo sát|bảng hỏi|thu thập (số liệu )?bằng bộ câu hỏi|"
            r"phỏng vấn (trực tiếp )?(người bệnh|đối tượng|bệnh nhân|người tham gia)")
CHON_TU_CSDL = (r"\bICD|khung mẫu.{0,120}(eHospital|\bHIS\b|phần mềm|cơ sở dữ liệu)|"
                r"(danh sách|quần thể).{0,60}(lấy|trích|lọc) (từ|trên) (eHospital|\bHIS\b|phần mềm|cơ sở dữ liệu)|"
                # 27/12/2026: «Trích toàn bộ hồ sơ đủ tiêu chuẩn từ cơ sở dữ liệu ngoại trú» là chọn từ cơ sở dữ liệu
                r"(trích|lấy|lọc|chọn) (toàn bộ|mọi|tất cả|các)?\s?(hồ sơ|bệnh án).{0,60}(từ|trên|trong) "
                r"(eHospital|\bHIS\b|phần mềm|cơ sở dữ liệu)")
MA_CHUAN = r"\bICD|mã ATC|mã (bệnh|thuốc|xét nghiệm)"
CONG_CU_DO = (r"\bCVI\b|giá trị nội dung|phỏng vấn nhận thức|phân tích nhân tố|Cronbach|độ tin cậy (nội tại|lặp lại)"
              r"|thích ứng (văn hoá|văn hóa|xuyên)")
# «ghép theo giới và nhóm tuổi…, 2 chứng : 1 ca» là ghép cặp dù không viết chữ «ghép cặp» (21/11/2026: bản cũ coi đề tài
# bệnh–chứng ghép là KHÔNG ghép ⇒ STROBE 6b/12d «không áp dụng» sai)
# 05/12/2026 (M7 bước 3, lượt trọn vòng ts2): «ghép cặp» còn là tên của PHÉP ĐO TRONG NGƯỜI — trước–sau ghép cặp, hiệu
# tỷ lệ/t/Wilcoxon ghép cặp, «matched-pairs data» (McNemar), «Ghép cặp: cùng người được đo hai lần». STROBE 6b/12d nói
# về GHÉP ĐỐI TƯỢNG KHÁC NHAU (phơi nhiễm–không phơi nhiễm, ca–chứng); bản cũ coi đề cương trước–sau là nghiên cứu
# ghép cặp ⇒ đòi «tiêu chí ghép; tỷ lệ ghép» không thể có. «ghép cặp theo/cá thể/tần suất/<số>» luôn là ghép đối tượng.
GHEP_CAP = (r"ghép cặp\s+(?:theo|cá thể|tần suất|\d)|(?<!trước–sau )(?<!trước-sau )(?<!trước sau )(?<!tỷ lệ )"
            r"(?<![\s(]t )(?<!Wilcoxon )(?<!\()ghép cặp(?!\s*\))(?!\s*:\s*cùng người)|bắt cặp|"
            r"ghép (theo|với)\b|\bmatching\b|\bmatched\b(?![\s-]pairs?\b)|\d+\s*chứng\s*(:\s*\d+\s*ca|(cho )?mỗi ca)")
# 02/12/2026: «ICC» chỉ là dấu hiệu chọn mẫu cụm khi CÙNG đoạn có «cụm»/hiệu ứng thiết kế. ICC còn là hệ số độ tin cậy
# giữa người đo (đồng thuận hai người trích, test–retest) — bản cũ `\bICC\b` trần làm đề cương BTM (chọn mẫu ngẫu nhiên
# đơn, «ICC hai chiều ngẫu nhiên, đồng thuận tuyệt đối, một người đo») bị coi là có chọn mẫu cụm ⇒ STROBE 12d «áp dụng»
# sai; giả lập cắt ngang 02/12 đỏ 12d chỉ vì câu độ tin cậy giữa người trích có chữ ICC.
_CUM_GAN = r"cụm|hiệu ứng thiết kế|design effect|cluster"
CUM = (r"chọn mẫu cụm|mẫu cụm|gom cụm|nhiều giai đoạn|phân tầng|tương quan nội cụm|"
       rf"\bICC\b(?=[^\n]{{0,200}}(?:{_CUM_GAN}))|(?:{_CUM_GAN})[^\n]{{0,200}}\bICC\b|hiệu ứng thiết kế")
LIEN_KET = r"liên kết (dữ liệu|cơ sở dữ liệu)|ghép nối (dữ liệu|cơ sở)|\blinkage\b"
TRUC_TUYEN = r"khảo sát trực tuyến|phiếu (điện tử|trực tuyến)|Google Forms|SurveyMonkey|biểu mẫu (điện tử|trực tuyến)"
THEO_DOI_DOC = r"theo dõi dọc|nhiều lần (đo|khảo sát)|khảo sát lặp lại"
# Đánh giá kinh tế đầy đủ (CEA/CUA/CBA) ⇒ CHEERS 2022. Phân tích TÁC ĐỘNG NGÂN SÁCH (BIA) báo cáo theo ISPOR BIA GPP II
# 2014 (PMID 24438712), KHÔNG theo CHEERS (agent kinh-te-y-te M7) — BIA đứng riêng ⇒ ⚪ cho tới khi có tiêu chí.
KINH_TE = (r"chi phí[\s–-]*(hiệu quả|thoả dụng|thỏa dụng|lợi ích)|\bICER\b|\bQALY\b|\bDALY\b|tối thiểu hoá chi phí|"
           r"\b(CEA|CUA|CBA)\b")
TAC_DONG_NGAN_SACH = r"tác động ngân sách|\bBIA\b|budget impact"
DINH_TINH_CP = (r"phỏng vấn sâu|thảo luận nhóm (tập trung|có trọng tâm)|nhóm tiêu điểm|focus group|phân tích chủ đề|"
                r"mã ho[áa] chủ đề|thematic analysis")
HON_HOP = r"phương pháp hỗn hợp|hỗn hợp (định tính|định lượng)|mixed[\s-]methods|cấu phần (định tính|định lượng)"
#: (22/11/2026) thử nghiệm NGẪU NHIÊN THEO CỤM ⇒ CONSORT 2010 mở rộng cho thử nghiệm cụm (Campbell 2012, PMID 22951546);
#: thử nghiệm KHÔNG KÉM HƠN/TƯƠNG ĐƯƠNG ⇒ CONSORT 2010 mở rộng NI (Piaggio 2012, PMID 23268518). Chỉ áp cho mã «rct».
CUM_NGAU_NHIEN = (r"ngẫu nhiên (ho[áa] )?theo cụm|thử nghiệm (ngẫu nhiên )?theo cụm|"
                  r"cluster[\s-]randomi[sz]")
KHONG_KEM_HON = r"không kém hơn|non-?inferiority|thử nghiệm tương đương|equivalence trial"
# 13/12/2026 — phần mở rộng CÓ ĐIỀU KIỆN bổ sung sau bản rà soát hệ 10 cổng (kiểm chứng trên Mac, nguồn tra PubMed
# 13/12/2026, kiểm rút bài OK): SPIRIT-PRO 2018 · CONSORT pilot/feasibility 2016 · SAGER 2016 · GRIPP2 2017 · CHART
# 2025. Chỉ đọc văn bản đề tài tự nêu thiết kế (`van_thiet_ke_de_tai`) — câu ở Đặt vấn đề/Tổng quan («mức hài lòng
# khác biệt theo giới [11]» của C1a) hay tên bài trong danh mục tham khảo không kích hoạt.
#: Kết cục do người bệnh tự báo cáo (PRO): tên gọi + các bộ PROM thông dụng.
KET_CUC_PRO = (r"kết cục (?:do |mà )?(?:người bệnh|bệnh nhân) (?:tự )?báo cáo|patient[\s-]*reported outcomes?|"
               r"(?<![\w-])e?PROMs?(?![\w-])|(?<![\w-])ePRO(?![\w-])|chất lượng (?:cuộc )?sống liên quan (?:đến |tới )?"
               r"sức kho[ẻe]|(?<![\w-])(?:EQ-5D(?:-5L|-3L)?|SF-36|SF-12|PROMIS|KDQOL|EORTC QLQ-C30)(?![\w-])")
#: Thử nghiệm ngẫu nhiên thí điểm/khả thi — KHÔNG phải «thử nghiệm thí điểm bộ câu hỏi/phiếu» (thử công cụ đo).
THI_DIEM_KHA_THI = (r"thử nghiệm (?:lâm sàng )?(?:ngẫu nhiên )?"
                    r"(?:thí điểm|khả thi)(?! (?:bộ câu hỏi|phiếu|công cụ|thang|"
                    r"bảng hỏi|quy trình thu thập))|(?<![\w-])(?:pilot|feasibility)(?: and feasibility)? "
                    r"(?:randomi[sz]ed )?(?:controlled )?trials?(?![\w-])")
#: Người bệnh/công chúng tham gia VÀO NGHIÊN CỨU (PPI — GRIPP2), không phải «người bệnh tham gia quyết định điều trị».
SU_THAM_GIA_NGUOI_BENH = (r"(?:sự )?tham gia của (?:người bệnh|bệnh nhân|cộng đồng|công chúng|người dân|đại diện người "
                          r"bệnh)[^.;:\n|]{0,40}?(?:thiết kế|xây dựng|triển khai|diễn giải|phổ biến|giám sát) "
                          r"(?:nghiên cứu|đề cương|đề tài|kết quả)|patient and public involvement|"
                          r"nhóm (?:tư vấn|cố vấn) (?:người bệnh|bệnh nhân|cộng đồng)")
#: Chatbot tư vấn sức khoẻ (CHART) — cần CẢ chatbot lẫn ngữ cảnh tư vấn/trả lời câu hỏi sức khoẻ.
CHATBOT = (r"(?<![\w-])chat ?bots?(?![\w-])|trợ lý ảo|tác tử hội thoại|conversational agents?|"
           r"(?<![\w-])chat ?gpt(?![\w-])")
TU_VAN_SUC_KHOE = (r"tư vấn (?:sức kho[ẻe]|y (?:khoa|tế)|điều trị)|lời khuyên (?:sức kho[ẻe]|y (?:khoa|tế))|"
                   r"health advice|(?:trả lời|giải đáp) (?:các )?câu hỏi (?:về )?(?:sức kho[ẻe]|y (?:khoa|tế)|bệnh)")

_TK_STROBE = {"cross_sectional": "cat_ngang", "cohort": "thuan_tap", "case_control": "benh_chung"}


def _y(ten: str, mau: str, khi: Optional[str] = None, de_muc: bool = False, *, so_lieu: bool = False,
       cam: bool = False, nhan: bool = False, phan: Tuple[str, ...] = (), che: str = "") -> YeuTo:
    return YeuTo(ten, mau, khi, de_muc, so_lieu, cam, nhan, phan, che)


# ─────────────── STROBE 2007: tiêu chí kiểm ở ĐỀ CƯƠNG (khoá = (mã, thiết kế|chung)) ───────────────
# (phần, mức độ, tiêu chí tiếng Việt, yếu tố, áp dụng khi, lý do điều kiện)
_STROBE_TIEU_CHI: Dict[Tuple[str, str], tuple] = {
    ("1a", "chung"): ((), "bao_cao", "Tiêu đề hoặc tóm tắt bài báo nêu thiết kế bằng thuật ngữ thông dụng.", ()),
    ("1b", "chung"): ((), "bao_cao", "Tóm tắt bài báo cân đối giữa việc đã làm và kết quả.", ()),
    ("2", "chung"): (("dat_van_de", "tong_quan"), "bat_buoc",
                     "Nêu cơ sở khoa học có trích dẫn và lý do thực hiện (khoảng trống cần lấp).",
                     (_y("trích dẫn nguồn", r"\[\d+(?:[,–-]\s*\d+)*\]"),
                      _y("lý do/khoảng trống", r"khoảng trống|chưa (có|thấy|được)|cần (thiết|có)"))),
    ("3", "chung"): (("muc_tieu", "cau_hoi"), "bat_buoc",
                     "Nêu mục tiêu cụ thể; mục tiêu phân tích liên quan phải kèm giả thuyết định trước.",
                     (_y("mục tiêu cụ thể", r"^[ \t]*(?:\d[.)]|-|\*)[ \t]*[*_]*[ \t]*(?:MT\d+[ \t]*:[ \t]*)?(?:Mô tả|"
                                            r"Xác định|Phân tích|Đánh giá|"
                                          # «Ước lượng» (04/12/2026, kịch bản ITS: «Ước lượng thay đổi mức…»)
                                          r"So sánh|Ước tính|Ước lượng|Khảo sát|Xây dựng|Kiểm định)"),
                      _y("giả thuyết định trước", r"giả thuyết|\bH[0₀1₁]\b", khi=MUC_TIEU_PHAN_TICH))),
    ("4", "chung"): (("thiet_ke",), "bat_buoc",
                     "Nêu các yếu tố then chốt của thiết kế: tên thiết kế và hướng thời gian thu thập.",
                     # «chuỗi thời gian ngắt quãng» (04/12/2026): biến thể ITS báo theo STROBE của mã chuỗi.
                     # 06/12/2026 (M7, trọn vòng `cohort_quasi`): can thiệp có nhóm chứng không ngẫu nhiên (bán thực
                     # nghiệm) chạy trên khuôn thuần tập nhưng tên thiết kế đúng là tên của biến thể — gọi «thuần tập»
                     # là sai tên; «không ngẫu nhiên» trơn không đủ (phải là tên thiết kế can thiệp)
                     # 08/12/2026 (trọn vòng `cohort_mot_nhanh`): thử nghiệm can thiệp MỘT NHÁNH (biến thể single_arm)
                     # cũng chạy trên khuôn thuần tập — tên đúng là tên biến thể; «một nhánh» trơn không đủ
                     (_y("tên thiết kế", r"cắt ngang|thuần tập|bệnh[\s–-]*chứng|chuỗi thời gian ngắt quãng|"
                                         r"can thiệp (có nhóm chứng )?không ngẫu nhiên|bán thực nghiệm|"
                                         r"quasi[\s-]*experiment|thử nghiệm (can thiệp )?một nhánh|"
                                         r"single[\s-]*arm|"
                                         # 08/12/2026 (trọn vòng `cross_sectional_chuoi_ca`): đề cương ghi đúng
                                         # «chuỗi ca (case series)» mà mục 4 báo thiếu tên thiết kế
                                         r"chuỗi ca|case[\s–-]*series|"
                                         # 10/12/2026 (YC-06, trọn vòng `cross_sectional_mr`): tên biến thể
                                         r"ngẫu nhiên Mendel|mendelian randomi[sz]ation|"
                                         # 17/12/2026 (loại 9/23, trọn vòng `case_control_ca_bat_cheo`): ca bắt chéo
                                         # chạy trên khuôn bệnh–chứng — tên đúng là tên biến thể (STROBE 2007)
                                         r"ca bắt chéo|case[\s–-]*crossover|"
                                         # 17/12/2026 (loại 11/23, trọn vòng `cross_sectional_sinh_thai`): đơn vị
                                         # phân tích là khu vực — tên đúng là tên biến thể (STROBE 2007)
                                         r"(nghiên cứu|thiết kế|phân tích) sinh thái|"
                                         r"ecologic(al)? (study|design|analysis)|"
                                         # 17/12/2026 (loại 12/23, trọn vòng `case_control_di_truyen`):
                                         # liên quan di truyền chạy trên khuôn bệnh–chứng — tên đúng là tên
                                         # biến thể (STREGA 2009 mục 4)
                                         r"liên quan di truyền|genetic[\s–-]*association"),
                      _y("hướng thời gian", r"hồi cứu|tiến cứu|(một|cùng) thời điểm|theo dõi"))),
    ("5", "chung"): (("dia_diem", "thiet_ke"), "bat_buoc",
                     "Nêu nơi thực hiện và các mốc ngày cụ thể, gồm giai đoạn tuyển chọn/thu thập.",
                     (_y("nơi thực hiện", NOI), _y("mốc ngày cụ thể", NGAY),
                      _y("giai đoạn thu thập", r"thu thập|tuyển|lấy mẫu|trích xuất|khảo sát"))),
    ("6a", "cat_ngang"): (("doi_tuong", "chon_mau"), "bat_buoc",
                          "Nêu tiêu chuẩn chọn, tiêu chuẩn loại, nguồn và cách chọn người tham gia.",
                          (_y("tiêu chuẩn chọn", r"Tiêu chuẩn (lựa )?chọn", de_muc=True),
                           _y("tiêu chuẩn loại", r"Tiêu chuẩn loại", de_muc=True),
                           _y("cách chọn người tham gia",
                              r"chọn mẫu|lấy mẫu|ngẫu nhiên|thuận tiện|toàn bộ|liên tiếp|hệ thống"))),
    ("6a", "thuan_tap"): (("doi_tuong", "chon_mau", "quy_trinh"), "bat_buoc",
                          "Nêu tiêu chuẩn chọn/loại, nguồn và cách chọn người tham gia, và cách theo dõi.",
                          (_y("tiêu chuẩn chọn", r"Tiêu chuẩn (lựa )?chọn", de_muc=True),
                           _y("tiêu chuẩn loại", r"Tiêu chuẩn loại", de_muc=True),
                           _y("cách chọn người tham gia", r"chọn mẫu|lấy mẫu|ngẫu nhiên|toàn bộ|liên tiếp"),
                           _y("cách theo dõi", r"theo dõi|tái khám|kết thúc theo dõi"))),
    ("6a", "benh_chung"): (("doi_tuong", "chon_mau"), "bat_buoc",
                           "Nêu tiêu chuẩn chọn, cách xác định ca, cách chọn chứng và lý do chọn.",
                           (_y("tiêu chuẩn chọn", r"Tiêu chuẩn (lựa )?chọn", de_muc=True),
                            _y("cách xác định ca", r"nhóm bệnh|ca bệnh|định nghĩa ca|xác định ca"),
                            _y("cách chọn chứng", r"nhóm chứng|chọn chứng"),
                            _y("lý do chọn ca và chứng", r"lý do (chọn|lựa chọn)|nhằm|"
                                                        r"để (bảo đảm|tránh|đại diện|nhóm chứng)|"
                                                        r"đại diện cho (quần thể|phân bố)"))),
    ("6b", "thuan_tap"): (("doi_tuong", "chon_mau", "phoi_nhiem"), "bat_buoc",
                          "Nghiên cứu ghép cặp: nêu tiêu chí ghép và số người phơi nhiễm/không phơi nhiễm.",
                          (_y("tiêu chí ghép", r"ghép (cặp )?theo|tiêu chí ghép|bắt cặp theo"),
                           _y("tỷ lệ ghép", r"\b\d\s*:\s*\d\b|tỷ lệ\s*\d")), GHEP_CAP, "có ghép cặp"),
    ("6b", "benh_chung"): (("doi_tuong", "chon_mau"), "bat_buoc",
                           "Nghiên cứu ghép cặp: nêu tiêu chí ghép và số chứng cho mỗi ca.",
                           (_y("tiêu chí ghép", r"ghép (cặp )?theo|tiêu chí ghép|bắt cặp theo"),
                            # «2 chứng : 1 ca» (cách viết của PI ở control_source) từng bị bỏ sót, 21/11/2026
                            _y("số chứng mỗi ca", r"\b\d\s*:\s*\d\b|\d+ chứng (cho )?mỗi ca|"
                                                  r"\d+\s*chứng\s*:\s*\d+\s*ca")),
                            GHEP_CAP, "có ghép cặp"),
    ("7", "chung"): (("bien_so", "bang_bien", "phoi_nhiem"), "bat_buoc",
                     "Định nghĩa rõ kết cục, phơi nhiễm/biến độc lập, yếu tố nhiễu, biến điều chỉnh tác động (khi có)"
                     " và"
                     " tiêu chuẩn chẩn đoán.",
                     (_y("kết cục", r"kết cục|biến (phụ thuộc|kết quả)", de_muc=True),
                      _y("phơi nhiễm/biến độc lập", r"phơi nhiễm|biến độc lập|yếu tố", khi=MUC_TIEU_PHAN_TICH,
                         de_muc=True),
                      _y("yếu tố nhiễu", r"nhiễu|hiệu chỉnh", khi=MUC_TIEU_PHAN_TICH),
                      _y("biến điều chỉnh tác động", r"tương tác|điều chỉnh (tác động|hiệu ứng)|phân nhóm",
                         khi=r"(kiểm định|đánh giá|ước lượng) tương tác|số hạng tương tác|"
                             r"nhóm nhỏ (tiền định|xác định trước)|"
                             r"phân tích (nhóm nhỏ|phân nhóm) (tiền định|xác định trước)"),
                      _y("tiêu chuẩn chẩn đoán/định nghĩa", r"tiêu chuẩn chẩn đoán|định nghĩa|"
                                                            r"theo (KDIGO|ADA|WHO|ESC|Bộ Y tế)"))),
    ("8", "chung"): (("cong_cu", "quy_trinh", "bien_so"), "bat_buoc",
                     "Mỗi biến chính có nguồn dữ liệu và cách đo; nhiều nhóm thì nêu tính tương đồng của cách đo.",
                     (_y("nguồn dữ liệu", r"nguồn (dữ liệu|số liệu)|phỏng vấn|bộ câu hỏi|phiếu|hồ sơ bệnh án|\bHIS\b"
                                          r"|xét nghiệm|trích xuất"),
                      _y("cách đo", r"\bđo\b|đánh giá bằng|thang|định lượng|phương pháp|cách tính"),
                      _y("tương đồng cách đo giữa các nhóm",
                         r"cùng (một )?(cách|phương pháp|quy trình|công cụ|bộ câu hỏi|phiếu|định nghĩa)|cho cả (hai )?"
                         r"nhóm|như nhau|thống nhất|chuẩn hoá|chuẩn hóa",
                         khi=r"nhóm (so sánh|chứng|phơi nhiễm|không phơi nhiễm|can thiệp)"))),
    ("9", "chung"): (("sai_so",), "bat_buoc",
                     "Nêu cụ thể nguồn sai lệch tiềm tàng và biện pháp khống chế từng nguồn.",
                     (_y("nguồn sai lệch cụ thể", r"(sai số|sai lệch) (chọn|thông tin|nhớ lại|đo lường|phân loại)|"
                                                  r"nhiễu"),
                      _y("biện pháp khống chế",
                         r"khống chế|hạn chế|kiểm soát|biện pháp|tập huấn|chuẩn hoá|chuẩn hóa|nhập liệu kép")),
                         None, "", True),
    ("10", "chung"): (("co_mau",), "bat_buoc",
                      "Giải thích cách tính cỡ mẫu: công thức/phương pháp, tham số có nguồn, cỡ mẫu cuối cùng.",
                      (_y("công thức/phương pháp", r"công thức|Cochran|lực mẫu|độ chính xác|\bpower\b|Riley|\bEPV\b"
                                                   r"|n\s*=|toàn bộ"),
                       # p = 0,5 chọn có chủ đích để cỡ mẫu lớn nhất khi chưa có số liệu tại cơ sở là căn cứ hợp lệ
                       # (không phải tham số bịa) — 21/11/2026
                       _y("tham số có nguồn", r"\[\d+|tham khảo|nghiên cứu (trước|thử|của)|"
                                              r"p\s*=\s*0[,.]5\b.{0,100}(lớn nhất|tối đa|thận trọng)"),
                       # «điểm thời gian» (04/12/2026): đơn vị cỡ mẫu của chuỗi thời gian ngắt quãng (Turner 2021)
                       # «khu vực» (17/12/2026): đơn vị cỡ mẫu của nghiên cứu sinh thái
                       _y("cỡ mẫu cuối cùng", r"\d[\d.,]*\s*(người|bệnh nhân|đối tượng|hồ sơ|lượt|trường hợp|"
                                              r"điểm thời gian|khu vực)"))),
    ("11", "chung"): (("phan_tich", "bien_so", "bang_bien"), "bat_buoc",
                      "Nêu cách xử lý biến định lượng trong phân tích (giữ liên tục hay phân nhóm, ngưỡng và lý do).",
                      (_y("biến định lượng", r"định lượng|liên tục"),
                       _y("cách xử lý/ngưỡng", r"phân nhóm|ngưỡng|giữ (nguyên )?dạng liên tục|spline|mỗi \d+|"
                                               r"tuyến tính"),)),
    ("12a", "chung"): (("phan_tich",), "bat_buoc",
                       "Mô tả mọi phương pháp thống kê, gồm cách kiểm soát nhiễu khi có mục tiêu phân tích.",
                       (_y("phương pháp thống kê", r"hồi quy|kiểm định|chi bình phương|χ²|Mann|Wilcoxon|Fisher|logistic"
                                                 r"|Poisson|\bCox\b|khoảng tin cậy|KTC"),
                        _y("kiểm soát nhiễu", r"hiệu chỉnh|đa biến|\bDAG\b|gây nhiễu", khi=MUC_TIEU_PHAN_TICH))),
    ("12b", "chung"): (("phan_tich",), "bat_buoc", "Mô tả phương pháp phân tích nhóm nhỏ và tương tác.",
                       (_y("phương pháp nhóm nhỏ/tương tác", r"tương tác|nhóm nhỏ|số hạng|"
                                                             r"không có phân tích (phân nhóm|"
                                                             r"nhóm nhỏ)"),),
                       r"phân tích (nhóm nhỏ|phân nhóm|theo nhóm)|tương tác", "có kế hoạch phân tích nhóm nhỏ/tương"
                                                                              " tác"),
    ("12c", "chung"): (("phan_tich", "quan_ly_dl"), "bat_buoc", "Nêu cách xử lý dữ liệu thiếu.",
                       (_y("dữ liệu thiếu", r"(dữ liệu|số liệu|giá trị) thiếu|thiếu (dữ liệu|số liệu)|missing"),
                        _y("phương pháp xử lý", r"ca đầy đủ|complete case|đa quy|điền khuyết|imputation|MICE|"
                                               r"trường hợp đủ dữ liệu|gán|loại khỏi|phân tích (độ nhạy|nhạy cảm)|"
                                               r"bộ (dữ liệu )?đầy đủ")),
                                               None, "", True),
    ("12d", "thuan_tap"): (("phan_tich",), "bat_buoc", "Nêu cách xử lý mất theo dõi.",
                           (_y("xử lý mất theo dõi", r"mất theo dõi|kiểm duyệt|censor"),)),
    # 23/11/2026: ghép THEO TẦN SUẤT được «tính đến» bằng hiệu chỉnh theo các biến ghép trong logistic không điều kiện
    # (khung_de_tai.KIEU_GHEP) — bản cũ chỉ nhận «có điều kiện» nên đề tài ghép tần suất buộc phải viết sai phương pháp.
    ("12d", "benh_chung"): (("phan_tich",), "bat_buoc", "Nghiên cứu ghép cặp: nêu cách phân tích có tính đến ghép cặp.",
                            (_y("phân tích theo ghép cặp", r"có điều kiện|conditional|phân tầng theo cặp|"
                                                           r"hiệu chỉnh theo (?:các )?biến ghép"),),
                            GHEP_CAP, "có ghép cặp"),
    ("12d", "cat_ngang"): (("phan_tich", "co_mau", "chon_mau"), "bat_buoc",
                           "Chọn mẫu cụm/phân tầng hoặc dữ liệu gom cụm: nêu cách phân tích có tính đến chiến lược"
                           " chọn mẫu.",
                           (_y("phân tích tính chiến lược chọn mẫu", r"hiệu chỉnh (gom )?cụm|robust|\bGEE\b|"
                                                                     r"mô hình (hỗn hợp"
                                                                      r"|đa mức)|hiệu ứng thiết kế|"
                                                                      r"design effect|trọng số"
                                                                      r"|sandwich|ngẫu nhiên theo"),),
                           CUM, "có chọn mẫu cụm/phân tầng hoặc gom cụm"),
    ("12e", "chung"): (("phan_tich", "du_kien_kq"), "bat_buoc", "Mô tả các phân tích độ nhạy.",
                       (_y("phân tích độ nhạy", r"phân tích (độ nhạy|nhạy cảm)|sensitivity"),)),
    ("13a", "chung"): (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach",
                       "Lên kế hoạch báo cáo số người ở từng giai đoạn (đủ tiêu chuẩn, tham gia, phân tích).",
                       (_y("số người từng giai đoạn/sơ đồ", r"sơ đồ|lưu đồ|số (người|đối tượng|hồ sơ|lượt).{0,60}"
                                                           r"(đủ tiêu chuẩn|từ chối|bị loại|tham gia|phân tích)"),)),
    ("13b", "chung"): (("du_kien_kq", "quy_trinh", "chon_mau"), "ke_hoach",
                       "Lên kế hoạch ghi lý do không tham gia ở từng giai đoạn.",
                       (_y("lý do không tham gia", r"lý do (từ chối|không tham gia|bị loại|loại)|"
                                                   r"(từ chối|không tham gia|bị loại)[^.]{0,160}lý do"),)),
    ("13c", "chung"): ((), "bao_cao", "Cân nhắc dùng sơ đồ luồng khi báo cáo.", ()),
    ("14a", "chung"): (("du_kien_kq",), "ke_hoach", "Lên kế hoạch bảng đặc điểm người tham gia và yếu tố nhiễu.",
                       (_y("bảng đặc điểm", r"Đặc điểm (chung|đối tượng|nền)|đặc điểm của", de_muc=True),)),
    ("14b", "chung"): (("du_kien_kq", "phan_tich"), "ke_hoach",
                       "Lên kế hoạch báo cáo số người thiếu dữ liệu theo từng biến.",
                       (_y("dữ liệu thiếu theo biến", r"thiếu.{0,40}(từng|mỗi|theo) (biến|mục)|"
                                                      r"(từng|mỗi) (biến|mục).{0,40}thiếu"),)),
    ("14c", "thuan_tap"): (("du_kien_kq", "phan_tich"), "ke_hoach", "Lên kế hoạch tóm tắt thời gian theo dõi.",
                           (_y("thời gian theo dõi", r"thời gian theo dõi|người[\s-]năm"),)),
    ("15", "cat_ngang"): (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo số ca/tỷ lệ kết cục.",
                          (_y("số ca/tỷ lệ kết cục", r"tỷ lệ|số (ca|người)"),)),
    # 27/12/2026: bảng gốc cho báo số biến cố HOẶC số tóm tắt theo thời gian. Chuỗi thời gian và đo lặp báo số tóm tắt ở
    # từng thời điểm, kết cục là số đo báo ở lần đánh giá; cả ba không có số biến cố. Bệnh–chứng di truyền thì mức phơi
    # nhiễm là kiểu gen (STREGA 2009 mục 15)
    ("15", "thuan_tap"): (("du_kien_kq",), "ke_hoach",
                          "Lên kế hoạch báo cáo số biến cố hoặc số tóm tắt của kết cục theo thời gian.",
                          (_y("số biến cố hoặc số tóm tắt theo thời gian",
                              r"số biến cố|tỷ suất|người[\s-]năm|tích luỹ|tích lũy|(?:từng|mỗi) thời điểm|"
                              r"ở lần đánh giá"),)),
    ("15", "benh_chung"): (("du_kien_kq",), "ke_hoach", "Lên kế hoạch báo cáo số người theo mức phơi nhiễm.",
                           (_y("số theo mức phơi nhiễm", r"phơi nhiễm|kiểu gen|\balen\b"),)),
    ("16a", "chung"): (("du_kien_kq", "phan_tich"), "ke_hoach",
                       "Lên kế hoạch trình bày ước lượng thô và hiệu chỉnh kèm khoảng tin cậy, nêu biến hiệu chỉnh và"
                       " lý do.",
                       (_y("ước lượng thô", r"\bthô\b|chưa hiệu chỉnh|đơn biến"),
                        _y("ước lượng hiệu chỉnh", r"hiệu chỉnh"),
                        _y("khoảng tin cậy", r"KTC|khoảng tin cậy|\bCI\b")), MUC_TIEU_PHAN_TICH,
                       "có mục tiêu phân tích liên quan"),
    ("16b", "chung"): ((), "bao_cao", "Báo cáo ranh giới nhóm khi phân nhóm biến liên tục.", ()),
    ("16c", "chung"): ((), "bao_cao", "Cân nhắc chuyển nguy cơ tương đối thành nguy cơ tuyệt đối.", ()),
    ("17", "chung"): ((), "bao_cao", "Báo cáo các phân tích khác (đã lên kế hoạch ở 12b, 12e).", ()),
    ("18", "chung"): (("ban_luan",), "ke_hoach", "Lên kế hoạch bàn luận kết quả chính theo từng mục tiêu.",
                      (_y("bàn luận theo mục tiêu", r"mục tiêu", de_muc=True),)),
    ("19", "chung"): (("han_che", "ban_luan", "sai_so"), "ke_hoach",
                      "Bàn hạn chế: nguồn sai lệch hoặc thiếu chính xác, kèm chiều tác động có thể có.",
                      (_y("hạn chế/sai lệch", r"hạn chế|sai lệch|sai số"),
                       # 22/11/2026: «làm ước tính cao», «lệch theo cả hai hướng» (đoạn hạn chế bệnh–chứng giả lập) là
                       # cách viết chuẩn tiếng Việt của chiều tác động — mẫu cũ chỉ nhận «ước lượng» ⇒ báo thiếu nhầm
                       _y("chiều tác động của sai lệch", r"(ước lượng|ước tính|đánh giá) (quá )?(cao|thấp)|"
                                                         r"làm (ước (lượng|tính) )?(quá )?(tăng|giảm|cao|thấp)|"
                                                         r"thấp hơn thực tế|cao hơn thực tế|"
                                                         # 06/12/2026 (trọn vòng `cohort_quasi`): «kéo ước lượng về
                                                         # phía không» — sai lệch về phía giá trị không (toward the
                                                         # null) là chiều tác động
                                                         + DBSL.VE_GIA_TRI_KHONG +
                                                         r"|chiều|(cả )?hai hướng|hướng về")), None, "", True),
    ("20", "chung"): ((), "bao_cao", "Diễn giải thận trọng khi viết bài báo.", ()),
    ("21", "chung"): (("han_che", "ban_luan"), "ke_hoach", "Bàn phạm vi suy rộng (giá trị ngoại) của kết quả.",
                      (_y("suy rộng/giá trị ngoại", r"suy rộng|khái quát|giá trị ngoại|tính đại diện|áp dụng cho",
                          de_muc=True),)),
    ("22", "chung"): (("kinh_phi", "bia", "dao_duc"), "bat_buoc",
                      "Nêu nguồn kinh phí và vai trò của đơn vị tài trợ.",
                      (_y("nguồn kinh phí", r"kinh phí|nguồn (tài trợ|kinh phí)"),
                       _y("vai trò của đơn vị tài trợ",
                          r"vai trò (của )?(nhà |đơn vị )?tài trợ|không tham gia (vào )?(thiết kế|phân tích)|"
                          r"độc lập với|"
                          r"không can thiệp vào (thiết kế|phân tích|công bố)|tự túc|không có (nhà |đơn vị )?tài trợ|"
                          r"không đề nghị cấp kinh phí")), None, "", True),
}

# ─────────────── RECORD 2015 (khi dùng dữ liệu thu thập thường quy) ───────────────
_RECORD_TIEU_CHI: Dict[str, tuple] = {
    "1.1": ((), "bao_cao", "Tiêu đề/tóm tắt nêu loại dữ liệu và tên cơ sở dữ liệu.", ()),
    "1.2": ((), "bao_cao", "Tiêu đề/tóm tắt nêu vùng địa lý và khung thời gian.", ()),
    "1.3": ((), "bao_cao", "Tiêu đề/tóm tắt nêu việc liên kết cơ sở dữ liệu (nếu có).", ()),
    "6.1": (("doi_tuong", "chon_mau", "danh_muc_ma", "quy_trinh"), "bat_buoc",
            "Liệt kê chi tiết cách xác định quần thể từ dữ liệu (mã, điều kiện lọc, thuật toán).",
            (_y("mã/điều kiện lọc", r"\bICD|mã (bệnh|chẩn đoán|thuốc|xét nghiệm|ATC)|điều kiện lọc|truy vấn|"
                                    r"thuật toán"),),
            CHON_TU_CSDL, "quần thể được chọn từ cơ sở dữ liệu"),
    "6.2": (("doi_tuong", "danh_muc_ma", "sai_so", "bien_so"), "bat_buoc",
            "Dẫn nghiên cứu kiểm định mã/thuật toán chọn quần thể, hoặc mô tả cách tự kiểm định (vd đối chiếu mẫu hồ"
            " sơ).",
            (_y("kiểm định mã/thuật toán", r"(kiểm định|thẩm định|xác thực|đối chiếu|kiểm tra chéo).{0,80}"
                                           r"(mã|thuật toán|"
                                          r"hồ sơ)|(mã|thuật toán).{0,80}(kiểm định|thẩm định)|"
                                          r"độ (nhạy|đặc hiệu|chính xác) của (mã|thuật toán)"),),
            r"\bICD|mã (bệnh|chẩn đoán|thuốc|ATC)|thuật toán", "chọn quần thể bằng mã/thuật toán"),
    "6.3": (("quy_trinh", "du_kien_kq"), "ke_hoach", "Liên kết dữ liệu: dùng sơ đồ mô tả quá trình liên kết.",
            (_y("sơ đồ liên kết", r"sơ đồ|lưu đồ"),), LIEN_KET, "có liên kết cơ sở dữ liệu"),
    "7.1": (("bien_so", "bang_bien", "danh_muc_ma", "cong_cu"), "bat_buoc",
            "Cung cấp danh mục đầy đủ mã và thuật toán phân loại phơi nhiễm, kết cục, nhiễu lấy từ dữ liệu thường quy.",
            (_y("danh mục mã", r"danh mục mã|\bICD|mã (ATC|thuốc|xét nghiệm|bệnh)", khi=MA_CHUAN),
             _y("thuật toán/quy tắc phân loại", r"thuật toán|quy tắc (xác định|phân loại)|định nghĩa vận hành|"
                                              r"(được )?xác định (khi|bằng|là|theo)|bằng 1 khi|nhận giá trị|"
                                              r"khoảng thời gian.{0,60}từ .{0,160}đến"))),
    "12.1": (("quan_ly_dl", "cong_cu", "quy_trinh", "dao_duc"), "bat_buoc",
             "Nêu mức độ nhóm nghiên cứu được truy cập cơ sở dữ liệu dùng để tạo quần thể.",
             (_y("quyền truy cập dữ liệu", r"(quyền|được (cấp|phép)) truy cập|"
                                           r"truy xuất|người trích xuất|phân quyền"),)),
    "12.2": (("quan_ly_dl", "phan_tich", "quy_trinh", "cong_cu"), "bat_buoc", "Nêu phương pháp làm sạch dữ liệu.",
             (_y("làm sạch dữ liệu", r"làm sạch|kiểm tra (logic|tính hợp lệ|phạm vi)|giá trị (ngoại lai|bất thường)|"
                                    r"trùng lặp"),)),
    "12.3": (("quan_ly_dl", "quy_trinh"), "bat_buoc", "Nêu loại liên kết dữ liệu (cá nhân/cơ sở) và cách đánh giá"
                                                      " chất lượng liên kết.",
             (_y("mức liên kết", r"mức (cá nhân|cơ sở|người bệnh)|theo (mã|định danh) (người bệnh|bệnh nhân)"),
              _y("chất lượng liên kết", r"chất lượng (liên kết|ghép nối)|tỷ lệ (ghép|liên kết) (được|thành công)")),
             LIEN_KET, "có liên kết cơ sở dữ liệu"),
    "13.1": (("du_kien_kq", "quy_trinh", "chon_mau", "bien_so"), "ke_hoach",
             "Lên kế hoạch mô tả chọn quần thể, gồm lọc theo chất lượng và sẵn có của dữ liệu.",
             (_y("lọc theo chất lượng/sẵn có", r"(thiếu|không đủ|không có) (dữ liệu|xét nghiệm|kết quả)|"
                                               r"chất lượng dữ liệu|"
                                             r"bị loại|không ghép được|tỷ lệ (không )?ghép"),)),
    "19.1": (("han_che", "sai_so"), "ke_hoach",
             "Bàn hệ quả của việc dùng dữ liệu không được tạo ra cho câu hỏi nghiên cứu: phân loại sai, nhiễu không đo,"
             " dữ liệu thiếu.",
             (_y("dữ liệu không thu thập cho nghiên cứu", r"(không|chưa) (được )?(thu thập|ghi nhận|tạo) (cho|vì|nhằm)|"
                                                         r"thu thập thường quy|mục đích (lâm sàng|quản lý)|"
                                                         r"ghi nhận (thiếu|"
                                                         r"không đầy đủ)"),
              _y("phân loại sai/nhiễu không đo/thiếu", r"phân loại sai|sai (lệch )?(mã|phân loại)|"
                                                      r"nhiễu (không|chưa) đo|(dữ liệu|số liệu) thiếu"))),
    "22.1": (("pho_bien", "quan_ly_dl"), "bat_buoc",
             "Nêu cách tiếp cận đề cương, dữ liệu thô hoặc mã phân tích.",
             (_y("tài liệu được chia sẻ", r"đề cương|mã (phân tích|lập trình|lệnh|R)|script|dữ liệu (gốc|thô)|"
                                        r"bộ dữ liệu"),
              _y("cách tiếp cận", r"cung cấp|chia sẻ|truy cập|công bố|lưu (trữ|tại)|theo yêu cầu"))),
}

# ─────────────── CROSS 2021 (khảo sát bằng bộ câu hỏi) — KHÔNG lưu nguyên văn (© SGIM) ───────────────
# Chỉ các mục BỔ SUNG so với STROBE; mục trùng (thiết kế, đối tượng, khung thời gian, kết quả, hạn chế…) đã kiểm ở
# STROBE.
_CROSS_TIEU_CHI: Dict[str, tuple] = {
    "5a": ("Questionnaire description", ("cong_cu", "phieu"), "bat_buoc",
           "Mô tả bộ câu hỏi: số phần, số câu và tên các công cụ dùng.",
           (_y("số phần/số câu", r"\d+\s*(phần|câu|mục)"), _y("tên công cụ/nguồn bộ câu hỏi",
                                                              r"Mẫu số|Quyết định|thang|bộ câu hỏi (của|theo|dựa)"))),
    "5b": ("Instruments: validity and scoring", ("cong_cu",), "bat_buoc",
           "Với mỗi công cụ đo: quần thể mục tiêu, độ giá trị/độ tin cậy đã báo cáo, cách chấm điểm, nguồn tham chiếu.",
           (_y("cách chấm điểm/phân loại", r"cách tính điểm|chấm điểm|điểm (trung bình|tổng)|thang (Likert|\d)"),
            _y("độ giá trị/độ tin cậy", r"độ (giá trị|tin cậy)|Cronbach|\bCVI\b|kiểm định"),
            _y("nguồn tham chiếu", r"\[\d+"))),
    "5c": ("Pretesting", ("cong_cu", "quy_trinh"), "bat_buoc",
           "Mô tả thử nghiệm trước bộ câu hỏi: phương pháp, số lần, số người và đặc điểm người thử.",
           (_y("phương pháp thử trước", r"thử nghiệm|khảo sát thử|chạy thử|phỏng vấn nhận thức|pilot"),
            _y("số người thử", r"\d+\s*(người|đối tượng|người bệnh)"))),
    "5d": ("Full questionnaire provided", ("phieu",), "bat_buoc", "Cung cấp toàn bộ bộ câu hỏi (phụ lục).",
           (_y("phụ lục bộ câu hỏi", r"PHIẾU|BỘ CÂU HỎI|câu\s*[A-Z]?\d", de_muc=True),)),
    "6b": ("Sampling technique", ("chon_mau",), "bat_buoc",
           "Mô tả kỹ thuật chọn mẫu; chọn mẫu cụm thì nêu nơi lấy mẫu của từng cụm.",
           (_y("kỹ thuật chọn mẫu", r"ngẫu nhiên|hệ thống|thuận tiện|phân tầng|cụm|liên tiếp|toàn bộ"),)),
    "6d": ("Representativeness", ("chon_mau", "han_che", "sai_so"), "bat_buoc",
           "Nêu mức độ đại diện của mẫu cho quần thể nghiên cứu.",
           (_y("tính đại diện", r"đại diện|suy rộng|khái quát"),)),
    "7a": ("Mode of administration", ("quy_trinh", "cong_cu"), "bat_buoc",
           "Nêu hình thức phát phiếu, số lần liên hệ và nơi thực hiện khảo sát.",
           (_y("hình thức phát phiếu", r"tự điền|phỏng vấn|trực tuyến|phát phiếu|điều tra viên"),
            _y("nơi khảo sát", r"tại (khu vực|phòng|quầy|khoa|bàn)|nơi (khảo sát|phát phiếu)|khu vực"))),
    "7c": ("Data entry", ("quan_ly_dl", "quy_trinh", "sai_so"), "bat_buoc",
           "Nêu biện pháp giảm lỗi nhập liệu (khảo sát giấy) hoặc chống tham gia nhiều lần (khảo sát trực tuyến).",
           (_y("giảm lỗi nhập liệu/chống trùng", r"nhập liệu kép|nhập (hai|2) lần|kiểm tra (nhập liệu|logic)|"
                                                r"chống (trùng|tham gia nhiều lần)|đối chiếu"),)),
    "8": ("Study preparation", ("quy_trinh", "sai_so"), "bat_buoc",
          "Mô tả chuẩn bị trước khảo sát (tập huấn điều tra viên, thông báo khảo sát).",
          (_y("tập huấn/chuẩn bị", r"tập huấn|huấn luyện|hướng dẫn điều tra viên|chuẩn bị|chạy thử|diễn tập"),)),
    "9a": ("Ethical approval and consent", ("dao_duc",), "bat_buoc",
           "Nêu chấp thuận của Hội đồng Đạo đức và đồng thuận tham gia.",
           (_y("Hội đồng Đạo đức", r"Hội đồng (Đạo đức|đạo đức|Y đức|y đức)|ethics committee|\bIRB\b"),
            _y("đồng thuận", r"đồng (ý|thuận)|tự nguyện"))),
    "9c": ("Anonymity and confidentiality", ("dao_duc", "quan_ly_dl"), "bat_buoc",
           "Nêu tính ẩn danh, bảo mật và cơ chế chống truy cập trái phép.",
           (_y("ẩn danh/bảo mật", r"ẩn danh|bảo mật|khử định danh|mã hoá|mã hóa"),
            _y("chống truy cập trái phép", r"mật khẩu|phân quyền|quyền truy cập|tủ có khoá|tủ có khóa|"
                                           r"chỉ (nghiên cứu viên|"
                                          r"chủ nhiệm)"))),
    "10a": ("Statistical methods and software", ("phan_tich",), "bat_buoc",
            "Mô tả phương pháp thống kê và phần mềm phân tích.",
            (_y("phần mềm", r"phần mềm|\bSPSS\b|\bStata\b|\bSAS\b|\bR\s*(phiên bản|\d)|\bR\b"),)),
    "10b": ("Variable modification", ("phan_tich", "cong_cu", "bien_so"), "bat_buoc",
            "Nêu mọi biến đổi biến dùng trong phân tích (gộp mức, tính điểm, nhị phân hoá) kèm căn cứ.",
            (_y("biến đổi biến", r"gộp|nhị phân|mã hoá lại|mã hóa lại|tính điểm|chuyển (thành|đổi)|"
                                 r"định nghĩa “?hài lòng"),)),
    "10c": ("Missing data", ("phan_tich",), "bat_buoc",
            "Nêu tỷ lệ thiếu, cơ chế thiếu (MCAR/MAR/MNAR) và phương pháp xử lý.",
            (_y("cơ chế thiếu", r"\bMCAR\b|\bMAR\b|\bMNAR\b|ngẫu nhiên hoàn toàn|thiếu ngẫu nhiên|cơ chế|"
                                r"kiểu dữ liệu thiếu"),
             _y("phương pháp xử lý", r"đa quy|điền khuyết|imputation|MICE|ca đầy đủ|trường hợp đủ dữ liệu|"
                                    r"complete case|gán|bộ (dữ liệu )?đầy đủ")), None, "", True),
    "10d": ("Non-response error", ("phan_tich", "sai_so", "quy_trinh"), "bat_buoc",
            "Nêu cách xử lý sai số do không trả lời.",
            (_y("không trả lời/từ chối", r"không (trả lời|đáp ứng|tham gia)|từ chối|tỷ lệ đáp ứng"),)),
    "10e": ("Loss to follow-up (longitudinal)", ("phan_tich",), "bat_buoc",
            "Khảo sát dọc: nêu cách xử lý mất theo dõi.",
            (_y("mất theo dõi", r"mất theo dõi"),), THEO_DOI_DOC, "khảo sát dọc"),
    "10f": ("Weighting for non-representativeness", ("phan_tich",), "bat_buoc",
            "Nêu việc dùng trọng số/điểm xu hướng để điều chỉnh mẫu không đại diện, hoặc nêu rõ không dùng và lý do.",
            (_y("trọng số/điều chỉnh", r"trọng số|điểm xu hướng|propensity|hậu phân tầng|"
                                       r"không (dùng|áp dụng) trọng số"),)),
    "10g": ("Sensitivity analysis", ("phan_tich",), "bat_buoc", "Mô tả phân tích độ nhạy.",
            (_y("phân tích độ nhạy", r"phân tích (độ nhạy|nhạy cảm)"),)),
    "11c": ("Response rate", ("du_kien_kq", "phan_tich", "quy_trinh"), "ke_hoach",
            "Lên kế hoạch báo cáo tỷ lệ đáp ứng kèm định nghĩa hoặc công thức tính.",
            (_y("tỷ lệ đáp ứng", r"tỷ lệ (đáp ứng|trả lời|tham gia)"),
             _y("định nghĩa/công thức", r"=|/\s*(tổng )?số|chia|trên tổng|công thức|được tính|định nghĩa")),
             None, "", True),
    "11d": ("Unique visitors (web)", ("phan_tich", "quy_trinh"), "ke_hoach",
            "Khảo sát trực tuyến: định nghĩa người truy cập duy nhất và các tỷ lệ xem/tham gia/hoàn thành.",
            (_y("người truy cập duy nhất", r"duy nhất|truy cập"),), TRUC_TUYEN, "khảo sát trực tuyến"),
    "13b": ("Model building and fit", ("phan_tich",), "bat_buoc",
            "Phân tích đa biến: nêu quá trình dựng mô hình, chỉ số phù hợp và giả định của mô hình.",
            (_y("dựng mô hình/chọn biến", r"chọn biến|đưa vào mô hình|\bDAG\b|dựng mô hình|xây dựng mô hình"),
             _y("độ phù hợp/giả định", r"phù hợp|giả định|Hosmer|Brant|đa cộng tuyến|\bVIF\b|tỷ lệ chênh tỷ lệ")),
            r"đa biến|hồi quy", "có phân tích đa biến", True),
    "17": ("Role of funder", ("kinh_phi", "bia", "dao_duc"), "bat_buoc",
           "Nêu vai trò của tổ chức tài trợ trong thiết kế, thực hiện và phân tích.",
           (_y("vai trò tài trợ", r"vai trò (của )?(nhà |đơn vị )?tài trợ|không tham gia (vào )?(thiết kế|phân tích)|"
                                 r"độc lập với|không can thiệp vào (thiết kế|phân tích|công bố)|tự túc|"
                                 r"không có (nhà |đơn vị )?tài trợ|"
                                 r"không đề nghị cấp kinh phí"),)),
    "18": ("Conflict of interest", ("dao_duc", "bia", "kinh_phi"), "bat_buoc", "Khai báo xung đột lợi ích tiềm tàng.",
           (_y("xung đột lợi ích", r"xung đột lợi ích"),)),
}

# ─────────────── Chuẩn Việt Nam (mọi thiết kế) ───────────────
# Căn cứ đã đối chiếu nguyên văn ở `can_cu_dao_duc.py` (TT43/2024/TT-BYT Điều 7 khoản 1 điểm b; Điều 16 khoản 6) và
# danh mục chuẩn của G2 (`g2_quality_gate.py`: Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP).
MIEN_DONG_THUAN = r"miễn (lấy |thu thập )?(sự |phiếu )?đồng (ý|thuận)|MIỄN ĐỒNG THUẬN"
_VN_TIEU_CHI: Dict[str, tuple] = {
    "TT43-HĐĐ": ("Thông tư 43/2024/TT-BYT — chấp thuận của Hội đồng Đạo đức", ("dao_duc",), "bat_buoc",
                 "Nêu đề tài chỉ được thực hiện sau khi Hội đồng Đạo đức chấp thuận.",
                 (_y("chấp thuận của Hội đồng", r"(chấp thuận|thông qua|phê duyệt) của Hội đồng|"
                                                r"Hội đồng (Đạo đức|đạo đức)"
                                               r".{0,80}(chấp thuận|thông qua|phê duyệt)"),), None, ""),
    "TT43-Đ7.1b": ("Thông tư 43/2024/TT-BYT, Điều 7 khoản 1 điểm b — miễn đồng thuận", ("dao_duc",), "bat_buoc",
                   "Xin miễn đồng thuận: nêu căn cứ Điều 7 khoản 1 điểm b và lý do (nguy cơ tối thiểu, không khả thi"
                   " lấy"
                   " đồng thuận).",
                   (_y("căn cứ TT43 Điều 7", r"43/2024.{0,40}Điều 7|Điều 7.{0,40}43/2024"),
                    _y("lý do miễn", r"nguy cơ tối thiểu|không (khả thi|thể liên hệ)|"
                                     r"dữ liệu (sẵn có|hồi cứu)|hồi cứu")),
                   MIEN_DONG_THUAN, "xin miễn đồng thuận"),
    "TT43-ĐỒNG-THUẬN": ("Thông tư 43/2024/TT-BYT — bản thông tin và phiếu đồng ý", ("dao_duc",), "bat_buoc",
                        "Không xin miễn: có bản thông tin cho người tham gia và phiếu tình nguyện/đồng ý.",
                        (_y("bản thông tin + phiếu đồng ý", r"phiếu (đồng ý|tình nguyện|chấp thuận)|bản thông tin"),),
                        "!" + MIEN_DONG_THUAN, "không xin miễn đồng thuận"),
    "TT43-Đ16.6": ("Thông tư 43/2024/TT-BYT, Điều 16 khoản 6 — thẩm định rút gọn", ("dao_duc",), "bat_buoc",
                   "Đề nghị thẩm định rút gọn: nêu nghiên cứu có nguy cơ tối thiểu.",
                   (_y("nguy cơ tối thiểu", r"nguy cơ tối thiểu"),), r"rút gọn", "đề nghị thẩm định rút gọn"),
    "DLCN": ("Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP — bảo vệ dữ liệu cá nhân", ("dao_duc", "quan_ly_dl"),
             "bat_buoc", "Nêu biện pháp bảo vệ dữ liệu cá nhân: khử định danh/mã hoá, giới hạn quyền truy cập, nơi"
                         " lưu trữ.",
             (_y("khử định danh/mã hoá", r"khử định danh|ẩn danh|mã hoá|mã hóa|mã số (thay|nghiên cứu)"),
              _y("giới hạn truy cập", r"quyền truy cập|phân quyền|mật khẩu|"
                                      r"chỉ (nghiên cứu viên|chủ nhiệm|nhóm nghiên cứu)"),
              _y("nơi lưu trữ", r"lưu (trữ|tại)|máy (tính|chủ)|tủ có kho[áa]")), None, ""),
}

# ─────────────── chuẩn theo thiết kế ───────────────
CHUAN_CO_SO: Dict[str, Tuple[str, ...]] = {
    "cross_sectional": ("STROBE 2007",), "cohort": ("STROBE 2007",), "case_control": ("STROBE 2007",),
    "rct": ("SPIRIT 2025",), "systematic_review": ("PRISMA-P 2015",), "diagnostic": ("STARD 2015",),
    "prediction": ("TRIPOD+AI 2024",), "qualitative": ("COREQ 2007", "SRQR 2014"), "mixed_methods": ("GRAMMS 2008",),
    "quality_improvement": ("SQUIRE 2.0",), "economic": ("CHEERS 2022",), "non_randomized": ("TREND 2004",),
    "case_report": ("CARE 2013",),
}
#: Chuẩn có điều kiện: (tên, biểu thức trên cả đề cương, lý do).
CHUAN_DIEU_KIEN: Tuple[Tuple[str, str, str], ...] = (
    ("RECORD 2015", DU_LIEU_THUONG_QUY, "dùng dữ liệu thu thập thường quy (HIS/hồ sơ bệnh án điện tử)"),
    ("CROSS 2021", KHAO_SAT, "khảo sát bằng bộ câu hỏi"),
    ("COSMIN 2021", (KHAO_SAT, CONG_CU_DO), "phát triển hoặc kiểm định bộ câu hỏi/thang đo"),
    ("CHEERS 2022", KINH_TE, "có cấu phần đánh giá kinh tế y tế"),
    ("COREQ 2007", DINH_TINH_CP, "có cấu phần định tính (phỏng vấn sâu/nhóm tiêu điểm)"),
    ("SRQR 2014", DINH_TINH_CP, "có cấu phần định tính (phỏng vấn sâu/nhóm tiêu điểm)"),
    ("GRAMMS 2008", HON_HOP, "kết hợp phương pháp định lượng và định tính"),
    ("ISPOR BIA GPP II 2014", TAC_DONG_NGAN_SACH, "có phân tích tác động ngân sách"),
    # 22/11/2026: chương tổng quan tài liệu của đề cương là tổng quan tường thuật ⇒ SANRA 2019 (tiêu chí ở
    # `tieu_chi_chuan_de_cuong.py`, mục 3 đối chiếu PRISMA-S); tổng quan hệ thống đã thoát sớm ở `chuan_ap_dung`
    ("SANRA 2019", r"^#{1,3}\s+(?:CHƯƠNG\s+\d+\.?\s+|\d+\.\s+)?TỔNG QUAN TÀI LIỆU\b",
     "đề cương có chương tổng quan tài liệu (tổng quan tường thuật)"),
)
#: Chuẩn có điều kiện CHỈ cho thử nghiệm ngẫu nhiên (mã «rct»): phần mở rộng của CONSORT 2010 cho thiết kế đặc thù. Đề
#: cương đo các mục phương pháp/kế hoạch của phần mở rộng trên phần tương ứng của đề cương SPIRIT (cỡ mẫu, ngẫu nhiên
#: hoá, đồng thuận, phân tích…). Tiêu chí: `tieu_chi_chuan_de_cuong._CONSORT_CUM` / `_CONSORT_NI`.
CHUAN_DIEU_KIEN_RCT: Tuple[Tuple[str, str, str], ...] = (
    ("CONSORT Cluster 2012", CUM_NGAU_NHIEN, "thử nghiệm ngẫu nhiên theo cụm"),
    ("CONSORT NI 2012", KHONG_KEM_HON, "thử nghiệm không kém hơn hoặc tương đương"),
)

# ═══════════ CHUẨN THEO CẤU PHẦN: trí tuệ nhân tạo · mô hình ngôn ngữ lớn · công bằng sức khoẻ (08/12/2026) ═══════════
# VÌ SAO (bác sĩ 08/12/2026, khi khoá hệ G7: «Với cổng G7 đạt các tiêu chuẩn tốt nhất,đạt tiêu chuẩn quốc tế hãy khoá
# cổng giúp tôi»; đối chiếu EQUATOR cùng ngày): chuẩn LÕI của K17/K18 đều là bản hiện hành, nhưng đề tài có cấu phần AI
# hay lấy công bằng sức khoẻ làm trọng tâm chỉ bị chấm theo chuẩn lõi — các mục riêng của phần mở rộng (bộ dữ liệu,
# phiên bản thuật toán, tương tác người–AI, phân tích ca lỗi, thiên lệch thuật toán; yếu tố công bằng PROGRESS-Plus…)
# không ai đo, đề cương vẫn lên xanh. Phần mở rộng (nguồn tra PubMed 08/12/2026):
#   STARD-AI 2025 — Sounderajah V et al. Nat Med 2025 (PMID 40954311; Author Correction PMID 42443516, không phải rút
#                   bài): 18 mục mới/sửa CỘNG THÊM vào STARD 2015 cho nghiên cứu chính xác chẩn đoán lấy AI làm xét
#                   nghiệm đánh giá.
#   SPIRIT-AI 2020 / CONSORT-AI 2020 — Cruz Rivera S et al. / Liu X et al. Nat Med 2020 (PMID 32908284 / 32908283):
#                   15 / 14 mục mới cho đề cương / báo cáo thử nghiệm có can thiệp chứa cấu phần AI.
#   TRIPOD-LLM 2025 — Gallifant J et al. Nat Med 2025 (PMID 39779929): phần mở rộng của TRIPOD+AI cho nghiên cứu dùng
#                   mô hình ngôn ngữ lớn, dạng mô-đun theo thiết kế/nhiệm vụ.
#   STROBE-Equity 2025 — Dewidar O et al. BMJ 2025 (PMID 40903054); JAMA Netw Open 2025 (PMID 40899932): nghiên cứu
#                   quan sát có trọng tâm công bằng sức khoẻ.
#   STROBE-EPIC 2026 — Murthy S et al. Ann Intern Med 2026 (PMID 42475690; đính chính PMID 42636454): nghiên cứu quan
#                   sát ước lượng tỷ lệ hiện mắc/mới mắc, 47 mục CỘNG THÊM vào STROBE (22/12/2026). Có bảng tiêu chí
#                   (`tieu_chi_chuan_de_cuong._STROBE_EPIC`) nên không «chưa đo được»; mức chặn theo đợt chuẩn
#                   (`CHUAN_THEO_DOT`).
# CÁCH ÁP: chỉ đọc văn bản đề tài tự nêu thiết kế (`van_thiet_ke_de_tai`: bỏ mở đầu, bàn luận, phụ lục, tài liệu tham
# khảo; K18 chỉ đưa vào Phương pháp + Tóm tắt). Lý do áp mang tiền tố «thiết kế …» ⇒ tính như chuẩn CƠ SỞ
# (`chuan_co_so_chua_do`): chưa có tiêu chí theo mục thì `loi_k17` báo lỗi CHẶN — khác CONSORT-ROUTINE (04/12, chỉ cảnh
# báo) vì các mục của những phần mở rộng này mô tả chính cấu phần định nghĩa đề tài (mô hình AI, tương tác người–AI,
# yếu tố công bằng): thiếu chúng thì chuẩn lõi không đo được điều cốt lõi nhất của đề tài. Fail-closed tới khi có bảng
# mục nguyên văn (`tieu_chi_chuan_de_cuong.CHUAN_CHUA_CO_NGUON`).
# BẪY ĐÃ GẶP (quét văn bản hai đề tài thật 08/12/2026): «ai» tiếng Việt (= người nào: «đã có ai ĐANG LÀM chưa?») — chữ
# AI chỉ nhận khi VIẾT HOA, đứng riêng; câu khai báo dùng công cụ AI hỗ trợ soạn thảo (ICMJE) không phải cấu phần nghiên
# cứu (kể cả «khai AI», nhờ công cụ phản biện); «TRIPOD+AI» là TÊN chuẩn, không phải cấu phần; «… được bàn luận theo
# hướng công bằng trong chăm sóc» (BTM) không phải mục tiêu về công bằng ⇒ công bằng chỉ tính khi nằm ở khối Mục tiêu
# hoặc cùng câu với «mục tiêu/nhằm/objective/aim». Lượt quét thứ hai (cả bản sao lưu, `qms/luu_tru/`) còn gặp:
# «Hội đồng Khoa học máy» (chứa «học máy»); câu QUẢN TRỊ đầu ra AI của chính hệ («| AI đề xuất | Gắn nhãn dự thảo…»,
# «Người kiểm tra đầu ra AI», «E. SỬ DỤNG CÔNG CỤ AI TRONG NGHIÊN CỨU», «thư mục Claude AI»); hàng bảng trích dẫn
# («| 41950426 | Large-scale AI analysis … |» — tên bài của nghiên cứu khác) ⇒ chữ viết tắt AI/LLM/ChatGPT phải có
# NGỮ CẢNH đối tượng nghiên cứu cùng câu, và câu quản trị/khai báo/trích dẫn bị loại (`_AI_HO_TRO_SOAN`). Phủ định đứng
# SAU thuật ngữ («AI không tham gia») cũng loại (`_PHU_DINH_SAU_CAU_PHAN`). Sau cả hai lượt: 0 kích hoạt trên toàn bộ
# văn bản Markdown của C1a và BTM; K17/K18 hai đề tài giống byte-cho-byte trước/sau thay đổi.
#: Thuật ngữ KỸ THUẬT (đủ để nhận cấu phần, không cần ngữ cảnh) và chữ VIẾT TẮT (chỉ nhận khi cùng câu có ngữ cảnh
#: đối tượng nghiên cứu `_NGU_CANH_DOI_TUONG`). «AI» chỉ nhận khi VIẾT HOA, đứng riêng, không dính «+» («TRIPOD+AI»).
_AI_KY_THUAT = re.compile(
    r"trí tuệ nhân tạo|(?<!khoa )học (?:máy|sâu)|mạng (?:nơ-?ron|thần kinh) (?:nhân tạo|tích chập|sâu)|"
    r"artificial intelligence|machine[- ]learning|deep[- ]learning|(?:convolutional )?neural networks?|"
    r"computer[- ]aided (?:detection|diagnosis)",
    re.IGNORECASE)
_AI_VIET_TAT = re.compile(r"(?<![\w+-])AI(?![\w+-])")
_LLM_KY_THUAT = re.compile(r"mô hình ngôn ngữ lớn|large language models?", re.IGNORECASE)
_LLM_VIET_TAT = re.compile(r"(?i:chat ?gpt|(?<![\w-])gpt-?\d)|(?<![\w+-])LLMs?(?![\w+-])")
_NGU_CANH_DOI_TUONG = re.compile(
    r"mô hình|thuật toán|hệ thống|phần mềm|xét nghiệm|index test|can thiệp|chẩn đoán|phân loại|phát hiện|sàng lọc|"
    r"đọc (?:ảnh|phim|kết quả|điện tâm đồ)|dự báo|dự đoán|độ nhạy|độ đặc hiệu|độ chính xác|AUC|câu trả lời|trả lời|"
    r"hiệu năng|based|assisted|accuracy|performance|prompt|lời nhắc", re.IGNORECASE)
#: Câu KHÔNG nói về cấu phần của đề tài: dùng công cụ AI để soạn/biên tập/dịch/phản biện văn bản (khai báo ICMJE), quản
#: trị đầu ra AI của hệ («AI đề xuất», «đầu ra AI», «công cụ AI», agent, Claude), tác giả, và dòng trích dẫn (chữ
#: PMID/DOI, ô bảng chỉ chứa số PMID 7–8 chữ số, mã DOI «10.xxxx/» — tên bài của nghiên cứu khác).
_AI_HO_TRO_SOAN = re.compile(r"soạn thảo|biên tập|chỉnh sửa (?:ngôn ngữ|văn phong|câu chữ)|hỗ trợ (?:viết|soạn|dịch)|"
                             r"dịch thuật|khai báo|(?<!triển )khai (?:\w+ ){0,2}(?:AI|trí tuệ)|ICMJE|văn phong|"
                             r"ngữ pháp|phản biện|\|\s*\d{7,8}\s*\||10\.\d{4,9}/|"
                             r"công cụ (?:AI|trí tuệ nhân tạo)|đầu ra (?:của )?AI|AI (?:đề xuất|soạn|sinh|hỗ trợ)|"
                             r"\bagent\b|Claude|tác giả|PMID|\bdoi\b|writing|editing|disclos|grammar", re.IGNORECASE)
_THUAT_NGU_CONG_BANG = (r"(?:bất bình đẳng|bất công bằng|công bằng|chênh lệch)\s+(?:về\s+|trong\s+)?"
                        r"(?:sức khỏe|sức khoẻ|y tế|chăm sóc|tiếp cận)|health (?:in)?equit\w*|"
                        r"(?:in)?equit(?:y|ies) in health|health (?:inequalit|disparit)\w*|PROGRESS-?Plus")
_MUC_TIEU_CUNG_CAU = r"(?:mục tiêu|nhằm|objectives?|aims?|câu hỏi nghiên cứu)\b[^\n]{0,160}?"
#: Phủ định đứng SAU thuật ngữ cấu phần, trong cùng mệnh đề: «AI không tham gia», «trí tuệ nhân tạo chưa được sử dụng»,
#: «AI was not used» — `_PHU_DINH_SAU` chung chỉ bắt «không áp dụng/ngoài phạm vi».
_PHU_DINH_SAU_CAU_PHAN = re.compile(
    r"^[^.;|]{0,30}?(?:\b(?:không|chưa)\s+(?:được\s+)?(?:tham gia|dùng|sử dụng|áp dụng)|"
    r"\b(?:is|was|were|are)\s+not\s+(?:used|involved|applied))", re.IGNORECASE)


def _khop_cau_phan(md: str, mau: "re.Pattern[str]", ngu_canh: "Optional[re.Pattern[str]]" = None) -> bool:
    """Có câu (dòng logic) nêu cấu phần `mau` như việc CỦA đề tài: bỏ câu quản trị/khai báo/trích dẫn
    (`_AI_HO_TRO_SOAN`), câu phủ định/giả định («không sử dụng trí tuệ nhân tạo», «… nếu cần») và nhãn ô còn trống —
    cùng luật với `co_dieu_kien`. `ngu_canh`: câu phải có thêm ngữ cảnh này (dùng cho chữ viết tắt)."""
    md = phang_hoa_ngat_dong(unicodedata.normalize("NFC", md))
    for m in mau.finditer(md):
        dau = md.rfind("\n", 0, m.start()) + 1
        cuoi = md.find("\n", m.end())
        cuoi = len(md) if cuoi < 0 else cuoi
        truoc, sau = md[dau:m.start()], md[m.end():cuoi]
        if _AI_HO_TRO_SOAN.search(md[dau:cuoi]):
            continue
        if ngu_canh is not None and not ngu_canh.search(md[dau:cuoi]):
            continue
        if (_PHU_DINH_TRUOC.search(truoc) or _PHU_DINH_SAU.search(sau) or _PHU_DINH_SAU_CAU_PHAN.search(sau)
                or _GIA_DINH_SAU.search(sau)):
            continue
        if o_trong_quanh(truoc + m.group(0) + sau, len(truoc)):
            continue
        return True
    return False


def co_cau_phan_ai(md: str) -> bool:
    """Đề tài có cấu phần trí tuệ nhân tạo (xét nghiệm đánh giá/can thiệp/mô hình là AI) — chỉ xét văn bản đề tài tự
    nêu thiết kế (`van_thiet_ke_de_tai`)."""
    van = van_thiet_ke_de_tai(md)
    return _khop_cau_phan(van, _AI_KY_THUAT) or _khop_cau_phan(van, _AI_VIET_TAT, _NGU_CANH_DOI_TUONG)


def co_cau_phan_llm(md: str) -> bool:
    """Đề tài phát triển/đánh giá/dùng mô hình ngôn ngữ lớn như một cấu phần nghiên cứu (`van_thiet_ke_de_tai`)."""
    van = van_thiet_ke_de_tai(md)
    return _khop_cau_phan(van, _LLM_KY_THUAT) or _khop_cau_phan(van, _LLM_VIET_TAT, _NGU_CANH_DOI_TUONG)


def cong_bang_la_trong_tam(md: str) -> bool:
    """Công bằng sức khoẻ là TRỌNG TÂM của đề tài: nêu ở khối Mục tiêu/Câu hỏi/Giả thuyết (kể cả khi khối đó nằm trong
    chương Đặt vấn đề), hoặc cùng câu với «mục tiêu/nhằm/objective/aim» trong văn bản đề tài tự nêu thiết kế (tóm tắt
    bản thảo không có đề mục Mục tiêu riêng)."""
    return (dieu_kien("@muc_tieu:" + _THUAT_NGU_CONG_BANG, md)
            or _khop_cau_phan(van_thiet_ke_de_tai(md),
                              re.compile(_MUC_TIEU_CUNG_CAU + "(?:" + _THUAT_NGU_CONG_BANG + ")", _C)))


# ─── STROBE-EPIC 2026: mục tiêu ước lượng TỶ LỆ HIỆN MẮC/MỚI MẮC (22/12/2026) ───
# Phạm vi của chuẩn (Murthy 2026, PMID 42475690): nghiên cứu quan sát sơ cấp mô tả tỷ lệ hiện mắc hoặc mới mắc của bệnh
# truyền nhiễm, bệnh không lây, chấn thương — kể cả biến chứng và tử vong. Tỷ lệ của QUÁ TRÌNH chăm sóc (được kê thuốc,
# đạt đích, tuân thủ, hài lòng) không phải tỷ lệ mắc ⇒ không kích hoạt. Chỉ đọc khối Mục tiêu (hoặc câu «mục tiêu/nhằm»
# ở bản thảo): tổng quan nào cũng trích tỷ lệ mắc của nghiên cứu khác. «Tỷ số tỷ lệ hiện mắc» (PR) là số đo liên quan.
_TEN_BENH_TY_LE = (
    r"(?:bệnh(?! nhân| viện| án| phòng| sử| lý)|hội chứng|rối loạn|đái tháo đường|ĐTĐ|tăng huyết áp|THA|trầm cảm|lo âu|"
    r"stress|mất ngủ|sa sút trí tuệ|suy (?:thận|tim|giáp|gan|hô hấp|dinh dưỡng|mòn|yếu)|nhiễm|viêm|ung thư|thừa cân|"
    r"béo phì|thiếu máu|loãng xương|đột quỵ|rung nhĩ|gút|gout|hen|COPD|lao|biến chứng|tử vong|tàn tật|chấn thương|"
    r"té ngã|ngã|đau)(?!\w)")
_TY_LE_QUA_TRINH = (
    r"(?!(?:(?! và | hoặc )[^.;,:\n—–()]){0,90}?(?:được (?:kê|điều trị|dùng|tư vấn|theo dõi|kiểm soát|xét nghiệm|"
    r"tầm soát|sàng lọc|quản lý|chăm sóc|tiêm)|đạt (?:mục tiêu|đích)|tuân thủ|hài lòng|kiểm soát|sử dụng|"
    r"dùng thuốc|kiến thức))")
# Câu nói chung về thiết kế (kiểu «chọn cắt ngang khi cần biết tỷ lệ hiện mắc của một trạng thái»)
# không phải mục tiêu của đề tài — gặp ở bản thảo giao thức cũ của C1a (22/12/2026).
_NOI_CHUNG = r"(?! của một (?:trạng thái|hiện tượng|tình trạng|kết cục|biến cố)(?!\w))"
TY_LE_MAC_BENH = (
    r"(?<!số )t[ỷỉ] lệ (?:(?:hiện|mới|đồng|từng|lưu hành) )?mắc(?!\w)" + _NOI_CHUNG
    + r"|(?<!số )t[ỷỉ] lệ (?:hiện hành|lưu hành)" + _NOI_CHUNG + r"|"
    r"t[ỷỉ] suất (?:hiện |mới )?mắc|(?:tần suất|mật độ|thực trạng|tình hình) (?:hiện |mới )?mắc(?!\w)|"
    r"\bprevalence\b(?! ratio)|\bincidence\b(?! rate ratio)|"
    r"(?<!số )t[ỷỉ] lệ (?:(?:người|bệnh nhân|đối tượng|trẻ|phụ nữ)[^.;:\n]{0,60}? (?:có|mắc|bị) )?"
    + _TEN_BENH_TY_LE + _TY_LE_QUA_TRINH)


def uoc_luong_ty_le_la_muc_tieu(md: str) -> bool:
    """Mục tiêu của đề tài là ước lượng tỷ lệ hiện mắc/mới mắc (kể cả biến chứng, tử vong): nêu ở khối Mục tiêu/Câu
    hỏi/Giả thuyết, hoặc cùng câu với «mục tiêu/nhằm/objective/aim» trong văn bản đề tài tự nêu thiết kế (bản thảo
    không có đề mục Mục tiêu riêng)."""
    return (dieu_kien("@muc_tieu:" + TY_LE_MAC_BENH, md)
            or _khop_cau_phan(van_thiet_ke_de_tai(md),
                              re.compile(_MUC_TIEU_CUNG_CAU + "(?:" + TY_LE_MAC_BENH + ")", _C)))


#: Chuẩn mới nối vào K17/K18 qua một ĐỢT CHUẨN (`config/dot_chuan_cong.json`, quy trình `dot_chuan.py`): đợt còn
#: «du_thao» (bác sĩ chưa duyệt chặn) ⇒ mục thiếu chỉ CẢNH BÁO kèm mã đợt; «hieu_luc»/«da_xu_ly» ⇒ chặn như mọi
#: chuẩn. Không đọc được sổ hoặc không có đợt ⇒ CHẶN (sổ hỏng không được làm chuẩn thôi chặn).
CHUAN_THEO_DOT: Dict[str, str] = {"STROBE-EPIC 2026": "DC-20261222-STROBE-EPIC",
                                  "SAGER 2016": "DC-20261226-SAGER-2016"}


def cho_dot_chuan(chuan: str) -> str:
    """Lý do mục thiếu của `chuan` chưa chặn vì đợt chuẩn còn dự thảo; "" ⇒ chặn bình thường."""
    ma = CHUAN_THEO_DOT.get(chuan)
    if not ma:
        return ""
    import dot_chuan as DC  # noqa: PLC0415 — nạp trễ: chỉ chuẩn thuộc đợt mới cần sổ đợt

    try:
        dot = DC.tim_dot(DC.doc_so(DC.TEP_SO), ma)
    except (OSError, ValueError):
        return ""
    if dot.get("trang_thai") != "du_thao":
        return ""
    # 27/12/2026: tình trạng duyệt đọc từ sổ; câu viết cứng «chờ bác sĩ duyệt» vẫn in sau khi bác sĩ đã quyết.
    return f"đợt chuẩn {ma} còn dự thảo ({dot['duyet']}) — chỉ cảnh báo, không tính là đạt"


_HO_QUAN_SAT = frozenset({"cross_sectional", "cohort", "case_control"})
#: (tên chuẩn đề cương, mã thiết kế áp dụng — None = mọi thiết kế có người tham gia, hàm điều kiện, lý do). K18 đổi
#: chuẩn đề cương sang chuẩn bài báo qua `tieu_chi_ban_thao.CHUAN_BAN_THAO` (SPIRIT-AI → CONSORT-AI).
CHUAN_THEO_CAU_PHAN: Tuple[Tuple[str, Optional[frozenset], Callable[[str], bool], str], ...] = (
    ("STARD-AI 2025", frozenset({"diagnostic"}), co_cau_phan_ai,
     "cấu phần AI — xét nghiệm đánh giá dùng trí tuệ nhân tạo (STARD-AI cộng thêm vào STARD 2015)"),
    ("SPIRIT-AI 2020", frozenset({"rct"}), co_cau_phan_ai,
     "cấu phần AI — can thiệp chứa trí tuệ nhân tạo (SPIRIT-AI cho đề cương, CONSORT-AI cho bài báo)"),
    ("TRIPOD-LLM 2025", None, co_cau_phan_llm,
     "cấu phần mô hình ngôn ngữ lớn (TRIPOD-LLM, phần mở rộng của TRIPOD+AI)"),
    ("STROBE-Equity 2025", _HO_QUAN_SAT, cong_bang_la_trong_tam,
     "công bằng sức khoẻ là trọng tâm của nghiên cứu quan sát (STROBE-Equity)"),
    ("STROBE-EPIC 2026", frozenset({"cross_sectional"}), uoc_luong_ty_le_la_muc_tieu,
     "mục tiêu ước lượng tỷ lệ hiện mắc/mới mắc (STROBE-EPIC cộng thêm vào STROBE 2007)"),
)


def chuan_theo_cau_phan(ma: str, md: str) -> List[Tuple[str, str]]:
    """[(tên chuẩn, lý do «thiết kế … · …»)] của các phần mở rộng theo cấu phần (`CHUAN_THEO_CAU_PHAN`); mỗi hàm điều
    kiện tự giới hạn vùng đọc."""
    return [(ten, f"thiết kế {ma} · {ly_do}") for ten, ho, ham, ly_do in CHUAN_THEO_CAU_PHAN
            if (ho is None or ma in ho) and ham(md)]


#: 13/12/2026 — phần mở rộng CÓ ĐIỀU KIỆN đọc trên văn bản thiết kế của đề tài (`van_thiet_ke_de_tai`): (tên chuẩn,
#: họ thiết kế áp dụng — None = mọi thiết kế có người tham gia, các biểu thức phải CÙNG có mặt, lý do). Lý do KHÔNG
#: mang tiền tố «thiết kế …» ⇒ chưa có tiêu chí theo mục thì ⚪ «chưa đo được» (`doi_chieu` → `chua_do`), KHÔNG chặn và
#: KHÔNG BAO GIỜ tính là đạt — như CONSORT-ROUTINE: thiết kế lõi (SPIRIT/CONSORT/STROBE…) vẫn đo đủ, phần mở rộng bổ
#: sung chi tiết. Bài báo (K18) đổi SPIRIT-PRO → CONSORT-PRO 2013 (`tieu_chi_ban_thao.CHUAN_BAN_THAO`).
#: CONSORT/SPIRIT-Outcomes 2022 KHÔNG thêm riêng: theo PubMed, CONSORT 2025 (PMID 40228833) và SPIRIT 2025 (PMID
#: 40294953) đã tích hợp các mục then chốt của phần mở rộng Outcomes/Harms — chấm thêm là trùng mục.
CHUAN_DIEU_KIEN_THIET_KE: Tuple[Tuple[str, Optional[frozenset], Tuple[str, ...], str], ...] = (
    ("SPIRIT-PRO 2018", frozenset({"rct"}), (KET_CUC_PRO,), "thử nghiệm có kết cục do người bệnh báo cáo (PRO)"),
    ("CONSORT Pilot 2016", frozenset({"rct"}), (THI_DIEM_KHA_THI,), "thử nghiệm ngẫu nhiên thí điểm/khả thi"),
    ("SAGER 2016", None, ("§phan_tich_theo_gioi",), "phân tích hoặc so sánh theo giới tính/giới"),
    ("GRIPP2 2017", None, ("§su_tham_gia_nguoi_benh",),
     "người bệnh/công chúng tham gia vào nghiên cứu (patient and public involvement)"),
    ("CHART 2025", None, (CHATBOT, TU_VAN_SUC_KHOE), "đánh giá chatbot AI tư vấn sức khoẻ"),
)


def chuan_dieu_kien_thiet_ke(ma: str, md: str) -> List[Tuple[str, str]]:
    """[(tên chuẩn, lý do)] của `CHUAN_DIEU_KIEN_THIET_KE` mà văn bản thiết kế của đề tài thoả MỌI biểu thức; lý do
    không mang tiền tố «thiết kế» (chuẩn có điều kiện, không phải chuẩn cơ sở)."""
    van_tk = van_thiet_ke_de_tai(md)
    return [(ten, ly_do) for ten, ho, cac_mau, ly_do in CHUAN_DIEU_KIEN_THIET_KE
            if (ho is None or ma in ho) and all(co_dieu_kien(m, van_tk) for m in cac_mau)]


#: Khối KHÔNG mô tả thiết kế của chính đề tài: chương mở đầu (nhắc nghiên cứu khác), tài liệu tham khảo (tên bài),
#: phụ lục và phần bàn luận. Điều kiện của phần mở rộng RCT chỉ đọc phần còn lại — «Thiếu thử nghiệm không kém hơn…» ở
#: Đặt vấn đề hay tên một bài «cluster randomised trial» trong danh mục tham khảo không biến thử nghiệm vượt trội cá
#: nhân thành thử nghiệm không kém hơn/theo cụm (22/11/2026).
_KHOI_NGOAI_THIET_KE = re.compile(r"ĐẶT VẤN ĐỀ|TỔNG QUAN|GIỚI THIỆU|INTRODUCTION|BACKGROUND|TÀI LIỆU THAM KHẢO|"
                                  r"REFERENCES|PHỤ LỤC|APPENDIX|BÀN LUẬN|DISCUSSION", re.IGNORECASE)


#: (06/12/2026) Danh mục tài liệu tham khảo: TÊN một bài không phải lời đề tài tự nêu việc mình làm. Mọi điều kiện
#: không phạm vi của K17 (điều kiện mục `ap_dung_khi`, điều kiện yếu tố `khi`, chuẩn có điều kiện) đọc văn bản TRỪ
#: khối này (`van_bo_tai_lieu_tham_khao`). Trọn vòng thuần tập trọng số nghịch đảo điểm xu hướng: tên bài Austin 2009
#: «… propensity-score matched samples» (PMID 19757444) trong danh mục tham khảo khớp «matched» của `GHEP_CAP` ⇒ STROBE
#: 6b (tiêu chí ghép cặp) áp cho đề tài KHÔNG ghép cặp, K17 đỏ, G10 bị chặn.
_KHOI_TAI_LIEU_THAM_KHAO = re.compile(r"TÀI LIỆU THAM KHẢO|REFERENCES|BIBLIOGRAPHY", re.IGNORECASE)


def _bo_khoi(md: str, mau: "re.Pattern[str]") -> str:
    """Văn bản trừ các khối có đề mục khớp `mau` (kể cả khối con của chúng); các dòng còn lại giữ thứ tự."""
    dong = md.split("\n")
    bo = [False] * len(dong)
    for p in tach_phan(md):
        if p.tieu_de != "(bìa)" and mau.search(p.tieu_de):
            dau = p.dong_dau - 1
            for i in range(dau, min(dau + p.van.count("\n") + 1, len(dong))):
                bo[i] = True
    return "\n".join(d for d, b in zip(dong, bo) if not b)


def van_thiet_ke_de_tai(md: str) -> str:
    """Văn bản đề cương trừ các khối `_KHOI_NGOAI_THIET_KE` (kể cả khối con của chúng) — nơi đề tài tự nêu thiết kế:
    tên đề tài, thông tin chung, tóm tắt, mục tiêu, phương pháp, kế hoạch."""
    return _TEN_CHUAN_MO_RONG.sub(" ", _bo_khoi(md, _KHOI_NGOAI_THIET_KE))


@functools.lru_cache(maxsize=16)
def van_bo_tai_lieu_tham_khao(md: str) -> str:
    """Văn bản trừ khối tài liệu tham khảo (`_KHOI_TAI_LIEU_THAM_KHAO`) — nơi điều kiện không phạm vi được xét. Giữ
    phụ lục: phiếu thu thập, bảng biến số và tóm tắt kế hoạch phân tích mô tả chính đề tài. Nhớ đệm theo văn bản vì
    một lượt đối chiếu xét hàng trăm điều kiện trên cùng một đề cương."""
    return _bo_khoi(md, _KHOI_TAI_LIEU_THAM_KHAO)


#: TÊN của chính các chuẩn báo cáo («CONSORT mở rộng không kém hơn, Piaggio 2012», «phần mở rộng cho thử nghiệm cụm»)
#: là trích dẫn nguồn, không phải lời đề tài tự nêu thiết kế — 22/11/2026: định nghĩa biến tuân thủ của thử nghiệm VƯỢT
#: TRỘI dẫn phần mở rộng NI làm căn cứ «phân tích theo đề cương» từng làm K18 áp nhầm CONSORT NI cho bản thảo.
_TEN_CHUAN_MO_RONG = re.compile(r"(CONSORT|phần mở rộng|mở rộng|extension)[^.;()\n]{0,40}?(không kém hơn|tương đương|"
                                r"non-?inferiority|equivalence|theo cụm|cụm|cluster)[^.;()\n]{0,20}", re.IGNORECASE)


_KHONG_NGUOI_THAM_GIA = frozenset({"systematic_review"})
#: Cùng điều kiện, KHÁC chuẩn theo họ thiết kế (04/12/2026 — kịch bản trọn vòng bắt chéo: tiêu chí loại «… đã được chẩn
#: đoán, ghi trong hồ sơ bệnh án» khớp điều kiện dữ liệu thường quy ⇒ RECORD áp cho THỬ NGHIỆM ngẫu nhiên, bản thảo
#: trượt RECORD 1.1/12.1/12.2/19.1). RECORD là phần mở rộng của STROBE cho nghiên cứu QUAN SÁT (Benchimol 2015, PMID
#: 26440803); thử nghiệm ngẫu nhiên dùng dữ liệu thường quy (xét đủ điều kiện, tuyển, can thiệp, thu kết cục) có chuẩn
#: riêng CONSORT-ROUTINE (Kwakkenbos 2021, PMID 33926904). Hệ chưa có tiêu chí cho CONSORT-ROUTINE ⇒ ⚪ «chưa đo được»
#: (chuẩn có điều kiện, không phải chuẩn cơ sở — không chặn, không bao giờ tính là đạt).
_CHUAN_DIEU_KIEN_THEO_THIET_KE: Dict[Tuple[str, str], Tuple[str, str]] = {
    ("rct", "RECORD 2015"): ("CONSORT-ROUTINE 2021",
                             "thử nghiệm ngẫu nhiên dùng dữ liệu thu thập thường quy (HIS/hồ sơ bệnh án điện tử) — "
                             "RECORD chỉ dành cho nghiên cứu quan sát"),
}
NGUON_CHUAN: Dict[str, str] = {
    "STROBE 2007": "von Elm E et al. PLoS Med 2007;4(10):e296 (PMID 17941714); E&E PMID 17941715",
    "RECORD 2015": "Benchimol EI et al. PLoS Med 2015;12(10):e1001885 (PMID 26440803)",
    "CONSORT-ROUTINE 2021": "Kwakkenbos L et al. BMJ 2021;373:n857 (PMID 33926904)",
    "CROSS 2021": "Sharma A et al. J Gen Intern Med 2021;36(10):3179-3187 (PMID 33886027)",
    "COSMIN 2021": "Gagnier JJ et al. Qual Life Res 2021;30(8):2197-2218 (PMID 33818733)",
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
    "CHEERS 2022": "Husereau D et al. BMJ 2022;376:e067975 (PMID 35017145)",
    "TREND 2004": "Des Jarlais DC et al. Am J Public Health 2004;94(3):361-6 (PMID 14998794)",
    "CARE 2013": "Gagnier JJ et al. J Med Case Rep 2013;7:223 (PMID 24228906)",
    "CONSORT Cluster 2012": "Campbell MK et al. BMJ 2012;345:e5661 (PMID 22951546)",
    "CONSORT NI 2012": "Piaggio G et al. JAMA 2012;308(24):2594-604 (PMID 23268518)",
    # 08/12/2026 — tra PubMed (metadata + tóm tắt) trước khi ghi
    "STARD-AI 2025": ("Sounderajah V et al. Nat Med 2025, doi:10.1038/s41591-025-03953-8 (PMID 40954311); Author "
                      "Correction Nat Med 2026;32(9):3493 (PMID 42443516)"),
    "SPIRIT-AI 2020": ("Cruz Rivera S et al. Nat Med 2020, doi:10.1038/s41591-020-1037-7 (PMID 32908284); cùng bản BMJ "
                       "2020;370:m3210 (PMID 32907797)"),
    "TRIPOD-LLM 2025": "Gallifant J et al. Nat Med 2025, doi:10.1038/s41591-024-03425-5 (PMID 39779929)",
    "STROBE-Equity 2025": ("Dewidar O et al. BMJ 2025, doi:10.1136/bmj-2024-083882 (PMID 40903054); cùng bản JAMA Netw "
                           "Open 2025 (PMID 40899932)"),
    # 22/12/2026 — toàn văn + Bảng 1 đọc qua PubMed Central; nội dung bản đính chính chưa đọc được
    "STROBE-EPIC 2026": ("Murthy S et al. Ann Intern Med 2026;179(9):1280-1289, doi:10.7326/ANNALS-25-02412 (PMID "
                         "42475690); đính chính Ann Intern Med 2026;179(10):1524 (PMID 42636454)"),
    # 13/12/2026 — tra PubMed (metadata + tóm tắt) và kiểm rút bài trước khi ghi
    "SPIRIT-PRO 2018": "Calvert M et al. JAMA 2018;319(5):483-494, doi:10.1001/jama.2017.21903 (PMID 29411037)",
    "CONSORT Pilot 2016": "Eldridge SM et al. BMJ 2016;355:i5239, doi:10.1136/bmj.i5239 (PMID 27777223)",
    "SAGER 2016": ("Heidari S et al. Res Integr Peer Rev 2016;1:2, doi:10.1186/s41073-016-0007-6 (PMID 29451543); "
                   "Publisher Correction 2024 (PMID 39707570) — đính chính, không phải rút bài"),
    "GRIPP2 2017": "Staniszewska S et al. BMJ 2017;358:j3453, doi:10.1136/bmj.j3453 (PMID 28768629)",
    "CHART 2025": ("CHART Collaborative. BMC Med 2025;23(1):447, doi:10.1186/s12916-025-04274-w (PMID 40745595); đồng "
                   "xuất bản JAMA Netw Open (PMID 40747871), Artif Intell Med (PMID 40753040), Br J Surg (PMID "
                   "40747825)"),
}


def _muc_strobe(thiet_ke: str) -> List[MucKiem]:
    tk = _TK_STROBE.get(thiet_ke, "")
    ra = []
    for ma, loai, chu_de, van in CBC.STROBE_2007_ITEMS:
        if loai not in ("chung", tk):
            continue
        tc = _STROBE_TIEU_CHI[(ma, loai)]
        phan, muc_do, tieu_chi, yeu_to = tc[:4]
        khi, ly_do = (tc[4], tc[5]) if len(tc) > 4 else (None, "")
        cung = bool(tc[6]) if len(tc) > 6 else False
        ra.append(MucKiem("STROBE 2007", ma, chu_de, van, tieu_chi, tuple(phan), tuple(yeu_to), muc_do, khi, ly_do,
                          cung))
    return ra


def _muc_record() -> List[MucKiem]:
    van = dict(CBC.RECORD_2015_ITEMS)
    ra = []
    for ma, tc in _RECORD_TIEU_CHI.items():
        phan, muc_do, tieu_chi, yeu_to = tc[:4]
        khi, ly_do = (tc[4], tc[5]) if len(tc) > 4 else (None, "")
        ra.append(MucKiem("RECORD 2015", ma, "RECORD " + ma, van[ma], tieu_chi, tuple(phan), tuple(yeu_to), muc_do, khi,
                          ly_do))
    return ra


def _muc_bang(chuan: str, bang: Dict[str, tuple]) -> List[MucKiem]:
    ra = []
    for ma, tc in bang.items():
        chu_de, phan, muc_do, tieu_chi, yeu_to = tc[:5]
        khi, ly_do = (tc[5], tc[6]) if len(tc) > 5 else (None, "")
        cung = bool(tc[7]) if len(tc) > 7 else False
        ra.append(MucKiem(chuan, ma, chu_de, None, tieu_chi, tuple(phan), tuple(yeu_to), muc_do, khi, ly_do, cung))
    return ra


#: (02/12/2026) Biến thể khai trong study_meta nhưng không có trong sổ `bien_the_thiet_ke.BIEN_THE` — không xác
#: định được chuẩn báo cáo riêng ⇒ một dòng chuẩn CƠ SỞ «chưa đo được» (fail-closed; G1-AUTO-02f cũng chặn ở cổng G1).
CHUAN_BIEN_THE_LA = "(biến thể không xác định)"
#: Chuẩn của biến thể THAY cho chuẩn điều kiện của mã chuỗi: CONSORT-SW 2018 là phần mở rộng riêng cho thử nghiệm cụm
#: bậc thang và lệch khỏi phần mở rộng cụm (Campbell 2012) ở mục 2b và 9 (Hemming 2018, Box 1) — đề cương stepped-wedge
#: không bị đòi đồng thời hai bộ mục cụm khác nhau.
#: 16/12/2026 (báo cáo ca): CARE 2013 là chuẩn của báo cáo MỘT ca (Gagnier 2013, PMID 24228906; EQUATOR xếp riêng) —
#: STROBE 2007 và các phần mở rộng của nó (RECORD: dữ liệu thường quy; CROSS: khảo sát) dành cho nghiên cứu quan sát
#: dịch tễ trên một mẫu, đòi cỡ mẫu, phương pháp thống kê, sai lệch chọn mẫu… mà một ca không có. Biến thể case_report
#: chạy trên mã chuỗi cắt ngang ⇒ chuẩn CƠ SỞ STROBE của mã chuỗi bị CARE thay (không chấm hai lần, không đòi mục vô
#: nghĩa).
#: 16/12/2026 (đồng thuận Delphi): ACCORD 2024 là chuẩn của nghiên cứu đồng thuận (Gattrell 2024, PMID 38261576) —
#: hội đồng chuyên gia chọn có chủ đích, đơn vị phân tích là mục; STROBE/RECORD/CROSS (mẫu dịch tễ, khảo sát quần thể)
#: không áp ⇒ ACCORD thay chuẩn cơ sở của mã chuỗi cắt ngang.
#: 16/12/2026 (mô phỏng thử nghiệm đích): TARGET 2025 tự nhận là hướng dẫn ĐỘC LẬP cho nghiên cứu quan sát mô phỏng
#: thử nghiệm đích (Cashin 2025, PMID 40903028/40899949 — «intended as a standalone reporting guideline») ⇒ thay
#: STROBE/RECORD của mã chuỗi thuần tập; nguồn dữ liệu thường quy đã có ở TARGET mục 5, 7a, 7e.
#: Phần mở rộng CỘNG THÊM vào một chuẩn gốc (22/12/2026): gốc bị chuẩn biến thể thay thì phần mở rộng cũng không áp.
_CONG_THEM_VAO: Dict[str, str] = {"STROBE-EPIC 2026": "STROBE 2007"}
_THAY_BOI_BIEN_THE: Dict[str, Tuple[str, ...]] = {"CONSORT-SW 2018": ("CONSORT Cluster 2012",),
                                                   "CARE 2013": ("STROBE 2007", "RECORD 2015", "CROSS 2021"),
                                                   "ACCORD 2024": ("STROBE 2007", "RECORD 2015", "CROSS 2021"),
                                                   "TARGET 2025": ("STROBE 2007", "RECORD 2015")}


def bien_the_tu_meta(meta: object) -> str:
    """Mã biến thể thiết kế khai ở `gate_params.G1.bien_the_thiet_ke.ma` ("" khi không khai)."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    return str(BT.khoi(meta if isinstance(meta, dict) else None).get("ma") or "").strip()


def bien_the_cua(out_dir: Path) -> str:
    """Mã biến thể thiết kế của đề tài (đọc `study_meta.json`); "" khi không khai hoặc không đọc được."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return bien_the_tu_meta(meta)


def chuan_cua_bien_the(ma_thiet_ke: str, bien_the: Optional[str]) -> List[Tuple[str, str]]:
    """[(tên chuẩn, lý do)] chuẩn báo cáo RIÊNG của biến thể (`bien_the_thiet_ke.BIEN_THE[…]["chuan_bao_cao"]`).

    Lý do bắt đầu bằng «thiết kế» ⇒ tính là chuẩn CƠ SỞ (`chuan_co_so_chua_do`): chuẩn của biến thể chưa đo được thì
    `loi_k17` báo lỗi, không bao giờ đạt. Biến thể ngoài sổ ⇒ `CHUAN_BIEN_THE_LA`."""
    bt = str(bien_the or "").strip()
    if not bt:
        return []
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    nhan = f"thiết kế {ma_thiet_ke} · biến thể {bt}"
    muc = BT.BIEN_THE.get(bt)
    if muc is None:
        return [(CHUAN_BIEN_THE_LA, nhan)]
    return [(ten, nhan) for ten, _trich, _pmid in muc.get("chuan_bao_cao") or ()]


def chuan_ap_dung(thiet_ke: str, md: str, bien_the: Optional[str] = None) -> List[Tuple[str, str]]:
    """[(tên chuẩn, lý do áp dụng)] cho thiết kế và nội dung đề cương.

    `bien_the` (02/12/2026): mã biến thể ở `gate_params.G1.bien_the_thiet_ke.ma` (`bien_the_cua`) — cộng chuẩn báo cáo
    riêng của biến thể như chuẩn cơ sở; chuẩn thay thế (`_THAY_BOI_BIEN_THE`) bỏ chuẩn điều kiện tương ứng."""
    ma = S.canonical_design_code(thiet_ke) or ""
    ra = [(c, f"thiết kế {ma}") for c in CHUAN_CO_SO.get(ma, ())]
    md_dk = van_bo_tai_lieu_tham_khao(md)  # điều kiện không đọc tên bài trong danh mục tham khảo
    if ma == "economic" and co_dieu_kien(TAC_DONG_NGAN_SACH, md_dk) and not co_dieu_kien(KINH_TE, md_dk):
        ra = [("ISPOR BIA GPP II 2014", "thiết kế economic — phân tích tác động ngân sách (không dùng CHEERS)")]
    if not ra:
        ra.append(("(không xác định)", f"mã thiết kế «{thiet_ke}» ngoài bảng chuẩn"))
    da_co = {c for c, _ in ra}
    ra += [(c, ly) for c, ly in chuan_cua_bien_the(ma, bien_the) if c not in da_co]
    bi_thay = {x for c, _ in ra for x in _THAY_BOI_BIEN_THE.get(c, ())}
    ra = [(c, ly) for c, ly in ra if c not in bi_thay]  # 16/12/2026: chuẩn cơ sở bị chuẩn biến thể thay (CARE ⇒ STROBE)
    if ma in _KHONG_NGUOI_THAM_GIA:
        # Tổng quan hệ thống: dữ liệu là các nghiên cứu đã công bố — không có người tham gia, không dữ liệu thường quy.
        return ra
    for ten, mau, ly_do in CHUAN_DIEU_KIEN:
        ten, ly_do = _CHUAN_DIEU_KIEN_THEO_THIET_KE.get((ma, ten), (ten, ly_do))
        if ten in {c for c, _ in ra} or ten in bi_thay:
            continue  # chuẩn cơ sở của thiết kế đã có (vd COREQ cho thiết kế định tính)
        if all(co_dieu_kien(m, md_dk) for m in ((mau,) if isinstance(mau, str) else mau)):
            ra.append((ten, ly_do))
    if ma == "rct":
        van_tk = van_thiet_ke_de_tai(md)
        ra += [(ten, ly_do) for ten, mau, ly_do in CHUAN_DIEU_KIEN_RCT
               if ten not in bi_thay and co_dieu_kien(mau, van_tk)]
    # 13/12/2026: phần mở rộng có điều kiện đọc trên văn bản thiết kế (PRO · thí điểm · giới · PPI · chatbot) — ⚪
    da_co = {c for c, _ in ra}
    ra += [(c, ly) for c, ly in chuan_dieu_kien_thiet_ke(ma, md) if c not in da_co and c not in bi_thay]
    # 08/12/2026: phần mở rộng theo cấu phần AI / mô hình ngôn ngữ lớn / công bằng — tính như chuẩn cơ sở (fail-closed);
    # 22/12/2026: thêm STROBE-EPIC; chuẩn bị biến thể thay (`bi_thay`) không quay lại qua ngả này
    bi_thay |= {them for them, goc in _CONG_THEM_VAO.items() if goc in bi_thay}
    da_co = {c for c, _ in ra} | bi_thay
    ra += [(c, ly) for c, ly in chuan_theo_cau_phan(ma, md) if c not in da_co]
    ra.append(("Việt Nam", "mọi đề tài có người tham gia thực hiện tại Việt Nam"))
    return ra


# ───────────────────────────── chấm ─────────────────────────────
_PHU_DINH_TRUOC = re.compile(r"\b(không|chưa|ngoài phạm vi)\b[^.;:|]{0,60}$", re.IGNORECASE)
#: (22/11/2026) điều kiện ở thể giả định — «matching nếu cần», «… nếu có» (bảng sai lệch mẫu của bộ sinh G7 bản thảo
#: thuần tập) — chưa phải việc đề tài làm
#: 08/12/2026 (biến thể chuỗi ca, lượt trọn vòng 5): chú thích trên nói «… nếu có» nhưng biểu thức thiếu đúng dạng đó —
#: câu mẫu bảng rủi ro phiếu đồng thuận cắt ngang của G2 «liên kết dữ liệu (nếu có) chỉ qua mã nghiên cứu» làm điều kiện
#: «có liên kết cơ sở dữ liệu» đúng ⇒ K17 đòi RECORD 6.3 (sơ đồ liên kết) và 12.3 (mức + chất lượng liên kết) cho đề
#: tài KHÔNG liên kết dữ liệu. Chỉ dạng ngoặc «(nếu có)» — «nếu có biến cố…» là mệnh đề điều kiện của câu khác.
_GIA_DINH_SAU = re.compile(r"^[^.;|]{0,40}(\b(nếu|khi) (cần|có thể|phù hợp|cần thiết)\b|\(\s*nếu có\s*\))",
                           re.IGNORECASE)
# «Cấu phần định tính có thể bổ trợ … và không bắt buộc trong đề tài này» (bài báo giao thức C1a) từng kích hoạt GRAMMS
_PHU_DINH_SAU = re.compile(r"^[^.;|]{0,160}(không áp dụng|ngoài phạm vi|không thuộc phạm vi|"
                           r"không bắt buộc trong (đề tài|nghiên cứu))", re.IGNORECASE)


#: Điều kiện dạng HÀM (22/11/2026): biểu thức «§<tên>» ⇒ `co_dieu_kien` gọi hàm đã đăng ký (nhận văn bản, trả bool)
#: thay vì khớp một biểu thức. Dùng khi điều kiện phải hiểu VAI TRÒ của cụm từ trong câu — vd STARD 25 chỉ áp khi
#: chính xét nghiệm đánh giá hay chuẩn tham chiếu của nghiên cứu là thủ thuật xâm lấn, không phải khi văn bản nhắc
#: «sinh thiết» như một lựa chọn đã bỏ. Hàm đăng ký ở mô-đun tiêu chí (`tieu_chi_chuan_de_cuong`).
DIEU_KIEN_HAM: Dict[str, Callable[[str], bool]] = {}


def _su_tham_gia_nguoi_benh(md: str) -> bool:
    """Người bệnh, công chúng tham gia vào nghiên cứu. «PPI» đứng một mình chỉ tính khi văn bản không nói về thuốc ức
    chế bơm proton (26/12/2026: 10 bài thuần tập về thuốc này bị gắn GRIPP2)."""
    return co_dieu_kien(SU_THAM_GIA_NGUOI_BENH, md) or (
        not re.search(r"bơm proton|proton[- ]pump", md, re.I) and co_dieu_kien(r"(?<![\w-])PPI(?![\w-])", md))


DIEU_KIEN_HAM["su_tham_gia_nguoi_benh"] = _su_tham_gia_nguoi_benh


def _ham_dieu_kien(ten: str) -> Callable[[str], bool]:
    if ten not in DIEU_KIEN_HAM:
        import tieu_chi_chuan_de_cuong  # noqa: F401, PLC0415 — nạp trễ: mô-đun đó đăng ký hàm và import từ tệp này
    if ten not in DIEU_KIEN_HAM:
        raise ValueError(f"điều kiện hàm «§{ten}» chưa đăng ký")
    return DIEU_KIEN_HAM[ten]


def _bo_chuong_mo_dau(md: str, cac_phan: Sequence[Phan]) -> str:
    """Văn bản trừ các chương mở đầu (Đặt vấn đề/Tổng quan) — nơi nhắc nghiên cứu khác, không phải việc đề tài làm.
    Đề cương không có chương cấp 1 mở đầu ⇒ giữ nguyên văn bản."""
    cap1 = [p for p in cac_phan if p.tieu_de != "(bìa)" and p.chuong == p.tieu_de]
    if not any(_CHUONG_MO_DAU.search(p.tieu_de) for p in cap1):
        return md
    return "\n".join([p.van for p in cac_phan if p.tieu_de == "(bìa)"]
                     + [p.van for p in cap1 if not _CHUONG_MO_DAU.search(p.tieu_de)])


def co_dieu_kien(mau: str, md: str) -> bool:
    """Điều kiện có mặt THẬT ở đề cương: bỏ lần khớp nằm trong câu phủ định («Không có phân tích phân nhóm…»,
    «… bộ câu hỏi … — không áp dụng»). Câu phủ định từng làm bộ kiểm đòi mục không áp dụng (21/11/2026).
    Biểu thức «§<tên>» ⇒ hàm điều kiện đã đăng ký (`DIEU_KIEN_HAM`). So khớp trên văn bản đã phẳng hoá ngắt dòng mềm
    (`phang_hoa_ngat_dong`, 02/12/2026): «câu» là dòng LOGIC của đoạn, không phải dòng vật lý."""
    if mau.startswith("§"):
        return bool(_ham_dieu_kien(mau[1:])(md))
    md = phang_hoa_ngat_dong(md)
    for m in re.finditer(mau, md, _C):
        dau = md.rfind("\n", 0, m.start()) + 1
        cuoi = md.find("\n", m.end())
        truoc, sau = md[dau:m.start()], md[m.end():cuoi if cuoi >= 0 else len(md)]
        if _PHU_DINH_TRUOC.search(truoc) or _PHU_DINH_SAU.search(sau) or _GIA_DINH_SAU.search(sau):
            continue
        # nhãn của ô còn trống («Ghép cặp: ………») không phải quyết định đã có (21/11/2026)
        if o_trong_quanh(truoc + m.group(0) + sau, len(truoc)):
            continue
        return True
    return False


_DE_MUC_MUC_TIEU = re.compile(PHAN["muc_tieu_nc"], re.IGNORECASE)


_PHAM_VI_RE = re.compile(r"@([a-z_]+(?:,[a-z_]+)*):")


def dieu_kien(mau: str, md: str, cac_phan: Optional[Sequence[Phan]] = None) -> bool:
    """`co_dieu_kien` với phạm vi: tiền tố «@muc_tieu:» ⇒ chỉ xét các khối có đề mục BẮT ĐẦU bằng «Mục tiêu»/«Câu hỏi»/
    «Giả thuyết» (không lấy «Bàn luận theo mục tiêu k» hay «Kết quả theo mục tiêu k» của chương kết quả).

    (K18, bản thảo) tiền tố «@phuong_phap,ket_qua:» ⇒ chỉ xét các khối mang tiêu đề «⟦phuong_phap⟧»… do
    `tieu_chi_ban_thao.tach_ban_thao` dựng cho từng chương IMRAD — điều kiện về việc ĐỀ TÀI đã làm không lấy từ câu bàn
    luận về nghiên cứu khác (22/11/2026: «nhóm chứng» của thử nghiệm CKD-DETECT ở Bàn luận bản thảo BTM từng làm STROBE
    8 đòi «tương đồng cách đo giữa các nhóm» cho một đề tài cắt ngang không có nhóm so sánh)."""
    m = _PHAM_VI_RE.match(mau)
    if m:
        khoa = m.group(1).split(",")
        cac_phan = cac_phan if cac_phan is not None else tach_phan(md)
        if khoa == ["muc_tieu"]:
            van = "\n".join(p.van for p in cac_phan if p.tieu_de != "(bìa)" and _DE_MUC_MUC_TIEU.match(p.tieu_de))
        else:
            nhan = {f"⟦{k}⟧" for k in khoa}
            van = "\n".join(p.van for p in cac_phan if p.tieu_de in nhan)
        return co_dieu_kien(mau[m.end():], van)
    if mau.startswith("§"):
        # điều kiện hàm không phạm vi (đề cương): bỏ chương mở đầu và danh mục tham khảo
        return co_dieu_kien(mau, van_bo_tai_lieu_tham_khao(
            _bo_chuong_mo_dau(md, cac_phan if cac_phan is not None else tach_phan(md))))
    return co_dieu_kien(mau, van_bo_tai_lieu_tham_khao(md))


def _don_vi(p: Phan, de_muc: bool = False) -> List[Tuple[int, str]]:
    """Đoạn văn của khối: [(số dòng đầu, chữ)]. Dòng đề mục bị bỏ (trừ khi `de_muc`). Mỗi dòng bảng là một đơn vị,
    kèm hàng tiêu đề cột ở cuối (cột «Biện pháp khống chế» cho nghĩa của ô trong dòng)."""
    ra: List[Tuple[int, str]] = []
    gom: List[str] = []
    dau = 0
    tieu_de_bang = ""
    dong = p.van.split("\n")
    ngan = re.compile(r"^\s*\|[\s:|-]+\|?\s*$")
    for i, d in enumerate(dong):
        so = p.dong_dau + i
        la_bang = d.lstrip().startswith("|")
        if not la_bang:
            tieu_de_bang = ""
        if not d.strip() or _DE_MUC_RE.match(d) or la_bang:
            if gom:
                ra.append((dau, "\n".join(gom)))
                gom = []
            if la_bang and not ngan.match(d):
                if not tieu_de_bang and i + 1 < len(dong) and ngan.match(dong[i + 1]):
                    # Hàng tiêu đề cột (ngay sau là hàng ngăn «|---|») chỉ cho nghĩa của ô ở các hàng dưới — KHÔNG là
                    # bằng chứng nội dung (21/11/2026: bảng «| Hạn chế | Chiều hướng sai lệch |» với mọi ô để trống từng
                    # làm STROBE 19 «đạt»). Bảng khoá–giá trị không có hàng ngăn: hàng đầu là dữ liệu.
                    tieu_de_bang = d
                else:
                    ra.append((so, d + (f"\t⟦{tieu_de_bang}⟧" if tieu_de_bang else "")))
            elif de_muc and _DE_MUC_RE.match(d):
                ra.append((so, d))
            continue
        if not gom:
            dau = so
        gom.append(d)
    if gom:
        ra.append((dau, "\n".join(gom)))
    return ra


#: dòng MỞ khối Markdown mới — dòng sau như vậy không bao giờ là phần nối của đoạn trước: dòng trống, mục danh sách,
#: trích dẫn, bảng, đề mục, rào mã, đường kẻ ngang
_MO_KHOI_RE = re.compile(r"\s*(?:$|[-*+]\s|\d{1,3}[.)]\s|>|\||#{1,6}\s|```|~~~|(?:-{3,}|={3,}|\*{3,}|_{3,})\s*$)")
#: dòng là trọn một khối (dòng sau không nối vào được): bảng, đề mục, rào mã, đường kẻ ngang
_KHOI_MOT_DONG_RE = re.compile(r"\s*(?:\||#{1,6}\s|```|~~~|(?:-{3,}|={3,}|\*{3,}|_{3,})\s*$)")
#: dòng kết thúc TRỌN câu/vế (dấu kết câu, có thể kèm ngoặc/nháy/nhấn mạnh/trích dẫn đóng) — quy ước «mỗi đoạn một
#: dòng» của bộ sinh: xuống dòng sau dòng như vậy là RANH GIỚI đơn vị (cụm «[^\n]{0,N}» của điều kiện CUM… chủ ý
#: không vượt), không phải ngắt dòng cứng giữa câu
_HET_CAU_CUOI_DONG_RE = re.compile(r"[.!?:;…][\s\"”»)\]*_]*$")


@functools.lru_cache(maxsize=512)
def phang_hoa_ngat_dong(van: str) -> str:
    """(02/12/2026) Thay mỗi ngắt dòng MỀM bằng MỘT dấu cách — cùng độ dài, nên vị trí lần khớp và số dòng giữ nguyên.

    Ngắt mềm là ngắt Markdown hiển thị thành dấu cách: dòng sau là phần nối của cùng đoạn (người soạn tay hay trình
    soạn thảo ngắt dòng cứng ở ~72–120 ký tự). Trước bản vá K17 so khớp trên TỪNG DÒNG VẬT LÝ: mẫu chứa dấu cách
    («phân tích độ nhạy») hay khoảng «.{0,N}» không vượt được ngắt dòng ⇒ cùng nội dung nhưng ngắt dòng khác thì báo
    thiếu GIẢ (ba văn bản mẫu ngắt ở 72 ký tự: 2–3 mục thiếu giả mỗi văn bản; đề cương nộp C1a: 1 mục), còn điều kiện
    áp dụng của mục có thể không khớp ⇒ mục bị coi «không áp dụng».

    Không nới tiêu chí: ranh giới khối GIỮ NGUYÊN — dòng trống, mục danh sách, trích dẫn, bảng, đề mục, rào mã, đường
    kẻ ngang, ngắt cứng Markdown (hai dấu cách hoặc «\\» cuối dòng), dòng tên mục nhấn mạnh, dòng mở bằng nhãn
    («*Phân bố…:* …») và dòng kết thúc TRỌN câu (`_HET_CAU_CUOI_DONG_RE` — quy ước mỗi đoạn một dòng của bộ sinh,
    các dòng liền nhau không dòng trống vẫn là đơn vị riêng; test CUM/ICC 02/12/2026) vẫn tách như trước. Chỉ nối dòng
    dừng GIỮA câu. Văn bản mỗi đoạn một dòng (đầu ra của bộ sinh) không đổi."""
    dong = van.split("\n")
    ra = [dong[0]]
    for truoc, sau in zip(dong, dong[1:]):
        t = truoc.split("\t⟦")[0]
        mem = (bool(t.strip()) and not _KHOI_MOT_DONG_RE.match(t) and not t.endswith(("  ", "\\"))
               and not _HET_CAU_CUOI_DONG_RE.search(t)
               and not _MO_KHOI_RE.match(sau) and not la_tieu_de_nhan_manh(t) and not _la_dong_nhan_nhan_manh(sau))
        ra.append((" " if mem else "\n") + sau)
    return "".join(ra)


#: Ô trống để chủ nhiệm điền tay («………», «……………», «.....»). Dòng còn ô trống KHÔNG làm bằng chứng cho yếu tố nào
#: (21/11/2026): nhãn có mặt ≠ nội dung có mặt — «Lý do chọn nhóm bệnh và nhóm chứng: ………» từng đủ để «lý do» được
#: tính là đạt; hàng bảng sai lệch có ô «Chiều ảnh hưởng» bỏ trống vẫn mượn chữ «chiều» của hàng tiêu đề cột.
O_TRONG_RE = re.compile(r"…{3,}|\.{5,}")
_HET_CAU_RE = re.compile(r"[.!?]\s+(?=\S)")

#: (23/11/2026, agent G7 phát hiện: «tuân thủ tự khai chưa phân tích» từng làm mọi bản thảo RCT đạt CONSORT 2025 24a)
#: Câu KHÔNG cung cấp thông tin của mục — chưa làm/chưa có, để báo sau hay ở bài khác, không có thông tin, không được
#: đánh giá. Khác lời khai «không có X» có thật («không có sự tham gia của người bệnh», «không có thay đổi so với đề
#: cương», «không có biến cố») — đó là thông tin, chuẩn cho phép khai và KHÔNG nằm trong danh sách này.
KHONG_THONG_TIN_RE = re.compile(
    # KHÔNG gồm «chưa/không xác định được» (mô tả ca: «kết cục chưa xác định được do mất theo dõi», «kết quả không xác
    # định» của STARD) và «chưa ghi nhận» («chưa ghi nhận biến cố nào» là báo cáo có thật)
    r"\bchưa (được )?(phân tích|đánh giá|thu thập|báo cáo|trình bày|tính toán|công bố|cung cấp)\b"
    r"|\bchưa có (thông tin|kết quả)\b|\bkhông có thông tin\b|\bthông tin không có sẵn\b"
    r"|\b(báo cáo|trình bày|bổ sung|công bố|cập nhật)[^.;|\n]{0,30}?\b(ở|trong) (một )?(bài|báo cáo|ấn phẩm|phân tích) "
    r"(khác|riêng|sau)\b"
    # «báo cáo riêng» một mình KHÔNG tính — «kết quả không xác định được báo cáo riêng» (dòng riêng của bảng, STARD) là
    # thông tin; chỉ nhận trì hoãn rõ: «báo cáo sau», «ở bài/báo cáo/ấn phẩm khác|riêng|sau», «để sau»
    # (02/12/2026) «… sau» là trì hoãn CHỈ khi «sau» là trạng từ «về sau»: đứng cuối mệnh đề, hoặc trước hư từ dẫn vế
    # khác («báo cáo sau.», «công bố sau, khi…», «trình bày sau ở bài riêng», «để sau do…»). «sau» dẫn một danh ngữ là
    # giới từ thời điểm/thứ tự — thông tin có thật: «nghiên cứu gốc bổ sung công bố sau tổng quan mới nhất» (PRIOR 5a),
    # «báo cáo sau mỗi 6 tháng», «trình bày sau đây», «công bố sau 12 tháng», «lưu để sau này định lượng»; trước vá
    # các câu đó bị coi «không cung cấp thông tin» và mất bằng chứng (đã phải viết lại câu mẫu để né, 02/12/2026)
    r"|\b(?:báo cáo|trình bày|bổ sung|công bố|cập nhật|để) sau"
    r"(?=\s*(?:$|[.,;:!?…|)\]»\"])|\s+(?:ở|trong|tại|và|hoặc|nếu|cho|vì|do|bởi)\b)"
    r"|\bkhông (được )?(đánh giá|phân tích|đo lường|thu thập)\b"
    r"|\bnot (yet )?(analy[sz]ed|assessed|reported|available)\b|\bwill be reported (later|separately|elsewhere)\b"
    r"|\bno information\b", re.IGNORECASE)
#: cụm «không thông tin» gắn với lần khớp khi đứng SAU nó trong vòng ~40 ký tự («tuân thủ tự khai chưa phân tích») hoặc
#: TRƯỚC nó trong vòng ~25 ký tự («chưa đánh giá tuân thủ»), cùng mệnh đề — câu dài nhiều vế («dữ liệu … không được thu
#: thập cho câu hỏi này, nên có thể phân loại sai …») không làm vế khác mất bằng chứng
_KHOANG_SAU, _KHOANG_TRUOC = 40, 25


def _menh_de(than: str, vt: int) -> Tuple[int, int]:
    """(đầu, cuối) của mệnh đề chứa vị trí `vt`: đoạn giữa «|», «;» hoặc ranh giới câu."""
    dau = max([than.rfind("|", 0, vt), than.rfind(";", 0, vt)]
              + [m.end() - 1 for m in _HET_CAU_RE.finditer(than, 0, vt)]) + 1
    cuoi = [i for i in (than.find("|", vt), than.find(";", vt)) if i >= 0]
    m = _HET_CAU_RE.search(than, vt)
    if m:
        cuoi.append(m.start())
    return dau, (min(cuoi) if cuoi else len(than))


def khong_cung_cap_thong_tin(dong: str, bat_dau: int, ket_thuc: int) -> bool:
    """LUẬT DÙNG CHUNG cho mọi yếu tố K17/K18 (23/11/2026): lần khớp [bat_dau, ket_thuc) của `dong` KHÔNG là
    bằng chứng khi cùng mệnh đề, sát lần khớp (`_KHOANG_SAU`/`_KHOANG_TRUOC`), có cụm «không cung cấp thông tin»
    (`KHONG_THONG_TIN_RE`) — «tuân thủ tự khai chưa phân tích», «biến cố sẽ được báo cáo ở bài riêng», «độ tin cậy:
    không có thông tin».

    Ngoại lệ quyết bằng CHÍNH tiêu chí: chữ phủ định BẮT ĐẦU trong lần khớp ⇒ biểu thức của yếu tố đã chủ ý nhận lời
    khai đó («(không|chưa) chia sẻ dữ liệu», «(không|chưa) (được )?đăng ký», «chưa (phân nhóm|đánh giá|gộp)» của
    PRISMA) ⇒ vẫn là bằng chứng. Dòng bảng: khớp ở ô đầu hàng (nhãn) mà mọi ô còn lại chỉ là cụm không thông tin ⇒
    không là bằng chứng («| Tuân thủ | Chưa phân tích |»)."""
    than = dong.split("\t⟦")[0]
    if bat_dau >= len(than):
        return False
    dau, cuoi = _menh_de(than, bat_dau)
    for m in KHONG_THONG_TIN_RE.finditer(than, dau, cuoi):
        # cụm BẮT ĐẦU trong lần khớp (biểu thức của yếu tố chủ ý nhận lời khai đó) không thoả điều kiện nào dưới đây
        # cụm bắt đầu TRƯỚC và phủ lên lần khớp («chưa phân tích độ nhạy», yếu tố khớp «phân tích độ nhạy»)
        # hoặc đứng sát nó
        if m.start() < bat_dau < m.end() or 0 <= m.start() - ket_thuc <= _KHOANG_SAU or \
                0 <= bat_dau - m.end() <= _KHOANG_TRUOC:
            return True
    if than.lstrip().startswith("|"):
        o = [x.strip() for x in than.strip().strip("|").split("|")]
        vi_tri_o = than[:bat_dau].count("|") - 1
        con_lai = [x for i, x in enumerate(o) if i != vi_tri_o and x and not re.fullmatch(r":?-{2,}:?", x)]
        if vi_tri_o == 0 and con_lai and all(KHONG_THONG_TIN_RE.search(x) and len(x) <= 60 for x in con_lai):
            return True
    return False


def o_trong_quanh(dong: str, vt: int) -> bool:
    """Lần khớp ở vị trí `vt` của `dong` (có thể kèm «\\t⟦tiêu đề cột⟧») nằm trong mệnh đề còn ô trống: mệnh đề = đoạn
    giữa «|», «;» hoặc ranh giới câu. Khớp ở tiêu đề cột ⇒ xét cả hàng (ô của cột đó có thể là ô trống). Câu thật kèm
    ô số quyết định để trống ở câu SAU («… sau khi có quyết định phê duyệt của Hội đồng. Số quyết định: ………», C1a) vẫn
    là bằng chứng."""
    than = dong.split("\t⟦")[0]
    if vt >= len(than):
        return bool(O_TRONG_RE.search(than))
    dau = max([than.rfind("|", 0, vt), than.rfind(";", 0, vt)]
              + [m.end() - 1 for m in _HET_CAU_RE.finditer(than, 0, vt)]) + 1
    cuoi = [i for i in (than.find("|", vt), than.find(";", vt)) if i >= 0]
    m = _HET_CAU_RE.search(than, vt)
    if m:
        cuoi.append(m.start())
    return bool(O_TRONG_RE.search(than[dau:min(cuoi) if cuoi else len(than)]))


#: (22/11/2026) Bằng chứng phải nằm trong NỘI DUNG, không chỉ ở TÊN MỤC hay NHÃN. Đo trên bản thảo G7: dòng tiêu đề
#: in đậm «**Đặc điểm bệnh … (STARD 2015 mục 21):**» chứa chữ của yếu tố nên làm mục «đạt» dù dòng nội dung bên dưới còn
#: ô trống; nhãn ô đầu hàng bảng («| Sai lệch chọn | ……… |» — `o_trong_quanh` chỉ xét đúng ô chứa chữ) và nhãn đầu dòng
#: đứng một mình («*Chẩn đoán khác:*» rồi dòng sau là ô trống) cũng vậy.
#: Dòng nhấn mạnh trọn dòng: in đậm, hoặc nhấn mạnh bất kỳ kết thúc bằng «:».
_NHAN_MANH_CA_DONG_RE = re.compile(r"^\s*(?:[-*+]\s+)?(\*\*|__|\*|_)(?P<t>[^\s*_].*?)\1\s*(?P<hc>:?)\s*\\?$")
#: Chú thích hình/bảng («**Hình 2. Sơ đồ luồng…**», «*Bảng 1. …*») là NỘI DUNG — hình/bảng có thật — không phải tên mục.
_CHU_THICH_RE = re.compile(r"(Hình|Bảng|Biểu đồ|Sơ đồ|Figure|Fig\.|Table)\s*\d", re.IGNORECASE)
#: Nhãn đầu dòng: «**X:**», «**X**:», «*X:*», «*X*:», hoặc chữ thường «X:» (≤ 80 ký tự, không chứa «|», «*», «_»).
_NHAN_DAU_DONG_RE = re.compile(
    r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:(?P<nm>\*\*|__|\*|_)(?=\S)[^*_\n]{1,160}?(?::(?P=nm)|(?P=nm)\s*:)"
    r"|[^\s|*_#>\-][^:|\n*_]{0,80}?:(?=\s|$))")
#: Chữ hướng dẫn trong ngoặc của bản nháp («⟨chờ điền⟩») — không phải nội dung.
_GOI_Y_RE = re.compile(r"⟨[^⟩]*⟩")


def _co_noi_dung(van: str) -> bool:
    """Còn chữ/số thật sau khi bỏ mệnh đề có ô trống, chữ hướng dẫn «⟨…⟩» và ký hiệu Markdown. Mệnh đề tách theo «|»,
    «;», ranh giới câu và xuống dòng (ô trống ở một dòng không xoá nội dung thật của dòng khác)."""
    for menh_de in re.split(r"[|;\n]|[.!?]\s+", _GOI_Y_RE.sub(" ", van)):
        if O_TRONG_RE.search(menh_de):
            continue
        if re.search(r"[^\W_]", re.sub(r"[*_`#>]", " ", menh_de)):
            return True
    return False


def la_tieu_de_nhan_manh(dong: str) -> bool:
    """Dòng là TÊN MỤC viết bằng nhấn mạnh (không phải chú thích hình/bảng)."""
    m = _NHAN_MANH_CA_DONG_RE.match(dong.split("\t⟦")[0].rstrip())
    if not m or _CHU_THICH_RE.match(m.group("t").strip()):
        return False
    return m.group(1) in ("**", "__") or m.group("t").rstrip().endswith(":") or bool(m.group("hc"))


def _la_dong_nhan_nhan_manh(dong: str) -> bool:
    """Dòng mở bằng nhãn nhấn mạnh («*Phân bố…:* …») hoặc là tên mục nhấn mạnh — ranh giới nội dung của nhãn trước."""
    m = _NHAN_DAU_DONG_RE.match(dong)
    return la_tieu_de_nhan_manh(dong) or bool(m and m.group("nm"))


def _noi_dung_duoi(cac_dong: Sequence[str]) -> str:
    """Các dòng nội dung ngay dưới một tên mục/nhãn, tới nhãn hoặc tên mục nhấn mạnh kế tiếp."""
    tiep: List[str] = []
    for d in cac_dong:
        t = d.split("\t⟦")[0]
        if _la_dong_nhan_nhan_manh(t):
            break
        tiep.append(t)
    return "\n".join(tiep)


def chi_o_nhan(chu: str, vi_tri: int, de_muc: bool = False) -> bool:
    """Lần khớp ở `vi_tri` của đơn vị `chu` chỉ nằm ở TÊN MỤC hay NHÃN, còn nội dung mà nhãn đó dẫn thì trống.

    - Dòng tên mục nhấn mạnh (`la_tieu_de_nhan_manh`) và nhãn đứng cuối dòng: nội dung là các dòng sau trong cùng
      đoạn, tới nhãn/tên mục nhấn mạnh kế tiếp («**Đặc điểm bệnh … (STARD 21):**» rồi «*Phân bố…:* 16,1» ⇒ tên mục
      không dẫn nội dung nào của riêng nó). Yếu tố «có tiểu mục» (`de_muc`) nhận tên mục như nhận đề mục «#».
    - Ô đầu hàng bảng (nhãn hàng): là bằng chứng khi các ô còn lại có nội dung thật và cả hàng không còn ô trống.
    - Nhãn đầu dòng: là bằng chứng khi phần sau nhãn có nội dung thật."""
    dau_dong = chu.rfind("\n", 0, vi_tri) + 1
    cac_dong = chu[dau_dong:].split("\n")
    than = cac_dong[0].split("\t⟦")[0]
    vt = vi_tri - dau_dong
    if vt >= len(than):  # khớp ở tiêu đề cột: `o_trong_quanh` đã xét cả hàng
        return False
    if la_tieu_de_nhan_manh(than):
        return False if de_muc else not _co_noi_dung(_noi_dung_duoi(cac_dong[1:]))
    if than.lstrip().startswith("|"):
        bd = than.index("|")
        kt = than.find("|", bd + 1)
        if kt < 0 or not bd < vt < kt or not re.search(r"[^\s|]", than[kt + 1:]):
            return False  # không phải ô đầu của hàng nhiều ô
        return bool(O_TRONG_RE.search(than)) or not _co_noi_dung(than[kt:])
    m = _NHAN_DAU_DONG_RE.match(than)
    if not m or vt >= m.end():
        return False
    sau = than[m.end():]
    if re.search(r"[^\s*_]", _GOI_Y_RE.sub("", sau)):
        return not _co_noi_dung(sau)
    return not _co_noi_dung(_noi_dung_duoi(cac_dong[1:]))


def _tim(mau: str, don_vi: Sequence[Tuple[int, str]], nhan: bool = False, de_muc: bool = False,
         che: str = "") -> Optional[str]:
    """Bằng chứng «dòng N: «…»» của lần khớp đầu tiên trong các đơn vị; None nếu không khớp. Bỏ qua lần khớp nằm trong
    mệnh đề còn ô trống cho chủ nhiệm điền (`o_trong_quanh`) hoặc chỉ ở tên mục/nhãn mà nội dung còn trống
    (`chi_o_nhan`), hoặc trong mệnh đề không cung cấp thông tin («chưa phân tích», «báo cáo sau» —
    `khong_cung_cap_thong_tin`, luật dùng chung 23/11/2026) — trừ yếu tố NHÃN cấu trúc (`nhan`).

    02/12/2026: so khớp và xét mệnh đề trên DÒNG LOGIC (`phang_hoa_ngat_dong` — ngắt dòng mềm thành dấu cách, cùng
    độ dài); số dòng của bằng chứng là dòng VẬT LÝ nơi lần khớp bắt đầu; `chi_o_nhan` vẫn xét cấu trúc dòng gốc.
    25/12/2026: lần khớp bị loại vì mở ở một nhãn trống thì dò tiếp ngay sau chỗ mở đó, không nhảy qua hết lần khớp:
    «**Kết cục nghiên cứu:**» rồi «*Kết cục chính:* … định nghĩa: …» từng bị coi là không có định nghĩa kết cục.
    `che` (27/12/2026): dò trên văn bản đã che (`YeuTo.che`), cùng độ dài nên vị trí và bằng chứng không đổi."""
    import doc_gioi_tinh as DGT  # noqa: PLC0415 — nạp trễ: mô-đun đó gọi lại tệp này

    bt = re.compile(mau, _C)
    for so, chu in don_vi:
        phang = phang_hoa_ngat_dong(chu)
        van = DGT.CHE[che](phang)
        tu = 0
        while tu <= len(phang) and (m := bt.search(van, tu)):
            tu = m.end() if m.end() > m.start() else m.end() + 1
            vi_tri = m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))
            n = chu.count("\n", 0, vi_tri)
            dau_dong = phang.rfind("\n", 0, vi_tri) + 1
            cuoi_dong = phang.find("\n", vi_tri)
            dong_day = phang[dau_dong:cuoi_dong if cuoi_dong >= 0 else len(phang)]
            vt_dong = vi_tri - dau_dong
            if not nhan and chi_o_nhan(chu, vi_tri, de_muc):
                tu = vi_tri + 1
                continue
            if not nhan and (o_trong_quanh(dong_day, vt_dong)
                             or khong_cung_cap_thong_tin(dong_day, vt_dong, vt_dong + len(m.group(0).strip()))):
                continue
            return f"dòng {so + n}: «{dong_day.split(chr(9) + '⟦')[0].strip()[:140]}»"
    return None


#: (K18) câu có rào đón/phủ định — không tính là khẳng định nhân quả
_RAO_DON_RE = re.compile(r"có thể|có lẽ|gợi ý|giả thuyết|cần (được )?(kiểm chứng|nghiên cứu|xác nhận|làm rõ)|"
                         r"không (thể|cho phép)|chưa (thể|đủ)|không (suy|kết luận)|nhân quả|may|might|could|suggest",
                         re.IGNORECASE)
_TRICH_DAN_RE = re.compile(r"\[\d+(?:[,–-]\s*\d+)*\]")
_CAU_RE = re.compile(r"(?<=[.!?])\s+(?=\S)")


def _tim_cam(mau: str, don_vi: Sequence[Tuple[int, str]]) -> Optional[str]:
    """(K18) Câu khẳng định chứa biểu thức CẤM: bỏ câu có trích dẫn (giải thích cơ chế theo y văn) và câu có rào đón
    hay phủ định. Trả bằng chứng «dòng N: «…»» của câu đầu tiên vi phạm. Câu tách trên văn bản đã phẳng hoá ngắt
    dòng mềm (02/12/2026) — câu khẳng định bị ngắt dòng cứng giữa cụm vẫn bị bắt."""
    for so, chu in don_vi:
        chu = phang_hoa_ngat_dong(chu)
        vt = 0
        for cau in _CAU_RE.split(chu):
            bd = chu.find(cau, vt)
            vt = bd + len(cau)
            if _TRICH_DAN_RE.search(cau) or _RAO_DON_RE.search(cau) or O_TRONG_RE.search(cau):
                continue
            if re.search(mau, cau, _C):
                return f"dòng {so + chu.count(chr(10), 0, max(bd, 0))}: «{cau.strip()[:140]}»"
    return None


def cham_muc(muc: MucKiem, md: str, cac_phan: Sequence[Phan], *,
             khoi_fn: Optional[Callable[[Sequence[str]], List[Phan]]] = None, co_so_lieu: bool = True,
             chua_do_ly_do: Optional[str] = None) -> KetQua:
    """Chấm một mục trên đề cương.

    Tham số K18 (bản thảo, `tieu_chi_ban_thao.py`): `khoi_fn` thay `khoi_cua` (phần IMRAD của bản thảo); `co_so_lieu`
    False ⇒ bỏ qua yếu tố `so_lieu` và mục báo «chưa đo được»; `chua_do_ly_do` ⇒ mục áp dụng được nhưng không đo
    (phần kết quả/bàn luận của bản thảo chưa có số liệu) — KHÔNG BAO GIỜ là đạt."""
    kq = KetQua(muc.chuan, muc.ma, muc.chu_de, muc.tieu_chi, muc.muc_do, "dat", nguyen_van=muc.nguyen_van)
    if muc.muc_do == "bao_cao":
        kq.trang_thai, kq.ly_do = "bao_cao", "chỉ áp khi viết bài báo"
        return kq
    if muc.ap_dung_khi:
        # Tiền tố «!» = áp dụng khi biểu thức KHÔNG khớp ở cả đề cương.
        phu_dinh = muc.ap_dung_khi.startswith("!")
        co = dieu_kien(muc.ap_dung_khi[1:] if phu_dinh else muc.ap_dung_khi, md, cac_phan)
        if co == phu_dinh:
            kq.trang_thai, kq.ly_do = "khong_ap_dung", f"văn bản không có điều kiện: {muc.ly_do_dieu_kien}"
            return kq
    if chua_do_ly_do:
        kq.trang_thai, kq.ly_do = "chua_do", chua_do_ly_do
        return kq
    if not muc.yeu_to:
        # mục không có yếu tố nào để đo (vd mục «chỉ áp khi viết bài báo» chưa có tiêu chí bản thảo) — không đạt suông
        kq.trang_thai, kq.ly_do = "chua_do", "mục chưa có tiêu chí kiểm tự động — KHÔNG ĐO ĐƯỢC, không tính là đạt"
        return kq
    khoi = khoi_fn(muc.phan) if khoi_fn else khoi_cua(cac_phan, muc.phan)
    kq.vi_tri = [f"dòng {p.dong_dau}: {p.tieu_de}" for p in khoi]
    if not khoi:
        kq.trang_thai = "thieu" if muc.chan else "canh_bao"
        kq.thieu = [f"không thấy phần văn bản cho mục này ({', '.join(muc.phan)})"]
        if not muc.chan:  # 22/11/2026: cảnh báo luôn kèm lý do không chặn (nhánh này từng để trống lý do)
            kq.ly_do = muc.ly_do_khong_chan or "chuẩn chưa đối chiếu bảng gốc — chỉ cảnh báo, không chặn"
        return kq
    can = [yt for yt in muc.yeu_to if not (yt.khi and not dieu_kien(yt.khi, md, cac_phan))]
    bo_qua = [yt.ten for yt in can if yt.so_lieu and not co_so_lieu]
    can = [yt for yt in can if not (yt.so_lieu and not co_so_lieu)]
    cam = [yt for yt in can if yt.cam]
    can = [yt for yt in can if not yt.cam]
    don_vi = [dv for p in khoi for dv in _don_vi(p)]
    don_vi_dm = [dv for p in khoi for dv in _don_vi(p, de_muc=True)]
    if muc.cung_doan and len(can) > 1:
        # hai đoạn đủ số yếu tố như nhau ⇒ báo theo đoạn có yếu tố ĐẦU (chủ đề của mục): bài gộp có mục Hạn chế từng bị
        # báo «thiếu: hạn chế» theo một đoạn khác, trong khi thứ thiếu là hạn chế của quy trình tổng quan (24/12/2026)
        tot_nhat: Tuple[Tuple[int, bool], List[str], List[str]] = ((-1, False), [], [y.ten for y in can])
        for dv in don_vi:
            co, thieu = [], []
            for yt in can:
                bc = _tim(yt.mau, [dv], yt.nhan, che=yt.che)
                (co.append(f"{yt.ten} — {bc}") if bc else thieu.append(yt.ten))
            hang = (len(co), can[0].ten not in thieu)
            if hang > tot_nhat[0]:
                tot_nhat = (hang, co, thieu)
            if not thieu:
                break
        _, kq.bang_chung, thieu = tot_nhat
        kq.thieu = [f"{t} (phải cùng đoạn/dòng bảng với các yếu tố còn lại)" for t in thieu]
    else:
        for yt in can:
            noi = don_vi_dm if yt.de_muc else don_vi
            if yt.phan:
                rieng = khoi_fn(yt.phan) if khoi_fn else khoi_cua(cac_phan, yt.phan)
                noi = [dv for p in rieng for dv in _don_vi(p, de_muc=yt.de_muc)]
            bc = _tim(yt.mau, noi, yt.nhan, yt.de_muc, yt.che)
            (kq.bang_chung.append(f"{yt.ten} — {bc}") if bc else kq.thieu.append(yt.ten))
    for yt in cam:
        bc = _tim_cam(yt.mau, don_vi)
        if bc:
            kq.thieu.append(f"{yt.ten} — {bc}")
    if kq.thieu:
        kq.trang_thai = "thieu" if muc.chan else "canh_bao"
        if not muc.chan:
            kq.ly_do = muc.ly_do_khong_chan or "chuẩn chưa đối chiếu bảng gốc — chỉ cảnh báo, không chặn"
    elif bo_qua:
        kq.trang_thai = "chua_do"
        kq.ly_do = f"bản thảo chưa có số liệu — chưa đo: {'; '.join(bo_qua)} (không tính là đạt)"
    return kq


def dieu_kien_muc(chuan: str, ma: str, thiet_ke: str = "") -> Optional[str]:
    """Biểu thức «áp dụng khi» của một mục — để bộ sinh đề cương dùng ĐÚNG điều kiện của K17 (không chép lại biểu
    thức)."""
    for m in danh_sach_muc(chuan, thiet_ke) or []:
        if m.ma == ma:
            return m.ap_dung_khi
    return None


def danh_sach_muc(chuan: str, thiet_ke: str, bien_the: Optional[str] = None) -> Optional[List[MucKiem]]:
    """Mục kiểm của một chuẩn; None khi chuẩn chưa có tiêu chí tự động. `bien_the`: mã biến thể thiết kế đã khai, cho
    chuẩn có mục chỉ dành cho thử nghiệm (SAGER 2016)."""
    ma = S.canonical_design_code(thiet_ke) or ""
    if chuan == "STROBE 2007":
        return _muc_strobe(ma)
    if chuan == "RECORD 2015":
        return _muc_record()
    if chuan == "CROSS 2021":
        return _muc_bang("CROSS 2021", _CROSS_TIEU_CHI)
    if chuan == "Việt Nam":
        return _muc_bang("Việt Nam", _VN_TIEU_CHI)
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415 — nạp trễ: mô-đun đó import từ tệp này

    muc = TC.danh_sach_muc_them(chuan)
    return TC.sager_theo_thiet_ke(muc, ma, bien_the) if chuan == "SAGER 2016" and muc else muc


def doi_chieu(md: str, thiet_ke: str, che_do: str = "de_cuong", co_so_lieu: Optional[bool] = None,
              bien_the: Optional[str] = None) -> Dict[str, object]:
    """Đối chiếu đầy đủ: {'chuan': [...], 'ket_qua': [KetQua], 'chua_do': [(chuẩn, lý do)]}.

    `che_do="ban_thao"` (K18, 22/11/2026): đối chiếu BẢN THẢO — mục `ke_hoach`/`bao_cao` thành bắt buộc, tìm theo
    chương IMRAD, RCT dùng CONSORT 2025; `co_so_lieu` False (mặc định: tự nhận khi còn ô [CẦN…]) ⇒ phần kết quả/bàn
    luận báo «chua_do». Thêm khoá 'cau_truc' (chương IMRAD thiếu). Chi tiết: `tieu_chi_ban_thao.py`.

    `bien_the` (02/12/2026): mã biến thể thiết kế — xem `chuan_ap_dung`. Từ 05/12/2026 áp cả cho K18 (bản thảo, bài
    báo giao thức): chuẩn riêng của biến thể đo trên bản thảo như chuẩn cơ sở."""
    if che_do in ("ban_thao", "giao_thuc"):
        import tieu_chi_ban_thao as TB  # noqa: PLC0415 — nạp trễ: mô-đun đó import từ tệp này

        if che_do == "giao_thuc":
            # BÀI BÁO GIAO THỨC: tiêu chí đề cương, phần theo chương IMRAD; `co_so_lieu` True = chế độ nộp
            return TB.doi_chieu_giao_thuc(md, thiet_ke, nghiem=bool(co_so_lieu), bien_the=bien_the)
        return TB.doi_chieu_ban_thao(md, thiet_ke, co_so_lieu=co_so_lieu, bien_the=bien_the)
    if che_do != "de_cuong":
        raise ValueError(f"che_do phải là de_cuong, ban_thao hoặc giao_thuc, nhận {che_do!r}")
    md = unicodedata.normalize("NFC", md)
    cac_phan = tach_phan(md)
    ap_dung = chuan_ap_dung(thiet_ke, md, bien_the)
    ket_qua: List[KetQua] = []
    chua_do: List[Tuple[str, str]] = []
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415 — nạp trễ: mô-đun đó import từ tệp này

    for chuan, _ly_do in ap_dung:
        muc = danh_sach_muc(chuan, thiet_ke, bien_the)
        if muc is None:
            if chuan == CHUAN_BIEN_THE_LA:
                ly = (f"biến thể «{bien_the}» không có trong sổ bien_the_thiet_ke — không xác định được chuẩn báo cáo "
                      "riêng, KHÔNG ĐO ĐƯỢC, không tính là đạt")
            else:
                ly = TC.CHUAN_CHUA_CO_NGUON.get(chuan) or ("chuẩn chưa có tiêu chí kiểm tự động theo mục — KHÔNG ĐO "
                                                           "ĐƯỢC, không tính là đạt")
            chua_do.append((chuan, ly))
            continue
        # (22/11/2026) chuẩn có tiêu chí nhưng CHƯA kiểm chứng trên văn bản nào của hệ ⇒ mọi mục «chưa đo được»;
        # (05/12/2026) trừ biến thể thiết kế đã có văn bản kiểm chứng riêng (`TC.DA_KIEM_CHUNG_THEO_BIEN_THE`)
        chua_kiem = TC.CHUAN_CHUA_CO_VAN_BAN.get(chuan)
        if chua_kiem and bien_the and bien_the in TC.DA_KIEM_CHUNG_THEO_BIEN_THE.get(chuan, ()):
            chua_kiem = None
        if chua_kiem:
            chua_do.append((chuan, chua_kiem))
        ket_qua += [khong_ap_dung_theo_bien_the(m, bien_the) or cham_muc(m, md, cac_phan, chua_do_ly_do=chua_kiem)
                    for m in muc]
    return {"chuan": ap_dung, "ket_qua": ket_qua, "chua_do": chua_do}


def khong_ap_dung_theo_bien_the(muc: MucKiem, bien_the: Optional[str]) -> Optional[KetQua]:
    """KetQua «không áp dụng» khi bảng của chuẩn biến thể bỏ mục này của chuẩn mã chuỗi
    (`tieu_chi_chuan_de_cuong.KHONG_AP_DUNG_THEO_BIEN_THE`, 11/12/2026 — PRISMA-P 14/15a–c/16/17 với tổng quan phạm vi);
    None ⇒ chấm bình thường."""
    if not bien_the:
        return None
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415 — nạp trễ: mô-đun đó import từ tệp này

    ly = TC.KHONG_AP_DUNG_THEO_BIEN_THE.get((muc.chuan, bien_the), {}).get(muc.ma)
    if not ly:
        return None
    return KetQua(muc.chuan, muc.ma, muc.chu_de, muc.tieu_chi, muc.muc_do, "khong_ap_dung",
                  ly_do=f"biến thể {bien_the}: {ly}", nguyen_van=muc.nguyen_van)


def phan_nguoi_doc(nhom: Sequence[KetQua]) -> List[Tuple[str, str]]:
    """[(mã mục, điều người đọc còn phải xét)] của các mục máy vừa chấm. Máy chỉ thấy có câu nói về ý của mục; câu đó
    đúng hay không thì máy không biết (`tieu_chi_chuan_de_cuong.NGUOI_DOC_THEO_CHUAN`). Mục không áp dụng hoặc chỉ áp ở
    bài báo thì bỏ qua."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415 — nạp trễ: mô-đun đó import từ tệp này

    return [(r.ma, TC.NGUOI_DOC_THEO_CHUAN[r.chuan][r.ma]) for r in nhom
            if r.trang_thai not in ("khong_ap_dung", "bao_cao")
            and r.ma in TC.NGUOI_DOC_THEO_CHUAN.get(r.chuan, {})]


def _dong_k17(r: KetQua) -> str:
    return f"K17 {r.chuan} mục {r.ma} ({r.chu_de}) thiếu: {'; '.join(r.thieu)} — {r.tieu_chi}"


def chuan_co_so_chua_do(kq: Dict[str, object]) -> set:
    """Chuẩn CƠ SỞ của thiết kế (lý do áp dụng «thiết kế …») mà K17 chưa đo được. Mã thiết kế ngoài bảng («(không xác
    định)») không tính ở đây: thiết kế ngoài 8 mã đã bị chặn từ G1 (G1-AUTO-02c) — K17 chỉ cảnh báo."""
    return {c for c, ly_do in kq["chuan"] if ly_do.startswith("thiết kế")} & {c for c, _l in kq["chua_do"]}


def loi_k17(md: str, thiet_ke: str, bien_the: Optional[str] = None) -> List[str]:
    """Lỗi K17 cho bộ kiểm đề cương nộp: mục bắt buộc/kế hoạch còn thiếu yếu tố của MỌI chuẩn đã đối chiếu.

    22/11/2026: gỡ tập miễn chặn «chờ bộ sinh phủ» (SPIRIT, PRISMA-P, STARD, TRIPOD+AI, CHEERS) — bộ sinh đề
    cương nộp đã viết đủ mục cho các kịch bản giả lập của các chuẩn này, nên mục thiếu là lỗi chặn như mọi chuẩn
    (COREQ, SRQR, GRAMMS cũng vậy — `tieu_chi_chuan_de_cuong.CHUAN_DA_DOI_CHIEU_CHUA_CHAN` rỗng). Chuẩn CƠ SỞ của
    thiết kế mà hệ CHƯA ĐO ĐƯỢC (không có tiêu chí, hoặc tiêu chí chưa kiểm chứng trên văn bản nào —
    `tieu_chi_chuan_de_cuong.CHUAN_CHUA_CO_VAN_BAN`) cũng là một dòng lỗi: «không đo được» không bao giờ là «đạt», nên
    đề cương không được báo đạt K17 khi chuẩn chính của chính thiết kế đó chưa đo. `bien_the` (02/12/2026): chuẩn
    báo cáo của biến thể thiết kế tính là chuẩn cơ sở (`chuan_cua_bien_the`)."""
    kq = doi_chieu(md, thiet_ke, bien_the=bien_the)
    ra = [_dong_k17(r) for r in kq["ket_qua"] if r.trang_thai == "thieu"]
    co_so = chuan_co_so_chua_do(kq)
    ra += [f"K17 {c} CHƯA ĐO ĐƯỢC — {ly_do}" for c, ly_do in kq["chua_do"] if c in co_so]
    return ra


def canh_bao_k17(md: str, thiet_ke: str, bien_the: Optional[str] = None) -> List[str]:
    """Cảnh báo K17 (không chặn nộp): mục thiếu của chuẩn đã đối chiếu bảng gốc nhưng chưa bật chặn
    (`tieu_chi_chuan_de_cuong.CHUAN_DA_DOI_CHIEU_CHUA_CHAN` — hiện rỗng), mục thiếu của chuẩn thuộc đợt còn dự thảo
    (`CHUAN_THEO_DOT`, kèm mã đợt) và chuẩn CÓ ĐIỀU KIỆN chưa đo được (vd ISPOR BIA) — không tính là đạt."""
    kq = doi_chieu(md, thiet_ke, bien_the=bien_the)
    ra = [_dong_k17(r) + (f" [{r.ly_do}]" if r.chuan in CHUAN_THEO_DOT else " [chưa đối chiếu bảng gốc]")
          for r in kq["ket_qua"] if r.trang_thai == "canh_bao"]
    co_so = chuan_co_so_chua_do(kq)
    ra += [f"K17 {c} chưa đo được — {ly_do} [không tính là đạt]" for c, ly_do in kq["chua_do"] if c not in co_so]
    return ra


def thieu_theo_dot(kq: Dict[str, object]) -> List[str]:
    """Mục còn thiếu của chuẩn thuộc đợt đang dự thảo («SAGER 2016 B1.5»). Ở đề tài thật đó là cảnh báo; bài mẫu của bộ
    giả lập thì phải đủ, vì đợt bật chặn là mọi bài mẫu trượt cùng lúc (26/12/2026)."""
    return sorted(f"{r.chuan} {r.ma}" for r in kq["ket_qua"] if r.trang_thai == "canh_bao" and cho_dot_chuan(r.chuan))


def _do_tac_dong_chuan(chuan: str, khong_ap_dung: str, study: str, gate: str, out_dir: Path,
                       ban_luu: str) -> Dict[str, object]:
    """Phép đo chung của các đợt chuẩn cộng thêm một CHUẨN BÁO CÁO vào K17 cho `dot_chuan.py tac-dong`. Chỉ đọc.

    Đề cương nộp Hội đồng nằm NGOÀI nội dung khoá G1 (bản lưu `qms/luu_tru/G1/` không chứa tệp này) ⇒ phép đo chạy trên
    đề cương hiện hành và không bao giờ trả KHONG_DAT: mục thiếu là việc sửa đề cương, không phải căn cứ mở khoá.
    DAT khi chuẩn không áp dụng, hoặc mọi mục bắt buộc/kế hoạch đều đủ yếu tố; còn lại CHUA_DO kèm mục thiếu."""
    if gate != "G1":
        return {"ket": "CHUA_DO",
                "chi_tiet": [f"đợt {chuan} chưa có phép đo trên nội dung khoá {gate} — bản thảo do K18 đo khi có"]}
    tep = Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
    if not tep.is_file():
        return {"ket": "CHUA_DO", "chi_tiet": [f"không thấy {tep.name}"]}
    kq = doi_chieu(tep.read_text(encoding="utf-8"), _thiet_ke_cua(Path(out_dir)), bien_the=bien_the_cua(Path(out_dir)))
    if chuan not in {c for c, _ in kq["chuan"]}:
        return {"ket": "DAT", "chi_tiet": [khong_ap_dung]}
    muc = [r for r in kq["ket_qua"] if r.chuan == chuan]
    thieu = [r for r in muc if r.trang_thai in ("thieu", "canh_bao")]
    dem = {t: sum(r.trang_thai == t for r in muc) for t in ("dat", "khong_ap_dung", "bao_cao")}
    chi = [f"đo trên {tep.name} hiện hành (ngoài nội dung khoá {ban_luu}): {dem['dat']} đạt · {len(thieu)} thiếu · "
           f"{dem['khong_ap_dung']} không áp dụng · {dem['bao_cao']} chỉ áp ở bài báo"]
    chi += [f"mục {r.ma} ({r.chu_de}) thiếu: {'; '.join(r.thieu)}" for r in thieu]
    return {"ket": "CHUA_DO" if thieu else "DAT", "chi_tiet": chi}


def do_tac_dong_strobe_epic(study: str, gate: str, out_dir: Path, ban_luu: str) -> Dict[str, object]:
    """Phép đo của đợt DC-20261222-STROBE-EPIC (`_do_tac_dong_chuan`)."""
    return _do_tac_dong_chuan(
        "STROBE-EPIC 2026", "mục tiêu không ước lượng tỷ lệ hiện mắc/mới mắc — STROBE-EPIC không áp dụng", study, gate,
        out_dir, ban_luu)


def do_tac_dong_sager(study: str, gate: str, out_dir: Path, ban_luu: str) -> Dict[str, object]:
    """Phép đo của đợt DC-20261226-SAGER-2016 (`_do_tac_dong_chuan`)."""
    return _do_tac_dong_chuan(
        "SAGER 2016", "đề cương không phân tích hoặc so sánh theo giới tính — SAGER không áp dụng", study, gate,
        out_dir, ban_luu)


# ───────────────────────────── CLI ─────────────────────────────
def _thiet_ke_cua(out_dir: Path) -> str:
    try:
        meta = json.loads((out_dir / "study_meta.json").read_text(encoding="utf-8"))
        return str(((meta.get("gate_params") or {}).get("G1") or {}).get("design") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đối chiếu đề cương với từng mục của chuẩn quốc tế và Việt Nam (K17).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--tep", type=Path, help="tệp Markdown (mặc định: đề cương nộp Hội đồng của đề tài)")
    ap.add_argument("--thiet-ke", help="ghi đè mã thiết kế (mặc định: study_meta gate_params.G1.design)")
    ap.add_argument("--bien-the",
                    help="ghi đè mã biến thể thiết kế (mặc định: study_meta gate_params.G1.bien_the_thiet_ke.ma)")
    ap.add_argument("--chi-tiet", action="store_true", help="in cả bằng chứng của mục đạt")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--che-do", choices=("de_cuong", "ban_thao", "giao_thuc"), default="de_cuong",
                    help="ban_thao = bản thảo bài báo (K18); giao_thuc = bài báo giao thức (tiêu chí đề cương, đề mục "
                         "IMRAD); cả hai cần --tep")
    ap.add_argument("--nop", action="store_true",
                    help="(ban_thao) bản sắp nộp: chấm cả phần kết quả dù còn ô [CẦN…]")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    out_dir = BASE / "exports" / a.study
    if a.che_do != "de_cuong" and not a.tep:
        print(f"Chế độ {a.che_do} cần --tep <bài báo .md>")
        return 3
    tep = a.tep or out_dir / f"DE_CUONG_NOP_HOI_DONG_{a.study}.md"
    if not tep.is_file():
        print(f"Không thấy tệp: {tep}")
        return 2
    thiet_ke = a.thiet_ke or _thiet_ke_cua(out_dir)
    bien_the = a.bien_the if a.bien_the is not None else bien_the_cua(out_dir)
    van = tep.read_text(encoding="utf-8")
    kq = doi_chieu(van, thiet_ke, che_do=a.che_do,
                   co_so_lieu=True if a.nop else (False if a.che_do == "giao_thuc" else None),
                   bien_the=bien_the if a.che_do == "de_cuong" else None)
    kqs: List[KetQua] = kq["ket_qua"]
    thieu = [r for r in kqs if r.trang_thai == "thieu"]
    cau_truc: List[str] = list(kq.get("cau_truc") or [])
    # chuẩn CƠ SỞ của thiết kế chưa đo được ⇒ không báo đạt (mã thoát 1), như `loi_k17`
    co_so = chuan_co_so_chua_do(kq)
    chua_do_co_so = [c for c, _l in kq["chua_do"] if c in co_so] if a.che_do == "de_cuong" else []
    if a.json:
        print(json.dumps({"study": a.study, "thiet_ke": thiet_ke, "bien_the": bien_the, "che_do": a.che_do,
                          "chuan": kq["chuan"],
                          "chua_do": kq["chua_do"], "cau_truc": cau_truc, "co_so_lieu": kq.get("co_so_lieu"),
                          "ket_qua": [asdict(r) for r in kqs]}, ensure_ascii=False, indent=1))
        return 1 if (thieu or cau_truc or chua_do_co_so) else 0
    loai = {"ban_thao": "bản thảo (K18)", "giao_thuc": "bài báo giao thức (K18 · tiêu chí K17)"}.get(a.che_do,
                                                                                               "đề cương (K17)")
    print(f"Đối chiếu chuẩn theo mục — {loai} — {a.study} (thiết kế: {thiet_ke or 'chưa ghi'}"
          + (f" · biến thể: {bien_the}" if bien_the and a.che_do == "de_cuong" else "") + ")")
    if a.che_do == "ban_thao":
        print("  số liệu: " + ("đã có — chấm cả kết quả/bàn luận" if kq.get("co_so_lieu") else
                               "CHƯA CÓ (còn ô [CẦN…]) — kết quả/bàn luận báo «chưa đo được»"))
        for x in cau_truc:
            print(f"  ✗ cấu trúc: {x}")
    for ten, ly_do in kq["chuan"]:
        nhom = [r for r in kqs if r.chuan == ten]
        dem = {t: sum(r.trang_thai == t for r in nhom)
               for t in ("dat", "thieu", "canh_bao", "khong_ap_dung", "bao_cao", "chua_do")}
        if ten in dict(kq["chua_do"]):
            print(f"  ⚪ {ten} — {ly_do}: CHƯA ĐO ĐƯỢC — {dict(kq['chua_do'])[ten]}"
                  + (" [chuẩn cơ sở — không báo đạt]" if ten in chua_do_co_so else ""))
            continue
        dau = "✗" if dem["thieu"] else ("⚠" if dem["canh_bao"] else ("⚪" if dem["chua_do"] else "✓"))
        canh = f" · cảnh báo {dem['canh_bao']} (không chặn)" if dem["canh_bao"] else ""
        cd = f" · chưa đo {dem['chua_do']}" if dem["chua_do"] else ""
        bc = f" · chỉ áp khi viết bài báo {dem['bao_cao']}" if a.che_do == "de_cuong" else ""
        print(f"  {dau} {ten} — {ly_do}: đạt {dem['dat']} · thiếu {dem['thieu']}{canh}{cd} · không áp dụng "
              f"{dem['khong_ap_dung']}{bc}")
        for ma, cau in phan_nguoi_doc(nhom):
            print(f"      👁 {ma}: {cau}")
    for r in thieu + [r for r in kqs if r.trang_thai == "canh_bao"]:
        dau = "✗" if r.trang_thai == "thieu" else "⚠"
        print(f"\n{dau} {r.chuan} {r.ma} ({r.chu_de}) — {r.tieu_chi}\n    thiếu: {'; '.join(r.thieu)}")
        if r.vi_tri:
            print(f"    đã tìm ở: {' | '.join(r.vi_tri[:4])}")
        for b in r.bang_chung:
            print(f"    có: {b}")
    if a.chi_tiet:
        for r in kqs:
            if r.trang_thai == "dat":
                print(f"\n✓ {r.chuan} {r.ma} ({r.chu_de})")
                for b in r.bang_chung:
                    print(f"    {b}")
    print("\nĐẠT = có đủ yếu tố trong đúng phần; chất lượng nội dung vẫn cần đọc bằng chứng. Cần bác sĩ kiểm chứng.")
    return 1 if (thieu or cau_truc or chua_do_co_so) else 0


if __name__ == "__main__":
    # 22/11/2026: chạy qua MÔ-ĐUN đã nạp, không qua `__main__` — `tieu_chi_chuan_de_cuong` đăng ký hàm điều kiện vào
    # `kiem_chuan_de_cuong_theo_muc.DIEU_KIEN_HAM`; chạy thẳng tệp thì `__main__` là bản sao khác, sổ hàm rỗng ⇒ lệnh
    # đo đề cương chẩn đoán sập «điều kiện hàm «§xam_lan_nghien_cuu» chưa đăng ký» (đo trên giả lập 22/11).
    import kiem_chuan_de_cuong_theo_muc as _K

    sys.exit(_K.main())
