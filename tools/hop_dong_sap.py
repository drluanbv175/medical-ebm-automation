#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hop_dong_sap.py — HỢP ĐỒNG SAP MÁY ĐỌC (`G4_SAP_CONTRACT_<mã>.json`) và BỘ ĐỌC SAP DUY NHẤT.

Vì sao (bác sĩ duyệt 23/11/2026): phần lớn lỗi thật hai ngày qua là G6 và G7 hiểu SAP KHÁC NHAU — họ mô hình (logistic
có điều kiện), phương pháp KTC hiệu số nguy cơ (Newcombe), phân tích chính khi gán đa trị, danh sách phân tích độ nhạy,
α và số phía — vì mỗi công cụ tự dò chữ trong SAP bằng biểu thức riêng. Nay SAP được ĐỌC MỘT LẦN, ở đây, thành một hợp
đồng có cấu trúc; G6 (`chay_sap_g6 kiem`, G6-AUTO-09) và G7 (`run_g7_auto`, G7-AUTO-05/06/08) đọc HỢP ĐỒNG, không đọc
chữ SAP. Các hàm dò chữ trước đây nằm rải ở g6_quality_gate / g4_quality_gate / chay_sap_g6 / run_g7_auto /
quyet_dinh_da_chot nay sống ở đây; tên cũ ở các mô-đun đó chỉ là bí danh trỏ về đây (một bộ đọc, không hai bản).

Hợp đồng (schema `SCHEMA`):
  thiet_ke · kieu_ghep · phan_tich_chinh (kết cục, họ mô hình, liên kết, biến độc lập, cụm, bộ ghép, đơn vị phơi nhiễm,
  quần thể) · khoang_tin_cay (mức, phương pháp KTC hiệu số nguy cơ, phương pháp KTC tỷ lệ) · gia_thuyet (α, số phía,
  khung, biên) · du_lieu_thieu (phương pháp, m, phân tích chính) · bien_co_hiem · do_nhay[] · nhom_con[] · phan_mem ·
  phan_tich_bat_buoc[] · phan_tich_phu_trong_cau[] · thay_doi_sau_khoa[] · muc{§: tiêu đề, dòng, nhãn}.
  v2 (24/11/2026) thêm so_lieu_ky · ket_cuc_sap · seed_sap · alpha_sap · khai_bao · dong_khai · nhac; v3 (24/11/2026)
  thêm pls_sem (khối PLS-SEM của §4: mô hình đo lường/cấu trúc, bootstrap, PLSpredict, xử lý thiếu, hạt giống — None
  khi SAP không khai); v4 (05/12/2026) thêm da_so_sanh (§8: phương pháp hiệu chỉnh đa so sánh, số kết cục chính —
  `da_so_sanh_sap`); v5 (05/12/2026) thêm gia_dinh (ô «Giả định» của §5: cách xử lý SAP định trước khi giả định
  của mô hình chính bị vi phạm — `gia_dinh_sap`); v6 (06/12/2026) thêm ngoai_pham_vi (§4: phương pháp có tên trong y
  văn mà bộ máy G6 CHƯA chạy — danh sách máy đọc `NGOAI_PHAM_VI`, `phuong_phap_ngoai_pham_vi`); v7 (23/12/2026) thêm
  cach_tinh (§4/§5/§9: cách xử lý trùng thời điểm của Cox, mô hình Cox chung cho biến nhóm từ ba mức, trọng số phân
  tích gộp — `cach_tinh_sap`). Hợp đồng v1…v6 vẫn hợp lệ: `kiem` chỉ so khoá của phiên bản đó.

Khoá và băm:
  • `sha256_sap_noi_dung` = SHA-256 văn bản SAP (bỏ đúng dòng băm hợp đồng) — SAP đổi sau khi lập ⇒ hợp đồng cũ;
  • `sha256_hop_dong` = SHA-256 JSON chuẩn của phần lõi (schema, mã, tệp SAP, sha256_sap_noi_dung, noi_dung);
  • G4 ghi dòng «→ Hợp đồng SAP máy đọc: … sha256 <băm>» vào CHỨNG CHỈ KHOÁ (PHẦN 5) — chữ ký G4 trên SAP vì thế khoá
    luôn hợp đồng (nguồn `sinh_khi_dung`);
  • SAP ĐÃ KÝ trước khi có hợp đồng: hợp đồng suy từ chính văn bản đã ký, nguồn `suy_tu_ban_ky`, KHÔNG sửa SAP, không
    bắt ký lại — sổ cái phải có phê duyệt G4 trùng nội dung SAP hiện tại (01/12/2026: đo trên cây chính, SAP C1a đã sửa
    sau khi ký và BTM chưa ký G4 lần nào, nhưng cả hai từng mang hợp đồng «suy từ bản ký» lập ở worktree không có
    sổ cái). 02/12/2026: luật đó áp cả khi ĐỌC — `doc`/`kiem` soi lại nhãn nguồn của MỌI hợp đồng «suy từ bản ký»
    (tệp lập trước luật, hoặc suy tại chỗ khi chưa có tệp): không có sổ cái chứng minh ⇒ lỗi «chưa đo được», không
    bao giờ báo hợp lệ (đo 02/12: hợp đồng BTM lập 23/11 vẫn in «✓ hợp lệ» dù BTM không có sổ cái nào). Ngoại lệ duy
    nhất: đề tài tổng hợp (study_kind = synthetic_test, không thuộc danh sách đề tài thật).

Kiểm (`kiem`): đúng schema · băm hợp đồng khớp · SAP chưa đổi · hợp đồng = bộ đọc chạy lại trên SAP hiện tại · băm
trong chứng chỉ khớp (nguồn `sinh_khi_dung`) hoặc SAP không có dòng băm (nguồn `suy_tu_ban_ky`) · nguồn
`suy_tu_ban_ky` phải có sổ cái chứng minh SAP hiện tại đã ký G4 (`chung_minh_suy_tu_ban_ky`, áp trong `doc`). Bất kỳ
lệch nào ⇒ lỗi; nơi tiêu thụ CHẶN.

Dùng:
  python3 tools/hop_dong_sap.py ghi  --study <mã> [--suy-tu-ban-ky]   # lập/làm mới hợp đồng (+ băm vào chứng chỉ)
  python3 tools/hop_dong_sap.py kiem --study <mã> [--json] [--goc-so-cai <cây chính>]
                                                                    # mã 0 hợp lệ · 1 lệch/thiếu/chưa đo · 3 tham số sai
  (ở worktree sổ cái không có cạnh SAP — thêm --goc-so-cai <gốc repo cây chính> để CHỈ ĐỌC sổ cái thật)
Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import placeholder_contract as PC  # noqa: E402

SCHEMA = "ebm.g4_sap_contract/7"
#: phiên bản 1 (23/11/2026) — vẫn đọc được: kiểm đúng các khoá v1, các trường v2 suy từ CHÍNH văn bản SAP đã khớp băm
SCHEMA_V1 = "ebm.g4_sap_contract/1"
KHOA_V1 = ("thiet_ke", "kieu_ghep", "phan_tich_chinh", "khoang_tin_cay", "gia_thuyet", "du_lieu_thieu", "bien_co_hiem",
           "do_nhay", "nhom_con", "phan_mem", "phan_tich_bat_buoc", "phan_tich_phu_trong_cau", "thay_doi_sau_khoa",
           "muc")
#: phiên bản 2 (24/11/2026) — vẫn đọc được (hợp đồng BTM/C1a suy từ bản ký): kiểm đúng các khoá v2; trường v3
#: (`pls_sem`, 24/11/2026) suy từ CHÍNH văn bản SAP đã khớp băm
SCHEMA_V2 = "ebm.g4_sap_contract/2"
KHOA_V2 = KHOA_V1 + ("so_lieu_ky", "ket_cuc_sap", "seed_sap", "alpha_sap", "khai_bao", "dong_khai", "nhac")
#: phiên bản 3 (24/11/2026) — vẫn đọc được: kiểm đúng các khoá v3; trường v4 (`da_so_sanh`, 05/12/2026) suy từ CHÍNH
#: văn bản SAP đã khớp băm (không lập lại, không ký lại SAP)
SCHEMA_V3 = "ebm.g4_sap_contract/3"
KHOA_V3 = KHOA_V2 + ("pls_sem",)
#: phiên bản 4 (05/12/2026) — vẫn đọc được: kiểm đúng các khoá v4; trường v5 (`gia_dinh`, 05/12/2026) suy từ CHÍNH văn
#: bản SAP đã khớp băm (không lập lại, không ký lại SAP)
SCHEMA_V4 = "ebm.g4_sap_contract/4"
KHOA_V4 = KHOA_V3 + ("da_so_sanh",)
#: phiên bản 5 (05/12/2026) — vẫn đọc được: kiểm đúng các khoá v5; trường v6 (`ngoai_pham_vi`, 06/12/2026) suy từ CHÍNH
#: văn bản SAP đã khớp băm (không lập lại, không ký lại SAP)
SCHEMA_V5 = "ebm.g4_sap_contract/5"
KHOA_V5 = KHOA_V4 + ("gia_dinh",)
#: phiên bản 6 (06/12/2026) — vẫn đọc được: kiểm đúng các khoá v6; trường v7 (`cach_tinh`, 23/12/2026) suy từ CHÍNH văn
#: bản SAP đã khớp băm (không lập lại, không ký lại SAP)
SCHEMA_V6 = "ebm.g4_sap_contract/6"
KHOA_V6 = KHOA_V5 + ("ngoai_pham_vi",)
SCHEMA_HO_TRO = (SCHEMA, SCHEMA_V6, SCHEMA_V5, SCHEMA_V4, SCHEMA_V3, SCHEMA_V2, SCHEMA_V1)
#: khoá nội dung mà mỗi phiên bản cũ khoá trong băm — `kiem` chỉ đối chiếu đúng các khoá đó
KHOA_THEO_SCHEMA = {SCHEMA_V1: KHOA_V1, SCHEMA_V2: KHOA_V2, SCHEMA_V3: KHOA_V3, SCHEMA_V4: KHOA_V4,
                    SCHEMA_V5: KHOA_V5, SCHEMA_V6: KHOA_V6}
NGUON_SINH = "sinh_khi_dung"
NGUON_SUY = "suy_tu_ban_ky"
NGUON_HOP_LE = (NGUON_SINH, NGUON_SUY)


def ten_tep(study: str) -> str:
    return f"G4_SAP_CONTRACT_{study}.json"


def ten_sap(study: str) -> str:
    return f"G4_A5_SAP_FINAL_{study}.md"


# ─────────────────────────── dòng băm trong chứng chỉ khoá (PHẦN 5) ───────────────────────────
NHAN_DONG_BAM = "Hợp đồng SAP máy đọc"
DONG_BAM_RE = re.compile(rf"^[ \t]*→ {NHAN_DONG_BAM}:[^\n]*?\bsha256 ([0-9a-f]{{64}})[^\n]*(?:\n|\Z)", re.M)


def dong_bam(study: str, bam: str) -> str:
    return f"  → {NHAN_DONG_BAM}: {ten_tep(study)} · sha256 {bam}"


def bo_dong_bam(sap: str) -> str:
    """Văn bản SAP bỏ dòng băm hợp đồng — phần nội dung mà hợp đồng mô tả (dòng băm không tự mô tả chính nó)."""
    return DONG_BAM_RE.sub("", sap or "")


def bam_trong_sap(sap: str) -> List[str]:
    """Các giá trị băm hợp đồng ghi trong SAP (thường 0 hoặc 1)."""
    return DONG_BAM_RE.findall(sap or "")


def bam_sap(sap: str) -> str:
    return hashlib.sha256(bo_dong_bam(sap).encode("utf-8")).hexdigest()


_PHAN_RE = re.compile(r"^##[ \t]*PHẦN[ \t]*(\d+)\b[^\n]*\n(.*?)(?=^##[ \t]|\Z)", re.M | re.S)


def chen_dong_bam(sap: str, study: str, bam: str) -> Optional[str]:
    """SAP với dòng băm hợp đồng ngay dưới khung chứng chỉ khoá (PHẦN 5); đã có dòng ⇒ thay tại chỗ.

    None ⇒ SAP không có PHẦN 5 mang khung chứng chỉ (sai khuôn) — không tự dựng chứng chỉ."""
    moi = dong_bam(study, bam)
    if DONG_BAM_RE.search(sap):
        return DONG_BAM_RE.sub(moi + "\n", sap, count=1)
    m = next((x for x in _PHAN_RE.finditer(sap) if x.group(1) == "5"), None)
    if not m:
        return None
    than = m.group(2)
    k = re.search(r"^[ \t]*╚[^\n]*\n", than, re.M)
    if not k:
        return None
    vi_tri = m.start(2) + k.end()
    return sap[:vi_tri] + moi + "\n" + sap[vi_tri:]


# ─────────────────────────── tiện ích chữ ───────────────────────────
#: chú thích soạn thảo run_g4_auto gắn sau dòng SAP điền sẵn — không phải nội dung (quyet_dinh_da_chot trỏ về đây)
GHI_CHU_DIEN_SAN_RE = re.compile(r"\s*\*\(điền sẵn từ quyết định đã chốt[^)]*\)\*")
_NGOAC_MOT_DONG = re.compile(r"\[[^\[\]\n]*\]|<[^<>\n]*>")


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def bo_dau_d(s: str) -> str:
    """bo_dau + «đ» → «d» (NFD không tách «đ») — để từ khoá «có điều kiện» khớp."""
    return bo_dau(s).replace("đ", "d")


def co_noi_dung(v: Any) -> bool:
    t = PC.chu_sach(v).strip()
    return bool(t) and not PC.co_o_trong(t)


def bo_nhan_chua_dien(van_ban: str) -> str:
    """Bóc NGUYÊN nhãn chưa điền (gồm cả câu ví dụ nằm BÊN TRONG nhãn) trước khi đọc giá trị.

    Sự cố 03/10/2026: «[CẦN BÁC SĨ ẤN ĐỊNH — ví dụ: set.seed(2026)]» bị đọc thành seed 2026 đã chốt. Ngoặc đóng trên
    cùng dòng mà mang dấu hiệu ô trống ⇒ thay bằng khoảng trắng; nhãn MỞ không đóng trên dòng ⇒ cắt từ chỗ mở tới hết
    dòng.
    Ô trống trần không ngoặc («___», «CHƯA XÁC NHẬN») KHÔNG cắt."""
    def _thay(m: re.Match) -> str:
        return " " if PC.co_o_trong(m.group(0), PC.TAT_CA_HO) else m.group(0)

    ra = []
    for dong in (van_ban or "").splitlines():
        dong = _NGOAC_MOT_DONG.sub(_thay, dong)
        mo = [m.start() for ho in PC.TAT_CA_HO for bt in PC.mau(ho) for m in bt.finditer(dong)
              if m.group(0)[:1] in "[<"]
        ra.append(dong[:min(mo)] if mo else dong)
    return "\n".join(ra)


# ─────────────────────────── cắt mục SAP ───────────────────────────
_MUC_RE = re.compile(r"^#{2,4}\s*§\s*(\d{1,2})\b([^\n]*)\n(.*?)(?=^#{2,4}\s*§\s*\d|^#{1,2}\s|\Z)", re.M | re.S)


def muc_than(sap: str, so: int) -> str:
    """Thân §so của SAP (tới § kế tiếp / tiêu đề «#»/«##»)."""
    m = re.search(rf"^#{{2,4}}\s*§\s*{so}\b[^\n]*\n(.*?)(?=^#{{2,4}}\s*§\s*\d|^#{{1,2}}\s|\Z)", sap or "", re.M | re.S)
    return m.group(1) if m else ""


def cac_muc(sap: str) -> Dict[str, Tuple[str, str, str]]:
    """{số §: (tiêu đề, thân, nguyên văn gồm dòng tiêu đề)} — § trùng số thì lấy lần đầu."""
    ra: Dict[str, Tuple[str, str, str]] = {}
    for m in _MUC_RE.finditer(sap or ""):
        ra.setdefault(m.group(1), (m.group(2).strip(), m.group(3), m.group(0)))
    return ra


# ─────────────────────────── họ mô hình (SAP §4) ───────────────────────────
#: từ khoá SAP §4 (đã bỏ dấu, chữ thường) theo họ mô hình
HO_SAP = (
    # PLS-SEM (23/11/2026) là họ RIÊNG và ĐỘC QUYỀN (ho_mo_hinh): khối PLS-SEM nhắc «CB-SEM», «mô hình tuyến tính
    # chuẩn» (PLSpredict)… không được kéo theo họ tuyến tính/logistic
    ("pls_sem", ("pls-sem", "pls path", "partial least squares", "binh phuong toi thieu tung phan")),
    # chuỗi thời gian ngắt quãng (04/12/2026) — họ RIÊNG và ĐỘC QUYỀN: khối hồi quy phân đoạn nhắc «REML» (từ khoá của
    # meta) và «tuyến tính»; để các họ đó lọt vào thì script G6 chạy OLS `lm()` bỏ qua tự tương quan vẫn qua G6-AUTO-09
    ("its", ("hoi quy phan doan", "segmented regression", "interrupted time series", "chuoi thoi gian ngat quang")),
    # trước–sau GHÉP CẶP (05/12/2026, M7) — họ RIÊNG và ĐỘC QUYỀN như ITS: dòng §4 «phép thử t ghép cặp … hiệu trung
    # bình» kích hoạt cả «t-test» (tuyến tính), dòng McNemar kích hoạt «newcombe» (hiệu nguy cơ) ⇒ script G6 chạy
    # t.test hai mẫu độc lập hay prop.test hai nhóm vẫn qua G6-AUTO-09. Từ khoá chặt: «ghép cặp» trần là của bệnh–chứng
    # ghép cặp cá thể (họ logistic_dk) — không dùng.
    ("paired", ("t ghep cap", "paired t", "paired-sample", "mcnemar")),
    # ĐO LẶP (06/12/2026, M1) — họ RIÊNG và ĐỘC QUYỀN: mô hình hỗn hợp/GEE cho nhiều lần đo trên cùng người. Dò bằng
    # `_DO_LAP_RE` trên §4 đã bỏ dòng «Hiệu chỉnh cụm» và mọi ô «[CẦN …]» (khung thử nghiệm cụm in sẵn «vd mô hình hiệu
    # ứng hỗn hợp hoặc GEE» trong ô chờ thống kê viên — đó không phải phương pháp đã khai); từ khoá dưới chỉ để liệt kê.
    ("do_lap", ("mo hinh hon hop", "mixed model", "mixed-effects", "gee", "phuong trinh uoc luong tong quat")),
    # NGUY CƠ CẠNH TRANH (06/12/2026, M2) — họ RIÊNG và ĐỘC QUYỀN: §4 Fine–Gray nhắc «hazard»/«Cox theo nguyên nhân»
    # (họ cox); để họ cox lọt vào thì script KM/Cox coi biến cố cạnh tranh là kiểm duyệt (1 − KM ước lượng quá tỷ lệ mắc
    # tích luỹ — Austin 2016, PMID 26858290) vẫn qua G6-AUTO-09. Dò bằng `_CANH_TRANH_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("canh_tranh", ("fine-gray", "fine gray", "nguy co canh tranh", "bien co canh tranh", "competing risk",
                    "subdistribution", "aalen-johansen")),
    # CA–THUẦN TẬP (17/12/2026, loại 8/23 — biến thể case_cohort) — họ RIÊNG và ĐỘC QUYỀN: §4 nhắc «Cox», «hazard»,
    # «hazard tỷ lệ» (họ cox) — để họ cox lọt vào thì script Cox KHÔNG trọng số trên mẫu ca–thuần tập (ca bị chọn thừa
    # ⇒ HR lệch, sai số chuẩn mô hình sai — Barlow 1999, PMID 10580779; Sharp 2014, PMID 24972092) vẫn qua G6-AUTO-09.
    # Dò bằng `_CA_THUAN_TAP_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("ca_thuan_tap", ("ca-thuan tap", "ca–thuan tap", "case-cohort", "case cohort", "tieu thuan tap", "subcohort")),
    # CHUỖI CA TỰ ĐỐI CHỨNG (17/12/2026, loại 10/23 — biến thể self_controlled_case_series) — họ RIÊNG và ĐỘC QUYỀN: §4
    # nhắc «Poisson» (họ poisson) — để họ đó lọt vào thì script Poisson GIỮA người (so tỷ suất giữa người phơi nhiễm và
    # không — mọi người trong mẫu đều là ca, không có người không biến cố) vẫn qua G6-AUTO-09; phương pháp lấy điều kiện
    # theo người (Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518). Dò bằng `_SCCS_RE` trên §4 bỏ ô «[…]».
    ("sccs", ("chuoi ca tu doi chung", "self-controlled case series", "self controlled case series", "sccs")),
    # NGHIÊN CỨU SINH THÁI (17/12/2026, loại 11/23 — biến thể ecological) — họ RIÊNG và ĐỘC QUYỀN: §4 nhắc «nhị thức
    # âm» (họ nhi_thuc_am), «Poisson» (họ poisson) — đơn vị phân tích là KHU VỰC với offset log số ca KỲ VỌNG (chuẩn hoá
    # gián tiếp); để các họ đó lọt vào thì script nhị thức âm theo NGƯỜI (kết cục đếm của từng người, offset thời gian
    # theo dõi) vẫn qua G6-AUTO-09 (Morgenstern 1995, PMID 7639884). Dò bằng `_SINH_THAI_RE` trên §4 bỏ ô «[…]».
    ("sinh_thai", ("nghien cuu sinh thai", "phan tich sinh thai", "hoi quy sinh thai", "thiet ke sinh thai",
                   "ecological study", "ecological regression", "ecological analysis", "ecological design")),
    # LIÊN QUAN DI TRUYỀN (17/12/2026, loại 12/23 — biến thể genetic_association) — họ RIÊNG và ĐỘC QUYỀN: §4 nhắc «hồi
    # quy logistic» (họ logistic) và «tỷ số chênh» — phơi nhiễm là SỐ BẢN SAO ALEN của một biến thể, kèm cân bằng
    # Hardy–Weinberg, xu hướng Cochran–Armitage và các mô hình di truyền thay thế; để họ logistic lọt vào thì logistic
    # theo phơi nhiễm thường (không kiểu gen) vẫn qua G6-AUTO-09 (STREGA 2009, PMID 19189221). Dò bằng `_DI_TRUYEN_RE`
    # trên §4 bỏ ô «[…]».
    ("di_truyen", ("lien quan di truyen", "nghien cuu di truyen", "phan tich di truyen", "genetic association",
                   "gene-disease association", "genotype-phenotype association")),
    # THỬ NGHIỆM NGẪU NHIÊN GIAI THỪA (17/12/2026, loại 13/23 — biến thể factorial_rct) — họ RIÊNG và ĐỘC QUYỀN: §4 nhắc
    # «hồi quy tuyến tính», «ANCOVA», «hiệu số trung bình» (họ linear) — hai so sánh chính trên CÙNG người tham gia, kèm
    # ước lượng tương tác và phân tích nhiều nhánh; để họ linear lọt vào thì hồi quy theo MỘT biến nhóm (bỏ yếu tố kia)
    # vẫn qua G6-AUTO-09 (CONSORT giai thừa 2023, PMID 38051324). Dò bằng `_GIAI_THUA_RE` trên §4 bỏ ô «[…]».
    ("giai_thua", ("thu nghiem ngau nhien giai thua", "thu nghiem giai thua", "phan tich giai thua",
                   "thiet ke giai thua", "factorial trial", "factorial design", "factorial randomi",
                   "factorial analysis")),
    # ĐIỂM XU HƯỚNG — trọng số nghịch đảo xác suất điều trị (06/12/2026, M3) — họ RIÊNG và ĐỘC QUYỀN: khối IPTW nhắc
    # «hồi quy logistic» (mô hình điểm xu hướng), «hiệu nguy cơ»/«hiệu trung bình» (hiệu ứng) — để các họ đó lọt vào thì
    # script hồi quy KHÔNG trọng số (bỏ qua nhiễu do chỉ định mà SAP đã định xử lý) vẫn qua G6-AUTO-09. Dò bằng
    # `_DIEM_XU_HUONG_RE` trên §4 đã bỏ ô «[CẦN …]»; GHÉP CẶP điểm xu hướng là phương pháp KHÁC (ngoài phạm vi bộ máy).
    ("diem_xu_huong", ("iptw", "trong so nghich dao xac suat", "inverse probability", "propensity score weight",
                       "trong so diem xu huong")),
    # NHỊ THỨC ÂM cho kết cục ĐẾM (06/12/2026, M4) — họ RIÊNG và ĐỘC QUYỀN: khối nhị thức âm nhắc «Poisson» (kiểm định
    # quá phân tán so với Poisson) và «binomial» (họ logistic) — để các họ đó lọt vào thì script Poisson thường (KTC hẹp
    # giả trên dữ liệu quá phân tán — Gardner 1995, PMID 7501743) hay logistic vẫn qua G6-AUTO-09. Dò bằng
    # `_NHI_THUC_AM_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("nhi_thuc_am", ("nhi thuc am", "negative binomial", "glm.nb")),
    # ĐỒNG THUẬN hai phương pháp đo (06/12/2026, M5) — họ RIÊNG và ĐỘC QUYỀN: khối Bland–Altman nhắc «t ghép cặp» (độ
    # chệch), «hồi quy tuyến tính» (chệch tỷ lệ), «hệ số tương quan» — để các họ đó lọt vào thì script t ghép cặp hay
    # tương quan Pearson (không đo đồng thuận — Bland & Altman 1986, PMID 2868172) vẫn qua G6-AUTO-09. Dò bằng
    # `_DONG_THUAN_RE` trên §4 đã bỏ ô «[CẦN …]»; «ICC» trần (thiết kế cụm, mô hình hỗn hợp) KHÔNG tính.
    ("dong_thuan", ("bland-altman", "bland altman", "gioi han dong thuan", "limits of agreement", "icc dong thuan")),
    # THỬ NGHIỆM MỘT NHÁNH (08/12/2026, việc 3 — biến thể single_arm) — họ RIÊNG và ĐỘC QUYỀN: khối Simon nhắc «tỷ lệ
    # đáp ứng», «Clopper–Pearson», «nhị thức» — để họ ước lượng tỷ lệ (Wilson) hay logistic lọt vào thì script chỉ in tỷ
    # lệ + KTC, bỏ qua quy tắc dừng của thiết kế hai giai đoạn (KTC/p quy ước chệch sau dừng sớm — Koyama & Chen 2008,
    # PMID 17960777) vẫn qua G6-AUTO-09. Dò bằng `_MOT_NHANH_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("mot_nhanh", ("simon", "mot nhanh", "single-arm", "single arm", "ty le dap ung khong chap nhan")),
    # NGẪU NHIÊN MENDEL hai mẫu (10/12/2026, YC-06 — biến thể mendelian_randomization) — họ RIÊNG và ĐỘC QUYỀN: khối
    # IVW/MR-Egger nhắc «hồi quy có trọng số» (tuyến tính), «nghịch đảo phương sai» (gộp), «hệ số chặn» — để các họ đó
    # lọt vào thì script hồi quy kết cục theo phơi nhiễm quan sát (nhiễu, nhân quả ngược — đúng điều ngẫu nhiên Mendel
    # tránh) vẫn qua G6-AUTO-09. Dò bằng `_MR_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("mr", ("ngau nhien mendel", "mendelian randomization", "mr-egger", "ivw", "trung vi co trong so")),
    # BẢN ĐỒ CHỨNG CỨ (11/12/2026, YC-06 — biến thể scoping_review) — họ RIÊNG và ĐỘC QUYỀN: khối lập bản đồ nhắc «tỷ
    # lệ + KTC Wilson» (ước lượng tỷ lệ), «không gộp hiệu ứng/không phân tích gộp» (meta) — để các họ đó lọt vào thì
    # script gộp hiệu ứng (sai mục đích tổng quan phạm vi — Peters 2020, PMID 33038124) vẫn qua G6-AUTO-09. Dò bằng
    # `_BAN_DO_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("ban_do", ("ban do chung cu", "evidence map", "lap ban do")),
    # LOẠT THỬ NGHIỆM N-of-1 (11/12/2026, YC-06 — biến thể n_of_1) — họ RIÊNG và ĐỘC QUYỀN: khối phân tích nhắc «t một
    # mẫu trên trung bình từng người», «KTC theo t» — để họ tuyến tính lọt vào thì script hồi quy/so sánh hai nhóm (sai
    # đối tượng suy luận: CENT 2015 đòi kết quả TỪNG người) vẫn qua G6-AUTO-09. Dò bằng `_N_CUA_1_RE` trên §4 đã bỏ ô
    # «[CẦN …]».
    ("n_cua_1", ("n-of-1", "n of 1")),
    # BÁO CÁO CA LÂM SÀNG (16/12/2026, loại 3/23 — biến thể case_report) — họ RIÊNG và ĐỘC QUYỀN: khối §4 nhắc «giá trị
    # đầu, cuối, thay đổi» và «không kiểm định» — để họ mô tả tỷ lệ/tuyến tính lọt vào thì script KTC Wilson/hồi quy
    # trên MỘT người bệnh (suy biến, sai đối tượng — CARE 2013 chỉ đòi trình bày ca) vẫn qua G6-AUTO-09. Dò bằng
    # `_MO_TA_CA_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("mo_ta_ca", ("bao cao ca lam sang", "case report")),
    # ĐỒNG THUẬN CHUYÊN GIA DELPHI (16/12/2026, loại 4/23 — biến thể consensus_delphi) — họ RIÊNG và ĐỘC QUYỀN: khối §4
    # nhắc «trung vị, tứ phân vị», «phần trăm chấm 7–9» — để họ mô tả tỷ lệ (KTC Wilson) hay so sánh hai nhóm lọt vào
    # thì script suy luận trên một hội đồng chọn có chủ đích (sai đối tượng — ACCORD 2024 chỉ đòi tổng hợp điểm chấm
    # từng mục theo định nghĩa đồng thuận định trước) vẫn qua G6-AUTO-09. Dò bằng `_DELPHI_RE` trên §4 bỏ ô «[CẦN …]».
    ("delphi", ("delphi",)),
    # GỘP MẠNG LƯỚI (11/12/2026, YC-06 — biến thể network_meta_analysis) — họ RIÊNG và ĐỘC QUYỀN: khối mạng lưới nhắc
    # «phân tích gộp», «hiệu ứng ngẫu nhiên» (meta cặp đôi) — để họ meta lọt vào thì script gộp cặp đôi (chỉ chứng cứ
    # trực tiếp, bỏ so sánh gián tiếp và kiểm tra không nhất quán — PRISMA-NMA S1–S5, Hutton 2015) vẫn qua G6-AUTO-09.
    # Dò bằng `_GOP_MANG_LUOI_RE` trên §4 đã bỏ ô «[CẦN …]».
    ("gop_mang_luoi", ("gop mang luoi", "network meta", "network-meta")),
    ("ordinal", ("proportional odds", "thu bac", "logistic thu tu", "polr", "clmm", "ordinal")),
    ("cox", ("cox", "hazard", "log-rank", "log rank", "thoi gian den bien co", "time-to-event", "kaplan")),
    ("poisson", ("poisson", "log-binomial", "log binomial", "nguy co tuong doi", "relative risk")),
    # logistic CÓ ĐIỀU KIỆN theo bộ ghép là họ RIÊNG (23/11/2026)
    ("logistic_dk", ("logistic co dieu kien", "conditional logistic", "clogit", "conditionallogit")),
    ("logistic", ("logistic", "binomial", "odds ratio", "ty so chenh")),
    ("risk_diff", ("hieu nguy co", "risk difference", "hieu ty le", "newcombe")),
    ("linear", ("tuyen tinh", "linear", "ancova", "t-test", "t test", "chenh lech trung binh", "mean difference",
                "mann-whitney")),
    ("meta", ("meta-analysis", "meta analysis", "phan tich gop", "random effects", "random-effects", "reml")),
    ("roc", ("roc", "auc", "do nhay", "do dac hieu")),
    ("qualitative", ("chu de", "thematic", "dinh tinh")),
    # cắt ngang MÔ TẢ — ước lượng tỷ lệ + KTC (khoá chặt: cụm từ riêng, không «tỷ lệ» trần)
    ("proportion", ("uoc luong ty le", "wilson", "ty le hien mac", "prevalence")),
)


