#!/usr/bin/env python3
"""Khung BIỂU BẢNG chuẩn — bảng trống, biểu đồ, sơ đồ dự kiến — cho chương «Dự kiến kết quả» của đề cương nộp.

VÌ SAO (bác sĩ 19/11/2026): «Tôi đọc qua đề cương thấy phần trình bày biểu bảng chưa có và chưa đúng chuẩn; hãy xây dựng
bổ sung vấn đề này thật hoàn thiện» … «và cả đồ thị và tất cả vấn đề liên quan số liệu phân tích, kết quả phân tích».
Đo ngày đó: chương 5 do máy dựng chỉ chép 2–4 bảng chung của kế hoạch phân tích (bảng nền 2 dòng, ô kết cục «…», dòng
«(12 biến)»), KHÔNG có sơ đồ chọn đối tượng, KHÔNG có biểu đồ, KHÔNG ghi chú chữ viết tắt; bản soạn tay (C1a) đặt tên
bảng
nghiêng và dựng «Hình 5.1» bằng một cái bảng. K1–K8 không có luật nào đo phần này.

Nguồn dựng (đều là quyết định ĐÃ CHỐT của đề tài, không bịa biến):
  - ma trận mục tiêu – biến `_ma-tran-muc-tieu-bien.csv` (mục tiêu, khái niệm, vai trò, biến, kiểu);
  - bộ biến `_bo-bien-rieng.csv` / từ điển G5 (nhãn, kiểu trường, các mức lựa chọn, đơn vị trong ngoặc của nhãn);
  - biến phái sinh `_bien-phai-sinh.csv` (nhãn, nhãn giá trị);
  - đặc tả phân tích `G6_DAC_TA_SAP.json` (phân tích chính/phụ, nhóm nhỏ, độ nhạy, kiểu kết cục → thước đo hiệu ứng).

CHUẨN TRÌNH BÀY (một chỗ duy nhất; `kiem_bieu_bang` đo đúng các điểm này — luật K9 của đề cương nộp):
  1. Bảng, hình (sơ đồ) và biểu đồ đánh số RIÊNG theo chương: Bảng 5.1…, Hình 5.1…, Biểu đồ 5.1…; số liên tục, không
  trùng.
  2. Tên bảng đặt PHÍA TRÊN bảng; tên hình/biểu đồ đặt PHÍA DƯỚI hình; in đậm, căn giữa (bộ xuất Word căn giữa).
  3. Hàng/cột ghi rõ chỉ số thống kê và đơn vị: biến định lượng TB ± ĐLC (gần chuẩn) hoặc trung vị [KTPV]; biến định
  tính
     n (%) kèm mẫu số khi khác N; tỷ lệ và ước lượng hiệu ứng luôn kèm KTC 95%; p ba chữ số thập phân, «< 0,001».
  4. Ngay dưới mỗi bảng có «Ghi chú» giải thích MỌI chữ viết tắt dùng trong bảng, phép kiểm định/mô hình, mẫu số riêng.
  5. Bảng đặc điểm nền KHÔNG có cột p (CONSORT 2010 E&E PMID 20332511; STROBE E&E PMID 18049195 — tránh kiểm định ý
     nghĩa trong bảng mô tả).
  6. Biểu đồ: tên trục kèm đơn vị, thanh sai số là KTC 95%, chú giải nhóm, không 3D; forest plot có đường không hiệu ứng
     (1 với tỷ số — trục log; 0 với hiệu số).
  7. Sơ đồ chọn đối tượng theo chuẩn báo cáo của thiết kế: CONSORT (RCT), STROBE (quan sát), STARD 2015 (chẩn đoán),
     TRIPOD+AI (dự báo), PRISMA 2020 (tổng quan), COREQ (định tính).
  8. Mỗi mục tiêu nghiên cứu có ít nhất một bảng hoặc biểu đồ trả lời nó.

Lệnh:
  python3 tools/khung_bieu_bang.py --study <mã>                 # in chương 5 dựng được (không ghi gì)
  python3 tools/khung_bieu_bang.py --study <mã> --kiem          # chấm K9 trên đề cương nộp hiện có
  python3 tools/khung_bieu_bang.py --study <mã> --thay-chuong --ghi
        # thay ĐÚNG chương «5. DỰ KIẾN KẾT QUẢ» của đề cương nộp hiện có (giữ nguyên mọi chương khác), vẽ hình vào
        # exports/<mã>/bieu-bang/ và xuất lại Word; sao lưu bản cũ trước khi ghi.
  python3 tools/khung_bieu_bang.py --study <mã> --nang-cap --ghi
        # nâng cấp TẠI CHỖ chương soạn tay; chạy lại cho ra văn bản giống hệt. Hình/biểu đồ đã có ảnh được vẽ lại từ
        # nguồn tất định hiện hành vào ĐÚNG tệp đang tham chiếu (sơ đồ chọn ← SO_DO_LUONG_<mã>.csv riêng của đề tài
        # hoặc khung chuẩn; biểu đồ ← khung chuẩn cùng tên; biểu đồ «kịch bản độ nhạy» ← bảng độ nhạy của chương);
        # ảnh trùng từng byte thì không ghi lại; không xác định được nguồn ⇒ giữ ảnh và in lý do.
Mã thoát: 0 đạt/xong · 1 còn lỗi K9 · 2 thiếu dữ kiện (ma trận/đề cương) · 3 tham số sai.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import cau_noi_spss as CNS  # noqa: E402  (bỏ thẻ HTML mà giữ dấu so sánh, 28/12/2026)
import chuan_trinh_bay as CTB  # noqa: E402  (viết hoa chữ đầu dùng chung, 25/12/2026)
from dien_giai_ket_qua import THIET_KE_HIEU_SO_NGUY_CO  # noqa: E402  (thiết kế đo nguy cơ tích luỹ ⇒ RR)

THU_MUC_HINH = "bieu-bang"  # gạch nối, KHÔNG gạch dưới — K4 bắt «a_b» trong văn xuôi là tên biến
X = "…"  # ô số liệu trống của bảng dự kiến (chữ X ngắn để bảng khung đọc gọn trong mã)

CHU_VIET_TAT = {
    "TB": "trung bình", "ĐLC": "độ lệch chuẩn", "KTPV": "khoảng tứ phân vị", "KTC": "khoảng tin cậy",
    "OR": "tỷ số chênh", "PR": "tỷ số tỷ lệ hiện mắc", "RR": "nguy cơ tương đối", "HR": "tỷ số nguy cơ tức thời",
    "AUC": "diện tích dưới đường cong ROC", "ROC": "đường cong đặc trưng hoạt động của bộ thu nhận",
    "PPV": "giá trị dự báo dương", "NPV": "giá trị dự báo âm", "LR+": "tỷ số khả dĩ dương", "LR−": "tỷ số khả dĩ âm",
    "GRADE": "hệ thống phân hạng mức chắc chắn của bằng chứng", "ICC": "hệ số tương quan nội cụm",
    "RD": "hiệu số nguy cơ", "MD": "hiệu số trung bình", "SMD": "hiệu số trung bình chuẩn hoá",
    # 01/12/2026: chỉ số chất lượng đo lường (bảng độ tin cậy, phân tích nhân tố khẳng định, PLS-SEM)
    "CFI": "chỉ số phù hợp so sánh", "TLI": "chỉ số Tucker–Lewis",
    "RMSEA": "căn bậc hai sai số xấp xỉ trung bình", "SRMR": "căn bậc hai phần dư bình phương trung bình chuẩn hoá",
    "AVE": "phương sai trung bình được trích", "HTMT": "tỷ số tương quan dị tính – đơn tính",
    "VIF": "hệ số phóng đại phương sai",
    # 27/12/2026: thước đo của các họ phân tích riêng (`khung_ho_phan_tich`), cùng nghĩa với `viet_tat_ban_nop.NGHIA`
    "SHR": "tỷ số nguy cơ tức thời dưới phân phối", "IRR": "tỷ số tỷ suất",
    "SMR": "tỷ số tử vong hoặc mắc chuẩn hoá", "IVW": "trọng số nghịch đảo phương sai",
    "ICER": "tỷ số chi phí–hiệu quả gia tăng", "NMB": "lợi ích ròng",
}

# Đơn vị của các chỉ số hay dùng làm ngưỡng phân nhóm trong nhãn mức (vd «G3a (eGFR 45–59)», «A2 (UACR 30–300)»):
# nhãn mức thường không ghi đơn vị nên bảng phải ghi ở chú thích (soát 20/11/2026, Bảng 5.2 BTM).
DON_VI_NGUONG = {"eGFR": "mL/phút/1,73 m²", "UACR": "mg/g", "HbA1c": "%", "LDL-C": "mmol/L"}

# Kiểu kết cục của đặc tả phân tích → (tên thước đo, viết tắt, giá trị không hiệu ứng)
THUOC_DO = {
    "binary": ("tỷ số chênh", "OR", 1.0), "logistic": ("tỷ số chênh", "OR", 1.0),
    "ordinal": ("tỷ số chênh chung", "OR", 1.0), "poisson_pr": ("tỷ số tỷ lệ hiện mắc", "PR", 1.0),
    "poisson": ("tỷ số tỷ lệ", "RR", 1.0), "log_binomial": ("nguy cơ tương đối", "RR", 1.0),
    "cox": ("tỷ số nguy cơ tức thời", "HR", 1.0), "survival": ("tỷ số nguy cơ tức thời", "HR", 1.0),
    "linear": ("hiệu số trung bình", "MD", 0.0), "continuous": ("hiệu số trung bình", "MD", 0.0),
}
TEN_CHUAN = {"rct": "CONSORT", "cross_sectional": "STROBE", "cohort": "STROBE", "case_control": "STROBE",
             "diagnostic": "STARD 2015", "prediction": "TRIPOD+AI", "sr_ma": "PRISMA 2020", "qualitative": "COREQ"}


@dataclass
class Bien:
    ten: str
    nhan: str
    kieu: str  # nhi_phan · danh_dinh · thu_tu · lien_tuc · dem · ngay · thoi_gian_den_su_kien · nhieu_lc · van_ban
    muc: List[Tuple[str, str]] = field(default_factory=list)
    don_vi: str = ""
    # Khoảng giá trị hợp lệ của biến điểm (vd thang 1–5) — lấy từ quy tắc mã thiếu của biến phái sinh («mức hợp lệ
    # 1–5»); biểu đồ trung bình dùng làm trục tung (22/11/2026: Biểu đồ 3.1 C1a vẽ trục 0–1 cho điểm thang 1–5).
    thang: Optional[Tuple[float, float]] = None
    # Logic nhánh của từ điển G5 («Branching Logic»): biến chỉ hỏi khi điều kiện đúng. Trước–sau ghép cặp nhận ngày của
    # LẦN ĐO SAU là biến ngày có cùng nhánh với kết cục chính lần sau (05/12/2026 — `_ngay_hai_lan_do`).
    nhanh: str = ""


@dataclass
class Khung:
    loai: str  # bang · hinh · bieu_do
    ten: str
    cot: List[str] = field(default_factory=list)
    dong: List[List[str]] = field(default_factory=list)
    ghi_chu: List[str] = field(default_factory=list)
    dac_ta: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Tên bảng/hình không có hai ngoặc đơn liền nhau (K11, 20/11/2026): nhãn kết cục/mục tiêu mang ngoặc riêng
        # («Gãy xương (trong 2 năm)») + «(Mục tiêu k)» ⇒ «Gãy xương, trong 2 năm (Mục tiêu k)». Giả lập trọn vòng đoàn
        # hệ/RCT bắt được lỗi này ở đề cương máy sinh.
        self.ten = _gon_hai_ngoac(self.ten)


def _gon_hai_ngoac(ten: str) -> str:
    ten = str(ten or "")
    while True:
        moi = re.sub(r"\s*\(([^()]*)\)(\s*\()", r", \1\2", ten, count=1)
        if moi == ten:
            return ten
        ten = moi


@dataclass
class Muc:
    tieu_de: str
    khung: List[Khung] = field(default_factory=list)
    muc_tieu: Optional[int] = None


@dataclass
class NguCanh:
    thiet_ke: str
    muc_tieu: List[str]
    bien: Dict[str, Bien]
    ma_tran: List[Dict[str, str]]
    phan_tich: List[Dict[str, Any]]
    n: Optional[int] = None
    # 20/11/2026: nghiên cứu khai thác hồ sơ CÓ SẴN (miễn đồng thuận) — không có bước «mời tham gia/từ chối».
    hoi_cuu: bool = False
    # 22/11/2026: các hộp sơ đồ luồng RIÊNG của đề tài từ `SO_DO_LUONG_<mã>.csv` (khuôn `ve_bieu_do.py
    # mau-so-do-luong`, cùng tệp G6 dùng vẽ sơ đồ có số) — rỗng khi chưa có tệp hoặc tệp vẫn là mẫu chung của thiết kế.
    luong: List[Dict[str, str]] = field(default_factory=list)
    # 01/12/2026 (ma trận 8 nguyên tắc, TN-HL-09): kế hoạch phân tích có ước lượng CHẤT LƯỢNG ĐO LƯỜNG thì chương dự
    # kiến kết quả phải có khung bảng để điền — trước đó C1a lập kế hoạch Cronbach α/ω/EFA–CFA mà không có bảng nào.
    # `tin_cay`: đặc tả SAP loại «tin_cay» (thang → câu, cặp Spearman, thang có ω); `nhan_to`: SAP có EFA/CFA;
    # `pls`: mô hình PLS-SEM PI chốt ở G1 (cấu trúc, chế độ A/B, đường dẫn).
    tin_cay: List[Dict[str, Any]] = field(default_factory=list)
    nhan_to: bool = False
    pls: Optional[Dict[str, Any]] = None
    # 04/12/2026: mã biến thể thiết kế (`gate_params.G1.bien_the_thiet_ke.ma`) khi biến thể chạy trên đúng mã chuỗi —
    # thử nghiệm BẮT CHÉO trình bày kết cục và tác hại theo ĐIỀU KIỆN × GIAI ĐOẠN, không theo nhóm (CONSORT bắt chéo
    # 2019 mục 17a, 19); rỗng khi không khai.
    bien_the: str = ""
    # 05/12/2026 (M7 bước 3, lượt trọn vòng ts3): biến thể trước–sau — cùng người đo hai lần (ghép cặp, mặc định của bộ
    # tính G3) hay hai mẫu độc lập (`bien_the_thiet_ke.truoc_sau_ghep_cap`); chương dự kiến kết quả trình bày một nhóm
    # tự đối chứng, không theo nhóm phơi nhiễm của mã chuỗi thuần tập.
    ghep_cap: bool = True
    # 06/12/2026 (M5 trọn vòng cat_ngang_dong_thuan): ngưỡng chấp nhận lâm sàng Δ của biến thể đồng thuận hai phương
    # pháp đo (`bien_the_thiet_ke.co_mau.tham_so.nguong_lam_sang`, PI chốt ở G1 — cùng chỗ G6 đọc); None khi không khai.
    nguong_dong_thuan: Optional[float] = None
    # 08/12/2026 (việc 3 — lượt trọn vòng mn5, đọc tay chương 5): thử nghiệm MỘT NHÁNH — p0, p1 PI chốt ở G1
    # (`bien_the_thiet_ke.co_mau.tham_so`) và (n1, r1, n, r) tính lại TẤT ĐỊNH bằng đúng bộ tính G3
    # (`co_mau_bien_the.tinh`, cùng chỗ G6 `run_g6_auto.ap_mot_nhanh` đọc) để bảng quyết định của chương dự kiến kết
    # quả in đúng quy tắc dừng của thiết kế; None khi không phải biến thể này hoặc chưa khai p0.
    mot_nhanh: Optional[Dict[str, Any]] = None
    # 23/12/2026: thử nghiệm ngẫu nhiên theo cụm song song (`bien_the_thiet_ke.ngau_nhien_theo_cum`) — đơn vị phân bổ là
    # cụm, người tham gia được tuyển ở cụm
    theo_cum: bool = False
    # 27/12/2026 (CONSORT cho không kém hơn và tương đương 2012, PMID 23268518, mục 12a, 17a): khung so sánh và biên đã
    # chốt ở `gate_params.G3` (`hypothesis_type`, `margin`, `alpha`, `outcome_direction`); rỗng ở thử nghiệm vượt trội
    khong_kem: Dict[str, Any] = field(default_factory=dict)
    # 27/12/2026: số thứ tự các mục tiêu do cấu phần ĐỊNH TÍNH của thiết kế hỗn hợp trả lời (`hon_hop`); trước đó mục
    # tiêu «tìm hiểu trải nghiệm» nhận bảng n/N, tỷ lệ, KTC
    dinh_tinh: frozenset = frozenset()
    moc_ca: List[float] = field(default_factory=list)  # báo cáo ca: ngày của từng mốc theo dõi định trước (G1)
    # 30/12/2026: kế hoạch phân tích gán đa trị cho phân tích chính ⇒ người thiếu kết cục chính KHÔNG phải lý do loại
    gan_da_tri: bool = False


# ─────────────────────────────── nạp dữ kiện ───────────────────────────────
def _doc_csv(p: Path) -> List[Dict[str, str]]:
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f)]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def _doc_json(p: Path) -> Dict[str, Any]:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def _bo_html(s: str) -> str:
    return re.sub(r"\s+", " ", CNS.bo_html(str(s or ""))).strip()


def _tach_don_vi(nhan: str) -> Tuple[str, str]:
    """(tên, đơn vị ở ngoặc cuối). 27/12/2026: «(KẾT CỤC CHÍNH)», «(mmHg, máy tự tính)» là lời dặn người nhập liệu của
    từ điển; trước đây phần đó được nhận là đơn vị rồi in vào tên bảng, tên cột của đề cương."""
    import hinh_g6 as HG  # noqa: PLC0415

    nhan = HG.bo_nhan_vai(nhan)
    m = re.match(r"^(.*?)\s*\(([^()]{1,25})\)\s*$", nhan)
    if m and re.search(r"[a-zA-Zµ%/²³]|năm|tháng|ngày|phút|giờ|lần|đồng", m.group(2)):
        return m.group(1).strip(), m.group(2).strip()
    return nhan, ""


def _muc_lua_chon(chuoi: str) -> List[Tuple[str, str]]:
    ra = []
    for phan in str(chuoi or "").split("|"):
        if "," in phan:
            ma, nhan = phan.split(",", 1)
            ra.append((ma.strip(), _bo_html(nhan)))
    return ra


_MA_KHOANG = re.compile(r"\b((?:G\d[ab]?)|(?:A\d))\s+([≥<>≤]?\s*[\d.,]+(?:\s*[–-]\s*[\d.,]+)?)")


def _nhan_muc_kem_khoang(muc: List[Tuple[str, str]], dinh_nghia: str, nhan_bien: str) -> List[Tuple[str, str]]:
    """Mức mã hoá kiểu KDIGO («G4», «A2») ⇒ kèm khoảng giá trị từ định nghĩa của biến phái sinh: «G4 (eGFR 15–29)».
    Người đọc hiểu ngay, và mã giai đoạn không bị đọc nhầm thành ký hiệu nội bộ."""
    khoang = {m.group(1): re.sub(r"\s+", " ", m.group(2)).strip() for m in _MA_KHOANG.finditer(dinh_nghia)}
    if not khoang:
        return muc
    chi_so = "eGFR" if re.search(r"eGFR", nhan_bien, re.I) else ("UACR" if re.search(r"albumin", nhan_bien, re.I)
                                                                  else "")
    ra = []
    for ma, nh in muc:
        k = khoang.get(nh.strip())
        ra.append((ma, f"{nh} ({chi_so} {k})".replace("( ", "(") if k else nh))
    return ra


def _lam_sach_mo_ta(ngu: "NguCanh", s: str) -> str:
    """Mô tả phân tích trong đặc tả (viết cho máy) ⇒ câu cho người đọc: tên biến → nhãn, «= 1 (nội tiết)» → «: nội
    tiết», bỏ mã còn lại («= 2»)."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    s = re.sub(r"\s*=\s*\d+\s*\(([^()]+)\)", r": \1", s)
    s = re.sub(r"\(\s*[a-z][a-z0-9]*_[a-z0-9_]+\s*=\s*\d+\s*\)", "", s)

    def _nhan(m: "re.Match") -> str:
        # Chỉ hạ chữ cái đầu (giữ viết tắt): .lower() cả chuỗi từng in «xét nghiệm đủ uacr» (phản biện máy BTM
        # 20/11/2026).
        b = ngu.bien.get(m.group(0))
        return _thuong_dau(b.nhan) if b else m.group(0).replace("_", " ")

    s = re.sub(r"(?<![\w./-])[a-z][a-z0-9]*_[a-z0-9_]+\b", _nhan, s)
    # 08/12/2026: chỉ bỏ MÃ còn sót («= 2»), KHÔNG bỏ số liệu thật — «so với p0 = 30%» từng thành «so với p0%» trong
    # Bảng 5.5 của thử nghiệm một nhánh (số theo sau là % hoặc phần thập phân thì là giá trị, không phải mã).
    s = re.sub(r"\s*=\s*\d+\b(?![,.]\d)(?!\s*%)", "", s)
    # Ngoặc kép văn bản tiếng Việt “…” (đặc tả viết «…» cho máy) — soát 20/11/2026.
    s = s.replace("«", "“").replace("»", "”")
    return _hoa_dau(re.sub(r"\s+", " ", s).strip(" —-"))


TEN_MO_HINH = {"ordinal": "hồi quy logistic thứ tự", "binary": "hồi quy logistic", "logistic": "hồi quy logistic",
               "poisson_pr": "hồi quy Poisson với sai số chuẩn vững", "poisson": "hồi quy Poisson",
               "log_binomial": "hồi quy log-nhị thức", "cox": "hồi quy Cox", "survival": "hồi quy Cox",
               "linear": "hồi quy tuyến tính", "continuous": "hồi quy tuyến tính"}


def _kieu_tu_truong(r: Dict[str, str]) -> str:
    ft = (r.get("Field Type") or "").strip().lower()
    vt = (r.get("Text Validation Type OR Show Slider Number") or "").strip().lower()
    if ft in ("yesno", "truefalse"):
        return "nhi_phan"
    if ft in ("radio", "dropdown"):
        return "nhi_phan" if len(_muc_lua_chon(r.get("Choices, Calculations, OR Slider Labels"))) == 2 else "danh_dinh"
    if ft == "checkbox":
        return "nhieu_lc"
    if ft == "calc" or vt in ("integer", "number") or vt.startswith("number"):
        return "lien_tuc"
    if vt.startswith("date"):
        return "ngay"
    return "van_ban"


def nap_ngu_canh(out_dir: Path, study: str, thiet_ke: str = "", muc_tieu: Optional[Sequence[str]] = None,
                 tu_dien: Optional[List[Dict[str, str]]] = None,
                 ma_tran: Optional[List[Dict[str, str]]] = None) -> NguCanh:
    """Gom dữ kiện đã chốt (chỉ đọc). Nơi gọi đã có sẵn thì truyền vào để khỏi đọc lại."""
    out_dir = Path(out_dir)
    meta = _doc_json(out_dir / "study_meta.json")
    g1 = ((meta.get("gate_params") or {}).get("G1") or {})
    tk = (thiet_ke or str(g1.get("design") or meta.get("design_code") or "")).strip()
    if muc_tieu is None:
        mt = g1.get("objectives") or []
        muc_tieu = [str(x) for x in (mt if isinstance(mt, list) else [mt]) if str(x).strip()]
    if tu_dien is None:
        tep = out_dir / f"G5_REDCap_dictionary_{study}.csv"
        tu_dien = _doc_csv(tep) if tep.is_file() else _doc_csv(out_dir / "_bo-bien-rieng.csv")
    if ma_tran is None:
        ma_tran = _doc_csv(out_dir / "_ma-tran-muc-tieu-bien.csv")
    bien: Dict[str, Bien] = {}
    for r in tu_dien or []:
        ten = (r.get("Variable / Field Name") or "").strip()
        if not ten:
            continue
        nhan, dv = _tach_don_vi(_bo_html(r.get("Field Label")))
        kieu = _kieu_tu_truong(r)
        muc = _muc_lua_chon(r.get("Choices, Calculations, OR Slider Labels")) if kieu != "lien_tuc" else []
        if (r.get("Field Type") or "").lower() == "yesno":
            muc = [("1", "Có"), ("0", "Không")]
        bien[ten] = Bien(ten, nhan, kieu, muc, dv,
                         nhanh=(r.get("Branching Logic (Show field only if...)") or "").strip())
    for r in _doc_csv(out_dir / "_bien-phai-sinh.csv"):
        ten = (r.get("ten_bien") or "").strip()
        if not ten:
            continue
        nhan, dv = _tach_don_vi(_bo_html(r.get("nhan")))
        muc = _nhan_muc_kem_khoang(_muc_lua_chon(r.get("nhan_gia_tri")), r.get("dinh_nghia") or "", nhan)
        cu = bien.get(ten)
        bien[ten] = Bien(ten, nhan or (cu.nhan if cu else ten), cu.kieu if cu else "lien_tuc", muc or
                         (cu.muc if cu else []), dv or (cu.don_vi if cu else ""),
                         _thang_hop_le(r.get("quy_tac_ma_thieu") or "") or (cu.thang if cu else None),
                         nhanh=cu.nhanh if cu else "")
    for r in ma_tran or []:  # kiểu trong ma trận là quyết định của nhóm nghiên cứu — thắng kiểu suy từ trường
        ten, kieu = (r.get("bien") or "").strip(), (r.get("kieu") or "").strip()
        if ten and ten in bien and kieu:
            bien[ten].kieu = kieu
        elif ten and ten not in bien:
            nhan, dv = _tach_don_vi(_hoa_dau(r.get("khai_niem") or ten))
            bien[ten] = Bien(ten, nhan, kieu or "lien_tuc", [], dv)
    dac = _doc_json(out_dir / "G6_DAC_TA_SAP.json")
    g3 = _doc_json(out_dir / "G3_checkpoint.json")
    n = g3.get("confirmed_n") if g3.get("confirmed_n") not in (None, "") else g3.get("n_adjusted")
    try:
        n = int(n) if n is not None else None
    except (TypeError, ValueError):
        n = None
    # 22/11/2026: đề tài THU MỚI có lấy đồng ý (icf_waiver_requested = false) không phải hồi cứu dù có khai thác thêm
    # nguồn CÓ SẴN (C1a) — MỘT quy tắc dùng chung với mẫu sơ đồ luồng G6 tự tạo (`ve_bieu_do.la_hoi_cuu`).
    import ve_bieu_do as VB  # noqa: PLC0415

    hoi_cuu = VB.la_hoi_cuu(meta)
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    bt = BTTK.khoi(meta).get("ma") if tk in (BTTK.tra(meta).get("ma_chuoi") or ()) else ""
    ghep = BTTK.truoc_sau_ghep_cap(meta) if bt == "before_after" else True
    luong = _doc_csv(out_dir / f"SO_DO_LUONG_{study}.csv")
    # 05/12/2026: G6 tạo mẫu theo khuôn của BIẾN THỂ (`bien_the_thiet_ke.thiet_ke_hinh`, trước–sau có hộp «không có lần
    # đo sau») — mẫu đó cũng là mẫu chung, chưa mang thông tin riêng của đề tài
    tk_hinh = (BTTK.thiet_ke_hinh(meta) or "") if bt else ""
    if luong and (_la_mau_chung_luong(luong, tk) or (tk_hinh and _la_mau_chung_luong(luong, tk_hinh, ghep))):
        luong = []
    pt = [p for p in (dac.get("phan_tich") or []) if isinstance(p, dict)]
    tin_cay = [p for p in pt if str((p.get("tham_so") or {}).get("loai_bo_sung") or "") == "tin_cay"]
    nhan_to = any(str((p.get("tham_so") or {}).get("phan_tich_nhan_to") or "") for p in pt)
    import hon_hop as HH  # noqa: PLC0415
    import pls_sem as PLS  # noqa: PLC0415

    pls = PLS.khoi_g1(meta) if tk == "cross_sectional" else None
    nguong = None
    if bt == "method_agreement":
        cm = BTTK.khoi(meta).get("co_mau")
        nl = ((cm.get("tham_so") or {}) if isinstance(cm, dict) else {}).get("nguong_lam_sang")
        nguong = float(nl) if isinstance(nl, (int, float)) and not isinstance(nl, bool) and nl > 0 else None
    mn = _tham_so_mot_nhanh(BTTK.khoi(meta)) if bt == "single_arm" else None
    return NguCanh(tk, list(muc_tieu or []), bien, list(ma_tran or []), pt, n, hoi_cuu, luong,
                   # 16/12/2026: khung bảng/sơ đồ theo BỘ MÁY — biến thể kế thừa (QI ← ITS) dùng khuôn gốc
                   tin_cay=tin_cay, nhan_to=nhan_to, pls=pls, bien_the=BTTK.bo_may(bt), ghep_cap=ghep,
                   nguong_dong_thuan=nguong, mot_nhanh=mn,
                   theo_cum=tk == "rct" and BTTK.ngau_nhien_theo_cum(meta),
                   khong_kem=_khung_khong_kem((meta.get("gate_params") or {}).get("G3")) if tk == "rct" else {},
                   dinh_tinh=HH.muc_tieu_dinh_tinh(meta), moc_ca=BTTK.moc_thoi_gian_ca(meta) or [],
                   gan_da_tri=_gan_da_tri_chinh(out_dir, study, tk, bt))


