#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ma trận MỤC TIÊU → BIẾN → CÂU HỎI → PHÂN TÍCH SAP — bộ kiểm dùng chung cho G3 · G5 · G6 · G10 · cầu nối SPSS/R.

Vì sao (bác sĩ duyệt 15/11/2026, sau kiểm đồng bộ xuyên cổng `audit/kiem-dong-bo-xuyen-cong-20261115.md` ở repo gốc):
không cổng nào đọc bộ biến của đề tài; G10 ghi ánh xạ mục tiêu→biến là «đối chiếu thủ công»; G5 thiếu bộ biến thì rơi
về bộ mẫu chung; cầu nối SPSS/R báo «✓ 400 ô khớp» trên bộ biến SAI; G6 đoán vai trò biến bằng từ khoá. Giả lập trung
thực ZZSIM-DONGBO-TUANTHU-THA-20261115 đo được: thiếu 2 yếu tố của Mục tiêu 2 + kết cục chính nhị phân khai kiểu `text`
— KHÔNG công cụ nào bắt. Công cụ này là MỐI NỐI máy-kiểm-được giữa mục tiêu (G1), bộ biến (`_bo-bien-rieng.csv`, G3),
công cụ/phiếu, SAP (G4), từ điển G5 và tệp SPSS/R.

Tệp `exports/<mã>/_ma-tran-muc-tieu-bien.csv` (UTF-8, có/không BOM), mỗi dòng một khái niệm của một mục tiêu:

  muc_tieu       số thứ tự mục tiêu trong gate_params.G1.objectives (1, 2, …)
  khai_niem      khái niệm/yếu tố NGUYÊN VĂN như mục tiêu nêu (vd «số lần dùng thuốc/ngày»)
  vai_tro        ket_cuc_chinh · ket_cuc_phu · phoi_nhiem · yeu_to · hiep_bien · phan_tang · thoi_gian · su_kien ·
                 mo_ta · ton_hai · cum · trong_so
  bien           tên biến trong `_bo-bien-rieng.csv` (hoặc biến phái sinh trong `_bien-phai-sinh.csv`)
  kieu           nhi_phan · danh_dinh · thu_tu · lien_tuc · dem · ngay · thoi_gian_den_su_kien · van_ban
  cau_hoi        mã câu trên phiếu/công cụ (vd «C3», «TT1») hoặc nguồn khác (hồ sơ bệnh án, HIS…)
  cong_cu        tên công cụ/nguồn đo
  phan_tich_sap  mục SAP dùng biến (vd «§4», «§5»)
  ghi_chu        tự do

MT-13 (lỗi): dòng vai «mo_ta» mà cột phan_tich_sap trỏ SAP §15 (tổn hại) — biến tổn hại phải khai vai «ton_hai».

MT-16 (lỗi): dòng vai «dinh_nghia_thay_the» có khái niệm không trùng dòng kết cục chính/phơi nhiễm/yếu tố/hiệp biến nào.

MT-12 (cảnh báo): nguồn người duyệt của bộ biến — `G3_BO_BIEN_SO_<mã>.md` (tools/bang_bien_g3.py soạn, PI duyệt)
hoặc bảng biến số của đề cương nộp.

Mức: `loi` chặn (cổng giữ REVIEW / cầu nối từ chối xuất), `canh_bao` chỉ báo. Không đo được KHÔNG BAO GIỜ là «đạt».
Chỉ ĐỌC và BÁO — không sửa tệp nào, trừ lệnh `mau --ghi` (dựng KHUNG khi chưa có tệp; không ghi đè).

Lệnh:
  python tools/ma_tran_muc_tieu_bien.py kiem --study <mã> [--json]   mã 0 ĐẠT · 1 CHƯA ĐẠT · 2 KHÔNG CÓ/KHÔNG ĐO ĐƯỢC
  python tools/ma_tran_muc_tieu_bien.py mau --study <mã> [--ghi]     khung từ mục tiêu G1 (bien = [CẦN …])

Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

try:  # stdout UTF-8 trên Windows (cp1252 làm vỡ tiếng Việt)
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except (AttributeError, ValueError):
    pass

BASE = Path(__file__).resolve().parent.parent

TEP_MA_TRAN = "_ma-tran-muc-tieu-bien.csv"
TEP_BO_BIEN = "_bo-bien-rieng.csv"
TEP_PHAI_SINH = "_bien-phai-sinh.csv"
COT = ("muc_tieu", "khai_niem", "vai_tro", "bien", "kieu", "cau_hoi", "cong_cu", "phan_tich_sap", "ghi_chu")
COT_BAT_BUOC = ("muc_tieu", "khai_niem", "vai_tro", "bien", "kieu")

#: 22/11/2026: «dinh_nghia_thay_the» — biến mang định nghĩa thay thế (khai trước khi xem dữ liệu, kèm căn cứ ở cột
#: cong_cu) của dòng cùng khái niệm; SAP §9 chép cụ thể, G6 chạy phân tích độ nhạy (tools/dinh_nghia_thay_the.py).
#: «tuan_thu_de_cuong» — biến 0/1 xác định quần thể theo đề cương (per-protocol) của RCT; định nghĩa ở cong_cu.
#: 23/11/2026: «bo_ghep» — MÃ BỘ GHÉP của bệnh–chứng ghép cặp cá thể (mỗi bộ = một ca + các chứng ghép với ca đó); G6
#: chạy hồi quy logistic có điều kiện theo biến này. «bien_ghep» — BIẾN DÙNG ĐỂ GHÉP (vd giới, tuổi): không vào mô
#: hình có điều kiện (hằng/gần hằng trong bộ) nhưng là biến dự báo của mô hình gán đa trị (Seaman & Keogh 2015,
#: PMID 26237003).
#: 05/12/2026 (M7 bước 3 — trước–sau ghép cặp): «do_truoc» — LẦN ĐO TRƯỚC của một kết cục trên CÙNG người (kết cục
#: ở dòng ket_cuc_chinh/ket_cuc_phu là lần đo sau). Ghép với kết cục cùng mục tiêu, cùng khái niệm, cùng kiểu (MT-13);
#: G6 dùng cặp này cho phân tích ghép cặp (t ghép cặp / McNemar + Newcombe), không đưa vào mô hình như hiệp biến.
#: 05/12/2026: «ton_hai» — biến TỔN HẠI (biến cố bất lợi, SAP §15; CONSORT 2025 mục 27, SPIRIT 2025 mục 17): xảy
#: ra SAU phân bổ nên KHÔNG vào bảng đặc điểm nền (CONSORT 2025 mục 25) hay «biến mô tả đặc điểm mẫu» của SAP §3;
#: SAP §15 liệt kê, G6 tóm tắt theo nhóm. Trước đây phải mượn vai «mo_ta» ⇒ biến tổn hại lọt vào Bảng 1.
#: 06/12/2026 (G6 phương án b — trọn vòng đo lặp): «lan_do» — một LẦN ĐO LẶP SỚM HƠN của kết cục trên cùng người, dữ
#: liệu dạng RỘNG (mỗi lần đo một cột). Khai theo THỨ TỰ lịch đo (sớm → muộn); dòng ket_cuc_chinh/ket_cuc_phu cùng mục
#: tiêu, khái niệm, kiểu là LẦN ĐO CUỐI. Số cột (lan_do + kết cục) phải bằng số thời điểm G1 khai (MT-14); G6 chuyển
#: dạng rộng → dài theo đúng thứ tự này cho mô hình hỗn hợp, không đoán cột theo tên biến.
#: 06/12/2026 (G6 phương án b — trọn vòng đồng thuận, M5): «phep_do_so_sanh» — giá trị đo bằng PHƯƠNG PHÁP SO SÁNH
#: (tham chiếu đang dùng) trên cùng người, cùng đại lượng với kết cục chính (giá trị đo bằng phương pháp cần đánh giá).
#: G6 lấy cặp này cho Bland–Altman + ICC(A,1) (hiệu = kết cục chính − phép đo so sánh), không đưa vào mô hình như hiệp
#: biến và không đoán cặp theo tên biến.
#: 08/12/2026 (việc 3 — trọn vòng thử nghiệm một nhánh): «giai_doan» — GIAI ĐOẠN TUYỂN (1/2) của thiết kế hai giai đoạn
#: Simon. G6 đếm số đáp ứng giai đoạn 1 theo cột này để áp quy tắc dừng đã khoá và suy luận theo thứ tự giai đoạn
#: (Koyama & Chen 2008, PMID 17960777); không đưa vào mô hình như hiệp biến, không vào Bảng 1.
#: 10/12/2026 (YC-06 — trọn vòng ngẫu nhiên Mendel hai mẫu): mỗi dòng dữ liệu là MỘT biến thể di truyền (thống kê tóm
#: tắt hai GWAS). Kết cục chính = β SNP–kết cục, phơi nhiễm = β SNP–phơi nhiễm; ba vai cấu trúc ghép cặp các cột đó:
#: «ma_bien_the» (mã SNP — khoá dòng, kiểm trùng), «sai_so_phoi_nhiem» (SE của β SNP–phơi nhiễm), «sai_so_ket_cuc» (SE
#: của β SNP–kết cục). G6 lấy năm cột của IVW/MR-Egger/trung vị theo đúng các vai này, không đoán theo tên biến; không
#: biến nào trong ba vai vào mô hình như hiệp biến hay vào Bảng 1.
#: 17/12/2026 (loại 8/23 — trọn vòng ca–thuần tập): «tieu_thuan_tap» — CỜ TIỂU THUẦN TẬP 0/1 của thiết kế ca–thuần tập
#: (1 = người được chọn ngẫu nhiên vào tiểu thuần tập lúc vào, không phụ thuộc tình trạng bệnh; 0 = ca phát sinh ngoài
#: tiểu thuần tập). G6 dựng tập nguy cơ có trọng số Prentice/Barlow theo cột này (Barlow 1999, PMID 10580779); không đưa
#: vào mô hình như hiệp biến, không vào Bảng 1 (Bảng 1 chỉ trình bày trong tiểu thuần tập — Sharp 2014, PMID 24972092).
VAI_TRO = frozenset({"ket_cuc_chinh", "ket_cuc_phu", "phoi_nhiem", "yeu_to", "hiep_bien", "phan_tang", "thoi_gian",
                     "su_kien", "mo_ta", "cum", "trong_so", "dinh_nghia_thay_the", "tuan_thu_de_cuong", "bo_ghep",
                     "bien_ghep", "do_truoc", "ton_hai", "lan_do", "phep_do_so_sanh", "giai_doan", "ma_bien_the",
                     "sai_so_phoi_nhiem", "sai_so_ket_cuc", "tieu_thuan_tap"})
KIEU = frozenset({"nhi_phan", "danh_dinh", "thu_tu", "lien_tuc", "dem", "ngay", "thoi_gian_den_su_kien", "van_ban"})

#: Mốc luật (bác sĩ duyệt). Cổng đã KÝ trước mốc (G4 hoặc G10) không bị hạ cấp ở G3 — luật mới không hạ cấp quyết
#: định đã ký; G5 vẫn đòi ma trận trước khi khoá dữ liệu.
MOC_LUAT = "2026-11-15"

#: «§15» đứng riêng (không khớp §150, §1.5): mục tổn hại của SAP
_TRO_SAP_15 = re.compile(r"§\s*15(?![0-9.])")

TRANG_THAI_DAT = "DAT"
TRANG_THAI_CHUA_DAT = "CHUA_DAT"
TRANG_THAI_KHONG_CO = "KHONG_CO"

_O_TRONG = re.compile(r"^\s*(\[\s*C[ẦA]N|\[\s*REQUIRE|TBD\b|TODO\b|\?+\s*$|—\s*$|-\s*$)", re.IGNORECASE)
_MA_CAU_HOI = re.compile(r"^[A-Za-z]{1,4}\d{1,3}[a-z]?$")
_TU_DUNG = frozenset("""cua ve cac mot so nguoi benh nhan la va cho theo voi trong tai o nhung duoc co khong
the cac_yeu_to muc do tinh trang""".split())


# ───────────────────────────── tiện ích chung ─────────────────────────────
def bo_dau(s: Any) -> str:
    """Chuẩn hoá để so khái niệm: bỏ dấu, đ→d, chữ thường, gộp khoảng trắng."""
    t = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    return re.sub(r"\s+", " ", t).strip()


def _tu(s: Any) -> List[str]:
    return [w for w in re.findall(r"[a-z0-9]+", bo_dau(s)) if w not in _TU_DUNG and (len(w) > 1 or w.isdigit())]