#: đo lặp — mô hình hỗn hợp tuyến tính / hệ số ngẫu nhiên / GEE (đã bỏ dấu, chữ thường)
_DO_LAP_RE = re.compile(r"mo hinh (?:hieu ung )?hon hop|he so (?:chan )?ngau nhien theo nguoi"
                        r"|\bmixed[- ](?:effects?|model)"
                        r"|\blinear mixed\b|\blmm\b|\bgee\b|phuong trinh uoc luong tong quat"
                        r"|generali[sz]ed estimating equation")
#: nguy cơ cạnh tranh — Fine–Gray / hazard dưới phân phối / Aalen–Johansen (đã bỏ dấu, chữ thường). KHÔNG dùng «tỷ lệ
#: mắc tích luỹ»/«cumulative incidence» trần: SAP sống còn thường nói «tỷ lệ mắc tích luỹ 1 năm» theo Kaplan–Meier.
#: 06/12/2026 (trọn vòng thuan_tap_canh_tranh): tên ghép viết bằng gạch nối dài «Fine–Gray», «Aalen–Johansen» (cách
#: viết của chính khuôn SAP, sổ biến thể và văn bản tiếng Việt) phải khớp như gạch ngắn — bỏ dấu không đổi «–»/«—»
#: thành «-»; trước bản vá SAP chỉ ghi «mô hình Fine–Gray» không được nhận là nguy cơ cạnh tranh.
_CANH_TRANH_RE = re.compile(r"\bfine\s*[-–—]?\s*(?:and |& )?gray\b|nguy co canh tranh|bien co canh tranh"
                            r"|\bcompeting[- ]risks?\b|\bcompeting events?\b|subdistribution|hazard duoi phan phoi"
                            r"|\baalen\s*[-–—]?\s*johansen\b|cumulative incidence function")
#: điểm xu hướng có TRỌNG SỐ (IPTW) — không dùng «điểm xu hướng»/«propensity score» trần: SAP có thể dùng điểm xu
#: hướng làm hiệp biến hoặc để ghép cặp/phân tầng (phương pháp khác, bộ máy không chạy thay). 06/12/2026 (trọn vòng
#: thuan_tap_canh_tranh): trọng số nghịch đảo xác suất KIỂM DUYỆT (IPCW — trọng số của chính Fine–Gray giữ người có
#: biến cố cạnh tranh trong tập nguy cơ) KHÔNG phải IPTW; trước bản vá câu phương pháp Fine–Gray chuẩn bị xếp «IPTW kết
#: hợp sống còn — ngoài phạm vi» và G6 từ chối chạy.
#: ca–thuần tập — tên thiết kế hoặc «tiểu thuần tập» tường minh (đã bỏ dấu, chữ thường); gạch nối dài «ca–thuần tập»
#: (cách viết của khuôn SAP và sổ biến thể) khớp như gạch ngắn. «Thuần tập» trần KHÔNG tính.
_CA_THUAN_TAP_RE = re.compile(r"\bca\s*[-–—]\s*thuan tap\b|\bcase\s*[-–—]?\s*cohort\b|\btieu thuan tap\b"
                              r"|\bsub-?cohort\b")
#: chuỗi ca tự đối chứng — tên thiết kế tiếng Việt/Anh hoặc viết tắt (đã bỏ dấu, chữ thường); «chuỗi ca» trần (case
#: series mô tả) KHÔNG tính
_SCCS_RE = re.compile(r"chuoi ca tu doi chung|\bself[- ]controlled case[- ]series\b|\bsccs\b")
#: nghiên cứu sinh thái — tên thiết kế/phân tích tiếng Việt/Anh (đã bỏ dấu, chữ thường); «sinh thái» trần (vd «hệ sinh
#: thái dữ liệu») KHÔNG tính
_SINH_THAI_RE = re.compile(r"\b(?:nghien cuu|hoi quy|phan tich|thiet ke)\s+sinh thai\b"
                           r"|\becological (?:study|regression|analysis|design)\b")
#: liên quan di truyền — tên thiết kế/phân tích tiếng Việt/Anh (đã bỏ dấu, chữ thường); «di truyền» trần (vd
#: «bệnh di truyền», «tư vấn di truyền») KHÔNG tính
_DI_TRUYEN_RE = re.compile(r"\b(?:lien quan|nghien cuu|phan tich|hoi quy|thiet ke)\s+di truyen\b"
                           r"|\bgenetic association\b|\bgen\w*\s*[-–—]\s*disease association\b")
#: thử nghiệm ngẫu nhiên giai thừa — tên thiết kế/phân tích tiếng Việt/Anh (đã bỏ dấu, chữ thường); «giai thừa» trần
#: (vd «n giai thừa» trong công thức) KHÔNG tính
_GIAI_THUA_RE = re.compile(r"\b(?:thu nghiem(?: ngau nhien)?|phan tich|thiet ke)\s+giai thua\b"
                           r"|\bfactorial (?:trial|design|analysis|randomi[sz]ed)\b")
_DIEM_XU_HUONG_RE = re.compile(r"\biptw\b|trong so nghich dao (?:cua )?xac suat(?! (?:bi |cua |theo )?kiem duyet)"
                               r"|\binverse[- ]probability"
                               r"(?: of treatment)?[- ]weight|\bpropensity[- ]score[- ]weight|trong so (?:theo )?diem "
                               r"xu huong")
#: nhị thức âm (kết cục đếm) — tên phân phối hoặc hàm R/SPSS tương ứng
_NHI_THUC_AM_RE = re.compile(r"nhi thuc am|\bnegative[- ]binomial\b|\bglm\.nb\b|\bnegbin\b")
#: đồng thuận hai phương pháp đo — Bland–Altman / giới hạn đồng thuận, hoặc ICC đi cùng chữ «đồng thuận/agreement»
#: trong cùng mệnh đề (ICC trần là của thiết kế cụm/mô hình hỗn hợp — không phải phân tích đồng thuận)
_DONG_THUAN_RE = re.compile(r"\bbland\s*[-–—&]?\s*(?:and\s+)?altman\b|gioi han dong thuan|\blimits? of agreement\b"
                            r"|(?:\bicc\b|tuong quan noi lop|intraclass)[^\n.;]{0,80}?(?:dong thuan|agreement)"
                            r"|(?:dong thuan|agreement)[^\n.;]{0,40}?(?:\bicc\b|tuong quan noi lop|intraclass)")
#: ghép cặp điểm xu hướng — ngoài phạm vi bộ máy IPTW (khai cùng ⇒ không quy về họ diem_xu_huong)
_GHEP_CAP_PS_RE = re.compile(r"ghep cap (?:theo |bang )?diem xu huong|\bpropensity[- ]score match|\bpsm\b")
#: phân tích gộp tường minh — «mixed-effects meta-regression» của metafor không phải mô hình đo lặp
_GOP_TUONG_MINH = ("meta-analysis", "meta analysis", "phan tich gop", "meta-regression", "hoi quy gop")


def _co_do_lap(sap4: str) -> bool:
    """SAP §4 khai mô hình đo lặp: bỏ dòng «Hiệu chỉnh cụm» (thiết kế cụm — họ của kết cục giữ nguyên) và mọi ô
    «[…]» chưa điền rồi dò `_DO_LAP_RE`."""
    dong = [d for d in (sap4 or "").splitlines() if "hieu chinh cum" not in bo_dau_d(d)]
    return bool(_DO_LAP_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d("\n".join(dong)))))