def _gan_da_tri_chinh(out_dir: Path, study: str, tk: str, bt: Any) -> bool:
    """SAP §6 nói KẾT QUẢ CHÍNH là ước lượng gộp từ gán đa trị (câu của khuôn `run_g4_auto`)? Biến thể có cách phân tích
    riêng (Simon, đo lặp, nguy cơ cạnh tranh…) giữ hộp luồng của nó."""
    if tk not in ("rct", "cohort", "case_control") or bt:
        return False
    try:
        sap = (Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md").read_text(encoding="utf-8")
    except OSError:
        return False
    return bool(re.search(r"kết quả chính là ước lượng gộp từ gán đa trị", unicodedata.normalize("NFC", sap)))


def _khung_khong_kem(g3: Any) -> Dict[str, Any]:
    """Loại giả thuyết, biên Δ, mức tin cậy hai phía (1 − 2α) và chiều kết cục của thử nghiệm so với biên; {} khi là thử
    nghiệm vượt trội hoặc chưa khai biên."""
    g3 = g3 if isinstance(g3, dict) else {}
    loai, bien = str(g3.get("hypothesis_type") or ""), g3.get("margin")
    if loai not in ("non_inferiority", "equivalence") or isinstance(bien, bool) or not isinstance(bien, (int, float)):
        return {}
    al = g3.get("alpha")
    return {"loai": loai, "bien": float(bien), "chieu": str(g3.get("outcome_direction") or ""),
            "muc": _so_gon(round(100 * (1 - 2 * al), 1)) if isinstance(al, (int, float)) and 0 < al < 0.5 else ""}


def _tham_so_mot_nhanh(khoi: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Tham số thiết kế của thử nghiệm một nhánh (08/12/2026): p0, p1 từ khối biến thể G1 ĐÃ CHỐT; hai giai đoạn
    (mặc định, `hai_giai_doan` khác false) thì (n1, r1, n, r) tính lại bằng bộ tính G3 — cùng tham số thì cùng số với
    mục cỡ mẫu và với G6. Thiếu p0 hoặc bộ tính báo lỗi ⇒ chỉ giữ những gì có (bảng in quy tắc theo ký hiệu, không bịa
    số)."""
    cm = khoi.get("co_mau") if isinstance(khoi, dict) else None
    ts = (cm.get("tham_so") or {}) if isinstance(cm, dict) else {}
    p0, p1 = ts.get("p0"), ts.get("p1")
    if isinstance(p0, bool) or not isinstance(p0, (int, float)) or not 0 < p0 < 1:
        return None
    ra: Dict[str, Any] = {"p0": float(p0), "hai_giai_doan": ts.get("hai_giai_doan", True) is not False}
    if isinstance(p1, (int, float)) and not isinstance(p1, bool) and 0 < p1 < 1:
        ra["p1"] = float(p1)
    if ra["hai_giai_doan"]:
        import co_mau_bien_the as CMBT  # noqa: PLC0415

        try:
            kq = CMBT.tinh("single_arm", ts)["ket_qua"]
            ra.update({"n1": int(kq["n1"]), "r1": int(kq["r1"]), "n": int(kq["n"]), "r": int(kq["r"])})
        except (KeyError, TypeError, ValueError):
            pass
    return ra


_THANG_RE = re.compile(r"mức hợp lệ\s*(\d+(?:[.,]\d+)?)\s*[–-]\s*(\d+(?:[.,]\d+)?)", re.I)


def _thang_hop_le(quy_tac: str) -> Optional[Tuple[float, float]]:
    """«… mức hợp lệ 1–5» ⇒ (1.0, 5.0); không khai ⇒ None (không đoán thang)."""
    m = _THANG_RE.search(str(quy_tac or ""))
    if not m:
        return None
    a, b = (float(x.replace(",", ".")) for x in m.groups())
    return (a, b) if a < b else None


def _la_mau_chung_luong(dong: List[Dict[str, str]], tk: str, ghep_cap: bool = True) -> bool:
    """Tệp sơ đồ luồng còn đúng MẪU CHUNG của thiết kế (G6 tự tạo khi chưa có, `ve_bieu_do.mau_so_do_luong`, bản tiến
    cứu hay hồi cứu) ⇒ chưa mang thông tin riêng của đề tài; khung chuẩn của thiết kế (có nhánh hồi cứu/CONSORT/STARD…)
    đầy đủ hơn."""
    try:
        import ve_bieu_do as VB  # noqa: PLC0415

        # 05/12/2026: cả mẫu riêng của biến thể (bắt chéo, bậc thang) — G6 tạo mẫu đó cho đề tài có biến thể
        mau = [VB.mau_so_do_luong(tk, hc, ghep_cap, bt) for hc in (False, True)
               for bt in (None, *VB.MAU_SO_DO_LUONG_BIEN_THE)]
    except (SystemExit, ImportError):
        return False

    def _khoa(rs: Sequence[Dict[str, str]]) -> List[Tuple[str, ...]]:
        return [tuple(str(r.get(c) or "").strip() for c in ("buoc", "loai", "nhanh", "ly_do")) for r in rs]
    return any(_khoa(dong) == _khoa(m) for m in mau)


# ─────────────────────────────── tiện ích chữ ───────────────────────────────
def _hoa_dau(s: str) -> str:
    return CTB.hoa_dau(re.sub(r"\s+", " ", str(s or "")).strip())


def _cat_ranh_gioi_ve(s: str, toi_da: int = 200) -> str:
    """Tên dài quá `toi_da` ký tự thì dừng ở ranh giới VẾ câu ngoài ngoặc: dấu «;» hoặc «—», rồi dấu «,», rồi trước
    ngoặc mở; không có ranh giới nào ⇒ giữ nguyên. 27/12/2026: cắt theo từ rồi thêm «…» để lại câu cụt trong bảng của
    đề cương («…không vi phạm đề…»), mà «…» ở bảng dự kiến lại là ô chờ số nên luật K9 báo «hàng giữ chỗ»."""
    s = str(s or "")
    if len(s) <= toi_da:
        return s
    sau, ranh = 0, {";": 0, ",": 0, "(": 0}
    for i, c in enumerate(s[:toi_da + 1]):
        if sau == 0 and i > toi_da // 5:
            if c in ";,":
                ranh[c] = i
            elif s.startswith(" — ", i):
                ranh[";"] = i
            elif s.startswith(" (", i):
                ranh["("] = i
        sau = max(0, sau + (c in "([") - (c in ")]"))
    cat = ranh[";"] or ranh[","] or ranh["("]
    return s[:cat].rstrip(" ,;:—-") if cat else s


def _ten_phan_tich(s: str) -> str:
    """Tên một phân tích trong bảng dự kiến. «Định nghĩa thay thế: A thay B — lý do» giữ trọn A và B, bỏ lý do (đã có ở
    mục phân tích): cắt ở 110 ký tự từng làm mất chính tên biến được thay (24/12/2026)."""
    s = str(s or "")
    return s.split(" — ")[0] if s.startswith("Định nghĩa thay thế:") else _cat_ranh_gioi_ve(s)


def _thuong_dau(s: str) -> str:
    """Hạ chữ cái đầu khi nó không mở đầu một viết tắt («Việc không…» → «việc không…»; «UACR…» giữ nguyên)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(s).replace("chủ Nhật", "chủ nhật")  # nhãn mức «Chủ Nhật» của bộ biến


def _bo_ngoac_noi_bo(s: str) -> str:
    return re.sub(r"\s*\([^()]*(?:\bMT\s*\d|biến phụ thuộc|biến độc lập)[^()]*\)", "", str(s or "")).strip()


def _muc_duong(b: "Bien") -> Tuple[str, str]:
    """Mức «dương» của biến nhị phân để trình bày một hàng n (%): «Có/Đúng» nếu có, rồi mã 1, rồi mức đầu."""
    for m in b.muc:
        if m[1].strip().lower() in ("có", "đúng", "yes"):
            return m
    for m in b.muc:
        if m[0].strip() == "1":
            return m
    return b.muc[0] if b.muc else ("1", "Có")


def _muc_theo_tham_chieu(b: "Bien") -> List[Tuple[str, str]]:
    """Các mức theo thứ tự trình bày, mức ĐẦU là nhóm tham chiếu: biến có/không lấy «Không» làm tham chiếu; biến khác
    giữ thứ tự mã trong bộ biến (mã nhỏ nhất làm tham chiếu)."""
    khong = [m for m in b.muc if m[1].strip().lower() in ("không", "sai", "no")]
    if not khong and sorted(m[0].strip() for m in b.muc) == ["0", "1"]:
        # 27/12/2026: bộ biến khai «1 = Tin nhắn SMS, 0 = Chăm sóc thường quy»; G6 lấy mã nhỏ nhất làm tham chiếu
        khong = [m for m in b.muc if m[0].strip() == "0"]
    return khong + [m for m in b.muc if m not in khong] if khong else list(b.muc)


def _ten_muc_tieu(s: str) -> str:
    s = re.sub(r"^\s*(?:MT|Mục tiêu)\s*\d+\s*(?:\([^)]*\))?\s*[:.–-]\s*", "", str(s or "")).strip()
    return s.rstrip(". ")


def _ten_muc_tieu_ngan(s: str) -> str:
    """Tên mục tiêu dùng làm TIÊU ĐỀ mục: bỏ phần diễn giải sau « — » và các ngoặc đơn (soát 20/11/2026 — tiêu đề 5.2
    của BTM dài ba dòng vì chép cả danh sách kết cục). Nội dung đầy đủ của mục tiêu vẫn ở chương 2."""
    s = _ten_muc_tieu(s).split(" — ")[0]
    s = re.sub(r"\s*\([^()]*\)", "", s)
    return re.sub(r"\s+", " ", s).strip().rstrip(".,;: ")


_NOI_BO_RE = re.compile(r"\bMT\s*\d|biến phụ thuộc|biến độc lập", re.I)
_DON_VI_THANG_RE = re.compile(r"^đơn vị\s+(\d+(?:[.,]\d+)?)\s+(\S.*)$", re.I)
_DON_VI_GOC_RE = re.compile(r"\((năm|tháng|tuần|ngày|giờ|phút|kg|cm|mmHg|%|kg/m²|lần)\)")


def _don_vi_bien(b: Optional["Bien"]) -> Tuple[str, str]:
    """(đơn vị gốc, bước thang của biến đã chia thang). «đơn vị 5 năm» ⇒ («năm», «5»); «năm» ⇒ («năm», «»); không khai
    đơn vị nhưng nhãn có «(năm)» (vd «Tuổi (năm) tại lượt khám…») ⇒ («năm», «»). Ngoặc ghi chú nội bộ («biến phụ thuộc
    của MT3») KHÔNG phải đơn vị."""
    if b is None:
        return "", ""
    dv = (b.don_vi or "").strip()
    if dv and _NOI_BO_RE.search(dv):
        dv = ""
    m = _DON_VI_THANG_RE.match(dv)
    if m:
        return m.group(2).strip(), m.group(1)
    if dv:
        return dv, ""
    m = _DON_VI_GOC_RE.search(b.nhan or "")
    return (m.group(1), "") if m else ("", "")


def _buoc_tang(b: Optional["Bien"], ts: Dict[str, Any], ten: str) -> str:
    """Ô «Nhóm / đơn vị» của biến liên tục trong bảng yếu tố liên quan: «mỗi 10 năm tăng thêm» khi biết bước — từ biến
    đã chia thang («đơn vị 5 năm») hoặc `don_vi_phoi_nhiem` của biến phơi nhiễm chính trong đặc tả SAP. Trước
    20/11/2026 luôn in «mỗi đơn vị tăng» ⇒ lệch SAP BTM («tuổi mỗi 10 năm»)."""
    goc, buoc = _don_vi_bien(b)
    dv_pn = ts.get("don_vi_phoi_nhiem")
    if not buoc and ten and ten == ts.get("group") and isinstance(dv_pn, (int, float)) and not isinstance(dv_pn, bool) \
            and dv_pn > 0:
        buoc = str(int(dv_pn)) if float(dv_pn).is_integer() else str(dv_pn).replace(".", ",")
    if goc == "%":  # 27/12/2026: «mỗi 10 % tăng thêm» đọc thành tăng tương đối 10%
        return f"mỗi {buoc or 1} điểm % tăng thêm"
    if buoc:
        return f"mỗi {buoc} {goc or 'đơn vị'} tăng thêm"
    return f"mỗi {goc} tăng thêm" if goc else "mỗi đơn vị tăng thêm"


def _so_gon(x: float) -> str:
    """5.0 ⇒ «5»; 2.5 ⇒ «2,5» (dấu phẩy thập phân)."""
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")


def _nhan_bien(nc: NguCanh, ten: str, khai_niem: str = "", don_vi: bool = True) -> str:
    """Nhãn biến để in. `don_vi=False`: không gắn đơn vị (bảng yếu tố liên quan ghi bước tăng ở cột riêng). Đơn vị là
    ghi chú nội bộ («biến phụ thuộc của MT3») thì bỏ — trước 20/11/2026 nó lọt vào tên Bảng 5.4–5.5/Biểu đồ 5.3."""
    import hinh_g6 as HG  # noqa: PLC0415

    b = nc.bien.get(ten)
    # 27/12/2026: vai viết hoa của từ điển («(PHƠI NHIỄM)», «KẾT CỤC CHÍNH — …») là chữ dặn người nhập liệu, bản thảo đã
    # bỏ từ 24/12/2026; đề cương in ở tên cột và tên hình
    nhan = HG.bo_nhan_vai(_bo_ngoac_noi_bo(khai_niem or (b.nhan if b else "") or ten))
    nhan = _hoa_dau(nhan) if khai_niem else nhan
    dv = (b.don_vi or "").strip() if b else ""
    dv = "" if _NOI_BO_RE.search(dv) else dv
    nhan = re.sub(r"\s*\([^()]*\)\s*$", "", nhan) if dv and nhan.endswith(")") else nhan
    nhan = nhan.replace("_", " ")
    return f"{nhan} ({dv})" if don_vi and dv and f"({dv})" not in nhan else nhan


def _khai_niem(ngu: NguCanh, ten: str) -> str:
    for r in ngu.ma_tran:
        if (r.get("bien") or "").strip() == ten and (r.get("khai_niem") or "").strip():
            return r["khai_niem"].strip()
    return ""


def _dong_ma_tran(nc: NguCanh, muc_tieu: Optional[int] = None, vai: Iterable[str] = ()) -> List[Dict[str, str]]:
    vai = set(vai)
    ra, da = [], set()
    for r in nc.ma_tran:
        if muc_tieu is not None and str(r.get("muc_tieu") or "").strip() != str(muc_tieu):
            continue
        if vai and (r.get("vai_tro") or "").strip() not in vai:
            continue
        b = (r.get("bien") or "").strip()
        if b and b not in da:
            da.add(b)
            ra.append(r)
    return ra


def _dong_mo_ta(nc: NguCanh, ten: str, khai_niem: str, so_cot: int, chi_so: bool = True) -> List[List[str]]:
    """Hàng của một biến trong bảng mô tả: định lượng một hàng «TB ± ĐLC»; nhị phân một hàng «n (%)»; định danh/thứ tự
    một hàng tiêu đề + mỗi mức một hàng (đúng các mức trong bộ biến — không bịa mức)."""
    b = nc.bien.get(ten) or Bien(ten, ten, "lien_tuc")
    nhan = _nhan_bien(nc, ten, khai_niem)
    kieu = b.kieu
    if kieu in ("lien_tuc", "dem"):
        # Bảng mô tả trình bày theo ĐƠN VỊ GỐC («Thời gian mắc ĐTĐ (năm)», «BMI (kg/m²)»), không theo thang đã chia
        # cho mô hình («đơn vị 5 năm») — soát 20/11/2026.
        goc, _buoc = _don_vi_bien(b)
        nhan = _nhan_bien(nc, ten, khai_niem, don_vi=False)
        if goc and f"({goc})" not in nhan:
            nhan = f"{nhan} ({goc})"
        return [[f"{nhan}, TB ± ĐLC hoặc trung vị [KTPV]" if chi_so else nhan] + [f"{X} ± {X}"] * so_cot]
    if kieu == "nhi_phan":
        muc = _muc_duong(b)[1] if b.muc else "Có"
        mo_ta = nhan if muc in ("Có", "Đúng") else f"{nhan}: {_thuong_dau(muc)}"
        return [[f"{mo_ta}, n (%)"] + [f"{X} ({X})"] * so_cot]
    if kieu in ("danh_dinh", "thu_tu", "nhieu_lc") and b.muc:
        dong = [[f"{nhan}, n (%)" + (" ¹" if kieu == "nhieu_lc" else "")] + [""] * so_cot]
        dong += [[f"– {m[1]}"] + [f"{X} ({X})"] * so_cot for m in b.muc]
        return dong
    if kieu in ("danh_dinh", "thu_tu", "nhieu_lc"):
        return [[f"{nhan} (theo từng nhóm), n (%)"] + [f"{X} ({X})"] * so_cot]
    return []


def _ghi_chu(cot: Sequence[str], dong: Sequence[Sequence[str]], them: Sequence[str] = ()) -> List[str]:
    chu = " ".join(cot) + " " + " ".join(" ".join(d) for d in dong)
    vt = [f"{k}: {v}" for k, v in CHU_VIET_TAT.items() if re.search(rf"(?<![\wÀ-ỹ]){re.escape(k)}(?![\wÀ-ỹ])", chu)]
    ra = []
    if vt:
        ra.append("Chữ viết tắt — " + "; ".join(vt) + ".")
    if "¹" in chu:
        ra.append("¹ Câu hỏi nhiều lựa chọn: một người có thể chọn nhiều mức, tổng tỷ lệ có thể vượt 100%.")
    ra.extend(them)
    return ra


# ─────────────────────────────── nhóm so sánh ───────────────────────────────
def _phan_tich_chinh(nc: NguCanh) -> Dict[str, Any]:
    for p in nc.phan_tich:
        if p.get("vai") == "chinh" and not p.get("chua_tu_dong"):
            return p
    return {}


def _tu_doi_chung(nc: NguCanh) -> Optional[Dict[str, str]]:
    """Tên gọi người, dòng dữ liệu, dòng ca, dòng đối chứng khi biến thể là thiết kế tự đối chứng (ca bắt chéo)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return (BTTK.BIEN_THE.get(nc.bien_the) or {}).get("tu_doi_chung")


def _bien_nhom(nc: NguCanh) -> Optional[str]:
    """Biến chia cột của bảng đặc điểm và nhánh của sơ đồ. 24/12/2026 (đọc đề cương bệnh–chứng): bệnh–chứng chọn người
    theo tình trạng bệnh, nên cột «nhóm bệnh, nhóm chứng» là KẾT CỤC; lấy biến nhóm của phân tích chính (phơi nhiễm)
    từng cho Bảng 5.1 mang tên «Đặc điểm của nhóm bệnh và nhóm chứng» mà hai cột là «Không | Có» phơi nhiễm."""
    ts = _phan_tich_chinh(nc).get("tham_so") or {}
    g = ts.get("group")
    if nc.thiet_ke == "case_control" and ts.get("outcome"):
        return str(ts["outcome"])
    if g and nc.thiet_ke in ("rct", "cohort"):
        return str(g)
    if nc.thiet_ke in ("rct", "cohort"):
        pn = _dong_ma_tran(nc, vai=("phoi_nhiem",))
        return (pn[0].get("bien") or "").strip() if pn else None
    if nc.thiet_ke == "case_control":
        kc = _dong_ma_tran(nc, vai=("ket_cuc_chinh",))
        return (kc[0].get("bien") or "").strip() if kc else None
    return None


def _cot_nhom(nc: NguCanh, ten: Optional[str], mac_dinh: Tuple[str, str]) -> List[str]:
    b = nc.bien.get(ten) if ten else None
    muc = [m[1] for m in (b.muc if b else [])][:4]
    if nc.thiet_ke in ("rct", "cohort") and len(muc) >= 2:
        # 27/12/2026: «Không | Có» không nói là nhóm nào, và thứ tự khác Bảng 1 của G6 (nhóm tham chiếu trước)
        return [f"{g} (n = {X})" for g in KHP.ten_nhom(nc, str(ten))[:4]]
    if nc.thiet_ke == "case_control" and len(muc) == 2 and [m[0] for m in b.muc][:2] == ["0", "1"]:
        muc = muc[::-1]  # ca bệnh trước, chứng sau — cùng thứ tự với sơ đồ luồng và Bảng 1 của G6
    if len(muc) >= 2:
        return [f"{_hoa_dau(m)} (n = {X})" for m in muc]
    return [f"{m} (n = {X})" for m in mac_dinh]


# ─────────────────────────────── sơ đồ chọn đối tượng ───────────────────────────────
#: (11/12/2026, YC-06 — trọn vòng tổng quan phạm vi) Biến thể LẬP BẢN ĐỒ CHỨNG CỨ: mã chuỗi sr_ma nhưng không gộp
#: hiệu ứng (PRISMA-ScR 2018, JBI 2020) — chương dự kiến kết quả không có bảng tóm tắt hiệu ứng/GRADE, RoB 2 hay forest
#: plot của tổng quan gộp; thay bằng sơ đồ chọn nguồn (PRISMA-ScR 17), bảng đặc điểm TỪNG nguồn kèm trích dẫn (18), bảng
#: tần suất kèm KTC 95% Wilson và bản đồ chứng cứ hai chiều theo mục tiêu (21) — đúng các phân tích họ «ban_do» của G6.
BIEN_THE_BAN_DO = ("scoping_review",)
#: (11/12/2026, YC-06 — trọn vòng gộp mạng lưới) Biến thể GỘP MẠNG LƯỚI: mã chuỗi sr_ma nhưng kết quả là MẠNG các so
#: sánh (PRISMA-NMA 2015, PMID 26030634) — khung gộp cặp đôi (một RR gộp, forest plot từng nghiên cứu, funnel plot, bảng
#: GRADE) không có thật. Thay bằng: số thử nghiệm và số người theo từng so sánh trực tiếp kèm khoảng trống chứng cứ
#: (S4), đồ thị mạng lưới (S3), hiệu ứng so với can thiệp tham chiếu kèm P-score và độ tin cậy CINeMA, biểu đồ rừng so
#: với tham chiếu và bảng đấu cặp (21), bảng không đồng nhất – không nhất quán (S5) và kết quả các mạng lưới thay thế
#: (23) — đúng các đầu ra họ «gop_mang_luoi» của G6 (`mo_hinh_gop_mang_luoi`, `bieu_do_gop_mang_luoi`).
BIEN_THE_GOP_MANG_LUOI = ("network_meta_analysis",)


def _so_do(nc: NguCanh) -> Khung:
    tk = nc.thiet_ke
    n = f"(n = {X})"
    mau_bt: List[Dict[str, str]] = []
    if nc.bien_the == "before_after":
        # 05/12/2026 (TREND 2004 mục 13; lượt trọn vòng ts3): một nhóm tự đối chứng — khuôn thuần tập chia «nhóm phơi
        # nhiễm / không phơi nhiễm» không có thật. Hộp lấy ĐÚNG khuôn G6 tạo (`ve_bieu_do.mau_so_do_luong("truoc_sau")`:
        # lần đo trước → không có lần đo sau → phân tích ghép cặp; hai mẫu độc lập ⇒ mỗi thời kỳ một nhánh) để hình đề
        # cương và hình G6 có cùng các hộp; đề tài đã có sổ riêng thì lấy sổ.
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("truoc_sau", nc.hoi_cuu, nc.ghep_cap)
        buoc, tach = [], []
        ten = ("Sơ đồ chọn đối tượng nghiên cứu và theo dõi qua hai lần đo (theo TREND)" if nc.ghep_cap else
               "Sơ đồ chọn đối tượng nghiên cứu ở thời kỳ trước và thời kỳ sau (theo TREND)")
    elif nc.bien_the == "single_arm":
        # 08/12/2026 (TREND 2004 mục 13; lượt trọn vòng mn5): thử nghiệm một nhánh không có «nhóm phơi nhiễm / không
        # phơi nhiễm» của mã chuỗi thuần tập — hộp lấy ĐÚNG khuôn G6 tạo (`ve_bieu_do.mau_so_do_luong("mot_nhanh")`:
        # tuyển qua hai giai đoạn → mất dấu tính là không đáp ứng, vẫn phân tích → phân tích theo ý định điều trị);
        # đề tài đã có sổ riêng thì lấy sổ.
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("mot_nhanh", nc.hoi_cuu)
        buoc, tach = [], []
        hai = not nc.mot_nhanh or nc.mot_nhanh.get("hai_giai_doan", True)
        # tên giữ cụm «chọn đối tượng» — hình bắt buộc của mã chuỗi thuần tập (`BAT_BUOC["cohort"]`, K9)
        ten = ("Sơ đồ chọn đối tượng nghiên cứu qua hai giai đoạn tuyển và đánh giá kết cục (theo TREND)" if hai else
               "Sơ đồ chọn đối tượng nghiên cứu và đánh giá kết cục (theo TREND)")
    elif nc.bien_the == "ecological":
        # 17/12/2026 (loại 11/23 — nghiên cứu sinh thái): khu vực của khung mẫu → bị loại → phân tích, MỘT trục, đơn vị
        # là KHU VỰC — khuôn cắt ngang (người được mời, từ chối, tham gia) không có thật. Hộp lấy ĐÚNG khuôn G6 tạo
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["sinh_thai"]`).
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("cross_sectional", nc.hoi_cuu, bien_the="sinh_thai")
        buoc, tach = [], []
        # tên giữ cụm «chọn đối tượng» — hình bắt buộc của mã chuỗi cắt ngang (`BAT_BUOC["cross_sectional"]`, K9)
        ten = "Sơ đồ chọn đối tượng nghiên cứu sinh thái: khu vực của khung mẫu, khu vực bị loại và khu vực phân tích"
    elif nc.bien_the == "genetic_association":
        # 17/12/2026 (loại 12/23 — liên quan di truyền): khuôn bệnh–chứng THÊM bước lấy mẫu sinh học và định
        # kiểu gen (STREGA 2009 mục 13a). Hộp lấy ĐÚNG khuôn G6 tạo
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["di_truyen"]`).
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("case_control", nc.hoi_cuu, bien_the="di_truyen")
        buoc, tach = [], []
        ten = ("Sơ đồ chọn đối tượng nghiên cứu liên quan di truyền: ca bệnh và chứng tiềm năng, người định "
               "kiểu gen được và người đưa vào phân tích")
    elif nc.bien_the == "case_crossover":
        # 24/12/2026 (đọc trọn bài ca bắt chéo): nghiên cứu chỉ gồm ca, mỗi ca là đối chứng của chính mình — MỘT trục,
        # khuôn bệnh–chứng hai nhánh kể người chứng không có thật. Hộp lấy ĐÚNG khuôn G6 tạo
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["ca_bat_cheo"]`).
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("case_control", nc.hoi_cuu, bien_the="ca_bat_cheo")
        buoc, tach = [], []
        # tên giữ cụm «chọn đối tượng» — hình bắt buộc của mã chuỗi bệnh–chứng (`BAT_BUOC["case_control"]`, K9)
        ten = "Sơ đồ chọn đối tượng nghiên cứu ca bắt chéo: ca bệnh tiềm năng, ca không tham gia và ca phân tích"
    elif nc.bien_the == "self_controlled_case_series":
        # 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): ca xác định → ca có phơi nhiễm trong giai đoạn quan sát →
        # phân tích, MỘT trục (không nhóm so sánh) — khuôn thuần tập «nhóm phơi nhiễm / không phơi nhiễm» sai cho thiết
        # kế chỉ có ca. Hộp lấy ĐÚNG khuôn G6 tạo (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["sccs"]`).
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("cohort", nc.hoi_cuu, bien_the="sccs")
        buoc, tach = [], []
        # tên giữ cụm «chọn đối tượng» — hình bắt buộc của mã chuỗi thuần tập (`BAT_BUOC["cohort"]`, K9)
        ten = "Sơ đồ chọn đối tượng nghiên cứu chuỗi ca tự đối chứng: ca xác định, ca có phơi nhiễm và ca phân tích"
    elif nc.bien_the == "case_cohort":
        # 17/12/2026 (loại 8/23 — ca–thuần tập): thuần tập nguồn → mẫu ca–thuần tập → hai PHẦN MẪU (tiểu thuần tập ngẫu
        # nhiên, ca ngoài tiểu thuần tập) — khuôn thuần tập «nhóm phơi nhiễm / không phơi nhiễm» không cho thấy số người
        # từng phần mẫu mà Sharp 2014 (PMID 24972092) và STROBE 13a đòi. Hộp lấy ĐÚNG khuôn G6 tạo
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["ca_thuan_tap"]`); đề tài đã có sổ riêng thì lấy sổ.
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("cohort", nc.hoi_cuu, bien_the="ca_thuan_tap")
        buoc, tach = [], []
        # tên giữ cụm «chọn đối tượng» — hình bắt buộc của mã chuỗi thuần tập (`BAT_BUOC["cohort"]`, K9)
        ten = "Sơ đồ chọn đối tượng nghiên cứu ca–thuần tập: thuần tập nguồn, tiểu thuần tập và ca (theo STROBE)"
    elif nc.bien_the == "factorial_rct":
        # 17/12/2026 (loại 13/23 — thử nghiệm giai thừa 2 × 2): khuôn CONSORT với BỐN nhánh, một nhánh cho mỗi nhóm
        # điều trị (CONSORT giai thừa 2023, PMID 38051324, mục 13a theo từng nhóm) — khuôn RCT hai nhánh không cho
        # thấy số được phân bổ, nhận can thiệp và phân tích của từng tổ hợp yếu tố. Hộp lấy ĐÚNG khuôn G6 tạo
        # (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["giai_thua"]`).
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong("rct", nc.hoi_cuu, bien_the="giai_thua")
        buoc, tach = [], []
        ten = ("Sơ đồ tuyển chọn, phân bổ, theo dõi và phân tích người tham gia theo bốn nhóm điều trị của thiết kế "
               "giai thừa 2 × 2 (theo CONSORT)")
    elif rieng := KHP.so_do_rieng(nc):
        # 27/12/2026: ngẫu nhiên Mendel chọn BIẾN THỂ di truyền, Delphi mời CHUYÊN GIA, can thiệp không ngẫu nhiên có
        # hai nhóm và người mất dấu ở từng nhóm; khuôn chung kể «người được mời, từ chối, tham gia» trên một trục. Chuỗi
        # thời gian ngắt quãng (05/12/2026) đếm ĐIỂM THỜI GIAN, tách trước và sau mốc can thiệp. Hộp lấy ĐÚNG khuôn G6
        # tạo; đề tài đã có sổ riêng thì lấy sổ
        import ve_bieu_do as VB  # noqa: PLC0415

        mau_bt = [] if nc.luong else VB.mau_so_do_luong(rieng[0], nc.hoi_cuu, bien_the=rieng[1])
        buoc, tach, ten = [], [], rieng[2]
    elif tk == "rct" and nc.theo_cum:  # CONSORT mở rộng cho cụm 2012 (PMID 22951546) mục 13a: đếm cả cụm lẫn người
        nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm can thiệp", "Nhóm chứng"))]
        buoc = [("Cụm được đánh giá đủ điều kiện " + n, f"Cụm bị loại {n}\n– Không đủ tiêu chuẩn {n}\n– Từ chối {n}"),
                ("Cụm được phân bổ ngẫu nhiên " + n, None)]
        tach = [[f"Cụm thuộc {_thuong_dau(g)} {n}\n– Người đủ tiêu chuẩn được tuyển {n}\n"
                 f"– Nhận can thiệp như phân bổ {n}",
                 f"Theo dõi\n– Cụm rút khỏi nghiên cứu {n}\n– Người mất dấu {n}",
                 f"Phân tích\n– Cụm {n}\n– Người {n}\n– Loại khỏi phân tích {n}"] for g in nhom[:2]]
        ten = ("Sơ đồ phân bổ cụm và tuyển chọn, theo dõi, phân tích người tham gia (theo CONSORT mở rộng cho thử "
               "nghiệm cụm)")
    elif tk == "rct":
        nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm can thiệp", "Nhóm chứng"))]
        buoc = [("Đánh giá tính đủ điều kiện " + n,
                 f"Bị loại {n}\n– Không đủ tiêu chuẩn {n}\n– Từ chối tham gia {n}\n– Lý do khác {n}"),
                ("Ngẫu nhiên hoá " + n, None)]
        tach = [[f"Phân bổ vào {_thuong_dau(g)} {n}\n– Nhận can thiệp như phân bổ {n}\n– Không nhận {n}",
                 f"Theo dõi\n– Mất dấu {n}\n– Ngừng can thiệp {n}",
                 f"Phân tích {n}\n– Loại khỏi phân tích {n}"] for g in nhom[:2]]
        ten = "Sơ đồ tuyển chọn, phân bổ, theo dõi và phân tích người tham gia (theo CONSORT)"
    elif tk == "diagnostic":
        buoc = [("Người bệnh đủ điều kiện " + n, f"Bị loại {n}"), ("Làm xét nghiệm chỉ điểm " + n, None)]
        tach = [[f"Kết quả dương tính {n}", f"Có tiêu chuẩn tham chiếu {n}", f"Có bệnh {n} · Không bệnh {n}"],
                [f"Kết quả âm tính {n}", f"Có tiêu chuẩn tham chiếu {n}", f"Có bệnh {n} · Không bệnh {n}"],
                [f"Không xác định {n}", f"Có tiêu chuẩn tham chiếu {n}", f"Có bệnh {n} · Không bệnh {n}"]]
        ten = "Sơ đồ người tham gia theo kết quả xét nghiệm chỉ điểm và tiêu chuẩn tham chiếu (theo STARD 2015)"
    elif tk == "sr_ma" and nc.bien_the in BIEN_THE_BAN_DO:
        buoc = [(f"Bản ghi từ cơ sở dữ liệu {n}\nNguồn từ tài liệu xám và danh mục tham khảo {n}",
                 f"Loại trước sàng lọc\n– Trùng lặp {n}"),
                (f"Nguồn được sàng lọc theo tiêu đề, tóm tắt {n}", f"Bị loại khi sàng lọc {n}"),
                (f"Nguồn cần tìm toàn văn {n}", f"Không lấy được toàn văn {n}"),
                (f"Nguồn được đánh giá đủ điều kiện {n}", f"Bị loại theo từng lý do {n}"),
                (f"Nguồn bằng chứng đưa vào tổng quan phạm vi {n}", None)]
        tach = []
        ten = "Sơ đồ tìm kiếm và lựa chọn nguồn bằng chứng (theo PRISMA-ScR)"
    elif tk == "sr_ma":
        buoc = [(f"Bản ghi từ cơ sở dữ liệu {n}\nBản ghi từ sổ đăng ký {n}",
                 f"Loại trước sàng lọc\n– Trùng lặp {n}\n– Lý do khác {n}"),
                (f"Bản ghi được sàng lọc {n}", f"Bị loại theo tiêu đề, tóm tắt {n}"),
                (f"Báo cáo cần tìm toàn văn {n}", f"Không lấy được toàn văn {n}"),
                (f"Báo cáo được đánh giá đủ điều kiện {n}", f"Bị loại theo từng lý do {n}"),
                (f"Nghiên cứu đưa vào tổng quan {n}\nNghiên cứu đưa vào phân tích gộp {n}", None)]
        tach = []
        ten = "Sơ đồ tìm kiếm và lựa chọn nghiên cứu (theo PRISMA 2020)"
    elif tk == "qualitative":
        buoc = [(f"Người được tiếp cận theo chọn mẫu có chủ đích {n}", f"Từ chối hoặc không liên lạc được {n}"),
                (f"Tham gia phỏng vấn {n}", f"Rút khỏi nghiên cứu {n}"),
                (f"Đưa vào phân tích đến khi bão hoà dữ liệu {n}", None)]
        tach = []
        ten = "Sơ đồ tiếp cận và tham gia của người tham gia nghiên cứu (theo COREQ)"
    elif tk == "prediction":
        buoc = [(f"Người bệnh trong nguồn dữ liệu {n}", f"Bị loại theo tiêu chuẩn {n}"),
                (f"Đưa vào phát triển mô hình {n}\nSố người có biến cố {n}", f"Thiếu dữ liệu yếu tố dự báo {n}"),
                (f"Kiểm định nội bộ bằng lấy mẫu lặp {n}", None)]
        tach = []
        ten = "Sơ đồ chọn người bệnh cho phát triển và kiểm định mô hình (theo TRIPOD+AI)"
    elif nc.hoi_cuu:  # khai thác hồ sơ CÓ SẴN: không mời, không ai từ chối (phản biện 20/11/2026: hình BTM in sai)
        buoc = [(f"Hồ sơ trong khung chọn mẫu {n}", None),
                (f"Hồ sơ được chọn vào mẫu và mở để sàng lọc {n}",
                 f"Không đủ tiêu chuẩn chọn hoặc thuộc tiêu chuẩn loại trừ {n}"),
                (f"Hồ sơ đủ tiêu chuẩn {n}", f"Thiếu dữ liệu kết cục chính {n}")]
        if tk in ("cohort", "case_control"):
            nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), (
                ("Nhóm phơi nhiễm", "Nhóm không phơi nhiễm") if tk == "cohort" else ("Nhóm bệnh", "Nhóm chứng")))]
            tach = [[f"{g} {n}", (f"Mất theo dõi {n}" if tk == "cohort" else f"Thiếu dữ liệu phơi nhiễm {n}"),
                     f"Đưa vào phân tích {n}"] for g in nhom[:2]]
        else:
            buoc.append((f"Đưa vào phân tích {n}", None))
            tach = []
        ten = "Sơ đồ chọn hồ sơ nghiên cứu (theo STROBE/RECORD)"
    else:  # cross_sectional · cohort · case_control
        buoc = [(f"Đối tượng trong khung chọn mẫu {n}", f"Không đủ tiêu chuẩn chọn hoặc thuộc tiêu chuẩn loại trừ {n}"),
                (f"Đối tượng đủ điều kiện được mời tham gia {n}", f"Từ chối tham gia {n}"),
                (f"Tham gia nghiên cứu {n}", f"Thiếu dữ liệu kết cục chính {n}")]
        if tk in ("cohort", "case_control"):
            nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), (
                ("Nhóm phơi nhiễm", "Nhóm không phơi nhiễm") if tk == "cohort" else ("Nhóm bệnh", "Nhóm chứng")))]
            tach = [[f"{g} {n}", (f"Mất theo dõi {n}" if tk == "cohort" else f"Thiếu dữ liệu phơi nhiễm {n}"),
                     f"Đưa vào phân tích {n}"] for g in nhom[:2]]
        else:
            buoc.append((f"Đưa vào phân tích {n}", None))
            tach = []
        ten = "Sơ đồ chọn đối tượng nghiên cứu (theo STROBE)"
    luong = nc.luong or mau_bt
    if not luong and nc.gan_da_tri:
        thieu_kc = re.compile(r"Thiếu dữ liệu kết cục chính(?= \(n = )")
        buoc = [(a, thieu_kc.sub("Thiếu kết cục chính, được gán đa trị và vẫn được phân tích", b) if b else b)
                for a, b in buoc]
        them_gan = ("Người thiếu kết cục chính được gán đa trị và vẫn thuộc phân tích chính; chỉ phân tích ca đầy đủ "
                    "(phân tích độ nhạy) mới bỏ những người này.")
    else:
        them_gan = ""
    if luong:
        # 22/11/2026: đề tài đã có sổ sơ đồ luồng riêng (khuôn `ve_bieu_do.py mau-so-do-luong`) ⇒ các hộp lấy ĐÚNG từ
        # tệp đó — cùng các hộp G6 sẽ điền số thật và kiểm số học — thay khung chung của thiết kế.
        buoc, tach, loai = _buoc_tu_luong(luong)
    else:
        # 21/11/2026 (STROBE 13b, RECORD 13.1): ghi chú nêu đúng các ô loại của chính sơ đồ — khi hình được vẽ ra ảnh,
        # chữ trong ô không còn trong văn bản nên người đọc (và K17) không biết sơ đồ ghi những lý do loại nào.
        loai = []
        for o in [b[1] for b in buoc if b[1]] + [c for nh in tach for c in nh[1:-1]]:
            for d in str(o).split("\n"):
                d = re.sub(r"\s*\(n = …\)", "", d).strip(" –-")
                if d and d not in loai and "gán đa trị" not in d and not re.match(
                        r"(Theo dõi|Phân tích|Có tiêu chuẩn|Có bệnh)\b", d):
                    loai.append(d)
    ghi = ["Số nguồn được sàng lọc, đánh giá đủ điều kiện và đưa vào ở từng bước, kèm lý do loại ở mỗi bước, được ghi "
           "đầy đủ khi kết thúc tìm kiếm." if nc.bien_the in BIEN_THE_BAN_DO else
           # 15/12/2026 (CONSORT Pilot 2016 mục 13a — Eldridge 2016, PMID 27777223): thí điểm báo theo nhóm số được
           # tiếp cận/đánh giá tiêu chuẩn, ngẫu nhiên hoá, nhận can thiệp và số được đánh giá cho TỪNG mục tiêu khả thi
           # (mẫu số riêng của từng chỉ số). Câu chung cũ không nêu các số đó ⇒ K17 báo thiếu 13a ở đề cương thí điểm.
           "Theo từng nhóm phân bổ: số người được tiếp cận và đánh giá tiêu chuẩn, số được ngẫu nhiên hoá, số nhận can "
           "thiệp theo phân bổ và số người được đánh giá cho từng mục tiêu khả thi (mẫu số của từng chỉ số), kèm lý do "
           "loại ở mỗi bước, được ghi đầy đủ khi kết thúc thu thập số liệu." if nc.bien_the == "pilot_feasibility" else
           "Số lượng ở từng bước và lý do loại được ghi đầy đủ khi kết thúc thu thập số liệu."]
    if loai:
        ghi.append(GHI_LY_DO_LOAI + " " + "; ".join(_thuong_dau(x) for x in loai) + ".")
    if them_gan:
        ghi.append(them_gan)
    if luong and any(len(_ly_do_luong(r)) >= 2 for r in luong
                     if (r.get("loai") or "").strip() in ("loai", "ghi_nhan")):
        # `bieu_do_bao_cao.kiem_so_hoc_luong` (G6) đòi tổng chi tiết lý do = số của ô loại ⇒ mỗi trường hợp chỉ tính
        # một lần; ghi rõ quy ước để số điền sau khớp phép kiểm số học.
        ghi.append(GHI_MOT_LAN)
    return Khung("hinh", ten, dac_ta={"kieu": "so_do", "buoc": buoc, "tach": tach}, ghi_chu=ghi)


GHI_LY_DO_LOAI = "Các lý do loại và ra khỏi nghiên cứu được ghi nhận:"
GHI_MOT_LAN = "Ô có nhiều lý do: mỗi trường hợp được tính một lần, theo lý do đầu tiên mà trường hợp đó gặp."


def _ly_do_luong(r: Dict[str, str]) -> List[str]:
    """«Không đủ tiêu chuẩn: ; Từ chối: 5» ⇒ ["Không đủ tiêu chuẩn", "Từ chối"] (bỏ số — khung không in số)."""
    return [t for t in (re.sub(r"\s*[:=]\s*\d*\s*$", "", x).strip() for x in str(r.get("ly_do") or "").split(";"))
            if t]


def _buoc_tu_luong(dong: List[Dict[str, str]]) -> Tuple[List[Tuple[str, Optional[str]]], List[List[str]], List[str]]:
    """Hàng của `SO_DO_LUONG_<mã>.csv` (buoc, n, loai = chinh|loai|ghi_nhan, nhanh, ly_do) ⇒ (các bước trục chung với
    ô loại bên cạnh, các nhánh, danh sách lý do loại cho ghi chú). Khung luôn in «n = …» (số thật do G6 vẽ sau)."""
    n = f"(n = {X})"

    def _chu(r: Dict[str, str]) -> str:
        return "\n".join([f"{str(r.get('buoc') or '').strip()} {n}"] + [f"– {t} {n}" for t in _ly_do_luong(r)])

    buoc: List[List[Optional[str]]] = []
    nhanh: Dict[str, List[str]] = {}
    loai: List[str] = []
    for r in dong:
        # 06/12/2026: hộp «ghi_nhan» (bỏ cuộc giữa chừng vẫn phân tích — đo lặp) có lý do như hộp loại, vẽ cạnh trục
        la_loai = (r.get("loai") or "").strip().lower() in ("loai", "ghi_nhan")
        if la_loai:
            # 27/12/2026: hộp chỉ ghi số («Nhận can thiệp theo phân bổ») không phải lý do ra khỏi nghiên cứu
            for t in _ly_do_luong(r) or ([] if r.get("loai") == "ghi_nhan" else [str(r.get("buoc") or "").strip()]):
                if t and t not in loai:
                    loai.append(t)
        ten_nhanh = (r.get("nhanh") or "").strip()
        if ten_nhanh:
            nhanh.setdefault(ten_nhanh, []).append(_chu(r))
        elif la_loai and buoc:
            buoc[-1][1] = (buoc[-1][1] + "\n" if buoc[-1][1] else "") + _chu(r)
        else:
            buoc.append([_chu(r), None])
    return [(b[0] or "", b[1]) for b in buoc], list(nhanh.values()), loai


# ─────────────────────────────── bảng đặc điểm ───────────────────────────────
_BO_KHOI_NEN = ("ket_cuc_chinh", "ket_cuc_phu", "phoi_nhiem", "cum", "trong_so", "su_kien", "thoi_gian")


def _bien_nen(nc: NguCanh) -> List[Tuple[str, str]]:
    """Biến của bảng đặc điểm: hiệp biến + biến phân tầng của ma trận; chỉ khi có dưới 4 biến mới thêm các «yếu tố»
    (yếu tố đã có bảng liên quan riêng — không lặp hai bảng dài)."""
    def _chon(vai: Sequence[str]) -> List[Tuple[str, str]]:
        ra, da = [], set()
        for r in nc.ma_tran:
            v, b = (r.get("vai_tro") or "").strip(), (r.get("bien") or "").strip()
            k = (r.get("kieu") or (nc.bien.get(b).kieu if b in nc.bien else "")).strip()
            if b and b not in da and v in vai and k not in ("van_ban", "ngay"):
                da.add(b)
                ra.append((b, r.get("khai_niem") or ""))
        return ra
    if nc.bien_the == "method_agreement":
        # 06/12/2026 (M5): đồng thuận hai phương pháp đo không có hiệp biến/yếu tố — biến mô tả của ma trận (tuổi, giới,
        # thứ tự đo) là đặc điểm mẫu (GRRAS 2011 mục 12); bản cũ rơi về hai hàng mặc định «Tuổi/Giới nữ»
        return _chon(("mo_ta", "hiep_bien", "phan_tang"))[:30]
    if _tu_doi_chung(nc):
        # đặc điểm của NGƯỜI (không đổi theo cửa sổ — vai «biến dùng để ghép»); hiệp biến của mô hình đổi theo cửa sổ
        # nên nằm ở bảng so các cửa sổ
        return _chon(("bien_ghep", "mo_ta"))[:30]
    if nc.thiet_ke == "case_control":  # biến dùng để ghép cũng là đặc điểm của hai nhóm (STROBE mục 14a)
        ra = _chon(("bien_ghep", "hiep_bien", "phan_tang"))
        return (ra if len(ra) >= 4 else _chon(("bien_ghep", "hiep_bien", "phan_tang", "yeu_to")))[:30]
    ra = _chon(("hiep_bien", "phan_tang"))
    ra = ra if len(ra) >= 4 else _chon(("hiep_bien", "phan_tang", "yeu_to"))
    if nc.thiet_ke == "cross_sectional":  # nhân khẩu học của đề tài mô tả nằm ở vai «mo_ta»
        co = {b for b, _ in ra}
        ra += [(b, kn) for b, kn in _chon(("mo_ta",)) if b not in co and _la_nhan_khau_hoc(nc, b, kn)]
    return (_them_gioi_tinh(nc, ra) if ra else ra)[:30]


_NHAN_KHAU_HOC_RE = re.compile(r"^(?:nhóm |phân nhóm )?(?:tuổi|giới)\b|nghề nghiệp|học vấn|"
                               r"trình độ (?:văn hoá|văn hóa|học)|"
                               r"nơi (?:ở|cư trú|sống)|hôn nhân|dân tộc|bảo hiểm y tế|thu nhập", re.I)


def _la_nhan_khau_hoc(nc: NguCanh, ten: str, khai_niem: str = "") -> bool:
    b = nc.bien.get(ten)
    return bool(_NHAN_KHAU_HOC_RE.search(khai_niem.strip()) or b and _NHAN_KHAU_HOC_RE.search(b.nhan.strip()))


def _them_gioi_tinh(nc: NguCanh, ra: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """Giới tính có trong bộ biến mà ma trận không giao vai nào (30/12/2026): thuần tập phân tích theo giới mà Bảng đặc
    điểm không có hàng giới. Bảng đặc điểm nêu giới tính bất kể biến ấy có vào mô hình hay không (SAGER 2016)."""
    def _gioi(ten: str, kn: str = "") -> bool:
        b = nc.bien.get(ten)
        return any(re.match(r"giới(?: tính)?\s*(?:$|[(:,;])", x.strip(), re.I) for x in (kn, b.nhan if b else "") if x)
    if any(_gioi(b, kn) for b, kn in ra):
        return ra
    co_vai = {str(r.get("bien") or "").strip() for r in nc.ma_tran}
    moi = next((t for t, b in nc.bien.items()
                if t not in co_vai and b.kieu in ("nhi_phan", "danh_dinh") and _gioi(t)), "")
    if not moi:
        return ra
    sau_tuoi = next((i + 1 for i, (b, kn) in enumerate(ra) if re.match(r"tuổi", (kn or "").strip(), re.I)), 0)
    return [*ra[:sau_tuoi], (moi, nc.bien[moi].nhan), *ra[sau_tuoi:]]


def _bien_nen_truoc_sau(nc: NguCanh) -> List[Tuple[str, str]]:
    """Biến Bảng 1 của trước–sau (05/12/2026): lần đo TRƯỚC của kết cục (vai «do_truoc», MT-13) rồi biến mô tả, hiệp
    biến, phân tầng — cùng tập G6 mô tả (`run_g6_auto.ap_cap_truoc_sau` → `bien_bang1`). Khuôn thuần tập chỉ lấy hiệp
    biến/yếu tố ⇒ ma trận trước–sau (không có hai vai đó) rơi về hai hàng mặc định Tuổi/Giới."""
    ra, da = [], set(_bien_cong_lan_sau(nc))
    for vai in (("do_truoc",), ("mo_ta", "hiep_bien", "phan_tang")):
        for r in nc.ma_tran:
            v, b = (r.get("vai_tro") or "").strip(), (r.get("bien") or "").strip()
            k = (r.get("kieu") or (nc.bien.get(b).kieu if b in nc.bien else "")).strip()
            if b and b not in da and v in vai and k not in ("van_ban", "ngay"):
                da.add(b)
                ra.append((b, r.get("khai_niem") or ""))
    return ra[:30]


def _bien_cong_lan_sau(nc: NguCanh) -> List[str]:
    """Biến mà logic nhánh của KẾT CỤC (chính/phụ) dựa vào — «có đo lần sau không» (08/12/2026, lượt trọn vòng mn5,
    đọc tay Bảng 1). Biến đó ghi ở lần theo dõi, là TÌNH TRẠNG THEO DÕI chứ không phải đặc điểm lúc vào: in nó thành
    hàng của bảng «đặc điểm lúc vào» là sai thời điểm, và ở trước–sau ghép cặp (cột đủ hai lần đo / thiếu lần đo sau)
    hàng đó còn tự suy ra 100 % / 0 %. Số người mất dấu nằm ở sơ đồ luồng. Đọc theo logic nhánh của từ điển G5, không
    đoán theo tên biến."""
    ra: List[str] = []
    for r in nc.ma_tran:
        if (r.get("vai_tro") or "").strip() not in ("ket_cuc_chinh", "ket_cuc_phu"):
            continue
        b = nc.bien.get((r.get("bien") or "").strip())
        for ten in re.findall(r"\[([A-Za-z_][A-Za-z0-9_]*)\]", b.nhanh if b else ""):
            if ten not in ra:
                ra.append(ten)
    return ra


def _bang_dac_diem(nc: NguCanh) -> Khung:
    rieng = KHP.bang_dac_diem(nc)
    if rieng is not None:
        return rieng
    tk = nc.thiet_ke
    if tk == "sr_ma" and nc.bien_the in BIEN_THE_BAN_DO:
        # cột = các biến của biểu mẫu lập bản đồ (ma trận mục tiêu–biến); mỗi nguồn một hàng, kèm trích dẫn (ScR 18)
        nhan = [_nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or "", don_vi=False)
                for r in nc.ma_tran if (r.get("bien") or "").strip()]
        cot = ["Nguồn (tác giả, năm) [trích dẫn]"] + list(dict.fromkeys(x for x in nhan if x))
        return Khung("bang", "Đặc điểm của từng nguồn bằng chứng được đưa vào tổng quan", cot,
                     [[f"Nguồn {i} [{X}]"] + [X] * (len(cot) - 1) for i in (1, 2, 3)],
                     ["Đặc điểm đã lập bản đồ của mỗi nguồn trình bày một hàng, kèm trích dẫn đến danh mục tài liệu "
                      "tham khảo; các cột theo biểu mẫu lập bản đồ dữ liệu."])
    if tk == "sr_ma":
        cot = ["Nghiên cứu (tác giả, năm)", "Quốc gia", "Thiết kế", "Cỡ mẫu", "Quần thể", "Can thiệp / so sánh",
               "Kết cục", "Thời gian theo dõi", "Nguy cơ sai lệch"]
        return Khung("bang", "Đặc điểm các nghiên cứu được đưa vào tổng quan", cot,
                     [[f"Nghiên cứu {i}"] + [X] * (len(cot) - 1) for i in (1, 2, 3)],
                     ["Mỗi nghiên cứu một hàng; nguy cơ sai lệch theo công cụ đã nêu ở mục phương pháp."])
    nhom_ten = _bien_nhom(nc)
    if tk == "rct" and nc.bien_the == "n_of_1":
        # 11/12/2026 (YC-06, CENT 2015 mục 15): mỗi người nhận cả hai điều kiện — không có cột «nhóm phân bổ» và không
        # đánh giá tương đồng ban đầu giữa các nhóm
        nhom = [f"Người tham gia (n = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm nền lúc vào của người tham gia loạt thử nghiệm N-of-1"
        them = ["Bảng mô tả không kèm giá trị p; mỗi người nhận cả hai điều kiện nên không có nhóm phân bổ để so sánh "
                "tương đồng ban đầu.",
                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn bộ người tham gia."]
    elif tk == "rct":
        # 01/12/2026 (CONSORT 2010 E&E mục 15; TN-HL-09): số người thiếu dữ liệu nền của từng biến
        nhom = _cot_nhom(nc, nhom_ten, ("Nhóm can thiệp", "Nhóm chứng")) + [f"Chung (n = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm nền của người tham gia theo nhóm phân bổ"
        them = ["Không kiểm định ý nghĩa khác biệt đặc điểm nền giữa các nhóm đã ngẫu nhiên hoá.",
                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn mẫu."]
    elif nc.bien_the == "before_after" and nc.ghep_cap:
        # 05/12/2026 (TREND 2004 mục 15: đặc điểm lúc vào và so sánh người mất dấu với người còn theo dõi): một nhóm tự
        # đối chứng — không có cột «nhóm phơi nhiễm» của mã chuỗi thuần tập.
        nhom = [f"Toàn bộ người tham gia (n = {X})", f"Đủ hai lần đo (n = {X})", f"Thiếu lần đo sau (n = {X})",
                "Số thiếu, n (%)"]
        ten = "Đặc điểm lúc vào của đối tượng nghiên cứu: toàn bộ, đủ hai lần đo và thiếu lần đo sau"
        them = ["Bảng mô tả không kèm giá trị p; cột người thiếu lần đo sau đặt cạnh cột người đủ hai lần đo để nhận "
                "diện nguy cơ sai lệch do mất dấu.",
                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn bộ người tham gia."]
    elif nc.bien_the == "single_arm":
        # 08/12/2026 (TREND 2004 mục 14–15; lượt trọn vòng mn5): một nhánh — không có nhóm so sánh đồng thời nên không
        # có cột «nhóm phơi nhiễm» và không đánh giá tương đồng ban đầu giữa các nhóm; cột theo giai đoạn tuyển của
        # thiết kế hai giai đoạn (vai «giai_doan» — cùng biến G6 đếm số đáp ứng giai đoạn 1).
        hai = not nc.mot_nhanh or nc.mot_nhanh.get("hai_giai_doan", True)
        nhom = ([f"Giai đoạn 1 (n = {X})", f"Giai đoạn 2 (n = {X})"] if hai else []) + [
            f"Toàn bộ người tham gia (n = {X})", "Số thiếu, n (%)"]
        ten = ("Đặc điểm lúc vào của người tham gia theo giai đoạn tuyển" if hai else
               "Đặc điểm lúc vào của người tham gia")
        them = ["Bảng mô tả không kèm giá trị p; không có nhóm so sánh đồng thời nên không đánh giá tương đồng ban "
                "đầu giữa các nhóm — đặc điểm lúc vào của toàn bộ người tham gia được đặt cạnh quần thể làm căn cứ "
                "ngưỡng p0 để xét khả năng khái quát."]
        if hai:
            them.append("Cột giai đoạn 2 để trống khi thử nghiệm dừng sau giai đoạn 1.")
        them.append("Cột cuối là số người thiếu dữ liệu của từng biến trên toàn bộ người tham gia.")
    elif nc.bien_the == "before_after":
        nhom = [f"Thời kỳ trước (n = {X})", f"Thời kỳ sau (n = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm của đối tượng nghiên cứu ở thời kỳ trước và thời kỳ sau"
        them = ["Bảng mô tả không kèm giá trị p; hai thời kỳ là hai mẫu người khác nhau nên khác biệt đặc điểm giữa "
                "hai mẫu được bàn ở phần hạn chế.",
                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn mẫu."]
    elif tu := _tu_doi_chung(nc):
        nhom = [f"{_hoa_dau(tu['nguoi'])} (n = {X})", "Số thiếu, n (%)"]
        ten = f"Đặc điểm của {tu['nguoi']} tham gia nghiên cứu"
        them = [f"Mỗi {tu['nguoi']} là đối chứng của chính mình nên không có nhóm chứng; phơi nhiễm và đặc điểm đổi "
                f"theo thời gian được so giữa {tu['ca']} và {tu['chung']} ở bảng của mục tiêu.",
                f"Cột cuối là số {tu['nguoi']} thiếu dữ liệu của từng biến."]
    elif tk in ("cohort", "case_control"):
        # 21/11/2026 (STROBE 14b): cột số thiếu của từng biến — trước đó chỉ bảng mô tả một nhóm có cột này
        nhom = _cot_nhom(nc, nhom_ten, ("Nhóm phơi nhiễm", "Nhóm không phơi nhiễm") if tk == "cohort"
                         else ("Nhóm bệnh", "Nhóm chứng")) + ["Số thiếu, n (%)"]
        ten = (f"Đặc điểm của đối tượng nghiên cứu {_theo_nhom(nc)}" if tk == "cohort"
               else "Đặc điểm của nhóm bệnh và nhóm chứng")
        them = ["Bảng mô tả không kèm giá trị p; khác biệt giữa các nhóm được xử lý bằng hiệu chỉnh trong mô hình.",
                "Cột cuối là số người thiếu dữ liệu của từng biến trên toàn mẫu."]
    elif tk == "prediction":
        nhom = [f"Toàn mẫu (N = {X})", f"Có biến cố (n = {X})", f"Không có biến cố (n = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm người bệnh và các yếu tố dự báo trong mẫu phát triển mô hình"
        them = ["Số thiếu của từng yếu tố dự báo được báo cáo trước khi gán giá trị thiếu."]
    elif tk == "qualitative":
        nhom = [f"Số người tham gia (n = {X})"]
        ten = "Đặc điểm của người tham gia nghiên cứu"
        them = ["Không trình bày thông tin có thể nhận diện người tham gia."]
    elif tk == "diagnostic":
        # 01/12/2026 (STARD 2015 mục 20, 16; TN-HL-09): số người thiếu dữ liệu của từng biến
        nhom = [f"Toàn mẫu (N = {X})", f"Tiêu chuẩn tham chiếu dương tính (n = {X})",
                f"Tiêu chuẩn tham chiếu âm tính (n = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm của người tham gia theo kết quả tiêu chuẩn tham chiếu"
        them = ["Cột cuối là số người thiếu dữ liệu của từng biến trên toàn mẫu."]
    else:
        # 28/12/2026 (phản biện thống kê, V12): không in cỡ mẫu DỰ KIẾN ở đầu cột, vì hết khung mẫu thì N thật ít hơn
        nhom = [f"Toàn mẫu (N = {X})", "Số thiếu, n (%)"]
        ten = "Đặc điểm chung của đối tượng nghiên cứu"
        them = ["Cột cuối là số người thiếu dữ liệu của từng biến."]
    so_cot = len(nhom)
    dong: List[List[str]] = []
    for ten_b, kn in (_bien_nen_truoc_sau(nc) if nc.bien_the in ("before_after", "single_arm") else _bien_nen(nc)):
        hang = _dong_mo_ta(nc, ten_b, kn, so_cot)
        for j, d in enumerate(hang):
            if nhom[-1].startswith("Số thiếu"):
                d[-1] = f"{X} ({X})" if j == 0 else ""
            dong.append(d)
    if not dong:
        dong = [["Tuổi (năm), TB ± ĐLC hoặc trung vị [KTPV]"] + [f"{X} ± {X}"] * so_cot,
                ["Giới nữ, n (%)"] + [f"{X} ({X})"] * so_cot]
        if nhom[-1].startswith("Số thiếu"):  # 06/12/2026: cột số thiếu là «n (%)», không phải «TB ± ĐLC» của biến
            for d in dong:
                d[-1] = f"{X} ({X})"
    tg = (_bien_thoi_gian_theo_doi(nc) if tk in ("cohort", "prediction")
          and nc.bien_the not in ("before_after", "single_arm") else None)
    if nc.bien_the == "single_arm":
        # 08/12/2026 (STROBE 14c; lượt trọn vòng mn5): thời gian từ khi vào đến lần đo sau — kết cục chính ITT không
        # có logic nhánh (mất dấu = không đáp ứng) nên đọc nhánh của kết cục phụ đo ở lần sau
        mn_ngay = _ngay_hai_lan_do(nc, ca_ket_cuc_phu=True)
        if mn_ngay:
            dong.append(["Thời gian từ khi vào đến lần đo sau (thời gian theo dõi, ngày), trung vị [KTPV]"]
                        + [f"{X} [{X}]"] * (so_cot - 1) + [f"{X} ({X})"])
            them = them + [f"Thời gian theo dõi = «{_thuong_dau(mn_ngay[1].nhan)}» − "
                           f"«{_thuong_dau(mn_ngay[0].nhan)}», chỉ tính trên người có lần đo sau; đối chiếu với mốc "
                           "đánh giá kết cục của đề cương."]
    hai_ngay = _ngay_hai_lan_do(nc) if nc.bien_the == "before_after" and nc.ghep_cap else None
    if hai_ngay:  # STROBE 14c / TREND 2004 mục 14: thời gian theo dõi = khoảng giữa hai lần đo, chỉ người đủ hai lần đo
        dong.append(["Khoảng thời gian giữa hai lần đo (thời gian theo dõi, ngày), trung vị [KTPV]", "—", f"{X} [{X}]",
                     "—", "—"])
        them = them + [f"Thời gian theo dõi = «{_thuong_dau(hai_ngay[1].nhan)}» − «{_thuong_dau(hai_ngay[0].nhan)}», "
                       "chỉ tính trên người đủ hai lần đo; đối chiếu với mốc đo lần sau của đề cương."]
    if tg:  # STROBE 14c: tóm tắt thời gian theo dõi (biến thời gian theo dõi có trong bộ biến của đề tài)
        nhan, dv = _tach_don_vi(tg.nhan)
        hang = [f"{_hoa_dau(nhan)}{f' ({dv})' if dv else ''}, trung vị [KTPV]"] + [f"{X} [{X}]"] * so_cot
        if nhom[-1].startswith("Số thiếu"):
            hang[-1] = f"{X} ({X})"
        dong.append(hang)
    elif nc.bien_the == "quasi_experimental":  # STROBE 14c; cùng nội dung `ban_thao_g7.thoi_gian_theo_doi` của biến thể
        them = them + ["Thời gian theo dõi cố định theo đề cương và như nhau ở hai nhóm, từ lúc vào nghiên cứu tới mốc "
                       "đánh giá kết cục."]
    cot = ["Đặc điểm"] + nhom
    return Khung("bang", ten, cot, dong, _ghi_chu(cot, dong, ["Biến định lượng trình bày TB ± ĐLC khi phân phối gần "
                                                               "chuẩn, ngược lại trung vị [KTPV]."] + them))


def _ngay_hai_lan_do(nc: NguCanh, ca_ket_cuc_phu: bool = False) -> Optional[Tuple[Bien, Bien]]:
    """(ngày lần đo lúc vào, ngày lần đo sau) của trước–sau ghép cặp — 05/12/2026 (lượt trọn vòng ts3; STROBE 14c «tóm
    tắt thời gian theo dõi», TREND 2004 mục 14). Ngày lần đo sau = biến kiểu ngày có CÙNG logic nhánh (khác rỗng) với
    kết cục chính ở lần đo sau — chỉ hỏi khi lần đo sau diễn ra; ngày lúc vào = biến kiểu ngày không có nhánh. Không
    đoán theo tên biến: thiếu một trong hai ⇒ None (khung không lập hàng mà bộ biến không tính được).

    `ca_ket_cuc_phu` (08/12/2026, thử nghiệm một nhánh): kết cục chính theo ý định điều trị không có nhánh (mất dấu tính
    là không đáp ứng) ⇒ lấy nhánh của kết cục chính HOẶC kết cục phụ đầu tiên có nhánh."""
    vai = ("ket_cuc_chinh", "ket_cuc_phu") if ca_ket_cuc_phu else ("ket_cuc_chinh",)
    ung = [nc.bien.get((r.get("bien") or "").strip()) for r in nc.ma_tran if (r.get("vai_tro") or "").strip() in vai]
    kc = next((b for b in ung if b and b.nhanh), None) if ca_ket_cuc_phu else (ung[0] if ung else None)
    if not kc or not kc.nhanh:
        return None
    sau = next((b for b in nc.bien.values() if b.kieu == "ngay" and b.nhanh == kc.nhanh and b.ten != kc.ten), None)
    dau = next((b for b in nc.bien.values() if b.kieu == "ngay" and not b.nhanh), None)
    return (dau, sau) if dau and sau else None


def _bien_thoi_gian_theo_doi(nc: NguCanh) -> Optional[Bien]:
    """Biến thời gian theo dõi CÓ trong bộ biến của đề tài (vai trò «thời gian đến biến cố» ở ma trận, hoặc nhãn «thời
    gian theo dõi»). Không có ⇒ None (bảng không thêm hàng/cột theo thời gian)."""
    for r in nc.ma_tran:
        b = nc.bien.get(r.get("bien") or "")
        vai = (r.get("vai_tro") or "").strip()
        if b and (vai in ("thoi_gian_den_su_kien", "thoi_gian") or
                  vai == "ket_cuc_chinh" and b.kieu == "thoi_gian_den_su_kien"):
            return b
    for b in nc.bien.values():
        if re.search(r"thời gian theo dõi", b.nhan, re.I) and b.kieu in ("lien_tuc", "dem", "thoi_gian_den_su_kien"):
            return b
    return None


def _co_thoi_diem_bien_co(nc: NguCanh, tg: Bien) -> bool:
    """Bộ biến có cho biết biến cố xảy ra LÚC NÀO không (30/12/2026). Tỷ suất người–thời gian cần thời gian tới biến cố
    hoặc tới lúc ngừng theo dõi của từng người; kết cục «có hay không trong 3 năm» kèm độ dài theo dõi chung thì không
    tính được, in cột tỷ suất là hứa một con số không có dữ liệu."""
    for r in nc.ma_tran:
        b = nc.bien.get(str(r.get("bien") or "").strip())
        if (r.get("vai_tro") or "").strip() in ("thoi_gian_den_su_kien", "thoi_gian", "su_kien") or (
                b and b.kieu == "thoi_gian_den_su_kien"):
            return True
    if tg.kieu == "thoi_gian_den_su_kien" or re.search(r"(?:đến|tới) (?:khi |lúc )?(?:có |xảy ra |xuất hiện )?"
                                                       r"(?:biến cố|kết cục|sự kiện)", tg.nhan, re.I):
        return True
    return any(b.kieu == "ngay" and re.search(r"biến cố|kết cục|sự kiện|xảy ra|mắc|chẩn đoán|tử vong", b.nhan, re.I)
               for b in nc.bien.values())


def _theo_nhom(nc: NguCanh) -> str:
    """Cách chia cột ở nghiên cứu theo dõi có nhóm so sánh. 27/12/2026: can thiệp không ngẫu nhiên chia theo nhóm can
    thiệp và nhóm chứng, không theo «tình trạng phơi nhiễm» của thuần tập quan sát."""
    return "theo nhóm can thiệp và nhóm chứng" if nc.bien_the == "quasi_experimental" else "theo tình trạng phơi nhiễm"


def _bang_bien_co(nc: NguCanh) -> Optional[Khung]:
    """STROBE 14c/15 (thuần tập): số biến cố của KẾT CỤC CHÍNH theo nhóm phơi nhiễm — nguy cơ tích luỹ, và khi bộ biến
    có thời gian theo dõi thì tổng người-năm và tỷ suất mới mắc (21/11/2026)."""
    rieng, ho_da_quyet = KHP.bang_bien_co(nc)
    if ho_da_quyet:
        return rieng
    kc = _dong_ma_tran(nc, vai=("ket_cuc_chinh",))
    # 05/12/2026: trước–sau không có nhóm phơi nhiễm hay nguy cơ tích luỹ — kết cục ở hai lần đo nằm ở bảng của mục tiêu
    # (`_khung_truoc_sau`)
    # 08/12/2026: một nhánh cũng vậy — số đáp ứng theo giai đoạn ở bảng của mục tiêu (`_khung_mot_nhanh`)
    if nc.thiet_ke != "cohort" or not kc or nc.bien_the in ("before_after", "single_arm"):
        return None
    if _la_so_do(nc, kc[0]["bien"]):
        return _bang_ket_cuc_so_do(nc, kc[0])
    ten_kc = _thuong_dau(_nhan_bien(nc, kc[0].get("bien") or "", kc[0].get("khai_niem") or "", don_vi=False))
    nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm phơi nhiễm", "Nhóm không phơi nhiễm"))]
    tg = _bien_thoi_gian_theo_doi(nc)
    if tg and not _co_thoi_diem_bien_co(nc, tg):
        tg = None
    cot = ["Nhóm", "Số người", "Số biến cố", "Nguy cơ tích luỹ, % (KTC 95%)"]
    dv = f"người–{_don_vi_bien(tg)[0] or 'thời gian'}" if tg else ""  # đơn vị của chính biến, không cứng «người-năm»
    if tg:
        cot += [f"Tổng thời gian theo dõi ({dv})", f"Tỷ suất mới mắc /1.000 {dv} (KTC 95%)"]
    dong = [[g, X, X, f"{X} ({X} – {X})"] + ([X, f"{X} ({X} – {X})"] if tg else []) for g in nhom[:4]]
    dong.append(["Chung", X, X, f"{X} ({X} – {X})"] + ([X, f"{X} ({X} – {X})"] if tg else []))
    them = ["Nguy cơ tích luỹ = số người có biến cố / số người của nhóm trong toàn bộ thời gian theo dõi."]
    if tg:
        them.append("Tỷ suất mới mắc = số biến cố / tổng thời gian theo dõi × 1.000.")
    ten = f"Số biến cố và nguy cơ tích luỹ của {ten_kc}"
    if nc.bien_the == "quasi_experimental" and not tg:  # kết cục đo ở một mốc, thường là đạt mục tiêu điều trị
        cot = ["Nhóm", "Số người", "Số người có kết cục", "Tỷ lệ, % (KTC 95%)"]
        ten = f"Số người và tỷ lệ {ten_kc}"
        them = ["Số biến cố là số người có kết cục ở mốc đánh giá; tỷ lệ = số người có kết cục / số người của nhóm đo "
                "được kết cục ở mốc đó."]
    return Khung("bang", f"{ten} {_theo_nhom(nc)}", cot, dong, _ghi_chu(cot, dong, them))


def _bang_ket_cuc_so_do(nc: NguCanh, kc: Dict[str, str]) -> Khung:
    """STROBE 14c, 15 của thuần tập có kết cục là SỐ ĐO (27/12/2026): thời gian theo dõi và số tóm tắt của kết cục theo
    nhóm phơi nhiễm. Trước đó in «số biến cố và nguy cơ tích luỹ», hai thứ mà một số đo không có."""
    ten = _nhan_bien(nc, kc.get("bien") or "", kc.get("khai_niem") or "")
    nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm phơi nhiễm", "Nhóm không phơi nhiễm"))]
    tg = _bien_thoi_gian_theo_doi(nc)
    dv = _don_vi_bien(tg)[0] if tg else ""
    cot = ["Nhóm", "Số người", "Số người đo được kết cục"]
    cot += ["Thời gian theo dõi" + (f" ({dv})" if dv else "") + ", trung vị [KTPV]"] if tg else []
    cot += ["Kết cục ở lần đánh giá: TB ± ĐLC", "Trung vị [KTPV]"]
    dong = [[g, X, X, *([f"{X} [{X}]"] if tg else []), f"{X} ± {X}", f"{X} [{X}]"] for g in [*nhom[:4], "Chung"]]
    them = ["Người mất theo dõi trước lần đánh giá kết cục không có số đo; số người này ghi ở sơ đồ chọn đối tượng."]
    if not tg:
        them.insert(0, "Thời gian theo dõi là khoảng từ lúc vào nghiên cứu tới lần đánh giá kết cục đã định trước, như "
                       "nhau ở mọi người.")
    return Khung("bang", f"Thời gian theo dõi và {_thuong_dau(ten)} {_theo_nhom(nc)}", cot, dong,
                 _ghi_chu(cot, dong, them))


# ─────────────────────────────── theo mục tiêu ───────────────────────────────
def _phan_tich_cua(nc: NguCanh, k: int, bien_kq: Sequence[str]) -> List[Dict[str, Any]]:
    ra = []
    for p in nc.phan_tich:
        ma = str(p.get("id") or "")
        ts = p.get("tham_so") or {}
        if re.match(rf"^MT{k}(?:_|$)", ma) or (ts.get("outcome") and ts.get("outcome") in bien_kq):
            ra.append(p)
    return ra


def _la_so_do(nc: Optional[NguCanh], ten: Any) -> bool:
    b = nc.bien.get(str(ten or "").strip()) if nc else None
    return bool(b and b.kieu in ("lien_tuc", "dem"))


def _thuoc_do(p: Dict[str, Any], tk: str, nc: Optional[NguCanh] = None) -> Tuple[str, str, float]:
    ts = p.get("tham_so") or {}
    if theo_ho := KHP.thuoc_do(p):  # 27/12/2026: SHR, IRR, HR… của họ phân tích riêng; trước đó mọi họ lạ rơi về OR
        return theo_ho
    loai = str(ts.get("outcome_type") or ts.get("loai_dac_thu") or "").lower()
    # nguy cơ tích luỹ: cùng tên với phần phân tích và bản thảo
    if loai == "poisson_pr" and tk in THIET_KE_HIEU_SO_NGUY_CO:
        return ("nguy cơ tương đối", "RR", 1.0)
    if loai == "auto":  # bộ máy nhận theo kiểu kết cục: nhị phân ⇒ hồi quy logistic, số đo ⇒ hiệu số trung bình
        return THUOC_DO["continuous" if _la_so_do(nc, ts.get("outcome")) else "binary"]
    if loai in THUOC_DO:
        return THUOC_DO[loai]
    b = nc.bien.get(str(ts.get("outcome") or "").strip()) if nc else None
    if b and b.kieu in ("lien_tuc", "dem"):  # 27/12/2026: chưa có đặc tả, kết cục là số đo từng rơi về OR hoặc PR
        return THUOC_DO["continuous"] if b.kieu == "lien_tuc" else KHP.THUOC_DO_HO["nhi_thuc_am"]
    if tk == "case_control":
        return THUOC_DO["binary"]
    if tk == "cross_sectional":
        return THUOC_DO["poisson_pr"]
    if tk == "rct":
        return ("nguy cơ tương đối", "RR", 1.0)
    return ("tỷ số chênh", "OR", 1.0)


def _la_phan_tich_lien_quan(muc_tieu: str, dong_mt: List[Dict[str, str]]) -> bool:
    vai = {(r.get("vai_tro") or "").strip() for r in dong_mt}
    return bool(re.search(r"phân\s+tích|yếu\s+tố|liên\s+quan|so\s+sánh|ảnh\s+hưởng|hiệu\s+quả", muc_tieu, re.I)) \
        or bool(vai & {"yeu_to", "phoi_nhiem"}) and bool(vai & {"ket_cuc_chinh", "ket_cuc_phu"})


def _khung_mo_ta_kq(nc: NguCanh, k: int, ten_mt: str, kq: List[Dict[str, str]]) -> List[Khung]:
    """Mục tiêu mô tả (ước lượng tỷ lệ/điểm): bảng ước lượng + KTC 95% và biểu đồ cột kèm KTC 95%."""
    cot = ["Chỉ số", "n/N", "Tỷ lệ % hoặc TB ± ĐLC", "Trung vị [KTPV]", "KTC 95%"]
    dong = []
    for r in kq:
        b = nc.bien.get(r["bien"].strip())
        nhan = _nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or "")
        if b and b.kieu in ("danh_dinh", "thu_tu") and b.muc:
            dong.append([f"{nhan}, phân bố các mức", "", "", "", ""])
            dong += [[f"– {m[1]}", f"{X}/{X}", X, "—", f"{X} – {X}"] for m in b.muc]
        elif b and b.kieu in ("lien_tuc", "dem"):
            dong.append([nhan, f"{X}", f"{X} ± {X}", f"{X} [{X} – {X}]", f"{X} – {X}"])
        else:
            muc = _muc_duong(b)[1].strip() if b and b.muc else ""
            # 27/12/2026: «Giới» không nói tỷ lệ của mức nào; tên đã nêu mức («Tỷ lệ tuân thủ») thì để nguyên
            if muc and muc.lower() not in ("có", "đúng", "yes") and muc.lower() not in nhan.lower():
                nhan = f"{nhan}: {_thuong_dau(muc)}"
            dong.append([nhan, f"{X}/{X}", X, "—", f"{X} – {X}"])
    if not any(d[2] == f"{X} ± {X}" for d in dong):
        # Bảng chỉ gồm tỷ lệ ⇒ bỏ hai cột TB ± ĐLC / trung vị toàn «—» (soát 20/11/2026, Bảng 5.2–5.3 BTM).
        cot = ["Chỉ số", "n/N", "Tỷ lệ (%)", "KTC 95%"]
        dong = [[d[0], d[1], d[2], d[4]] for d in dong]
    chinh_kq = _nhan_bien(nc, kq[0]["bien"].strip(), kq[0].get("khai_niem") or "") if kq and kq[0].get("bien") \
        else _hoa_dau(ten_mt)
    ten = f"{chinh_kq}" + (" và các chỉ số mô tả liên quan" if len(kq) > 1 else "") + f" (Mục tiêu {k})"
    them = ["Tỷ lệ kèm KTC 95% theo phương pháp đã nêu ở mục xử lý số liệu; mẫu số của từng chỉ số ghi ở cột n/N."]
    chu_dong = " ".join(d[0] for d in dong)
    dv_nguong = [f"{k_} tính bằng {v}" for k_, v in DON_VI_NGUONG.items()
                 if re.search(rf"{re.escape(k_)}\s*(?:[<>≤≥]|\d)", chu_dong)]
    if dv_nguong:
        them.append("Ngưỡng phân nhóm: " + "; ".join(dv_nguong) + ".")
    ghi = _ghi_chu(cot, dong, them)
    nhi = [r for r in kq if (nc.bien.get(r["bien"].strip()) or Bien("", "", "nhi_phan")).kieu == "nhi_phan"]
    lt = [r for r in kq if (nc.bien.get(r["bien"].strip()) or Bien("", "", "nhi_phan")).kieu in ("lien_tuc", "dem")]
    co_ty_le = len(nhi) >= 2 or (bool(nhi) and len(lt) < 2)
    ds_bd = (nhi if co_ty_le else lt or kq)[:8]
    nhan_bd = [_nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or "") for r in ds_bd]
    # 22/11/2026: trung bình của các biến điểm CÙNG thang (vd 1–5) ⇒ trục tung ghi thang và chạy tới điểm tối đa; trước
    # đó trục luôn 0–1 với nhãn «Giá trị trung bình» không đơn vị (Biểu đồ 3.1 C1a).
    thang = {(nc.bien.get(r["bien"].strip()) or Bien("", "", "")).thang for r in ds_bd}
    thang_chung = next(iter(thang)) if len(thang) == 1 and None not in thang and not co_ty_le else None
    truc_y = "Tỷ lệ (%)" if co_ty_le else "Giá trị trung bình"
    if thang_chung:
        truc_y += f" (thang {_so_gon(thang_chung[0])}–{_so_gon(thang_chung[1])})"
    bd = Khung("bieu_do", ("Tỷ lệ các chỉ số chính" if co_ty_le else "Giá trị trung bình các chỉ số chính")
               + f" kèm khoảng tin cậy 95% (Mục tiêu {k})",
               dac_ta={"kieu": "cot_ktc", "nhan": nhan_bd, "truc_y": truc_y, "truc_x": "", "nguon": "bảng tương ứng",
                       # 28/12/2026: bước vẽ kết quả G6 dựng đúng biểu đồ này bằng số thật, tìm số theo tên biến
                       **({"bien": [r["bien"].strip() for r in ds_bd]} if co_ty_le else {}),
                       **({"y_max": thang_chung[1]} if thang_chung else {})},
               ghi_chu=["Cột là ước lượng điểm; thanh sai số là KTC 95%."])
    return [Khung("bang", ten, cot, dong, ghi), bd]


def _phan_tich_dau(nc: NguCanh, pts: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Phân tích trả lời mục tiêu: mục đầu có cột kết cục hoặc có cặp thời gian – biến cố; đề cương dựng trước khi có
    đặc tả thì suy từ thiết kế."""
    co = [p for p in pts if not p.get("chua_tu_dong")
          and ((p.get("tham_so") or {}).get("outcome") or KHP.ho(p) == "cox")]
    suy = {} if co or nc.phan_tich else KHP.phan_tich_chinh(nc)
    return co[0] if co else suy if KHP.ho(suy) == "cox" else {}


def _khung_lien_quan(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]],
                     pts: List[Dict[str, Any]]) -> List[Khung]:
    """Mục tiêu phân tích (yếu tố liên quan / so sánh): bảng đơn biến + bảng đa biến (thước đo theo mô hình đã định) +
    forest plot của ước lượng hiệu chỉnh."""
    tk = nc.thiet_ke
    chinh = _phan_tich_dau(nc, pts)
    ts = chinh.get("tham_so") or {}
    song_con = KHP.ho(chinh) == "cox"
    kq = [r for r in dong_mt if (r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu")]
    ten_td, vt, ref = _thuoc_do(chinh if chinh or not kq else {"tham_so": {"outcome": kq[0]["bien"].strip()}}, tk, nc)
    o_tc = f"{int(ref)} (nhóm tham chiếu)"  # 27/12/2026: hiệu số của nhóm tham chiếu với chính nó là 0, không phải 1
    # thời gian đến biến cố: kết cục mà người đọc hiểu là BIẾN CỐ (cột `event`), không phải số tháng của cột `time`
    kq_ten = (ts.get("event") if song_con else ts.get("outcome")) or (kq[0]["bien"].strip() if kq else "")
    kq_nhan = _nhan_bien(nc, kq_ten, next((r.get("khai_niem") or "" for r in kq if r["bien"].strip() == kq_ten),
                                          "") or _khai_niem(nc, kq_ten)) if kq_ten else "kết cục"
    kq_bien = nc.bien.get(kq_ten) if kq_ten else None
    kq_nhi_phan = bool(kq_bien and kq_bien.kieu == "nhi_phan")
    vai_yt = ("phoi_nhiem", "yeu_to", "hiep_bien", "phan_tang")
    if _tu_doi_chung(nc):  # biến phân tầng của thiết kế này là thứ tự cửa sổ, chỉ để lọc phân tích độ nhạy
        vai_yt = vai_yt[:-1]
    yt = [r for r in dong_mt if (r.get("vai_tro") or "") in vai_yt]
    ten_cov = set(ts.get("covariates") or []) | ({ts.get("group")} if ts.get("group") else set())
    if not yt and ten_cov:
        yt = [{"bien": c, "khai_niem": ""} for c in ten_cov]
    dong_dv, dong_db, nhan_fp = [], [], []
    for r in yt:
        ten_b = r["bien"].strip()
        b = nc.bien.get(ten_b) or Bien(ten_b, ten_b, "lien_tuc")
        nhan = _nhan_bien(nc, ten_b, r.get("khai_niem") or "")
        o_kq = [] if song_con else [f"{X} ({X})", f"{X} ({X})"] if kq_nhi_phan else [f"{X} ± {X}"]
        trong_mo_hinh = ten_b in ten_cov or not ten_cov
        # Biến thứ bậc mà đặc tả SAP KHÔNG khai ở `hiep_bien_phan_loai` được đưa vào mô hình dạng số (mỗi mức tăng) —
        # vd tự đánh giá sức khỏe 1–5 của C1a; trước 20/11/2026 bảng/biểu đồ vẫn tách mức ⇒ lệch SAP.
        lien_tuc = b.kieu in ("lien_tuc", "dem") or (
            b.kieu == "thu_tu" and isinstance(ts.get("hiep_bien_phan_loai"), list) and ten_b in ten_cov
            and ten_b not in ts["hiep_bien_phan_loai"])
        if lien_tuc:
            nhan = _nhan_bien(nc, ten_b, r.get("khai_niem") or "", don_vi=False)
            buoc = _buoc_tang(nc.bien.get(ten_b), ts, ten_b)
            if b.kieu == "thu_tu" and buoc == "mỗi đơn vị tăng thêm":
                buoc = "mỗi mức tăng thêm"
            o_lt = [f"{X} ± {X}"] * len(o_kq) if kq_nhi_phan else ["—"] * len(o_kq)
            dong_dv.append([nhan, buoc, *o_lt, f"{X} ({X} – {X})", X])
            # Bảng đa biến/forest CHỈ gồm biến của mô hình (phơi nhiễm + hiệp biến đã khai) — trước 20/11/2026 mọi biến
            # liên tục của ma trận (kể cả biến trung gian, biến sau phơi nhiễm) lọt vào bảng đa biến.
            if trong_mo_hinh:
                dong_db.append([nhan, buoc, f"{X} ({X} – {X})", X])
                nhan_fp.append(nhan if buoc == "mỗi đơn vị tăng thêm" else f"{nhan} ({buoc.replace(' tăng thêm', '')})")
        elif b.muc:
            for i, m in enumerate(_muc_theo_tham_chieu(b)):
                nhom_tc = i == 0
                dong_dv.append([nhan if i == 0 else "", m[1], *o_kq,
                                o_tc if nhom_tc else f"{X} ({X} – {X})", "" if nhom_tc else X])
                if trong_mo_hinh:
                    dong_db.append([nhan if i == 0 else "", m[1],
                                    o_tc if nhom_tc else f"{X} ({X} – {X})", "" if nhom_tc else X])
                    if not nhom_tc:
                        nhan_fp.append(f"{nhan}: {_thuong_dau(m[1])}")
        else:
            dong_dv.append([nhan, "theo nhóm", *o_kq, f"{X} ({X} – {X})", X])
            if trong_mo_hinh:
                dong_db.append([nhan, "theo nhóm", f"{X} ({X} – {X})", X])
                nhan_fp.append(nhan)
    if not dong_dv:
        dong_dv = [["Yếu tố trong mô hình", "theo nhóm",
                    *([] if song_con else [f"{X} ({X})"] * (2 if kq_nhi_phan else 1)), f"{X} ({X} – {X})", X]]
    if not dong_db:
        dong_db = [["Yếu tố trong mô hình", "theo nhóm", f"{X} ({X} – {X})", X]]
    # Tiêu đề cột không ghép «n (%)» vì hàng biến định lượng ghi TB ± ĐLC (soát 20/11/2026: Bảng 5.4 BTM ghi «n (%)»
    # trên đầu cột chứa «… ± …»); cách ghi từng loại ô nằm ở chú thích.
    cot_kq = [] if song_con else ["Có kết cục", "Không có kết cục"] if kq_nhi_phan else ["Kết cục: TB ± ĐLC"]
    tu = _tu_doi_chung(nc)
    benh_chung = tk == "case_control" and kq_nhi_phan
    if benh_chung:
        cot_kq = [_hoa_dau(tu["ca"]), _hoa_dau(tu["chung"])] if tu else ["Nhóm bệnh", "Nhóm chứng"]
    cot_dv = ["Yếu tố", "Nhóm / đơn vị", *cot_kq, f"{vt} thô (KTC 95%)", "p"]
    cot_db = ["Yếu tố", "Nhóm / đơn vị", f"{vt} hiệu chỉnh (KTC 95%)", "p"]
    # Gán đa trị trong đặc tả (n_imputations) ⇒ SAP báo SONG SONG phân tích trên ca đủ dữ liệu (complete case —
    # phân tích độ nhạy về dữ liệu thiếu, vd ĐN8 của BTM). Trước 20/11/2026 bảng chỉ có cột gán đa trị nên đề cương
    # thiếu hẳn phân tích đó (phản biện máy BTM: «Bảng 5.6 thiếu ĐN8»).
    so_gan = ts.get("n_imputations")
    co_gan = isinstance(so_gan, int) and not isinstance(so_gan, bool) and so_gan > 0
    if co_gan:
        cot_db = ["Yếu tố", "Nhóm / đơn vị", f"{vt} hiệu chỉnh (KTC 95%), gán đa trị", "p",
                  f"{vt} hiệu chỉnh (KTC 95%), ca đủ dữ liệu"]
        dong_db = [[*d, d[2] if d[2] == o_tc else f"{X} ({X} – {X})"] for d in dong_db]
    kq_thuong = KHP.ten_bien_co(nc, kq_ten) if song_con else _thuong_dau(kq_nhan)
    kq_nhom = re.sub(r"^việc\s+", "", kq_thuong)
    them_dv = ([f"Cột “Có kết cục” là những người {kq_nhom}; biến phân loại ghi n (%) theo hàng, biến định lượng "
                "ghi TB ± ĐLC."] if kq_nhi_phan and not song_con else [])
    if benh_chung:
        # 24/12/2026: ở bệnh–chứng số ca và số chứng do người nghiên cứu ấn định, nên tỷ lệ theo hàng (tỷ lệ ca trong
        # người phơi nhiễm) không có nghĩa; STROBE mục 15 đòi phơi nhiễm TRONG từng nhóm — như G6 và bản thảo báo
        them_dv = ["Biến phân loại ghi n (%) theo cột (tỷ lệ trong từng "
                   + ("loại cửa sổ" if tu else "nhóm") + "), biến định lượng ghi TB ± ĐLC."]
    ghi_dv = _ghi_chu(cot_dv, dong_dv, them_dv + [f"{vt} thô ước lượng bằng mô hình một biến cùng loại với mô hình "
                                                  "chính; p ghi ba chữ số thập phân, “< 0,001” khi nhỏ hơn."])
    mo_hinh = TEN_MO_HINH.get("cox" if song_con else str(ts.get("outcome_type") or "").lower(), "")
    if ts.get("bo_ghep") and mo_hinh == TEN_MO_HINH["binary"]:
        mo_hinh += f" có điều kiện theo {tu['nguoi'] if tu else 'bộ ghép'}"
    ghi_db = _ghi_chu(cot_db, dong_db, [f"{vt} hiệu chỉnh đồng thời cho mọi biến trong bảng"
                                        + (f"; mô hình {mo_hinh}" if mo_hinh else "") + "."]
                      + ([f"Dữ liệu thiếu xử lý bằng gán đa trị ({so_gan} bộ dữ liệu); cột cuối là phân tích trên "
                          "ca đủ dữ liệu (complete case), phân tích độ nhạy về dữ liệu thiếu."] if co_gan else []))
    # Không cắt im lặng (trước 20/11/2026 cắt ở 16 nhãn ⇒ Biểu đồ 5.2 C1a mất 2 biến của mô hình); trên 30 hàng thì
    # biểu đồ quá dày — giữ 30 và ghi chú số hàng còn lại ở bảng.
    so_bo_fp = max(0, len(nhan_fp) - 30)
    nhan_fp = nhan_fp[:30]
    ten_dv = f"Phân tích đơn biến các yếu tố liên quan đến {kq_thuong}"
    ten_db = f"Mô hình đa biến các yếu tố liên quan đến {kq_thuong}"
    ten_fp = f"{vt} hiệu chỉnh và KTC 95% của các yếu tố liên quan đến {kq_thuong}"
    if tu:  # biến kết cục của bộ máy chỉ phân biệt hai loại cửa sổ, không phải một kết cục của người bệnh
        ten_dv = f"Phân tích đơn biến: phơi nhiễm ở {tu['ca']} và {tu['chung']} của cùng những {tu['nguoi']}"
        ten_db = f"Mô hình đa biến có điều kiện theo {tu['nguoi']}, so {tu['ca']} với {tu['chung']}"
        ten_fp = f"{vt} hiệu chỉnh và KTC 95% của mô hình so {tu['ca']} với {tu['chung']}"
    kh = [Khung("bang", f"{ten_dv} (Mục tiêu {k})", cot_dv, dong_dv, ghi_dv),
          Khung("bang", f"{ten_db} (Mục tiêu {k})", cot_db, dong_db, ghi_db),
          Khung("bieu_do", f"{ten_fp} (Mục tiêu {k})",
                dac_ta={"kieu": "forest", "nhan": nhan_fp, "ref": ref, "truc_x": f"{vt} hiệu chỉnh (KTC 95%)",
                        "log": ref == 1.0},
                ghi_chu=[f"Điểm là {vt} hiệu chỉnh, đoạn ngang là KTC 95%; đường dọc tại {str(ref).replace('.', ',')} "
                         "là không có liên quan" + ("; trục hoành theo thang log." if ref == 1.0 else "."),
                         "Chữ viết tắt — " + f"{vt}: {CHU_VIET_TAT.get(vt, ten_td)}; KTC: khoảng tin cậy."]
                + ([f"Biểu đồ trình bày 30 hàng đầu; {so_bo_fp} hàng còn lại xem ở bảng mô hình đa biến."]
                   if so_bo_fp else []))]
    return kh


def _khung_rct(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]],
               pts: List[Dict[str, Any]]) -> List[Khung]:
    """Kết cục theo nhóm phân bổ (CONSORT mục 17a, 17b). 27/12/2026: mỗi loại kết cục một cách trình bày. Nhị phân: n/N
    (%), hiệu số nguy cơ, hiệu ứng tương đối; số đo: TB ± ĐLC và hiệu số trung bình (trước đó cũng in n/N kèm RR); thời
    gian đến biến cố: số biến cố, nguy cơ tích luỹ, HR. Thử nghiệm thí điểm chỉ mô tả từng nhóm."""
    nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm can thiệp", "Nhóm chứng"))[:2]]
    chinh = _phan_tich_dau(nc, pts)
    song_con = KHP.ho(chinh) == "cox"
    vai_kq = ("ket_cuc_chinh", "ket_cuc_phu")
    kq = [r for r in dong_mt if (r.get("vai_tro") or "") in vai_kq] or _dong_ma_tran(nc, vai=vai_kq)
    kq = kq or [{"bien": "", "khai_niem": "Kết cục chính", "vai_tro": "ket_cuc_chinh"}]
    so_do = [_la_so_do(nc, r["bien"]) for r in kq]
    if nc.bien_the == "pilot_feasibility":
        return _khung_thi_diem_mo_ta(nc, k, ten_mt, kq, nhom)
    # thước đo tương đối lấy ở phân tích của kết cục nhị phân (kết cục chính có khi là số đo)
    ma_tl = [r["bien"].strip() for r, sd in zip(kq, so_do) if not sd]
    tl = chinh if song_con or (chinh.get("tham_so") or {}).get("outcome") in ma_tl else next(
        (p for p in nc.phan_tich if (p.get("tham_so") or {}).get("outcome") in ma_tl), {})
    vt = _thuoc_do(tl, "rct", nc)[1]
    vt = vt if vt != "MD" else "RR"
    dong = []
    for r, sd in zip(kq, so_do):
        b = r["bien"].strip()
        vai = "kết cục chính" if (r.get("vai_tro") or "") == "ket_cuc_chinh" else "kết cục phụ"
        ten = _nhan_bien(nc, b, r.get("khai_niem") or "")
        if sd:
            dong.append([f"{ten} ({vai}), TB ± ĐLC", *[f"{X} ± {X}"] * 2, f"{X} ({X} – {X})", "—", X])
            continue
        o = "n/N (%)"
        if song_con and vai == "kết cục chính":
            ten = _hoa_dau(KHP.ten_bien_co(nc, str((chinh.get("tham_so") or {}).get("event") or "")))
            o = "số biến cố/số người (nguy cơ tích luỹ tại mốc báo cáo, %)"
        dong.append([f"{ten} ({vai}), {o}", *[f"{X}/{X} ({X})"] * 2, f"{X} điểm % ({X} – {X})", f"{X} ({X} – {X})", X])
    cot = ["Kết cục", *nhom, "Hiệu số tuyệt đối (KTC 95%)", f"{vt} (KTC 95%)", "p"]
    if all(so_do):
        cot, dong = [*cot[:3], "MD (KTC 95%)", "p"], [[*d[:4], d[5]] for d in dong]
    them = []
    if not all(so_do):
        them.append("Với kết cục nhị phân trình bày cả hiệu số nguy cơ tuyệt đối và hiệu ứng tương đối"
                    + ("; với kết cục là số đo, hiệu số tuyệt đối là hiệu số trung bình." if any(so_do) else "."))
    them.append("Phân tích theo nguyên tắc ý định điều trị.")
    if song_con:
        them.append("Nguy cơ tích luỹ tính bằng 1 trừ ước lượng Kaplan–Meier tại mốc báo cáo; HR theo mô hình Cox.")
    kh = [Khung("bang", f"{_hoa_dau(ten_mt)} (Mục tiêu {k})", cot, dong,
                _ghi_chu(cot, dong, them + _cau_khong_kem(nc)))]
    dau = kq[0]
    ten_dau = _nhan_bien(nc, dau["bien"].strip(), dau.get("khai_niem") or "", don_vi=False)
    goi = "Kết cục chính" if (dau.get("vai_tro") or "") == "ket_cuc_chinh" else _hoa_dau(ten_dau)
    if song_con:
        kh.append(_bieu_do_km(nc, k, "nhóm phân bổ", nhom, chinh))
    elif nc.khong_kem and not so_do[0]:
        kh.append(_bieu_do_khong_kem(nc, k, ten_dau))
    else:
        kh.append(Khung("bieu_do", f"{goi} theo nhóm phân bổ kèm KTC 95% (Mục tiêu {k})",
                        dac_ta={"kieu": "cot_ktc", "nhan": nhom, "truc_x": "Nhóm phân bổ",
                                "truc_y": _nhan_bien(nc, dau["bien"].strip(), dau.get("khai_niem") or "")
                                if so_do[0] else "Tỷ lệ (%)", **({"an_vach": True} if so_do[0] else {})},
                        ghi_chu=[f"Cột là {'trung bình' if so_do[0] else 'tỷ lệ'} {_thuong_dau(goi)} của từng nhóm; "
                                 "thanh sai số là KTC 95%."]))
    return kh