def _trong(v: Any) -> bool:
    s = str(v or "").strip()
    return not s or bool(_O_TRONG.match(s))


def _doc_csv(p: Path) -> Tuple[Optional[List[Dict[str, str]]], Optional[List[str]], Optional[str]]:
    """(dòng, tiêu đề, lỗi) — tệp vắng ⇒ (None, None, None)."""
    if not p.is_file():
        return None, None, None
    try:
        with p.open(encoding="utf-8-sig", newline="") as fh:
            r = csv.DictReader(fh)
            dong = [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in r]
            return dong, [(c or "").strip() for c in (r.fieldnames or [])], None
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        return None, None, f"không đọc được {p.name}: {type(e).__name__}"


def doc_meta(out_dir: Path) -> Dict[str, Any]:
    try:
        m = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return m if isinstance(m, dict) else {}


def _gp(meta: Mapping[str, Any], cong: str) -> Dict[str, Any]:
    g = (meta.get("gate_params") or {}).get(cong) if isinstance(meta, Mapping) else None
    return g if isinstance(g, dict) else {}


def muc_tieu_g1(meta: Mapping[str, Any]) -> List[str]:
    """Danh sách mục tiêu đã chốt (gate_params.G1.objectives, rồi study_meta.objectives)."""
    ds = meta.get("objectives") or _gp(meta, "G1").get("objectives") or []
    if isinstance(ds, str):
        ds = [ds]
    return [str(x).strip() for x in ds if isinstance(x, (str, int, float)) and str(x).strip() and not _trong(x)]


_LOAI_KET_CUC = (
    ("thu_tu", ("thu tu", "thu hang", "thu bac", "ordinal", "likert")),
    ("thoi_gian_den_su_kien", ("thoi gian den", "time-to-event", "time to event", "song con")),
    ("nhi_phan", ("nhi phan", "binary", "dichotom")),
    ("dem", ("dem", "count")),
    ("lien_tuc", ("lien tuc", "continuous")),
    ("danh_dinh", ("danh dinh", "nominal", "categorical")),
)


def kieu_ket_cuc_g1(meta: Mapping[str, Any]) -> Optional[str]:
    """Loại dữ liệu kết cục chính đã chốt ở G1 → mã kiểu của ma trận (None = không suy được / mơ hồ).

    Chỉ đọc MỆNH ĐỀ CHÍNH (trước «;», «—», «(»): «Thứ hạng (ordinal) 5 mức…; ngưỡng nhị phân thứ cấp» là THỨ BẬC,
    không phải nhị phân (sửa theo thẩm định #268 — bản cũ khớp «nhị phân» trước, khiến C1a không bao giờ đạt ma trận).
    Mệnh đề chính mang HAI loại trở lên ⇒ None (cảnh báo MT-05, không đoán)."""
    po = _gp(meta, "G1").get("primary_outcome")
    raw = ""
    if isinstance(po, Mapping):
        raw = str(po.get("type") or po.get("scale_type") or po.get("data_type") or "")
    raw = raw or str(_gp(meta, "G1").get("primary_outcome_type") or meta.get("primary_outcome_type") or "")
    if not bo_dau(raw):
        return None
    chinh = bo_dau(re.split(r"[;—–]|\s-\s", raw, maxsplit=1)[0])
    # «Thứ hạng (ordinal)» — ngoặc ngay sau tên loại là chú thích của chính nó, giữ lại
    thay_the = [ma for ma, khoa in _LOAI_KET_CUC if any(re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", chinh)
                                                         for k in khoa)]
    if len(thay_the) == 1:
        return thay_the[0]
    if "thu_tu" in thay_the and set(thay_the) <= {"thu_tu", "danh_dinh"}:
        return "thu_tu"
    return None


_TU_BAO_DANH_SACH = re.compile(r"(?:các |một số )?(?:yếu tố|yếu tố liên quan|đặc điểm|biến|chỉ số|khía cạnh|lĩnh vực)"
                               r"[^:]{0,80}:\s*|(?:bao gồm|gồm|gồm có)\s+", re.IGNORECASE)


def tach_yeu_to(muc_tieu: str) -> List[str]:
    """Các yếu tố mục tiêu LIỆT KÊ TƯỜNG MINH — chỉ khi có TỪ BÁO danh sách («…yếu tố/đặc điểm/biến…:», «gồm», «bao
    gồm»).

    Sửa theo thẩm định #268: bản cũ cắt ở dấu «:» bất kỳ nên tiền tố «MT1 (mô tả): Xác định … tại Trung tâm Khám bệnh,
    Điều trị theo yêu cầu C1, Bệnh viện Quân y 175» biến tên cơ sở thành «yếu tố» bắt buộc. Nay: bỏ tiền tố «MT1 (…):»
    / «Mục tiêu 1:», chỉ tách phần sau từ báo, dừng ở «tại …», «(», «—». Không có từ báo ⇒ [] (mục tiêu chỉ cần ≥ 1
    dòng). Tách theo «,» «;» «và» «hoặc» «and» «or»."""
    s = str(muc_tieu or "")
    s = re.sub(r"^\s*(?:m[ụu]c ti[êe]u\s*\d+|mt\s*\d+)\s*(?:\([^)]{0,40}\))?\s*[:.\-–]\s*", "", s, flags=re.IGNORECASE)
    m = _TU_BAO_DANH_SACH.search(s)
    if not m:
        return []
    phan = s[m.end():]
    phan = re.split(r"\s+tại\s+|\(|\s[—–]\s|\.\s", phan, maxsplit=1)[0]
    ra = []
    for x in re.split(r"[,;]|\s+(?:và|hoặc|and|or)\s+", phan.strip().rstrip(".")):
        x = re.sub(r"^\s*(?:các|một số|mức độ)\s+", "", x.strip(), flags=re.IGNORECASE).strip(" .()")
        if len(_tu(x)) >= 1:
            ra.append(x)
    return ra


def khop_khai_niem(yeu_to: str, khai_niem: str) -> bool:
    """Yếu tố của mục tiêu có được MỘT dòng ma trận phủ đúng không (bỏ dấu, so HAI CHIỀU).

    Sửa theo thẩm định #268: bản cũ nhận chuỗi con một chiều ⇒ khái niệm «thuốc» phủ cả «số loại thuốc», «tác dụng phụ
    của thuốc»; khái niệm là NGUYÊN câu mục tiêu phủ mọi yếu tố (xanh giả). Nay đòi ≥ 60 % từ của yếu tố có trong khái
    niệm VÀ ≥ 40 % từ của khái niệm thuộc yếu tố."""
    ta, tb = set(_tu(yeu_to)), set(_tu(khai_niem))
    if not ta or not tb:
        return False
    chung = len(ta & tb)
    return chung / len(ta) >= 0.6 and chung / len(tb) >= 0.4


#: 23/12/2026: PI khai ở G3 kết cục phụ nào dựa trên biến nào — {"ket_cuc", "bien": [...], "cach_phan_tich"} — hoặc vì
#: sao đề tài này không phân tích — {"ket_cuc", "ly_do_khong_phan_tich"}. Dùng khi chữ của G1 không trùng khái niệm của
#: ma trận (ICC, độ nhạy tại ngưỡng, mô hình trội… tính từ chính các biến đã có).
KHOA_KHAI_KET_CUC_PHU = "ket_cuc_phu_khai"


def _diem_ket_cuc_phu(ten: str, r: Mapping[str, str]) -> float:
    """Mức khớp giữa một kết cục phụ G1 và một dòng ma trận: 3 khi G1 gọi đúng tên biến; 2 khi hai chữ khớp nhau
    (`khop_khai_niem`); với dòng đã khai vai ket_cuc_phu, phần từ của khái niệm nằm trong câu mô tả (từ 0,6 trở lên —
    G1 thường viết cả định nghĩa lẫn mẫu số nên câu dài hơn khái niệm nhiều lần); 0 khi không khớp."""
    bien = str(r.get("bien") or "").strip()
    if _trong(bien) or r.get("vai_tro") == "ket_cuc_chinh":
        return 0.0
    if re.search(rf"(?<![A-Za-z0-9_]){re.escape(bien)}(?![A-Za-z0-9_])", ten):
        return 3.0
    khai = str(r.get("khai_niem") or "")
    if khop_khai_niem(ten, khai):
        return 2.0
    tb = set(_tu(khai))
    phan = len(tb & set(_tu(ten))) / len(tb) if len(tb) >= 2 else 0.0
    return phan if r.get("vai_tro") == "ket_cuc_phu" and phan >= 0.6 else 0.0


_NHOM_LINH_VUC_RE = re.compile(
    r"(\d{1,2})\s+(lĩnh vực|khía cạnh|thành phần|cấu phần|miền)\s+([A-Z])\s*[-–—]\s*([A-Z])\b")


def _dong_theo_linh_vuc(ten: str, dong: Sequence[Mapping[str, str]]) -> List[Mapping[str, str]]:
    """Kết cục viết «theo 6 lĩnh vực A-F» ⇒ sáu dòng «… lĩnh vực A …» tới «… lĩnh vực F …»; thiếu một chữ, hoặc số nêu
    không bằng số chữ, thì trả rỗng để người đọc đối chiếu (26/12/2026: có bộ biến số đủ mọi biến điểm
    lĩnh vực mà máy vẫn báo kết cục «chưa ghép được»)."""
    m = _NHOM_LINH_VUC_RE.search(ten)
    if not m:
        return []
    so, danh_tu, dau, cuoi = int(m.group(1)), m.group(2), ord(m.group(3)), ord(m.group(4))
    ra: List[Mapping[str, str]] = []
    for ma in range(dau, cuoi + 1):
        khop = [r for r in dong if not _trong(r.get("bien")) and r.get("vai_tro") != "ket_cuc_chinh"
                and re.search(rf"{danh_tu} {chr(ma)}(?![A-Za-zÀ-ỹ0-9])", str(r.get("khai_niem") or ""))]
        if not khop:
            return []
        ra += khop
    return ra if so == cuoi - dau + 1 else []