def _co_canh_tranh(sap4: str) -> bool:
    """SAP §4 khai phân tích nguy cơ cạnh tranh: bỏ mọi ô «[…]» chưa điền (khung in sẵn gợi ý chờ thống kê viên không
    phải phương pháp đã khai) rồi dò `_CANH_TRANH_RE`."""
    return bool(_CANH_TRANH_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_ca_thuan_tap(sap4: str) -> bool:
    """SAP §4 khai phân tích ca–thuần tập: bỏ mọi ô «[…]» chưa điền rồi dò `_CA_THUAN_TAP_RE`."""
    return bool(_CA_THUAN_TAP_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_sccs(sap4: str) -> bool:
    """SAP §4 khai phân tích chuỗi ca tự đối chứng: bỏ mọi ô «[…]» chưa điền rồi dò `_SCCS_RE`."""
    return bool(_SCCS_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_sinh_thai(sap4: str) -> bool:
    """SAP §4 khai nghiên cứu/phân tích sinh thái: bỏ mọi ô «[…]» chưa điền rồi dò `_SINH_THAI_RE`."""
    return bool(_SINH_THAI_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_di_truyen(sap4: str) -> bool:
    """SAP §4 khai nghiên cứu/phân tích liên quan di truyền: bỏ mọi ô «[…]» chưa điền rồi dò `_DI_TRUYEN_RE`."""
    return bool(_DI_TRUYEN_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_giai_thua(sap4: str) -> bool:
    """SAP §4 khai thử nghiệm/phân tích giai thừa: bỏ mọi ô «[…]» chưa điền rồi dò `_GIAI_THUA_RE`."""
    return bool(_GIAI_THUA_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_diem_xu_huong(sap4: str) -> bool:
    """SAP §4 khai IPTW (không kèm ghép cặp điểm xu hướng): bỏ mọi ô «[…]» chưa điền rồi dò `_DIEM_XU_HUONG_RE`."""
    bd = re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))
    return bool(_DIEM_XU_HUONG_RE.search(bd)) and not _GHEP_CAP_PS_RE.search(bd)


#: thử nghiệm một nhánh — thiết kế Simon / «một nhánh» / single-arm, hoặc phép thử nhị thức chính xác so với p0 (đã bỏ
#: dấu, chữ thường). «Tỷ lệ đáp ứng» trần KHÔNG tính (thử nghiệm hai nhánh cũng có kết cục đáp ứng).
_MOT_NHANH_RE = re.compile(r"\bsimon\b|thu nghiem mot nhanh|nghien cuu mot nhanh|thiet ke mot nhanh"
                           r"|\bsingle[- ]arm\b|\bsingle[- ]group (?:phase|trial)"
                           r"|ty le dap ung khong chap nhan|nhi thuc chinh xac mot phia[^\n.;]{0,40}\bp0\b")
#: thiết kế một nhánh NHIỀU HƠN HAI giai đoạn (Fleming, Simon mở rộng ba giai đoạn) — bộ máy chỉ có một/hai giai đoạn
_NPV_MOT_NHANH_NHIEU_GD = re.compile(r"\b(?:ba|bon|3|4|nhieu)\s+giai doan\b|\bthree[- ]stage\b|\bmulti[- ]stage\b"
                                     r"|\bfleming\b")


#: ngẫu nhiên Mendel — tên thiết kế, MR-Egger hoặc IVW tường minh (đã bỏ dấu, chữ thường). «Biến công cụ» trần KHÔNG
#: tính (hồi quy biến công cụ của dữ liệu quan sát không di truyền là phương pháp khác).
_MR_RE = re.compile(r"ngau nhien mendel|mendelian randomi[sz]ation|\bmr-egger\b|\bivw\b")
_BAN_DO_RE = re.compile(r"ban do chung cu|evidence map(?:ping)?|lap ban do")
#: loạt thử nghiệm N-of-1 — tên thiết kế tường minh (đã bỏ dấu, chữ thường); «bắt chéo» trần KHÔNG tính (bắt chéo 2 × 2
#: là bộ máy Hills–Armitage của mã chuỗi rct)
_N_CUA_1_RE = re.compile(r"\bn-of-1\b|\bn of 1\b")
#: báo cáo ca lâm sàng — tên thiết kế tường minh (đã bỏ dấu, chữ thường); «chuỗi ca» (case series) và «báo cáo cá nhân»
#: KHÔNG tính
_MO_TA_CA_RE = re.compile(r"\bbao cao ca lam sang\b|\bcase report\b")
#: đồng thuận chuyên gia theo kỹ thuật Delphi — tên kỹ thuật tường minh (đã bỏ dấu, chữ thường); «đồng thuận» trần
#: (giới hạn đồng thuận Bland–Altman, ICC đồng thuận) và nhóm danh nghĩa KHÔNG tính
_DELPHI_RE = re.compile(r"\bdelphi\b")
#: gộp mạng lưới — tên phương pháp tường minh (đã bỏ dấu, chữ thường); «gộp» trần là phân tích gộp cặp đôi
_GOP_MANG_LUOI_RE = re.compile(r"gop mang luoi|network[- ]meta[- ]?analy|mixed[- ]treatment comparison")


def _co_mr(sap4: str) -> bool:
    """SAP §4 khai phân tích ngẫu nhiên Mendel: bỏ mọi ô «[…]» chưa điền rồi dò `_MR_RE`."""
    return bool(_MR_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_ban_do(sap4: str) -> bool:
    """SAP §4 khai lập bản đồ chứng cứ (tổng quan phạm vi): bỏ mọi ô «[…]» chưa điền rồi dò `_BAN_DO_RE`."""
    return bool(_BAN_DO_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_gop_mang_luoi(sap4: str) -> bool:
    """SAP §4 khai phân tích gộp mạng lưới: bỏ mọi ô «[…]» chưa điền rồi dò `_GOP_MANG_LUOI_RE`."""
    return bool(_GOP_MANG_LUOI_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_n_cua_1(sap4: str) -> bool:
    """SAP §4 khai loạt thử nghiệm N-of-1: bỏ mọi ô «[…]» chưa điền rồi dò `_N_CUA_1_RE`."""
    return bool(_N_CUA_1_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_mo_ta_ca(sap4: str) -> bool:
    """SAP §4 khai báo cáo ca lâm sàng: bỏ mọi ô «[…]» chưa điền rồi dò `_MO_TA_CA_RE`."""
    return bool(_MO_TA_CA_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_delphi(sap4: str) -> bool:
    """SAP §4 khai đồng thuận chuyên gia Delphi: bỏ mọi ô «[…]» chưa điền rồi dò `_DELPHI_RE`."""
    return bool(_DELPHI_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_mot_nhanh(sap4: str) -> bool:
    """SAP §4 khai phân tích thử nghiệm một nhánh: bỏ mọi ô «[…]» chưa điền rồi dò `_MOT_NHANH_RE`."""
    return bool(_MOT_NHANH_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_nhi_thuc_am(sap4: str) -> bool:
    """SAP §4 khai hồi quy nhị thức âm: bỏ mọi ô «[…]» chưa điền rồi dò `_NHI_THUC_AM_RE`."""
    return bool(_NHI_THUC_AM_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def _co_dong_thuan(sap4: str) -> bool:
    """SAP §4 khai phân tích đồng thuận hai phương pháp đo: bỏ mọi ô «[…]» chưa điền rồi dò `_DONG_THUAN_RE`."""
    return bool(_DONG_THUAN_RE.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))))


def ho_mo_hinh(sap4: str) -> set:
    """Họ mô hình SAP §4 khai (tập mã của HO_SAP)."""
    bd = bo_dau(sap4)
    # họ logistic_dk dò trên bản «đ» → «d»; các họ khác GIỮ cách dò cũ — chuẩn hoá «đ» cho mọi họ sẽ kích hoạt từ khoá
    # trùng nghĩa («độ nhạy» của phân tích độ nhạy ⇒ ROC, «biến định tính» ⇒ định tính)
    bd_d = bd.replace("đ", "d")
    ho = {ten for ten, tu in HO_SAP if ten not in ("do_lap", "canh_tranh", "diem_xu_huong", "nhi_thuc_am", "dong_thuan",
                                                    "mot_nhanh", "mr", "ban_do", "n_cua_1", "mo_ta_ca",
                                                    "delphi", "gop_mang_luoi", "ca_thuan_tap", "sccs", "sinh_thai",
                                                    "di_truyen", "giai_thua")
          and any(t in (bd_d if ten in ("logistic_dk", "its") else bd) for t in tu)}
    # PLS-SEM là phân tích chính DUY NHẤT của SAP khai nó — mọi họ khác mà từ khoá trong khối đó kích hoạt không phải
    # phương pháp thay thế
    if "pls_sem" in ho:
        return {"pls_sem"}
    if "its" in ho:  # hồi quy phân đoạn là phân tích chính duy nhất của SAP chuỗi thời gian ngắt quãng
        return {"its"}
    # 06/12/2026 (M5): đồng thuận hai phương pháp đo là phân tích chính DUY NHẤT — «t ghép cặp» (độ chệch), «hồi quy
    # tuyến tính» (chệch tỷ lệ) trong khối Bland–Altman là thành phần của cùng bộ máy. Có họ chính khác (ROC — Bland–
    # Altman là phân tích phụ của nghiên cứu chẩn đoán; logistic có điều kiện; Cox), mô hình đo lặp (Bland–Altman có
    # lặp — ngoài phạm vi) hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_dong_thuan(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"dong_thuan"}
    # 08/12/2026 (việc 3): thử nghiệm một nhánh là phân tích chính DUY NHẤT — «tỷ lệ đáp ứng + KTC Clopper–Pearson»,
    # «nhị thức» trong khối Simon là thành phần của cùng bộ máy. Có họ chính khác (ROC, logistic có điều kiện, Cox —
    # kết cục thời gian một nhánh ngoài phạm vi), mô hình đo lặp hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_mot_nhanh(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"mot_nhanh"}
    # 10/12/2026 (YC-06): ngẫu nhiên Mendel hai mẫu là phân tích chính DUY NHẤT — «hồi quy có trọng số» (IVW, MR-Egger),
    # «nghịch đảo phương sai», «trung vị» trong khối là thành phần của cùng bộ máy (`mo_hinh_mr`). Có họ chính khác
    # (ROC, logistic có điều kiện, Cox) ⇒ giữ tập họ cũ.
    if _co_mr(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"mr"}
    # 11/12/2026 (YC-06): lập bản đồ chứng cứ là phân tích chính DUY NHẤT của tổng quan phạm vi — «tỷ lệ + KTC Wilson»,
    # «không gộp hiệu ứng» trong khối là thành phần/khẳng định của cùng bộ máy (`mo_hinh_ban_do`). Có họ chính khác
    # (ROC, logistic có điều kiện, Cox) ⇒ giữ tập họ cũ.
    if _co_ban_do(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"ban_do"}
    # 11/12/2026 (YC-06): loạt thử nghiệm N-of-1 là phân tích chính DUY NHẤT — «t một mẫu trên trung bình từng người»,
    # «KTC theo t» trong khối là thành phần của cùng bộ máy (`mo_hinh_n_cua_1`). Có họ chính khác (ROC, logistic có điều
    # kiện, Cox) ⇒ giữ tập họ cũ.
    if _co_n_cua_1(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"n_cua_1"}
    # 16/12/2026 (loại 3/23): mô tả diễn tiến của báo cáo ca là phân tích chính DUY NHẤT — «giá trị đầu, cuối, thay đổi»
    # trong khối là thành phần của cùng bộ máy (`mo_hinh_mo_ta_ca`). Có họ chính khác (ROC, logistic có điều kiện, Cox)
    # ⇒ giữ tập họ cũ.
    if _co_mo_ta_ca(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"mo_ta_ca"}
    # 16/12/2026 (loại 4/23): tổng hợp điểm chấm Delphi là phân tích chính DUY NHẤT — «trung vị, tứ phân vị», «phần trăm
    # chấm 7–9» trong khối là thành phần của cùng bộ máy (`mo_hinh_delphi`). Có họ chính khác (ROC, logistic có điều
    # kiện, Cox) ⇒ giữ tập họ cũ.
    if _co_delphi(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"delphi"}
    # 11/12/2026 (YC-06): gộp mạng lưới là phân tích chính DUY NHẤT — «phân tích gộp», «hiệu ứng ngẫu nhiên», «REML»
    # trong khối là thành phần của cùng bộ máy (`mo_hinh_gop_mang_luoi`). Có họ chính khác (ROC, logistic có điều kiện,
    # Cox) ⇒ giữ tập họ cũ. Mạng lưới có thử nghiệm NHIỀU NHÁNH hay khung Bayes vẫn là phương pháp ngoài phạm vi
    # (`phuong_phap_ngoai_pham_vi`).
    if _co_gop_mang_luoi(sap4) and not (ho & {"roc", "logistic_dk", "cox"}):
        return {"gop_mang_luoi"}
    # 17/12/2026 (loại 8/23): Cox có trọng số của ca–thuần tập là phân tích chính DUY NHẤT — «Cox», «hazard», «hazard tỷ
    # lệ» trong khối là thành phần của cùng bộ máy (`mo_hinh_ca_thuan_tap`). Có họ chính khác (ROC, logistic có điều
    # kiện), nguy cơ cạnh tranh (ca–thuần tập có biến cố cạnh tranh — ngoài phạm vi) hoặc phân tích gộp tường minh ⇒ giữ
    # tập họ cũ.
    if (_co_ca_thuan_tap(sap4) and not (ho & {"roc", "logistic_dk"}) and not _co_canh_tranh(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"ca_thuan_tap"}
    # 17/12/2026 (loại 10/23): Poisson có điều kiện theo người của chuỗi ca tự đối chứng là phân tích chính DUY NHẤT —
    # «Poisson», «tỷ số tỷ suất» trong khối là thành phần của cùng bộ máy (`mo_hinh_sccs`). Có họ chính khác (ROC,
    # logistic có điều kiện — ca bắt chéo), mô hình đo lặp/nhị thức âm hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_sccs(sap4) and not (ho & {"roc", "logistic_dk"}) and not _co_do_lap(sap4) and not _co_nhi_thuc_am(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"sccs"}
    # 17/12/2026 (loại 11/23): nhị thức âm theo khu vực với offset log số ca kỳ vọng là phân tích chính DUY NHẤT của
    # nghiên cứu sinh thái — «nhị thức âm», «Poisson» (tỷ số hợp lý), «quasi-Poisson» (phân tích bổ sung) trong khối là
    # thành phần của cùng bộ máy (`mo_hinh_sinh_thai`). Có họ chính khác (ROC, logistic có điều kiện, Cox), mô hình đo
    # lặp/đa mức hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_sinh_thai(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"sinh_thai"}
    # 17/12/2026 (loại 12/23): logistic theo SỐ BẢN SAO ALEN là phân tích chính DUY NHẤT của nghiên cứu liên quan
    # di truyền — «hồi quy logistic», «tỷ số chênh», «kiểm định xu hướng» trong khối là thành phần của cùng bộ máy
    # (`mo_hinh_lien_quan_di_truyen`). Có họ chính khác (ROC, logistic có điều kiện — ca bắt chéo, Cox), mô hình đo
    # lặp hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_di_truyen(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"di_truyen"}
    # 17/12/2026 (loại 13/23): phân tích GIAI THỪA (hồi quy tuyến tính theo hai yếu tố) là phân tích chính DUY NHẤT của
    # thử nghiệm giai thừa — «hồi quy tuyến tính», «ANCOVA», «hiệu số trung bình», «tương tác» trong khối là thành
    # phần của cùng bộ máy (`mo_hinh_giai_thua`). Có họ chính khác (ROC, logistic có điều kiện, Cox), mô hình đo lặp
    # hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_giai_thua(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"giai_thua"}
    # 06/12/2026 (M2): nguy cơ cạnh tranh là phân tích chính DUY NHẤT — «hazard», «Cox theo nguyên nhân» trong khối
    # Fine–Gray không phải phương pháp thay thế (HR theo nguyên nhân là ước lượng PHỤ của cùng bộ máy). Có họ chính khác
    # của thiết kế (ROC, logistic có điều kiện) hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if _co_canh_tranh(sap4) and not (ho & {"roc", "logistic_dk"}) and not any(t in bd for t in _GOP_TUONG_MINH):
        return {"canh_tranh"}
    # 06/12/2026 (M3): IPTW là phân tích chính DUY NHẤT — «logistic» (mô hình điểm xu hướng), «hiệu nguy cơ», «hiệu
    # trung bình», «tỷ số chênh» trong khối IPTW là thành phần của cùng bộ máy. Có họ chính khác (ROC, logistic có điều
    # kiện, Cox — IPTW cho sống còn ngoài phạm vi), mô hình đo lặp hoặc phân tích gộp tường minh ⇒ giữ tập họ cũ.
    if (_co_diem_xu_huong(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not _co_nhi_thuc_am(sap4) and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"diem_xu_huong"}
    # 06/12/2026 (M4): nhị thức âm là phân tích chính DUY NHẤT — «Poisson» (kiểm định quá phân tán), «binomial», «tỷ số
    # tỷ suất» trong khối là thành phần của cùng bộ máy. Có họ chính khác (ROC, logistic có điều kiện, Cox), mô hình đo
    # lặp (nhị thức âm hỗn hợp/biến cố tái diễn), IPTW (kết cục đếm có trọng số) hoặc phân tích gộp tường minh — ngoài
    # phạm vi bộ máy ⇒ giữ tập họ cũ.
    if (_co_nhi_thuc_am(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_do_lap(sap4)
            and not _co_diem_xu_huong(sap4) and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"nhi_thuc_am"}
    # 06/12/2026 (M1): mô hình đo lặp là phân tích chính DUY NHẤT — «REML» (từ khoá meta), «tuyến tính», «logistic»
    # (GEE nhị thức–logit) trong cùng khối không phải phương pháp thay thế; script `lm()`/`glm()` bỏ qua tương quan
    # trong người không được qua G6-AUTO-09. Có họ chính khác của thiết kế (ROC, logistic có điều kiện, Cox) hoặc phân
    # tích gộp tường minh ⇒ giữ tập họ cũ. Đo lặp kết cục ĐẾM (nhị thức âm hỗn hợp) ngoài phạm vi bộ máy (06/12, M4).
    if (_co_do_lap(sap4) and not (ho & {"roc", "logistic_dk", "cox"}) and not _co_nhi_thuc_am(sap4)
            and not _co_dong_thuan(sap4) and not any(t in bd for t in _GOP_TUONG_MINH)):
        return {"do_lap"}
    # McNemar còn là phép so sánh PHỤ của SAP chẩn đoán (hai test trên cùng người) và bệnh–chứng ghép 1:1 ⇒ có họ chính
    # khác (roc/logistic_dk/meta/cox) thì giữ nguyên tập họ cũ, bỏ «paired»; không có ⇒ trước–sau ghép cặp, độc quyền.
    if "paired" in ho:
        if ho & {"roc", "logistic_dk", "meta", "cox"}:
            ho.discard("paired")
        else:
            return {"paired"}
    # «logistic thứ tự»/«proportional odds» là họ THỨ BẬC — không để chữ «logistic» trong đó cho qua logistic nhị phân
    if "ordinal" in ho and not re.search(r"logistic\s+(?:nhi\s+phan|binary)|binomial", bd):
        ho.discard("logistic")
    # «logistic có điều kiện» KHÔNG cho qua logistic không điều kiện — trừ khi SAP khai tường minh bản không điều kiện
    if "logistic_dk" in ho and not re.search(r"logistic\s+khong\s+dieu\s+kien|unconditional\s+logistic", bd_d):
        ho.discard("logistic")
    return ho


# ─────────────────────── phương pháp NGOÀI PHẠM VI bộ máy G6 (SAP §4) — 06/12/2026 ───────────────────────
#: (mã, tên, cách làm) — phương pháp có tên trong y văn mà bộ máy G6 (chay_sap_g6 → run_stats_analysis /
#: phan_tich_thiet_ke_dac_thu) CHƯA chạy. SAP §4 khai ⇒ hợp đồng ghi `ngoai_pham_vi`; chay_sap_g6 TỪ CHỐI (không tự chạy
#: phương pháp gần nhất thay phương pháp SAP đã khoá — vd SAP «zero-inflated nhị thức âm» mà bộ máy chạy nhị thức âm
#: thường, SAP «IPTW rồi Cox có trọng số» mà script Cox không trọng số vẫn qua G6-AUTO-09); G6-AUTO-09 ĐỎ khi script
#: không có lời gọi đúng phương pháp, ⚪ (chưa đo được — không bao giờ xanh) khi có. Thêm phương pháp vào bộ máy ⇒ dời
#: mục khỏi bảng này CÙNG lúc thêm họ vào `HO_SAP`.
NGOAI_PHAM_VI = (
    ("zero_inflated", "mô hình zero-inflated (dư số 0)", "R pscl::zeroinfl hoặc glmmTMB(ziformula = …)"),
    ("hurdle", "mô hình hurdle", "R pscl::hurdle"),
    ("nb1", "nhị thức âm NB1 (phương sai tuyến tính theo trung bình)", "R glmmTMB(family = nbinom1)"),
    ("quasi_poisson", "quasi-Poisson", "R glm(family = quasipoisson)"),
    ("chon_poisson_nb", "chọn Poisson ↔ nhị thức âm theo kiểm định quá phân tán",
     "chạy cả hai mô hình, kiểm định quá phân tán, áp đúng quy tắc chọn SAP định trước (R glm Poisson + MASS::glm.nb)"),
    ("nb_hon_hop", "nhị thức âm hỗn hợp (đo lặp kết cục đếm)", "R lme4::glmer.nb hoặc glmmTMB(family = nbinom2)"),
    ("iptw_nb", "IPTW kết hợp nhị thức âm", "R WeightIt::weightit + MASS::glm.nb(weights = …) với sai số chuẩn vững"),
    ("ghep_cap_ps", "ghép cặp điểm xu hướng (PSM)",
     "R MatchIt::matchit + mô hình trên bộ ghép (sai số chuẩn theo cặp)"),
    ("iptw_song_con", "IPTW kết hợp phân tích sống còn (Kaplan–Meier/Cox/Fine–Gray có trọng số)",
     "R WeightIt::weightit + survival::coxph(weights = …, robust = TRUE)"),
    ("iptw_do_lap", "IPTW kết hợp mô hình đo lặp", "R WeightIt::weightit + geepack::geeglm(weights = …)"),
    ("bland_altman_lap", "Bland–Altman có đo lặp (nhiều lần đo trên một người)",
     "R SimplyAgree::agree_reps hoặc agree_nest"),
    ("dong_thuan_nhieu_pp", "đồng thuận hơn hai phương pháp đo / người đo",
     "R irr::icc hoặc psych::ICC nhiều người đo + Bland–Altman từng cặp"),
    ("passing_bablok", "hồi quy Passing–Bablok", 'R mcr::mcreg(method.reg = "PaBa")'),
    ("deming", "hồi quy Deming", 'R mcr::mcreg(method.reg = "Deming") hoặc deming::deming'),
    ("ccc_lin", "hệ số tương hợp Lin (CCC)", "R epiR::epi.ccc hoặc DescTools::CCC"),
    # 11/12/2026 (YC-06): gộp mạng lưới TẦN SUẤT các nghiên cứu HAI NHÁNH có bộ máy (`mo_hinh_gop_mang_luoi`, họ
    # «gop_mang_luoi»); thử nghiệm NHIỀU NHÁNH cần hiệp phương sai trong nghiên cứu (Rücker 2012) — bộ máy từ chối
    ("gop_mang_luoi_nhieu_nhanh", "phân tích gộp mạng lưới có thử nghiệm nhiều nhánh",
     "R netmeta::netmeta (pairwise() tạo hiệp phương sai trong nghiên cứu nhiều nhánh) hoặc multinma"),
    ("bayes", "phân tích Bayes", "R brms, rstanarm hoặc JAGS (khai phân phối tiên nghiệm)"),
    # 17/12/2026 (loại 8/23): bộ máy ca–thuần tập (`mo_hinh_ca_thuan_tap`) chỉ có tiểu thuần tập chọn ngẫu nhiên ĐƠN —
    # chọn phân tầng cần trọng số theo tầng (Borgan) và Fine–Gray trên mẫu ca–thuần tập cần trọng số kép
    ("ca_thuan_tap_phan_tang", "ca–thuần tập có tiểu thuần tập chọn phân tầng",
     'R survival::cch(method = "I.Borgan" hoặc "II.Borgan", stratum = …) với sai số chuẩn vững'),
    ("ca_thuan_tap_canh_tranh", "ca–thuần tập kết hợp nguy cơ cạnh tranh",
     "R survival::finegray trên dữ liệu có trọng số tiểu thuần tập + coxph(weights = …, cluster = id)"),
    # 17/12/2026 (loại 10/23): bộ máy chuỗi ca tự đối chứng (`mo_hinh_sccs`) chỉ có MỘT đợt phơi nhiễm và MỘT cửa sổ
    # nguy cơ mỗi ca, tỷ suất nền không đổi trong giai đoạn quan sát, giai đoạn quan sát độc lập với biến cố
    ("sccs_tuoi_mua", "chuỗi ca tự đối chứng hiệu chỉnh tuổi hoặc mùa theo khoảng",
     "R SCCS::standardsccs(…, agegrp = …, seasongrp = …) — khoảng tuổi/mùa định trước"),
    ("sccs_nhieu_dot", "chuỗi ca tự đối chứng có nhiều đợt phơi nhiễm mỗi ca hoặc biến cố tái diễn",
     "R SCCS::standardsccs với nhiều cột ngày bắt đầu/kết thúc phơi nhiễm (adrug, aedrug); biến cố tái diễn chỉ khi "
     "các lần độc lập"),
    ("sccs_ket_thuc_phu_thuoc", "chuỗi ca tự đối chứng có giai đoạn quan sát bị biến cố cắt ngắn",
     "R SCCS::eventdepenobs (giai đoạn quan sát kết thúc phụ thuộc biến cố)"),
    # 17/12/2026 (loại 11/23): bộ máy nghiên cứu sinh thái (`mo_hinh_sinh_thai`) coi các khu vực ĐỘC LẬP, một mức (chỉ
    # dữ liệu gộp), một thời kỳ — tự tương quan không gian, kết hợp dữ liệu cá thể và chuỗi thời gian là ngoài phạm vi
    ("sinh_thai_khong_gian", "nghiên cứu sinh thái có mô hình không gian (tự tương quan giữa khu vực kề nhau)",
     "R spdep (I Moran trên phần dư) + CARBayes::S.CARbym hoặc mô hình BYM có ma trận kề định trước"),
    ("sinh_thai_da_muc", "nghiên cứu sinh thái đa mức (cá thể lồng trong khu vực, hiệu ứng ngữ cảnh)",
     "R lme4::glmer.nb hoặc glmmTMB(family = nbinom2) với hiệu ứng ngẫu nhiên theo khu vực trên dữ liệu cá thể"),
    ("sinh_thai_chuoi_thoi_gian", "nghiên cứu sinh thái chuỗi thời gian (trễ phân phối theo ngày/tháng)",
     "R dlnm::crossbasis + glm(family = quasipoisson) với hàm trễ định trước"),
    # 17/12/2026 (loại 12/23): bộ máy liên quan di truyền (`mo_hinh_lien_quan_di_truyen`) chạy MỘT biến thể, trên những
    # người ĐỘC LẬP, với kiểu gen đo trực tiếp — toàn hệ gen, đơn bội, gán kiểu gen và gia đình là ngoài phạm vi
    ("di_truyen_toan_he_gen", "liên quan di truyền toàn hệ gen (nhiều biến thể, hiệu chỉnh đa so sánh toàn hệ gen)",
     "R/PLINK cho hồi quy từng biến thể trên toàn hệ gen + hiệu chỉnh ngưỡng toàn hệ gen và biểu đồ phân vị–phân vị; "
     "bộ máy của hệ chỉ chạy một biến thể định trước"),
    ("di_truyen_don_boi", "suy luận đơn bội và mất cân bằng liên kết (haplotype, LD)",
     "R haplo.stats::haplo.glm hoặc PLINK/PHASE để suy luận đơn bội và ước lượng mất cân bằng liên kết"),
    ("di_truyen_gan_kieu_gen", "gán kiểu gen thiếu (imputation) từ bộ tham chiếu",
     "IMPUTE2/Minimac với bộ tham chiếu (HapMap, 1000 Genomes) rồi phân tích theo liều alen kèm ngưỡng chất lượng"),
    ("di_truyen_gia_dinh", "phân tích gia đình hoặc người có họ hàng (TDT, mô hình hỗn hợp theo quan hệ họ hàng)",
     "R: kiểm định truyền đạt mất cân bằng (TDT) cho bộ ba, hoặc mô hình hỗn hợp có ma trận quan hệ họ hàng "
     "(GCTA/GEMMA) khi mẫu có người cùng huyết thống"),
    # 17/12/2026 (loại 13/23): bộ máy giai thừa (`mo_hinh_giai_thua`) chạy giai thừa ĐẦY ĐỦ 2 × 2, kết cục LIÊN TỤC,
    # ngẫu nhiên hoá theo người — giai thừa bộ phận, nhiều hơn hai yếu tố/hai mức, theo cụm và kết cục khác là ngoài
    # phạm vi
    ("giai_thua_bo_phan", "thiết kế giai thừa bộ phận (fractional factorial)",
     "R FrF2 hoặc lm() trên các nhóm điều trị của thiết kế bộ phận, khai rõ hiệu ứng bị gộp lẫn (aliasing)"),
    ("giai_thua_nhieu_yeu_to",
     "thiết kế giai thừa nhiều hơn hai yếu tố hoặc yếu tố nhiều hơn hai mức (2 × 2 × 2, 3 × 2)",
     "R lm() với đủ các biến chỉ báo của mọi yếu tố/mức và các số hạng tương tác định trước"),
    ("giai_thua_cum", "thử nghiệm giai thừa ngẫu nhiên theo cụm",
     "R lme4::lmer với hiệu ứng ngẫu nhiên theo cụm và hai biến yếu tố (CONSORT mở rộng cho thử nghiệm cụm)"),
    ("giai_thua_ket_cuc_khac", "thử nghiệm giai thừa với kết cục nhị phân, số đếm hoặc thời gian đến biến cố",
     "R glm(family = binomial/poisson) hoặc survival::coxph với hai biến yếu tố và số hạng tương tác"),
    # 08/12/2026 (việc 3): bộ máy một nhánh chỉ có một giai đoạn và hai giai đoạn Simon
    ("mot_nhanh_nhieu_giai_doan", "thử nghiệm một nhánh nhiều hơn hai giai đoạn (Fleming, Simon mở rộng)",
     "R clinfun::ph2simon chỉ cho hai giai đoạn — nhiều giai đoạn: suy luận theo thứ tự giai đoạn (Jennison & "
     "Turnbull) do thống kê viên lập trình riêng"),
    # 24/12/2026: SAP của đề tài dự báo ghi «Cox» khi kết cục là thời gian tới biến cố, bộ máy dự báo chỉ chạy logistic;
    # trước đó chỉ lộ ở G6, sau khi SAP đã ký và dữ liệu đã khoá
    ("du_bao_song_con", "mô hình dự báo kết cục thời gian tới biến cố (Cox)",
     "R rms::cph kèm rms::validate và rms::calibrate (hiệu chỉnh lạc quan bằng bootstrap), hoặc riskRegression::Score; "
     "đường cong quyết định bằng dcurves::dca"),
)
GOI_Y_NGOAI_PHAM_VI = {ma: goi_y for ma, _, goi_y in NGOAI_PHAM_VI}
#: mẫu dò TRỰC TIẾP trên §4 đã bỏ dấu (bo_dau_d) và bỏ ô «[…]» chưa điền; các mục kết hợp dò trong
#: `phuong_phap_ngoai_pham_vi`
_NPV_MAU = {
    # «kiểm tra zero-inflation bằng so sánh số 0 quan sát/kỳ vọng» là phép kiểm giả định của bộ máy nhị thức âm — chỉ
    # tính khi «zero-inflated» đứng cùng tên mô hình
    "zero_inflated": re.compile(r"zero[- ]?inflat\w*[\s-]+(?:negative|nb2?\b|poisson|model|mo hinh|regression|hoi quy)"
                                r"|(?:mo hinh|hoi quy)\s+zero[- ]?inflat|\bzinb\b|\bzip\s+(?:model|regression)"
                                r"|\bzeroinfl\b|\bziformula\b"),
    "hurdle": re.compile(r"\bhurdle\b"),
    "nb1": re.compile(r"\bnb-?1\b|\bnb-i\b|negative[- ]binomial[- ](?:type[- ])?(?:1|i)\b|\bnbinom1\b"
                      r"|nhi thuc am\s*\(?\s*(?:loai|kieu|dang)\s+(?:1|i)\b"),
    "quasi_poisson": re.compile(r"quasi[- ]?poisson|tua[- ]poisson"),
    "ghep_cap_ps": _GHEP_CAP_PS_RE,
    "passing_bablok": re.compile(r"passing[\s\u2013\u2014&-]*(?:and\s+)?bablok"),
    "deming": re.compile(r"\bdeming\b"),
    "ccc_lin": re.compile(r"\bccc\b|concordance correlation|\blin'?s?\s+(?:ccc|concordance)"
                          r"|(?:he so|chi so)\s+(?:tuong hop|hoa hop)(?:\s+cua)?\s+lin\b"),
    # 11/12/2026: chỉ khi §4 khai đưa thử nghiệm nhiều nhánh vào mạng lưới (dò trong `phuong_phap_ngoai_pham_vi`)
    # «Bayesian information criterion (BIC)», «empirical Bayes» (dự đoán hiệu ứng ngẫu nhiên), «naive Bayes» (bộ phân
    # loại) và «xác suất tiền/hậu nghiệm» theo định lý Bayes (chẩn đoán) KHÔNG phải phân tích Bayes — gỡ trước khi dò
    "bayes": re.compile(r"\bbayesian\b"
                        r"|(?:phan tich|thong ke|mo hinh|suy luan|hoi quy|tiep can|phuong phap|khung) bayes\b"
                        r"|\bmcmc\b|\bbrms\b|\brstan\w*|\bjags\b|\binla\b|phan phoi (?:tien|hau) nghiem"
                        r"|\b(?:prior|posterior) distribution|credible interval|khoang kha tin"),
}
#: thử nghiệm NHIỀU NHÁNH trong mạng lưới (đã bỏ dấu) — «hai nhánh» không tính
_NPV_NMA_NHIEU_NHANH = re.compile(r"\b(?:nhieu|ba|bon|3|4)\s+nhanh\b|\bmulti[- ]?arm\b|\bthree[- ]arm\b")
_NPV_KHONG_PHAI_BAYES = re.compile(r"bayesian information criterion|tieu chi thong tin bayes|empirical bayes"
                                   r"|bayes thuc nghiem|naive bayes|bayes ngay tho")
#: liên từ điều kiện dẫn tới quá phân tán (≤ 60 ký tự, cùng mệnh đề) — «kiểm định quá phân tán so với Poisson» trần là
#: phép kiểm giả định của bộ máy nhị thức âm, không phải quy tắc chọn mô hình
_NPV_CHON_THEO_PHAN_TAN = re.compile(r"\b(?:neu|khi|truong hop|if|when|in case of)\b[^.;\n]{0,60}?"
                                     r"(?:qua phan tan|phan tan qua muc|overdispers|over-dispers)")
_NPV_DO_LAP_DONG_THUAN = re.compile(r"\brepeated[- ]measure|\bdo lap\b|nhieu lan do|lap lai[^.;\n]{0,20}(?:lan|phep) do"
                                    r"|multiple (?:measurements|observations) per (?:subject|patient|participant)")
_NPV_NHIEU_PP = re.compile(r"\b(?:ba|bon|nam|3|4|5)\s+(?:phuong phap|may|thiet bi|dung cu|nguoi do|ky thuat)\b"
                           r"|(?:hon|nhieu hon|tren)\s+(?:hai|2)\s+(?:phuong phap|may|thiet bi|nguoi do)"
                           r"|more than two (?:methods|devices|raters)|\b(?:three|four) (?:methods|devices|raters)")
#: tiểu thuần tập chọn PHÂN TẦNG (đã bỏ dấu) — «phân tầng» trong cùng mệnh đề với tiểu thuần tập/lấy mẫu; «phân tích
#: phân tầng» theo hiệp biến của mô hình Cox không tính
_NPV_CA_THUAN_TAP_PHAN_TANG = re.compile(r"(?:tieu thuan tap|subcohort|lay mau|chon mau)[^.;\n]{0,40}?phan tang"
                                         r"|phan tang[^.;\n]{0,40}?(?:tieu thuan tap|subcohort)"
                                         r"|\bstratified (?:case[- ]cohort|sub-?cohort|random sampl)")
#: chuỗi ca tự đối chứng (đã bỏ dấu): hiệu chỉnh tuổi/mùa theo khoảng; nhiều đợt phơi nhiễm hoặc biến cố tái diễn; kết
#: thúc quan sát phụ thuộc biến cố. «Kiểm phơi nhiễm phụ thuộc biến cố» (cửa sổ trước phơi nhiễm) là của bộ máy
_NPV_SCCS_TUOI_MUA = re.compile(r"(?:hieu chinh|dieu chinh|khoang|nhom|theo)\s+(?:theo\s+)?(?:nhom\s+|khoang\s+)?"
                                r"(?:tuoi|mua)\b|\bage[- ]?(?:group|band|adjust\w*)|\bagegrp\b|\bseason\w*")
_NPV_SCCS_NHIEU_DOT = re.compile(r"nhieu dot (?:phoi nhiem|dieu tri|dung thuoc)|phoi nhiem lap lai|bien co tai dien"
                                 r"|bien co lap lai|\brecurrent event|\b(?:multiple|repeated) exposure")
_NPV_SCCS_KET_THUC = re.compile(r"ket thuc quan sat phu thuoc bien co|\bevent[- ]dependent observation"
                                r"|quan sat (?:bi )?cat ngan (?:do|vi|boi) (?:bien co|tu vong)")
#: nghiên cứu sinh thái (đã bỏ dấu): mô hình không gian; đa mức/kết hợp dữ liệu cá thể; chuỗi thời gian trễ phân phối.
#: «Khu vực kề nhau» chỉ tính khi nói tới tự tương quan/mô hình — mô tả địa bàn trần không tính
_NPV_SINH_THAI_KHONG_GIAN = re.compile(r"tu tuong quan khong gian|\bspatial\w*|\bmoran\b|\bbym\b|\bbesag\b"
                                       r"|\bcar\b (?:model|prior)|mo hinh khong gian|\bcarbayes\b|\bspdep\b")
_NPV_SINH_THAI_DA_MUC = re.compile(r"\bda muc\b|\bmultilevel\b|\bhierarchical\b|hieu ung ngu canh"
                                   r"|\bcontextual effect|ket hop du lieu ca the|du lieu ca the long trong")
_NPV_SINH_THAI_CHUOI_TG = re.compile(r"\bdlnm\b|tre phan (?:phoi|bo)|\bdistributed lag|\bcrossbasis\b"
                                     r"|\btime[- ]series\b|chuoi thoi gian (?:sinh thai|theo ngay|theo thang)")
#: liên quan di truyền (đã bỏ dấu): toàn hệ gen; đơn bội/mất cân bằng liên kết; gán kiểu gen; gia đình/họ hàng
_NPV_DI_TRUYEN_TOAN_HE_GEN = re.compile(r"\btoan he gen\b|\bgenome[- ]wide\b|\bgwas\b|\bmanhattan\b"
                                        r"|\bbonferroni\b|nguong 5\s*[x×]\s*10|phan vi\s*[-–—]\s*phan vi"
                                        r"|\bq\s*[-–—]\s*q plot\b")
_NPV_DI_TRUYEN_DON_BOI = re.compile(r"\bdon boi\b|\bhaplotype|\bhaplo\b|mat can bang lien ket"
                                    r"|\blinkage disequilibrium\b|\bld\b r2")
_NPV_DI_TRUYEN_GAN_KIEU_GEN = re.compile(r"\bimputation\b|gan kieu gen|suy luan kieu gen thieu|\bimpute\w*"
                                         r"|\bminimac\b|lieu alen|\bdosage\b")
_NPV_DI_TRUYEN_GIA_DINH = re.compile(r"\btdt\b|truyen dat mat can bang|\bbo ba\b|\btrio\b|quan he ho hang"
                                     r"|\brelatedness\b|\bkinship\b|cung huyet thong")
#: thử nghiệm giai thừa (đã bỏ dấu): bộ phận; nhiều yếu tố/mức; theo cụm; kết cục không liên tục
_NPV_GIAI_THUA_BO_PHAN = re.compile(r"giai thua bo phan|\bfractional factorial\b|\baliasing\b|gop lan hieu ung")
_NPV_GIAI_THUA_NHIEU_YT = re.compile(r"\b2\s*[x×]\s*2\s*[x×]\s*2\b|\b3\s*[x×]\s*[23]\b|\b2\s*[x×]\s*3\b"
                                     r"|ba yeu to|bon yeu to|\bthree[- ]factor|\b2\^[3-9]\b")
_NPV_GIAI_THUA_CUM = re.compile(r"ngau nhien (?:hoa )?theo cum|\bcluster[- ]randomi[sz]ed\b|\bcluster factorial\b")
_NPV_GIAI_THUA_KET_CUC = re.compile(r"\bbinomial\b|\bpoisson\b|\bcox\b|\bhazard\b|ty so chenh|\bodds\b"
                                    r"|thoi gian den bien co|\btime[- ]to[- ]event\b")
#: đề tài DỰ BÁO (đã bỏ dấu): tự gọi là mô hình dự báo/tiên lượng, hoặc báo C-statistic kèm hiệu chuẩn hay đường cong
#: quyết định. «Yếu tố tiên lượng», «Cox đa biến» của nghiên cứu yếu tố nguy cơ không tính
_NPV_DU_BAO = re.compile(r"mo hinh (?:du bao|tien luong|du doan)|\b(?:prediction|prognostic) model\b"
                         r"|duong cong quyet dinh|\bdecision curve\b"
                         r"|\bc-?statistic\b[^.\n]{0,80}?(?:hieu chuan|calibration)"
                         r"|(?:hieu chuan|calibration)[^.\n]{0,80}?\bc-?statistic\b")
_NPV_SONG_CON = re.compile(r"\bcox\b|hazard|log-?rank|kaplan|thoi gian den bien co|time-to-event|song con|survival")


def phuong_phap_ngoai_pham_vi(sap4: str) -> List[Dict[str, str]]:
    """Phương pháp SAP §4 khai mà bộ máy G6 chưa chạy — [{"ma", "ten"}] theo thứ tự `NGOAI_PHAM_VI` (rỗng = không có).

    Dò trên §4 đã bỏ dấu và bỏ mọi ô «[…]» chưa điền (khung gợi ý chờ thống kê viên không phải phương pháp đã khai).
    Mục KẾT HỢP: hai phương pháp có bộ máy riêng nhưng KHÔNG chạy được cùng nhau (IPTW + nhị thức âm/sống còn/đo lặp,
    nhị thức âm + đo lặp, đồng thuận + đo lặp/nhiều phương pháp); «chọn Poisson ↔ nhị thức âm» khi MỘT dòng/câu khai
    Poisson, nhị thức âm và liên từ điều kiện dẫn tới quá phân tán (quy tắc chọn theo dữ liệu — bộ máy chỉ chạy nhị
    thức âm)."""
    bd = re.sub(r"\[[^\]]*\]", " ", bo_dau_d(sap4 or ""))
    co = {ma: bool(mau.search(bd)) for ma, mau in _NPV_MAU.items()}
    co["bayes"] = bool(_NPV_MAU["bayes"].search(_NPV_KHONG_PHAI_BAYES.sub(" ", bd)))
    nb, do_lap, dong_thuan = _co_nhi_thuc_am(sap4), _co_do_lap(sap4), _co_dong_thuan(sap4)
    iptw = bool(_DIEM_XU_HUONG_RE.search(bd))
    co["chon_poisson_nb"] = any("poisson" in c and _NHI_THUC_AM_RE.search(c) and _NPV_CHON_THEO_PHAN_TAN.search(c)
                                for c in re.split(r"\n|\.\s", bd))
    co["nb_hon_hop"] = (nb and do_lap) or "glmer.nb" in bd
    co["iptw_nb"] = iptw and nb
    co["iptw_song_con"] = iptw and (bool(_NPV_SONG_CON.search(bd)) or _co_canh_tranh(sap4))
    co["iptw_do_lap"] = iptw and do_lap
    co["bland_altman_lap"] = dong_thuan and (do_lap or bool(_NPV_DO_LAP_DONG_THUAN.search(bd)))
    co["dong_thuan_nhieu_pp"] = dong_thuan and bool(_NPV_NHIEU_PP.search(bd))
    co["du_bao_song_con"] = bool(_NPV_SONG_CON.search(bd) and _NPV_DU_BAO.search(bd))
    co["mot_nhanh_nhieu_giai_doan"] = _co_mot_nhanh(sap4) and bool(_NPV_MOT_NHANH_NHIEU_GD.search(bd))
    co["gop_mang_luoi_nhieu_nhanh"] = _co_gop_mang_luoi(sap4) and bool(_NPV_NMA_NHIEU_NHANH.search(bd))
    ca_tt = _co_ca_thuan_tap(sap4)
    co["ca_thuan_tap_phan_tang"] = ca_tt and bool(_NPV_CA_THUAN_TAP_PHAN_TANG.search(bd))
    co["ca_thuan_tap_canh_tranh"] = ca_tt and _co_canh_tranh(sap4)
    sccs = _co_sccs(sap4)
    co["sccs_tuoi_mua"] = sccs and bool(_NPV_SCCS_TUOI_MUA.search(bd))
    co["sccs_nhieu_dot"] = sccs and bool(_NPV_SCCS_NHIEU_DOT.search(bd))
    co["sccs_ket_thuc_phu_thuoc"] = sccs and bool(_NPV_SCCS_KET_THUC.search(bd))
    sinh_thai = _co_sinh_thai(sap4)
    # 17/12/2026 (loại 11/23): quasi-Poisson là phân tích BỔ SUNG do chính bộ máy sinh thái chạy (Gardner 1995, PMID
    # 7501743) — chỉ còn ngoài phạm vi khi §4 không phải nghiên cứu sinh thái
    co["quasi_poisson"] = co["quasi_poisson"] and not sinh_thai
    co["sinh_thai_khong_gian"] = sinh_thai and bool(_NPV_SINH_THAI_KHONG_GIAN.search(bd))
    co["sinh_thai_da_muc"] = sinh_thai and bool(_NPV_SINH_THAI_DA_MUC.search(bd))
    co["sinh_thai_chuoi_thoi_gian"] = sinh_thai and bool(_NPV_SINH_THAI_CHUOI_TG.search(bd))
    di_truyen = _co_di_truyen(sap4)
    co["di_truyen_toan_he_gen"] = di_truyen and bool(_NPV_DI_TRUYEN_TOAN_HE_GEN.search(bd))
    co["di_truyen_don_boi"] = di_truyen and bool(_NPV_DI_TRUYEN_DON_BOI.search(bd))
    co["di_truyen_gan_kieu_gen"] = di_truyen and bool(_NPV_DI_TRUYEN_GAN_KIEU_GEN.search(bd))
    co["di_truyen_gia_dinh"] = di_truyen and bool(_NPV_DI_TRUYEN_GIA_DINH.search(bd))
    giai_thua = _co_giai_thua(sap4)
    co["giai_thua_bo_phan"] = giai_thua and bool(_NPV_GIAI_THUA_BO_PHAN.search(bd))
    co["giai_thua_nhieu_yeu_to"] = giai_thua and bool(_NPV_GIAI_THUA_NHIEU_YT.search(bd))
    co["giai_thua_cum"] = giai_thua and bool(_NPV_GIAI_THUA_CUM.search(bd))
    co["giai_thua_ket_cuc_khac"] = giai_thua and bool(_NPV_GIAI_THUA_KET_CUC.search(bd))
    return [{"ma": ma, "ten": ten} for ma, ten, _ in NGOAI_PHAM_VI if co.get(ma)]


# ─────────────────────────── khối PLS-SEM (SAP §4) — 23/11/2026 ───────────────────────────
#: nhãn mở khối máy đọc do run_g4_auto in (pls_sem.dong_sap); vắng ⇒ SAP không khai PLS-SEM
PLS_NHAN_KHOI = "**Mô hình đo lường (PLS-SEM):**"
#: cụm ngưỡng định trước phải còn nguyên trong SAP mới được PHÂN LOẠI (Hair 2019 — thiếu ⇒ chỉ in số)
PLS_CUM_NGUONG = ("≥ 0,708", "0,70–0,95", "AVE ≥ 0,50", "HTMT < 0,90", "VIF < 3", "Q²predict > 0")
PLS_TEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
# Bộ chuẩn hoá văn phong của SAP (vn_prose_style) đổi « — » thành «. »/«, » ⇒ chỉ dựa vào MÃ trong backtick, cụm loại đo
# lường cố định và danh sách chỉ báo trong backtick — không dựa vào dấu ngăn cách
_PLS_DONG_CT = re.compile(r"^\s*-\s*`([A-Za-z][A-Za-z0-9_]*)`[\s.,;:—–-]*(.*?)[\s.,;:—–-]*"
                          r"(kết quả \(reflective, Mode A\)|cấu tạo \(formative, Mode B\)):\s*(.+?)\s*$")
_PLS_BIEN = re.compile(r"`([A-Za-z][A-Za-z0-9_]*)`")


def kiem_mo_hinh_pls(mh: Dict[str, Any]) -> List[str]:
    """Lỗi cấu trúc mô hình PLS-SEM (rỗng = hợp lệ): tên, chỉ báo, đường dẫn, chu trình, PLSpredict, bootstrap."""
    loi: List[str] = []
    ct, dd = mh.get("cau_truc") or [], mh.get("duong_dan") or []
    ten = [c.get("ma") for c in ct]
    if len(ct) < 2:
        loi.append("cần ít nhất hai cấu trúc")
    if len(set(ten)) != len(ten):
        loi.append("mã cấu trúc trùng")
    muc_tat_ca = [m for c in ct for m in c.get("muc") or []]
    trung = sorted({m for m in muc_tat_ca if muc_tat_ca.count(m) > 1})
    if trung:
        loi.append(f"chỉ báo thuộc nhiều cấu trúc: {', '.join(trung)}")
    for c in ct:
        if not PLS_TEN_RE.match(str(c.get("ma") or "")):
            loi.append(f"mã cấu trúc không hợp lệ: {c.get('ma')!r}")
        if not c.get("muc"):
            loi.append(f"{c.get('ma')}: không có chỉ báo")
        if c.get("mode") == "B" and len(c.get("muc") or []) < 2:
            loi.append(f"{c.get('ma')}: cấu tạo (Mode B) cần ≥ 2 chỉ báo")
    if not dd:
        loi.append("không có đường dẫn nào ở mô hình cấu trúc")
    for a, b in dd:
        if a not in ten or b not in ten:
            loi.append(f"đường dẫn {a} → {b} dùng cấu trúc chưa khai ở mô hình đo lường")
        if a == b:
            loi.append(f"đường dẫn tự vòng {a} → {b}")
    if len({tuple(p) for p in dd}) != len(dd):
        loi.append("đường dẫn trùng")
    co_dd = {x for p in dd for x in p}
    loi += [f"{t}: không nằm trên đường dẫn nào" for t in ten if t not in co_dd]
    ke = {t: [b for a, b in dd if a == t] for t in ten}  # chu trình: PLS-PM chỉ nhận mô hình đệ quy
    trang: Dict[Any, int] = {}

    def co_vong(u: Any) -> bool:
        trang[u] = 1
        for v in ke.get(u, []):
            if trang.get(v) == 1 or (trang.get(v) is None and co_vong(v)):
                return True
        trang[u] = 2
        return False

    if any(trang.get(t) is None and co_vong(t) for t in ten):
        loi.append("mô hình cấu trúc có chu trình — PLS-PM chỉ ước lượng mô hình đệ quy")
    b = mh.get("bootstrap")
    if b is not None and (isinstance(b, bool) or not isinstance(b, int) or not 1 <= b <= 100000):
        loi.append(f"số mẫu bootstrap phải là số nguyên 1–100.000 (đang {b!r})")
    pp = mh.get("plspredict")
    if isinstance(pp, dict):
        noi = {b_ for _a, b_ in dd}
        if not pp.get("dich"):
            loi.append("PLSpredict thiếu cấu trúc đích")
        loi += [f"PLSpredict: cấu trúc đích {x} không phải cấu trúc nội sinh" for x in pp.get("dich") or []
                if x not in noi]
        if not isinstance(pp.get("k"), int) or pp["k"] < 2:
            loi.append("PLSpredict: số phần k phải ≥ 2")
        if not isinstance(pp.get("lap"), int) or pp["lap"] < 1:
            loi.append("PLSpredict: số lần lặp phải ≥ 1")
    return loi


def pls_sem_sap(sap4: str, sap10: str) -> Optional[Dict[str, Any]]:
    """Khối PLS-SEM của SAP §4 (+ hạt giống §10). None ⇒ SAP không khai PLS-SEM; có khối ⇒ {mo_hinh: dict|None, loi:
    [..]} — mo_hinh chỉ có khi khối đọc trọn và hợp lệ (nơi tiêu thụ chặn khi `loi` khác rỗng)."""
    if PLS_NHAN_KHOI not in (sap4 or ""):
        return None
    loi: List[str] = []
    ct: List[Dict[str, Any]] = []
    trong = False
    for d in sap4.splitlines():
        if PLS_NHAN_KHOI in d:
            trong = True
            continue
        if trong:
            if re.match(r"^\s*-\s*\*\*", d) or not d.strip():
                if d.strip():
                    trong = False
                continue
            m = _PLS_DONG_CT.match(d)
            if not m:
                loi.append(f"dòng mô hình đo lường không đọc được: «{d.strip()[:120]}»")
                continue
            ct.append({"ma": m.group(1), "ten": m.group(2).strip(), "mode": "B" if "Mode B" in m.group(3) else "A",
                       "muc": _PLS_BIEN.findall(m.group(4))})
    m_dd = re.search(r"\*\*Mô hình cấu trúc \(PLS-SEM\):\*\*\s*(.+)", sap4)
    dd = [[a, b] for a, b in re.findall(r"`([A-Za-z][A-Za-z0-9_]*)`\s*→\s*`([A-Za-z][A-Za-z0-9_]*)`",
                                        m_dd.group(1))] if m_dd else []
    m_b = re.search(r"\*\*Bootstrap \(PLS-SEM\):\*\*\s*([\d.\s]+?)\s*mẫu lặp", sap4)
    so_b = re.sub(r"[.\s]", "", m_b.group(1)) if m_b else ""
    bootstrap = int(so_b) if so_b else None
    m_ktc = re.search(r"\*\*Bootstrap \(PLS-SEM\):\*\*[^\n]*?KTC phân vị (\d+)%", sap4)
    alpha = round(1 - int(m_ktc.group(1)) / 100, 6) if m_ktc else None
    m_pp = re.search(r"\*\*PLSpredict \(PLS-SEM\):\*\*\s*(.+)", sap4)
    pp: Optional[Dict[str, Any]] = None
    if not m_pp:
        loi.append("thiếu dòng «PLSpredict (PLS-SEM)» (khai cấu trúc đích hoặc «không thực hiện»)")
    elif "không thực hiện" not in m_pp.group(1):
        k_ = re.search(r"k\s*=\s*(\d+)\s*phần", m_pp.group(1))
        lap = re.search(r"(\d+)\s*lần lặp", m_pp.group(1))
        pp = {"k": int(k_.group(1)) if k_ else None, "lap": int(lap.group(1)) if lap else None,
              "dich": _PLS_BIEN.findall(m_pp.group(1).split("cấu trúc đích", 1)[-1])
              if "cấu trúc đích" in m_pp.group(1) else []}
    m_th = re.search(r"\*\*Dữ liệu thiếu \(PLS-SEM\):\*\*\s*(.+)", sap4)
    thieu = None
    if m_th:
        thieu = ("listwise" if "listwise" in m_th.group(1)
                 else ("trung_binh" if "mean replacement" in m_th.group(1) else None))
    nhan_ng = "**Ngưỡng đánh giá định trước (PLS-SEM):**"
    m_ng = sap4[sap4.find(nhan_ng):] if nhan_ng in sap4 else ""
    # hạt giống §10 — bỏ ví dụ nằm trong ô [CẦN …] chưa điền («ví dụ: set.seed(2026)» không phải quyết định)
    s10 = re.sub(r"\[CẦN[^\]]*\]", "", sap10 or "")
    hat = sorted({int(x) for x in re.findall(r"set\.seed\((\d+)\)", s10)}
                 | {int(x) for x in re.findall(r"\*\*Random seed:\*\*\s*(\d+)\s*$", s10, re.M)})
    mh = {"cau_truc": ct, "duong_dan": dd, "bootstrap": bootstrap, "alpha": alpha, "plspredict": pp,
          "du_lieu_thieu": thieu, "seed": hat[0] if len(hat) == 1 else None,
          "nguong_sap": bool(m_ng) and all(c in m_ng for c in PLS_CUM_NGUONG)}
    if "[CẦN" in sap4.split(nhan_ng)[0]:
        loi.append("khối PLS-SEM của SAP §4 còn ô [CẦN …]")
    if bootstrap is None:
        loi.append("không đọc được số mẫu bootstrap («Bootstrap (PLS-SEM): N mẫu lặp»)")
    if alpha is None:
        loi.append("không đọc được mức KTC phân vị bootstrap («KTC phân vị 95%»)")
    if thieu is None:
        loi.append("không đọc được cách xử lý dữ liệu thiếu («listwise» hoặc «mean replacement»)")
    if len(hat) != 1:
        loi.append(f"SAP §10 cần ĐÚNG một hạt giống set.seed(N) cho bootstrap/PLSpredict (thấy {hat or 'không có'})")
    loi += kiem_mo_hinh_pls(mh)
    return {"mo_hinh": None if loi else mh, "loi": loi}


def pls_sem_van_ban(sap_text: str) -> Optional[Dict[str, Any]]:
    """Khối PLS-SEM đọc thẳng từ VĂN BẢN SAP (cùng hàm `rut_noi_dung` dùng) — cho G4 chấm SAP trước khi lập hợp đồng
    và cho bản nháp/đồ gá trong bộ nhớ."""
    sap = unicodedata.normalize("NFC", bo_dong_bam(sap_text or ""))
    muc = cac_muc(sap)
    return pls_sem_sap(muc.get("4", ("", "", ""))[2], muc.get("10", ("", "", ""))[2])


# ─────────────────────────── KTC hiệu số nguy cơ (SAP §4) ───────────────────────────
DONG_HIEU_SO = re.compile(r"risk\s+difference|hieu\s+(?:so\s+)?nguy\s+co|hieu\s+(?:so\s+)?ty\s+le")
#: (mã, mẫu trên văn bản đã bỏ dấu) — phương pháp KTC hiệu số nguy cơ G6 TÍNH ĐƯỢC (khớp run_stats_analysis.KC_HIEU_SO)
KC_HIEU_SO_HO_TRO = (
    ("newcombe", re.compile(r"newcombe(?![^.;\n]{0,40}(?:hieu\s+chinh\s+lien\s+tuc|continuity|\bcc\b))")),
    ("wald", re.compile(r"\bwald\b")),
)
#: phương pháp có tên trong y văn mà G6 CHƯA tính — SAP khai ⇒ chốt đỏ, không tự lùi về Wald
KC_HIEU_SO_CHUA_HO_TRO = (
    ("newcombe có hiệu chỉnh liên tục", re.compile(
        r"newcombe[^.;\n]{0,40}(?:hieu\s+chinh\s+lien\s+tuc|continuity|\bcc\b)")),
    ("Agresti–Caffo", re.compile(r"agresti")),
    ("Miettinen–Nurminen", re.compile(r"miettinen|nurminen")),
    ("Farrington–Manning", re.compile(r"farrington")),
    ("Mee", re.compile(r"\bmee\b")),
    ("Hauck–Anderson", re.compile(r"hauck")),
    ("Brown–Li–Jeffreys", re.compile(r"brown[\s–-]+li|jeffreys")),
    ("chính xác (exact/Santner–Snell/Chan–Zhang)", re.compile(r"\bexact\b|santner|chan[\s–-]+zhang")),
    ("bootstrap", re.compile(r"bootstrap")),
)


def phuong_phap_kc_hieu_so(sap4: str) -> dict:
    """Phương pháp KTC hiệu số nguy cơ SAP §4 khai — chỉ đọc DÒNG nói về hiệu số nguy cơ/hiệu tỷ lệ.

    {"phuong_phap": mã hỗ trợ đầu tiên hoặc None, "chua_ho_tro": [tên…], "dong": [dòng nguồn…]}."""
    dong = [d for d in (sap4 or "").splitlines() if DONG_HIEU_SO.search(bo_dau_d(d))]
    ho_tro: List[str] = []
    chua: List[str] = []
    for d in dong:
        bd = bo_dau_d(d)
        for ten, mau in KC_HIEU_SO_CHUA_HO_TRO:
            if mau.search(bd) and ten not in chua:
                chua.append(ten)
        vi_tri = sorted((m.start(), ma) for ma, mau in KC_HIEU_SO_HO_TRO for m in [mau.search(bd)] if m)
        ho_tro += [ma for _, ma in vi_tri if ma not in ho_tro]
    return {"phuong_phap": ho_tro[0] if ho_tro else None, "chua_ho_tro": chua, "dong": [d.strip() for d in dong]}


def phuong_phap_kc_ty_le(sap4: str) -> Optional[str]:
    """Phương pháp KTC của TỶ LỆ SAP §4 khai (cắt ngang mô tả): «wilson» · «clopper_pearson» · None."""
    bd = bo_dau_d(sap4)
    if "wilson" in bd:
        return "wilson"
    if "clopper" in bd:
        return "clopper_pearson"
    return None


# ─────────────────────────── gom cụm (SAP §4) ───────────────────────────
def _co_cum(nhan4: Dict[str, str]) -> bool:
    """Phân tích chính có tính cấu trúc cụm: dòng «Hiệu chỉnh cụm» có nội dung (không «không áp dụng») hoặc dòng
    «Phương pháp» nêu cụm/GEE/hiệu ứng ngẫu nhiên theo cụm."""
    cum = _gia_tri(nhan4, "Hiệu chỉnh cụm")
    return bool(cum and not re.match(r"\s*không áp dụng", cum, re.I)) or bool(
        re.search(r"\bcum\b|cluster|\bgee\b|hieu\s+ung\s+ngau\s+nhien\s+theo\s+cum",
                  bo_dau_d(_gia_tri(nhan4, "Phương pháp"))))


def co_cum_sap(sap4: str) -> bool:
    """SAP §4 (thân mục) có tính cấu trúc cụm — cùng luật `phan_tich_chinh.cum.co` của rut_noi_dung (30/11/2026: chốt
    G4-AUTO-04 đối chiếu phương pháp biến cố hiếm với thiết kế cụm dùng chung hàm này)."""
    return _co_cum(_nhan_muc(_dong_muc(unicodedata.normalize("NFC", sap4 or ""))))


# ─────────────────────────── biến cố hiếm (SAP §5) ───────────────────────────
def phuong_phap_bien_co_hiem(sap5: str) -> dict:
    """Phương pháp biến cố hiếm SAP §5 khai: {"co_dong", "o_trong", "phuong_phap" (mã | None), "dong"}.

    Mã (khớp g4_quality_gate.BIEN_CO_HIEM): firth_dk (Firth có điều kiện) · firth_bootstrap_cum (Firth + KTC bootstrap
    theo cụm, 30/11/2026) · firth · mo_ta_chinh_xac (Clopper–Pearson + Fisher)."""
    dong = next((d for d in (sap5 or "").splitlines() if "bien co hiem" in bo_dau_d(d)), "")
    bd = bo_dau_d(dong)
    o_trong = "[can" in bd
    pp = None
    if not o_trong:
        if "firth" in bd and re.search(r"co\s+dieu\s+kien|conditional", bd):
            pp = "firth_dk"
        elif "firth" in bd and re.search(r"bootstrap\s+theo\s+cum|cluster\s+bootstrap|bootstrap\s+by\s+cluster", bd):
            pp = "firth_bootstrap_cum"
        elif "firth" in bd:
            pp = "firth"
        elif "clopper" in bd or ("chinh xac" in bd and "fisher" in bd):
            pp = "mo_ta_chinh_xac"
    return {"co_dong": bool(dong), "o_trong": o_trong, "phuong_phap": pp, "dong": dong.strip()}


_KTC_PHAT_RE = re.compile(r"hop\s+ly\s+(?:co\s+)?phat|penali[sz]ed\s+(?:profile\s+)?likelihood|profile\s+penali[sz]ed")


def dong_firth_ktc_phat(van: str) -> List[int]:
    """Số dòng (đếm từ 1) khai mô hình Firth với KTC hợp lý (có) phạt mà KHÔNG nhắc bootstrap trên cùng dòng.

    30/11/2026 (C1a): sửa đổi số 6 chọn Firth + KTC bootstrap theo cụm ở dòng biến cố hiếm §5, nhưng §9 (kịch bản nhị
    phân) và đề cương nộp (mục 2.5.1) vẫn ghi «KTC hợp lý có phạt» — không chốt nào bắt. Khi phương pháp biến cố hiếm là
    `firth_bootstrap_cum`, mọi dòng hàm này trả về là chỗ trái với dòng biến cố hiếm. Dòng có «bootstrap» (vd dòng biến
    cố hiếm nêu lý do không dùng KTC hợp lý phạt, hoặc chỉ báo kèm để tham chiếu) không tính. Một đoạn văn một dòng
    nên đơn vị là đoạn."""
    ra: List[int] = []
    for i, d in enumerate(unicodedata.normalize("NFC", van or "").splitlines(), 1):
        bd = bo_dau_d(d)
        if "firth" in bd and _KTC_PHAT_RE.search(bd) and "bootstrap" not in bd:
            ra.append(i)
    return ra


# ─────────────────────────── α, số phía, seed, phiên bản R ───────────────────────────
# ─────────────────────────── §8 đa so sánh (05/12/2026 — khối 2 cổng G6: G6-AUTO-16 · NTC-G6-3) ─────────────
# Vì sao: SAP §8 cam kết hiệu chỉnh đa so sánh (Bonferroni/Holm/FDR) nhưng bộ máy G6 không tính được p hiệu chỉnh
# và cổng không đối chiếu — kết quả nộp có thể báo p thô cho họ đã cam kết hiệu chỉnh (đánh giá cổng G6 05/12/2026,
# Đ4 + M6; bác sĩ duyệt phương án (b)). Bộ đọc DUY NHẤT của §8 nằm ở đây; chay_sap_g6 (đặc tả + lượt chạy) và cổng
# G6 đọc trường `da_so_sanh` của hợp đồng, không tự dò chữ SAP.
#: phương pháp hiệu chỉnh máy tính được — «bh» = FDR Benjamini–Hochberg
PP_DA_SO_SANH = ("bonferroni", "holm", "bh")
_PP_DSS_RE = re.compile(r"holm(?:\s*[-–]\s*bonferroni)?|bonferroni|benjamini(?:\s*[-–]\s*hochberg)?|hochberg"
                        r"|(?<![a-z])fdr(?![a-z])|false discovery")
_KHONG_HIEU_CHINH_RE = re.compile(
    r"(?<!\w)không\s+(?:cần\s+|áp\s+dụng\s+|áp\s+|có\s+|phải\s+)?(?:hiệu|điều)\s+chỉnh(?!\w)"
    r"|(?<!\w)no\s+(?:multiplicity\s+)?adjustment|(?<!\w)not\s+adjusted")
_SO_SO_SANH_RE = re.compile(r"(?<!\d)(\d{1,2})\s*(?:kết cục|so sánh|phép so sánh|kiểm định|giả thuyết)")
NHAN_DIEU_CHINH, NHAN_SO_KC_CHINH = "Điều chỉnh", "Kết cục được coi là kết cục chính"
#: mệnh đề nói về kết cục PHỤ/thăm dò và về kết cục CHÍNH — phân biệt «Holm cho 3 kết cục chính; phụ không hiệu chỉnh»
#: (họ chính dùng Holm) với «chính không hiệu chỉnh; Holm cho các kết cục phụ» (chiến lược nhiều tầng — chưa có bộ máy)
_PHU_RE = re.compile(r"(?<!\w)(?:phụ|thăm dò|secondary|exploratory)(?!\w)")
_CHINH_RE = re.compile(r"(?<!\w)(?:chính|primary)(?!\w)")


def _pp_cua(cum: str) -> str:
    return "holm" if cum.startswith("holm") else "bonferroni" if cum == "bonferroni" else "bh"


def da_so_sanh_sap(sap8: str) -> Dict[str, Any]:
    """SAP §8 → {phuong_phap, nguon, so_ket_cuc_chinh, so_so_sanh, phu_khong_hieu_chinh, nguyen_van, mo_ho}.

    `phuong_phap`: «bonferroni» · «holm» · «bh» (FDR Benjamini–Hochberg) · «khong» (SAP khai KHÔNG hiệu chỉnh) · None
    (chưa điền / không đọc được / khẳng định nhiều phương pháp cùng lúc — `mo_ho` ghi vì sao; nơi tiêu thụ coi là
    «chưa đo được», không bao giờ là đạt). Ô «Điều chỉnh» có mặt ⇒ CHỈ đọc ô đó (ô trống ⇒ None, không đoán từ phần
    khác của §8); không có ô ⇒ đọc cả thân §8. Nhãn chưa điền bóc trước: khuôn «[CẦN — Bonferroni / FDR …]» không phải
    lời khai. Phương pháp đứng sau từ phủ định của CÙNG mệnh đề («KHÔNG áp FDR/Holm») không tính là khai."""
    goc = unicodedata.normalize("NFC", sap8 or "")
    nhan = _nhan_muc(_dong_muc(goc))
    co_o = NHAN_DIEU_CHINH in nhan
    van = bo_nhan_chua_dien(GHI_CHU_DIEN_SAN_RE.sub("", nhan[NHAN_DIEU_CHINH])) if co_o else bo_nhan_chua_dien(goc)
    van = van.strip()
    than_sach = bo_nhan_chua_dien(goc)
    m_kc = re.search(r"(?<!\d)(\d{1,2})(?!\d)", bo_nhan_chua_dien(nhan.get(NHAN_SO_KC_CHINH, "")))
    ra: Dict[str, Any] = {"phuong_phap": None, "nguon": "o_dieu_chinh" if co_o else "than_muc_8",
                          "so_ket_cuc_chinh": int(m_kc.group(1)) if m_kc else None, "so_so_sanh": None,
                          "phu_khong_hieu_chinh": bool(_KHONG_HIEU_CHINH_RE.search(than_sach.casefold())),
                          "nguyen_van": van[:400] or None, "mo_ho": []}
    if not van:
        ra["mo_ho"].append("ô «Điều chỉnh» của §8 chưa điền" if co_o else "§8 trống hoặc chưa điền")
        return ra
    cf = van.casefold()
    khang_dinh = sorted({_pp_cua(m.group(0)) for m in _PP_DSS_RE.finditer(cf) if not bi_phu_dinh(cf, m.start())})
    if len(khang_dinh) > 1:
        ra["mo_ho"].append(f"§8 khẳng định nhiều phương pháp cùng lúc ({', '.join(khang_dinh)}) — không rõ họ nào dùng "
                           "phương pháp nào")
    elif khang_dinh:
        menh_de = [x for x in re.split(r"[;\n]|\.(?=\s|$)", cf) if x.strip()]
        co_pp = [x for x in menh_de if any(not bi_phu_dinh(x, m.start()) for m in _PP_DSS_RE.finditer(x))]
        if co_pp and all(_PHU_RE.search(x) and not _CHINH_RE.search(x) for x in co_pp):
            ra["mo_ho"].append(f"§8 chỉ khai {khang_dinh[0]} cho kết cục phụ/thăm dò — chiến lược nhiều tầng (họ chính "
                               "không hiệu chỉnh, họ phụ hiệu chỉnh) chưa có bộ máy đối chiếu tự động")
            return ra
        ra["phuong_phap"] = khang_dinh[0]
        m_n = _SO_SO_SANH_RE.search(cf)
        ra["so_so_sanh"] = int(m_n.group(1)) if m_n else None
    elif _KHONG_HIEU_CHINH_RE.search(cf) or _PP_DSS_RE.search(cf):  # chỉ có phương pháp bị phủ định ⇒ không áp
        ra["phuong_phap"] = "khong"
    else:
        ra["mo_ho"].append("§8 không nêu phương pháp hiệu chỉnh nào và cũng không khai «không hiệu chỉnh»")
    return ra


# ─── §5 «Giả định» (v5, 05/12/2026 — G6-AUTO-15, NTC-G6-6; SAMPL, Lang & Altman 2015, PMID 25441757) ───
NHAN_GIA_DINH = "Giả định"
#: một ký tự trong CÙNG mệnh đề — dấu chấm giữa hai chữ số («1.000 lần») không kết thúc mệnh đề
_TRONG_MD = r"(?:[^.;\n]|\.(?=\d))"
_OR_TUNG_NGUONG = (r"(?:tỷ\s+số\s+chênh|tỷ\s+lệ\s+odds|odds\s+ratio|(?<![a-z])c?or(?![a-z]))" + _TRONG_MD
                   + r"{0,60}?(?:từng|mỗi)\s+ngưỡng")
#: cách XỬ LÝ khi giả định của mô hình chính bị vi phạm mà SAP có thể định trước — mã ↔ cụm chữ (casefold, giữ dấu để
#: dùng chung `bi_phu_dinh`). Mã là hợp đồng với `gia_dinh_mo_hinh.XU_LY` (bộ máy G6 đã/chưa chạy được cách xử lý đó).
XU_LY_GIA_DINH: Dict[str, re.Pattern] = {
    # phương sai không đều của hồi quy tuyến tính ⇒ sai số chuẩn vững (HC3 — Long & Ervin 2000)
    "hc3": re.compile(r"(?<![a-z0-9])hc[0-3](?![a-z0-9])|robust|sai\s+số\s+(?:chuẩn\s+)?vững|sandwich|huber|white"),
    # vi phạm tỷ lệ odds (Brant) ⇒ tỷ lệ odds từng phần / logit thứ tự tổng quát
    "partial_po": re.compile(r"partial\s+proportional|generali[sz]ed\s+ordered|gologit"
                             r"|tỷ\s*(?:lệ|số)\s+(?:odds|chênh)\s+(?:tương\s+xứng\s+)?(?:từng|một)\s+phần"),
    # 26/12/2026: giữ kiểm định của mô hình tỷ lệ odds BẤT KỂ Brant và LUÔN trình bày tỷ số chênh theo từng ngưỡng (Long
    # 2025, PMID 40997285). «Luôn» phải đứng cùng mệnh đề: «vi phạm thì báo OR theo từng ngưỡng» là luật khác
    "or_tung_nguong": re.compile(rf"luôn{_TRONG_MD}{{0,160}}?{_OR_TUNG_NGUONG}|"
                                 rf"{_OR_TUNG_NGUONG}{_TRONG_MD}{{0,160}}?luôn"),
    # vi phạm nguy cơ tỷ lệ (Schoenfeld) ⇒ phân tầng / hệ số thay đổi theo thời gian / RMST
    "cox_thoi_gian": re.compile(r"phân\s+tầng|strata|stratif|tương\s+tác\s+(?:với\s+)?(?:log\s*)?(?:thời\s+gian|time)"
                                r"|time[\s-]?varying|thay\s+đổi\s+theo\s+thời\s+gian|(?<![a-z])rmst(?![a-z])"),
    # quá phân tán khi KHÔNG dùng sai số vững ⇒ nhị thức âm / quasi-Poisson
    "nhi_thuc_am": re.compile(r"nhị\s+thức\s+âm|negative\s+binomial|quasi[\s-]?poisson"),
    # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — phơi nhiễm phụ thuộc biến cố ⇒ tách cửa sổ ngay trước phơi
    # nhiễm thành tham số riêng và báo IRR của mô hình đó (Farrington 1995, PMID 7766778; Whitaker 2006, PMID 16220518)
    "sccs_cua_so_truoc": re.compile(r"tách\s+(?:riêng\s+)?cửa\s+sổ[^.;]{0,60}?trước\s+(?:ngày\s+bắt\s+đầu\s+)?"
                                    r"(?:phơi\s+nhiễm|đợt)|pre[\s-]?exposure\s+(?:risk\s+)?(?:window|period)"),
}


#: 07/12/2026 — ba cách xử lý vi phạm nguy cơ tỷ lệ gộp trong mã «cox_thoi_gian» (TÁCH ĐÚNG các nhánh của mẫu trên,
#: không thêm nghĩa mới): G6-AUTO-15 chỉ nhận cách bộ máy đã chạy mà SAP định trước — phân tầng KHÔNG xử lý được vi phạm
#: của chính biến nhóm (gia_dinh_mo_hinh.phan_quyet).
CACH_COX: Dict[str, re.Pattern] = {
    "phan_tang": re.compile(r"phân\s+tầng|strata|stratif"),
    "tt": re.compile(r"tương\s+tác\s+(?:với\s+)?(?:log\s*)?(?:thời\s+gian|time)|time[\s-]?varying"
                     r"|thay\s+đổi\s+theo\s+thời\s+gian"),
    "rmst": re.compile(r"(?<![a-z])rmst(?![a-z])"),
}


#: «vi phạm/bác bỏ/không thoả … ⇒ tỷ lệ odds từng phần» trong CÙNG mệnh đề: luật đổi mô hình theo kết quả Brant
_PPO_KHI_VI_PHAM_RE = re.compile(r"(?:vi\s+phạm|bác\s+bỏ|không\s+(?:thoả|thỏa|đạt|giữ))" + _TRONG_MD + r"{0,200}?(?:"
                                 + XU_LY_GIA_DINH["partial_po"].pattern + ")")


def cach_cox_sap(nguyen_van: Optional[str]) -> List[str]:
    """Các cách xử lý vi phạm PH SAP §5 định trước, từ `gia_dinh.nguyen_van` của hợp đồng (bộ đọc DUY NHẤT — G6 không dò
    chữ SAP). Cụm đứng sau phủ định của CÙNG mệnh đề không tính (như `gia_dinh_sap`)."""
    cf = unicodedata.normalize("NFC", str(nguyen_van or "")).casefold()
    return sorted(ma for ma, mau in CACH_COX.items() if any(not bi_phu_dinh(cf, m.start()) for m in mau.finditer(cf)))


def gia_dinh_sap(sap5: str) -> Dict[str, Any]:
    """Ô «Giả định» của SAP §5 → {nguyen_van, xu_ly[], o_trong} — bộ đọc DUY NHẤT (G6 không dò chữ SAP).

    `xu_ly`: mã cách xử lý SAP ĐỊNH TRƯỚC khi giả định bị vi phạm (xem `XU_LY_GIA_DINH`); cụm đứng sau từ phủ định của
    CÙNG mệnh đề («không dùng HC3») không tính. Nhãn chưa điền bóc trước («[CẦN kiểm tra PH / normality …]» là khuôn,
    không phải lời khai) ⇒ `o_trong`. Chỉ đọc §5 — ô «Giả định: MAR» của §6 (dữ liệu thiếu) không thuộc trường này."""
    nhan = _nhan_muc(_dong_muc(unicodedata.normalize("NFC", sap5 or "")))
    van = bo_nhan_chua_dien(GHI_CHU_DIEN_SAN_RE.sub("", nhan.get(NHAN_GIA_DINH, ""))).strip()
    cf = van.casefold()
    xu_ly = sorted(ma for ma, mau in XU_LY_GIA_DINH.items()
                   if any(not bi_phu_dinh(cf, m.start()) for m in mau.finditer(cf)))
    if {"or_tung_nguong", "partial_po"} <= set(xu_ly) and not _PPO_KHI_VI_PHAM_RE.search(cf):
        # 26/12/2026: tên mô hình từng phần chỉ nói CÁCH TÍNH tỷ số chênh theo ngưỡng, không phải luật «vi phạm thì đổi
        # mô hình». Có cả hai luật thật thì giữ cả hai mã để `chay_sap_g6 kiem` từ chối (kết luận tuỳ người chạy)
        xu_ly.remove("partial_po")
    return {"nguyen_van": _sach(van)[:600] or None, "xu_ly": xu_ly, "o_trong": not van}


# ─────────────────────────── cách tính SAP định trước (v7, 23/12/2026) ───────────────────────────
#: khoá → giá trị bộ máy G6 chạy được. Giá trị ĐẦU của `trung_thoi_diem` và `cach_gop` là mặc định của bộ máy (không
#: khai ⇒ dùng nó); `cox_nhieu_nhanh` không có mặc định tương ứng (không khai ⇒ cách cũ của bộ máy).
CACH_TINH: Dict[str, Tuple[str, ...]] = {
    "trung_thoi_diem": ("efron", "breslow"),
    "cox_nhieu_nhanh": ("chung",),
    "cach_gop": ("nghich_dao", "mantel_haenszel", "reml", "reml_hk", "dl_hk"),
}
CACH_GOP_REML = ("reml", "reml_hk")
#: tên đọc được của từng giá trị — dùng chung cho lỗi đặc tả, bảng G6 và bản thảo G7
TEN_CACH_TINH: Dict[str, Dict[str, str]] = {
    "trung_thoi_diem": {"efron": "trùng thời điểm theo Efron", "breslow": "trùng thời điểm theo Breslow"},
    "cox_nhieu_nhanh": {"chung": "một mô hình Cox chung cho mọi nhóm, tỷ số nguy cơ của từng cặp"},
    "cach_gop": {"nghich_dao": "trọng số nghịch đảo phương sai (Q quanh ước lượng nghịch đảo phương sai)",
                 "mantel_haenszel": "trọng số Mantel–Haenszel kiểu RevMan (Q, I², τ² quanh ước lượng Mantel–Haenszel)",
                 "reml": "phương sai giữa các nghiên cứu theo REML",
                 "reml_hk": "phương sai giữa các nghiên cứu theo REML, khoảng tin cậy Hartung–Knapp",
                 "dl_hk": "phương sai giữa các nghiên cứu theo DerSimonian–Laird, khoảng tin cậy Hartung–Knapp"},
}
#: tên tác giả đứng trong một khái niệm KHÁC — Breslow–Day (kiểm đồng nhất OR), Gehan–Breslow (kiểm so đường cong),
#: độ dày Breslow (u hắc tố), Efron–Tibshirani/bootstrap — không phải lời khai cách xử lý trùng thời điểm
_TEN_KHAC_RE = re.compile(
    r"breslow\s*[-–—]\s*day|(?:gehan|peto)\s*[-–—]\s*breslow|(?:độ\s+dày|kiểm\s+định|chỉ\s+số|test)\s+(?:của\s+)?breslow"
    r"|breslow(?:'s)?\s+(?:thickness|depth|test)|efron\s*(?:[-–—&,]|và|and)\s*tibshirani|bootstrap\s+(?:của\s+)?efron"
    r"|efron\s+bootstrap")
_TRUNG_TD_RE = re.compile(r"trùng\s+(?:nhau\s+)?(?:về\s+)?thời\s+(?:điểm|gian)|thời\s+(?:điểm|gian)\s+trùng|"
                          r"biến\s+cố\s+(?:trùng|"
                          r"đồng\s+thời|cùng\s+thời\s+điểm)|(?<![a-z])(?:ties?|tied)(?![a-z])")
_KIEU_TAC_GIA = r"(?:kiểu|phương\s+pháp|xấp\s+xỉ|theo|hợp\s+lý\s+riêng\s+phần|ties\s*=?)\s*(?:của\s+)?[\"'«“`]?\s*"
#: mẫu NGỮ CẢNH của từng giá trị — tên tác giả trần (không «kiểu/theo/phương pháp…», không nói tới trùng thời điểm)
#: không đủ để đổi cách tính
_CACH_TINH_RE: Dict[str, Dict[str, "re.Pattern[str]"]] = {
    "trung_thoi_diem": {ma: re.compile(ma) for ma in ("efron", "breslow")},
    "cox_nhieu_nhanh": {"chung": re.compile(
        r"(?:mô\s+hình\s+)?cox\s+chung(?!\s+frailty)|một\s+mô\s+hình\s+cox\s+(?:duy\s+nhất\s+)?(?:cho|gồm|có)\s+"
        r"(?:cả\s+|tất\s+cả\s+|mọi\s+|các\s+|\d+\s+|ba\s+|bốn\s+|năm\s+){1,3}(?:nhánh|nhóm|mức)"
        r"|(?:single|joint|common|one)\s+cox\s+(?:proportional[\s-]hazards?\s+)?(?:regression\s+)?model")},
    "cach_gop": {"nghich_dao": re.compile(r"nghịch\s+đảo\s+phương\s+sai|inverse[\s-]+variance"),
                 "mantel_haenszel": re.compile(r"mantel\s*[-–—]?\s*haenszel")},
}
#: 24/12/2026: hai THÀNH PHẦN của mô hình ngẫu nhiên, ghép thành giá trị `cach_gop` ở `_ghep_cach_gop`.
#: DerSimonian–Laird là mặc định của bộ máy nên đứng một mình thì không phải lời khai (hợp đồng đã lập không đổi); nó
#: chỉ có nghĩa khi đứng cùng REML (mơ hồ) hoặc Hartung–Knapp. REML là tên chung của mọi mô hình hỗn hợp ⇒ chỉ đọc
#: trong SAP có gộp
_CACH_TINH_RE["cach_gop"] |= {
    "~dl": re.compile(r"der\s*simonian"),
    "~hk": re.compile(r"hartung\W{0,3}knapp|(?<![a-z])(?:hksj|knha)(?![a-z])"),
    "~reml": re.compile(r"(?<![a-z])reml(?![a-z])|restricted\s+maximum\s+likelihood"),
}
_BOI_CANH_GOP_RE = re.compile(
    r"mô\s+hình\s+gộp|phân\s+tích\s+gộp|gộp\s+(?:rr|or|hr|md|smd|hiệu\s+ứng|nghiên\s+cứu|kết\s+quả)"
    r"|giữa\s+các\s+nghiên\s+cứu|meta[\s-]*analy")
_DO_NHAY_RE = re.compile(r"độ\s+nhạy|sensitivity")


def _la_cach_tinh(khoa: str, cau: str, m: "re.Match[str]") -> bool:
    """Cụm khớp có đúng là LỜI KHAI cách tính không (tên tác giả của khái niệm khác, tên trần ⇒ không)."""
    if khoa != "trung_thoi_diem":
        return True
    if any(k.start() <= m.start() < k.end() for k in _TEN_KHAC_RE.finditer(cau)):
        return False
    return bool(_TRUNG_TD_RE.search(cau) or re.search(_KIEU_TAC_GIA + r"$", cau[:m.start()]))


def _khai_cach_tinh(van_ban: str) -> List[Tuple[str, str, bool, str]]:
    """[(khoá, giá trị, thuộc độ nhạy?, câu)] — mỗi lời khai KHÔNG bị phủ định trong một đoạn SAP (đã bóc nhãn chưa
    điền). Đơn vị là CÂU (cắt ở dấu chấm hết câu, chấm phẩy, xuống dòng). Lời khai thuộc độ nhạy khi đứng sau chữ «độ
    nhạy» của cùng câu, hoặc cùng vế (giữa hai dấu phẩy) với chữ đó."""
    ra: List[Tuple[str, str, bool, str]] = []
    cf = unicodedata.normalize("NFC", bo_nhan_chua_dien(van_ban or "")).casefold().replace("*", "")
    for cau in re.split(r"[;\n]|\.(?=\s|$)", cf):
        dn = [m.start() for m in _DO_NHAY_RE.finditer(cau)]
        for khoa, gia in _CACH_TINH_RE.items():
            for ma, mau in gia.items():
                for m in mau.finditer(cau):
                    if not _la_cach_tinh(khoa, cau, m) or bi_phu_dinh(cau, m.start()) \
                            or re.search(r"thay\s+(?:cho|thế)\s+(?:cách\s+|phương\s+pháp\s+|kiểu\s+)?$",
                                         cau[:m.start()]):
                        continue
                    ve = cau[cau.rfind(",", 0, m.start()) + 1:(cau.find(",", m.end()) + 1 or len(cau) + 1) - 1]
                    ra.append((khoa, ma, any(v < m.start() for v in dn) or bool(_DO_NHAY_RE.search(ve)), cau.strip()))
    return ra


def _ghep_cach_gop(dau: Set[str], nen: Optional[str] = None) -> Tuple[Optional[str], bool]:
    """(giá trị `cach_gop` | None, mơ hồ?) từ các dấu của một lời khai. `nen`: cách của phân tích chính — lời khai độ
    nhạy chỉ nêu phần nó ĐỔI («τ² theo DerSimonian–Laird» trên nền REML + Hartung–Knapp ⇒ DerSimonian–Laird +
    Hartung–Knapp). Trọng số nghịch đảo phương sai đi được với cả hai cách ước lượng τ² nên đứng cạnh chúng không
    thêm gì."""
    if "~reml" in dau and "~dl" in dau or "mantel_haenszel" in dau and dau & {"~reml", "~hk"}:
        return None, True
    if "mantel_haenszel" in dau:
        return "mantel_haenszel", False
    nen_ngau_nhien = nen in ("reml", "reml_hk", "dl_hk")
    if not dau & {"~reml", "~hk"} and not (nen_ngau_nhien and "~dl" in dau):
        return ("nghich_dao" if "nghich_dao" in dau and not nen_ngau_nhien else None), False
    reml = "~reml" in dau or ("~dl" not in dau and nen in CACH_GOP_REML)
    hk = "~hk" in dau or nen in ("reml_hk", "dl_hk")
    return {(True, True): "reml_hk", (True, False): "reml", (False, True): "dl_hk", (False, False): "nghich_dao"}[
        (reml, hk)], False


def cach_tinh_sap(sap4: str, sap5: str = "", sap9: str = "") -> Dict[str, Any]:
    """Cách tính SAP ĐỊNH TRƯỚC cho hai bộ máy có lựa chọn — bộ đọc DUY NHẤT (G6 không dò chữ SAP):

      chinh    {trung_thoi_diem · cox_nhieu_nhanh · cach_gop: giá trị | None} của phân tích chính (§4, §5)
      do_nhay  {khoá: [giá trị…]} khai cho phân tích độ nhạy (§9, hoặc câu «độ nhạy» của §4/§5)
      mo_ho    khoá mà §4/§5 khai HAI cách trái nhau cho phân tích chính ⇒ chay_sap_g6 chặn (không tự chọn bên nào)

    None = SAP không khai ⇒ bộ máy dùng mặc định (Efron · nghịch đảo phương sai). «Mantel–Haenszel» chỉ có tác dụng với
    phân tích gộp (nơi tiêu thụ chỉ áp cho loai_dac_thu «gop»): kiểm định Mantel–Haenszel phân tầng của thử nghiệm không
    đổi gì. SAP khai cả Mantel–Haenszel lẫn nghịch đảo phương sai KHÔNG phải trái nhau: kiểu RevMan gộp cố định bằng
    Mantel–Haenszel rồi gộp ngẫu nhiên bằng nghịch đảo phương sai với τ² tính quanh ước lượng Mantel–Haenszel.

    24/12/2026: REML và Hartung–Knapp của phân tích gộp (`_ghep_cach_gop`). SAP nêu cả REML lẫn DerSimonian–Laird cho
    phân tích chính («REML hoặc DerSimonian–Laird») là chưa định trước ⇒ mơ hồ. Lời khai độ nhạy ghép theo TỪNG CÂU; câu
    so hai cách («DerSimonian–Laird so với REML») đòi cách KHÁC phân tích chính."""
    khai = [(k, v, dn, c) for van in (sap4, sap5) for k, v, dn, c in _khai_cach_tinh(van)]
    khai += [(k, v, True, c) for k, v, _dn, c in _khai_cach_tinh(sap9)]
    if not _BOI_CANH_GOP_RE.search(unicodedata.normalize("NFC", f"{sap4}\n{sap5}").casefold()):
        khai = [x for x in khai if x[1] != "~reml"]
    chinh: Dict[str, Optional[str]] = {}
    mo_ho: List[str] = []
    for khoa in CACH_TINH:
        gia = {v for k, v, dn, _c in khai if k == khoa and not dn}
        if khoa == "cach_gop":
            chinh[khoa], roi = _ghep_cach_gop(gia)
        else:
            chinh[khoa], roi = (next(iter(gia)) if len(gia) == 1 else None), len(gia) > 1
        if roi:
            mo_ho.append(khoa)
    do_nhay = {khoa: sorted({v for k, v, dn, _c in khai if k == khoa and dn}) for khoa in CACH_TINH}
    cau_dn = {c: {v for k, v, dn, c2 in khai if k == "cach_gop" and dn and c2 == c}
              for k, _v, dn, c in khai if k == "cach_gop" and dn}
    trung_nen = "~reml" if chinh["cach_gop"] in CACH_GOP_REML else "~dl"
    gop_dn = {_ghep_cach_gop(dau - ({trung_nen} if {"~reml", "~dl"} <= dau else set()), chinh["cach_gop"])[0]
              for dau in cau_dn.values()} - {None}
    if "mantel_haenszel" in gop_dn and chinh["cach_gop"] != "mantel_haenszel":
        gop_dn -= {"nghich_dao"}
    do_nhay["cach_gop"] = sorted(gop_dn)
    return {"chinh": chinh, "do_nhay": do_nhay, "mo_ho": mo_ho}


_ALPHA_CHAT_RE = re.compile(r"\*\*Alpha \((one|two)-sided\):\*\*\s*([0-9]+(?:[.,][0-9]+)?)")
#: α trên CÙNG một dòng, cho phép ngoặc chú thích/dấu ** ở giữa («- **Alpha (two-sided):** 0.05»)
MAU_ALPHA = r"(?:alpha|α)[^0-9\n]{0,40}0[\.,](\d+)"


def alpha_sap(sap12: str) -> Dict[str, Any]:
    """{"alpha": float | None, "so_phia": 1 | 2 | None} của SAP §12 — dòng khuôn G4 «- **Alpha (one|two-sided):** x»
    đọc trước (có số phía); không có ⇒ mẫu α lỏng trên bản đã bóc nhãn chưa điền (không biết số phía)."""
    m = _ALPHA_CHAT_RE.search(sap12 or "")
    if m:
        return {"alpha": float(m.group(2).replace(",", ".")), "so_phia": 1 if m.group(1) == "one" else 2}
    m2 = re.search(MAU_ALPHA, bo_dau(bo_nhan_chua_dien(sap12 or "")))
    return {"alpha": float("0." + m2.group(1)) if m2 else None, "so_phia": None}


def doc_alpha(sap: str) -> Optional[float]:
    """α đã khoá ở SAP §12 (None nếu không đọc được hoặc còn ô trống) — nhận TOÀN VĂN SAP."""
    return alpha_sap(muc_than(sap, 12))["alpha"]


def doc_seed(sap10: str) -> Optional[str]:
    """Seed ĐÃ CHỐT trong SAP §10 (chuỗi số, tới 12 chữ số) — đọc trên bản đã bóc nhãn chưa điền."""
    m = re.search(r"set\.seed\((\d+)\)|(?:seed|hạt giống)\D{0,12}(\d{3,12})(?!\d)",
                  bo_nhan_chua_dien(sap10), re.IGNORECASE)
    return next(g for g in m.groups() if g) if m else None


def doc_phien_ban_r(sap10: str) -> Optional[str]:
    """Phiên bản R tối thiểu khai ở SAP §10 («R ≥ 4.3», «R 4.4.1», «R version 4.3.2»)."""
    m = re.search(r"(?<![A-Za-z])R\s*(?:≥|>=|phiên bản|version|v)?\s*(\d\.\d+(?:\.\d+)?)", bo_nhan_chua_dien(sap10))
    return m.group(1) if m else None


# ─────────────────────────── phân tích SAP mà đặc tả G6 phải phủ ───────────────────────────
_NHAN_PHAN_TICH = re.compile(r"phân tích|đặc tính đo lường|đáp ứng|nhóm nhỏ tiền định", re.I)
#: 31/12/2026: SAP §1 hỏi «Cách đưa biến cố cạnh tranh vào phân tích» và thống kê viên trả lời «không làm phân tích
#: nguy cơ cạnh tranh; nêu ở hạn chế». Câu đó không hứa phân tích nào. Bỏ vế «không làm …» ra mà phần còn lại vẫn hứa
#: (thêm Fine–Gray, báo số người gặp biến cố theo nhóm) thì vẫn là mục bắt buộc
_NHAN_CANH_TRANH = re.compile(r"biến cố cạnh tranh", re.I)
_KHONG_LAM_PHAN_TICH = re.compile(
    r"\bkhông\s+(?:làm|chạy|thực hiện|tiến hành|thêm)\s+(?:thêm\s+)?(?:phân tích|mô hình|hồi quy|fine)[^;.,]*?"
    r"(?=[;.,]|\b(?:mà|nhưng|chỉ)\b|$)", re.I)
_HUA_CANH_TRANH = re.compile(
    r"\bphân tích\b|\bbáo (?:cáo )?(?:riêng )?số|\bsố (?:người|ca|biến cố) gặp|fine\s*[-–—]?\s*gray|"
    r"theo nguyên nhân|aalen", re.I)
_BIEN_BANG_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`\s*={1,2}\s*'?([A-Za-z0-9_.-]+)'?")


def muc_sap_bat_buoc(sap_text: str) -> List[Tuple[str, str]]:
    """Phân tích SAP mà đặc tả G6 BẮT BUỘC phải phủ: gạch đầu dòng cấp 1 của §9; mục nhãn đậm là phân tích ở §1/§3/§5/§7
    (trừ mục ghi «KHÔNG CÓ», và — 11/12/2026, trọn vòng tổng quan phạm vi — mục có giá trị mở đầu bằng «Không áp dụng»:
    «Nhóm nhỏ tiền định: Không áp dụng — …» không hứa phân tích nào, trước đây G6 phải «chờ làm tay» một mục rỗng)."""
    ra: List[Tuple[str, str]] = []
    for m in _MUC_RE.finditer(unicodedata.normalize("NFC", sap_text or "")):
        so, than = m.group(1), m.group(3)
        for dong in than.splitlines():
            if not dong.startswith("- "):
                continue
            if so == "9":
                # 23/12/2026: gạch đầu dòng chỉ nêu MỐC nhận xét («… nhạy với giả định khi …», không nhãn đậm) là quy
                # ước trình bày của cả mục, không phải một phân tích
                if "**" not in dong and "nhạy với giả định khi" in dong.casefold():
                    continue
                ra.append((f"§{so}", dong.strip()))
            elif so in ("1", "3", "5", "7"):
                nhan = re.match(r"- \*\*(.+?)\*\*", dong)
                gia_tri = dong[nhan.end():].lstrip(" :").upper() if nhan else ""
                if nhan and _NHAN_CANH_TRANH.search(nhan.group(1)):
                    con_lai, khong_lam = _KHONG_LAM_PHAN_TICH.subn(" ", dong[nhan.end():].strip())
                    if khong_lam and not _HUA_CANH_TRANH.search(con_lai):
                        continue
                if nhan and _NHAN_PHAN_TICH.search(nhan.group(1)) and "KHÔNG CÓ" not in dong.upper() \
                        and not gia_tri.startswith("KHÔNG ÁP DỤNG"):
                    ra.append((f"§{so}", dong.strip()))
    return ra


def quan_the_chinh(sap_text: str) -> Optional[Tuple[str, str]]:
    """(biến, giá trị) SAP §1 dùng khoanh «Quần thể chính» (vd «mọi hồ sơ có `du_tieu_chuan` = 1»); không có ⇒ None."""
    for m in _MUC_RE.finditer(unicodedata.normalize("NFC", sap_text or "")):
        if m.group(1) != "1":
            continue
        for dong in m.group(3).splitlines():
            if "quần thể chính" in dong.casefold():
                k = _BIEN_BANG_RE.search(dong)
                if k:
                    return k.group(1), k.group(2)
    return None


#: từ phủ định + ranh giới mệnh đề — nhận một cụm nằm trong câu PHỦ ĐỊNH (dùng chung với chay_sap_g6)
TU_PHU_DINH = re.compile(r"(?<!\w)(?:không|chưa|chẳng|loại bỏ|bỏ|thay vì)(?!\w)")
#: ranh giới mệnh đề — dấu câu, gạch dài, và (05/12/2026) mũi tên hệ quả «⇒ → =>» + «thì»: từ phủ định ở vế ĐIỀU KIỆN
#: («phương sai không đều ⇒ HC3», «nếu không đạt thì dùng …») không phủ định vế XỬ LÝ
RANH_GIOI_MENH_DE = re.compile(r"[.;:!?\n,()]|—|–|⇒|→|=>|(?<!\w)thì(?!\w)")
CUA_SO_PHU_DINH = 50  # ký tự trước cụm được xét (đủ cho «Không áp hiệu chỉnh …», không với sang mệnh đề khác)


def bi_phu_dinh(van_ban_cf: str, vi_tri: int) -> bool:
    """Cụm bắt đầu ở `vi_tri` (trong văn bản đã casefold) đứng sau một từ phủ định của CÙNG mệnh đề."""
    truoc = van_ban_cf[max(0, vi_tri - CUA_SO_PHU_DINH):vi_tri]
    ranh = list(RANH_GIOI_MENH_DE.finditer(truoc))
    if ranh:
        truoc = truoc[ranh[-1].end():]
    return bool(TU_PHU_DINH.search(truoc))


_TU_PHAN_TICH_PHU = re.compile(r"(?<!\w)(?:báo thêm|trình bày thêm|tính thêm|ước lượng thêm|kèm thêm|chạy thêm|làm thêm"
                               r"|thông tin phụ|phân tích phụ|phân tích bổ sung)(?!\w)")


def menh_de_phan_tich_phu(sap_text: str) -> List[Tuple[str, str]]:
    """Mệnh đề SAP hứa một phân tích PHỤ viết liền trong câu (ngoài §9 — §9 đã đòi phủ cả gạch đầu dòng).

    Bỏ qua: dấu hiệu bị phủ định («không báo thêm …»), dòng bảng, tiêu đề, khối mã, trích dẫn."""
    ra: List[Tuple[str, str]] = []
    for m in _MUC_RE.finditer(unicodedata.normalize("NFC", sap_text or "")):
        so, than = m.group(1), m.group(3)
        if so == "9":
            continue
        for dong in than.splitlines():
            s = dong.strip()
            if not s or s.startswith(("|", "#", "```", ">")):
                continue
            for menh_de in re.split(r"(?<=[.;])\s+", s):
                cf = menh_de.casefold()
                if any(not bi_phu_dinh(cf, k.start()) for k in _TU_PHAN_TICH_PHU.finditer(cf)):
                    ra.append((f"§{so}", menh_de.strip()))
    return ra


# ─────────────────────────── các trường có kiểu ───────────────────────────
_NHAN_RE = re.compile(r"\*\*([^*\n]+?):\*\*[ \t]*([^\n]*)")
_NHAN_GACH_RE = re.compile(r"^-\s*\*\*([^*\n]+?):\*\*\s*(.*?)\s*$")
#: nhãn §9 của SAP định tính (độ tin cậy — trustworthiness) — không phải phân tích độ nhạy
NHAN_TIN_CAY = ("Credibility", "Transferability", "Dependability", "Confirmability")


def _dong_muc(than: str) -> List[str]:
    return [d.rstrip() for d in (than or "").splitlines() if d.strip() and not re.fullmatch(r"-{3,}", d.strip())]


def _nhan_muc(dong: Sequence[str]) -> Dict[str, str]:
    ra: Dict[str, str] = {}
    for d in dong:
        for m in _NHAN_RE.finditer(d):
            ra.setdefault(m.group(1).strip(), m.group(2).rstrip())
    return ra


def _sach(x: str) -> str:
    """Bỏ chú thích «*(…)*», dấu mã «`…`», dấu đậm và dấu chấm cuối — chữ dùng trong văn bản."""
    x = GHI_CHU_DIEN_SAN_RE.sub("", x or "")
    x = re.sub(r"\s*\*\([^)]*\)\*", "", x)
    x = re.sub(r"`([^`]*)`", r"\1", x)
    x = x.replace("**", "")
    return x.strip().rstrip(".").strip()


def _so_thuc(x: str) -> Optional[float]:
    m = re.search(r"-?\d+(?:[.,]\d+)?", x or "")
    return float(m.group(0).replace(",", ".")) if m else None


def _gia_tri(nhan: Dict[str, str], ten: str) -> str:
    """Giá trị đã điền của nhãn (bỏ chú thích điền sẵn); còn ô trống ⇒ chuỗi rỗng."""
    v = GHI_CHU_DIEN_SAN_RE.sub("", nhan.get(ten, "")).strip()
    return v if co_noi_dung(v) else ""


def _gia_tri_bat_dau(nhan: Dict[str, str], tien_to: str) -> str:
    k = next((k for k in nhan if k.startswith(tien_to)), None)
    return _gia_tri(nhan, k) if k else ""


def _thiet_ke(out_dir: Optional[Path], sap: str) -> Dict[str, Any]:
    mo_ta = None
    m = next((x for x in _PHAN_RE.finditer(sap) if x.group(1) == "1"), None)
    if m:
        k = re.search(r"^\|\s*Thiết kế\s*\|\s*([^|\n]*?)\s*\|", m.group(2), re.M)
        mo_ta = k.group(1) if k and co_noi_dung(k.group(1)) else None
    ma = None
    if out_dir is not None:
        try:
            import gate_contract as GC  # noqa: PLC0415 — import lười, tránh vòng import

            ma = GC.resolve_design_code(Path(out_dir), default="")[0] or None
        except Exception:  # noqa: BLE001 — không giải được mã thiết kế ⇒ ghi None, không đoán
            ma = None
    return {"ma": ma, "mo_ta": mo_ta}


_LIEN_KET = {"poisson": "log", "nhi_thuc_am": "log", "logistic": "logit", "logistic_dk": "logit",
             "ordinal": "logit_tich_luy", "linear": "dong_nhat"}


#: đơn vị đo của phơi nhiễm liên tục («mỗi 1 SD», «mỗi 10 năm», «mỗi 5 kg/m²», «mỗi 15 phút») — chỉ nhận đơn vị đo
#: lường, không nhận đếm thủ tục («mỗi 5 bản gỡ băng» của SAP định tính)
_DON_VI_DO = r"SD|ĐLC|độ lệch chuẩn|năm|tuổi|tháng|tuần|ngày|giờ|phút|mmHg|mmol/L|mg/dL|kg/m²|kg/m2|kg|cm|%|điểm"


def _don_vi_phoi_nhiem(*doan: str) -> Optional[str]:
    """Đơn vị phơi nhiễm liên tục SAP khai — đọc đầu tiên thấy (§4 trước §5)."""
    for t in doan:
        m = re.search(rf"(?:mỗi|trên mỗi|per)\s+(\d+(?:[.,]\d+)?\s*(?:{_DON_VI_DO}))(?![\w/])", t or "", re.I)
        if m:
            return m.group(1).strip()
    return None


def _du_lieu_thieu(nhan6: Dict[str, str], than6: str) -> Dict[str, Any]:
    cl = next((k for k in nhan6 if k.startswith("Chiến lược")), None)
    chien_luoc = _gia_tri(nhan6, cl) if cl else ""
    bd = bo_dau_d(chien_luoc)
    co_mi = bool(re.search(r"multiple\s+imputation|\bmi\b|\bmice\b|gan\s+da\s+tri", bd))
    co_cc = bool(re.search(r"complete[\s-]*case|ca\s+day\s+du|phan\s+tich\s+hoan\s+chinh", bd))
    cc_chinh = bool(re.search(r"(?:phan\s+tich\s+)?chinh\s+(?:la\s+)?complete[\s-]*case"
                              r"|complete[\s-]*case\s*\(?\s*chinh", bd))
    mi_chinh = bool(re.search(r"(?:phan\s+tich\s+)?chinh\s+(?:la\s+)?(?:mi\b|mice|gan\s+da\s+tri)", bd))
    if cc_chinh:
        phuong_phap, chinh = ("complete_case", "complete_case")
    elif mi_chinh or (co_mi and not co_cc):
        phuong_phap, chinh = ("mi", "mi")
    elif co_mi:
        phuong_phap, chinh = ("mi", None)
    elif co_cc:
        phuong_phap, chinh = ("complete_case", "complete_case")
    else:
        phuong_phap, chinh = ((None, None) if not chien_luoc else ("khac", None))
    m = re.search(r"\bm\s*(=|≥|>=)\s*(\d+)", chien_luoc)
    return {"chien_luoc": _sach(chien_luoc) or None, "phuong_phap": phuong_phap,
            "m": int(m.group(2)) if m else None, "m_toi_thieu": bool(m and m.group(1) != "="),
            "phan_tich_chinh": chinh,
            "complete_case_song_song": bool(re.search(r"complete\s*case", bo_dau(than6)))}


def _do_nhay(dong9: Sequence[str]) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    for d in dong9:
        if not d.startswith("- "):
            continue
        m = re.match(r"-\s+\*\*([^*\n]+?):\*\*", d)
        if m and m.group(1).strip() in NHAN_TIN_CAY:
            continue
        mo_ta = d[2:].strip()
        bd = bo_dau(mo_ta)
        loai = ("complete_case" if re.search(r"complete[\s-]*case", bd) else
                "thay_bien" if re.search(r"dinh\s+nghia\s+thay\s+the|thay\s+`", bd + mo_ta.lower()) else
                "loai_tru" if re.search(r"^(?:\*\*)?loai\b|\bchi\s+(?:nguoi|tren)", bd) else
                "mo_hinh_khac" if re.search(r"mo\s+hinh|hieu\s+ung\s+co\s+dinh|hoi\s+quy", bd) else "khac")
        ra.append({"ma": f"DN{len(ra) + 1}", "mo_ta": mo_ta, "da_dien": co_noi_dung(mo_ta),
                   "tham_so": {"loai": loai, "bien": list(dict.fromkeys(re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`",
                                                                                      mo_ta)))}})
    return ra


def _nhom_con(nhan7: Dict[str, str]) -> List[Dict[str, Any]]:
    k = next((x for x in nhan7 if x.startswith("Nhóm nhỏ tiền định")), None)
    v = _gia_tri(nhan7, k) if k else ""
    if not v or "KHÔNG CÓ" in v.upper():
        return []
    v = re.sub(r"\s*—\s*ghi trước khi xem dữ liệu\s*$", "", v)
    phan = [re.sub(r"^\(\d+\)\s*", "", x).strip() for x in re.split(r";\s*", v) if x.strip()]
    return [{"ma": f"NC{i}", "mo_ta": _sach(x),
             "tham_so": {"bien": list(dict.fromkeys(re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", x)))}}
            for i, x in enumerate(phan, 1)]


def _thay_doi_sau_khoa(sap: str) -> List[List[str]]:
    """Các dòng bảng PHẦN 4 (thay đổi sau khi khoá) — ô thô, bỏ dòng kẻ."""
    m = next((x for x in _PHAN_RE.finditer(sap) if x.group(1) == "4"), None)
    ra: List[List[str]] = []
    for d in (m.group(2).splitlines() if m else []):
        if not d.strip().startswith("|"):
            continue
        o = [c.strip() for c in d.strip().strip("|").split("|")]
        if all(set(c) <= {"-", ":", " "} for c in o):
            continue
        ra.append(o)
    return ra


# ─────────────────────────── v2: bộ cắt mục giữ đúng ngữ nghĩa cũ của từng bộ chấm ───────────────────────────
# 24/11/2026 (bác sĩ duyệt mở rộng hợp đồng): g4_quality_gate, g6_quality_gate, nhat_quan_xuyen_cong, gate_contract và
# quyet_dinh_da_chot từng tự cắt mục/dò chữ SAP bằng bộ cắt riêng. Các bộ cắt dưới đây là bản chuyển NGUYÊN NGỮ NGHĨA
# về đây (tên cũ ở mô-đun cũ là bí danh) — các «lưới không-yếu-hơn» của từng cổng giữ nguyên.
def than_muc_g4(text: str, section_num: str) -> str:
    """Thân mục §N kể cả dòng tiêu đề — tới tiêu đề §-kế-tiếp hoặc «## PHẦN» (bộ cắt của g4_quality_gate; ranh giới từ
    sau số chặn «§1» khớp nhầm «§12»)."""
    lines = (text or "").splitlines()
    mau = rf"^#{{2,3}}\s+{re.escape(section_num)}\b"
    start = next((i for i, line in enumerate(lines) if re.match(mau, line)), None)
    if start is None:
        return ""
    end = next((j for j in range(start + 1, len(lines))
                if re.match(r"^#{2,3}\s+§\d", lines[j]) or re.match(r"^##\s+PHẦN", lines[j])), len(lines))
    return "\n".join(lines[start:end])


def than_phan(text: str, so_phan: str) -> str:
    """Thân «## PHẦN <so_phan>» tới «## PHẦN» kế tiếp (hoặc hết tệp) — "" nếu không có."""
    lines = (text or "").splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(rf"^##\s+PHẦN\s+{re.escape(so_phan)}\b", line)), None)
    if start is None:
        return ""
    end = next((j for j in range(start + 1, len(lines)) if re.match(r"^##\s+PHẦN\b", lines[j])), len(lines))
    return "\n".join(lines[start:end])


def muc_g6(sap: str, so: int, chat: bool = False) -> str:
    """Nguyên văn §N (kể cả tiêu đề) tới «### §» kế tiếp; `chat=True` dừng thêm ở «## …» hoặc «---» (§12 của SAP không
    phải RCT là mục cuối — bản cũ kéo tới hết tệp, đọc nhầm α của hộp chứng chỉ khoá). Bộ cắt của g6_quality_gate."""
    ranh_gioi = r"###\s*§|^##(?!#)\s|^-{3,}\s*$|\Z" if chat else r"###\s*§|\Z"
    m = re.search(rf"###\s*§{so}\b.*?(?={ranh_gioi})", sap or "", re.S | re.M)
    return m.group(0) if m else ""


def dong_con_trong(dong_list: Sequence[str], them: Tuple[str, ...] = ()) -> List[str]:
    """Các dòng (rút gọn) còn ô trống theo MỌI họ của hợp đồng ô trống chung."""
    return [re.sub(r"\s+", " ", d.strip())[:160] for d in dong_list if PC.co_o_trong(d, PC.TAT_CA_HO, them)]


KHONG_AP_DUNG_RE = re.compile(r"không\s+áp\s+dụng|not\s+applicable", re.IGNORECASE)


# ─────────────────────────── v2: số liệu đã ký (§12 + N ở §1 và chứng chỉ khoá) ───────────────────────────
#: một số thập phân viết dấu chấm HOẶC dấu phẩy (không nuốt dấu phẩy ngắt câu «0,05, độ tin cậy»)
SO_KY = r"(\d+(?:[.,]\d+)?)"
#: một số NGUYÊN đã ký: có nhóm nghìn kiểu Việt («25.462» — SAP từ 23/11/2026) hoặc không («25462» — SAP ký trước)
NGUYEN_KY = r"(\d{1,3}(?:\.\d{3})+(?!\d)|\d+)"


def so_thuc_ky(chuoi: str) -> float:
    """Số thập phân đã ký — dấu chấm (SAP ký trước 23/11/2026) hoặc dấu phẩy (quy ước tiếng Việt, chốt Q4)."""
    return float(chuoi.replace(",", "."))


def so_nguyen_ky(chuoi: str) -> int:
    """Số nguyên đã ký, bỏ dấu chấm nhóm nghìn."""
    return int(chuoi.replace(".", ""))


MAU_SO_MUC12: Tuple[Tuple[str, str, Any], ...] = (
    ("alpha", r"\*\*Alpha \([^)]*\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("power_pct", r"\*\*Power:\*\*\s*(\d+)%", int),
    ("n", r"\*\*Cỡ mẫu:\*\*\s*N\s*=\s*" + NGUYEN_KY, so_nguyen_ky),
    ("hypothesis_type", r"\*\*Loại giả thuyết:\*\*\s*(\S+)", str),
    ("margin", r"\*\*Biên \(margin, Δ\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("sd", r"\*\*Độ lệch chuẩn \(SD\) kết cục:\*\*\s*" + SO_KY, so_thuc_ky),
    # VÁ 04/10/2026 (soát từng cổng, G4-06/G4-08): tham số QUYẾT ĐỊNH N mà SAP ký từng không ghi (sai số d của thiết
    # kế theo độ chính xác, p0, bỏ cuộc, chiều kết cục NI, cụm, chẩn đoán, FPC) — nay in ở §12 và đối chiếu G3.
    ("precision", r"\*\*Sai số tuyệt đối cho phép \(d\):\*\*\s*±?\s*" + SO_KY, so_thuc_ky),
    ("p_uoc_luong", r"\*\*Tỷ lệ ước lượng \(p\):\*\*\s*" + SO_KY, so_thuc_ky),
    # 24/12/2026: bệnh–chứng gọi p0 là tỷ lệ phơi nhiễm; SAP ký trước đó mang nhãn cũ nên nhận cả hai
    ("p0", r"\*\*Tỷ lệ (?:biến cố nhóm chứng|phơi nhiễm ở [^*():]{4,40}) \(p0\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("p_event", r"\*\*Tỷ lệ biến cố \(log-rank, p_event\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("dropout", r"\*\*Tỷ lệ bỏ cuộc dự kiến:\*\*\s*" + SO_KY, so_thuc_ky),
    ("outcome_direction", r"\*\*Chiều kết cục:\*\*\s*(higher_better|lower_better)", str),
    ("design_effect", r"\*\*Hiệu ứng thiết kế \(DE\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("icc", r"\*\*ICC:\*\*\s*" + SO_KY, so_thuc_ky),
    ("cluster_size", r"\*\*Cỡ cụm trung bình \(m\):\*\*\s*" + SO_KY, so_thuc_ky),
    ("n_clusters", r"\*\*Số cụm:\*\*\s*" + NGUYEN_KY, so_nguyen_ky),
    ("n_benh", r"\*\*Số ca bệnh cần:\*\*\s*" + NGUYEN_KY, so_nguyen_ky),
    ("n_khong_benh", r"\*\*Số ca không bệnh cần:\*\*\s*" + NGUYEN_KY, so_nguyen_ky),
    ("prevalence", r"\*\*Tỷ lệ hiện mắc dự kiến:\*\*\s*" + SO_KY, so_thuc_ky),
    ("population_n", r"\*\*Quần thể hữu hạn \(FPC\):\*\*\s*N\s*=\s*" + NGUYEN_KY, so_nguyen_ky),
)


def doc_so_lieu_ky(text: str) -> Dict[str, Any]:
    """Số liệu đã KÝ: §12 (α/power/N/effect/giả thuyết/biên/SD + tham số quyết định N), N ở §1 (`n_muc1`) và ở chứng
    chỉ khoá PHẦN 5 (`n_chung_chi`); `alpha_khong_ap_dung`/`power_khong_ap_dung` = SAP khai tường minh «KHÔNG ÁP DỤNG».
    Bộ đọc của g4_quality_gate.parse_signed_numbers (chuyển về đây 24/11/2026). Đọc cả hai quy ước số: SAP ký trước
    23/11/2026 (dấu chấm thập phân, N không nhóm nghìn) và SAP sinh từ ngày đó (dấu phẩy, N từ 5 chữ số nhóm nghìn)."""
    text = bo_dong_bam(text or "")
    section = than_muc_g4(text, "§12")
    result: Dict[str, Any] = {"found": bool(section), "effect_type": None, "effect_val": None,
                              "alpha_khong_ap_dung": False, "power_khong_ap_dung": False}
    result.update({khoa: None for khoa, _mau, _kieu in MAU_SO_MUC12})
    if section:
        for khoa, mau, kieu in MAU_SO_MUC12:
            m = re.search(mau, section)
            if m:
                result[khoa] = kieu(m.group(1))
        m = re.search(r"\*\*Effect size dự kiến:\*\*\s*(\S+)\s*=\s*" + SO_KY, section)
        if m:
            result["effect_type"] = m.group(1)
            result["effect_val"] = so_thuc_ky(m.group(2))
        result["alpha_khong_ap_dung"] = bool(re.search(r"\*\*Alpha[^*\n]*:\*\*\s*KHÔNG ÁP DỤNG", section))
        result["power_khong_ap_dung"] = bool(re.search(r"\*\*Power:\*\*\s*KHÔNG ÁP DỤNG", section))
    m1 = re.search(r"\*\*Cỡ mẫu cuối:\*\*\s*N\s*=\s*" + NGUYEN_KY, than_muc_g4(text, "§1"))
    result["n_muc1"] = so_nguyen_ky(m1.group(1)) if m1 else None
    m5 = re.search(r"Cỡ mẫu\s*:\s*N\s*=\s*" + NGUYEN_KY, than_phan(text, "5"))
    result["n_chung_chi"] = so_nguyen_ky(m5.group(1)) if m5 else None
    return result


# ─────────────────────────── v2: kết cục (§2) ───────────────────────────
def ket_cuc_chinh_bien(sap2: str) -> Optional[str]:
    """Tên biến kết cục CHÍNH trong SAP §2 (chữ thường) — None nếu không rút được (bộ đọc của g6_quality_gate).

    Dòng có NHÃN «Kết cục chính»/«Primary outcome» đứng đầu (không phải «phụ»/«secondary») và tối đa hai dòng NỐI TIẾP
    (dừng ở dòng trống, tiêu đề, gạch đầu dòng khác cùng/nông hơn): ưu tiên tên trong backtick, rồi tên trong ngoặc
    đơn («(biến SHLNBChung_TrucTiep)»), rồi định danh snake_case/CamelCase."""
    dong = (sap2 or "").splitlines()
    for i, d in enumerate(dong):
        bd = bo_dau(d)
        if not re.match(r"\s*(?:\|\s*)?(?:[-*•]\s*)?(?:\*\*)?\s*(?:ket\s*cuc\s*chinh|primary\s*outcome)", bd) or \
                re.search(r"\bphu\b|secondary", bd):
            continue
        thut = len(d) - len(d.lstrip())
        tiep = []
        for k in dong[i + 1:i + 3]:
            if not k.strip() or k.lstrip().startswith("#") or (
                    re.match(r"\s*(?:[-*•]|\d+[.)])\s", k) and len(k) - len(k.lstrip()) <= thut):
                break
            tiep.append(k)
        for khoi in (d, *tiep):
            for mau in (r"`([A-Za-z][A-Za-z0-9_]{1,})`",
                        r"\(\s*(?:biến|bien|variable)?\s*:?\s*([A-Za-z][A-Za-z0-9_]{2,})\s*[,)]",
                        r"\b([a-z][a-z0-9]*_[a-z0-9_]+)\b",
                        r"\b([A-Z][a-z0-9]+[A-Z][A-Za-z0-9_]*)\b"):
                m = re.search(mau, khoi)
                if m:
                    return m.group(1).lower()
    return None


def ket_cuc_phu_bien(sap2: str) -> List[str]:
    """Tên biến kết cục PHỤ (backtick) ở các dòng «Kết cục phụ»/«Secondary» của SAP §2 — giữ thứ tự, bỏ trùng."""
    ra: List[str] = []
    for d in (sap2 or "").splitlines():
        if re.search(r"ket\s*cuc\s*phu|secondary", bo_dau(d)):
            for t in re.findall(r"`([A-Za-z][A-Za-z0-9_]{2,})`", d):
                if t.lower() not in ra:
                    ra.append(t.lower())
    return ra


def ten_ket_cuc_trong_muc_2(sap2: str) -> List[str]:
    """Mọi tên kết cục (chính/phụ) ở §2 — backtick hoặc chữ đậm trên dòng nhắc chính/phụ (đã bỏ dấu)."""
    ten: set = set()
    for d in bo_dau(sap2 or "").splitlines():
        if any(k in d for k in ("chinh", "phu", "primary", "secondary")):
            ten.update(re.findall(r"`([a-z0-9_]{3,})`|\*\*([a-z0-9_ ]{4,30})\*\*", d))
    return sorted({next(x for x in t if x).strip() for t in ten if any(t)})


def ket_cuc_chinh_dong(text: str) -> str:
    """Nguyên văn sau «**Kết cục chính[ (MTk)]:**» ở §2 (nhận cả nhãn mục tiêu trong ngoặc)."""
    m = re.search(r"\*\*Kết cục chính(?:\s*\([^)]*\))?:\*\*\s*(.+)", than_muc_g4(text, "§2"))
    return m.group(1).strip() if m else ""


def ten_ket_cuc_chinh(text: str) -> str:
    """Phần TÊN kết cục chính ở §2 — bỏ chú thích điền sẵn và đuôi máy điền («; đo bằng …; thời điểm: … — biến `x`»)."""
    kc = GHI_CHU_DIEN_SAN_RE.sub("", ket_cuc_chinh_dong(text)).strip()
    kc = re.sub(r"[\s.,;—–-]+[Bb]iến\s+`[^`]+`\s*$", "", kc)
    return re.split(r";\s+(?:đo bằng|thời điểm:)\s", kc, maxsplit=1)[0].strip()


KHOANG_TG_RE = re.compile(r"(?<![/\-\d])(\d+(?:[.,]\d+)?)\s*(ngày|tuần|tháng|năm|giờ|phút)\b", re.IGNORECASE)
NGAY_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?!\d)")


def moc_thoi_gian(chu: str) -> Tuple[frozenset, frozenset]:
    """(khoảng thời gian «12 tháng», mốc ngày «01/01», «31/12», «2026») trong một mô tả thời điểm đo."""
    t = unicodedata.normalize("NFC", str(chu or "")).lower()
    khoang = frozenset(f"{so.replace(',', '.')} {dv}" for so, dv in KHOANG_TG_RE.findall(t))
    ngay = set()
    for d, m, y in NGAY_RE.findall(t):
        if 1 <= int(d) <= 31 and 1 <= int(m) <= 12:
            ngay.add(f"{int(d):02d}/{int(m):02d}")
            if y:
                ngay.add(y)
    return khoang, frozenset(ngay)


def thoi_diem_ket_cuc(text: str) -> Tuple[str, bool]:
    """(mô tả thời điểm đo kết cục chính trong §2, §2 có dòng kết cục chính?)."""
    m = re.search(r"\*\*Thời điểm đo[^*]*:\*\*\s*(.+)", than_muc_g4(text, "§2"))
    if m:
        return m.group(1).strip(), True
    kc = ket_cuc_chinh_dong(text)
    m = re.search(r"thời điểm:\s*([^;]+)", kc, re.IGNORECASE)
    if m:
        return m.group(1).strip(), True
    k, n = moc_thoi_gian(kc)
    return (kc if (k or n) else ""), bool(kc)


# ─────────────────────────── v2: seed (§10) và α (§12) với trạng thái điền ───────────────────────────
def _seed_sap(sap: str) -> Dict[str, Any]:
    sap10 = muc_g6(sap, 10)
    cu = re.search(r"set\.seed\((\d+)\)|seed\D{0,12}(\d{3,12})(?!\d)", sap10)
    dong = [d for d in sap10.splitlines() if re.search(r"seed|hạt giống", d, re.IGNORECASE)]
    return {"gia_tri": doc_seed(sap10), "tho": next((g for g in cu.groups() if g), None) if cu else None,
            "dong_con_trong": dong_con_trong(dong, ("[CẦN",)),
            "khong_ap_dung": any(KHONG_AP_DUNG_RE.search(d) for d in dong), "muc_con_can": "[CẦN" in sap10}


def _alpha_trang_thai(sap: str) -> Dict[str, Any]:
    hep, rong = muc_g6(sap, 12, chat=True), muc_g6(sap, 12)
    a_hep = re.search(MAU_ALPHA, bo_dau(bo_nhan_chua_dien(hep)))
    a_rong = re.search(MAU_ALPHA, bo_dau(rong))
    dong = [d for d in hep.splitlines() if re.search(r"alpha|α", bo_dau(d))]
    return {"chu_so": a_hep.group(1) if a_hep else None, "chu_so_rong": a_rong.group(1) if a_rong else None,
            "dong_con_trong": dong_con_trong(dong), "khong_ap_dung": any(KHONG_AP_DUNG_RE.search(d) for d in dong),
            "can_hep": "[can" in bo_dau(hep), "can_rong": "[can" in bo_dau(rong)}


# ─────────────────────────── v2: khai báo mô hình (gate_contract) và trọng số (g6_trong_so_survey) ───────────────
MAU_THU_BAC = re.compile(r"proportional\s+odds|logistic\s+th[ưứ]\s*t[ựụ]|h[ồo]i\s+quy\s+th[ưứ]\s+b[ậa]c|"
                         r"ordinal\s+logistic", re.I)
#: phương pháp chính là ƯỚC LƯỢNG TỶ LỆ (đề tài MÔ TẢ theo độ chính xác) — chỉ đọc dòng «Phương pháp» của §4
PHUONG_PHAP_TY_LE_RE = re.compile(r"ư[ớo]c\s+l[ưượ]+ng\s+t[ỷỉy]\s+l[ệe]|wilson|t[ỷỉy]\s+l[ệe]\s+hi[ệe]n\s+m[ắa]c|"
                                  r"\bprevalence\b|\bproportion\s+estimat", re.I)


def phuong_phap_la_ty_le(dong_phuong_phap: str) -> bool:
    """Dòng «Phương pháp» khai ước lượng tỷ lệ (Wilson/tỷ lệ hiện mắc) và KHÔNG khai mô hình hồi quy làm phân tích
    chính."""
    t = str(dong_phuong_phap or "")
    return bool(PHUONG_PHAP_TY_LE_RE.search(t)) and not re.search(r"h[ồo]i\s+quy|regression|logistic|poisson|cox",
                                                                    t, re.I)


def goi_post_stratify(sap: str) -> bool:
    """SAP §4 có GỌI `postStratify(` — điều kiện DUY NHẤT để đòi trọng số hậu phân tầng (bộ sinh G6 và G6-AUTO-11)."""
    return bool(re.search(r"postStratify\s*\(", muc_g6(sap, 4)))


def _khai_bao(sap: str) -> Dict[str, Any]:
    m4 = re.search(r"^#{2,4}\s*§\s*4\b[^\n]*\n(.*?)(?=^#{2,4}\s*§\s*\d|^#{1,2}\s|\Z)", sap, re.M | re.S)
    pp = re.search(r"\*\*Phương pháp:\*\*\s*([^\n]+)", m4.group(1)) if m4 else None
    return {"thu_bac": bool(MAU_THU_BAC.search(sap)), "ty_le": bool(pp) and phuong_phap_la_ty_le(pp.group(1)),
            "post_stratify": goi_post_stratify(sap)}


# ─────────────────────────── v2: dòng khai và điều SAP nhắc tới (nhat_quan_xuyen_cong) ───────────────────────────
DONG_CHUAN_BOLD = re.compile(r"^\*\*Chuẩn báo cáo(?: áp dụng)?:\*\*(.*)$", re.M)
DONG_CHUAN_BANG = re.compile(r"^\|\s*Chuẩn báo cáo(?: áp dụng)?\s*\|([^|\n]*)\|", re.M)
DONG_THIET_KE_BANG = re.compile(r"^\|\s*Thiết kế\s*\|([^|\n]*)\|", re.M)
PHIEN_BAN_TIEU_DE = re.compile(r"\*\*Phiên bản SAP:\*\*\s*([0-9]+(?:\.[0-9]+)*)")
DONG_LICH_SU = re.compile(r"^\|\s*([0-9]+(?:\.[0-9]+)*)\b[^|\n]*\|\s*\d{4}-\d{2}-\d{2}\s*\|", re.M)
PHIEN_BAN_BANG = re.compile(r"^\|\s*Phiên bản\s*\|\s*([0-9]+(?:\.[0-9]+)*)", re.M)
PHIEN_BAN_CHUNG_CHI = re.compile(r"^(║[^\n]*?SAP LOCK CERTIFICATE[^\n]*?PHIÊN BẢN\s+)([0-9]+(?:\.[0-9]+)*)", re.M)


def lech_phien_ban(sap: str) -> List[str]:
    """Bốn chỗ ghi số phiên bản SAP phải trùng nhau: dòng tiêu đề, bảng thông tin (PHẦN 1), dòng cuối bảng lịch sử
    (PHẦN 2), chứng chỉ khoá (PHẦN 5). [] ⇒ trùng, hoặc chỗ kia không ghi số.

    22/12/2026 (C1a, lỗi L6): SAP lên 1.6 ở ba chỗ đầu mà chứng chỉ — văn bản người ký đặt bút — còn in 1.4; không
    phép kiểm nào so chứng chỉ, nên người ký sẽ ký dưới sai số phiên bản."""
    vb = unicodedata.normalize("NFC", sap or "")
    goc = dong_dau(PHIEN_BAN_TIEU_DE, vb[:4000])
    if not goc:
        return []
    ls = DONG_LICH_SU.findall(vb)
    cc = PHIEN_BAN_CHUNG_CHI.search(vb)
    cho = (("bảng thông tin (PHẦN 1)", dong_dau(PHIEN_BAN_BANG, vb)),
           ("dòng cuối bảng lịch sử (PHẦN 2)", ls[-1] if ls else None),
           ("chứng chỉ khoá (PHẦN 5)", cc.group(2) if cc else None))
    return [f"{ten} ghi phiên bản {so}, tiêu đề SAP ghi {goc}" for ten, so in cho if so and so != goc]


def dong_bo_phien_ban_chung_chi(sap: str) -> str:
    """Số phiên bản ở chứng chỉ khoá lấy từ dòng tiêu đề SAP — chứng chỉ không tự giữ một số riêng."""
    goc = dong_dau(PHIEN_BAN_TIEU_DE, (sap or "")[:4000])
    return PHIEN_BAN_CHUNG_CHI.sub(lambda m: m.group(1) + goc, sap, count=1) if goc else sap


def dong_dau(rx: "re.Pattern[str]", van_ban: str) -> Optional[str]:
    """Giá trị của DÒNG khai đầu tiên khớp `rx` (nhóm 1, đã gọn) — đọc đúng dòng khai, không cả tệp."""
    m = rx.search(unicodedata.normalize("NFC", van_ban or ""))
    return m.group(1).strip() if m else None


#: kỹ thuật chọn mẫu ⇒ mẫu nhận diện trong văn bản; cụm «chọn mẫu <cách>»; phủ định; thuật lại tài liệu khác
KY_THUAT_CHON_MAU = {"toan_bo": r"toàn\s+bộ", "ngau_nhien_don": r"ngẫu\s+nhiên\s+đơn",
                     "he_thong": r"(?:chọn\s+mẫu|mẫu)\s+hệ\s+thống|systematic", "phan_tang": r"phân\s+tầng|stratif",
                     "cum": r"chùm|cụm|cluster", "lien_tiep": r"liên\s+tiếp|consecutive",
                     "chu_dich": r"chủ\s+đích|purposive", "thuan_tien": r"thuận\s+tiện|convenience"}
CUM_CHON_MAU = re.compile(r"chọn\s+mẫu\s+(ngẫu\s+nhiên\s+đơn|hệ\s+thống|phân\s+tầng|(?:theo\s+)?(?:chùm|cụm)|"
                          r"thuận\s+tiện|chủ\s+đích|toàn\s+bộ)", re.I)
PHU_DINH_CHON_MAU = re.compile(r"(không|thay\s+vì|tránh|chứ\s+không|thay\s+cho|loại\s+bỏ)[^.;\n]{0,25}$", re.I)
THUAT_LAI = re.compile(r"thuyết\s+minh|bản\s+(?:cũ|trước)|phiên\s+bản\s+trước|đề\s+cương\s+(?:cũ|trước)", re.I)
GIAI_TRINH_DOI = re.compile(r"cụ\s+thể\s+h(?:óa|oá|oa)|thay\s+(?:bằng|thế)|điều\s+chỉnh\s+thành", re.I)
GIAI_TRINH_LY_DO = re.compile(r"chặt\s+chẽ\s+hơn|lý\s+do|\bvì\b|bởi\s+vì|nhằm|để\s+(?:tránh|bảo\s+đảm|phủ|giảm)", re.I)


def da_giai_trinh(doan: str) -> bool:
    """Đoạn thuật lại có câu giải trình: «giải trình», hoặc CẢ động từ thay đổi lẫn lý do."""
    return bool(re.search(r"giải\s+trình", doan, re.I)
                or (GIAI_TRINH_DOI.search(doan) and GIAI_TRINH_LY_DO.search(doan)))


def ma_cum_chon_mau(t: str) -> str:
    t = unicodedata.normalize("NFC", t.lower())
    for ma, mau in (("ngau_nhien_don", "ngẫu nhiên đơn"), ("he_thong", "hệ thống"), ("phan_tang", "phân tầng"),
                    ("thuan_tien", "thuận tiện"), ("chu_dich", "chủ đích"), ("toan_bo", "toàn bộ")):
        if re.search(mau.replace(" ", r"\s+"), t):
            return ma
    return "cum"


def phan_tich_chon_mau(van_ban: str) -> Dict[str, Any]:
    """Văn bản nói gì về chọn mẫu: `nhac` {mã kỹ thuật: có nhắc?}; `cum` — mỗi cụm «chọn mẫu <cách>» kèm mã, bị phủ
    định, là câu thuật lại tài liệu khác, đoạn thuật lại đã giải trình. Dùng cho SAP (qua hợp đồng) và mọi văn bản khác
    nhat_quan_xuyen_cong so (chiến lược tuyển chọn G1, đề cương nộp)."""
    vb = unicodedata.normalize("NFC", van_ban or "")
    cum = []
    for mm in CUM_CHON_MAU.finditer(vb):
        dau_cau = max(vb.rfind(". ", 0, mm.start()), vb.rfind("\n", 0, mm.start())) + 1
        thuat_lai = bool(THUAT_LAI.search(vb[dau_cau:mm.start()]))
        giai_trinh = False
        if thuat_lai:
            dau_doan = vb.rfind("\n\n", 0, mm.start()) + 1
            cuoi_doan = vb.find("\n\n", mm.end())
            giai_trinh = da_giai_trinh(vb[dau_doan:cuoi_doan if cuoi_doan >= 0 else len(vb)])
        cum.append({"cum": mm.group(0), "ma": ma_cum_chon_mau(mm.group(1)),
                    "phu_dinh": bool(PHU_DINH_CHON_MAU.search(vb[max(0, mm.start() - 40):mm.start()])),
                    "thuat_lai": thuat_lai, "da_giai_trinh": giai_trinh})
    return {"nhac": {ma: bool(re.search(rx, vb, re.I)) for ma, rx in KY_THUAT_CHON_MAU.items()}, "cum": cum}


def doan_n_toi_thieu(van_ban: str) -> List[str]:
    """90 ký tự sau mỗi lần nhắc «N tối thiểu»/«cỡ mẫu tối thiểu»."""
    vb = van_ban or ""
    return [vb[x.end():x.end() + 90] for x in re.finditer(r"(?:\bN|cỡ\s+mẫu)\s+tối\s+thiểu", vb, re.I)]


def _nhac(sap: str) -> Dict[str, Any]:
    return {
        "muc_tieu": sorted({m.group(1) for m in re.finditer(r"(?:MT|Mục tiêu)\s*(\d+)\b", sap)}, key=int),
        "chon_mau_chum": bool(re.search(r"chọn mẫu (theo )?(chùm|cụm)", sap, re.I)),
        "de": [float(x.replace(",", ".")) for x in re.findall(r"\bDE\s*[:=]?\s*(1[.,]\d+)", sap)],
        "bien_sau_chum": sorted(set(re.findall(r"(?:chùm|cụm|cluster)\s*\(?\s*`([A-Za-z_][A-Za-z0-9_:]*)`", sap,
                                               re.I))),
        "n_toi_thieu": doan_n_toi_thieu(sap),
        "chon_mau": phan_tich_chon_mau(sap),
    }


def _dong_khai(sap: str) -> Dict[str, Any]:
    return {"chuan_bao_cao_tieu_de": dong_dau(DONG_CHUAN_BOLD, sap),
            "chuan_bao_cao_bang": dong_dau(DONG_CHUAN_BANG, sap),
            "thiet_ke_bang": dong_dau(DONG_THIET_KE_BANG, sap),
            "phien_ban_tieu_de": dong_dau(PHIEN_BAN_TIEU_DE, sap[:4000]),
            "phien_ban_lich_su": DONG_LICH_SU.findall(sap)}


def _ket_cuc_sap(sap: str) -> Dict[str, Any]:
    sap2 = muc_g6(sap, 2)
    tp, co = thoi_diem_ket_cuc(sap)
    return {"nguyen_van": ket_cuc_chinh_dong(sap) or None, "ten": ten_ket_cuc_chinh(sap) or None,
            "thoi_diem": tp or None, "co_dong_chinh": co, "bien_chinh": ket_cuc_chinh_bien(sap2),
            "bien_phu": ket_cuc_phu_bien(sap2), "ten_trong_muc_2": ten_ket_cuc_trong_muc_2(sap2)}


def _truong_v2(sap: str) -> Dict[str, Any]:
    """Các trường hợp đồng v2 (24/11/2026) — điều g4/g6_quality_gate, nhat_quan_xuyen_cong, gate_contract và
    quyet_dinh_da_chot từng tự dò chữ SAP."""
    return {"so_lieu_ky": doc_so_lieu_ky(sap), "ket_cuc_sap": _ket_cuc_sap(sap), "seed_sap": _seed_sap(sap),
            "alpha_sap": _alpha_trang_thai(sap), "khai_bao": _khai_bao(sap), "dong_khai": _dong_khai(sap),
            "nhac": _nhac(sap)}


def rut_noi_dung(sap_text: str, out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Nội dung hợp đồng rút từ văn bản SAP — hàm DUY NHẤT đọc chữ SAP cho G6/G7."""
    sap = unicodedata.normalize("NFC", bo_dong_bam(sap_text or ""))
    muc = cac_muc(sap)

    def than(so: int) -> str:
        return muc.get(str(so), ("", "", ""))[1]

    def nguyen_van(so: int) -> str:
        return muc.get(str(so), ("", "", ""))[2]

    cau_truc = {so: {"tieu_de": td, "dong": _dong_muc(th), "nhan": _nhan_muc(_dong_muc(th))}
                for so, (td, th, _nv) in muc.items()}

    def nh(so: int) -> Dict[str, str]:
        return cau_truc.get(str(so), {}).get("nhan", {})

    pls = pls_sem_sap(nguyen_van(4), nguyen_van(10))
    ho = ["pls_sem"] if pls is not None else sorted(ho_mo_hinh(nguyen_van(4)))
    kc = phuong_phap_kc_hieu_so(nguyen_van(4))
    bch = phuong_phap_bien_co_hiem(than(5))
    a = alpha_sap(than(12))
    lg = re.match(r"\s*([a-z_]+)", _gia_tri(nh(12), "Loại giả thuyết"))
    bien = _gia_tri_bat_dau(nh(12), "Biên")
    kc_chinh = _gia_tri(nh(2), "Kết cục chính")
    bien_kc = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", kc_chinh)
    bien_dl = _gia_tri(nh(5), "Biến độc lập đưa vào")
    cum = _gia_tri(nh(4), "Hiệu chỉnh cụm")
    pp_chinh = _gia_tri(nh(4), "Phương pháp")
    co_cum = _co_cum(nh(4))
    if "logistic_dk" in ho:
        kieu_ghep = "ca_the"
    elif re.search(r"ghep\s+theo\s+tan\s+suat|frequency\s+match|logistic\s+khong\s+dieu\s+kien",
                   bo_dau_d(than(4) + "\n" + than(5))):
        kieu_ghep = "tan_suat"
    else:
        kieu_ghep = None
    lk = [_LIEN_KET[h] for h in ho if h in _LIEN_KET]
    m_muc = re.search(r"(\d{2})\s*%\s*(?:CI|KTC)|KTC\s*(\d{2})\s*%|độ tin cậy\s*(\d{2})\s*%", than(4) + "\n" + than(12))
    qt = quan_the_chinh(sap)
    return {
        "thiet_ke": _thiet_ke(out_dir, sap),
        "kieu_ghep": kieu_ghep,
        "phan_tich_chinh": {
            "ket_cuc": {"mo_ta": _sach(kc_chinh) or None, "bien": bien_kc[0] if bien_kc else None},
            "phuong_phap": _sach(pp_chinh) or None,
            "ho_mo_hinh": ho,
            "lien_ket": lk[0] if len(set(lk)) == 1 else None,
            "bien_doc_lap": list(dict.fromkeys(re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", bien_dl))),
            "cum": {"co": co_cum, "mo_ta": _sach(cum) or None},
            "bo_ghep": kieu_ghep == "ca_the",
            "don_vi_phoi_nhiem": _don_vi_phoi_nhiem(than(4), than(5)),
            "quan_the": {"mo_ta": _sach(_gia_tri(nh(1), "Quần thể chính")) or None,
                         "loc": {"bien": qt[0], "gia_tri": qt[1]} if qt else None,
                         "phan_tich": _sach(_gia_tri(nh(4), "Quần thể")) or None},
        },
        "khoang_tin_cay": {"muc": next((int(g) / 100 for g in (m_muc.groups() if m_muc else ()) if g), None),
                           "hieu_so_nguy_co": kc["phuong_phap"], "hieu_so_chua_ho_tro": kc["chua_ho_tro"],
                           "dong_hieu_so": kc["dong"], "ty_le": phuong_phap_kc_ty_le(than(4))},
        "gia_thuyet": {"alpha": a["alpha"], "so_phia": a["so_phia"], "khung": lg.group(1) if lg else None,
                       "bien": _so_thuc(bien) if bien else None},
        "du_lieu_thieu": _du_lieu_thieu(nh(6), than(6)),
        "bien_co_hiem": {"phuong_phap": bch["phuong_phap"], "co_dong": bch["co_dong"], "o_trong": bch["o_trong"],
                         "dong": bch["dong"] or None},
        "do_nhay": _do_nhay(cau_truc.get("9", {}).get("dong", [])),
        "nhom_con": _nhom_con(nh(7)),
        "phan_mem": {"mo_ta": _sach(_gia_tri(nh(10), "Phần mềm")) or None,
                     "goi": _sach(_gia_tri(nh(10), "Packages")) or None,
                     "seed": doc_seed(than(10)), "r_toi_thieu": doc_phien_ban_r(than(10))},
        "phan_tich_bat_buoc": [{"muc": mu, "dong": d} for mu, d in muc_sap_bat_buoc(sap)],
        "phan_tich_phu_trong_cau": [{"muc": mu, "menh_de": md} for mu, md in menh_de_phan_tich_phu(sap)],
        "thay_doi_sau_khoa": _thay_doi_sau_khoa(sap),
        "muc": cau_truc,
        **_truong_v2(sap),
        # v3 (24/11/2026): khối PLS-SEM máy đọc (None ⇒ SAP không khai) — pls_sem.py, G4-AUTO-10, chay_sap_g6 kiem,
        # G6-AUTO-09 đọc trường này, không dò chữ SAP
        "pls_sem": pls,
        # v4 (05/12/2026): §8 đa so sánh máy đọc — chay_sap_g6 (đặc tả `da_so_sanh` + p hiệu chỉnh trong chỉ mục) và
        # G6-AUTO-16 đọc trường này, không dò chữ SAP
        "da_so_sanh": da_so_sanh_sap(than(8)),
        # v5 (05/12/2026): ô «Giả định» của §5 máy đọc — G6-AUTO-15 (gia_dinh_mo_hinh) đọc trường này, không dò chữ SAP
        "gia_dinh": gia_dinh_sap(than(5)),
        # v6 (06/12/2026): phương pháp §4 NGOÀI PHẠM VI bộ máy G6 — chay_sap_g6 kiem (từ chối) và G6-AUTO-09 đọc trường
        # này, không dò chữ SAP. PLS-SEM là phân tích chính độc quyền (bộ máy riêng) ⇒ không dò trong khối đó
        "ngoai_pham_vi": [] if pls is not None else phuong_phap_ngoai_pham_vi(nguyen_van(4)),
        # v7 (23/12/2026): cách tính SAP định trước (trùng thời điểm của Cox · Cox chung nhiều nhánh · trọng số gộp) —
        # chay_sap_g6 kiem (đối chiếu hai chiều với đặc tả) và G6-AUTO-09 đọc trường này, không dò chữ SAP
        "cach_tinh": cach_tinh_sap(than(4), than(5), than(9)),
    }


# ─────────────────────────── lập · băm · ghi · kiểm ───────────────────────────
def _loi(hd: Dict[str, Any]) -> Dict[str, Any]:
    return {k: hd.get(k) for k in ("schema", "study", "tep_sap", "sha256_sap_noi_dung", "noi_dung")}


def bam_hop_dong(hd: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(_loi(hd), ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def lap(sap_text: str, study: str, out_dir: Optional[Path], nguon: str) -> Dict[str, Any]:
    """Hợp đồng đầy đủ (chưa ghi tệp) cho văn bản SAP `sap_text`."""
    if nguon not in NGUON_HOP_LE:
        raise ValueError(f"nguồn hợp đồng không hợp lệ: {nguon!r}")
    hd = {"schema": SCHEMA, "study": study, "tep_sap": ten_sap(study), "nguon": nguon,
          "ngay_lap": date.today().isoformat(), "sha256_sap_noi_dung": bam_sap(sap_text),
          "noi_dung": rut_noi_dung(sap_text, out_dir)}
    hd["sha256_hop_dong"] = bam_hop_dong(hd)
    return hd


def luu(out_dir: Path, study: str, hd: Dict[str, Any]) -> Path:
    p = Path(out_dir) / ten_tep(study)
    p.write_text(json.dumps(hd, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return p


def gan_vao_sap(sap_text: str, study: str, out_dir: Optional[Path]) -> Tuple[Optional[str], Dict[str, Any]]:
    """(SAP mang dòng băm trong chứng chỉ khoá, hợp đồng nguồn `sinh_khi_dung`); SAP sai khuôn ⇒ (None, hợp đồng)."""
    sap_text = dong_bo_phien_ban_chung_chi(sap_text)
    hd = lap(sap_text, study, out_dir, NGUON_SINH)
    return chen_dong_bam(sap_text, study, hd["sha256_hop_dong"]), hd


def kiem(out_dir: Path, study: str, hd: Any, sap_text: Optional[str] = None) -> List[str]:
    """Lỗi của hợp đồng `hd` so với SAP hiện tại; rỗng = hợp lệ."""
    out_dir = Path(out_dir)
    if not isinstance(hd, dict):
        return [f"{ten_tep(study)} không phải đối tượng JSON"]
    if hd.get("schema") not in SCHEMA_HO_TRO:
        return [f"{ten_tep(study)} sai schema ({hd.get('schema')!r}, cần {SCHEMA!r})"]
    loi: List[str] = []
    if hd.get("study") != study or hd.get("tep_sap") != ten_sap(study):
        loi.append(f"{ten_tep(study)} khai đề tài/tệp SAP khác ({hd.get('study')!r}, {hd.get('tep_sap')!r})")
    if hd.get("nguon") not in NGUON_HOP_LE:
        loi.append(f"{ten_tep(study)} khai nguồn không hợp lệ: {hd.get('nguon')!r}")
    if hd.get("sha256_hop_dong") != bam_hop_dong(hd):
        loi.append(f"{ten_tep(study)} đã bị SỬA sau khi lập (băm hợp đồng không khớp nội dung)")
    if sap_text is None:
        try:
            sap_text = (out_dir / ten_sap(study)).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return loi + [f"không đọc được {ten_sap(study)} để đối chiếu hợp đồng"]
    if hd.get("sha256_sap_noi_dung") != bam_sap(sap_text):
        loi.append(f"SAP đã ĐỔI sau khi lập {ten_tep(study)} — chạy lại `python3 tools/hop_dong_sap.py ghi --study "
                   f"{study}` trước khi khoá/ký")
    else:
        moi = rut_noi_dung(sap_text, out_dir)
        khoa_cu = KHOA_THEO_SCHEMA.get(hd.get("schema"))
        if khoa_cu:  # v1/v2/v3: chỉ các khoá của phiên bản đó nằm trong băm — đối chiếu đúng các khoá đó
            moi = {k: moi.get(k) for k in khoa_cu}
        if hd.get("noi_dung") != moi:
            loi.append(f"{ten_tep(study)} LỆCH văn bản SAP (bộ đọc chạy lại trên SAP cho nội dung khác) — lập lại hợp "
                       "đồng")
    bam = bam_trong_sap(sap_text)
    if hd.get("nguon") == NGUON_SINH:
        if not bam:
            loi.append(f"chứng chỉ khoá SAP (PHẦN 5) chưa mang băm hợp đồng «{NHAN_DONG_BAM}»")
        elif len(bam) > 1 or bam[0] != hd.get("sha256_hop_dong"):
            loi.append(f"băm hợp đồng trong chứng chỉ khoá SAP ({', '.join(b[:12] for b in bam)}…) khác "
                       f"{ten_tep(study)} ({str(hd.get('sha256_hop_dong'))[:12]}…)")
    elif hd.get("nguon") == NGUON_SUY and bam:
        loi.append(f"SAP mang băm hợp đồng trong chứng chỉ khoá nhưng {ten_tep(study)} khai «suy từ bản ký» — hợp đồng "
                   "của SAP có băm phải là bản sinh khi dựng")
    return loi


def loi_bam_van_ban(sap_text: str, study: str, out_dir: Optional[Path] = None) -> List[str]:
    """Kiểm CHỈ trên văn bản SAP (đồ gá trong bộ nhớ, không có tệp hợp đồng): chứng chỉ khoá mang ĐÚNG một băm và băm
    đó bằng băm của hợp đồng lập từ chính văn bản (cùng `out_dir` khi lập)."""
    bam = bam_trong_sap(sap_text)
    if not bam:
        return [f"chứng chỉ khoá SAP (PHẦN 5) chưa mang băm hợp đồng «{NHAN_DONG_BAM}»"]
    can = lap(sap_text, study, out_dir, NGUON_SINH)["sha256_hop_dong"]
    if len(bam) > 1 or bam[0] != can:
        return [f"băm hợp đồng trong chứng chỉ khoá SAP ({', '.join(b[:12] for b in bam)}…) khác hợp đồng lập từ chính "
                f"văn bản ({can[:12]}…)"]
    return []


def chung_minh_suy_tu_ban_ky(out_dir: Path, study: str, goc_so_cai: Optional[Path] = None) -> Optional[str]:
    """None khi lời khai «SAP đã ký» của nguồn `suy_tu_ban_ky` CÓ chứng minh; ngược lại thông điệp lỗi (chưa đo được).

    Chứng minh = sổ cái phê duyệt có bản ghi G4 cho ĐÚNG nội dung SAP hiện tại — cùng luật `ghi --suy-tu-ban-ky` dùng
    (`_da_ky`: bản ghi xác minh được, hoặc dấu vết APPROVED trùng nội dung). Ngoại lệ duy nhất: đề tài tổng hợp
    (study_kind = synthetic_test) KHÔNG thuộc danh sách đề tài thật. `goc_so_cai`: gốc repo cây chính khi SAP nằm ở
    worktree — sổ cái chỉ được ĐỌC."""
    out_dir = Path(out_dir)
    try:
        import gate_contract as GC  # noqa: PLC0415
        that = GC.is_real_study_denylisted(study) or GC.is_real_study_denylisted(out_dir.name)
    except ImportError:  # pragma: no cover - lưới an toàn: không biết ⇒ coi là đề tài thật (fail-closed)
        that = True
    if _la_de_tai_tong_hop(out_dir) and not that:
        return None
    if _da_ky(study, out_dir / ten_sap(study), goc_so_cai):
        return None
    so_cai_p = _so_cai(study, out_dir, goc_so_cai)
    ly_do = (f"không có sổ cái phê duyệt {so_cai_p.name} của đề tài" if not so_cai_p.is_file()
             else "sổ cái không có phê duyệt G4 trùng nội dung SAP hiện tại")
    return (f"{ten_tep(study)} khai «suy từ bản ký» nhưng không chứng minh được SAP hiện tại đã ký G4 ({ly_do}) — "
            "CHƯA ĐO ĐƯỢC tính hợp lệ nên không dùng; lập lại bằng `python3 tools/hop_dong_sap.py ghi --study "
            f"{study}` (cần sổ cái có bản ghi, hoặc chứng minh được đề tài chưa ký lần nào; ở worktree: thêm "
            "--goc-so-cai <gốc repo cây chính>, chỉ đọc)")


def doc(out_dir: Path, study: str, goc_so_cai: Optional[Path] = None) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """(hợp đồng, lỗi). Có tệp ⇒ đọc và kiểm. Không có tệp:
      • SAP mang dòng băm hợp đồng ⇒ lỗi «thiếu tệp hợp đồng»;
      • SAP KHÔNG mang dòng băm (SAP lập trước khi có hợp đồng — đã ký hoặc tệp thử) ⇒ hợp đồng suy từ chính văn bản
        SAP (nguồn `suy_tu_ban_ky`, khoá `tep_vang`);
      • không có SAP ⇒ (None, lỗi).
    Mọi hợp đồng nguồn `suy_tu_ban_ky` (tệp hay suy tại chỗ) phải qua `chung_minh_suy_tu_ban_ky` — không chứng minh
    được ⇒ lỗi «chưa đo được» (02/12/2026: xoá tệp hợp đồng cũng không thành đường vòng báo hợp lệ).
    `goc_so_cai`: gốc repo cây chính khi đọc ở worktree (sổ cái chỉ được ĐỌC)."""
    out_dir = Path(out_dir)
    sap_p = out_dir / ten_sap(study)
    try:
        sap_text = sap_p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, [f"không có {ten_sap(study)} — chưa có SAP để lập hợp đồng"]
    p = out_dir / ten_tep(study)
    if p.is_file():
        try:
            hd = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            return None, [f"{ten_tep(study)} hỏng (không đọc được JSON)"]
        loi = kiem(out_dir, study, hd, sap_text)
        if isinstance(hd, dict) and not loi and hd.get("nguon") == NGUON_SUY:
            cm = chung_minh_suy_tu_ban_ky(out_dir, study, goc_so_cai)
            loi = [cm] if cm else []
        if isinstance(hd, dict) and not loi and hd.get("schema") in KHOA_THEO_SCHEMA:
            # v1…v6 hợp lệ: nội dung đầy đủ bản hiện hành suy từ CHÍNH văn bản SAP vừa khớp băm
            # (không lập lại/ký lại)
            hd = {**hd, "noi_dung": rut_noi_dung(sap_text, out_dir), "nang_cap_tu": hd.get("schema")}
        return (hd if isinstance(hd, dict) else None), loi
    if bam_trong_sap(sap_text):
        return None, [f"thiếu {ten_tep(study)} dù chứng chỉ khoá SAP mang băm hợp đồng — lập lại bằng "
                      f"`python3 tools/hop_dong_sap.py ghi --study {study}`"]
    hd = lap(sap_text, study, out_dir, NGUON_SUY)
    hd["tep_vang"] = True
    cm = chung_minh_suy_tu_ban_ky(out_dir, study, goc_so_cai)
    return hd, ([cm] if cm else [])


def doc_hop_le(out_dir: Path, study: str, goc_so_cai: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Hợp đồng nếu HỢP LỆ, ngược lại None (nơi tiêu thụ báo lỗi qua `doc`)."""
    hd, loi = doc(out_dir, study, goc_so_cai)
    return hd if hd is not None and not loi else None


def doc_de_so(out_dir: Path, study: str, goc_so_cai: Optional[Path] = None
              ) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """(hợp đồng để SO, lỗi hợp đồng). Hợp đồng hợp lệ ⇒ như `doc`. Hợp đồng thiếu/cũ/lệch mà văn bản SAP còn đọc được
    ⇒ hợp đồng TẠM lập trong bộ nhớ từ chính SAP hiện tại (khoá `tam`), kèm NGUYÊN các lỗi của `doc`.

    22/12/2026 (bác sĩ: «đặc tả BTM lệch kế hoạch phân tích vấn đề này hay xảy ra mặc dù đã xây dựng và báo cáo tất cả
    vấn đề phải đồng bộ xuyên cổng»): SAP BTM sửa 19/12, hợp đồng chưa lập lại được ⇒ `chay_sap_g6 kiem` và các trục
    xuyên cổng coi như «không có hợp đồng» và BỎ QUA ÂM THẦM mọi phép so với SAP — lệch mới bị một dòng đỏ cũ che mất.
    «Không dùng được hợp đồng» không phải là «không so được»: phép SO đọc SAP hiện tại, còn quyền CHẠY/KÝ vẫn đòi hợp
    đồng hợp lệ (nơi gọi phải giữ lỗi trả về; bản tạm không bao giờ là bằng chứng hợp lệ)."""
    hd, loi = doc(out_dir, study, goc_so_cai)
    if hd is not None and not loi:
        return hd, []
    try:
        sap_text = (Path(out_dir) / ten_sap(study)).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, loi
    return {**lap(sap_text, study, out_dir, NGUON_SINH), "tam": True}, loi


def kiem_cho_khoa(out_dir: Path, study: str) -> List[str]:
    """Điều kiện KÝ G4: tệp hợp đồng nguồn `sinh_khi_dung`, hợp lệ, băm nằm trong chứng chỉ khoá (G4-AUTO-13)."""
    out_dir = Path(out_dir)
    p = out_dir / ten_tep(study)
    if not p.is_file():
        return [f"chưa có {ten_tep(study)} — chạy `python3 tools/hop_dong_sap.py ghi --study {study}` sau khi điền "
                "xong SAP (băm hợp đồng vào chứng chỉ khoá)"]
    hd, loi = doc(out_dir, study)
    if hd is not None and hd.get("nguon") != NGUON_SINH and not loi:
        loi = [f"{ten_tep(study)} khai «suy từ bản ký» — SAP chưa ký phải mang hợp đồng sinh khi dựng (băm trong "
               "chứng chỉ khoá)"]
    return loi


# ─────────────────────────── truy cập hợp đồng (không đọc lại chữ SAP) ───────────────────────────
def _muc_hd(hd: Optional[Dict[str, Any]], so: Any) -> Dict[str, Any]:
    nd = (hd or {}).get("noi_dung") if isinstance(hd, dict) else None
    muc = nd.get("muc") if isinstance(nd, dict) else None
    v = muc.get(str(so)) if isinstance(muc, dict) else None
    return v if isinstance(v, dict) else {}


def co_muc(hd: Optional[Dict[str, Any]], so: Any) -> bool:
    return bool(_muc_hd(hd, so))


def dong(hd: Optional[Dict[str, Any]], so: Any) -> List[str]:
    return [str(x) for x in _muc_hd(hd, so).get("dong") or []]


def _khoa_nhan(nh: Dict[str, str], ten: str) -> str:
    """Khoá thật của nhãn `ten`: đúng chữ, hoặc nhãn DUY NHẤT chỉ thêm chú nguồn trong ngoặc ở cuối («Chiến lược (đề
    cương 2.6.6, «Dữ liệu thiếu»)»). 22/12/2026: SAP C1a khoá §6 bằng nhãn có chú nguồn ⇒ bản thảo hỏi lại «Dữ liệu
    thiếu: [CẦN — multiple imputation…]» dù chiến lược đã khoá."""
    if ten in nh:
        return ten
    co = [k for k in nh if re.fullmatch(re.escape(ten) + r"\s*\(.*\)", k, re.S)]
    return co[0] if len(co) == 1 else ten


def nhan(hd: Optional[Dict[str, Any]], so: Any, ten: str) -> str:
    """Giá trị ĐÃ ĐIỀN sau «**<ten>:**» trong §so (bỏ chú thích điền sẵn; còn ô trống ⇒ "")."""
    nh = _muc_hd(hd, so).get("nhan") or {}
    return _gia_tri(nh, _khoa_nhan(nh, ten))


def nhan_tho(hd: Optional[Dict[str, Any]], so: Any, ten: str) -> str:
    """Giá trị nguyên văn sau «**<ten>:**» (kể cả ô trống) — dùng khi cần biết ô còn trống."""
    nh = _muc_hd(hd, so).get("nhan") or {}
    return str(nh.get(_khoa_nhan(nh, ten), ""))


def nhan_bat_dau(hd: Optional[Dict[str, Any]], so: Any, tien_to: str) -> str:
    return _gia_tri_bat_dau(_muc_hd(hd, so).get("nhan") or {}, tien_to)


def gach(hd: Optional[Dict[str, Any]], so: Any) -> List[str]:
    """Các gạch đầu dòng cấp 1 ĐÃ ĐIỀN của §so."""
    return [d[2:].strip() for d in dong(hd, so) if d.startswith("- ") and co_noi_dung(d[2:])]


def cac_nhan(hd: Optional[Dict[str, Any]], so: Any) -> List[Tuple[str, str]]:
    """(nhãn, giá trị nguyên văn) của các gạch «- **Nhãn:** giá trị» ở §so, theo thứ tự."""
    ra = []
    for d in dong(hd, so):
        m = _NHAN_GACH_RE.match(d)
        if m:
            ra.append((m.group(1).strip(), m.group(2)))
    return ra


def bang(hd: Optional[Dict[str, Any]]) -> List[str]:
    """Tên các bảng khung của SAP §11 («**Bảng …:**»), kèm phần mô tả đứng sau tên trên cùng dòng. Bỏ MỌI dấu đậm:
    dòng «**Bảng 3, …:** mô tả» trước 23/12/2026 còn giữ dấu đóng, làm hồ sơ G10 lẻ dấu «**» (Word hỏng định dạng)."""
    return [d.replace("**", "").strip(" *:") for d in dong(hd, 11)
            if d.strip().startswith("**Bảng")]


def van_ban_muc(hd: Optional[Dict[str, Any]]) -> str:
    """Mọi dòng của mọi § trong hợp đồng — dùng để TRUY NGUYÊN cụm neo của đặc tả G6 (không để đọc tham số)."""
    nd = (hd or {}).get("noi_dung") if isinstance(hd, dict) else None
    muc = nd.get("muc") if isinstance(nd, dict) else {}
    return "\n".join(str(x) for so in sorted(muc, key=lambda s: int(s) if str(s).isdigit() else 99)
                     for x in (muc[so].get("dong") or []))


def chu_muc_bo_dau(hd: Optional[Dict[str, Any]], so: Any) -> str:
    """Tiêu đề + các dòng của §so trong hợp đồng, đã bỏ dấu và hạ chữ — để hỏi «§so có NHẮC tên x không» (vd biến nhóm
    con của script có nằm trong §7). Không có hợp đồng/mục ⇒ ""."""
    m = _muc_hd(hd, so)
    if not m:
        return ""
    return bo_dau(f"### §{so} {m.get('tieu_de') or ''}\n" + "\n".join(str(x) for x in m.get("dong") or []))


def dong_gach_co(hd: Optional[Dict[str, Any]], cac_muc: Sequence[int], mau: str) -> str:
    """Gạch đầu dòng đầu tiên (đã điền) của các § trong hợp đồng chứa mẫu `mau` — bỏ định dạng đậm (bộ đọc
    quyet_dinh_da_chot._dong_sap_co trước đây)."""
    for so in cac_muc:
        for d in dong(hd, so):
            t = d.strip()
            if t.startswith("- ") and re.search(mau, t, re.I) and co_noi_dung(t[2:]):
                return re.sub(r"\*\*", "", t[2:]).strip().rstrip(" ")
    return ""


def truong(hd: Optional[Dict[str, Any]], *khoa: str) -> Any:
    """Giá trị lồng của nội dung hợp đồng: truong(hd, "phan_tich_chinh", "ho_mo_hinh")."""
    v: Any = (hd or {}).get("noi_dung") if isinstance(hd, dict) else None
    for k in khoa:
        v = v.get(k) if isinstance(v, dict) else None
    return v


def _ha_chu_dau(x: str) -> str:
    """Hạ chữ đầu để nối giữa câu — trừ chữ viết tắt («ĐN2», «MI», «T-score»: chữ thứ hai không phải chữ thường)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(x)


def _quan_the_chinh_bai_bao(v: str) -> str:
    """Câu «Quần thể phân tích CHÍNH» của SAP §4 viết cho bài báo (25/12/2026, CONSORT 2025 mục 21b): bỏ lời dẫn nguồn
    («suy từ chiến lược … của estimand G1») và vế nói phân tích theo đề cương chỉ là độ nhạy (bài đã có danh sách độ
    nhạy); «ITT» viết thành chữ. Ô trống hoặc còn [CẦN] ⇒ rỗng."""
    v = _sach(v)
    if not v or "[CẦN" in v.upper() or not co_noi_dung(v):
        return ""
    v = re.sub(r"\s*\(suy từ [^()]*\)", "", v)
    v = re.sub(r"\s*;\s*(?:per[- ]protocol|phân tích theo đề cương)\b[^;]*?\bđộ nhạy\b[^;]*$", "", v,
               flags=re.IGNORECASE)
    m = re.match(r"\s*(?:ITT|ý định điều trị)\s*(?:[.:—–-]\s*)(\S.*)$", v, re.IGNORECASE | re.DOTALL)
    if m:
        return f"{m[1].rstrip(' .;')} (ý định điều trị)"
    return re.sub(r"\(ITT\)", "(ý định điều trị)", v).rstrip(" .;")


def tom_tat_g7(hd: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Điều đã KHOÁ ở SAP mà bản thảo G7 cần — từ hợp đồng (trước đây run_g7_auto._sap_tom_tat dò chữ SAP)."""
    if not isinstance(hd, dict):
        return {}
    ra: Dict[str, Any] = {}
    nhay = [_sach(x["mo_ta"]) for x in truong(hd, "do_nhay") or [] if isinstance(x, dict)]
    if nhay and not any("[CẦN" in x.upper() for x in nhay):
        ra["do_nhay"] = "; ".join(_ha_chu_dau(x) for x in nhay)
    for khoa, so, ten in (("phan_mem", 10, "Phần mềm"), ("du_lieu_thieu", 6, "Chiến lược"),
                          ("bao_hoa", 6, "Tiêu chí bão hòa"), ("gia_dinh_mo_hinh", 5, "Giả định"),
                          ("phi_tuyen", 5, "Khi giả định tuyến tính không đạt"),
                          ("giua_ky", 13, "Có phân tích giữa kỳ"), ("danh_gia_ton_hai", 15, "Cách đánh giá"),
                          ("phan_tich_ton_hai", 15, "Cách phân tích tổn hại"),
                          ("tuan_thu", 15, "Chiến lược cải thiện và theo dõi tuân thủ"),
                          ("hieu_chinh_cum", 4, "Hiệu chỉnh cụm"), ("phuong_phap_chinh", 4, "Phương pháp"),
                          ("mo_hinh_gop", 5, "Mô hình gộp")):
        v = nhan_tho(hd, so, ten)
        if v and "[CẦN" not in v.upper():
            ra[khoa] = _sach(v)
    for khoa, so, tien_to in (("quy_tac_dung", 13, "Quy tắc dừng"), ("ton_hai", 15, "Định nghĩa tổn hại")):
        k = next((x for x in (_muc_hd(hd, so).get("nhan") or {}) if x.startswith(tien_to)), None)
        v = nhan_tho(hd, so, k) if k else ""
        if v and "[CẦN" not in v.upper():
            ra[khoa] = _sach(v)
    tc = [(k, _sach(v)) for k, v in cac_nhan(hd, 9) if k in NHAN_TIN_CAY]
    tc = [(k, v) for k, v in tc if v and "[CẦN" not in v.upper()]
    if tc:
        ra["tin_cay"] = "; ".join(f"{k}: {_ha_chu_dau(v)}" for k, v in tc)
    gt = truong(hd, "gia_thuyet") or {}
    if isinstance(gt.get("alpha"), (int, float)):
        ra["alpha"] = gt["alpha"]
        if gt.get("so_phia") in (1, 2):
            ra["alpha_phia"] = "một phía" if gt["so_phia"] == 1 else "hai phía"
    if gt.get("khung"):
        ra["loai_gia_thuyet"] = gt["khung"]
    bien = nhan_tho(hd, 5, "Biến độc lập đưa vào")
    if bien and "[CẦN" not in bien.upper() and not re.match(r"\s*Không áp dụng", bien, re.IGNORECASE):
        ra["bien_da_bien"] = _sach(bien)
    lt = next((re.match(r"^-\s*Biến liên tục:\s*(.+)$", d) for d in dong(hd, 3)
               if re.match(r"^-\s*Biến liên tục:\s*(.+)$", d)), None)
    if lt and "[CẦN" not in lt.group(1).upper():
        ra["bien_lien_tuc"] = _sach(lt.group(1))
    # 08/12/2026 (việc 3 — K18 trên bản thảo trọn vòng một nhánh/trước–sau/can thiệp có nhóm chứng): TREND 2004 mục 10
    # (đơn vị phân tích) và 15 (tương đồng ban đầu) đã khoá ở SAP §1/§3 nhưng bản thảo không có câu nào. Chỉ lấy câu
    # quần thể khi nó NÊU đơn vị phân tích (khuôn «Nhóm phơi nhiễm vs không phơi nhiễm» không thêm gì cho bản thảo).
    qt = nhan_tho(hd, 1, "Quần thể chính")
    if qt and "[CẦN" not in qt.upper() and re.search(r"đơn vị phân tích", qt, re.IGNORECASE):
        ra["quan_the"] = _sach(qt)
    qc = _quan_the_chinh_bai_bao(nhan_tho(hd, 4, "Quần thể phân tích CHÍNH"))
    if qc:
        ra["quan_the_chinh"] = qc
    td = next((d for d in dong(hd, 3) if re.search(r"tương đồng ban đầu", d, re.IGNORECASE)), None)
    if td and "[CẦN" not in td.upper():
        # chỉ MỆNH ĐỀ nói về tương đồng ban đầu (dòng §3 của biến thể một nhánh gồm cả mô tả mẫu, so với p0…)
        menh_de = [x for x in re.split(r"(?<=[.;])\s+|\s+—\s+", _sach(re.sub(r"^\s*-\s*", "", td)))
                   if re.search(r"tương đồng ban đầu", x, re.IGNORECASE)]
        if menh_de:
            ra["tuong_dong"] = "; ".join(x.rstrip(".; ") for x in menh_de)
    # §4 «Trình bày»: KTC chính khác 95% (Simon: 90% hai phía) ⇒ câu cố định «mọi ước lượng kèm 95%CI» của G7 sai
    tb = nhan_tho(hd, 4, "Trình bày")
    if tb and "[CẦN" not in tb.upper():
        ra["trinh_bay"] = _sach(tb)
    khong = ket_cuc_phu_khong_phan_tich(hd)
    return ra | ({"phu_khong_phan_tich": khong} if khong else {})


# ─────────────────────────── lệnh ───────────────────────────
# ─────────────────────────── SAP ↔ đặc tả G6: kết cục phụ · hiệp biến · thước đo ───────────────────────────
#: Thước đo hiệu ứng nhận theo chữ đã bỏ dấu; ký hiệu viết tắt nhận theo chữ HOA nguyên bản («OR» khác «or»).
_THUOC_DO = (
    ("RD", r"hieu\s+(?:so\s+)?(?:ty\s+le|nguy\s+co)|chenh\s+lech\s+(?:ty\s+le|nguy\s+co)|risk\s+difference", r"RD|ARR"),
    ("HR", r"ty\s+so\s+(?:nguy\s+co\s+tuc\s+thoi|rui\s+ro|hazard)|hazard\s+ratio", r"S?HR"),
    ("RR", r"ty\s+so\s+(?:nguy\s+co(?!\s+tuc\s+thoi)|ty\s+le|hien\s+mac)|nguy\s+co\s+tuong\s+doi|risk\s+ratio|"
           r"relative\s+risk|prevalence\s+ratio", r"RR|PR"),
    ("OR", r"ty\s+so\s+(?:so\s+)?chenh|odds\s+ratio", r"OR"),
    ("IRR", r"ty\s+so\s+ty\s+suat|(?:incidence\s+)?rate\s+ratio", r"IRR"),
    ("MD", r"hieu\s+(?:so\s+)?(?:trung\s+binh|do\s+doc)|chenh\s+lech\s+trung\s+binh|mean\s+difference", r"S?MD"),
)


def thuoc_do_hieu_ung(chu: Any) -> List[str]:
    """Thước đo hiệu ứng nêu trong câu, theo THỨ TỰ xuất hiện (thước đo đứng đầu là thước đo chính). Rỗng ⇒ câu không
    nêu thước đo nào trong bảng `_THUOC_DO` — không kết luận được, không phải «khớp»."""
    s = unicodedata.normalize("NFC", str(chu or ""))
    vi_tri: Dict[str, int] = {}
    for ma, mau, viet_tat in _THUOC_DO:
        cho = [m.start() for m in re.finditer(mau, bo_dau_d(s))]
        cho += [m.start() for m in re.finditer(rf"(?<![A-Za-z])(?:{viet_tat})(?![A-Za-z])", s)]
        if cho:
            vi_tri[ma] = min(cho)
    return sorted(vi_tri, key=lambda k: vi_tri[k])


#: Khoá tham_so KHÔNG phải vai trò của biến trong mô hình (Bảng 1, bộ lọc, mô hình gán…)
_KHOA_NGOAI_MO_HINH = frozenset({"vars", "loc", "bien_phu_tro_gan", "bien_phu_tro_phan_loai", "dich_mnar",
                                  "mat_theo_doi"})
#: Khoá đưa biến vào làm hiệp biến/cụm — có mặt ở đây chưa phải là được PHÂN TÍCH như một kết cục
_KHOA_HIEP_BIEN = frozenset({"covariates", "hiep_bien_phan_loai", "phan_loai", "cot_cum", "cum", "quy_tac_cum"})


def _bien_trong_tham_so(v: Any, bo: frozenset = frozenset()) -> set:
    """Mọi định danh (chữ thường) nằm trong tham số phân tích, bỏ các khoá `bo` ở mọi tầng. Biểu thức điều kiện
    («co_mau == 1 and nhom == 2») được tách thành từng tên biến."""
    if isinstance(v, dict):
        ra: set = set()
        for k, x in v.items():
            if k not in bo:
                ra |= _bien_trong_tham_so(x, bo)
        return ra
    if isinstance(v, (list, tuple)):
        return set().union(*(_bien_trong_tham_so(x, bo) for x in v)) if v else set()
    return {x.lower() for x in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", v)} if isinstance(v, str) else set()


def dong_ket_cuc_phu(sap: Any) -> List[str]:
    """Các dòng «Kết cục phụ …» của SAP §2 (hợp đồng hoặc văn bản §2)."""
    d = dong(sap, 2) if isinstance(sap, dict) else str(sap or "").splitlines()
    return [x.strip() for x in d if re.match(r"[-*\s]*\**\s*(?:ket\s+cuc\s+phu|secondary)", bo_dau_d(x))]


#: SAP nói thẳng kết cục phụ này không được phân tích ở đề tài (kèm lý do sau dấu hai chấm)
KHONG_PHAN_TICH_RE = re.compile(r"khong\s+phan\s+tich\s+trong\s+de\s+tai\s+nay\s*:\s*\S")
_TACH_KHONG_PHAN_TICH = re.compile(r"không\s+phân\s+tích\s+trong\s+đề\s+tài\s+này\s*:", re.IGNORECASE)


def ket_cuc_phu_khong_phan_tich(sap: Any) -> List[Tuple[str, str]]:
    """[(tên kết cục phụ, lý do)] mà SAP §2 khai không phân tích (23/12/2026). Bản thảo phải nói đủ hai điều này: kết
    cục có trong đề cương rồi vắng mặt không lời giải thích là dấu hiệu báo cáo chọn lọc."""
    ra = []
    for d in dong_ket_cuc_phu(sap):
        phan = _TACH_KHONG_PHAN_TICH.split(unicodedata.normalize("NFC", d).split(":**", 1)[-1], maxsplit=1)
        if len(phan) == 2:
            ly_do = re.split(r"\(PI chốt|\*\(", phan[1])[0]
            ra.append((phan[0].strip(" .*—–-"), ly_do.strip(" .*")))
    return [x for x in ra if all(x)]


def ten_ket_cuc_gon(ten: Any) -> str:
    """Tên kết cục để so khớp giữa SAP, G1 và bản thảo: không dấu, chữ thường, chỉ giữ chữ và số."""
    return re.sub(r"[^a-z0-9]+", " ", bo_dau_d(str(ten or ""))).strip()


def kiem_ket_cuc_phu_sap(ds: Sequence[Any], hd: Any, bien_khai: Iterable[str],
                         ngoai_bang1: Iterable[str] = ()) -> List[str]:
    """LỖI cho mỗi kết cục phụ SAP §2 gọi tên biến mà không phân tích nào của đặc tả G6 tính (23/12/2026 — 48/60 kịch
    bản giả lập hứa kết cục phụ rồi bỏ im). Biến chỉ đứng làm hiệp biến thì chưa phải là đã phân tích; biến nằm ở Bảng 1
    chia theo nhóm cũng vậy. `bien_khai`: tên biến của bộ biến số — chữ trong dấu nháy không phải biến (tên gói phần
    mềm) được bỏ qua. `ngoai_bang1`: biến không phải đặc điểm lúc vào nên không có ở Bảng 1 (25/12/2026)."""
    khai = {str(b).lower() for b in bien_khai}
    nd = (hd.get("noi_dung") or hd) if isinstance(hd, dict) else {}
    # PLS-SEM: tham số đặc tả chỉ có tên phép tính, biến nằm ở khối PLS-SEM của SAP §4
    pls = any((pt.get("tham_so") or {}).get("pls_sem") for pt in ds if isinstance(pt, dict))
    ket_cuc: set = _bien_trong_tham_so(nd.get("pls_sem")) if pls else set()
    if pls and (chinh := ket_cuc_chinh_bien("\n".join(dong(hd, 2)))):
        ket_cuc.add(chinh)  # điểm thang đo của cấu trúc kết cục: mô hình dùng các chỉ báo, điểm này là biến tính sẵn
    moi_cho: set = set()
    tay: List[str] = []
    for pt in ds:
        if not isinstance(pt, dict):
            continue
        if pt.get("chua_tu_dong"):
            tay.append(" ".join(str(pt.get(k) or "") for k in ("mo_ta", "sap_neo", "chua_tu_dong")).lower())
        ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
        moi_cho |= _bien_trong_tham_so(ts, _KHOA_NGOAI_MO_HINH)
        co_nhom = bool(ts.get("group") or ts.get("nhom"))
        ket_cuc |= _bien_trong_tham_so(ts, (_KHOA_NGOAI_MO_HINH - (frozenset() if co_nhom else {"vars"}))
                                       | _KHOA_HIEP_BIEN)
        # đề tài mô tả không khai `vars` ⇒ Bảng 1 của run_stats_analysis mô tả mọi ĐẶC ĐIỂM LÚC VÀO; kết cục, tổn hại đã
        # rời bảng đó (25/12/2026) nên không còn được coi là đã phân tích ở Bảng 1
        if not co_nhom and ts.get("ty_le") and not ts.get("vars"):
            ket_cuc |= khai - {str(b).lower() for b in ngoai_bang1}
    loi: List[str] = []
    for d in dong_ket_cuc_phu(hd):
        if KHONG_PHAN_TICH_RE.search(bo_dau_d(d)):
            continue
        bien = [b for b in ket_cuc_phu_bien(d) if b in khai]
        lam_tay = [b for b in bien if any(re.search(rf"(?<!\w){re.escape(b)}(?!\w)", t) for t in tay)]
        ten = _sach(d.lstrip("- "))[:90]
        if bien and not lam_tay and not ket_cuc & set(bien):
            loi.append(f"SAP §2 định phân tích «{ten}» (biến {', '.join(bien)}) nhưng đặc tả G6 không có phân tích nào "
                       "tính biến này — thêm phân tích vai «phu», hoặc khai chua_tu_dong nêu tên biến")
            continue
        sot = [b for b in bien if b not in ket_cuc and b not in moi_cho and b not in lam_tay]
        if sot:
            loi.append(f"SAP §2 «{ten}»: biến {', '.join(sot)} không có mặt trong phân tích nào của đặc tả G6")
    return loi


#: Thước đo tương đối mà dòng «Kết cục phụ» của SAP §2 hứa → kiểu kết cục của đặc tả G6 tính ra đúng thước đo đó.
#: «tỷ số nguy cơ tức thời» là HR, không phải RR.
_THUOC_DO_PHU = (
    ("tỷ số nguy cơ (RR)", re.compile(r"\b(?:RR|PR)\b|tỷ số nguy cơ(?! tức thời)|tỷ số (?:tỷ lệ )?hiện mắc"),
     ("poisson_pr",)),
    ("tỷ số chênh (OR)", re.compile(r"\bOR\b|tỷ số chênh"), ("binary", "auto")),
)


def thuoc_do_phu(dong_sap: Any) -> Tuple[str, Tuple[str, ...]]:
    """(tên thước đo, các `outcome_type` tính ra nó) mà phần «phân tích:» của một dòng kết cục phụ gọi tên; không gọi
    tên thước đo tương đối nào, hoặc gọi hai thước đo ⇒ ("", ())."""
    cach = unicodedata.normalize("NFC", str(dong_sap or "")).partition("phân tích:")[2]
    co = [(ten, loai) for ten, bt, loai in _THUOC_DO_PHU if bt.search(cach)]
    return co[0] if len(co) == 1 else ("", ())


def kiem_thuoc_do_phu_sap(ds: Sequence[Any], hd: Any, bien_khai: Iterable[str]) -> List[str]:
    """LỖI khi SAP §2 hứa một thước đo cho kết cục phụ mà đặc tả G6 tính thước đo khác (27/12/2026).

    Thử nghiệm diễn tập khoá SAP «tỷ số nguy cơ» cho tỷ lệ đạt đích, đặc tả chạy hồi quy logistic nên bài báo OR 1,75
    trong khi 47,5% so với 34,1% là RR khoảng 1,4; không cổng nào thấy. Kết cục phụ không có phân tích nào thì
    `kiem_ket_cuc_phu_sap` đã báo."""
    khai = {str(b).lower() for b in bien_khai}
    loi: List[str] = []
    for d in dong_ket_cuc_phu(hd):
        ten, loai = thuoc_do_phu(d)
        if not ten:
            continue
        for bien in (b for b in ket_cuc_phu_bien(d) if b in khai):
            kieu = [str(ts.get("outcome_type") or "auto") for pt in ds if isinstance(pt, dict)
                    and isinstance(ts := pt.get("tham_so"), dict) and str(ts.get("outcome") or "").lower() == bien
                    and not ts.get("loai_dac_thu")]
            if kieu and not set(kieu) & set(loai):
                loi.append(f"SAP §2 hứa {ten} cho kết cục phụ «{bien}» nhưng đặc tả G6 tính bằng outcome_type "
                           f"«{', '.join(dict.fromkeys(kieu))}» — đổi thành {' hoặc '.join(loai)} để ra đúng thước "
                           "đo đã khoá, hoặc sửa SAP bằng bản sửa đổi có lý do")
    return loi


#: nhãn SAP mang danh sách biến tổn hại phải báo (`run_g4_auto._them_bien_ton_hai` ghi từ ma trận mục tiêu–biến)
_NHAN_TON_HAI = ((15, "Biến tổn hại theo dõi"), (3, "Biến tổn hại (báo riêng, không thuộc đặc điểm mẫu)"))


def kiem_ton_hai_sap(ds: Sequence[Any], hd: Any, bien_khai: Iterable[str]) -> List[str]:
    """LỖI cho mỗi biến tổn hại SAP hứa báo mà không phân tích nào của đặc tả G6 tính.

    25/12/2026: thử nghiệm thí điểm khoá SAP §15 «Số và tỷ lệ người có biến cố bất lợi theo từng nhóm» rồi đặc tả không
    có phân tích nào; bản thảo ra đời không có một con số tác hại mà mọi cổng vẫn qua (CONSORT 2025 mục 27)."""
    khai = {str(b).lower() for b in bien_khai}
    tinh: set = set()
    tay: List[str] = []
    for pt in ds:
        if not isinstance(pt, dict):
            continue
        if pt.get("chua_tu_dong"):
            tay.append(" ".join(str(pt.get(k) or "") for k in ("mo_ta", "sap_neo", "chua_tu_dong")).lower())
        ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
        tinh |= _bien_trong_tham_so(ts, _KHOA_NGOAI_MO_HINH | _KHOA_HIEP_BIEN)
    loi: List[str] = []
    da_xet: set = set()
    for so, ten_nhan in _NHAN_TON_HAI:
        for b in (x.lower() for x in re.findall(r"`([^`]+)`", nhan_tho(hd, so, ten_nhan))):
            if b in da_xet or b not in khai:
                continue
            da_xet.add(b)
            if b not in tinh and not any(re.search(rf"(?<!\w){re.escape(b)}(?!\w)", t) for t in tay):
                loi.append(f"SAP §{so} hứa báo tác hại (biến {b}) nhưng đặc tả G6 không có phân tích nào tính biến này "
                           f"— thêm phân tích vai «phu» neo §{so}, hoặc khai chua_tu_dong nêu tên biến")
    return loi


def kiem_hiep_bien_sap(ds: Sequence[Any], hd: Any) -> Tuple[List[str], List[str]]:
    """(lỗi, cảnh báo) — biến độc lập SAP §5 ↔ mô hình của phân tích chính (23/12/2026: thử nghiệm giả lập khoá SAP với
    năm biến mà G6 chỉ hiệu chỉnh hai, không cổng nào bắt). Thiếu biến SAP đã khoá ⇒ LỖI; hiệp biến SAP không nêu ⇒ cảnh
    báo. Phân tích chính chỉ mô tả tỷ lệ ⇒ xét hợp của mọi phân tích phụ (mô hình của mục tiêu khác)."""
    nd = (hd.get("noi_dung") or hd) if isinstance(hd, dict) else {}
    dinh = [str(b) for b in (nd.get("phan_tich_chinh") or {}).get("bien_doc_lap") or []]
    chinh = next((pt for pt in ds if isinstance(pt, dict) and pt.get("vai") == "chinh"
                  and isinstance(pt.get("tham_so"), dict)), None)
    if not dinh or chinh is None or nd.get("pls_sem"):
        return [], []
    ts = chinh["tham_so"]
    chi_mo_ta = bool(ts.get("ty_le")) and not any(ts.get(k) for k in ("outcome", "loai_dac_thu"))
    xet = [pt["tham_so"] for pt in ds if isinstance(pt, dict) and isinstance(pt.get("tham_so"), dict)
           and pt.get("vai") in (("chinh", "phu") if chi_mo_ta else ("chinh",))]
    co = set().union(*(_bien_trong_tham_so(x, _KHOA_NGOAI_MO_HINH) for x in xet))
    thieu = [b for b in dinh if b.lower() not in co]
    loi = [f"{chinh.get('id')}: SAP §5 đưa {', '.join(thieu)} vào mô hình nhưng phân tích "
           + ("nào của đặc tả cũng không dùng" if chi_mo_ta else "chính không dùng")
           + " — thêm vào covariates, hoặc sửa đổi SAP có giải trình"] if thieu else []
    thua = [str(b) for b in ts.get("covariates") or [] if str(b).lower() not in {x.lower() for x in dinh}]
    canh = [f"{chinh.get('id')}: hiệp biến {', '.join(thua)} không có ở SAP §5 «Biến độc lập đưa vào»"] if thua else []
    return loi, canh


def so_yeu_to_ung_vien(v: Any) -> int:
    """Số yếu tố dự báo ứng viên G1 khai: danh sách ⇒ số mục; chuỗi ⇒ số phần tách bằng «;», «,» hoặc xuống dòng (dấu
    trong ngoặc đơn không tách)."""
    if isinstance(v, (list, tuple)):
        return sum(1 for x in v if str(x or "").strip())
    chu = re.sub(r"\([^()]*\)", "", str(v or ""))
    return 0 if not chu.strip() or "[CẦN" in chu.upper() else sum(1 for x in re.split(r"[;,\n]", chu) if x.strip())


def kiem_yeu_to_du_bao(hd: Any, meta: Any) -> List[str]:
    """Mô hình dự báo: số yếu tố ứng viên G1 khai ↔ số biến SAP §5 đưa vào (24/12/2026, đọc bài dự báo giả lập: G1 khai
    mười yếu tố, G3 tính cỡ mẫu theo mười tham số, mô hình chỉ có bốn, bài không nói vì sao và không cổng nào hỏi).
    TRIPOD+AI 2024 mục 9a đòi mô tả cách chọn yếu tố ban đầu và việc chọn trước khi dựng mô hình ⇒ hai số khác nhau thì
    `gate_params.G1.predictor_selection` phải nói cách chọn. Thiếu một trong hai số ⇒ không kết luận."""
    meta = meta if isinstance(meta, dict) else {}
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}
    if not str(g1.get("design") or meta.get("design_code") or "").strip().lower().startswith("prediction"):
        return []
    nd = (hd.get("noi_dung") or hd) if isinstance(hd, dict) else {}
    vao = [str(b) for b in (nd.get("phan_tich_chinh") or {}).get("bien_doc_lap") or []]
    ung = so_yeu_to_ung_vien(g1.get("candidate_predictors"))
    khai = str(g1.get("predictor_selection") or "").strip()
    if not vao or not ung or ung == len(vao) or (khai and "[CẦN" not in khai.upper()):
        return []
    return [f"G1 khai {ung} yếu tố dự báo ứng viên nhưng SAP §5 đưa {len(vao)} biến vào mô hình ({', '.join(vao)}) và "
            "chưa nơi nào nói vì sao — khai gate_params.G1.predictor_selection (cách chọn yếu tố vào mô hình, chốt "
            "trước khi xem dữ liệu; TRIPOD+AI 2024 mục 9a) hoặc sửa một trong hai danh sách"]


#: lời hứa của SAP về mô hình dự báo (đã bỏ dấu): đường cong quyết định, kiểm quan hệ tuyến tính bằng spline
_DU_BAO_DCA = re.compile(r"duong cong quyet dinh|\bdecision curve\b|\bdca\b|loi ich rong")
_DU_BAO_SPLINE = re.compile(r"\bspline")
#: 25/12/2026: SAP §7 hứa hiệu năng của CÙNG mô hình ở từng phân nhóm (không khớp lại mô hình trong phân nhóm)
_DU_BAO_PHAN_NHOM = re.compile(r"(?=.*\bphan nhom\b)(?=.*(?:\bkhong khop lai\b|\bcung (?:mot )?mo hinh\b))", re.S)
_DAI_NGUONG = re.compile(r"(\d+(?:[.,]\d+)?)\s*%?\s*(?:[-–—]|den|toi)\s*(\d+(?:[.,]\d+)?)\s*(%?)[^.\n]{0,20}?"
                         r"\bbuoc\s*(\d+(?:[.,]\d+)?)\s*(%?)")


def hua_du_bao(hd: Any) -> Dict[str, Any]:
    """Điều SAP §4, §5, §9 hứa làm cho mô hình dự báo (24/12/2026): `dca` · `spline` (bool) và `nguong` = danh sách
    ngưỡng xác suất đọc từ câu «dải ngưỡng 5–40%, bước 5%» (hoặc «0,05–0,40, bước 0,05»), None khi SAP không nêu dải.
    Ô «[…]» chưa điền không phải lời hứa. `phan_nhom` (25/12/2026): SAP §7 hứa hiệu năng của cùng mô hình theo phân nhóm
    VÀ có nêu phân nhóm định trước; ô phân nhóm trống hoặc «Không» ⇒ False."""
    hd = hd if isinstance(hd, dict) and "noi_dung" in hd else {"noi_dung": hd if isinstance(hd, dict) else {}}
    cau = [re.sub(r"\[[^\]]*\]", " ", bo_dau_d(x)) for so in (4, 5, 9) for x in dong(hd, so)]
    nguong = None
    for m in (_DAI_NGUONG.search(x) for x in cau if "nguong" in x and (_DU_BAO_DCA.search(x) or "quyet dinh" in x)):
        if m and nguong is None:
            tu, den, buoc = (float(m.group(i).replace(",", ".")) for i in (1, 2, 4))
            chia = 100 if m.group(3) or m.group(5) else 1
            tu, den, buoc = tu / chia, den / chia, buoc / chia
            if 0 < tu < den < 1 and 0 < buoc <= den - tu:
                nguong = [round(tu + i * buoc, 6) for i in range(int((den - tu) / buoc + 1e-9) + 1)]
    pn = nhan(hd, 7, "Nhóm nhỏ tiền định")
    co_pn = bool(co_noi_dung(pn)) and not re.match(r"\s*(?:khong\b|n/a\b|—|-\s*$)", bo_dau_d(pn))
    return {"dca": any(_DU_BAO_DCA.search(x) for x in cau), "spline": any(_DU_BAO_SPLINE.search(x) for x in cau),
            "nguong": nguong,
            "phan_nhom": co_pn and any(_DU_BAO_PHAN_NHOM.search(re.sub(r"\[[^\]]*\]", " ", bo_dau_d(x)))
                                       for x in dong(hd, 7))}


def chu_dai_nguong(nguong: Any) -> str:
    """«từ 5% đến 40%, bước 5%» cho bản thảo; ngưỡng không cách đều ⇒ liệt kê; rỗng ⇒ chuỗi rỗng."""
    ds = [round(100 * float(x), 4) for x in nguong or []]
    if len(ds) < 2:
        return ""
    chu = [f"{x:g}%".replace(".", ",") for x in ds]
    buoc = {round(b - a, 4) for a, b in zip(ds, ds[1:])}
    return (f"từ {chu[0]} đến {chu[-1]}, bước {buoc.pop():g}%".replace(".", ",") if len(buoc) == 1 and len(ds) > 2
            else ", ".join(chu))


def _so_cai(study: str, out_dir: Path, goc_so_cai: Optional[Path]) -> Path:
    """Đường dẫn sổ cái phê duyệt dùng để biết SAP đã ký chưa: `<goc_so_cai>/exports/<mã>/approval_ledger.json` khi
    chạy ở worktree (sổ cái nằm ngoài git, chỉ có ở cây chính — CHỈ ĐỌC), ngược lại sổ cái cạnh SAP."""
    return (Path(goc_so_cai) / "exports" / study if goc_so_cai else Path(out_dir)) / "approval_ledger.json"


def _da_ky(study: str, sap_p: Path, goc_so_cai: Optional[Path] = None) -> bool:
    """SAP hiện tại đã có bản ghi phê duyệt G4 (xác minh được, hoặc dấu vết APPROVED trùng nội dung — bảo toàn).

    `goc_so_cai`: gốc repo chứa sổ cái thật (cây chính) khi SAP nằm ở worktree — chỉ đọc sổ, băm nội dung SAP ở
    worktree.
    """
    try:
        import dau_may_sinh as DMS  # noqa: PLC0415
        import gate_contract as GC  # noqa: PLC0415
    except ImportError:  # pragma: no cover - lưới an toàn
        return False
    return bool(GC.ledger_approved("G4", study, sap_p, repo_root=Path(goc_so_cai) if goc_so_cai else BASE)
                or DMS.so_cai_co_duyet_trung_noi_dung(_so_cai(study, sap_p.parent, goc_so_cai), "G4", sap_p))


def _la_de_tai_tong_hop(out_dir: Path) -> bool:
    """study_meta.json khai study_kind = synthetic_test (đề tài tổng hợp — giả lập, kiểm thử)."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return False
    return isinstance(meta, dict) and str(meta.get("study_kind") or "").strip() == "synthetic_test"


def _cay_chinh(repo: Path) -> Optional[Path]:
    """Cây chính của repo (`git config ebm.cayChinh`) — nơi duy nhất có sổ cái thật; không cấu hình ⇒ None."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "config", "--get", "ebm.cayChinh"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    duong = (r.stdout or "").strip()
    return Path(duong) if r.returncode == 0 and duong and Path(duong).is_dir() else None


def chung_minh_chua_ky(study: str, out_dir: Path, goc_so_cai: Optional[Path] = None,
                       repo: Optional[Path] = None) -> Tuple[bool, str]:
    """(True, căn cứ) khi CHỨNG MINH được đề tài chưa có bản ghi phê duyệt nào ⇒ SAP chắc chắn chưa ký; không đủ bằng
    chứng ⇒ (False, còn thiếu gì). Cần CẢ HAI, độc lập nhau:
      (1) neo băm đã commit `qms/neo_bam/<mã>.json` ghi sổ cái 0 bản ghi (đúng băm của sổ rỗng);
      (2) cây chính (`goc_so_cai`, hoặc `git config ebm.cayChinh`) có thư mục đề tài mà không có sổ cái lẫn con dấu
          niêm phong (cùng điều kiện cho thư mục đang ghi).

    22/12/2026: đề tài chỉ có sổ cái SAU lần ký đầu tiên (G2), nên luật cũ «không có sổ cái ⇒ không lập lại hợp đồng»
    làm hợp đồng SAP của đề tài chưa ký lần nào (BTM) cũ vĩnh viễn sau mỗi lần sửa SAP. «Chưa ký» đo được thì không
    phải «không biết đã ký chưa»; không đo được ⇒ vẫn từ chối như trước."""
    import neo_bam as NB  # noqa: PLC0415

    repo = Path(repo) if repo else BASE
    neo = NB.doc_neo_da_commit(repo, study)
    so = (neo or {}).get("so_cai")
    if not isinstance(so, dict) or isinstance(so.get("n"), bool) or not isinstance(so.get("n"), int):
        return False, f"chưa có neo băm đã commit ({NB.THU_MUC_NEO}/{study}.json) ghi số bản ghi sổ cái"
    if so["n"] != 0 or so.get("bam") != NB.bam_so_cai([], 0):
        return False, f"neo băm đã commit ghi sổ cái có {so['n']} bản ghi — đề tài đã có phê duyệt"
    goc = Path(goc_so_cai) if goc_so_cai else _cay_chinh(repo)
    if goc is None:
        return False, "không biết cây chính ở đâu (thiếu `git config ebm.cayChinh` hoặc --goc-so-cai)"
    d_chinh = goc / "exports" / study
    if not (d_chinh / "study_meta.json").is_file():
        return False, f"cây chính {goc} không có hồ sơ đề tài {study}"
    for d in (d_chinh, Path(out_dir)):
        for ten in ("approval_ledger.json", "approval_ledger.seal.json"):
            if (d / ten).exists():
                return False, f"{d / ten} đang có — đề tài đã có phê duyệt"
    return True, "neo băm đã commit và cây chính đều ghi đề tài chưa có bản ghi phê duyệt nào"


def ghi(study: str, out_dir: Optional[Path] = None, suy_tu_ban_ky: bool = False,
        goc_so_cai: Optional[Path] = None) -> Tuple[int, str]:
    """Lập/làm mới hợp đồng. (mã, thông điệp): 0 xong · 1 từ chối · 3 tham số sai.

    `goc_so_cai`: gốc repo chứa sổ cái thật (cây chính) khi chạy ở worktree — sổ cái chỉ được ĐỌC để biết SAP đã ký
    chưa.
    """
    out_dir = Path(out_dir) if out_dir else BASE / "exports" / study
    sap_p = out_dir / ten_sap(study)
    try:
        sap_text = sap_p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 3, f"không có {sap_p}"
    so_cai_p = _so_cai(study, out_dir, goc_so_cai)
    chua_ky, vi_sao = ((False, "") if so_cai_p.is_file() or _la_de_tai_tong_hop(out_dir)
                       else chung_minh_chua_ky(study, out_dir, goc_so_cai))
    if goc_so_cai and not so_cai_p.is_file() and not chua_ky:
        return 3, f"--goc-so-cai: không có sổ cái {so_cai_p}" + (f" ({vi_sao})" if vi_sao else "")
    da_ky = _da_ky(study, sap_p, goc_so_cai)
    if suy_tu_ban_ky or da_ky:
        if bam_trong_sap(sap_text):
            return 1, ("SAP đã mang băm hợp đồng trong chứng chỉ khoá — hợp đồng của nó là bản sinh khi dựng; không "
                       "lập bản «suy từ bản ký»")
        # 01/12/2026 (G4-AUTO-13 C1a): cờ --suy-tu-ban-ky chỉ là LỜI KHAI «SAP đã ký» — trước đây máy tin lời khai, nên
        # ở worktree (không có sổ cái) hai lần lập hợp đồng «suy từ bản ký» cho SAP C1a đã sửa sau khi ký (#439, #453)
        # ⇒ G4-AUTO-13 REVIEW, thống kê viên không ký được. Nay lời khai phải có sổ cái chứng minh (bản ghi G4 trùng
        # nội dung SAP hiện tại); không chứng minh được ⇒ TỪ CHỐI, không ghi gì.
        if not da_ky:
            if not so_cai_p.is_file():
                return 1, ("--suy-tu-ban-ky: không có sổ cái phê duyệt để chứng minh SAP hiện tại đã ký — chạy trên "
                           "máy có sổ cái, hoặc thêm --goc-so-cai <gốc repo có sổ cái> (chỉ đọc) khi ở worktree")
            return 1, ("--suy-tu-ban-ky: sổ cái không có phê duyệt G4 trùng nội dung SAP hiện tại — SAP đã sửa sau "
                       "khi ký nên phải lập hợp đồng sinh khi dựng: chạy lại `ghi` không có cờ này")
        hd = lap(sap_text, study, out_dir, NGUON_SUY)
        p = luu(out_dir, study, hd)
        return 0, f"đã lập {p.name} (suy từ bản ký — SAP giữ nguyên từng byte), sha256 {hd['sha256_hop_dong']}"
    # Chỉ SỬA SAP (ghi băm vào chứng chỉ) khi máy BIẾT CHẮC SAP chưa ký: có sổ cái phê duyệt của đề tài (không có bản
    # ghi G4 trùng nội dung — đã xét ở trên), hoặc đề tài tổng hợp (study_kind = synthetic_test), hoặc (22/12/2026)
    # CHỨNG MINH được đề tài chưa có bản ghi phê duyệt nào (`chung_minh_chua_ky`: neo băm đã commit + cây chính). Không
    # chứng minh được (máy khác, Cloud) ⇒ TỪ CHỐI: không bao giờ đụng SAP có thể đã ký (đo 23/11/2026: BTM không nằm
    # trong danh sách đề tài thật bị chặn nên rào theo danh sách tên không đủ).
    if not so_cai_p.is_file() and not _la_de_tai_tong_hop(out_dir) and not chua_ky:
        return 1, ("máy này không có sổ cái phê duyệt của đề tài — không biết SAP đã ký chưa nên KHÔNG sửa SAP "
                   f"({vi_sao}); chạy trên máy có sổ cái, hoặc thêm --goc-so-cai <gốc repo có sổ cái> (chỉ đọc) khi ở "
                   "worktree")
    moi, hd = gan_vao_sap(sap_text, study, out_dir)
    if moi is None:
        return 1, "SAP không có chứng chỉ khoá (PHẦN 5 có khung ╚…╝) để ghi băm hợp đồng — sai khuôn G4"
    if moi != sap_text:
        sap_p.write_text(moi, encoding="utf-8", newline="\n")
    p = luu(out_dir, study, hd)
    return 0, f"đã lập {p.name} và ghi băm vào chứng chỉ khoá SAP, sha256 {hd['sha256_hop_dong']}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Hợp đồng SAP máy đọc (G4_SAP_CONTRACT_<mã>.json)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    g = sub.add_parser("ghi", help="lập/làm mới hợp đồng (+ băm vào chứng chỉ khoá SAP chưa ký)")
    g.add_argument("--study", required=True)
    g.add_argument("--suy-tu-ban-ky", action="store_true",
                   help="SAP đã ký trước khi có hợp đồng: chỉ lập tệp (sổ cái phải có phê duyệt G4 trùng nội dung)")
    g.add_argument("--goc-so-cai", type=Path, default=None,
                   help="gốc repo chứa sổ cái thật (cây chính) khi chạy ở worktree — chỉ đọc sổ cái")
    k = sub.add_parser("kiem", help="kiểm hợp đồng ↔ SAP hiện tại")
    k.add_argument("--study", required=True)
    k.add_argument("--json", action="store_true")
    k.add_argument("--goc-so-cai", type=Path, default=None,
                   help="gốc repo chứa sổ cái thật (cây chính) khi chạy ở worktree — chỉ đọc sổ cái")
    a = ap.parse_args(argv)
    if a.lenh == "ghi":
        ma, tb = ghi(a.study, suy_tu_ban_ky=a.suy_tu_ban_ky, goc_so_cai=a.goc_so_cai)
        print(("✓ " if ma == 0 else "⛔ ") + tb)
        return ma
    hd, loi = doc(BASE / "exports" / a.study, a.study, a.goc_so_cai)
    if a.json:
        print(json.dumps({"hop_le": hd is not None and not loi, "loi": loi,
                          "nguon": (hd or {}).get("nguon"), "tep_vang": bool((hd or {}).get("tep_vang")),
                          "sha256_hop_dong": (hd or {}).get("sha256_hop_dong")}, ensure_ascii=False, indent=2))
    else:
        for x in loi:
            print(f"⛔ {x}")
        if hd is not None and not loi:
            print(f"✓ hợp đồng hợp lệ ({hd.get('nguon')}{', suy tại chỗ' if hd.get('tep_vang') else ''}) — sha256 "
                  f"{hd.get('sha256_hop_dong')}")
    return 0 if hd is not None and not loi else 1


if __name__ == "__main__":
    sys.exit(main())