def _khung_thi_diem_mo_ta(nc: NguCanh, k: int, ten_mt: str, kq: List[Dict[str, str]], nhom: List[str]) -> List[Khung]:
    """Kết cục lâm sàng của thử nghiệm THÍ ĐIỂM (27/12/2026; CONSORT thí điểm 2016, PMID 27777223, mục 12a, 17a): mô tả
    từng nhóm kèm độ không chắc chắn, không giá trị p, không ước lượng hiệu quả."""
    dong = []
    for r in kq:
        sd = _la_so_do(nc, r["bien"])
        ten = _nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or "")
        dong.append([f"{ten}, " + ("TB ± ĐLC" if sd else "n/N = % (KTC 95%)"),
                     *[f"{X} ± {X}" if sd else f"{X}/{X} = {X}% ({X} – {X})"] * 2])
    cot = ["Kết cục", *nhom]
    ty_le = next((r for r in kq if not _la_so_do(nc, r["bien"])), None)
    r = ty_le or kq[0]
    ten = _nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or "", don_vi=False)
    return [Khung("bang", f"{_hoa_dau(ten_mt)} (Mục tiêu {k})", cot, dong,
                  _ghi_chu(cot, dong, ["Thử nghiệm thí điểm mô tả từng nhóm để ước lượng tham số cho thử nghiệm xác "
                                       "định; không kiểm định và không kết luận về hiệu quả của can thiệp."])),
            Khung("bieu_do", f"{_hoa_dau(ten)} ở từng nhóm phân bổ (Mục tiêu {k})",
                  dac_ta={"kieu": "cot_ktc", "nhan": nhom, "truc_x": "Nhóm phân bổ",
                          "truc_y": "Tỷ lệ (%)" if ty_le else _nhan_bien(nc, r["bien"].strip(),
                                                                          r.get("khai_niem") or ""),
                          **({} if ty_le else {"an_vach": True})},
                  ghi_chu=["Cột là ước lượng của từng nhóm" + ("; thanh sai số là KTC 95%." if ty_le else
                                                               "; thanh sai số là độ lệch chuẩn.")])]