def doi_chieu_ket_cuc_phu(dong: Sequence[Mapping[str, str]], meta: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Mỗi kết cục phụ G1 đã chốt ⇒ {ten, bien: [(tên, kiểu)], cach, ly_do, la, trang_thai}.

    trang_thai: «co_bien» (PI khai biến ở G3, hoặc ma trận có dòng khớp) · «khong_phan_tich» (PI khai lý do) ·
    «chua_co». Lời khai của PI thắng việc ghép chữ; `la` là tên biến PI khai mà ma trận không có. Khi ghép chữ, mỗi dòng
    vai ket_cuc_phu về đúng kết cục khớp NHẤT; kết cục còn trống mới nhận dòng vai khác cùng khái niệm (vd biến cố bất
    lợi vai ton_hai)."""
    import khung_de_tai as KD  # noqa: PLC0415 — import lười, tránh vòng import

    ten_phu = KD.danh_sach(_gp(meta, "G1").get("secondary_outcomes"))
    khai = {bo_dau(x.get("ket_cuc")).strip(): x for x in _gp(meta, "G3").get(KHOA_KHAI_KET_CUC_PHU) or []
            if isinstance(x, Mapping)}
    kieu = {str(r.get("bien") or "").strip(): str(r.get("kieu") or "") for r in dong if not _trong(r.get("bien"))}
    ra: List[Dict[str, Any]] = []
    for ten in ten_phu:
        k = khai.get(bo_dau(ten).strip()) or {}
        ly_do = "" if _trong(k.get("ly_do_khong_phan_tich")) else str(k["ly_do_khong_phan_tich"]).strip()
        bien = [str(b).strip() for b in k.get("bien") or [] if str(b).strip()] if not ly_do else []
        ra.append({"ten": ten, "bien": [(b, kieu[b]) for b in bien if b in kieu],
                   "cach": "" if _trong(k.get("cach_phan_tich")) else str(k["cach_phan_tich"]).strip(),
                   "ly_do": ly_do or None, "la": [b for b in bien if b not in kieu]})

    def them(o: Dict[str, Any], r: Mapping[str, str]) -> None:
        b = str(r["bien"]).strip()
        if (b, kieu[b]) not in o["bien"]:
            o["bien"].append((b, kieu[b]))

    cho = [o for o in ra if not (o["bien"] or o["la"] or o["ly_do"])]
    # biến của kết cục CHÍNH có thể xuất hiện lại ở vai khác (vd đơn vị hiệu quả của phân tích kinh tế): chỉ ghép khi G1
    # gọi đúng tên biến, không ghép vì trùng vài chữ
    chinh = {str(r.get("bien") or "").strip() for r in dong if r.get("vai_tro") == "ket_cuc_chinh"}
    for r in dong:
        diem = [_diem_ket_cuc_phu(o["ten"], r) for o in cho] if r.get("vai_tro") == "ket_cuc_phu" else []
        if str(r.get("bien") or "").strip() in chinh:
            diem = [d if d >= 3 else 0.0 for d in diem]
        for o, d in zip(cho, diem):
            if d and d == max(diem):
                them(o, r)
    for o in [x for x in cho if not x["bien"]]:
        for r in dong:
            if r.get("vai_tro") != "ket_cuc_phu" and _diem_ket_cuc_phu(o["ten"], r):
                them(o, r)
        for r in _dong_theo_linh_vuc(o["ten"], dong) if not o["bien"] else ():
            them(o, r)
    for o in ra:
        o["trang_thai"] = "khong_phan_tich" if o["ly_do"] else "co_bien" if o["bien"] and not o["la"] else "chua_co"
    return ra


def khong_phan_tich(meta: Mapping[str, Any]) -> Dict[str, str]:
    """{tên kết cục phụ đã bỏ dấu: lý do} mà PI khai ở G3 là đề tài này không phân tích (30/12/2026). MỘT chỗ cho đề
    cương nộp, gói đạo đức G2 và bản đăng ký: trước đây cả ba vẫn hứa kết cục ấy như mọi kết cục phụ khác."""
    return {bo_dau(x.get("ket_cuc")).strip(): str(x["ly_do_khong_phan_tich"]).strip().rstrip(".")
            for x in _gp(meta, "G3").get(KHOA_KHAI_KET_CUC_PHU) or []
            if isinstance(x, Mapping) and not _trong(x.get("ly_do_khong_phan_tich"))}


KHONG_CO_KET_CUC_PHU = "Không có: đề tài không phân tích kết cục phụ nào"


def ket_cuc_phu_bo(meta: Mapping[str, Any]) -> List[Tuple[str, str]]:
    """[(tên như G1 ghi, lý do)] của kết cục phụ PI khai không phân tích."""
    import khung_de_tai as KD  # noqa: PLC0415 — import lười, tránh vòng import

    bo = khong_phan_tich(meta)
    return [(t, bo[bo_dau(t).strip()]) for t in KD.danh_sach(_gp(meta, "G1").get("secondary_outcomes"))
            if bo_dau(t).strip() in bo]


def ket_cuc_phu_dang_ky(ten_phu: Any, meta: Mapping[str, Any]) -> List[Any]:
    """Kết cục phụ cho BẢN ĐĂNG KÝ. Chưa đăng ký thì bỏ mục PI khai không phân tích (mục 20 của WHO TRDS ghi điều sẽ
    đo), bỏ hết thì nói rõ là không có chứ không để trống. Đã có mã đăng ký thì giữ tên kèm lý do: bản đã công khai chỉ
    được sửa bằng lần cập nhật có ghi vết."""
    import khung_de_tai as KD  # noqa: PLC0415 — import lười, tránh vòng import

    ds = list(ten_phu) if isinstance(ten_phu, (list, tuple)) else KD.danh_sach(ten_phu)
    bo = khong_phan_tich(meta)
    if not any(bo_dau(t).strip() in bo for t in ds):
        return ds
    if not _trong(_gp(meta, "G2").get("registration_id")):
        return [f"{t} (bỏ khỏi phân tích, lý do: {bo[k]})" if (k := bo_dau(t).strip()) in bo else t for t in ds]
    return [t for t in ds if bo_dau(t).strip() not in bo] or [KHONG_CO_KET_CUC_PHU]


#: lý do dựa trên kết quả: bỏ kết cục đã định vì «không có ý nghĩa» là báo cáo chọn lọc
_LY_DO_THEO_KET_QUA = re.compile(r"\bp\s*[=<>≤≥]\s*[01]?[.,]\d|ý nghĩa thống kê|không (?:thấy|có) (?:sự )?khác biệt|"
                                 r"kết quả (?:âm tính|không như|trái)", re.I)


def _mt15(dong: Sequence[Mapping[str, str]], meta: Mapping[str, Any], thiet_ke: str) -> List[Dict[str, str]]:
    """MT-15 (23/12/2026): kết cục phụ G1 không có biến ở bộ biến số ⇒ dữ liệu không được thu, tới G6 không còn gì để
    phân tích (đo 60 kịch bản giả lập: 48 kịch bản hứa kết cục phụ mà không cổng nào hỏi biến). LỖI khi đếm thấy thiếu
    biến; đủ số biến mà chữ chưa khớp ⇒ chỉ cảnh báo, người đọc đối chiếu."""
    if thiet_ke == "qualitative":
        return []
    dc = doi_chieu_ket_cuc_phu(dong, meta)
    chon_loc = [f"«{x['ten'][:60]}»" for x in dc if x["ly_do"] and _LY_DO_THEO_KET_QUA.search(x["ly_do"])]
    if chon_loc:
        return [_van_de("MT-15", "loi", f"bỏ kết cục phụ {', '.join(chon_loc)} với lý do dựa trên kết quả: kết cục đã "
                                        "định trước thì phải phân tích và báo cáo dù kết quả ra sao; lý do hợp lệ là "
                                        "không thu được, không đo được, hoặc đã trình sửa đổi trước khi xem số liệu")]
    la = [f"«{x['ten'][:60]}» khai biến {', '.join(x['la'])}" for x in dc if x["la"]]
    if la:
        return [_van_de("MT-15", "loi", f"gate_params.G3.{KHOA_KHAI_KET_CUC_PHU}: ma trận không có biến đã khai — "
                                        + "; ".join(la))]
    thieu = [x["ten"] for x in dc if x["trang_thai"] == "chua_co"]
    if not thieu:
        return []
    phu = {str(r.get("bien")) for r in dong if r.get("vai_tro") == "ket_cuc_phu" and not _trong(r.get("bien"))}
    khac = sum(1 for x in dc if x["trang_thai"] == "khong_phan_tich"
               or (x["bien"] and not phu & {b for b, _ in x["bien"]}))
    ten = "; ".join(f"«{x[:90]}»" for x in thieu)
    if len(phu) + khac >= len(dc):
        return [_van_de("MT-15", "canh_bao", f"kết cục phụ G1 chưa ghép được bằng chữ với biến nào: {ten} — ma "
                                             f"trận có {len(phu)} biến phụ ({', '.join(sorted(phu))}) cho {len(dc)} "
                                             "kết cục phụ; "
                                             f"đối chiếu, khai ở gate_params.G3.{KHOA_KHAI_KET_CUC_PHU} "
                                             "hoặc gọi đúng tên biến ở SAP §2")]
    return [_van_de("MT-15", "loi", f"kết cục phụ G1 chưa có biến nào trong ma trận: {ten} — thêm dòng "
                                    "vai_tro=ket_cuc_phu cho từng kết cục, bỏ kết cục khỏi G1 nếu không đo, hoặc PI "
                                    f"khai gate_params.G3.{KHOA_KHAI_KET_CUC_PHU} (biến và cách phân tích, hoặc lý do "
                                    "không phân tích)")]


# ───────────────────────────── bộ biến & kiểu ─────────────────────────────
def doc_bo_bien(out_dir: Path) -> Tuple[Optional[Dict[str, Dict[str, str]]], Optional[str]]:
    dong, _, loi = _doc_csv(Path(out_dir) / TEP_BO_BIEN)
    if loi:
        return None, loi
    if dong is None:
        return None, None
    return {r.get("Variable / Field Name", ""): r for r in dong if r.get("Variable / Field Name")}, None


#: Thuộc tính một trường REDCap đi tới SPSS/R hoặc tới phiếu nhập (bác sĩ 15/11/2026: «mỗi biến đều có các thuộc tính
#: … phải luôn đồng bộ và thống nhất»): kiểu trường, nhãn (→ nhãn biến), lựa chọn (→ nhãn giá trị), kiểu kiểm + min/max
#: (→ khoảng hợp lệ), điều kiện hiện, chú thích («Tên SPSS:» → tên biến), cờ định danh, bắt buộc.
COT_THUOC_TINH = (
    "Field Type", "Field Label", "Choices, Calculations, OR Slider Labels",
    "Text Validation Type OR Show Slider Number", "Text Validation Min", "Text Validation Max",
    "Branching Logic (Show field only if...)", "Field Annotation", "Identifier?", "Required Field?",
)


def _chuan_thuoc_tinh(cot: str, v: Any) -> str:
    """Chuẩn hoá ĐÚNG như run_g5_auto.nap_bo_bien_rieng (để phép so không báo lệch giả do G5 tự chuẩn hoá)."""
    v = str(v or "").strip()
    if cot == "Field Type":
        return v.lower()
    if cot == "Required Field?":
        return "y" if v.lower() in ("y", "yes", "1", "true") else "n"
    if cot == "Identifier?":
        return "y" if v.lower() in ("y", "yes", "1", "true") else ""
    return v


_TEN_GON_COT = {"Choices, Calculations, OR Slider Labels": "Choices",
                "Text Validation Type OR Show Slider Number": "Text Validation Type",
                "Branching Logic (Show field only if...)": "Branching Logic"}


def lech_thuoc_tinh(a: Mapping[str, Any], b: Mapping[str, Any]) -> List[str]:
    """Các cột thuộc tính KHÁC nhau giữa hai dòng REDCap của CÙNG một biến (bộ biến G3 ↔ từ điển G5)."""
    return [c for c in COT_THUOC_TINH if _chuan_thuoc_tinh(c, a.get(c)) != _chuan_thuoc_tinh(c, b.get(c))]


def doc_phai_sinh(out_dir: Path) -> Dict[str, Dict[str, str]]:
    dong, _, _ = _doc_csv(Path(out_dir) / TEP_PHAI_SINH)
    return {r.get("ten_bien", ""): r for r in (dong or []) if r.get("ten_bien")}


def _so_lua_chon(choices: str) -> int:
    return len([x for x in str(choices or "").split("|") if x.strip()])


_GIU_CHO_K = re.compile(r"(?:(?<=_)|^)k(?=_|$)")


def _co_bien_nguon(ten: str, bo_bien: Mapping[str, Any], phai_sinh: Mapping[str, Any]) -> bool:
    """Biến nguồn có thật. Quy ước LẶP «_k» của `_bien-phai-sinh.csv` (cột lap_k — vd `uacr_k_ngay` = `uacr_1_ngay` …
    `uacr_4_ngay`, `creat_k_gt`): đạt khi ít nhất một bản mở rộng k = 1…12 có trong bộ biến hoặc là biến phái sinh
    (15/11/2026 — BTM `nhom_a` bị báo «biến không có» oan vì bộ kiểm đọc `uacr_k_ngay` như một tên trường)."""
    if ten in bo_bien or ten in phai_sinh:
        return True
    if not _GIU_CHO_K.search(ten):
        return False
    return any(_GIU_CHO_K.sub(str(k), ten) in bo_bien or _GIU_CHO_K.sub(str(k), ten) in phai_sinh
               for k in range(1, 13))


def cot_ao_nhom_lap(out_dir: Path, bo_bien: Mapping[str, Mapping[str, str]]) -> Dict[str, Mapping[str, str]]:
    """Cột rộng ẢO của nhóm kết quả lặp dạng dài (`_nhom-lap.csv`, 12/12/2026): trường dài `creat_gt` của form lặp
    sinh `creat_1_gt` … `creat_<so_o>_gt` (đặt tên bằng `bien_phai_sinh.ten_rong`), mỗi cột mang thuộc tính trường gốc.
    CHỈ dùng để xác nhận NGUỒN của biến phái sinh (MT-08) — mẫu nhập và từ điển G5 vẫn là trường dài. Vì sao: BTM G3 v2
    (CAPA-20261212-01) ghi mọi kết quả creatinin/UACR dạng dài; công thức `egfr_k` đọc `creat_k_gt` (cột ảo do lệnh
    `xoay` dựng) mà MT-08 báo «biến không có trong bộ biến» oan. Không có tệp nhóm lặp ⇒ {}; tệp khai sai ⇒ {} (lỗi
    khai báo do `bien_phai_sinh.py kiem` báo riêng, không báo trùng ở đây)."""
    if not bo_bien or not (Path(out_dir) / "_nhom-lap.csv").is_file():
        return {}
    thu_muc = str(Path(__file__).resolve().parent)
    if thu_muc not in sys.path:
        sys.path.insert(0, thu_muc)
    import bien_phai_sinh as BPS  # noqa: PLC0415 — nạp muộn: chỉ đề tài có nhóm lặp mới cần

    try:
        nhom_lap = BPS.doc_nhom_lap(Path(out_dir))
    except BPS.LoiCongThuc:
        return {}
    ra: Dict[str, Mapping[str, str]] = {}
    for nl in nhom_lap.values():
        for ten, r in bo_bien.items():
            if str(r.get("Form Name") or "").strip() != nl.form or not ten.startswith(nl.nhom + "_"):
                continue
            for k in range(1, nl.so_o + 1):
                ra[BPS.ten_rong(nl.nhom, k, ten)] = r
    return ra


def kieu_hop_le_cua_bien(row: Mapping[str, str], *, phai_sinh: bool = False) -> frozenset:
    """Các kiểu ma trận tương thích với một trường REDCap (hoặc biến phái sinh)."""
    if phai_sinh:
        k = bo_dau(row.get("kieu"))
        nhan = str(row.get("nhan_gia_tri") or "")
        if "nhi phan" in k or "binary" in k or (nhan and _so_lua_chon(nhan.replace(";", "|")) == 2):
            return frozenset({"nhi_phan", "danh_dinh", "thu_tu"})
        if "thu tu" in k or "ordinal" in k:
            return frozenset({"thu_tu", "danh_dinh"})
        if "danh dinh" in k or "phan loai" in k or "nominal" in k or "categorical" in k:
            return frozenset({"danh_dinh", "thu_tu"})
        if any(x in k for x in ("lien tuc", "so", "diem", "numeric", "continuous", "trung binh", "mean")):
            return frozenset({"lien_tuc", "dem"})
        return frozenset(KIEU)  # phái sinh không khai kiểu ⇒ không chặn (cảnh báo riêng)
    ft = str(row.get("Field Type") or "").strip().lower()
    val = str(row.get("Text Validation Type OR Show Slider Number") or "").strip().lower()
    n = _so_lua_chon(row.get("Choices, Calculations, OR Slider Labels") or "")
    if ft in ("yesno", "truefalse"):
        return frozenset({"nhi_phan"})
    if ft in ("radio", "dropdown"):
        return frozenset({"nhi_phan", "danh_dinh", "thu_tu"}) if n == 2 else frozenset({"danh_dinh", "thu_tu"})
    if ft == "checkbox":
        return frozenset({"danh_dinh"})
    if ft == "calc":
        return frozenset({"lien_tuc", "dem", "nhi_phan", "thu_tu", "danh_dinh"})
    if ft == "slider":
        return frozenset({"lien_tuc", "thu_tu"})
    if ft == "notes":
        return frozenset({"van_ban"})
    if ft == "text":
        if val.startswith("date") or val.startswith("datetime"):
            return frozenset({"ngay", "thoi_gian_den_su_kien"})
        if val in ("integer", "number") or val.startswith("number"):
            return frozenset({"lien_tuc", "dem", "thoi_gian_den_su_kien"})
        return frozenset({"van_ban"})
    return frozenset()


# ───────────────────────────── đọc ma trận ─────────────────────────────
def doc_ma_tran(out_dir: Path) -> Tuple[Optional[List[Dict[str, str]]], List[str]]:
    """(dòng, lỗi cấu trúc) — tệp vắng ⇒ (None, [])."""
    dong, cot, loi = _doc_csv(Path(out_dir) / TEP_MA_TRAN)
    if loi:
        return None, [loi]
    if dong is None:
        return None, []
    thieu = [c for c in COT_BAT_BUOC if c not in (cot or [])]
    if thieu:
        return None, [f"{TEP_MA_TRAN} thiếu cột bắt buộc: {', '.join(thieu)}"]
    return [r for r in dong if any(r.values())], []


def _van_ban_sap(out_dir: Path, study: str) -> str:
    p = Path(out_dir) / f"G4_A5_SAP_FINAL_{study}.md"
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _ten_spss(row: Mapping[str, str]) -> Optional[str]:
    m = re.search(r"T[êe]n SPSS:\s*([A-Za-z_][A-Za-z0-9_]*)", str(row.get("Field Annotation") or ""))
    return m.group(1) if m else None


def _van_de(ma: str, muc: str, noi_dung: str) -> Dict[str, str]:
    return {"ma": ma, "muc": muc, "noi_dung": noi_dung}


# ───────────────────────────── kiểm chính ─────────────────────────────
def kiem(out_dir: Path, study: str, *, meta: Optional[Mapping[str, Any]] = None,
         tu_dien: Optional[Path] = None) -> Dict[str, Any]:
    """Kiểm ma trận. Trả {trang_thai, loi[], canh_bao[], tom_tat, vai_tro}.

    trang_thai: DAT (0 lỗi) · CHUA_DAT · KHONG_CO (chưa có tệp ma trận / bộ biến — KHÔNG phải «đạt»)."""
    out_dir = Path(out_dir)
    meta = dict(meta) if meta is not None else doc_meta(out_dir)
    vd: List[Dict[str, str]] = []
    dong, loi_ct = doc_ma_tran(out_dir)
    if loi_ct:
        vd += [_van_de("MT-02", "loi", x) for x in loi_ct]
        return _ket(TRANG_THAI_CHUA_DAT, vd, [], meta)
    if dong is None:
        vd.append(_van_de("MT-01", "loi", f"chưa có {TEP_MA_TRAN} — mục tiêu chưa được nối với biến/câu hỏi/phân tích "
                                          f"(dựng khung: python tools/ma_tran_muc_tieu_bien.py mau --study {study} "
                                          "--ghi, rồi agent bien-so-nghien-cuu điền)"))
        return _ket(TRANG_THAI_KHONG_CO, vd, [], meta)
    bo_bien, loi_bb = doc_bo_bien(out_dir)
    phai_sinh = doc_phai_sinh(out_dir)
    if loi_bb:
        vd.append(_van_de("MT-06", "loi", loi_bb))
    elif bo_bien is None:
        vd.append(_van_de("MT-06", "loi", f"chưa có {TEP_BO_BIEN} — ma trận phải trỏ tới bộ biến riêng của đề tài"))
        bo_bien = {}

    mt = muc_tieu_g1(meta)
    # MT-02 — cấu trúc từng dòng
    for i, r in enumerate(dong, 2):
        for c in COT_BAT_BUOC:
            if _trong(r.get(c)):
                vd.append(_van_de("MT-02", "loi", f"dòng {i}: «{c}» trống hoặc còn [CẦN…]"))
        if r.get("vai_tro") and r["vai_tro"] not in VAI_TRO:
            vd.append(_van_de("MT-02", "loi", f"dòng {i}: vai_tro «{r['vai_tro']}» không thuộc {sorted(VAI_TRO)}"))
        if r.get("kieu") and r["kieu"] not in KIEU:
            vd.append(_van_de("MT-02", "loi", f"dòng {i}: kieu «{r['kieu']}» không thuộc {sorted(KIEU)}"))
        # MT-13 (05/12/2026): mâu thuẫn CẤU TRÚC (không đoán từ khoá) — §15 là mục tổn hại của SAP, vai «mo_ta» đưa biến
        # vào đặc điểm mẫu §3 và Bảng 1 ⇒ biến tổn hại xảy ra sau phân bổ lọt vào bảng nền (CONSORT 2025 mục 25)
        if r.get("vai_tro") == "mo_ta" and _TRO_SAP_15.search(str(r.get("phan_tich_sap") or "")):
            vd.append(_van_de("MT-13", "loi", f"dòng {i}: biến «{r.get('bien')}» trỏ SAP §15 (tổn hại) nhưng khai vai "
                                              "«mo_ta» — khai vai «ton_hai» để SAP §15 liệt kê và Bảng 1 loại biến này "
                                              "(CONSORT 2025 mục 25, 27)"))
        so = str(r.get("muc_tieu") or "").strip()
        if so and not _trong(so):
            if not so.isdigit():
                vd.append(_van_de("MT-03", "loi", f"dòng {i}: muc_tieu «{so}» phải là số thứ tự mục tiêu (1, 2, …)"))
            elif mt and not (1 <= int(so) <= len(mt)):
                vd.append(_van_de("MT-03", "loi", f"dòng {i}: muc_tieu {so} không có — G1 chốt {len(mt)} mục tiêu"))

    # MT-03 — mỗi mục tiêu có dòng; MT-04 — mỗi yếu tố mục tiêu liệt kê có dòng phủ
    if not mt:
        vd.append(_van_de("MT-03", "loi", "G1 chưa chốt danh sách mục tiêu (gate_params.G1.objectives) — không đối "
                                          "chiếu được ma trận"))
    import hon_hop as _HH  # noqa: PLC0415 — thiết kế hỗn hợp (17/11/2026)

    mt_dinh_tinh = _HH.muc_tieu_dinh_tinh(meta) if _HH.khoi(meta) else frozenset()
    for k, muc in enumerate(mt, 1):
        cua = [r for r in dong if str(r.get("muc_tieu") or "").strip() == str(k)]
        if k in mt_dinh_tinh and not cua:
            continue  # mục tiêu của cấu phần định tính (đề tài hỗn hợp) — phủ bởi G1.mixed_methods + SAP §17
        if not cua:
            vd.append(_van_de("MT-03", "loi", f"Mục tiêu {k} chưa có dòng nào trong ma trận: «{muc[:120]}»"))
            continue
        for yt in tach_yeu_to(muc):
            if not any(khop_khai_niem(yt, r.get("khai_niem", "")) for r in cua):
                vd.append(_van_de("MT-04", "loi", f"Mục tiêu {k} nêu «{yt}» nhưng ma trận không có dòng khai niệm nào "
                                                  "phủ — thiếu biến cho yếu tố này"))

    # MT-05 — đúng một kết cục chính, kiểu khớp G1
    kc = [r for r in dong if r.get("vai_tro") == "ket_cuc_chinh"]
    thiet_ke = str(meta.get("design_code") or _gp(meta, "G1").get("design") or "").strip().lower()
    if not thiet_ke:
        # 15/11/2026 (thẩm định #277): run_g2_auto thôi gieo study_meta.design_code (ô ghim của PI) ⇒ đề tài chưa ghim
        # đọc thiết kế G1 ĐANG DÙNG ở checkpoint — như trước kia đọc giá trị G2 gieo (cùng thiết kế G1 máy suy).
        try:
            _cp1 = json.loads((out_dir / "G1_checkpoint.json").read_text(encoding="utf-8"))
            _tk1 = (_cp1.get("design") or {}).get("internal_code") if isinstance(_cp1, dict) else None
            thiet_ke = str(_tk1 or "").strip().lower()
        except (OSError, ValueError, AttributeError):
            thiet_ke = ""
    khong_dinh_luong = thiet_ke in ("qualitative", "sr_ma")
    # 15/11/2026 (giả lập trọn vòng — đề tài tổng quan/gộp): kết cục chính của phân tích gộp được TRÍCH XUẤT ở cấp
    # nghiên cứu theo từng nhánh (số biến cố nhánh can thiệp + nhánh chứng, hoặc trung bình/SD mỗi nhánh) ⇒ nhiều dòng
    # ket_cuc_chinh kiểu đếm/liên tục là ĐÚNG khuôn. Trước đây «cần ĐÚNG một dòng» chặn mọi phiếu trích xuất hợp lệ.
    du_lieu_cap_nghien_cuu = thiet_ke == "sr_ma" and kc and all(r.get("kieu") in ("dem", "lien_tuc") for r in kc)
    if (len(kc) > 1 and not du_lieu_cap_nghien_cuu) or (len(kc) == 0 and not khong_dinh_luong):
        vd.append(_van_de("MT-05", "loi", f"cần ĐÚNG một dòng vai_tro=ket_cuc_chinh (đang có {len(kc)})"))
    kieu_g1 = None if khong_dinh_luong else kieu_ket_cuc_g1(meta)
    if kc and kieu_g1 and kc[0].get("kieu") and kc[0]["kieu"] != kieu_g1:
        vd.append(_van_de("MT-05", "loi", f"kết cục chính «{kc[0].get('bien')}» khai kiểu «{kc[0]['kieu']}» nhưng G1 "
                                          f"chốt loại dữ liệu «{kieu_g1}»"))
    elif kc and not kieu_g1 and not khong_dinh_luong:
        vd.append(_van_de("MT-05", "canh_bao", "G1 chưa ghi (hoặc ghi mơ hồ nhiều loại) loại dữ liệu kết cục chính "
                                               "(primary_outcome.type) — không đối chiếu được kiểu"))

    # MT-07 (E5, 15/11/2026) — một biến ở nhiều dòng (vd mô tả ở MT1, yếu tố ở MT3) phải khai CÙNG một kiểu: mức đo
    # SPSS/R của biến lấy từ kiểu này, khác nhau thì .sav/.rds phụ thuộc thứ tự dòng.
    kieu_bien: Dict[str, set] = {}
    for r in dong:
        ten = str(r.get("bien") or "").strip()
        if not _trong(ten) and r.get("kieu") in KIEU:
            kieu_bien.setdefault(ten, set()).add(r["kieu"])
    for ten, ks in kieu_bien.items():
        if len(ks) > 1:
            vd.append(_van_de("MT-07", "loi", f"biến «{ten}» khai kiểu KHÁC nhau ở các dòng ({', '.join(sorted(ks))}) "
                                              "— một biến chỉ có một kiểu/mức đo"))

    vd += _mt13(dong, meta)   # MT-13 — lần đo trước ghép đúng kết cục (trước–sau ghép cặp)
    vd += _mt14(dong, meta)   # MT-14 — lần đo lặp ghép đúng kết cục, đủ số thời điểm G1 khai (đo lặp dạng rộng)
    vd += _mt16(dong)         # MT-16 — định nghĩa thay thế trùng khái niệm với đúng dòng được thay

    # MT-06/07/08 — biến có thật, đúng kiểu; phái sinh có nguồn (nguồn được là cột ảo của nhóm lặp dạng dài)
    bo_bien_va_ao = {**cot_ao_nhom_lap(out_dir, bo_bien or {}), **(bo_bien or {})}
    for i, r in enumerate(dong, 2):
        ten = str(r.get("bien") or "").strip()
        if _trong(ten):
            continue
        if ten in (bo_bien or {}):
            hop = kieu_hop_le_cua_bien(bo_bien[ten])
            if r.get("kieu") in KIEU and r["kieu"] not in hop:
                ft = bo_bien[ten].get("Field Type")
                vd.append(_van_de("MT-07", "loi", f"dòng {i}: biến «{ten}» là trường REDCap «{ft}» — không thể mang "
                                                  f"kiểu «{r['kieu']}» (hợp lệ: {', '.join(sorted(hop)) or 'không'})"))
        elif ten in phai_sinh:
            ps = phai_sinh[ten]
            hop = kieu_hop_le_cua_bien(ps, phai_sinh=True)
            if r.get("kieu") in KIEU and r["kieu"] not in hop:
                vd.append(_van_de("MT-07", "loi", f"dòng {i}: biến phái sinh «{ten}» khai kiểu «{ps.get('kieu')}» — "
                                                  f"không khớp «{r['kieu']}»"))
            nguon = [x for x in re.split(r"[,;\s]+", ps.get("bien_nguon", "")) if x]
            thieu = [x for x in nguon if not _co_bien_nguon(x, bo_bien_va_ao, phai_sinh)]
            if thieu:
                vd.append(_van_de("MT-08", "loi", f"biến phái sinh «{ten}» lấy từ biến không có trong bộ biến: "
                                                  f"{', '.join(thieu[:8])}"))
            ct = str(ps.get("cong_thuc") or "").strip()
            if ct.startswith("@"):
                # 15/11/2026: «@mô-đun» = biến do mô-đun CHÍNH THỨC của SAP tính (vd `@g6_trong_so_survey` — tầng hậu
                # phân tầng), bien_phai_sinh xếp NGOAI_TANG và lệnh `duyet` không ghi được ⇒ chốt qua chữ ký SAP G4,
                # không qua `nguoi_duyet`. Trước đây MT-08 vẫn đòi `nguoi_duyet` ⇒ cảnh báo không bao giờ gỡ được.
                # Còn kiểm: mô-đun phải có thật.
                mo_dun = ct[1:].strip()
                co_mo_dun = bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", mo_dun)) and \
                    (BASE / "tools" / f"{mo_dun}.py").is_file()
                if not co_mo_dun:
                    vd.append(_van_de("MT-08", "loi", f"biến phái sinh «{ten}» trỏ mô-đun «{ct}» không có trong "
                                                      "tools/"))
            elif _trong(ps.get("nguoi_duyet")):
                vd.append(_van_de("MT-08", "canh_bao", f"công thức biến phái sinh «{ten}» chưa có người duyệt "
                                                       "(thống kê viên/PI)"))
        else:
            vd.append(_van_de("MT-06", "loi", f"dòng {i}: biến «{ten}» không có trong {TEP_BO_BIEN} lẫn "
                                              f"{TEP_PHAI_SINH}"))

    vd += _mt15(dong, meta, thiet_ke)  # MT-15 — kết cục phụ G1 nào cũng có biến hoặc lý do không phân tích
    vd += _mt17(bo_bien, phai_sinh, meta)  # MT-17 — mốc đo hứa ở lịch theo dõi G1 đều có biến

    # MT-09 — biến dùng ở SAP được SAP nhắc (cảnh báo: SAP có thể gọi bằng nhãn)
    sap = _van_ban_sap(out_dir, study)
    if sap:
        sap_n = bo_dau(sap)
        for r in dong:
            ten = str(r.get("bien") or "").strip()
            if _trong(ten) or _trong(r.get("phan_tich_sap")):
                continue
            ten_spss = _ten_spss((bo_bien or {}).get(ten, {}))
            cac_ten = [x for x in (ten, ten_spss) if x]
            if not any(re.search(rf"(?<![A-Za-z0-9_]){re.escape(x.lower())}(?![A-Za-z0-9_])", sap.lower())
                       for x in cac_ten) and bo_dau(r.get("khai_niem")) not in sap_n:
                vd.append(_van_de("MT-09", "canh_bao", f"biến «{ten}» ({r.get('vai_tro')}, {r.get('phan_tich_sap')}) "
                                                       "không thấy trong SAP — SAP phải gọi đúng tên biến"))

    # MT-10 — đối chiếu từ điển G5 (khi được truyền)
    if tu_dien is not None:
        td, _, loi_td = _doc_csv(Path(tu_dien))
        if loi_td or td is None:
            vd.append(_van_de("MT-10", "loi", loi_td or f"chưa có từ điển {Path(tu_dien).name}"))
        else:
            co = {x.get("Variable / Field Name") for x in td}
            thieu = sorted({str(r.get("bien")) for r in dong if r.get("bien") and r["bien"] not in phai_sinh
                            and r["bien"] not in co and not _trong(r["bien"])})
            if thieu:
                vd.append(_van_de("MT-10", "loi", f"biến của ma trận vắng trong từ điển G5: {', '.join(thieu[:10])}"))

    # MT-11 (15/11/2026, giai đoạn «Mục tiêu»): mục tiêu ↔ phân tích SAP ↔ bảng giả. (a) mục SAP mà ma trận trỏ tới phải
    # CÓ trong SAP; (b) mỗi mục tiêu G1 phải có ít nhất một bảng/hình giả GẮN NHÃN mục tiêu đó («Mục tiêu k», «MTk»)
    # trong SAP §11 hoặc phần «Dự kiến kết quả» của đề cương nộp — mục tiêu không có đầu ra định trước là mục tiêu không
    # được trả lời. Đo C1a: SAP §11 trỏ sang Bảng 5.x đề cương (5.2 MT1, 5.3–5.4 MT2); BTM: SAP Bảng 2–6 gắn MT1–MT3.
    vd += _mt11(out_dir, study, dong, mt, sap)
    vd += kiem_bang_bien_g3(out_dir, study, meta)   # MT-12 — nguồn người duyệt của bộ biến (G3-T2)
    loi = [x for x in vd if x["muc"] == "loi"]
    return _ket(TRANG_THAI_DAT if not loi else TRANG_THAI_CHUA_DAT, vd, dong, meta)


def kiem_bang_bien_g3(out_dir: Path, study: str, meta: Mapping[str, Any]) -> List[Dict[str, str]]:
    """MT-12 (CẢNH BÁO — G3-T2, bác sĩ chọn 15/11/2026): bộ biến phải có NGUỒN NGƯỜI DUYỆT để G5-AUTO-11 đối chiếu —
    bảng biến số của đề cương nộp, hoặc `G3_BO_BIEN_SO_<mã>.md` (máy soạn bằng tools/bang_bien_g3.py + PI duyệt). Chỉ
    cảnh báo ở G3: chặn thật nằm ở G5-AUTO-11 (không có nguồn người duyệt ⇒ không đo được ⇒ G5 không READY)."""
    try:
        import bang_bien_g3 as BB  # noqa: PLC0415
        import doi_chieu_bien_de_cuong as DC  # noqa: PLC0415

        st = BB.trang_thai(out_dir, study, meta)
        co_de_cuong = bool(DC.doc_de_cuong(Path(out_dir), study)[0])
    except Exception as e:  # noqa: BLE001 — không đo được ⇒ nói thật
        return [_van_de("MT-12", "canh_bao", f"không đo được bảng bộ biến G3 cho PI duyệt: {type(e).__name__}")]
    lenh = f"python3 tools/bang_bien_g3.py soan --study {study} --ghi"
    if st["trang_thai"] == BB.KHONG_CO:
        if co_de_cuong:
            return []
        return [_van_de("MT-12", "canh_bao", f"chưa có {st['tep']} cho PI duyệt, đề cương nộp cũng chưa có bảng "
                                             "biến số — G5-AUTO-11 sẽ không có nguồn người duyệt để đối chiếu; agent "
                                             f"bien-so-nghien-cuu soạn: {lenh}, rồi PI đọc và ghi xác nhận")]
    if st["trang_thai"] in (BB.CHUA_DUYET, BB.XAC_NHAN_LECH):
        return [_van_de("MT-12", "canh_bao", f"{st['tep']}: {st['ly_do']}")]
    if st.get("nguon_doi"):
        return [_van_de("MT-12", "canh_bao", f"{st['tep']}: bộ biến máy đã đổi sau khi soạn bảng — đối chiếu lại "
                                             f"(python3 tools/doi_chieu_bien_de_cuong.py --study {study}); bảng PI đã "
                                             "duyệt là chuẩn, bộ máy phải sửa theo, hoặc PI duyệt bảng mới")]
    return []


_CHU_THICH_BANG = re.compile(r"^\s*[*_]{0,2}\s*(?:Bảng|Hình|Table|Figure)\s+[\w.]+[^\n]*",
                             re.IGNORECASE | re.MULTILINE)
_MUC_SAP = re.compile(r"§\s*(\d{1,2})")


def _mt11(out_dir: Path, study: str, dong: Sequence[Mapping[str, str]], mt: Sequence[str],
          sap: Optional[str]) -> List[Dict[str, str]]:
    ra: List[Dict[str, str]] = []
    if not sap:
        return ra  # chưa có SAP ⇒ MT-09 đã nói; không đo được thì không báo «đạt» cũng không báo lỗi giả
    co_muc = {int(x) for x in re.findall(r"(?m)^#{1,4}\s*§\s*(\d{1,2})\b", sap)}
    tro = sorted({int(x) for r in dong for x in _MUC_SAP.findall(str(r.get("phan_tich_sap") or ""))})
    thieu = [n for n in tro if co_muc and n not in co_muc]
    if thieu:
        ra.append(_van_de("MT-11", "loi", "ma trận trỏ tới mục SAP không có: " + ", ".join(f"§{n}" for n in thieu)))
    dc = out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"
    van_ban = sap + "\n" + (dc.read_text(encoding="utf-8") if dc.is_file() else "")
    chu_thich = [m.group(0) for m in _CHU_THICH_BANG.finditer(van_ban)]
    for k in range(1, len(mt) + 1):
        nhan = re.compile(rf"(?:Mục\s+tiêu|MT)\s*{k}(?!\d)", re.IGNORECASE)
        if not any(nhan.search(c) for c in chu_thich):
            ra.append(_van_de("MT-11", "loi", f"Mục tiêu {k} chưa có bảng/hình giả nào gắn nhãn «Mục tiêu {k}»/«MT{k}» "
                                              "trong SAP §11 hay phần Dự kiến kết quả của đề cương — đầu ra của "
                                              "mục tiêu chưa được định trước"))
    return ra


def cap_do_truoc(dong: Iterable[Mapping[str, str]]) -> Tuple[Dict[str, str], List[str]]:
    """Ghép mỗi dòng «do_truoc» với ĐÚNG một kết cục (ket_cuc_chinh/ket_cuc_phu) cùng mục tiêu, cùng khái niệm (so sau
    bo_dau) và cùng kiểu. Trả ({biến kết cục (lần sau): biến đo trước}, [lỗi]) — MỘT chỗ ghép cho MT-13 và
    vai_tro_tu_dong, để G6 không tự đoán cặp theo tên biến."""
    dong = [r for r in dong if not _trong(r.get("bien"))]
    ket_cuc = [r for r in dong if r.get("vai_tro") in ("ket_cuc_chinh", "ket_cuc_phu")]
    cap: Dict[str, str] = {}
    loi: List[str] = []
    for r in dong:
        if r.get("vai_tro") != "do_truoc":
            continue
        b = str(r["bien"]).strip()
        khop = [k for k in ket_cuc if str(k.get("muc_tieu") or "").strip() == str(r.get("muc_tieu") or "").strip()
                and bo_dau(k.get("khai_niem")) == bo_dau(r.get("khai_niem")) and k.get("kieu") == r.get("kieu")]
        if len(khop) != 1:
            loi.append(f"lần đo trước «{b}» (mục tiêu {r.get('muc_tieu')}, «{r.get('khai_niem')}», {r.get('kieu')}) "
                       f"ghép được {len(khop)} kết cục — cần ĐÚNG một dòng ket_cuc_chinh/ket_cuc_phu cùng mục tiêu, "
                       "cùng khái niệm, cùng kiểu (kết cục là lần đo sau)")
            continue
        kc = str(khop[0]["bien"]).strip()
        if kc == b:
            loi.append(f"lần đo trước «{b}» trùng biến kết cục — hai lần đo phải là hai biến (trước/sau)")
        elif kc in cap:
            loi.append(f"kết cục «{kc}» có hơn một lần đo trước ({cap[kc]}, {b}) — mỗi kết cục một biến đo trước")
        else:
            cap[kc] = b
    return cap, loi


def _mt13(dong: Sequence[Mapping[str, str]], meta: Mapping[str, Any]) -> List[Dict[str, str]]:
    """MT-13 (05/12/2026, M7 bước 3): lần đo trước phải ghép đúng kết cục; đề tài khai biến thể trước–sau GHÉP CẶP
    (G1.bien_the_thiet_ke) mà kết cục chính không có lần đo trước ⇒ G6 không có cặp để phân tích ghép cặp ⇒ lỗi."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    cap, loi = cap_do_truoc(dong)
    ra = [_van_de("MT-13", "loi", x) for x in loi]
    kc = [str(r.get("bien") or "").strip() for r in dong if r.get("vai_tro") == "ket_cuc_chinh"]
    if BT.truoc_sau_ghep_cap(meta) and len(kc) == 1 and not _trong(kc[0]) and kc[0] not in cap:
        ra.append(_van_de("MT-13", "loi", f"G1 khai biến thể trước–sau ghép cặp nhưng kết cục chính «{kc[0]}» chưa có "
                                          "dòng vai_tro=do_truoc (lần đo trước cùng mục tiêu, khái niệm, kiểu) — G6 "
                                          "không có cặp trước/sau để phân tích ghép cặp"))
    return ra


def cap_lan_do(dong: Iterable[Mapping[str, str]]) -> Tuple[Dict[str, List[str]], List[str]]:
    """Ghép mỗi dòng «lan_do» với ĐÚNG một kết cục (ket_cuc_chinh/ket_cuc_phu) cùng mục tiêu, cùng khái niệm (so sau
    bo_dau) và cùng kiểu — như `cap_do_truoc`. Trả ({biến kết cục (lần đo cuối): [lần đo sớm hơn, theo thứ tự dòng]},
    [lỗi]). MỘT chỗ ghép cho MT-14, vai_tro_tu_dong và G6 (thứ tự cột = thứ tự lịch đo)."""
    dong = [r for r in dong if not _trong(r.get("bien"))]
    ket_cuc = [r for r in dong if r.get("vai_tro") in ("ket_cuc_chinh", "ket_cuc_phu")]
    cap: Dict[str, List[str]] = {}
    loi: List[str] = []
    for r in dong:
        if r.get("vai_tro") != "lan_do":
            continue
        b = str(r["bien"]).strip()
        khop = [k for k in ket_cuc if str(k.get("muc_tieu") or "").strip() == str(r.get("muc_tieu") or "").strip()
                and bo_dau(k.get("khai_niem")) == bo_dau(r.get("khai_niem")) and k.get("kieu") == r.get("kieu")]
        if len(khop) != 1:
            loi.append(f"lần đo lặp «{b}» (mục tiêu {r.get('muc_tieu')}, «{r.get('khai_niem')}», {r.get('kieu')}) "
                       f"ghép được {len(khop)} kết cục — cần ĐÚNG một dòng ket_cuc_chinh/ket_cuc_phu cùng mục tiêu, "
                       "cùng khái niệm, cùng kiểu (kết cục là lần đo cuối)")
            continue
        kc = str(khop[0]["bien"]).strip()
        if kc == b:
            loi.append(f"lần đo lặp «{b}» trùng biến kết cục — mỗi lần đo là một biến (cột) riêng")
        elif b in cap.get(kc, []):
            loi.append(f"lần đo lặp «{b}» khai hai lần cho kết cục «{kc}» — mỗi lần đo một dòng")
        else:
            cap.setdefault(kc, []).append(b)
    return cap, loi


def cot_do_lap(dong: Iterable[Mapping[str, str]], ket_cuc: str) -> List[str]:
    """Cột của MỌI lần đo của `ket_cuc` theo thứ tự lịch đo: các «lan_do» (thứ tự dòng) rồi chính kết cục (lần cuối);
    kết cục không có lần đo lặp ⇒ []."""
    truoc = cap_lan_do(dong)[0].get(ket_cuc) or []
    return [*truoc, ket_cuc] if truoc else []


def _mt14(dong: Sequence[Mapping[str, str]], meta: Mapping[str, Any]) -> List[Dict[str, str]]:
    """MT-14 (06/12/2026, G6 phương án b — trọn vòng đo lặp): lần đo lặp phải ghép đúng kết cục; đề tài khai biến thể
    ĐO LẶP (G1.bien_the_thiet_ke, lịch `co_mau.tham_so.thoi_diem`) thì kết cục chính phải có đủ cột cho MỌI thời điểm
    (lan_do + lần đo cuối = số thời điểm) — thiếu/thừa cột ⇒ G6 không chuyển được dạng rộng → dài đúng lịch."""
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    cap, loi = cap_lan_do(dong)
    ra = [_van_de("MT-14", "loi", x) for x in loi]
    lich = BT.lich_do_lap(meta)
    kc = [str(r.get("bien") or "").strip() for r in dong if r.get("vai_tro") == "ket_cuc_chinh"]
    if lich and len(kc) == 1 and not _trong(kc[0]):
        so_cot = len(cap.get(kc[0]) or []) + 1
        if kc[0] not in cap:
            ra.append(_van_de("MT-14", "loi", f"G1 khai biến thể đo lặp ({len(lich)} thời điểm) nhưng kết cục chính "
                                              f"«{kc[0]}» chưa có dòng vai_tro=lan_do (lần đo sớm hơn cùng mục tiêu, "
                                              "khái niệm, kiểu) — G6 không có cột đo lặp để chạy mô hình hỗn hợp"))
        elif so_cot != len(lich):
            ra.append(_van_de("MT-14", "loi", f"kết cục chính «{kc[0]}» có {so_cot} cột đo (lan_do + lần cuối) nhưng "
                                              f"G1 khai {len(lich)} thời điểm ({', '.join(f'{x:g}' for x in lich)}) "
                                              "— mỗi thời điểm một cột, khai theo thứ tự lịch đo"))
    return ra


def _mt16(dong: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    """MT-16 (24/12/2026): định nghĩa thay thế phải mang NGUYÊN khái niệm của dòng nó thay. Lệch khái niệm ⇒ máy không
    biết thay cho biến nào; bản cũ lấy kết cục chính làm mặc định nên SAP §9 và G6 chạy sai mô hình mà không báo.
    Khái niệm trống/[CẦN…] và biến trống đã do MT-02 báo — không báo hai lần. Phép ghép nằm ở MỘT chỗ
    (`dinh_nghia_thay_the.ghep`), dùng chung với SAP và G6."""
    import dinh_nghia_thay_the as DTT  # noqa: PLC0415

    du = [r for r in dong if r.get("vai_tro") != DTT.VAI_TRO
          or not (_trong(r.get("khai_niem")) or _trong(r.get("bien")))]
    return [_van_de("MT-16", "loi", x) for x in DTT.loi_lac(du)]


def _mt17(bo_bien: Optional[Mapping[str, Mapping[str, str]]], phai_sinh: Mapping[str, Mapping[str, str]],
          meta: Mapping[str, Any]) -> List[Dict[str, str]]:
    """MT-17 (30/12/2026): lịch theo dõi G1 hứa một mốc đo mà bộ biến không có biến nào mang mốc đó. MT-14 chỉ hỏi kết
    cục chính của biến thể đo lặp; đề tài khác hứa bốn mốc, phiếu có ba mà không cổng nào báo. Chỉ CẢNH BÁO vì so bằng
    tên và nhãn biến."""
    import doi_chieu_ho_so_g2 as DHS  # noqa: PLC0415

    ds = [(ten, str(r.get("Field Label") or "")) for ten, r in (bo_bien or {}).items()]
    ds += [(ten, str(r.get("nhan") or "")) for ten, r in phai_sinh.items()]
    thieu = DHS.moc_thieu_bien(_gp(meta, "G1").get("follow_up_schedule"), ds)
    return [_van_de("MT-17", "canh_bao", f"lịch theo dõi G1 hứa đo ở {', '.join(thieu)} mà bộ biến không có biến nào "
                                         "mang mốc đó trong tên hoặc nhãn: thêm biến, sửa lịch, hoặc ghi mốc vào "
                                         "nhãn biến nếu phiếu đã có")] if thieu else []


def _ket(trang_thai: str, vd: List[Dict[str, str]], dong: Sequence[Mapping[str, str]],
         meta: Mapping[str, Any]) -> Dict[str, Any]:
    loi = [x for x in vd if x["muc"] == "loi"]
    canh = [x for x in vd if x["muc"] == "canh_bao"]
    return {"trang_thai": trang_thai, "loi": loi, "canh_bao": canh,
            "tom_tat": {"so_dong": len(dong), "so_muc_tieu": len(muc_tieu_g1(meta)), "so_loi": len(loi),
                        "so_canh_bao": len(canh)},
            "vai_tro": vai_tro_tu_dong(dong) if trang_thai == TRANG_THAI_DAT else None}


def vai_tro_tu_dong(dong: Iterable[Mapping[str, str]]) -> Dict[str, Any]:
    """Vai trò biến theo ma trận (G6 dùng — KHÔNG đoán bằng từ khoá)."""
    ra: Dict[str, Any] = {"ket_cuc": None, "ket_cuc_kieu": None, "ket_cuc_phu": [], "phoi_nhiem": [], "yeu_to": [],
                          "hiep_bien": [], "phan_tang": [], "thoi_gian": None, "su_kien": None, "cum": None,
                          "trong_so": None, "mo_ta": [], "dinh_nghia_thay_the": [], "tuan_thu_de_cuong": None,
                          "bo_ghep": None, "bien_ghep": [], "do_truoc": {}, "ton_hai": [], "lan_do": {},
                          "phep_do_so_sanh": None, "giai_doan": None, "ma_bien_the": None, "sai_so_phoi_nhiem": None,
                          "sai_so_ket_cuc": None, "tieu_thuan_tap": None}
    dong = list(dong)
    for r in dong:
        v, b = r.get("vai_tro"), str(r.get("bien") or "").strip()
        if not b or _trong(b):
            continue
        if v == "ket_cuc_chinh":
            ra["ket_cuc"], ra["ket_cuc_kieu"] = b, r.get("kieu")
        elif v in ("thoi_gian", "su_kien", "cum", "trong_so", "tuan_thu_de_cuong", "bo_ghep", "phep_do_so_sanh",
                   "giai_doan", "ma_bien_the", "sai_so_phoi_nhiem", "sai_so_ket_cuc", "tieu_thuan_tap"):
            ra[v] = ra[v] or b
        elif v in ra and isinstance(ra[v], list) and b not in ra[v]:
            ra[v].append(b)
    ra["do_truoc"] = cap_do_truoc(dong)[0]  # {kết cục (lần sau): lần đo trước}
    ra["lan_do"] = cap_lan_do(dong)[0]      # {kết cục (lần cuối): [lần đo sớm hơn theo lịch]}
    return ra


#: 25/12/2026 (đọc Bảng 1 của các bài dữ liệu «như thật»): đặc tả không khai biến cho Bảng 1 thì bộ tính từng lấy MỌI
#: cột của tệp, nên bản nộp in «Đồng ý tham gia 100%», «Tuổi ≥ 18», kết cục chính và vị trí gãy xương vào bảng đặc điểm
#: nền. STROBE mục 14a và CONSORT 2025 mục 25 đòi đặc điểm của người tham gia LÚC VÀO; các vai dưới đây không phải thế.
VAI_NGOAI_BANG1 = frozenset({"ket_cuc_chinh", "ket_cuc_phu", "ton_hai", "su_kien", "tuan_thu_de_cuong", "trong_so",
                             "giai_doan", "tieu_thuan_tap", "phep_do_so_sanh", "ma_bien_the", "sai_so_phoi_nhiem",
                             "sai_so_ket_cuc"})
#: vai mà người lập kế hoạch đã khai là dữ kiện mô tả hoặc yếu tố của mô hình: giữ dù cột chỉ có một giá trị
VAI_TRONG_BANG1 = frozenset({"mo_ta", "hiep_bien", "phan_tang", "yeu_to", "phoi_nhiem", "do_truoc", "bien_ghep",
                             "thoi_gian"})
_PHIEU_SANG_LOC = re.compile(r"(?:^|_)(?:sang_loc|tuyen_chon|tieu_chuan|dong_y|dong_thuan|screen|eligib|consent)")
_PHIEU_KET_CUC = re.compile(r"(?:^|_)(?:theo_doi|ket_cuc|bien_co|ton_hai|follow|outcome|adverse)")
#: STROBE mục 14c: thời gian theo dõi được tóm tắt cùng đặc điểm người tham gia dù nằm ở phiếu theo dõi
_NHAN_TG_THEO_DOI = re.compile(r"thoi gian theo doi|follow-?up (?:time|duration)|duration of follow")
#: nhãn nói phép đo ở một mốc sau khi vào («tuần 12», «tháng 6»); «trong 12 tháng trước» có số đứng trước nên không khớp
_NHAN_MOC_SAU = re.compile(r"\b(?:tuan|thang) (?:thu )?[1-9]\d*\b")
#: 26/12/2026: 10 trong 59 bài có hàng đo SAU khi vào ở bảng mang tên «Đặc điểm nền» (thời gian theo dõi, lý do kết thúc
#: theo dõi, số tháng dùng thuốc sau mốc 0). Đề tài khai «mô tả» nên bảng giữ hàng đó, chú thích phải nói rõ
_NHAN_DO_SAU = re.compile(r"\b(?:thoi gian|ly do ket thuc|ly do ngung|tinh trang) theo doi\b|\bmat (?:theo doi|dau)\b|"
                          r"\b(?:sau|tinh tu|ke tu) moc (?:0|khoi dau)\b|\bfollow-?up (?:time|duration)\b|"
                          r"\b(?:o|tai|sau) (?:tuan|thang) (?:thu )?[1-9]\d*\b")


def nhan_do_sau_khi_vao(nhan: Iterable[str]) -> List[str]:
    """Nhãn của biến đo sau khi vào nghiên cứu. Nơi gọi chỉ dùng cho thiết kế có theo dõi: ở nghiên cứu cắt ngang, «thời
    gian theo dõi bệnh» là đặc điểm lúc vào."""
    return [n for n in nhan if _NHAN_DO_SAU.search(bo_dau(n))
            and not re.search(r"\btruoc (?:khi|ngay|moc|luc)\b", bo_dau(n))]


def _nguon_cong_thuc(r: Mapping[str, str]) -> List[str]:
    """Biến nguồn của một biến tính: ô calc của bộ biến («if([ha] < 130, 1, 0)») hoặc cột bien_nguon của bảng biến phái
    sinh."""
    calc = r.get("Choices, Calculations, OR Slider Labels") if _chuan_thuoc_tinh(
        "Field Type", r.get("Field Type")) == "calc" else ""
    return re.findall(r"\[(\w+)", str(calc or "")) + [x for x in re.split(r"[,;\s]+", r.get("bien_nguon") or "") if x]


def bien_ngoai_bang1(out_dir: Path, cot: Iterable[str], hang_so: Iterable[str] = ()) -> Dict[str, str]:
    """{cột: lý do} của các cột KHÔNG vào Bảng 1 khi đặc tả không tự khai biến của bảng.

    Theo thứ tự: vai ở ma trận (kết cục, tổn hại, cờ quần thể, trọng số…; định nghĩa thay thế của một kết cục; lần đo
    lặp sau lần đầu), rồi cột mà ma trận không nhắc tới: số đo ở mốc theo dõi mà một kết cục được tính từ đó (cần cả
    công thức lẫn nhãn nói mốc), phiếu nhập liệu (phiếu sàng lọc, phiếu theo dõi hoặc kết cục, trừ thời gian theo dõi);
    rồi cột chỉ có một giá trị (`hang_so`, nơi gọi đếm trên quần thể phân tích). Biến khai `mo_ta` luôn được giữ. Ô chọn
    nhiều «x___1» xét theo trường gốc «x». Không đọc được ma trận ⇒ {} — không đoán theo tên."""
    import dinh_nghia_thay_the as DTT  # noqa: PLC0415

    dong = doc_ma_tran(Path(out_dir))[0]
    if not dong:
        return {}
    bo_bien = doc_bo_bien(Path(out_dir))[0] or {}
    vai: Dict[str, set] = {}
    for r in dong:
        b = str(r.get("bien") or "").strip()
        if b and not _trong(b):
            vai.setdefault(b, set()).add(str(r.get("vai_tro") or "").strip())
    thay = {d["bien"]: d for d in DTT.ghep(dong)[0]}
    lan_sau = {c for ds in cap_lan_do(dong)[0].values() for c in ds[1:]}
    tinh = {**bo_bien, **doc_phai_sinh(Path(out_dir))}
    do_kc = {x: b for b in (*vai, *thay) if vai.get(b, set()) & VAI_NGOAI_BANG1
             or b in thay and thay[b]["vai_thay"] in VAI_NGOAI_BANG1 for x in _nguon_cong_thuc(tinh.get(b) or {})}
    hang_so, ra = set(hang_so), {}
    for c in cot:
        goc = str(c).split("___")[0]
        v = vai.get(str(c)) or vai.get(goc) or set()
        truong = bo_bien.get(str(c)) or bo_bien.get(goc) or {}
        phieu = re.sub(r"[^a-z0-9]+", "_", bo_dau(truong.get("Form Name")))
        if "mo_ta" in v:
            continue
        if xau := sorted(v & VAI_NGOAI_BANG1):
            ra[c] = f"vai «{xau[0]}» ở ma trận mục tiêu – biến"
        elif c in thay and thay[c]["vai_thay"] in VAI_NGOAI_BANG1:
            ra[c] = f"định nghĩa thay thế của kết cục «{thay[c]['thay']}»"
        elif c in lan_sau:
            ra[c] = "lần đo lặp sau lần đo đầu"
        elif not v and c in do_kc and _NHAN_MOC_SAU.search(bo_dau(truong.get("Field Label"))):
            ra[c] = f"số đo ở mốc theo dõi dùng để tính kết cục «{do_kc[c]}»"
        elif not v and _PHIEU_SANG_LOC.search(phieu):
            ra[c] = f"phiếu sàng lọc «{truong.get('Form Name')}»"
        elif not v and _PHIEU_KET_CUC.search(phieu) and not _NHAN_TG_THEO_DOI.search(bo_dau(truong.get("Field Label"))):
            ra[c] = f"phiếu theo dõi/kết cục «{truong.get('Form Name')}»"
        elif c in hang_so and not v & VAI_TRONG_BANG1:
            ra[c] = "chỉ có một giá trị trong quần thể phân tích"
    return ra


def bien_phan_bo(out_dir: Path) -> Optional[str]:
    """Biến phân bổ của thử nghiệm = biến phơi nhiễm DUY NHẤT ở ma trận; không có hoặc hơn một ⇒ None, không chọn hộ."""
    dong = doc_ma_tran(Path(out_dir))[0] or []
    pn = vai_tro_tu_dong(dong)["phoi_nhiem"]
    return pn[0] if len(pn) == 1 else None


def vai_tro_bien(out_dir: Path, study: str) -> Optional[Dict[str, Any]]:
    """Vai trò biến từ ma trận ĐẠT; ma trận vắng/chưa đạt ⇒ None (nơi gọi phải dừng, không đoán)."""
    kq = kiem(out_dir, study)
    return kq["vai_tro"] if kq["trang_thai"] == TRANG_THAI_DAT else None


# ───────────────────────────── miễn trừ cổng đã ký trước mốc ─────────────────────────────
#: nêu khi đã có lời giải trình mà chưa nhận — im lặng thì người khai không biết vì sao cổng vẫn giữ
LY_DO_CHUA_NHAN = ("đã có lời giải trình nhưng CHƯA NHẬN: cần một câu từ 20 ký tự, ít nhất 5 chữ khác nhau, nói rõ vì "
                   "sao và dựa vào đâu")


def ly_do_co_noi_dung(x: Any) -> Optional[str]:
    """Lời giải trình đủ để người khác đọc và xét: một câu từ 20 ký tự, ít nhất 5 chữ khác nhau, không còn ô [CẦN…] và
    không phải câu tự nhận là chưa có. None khi không đủ. Máy chỉ xét CÓ LỜI, không xét lời đó đúng hay sai."""
    import placeholder_contract as PC  # noqa: PLC0415

    if not isinstance(x, str):
        return None
    s = re.sub(r"\s+", " ", unicodedata.normalize("NFC", x)).strip()
    if len(s) < 20 or len(set(re.findall(r"[^\W\d_]+", s.casefold()))) < 5 or not PC.co_noi_dung_that(s):
        return None
    if PC.chi_khai_thieu(s) or (re.match(r"(?:hiện )?(?:chưa|không) có\b", s, re.I)
                                and not re.search(r"\b(?:vì|nên|do|bởi|tuy|nhưng|đã)\b|[;,]", s, re.I)):
        return None
    return s


def da_ky_truoc_moc(out_dir: Path, study: str, *, repo_root: Optional[Path] = None,
                    cong: Sequence[str] = ("G4", "G10"), moc_luat: str = MOC_LUAT) -> Tuple[bool, str]:
    """(True, bằng chứng) khi bản ghi CÓ THẨM QUYỀN đang hiệu lực của một cổng trong `cong` là APPROVED (không
    synthetic) và ký TRƯỚC `moc_luat` (mặc định MOC_LUAT của ma trận; luật ra sau truyền mốc của chính nó).

    Sửa theo thẩm định #268: bản cũ miễn trừ G10 chỉ vì có một dòng APPROVED (không xác minh chữ ký, bỏ qua REJECTED
    thu hồi về sau, timestamp rỗng coi là «trước mốc»), và lấy lần ký SỚM NHẤT của G4. Nay dùng chung
    gate_contract._latest_authoritative_record (bất thường ⇒ None ⇒ không miễn trừ); thời điểm không parse được ⇒
    không miễn trừ (fail-closed)."""
    root = Path(repo_root) if repo_root else BASE
    try:
        so = json.loads((Path(out_dir) / "approval_ledger.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False, "không có sổ cái phê duyệt"
    if not isinstance(so, list):
        return False, "sổ cái không đúng dạng"
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import gate_contract as GC  # noqa: PLC0415
    except Exception as e:  # noqa: BLE001 — không nạp được ⇒ không miễn trừ (fail-closed)
        return False, f"không nạp được gate_contract: {type(e).__name__}"
    moc = datetime.fromisoformat(moc_luat + "T00:00:00+07:00")
    for g in cong:
        try:
            rec = GC._latest_authoritative_record(so, g, study, root)
        except Exception:  # noqa: BLE001
            rec = None
        if not isinstance(rec, Mapping) or str(rec.get("decision") or "").upper() != "APPROVED":
            continue
        if rec.get("is_synthetic") or rec.get("synthetic"):
            continue
        ts = str(rec.get("timestamp_utc") or rec.get("timestamp") or "").strip()
        try:
            luc = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            continue
        if luc.tzinfo is None:
            continue
        if luc < moc:
            return True, f"{g} đã ký {luc.date().isoformat()} (bản ghi đang hiệu lực, trước mốc luật {moc_luat})"
    return False, f"không có {'/'.join(cong)} đang hiệu lực ký trước mốc {moc_luat}"


# ───────────────────────────── kiểm nội dung trước khi xuất SPSS/R ─────────────────────────────
def kiem_noi_dung_xuat(out_dir: Path, study: str, tu_dien: Path, cot_xuat: Iterable[str]) -> List[str]:
    """Lỗi NỘI DUNG chặn xuất .sav/.rds (bác sĩ duyệt 15/11/2026: «kiểm cả nội dung biến, không chỉ kiểm khớp»).

    1. từ điển còn ô [CẦN…] trong tên/nhãn ⇒ biến chưa được định nghĩa;
    2. từ điển G5 dựng từ BỘ MẪU CHUNG (G5_checkpoint.specialty ≠ bo_bien_rieng) hoặc lệch bộ biến riêng;
    3. ma trận mục tiêu–biến chưa ĐẠT;
    4. biến của ma trận (trừ phái sinh) vắng trong bộ cột xuất."""
    out_dir = Path(out_dir)
    loi: List[str] = []
    td, _, loi_td = _doc_csv(Path(tu_dien))
    if loi_td or td is None:
        return [loi_td or f"không có từ điển {Path(tu_dien).name}"]
    giu = [x.get("Variable / Field Name", "") for x in td
           if re.search(r"\[\s*C[ẦA]N", (x.get("Field Label") or "") + (x.get("Variable / Field Name") or ""))]
    if giu:
        loi.append(f"từ điển còn {len(giu)} biến giữ chỗ «[CẦN…]» chưa định nghĩa: {', '.join(giu[:8])}")
    try:
        cp = json.loads((out_dir / "G5_checkpoint.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        cp = None
    if isinstance(cp, dict) and cp.get("specialty") and cp.get("specialty") != "bo_bien_rieng":
        loi.append(f"từ điển G5 dựng từ BỘ MẪU CHUNG (chuyên khoa `{cp.get('specialty')}`), không phải bộ biến riêng "
                   "của đề tài")
    bo_bien, _ = doc_bo_bien(out_dir)
    if bo_bien is None:
        loi.append(f"đề tài chưa có {TEP_BO_BIEN} — biến xuất không truy được về mục tiêu")
    else:
        lech = sorted({x.get("Variable / Field Name", "") for x in td} ^ set(bo_bien))
        if lech:
            loi.append(f"từ điển lệch bộ biến riêng ở {len(lech)} biến: {', '.join(lech[:8])}")
        # Cùng TÊN chưa đủ (E5, 15/11/2026): từng thuộc tính của biến phải giống bộ biến đã duyệt ở G3.
        lech_tt = []
        for x in td:
            ten = x.get("Variable / Field Name")
            khac = lech_thuoc_tinh(bo_bien[ten], x) if ten in bo_bien else []
            if khac:
                lech_tt.append(f"{ten} ({', '.join(_TEN_GON_COT.get(c, c) for c in khac)})")
        if lech_tt:
            loi.append(f"từ điển khác bộ biến riêng ở THUỘC TÍNH của {len(lech_tt)} biến: {'; '.join(lech_tt[:6])}")
    kq = kiem(out_dir, study)
    if kq["trang_thai"] != TRANG_THAI_DAT:
        loi.append("ma trận mục tiêu–biến chưa ĐẠT: " + ("; ".join(x["noi_dung"] for x in kq["loi"][:4])
                                                       or kq["trang_thai"]))
    else:
        phai_sinh = doc_phai_sinh(out_dir)
        cot = set(cot_xuat)
        # Checkbox REDCap xuất thành `<bien>___<mã>` (một cột mỗi lựa chọn) — có ít nhất một cột như vậy là CÓ biến.
        cot_goc = cot | {c.split("___", 1)[0] for c in cot if "___" in c}
        thieu = sorted({r["bien"] for r in doc_ma_tran(out_dir)[0] or [] if r.get("bien")
                        and r["bien"] not in phai_sinh and r["bien"] not in cot_goc
                        and r.get("kieu") != "van_ban"})
        if thieu:
            loi.append(f"biến của ma trận vắng trong tệp xuất: {', '.join(thieu[:10])}")
    return loi


# ───────────────────────────── phiếu nộp Hội đồng Đạo đức ↔ ma trận/từ điển ─────────────────────────────
def kiem_phieu_hoi_dong(out_dir: Path, study: str, *, meta: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Mỗi mã câu hỏi của ma trận (cột cau_hoi dạng «C3», «TT1») phải có trong phiếu đã nộp Hội đồng Đạo đức:
    hồ sơ G2 (`G2_A3_ETHICS_PACKAGE_<mã>.md`) + phiếu thu thập `PHIEU_THU_THAP_SO_LIEU_<mã>.md` + đề cương nộp
    `DE_CUONG_NOP_HOI_DONG_<mã>.md` + các tệp khai ở gate_params.G2.phieu_nop_hoi_dong (đường dẫn tương đối).
    Trả {trang_thai: DAT|CHUA_DAT|KHONG_AP_DUNG|KHONG_DO_DUOC, loi[], nguon[]}."""
    out_dir = Path(out_dir)
    meta = dict(meta) if meta is not None else doc_meta(out_dir)
    dong, loi_ct = doc_ma_tran(out_dir)
    if loi_ct or dong is None:
        return {"trang_thai": "KHONG_DO_DUOC", "loi": loi_ct or [f"chưa có {TEP_MA_TRAN}"], "nguon": []}
    ma = sorted({str(r.get("cau_hoi") or "").strip() for r in dong
                 if _MA_CAU_HOI.match(str(r.get("cau_hoi") or "").strip())})
    if not ma:
        return {"trang_thai": "KHONG_AP_DUNG", "loi": [], "nguon": [],
                "ghi_chu": "ma trận không có mã câu hỏi (đề tài không dùng phiếu/công cụ có mã câu)"}
    # CÙNG nguồn phiếu với trục «công cụ thu thập ↔ từ điển» của G5-AUTO-11 (nhat_quan_xuyen_cong._truc_cong_cu):
    # PHIEU_THU_THAP_SO_LIEU_<mã>.md (tên chuẩn) và đề cương nộp Hội đồng — giả lập lần 3 (15/11/2026) đo được hai luật
    # đòi hai cách khai khác nhau cho CÙNG một phiếu.
    tep: List[Path] = [out_dir / f"G2_A3_ETHICS_PACKAGE_{study}.md", out_dir / f"PHIEU_THU_THAP_SO_LIEU_{study}.md",
                       out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"]
    khai = _gp(meta, "G2").get("phieu_nop_hoi_dong") or []
    if isinstance(khai, str):
        khai = [khai]
    for x in khai:
        p = (out_dir / str(x)).resolve()
        try:
            p.relative_to(out_dir.resolve())
        except ValueError:
            continue  # chỉ nhận tệp trong thư mục đề tài
        tep.append(p)
    van = ""
    nguon = []
    for p in tep:
        try:
            t = p.read_text(encoding="utf-8") if p.suffix.lower() in (".md", ".txt", ".csv", ".json") else ""
        except (OSError, UnicodeDecodeError):
            t = ""
        if t:
            van += "\n" + t
            nguon.append(p.name)
    if not van:
        return {"trang_thai": "KHONG_DO_DUOC", "loi": ["không đọc được hồ sơ G2/phiếu đã khai"], "nguon": []}
    # Ranh giới chặt: «G2_A3_ETHICS» (tên tệp) KHÔNG phải câu «A3»; «A3.», «A3)», «Câu A3:», «| A3 |» là câu.
    vang = [m for m in ma if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(m)}(?![A-Za-z0-9_])", van, re.IGNORECASE)]
    return {"trang_thai": "CHUA_DAT" if vang else "DAT",
            "loi": ([f"{len(vang)} mã câu hỏi của ma trận không có trong phiếu nộp Hội đồng: {', '.join(vang[:12])}"]
                    if vang else []),
            "nguon": nguon, "so_ma": len(ma)}


# ───────────────────────────── khung ma trận ─────────────────────────────
def khung(out_dir: Path, study: str, *, meta: Optional[Mapping[str, Any]] = None) -> List[Dict[str, str]]:
    """Khung ma trận từ mục tiêu G1: mỗi yếu tố một dòng, kết cục chính G1 thành dòng ket_cuc_chinh; bien = [CẦN]."""
    meta = dict(meta) if meta is not None else doc_meta(out_dir)
    ra: List[Dict[str, str]] = []
    po = _gp(meta, "G1").get("primary_outcome") or _gp(meta, "G0").get("primary_outcome")
    ten_kc = po.get("name") if isinstance(po, Mapping) else po
    for k, muc in enumerate(muc_tieu_g1(meta), 1):
        if k == 1 and ten_kc:
            ra.append({"muc_tieu": "1", "khai_niem": str(ten_kc), "vai_tro": "ket_cuc_chinh",
                       "bien": "[CẦN tên biến trong _bo-bien-rieng.csv]", "kieu": kieu_ket_cuc_g1(meta) or "[CẦN]",
                       "cau_hoi": "[CẦN mã câu/nguồn]", "cong_cu": "[CẦN công cụ đo]", "phan_tich_sap": "§4",
                       "ghi_chu": "kết cục chính đã chốt ở G1"})
        yt = tach_yeu_to(muc)
        for x in (yt or [muc[:80]]):
            ra.append({"muc_tieu": str(k), "khai_niem": x, "vai_tro": "yeu_to" if yt else "[CẦN vai trò]",
                       "bien": "[CẦN]", "kieu": "[CẦN]", "cau_hoi": "[CẦN]", "cong_cu": "[CẦN]",
                       "phan_tich_sap": "[CẦN §]", "ghi_chu": ""})
    return ra


def ghi_khung(out_dir: Path, study: str) -> Tuple[Optional[Path], str]:
    p = Path(out_dir) / TEP_MA_TRAN
    if p.exists():
        return None, f"{p.name} đã có — không ghi đè"
    dong = khung(out_dir, study)
    if not dong:
        return None, "G1 chưa chốt mục tiêu — chưa dựng được khung"
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(COT), lineterminator="\n")
        w.writeheader()
        w.writerows(dong)
    return p, f"đã dựng khung {len(dong)} dòng"


# ───────────────────────────── CLI ─────────────────────────────
def _in(kq: Mapping[str, Any], study: str) -> None:
    bt = {TRANG_THAI_DAT: "🟢 ĐẠT", TRANG_THAI_CHUA_DAT: "🔴 CHƯA ĐẠT", TRANG_THAI_KHONG_CO: "⚪ CHƯA CÓ"}
    t = kq["tom_tat"]
    print(f"MA TRẬN MỤC TIÊU → BIẾN — {study}: {bt.get(kq['trang_thai'], kq['trang_thai'])} "
          f"({t['so_dong']} dòng · {t['so_muc_tieu']} mục tiêu · {t['so_loi']} lỗi · {t['so_canh_bao']} cảnh báo)")
    for x in kq["loi"]:
        print(f"  🔴 {x['ma']} {x['noi_dung']}")
    for x in kq["canh_bao"]:
        print(f"  🟡 {x['ma']} {x['noi_dung']}")
    print("Chỉ ĐỌC và BÁO. Cần bác sĩ kiểm chứng.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Ma trận mục tiêu → biến → câu hỏi → phân tích SAP (kiểm đồng bộ).")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem", help="kiểm ma trận (mã 0 ĐẠT · 1 CHƯA ĐẠT · 2 CHƯA CÓ)")
    k.add_argument("--study", required=True)
    k.add_argument("--json", action="store_true")
    m = sub.add_parser("mau", help="dựng khung ma trận từ mục tiêu G1")
    m.add_argument("--study", required=True)
    m.add_argument("--ghi", action="store_true", help=f"ghi {TEP_MA_TRAN} (chỉ khi chưa có)")
    a = ap.parse_args(argv)
    study = re.sub(r"[^\w\-]", "_", a.study.strip())
    out = BASE / "exports" / study
    if a.lenh == "kiem":
        kq = kiem(out, study)
        if a.json:
            print(json.dumps(kq, ensure_ascii=False, indent=1))
        else:
            _in(kq, study)
        return {TRANG_THAI_DAT: 0, TRANG_THAI_CHUA_DAT: 1}.get(kq["trang_thai"], 2)
    if a.ghi:
        p, ghi_chu = ghi_khung(out, study)
        print(("✓ " if p else "• ") + ghi_chu + (f": {p.as_posix()}" if p else ""))
        return 0 if p else 1
    w = csv.DictWriter(sys.stdout, fieldnames=list(COT), lineterminator="\n")
    w.writeheader()
    w.writerows(khung(out, study))
    return 0


if __name__ == "__main__":
    sys.exit(main())