def _bien_chu(nc: NguCanh) -> str:
    return f"{_so_gon(round(100 * nc.khong_kem['bien'], 2))} điểm %" if nc.khong_kem["bien"] < 1 else \
        _so_gon(nc.khong_kem["bien"])


def _cau_khong_kem(nc: NguCanh) -> List[str]:
    """Câu quy tắc kết luận so với biên, cùng nội dung §4 của kế hoạch phân tích (`run_g4_auto`)."""
    if not nc.khong_kem:
        return []
    ten = "không kém hơn" if nc.khong_kem["loai"] == "non_inferiority" else "tương đương"
    muc = f"KTC hai phía {nc.khong_kem['muc']}%" if nc.khong_kem["muc"] else "KTC"
    return [f"Kết luận {ten} dựa trên so cận của {muc} của hiệu số với biên {_bien_chu(nc)} đã định trước, không dựa "
            "trên giá trị p của kiểm định vượt trội."]


def _bieu_do_khong_kem(nc: NguCanh, k: int, ten_kc: str) -> Khung:
    """Hiệu số kèm KTC đặt cạnh biên đã chốt (CONSORT cho không kém hơn và tương đương 2012, PMID 23268518, mục 17a)."""
    kk, ten = nc.khong_kem, "không kém hơn" if nc.khong_kem["loai"] == "non_inferiority" else "tương đương"
    d = 100 * kk["bien"] if kk["bien"] < 1 else kk["bien"]
    moc = [-d, d] if kk["loai"] == "equivalence" else [d if kk["chieu"] == "lower_better" else -d]
    return Khung("bieu_do", f"Hiệu số nguy cơ của {_thuong_dau(ten_kc)} so với biên {ten} (Mục tiêu {k})",
                 dac_ta={"kieu": "khung_truc", "net": "diem", "hang": ["Phân tích chính", "Phân tích theo đề cương"],
                         "truc_x": "Hiệu số nguy cơ, điểm % (KTC 95%)", "gioi_han_x": [-2 * d, 2 * d],
                         "vach_doc": [[m, "Biên"] for m in moc] + [[0, ""]],
                         "mo_ta": "hiệu số nguy cơ kèm khoảng tin cậy, đường dọc tại biên đã định trước và tại 0."},
                 ghi_chu=["Điểm là hiệu số nguy cơ, đoạn ngang là KTC 95%; đường dọc tại biên "
                          + " và ".join(_so_gon(round(m, 2)).replace("-", "−") for m in moc)
                          + " điểm %, đường tại 0 là không khác biệt."])


def _bieu_do_km(nc: NguCanh, k: int, theo: str, nhom: Sequence[str], p: Dict[str, Any]) -> Khung:
    dv = _don_vi_bien(nc.bien.get(str((p.get("tham_so") or {}).get("time") or "")))[0]
    return Khung("bieu_do", f"Đường cong Kaplan–Meier theo {theo} (Mục tiêu {k})",
                 dac_ta={"kieu": "km", "nhan": list(nhom), **({"truc_x": f"Thời gian theo dõi ({dv})"} if dv else {})},
                 ghi_chu=["Kèm bảng số người còn nguy cơ theo mốc thời gian dưới trục hoành; kiểm định log-rank."])


def _khung_truoc_sau(nc: NguCanh, k: int, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Trước–sau không nhóm chứng (05/12/2026, lượt trọn vòng ts3): kết cục ở LẦN ĐO LÚC VÀO và LẦN ĐO SAU cùng hiệu sau
    − trước kèm KTC 95% (TREND 2004 mục 17: kết quả từng lần đo và ước lượng hiệu ứng kèm độ chính xác). Ghép cặp thêm
    bảng chéo hai lần đo của kết cục chính nhị phân — đúng bảng G6 in cho McNemar. Khuôn mô tả của mã chuỗi thuần tập
    in tỷ lệ một lần đo trộn với biến mô tả, không có hiệu sau − trước. Cặp lần đo theo ma trận (vai «do_truoc», MT-13
    — `ma_tran_muc_tieu_bien.cap_do_truoc`, cùng chỗ G6 ghép), không đoán theo tên biến."""
    import ma_tran_muc_tieu_bien as MTB  # noqa: PLC0415

    cap, _loi = MTB.cap_do_truoc(nc.ma_tran)
    kq = [r for r in dong_mt if (r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu")]
    ghep = nc.ghep_cap
    hai = ("Lúc vào", "Lần đo sau") if ghep else ("Thời kỳ trước", "Thời kỳ sau")
    lan = ("lần đo lúc vào", "lần đo sau") if ghep else ("thời kỳ trước", "thời kỳ sau")
    cot = ["Kết cục"] + list(hai) + ["Hiệu sau − trước (KTC 95%)", "p"]
    dong: List[List[str]] = []
    co_nhi = co_lt = False
    chinh: Optional[Tuple[str, bool]] = None
    for r in kq:
        b = (r.get("bien") or "").strip()
        nhi = (r.get("kieu") or (nc.bien.get(b).kieu if b in nc.bien else "")).strip() == "nhi_phan"
        vai = "chính" if (r.get("vai_tro") or "") == "ket_cuc_chinh" else "phụ"
        ten = _nhan_bien(nc, b, r.get("khai_niem") or "", don_vi=not nhi)
        co_cap = (not ghep) or b in cap
        do = f"{X} ({X})" if nhi else f"{X} ± {X}"
        dong.append([f"{ten} (kết cục {vai}), " + ("số người có kết cục, n (%)" if nhi else "TB ± ĐLC"),
                     do if co_cap else "—", do,
                     (f"{X} điểm % ({X} – {X})" if nhi else f"{X} ({X} – {X})") if co_cap else "—",
                     X if co_cap else "—"])
        co_nhi, co_lt = co_nhi or nhi, co_lt or not nhi
        if vai == "chính" and chinh is None:
            chinh = (_nhan_bien(nc, b, r.get("khai_niem") or "", don_vi=False), nhi)
    if ghep:
        them = ["Quần thể phân tích chính: người đủ hai lần đo; mỗi người là đối chứng của chính mình."]
        if co_nhi:
            them.append("Kết cục nhị phân: hiệu hai tỷ lệ ghép cặp (sau − trước) với KTC 95% Newcombe phương pháp 10; "
                        "giá trị p theo kiểm định McNemar.")
        if co_lt:
            them.append("Kết cục liên tục: hiệu trung bình sau − trước với KTC 95% và giá trị p theo phép thử t ghép "
                        "cặp.")
    else:
        them = ["Hai thời kỳ là hai mẫu người khác nhau: hiệu sau − trước so sánh hai mẫu độc lập theo phương pháp đã "
                "nêu ở mục xử lý số liệu."]
    if co_nhi:  # STROBE 2007 mục 15 (thuần tập): số biến cố hoặc chỉ số tóm tắt theo thời gian
        them.insert(0, f"Kết cục nhị phân: số biến cố (số người có kết cục) và tỷ lệ ở {lan[0]} và {lan[1]}.")
    if co_lt:
        them.insert(int(co_nhi), f"Kết cục liên tục: chỉ số tóm tắt (TB ± ĐLC) ở {lan[0]} và {lan[1]}.")
    if any(d[1] == "—" for d in dong):
        them.append("Kết cục chưa có lần đo lúc vào trong bộ biến số chỉ trình bày lần đo sau.")
    ra = [Khung("bang", f"Kết cục ở {lan[0]} và {lan[1]}"
                + (" trên người đủ hai lần đo" if ghep else "") + f" (Mục tiêu {k})", cot, dong,
                _ghi_chu(cot, dong, them))]
    if ghep and chinh and chinh[1]:
        cot2 = ["Lúc vào", "Lần đo sau: có, n", "Lần đo sau: không, n", "Tổng, n"]
        dong2 = [["Lúc vào: có", X, X, X], ["Lúc vào: không", X, X, X], ["Tổng", X, X, X]]
        ra.append(Khung("bang", f"Bảng chéo {_thuong_dau(chinh[0])} ở lần đo lúc vào và lần đo sau (Mục tiêu {k})",
                        cot2, dong2, ["Mỗi người đủ hai lần đo được tính một lần; hai ô lệch (có → không, không → có) "
                                      "là thông tin của kiểm định McNemar."]))
    if chinh:
        ra.append(Khung("bieu_do", f"{_hoa_dau(chinh[0])} ở {lan[0]} và {lan[1]} kèm KTC 95% "
                        f"(Mục tiêu {k})",
                        dac_ta={"kieu": "cot_ktc", "nhan": list(hai), "truc_y": "Tỷ lệ (%)" if chinh[1] else
                                "Giá trị trung bình", "truc_x": ""},
                        ghi_chu=["Cột là ước lượng điểm của từng lần đo" + (" trên người đủ hai lần đo" if ghep else "")
                                 + "; thanh sai số là KTC 95% của từng lần đo; hiệu sau − trước kèm KTC 95% ở bảng "
                                 "kết quả của mục tiêu."]))
    return ra


#: STROBE 2007 mục 15 (thuần tập — mã chuỗi của thử nghiệm một nhánh): số biến cố của kết cục chính
BIEN_CO_MN = "Kết cục nhị phân: số người đáp ứng (số biến cố của kết cục chính) và tỷ lệ trên mọi người đã tuyển."


def _khung_mot_nhanh(nc: NguCanh, k: int, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Thử nghiệm một nhánh (08/12/2026, lượt trọn vòng mn5 — đọc tay chương 5): khuôn mô tả của mã chuỗi thuần tập
    trộn tỷ lệ đáp ứng với tuổi/giới và in KTC 95% cho mọi chỉ số — không có quy tắc dừng, không có ước lượng theo thứ
    tự giai đoạn. Khung theo ĐÚNG phân tích G6 chạy (`mo_hinh_mot_nhanh.phan_tich`, `run_g6_auto._bang_mot_nhanh`):
    số đáp ứng theo giai đoạn so với quy tắc Simon (n1, r1, n, r tính lại bằng bộ tính G3 — `_tham_so_mot_nhanh`);
    tỷ lệ đáp ứng kèm KTC 90% hai phía và p một phía theo thứ tự giai đoạn (Koyama & Chen 2008), tỷ lệ thô kèm KTC
    95% Clopper–Pearson báo kèm (TREND 2004 mục 16–17: mẫu số theo ý định điều trị, ước lượng kèm độ chính xác). Kết
    cục phụ chỉ MÔ TẢ (G6 không kiểm định kết cục phụ của biến thể này; SAP: diễn giải thăm dò)."""
    import ma_tran_muc_tieu_bien as MTB  # noqa: PLC0415

    ts = nc.mot_nhanh or {}
    hai = ts.get("hai_giai_doan", True)
    p0 = f"{_so_gon(round(ts['p0'] * 100, 1))}%" if "p0" in ts else "p0"
    kc = next(r for r in dong_mt if (r.get("vai_tro") or "") == "ket_cuc_chinh")
    ten_kc = _thuong_dau(_nhan_bien(nc, (kc.get("bien") or "").strip(), kc.get("khai_niem") or "", don_vi=False))
    ra: List[Khung] = []
    itt = ("Mẫu số là mọi người đã tuyển (theo ý định điều trị); người mất dấu hoặc không đánh giá được kết cục tính "
           "là không đáp ứng theo định nghĩa kết cục.")
    if hai:
        co_so = all(x in ts for x in ("n1", "r1", "n", "r"))
        qt1 = (f"Dừng vì không hiệu quả khi ≤ {ts['r1']} người đáp ứng trong {ts['n1']} người" if co_so else
               "Dừng vì không hiệu quả khi số đáp ứng ≤ r1 trong n1 người (theo mục cỡ mẫu)")
        qt2 = (f"Bác bỏ H0 (π ≤ {p0}) khi > {ts['r']} người đáp ứng trong {ts['n']} người" if co_so else
               f"Bác bỏ H0 (π ≤ {p0}) khi tổng số đáp ứng > r trong n người (theo mục cỡ mẫu)")
        cot = ["Giai đoạn", "Số người tuyển", "Số người đáp ứng", "Quy tắc quyết định định trước", "Quyết định"]
        dong = [["Giai đoạn 1", X, X, qt1, "Dừng / tiếp tục giai đoạn 2"],
                ["Giai đoạn 2", X, X, "—", "—"],
                ["Toàn bộ (giai đoạn 1 + 2)", X, X, qt2, "Bác bỏ / không bác bỏ H0"]]
        ra.append(Khung("bang", f"Số người đáp ứng theo giai đoạn và quyết định theo thiết kế hai giai đoạn Simon "
                        f"(Mục tiêu {k})", cot, dong,
                        _ghi_chu(cot, dong, [itt, "Hàng giai đoạn 2 để trống khi thử nghiệm dừng sau giai đoạn 1; "
                                             "quy tắc quyết định là quy tắc đã khoá trước khi tuyển."])))
    cot = ["Chỉ số", "n/N", "Ước lượng, %", "Khoảng tin cậy", "p"]
    if hai:
        dong = [[f"{_hoa_dau(ten_kc)}: ước lượng không chệch trung vị (ước lượng chính)", "—", X,
                 f"KTC 90% hai phía theo thứ tự giai đoạn: {X} – {X}", f"{X} (một phía, H0: π ≤ {p0})"],
                [f"{_hoa_dau(ten_kc)}: tỷ lệ thô (báo kèm)", f"{X}/{X}", X,
                 f"KTC 95% Clopper–Pearson: {X} – {X}", "—"]]
        them = [itt, BIEN_CO_MN,
                "Ước lượng chính, KTC 90% hai phía (nhất quán với kiểm định một phía α = 0,05) và giá trị p một "
                "phía tính theo thứ tự giai đoạn trên cỡ mẫu thực tế (Koyama & Chen 2008); tỷ lệ thô kèm KTC 95% "
                "Clopper–Pearson báo kèm để so với y văn, không dùng để kết luận."]
    else:
        dong = [[f"{_hoa_dau(ten_kc)}: tỷ lệ (ước lượng chính)", f"{X}/{X}", X,
                 f"KTC 90% Clopper–Pearson hai phía: {X} – {X}", f"{X} (một phía, H0: π ≤ {p0})"],
                [f"{_hoa_dau(ten_kc)}: tỷ lệ (báo kèm)", f"{X}/{X}", X, f"KTC 95% Clopper–Pearson: {X} – {X}", "—"]]
        them = [itt, BIEN_CO_MN,
                "Giá trị p theo kiểm định nhị thức chính xác một phía; KTC 90% hai phía nhất quán với kiểm định "
                "một phía α = 0,05; KTC 95% báo kèm để so với y văn."]
    ra.append(Khung("bang", f"Tỷ lệ {ten_kc} so với ngưỡng không chấp nhận p0 = {p0} (Mục tiêu {k})", cot, dong,
                    _ghi_chu(cot, dong, them)))
    cap, _loi = MTB.cap_do_truoc(nc.ma_tran)
    phu = [r for r in dong_mt if (r.get("vai_tro") or "") == "ket_cuc_phu"]
    if phu:
        cot3 = ["Kết cục phụ", "Lúc vào", "Lần đo sau", "Hiệu sau − trước trên cùng người"]
        dong3 = []
        for r in phu:
            b = (r.get("bien") or "").strip()
            nhi = (r.get("kieu") or (nc.bien.get(b).kieu if b in nc.bien else "")).strip() == "nhi_phan"
            ten = _nhan_bien(nc, b, r.get("khai_niem") or "", don_vi=not nhi)
            do = f"{X} ({X})" if nhi else f"{X} ± {X}"
            dong3.append([f"{ten}, " + ("n (%)" if nhi else "TB ± ĐLC"), do if b in cap else "—", do,
                          (f"{X} điểm %" if nhi else f"{X} ± {X}") if b in cap else "—"])
        them3 = ["Mô tả trên người đủ hai lần đo; kết cục phụ chỉ diễn giải thăm dò, không kiểm định ý nghĩa."]
        if any(d[1] == "—" for d in dong3):
            them3.append("Kết cục phụ chưa có lần đo lúc vào trong bộ biến số chỉ trình bày lần đo sau.")
        ra.append(Khung("bang", f"Kết cục phụ ở lần đo lúc vào và lần đo sau (Mục tiêu {k})", cot3, dong3,
                        _ghi_chu(cot3, dong3, them3)))
    nhan = ([f"{_hoa_dau(ten_kc)} — ước lượng chính (KTC 90%)"] if hai else
            [f"{_hoa_dau(ten_kc)} (KTC 90%)"]) + [f"{_hoa_dau(ten_kc)} — tỷ lệ thô (KTC 95%)"]
    ra.append(Khung("bieu_do", f"Tỷ lệ {ten_kc} kèm khoảng tin cậy so với ngưỡng p0 = {p0} (Mục tiêu {k})",
                    dac_ta={"kieu": "forest", "nhan": nhan, "ref": ts["p0"] * 100 if "p0" in ts else None,
                            "truc_x": "Tỷ lệ đáp ứng (%)", "log": False, "phan_tram": True},
                    ghi_chu=[f"Đường dọc là ngưỡng không chấp nhận p0 = {p0}; mỗi hàng là một ước lượng kèm khoảng tin "
                             "cậy của nó."]))
    return ra


def _khung_bat_cheo(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Thử nghiệm bắt chéo 2 × 2 (04/12/2026): khuôn Hills–Armitage — kết cục của TỪNG trình tự ở mỗi giai đoạn, nửa
    hiệu số giai đoạn, rồi hiệu ứng điều trị TRONG NGƯỜI (hiệu trung bình nửa hiệu số giữa hai trình tự) và hiệu ứng
    giai đoạn kèm KTC 95% (CONSORT bắt chéo 2019 mục 17a: kết quả theo can thiệp và giai đoạn + ước lượng hiệu ứng
    trong người). Khuôn RCT song song in «n/N (%) theo nhóm» và biểu đồ tỷ lệ theo nhóm phân bổ — sai cho thiết kế mà
    mỗi người nhận cả hai điều kiện."""
    tt = [c.replace(f"(n = {X})", "").strip() for c in _cot_nhom(nc, _bien_nhom(nc), ("Trình tự 1", "Trình tự 2"))[:2]]
    kq = [r for r in dong_mt if (r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu")] or \
        _dong_ma_tran(nc, vai=("ket_cuc_chinh", "ket_cuc_phu"))
    cot = ["Kết cục / chỉ số"] + [f"{t}: TB ± ĐLC" for t in tt]
    tb = f"{X} ± {X}"
    dong: List[List[str]] = []
    nhan_fp: List[str] = []
    for r in kq or [{"bien": "", "khai_niem": "Kết cục chính", "vai_tro": "ket_cuc_chinh"}]:
        vai = "chính" if (r.get("vai_tro") or "") == "ket_cuc_chinh" else "phụ"
        ten = _nhan_bien(nc, (r.get("bien") or "").strip(), r.get("khai_niem") or "") if r.get("bien") else \
            _hoa_dau(r.get("khai_niem") or "Kết cục chính")
        nhan_fp.append(f"{ten} (kết cục {vai})")
        dong += [[f"{ten} (kết cục {vai}) — giai đoạn 1", tb, tb],
                 [f"{ten} (kết cục {vai}) — giai đoạn 2", tb, tb],
                 [f"{ten} (kết cục {vai}) — nửa hiệu số (giai đoạn 1 − giai đoạn 2)/2", tb, tb]]
    cot_hu = ["Kết cục", "Hiệu ứng điều trị trong người (can thiệp − chứng), MD (KTC 95%)",
              "Hiệu ứng giai đoạn, MD (KTC 95%)", "p"]
    dong_hu = [[x, f"{X} ({X} – {X})", f"{X} ({X} – {X})", X] for x in nhan_fp]
    ghi = _ghi_chu(cot, dong, ["Bảng trình bày kết quả của từng can thiệp ở từng giai đoạn: mỗi người đóng góp số "
                               "liệu ở cả hai giai đoạn, hàng giai đoạn 1 và giai đoạn 2 cho biết kết cục dưới điều "
                               "kiện mà trình tự đã phân bổ; nửa hiệu số là đơn vị phân tích của so sánh trong người."])
    ghi_hu = _ghi_chu(cot_hu, dong_hu, ["Hiệu ứng điều trị kèm KTC 95% ước lượng từ so sánh trong người: hiệu trung "
                                        "bình nửa hiệu số giữa hai trình tự (hồi quy tuyến tính nửa hiệu số theo "
                                        "trình tự, đã loại hiệu ứng giai đoạn); hiệu ứng "
                                        "giai đoạn (giai đoạn 2 − giai đoạn 1) = tổng trung bình nửa hiệu số của "
                                        "hai trình tự, đổi dấu. Phân tích theo trình tự đã phân bổ."])
    return [Khung("bang", f"{_hoa_dau(ten_mt)} — kết cục theo trình tự và giai đoạn (Mục tiêu {k})", cot, dong, ghi),
            Khung("bang", f"Hiệu ứng điều trị trong người và hiệu ứng giai đoạn (Mục tiêu {k})", cot_hu, dong_hu,
                  ghi_hu),
            Khung("bieu_do", f"Hiệu ứng điều trị trong người kèm KTC 95% (Mục tiêu {k})",
                  dac_ta={"kieu": "forest", "nhan": nhan_fp, "ref": 0.0,
                          "truc_x": "Hiệu can thiệp − chứng (KTC 95%)", "log": False},
                  ghi_chu=["Điểm là hiệu ứng điều trị trong người, đoạn ngang là KTC 95%; đường dọc tại 0 là không "
                           "có khác biệt giữa hai điều kiện."])]


def _khung_n_cua_1(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Loạt thử nghiệm N-of-1 (11/12/2026, YC-06): kết quả của TỪNG người (hiệu B − A trung bình qua các chu kỳ kèm
    KTC t, k − 1 bậc tự do — CENT 2015 mục 17a, Vohra 2015, PMID 25976398), hiệu trung bình quần thể khi gộp (t một mẫu
    trên trung bình từng người) cùng thành phần phương sai trong người/giữa người, và hình rừng — đúng phân tích họ
    «n_cua_1» mà G6 chạy (`mo_hinh_n_cua_1`). Khuôn RCT song song (n/N theo nhóm phân bổ) sai cho thiết kế mà mỗi người
    nhận cả hai điều kiện qua nhiều chu kỳ."""
    chinh = [r for r in dong_mt if (r.get("vai_tro") or "") == "ket_cuc_chinh" and (r.get("bien") or "").strip()]
    so_ck = len(chinh[:1]) + len([r for r in dong_mt if (r.get("vai_tro") or "") == "lan_do"])
    ten = _nhan_bien(nc, chinh[0]["bien"].strip(), chinh[0].get("khai_niem") or "") if chinh else \
        _hoa_dau(ten_mt)
    ten = re.sub(r",\s*máy tự tính(?=\))", "", ten)
    ck = f"{so_ck} chu kỳ" if so_ck > 1 else "các chu kỳ"
    cot = ["Người tham gia (mã nghiên cứu)", "Số chu kỳ có đủ kết cục", "Hiệu trung bình B − A",
           "KTC 95% (phân phối t, k − 1 bậc tự do)"]
    dong = [[f"Người {i}", X, X, f"{X} – {X}"] for i in (1, 2, 3)]
    cot_g = ["Chỉ số", "Ước lượng", "KTC 95%", "p"]
    dong_g = [["Hiệu trung bình quần thể B − A (gộp các người)", X, f"{X} – {X}", X],
              ["Độ lệch chuẩn trong người của một giai đoạn (σ̂)", X, "—", "—"],
              ["Độ lệch chuẩn hiệu điều trị giữa người (ψ̂)", X, "—", "—"]]
    return [Khung("bang", f"{ten}: hiệu B − A của từng người qua {ck} (Mục tiêu {k})", cot, dong,
                  _ghi_chu(cot, dong, ["Mỗi hàng là một người: hiệu B − A của từng chu kỳ (B = can thiệp, A = chứng) "
                                       "được lấy trung bình; KTC 95% theo phân phối t với k − 1 bậc tự do (k = số chu "
                                       "kỳ có đủ kết cục); người chỉ có 1 chu kỳ không có KTC. Bảng có một hàng "
                                       "cho mỗi người được phân tích."])),
            Khung("bang", f"Hiệu trung bình quần thể và thành phần phương sai (Mục tiêu {k})", cot_g, dong_g,
                  _ghi_chu(cot_g, dong_g, ["Hiệu gộp: kiểm định t một mẫu trên trung bình hiệu của từng người "
                                           "(m − 1 bậc tự do, m = số người phân tích); σ̂ và ψ̂ ước lượng theo mô "
                                           "hình hai tầng của loạt N-of-1, ψ̂ = 0 khi phương sai giữa người âm."])),
            Khung("bieu_do", f"Hiệu B − A của từng người và hiệu gộp kèm KTC 95% (Mục tiêu {k})",
                  dac_ta={"kieu": "forest", "nhan": ["Người 1", "Người 2", "Người 3", "Gộp"], "ref": 0.0,
                          "truc_x": "Hiệu B − A (KTC 95%)", "log": False},
                  ghi_chu=["Mỗi hàng một người, điểm là hiệu trung bình qua các chu kỳ, đoạn ngang là KTC 95%; hình "
                           "thoi là hiệu trung bình quần thể; đường dọc tại 0 là không khác biệt giữa hai điều kiện."])]


def _cap_dong_thuan(nc: NguCanh, dong_mt: List[Dict[str, str]]) -> Tuple[Tuple[str, str], Tuple[str, str]]:
    """(biến, khái niệm) của phương pháp cần đánh giá (A — kết cục chính) và phương pháp so sánh (B — vai
    «phep_do_so_sanh») THEO MA TRẬN, cùng quy ước G6 (`run_g6_auto` nhánh đồng thuận: hiệu = A − B)."""
    def _lay(vai: str) -> Tuple[str, str]:
        r = next((x for x in dong_mt if (x.get("vai_tro") or "") == vai), None) or \
            next(iter(_dong_ma_tran(nc, vai=(vai,))), None) or {}
        return (r.get("bien") or "").strip(), (r.get("khai_niem") or "").strip()
    return _lay("ket_cuc_chinh"), _lay("phep_do_so_sanh")


def _ten_phep_do(nc: NguCanh, b: Tuple[str, str], mac_dinh: str) -> str:
    return _nhan_bien(nc, b[0], b[1], don_vi=False) if b[0] else mac_dinh


def _bang_nguoi_do(nc: NguCanh) -> Optional[Khung]:
    """GRRAS 2011 mục 4/11/12 (Kottner 2011, PMID 21130355): nghiên cứu đồng thuận báo cáo số người đo, đặc điểm của họ
    (tập huấn, kinh nghiệm) và số lần đo lặp lại ĐÃ THỰC HIỆN của từng phương pháp — đặt cạnh bảng đặc điểm đối tượng
    (mục 12: đặc điểm mẫu gồm đối tượng VÀ người đánh giá). Chỉ cho biến thể đồng thuận hai phương pháp đo."""
    if nc.bien_the != "method_agreement":
        return None
    a, b = _cap_dong_thuan(nc, [])
    cot = ["Phương pháp đo", "Số người đo, n", "Người đo đã tập huấn theo quy trình chuẩn, n",
           "Kinh nghiệm đo của người đo (năm), trung vị [KTPV]",
           "Số lần đo trên mỗi người tham gia: đã định / đã thực hiện"]
    dong = [[f"{_ten_phep_do(nc, a, 'Phương pháp cần đánh giá')} (phương pháp cần đánh giá)", X, X, f"{X} [{X}]",
             f"{X} / {X}"],
            [f"{_ten_phep_do(nc, b, 'Phương pháp so sánh')} (phương pháp so sánh)", X, X, f"{X} [{X}]", f"{X} / {X}"]]
    return Khung("bang", "Người đo và số lần đo của từng phương pháp", cot, dong,
                 _ghi_chu(cot, dong, ["Đặc điểm người đo (tập huấn, kinh nghiệm), số người đo và số lần đo đã thực "
                                      "hiện lấy theo nhật ký đo của nghiên cứu; số đã định là số khai ở phần cỡ mẫu và "
                                      "quy trình thu thập số liệu."]))


def _khung_dong_thuan(nc: NguCanh, k: int, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Đồng thuận hai phương pháp đo (06/12/2026, M5 trọn vòng cat_ngang_dong_thuan): khuôn Bland–Altman — giá trị của
    từng phương pháp và hiệu A − B trên người đủ hai phép đo, rồi độ chệch, giới hạn đồng thuận 95% và hệ số tương
    quan nội lớp kèm KTC 95%, đối chiếu ngưỡng chấp nhận Δ đã định (GRRAS 2011 mục 13: ước lượng kèm độ bất định;
    Bland & Altman 1986, PMID 2868172). Khuôn mô tả của mã chuỗi cắt ngang in «tỷ lệ các chỉ số chính» và biểu đồ cột —
    sai cho thiết kế mà mỗi người được đo bằng cả hai phương pháp. Cặp phép đo theo ma trận (cùng G6)."""
    a, b = _cap_dong_thuan(nc, dong_mt)
    ten_a, ten_b = _ten_phep_do(nc, a, "Phương pháp cần đánh giá"), _ten_phep_do(nc, b, "Phương pháp so sánh")
    dv = _don_vi_bien(nc.bien.get(a[0]))[0] if a[0] else ""
    dv_ngoac = f" ({dv})" if dv else ""
    tb = f"{X} ± {X}"
    cot = ["Phép đo", "n", f"TB ± ĐLC{dv_ngoac}", f"Trung vị [KTPV]{dv_ngoac}", f"Nhỏ nhất – lớn nhất{dv_ngoac}"]
    dong = [[f"{ten_a} (phương pháp cần đánh giá, A)", X, tb, f"{X} [{X}]", f"{X} – {X}"],
            [f"{ten_b} (phương pháp so sánh, B)", X, tb, f"{X} [{X}]", f"{X} – {X}"],
            ["Hiệu hai phép đo (A − B)", X, tb, f"{X} [{X}]", f"{X} – {X}"],
            ["Trung bình hai phép đo ((A + B)/2)", X, tb, f"{X} [{X}]", f"{X} – {X}"]]
    ghi = _ghi_chu(cot, dong, ["Quần thể phân tích: người có đủ hai phép đo; người thiếu một phép đo được đếm ở sơ đồ "
                               "chọn đối tượng.",
                               "Số người đo và số lần đo thực hiện trên mỗi người tham gia của từng phương pháp trình "
                               "bày ở bảng người đo, đối chiếu với số đã định ở phần cỡ mẫu.",
                               "Hàng trung bình hai phép đo cho biết phạm vi giá trị mà kết quả đồng thuận áp dụng."])
    d = nc.nguong_dong_thuan
    d_chu = f"±{_so_gon(d)}{(' ' + dv) if dv else ''}" if d else "±Δ"
    cot_b = ["Chỉ số đồng thuận", f"Ước lượng{dv_ngoac}", "KTC 95%"]
    dong_b = [["Độ chệch: trung bình hiệu A − B", X, f"{X} – {X}"],
              ["Giới hạn đồng thuận 95% dưới (độ chệch − 1,96 × ĐLC của hiệu)", X, f"{X} – {X}"],
              ["Giới hạn đồng thuận 95% trên (độ chệch + 1,96 × ĐLC của hiệu)", X, f"{X} – {X}"],
              ["Hệ số tương quan nội lớp ICC(A,1): đồng thuận tuyệt đối, hai chiều ngẫu nhiên, một phép đo", X,
               f"{X} – {X}"],
              ["Chệch tỷ lệ: hệ số góc hồi quy hiệu theo trung bình hai phép đo", X, f"{X} – {X}"],
              ["Số người có hiệu nằm ngoài giới hạn đồng thuận, n (%)", f"{X} ({X})", "—"]]
    # KTC của giới hạn đồng thuận: sai số chuẩn xấp xỉ √(3s²/n) — CÙNG công thức G6 tính (`run_g6_auto` nhánh đồng
    # thuận, `bieu_do_do_luong.ve_bland_altman`), không ghi phương pháp khác với phương pháp sẽ chạy
    them_b = ["Độ chệch kèm KTC 95% theo phân phối t; hai giới hạn đồng thuận 95% kèm KTC 95% với sai số chuẩn xấp xỉ "
              "√(3s²/n), s là ĐLC của hiệu (Bland và Altman 1999); hệ số tương quan nội lớp kèm KTC 95% theo mô hình "
              "hai chiều ngẫu nhiên.",
              "Kết luận đồng thuận: hai phương pháp được coi là thay thế được cho nhau khi KTC 95% của cả hai giới "
              f"hạn đồng thuận nằm trong ngưỡng chấp nhận lâm sàng {d_chu} đã định trước ở phần cỡ mẫu."]
    ghi_b = [x.replace("ICC: " + CHU_VIET_TAT["ICC"], "ICC: hệ số tương quan nội lớp")
             for x in _ghi_chu(cot_b, dong_b, them_b)]
    if not any(x.startswith("Chữ viết tắt") and "ICC" in x for x in ghi_b):
        ghi_b.insert(0, "Chữ viết tắt — ICC: hệ số tương quan nội lớp; KTC: khoảng tin cậy; ĐLC: độ lệch chuẩn.")
    nhan_truc = dv_ngoac
    return [Khung("bang", f"Giá trị đo bằng hai phương pháp và hiệu A − B trên người đủ hai phép đo (Mục tiêu {k})",
                  cot, dong, ghi),
            Khung("bang", f"Độ chệch, giới hạn đồng thuận 95% và hệ số tương quan nội lớp giữa hai phương pháp đo "
                  f"(Mục tiêu {k})", cot_b, dong_b, ghi_b),
            Khung("bieu_do", f"Biểu đồ Bland–Altman: hiệu A − B theo trung bình hai phép đo (Mục tiêu {k})",
                  dac_ta={"kieu": "bland_altman", "nguong": d, "truc_x": f"Trung bình hai phép đo{nhan_truc}",
                          "truc_y": f"Hiệu A − B{nhan_truc}"},
                  ghi_chu=["Mỗi điểm là một người đủ hai phép đo; đường liền là độ chệch, hai đường gạch là giới hạn "
                           "đồng thuận 95% kèm KTC 95%, đường chấm tại 0 là không chênh lệch, hai đường gạch chấm là "
                           f"ngưỡng chấp nhận lâm sàng {d_chu} đã định trước.",
                           f"A: {_thuong_dau(ten_a)}; B: {_thuong_dau(ten_b)}."])]


def _khung_chan_doan(nc: NguCanh, k: int, ten_mt: str) -> List[Khung]:
    bang22 = Khung("bang", f"Kết quả xét nghiệm chỉ điểm so với tiêu chuẩn tham chiếu (Mục tiêu {k})",
                   ["Xét nghiệm chỉ điểm", "Tiêu chuẩn tham chiếu dương tính", "Tiêu chuẩn tham chiếu âm tính", "Tổng"],
                   [["Dương tính", X, X, X], ["Âm tính", X, X, X], ["Tổng", X, X, X]],
                   ["Kết quả không xác định của xét nghiệm chỉ điểm được báo cáo riêng và không đưa vào bảng 2 × 2."])
    cot = ["Chỉ số", "Ước lượng", "KTC 95%"]
    dong = [["Độ nhạy (%)", X, f"{X} – {X}"], ["Độ đặc hiệu (%)", X, f"{X} – {X}"], ["PPV (%)", X, f"{X} – {X}"],
            ["NPV (%)", X, f"{X} – {X}"], ["LR+", X, f"{X} – {X}"], ["LR−", X, f"{X} – {X}"], ["AUC", X, f"{X} – {X}"]]
    chinh = Khung("bang", f"{_hoa_dau(ten_mt)} (Mục tiêu {k})", cot, dong,
                  _ghi_chu(cot, dong, ["PPV và NPV phụ thuộc tỷ lệ bệnh trong mẫu; ngưỡng dương tính đã định trước."]))
    roc = Khung("bieu_do", f"Đường cong ROC của xét nghiệm chỉ điểm (Mục tiêu {k})",
                dac_ta={"kieu": "roc"}, ghi_chu=["Đường chéo là phân biệt ngẫu nhiên (AUC 0,5); ghi AUC và KTC 95% "
                                                 "trên biểu đồ.", "Chữ viết tắt — ROC: " + CHU_VIET_TAT["ROC"]
                                                 + "; AUC: " + CHU_VIET_TAT["AUC"] + "."])
    return [bang22, chinh, roc]


def _khung_du_bao(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    yt = [r for r in dong_mt if (r.get("vai_tro") or "") in ("yeu_to", "hiep_bien", "phoi_nhiem")] or \
        _dong_ma_tran(nc, vai=("yeu_to", "hiep_bien"))
    cot_m = ["Yếu tố dự báo", "Hệ số hồi quy (β)", "OR (KTC 95%)"]
    dong_m = [[_nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or ""), X, f"{X} ({X} – {X})"] for r in yt] or \
        [["Yếu tố dự báo", X, f"{X} ({X} – {X})"]]
    dong_m.append(["Hệ số chặn", X, "—"])
    cot_h = ["Chỉ số hiệu năng", "Mẫu phát triển", "Sau hiệu chỉnh lạc quan (lấy mẫu lặp)"]
    dong_h = [["Thống kê C (AUC)", f"{X} ({X} – {X})", f"{X} ({X} – {X})"], ["Độ dốc hiệu chuẩn", X, X],
              ["Hiệu chuẩn tổng thể (hệ số chặn)", X, X], ["Điểm Brier", X, X]]
    return [Khung("bang", f"Các yếu tố dự báo trong mô hình cuối cùng (Mục tiêu {k})", cot_m, dong_m,
                  _ghi_chu(cot_m, dong_m, ["Trình bày đầy đủ phương trình mô hình (mọi hệ số và hệ số chặn)."])),
            Khung("bang", f"Hiệu năng phân biệt và hiệu chuẩn của mô hình (Mục tiêu {k})", cot_h, dong_h,
                  _ghi_chu(cot_h, dong_h, ["Hiệu chỉnh lạc quan bằng lấy mẫu lặp 500 lần trở lên."])),
            Khung("bieu_do", f"Biểu đồ hiệu chuẩn: nguy cơ dự báo so với nguy cơ quan sát (Mục tiêu {k})",
                  dac_ta={"kieu": "hieu_chuan"},
                  ghi_chu=["Đường chéo là hiệu chuẩn hoàn hảo; điểm là nhóm thập phân vị nguy cơ dự báo kèm KTC 95%."]),
            Khung("bieu_do", f"Đường cong ROC của mô hình dự báo (Mục tiêu {k})", dac_ta={"kieu": "roc"},
                  ghi_chu=["Chữ viết tắt — ROC: " + CHU_VIET_TAT["ROC"] + "; AUC: " + CHU_VIET_TAT["AUC"] + "."])]


def _khung_ban_do(nc: NguCanh, k: int, ten_mt: str, dong_mt: List[Dict[str, str]]) -> List[Khung]:
    """Mục tiêu của tổng quan phạm vi (11/12/2026): số nguồn theo nhóm của biến lập bản đồ kèm KTC 95% Wilson, bản đồ
    chứng cứ hai chiều khi mục tiêu có biến phân tầng (ô 0 = khoảng trống chứng cứ) và biểu đồ cột kèm KTC — cùng các
    phân tích họ «ban_do» mà G6 chạy (`mo_hinh_ban_do`); không gộp hiệu ứng, không giá trị p."""
    chinh = [r for r in dong_mt if (r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu", "mo_ta")
             and (r.get("bien") or "").strip()]
    if not chinh:
        return _khung_mo_ta_kq(nc, k, ten_mt, [{"bien": "", "khai_niem": ten_mt}])
    r0 = chinh[0]
    b = nc.bien.get(r0["bien"].strip())
    nhan = _nhan_bien(nc, r0["bien"].strip(), r0.get("khai_niem") or "", don_vi=False)
    muc = [m[1] for m in (b.muc if b and b.muc else [])] or [X]
    cot = [nhan, "Số nguồn, n/N", "Tỷ lệ (%)", "KTC 95% (Wilson)"]
    dong = [[m, f"{X}/{X}", X, f"{X} – {X}"] for m in muc]
    kh = [Khung("bang", f"Số nguồn theo {_thuong_dau(nhan)} (Mục tiêu {k})", cot, dong,
                _ghi_chu(cot, dong, ["Mẫu số là số nguồn đưa vào tổng quan; khoảng tin cậy 95% theo phương pháp điểm "
                                     "số Wilson; không gộp hiệu ứng, không báo giá trị p."]))]
    cheo = [r for r in dong_mt if (r.get("vai_tro") or "") == "phan_tang" and (r.get("bien") or "").strip()]
    bc = nc.bien.get(cheo[0]["bien"].strip()) if cheo else None
    if cheo and bc and bc.muc:
        nhan_c = _nhan_bien(nc, cheo[0]["bien"].strip(), cheo[0].get("khai_niem") or "", don_vi=False)
        cot_c = [f"{nhan} / {_thuong_dau(nhan_c)}"] + [m[1] for m in bc.muc]
        kh.append(Khung("bang", f"Bản đồ chứng cứ: {_thuong_dau(nhan)} theo {_thuong_dau(nhan_c)} (Mục tiêu {k})",
                        cot_c, [[m] + [X] * len(bc.muc) for m in muc],
                        ["Mỗi ô là số nguồn; ô bằng 0 là khoảng trống chứng cứ. Kết quả lập bản đồ được tóm tắt theo "
                         "câu hỏi và mục tiêu của tổng quan, không gộp hiệu ứng."]))
    kh.append(Khung("bieu_do", f"Tỷ lệ nguồn theo {_thuong_dau(nhan)} kèm khoảng tin cậy 95% (Mục tiêu {k})",
                    dac_ta={"kieu": "cot_ktc", "nhan": muc[:8], "truc_y": "Tỷ lệ nguồn (%)", "truc_x": "",
                            "nguon": "bảng tương ứng"},
                    ghi_chu=["Cột là tỷ lệ nguồn; thanh sai số là khoảng tin cậy 95% Wilson."]))
    return kh


def _khung_gop_mang_luoi(nc: NguCanh, k: int, ten_mt: str) -> List[Khung]:
    """Mục tiêu của phân tích gộp mạng lưới (11/12/2026): khung trình bày theo PRISMA-NMA 2015 — đặc điểm mạng lưới
    (S4), đồ thị mạng lưới (S3), hiệu ứng so với tham chiếu + biểu đồ rừng + bảng đấu cặp (21), không đồng nhất và
    không nhất quán (S5), mạng lưới thay thế (23). Tên can thiệp chưa biết ở đề cương ⇒ ký hiệu «Can thiệp A…»; số liệu
    điền sau phân tích (không bịa số)."""
    nut = ["Can thiệp tham chiếu", "Can thiệp A", "Can thiệp B", "Can thiệp C"]
    cot_s = ["So sánh trực tiếp", "Số thử nghiệm", "Số người", "Thử nghiệm nguy cơ sai lệch cao, n"]
    dong_s = [[f"{a} – {b}", X, X, X] for i, a in enumerate(nut) for b in nut[i + 1:]]
    cot_h = ["Can thiệp", "HR (KTC 95%) — hiệu ứng ngẫu nhiên", "HR (KTC 95%) — hiệu ứng cố định", "P-score",
             "Độ tin cậy (CINeMA)"]
    dong_h = [[c, f"{X} ({X} – {X})", f"{X} ({X} – {X})", X, X] for c in nut[1:]]
    cot_l = ["Hàng so với cột"] + nut
    dong_l = [[a] + [("—" if a == b else f"{X} ({X} – {X})") for b in nut] for a in nut]
    cot_q = ["Đại lượng", "Giá trị", "Bậc tự do", "p"]
    dong_q = [["τ² (mô men, chung cho mạng lưới)", X, "—", "—"], ["I² (%)", X, "—", "—"],
              ["Q tổng của mạng lưới", X, X, X], ["Q trong thiết kế (không đồng nhất)", X, X, X],
              ["Q giữa thiết kế (không nhất quán)", X, X, X],
              ["Tách nút: trực tiếp so với gián tiếp, mỗi so sánh có cả hai nguồn", X, "—", X]]
    return [Khung("bang", f"Số thử nghiệm và số người theo từng so sánh trực tiếp của mạng lưới (Mục tiêu {k})",
                  cot_s, dong_s,
                  _ghi_chu(cot_s, dong_s, ["So sánh không có thử nghiệm trực tiếp nào được ghi là khoảng trống chứng "
                                           "cứ (chỉ có chứng cứ gián tiếp qua mạng lưới)."])),
            Khung("bieu_do", f"Đồ thị mạng lưới các so sánh trực tiếp (Mục tiêu {k})",
                  dac_ta={"kieu": "mang_luoi", "nhan": nut},
                  ghi_chu=["Đồ thị mạng lưới được trình bày trước các bảng hiệu ứng: mỗi nút là một can thiệp, cỡ nút "
                           "tỷ lệ với số người, độ dày cạnh tỷ lệ với số thử nghiệm so sánh trực tiếp."]),
            Khung("bang", f"Hiệu ứng của từng can thiệp so với can thiệp tham chiếu và xếp hạng (Mục tiêu {k})",
                  cot_h, dong_h,
                  _ghi_chu(cot_h, dong_h, ["P-score chỉ mang tính mô tả, luôn đọc cùng HR và khoảng tin cậy 95%; độ "
                                           "tin cậy của chứng cứ theo sáu miền CINeMA (cao, trung bình, thấp, rất "
                                           "thấp)."])),
            # 11/12/2026 (lượt trọn vòng 5): K9 đề cương nộp nhận biểu đồ bắt buộc của PRISMA 2020 qua chữ «forest»
            Khung("bieu_do", "Biểu đồ rừng (forest plot) HR của từng can thiệp so với can thiệp tham chiếu "
                  f"(Mục tiêu {k})",
                  dac_ta={"kieu": "forest", "nhan": nut[1:], "ref": 1.0, "truc_x": "HR (KTC 95%)", "log": True},
                  ghi_chu=["Điểm là HR gộp mạng lưới (hiệu ứng ngẫu nhiên), đoạn ngang là khoảng tin cậy 95%; đường "
                           "dọc HR = 1.", "Chữ viết tắt — HR: tỷ số nguy cơ (hazard ratio); KTC: khoảng tin cậy."]),
            Khung("bang", f"Bảng đấu cặp: HR (KTC 95%) giữa mọi cặp can thiệp (Mục tiêu {k})", cot_l, dong_l,
                  ["Mỗi ô là HR của can thiệp ở hàng so với can thiệp ở cột, kèm khoảng tin cậy 95%, ước lượng từ "
                   "chứng cứ trực tiếp và gián tiếp."]),
            Khung("bang", f"Không đồng nhất và không nhất quán của mạng lưới (Mục tiêu {k})", cot_q, dong_q,
                  ["Kết quả khảo sát không nhất quán được báo cáo cho toàn mạng lưới (thiết kế × điều trị) và cho từng "
                   "so sánh có cả chứng cứ trực tiếp lẫn gián tiếp (tách nút); kết quả các mạng lưới thay thế của phân "
                   "tích độ nhạy trình bày ở bảng phân tích độ nhạy."])]


def _khung_gop(nc: NguCanh, k: int, ten_mt: str) -> List[Khung]:
    cot_s = ["Kết cục", "Số nghiên cứu (số người)", "Hiệu ứng tương đối (KTC 95%)", "Hiệu ứng tuyệt đối (KTC 95%)",
             "I² (%)", "Mức chắc chắn GRADE"]
    dong_s = [[f"{_hoa_dau(ten_mt)}", f"{X} ({X})", f"RR {X} ({X} – {X})", f"{X} trên 1.000 ({X} – {X})", X, X]]
    cot_r = ["Nghiên cứu", "Quá trình ngẫu nhiên hoá", "Sai lệch so với can thiệp dự kiến", "Dữ liệu kết cục bị thiếu",
             "Đo lường kết cục", "Lựa chọn kết quả báo cáo", "Tổng thể"]
    dong_r = [[f"Nghiên cứu {i}"] + [X] * 6 for i in (1, 2, 3)]
    return [Khung("bang", f"Tóm tắt kết quả và mức chắc chắn của bằng chứng (Mục tiêu {k})", cot_s, dong_s,
                  _ghi_chu(cot_s, dong_s, ["Mức chắc chắn: cao, trung bình, thấp, rất thấp; lý do hạ bậc ghi kèm."])),
            Khung("bang", f"Đánh giá nguy cơ sai lệch của từng nghiên cứu theo RoB 2 (Mục tiêu {k})", cot_r, dong_r,
                  ["Mỗi miền: nguy cơ thấp, có một số lo ngại, nguy cơ cao."]),
            Khung("bieu_do", f"Forest plot hiệu ứng gộp (Mục tiêu {k})",
                  dac_ta={"kieu": "forest", "nhan": ["Nghiên cứu 1", "Nghiên cứu 2", "Nghiên cứu 3", "Gộp"], "ref": 1.0,
                          "truc_x": "RR (KTC 95%)", "log": True},
                  ghi_chu=["Ô vuông tỷ lệ với trọng số; hình thoi là hiệu ứng gộp; ghi I² và khoảng dự báo.",
                           "Chữ viết tắt — RR: nguy cơ tương đối; KTC: khoảng tin cậy."]),
            Khung("bieu_do", f"Funnel plot đánh giá sai lệch công bố (Mục tiêu {k})", dac_ta={"kieu": "pheu"},
                  ghi_chu=["Chỉ vẽ và kiểm định Egger khi có từ 10 nghiên cứu trở lên."])]


def _khung_dinh_tinh(nc: NguCanh, k: int, ten_mt: str) -> List[Khung]:
    cot = ["Chủ đề", "Chủ đề phụ", "Mô tả", "Trích dẫn minh hoạ (mã người tham gia)"]
    dong = [[f"Chủ đề {i}", X, X, X] for i in (1, 2, 3)]
    return [Khung("bang", f"Các chủ đề và chủ đề phụ rút ra từ phân tích (Mục tiêu {k})", cot, dong,
                  ["Trích dẫn đã khử định danh, ghi mã người tham gia; chủ đề được hình thành từ dữ liệu."]),
            Khung("bieu_do", f"Sơ đồ chủ đề và mối liên hệ giữa các chủ đề (Mục tiêu {k})",
                  dac_ta={"kieu": "so_do_chu_de", "goc": _cat_ranh_gioi_ve(_hoa_dau(ten_mt))},
                  ghi_chu=["Sơ đồ minh hoạ cấu trúc chủ đề; tên chủ đề điền theo kết quả phân tích."])]


def _khung_muc_tieu(nc: NguCanh, k: int, muc_tieu: str) -> List[Khung]:
    ten_mt = _ten_muc_tieu(muc_tieu) or f"Kết quả mục tiêu {k}"
    if k in nc.dinh_tinh:
        return _khung_dinh_tinh(nc, k, ten_mt)
    dong_mt = _dong_ma_tran(nc, muc_tieu=k)
    kq = [r for r in dong_mt if (r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu", "mo_ta")]
    if nc.thiet_ke in ("rct", "cohort") and any((r.get("vai_tro") or "") != "mo_ta" for r in kq):
        kq = [r for r in kq if (r.get("vai_tro") or "") != "mo_ta"]  # đặc điểm lúc vào đã có ở Bảng 1
    elif nc.thiet_ke == "cross_sectional" and any((r.get("vai_tro") or "") == "ket_cuc_chinh" for r in kq):
        # 30/12/2026: tuổi, giới là đặc điểm mẫu (Bảng đặc điểm), không phải kết quả của mục tiêu ước lượng tỷ lệ
        kq = [r for r in kq if (r.get("vai_tro") or "") != "mo_ta"
              or not _la_nhan_khau_hoc(nc, str(r.get("bien") or "").strip(), str(r.get("khai_niem") or ""))]
    pts = _phan_tich_cua(nc, k, [r["bien"].strip() for r in kq])
    rieng, con_thuong = KHP.khung_muc_tieu(nc, k, ten_mt)
    if rieng:  # 27/12/2026: họ phân tích có khung riêng (nguy cơ cạnh tranh, đo lặp, giai thừa, Mendel, Delphi…)
        return (_khung_theo_thiet_ke(nc, k, muc_tieu, ten_mt, dong_mt, kq, pts) if con_thuong else []) + rieng
    return _khung_theo_thiet_ke(nc, k, muc_tieu, ten_mt, dong_mt, kq, pts)


def _khung_theo_thiet_ke(nc: NguCanh, k: int, muc_tieu: str, ten_mt: str, dong_mt: List[Dict[str, str]],
                         kq: List[Dict[str, str]], pts: List[Dict[str, Any]]) -> List[Khung]:
    tk = nc.thiet_ke
    if tk == "diagnostic":
        return _khung_chan_doan(nc, k, ten_mt)
    if tk == "prediction":
        return _khung_du_bao(nc, k, ten_mt, dong_mt)
    if tk == "sr_ma" and nc.bien_the in BIEN_THE_BAN_DO:
        return _khung_ban_do(nc, k, ten_mt, dong_mt)
    if tk == "sr_ma" and nc.bien_the in BIEN_THE_GOP_MANG_LUOI:
        return _khung_gop_mang_luoi(nc, k, ten_mt)
    if tk == "sr_ma":
        return _khung_gop(nc, k, ten_mt)
    if tk == "qualitative":
        return _khung_dinh_tinh(nc, k, ten_mt)
    if tk == "rct" and nc.bien_the == "n_of_1" and any((r.get("vai_tro") or "") == "ket_cuc_chinh" for r in dong_mt):
        return _khung_n_cua_1(nc, k, ten_mt, dong_mt)
    if tk == "rct" and nc.bien_the == "crossover" and any((r.get("vai_tro") or "") == "phoi_nhiem" for r in dong_mt):
        return _khung_bat_cheo(nc, k, ten_mt, dong_mt)
    if nc.bien_the == "method_agreement" and any((r.get("vai_tro") or "") == "phep_do_so_sanh" for r in dong_mt):
        return _khung_dong_thuan(nc, k, dong_mt)
    if nc.bien_the == "before_after" and any((r.get("vai_tro") or "") in ("ket_cuc_chinh", "ket_cuc_phu")
                                             for r in dong_mt):
        return _khung_truoc_sau(nc, k, dong_mt)
    if nc.bien_the == "single_arm" and any((r.get("vai_tro") or "") == "ket_cuc_chinh" for r in dong_mt):
        return _khung_mot_nhanh(nc, k, dong_mt)
    if tk == "rct" and any((r.get("vai_tro") or "") == "phoi_nhiem" for r in dong_mt):
        return _khung_rct(nc, k, ten_mt, dong_mt, pts)
    if _la_muc_tieu_pls(nc, dong_mt, pts):
        return _khung_pls(nc, k, ten_mt)
    if _la_phan_tich_lien_quan(muc_tieu, dong_mt) and any((r.get("vai_tro") or "") in ("yeu_to", "phoi_nhiem")
                                                           for r in dong_mt):
        kh = _khung_lien_quan(nc, k, ten_mt, dong_mt, pts)
        chinh = _phan_tich_dau(nc, pts)
        if tk == "cohort" and (KHP.ho(chinh) == "cox" or any(
                (p.get("tham_so") or {}).get("outcome_type") in ("cox", "survival") for p in pts)):
            kh.append(_bieu_do_km(nc, k, "tình trạng phơi nhiễm", [c.split(" (n =")[0] for c in _cot_nhom(
                nc, _bien_nhom(nc), ("Phơi nhiễm", "Không phơi nhiễm"))], chinh))
        return kh
    if not kq:
        kq = [{"bien": "", "khai_niem": ten_mt}]
    return _khung_mo_ta_kq(nc, k, ten_mt, [r for r in kq if r.get("bien")] or kq)


# ─────────────────────── chất lượng đo lường (01/12/2026, TN-HL-09) ───────────────────────
def _ten_thang(nc: NguCanh, ma: str) -> str:
    """Tên thang/lĩnh vực theo khái niệm của ma trận («… lĩnh vực A — khả năng tiếp cận»); không có thì gọi theo phần
    của phiếu (mã một chữ cái) hay theo mã thang — không dùng tên biến nội bộ."""
    for r in nc.ma_tran:
        m = re.search(rf"\blĩnh vực {re.escape(ma)}\b\s*(?:—|–|-)?\s*([^(;]*)", str(r.get("khai_niem") or ""))
        if m:
            return f"Lĩnh vực {ma}" + (f" — {m.group(1).strip()}" if m.group(1).strip() else "")
    return f"Phần {ma} của phiếu" if re.fullmatch(r"[A-Z]", ma) else f"Thang {ma}"


def _khung_do_luong(nc: NguCanh) -> List[Khung]:
    """Bảng độ tin cậy nhất quán nội tại (đặc tả SAP «tin_cay») và chỉ số phù hợp của phân tích nhân tố khẳng định
    (SAP có EFA/CFA) — đúng các thang và hệ số kế hoạch phân tích đã định, không thêm chỉ số SAP không lập."""
    kh: List[Khung] = []
    thang: Dict[str, List[str]] = {}
    omega: set = set()
    cap: set = set()
    for p in nc.tin_cay:
        ch = ((p.get("tham_so") or {}).get("cau_hinh") or {})
        for ma, cau in (ch.get("thang") or {}).items():
            if isinstance(cau, list) and cau:
                thang[str(ma)] = [str(c) for c in cau]
        omega |= {str(x) for x in (ch.get("omega") or [])}
        cap |= {str(x) for x in (ch.get("cap_spearman") or {})}
    if thang:
        cot = ["Thang đo / lĩnh vực", "Số câu", "n", "Cronbach's α (KTC 95%)"]
        if omega:
            cot.append("McDonald's ω (KTC 95%)")
        dong = []
        for ma, cau in thang.items():
            d = [_ten_thang(nc, ma), str(len(cau)), X, f"{X} ({X} – {X})"]
            if omega:
                d.append(f"{X} ({X} – {X})" if ma in omega else "—")
            dong.append(d)
        ghi = ["Ước lượng trên các phiếu được đưa vào phân tích; cách tính khoảng tin cậy và xử lý mã thiếu theo kế "
               "hoạch phân tích thống kê."]
        if cap:
            ghi.append(f"{', '.join(_ten_thang(nc, m) for m in sorted(cap))}: thang hai câu — báo kèm hệ số tương "
                       "quan Spearman giữa hai câu theo kế hoạch phân tích.")
        if omega and any(ma not in omega for ma in thang):
            ghi.append("—: không ước lượng theo kế hoạch phân tích.")
        kh.append(Khung("bang", "Độ tin cậy nhất quán nội tại của các thang đo trong mẫu nghiên cứu", cot, dong,
                        _ghi_chu(cot, dong, ghi)))
    if nc.nhan_to:
        cot = ["Chỉ số phù hợp của mô hình", "Giá trị"]
        dong = [["χ² (bậc tự do)", f"{X} ({X})"], ["CFI", X], ["TLI", X], ["RMSEA", X], ["SRMR", X]]
        kh.append(Khung("bang", "Chỉ số phù hợp của mô hình phân tích nhân tố khẳng định", cot, dong,
                        _ghi_chu(cot, dong, ["Ngưỡng đánh giá mức phù hợp của mô hình theo kế hoạch phân tích thống "
                                             "kê; phân tích nhân tố khám phá và khẳng định thực hiện trên hai nửa mẫu "
                                             "tách biệt như kế hoạch đã định."])))
    return kh


def _la_muc_tieu_pls(nc: NguCanh, dong_mt: List[Dict[str, str]], pts: List[Dict[str, Any]]) -> bool:
    """Mục tiêu trả lời bằng mô hình PLS-SEM đã chốt ở G1 (đặc tả SAP mang `pls_sem`, hoặc ma trận dẫn khối PLS)."""
    if not nc.pls:
        return False
    return any((p.get("tham_so") or {}).get("pls_sem") for p in pts) or \
        any(re.search(r"PLS", str(r.get("phan_tich_sap") or "")) for r in dong_mt)


def _khung_pls(nc: NguCanh, k: int, ten_mt: str) -> List[Khung]:
    """Khung trình bày PLS-SEM theo Hair và cộng sự 2019 (thứ tự SAP đã khoá): mô hình đo lường trước — chỉ báo kết
    quả (tải, α, ρA, ρC, AVE), giá trị phân biệt HTMT, chỉ báo cấu tạo (trọng số, VIF) — rồi mô hình cấu trúc (β kèm KTC
    95% bootstrap, f², VIF; R²)."""
    ct = [c for c in (nc.pls or {}).get("cau_truc") or [] if isinstance(c, dict) and c.get("ma")]
    ten = {str(c["ma"]): _hoa_dau(str(c.get("ten") or c["ma"])) for c in ct}

    def _chi_bao(m: str) -> str:
        b = nc.bien.get(m)
        return _cat_ranh_gioi_ve(b.nhan if b and b.nhan else m)

    kh: List[Khung] = []
    a = [c for c in ct if str(c.get("mode") or "A").upper() == "A"]
    b_ = [c for c in ct if str(c.get("mode") or "").upper() == "B"]
    if a:
        cot = ["Cấu trúc", "Chỉ báo", "Tải (KTC 95%)", "Cronbach α", "ρA", "ρC", "AVE"]
        dong = []
        for c in a:
            for i, m in enumerate(c.get("muc") or []):
                dau = i == 0
                dong.append([ten[str(c["ma"])] if dau else "", _chi_bao(str(m)), f"{X} ({X} – {X})",
                             X if dau else "", X if dau else "", X if dau else "", X if dau else ""])
        kh.append(Khung("bang", f"Mô hình đo lường của các cấu trúc chỉ báo kết quả: tải, độ tin cậy và giá trị hội tụ "
                                f"(Mục tiêu {k})", cot, dong,
                        _ghi_chu(cot, dong, ["ρA, ρC: hệ số tin cậy tổng hợp. Ngưỡng đánh giá theo kế hoạch phân tích "
                                             "thống kê (Hair và cộng sự 2019); khoảng tin cậy theo bootstrap đã "
                                             "định."])))
        if len(a) >= 2:
            cot = ["Cấu trúc"] + [ten[str(c["ma"])] for c in a[:-1]]
            dong = [[ten[str(c["ma"])]] + [f"{X} [{X}]" if j < i else "" for j in range(len(a) - 1)]
                    for i, c in enumerate(a) if i > 0]
            kh.append(Khung("bang", f"Giá trị phân biệt giữa các cấu trúc chỉ báo kết quả theo HTMT (Mục tiêu {k})",
                            cot, dong, _ghi_chu(cot, dong, ["HTMT: tỷ số tương quan dị tính – đơn tính. Mỗi ô: HTMT "
                                                            "[cận trên khoảng tin cậy 90% bootstrap]; ngưỡng theo kế "
                                                            "hoạch phân tích thống kê."])))
    if b_:
        cot = ["Cấu trúc", "Chỉ báo", "Trọng số (KTC 95%)", "Tải", "VIF"]
        dong = [[ten[str(c["ma"])] if i == 0 else "", _chi_bao(str(m)), f"{X} ({X} – {X})", X, X]
                for c in b_ for i, m in enumerate(c.get("muc") or [])]
        kh.append(Khung("bang", f"Mô hình đo lường của các cấu trúc chỉ báo cấu tạo: trọng số và đa cộng tuyến "
                                f"(Mục tiêu {k})", cot, dong,
                        _ghi_chu(cot, dong, ["Đánh giá theo kế hoạch phân tích thống kê (Hair và cộng sự 2019)."])))
    dd = [p for p in (nc.pls or {}).get("duong_dan") or [] if isinstance(p, (list, tuple)) and len(p) == 2]
    if dd:
        # STROBE 16a: ước lượng thô cạnh ước lượng hiệu chỉnh — G6 (cau_noi_r, khối PLS) tính tương quan THÔ giữa điểm
        # hai cấu trúc của mỗi đường dẫn bên cạnh β (đã hiệu chỉnh cho các tiền tố còn lại của cùng cấu trúc nội sinh)
        cot = ["Đường dẫn", "Tương quan thô (r)", "β hiệu chỉnh (KTC 95% bootstrap)", "f²", "VIF"]
        dong = [[f"{ten.get(str(x), x)} → {ten.get(str(y), y)}", X, f"{X} ({X} – {X})", X, X] for x, y in dd]
        noi = list(dict.fromkeys(str(y) for _x, y in dd))
        dong += [[f"R² của {ten.get(y, y)}", "", X, "", ""] for y in noi]
        kh.append(Khung("bang", "Mô hình cấu trúc: hệ số đường dẫn, mức ảnh hưởng và khả năng giải thích "
                                f"(Mục tiêu {k})", cot, dong,
                        _ghi_chu(cot, dong, ["Tương quan thô: tương quan chưa hiệu chỉnh giữa điểm hai cấu trúc; β: "
                                             "hệ số đường dẫn chuẩn hoá, đã hiệu chỉnh cho các cấu trúc tiền tố còn "
                                             "lại của cùng cấu trúc nội sinh; f²: mức ảnh hưởng; R²: tỷ lệ phương sai "
                                             "được giải thích. Không báo giá trị p đơn độc; mô hình giữ đúng như đã "
                                             "định trước."])))
    return kh


def _tach_tien_to_chung(ds: List[str]) -> Tuple[str, List[str]]:
    """Tách phần đầu CHUNG của mọi mô tả (cắt ở dấu « — » cuối cùng trong phần chung) ⇒ (phần chung, phần riêng).
    «Tỷ lệ kết cục chính — được xét nghiệm đủ UACR — nhóm đối tượng: quân nhân» ×n ⇒ («Tỷ lệ … UACR», [«Nhóm đối
    tượng: quân nhân», …]). Dưới 2 dòng hoặc không có phần chung tại « — » ⇒ («», ds) giữ nguyên."""
    if len(ds) < 2:
        return "", list(ds)
    import os.path as _op  # noqa: PLC0415
    chung = _op.commonprefix(list(ds))
    cat = chung.rfind(" — ")
    if cat <= 0:
        return "", list(ds)
    dau = chung[:cat].strip()
    if dau.lower().startswith("tỷ lệ kết cục chính — "):
        dau = "Tỷ lệ " + dau[len("tỷ lệ kết cục chính — "):]
    return dau, [_hoa_dau(x[cat + 3:]) for x in ds]


def _tach_hau_to_chung(ds: List[str]) -> Tuple[str, List[str]]:
    """Phần đuôi CHUNG của mọi dòng, bắt đầu sau « ; » ⇒ (đuôi chung, phần riêng). Dưới 2 dòng hoặc đuôi chung không
    mở bằng «; » ⇒ («», ds)."""
    if len(ds) < 2:
        return "", list(ds)
    import os.path as _op  # noqa: PLC0415
    dao = _op.commonprefix([x[::-1] for x in ds])[::-1]
    cat = dao.find("; ")
    if cat < 0:
        return "", list(ds)
    hau = dao[cat + 2:].strip()
    giu = len(dao) - cat
    rieng = [x[:len(x) - giu].rstrip(" ;") for x in ds]
    if not hau or any(not r for r in rieng):
        return "", list(ds)
    return hau, rieng


def _khung_hieu_nang_theo(nc: NguCanh, pts: Sequence[Dict[str, Any]]) -> List[Khung]:
    """Bảng dự kiến «hiệu năng của cùng mô hình ở từng phân nhóm» (25/12/2026, TRIPOD+AI 2024 mục 23a): mỗi mức của biến
    phân nhóm một dòng — đúng bảng mà G6 và bản thảo in, thay cho hai dòng «nam», «nữ» trong bảng độ nhạy."""
    kh = []
    for c in dict.fromkeys(c for p in pts for c in p["tham_so"]["hieu_nang_theo"]):
        b = nc.bien.get(c)
        muc = [m[1] for m in (b.muc if b and b.muc else [])] or [X]
        cot = [_nhan_bien(nc, c, _khai_niem(nc, c), don_vi=False), "Số người", "Số biến cố", "Thống kê C (KTC 95%)",
               "Độ dốc hiệu chuẩn (KTC 95%)", "Quan sát/kỳ vọng (KTC 95%)", "Điểm Brier"]
        dong = [[m, X, X, *[f"{X} ({X} – {X})"] * 3, X] for m in muc]
        kh.append(Khung("bang", f"Hiệu năng của mô hình dự báo theo {_thuong_dau(cot[0])}", cot, dong,
                        _ghi_chu(cot, dong, ["Cùng một mô hình của phân tích chính, giữ nguyên hệ số, không khớp lại "
                                             "trong phân nhóm; phân nhóm đã định trước trong kế hoạch phân tích."])))
    return kh


def _ten_phan_tich_them(nc: NguCanh) -> str:
    """Tên mục và bảng của các phân tích thêm: chỉ nêu loại có trong kế hoạch phân tích."""
    vai = {p.get("vai") for p in nc.phan_tich}
    return " và ".join(t for v, t in (("nhom_con", "phân tích nhóm nhỏ"), ("do_nhay", "phân tích độ nhạy")) if v in vai)


def _khung_nhom_nho_do_nhay(nc: NguCanh, co_cot_gan: bool = False) -> List[Khung]:
    """Bảng và biểu đồ nhóm nhỏ, độ nhạy. `co_cot_gan`: chương có bảng mô hình mang cột gán đa trị."""
    ngu_canh_nho = nc
    nn = [p for p in nc.phan_tich if p.get("vai") == "nhom_con"]
    dn = [p for p in nc.phan_tich if p.get("vai") == "do_nhay"]
    hn = [p for p in nn if (p.get("tham_so") or {}).get("hieu_nang_theo")]
    nn = [p for p in nn if p not in hn]
    if hn:
        return _khung_hieu_nang_theo(nc, hn) + _khung_nhom_nho_do_nhay(
            replace(nc, phan_tich=[p for p in nc.phan_tich if p not in hn]), co_cot_gan)
    if not nn and not dn:
        return []
    if nc.bien_the in BIEN_THE_BAN_DO:
        # 11/12/2026: phân tích độ nhạy của bản đồ chứng cứ lập lại bảng tần suất trên tập nguồn hẹp hơn — không có ước
        # lượng hiệu ứng để so «cùng chiều / khác chiều», không forest plot
        cot = ["Phân tích", "Loại", "Số nguồn", "Phân bố theo nhóm, n (%)", "So với phân tích chính"]
        dong = [[_ten_phan_tich(_lam_sach_mo_ta(nc, str(p.get("mo_ta") or p.get("id")))),
                 "nhóm nhỏ" if p in nn else "độ nhạy", X, X, f"chênh {X} điểm % ở từng nhóm"] for p in nn + dn]
        return [Khung("bang", "Kết quả phân tích độ nhạy của bản đồ chứng cứ", cot, dong,
                      _ghi_chu(cot, dong, ["Các phân tích đã định trước trong kế hoạch phân tích; mỗi dòng lập lại "
                                           "bảng tần suất trên tập nguồn của phân tích và so tỷ lệ từng nhóm với "
                                           "phân tích chính."]))]
    chinh = KHP.phan_tich_chinh(nc)
    _ten, vt, ref = _thuoc_do(chinh, nc.thiet_ke, nc)
    # 08/12/2026: thử nghiệm một nhánh — phân tích độ nhạy dùng cùng bộ máy `mo_hinh_mot_nhanh` (KTC chính xác
    # Clopper–Pearson 90% hai phía, nhất quán với kiểm định một phía α = 0,05); tiêu đề cứng «KTC 95%» từng trái SAP.
    mot_nhanh = nc.bien_the == "single_arm"
    cot = ["Phân tích", "Loại", "n", "Ước lượng, % (KTC 90%)" if mot_nhanh else "Ước lượng (KTC 95%)",
           "So với phân tích chính"]
    # 20/11/2026: dòng nhóm nhỏ từng lặp nguyên chuỗi «Tỷ lệ kết cục chính — … — <nhóm>» 9 lần (bảng khó đọc, forest
    # cắt 40 ký tự ⇒ 9 nhãn giống hệt). Phần chung đưa lên ghi chú/tên biểu đồ; mỗi dòng chỉ còn tên nhóm.
    mo_ta_nn = [_lam_sach_mo_ta(ngu_canh_nho, str(p.get("mo_ta") or p.get("id"))) for p in nn]
    chung_nn, rieng_nn = _tach_tien_to_chung(mo_ta_nn)
    # 22/11/2026: quy tắc trình bày chung ở CUỐI mọi mô tả nhóm nhỏ («…; nhóm dưới 30 người chỉ báo số đếm», đặc tả
    # BTM) lên ghi chú — trước đó nó lặp ở từng dòng và bị cắt giữa chữ trong nhãn biểu đồ («…nội tiết; nhó»).
    hau_nn, rieng_nn = _tach_hau_to_chung(rieng_nn)
    ty_le = bool(nn) and all("ty_le" in (p.get("tham_so") or {}) or m.lower().startswith("tỷ lệ")
                             for p, m in zip(nn, mo_ta_nn))
    # Cột cuối: ước lượng là TỶ LỆ thì so bằng chênh lệch điểm phần trăm — «cùng chiều / khác chiều» chỉ có nghĩa với
    # tỷ số/hiệu số (soát 20/11/2026: Bảng 5.6 BTM ghi «cùng chiều» cho tỷ lệ từng nhóm).
    def _la_ty_le(p: Dict[str, Any], mo_ta: str) -> bool:
        ts_p = p.get("tham_so") or {}
        if "ty_le" in ts_p or ts_p.get("loai_dac_thu") == "mot_nhanh":  # một nhánh: ước lượng là TỶ LỆ đáp ứng
            return True
        if ts_p.get("outcome_type") or ts_p.get("outcome"):
            return False
        return bool(re.match(r"(?:tỷ lệ|kết cục chính|phụ\s*\d)", mo_ta.strip(), re.I)) or \
            bool(re.match(r"ĐN\d+\s*—\s*(?:kết cục chính|phụ\s*\d)", mo_ta.strip(), re.I))

    so_ty_le, so_ty_so = f"chênh {X} điểm %", "cùng chiều / khác chiều"
    dong_thuan = nc.bien_the == "method_agreement"
    if dong_thuan:  # 06/12/2026 (M5): mỗi phân tích phụ ước lượng lại độ chệch và giới hạn đồng thuận — không có tỷ số
        cot = ["Phân tích", "Loại", "n", "Độ chệch A − B (KTC 95%)", "Giới hạn đồng thuận 95%"]
        ty_le = False
        so_ty_so = f"{X} đến {X}"
    mo_ta_dn = [_lam_sach_mo_ta(ngu_canh_nho, str(p.get("mo_ta") or p.get("id"))) for p in dn]
    o_ul = [f"{X} ({X} – {X})"]
    # 27/12/2026: mọi phân tích cùng một họ thì cột ghi đúng ước lượng của họ (thay đổi mức và độ dốc, β theo IVW, số
    # mục đồng thuận…) và đúng đơn vị đếm; cột chung «Ước lượng» không cho biết sẽ điền số nào
    theo_ho = KHP.cot_uoc_luong(nc, nn + dn) if not (dong_thuan or mot_nhanh) else None
    if theo_ho:
        cot = ["Phân tích", "Loại", theo_ho[0], *theo_ho[1], "So với phân tích chính"]
        ty_le, so_ty_so = False, theo_ho[2]
        o_ul = [f"{X} ({X} – {X})" if "KTC" in c else X for c in theo_ho[1]]
    dong = [[_ten_phan_tich(r), "nhóm nhỏ", X, *o_ul,
             so_ty_le if not (dong_thuan or theo_ho) and (ty_le or _la_ty_le(p, m)) else so_ty_so]
            for r, p, m in zip(rieng_nn, nn, mo_ta_nn)] + [
        [_ten_phan_tich(m), "độ nhạy", X, *o_ul,
         so_ty_le if not (dong_thuan or theo_ho) and _la_ty_le(p, m) else so_ty_so]
        for p, m in zip(dn, mo_ta_dn)]
    # KHÔNG tự khẳng định «kèm kiểm định tương tác»: câu cứng đó từng mâu thuẫn SAP của cả BTM («mô tả, không kiểm định
    # tương tác») lẫn C1a («không có số hạng tương tác định trước») — phản biện máy BTM 20/11/2026. Cách kiểm định nhóm
    # nhỏ (nếu có) do SAP quy định, bảng chỉ nói phần chung đúng cho mọi SAP.
    ghi = ["Các phân tích đã định trước trong kế hoạch phân tích"
           + ("; phân tích nhóm nhỏ chỉ mang tính thăm dò." if rieng_nn else ".")]
    if dong_thuan:
        ghi.append("Mỗi dòng ước lượng lại độ chệch (hiệu trung bình A − B) kèm KTC 95% và hai giới hạn đồng thuận 95% "
                   "trên người thuộc nhóm hoặc thoả điều kiện của phân tích, đối chiếu với phân tích chính.")
    if mot_nhanh:
        ghi.append("Ước lượng là tỷ lệ đáp ứng kèm KTC chính xác Clopper–Pearson 90% hai phía (nhất quán với kiểm định "
                   "một phía α = 0,05) tính như một giai đoạn trên người thoả điều kiện của phân tích — không suy luận "
                   "theo thứ tự giai đoạn vì số người khác cỡ mẫu thiết kế.")
    cot_cuoi = {d[-1] for d in dong}
    if so_ty_le in cot_cuoi:
        ghi.append("Cột cuối: với tỷ lệ ghi chênh lệch (điểm phần trăm) so với ước lượng của phân tích chính"
                   + ("; với tỷ số ghi cùng chiều hay khác chiều với mô hình chính." if so_ty_so in cot_cuoi else "."))
    if chung_nn:
        ghi.append(f"Các dòng nhóm nhỏ: {_thuong_dau(chung_nn)} trong từng nhóm" + (f"; {hau_nn}." if hau_nn else "."))
    elif hau_nn:
        ghi.append(f"Các dòng nhóm nhỏ: {hau_nn}.")
    if co_cot_gan:  # 27/12/2026: câu này từng trỏ tới cột không có ở thử nghiệm ngẫu nhiên và các họ có bảng riêng
        ghi.append("Phân tích trên ca đủ dữ liệu so với gán đa trị (dữ liệu thiếu) trình bày ở cột cuối bảng mô hình "
                   "đa biến.")
    kh = [Khung("bang", f"Kết quả {_ten_phan_tich_them(nc)}", cot, dong, _ghi_chu(cot, dong, ghi))]
    if len(nn) >= 2:
        # Ước lượng của nhóm nhỏ là TỶ LỆ ⇒ trục 0–100%, không đường «không hiệu ứng» ở 1 (trước 20/11/2026 vẽ thang log
        # 0,25–4 với đường dọc tại 1 — đúng cho tỷ số, sai cho tỷ lệ).
        ten_bd = ("Độ chệch giữa hai phương pháp đo theo nhóm nhỏ kèm KTC 95%" if dong_thuan else
                  f"{_hoa_dau(chung_nn)} theo nhóm nhỏ kèm KTC 95%" if ty_le and chung_nn else
                  "Tỷ lệ theo nhóm nhỏ kèm KTC 95%" if ty_le else
                  f"{theo_ho[1][0].replace(' (KTC 95%)', '')} theo nhóm nhỏ kèm KTC 95%" if theo_ho else
                  "Ước lượng theo nhóm nhỏ kèm KTC 95%")
        kh.append(Khung("bieu_do", ten_bd,
                        dac_ta={"kieu": "forest", "nhan": rieng_nn[:12] + ["Chung"],
                                # 28/12/2026: mã và nhãn của MỌI nhóm nhỏ, để bước vẽ kết quả G6 điền số thật
                                "ma": [str(p.get("id")) for p in nn], "nhan_du": rieng_nn,
                                "ref": 0.0 if dong_thuan else None if ty_le else (ref if chinh else None),
                                "truc_x": ("Độ chệch A − B (KTC 95%)" if dong_thuan else
                                           "Tỷ lệ (%) và KTC 95%" if ty_le else
                                           theo_ho[1][0] if theo_ho else "Ước lượng (KTC 95%)"),
                                "log": (not dong_thuan) and (not ty_le) and bool(chinh) and ref == 1.0,
                                "phan_tram": ty_le},
                        ghi_chu=["Đường dọc tại 0 là không chênh lệch giữa hai phương pháp đo; mỗi hàng là độ chệch "
                                 "của một nhóm nhỏ đã định trước, hàng “Chung” là độ chệch trên toàn mẫu."
                                 if dong_thuan else
                                 "Mỗi hàng là một nhóm nhỏ đã định trước; hàng “Chung” là tỷ lệ trên toàn mẫu."
                                 if ty_le else
                                 "Đường dọc là ước lượng không hiệu ứng; mỗi hàng là một nhóm nhỏ đã định trước."]))
    return kh


def _ten_ton_hai(nc: NguCanh, r: Dict[str, str]) -> str:
    """Tên biến cố ở bảng an toàn, bỏ vai «(tổn hại)» của ma trận: vai đó làm hàng mặc định cùng nghĩa in lặp
    (27/12/2026)."""
    return re.sub(r"\s*\((?:tổn hại|tác hại)\)", "", _nhan_bien(nc, r["bien"].strip(), r.get("khai_niem") or ""),
                  flags=re.I)


def _khung_an_toan(nc: NguCanh) -> List[Khung]:
    if nc.bien_the == "single_arm":
        # 08/12/2026 (TREND 2004 mục 19; lượt trọn vòng mn5): thử nghiệm can thiệp một nhánh vẫn báo biến cố bất lợi —
        # một cột toàn bộ người tham gia; biến vai «ton_hai» của ma trận trước, hàng mặc định không lặp tên đã khai.
        bc = [r for r in nc.ma_tran if (r.get("vai_tro") or "") == "ton_hai"]
        dong = [[_ten_ton_hai(nc, r), f"{X} ({X})", X] for r in bc]
        da_co = {d[0].casefold() for d in dong}
        dong += [[t, f"{X} ({X})", X] for t in ("Có ít nhất một biến cố bất lợi", "Biến cố bất lợi nghiêm trọng",
                                                 "Ngừng can thiệp do biến cố bất lợi") if t.casefold() not in da_co]
        cot = ["Biến cố", "Số người có biến cố, n (%)", "Số biến cố"]
        return [Khung("bang", "Biến cố bất lợi trong thời gian theo dõi", cot, dong,
                      _ghi_chu(cot, dong, ["Mẫu số là mọi người đã tuyển; mỗi người được tính một lần cho mỗi loại "
                                           "biến cố ở cột số người; định nghĩa và phân độ mức nặng theo mục theo dõi "
                                           "an toàn của đề cương."]))]
    if nc.thiet_ke != "rct":
        return []
    if nc.bien_the == "crossover":
        # 04/12/2026 — CONSORT bắt chéo 2019 mục 19: tác hại quy về ĐIỀU KIỆN đang nhận và GIAI ĐOẠN xảy ra, kể cả rửa
        # thải. Bảng theo trình tự phân bổ (khuôn song song) trộn biến cố của cả hai điều kiện trong mỗi cột.
        cot = ["Biến cố", "Điều kiện can thiệp: n (%)", "Điều kiện chứng: n (%)", "Thời gian rửa thải: n (%)"]
        dong = [[t, f"{X} ({X})", f"{X} ({X})", f"{X} ({X})"] for t in
                ("Có ít nhất một biến cố bất lợi", "Biến cố bất lợi nghiêm trọng",
                 "Ngừng can thiệp do biến cố bất lợi")]
        return [Khung("bang", "Biến cố bất lợi theo điều kiện can thiệp và giai đoạn", cot, dong,
                      _ghi_chu(cot, dong, ["Mỗi biến cố được quy về điều kiện đang nhận và giai đoạn xảy ra; biến cố "
                                           "trong thời gian rửa thải trình bày ở cột riêng. Mẫu số của mỗi cột là số "
                                           "người có theo dõi trong điều kiện hoặc giai đoạn đó; mỗi người được tính "
                                           "một lần cho mỗi loại biến cố trong mỗi cột."]))]
    if nc.bien_the == "n_of_1":
        # 11/12/2026 (YC-06, CENT 2015 mục 19): tác hại theo TỪNG điều kiện — mỗi người nhận cả hai điều kiện qua các
        # chu kỳ; không có thời gian rửa thải riêng ⇒ không có cột rửa thải của khuôn bắt chéo
        cot = ["Biến cố", "Điều kiện can thiệp: n (%)", "Điều kiện chứng: n (%)"]
        dong = [[t, f"{X} ({X})", f"{X} ({X})"] for t in
                ("Có ít nhất một biến cố bất lợi", "Biến cố bất lợi nghiêm trọng",
                 "Ngừng can thiệp do biến cố bất lợi")]
        return [Khung("bang", "Biến cố bất lợi theo từng điều kiện can thiệp", cot, dong,
                      _ghi_chu(cot, dong, ["Mỗi biến cố được quy về điều kiện đang nhận, chu kỳ và giai đoạn xảy ra. "
                                           "Mẫu số của mỗi cột là số người có theo dõi trong điều kiện đó; mỗi người "
                                           "được tính một lần cho mỗi loại biến cố trong mỗi cột."]))]
    if nc.bien_the == "factorial_rct":
        # 17/12/2026 (loại 13/23 — giả lập trọn vòng rct_giai_thua): CONSORT giai thừa 2023 mục 19 đòi tác hại theo
        # TỪNG so sánh chính và mục 18b theo TỪNG nhóm điều trị. Khuôn song song lấy hai cột của MỘT biến nhóm (yếu tố
        # A) ⇒ bảng im lặng bỏ mất yếu tố B. Cột theo bốn nhóm điều trị: mỗi so sánh chính cộng được từ hai cặp cột.
        pn = [re.sub(r"\s*\(yếu tố [AB]\)", "", str(r.get("khai_niem") or r.get("bien") or "")).strip()
              for r in nc.ma_tran if (r.get("vai_tro") or "") == "phoi_nhiem"][:2]
        ten_a, ten_b = (pn + ["yếu tố A", "yếu tố B"])[0], (pn + ["yếu tố A", "yếu tố B"])[1]
        bc = [r for r in nc.ma_tran if (r.get("vai_tro") or "") == "ton_hai"]
        nhom4 = ("Chứng kép", "Chỉ A", "Chỉ B", "A + B")
        dong = [[_ten_ton_hai(nc, r), *[f"{X} ({X})"] * 4] for r in bc]
        da_co = {d[0].casefold() for d in dong}
        dong += [[t, *[f"{X} ({X})"] * 4] for t in _hang_ton_hai_mac_dinh(nc) if t.casefold() not in da_co]
        cot = ["Biến cố"] + [f"{g}: n (%)" for g in nhom4]
        return [Khung("bang", "Biến cố bất lợi theo bốn nhóm điều trị", cot, dong,
                      _ghi_chu(cot, dong, [f"Biến cố bất lợi được báo theo từng so sánh chính — yếu tố A ({ten_a}): "
                                           "cột «Chỉ A» và «A + B» so với «Chứng kép» và «Chỉ B»; yếu tố B "
                                           f"({ten_b}): cột «Chỉ B» và «A + B» so với «Chứng kép» và «Chỉ A» — và "
                                           "theo từng nhóm điều trị (CONSORT giai thừa 2023 mục 18b, 19). Mỗi người "
                                           "được tính một lần cho mỗi loại biến cố; phân độ mức nặng theo định nghĩa ở "
                                           "mục an toàn."]))]
    nhom = [c.split(" (n =")[0] for c in _cot_nhom(nc, _bien_nhom(nc), ("Nhóm can thiệp", "Nhóm chứng"))[:2]]
    # 05/12/2026: biến vai «ton_hai» của ma trận (SAP §15) là nguồn chính của bảng tác hại; dò khái niệm theo từ khoá
    # chỉ còn cho ma trận cũ chưa có vai này. Hàng mặc định trùng tên với một biến đã khai thì không lặp lại.
    bc = [r for r in nc.ma_tran if (r.get("vai_tro") or "") == "ton_hai"
          or re.search(r"biến cố|an toàn|tác dụng", str(r.get("khai_niem") or ""), re.I)]
    dong = [[_ten_ton_hai(nc, r), f"{X} ({X})", f"{X} ({X})"] for r in bc]
    da_co = {d[0].casefold() for d in dong}
    # 30/12/2026: chỉ in hàng «ngừng can thiệp» và lời «phân độ mức nặng» khi phiếu có trường ghi điều đó
    dong += [[t, f"{X} ({X})", f"{X} ({X})"] for t in _hang_ton_hai_mac_dinh(nc) if t.casefold() not in da_co]
    cot = ["Biến cố"] + [f"{g}: n (%)" for g in nhom]
    return [Khung("bang", "Biến cố bất lợi theo nhóm phân bổ", cot, dong,
                  _ghi_chu(cot, dong, ["Mỗi người được tính một lần cho mỗi loại biến cố" + (
                      "; phân độ mức nặng theo định nghĩa ở mục an toàn." if _phieu_co(nc, r"mức độ nặng|phân độ|"
                                                                                           r"độ nặng") else ".")]))]


def _phieu_co(nc: NguCanh, mau: str) -> bool:
    return any(re.search(mau, b.nhan, re.I) for b in nc.bien.values())


def _hang_ton_hai_mac_dinh(nc: NguCanh) -> Tuple[str, ...]:
    """Biến cố nghiêm trọng luôn phải báo (CONSORT 2025 mục 27). «Ngừng can thiệp do biến cố bất lợi» chỉ báo được khi
    phiếu ghi lý do ngừng; từ điển biến chưa có (đề tài mới lập đề cương) thì giữ hàng để nhóm nghiên cứu cân nhắc."""
    if not nc.bien or _phieu_co(nc, r"(?:ngừng|ngưng|dừng) (?:can thiệp|thuốc|điều trị|tham gia|nghiên cứu)"):
        return ("Biến cố bất lợi nghiêm trọng", "Ngừng can thiệp do biến cố bất lợi")
    return ("Biến cố bất lợi nghiêm trọng",)


def dung_khung(nc: NguCanh) -> List[Muc]:
    """Các mục của chương «Dự kiến kết quả» theo thiết kế và theo TỪNG mục tiêu."""
    tieu_de_1 = {"sr_ma": "Đặc điểm các nghiên cứu được đưa vào tổng quan",
                 "qualitative": "Đặc điểm người tham gia nghiên cứu"}.get(nc.thiet_ke, "Đặc điểm đối tượng nghiên cứu")
    if nc.thiet_ke == "sr_ma" and nc.bien_the in BIEN_THE_BAN_DO:
        tieu_de_1 = "Đặc điểm các nguồn bằng chứng được đưa vào tổng quan"
    mot_ca = nc.bien_the == "case_report"  # một người bệnh: không có mẫu để vẽ sơ đồ chọn đối tượng (CARE 2013)
    tieu_de_1 = "Thông tin của người bệnh" if mot_ca else tieu_de_1
    muc = [Muc(tieu_de_1, [x for x in (None if mot_ca else _so_do(nc), _bang_dac_diem(nc), _bang_nguoi_do(nc),
                                       _bang_bien_co(nc))
                           if x is not None])]
    dl = _khung_do_luong(nc)
    if dl:
        muc.append(Muc("Đặc tính đo lường của bộ câu hỏi trong mẫu nghiên cứu", dl))
    for k, mt in enumerate(nc.muc_tieu or ["Kết quả nghiên cứu"], 1):
        muc.append(Muc(f"Kết quả theo mục tiêu {k}: {_ten_muc_tieu_ngan(mt)}", _khung_muc_tieu(nc, k, mt), k))
    bs = KHP.khung_bo_sung(nc)
    if bs:
        muc.append(Muc("Phân tích bổ sung", bs))
    nd = _khung_nhom_nho_do_nhay(nc, any("gán đa trị" in c for m in muc for kh in m.khung for c in kh.cot))
    if nd:
        muc.append(Muc(_hoa_dau(_ten_phan_tich_them(nc)), nd))
    at = _khung_an_toan(nc)
    if at:
        muc.append(Muc("An toàn của can thiệp", at))
    return muc


# ─────────────────────────────── xuất Markdown ───────────────────────────────
GIOI_THIEU = (
    "Kết quả được trình bày theo thứ tự đặc điểm đối tượng nghiên cứu, rồi lần lượt theo từng mục tiêu nghiên cứu. Các "
    "bảng, hình và biểu đồ dưới đây là khung trình bày đã xác định trước theo kế hoạch phân tích; số liệu được "
    "điền sau "
    "khi phân tích. Quy ước trình bày: biến định lượng mô tả bằng trung bình ± độ lệch chuẩn khi phân phối gần chuẩn, "
    "ngược lại bằng trung vị [khoảng tứ phân vị]; biến định tính bằng tần số và tỷ lệ phần trăm, ghi rõ mẫu số "
    "khi khác "
    "cỡ mẫu chung; tỷ lệ và các ước lượng hiệu ứng kèm khoảng tin cậy 95%; giá trị p ghi ba chữ số thập phân "
    "(p < 0,001 khi nhỏ hơn). Tên bảng đặt phía trên bảng, tên hình và biểu đồ đặt phía dưới; chữ viết tắt được giải "
    "thích ngay dưới mỗi bảng."
)


#: báo cáo ca (CARE 2013): một người bệnh, không có mẫu để tính trung bình, tỷ lệ hay khoảng tin cậy
GIOI_THIEU_CA = (
    "Kết quả được trình bày theo dòng thời gian của ca bệnh. Các bảng và biểu đồ dưới đây là khung trình bày đã xác "
    "định trước theo kế hoạch phân tích; giá trị đo được điền sau khi trích hồ sơ. Vì chỉ có một người bệnh, mỗi ô là "
    "một giá trị đo thật ở đúng mốc của nó; không tính trung bình, tỷ lệ, khoảng tin cậy và không kiểm định. Tên bảng "
    "đặt phía trên bảng, tên biểu đồ đặt phía dưới."
)


def gioi_thieu(nc: NguCanh) -> str:
    """Đoạn mở đầu của chương dự kiến kết quả."""
    return GIOI_THIEU_CA if nc.bien_the == "case_report" else GIOI_THIEU


def _hang(o: Sequence[str]) -> str:
    return "| " + " | ".join(str(x).replace("|", "/") if str(x) != "" else " " for x in o) + " |"


def ve_chuong(muc: List[Muc], chuong: int = 5, out_dir: Optional[Path] = None, ve_anh: bool = True,
              them_cuoi: Optional[List[str]] = None, mo_dau: str = GIOI_THIEU) -> Tuple[List[str], List[str]]:
    """→ (dòng Markdown của chương, danh sách lỗi vẽ hình). Ảnh ghi vào `<out_dir>/bieu-bang/`; không vẽ được ⇒ hình
    vẫn có tên và mô tả, lỗi trả về để nơi gọi báo (không im lặng)."""
    dong = [f"# {chuong}. DỰ KIẾN KẾT QUẢ", "", mo_dau, ""]
    dem = {"bang": 0, "hinh": 0, "bieu_do": 0}
    nhan_loai = {"bang": "Bảng", "hinh": "Hình", "bieu_do": "Biểu đồ"}
    loi_ve: List[str] = []
    thu_muc = (Path(out_dir) / THU_MUC_HINH) if out_dir else None
    for i, m in enumerate(muc, 1):
        dong += [f"## {chuong}.{i}. {m.tieu_de}", ""]
        for kh in m.khung:
            dem[kh.loai] += 1
            so = f"{chuong}.{dem[kh.loai]}"
            tieu = f"**{nhan_loai[kh.loai]} {so}. {kh.ten}**"
            if kh.loai == "bang":
                dong += [tieu, "", _hang(kh.cot), _hang(["---"] * len(kh.cot))]
                dong += [_hang(d + [""] * (len(kh.cot) - len(d))) for d in kh.dong]
                dong.append("")
                if kh.ghi_chu:
                    dong += ["*Ghi chú:* " + " ".join(kh.ghi_chu), ""]
            else:
                ten_tep = f"{'hinh' if kh.loai == 'hinh' else 'bieu-do'}-{so.replace('.', '-')}.png"
                ve_duoc = False
                if ve_anh and thu_muc is not None:
                    try:
                        ve_hinh(kh, thu_muc / ten_tep)
                        ve_duoc = True
                    except Exception as e:  # noqa: BLE001 — thiếu matplotlib/font: báo, không sập cả chương
                        loi_ve.append(f"{nhan_loai[kh.loai]} {so}: {type(e).__name__}: {str(e)[:120]}")
                if ve_duoc:
                    dong += [f"![{nhan_loai[kh.loai]} {so}]({THU_MUC_HINH}/{ten_tep})", ""]
                else:
                    dong += [f"*Mô tả {nhan_loai[kh.loai].lower()}:* {_mo_ta_hinh(kh)}", ""]
                dong += [tieu, ""]
                if kh.ghi_chu:
                    dong += ["*Ghi chú:* " + " ".join(kh.ghi_chu), ""]
    if them_cuoi:
        dong += them_cuoi
    return dong, loi_ve


def _mo_ta_hinh(kh: Khung) -> str:
    d = kh.dac_ta
    kieu = d.get("kieu")
    if kieu == "so_do":
        # 27/12/2026: khuôn hai nhánh không có trục chung (bệnh–chứng) từng in «sơ đồ các bước .»
        cac = [" → ".join(b[0].split("\n")[0] for b in d.get("buoc", []))]
        cac += [" → ".join(x.split("\n")[0] for x in nh) for nh in d.get("tach", [])]
        return "sơ đồ các bước " + "; ".join(x for x in cac if x) + "."
    if d.get("mo_ta"):
        return str(d["mo_ta"])
    return {"cot_ktc": "biểu đồ cột, mỗi cột một nhóm/chỉ số, thanh sai số là KTC 95%.",
            "forest": "forest plot, mỗi hàng một yếu tố, điểm và đoạn KTC 95%, đường dọc không hiệu ứng.",
            "roc": "đường cong ROC, trục tung độ nhạy, trục hoành 1 − độ đặc hiệu.",
            "hieu_chuan": "biểu đồ hiệu chuẩn, trục hoành nguy cơ dự báo, trục tung nguy cơ quan sát.",
            "km": "đường cong Kaplan–Meier theo nhóm, kèm số người còn nguy cơ.",
            "pheu": "funnel plot, trục hoành hiệu ứng, trục tung sai số chuẩn.",
            "so_do_chu_de": "sơ đồ chủ đề chính và chủ đề phụ.",
            "mang_luoi": ("đồ thị mạng lưới, mỗi nút một can thiệp, cỡ nút theo số người, độ dày cạnh theo số thử "
                          "nghiệm so sánh trực tiếp."),
            "bland_altman": ("biểu đồ Bland–Altman, trục hoành trung bình hai phép đo, trục tung hiệu hai phép đo; "
                             "đường độ chệch, giới hạn đồng thuận 95% và ngưỡng chấp nhận lâm sàng.")
            }.get(kieu, "biểu đồ.")


# ─────────────────────────────── vẽ hình ───────────────────────────────
def _plt():
    import logging  # noqa: PLC0415

    # 19/11/2026 (CI Ubuntu): lần đầu dựng bộ nhớ đệm phông, matplotlib ghi log INFO («generated new fontManager»…) qua
    # cấu hình logging của app — các dòng này rơi SAU khối JSON của bộ sinh đề cương ⇒ bộ giả lập đọc hỏng kết quả.
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    # danh sách họ (không phải một họ chung) ⇒ glyph Times thiếu lấy từ DejaVu Serif (cùng lẽ bieu_do_chung, 10/12/2026)
    plt.rcParams.update({"font.family": ["serif", "DejaVu Serif"],
                         "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
                         "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "svg.hashsalt": "khung-bieu-bang", "pdf.fonttype": 42})
    return plt


def _vi_tri_hang_forest(nhan: Sequence[str]) -> Tuple[List[float], float]:
    """(toạ độ dọc từng hàng, tổng chiều cao theo đơn vị hàng 0,38 inch) của forest, hàng trên cùng trước. 22/11/2026:
    nhãn ngắt từ ba dòng trở lên (kịch bản độ nhạy) được hàng cao hơn để chữ không chồng hàng kề; nhãn một–hai dòng giữ
    đúng một đơn vị như trước nên ảnh cũ vẽ lại không đổi."""
    cao = [max(1.0, (0.16 * (x.count("\n") + 1) + 0.06) / 0.38) for x in nhan]
    tong = sum(cao)
    y, dinh = [], tong
    for c in cao:
        y.append(dinh - c / 2 - 0.5)
        dinh -= c
    return y, tong


def _pham_vi_forest_log(du_lieu: Dict[str, Any]) -> Tuple[float, float, List[float]]:
    """(mép trái, mép phải, vạch chia) của trục tỷ số thang log. Mặc định 0,2–5, thu về 0,5–2 khi mọi khoảng nằm gọn
    trong đó; mọi điểm ước lượng phải nằm trong trục, còn khoảng tin cậy thì nới tới 0,1–10, quá nữa vẽ mũi tên (một
    khoảng rất dài không ép các hàng khác lại)."""
    diem = [v for v in du_lieu.get("uoc_luong") or [] if v and v > 0]
    khoang = [v for k in ("duoi", "tren") for v in du_lieu.get(k) or [] if v and v > 0]
    bac = [(0.2, 5, [0.25, 0.5, 1, 2, 4]), (0.1, 10, [0.1, 0.25, 0.5, 1, 2, 4, 10]),
           (0.01, 100, [0.01, 0.1, 1, 10, 100]), (0.0001, 10000, [0.0001, 0.01, 1, 100, 10000])]
    if diem and all(0.5 <= v <= 2 for v in diem + khoang):  # 26/12/2026: khoảng hẹp trên trục 0,2–5 dồn vào một chỗ
        return 0.5, 2, [0.5, 0.7, 1, 1.4, 2]
    if all(bac[0][0] <= v <= bac[0][1] for v in diem + khoang):
        return bac[0]
    return next((b for b in bac[1:] if all(b[0] < v < b[1] for v in diem)), bac[-1])


def _truc_so_viet(ax, truc: str) -> None:
    """Nhãn vạch trục dấu phẩy thập phân (K11) — dùng lại `bieu_do_chung.dinh_dang_truc` của bảy họ biểu đồ G6.
    22/11/2026: trục tung Biểu đồ 3.1 C1a in «0.2», «0.4»."""
    import bieu_do_chung as BC  # noqa: PLC0415

    BC.dinh_dang_truc(ax, "vi", truc)


def _ngat(s: str, rong: int = 34) -> str:
    import textwrap  # noqa: PLC0415

    import bieu_do_chung as BDC  # noqa: PLC0415

    # «(n = …)» luôn đứng liền một dòng (20/11/2026: ô «Thiếu dữ liệu kết cục chính (n =» / «…)» bị tách đôi).
    s = re.sub(r"\(n = ([^()]*)\)", lambda m: "(n = " + m.group(1).replace(" ", " ") + ")", str(s))
    return "\n".join(textwrap.fill(d, rong, break_on_hyphens=False) if d else d for d in BDC.giu_lien(s).split("\n"))


def ve_hinh(kh: Khung, dich: Path, du_lieu: Optional[Dict[str, Any]] = None) -> Path:
    """Vẽ một hình/biểu đồ ra PNG 300 dpi. `du_lieu` (tuỳ chọn, dùng ở G6) mang số thật: {"uoc_luong": [...],
    "duoi": [...], "tren": [...]} — vắng thì vẽ KHUNG (trục, nhãn, đường tham chiếu, chú giải), không vẽ số."""
    plt = _plt()
    d = kh.dac_ta
    kieu = d.get("kieu")
    dich = Path(dich)
    dich.parent.mkdir(parents=True, exist_ok=True)
    if kieu == "so_do":
        fig = _ve_so_do(plt, d.get("buoc") or [], d.get("tach") or [])
    elif kieu == "cot_ktc":
        nhan = [_ngat(x, 18) for x in (d.get("nhan") or ["Nhóm 1", "Nhóm 2"])]
        fig, ax = plt.subplots(figsize=(max(4.5, 1.1 * len(nhan) + 2), 3.6))
        x = list(range(len(nhan)))
        if du_lieu and du_lieu.get("uoc_luong"):
            u, lo, hi = du_lieu["uoc_luong"], du_lieu.get("duoi") or [], du_lieu.get("tren") or []
            ax.bar(x, u, color="#9aa7b5", edgecolor="#333333", width=0.6)
            if lo and hi:
                ax.errorbar(x, u, yerr=[[a - b for a, b in zip(u, lo)], [c - a for a, c in zip(u, hi)]], fmt="none",
                            ecolor="#222222", capsize=4, lw=1)
            ax.set_ylim(0, max(100 if "%" in d.get("truc_y", "") else 0, max(hi or u) * 1.15))
        else:
            ax.set_ylim(0, 100 if "%" in d.get("truc_y", "") else (d.get("y_max") or 1))
            ax.bar(x, [0] * len(x), width=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(nhan, fontsize=8)
        ax.set_ylabel(d.get("truc_y") or "")
        _truc_so_viet(ax, "y")
        if d.get("an_vach") and not du_lieu:  # chưa biết thang của kết cục: không in vạch 0–1 giả
            ax.set_yticks([])
        if d.get("truc_x"):
            ax.set_xlabel(d["truc_x"])
        ax.yaxis.grid(True, color="#dddddd", lw=0.6)
        ax.set_axisbelow(True)
    elif kieu == "forest":
        nhan = [_ngat(x, 40) for x in (d.get("nhan") or ["Yếu tố 1", "Yếu tố 2"])]
        y, tong = _vi_tri_hang_forest(nhan)
        fig, ax = plt.subplots(figsize=(6.2, max(2.4, 0.38 * tong + 1.2)))
        ref = d.get("ref")
        log = bool(d.get("log"))
        if du_lieu and du_lieu.get("uoc_luong"):
            u, lo, hi = du_lieu["uoc_luong"], du_lieu.get("duoi") or [], du_lieu.get("tren") or []
            for yi, a, b, c in zip(y, u, lo or u, hi or u):
                ax.plot([b, c], [yi, yi], color="#222222", lw=1)
                ax.plot([a], [yi], marker="s", color="#222222", ms=5)
        if log:
            from matplotlib.ticker import FixedLocator, NullLocator  # noqa: PLC0415

            ax.set_xscale("log")
            trai, phai, vach = _pham_vi_forest_log(du_lieu or {})
            ax.set_xlim(trai, phai)
            for yi, b, c in zip(y, (du_lieu or {}).get("duoi") or [], (du_lieu or {}).get("tren") or []):
                # khoảng vượt mép trục: mũi tên cho biết còn kéo dài (trước 24/12/2026 bị cắt cụt không dấu hiệu)
                for vuot, x0, dau in ((b < trai, trai, "<"), (c > phai, phai, ">")):
                    if vuot:
                        ax.plot([x0], [yi], marker=dau, color="#222222", ms=6, clip_on=False)
            ax.xaxis.set_major_locator(FixedLocator(vach))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_xticklabels([str(v).replace(".", ",") for v in vach])
        elif d.get("phan_tram"):
            ax.set_xlim(0, 100)
            ax.set_xticks(list(range(0, 101, 20)))
        elif ref is not None:
            ax.set_xlim(ref - 1, ref + 1)
        if not log:
            _truc_so_viet(ax, "x")
        if ref is not None:
            ax.axvline(ref, color="#555555", lw=0.8, ls="--")
        ax.set_yticks(y)
        ax.set_yticklabels(nhan, fontsize=8)
        ax.set_ylim(-0.8, tong - 0.2)
        ax.set_xlabel(d.get("truc_x") or "")
    elif kieu in ("roc", "hieu_chuan"):
        fig, ax = plt.subplots(figsize=(4.2, 4.2))
        ax.plot([0, 1], [0, 1], color="#777777", lw=0.8, ls="--")
        if du_lieu and du_lieu.get("x"):
            ax.plot(du_lieu["x"], du_lieu["y"], color="#222222", lw=1.2)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        if kieu == "roc":
            ax.set_xlabel("1 − Độ đặc hiệu")
            ax.set_ylabel("Độ nhạy")
        else:
            ax.set_xlabel("Nguy cơ dự báo")
            ax.set_ylabel("Nguy cơ quan sát")
    elif kieu == "km":
        fig, ax = plt.subplots(figsize=(5.6, 3.8))
        for i, nh in enumerate(d.get("nhan") or ["Nhóm 1", "Nhóm 2"]):
            ax.plot([], [], color=("#222222", "#888888", "#444444", "#aaaaaa")[i % 4],
                    ls=("-", "--", "-.", ":")[i % 4], label=nh)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.set_xticks([])  # khung chưa có số liệu: độ dài theo dõi chưa biết, không in vạch 0–1 giả
        ax.set_xlabel(d.get("truc_x") or "Thời gian theo dõi")
        ax.set_ylabel("Xác suất chưa xảy ra biến cố")
        _truc_so_viet(ax, "y")
        ax.legend(frameon=False, fontsize=8)
    elif kieu == "khung_truc":
        fig = _ve_khung_truc(plt, d)
    elif kieu == "pheu":
        fig, ax = plt.subplots(figsize=(4.4, 3.8))
        ax.axvline(1, color="#555555", lw=0.8, ls="--")
        from matplotlib.ticker import FixedLocator, NullLocator  # noqa: PLC0415

        ax.set_xscale("log")
        ax.set_xlim(0.2, 5)
        ax.xaxis.set_major_locator(FixedLocator([0.25, 0.5, 1, 2, 4]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_xticklabels(["0,25", "0,5", "1", "2", "4"])
        ax.set_ylim(1, 0)
        ax.set_xlabel("Hiệu ứng (thang log)")
        ax.set_ylabel("Sai số chuẩn")
    elif kieu == "bland_altman":
        # 06/12/2026 (M5): KHUNG Bland–Altman — đường 0 và ngưỡng ±Δ đã định (biết trước khi có số liệu); độ chệch và
        # giới hạn đồng thuận chỉ là mục chú giải khi chưa có số (hình có số do G6 vẽ:
        # `bieu_do_do_luong.ve_bland_altman`)
        fig, ax = plt.subplots(figsize=(5.6, 3.8))
        nguong = d.get("nguong")
        nguong = float(nguong) if isinstance(nguong, (int, float)) and not isinstance(nguong, bool) and nguong > 0 \
            else None
        if du_lieu and du_lieu.get("x"):
            ax.scatter(du_lieu["x"], du_lieu["y"], s=10, color="#333333", alpha=0.7)
        else:  # chưa có số liệu: phạm vi trục hoành chưa biết — không in vạch số giả
            ax.set_xticks([])
        ax.axhline(0, color="#777777", lw=0.8, ls=":", label="Không chênh lệch")
        ax.plot([], [], color="#222222", lw=1.2, ls="-", label="Độ chệch")
        ax.plot([], [], color="#222222", lw=1.0, ls="--", label="Giới hạn đồng thuận 95%")
        if nguong:
            for y in (nguong, -nguong):
                ax.axhline(y, color="#555555", lw=0.9, ls="-.")
            ax.plot([], [], color="#555555", lw=0.9, ls="-.", label=f"Ngưỡng chấp nhận ±{_so_gon(nguong)}")
            ax.set_ylim(-2 * nguong, 2 * nguong)
        else:
            ax.set_ylim(-1, 1)
        ax.set_xlabel(d.get("truc_x") or "Trung bình hai phép đo")
        ax.set_ylabel(d.get("truc_y") or "Hiệu hai phép đo")
        _truc_so_viet(ax, "y")
        ax.legend(frameon=False, fontsize=7, loc="upper right")
    elif kieu == "so_do_chu_de":
        fig = _ve_so_do_chu_de(plt, d.get("goc") or "Câu hỏi nghiên cứu")
    elif kieu == "mang_luoi":
        # 11/12/2026 (gộp mạng lưới): KHUNG đồ thị mạng lưới — các nút đặt trên một vòng tròn, cạnh nét đứt giữa mọi cặp
        # (chưa biết cặp nào có thử nghiệm trực tiếp); hình có số do G6 vẽ (`bieu_do_gop_mang_luoi.ve_mang_luoi`)
        import math  # noqa: PLC0415

        nhan = list(d.get("nhan") or ["Can thiệp 1", "Can thiệp 2", "Can thiệp 3"])
        fig, ax = plt.subplots(figsize=(5.2, 4.4))
        goc = [math.pi / 2 + 2 * math.pi * i / len(nhan) for i in range(len(nhan))]
        xy = [(math.cos(g), math.sin(g)) for g in goc]
        for i in range(len(xy)):
            for j in range(i + 1, len(xy)):
                ax.plot([xy[i][0], xy[j][0]], [xy[i][1], xy[j][1]], color="#888888", lw=0.9, ls="--", zorder=1)
        for (x, y), nh in zip(xy, nhan):
            ax.scatter([x], [y], s=900, color="white", edgecolors="#222222", linewidths=1.0, zorder=2)
            # tên nằm hẳn ngoài vòng tròn (bán kính 15 điểm in), căn theo hướng của nút
            ax.annotate(_ngat(nh, 16), (x, y), xytext=(19 * x, 19 * y), textcoords="offset points", fontsize=8,
                        ha="center" if abs(x) < 0.35 else "left" if x > 0 else "right",
                        va="center" if abs(y) < 0.35 else "bottom" if y > 0 else "top")
        ax.set_xlim(-1.7, 1.7)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect("equal")
        ax.axis("off")
    else:
        raise ValueError(f"kiểu hình chưa hỗ trợ: {kieu}")
    # 06/12/2026: lưu qua cửa ra chung của hình (`bieu_do_chung.luu`: 300 dpi, siêu dữ liệu tối thiểu, ghi tệp tạm rồi
    # đổi tên) — không gọi savefig rời ở bộ sinh.
    import bieu_do_chung as BDC  # noqa: PLC0415

    BDC.luu(fig, dich, dinh_dang=(dich.suffix.lstrip(".") or "png",))
    return dich


def _ve_khung_truc(plt, d: Dict[str, Any]):
    """Khung chỉ gồm trục, chú giải và các đường tham chiếu đã biết trước khi có số liệu (27/12/2026, cho các họ phân
    tích ở `khung_ho_phan_tich`). Khoá của `d`: `chu_giai` (tên từng chuỗi, hoặc [tên, nét] khi các chuỗi vẽ khác kiểu:
    «diem», «-», «--», «-.»), `net` (kiểu chung của mọi chuỗi: duong · cot · diem), `truc_x`,
    `truc_y`, `gioi_han_x` (thang đã biết), `vach_x` (tên từng mốc trục hoành), `vach_doc` và `vach_ngang` (toạ độ,
    tên), `duong_cheo`, `hang` (tên từng hàng). Trục chưa biết thang thì không in vạch số."""
    from matplotlib.lines import Line2D  # noqa: PLC0415
    from matplotlib.patches import Patch  # noqa: PLC0415
    from matplotlib.transforms import ScaledTranslation  # noqa: PLC0415

    hang = [_ngat(x, 40) for x in d.get("hang") or []]
    y, tong = _vi_tri_hang_forest(hang) if hang else ([], 0.0)
    fig, ax = plt.subplots(figsize=(6.2, max(2.6, 0.38 * tong + 1.4)) if hang else (5.6, 3.8))
    moc, gh = [str(m) for m in d.get("vach_x") or []], d.get("gioi_han_x")
    if moc:
        ax.set_xlim(-0.5, len(moc) - 0.5)
        ax.set_xticks(range(len(moc)))
        ax.set_xticklabels([_ngat(m, 12) for m in moc], fontsize=8)
    elif gh:
        ax.set_xlim(*gh)
        _truc_so_viet(ax, "x")
    else:
        ax.set_xlim(0, 1)
        ax.set_xticks([])
    if hang:
        ax.set_yticks(y)
        ax.set_yticklabels(hang, fontsize=8)
        ax.set_ylim(-0.8, tong - 0.2)
    else:
        ax.set_ylim(0, 1)
        ax.set_yticks([])
    for x, ten in d.get("vach_doc") or []:
        ax.axvline(x, color="#555555", lw=0.8, ls="--")
        if ten:
            ax.annotate(ten, (x, 1), xycoords=("data", "axes fraction"), xytext=(0, 3), textcoords="offset points",
                        fontsize=7, ha="center", va="bottom")
    for v, _ten in d.get("vach_ngang") or []:
        ax.axhline(v, color="#555555", lw=0.8, ls="--")
    if d.get("duong_cheo"):
        ax.plot([0, 1], [0, 1], color="#555555", lw=0.9, ls="-.")
    mau, net = ("#222222", "#888888", "#444444", "#aaaaaa"), ("-", "--", "-.", ":")
    dau_diem, kieu = ("o", "s", "^", "D"), d.get("net") or "duong"
    chu = []
    for i, t in enumerate(d.get("chu_giai") or []):
        t, rieng = (t, "") if isinstance(t, str) else t
        diem = (rieng or kieu) == "diem"
        chu.append(Patch(facecolor=mau[i % 4], edgecolor="#222222", label=t) if kieu == "cot" else
                   Line2D([], [], color=mau[i % 4], label=t, lw=1.2, ls="none" if diem else rieng or net[i % 4],
                          marker=dau_diem[i % 4] if diem else None, ms=5))
    if chu:  # đặt dưới tên trục một khoảng tính theo điểm in: tính theo chiều cao trục thì ở hình thấp đè lên tên trục
        duoi = ScaledTranslation(0, -(48 if any("\n" in _ngat(m, 12) for m in moc) else 36) / 72, fig.dpi_scale_trans)
        ax.legend(handles=chu, frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 0),
                  bbox_transform=ax.transAxes + duoi, ncol=min(2, len(chu)))
    ax.set_xlabel(d.get("truc_x") or "")
    ax.set_ylabel(d.get("truc_y") or "")
    return fig


def _hop(ax, x, y, chu, rong=0.36, cao=None, co=8):
    import matplotlib.patches as mp  # noqa: PLC0415

    rong_chu = max(16, int(rong * 100))
    cao_hinh = ax.figure.get_size_inches()[1]
    cao = cao or _cao_hop_in(chu, rong, co) / cao_hinh
    ax.add_patch(mp.FancyBboxPatch((x - rong / 2, y - cao / 2), rong, cao, boxstyle="square,pad=0.004",
                                   fc="white", ec="#222222", lw=0.8))
    t = ax.text(x, y, _ngat(chu, rong_chu), ha="center", va="center", fontsize=co)
    # Ô tính theo số ký tự của phông Times New Roman; máy không có phông đó dùng phông thay thế rộng hơn khoảng một
    # phần tư, chữ tràn viền ⇒ thu cỡ chữ cho vừa ô. Chữ đã vừa thì giữ nguyên cỡ (ảnh cũ vẽ lại không đổi). Hộp chữ
    # gồm cả khoảng trống trên dòng đầu và dưới dòng cuối nên cao hơn ô tới một phần mười vẫn là vừa.
    (x0, y0), (x1, y1) = ax.transData.transform([(x - rong / 2, y - cao / 2), (x + rong / 2, y + cao / 2)])
    h = t.get_window_extent()
    vua = min((x1 - x0) / h.width, 1.1 * (y1 - y0) / h.height)
    if vua < 1:
        t.set_fontsize(co * 0.95 * vua)
    return cao


def _mui_ten(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops={"arrowstyle": "-|>", "lw": 0.8, "color": "#222222"})


def _cao_hop_in(chu: str, rong: float, co: float = 8) -> float:
    """Chiều cao (inch) của ô chữ rộng `rong` (phần bề rộng hình 7,2 inch). Ô từ 7 dòng trở lên tính dãn dòng 1,45 —
    phông có dấu tiếng Việt cao hơn hệ số 1,35 cũ và sai số cộng dồn làm chữ tràn viền (Hình 3.1 BTM, 22/11/2026);
    ô tới 6 dòng giữ đúng công thức cũ nên ảnh cũ vẽ lại không đổi."""
    dong = _ngat(chu, max(16, int(rong * 100))).count("\n") + 1
    return dong * co * (1.35 if dong <= 6 else 1.45) / 72 + 0.12


def _ve_so_do(plt, buoc: List[Tuple[str, Optional[str]]], tach: List[List[str]]):
    so_hang = len(buoc) + max((len(c) for c in tach), default=0)
    cao_cu = 1.35 * so_hang + 0.4
    x_chinh = 0.32 if not tach else 0.5
    rong_chinh = 0.42 if not tach else 0.34
    x_ben, rong_ben = (0.8, 0.34) if not tach else (0.845, 0.29)
    buoc_cu = cao_cu / (so_hang + 0.5)  # bước giữa hai ô chính (inch) của bố cục cũ
    # 22/11/2026: ô loại bên cạnh cao hơn bước giữa hai ô chính (BTM: ô lý do loại 13 dòng) từng đè lên ô loại phía
    # trên. Trục chung giãn bước đúng chỗ cần; bước nào vừa thì giữ bố cục cũ (ảnh cũ vẽ lại không đổi).
    can = [(_cao_hop_in(ben, rong_ben) + 0.3) if ben else 0.0 for _c, ben in buoc[:-1]]
    if not tach and any(c > buoc_cu for c in can):
        return _ve_so_do_gian(plt, buoc, [max(buoc_cu, c) for c in can], buoc_cu, x_chinh, rong_chinh, x_ben,
                              rong_ben)
    fig, ax = plt.subplots(figsize=(7.2, cao_cu))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    buoc_y = 1 / (so_hang + 0.5)
    y = 1 - buoc_y * 0.6
    cao_truoc = None
    for i, (chinh, ben) in enumerate(buoc):
        cao = _hop(ax, x_chinh, y, chinh, rong=rong_chinh)
        if cao_truoc is not None:
            _mui_ten(ax, x_chinh, y + buoc_y - cao_truoc / 2, x_chinh, y + cao / 2)
        if ben:
            yb = y - buoc_y / 2 if i < len(buoc) - 1 or tach else y
            _hop(ax, x_ben, yb, ben, rong=rong_ben)
            ax.plot([x_chinh, x_ben - rong_ben / 2], [yb, yb], color="#222222", lw=0.8)
        cao_truoc = cao
        y -= buoc_y
    if tach:
        k = len(tach)
        xs = [(j + 0.5) / k for j in range(k)]
        y_tach = y
        ax.plot([xs[0], xs[-1]], [y_tach + buoc_y * 0.55, y_tach + buoc_y * 0.55], color="#222222", lw=0.8)
        ax.plot([x_chinh, x_chinh], [y_tach + buoc_y - (cao_truoc or 0) / 2, y_tach + buoc_y * 0.55],
                color="#222222", lw=0.8)
        for xj, cot in zip(xs, tach):
            yy = y_tach
            truoc = None
            for j, chu in enumerate(cot):
                cao = _hop(ax, xj, yy, chu, rong=min(0.3, 0.9 / k))
                _mui_ten(ax, xj, (yy + buoc_y - truoc / 2) if truoc else yy + buoc_y * 0.55, xj, yy + cao / 2)
                truoc = cao
                yy -= buoc_y
    return fig


def _ve_so_do_gian(plt, buoc: List[Tuple[str, Optional[str]]], buoc_in: List[float], buoc_cu: float, x_chinh: float,
                   rong_chinh: float, x_ben: float, rong_ben: float):
    """Trục chung với bước riêng từng khoảng (inch): khoảng có ô loại cao được giãn đủ để ô đó không chồng ô loại kề.
    Lề trên/dưới như bố cục cũ (0,6 và 0,9 bước cũ)."""
    cao = 0.6 * buoc_cu + sum(buoc_in) + 0.9 * buoc_cu
    fig, ax = plt.subplots(figsize=(7.2, cao))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    y_in = cao - 0.6 * buoc_cu
    y_truoc, cao_truoc = None, None
    for i, (chinh, ben) in enumerate(buoc):
        y = y_in / cao
        c = _hop(ax, x_chinh, y, chinh, rong=rong_chinh)
        if y_truoc is not None:
            _mui_ten(ax, x_chinh, y_truoc - cao_truoc / 2, x_chinh, y + c / 2)
        if ben:
            yb = (y_in - buoc_in[i] / 2) / cao if i < len(buoc) - 1 else y
            _hop(ax, x_ben, yb, ben, rong=rong_ben)
            ax.plot([x_chinh, x_ben - rong_ben / 2], [yb, yb], color="#222222", lw=0.8)
        y_truoc, cao_truoc = y, c
        if i < len(buoc) - 1:
            y_in -= buoc_in[i]
    return fig


def _ve_so_do_chu_de(plt, goc: str):
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    duoi = 0.82 - _hop(ax, 0.5, 0.82, goc, rong=0.62) / 2
    for j, x in enumerate((0.18, 0.5, 0.82), 1):
        _hop(ax, x, 0.46, f"Chủ đề {j}", rong=0.24)
        _mui_ten(ax, 0.5, duoi, x, 0.5)
        for dx in (-0.065, 0.065):
            _hop(ax, x + dx, 0.15, "Chủ đề phụ", rong=0.11, co=7)
            _mui_ten(ax, x, 0.42, x + dx, 0.18)
    return fig


# ─────────────────────────────── K9 — chấm biểu bảng ───────────────────────────────
_TIEU_DE_BB = re.compile(r"^\*\*(Bảng|Hình|Biểu đồ)\s+(\d+)\.(\d+)\.\s+(.+?)\.?\*\*\s*$")
_TIEU_DE_LECH = re.compile(r"^\s*[*_]?\s*(Bảng|Hình|Biểu đồ|Sơ đồ)\s+\d+(?:\.\d+)*\s*[.:,]")
_O_GIU_CHO = re.compile(r"\(\s*\d+\s+biến\s*\)|\[\s*C[ẦA]N|^\s*…\s*$|^\s*\.\.\.\s*$|^\W*thêm biến", re.I)
_VIET_TAT_KIEM = ("TB", "ĐLC", "KTPV", "KTC", "OR", "PR", "RR", "HR", "AUC", "PPV", "NPV", "ICC", "RD", "MD", "SMD",
                  "SHR", "IRR", "SMR", "IVW", "ICER", "NMB")
# Thiết kế → các loại khung bắt buộc (khoá: mô tả lỗi, mẫu tìm trong TÊN bảng/hình/biểu đồ)
BAT_BUOC = {
    "rct": [("Hình", r"CONSORT|phân bổ"), ("Bảng", r"nền|phân bổ"), ("Bảng", r"[Bb]iến cố")],
    "cross_sectional": [("Hình", r"STROBE|chọn đối tượng"), ("Bảng", r"[Đđ]ặc điểm")],
    "cohort": [("Hình", r"STROBE|chọn đối tượng"), ("Bảng", r"[Đđ]ặc điểm")],
    "case_control": [("Hình", r"STROBE|chọn đối tượng"), ("Bảng", r"[Đđ]ặc điểm")],
    "diagnostic": [("Hình", r"STARD"), ("Bảng", r"tiêu chuẩn tham chiếu"), ("Biểu đồ", r"ROC")],
    "prediction": [("Hình", r"TRIPOD|phát triển"), ("Bảng", r"[Hh]iệu năng"), ("Biểu đồ", r"hiệu chuẩn")],
    "sr_ma": [("Hình", r"PRISMA"), ("Bảng", r"[Đđ]ặc điểm các nghiên cứu"), ("Biểu đồ", r"[Ff]orest")],
    "qualitative": [("Bảng", r"[Đđ]ặc điểm"), ("Bảng", r"[Cc]hủ đề")],
}
#: Biến thể có bộ biểu bảng bắt buộc RIÊNG thay bộ của mã chuỗi (11/12/2026 — tổng quan phạm vi không có forest plot)
BAT_BUOC_BIEN_THE = {
    "scoping_review": [("Hình", r"PRISMA"), ("Bảng", r"[Đđ]ặc điểm của từng nguồn"), ("Bảng", r"[Bb]ản đồ chứng cứ")],
    # 27/12/2026 (CARE 2013 mục 5, 7, 10a): một người bệnh, không có sơ đồ chọn mẫu
    "case_report": [("Bảng", r"[Tt]hông tin của người bệnh"), ("Bảng", r"[Dd]òng thời gian"),
                    ("Biểu đồ", r"[Dd]iễn tiến")],
}


# Đề mục chương: «# 5. DỰ KIẾN KẾT QUẢ» (cấu trúc cũ) hoặc «# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ BÀN LUẬN» (khuôn
# hướng dẫn chung BVQY175, 21/11/2026 — `khuon_de_cuong_bvqy175.py`).
_CHUONG_DK_RE = re.compile(r"^#\s+(?:CHƯƠNG\s+)?(\d+)\.\s+DỰ KIẾN KẾT QUẢ")
_SO_CHUONG_RE = re.compile(r"^#\s+(?:CHƯƠNG\s+)?(\d+)\.")
# Phần cuối chương của khuôn hướng dẫn chung không phải khung biểu bảng — thay/dựng lại khung thì GIỮ nguyên.
_DUOI_CHUONG_GIU_RE = re.compile(r"^##\s+(?:\d+\.\d+\.\s+)?(?:Dự kiến bàn luận|Hạn chế)", re.I)


def _chuong_du_kien(md: str, chi_khung: bool = False) -> Tuple[List[str], int]:
    """(các dòng của chương dự kiến kết quả, chỉ số dòng đầu). `chi_khung` ⇒ dừng trước «Dự kiến bàn luận»/«Hạn chế»
    của khuôn hướng dẫn chung — phần đó không phải khung biểu bảng (bảng hạn chế không chấm như bảng kết quả)."""
    dong = md.splitlines()
    bd = next((i for i, d in enumerate(dong) if _CHUONG_DK_RE.match(d.strip())), None)
    if bd is None:
        return [], -1
    kt = next((i for i in range(bd + 1, len(dong)) if re.match(r"^#\s+\S", dong[i])), len(dong))
    if chi_khung:
        kt = next((i for i in range(bd + 1, kt) if _DUOI_CHUONG_GIU_RE.match(dong[i])), kt)
    return dong[bd:kt], bd


def kiem_bieu_bang(md: str, thiet_ke: str, so_muc_tieu: int, goc: Optional[Path] = None,
                   bien_the: str = "") -> List[str]:
    """Luật K9 (19/11/2026) trên chương «Dự kiến kết quả» của đề cương nộp. Rỗng = đạt. `bien_the` (11/12/2026): mã
    biến thể có bộ biểu bảng bắt buộc riêng (`BAT_BUOC_BIEN_THE`) thay bộ của mã chuỗi."""
    ch, bd = _chuong_du_kien(md, chi_khung=True)
    if not ch:
        return ["K9 không thấy chương «DỰ KIẾN KẾT QUẢ»"]
    loi: List[str] = []
    so_ch = _SO_CHUONG_RE.match(ch[0]).group(1)
    dem = {"Bảng": 0, "Hình": 0, "Biểu đồ": 0}
    ten_theo_loai: Dict[str, List[str]] = {"Bảng": [], "Hình": [], "Biểu đồ": []}
    for i, d in enumerate(ch):
        s = d.strip()
        so_dong = bd + i + 1
        m = _TIEU_DE_BB.match(s)
        if not m:
            if _TIEU_DE_LECH.match(s) and not s.startswith("**"):
                loi.append(f"K9 dòng {so_dong}: tên bảng/hình chưa đúng chuẩn (phải in đậm «**Bảng {so_ch}.k. Tên**»)")
            continue
        loai, c, k, ten = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        dem[loai] += 1
        ten_theo_loai[loai].append(ten)
        if c != so_ch or k != dem[loai]:
            loi.append(f"K9 dòng {so_dong}: đánh số {loai} {c}.{k} không liên tục (đúng ra {so_ch}.{dem[loai]})")
        sau = next((x.strip() for x in ch[i + 1:] if x.strip()), "")
        truoc = next((x.strip() for x in reversed(ch[:i]) if x.strip()), "")
        if loai == "Bảng":
            if not sau.startswith("|"):
                loi.append(f"K9 dòng {so_dong}: tên Bảng {c}.{k} phải đặt ngay PHÍA TRÊN bảng")
                continue
            j = i + 1 + next(n for n, x in enumerate(ch[i + 1:]) if x.strip())
            hang = []
            while j < len(ch) and ch[j].strip().startswith("|"):
                hang.append([o.strip() for o in ch[j].strip().strip("|").split("|")])
                j += 1
            than = [h for h in hang[2:]] if len(hang) > 2 else []
            if not than:
                loi.append(f"K9 Bảng {c}.{k}: bảng không có hàng nội dung")
            for h in than:
                if h and _O_GIU_CHO.search(h[0] or ""):
                    loi.append(f"K9 Bảng {c}.{k}: hàng giữ chỗ «{h[0][:30]}» — liệt kê đúng biến/chỉ số")
                    break
            # Soát 20/11/2026 (C1a): «Giới | Nam; Nữ | —», «Tuổi; giới; nơi cư trú | | —» — nhiều mức/nhiều biến dồn
            # một ô thì không điền được n (%) cho từng mức. Chuẩn: mỗi biến một hàng tiêu đề, mỗi mức một dòng.
            for h in than:
                gop = next((o for o in h[:2] if len([x for x in o.split(";") if x.strip()]) >= 2
                            and all(len(x.strip()) <= 45 for x in o.split(";"))), None)
                if gop:
                    loi.append(f"K9 Bảng {c}.{k}: nhiều mức/biến dồn một ô «{gop[:40]}» — mỗi biến một hàng, mỗi mức "
                               "một dòng")
                    break
            ghi = next((x.strip() for x in ch[j:] if x.strip()), "")
            chu_bang = " ".join(" ".join(h) for h in hang)
            vt_dung = [v for v in _VIET_TAT_KIEM if re.search(rf"(?<![\wÀ-ỹ]){re.escape(v)}(?![\wÀ-ỹ])", chu_bang)]
            if vt_dung and not ghi.startswith("*Ghi chú"):
                loi.append(f"K9 Bảng {c}.{k}: thiếu «Ghi chú» dưới bảng giải thích chữ viết tắt ({', '.join(vt_dung)})")
            elif vt_dung:
                thieu = [v for v in vt_dung if not re.search(rf"(?<![\wÀ-ỹ]){re.escape(v)}\s*:", ghi)]
                if thieu:
                    loi.append(f"K9 Bảng {c}.{k}: ghi chú chưa giải thích {', '.join(thieu)}")
            dau = " ".join(hang[0]) if hang else ""
            if re.search(r"đặc điểm nền", ten, re.I) and re.search(r"(?<![\wÀ-ỹ])p(?![\wÀ-ỹ])", dau):
                loi.append(f"K9 Bảng {c}.{k}: bảng đặc điểm nền có cột p (CONSORT/STROBE: không kiểm định trong bảng "
                           "mô tả)")
            if re.search(r"\b(?:OR|PR|RR|HR|MD)\b|[Hh]iệu ứng|[Hh]iệu số", dau) and "KTC" not in dau and \
                    not re.search(r"KTC|khoảng tin cậy", chu_bang):
                loi.append(f"K9 Bảng {c}.{k}: ước lượng hiệu ứng chưa kèm KTC 95%")
        else:
            if not (truoc.startswith("![") or truoc.startswith("*Mô tả")):
                loi.append(f"K9 dòng {so_dong}: tên {loai} {c}.{k} phải đặt ngay PHÍA DƯỚI hình")
            elif truoc.startswith("![") and goc is not None:
                m2 = re.match(r"^!\[.*\]\(([^()]+)\)", truoc)
                if m2 and not (Path(goc) / m2.group(1)).is_file():
                    loi.append(f"K9 {loai} {c}.{k}: thiếu tệp hình {m2.group(1)}")
    chu_ch = "\n".join(ch)
    for k in range(1, max(1, so_muc_tieu) + 1):
        if not re.search(rf"\(Mục tiêu {k}(?![\d])[^()]*\)\.?\*\*", chu_ch):
            loi.append(f"K9 mục tiêu {k} chưa có bảng hoặc biểu đồ nào trả lời (tên gắn «(Mục tiêu {k})»)")
    if dem["Hình"] + dem["Biểu đồ"] == 0:
        loi.append("K9 chương dự kiến kết quả chưa có hình/biểu đồ nào")
    for loai, mau in BAT_BUOC_BIEN_THE.get(bien_the) or BAT_BUOC.get(thiet_ke, []):
        if not any(re.search(mau, t) for t in ten_theo_loai.get(loai, [])):
            loi.append(f"K9 thiếu {loai.lower()} bắt buộc của thiết kế ({TEN_CHUAN.get(thiet_ke, thiet_ke)}): «{mau}»")
    return loi


# ─────────────────────────────── thay chương trong đề cương hiện có ───────────────────────────────
def chuong_moi(out_dir: Path, study: str, chuong: int = 5, ve_anh: bool = True, **kw: Any
               ) -> Tuple[List[str], List[str], NguCanh]:
    nc = nap_ngu_canh(out_dir, study, **kw)
    dong, loi_ve = ve_chuong(dung_khung(nc), chuong, out_dir if ve_anh else None, ve_anh, mo_dau=gioi_thieu(nc))
    return dong, loi_ve, nc


def thay_chuong(md: str, chuong_md: List[str]) -> str:
    dong = md.splitlines()
    ch, bd = _chuong_du_kien(md)
    if bd < 0:
        raise ValueError("đề cương không có chương «DỰ KIẾN KẾT QUẢ»")
    kt = bd + len(ch)
    # giữ đúng số chương của văn bản gốc; khuôn hướng dẫn chung giữ cả ĐỀ MỤC chương («# CHƯƠNG 3. DỰ KIẾN KẾT QUẢ VÀ
    # BÀN LUẬN») và phần «Dự kiến bàn luận»/«Hạn chế» cuối chương (không phải khung biểu bảng)
    so = _SO_CHUONG_RE.match(dong[bd]).group(1)
    khuon = dong[bd].lstrip("# ").startswith("CHƯƠNG")
    dau = dong[bd] if khuon else re.sub(r"^#\s+\d+\.", f"# {so}.", chuong_md[0])
    giu = next((i for i in range(bd + 1, kt) if _DUOI_CHUONG_GIU_RE.match(dong[i])), kt) if khuon else kt
    moi = [dau] + [
        re.sub(r"^(##\s+)\d+\.", rf"\g<1>{so}.", x) if x.startswith("## ") else
        re.sub(r"^\*\*(Bảng|Hình|Biểu đồ) \d+\.", rf"**\1 {so}.", x) for x in chuong_md[1:]]
    while moi and not moi[-1].strip():
        moi.pop()
    duoi = dong[giu:kt]
    if duoi:
        # đánh số tiếp đề mục của phần giữ sau khung mới (cấp 2 nối số; cấp 3–4 theo cấp 2 chứa nó)
        n2 = sum(1 for x in moi if re.match(rf"^##\s+{so}\.\d+\.", x))
        cu: Optional[str] = None
        ra: List[str] = []
        for y in duoi:
            m = re.match(rf"^##\s+{so}\.(\d+)\.\s+(.*)$", y)
            if m:
                n2 += 1
                cu = m.group(1)
                ra.append(f"## {so}.{n2}. {m.group(2)}")
                continue
            if cu is not None:
                y = re.sub(rf"^(#{{3,4}}\s+){so}\.{cu}\.", rf"\g<1>{so}.{n2}.", y)
            ra.append(y)
        moi += [""] + ra
        while moi and not moi[-1].strip():
            moi.pop()
    return "\n".join(dong[:bd] + moi + [""] + dong[kt:]) + ("\n" if md.endswith("\n") else "")


_TD_NGHIENG = re.compile(r"^\*(Bảng|Hình|Biểu đồ)\s+(\d+)\.(\d+)\.\s+(.+?)\.?\*(.*)$")


def _so_do_tu_bang(hang: List[List[str]]) -> Optional[Khung]:
    """Bảng «Bước | Số lượng» của sơ đồ soạn tay ⇒ sơ đồ thật: hàng mở đầu «→» là hộp loại bên cạnh bước trước."""
    buoc: List[List[Optional[str]]] = []
    for h in hang[2:]:
        if len(h) < 2:
            continue
        chu = re.sub(r"\*\*", "", h[0]).strip()
        so = re.sub(r"\*\*", "", h[1]).strip()
        o = f"{chu.lstrip('→ ').strip()} ({so if so.startswith('n') else 'n = ' + so})"
        if chu.startswith("→") and buoc:
            buoc[-1][1] = (buoc[-1][1] + "\n" if buoc[-1][1] else "") + o
        else:
            buoc.append([o, None])
    if len(buoc) < 2:
        return None
    return Khung("hinh", "", dac_ta={"kieu": "so_do", "buoc": [tuple(b) for b in buoc], "tach": []})


_VIET_TAT_CAU_RE = re.compile(r"^Chữ viết tắt — ((?:[^;:]+:[^;]*?)(?:; [^;:]+:[^;]*?)*)\.(?:\s+|$)", re.S)


def _bo_nhan_ghi_chu(cu: str) -> str:
    """Dòng ghi chú sẵn có ⇒ nội dung không nhãn. «*Ghi chú:* X» ⇒ «X»; «*X.*» (ghi chú nghiêng soạn tay) ⇒ «X.».
    22/11/2026: trước đó chỉ bỏ dấu sao hai đầu ⇒ «Ghi chú:* X» còn sót dấu sao, chữ viết tắt cũ bị coi là giải thích
    và bị chép lại ở lượt nâng cấp sau."""
    s = cu.strip()
    m = re.match(r"^\*\s*Ghi chú\s*:\s*\*\s*(.*)$", s, re.S)
    if m:
        return m.group(1).strip()
    s = s.strip("*").strip()
    return s[len("Ghi chú:"):].strip() if s.startswith("Ghi chú:") else s


def _ghep_ghi_chu(cot: Sequence[str], than: Sequence[Sequence[str]], cu: str) -> List[str]:
    """Ghi chú dưới bảng = câu chữ viết tắt GỘP (giữ thứ tự và định nghĩa sẵn có — kể cả viết tắt riêng của đề tài như
    BHYT, HIS, NVYT, HC3 — rồi thêm viết tắt chuẩn còn thiếu tính từ bảng, không trùng khoá) + phần giải thích sẵn có
    giữ nguyên. Chạy lại trên kết quả của chính nó cho ra đúng chuỗi đó (tái lập)."""
    moi = _ghi_chu(cot, than)
    m = _VIET_TAT_CAU_RE.match(cu or "")
    cu_vt = [x.strip() for x in m.group(1).split("; ")] if m else []
    giai_thich = (cu[m.end():] if m else (cu or "")).strip()
    khoa = [x.split(":", 1)[0].strip() for x in cu_vt]
    vt = list(cu_vt)
    for cau in moi:
        if cau.startswith("Chữ viết tắt — "):
            for x in cau[len("Chữ viết tắt — "):].rstrip(".").split("; "):
                k = x.split(":", 1)[0].strip()
                if k not in khoa:
                    khoa.append(k)
                    vt.append(x.strip())
    ra = [f"Chữ viết tắt — {'; '.join(vt)}."] if vt else []
    ra += [c for c in moi if not c.startswith("Chữ viết tắt — ") and c not in giai_thich]
    if giai_thich:
        ra.append(giai_thich)
    return ra


# Sơ đồ chọn đối tượng — trừ sơ đồ nhân quả («Sơ đồ nhân quả (DAG) lựa chọn biến» cũng chứa chữ «chọn»).
_SO_DO_TEN_RE = re.compile(r"^(?!.*(?:nhân quả|\bDAG\b)).*[Ss]ơ đồ.*(?:chọn|tuyển|tham gia|tiếp cận|CONSORT|STROBE"
                           r"|STARD|PRISMA|TRIPOD|COREQ)")


def _nhan_ngan(s: str) -> str:
    """Nhãn hàng biểu đồ từ ô đầu của bảng: bỏ in đậm, cắt phần diễn giải sau « (», «: », «; » hoặc «, » đầu tiên khi
    phần trước còn ít nhất ba từ (nhãn ngắn để biểu đồ đọc được; nội dung đầy đủ ở bảng)."""
    s = re.sub(r"\*\*", "", str(s or "")).strip()
    cat = [i for i in (s.find(" ("), s.find(": "), s.find("; "), s.find(", ")) if i > 0 and len(s[:i].split()) >= 3]
    return _hoa_dau(s[:min(cat)].strip()) if cat else _hoa_dau(s)


def _bang_trong_chuong(dong: Sequence[str]) -> List[Tuple[str, List[List[str]]]]:
    """[(tên bảng, các hàng)] của mọi bảng có tên «**Bảng c.k. …**» trong đoạn chương."""
    ra = []
    for i, d in enumerate(dong):
        m = _TIEU_DE_BB.match(d.strip())
        if not m or m.group(1) != "Bảng":
            continue
        j = i + 1
        while j < len(dong) and not dong[j].strip():
            j += 1
        hang = []
        while j < len(dong) and dong[j].strip().startswith("|"):
            hang.append([o.strip() for o in dong[j].strip().strip("|").split("|")])
            j += 1
        ra.append((m.group(4), hang))
    return ra


def _forest_do_nhay_tu_chuong(dong: Sequence[str], ghi_chu: str, ngu: NguCanh) -> Tuple[Optional[Khung], str]:
    """Biểu đồ «… mô hình chính và các kịch bản độ nhạy» của chương soạn tay ⇒ forest dựng từ CHÍNH các bảng của
    chương: hàng «mô hình thô»/«mô hình chính» (bảng kết quả của mục tiêu) rồi từng dòng của bảng phân tích độ nhạy, trừ
    dòng không so được với phân tích chính (cột cuối «—») và các phân tích ghi chú của biểu đồ nêu «(không gồm …)».
    Thước đo, đường không hiệu ứng và thang log theo phân tích chính của đặc tả. Không đủ căn cứ ⇒ (None, lý do)."""
    bang = _bang_trong_chuong(dong)
    dn = next(((t, h) for t, h in bang if re.search(r"độ nhạy", t, re.I) and len(h) > 2), None)
    if dn is None:
        return None, "không thấy bảng phân tích độ nhạy trong chương"
    cot_loai = next((c for c, x in enumerate(dn[1][0]) if x.strip().lower() == "loại"), None)
    hang_dn = [h for h in dn[1][2:] if h and h[0].strip() and
               (cot_loai is None or (len(h) > cot_loai and "độ nhạy" in h[cot_loai].lower()))]
    m = re.search(r"\(không gồm ([^)]*)\)", ghi_chu or "")
    tru = [x.strip().lower() for x in re.split(r",\s*|\s+và\s+", m.group(1))] if m else []
    for t in tru:
        if not any(t in re.sub(r"\*\*", "", h[0]).lower() for h in hang_dn):
            return None, f"ghi chú loại «{t}» nhưng không có dòng tương ứng ở bảng «{dn[0][:60]}»"
    hang_dn = [h for h in hang_dn if h[-1].strip() not in ("—", "-")
               and not any(t in re.sub(r"\*\*", "", h[0]).lower() for t in tru)]
    nhan: List[str] = []
    for mau in (r"mô hình thô", r"mô hình chính"):
        o = next((h[0] for t, hs in bang if t != dn[0] for h in hs[2:] if h and re.search(mau, h[0], re.I)), None)
        if o is None and re.search(mau, ghi_chu or "", re.I):
            return None, f"ghi chú nêu «{mau}» nhưng không thấy hàng tương ứng trong các bảng của chương"
        if o is not None:
            o = re.sub(r"\*\*", "", o).strip()
            nhan.append(_hoa_dau(o.rsplit(", ", 1)[-1]))
    nhan += [_nhan_ngan(h[0]) for h in hang_dn]
    if len(nhan) < 2:
        return None, "bảng phân tích độ nhạy không có dòng ước lượng nào"
    ten_td, vt, ref = _thuoc_do(_phan_tich_chinh(ngu), ngu.thiet_ke)
    return Khung("bieu_do", "", dac_ta={"kieu": "forest", "nhan": nhan, "ref": ref, "log": ref == 1.0,
                                        "truc_x": f"{_hoa_dau(ten_td)} (KTC 95%)"}), f"bảng «{dn[0][:50]}» của chương"


def _nguon_hinh(loai: str, ten: str, ghi_chu: str, ngu: NguCanh, khung_ds: Sequence[Khung],
                dong: Sequence[str]) -> Tuple[Optional[Khung], str]:
    """Nguồn tất định của một hình/biểu đồ ĐÃ CÓ trong chương ⇒ (khung để vẽ lại, mô tả nguồn) hoặc (None, lý do)."""
    if loai == "Hình" and _SO_DO_TEN_RE.search(ten):
        kh = _so_do(ngu)
        if ngu.luong:
            return kh, "sổ sơ đồ luồng của đề tài (SO_DO_LUONG)"
        if kh.ten == ten:
            return kh, "khung chuẩn của thiết kế"
        return None, ("tên sơ đồ khác khung chuẩn và đề tài chưa có sổ sơ đồ luồng riêng (SO_DO_LUONG_<mã>.csv, "
                      "khuôn `ve_bieu_do.py mau-so-do-luong`)")
    kh = next((k for k in khung_ds if k.loai != "bang" and k.ten == ten), None)
    if kh is not None:
        return kh, "khung chuẩn (đặc tả và bộ biến hiện hành)"
    if loai == "Biểu đồ" and re.search(r"kịch bản độ nhạy|phân tích độ nhạy", ten, re.I):
        return _forest_do_nhay_tu_chuong(dong, ghi_chu, ngu)
    return None, "không khớp khung chuẩn nào và không có bảng nguồn trong chương"


def _ve_lai_neu_doi(kh: Khung, dich: Path) -> str:
    """Vẽ vào tệp tạm cạnh đích; trùng từng byte với ảnh đang có ⇒ giữ nguyên tệp («giu_nguyen»), khác ⇒ thay
    («ve_lai»)."""
    import os  # noqa: PLC0415

    tam = dich.with_name(dich.stem + ".tam-ve-lai.png")
    try:
        ve_hinh(kh, tam)
        if dich.is_file() and dich.read_bytes() == tam.read_bytes():
            return "giu_nguyen"
        os.replace(tam, dich)
        return "ve_lai"
    finally:
        if tam.exists():
            tam.unlink()


def _cap_nhat_ghi_chu_so_do(cu: str, kh: Khung, doi: bool) -> str:
    """Câu máy của ghi chú sơ đồ (danh sách lý do loại, quy ước tính một lần) phải khớp các ô của ảnh: đã có ⇒ thay bằng
    bản hiện hành; chưa có ⇒ chỉ thêm khi ảnh vừa đổi. Câu soạn tay giữ nguyên.

    22/12/2026: câu kết thúc ở dấu chấm CÓ khoảng trắng theo sau; dấu chấm trong số mục («mục 2.6.4.3») không phải hết
    câu — bản cũ cắt ở đó nên để lại nửa câu trong ghi chú của Hình 3.1 (C1a)."""
    may = [c for c in kh.ghi_chu if c.startswith(GHI_LY_DO_LOAI) or c == GHI_MOT_LAN]
    co_may = GHI_LY_DO_LOAI in cu or GHI_MOT_LAN in cu
    if not may or not (co_may or doi):
        return cu
    giu = re.sub(re.escape(GHI_LY_DO_LOAI) + r".*?\.(?=\s|$)", "", cu, flags=re.S).replace(GHI_MOT_LAN, "")
    return re.sub(r"\s+", " ", (giu.strip() + " " + " ".join(may)).strip())


def _ve_lai_hinh_da_co(kq: List[str], ngu: NguCanh, out_dir: Optional[Path], ve_anh: bool, da_ve: set,
                       bao_cao: List[str], loi_ve: List[str]) -> None:
    """Mọi hình/biểu đồ ĐÃ CÓ ảnh trong chương được vẽ lại từ nguồn tất định hiện hành vào ĐÚNG tệp đang tham chiếu
    (22/11/2026: Biểu đồ 3.2 C1a vẫn là forest các biến hiệu chỉnh của SAP cũ dù tên và ghi chú đã đổi sang mô hình
    chính + kịch bản độ nhạy; Hình 3.1 vẫn là quy trình chọn mẫu trước quyết định của hội đồng). Tên giữ nguyên; ghi
    chú chỉ đổi phần câu máy của sơ đồ. Không xác định được nguồn ⇒ giữ ảnh và báo rõ, không vẽ bừa."""
    khung_ds = [k for m in dung_khung(ngu) for k in m.khung]
    for t, dong in enumerate(kq):
        m = _TIEU_DE_BB.match(dong.strip())
        if not m or m.group(1) == "Bảng":
            continue
        a = t - 1
        while a >= 0 and not kq[a].strip():
            a -= 1
        anh = re.match(r"^!\[.*\]\(([^()]+)\)\s*$", kq[a].strip()) if a >= 0 else None
        if not anh:
            continue
        rel = anh.group(1)
        g = t + 1
        while g < len(kq) and not kq[g].strip():
            g += 1
        co_ghi = g < len(kq) and kq[g].startswith("*Ghi chú:*")
        ghi = _bo_nhan_ghi_chu(kq[g]) if co_ghi else ""
        nhan = f"{m.group(1)} {m.group(2)}.{m.group(3)} ({rel})"
        if rel in da_ve:
            continue
        kh, nguon = _nguon_hinh(m.group(1), m.group(4), ghi, ngu, khung_ds, kq)
        if kh is None:
            bao_cao.append(f"giữ nguyên {nhan}: không xác định được nguồn — {nguon}")
            continue
        if not re.fullmatch(rf"{re.escape(THU_MUC_HINH)}/[\w.-]+\.png", rel):
            bao_cao.append(f"giữ nguyên {nhan}: tệp ngoài thư mục {THU_MUC_HINH}/ — không ghi đè")
            continue
        if not (ve_anh and out_dir):
            bao_cao.append(f"(chạy khô) sẽ đối chiếu {nhan} với nguồn: {nguon}")
            continue
        try:
            tt = _ve_lai_neu_doi(kh, Path(out_dir) / rel)
        except Exception as e:  # noqa: BLE001 — thiếu matplotlib/phông: báo, không sập cả chương
            loi_ve.append(f"{nhan}: {type(e).__name__}: {str(e)[:120]}")
            continue
        da_ve.add(rel)
        bao_cao.append(f"{'vẽ lại' if tt == 've_lai' else 'không đổi'} {nhan} — nguồn: {nguon}")
        if kh.dac_ta.get("kieu") == "so_do" and (co_ghi or kh.ghi_chu):
            moi = _cap_nhat_ghi_chu_so_do(ghi, kh, tt == "ve_lai")
            if moi != ghi:
                if co_ghi:
                    kq[g] = "*Ghi chú:* " + moi
                else:
                    kq[t + 1:t + 1] = ["", "*Ghi chú:* " + moi]


def nang_cap_chuong(md: str, ngu: NguCanh, out_dir: Optional[Path], ve_anh: bool = True,
                    bao_cao: Optional[List[str]] = None) -> Tuple[str, List[str]]:
    """Nâng cấp TẠI CHỖ chương «Dự kiến kết quả» của đề cương soạn tay (giữ nội dung bảng của nhóm nghiên cứu):
    tên bảng/hình in đậm và đánh số lại liên tục; bảng có chữ viết tắt được thêm/ghép «Ghi chú»; «Hình» dựng bằng bảng
    «Bước | Số lượng» ⇒ sơ đồ thật, tên đặt dưới; tên bảng không kèm bảng (chỉ một câu) ⇒ bảng phân tích độ nhạy/nhóm
    nhỏ dựng từ đặc tả; mỗi mục tiêu chưa có biểu đồ ⇒ thêm biểu đồ của khung chuẩn ngay sau bảng cuối của mục tiêu
    đó; hình/biểu đồ đã có ảnh ⇒ vẽ lại từ nguồn hiện hành vào đúng tệp (`bao_cao` nhận từng dòng: vẽ lại · không đổi ·
    giữ nguyên vì không xác định được nguồn). Chạy lại trên kết quả của chính nó cho ra văn bản giống hệt."""
    bao_cao = bao_cao if bao_cao is not None else []
    ch, bd = _chuong_du_kien(md, chi_khung=True)
    if bd < 0:
        raise ValueError("đề cương không có chương «DỰ KIẾN KẾT QUẢ»")
    dong_goc = md.splitlines()
    so_ch = _SO_CHUONG_RE.match(ch[0]).group(1)
    khung_chuan = {m.muc_tieu: m.khung for m in dung_khung(ngu) if m.muc_tieu}
    nd = _khung_nhom_nho_do_nhay(ngu)
    ra: List[str] = []
    loi_ve: List[str] = []
    dem = {"Bảng": 0, "Hình": 0, "Biểu đồ": 0}
    thu_muc = (Path(out_dir) / THU_MUC_HINH) if out_dir else None
    cuoi_mt: Dict[int, int] = {}
    da_ve: set = set()  # ảnh vừa vẽ ở lượt này — không đối chiếu lại

    def _ve(kh: Khung, loai: str) -> List[str]:
        dem[loai] += 1
        so = f"{so_ch}.{dem[loai]}"
        ten_tep = f"{'hinh' if loai == 'Hình' else 'bieu-do'}-{so.replace('.', '-')}.png"
        kq = []
        if ve_anh and thu_muc is not None:
            try:
                ve_hinh(kh, thu_muc / ten_tep)
                da_ve.add(f"{THU_MUC_HINH}/{ten_tep}")
                kq = [f"![{loai} {so}]({THU_MUC_HINH}/{ten_tep})", ""]
            except Exception as e:  # noqa: BLE001
                loi_ve.append(f"{loai} {so}: {type(e).__name__}: {str(e)[:120]}")
        if not kq:
            kq = [f"*Mô tả {loai.lower()}:* {_mo_ta_hinh(kh)}", ""]
        kq += [f"**{loai} {so}. {kh.ten}**", ""]
        if kh.ghi_chu:
            kq += ["*Ghi chú:* " + " ".join(kh.ghi_chu), ""]
        return kq

    i = 0
    while i < len(ch):
        d = ch[i]
        s_ = d.strip()
        m = _TD_NGHIENG.match(s_) or _TIEU_DE_BB.match(s_)
        if not m:
            ra.append(d)
            i += 1
            continue
        loai, ten = m.group(1), m.group(4).strip().rstrip(".")
        sau_cau = (m.group(5).strip() if m.re is _TD_NGHIENG and m.lastindex >= 5 else "")
        j = i + 1
        while j < len(ch) and not ch[j].strip():
            j += 1
        hang: List[List[str]] = []
        k2 = j
        while k2 < len(ch) and ch[k2].strip().startswith("|"):
            hang.append([o.strip() for o in ch[k2].strip().strip("|").split("|")])
            k2 += 1
        mt = re.search(r"\(Mục tiêu (\d+)", ten)
        if loai == "Hình" and hang and re.search(r"[Bb]ước", " ".join(hang[0])):
            kh = _so_do_tu_bang(hang)
            if kh:
                kh.ten = ten
                kh.ghi_chu = ["Số lượng ở từng bước và lý do loại được ghi đầy đủ khi kết thúc thu thập số liệu."]
                ra += _ve(kh, "Hình")
                i = k2
                continue
        if loai == "Bảng" and not hang:
            dem["Bảng"] += 1
            if nd and re.search(r"độ nhạy|nhóm nhỏ", ten, re.I):
                bang = nd[0]
                ra += [f"**Bảng {so_ch}.{dem['Bảng']}. {ten}**", "", _hang(bang.cot), _hang(["---"] * len(bang.cot))]
                ra += [_hang(x + [""] * (len(bang.cot) - len(x))) for x in bang.dong]
                ra += ["", "*Ghi chú:* " + " ".join(bang.ghi_chu + ([sau_cau] if sau_cau else [])), ""]
            else:
                ra += [f"**Bảng {so_ch}.{dem['Bảng']}. {ten}**", ""] + ([sau_cau, ""] if sau_cau else [])
            i += 1
            continue
        dem[loai] += 1
        ra += [f"**{loai} {so_ch}.{dem[loai]}. {ten}**", ""]
        ra += ch[j:k2]
        i = k2
        if hang:
            # ghi chú: ghép ghi chú nghiêng sẵn có ngay dưới bảng + chữ viết tắt
            n2 = i
            while n2 < len(ch) and not ch[n2].strip():
                n2 += 1
            cu = ch[n2].strip() if n2 < len(ch) else ""
            co_ghi_cu = cu.startswith("*") and not _TD_NGHIENG.match(cu) and not cu.startswith("**")
            them = _ghep_ghi_chu(hang[0], hang[2:], _bo_nhan_ghi_chu(cu) if co_ghi_cu else "")
            ra += [""] + (["*Ghi chú:* " + " ".join(them), ""] if them else [])
            # 22/11/2026: bỏ các dòng trống sẵn có sau bảng/ghi chú — khối vừa ghi đã tự kết bằng một dòng trống; giữ
            # chúng thì mỗi lượt nâng cấp lại thêm một dòng trống (không tái lập).
            i = n2 + 1 if co_ghi_cu else n2
            while i < len(ch) and not ch[i].strip():
                i += 1
        if mt:
            cuoi_mt[int(mt.group(1))] = len(ra)
    # biểu đồ cho mục tiêu chưa có biểu đồ — chèn sau bảng cuối của mục tiêu (từ dưới lên để chỉ số không trôi)
    chen: List[Tuple[int, List[Khung]]] = []
    chu_ra = "\n".join(ra)
    for k, vi_tri in cuoi_mt.items():
        if re.search(rf"^\*\*Biểu đồ [^\n]*\(Mục tiêu {k}(?![\d])", chu_ra, re.M):
            continue
        bd_k = [kh for kh in khung_chuan.get(k, []) if kh.loai == "bieu_do"]
        if bd_k:
            chen.append((vi_tri, bd_k))
    for k in range(1, len(ngu.muc_tieu) + 1):
        if k not in cuoi_mt:
            chen.append((len(ra), [kh for kh in khung_chuan.get(k, [])]))
    if nd[1:] and not re.search(r"^\*\*Biểu đồ[^\n]*nhóm nhỏ", chu_ra, re.M):
        chen.append((len(ra), nd[1:]))
    # vẽ theo thứ tự xuất hiện để số biểu đồ tăng dần
    them_theo_vi_tri: Dict[int, List[str]] = {}
    for vi_tri, ds in sorted(chen, key=lambda x: x[0]):
        khoi: List[str] = []
        for kh in ds:
            if kh.loai == "bang":
                dem["Bảng"] += 1
                khoi += [f"**Bảng {so_ch}.{dem['Bảng']}. {kh.ten}**", "", _hang(kh.cot), _hang(["---"] * len(kh.cot))]
                khoi += [_hang(x + [""] * (len(kh.cot) - len(x))) for x in kh.dong] + [""]
                if kh.ghi_chu:
                    khoi += ["*Ghi chú:* " + " ".join(kh.ghi_chu), ""]
            else:
                khoi += _ve(kh, "Hình" if kh.loai == "hinh" else "Biểu đồ")
        them_theo_vi_tri.setdefault(vi_tri, []).extend(khoi)
    kq: List[str] = []
    for n3, dong in enumerate(ra + [None]):
        if n3 in them_theo_vi_tri:
            kq += them_theo_vi_tri[n3]
        if dong is not None:
            kq.append(dong)
    # đánh số lại theo thứ tự xuất hiện (bảng/hình/biểu đồ chèn giữa chừng)
    dem2 = {"Bảng": 0, "Hình": 0, "Biểu đồ": 0}
    so_moi: Dict[str, str] = {}
    for n3, dong in enumerate(kq):
        m = _TIEU_DE_BB.match(dong.strip())
        if m:
            dem2[m.group(1)] += 1
            cu, moi = f"{m.group(1)} {m.group(2)}.{m.group(3)}", f"{m.group(1)} {so_ch}.{dem2[m.group(1)]}"
            so_moi[cu] = moi
            kq[n3] = dong.replace(f"**{cu}.", f"**{moi}.", 1)
    for n3, dong in enumerate(kq):
        if dong.startswith("!["):
            m = re.match(r"^!\[(Hình|Biểu đồ) ([\d.]+)\]", dong)
            if m and f"{m.group(1)} {m.group(2)}" in so_moi:
                kq[n3] = dong.replace(f"[{m.group(1)} {m.group(2)}]", f"[{so_moi[m.group(1) + ' ' + m.group(2)]}]", 1)
    # sơ đồ chọn đối tượng (STROBE/CONSORT: luồng người tham gia trình bày ĐẦU TIÊN) lên ngay sau đoạn mở đầu
    i_h = next((n3 for n3, x in enumerate(kq) if re.match(r"^\*\*Hình \d+\.\d+\.\s.*(?:[Ss]ơ đồ|chọn)", x)), None)
    if i_h is not None:
        dau = i_h
        while dau > 0 and (not kq[dau - 1].strip() or kq[dau - 1].startswith("![")):
            dau -= 1
        cuoi = i_h + 1
        while cuoi < len(kq) and (not kq[cuoi].strip() or kq[cuoi].startswith("*Ghi chú")):
            cuoi += 1
        khoi = kq[dau:cuoi]
        kq = kq[:dau] + kq[cuoi:]
        vt = next((n3 for n3, x in enumerate(kq) if _TIEU_DE_BB.match(x.strip())), len(kq))
        kq = kq[:vt] + khoi + kq[vt:]
        dem3 = {"Hình": 0}
        for n3, x in enumerate(kq):
            m = re.match(r"^(\*\*Hình )\d+\.\d+(\.)", x)
            if m:
                dem3["Hình"] += 1
                kq[n3] = re.sub(r"^\*\*Hình \d+\.\d+\.", f"**Hình {so_ch}.{dem3['Hình']}.", x)
    _ve_lai_hinh_da_co(kq, ngu, out_dir, ve_anh, da_ve, bao_cao, loi_ve)
    if not any("Quy ước trình bày" in x for x in kq):
        vt = next((n3 for n3, x in enumerate(kq[1:], 1) if x.strip() and not x.startswith("#")), 1)
        kq.insert(vt + 1, "")
        kq.insert(vt + 2, GIOI_THIEU[GIOI_THIEU.index("Quy ước trình bày"):])
    moi_md = "\n".join(dong_goc[:bd] + kq + dong_goc[bd + len(ch):]) + ("\n" if md.endswith("\n") else "")
    return moi_md, loi_ve


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Khung biểu bảng chuẩn cho chương «Dự kiến kết quả».")
    ap.add_argument("--study", required=True)
    ap.add_argument("--kiem", action="store_true", help="chấm K9 trên đề cương nộp hiện có")
    ap.add_argument("--thay-chuong", action="store_true", help="thay chương «Dự kiến kết quả» của đề cương nộp")
    ap.add_argument("--nang-cap", action="store_true",
                    help="nâng cấp TẠI CHỖ chương «Dự kiến kết quả» soạn tay (giữ bảng của nhóm nghiên cứu)")
    ap.add_argument("--ghi", action="store_true", help="ghi thật (mặc định chỉ in)")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    if not out_dir.is_dir():
        print(f"⛔ không thấy {out_dir}")
        return 3
    md_p = out_dir / f"DE_CUONG_NOP_HOI_DONG_{a.study}.md"
    if a.kiem:
        if not md_p.is_file():
            print(f"⛔ chưa có {md_p.name}")
            return 2
        nc = nap_ngu_canh(out_dir, a.study)
        loi = kiem_bieu_bang(md_p.read_text(encoding="utf-8"), nc.thiet_ke, len(nc.muc_tieu), goc=out_dir,
                             bien_the=nc.bien_the)
        print(f"K9 biểu bảng — {a.study}: {'ĐẠT' if not loi else f'{len(loi)} lỗi'}")
        for x in loi:
            print(f"  ✗ {x}")
        print("Cần bác sĩ kiểm chứng.")
        return 0 if not loi else 1
    nc = nap_ngu_canh(out_dir, a.study)
    if not nc.ma_tran:
        print("⛔ chưa có ma trận mục tiêu – biến (_ma-tran-muc-tieu-bien.csv) — không dựng khung được")
        return 2
    if a.nang_cap or a.thay_chuong:
        if not md_p.is_file():
            print(f"⛔ chưa có {md_p.name}")
            return 2
        cu = md_p.read_text(encoding="utf-8")
    bao_cao: List[str] = []
    if a.nang_cap:
        moi, loi_ve = nang_cap_chuong(cu, nc, out_dir if a.ghi else None, ve_anh=a.ghi, bao_cao=bao_cao)
        for x in bao_cao:
            print(f"  · {x}")
    else:
        dong, loi_ve, nc = chuong_moi(out_dir, a.study, ve_anh=a.ghi)
        if not a.thay_chuong:
            print("\n".join(dong))
            return 0
        moi = thay_chuong(cu, dong)
    loi = kiem_bieu_bang(moi, nc.thiet_ke, len(nc.muc_tieu), goc=out_dir if a.ghi else None, bien_the=nc.bien_the)
    if not a.ghi:
        print(f"(chạy khô) chương mới · K9: {'ĐẠT' if not loi else loi}")
        return 0 if not loi else 1
    if loi_ve:
        print("⚠ không vẽ được: " + "; ".join(loi_ve))
    nhan = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    sao = out_dir / "_sao_luu" / f"{md_p.stem}.truoc-bieu-bang-{nhan}.md"
    sao.parent.mkdir(exist_ok=True)
    shutil.copy2(md_p, sao)
    md_p.write_text(moi, encoding="utf-8", newline="\n")
    print(f"✓ thay chương dự kiến kết quả · sao lưu {sao.relative_to(out_dir)}")
    try:
        import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

        SDC.xuat_word(out_dir, a.study, moi)
        print(f"✓ xuất lại {md_p.with_suffix('.docx').name}")
    except Exception as e:  # noqa: BLE001
        print(f"⚠ chưa xuất lại Word: {type(e).__name__}: {e}")
    print(f"K9: {'ĐẠT' if not loi else loi}")
    print("Cần bác sĩ kiểm chứng.")
    return 0 if not loi else 1


# Mô-đun họ phân tích dùng lại các hàm ở trên nên nhập ở cuối tệp: nhập ở đầu là vòng nhập chưa có gì để dùng.
import khung_ho_phan_tich as KHP  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
