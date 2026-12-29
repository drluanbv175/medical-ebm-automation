#!/usr/bin/env python3
"""
run_g7_auto.py — Cổng G7: Bản thảo IMRAD Skeleton

Đọc tất cả checkpoint G0-G6 → sinh bản thảo IMRAD đầy đủ (A8) cho nhà nghiên cứu:
  - Tiêu đề, tác giả, tóm tắt có cấu trúc (250 từ)
  - I. Giới thiệu (3 đoạn tự điền từ G0 evidence)
  - II. Phương pháp (7 mục tự điền từ G1+G2+G3+G4)
  - III. Kết quả (skeleton + placeholder rõ ràng [CẦN KẾT QUẢ THẬT]; có tóm tắt G6 hợp lệ ⇒ NHÁP chép
    nguyên văn số G6, mỗi dòng số mang nhãn đối chiếu — N16, 15/11/2026)
  - IV. Bàn luận (6 mục — 2 tự điền từ G0 PMIDs, 4 cần kết quả thật)
  - V. Kết luận + Lời cảm ơn + Khai báo
  - Tài liệu tham khảo (Vancouver, từ PMIDs G0)
  - Bảng tính số từ từng phần
  - Checklist CONSORT/STROBE/STARD/PRISMA (tự đánh dấu auto-filled vs [CẦN])
  - G7_checkpoint.json đầy đủ

Lệnh:
    python tools/run_g7_auto.py --study "SGLT2-HFpEF-2026"
    python tools/run_g7_auto.py --study "SGLT2-HFpEF-2026" \\
        --target-journal "Journal of the American College of Cardiology" \\
        --word-limit 3500

DOCX (vá 2026-07-15): xuất qua md2docx_vn.markdown_to_docx() — bảng Word THẬT
(không phải khối chữ monospace), cùng cỗ máy render đã dùng cho G10/gen_research_
docx.py. --target-journal khớp đúng tên (không phân biệt hoa/thường/dấu) với 1
trong các hồ sơ định dạng thật (font/lề/cách dòng) ở md2docx_vn.JOURNAL_PROFILES
("BMJ Open", "Tạp chí Y học Việt Nam", "Tạp chí Y Dược Thực hành 175" — thêm 19/11/2026, xác minh đủ 9
trường định dạng với thể lệ của tạp chí) — tên khác vẫn được chèn vào nội dung như
trước, chỉ không đổi định dạng. Hồ sơ là VÍ DỤ, bác sĩ PHẢI đối chiếu lại hướng
dẫn tác giả hiện hành của tạp chí đích trước khi nộp.

Nguyên tắc bất biến:
  - KHÔNG bịa kết quả thống kê
  - Mọi ô kết quả đều là [CẦN KẾT QUẢ THẬT] — trừ số CHÉP NGUYÊN VĂN từ tóm tắt G6 của đúng dataset khoá
    (không tính lại, không làm tròn lại; tự kiểm từng số; vẫn kèm nhãn chờ bác sĩ đối chiếu)
  - PMIDs từ G0 dùng làm seed tài liệu tham khảo (với ghi chú kiểm chứng toàn văn)
  - Cần bác sĩ kiểm chứng trước khi nộp
"""

import argparse
import csv
import importlib
import io
import json
import math
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
import unicodedata
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# Thêm thư mục gốc dự án vào sys.path
BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bang_kiem_bao_cao as BKC  # noqa: E402  (mục các bảng kiểm báo cáo, 29/12/2026)
import che_o_nho as CON  # noqa: E402  (quy tắc công bố ô nhỏ của SAP, 23/12/2026)
import chuan_trinh_bay as CTB  # noqa: E402  (vế không dấu của cụm nhấn mạnh, 25/12/2026)
import g7_quality_gate as G7Q  # noqa: E402  (hợp đồng CHẤT LƯỢNG riêng G7)
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung)
import hon_hop as HH  # noqa: E402  (thiết kế hỗn hợp, 17/11/2026)
import ket_cuc_consort as KCC  # noqa: E402  (CONSORT-Outcomes 2022 — chỉ số phân tích/cách tổng hợp, 15/12/2026)
import quet_dien_sai_kieu as QDSK  # noqa: E402  (quy ước số tiếng Việt — chốt «điền sai kiểu», 23/11/2026)
import rob_me as ROBME  # noqa: E402  (ROB-ME 2023 — PRISMA 2020 mục 21, 15/12/2026)
import skill_standards as S  # noqa: E402  (hằng chuẩn dùng chung — Helsinki, 04/10/2026)
import tieu_chi_ban_thao as TB  # noqa: E402  (K18 — thuật ngữ tác hại CONSORT 2025 mục 27, 05/12/2026)

# ════════════════════════════════════════════════════════════════════════════
# 1. HẰNG SỐ — CHECKLIST BÁO CÁO THEO CHUẨN
# ════════════════════════════════════════════════════════════════════════════

# Tên chuẩn báo cáo và tổng số mục CHÍNH THỨC theo design (số mục chính thức
# theo tên chuẩn, KHÔNG phải số dòng bảng — bảng có thể nhiều dòng hơn vì mục
# con chữ cái; xem generate_checklist() dùng len(items) làm mẫu số dòng thật).
# Vá 2026-07-17 (round 5): thêm "prediction" — TRƯỚC ĐÂY THIẾU HẲN, khiến một đề
# tài mô hình tiên lượng bị .get() fallback về STROBE (sai hoàn toàn chuẩn báo
# cáo) khi soạn bản thảo G7. run_g1_auto.py::REPORTING_STANDARDS["prediction"]
# đã đúng "TRIPOD+AI 2024" từ trước — file này (G7) giờ mới khớp.
REPORTING_CHECKLISTS: dict[str, tuple[str, int]] = {
    "rct":             ("CONSORT 2025",   30),
    "cohort":          ("STROBE 2007",    22),
    "cross_sectional": ("STROBE 2007",    22),
    "case_control":    ("STROBE 2007",    22),
    "diagnostic":      ("STARD 2015",     30),
    "sr_ma":           ("PRISMA 2020",    27),
    "prediction":      ("TRIPOD+AI 2024", 27),
    # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG, cùng khuôn vá
    # "prediction" 2026-07-17): "qualitative" TRƯỚC ĐÂY THIẾU HẲN — G7 fallback
    # về STROBE (sai hoàn toàn phương pháp luận) khi soạn bản thảo cho đề tài
    # định tính/hỗn hợp. SRQR (Standards for Reporting Qualitative Research,
    # O'Brien BC et al. Acad Med 2014;89(9):1245-1251) là chuẩn TỔNG QUÁT cho
    # định tính nói chung (COREQ hẹp hơn — chỉ phỏng vấn/nhóm tiêu điểm), đúng
    # theo doctrine nghien-cuu-dinh-tinh.md dòng 36. 21 mục chính thức.
    # SỬA 2026-07-30 (audit toàn diện G0-G10, G7-F5): nhãn TRƯỚC ĐÂY chỉ ghi
    # "SRQR 2014" trong khi REPORTING_STANDARDS['qualitative'] (dòng ~79 của
    # tools/run_g1_auto.py) đã ghi ĐẦY ĐỦ hơn "COREQ (phỏng vấn/nhóm tiêu
    # điểm) / SRQR (định tính nói chung)" — 2 cổng cùng thiết kế nhưng lệch
    # nhãn. 21 mục ở đây ĐÚNG là số mục SRQR thật (COREQ có 32 mục, một con số
    # khác hẳn) nên std_total_items GIỮ NGUYÊN — chỉ làm rõ CHUỖI HIỂN THỊ để
    # không ngụ ý bảng 21-mục này cũng thỏa COREQ.
    "qualitative":     ("SRQR 2014 (định tính nói chung; dùng COREQ nếu là "
                         "phỏng vấn/nhóm tiêu điểm)", 21),
    # THÊM 2026-07-23 (vòng lặp kiểm tra-hoàn thiện vòng 11, dimension
    # g6_g7_depth_and_artifact_map): "economic" (CHEERS 2022) — TRƯỚC ĐÂY
    # THIẾU HẲN dù kinh-te-y-te.md + dieu-phoi-nghien-cuu.md đã tuyên bố "G7
    # báo cáo CHEERS" từ trước — một đề tài có specialist_modules=['economic']
    # (phát hiện ở run_g1_auto.py::detect_specialist_modules) hoặc PIN
    # design_code='economic' trực tiếp đều rơi vào fallback "cohort"/STROBE
    # (sai hoàn toàn chuẩn báo cáo cho cấu phần kinh tế y tế). 28 mục chính
    # thức — xác minh trực tiếp Table 1, Husereau D et al. Value Health.
    # 2022;25(1):3-9. doi:10.1016/j.jval.2021.11.1351 (đọc PDF gốc, không suy
    # diễn từ trí nhớ huấn luyện).
    "economic":        ("CHEERS 2022",    28),
}

def _checklist_cho_thiet_ke(design_code: str) -> tuple:
    """(tên chuẩn, tổng số mục, danh sách mục) cho thiết kế — KHÔNG rơi lặng lẽ về STROBE/khuôn cohort.

    VÁ 04/10/2026 (soát từng cổng): ba chỗ dùng `.get(design_code, ("STROBE 2007", 22))` /
    `CHECKLIST_ITEMS.get(design_code, CHECKLIST_ITEMS["cohort"])` nên một thiết kế chưa có bảng (vd non_randomized → TREND,
    quality_improvement → SQUIRE 2.0, case_report → CARE, mixed_methods) bị đối chiếu bằng checklist STROBE mà không một
    dòng cảnh báo. Nay lấy TÊN chuẩn đúng từ skill_standards (nguồn dùng chung 13 thiết kế), để danh sách mục RỖNG và gắn
    «[CẦN BỔ SUNG DANH MỤC …]» vào tên ⇒ bản thảo mang ô chưa điền, G8-AUTO-04 giữ lại thay vì qua bằng checklist sai."""
    if design_code in REPORTING_CHECKLISTS and design_code in CHECKLIST_ITEMS:
        ten, tong = REPORTING_CHECKLISTS[design_code]
        return ten, tong, CHECKLIST_ITEMS[design_code]
    try:
        import skill_standards as _S  # noqa: PLC0415
        chuan = _S.reporting_standards_for(design_code)["primary"]
    except Exception:  # noqa: BLE001
        chuan = "chuẩn báo cáo theo thiết kế thật (tra EQUATOR)"
    print(f"  ⚠️  Chưa có danh mục checklist chi tiết cho thiết kế «{design_code}» — dùng tên chuẩn «{chuan}», "
          "KHÔNG thay bằng STROBE; bản thảo mang ô [CẦN …] tới khi bổ sung danh mục.")
    return f"{chuan} — [CẦN BỔ SUNG DANH MỤC CHI TIẾT CHO THIẾT KẾ {design_code}]", 0, []


# Mục bảng kiểm theo thiết kế: (mã, chuẩn đòi gì, cờ cũ «tự điền»). 29/12/2026: một nguồn cho G7 và G8, từng mục đã đọc
# cạnh nguyên văn chuẩn.
CHECKLIST_ITEMS: dict[str, list[tuple[str, str, bool]]] = BKC.CHECKLIST_ITEMS


# ════════════════════════════════════════════════════════════════════════════
# 2. HÀM TIỆN ÍCH — ĐỌC CHECKPOINT
# ════════════════════════════════════════════════════════════════════════════

def load_cp(path: Path) -> dict:
    """Đọc JSON checkpoint; trả về dict rỗng nếu file chưa tồn tại."""
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"  ⚠ Lỗi đọc {path.name}: {e}")
    return {}


def load_pubmed_raw(path: Path) -> dict:
    """Đọc G0_pubmed_raw.json để lấy metadata bài báo (tiêu đề, năm, tạp chí)."""
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def uu_tien_theo_sang_loc_g0(out_dir: Path, study: str, pmids: list[str]) -> list[str]:
    """PMID hạt giống của bản thảo theo SÀNG LỌC G0-T3 (`G0_TONG_HOP_BANG_CHUNG_<mã>.json`, 19/11/2026).

    Vì sao: bản cũ lấy 10 PMID đầu của MỌI nhánh `G0_pubmed_raw.json` — kể cả bài agent `tong-quan-y-van` đã sàng là
    LẠC ĐỀ — rồi chúng đi vào TLTK đề cương nộp; trục `trich_dan_tong_quan` của nhat_quan_xuyen_cong mới bắt được ở
    G10 («TLTK trích bài G0 đã sàng là lạc đề», đo trên giả lập trọn vòng có G0-T3). Nay: bỏ bài sàng «khong» (cả nhánh
    không lọc), xếp «truc_tiep» trước «gian_tiep» rồi bài chưa sàng; giữ thứ tự gốc trong cùng mức. Tệp tổng hợp
    vắng/hỏng ⇒ trả nguyên danh sách (hành vi cũ — không đoán)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    import g0_tong_hop as GT  # noqa: PLC0415

    pmids = DMT.bo_pmid_da_loai(out_dir, study, pmids)  # quyết định LOẠI của chủ nhiệm thắng mức liên quan đã sàng
    du, loi = GT.doc(out_dir, GT.TEP_TONG_HOP, study)
    if not du or loi:
        return pmids
    muc: dict[str, str] = {}
    for x in du.get("sang_loc") or []:
        if isinstance(x, dict) and x.get("pmid"):
            muc[str(x["pmid"]).strip()] = str(x.get("lien_quan") or "")
    for x in du.get("nguon_bo_sung") or []:
        if isinstance(x, dict) and x.get("pmid"):
            muc.setdefault(str(x["pmid"]).strip(), str(x.get("lien_quan") or ""))
    for x in du.get("sang_loc_khong_loc") or []:
        if isinstance(x, dict) and x.get("pmid"):
            muc[str(x["pmid"]).strip()] = "khong"
    hang = {"truc_tiep": 0, "gian_tiep": 1}
    return sorted((p for p in pmids if muc.get(p) != "khong"), key=lambda p: hang.get(muc.get(p, ""), 2))


_TABLE1_SKIP = {
    "record_id", "consent_date", "site_id", "complete_flag", "comments",
    "visit_date", "censor_date", "censor_reason", "protocol_deviation", "ltfu",
    "ae_description", "randomization_id", "allocation_date",
}
# Từ khóa nhận diện biến kết cục — không đưa vào Bảng 1 (đặc điểm NỀN)
_TABLE1_OUTCOME_KW = ("hosp", "death", "event", "outcome", "endpoint",
                      "readmit", "qol_score_6m", "ef_change")
# Form Name (đọc từ REDCap dictionary G5) KHÔNG thuộc "đặc điểm nền" —
# Admin (hành chính), Exposure (chính biến dùng để CHIA CỘT bảng, không nên
# là 1 dòng bên trong bảng), Outcomes (kết cục), Safety (biến cố AN TOÀN
# xảy ra TRONG theo dõi, không phải đặc điểm nền lúc vào nghiên cứu).
_TABLE1_EXCLUDE_FORMS = {"admin", "exposure", "outcomes", "outcome", "safety"}
# Mục (Section Header có hiệu lực, REDCap) MỞ ĐẦU bằng các nhãn này ⇒ biến kết cục / phơi nhiễm (biến chia cột) —
# không phải đặc điểm nền. Chỉ khớp TIỀN TỐ sau chuẩn hoá (NFC, chữ thường): câu chú thích có nhắc «phơi nhiễm» ở giữa
# không bị loại.
_TABLE1_SECTION_LOAI = ("kết cục", "outcome", "endpoint", "phơi nhiễm", "exposure", "can thiệp", "intervention")


def _muc_loai_khoi_bang1(muc: Optional[str]) -> bool:
    """Mục REDCap của biến là mục kết cục/phơi nhiễm (theo nhãn G5 gán) ⇒ không đưa vào Bảng 1 đặc điểm nền."""
    t = unicodedata.normalize("NFC", " ".join(str(muc or "").split())).casefold()
    return bool(t) and t.startswith(_TABLE1_SECTION_LOAI)


# Tên cột của từ điển REDCap — tiêu đề HIỂN THỊ (bản tải từ giao diện REDCap, cũng là tiêu đề run_g5_auto ghi) và
# tiêu đề API. Khớp ĐÚNG tên cột sau chuẩn hoá (chữ thường, gộp khoảng trắng), KHÔNG khớp chuỗi con: «Branching Logic
# (Show field only if...)» có chữ «field» nhưng không phải cột nhãn.
_COT_TU_DIEN_REDCAP: dict[str, tuple[str, ...]] = {
    "variable": ("variable / field name", "field_name", "variable"),
    "form":     ("form name", "form_name", "form"),
    "section":  ("section header", "section_header"),
    "type":     ("field type", "field_type"),
    "label":    ("field label", "field_label", "label"),
    "note":     ("field note", "field_note"),
    # 22/11/2026: nhãn giá trị («0, Chứng | 1, Can thiệp») — Bảng 1 gắn tên nhóm thay vì mã «0»/«1»
    "choices":  ("choices, calculations, or slider labels", "select_choices_or_calculations", "choices"),
}
# Khuôn CŨ của run_g5_auto (trước khi G5 ghi CSV chuẩn 18 cột — xem run_g5_auto.generate_csv): mọi trường nối bằng
# « / », tiêu đề mở đầu ĐÚNG chuỗi này. Chỉ nhận khuôn cũ khi tiêu đề BẮT ĐẦU bằng chuỗi này.
_TIEU_DE_KHUON_CU_G5 = "Variable / Form Name / Section Header / "
_COT_KHUON_CU_G5 = {"variable": 0, "form": 1, "section": 2, "type": 3, "label": 4, "note": 6}


def _chuan_ten_cot(ten: str) -> str:
    """Tên cột so được: bỏ BOM, gộp khoảng trắng, chữ thường."""
    return " ".join(str(ten or "").replace("﻿", "").split()).casefold()


def doc_tu_dien_redcap(path: Path) -> tuple[list[dict], str]:
    """(danh sách biến, lý do khi rỗng) — đọc REDCap data dictionary CSV của G5.

    Mỗi biến: {variable, label, form, section, section_hieu_luc, type, note} — `section` là ô Section Header của CHÍNH
    dòng đó (đúng như bản cũ), `section_hieu_luc` là mục REDCap biến thuộc về (header gần nhất phía trên, cùng biểu
    mẫu). Bỏ biến hành chính (`_TABLE1_SKIP`) và trường `descriptive` (REDCap: chỉ là chữ hiển thị, không mang dữ liệu).

    VÁ 15/11/2026 (N3, giả lập lần 2): bản cũ chọn dấu phân cách bằng phép thử «dòng đầu có « / » không» — mà mọi
    tiêu đề REDCap chuẩn đều có «Variable / Field Name» ⇒ luôn tách theo « / » và trả 0 biến (đo được trên đề tài giả
    lập lẫn từ điển thật của C1a). Hệ quả: khung Bảng 1 và khối biến Phương pháp luôn rỗng kèm thông điệp sai «chưa tìm
    thấy REDCap dictionary». Nay đọc bằng bộ đọc CSV chuẩn trên TOÀN văn bản (đúng nháy kép, dấu phẩy trong ô, ô xuống
    dòng — bản cũ tách theo từng dòng nên ô nhiều dòng làm lệch cột), nhận dấu phân cách «,», tab hoặc «;» CHỈ KHI
    tiêu đề có đúng cột tên trường; khuôn « / » cũ của G5 chỉ nhận khi tiêu đề mở đầu bằng `_TIEU_DE_KHUON_CU_G5`.
    Không nhận ra cột tên trường ⇒ trả rỗng kèm lý do, KHÔNG đoán vị trí cột.
    """
    path = Path(path)
    ten = path.name
    if not path.is_file():
        return [], (f"chưa tìm thấy REDCap dictionary từ G5 ({ten}) — chạy `run_g5_auto.py` trước để sinh "
                    "danh sách biến")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return [], f"không đọc được {ten} ({type(exc).__name__}) — kiểm tệp từ điển G5"

    hang: list[list[str]] = []
    cot: Optional[dict[str, Optional[int]]] = None
    if text.lstrip().startswith(_TIEU_DE_KHUON_CU_G5):
        cot = dict(_COT_KHUON_CU_G5)
        hang = [[p.strip() for p in dong.split(" / ")] for dong in text.splitlines() if dong.strip()][1:]
    else:
        for dau_phan_cach in (",", "\t", ";"):
            try:
                ds = [r for r in csv.reader(io.StringIO(text), delimiter=dau_phan_cach)
                      if any(o.strip() for o in r)]
            except csv.Error:
                continue
            if not ds:
                continue
            tieu_de = [_chuan_ten_cot(o) for o in ds[0]]
            vi_tri = {k: next((i for i, t in enumerate(tieu_de) if t in ten_hop_le), None)
                      for k, ten_hop_le in _COT_TU_DIEN_REDCAP.items()}
            if vi_tri["variable"] is not None:
                cot, hang = vi_tri, ds[1:]
                break
    if cot is None:
        return [], (f"{ten} không có cột «Variable / Field Name» (hoặc «field_name») của từ điển REDCap — "
                    "không đoán vị trí cột; kiểm tệp từ điển G5")

    def _o(dong: list[str], khoa: str) -> str:
        # Gộp khoảng trắng: ô nhiều dòng (nhãn REDCap được phép xuống dòng) không được làm vỡ dòng bảng/gạch đầu dòng.
        i = cot.get(khoa)
        return " ".join(dong[i].split()) if i is not None and i < len(dong) else ""

    variables = []
    form_dang, muc_dang = None, ""
    for dong in hang:
        var, form, muc = _o(dong, "variable"), _o(dong, "form"), _o(dong, "section")
        # REDCap: Section Header ghi ở trường MỞ ĐẦU mục và có hiệu lực tới header kế tiếp trong CÙNG biểu mẫu; sang
        # biểu mẫu khác thì hết. Tính trên MỌI dòng (kể cả dòng hành chính/descriptive bị bỏ — chúng vẫn mở mục).
        if form != form_dang:
            form_dang, muc_dang = form, ""
        if muc:
            muc_dang = muc
        if not var or var.lower() in _TABLE1_SKIP or _o(dong, "type").lower() == "descriptive":
            continue
        variables.append({
            "variable": var, "label": _o(dong, "label") or var, "form": form,
            "section": muc, "section_hieu_luc": muc_dang, "type": _o(dong, "type"), "note": _o(dong, "note"),
            "choices": _o(dong, "choices"),
        })
    if not variables:
        return [], f"{ten} không có biến dữ liệu nào (ngoài biến hành chính/trường mô tả)"
    return variables, ""


def load_redcap_dictionary(path: Path) -> list[dict]:
    """Danh sách biến của REDCap data dictionary G5 (rỗng khi vắng/không đọc được) — xem `doc_tu_dien_redcap`."""
    return doc_tu_dien_redcap(path)[0]


def build_table1_shell(redcap_vars: list[dict], exposure_hint: str = "", *, ly_do_vang: str = "",
                       n_theo_nhom: Optional[dict] = None) -> str:
    """
    Sinh khối Markdown Bảng 1 (đặc điểm nền) với MỘT DÒNG CHO MỖI BIẾN
    thật từ REDCap dictionary (G5) — không phải placeholder chung chung.
    Loại các biến kết cục (chỉ hiện ở Bảng 2/3) và biến hành chính.
    Loại thêm biến thuộc MỤC kết cục/phơi nhiễm (Section Header có hiệu lực — `_muc_loai_khoi_bang1`) khi đề tài đặt
    tên biểu mẫu riêng. `ly_do_vang`: lý do từ điển rỗng (`doc_tu_dien_redcap`) để in đúng. `n_theo_nhom`: {nhóm: n} chép từ tóm tắt
    G6 hợp lệ (`dung_ket_qua_tu_g6`) — đúng 2 nhóm thì điền tiêu đề cột; giá trị từng biến vẫn là ô [CẦN].
    """
    if not redcap_vars:
        # N3 (15/11/2026): nói ĐÚNG lý do rỗng (tệp vắng / không đọc được / thiếu cột tên trường) — bản cũ luôn in «chưa
        # tìm thấy REDCap dictionary» kể cả khi tệp có mà bộ đọc tách sai.
        ly_do = (ly_do_vang or "chưa tìm thấy REDCap dictionary từ G5; chạy `run_g5_auto.py` trước để sinh "
                 "danh sách biến").replace("[", "(").replace("]", ")")
        return (
            f"[CẦN KẾT QUẢ THẬT — {ly_do}]  \n"
            "*(Xem file Table1.docx — từ G6 02_tables.R)*"
        )
    rows = []
    for v in redcap_vars:
        var, label = v["variable"], v["label"]
        form = (v.get("form") or "").strip().lower()
        # SỬA: load_redcap_dictionary() đã đọc đúng cột Form Name (Admin/
        # Exposure/Outcomes/Safety/Demographics/Clinical/Comorbidity/Labs/
        # Meds) nhưng build_table1_shell() trước đây KHÔNG hề dùng trường
        # này để lọc — chỉ dựa whitelist tên biến tĩnh + từ khóa, nên biến
        # an toàn (ae_any/ae_grade/sae_any), biến PHƠI NHIỄM (chính biến
        # dùng để chia cột bảng — sglt2i_type/dose/start_date), và một số
        # biến kết cục không theo pattern đều lọt vào Bảng 1 "đặc điểm nền".
        # Nay lọc theo Form trước — mạnh và đáng tin hơn khớp từ khóa.
        if form in _TABLE1_EXCLUDE_FORMS:
            continue
        # N3 (15/11/2026): đọc được từ điển thật rồi mới lộ — đề tài đặt tên biểu mẫu riêng (C1a: phieu_khao_sat/lop_his,
        # không có form Exposure/Outcomes) thì biến kết cục/phơi nhiễm lọt vào «đặc điểm nền». Nay loại thêm theo MỤC
        # (Section Header có hiệu lực) MỞ ĐẦU bằng nhãn kết cục/phơi nhiễm mà G5 đã gán — khớp TIỀN TỐ, không khớp
        # chuỗi con («Kỳ vọng — … TRƯỚC phơi nhiễm» không phải mục phơi nhiễm).
        if _muc_loai_khoi_bang1(v.get("section_hieu_luc") or v.get("section")):
            continue
        combo = (var + " " + label).lower()
        # SỬA: substring "in" thô khớp nhầm — "event" là substring của
        # "prevention_counseling", "hosp" khớp trong "hospital_id",
        # "outcome" khớp trong "outcome_expectation_scale" — làm rớt nhầm
        # biến đặc điểm nền hợp lệ khỏi Bảng 1. Cùng loại lỗi đã sửa ở
        # G6's _score() — dùng token-boundary (ranh giới không phải chữ/số).
        # Lớp phòng thủ THỨ HAI cho các nguồn CSV không có cột Form/form rỗng.
        if any(re.search(r'(?<![a-z0-9])' + re.escape(kw) + r'(?![a-z0-9])', combo)
               for kw in _TABLE1_OUTCOME_KW):
            continue  # biến kết cục → thuộc Bảng 2/3, không phải Bảng 1
        rows.append(f"| {label.replace('|', '/')} (`{var}`) | [CẦN KẾT QUẢ THẬT] | [CẦN KẾT QUẢ THẬT] | [CẦN] |")
    if not rows:
        return (
            "[CẦN KẾT QUẢ THẬT — không phát hiện biến đặc điểm nền trong REDCap dictionary]  \n"
            "*(Xem file Table1.docx — từ G6 02_tables.R)*"
        )
    # N16 (15/11/2026): số người MỖI NHÓM chép nguyên văn từ tóm tắt G6 hợp lệ (khi có đúng 2 nhóm) — không tính lại.
    nhom = list((n_theo_nhom or {}).items())
    if len(nhom) == 2:
        (g_a, n_a), (g_b, n_b) = nhom
        header = (f"| Biến | Nhóm `{g_a}` (N={_so_g6(n_a)}) | Nhóm `{g_b}` (N={_so_g6(n_b)}) | p / SMD |\n"
                  "|---|---|---|---|")
    else:
        header = (
            "| Biến | Nhóm 1 (N=[CẦN]) | Nhóm 2 (N=[CẦN]) | p / SMD |\n"
            "|---|---|---|---|"
        )
    footer = (
        f"\n\n*Bảng 1 có {len(rows)} biến — tự sinh từ REDCap dictionary (G5). "
        "Điền số liệu thật bằng `scripts/run_analysis_cli.py` (G6) — KHÔNG tự điền ước tính.*"
    )
    return header + "\n" + "\n".join(rows) + footer


def build_bias_control_block(bias_controls: list) -> str:
    """STROBE mục 9 (Bias) — dựng đoạn văn + bảng Methods §6b.

    Hai nguồn, ưu tiên quyết định ĐÃ CHỐT:
    - sổ sai lệch nhóm nghiên cứu chốt ở thiết kế (`gate_params.G1.bias_controls`, mỗi mục {sai_lech, bien_phap,
      chieu} — `bang_sai_lech_chot_g7`) ⇒ bảng ba cột nguồn sai lệch · biện pháp kiểm soát · chiều tác động có thể có
      (23/11/2026: trước đây bản thảo luôn in bảng khuôn chung theo thiết kế dù đề tài đã chốt sổ — «Selection bias |
      Chọn mẫu đại diện…» không phải sai lệch của đề tài; ô vắng của một mục ⇒ [CẦN] nói rõ thiếu gì);
    - chưa chốt sổ ⇒ ô [CẦN…], khuôn theo thiết kế của checkpoint G1 (BIAS_CONTROLS) chỉ là GỢI Ý trong ô (23/12/2026,
      đọc như phản biện: bản thảo in «Làm mù người tham gia (nếu khả thi)», «tipping-point sensitivity» như việc đã làm
      ở thử nghiệm không làm mù, không có phân tích đó — lời khai sai).
    Rỗng → [CẦN] như cũ."""
    if not bias_controls:
        return "[CẦN — liệt kê nguồn sai lệch tiềm ẩn theo thiết kế + biện pháp kiểm soát tương ứng]"
    if all(isinstance(x, dict) for x in bias_controls):
        def o(x: dict, k: str, viec: str) -> str:
            return _gia_tri_chot(x.get(k)).rstrip(". ").replace("|", "/") or _o_can(viec)

        hang = "\n".join(f"| {o(x, 'sai_lech', 'tên nguồn sai lệch')} | {o(x, 'bien_phap', 'biện pháp kiểm soát')} | "
                         f"{o(x, 'chieu', 'chiều tác động có thể có lên ước lượng')} |" for x in bias_controls)
        return ("Các nguồn sai lệch tiềm ẩn nhóm nghiên cứu đã xác định ở thiết kế, biện pháp kiểm soát từng nguồn và "
                "chiều tác động có thể có lên ước lượng:  \n\n"
                "| Nguồn sai lệch | Biện pháp kiểm soát | Chiều tác động có thể có |\n"
                "|---|---|---|\n"
                f"{hang}")
    goi_y = "; ".join(str(x[0]) for x in bias_controls)
    return ("[CẦN — từng nguồn sai lệch có thể có của chính nghiên cứu này và biện pháp ĐÃ làm, chốt ở "
            f"gate_params.G1.bias_controls; gợi ý theo thiết kế: {goi_y}]")


#: chuẩn báo cáo có mục riêng về nỗ lực xử lý sai lệch (STROBE mục 9) ⇒ bản thảo phải có đoạn này; chuẩn khác (CONSORT,
#: STARD, TRIPOD+AI, PRISMA, SRQR) đã có mục của mình cho từng biện pháp ⇒ chỉ in khi đề tài đã chốt sổ sai lệch
THIET_KE_CO_MUC_SAI_LECH = ("cohort", "case_control", "cross_sectional", "non_randomized")


def muc_sai_lech_g7(bias_controls: Optional[list], design_code: str, bien_phap: str = "") -> list:
    """Các dòng của Phương pháp §6b; [] khi chuẩn báo cáo không đòi và đề tài chưa chốt sổ sai lệch.

    `bien_phap` (24/12/2026): biện pháp kiểm soát sai lệch chủ nhiệm đã khai thành câu (`bias_controls` dạng chữ ở
    study_meta — khoá đề cương dùng) ⇒ chép nguyên lời khai khi chưa có sổ từng nguồn. Bảng khuôn chung theo thiết kế
    trước đây làm STARD 13a, TRIPOD+AI 14 và PRISMA 9 «đạt» dù bản thảo không nói gì về chính nghiên cứu này; bỏ bảng
    đó mà không chép lời khai thì bản thảo lại thiếu điều đề tài ĐÃ khai."""
    da_chot = bool(bias_controls) and all(isinstance(x, dict) for x in bias_controls or [])
    if not da_chot and bien_phap:
        return [f"**§6b Kiểm soát sai lệch (Bias):** Các biện pháp định trước của nghiên cứu gồm: "
                f"{_ha_chu_dau(bien_phap.rstrip('. '))}.  ", ""]
    if not da_chot and design_code not in THIET_KE_CO_MUC_SAI_LECH:
        return []
    # VÁ 04/10/2026 (G7-10): «STROBE mục 9» chỉ đúng cho thiết kế quan sát theo STROBE — bản cũ in cho MỌI thiết kế.
    return ["**§6b Kiểm soát sai lệch (Bias)"
            + (" — STROBE mục 9" if design_code in ("cohort", "case_control", "cross_sectional") else "") + ":**  ",
            build_bias_control_block(bias_controls or []), ""]


def bang_sai_lech_chot_g7(out_dir: Path) -> list:
    """Sổ sai lệch đã chốt ở thiết kế (`gate_params.G1.bias_controls`; vắng thì khoá phẳng `bias_controls` của
    study_meta): chỉ các mục dạng {sai_lech, …} có tên nguồn sai lệch. Không có ⇒ [] (bộ sinh dùng khuôn theo thiết kế)."""
    meta = _doc_meta_g7(Path(out_dir))
    g1 = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta.get("gate_params"), dict) else {}
    ds = g1.get("bias_controls") if isinstance(g1, dict) and isinstance(g1.get("bias_controls"), list) \
        else meta.get("bias_controls")
    return [x for x in ds if isinstance(x, dict) and _gia_tri_chot(x.get("sai_lech"))] if isinstance(ds, list) else []


def _var_line(v: dict) -> str:
    """Định dạng 1 biến CRF thành 1 dòng bullet: `tên` — nhãn (ghi chú nếu có)."""
    note = f" *({v['note']})*" if v.get("note") else ""
    return f"- `{v['variable']}` — {v['label']}{note}"


def build_exposure_outcome_blocks(redcap_vars: list[dict]) -> dict:
    """
    Từ REDCap dictionary (G5) THẬT, dựng 3 khối Markdown dùng cho Methods
    §3 (Phơi nhiễm/Can thiệp) và §4 (Kết cục) — thay vì [CẦN] trống hoàn
    toàn. Biến kết cục CHÍNH/PHỤ được phân theo cột "Section Header" mà
    G5 đã gán thật (vd "Kết cục chính" / "Kết cục phụ") — KHÔNG tự đoán
    khi dictionary không có tín hiệu đó (giữ [CẦN] cho phần không chắc).
    Trả về {} nếu chưa có REDCap dictionary (G5 chưa chạy).
    """
    if not redcap_vars:
        return {}

    exposure_vars = [v for v in redcap_vars if (v.get("form") or "").strip().lower() == "exposure"]
    outcome_vars  = [v for v in redcap_vars if (v.get("form") or "").strip().lower() in ("outcomes", "outcome")]

    exposure_block = (
        "\n".join(_var_line(v) for v in exposure_vars)
        if exposure_vars else
        "[CẦN mô tả chi tiết từ PICO I — chưa tìm thấy biến form 'Exposure' trong REDCap dictionary G5]"
    )

    primary_vars, secondary_vars, other_vars = [], [], []
    for v in outcome_vars:
        section = (v.get("section") or "").lower()
        if "chính" in section or "primary" in section:
            primary_vars.append(v)
        elif "phụ" in section or "secondary" in section:
            secondary_vars.append(v)
        else:
            other_vars.append(v)

    if primary_vars:
        outcome_primary_block = "\n".join(_var_line(v) for v in primary_vars)
    else:
        outcome_primary_block = (
            "[CẦN — từ SAP §2: tên biến, cách đo, đơn vị, thời điểm đo "
            "(REDCap dictionary G5 chưa gắn Section Header 'Kết cục chính' cho biến nào)]"
        )

    if secondary_vars or other_vars:
        outcome_secondary_block = "\n".join(_var_line(v) for v in (secondary_vars + other_vars))
    else:
        outcome_secondary_block = "[CẦN — liệt kê từ SAP §2]"

    exposure_compact = (
        "; ".join(v["label"] for v in exposure_vars) if exposure_vars
        else "[CẦN — từ PICO I: tên/liều/thời gian can thiệp hoặc phơi nhiễm]"
    )
    outcome_primary_compact = (
        "; ".join(v["label"] for v in primary_vars) if primary_vars
        else "[CẦN — từ SAP §2, tiêu định nghĩa rõ]"
    )
    outcome_secondary_compact = (
        "; ".join(v["label"] for v in (secondary_vars + other_vars)) if (secondary_vars or other_vars)
        else "[CẦN]"
    )

    return {
        "exposure_block": exposure_block,
        "outcome_primary_block": outcome_primary_block,
        "outcome_secondary_block": outcome_secondary_block,
        "exposure_compact": exposure_compact,
        "outcome_primary_compact": outcome_primary_compact,
        "outcome_secondary_compact": outcome_secondary_compact,
        "n_exposure_vars": len(exposure_vars),
        "n_outcome_vars": len(outcome_vars),
    }


def build_pmid_meta(pubmed_raw: dict) -> dict:
    """
    Xây dựng dict PMID → {title, year, journal} từ pubmed_raw.
    pubmed_raw có cấu trúc {sr_ma: [...], rct: [...], guideline: [...], observational: [...]}
    """
    meta: dict[str, dict] = {}
    for category_articles in pubmed_raw.values():
        if not isinstance(category_articles, list):
            continue
        for art in category_articles:
            pmid = str(art.get("pmid", "")).strip()
            if pmid:
                # 05/12/2026: khoá có mặt nhưng giá trị None (bài chỉ có MedlineDate) ⇒ `str(None)` = «None» lọt vào
                # bản thảo («năm None») ⇒ rỗng thật để bên dùng tự in ô chờ.
                meta[pmid] = {
                    "title":   art.get("title") or "",
                    "year":    str(art.get("year") or ""),
                    "journal": art.get("journal") or "",
                    # 22/12/2026 (L39): G0 đã lưu tên tác giả mà bản thảo vẫn in «[Tác giả] et al.»
                    "authors": art["authors"].strip().rstrip(".") if isinstance(art.get("authors"), str) else "",
                    "url":     art.get("url", f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"),
                }
    return meta


# ════════════════════════════════════════════════════════════════════════════
# 2b. NHÁP KẾT QUẢ TỪ ĐẦU RA G6 (N16, giả lập lần 2 — 15/11/2026)
# ════════════════════════════════════════════════════════════════════════════
# Trước bản này mục Kết quả LUÔN là khung trống (15 ô [CẦN KẾT QUẢ THẬT]) kể cả khi G6 đã phân tích trên dữ liệu khoá
# — tác giả phải tự chép tay từng số. Nay: tóm tắt G6 HỢP LỆ (đúng dataset khoá) ⇒ dựng NHÁP Kết quả bằng cách CHÉP
# NGUYÊN VĂN số của G6 — không tính lại, không làm tròn lại, không đổi dấu thập phân; phần G6 không có ⇒ vẫn [CẦN…].
# Mỗi dòng số mang nhãn đối chiếu sát bên (R5 của guardrail nhận ô «[CẦN KẾT QUẢ THẬT» trong cửa sổ ±80 ký tự quanh
# ước lượng): số đã là số THẬT của G6 nhưng bác sĩ CHƯA đối chiếu — đối chiếu xong mới xoá nhãn và đặt results_final.
NHAN_DOI_CHIEU_G6 = "[CẦN KẾT QUẢ THẬT — đối chiếu G6]"
#: Tên công cụ AI, dùng chung cho phần Phương pháp và phần Khai báo. ICMJE (bản cập nhật tháng 1/2026): AI dùng để làm
#: nghiên cứu, thu thập hay phân tích số liệu, vẽ hình thì tả ở phần Phương pháp (mục II.A.4, IV.A.3.d); dùng khi viết
#: thì nêu ở Lời cảm ơn (II.A.3); khai ở cả bài lẫn thư gửi, nêu công cụ nào và để làm gì (V, V.A).
CONG_CU_AI = "công cụ trí tuệ nhân tạo EBM Copilot (nền Claude, Anthropic)"
#: 29/12/2026: câu cũ thiếu soạn kế hoạch phân tích, viết và chạy mã phân tích, là hai việc AI làm ở G4 và G6
VIEC_CUA_AI = ("tìm kiếm y văn, đề xuất thiết kế, soạn hồ sơ đạo đức, tính cỡ mẫu, soạn kế hoạch phân tích, viết và chạy "
               "mã phân tích số liệu, dựng khung bản thảo")
# Khoá của tóm tắt Python CLI (run_stats_analysis.py) mang ước lượng; tóm tắt khối cuối 03_analysis.R chỉ có n_total.
_KHOA_UOC_LUONG_G6 = ("primary_outcome", "poisson_pr", "ordinal", "survival", "multivariate", "ty_le", "dac_thu",
                      "pls_sem")
# Một số trong văn bản: không dính chữ/số phía trước (G6, sha256, q1_…), không dính chữ phía sau; dấu chấm cuối câu
# không làm số «biến mất» («N = 218.» vẫn tách được 218).
_SO_RE = re.compile(r"(?<!\w)(?<!\d\.)-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?!\w)(?!\.\d)")


# Ô chờ người thật mà G6 tự ghi trong chuỗi của nó («[CẦN BÁC SĨ/THỐNG KÊ VIÊN XÁC NHẬN CHIỀU DIỄN GIẢI …]», «[CẦN
# BIOSTATISTICIAN …]», «[TODO …]»). So trên bản NFC, không phân biệt hoa thường.
_O_CHO_G6_RE = re.compile(r"\[\s*(?:CẦN|REQUIRE_HUMAN|TODO)", re.IGNORECASE)


def _gop_mot_dong(s: Any) -> str:
    """Gộp mọi khoảng trắng (kể cả xuống dòng — dòng trống làm ô [CẦN …] «không đóng trong đoạn») về một dấu cách."""
    return " ".join(unicodedata.normalize("NFC", str(s if s is not None else "")).split())


def _ngoac_can_bang(t: str) -> bool:
    """Ngoặc vuông cân và không bao giờ đóng trước khi mở — điều kiện để giữ nguyên ngoặc khi lồng trong một ô [CẦN …]
    (g7_quality_gate._khoi_can đếm độ lồng, nên ô lồng cân vẫn là MỘT ô đã đóng)."""
    sau = 0
    for c in t:
        if c == "[":
            sau += 1
        elif c == "]":
            sau -= 1
            if sau < 0:
                return False
    return sau == 0


def _trong_o(s: Any, toi_da: int = 220) -> str:
    """Chuỗi G6 nhúng VÀO TRONG một ô [CẦN …] của G7 (lỗi, cảnh báo, lý do): gộp một dòng, ngoặc vuông → ngoặc tròn
    (ngoặc lạ làm ô không đóng — lỗi cấu trúc G7-AUTO-05), «|» → «/», cắt bớt khi quá dài. Đổi ngoặc ở ĐÂY an toàn vì
    ô ngoài của G7 đã là ô chờ người thật — bộ đếm G7/G8 vẫn bắt."""
    t = _gop_mot_dong(s).replace("[", "(").replace("]", ")").replace("|", "/")
    return t if len(t) <= toi_da else t[: toi_da - 1] + "…"


def _nguyen_van_trong_o(s: Any) -> str:
    """Chuỗi G6 chép NGUYÊN VĂN vào trong một ô [CẦN …] của G7 — KHÔNG cắt (cắt giữa câu làm cụt caveat của G6, vd
    phần TOST của diễn giải equivalence). Giữ ngoặc vuông khi cân (ô [CẦN …] của G6 lồng bên trong vẫn hiện nguyên);
    lệch thì đổi sang ngoặc tròn để ô ngoài luôn đóng. «|» → «/» (an toàn cả khi nằm trong ô bảng)."""
    t = _gop_mot_dong(s).replace("|", "/")
    return t if _ngoac_can_bang(t) else t.replace("[", "(").replace("]", ")")


def _mot_dong(s: Any, toi_da: int = 220) -> str:
    """Chuỗi G6 đặt NGOÀI ô [CẦN …] (tên nhóm/biến/mô hình, tên phép kiểm, định nghĩa tỷ lệ, phương pháp…).

    SỬA 15/11/2026 (thẩm định PR #261): bản trước đổi «[» → «(» cho MỌI chuỗi, kể cả văn xuôi G6 nằm ngoài ô — ô
    người-thật của G6 («[CẦN BÁC SĨ/THỐNG KÊ VIÊN XÁC NHẬN CHIỀU DIỄN GIẢI …]») bị tẩy thành «(CẦN …)»: bác sĩ gỡ nhãn
    đối chiếu xong thì G7-AUTO-05/G8-AUTO-04 đếm 0 ô, cho qua (xanh giả). Nay chuỗi G6 có ô chờ người thật ⇒ bọc
    NGUYÊN VĂN, không cắt, trong một ô [CẦN THỐNG KÊ VIÊN …] của G7 — luôn là ô chờ cho tới khi người thật xử lý.
    Chuỗi không có ô chờ: gộp một dòng, ngoặc vuông → ngoặc tròn (chỉ là hình thức), «|» → «/», cắt khi quá dài."""
    t = _gop_mot_dong(s)
    if _O_CHO_G6_RE.search(t):
        return f"[CẦN THỐNG KÊ VIÊN — G6 ghi kèm ô chờ người thật: {_nguyen_van_trong_o(t)}]"
    t = t.replace("[", "(").replace("]", ")").replace("|", "/")
    return t if len(t) <= toi_da else t[: toi_da - 1] + "…"


def _loi_van(s: Any) -> str:
    """Câu văn G6 ghi (cảnh báo, ghi chú, lý do, phương pháp, danh sách hiệp biến): chép trọn. 25/12/2026: bài giai thừa có
    bảy câu đứt giữa chữ vì giới hạn 200–320 ký tự, trong đó câu bị cắt là lời dặn cách đọc kết quả; `_mot_dong` chỉ còn
    cắt tên ngắn đặt trong ô bảng."""
    return _mot_dong(s, 4000)


def _ds_bien(ten: Any) -> str:
    """Danh sách tên cột trong câu văn: mỗi tên một cặp nháy ngược để bản nộp đổi ra nhãn của biến."""
    return ", ".join(f"`{_mot_dong(x, 80)}`" for x in ten or [])


def _phuong_phap_g6(kq: dict, dau_cau: bool = False) -> str:
    """Câu phương pháp của phân tích đặc thù, trọn mệnh đề. 24/12/2026 (đọc bài liên quan di truyền như phản biện): bản cũ
    cắt cứng ở 200–420 ký tự nên câu trong bài đứt giữa chữ và kết bằng «…», người đọc không biết phần nào bị bỏ. Đứng
    giữa câu (mặc định) ⇒ hạ chữ đầu, trừ tên riêng («Cox», «Fine–Gray»); `dau_cau` ⇒ viết hoa chữ đầu. Tên cột trong câu
    do G6 ghi sẵn trong nháy ngược; đoán tên cột ở đây từng làm «nhóm can thiệp» hỏng khi đề tài có cột `can`."""
    # «(= MASS::glm.nb)» là tên hàm để người làm phân tích đối chiếu, không phải chữ của bài báo
    t = re.sub(r" ?\(= [A-Za-z][\w.]*::[^()]*\)", "", _loi_van(kq.get("phuong_phap")))
    if len(t) > 900 and "; " in t[:900] and not t.startswith("[CẦN"):
        t = t[:900].rsplit("; ", 1)[0]
    if dau_cau:
        return CTB.hoa_dau(t)
    return _ha_chu_dau(t)


def _dong_canh_bao_g6(*nguon: Any, nhan: str = "G6 cảnh báo gắn với số ở trên") -> list[str]:
    """Mỗi cảnh báo G6 (chuỗi, hoặc danh sách chuỗi như `canh_bao`) ⇒ MỘT dòng «[CẦN THỐNG KÊ VIÊN — <nhãn>: …]» chép
    nguyên văn, đặt NGAY dưới số mà nó gắn với (THÊM 15/11/2026, thẩm định PR #261: EPV, ít cụm/SE sandwich thiên
    thấp, Brant giả định độc lập, tỷ lệ 0/1 không ước lượng được DE, thiếu scipy ⇒ KTC hẹp hơn SAP… trước đây bị bỏ
    âm thầm trong khi chính số đó được chép như số chính)."""
    dong: list[str] = []
    for x in nguon:
        for c in (x if isinstance(x, (list, tuple)) else [x]):
            if c is None or isinstance(c, (dict, bool)) or not str(c).strip():
                continue
            dong.append(f"[CẦN THỐNG KÊ VIÊN — {nhan}: {_nguyen_van_trong_o(c)}]  ")
    return dong


def _so_g6(v: Any) -> str:
    """Chép NGUYÊN VĂN một số của tóm tắt G6: không làm tròn, không đổi dấu thập phân — repr của float đúng là cách
    json.dumps ghi số đó vào tệp. Vắng ⇒ ô [CẦN]; không hữu hạn ⇒ ô [CẦN THỐNG KÊ VIÊN] (không in «nan»)."""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v) if math.isfinite(v) else "[CẦN THỐNG KÊ VIÊN — G6 ghi giá trị không hữu hạn]"
    if v is None or (isinstance(v, str) and not v.strip()):
        return "[CẦN KẾT QUẢ THẬT — G6 không ghi]"
    return _mot_dong(v)


def tach_cau_khoi_bang(van: str) -> str:
    """Chèn dòng trống giữa hàng cuối của bảng và câu đứng liền sau (ngoài khối mã): không có dòng trống, trình đọc
    markdown lấy câu ấy làm một hàng của bảng (25/12/2026: chín câu ở bốn bài nằm lọt trong ô đầu của bảng)."""
    ra: list[str] = []
    trong_ma = False
    for dong in van.split("\n"):
        if (not trong_ma and dong.strip() and not dong.lstrip().startswith("|") and ra
                and ra[-1].lstrip().startswith("|")):
            ra.append("")
        trong_ma ^= dong.lstrip().startswith("```")
        ra.append(dong)
    return "\n".join(ra)


def _ngay_g6(v: Any) -> str:
    """Ngày của một mốc: số nguyên in không phần thập phân (25/12/2026: bảng của bài báo cáo ca in «168,0 (0,0)»)."""
    return _so_g6(v) + ("⟦0⟧" if isinstance(v, float) and v.is_integer() else "")


def _p_g6(v: Any) -> str:
    """p của G6 nguyên văn. G6 làm tròn về 0 (N15) ⇒ in theo ngưỡng «< 0,001»: G6 làm tròn p từ bốn chữ số trở lên nên p
    bằng 0 trong tệp luôn nhỏ hơn 0,001. 26/12/2026: trước đó để ô chờ người tự viết lại đúng câu mà ô đã nêu sẵn."""
    s = _so_g6(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0:
        s += "⟦k⟧"
    elif isinstance(v, float) and 0.001 <= v < 1 and "e" not in s:
        # 24/12/2026: p = 0,00145 in «0,0015» rồi bản nộp làm tròn lần nữa thành 0,002, trong khi bản diễn giải ghi 0,001 —
        # một ước lượng mang hai giá trị p. Làm tròn hai lần cho kết quả khác thì in thẳng ba chữ số từ số gốc
        ba = Decimal("0.001")
        mot_lan = Decimal(s).quantize(ba, rounding=ROUND_HALF_UP)
        hai_lan = Decimal(repr(round(v, 4))).quantize(ba, rounding=ROUND_HALF_UP)
        s += "⟦3⟧" if mot_lan != hai_lan else ""
    return s


def _ci_g6(ci: Any) -> str:
    """KTC 95% của G6 dạng «thấp–cao», số nguyên văn."""
    if isinstance(ci, (list, tuple)) and len(ci) == 2:
        return f"{_so_g6(ci[0])}–{_so_g6(ci[1])}"
    return "[CẦN KẾT QUẢ THẬT — G6 không ghi KTC]"


#: số của văn bản NHÁP: nhóm nghìn kiểu Việt («2.382.054,5455»), thập phân dấu phẩy («0,2481» — sau `hien_so_g6`) hoặc
#: dấu chấm (nguyên văn G6) — một số là MỘT chuỗi, không tách «0,2481» thành «0» và «2481»
_SO_NHAP_RE = re.compile(r"(?<!\w)(?<!\d[.,])-?(?:\d{1,3}(?:\.\d{3}){2,}(?:,\d+)?|\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)"
                         r"(?!\w)(?![.,]\d)")


def _so_trong_van_ban(text: str) -> list[str]:
    """Các số của văn bản NHÁP, sau khi bỏ ô [CẦN …] (chỉ dẫn, không phải kết quả) và cụm cố định «95% CI»."""
    than = G7Q.strip_placeholder_blocks(re.sub(r"⟦[%phnzk0-9]⟧", "", text or ""))
    than = re.sub(r"95\s*%\s*CI", "CI", than)
    return _SO_NHAP_RE.findall(than)


def _dang_viet_so_g6(chuoi: str) -> str:
    """Cách `hien_so_g6` in MỘT số nguyên văn G6 («0.6932469446923869» ⇒ «0,6932», «-0.0187» ⇒ «-0,0187»; số nguyên
    giữ nguyên) — để tự kiểm nhận cả bản nháp đã đổi quy ước mà vẫn lộ số làm tròn lại/tính lại."""
    if "e" in chuoi.lower():
        return QDSK.viet_so_mu(chuoi).lstrip("<> ")  # token số của «< 0,0001»
    if "." not in chuoi:
        # số nguyên từ 5 chữ số in nhóm nghìn (K11, `viet_hoa_so`) — «79845» ⇒ «79.845»
        return QDSK.viet_so(int(chuoi)) if re.fullmatch(r"-?\d{5,}", chuoi) else chuoi
    le = min(len(chuoi.split(".")[1]), QDSK.LE_TOI_DA)
    return QDSK.viet_so(round(float(chuoi), le), le)


#: dấu in đặt NGAY SAU số nguyên văn của G6 (22/12/2026): ⟦%⟧ = tỷ lệ in phần trăm một chữ số lẻ, ⟦p⟧ = như trên nhưng
#: không kèm «%» (đầu mút thứ nhất của một khoảng), ⟦h⟧ = chênh lệch tính bằng điểm phần trăm (có thể âm), ⟦n⟧ =
#: ngưỡng định trước (phần trăm tròn không in «,0»), ⟦k⟧ = p làm tròn về 0 (in «< 0,001»), ⟦0⟧…⟦9⟧ = số chữ số lẻ khi
#: in. Số trong bản nháp vẫn là nguyên văn tệp G6 cho tới khi tự kiểm chạy xong; dấu chỉ được đổi ở `hien_so_g6`
_DAU_IN_RE = re.compile(r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)⟦([%phnzk0-9])⟧")
#: cả chuỗi là một số viết một dấu chấm, như `_so_g6` chép từ tệp G6
_MOT_SO_RE = re.compile(r"\s*-?\d+\.\d+\s*")


def _in_theo_dau(m: "re.Match[str]") -> str:
    """Một số nguyên văn kèm dấu in ⇒ chuỗi in ra; số khác không mà làm tròn thành không ⇒ «< 0,1%» hoặc giữ nguyên văn
    (`viet_hoa_so` in tới bốn chữ số lẻ) — không bao giờ in một tỷ lệ/ước lượng khác không thành «0»."""
    x, d = float(m.group(1)), m.group(2)
    if d == "k":
        return "< 0,001"
    if d == "z":  # 24/12/2026: chênh lệch mà 0 là giá trị lý tưởng (hiệu chuẩn chung) in «0,000», không in «< 0,0001»
        return QDSK.viet_so(abs(round(x, 3)) if not round(x, 3) else round(x, 3), 3)
    if d == "n":
        return QDSK.viet_so(round(x * 100, 1), 0 if round(x * 100, 6).is_integer() else 1) + "%"
    if d == "h":  # 27/12/2026: cận trên 0,027 điểm phần trăm từng in «−15,9–< 0,1»; thêm chữ số lẻ cho tới khi khác 0
        pt = [(i, (Decimal(m.group(1)) * 100).quantize(Decimal(1).scaleb(-i), rounding=ROUND_HALF_UP))
              for i in (1, 2, 3)]
        so_le, so = next((c for c in pt if c[1]), pt[0])
        return QDSK.viet_so(float(so), so_le)
    if d in "%p":
        pt = round(x * 100, 1)
        return ("< 0,1" if not pt and x else QDSK.viet_so(pt, 1)) + ("%" if d == "%" else "")
    le = int(d)
    if not le and x.is_integer():
        return QDSK.viet_so(int(x))
    return m.group(1) if x and not round(x, le) else QDSK.viet_so(round(x, le), le)


def hien_so_g6(dong: Any) -> Any:
    """Số G6 đã qua tự kiểm NGUYÊN VĂN (`kiem_so_trich_g6`) ⇒ đổi sang quy ước văn bản tiếng Việt để in vào bản thảo:
    dấu phẩy thập phân, tối đa 4 chữ số lẻ (chốt «điền sai kiểu» Q3/Q4, 23/11/2026 — trước đây bản thảo in
    «0.6932469446923869», «HR = 0.668 (95% CI 0.468–0.954)»). Tự kiểm vẫn chạy trên chuỗi nguyên văn — đổi SAU khi kiểm.
    22/12/2026: số kèm dấu in ⟦…⟧ in theo dấu (tỷ lệ ra phần trăm, ước lượng ba chữ số lẻ). Nhận một chuỗi hoặc danh
    sách dòng."""
    if isinstance(dong, str):
        # 24/12/2026: số in theo dấu từ năm chữ số lẻ trở lên (hệ số rất nhỏ của mô hình dự báo) giữ nguyên qua
        # `viet_hoa_so`, vốn cắt còn bốn chữ số — β = 0,0003305 của NT-proBNP từng in «0,0003», người đọc tính lại nguy cơ
        # sai tới một phần mười hệ số
        giu: list[str] = []

        def _mot(m: "re.Match[str]") -> str:
            chu = _in_theo_dau(m)
            if m.group(2) in "56789" and re.fullmatch(r"-?\d+,\d{5,}", chu):
                giu.append(chu)
                return f"\x00{'x' * len(giu)}\x00"
            return chu

        # 26/12/2026: số kèm dấu in đã mang dấu phẩy khi tới `viet_hoa_so`, nên dòng mất bằng chứng «máy viết dấu chấm thập
        # phân»: hàng «| nhom | 2.345 | 1.234–4.567 | 0.00145⟦3⟧ |» in «2.345», người đọc Việt hiểu là hơn hai nghìn
        # 27/12/2026: gọi trên đúng MỘT số nguyên văn thì không còn chữ nào quanh nó làm bằng chứng, «1.746» in nguyên dấu
        # chấm; số trần viết một dấu chấm ở đây luôn là số máy chép từ tệp G6
        ra = "\n".join(QDSK.viet_hoa_so(_DAU_IN_RE.sub(_mot, d), bang_chung=bool(_MOT_SO_RE.fullmatch(d)) or any(
            QDSK.khong_the_nhom_nghin(m.group(1)) for m in _DAU_IN_RE.finditer(d))) for d in dong.split("\n"))
        ra = re.sub(r"= (?=< \d)", "", ra)
        return re.sub(r"\x00(x+)\x00", lambda m: giu[len(m.group(1)) - 1], ra)
    return [hien_so_g6(x) if isinstance(x, str) else x for x in dong]


def _phan_tram_in(co: set) -> set:
    """Các phần trăm mà `hien_so_g6` in từ tỷ lệ nguyên văn 0–1 của tệp G6 (một chữ số lẻ, không kèm «%»)."""
    ra = set()
    for s in co:
        try:
            x = float(s)
        except ValueError:
            continue
        if "." in s and 0 <= x <= 1 or s in ("0", "1"):
            ra.add(QDSK.viet_so(round(x * 100, 1), 1))
    return ra


def kiem_so_trich_g6(van_ban_nhap: str, van_ban_json: str) -> list[str]:
    """Các số trong bản NHÁP KHÔNG có nguyên văn trong tệp tóm tắt G6 (rỗng = mọi số đều chép đúng).

    So CHUỖI số, không so giá trị: 0.25 ≠ 0.2481, 1.85 ≠ 1.853 — làm tròn lại hay tính lại đều lộ ra. Giới hạn: một
    số bịa trùng tình cờ với một số bất kỳ trong tệp G6 sẽ không bị bắt — phép tự kiểm này canh BỘ DỰNG, không thay
    việc bác sĩ đối chiếu (nhãn đối chiếu vẫn bắt buộc)."""
    co = set(_SO_RE.findall(van_ban_json or ""))
    # Thêm cách ghi CHUẨN của chính các giá trị đã nạp (repr — đúng cách `_so_g6` chép): tệp ghi ensure_ascii hay ghi
    # số kiểu khác (vd «0.24810») vẫn so đúng GIÁ TRỊ đã đọc; làm tròn lại/tính lại vẫn lộ.
    try:
        co |= set(_SO_RE.findall(json.dumps(json.loads(van_ban_json or "null"), ensure_ascii=False)))
    except (ValueError, TypeError):
        pass
    # 23/11/2026: bản nháp in số theo quy ước tiếng Việt SAU tự kiểm (`hien_so_g6`) — nhận đúng cách in đó của chính
    # các số nguyên văn, không nhận số làm tròn khác (0,25 ≠ 0,2481)
    co |= {_dang_viet_so_g6(x) for x in co}
    # 22/12/2026: tỷ lệ đã in phần trăm («63/81 = 77,8% (95% CI 67,4–85,5%)») — nhận ĐÚNG phần trăm một chữ số lẻ của một
    # tỷ lệ nguyên văn, chỉ ở vị trí có «%»; phần trăm lệch vẫn lộ
    pt = _phan_tram_in(co)
    if co & {"0", "0.0"}:  # p làm tròn về 0 của tệp G6 in thành «< 0,001» (`_in_theo_dau`)
        van_ban_nhap = re.sub(r"< 0,001(?!\d)", "", van_ban_nhap or "")
    van_ban_nhap = re.sub(r"(?<![\w.,])(\d{1,3},\d)(?=%|–\d{1,3},\d%)", lambda m: "" if m.group(1) in pt else m.group(0),
                          re.sub(r"95\s*%\s*CI|(?<=[Kk]hoảng dự báo )95\s*%", "CI", van_ban_nhap or ""))
    # chuỗi G6 ĐÃ trình bày kiểu Việt («0,079», «2.382.055» — khối kinh tế, `<gate>_ket_qua.md`) giữ nguyên một số
    co |= set(_SO_NHAP_RE.findall(van_ban_json or ""))
    return sorted({s for s in _so_trong_van_ban(van_ban_nhap) if s not in co})


def _tom_tat_g6_mot_tep(p: Path, ten: str, sha_khoa: str, moc_khoa: Any) -> tuple:
    """(lý do KHÔNG dùng được | None, tóm tắt, văn bản) cho MỘT tệp tóm tắt G6 — cùng luật cho tóm tắt chính
    (`doc_tom_tat_g6_hop_le`) và tóm tắt từng kết cục phụ (`dung_ket_cuc_phu_g6`): đọc được, là đối tượng JSON, sha256
    trùng bản khoá (vắng thì thời điểm sinh sau locked_at), n_total nguyên dương."""
    try:
        van_ban = p.read_text(encoding="utf-8")
        tt = json.loads(van_ban)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return f"{ten} không đọc được — không dựng Kết quả", None, ""
    if not isinstance(tt, dict):
        return f"{ten} không phải đối tượng JSON — không dựng Kết quả", None, ""
    dl = tt.get("data_lock") if isinstance(tt.get("data_lock"), dict) else {}
    sha_tt = str(dl.get("sha256") or tt.get("locked_data_sha256") or "").strip().lower()
    if sha_tt and sha_khoa:
        if sha_tt != sha_khoa:
            return (f"{ten} phân tích trên dataset KHÁC bản khoá hiện hành (sha256 lệch) — chạy lại phân tích, xoá tệp "
                    "cũ; không dựng Kết quả"), None, ""
    else:
        sinh = G7Q._thoi_diem(tt.get("generated"))
        if sinh is None or sinh < moc_khoa:
            return (f"{ten} không chứng minh được sinh từ bản khoá (thiếu sha256 so được và thời điểm sinh sau "
                    "locked_at) — không dựng Kết quả"), None, ""
    n = tt.get("n_total")
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        return f"{ten} không có n_total là số nguyên dương — không dựng Kết quả", None, ""
    return None, tt, van_ban


TEP_SAP_KET_QUA_G6 = "G6_SAP_ket_qua.json"   # chỉ mục của tools/chay_sap_g6.py (chạy trọn SAP — F3)
_GATE_PHAN_TICH_G6 = re.compile(r"G6(?:_[A-Za-z0-9_\-]+)?")


#: Sơ đồ luồng bản công bố (đã che ô nhỏ) — vẽ riêng, hình G6 giữ số đủ
HINH_LUONG_CONG_BO = "bieu-bang/g7-so-do-luong-cong-bo"


def hinh_cong_bo_g7(out_dir: Path, hinh: list, ve: bool = True) -> tuple[list, list, list]:
    """Hình được phép vào bản công bố theo quy tắc ô nhỏ của SAP (23/12/2026): (hình nhúng, [(tên, lý do không nhúng)],
    nhật ký). SAP không ghi quy tắc ⇒ giữ nguyên danh sách. Sơ đồ luồng có ô phải che ⇒ vẽ BẢN RIÊNG đã gộp và che từ
    cùng sổ sàng lọc; hình khác còn số dưới k người trong tệp số liệu, hoặc không có tệp đó ⇒ không nhúng, nêu lý do. `ve=False`: chỉ lấy nhật ký, không vẽ lại."""
    out_dir = Path(out_dir)
    mn = mat_na_g7(out_dir, out_dir.name)
    if mn["quy_tac"]["trang_thai"] != CON.CO:
        return hinh, [], []
    k, con_lai, giu, bo, nk = mn["quy_tac"]["nguong"], mn["quy_tac"]["phan_con_lai"], [], [], []
    for h in hinh:
        ten = str(h.get("mo_ta") or h.get("loai"))
        js = _doc_json_g7((out_dir / str(h["tep"])).with_suffix(".json"))
        if js.get("loai") == "so_do_luong" and mn["luong"]:
            if mn["luong"]["nhat_ky"]:
                try:
                    if ve:
                        import bieu_do_bao_cao as BB  # noqa: PLC0415 — chỉ nạp khi phải vẽ lại

                        BB.ve_so_do_luong(_dong_so_do_luong_g7(out_dir, out_dir.name), out_dir / HINH_LUONG_CONG_BO,
                                          str(js.get("chuan") or ""), nhanh_cong_bo=mn["luong"]["nhanh"])
                except Exception as e:  # noqa: BLE001 — không vẽ được bản che thì không nhúng bản đủ số
                    bo.append((ten, f"chưa vẽ được bản đã che: {type(e).__name__}"))
                    continue
                h = {**h, "tep": f"{HINH_LUONG_CONG_BO}.png"}
                nk.append({"hinh": h["tep"], "cach": "vẽ bản công bố đã gộp và che, thay hình G6"})
            giu.append(h)
            continue
        nho, ty_so = CON.so_nho_trong_hinh(js, k, con_lai), CON.ty_so_da_an(js, out_dir, k, con_lai)
        if js and not nho and not ty_so:
            giu.append(h)
            continue
        bo.append((ten, f"hình còn nhóm dưới {k} người, cần gộp mức rồi vẽ lại" if nho else
                   f"tỷ số khả dĩ trên hình cho tính ngược ô dưới {k} người" if ty_so else
                   "không có tệp số liệu cạnh hình để đo"))
        nk.append({"hinh": str(h["tep"]), "cach": f"không nhúng: {bo[-1][1]}"})
    return giu, bo, nk


def _do_nhay_trung_chinh_g7(out_dir: Path, cm: Any) -> set:
    """Mã các phân tích độ nhạy có mọi ước lượng bằng đúng lượt chính ⇒ hình của chúng là bản sao của hình chính (24/12/2026:
    bài gộp in 14 hình, 8 hình trong đó vẽ lại đúng bốn hình đầu)."""
    chinh = _doc_json_g7(Path(out_dir) / "G6_analysis_summary.json")
    ra = set()
    for x in (cm.get("phan_tich") or []) if isinstance(cm, dict) else []:
        gate = str(x.get("gate") or "") if isinstance(x, dict) else ""
        if gate and x.get("vai") == "do_nhay" and x.get("trang_thai") == "DA_CHAY" and _GATE_PHAN_TICH_G6.fullmatch(gate) \
                and _trung_phan_tich_chinh_g6(_doc_json_g7(Path(out_dir) / f"{gate}_analysis_summary.json"), chinh):
            ra.add(str(x.get("id")))
    return ra


#: dấu nhấn mạnh Markdown; «*» giữa hai chữ là của tên alen (CYP2C9*3) và phải giữ: bỏ đi thành một tên gen khác
_BO_DAU_NHAN_MANH = re.compile(r"\*{2,}|(?<!\w)\*|\*(?!\w)")


def dung_hinh_g6(out_dir: Path) -> list[str]:
    """§6 Hình kết quả — danh mục hình G6 tự sinh (21/11/2026, bác sĩ: mọi biểu đồ phải đầy đủ, chính xác, tự động).

    Chỉ nhận hình khi CHỈ MỤC chạy trọn SAP (`G6_SAP_ket_qua.json`) ghi `bieu_do.tep` = `G6_bieu_do.json` và không có
    `bieu_do.loi` — tức hình sinh trong CÙNG lượt chạy SAP trên dữ liệu khoá (chạy `--khong-ve` ⇒ chỉ mục không có khoá
    này ⇒ hình cũ không được liệt kê). Chỉ liệt kê hình DA_VE có tệp PNG tồn tại; không chép số nào (số trong văn bản
    lấy từ JSON cạnh hình). Không có gì ⇒ [] (giữ nguyên bản thảo như trước)."""
    out_dir = Path(out_dir)
    cm = G7Q._read_json(out_dir / TEP_SAP_KET_QUA_G6)
    bd_cm = cm.get("bieu_do") if isinstance(cm, dict) else None
    if not isinstance(bd_cm, dict) or bd_cm.get("loi") or not bd_cm.get("tep"):
        return []
    bd = G7Q._read_json(out_dir / Path(str(bd_cm["tep"])).name)
    hinh = [x for x in (bd.get("hinh") or []) if isinstance(x, dict) and x.get("trang_thai") == "DA_VE"
            and x.get("tep") and (out_dir / str(x["tep"])).is_file()] if isinstance(bd, dict) else []
    if not hinh:
        return []
    trung = _do_nhay_trung_chinh_g7(out_dir, cm)
    hinh = [h for h in hinh if not (h.get("vai") == "do_nhay" and str(h.get("id")) in trung)]
    hinh, khong_nhung, _ = hinh_cong_bo_g7(out_dir, hinh)   # 23/12/2026: quy tắc công bố ô nhỏ của SAP
    dong = ["**§6 Hình kết quả (G6 tự sinh từ dữ liệu đã khoá):**  ", ""]
    for i, h in enumerate(hinh, 1):
        # «![…](tệp)» ⇒ md2docx_vn nhúng ẢNH THẬT vào bản Word (đường dẫn tương đối theo thư mục đề tài, nơi ghi .docx);
        # tên hình in đậm DƯỚI hình (chuẩn trình bày Việt Nam: tên bảng trên, tên hình dưới).
        ten = _BO_DAU_NHAN_MANH.sub("", str(h.get("mo_ta") or h.get("loai"))).replace("]", ")").replace("[", "(")
        json_cung_ten = str(h["tep"]).rsplit(".", 1)[0] + ".json"
        dong += [f"![Hình {i}. {ten}]({h['tep']})", f"**Hình {i}. {ten}**",
                 f"*Số liệu đã vẽ: `{json_cung_ten}` · bản vector: PDF cùng tên.*", ""]
    if khong_nhung:
        dong.append("> Hình không đưa vào bản công bố theo quy tắc ô nhỏ của kế hoạch phân tích: "
                    + "; ".join(f"{ten} ({ly})" for ten, ly in khong_nhung) + ".  ")
    thieu = (bd.get("kiem_danh_muc") or {}).get("thieu_bat_buoc") or []
    if thieu:
        # ghi chú, KHÔNG thêm ô [CẦN …] (§1 đã giữ ô sàng lọc; không đổi cách cổng G7 đếm ô chờ)
        dong.append(f"> Hình bắt buộc theo chuẩn báo cáo chưa có: {', '.join(map(str, thieu))} — vẽ bằng "
                    "`tools/ve_bieu_do.py danh-muc` khi có số liệu thật (sơ đồ luồng cần số sàng lọc thật).  ")
    dong += ["> Số nêu trong văn bản lấy ĐÚNG từ tệp JSON cạnh mỗi hình; chọn hình đưa vào bài theo giới hạn của tạp "
             "chí.  ", ""]
    return dong


SAP_MUC_TON_HAI = "§15"   # SAP §15 «Tổn hại…» — phân tích vai «phu» neo ở đây là TÁC HẠI, không phải kết cục phụ
#: thuật ngữ tác hại — CÙNG biểu thức với yếu tố K18 CONSORT 2025 mục 27 (`tieu_chi_ban_thao.TAC_HAI_BT`)
TB_TAC_HAI = TB.TAC_HAI_BT


def _la_ton_hai(x: dict) -> bool:
    return str(x.get("sap_muc") or "").strip() == SAP_MUC_TON_HAI


#: đầu khối của một phân tích tác hại: «**`id`** (SAP §15) — Tác hại: người có biến cố bất lợi, theo nhóm — `tệp`, n = …»
_DAU_TAC_HAI_RE = re.compile(r"^\*\*`[^`]+`\*\*(?: \(SAP [^)]*\))? — Tác hại:\s*(?P<ten>.+?)(?:,? theo nhóm)? — ")
#: dòng đếm theo nhóm: «Nhóm A: 26/475 (5,5%); nhóm B: 49/413 (11,9%)»
_DEM_THEO_NHOM_RE = re.compile(r"^(Nhóm [^:|]+: [\d.]+/[\d.]+ \([\d,]+%\)(?:; nhóm [^:|]+: [\d.]+/[\d.]+ \([\d,]+%\))+)")


#: dòng Tóm tắt riêng của thiết kế nói về KẾT QUẢ hoặc giới hạn — đứng sau Results. Mọi dòng khác là phương pháp hoặc số
#: người, số cụm, số nghiên cứu — đứng trước Results
TOM_TAT_SAU_KET_QUA_G7 = ("Cấu phần định tính", "Economic evaluation", "Limitations", "Điều ca này bổ sung")
#: dòng khai báo — đứng sau Conclusions, ngay trước Registration (PRISMA 2020 cho tóm tắt, mục 11–12)
TOM_TAT_KHAI_BAO_G7 = ("Funding",)


def chia_tom_tat_g7(dong: Optional[list]) -> tuple[list, list, list]:
    """(dòng đứng trước Results, dòng đứng sau Results, dòng đứng sau Conclusions) của khối Tóm tắt riêng từng thiết kế.
    26/12/2026: 27/59 bài thử để nguồn dữ liệu, cách phân bổ, cách xây mô hình, công cụ đánh giá nguy cơ sai lệch, số cụm
    phân bổ SAU kết quả, bài tổng quan để tài trợ giữa phần phương pháp; Tóm tắt có cấu trúc của CONSORT, STROBE, PRISMA,
    TRIPOD+AI đều xếp phương pháp, số người, kết quả, kết luận rồi khai báo."""
    truoc: list = []
    sau: list = []
    cuoi: list = []
    dich = truoc
    for d in dong or []:
        if m := re.match(r"\*\*([^*\n]+?):\*\*", str(d)):
            dich = sau if m[1] in TOM_TAT_SAU_KET_QUA_G7 else cuoi if m[1] in TOM_TAT_KHAI_BAO_G7 else truoc
        dich.append(d)
    return truoc, sau, cuoi


def dong_tac_hai_tom_tat_g7(ton_hai: Optional[list]) -> list[str]:
    """Dòng «Tác hại» của Tóm tắt thử nghiệm: số người và tỷ lệ của từng biến cố theo nhóm, chép từ khối §4b.

    24/12/2026 (đọc bài không kém hơn): biến cố bất lợi nghiêm trọng 3,9% so với 0,8% nằm ở Kết quả và Bàn luận nhưng Tóm
    tắt không nhắc. Người đọc phần lớn chỉ đọc tóm tắt; CONSORT cho tóm tắt đòi nêu tác hại quan trọng. Phân tích chưa có
    số (ô chờ, bắt chéo đếm theo điều kiện) thì bỏ qua: ô chờ đã nằm ở §4b."""
    ra, ten = [], ""
    for d in ton_hai or []:
        dau = _DAU_TAC_HAI_RE.match(str(d))
        if dau:
            ten = dau["ten"].strip()
        elif ten and (m := _DEM_THEO_NHOM_RE.match(str(d))):
            ra.append(f"{ten} — {_ha_chu_dau(m[1])}")
            ten = ""
    return [f"**Harms:** {'. '.join(CTB.hoa_dau(x) for x in ra)}. {NHAN_DOI_CHIEU_G6}  ", ""] if ra else []


def _gon_dong_trong(dong: list) -> list:
    """Bỏ dòng trống liên tiếp (giữ một)."""
    ra: list = []
    for d in dong:
        if d == "" and ra and ra[-1] == "":
            continue
        ra.append(d)
    return ra


#: nhãn vai mặc định của lượt chính: (ước lượng chính, mô hình còn lại)
NHAN_UOC_LUONG_CHINH = ("phân tích chính theo SAP", "phân tích độ nhạy theo SAP")
#: nhãn vai của ước lượng trong một phân tích phụ, mô tả hay nhóm nhỏ — không tự xưng «phân tích chính theo SAP»
NHAN_UOC_LUONG_PHU = ("ước lượng của phân tích này theo SAP", "")


def _khoi_mac_dinh_g6(tt: dict, ten: str, gate: str, ts: Any) -> list[str]:
    """Khối số của một phân tích vai phụ/mô tả/nhóm nhỏ theo ĐẶC TẢ của chính nó (22/12/2026, L24): đặc tả khai gán đa trị
    ⇒ bảng gán đa trị là ước lượng, mô hình ca đầy đủ đi kèm để đối chiếu (bản thảo từng chỉ in ca đầy đủ và im lặng bỏ
    gán đa trị của MT3_poisson). G6 có chạy gán đa trị mà đặc tả không chọn nó ⇒ vẫn in, ghi rõ là để đối chiếu."""
    ts = dict(ts) if isinstance(ts, dict) else {}
    if tt.get("loai_bo_sung") or isinstance(tt.get("nhan_to"), dict) or \
            not isinstance(tt.get("multiple_imputation"), dict):
        return _khoi_uoc_luong_g6(tt, ten, tien_to=gate, vai_phu=True)
    if _phan_tich_chinh_g6(tt, ts, None) == "mi":
        khoi, cdd = _khoi_theo_vai_g6(tt, ten, gate, "mi", ts, NHAN_UOC_LUONG_PHU)
    else:
        khoi, mi = _khoi_uoc_luong_g6(tt, ten, tien_to=gate, vai_phu=True), tt["multiple_imputation"]
        # bộ máy tự thử gán đa trị rồi bỏ qua (`skipped`) mà đặc tả không khai ⇒ không phải cam kết SAP, không thành ô chờ
        cdd = [] if mi.get("skipped") else _khoi_mi_g6(tt, "Gán đa trị, để đối chiếu với phân tích ca đầy đủ — ", gate)
    return _gon_dong_trong([*khoi, "", *cdd]) if cdd else khoi


#: phân tích phụ có mọi ước lượng nằm trong lượt tính của phân tích chính
CAU_TRUNG_CHINH_G7 = ("Ước lượng của phân tích này được tính cùng phân tích chính và đã trình bày ở phần Kết cục chính, nên "
                      "không in lại.  ")


#: dòng đánh dấu dưới bảng gộp đơn biến: bản nộp (`ban_nop_g7`) đọc mã ở đây để dời chi tiết sang Kết quả bổ sung
DAU_GOP_DON_BIEN = "*Chi tiết từng yếu tố (số nhóm, hiệu số nguy cơ, gán đa trị) ở các mục của từng phân tích: "


def _hang_don_bien_g7(tt: dict) -> Optional[tuple]:
    """(thước đo, hàng số) của một phân tích chỉ có MỘT yếu tố, kết cục nhị phân, một hệ số; khác thế ⇒ None. Hàng số:
    tên biến, có kết cục/số người của nhóm mã sau và nhóm mã trước, ước lượng, KTC 95%, p của CÙNG mô hình đó."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    if not dt.get("group") or not dt.get("outcome") or dt.get("covariates") or dt.get("bo_ghep"):
        return None
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    for khoa, cot, ten in (("multivariate", "OR_adj", "OR"), ("poisson_pr", "PR_adj", ten_ty_so(tt.get("poisson_pr")))):
        kq = (tt.get(khoa) or {}).get("results") if isinstance(tt.get(khoa), dict) else None
        if not isinstance(kq, list) or len(kq) != 1 or not isinstance(kq[0], dict):
            continue
        r = kq[0]
        if r.get("khong_hoi_tu") or not isinstance(r.get(cot), (int, float)) or r.get("CI_95") in (None, []):
            return None
        po = tt.get("primary_outcome") if isinstance(tt.get("primary_outcome"), dict) else {}
        o = ["—", "—"]
        if len(po.get("groups") or []) == 2:
            nhom = [po.get("group_0"), po.get("group_1")]  # theo THỨ TỰ nhóm, không theo mã («0.0», «1.0»)
            if all(isinstance(x, dict) and x.get("events") is not None for x in nhom):
                o = [f"{_so_g6(x.get('events'))}/{_so_g6(x.get('n'))} ({_so_g6(x.get('pct'))}%)" for x in nhom]
        return ten, (f"| `{_mot_dong(r.get('variable', '?'))}` | {o[1]} | {o[0]} | {_so_g6(r[cot])} | "
                     f"{_ci_g6(r['CI_95'])} | {_p_g6(r.get('p'))} |")
    return None


def bang_gop_don_bien_g7(ds: list, nhan_bien: dict, tham_do: Any = ()) -> list[str]:
    """Từ ba phân tích một yếu tố trở lên trên cùng kết cục, cùng tập người ⇒ MỘT bảng, mỗi yếu tố một hàng.

    24/12/2026 (đọc bài «tỷ lệ và một số yếu tố liên quan»): mười hai yếu tố ra mười hai mục và hai mươi tư bảng, bài có
    28 bảng; tạp chí nhận một bảng OR thô (STROBE 2007 mục 16a, 17). `ds`: [(mã phân tích, tóm tắt G6, chữ tệp)] của
    các phân tích ĐÃ qua mọi bước kiểm; số chép nguyên văn, tự kiểm lại trên chữ của chính các tệp đó."""
    gom: dict = {}
    for ma, tt, chu in ds:
        h = _hang_don_bien_g7(tt)
        if h:
            dt = tt["dac_ta_phan_tich"]
            gom.setdefault((dt["outcome"], str(dt.get("loc") or ""), h[0]), []).append((ma, h[1], chu))
    ra: list[str] = []
    for (kc, _loc, ten), hang in gom.items():
        if len(hang) < 3:
            continue
        khoi = [x[1] for x in hang]
        if kiem_so_trich_g6("\n".join(khoi), "\n".join(x[2] for x in hang)):
            continue  # số không có nguyên văn trong tệp G6 ⇒ không dựng bảng gộp, từng mục bên dưới vẫn đủ
        nhan_kc = (nhan_bien.get(kc) or {}).get("nhan") if isinstance(nhan_bien.get(kc), dict) else None
        do = f" — _{G7Q.NHAN_THAM_DO_G6}_" if any(x[0] in tham_do for x in hang) else ""
        ra += [f"**Phân tích đơn biến từng yếu tố ({ten} thô)**{do} {NHAN_DOI_CHIEU_G6}  ", "",
               f"*Từng yếu tố với «{_nhan_gon(nhan_kc or kc, 120)}» — {ten} thô, mô hình chỉ có một yếu tố*  ", "",
               f"| Biến | Mức nêu trước: có kết cục/số người | Mức nêu sau: có kết cục/số người | {ten} | 95% CI | p |",
               "|---|---|---|---|---|---|", *hien_so_g6(khoi), "",
               "*Yếu tố là số đo liên tục tính cho mỗi đơn vị đã khai, không có số nhóm.*  ",
               f"{DAU_GOP_DON_BIEN}{', '.join(f'`{x[0]}`' for x in hang)}.*  ", ""]
    return ra


#: câu áp cho mọi mô hình của một mục (đơn vị phơi nhiễm, cụm, cách chọn mô hình)
_CAU_CHUNG_G7 = ("Đơn vị phơi nhiễm (G6): ", "Cụm «", "Quy tắc số biến cố trên một tham số ",
                 "Điều kiện chọn mô hình định trước: ")
DAU_CAU_CHUNG_G7 = "Các mô hình của mục này dùng chung những điểm sau, trừ khi ghi khác ở từng phân tích:  "


def _gop_cau_chung_g7(dong: list[str], vi_tri: int, tu_lan: int = 3) -> list[str]:
    """Câu giống hệt nhau dưới từ `tu_lan` phân tích trở lên thì nói MỘT lần ở đầu mục (`vi_tri`), phân tích nào khác giữ
    câu riêng. 27/12/2026 (diễn tập): bốn câu này lặp 7 đến 12 lần dưới các phân tích độ nhạy, che mất phần khác nhau mà
    người đọc cần thấy. Có mô hình im lặng về điểm đó thì không gộp: câu chung sẽ nói thay cả cho nó."""
    dau = [i for i in range(vi_tri, len(dong)) if dong[i].startswith("**`")]
    khoi = list(zip(dau, [*dau[1:], len(dong)]))
    mo_hinh = [(i, j) for i, j in khoi if any(d.startswith("| Biến |") for d in dong[i:j])]
    chung, bo = [], set()
    for loai in _CAU_CHUNG_G7:
        if any(not any(d.startswith(loai) for d in dong[i:j]) for i, j in mo_hinh):
            continue
        co = [k for i, j in khoi for k in range(i, j) if dong[k].startswith(loai)]
        cau = max((dong[k] for k in co), key=[dong[k] for k in co].count, default="")
        if (trung := [k for k in co if dong[k] == cau]) and len(trung) >= tu_lan:
            chung.append("- " + re.sub(rf"(?<![.;:\s])(?=\s*{re.escape(NHAN_DOI_CHIEU_G6)}\s*$)", ".", cau))
            bo.update(trung)
    if not chung:
        return dong
    con = [d for k, d in enumerate(dong[vi_tri:], vi_tri) if k not in bo]
    return [*dong[:vi_tri], DAU_CAU_CHUNG_G7, "", *chung, "", *_gon_dong_trong(con)]


def _ten_phan_tich_goc_g7(ma: Any, dac_ta: Any) -> str:
    """Cách gọi phân tích gốc trong câu «So với …»: phân tích chính, hoặc vế đầu lời tả của nó, kèm mã để đối chiếu. Mã
    không có trong đặc tả là lời tả sẵn («mô hình tuyến tính trên cùng tập ca đầy đủ»)."""
    pt = next((x for x in ((dac_ta or {}).get("phan_tich") or []) if isinstance(x, dict) and x.get("id") == ma), None)
    if pt is None:
        return _mot_dong(ma, 80)
    if pt.get("vai") == "chinh":
        return f"phân tích chính (`{_mot_dong(ma, 60)}`)"
    ten = re.split(r" \(| — |[;:.] ", f"{_loi_van(pt.get('mo_ta') or '')} ".strip() + " ")[0].strip()
    return f"phân tích «{ten}» (`{_mot_dong(ma, 60)}`)" if ten else f"`{_mot_dong(ma, 60)}`"


def dung_ket_cuc_phu_g6(out_dir: Path, vai: str = "phu", chon: Optional[Callable[[dict], bool]] = None,
                        tieu_de_khoi: Optional[str] = None, ten_loai: str = "kết cục phụ",
                        khoi_fn: Optional[Callable[[dict, str, str], list[str]]] = None,
                        ton_hai: bool = False,
                        khoi_fn_dt: Optional[Callable[[dict, str, str, dict], list[str]]] = None
                        ) -> Optional[list[str]]:
    """§4 Kết cục PHỤ từ chỉ mục chạy trọn SAP (`G6_SAP_ket_qua.json` của chay_sap_g6 — mỗi phân tích một tóm tắt
    `<gate>_analysis_summary.json`). Giả lập lần 3 (15/11/2026): §4 luôn là ô trống dù G6 đã chạy các kết cục phụ SAP.

    Mỗi phân tích vai «phu»: DA_CHAY ⇒ tóm tắt riêng phải đạt CÙNG luật với tóm tắt chính (`_tom_tat_g6_mot_tep`: sha256
    trùng bản khoá…) và mọi số chép phải có NGUYÊN VĂN trong tóm tắt đó (`kiem_so_trich_g6`) — không đạt ⇒ ô [CẦN THỐNG
    KÊ VIÊN] kèm lý do cho RIÊNG phân tích đó; CHUA_TU_DONG/LOI ⇒ ô [CẦN THỐNG KÊ VIÊN] kèm lý do G6 ghi. Chỉ mục chạy
    trên dữ liệu khác bản khoá ⇒ không chép gì. None ⇒ không có chỉ mục hoặc không có phân tích phụ (giữ ô cũ).

    22/11/2026 (PRISMA 2020 mục 20c): cùng đường, cùng luật kiểm cho vai khác (`vai`, vd «nhom_con») — `chon` lọc theo
    mục ĐẶC TẢ (chỉ mục không có trong đặc tả thì bỏ), `khoi_fn(tóm tắt, tên tệp, gate)` dựng khối chép số.

    23/11/2026 (§5 đủ mọi phân tích độ nhạy SAP cam kết): `khoi_fn_dt(tóm tắt, tên tệp, gate, tham số đặc tả)` — khối
    dựng cần biết ĐẶC TẢ của chính phân tích đó (vd độ nhạy có gán đa trị ⇒ ước lượng là bảng gán đa trị); lượt kiểm
    bằng chứng thủ tục định tính (DA_KIEM · THIEU_BANG_CHUNG của chay_sap_g6) chép đúng kết quả kiểm từ chỉ mục, không
    còn bị coi là «G6 chạy LỖI»."""
    if ton_hai:  # 22/11/2026: mục §4b Tác hại theo nhóm (CONSORT 2025 mục 27)
        tieu_de_khoi = tieu_de_khoi or (f"*Tác hại theo nhóm — chép từ chỉ mục SAP G6 (`{TEP_SAP_KET_QUA_G6}`), mỗi phân "
                                        "tích một tóm tắt riêng*  ")
        ten_loai = "phân tích tác hại" if ten_loai == "kết cục phụ" else ten_loai
    out_dir = Path(out_dir)
    cm = G7Q._read_json(out_dir / TEP_SAP_KET_QUA_G6)
    # 22/11/2026: vai «phu» tách hai nhóm theo SAP §15 — `ton_hai=True` ⇒ CHỈ tác hại theo nhóm (CONSORT 2025 mục 27,
    # mục §4b); mặc định ⇒ kết cục phụ, KHÔNG gồm tác hại.
    phu = [x for x in (cm.get("phan_tich") or []) if isinstance(x, dict) and x.get("vai") == vai
           and (vai != "phu" or _la_ton_hai(x) == ton_hai)] if isinstance(cm, dict) else []
    # Thẩm định #277 (V4): đối chiếu với ĐẶC TẢ SAP G6 (G6_DAC_TA_SAP.json) — chỉ mục bị `chay --chi` ghi đè làm kết
    # cục phụ khác biến mất im lặng; đặc tả/SAP đổi sau lượt chạy; tóm tắt chạy lại tay với kết cục khác.
    try:
        import chay_sap_g6 as CSG  # noqa: PLC0415

        dac_ta = CSG.doc_dac_ta(out_dir)
        kiem_dt = CSG.kiem_dac_ta(out_dir, dac_ta)
    except Exception:  # noqa: BLE001 — chưa có/không đọc được đặc tả ⇒ chỉ dựa chỉ mục (như trước)
        CSG, dac_ta, kiem_dt = None, None, None
    phu_dac_ta = {str(pt.get("id")): pt for pt in ((dac_ta or {}).get("phan_tich") or [])
                  if isinstance(pt, dict) and pt.get("vai") == vai and pt.get("id") and (chon is None or chon(pt))
                  and (vai != "phu" or _la_ton_hai(pt) == ton_hai)}
    if chon is not None:
        phu = [x for x in phu if str(x.get("id")) in phu_dac_ta]
    if not phu and not phu_dac_ta:
        return None
    manifest = G7Q._read_json(out_dir / "DATA_LOCK_manifest.json")
    moc_khoa = G7Q._thoi_diem(manifest.get("locked_at"))
    if manifest.get("status") != "LOCKED_FOR_ANALYSIS" or moc_khoa is None:
        return [f"[CẦN KẾT QUẢ THẬT — có chỉ mục SAP G6 nhưng dữ liệu chưa khoá (DATA_LOCK_manifest) — không chép "
                f"{ten_loai}]  "]
    sha_khoa = str(manifest.get("sha256") or "").strip().lower()
    dl = cm.get("du_lieu_khoa") if isinstance(cm.get("du_lieu_khoa"), dict) else {}
    sha_cm = str(dl.get("sha256") or "").strip().lower()
    if sha_cm and sha_khoa and sha_cm != sha_khoa:
        return [f"[CẦN KẾT QUẢ THẬT — {TEP_SAP_KET_QUA_G6} chạy trên dữ liệu KHÁC bản khoá hiện hành (sha256 lệch) — "
                f"chạy lại `chay_sap_g6.py chay`; không chép {ten_loai}]  "]
    if kiem_dt is not None:
        if kiem_dt.get("sap_khop") is False:
            return ["[CẦN THỐNG KÊ VIÊN — SAP đã ĐỔI sau khi soạn đặc tả G6 (G6_DAC_TA_SAP.json) — soạn lại đặc tả, chạy "
                    f"lại chay_sap_g6; không chép {ten_loai}]  "]
        dau_cm = str((cm.get("dac_ta") or {}).get("dau") or "") if isinstance(cm.get("dac_ta"), dict) else ""
        if dau_cm and kiem_dt.get("dau") and dau_cm != kiem_dt.get("dau"):
            return [f"[CẦN THỐNG KÊ VIÊN — {TEP_SAP_KET_QUA_G6} chạy theo đặc tả CŨ (dấu {_trong_o(dau_cm, 20)} ≠ "
                    f"{_trong_o(kiem_dt.get('dau'), 20)}) — chạy lại `chay_sap_g6.py chay`; không chép {ten_loai}]  "]
    dong = [tieu_de_khoi or f"*Kết cục phụ — chép từ chỉ mục SAP G6 (`{TEP_SAP_KET_QUA_G6}`), mỗi phân tích một tóm tắt "
                            "riêng*  ", ""]
    dss = cm.get("da_so_sanh") if isinstance(cm.get("da_so_sanh"), dict) else {}
    tham_do = {str(i) for i in (dss.get("tham_do") or [])}
    chi_pn = chi_trinh_bay_phoi_nhiem_g7(out_dir, out_dir.name)
    luot_chinh = _doc_json_g7(out_dir / "G6_analysis_summary.json")
    bien_chinh = _bien_nhom(luot_chinh)
    nhan_bien = nhan_bien_g7(out_dir, out_dir.name)
    vi_tri_dau, qua_kiem, moc_sap = len(dong), [], None
    for x in phu:
        tieu_de = f"**`{_mot_dong(x.get('id'), 60)}`** (SAP {_mot_dong(x.get('sap_muc') or '—', 20)})"
        if x.get("mo_ta"):
            tieu_de += f" — {_loi_van(x['mo_ta'])}"
        if ton_hai and not re.search(TB_TAC_HAI, tieu_de, re.IGNORECASE):
            # 05/12/2026 (K18 CONSORT 2025 mục 27 đòi thuật ngữ tác hại CÙNG câu với số): mô tả SAP §15 không nêu
            # thuật ngữ (vd «Hạ đường huyết nặng») ⇒ nhãn nói rõ đây là tác hại theo nhóm — không thì số tác hại
            # thật bị báo thiếu.
            tieu_de += " — tác hại theo nhóm"
        if str(x.get("id")) in tham_do:
            # 08/12/2026 (G6 phương án b): G6 xếp phân tích này là THĂM DÒ (p ngoài họ hiệu chỉnh SAP §8) ⇒ nhãn đi
            # cùng dòng tiêu đề của nó ở mọi trạng thái — cổng G7-AUTO-03 đối chiếu (g7_quality_gate.NHAN_THAM_DO_G6)
            tieu_de += f" — _{G7Q.NHAN_THAM_DO_G6}_"
        trang_thai = x.get("trang_thai")
        if trang_thai == "CHUA_TU_DONG":
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — SAP cam kết nhưng hệ chưa có công cụ, làm tay: "
                     f"{_trong_o(x.get('ly_do'))}]  ", ""]
            continue
        if trang_thai in ("DA_KIEM", "THIEU_BANG_CHUNG"):
            dong += _dong_bang_chung_thu_tuc(tieu_de, x, cm)
            continue
        if CSG is not None and trang_thai == CSG.KHONG_CHAY_THEO_SAP:
            # 23/12/2026: SAP định trước là không chạy khi dữ liệu rơi vào điều kiện đã nêu ⇒ bản thảo nói đúng lý do, không
            # để ô chờ (không còn việc nào của người) và không im lặng bỏ mục
            thieu_cc = CSG.khong_chay_co_can_cu(out_dir, phu_dac_ta.get(str(x.get("id"))) or {}, x)
            dong += [f"{tieu_de}: " + (f"[CẦN THỐNG KÊ VIÊN — G6 ghi «không chạy theo SAP» nhưng chưa đủ căn cứ: "
                                       f"{_trong_o(thieu_cc)}]  " if thieu_cc else
                                       f"không chạy, theo điều kiện SAP định trước — {_loi_van(x['ly_do'])} "
                                       f"{NHAN_DOI_CHIEU_G6}  "), ""]
            continue
        if trang_thai != "DA_CHAY":
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — G6 chạy phân tích này LỖI: {_trong_o(x.get('ly_do'))}]  ", ""]
            continue
        gate = str(x.get("gate") or "")
        ten = f"{gate}_analysis_summary.json"
        if not _GATE_PHAN_TICH_G6.fullmatch(gate):
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — chỉ mục ghi gate lạ «{_trong_o(gate, 40)}»]  ", ""]
            continue
        ly_do, tt, van_ban = _tom_tat_g6_mot_tep(out_dir / ten, ten, sha_khoa, moc_khoa)
        if ly_do:
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — {_trong_o(ly_do)}]  ", ""]
            continue
        if tt.get("loai_dac_thu") == "kinh_te":
            # đánh giá kinh tế: số tiền/tỷ lệ chép theo cách trình bày của CHÍNH G6 (`<gate>_ket_qua.md`, cùng lượt) —
            # tự kiểm đối chiếu cả tệp đó (`_khoi_kinh_te_g6`)
            try:
                van_ban += "\n" + (out_dir / f"{gate}_ket_qua.md").read_text(encoding="utf-8")
            except OSError:
                pass
        dt_pt = phu_dac_ta.get(str(x.get("id"))) or {}
        kc_dt = str((dt_pt.get("tham_so") or {}).get("outcome") or "")
        kc_tt = str((tt.get("dac_ta_phan_tich") or {}).get("outcome") or "") \
            if isinstance(tt.get("dac_ta_phan_tich"), dict) else ""
        if kc_dt and kc_tt and kc_dt != kc_tt:
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — {ten} phân tích kết cục «{_trong_o(kc_tt, 40)}» nhưng đặc tả SAP "
                     f"là «{_trong_o(kc_dt, 40)}» — chạy lại đúng đặc tả]  ", ""]
            continue
        if CSG is not None and isinstance(x.get("uoc_luong"), dict) and \
                CSG._tom_tat_uoc_luong(tt, dt_pt.get("tham_so")) != x["uoc_luong"]:
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — {ten} đã đổi sau khi lập chỉ mục (ước lượng khác chỉ mục) — "
                     "chạy lại `chay_sap_g6.py chay`]  ", ""]
            continue
        if chi_pn:
            tt = loc_phoi_nhiem_g6(tt)
        trung_chinh = khoi_fn is None and khoi_fn_dt is None and _trung_phan_tich_chinh_g6(tt, luot_chinh)
        # 24/12/2026 (đọc bài không kém hơn): đoạn diễn giải theo biên của phân tích CHÍNH từng in lại nguyên văn dưới kết
        # cục phụ, từng dòng tác hại, từng phân nhóm; biên không kém hơn chỉ định trước cho kết cục chính
        tt = {k: v for k, v in tt.items() if k != "hypothesis_interpretation"}
        # 24/12/2026 (đọc bài liên quan di truyền): hai phân tích bổ sung in lại nguyên bảng của phân tích chính vì cả ba
        # đọc cùng một lượt tính
        khoi = ([CAU_TRUNG_CHINH_G7] if trung_chinh else
                khoi_fn_dt(tt, ten, gate, dict(dt_pt.get("tham_so") or {})) if khoi_fn_dt else
                khoi_fn(tt, ten, gate) if khoi_fn else _khoi_mac_dinh_g6(tt, ten, gate, dt_pt.get("tham_so")))
        khoi = [*_them_cau_cum_g6(khoi, tt), *_dong_bien_dieu_chinh(tt)] if khoi else khoi
        if khoi and isinstance(x.get("quy_tac_epv"), dict) and not any("số biến cố trên một tham số" in str(k) for k in khoi):
            # 22/12/2026: chay_sap_g6 giảm tham số theo thứ tự SAP khi EPV thấp và chỉ ghi điều đó ở CHỈ MỤC — bản thảo
            # từng in bảng mô hình thiếu biến mà không nói biến nào đã bỏ, vì sao
            khoi = [*khoi, "", *_dong_epv_bs(x["quy_tac_epv"])]
            van_ban += "\n" + json.dumps(x["quy_tac_epv"], ensure_ascii=False)
        if khoi and isinstance(x.get("so_voi_goc"), dict):
            sv = x["so_voi_goc"]
            khoi = [*khoi, "", *_dong_so_voi_goc_g7(sv, _ten_phan_tich_goc_g7(sv.get("id"), dac_ta))]
            van_ban += "\n" + json.dumps(sv, ensure_ascii=False)
            moc_sap = moc_sap or sv.get("moc")
        lech = kiem_so_trich_g6("\n".join(khoi), van_ban)
        if lech or not khoi:
            ly = (f"tự kiểm: số không có nguyên văn trong {ten}: {', '.join(lech[:6])}" if lech
                  else f"{ten} không mang ước lượng")
            dong += [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — {_trong_o(ly)}]  ", ""]
            continue
        # dòng trống giữa tiêu đề, khối và mục kế: bảng Markdown dính vào đoạn văn thì không dựng thành bảng
        dong += _gon_dong_trong([f"{tieu_de} — `{ten}`, n = {_n_co_don_vi_g6(tt)} {NHAN_DOI_CHIEU_G6}  ", "",
                                 *gan_ten_nhom_rieng(kem_don_vi_hang_g7(hien_so_g6(khoi), tt, nhan_bien), tt, bien_chinh,
                                                     nhan_bien), ""])
        qua_kiem.append((str(x.get("id")), tt, van_ban))
    dong = _gop_cau_chung_g7(dong, vi_tri_dau)
    dong[vi_tri_dau:vi_tri_dau] = _dong_moc_do_nhay_g7(moc_sap)
    if vai == "phu" and not ton_hai and khoi_fn is None and khoi_fn_dt is None:
        dong[vi_tri_dau:vi_tri_dau] = bang_gop_don_bien_g7(qua_kiem, nhan_bien, tham_do)
    da_co = {str(x.get("id")) for x in phu}
    for id_ in [i for i in phu_dac_ta if i not in da_co]:
        pt = phu_dac_ta[id_]
        # 23/11/2026: kèm mô tả đặc tả — người đọc §4/§5 biết mục SAP nào còn thiếu kết quả, không chỉ mã
        mo_ta = f" — {_loi_van(pt['mo_ta'])}" if pt.get("mo_ta") else ""
        dong += [f"**`{_mot_dong(id_, 60)}`** (SAP {_mot_dong(pt.get('sap_muc') or '—', 20)}){mo_ta}: [CẦN THỐNG KÊ VIÊN "
                 f"— SAP cam kết {ten_loai} này nhưng {TEP_SAP_KET_QUA_G6} chưa có — chạy `chay_sap_g6.py chay` đủ đặc "
                 "tả (không `--chi`)]  ", ""]
    return dong


def khoi_da_so_sanh_g7(out_dir: Path) -> Optional[list[str]]:
    """§4 bảng p hiệu chỉnh đa so sánh theo SAP §8 — chép NGUYÊN VĂN khối `da_so_sanh` của chỉ mục G6 (08/12/2026, G6
    phương án b). G6 đã hiệu chỉnh ⇒ bảng «Phân tích | p chưa hiệu chỉnh | p hiệu chỉnh» (mỗi phân tích của họ một dòng);
    G6 không tính được ⇒ ô [CẦN THỐNG KÊ VIÊN] kèm lý do G6 ghi; SAP không hiệu chỉnh/chỉ mục cũ ⇒ None (không in gì —
    nhãn thăm dò đi trên dòng tiêu đề từng phân tích). Chỉ mục chạy trên dữ liệu khác bản khoá ⇒ không chép.
    Cổng G7-AUTO-03 (g7_quality_gate.doi_chieu_da_so_sanh_g6) đối chiếu lại từng ô với chỉ mục."""
    out_dir = Path(out_dir)
    cm = G7Q._read_json(out_dir / TEP_SAP_KET_QUA_G6)
    dss = cm.get("da_so_sanh") if isinstance(cm, dict) and isinstance(cm.get("da_so_sanh"), dict) else None
    if not dss or dss.get("trang_thai") not in ("DA_HIEU_CHINH", "KHONG_TINH_DUOC"):
        return None
    manifest = G7Q._read_json(out_dir / "DATA_LOCK_manifest.json")
    sha_khoa = str(manifest.get("sha256") or "").strip().lower()
    dl = cm.get("du_lieu_khoa") if isinstance(cm.get("du_lieu_khoa"), dict) else {}
    sha_cm = str(dl.get("sha256") or "").strip().lower()
    if manifest.get("status") != "LOCKED_FOR_ANALYSIS" or (sha_cm and sha_khoa and sha_cm != sha_khoa):
        return [f"[CẦN KẾT QUẢ THẬT — {TEP_SAP_KET_QUA_G6} không chạy trên bản khoá hiện hành — không chép p hiệu chỉnh "
                "đa so sánh]  "]
    ten_pp = G7Q.TEN_PP_DA_SO_SANH.get(str(dss.get("phuong_phap_sap")), _mot_dong(dss.get("phuong_phap_sap"), 40))
    if dss.get("trang_thai") == "KHONG_TINH_DUOC":
        return [f"*{G7Q.TIEU_DE_DA_SO_SANH_G6} — {ten_pp}*: [CẦN THỐNG KÊ VIÊN — G6 không tính được p hiệu chỉnh: "
                f"{_trong_o(dss.get('ly_do'))}]  "]
    ho = [x for x in (dss.get("ho") or []) if isinstance(x, dict) and x.get("id")]
    dong = [f"*{G7Q.TIEU_DE_DA_SO_SANH_G6} — {ten_pp}, họ {len(ho)} phân tích (chép từ chỉ mục `{TEP_SAP_KET_QUA_G6}`)* "
            f"{NHAN_DOI_CHIEU_G6}  ", "", "| Phân tích | p chưa hiệu chỉnh | p hiệu chỉnh |", "|---|---|---|"]
    dong += hien_so_g6([f"| `{_mot_dong(x['id'], 60)}` | {_p_g6(x.get('p_tho'))} | {_p_g6(x.get('p_hieu_chinh'))} |"
                        for x in ho])
    return [*dong, ""]


def _dong_bang_chung_thu_tuc(tieu_de: str, x: dict, cm: Any) -> list[str]:
    """Một lượt KIỂM BẰNG CHỨNG THỦ TỤC định tính của chay_sap_g6 (tiêu chí độ tin cậy — credibility, transferability,
    dependability; `bang_chung_dinh_tinh.kiem`): DA_KIEM ⇒ chép đúng kết quả kiểm từ chỉ mục (tên bằng chứng, tệp, số
    dòng đủ); THIEU_BANG_CHUNG ⇒ ô chờ nêu đúng phần thiếu. Số tự kiểm nguyên văn trong chỉ mục; lệch ⇒ ô chờ."""
    bc = x.get("uoc_luong") if isinstance(x.get("uoc_luong"), dict) else {}
    nhan = _mot_dong(bc.get("nhan") or x.get("mo_ta") or "bằng chứng thủ tục", 120)
    if x.get("trang_thai") != "DA_KIEM":
        thieu = "; ".join(map(str, bc.get("thieu") or [])) or x.get("ly_do") or "không rõ phần thiếu"
        return [f"{tieu_de}: [CẦN BẰNG CHỨNG THỦ TỤC — {_trong_o(nhan)}: thiếu {_trong_o(thieu)}]  ", ""]
    # 24/12/2026: «đủ bằng chứng thủ tục … G5_NHAT_KY_….csv» là lời của công cụ kiểm — người đọc bài cần biết nhóm đã làm
    # gì, bao nhiêu mục; tên tệp để trong ngoặc «(G6, …)» và mã phân tích ở đầu dòng, bản nộp bỏ cả hai
    dong = f"{tieu_de}: {_ha_chu_dau(nhan) if nhan.casefold() not in tieu_de.casefold() else 'đã thực hiện'}"
    if isinstance(bc.get("so_dong_du"), int) and isinstance(bc.get("so_dong"), int):
        dong += f", {_so_g6(bc['so_dong_du'])}/{_so_g6(bc['so_dong'])} mục ghi đủ nội dung"
    if bc.get("tep"):
        dong += f" (G6, `{_mot_dong(bc['tep'], 100)}`)"
    lech = kiem_so_trich_g6(dong, json.dumps(cm, ensure_ascii=False) if isinstance(cm, dict) else "")
    if lech:
        return [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — tự kiểm: số không có nguyên văn trong {TEP_SAP_KET_QUA_G6}: "
                f"{', '.join(lech[:6])}]  ", ""]
    return [f"{hien_so_g6(dong)} {NHAN_DOI_CHIEU_G6}  ", ""]


#: nhãn vai của ước lượng TRONG một phân tích độ nhạy (không phải «phân tích chính theo SAP» — §5, 23/11/2026)
NHAN_UOC_LUONG_DO_NHAY = ("ước lượng của phân tích độ nhạy này", "")


def _chinh_cua_do_nhay(tt: dict, ts: dict, sap: Optional[dict]) -> Optional[str]:
    """Ước lượng nào là KẾT QUẢ của một phân tích độ nhạy, theo tham số đặc tả của CHÍNH phân tích đó: gộp ⇒ mô hình
    đặc tả chọn (`mo_hinh` «co_dinh» ⇒ hiệu ứng cố định, vắng ⇒ ngẫu nhiên); còn lại cùng luật với phân tích chính
    (`_phan_tich_chinh_g6`: gán đa trị khi `n_imputations` > 0, Poisson, Cox, đa biến…)."""
    if (ts or {}).get("loai_dac_thu") == "gop" or (tt or {}).get("loai_dac_thu") == "gop":
        return "gop_co_dinh" if str((ts or {}).get("mo_hinh") or "") == "co_dinh" else "gop_ngau_nhien"
    # 27/12/2026: SAP chốt phương pháp CHÍNH là một tỷ lệ kèm KTC Wilson, độ nhạy là Poisson có gán đa trị ⇒ khác họ, bản
    # thảo rơi về bảng ca đầy đủ (chín độ nhạy in cùng một tỷ số 1,05 trong khi số gộp của chúng khác nhau). Họ mô hình
    # của phân tích chính không ràng buộc một độ nhạy: đặc tả của chính nó là căn cứ.
    return _phan_tich_chinh_g6(tt, ts, sap) or _phan_tich_chinh_g6(tt, ts, None)


def _nguong_g6(v: Any) -> str:
    """Ngưỡng xác suất định trước: «10%», «7,5%»."""
    return f"{_so_g6(v)}⟦n⟧"


def _cau_dca_g6(nguong: list, mo_hinh: list, tat_ca: list, dau: str) -> str:
    """So lợi ích ròng của mô hình với hai cách không cần mô hình (can thiệp cho tất cả, không can thiệp ai) ở từng
    ngưỡng định trước — nói thẳng ngưỡng nào mô hình KHÔNG hơn (24/12/2026)."""
    hon = [a > max(b, 0.0) for a, b in zip(mo_hinh, tat_ca)]
    o_dau = ("ở mọi ngưỡng của dải định trước" if all(hon) else "" if not any(hon) else
             "ở các ngưỡng " + ", ".join(_nguong_g6(t) for t, h in zip(nguong, hon) if h))
    khong = [_nguong_g6(t) for t, h in zip(nguong, hon) if not h]
    if not o_dau:
        return (f"{dau}không có ngưỡng nào của dải định trước mà mô hình có lợi ích ròng cao hơn cả hai cách can thiệp cho "
                f"tất cả và không can thiệp ai {NHAN_DOI_CHIEU_G6}  ")
    return (f"{dau}mô hình có lợi ích ròng cao hơn cả hai cách can thiệp cho tất cả và không can thiệp ai {o_dau}"
            + (f"; ở {', '.join(khong)} thì không" if khong else "") + f" {NHAN_DOI_CHIEU_G6}  ")


def _cot_dca_g6(kq: Any) -> Optional[list]:
    """[ngưỡng, số người từ ngưỡng trở lên, lợi ích ròng, can thiệp cho tất cả] của tóm tắt G6; thiếu/lệch dài ⇒ None."""
    dc = kq.get("duong_cong_quyet_dinh") if isinstance(kq, dict) else None
    cot = [dc.get(k) for k in ("nguong", "so_duong_tinh", "mo_hinh", "can_thiep_tat_ca")] if isinstance(dc, dict) else []
    if not cot or not all(isinstance(c, list) and c and len(c) == len(cot[0]) and all(map(_la_so, c)) for c in cot):
        return None
    return cot


def _la_hieu_nang_theo(pt: dict) -> bool:
    """Phân tích dự báo có đo hiệu năng của CÙNG mô hình ở từng phân nhóm (đặc tả khai `hieu_nang_theo`)."""
    ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
    return ts.get("loai_dac_thu") == "du_bao" and bool(ts.get("hieu_nang_theo"))


def _hieu_nang_theo_g6(kq: Any) -> list[dict]:
    """Các biến phân nhóm có bảng hiệu năng trong tóm tắt G6; mục hỏng cấu trúc ⇒ bỏ."""
    ds = kq.get("hieu_nang_theo_nhom") if isinstance(kq, dict) else None
    return [t for t in (ds if isinstance(ds, list) else []) if isinstance(t, dict) and t.get("bien")
            and isinstance(t.get("nhom"), list) and all(isinstance(m, dict) for m in t["nhom"])]


def _khoi_hieu_nang_theo_g6(kq: Any) -> list[str]:
    """Hiệu năng của CHÍNH mô hình phân tích chính ở từng phân nhóm định trước (TRIPOD+AI 2024 mục 23a — 25/12/2026): một
    câu C-statistic kèm khoảng tin cậy và một bảng cho mỗi biến phân nhóm. Trước đó bản thảo gọi C-statistic của mô hình
    khớp lại trong từng giới là «hiệu năng của mô hình ở nam và ở nữ»."""
    ra: list[str] = []
    for t in _hieu_nang_theo_g6(kq):
        b = _mot_dong(t["bien"], 60)
        do = [m for m in t["nhom"] if isinstance(m.get("c_statistic"), dict)]
        h = t.get("hieu_c") if isinstance(t.get("hieu_c"), dict) else {}
        c = [f"{_le_g6(m['c_statistic'].get('auc'))} (`{b}={_mot_dong(m.get('muc'), 40)}`; 95% CI "
             f"{_ci_le_g6(m['c_statistic'].get('ci_95'))})" for m in do]
        ra += ["", "Hiệu năng của cùng mô hình phân tích chính ở từng phân nhóm, giữ nguyên hệ số, không khớp lại: "
                   + ("C-statistic " + (" và ".join(c) if len(c) == 2 else ", ".join(c)) if c else
                      "không phân nhóm nào ước lượng được C-statistic")
                   + (f"; chênh lệch (`{b}={_mot_dong(h['muc'][0], 40)}` trừ `{b}={_mot_dong(h['muc'][1], 40)}`) "
                      f"{_le_g6(h.get('uoc_luong'))} (95% CI {_ci_le_g6(h.get('ci_95'))})" if h else "")
                   + f" {NHAN_DOI_CHIEU_G6}  ", "",
               "| Phân nhóm | Số người | Số biến cố | C-statistic (95% CI) | Độ dốc hiệu chuẩn (95% CI) | Quan sát/kỳ "
               "vọng (95% CI) | Điểm Brier |", "|---|---|---|---|---|---|---|"]
        for m in t["nhom"]:
            dau = f"| `{b}={_mot_dong(m.get('muc'), 40)}` | {_so_g6(m.get('n'))} | {_so_g6(m.get('n_bien_co'))} | "
            if not isinstance(m.get("c_statistic"), dict):
                ra.append(dau + f"Không ước lượng được: {_mot_dong(m.get('ly_do') or 'thiếu số', 80)} | — | — | — |")
                continue
            d = m.get("do_doc") if isinstance(m.get("do_doc"), dict) else None
            ra.append(dau + f"{_le_g6(m['c_statistic'].get('auc'))} ({_ci_le_g6(m['c_statistic'].get('ci_95'))}) | "
                      + (f"{_le_g6(d.get('uoc_luong'), 2)} ({_ci_le_g6(d.get('ci_95'), 2)})" if d else
                         "Không ước lượng được")
                      + f" | {_le_g6(m.get('ty_so_o_e'), 2)} ({_ci_le_g6(m.get('ci_95_o_e'), 2)}) | "
                        f"{_le_g6(m.get('brier'))} |")
        ra += ["", "*Tính trên mẫu phát triển, chưa hiệu chỉnh lạc quan; hiệu chuẩn tốt khi độ dốc và tỷ số quan sát/kỳ "
                   "vọng gần 1.*  ",
               *([f"*`{b}` là yếu tố dự báo của mô hình, nên tổng quan sát bằng tổng kỳ vọng ở từng mức do cách ước "
                  "lượng, không phải bằng chứng hiệu chuẩn tốt.*  "] if t.get("trong_mo_hinh") else []),
               *([f"*{_so_g6(t['n_thieu'])} người thiếu `{b}` không vào bảng này nhưng vẫn ở trong mô hình.*  "]
                 if _la_so(t.get("n_thieu")) and t["n_thieu"] > 0 else [])]
    return ra


def _cau_cong_bang_g6(tt: dict) -> str:
    """Câu so hiệu năng của cùng mô hình giữa các phân nhóm cho đoạn «Tính công bằng» ở Bàn luận; không đủ hai mức đo được
    ⇒ «»."""
    cau: list[str] = []
    for t in _hieu_nang_theo_g6(tt.get("dac_thu")):
        b = _mot_dong(t["bien"], 60)
        do = [m for m in t["nhom"] if isinstance(m.get("c_statistic"), dict)]
        if len(do) < 2:
            continue
        ten = [f"`{b}={_mot_dong(m.get('muc'), 40)}`" for m in do]
        cau.append("Cùng một mô hình có C-statistic " + ", ".join(
            f"{_le_g6(m['c_statistic'].get('auc'))} ở {x}" for m, x in zip(do, ten)))
        h, ci = (t.get("hieu_c") or {}), (t.get("hieu_c") or {}).get("ci_95")
        if isinstance(ci, list) and len(ci) == 2 and all(map(_la_so, ci)):
            cau[-1] += f"; chênh lệch {_le_g6(h.get('uoc_luong'))} (95% CI {_ci_le_g6(ci)})"
            cau.append("Khoảng tin cậy của chênh lệch chứa 0 nên chưa thấy khả năng phân biệt khác nhau giữa hai nhóm, "
                       "nhưng cũng chưa loại trừ được khác biệt trong khoảng này" if ci[0] <= 0 <= ci[1] else
                       "Khoảng tin cậy của chênh lệch không chứa 0: mô hình phân biệt kém hơn ở một nhóm và cần được "
                       "cập nhật, kiểm định lại trước khi dùng cho nhóm đó")
        oe = [(x, m.get("ty_so_o_e"), m.get("ci_95_o_e")) for m, x in zip(do, ten)]
        if not t.get("trong_mo_hinh") and all(_la_so(v) and isinstance(k, list) and len(k) == 2 for _x, v, k in oe):
            lech = [f"mô hình ước lượng nguy cơ {'thấp' if k[0] > 1 else 'cao'} hơn thực tế ở {x}" for x, _v, k in oe
                    if not k[0] <= 1 <= k[1]]
            cau.append("Tỷ số quan sát trên kỳ vọng là " + ", ".join(f"{_le_g6(v, 2)} ở {x}" for x, v, _k in oe)
                       + ("; " + "; ".join(lech) if lech else "; khoảng tin cậy của mọi nhóm đều chứa 1"))
    return ". ".join(cau) + "." if cau else ""


def cong_bang_du_bao_g7(out_dir: Path) -> list[str]:
    """Đoạn «Tính công bằng» ở Bàn luận của mô hình dự báo (TRIPOD+AI 2024 mục 25: diễn giải kết quả gồm cả vấn đề công
    bằng) — 25/12/2026: hai bài dự báo báo hiệu năng theo giới ở Kết quả mà Bàn luận không nói gì. Số đi qua đường kiểm
    chung; đặc tả không đo hiệu năng theo phân nhóm ⇒ nói thẳng là chưa đánh giá; chưa có đặc tả G6 ⇒ ô chờ."""
    out_dir = Path(out_dir)
    for vai in ("nhom_con", "chinh"):
        d = _dong_g6_da_kiem(out_dir, vai, _la_hieu_nang_theo, _cau_cong_bang_g6)
        if d:
            nhan = nhan_bien_g7(out_dir, out_dir.name)

            def _ten(m: Any) -> str:
                muc = ((nhan.get(m.group(1)) or {}).get("ma") or {}).get(re.sub(r"[.,]0$", "", m.group(2)))
                return f"nhóm {_ha_dau(_nhan_gon(muc, 60))}" if muc else m.group(0)
            d = re.sub(r"`(\w+)=([^`]+)`", _ten, d)
            return [f"*Tính công bằng:* {d} Hiệu năng theo các đặc điểm khác chưa được đánh giá.  ", ""]
    ds = _doc_json_g7(out_dir / "G6_DAC_TA_SAP.json").get("phan_tich")
    if any(isinstance(x, dict) and (x.get("tham_so") or {}).get("loai_dac_thu") == "du_bao"
           for x in (ds if isinstance(ds, list) else [])) and not any(
               isinstance(x, dict) and _la_hieu_nang_theo(x) for x in ds):
        return ["*Tính công bằng:* Nghiên cứu chưa đánh giá hiệu năng của mô hình này riêng ở từng nhóm người bệnh, nên "
                "chưa biết mô hình có kém chính xác hơn ở nhóm nào hay không.  ", ""]
    return ["*Tính công bằng:* [CẦN KẾT QUẢ THẬT — hiệu năng của cùng mô hình ở từng phân nhóm định trước (đặc tả G6 khai "
            "`hieu_nang_theo`)]  ", ""]


def _khoi_du_bao_them_g6(kq: dict) -> list[str]:
    """Đường cong quyết định (bảng) và phép kiểm quan hệ tuyến tính với logit của mô hình dự báo — 24/12/2026: SAP mẫu
    hứa cả hai, bản thảo chỉ có hình và không có số nào. Tóm tắt không có khối nào ⇒ không thêm dòng nào."""
    ra: list[str] = []
    cot = _cot_dca_g6(kq)
    if cot:
        ra += ["", _cau_dca_g6(cot[0], cot[2], cot[3], "Trong mẫu, chưa hiệu chỉnh lạc quan, "), "",
               "*Lợi ích ròng của mô hình dự báo theo dải ngưỡng xác suất định trước*  ", "",
               "| Ngưỡng xác suất | Số người từ ngưỡng trở lên | Lợi ích ròng của mô hình | Can thiệp cho tất cả |",
               "|---|---|---|---|",
               *[f"| {_nguong_g6(t)} | {_so_g6(n)} | {_le_g6(a)} | {_le_g6(b)} |" for t, n, a, b in zip(*cot)]]
    pt = kq.get("phi_tuyen") if isinstance(kq.get("phi_tuyen"), dict) else {}
    chung = pt.get("chung") if isinstance(pt.get("chung"), dict) else {}
    if _la_so(chung.get("p")):
        tung = [h for h in pt.get("tung_yeu_to") or [] if isinstance(h, dict)]
        lech = [f"`{_mot_dong(h.get('bien'), 60)}`" for h in tung if _la_so(h.get("p")) and h["p"] < 0.05]
        ra += ["", "Quan hệ tuyến tính của các yếu tố dự báo liên tục với logit, kiểm bằng spline bậc ba bị ràng buộc bốn "
                   f"nút: kiểm chung χ² = {_le_g6(chung.get('chi2'), 2)} (df = {_so_g6(chung.get('df'))}), p = "
                   f"{_p_g6(chung['p'])}"
                   + ("; từng yếu tố: " + ", ".join(
                       f"`{_mot_dong(h.get('bien'), 60)}` p = {_p_g6(h['p'])}" if _la_so(h.get("p")) else
                       f"`{_mot_dong(h.get('bien'), 60)}` không kiểm được" for h in tung) if len(tung) > 1 else "")
                   + f" {NHAN_DOI_CHIEU_G6}  "]
        if chung["p"] < 0.05:
            ra.append("Giả định tuyến tính bị bác bỏ" + (f" ở {', '.join(lech)}" if lech else "")
                      + "; mô hình định trước vẫn được giữ, không đổi dạng yếu tố dự báo sau khi thấy dữ liệu.  ")
    return ra + _khoi_hieu_nang_theo_g6(kq)


def _bang_lac_quan_g6(bt: Any, kq: Any = None) -> list[str]:
    """Bảng hiệu chỉnh lạc quan bằng bootstrap của mô hình dự báo (24/12/2026, TRIPOD+AI 2024 mục 12, 23a): C-statistic,
    độ dốc hiệu chuẩn, hiệu chuẩn chung — biểu kiến, lạc quan trung bình, sau hiệu chỉnh. Thiếu số nào ⇒ rỗng."""
    bt = bt if isinstance(bt, dict) else {}
    bk, lq = (bt.get(k) if isinstance(bt.get(k), dict) else {} for k in ("bieu_kien", "lac_quan_tb"))
    hang = [("C-statistic", bk.get("c"), lq.get("c"), bt.get("c_hieu_chinh")),
            ("Độ dốc hiệu chuẩn", bk.get("do_doc"), lq.get("do_doc"), bt.get("do_doc_hieu_chinh")),
            ("Hiệu chuẩn chung (calibration-in-the-large)", bk.get("citl"), lq.get("citl"), bt.get("citl_hieu_chinh"))]
    if not _la_so(bt.get("B_hop_le")) or not all(_la_so(x) for h in hang for x in h[1:]):
        return []
    return [f"Khớp lại mô hình trên {_so_g6(bt['B_hop_le'])} mẫu bootstrap {NHAN_DOI_CHIEU_G6}  ", "",
            "| Chỉ số | Biểu kiến | Lạc quan trung bình | Sau hiệu chỉnh |", "|---|---|---|---|",
            *[f"| {ten} | " + " | ".join(_le_g6(x, "z" if ten.startswith("Hiệu chuẩn chung") else 3) for x in so) + " |"
              for ten, *so in hang], *_bang_dca_hieu_chinh_g6(bt, kq)]


def _bang_dca_hieu_chinh_g6(bt: dict, kq: Any) -> list[str]:
    """Lợi ích ròng sau hiệu chỉnh lạc quan ở từng ngưỡng (Vickers 2008); lượt không có dải ngưỡng ⇒ rỗng."""
    cot, hc = _cot_dca_g6(kq), bt.get("loi_ich_rong_hieu_chinh")
    if not cot or not isinstance(hc, list) or len(hc) != len(cot[0]) or not all(map(_la_so, hc)):
        return []
    return ["", _cau_dca_g6(cot[0], hc, cot[3], "Sau hiệu chỉnh lạc quan, "), "",
            "| Ngưỡng xác suất | Lợi ích ròng biểu kiến | Sau hiệu chỉnh | Can thiệp cho tất cả |", "|---|---|---|---|",
            *[f"| {_nguong_g6(t)} | {_le_g6(a)} | {_le_g6(h)} | {_le_g6(b)} |"
              for t, a, h, b in zip(cot[0], cot[2], hc, cot[3])]]


def _cau_do_nhay_co_dinh_g6(tt: dict) -> list[str]:
    """Độ nhạy «hiệu ứng cố định» chạy cùng lượt với phân tích gộp chính (mỗi lượt tính cả hai mô hình) nên tóm tắt trùng
    nhau; ước lượng của ĐỘ NHẠY là dòng cố định, không phải «bằng đúng phân tích chính» (24/12/2026)."""
    dt = tt.get("dac_thu") if tt.get("loai_dac_thu") == "gop" else None
    if not isinstance(dt, dict) or dt.get("rr_gop_co_dinh") is None or not dt.get("ci_95_co_dinh"):
        return []
    return [f"Cùng dữ liệu với phân tích chính, gộp theo hiệu ứng cố định: RR = {_le_g6(dt['rr_gop_co_dinh'], 2)} (95% CI "
            f"{_ci_le_g6(dt['ci_95_co_dinh'], 2)}), so với hiệu ứng ngẫu nhiên {_le_g6(dt.get('rr_gop_ngau_nhien'), 2)} "
            f"({_ci_le_g6(dt.get('ci_95'), 2)}); bảng và hình không lặp lại.  "]


def _trung_phan_tich_chinh_g6(tt: dict, chinh: Any) -> bool:
    """Độ nhạy của một phân tích ĐẶC THÙ có mọi ước lượng trùng lượt chính (không kể khối bootstrap) hay không."""
    def _loi(x: dict) -> dict:
        return {k: v for k, v in x["dac_thu"].items() if k not in (
            "bootstrap", "ghi_chu", "duong_cong_quyet_dinh", "phi_tuyen", "hieu_nang_theo_nhom")}

    return bool(isinstance(chinh, dict) and tt.get("loai_dac_thu")
                and tt.get("loai_dac_thu") == chinh.get("loai_dac_thu") and isinstance(tt.get("dac_thu"), dict)
                and isinstance(chinh.get("dac_thu"), dict) and tt.get("n_total") == chinh.get("n_total")
                and _loi(tt) and _loi(tt) == _loi(chinh))


def dung_do_nhay_g6(out_dir: Path, sap: Optional[dict] = None, dinh_tinh: bool = False) -> Optional[list[str]]:
    """§5 PHÂN TÍCH ĐỘ NHẠY — ĐỦ mọi phân tích vai «do_nhay» SAP cam kết (đặc tả G6), mỗi phân tích một khối chép số từ
    tóm tắt riêng của nó (23/11/2026: §5 từng chỉ có dòng gán đa trị của lượt chính — phân tích theo đề cương của thử
    nghiệm không kém hơn/thử nghiệm cụm, định nghĩa thay thế, loại theo dõi ngắn… SAP cam kết mà bản thảo bỏ im ⇒ báo
    cáo chọn lọc). Cùng luật kiểm như kết cục phụ (`dung_ket_cuc_phu_g6`); mục đặc tả mà chỉ mục chưa có ⇒ ô chờ.
    Ước lượng của từng phân tích theo ĐẶC TẢ của chính nó (`_chinh_cua_do_nhay`): độ nhạy có gán đa trị ⇒ bảng gán đa
    trị; độ nhạy ca đầy đủ ⇒ mô hình không gán đa trị. None ⇒ không có đặc tả lẫn chỉ mục (bản thảo giữ §5 cũ)."""
    luot_chinh = G7Q._read_json(Path(out_dir) / "G6_analysis_summary.json")
    loc_chinh = str((_dac_ta_chinh_g6(out_dir) or {}).get("loc") or "").strip()

    def khoi(tt: dict, ten: str, gate: str, ts: dict) -> list[str]:
        # 24/12/2026 (đọc bài dự báo): hai độ nhạy in lại đúng bảng OR của phân tích chính, còn chỉ số sau hiệu chỉnh lạc
        # quan — lý do chạy bootstrap — thì không có ở bảng nào
        if tt.get("loai_dac_thu") != "dinh_tinh" and _trung_phan_tich_chinh_g6(tt, luot_chinh):
            lac_quan = _bang_lac_quan_g6((tt.get("dac_thu") or {}).get("bootstrap"), tt.get("dac_thu"))
            don_vi = "nghiên cứu" if tt.get("loai_dac_thu") == "gop" else "người"
            # tiêu chí loại không loại ai thì phép này không kiểm được điều gì: nói vậy, không để người đọc hiểu là «vững»
            return lac_quan or ([f"Không {don_vi} nào bị loại theo tiêu chí của phân tích này, nên ước lượng bằng đúng phân "
                                 "tích chính và phân tích này không cho thêm thông tin về độ vững của kết quả.  "]
                                if str(ts.get("loc") or "").strip() != loc_chinh else
                                _cau_do_nhay_co_dinh_g6(tt) or
                                ["Ước lượng bằng đúng phân tích chính nên không lặp lại bảng và hình.  "])
        # Đoạn diễn giải không kém hơn/tương đương của G6 KHÔNG nhân bản thành một ô chờ cho mỗi phân tích độ nhạy:
        # chiều diễn giải và kết luận (vững ở cả ITT lẫn theo đề cương) là MỘT đoạn người viết ở §3; mỗi mục §5 chỉ
        # chép số (RD + KTC đặt cạnh biên) của chính phân tích đó.
        tt = {k: v for k, v in tt.items() if k != "hypothesis_interpretation"}
        # 23/11/2026: kiểm tra «hai người mã hoá» của định tính — kết quả là độ thống nhất, không chép lại bảng chủ đề
        kappa = _dong_thuan_hai_nguoi_g6(tt.get("dac_thu")) if tt.get("loai_dac_thu") == "dinh_tinh" else []
        if kappa:
            return kappa[1:]
        return _khoi_theo_vai_g6(tt, ten, gate, _chinh_cua_do_nhay(tt, ts, sap), ts, NHAN_UOC_LUONG_DO_NHAY)[0]

    return dung_ket_cuc_phu_g6(
        out_dir, vai="do_nhay", chon=lambda _pt: True,
        ten_loai="kiểm tra độ tin cậy" if dinh_tinh else "phân tích độ nhạy",
        # 15/12/2026 (CONSORT 2025 mục 28 — phân biệt định trước với hậu kiểm; đo trên bản thảo thí điểm rct_thi_diem:
        # mục 28 thiếu vì khối không nói phân tích là định trước): mọi phân tích vai «do_nhay» của đặc tả G6 bắt buộc
        # có `sap_muc` + neo có trong SAP ĐÃ KHOÁ trước khi xem dữ liệu (`chay_sap_g6.kiem`) ⇒ là phân tích định trước
        tieu_de_khoi=(("*Kiểm tra độ tin cậy theo SAP" if dinh_tinh else "*Phân tích độ nhạy định trước theo SAP đã khoá")
                      + f" — chép từ chỉ mục SAP G6 (`{TEP_SAP_KET_QUA_G6}`), mỗi phân tích một tóm tắt riêng*  "),
        khoi_fn_dt=khoi)


def khoi_do_nhay_khung(out_dir: Path) -> list[str]:
    """§5 của bản khung (chưa có tóm tắt G6 hợp lệ): mỗi phân tích độ nhạy đặc tả G6 cam kết một dòng chờ kết quả thật
    — không để §5 chỉ còn câu chung «từ SAP» khi danh sách đã chốt. Không có đặc tả ⇒ [] (giữ khung cũ)."""
    try:
        import chay_sap_g6 as CSG  # noqa: PLC0415

        dac_ta = CSG.doc_dac_ta(Path(out_dir))
    except Exception:  # noqa: BLE001 — chưa có/không đọc được đặc tả
        return []
    ds = [x for x in (dac_ta.get("phan_tich") or []) if isinstance(x, dict) and x.get("vai") == "do_nhay" and x.get("id")]
    dong = []
    for x in ds:
        tieu_de = f"**`{_mot_dong(x['id'], 60)}`** (SAP {_mot_dong(x.get('sap_muc') or '—', 20)})"
        if x.get("mo_ta"):
            tieu_de += f" — {_loi_van(x['mo_ta'])}"
        dong += [f"{tieu_de}: [CẦN KẾT QUẢ THẬT — chạy phân tích độ nhạy này theo đặc tả G6 trên dữ liệu đã khoá "
                 "(`chay_sap_g6.py chay`)]  ", ""]
    return dong


def _co_phan_nhom_gop(out_dir: Path) -> bool:
    """Đặc tả G6 có lượt phân nhóm của phân tích gộp — lượt đó luôn kiểm định Q giữa nhóm."""
    ds = _doc_json_g7(Path(out_dir) / "G6_DAC_TA_SAP.json").get("phan_tich")
    return any(isinstance(x, dict) and _la_phan_nhom_gop(x) for x in (ds if isinstance(ds, list) else []))


def _la_phan_nhom_gop(pt: dict) -> bool:
    ts = pt.get("tham_so") if isinstance(pt.get("tham_so"), dict) else {}
    return ts.get("loai_dac_thu") == "gop" and bool(ts.get("phan_nhom"))


def dung_phan_nhom_g6(out_dir: Path) -> Optional[list[str]]:
    """§3b PHÂN NHÓM TIỀN ĐỊNH của phân tích gộp (PRISMA 2020 mục 20c, 22/11/2026): lượt `nhom_con` của chay_sap_g6 có
    `phan_nhom` — CÙNG luật kiểm như kết cục phụ (sha256 bản khoá, đặc tả còn hiệu lực, ước lượng trùng chỉ mục, mọi
    số nguyên văn trong tóm tắt của chính lượt đó); chỉ chép RR từng phân nhóm + kiểm định khác biệt giữa nhóm. Phân
    nhóm không phải gộp (22/12/2026) ⇒ khối số theo loại phân tích, cùng luật kiểm; đặc tả không khai phân nhóm ⇒ None."""
    tieu_de = (f"*Phân nhóm tiền định — chép từ chỉ mục SAP G6 (`{TEP_SAP_KET_QUA_G6}`), mỗi phân tích một tóm tắt "
               "riêng; chỉ diễn giải thăm dò*  ")
    dong = dung_ket_cuc_phu_g6(
        out_dir, vai="nhom_con", chon=_la_phan_nhom_gop, ten_loai="phân nhóm", tieu_de_khoi=tieu_de,
        khoi_fn=lambda tt, _ten, _gate: _khoi_phan_nhom_gop_g6((tt.get("dac_thu") or {}).get("phan_nhom")))
    # 25/12/2026: mô hình dự báo — hiệu năng của chính mô hình đó ở từng phân nhóm, không chép lại bảng hệ số
    hn = dung_ket_cuc_phu_g6(
        out_dir, vai="nhom_con", chon=_la_hieu_nang_theo, ten_loai="phân nhóm", tieu_de_khoi=tieu_de,
        khoi_fn=lambda tt, _ten, _gate: _khoi_hieu_nang_theo_g6(tt.get("dac_thu"))[1:]) or []
    dong = [*(dong or []), *(hn[2:] if dong else hn)]
    # 22/12/2026 (L30): phân nhóm của thiết kế KHÁC phân tích gộp (tỷ lệ theo phòng khám, nhóm tuổi…) từng bị bỏ im — SAP
    # cam kết, G6 đã chạy, bản thảo không nhắc
    khac = dung_ket_cuc_phu_g6(out_dir, vai="nhom_con", ten_loai="phân nhóm", tieu_de_khoi=tieu_de,
                               chon=lambda pt: not _la_phan_nhom_gop(pt) and not _la_hieu_nang_theo(pt))
    khac = [_CHUA_CHAY_MO_HINH.sub(_cau_phan_nhom_nho, d).replace(
        "Mô hình dự báo (G6, ", "Mô hình dự báo khớp lại riêng trong phân nhóm này, không phải hiệu năng của mô hình "
                                "chính (G6, ") for d in khac or []]
    tat_ca = [*(dong or []), *(khac[2:] if dong else khac)]
    return ["**§3b Phân nhóm tiền định (SAP):**  ", *tat_ca, *khoi_so_sanh_phan_nhom_g7(out_dir),
            *khoi_mo_ta_theo_gioi_g7(out_dir)] if tat_ca else None


_CHUA_CHAY_MO_HINH = re.compile(r": \[CẦN THỐNG KÊ VIÊN — G6 không chạy mô hình: ([^\[\]]+)\]")


def _cau_phan_nhom_nho(m: Any) -> str:
    """24/12/2026 (kịch bản rct_bat_cheo, phân nhóm nữ 18 người): rào cỡ mẫu của G6 không cho chạy mô hình ở MỘT PHÂN NHÓM
    là kết quả phải báo cáo kèm lý do, không phải ô chờ ai quyết — ô đó từng thành «chưa có thông tin». Phân tích chính
    và độ nhạy bị rào thì vẫn là ô chờ thống kê viên."""
    ly = m[1].strip().rstrip(".")
    return f": không ước lượng ở phân nhóm này, vì {_ha_chu_dau(ly)}."


def khoi_so_sanh_phan_nhom_g7(out_dir: Path) -> list[str]:
    """§3c So sánh ước lượng GIỮA các phân nhóm — chép khối `phan_nhom` của chỉ mục G6 (23/12/2026, SAP §7). Bản thảo từng
    chỉ đặt hai ước lượng nam/nữ cạnh nhau: người đọc tự suy ra khác biệt từ hai giá trị p riêng, trái STROBE 12b và
    CONSORT 2025. Mỗi phép so sánh một đoạn: ước lượng từng phân nhóm, tỷ số hoặc hiệu giữa hai phân nhóm kèm KTC 95%,
    một p tương tác, diễn giải thăm dò. SAP không định trước ⇒ rỗng; không so được vì dữ liệu ⇒ nói rõ lý do."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    out_dir = Path(out_dir)
    cm = G7Q._read_json(out_dir / TEP_SAP_KET_QUA_G6)
    kh = cm.get("phan_nhom") if isinstance(cm, dict) and isinstance(cm.get("phan_nhom"), dict) else {}
    if not (kh.get("so_sanh") or kh.get("khong_so")):
        return []
    dau = ["", f"**§3c {SPN.TIEU_DE_BAN_THAO} (SAP §7):**  "]
    khoa = G7Q._read_json(out_dir / "DATA_LOCK_manifest.json")
    sha_khoa, sha_cm = (str((x or {}).get("sha256") or "").strip().lower() for x in (khoa, cm.get("du_lieu_khoa")))
    if khoa.get("status") != "LOCKED_FOR_ANALYSIS" or not sha_cm or sha_cm != sha_khoa:
        return [*dau, f"[CẦN KẾT QUẢ THẬT — {TEP_SAP_KET_QUA_G6} không chạy trên bản khoá hiện hành — không chép phép so "
                      "sánh giữa các phân nhóm]  "]
    nguyen_van = json.dumps(kh, ensure_ascii=False)
    ra: list[str] = []
    for s in kh.get("so_sanh") or []:
        ten = [_mot_dong(m["ten"], 80) for m in s["muc"]]
        so = [f"{_le_g6(m['uoc_luong'])} (95% CI {_ci_le_g6(m['ci_95'])})" for m in s["muc"]]
        if "kieu" in s:
            giua = (f"{'tỷ số' if s['kieu'] == 'ty_so' else 'hiệu'} giữa hai phân nhóm",
                    f"{_le_g6(s['uoc_luong'])} (95% CI {_ci_le_g6(s['ci_95'])})")
        else:
            giua = (f"Cochran Q với {s['df']} bậc tự do", _le_g6(s["q"], 2))
        lech = kiem_so_trich_g6(" ".join([*so, giua[1]]), nguyen_van)  # số trong tên phân nhóm («≥ 60 tuổi») không xét
        tung = [f"{x} ở phân nhóm {t}" for x, t in zip(so, ten)]
        do = f"{s['thuoc_do']} {_ha_chu_dau(s['mo_hinh'])}"
        if do == "β hiệu chỉnh":
            tts = [_tom_tat_phan_tich_g7(out_dir, cm, m.get("id")) for m in s["muc"]]
            do = ten_he_so_g7(tts[0], True) if len({so_sanh_hai_nhom_g7(t) for t in tts}) == 1 else do
        cau = (f"{do} {', '.join(tung[:-1])} và {tung[-1]}; "
               f"{giua[0]}{f' ({ten[1]} so với {ten[0]})' if 'kieu' in s else ''} {giua[1]}")
        nhan = f"Theo `{s['bien']}`" + (f", {_mot_dong(s['cap'], 80)}" if s.get("cap") else "")
        if lech:
            ra.append(f"{nhan}: [CẦN THỐNG KÊ VIÊN — tự kiểm: số không có nguyên văn trong {TEP_SAP_KET_QUA_G6}: "
                      f"{', '.join(lech[:6])}]  ")
            continue
        cum = (" Các phân nhóm có chung cụm nên hai ước lượng không hoàn toàn độc lập, phép so sánh chỉ gần đúng."
               if s.get("chung_cum") else "")
        dien_giai = SPN.cau_dien_giai(s, (cm.get("da_so_sanh") or {}).get("alpha"))
        ra += [f"{nhan}: {hien_so_g6(cau)}, p tương tác {SPN.chu_p(s['p'])}. {NHAN_DOI_CHIEU_G6} "
               f"{CTB.hoa_dau(dien_giai)}.{cum}  ", ""]
    for x in kh.get("khong_so") or []:
        theo = f" theo `{x['bien']}`" if x.get("bien") else ""
        ra.append(f"Không so sánh được ước lượng giữa các phân nhóm{theo}: {_loi_van(x.get('ly_do'))}.  ")
    return [*dau, *ra]


def _theo_gioi_g7(out_dir: Path) -> dict:
    """G6 đã so sánh, chỉ mô tả riêng, hay không so sánh được nam với nữ (`gioi_tinh_sager.theo_gioi`). Chỉ mục G6 không
    chạy trên bản dữ liệu đang khoá ⇒ {}: không diễn giải kết quả của lượt cũ."""
    import gioi_tinh_sager as GTS  # noqa: PLC0415
    import hop_dong_sap as HD  # noqa: PLC0415

    out_dir = Path(out_dir)
    cm, khoa = (_doc_json_g7(out_dir / t) for t in (TEP_SAP_KET_QUA_G6, "DATA_LOCK_manifest.json"))
    sha = str(khoa.get("sha256") or "").strip().lower()
    if khoa.get("status") != "LOCKED_FOR_ANALYSIS" or not sha or sha != str(
            (cm.get("du_lieu_khoa") or {}).get("sha256") or "").strip().lower():
        return {}
    nhan = nhan_bien_g7(out_dir, out_dir.name)
    chot = GTS.phan_nhom_trong(HD.dong(_hop_dong_sap(out_dir, out_dir.name), 7)) or {}
    return GTS.theo_gioi(cm, lambda bien, muc: ((nhan.get(bien) or {}).get("ma") or {}).get(
        re.sub(r"[.,]0$", "", muc), muc), chot.get("cach"))


def khoi_mo_ta_theo_gioi_g7(out_dir: Path) -> list[str]:
    """Đoạn cuối phần phân nhóm khi không có phép so sánh nam với nữ — SAP §7 không định trước, hoặc số liệu không cho làm
    (26/12/2026, SAGER 2016 B1.7): hai ước lượng của nam và nữ cạnh nhau, và câu nói chúng chỉ để mô tả. Trước đó người đọc
    phải tự ghép hai khối số cách nhau cả trang rồi tự suy ra có khác biệt hay không. Số chép từ chỉ mục G6, tự kiểm nguyên
    văn như mọi số khác; đã có phép so sánh, hoặc không phân nhóm theo giới tính ⇒ []."""
    import gioi_tinh_sager as GTS  # noqa: PLC0415

    tg = _theo_gioi_g7(out_dir)
    do = tg.get("uoc_luong") or {}

    def _so(ten: str, v: tuple) -> str:
        phan_tram = ten.startswith("tỷ lệ")
        le, dv = (1, "%") if phan_tram else (3, "")
        return f"{_le_g6(v[0], le)}{dv}" + (f" (95% CI {_ci_le_g6(v[1], le)}{dv})" if v[1] else "")

    if any(k.startswith("β hiệu chỉnh") for k in do):
        tts = [t for x in _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6).get("phan_tich") or []
               if isinstance(x, dict) and x.get("vai") == "nhom_con"
               for t in [_doc_json_g7(Path(out_dir) / f"{x.get('gate')}_analysis_summary.json")] if t]
        if tts and len({so_sanh_hai_nhom_g7(t) for t in tts}) == 1:
            do = {re.sub(r"^β hiệu chỉnh", ten_he_so_g7(tts[0], True), k): v for k, v in do.items()}
    so = [(ten, _so(ten, nam), _so(ten, nu)) for ten, (nam, nu) in do.items()]
    lech = kiem_so_trich_g6(" ".join(x for d in so for x in d[1:]), json.dumps(do, ensure_ascii=False))
    if lech:
        return ["", f"[CẦN THỐNG KÊ VIÊN — tự kiểm: số theo giới tính không có nguyên văn trong {TEP_SAP_KET_QUA_G6}: "
                    f"{', '.join(lech[:6])}]  "]
    van = hien_so_g6(GTS.cau_mo_ta_rieng(so, str(tg.get("cach"))))
    return ["", f"{van} {NHAN_DOI_CHIEU_G6}  "] if van else []


#: phân tích mô tả nói về việc tuyển chọn: sơ đồ chọn, người bị loại so với người vào mẫu
_VE_TUYEN_CHON = re.compile(r"^Sơ đồ (?:chọn|luồng)\b|\bbị loại\b|\bkhông (?:đồng ý )?tham gia\b", re.I)


def ve_tuyen_chon_g7(mo_ta: Any) -> bool:
    """Phân tích mô tả nói về việc tuyển chọn? Chỉ xét vế đầu của lời tả: phân tích đồng thuận hai người trích cũng nhắc
    «hồ sơ bị loại» ở vế sau."""
    return bool(_VE_TUYEN_CHON.search(str(mo_ta or "").split("; ")[0]))


#: ước lượng chính nằm ở BẢNG của mô hình nào, theo tên `_phan_tich_chinh_g6` trả về; «khong_ro»: có mô hình hiệu chỉnh mà
#: không xác định được mô hình nào là chính
_KHOI_CUA_CHINH = {"mi": "multiple_imputation", "poisson_pr": "poisson_pr", "multivariate": "multivariate",
                   "ordinal": "ordinal", "khong_ro": ""}


def _loai_uoc_luong_chinh_g7(tt: dict, chinh: Optional[str]) -> Optional[str]:
    """`chinh`; hồi quy thứ tự của lượt chính ⇒ «ordinal»; có mô hình hiệu chỉnh mà vai chưa rõ ⇒ «khong_ro»."""
    if chinh or tt.get("loai_dac_thu"):
        return chinh
    if isinstance(tt.get("ordinal"), dict):
        return "ordinal"
    sv = tt.get("survival")
    co = isinstance(sv, dict) and isinstance(sv.get("adjusted"), dict) or not _khong_hiep_bien_g6(tt) and any(
        isinstance(tt.get(k), dict) and tt[k].get("results") for k in ("multiple_imputation", "poisson_pr", "multivariate"))
    return "khong_ro" if co else None


def hang_uoc_luong_chinh_g7(tt: dict, chinh: Optional[str]) -> list[str]:
    """Hàng phơi nhiễm của mô hình chính, dạng bảng thô như ở mục Kết quả (tiêu đề cột, dòng ngăn, các hàng); [] khi ước
    lượng chính không nằm ở bảng mô hình."""
    mh, dt = tt.get(_KHOI_CUA_CHINH.get(chinh or "", "")), tt.get("dac_ta_phan_tich")
    g = str(dt.get("group") or "") if isinstance(dt, dict) else ""
    if not g or not isinstance(mh, dict):
        return []
    hang = [r for r in mh.get("results") or [] if isinstance(r, dict) and (
        str(r.get("variable")) == g or str(r.get("variable")).startswith(g + "_"))]
    bang = [d for d in _bang_mo_hinh_g6("", {"results": hang}, _khong_hiep_bien_g6(tt)) if d.startswith("|")]
    if bang and bang[0].startswith("| Biến | β |"):  # các hàng này chỉ của biến nhóm nên gọi được đúng tên
        bang[0] = bang[0].replace("| β |", f"| {ten_he_so_g7(tt)} |", 1)
    return bang


def ty_le_ket_cuc_chinh_g7(out_dir: Path, tt: Any) -> list[str]:
    """Câu tỷ lệ của KẾT CỤC CHÍNH trong các phân tích mô tả của SAP, bỏ phần tên phương pháp tính khoảng tin cậy. Đề tài vừa
    mô tả vừa phân tích có hai mục tiêu: Tóm tắt chỉ báo mô hình là bỏ mất kết quả của mục tiêu thứ nhất."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt, dict) else None
    cot = str(dt.get("outcome") or "") if isinstance(dt, dict) else ""

    def _khoi(tt_pt: dict, ten: str, gate: str) -> list[str]:
        ds = [{k: v for k, v in r.items() if k != "canh_bao"} for r in tt_pt.get("ty_le") or [] if isinstance(r, dict)
              and str(r.get("cot")) == cot and not r.get("error") and not r.get("chi_dem")]
        return _khoi_uoc_luong_g6({"ty_le": ds[:1]}, ten, gate) if ds else []

    dong = dung_ket_cuc_phu_g6(out_dir, vai="mo_ta", ten_loai="kết quả mô tả", khoi_fn=_khoi) if cot else None
    cau = next((d for d in dong or [] if d.startswith("Tỷ lệ ") and NHAN_DOI_CHIEU_G6 in d), "")
    return [re.sub(r"(\(95% CI [^;()]*);[^\n]*\)(?= \[)", r"\1)", cau)] if cau else []


def _cau_tu_bang_g7(bang: Any) -> str:
    """Hàng của bảng mô hình ⇒ «Thời gian tập (phút), mỗi 10 phút: OR hiệu chỉnh = 0,80 (95% CI 0,71–0,90), p < 0,001»;
    nhiều mức thì mỗi mức một vế. Có ô chờ hoặc G6 không báo khoảng tin cậy ⇒ chuỗi rỗng."""
    o = [[x.strip() for x in str(d).strip().strip("|").split("|")] for d in bang or [] if not str(d).startswith("|---")]
    if len(o) < 2 or any(len(h) != 4 or "[CẦN" in " ".join(h) or not re.search(r"\d", h[2]) for h in o[1:]):
        return ""
    ve = []
    for ten, so, ci, p in o[1:]:
        ten = re.sub(r"^(.+?): (.+ so với .+)$", r"\1 (\2)", ten)  # «Nhóm: Can thiệp so với Chứng» ở ô bảng
        ve.append(f"{ten}: {o[0][1]} = {so} (95% CI {ci}), p {p if p.startswith('<') else '= ' + p}")
    return CTB.hoa_dau("; ".join(ve)) + f" {NHAN_DOI_CHIEU_G6}"


#: loại phân tích đặc thù mà một câu ước lượng chính là đủ cho dòng Results. Loại khác thì kết quả chính nằm trong cả một
#: bảng (Se và Sp, hệ số từng đoạn, giới hạn đồng thuận, mạng lưới), gồm hai so sánh (giai thừa), phải là số đã hiệu
#: chỉnh lạc quan (dự báo), phải kèm số người tham gia (phân tích gộp) hoặc kết quả từng nhóm (đo lặp, kết cục đếm của
#: thử nghiệm): lấy một câu thì Tóm tắt thiếu hoặc sai ý
_DAC_THU_DU_MOT_CAU = frozenset({"ca_thuan_tap", "canh_tranh", "di_truyen", "diem_xu_huong", "mot_nhanh", "sccs",
                                 "sinh_thai", "truoc_sau"})
#: câu kết quả của từng nhóm, G6 in trước ước lượng khi so hai nhóm: «Khỏi bệnh — nhóm A: 57/118 (48,3%); nhóm B: …»;
#: chữ số phải đứng trước dấu «[» vì nhãn đối chiếu cũng có số (G6)
_CAU_HAI_NHOM = re.compile(r"\s*[^|>#*\[\n]{3,200} — nhóm [^;|\n]+: [^;|\n]*\d[^;|\n]*; nhóm [^;|\n]+: [^;|\[\n]*\d")
#: biến thể mà chuẩn đòi Tóm tắt nêu thêm số người hoặc số cụm theo trình tự (CONSORT bắt chéo 2019 và CONSORT-SW 2018,
#: mục 1b); hệ số trong bảng của thử nghiệm bắt chéo còn mang tên biến trình tự, không phải tên can thiệp
_BIEN_THE_TU_VIET_TOM_TAT = frozenset({"crossover", "stepped_wedge"})
#: khoảng tin cậy có đủ hai đầu là số; «KTC 95% theo t (bậc tự do số chu kỳ − 1)» là câu nói về cách tính
_KTC_HAI_DAU = re.compile(r"\b(?:CI|KTC)\b(?:\s*95\s*%)?[^\d\n]{0,30}[-−]?\d+(?:[.,]\d+)?%?\s*(?:–|đến)\s*[-−]?\d")
O_CHO_TOM_TAT = "[CẦN KẾT QUẢ THẬT — không điền trước khi phân tích xong]"


def _hai_nhom_song_con_g7(tt: Any) -> str:
    """«Số người có biến cố — nhóm A: 157/328 (nguy cơ tích luỹ tới mốc 12 tháng: 49,5%); nhóm B: …» cho Tóm tắt của
    bài sống còn. CONSORT cho tóm tắt đòi kết quả của từng nhóm bên cạnh ước lượng; tỷ số nguy cơ tức thời đứng một
    mình không cho biết bao nhiêu người có biến cố. Không phải so hai nhóm hoặc thiếu số ⇒ rỗng."""
    tt = tt if isinstance(tt, dict) else {}
    if tt.get("loai_dac_thu") or not isinstance(tt.get("survival"), dict) or not _cap_hai_nhom_g7(tt):
        return ""
    km = tt["kaplan_meier"]
    nc = km.get("nguy_co_tich_luy") if isinstance(km.get("nguy_co_tich_luy"), dict) else {}
    tl, ve = nc.get("groups") if isinstance(nc.get("groups"), dict) else {}, []
    for i, (g, v) in enumerate(km["groups"].items()):
        n, bc = (v.get("n"), v.get("n_events")) if isinstance(v, dict) else (None, None)
        if not (_la_so(n) and _la_so(bc)):
            return ""
        x = (tl.get(g) or {}).get("nguy_co")
        moc = "" if i else (f"nguy cơ tích luỹ tới mốc {_so_g6(nc.get('moc'))} (đơn vị của "
                            f"`{_mot_dong(nc.get('cot_thoi_gian', '?'), 60)}`): ")
        ve.append(f"nhóm `{_mot_dong(g)}`: {_so_g6(bc)}/{_so_g6(n)}" + (f" ({moc}{_pt_g6(x)})" if _la_so(x) else ""))
    return "Số người có biến cố — " + "; ".join(ve)


def ket_qua_tom_tat_g7(kq6: Any, bien_the: str = "") -> str:
    """Dòng «Results» của Tóm tắt: ước lượng CHÍNH theo SAP, còn nhãn đối chiếu; đứng trước nó là câu tỷ lệ của kết cục
    chính (đề tài có mục tiêu mô tả) hoặc kết quả của từng nhóm (CONSORT cho tóm tắt).
    27/12/2026: G6 đã có số mà Tóm tắt vẫn là ô trống, người viết phải tự chép số. Bản sửa đầu lấy câu có khoảng tin cậy
    gặp trước tiên, mà mục Kết quả in ước lượng thô rồi mới tới mô hình chính: bài Cox và bài Poisson báo số thô ở Tóm
    tắt. Soi 55 bài thử còn thấy loạt N-of-1 chép câu tả cách tính, ngẫu nhiên Mendel chép thống kê F của biến công cụ,
    mô hình dự báo chép AUC trong mẫu, thử nghiệm giai thừa chỉ có một yếu tố. Nên máy chỉ điền khi chắc câu đó là ước
    lượng chính và đủ nghĩa; còn lại giữ ô chờ. Kết quả phụ là phần tác giả chọn thêm."""
    kq6 = kq6 or {}
    loai = (kq6.get("tom_tat_g6") or {}).get("loai_dac_thu")
    if bien_the in _BIEN_THE_TU_VIET_TOM_TAT or (loai and loai not in _DAC_THU_DU_MOT_CAU):
        return O_CHO_TOM_TAT
    uv = [d.strip() for d in kq6.get("s3") or [] if NHAN_DOI_CHIEU_G6 in d and "95%" in d and len(d) <= 420
          and _KTC_HAI_DAU.search(d) and not re.match(r"\s*(?:[|>#*-]|\[CẦN)", d)]
    cau = _cau_tu_bang_g7(kq6.get("bang_chinh")) or next((d for d in uv if NHAN_UOC_LUONG_CHINH[0] in d), "") or (
        "" if loai or kq6.get("chinh") in _KHOI_CUA_CHINH else next(iter(uv), ""))
    if not cau:
        return O_CHO_TOM_TAT
    # bài sống còn: số người có biến cố của từng nhóm, trước câu khác cũng mang hai nhóm (RMST khi nguy cơ không tỷ lệ)
    dau = "" if cau.startswith("Tỷ lệ ") else "".join(kq6.get("ty_le_chinh") or []) or "".join(
        kq6.get("hai_nhom_song_con") or []) or next(
        (d for d in kq6.get("s3") or [] if NHAN_DOI_CHIEU_G6 in d and _CAU_HAI_NHOM.match(d)), "")
    return f"{dau.replace(NHAN_DOI_CHIEU_G6, '').strip()}. {cau}" if dau else cau


def dung_mo_ta_g6(out_dir: Path, tuyen_chon: bool = False) -> Optional[list[str]]:
    """§3a KẾT QUẢ MÔ TẢ theo SAP (22/12/2026, L30): mọi phân tích vai «mo_ta» của đặc tả G6 — chuỗi phát hiện, thành phần
    của kết cục, dữ liệu thiếu, độ tin cậy công cụ… Bản thảo từng không có chỗ cho vai này nên các mục tiêu mô tả của đề
    tài cắt ngang biến mất khỏi mục Kết quả. Cùng luật kiểm như kết cục phụ; không có ⇒ None.

    27/12/2026: khối này từng đứng TRƯỚC kết cục chính, nên kết quả quan trọng nhất của bài nằm sau mười hai bảng phụ. Nay kết
    cục chính đi ngay sau đặc điểm nền; phân tích về tuyển chọn (`tuyen_chon=True`, STROBE mục 13) đứng sau Bảng 1 — đặt
    trước thì bảng của nó mang số 1 và «Bảng 1. Đặc điểm nền» thành số trùng."""
    dong = dung_ket_cuc_phu_g6(
        out_dir, vai="mo_ta", ten_loai="kết quả mô tả",
        chon=lambda pt: ve_tuyen_chon_g7(pt.get("mo_ta")) == tuyen_chon,
        tieu_de_khoi=f"*Kết quả mô tả — chép từ chỉ mục SAP G6 (`{TEP_SAP_KET_QUA_G6}`), mỗi phân tích một tóm tắt riêng*  ")
    return ([*([] if tuyen_chon else ["**§3a Kết quả mô tả theo SAP:**  "]), *dong]) if dong else None


def _khoi_ton_hai_ket_qua(ton_hai: Optional[list]) -> list[str]:
    """Mục §4b của thử nghiệm (22/11/2026 — CONSORT 2025 mục 27: mọi tác hại hoặc biến cố ngoài ý muốn ở TỪNG nhóm).
    Có phân tích tổn hại G6 (SAP §15) ⇒ chép như kết cục phụ (đã tự kiểm số, nhóm mang tên); chưa có ⇒ ô chờ nêu rõ
    điều chuẩn đòi — không im lặng bỏ mục."""
    return ["**§4b Tác hại theo nhóm — biến cố bất lợi (CONSORT 2025 mục 27):**  ",
            *(ton_hai or ["[CẦN KẾT QUẢ THẬT — số và tỷ lệ người có biến cố bất lợi, biến cố bất lợi nghiêm trọng ở "
                          "TỪNG nhóm, theo SAP §15 «Cách phân tích tổn hại»]  "]),
            ""]


def doc_tom_tat_g6_hop_le(out_dir: Path) -> dict:
    """{hop_le, ly_do, nguon, tom_tat, van_ban} — tóm tắt G6 dùng được để dựng NHÁP Kết quả (N16).

    Cùng điều kiện mà g7_quality_gate.doi_chieu_ket_qua_g6 dùng để coi kết quả G6 là của ĐÚNG dataset đã khoá (tệp ở
    một trong G7Q.TOM_TAT_G6; DATA_LOCK_manifest LOCKED_FOR_ANALYSIS + locked_at; sha256 trùng bản khoá) — trừ điều kiện
    «N có trong bản thảo» (chính bản nháp này đưa N vào) — và CHẶT hơn ở hai chỗ:
      (1) không so được sha256 với manifest ⇒ tóm tắt PHẢI tự ghi thời điểm sinh SAU locked_at (không dựa mtime);
      (2) có BẤT KỲ tóm tắt nào không đạt (dataset khác, sinh trước khoá, hỏng, n_total không phải số nguyên dương)
          ⇒ không dựng gì — tránh chép số của lượt phân tích cũ vào bản thảo.
    Nhiều tóm tắt cùng hợp lệ ⇒ chọn tệp có ước lượng (Python CLI) trước tệp chỉ có N (đường R)."""
    out_dir = Path(out_dir)
    ung_vien = [out_dir / rel for rel in G7Q.TOM_TAT_G6 if (out_dir / rel).is_file()]
    if not ung_vien:
        return {"hop_le": False, "ly_do": "chưa có G6_analysis_summary.json — chạy `run_stats_analysis.py` (G6) "
                                          "trên dữ liệu đã khoá"}
    manifest = G7Q._read_json(out_dir / "DATA_LOCK_manifest.json")
    moc_khoa = G7Q._thoi_diem(manifest.get("locked_at"))
    if manifest.get("status") != "LOCKED_FOR_ANALYSIS" or moc_khoa is None:
        return {"hop_le": False, "ly_do": "có tóm tắt G6 nhưng DATA_LOCK_manifest.json chưa ở LOCKED_FOR_ANALYSIS "
                                          "kèm locked_at — không dựng Kết quả"}
    sha_khoa = str(manifest.get("sha256") or "").strip().lower()
    dat: list[tuple[str, dict, str]] = []
    for p in ung_vien:
        ten = p.relative_to(out_dir).as_posix()
        ly_do, tt, van_ban = _tom_tat_g6_mot_tep(p, ten, sha_khoa, moc_khoa)
        if ly_do:
            return {"hop_le": False, "ly_do": ly_do}
        dat.append((ten, tt, van_ban))
    ten, tt, van_ban = next((d for d in dat if any(k in d[1] for k in _KHOA_UOC_LUONG_G6)), dat[0])
    return {"hop_le": True, "ly_do": "", "nguon": ten, "tom_tat": tt, "van_ban": van_ban}


def _bang_bien_co_hiem_g6(b: Any, tien_to: str) -> list[str]:
    """Phương pháp biến cố hiếm G6 chạy theo SAP §5 khi rào EPV chặn hồi quy (23/11/2026): số biến cố từng nhóm + KTC 95%
    chính xác Clopper–Pearson + p chính xác Fisher — chép NGUYÊN VĂN từ tóm tắt G6 (`bien_co_hiem`)."""
    if not isinstance(b, dict):
        return []
    tieu_de = f"Biến cố hiếm — {_mot_dong(b.get('ten') or '?')} (G6, `{tien_to}_table4b_bien_co_hiem.txt`)"
    if b.get("error"):
        return [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(b['error'])}]  ", ""]
    # 23/11/2026: firth_dk = Firth có điều kiện (ghép cặp); 30/11/2026: firth_bootstrap_cum = KTC bootstrap theo cụm
    if b.get("phuong_phap") in ("firth", "firth_dk", "firth_bootstrap_cum"):
        return _bang_firth_g6(b, tieu_de)
    # «95% CI» là cụm cố định bộ tự kiểm số bỏ qua (kiem_so_trich_g6) — viết «KTC 95%» sẽ bị coi là số chép sai
    dong = [f"*{tieu_de}* {NHAN_DOI_CHIEU_G6}  ", "", "| Nhóm | Biến cố/n | Tỷ lệ | 95% CI chính xác |", "|---|---|---|---|"]
    for g in b.get("nhom") or []:
        dong.append(f"| `{_mot_dong(g.get('gia_tri'))}` | {_so_g6(g.get('so_bien_co'))}/{_so_g6(g.get('n'))} | "
                    f"{_so_g6(g.get('ty_le'))} | {_ci_g6(g.get('ci_95_clopper_pearson'))} |")
    dong.append("")
    if "fisher_p_hai_phia" in b:
        dong += [f"p chính xác Fisher (hai phía) = {_p_g6(b['fisher_p_hai_phia'])}  ", ""]
    return dong


def _dong_nhom_phan_loai_g7(khoi: Any, tho: bool = False) -> list[str]:
    """Dưới bảng mô hình có biến nhóm PHÂN LOẠI từ ba mức (23/12/2026): nhóm tham chiếu của từng hàng và kiểm định
    chung cho mọi nhóm. Số từng cặp đã ở bảng; số của kiểm định chung chép nguyên văn. Không có khối ⇒ []."""
    if not isinstance(khoi, dict) or not khoi.get("cap"):
        return []
    ten = _mot_dong(khoi.get("bien", "?"))
    # 27/12/2026: câu cũ kể lại tên từng hàng của bảng ngay trên rồi in mã trần của nhóm tham chiếu
    dau = f"Mỗi hàng của `{ten}` so một nhóm với nhóm tham chiếu (`{ten}={_mot_dong(khoi.get('tham_chieu'))}`)"
    kd = khoi.get("kiem_dinh_chung") or {}
    cua = " (mô hình thô)" if tho else ""
    if kd.get("loi") or kd.get("khong_ktc") or kd.get("p") is None:
        ly_do = _trong_o(kd.get("loi") or kd.get("khong_ktc") or "G6 không ghi")
        return [f"*{dau}.* [CẦN THỐNG KÊ VIÊN — không có kiểm định chung cho mọi nhóm{cua}: {ly_do}]  ", ""]
    f = kd.get("thong_ke") == "F"
    mau = f"; bậc tự do mẫu = {_so_g6(kd['bac_tu_do_mau'])}" if kd.get("bac_tu_do_mau") is not None else ""
    return [f"*{dau}. Kiểm định chung cho mọi nhóm{cua} — {_mot_dong(kd.get('phuong_phap'))}: {'F' if f else 'χ²'} = "
            f"{_so_g6(kd.get('gia_tri'))}; bậc tự do = {_so_g6(kd.get('bac_tu_do'))}{mau}; p = {_p_g6(kd.get('p'))}.* "
            f"{NHAN_DOI_CHIEU_G6}  ", ""]


def _tu_doi_chung_g6(tt: Any) -> dict:
    """Khối `tu_doi_chung` của một tóm tắt G6 (tên gọi của người, của dòng dữ liệu, của hai loại dòng; số người, số
    dòng); thiết kế khác hoặc thiếu số đếm ⇒ {}. 24/12/2026: ca bắt chéo, mỗi người bệnh cho nhiều cửa sổ thời gian."""
    k = tt.get("tu_doi_chung") if isinstance(tt, dict) else None
    du = (isinstance(k, dict) and all(type(k.get(x)) is int for x in ("n_nguoi", "n_dong"))
          and all(str(k.get(x) or "").strip() for x in ("nguoi", "dong", "ca", "chung")))
    return k if du else {}


def _n_co_don_vi_g6(tt: dict) -> str:
    """n của một phân tích ở dòng tiêu đề: «298 người bệnh, 894 cửa sổ thời gian» khi mỗi người cho nhiều dòng dữ liệu;
    phân tích ca đầy đủ là số người đủ dữ liệu; thiết kế khác giữ con số trần."""
    tu = _tu_doi_chung_g6(tt)
    if tu:
        return f"{_so_g6(tu['n_nguoi'])} {_mot_dong(tu['nguoi'])}, {_so_g6(tu['n_dong'])} {_mot_dong(tu['dong'])}"
    # 27/12/2026: «Phân tích ca đầy đủ (không gán đa trị)… (n = 630)» đứng trên bảng của mô hình có 577 người
    mi = tt.get("multiple_imputation") if isinstance(tt.get("multiple_imputation"), dict) else {}
    du = mi.get("n_complete_case")
    return _so_g6(du if mi.get("ca_day_du") is True and type(du) is int and du > 0 else tt["n_total"])


def _so_bo_gop_g7(mh: dict) -> Any:
    """Số bộ ghép góp vào ước lượng có điều kiện: bộ còn cả ca lẫn chứng. G6 không ghi ⇒ tổng số bộ."""
    return mh["so_bo_thong_tin"] if type(mh.get("so_bo_thong_tin")) is int else mh.get("so_bo_ghep")


def _dong_bo_gop_g7(mh: dict) -> list[str]:
    """Câu cho biết ước lượng có điều kiện dựa trên bao nhiêu bộ ghép, khi có bộ bị hụt. Lọc người hay bỏ người thiếu dữ
    liệu làm nhiều bộ chỉ còn ca hoặc chỉ còn chứng, và các bộ đó không góp gì. 25/12/2026 (đọc bài ghép cặp như phản
    biện): bài ghi 257 bộ ghép trong khi ước lượng dựa trên 172 bộ."""
    tong, gop = mh.get("so_bo_ghep"), _so_bo_gop_g7(mh)
    if not (type(tong) is int and type(gop) is int and gop < tong):
        return []
    ten, dong = _mot_dong(mh.get("ten_bo") or "bộ ghép"), _mot_dong(mh.get("ten_dong") or "")
    dem = (f" ({_so_g6(mh['n_thong_tin'])}/{_so_g6(mh['n'])} {dong or 'người'})"
           if all(type(mh.get(k)) is int for k in ("n_thong_tin", "n")) else "")
    return [f"Ước lượng có điều kiện chỉ dựa trên {_so_g6(gop)}/{_so_g6(tong)} {ten} còn đủ {dong + ' ' if dong else ''}ca và "
            f"chứng{dem}; {ten} đã hụt một bên thì không góp vào ước lượng. {NHAN_DOI_CHIEU_G6}  ", ""]


def _dong_or_tho_dk_g6(mh: dict, phat: bool = False) -> list[str]:
    """Bảng OR thô CÓ ĐIỀU KIỆN (mô hình chỉ có phơi nhiễm) của bài ghép cặp cá thể: dòng nghiêng làm tên bảng (bản sạch
    lấy tên từ dòng ngay trên bảng), rồi các hàng. `phat`: mô hình phạt Firth của biến cố hiếm. 24/12/2026: câu cũ in cả
    nhãn từ điển của mã bộ ghép, và bảng mang tên «Kết cục chính» vì không có dòng tên."""
    bo_gop = _dong_bo_gop_g7(mh)
    if mh.get("crude_loi"):
        return [*bo_gop,
                f"OR thô có điều kiện: [CẦN THỐNG KÊ VIÊN — G6 không tính được: {_trong_o(mh['crude_loi'])}]  ", ""]
    ds = [r for r in mh.get("crude") or [] if isinstance(r, dict)]
    if not ds:
        return bo_gop
    ten = _mot_dong(mh.get("ten_bo") or "")
    dong = [*bo_gop, f"*OR thô có điều kiện theo {'từng ' + ten if ten else 'bộ ghép'}, chỉ phơi nhiễm "
            f"({_so_g6(_so_bo_gop_g7(mh))} {ten or 'bộ ghép'}{', phạt Firth' if phat else ''})* "
            f"{NHAN_DOI_CHIEU_G6}  ", "", "| Biến | OR thô có điều kiện | 95% CI | p |", "|---|---|---|---|"]
    for r in ds:
        b, ci = _mot_dong(r.get("variable", "?")), r.get("CI_95")
        if r.get("khong_hoi_tu") or "OR_adj" not in r:
            dong.append(f"| `{b}` | [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ] | — | — |")
            continue
        o_ci = ("[CẦN THỐNG KÊ VIÊN — G6 không tìm được cận KTC hồ sơ]"
                if isinstance(ci, (list, tuple)) and None in ci else _ci_g6(ci))
        dong.append(f"| `{b}` | {_so_g6(r['OR_adj'])} | {o_ci} | {_p_g6(r.get('p'))} |")
    return [*dong, "", *_dong_nhom_phan_loai_g7(mh.get("nhom_phan_loai_tho"), tho=True)]


def _bang_firth_g6(b: dict, tieu_de: str) -> list[str]:
    """Biến cố hiếm theo Firth (23/11/2026): OR hợp lý phạt + KTC hợp lý phạt hồ sơ + p tỷ số hợp lý phạt của G6 —
    chép NGUYÊN VĂN. Cận KTC hồ sơ G6 không tìm được (None) ⇒ ô [CẦN THỐNG KÊ VIÊN], không in số."""
    boot = b.get("phuong_phap") == "firth_bootstrap_cum"  # 30/11/2026: KTC bootstrap theo cụm, p bootstrap
    bs = b.get("bootstrap") or {}
    cum = (f", {_so_g6(b.get('so_cum'))} cụm «{_mot_dong(b.get('cot_cum'))}», {_so_g6(bs.get('dung'))}/"
           f"{_so_g6(bs.get('so_lap'))} lần lặp bootstrap dùng được" if boot else "")
    dong = [f"*{tieu_de} — n = {_so_g6(b.get('n'))}, số biến cố = {_so_g6(b.get('so_bien_co'))}{cum}* "
            f"{NHAN_DOI_CHIEU_G6}  ", "",
            ("| Biến | OR (Firth) | 95% CI bootstrap theo cụm | p bootstrap |" if boot
             else "| Biến | OR (Firth) | 95% CI hợp lý phạt hồ sơ | p tỷ số hợp lý phạt |"), "|---|---|---|---|"]
    for r in b.get("results") or []:
        ci = r.get("CI_95")
        o_ci = (_ci_g6(ci) if isinstance(ci, (list, tuple)) and None not in ci
                else f"[CẦN THỐNG KÊ VIÊN — G6 không tìm được cận KTC{'' if boot else ' hồ sơ'}]")
        dong.append(f"| `{_mot_dong(r.get('variable', '?'))}` | {_so_g6(r.get('OR_adj'))} | {o_ci} | {_p_g6(r.get('p'))} |")
    return dong + [""] + _dong_nhom_phan_loai_g7(b.get("nhom_phan_loai")) + _dong_or_tho_dk_g6(b, phat=True)


def _khoi_po_tung_phan_g7(pp: Any, N: str) -> list[str]:
    """07/12/2026 — Brant bác bỏ và SAP (mục giả định) định trước tỷ lệ odds từng phần ⇒ G6 chạy mô hình từng phần
    (`ordinal.po_tung_phan`); bản thảo phải báo ĐÚNG mô hình đó (OR theo từng ngưỡng của biến được thả), không chỉ OR
    chung của mô hình tỷ lệ odds đã bị bác bỏ. Lỗi G6 ⇒ ô [CẦN THỐNG KÊ VIÊN]; «không cần» (Brant giữ) ⇒ không in."""
    if not isinstance(pp, dict) or pp.get("khong_can"):
        return []
    if pp.get("error"):
        return [f"Tỷ lệ odds từng phần (cách xử lý vi phạm Brant theo SAP): [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: "
                f"{_trong_o(pp['error'])}]  ", ""]
    if pp.get("khong_hoi_tu"):
        return ["Tỷ lệ odds từng phần: [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ, không dùng số này]  ", ""]
    tha = ", ".join(f"`{_mot_dong(v)}`" for v in pp.get("bien_tha") or [])
    dong = [f"*Giả định tỷ lệ odds bị bác bỏ (Brant) ⇒ theo SAP dùng mô hình tỷ lệ odds từng phần — biến có hệ số riêng "
            f"theo ngưỡng: {tha}; n = {_so_g6(pp.get('n'))}* {N}  ", "",
            "| Biến | Ngưỡng | OR | 95% CI | p |", "|---|---|---|---|---|"]
    for r in pp.get("results") or []:
        if not isinstance(r, dict):
            continue
        ten = _mot_dong(r.get("variable", "?"))
        if r.get("ty_le_odds_chung"):
            dong.append(f"| `{ten}` | chung | {_so_g6(r.get('OR'))} | {_ci_g6(r.get('CI_95'))} | {_p_g6(r.get('p'))} |")
            continue
        for t in r.get("theo_nguong") or []:
            dong.append(f"| `{ten}` | {_mot_dong(t.get('nguong'))} | {_so_g6(t.get('OR'))} | {_ci_g6(t.get('CI_95'))} | "
                        f"{_p_g6(t.get('p'))} |")
    return dong + [""]


def _khoi_or_tung_nguong_g7(k: Any, N: str) -> list[str]:
    """26/12/2026 — SAP §5 đòi LUÔN trình bày tỷ số chênh của phơi nhiễm theo từng ngưỡng, không phụ thuộc Brant (khối
    `ordinal.or_tung_nguong`). Bảng không có giá trị p: kiểm định chính vẫn là tỷ số chênh chung. Các ngưỡng khác nhau rõ ⇒
    nói rõ tỷ số chênh chung chỉ là trung bình qua các ngưỡng (Long 2025, PMID 40997285). Chỉ CHÉP số của G6."""
    if not isinstance(k, dict):
        return []
    if k.get("error") or not k.get("results"):
        return [f"Tỷ số chênh theo từng ngưỡng (kế hoạch phân tích đòi luôn trình bày): [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: "
                f"{_trong_o(k.get('error') or 'không có kết quả')}]  ", ""]
    import mo_hinh_po_tung_phan as PPO  # noqa: PLC0415

    kt = k.get("ktc") or {}
    lap = f", {_so_g6(kt['dung'])}/{_so_g6(kt['so_lap'])} lần lặp dùng được" if kt.get("so_lap") else ""
    dong = [f"*Tỷ số chênh của phơi nhiễm theo từng ngưỡng của kết cục: luôn báo cáo theo kế hoạch phân tích, không phụ "
            f"thuộc kiểm định Brant; 95% CI: {_mot_dong(kt.get('ten') or '?')}{lap}; n = {_so_g6(k.get('n'))}* {N}  ", "",
            "| Biến | Ngưỡng | OR | 95% CI |", "|---|---|---|---|"]
    for r in k["results"]:
        dong += [f"| `{_mot_dong(r.get('variable', '?'))}` | {_mot_dong(t.get('nguong'))} | {_so_g6(t.get('OR'))} | "
                 f"{_ci_g6(t.get('CI_95')) if t.get('CI_95') or not kt.get('khong_bao_ktc') else 'không báo'} |"
                 for t in r.get("theo_nguong") or []]
    if kt.get("khong_bao_ktc"):
        dong += ["", f"Khoảng tin cậy theo ngưỡng không báo: {_mot_dong(kt['khong_bao_ktc'])} {N}  "]
    p = "; ".join(_p_g6((r.get("wald_bang_nhau") or {}).get("p")) for r in k["results"])
    cau = ("Các tỷ số chênh theo ngưỡng khác nhau rõ (kiểm định mọi ngưỡng bằng nhau: p = {p}), nên kết quả được đọc theo "
           "từng ngưỡng; tỷ số chênh chung ở bảng trên chỉ là giá trị trung bình qua các ngưỡng"
           if PPO.khac_nhau_theo_nguong(k) else
           "Không thấy các tỷ số chênh theo ngưỡng khác nhau rõ (kiểm định mọi ngưỡng bằng nhau: p = {p})")
    return dong + ["", cau.format(p=p) + f". Kiểm định của phân tích chính là tỷ số chênh chung, không đổi theo kết quả này "
                   f"{N}  ", *_dong_canh_bao_g6(k.get("canh_bao")), ""]


def _dong_brant_g7(br: dict, tung_nguong: Any, N: str) -> list[str]:
    """Giá trị p của kiểm định Brant khi SAP đã định cách làm: luôn trình bày tỷ số chênh theo từng ngưỡng, kiểm định chính
    không đổi (`ordinal.or_tung_nguong`). 27/12/2026: một bài dựng thử có Brant p < 0,05 mà bản thảo không in, chỉ để ô
    hỏi thống kê viên; kiểm định giả định bị bác bỏ mà không báo là báo cáo chọn lọc. SAP không định ⇒ rỗng, giữ ô hỏi."""
    p = (br.get("tong") or {}).get("p") if isinstance(br.get("tong"), dict) else None
    if not isinstance(tung_nguong, dict) or tung_nguong.get("error") or not tung_nguong.get("results") or not _la_so(p):
        return []
    cum = ("; kiểm định này coi các quan sát là độc lập, nên với dữ liệu gom cụm giá trị p có thể nhỏ hơn thực tế"
           if br.get("canh_bao") else "")
    return [f"Kiểm định Brant của giả định tỷ lệ odds, toàn mô hình: p = {_p_g6(p)}{cum}. Tỷ số chênh theo từng ngưỡng của "
            f"kết cục trình bày ngay dưới đây {N}  ", ""]


def _khoi_xu_ly_ph_g7(xl: Any, N: str, cot: Any = "") -> list[str]:
    """07/12/2026 — Schoenfeld bác bỏ nguy cơ tỷ lệ của biến nhóm và SAP định trước cách xử lý ⇒ G6 chạy Cox hệ số theo
    log t + RMST (`survival.xu_ly_ph`); bản thảo phải báo HR THEO THỜI ĐIỂM và hiệu RMST, không chỉ một HR chung của mô
    hình đã vi phạm giả định. Lỗi G6 ⇒ ô [CẦN THỐNG KÊ VIÊN]; «không cần» ⇒ không in. Chỉ CHÉP số (`_so_g6`).

    27/12/2026: đề tài chạy trọn vòng đầu tiên có giả định bị bác bỏ in «RMST tới τ = 12,0 (mặc định: min theo nhóm của
    thời gian theo dõi lớn nhất (quy tắc survRM2)…): hiệu 1 − 0 = 0,94», mốc «2.65 (0,25)» và không nói p của phép kiểm.
    Nay nêu p, RMST của từng nhóm, tên nhóm và đơn vị của cột thời gian `cot`."""
    if not isinstance(xl, dict) or xl.get("khong_can"):
        return []
    if xl.get("error"):
        return [f"Xử lý vi phạm nguy cơ tỷ lệ (theo SAP): [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(xl['error'])}]  ",
                ""]
    dv = f" (đơn vị của `{_mot_dong(cot, 60)}`)" if cot else ""
    p = xl.get("schoenfeld_p_nhom")
    kiem = _mot_dong(xl.get("mo_hinh", "?")) + (f", p = {_p_g6(p)}" if _la_so(p) else "")
    dong = [f"Giả định nguy cơ tỷ lệ của biến nhóm bị bác bỏ (phần dư Schoenfeld, mô hình {kiem}), nên theo SAP trình "
            f"bày thêm HR tại từng thời điểm và RMST {N}  ", ""]
    tt = xl.get("tt") if isinstance(xl.get("tt"), dict) else {}
    if tt.get("error") or tt.get("khong_hoi_tu"):
        dong += [f"Cox hệ số theo log t: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: "
                 f"{_trong_o(tt.get('error') or tt.get('ly_do') or 'không hội tụ')}]  ", ""]
    elif tt:
        g = tt.get("tuong_tac_log_t") or {}
        moc = [h for h in tt.get("HR_theo_thoi_diem") or [] if isinstance(h, dict)]
        le = 0 if all(_la_so(h.get("t")) and float(h["t"]).is_integer() for h in moc) else 2
        dong += [f"Mô hình Cox có hệ số của `{_mot_dong(tt.get('bien_nhom', '?'))}` thay đổi theo log thời gian: "
                 f"γ = {_so_g6(g.get('he_so'))}, p = {_p_g6(g.get('p'))} {N}  ", "",
                 f"*HR theo từng thời điểm* {N}  ", "",
                 f"| Thời điểm{dv} | Phần biến cố đã xảy ra | HR | 95% CI |", "|---|---|---|---|"]
        dong += [f"| {_le_g6(h.get('t'), le)} | {_le_g6(h.get('phan_vi'), 'n')} | {_so_g6(h.get('HR'))} | "
                 f"{_ci_g6(h.get('CI_95'))} |" for h in moc] + [""]
    rm = xl.get("rmst") if isinstance(xl.get("rmst"), dict) else {}
    if rm.get("error"):
        dong += [f"RMST: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(rm['error'])}]  ", ""]
    elif isinstance(rm.get("hieu"), dict):
        h, ts, tau = rm["hieu"], rm.get("ty_so") or {}, rm.get("tau")
        nhom = [(_mot_dong(g), v) for g, v in (rm.get("nhom") or {}).items() if isinstance(v, dict)]
        tung = "; ".join(f"nhóm `{g}`: {_le_g6(v.get('rmst'), 2)}{dv}" for g, v in nhom)
        so = f"nhóm `{nhom[-1][0]}` trừ nhóm `{nhom[0][0]}`" if len(nhom) == 2 else _mot_dong(rm.get("so_sanh", ""))
        moc = ("mốc định trước trong SAP" if str(rm.get("nguon_tau") or "").startswith("đặc tả") else
               "mốc dài nhất mà cả hai nhóm còn người được theo dõi")
        tau = _le_g6(tau, 0 if _la_so(tau) and float(tau).is_integer() else 2)
        dong += [f"RMST tới mốc {tau}{dv} ({moc}; chưa hiệu chỉnh hiệp biến){f' — {tung}' if tung else ''}; hiệu số "
                 f"{so} = {_le_g6(h.get('uoc_luong'), 2)}{dv} (95% CI {_ci_le_g6(h.get('CI_95'), 2)}; p = "
                 f"{_p_g6(h.get('p'))}); tỷ số = {_so_g6(ts.get('uoc_luong'))} (95% CI {_ci_g6(ts.get('CI_95'))}) "
                 f"{N}  ", ""]
    return dong


def _ghi_chu_bang_mo_hinh_g6(kq: list) -> list[str]:
    """Chú thích dưới bảng mô hình (23/12/2026, quy tắc cụm «ở mọi số cụm»): vì sao không báo khoảng tin cậy; hàng nào
    chỉ được mô tả vì có ít cụm hoặc một cụm quá lớn."""
    ra = []
    if ly := next((r["khong_ktc"] for r in kq if r.get("khong_ktc")), None):
        ra.append(f"*Không báo khoảng tin cậy và p: {_loi_van(ly)}.* {NHAN_DOI_CHIEU_G6}  ")
    theo_ly: dict[str, list[str]] = {}
    for r in kq:
        if r.get("chi_mo_ta"):
            theo_ly.setdefault(str(r["chi_mo_ta"]), []).append(f"«`{_mot_dong(r.get('variable', '?'))}`»")
    ra += [f"*Hàng {', '.join(ds)}: chỉ mô tả, không diễn giải khoảng tin cậy ({_loi_van(ly)}).* "
           f"{NHAN_DOI_CHIEU_G6}  " for ly, ds in theo_ly.items()]
    return [*ra, ""] if ra else []


def _khong_hiep_bien_g6(tt: Any) -> bool:
    """Lượt G6 khai danh sách hiệp biến RỖNG và không ghép ⇒ mô hình chỉ có biến nhóm, ước lượng của nó CHƯA hiệu chỉnh.
    24/12/2026: phân tích «So sánh thô hai nhóm» từng in thành «Mô hình đa biến… RR hiệu chỉnh». Tóm tắt không khai
    danh sách ⇒ False (không đoán)."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt, dict) else None
    return (isinstance(dt, dict) and dt.get("covariates") == [] and not dt.get("bo_ghep") and not dt.get("bien_ghep"))


def so_sanh_hai_nhom_g7(tt: Any) -> bool:
    """Hệ số của biến nhóm là chênh lệch giữa hai nhóm người (biến hai mức, hoặc biến khai là phân loại), không phải độ
    dốc theo một biến định lượng. Tóm tắt không khai ⇒ False (không đoán)."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt, dict) and isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    return not dt.get("don_vi_phoi_nhiem") and (dt.get("so_muc_nhom") == 2 or dt.get("kieu_nhom") == "phan_loai")


def ten_he_so_g7(tt: Any, hieu_chinh: Optional[bool] = None) -> str:
    """Tên của hệ số β đứng một mình trong câu văn (27/12/2026: Tóm tắt của thử nghiệm so hai nhóm báo «β = −7,56», người
    đọc lâm sàng không biết đó là chênh lệch huyết áp trung bình; CONSORT 2025 mục 26 đòi nêu cỡ hiệu ứng). So hai nhóm ⇒
    «hiệu số trung bình», biến định lượng ⇒ «hệ số hồi quy (β)». `hieu_chinh` None ⇒ đọc từ tóm tắt."""
    co = not _khong_hiep_bien_g6(tt) if hieu_chinh is None else hieu_chinh
    return ("hiệu số trung bình" if so_sanh_hai_nhom_g7(tt) else "hệ số hồi quy (β)") + (" hiệu chỉnh" if co else "")


def _cap_hai_nhom_g7(tt: Any) -> Optional[tuple[str, str]]:
    """(mã nhóm được so, mã nhóm chuẩn) khi phân tích sống còn so đúng hai nhóm người; bộ máy luôn lấy mã lớn so với mã
    nhỏ (`run_stats_analysis`, `cox_vi_pham_ph`). Không chắc là hai nhóm ⇒ None."""
    km = tt.get("kaplan_meier") if isinstance(tt, dict) else None
    nhom = list(km["groups"]) if isinstance(km, dict) and isinstance(km.get("groups"), dict) else []
    return (_mot_dong(nhom[-1]), _mot_dong(nhom[0])) if len(nhom) == 2 and so_sanh_hai_nhom_g7(tt) else None


def _tom_tat_phan_tich_g7(out_dir: Path, cm: Any, ma: Any) -> dict:
    """Tóm tắt G6 của phân tích mã `ma` trong chỉ mục `cm`; không có ⇒ {}."""
    gate = next((str(x.get("gate") or "") for x in (cm.get("phan_tich") or [] if isinstance(cm, dict) else [])
                 if isinstance(x, dict) and str(x.get("id")) == str(ma)), "")
    return _doc_json_g7(Path(out_dir) / f"{gate}_analysis_summary.json") if gate else {}


def _cum_hieu_chinh_g7(tieu_de: str, cot: str, mh: dict) -> str:
    """«, OR hiệu chỉnh theo các biến trong bảng» đứng sau tên mô hình trong tên bảng. 27/12/2026: chỉ bảng Poisson nói
    các ước lượng hiệu chỉnh cho nhau; bảng logistic, tuyến tính và bảng sau gán đa trị chỉ ghi tên mô hình, nên người
    đọc không biết ước lượng đã hiệu chỉnh theo những biến nào, và STROBE 2007 mục 16a bị chỉ sang một hình ở phần bổ
    sung. Cột chưa hiệu chỉnh, tên bảng đã nói, hoặc bảng chỉ có các mức của một biến ⇒ rỗng."""
    nhom = str((mh.get("nhom_phan_loai") or {}).get("bien") or "")
    bien = {nhom if nhom and v.startswith(f"{nhom}_") else v for r in mh.get("results") or [] if isinstance(r, dict)
            for v in [str(r.get("variable") or "")]} - {"", "const"}
    da_noi = re.search(r"hiệu chỉnh theo các biến trong bảng|chưa hiệu chỉnh", tieu_de)
    if da_noi or len(bien) < 2 or not (cot == "β" or cot.endswith(" hiệu chỉnh")):
        return ""
    return f", {'hệ số hiệu chỉnh' if cot == 'β' else cot} theo các biến trong bảng"


def _bang_mo_hinh_g6(tieu_de: str, mh: Any, chua_hieu_chinh: bool = False) -> list[str]:
    """Bảng Markdown cho MỘT mô hình của G6 ({model, n, results:[{variable, OR_adj|beta, CI_95, p}]}). Mục G6 gắn cờ
    không hội tụ (số đã bị G6 gỡ khỏi khoá chính) ⇒ ô [CẦN THỐNG KÊ VIÊN], không in số «không tin cậy». Cảnh báo G6
    của chính mô hình (`warning` kể cả khi CÓ results, `epv_warning`, danh sách `canh_bao` — vd ít cụm ⇒ SE sandwich
    thiên thấp) ⇒ mỗi cảnh báo một ô [CẦN THỐNG KÊ VIÊN] ngay dưới bảng (thẩm định PR #261). `chua_hieu_chinh`: mô
    hình chỉ có biến nhóm ⇒ cột ghi OR/PR, không ghi «hiệu chỉnh»."""
    if not isinstance(mh, dict):
        return []
    if mh.get("error"):
        return [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(mh['error'])}]  ", ""]
    kq = [r for r in (mh.get("results") or []) if isinstance(r, dict)]
    if mh.get("thay_the_theo_sap") and not kq:  # 23/11/2026: rào EPV chặn ⇒ G6 chạy phương pháp biến cố hiếm SAP §5
        # không ghi «§5» trong câu: bộ tự kiểm số (kiem_so_trich_g6) coi mọi chữ số là số chép từ G6. 25/12/2026: câu cũ nói
        # «không chạy hồi quy» ngay trên một bảng hồi quy có phạt, và nêu «Peduzzi 1996» không có trong danh mục tài liệu
        it, so_bien = mh.get("so_bien_co"), mh.get("so_tham_so")
        # 27/12/2026: `so_tham_so` đếm cả từng mức của biến phân loại; viết «12 biến» cho mô hình bảy biến là sai
        vi = (f"nhóm ít hơn của kết cục có {_so_g6(it)} {_mot_dong(mh.get('ten_dong') or 'người')} cho {_so_g6(so_bien)} tham số "
              f"của mô hình, dưới 10 cho mỗi tham số" if type(it) is int and type(so_bien) is int
              else _trong_o(mh.get("warning") or "số biến cố quá ít so với số biến của mô hình"))
        return [f"{tieu_de}: {vi}; theo kế hoạch phân tích, mô hình này được thay bằng phương pháp dành cho biến cố hiếm (bảng "
                "ngay dưới).  ", ""]
    if mh.get("warning") and not kq:
        return [f"{tieu_de}: [CẦN THỐNG KÊ VIÊN — G6 không chạy mô hình: {_trong_o(mh['warning'])}]  ", ""]
    if not kq:
        return []
    co_or = any("OR_adj" in r or "OR_adj" in (r.get("so_tho_khong_tin_cay") or {}) for r in kq)
    co_pr = any("PR_adj" in r or "PR_adj" in (r.get("so_tho_khong_tin_cay") or {}) for r in kq)  # Poisson robust
    co_hr = any("HR" in r or "HR" in (r.get("so_tho_khong_tin_cay") or {}) for r in kq)  # Cox gán đa trị (24/12/2026)
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    khoa, cot = (("OR_adj", "OR hiệu chỉnh") if co_or else ("PR_adj", f"{ten_ty_so(mh)} hiệu chỉnh") if co_pr
                 else ("HR", "HR hiệu chỉnh") if co_hr else ("beta", "β"))
    if chua_hieu_chinh:
        cot = cot.removesuffix(" hiệu chỉnh")
    n = mh.get("n", mh.get("n_total"))
    dv = f" {_mot_dong(mh['ten_dong'])}" if mh.get("ten_dong") else ""  # ca bắt chéo: n của mô hình là số cửa sổ
    hc = _cum_hieu_chinh_g7(tieu_de, cot, mh)
    dong = [f"*{tieu_de} — mô hình `{_mot_dong(mh.get('model', '?'))}`{hc}, n = {_so_g6(n)}{dv}* {NHAN_DOI_CHIEU_G6}  ", "",
            f"| Biến | {cot} | 95% CI | p |", "|---|---|---|---|"]
    for r in kq:
        ten = _mot_dong(r.get("variable", "?"))
        if r.get("khong_hoi_tu") or khoa not in r:
            dong.append(f"| `{ten}` | [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ, không dùng số này] | — | — |")
            continue
        dong.append(f"| `{ten}` | {_so_g6(r[khoa])} | " + ("không báo | không báo |" if r.get("khong_ktc") else
                                                           f"{_ci_g6(r.get('CI_95'))} | {_p_g6(r.get('p'))} |"))
    dong.append("")
    dong += _ghi_chu_bang_mo_hinh_g6(kq) + _dong_nhom_phan_loai_g7(mh.get("nhom_phan_loai"))
    if mh.get("khong_hoi_tu"):
        ly_do = _trong_o("; ".join(map(str, mh.get("ly_do") or [])))
        dong += [f"[CẦN THỐNG KÊ VIÊN — G6: mô hình không hội tụ ({ly_do})]  ", ""]
    if mh.get("model") == "logistic_dk":  # 23/11/2026: OR thô CÓ ĐIỀU KIỆN theo bộ ghép (chỉ phơi nhiễm), cùng tập ca
        dong += _dong_or_tho_dk_g6(mh)
    canh_bao = _dong_canh_bao_g6(mh.get("warning"), mh.get("epv_warning"), mh.get("canh_bao"))
    if canh_bao:
        dong += canh_bao + [""]
    return dong


def _khoi_cum_g6(cu: dict, g0: str, g1: str, nhi_phan: bool, la_chinh: bool = True,
                 vai_phu: bool = False) -> list[str]:
    """Ước lượng thô hiệu chỉnh cụm của G6 (`primary_outcome.cum` — SE sandwich theo cụm, N7) chép NGUYÊN VĂN làm
    dòng CHÍNH của thiết kế cụm — trừ khi SAP chốt mô hình hồi quy theo cụm làm phân tích chính (`la_chinh=False`,
    23/11/2026): khi đó dòng này mang nhãn ước lượng thô có hiệu chỉnh cụm. Chiều đúng như G6 tính (`_so_sanh_hai_nhom_cum`: biến nhóm = 1 ở `g1`): OR = `g1` so
    với `g0`, RD/MD = `g1` − `g0`. Không hội tụ / lỗi / ghi chú ⇒ ô [CẦN THỐNG KÊ VIÊN]; `canh_bao` ⇒ ô cảnh báo."""
    N = NHAN_DOI_CHIEU_G6
    cot = _mot_dong(cu.get("cot", "?"))
    if cu.get("error"):
        return [f"[CẦN THỐNG KÊ VIÊN — G6 KHÔNG hiệu chỉnh cụm «{cot}» được ({_trong_o(cu['error'])}); thiết kế gom "
                "cụm cần ước lượng hiệu chỉnh cụm làm kết quả chính — chưa có thì chưa báo cáo được kết cục chính]  "]
    # 23/11/2026: SAP chốt mô hình hồi quy có sai số chuẩn theo cụm làm phân tích chính (`la_chinh=False`) ⇒ so sánh hai
    # nhóm hiệu chỉnh cụm này là ước lượng THÔ, không mang nhãn «CHÍNH» (trước đây nhãn đặt sai chỗ so với SAP)
    nhan = ("Ước lượng thô có hiệu chỉnh cụm (chưa hiệu chỉnh hiệp biến)" if not la_chinh else
            "Ước lượng theo thiết kế cụm" if vai_phu else "Ước lượng CHÍNH theo thiết kế cụm")
    dong = [f"{nhan} — G6 hiệu chỉnh cụm «{cot}» (SE sandwich theo cụm; "
            f"{_so_g6(cu.get('so_cum'))} cụm; n phân tích = {_so_g6(cu.get('n'))}) {N}  "]
    if cu.get("loai_thieu_ma_cum"):
        dong.append(f"G6 loại {_so_g6(cu['loai_thieu_ma_cum'])} hàng thiếu mã cụm {N}  ")
    co_so = False

    def kc_p(ci, p) -> str:  # 23/12/2026: ít hơn hai cụm có mã ⇒ G6 chỉ báo ước lượng điểm
        return f"(95% CI {_ci_g6(ci)}), p = {_p_g6(p)}" if ci else "(không báo KTC, p)"

    if cu.get("khong_ktc"):
        dong.append(f"G6 {_trong_o(cu['khong_ktc'])} {N}  ")
    if nhi_phan:
        if cu.get("khong_hoi_tu"):
            dong.append("OR hiệu chỉnh cụm: [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ, không dùng số này]  ")
        elif "or_cum" in cu:
            co_so = True
            dong.append(f"Hiệu chỉnh cụm (nhóm `{g1}` so với `{g0}`): OR = {_so_g6(cu['or_cum'])} "
                        f"{kc_p(cu.get('ci_95_cum'), cu.get('p_cum'))} {N}  ")
        if cu.get("ghi_chu"):
            dong.append(f"[CẦN THỐNG KÊ VIÊN — G6 ghi chú hiệu chỉnh cụm: {_nguyen_van_trong_o(cu['ghi_chu'])}]  ")
        if "risk_diff_cum" in cu:
            co_so = True
            dong.append(f"Hiệu chỉnh cụm (`{g1}` − `{g0}`): RD = {_so_g6(cu['risk_diff_cum'])} "
                        f"{kc_p(cu.get('risk_diff_ci_95_cum'), cu.get('p_rd_cum'))} {N}  ")
    elif "md_cum" in cu:
        co_so = True
        dong.append(f"Hiệu chỉnh cụm (`{g1}` − `{g0}`): MD = {_so_g6(cu['md_cum'])} "
                    f"{kc_p(cu.get('md_ci_95_cum'), cu.get('p_cum'))} {N}  ")
    if not co_so:
        dong.append("[CẦN THỐNG KÊ VIÊN — tóm tắt G6 không mang ước lượng hiệu chỉnh cụm dùng được; chưa có ước "
                    "lượng chính của thiết kế cụm]  ")
    return dong + _dong_canh_bao_g6(cu.get("canh_bao"))


#: tên phép kiểm so hai nhóm của G6 (`_compare_categorical`, `_compare_continuous`) ⇒ tên đầy đủ trong bản thảo. Kết cục
#: nhị phân × hai nhóm là bảng 2×2: scipy hiệu chỉnh liên tục Yates theo mặc định, người đọc phải biết điều đó
TEN_PHEP_KIEM = {"Chi-square": "kiểm định χ² có hiệu chỉnh liên tục Yates", "Fisher exact": "phép kiểm chính xác Fisher",
                 "Welch's t-test": "kiểm định t Welch", "Mann-Whitney": "kiểm định Mann–Whitney"}


def _ktc_va_p_khac_cach(po: dict) -> list[str]:
    """24/12/2026: OR thô tính KTC theo Wald, còn p theo χ² Yates hoặc Fisher ⇒ hai cách có thể nằm khác phía ở sát ngưỡng
    (OR 1,49, KTC 1,00–2,22 mà p = 0,06). Khi đó nói rõ vì sao, không để người đọc tưởng số bị chép sai."""
    lien_tuc = po.get("test") == "Mann-Whitney"  # hiệu số trung bình: KTC Welch, p Mann–Whitney
    ci, p = po.get("md_crude_ci_95" if lien_tuc else "ci_95"), po.get("p_value")
    if not (("md_crude" if lien_tuc else "or_crude") in po and isinstance(ci, (list, tuple)) and len(ci) == 2
            and all(map(_la_so, ci)) and _la_so(p)):
        return []
    moc = 0 if lien_tuc else 1
    if (ci[0] > moc or ci[1] < moc) == (p < 0.05):
        return []
    return [f"Khoảng tin cậy (phương pháp {'Welch' if lien_tuc else 'Wald'}) và giá trị p ở trên tính theo hai cách khác "
            "nhau nên có thể không cùng phía "
            "khi kết quả nằm sát ngưỡng; diễn giải theo ước lượng và khoảng tin cậy.  "]


def _khoi_ket_cuc_chinh_g6(po: dict, mo_hinh_cum_chinh: bool = False, rd_chinh: bool = False,
                           nhan_chinh: str = "phân tích chính theo SAP", vai_phu: bool = False) -> list[str]:
    """Kết cục chính (compare_primary_outcome của G6): nhị phân ⇒ biến cố/n, OR thô, RD thô; liên tục ⇒ trung bình (SD),
    MD thô, ước lượng của phép kiểm; p + tên phép kiểm.

    Chiều GHIM theo cách G6 tính: OR thô = `g1` so với `g0`, RD = p(`g1`) − p(`g0`), MD thô = `g1` − `g0`; còn chuỗi
    ước lượng của phép kiểm (`effect`, `_compare_continuous(s0, s1)`) tính `g0` − `g1` — NGƯỢC chiều MD thô, nên dòng
    đó mang nhãn chiều riêng (không để hai dấu trái nhau đứng cạnh mà không giải thích).

    Có cụm (`po.cum`, SỬA 15/11/2026 theo thẩm định PR #261): ước lượng hiệu chỉnh cụm chép làm dòng CHÍNH; OR/RD/MD
    thô và p của Chi-square/t-test giả định quan sát ĐỘC LẬP (G6 dán nhãn như vậy ở Bảng 2) ⇒ mỗi dòng mang nhãn
    «giả định quan sát ĐỘC LẬP» và đứng sau một ô [CẦN THỐNG KÊ VIÊN] nói rõ đây KHÔNG phải ước lượng chính."""
    N = NHAN_DOI_CHIEU_G6
    if po.get("error"):
        return [f"Kết cục chính: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(po['error'])}]  "]
    if po.get("skipped"):
        # 23/11/2026: G6 chủ ý KHÔNG so sánh thô hai nhóm (phơi nhiễm liên tục/nhiều mức — ước lượng nằm ở mô hình) ⇒
        # chép lý do G6 ghi; trước đây khối này in «Nhóm `?`: n = [CẦN…]» như thể thiếu số
        return [f"So sánh thô hai nhóm không áp dụng (G6): {_loi_van(po.get('reason') or 'G6 không ghi lý do')} "
                f"{N}  "]
    g0, g1 = [_mot_dong(g) for g in (list(po.get("groups") or []) + ["?", "?"])[:2]]
    a = po.get("group_0") if isinstance(po.get("group_0"), dict) else {}
    b = po.get("group_1") if isinstance(po.get("group_1"), dict) else {}
    nhi_phan = po.get("outcome_type") == "binary"
    cu = po.get("cum") if isinstance(po.get("cum"), dict) else None
    dong: list[str] = []
    pn = po.get("phoi_nhiem_theo_benh") if isinstance(po.get("phoi_nhiem_theo_benh"), dict) else {}
    if nhi_phan and isinstance(pn.get("nhom"), dict) and pn["nhom"]:
        # 24/12/2026 (STROBE mục 15, bản bệnh–chứng): số người phơi nhiễm ở nhóm ca và nhóm chứng. Tỷ lệ «ca» trong từng
        # nhóm phơi nhiễm là do cách chọn mẫu ấn định, không phải kết quả
        chu = "có phơi nhiễm" if str(pn.get("muc")) == "1" else f"có phơi nhiễm ở mức `{_mot_dong(pn.get('muc'))}`"
        # ca bắt chéo: hai cột là hai loại cửa sổ của cùng những người bệnh, không phải hai nhóm người
        loai = "" if isinstance(po.get("tu_doi_chung"), dict) else "nhóm "
        cau = "; ".join(f"{loai}{_mot_dong(ten)}: {_so_g6(x.get('events'))}/{_so_g6(x.get('n'))} "
                        f"({_so_g6(x.get('pct'))}%) {chu}" for ten, x in pn["nhom"].items())
        dong.append(f"{CTB.hoa_dau(cau)} {N}  ")
    elif nhi_phan:
        dong.append(f"Nhóm `{g0}`: {_so_g6(a.get('events'))}/{_so_g6(a.get('n'))} ({_so_g6(a.get('pct'))}%); "
                    f"nhóm `{g1}`: {_so_g6(b.get('events'))}/{_so_g6(b.get('n'))} ({_so_g6(b.get('pct'))}%) {N}  ")
    else:
        dong.append(f"Nhóm `{g0}`: n = {_so_g6(a.get('n'))}, trung bình {_so_g6(a.get('mean'))} "
                    f"(SD {_so_g6(a.get('sd'))}); nhóm `{g1}`: n = {_so_g6(b.get('n'))}, trung bình "
                    f"{_so_g6(b.get('mean'))} (SD {_so_g6(b.get('sd'))}) {N}  ")
    doc_lap = ""
    if cu is not None:
        dong += _khoi_cum_g6(cu, g0, g1, nhi_phan, la_chinh=not mo_hinh_cum_chinh, vai_phu=vai_phu)
        # 23/11/2026: SAP đã chốt mô hình theo cụm làm phân tích chính ⇒ vai của các số «độc lập» đã rõ theo SAP (chỉ
        # đối chiếu), không còn là câu hỏi cho thống kê viên
        dong.append("Các ước lượng thô và p dưới đây giả định quan sát độc lập (không tính cấu trúc cụm) — chỉ để đối "
                    f"chiếu, không phải {nhan_chinh}.  " if mo_hinh_cum_chinh or vai_phu else
                    "[CẦN THỐNG KÊ VIÊN — các ước lượng thô và p dưới đây GIẢ ĐỊNH QUAN SÁT ĐỘC LẬP (G6 dán nhãn như "
                    "vậy ở Bảng 2) — KHÔNG phải ước lượng chính của thiết kế cụm: KTC hẹp giả, p nhỏ giả; chỉ để đối "
                    "chiếu — giữ làm phụ hay bỏ theo SAP]  ")
        doc_lap = " — giả định quan sát ĐỘC LẬP"
    # 24/12/2026: bài ghép cặp cá thể từng in thêm OR của bảng 2 × 2 (coi ca và chứng, hay các cửa sổ của cùng một
    # người, là người độc lập) kèm p Yates, cạnh OR có điều kiện. Ước lượng thô đúng thiết kế là mô hình có điều kiện
    # chỉ gồm phơi nhiễm, in ở bảng ngay sau bảng hiệu chỉnh; số không điều kiện chỉ còn ở tệp G6
    ghep = bool(po.get("ghep_ca_the"))
    if nhi_phan:
        if "or_crude" in po and not ghep:
            dong.append(f"Ước lượng thô{doc_lap} (nhóm `{g1}` so với `{g0}`): OR = {_so_g6(po['or_crude'])} "
                        f"(95% CI {_ci_g6(po.get('ci_95'))}) {N}  ")
        if "risk_diff" in po:
            vai = f" — {nhan_chinh}" if rd_chinh and not doc_lap else ""
            dong.append(f"Hiệu số nguy cơ thô{doc_lap}{vai} (`{g1}` − `{g0}`): RD = {_so_g6(po['risk_diff'])} "
                        f"(95% CI {_ci_g6(po.get('risk_diff_ci_95'))}) {N}  ")
    else:
        if "md_crude" in po:
            # 24/12/2026: phép kiểm Mann–Whitney không mang KTC của hiệu số trung bình (Welch thì dòng phép kiểm đã có)
            kc_md = (f" (95% CI {_ci_g6(po['md_crude_ci_95'])}, theo Welch)"
                     if po.get("md_crude_ci_95") and po.get("test") == "Mann-Whitney" and not doc_lap else "")
            dong.append(f"Hiệu số trung bình thô{doc_lap} (`{g1}` − `{g0}`): MD = {_so_g6(po['md_crude'])}{kc_md} {N}  ")
        if po.get("effect") not in (None, "", "N/A"):
            dong.append(f"Ước lượng của phép kiểm (G6{doc_lap}; chiều `{g0}` − `{g1}` — NGƯỢC chiều MD thô ở trên): "
                        f"{_so_g6(po['effect'])} {N}  ")
    if "p_value" in po and not ghep:
        dong.append(f"p = {_p_g6(po['p_value'])} ({TEN_PHEP_KIEM.get(str(po.get('test')), _so_g6(po.get('test')))})"
                    f"{doc_lap} {N}  ")
        dong += _ktc_va_p_khac_cach(po)
    dong += _dong_canh_bao_g6(po.get("data_quality_warning"), nhan="G6 cảnh báo dữ liệu")
    return dong


#: câu đếm (hoặc trung bình) theo nhóm mở đầu mục Kết cục chính — `_khoi_ket_cuc_chinh_g6`, sau khi mã nhóm đã có tên
_CAU_THEO_NHOM_RE = re.compile(r"^(?:Nhóm|Cửa sổ)\b[^\n]*?: (?:n = )?\d")


def neu_ten_ket_cuc_g7(dong: Optional[list], tt: Any, nhan: dict) -> list:
    """Câu đếm theo nhóm của kết cục chính nói rõ đó là kết cục nào (đề tài bệnh–chứng: phơi nhiễm nào). 26/12/2026
    (21/59 bài thử): mục Kết cục chính mở bằng «Nhóm chăm sóc thường quy: 57/118 (48,3%)» hay «trung bình 3,35 (SD
    5,21)», người đọc phải lật lại Phương pháp mới biết 57 người đạt điều gì, 3,35 đo cái gì, đơn vị gì. Chạy SAU tự
    kiểm số vì nhãn có thể chứa số («< 140/90 mmHg»); từ điển không có nhãn ⇒ giữ nguyên câu."""
    dong, tt = list(dong or []), tt if isinstance(tt, dict) else {}
    po, dt = tt.get("primary_outcome"), tt.get("dac_ta_phan_tich")
    i = next((i for i, d in enumerate(dong) if _CAU_THEO_NHOM_RE.match(str(d))), None)
    if i is None or not isinstance(po, dict) or not isinstance(dt, dict):
        return dong
    benh_chung = bool(po.get("phoi_nhiem_theo_benh"))
    ten = _nhan_gon((nhan.get(str(dt.get("group" if benh_chung else "outcome") or "")) or {}).get("nhan") or "")
    if ten:
        cau = re.sub(r" có phơi nhiễm(?! ở mức)", "", dong[i]) if benh_chung else dong[i]
        dong[i] = f"{ten} — {_ha_chu_dau(cau)}" + ("  " if cau.endswith("  ") else "")
    return dong


def bang1_in_g7(tt: Any) -> tuple[Any, bool]:
    """(Bảng 1 được in, có phải bảng ca–chứng không). Đề tài bệnh–chứng in bảng `theo_benh` của G6 (STROBE mục 14a, 15);
    thiết kế khác, hoặc tóm tắt G6 chưa có bảng đó ⇒ `table1` như cũ (24/12/2026)."""
    tt = tt if isinstance(tt, dict) else {}
    tb = tt.get("theo_benh") if isinstance(tt.get("theo_benh"), dict) else {}
    t1 = tb.get("table1")
    if isinstance(t1, dict) and t1.get("rows") and t1.get("n_per_group"):
        return t1, True
    return tt.get("table1"), False


def _bang1_tu_g6(t1: Any, n_theo_nhom: Optional[dict]) -> list:
    """Tên biến của Bảng 1 G6 dùng được (table1.rows có giá trị cho ĐÚNG các nhóm GỐC của n_per_group) — [] nếu không."""
    if not (isinstance(t1, dict) and n_theo_nhom and isinstance(t1.get("rows"), list) and t1["rows"]
            and isinstance(t1.get("n_per_group"), dict)):
        return []
    nhom = {str(g) for g in t1["n_per_group"]}
    for r in t1["rows"]:
        if not (isinstance(r, dict) and r.get("variable") and isinstance(r.get("gia_tri"), dict)
                and {str(g) for g in r["gia_tri"]} == nhom):
            return []
    return [str(r["variable"]) for r in t1["rows"]]


def _bang_dac_diem_g6(t1: dict, ten_cot: Optional[dict] = None) -> list[str]:
    """Các dòng một bảng đặc điểm chép nguyên văn từ G6 (`rows`, `n_per_group`). `ten_cot`: {khoá nhóm: tên cột} khi cột
    không phải nhóm người so sánh (người bệnh, cửa sổ thời gian); vắng ⇒ «Nhóm `mã`»."""
    # Thẩm định #277 (V1): tra ô theo khoá nhóm GỐC của G6 (nhãn có khoảng trắng cuối/NFD/«|» từng làm khoá đã chuẩn
    # hoá trượt ⇒ ô «N/A» thay giá trị); chỉ chuẩn hoá khi HIỂN THỊ.
    nhom_goc, ten = list(t1["n_per_group"]), dict(ten_cot or {})
    dau = [f"{ten.get(g) or 'Nhóm `' + _mot_dong(g) + '`'} (N={_so_g6(t1['n_per_group'][g])})" for g in nhom_goc]
    ra = ["| Biến | " + " | ".join(dau) + " | p / kiểm định |", "|---|" + "---|" * len(nhom_goc) + "---|"]
    for r in t1["rows"]:
        gt = r.get("gia_tri") or {}
        p_o = _p_g6(r["p"]) if r.get("p") is not None else _mot_dong(r.get("test") or "—", 80)
        ra.append(f"| `{_mot_dong(r.get('variable'), 60)}` | " + " | ".join(_o_bang1(gt.get(g)) for g in nhom_goc)
                  + f" | {p_o} |")
    return ra


def _bang1_tu_doi_chung_g6(tt: dict, tu: dict, nguon: str) -> tuple[list[str], list[str]]:
    """(dòng, tên biến) của mục Đặc điểm nền ở thiết kế tự đối chứng: bảng một cột tả NGƯỜI (mỗi người đếm một lần), rồi
    bảng so phơi nhiễm và các biến đổi theo thời gian giữa hai loại dòng của cùng những người đó.

    24/12/2026 (đọc trọn bài ca bắt chéo): Bảng 1 cũ có cột «Nhóm ca bệnh (N=298)» và «Nhóm chứng (N=596)» với tuổi,
    giới, tiền sử giống hệt nhau vì là cùng một người, kèm hàng «Mã bộ ghép»."""
    N, tb = NHAN_DOI_CHIEU_G6, tt.get("theo_benh") if isinstance(tt.get("theo_benh"), dict) else {}
    nguoi, cua_so = tb.get("dac_diem_nguoi"), tb.get("table1")
    dong: list[str] = [f"*Giá trị từng biến chép nguyên văn từ tóm tắt G6 (`{nguon}`, theo_benh)* {N}  ", ""]
    bien: list[str] = []
    if b := _bang1_tu_g6(nguoi, isinstance(nguoi, dict) and nguoi.get("n_per_group")):
        ten = _mot_dong(tu["nguoi"])
        dong += [*_bang_dac_diem_g6(nguoi, {g: CTB.hoa_dau(ten) for g in nguoi["n_per_group"]}), ""]
        bien += b
    else:
        dong += [f"[CẦN KẾT QUẢ THẬT — đặc điểm của {_mot_dong(tu['nguoi'])}: tóm tắt G6 không có bảng đếm theo người]  ",
                 ""]
    if b := _bang1_tu_g6(cua_so, isinstance(cua_so, dict) and cua_so.get("n_per_group")):
        ca, chung = _mot_dong(tu["ca"]), _mot_dong(tu["chung"])
        dong += [f"*{'Phơi nhiễm và đặc điểm đổi theo thời gian' if len(b) > 1 else 'Phơi nhiễm'}: {ca} so với {chung} "
                 f"của cùng những {_mot_dong(tu['nguoi'])}* {N}  ", "",
                 *_bang_dac_diem_g6(cua_so, {g: CTB.hoa_dau(str(g)) for g in cua_so["n_per_group"]}), ""]
        bien += b
    return dong, bien


def _o_bang1(v: Any) -> str:
    """Một ô Bảng 1 chép NGUYÊN VĂN chuỗi G6 (thẩm định #277): KHÔNG cắt (Đ3 — cắt ở 120 ký tự từng cắt giữa số mà tự
    kiểm vẫn sạch), giữ ngoặc vuông khi cân («2.00 [1.00–9.75]», X2), chỉ «|» → «/» (cột Markdown). Ô rỗng/vắng ⇒ ô
    [CẦN THỐNG KÊ VIÊN] (V2 — không im lặng); chuỗi G6 có ô chờ người thật ⇒ bọc nguyên văn trong ô chờ."""
    t = _gop_mot_dong(v)
    if not t.strip():
        return "[CẦN THỐNG KÊ VIÊN — G6 không ghi giá trị ô này]"
    if _O_CHO_G6_RE.search(t):
        return f"[CẦN THỐNG KÊ VIÊN — G6 ghi kèm ô chờ người thật: {_nguyen_van_trong_o(t)}]"
    t = t.replace("|", "/")
    if t.count("[") != t.count("]"):
        t = t.replace("[", "(").replace("]", ")")
    return t


def _nhan_lua_chon(chuoi: Any) -> dict:
    """«0, Chứng | 1, Can thiệp» ⇒ {"0": "Chứng", "1": "Can thiệp"}; phần không đúng dạng «mã, nhãn» bị bỏ (không đoán)."""
    ra = {}
    for phan in str(chuoi or "").split("|"):
        ma, phay, nhan = phan.partition(",")
        if phay and ma.strip() and nhan.strip():
            ra[ma.strip()] = " ".join(nhan.split())
    return ra


def _ma_nhom(g: Any) -> str:
    """Khoá nhóm G6 so được với mã từ điển: «1.0» (cột nhóm kiểu số thực) ⇒ «1»."""
    t = str(g).strip()
    try:
        f = float(t)
        return str(int(f)) if f.is_integer() else t
    except ValueError:
        return t


#: Động từ chỉ phơi nhiễm đứng đầu cả hai vế của nhãn «khởi trị A so với khởi trị B»: khi ấy «Không» là NHẬN B, không
#: phải «không khởi trị A»
_DONG_TU_PHOI_NHIEM = ("khởi trị", "bắt đầu", "sử dụng", "dùng", "điều trị", "nhận", "được", "tiêm", "uống",
                       "phẫu thuật", "mổ", "kê")
_HAI_VE_SO_SANH = re.compile(r"^(?P<a>[^()]+?)\s*(?:\(so với (?P<b1>[^()]+)\)|so với (?P<b2>[^()]+?))"
                             r"(?:\s+(?:tại|trong|sau|trước|từ|khi)\s[^()]*)?$", re.IGNORECASE)


def _hai_ve_phoi_nhiem(nhan: Any) -> Optional[tuple[str, str]]:
    """Nhãn biến Có/Không viết «khởi trị A so với khởi trị B tại mốc 0» ⇒ (A, B); nhãn khác ⇒ None.

    24/12/2026 (đọc bài dược dịch tễ): mọi bảng ghi «Nhóm không khởi trị PPI so với khởi trị thuốc kháng H2 tại mốc 0»
    cho nhóm khởi trị thuốc kháng H2. «Giảm cân so với ban đầu» không phải hai phơi nhiễm nên giữ cách đặt tên cũ."""
    m = _HAI_VE_SO_SANH.match(" ".join(str(nhan or "").split()).strip(" .:"))
    if not m:
        return None
    a, b = m["a"].strip(), (m["b1"] or m["b2"] or "").strip()
    dong_tu = next((x for x in _DONG_TU_PHOI_NHIEM if a.casefold().startswith(f"{x} ")), None)
    if not dong_tu:
        return None
    if b.casefold() in (f"không {dong_tu}", "không"):   # «dùng aspirin so với không dùng»
        return _ha_chu_dau(a), f"không {_ha_chu_dau(a)}"
    return (_ha_chu_dau(a), _ha_chu_dau(b)) if b.casefold().startswith(f"{dong_tu} ") else None


def ten_muc_co_khong(nhan_bien: Any, muc: dict) -> dict:
    """Tên hai nhóm chia theo biến Có/Không: «có dùng PPI liên tục», «không dùng PPI liên tục».

    24/12/2026 (đọc bài thuần tập như phản biện): cột Bảng 1 và câu kết quả chính chỉ ghi «Nhóm có», «Nhóm không» — đọc
    riêng một bảng thì không biết có cái gì (STROBE mục 14–16 đòi tên nhóm phơi nhiễm). Biến mức khác giữ nguyên."""
    if not str(nhan_bien or "").strip() or {str(x).strip().casefold() for x in muc.values()} != {"có", "không"}:
        return muc
    if hai := _hai_ve_phoi_nhiem(nhan_bien):
        return {k: hai[0] if str(x).strip().casefold() == "có" else hai[1] for k, x in muc.items()}
    ten = _ha_chu_dau(_nhan_gon(nhan_bien, 60))
    return {k: f"{str(x).strip().lower()} {ten}" for k, x in muc.items()}


def nhan_nhom_bang1(tom_tat: Any, redcap_vars: Optional[list]) -> dict:
    """{khoá nhóm GỐC của G6 → nhãn từ điển G5} cho biến chia nhóm của phân tích (22/11/2026 — bản thảo RCT giả lập ghi
    cột «Nhóm `0`», «Nhóm `1`» không tên can thiệp/chứng: CONSORT 2025 mục 25 đòi bảng đặc điểm nền THEO TỪNG NHÓM).
    Biến chia nhóm lấy từ `dac_ta_phan_tich.group` của chính tóm tắt G6; không có biến/nhãn ⇒ {} (giữ mã như cũ)."""
    if not isinstance(tom_tat, dict):
        return {}
    dac_ta = tom_tat.get("dac_ta_phan_tich") if isinstance(tom_tat.get("dac_ta_phan_tich"), dict) else {}
    # 05/12/2026: chuỗi thời gian ngắt quãng chia Bảng 1 theo GIAI ĐOẠN — cột 0/1 «sau can thiệp» của đặc tả G6
    chuoi = tom_tat.get("loai_dac_thu") == "chuoi_thoi_gian"
    # 24/12/2026 (đọc bài dự báo): Bảng 1 chia theo KẾT CỤC (dự báo) hoặc CHUẨN THAM CHIẾU (chẩn đoán) nên đặc tả không có
    # `group` — bản nộp từng in «Nhóm 0», «Nhóm 1»
    theo = {"du_bao": "outcome", "chan_doan": "tham_chieu"}.get(str(tom_tat.get("loai_dac_thu") or ""), "")
    rieng = "" if dac_ta.get("group") else str(dac_ta.get(theo) or "").strip() if theo else ""
    t1 = tom_tat.get("table1") if isinstance(tom_tat.get("table1"), dict) else {}
    # 25/12/2026: mô hình chuyên biệt ghi biến nhóm ở khoá `nhom`, còn thử nghiệm thí điểm ghi ở chính Bảng 1 — bản nháp
    # của tám bài từng in cột «Nhóm `0`», «Nhóm `1`»
    bien = str(dac_ta.get("group") or (dac_ta.get("sau_can_thiep") if chuoi else "") or rieng
               or (dac_ta.get("nhom") if tom_tat.get("loai_dac_thu") else "") or t1.get("bien_nhom") or "").strip()
    if not bien or not isinstance(t1.get("n_per_group"), dict):
        return {}
    muc = next((v for v in redcap_vars or [] if isinstance(v, dict) and str(v.get("variable") or "") == bien), {})
    lua_chon = _nhan_lua_chon(muc.get("choices"))
    import hinh_g6 as HG  # noqa: PLC0415

    nhan_bien = re.sub(r"\s+", " ", HG.bo_nhan_vai(muc.get("label"))).strip().rstrip("?.: ")
    if rieng and nhan_bien:
        if not lua_chon and str(muc.get("field_type") or "") in ("yesno", "truefalse"):
            lua_chon = {"0": "Không", "1": "Có"}
        # tên mức chỉ là Có/Không ⇒ kèm tên biến, không thì cột bảng mang tên «Có»
        if {str(x).strip().casefold() for x in lua_chon.values()} == {"có", "không"}:
            lua_chon = {k: f"{_nhan_gon(nhan_bien, 60)}: {str(x).strip().lower()}" for k, x in lua_chon.items()}
    lua_chon = ten_muc_co_khong(nhan_bien, lua_chon)
    return {g: lua_chon[_ma_nhom(g)] for g in t1["n_per_group"] if _ma_nhom(g) in lua_chon}


def _ha_chu_dau(t: str) -> str:
    """Viết thường chữ đầu khi đứng giữa câu («Can thiệp» ⇒ «can thiệp»); giữ chữ viết tắt («SMS», «HbA1c», «RoB 2»)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    return QD.ha_chu_dau(str(t or "").strip())


_MA_NHOM_RE = re.compile(r"(\b[Nn]hóm )?`([^`\n]+)`")


def gan_ten_nhom(dong: Optional[list], nhan_nhom: Optional[dict]) -> list:
    """Đổi mã nhóm trong backtick («Nhóm `1`», «so với `0`», «(`1` − `0`)») thành tên nhóm của từ điển G5 — CHỈ chạy SAU
    bước tự kiểm số (tên nhóm có thể chứa số). Chỉ đổi đúng các khoá nhóm của phân tích; mã khác giữ nguyên
    (22/11/2026 — CONSORT 2025 mục 22a, 25–27: kết quả theo TỪNG NHÓM CÓ TÊN)."""
    ds = list(dong or [])
    ten = {_mot_dong(g): _ha_chu_dau(v) for g, v in (nhan_nhom or {}).items() if str(v or "").strip()}
    if not ten:
        return ds

    def _thay(m: "re.Match[str]") -> str:
        if m.group(2) not in ten:
            return m.group(0)
        return (m.group(1) or "nhóm ") + ten[m.group(2)]

    return [_MA_NHOM_RE.sub(_thay, d) if isinstance(d, str) else d for d in ds]


def _bien_nhom(tt: Any) -> str:
    """Biến chia nhóm của một tóm tắt G6 (`dac_ta_phan_tich.group`, hoặc `nhom` ở mô hình chuyên biệt); không có ⇒ ''."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt, dict) else None
    dt = dt if isinstance(dt, dict) else {}
    return str(dt.get("group") or (dt.get("nhom") if tt.get("loai_dac_thu") else "") or "").strip() if dt else ""


def gan_ten_nhom_rieng(khoi: list, tt: dict, bien_chinh: str, nhan: dict) -> list:
    """Tên nhóm cho phân tích có biến chia nhóm KHÁC phân tích chính.

    24/12/2026 (đọc bài đối chứng công khai): mười hai phân tích đơn biến in «nhóm 1 so với nhóm 0» không tên. Nặng hơn:
    khi phân tích chính cũng mang mã 0/1, bước gắn tên sau đó (`gan_ten_nhom` với tên của phân tích chính) dán tên «can
    thiệp/chứng» cho một biến khác hẳn. Ở đây phân tích nào dùng tên của biến ấy; từ điển không có nhãn mức thì ghi rõ tên
    biến và giá trị, không để mã trần lọt tới bước sau."""
    bien = _bien_nhom(tt)
    if not bien or bien == bien_chinh:
        return khoi
    muc = nhan.get(bien) if isinstance(nhan.get(bien), dict) else {}
    ten_bien = _nhan_gon(muc.get("nhan") or bien, 80)
    ma = ten_muc_co_khong(ten_bien, {_ma_nhom(k): str(v) for k, v in (muc.get("ma") or {}).items()})
    po = tt.get("primary_outcome") if isinstance(tt.get("primary_outcome"), dict) else {}
    t1 = tt.get("table1") if isinstance(tt.get("table1"), dict) else {}
    nhom = {_mot_dong(g) for g in [*(po.get("groups") or []), *(t1.get("n_per_group") or {})]}
    return gan_ten_nhom(khoi, {g: ma.get(_ma_nhom(g)) or f"«{ten_bien}» bằng {g}" for g in nhom})


#: tệp đầu ra G6 và mã phân tích không phải tên biến
_KHONG_PHAI_BIEN_RE = re.compile(r"\.(?!\d)|^G\d+_|^\d+(?:[.,]\d+)?$")
_KHOA_BANG_HE_SO = ("ordinal", "multivariate", "poisson_pr", "multiple_imputation", "sensitivity_linear", "bien_co_hiem")


def nhan_bien_g7(out_dir: Path, study: str) -> dict:
    """{biến: {"nhan": …, "ma": {mã: nhãn}}} của đề tài — từ điển G5 và biến phái sinh, cùng nguồn với hình G6. Lỗi ⇒ {}."""
    try:
        import hinh_g6 as HG  # noqa: PLC0415

        return HG._nhan_de_tai(Path(out_dir), study)
    except Exception:  # noqa: BLE001 — không có từ điển thì bản thảo giữ tên biến
        return {}


#: tiền tố vai biến trong nhãn từ điển («KẾT CỤC CHÍNH — được xét nghiệm đủ…») — ở bản thảo vai đã nói bằng tên mục
_TIEN_TO_VAI_RE = re.compile(r"KẾT CỤC (?:CHÍNH|PHỤ)\s*[—–:-]\s*")


def _nhan_gon(v: Any, dai: int = 160) -> str:
    """Nhãn biến đặt được trong ô bảng: một dòng, không «|», cắt ở ranh giới từ."""
    s = _gop_mot_dong(v).strip().replace("|", "/").replace("`", "").rstrip(" .:")
    m = _TIEN_TO_VAI_RE.match(s)
    if m:
        s = s[m.end():]
        s = CTB.hoa_dau(s)
    if len(s) <= dai:
        return s
    # 24/12/2026 (đọc bài bậc thang): tiêu đề bảng cắt giữa định nghĩa («…không vi phạm đề…»); định nghĩa đã ở Phương pháp
    goc = re.sub(r"\s*\([^()]*\)$", "", s)
    return goc if goc != s and 8 <= len(goc) <= dai else s[:dai].rsplit(" ", 1)[0].rstrip(" ,;:(") + "…"


def _bien_gia_trung_ten(dong: list, nhan: dict) -> tuple[set, set]:
    """(biến giả, mơ hồ) của MỘT bảng: tên vừa là biến của từ điển vừa là mức của biến khác — `nhom_doi_tuong_2` là biến
    2 mức, cũng là «nhóm đối tượng = 2» (22/12/2026, L36: bảng VIF của BTM mang nhãn biến 2 mức cho mức «BHYT»). Có mức
    khác của cùng biến gốc trong bảng ⇒ biến giả; biến gốc chỉ hai mức ⇒ không phân biệt được, giữ tên máy."""
    ten = {t for d in dong for t in re.findall(r"`([^`\n]+)`", d)}
    gia: set = set()
    mo_ho: set = set()
    for n in ten & set(nhan):
        for b in nhan:
            ma = nhan[b].get("ma") or {}
            if n.startswith(b + "_") and n[len(b) + 1:] in ma:
                if any(f"{b}_{k}" in ten for k in ma if f"{b}_{k}" != n):
                    gia.add(n)
                elif len(ma) == 2:
                    mo_ho.add(n)
    return gia, mo_ho - gia


def _ten_bien_doc_duoc(ten: str, nhan: dict, gia: Any = (), mo_ho: Any = ()) -> Optional[str]:
    """Nhãn tiếng Việt của một tên biến hoặc hệ số G6: `tuoi`, `gioi=2`, `gioi_2` (biến giả), `bmi_q_3` (nhóm tứ phân vị),
    `a:b` (tương tác). Không nhận ra ⇒ None (giữ tên máy, không đoán)."""
    ten = str(ten).strip()
    if not ten or _KHONG_PHAI_BIEN_RE.search(ten):
        return None
    if ten in mo_ho:
        return None
    cac_moc = ten.split("+")
    if len(cac_moc) > 1:  # một đại lượng đo ở nhiều mốc (`ha_0+ha_14+ha_180`): tên chung của các mốc
        from hinh_g6 import ten_chung_lan_do  # noqa: PLC0415

        nh = [str((nhan.get(c) or {}).get("nhan") or "") for c in cac_moc]
        return _nhan_gon(ten_chung_lan_do(nh) or nh[-1]) if all(nh) else None
    if ten in nhan and ten not in gia:
        return _nhan_gon(nhan[ten].get("nhan") or ten)
    # 25/12/2026: ô chọn nhiều của REDCap `<biến>___<mã>` (Bảng 1: mức được đếm 1 = có chọn) — bản nháp từng in tên máy
    m = re.fullmatch(r"(\w+?)___(\w+?)(?:=([01])(?:[.,]0)?)?", ten)
    if m and m.group(1) in nhan and (lua := (nhan[m.group(1)].get("ma") or {}).get(m.group(2))):
        return (f"{_nhan_gon(nhan[m.group(1)].get('nhan'))}: {'không chọn ' if m.group(3) == '0' else ''}"
                f"{_nhan_gon(lua, 80)}")
    phan = [x for x in re.split(r"\s*[:×*]\s*", ten) if x]
    if len(phan) > 1:
        ds = [_ten_bien_doc_duoc(x, nhan) for x in phan]
        return " × ".join(ds) if all(ds) else None  # type: ignore[arg-type]
    m = re.fullmatch(r"(\w+?)\s*(=|≥|≤|>|<)\s*(\S+)", ten)
    if m and m.group(1) in nhan:
        muc = (nhan[m.group(1)].get("ma") or {}).get(re.sub(r"[.,]0$", "", m.group(3)))
        dau = ": " if m.group(2) == "=" else f" {m.group(2)} "
        return _nhan_gon(nhan[m.group(1)].get("nhan")) + dau + (_nhan_gon(muc, 80) if muc else f"mức {m.group(3)}"
                                                                if m.group(2) == "=" else m.group(3))
    m = re.fullmatch(r"(\w+?)_q(?:(?:_?|=)(\d))?", ten)
    if m and m.group(1) in nhan:
        return _nhan_gon(nhan[m.group(1)].get("nhan")) + (f", nhóm phân vị thứ {m.group(2)}" if m.group(2) else
                                                          " (chia nhóm theo phân vị)")
    for b in sorted((b for b in nhan if ten.startswith(b + "_")), key=len, reverse=True):
        muc = (nhan[b].get("ma") or {}).get(ten[len(b) + 1:])
        if muc:
            return f"{_nhan_gon(nhan[b].get('nhan'))}: {_nhan_gon(muc, 80)}"
    return None


def _o_muc_bang1(o: str, ma: dict) -> str:
    """Ô nhiều mức của Bảng 1 «2,0: 202(52%); 1,0: 86(22%)» ⇒ «Nội tiết: 86 (22%); …», xếp theo mã; dạng khác giữ nguyên."""
    phan = [re.fullmatch(r"(-?\d+)(?:[.,]0)?: (\d[\d.]*) ?\((\d+(?:,\d+)?)%\)", x.strip()) for x in o.split(";")]
    if not phan or not all(phan):
        # 24/12/2026: mức mang mã chữ (NYHA «III: 212(30%); IV: …») xếp theo thứ tự từ điển, không theo số người
        chu = [re.fullmatch(r"([^:;|]+?): (\d[\d.]*) ?\((\d+(?:,\d+)?)%\)", x.strip()) for x in o.split(";")]
        if len(chu) < 2 or not all(chu):
            return o
        thu_tu = {str(k): i for i, k in enumerate(ma)} or {k: i for i, k in enumerate(
            ("I", "II", "III", "IV", "V", "VI"))}
        ten = [m.group(1) for m in chu]  # type: ignore[union-attr]
        if all(t in thu_tu for t in ten):
            chu.sort(key=lambda m: thu_tu[m.group(1)])  # type: ignore[union-attr]
        return "; ".join(f"{_nhan_gon(ma.get(m.group(1)) or m.group(1), 60)}: {m.group(2)} "  # type: ignore[union-attr]
                         f"({m.group(3)}%)" for m in chu)  # type: ignore[union-attr]
    xep = sorted(phan, key=lambda m: int(m.group(1)))  # type: ignore[union-attr]
    return "; ".join(f"{_nhan_gon(ma.get(m.group(1)) or m.group(1), 60)}: {m.group(2)} ({m.group(3)}%)"  # type: ignore[union-attr]
                     for m in xep)


_BANG_HE_SO_RE = re.compile(r"^\| Biến \| (?:Mức nêu trước[^|]*\| Mức nêu sau[^|]*\| )?"
                            r"(?:(?:OR|PR|HR|RR|IRR|SHR)\b|β|hiệu số trung bình|hệ số hồi quy)")


def _muc_so_voi(bien: str, nhan: dict) -> str:
    """«: Nữ so với Nam» cho hàng của một biến hai mức trong bảng hệ số (24/12/2026: bảng in «Giới | 0,926», không biết
    giới nào so với giới nào). Hệ số là thay đổi khi mã tăng một đơn vị ⇒ chỉ nói khi từ điển có đúng hai mã nguyên liền
    nhau, đều có nhãn; còn lại chuỗi rỗng, không đoán."""
    ma = (nhan.get(bien) or {}).get("ma") or {}
    if len(ma) != 2 or not all(re.fullmatch(r"-?\d+", str(k)) and str(v).strip() for k, v in ma.items()):
        return ""
    thap, cao = sorted(ma, key=int)
    return f": {_nhan_gon(ma[cao], 60)} so với {_nhan_gon(ma[thap], 60)}" if int(cao) - int(thap) == 1 else ""


def _muc_co_nguoi_g7(tt: Any) -> dict:
    """{biến: các mã mức có ít nhất một người} đọc từ Bảng 1 của G6 («1.0: 210(23%); 2.0: 198(21%)»)."""
    t1 = tt.get("table1") if isinstance(tt, dict) and isinstance(tt.get("table1"), dict) else {}
    ra: dict = {}
    for r in t1.get("rows") or []:
        o = [x for v in ((r.get("gia_tri") or {}).values() if isinstance(r, dict) and isinstance(r.get("gia_tri"), dict)
                         else ()) for x in str(v).split(";")]
        ma = [re.fullmatch(r"\s*(-?\d+)(?:\.0)?: \d+ ?\(.*\)\s*", x) for x in o]
        if r.get("type") == "categorical" and ma and all(ma):
            ra[str(r.get("variable"))] = {m[1] for m in ma}  # type: ignore[index]
    return ra


def _muc_tham_chieu(ten: str, trong_bang: Any, nhan: dict, co_nguoi: Optional[dict] = None) -> str:
    """« so với Nam» cho hàng `gioi_2` của bảng hệ số (27/12/2026: bảng hồi quy của BTM in «HbA1c ≥ 7% | 0,96» mà không nói
    so với mức nào). Mức tham chiếu là mức DUY NHẤT của biến không có hàng trong chính bảng ấy; vắng hai mức trở lên thì
    không đoán. `co_nguoi`: mức không người nào (Chủ Nhật ở nơi nghỉ ngày ấy) không kể là vắng."""
    for b in sorted((b for b in nhan if ten.startswith(b + "_")), key=len, reverse=True):
        ma = nhan[b].get("ma") or {}
        if ten[len(b) + 1:] in ma:
            co = (co_nguoi or {}).get(b)
            vang = [k for k in ma if f"{b}_{k}" not in trong_bang and (co is None or k in co)]
            return f" so với {_nhan_gon(ma[vang[0]], 60)}" if len(vang) == 1 else ""
    return ""


def _don_vi_cua_bien_g7(bien: str, nhan: dict) -> str:
    """Đơn vị trong ngoặc của nhãn: «Thời gian tập (phút)» ⇒ «phút»; thang có nhãn mã ⇒ «mức»; không rõ ⇒ «đơn vị»."""
    x = nhan.get(bien) or {}
    m = re.search(r" \(([^()\d]{1,15})\)", str(x.get("nhan") or ""))
    return m[1] if m else "mức" if x.get("ma") else "đơn vị"


#: «mỗi 10 đơn vị `tap`» (bảng), «cho MỖI 10 đơn vị «tap»» (lời G6)
_MOI_DON_VI_RE = re.compile(r"\b(mỗi|Mỗi|MỖI) (\d[\d.,]*) đơn vị (`(\w+)`|«(\w+)»)")


def _don_vi_trong_cau_g7(d: str, nhan: dict) -> str:
    """«mỗi 10 đơn vị `tap`» ⇒ «mỗi 10 phút của thời gian tập»; «`tuoi`, mỗi 1 đơn vị» ⇒ «`tuoi`, mỗi 1 năm»
    (27/12/2026: một bài dựng thử in «đơn vị» khắp nơi, người đọc phải tự đoán là phút)."""
    def _thay(k: "re.Match[str]") -> str:
        bien = k[4] or k[5]
        dv = _don_vi_cua_bien_g7(bien, nhan)
        if bien not in nhan or dv == "đơn vị":
            return k[0]
        ten = re.sub(rf"\s*\({re.escape(dv)}\)", "", _nhan_gon(nhan[bien].get("nhan")))
        return f"{k[1]} {k[2]} {dv} của {_ha_chu_dau(ten)}"

    d = _MOI_DON_VI_RE.sub(_thay, d)
    return re.sub(r"(`(\w+)`, mỗi \d[\d.,]* )đơn vị\b", lambda k: k[1] + (
        _don_vi_cua_bien_g7(k[2], nhan) if k[2] in nhan else "đơn vị"), d)


def kem_don_vi_hang_g7(dong: Optional[list], tt: Any, nhan: dict) -> Optional[list]:
    """Hàng của phơi nhiễm liên tục trong bảng hệ số mang luôn đơn vị: «Tuổi (năm) …, mỗi 10 năm» (27/12/2026: đơn vị chỉ nằm
    ở một câu phía trên, người đọc bảng hiểu PR 1,12 là cho mỗi năm tuổi). Chạy SAU tự kiểm số, trước `gan_ten_bien`. Đơn vị
    không phải số nguyên (một độ lệch chuẩn) thì để câu phía trên nói."""
    if not dong or not isinstance(tt, dict):
        return dong
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    dt = {**(dt.get("cau_hinh") if isinstance(dt.get("cau_hinh"), dict) else {}),   # phân tích bổ sung khai ở `cau_hinh`
          **{k: v for k, v in dt.items() if v is not None}}
    ap = tt.get("don_vi_phoi_nhiem_ap") if isinstance(tt.get("don_vi_phoi_nhiem_ap"), dict) else {}
    cot, dv = str(ap.get("cot") or dt.get("group") or ""), ap.get("don_vi") or dt.get("don_vi_phoi_nhiem")
    if not cot or not _la_so(dv) or dv == 1 or float(dv) != int(dv):
        return dong
    duoi, trong, ra = f", mỗi {int(dv)} {_don_vi_cua_bien_g7(cot, nhan)}", False, []
    for d in dong:
        if isinstance(d, str):
            trong = d.startswith("|") and (trong or bool(_BANG_HE_SO_RE.match(d)))
            if trong and d.startswith(f"| `{cot}` |"):
                d = f"| `{cot}`{duoi} |" + d[len(f"| `{cot}` |"):]
        ra.append(d)
    return ra


def gan_ten_bien(dong: Optional[list], nhan: dict, bang1: Optional[dict] = None,
                 co_nguoi: Optional[dict] = None) -> Optional[list]:
    """Đổi tên biến máy trong khối Kết quả thành nhãn từ điển (22/12/2026, L25: bản thảo in `nhom_doi_tuong_2_2`, `bmi_5`;
    người đọc và phản biện không có từ điển G5). CHỈ chạy sau tự kiểm số — nhãn có thể chứa số. Dòng tiêu đề phân tích
    «**`mã`**» và tên tệp giữ nguyên (cổng đối chiếu theo mã). `bang1` = {biến: (mức được đếm, số người thiếu)}: hàng nhị phân của
    Bảng 1 nói rõ mức nào được đếm; biến có ô thiếu ghi số người thiếu (STROBE 14b)."""
    if not dong or not nhan:
        return dong
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    bang1 = bang1 or {}
    trung: dict = {}  # dòng bảng → (biến giả, mơ hồ) của bảng chứa nó
    he_so: dict = {}  # dòng của bảng hệ số (OR, PR, HR, RR, β…) → tên các hàng của bảng: mức nào so với mức nào
    da_neu: dict = {}  # dòng bảng → biến mà tiêu đề bảng đã gọi tên: ô mức chỉ in nhãn mức
    i = 0
    while i < len(dong):
        j = i
        while j < len(dong) and isinstance(dong[j], str) and dong[j].startswith("|"):
            j += 1
        if j > i:
            trung.update(dict.fromkeys(range(i, j), _bien_gia_trung_ten(dong[i:j], nhan)))
            if _BANG_HE_SO_RE.match(dong[i]):
                he_so.update(dict.fromkeys(range(i, j), {t for d in dong[i:j] for t in re.findall(r"^\| `([^`\n]+)`", d)}))
            td = next((d for d in reversed(dong[max(0, i - 3):i]) if isinstance(d, str) and d.strip()), "")
            if td.startswith("*") and (co := set(re.findall(r"`(\w+)`", td)) & set(nhan)):
                da_neu.update(dict.fromkeys(range(i, j), co))
        i = max(j, i + 1)

    def _muc_ngan(d: str, k_dong: int) -> str:
        """`nhom_g=1` ⇒ «G1» khi tiêu đề bảng đã nêu tên biến (27/12/2026: «Nhóm eGFR theo KDIGO: G1» lặp ở mọi hàng và
        mọi cột của bảng chéo). Hàng mở bằng chính biến ấy, câu đã nêu tên biến rồi mới kể mức: cũng chỉ in nhãn mức."""
        co = set(da_neu.get(k_dong) or ())
        kep = d.startswith(DAU_XU_LY_DINH_TRUOC)
        co |= set(re.findall(r"`(\w+)`(?:: | vì )" if kep else r"^\| `(\w+)` \|", d)) & set(nhan)

        def _nhan_muc(m: "re.Match[str]") -> str:
            t = _nhan_gon((nhan[m[1]].get("ma") or {}).get(re.sub(r"[.,]0$", "", m[2])), 80) if m[1] in co else ""
            return (f"«{t}»" if kep else t) if t else m[0]

        return d if not co else re.sub(r"`(\w+)=([^`\n]+)`", _nhan_muc, d)

    def _mot(d: str, k_dong: int) -> str:
        if d.startswith("**`"):
            dau, sep, sau = d.partition("** ")  # mã phân tích và tên tệp trong backtick giữ nguyên
            return dau + sep + gon_ten_may_g7(sau, nhan)
        gia, mo_ho = trung.get(k_dong, ((), ()))
        d = _muc_ngan(_don_vi_trong_cau_g7(d, nhan), k_dong)
        m = re.match(r"^\| `([^`]+)` \|", d)
        if m and m.group(1) in bang1:
            b = m.group(1)
            muc, thieu = bang1[b]
            ma = (nhan.get(b) or {}).get("ma") or {}
            o = [x.strip() for x in d.strip().strip("|").split("|")]
            # 25/12/2026: biến từ ba lựa chọn được đổi sang chữ trước khi đếm nên mức đã là nhãn; bảng từng in «Nơi
            # phỏng vấn | 5 (25,0%)», không nói đếm nơi nào
            if muc is not None and str(muc) in map(str, ma.values()):
                ten = f"{_nhan_gon(nhan[b].get('nhan'))}: {_nhan_gon(muc, 80)}"
            else:
                ten = _ten_bien_doc_duoc(f"{b}={muc}" if muc is not None else b, nhan) or f"`{b}`"
            if thieu:
                ten += f" (thiếu {n_viet(thieu)})"
            return "| " + " | ".join([ten, *(_o_muc_bang1(x, ma) for x in o[1:])]) + " |"
        so_voi = "" if not m or k_dong not in he_so else (
            (_muc_so_voi(m.group(1), nhan) if m.group(1) not in gia else "")
            or (_muc_tham_chieu(m.group(1), he_so[k_dong], nhan, co_nguoi) if m.group(1) not in mo_ho and (
                m.group(1) not in nhan or m.group(1) in gia) else ""))
        # «`nhom` (mức 4 có 3 người…)»: nói mức nào, không in mã (27/12/2026)
        d = re.sub(r"(`(\w+)` \()mức (\S+)(?= có )", lambda k: k[1] + (f"mức «{_nhan_gon(muc, 80)}»" if (
            muc := ((nhan.get(k[2]) or {}).get("ma") or {}).get(re.sub(r"[.,]0$", "", k[3]))) else f"mức {k[3]}"), d)
        d = re.sub(r"`([^`\n]+)`", lambda k: QD.nhan_giua_cau(
            _ten_bien_doc_duoc(k.group(1), nhan, gia, mo_ho), k.string[:k.start()]) or k.group(0), d)
        if so_voi:
            dau, _, sau = d[2:].partition(" |")
            d = f"| {dau}{so_voi} |{sau}"
        d = re.sub(r"«(\w+)»", lambda k: f"«{_nhan_gon(nhan[k.group(1)].get('nhan'))}»" if k.group(1) in nhan
                   else k.group(0), d)
        # biến nhị phân phái sinh không có nhãn mã: tên biến đã gọi tên biến cố, «: mức 1» là chữ của máy (24/12/2026).
        # 27/12/2026: mẫu số nhỏ chỉ báo n/N thì câu mở bằng «Số người», trước đó để lộ «Số người dung_raasi = 1»
        return re.sub(r"^(Tỷ lệ|Số người) (\w+ (?:=|≥|≤|>|<) [^\s:]+):", lambda k: f"{k.group(1)} «" + re.sub(
            r": mức 1$", "", _ten_bien_doc_duoc(k.group(2), nhan) or k.group(2)) + "»:", d)

    return [_mot(d, k) if isinstance(d, str) else d for k, d in enumerate(dong)]


_TEN_MAY = r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+"
#: một phần của ngoặc đơn chỉ chứa tên máy («(xn_du_nhay_alb)», «(vao_truoc_0107 = 1)», «(biến phái sinh a, b)»)
_PHAN_TEN_MAY_RE = re.compile(rf"(?:trường |biến(?: phái sinh)? )?{_TEN_MAY}(?: ?(?:=|≥|≤|<|>) ?[\d.,]+)?")
_PHAN_SO_QUYET_DINH_RE = re.compile(r"quyết định [A-Z]\d+|\d{1,2}/\d{1,2}/\d{4}")


def bo_ngoac_ten_may_g7(van: str) -> str:
    """Bỏ ngoặc đơn chỉ gồm tên biến máy hoặc mã sổ quyết định; ngoặc có một phần nội dung khác thì giữ nguyên cả ngoặc."""
    def _thay(m: "re.Match[str]") -> str:
        phan = [x.strip() for x in re.split(r"[;,]", m.group(1)) if x.strip()]
        may = [x for x in phan if _PHAN_TEN_MAY_RE.fullmatch(x)]
        so = [x for x in phan if _PHAN_SO_QUYET_DINH_RE.fullmatch(x)]
        return "" if may and len(may) + len(so) == len(phan) else m.group(0)

    return re.sub(r"[ \t]*\(([^()\n]+)\)", _thay, van)


def gon_ten_may_g7(van: str, nhan: dict) -> str:
    """Lời mô tả phân tích của đặc tả G6 («Tỷ lệ xn_du — …(nhom_tuoi_65 = 1)»): bỏ ngoặc tên máy, tên biến đứng trần đổi
    sang «nhãn»; tên trong backtick và tên không có trong từ điển giữ nguyên."""
    # 24/12/2026: «Định nghĩa thay thế: ntprobnp_can2 thay ntprobnp» — tên biến không có dấu gạch dưới chỉ nhận ở chỗ này
    van = re.sub(r"(?<=\bthay )([a-z][a-z0-9]{2,})\b(?= —|[.;,)]|$)",
                 lambda k: f"«{_nhan_gon(nhan[k.group(1)].get('nhan'))}»" if k.group(1) in nhan else k.group(0),
                 van or "")
    phan = re.split(r"(`[^`\n]*`)", bo_ngoac_ten_may_g7(van))
    return "".join(x if x.startswith("`") else re.sub(
        rf"(?<![\w/.«-]){_TEN_MAY}(?![\w/»-])",
        lambda k: f"«{_nhan_gon(nhan[k.group(0)].get('nhan'))}»" if k.group(0) in nhan else k.group(0), x) for x in phan)


def _menh_de_dau_g7(t: str) -> str:
    """Mệnh đề đầu của lời mô tả: cắt ở dấu «;» đầu tiên NGOÀI ngoặc; mọi dấu «;» đều trong ngoặc thì bỏ cụm ngoặc đó
    (27/12/2026: cắt giữa ngoặc làm tên hình còn dấu mở ngoặc không có dấu đóng)."""
    sau = 0
    for i, c in enumerate(t):
        sau += (c in "([«") - (c in ")]»")
        if c == ";" and sau <= 0:
            return t[:i].rstrip()
    return re.sub(r"\s*\((?=[^()]*;)[^()]*\)", "", t).rstrip()


def gon_chu_thich_hinh_g7(dong: list, nhan: dict, dai: int = 180) -> list:
    """Chú thích hình: đổi tên máy sang nhãn; lời mô tả phân tích dài thì giữ mệnh đề đầu (đặc tả MT3 của BTM dài hơn
    1.000 ký tự — phần còn lại đã nằm ở §5 Phương pháp phân tích và tiêu đề phân tích của mục Kết quả)."""
    def _gon(t: str) -> str:
        t = gon_ten_may_g7(t, nhan)
        dau, sep, cuoi = t.partition(" — ")
        if len(dau) > dai and ";" in dau:
            dau = _menh_de_dau_g7(dau)
        return dau + sep + cuoi

    ra = []
    for d in dong:
        m = re.fullmatch(r"!\[(.*)\]\(([^()\s]+)\)", d) if isinstance(d, str) else None
        if m:
            ra.append(f"![{_gon(m.group(1))}]({m.group(2)})")
        elif isinstance(d, str) and re.fullmatch(r"\*\*Hình \d+\. .*\*\*", d):
            ra.append(f"**{_gon(d[2:-2])}**")
        else:
            ra.append(d)
    return ra


#: SAP nói thẳng bảng kết quả không trình bày hệ số của biến điều chỉnh (tránh «sai lầm Bảng 2»)
_CHI_PHOI_NHIEM_RE = re.compile(r"không trình bày [^.;:]{0,30}các biến điều chỉnh", re.IGNORECASE)


def chi_trinh_bay_phoi_nhiem_g7(out_dir: Path, study: str) -> bool:
    """SAP đã khoá (qua hợp đồng máy đọc) có cấm trình bày hệ số của biến điều chỉnh không (22/12/2026, L34)."""
    hd = _hop_dong_sap(Path(out_dir), study)
    return bool(hd and _CHI_PHOI_NHIEM_RE.search(json.dumps(hd.get("noi_dung") or {}, ensure_ascii=False)))


def loc_phoi_nhiem_g6(tt: dict) -> dict:
    """Tóm tắt G6 chỉ còn hệ số của PHƠI NHIỄM ở các bảng mô hình có hiệp biến; tên biến điều chỉnh để ở `bien_dieu_chinh`
    cho câu ghi chú. Phân tích không khai phơi nhiễm, không hiệp biến, hoặc không thấy hàng phơi nhiễm ⇒ giữ nguyên."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    g, cov = str(dt.get("group") or ""), [str(c) for c in dt.get("covariates") or []]
    if not g or not cov:
        return tt

    def _loc(ds: Any) -> Any:
        giu = [r for r in ds if isinstance(r, dict) and (str(r.get("variable")) == g
                                                         or str(r.get("variable")).startswith(g + "_"))]
        return giu or ds

    moi = dict(tt)
    for k in _KHOA_BANG_HE_SO:
        mh = tt.get(k)
        if not isinstance(mh, dict) or not isinstance(mh.get("results"), list):
            continue
        moi[k] = {**mh, "results": _loc(mh["results"])}
        pp = mh.get("po_tung_phan")
        if isinstance(pp, dict) and isinstance(pp.get("results"), list):
            moi[k]["po_tung_phan"] = {**pp, "results": _loc(pp["results"])}
        if len(moi[k]["results"]) < len(mh["results"]):
            moi["bien_dieu_chinh"] = cov
    return moi


def _dong_bien_dieu_chinh(tt: dict) -> list[str]:
    ds = tt.get("bien_dieu_chinh") or []
    return ["", "Theo SAP bảng chỉ trình bày phơi nhiễm; mô hình hiệu chỉnh theo: "
                + "; ".join(f"`{_mot_dong(c, 80)}`" for c in ds) + ".  "] if ds else []


TEP_SO_DO_LUONG_G7 = "SO_DO_LUONG_{study}.csv"   # = hinh_g6.TEP_LUONG — sổ sàng lọc do nghiên cứu viên điền


def _dong_so_do_luong_g7(out_dir: Path, study: str) -> list:
    """Các dòng của sổ sàng lọc `SO_DO_LUONG_<mã>.csv`."""
    with (Path(out_dir) / TEP_SO_DO_LUONG_G7.format(study=study)).open(encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "") for k, v in r.items() if k} for r in csv.DictReader(f)]


def mat_na_g7(out_dir: Path, study: str) -> dict:
    """Quy tắc công bố ô nhỏ của SAP và mặt nạ chung cho số luồng, số tiếp cận (`che_o_nho.mat_na`) — bộ dựng câu văn,
    bảng, hình và cổng G7 cùng gọi hàm này."""
    return CON.mat_na(Path(out_dir), study, (_so_do_luong_goc_g7(out_dir, study) or {}).get("nhanh"))


def doc_so_do_luong_g7(out_dir: Path, study: str) -> Optional[dict]:
    """Sổ sàng lọc cho BẢN CÔNG BỐ: `_so_do_luong_goc_g7`, và khi SAP ghi quy tắc ô nhỏ (23/12/2026) thì hộp dưới k người
    đã gộp hoặc che — ô che mang `che_o_nho.SoChe`, không còn số thật, nên mọi khối đọc sổ này đều in bản đã che. `con`:
    hộp che rồi vẫn tính ngược được từ các hộp khác."""
    k = _so_do_luong_goc_g7(out_dir, study)
    mn = mat_na_g7(out_dir, study)["luong"] if k else None
    return {**k, "nhanh": CON.luong_viet_van(mn["nhanh"]), "con": mn["con"]} if mn and mn["nhat_ky"] else k


def _so_do_luong_goc_g7(out_dir: Path, study: str) -> Optional[dict]:
    """Sổ sàng lọc `SO_DO_LUONG_<mã>.csv` DÙNG ĐƯỢC cho chương Kết quả (22/11/2026) — chỉ khi MỌI hộp đã có số và bộ kiểm
    số học dùng chung với hình G6 (`bieu_do_bao_cao.kiem_so_hoc_luong`) không báo lỗi; trả {"nhanh": …} của bộ kiểm đó.
    Vắng tệp, còn ô trống, sai dạng hay lệch số học ⇒ None: chương Kết quả giữ nguyên ô chờ số (không viết số dở dang).
    Đề tài thật: số do nghiên cứu viên điền từ sổ sàng lọc; máy chỉ chép, không tính lại."""
    p = Path(out_dir) / TEP_SO_DO_LUONG_G7.format(study=study)
    if not p.is_file():
        return None
    try:
        dong = _dong_so_do_luong_g7(out_dir, study)
        if not dong or any(not str(r.get("n") or "").strip() for r in dong):
            return None
        import bieu_do_bao_cao as BB  # noqa: PLC0415 — chỉ nạp khi có sổ

        k = BB.kiem_so_hoc_luong(dong)
    except Exception:  # noqa: BLE001 — sổ hỏng/thiếu cột/thiếu thư viện ⇒ không dùng (fail-closed về ô chờ số)
        return None
    return k if not k.get("loi") and k.get("nhanh") else None


def _noi_va(ds: list) -> str:
    return ds[0] if len(ds) == 1 else ", ".join(ds[:-1]) + " và " + ds[-1]


def _cau_buoc_luong(b: dict, dv: str) -> str:
    """Một câu cho một hộp: hộp chính «<tên>: n người.»; hộp loại kèm lý do có số (bỏ lý do 0) — STROBE 13b, CONSORT
    22b; hộp loại bằng 0 ⇒ «không có người nào» (không bỏ hộp: người đọc phải thấy đã xét bước đó). Số người theo K11
    (`n_viet` — từ 5 chữ số nhóm nghìn: 06/12/2026 trọn vòng IPTW, khung chọn mẫu 10087 người in không nhóm nghìn)."""
    if b["loai"] == "chinh":
        return f"{b['buoc']}: {n_viet(b['n'])}{dv}."
    if b["n"] == 0:  # 05/12/2026: đúng đơn vị của sổ («không có điểm thời gian nào» cho ITS)
        return f"{b['buoc']}: không có{dv} nào."
    ly = [d for d in b.get("ly_do") or [] if d["n"] is None or d["n"] > 0]   # n None: lý do chỉ kể tên (che ô nhỏ)
    return (f"{b['buoc']}: {n_viet(b['n'])}{dv}"
            + (", vì " + _noi_va([_ha_chu_dau(d["ly_do"]) if d["n"] is None else
                                  f"{_ha_chu_dau(d['ly_do'])} ({n_viet(d['n'])})" for d in ly]) if ly else "") + ".")


def _nhan_nhanh_luong_g7(out_dir: Path, mac_dinh: str = "nhóm") -> str:
    """Tên gọi nhánh của sổ sàng lọc theo biến thể G1 («trình tự» cho bắt chéo); không khai ⇒ `mac_dinh` («nhóm»; ITS
    «giai đoạn» — `don_vi_tuyen_chon_g7`)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return str(BTTK.ban_thao_g7(_doc_meta_g7(out_dir), "nhan_nhanh_luong") or mac_dinh)


def _don_vi_luong_g7(out_dir: Path, mac_dinh: Optional[str] = None) -> Optional[str]:
    """Đơn vị đếm của §1 Tuyển chọn theo biến thể G1 (10/12/2026 — ngẫu nhiên Mendel đếm SNP của luồng chọn biến công
    cụ, bản thảo cũ in «152 người» cho 152 SNP); không khai ⇒ `mac_dinh` (ITS «điểm thời gian», còn lại «người»)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return BTTK.ban_thao_g7(_doc_meta_g7(out_dir), "don_vi_luong") or mac_dinh


def _cau_phan_bo_luong_g7(out_dir: Path) -> str:
    """Động từ của câu phân bổ trong §1 Tuyển chọn theo biến thể G1 (bậc thang: người tham gia «được tuyển theo lịch
    chuyển đã phân bổ ngẫu nhiên của cụm» — không phải «được phân bổ ngẫu nhiên»; 23/12/2026: ngẫu nhiên theo cụm song
    song cũng vậy); không khai ⇒ khuôn RCT song song."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    meta = _doc_meta_g7(out_dir)
    if BTTK.ngau_nhien_theo_cum(meta):
        return BTTK.RCT_THEO_CUM["cau_phan_bo_luong"]
    return str(BTTK.ban_thao_g7(meta, "cau_phan_bo_luong") or "được phân bổ ngẫu nhiên")


def _cau_cuoi_luong_g7(out_dir: Path, k: Optional[dict]) -> list:
    """Câu đứng sau các con số của đoạn tuyển chọn khi thiết kế cần nói rõ đang đếm gì (`ban_thao_g7.cau_cuoi_luong` của
    sổ biến thể — ca–thuần tập lồng: một người có thể vào nhiều bộ ghép); thiết kế khác, hoặc sổ sàng lọc chưa dùng
    được (`k` rỗng: đoạn còn là chỗ trống, chưa có con số nào để giải thích) ⇒ []."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    cau = BTTK.ban_thao_g7(_doc_meta_g7(out_dir), "cau_cuoi_luong") if k else None
    return [f"{cau}  "] if cau else []


def khoi_tuyen_chon_g7(k: Optional[dict], design_code: str, don_vi: Optional[str] = None,
                       nhan_nhanh: str = "nhóm", cau_phan_bo: str = "được phân bổ ngẫu nhiên") -> list:
    """Khối §1 Tuyển chọn từ sổ sàng lọc đã kiểm (22/11/2026 — STROBE 2007 13a/13b; CONSORT 2025 22a/22b; STARD 2015 19;
    PRISMA 2020 16a). Trước đây chương Kết quả luôn là «Sàng lọc: N = ___; Đủ tiêu chí: N = ___» dù sổ đã đủ số và khớp
    số học. Chép đúng số của sổ; tên nhánh là tên nhóm có nghĩa («Can thiệp», «Ca bệnh» — không phải mã 0/1). RCT có câu
    phân bổ ngẫu nhiên theo nhóm; mọi thiết kế có câu số được đưa vào phân tích (theo nhóm khi có nhánh).
    `nhan_nhanh` (05/12/2026): nhánh của ITS là GIAI ĐOẠN trước/sau mốc can thiệp của cùng một chuỗi, không phải nhóm."""
    if not k:
        return []
    nhanh = k["nhanh"]
    tong_quan = design_code in ("sr_ma", "dta_ma")
    # 05/12/2026: `don_vi` — ITS đếm điểm thời gian (sổ khớp N của G6 = số điểm của chuỗi), không đếm người
    dv = "" if tong_quan else f" {don_vi or 'người'}"
    # 05/12/2026 (chip K18 biến thể — CONSORT crossover 2019 13a): nhánh của sổ bắt chéo là TRÌNH TỰ, không phải nhóm
    # (mỗi người nhận cả hai can thiệp) — nhãn nhánh lấy từ sổ biến thể (`ban_thao_g7.nhan_nhanh_luong`)
    nn = str(nhan_nhanh or "nhóm")
    # 05/12/2026 (CONSORT-SW 13a): thử nghiệm bậc thang ngẫu nhiên hoá CỤM — người tham gia được tuyển vào điều kiện
    # của cụm theo lịch đã phân bổ (`ban_thao_g7.cau_phan_bo_luong` của sổ biến thể)
    pb = str(cau_phan_bo or "được phân bổ ngẫu nhiên")
    chung = nhanh.get("", [])
    ten_nhanh = [t for t in nhanh if t]
    ra: list = []
    if chung:
        ra.append(" ".join(_cau_buoc_luong(b, dv) for b in chung) + "  ")

    def _cuoi(buoc: list) -> Optional[dict]:
        return next((b for b in reversed(buoc) if b["loai"] == "chinh"), None)

    if ten_nhanh:
        dau = {t: next((b for b in nhanh[t] if b["loai"] == "chinh"), None) for t in ten_nhanh}
        goc = _cuoi(chung)
        if design_code == "rct" and goc and all(dau.values()):
            ra.append(f"{n_viet(goc['n'])} người {pb}: "
                      + _noi_va([f"{n_viet(dau[t]['n'])} người vào {nn} {_ha_chu_dau(t)}" for t in ten_nhanh])
                      + ".  ")
        for t in ten_nhanh:
            ra.append(f"*{CTB.hoa_dau(nn)} {_ha_chu_dau(t)}:* "
                      + " ".join(_cau_buoc_luong(b, dv) for b in nhanh[t]) + "  ")
        mat = [b["n"] for t in ten_nhanh for b in nhanh[t]
               if b["loai"] != "chinh" and b["buoc"].casefold().startswith("mất theo dõi")]
        if design_code == "rct" and mat and all(n == 0 for n in mat):
            ra.append(f"Không có người mất theo dõi hoặc ngừng can thiệp ở {nn} nào.  ")
        cuoi = {t: _cuoi(nhanh[t]) for t in ten_nhanh}
        if all(cuoi.values()):
            ra.append(f"{n_viet(sum(b['n'] for b in cuoi.values()))}{dv} được đưa vào phân tích ("
                      + ", ".join(f"{n_viet(cuoi[t]['n'])}{dv} ở {nn} {_ha_chu_dau(t)}" for t in ten_nhanh)
                      + ").  ")
    elif _cuoi(chung):
        b = _cuoi(chung)
        # 22/11/2026 chiều (PRISMA 2020 mục 16a): hộp đầu của sổ là số bản ghi tìm được — nêu thành câu «xác định được
        # N bản ghi» (nhãn hộp «Bản ghi xác định…: N» không cho người đọc/K18 thấy N là số bản ghi tìm được)
        dau = chung[0] if chung and chung[0]["loai"] == "chinh" and chung[0] is not b else None
        ra.append((f"Xác định được {n_viet(dau['n'])} bản ghi qua tìm kiếm; " if tong_quan and dau else "")
                  + f"{n_viet(b['n'])} nghiên cứu được đưa vào tổng quan.  " if tong_quan
                  else f"{n_viet(b['n'])}{dv} được đưa vào phân tích.  " if b["buoc"].casefold().startswith("đưa vào")
                  else f"{n_viet(b['n'])}{dv} ở bước cuối ({_ha_chu_dau(b['buoc'])}).  ")
    if k.get("con"):
        ra.append(CON.o_cho("hộp «" + "», «".join(k["con"]) + "» của sơ đồ luồng vẫn tính ngược được từ các hộp khác")
                  + "  ")
    return ra


#: 24/12/2026: SAP của thử nghiệm giai thừa viết «Mọi người được ngẫu nhiên hoá, phân tích theo nhóm … (ITT)»; chỉ dò chữ
#: ITT ở đầu câu thì 60/736 người vắng mặt mà bài vẫn ghi «không có thay đổi nào so với đề cương»
_MOI_NGUOI_NN = r"(?:mọi|tất cả|toàn bộ)(?: những)? người(?: tham gia| bệnh)?(?: đã)?(?: được)? (?:ngẫu nhiên hoá|phân bổ)"
_ITT_SAP = re.compile(r"\W*(?:ITT\b|(?:phân tích )?theo ý định điều trị|ý định điều trị|intention[- ]to[- ]treat|"
                      + _MOI_NGUOI_NN + ")", re.IGNORECASE)
_ITT_SUA_DOI = re.compile(r"\W*(?:ITT|ý định điều trị|intention[- ]to[- ]treat)\W{0,3}(?:có )?(?:điều chỉnh|sửa đổi|hiệu chỉnh|"
                          r"rút gọn|modified)|\W*" + _MOI_NGUOI_NN + r"(?: ngẫu nhiên)?,? (?:và|có|đã nhận|nhận)\b", re.IGNORECASE)


def lech_quan_the_itt_g7(out_dir: Path, study: str, design_code: Optional[str] = None) -> Optional[dict]:
    """Thử nghiệm ngẫu nhiên mà SAP §4 chốt quần thể CHÍNH là ý định điều trị nhưng số người đưa vào phân tích ít hơn số
    người đã phân bổ (23/12/2026 — đọc bản thảo giả lập như phản biện: 234 người phân bổ, 218 người phân tích, bài vẫn
    viết «không có thay đổi nào so với đề cương» và mọi cổng xanh). CONSORT 2025 mục 21b, 22a, 10. Đọc hợp đồng SAP và
    sổ sàng lọc GỐC đã kiểm số học. Trả {phan_bo, phan_tich, ngoai, che}; `che` = quy tắc ô nhỏ đã gộp hoặc che ít nhất
    một hộp nên không nêu số người bị loại. Không lệch, ITT điều chỉnh (định nghĩa riêng), hoặc chưa có sổ ⇒ None."""
    import hop_dong_sap as HD  # noqa: PLC0415

    if design_code is None:
        import gate_contract as GC  # noqa: PLC0415

        design_code = GC.resolve_design_code(Path(out_dir))[0]
    if design_code != "rct":
        return None
    qt = HD.nhan_tho(_hop_dong_sap(Path(out_dir), study), 4, "Quần thể phân tích CHÍNH")
    if not _ITT_SAP.match(qt or "") or _ITT_SUA_DOI.match(qt or ""):
        return None
    goc = ((_so_do_luong_goc_g7(Path(out_dir), study) or {}).get("nhanh") or {})
    hop = [[b for b in ds if b["loai"] == "chinh"] for t, ds in goc.items() if t]
    if not hop or not all(hop):
        return None
    phan_bo, phan_tich = sum(int(h[0]["n"]) for h in hop), sum(int(h[-1]["n"]) for h in hop)
    if phan_tich >= phan_bo:
        return None
    viet = ((doc_so_do_luong_g7(Path(out_dir), study) or {}).get("nhanh") or {})
    return {"phan_bo": phan_bo, "phan_tich": phan_tich, "ngoai": phan_bo - phan_tich,
            "che": {t: [(b["buoc"], str(b["n"])) for b in ds] for t, ds in viet.items()}
            != {t: [(b["buoc"], str(b["n"])) for b in ds] for t, ds in goc.items()}}


def cau_lech_itt_g7(lech: Optional[dict]) -> str:
    """Câu khai chỗ lệch của `lech_quan_the_itt_g7` — chỉ nêu dữ kiện, không nêu lý do (lý do do tác giả khai)."""
    if not lech:
        return ""
    if lech["che"]:
        return ("một số người đã phân bổ không có trong tập phân tích (số không nêu theo quy tắc công bố của kế hoạch phân "
                "tích)")
    ty_le = f"{100 * lech['ngoai'] / lech['phan_bo']:.1f}".replace(".", ",")
    return (f"{n_viet(lech['ngoai'])} trong {n_viet(lech['phan_bo'])} người đã phân bổ ({ty_le}%) không có trong tập "
            "phân tích")


def khoi_lech_itt_g7(out_dir: Path, study: str, design_code: str) -> list:
    """Câu của mục Tuyển chọn khi tập phân tích hẹp hơn quần thể ý định điều trị đã chốt; không lệch ⇒ []."""
    lech = lech_quan_the_itt_g7(out_dir, study, design_code)
    return [f"Kế hoạch phân tích chốt quần thể chính theo ý định điều trị, tức mọi người đã phân bổ; {cau_lech_itt_g7(lech)}, nên "
            "kết quả chính là của những người còn lại, xếp theo nhóm đã phân bổ, chưa phải phân tích ý định điều trị đầy đủ.  "
            ] if lech else []


def khoi_rut_lui_theo_gioi_g7(out_dir: Path, study: str, design_code: str, nhan_nhanh: str = "nhóm") -> list:
    """Câu của mục Tuyển chọn nêu số người mất theo dõi hoặc ngừng tham gia theo giới tính (26/12/2026, SAGER 2016 B1.7c) —
    chỉ thử nghiệm, kể cả không ngẫu nhiên (định nghĩa ICMJE), mà SAP §7 định trước phân nhóm nam, nữ. Sổ dòng người không
    tách giới tính, nên số do tác giả khai ở `gate_params.G7.withdrawals_by_sex` và phải cộng khớp với sổ. Chưa khai ⇒ ô
    chờ, chỉ khi đợt chuẩn đã có hiệu lực; khai lệch sổ ⇒ ô chờ nêu chỗ lệch."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import gioi_tinh_sager as GTS  # noqa: PLC0415
    import hop_dong_sap as HD  # noqa: PLC0415
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    out_dir = Path(out_dir)
    meta = _doc_meta_g7(out_dir)
    so = _so_do_luong_goc_g7(out_dir, study) if BTTK.phan_loai_de_tai(meta, design_code)[0] else None
    if not so or GTS.phan_nhom_trong(HD.dong(_hop_dong_sap(out_dir, study), 7)) is None:
        return []
    g7 = (meta.get("gate_params") or {}).get("G7") or {}
    kq = GTS.rut_lui(so["nhanh"], g7.get(GTS.KHOA_RUT_LUI))
    if "so" in kq:
        qt = CON.doc_quy_tac_de_tai(out_dir, study)
        return [GTS.cau_rut_lui({f"{nhan_nhanh} {_ha_chu_dau(t)}" if t else "": c for t, c in kq["so"].items()},
                                qt["nguong"] if qt["trang_thai"] == CON.CO else None) + "  "]
    can = "số nam và số nữ mất theo dõi hoặc ngừng tham gia ở từng nhóm"
    if kq.get("lech"):
        return [_o_can(f"{can}: {kq['lech']}") + "  "]
    return [_o_can(can) + "  "] if kq.get("thieu") and not KCM.cho_dot_chuan(GTS.CHUAN) else []


def han_che_lech_itt_g7(out_dir: Path, study: str) -> list:
    """Câu cuối §5 Hạn chế khi tập phân tích hẹp hơn quần thể ý định điều trị đã chốt (CONSORT 2025 mục 30: nguồn sai
    lệch). Trước 23/12/2026 chỗ lệch chỉ có ở Tuyển chọn và Phương pháp, Bàn luận không nhắc. Không lệch ⇒ []."""
    cau = cau_lech_itt_g7(lech_quan_the_itt_g7(out_dir, study, "rct"))
    return [f"{CTB.hoa_dau(cau)}, nên phân tích chính không giữ trọn sự cân bằng của phân bổ ngẫu nhiên: nếu những "
            "người này khác người còn lại về kết cục thì ước lượng có sai lệch, theo cả hai hướng.  "] if cau else []


_HOP_TUYEN_VAO = re.compile(r"\btuyển vào|phân bổ", re.IGNORECASE)
_DA_BAN_HAO_HUT = re.compile(r"hao hụt|bỏ cuộc|mất (?:theo dõi|liên lạc|dấu)|không (?:có trong|vào|được) (?:tập )?phân tích|"
                             r"ngừng (?:tham gia|sớm|giữa chừng)|không hoàn thành", re.IGNORECASE)


def han_che_hao_hut_g7(out_dir: Path, study: str, da_viet: str = "") -> list:
    """Câu Hạn chế cho thử nghiệm mà quần thể chính KHÔNG phải ý định điều trị (loạt n-của-1 chỉ gồm người đủ mọi chu
    kỳ): 48 người vào loạt, 33 người được phân tích mà bài không nhắc ở Bàn luận (24/12/2026). Thử nghiệm theo ý định
    điều trị đã có `han_che_lech_itt_g7`. Tác giả đã bàn, không hao hụt, chưa có sổ ⇒ []. Ô bị che ⇒ câu không nêu số."""
    if _DA_BAN_HAO_HUT.search(str(da_viet or "")) or lech_quan_the_itt_g7(out_dir, study, "rct"):
        return []
    def _hop(so: Optional[dict]) -> list:
        nhanh = (so or {}).get("nhanh") or {}
        ds = [[b for b in v if b["loai"] == "chinh"] for t, v in nhanh.items() if t or len(nhanh) == 1]
        ds = [v[next((i for i, b in enumerate(v) if _HOP_TUYEN_VAO.search(b["buoc"])), len(v)):] for v in ds]
        return [(v[0]["n"], v[-1]["n"]) for v in ds if len(v) > 1]

    goc, viet = _hop(_so_do_luong_goc_g7(Path(out_dir), study)), _hop(doc_so_do_luong_g7(Path(out_dir), study))
    vao, ra = (sum(int(h[i]) for h in goc) for i in (0, 1))
    if ra >= vao:
        return []
    ty_le = f"{100 * (vao - ra) / vao:.1f}".replace(".", ",")
    so = f"{n_viet(vao - ra)} trong {n_viet(vao)} người đã tuyển vào ({ty_le}%)" if goc == viet else "Một số người đã tuyển vào"
    return [f"{so} không có trong phân tích chính; nếu những người này khác người còn lại về đáp ứng thì ước lượng có sai "
            "lệch, chưa rõ theo hướng nào.  "]


#: lý do loại của sổ sàng lọc nghĩa là «đã vào nghiên cứu nhưng không đủ số liệu để phân tích»
_KHONG_BIET_KET_CUC = re.compile(r"(?:thiếu|không có|không đo được) (?:dữ liệu )?(?:về )?kết cục|mất (?:theo dõi|liên lạc|dấu)|"
                                 r"(?:không (?:làm|có)|thiếu) tiêu chuẩn tham chiếu|kết quả không xác định|"
                                 r"thiếu (?:biến|chỉ báo|hiệp biến)\b", re.IGNORECASE)
_DA_BAN_THIEU_KET_CUC = re.compile(r"kết cục (?:bị )?thiếu|" + _KHONG_BIET_KET_CUC.pattern, re.IGNORECASE)


def han_che_thieu_ket_cuc_g7(out_dir: Path, study: str, da_viet: str = "") -> list:
    """Câu cuối §5 Hạn chế khi sổ sàng lọc có người bị loại vì không biết kết cục (STROBE mục 19, TRIPOD+AI, STARD): bao
    nhiêu người, vì sao, ảnh hưởng thế nào. 24/12/2026: bài dự báo loại 66 người «thiếu kết cục» mà Hạn chế im lặng; chỉ
    thử nghiệm ngẫu nhiên có câu này (`han_che_lech_itt_g7`). Tác giả đã bàn, hoặc không có ai như vậy ⇒ []."""
    if _DA_BAN_THIEU_KET_CUC.search(da_viet or ""):
        return []
    nhanh = [ds for ds in ((doc_so_do_luong_g7(Path(out_dir), study) or {}).get("nhanh") or {}).values() if ds]
    ly = [d for ds in nhanh for b in ds if b["loai"] == "loai" for d in b.get("ly_do") or []
          if _KHONG_BIET_KET_CUC.search(str(d["ly_do"])) and (d["n"] is None or d["n"] > 0)]
    if not ly:
        return []
    cuoi = [next((b["n"] for b in reversed(ds) if b["loai"] == "chinh"), None) for ds in nhanh]
    ten = _noi_va(list(dict.fromkeys(_ha_chu_dau(d["ly_do"]) for d in ly)))
    so = "Một số người đã được tuyển"
    if all(type(n) is int for n in [*(d["n"] for d in ly), *cuoi]):
        n = sum(d["n"] for d in ly)
        tong = n + sum(cuoi)
        ty_le = f"{100 * n / tong:.1f}".replace(".", ",")
        so = f"{n_viet(n)} trong {n_viet(tong)} người đã qua các bước chọn khác ({ty_le}%)"
    return [f"{so} không được phân tích vì {ten}; nếu những người này khác người còn lại thì ước lượng có sai lệch, chưa rõ "
            "theo hướng nào.  "]


#: lời bàn về nhiều phép so sánh mà tác giả đã tự viết — có rồi thì máy không thêm câu thứ hai
_DA_BAN_DA_SO_SANH = re.compile(r"đa (?:so sánh|kiểm định)|nhiều (?:phép )?(?:so sánh|kiểm định|phép kiểm)|multiplicity", re.IGNORECASE)


def han_che_da_so_sanh_g7(out_dir: Path, da_viet: str = "") -> list:
    """Câu cuối §5 Hạn chế về nhiều phép so sánh (CONSORT 2025 mục 30, STROBE mục 20), dựng từ khối `da_so_sanh` của G6.

    24/12/2026 (giả lập thử nghiệm ngẫu nhiên trên bản có so sánh phân nhóm): G6 ghi sẵn phân tích nào có p mà không hiệu
    chỉnh, Kết quả dán nhãn thăm dò từng phân tích, còn Hạn chế không nhắc nên cổng G7 chặn cả bài. Tác giả đã bàn
    (`da_viet`) hoặc không phân tích thăm dò nào có p ⇒ []."""
    cm = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    dss = cm.get("da_so_sanh") if isinstance(cm.get("da_so_sanh"), dict) else {}
    tham_do = set(dss.get("tham_do") or [])
    if not tham_do or _DA_BAN_DA_SO_SANH.search(str(da_viet or "")):
        return []
    loai: list[str] = []
    for pt in cm.get("phan_tich") or []:
        if not isinstance(pt, dict) or pt.get("id") not in tham_do:
            continue
        ten = ("phân tích phân nhóm" if pt.get("vai") == "nhom_con" else
               "so sánh tác hại" if re.match(r"\s*tác hại", str(pt.get("mo_ta") or ""), re.IGNORECASE) else
               "phân tích kết cục phụ")
        if ten not in loai:
            loai.append(ten)
    if not loai:
        return []
    truoc = "Ngoài các phân tích đã hiệu chỉnh đa so sánh, " if dss.get("trang_thai") == "DA_HIEU_CHINH" else ""
    ten = _noi_va(loai)
    return [f"{truoc}{ten if truoc else CTB.hoa_dau(ten)} không được hiệu chỉnh đa so sánh; khi làm nhiều phép so sánh, "
            "một giá trị p nhỏ có thể xuất hiện do ngẫu nhiên, nên các kết quả này chỉ để tạo giả thuyết.  "]


def _cap_nhom_so_sanh(bien: Any, ma_nhom: Any) -> str:
    """« của nhóm `1` so với nhóm `0`» theo mã trong tên hệ số («nhom_2» ⇒ mức 2; tên trần ⇒ mã lớn so với mã nhỏ); không
    đúng hai nhóm có mã số ⇒ '' (không đoán chiều)."""
    ma = sorted(str(k) for k in (ma_nhom or {}))
    if len(ma) != 2 or not all(re.fullmatch(r"\d+(?:\.0)?", k) for k in ma):
        return ""
    muc = next((k for k in ma if str(bien or "").endswith(f"_{k}")), ma[1])
    return f" của nhóm `{muc}` so với nhóm `{next(k for k in ma if k != muc)}`"


def cau_ket_cuc_phu_g7(out_dir: Path, da_viet: str = "", nhan_nhom: Optional[dict] = None) -> list:
    """Câu cuối §1 Bàn luận của thử nghiệm: kết cục phụ định trước có p < 0,05 mà lời bàn chưa nhắc tới.

    24/12/2026 (đọc bài không kém hơn): huyết áp tâm thu của nhóm can thiệp cao hơn 4,4 mmHg (p < 0,001), Bàn luận im
    lặng. Bỏ qua một kết cục phụ bất lợi là một dạng nói quá, và không cổng nào thấy. Máy chỉ nêu có khác biệt, ước lượng và
    việc đọc cùng kết cục chính; chiều nào có lợi là lời của tác giả. Ước lượng mô tả, không KTC (quy tắc ít cụm) ⇒ bỏ."""
    cm = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    nhom_chinh = _bien_nhom(_doc_json_g7(Path(out_dir) / "G6_analysis_summary.json"))
    da, y = " ".join(str(da_viet or "").casefold().split()), []
    for x in cm.get("phan_tich") or []:
        if not isinstance(x, dict) or x.get("vai") != "phu" or _la_ton_hai(x) or x.get("trang_thai") != "DA_CHAY":
            continue
        ten = _ha_chu_dau(_mot_dong(str(x.get("mo_ta") or ""), 160).split(" — ")[0]).rstrip(". ")
        ul = x.get("uoc_luong") if isinstance(x.get("uoc_luong"), dict) else {}
        r = next((ul[k] for k in ("poisson_pr", "da_bien", "thu_tu") if isinstance(ul.get(k), dict)), {})
        nhan, v = next(((n, r[k]) for k, n in (("PR_adj", "RR"), ("OR_adj", "OR"), ("OR", "OR"), ("beta", "β"))
                        if isinstance(r.get(k), (int, float))), ("", None))
        if nhan == "β":  # hai nhóm thử nghiệm ⇒ chênh lệch trung bình; `chi_bien_nhom`: mô hình không có hiệp biến
            tt = _tom_tat_phan_tich_g7(out_dir, cm, x.get("id"))
            hai = so_sanh_hai_nhom_g7(tt) or bool(_cap_nhom_so_sanh(r.get("variable"), nhan_nhom))
            nhan = "hiệu số trung bình" + ("" if r.get("chi_bien_nhom") else " hiệu chỉnh") if hai else ten_he_so_g7(tt)
        ci, p = r.get("CI_95"), r.get("p")
        bien = str(r.get("variable") or "")
        if nhom_chinh and bien != nhom_chinh and not bien.startswith(f"{nhom_chinh}_"):
            continue  # phép so sánh của biến khác (yếu tố thứ hai của thiết kế giai thừa), không phải hai nhóm thử nghiệm
        if (not ten or ten.casefold() in da or v is None or r.get("khong_ktc") or r.get("chi_mo_ta")
                or not (isinstance(ci, (list, tuple)) and len(ci) == 2 and None not in ci)
                or not (isinstance(p, (int, float)) and p < 0.05)):
            continue
        lo, hi = (hien_so_g6(_so_g6(c)) for c in ci)
        y.append(f"{ten} ({nhan}{_cap_nhom_so_sanh(r.get('variable'), nhan_nhom)} = {hien_so_g6(_so_g6(v))}; 95% CI {lo}"
                 f"{' đến ' if '-' in lo[:1] + hi[:1] else '–'}{hi})")
    return gan_ten_nhom([f"Kết cục phụ khác nhau giữa hai nhóm: {'; '.join(y)}. Kết quả này phải đọc cùng kết cục chính khi "
                         f"cân nhắc áp dụng. {NHAN_DOI_CHIEU_G6}  "], nhan_nhom) if y else []


#: đầu câu đối chiếu độ nhạy; bản sạch (`ban_nop_g7`) dùng để giữ câu này ở phần chính của Kết quả
DAU_DOI_CHIEU_DO_NHAY = "Đối chiếu với phân tích chính: "


def _doi_chieu_do_nhay_g7(out_dir: Path, study: str) -> dict:
    """`so_sanh_phan_nhom.doi_chieu_do_nhay` trên chỉ mục G6; giả thuyết so với biên (không kém hơn, tương đương) ⇒ {}."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    if (_sap_tom_tat(Path(out_dir), study).get("loai_gia_thuyet") or "") in _KHUNG_GIA_THUYET_VI:
        return {}
    cm = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    return SPN.doi_chieu_do_nhay(_phan_tich_dac_ta_g7(Path(out_dir)), cm.get("phan_tich") or [])


def so_do_nhay_khac_g7(dc: dict) -> int:
    """Số PHÂN TÍCH độ nhạy khác phía; một phân tích có thể khác ở nhiều cặp so sánh (hai yếu tố của giai thừa)."""
    return len({x["id"] for x in dc.get("khac") or []})


def _gia_tri_khong_g7(out_dir: Path) -> str:
    """Tên gọi giá trị trung tính của thước đo: thử nghiệm so hai nhóm thì «không khác biệt», nghiên cứu quan sát thì
    «không có liên quan» (26/12/2026: 12 bài thử nghiệm viết «giá trị không có liên quan» cho hiệu số của hai nhóm)."""
    return ("giá trị không khác biệt" if GC.resolve_design_code(Path(out_dir))[0] == "rct"
            else "giá trị không có liên quan")


def _ten_nhom_do_nhay_g7(dc: dict) -> str:
    """«phân tích độ nhạy», nói thêm «có cùng dạng ước lượng» khi bài còn phân tích độ nhạy không so được."""
    return "phân tích độ nhạy" + (" có cùng dạng ước lượng" if dc.get("khac_dang") else "")


def _con_do_nhay_khac_dang_g7(dc: dict) -> str:
    """Câu nói còn bao nhiêu phân tích độ nhạy không đặt cạnh phân tích chính được; không còn ⇒ «»."""
    n = dc.get("khac_dang") or 0
    return f" Còn {n} phân tích độ nhạy cho kết quả dạng khác (tỷ lệ, hoặc so giữa các nhóm), trình bày riêng." if n else ""


def _nghia_khac_do_nhay_g7(dc: dict, khong: str = "giá trị không có liên quan") -> str:
    """Khoảng tin cậy của các phân tích độ nhạy lệch với phân tích chính ra sao, nói bằng lời. `khong`: tên gọi giá trị
    trung tính (`_gia_tri_khong_g7`)."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    return (f"chứa {khong}" if all(SPN._phia(x["do_nhay"]) == 0 for x in dc["khac"])
            else "khác phía với phân tích chính")


def _phan_tich_dac_ta_g7(out_dir: Path) -> list:
    """Danh sách phân tích của đặc tả G6; không đọc được ⇒ []."""
    try:
        import chay_sap_g6 as CSG  # noqa: PLC0415

        return CSG.doc_dac_ta(out_dir).get("phan_tich") or []
    except Exception:  # noqa: BLE001 — chưa có/không đọc được đặc tả
        return []


def cau_doi_chieu_do_nhay_g7(out_dir: Path, study: str, nhan: dict) -> list:
    """Câu mở đầu §5 Phân tích nhạy cảm: bao nhiêu phân tích độ nhạy có khoảng tin cậy khác phía với phân tích chính, kèm
    tên và số của từng phân tích (24/12/2026). Không so được phân tích nào ⇒ []."""
    dc = _doi_chieu_do_nhay_g7(out_dir, study)
    n = dc.get("tong") or 0
    if not n:
        return []
    cm = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    ma_chinh = next((x.get("id") for x in cm.get("phan_tich") or [] if isinstance(x, dict) and x.get("vai") == "chinh"), None)
    if not dc["khac"]:
        khong = _gia_tri_khong_g7(out_dir)
        nghia = f"chứa {khong}, như phân tích chính" if dc.get("deu_chua") else f"cùng phía với phân tích chính so với {khong}"
        return [f"{DAU_DOI_CHIEU_DO_NHAY}khoảng tin cậy của {'cả ' if n > 1 else ''}{n} {_ten_nhom_do_nhay_g7(dc)} "
                f"{'đều ' if n > 1 else ''}{nghia}.{_con_do_nhay_khac_dang_g7(dc)}  ", ""]

    def _uoc(r: dict, ma: Any = None) -> str:
        do = r["thuoc_do"]
        if do == "β" and r.get("mo_hinh") in ("Hiệu chỉnh", "Thô"):
            do = ten_he_so_g7({} if r.get("don_vi") else _tom_tat_phan_tich_g7(out_dir, cm, ma), r["mo_hinh"] == "Hiệu chỉnh")
        # chép số gốc: rút còn ba chữ số lẻ ở đây rồi bản nộp rút tiếp thì cùng một cận in hai kiểu (1,06 và 1,07)
        so = [_so_g6(round(x, 4)).replace(".", ",") for x in (r["uoc_luong"], *r["ci_95"])]
        # 25/12/2026: tỷ số chênh 1,39 của «số ngày dùng thuốc» là cho mỗi 6,92 ngày, không phải mỗi ngày. 26/12/2026:
        # «mỗi 7,27 đơn vị» không nói đơn vị gì; «mỗi mức tăng 7,27» đọc theo chính biến vừa nêu tên
        moi = f" cho mỗi mức tăng {_so_g6(round(r['don_vi'], 4)).replace('.', ',')}" if r.get("don_vi") else ""
        return f"{do}{moi} = {so[0]} (95% CI {so[1]}{' đến ' if '-' in so[1] + so[2] else '–'}{so[2]})"

    nghia = _nghia_khac_do_nhay_g7(dc, _gia_tri_khong_g7(out_dir))
    cac_chinh = list(dict.fromkeys(_uoc(x["chinh"], ma_chinh) for x in dc["khac"]))
    ten = []
    for x in dc["khac"]:
        t = gon_ten_may_g7(_loi_van(x["mo_ta"] or x["id"]), nhan).split(" — ", 1)[0].strip().rstrip(".")
        t = re.sub(r"^(?:phân tích )?độ nhạy\s*[:—–-]\s*", "", t, flags=re.IGNORECASE)  # đầu câu đã nói «độ nhạy»
        ten.append(f"{_ha_chu_dau(t)}{f' ({x_cap})' if (x_cap := x.get('cap')) else ''}, {_uoc(x['do_nhay'], x['id'])}"
                   + (f" so với phân tích chính {_uoc(x['chinh'], ma_chinh)}" if len(cac_chinh) > 1 else ""))
    return [f"{DAU_DOI_CHIEU_DO_NHAY}{so_do_nhay_khac_g7(dc)}/{n} {_ten_nhom_do_nhay_g7(dc)} có khoảng tin cậy {nghia}"
            + (f", trong khi phân tích chính cho {cac_chinh[0]}" if len(cac_chinh) == 1 else "")
            + f": {'; '.join(ten)}.{_con_do_nhay_khac_dang_g7(dc)}  ", ""]


_DA_BAN_DO_NHAY = re.compile(r"độ nhạy|nhạy cảm|sensitivity", re.IGNORECASE)
#: câu của tác giả nói đúng việc «độ nhạy cho kết quả khác»; chỉ nhắc chữ «độ nhạy» thì chưa phải đã bàn
_DA_NEU_DO_NHAY_KHAC = re.compile(r"yếu hơn|không còn|khác (?:phía|với)|chưa vững|thận trọng|chứa (?:giá trị|0|1)\b|\bnhưng\b"
                                  r"|tuy nhiên|\briêng\b|\btrừ\b", re.IGNORECASE)


def han_che_do_nhay_g7(out_dir: Path, study: str, da_viet: str = "") -> list:
    """Câu Hạn chế khi có phân tích độ nhạy khác phía với phân tích chính (STROBE mục 20, CONSORT 2025 mục 30). Tác giả đã
    nói ra chỗ khác đó (`da_viet`) hoặc mọi phân tích cùng phía ⇒ []."""
    dc = _doi_chieu_do_nhay_g7(out_dir, study)
    if not dc.get("khac") or any(_DA_BAN_DO_NHAY.search(c) and _DA_NEU_DO_NHAY_KHAC.search(c)
                                 for c in re.split(r"(?<=[.;])\s+|\n", str(da_viet or ""))):
        return []
    khong = _gia_tri_khong_g7(out_dir)
    nghia = _nghia_khac_do_nhay_g7(dc, khong)  # 25/12/2026: khoảng tin cậy CHỨA giá trị đó thì không phải «khác phía»
    nghia += ", khác với phân tích chính" if nghia.startswith("chứa") else f" so với {khong}"
    return [f"Kết quả chính chưa vững: {so_do_nhay_khac_g7(dc)}/{dc['tong']} {_ten_nhom_do_nhay_g7(dc)}, định trước, có khoảng "
            f"tin cậy {nghia}, nên kết luận chính cần được đọc thận trọng.  " if dc.get("khac_dang") else
            f"Kết quả chính chưa vững: {so_do_nhay_khac_g7(dc)}/{dc['tong']} phân tích độ nhạy định trước có khoảng tin cậy "
            f"{nghia}, nên kết luận chính cần được đọc thận trọng.  "]


_DA_BAN_PHAN_NHOM = re.compile(r"phân nhóm|nhóm nhỏ|dưới nhóm|tương tác|khác nhau giữa", re.IGNORECASE)


def han_che_phan_nhom_g7(out_dir: Path, da_viet: str = "") -> list:
    """Câu Hạn chế khi ước lượng khác nhau giữa các phân nhóm (STROBE mục 20–21, CONSORT 2025 mục 30). 24/12/2026 (đọc bài
    nguy cơ cạnh tranh như phản biện): SHR 0,93 ở nam và 1,58 ở nữ, p tương tác 0,009, mà Bàn luận và Kết luận nói một ước
    lượng cho mọi người. Tác giả đã bàn (`da_viet`) hoặc không phép so sánh nào dưới ngưỡng ⇒ []."""
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    cm = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    kh = cm.get("phan_nhom") if isinstance(cm.get("phan_nhom"), dict) else {}
    khac = [x for x in kh.get("so_sanh") or [] if SPN.khac_nhau(x, (cm.get("da_so_sanh") or {}).get("alpha"))]
    if not khac or _DA_BAN_PHAN_NHOM.search(str(da_viet or "")):
        return []
    theo = _noi_va([f"`{x['bien']}` (p tương tác {SPN.chu_p(x['p'])})" for x in khac])
    return [f"Ước lượng có thể khác nhau giữa các phân nhóm theo {theo}. Ước lượng chung chỉ là trung bình của các phân nhóm, "
            f"nên kết luận chính chưa chắc đúng như nhau cho từng phân nhóm; đây là kết quả thăm dò, cần nghiên cứu khác xác "
            f"nhận. {NHAN_DOI_CHIEU_G6}  "]


_DA_BAN_GIA_DINH = {
    "sccs": r"phụ thuộc (?:vào )?biến cố|trước (?:ngày )?(?:bắt đầu )?phơi nhiễm",
    "ti_le": r"(?:nguy cơ|hazard)[^.;]{0,40} tỷ lệ|không tỷ lệ|đổi theo thời gian|theo thời gian",
    "hwe": r"Hardy|phân tầng quần thể",
    "o_kieu_gen": r"ô kiểu gen|đồng hợp[^.;]{0,60}(?:ít người|hiếm)|(?:ít|hiếm)[^.;]{0,40}đồng hợp"}


def gia_dinh_bi_bac_bo_g7(tt: dict) -> Optional[tuple]:
    """(khoá, câu nêu giả định bị bác bỏ và chiều lệch) của phân tích chính; giả định giữ hoặc không đo được ⇒ None."""
    kq = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}

    def _bac(p: Any) -> bool:
        return isinstance(p, (int, float)) and not isinstance(p, bool) and p < 0.05

    kt = kq.get("kiem_truoc") if isinstance(kq.get("kiem_truoc"), dict) else {}
    if tt.get("loai_dac_thu") == "sccs" and _bac(kt.get("p")) and _la_so(kt.get("irr")):
        thap = kt["irr"] < 1
        cau = (f"tỷ suất biến cố ngay trước phơi nhiễm khác thời gian đối chứng (IRR {_so_g6(kt['irr'])}; 95% CI "
               f"{_ci_g6(kt.get('irr_ci_95'))}), dấu hiệu phơi nhiễm phụ thuộc biến cố")
        if kt.get("mo_hinh") == "phu":
            cau += (f"; khoảng thời gian này nằm trong thời gian đối chứng của phân tích chính nên ước lượng chính có thể "
                    f"{'cao' if thap else 'thấp'} hơn thực tế")
            hn = kt.get("nguy_co") if isinstance(kt.get("nguy_co"), dict) else {}
            if _la_so(hn.get("irr")):
                cau += (f", và ước lượng khi tách riêng khoảng này (IRR {_so_g6(hn['irr'])}; 95% CI "
                        f"{_ci_g6(hn.get('irr_ci_95'))}) ít lệch hơn")
        return "sccs", cau
    if tt.get("loai_dac_thu") == "di_truyen":
        import mo_hinh_lien_quan_di_truyen as MLDT  # noqa: PLC0415

        p_hwe = (kq.get("hwe_chung") or {}).get("p_chinh_xac")
        if _la_so(p_hwe) and p_hwe < MLDT.HWE_CANH_BAO:
            return "hwe", ("kiểu gen ở nhóm chứng lệch cân bằng Hardy–Weinberg, dấu hiệu của lỗi định kiểu gen hoặc phân "
                           "tầng quần thể")
        dem = [v for nh in (kq.get("dem_kieu_gen") or {}).values() if isinstance(nh, dict) for v in nh.values()]
        if any(_la_so(v) and v < 5 for v in dem):
            # không nêu số của ô: quy tắc ô nhỏ của SAP có thể đòi che
            return "o_kieu_gen", ("có ô kiểu gen dưới 5 người, nên khoảng tin cậy Wald kém chính xác, rõ nhất ở mô hình lặn và "
                                  "mô hình theo từng kiểu gen; kết quả của hai mô hình này chỉ để tham khảo")
    tl = kq.get("ti_le") if isinstance(kq.get("ti_le"), dict) else {}
    sv = tt.get("survival") if isinstance(tt.get("survival"), dict) else {}
    mh = next((sv[k] for k in ("adjusted", "crude") if isinstance(sv.get(k), dict)), {})
    sc = mh.get("schoenfeld") if isinstance(mh.get("schoenfeld"), dict) else {}
    if tt.get("loai_dac_thu") in ("canh_tranh", "ca_thuan_tap") and _bac(tl.get("p")) or _bac(sc.get("p_nhom")):
        return "ti_le", ("phép kiểm bác bỏ giả định hazard tỷ lệ của biến nhóm, tức hiệu ứng đổi theo thời gian; tỷ số "
                         "hazard chung chỉ là trung bình của cả thời gian theo dõi, không áp cho từng thời điểm")
    return None


def han_che_gia_dinh_g7(out_dir: Path, da_viet: str = "") -> list:
    """Câu Hạn chế khi phép kiểm giả định của phân tích chính bị bác bỏ (STROBE mục 19–20). 24/12/2026 (đọc bài chuỗi ca tự
    đối chứng như phản biện): kiểm phơi nhiễm phụ thuộc biến cố cho IRR 0,32 (p = 0,012), Kết quả in con số đó mà Bàn luận
    lẫn Kết luận đi tiếp như giả định còn giữ. Tác giả đã bàn về đúng giả định ấy (`da_viet`) ⇒ []."""
    g6 = doc_tom_tat_g6_hop_le(Path(out_dir))
    bb = gia_dinh_bi_bac_bo_g7(g6["tom_tat"]) if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else None
    if not bb or re.search(_DA_BAN_GIA_DINH[bb[0]], str(da_viet or ""), re.IGNORECASE):
        return []
    return [f"Giả định của phân tích chính không giữ được: {hien_so_g6(bb[1])}. {NHAN_DOI_CHIEU_G6}  "]


#: mốc của kết cục trong lời G1 («Trong 3 năm kể từ…», «Trong 12 tháng») và số ngày của từng đơn vị thời gian
_MOC_KET_CUC = re.compile(r"\btrong (?:vòng )?(\d+) (năm|tháng|tuần|ngày)\b", re.IGNORECASE)
_SO_NGAY_DON_VI = {"năm": 365.25, "tháng": 30.4375, "tuần": 7.0, "ngày": 1.0}
_TRUNG_VI_TU_PHAN_VI = re.compile(r"\s*(\d+(?:\.\d+)?) \[(\d+(?:\.\d+)?)–(\d+(?:\.\d+)?)\]\s*")
_DA_BAN_THEO_DOI_NGAN = re.compile(r"(?:chưa|không)[^.;]{0,30}theo dõi đủ|theo dõi[^.;]{0,20}(?:ngắn|chưa đủ|không đủ)|"
                                   r"thời gian theo dõi (?:trung vị )?(?:chỉ|dưới)", re.IGNORECASE)


def han_che_theo_doi_ngan_g7(tt: Any, g1: Any, nhan: Any, da_viet: str = "") -> list:
    """Câu Hạn chế khi kết cục «trong 3 năm» phân tích như có/không mà phần lớn người tham gia được theo dõi ngắn hơn
    (STROBE mục 14c, 19). 24/12/2026 (đọc bài điểm xu hướng như phản biện): theo dõi trung vị 21 tháng, tứ phân vị trên 28
    tháng, bài gọi tỷ lệ gãy xương là «nguy cơ 3 năm». Chỉ viết khi MỌI nhóm có tứ phân vị trên dưới mốc và dưới một nửa
    số người có biến cố (người có biến cố thì dừng theo dõi là đúng); phân tích thời gian đến biến cố ⇒ []."""
    if not isinstance(tt, dict) or isinstance(tt.get("survival"), dict) or _DA_BAN_THEO_DOI_NGAN.search(str(da_viet or "")):
        return []
    pc = tt.get("primary_outcome") if isinstance(tt.get("primary_outcome"), dict) else {}
    dt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
    tho = dt.get("ket_cuc_tho") if isinstance(dt.get("ket_cuc_tho"), dict) else {}
    nhom = [x for x in [*pc.values(), *tho.values()] if isinstance(x, dict)]
    co = [x["pct"] / 100 if _la_so(x.get("pct")) else x.get("ty_le") for x in nhom]
    if not co or not all(_la_so(x) and x < 0.5 for x in co):
        return []
    kc = (g1 or {}).get("primary_outcome") if isinstance(g1, dict) else None
    moc = _MOC_KET_CUC.search(str((kc or {}).get("timepoint") or "")) if isinstance(kc, dict) else None
    if not moc:
        return []
    t1 = tt.get("table1") if isinstance(tt.get("table1"), dict) else {}
    for r in t1.get("rows") or []:
        ten = str(((nhan or {}).get(r.get("variable")) or {}).get("nhan") or "") if isinstance(r, dict) else ""
        dv = re.match(r"\s*thời gian theo dõi[^()]*\((năm|tháng|tuần|ngày)\)", ten, re.IGNORECASE)
        o = [_TRUNG_VI_TU_PHAN_VI.fullmatch(str(x)) for x in (r.get("gia_tri") or {}).values()] if dv else []
        if o and all(o) and all(float(m[3]) * _SO_NGAY_DON_VI[dv[1].lower()] < int(moc[1]) * _SO_NGAY_DON_VI[moc[2].lower()]
                                for m in o):
            so = _noi_va([f"{float(m[1]):g} [{float(m[2]):g}–{float(m[3]):g}]".replace(".", ",") for m in o])
            return [f"Kết cục tính ở mốc {moc[1]} {moc[2].lower()} nhưng ít nhất ba phần tư số người "
                    f"{'ở mỗi nhóm ' if len(o) > 1 else ''}được theo dõi ngắn hơn mốc này (trung vị [tứ phân vị] {so} "
                    f"{dv[1].lower()}); biến cố xảy ra sau lần khám cuối không được ghi nhận, nên tỷ lệ kết cục thấp hơn nguy cơ "
                    f"{moc[1]} {moc[2].lower()} thực tế, và phân tích thời gian đến biến cố phù hợp hơn. "
                    f"{NHAN_DOI_CHIEU_G6}  "]
    return []


def tuyen_chon_kem_dap_ung_g7(khoi_so: list, out_dir: Path) -> list:
    """§1 Tuyển chọn: khối từ sổ sàng lọc + câu tỷ lệ đáp ứng của G6; không có sổ ⇒ dựng cả khối từ phân tích đáp ứng.
    22/12/2026 (diễn tập trọn chuỗi C1a): có sổ thì câu tỷ lệ đáp ứng (CROSS 2021 mục 11c) từng biến mất khỏi bản thảo."""
    return khoi_so + khoi_tuyen_chon_tu_dap_ung_g7(out_dir, chi_ty_le=bool(khoi_so))


def khoi_tuyen_chon_tu_dap_ung_g7(out_dir: Path, chi_ty_le: bool = False) -> list:
    """Khối §1 Tuyển chọn từ phân tích ĐÁP ỨNG của G6 khi đề tài không có sổ sàng lọc theo nhánh (22/12/2026, L41).

    Khảo sát C1a đã có đủ số người từng giai đoạn trong `bo_sung.so_theo_ma_ket_qua` (sổ theo dõi chọn mẫu và từ chối)
    mà §1 vẫn in «Sàng lọc: N = ___». Chỉ viết khi các số khớp cộng trừ từng bước và số phiếu hợp lệ đúng bằng N của
    phân tích chính; lệch ⇒ [] (giữ ô chờ, không đoán)."""
    khoa = ("duoc_chon", "khong_vao_buong_kham", "khong_du_tieu_chuan", "khong_gap_duoc", "duoc_moi", "dong_y", "tu_choi",
            "phieu_nhan_lai", "phieu_hop_le")
    n_chinh = _doc_json_g7(Path(out_dir) / "G6_analysis_summary.json").get("n_total")
    for p in sorted(Path(out_dir).glob("G6_*_analysis_summary.json")):
        bs = _doc_json_g7(p).get("bo_sung")
        so = bs.get("so_theo_ma_ket_qua") if isinstance(bs, dict) else None
        if not isinstance(so, dict) or not all(type(so.get(k)) is int for k in khoa):
            continue
        chon, khong_vao, khong_du, khong_gap, moi, dong_y, tu_choi, nhan_lai, hop_le = (so[k] for k in khoa)
        if (chon - khong_vao - khong_du - khong_gap != moi or dong_y + tu_choi != moi or not hop_le <= nhan_lai <= dong_y
                or hop_le != n_chinh):
            return []
        if chi_ty_le:
            return _cau_ty_le_dap_ung_g7(bs, hop_le, moi + khong_gap, Path(out_dir))
        ra = [f"{n_viet(chon)} người được chọn theo quy trình chọn mẫu. Không mời tham gia {n_viet(chon - moi)} người: "
              f"{n_viet(khong_vao)} người không vào buồng khám, {n_viet(khong_du)} người không đủ tiêu chuẩn, "
              f"{n_viet(khong_gap)} người không gặp được.  ",
              f"Trong {n_viet(moi)} người được mời, {n_viet(dong_y)} người đồng ý tham gia và {n_viet(tu_choi)} người từ chối.  "]
        che = _cau_dap_ung_da_che_g7(Path(out_dir), so)
        if che is not None:
            return che + _cau_ty_le_dap_ung_g7(bs, hop_le, moi + khong_gap, Path(out_dir))
        # 22/12/2026 (C1a): phiếu rút theo yêu cầu đã nộp nhưng không phải phiếu bị loại — nêu riêng, không gộp lý do
        rut = so.get("phieu_rut") or 0
        if type(rut) is not int or not 0 <= rut <= nhan_lai - hop_le:
            return []
        mat, loai = dong_y - nhan_lai, nhan_lai - hop_le - rut
        ly = [x for x in (f"{n_viet(mat)} phiếu không thu lại được" if mat else "",
                          f"{n_viet(rut)} phiếu được rút theo yêu cầu của người tham gia" if rut else "",
                          f"{n_viet(loai)} phiếu bị loại vì không đạt tiêu chuẩn phiếu hợp lệ" if loai else "") if x]
        ra.append((f"Sau khi đồng ý: {_noi_va(ly)}. " if ly else "") + f"{n_viet(hop_le)} người được đưa vào phân tích.  ")
        return ra + _cau_ty_le_dap_ung_g7(bs, hop_le, moi + khong_gap)
    return []


def _cau_dap_ung_da_che_g7(out_dir: Path, so: dict) -> Optional[list]:
    """Khối §1 từ phân tích đáp ứng khi quy tắc ô nhỏ của SAP phải che số nào (23/12/2026); không phải che ⇒ None. Viết dạng
    «bước: số» vì chỗ che không ghép được vào câu «N người đồng ý»."""
    mn = mat_na_g7(out_dir, out_dir.name)["dap_ung"]
    if not mn or not mn["che"]:
        return None
    k = mat_na_g7(out_dir, out_dir.name)["quy_tac"]["nguong"]

    def viet(x: str) -> str:
        v = mn["che"].get(x)
        return str(CON.SoChe(k if v == "nho" else None)) if v else n_viet(mn["so"][x])

    ten = {"phieu_mat": "phiếu không thu lại được", "phieu_loai": "phiếu không đạt tiêu chuẩn hợp lệ",
           **{x: _ha_chu_dau(t) for x, t in _TEN_DAP_UNG.items()}}
    buoc = [x for x in ("duoc_chon", "khong_vao_buong_kham", "khong_du_tieu_chuan", "khong_gap_duoc", "duoc_moi", "tu_choi",
                        "dong_y", "phieu_mat", "phieu_nhan_lai", "phieu_rut", "phieu_loai", "phieu_hop_le")
            if x in mn["so"] and (x in so or mn["so"][x])]
    ra = ["Số người theo từng bước tiếp cận: " + "; ".join(f"{ten[x]}: {viet(x)}" for x in buoc) + ".  ",
          f"{n_viet(so['phieu_hop_le'])} người được đưa vào phân tích.  "]
    return ra + ([CON.o_cho("số người theo từng bước tiếp cận vẫn tính ngược được từ các bước khác") + "  "]
                 if mn["con"] else [])


def _cau_ty_le_dap_ung_g7(bs: dict, hop_le: int, mau: int, out_dir: Optional[Path] = None) -> list:
    """Câu tỷ lệ đáp ứng kèm cách tính (CROSS 2021 mục 11c, STROBE 2007 mục 13) từ phân tích đáp ứng của G6 (22/12/2026).

    Chỉ viết khi tử, mẫu của G6 đúng bằng số người tính lại từ sổ và công thức G6 nói đúng phép chia đó; lệch ⇒ []."""
    d = (bs.get("ty_le") or {}).get("dap_ung_chung") if isinstance(bs.get("ty_le"), dict) else None
    cong_thuc = str((bs.get("cong_thuc") or {}).get("dap_ung_chung") or "")
    if (not isinstance(d, dict) or d.get("tu") != hop_le or d.get("mau") != mau or "÷" not in cong_thuc or not mau
            or not _la_so(d.get("ty_le")) or abs(d["ty_le"] - hop_le / mau) > 1e-9):
        return []
    if out_dir is not None and "mau_dap_ung" in ((mat_na_g7(out_dir, out_dir.name)["dap_ung"] or {}).get("che") or {}):
        return []       # mẫu số đã che theo quy tắc ô nhỏ: tỷ lệ kèm tử số cho tính ngược ra nó
    tu_so, mau_so = (x.strip(" ()") for x in cong_thuc.split("÷", 1))
    ci = d.get("ci_95")
    ktc = (f"; khoảng tin cậy 95% {_phan_tram_viet(ci[0])}–{_phan_tram_viet(ci[1])}%"
           if isinstance(ci, list) and len(ci) == 2 and all(map(_la_so, ci)) else "")
    return [f"Tỷ lệ đáp ứng chung là {_phan_tram_viet(d['ty_le'])}% ({n_viet(hop_le)}/{n_viet(mau)}{ktc}), được tính bằng số "
            f"{tu_so} chia cho số người {mau_so.replace(' + ', ' hoặc ')}.  "]


def _phan_tram_viet(x: float) -> str:
    """0,7776 ⇒ «77,8» (một chữ số lẻ, dấu phẩy)."""
    return f"{100 * float(x):.1f}".replace(".", ",")


#: 17/12/2026 (loại 13/23): hai so sánh chính của thử nghiệm giai thừa 2 × 2 — nhánh ĐƯỢC PHÂN yếu tố và nhánh chứng
#: của yếu tố, theo tên nhóm điều trị của sổ sàng lọc (`ve_bieu_do.NHANH_GIAI_THUA`)
_SO_SANH_GIAI_THUA = (("A", ("A + B", "Chỉ A"), ("Chỉ B", "Chứng kép")),
                      ("B", ("A + B", "Chỉ B"), ("Chỉ A", "Chứng kép")))


def khoi_so_sanh_chinh_giai_thua_g7(k: Optional[dict]) -> list:
    """17/12/2026 (loại 13/23 — giả lập trọn vòng `rct_giai_thua`): CONSORT giai thừa 2023 (Kahan 2023, PMID 38051324)
    mục 13a, 13b, 16 đòi luồng người tham gia THEO TỪNG SO SÁNH CHÍNH — số được phân bổ, nhận can thiệp dự định, mất
    hoặc bị loại kèm lý do, và số được phân tích (mẫu số) theo nhóm đã phân bổ. Khối §1 chung chỉ kể theo từng nhóm điều
    trị (mục 18b) nên người đọc phải tự cộng hai nhóm. Cộng ĐÚNG số của sổ sàng lọc đã kiểm: nhánh được phân yếu tố A =
    nhóm A + B và nhóm chỉ A; nhánh chứng của A = nhóm chỉ B và nhóm chứng kép (tương tự cho B). Sổ không có đủ bốn nhóm
    điều trị của thiết kế giai thừa ⇒ không viết gì (khối chỉ dành cho thử nghiệm giai thừa 2 × 2)."""
    if not k:
        return []
    nhanh = {t: b for t, b in (k.get("nhanh") or {}).items() if t}
    if set(nhanh) != {"A + B", "Chỉ A", "Chỉ B", "Chứng kép"}:
        return []
    if any(isinstance(b["n"], CON.SoChe) or any(not isinstance(d["n"], int) for d in b.get("ly_do") or [])
           for ds in nhanh.values() for b in ds):   # tổng hai nhóm sẽ làm lộ lại ô đã che
        return ["Số người theo từng so sánh chính không nêu riêng vì sơ đồ luồng có ô phải che theo quy tắc công bố của kế "
                "hoạch phân tích; số theo từng nhóm điều trị ở đoạn trên.  "]

    def _dem(ten: tuple) -> dict:
        chinh = [[b for b in nhanh[t] if b["loai"] == "chinh"] for t in ten]
        if not all(chinh):
            return {}
        nhan = [next((b for b in c if b["buoc"].casefold().startswith("nhận")), None) for c in chinh]
        ly: dict[str, int] = {}
        mat = khong_nhan = 0
        for t in ten:
            for b in nhanh[t]:
                if b["loai"] != "loai":
                    continue
                if b["buoc"].casefold().startswith("không nhận"):
                    khong_nhan += int(b["n"])
                else:
                    mat += int(b["n"])
                    for d in b.get("ly_do") or []:
                        if d["n"] > 0:
                            ly[_ha_chu_dau(d["ly_do"])] = ly.get(_ha_chu_dau(d["ly_do"]), 0) + int(d["n"])
        return {"phan_bo": sum(int(c[0]["n"]) for c in chinh), "phan_tich": sum(int(c[-1]["n"]) for c in chinh),
                "nhan": sum(int(b["n"]) for b in nhan) if all(nhan) else None, "khong_nhan": khong_nhan, "mat": mat,
                "ly_do": ly}

    def _nguoi(x: int) -> str:
        return f"{n_viet(x)} người" if x else "không có người nào"

    so, mat = [], []
    for yt, co, khong in _SO_SANH_GIAI_THUA:
        dc, dk = _dem(co), _dem(khong)
        if not (dc and dk):
            return []
        ten_co, ten_khong = f"được phân yếu tố {yt} (nhóm {co[0]} và nhóm {_ha_chu_dau(co[1])})", \
            f"chứng của yếu tố {yt} (nhóm {_ha_chu_dau(khong[0])} và nhóm {_ha_chu_dau(khong[1])})"
        so.append(f"so sánh chính {yt} — " + "; ".join(
            f"nhánh {ten}: {n_viet(d['phan_bo'])} người được phân bổ"
            + (f", {n_viet(d['nhan'])} người nhận can thiệp theo phân bổ" if d["nhan"] is not None else "")
            + f", {n_viet(d['phan_tich'])} người được phân tích" for ten, d in ((ten_co, dc), (ten_khong, dk))))
        mat.append(f"so sánh chính {yt} — " + "; ".join(
            f"nhánh {ten}: {_nguoi(d['khong_nhan'])} không nhận can thiệp theo phân bổ, {_nguoi(d['mat'])} mất theo "
            "dõi hoặc ngừng can thiệp"
            + (" (" + _noi_va([f"{t} {n_viet(n)}" for t, n in d["ly_do"].items()]) + ")" if d["ly_do"] else "")
            for ten, d in ((f"được phân yếu tố {yt}", dc), (f"chứng của yếu tố {yt}", dk))))
    return [f"Số người theo từng so sánh chính (CONSORT giai thừa 2023 mục 13a, 16; cộng hai nhóm điều trị của sổ "
            f"sàng lọc): {'; '.join(so)}; mỗi so sánh chính phân tích theo nhóm đã phân bổ ban đầu, trên những người có "
            "kết cục chính.  ",
            f"Mất hoặc bị loại sau ngẫu nhiên hoá theo từng so sánh chính (mục 13b): {'; '.join(mat)}.  "]


def khoi_dinh_kieu_gen_g7(k: Optional[dict]) -> list:
    """17/12/2026 (loại 12/23 — K18 chặn khi STREGA 2009 Bảng 1 đối chiếu đủ): mục 13a đòi báo cáo RIÊNG số người được
    THỬ định kiểu gen và số định kiểu gen THÀNH CÔNG ở từng nhóm. Khối §1 chung chỉ in từng hộp của sổ sàng lọc («Lấy
    mẫu sinh học và định kiểu gen: 596 người.», «Không có kết quả kiểu gen: …») nên người đọc phải tự suy ra tỷ lệ
    thành công. Câu này chép ĐÚNG số của sổ đã kiểm — hộp chính có chữ «định kiểu gen» = số được thử; hộp loại liền
    sau có chữ «kiểu gen» = không có kết quả (kèm lý do có số); hộp chính kế tiếp = số thành công (đưa vào phân tích).
    Có nhánh nào không đủ ba hộp đó (hoặc số không khớp) ⇒ không viết gì: khối chỉ dành cho nghiên cứu có bước định
    kiểu gen, không suy diễn từ số của nhánh khác."""
    if not k:
        return []
    cau = []
    for ten, buoc in (k.get("nhanh") or {}).items():
        if not ten:
            continue
        chinh = [b for b in buoc if b["loai"] == "chinh"]
        thu = next((i for i, b in enumerate(chinh) if "định kiểu gen" in b["buoc"].casefold()), None)
        if thu is None or thu + 1 >= len(chinh):
            return []
        b_thu, b_tc = chinh[thu], chinh[thu + 1]
        that = [b for b in buoc if b["loai"] == "loai" and "kiểu gen" in b["buoc"].casefold()
                and buoc.index(b_thu) < buoc.index(b) < buoc.index(b_tc)]
        if len(that) != 1 or (not isinstance(that[0]["n"], CON.SoChe) and b_thu["n"] - that[0]["n"] != b_tc["n"]):
            return []
        ly = [d for d in that[0].get("ly_do") or [] if d["n"] is not None and d["n"] > 0]
        cau.append(f"nhóm {_ha_chu_dau(ten)}: số người được thử định kiểu gen là {n_viet(b_thu['n'])}, số người định "
                   f"kiểu gen thành công là {n_viet(b_tc['n'])}"
                   + (f", {n_viet(that[0]['n'])} người không có kết quả kiểu gen vì "
                      + _noi_va([f"{_ha_chu_dau(d['ly_do'])} ({n_viet(d['n'])} người)" for d in ly]) if ly else ""))
    if not cau:
        return []
    return ["Định kiểu gen thành công (STREGA 2009 mục 13a), báo cáo riêng từng nhóm — " + "; ".join(cau)
            + "; người không có kết quả kiểu gen không vào phân tích.  "]


def cau_phep_kiem_bang1(hang: Any) -> str:
    """Câu dưới Bảng 1 nêu phép kiểm của cột p: chỉ kể phép kiểm G6 đã chạy ở những hàng có p. 25/12/2026 (đọc trọn bài
    bệnh–chứng như phản biện): 17 bài in cột p mà không chỗ nào nói kiểm định gì (SAMPL; ICMJE). Không hàng nào có p ⇒
    chuỗi rỗng."""
    co = [r for r in hang or [] if isinstance(r, dict) and r.get("p") is not None]
    kiem = {str(r.get("test")) for r in co}
    hai_muc = [r.get("type") == "binary" or max((str(o).count(";") for o in (r.get("gia_tri") or {}).values()),
                                               default=0) == 1 for r in co if r.get("test") == "Chi-square"]
    ve = []
    if hai_muc:
        ten = ("kiểm định χ²" if not any(hai_muc) else TEN_PHEP_KIEM["Chi-square"] if all(hai_muc)
               else "kiểm định χ² (hiệu chỉnh liên tục Yates ở biến hai mức)")
        fisher = f", {TEN_PHEP_KIEM['Fisher exact']} khi có ô tần số kỳ vọng dưới 5" if "Fisher exact" in kiem else ""
        ve.append(f"biến phân loại dùng {ten}{fisher}")
    elif "Fisher exact" in kiem:
        ve.append(f"biến phân loại dùng {TEN_PHEP_KIEM['Fisher exact']}")
    welch, mw = (TEN_PHEP_KIEM[k] if k in kiem else "" for k in ("Welch's t-test", "Mann-Whitney"))
    if welch and mw:
        ve.append(f"biến định lượng dùng {welch} khi cả hai nhóm gần phân bố chuẩn, {mw} ở các biến còn lại")
    elif welch or mw:
        ve.append(f"biến định lượng dùng {welch or mw}")
    return f"*Giá trị p: {'; '.join(ve)}; không hiệu chỉnh cho nhiều phép so sánh.*  " if ve else ""


def cau_do_sau_khi_vao_g7(thiet_ke: str, bien_bang1: Iterable[str], nhan_bien: dict) -> str:
    """Câu dưới Bảng 1 nêu hàng đo sau khi vào nghiên cứu, vì bảng mang tên «Đặc điểm nền» (STROBE mục 14a, 14c)."""
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    if not str(thiet_ke).startswith(("cohort", "rct", "prediction")):
        return ""
    goc = dict.fromkeys(str(b).split("___")[0] for b in bien_bang1)
    hang = MT.nhan_do_sau_khi_vao(_nhan_gon((nhan_bien.get(b) or {}).get("nhan") or "") for b in goc)
    return (f"*Hàng {', '.join(f'«{h}»' for h in hang)}: đo sau khi vào nghiên cứu, không phải đặc điểm nền.*  "
            if hang else "")


def chu_giai_bang1_g6(redcap_vars: list, bien_bang1: list, nhan_nhom: Optional[dict] = None,
                      da_gan_nhan: Optional[set] = None, theo_benh: bool = False,
                      tu_doi_chung: Optional[dict] = None, hang: Any = None, do_sau: str = "") -> str:
    """Khối thay khung Bảng 1 khi bảng đã chép từ G6: chú giải tên biến ↔ nhãn từ điển G5 (ngoài khối tự kiểm số —
    nhãn có thể chứa số) + nhắc biến của từ điển không vào Bảng 1 (G6 chọn biến nền theo SAP)."""
    nhan = {str(v.get("variable")): str(v.get("label") or "") for v in redcap_vars or [] if isinstance(v, dict)}
    dong = [f"`{b}` = {nhan[b].replace('|', '/')}" for b in bien_bang1 if nhan.get(b)]
    # 22/12/2026: hàng của bảng đã mang nhãn từ điển (25/12: kể cả ô chọn nhiều — chú giải từng lặp «Tuổi = Tuổi; …»)
    if da_gan_nhan and all(b in da_gan_nhan or str(b).split("___")[0] in da_gan_nhan for b in bien_bang1):
        dem = "số đếm" if tu_doi_chung else "số người"  # ca bắt chéo: bảng sau đếm cửa sổ, không đếm người
        ra = [f"*Số ở mỗi hàng: trung bình ± độ lệch chuẩn hoặc trung vị [khoảng tứ phân vị] với biến định lượng; {dem} "
              f"(phần trăm) của mức nêu ở tên hàng với biến phân loại; phần trăm tính trên {dem} có dữ liệu.*  "]
    else:
        ra = ["*Chú giải Bảng 1 (nhãn từ từ điển G5):* " + ("; ".join(dong) if dong else "—") + "  "]
    ra += [c for c in [cau_phep_kiem_bang1(hang), do_sau] if c]
    if tu_doi_chung:
        ten = {k: _mot_dong(tu_doi_chung[k]) for k in ("nguoi", "ca", "chung")}
        ra.append(f"*Mỗi {ten['nguoi']} là đối chứng của chính mình nên nghiên cứu không có nhóm chứng (STROBE mục 14a); "
                  f"phơi nhiễm và các biến đổi theo thời gian so giữa {ten['ca']} và {ten['chung']} (STROBE mục 15).*")
        return "\n".join(ra)
    if theo_benh:
        ra.append("*Bảng 1 so nhóm ca bệnh với nhóm chứng (STROBE mục 14a và 15 cho nghiên cứu bệnh–chứng): phơi nhiễm ở "
                  "hàng đầu, sau đó là các biến nền G6 đã phân tích (theo SAP/đặc tả G6).*")
        return "\n".join(ra)
    if nhan_nhom:  # 22/11/2026: cột nhóm mang tên nhóm; chú giải giữ mã gốc của dữ liệu để đối chiếu
        ra.append("*Nhóm (mã trong dữ liệu khoá):* " + "; ".join(f"`{_mot_dong(g)}` = {str(v).replace('|', '/')}"
                                                                   for g, v in nhan_nhom.items()) + "  ")
    ra.append("*Bảng 1 gồm đúng các biến nền G6 đã phân tích (theo SAP/đặc tả G6); biến kết cục/phơi nhiễm của từ điển "
              "nằm ở Bảng 2/3.*")
    return "\n".join(ra)


def chu_giai_bang1_de_tai_g7(kq: dict, redcap_vars: list, nhan_bien: dict, thiet_ke: str) -> str:
    """Chú thích Bảng 1 của đề tài, dữ kiện lấy từ kết quả G6 đã đọc (`dung_ket_qua_tu_g6`)."""
    return chu_giai_bang1_g6(redcap_vars, kq["bien_bang1"], kq.get("nhan_nhom"), da_gan_nhan=set(nhan_bien),
                             theo_benh=bool(kq.get("bang1_theo_benh")), tu_doi_chung=kq.get("tu_doi_chung") or None,
                             hang=(bang1_in_g7(kq.get("tom_tat_g6"))[0] or {}).get("rows"),
                             do_sau=cau_do_sau_khi_vao_g7(thiet_ke, kq["bien_bang1"], nhan_bien))


def _dong_thuan_hai_nguoi_g6(kq: Any) -> list[str]:
    """Độ thống nhất mã hoá giữa hai người của G6 (`dac_thu.dong_thuan_hai_nguoi` — kappa Cohen, số cặp trùng; 23/11/2026:
    G7 từng bỏ con số này dù đó là kết quả của phân tích kiểm tra độ tin cậy «hai người mã hoá» SAP cam kết)."""
    dt = (kq or {}).get("dong_thuan_hai_nguoi") if isinstance(kq, dict) else None
    if not isinstance(dt, dict) or dt.get("kappa") is None:
        return []
    # 24/12/2026: bản mang nhiều chủ đề ⇒ đơn vị là từng quyết định gán một chủ đề cho một bản gỡ băng
    dv = "quyết định gán chủ đề trùng nhau" if dt.get("don_vi") == "ban_x_chu_de" else "bản gỡ băng được gán cùng chủ đề"
    return ["", f"Độ thống nhất mã hoá giữa hai người (G6): kappa Cohen = {_le_g6(dt['kappa'])}; "
                f"{_so_g6(dt.get('n_trung'))}/{_so_g6(dt.get('n_cap'))} {dv} {NHAN_DOI_CHIEU_G6}  "]


def _khoi_dac_thu_g6(loai: Any, kq: Any, nguon: str, chinh: Optional[str] = None,
                     nhan: tuple = ("phân tích chính theo SAP", "phân tích độ nhạy theo SAP"),
                     tom: Optional[dict] = None) -> list[str]:
    """Khối ƯỚC LƯỢNG của phân tích ĐẶC THÙ (phan_tich_thiet_ke_dac_thu.py — 17/11/2026): trước đây G7 không đọc
    `dac_thu` nên bản thảo định tính · dự báo · tổng quan–gộp · chẩn đoán chỉ có khung trống. Chỉ CHÉP số (`_so_g6`,
    `_ci_g6`, `_p_g6`) — bộ tự kiểm `kiem_so_trich_g6` bỏ cả bản nháp nếu một số không có nguyên văn trong tóm tắt."""
    N = NHAN_DOI_CHIEU_G6
    if not isinstance(kq, dict):
        return []
    ra: list[str] = []
    if loai == "dinh_tinh":
        ra += [f"Phân tích chủ đề (G6, `{nguon}`): {_so_g6(kq.get('n_ban_go_bang'))} bản gỡ băng, "
               f"{_so_g6(kq.get('so_chu_de'))} chủ đề; số bản gỡ băng chỉ mô tả độ phổ biến trong mẫu chọn có chủ đích, "
               f"không suy rộng thống kê {N}  ", "",
               # 24/12/2026: khoảng tin cậy Wilson giả định mẫu ngẫu nhiên — không in cho mẫu chọn có chủ đích
               "| Chủ đề | Số bản gỡ băng có chủ đề |", "|---|---|"]
        for c in kq.get("chu_de") or []:
            if isinstance(c, dict):
                ra.append(f"| {_mot_dong(c.get('chu_de'), 120)} | {_so_g6(c.get('n'))}/{_so_g6(kq.get('n_ban_go_bang'))} |")
        ra += _dong_thuan_hai_nguoi_g6(kq)
    elif loai == "du_bao":
        cs = kq.get("c_statistic") if isinstance(kq.get("c_statistic"), dict) else {}
        ra += [f"Mô hình dự báo (G6, `{nguon}`): n = {_so_g6(kq.get('n'))}, số biến cố = {_so_g6(kq.get('n_bien_co'))}, "
               f"EPV = {_so_g6(kq.get('epv'))} {N}  ",
               f"C-statistic (AUC trong mẫu) = {_so_g6(cs.get('auc'))} (95% CI {_ci_g6(cs.get('ci_95'))}); điểm Brier "
               f"= {_so_g6(kq.get('brier'))} {N}  ", "",
               "*Mô hình dự báo kết cục chính: tỷ số chênh của từng yếu tố dự báo*  ", "",
               "| Yếu tố dự báo | OR | 95% CI | p |", "|---|---|---|---|"]
        for h in kq.get("he_so") or []:
            if isinstance(h, dict) and h.get("bien") != "(hằng số)":
                ra.append(f"| `{_mot_dong(h.get('bien'), 60)}` | {_so_g6(h.get('or'))} | {_ci_g6(h.get('ci_95'))} | "
                          f"{_p_g6(h.get('p'))} |")
        ra += _khoi_du_bao_them_g6(kq)
    elif loai == "gop":
        tung = [t for t in kq.get("tung_nghien_cuu") or [] if isinstance(t, dict)]
        # 22/11/2026 (PRISMA 2020 mục 19): số biến cố/số người TỪNG NHÁNH của từng nghiên cứu — chỉ khi G6 ghi đủ cho
        # mọi nghiên cứu (tóm tắt cũ không có ⇒ bảng như trước, không thêm ô chờ)
        co_dem = bool(tung) and all(all(isinstance(t.get(x), (int, float)) and not isinstance(t.get(x), bool)
                                        for x in ("su_kien_can_thiep", "n_can_thiep", "su_kien_chung", "n_chung"))
                                    for t in tung)
        # 23/11/2026: SAP §4 «Mô hình gộp» chốt mô hình nào là CHÍNH, mô hình kia là độ nhạy — nhãn theo đúng SAP
        # (trước đây hai RR đứng ngang nhau trong một câu, người đọc không biết đâu là phân tích chính)
        a, b = f" — {nhan[0]}", (f" — {nhan[1]}" if nhan[1] else "")
        vai = {"gop_ngau_nhien": (a, b), "gop_co_dinh": (b, a)}.get(chinh or "", ("", ""))
        ra += [f"Phân tích gộp (G6, `{nguon}`): k = {_so_g6(kq.get('k'))} nghiên cứu; RR gộp (hiệu ứng ngẫu nhiên"
               f"{vai[0]}) = {_le_g6(kq.get('rr_gop_ngau_nhien'), 2)} (95% CI {_ci_le_g6(kq.get('ci_95'), 2)}); RR gộp "
               f"(hiệu ứng cố định{vai[1]}) = {_le_g6(kq.get('rr_gop_co_dinh'), 2)} (95% CI "
               f"{_ci_le_g6(kq.get('ci_95_co_dinh'), 2)}) {N}  ",
               f"Không đồng nhất: Q = {_le_g6(kq.get('q'), 2)} (df = {_so_g6(kq.get('df'))}"
               + (f", p = {_le_g6(kq['p_q'])}" if kq.get("p_q") is not None else "")
               + f"), I² = {_le_g6(kq.get('i2_pct'), 1)}%, τ² = {_le_g6(kq.get('tau2'))} {N}  ",
               *([f"Khoảng dự báo 95% cho RR của một nghiên cứu mới: {_ci_le_g6(kq['khoang_du_bao_95'], 2)} (phân phối t, "
                  f"số nghiên cứu trừ hai bậc tự do) {N}  "] if kq.get("khoang_du_bao_95") else
                 ["Khoảng dự báo 95% không tính vì có dưới ba nghiên cứu.  "] if "khoang_du_bao_95" in kq else []),
               *([f"Cách tính (SAP định trước): {_phuong_phap_g6(kq)}  "] if kq.get("cach_gop") else []),
               # 24/12/2026 (Jackson 2017, PMID 28748567): KTC Hartung–Knapp đi kèm KTC thường; hẹp hơn thì nói ra
               # (viết «95% CI»: cụm «tin cậy 95%» bị tự kiểm số coi là số không có trong tệp G6, bỏ cả bản nháp Kết quả)
               *([f"Khoảng tin cậy của RR gộp ở trên theo Hartung–Knapp; khoảng không hiệu chỉnh: 95% CI "
                  f"{_ci_le_g6(kq['ci_95_thuong'], 2)} {N}  "] if kq.get("ci_95_thuong") else []),
               *([f"{_cau_hk_hep_hon(kq)}  "] if kq.get("hk_hep_hon") else []),
               "",
               "| Nghiên cứu | RR | 95% CI |" + (" Biến cố/số người — nhánh can thiệp | Biến cố/số người — nhánh chứng |"
                                                  if co_dem else ""),
               "|---|---|---|" + ("---|---|" if co_dem else "")]
        for t in tung:
            ra.append(f"| {_mot_dong(t.get('nghien_cuu'), 60)} | {_le_g6(t.get('rr'), 2)} | "
                      f"{_ci_le_g6(t.get('ci_95'), 2)} |"
                      + (f" {_so_g6(t['su_kien_can_thiep'])}/{_so_g6(t['n_can_thiep'])} | "
                         f"{_so_g6(t['su_kien_chung'])}/{_so_g6(t['n_chung'])} |" if co_dem else ""))
        ra += _khoi_sai_lech_cong_bo_g6(kq.get("egger"))
        ra += _khoi_tuyet_doi_g6(kq.get("hieu_ung_tuyet_doi"), kq.get("tong"))
        ra += _khoi_phan_nhom_gop_g6(kq.get("phan_nhom"))
    elif loai == "chan_doan":
        au = kq.get("auc") if isinstance(kq.get("auc"), dict) else {}
        ra += [f"Độ chính xác chẩn đoán (G6, `{nguon}`): AUC = {_le_g6(au.get('auc'))} (95% CI {_ci_le_g6(au.get('ci_95'))}) "
               f"{N}  ", "", "| Chỉ số | Ước lượng | 95% CI (Wilson) | k/n |", "|---|---|---|---|"]
        for khoa, ten in (("do_nhay", "Độ nhạy"), ("do_dac_hieu", "Độ đặc hiệu"), ("ppv", "Giá trị tiên đoán dương"),
                          ("npv", "Giá trị tiên đoán âm")):
            v = kq.get(khoa) if isinstance(kq.get(khoa), dict) else {}
            ra.append(f"| {ten} | {_le_g6(v.get('uoc_luong'))} | {_ci_le_g6(v.get('ci_95_wilson'))} | "
                      f"{_so_g6(v.get('k'))}/{_so_g6(v.get('n'))} |")
        if kq.get("lr_duong") is not None:
            ktc_lr = {k: (f" (95% CI {_ci_le_g6(kq[k], 2)})" if kq.get(k) else
                          " (KTC không tính được vì có ô bằng không)" if k in kq else "")
                      for k in ("lr_duong_ci_95", "lr_am_ci_95")}
            ra += ["", f"Tỷ số khả dĩ: LR+ = {_le_g6(kq.get('lr_duong'), 2)}{ktc_lr['lr_duong_ci_95']}; LR− = "
                       f"{_le_g6(kq.get('lr_am'), 2)}{ktc_lr['lr_am_ci_95']} {N}  "]
        # 24/12/2026 (đọc bài chẩn đoán): AUC 0,60 (0,43–0,77) in ra mà không câu nào nói khoảng tin cậy chứa mức đoán ngẫu
        # nhiên, còn Bàn luận gọi đó là «khả năng phân biệt thấp»
        ci_auc = au.get("ci_95")
        if isinstance(ci_auc, (list, tuple)) and len(ci_auc) == 2 and all(map(_la_so, ci_auc)) \
                and ci_auc[0] <= 0.5 <= ci_auc[1]:
            ra += ["", f"{CAU_AUC_NGAU_NHIEN}  "]
    elif loai == "kinh_te":
        ra += _khoi_kinh_te_g6(kq, nguon)
    elif loai == "chuoi_thoi_gian":  # 04/12/2026: hồi quy phân đoạn REML-AR(1)-Satterthwaite (Turner 2021)
        ra += [f"Chuỗi thời gian ngắt quãng (G6, `{nguon}`): {_so_g6(kq.get('n_truoc'))} điểm trước + "
               f"{_so_g6(kq.get('n_sau'))} điểm sau can thiệp; tự tương quan bậc 1 ρ = {_so_g6(kq.get('rho'))}; "
               f"{_phuong_phap_g6(kq)} {N}  ", "",
               "| Hệ số | Ước lượng | Sai số chuẩn | Bậc tự do | 95% CI | p |", "|---|---|---|---|---|---|"]
        for khoa, ten in (("doc_truoc", "Độ dốc trước can thiệp (mỗi khoảng đo)"),
                          ("muc", "Thay đổi mức ngay sau can thiệp"),
                          ("doc", "Thay đổi độ dốc sau can thiệp (mỗi khoảng đo)"),
                          ("doc_sau", "Độ dốc sau can thiệp (mỗi khoảng đo)")):
            v = kq.get(khoa) if isinstance(kq.get(khoa), dict) else {}
            ra.append(f"| {ten} | {_so_g6(v.get('uoc'))} | {_so_g6(v.get('se'))} | {_so_g6(v.get('df'))} | "
                      f"{_ci_g6(v.get('CI_95'))} | {_p_g6(v.get('p'))} |")
        # 05/12/2026 (lượt trọn vòng 5, K18 STROBE 14c/15): thời gian theo dõi của CHUỖI và chỉ số tóm tắt theo thời
        # gian — khuôn thuần tập nói về người-năm/số biến cố, chuỗi tổng hợp không có. Chỉ chép số G6 (không tự cộng:
        # `kiem_so_trich_g6` bỏ bản nháp khi một số không có nguyên văn trong tóm tắt).
        if kq.get("n_truoc") is not None and kq.get("n_sau") is not None:
            ra += ["", f"Thời gian theo dõi của chuỗi: {_so_g6(kq.get('n_truoc'))} điểm thời gian trước và "
                       f"{_so_g6(kq.get('n_sau'))} điểm thời gian sau mốc can thiệp, liên tiếp theo đơn vị của chuỗi {N}  "]
        # 25/12/2026 (đọc bài chuỗi thời gian như phản biện): bài chỉ in mức THAY ĐỔI, không chỗ nào nói kết cục trước can
        # thiệp là bao nhiêu nên người đọc không đánh giá được độ lớn
        if all(_la_so(kq.get(k)) for k in ("tb_truoc", "sd_truoc", "tb_sau", "sd_sau")):
            ra.append(f"Trung bình của kết cục qua các điểm thời gian: {_so_g6(kq['tb_truoc'])} (SD "
                      f"{_so_g6(kq['sd_truoc'])}) ở giai đoạn trước và {_so_g6(kq['tb_sau'])} (SD {_so_g6(kq['sd_sau'])}) ở "
                      f"giai đoạn sau can thiệp; số mô tả, chưa tính xu hướng nền và tự tương quan {N}  ")
        dt, ds, mc = (kq.get(k) if isinstance(kq.get(k), dict) else {} for k in ("doc_truoc", "doc_sau", "muc"))
        if dt.get("uoc") is not None and ds.get("uoc") is not None:
            ra.append(f"Chỉ số tóm tắt theo thời gian: độ dốc {_so_g6(dt.get('uoc'))} mỗi khoảng đo trước can thiệp và "
                      f"{_so_g6(ds.get('uoc'))} mỗi khoảng đo sau can thiệp; thay đổi mức ngay sau can thiệp "
                      f"{_so_g6(mc.get('uoc'))} (95% CI {_ci_g6(mc.get('CI_95'))}) {N}  ")
        ra += [f"Cảnh báo của G6: {_loi_van(c)} {N}  " for c in kq.get("canh_bao") or [] if isinstance(c, str)]
    elif loai == "truoc_sau":
        ra += _khoi_truoc_sau_g6(kq, nguon, f" — {nhan[0]}" if chinh == "truoc_sau" else "")
    elif loai == "do_lap":
        ra += _khoi_do_lap_g6(kq, nguon, f" — {nhan[0]}" if chinh == "do_lap" else "")
    elif loai == "canh_tranh":
        ra += _khoi_canh_tranh_g6(kq, nguon, f" — {nhan[0]}" if chinh == "canh_tranh" else "")
    elif loai == "giai_thua":  # 17/12/2026 (loại 13/23): thử nghiệm giai thừa 2 × 2 — hồi quy tuyến tính
        ra += _khoi_giai_thua_g6(kq, nguon, f" — {nhan[0]}" if chinh == "giai_thua" else "")
    elif loai == "di_truyen":  # 17/12/2026 (loại 12/23): liên quan di truyền — logistic cộng tính theo kiểu gen
        ra += _khoi_di_truyen_g6(kq, nguon, f" — {nhan[0]}" if chinh == "di_truyen" else "")
    elif loai == "sinh_thai":  # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — nhị thức âm theo khu vực
        ra += _khoi_sinh_thai_g6(kq, nguon, f" — {nhan[0]}" if chinh == "sinh_thai" else "")
    elif loai == "sccs":  # 17/12/2026 (loại 10/23): chuỗi ca tự đối chứng — Poisson có điều kiện theo người
        ra += _khoi_sccs_g6(kq, nguon, f" — {nhan[0]}" if chinh == "sccs" else "")
    elif loai == "ca_thuan_tap":  # 17/12/2026 (loại 8/23): ca–thuần tập — Cox có trọng số Prentice/Barlow
        ra += _khoi_ca_thuan_tap_g6(kq, nguon, f" — {nhan[0]}" if chinh == "ca_thuan_tap" else "")
    elif loai == "diem_xu_huong":
        ra += _khoi_diem_xu_huong_g6(kq, nguon, f" — {nhan[0]}" if chinh == "diem_xu_huong" else "")
    elif loai == "nhi_thuc_am":
        ra += _khoi_nhi_thuc_am_g6(kq, nguon, f" — {nhan[0]}" if chinh == "nhi_thuc_am" else "")
    elif loai == "dong_thuan":
        ra += _khoi_dong_thuan_g6(kq, nguon, f" — {nhan[0]}" if chinh == "dong_thuan" else "", tom)
    elif loai == "mot_nhanh":  # 08/12/2026 (việc 3): thử nghiệm một nhánh — tỷ lệ đáp ứng so với p0 (Simon)
        ra += _khoi_mot_nhanh_g6(kq, nguon, f" — {nhan[0]}" if chinh == "mot_nhanh" else "", tom)
    elif loai == "mr":  # 10/12/2026 (YC-06): ngẫu nhiên Mendel hai mẫu — IVW + MR-Egger + trung vị có trọng số
        ra += _khoi_mr_g6(kq, nguon, f" — {nhan[0]}" if chinh == "mr" else "", tom)
    elif loai == "ban_do":  # 11/12/2026 (YC-06): tổng quan phạm vi — bản đồ chứng cứ (đếm mô tả, không gộp)
        ra += _khoi_ban_do_g6(kq, nguon, f" — {nhan[0]}" if chinh == "ban_do" else "", tom)
    elif loai == "n_cua_1":  # 11/12/2026 (YC-06): loạt thử nghiệm N-of-1 — hiệu từng người + gộp + thành phần phương sai
        ra += _khoi_n_cua_1_g6(kq, nguon, f" — {nhan[0]}" if chinh == "n_cua_1" else "", tom)
    elif loai == "mo_ta_ca":  # 16/12/2026 (loại 3/23): báo cáo ca — diễn tiến từng chỉ số theo dòng thời gian
        ra += _khoi_mo_ta_ca_g6(kq, nguon, f" — {nhan[0]}" if chinh == "mo_ta_ca" else "")
    elif loai == "delphi":  # 16/12/2026 (loại 4/23): đồng thuận Delphi — phản hồi từng vòng + phân loại từng mục
        ra += _khoi_delphi_g6(kq, nguon, f" — {nhan[0]}" if chinh == "delphi" else "")
    elif loai == "gop_mang_luoi":  # 11/12/2026 (YC-06): gộp mạng lưới — đặc điểm mạng lưới, so với tham chiếu, đấu cặp,
        # từng thử nghiệm, không đồng nhất, không nhất quán; phân tích độ nhạy (nhãn §5) ⇒ dạng gọn «mạng lưới thay thế»
        ra += _khoi_gop_mang_luoi_g6(kq, nguon, f" — {nhan[0]}" if chinh == "gop_mang_luoi" else "", tom,
                                     gon=tuple(nhan) == NHAN_UOC_LUONG_DO_NHAY)
    else:
        return []
    return ra + [""]


#: nhãn loại kết thúc theo dõi của bảng đếm nguy cơ cạnh tranh
#: (không in mã 0/1/2 của biến sự kiện: số trong bản nháp phải có nguyên văn trong tóm tắt G6 — `kiem_so_trich_g6`)
_NHAN_LOAI_BIEN_CO_G6 = (("kiem_duyet", "Kiểm duyệt"), ("quan_tam", "Biến cố quan tâm"),
                         ("canh_tranh", "Biến cố cạnh tranh"))


def _bang_hr_canh_tranh_g6(bang: Any, cot_nhom: str, vai: str = "", do: str = "HR") -> list[str]:
    """Bảng HR của một mô hình (Fine–Gray hoặc Cox theo nguyên nhân) — hàng nhóm phơi nhiễm trước, hiệp biến sau; số
    chép nguyên văn (`hr`, `hr_ci_95`, `p`). `vai` chỉ gắn vào hàng nhóm của mô hình chính; `do` là tên thước đo ở đầu cột
    (Fine–Gray là SHR, đọc khác HR theo nguyên nhân)."""
    if not isinstance(bang, dict):
        return []
    ra = [f"| Biến | {do} | 95% CI | p |", "|---|---|---|---|"]
    for k, v in bang.items():
        if not isinstance(v, dict):
            continue
        ten = f"Nhóm phơi nhiễm `{_mot_dong(cot_nhom, 60)}` (1 so với 0){vai}" if k == "nhom" else \
            f"`{_mot_dong(k, 60)}` (hiệp biến hiệu chỉnh)"
        ra.append(f"| {ten} | {_so_g6(v.get('hr'))} | {_ci_g6(v.get('hr_ci_95'))} | {_p_g6(v.get('p'))} |")
    return ra


def _khoi_canh_tranh_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Nguy cơ cạnh tranh — Fine–Gray + Cox theo nguyên nhân + Aalen–Johansen (`phan_tich_thiet_ke_dac_thu.canh_tranh` =
    `mo_hinh_canh_tranh.phan_tich`) — 06/12/2026 (G6 phương án b, trọn vòng thuan_tap_canh_tranh): G7 không đọc loại này
    nên §3 kết cục chính của bản thảo chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`),
    không tự cộng/trừ. STROBE 14c (thời gian theo dõi: tổng và trung vị theo nhóm — khối `theo_doi`), 15 (số biến cố
    từng loại theo nhóm, tỷ lệ mắc tích luỹ theo mốc), 16a (ước lượng hiệu chỉnh kèm biến hiệu chỉnh; ước lượng thô ở
    phân tích độ nhạy §5). Ước lượng chính là SHR của nhóm (`uoc_luong_chinh` = «fine_gray.nhom»); HR theo nguyên nhân
    của CẢ HAI loại biến cố báo kèm (Latouche 2013, PMID 23415868)."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    cot_nhom = str(cot.get("nhom") or "nhóm")
    hb = [str(x) for x in cot.get("hiep_bien") or []]
    nn = kq.get("n_nhom") if isinstance(kq.get("n_nhom"), dict) else {}
    ra = [f"Nguy cơ cạnh tranh (G6, `{nguon}`): {_so_g6(kq.get('n'))} người (nhóm 0: {_so_g6(nn.get('0'))}; nhóm 1: "
          f"{_so_g6(nn.get('1'))}); {_phuong_phap_g6(kq)} {N}  "]
    td = kq.get("theo_doi") if isinstance(kq.get("theo_doi"), dict) else {}
    kh = kq.get("thoi_gian_khoang") if isinstance(kq.get("thoi_gian_khoang"), list) and \
        len(kq["thoi_gian_khoang"]) == 2 else [None, None]
    if vai and NHAN_UOC_LUONG_CHINH[0] not in vai:
        pass  # 25/12/2026: câu này từng lặp ở mọi phân tích phụ và độ nhạy; chỉ in ở phân tích chính
    elif td:
        t0, t1, tt_ = (td.get(x) if isinstance(td.get(x), dict) else {} for x in ("0", "1", "tong"))
        ra.append(f"Thời gian theo dõi (đơn vị của biến `{_mot_dong(cot.get('thoi_gian'), 60)}`): tổng thời gian quan "
                  f"sát {_so_g6(tt_.get('tong'))} (nhóm 0: {_so_g6(t0.get('tong'))}; nhóm 1: {_so_g6(t1.get('tong'))}); "
                  f"trung vị thời gian quan sát tới biến cố hoặc kiểm duyệt {_so_g6(tt_.get('trung_vi'))} (nhóm 0: "
                  f"{_so_g6(t0.get('trung_vi'))}; nhóm 1: {_so_g6(t1.get('trung_vi'))}); khoảng {_so_g6(kh[0])} đến "
                  f"{_so_g6(kh[1])} {N}  ")
    else:
        ra.append(f"Thời gian theo dõi: từ {_so_g6(kh[0])} đến {_so_g6(kh[1])} (đơn vị của biến "
                  f"`{_mot_dong(cot.get('thoi_gian'), 60)}`) {N}  ")
    dem = kq.get("dem") if isinstance(kq.get("dem"), dict) else {}
    if dem:
        ra += ["", "*Số người theo loại kết thúc theo dõi ở mỗi nhóm:*  ", "",
               "| Loại | Nhóm 0 | Nhóm 1 | Toàn mẫu |", "|---|---|---|---|"]
        for khoa, ten in _NHAN_LOAI_BIEN_CO_G6:
            ra.append(f"| {ten} | " + " | ".join(
                _so_g6((dem.get(g) if isinstance(dem.get(g), dict) else {}).get(khoa)) for g in ("0", "1", "tong"))
                + " |")
    fg = kq.get("fine_gray") if isinstance(kq.get("fine_gray"), dict) else {}
    # STROBE 2007 16a: nói rõ ước lượng đã hiệu chỉnh THEO những biến nào và vì sao chọn (K18 «biến được hiệu chỉnh»;
    # lượt 4 trọn vòng thuan_tap_canh_tranh 06/12 trượt G10 vì nhãn cũ chỉ ghi «theo các hiệp biến …»). Lý do chọn từng
    # biến nằm ở phần phân tích đa biến của SAP đã khoá — dẫn chiếu, không chép lại; không in chữ số (bộ tự kiểm số G6).
    hb_txt = (f" hiệu chỉnh theo các hiệp biến định trước {_ds_bien(hb)} (biến và lý do chọn theo phần "
              "phân tích đa biến của SAP đã khoá)") if hb else " (không hiệu chỉnh hiệp biến)"
    ra += ["", f"*Mô hình hazard dưới phân phối Fine–Gray{hb_txt}:*  ", ""]
    ra += _bang_hr_canh_tranh_g6(fg, cot_nhom, vai, "SHR")
    c = fg.get("nhom") if isinstance(fg.get("nhom"), dict) else None
    if c:
        ra += ["", f"Ước lượng chính{vai}: tỷ số hazard dưới phân phối (SHR) của nhóm{hb_txt} = {_so_g6(c.get('hr'))} "
                   f"(95% CI {_ci_g6(c.get('hr_ci_95'))}), p = {_p_g6(c.get('p'))} {N}  "]
    nng = kq.get("nguyen_nhan") if isinstance(kq.get("nguyen_nhan"), dict) else {}
    for khoa, ten in (("quan_tam", "biến cố quan tâm"), ("canh_tranh", "biến cố cạnh tranh")):
        if isinstance(nng.get(khoa), dict):
            ra += ["", f"*HR theo nguyên nhân — {ten} (Cox, loại biến cố kia coi là kiểm duyệt){hb_txt}:*  ", ""]
            ra += _bang_hr_canh_tranh_g6(nng[khoa], cot_nhom)
        elif khoa == "canh_tranh" and nng.get("ly_do_canh_tranh"):
            ra += ["", f"HR theo nguyên nhân của biến cố cạnh tranh: không ước lượng — "
                       f"{_loi_van(nng.get('ly_do_canh_tranh'))}  "]
    cif = kq.get("cif") if isinstance(kq.get("cif"), dict) else {}
    nhom_cif = cif.get("nhom") if isinstance(cif.get("nhom"), dict) else {}
    if nhom_cif:
        ra += ["", "*Tỷ lệ mắc tích luỹ Aalen–Johansen theo mốc thời gian (biến cố cạnh tranh không coi là kiểm "
                   "duyệt):*  ", "",
               # 26/12/2026: cột mốc từng in «12 | 24 | 36» không nói là tháng hay năm; đơn vị lấy từ nhãn của cột thời gian
               "| Nhóm | Mốc" + (f" (đơn vị của biến `{_mot_dong(cot['thoi_gian'], 60)}`)" if cot.get("thoi_gian") else "")
               + " | Số người còn nguy cơ | Biến cố quan tâm | 95% CI | Biến cố cạnh tranh | 95% CI |",
               "|---|---|---|---|---|---|---|"]
        for g in ("0", "1"):
            for m in nhom_cif.get(g) or []:
                if not isinstance(m, dict):
                    continue
                q = m.get("quan_tam") if isinstance(m.get("quan_tam"), dict) else {}
                k = m.get("canh_tranh") if isinstance(m.get("canh_tranh"), dict) else {}
                ra.append(f"| Nhóm {g} | {_so_g6(m.get('moc'))} | {_so_g6(m.get('n_rui_ro'))} | {_so_g6(q.get('uoc'))} | "
                          f"{_ci_g6(q.get('ci_95'))} | {_so_g6(k.get('uoc'))} | {_ci_g6(k.get('ci_95'))} |")
    tl = kq.get("ti_le") if isinstance(kq.get("ti_le"), dict) else {}
    if tl.get("p") is not None:
        ra += ["", f"Kiểm tra giả định hazard dưới phân phối tỷ lệ ({_mot_dong(tl.get('phep'), 160)}): hệ số = "
                   f"{_so_g6(tl.get('uoc'))}, z = {_so_g6(tl.get('z'))}, p = {_p_g6(tl.get('p'))} {N}  "]
    if kq.get("epv") is not None:
        ra.append(f"Số biến cố quan tâm mỗi hệ số của mô hình (EPV) = {_so_g6(kq.get('epv'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_ca_thuan_tap_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Ca–thuần tập — Cox có trọng số Prentice/Barlow (`phan_tich_thiet_ke_dac_thu.ca_thuan_tap` =
    `mo_hinh_ca_thuan_tap.phan_tich`) — 17/12/2026 (loại 8/23 của «Phạm vi mọi loại nghiên cứu»): G7 không đọc họ này nên
    §3 kết cục chính chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không tự cộng/
    trừ. STROBE 13a + Sharp 2014 (PMID 24972092): số người từng phần mẫu theo nhóm (tiểu thuần tập, ca trong và ngoài
    tiểu thuần tập) và tỷ lệ chọn; 14c: thời gian theo dõi TRONG TIỂU THUẦN TẬP (mẫu ngẫu nhiên của thuần tập nguồn);
    15: số ca và tỷ suất biến cố theo nhóm ước từ người–thời gian của tiểu thuần tập nhân nghịch đảo tỷ lệ chọn; 16a: HR
    hiệu chỉnh kèm biến hiệu chỉnh. Ước lượng chính theo `phuong_phap_chinh` (Prentice mặc định); cách đặt trọng số kia
    báo kèm làm độ nhạy (Barlow 1999, PMID 10580779)."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    cot_nhom = str(cot.get("nhom") or "nhóm")
    hb = [str(x) for x in cot.get("hiep_bien") or []]
    chinh = str(kq.get("phuong_phap_chinh") or "prentice")
    phu = "barlow" if chinh == "prentice" else "prentice"
    ten_pp = {"prentice": "trọng số Prentice", "barlow": "trọng số Barlow"}
    ra = [f"Ca–thuần tập (G6, `{nguon}`): mẫu phân tích {_so_g6(kq.get('n'))} người gồm tiểu thuần tập "
          f"{_so_g6(kq.get('n_tieu_thuan_tap'))} người chọn ngẫu nhiên từ thuần tập nguồn "
          f"{_so_g6(kq.get('n_thuan_tap'))} người (tỷ lệ chọn {_so_g6(kq.get('ty_le_chon'))}) và {_so_g6(kq.get('n_ca'))} "
          f"ca ({_so_g6(kq.get('n_ca_trong'))} trong, {_so_g6(kq.get('n_ca_ngoai'))} ngoài tiểu thuần tập); "
          f"{_phuong_phap_g6(kq)} {N}  "]
    dem = kq.get("dem") if isinstance(kq.get("dem"), dict) else {}
    if dem:
        ra += ["", "*Số người theo phần mẫu ở mỗi nhóm phơi nhiễm:*  ", "",
               "| Phần mẫu | Nhóm 0 | Nhóm 1 | Toàn mẫu |", "|---|---|---|---|"]
        for khoa, ten in (("mau", "Mẫu phân tích (tiểu thuần tập cùng mọi ca)"), ("tieu_thuan_tap", "Tiểu thuần tập"),
                          ("khong_ca_tieu", "Tiểu thuần tập không thành ca"), ("ca", "Ca"),
                          ("ca_trong", "Ca trong tiểu thuần tập"), ("ca_ngoai", "Ca ngoài tiểu thuần tập")):
            ra.append(f"| {ten} | " + " | ".join(
                _so_g6((dem.get(g) if isinstance(dem.get(g), dict) else {}).get(khoa)) for g in ("0", "1", "tong"))
                + " |")
    td = kq.get("theo_doi") if isinstance(kq.get("theo_doi"), dict) else {}
    kh = kq.get("thoi_gian_khoang") if isinstance(kq.get("thoi_gian_khoang"), list) and \
        len(kq["thoi_gian_khoang"]) == 2 else [None, None]
    if td and (not vai or NHAN_UOC_LUONG_CHINH[0] in vai):  # 25/12/2026: chỉ in ở phân tích chính
        t0, t1, tt_ = (td.get(x) if isinstance(td.get(x), dict) else {} for x in ("0", "1", "tong"))
        ra += ["", f"Thời gian theo dõi trong tiểu thuần tập (đơn vị của biến `{_mot_dong(cot.get('thoi_gian'), 60)}`): "
                   f"tổng {_so_g6(tt_.get('tong'))} (nhóm 0: {_so_g6(t0.get('tong'))}; nhóm 1: {_so_g6(t1.get('tong'))}); "
                   f"trung vị {_so_g6(tt_.get('trung_vi'))} (nhóm 0: {_so_g6(t0.get('trung_vi'))}; nhóm 1: "
                   f"{_so_g6(t1.get('trung_vi'))}); khoảng thời gian của mẫu {_so_g6(kh[0])} đến {_so_g6(kh[1])} {N}  "]
    ts_ = kq.get("ty_suat") if isinstance(kq.get("ty_suat"), dict) else {}
    if ts_:
        # 26/12/2026: «mỗi 1000 đơn vị người–thời gian» không cho biết là tháng hay năm; đơn vị lấy từ nhãn cột thời gian
        dv = f" (đơn vị của biến `{_mot_dong(cot['thoi_gian'], 60)}`)" if cot.get("thoi_gian") else ""
        moi_n = f"mỗi {_so_g6(kq.get('he_so_ty_suat'))} đơn vị người–thời gian{dv}"
        ra += ["", f"*Tỷ suất biến cố theo nhóm ước cho thuần tập nguồn (số ca chia người–thời gian của tiểu thuần tập "
                   f"nhân nghịch đảo tỷ lệ chọn; {moi_n}):*  ", "",
               f"| Nhóm | Số ca | Người–thời gian{dv} ước tính | Tỷ suất |", "|---|---|---|---|"]
        for g in ("0", "1", "tong"):
            x = ts_.get(g) if isinstance(ts_.get(g), dict) else {}
            ra.append(f"| {'Toàn mẫu' if g == 'tong' else f'Nhóm {g}'} | {_so_g6(x.get('ca'))} | "
                      f"{_so_g6(x.get('nguoi_thoi_gian_uoc'))} | {_so_g6(x.get('ty_suat'))} |")
        if kq.get("chenh_ty_suat") is not None and (not vai or NHAN_UOC_LUONG_CHINH[0] in vai):
            # STROBE 2007 16c: cạnh HR nêu số ca thêm mỗi đơn vị thời gian dùng (Vandenbroucke 2007, PMID 17941715)
            ra += ["", f"Chênh lệch tỷ suất biến cố giữa hai nhóm (nhóm 1 trừ nhóm 0), chưa hiệu chỉnh: "
                       f"{_so_g6(kq['chenh_ty_suat'])} ca {moi_n} {N}  "]
    # STROBE 2007 16a: nói rõ ước lượng đã hiệu chỉnh THEO những biến nào; lý do chọn ở phần đa biến của SAP đã khoá
    hb_txt = (f" hiệu chỉnh theo các hiệp biến định trước {_ds_bien(hb)} (biến và lý do chọn theo phần "
              "phân tích đa biến của SAP đã khoá)") if hb else " (không hiệu chỉnh hiệp biến)"
    for pp, nhan_vai in ((chinh, "phân tích chính"), (phu, "phân tích độ nhạy")):
        bang = kq.get(pp) if isinstance(kq.get(pp), dict) else {}
        if not bang:
            continue
        ra += ["", f"*Cox có trọng số — {ten_pp.get(pp, pp)} ({nhan_vai}){hb_txt}; KTC 95% từ sai số chuẩn vững theo "
                   "người:*  ", ""]
        ra += _bang_hr_canh_tranh_g6(bang, cot_nhom, vai if pp == chinh else "")
    c = (kq.get(chinh) or {}).get("nhom") if isinstance(kq.get(chinh), dict) else None
    if isinstance(c, dict):
        ra += ["", f"Ước lượng chính{vai}: tỷ số hazard (HR) của nhóm theo {ten_pp.get(chinh, chinh)}{hb_txt} = "
                   f"{_so_g6(c.get('hr'))} (95% CI {_ci_g6(c.get('hr_ci_95'))}), p = {_p_g6(c.get('p'))} {N}  "]
    c2 = (kq.get(phu) or {}).get("nhom") if isinstance(kq.get(phu), dict) else None
    if isinstance(c2, dict):
        ra.append(f"Phân tích độ nhạy theo {ten_pp.get(phu, phu)}: HR = {_so_g6(c2.get('hr'))} (95% CI "
                  f"{_ci_g6(c2.get('hr_ci_95'))}) {N}  ")
    tl = kq.get("ti_le") if isinstance(kq.get("ti_le"), dict) else {}
    if tl.get("p") is not None:
        ra += ["", f"Kiểm tra giả định hazard tỷ lệ ({_mot_dong(tl.get('phep'), 160)}): hệ số = {_so_g6(tl.get('uoc'))}, "
                   f"z = {_so_g6(tl.get('z'))}, p = {_p_g6(tl.get('p'))} {N}  "]
    if kq.get("epv") is not None:
        ra.append(f"Số ca mỗi hệ số của mô hình (EPV) = {_so_g6(kq.get('epv'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_giai_thua_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Thử nghiệm ngẫu nhiên giai thừa 2 × 2 — hồi quy tuyến tính kết cục theo hai yếu tố
    (`phan_tich_thiet_ke_dac_thu.giai_thua` = `mo_hinh_giai_thua.phan_tich`) — 17/12/2026 (loại 13/23 của «Phạm vi mọi
    loại nghiên cứu»): G7 không đọc họ này nên §3 kết cục chính chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ
    tự kiểm `kiem_so_trich_g6`), không tự cộng/trừ. CONSORT giai thừa 2023 (Kahan 2023, PMID 38051324): mục 17a kết
    quả cho TỪNG so sánh chính (yếu tố A, yếu tố B) và ước lượng tương tác A × B, đều kèm KTC 95%; mục 18b kết quả của
    TỪNG nhóm điều trị; phân tích nhiều nhánh là phân tích bổ sung. Không viết «α = …» (G7-AUTO-06 đối chiếu mọi
    «α = số» với SAP §12)."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    a_, b_ = cot.get("yeu_to_a"), cot.get("yeu_to_b")
    ra = [f"Thử nghiệm ngẫu nhiên giai thừa 2 × 2 (G6, `{nguon}`): {_so_g6(kq.get('n'))} người được phân tích, "
          f"yếu tố A = `{a_}`, yếu tố B = `{b_}`, {_so_g6(kq.get('so_tham_so'))} tham số hồi quy; "
          f"{_phuong_phap_g6(kq)} {N}  "]
    nhom = kq.get("nhom") if isinstance(kq.get("nhom"), dict) else {}
    if nhom:
        nhan = (("00", "Chứng kép (không A, không B)"), ("10", "Chỉ A"), ("01", "Chỉ B"), ("11", "A + B"))
        ra += ["", "*Kết cục theo bốn nhóm điều trị (CONSORT giai thừa 2023 mục 18b):*  ", "",
               "| Nhóm điều trị | n | Trung bình | Độ lệch chuẩn |", "|---|---|---|---|"]
        for m, t in nhan:
            g = nhom.get(m) if isinstance(nhom.get(m), dict) else {}
            ra.append(f"| {t} | {_so_g6(g.get('n'))} | {_so_g6(g.get('trung_binh'))} | {_so_g6(g.get('dlc'))} |")
    hb = [str(c) for c in cot.get("hiep_bien") or []]
    theo = ("; hiệu chỉnh yếu tố kia và " + ", ".join(f"`{c}`" for c in hb)) if hb else "; hiệu chỉnh yếu tố kia"
    for k, t in (("hieu_ung_a", "hiệu ứng chính của yếu tố A"), ("hieu_ung_b", "hiệu ứng chính của yếu tố B")):
        u = kq.get(k) if isinstance(kq.get(k), dict) else None
        if u:
            ra += ["", f"Ước lượng chính{vai} — {t} (mọi người được phân yếu tố so với không được phân, «at the "
                       f"margins»): hiệu số trung bình = {_so_g6(u.get('uoc'))} (95% CI {_ci_g6(u.get('ci_95'))}), "
                       f"p = {_p_g6(u.get('p'))}{theo} {N}  "]
    tt = kq.get("tuong_tac") if isinstance(kq.get("tuong_tac"), dict) else {}
    tu = tt.get("uoc") if isinstance(tt.get("uoc"), dict) else None
    if tu:
        ra.append(f"Tương tác A × B (mô hình có số hạng tương tác): {_so_g6(tu.get('uoc'))} (95% CI "
                  f"{_ci_g6(tu.get('ci_95'))}), p = {_p_g6(tu.get('p'))} — KTC rộng là đặc tính của thiết kế, không "
                  f"phải bằng chứng KHÔNG có tương tác {N}  ")
    tang = tt.get("tang") if isinstance(tt.get("tang"), dict) else {}
    for k, t in (("a_khi_khong_b", "yếu tố A khi không có B"), ("a_khi_co_b", "yếu tố A khi có B"),
                 ("b_khi_khong_a", "yếu tố B khi không có A"), ("b_khi_co_a", "yếu tố B khi có A")):
        u = tang.get(k) if isinstance(tang.get(k), dict) else None
        if u:
            ra.append(f"Hiệu ứng trong tầng — {t}: {_so_g6(u.get('uoc'))} (95% CI {_ci_g6(u.get('ci_95'))}) {N}  ")
    nn = kq.get("nhieu_nhanh") if isinstance(kq.get("nhieu_nhanh"), dict) else {}
    for k, t in (("chi_a", "chỉ A"), ("chi_b", "chỉ B"), ("ca_hai", "A + B")):
        u = nn.get(k) if isinstance(nn.get(k), dict) else None
        if u:
            ra.append(f"Phân tích bổ sung — nhiều nhánh, {t} so với chứng kép: {_so_g6(u.get('uoc'))} (95% CI "
                      f"{_ci_g6(u.get('ci_95'))}), p = {_p_g6(u.get('p'))} {N}  ")
    tho = kq.get("tho") if isinstance(kq.get("tho"), dict) else {}
    hs = tho.get("he_so") if isinstance(tho.get("he_so"), dict) else {}
    for k, t in (("yeu_to_a", "yếu tố A"), ("yeu_to_b", "yếu tố B")):
        u = hs.get(k) if isinstance(hs.get(k), dict) else None
        if u:
            ra.append(f"Ước lượng thô (chỉ hai yếu tố, chưa hiệu chỉnh hiệp biến) — {t}: {_so_g6(u.get('uoc'))} "
                      f"(95% CI {_ci_g6(u.get('ci_95'))}) {N}  ")
    if kq.get("luu_y"):
        ra.append(f"Lưu ý diễn giải của G6: {_loi_van(kq.get('luu_y'))}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_di_truyen_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Liên quan di truyền — logistic cộng tính theo số bản sao alen thứ yếu
    (`phan_tich_thiet_ke_dac_thu.di_truyen` = `mo_hinh_lien_quan_di_truyen.phan_tich`) — 17/12/2026 (loại 12/23 của
    «Phạm vi mọi loại nghiên cứu»): G7 không đọc họ này nên §3 kết cục chính chỉ là ô chờ dù G6 đã tính đủ. Chép số
    nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không tự cộng/trừ, không lấy mũ hệ số. STREGA 2009: mục 13a số người
    định kiểu gen thành công ở từng nhóm, 12f cân bằng Hardy–Weinberg ở nhóm chứng (kiểm định chính xác), 12a mô hình
    di truyền; STROBE 2007 mục 16a tỷ số chênh kèm KTC 95% và ước lượng thô đặt cạnh ước lượng hiệu chỉnh. Không viết
    «α = …» (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12)."""
    N = NHAN_DOI_CHIEU_G6
    ra = [f"Nghiên cứu liên quan di truyền (G6, `{nguon}`): {_so_g6(kq.get('n'))} người có kiểu gen đọc được "
          f"({_so_g6(kq.get('n_ca'))} ca, {_so_g6(kq.get('n_chung'))} chứng), {_so_g6(kq.get('so_tham_so'))} tham số "
          f"hồi quy; {_phuong_phap_g6(kq)} {N}  "]
    dem = kq.get("dem_kieu_gen") if isinstance(kq.get("dem_kieu_gen"), dict) else {}
    maf = kq.get("maf") if isinstance(kq.get("maf"), dict) else {}
    if dem:
        # nhãn hàng mở bằng «Đồng hợp»/«Dị hợp» (STREGA 2009 mục 14a, 15: K18 nhận bảng theo từng kiểu gen từ chính hàng
        # bảng — dòng nhãn in nghiêng kết thúc bằng «:» không phải bằng chứng); số 0, 1, 2 nằm trong tóm tắt G6
        nhan = {"0": "Đồng hợp alen chính (0 bản sao alen thứ yếu)", "1": "Dị hợp (1 bản sao alen thứ yếu)",
                "2": "Đồng hợp alen thứ yếu (2 bản sao alen thứ yếu)"}
        ca, ch = (dem.get("ca") or {}), (dem.get("chung") or {})
        # nhãn KHÔNG chứa số (năm, số mục): bộ tự kiểm `kiem_so_trich_g6` bỏ cả bản nháp Kết quả nếu một số không có
        # nguyên văn trong tóm tắt G6 (17/12/2026: «STREGA 2009 mục 14a, 15» làm mất cả khối kết quả của giả lập)
        ra += ["", "*Tần số kiểu gen — số người theo từng kiểu gen (số bản sao alen thứ yếu) và tần số alen thứ yếu "
                   "theo nhóm:*  ", "",
               "| Kiểu gen | Nhóm bệnh | Nhóm chứng |", "|---|---|---|"]
        for g in ("0", "1", "2"):
            ra.append(f"| {nhan[g]} | {_so_g6(ca.get(g))} | {_so_g6(ch.get(g))} |")
        if maf:
            mc, mh = (maf.get("ca") or {}), (maf.get("chung") or {})
            ra.append(f"| Tần số alen thứ yếu (95% CI) | {_so_g6(mc.get('maf'))} ({_ci_g6(mc.get('ci_95'))}) | "
                      f"{_so_g6(mh.get('maf'))} ({_ci_g6(mh.get('ci_95'))}) |")
    hwe = kq.get("hwe_chung") if isinstance(kq.get("hwe_chung"), dict) else {}
    if hwe:
        ra += ["", f"Cân bằng Hardy–Weinberg ở nhóm CHỨNG (kiểm định chính xác, Wigginton 2005): p = "
                   f"{_p_g6(hwe.get('p_chinh_xac'))}; dị hợp quan sát {_so_g6(hwe.get('di_hop_quan_sat'))} so với kỳ "
                   f"vọng {_so_g6(hwe.get('di_hop_ky_vong'))} {N}  "]
    orr = kq.get("or_moi_alen") if isinstance(kq.get("or_moi_alen"), dict) else None
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    hb = [str(c) for c in cot.get("hiep_bien") or []]
    theo = ("; hiệu chỉnh theo " + ", ".join(f"`{c}`" for c in hb)) if hb else "; không hiệp biến"
    if orr:
        ra += ["", f"Ước lượng chính{vai}: tỷ số chênh cho mỗi bản sao alen thứ yếu (mô hình CỘNG TÍNH định trước) = "
                   f"{_so_g6(orr.get('uoc'))} (95% CI {_ci_g6(orr.get('ci_95'))}), p = {_p_g6(orr.get('p'))}{theo} "
                   f"{N}  "]
    tho = kq.get("tho") if isinstance(kq.get("tho"), dict) else {}
    tr = tho.get("or") if isinstance(tho.get("or"), dict) else None
    if tr:
        ra.append(f"Ước lượng thô (chỉ kiểu gen, chưa hiệu chỉnh hiệp biến): tỷ số chênh mỗi bản sao alen = "
                  f"{_so_g6(tr.get('uoc'))} (95% CI {_ci_g6(tr.get('ci_95'))}), p = {_p_g6(tr.get('p'))} {N}  ")
    xh = kq.get("xu_huong") if isinstance(kq.get("xu_huong"), dict) else {}
    if xh:
        ra.append(f"Kiểm định xu hướng Cochran–Armitage trên bảng kiểu gen (Sasieni 1997): χ² = "
                  f"{_so_g6(xh.get('chi_binh_phuong'))}, p = {_p_g6(xh.get('p'))} {N}  ")
    mk = kq.get("mo_hinh_khac") if isinstance(kq.get("mo_hinh_khac"), dict) else {}
    for ma_, nhan_ in (("troi", "mô hình trội (mang ít nhất một bản sao alen thứ yếu)"),
                       ("lan", "mô hình lặn (đồng hợp alen thứ yếu)")):
        m_ = mk.get(ma_) if isinstance(mk.get(ma_), dict) else {}
        o_ = m_.get("or") if isinstance(m_.get("or"), dict) else None
        if o_:
            ra.append(f"Phân tích bổ sung — {nhan_}: tỷ số chênh = {_so_g6(o_.get('uoc'))} (95% CI "
                      f"{_ci_g6(o_.get('ci_95'))}), p = {_p_g6(o_.get('p'))} {N}  ")
    g2 = mk.get("kieu_gen_2df") if isinstance(mk.get("kieu_gen_2df"), dict) else {}
    if g2:
        od = g2.get("or_di_hop") if isinstance(g2.get("or_di_hop"), dict) else {}
        oh = g2.get("or_dong_hop") if isinstance(g2.get("or_dong_hop"), dict) else {}
        ra.append(f"Phân tích bổ sung — mô hình kiểu gen 2 bậc tự do: dị hợp so với đồng hợp alen chính "
                  f"{_so_g6(od.get('uoc'))} (95% CI {_ci_g6(od.get('ci_95'))}); đồng hợp alen thứ yếu "
                  f"{_so_g6(oh.get('uoc'))} (95% CI {_ci_g6(oh.get('ci_95'))}); kiểm định tỷ số hợp lý so với mô hình "
                  f"chỉ hằng số χ² = {_so_g6(g2.get('lr'))} ({_so_g6(g2.get('df'))} bậc tự do), p = "
                  f"{_p_g6(g2.get('p'))} {N}  ")
    if kq.get("luu_y"):
        ra.append(f"Lưu ý diễn giải của G6: {_loi_van(kq.get('luu_y'))}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_sinh_thai_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Nghiên cứu sinh thái — nhị thức âm theo khu vực, offset log số ca kỳ vọng (`phan_tich_thiet_ke_dac_thu.sinh_thai`
    = `mo_hinh_sinh_thai.phan_tich`) — 17/12/2026 (loại 11/23 của «Phạm vi mọi loại nghiên cứu»): G7 không đọc họ này
    nên §3 kết cục chính chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không tự
    cộng/trừ, không lấy mũ hệ số. STROBE 13a: số khu vực phân tích; 15: số ca quan sát, kỳ vọng và SMR theo tam phân vị
    phơi nhiễm; 16a: tỷ số tỷ suất kèm KTC 95%; lưu ý ngụy biện sinh thái của bộ máy (Morgenstern 1995, PMID 7639884).
    Không viết «α = …» (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12) — quá phân tán báo bằng θ."""
    N = NHAN_DOI_CHIEU_G6
    ra = [f"Nghiên cứu sinh thái (G6, `{nguon}`): {_so_g6(kq.get('n'))} khu vực phân tích, "
          f"{_so_g6(kq.get('so_tham_so'))} tham số hồi quy; {_phuong_phap_g6(kq)} {N}  "]
    tam = kq.get("tam_phan_vi") if isinstance(kq.get("tam_phan_vi"), dict) else {}
    tong = kq.get("tong") if isinstance(kq.get("tong"), dict) else {}
    if tam or tong:
        ra += ["", "*Số ca quan sát (O), số ca kỳ vọng (E) và SMR = O/E theo tam phân vị phơi nhiễm khu vực:*  ", "",
               "| Tam phân vị | Khoảng phơi nhiễm | Số khu vực | O | E | SMR (95% CI) |", "|---|---|---|---|---|---|"]
        for g in sorted(tam):
            t = tam[g] if isinstance(tam[g], dict) else {}
            kh = t.get("phoi_nhiem") if isinstance(t.get("phoi_nhiem"), list) else []
            ra.append(f"| {g} | {_ci_g6(kh) if len(kh) == 2 else '—'} | {_so_g6(t.get('n'))} | {_so_g6(t.get('o'))} | "
                      f"{_le_g6(t.get('e'), 1)} | {_so_g6(t.get('smr'))} ({_ci_g6(t.get('ci_95'))}) |")
        if tong:
            ra.append(f"| Toàn bộ | — | {_so_g6(kq.get('n'))} | {_so_g6(tong.get('o'))} | {_le_g6(tong.get('e'), 1)} | "
                      f"{_so_g6(tong.get('smr'))} ({_ci_g6(tong.get('ci_95'))}) |")
    rr = kq.get("rr") if isinstance(kq.get("rr"), dict) else None
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    hb = [str(c) for c in cot.get("covariates") or []]
    # STROBE 2007 mục 16a: nêu biến đã hiệu chỉnh và đặt ước lượng thô cạnh ước lượng hiệu chỉnh
    theo = ("; hiệu chỉnh theo hiệp biến khu vực " + ", ".join(f"`{c}`" for c in hb) if hb else
            "; không hiệp biến khu vực") + ", tuổi–giới chuẩn hoá qua số ca kỳ vọng"
    if rr:
        ra += ["", f"Ước lượng chính{vai}: tỷ số tỷ suất mỗi {_so_g6(kq.get('delta'))} đơn vị phơi nhiễm khu vực = "
                   f"{_so_g6(rr.get('uoc'))} (95% CI {_ci_g6(rr.get('ci_95'))}), p = {_p_g6(rr.get('p'))}{theo} {N}  "]
    tho = kq.get("tho") if isinstance(kq.get("tho"), dict) else {}
    tr = tho.get("rr") if isinstance(tho.get("rr"), dict) else None
    if tr:
        ra.append(f"Ước lượng thô (chưa hiệu chỉnh hiệp biến khu vực; tuổi–giới vẫn chuẩn hoá qua số ca kỳ vọng): tỷ số "
                  f"tỷ suất = {_so_g6(tr.get('uoc'))} (95% CI {_ci_g6(tr.get('ci_95'))}), p = {_p_g6(tr.get('p'))} "
                  f"{N}  ")
    qp = kq.get("quasi_poisson") if isinstance(kq.get("quasi_poisson"), dict) else {}
    qr = qp.get("rr") if isinstance(qp.get("rr"), dict) else None
    if qr:
        ra.append(f"Phân tích bổ sung quasi-Poisson: tỷ số tỷ suất = {_so_g6(qr.get('uoc'))} (95% CI "
                  f"{_ci_g6(qr.get('ci_95'))}), p = {_p_g6(qr.get('p'))}; φ Pearson = {_so_g6(qp.get('phi'))} {N}  ")
    th = kq.get("theta") if isinstance(kq.get("theta"), dict) else {}
    qpt = kq.get("qua_phan_tan") if isinstance(kq.get("qua_phan_tan"), dict) else {}
    if th or qpt:
        ra.append(f"Quá phân tán giữa khu vực: θ = {_so_g6(th.get('uoc'))}; tỷ số hợp lý nhị thức âm so với Poisson = "
                  f"{_so_g6(qpt.get('lr'))}, p = {_p_g6(qpt.get('p'))} {N}  ")
    vf = kq.get("vif") if isinstance(kq.get("vif"), dict) else {}
    if vf:
        # bộ máy ghi phơi nhiễm dưới khoá `phoi_nhiem`, bài phải gọi đúng tên biến đã khai (24/12/2026)
        ten = {"phoi_nhiem": cot.get("phoi_nhiem") or "phoi_nhiem"}
        ra.append("Hệ số phóng đại phương sai (VIF): "
                  + "; ".join(f"`{ten.get(k, k)}` {_so_g6(v)}" for k, v in vf.items()) + f" {N}  ")
    if kq.get("luu_y"):
        ra.append(f"Lưu ý diễn giải của G6: {_loi_van(kq.get('luu_y'))}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_sccs_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Chuỗi ca tự đối chứng — Poisson có điều kiện theo người (`phan_tich_thiet_ke_dac_thu.sccs` =
    `mo_hinh_sccs.phan_tich`) — 17/12/2026 (loại 10/23 của «Phạm vi mọi loại nghiên cứu»): G7 không đọc họ này nên §3
    kết cục chính chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không tự cộng/trừ.
    STROBE 13a + Petersen 2016 (PMID 27618829): số ca, số ca mang thông tin, cửa sổ nguy cơ định trước; 14c: độ dài giai
    đoạn quan sát; 15: số biến cố và người–ngày theo khoảng; 16a: IRR kèm KTC 95% và kiểm phơi nhiễm phụ thuộc biến cố
    (Whitaker 2006, PMID 16220518)."""
    N = NHAN_DOI_CHIEU_G6
    cs = kq.get("cua_so") if isinstance(kq.get("cua_so"), dict) else {}
    ra = [f"Chuỗi ca tự đối chứng (G6, `{nguon}`): {_so_g6(kq.get('n'))} ca, trong đó {_so_g6(kq.get('n_thong_tin'))} "
          f"ca mang thông tin về IRR; cửa sổ nguy cơ ngày {_so_g6(cs.get('dau'))}–{_so_g6(cs.get('cuoi'))} sau ngày bắt "
          f"đầu phơi nhiễm ({_so_g6(cs.get('do_dai'))} ngày); {_phuong_phap_g6(kq)} {N}  "]
    dem = kq.get("dem") if isinstance(kq.get("dem"), dict) else {}
    if dem:
        ra += ["", "*Số biến cố và người–ngày theo khoảng thời gian (mọi ca):*  ", "",
               "| Khoảng | Số biến cố | Người–ngày |", "|---|---|---|"]
        for khoa, ten in (("nguy_co", "Cửa sổ nguy cơ"), ("truoc", "Cửa sổ trước phơi nhiễm"),
                          ("doi_chung", "Thời gian đối chứng"), ("tong", "Toàn bộ giai đoạn quan sát")):
            x = dem.get(khoa) if isinstance(dem.get(khoa), dict) else None
            if x is not None:
                ra.append(f"| {ten} | {_so_g6(x.get('bien_co'))} | {_so_g6(x.get('nguoi_ngay'))} |")
    if kq.get("quan_sat_trung_vi") is not None:
        # STROBE 2007 14c: thời gian theo dõi của chuỗi ca là giai đoạn quan sát định trước của từng ca
        kh = kq.get("quan_sat_khoang") if isinstance(kq.get("quan_sat_khoang"), list) else []
        ra += ["", f"Thời gian theo dõi (giai đoạn quan sát) mỗi ca: trung vị {_so_g6(kq.get('quan_sat_trung_vi'))} ngày"
                   + (f" (thấp nhất {_so_g6(kh[0])}, cao nhất {_so_g6(kh[1])} ngày)" if len(kh) == 2 else "")
                   + f" {N}  "]
    bang = kq.get("bang") if isinstance(kq.get("bang"), dict) else {}
    c = bang.get("nguy_co") if isinstance(bang.get("nguy_co"), dict) else None
    if isinstance(c, dict):
        ra += ["", f"Ước lượng chính{vai}: " "tỷ số tỷ suất (IRR) của cửa sổ nguy cơ so với thời gian đối chứng của chính "
                   f"các ca = {_so_g6(c.get('irr'))} (95% CI {_ci_g6(c.get('irr_ci_95'))}), p = {_p_g6(c.get('p'))} "
                   f"{N}  "]
    t = bang.get("truoc") if isinstance(bang.get("truoc"), dict) else None
    if isinstance(t, dict):
        ra.append(f"Cửa sổ trước phơi nhiễm (tham số riêng của mô hình): IRR = {_so_g6(t.get('irr'))} (95% CI "
                  f"{_ci_g6(t.get('irr_ci_95'))}), p = {_p_g6(t.get('p'))} {N}  ")
    kt = kq.get("kiem_truoc") if isinstance(kq.get("kiem_truoc"), dict) else {}
    if kt.get("irr") is not None and kt.get("mo_hinh") == "phu":
        ra += ["", f"Kiểm phơi nhiễm phụ thuộc biến cố (mô hình phụ có cửa sổ {_so_g6(kt.get('do_dai'))} ngày trước phơi "
                   f"nhiễm): IRR = {_so_g6(kt.get('irr'))} (95% CI {_ci_g6(kt.get('irr_ci_95'))}), "
                   f"p = {_p_g6(kt.get('p'))} {N}  "]
        hn = kt.get("nguy_co") if isinstance(kt.get("nguy_co"), dict) else None
        if hn and hn.get("irr") is not None:
            # cách xử lý định trước khi phơi nhiễm phụ thuộc biến cố (Farrington 1995): IRR cửa sổ nguy cơ của chính mô
            # hình có cửa sổ trước tách riêng — chép để người đọc so với ước lượng chính
            ra.append(f"IRR cửa sổ nguy cơ trong mô hình có cửa sổ trước phơi nhiễm tách riêng = {_so_g6(hn.get('irr'))} "
                      f"(95% CI {_ci_g6(hn.get('irr_ci_95'))}), p = {_p_g6(hn.get('p'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


#: tên đại lượng hiệu ứng có trọng số của IPTW theo khoá của bộ máy (`mo_hinh_diem_xu_huong.HIEU_UNG`)
_TEN_HIEU_UNG_IPTW_G6 = {"rd": "Hiệu nguy cơ", "rr": "Tỷ số nguy cơ", "or": "Tỷ số chênh", "md": "Hiệu trung bình"}


def _khoi_diem_xu_huong_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Điểm xu hướng — trọng số nghịch đảo xác suất điều trị (`phan_tich_thiet_ke_dac_thu.diem_xu_huong` =
    `mo_hinh_diem_xu_huong.phan_tich`) — 06/12/2026 (G6 phương án b, trọn vòng thuan_tap_diem_xu_huong): G7 không đọc loại
    này nên §3 kết cục chính của bản thảo chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm
    `kiem_so_trich_g6`), không tự tính. STROBE 12a/16a + Austin & Stuart 2015 (PMID 26238958): ước lượng đích (ATE/ATT),
    biến của mô hình điểm xu hướng, cân bằng TỪNG biến trước/sau trọng số so ngưỡng định trước, chồng lấn điểm xu hướng,
    trọng số lớn nhất và cỡ mẫu hiệu dụng; ước lượng chính là hiệu nguy cơ (nhị phân) hoặc hiệu trung bình (liên tục) có
    trọng số (`uoc_luong_chinh`), báo kèm tỷ số nguy cơ/tỷ số chênh có trọng số và kết cục có trọng số theo nhóm."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    cot_nhom = str(cot.get("nhom") or "nhóm")
    hb = [str(x) for x in cot.get("hiep_bien") or []]
    nn = kq.get("n_nhom") if isinstance(kq.get("n_nhom"), dict) else {}
    uoc = str(kq.get("uoc_luong") or "ATE")
    nhi_phan = kq.get("kieu_ket_cuc") == "nhi_phan"
    ten_uoc = {"ATE": "hiệu ứng trung bình trên cả quần thể nghiên cứu (ATE)",
               "ATT": "hiệu ứng trung bình trên nhóm được điều trị (ATT)"}.get(uoc, uoc)
    ra = [f"Điểm xu hướng — trọng số nghịch đảo xác suất điều trị (G6, `{nguon}`): {_so_g6(kq.get('n'))} người (nhóm 0: "
          f"{_so_g6(nn.get('0'))}; nhóm 1: {_so_g6(nn.get('1'))}); ước lượng đích là {ten_uoc}; "
          f"{_phuong_phap_g6(kq)} {N}  "]
    if hb:
        # STROBE 16a: nói rõ cân bằng THEO những biến nào và vì sao chọn — dẫn chiếu SAP đã khoá, không in chữ số
        ra.append(f"Mô hình điểm xu hướng (hồi quy logistic của biến `{_mot_dong(cot_nhom, 60)}`) gồm các biến gây nhiễu "
                  f"định trước {_ds_bien(hb)}; mọi ước lượng có trọng số dưới đây là ước lượng hiệu "
                  f"chỉnh theo các biến này (biến và lý do chọn theo phần phân tích đa biến của SAP đã khoá) {N}  ")
    cb = [x for x in kq.get("can_bang") or [] if isinstance(x, dict)]
    if cb:
        ra += ["", f"*Cân bằng hiệp biến — hiệu số trung bình chuẩn hoá (SMD) trước và sau trọng số (ngưỡng "
                   f"{_so_g6(kq.get('smd_nguong'))}):*  ", "",
               "| Biến | SMD trước trọng số | SMD sau trọng số |", "|---|---|---|"]
        ra += [f"| `{_mot_dong(x.get('bien'), 60)}` | {_so_g6(x.get('smd_truoc'))} | {_so_g6(x.get('smd_sau'))} |"
               for x in cb]
        ra += ["", f"SMD tuyệt đối lớn nhất sau trọng số = {_so_g6(kq.get('smd_max_sau'))} {N}  "]
    dx = kq.get("diem_xu_huong") if isinstance(kq.get("diem_xu_huong"), dict) else {}
    kc = dx.get("khoang_chung") if isinstance(dx.get("khoang_chung"), list) and len(dx["khoang_chung"]) == 2 \
        else [None, None]
    tso = kq.get("trong_so") if isinstance(kq.get("trong_so"), dict) else {}
    ess = tso.get("ess") if isinstance(tso.get("ess"), dict) else {}
    ngoai = "không người nào" if dx.get("ngoai_khoang") == 0 else f"{_so_g6(dx.get('ngoai_khoang'))} người"
    ra.append(f"Chồng lấn điểm xu hướng: khoảng chung của hai nhóm từ {_so_g6(kc[0])} đến {_so_g6(kc[1])}, "
              f"{ngoai} ngoài khoảng chung; trọng số lớn nhất {_so_g6(tso.get('max'))}; "
              f"cỡ mẫu hiệu dụng (Kish) nhóm 0: {_so_g6(ess.get('0'))}, nhóm 1: {_so_g6(ess.get('1'))} {N}  ")
    th = kq.get("ket_cuc_tho") if isinstance(kq.get("ket_cuc_tho"), dict) else {}
    if th:
        # STROBE 15: số biến cố theo nhóm (thô, chưa trọng số); liên tục: trung bình (độ lệch chuẩn) — kèm ước lượng
        # chưa hiệu chỉnh của STROBE 16a
        def _g(g: str) -> dict:
            return th.get(g) if isinstance(th.get(g), dict) else {}

        if nhi_phan:
            ra.append("Số biến cố quan sát (thô, chưa trọng số): " + "; ".join(
                f"nhóm {g}: {_so_g6(_g(g).get('bien_co'))}/{_so_g6(_g(g).get('n'))} ({_pt_g6(_g(g).get('ty_le'))})"
                for g in ("0", "1")) + f" {N}  ")
        else:
            ra.append("Kết cục thô (chưa trọng số): " + "; ".join(
                f"nhóm {g}: trung bình {_so_g6(_g(g).get('trung_binh'))} (độ lệch chuẩn "
                f"{_so_g6(_g(g).get('do_lech_chuan'))}; n = {_so_g6(_g(g).get('n'))})" for g in ("0", "1")) + f" {N}  ")
    tb = kq.get("ket_cuc_co_trong_so") if isinstance(kq.get("ket_cuc_co_trong_so"), dict) else {}
    in_tb = _pt_g6 if nhi_phan else _so_g6
    ra.append(f"{'Tỷ lệ kết cục' if nhi_phan else 'Trung bình kết cục'} có trọng số: nhóm 0 = {in_tb(tb.get('0'))}; "
              f"nhóm 1 = {in_tb(tb.get('1'))} {N}  ")
    hq = kq.get("hieu_qua") if isinstance(kq.get("hieu_qua"), dict) else {}
    ly_do = kq.get("ly_do_khong_uoc_luong") if isinstance(kq.get("ly_do_khong_uoc_luong"), dict) else {}
    chinh = str(kq.get("uoc_luong_chinh") or "")
    ra += ["", f"*Hiệu ứng có trọng số của `{_mot_dong(cot_nhom, 60)}` (nhóm 1 so với nhóm 0; GLM có trọng số chỉ "
               "gồm nhóm, sai số chuẩn sandwich):*  ", "", "| Đại lượng | Ước lượng | 95% CI | p |", "|---|---|---|---|"]
    for khoa in (("rd", "rr", "or") if nhi_phan else ("md",)):
        h = hq.get(khoa)
        ten = _TEN_HIEU_UNG_IPTW_G6.get(khoa, khoa) + (vai if khoa == chinh else "")
        if not isinstance(h, dict):
            if ly_do.get(khoa):
                ra.append(f"| {ten} | không ước lượng — {_mot_dong(ly_do.get(khoa), 120)} | | |")
            continue
        u, ci = (h.get("ty_so"), h.get("ty_so_ci_95")) if khoa in ("rr", "or") else (h.get("uoc"), h.get("ci_95"))
        ra.append(f"| {ten} | {_so_g6(u)} | {_ci_g6(ci)} | {_p_g6(h.get('p'))} |")
    c = hq.get(chinh) if isinstance(hq.get(chinh), dict) else None
    if c:
        ra += ["", f"Ước lượng chính{vai}: {_TEN_HIEU_UNG_IPTW_G6.get(chinh, chinh).lower()} có trọng số ({uoc}) = "
                   f"{_so_g6(c.get('uoc'))} (95% CI {_ci_g6(c.get('ci_95'))}), p = {_p_g6(c.get('p'))} {N}  "]
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


#: nhãn hệ số của mô hình nhị thức âm (thang log) — hằng số và nhóm; hiệp biến in tên cột kèm vai «hiệu chỉnh»
_NHAN_HE_SO_NB_G6 = {"hang_so": "Hằng số (log tỷ suất của nhóm 0 khi hiệp biến bằng 0)"}


def _khoi_dong_thuan_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None) -> list[str]:
    """Đồng thuận hai phương pháp đo — Bland–Altman + ICC (`phan_tich_thiet_ke_dac_thu.dong_thuan` =
    `mo_hinh_dong_thuan`) — 06/12/2026 (G6 phương án b, trọn vòng cat_ngang_dong_thuan): G7 không đọc loại này nên §3
    kết cục chính của bản thảo chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không
    tự cộng/trừ hay đổi sang phần trăm. GRRAS 2011 (PMID 21130355) mục 13: trình bày đồng thuận kèm độ bất định — độ
    chệch và từng giới hạn đồng thuận 95% kèm KTC 95% (Bland & Altman 1999, PMID 10501650), ICC kèm loại mô hình/kiểu/đơn
    vị và KTC (Koo & Li 2016, PMID 27330520); đối chiếu cận ngoài KTC với ngưỡng Δ định trước; chệch tỷ lệ và phân phối
    của hiệu là căn cứ đọc giới hạn đồng thuận."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    a_, b_ = str(cot.get("phuong_phap_a") or "phương pháp A"), str(cot.get("phuong_phap_b") or "phương pháp B")
    chieu = _mot_dong(kq.get("chieu_hieu") or f"{a_} − {b_}", 120)
    ra = [f"Đồng thuận hai phương pháp đo (G6, `{nguon}`): {_so_g6(kq.get('n'))} người đủ cả hai phép đo; "
          f"{re.sub('^đồng thuận hai phương pháp đo — ', '', _phuong_phap_g6(kq))} {N}  "]
    # 07/12/2026 (lượt trọn vòng l7): STROBE 2007 mục 14b — số người thiếu dữ liệu cho MỖI biến quan tâm (ở đây là
    # từng phép đo). Chép nguyên văn `thieu_theo_bien` + `n_loai_thieu` của tóm tắt G6; tóm tắt cũ không có số theo cột
    # thì không in (không suy từ n tổng — số không có nguyên văn trong tóm tắt bị bộ tự kiểm coi là bịa)
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng phép đo (đếm trước khi loại, G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} người" for k, v in tb.items())
                  + (f"; {_so_g6(tom.get('n_loai_thieu'))} người không đủ cả hai phép đo bị loại khỏi phân tích "
                     "(phân tích ca đầy đủ, không điền khuyết)" if (tom or {}).get("n_loai_thieu") is not None else "")
                  + f" {N}  ")
    mt = kq.get("mo_ta") if isinstance(kq.get("mo_ta"), dict) else {}
    if mt:
        ra += ["", "*Giá trị của từng phương pháp trên cùng người:*  ", "",
               "| Phương pháp | Trung bình | Độ lệch chuẩn |", "|---|---|---|"]
        for k, ten in (("a", a_), ("b", b_)):
            v = mt.get(k) if isinstance(mt.get(k), dict) else {}
            ra.append(f"| `{_mot_dong(ten, 60)}` | {_so_g6(v.get('tb'))} | {_so_g6(v.get('dlc'))} |")
    dc = kq.get("do_chech") if isinstance(kq.get("do_chech"), dict) else {}
    if dc:
        ra += ["", f"Ước lượng chính{vai}: độ chệch (trung bình của hiệu {chieu}) = {_so_g6(dc.get('uoc'))} (95% CI "
                   f"{_ci_g6(dc.get('ci_95'))}); độ lệch chuẩn của hiệu = {_so_g6(kq.get('dlc_hieu'))} {N}  "]
    gh = kq.get("gioi_han_dong_thuan") if isinstance(kq.get("gioi_han_dong_thuan"), dict) else {}
    if gh:
        # 07/12/2026: không in hằng «1,96» — `kiem_so_trich_g6` coi mọi số không có nguyên văn trong tóm tắt G6 là số
        # bịa; định nghĩa giới hạn đã nằm trong câu phương pháp chép từ G6 ở dòng đầu khối
        ra += ["", "*Giới hạn đồng thuận 95% và KTC 95% của từng giới hạn:*  ",
               "", "| Giới hạn | Ước lượng | 95% CI |", "|---|---|---|"]
        for k, ten in (("duoi", "Giới hạn dưới"), ("tren", "Giới hạn trên")):
            v = gh.get(k) if isinstance(gh.get(k), dict) else {}
            ra.append(f"| {ten} | {_so_g6(v.get('uoc'))} | {_ci_g6(v.get('ci_95'))} |")
    ng = kq.get("ngoai_gioi_han") if isinstance(kq.get("ngoai_gioi_han"), dict) else {}
    if ng.get("so") is not None:
        ra.append(f"Số người có hiệu nằm ngoài giới hạn đồng thuận: {_so_g6(ng.get('so'))} "
                  f"({_pt_g6(ng.get('ty_le'))}) {N}  ")
    nl = kq.get("nguong_lam_sang") if isinstance(kq.get("nguong_lam_sang"), dict) else {}
    if nl.get("delta") is not None:
        d = _so_g6(nl.get("delta"))
        ket = ("cả hai cận ngoài của KTC 95% của giới hạn đồng thuận nằm trong ±" + d if nl.get("ktc_trong_nguong") else
               "hai giới hạn đồng thuận nằm trong ±" + d + " nhưng cận ngoài KTC 95% của chúng vượt ngưỡng"
               if nl.get("gioi_han_trong_nguong") else "giới hạn đồng thuận vượt ngưỡng ±" + d)
        ra.append(f"Đối chiếu ngưỡng chấp nhận định trước Δ = {d}: {ket} {N}  ")
    ic = kq.get("icc") if isinstance(kq.get("icc"), dict) else {}
    if ic.get("uoc") is not None:
        xl = ic.get("xep_loai") if isinstance(ic.get("xep_loai"), dict) else {}
        muc = [_mot_dong(xl.get(k), 30) for k in ("duoi", "tren")]
        ra.append(f"ICC (mô hình {_mot_dong(ic.get('mo_hinh'), 40)}, {_mot_dong(ic.get('kieu'), 40)}, "
                  f"{_mot_dong(ic.get('don_vi'), 30)}) = {_so_g6(ic.get('uoc'))} (95% CI {_ci_g6(ic.get('ci_95'))}); "
                  f"xếp loại theo KTC 95%: «{'» đến «'.join(dict.fromkeys(muc))}» {N}  ")
    ct = kq.get("chech_ty_le") if isinstance(kq.get("chech_ty_le"), dict) else {}
    if ct.get("do_doc") is not None:
        ra.append(f"Chệch tỷ lệ (hồi quy hiệu theo trung bình hai phép đo): độ dốc = {_so_g6(ct.get('do_doc'))} (95% CI "
                  f"{_ci_g6(ct.get('ci_95'))}), p = {_p_g6(ct.get('p'))} {N}  ")
    ch = kq.get("chuan_hieu") if isinstance(kq.get("chuan_hieu"), dict) else {}
    if ch.get("p") is not None:
        ra.append(f"Phân phối của hiệu (Shapiro–Wilk): W = {_so_g6(ch.get('w'))}, p = {_p_g6(ch.get('p'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_nhi_thuc_am_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Nhị thức âm — kết cục ĐẾM có thời gian phơi nhiễm (`phan_tich_thiet_ke_dac_thu.nhi_thuc_am` = hồi quy NB2 liên
    kết log, offset log thời gian) — 06/12/2026 (G6 phương án b, trọn vòng rct_nhi_thuc_am): G7 không đọc loại này nên
    §3 kết cục chính của bản thảo chỉ là ô chờ dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`),
    không tự lấy mũ hệ số hiệp biến. CONSORT 2025 mục kết quả theo nhóm + ước lượng hiệu ứng: TỪNG nhóm có số biến cố,
    tổng thời gian phơi nhiễm và tỷ suất thô (`ty_suat_tho`); ước lượng chính là tỷ số tỷ suất của nhóm (`irr`) kèm KTC
    95%; kèm tham số phân tán θ, kiểm định quá phân tán so với Poisson và số người không có biến cố quan sát/kỳ vọng —
    bằng chứng cho lựa chọn nhị thức âm (Gardner 1995, PMID 7501743; Keene 2007, PMID 17230434)."""
    N = NHAN_DOI_CHIEU_G6
    cot = kq.get("cot") if isinstance(kq.get("cot"), dict) else {}
    cot_nhom = str(cot.get("nhom") or "nhóm")
    cot_tg = str(cot.get("thoi_gian_phoi_nhiem") or "")
    hb = [str(x) for x in cot.get("covariates") or []]
    nn = kq.get("n_nhom") if isinstance(kq.get("n_nhom"), dict) else {}
    ra = [f"Hồi quy nhị thức âm cho kết cục đếm (G6, `{nguon}`): {_so_g6(kq.get('n'))} người (nhóm 0: "
          f"{_so_g6(nn.get('0'))}; nhóm 1: {_so_g6(nn.get('1'))}); {_phuong_phap_g6(kq)} {N}  "]
    if hb:
        ra.append(f"Mô hình hiệu chỉnh theo các hiệp biến định trước {_ds_bien(hb)} (biến và lý do chọn "
                  f"theo phần phân tích đa biến của SAP đã khoá) {N}  ")
    ts = kq.get("ty_suat_tho") if isinstance(kq.get("ty_suat_tho"), dict) else {}
    if ts:
        don_vi = f"đơn vị của biến `{_mot_dong(cot_tg, 60)}`" if cot_tg else "đơn vị thời gian của đề cương"
        ra += ["", f"*Số biến cố, thời gian phơi nhiễm và tỷ suất thô theo nhóm (thời gian tính theo {don_vi}):*  ", "",
               "| Nhóm | Số biến cố | Tổng thời gian phơi nhiễm | Tỷ suất thô (biến cố / đơn vị thời gian) |",
               "|---|---|---|---|"]
        for g in ("0", "1"):
            v = ts.get(g) if isinstance(ts.get(g), dict) else {}
            ra.append(f"| Nhóm {g} (n = {_so_g6(nn.get(g))}) | {_so_g6(v.get('bien_co'))} | {_so_g6(v.get('thoi_gian'))} | "
                      f"{_so_g6(v.get('ty_suat'))} |")
    hs = kq.get("he_so") if isinstance(kq.get("he_so"), dict) else {}
    if hs:
        ra += ["", "*Hệ số của mô hình (thang log — log tỷ số tỷ suất):*  ", "",
               "| Hệ số | Ước lượng (log) | Sai số chuẩn | 95% CI (log) | p |", "|---|---|---|---|---|"]
        for k, v in hs.items():
            if not isinstance(v, dict):
                continue
            ten = _NHAN_HE_SO_NB_G6.get(k) or (f"Nhóm phơi nhiễm `{_mot_dong(cot_nhom, 60)}` (1 so với 0)" if k == "nhom"
                                               else f"`{_mot_dong(k, 60)}` (hiệp biến hiệu chỉnh)")
            ra.append(f"| {ten} | {_so_g6(v.get('uoc'))} | {_so_g6(v.get('se'))} | {_ci_g6(v.get('ci_95'))} | "
                      f"{_p_g6(v.get('p'))} |")
    irr = kq.get("irr") if isinstance(kq.get("irr"), dict) else {}
    if irr:
        ra += ["", f"Ước lượng chính{vai}: tỷ số tỷ suất (IRR) của nhóm `{_mot_dong(cot_nhom, 60)}` (nhóm 1 so với nhóm 0) "
                   f"= {_so_g6(irr.get('uoc'))} (95% CI {_ci_g6(irr.get('ci_95'))}), p = {_p_g6(irr.get('p'))} {N}  "]
    th = kq.get("theta") if isinstance(kq.get("theta"), dict) else {}
    qp = kq.get("qua_phan_tan") if isinstance(kq.get("qua_phan_tan"), dict) else {}
    if th.get("uoc") is not None:
        # KHÔNG viết «α = …»: trong bản thảo α là mức ý nghĩa đã chốt (G7-AUTO-06 đối chiếu mọi «α = số» với SAP §12)
        ra.append(f"Tham số hình dạng của nhị thức âm (θ) = {_so_g6(th.get('uoc'))} (sai số chuẩn "
                  f"{_so_g6(th.get('se'))}); hệ số phân tán (bằng 1/θ) = {_so_g6(kq.get('alpha'))} {N}  ")
    if qp.get("p") is not None:
        ra.append(f"Kiểm định tỷ số hợp lý nhị thức âm so với Poisson (quá phân tán): thống kê (LR) = "
                  f"{_so_g6(qp.get('lr'))}, p = {_p_g6(qp.get('p'))} {N}  ")
    s0 = kq.get("so_0") if isinstance(kq.get("so_0"), dict) else {}
    if s0.get("quan_sat") is not None:
        # «mô hình <số>» bị bộ đổi số coi là số hiệu tham chiếu (giữ 15 chữ số lẻ) ⇒ «theo mô hình là <số>»
        ra.append(f"Số người không có biến cố nào: quan sát {_so_g6(s0.get('quan_sat'))}, kỳ vọng theo mô hình là "
                  f"{_so_g6(s0.get('ky_vong'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _moc_g6(v: Any) -> str:
    """Thời điểm của lịch đo: số nguyên in không có phần lẻ («6», không «6.0» — 24/12/2026: bảng theo thời điểm đo từng
    in «0.0», cột nhóm in mã «0»/«1»); mốc lẻ giữ đủ chữ số («1,5»). Bản nháp vẫn giữ số nguyên văn của tệp G6 kèm dấu
    in."""
    if not isinstance(v, float) or not math.isfinite(v):
        return _so_g6(v)
    le = 0 if v.is_integer() else len(repr(v).partition(".")[2])
    return _so_g6(v) + (f"⟦{le}⟧" if le <= 3 else "")


def _khoi_do_lap_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Đo lặp — mô hình hỗn hợp/GEE (`phan_tich_thiet_ke_dac_thu.do_lap` = `mo_hinh_do_lap.phan_tich`) — 06/12/2026 (G6
    phương án b, trọn vòng rct_do_lap): G7 không đọc loại này nên §3 kết cục chính của bản thảo chỉ là ô chờ dù G6 đã
    tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), không tự cộng/trừ. CONSORT/STROBE: kết quả từng nhóm ở
    TỪNG thời điểm (bảng mô tả theo mốc — trung bình, KTC 95%; không thay ước lượng của mô hình) + ước lượng chính là hệ
    số `uoc_luong_chinh` (hiệu độ dốc nhóm × thời gian) kèm KTC 95%; thời gian theo dõi là lịch đo (khoảng thời điểm, số
    lần đo mỗi người) — không có người-năm."""
    import mo_hinh_do_lap as MDL  # noqa: PLC0415

    N = NHAN_DOI_CHIEU_G6
    sl = kq.get("so_lan_do") if isinstance(kq.get("so_lan_do"), dict) else {}
    kh = kq.get("thoi_diem_khoang") if isinstance(kq.get("thoi_diem_khoang"), list) and \
        len(kq["thoi_diem_khoang"]) == 2 else [None, None]
    nn = kq.get("n_nguoi_nhom") if isinstance(kq.get("n_nguoi_nhom"), dict) else {}
    ra = [f"Đo lặp (G6, `{nguon}`): {_so_g6(kq.get('n_nguoi'))} người, {_so_g6(kq.get('n_quan_sat'))} lần đo"
          + (f" (nhóm 0: {_so_g6(nn.get('0'))} người; nhóm 1: {_so_g6(nn.get('1'))} người)" if nn else "")
          + f"; {_phuong_phap_g6(kq)} {N}  ",
          f"Thời gian theo dõi: thời điểm đo từ {_moc_g6(kh[0])} đến {_moc_g6(kh[1])} (đơn vị của lịch đo trong đề "
          f"cương); số lần đo mỗi người từ {_so_g6(sl.get('it_nhat'))} đến {_so_g6(sl.get('nhieu_nhat'))}, trung vị "
          f"{_so_g6(sl.get('trung_vi'))}; {_so_g6(sl.get('so_nguoi_mot_lan'))} người chỉ có một lần đo — mọi lần đo sẵn "
          f"có đều vào mô hình, không điền khuyết {N}  ", ""]
    moc = [m for m in kq.get("mo_ta_theo_moc") or [] if isinstance(m, dict)]
    if moc:
        ra += ["*Kết cục theo thời điểm đo ở mỗi nhóm (mô tả — không thay ước lượng của mô hình):*  ", "",
               "| Thời điểm | Nhóm | n | Trung bình | SD | 95% CI |", "|---|---|---|---|---|---|"]
        ra += [f"| {_moc_g6(m.get('thoi_diem'))} | "
               f"{'Nhóm `' + _mot_dong(m.get('nhom'), 40) + '`' if m.get('nhom') not in (None, '') else 'toàn mẫu'} | "
               f"{_so_g6(m.get('n'))} | {_so_g6(m.get('tb'))} | {_so_g6(m.get('sd'))} | {_ci_g6(m.get('ci_95'))} |"
               for m in moc]
        ra.append("")
    hs = kq.get("he_so") if isinstance(kq.get("he_so"), dict) else {}
    chinh = kq.get("uoc_luong_chinh")
    nhan = MDL.NHAN_HE_SO if "nhom" in hs else MDL.NHAN_HE_SO_MOT_NHOM
    logit = kq.get("kieu_ket_cuc") == "nhi_phan"
    ra += [f"| Hệ số | Ước lượng{' (log-odds)' if logit else ''} | Sai số chuẩn | Bậc tự do | 95% CI | p |",
           "|---|---|---|---|---|---|"]
    for k, v in hs.items():
        if not isinstance(v, dict):
            continue
        bac = _so_g6(v.get("df")) if v.get("df") is not None else "không áp dụng (sai số chuẩn vững, phân phối chuẩn)"
        ra.append(f"| {nhan.get(k, k)}{vai if k == chinh else ''} | {_so_g6(v.get('uoc'))} | {_so_g6(v.get('se'))} | "
                  f"{bac} | {_ci_g6(v.get('ci_95'))} | {_p_g6(v.get('p'))} |")
    c = hs.get(chinh) if isinstance(hs.get(chinh), dict) else None
    if c:
        ra += ["", f"Ước lượng chính{vai}: {nhan.get(chinh, chinh)} = {_so_g6(c.get('uoc'))} (95% CI "
                   f"{_ci_g6(c.get('ci_95'))}), p = {_p_g6(c.get('p'))} {N}  "]
        if logit and c.get("or") is not None:
            ra.append(f"Tỷ số số chênh tương ứng (OR) = {_so_g6(c.get('or'))} (95% CI {_ci_g6(c.get('or_ci_95'))}) {N}  ")
    if kq.get("icc") is not None:
        ra.append(f"Tương quan trong người (ICC) = {_so_g6(kq.get('icc'))}; phương sai giữa người = "
                  f"{_so_g6(kq.get('sigma2_u'))}, phương sai trong người = {_so_g6(kq.get('sigma2_e'))} {N}  ")
    pt = kq.get("phi_tuyen") if isinstance(kq.get("phi_tuyen"), dict) else {}
    if pt.get("p") is not None:
        ra.append(f"Kiểm tra giả định xu hướng tuyến tính theo thời gian (thêm số hạng bậc hai): χ² = "
                  f"{_so_g6(pt.get('thong_ke'))} (df = {_so_g6(pt.get('df'))}), p = {_p_g6(pt.get('p'))} {N}  ")
    elif pt.get("ly_do"):
        ra.append(f"Kiểm tra giả định xu hướng tuyến tính: {_loi_van(pt.get('ly_do'))}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(x)} {N}  " for x in kq.get("canh_bao") or [] if isinstance(x, str)]
    return ra


def _khoi_truoc_sau_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Trước–sau GHÉP CẶP (`phan_tich_thiet_ke_dac_thu.truoc_sau`) — 05/12/2026 (M7 bước 3, lượt trọn vòng ts2): G7
    không đọc loại này nên §3 kết cục chính, §4 kết cục phụ và §5 độ nhạy của bản thảo chỉ là ô chờ dù G6 đã tính đủ.
    Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`). STROBE 15: chỉ số tóm tắt theo thời gian là tỷ lệ/trung bình ở
    từng lần đo; nhị phân kèm bảng cặp 2×2 (bảng nền của McNemar). Mốc theo dõi (vd «6 tháng», STROBE 14c) không nằm
    trong tóm tắt G6: câu «Thời gian theo dõi» của biến thể in một lần, kèm lịch đánh giá của G1 (25/12/2026 — trước đó
    câu «hai lần đo trên cùng người» lặp ở mọi phân tích mà không nói cách nhau bao lâu)."""
    N = NHAN_DOI_CHIEU_G6
    ra = [f"Trước–sau ghép cặp (G6, `{nguon}`): {_so_g6(kq.get('n'))} người đủ hai lần đo; "
          f"{_phuong_phap_g6(kq)} {N}  ", ""]
    if kq.get("kieu_ket_cuc") == "nhi_phan":
        bc = kq.get("bang_cap") if isinstance(kq.get("bang_cap"), dict) else {}
        ra += ["*Bảng cặp trước–sau (số người):*  ", "",
               "| Lúc vào | Lần đo sau: có kết cục | Lần đo sau: không có kết cục |", "|---|---|---|",
               f"| Có kết cục | {_so_g6(bc.get('ca_hai_duong'))} | {_so_g6(bc.get('truoc_duong_sau_am'))} |",
               f"| Không có kết cục | {_so_g6(bc.get('truoc_am_sau_duong'))} | {_so_g6(bc.get('ca_hai_am'))} |", "",
               f"Chỉ số tóm tắt theo thời gian: tỷ lệ có kết cục lúc vào {_so_g6(kq.get('ty_le_truoc'))}, ở lần đo sau "
               f"{_so_g6(kq.get('ty_le_sau'))} {N}  ",
               f"Hiệu tỷ lệ ghép cặp (sau − trước){vai}: {_so_g6(kq.get('hieu_ty_le'))} (95% CI "
               f"{_ci_g6(kq.get('ci_95'))}); McNemar χ² = {_so_g6(kq.get('chi2'))}, p = {_p_g6(kq.get('p'))}; "
               f"McNemar mid-p (phân tích độ nhạy) p = {_p_g6(kq.get('p_mid'))} {N}  "]
    else:
        ra += [f"Chỉ số tóm tắt theo thời gian: trung bình lúc vào {_so_g6(kq.get('tb_truoc'))} (SD "
               f"{_so_g6(kq.get('sd_truoc'))}), ở lần đo sau {_so_g6(kq.get('tb_sau'))} (SD {_so_g6(kq.get('sd_sau'))}) "
               f"{N}  ",
               f"Hiệu trung bình ghép cặp (sau − trước){vai}: {_so_g6(kq.get('hieu_tb'))} (95% CI "
               f"{_ci_g6(kq.get('ci_95'))}); SD của hiệu = {_so_g6(kq.get('sd_hieu'))}; t = {_so_g6(kq.get('t'))} "
               f"(df = {_so_g6(kq.get('df'))}), p = {_p_g6(kq.get('p'))}; hiệu số chuẩn hoá d_z = "
               f"{_so_g6(kq.get('d_z'))} {N}  "]
        if kq.get("tuong_quan") is not None:
            # «r = …» sau dấu hai chấm bị bộ đổi số coi là ký hiệu tiếng Anh, giữ nguyên 16 chữ số lẻ ⇒ «(r) = …»
            ra.append(f"Tương quan giữa hai lần đo (r) = {_so_g6(kq.get('tuong_quan'))} {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(c)} {N}  " for c in kq.get("canh_bao") or [] if isinstance(c, str)]
    return ra


def _dong_tuong_dong_g7(sap: Optional[dict]) -> list[str]:
    """Kế hoạch đánh giá tương đồng ban đầu ĐÃ KHOÁ ở SAP §3 (`hop_dong_sap.tom_tat_g7` → «tuong_dong»; thiết kế một
    nhóm/một nhánh: lý do không đánh giá) — 08/12/2026 (việc 3, K18 TREND 2004 mục 15: bản thảo trọn vòng không nêu).
    Đặt ngay sau Bảng 1; SAP không có câu ⇒ không in gì."""
    td = str((sap or {}).get("tuong_dong") or "").strip()
    return [f"*Tương đồng ban đầu (SAP §3 đã khoá):* {CTB.hoa_dau(td)}.  ", ""] if td else []


def _khoi_ban_do_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None) -> list[str]:
    """Bản đồ chứng cứ của tổng quan phạm vi (`phan_tich_thiet_ke_dac_thu.ban_do` = `mo_hinh_ban_do.phan_tich`) —
    11/12/2026 (YC-06): bảng số nguồn theo nhóm kèm tỷ lệ và KTC 95% Wilson (PRISMA-ScR mục 18 và 21: đặc điểm nguồn và
    tổng hợp kết quả), bảng chéo hai chiều và danh sách ô KHÔNG có nguồn (khoảng trống chứng cứ — mục 21, tổng hợp
    theo mục tiêu). Mô tả, không gộp hiệu ứng, không kiểm định. Chỉ chép số nguyên văn của tóm tắt (bộ tự kiểm
    `kiem_so_trich_g6`); không in mã nhóm (chỉ nhãn từ điển), không tự đổi tỷ lệ sang phần trăm."""
    N = NHAN_DOI_CHIEU_G6
    ra = [f"Bản đồ chứng cứ (G6, `{nguon}`){vai}: {_so_g6(kq.get('n_nguon'))} nguồn có mã theo biến "
          f"`{_mot_dong(kq.get('bien'), 60)}`, {_so_g6(kq.get('n_thieu'))} nguồn thiếu mã (loại khỏi mẫu số); "
          f"{_phuong_phap_g6(kq)} {N}  ", "",
          "| Nhóm | Số nguồn | Tỷ lệ | 95% CI (Wilson) |", "|---|---|---|---|"]
    for g in kq.get("nhom") or []:
        if isinstance(g, dict):
            ra.append(f"| {_mot_dong(g.get('nhan'), 120)} | {_so_g6(g.get('n'))} | {_so_g6(g.get('ty_le'))} | "
                      f"{_ci_g6(g.get('ci_95_wilson'))} |")
    ch = kq.get("bang_cheo") if isinstance(kq.get("bang_cheo"), dict) else {}
    if ch.get("o"):
        ra += ["", f"*Bản đồ hai chiều theo `{_mot_dong(ch.get('bien_cheo'), 60)}` "
                   f"({_so_g6(ch.get('n'))} nguồn đủ hai mã):*  ", "",
               "| | " + " | ".join(_mot_dong(x, 60) for x in ch.get("nhan_cot") or []) + " |",
               "|---|" + "---|" * len(ch.get("nhan_cot") or [])]
        for nh, hang in zip(ch.get("nhan_hang") or [], ch.get("o") or []):
            ra.append(f"| {_mot_dong(nh, 60)} | " + " | ".join(_so_g6(x) for x in hang) + " |")
        trong = [o for o in ch.get("o_trong") or [] if isinstance(o, dict)]
        ra += ["", f"Ô không có nguồn: {_so_g6(ch.get('so_o_trong'))}/{_so_g6(ch.get('so_o'))}"
                   + (" — " + "; ".join(f"{_mot_dong(o.get('nhan_hang'), 60)} × {_mot_dong(o.get('nhan_cot'), 60)}"
                                        for o in trong) if trong else "")
                   + ". Ô trống là khoảng trống chứng cứ trong mẫu nguồn đã tìm, không phải bằng chứng «không có tác "
                     f"dụng» {N}  "]
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng biến lập bản đồ (G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} nguồn" for k, v in tb.items()) + f" {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(c)} {N}  " for c in kq.get("canh_bao") or [] if isinstance(c, str)]
    return ra


def _khoi_mr_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None) -> list[str]:
    """Ngẫu nhiên Mendel hai mẫu (`phan_tich_thiet_ke_dac_thu.mr` = `mo_hinh_mr.phan_tich`) — 10/12/2026 (YC-06): bảng
    ba ước lượng (IVW tác động ngẫu nhiên nhân tính là chính; MR-Egger và trung vị có trọng số là độ nhạy — STROBE-MR
    11b, 13) và dòng giả định biến công cụ (F từng SNP, Q Cochran, hệ số chặn MR-Egger, I²GX — STROBE-MR 12b). Chỉ chép
    số nguyên văn của tóm tắt (bộ tự kiểm `kiem_so_trich_g6`), kể cả ngưỡng (`nguong` của kết quả)."""
    N = NHAN_DOI_CHIEU_G6
    i_, e_, w_ = (kq.get(k) if isinstance(kq.get(k), dict) else {} for k in ("ivw", "egger", "trung_vi"))
    f = kq.get("f") if isinstance(kq.get("f"), dict) else {}
    ng = kq.get("nguong") if isinstance(kq.get("nguong"), dict) else {}
    ra = [f"Ngẫu nhiên Mendel hai mẫu (G6, `{nguon}`): {_so_g6(kq.get('n_snp'))} SNP làm biến công cụ; "
          f"{_phuong_phap_g6(kq)} {N}  ", "",
          "| Phương pháp | Ước lượng nhân quả (β) | 95% CI | p |", "|---|---|---|---|",
          f"| IVW tác động ngẫu nhiên nhân tính{vai} | {_so_g6(i_.get('beta'))} | {_ci_g6(i_.get('ci_95'))} | "
          f"{_p_g6(i_.get('p'))} |",
          f"| MR-Egger (độ dốc) | {_so_g6(e_.get('beta'))} | {_ci_g6(e_.get('ci_95'))} | {_p_g6(e_.get('p'))} |",
          f"| Trung vị có trọng số | {_so_g6(w_.get('beta'))} | {_ci_g6(w_.get('ci_95'))} | {_p_g6(w_.get('p'))} |",
          "",
          f"Giả định biến công cụ: thống kê F trung bình {_so_g6(f.get('tb'))}, thấp nhất {_so_g6(f.get('min'))}; "
          f"{'không SNP nào' if f.get('so_duoi_10') == 0 else _so_g6(f.get('so_duoi_10')) + ' SNP'} có F dưới ngưỡng "
          f"{_so_g6(ng.get('f'))}; Q Cochran của IVW = "
          f"{_so_g6(i_.get('q'))} (p = {_p_g6(i_.get('p_q'))}); hệ số chặn MR-Egger {_so_g6(e_.get('chan'))} "
          f"(95% CI {_ci_g6(e_.get('ci_95_chan'))}; p = {_p_g6(e_.get('p_chan'))}); I²GX = {_so_g6(e_.get('i2_gx'))} "
          f"(ngưỡng {_so_g6(ng.get('i2_gx'))}) {N}  "]
    # 10/12/2026 (lượt trọn vòng 7, K18): thang trình bày (STROBE-MR 11b — SAP §4 của biến thể), liên quan SNP–kết cục
    # từng SNP (STROBE-MR 11a = «summary measures» của STROBE 2007 mục 15) và dữ liệu thiếu theo biến (STROBE 2007 mục
    # 14b — chép nguyên văn `thieu_theo_bien` + `n_loai_thieu` của tóm tắt G6, không suy từ n)
    # KHÔNG ghi «SAP §4» hay «KTC 95%»: chữ số ngoài tóm tắt G6 ⇒ `kiem_so_trich_g6` bỏ CẢ khối (lượt 8); «95% CI» là
    # cụm cố định tự kiểm miễn
    ra += ["", "Thang trình bày: ước lượng nhân quả là thay đổi của kết cục trên mỗi độ lệch chuẩn phơi nhiễm, kèm 95% CI "
               "(theo kế hoạch phân tích đã khoá).  ",
           f"Liên quan SNP–kết cục và SNP–phơi nhiễm của {_so_g6(kq.get('n_snp'))} SNP (β và sai số chuẩn từ hai GWAS) "
           f"trình bày theo từng SNP ở hình phân tán và hình tỷ số Wald từng SNP của G6 {N}  "]
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại, G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} SNP" for k, v in tb.items())
                  + (f"; {_so_g6(tom.get('n_loai_thieu'))} SNP thiếu bị loại khỏi phân tích (ca đầy đủ, không điền "
                     "khuyết)" if (tom or {}).get("n_loai_thieu") is not None else "") + f" {N}  ")
    ra += [f"Cảnh báo của G6: {_loi_van(c)} {N}  " for c in kq.get("canh_bao") or [] if isinstance(c, str)]
    return ra


def _khoi_n_cua_1_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None) -> list[str]:
    """Loạt thử nghiệm N-of-1 (`phan_tich_thiet_ke_dac_thu.n_cua_1` = `mo_hinh_n_cua_1.phan_tich`) — 11/12/2026 (YC-06,
    lượt trọn vòng 7): G7 không đọc họ này nên §3 Kết cục chính và §5 độ nhạy in «chưa có thông tin» dù G6 đã tính đủ.
    Hiệu trung bình quần thể (t một mẫu trên trung bình từng người — Jiang 2025), hiệu B − A của từng chu kỳ, bảng từng
    người kèm phân loại MÔ TẢ theo vị trí KTC, thành phần phương sai σ · ψ và tương quan giữa hai chu kỳ trong cùng một
    người (CENT 2015 mục 17a, 17a.1, 18). Chỉ chép số nguyên văn của tóm tắt (bộ tự kiểm `kiem_so_trich_g6`); không in
    số mục chuẩn hay mức KTC bằng chữ số ngoài tóm tắt («95% CI» là cụm cố định tự kiểm miễn)."""
    N = NHAN_DOI_CHIEU_G6
    g, ps, pl, sh = (kq.get(k) if isinstance(kq.get(k), dict) else {}
                     for k in ("gop", "phuong_sai", "phan_loai", "shapiro"))
    ra = [f"Loạt thử nghiệm N-of-1 (G6, `{nguon}`): {_so_g6(kq.get('n_nguoi'))} thử nghiệm N-of-1 (mỗi người một thử "
          f"nghiệm) được gộp; {_phuong_phap_g6(kq)} {N}  ", "",
          "| Ước lượng | Hiệu B − A | 95% CI | p |", "|---|---|---|---|",
          f"| Hiệu trung bình quần thể (t một mẫu trên trung bình từng người){vai} | {_so_g6(g.get('tb'))} | "
          f"{_ci_g6(g.get('ci_95'))} | {_p_g6(g.get('p'))} |", "",
          f"t = {_so_g6(g.get('t'))}, df = {_so_g6(g.get('df'))}; độ lệch chuẩn của trung bình từng người "
          f"{_so_g6(g.get('sd_giua'))} {N}  ",
          f"Kết quả về tương quan trong cùng một người và tương tác điều trị × người: độ lệch chuẩn trong người σ = "
          f"{_so_g6(ps.get('sigma'))}; độ lệch chuẩn tương tác ψ = {_so_g6(ps.get('psi'))}"
          # tóm tắt sinh trước 11/12/2026 không có khoá này ⇒ bỏ vế (không in ô «G6 không ghi» giữa câu)
          + (f"; tương quan giữa hiệu của hai chu kỳ trong cùng một người = "
             f"{_so_g6(ps.get('tuong_quan_trong_nguoi'))}" if ps.get("tuong_quan_trong_nguoi") is not None else "")
          + f"; tỷ lệ phương sai của trung bình từng người do tương tác = {_so_g6(ps.get('ty_le_tuong_tac'))} {N}  "]
    if sh:
        ra.append(f"Giả định phân phối chuẩn của trung bình từng người: Shapiro–Wilk W = {_so_g6(sh.get('W'))}, p = "
                  f"{_p_g6(sh.get('p'))} {N}  ")
    tck = [c for c in kq.get("theo_chu_ky") or [] if isinstance(c, dict)]
    if tck and tck[0].get("cot"):  # 25/12/2026: bài in «B − A» ở mọi bảng mà không nói B, A là điều kiện nào
        ra.insert(1, f"Hiệu B − A của chu kỳ đầu là «`{_mot_dong(tck[0]['cot'], 40)}`»; các chu kỳ sau lấy "
                     f"hiệu cùng chiều {N}  ")
    if tck:
        ra += ["", f"*Hiệu B − A theo từng chu kỳ trên người có trong ước lượng (mô tả, không kiểm định)* {N}  ", "",
               "| Chu kỳ | Biến | n | Trung bình | SD |", "|---|---|---|---|---|",
               *[f"| {_so_g6(c.get('chu_ky'))} | `{_mot_dong(c.get('cot'), 40)}` | {_so_g6(c.get('n'))} | "
                 f"{_so_g6(c.get('tb'))} | {_so_g6(c.get('sd'))} |" for c in tck]]
    tung = [t for t in kq.get("tung_nguoi") or [] if isinstance(t, dict)]
    if tung:
        nhan_kl = {"duoi_0": "dưới 0", "tren_0": "trên 0", "chua_0": "chứa 0", "mot_chu_ky": "một chu kỳ — không có KTC"}
        ra += ["", f"*Hiệu B − A từng người (trung bình qua các chu kỳ của chính người đó; phân loại theo vị trí 95% CI "
                   f"so với 0 là MÔ TẢ)* {N}  ", "",
               "| Người | Số chu kỳ | Trung bình | 95% CI | Vị trí 95% CI |", "|---|---|---|---|---|",
               *[f"| `{_mot_dong(t.get('nguoi'), 30)}` | {_so_g6(t.get('k'))} | {_so_g6(t.get('tb'))} | "
                 f"{_ci_g6(t.get('ci_95')) if t.get('ci_95') else '—'} | "
                 f"{nhan_kl.get(str(t.get('ket_luan')), _mot_dong(t.get('ket_luan'), 30))} |" for t in tung]]
    ra += ["", f"Phân loại từng người: dưới 0 ở {_so_g6(pl.get('duoi_0'))} người, trên 0 ở {_so_g6(pl.get('tren_0'))} "
               f"người, chứa 0 ở {_so_g6(pl.get('chua_0'))} người {N}  "]
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại, G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} người" for k, v in tb.items())
                  + (f"; {_so_g6(tom.get('n_loai_thieu'))} người thiếu bị loại khỏi phân tích (ca đầy đủ, không điền "
                     "khuyết)" if (tom or {}).get("n_loai_thieu") is not None else "") + f" {N}  ")
    ra += [f"Ghi chú của G6: {_loi_van(kq.get('ghi_chu'))} {N}  "] if kq.get("ghi_chu") else []
    return ra


def _khoi_mo_ta_ca_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Báo cáo ca lâm sàng (`phan_tich_thiet_ke_dac_thu.mo_ta_ca` = `mo_hinh_mo_ta_ca.phan_tich`) — 16/12/2026 (loại
    3/23 của «Phạm vi mọi loại nghiên cứu», biến thể case_report): G7 không đọc họ này nên §3 Kết cục chính in «chưa có
    thông tin» dù G6 đã mô tả đủ diễn tiến. Một người bệnh: bảng tóm tắt diễn tiến từng chỉ số (đầu, cuối, thay đổi
    tuyệt đối và tương đối, nhỏ nhất và lớn nhất kèm ngày xảy ra) và bảng dòng thời gian giá trị ở từng mốc (CARE 2013
    mục 7 và 10a). Mô tả, không khoảng tin cậy, không kiểm định — không in «95% CI» hay p. Chỉ chép số nguyên văn của
    tóm tắt (bộ tự kiểm `kiem_so_trich_g6`)."""
    N = NHAN_DOI_CHIEU_G6
    cs = [c for c in kq.get("chi_so") or [] if isinstance(c, dict)]

    def _ten(c: dict) -> str:
        # 25/12/2026: tên chỉ số là cột của mốc cuối nên bảng gọi cả dòng thời gian là «Huyết áp … ngày 180» ⇒ ghi mọi cột
        # của chỉ số, `_ten_bien_doc_duoc` đổi thành tên chung của các mốc
        return _mot_dong("+".join(map(str, c.get("cot") or [c.get("ten")])), 2000)

    ra = [f"Báo cáo ca (G6, `{nguon}`): {_so_g6(kq.get('n_nguoi'))} người bệnh; {_so_g6(kq.get('so_moc'))} mốc trên "
          f"dòng thời gian; thời gian theo dõi {_ngay_g6(kq.get('thoi_gian_theo_doi'))} ngày kể từ lần khám đầu; "
          f"{_so_g6(kq.get('so_chi_so'))} chỉ số; {_phuong_phap_g6(kq)} {N}  ", "",
          f"*Diễn tiến từng chỉ số{vai} (mô tả, không kiểm định)* {N}  ", "",
          "| Chỉ số | Đầu (ngày) | Cuối (ngày) | Thay đổi | Thay đổi (%) | Nhỏ nhất (ngày) | Lớn nhất (ngày) |",
          "|---|---|---|---|---|---|---|",
          *[f"| `{_ten(c)}` | {_so_g6(c.get('dau'))} ({_ngay_g6(c.get('ngay_dau'))}) | "
            f"{_so_g6(c.get('cuoi'))} ({_ngay_g6(c.get('ngay_cuoi'))}) | {_so_g6(c.get('thay_doi'))} | "
            + (f"{_so_g6(c.get('thay_doi_pt'))} | " if c.get("thay_doi_pt") is not None else "— | ")
            + f"{_so_g6(c.get('nho_nhat'))} ({_ngay_g6(c.get('ngay_nho_nhat'))}) | "
            f"{_so_g6(c.get('lon_nhat'))} ({_ngay_g6(c.get('ngay_lon_nhat'))}) |" for c in cs]]
    hang = [(c, x) for c in cs for x in c.get("chuoi") or [] if isinstance(x, dict)]
    if hang:
        # không dùng «:» trong chú thích — bộ đếm ô lấy phần sau dấu hai chấm làm nhãn, hai bảng (chính + độ nhạy) cùng
        # nhãn sẽ bị tính là hỏi lặp
        ra += ["", f"*Dòng thời gian — giá trị từng chỉ số ở từng mốc{vai}* {N}  ", "",
               "| Chỉ số | Mốc | Ngày | Biến | Giá trị |", "|---|---|---|---|---|",
               *[f"| `{_ten(c)}` | {_so_g6(x.get('moc'))} | {_ngay_g6(x.get('ngay'))} | "
                 f"`{_mot_dong(x.get('cot'), 40)}` | {_so_g6(x.get('gia_tri'))} |" for c, x in hang]]
    ra += [f"Ghi chú của G6: {_loi_van(kq.get('ghi_chu'))} {N}  "] if kq.get("ghi_chu") else []
    return ra


#: nhãn phân loại cuối của một mục Delphi (`mo_hinh_delphi.TRANG_THAI`)
_NHAN_TRANG_THAI_DELPHI = {"dua_vao": "đồng thuận đưa vào", "loai": "đồng thuận loại",
                           "chua_dong_thuan": "chưa đồng thuận"}


def nhan_muc_delphi_g7(tom: Any, nhan: dict) -> dict:
    """{tên mục Delphi: {"nhan": nội dung mục}} (24/12/2026, đọc trọn bài Delphi: bảng kết quả in mã cột m01…, người đọc
    không biết tiêu chí nào) — phần chung của nhãn từ điển ở các vòng, bỏ đuôi «— điểm vòng 1». Mục có cột không nhãn, hoặc
    tên mục đã là một biến của từ điển ⇒ bỏ qua (giữ tên máy)."""
    dt = tom.get("dac_thu") if isinstance(tom, dict) else None
    ra: dict = {}
    for m in (dt.get("muc") if isinstance(dt, dict) and isinstance(dt.get("muc"), list) else []):
        cot = m.get("cot") if isinstance(m, dict) else None
        ds = [str((nhan.get(c) or {}).get("nhan") or "") for c in cot] if isinstance(cot, list) else []
        if not ds or not all(ds) or m.get("ten") in nhan:
            continue
        k = next((i for i, c in enumerate(zip(*ds)) if len(set(c)) > 1), min(map(len, ds)))
        chung = re.sub(r"\s*[—–,;:-]?\s*(?:điểm(?: chấm)?\s*)?(?:ở\s+)?vòng\s*\d*(?:\s*,.*)?$", "", ds[0][:k],
                       flags=re.IGNORECASE).rstrip(" —–,;:-")
        if len(chung) >= 4:
            ra[str(m.get("ten"))] = {"nhan": chung}
    return ra


def _khoi_delphi_g6(kq: dict, nguon: str, vai: str) -> list[str]:
    """Đồng thuận chuyên gia Delphi (`phan_tich_thiet_ke_dac_thu.delphi` = `mo_hinh_delphi.phan_tich`) — 16/12/2026
    (loại 4/23 của «Phạm vi mọi loại nghiên cứu», biến thể consensus_delphi): G7 không đọc họ này nên §3 Kết cục chính in
    «chưa có thông tin» dù G6 đã tổng hợp đủ các vòng. Bảng số thành viên phản hồi từng vòng (tỷ lệ so với số được mời,
    số giữ lại từ vòng trước — ACCORD 2024 mục R3) và bảng từng mục ở vòng cuối (số điểm, trung vị, tứ phân vị, tỷ lệ
    chấm 7–9 và 1–3, phân loại, vòng bắt đầu ổn định — mục R4). Mô tả ý kiến của hội đồng chọn có chủ đích, không
    khoảng tin cậy, không kiểm định — không in «95% CI» hay p. Chỉ chép số nguyên văn của tóm tắt kèm dấu in phần trăm
    hoặc một chữ số lẻ (bộ tự kiểm `kiem_so_trich_g6`)."""
    N = NHAN_DOI_CHIEU_G6
    vong = [v for v in kq.get("vong") or [] if isinstance(v, dict)]
    muc = [m for m in kq.get("muc") or [] if isinstance(m, dict)]
    ra = [f"Đồng thuận Delphi (G6, `{nguon}`): {_so_g6(kq.get('n_moi'))} chuyên gia được mời; "
          f"{_so_g6(kq.get('n_thanh_vien'))} thành viên chấm ít nhất một vòng; {_so_g6(kq.get('so_vong'))} vòng; "
          f"{_so_g6(kq.get('so_muc'))} mục; ngưỡng đồng thuận {_pt_g6(kq.get('nguong'))}. Phân loại cuối: "
          f"{_so_g6(kq.get('so_dua_vao'))} mục đồng thuận đưa vào, {_so_g6(kq.get('so_loai'))} mục đồng thuận loại, "
          f"{_so_g6(kq.get('so_chua_dong_thuan'))} mục chưa đồng thuận; {_so_g6(kq.get('so_doi_trang_thai_cuoi'))} "
          f"mục đổi phân loại ở vòng cuối. {_phuong_phap_g6(kq, dau_cau=True)} {N}  ", "",
          f"*Phản hồi của hội đồng theo vòng{vai} (ACCORD 2024 mục R3)* {N}  ", "",
          "| Vòng | Số phản hồi | Tỷ lệ phản hồi (so với số mời) | Giữ lại từ vòng trước |", "|---|---|---|---|",
          *[f"| {_so_g6(v.get('vong'))} | {_so_g6(v.get('n_phan_hoi'))} | "
            + (f"{_pt_g6(v.get('ty_le_phan_hoi'))} | " if v.get("ty_le_phan_hoi") is not None else "— | ")
            + (f"{_so_g6(v.get('giu_lai'))} |" if v.get("giu_lai") is not None else "— |") for v in vong]]
    if muc:
        # không dùng «:» trong chú thích — bộ đếm ô lấy phần sau dấu hai chấm làm nhãn
        ra += ["", f"*Từng mục ở vòng cuối{vai} — mô tả, không kiểm định (ACCORD 2024 mục R4)* {N}  ", "",
               "| Mục | Nội dung | Số điểm | Trung vị | Tứ phân vị 1–3 | Tỷ lệ chấm 7–9 | Tỷ lệ chấm 1–3 | Phân loại | "
               "Ổn định từ vòng |", "|---|---|---|---|---|---|---|---|---|"]
        for m in muc:
            x = (m.get("vong") or [{}])[-1] if isinstance((m.get("vong") or [{}])[-1], dict) else {}
            ra.append(f"| {_so_g6(m.get('muc'))} | `{_mot_dong(m.get('ten'), 40)}` | {_so_g6(x.get('n'))} | "
                      f"{_le_g6(x.get('trung_vi'), 1)} | {_le_g6(x.get('q1'), 1)}–{_le_g6(x.get('q3'), 1)} | "
                      f"{_pt_g6(x.get('p_dong_y'))} | {_pt_g6(x.get('p_loai'))} | "
                      f"{_NHAN_TRANG_THAI_DELPHI.get(str(m.get('trang_thai_cuoi')), _mot_dong(m.get('trang_thai_cuoi')))}"
                      f" | {_so_g6(m.get('vong_on_dinh'))} |")
    ra += [f"Ghi chú của G6: {_loi_van(kq.get('ghi_chu'))} {N}  "] if kq.get("ghi_chu") else []
    return ra


#: ngưỡng số thử nghiệm của MỘT so sánh trực tiếp để vẽ biểu đồ phễu và chạy kiểm định Egger — đúng dòng «Sai lệch công
#: bố» SAP §5 của biến thể network_meta_analysis (`bien_the_thiet_ke`); ít hơn ⇒ đánh giá trong miền sai lệch báo cáo của
#: CINeMA. In bằng CHỮ trong bản thảo (chữ số ngoài tóm tắt G6 ⇒ `kiem_so_trich_g6` bỏ cả khối)
_NGUONG_PHEU_NMA = 10


def _khoi_gop_mang_luoi_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None, gon: bool = False) -> list[str]:
    """Phân tích gộp mạng lưới (`phan_tich_thiet_ke_dac_thu.gop_mang_luoi` = `mo_hinh_gop_mang_luoi.phan_tich`) —
    11/12/2026 (YC-06, lượt trọn vòng 5): G7 không đọc họ này nên §3 Kết cục chính và §5 độ nhạy in «chưa có thông tin»
    dù G6 đã tính đủ ⇒ K18 thiếu PRISMA 2020 mục 19–21 và PRISMA-NMA S3–S5, 21, 23. Khối đầy đủ (phân tích chính):
    đặc điểm mạng lưới (số thử nghiệm và số người theo so sánh/can thiệp, khoảng trống chứng cứ trực tiếp — S3, S4),
    bảng hiệu ứng ngẫu nhiên (chính) và cố định so với can thiệp tham chiếu kèm P-score (mô tả), bảng đấu cặp mọi cặp
    (mục 21), kết quả từng thử nghiệm với số biến cố/số người từng nhánh (PRISMA 2020 mục 19), không đồng nhất, không
    nhất quán (Q thiết kế × điều trị + tách nút — S5), khảo sát nguyên nhân không đồng nhất (20c) và sai lệch công bố
    theo ngưỡng của SAP (mục 21). `gon` (phân tích độ nhạy — §5): một dòng «mạng lưới thay thế» (PRISMA-NMA 23, PRISMA
    2020 mục 20d) + bảng so với tham chiếu + không đồng nhất. Chỉ chép số nguyên văn của tóm tắt (bộ tự kiểm
    `kiem_so_trich_g6`); thang log ⇒ trình bày exp(ước lượng) và exp(KTC) do bộ máy ghi, không tự tính."""
    N = NHAN_DOI_CHIEU_G6
    log = kq.get("thang") == "log"
    ref = _mot_dong(kq.get("tham_chieu"), 60)
    nn = [x for x in kq.get("ngau_nhien") or [] if isinstance(x, dict)]
    cd = {x.get("so_sanh"): x for x in kq.get("co_dinh") or [] if isinstance(x, dict)}
    ps = kq.get("p_score") if isinstance(kq.get("p_score"), dict) else {}
    kd = kq.get("khong_dong_nhat") if isinstance(kq.get("khong_dong_nhat"), dict) else {}
    # PRISMA 2020 mục 20b: «ước lượng gộp» kèm tên thước đo — chỉ khi G6 ghi `ten_hieu_ung` KHỚP thang (bộ máy đã
    # kiểm), không đoán từ tên biến
    tdo = str(kq.get("ten_hieu_ung") or "")
    tdo = tdo if tdo in {"log": ("HR", "OR", "RR"), "cong": ("MD", "SMD", "RD")}["log" if log else "cong"] else ""
    ten = (f"{tdo} gộp" if tdo else "tỷ số gộp (exp của thang log)" if log else "hiệu ứng gộp")
    # bảng TỪNG thử nghiệm không phải ước lượng gộp ⇒ nhãn riêng (cùng thước đo, bỏ chữ «gộp»)
    ten_nc = tdo or ("tỷ số (exp của thang log)" if log else "hiệu ứng")

    def uoc(x: dict) -> str:
        e = x.get("exp")
        if log and isinstance(e, list) and len(e) == 3:
            return f"{_so_g6(e[0])} (95% CI {_ci_g6(e[1:])})"
        return f"{_so_g6(x.get('te'))} (95% CI {_ci_g6(x.get('ci_95'))})"

    so_ref = [x for x in nn if x.get("doi_chung") == kq.get("tham_chieu")]
    bang_ref = [f"| Can thiệp so với {ref} | Hiệu ứng ngẫu nhiên{vai}: {ten} (95% CI) | p |"
                + ("" if gon else f" Hiệu ứng cố định: {ten} (95% CI) |") + " P-score |",
                "|---|---|---|" + ("" if gon else "---|") + "---|"]
    for x in so_ref:
        c = cd.get(x.get("so_sanh"))
        bang_ref.append(f"| {_mot_dong(x.get('can_thiep'), 60)} | {uoc(x)} | {_p_g6(x.get('p'))} |"
                        + ("" if gon else f" {uoc(c) if isinstance(c, dict) else '—'} |")
                        + f" {_so_g6(ps.get(x.get('can_thiep')))} |")
    xep = " > ".join(_mot_dong(t, 60) for t in kq.get("xep_hang") or [])
    dong_kd = (f"Không đồng nhất của mạng lưới: Q = {_so_g6(kd.get('Q'))} (df = {_so_g6(kd.get('df'))}, p = "
               f"{_p_g6(kd.get('p'))}); τ² = {_so_g6(kd.get('tau2'))} (τ = {_so_g6(kd.get('tau'))}) chung cho mọi so "
               f"sánh; I² = {_pt_g6(kd.get('I2'))} {N}  ")
    nguoi = f", {_so_g6(kq.get('n_nguoi'))} người được phân bổ ngẫu nhiên" if kq.get("n_nguoi") is not None else ""
    if gon:
        dau = so_ref[0] if so_ref else {}
        return [f"Kết quả mạng lưới thay thế của phân tích độ nhạy này: {_so_g6(kq.get('n_nghien_cuu'))} thử nghiệm"
                f"{nguoi}; {_mot_dong(dau.get('so_sanh'), 80)} theo hiệu ứng ngẫu nhiên {uoc(dau) if dau else '—'} "
                f"{N}  ", "", *bang_ref, "", dong_kd,
                f"Xếp hạng P-score (mô tả, không thay khoảng tin cậy): {xep}; P-score của {ref} = "
                f"{_so_g6(ps.get(kq.get('tham_chieu')))} {N}  "]
    ct = [_mot_dong(t, 60) for t in kq.get("can_thiep") or []]
    ra = [f"Phân tích gộp mạng lưới (G6, `{nguon}`){vai}: {_so_g6(kq.get('n_nghien_cuu'))} thử nghiệm hai nhánh"
          f"{nguoi}; {_so_g6(kq.get('n_can_thiep'))} can thiệp ({', '.join(ct)}), {_so_g6(kq.get('n_thiet_ke'))} so "
          f"sánh trực tiếp; can thiệp tham chiếu: {ref}; {_phuong_phap_g6(kq)} {N}  ", ""]
    # đặc điểm mạng lưới (PRISMA-NMA S3, S4) — không có dấu chấm giữa câu: K18 đọc trong một câu
    canh = kq.get("canh") if isinstance(kq.get("canh"), dict) else {}
    ntc = kq.get("nguoi_theo_canh") if isinstance(kq.get("nguoi_theo_canh"), dict) else {}
    ntct = kq.get("nguoi_theo_can_thiep") if isinstance(kq.get("nguoi_theo_can_thiep"), dict) else {}
    co_canh = {frozenset(str(k).split(" vs ")) for k in canh}
    trong = [f"{a} vs {b}" for i, a in enumerate(ct) for b in ct[i + 1:] if frozenset((a, b)) not in co_canh]
    ra += ["Đồ thị mạng lưới các so sánh trực tiếp (độ dày cạnh theo số thử nghiệm) được trình bày ở hình kết quả G6; "
           "số thử nghiệm và số người theo từng so sánh trực tiếp: "
           + "; ".join(f"{_mot_dong(k, 80)}: {_so_g6(v)} thử nghiệm"
                       + (f", {_so_g6(ntc.get(k))} người" if k in ntc else "") for k, v in canh.items())
           + f" {N}  "]
    if ntct:
        ra.append("Số người được phân bổ ngẫu nhiên theo từng can thiệp (cộng các nhánh): "
                  + "; ".join(f"{_mot_dong(k, 60)} {_so_g6(v)}" for k, v in ntct.items()) + f" {N}  ")
    ra.append(("Khoảng trống chứng cứ trực tiếp (chỉ có ước lượng gián tiếp qua mạng lưới): " + "; ".join(trong))
              if trong else "Không có khoảng trống chứng cứ trực tiếp: mọi cặp can thiệp đều có ít nhất một thử nghiệm "
                            "so sánh trực tiếp  ")
    ra += ["", f"*Hiệu ứng của từng can thiệp so với {ref} (biểu đồ rừng ở hình kết quả G6); hiệu ứng cố định trình bày "
               f"song song; P-score chỉ mô tả, không thay khoảng tin cậy* {N}  ", "", *bang_ref, "",
           f"Xếp hạng P-score: {xep}; P-score của {ref} = {_so_g6(ps.get(kq.get('tham_chieu')))} {N}  "]
    if nn:
        # «95% CI» là cụm tự kiểm miễn; «khoảng tin cậy 95%» thì «95» là chữ số ngoài tóm tắt ⇒ bỏ cả khối
        ra += ["", f"*Kết quả theo bảng đấu cặp (league table): {ten} kèm khoảng tin cậy (95% CI) của mọi cặp can thiệp "
                   f"theo hiệu ứng ngẫu nhiên, mỗi cặp một lần theo chiều G6 ghi (can thiệp đứng trước so với can thiệp "
                   f"đứng sau)* {N}  ", "", f"| So sánh | {ten} (95% CI) | p |", "|---|---|---|",
               *[f"| {_mot_dong(x.get('so_sanh'), 80)} | {uoc(x)} | {_p_g6(x.get('p'))} |" for x in nn]]
    tung = [t for t in kq.get("tung_nghien_cuu") or [] if isinstance(t, dict)]
    if tung:
        co_dem = all(isinstance(t.get(k), int) and not isinstance(t.get(k), bool)
                     for t in tung for k in ("so_nguoi_1", "so_nguoi_2", "bien_co_1", "bien_co_2"))
        ra += ["", f"*Kết quả từng thử nghiệm: {ten_nc} và 95% CI theo chiều nhánh 1 so với nhánh 2"
                   + ("; số biến cố/số người từng nhánh" if co_dem else "") + f"* {N}  ", "",
               f"| Thử nghiệm (nhánh 1 so với nhánh 2) | {ten_nc} | 95% CI |"
               + (" Biến cố/số người — nhánh 1 | Biến cố/số người — nhánh 2 |" if co_dem else ""),
               "|---|---|---|" + ("---|---|" if co_dem else "")]
        for t in tung:
            e = t.get("exp") if log and isinstance(t.get("exp"), list) and len(t["exp"]) == 3 else None
            ra.append(f"| {_mot_dong(t.get('nghien_cuu'), 40)} ({_mot_dong(t.get('can_thiep'), 40)} so với "
                      f"{_mot_dong(t.get('doi_chung'), 40)}) | {_so_g6(e[0] if e else t.get('te'))} | "
                      f"{_ci_g6(e[1:] if e else t.get('ci_95'))} |"
                      + (f" {_so_g6(t['bien_co_1'])}/{_so_g6(t['so_nguoi_1'])} | "
                         f"{_so_g6(t['bien_co_2'])}/{_so_g6(t['so_nguoi_2'])} |" if co_dem else ""))
    knq = kq.get("khong_nhat_quan") if isinstance(kq.get("khong_nhat_quan"), dict) else {}
    ra += ["", dong_kd,
           "Khảo sát nguyên nhân không đồng nhất: G6 không chạy phân tích phân nhóm hay hồi quy gộp mạng lưới (ngoài kế "
           "hoạch phân tích và phạm vi bộ máy); nguồn không đồng nhất được xem xét qua tách Q theo thiết kế và tách nút "
           f"dưới đây {N}  ",
           f"Kết quả đánh giá không nhất quán: Q giữa thiết kế (thiết kế × điều trị) = {_so_g6(knq.get('Q_giua'))} "
           f"(df = {_so_g6(knq.get('df_giua'))}, p = {_p_g6(knq.get('p_giua'))}); Q trong thiết kế = "
           f"{_so_g6(knq.get('Q_trong'))} (df = {_so_g6(knq.get('df_trong'))}, p = {_p_g6(knq.get('p_trong'))}) {N}  "]
    tach = [t for t in knq.get("tach_nut") or [] if isinstance(t, dict)]
    if tach:
        thang = " (thang log)" if log else ""
        ra += ["", f"*Tách nút (kết quả G6): chứng cứ trực tiếp so với gián tiếp{thang} cho mọi so sánh có cả hai "
                   f"nguồn* {N}  ", "",
               "| So sánh | Số thử nghiệm trực tiếp | Trực tiếp (SE) | Gián tiếp (SE) | Hiệu (SE) | p |",
               "|---|---|---|---|---|---|",
               *[f"| {_mot_dong(t.get('so_sanh'), 80)} | {_so_g6(t.get('n_nghien_cuu'))} | {_so_g6(t.get('truc_tiep'))} "
                 f"({_so_g6(t.get('se_truc_tiep'))}) | {_so_g6(t.get('gian_tiep'))} ({_so_g6(t.get('se_gian_tiep'))}) | "
                 f"{_so_g6(t.get('hieu'))} ({_so_g6(t.get('se_hieu'))}) | {_p_g6(t.get('p'))} |" for t in tach]]
    so_tn = [v for v in canh.values() if isinstance(v, int) and not isinstance(v, bool)]
    if so_tn and max(so_tn) < _NGUONG_PHEU_NMA:
        # PRISMA 2020 mục 21: nhận định nêu số thử nghiệm NGAY sau «Egger» (mẫu K18 nhìn tối đa 80 ký tự)
        ra += ["", f"Sai lệch công bố: biểu đồ phễu và kiểm định Egger không áp dụng — so sánh trực tiếp lớn nhất "
                   f"chỉ có {_so_g6(max(so_tn))} thử nghiệm, dưới ngưỡng mười thử nghiệm mỗi so sánh của kế hoạch "
                   f"phân tích; kế hoạch xét sai lệch báo cáo ở miền tương ứng của CINeMA {N}  "]
    elif so_tn:
        ra += ["", "Sai lệch công bố: [CẦN THỐNG KÊ VIÊN — có so sánh đủ thử nghiệm cho biểu đồ phễu và kiểm định "
                   "Egger theo SAP nhưng G6 chưa chạy (bộ máy gộp mạng lưới không có biểu đồ phễu điều chỉnh theo so "
                   "sánh)]  "]
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại, G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} thử nghiệm" for k, v in tb.items())
                  + (f"; {_so_g6(tom.get('n_loai_thieu'))} thử nghiệm thiếu bị loại khỏi phân tích"
                     if (tom or {}).get("n_loai_thieu") is not None else "") + f" {N}  ")
    ra += [f"Ghi chú của G6: {_loi_van(kq.get('ghi_chu'))} {N}  "] if kq.get("ghi_chu") else []
    return ra


def _khoi_mot_nhanh_g6(kq: dict, nguon: str, vai: str, tom: Optional[dict] = None) -> list[str]:
    """Thử nghiệm MỘT NHÁNH (`phan_tich_thiet_ke_dac_thu.mot_nhanh` = `mo_hinh_mot_nhanh.phan_tich`) — 08/12/2026 (việc
    3, lượt trọn vòng single_arm): G7 không đọc loại này nên §3 kết cục chính và §5 độ nhạy của bản thảo in «chưa có
    thông tin» dù G6 đã tính đủ. Chép số nguyên văn (bộ tự kiểm `kiem_so_trich_g6`), tỷ lệ in phần trăm bằng dấu in;
    mức KTC lấy đúng `muc_ktc_chinh`. Hai giai đoạn Simon: bảng tham số
    thiết kế (n1, r1, n, r khoá ở G3) cạnh diễn biến thật (x1, dừng sau giai đoạn đầu), rồi suy luận theo thứ tự giai
    đoạn (Koyama & Chen 2008, PMID 17960777): ước lượng không chệch trung vị, KTC chính, p một phía; kèm tỷ lệ thô với
    KTC 95% Clopper–Pearson. Một giai đoạn (vd phân tích độ nhạy trên người đánh giá được): nhị thức chính xác một
    phía. STROBE 2007 mục 14b: số người thiếu dữ liệu theo từng biến phân tích — `thieu_theo_bien` + `n_loai_thieu` của
    tóm tắt (tóm tắt cũ không có thì không in, không suy từ n)."""
    N = NHAN_DOI_CHIEU_G6
    hai_gd = kq.get("thiet_ke") == "hai_giai_doan_simon"
    ra = [f"Thử nghiệm một nhánh (G6, `{nguon}`): {_so_g6(kq.get('x'))}/{_so_g6(kq.get('n'))} người đáp ứng; "
          f"{_phuong_phap_g6(kq)} {N}  "]
    tb = (tom or {}).get("thieu_theo_bien")
    if isinstance(tb, dict) and tb:
        ra.append("Dữ liệu thiếu theo từng biến phân tích (đếm trước khi loại, G6): "
                  + " · ".join(f"`{_mot_dong(k, 60)}` thiếu ở {_so_g6(v)} người" for k, v in tb.items())
                  + (f"; {_so_g6(tom.get('n_loai_thieu'))} người thiếu bị loại khỏi phân tích"
                     if (tom or {}).get("n_loai_thieu") is not None else "") + f" {N}  ")
    ts = kq.get("tham_so_thiet_ke") if isinstance(kq.get("tham_so_thiet_ke"), dict) else {}
    if hai_gd:
        dung = kq.get("dung_giai_doan_1")
        ra += ["", "*Thiết kế hai giai đoạn Simon — tham số khoá ở G3 và diễn biến thực tế:*  ", "",
               "| Tham số | Giá trị |", "|---|---|",
               f"| Cỡ mẫu giai đoạn đầu (n1) | {_so_g6(ts.get('n1'))} |",
               f"| Ngưỡng dừng vì không hiệu quả sau giai đoạn đầu (r1) | {_so_g6(ts.get('r1'))} |",
               f"| Cỡ mẫu kế hoạch (n) | {_so_g6(ts.get('n_ke_hoach'))} |",
               f"| Ngưỡng bác bỏ H0 (r) | {_so_g6(ts.get('r'))} |",
               f"| Số đáp ứng ở giai đoạn đầu (x1) | {_so_g6(kq.get('x1'))} |",
               "| Dừng sau giai đoạn đầu | " + ("có" if dung is True else "không" if dung is False
                                               else "[CẦN KẾT QUẢ THẬT — G6 không ghi]") + " |", ""]
        # «giai đoạn» ĐỨNG NGAY TRƯỚC một số bị `quet_dien_sai_kieu` coi là số hiệu tham chiếu («giai đoạn 2») ⇒ không
        # đổi sang quy ước tiếng Việt (đo trên lượt trọn vòng 08/12/2026) — đặt số sau dấu «:»/«là», không sau chữ đó
        suy_luan = (f"ước lượng không chệch trung vị {_pt_g6(kq.get('uoc_luong_trung_vi'))}; KTC hai phía theo thứ tự "
                    f"giai đoạn (mức tin cậy {_pt_g6(kq.get('muc_ktc_chinh'))}): {_ci_pt_g6(kq.get('ci_chinh'))}; p một "
                    f"phía theo thứ tự giai đoạn là {_p_g6(kq.get('p_thu_tu_giai_doan'))} (p quy ước, coi như một giai "
                    f"đoạn: {_p_g6(kq.get('p_quy_uoc'))})")
    else:
        suy_luan = (f"KTC chính xác hai phía (mức tin cậy {_pt_g6(kq.get('muc_ktc_chinh'))}): "
                    f"{_ci_pt_g6(kq.get('ci_chinh'))}; p một phía (nhị thức chính xác) = {_p_g6(kq.get('p_mot_phia'))}")
    bac_bo = kq.get("bac_bo_h0")
    ra += [f"Tỷ lệ đáp ứng{vai}: {_pt_g6(kq.get('ty_le'))} so với p0 = {_pt_g6(kq.get('p0'))}; {suy_luan}; tỷ lệ thô "
           f"kèm 95% CI Clopper–Pearson {_ci_pt_g6(kq.get('ci_95_clopper_pearson'))} {N}  ",
           # một giai đoạn (vd độ nhạy) không có quy tắc x > r của thiết kế Simon — kết luận của phép thử một phía
           ("Kết luận theo quy tắc định trước của thiết kế (bác bỏ khi tổng số đáp ứng > r): " if hai_gd
            else "Kết luận của phép thử nhị thức chính xác một phía: ")
           + ("bác bỏ H0 (π ≤ p0)" if bac_bo is True else "không bác bỏ H0 (π ≤ p0)" if bac_bo is False
              else "[CẦN KẾT QUẢ THẬT — G6 không ghi]") + f" {N}  "]
    ra += [f"Cảnh báo của G6: {_loi_van(c)} {N}  " for c in kq.get("canh_bao") or [] if isinstance(c, str)]
    return ra


def _n_nghin(n: Any) -> str:
    """Cỡ mẫu từ 5 chữ số nhóm nghìn bằng dấu chấm (K11 — 10/12/2026, ngẫu nhiên Mendel: N GWAS 42.420 in «42420»);
    dưới 10.000 giữ nguyên như mọi bản thảo trước đó."""
    if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and float(n).is_integer() \
            and abs(n) >= 10000:
        return f"{int(n):,}".replace(",", ".")
    return str(n)


def _tien_g6(v: Any) -> str:
    """Số tiền theo đúng cách G6 trình bày ở `<gate>_ket_qua.md` của phân tích kinh tế (`phan_tich_thiet_ke_dac_thu.
    md_ket_qua`: làm tròn tới đồng, dấu chấm ngăn nghìn). Vắng ⇒ ô [CẦN]."""
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return f"{v:,.0f}".replace(",", ".")
    return "[CẦN KẾT QUẢ THẬT — G6 không ghi]"


def _ty_g6(v: Any, n: int = 3) -> str:
    """Tỷ lệ/hiệu quả theo cách G6 trình bày ở `<gate>_ket_qua.md` (n chữ số thập phân, dấu phẩy thập phân)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return f"{v:.{n}f}".replace(".", ",")
    return "[CẦN KẾT QUẢ THẬT — G6 không ghi]"


def _khoi_kinh_te_g6(kq: dict, nguon: str) -> list[str]:
    """Đánh giá chi phí–hiệu quả đi kèm thử nghiệm (`phan_tich_thiet_ke_dac_thu`, loại «kinh_te») — 22/11/2026, giả lập
    biến thể kinh tế y tế: G6 đã tính đủ ICER/NMB/bootstrap/CEAC nhưng G7 không đọc loại này nên mục kết cục phụ chỉ có
    ô trống; bản thảo thiếu CHEERS 2022 mục 22 (mọi tham số đầu vào kèm bất định và nguồn), 23 (chi phí, kết cục trung
    bình, ICER), 24 (ảnh hưởng của bất định).

    Số chép theo cách trình bày của CHÍNH G6 trong `<gate>_ket_qua.md` cùng lượt (tiền làm tròn tới đồng, tỷ lệ 3 chữ số
    thập phân) — tóm tắt JSON giữ số chưa làm tròn cho kiểm chéo R/SPSS; chép nguyên chuỗi «2382054.5454545454» vào bản
    thảo vừa không đọc được vừa bị guardrail R1 nhận là dãy số định danh (đo trên giả lập 22/11/2026). Bộ tự kiểm
    `kiem_so_trich_g6` đối chiếu cả tóm tắt lẫn tệp kết quả G6 đó (`dung_ket_cuc_phu_g6`): lệch ⇒ bỏ cả khối. Đơn vị
    tiền tệ G6 không mang: `_ghi_tien_te_g7` thêm từ SAP §16 sau tự kiểm."""
    N = NHAN_DOI_CHIEU_G6

    def _d(k: str) -> dict:
        return kq.get(k) if isinstance(kq.get(k), dict) else {}

    def _ci(ci: Any, f: Callable[[Any], str]) -> str:
        return f"{f(ci[0])} đến {f(ci[1])}" if isinstance(ci, (list, tuple)) and len(ci) == 2 else \
            "[CẦN KẾT QUẢ THẬT — G6 không ghi KTC]"

    n, cp, hq, bs, mp = _d("n"), _d("chi_phi_tb"), _d("hieu_qua_tb"), _d("bootstrap"), _d("mat_phang_bootstrap_pct")
    nguon_bs = (f"bootstrap {_mot_dong(bs.get('kieu') or 'phi tham số', 80)}, {_so_g6(bs.get('so_lap'))} lần lặp, hạt "
                f"giống {_so_g6(bs.get('hat_giong'))}")
    icer = (_tien_g6(kq["icer"]) if isinstance(kq.get("icer"), (int, float)) and not isinstance(kq.get("icer"), bool)
            else "không tính được — đọc theo góc phần tư")
    ra = [f"Đánh giá chi phí–hiệu quả (G6, `{nguon}`): nhánh can thiệp n = {_so_g6(n.get('can_thiep'))}, nhánh so sánh "
          f"n = {_so_g6(n.get('so_sanh'))} {N}  ", "",
          f"*Tham số đầu vào và kết quả của {_TEN_BANG_KINH_TE}*  ", "",
          "| Tham số | Giá trị | KTC 95% | Nguồn |", "|---|---|---|---|",
          f"| Chi phí trung bình mỗi người — nhánh can thiệp | {_tien_g6(cp.get('can_thiep'))} | — | dữ liệu cá thể đã "
          "khoá |",
          f"| Chi phí trung bình mỗi người — nhánh so sánh | {_tien_g6(cp.get('so_sanh'))} | — | dữ liệu cá thể đã khoá |",
          f"| Hiệu quả trung bình — nhánh can thiệp | {_ty_g6(hq.get('can_thiep'))} | — | dữ liệu cá thể đã khoá |",
          f"| Hiệu quả trung bình — nhánh so sánh | {_ty_g6(hq.get('so_sanh'))} | — | dữ liệu cá thể đã khoá |",
          f"| Chi phí gia tăng ΔC | {_tien_g6(kq.get('delta_c'))} | {_ci(kq.get('ci_95_delta_c'), _tien_g6)} | "
          f"{nguon_bs} |",
          f"| Hiệu quả gia tăng ΔE | {_ty_g6(kq.get('delta_e'))} | {_ci(kq.get('ci_95_delta_e'), _ty_g6)} | {nguon_bs} |",
          f"| ICER = ΔC/ΔE | {icer} | — | tính từ ΔC và ΔE; góc phần tư: {_mot_dong(kq.get('goc_phan_tu') or '—', 160)} |",
          f"| Ngưỡng sẵn lòng chi trả (WTP) | {_tien_g6(kq.get('nguong_wtp'))} | — | đặc tả phân tích theo kế hoạch phân "
          "tích (SAP) |",
          f"| Lợi ích ròng gia tăng NMB tại ngưỡng | {_tien_g6(kq.get('nmb_tai_wtp'))} | "
          f"{_ci(kq.get('ci_95_nmb'), _tien_g6)} | {nguon_bs} |", ""]
    if mp:
        ra.append("Phân bố lần lặp bootstrap trên mặt phẳng chi phí–hiệu quả: " + "; ".join(
            f"{ten} {_ty_g6(mp.get(k), 1)}%" for k, ten in (("dong_bac", "Đông Bắc"), ("dong_nam", "Đông Nam"),
                                                           ("tay_bac", "Tây Bắc"), ("tay_nam", "Tây Nam")) if k in mp)
                  + f" {N}  ")
    ceac = [c for c in kq.get("ceac") or [] if isinstance(c, dict)]
    if ceac:
        ra.append("Đường CEAC — tỷ lệ lần lặp bootstrap có NMB dương theo ngưỡng WTP: " + "; ".join(
            f"WTP {_tien_g6(c.get('wtp'))} → {_ty_g6(c.get('ty_le_chi_phi_hieu_qua'))}" for c in ceac) + f" {N}  ")
    if kq.get("ghi_chu"):
        ra.append(f"*Ghi chú của G6:* {_loi_van(kq['ghi_chu'])}  ")
    return ra


#: câu máy viết khi KTC 95% của AUC chứa mức đoán ngẫu nhiên — không nêu số (mọi số của khối phải có trong tệp G6)
#: Hartung–Knapp nhân sai số chuẩn với một hệ số có thể dưới 1 (Jackson 2017, PMID 28748567)
CAU_HK_HEP_HON = ("Khoảng Hartung–Knapp ở đây hẹp hơn khoảng không hiệu chỉnh, vì các nghiên cứu cho kết quả gần nhau hơn mức "
                  "sai số chuẩn của chúng dự báo; hai khoảng vì thế được báo cùng nhau.")


def _cau_hk_hep_hon(kq: dict) -> str:
    """Hai khoảng in ra giống hệt nhau thì không viết «hẹp hơn» (25/12/2026: bài gộp in 0,67–0,82 ở cả hai chỗ)."""
    hk, thuong = ([round(float(x), 2) for x in kq.get(k) or []] for k in ("ci_95", "ci_95_thuong"))
    return CAU_HK_HEP_HON.replace("hẹp hơn", "không rộng hơn") if hk and hk == thuong else CAU_HK_HEP_HON


CAU_AUC_NGAU_NHIEN = ("Khoảng tin cậy của AUC chứa mức đoán ngẫu nhiên, nên số liệu chưa đủ để kết luận xét nghiệm phân biệt "
                      "được người có bệnh với người không có bệnh.")


def _khoi_sai_lech_cong_bo_g6(eg: Any) -> list[str]:
    """PRISMA 2020 mục 21 (22/11/2026): kiểm định Egger G6 chạy theo SAP §5 (k ≥ ngưỡng) — chép t, df, p nguyên văn;
    không chạy ⇒ chép lý do G6 ghi. Nhận định bất đối xứng là việc tác giả (không có câu kết luận máy viết)."""
    if not isinstance(eg, dict) or not eg:
        return []
    N = NHAN_DOI_CHIEU_G6
    if eg.get("da_chay") is True:
        return ["", f"Sai lệch công bố — kiểm định Egger (hồi quy có trọng số của log RR theo sai số chuẩn; k = "
                    f"{_so_g6(eg.get('k'))}): hệ số bất đối xứng = {_le_g6(eg.get('he_so_bat_doi_xung'), 2)}, t = "
                    f"{_le_g6(eg.get('t'), 2)}, df = {_so_g6(eg.get('df'))}, p = {_le_p_g6(eg.get('p'))} {N}  "]
    return ["", f"Sai lệch công bố — kiểm định Egger không chạy (G6): {_loi_van(eg.get('ly_do') or '—')}  "]


def _le_p_g6(v: Any) -> str:
    """p in ba chữ số lẻ; p làm tròn thành không giữ cách ghi của `_p_g6` (nguyên văn kèm chỉ dẫn «< 0,001»)."""
    return _le_g6(v) if _la_so(v) and round(v, 3) else _p_g6(v)


def _khoi_tuyet_doi_g6(hu: Any, tong: Any) -> list[str]:
    """Tổng số người, biến cố hai nhánh và hiệu ứng tuyệt đối trên 1000 người do G6 tính (khuôn bảng tóm tắt phát hiện
    GRADE) — chỉ chép."""
    if not (isinstance(hu, dict) and isinstance(tong, dict) and hu and tong):
        return []
    N = NHAN_DOI_CHIEU_G6
    return [f"Tổng số người của các nghiên cứu: {_so_g6(tong.get('nguoi'))} — nhánh can thiệp "
            f"{_so_g6(tong.get('su_kien_can_thiep'))}/{_so_g6(tong.get('n_can_thiep'))}, nhánh chứng "
            f"{_so_g6(tong.get('su_kien_chung'))}/{_so_g6(tong.get('n_chung'))} biến cố/số người {N}  ",
            f"Hiệu ứng tuyệt đối trên 1000 người: {_le_g6(hu.get('bien_co_chung_moi_1000'), 1)} biến cố ở nhóm chứng (tổng "
            f"biến cố chia tổng số người nhánh chứng) so với {_le_g6(hu.get('bien_co_can_thiep_moi_1000'), 1)} ở nhóm can "
            f"thiệp; hiệu số {_le_g6(hu.get('hieu_so_moi_1000'), 1)} (95% CI "
            f"{_ci_le_g6(hu.get('ci_95_hieu_so_moi_1000'), 1)}) {N}  "]


def _khoi_phan_nhom_gop_g6(pn: Any) -> list[str]:
    """PRISMA 2020 mục 20c (22/11/2026): phân nhóm tiền định G6 — RR gộp từng phân nhóm + kiểm định khác biệt giữa
    nhóm (Q, df, p) chép nguyên văn; G6 không kiểm định (một phân nhóm) ⇒ chép lý do."""
    if not isinstance(pn, dict) or not isinstance(pn.get("nhom"), list) or not pn["nhom"]:
        return []
    N = NHAN_DOI_CHIEU_G6
    ra = ["", f"Gộp riêng trong từng phân nhóm theo `{_mot_dong(pn.get('bien'), 60)}` {N}  ", "",
          "| Phân nhóm | k | RR | 95% CI | I² (%) | Nghiên cứu |", "|---|---|---|---|---|---|"]
    for g in pn["nhom"]:
        if isinstance(g, dict):
            ra.append(f"| {_o_bang1(g.get('nhan') or g.get('ma'))} | {_so_g6(g.get('k'))} | {_le_g6(g.get('rr'), 2)} | "
                      f"{_ci_le_g6(g.get('ci_95'), 2)} | {_le_g6(g.get('i2_pct'), 1)} | "
                      f"{_loi_van(', '.join(map(str, g.get('nghien_cuu') or [])))} |")
    if pn.get("q_giua_nhom") is not None:
        ra += ["", f"Khác biệt giữa các phân nhóm: Q = {_le_g6(pn['q_giua_nhom'], 2)}, df = "
                   f"{_so_g6(pn.get('df_giua_nhom'))}, p = {_le_p_g6(pn.get('p_giua_nhom'))} {N}  "]
    elif pn.get("ly_do"):
        ra += ["", f"Khác biệt giữa các phân nhóm: không kiểm định (G6) — {_loi_van(pn['ly_do'])}  "]
    return ra


def _o_dac_diem(v: Any) -> str:
    """Một ô bảng đặc điểm từng nghiên cứu: số chép nguyên văn (`_so_g6`), chữ (nhãn lựa chọn) qua `_o_bang1`; dữ liệu
    khoá không ghi ⇒ «—» (không phải ô chờ: giá trị trống là dữ kiện của bộ dữ liệu)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return "—"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return _so_g6(v)
    return _o_bang1(v)


def _bang_dac_diem_nc_g6(bd: Any) -> list[str]:
    """Bảng đặc điểm TỪNG nghiên cứu (G6 `bang_dac_diem_nghien_cuu`, PRISMA 2020 mục 17): cột = nhãn từ điển G5 do G6
    ghi, một dòng mỗi nghiên cứu. [] nếu tóm tắt không mang bảng dùng được."""
    if not (isinstance(bd, dict) and isinstance(bd.get("cot"), list) and isinstance(bd.get("dong"), list)
            and bd["dong"]):
        return []
    cot = [c for c in bd["cot"] if isinstance(c, dict) and c.get("bien")]
    nc = bd.get("nhan_nghien_cuu") if isinstance(bd.get("nhan_nghien_cuu"), dict) else {}
    ra = ["| " + " | ".join([_mot_dong(nc.get("nhan") or "Nghiên cứu", 80)]
                            + [_mot_dong(c.get("nhan") or c["bien"], 80) for c in cot]) + " |",
          "|" + "---|" * (len(cot) + 1)]
    for d in bd["dong"]:
        if isinstance(d, dict):
            gt = d.get("gia_tri") if isinstance(d.get("gia_tri"), dict) else {}
            ra.append("| " + " | ".join([_mot_dong(d.get("nghien_cuu"), 60)]
                                        + [_o_dac_diem(gt.get(c["bien"])) for c in cot]) + " |")
    return ra


def _cau_giong_nhau_nc_g6(bd: Any) -> list[str]:
    """Một câu cho các đặc điểm có/không giống nhau ở mọi nghiên cứu (G6 `giong_nhau`) — phần lớn là tiêu chí chọn, nên
    không chiếm cột của Bảng 1. Trường máy tính từ chính các tiêu chí đó không nói thêm điều gì ⇒ bỏ."""
    ds = [x for x in (bd or {}).get("giong_nhau") or [] if isinstance(x, dict) and x.get("kieu") != "calc"]
    if not ds:
        return []
    return ["*Giống nhau ở mọi nghiên cứu được đưa vào nên không lặp trong bảng:* "
            + "; ".join(f"{_mot_dong(x.get('nhan'), 80)} — {str(x.get('gia_tri')).lower()}" for x in ds) + ".  ", ""]


#: chỗ tên kết cục trong khung tóm tắt phát hiện — thay SAU bước tự kiểm số (tên kết cục do G1 chốt, không phải số G6)
_CHO_TEN_KET_CUC = "⟪KẾT_CỤC⟫"


def khoi_tom_tat_phat_hien_g6(ket_qua_g6: dict, ten_ket_cuc: str, muc_grade: str = "") -> list[str]:
    """Khung BẢNG TÓM TẮT PHÁT HIỆN (GRADE, SAP §5 khuôn tổng quan — PRISMA 2020 mục 22) từ số G6 đã có: số nghiên cứu,
    số người, nguy cơ hai nhánh và hiệu số trên 1000 người, RR gộp. Mức chắc chắn GRADE là PHÁN ĐOÁN CỦA NGƯỜI (5 lĩnh
    vực) ⇒ máy KHÔNG xếp mức: ô chép mức nhóm tác giả đã khai (`muc_grade`, một trong `MUC_GRADE`), chưa khai ⇒ ô chờ.
    Chỉ dựng cho phân tích gộp có `hieu_ung_tuyet_doi` + `tong`; mọi số tự kiểm nguyên văn trong tóm tắt G6 (lệch ⇒
    không dựng)."""
    if not (ket_qua_g6 or {}).get("da_dung"):
        return []
    tt = ket_qua_g6.get("tom_tat_g6") or {}
    kq = tt.get("dac_thu") if tt.get("loai_dac_thu") == "gop" else None
    if not isinstance(kq, dict):
        return []
    hu, tong = kq.get("hieu_ung_tuyet_doi"), kq.get("tong")
    if not (isinstance(hu, dict) and isinstance(tong, dict) and hu and tong):
        return []
    dong = (f"| {_CHO_TEN_KET_CUC} | {_so_g6(kq.get('k'))} ({_so_g6(tong.get('nguoi'))}) | "
            f"{_le_g6(hu.get('bien_co_chung_moi_1000'), 1)} | {_le_g6(hu.get('bien_co_can_thiep_moi_1000'), 1)} | "
            f"{_le_g6(hu.get('hieu_so_moi_1000'), 1)} ({_ci_le_g6(hu.get('ci_95_hieu_so_moi_1000'), 1)}) | "
            f"{_le_g6(kq.get('rr_gop_ngau_nhien'), 2)} ({_ci_le_g6(kq.get('ci_95'), 2)}) | "
            # chữ ô KHÔNG chứa «tác giả»: bước điền ô của giả lập 24 kịch bản khớp «tác giả» với TÊN người (22/11/2026
            # — bản chân thực từng ghi «ThS. Trần Thị B» vào cột mức chắc chắn)
            + (f"{CTB.hoa_dau(muc_grade)} |" if muc_grade in MUC_GRADE else
               "[CẦN XẾP MỨC CHẮC CHẮN GRADE — nhóm nghiên cứu đánh giá năm lĩnh vực: nguy cơ sai lệch, không nhất "
               "quán, gián tiếp, thiếu chính xác, sai lệch công bố; máy không xếp] |"))
    if kiem_so_trich_g6(dong, ket_qua_g6.get("van_ban_g6") or ""):
        return []
    return ["**§3c Bảng tóm tắt phát hiện (GRADE):**  ",
            "*Bảng tóm tắt phát hiện; mức chắc chắn của chứng cứ do nhóm tác giả xếp theo GRADE* "
            f"{NHAN_DOI_CHIEU_G6}  ", "",
            "| Kết cục | Số nghiên cứu (số người) | Nguy cơ nhóm chứng (trên 1000) | Nguy cơ nhóm can thiệp (trên 1000) | "
            "Hiệu số trên 1000 (95% CI) | RR gộp ngẫu nhiên (95% CI) | Mức chắc chắn (GRADE) |",
            "|---|---|---|---|---|---|---|",
            hien_so_g6(dong).replace(_CHO_TEN_KET_CUC, _mot_dong(ten_ket_cuc or "Kết cục chính", 120)),
            ""]


def _ghi_chu_hang_nhom_g6(tt: dict, mh: Any) -> list[str]:
    """Dòng chú thích chiều so sánh dưới bảng mô hình có hàng biến nhóm (`dac_ta_phan_tich.group`): nhóm `g1` so với
    nhóm `g0` theo `primary_outcome.groups` của G6 — [] nếu không xác định được hai nhóm hoặc bảng không có hàng đó."""
    po = tt.get("primary_outcome") if isinstance(tt.get("primary_outcome"), dict) else {}
    nhom = str(((tt.get("dac_ta_phan_tich") or {}) if isinstance(tt.get("dac_ta_phan_tich"), dict) else {})
               .get("group") or "")
    g = [_mot_dong(x) for x in (po.get("groups") or [])]
    if nhom and len(g) == 2 and isinstance(mh, dict) and any(
            isinstance(r, dict) and r.get("variable") == nhom for r in mh.get("results") or []):
        return [f"*Hàng «`{_mot_dong(nhom)}`»: nhóm `{g[1]}` so với nhóm `{g[0]}`.*  ", ""]
    return []


def _khoi_poisson_g6(tt: dict, tien_to: str = "G6", tien_to_tieu_de: str = "") -> list[str]:
    """Bảng hồi quy Poisson sai số robust (PR/RR hiệu chỉnh) của G6 + chú thích hàng nhóm. `tien_to_tieu_de` nói VAI
    của bảng theo SAP (phân tích chính, hay phân tích ca đầy đủ ở độ nhạy khi gán đa trị là chính — 23/11/2026)."""
    pp = tt.get("poisson_pr")
    if not isinstance(pp, dict):
        return []
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    tho, do = _khong_hiep_bien_g6(tt), ten_ty_so(pp)
    ten = (f"Mô hình Poisson sai số robust chỉ có biến nhóm — {do} chưa hiệu chỉnh hiệp biến" if tho else
           f"Mô hình đa biến Poisson sai số robust — {do} hiệu chỉnh theo các biến trong bảng")
    return (_bang_mo_hinh_g6(f"{tien_to_tieu_de}{ten} (G6, `{tien_to}_table4_poisson_pr.txt`; "
                             f"{_so_g6(pp.get('n_bien_co'))} biến cố)", pp, chua_hieu_chinh=tho)
            + _ghi_chu_hang_nhom_g6(tt, pp))


def _bang_da_bien_g6(tt: dict, tien_to: str, tien_to_tieu_de: str = "") -> list[str]:
    """Bảng mô hình logistic hoặc tuyến tính của lượt G6; chỉ có biến nhóm thì gọi đúng là chưa hiệu chỉnh hiệp biến."""
    tho = _khong_hiep_bien_g6(tt)
    ten = "Mô hình chỉ có biến nhóm, chưa hiệu chỉnh hiệp biến" if tho else "Mô hình đa biến"
    return _bang_mo_hinh_g6(f"{tien_to_tieu_de}{ten} (G6, `{tien_to}_table4_multivariate.txt`)", tt["multivariate"],
                            chua_hieu_chinh=tho)


def _khoi_mi_g6(tt: dict, tien_to_tieu_de: str = "", tien_to: str = "G6") -> list[str]:
    """Khối GÁN ĐA TRỊ của G6: dòng m + số hàng được gán, bảng mô hình gộp theo Rubin, chú thích hàng nhóm. G6 không chạy
    (skipped) hoặc báo lỗi ⇒ ô chờ người thật kèm lý do G6 ghi. `tien_to_tieu_de` nói vai theo SAP (23/11/2026)."""
    N = NHAN_DOI_CHIEU_G6
    mi = tt.get("multiple_imputation")
    if not isinstance(mi, dict):
        return []
    if mi.get("khong_co_o_thieu"):  # 24/12/2026: không có gì để gán thì không phải ô chờ
        return ["Không người nào thiếu dữ liệu ở các biến của mô hình, nên phép gán đa trị định trước không cần dùng.  "]
    if mi.get("skipped"):
        return [f"[CẦN KẾT QUẢ THẬT — G6 không chạy gán đa trị (MI): {_trong_o(mi.get('reason'))}]  "]
    if mi.get("error"):
        return [f"Gán đa trị (MI): [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(mi['error'])}]  "]
    return ([f"Gán đa trị (G6): m = {_so_g6(mi.get('n_imputations'))}; {_so_g6(mi.get('n_missing_rows'))}/"
             f"{_so_g6(mi.get('n_total'))} hàng có dữ liệu thiếu được gán {N}  ", ""] + _dong_cach_gan_g7(mi)
            + _dong_mi_cox_g7(tt, mi)
            + _dong_dich_mnar_g7(mi.get("dich_mnar"))
            + _bang_mo_hinh_g6(f"{tien_to_tieu_de}Gán đa trị (G6, `{tien_to}_table5_multiple_imputation.txt`)", mi,
                               chua_hieu_chinh=_khong_hiep_bien_g6(tt))
            + _bang_pr_tho_mi_g7(mi) + _ghi_chu_hang_nhom_g6(tt, mi))


def _dong_cach_gan_g7(mi: dict) -> list[str]:
    """Cách gán ĐÃ CHẠY khi SAP định gán theo loại biến (29/12/2026): mỗi biến gán bằng mô hình nào, bao nhiêu lần phải
    dùng dữ liệu tăng cường. Tên biến đứng trong ngoặc: bản nộp thay mã cột bằng nhãn, nhãn mở đầu bằng động từ («dùng
    corticoid…») mà không có ngoặc thì dính vào câu. Phần mềm gán chỉ nói một lần, ở câu phần mềm của phần Phương pháp
    (`_phan_mem_gan_g7`). Lượt gán mọi biến bằng so khớp (mặc định) không có khoá này ⇒ không thêm câu."""
    cach = mi.get("cach_gan_tung_bien")
    if not isinstance(cach, dict) or not cach:
        return []
    import gan_theo_loai_bien as GTL  # noqa: PLC0415

    loai = {GTL.LOGISTIC: "biến hai mức", GTL.DA_DANH: "biến định danh từ ba mức", GTL.SO_KHOP: "biến còn lại"}
    ve = [f"{loai[k]} ({_ds_bien(cot)}) bằng {ten}" for k, ten in GTL.TEN_CACH.items()
          if (cot := [c for c, v in cach.items() if v == k])]
    dong = [f"Giá trị thiếu được gán theo loại biến: {'; '.join(ve)} {NHAN_DOI_CHIEU_G6}  "]
    if tang := {c: n for c, n in (mi.get("tang_cuong") or {}).items() if n}:
        tong = f"/{_so_g6(mi['tong_lan_gan'])}" if mi.get("tong_lan_gan") else ""
        dong.append("Khi một mức hoặc một ô có quá ít người, mô hình gán được khớp trên dữ liệu tăng cường: "
                    + "; ".join(f"`{_mot_dong(c, 80)}` {_so_g6(n)}{tong} lần gán" for c, n in tang.items())
                    + f" {NHAN_DOI_CHIEU_G6}  ")
    return [*dong, ""]


def _dong_mi_cox_g7(tt: dict, mi: dict) -> list[str]:
    """Phần riêng của gán đa trị cho mô hình Cox (24/12/2026): biến hiệu chỉnh, số biến cố, mô hình gán dùng nguy cơ tích
    luỹ Nelson–Aalen, người bị loại trước khi gán. HR từng cặp nhóm khi biến nhóm có từ ba mức."""
    if mi.get("model") != "cox_mi":
        return []
    N, hb = NHAN_DOI_CHIEU_G6, (tt.get("dac_ta_phan_tich") or {}).get("covariates") or []
    dong = [f"Mô hình Cox{' hiệu chỉnh theo các hiệp biến ' + _ds_bien(hb) if hb else ''}; "
            f"{_so_g6(mi.get('n_events'))} biến cố; mô hình gán có chỉ báo biến cố và nguy cơ tích luỹ Nelson–Aalen tại "
            f"thời điểm theo dõi của từng người {N}  "]
    if mi.get("loai_thieu_thoi_gian"):
        dong.append(f"{_so_g6(mi['loai_thieu_thoi_gian'])} hàng thiếu thời gian theo dõi hoặc biến cố không được gán và bị "
                    f"loại trước đó {N}  ")
    if isinstance(mi.get("cluster"), dict):  # 24/12/2026: Cox theo cụm
        dong.append(f"Phương sai trong từng bộ gán tính theo cụm `{_mot_dong(mi['cluster'].get('cot'), 60)}` "
                    f"({_so_g6(mi['cluster'].get('so_cum'))} cụm) {N}  ")
    if len(mi.get("cap") or []) > 1:
        dong += [f"HR nhóm {_mot_dong(x.get('nhom'))} so với nhóm {_mot_dong(x.get('chuan'))} = {_so_g6(x.get('HR'))} "
                 f"(95% CI {_ci_g6(x.get('CI_95'))}), p = {_p_g6(x.get('p'))} {N}  " for x in mi["cap"]]
    return [*dong, ""]


def _dong_dich_mnar_g7(dm: Any) -> list[str]:
    """Câu độ nhạy với cơ chế thiếu không ngẫu nhiên: biến nào được dịch bao nhiêu, ở bao nhiêu ô đã gán."""
    if not isinstance(dm, dict):
        return []
    san = f", không nhỏ hơn {_so_g6(dm['toi_thieu'])}" if dm.get("toi_thieu") is not None else ""
    return [f"Giá trị gán của `{_mot_dong(dm.get('cot'), 80)}` được cộng {_so_g6(dm.get('luong'))} (theo đơn vị của biến "
            f"trong mô hình{san}) ở {_so_g6(dm.get('so_o_dich'))} ô thiếu {NHAN_DOI_CHIEU_G6}  ", ""]


def _bang_pr_tho_mi_g7(mi: dict) -> list[str]:
    """PR hoặc RR (Cox: HR) THÔ tính trên cùng các bộ gán với ước lượng hiệu chỉnh (hai cột đứng cạnh nhau phải cùng tập
    người)."""
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    kq = [r for r in mi.get("tho") or [] if isinstance(r, dict)]
    if not kq:
        return []
    do = "HR" if mi.get("model") == "cox_mi" else "PR"  # khoá số trong tệp kết quả
    ten_do = ten_ty_so(mi) if do == "PR" else do
    dong = [f"*{ten_do} thô (từng biến một) trên cùng các bộ gán đa trị* {NHAN_DOI_CHIEU_G6}  ", "",
            f"| Biến | {ten_do} thô | 95% CI | p |", "|---|---|---|---|"]
    for r in kq:
        ten = _mot_dong(r.get("variable", "?"))
        if r.get("khong_hoi_tu") or do not in r:
            dong.append(f"| `{ten}` | [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ, không dùng số này] | — | — |")
            continue
        dong.append(f"| `{ten}` | {_so_g6(r[do])} | " + ("không báo | không báo |" if r.get("khong_ktc") else
                                                          f"{_ci_g6(r.get('CI_95'))} | {_p_g6(r.get('p'))} |"))
    return [*dong, "", *_dong_nhom_phan_loai_g7(mi.get("nhom_phan_loai_tho"), tho=True)]


def _khoi_theo_vai_g6(tt: dict, nguon: str, tien_to: str, chinh: Optional[str], ts: Optional[dict],
                      nhan: tuple = NHAN_UOC_LUONG_CHINH) -> tuple:
    """(khối ước lượng của lượt — §3 cho lượt chính, khối của từng phân tích ở §5; khối ca đầy đủ đi kèm) theo ước
    lượng `chinh` của lượt. Gán đa trị (`chinh` = «mi») ⇒ ước lượng thô + bảng gán đa trị mang nhãn; mô hình ca đầy đủ
    cùng loại (Poisson/đa biến — `ts.outcome_type`; Cox khi đặc tả khai time) tách ra khối thứ hai. Còn lại ⇒
    `_khoi_uoc_luong_g6`."""
    phu = nhan[0] != NHAN_UOC_LUONG_CHINH[0]
    if chinh != "mi":
        return _khoi_uoc_luong_g6(tt, nguon, tien_to, chinh=chinh, nhan=nhan, vai_phu=phu), []
    khoa_cdd = ("survival" if (ts or {}).get("time") else
                "poisson_pr" if (ts or {}).get("outcome_type") == "poisson_pr" else "multivariate")
    tt_loc = {k: v for k, v in tt.items() if k != khoa_cdd}
    khoi = (_khoi_uoc_luong_g6(tt_loc, nguon, tien_to, vai_phu=phu)
            if any(k in tt_loc for k in _KHOA_UOC_LUONG_G6) else [])
    if khoi and khoi[-1] != "":
        khoi.append("")
    khoi += _khoi_mi_g6(tt, f"{CTB.hoa_dau(nhan[0])} — ", tien_to)
    cdd = "Phân tích ca đầy đủ (không gán đa trị) — độ nhạy so với gán đa trị theo SAP: "
    if khoa_cdd == "survival":  # Kaplan–Meier và cách xử lý nguy cơ không tỷ lệ thuộc phân tích chính, không phải độ nhạy
        sv = tt.get("survival") if isinstance(tt.get("survival"), dict) else {}
        km = [] if "kaplan_meier" in tt_loc and any(k in tt_loc for k in _KHOA_UOC_LUONG_G6) else \
            _khoi_kaplan_meier_g6(tt.get("kaplan_meier"), tien_to)
        ph = _khoi_xu_ly_ph_g7(sv.get("xu_ly_ph"), NHAN_DOI_CHIEU_G6, sv.get("time_col"))
        khoi += (([""] if khoi and khoi[-1] else []) + (["Tính trên ca đủ dữ liệu:  "] + ph if ph else [])
                 + ([] if phu else _dong_nguy_co_ty_le_g7(sv, tren_ca_du=True)) + km)
        c = _khoi_cox_g6(sv, xu_ly_ph=False, tt=tt)
        return khoi, [cdd.rstrip() + "  ", *c] if c else []
    if khoa_cdd == "poisson_pr":
        return khoi, _khoi_poisson_g6(tt, tien_to, cdd)
    if isinstance(tt.get("multivariate"), dict):
        return khoi, (_bang_da_bien_g6(tt, tien_to, cdd) + _ghi_chu_hang_nhom_g6(tt, tt["multivariate"]))
    return khoi, []


def _mo_hinh_gop_chinh(mo_ta: Any) -> Optional[str]:
    """Mô hình gộp SAP chốt là CHÍNH (khoá «Mô hình gộp» của SAP khuôn tổng quan — vd «hiệu ứng ngẫu nhiên (REML hoặc
    DerSimonian–Laird) là chính; hiệu ứng cố định ở độ nhạy») ⇒ «gop_ngau_nhien» | «gop_co_dinh»; không nói rõ ⇒ None
    (không đoán — bản thảo giữ hai RR đứng cạnh như trước)."""
    t = str(mo_ta or "").lower()
    m = re.search(r"(ngẫu nhiên|random|cố định|fixed)[^;.]*?\blà\s+(?:mô hình\s+)?chính\b", t)
    if not m:
        return None
    return "gop_ngau_nhien" if m.group(1) in ("ngẫu nhiên", "random") else "gop_co_dinh"


def _dac_ta_chinh_g6(out_dir: Path) -> Optional[dict]:
    """Tham số của phân tích vai «chinh» trong ĐẶC TẢ SAP G6 (`G6_DAC_TA_SAP.json`, do thống kê viên soạn từ SAP đã khoá)
    — nguồn duy nhất cho biết ước lượng nào là PHÂN TÍCH CHÍNH theo SAP (23/11/2026: G7 từng đặt ước lượng ca đầy đủ ở
    §3 còn gán đa trị — phân tích chính theo SAP — ở §5 độ nhạy: sai lệch báo cáo so với SAP). None khi chưa có/không đọc
    được đặc tả hoặc SAP đã ĐỔI sau khi soạn đặc tả (đặc tả cũ không còn nói đúng SAP) ⇒ bản thảo giữ cách trình bày cũ."""
    try:
        import chay_sap_g6 as CSG  # noqa: PLC0415

        dac_ta = CSG.doc_dac_ta(Path(out_dir))
        kiem = CSG.kiem_dac_ta(Path(out_dir), dac_ta)
    except Exception:  # noqa: BLE001 — chưa có đặc tả/đọc lỗi ⇒ không biết phân tích chính theo đặc tả
        return None
    if isinstance(kiem, dict) and kiem.get("sap_khop") is False:
        return None
    pt = next((x for x in (dac_ta.get("phan_tich") or []) if isinstance(x, dict) and x.get("vai") == "chinh"), None)
    ts = pt.get("tham_so") if isinstance(pt, dict) else None
    return dict(ts) if isinstance(ts, dict) else None


def _ho_mo_hinh_khop_sap(model: Any, phuong_phap: Any) -> bool:
    """Mô hình G6 đã chạy (`model` của khối G6) có cùng HỌ với phương pháp phân tích chính SAP §4 chốt không — chưa đọc
    được SAP ⇒ True (đặc tả G6 là căn cứ). SAP nêu họ mô hình KHÁC (vd SAP «Conditional logistic regression» mà G6 chạy
    `logistic` không điều kiện) hoặc họ máy không nhận ra ⇒ False: bản thảo không gắn nhãn «phân tích chính theo SAP»
    cho một mô hình SAP không chốt."""
    pp, m = str(phuong_phap or "").lower(), str(model or "").lower()
    if not pp.strip():
        return True
    # 23/11/2026: G6 chạy hồi quy logistic có điều kiện với `model` = «logistic_dk» (đặc tả khai bo_ghep)
    if re.search(r"conditional|có điều kiện", pp):
        return bool(re.search(r"conditional|clogit|logistic_dk", m))
    if re.search(r"poisson|log-binomial", pp):
        return bool(re.search(r"poisson|binomial", m))
    if re.search(r"\bcox\b|proportional hazards", pp):  # 24/12/2026: gán đa trị cho mô hình Cox (`cox_mi`)
        return "cox" in m
    if "logistic" in pp:
        return bool(re.search(r"logistic|logit", m)) and "logistic_dk" not in m
    if re.search(r"tuyến tính|linear|ancova", pp):
        return bool(re.search(r"ols|linear", m))
    return False


def _phan_tich_chinh_g6(tt: dict, dac_ta: Optional[dict], sap: Optional[dict] = None) -> Optional[str]:
    """Ước lượng nào của tóm tắt G6 là PHÂN TÍCH CHÍNH theo SAP — từ tham số vai «chinh» của đặc tả G6 (`dac_ta`) và chữ
    SAP đã khoá (`sap` = `_sap_tom_tat`): «mi» (gán đa trị, `n_imputations` > 0) · «cox» (sống còn) · «poisson_pr» ·
    «rd» (SAP §4 chốt hiệu số nguy cơ — vd không kém hơn so với biên Δ) · «multivariate» (hồi quy hiệu chỉnh có hiệp biến)
    · «gop_ngau_nhien»/«gop_co_dinh» (SAP chốt mô hình gộp chính). None ⇒ không có đặc tả, đặc tả lệch tóm tắt G6 (kết
    cục/nhóm khác — tóm tắt không phải của lượt chính), hoặc không xác định được — bản thảo giữ cách trình bày cũ."""
    if not isinstance(dac_ta, dict) or not isinstance(tt, dict):
        return None
    sap = sap or {}
    dt_g6 = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    for k in ("outcome", "group", "time", "event"):
        if dac_ta.get(k) and dt_g6.get(k) and str(dac_ta[k]) != str(dt_g6[k]):
            return None
    if dac_ta.get("loai_dac_thu") == "gop" or tt.get("loai_dac_thu") == "gop":
        return _mo_hinh_gop_chinh(sap.get("mo_hinh_gop"))
    # 05/12/2026 (M7 bước 3): trước–sau ghép cặp — SAP §4 khoá đúng một phép so sánh trong người; tóm tắt phải cùng cặp
    # lần đo với đặc tả (lượt khác cặp ⇒ không gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "truoc_sau" and tt.get("loai_dac_thu") == "truoc_sau":
        dt_ts = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        return "truoc_sau" if (str(dt_ts.get("cot_truoc")), str(dt_ts.get("cot_sau"))) == \
            (str(dac_ta.get("truoc")), str(dac_ta.get("sau"))) else None
    # 06/12/2026 (G6 phương án b — đo lặp): SAP §4 khoá mô hình đo lặp; tóm tắt phải cùng kết cục dạng dài với đặc tả
    if dac_ta.get("loai_dac_thu") == "do_lap" and tt.get("loai_dac_thu") == "do_lap":
        dt_dl = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_dl.get("cot") if isinstance(dt_dl.get("cot"), dict) else {}
        return "do_lap" if str(cot.get("outcome")) == str(dac_ta.get("outcome")) else None
    # 06/12/2026 (G6 phương án b — nguy cơ cạnh tranh): SAP §4 khoá Fine–Gray; tóm tắt phải cùng bộ ba thời gian · mã sự
    # kiện · nhóm VÀ cùng tập hiệp biến với đặc tả vai «chinh» (lượt thô không hiệu chỉnh ⇒ không gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "canh_tranh" and tt.get("loai_dac_thu") == "canh_tranh":
        dt_ct = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_ct.get("cot") if isinstance(dt_ct.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("thoi_gian", "su_kien", "nhom"))
        cung_hb = [str(x) for x in cot.get("hiep_bien") or []] == [str(x) for x in dac_ta.get("covariates") or []]
        return "canh_tranh" if cung and cung_hb else None
    # 17/12/2026 (loại 8/23 — ca–thuần tập): SAP §4 khoá Cox có trọng số với một cách đặt trọng số chính; tóm tắt phải
    # cùng bộ bốn cột (thời gian · biến cố · cờ tiểu thuần tập · nhóm), cùng tập hiệp biến VÀ cùng cách đặt trọng số
    # chính với đặc tả vai «chinh» (lượt thô không hiệu chỉnh ⇒ không gắn nhãn chính)
    # 17/12/2026 (loại 10/23 — chuỗi ca tự đối chứng): SAP §4 khoá một cửa sổ nguy cơ; tóm tắt phải cùng ba cột ngày VÀ
    # cùng cửa sổ (đầu, cuối, cửa sổ trước) với đặc tả vai «chinh» (lượt độ nhạy cửa sổ khác ⇒ không gắn nhãn chính)
    # 17/12/2026 (loại 11/23 — nghiên cứu sinh thái): SAP §4 khoá một Δ và một tập hiệp biến khu vực; tóm tắt phải cùng
    # ba cột (số ca · kỳ vọng · phơi nhiễm), cùng tập hiệp biến VÀ cùng Δ với đặc tả vai «chinh»
    # 17/12/2026 (loại 12/23 — liên quan di truyền): SAP §4 khoá một cột kiểu gen và một tập hiệp biến; tóm tắt phải
    # cùng cột nhóm, cùng cột kiểu gen VÀ cùng tập hiệp biến với đặc tả vai «chinh» (lượt thô, lượt nhóm nhỏ ⇒ không
    # gắn nhãn chính)
    # 17/12/2026 (loại 13/23 — thử nghiệm giai thừa 2 × 2): SAP §4 khoá kết cục, hai yếu tố và một tập hiệp biến nền;
    # tóm tắt phải cùng ba cột VÀ cùng tập hiệp biến với đặc tả vai «chinh» (lượt thô, nhiều nhánh, nhóm nhỏ ⇒ không
    # gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "giai_thua" and tt.get("loai_dac_thu") == "giai_thua":
        dt_gt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_gt.get("cot") if isinstance(dt_gt.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("outcome", "yeu_to_a", "yeu_to_b"))
        cung_hb = sorted(map(str, cot.get("hiep_bien") or [])) == sorted(map(str, dac_ta.get("covariates") or []))
        return "giai_thua" if cung and cung_hb else None
    if dac_ta.get("loai_dac_thu") == "di_truyen" and tt.get("loai_dac_thu") == "di_truyen":
        dt_dt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_dt.get("cot") if isinstance(dt_dt.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("nhom", "kieu_gen"))
        cung_hb = sorted(map(str, cot.get("hiep_bien") or [])) == sorted(map(str, dac_ta.get("covariates") or []))
        return "di_truyen" if cung and cung_hb else None
    if dac_ta.get("loai_dac_thu") == "sinh_thai" and tt.get("loai_dac_thu") == "sinh_thai":
        dt_st = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_st.get("cot") if isinstance(dt_st.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("outcome", "ky_vong", "phoi_nhiem"))
        cung_hb = sorted(map(str, cot.get("covariates") or [])) == sorted(map(str, dac_ta.get("covariates") or []))
        try:
            cung_d = float(dt_st.get("delta")) == float(dac_ta.get("delta"))
        except (TypeError, ValueError):
            cung_d = False
        return "sinh_thai" if cung and cung_hb and cung_d else None
    if dac_ta.get("loai_dac_thu") == "sccs" and tt.get("loai_dac_thu") == "sccs":
        dt_sc = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_sc.get("cot") if isinstance(dt_sc.get("cot"), dict) else {}
        cs = dt_sc.get("cua_so") if isinstance(dt_sc.get("cua_so"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("quan_sat", "bien_co", "phoi_nhiem"))
        cung_cs = all(str(cs.get(k1)) == str(dac_ta.get(k2, 0 if k2 == "cua_so_truoc" else None))
                      for k1, k2 in (("dau", "cua_so_dau"), ("cuoi", "cua_so_cuoi"), ("truoc", "cua_so_truoc")))
        return "sccs" if cung and cung_cs else None
    if dac_ta.get("loai_dac_thu") == "ca_thuan_tap" and tt.get("loai_dac_thu") == "ca_thuan_tap":
        dt_cc = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_cc.get("cot") if isinstance(dt_cc.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("thoi_gian", "bien_co", "tieu_thuan_tap", "nhom"))
        cung_hb = [str(x) for x in cot.get("hiep_bien") or []] == [str(x) for x in dac_ta.get("covariates") or []]
        cung_pp = (str(dt_cc.get("phuong_phap_chinh") or "prentice")
                   == str(dac_ta.get("phuong_phap_chinh") or "prentice").strip().lower())
        return "ca_thuan_tap" if cung and cung_hb and cung_pp else None
    # 06/12/2026 (G6 phương án b — điểm xu hướng): SAP §4 khoá IPTW với MỘT ước lượng đích; tóm tắt phải cùng kết cục ·
    # nhóm · tập biến của mô hình điểm xu hướng VÀ cùng ước lượng đích với đặc tả vai «chinh» (lượt độ nhạy ATT ⇒ không
    # gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "diem_xu_huong" and tt.get("loai_dac_thu") == "diem_xu_huong":
        dt_dx = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_dx.get("cot") if isinstance(dt_dx.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("outcome", "nhom"))
        cung_hb = [str(x) for x in cot.get("hiep_bien") or []] == [str(x) for x in dac_ta.get("covariates") or []]
        cung_uoc = str(dt_dx.get("uoc_luong") or "ATE") == str(dac_ta.get("uoc_luong") or "ATE")
        return "diem_xu_huong" if cung and cung_hb and cung_uoc else None
    # 06/12/2026 (G6 phương án b — nhị thức âm): SAP §4 khoá NB2 có offset thời gian phơi nhiễm; tóm tắt phải cùng kết
    # cục · nhóm · biến thời gian phơi nhiễm VÀ cùng tập hiệp biến với đặc tả vai «chinh» (lượt thô không hiệu chỉnh của
    # §9 ⇒ không gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "nhi_thuc_am" and tt.get("loai_dac_thu") == "nhi_thuc_am":
        dt_nb = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_nb.get("cot") if isinstance(dt_nb.get("cot"), dict) else {}
        cung = all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("outcome", "nhom", "thoi_gian_phoi_nhiem"))
        cung_hb = [str(x) for x in cot.get("covariates") or []] == [str(x) for x in dac_ta.get("covariates") or []]
        return "nhi_thuc_am" if cung and cung_hb else None
    # 06/12/2026 (G6 phương án b — đồng thuận): SAP §4 khoá Bland–Altman + ICC; tóm tắt phải cùng cặp phương pháp đo
    # (cùng chiều hiệu A − B) với đặc tả vai «chinh»
    if dac_ta.get("loai_dac_thu") == "dong_thuan" and tt.get("loai_dac_thu") == "dong_thuan":
        dt_dt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_dt.get("cot") if isinstance(dt_dt.get("cot"), dict) else {}
        return "dong_thuan" if all(str(cot.get(k)) == str(dac_ta.get(k))
                                   for k in ("phuong_phap_a", "phuong_phap_b")) else None
    # 08/12/2026 (việc 3 — thử nghiệm một nhánh): SAP §4 khoá tỷ lệ đáp ứng so với p0 theo thiết kế Simon; tóm tắt phải
    # cùng kết cục · p0 · cột giai đoạn · điều kiện lọc với đặc tả vai «chinh» (lượt độ nhạy một giai đoạn trên người
    # đánh giá được ⇒ không gắn nhãn chính)
    if dac_ta.get("loai_dac_thu") == "mot_nhanh" and tt.get("loai_dac_thu") == "mot_nhanh":
        dt_mn = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_mn.get("cot") if isinstance(dt_mn.get("cot"), dict) else {}
        cung = (str(cot.get("outcome")) == str(dac_ta.get("outcome"))
                and str(cot.get("giai_doan") or "") == str(dac_ta.get("giai_doan") or "")
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or "")
                and dt_mn.get("p0") == dac_ta.get("p0"))
        return "mot_nhanh" if cung else None
    # 10/12/2026 (YC-06 — ngẫu nhiên Mendel hai mẫu): SAP §4 khoá IVW trên năm cột thống kê tóm tắt; tóm tắt phải cùng
    # năm cột và cùng điều kiện lọc với đặc tả vai «chinh» (lượt độ nhạy bỏ SNP yếu ⇒ không gắn nhãn chính)
    # 11/12/2026 (YC-06 — tổng quan phạm vi): SAP §4 khoá bản đồ chứng cứ trên biến biểu đồ hoá (+ chiều thứ hai);
    # tóm tắt phải cùng hai biến và cùng điều kiện lọc với đặc tả vai «chinh» (lượt bỏ tài liệu xám ⇒ không nhãn chính)
    if dac_ta.get("loai_dac_thu") == "ban_do" and tt.get("loai_dac_thu") == "ban_do":
        dt_bd = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        ch = dt_bd.get("bang_cheo") if isinstance(dt_bd.get("bang_cheo"), dict) else {}
        cung = (str(dt_bd.get("bien")) == str(dac_ta.get("cot"))
                and str(ch.get("bien_cheo") or "") == str(dac_ta.get("cot_cheo") or "")
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        return "ban_do" if cung else None
    # 11/12/2026 (YC-06 — loạt N-of-1): SAP §4 khoá hiệu gộp trên ĐỦ các cột chu kỳ; tóm tắt phải cùng danh sách cột
    # (cùng thứ tự) và cùng điều kiện lọc với đặc tả vai «chinh» (lượt hai chu kỳ đầu hay theo đề cương ⇒ không nhãn chính)
    if dac_ta.get("loai_dac_thu") == "n_cua_1" and tt.get("loai_dac_thu") == "n_cua_1":
        dt_n1 = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cung = ([str(x) for x in dt_n1.get("cot_chu_ky") or []] == [str(x) for x in dac_ta.get("cot_chu_ky") or []]
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        return "n_cua_1" if cung else None
    # 11/12/2026 (YC-06 — gộp mạng lưới): SAP §4 khoá mạng lưới trên năm cột của bảng trích xuất và một can thiệp tham
    # chiếu; tóm tắt phải cùng năm cột, cùng tham chiếu và cùng điều kiện lọc với đặc tả vai «chinh» (lượt loại thử
    # nghiệm nguy cơ sai lệch cao hay theo dõi ngắn ⇒ không nhãn chính)
    if dac_ta.get("loai_dac_thu") == "gop_mang_luoi" and tt.get("loai_dac_thu") == "gop_mang_luoi":
        cung = (all(str(dt_g6.get(k)) == str(dac_ta.get(k)) for k in ("nhan_nghien_cuu", "can_thiep_1", "can_thiep_2",
                                                                      "hieu_ung", "sai_so", "can_thiep_tham_chieu"))
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        return "gop_mang_luoi" if cung else None
    # 16/12/2026 (loại 3/23 — báo cáo ca): SAP §4 khoá diễn tiến chỉ số chính trên các cột mốc định trước; tóm tắt phải
    # cùng danh sách cột mốc (cùng thứ tự) và cùng điều kiện lọc với đặc tả vai «chinh»
    if dac_ta.get("loai_dac_thu") == "mo_ta_ca" and tt.get("loai_dac_thu") == "mo_ta_ca":
        dt_ca = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}

        def _ds(v: Any) -> list:
            return [s.strip() for s in v.split(",") if s.strip()] if isinstance(v, str) else [str(x) for x in v or []]

        cung = (_ds(dt_ca.get("cot_moc")) == _ds(dac_ta.get("cot_moc"))
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        return "mo_ta_ca" if cung else None
    # 16/12/2026 (loại 4/23 — đồng thuận Delphi): SAP §4 khoá các cột điểm từng mục ở từng vòng; tóm tắt phải cùng danh
    # sách cột (cùng thứ tự mục × vòng), cùng số vòng, cùng ngưỡng và cùng điều kiện lọc với đặc tả vai «chinh»
    if dac_ta.get("loai_dac_thu") == "delphi" and tt.get("loai_dac_thu") == "delphi":
        dt_dp = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot_kq = [str(c) for m in dt_dp.get("muc") or [] if isinstance(m, dict) for c in m.get("cot") or []]
        cot_dt = dac_ta.get("cot_muc")
        cot_dt = ([x.strip() for x in cot_dt.split(",") if x.strip()] if isinstance(cot_dt, str)
                  else [str(x) for x in cot_dt or []])
        try:
            cung = (cot_kq == cot_dt and int(dt_dp.get("so_vong")) == int(dac_ta.get("so_vong"))
                    and float(dt_dp.get("nguong")) == float(dac_ta.get("nguong_dong_thuan") or 0.75)
                    and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        except (TypeError, ValueError):
            cung = False
        return "delphi" if cung else None
    if dac_ta.get("loai_dac_thu") == "mr" and tt.get("loai_dac_thu") == "mr":
        dt_mr = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        cot = dt_mr.get("cot") if isinstance(dt_mr.get("cot"), dict) else {}
        cung = (all(str(cot.get(k)) == str(dac_ta.get(k)) for k in ("snp", "beta_x", "se_x", "beta_y", "se_y"))
                and str(dt_g6.get("loc") or "") == str(dac_ta.get("loc") or ""))
        return "mr" if cung else None
    if dac_ta.get("loai_dac_thu"):
        return None
    if dac_ta.get("pls_sem"):  # 23/11/2026: PLS-SEM — phân tích chính là khối pls_sem của tóm tắt (nếu có)
        return "pls_sem" if isinstance(tt.get("pls_sem"), dict) else None
    pp = str(sap.get("phuong_phap_chinh") or "")

    def model(khoa: str) -> Any:
        return tt[khoa].get("model") if isinstance(tt.get(khoa), dict) else None

    n_mi = dac_ta.get("n_imputations")
    mi = tt.get("multiple_imputation")
    # 23/12/2026: không người nào thiếu dữ liệu ở biến của mô hình ⇒ không có gì để gán, mô hình trên mọi quan sát chính
    # là phân tích SAP định; mọi lý do bỏ qua khác vẫn là «mi» (ô chờ, không để ca đầy đủ đứng thay)
    khong_thieu = isinstance(mi, dict) and mi.get("khong_co_o_thieu") is True
    if isinstance(n_mi, int) and not isinstance(n_mi, bool) and n_mi > 0 and not khong_thieu:
        # G6 không chạy được gán đa trị (không có mô hình) vẫn là «mi»: §3 hiện ô lỗi của phân tích chính, ước lượng ca
        # đầy đủ không được đứng vào chỗ đó
        return "mi" if model("multiple_imputation") is None or _ho_mo_hinh_khop_sap(model("multiple_imputation"), pp) \
            else None
    if dac_ta.get("time") and dac_ta.get("event"):
        return "cox"
    if dac_ta.get("outcome_type") == "poisson_pr":
        return "poisson_pr" if _ho_mo_hinh_khop_sap(model("poisson_pr"), pp) else None
    if dac_ta.get("outcome") and re.search(r"risk difference|hiệu tỷ lệ|hiệu số nguy cơ", pp.lower()):
        return "rd"
    if (dac_ta.get("outcome") and dac_ta.get("covariates") and isinstance(tt.get("multivariate"), dict)
            and _ho_mo_hinh_khop_sap(model("multivariate"), pp)):
        return "multivariate"
    return None


_HANG_PHAN_CACH_RE = re.compile(r"\|(?:\s*:?-{3,}:?\s*\|)+")


def _hang_du_lieu_bang(dong: list) -> list[str]:
    """Hàng DỮ LIỆU của các bảng Markdown trong `dong` (hàng nằm sau dòng phân cách «|---|») — hàng tiêu đề và văn
    xuôi (nguồn trích, ngưỡng, chú thích) không tính."""
    ra: list[str] = []
    trong_bang = False
    for d in dong:
        s = str(d).strip()
        if not s.startswith("|"):
            trong_bang = False
        elif _HANG_PHAN_CACH_RE.fullmatch(s):
            trong_bang = True
        elif trong_bang:
            ra.append(s)
    return ra


def _khoi_pls_sem_g6(tt: dict, nguon: str, nhan_chinh: Optional[str] = None) -> list[str]:
    """Kết quả PLS-SEM (23/11/2026) — CHÉP NGUYÊN VĂN các dòng trình bày G6 dựng (`pls_sem.trinh_bay_md`: thứ tự Hair và
    cộng sự 2019, doi:10.1108/EBR-11-2018-0203; số kiểu Việt). Kiểm chéo cSEM không khớp ⇒ ô [CẦN THỐNG KÊ VIÊN] (số
    chưa được dùng cho tới khi tìm ra nguyên nhân); lỗi seminr ⇒ ô [CẦN THỐNG KÊ VIÊN] thay bảng.

    24/11/2026 (quy ước số tiếng Việt): bảng trình bày nằm TRONG chính tóm tắt G6, nên tự kiểm chung của bản nháp
    (`kiem_so_trich_g6` trên cả tệp) luôn khớp với chính nó. Từng số ở hàng dữ liệu của bảng phải truy được về GIÁ TRỊ
    tính (`danh_gia`, `seminr`, `q2_predict_csem`…) của tóm tắt đã bỏ `trinh_bay_md` — cách in là `hien_so_g6` của giá
    trị đó (`pls_sem.so3`); số sửa tay, làm tròn lại hay tính lại ⇒ ô [CẦN THỐNG KÊ VIÊN] thay bảng."""
    p = tt["pls_sem"]
    loi = p.get("loi") or {}
    if loi.get("seminr") or not p.get("trinh_bay_md"):
        return [f"[CẦN THỐNG KÊ VIÊN — G6 PLS-SEM không ra kết quả: {_trong_o(loi.get('seminr') or loi or 'không rõ')}]  "]
    goc = {**tt, "pls_sem": {k: v for k, v in p.items() if k != "trinh_bay_md"}}
    lech = kiem_so_trich_g6("\n".join(_hang_du_lieu_bang(p["trinh_bay_md"])), json.dumps(goc, ensure_ascii=False))
    if lech:
        return [f"[CẦN THỐNG KÊ VIÊN — bảng PLS-SEM của G6 có số không truy được về giá trị tính trong tóm tắt "
                f"({_trong_o(', '.join(lech[:6]))}) — chạy lại pls_sem.py, không dùng bảng]  "]
    tieu_de = (f"*{CTB.hoa_dau(nhan_chinh)} — " if nhan_chinh else "*") + \
        f"PLS-SEM (G6, `{nguon}`; seminr tính chính, cSEM kiểm chéo)* {NHAN_DOI_CHIEU_G6}  "
    ra = [tieu_de, "", *[str(x) for x in p["trinh_bay_md"]], ""]
    kc = tt.get("kiem_cheo") if isinstance(tt.get("kiem_cheo"), dict) else {}
    if nguon != "G6_analysis_summary.json" and kc.get("trang_thai") == "KHOP":
        # 24/12/2026 (đọc bản nộp): câu kiểm chéo khớp lặp nguyên văn dưới từng nhóm nhỏ và độ nhạy — nêu một lần ở phân
        # tích chính; lượt không khớp vẫn có ô [CẦN] ngay bên dưới
        import pls_sem as PLS  # noqa: PLC0415 — import lười

        ra = [x for x in ra if not x.startswith(PLS.DAU_CAU_KIEM_CHEO)]
    if kc.get("trang_thai") != "KHOP":
        ra.insert(1, f"[CẦN THỐNG KÊ VIÊN — kiểm chéo seminr ↔ cSEM: {_trong_o(kc.get('trang_thai') or 'chưa có')} — "
                     "tìm nguyên nhân trước khi dùng số]  ")
    return ra


def _dong_cum_g6(tt: dict) -> list[str]:
    """Câu số cụm, cỡ cụm lớn nhất, sai số chuẩn và hạn chế khi SAP định quy tắc ít cụm (22/12/2026: quy tắc kích hoạt mà
    bản thảo không nói thì người đọc tưởng sai số chuẩn vẫn theo cụm). Không có quy tắc ⇒ không in."""
    nk = tt.get("quy_tac_cum") or (tt.get("bo_sung") if isinstance(tt.get("bo_sung"), dict) else {}).get("quy_tac_cum")
    if not isinstance(nk, dict):
        return []
    import phan_tich_sap_bo_sung as PSB  # noqa: PLC0415

    # 27/12/2026 (diễn tập): câu nói số cụm của cả mẫu, còn mô hình ca đủ dữ liệu có thể thiếu hẳn vài cụm và lấy bậc tự do
    # theo số cụm còn lại
    bs = tt.get("bo_sung") if isinstance(tt.get("bo_sung"), dict) else {}
    rieng = [f"mô hình trên {_so_g6(m.get('n'))} người đủ dữ liệu có {_so_g6(m['cluster']['so_cum'])} cụm, bậc tự do tính "
             "theo số cụm này" for m in (tt.get("poisson_pr"), bs.get("tuyen_tinh"))
             if isinstance(m, dict) and isinstance(m.get("cluster"), dict)
             and m["cluster"].get("so_cum") not in (None, nk.get("so_cum"))]
    cau = PSB.dong_quy_tac_cum(nk).removesuffix(".") + "".join(f"; riêng {x}" for x in dict.fromkeys(rieng)) + "."
    return ["", f"{cau} {NHAN_DOI_CHIEU_G6}  "]


def _them_cau_cum_g6(khoi: list[str], tt: dict) -> list[str]:
    """Khối riêng của phân tích chưa nói số cụm thì thêm câu đó; đã có thì thôi. 26/12/2026: chỉ nhận ra câu có «sai số
    chuẩn vững» nên khối tương quan (khoảng tin cậy bootstrap theo cụm) in cùng một câu hai lần."""
    return khoi if any(str(k).startswith("Cụm «") for k in khoi) else [*khoi, *_dong_cum_g6(tt)]


# ── 22/12/2026 (diễn tập C1a/BTM tới G7): 19 loại phân tích bổ sung của SAP (`phan_tich_sap_bo_sung.LOAI`) và EFA–CFA có
# số thật ở G6 nhưng bản thảo in «chưa có thông tin» — bộ dựng chỉ biết các mô hình của run_stats_analysis. Mỗi loại một hàm
# dưới đây; bảng `KHOI_BO_SUNG_G7` phải phủ ĐỦ `LOAI` (test khoá), nên loại mới ở G6 mà chưa có khối ở G7 là đỏ ngay.
# Số chép nguyên văn JSON; dấu ⟦…⟧ ngay sau số chỉ nói CÁCH IN, đổi ở `hien_so_g6` sau khi tự kiểm đã chạy.

def _pt_g6(v: Any) -> str:
    """Tỷ lệ 0–1 của G6: chép nguyên văn kèm dấu in phần trăm («0.3896…⟦%⟧» ⇒ «39,0%»)."""
    s = _so_g6(v)
    return f"{s}⟦%⟧" if _la_so(v) else s


def _ci_pt_g6(ci: Any) -> str:
    """KTC của một tỷ lệ, in phần trăm («34,2–43,9%»)."""
    if isinstance(ci, (list, tuple)) and len(ci) == 2 and all(map(_la_so, ci)):
        return f"{_so_g6(ci[0])}⟦p⟧–{_so_g6(ci[1])}⟦%⟧"
    return "[CẦN KẾT QUẢ THẬT — G6 không ghi KTC]"


def _la_so(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _le_g6(v: Any, le: Any = 3) -> str:
    """Số G6 nguyên văn kèm dấu in `le` chữ số lẻ (ước lượng: ba; trung bình, trung vị: hai; số đếm kiểu thực: không)."""
    s = _so_g6(v)
    return f"{s}⟦{le}⟧" if _la_so(v) else s


def _ci_le_g6(ci: Any, le: int = 3, vo_han: bool = False) -> str:
    """KTC của một ước lượng. Đầu mút trống: G6 ghi rõ «vô hạn» (`vo_han` — mẫu lặp có ô trống) ⇒ in «vô hạn»; còn lại
    ⇒ ô [CẦN THỐNG KÊ VIÊN], không im lặng in một đầu."""
    if not (isinstance(ci, (list, tuple)) and len(ci) == 2):
        return "[CẦN KẾT QUẢ THẬT — G6 không ghi KTC]"
    if all(map(_la_so, ci)):
        return f"{_le_g6(ci[0], le)} đến {_le_g6(ci[1], le)}" if min(ci) < 0 else f"{_le_g6(ci[0], le)}–{_le_g6(ci[1], le)}"
    if vo_han and any(map(_la_so, ci)):
        return " đến ".join(_le_g6(x, le) if _la_so(x) else ("vô hạn" if i else "không có cận dưới")
                            for i, x in enumerate(ci))
    return "[CẦN THỐNG KÊ VIÊN — G6 không tính được KTC]"


def _pbs(v: Any) -> str:
    return _p_g6(v) if _la_so(v) else "[CẦN THỐNG KÊ VIÊN — G6 không tính được p]"


def _td_bs(tieu_de: str) -> list[str]:
    return [f"*{tieu_de}* {NHAN_DOI_CHIEU_G6}  ", ""]


def _bang_md(cot: list, hang: list) -> list[str]:
    """Bảng Markdown (rỗng khi không có hàng) + dòng trống."""
    if not hang:
        return []
    return ["| " + " | ".join(cot) + " |", "|" + "---|" * len(cot), *("| " + " | ".join(h) + " |" for h in hang), ""]


def _muc_g6(bien: Any, muc: Any) -> str:
    """Mức của một biến phân loại: «`bien=ma`» — `gan_ten_bien` đổi sang nhãn từ điển SAU tự kiểm; mức đã là chữ («Chưa có
    creatinin dùng được») ⇒ in thẳng."""
    m = _mot_dong(muc, 120)
    return m if re.search(r"[^\W\d_]", m) else f"`{_mot_dong(bien, 80)}={m}`"


def _ghi_chu_bs(*x: Any) -> list[str]:
    """Ghi chú của G6 về một phân tích (cách tính, quy tắc) — chép thành chú thích dưới bảng."""
    ds = [_loi_van(t) for y in x for t in (y if isinstance(y, (list, tuple)) else [y]) if t]
    return [f"*Ghi chú: {'; '.join(ds)}*  ", ""] if ds else []


def _cau_hinh_bs(tt: dict) -> dict:
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    return dt.get("cau_hinh") if isinstance(dt.get("cau_hinh"), dict) else {}


def _don_vi_x_bs(ch: dict) -> str:
    """«mỗi 15 đơn vị `thoigian_cho`» khi đặc tả chuẩn hoá đơn vị phơi nhiễm; không khai ⇒ tên biến."""
    x = f"`{_mot_dong(ch.get('x', '?'), 80)}`"
    return f"mỗi {_so_g6(ch['x_don_vi'])} đơn vị {x}" if _la_so(ch.get("x_don_vi")) else x


def _khoi_bs_bang_cheo(b: dict, tt: dict, gate: str) -> list[str]:
    thieu = f"; bỏ vì thiếu: {_so_g6(b['bo_vi_thieu'])}" if b.get("bo_vi_thieu") else ""
    if b.get("loai") == "mot_chieu":
        return _td_bs(f"Phân bố `{_mot_dong(b.get('bien'), 80)}` (n = {_so_g6(b.get('N'))}{thieu})") + _bang_md(
            ["Mức", "n", "Tỷ lệ", "95% CI"],
            [[_muc_g6(b.get("bien"), m.get("muc")), _so_g6(m.get("n")), _pt_g6(m.get("ty_le")), _ci_pt_g6(m.get("ci_95"))]
             for m in b.get("muc") or []])
    o = {(str(x.get("hang")), str(x.get("cot"))): x for x in b.get("o") or [] if isinstance(x, dict)}
    hang, cot = [str(x) for x in b.get("muc_hang") or []], [str(x) for x in b.get("muc_cot") or []]
    if set(o) != {(h, c) for h in hang for c in cot}:
        return ["[CẦN THỐNG KÊ VIÊN — bảng chéo của G6 thiếu ô so với danh sách mức]  ", ""]
    th, tc = b.get("tong_hang") or {}, b.get("tong_cot") or {}

    def _o(x: dict) -> str:
        return f"{_so_g6(x.get('n'))} ({_pt_g6(x.get('ty_le_tong'))}; {_ci_pt_g6(x.get('ci_95_tong'))})"

    def _tong(x: Any) -> str:
        return _so_g6(x.get("n")) if isinstance(x, dict) else _so_g6(x)

    dong = [[_muc_g6(b.get("hang"), h), *(_o(o[(h, c)]) for c in cot), *([_tong(th[h])] if h in th else [])] for h in hang]
    if tc and all(c in tc for c in cot):
        dong.append(["Tổng", *(_tong(tc[c]) for c in cot), *([_so_g6(b.get("N"))] if th else [])])
    return _td_bs(f"Bảng chéo `{_mot_dong(b.get('hang'), 80)}` (hàng) và `{_mot_dong(b.get('cot'), 80)}` (cột) — n (tỷ lệ "
                  f"trên tổng; 95% CI), n = {_so_g6(b.get('N'))}{thieu}") + _bang_md(
        ["Mức", *(_muc_g6(b.get("cot"), c) for c in cot), *(["Tổng"] if th else [])], dong)


def _khoi_bs_ty_le_khau(b: dict, tt: dict, gate: str) -> list[str]:
    hang = [[_mot_dong(k.get("nhan"), 200), f"{_so_g6(k.get('n'))}/{_so_g6(k.get('N'))}",
             *(["không có người nào ở mẫu số", "—"] if not k.get("N") else ["chỉ báo số người", "—"] if k.get("chi_dem")
               else [_pt_g6(k.get("ty_le")), _ci_pt_g6(k.get("ci_95"))])]
            for k in b.get("khau") or [] if isinstance(k, dict)]
    # 23/12/2026: mẫu số dưới mức SAP định trước ⇒ nói rõ vì sao không có tỷ lệ, hoặc tỷ lệ chỉ được mô tả
    ghi = [f"{_loi_van(k.get('nhan'))}: {_loi_van(k['ly_do_nguong'])}" for k in b.get("khau") or []
           if isinstance(k, dict) and k.get("ly_do_nguong")]
    return (_td_bs("Số người và tỷ lệ từng dòng, 95% CI Wilson")
            + _bang_md(["Nội dung", "n/N", "Tỷ lệ", "95% CI"], hang)
            + ([f"*{'; '.join(ghi)}.* {NHAN_DOI_CHIEU_G6}  ", ""] if ghi else []))


def _khoi_bs_huu_han(b: dict, tt: dict, gate: str) -> list[str]:
    u = b.get("uoc_tinh_N") if isinstance(b.get("uoc_tinh_N"), dict) else None
    # 23/12/2026: N của phép hiệu chỉnh là số người ĐỦ TIÊU CHUẨN ước tính ⇒ không được gọi là «khung mẫu»
    quan_the = (f"ước tính {_le_g6(b.get('N_khung'), 0)} người đủ tiêu chuẩn trong khung mẫu {_le_g6(u.get('N_khung_mau'), 0)} "
                f"người, theo {_so_g6(u.get('so_du_tieu_chuan'))} người đủ tiêu chuẩn trên {_so_g6(u.get('so_mo_duoc'))} "
                "hồ sơ mở được" if u else f"khung mẫu {_le_g6(b.get('N_khung'), 0)} người")
    return [f"Tỷ lệ `{_mot_dong(_cau_hinh_bs(tt).get('bien') or '?', 80)}`: {_so_g6(b.get('k'))}/{_so_g6(b.get('n'))} = "
            f"{_pt_g6(b.get('ty_le'))} (95% CI có hiệu chỉnh quần thể hữu hạn {_ci_pt_g6(b.get('ci_95_fpc'))}; {quan_the}, "
            f"hệ số hiệu chỉnh {_le_g6(b.get('he_so_fpc'))}, cỡ mẫu hiệu dụng "
            f"{_le_g6(b.get('n_hieu_dung'), 1)}); 95% CI không hiệu chỉnh {_ci_pt_g6(b.get('ci_95_khong_fpc'))} "
            f"{NHAN_DOI_CHIEU_G6}  ", ""]


def _hang_hai_nhom(cot: str, a: dict, b: dict) -> list[list[str]]:
    """Các hàng của MỘT đặc điểm so hai nhóm (chỉ mô tả): phân loại ⇒ một hàng mỗi mức n (%), liên tục ⇒ trung vị (khoảng
    tứ phân vị) và trung bình (độ lệch chuẩn); số thiếu của biến có dữ liệu thiếu là một hàng riêng."""
    ra = []
    if isinstance(a.get("muc"), dict) or isinstance(b.get("muc"), dict):
        ma, mb = a.get("muc") or {}, b.get("muc") or {}
        for m in sorted({*ma, *mb}, key=lambda x: (not str(x).lstrip("-").isdigit(), int(x) if str(x).lstrip("-").isdigit()
                                                   else 0, str(x))):
            ra.append([_muc_g6(cot, m), *(f"{_so_g6(x[m].get('n'))} ({_pt_g6(x[m].get('ty_le'))})" if m in x else "không có"
                                          for x in (ma, mb))])
    else:
        def _lt(x: dict) -> str:
            return (f"{_le_g6(x.get('trung_vi'), 2)} ({_le_g6(x.get('p25'), 2)}–{_le_g6(x.get('p75'), 2)}); "
                    f"{_le_g6(x.get('tb'), 2)} ({_le_g6(x.get('dlc'), 2)})") if x.get("n") else "không có dữ liệu"
        ra.append([f"`{cot}`: trung vị (khoảng tứ phân vị); trung bình (độ lệch chuẩn)", _lt(a), _lt(b)])
    if a.get("thieu") or b.get("thieu"):
        ra.append([f"`{cot}`: thiếu dữ liệu", _so_g6(a.get("thieu")), _so_g6(b.get("thieu"))])
    return ra


def _khoi_bs_hai_nhom(b: dict, tt: dict, gate: str) -> list[str]:
    ga, gb = (b.get("nhom") or {}).get("nhom_a") or {}, (b.get("nhom") or {}).get("nhom_b") or {}
    hang = [h for ten, x in (gb.get("bien") or {}).items()
            for h in _hang_hai_nhom(_mot_dong(x.get("cot") or ten, 80), (ga.get("bien") or {}).get(ten) or {}, x)]
    return _td_bs("So sánh đặc điểm hai nhóm") + _bang_md(
        ["Đặc điểm", *(f"{_mot_dong(g.get('nhan'), 120)} (n = {_so_g6(g.get('n'))})" for g in (ga, gb))], hang) \
        + _ghi_chu_bs(b.get("ghi_chu"))


_TEN_DAP_UNG = {"duoc_chon": "Được chọn", "khong_vao_buong_kham": "Không vào buồng khám",
                "khong_du_tieu_chuan": "Không đủ tiêu chuẩn", "khong_gap_duoc": "Không gặp được", "duoc_moi": "Được mời",
                "dong_y": "Đồng ý tham gia", "tu_choi": "Từ chối", "phieu_nhan_lai": "Phiếu nhận lại",
                "phieu_rut": "Phiếu rút theo yêu cầu",
                "phieu_hop_le": "Phiếu hợp lệ", "hoan_thanh_phieu": "Hoàn thành phiếu", "dap_ung_chung": "Đáp ứng chung"}


def _khoi_bs_dap_ung(b: dict, tt: dict, gate: str) -> list[str]:
    ct, ss = b.get("cong_thuc") or {}, _cau_hinh_bs(tt).get("so_sanh") or {}
    ra = _td_bs("Số người theo kết quả tiếp cận") + _bang_md(
        ["Kết quả tiếp cận", "Số người"],
        [[_TEN_DAP_UNG.get(k, _mot_dong(k, 80)), _le_g6(v, 0)] for k, v in (b.get("so_theo_ma_ket_qua") or {}).items()])
    ra += _td_bs("Các tỷ lệ đáp ứng, 95% CI Wilson") + _bang_md(
        ["Tỷ lệ", "Cách tính", "n/N", "Tỷ lệ (%)", "95% CI"],
        [[_TEN_DAP_UNG.get(k, _mot_dong(k, 80)), _mot_dong(ct.get(k) or "—", 160),
          f"{_le_g6(v.get('tu'), 0)}/{_le_g6(v.get('mau'), 0)}", _pt_g6(v.get("ty_le")), _ci_pt_g6(v.get("ci_95"))]
         for k, v in (b.get("ty_le") or {}).items() if isinstance(v, dict)])
    hang = []
    for nhan, v in (b.get("so_sanh_tu_choi_tham_gia") or {}).items():
        cot = _mot_dong((ss.get(nhan) or {}).get("mau") or nhan, 80)
        hang += _hang_hai_nhom(cot, v.get("tham_gia") or {}, v.get("tu_choi") or {})
    if hang:
        ra += _td_bs("Người tham gia so với người từ chối") + _bang_md(["Đặc điểm", "Tham gia", "Từ chối"], hang)
    return ra + _dong_canh_bao_g6(b.get("canh_bao")) + _ghi_chu_bs(b.get("ghi_chu"))


def _khoi_bs_phan_bo_diem(b: dict, tt: dict, gate: str) -> list[str]:
    hang, vuot = [], []
    for ten, v in (b.get("bien") or {}).items():
        t = f"`{_mot_dong(ten, 80)}`"
        if not v.get("n"):
            hang.append([t, _so_g6(v.get("n")), *["không có dữ liệu"] * 5])
            continue
        hang.append([t, f"{_so_g6(v['n'])} ({_so_g6(v.get('thieu'))})", f"{_le_g6(v.get('tb'), 2)} ({_le_g6(v.get('dlc'), 2)})",
                     f"{_le_g6(v.get('trung_vi'), 2)} ({_le_g6(v.get('p25'), 2)}–{_le_g6(v.get('p75'), 2)})",
                     f"{_le_g6(v.get('do_lech'), 2)}; {_le_g6(v.get('do_nhon_thua'), 2)}",
                     f"{_le_g6(v.get('pct_san'), 1)}%", f"{_le_g6(v.get('pct_tran'), 1)}%"])
        if v.get("han_che_do_luong"):
            vuot.append(t)
    ngd = f"ngưỡng định trước {_le_g6(b.get('nguong_san_tran_pct'), 0)}%"
    return _td_bs(f"Phân bố điểm (thang từ {_so_g6(b.get('san'))} đến {_so_g6(b.get('tran'))})") + _bang_md(
        ["Điểm", "n (thiếu)", "Trung bình (độ lệch chuẩn)", "Trung vị (khoảng tứ phân vị)", "Độ lệch; độ nhọn thừa", "Chạm sàn",
         "Chạm trần"], hang) + [
        (f"Hiệu ứng sàn hoặc trần vượt {ngd}: {', '.join(vuot)} — nêu là hạn chế đo lường {NHAN_DOI_CHIEU_G6}  " if vuot else
         f"Không điểm nào có hiệu ứng sàn hoặc trần vượt {ngd} {NHAN_DOI_CHIEU_G6}  "), ""]


def _khoi_bs_tin_cay(b: dict, tt: dict, gate: str) -> list[str]:
    hang, them = [], []
    for ten, v in (b.get("thang") or {}).items():
        t = _mot_dong(ten, 80)
        hang.append([f"Thang {t}", _so_g6(v.get("so_muc")), f"{_so_g6(v.get('n_dung'))} ({_so_g6(v.get('n_loai_vi_thieu'))})",
                     _le_g6(v.get("alpha")), _ci_le_g6(v.get("ci_95_feldt"))])
        om, sp = v.get("omega"), v.get("spearman")
        if isinstance(om, dict):
            lap = (f"; {_so_g6(om['so_lap_dung'])}/{_so_g6(om.get('so_lap'))} lần lặp dùng được"
                   if _la_so(om.get("so_lap_dung")) else "")
            them += [f"Thang {t}: hệ số omega = {_le_g6(om.get('omega'))} (95% CI bootstrap "
                     f"{_ci_le_g6(om.get('ci_95_bootstrap'))}{lap}; n = {_so_g6(om.get('n'))}) {NHAN_DOI_CHIEU_G6}  "]
        if isinstance(sp, dict):
            them += [f"Thang {t}: tương quan Spearman giữa hai câu ρ = {_le_g6(sp.get('rho'))} (95% CI "
                     f"{_ci_le_g6(sp.get('ci_95'))}; n = {_so_g6(sp.get('n'))}) {NHAN_DOI_CHIEU_G6}  "]
        them += [f"*Thang {t}: {_loi_van(c)}*  " for c in v.get("canh_bao") or []]
    return _td_bs("Độ tin cậy nhất quán nội tại — Cronbach alpha, 95% CI Feldt") + _bang_md(
        ["Thang", "Số câu", "n dùng (loại vì thiếu)", "Cronbach alpha", "95% CI"], hang) + ([*them, ""] if them else [])


def _khoi_bs_tuong_quan(b: dict, tt: dict, gate: str) -> list[str]:
    ch, s, r = _cau_hinh_bs(tt), b.get("spearman") or {}, b.get("pearson") or {}
    bs = b.get("bootstrap") if isinstance(b.get("bootstrap"), dict) else None

    def _mot(ten: str, he_so: Any, x: dict) -> str:
        cau = f"{ten} = {_le_g6(he_so)}"
        if bs and bs.get("ly_do_khong_ktc"):
            return cau
        cau += f" (95% CI {_ci_le_g6(x.get('ci_95'))})"
        return cau if bs else f"{cau}, p = {_pbs(x.get('p'))}"

    duoi = ""
    if bs:  # 26/12/2026: KTC theo cụm — cách lấy KTC, số cụm và lý do không có p phải đi cùng con số
        duoi = (f". Không báo khoảng tin cậy: {_mot_dong(bs['ly_do_khong_ktc'], 240)}" if bs.get("ly_do_khong_ktc") else
                f". Khoảng tin cậy bootstrap bách phân vị {_so_g6(bs.get('dung'))} lần, mỗi lần lấy lại "
                + (f"cả cụm ({_so_g6(bs.get('so_cum'))} cụm `{_mot_dong(bs['cum'], 80)}`)" if bs.get("cum") else
                   "từng người")) + "; không báo p vì phép kiểm định coi các người bệnh là độc lập"
    return [f"Tương quan giữa `{_mot_dong(ch.get('x', '?'), 80)}` và `{_mot_dong(ch.get('y', '?'), 80)}` (n = "
            f"{_so_g6(b.get('n'))}): {_mot('Spearman ρ', s.get('rho'), s)}; {_mot('Pearson r', r.get('r'), r)}{duoi} "
            f"{NHAN_DOI_CHIEU_G6}  ", ""]


def _dong_epv_bs(q: Any) -> list[str]:
    """Câu quy tắc số biến cố trên một tham số (EPV) khi SAP định thứ tự giảm tham số: EPV trước/sau và biến nào được thay,
    bỏ — người đọc phải biết mô hình in ra không còn đủ biến của SAP ban đầu."""
    if not isinstance(q, dict) or not q.get("cac_buoc"):
        return []
    dk = _dong_dieu_kien_mo_hinh(q.get("dieu_kien"))
    b = [x for x in q["cac_buoc"] if isinstance(x, dict)]
    viec = []
    for x in b:
        viec += [f"thay `{_mot_dong(c, 80)}` bằng `{_mot_dong(m, 80)}`" for c, m in (x.get("thay") or {}).items()]
        viec += [f"bỏ `{_mot_dong(c, 80)}`" for c in x.get("bo") or []]
    giam = f"; giảm tham số theo thứ tự SAP: {'; '.join(viec)}" if viec else "; giữ đủ tham số của SAP"
    chua = "" if q.get("dat_nguong") else " — vẫn dưới ngưỡng sau mọi bước, đọc kết quả thận trọng"
    if isinstance(t := q.get("tap_nay"), dict):
        # 27/12/2026: SAP chọn mô hình một lần trên toàn mẫu; độ nhạy trên tập hẹp hơn có ít biến cố hơn cho cùng số tham số
        chua += (f"; tính trên người của riêng phân tích này là {_le_g6(t.get('epv'), 1)} "
                 f"({_so_g6(t.get('so_nguoi_nhom_it_hon'))} người ở nhóm ít hơn, {_so_g6(t.get('so_tham_so'))} tham số)"
                 + (", dưới ngưỡng, đọc kết quả thận trọng" if t.get("epv", 0) < q.get("nguong", 0) else ""))
    return [f"Quy tắc số biến cố trên một tham số (ngưỡng {_so_g6(q.get('nguong'))}): ban đầu {_le_g6(b[0].get('epv'), 1)}, "
            f"mô hình dùng {_le_g6(q.get('epv_cuoi'), 1)}{giam}{chua} {NHAN_DOI_CHIEU_G6}  ", "", *dk]


def _dong_dieu_kien_mo_hinh(dk: Any) -> list[str]:
    """Các điều kiện chọn mô hình đứng trước bước EPV (23/12/2026): đủ người, biến thiếu quá nhiều, mức quá ít người, biến
    thêm lại hay bỏ ở phân tích độ nhạy. Mỗi điều kiện một mệnh đề, kèm đúng số đếm đã dùng."""
    if not isinstance(dk, dict) or not dk:
        return []
    ten = lambda ds: ", ".join(f"`{_mot_dong(x, 80)}`" for x in ds)  # noqa: E731
    ve = []
    if a := dk.get("a"):
        ve.append(f"nhóm kết cục ít người hơn có {_so_g6(a.get('so_nguoi_nhom_it_hon'))} người "
                  f"{'trên ca đủ dữ liệu ' if a.get('tren_ca_du') else ''}(mức tối thiểu {_so_g6(a.get('san'))})")
    if b := dk.get("b"):
        ve.append("biến thiếu quá mức SAP cho phép nên không vào mô hình chính: " + "; ".join(
            f"`{_mot_dong(k, 80)}` ({_so_g6(n)}/{_so_g6(b.get('n'))} người thiếu)" for k, n in b["bo"].items())
            if b.get("bo") else "không biến nào thiếu quá mức SAP cho phép")
    muc_c = [("", *kx) for kx in ((dk.get("c") or {}).get("bien") or {}).items()]
    muc_c += [("riêng ở tập người của phân tích này, ", *kx)
              for kx in ((dk.get("tap_hep") or {}).get("bien") or {}).items()]
    for dau, k, x in muc_c:
        ly = _loi_van("; ".join(map(str, x.get("vuong") or [])))
        ve.append(f"{dau}`{_mot_dong(k, 80)}` ({ly}) " + (f"dùng dạng gộp mức {ten([x['thanh']])}" if x.get("thanh")
                                                    else "bị bỏ khỏi mô hình, chỉ báo số người và tỷ lệ"))
    if dk.get("them_lai"):
        ve.append(f"thêm lại {ten(dk['them_lai'])} vào mô hình")
    if dk.get("bo_sau_chon"):
        ve.append(f"bỏ {ten(dk['bo_sau_chon'])} khỏi mô hình đã chọn")
    if dk.get("giu_trong_mo_hinh_gan"):
        ve.append(f"mô hình gán đa trị vẫn giữ {ten(dk['giu_trong_mo_hinh_gan'])}")
    return [f"Điều kiện chọn mô hình định trước: {'; '.join(ve)} {NHAN_DOI_CHIEU_G6}  ", ""] if ve else []


def _dong_moc_do_nhay_g7(moc: Any) -> list[str]:
    """Mốc SAP để nói một độ nhạy làm đổi kết quả, nói MỘT lần ở đầu mục (27/12/2026: từng lặp dưới mỗi phân tích)."""
    moc = moc if isinstance(moc, dict) else {}
    ve = [x for x in (
        f"tỷ lệ chênh từ {_le_g6(moc.get('ty_le'), 0)} điểm phần trăm" if "ty_le" in moc else "",
        f"tỷ số đổi chiều hoặc đổi từ {_le_g6(moc.get('ty_so'), 0)}%" if "ty_so" in moc else "") if x]
    # «57,1% → 62,1% (chênh 4,9 điểm)»: hai số in ra trừ nhau được 5,0, đúng bằng mốc — phải nói số chênh tính từ đâu
    return [*hien_so_g6([f"Mốc định trước để coi một phân tích độ nhạy là làm đổi kết quả: {'; '.join(ve)}. Mức chênh và mức "
                         f"đổi tính trước khi làm tròn để in {NHAN_DOI_CHIEU_G6}  "]), ""] if ve else []


def _dong_so_voi_goc_g7(sv: dict, goc: str) -> list[str]:
    """Độ nhạy so với phân tích gốc theo mốc SAP §9 — số chép nguyên văn từ chỉ mục G6 (`so_voi_goc`); `goc`: cách gọi
    phân tích gốc (`_ten_phan_tich_goc_g7`)."""
    import chay_sap_g6 as CSG  # noqa: PLC0415

    if sv.get("khong_so_duoc") and sv.get("theo_sap"):
        # 27/12/2026: SAP định chỉ báo số người khi mẫu số nhỏ — kết quả đã đủ, không phải việc còn chờ người
        return [f"Không so với {goc} vì {_loi_van(sv['khong_so_duoc'])} {NHAN_DOI_CHIEU_G6}  ", ""]
    if sv.get("khong_so_duoc"):
        return [f"[CẦN THỐNG KÊ VIÊN — chưa so được với {goc}: {_trong_o(sv['khong_so_duoc'])}]  ", ""]
    hang = [h for h in sv.get("hang") or [] if isinstance(h, dict)]
    nhay = [h for h in hang if h.get("nhay")]

    def _mot(h: dict) -> str:
        t = f"`{_mot_dong(h.get('ten'), 120)}`: "
        if h.get("loai") == "ty_le":
            return t + (f"{_le_g6(h.get('goc'), 1)}% → {_le_g6(h.get('do_nhay'), 1)}% (chênh {_le_g6(h.get('chenh'), 1)} "
                        "điểm phần trăm)")
        cs = CSG.so_le_doi_chieu(h)
        return t + (f"{_le_g6(h.get('goc'), cs)} → {_le_g6(h.get('do_nhay'), cs)} (đổi {_le_g6(h.get('chenh'), 1)}%"
                    + (", đổi chiều" if h.get("doi_chieu") else "") + ")")
    ket = (f"kết quả NHẠY với giả định ở: {'; '.join(map(_mot, nhay))}" if nhay else
           f"không qua mốc định trước: {'; '.join(map(_mot, hang[:1]))}" if len(hang) == 1 else
           "không ước lượng nào qua mốc định trước")
    ds = [f"`{_mot_dong(x, 80)}`" for x in CSG.bien_chi_mot_ben(sv)]
    mot_ben = f". Chỉ có ở một trong hai mô hình, không so: {'; '.join(ds)}" if ds else ""
    return [f"So với {goc}, {ket}{mot_ben} {NHAN_DOI_CHIEU_G6}  ", ""]


def _khoi_bs_poisson_chia_nhom(b: dict, tt: dict, gate: str) -> list[str]:
    # 27/12/2026: giá trị nhỏ nhất và lớn nhất là số liệu của một người — bản thảo chỉ in các điểm cắt ở giữa
    cat = ". ".join(f"`{_mot_dong(k, 80)}`: {'; '.join(_le_g6(x, 0 if _la_so(x) and x == int(x) else 3) for x in v[1:-1])}"
                    for k, v in (b.get("diem_cat") or {}).items())
    ch = _cau_hinh_bs(tt)
    tho, dv = not ch.get("covariates"), ch.get("don_vi_phoi_nhiem")
    # 27/12/2026: bảng tuyến tính ghi «Tuổi (năm)» 1,02 mà không nói đó là cho mỗi mười năm
    don_vi = ([f"Đơn vị phơi nhiễm của mô hình tuyến tính: hiệu ứng cho mỗi {_so_g6(dv)} đơn vị «{_mot_dong(ch['group'], 80)}» "
               f"{NHAN_DOI_CHIEU_G6}  ", ""] if dv and dv != 1 and ch.get("group") else [])
    return (_bang_mo_hinh_g6("Biến liên tục chia nhóm theo phân vị (nhóm thấp nhất tham chiếu)", b.get("chia_nhom"), tho)
            + _bang_mo_hinh_g6("Mô hình tuyến tính trên cùng tập ca đầy đủ, để đối chiếu", b.get("tuyen_tinh"), tho)
            + don_vi + ([f"Các điểm cắt chia nhóm theo phân vị (theo đơn vị ghi ở tên biến) — {cat} "
                f"{NHAN_DOI_CHIEU_G6}  ", ""] if cat else [])
            + _dong_epv_bs(b.get("quy_tac_epv")) + _ghi_chu_bs(b.get("ghi_chu")))


def _khoi_bs_vif(b: dict, tt: dict, gate: str) -> list[str]:
    vuot = b.get("vif_tren_5") or []
    ra = _td_bs(f"Hệ số phóng đại phương sai của mô hình (n = {_so_g6(b.get('n'))})") + _bang_md(
        ["Biến", "VIF"], [[f"`{_mot_dong(k, 80)}`", _le_g6(v, 2)] for k, v in (b.get("vif") or {}).items()])
    ra += _bang_md(["Biến phân loại", "GVIF", "GVIF chuẩn hoá theo bậc tự do"],
                   [[f"`{_mot_dong(k, 80)}`", _le_g6(v.get("gvif"), 2), _le_g6(v.get("gvif_chuan_hoa"), 2)]
                    for k, v in (b.get("gvif") or {}).items()])
    return ra + [(f"Biến vượt ngưỡng báo cáo của SAP: {', '.join(f'`{_mot_dong(x, 80)}`' for x in vuot)}" if vuot else
                  "Không biến nào vượt ngưỡng báo cáo của SAP") + f" {NHAN_DOI_CHIEU_G6}  ", "",
                 *_dong_tien_xu_ly_bs(b.get("tien_xu_ly"))]


def _khoi_bs_chan_doan_logistic(b: dict, tt: dict, gate: str) -> list[str]:
    """Quan hệ tuyến tính với logit và hiệu chuẩn nội bộ của mô hình hai mức (26/12/2026) — báo cáo, không đổi mô hình."""
    hang = [[f"`{_mot_dong(x.get('bien'), 80)}`" + (" (cộng 1 trước khi lấy logarit)" if x.get("cong_them") else ""),
             f"không tính được: {_loi_van(x['khong_tinh'])}" if x.get("khong_tinh") else _pbs(x.get("p"))]
            for x in b.get("tuyen_tinh") or []]
    ra = _td_bs(f"Quan hệ tuyến tính với logit của biến liên tục (Box–Tidwell), mô hình có {_so_g6(b.get('so_tham_so'))} tham "
                f"số; n = {_so_g6(b.get('n'))}") + _bang_md(["Biến", "p của thành phần X·ln X"], hang) if hang else []
    h = b.get("hieu_chuan") or {}
    return ra + _td_bs("Hiệu chuẩn trên chính mẫu phân tích, chia nhóm theo xác suất dự báo") + _bang_md(
        ["n", "Xác suất dự báo trung bình", "Tỷ lệ quan sát"],
        [[_so_g6(x.get("n")), _pt_g6(x.get("du_bao")), _pt_g6(x.get("quan_sat"))] for x in h.get("nhom") or []]) + [
        f"So với đường làm trơn, xác suất dự báo lệch trung bình {_pt_g6(h.get('lech_trung_binh'))}, lớn nhất "
        f"{_pt_g6(h.get('lech_lon_nhat'))}. Các phép này chỉ để báo cáo, mô hình giữ nguyên dạng đã định trước "
        f"{NHAN_DOI_CHIEU_G6}  ", ""] + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_ty_le_theo_muc(b: dict, tt: dict, gate: str) -> list[str]:
    return _td_bs(f"Tỷ lệ `{_mot_dong(b.get('ket_cuc'), 80)}` theo từng mức, 95% CI Wilson") + _bang_md(
        ["Mức", "n/N", "Tỷ lệ", "95% CI"],
        [[_muc_g6(k, m.get("muc")), f"{_so_g6(m.get('n'))}/{_so_g6(m.get('N'))}", _pt_g6(m.get("ty_le")),
          _ci_pt_g6(m.get("ci_95"))] for k, ds in (b.get("bien") or {}).items() for m in ds])


def _khoi_bs_dong_thuan(b: dict, tt: dict, gate: str) -> list[str]:
    N, loi, ghi = NHAN_DOI_CHIEU_G6, [], []
    truong, tom = b.get("truong") or {}, b.get("tom_truong") if isinstance(b.get("tom_truong"), dict) else {}
    hang = [[f"`{_mot_dong(k, 80)}`", f"{_so_g6(v.get('dong_thuan'))}/{_so_g6(v.get('n'))}",
             *([_so_g6(v.get("cung_trong"))] if tom else []), _pt_g6(v.get("ty_le")), _ci_pt_g6(v.get("ci_95"))]
            for k, v in sorted(truong.items(), key=lambda x: x[1].get("ty_le") or 0)
            if not tom or (v.get("ty_le") or 0) < 1]
    if tom.get("khop_het"):
        # 27/12/2026: bảng từng in 568 hàng, gần hết giống hệt nhau; các trường khớp ở mọi hồ sơ có cùng tỷ lệ và cùng
        # khoảng tin cậy nên một hàng nói đủ, bảng chỉ còn những trường có lệch
        n = _so_g6(b.get("n_cap"))
        hang.append([f"{_so_g6(tom['khop_het'])} trường khớp ở mọi hồ sơ", f"{n}/{n}", "—",
                     _pt_g6(tom.get("ty_le_khop_het")), _ci_pt_g6(tom.get("ci_95_khop_het"))])
    ra = _td_bs(f"Đồng thuận hai lần trích theo trường ({_so_g6(b.get('n_cap'))} hồ sơ)") + _bang_md(
        ["Trường", "Khớp/tổng", *(["Cùng để trống"] if tom else []), "Tỷ lệ", "95% CI"], hang)
    if tom:
        ghi.append("Hai ô cùng để trống tính là khớp")
        if tom.get("trong_het"):
            ghi.append(f"{_so_g6(tom['trong_het'])} trường cả hai bản để trống ở mọi hồ sơ nên không vào bảng")
        if any(v.get("form_lap") for v in truong.values()):
            ghi.append("trường ghi nhiều lần trong một hồ sơ: khớp khi hai bản có cùng các ngày và cùng giá trị ở mọi lần")
        for k, v in (tom.get("khac_don_vi") or {}).items():
            loi.append(f"`{_mot_dong(k, 80)}`: hai bản ghi khác đơn vị ở {_so_g6(v)} hồ sơ, trị số của các hồ sơ đó so "
                       "nguyên văn, chưa quy về cùng đơn vị")
    hang = []
    for k, v in (b.get("bien_phan_loai") or {}).items():
        t = f"`{_mot_dong(k, 80)}`"
        if v.get("loi"):
            loi.append(f"{_mot_dong(k, 80)}: {v['loi']}")
            continue
        kx = _la_so(v.get("kappa"))
        if v.get("ghi_chu"):
            ghi.append(f"{t}: {_loi_van(v['ghi_chu'])}")
        hang.append([t, _le_g6(v["kappa"]) if kx else "không xác định",
                     _ci_le_g6(v.get("ci_95_kappa_bootstrap")) if kx else "—",
                     *(_pt_g6(v[c]) if _la_so(v.get(c)) else "—" for c in ("dong_thuan_duong", "dong_thuan_am"))])
    ra += _td_bs("Hệ số kappa, 95% CI bootstrap") + _bang_md(
        ["Biến", "Kappa", "95% CI", "Đồng thuận dương", "Đồng thuận âm"], hang) if hang else []
    hang = []
    for k, v in (b.get("bien_dem") or {}).items():
        if v.get("loi"):
            loi.append(f"{_mot_dong(k, 80)}: {v['loi']}")
            continue
        ci = v.get("ci_95_icc")
        co_ci = isinstance(ci, (list, tuple)) and all(map(_la_so, ci))
        hang.append([f"`{_mot_dong(k, 80)}`", _le_g6(v.get("icc_2_1")), _ci_le_g6(ci) if co_ci else
                     "không xác định (hai lần trích trùng nhau)" if v.get("chenh_trung_binh") == 0 else _ci_le_g6(ci),
                     _le_g6(v.get("chenh_trung_binh"), 2), _ci_le_g6(v.get("gioi_han_dong_thuan_95"), 2)])
    ra += _td_bs("Biến số đếm — hệ số tương quan nội lớp (hai chiều ngẫu nhiên, đồng thuận tuyệt đối, đo đơn)") + _bang_md(
        ["Biến", "ICC", "95% CI", "Chênh trung bình", "Giới hạn đồng thuận"], hang) if hang else []
    p = b.get("nhom_phu")
    if isinstance(p, dict):
        ra += [f"{_mot_dong(p.get('nhan'), 200)}: " + "; ".join(
            f"`{_mot_dong(k, 80)}` khớp {_so_g6(v.get('dong_thuan'))}/{_so_g6(v.get('n'))}"
            for k, v in (p.get("bien") or {}).items()) + f" {N}  ", ""]
    return ra + _dong_canh_bao_g6(loi, nhan="G6 không tính được") + _ghi_chu_bs(ghi, b.get("ghi_chu"))


#: tên cỡ hiệu ứng của G6 kể mức bằng mã: «OR (mức 2 so với 1)», «chênh trung bình (mức 2 − 1)», «xác suất trội của mức 2»
_HU_MUC = ((re.compile(r"\(mức (\S+) (so với|−) (\S+)\)"),
            lambda m, f: f"({_muc_g6(f, m[1])} {'trừ' if m[2] == '−' else m[2]} {_muc_g6(f, m[3])})"),
           (re.compile(r"của mức (\S+)(?= \(AUC\))"), lambda m, f: f"của nhóm {_muc_g6(f, m[1])}"))


def _ten_hieu_ung_g7(ten: Any, yeu_to: Any) -> str:
    """Tên cỡ hiệu ứng, mức viết «`yeu_to=ma`» để `gan_ten_bien` đổi sang nhãn: «OR (Nữ so với Nam)»."""
    t = _mot_dong(ten, 100)
    for mau, thay in _HU_MUC:
        t = mau.sub(lambda m, thay=thay: thay(m, yeu_to), t)
    return t


def _khoi_bs_don_bien(b: dict, tt: dict, gate: str) -> list[str]:
    kc, loi, kd, theo, bo_cum = f"`{_mot_dong(b.get('ket_cuc'), 80)}`", [], [], [], []
    thu_tu, nhi_phan = b.get("kieu_ket_cuc") == "thu_tu", b.get("kieu_ket_cuc") == "nhi_phan"
    for f, v in (b.get("yeu_to") or {}).items():
        t = _mot_dong(f, 80)
        if v.get("loi"):
            loi.append(f"{t}: {v['loi']}")
            continue
        hu, p = v.get("hieu_ung") or {}, v.get("kiem_dinh") or {}
        ci = hu.get("ci_95") if hu.get("ci_95") is not None else hu.get("ci_95_bootstrap")
        kd.append([f"`{t}`", _so_g6(v.get("n")), f"{_mot_dong(p.get('ten'), 60)}; {_pbs(p.get('p'))}",
                   f"{_ten_hieu_ung_g7(hu.get('ten'), f)}: {_le_g6(hu.get('uoc_luong'))} ({_ci_le_g6(ci)})"])
        cor = v.get("cor_tho") if isinstance(v.get("cor_tho"), dict) else {}
        if v.get("cor_tho_loai_thieu_ma_cum"):
            bo_cum.append(f"`{t}`: {_so_g6(v['cor_tho_loai_thieu_ma_cum'])}")

        def _cor(x: Any) -> list[str]:
            return ([f"{_le_g6(x.get('uoc_luong'))} ({_ci_le_g6(x.get('ci_95'))})", _pbs(x.get("p"))]
                    if isinstance(x, dict) else ["tham chiếu", "—"])

        tm, hl = v.get("theo_muc") or {}, v.get("hai_long_theo_muc") or {}
        if nhi_phan:
            theo += [[_muc_g6(f, m), f"{_so_g6(x.get('n'))}/{_so_g6(x.get('N'))}", _pt_g6(x.get("ty_le")),
                      _ci_pt_g6(x.get("ci_95"))] for m, x in (v.get("ty_le_theo_muc") or {}).items()]
        elif tm:
            for m, x in tm.items():
                h = hl.get(m)
                theo.append([_muc_g6(f, m), _so_g6(x.get("n")), f"{_le_g6(x.get('trung_vi'), 2)}; {_le_g6(x.get('tb'), 2)}",
                             *([f"{_so_g6(h.get('n'))}/{_so_g6(h.get('N'))} ({_pt_g6(h.get('ty_le'))})" if h else "—",
                                *_cor(cor.get(f"{f}_{m}"))] if thu_tu else [])])
        elif thu_tu and cor:
            dv = v.get("cor_tho_don_vi")
            for k, x in cor.items():
                theo.append([f"`{_mot_dong(k, 80)}`" + (f", mỗi {_so_g6(dv)} đơn vị" if _la_so(dv) else ""),
                             _so_g6(v.get("n")), "—", "—", *_cor(x)])
    ra = _td_bs(f"Liên quan đơn biến với {kc} — kiểm định và cỡ hiệu ứng") + _bang_md(
        ["Yếu tố", "n", "Kiểm định; p", "Cỡ hiệu ứng (95% CI)"], kd)
    if theo:
        cot = (["Mức", "n/N", "Tỷ lệ", "95% CI"] if nhi_phan else
               ["Mức", "n", "Trung vị; trung bình", "Hài lòng n/N", "OR thô (95% CI)", "p"] if thu_tu else
               ["Mức", "n", "Trung vị; trung bình"])
        ra += _td_bs(f"{kc} theo từng mức của yếu tố") + _bang_md(cot, theo)
    ra += _dong_tien_xu_ly_bs({"gop_muc_thua": b.get("gop_muc_thua")})
    if bo_cum:
        ra += [f"Số người thiếu mã cụm không vào mô hình của OR thô — {'; '.join(bo_cum)} {NHAN_DOI_CHIEU_G6}  ", ""]
    return ra + _dong_canh_bao_g6(loi, nhan="G6 không tính được") + _ghi_chu_bs(b.get("ghi_chu"))


def _cot_or_bs(tt: dict) -> str:
    """Tên cột tỷ số chênh: chỉ ghi «hiệu chỉnh» khi cấu hình của phân tích có hiệp biến (26/12/2026: bảng của mô hình
    chỉ có phơi nhiễm từng ghi «OR hiệu chỉnh»)."""
    return "OR hiệu chỉnh" if _cau_hinh_bs(tt).get("covariates") else "OR"


def _hang_ul_bs(ds: dict) -> list[list[str]]:
    """Hàng «tên | OR | 95% CI | p» của các ước lượng {tên: {uoc_luong, ci_95, p}}."""
    return [[f"`{_mot_dong(k, 80)}`", _le_g6(x.get("uoc_luong")), _ci_le_g6(x.get("ci_95")), _pbs(x.get("p"))]
            for k, x in ds.items() if isinstance(x, dict)]


DAU_XU_LY_DINH_TRUOC = "Xử lý định trước: "
#: nhật ký của G6 kể mức bằng mã: «gộp mức 8 (n = 3 < 60, đã gồm mức 7) vào 9», «mức 5 còn n = 46 < 60, quy tắc không nêu…»
_NK_GOP_RE = re.compile(r"gộp mức (\S+) \(n (?:= (\d+) )?< (\d+)(?:, đã gồm mức ([^()]+))?\) vào (\S+)")
_NK_CON_RE = re.compile(r"mức (\S+) còn n = (\d+) < (\d+), quy tắc không nêu mức nhận")


def _cau_gop_muc_g7(bien: Any, nhat_ky: Any) -> str:
    """Nhật ký gộp mức thưa viết thành câu, mỗi mức là «`bien=ma`» để `gan_ten_bien` đổi sang nhãn. 27/12/2026: bản thảo in
    «việc làm: gộp mức 8 (n < 5 < 50) vào 9», người đọc không có bảng mã."""
    dich, con, khac = {}, [], []
    for c in map(str, nhat_ky or []):
        if m := _NK_GOP_RE.fullmatch(c.strip()):
            gom = f", đã gồm {', '.join(_muc_g6(bien, x) for x in m[4].split(', '))}" if m[4] else ""
            so = f"n = {m[2]}{gom}" if m[2] else gom.lstrip(", ")
            dich.setdefault((m[5], m[3]), []).append(_muc_g6(bien, m[1]) + (f" ({so})" if so else ""))
        elif m := _NK_CON_RE.fullmatch(c.strip()):
            con.append(f"{_muc_g6(bien, m[1])} có {m[2]} người, dưới mốc {m[3]}, giữ riêng vì kế hoạch phân tích không nêu "
                       "mức để gộp vào")
        else:
            khac.append(_loi_van(c))
    ve = [f"gộp {' và '.join([', '.join(ds[:-1]), ds[-1]] if len(ds) > 1 else ds)} vào {_muc_g6(bien, d)} vì dưới {n} người"
          for (d, n), ds in dich.items()]
    return f"`{_mot_dong(bien, 80)}`: {', '.join([*ve, *con, *khac])}" if ve or con or khac else ""


def _muc_it_nguoi_g7(bien: Any, bt: dict) -> str:
    """«`nang=1` chỉ có 16 người, dưới mốc 20»: mức làm biến bị bỏ khỏi mô hình; G6 không ghi phân bố ⇒ rỗng."""
    pb, moc = (bt.get("phan_bo") or {}).get(bien) or {}, bt.get("toi_thieu")
    it = [(m, n) for m, n in pb.items() if _la_so(n) and _la_so(moc) and n < moc]
    return " và ".join(f"{_muc_g6(bien, m)} chỉ có {_so_g6(n)} người" for m, n in it) + f", dưới mốc {_so_g6(moc)}" if it else ""


def _dong_tien_xu_ly_bs(t: Any, ket_cuc: Any = None) -> list[str]:
    """Bước tiền xử lý định trước làm ĐỔI mô hình (gộp mức thưa, bỏ biến quá ít ca, loại ca ảnh hưởng) — chép từ nhật ký."""
    if not isinstance(t, dict):
        return []
    nk = (t.get("gop_muc") or {}).get("nhat_ky") or []
    y = [_cau_gop_muc_g7(ket_cuc, nk)] if nk and ket_cuc else [str(c) for c in nk]
    y += [c for k, ds in (t.get("gop_muc_thua") or {}).items() if (c := _cau_gop_muc_g7(k, ds))]
    bt = t.get("bien_thua") or {}
    y += [f"bỏ `{_mot_dong(k, 80)}` vì {_muc_it_nguoi_g7(k, bt) or 'quá ít ca ở một mức'}" for k in bt.get("bo") or []]
    if t.get("loai_vi_ma_z"):
        y.append(f"loại {_so_g6(t['loai_vi_ma_z'])} người có mã không trả lời ở biến điều hoà")
    return [f"{DAU_XU_LY_DINH_TRUOC}{'; '.join(y)} {NHAN_DOI_CHIEU_G6}  ", ""] if y else []


def _khoi_bs_thu_tu(b: dict, tt: dict, gate: str) -> list[str]:
    N, ch, bt = NHAN_DOI_CHIEU_G6, _cau_hinh_bs(tt), b.get("bien_the")
    cot = ["Ước lượng", _cot_or_bs(tt), "95% CI", "p"]
    nen = f"n = {_so_g6(b.get('n'))}, {_so_g6(b.get('so_cum'))} cụm"
    dv = _don_vi_x_bs(ch)
    if bt == "rcs":
        pv = b.get("diem_phan_vi") or {}
        hang = [[f"{_le_g6(pv.get(a), 1)} so với {_le_g6(pv.get('p25'), 1)}", *_hang_ul_bs({"_": b.get(k)})[0][1:]]
                for a, k in (("p50", "or_p50_so_p25"), ("p75", "or_p75_so_p25")) if isinstance(b.get(k), dict)]
        ra = _td_bs(f"Đường cong bậc ba giới hạn cho `{_mot_dong(ch.get('x', '?'), 80)}` — so giữa các phân vị; {nen}") \
            + _bang_md(["Giá trị so sánh", *cot[1:]], hang) + [
            f"Kiểm định phi tuyến: p = {_pbs(b.get('p_phi_tuyen'))}; nút đặt tại "
            f"{', '.join(_le_g6(x, 1) for x in b.get('nut') or [])} {N}  ", ""]
    elif bt == "phan_vi":
        cat = (b.get("tien_xu_ly") or {}).get("diem_cat_phan_vi") or []
        ra = _td_bs(f"`{_mot_dong(ch.get('x', '?'), 80)}` chia bốn nhóm theo tứ phân vị (nhóm thấp nhất tham chiếu); {nen}") \
            + _bang_md(["So sánh", *cot[1:]], [[_mot_dong(k, 80), *_hang_ul_bs({k: x})[0][1:]]
                                               for k, x in (b.get("nhom_phan_vi") or {}).items()])
        if cat:
            ra += [f"Các mốc chia (nhỏ nhất, các tứ phân vị, lớn nhất): {'; '.join(_le_g6(x, 1) for x in cat)} {N}  ", ""]
    elif bt == "trong_cum":
        cum, kd = f"`{_mot_dong(ch.get('cum', '?'), 80)}`", (b.get("tien_xu_ly") or {}).get("trong_cum") or {}
        ra = _td_bs(f"OR của {dv}, tách phần trong cụm và phần giữa các cụm {cum}; {nen}") + _bang_md(
            ["So sánh", *cot[1:]], [[ten, *_hang_ul_bs({"_": b.get(k)})[0][1:]] for ten, k in
                                    (("Người trong cùng một cụm", "x_trong_cum"),
                                     ("Trung bình của cụm này so với cụm khác", "x_giua_cum")) if isinstance(b.get(k), dict)])
        lech = b.get("giua_so_trong") or {}
        ra += [f"Khác nhau giữa hai phần: tỷ số OR = {_le_g6(lech.get('uoc_luong'))} (95% CI {_ci_le_g6(lech.get('ci_95'))}), "
               f"p = {_pbs(lech.get('p'))}; phơi nhiễm thay đổi bên trong {_so_g6(kd.get('so_cum_co_thay_doi'))} trên "
               f"{_so_g6(kd.get('so_cum'))} cụm"
               + (f"; {_so_g6(kd['so_thieu_ma_cum'])} người thiếu mã cụm không vào phép so này"
                  if kd.get("so_thieu_ma_cum") else "") + f" {N}  ", ""]
    elif bt == "tuong_tac":
        z, pv = f"`{_mot_dong(ch.get('z', '?'), 80)}`", b.get("diem_z") or {}
        ra = _td_bs(f"OR của {dv} tại từng giá trị của {z}; {nen}") + _bang_md(
            [f"Giá trị {z}", *cot[1:]], [[_le_g6(pv.get(k), 1), *_hang_ul_bs({k: x})[0][1:]]
                                        for k, x in (b.get("or_x_tai_z") or {}).items()])
        t = b.get("tuong_tac") or {}
        ra += [f"Số hạng tương tác: OR = {_le_g6(t.get('uoc_luong'))} (95% CI {_ci_le_g6(t.get('ci_95'))}), p = "
               f"{_pbs(t.get('p'))} {N}  ", ""]
    elif bt == "anh_huong":
        ra = _td_bs(f"OR của {dv} trước và sau khi bỏ quan sát ảnh hưởng") + _bang_md(
            ["Tập phân tích", "n", *cot[1:]],
            [["Đủ quan sát", _so_g6(b.get("n")), *h[1:]] for h in _hang_ul_bs(b.get("x_day_du") or {})]
            + [[f"Bỏ {_so_g6(b.get('so_bo'))} quan sát ảnh hưởng", _so_g6(b.get("n_sau_bo")), *h[1:]]
               for h in _hang_ul_bs(b.get("x_bo_anh_huong") or {})])
        ra += _ghi_chu_bs(((b.get("tien_xu_ly") or {}).get("anh_huong") or {}).get("quy_tac"))
    else:
        ra = _td_bs(f"Hồi quy thứ tự, ca đủ dữ liệu — OR của {dv}; {nen}") + _bang_md(cot, _hang_ul_bs(b.get("x") or {}))
        tc = (b.get("tham_chieu") or {}).get(ch.get("x")) if ch.get("x_phan_loai") else None
        if tc is not None:  # tỷ số của một yếu tố phân loại vô nghĩa khi không nói so với nhóm nào
            ra += [f"Nhóm tham chiếu của các tỷ số trên: {_muc_g6(ch['x'], tc)} {N}  ", ""]
        mi = b.get("mi")
        if isinstance(mi, dict) and mi.get("so_dong_co_thieu") == 0:  # 26/12/2026: bảng lặp y nguyên bảng ngay trên
            ra += [f"Gán đa trị {_so_g6(mi.get('so_lan_gan'))} lần không đổi gì: không người nào thiếu số ở các biến của "
                   f"mô hình {N}  ", ""]
        elif isinstance(mi, dict):
            ra += _td_bs(f"Gán đa trị {_so_g6(mi.get('so_lan_gan'))} lần — OR của {dv}; n = {_so_g6(mi.get('n'))}, trong đó "
                         f"{_so_g6(mi.get('so_dong_co_thieu'))} người có ô được gán") + _bang_md(cot, _hang_ul_bs(mi.get("x") or {}))
            ra += _dong_cach_gan_g7(mi)
            if mi.get("loai_thieu_ma_cum"):
                ra += [f"Mô hình gán đa trị loại {_so_g6(mi['loai_thieu_ma_cum'])} người thiếu mã cụm {N}  ", ""]
        br = b.get("brant")
        if isinstance(br, dict):
            ra += [f"Kiểm định giả định tỷ lệ odds (Brant, tổng thể): p = {_pbs(br.get('tong_p'))} {N}  ", ""]
    return ra + _dong_tien_xu_ly_bs(b.get("tien_xu_ly"), ch.get("outcome")) + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_ppo(b: dict, tt: dict, gate: str) -> list[str]:
    hang = []
    for k, x in (b.get("theo_nguong") or {}).items():
        ten, _, ng = str(k).partition("@")
        if x.get("khong_uoc_luong"):
            hang.append([f"`{_mot_dong(ten, 80)}`", _mot_dong(ng, 40), "không ước lượng được", _loi_van(x["khong_uoc_luong"])])
            continue
        lap = f" ({_so_g6(x['so_lap_vo_han'])} mẫu lặp có ô trống)" if x.get("so_lap_vo_han") else ""
        hang.append([f"`{_mot_dong(ten, 80)}`", "mọi ngưỡng" if ng == "chung" else _mot_dong(ng, 40), _le_g6(x.get("or")),
                     _ci_le_g6(x.get("ci_95"), vo_han=bool(x.get("so_lap_vo_han"))) + lap])
    vp = ", ".join(f"`{_mot_dong(x, 80)}`" for x in b.get("bien_vi_pham") or [])
    return [f"Kiểm định Brant tổng thể: p = {_pbs(b.get('brant_tong_p'))}; " + (
        f"biến có p dưới ngưỡng {_so_g6(b.get('nguong_brant'))} được cho hệ số riêng theo ngưỡng: {vp}" if vp else
        "không biến nào phải cho hệ số riêng theo ngưỡng") + f" {NHAN_DOI_CHIEU_G6}  ", ""] + _td_bs(
        f"Mô hình tỷ lệ odds từng phần, 95% CI bootstrap theo cụm; n = {_so_g6(b.get('n'))}, {_so_g6(b.get('so_cum'))} cụm "
        f"(phơi nhiễm: {_don_vi_x_bs(_cau_hinh_bs(tt))})") + _bang_md(["Biến", "Ngưỡng", "OR", "95% CI"], hang) \
        + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_hon_hop(b: dict, tt: dict, gate: str) -> list[str]:
    x, ch = b.get("x") or {}, _cau_hinh_bs(tt)
    return _td_bs(f"Hồi quy thứ tự có hệ số chặn ngẫu nhiên theo cụm — OR của {_don_vi_x_bs(ch)}; n = {_so_g6(b.get('n'))}, "
                  f"{_so_g6(b.get('so_cum'))} cụm") + _bang_md(
        ["Ước lượng", _cot_or_bs(tt), "95% CI", "p"], _hang_ul_bs({str(ch.get("x", "?")): x})) + [
        f"Độ lệch chuẩn của hệ số chặn giữa các cụm {_so_g6(b.get('sd_he_so_chan'))}; hệ số tương quan nội cụm trên thang "
        f"tiềm ẩn {_so_g6(b.get('icc_tiem_an'))} {NHAN_DOI_CHIEU_G6}  ", ""] + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) \
        + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_firth(b: dict, tt: dict, gate: str) -> list[str]:
    fi, ml, dung = b.get("firth") or {}, b.get("hop_ly_cuc_dai"), b.get("quy_tac") == "firth"
    hang = []
    if isinstance(ml, dict):
        hang.append(["Hợp lý cực đại, sai số chuẩn theo cụm" + ("" if dung else " (theo quy tắc SAP)"), *_hang_ul_bs({"_": ml})[0][1:]])
    if not fi.get("loi") and fi:
        hang.append(["Firth, 95% CI và p bootstrap theo cụm" + (" (theo quy tắc SAP)" if dung else ""),
                     *_hang_ul_bs({"_": fi})[0][1:]])
    ra = _td_bs(f"Hồi quy logistic theo quy tắc chọn phương pháp của SAP — OR của {_don_vi_x_bs(_cau_hinh_bs(tt))}; n = "
                f"{_so_g6(b.get('n'))}") + _bang_md(["Phương pháp", _cot_or_bs(tt), "95% CI", "p"], hang)
    ra += [f"Quy tắc chọn phương pháp: {_so_g6(b.get('so_bien_co_epv'))} trường hợp trên {_so_g6(b.get('so_tham_so'))} tham số, "
           f"tức {_le_g6(b.get('epv'), 1)} (ngưỡng {_so_g6(b.get('nguong_epv'))}); tách biệt hoàn toàn: "
           f"{'có' if b.get('tach_biet') else 'không'} {NHAN_DOI_CHIEU_G6}  ", ""]
    if b.get("tham_do"):
        ra += ["Số cụm dưới ngưỡng của SAP: kết quả Firth chỉ mang tính thăm dò.  ", ""]
    return ra + _dong_canh_bao_g6(fi.get("loi"), nhan="G6 báo lỗi Firth") + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) \
        + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_trong_so(b: dict, tt: dict, gate: str) -> list[str]:
    q = b.get("quy_tac") or {}

    def _tl(x: dict) -> list[str]:
        return [_pt_g6(x.get("p")), _ci_pt_g6([x.get("thap"), x.get("cao")])]

    chinh = b.get("phan_tich_chinh_muc_tieu_1")
    ra = _td_bs(f"Tỷ lệ hài lòng có và không có trọng số sau phân tầng; n = {_so_g6(b.get('n_phan_tich'))}, "
                f"{_so_g6(b.get('so_cum'))} cụm") + _bang_md(
        ["Cách tính", "Tỷ lệ", "95% CI"],
        [[ten + (" — phân tích chính theo quy tắc SAP" if chinh == k else ""), *_tl(b[f"ty_le_{k}"])]
         for k, ten in (("co_trong_so", "Có trọng số"), ("khong_trong_so", "Không trọng số"))
         if isinstance(b.get(f"ty_le_{k}"), dict)])
    ra += [f"Độ lệch tương đối lớn nhất của tỷ trọng một tầng trong mẫu so với quần thể: {_pt_g6(q.get('lech_lon_nhat'))} (ngưỡng "
           f"{_pt_g6(q.get('nguong_lech'))}) — {'kích hoạt' if q.get('kich_hoat') else 'không kích hoạt'} trọng số "
           f"{NHAN_DOI_CHIEU_G6}  ", ""]
    s = b.get("svyolr")
    if isinstance(s, dict):
        ra += _td_bs(f"Hồi quy thứ tự có trọng số khảo sát — OR của {_don_vi_x_bs(_cau_hinh_bs(tt))}") + _bang_md(
            ["Ước lượng", _cot_or_bs(tt), "95% CI", "p"], _hang_ul_bs({str(_cau_hinh_bs(tt).get("x", "?")): s}))
    g = b.get("gioi_han_bo_ve")
    if isinstance(g, dict):
        if g.get("trang_thai") == "da_tinh":
            ra += [f"Giới hạn khi tính cả người bỏ về (tỷ lệ bỏ về {_pt_g6(g.get('f'))}): từ {_pt_g6(g.get('thap'))} nếu mọi "
                   f"người bỏ về không hài lòng tới {_pt_g6(g.get('cao'))} nếu mọi người bỏ về hài lòng {NHAN_DOI_CHIEU_G6}  ", ""]
        else:
            ra += [f"[CẦN THỐNG KÊ VIÊN — G6 chưa tính được giới hạn người bỏ về: {_trong_o(g.get('ly_do') or g.get('trang_thai'))}]  ", ""]
    c = b.get("so_sanh_thoi_gian_cho")
    if isinstance(c, dict):
        ra += _td_bs("Thời gian chờ của người được khám và người bỏ về") + _bang_md(
            ["Nhóm", "n", "Trung vị (khoảng tứ phân vị)"],
            [[ten, _so_g6(c[k].get("n")), f"{_le_g6(c[k].get('trung_vi'), 1)} ({_le_g6(c[k].get('p25'), 1)}–{_le_g6(c[k].get('p75'), 1)})"]
             for k, ten in (("duoc_kham", "Được khám"), ("bo_ve", "Bỏ về")) if isinstance(c.get(k), dict)]) \
            + _ghi_chu_bs(c.get("ghi_chu"))
    return ra + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) + _dong_canh_bao_g6(b.get("canh_bao"))


def _khoi_bs_trung_gian(b: dict, tt: dict, gate: str) -> list[str]:
    u, ch = b.get("uoc_luong") or {}, _cau_hinh_bs(tt)
    ten = {"acme": "Tác động gián tiếp qua biến trung gian", "ade": "Tác động trực tiếp", "tong": "Tác động chung"}

    def _ul(x: Any) -> list[str]:
        x = x if isinstance(x, dict) else {}
        ci = x.get("ci_95")
        return [_le_g6(x.get("uoc_luong"), 4), _ci_le_g6(ci, 4)]

    ra = _td_bs(f"Phân tích trung gian thăm dò — {_mot_dong(b.get('thang'), 160)}, {_don_vi_x_bs(ch)}, biến trung gian "
                f"`{_mot_dong(ch.get('m', '?'), 80)}`; n = {_so_g6(b.get('n'))}") + _bang_md(
        ["Tác động", "Chênh lệch", "95% CI"], [[ten[k], *_ul(u.get(k))] for k in ten if isinstance(u.get(k), dict)])
    a, d, r = (u.get(k) or {} for k in ("acme", "ade", "ty_le_trung_gian"))
    if _la_so(a.get("uoc_luong")) and _la_so(d.get("uoc_luong")):
        if a["uoc_luong"] * d["uoc_luong"] < 0:
            # tỷ lệ trung gian = gián tiếp/chung chỉ có nghĩa khi hai thành phần cùng chiều; trái chiều ⇒ vượt một hoặc âm
            ra += ["Tác động gián tiếp và trực tiếp ngược chiều nhau nên không báo tỷ lệ trung gian (phân số không diễn giải "
                   "được khi hai thành phần trái dấu).  ", ""]
        elif _la_so(r.get("uoc_luong")):
            ra += [f"Tỷ lệ trung gian {_pt_g6(r.get('uoc_luong'))} (95% CI {_ci_pt_g6(r.get('ci_95'))}) {NHAN_DOI_CHIEU_G6}  ", ""]
    dn = b.get("do_nhay") or {}
    ra += _td_bs("Độ nhạy: tác động gián tiếp khi giả định một phần liên hệ trung gian – kết cục là do yếu tố nhiễu không đo "
                 "được") + _bang_md(["Phần liên hệ bị nhiễu", "Tác động gián tiếp", "95% CI"],
                                   [[_mot_dong(k, 20), *_ul((v or {}).get("acme"))] for k, v in dn.items()]) if dn else []
    return ra + _dong_tien_xu_ly_bs(b.get("tien_xu_ly")) + _dong_canh_bao_g6(b.get("canh_bao")) + _ghi_chu_bs(b.get("ghi_chu"))


#: loại phân tích bổ sung của G6 → hàm dựng khối bản thảo. PHẢI phủ đủ `phan_tich_sap_bo_sung.LOAI` (test khoá hai chiều).
KHOI_BO_SUNG_G7: dict[str, Callable[[dict, dict, str], list[str]]] = {
    "bang_cheo": _khoi_bs_bang_cheo, "ty_le_khau": _khoi_bs_ty_le_khau, "ty_le_huu_han": _khoi_bs_huu_han,
    "so_sanh_hai_nhom": _khoi_bs_hai_nhom, "dap_ung": _khoi_bs_dap_ung, "phan_bo_diem": _khoi_bs_phan_bo_diem,
    "tin_cay": _khoi_bs_tin_cay, "tuong_quan": _khoi_bs_tuong_quan, "poisson_chia_nhom": _khoi_bs_poisson_chia_nhom,
    "vif": _khoi_bs_vif, "ty_le_theo_muc": _khoi_bs_ty_le_theo_muc, "dong_thuan": _khoi_bs_dong_thuan,
    "chan_doan_logistic": _khoi_bs_chan_doan_logistic,
    "don_bien": _khoi_bs_don_bien, "thu_tu": _khoi_bs_thu_tu, "ppo": _khoi_bs_ppo, "hon_hop": _khoi_bs_hon_hop,
    "firth": _khoi_bs_firth, "trong_so": _khoi_bs_trong_so, "trung_gian": _khoi_bs_trung_gian}


def _khoi_bo_sung_g6(tt: dict, nguon: str, gate: str) -> list[str]:
    """Khối kết quả của một phân tích bổ sung SAP (`loai_bo_sung`). Loại lạ, thiếu `bo_sung` hoặc hàm dựng không ra dòng
    nào ⇒ ô [CẦN THỐNG KÊ VIÊN] — không bao giờ im lặng."""
    loai, b = str(tt.get("loai_bo_sung")), tt.get("bo_sung")
    fn = KHOI_BO_SUNG_G7.get(loai)
    khoi = fn(b, tt, gate) if fn and isinstance(b, dict) and b else []
    if not any(str(x).strip() for x in khoi):
        return [f"[CẦN THỐNG KÊ VIÊN — {nguon} có kết quả loại «{_trong_o(loai, 40)}» mà bản thảo chưa dựng được — chép từ "
                f"`{gate}_ket_qua.md`]  "]
    return khoi


_TEN_CHI_SO_CFA = (("cfi", "CFI"), ("tli", "TLI"), ("rmsea", "RMSEA"), ("srmr", "SRMR"))
_TEN_PHAN_LOAI_CFA = {"tot": "phù hợp tốt", "chap_nhan_duoc": "chấp nhận được", "khong_dat": "không đạt",
                      "khong_du_chi_so": "không đủ chỉ số để xếp", "khong_phan_loai_khong_hoi_tu": "không xếp",
                      "khong_phan_loai_nghiem_khong_hop_le": "không xếp"}


def _khoi_efa_cfa_g6(tt: dict, gate: str) -> list[str]:
    """Giá trị cấu trúc theo SAP: EFA nửa mẫu thứ nhất (số nhân tố theo phân tích song song, hệ số tải, phương sai) và CFA nửa
    thứ hai (chỉ số phù hợp có hiệu chỉnh, hệ số tải chuẩn hoá, tương quan giữa nhân tố, xếp loại theo ngưỡng định trước)."""
    nt = tt.get("nhan_to") if isinstance(tt.get("nhan_to"), dict) else {}
    N = NHAN_DOI_CHIEU_G6
    ra = _dong_canh_bao_g6([f"{k}: {v}" for k, v in (nt.get("loi") or {}).items()] if isinstance(nt.get("loi"), dict)
                           else nt.get("loi"), nhan="G6 báo lỗi phân tích nhân tố")
    e, c = nt.get("efa") or {}, nt.get("cfa") or {}
    ss, fa = e.get("song_song") or {}, e.get("fa") or {}
    if fa.get("tai"):
        ten = list((fa["tai"][0].get("gia_tri") or {}))
        nhan = {k: f"Nhân tố thứ {chu}" for k, chu in zip(ten, ("nhất", "hai", "ba", "tư", "năm", "sáu", "bảy", "tám"))}
        ra += _td_bs(f"Phân tích nhân tố khám phá, nửa mẫu thứ nhất (n = {_so_g6(e.get('n'))}) — {_so_g6(fa.get('so_nhan_to'))} "
                     f"nhân tố theo phân tích song song, phép xoay {_mot_dong(fa.get('xoay'), 40)}; hệ số tải") + _bang_md(
            ["Câu", *(nhan.get(k, k) for k in ten)],
            [[f"`{_mot_dong(x.get('ten'), 60)}`", *(_le_g6((x.get("gia_tri") or {}).get(k), 2) for k in ten)] for x in fa["tai"]])
        ps = {str(x.get("ten")): x.get("gia_tri") or {} for x in fa.get("phuong_sai") or [] if isinstance(x, dict)}
        if ps.get("Proportion Var"):
            ra += ["Tỷ lệ phương sai giải thích: " + "; ".join(
                f"{nhan.get(k, k).lower()} {_pt_g6(ps['Proportion Var'].get(k))}" for k in ten) + (
                f"; cộng dồn {_pt_g6(ps['Cumulative Var'].get(ten[-1]))}" if ps.get("Cumulative Var") else "") + f" {N}  ", ""]
        if _la_so(ss.get("so_nhan_to_pv95")) and ss.get("so_nhan_to_pv95") != fa.get("so_nhan_to"):
            ra += [f"Theo tiêu chí phân vị cao của phân tích song song số nhân tố là {_so_g6(ss['so_nhan_to_pv95'])} {N}  ", ""]
    elif e:
        ra += ["[CẦN THỐNG KÊ VIÊN — G6 không ra hệ số tải của phân tích nhân tố khám phá]  ", ""]
    cs = c.get("chi_so") or {}
    if cs:
        if c.get("hoi_tu") is False or c.get("nghiem_hop_le") is False:
            ra += ["[CẦN THỐNG KÊ VIÊN — mô hình khẳng định không hội tụ hoặc nghiệm không hợp lệ, không dùng các chỉ số dưới]  ", ""]
        hang = []
        for duoi, ten in (("scaled", "Hiệu chỉnh trung bình và phương sai"), ("robust", "Vững"), ("", "Chưa hiệu chỉnh")):
            o = [_le_g6(cs.get(f"{k}.{duoi}" if duoi else k)) if _la_so(cs.get(f"{k}.{duoi}" if duoi else k)) else "—"
                 for k, _t in _TEN_CHI_SO_CFA]
            if any(x != "—" for x in o):
                pl = (nt.get("phan_loai_theo_nguong_dinh_truoc") or {}).get(duoi or "thuong")
                hang.append([ten, *o, _TEN_PHAN_LOAI_CFA.get(str(pl), _mot_dong(pl or "—", 60))])
        k2 = "chisq.scaled" if _la_so(cs.get("chisq.scaled")) else "chisq"
        ra += _td_bs(f"Phân tích nhân tố khẳng định, nửa mẫu thứ hai (n = {_so_g6(c.get('n'))}) — chỉ số phù hợp") + _bang_md(
            ["Bộ chỉ số", *(t for _k, t in _TEN_CHI_SO_CFA), "Xếp theo ngưỡng định trước"], hang)
        if _la_so(cs.get(k2)):
            hau = k2[5:]
            ra += [f"Kiểm định khi bình phương: {_le_g6(cs[k2], 1)}, bậc tự do {_so_g6(cs.get('df' + hau))}, p = "
                   f"{_pbs(cs.get('pvalue' + hau))} {N}  ", ""]
        ra += _td_bs("Hệ số tải chuẩn hoá của mô hình khẳng định") + _bang_md(
            ["Nhân tố", "Câu", "Hệ số tải", "95% CI"],
            [[_mot_dong(x.get("lhs"), 40), f"`{_mot_dong(x.get('rhs'), 60)}`", _le_g6(x.get("est.std"), 2),
              _ci_le_g6([x.get("ci.lower"), x.get("ci.upper")], 2)] for x in c.get("tai_chuan_hoa") or []])
        tq = c.get("tuong_quan_nhan_to") or []
        if tq:
            ra += _td_bs("Tương quan giữa các nhân tố của mô hình khẳng định") + _bang_md(
                ["Cặp nhân tố", "Tương quan", "95% CI"],
                [[f"{_mot_dong(x.get('lhs'), 40)} – {_mot_dong(x.get('rhs'), 40)}", _le_g6(x.get("est.std"), 2),
                  _ci_le_g6([x.get("ci.lower"), x.get("ci.upper")], 2)] for x in tq])
    cb = [f"{x.get('khoi')}: {x.get('thong_diep')}" if isinstance(x, dict) else x for x in nt.get("canh_bao_r") or []]
    return ra + _dong_canh_bao_g6(cb, nhan="phần mềm R cảnh báo") + _ghi_chu_bs(tt.get("canh_bao"))


def _khoi_uoc_luong_g6(tt: dict, nguon: str, tien_to: str = "G6", chinh: Optional[str] = None,
                       nhan: tuple = NHAN_UOC_LUONG_CHINH, vai_phu: bool = False) -> list[str]:
    """Các khối ƯỚC LƯỢNG của MỘT tóm tắt G6 (kết cục chính/tỷ lệ/thứ tự/sống còn/KM/đa biến) — dùng cho §3 kết
    cục chính và (15/11/2026, giả lập lần 3) cho từng kết cục PHỤ do chay_sap_g6 chạy. Chỉ CHÉP số (`_so_g6`).

    `chinh` (23/11/2026, `_phan_tich_chinh_g6`): ước lượng nào là PHÂN TÍCH CHÍNH theo SAP/đặc tả G6 — khối đó mang nhãn
    «phân tích chính theo SAP»; None ⇒ như cũ (không gắn nhãn). `nhan` = (nhãn ước lượng chính, nhãn mô hình còn
    lại) — §5 dùng `NHAN_UOC_LUONG_DO_NHAY` để khối của một phân tích độ nhạy không tự xưng «phân tích chính».

    `vai_phu` (24/12/2026): khối của phân tích phụ, phân nhóm hay độ nhạy — vai đã rõ theo SAP, nên số giả định quan
    sát độc lập chỉ được GHI là đối chiếu, không hỏi lại thống kê viên (bài theo cụm từng mang ô hỏi đó ở từng phân
    nhóm, dọn thành «chưa có thông tin» và làm G7 chặn)."""
    if tt.get("loai_bo_sung"):  # 22/12/2026: phân tích bổ sung của SAP mang số ở `bo_sung`, không phải các khoá dưới
        return _khoi_bo_sung_g6(tt, nguon, tien_to) + _dong_cum_g6(tt)
    if isinstance(tt.get("nhan_to"), dict):
        return _khoi_efa_cfa_g6(tt, tien_to)
    hoa = f"{CTB.hoa_dau(nhan[0])} — "
    N = NHAN_DOI_CHIEU_G6
    s3: list[str] = []
    pp_cum = isinstance(tt.get("poisson_pr"), dict) and tt["poisson_pr"].get("cov_type") == "cluster"
    mh = tt.get("mo_hinh_chinh")
    if isinstance(mh, dict) and mh.get("da_chay") is False:
        s3.append(f"[CẦN THỐNG KÊ VIÊN — G6: mô hình chính CHƯA chạy ({_trong_o(mh.get('ly_do'))})]  ")
    dvi_ap = tt.get("don_vi_phoi_nhiem_ap") if isinstance(tt.get("don_vi_phoi_nhiem_ap"), dict) else {}
    if dvi_ap.get("dien_giai"):
        # 23/11/2026: phơi nhiễm liên tục chuẩn hoá theo đơn vị đặc tả (vd mỗi 1 SD) — bảng mô hình bên dưới đọc theo
        # đơn vị này; thiếu dòng này hệ số PR không diễn giải được
        s3 += [f"Đơn vị phơi nhiễm (G6): {_mot_dong(dvi_ap['dien_giai'])} {N}  ", ""]
    # 27/12/2026: phân tích phụ, độ nhạy đã có mô hình thì câu «không so sánh thô hai nhóm, xem mô hình» không thêm điều gì
    bo_tho = vai_phu and isinstance(tt.get("primary_outcome"), dict) and tt["primary_outcome"].get("skipped") and any(
        isinstance(tt.get(k), dict) for k in ("poisson_pr", "multivariate", "ordinal", "survival", "multiple_imputation"))
    if isinstance(tt.get("primary_outcome"), dict) and not bo_tho:
        s3 += _khoi_ket_cuc_chinh_g6(tt["primary_outcome"],
                                     mo_hinh_cum_chinh=pp_cum and (vai_phu or chinh == "poisson_pr"),
                                     rd_chinh=chinh == "rd", vai_phu=vai_phu,
                                     nhan_chinh=NHAN_UOC_LUONG_PHU[0] if vai_phu and nhan is NHAN_UOC_LUONG_CHINH
                                     else nhan[0])
    # 22/11/2026 (CONSORT 2025 mục 26, STROBE 16a): PR/RR hiệu chỉnh của hồi quy Poisson sai số robust là ƯỚC LƯỢNG
    # CHÍNH theo SAP của thử nghiệm/thuần tập/cắt ngang phân tích — tóm tắt G6 có khối `poisson_pr` nhưng bản thảo
    # trước đây chỉ in ước lượng thô (RR hiệu chỉnh chỉ nằm ở chú thích hình).
    if isinstance(tt.get("poisson_pr"), dict):
        if s3:
            s3.append("")
        s3 += _khoi_poisson_g6(tt, tien_to, hoa if chinh == "poisson_pr" else "")
    s3 += _dong_cum_g6(tt)
    hi = tt.get("hypothesis_interpretation")
    if isinstance(hi, dict) and hi.get("note"):
        # SỬA 15/11/2026 (thẩm định PR #261): bản trước chép ghi chú vào THÂN BÀI qua _mot_dong(…, 400) — ô người-thật
        # của G6 bị đổi «[» → «(» và phần caveat TOST bị cắt giữa câu; gỡ nhãn đối chiếu xong thì mệnh đề «… ĐẠT
        # non-inferiority» ở lại bản thảo mà G7-AUTO-05/G8-AUTO-04 không thấy ô nào (xanh giả). Nay: cả ghi chú nằm
        # NGUYÊN VĂN trong MỘT ô [CẦN THỐNG KÊ VIÊN …] — chiều diễn giải và kết luận NI/equivalence là quyết định của
        # người thật, ô này chỉ hết khi người thật viết lại đoạn đó.
        loai = _trong_o(hi.get("hypothesis_type") or "non_inferiority/equivalence", 60)
        s3.append(f"[CẦN THỐNG KÊ VIÊN — diễn giải {loai} của G6 (chép nguyên văn, CHƯA phải kết luận; chiều diễn giải "
                  f"và kết luận do người thật viết lại): {_nguyen_van_trong_o(hi['note'])}]  ")
    if s3:
        s3.append("")
    for ty in (tt.get("ty_le") if isinstance(tt.get("ty_le"), list) else []):
        if not isinstance(ty, dict):
            continue
        if ty.get("error"):
            s3 += [f"Tỷ lệ `{_mot_dong(ty.get('cot', '?'))}`: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: "
                   f"{_trong_o(ty['error'])}]  ", ""]
            continue
        if ty.get("chi_dem"):
            s3.append(f"Số người {_mot_dong(ty.get('dinh_nghia') or ty.get('cot'))}: {_so_g6(ty.get('so_su_kien'))}/"
                      f"{_so_g6(ty.get('n'))} ({_loi_van(ty.get('ly_do_nguong'))}) {N}  ")
            continue
        ci = ty.get("CI_95") if ty.get("CI_95") is not None else ty.get("CI_95_wilson_doc_lap")
        s3.append(f"Tỷ lệ {_mot_dong(ty.get('dinh_nghia') or ty.get('cot'))}: {_so_g6(ty.get('so_su_kien'))}/"
                  f"{_so_g6(ty.get('n'))} = {_pt_g6(ty.get('ty_le'))} (95% CI {_ci_pt_g6(ci)}; "
                  f"{_mot_dong(ty.get('phuong_phap') or 'phương pháp: xem G6')}"
                  + (f"; {_loi_van(ty.get('ly_do_nguong'))}" if ty.get("chi_mo_ta") else "") + f") {N}  ")
        s3 += _dong_canh_bao_g6(ty.get("canh_bao"))
    if vai_phu and (mo_ta := _dong_mo_ta_bien_g6(tt)):
        s3 += ["", *mo_ta]
    if isinstance(tt.get("ordinal"), dict):
        s3 += _bang_mo_hinh_g6(f"Hồi quy thứ tự (G6, `{tien_to}_table4_ordinal.txt`)", tt["ordinal"],
                               _khong_hiep_bien_g6(tt))
        dvi = (tt["ordinal"].get("don_vi_phoi_nhiem") or {}) if isinstance(tt["ordinal"].get("don_vi_phoi_nhiem"),
                                                                             dict) else {}
        if dvi.get("dien_giai"):
            s3 += [f"Đơn vị phơi nhiễm (G6): {_mot_dong(dvi['dien_giai'])} {N}  ", ""]
        br = tt["ordinal"].get("brant") if isinstance(tt["ordinal"].get("brant"), dict) else {}
        if cau_br := _dong_brant_g7(br, tt["ordinal"].get("or_tung_nguong"), N):
            s3 += cau_br
        elif cb_br := _dong_canh_bao_g6(br.get("canh_bao"), nhan="G6 cảnh báo kiểm định Brant (giả định tỷ lệ odds của "
                                                                 "bảng trên; số Brant không chép vào nháp)"):
            s3 += cb_br + [""]
        s3 += _khoi_po_tung_phan_g7(tt["ordinal"].get("po_tung_phan"), N)
        s3 += _khoi_or_tung_nguong_g7(tt["ordinal"].get("or_tung_nguong"), N)
    s3 += _khoi_cox_g6(tt.get("survival"), nhan[0] if chinh == "cox" else "", tt=tt)
    if chinh == "cox" and nhan[0] == NHAN_UOC_LUONG_CHINH[0]:
        s3 += _dong_nguy_co_ty_le_g7(tt.get("survival"))
    s3 += _khoi_kaplan_meier_g6(tt.get("kaplan_meier"), tien_to)
    if isinstance(tt.get("multivariate"), dict):
        s3 += _bang_da_bien_g6(tt, tien_to, hoa if chinh == "multivariate" else "")
    s3 += _bang_bien_co_hiem_g6(tt.get("bien_co_hiem"), tien_to)
    s3 += _khoi_dac_thu_g6(tt.get("loai_dac_thu"), tt.get("dac_thu"), nguon, chinh=chinh, nhan=nhan, tom=tt)
    if isinstance(tt.get("pls_sem"), dict):
        s3 += _khoi_pls_sem_g6(tt, nguon, nhan[0] if chinh == "pls_sem" else None)
    if not any(k in tt for k in _KHOA_UOC_LUONG_G6):
        s3 = [f"[CẦN KẾT QUẢ THẬT — tóm tắt G6 ({nguon}) chỉ ghi N phân tích; ước lượng nằm ở bảng đầu ra của "
              "lượt phân tích (đường R: 06_phan_tich_R/output/) — chép số từ đó]  "]
    return s3


def _hiep_bien_goc_g7(ten: Any, tt: Any) -> list[str]:
    """Tên cột hiệp biến như SAP khai: cột chỉ báo `gioi_2` của biến phân loại trở về `gioi`, mỗi biến một lần. Bài
    từng viết «hiệu chỉnh theo các hiệp biến tuổi (năm), giới: Nữ»."""
    dt = tt.get("dac_ta_phan_tich") if isinstance(tt, dict) else None
    pl = dt.get("hiep_bien_phan_loai") if isinstance(dt, dict) else None
    goc = {str(c): str(b) for b, v in (pl or {}).items() if isinstance(v, dict) for c in v.get("ten") or []} \
        if isinstance(pl, dict) else {}
    return list(dict.fromkeys(goc.get(str(x), str(x)) for x in ten or []))


def _khoi_cox_g6(sv: Any, vai_chinh: str = "", xu_ly_ph: bool = True, tt: Any = None) -> list[str]:
    """HR thô và hiệu chỉnh của khối `survival` (ca đầy đủ), cách tính, cảnh báo EPV và cách xử lý nguy cơ không tỷ lệ.
    `vai_chinh`: nhãn gắn cho HR chính khi Cox ca đầy đủ là ước lượng của lượt. `tt`: cả tóm tắt, để nêu tên hai nhóm
    được so (27/12/2026: «HR = 0,76» không nói nhóm nào so với nhóm nào)."""
    if not isinstance(sv, dict):
        return []
    s3, N, cap = [], NHAN_DOI_CHIEU_G6, _cap_hai_nhom_g7(tt)
    so_voi = f" (nhóm `{cap[0]}` so với nhóm `{cap[1]}`)" if cap else ""
    if sv.get("error"):
        s3.append(f"Sống còn: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(sv['error'])}]  ")
    for khoa, ten in (("crude", "Cox thô"), ("adjusted", "Cox hiệu chỉnh")):
        c = sv.get(khoa)
        if not isinstance(c, dict):
            loi = sv.get(khoa + "_error")
            if loi:
                s3.append(f"{ten}: [CẦN THỐNG KÊ VIÊN — G6 báo lỗi: {_trong_o(loi)}]  ")
            continue
        if c.get("khong_hoi_tu") or ("HR" not in c and not c.get("cap")):
            s3.append(f"{ten}: [CẦN THỐNG KÊ VIÊN — G6 gắn cờ không hội tụ, không dùng số này]  ")
            continue
        # 22/11/2026 (giả lập thuần tập sống còn): «Cox hiệu chỉnh (hiệp biến: …)» là nhãn cụt, không nói rõ ước
        # lượng đã hiệu chỉnh THEO những biến nào (STROBE 2007 16a — K18 báo thiếu «biến được hiệu chỉnh»).
        hb = (f" theo các hiệp biến {_ds_bien(_hiep_bien_goc_g7(sv.get('adjusted_covariates'), tt))}"
              if khoa == "adjusted" and sv.get("adjusted_covariates") else "")
        khoa_chinh = "adjusted" if isinstance(sv.get("adjusted"), dict) else "crude"
        vai = f" — {vai_chinh}" if vai_chinh and khoa == khoa_chinh else ""
        if c.get("cap"):  # 23/12/2026: mô hình Cox chung nhiều nhóm — HR từng cặp
            s3 += [f"{ten}{hb}{vai}: HR nhóm {_mot_dong(x.get('nhom'))} so với nhóm {_mot_dong(x.get('chuan'))} = "
                   f"{_so_g6(x.get('HR'))} (95% CI {_ci_g6(x.get('CI_95'))}), p = {_p_g6(x.get('p'))} {N}  "
                   for x in c["cap"]]
            w = c.get("wald_chung") or {}
            s3.append(f"{ten}: kiểm định chung mọi nhóm (Wald) χ² = {_so_g6(w.get('chi2'))}, df = "
                      f"{_so_g6(w.get('bac_tu_do'))}, p = {_p_g6(w.get('p'))} {N}  ")
            continue
        s3.append(f"{ten}{hb}{so_voi}{vai}: HR = {_so_g6(c['HR'])} (95% CI {_ci_g6(c.get('CI_95'))}), p = "
                  f"{_p_g6(c.get('p'))} {N}  ")
    if sv.get("cach_tinh"):  # chỉ có khi SAP định trước cách khác mặc định
        s3.append(f"Cách tính (SAP định trước): {_mot_dong(sv['cach_tinh'])}  ")
    s3 += _dong_cum_cox_g7(sv.get("cum")) + _dong_canh_bao_g6(sv.get("canh_bao_cum"), nhan="G6 cảnh báo số cụm")
    s3 += _dong_canh_bao_g6(sv.get("epv_warning"), nhan="G6 cảnh báo EPV của mô hình Cox ở trên")
    if xu_ly_ph:
        s3 += _khoi_xu_ly_ph_g7(sv.get("xu_ly_ph"), N, sv.get("time_col"))
    s3.append("")
    return s3


def _dong_cum_cox_g7(cum: Any) -> list[str]:
    """Số cụm và cỡ cụm đứng sau sai số chuẩn của mô hình Cox (24/12/2026): người đọc phải biết khoảng tin cậy tính trên
    bao nhiêu cụm (SAMPL, STROBE 2007 mục 12c). Phương sai cấp người bệnh ⇒ câu cách tính đã nói đủ."""
    if not isinstance(cum, dict) or not cum.get("cot"):
        return []
    return [f"Khoảng tin cậy và p của mô hình Cox tính theo cụm `{_mot_dong(cum['cot'], 60)}`: {_so_g6(cum.get('so_cum'))} "
            f"cụm, cụm nhỏ nhất {_so_g6(cum.get('co_nho_nhat'))} người, cụm lớn nhất {_so_g6(cum.get('co_lon_nhat'))} "
            f"người {NHAN_DOI_CHIEU_G6}  "]


def _dong_nguy_co_ty_le_g7(sv: Any, tren_ca_du: bool = False) -> list[str]:
    """Kết quả phép kiểm nguy cơ tỷ lệ của biến nhóm (24/12/2026, đọc bài thuần tập sống còn như phản biện): Phương pháp
    hứa kiểm bằng phần dư Schoenfeld, G6 đã kiểm, mà Kết quả im lặng khi giả định không bị bác bỏ. Bị bác bỏ và đã chạy
    cách xử lý định trước ⇒ khối `xu_ly_ph` tự nói."""
    sv = sv if isinstance(sv, dict) else {}
    xl = sv.get("xu_ly_ph")
    if isinstance(xl, dict) and not xl.get("khong_can"):
        return []
    khoa = "adjusted" if isinstance(sv.get("adjusted"), dict) else "crude"
    sc = (sv.get(khoa) or {}).get("schoenfeld") if isinstance(sv.get(khoa), dict) else None
    p = sc.get("p_nhom") if isinstance(sc, dict) else None
    if not _la_so(p):
        return []
    ket = "chưa thấy bằng chứng giả định bị vi phạm" if p >= 0.05 else "giả định bị bác bỏ, HR là trung bình của cả kỳ"
    return [f"Giả định nguy cơ tỷ lệ của biến nhóm (phần dư Schoenfeld, mô hình "
            f"{'hiệu chỉnh' if khoa == 'adjusted' else 'thô'}{', trên ca đủ dữ liệu' if tren_ca_du else ''}): p = "
            f"{_p_g6(p)}, {ket} {NHAN_DOI_CHIEU_G6}  ", ""]


#: SAP hứa kiểm đa cộng tuyến với ngưỡng nào («VIF < 5», «hệ số phóng đại phương sai (VIF) dưới 10»)
_NGUONG_VIF = re.compile(r"\bVIF\)?[^\d<≤]{0,12}(?:<|≤|dưới)\s*(\d+(?:[.,]\d+)?)")


def _dong_kiem_gia_dinh_g7(tt: dict, chinh: Optional[str], sap: Optional[dict]) -> list[str]:
    """Câu kết quả kiểm giả định của mô hình chính (27/12/2026): Phương pháp hứa kiểm phương sai và phân phối của phần dư,
    dạng tuyến tính, đa cộng tuyến; G6 đã kiểm mà Kết quả im lặng, kể cả khi phương sai thay đổi và phải đọc khoảng tin
    cậy vững (SAMPL, STROBE 12). Ba điều đầu chỉ của hồi quy tuyến tính; đa cộng tuyến chỉ in khi SAP có hứa. Giả định
    nguy cơ tỷ lệ và odds tỷ lệ có câu riêng ở khối của mô hình."""
    loai = str((tt.get("multivariate") or {}).get("model") or "") if isinstance(tt.get("multivariate"), dict) else ""
    gd = (tt["multivariate"].get("gia_dinh") or {}) if loai == "linear" and chinh in ("multivariate", "mi", None) else {}
    p = lambda k: x if _la_so(x := (gd.get(k) or {}).get("p")) else None  # noqa: E731
    ve: list[str] = []
    if (bp := p("breusch_pagan")) is not None:
        ten = f"kiểm định Breusch–Pagan, p = {_p_g6(bp)}"
        if bp >= 0.05:
            ve.append(f"chưa thấy phương sai phần dư thay đổi ({ten})")
        else:
            g = str((tt.get("dac_ta_phan_tich") or {}).get("group") or "\0")
            hc = [r for r in gd.get("hc3") or [] if isinstance(r, dict) and isinstance(gd.get("hc3"), list)
                  and (str(r.get("variable")) == g or str(r.get("variable")).startswith(f"{g}_")) and r.get("CI_95")]
            vung = "; ".join(f"`{_mot_dong(r['variable'])}` 95% CI {_ci_g6(r['CI_95'])}, p = {_p_g6(r.get('p'))}" for r in hc)
            ve.append(f"phương sai phần dư thay đổi ({ten})" + (
                f", nên đọc thêm khoảng tin cậy theo sai số chuẩn vững HC3: {vung}" if vung else
                f"; sai số chuẩn của mô hình là {_loi_van(gd['sai_so_vung'])}" if gd.get("sai_so_vung") else ""))
    if (cp := p("chuan_phan_du")) is not None:
        ten = f"kiểm định {_mot_dong(gd['chuan_phan_du'].get('phuong_phap'), 40)}, p = {_p_g6(cp)}"
        ve.append(f"chưa thấy phần dư lệch khỏi phân phối chuẩn ({ten})" if cp >= 0.05 else
                  f"phần dư lệch khỏi phân phối chuẩn ({ten}), điều ít ảnh hưởng tới khoảng tin cậy của hệ số khi cỡ mẫu lớn")
    if (dt := p("dang_tuyen_tinh")) is not None:
        ten = f"kiểm định RESET, p = {_p_g6(dt)}"
        ve.append(f"chưa thấy sai dạng tuyến tính ({ten})" if dt >= 0.05 else
                  f"có dấu hiệu quan hệ không hoàn toàn tuyến tính ({ten}), nên ước lượng có thể còn nhiễu do sai dạng hàm")
    hua = _NGUONG_VIF.search(str((sap or {}).get("gia_dinh_mo_hinh") or ""))
    vif = ((tt.get("da_cong_tuyen") or {}).get("bien") or [None])[0] if isinstance(tt.get("da_cong_tuyen"), dict) else None
    if hua and isinstance(vif, dict) and _la_so(vif.get("vif")):
        nguong = float(hua[1].replace(",", "."))
        ten = f"hệ số phóng đại phương sai lớn nhất là {_so_g6(vif['vif'])} (`{_mot_dong(vif.get('bien'))}`)"
        ve.append(f"{ten}, dưới ngưỡng định trước" if vif["vif"] < nguong else
                  f"{ten}, từ ngưỡng định trước trở lên, nên hệ số riêng của các biến liên quan nhau cần đọc thận trọng")
    ca_du = " trên ca đủ dữ liệu" if chinh == "mi" else ""
    return ["", f"Kiểm giả định của mô hình chính{ca_du}: {'; '.join(ve)} {NHAN_DOI_CHIEU_G6}  ", ""] if ve else []


def _cau_theo_doi_g6(td: Any) -> list[str]:
    """Câu thời gian theo dõi của bài sống còn (STROBE 2007 mục 14c, 25/12/2026): tổng, trung vị, khoảng. Tổng theo nhóm
    đã ở bảng Kaplan–Meier nên câu chỉ tách trung vị."""
    if not isinstance(td, dict) or td.get("tong") is None:
        return []
    kh = td.get("khoang") if isinstance(td.get("khoang"), list) and len(td["khoang"]) == 2 else [None, None]
    nhom = "; ".join(f"nhóm {_mot_dong(g, 60)}: {_so_g6(x.get('trung_vi'))}" for g, x in (td.get("nhom") or {}).items()
                     if isinstance(x, dict))
    dv = f" (đơn vị của `{_mot_dong(td.get('cot'), 60)}`)"
    return [f"Tổng thời gian theo dõi là {_so_g6(td['tong'])}{dv}; trung vị "
            f"thời gian quan sát tới biến cố hoặc kiểm duyệt là {_so_g6(td.get('trung_vi'))}{dv}"
            f"{f' ({nhom})' if nhom else ''}, khoảng {_so_g6(kh[0])} đến {_so_g6(kh[1])} {NHAN_DOI_CHIEU_G6}  ", ""]


def _khoi_kaplan_meier_g6(km: Any, tien_to: str = "G6") -> list[str]:
    """Bảng số biến cố, thời gian theo dõi, nguy cơ tích luỹ tại mốc và trung vị sống còn theo nhóm; phép kiểm log-rank.
    Câu thời gian theo dõi chỉ in ở phân tích chính, kể cả khi không vẽ được Kaplan–Meier theo nhóm."""
    s3, N = _cau_theo_doi_g6(km.get("theo_doi")) if isinstance(km, dict) and tien_to == "G6" else [], NHAN_DOI_CHIEU_G6
    if isinstance(km, dict) and isinstance(km.get("groups"), dict) and km["groups"]:
        nc = km.get("nguy_co_tich_luy") if isinstance(km.get("nguy_co_tich_luy"), dict) else {}
        dv = f"(đơn vị của `{_mot_dong(nc.get('cot_thoi_gian', '?'), 60)}`)"
        cot = [f"Tổng thời gian theo dõi {dv}", f"Nguy cơ tích luỹ tới mốc {_so_g6(nc.get('moc'))} {dv} (95% CI)",
               "Còn theo dõi tại mốc"] if nc else []
        s3 += [f"*Kaplan–Meier (G6, `{tien_to}_table3_survival.txt`)* {N}  ", "",
               "| " + " | ".join(["Nhóm", "n", "Số biến cố", *cot,
                                  f"Trung vị thời gian tới biến cố{f' {dv}' if nc else ''}"]) + " |",
               "|" + "---|" * (4 + len(cot))]
        for g, v in km["groups"].items():
            v = v if isinstance(v, dict) else {}
            tv, x = v.get("median_survival"), (nc.get("groups") or {}).get(g) or {}
            them = [_so_g6(x.get("tong_thoi_gian")),
                    f"{_pt_g6(x.get('nguy_co'))} ({_ci_pt_g6(x['CI_95'])})" if x.get("CI_95") else _pt_g6(x.get("nguy_co")),
                    _so_g6(x.get("n_con_theo_doi"))] if nc else []
            s3.append("| " + " | ".join([f"`{_mot_dong(g)}`", _so_g6(v.get("n")), _so_g6(v.get("n_events")), *them,
                                         _so_g6(tv) if tv is not None else "chưa đạt trung vị (G6)"]) + " |")
        s3.append("")
        if nc:
            h = nc.get("hieu") if isinstance(nc.get("hieu"), dict) else {}
            hai = list(km["groups"])
            hieu = (f"hiệu số nguy cơ tuyệt đối ({_mot_dong(hai[-1])} so với {_mot_dong(hai[0])}) là "
                    f"{_so_g6(h['uoc_luong'])}⟦h⟧ điểm phần trăm (95% CI {_so_g6(h['CI_95'][0])}⟦h⟧–"
                    f"{_so_g6(h['CI_95'][1])}⟦h⟧); " if h and len(hai) == 2 else "")
            s3 += [f"Nguy cơ tích luỹ là ước lượng thô (1 − Kaplan–Meier, chưa hiệu chỉnh hiệp biến): {hieu}mốc "
                   f"{_so_g6(nc.get('moc'))} {dv} là {_loi_van(nc.get('quy_tac', ''))} {N}  ", ""]
        if "logrank_p" in km:
            s3 += [f"Log-rank: p = {_p_g6(km['logrank_p'])} {N}  ", ""]
        elif km.get("logrank_khong_tinh"):  # 24/12/2026: phân tích theo cụm
            s3 += ["Khoảng tin cậy của nguy cơ tích luỹ tính theo cụm. Không tính phép kiểm log-rank vì phép kiểm này coi "
                   "mọi người độc lập với nhau; so sánh các nhóm đọc ở mô hình Cox.  ", ""]
    return s3


def _dong_mo_ta_bien_g6(tt: dict) -> list[str]:
    """Kết cục phụ là SỐ ĐO mà kế hoạch chỉ định mô tả (đặc tả `ty_le` kèm `vars`, không nhóm so sánh): một dòng mỗi
    biến, chép từ bảng một cột của chính phân tích đó.

    25/12/2026 (đọc bài thí điểm): SAP hứa «huyết áp tâm thu tháng 3 theo nhóm, trung bình (độ lệch chuẩn)», con số mà
    thử nghiệm chính cần để tính cỡ mẫu, rồi không bảng nào và không câu nào của bài in nó."""
    t1 = tt.get("table1") if isinstance(tt.get("table1"), dict) else {}
    n = t1.get("n_per_group") if isinstance(t1.get("n_per_group"), dict) else {}
    if not (t1.get("tu_khai") and tt.get("ty_le")) or len(n) != 1 or (tt.get("dac_ta_phan_tich") or {}).get("group"):
        return []
    (nhom, so), ra = next(iter(n.items())), []
    for r in t1.get("rows") or []:
        v = str((r.get("gia_tri") or {}).get(nhom) or "")
        if r.get("type") != "continuous" or not re.search(r"\d", v):
            continue
        # «trung vị 47 (khoảng tứ phân vị 37–57; n = …)»: không viết «47 [37–57]» trong câu, dễ đọc nhầm là số trích dẫn
        tv = re.fullmatch(r"\s*(\S+) [(\[]([^()\[\]]*\d[^()\[\]]*)[)\]]\s*", v)
        so_do = (f"trung vị {_mot_dong(tv[1])} (khoảng tứ phân vị {_mot_dong(tv[2])}" if tv and "±" not in v else
                 f"{_mot_dong(v)} ({'trung bình ± độ lệch chuẩn' if '±' in v else 'trung vị, khoảng tứ phân vị'}")
        thieu = r.get("n_thieu")
        ra.append(f"Mô tả `{_mot_dong(r.get('variable'), 60)}`: {so_do}; n = {_so_g6(so)}"
                  + (f", trong đó {_so_g6(thieu)} người thiếu số đo" if isinstance(thieu, int) and thieu else "")
                  + f") {NHAN_DOI_CHIEU_G6}  ")
    return ra


def _mau_so_tung_ty_le_g6(tt: Any) -> list[tuple[str, int]]:
    """[(chỉ số, số người có dữ liệu)] khi phân tích chính là nhiều tỷ lệ khác mẫu số; còn lại ⇒ [].

    25/12/2026 (đọc bài thử nghiệm thí điểm): bài in «đủ dữ liệu mọi biến 25/60 (41,7%)» trong khi tuân thủ tin nhắn chỉ
    hỏi ở nhóm nhận tin; mỗi tỷ lệ có mẫu số riêng nên một con số chung cho mọi biến không nói đúng điều gì."""
    ds = tt.get("ty_le") if isinstance(tt, dict) else None
    if not isinstance(ds, list) or (tt.get("dac_ta_phan_tich") or {}).get("outcome"):
        return []
    ra = [(str(r["cot"]), r["n"]) for r in ds if isinstance(r, dict) and r.get("cot") and isinstance(r.get("n"), int)]
    return ra if len({n for _cot, n in ra}) > 1 else []


def _thieu_du_lieu_g6(tt: Any) -> Optional[dict]:
    """Số người đủ dữ liệu của lượt chính G6, đếm trên các BIẾN PHÂN TÍCH (`missing_data.bien_phan_tich`, 22/12/2026, L26).
    Tóm tắt G6 còn đếm trên MỌI cột của tệp khoá: ô để trống đúng thiết kế (câu nhánh, lần xét nghiệm thứ hai trở đi) cũng
    thành «thiếu», bản thảo BTM từng in «đủ dữ liệu mọi biến: 0/385 (0,0%)». Không có số theo biến phân tích thì chỉ dùng số
    cả tệp khi số đó khác 0; còn lại ⇒ None (không in câu sai)."""
    md = tt.get("missing_data") if isinstance(tt, dict) else None
    if not isinstance(md, dict) or md.get("error") or _mau_so_tung_ty_le_g6(tt):
        return None
    b = md.get("bien_phan_tich")
    ra = {**b, "n_total": b.get("n_total", md.get("n_total"))} if isinstance(b, dict) else dict(md)
    co = all(isinstance(ra.get(k), int) and not isinstance(ra.get(k), bool) for k in ("n_complete_cases", "n_total"))
    if not co or ra["n_total"] <= 0 or (not isinstance(b, dict) and ra["n_complete_cases"] == 0):
        return None
    return ra


#: phân tích đặc thù mà khối kết quả riêng KHÔNG tự kể dữ liệu thiếu ⇒ câu chung kể thay, theo đúng đơn vị quan sát
_LOAI_KE_THIEU = {"du_bao": "người", "chan_doan": "người", "ca_thuan_tap": "người", "sccs": "người",
                  "canh_tranh": "người", "diem_xu_huong": "người", "di_truyen": "người", "sinh_thai": "khu vực",
                  "chuoi_thoi_gian": "điểm thời gian",
                  # 25/12/2026: kết cục không còn đứng ở Bảng 1 nên số người thiếu nó chỉ còn được kể ở câu này
                  "truoc_sau": "người", "nhi_thuc_am": "người", "giai_thua": "người"}


def _sap_dinh_gan(sap: Optional[dict]) -> bool:
    """SAP §6 định gán đa trị cho dữ liệu thiếu."""
    return bool(re.search(r"gán đa trị|multiple imputation|\bMI\b", str((sap or {}).get("du_lieu_thieu") or ""), re.I))


def _gan_o_phan_tich_khac(out_dir: Path) -> bool:
    """Có phân tích nào KHÁC phân tích chính đã chạy gán đa trị không, đọc từ chỉ mục G6. 27/12/2026: kết cục chính là một tỷ
    lệ không thể thiếu nên bài viết «phép gán đa trị không cần dùng», trong khi mô hình yếu tố liên quan của cùng bài
    gán cho 193/385 người thiếu hiệp biến."""
    cm = G7Q._read_json(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    for x in (cm.get("phan_tich") or []) if isinstance(cm, dict) else []:
        if isinstance(x, dict) and x.get("vai") != "chinh" and x.get("trang_thai") == "DA_CHAY" \
                and _GATE_PHAN_TICH_G6.fullmatch(str(x.get("gate") or "")):
            mi = _doc_json_g7(Path(out_dir) / f"{x['gate']}_analysis_summary.json").get("multiple_imputation")
            if isinstance(mi, dict) and mi.get("model"):
                return True
    return False


def _cau_khong_gan(tt: dict, md: dict, sap: Optional[dict], gan_khac: bool = False) -> list[str]:
    """Phương pháp chép «gán đa trị, m = 20» của SAP, nhưng bộ máy không gán cho Cox và cho tỷ lệ: lượt chính không có
    khối `multiple_imputation` (24/12/2026, bài thuần tập sống còn, cắt ngang và chuỗi ca). Không ai thiếu ⇒ nói phép
    gán không cần dùng; Cox có người thiếu ⇒ ô chờ thống kê viên vì đó là chỗ làm khác SAP; tỷ lệ ⇒ nói mẫu số là
    người có kết quả.

    25/12/2026: mô hình có hỗ trợ gán đa trị mà không ai thiếu thì G6 ghi cờ `khong_co_o_thieu`; 17/59 bài giả lập hứa
    gán đa trị và phân tích ca đầy đủ rồi không nói vì sao cả hai vắng ở Kết quả.

    `gan_khac` (`_gan_o_phan_tich_khac`): phân tích khác của cùng bài có gán đa trị ⇒ chỉ nói về phân tích chính."""
    mi = tt.get("multiple_imputation")
    khong_o = isinstance(mi, dict) and mi.get("khong_co_o_thieu") is True
    if (not _sap_dinh_gan(sap) or tt.get("loai_dac_thu") or (isinstance(mi, dict) and not khong_o)
            or not (khong_o or tt.get("survival") or tt.get("ty_le"))):
        return []
    du = md["n_complete_cases"] == md["n_total"]
    if khong_o or du:
        trung = khong_o and re.search(r"complete[- ]case|ca đầy đủ|ca đủ dữ liệu", str((sap or {}).get("do_nhay") or ""),
                                      re.IGNORECASE)
        tu = _tu_doi_chung_g6(tt)  # 25/12/2026: bài ca bắt chéo từng in «894 người», trong khi 894 là số cửa sổ thời gian
        dv, so = ((_mot_dong(tu["dong"]), f"{_so_g6(tu['n_dong'])} {_mot_dong(tu['dong'])} của {_so_g6(tu['n_nguoi'])} "
                   f"{_mot_dong(tu['nguoi'])}") if tu else ("người", f"{_so_g6(md['n_total'])} người"))
        if gan_khac:
            return [f"Không {dv} nào thiếu dữ liệu ở các biến của phân tích chính trong số {so} được phân tích; gán đa trị "
                    "định trước trong SAP dùng ở các phân tích có biến thiếu dữ liệu, trình bày ở từng phân tích đó.  "]
        return [f"Không {dv} nào thiếu dữ liệu{'' if du else ' ở các biến của mô hình'} trong số {so} "
                "được phân tích, nên phép gán đa trị định trước trong SAP không cần dùng"
                + (", và phân tích ca đầy đủ trùng với phân tích chính" if trung else "") + ".  "]
    if tt.get("survival"):
        return ["[CẦN THỐNG KÊ VIÊN — SAP định gán đa trị nhưng mô hình Cox này chỉ dùng ca đủ dữ liệu: chạy bản gán đa "
                "trị, hoặc ghi thay đổi so với SAP kèm lý do]  "]
    return ["Mỗi tỷ lệ tính trên những người có kết quả của chỉ số đó, không dùng giá trị gán.  "]


def _dong_thieu_dac_thu(tt: dict, sap: Optional[dict]) -> list[str]:
    """Dữ liệu thiếu của phân tích đặc thù (TRIPOD+AI 2024 mục 11, STARD 2015 mục 16, STROBE 2007 mục 14b). 24/12/2026: sơ
    đồ luồng ghi «không có người nào» bị loại, nhưng số người thiếu dữ liệu theo biến vẫn phải có câu riêng — bài ca–
    thuần tập và chuỗi ca tự đối chứng thiếu hẳn mục này, bài điểm xu hướng chỉ có câu về hồ sơ không xét được tiêu
    chuẩn. Phương pháp chép «gán đa trị m = 20» của SAP mà phân tích đặc thù chỉ dùng ca đủ dữ liệu. Không ai thiếu ⇒ nói phép gán không cần dùng; có người bị loại mà SAP định gán đa trị ⇒ ô chờ
    thống kê viên, vì đó là chỗ làm khác SAP."""
    n, tb = tt.get("n_loai_thieu"), tt.get("thieu_theo_bien")
    if tt.get("loai_dac_thu") not in _LOAI_KE_THIEU or not isinstance(n, int) or not isinstance(tb, dict):
        return []
    gan = _sap_dinh_gan(sap)
    dv = _LOAI_KE_THIEU[tt["loai_dac_thu"]]
    if n == 0:
        trong = f" trong số {_so_g6(tt['n_total'])} {dv} được phân tích" if _la_so(tt.get("n_total")) else ""
        return [f"Không {dv} nào thiếu dữ liệu ở các biến của phân tích chính{trong}"
                + (", nên phép gán đa trị định trước trong SAP không cần dùng" if gan else "") + ".  "]
    ds = " · ".join(f"`{_mot_dong(k, 60)}` ({_so_g6(v)} {dv})" for k, v in tb.items() if v)
    du = [f"`{_mot_dong(k, 60)}`" for k, v in tb.items() if not v]
    con_lai = "" if not ds or not du else f"; {' · '.join(du)} không thiếu" if len(du) <= 3 else "; các biến còn lại không thiếu"
    return [f"Số {dv} không vào phân tích chính vì thiếu dữ liệu: {_so_g6(n)}" + (f"; biến thiếu: {ds}" if ds else "")
            + f"{con_lai} {NHAN_DOI_CHIEU_G6}  "] + (
        ["[CẦN THỐNG KÊ VIÊN — SAP định gán đa trị nhưng phân tích này chỉ dùng ca đủ dữ liệu: chạy bản gán đa trị, hoặc "
         "ghi thay đổi so với SAP kèm lý do]  "] if gan else [])


def _dong_thieu_ngoai_bang_1(tt: dict) -> list[str]:
    """Số người thiếu của từng biến phân tích mà Bảng 1 không kể (STROBE 2007 mục 14b). 25/12/2026: bài bán thực nghiệm chỉ
    ghi «đủ dữ liệu 540/600», không nói 60 người thiếu chính kết cục đo ở tháng thứ sáu. Chỉ kể biến của đặc tả phân tích;
    phân tích đặc thù và dữ liệu nhiều dòng một người có câu riêng."""
    dt, md = tt.get("dac_ta_phan_tich"), tt.get("missing_data")
    vt = md.get("variables_with_missing") if isinstance(md, dict) else None
    if not isinstance(dt, dict) or not isinstance(vt, dict) or tt.get("loai_dac_thu") or tt.get("do_lap") \
            or _tu_doi_chung_g6(tt):
        return []
    da_ke = {r.get("variable") for r in (tt.get("table1") or {}).get("rows") or [] if isinstance(r, dict) and r.get("n_thieu")}
    bien = [dt.get(k) for k in ("outcome", "group", "time", "event")] + list(dt.get("covariates") or [])
    if not _mau_so_tung_ty_le_g6(tt):  # nhiều tỷ lệ khác mẫu số: mỗi tỷ lệ đã in số người có dữ liệu của mình
        bien += [r.get("cot") for r in tt.get("ty_le") or [] if isinstance(r, dict)]
    ds = [f"`{_mot_dong(b, 60)}` ({_so_g6(vt[b]['n_missing'])} người)" for b in dict.fromkeys(x for x in bien if x)
          if b not in da_ke and isinstance(vt.get(b), dict) and vt[b].get("n_missing")]
    return [f"Số người thiếu dữ liệu ở biến phân tích không nằm trong Bảng 1; biến thiếu: {' · '.join(ds)} "
            f"{NHAN_DOI_CHIEU_G6}  "] if ds else []


def _dong_thieu_pls(tt: dict) -> list[str]:
    """Số người thiếu TỪNG chỉ báo của mô hình PLS-SEM (STROBE 2007 mục 14b), chép từ `thong_ke_tap` của tóm tắt G6.
    25/12/2026: bài chỉ có «loại khỏi phân tích 16 người» ở sơ đồ luồng, không nói chỉ báo nào thiếu bao nhiêu."""
    p = tt.get("pls_sem")
    tk = p.get("thong_ke_tap") if isinstance(p, dict) else None
    tk = tk if isinstance(tk, dict) else {}
    tb, n0, n1 = tk.get("thieu_theo_chi_bao"), tk.get("n_sau_loc"), tk.get("n_phan_tich")
    if not isinstance(tb, dict) or not tb or type(n0) is not int or type(n1) is not int:
        return []
    ds = " · ".join(f"`{_mot_dong(k, 60)}` ({_so_g6(v)} người)" for k, v in tb.items() if v)
    if not ds:
        return [f"Không người nào thiếu chỉ báo nào của mô hình trong số {_so_g6(n0)} người được phân tích "
                f"{NHAN_DOI_CHIEU_G6}  "]
    xu_ly = (f"{_so_g6(n1)}/{_so_g6(n0)} người đủ mọi chỉ báo được phân tích" if tk.get("cach_xu_ly_thieu") == "listwise"
             else "ô thiếu được thay bằng trung bình của chỉ báo nên không ai bị loại")
    return [f"Số người thiếu dữ liệu theo từng chỉ báo của mô hình; biến thiếu: {ds}"
            + ("; các chỉ báo còn lại không thiếu" if not all(tb.values()) else "") + f"; {xu_ly} {NHAN_DOI_CHIEU_G6}  "]


def dung_ket_qua_tu_g6(g6: dict, tu_dien: Optional[list] = None, dac_ta_chinh: Optional[dict] = None,
                       sap: Optional[dict] = None, chi_phoi_nhiem: bool = False) -> dict:
    """NHÁP các khối mục Kết quả từ tóm tắt G6 hợp lệ (`doc_tom_tat_g6_hop_le`) — N16.

    Trả {da_dung: True, nguon, n_total_txt, n_theo_nhom, s1, s2, s3, s5} (mỗi s* là list dòng Markdown) hoặc
    {da_dung: False, ly_do}. Chỉ CHÉP số có trong tóm tắt (`_so_g6`); cuối cùng TỰ KIỂM mọi số của bản nháp có nguyên
    văn trong tệp G6 (`kiem_so_trich_g6`) — lệch dù một số ⇒ bỏ cả bản nháp, giữ khung [CẦN…] (fail-closed).

    23/11/2026 (sai lệch báo cáo so với SAP): `dac_ta_chinh` (`_dac_ta_chinh_g6`) + `sap` (`_sap_tom_tat`) cho biết
    PHÂN TÍCH CHÍNH theo SAP (`_phan_tich_chinh_g6`) ⇒ §3 trình bày đúng ước lượng đó (mang nhãn «phân tích chính theo
    SAP»), phiên bản ước lượng còn lại về §5 độ nhạy: gán đa trị là chính ⇒ bảng gán đa trị ở §3, mô hình ca đầy đủ cùng
    loại ở §5. Không có đặc tả ⇒ như cũ."""
    if not (g6 or {}).get("hop_le"):
        return {"da_dung": False, "ly_do": (g6 or {}).get("ly_do") or "không có tóm tắt G6 hợp lệ"}
    tt, nguon, N = g6["tom_tat"], g6["nguon"], NHAN_DOI_CHIEU_G6
    # Hệ quả có chủ ý (thẩm định PR #261, mức thấp): chép N của G6 vào nháp làm vế «N phân tích có trong Tóm tắt/Kết
    # quả» của G7-AUTO-03 (g7_quality_gate.doi_chieu_ket_qua_g6) khớp THEO CẤU TẠO — tiêu chí đó giảm sức phân biệt,
    # không thành đường fail-open: results_final do bác sĩ đặt và G7-AUTO-05 ở REVIEW khi còn nhãn đối chiếu. Checkpoint
    # ghi rõ điều này (sections_auto_filled) để người đọc báo cáo cổng không hiểu nhầm.
    # tổng quan: N đếm NGHIÊN CỨU — ghi đơn vị, kèm tổng số người (bài từng đặt «N = 12» cạnh «cỡ mẫu 25.462»)
    dv_n = {"gop": " nghiên cứu", "gop_mang_luoi": " thử nghiệm", "ban_do": " nguồn"}.get(str(tt.get("loai_dac_thu")), "")
    nguoi = ((tt.get("dac_thu") or {}).get("tong") or {}).get("nguoi") if tt.get("loai_dac_thu") == "gop" else None
    tu = _tu_doi_chung_g6(tt)  # ca bắt chéo: N là số người, số dòng dữ liệu nói riêng kèm tên của nó
    s1 = [f"Phân tích (G6): N = {_so_g6(tu['n_nguoi'] if tu else tt['n_total'])}{dv_n}"
          + (f", {_so_g6(nguoi)} người tham gia" if isinstance(nguoi, int) else "") + f" {N}  "]
    if tu:
        s1.append(f"Số {_mot_dong(tu['dong'])} được phân tích: {_so_g6(tu['n_dong'])} {N}  ")
    md = _thieu_du_lieu_g6(tt)
    if md:
        pct = f" ({_so_g6(md['pct_complete'])}%)" if _la_so(md.get("pct_complete")) else ""
        s1.append(f"Đủ dữ liệu mọi biến của phân tích chính (complete case): {_so_g6(md['n_complete_cases'])}/"
                  f"{_so_g6(md['n_total'])}{' ' + _mot_dong(tu['dong']) if tu else ''}{pct} {N}  ")
        s1 += _cau_khong_gan(tt, md, sap, bool(g6.get("gan_o_phan_tich_khac")))
    if mau := _mau_so_tung_ty_le_g6(tt):
        # 26/12/2026: chỉ số chỉ hỏi ở một phần người tham gia thì mẫu số là số người thuộc diện đo (G6 `n_thuoc_dien`)
        dien = {r["cot"]: r["n_thuoc_dien"] for r in tt["ty_le"] if isinstance(r.get("n_thuoc_dien"), int)}
        s1.append("Số người có dữ liệu của từng chỉ số: "
                  + "; ".join(f"`{c}` {_so_g6(n)}/{_so_g6(dien.get(c, tt['n_total']))}" for c, n in mau)
                  + ("; mẫu số là số người thuộc diện đo chỉ số đó" if dien else "")
                  + "; mỗi tỷ lệ tính trên đúng số người có dữ liệu"
                  + (", không dùng giá trị gán" if _sap_dinh_gan(sap) else "") + f" {N}  ")
    s1 += _dong_thieu_ngoai_bang_1(tt) + _dong_thieu_dac_thu(tt, sap) + _dong_thieu_pls(tt)

    s2: list[str] = []
    n_theo_nhom: Optional[dict] = None
    t1, theo_benh = bang1_in_g7(tt)
    # 22/11/2026: tên nhóm từ từ điển G5 — chỉ thay vào dòng tiêu đề SAU bước tự kiểm số (nhãn có thể chứa số, vd
    # «HbA1c ≥ 7%»); bước tự kiểm chạy trên bản ghi mã nhóm như cũ.
    nhan_nhom = nhan_nhom_bang1(tt, tu_dien)
    if isinstance(t1, dict) and t1.get("error"):
        s2.append(f"[CẦN THỐNG KÊ VIÊN — G6 báo lỗi Bảng 1: {_trong_o(t1['error'])}]  ")
    elif tu:  # hai cột của bảng là hai loại dòng dữ liệu của cùng những người, không phải số người của hai nhóm
        s2_tu, bien_tu = _bang1_tu_doi_chung_g6(tt, tu, nguon)
    elif isinstance(t1, dict) and isinstance(t1.get("n_per_group"), dict) and t1["n_per_group"]:
        # 25/12/2026: bảng có cột gồm mọi người (trước–sau, một nhánh): N là cột đó, các cột kia là phần của nó
        tong = t1.get("cot_tong")
        n_theo_nhom = {_mot_dong(g): v for g, v in t1["n_per_group"].items() if tong in (None, g)}
        dv_nhom = "điểm thời gian" if tt.get("loai_dac_thu") == "chuoi_thoi_gian" else "người"  # 05/12/2026 (ITS)
        if not tong:
            s2.append(f"Số {dv_nhom} theo nhóm (G6): "
                      + "; ".join(f"`{g}`: {_so_g6(v)}" for g, v in n_theo_nhom.items()) + f" {N}  ")
    # 15/11/2026 (giả lập lần 3): G6 nay ghi giá trị từng biến của Bảng 1 vào tóm tắt (table1.rows —
    # run_stats_analysis.bang1_cho_tom_tat) ⇒ chép NGUYÊN VĂN chuỗi G6 đã định dạng; tóm tắt cũ (chỉ n_per_group) ⇒ ô
    # trống như trước. Chỉ tên biến trong bảng (nhãn có thể chứa số — «<140/90» — nằm ở chú giải ngoài khối tự kiểm).
    bien_bang1 = bien_tu if tu else _bang1_tu_g6(t1, n_theo_nhom)
    # 22/11/2026 (PRISMA 2020 mục 17): tổng quan–gộp ⇒ Bảng 1 là ĐẶC ĐIỂM TỪNG NGHIÊN CỨU (G6 bang_dac_diem_nghien_cuu),
    # không phải «đặc điểm nền người tham gia» trung bình gộp mọi nghiên cứu của khuôn nghiên cứu gốc
    # 11/12/2026 (YC-06, PRISMA-ScR mục 18): bản đồ chứng cứ của tổng quan phạm vi cũng là một dòng MỖI NGUỒN — trước
    # đó rơi về «đặc điểm nền người tham gia» theo nhóm, ô trống bị điền nhầm chữ của câu trả lời khác
    ban_do = tt.get("loai_dac_thu") == "ban_do"
    # 11/12/2026 (YC-06, PRISMA-NMA mục 18): gộp mạng lưới — một dòng MỖI thử nghiệm của mạng lưới
    bd = (tt.get("bang_dac_diem_nghien_cuu") if tt.get("loai_dac_thu") in ("gop", "ban_do", "gop_mang_luoi")
          else None)
    bang_nc = _bang_dac_diem_nc_g6(bd)
    k_nc: Optional[str] = None
    if isinstance(bd, dict) and bd.get("error"):
        s2 = [f"[CẦN THỐNG KÊ VIÊN — G6 báo lỗi bảng đặc điểm từng nghiên cứu: {_trong_o(bd['error'])}]  "]
        bien_bang1, n_theo_nhom = [], None
    elif bang_nc:
        k_nc = _so_g6(bd.get("k")) if isinstance(bd.get("k"), int) else str(len(bd["dong"]))
        s2 = [f"*Đặc điểm {'đã lập bản đồ của từng nguồn' if ban_do else 'từng nghiên cứu'} chép nguyên văn từ tóm "
              f"tắt G6 (`{nguon}`, bang_dac_diem_nghien_cuu); «—» = dữ liệu khoá không ghi* {N}  ", "", *bang_nc, "",
              *_cau_giong_nhau_nc_g6(bd)]
        bien_bang1, n_theo_nhom = [], None
    elif tu:
        s2 += s2_tu
    elif bien_bang1:
        s2 += [f"*Giá trị từng biến chép nguyên văn từ tóm tắt G6 (`{nguon}`, table1 — cùng lượt với "
               f"`G6_table1_descriptive.txt`)* {N}  ", "",
               *_bang_dac_diem_g6(t1, {g: str(g) for g in t1["n_per_group"]} if t1.get("cot_tong") else None), ""]
    else:
        s2.append("[CẦN KẾT QUẢ THẬT — giá trị từng biến: chép từ G6_table1_descriptive.txt (cùng lượt G6); tóm tắt "
                  "JSON của G6 chưa mang giá trị từng biến nên máy không chép]  ")

    chinh = _phan_tich_chinh_g6(tt, dac_ta_chinh, sap)
    # Gán đa trị là phân tích CHÍNH theo SAP ⇒ §3: ước lượng thô của kết cục chính + bảng gán đa trị; mô hình ca đầy đủ
    # cùng loại với mô hình chính (Poisson/đa biến) về §5 làm độ nhạy — không để ước lượng ca đầy đủ đứng ở chỗ phân
    # tích chính. 23/11/2026: khi có đặc tả độ nhạy, §5 do `dung_do_nhay_g6` dựng ĐỦ danh sách SAP (phân tích ca đầy đủ
    # là một mục của danh sách đó) ⇒ trả riêng `s5_phu` (phần §5 không phải khối ca đầy đủ của lượt chính).
    # 22/12/2026 (L34): SAP cấm trình bày hệ số của biến điều chỉnh ⇒ bảng chỉ còn phơi nhiễm, kèm câu nêu tập điều chỉnh
    tt_bang = loc_phoi_nhiem_g6(tt) if chi_phoi_nhiem else tt
    s3, s5_cdd = _khoi_theo_vai_g6(tt_bang, nguon, "G6", chinh, dac_ta_chinh)
    s3 += _dong_bien_dieu_chinh(tt_bang) + _dong_kiem_gia_dinh_g7(tt, chinh, sap)
    # G6 không chạy gán đa trị cho loại kết cục này ⇒ ô chờ chỉ ở §5 dựng từ lượt chính; khi §5 dựng từ danh sách độ nhạy
    # của đặc tả thì phân tích gán đa trị SAP cam kết đã là một mục riêng ở đó
    mi_vang = isinstance(tt.get("multiple_imputation"), dict) and bool(tt["multiple_imputation"].get("skipped"))
    # 25/12/2026: §1 đã nói không ai thiếu dữ liệu (`_cau_khong_gan`) thì §5 không nói lại
    da_noi = bool((tt.get("multiple_imputation") or {}).get("khong_co_o_thieu")) and bool(
        _cau_khong_gan(tt, tt.get("missing_data") or {"n_complete_cases": 0, "n_total": 0}, sap))
    khoi_mi = [] if chinh == "mi" or da_noi else _khoi_mi_g6(tt_bang)
    s5_phu = [] if mi_vang else list(khoi_mi)
    if isinstance(tt_bang.get("sensitivity_linear"), dict):
        s5_phu += _bang_mo_hinh_g6("Nhạy cảm OLS (G6, `G6_table6_sensitivity_linear.txt`)",
                                   tt_bang["sensitivity_linear"])
    s5 = s5_cdd + (khoi_mi if mi_vang else []) + s5_phu

    # 24/12/2026 (đọc bài trước–sau): đầu bảng ghi N = 120 người phân tích mà cột của chính bảng ghi N = 142
    n_b1 = [tu["n_nguoi"]] if tu else [v for g, v in (t1.get("n_per_group") or {}).items()
                                       if isinstance(v, int) and t1.get("cot_tong") in (None, g)] \
        if bien_bang1 else []
    ket = {"da_dung": True, "nguon": nguon, "n_total_txt": _so_g6(tu["n_nguoi"] if tu else tt["n_total"]),
           "n_theo_nhom": n_theo_nhom, "tu_doi_chung": tu,
           "n_bang1_txt": _so_g6(sum(n_b1) if n_b1 else tt["n_total"]),
           "bien_bang1": bien_bang1, "s1": s1, "s2": s2, "s3": s3, "s5": s5, "s5_phu": s5_phu,
           "k_nghien_cuu": k_nc, "nguoi_gop": nguoi, "don_vi_nguon": ban_do and bool(k_nc),
           "tom_tat_g6": tt, "van_ban_g6": g6.get("van_ban") or "",
           "nhan_nhom": nhan_nhom, "bang1_theo_benh": theo_benh, "chinh": _loai_uoc_luong_chinh_g7(tt, chinh)}
    hang_chinh = hang_uoc_luong_chinh_g7(tt, ket["chinh"])
    hai_nhom = [d for d in [_hai_nhom_song_con_g7(tt)] if d]
    lech = kiem_so_trich_g6("\n".join(s1 + s2 + s3 + s5 + hang_chinh + hai_nhom), g6.get("van_ban") or "")
    if lech:
        return {"da_dung": False, "ly_do": f"tự kiểm: số không có nguyên văn trong {nguon}: {', '.join(lech[:6])} "
                                           "— bỏ bản nháp, giữ khung [CẦN KẾT QUẢ THẬT]"}
    # tên nhóm vào SAU khi mọi số đã qua tự kiểm (Bảng 1 và kết cục chính theo nhóm); số đổi sang quy ước tiếng Việt
    # cũng SAU tự kiểm (chốt «điền sai kiểu», 23/11/2026)
    nhan_s2 = {g: g for g in t1["n_per_group"]} if theo_benh else nhan_nhom
    ket["s2"], ket["s3"] = gan_ten_nhom(hien_so_g6(s2), nhan_s2), gan_ten_nhom(hien_so_g6(s3), nhan_nhom)
    ket["bang_chinh"] = gan_ten_nhom(hien_so_g6(hang_chinh), nhan_nhom)
    ket["hai_nhom_song_con"] = gan_ten_nhom(hien_so_g6(hai_nhom), nhan_nhom)
    for k in ("s1", "s5", "s5_phu"):
        ket[k] = hien_so_g6(ket[k])
    return ket


# ════════════════════════════════════════════════════════════════════════════
# 3. GUARDRAIL R1-R7 ĐẶC THÙ G7
# ════════════════════════════════════════════════════════════════════════════

def guardrail_g7(artifact: str, *, dang_ky_g2: Optional[str] = None,
                 ket_qua_that: bool = False) -> tuple[list[str], list[str]]:
    """
    Kiểm tra artifact A8:
      R1 — Không PII
      R2 — Không bịa số NCT/PMID
      R3 — Không tự claim LOCKED/APPROVED
      R4 — Có nhãn DRAFT
      R5 — Không có kết quả thống kê hardcoded (HR/OR/RR = x.xx)
      R6 — Đủ số ô [CẦN KẾT QUẢ THẬT]
      R7 — Có disclaimer
    """
    errors:   list[str] = []
    warnings: list[str] = []

    # R1 — PII
    # SỬA 2026-07-31 (audit tautology vòng 2 — reverse-tautology): \b\d{9,12}\b
    # trước đây khớp BẤT KỲ chuỗi 9-12 số nào, kể cả mã hành chính hợp lệ (số
    # quyết định IRB thuần số, không có dấu "/"). Xác nhận thực nghiệm:
    # irb_number='1234567890' (10 chữ số thuần) → R1 BLOCK sai; irb_number có
    # định dạng thật '1234/QĐ-HĐĐĐ-2026' (có dấu '/') hoặc placeholder
    # '[CẦN SỐ IRB THẬT]' → không trigger — nghĩa là việc trigger phụ thuộc
    # THUẦN vào hình dạng chuỗi số, không phân biệt PII bệnh nhân thật với mã
    # hành chính hợp lệ. Thu hẹp: chỉ coi là PII nếu KHÔNG có từ khóa ngữ
    # cảnh hành chính (IRB/QĐ/quyết định/protocol/NCT...) trong cửa sổ
    # ±40 ký tự quanh vị trí khớp — không thêm trường mới, không đổi call
    # site.
    _admin_context_kw = (
        "irb", "qđ", "quyết định", "protocol", "nct", "isrctn", "chictr",
        "ictrp", "hội đồng", "đạo đức", "phê duyệt", "đăng ký",
    )
    pii_found = False
    # 22/12/2026: danh mục tài liệu in cả DOI, mà DOI của vài nhà xuất bản mang 9–12 chữ số liền
    # (10.1097/00005650-198601000-00007) ⇒ ba kịch bản giả lập bị chặn là PII. Bỏ đúng chuỗi DOI trước khi dò; số
    # đứng ngoài DOI, kể cả ngay cạnh, vẫn bị bắt.
    ngoai_doi = re.sub(r'\b10\.\d{4,9}/[^\s<>"`]+', 'DOI', artifact)
    for m in re.finditer(r'\b\d{9,12}\b', ngoai_doi):
        window = ngoai_doi[max(0, m.start() - 40):m.end() + 40].casefold()
        if not any(kw in window for kw in _admin_context_kw):
            pii_found = True
            break
    if not pii_found and re.search(r'\b\d{2}/\d{2}/\d{4}\b(?=\s*sinh)', artifact):
        pii_found = True
    if pii_found:
        errors.append("R1 🔴 Phát hiện PII tiềm năng — kiểm tra và xóa")
    else:
        warnings.append("R1 ✅ Không phát hiện PII")

    # R2 — Không bịa số NCT gán cho đề tài này (NCT trong danh sách G2 prior art là hợp lệ)
    # Chỉ flag nếu có dạng "Đăng ký: NCT0000000" (tự điền) mà không có [CẦN]
    fake_nct = re.search(
        r'(?:Đăng\s*ký|Registration)[:\s]+NCT\d{8}(?!\s*\[CẦN)',
        artifact, re.IGNORECASE
    )
    # VÁ 04/10/2026 (soát từng cổng, G7-08): số đăng ký TRÙNG số mà G2 ĐÃ DUYỆT ghi nhận không phải bịa — bản cũ chặn
    # MỌI số NCT thật của một bản thảo đã hoàn thiện khi chấm lại từ đĩa.
    nct_g2 = re.search(r"NCT\d{8}", str(dang_ky_g2 or ""))
    if fake_nct and nct_g2 and nct_g2.group(0) in fake_nct.group(0):
        warnings.append(f"R2 ✅ Số đăng ký {nct_g2.group(0)} khớp G2 đã duyệt")
    elif fake_nct:
        errors.append(f"R2 🔴 Số NCT có vẻ tự gán: '{fake_nct.group()}' — dùng [CẦN SỐ ĐĂNG KÝ]")
    else:
        warnings.append("R2 ✅ Không phát hiện số NCT bịa đặt")

    # R3 — Không tự claim LOCKED
    if re.search(r'Trạng\s*thái\s*hiện\s*tại:\s*LOCKED', artifact, re.IGNORECASE):
        errors.append("R3 🔴 Không được tự claim status=LOCKED trong manuscript")
    else:
        warnings.append("R3 ✅ Không tự claim LOCKED")

    # R4 — Nhãn DRAFT đủ
    # VÁ 04/10/2026 (soát từng cổng, G7-08 + G7-06): nhãn DRAFT bảo vệ KHUNG do máy sinh khi CHƯA có kết quả thật. Bộ
    # quét ô chưa soạn dùng chung với G8 (G7-AUTO-05/G8-AUTO-04) lại coi chính các dòng banner «DRAFT — BẢN NHÁP TỰ
    # ĐỘNG», «IMRAD SKELETON» là ô mẫu phải gỡ ⇒ đòi DRAFT vô điều kiện khiến bản thảo HOÀN THIỆN không bao giờ PASS.
    # Kết quả đã THẬT (results_final + G5/G6 đạt + tóm tắt G6 khớp — g7_quality_gate tính) ⇒ nhãn không còn bắt buộc.
    draft_count = artifact.count("DRAFT")
    if draft_count >= 2:
        warnings.append(f"R4 ✅ Nhãn DRAFT đủ ({draft_count} lần)")
    elif ket_qua_that:
        warnings.append("R4 ✅ Kết quả đã THẬT — bản thảo hoàn thiện không còn bắt buộc nhãn DRAFT")
    else:
        errors.append(f"R4 🔴 Thiếu nhãn DRAFT (chỉ {draft_count} lần — cần ≥ 2)")

    # R5 — Không hardcode kết quả thống kê dạng HR=0.xx (95%CI
    # VÁ 04/10/2026 (G7-08): mẫu cũ chỉ bắt «HR = 0.64 (95% CI» — lọt «HR 0,64; 95%CI», «cOR: 1,8 [95% CI»; khi kết quả
    # ĐÃ THẬT (results_final + G5/G6 đạt + đầu ra G6 khớp, do g7_quality_gate tính) thì chỉ còn là cảnh báo.
    fake_result = re.search(
        r'(?:HR|OR|RR|ARR|NNT|cOR)\s*[=:]?\s*\d+[.,]\d+\s*[;,(\[]\s*95\s*%\s*CI',
        artifact, re.IGNORECASE
    )
    if fake_result:
        # Cho phép nếu nằm ngay cạnh [CẦN KẾT QUẢ THẬT]
        ctx_start = max(0, fake_result.start() - 80)
        ctx_end   = min(len(artifact), fake_result.end() + 80)
        context   = artifact[ctx_start:ctx_end]
        if "[CẦN KẾT QUẢ THẬT" in context:
            warnings.append("R5 ✅ Placeholder kết quả có mẫu cú pháp — OK (nằm trong [CẦN KẾT QUẢ THẬT])")
        elif ket_qua_that:
            warnings.append("R5 ⚠ Có ước lượng thống kê trong bản thảo — kết quả đã THẬT (results_final + G5/G6 đạt); "
                            "đối chiếu từng số với đầu ra G6 trước khi nộp")
        else:
            errors.append("R5 🔴 Có kết quả thống kê hardcoded trong manuscript — xóa hoặc đổi thành [CẦN KẾT QUẢ THẬT]")
    else:
        warnings.append("R5 ✅ Không có kết quả thống kê hardcoded")

    # R6 — Ô [CẦN...] phải PHỦ ĐÚNG những phần chưa có dữ liệu
    #
    # ★ VÁ 2026-07-28 — QUY TẮC CŨ CÓ LOGIC NGƯỢC. Bản trước: "can_total >= 15 →
    # PASS, ngược lại → LỖI ĐỎ". Nghĩa là bản thảo càng NHIỀU chỗ trống càng dễ
    # qua, còn bản thảo ĐÃ HOÀN THIỆN (bác sĩ điền hết, sẵn sàng nộp) sẽ bị chính
    # guardrail CHẶN vì "chỉ 3 trường [CẦN...]". Một quy tắc liêm chính không được
    # phạt việc hoàn thành công việc.
    #
    # Điều R6 thật sự cần bảo vệ: mục KẾT QUẢ không được có nội dung khi chưa có
    # dữ liệu thật. Nay kiểm đúng điều đó, và ĐẾM (không phán) tổng số ô trống —
    # việc phán "còn trống bao nhiêu thì chưa được nộp" thuộc về g7_quality_gate.py,
    # nơi đọc bản thảo TỪ ĐĨA (kể cả phần bác sĩ viết tay).
    can_total   = len(re.findall(r'\[CẦN', artifact))
    can_results = len(re.findall(r'\[CẦN KẾT QUẢ THẬT', artifact))
    _results_sec = ""
    _i = artifact.find("## III. KẾT QUẢ")
    if _i >= 0:
        _j = artifact.find("## IV.", _i)
        _results_sec = artifact[_i:_j] if _j > _i else artifact[_i:]
    # Mục Kết quả có số liệu (dạng "n = 123", "45,6%", "p = 0,03") mà KHÔNG có ô
    # [CẦN KẾT QUẢ THẬT] nào → hoặc đã có kết quả thật (hợp lệ), hoặc ai đó điền số
    # vào skeleton mà không qua G6. Guardrail không phân biệt được → cảnh báo, và
    # g7_quality_gate đối chiếu với G6/results_final để kết luận.
    _has_numbers = bool(re.search(r'\b\d+[.,]\d+\s*%|\bn\s*=\s*\d+|\bp\s*[=<]\s*0[.,]\d+',
                                  _results_sec))
    if _results_sec and _has_numbers and "[CẦN KẾT QUẢ THẬT" not in _results_sec:
        # VÁ 04/10/2026 (G7-05): nói ĐÚNG phạm vi bộ chấm đối chiếu — bản cũ hứa «đối chiếu với G6» khi bộ chấm chỉ
        # đọc cờ results_final.
        warnings.append(
            "R6 ⚠ Mục KẾT QUẢ có số liệu và không còn ô [CẦN KẾT QUẢ THẬT] — "
            "g7_quality_gate.py kiểm tóm tắt G6 (G6_analysis_summary.json) từ ĐÚNG dataset đã khoá và N phân tích "
            "có trong Tóm tắt/Kết quả; từng ước lượng/KTC còn lại tác giả tự đối chiếu với đầu ra G6"
        )
    else:
        warnings.append(
            f"R6 ✅ {can_total} ô [CẦN...] ({can_results} là [CẦN KẾT QUẢ THẬT]) — "
            "đếm để theo dõi tiến độ, KHÔNG dùng làm điều kiện đạt/không đạt"
        )

    # R7 — Disclaimer
    if "cần bác sĩ kiểm chứng" in artifact.lower():
        warnings.append("R7 ✅ Có disclaimer")
    else:
        errors.append("R7 🔴 Thiếu disclaimer 'Cần bác sĩ kiểm chứng'")

    return errors, warnings


# ════════════════════════════════════════════════════════════════════════════
# 4. SINH NỘI DUNG MANUSCRIPT IMRAD
# ════════════════════════════════════════════════════════════════════════════

def _cite(pmids: list[str], limit: int = 3) -> str:
    """Tạo chuỗi trích dẫn dạng [1][2][3] từ danh sách PMIDs."""
    return "".join(f"[{i+1}]" for i in range(min(limit, len(pmids))))


def _cite_range(start: int, end: int) -> str:
    """Tạo chuỗi [start]...[end]."""
    return "".join(f"[{i}]" for i in range(start, end + 1))


def cau_khoang_trong_g7(khoang_trong: str, so_nguon: int, trich_dan: str) -> str:
    """Câu mở §2 Giới thiệu, nói đúng lượng bằng chứng mà lượt tìm G0 đếm được (25/12/2026). Câu cũ viết sẵn «Mặc dù có bằng
    chứng đáng kể trên thế giới» ở mọi bài, kể cả đề tài chỉ tìm được một tổng quan và đề tài không tìm được nguồn nào.
    Lời khai chỉ là một cụm danh từ («Khoảng trống ở tuyến xã và về cách đo») thì thêm «vẫn còn» để thành câu
    (27/12/2026)."""
    cau_dau = re.sub(r"\([^()]*\)", "", re.split(r"\.(?:\s|$)", khoang_trong, maxsplit=1)[0])
    if re.match(r"khoảng trống (?:ở|về|trong|tại)\b", khoang_trong, re.I) and not re.search(
            r"\b(?:là|còn|vẫn|nằm|chưa|thiếu|gồm|có)\b", cau_dau):
        khoang_trong = f"Vẫn còn {_ha_dau(khoang_trong)}"
    if so_nguon <= 0:
        return CTB.hoa_dau(khoang_trong)
    return (f"Mặc dù {'có bằng chứng đáng kể' if so_nguon >= 10 else 'đã có nghiên cứu'} trên thế giới{trich_dan}, "
            f"{_ha_dau(khoang_trong)}")


def _cite_gioi_thieu_2(pmids: list[str]) -> str:
    """Trích dẫn cho câu §2 Giới thiệu («Mặc dù có bằng chứng đáng kể trên thế giới…»); §1 đã trích [1]–[3].

    05/12/2026 (giả lập trọn vòng trước–sau): bản cũ `_cite(pmids[3:], 2)` luôn đánh số từ [1] nên câu §2 trích nhầm tài
    liệu 1–2 thay vì 4–5; khi ≤ 3 PMID nhãn «[CẦN PMID]» dính liền chữ «thế giới» (giả lập điền ô ⇒ «thế giớichưa có
    thông tin»). Nay: > 3 PMID ⇒ [4][5]; 1–3 PMID ⇒ §2 nói về CÙNG bằng chứng đã trích ở §1 nên dùng lại số đó; 0 PMID
    ⇒ nhãn có dấu cách đứng trước."""
    if len(pmids) > 3:
        return _cite_range(4, 3 + min(2, len(pmids) - 3))
    if pmids:
        return _cite(pmids, 3)
    return " [CẦN PMID]"


def nhom_bai_g0(pubmed_raw: dict[str, Any]) -> dict[str, set[str]]:
    """{PMID → các nhóm của lượt tìm G0 có bài đó}: ba nhóm mà câu đếm số nguồn nói tới, và nghiên cứu quan sát.

    25/12/2026: bài mà tên tự nói là đề cương hoặc mô tả thiết kế chưa có kết quả nên không là bằng chứng của nhóm nào.
    Bài PubMed gắn «thử nghiệm ngẫu nhiên» mà tên tự khai thiết kế quan sát thì vào nhóm quan sát: 18/59 bản thảo giả lập
    dẫn một nghiên cứu thuần tập hay cắt ngang cho câu đếm thử nghiệm."""
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    ra: dict[str, set[str]] = {}
    for nhom in ("sr_ma", "rct", "guideline", "observational"):
        for bai in pubmed_raw.get(nhom) or []:
            pid = str(bai.get("pmid") or "").strip() if isinstance(bai, dict) else ""
            if pid and not SDC.la_bai_de_cuong(bai.get("title")):
                quan_sat = nhom == "rct" and SDC.la_quan_sat_tu_khai(bai.get("title"))
                ra.setdefault(pid, set()).add("observational" if quan_sat else nhom)
    return ra


def trich_dan_gioi_thieu_g7(pmids: list[str], nhom_bai: Optional[dict[str, set[str]]],
                            dem: dict[str, int], quan_sat: bool = False) -> tuple[str, str]:
    """(trích dẫn của câu đếm số nguồn, trích dẫn của câu «bằng chứng trên thế giới») ở Giới thiệu.

    24/12/2026 (đọc bài thử nghiệm như phản biện): câu «ghi nhận 27 tổng quan hệ thống … và 70 thử nghiệm» dẫn ba PMID
    đứng đầu danh sách bất kể loại bài; 53/59 bản thảo giả lập dẫn một khảo sát cắt ngang hay một bài mô tả thiết kế
    cho câu nói về tổng quan và thử nghiệm. Nay câu đếm chỉ dẫn bài thuộc nhóm nó đếm: mỗi nhóm có số lớn hơn 0 lấy bài
    đứng đầu, rồi thêm theo thứ tự cho đủ ba; không bài nào đúng nhóm ⇒ không dẫn. Không có nhóm bài (gọi tay, hồ sơ
    cũ) ⇒ như trước.

    25/12/2026: câu sau nói «có bằng chứng» nên cũng chỉ dẫn bằng chứng. Trước đó nó lấy mọi bài còn lại: bài thử nghiệm
    nhắn tin dẫn một bài mô tả thiết kế và một khảo sát ý định dùng tin nhắn. Nay lấy bài đúng nhóm chưa dẫn, rồi tới
    nghiên cứu quan sát khi chính đề tài là nghiên cứu quan sát (`quan_sat`); hết thì dẫn lại bài của câu đếm."""
    if not nhom_bai:
        return _cite(pmids, 3), _cite_gioi_thieu_2(pmids)
    can = [n for n in ("sr_ma", "rct", "guideline") if dem.get(n, 0) > 0]
    dung = [i for i, p in enumerate(pmids, 1) if nhom_bai.get(str(p), set()) & set(can)]
    dau = [next((i for i in dung if n in nhom_bai[str(pmids[i - 1])]), 0) for n in can]
    chon: list[int] = []
    for i in dau + dung:
        if i and i not in chon and len(chon) < 3:
            chon.append(i)
    chon.sort()
    con_lai = [i for i in dung if i not in chon] + [
        i for i, p in enumerate(pmids, 1) if quan_sat and i not in dung and "observational" in nhom_bai.get(str(p), set())]
    con_lai = con_lai[:2] or chon[:2]
    return ("".join(f"[{i}]" for i in chon), "".join(f"[{i}]" for i in con_lai) or " [CẦN PMID]")


#: nơi làm của đề tài trong tên đề tài, và mọi chữ đứng sau nó («… tại Bệnh viện X theo KDIGO 2022»)
_NOI_CUA_DE_TAI = re.compile(r"\s+(?:tại|ở)\s+(?:(?i:khoa|phòng khám|bệnh viện|viện|trung tâm|trạm y tế|bộ môn|tỉnh|thành phố|"
                             r"quận|huyện)\s+[A-ZÀ-ỸĐ0-9]|Việt Nam\b).*$")


def bai_doi_chieu_g7(pmids: list[str], nhom_bai: Optional[dict[str, set[str]]], quan_sat: bool, toi_da: int = 3) -> list[int]:
    """Số thứ tự (từ 1) của bài đặt cạnh kết quả ở Bàn luận. 27/12/2026: ba bài đầu danh sách được chọn bất kể loại, đề tài
    cắt ngang được bảo so tỷ lệ của mình với một chương khuyến cáo dùng thuốc. Nay đề tài quan sát lấy nghiên cứu quan sát
    trước, đề tài can thiệp lấy thử nghiệm trước; hướng dẫn xếp sau cùng vì không có số liệu để so. Không biết loại bài ⇒ ba
    bài đầu."""
    if not nhom_bai:
        return list(range(1, min(toi_da, len(pmids)) + 1))
    thu_tu = ("observational", "sr_ma", "rct") if quan_sat else ("rct", "sr_ma", "observational")

    def hang(i: int) -> tuple[int, int]:
        nhom = nhom_bai.get(str(pmids[i - 1]), set())
        return next((k for k, n in enumerate(thu_tu) if n in nhom), len(thu_tu)), i

    return sorted(sorted(range(1, len(pmids) + 1), key=hang)[:toi_da])


def cau_so_nguon_g7(n_sr: int, n_rct: int, n_guideline: int = 0, chu_de: str = "", design_code: str = "") -> str:
    """Câu số nguồn bằng chứng của lượt tìm G0 (22/12/2026, L29: bản thảo từng in «Hiện có 0 tổng quan hệ thống/phân tích gộp
    và 1 thử nghiệm»). Loại có số bằng 0 nói là chưa ghi nhận TRONG lượt tìm đó, không nói «không có»."""
    loai = [(n_sr, "tổng quan hệ thống hoặc phân tích gộp"), (n_rct, "thử nghiệm ngẫu nhiên có đối chứng"),
            (n_guideline, "hướng dẫn thực hành hoặc khuyến cáo")]
    co = [f"{n} {ten}" for n, ten in loai if n > 0]
    khong = [ten for n, ten in loai[:2] if n <= 0]
    if design_code in ("prediction", "diagnostic", "qualitative"):
        # 24/12/2026: câu hỏi dự báo, chẩn đoán, định tính không trả lời bằng thử nghiệm ngẫu nhiên — «chưa ghi nhận thử
        # nghiệm ngẫu nhiên» không phải khoảng trống của loại câu hỏi này
        khong = [ten for ten in khong if ten != loai[1][1]]
        if n_rct <= 0 and not co and not khong:
            khong = [loai[0][1]]
    # 27/12/2026: «ghi nhận 1 thử nghiệm … về thực trạng … tại Bệnh viện X theo KDIGO 2022» là câu sai sự thật — bài tìm được
    # không làm ở đó
    chu_de = _NOI_CUA_DE_TAI.sub("", str(chu_de or ""))
    ve = f"về {_ha_dau_giua_cau(chu_de)}" if chu_de.strip() else "về chủ đề"
    if not co:
        return "Lượt tìm tài liệu của nghiên cứu này chưa ghi nhận " + " hay ".join(khong) + f" nào {ve}"
    return (f"Lượt tìm tài liệu của nghiên cứu này ghi nhận {_noi_va(co)} {ve}"
            + (f", chưa ghi nhận {' hay '.join(khong)}" if khong else ""))


#: dấu vết nội bộ trong lời khai đã chốt (mã sổ, khoá máy, lời ghi quyết định) — người đọc bài báo không tra được
_DAU_VET_NOI_BO = (
    (re.compile(r"\b[Tt]heo G\d+_[A-Z_]+(?:\.md)?\s*(?:\([^()\n]*\))?\s*:?\s*"), ""),
    # chỗ trỏ khoá máy: cả cụm trong ngoặc trước, rồi cụm nối đuôi câu — không ăn dấu đóng ngoặc của cụm bao ngoài. CI
    # 22/12/2026 (đồng thuận hai phương pháp đo): nguồn cỡ mẫu «… Lu 2016 (PMID …) khai ở gate_params.G1…» vào thẳng Phương
    # pháp, G8-AUTO-04 chặn; bản đầu chỉ biết cụm «đã chốt ở»
    (re.compile(r"\s*\((?:[—–]\s*)?(?:(?:đã )?(?:chốt|khai|ghi|nêu|xem)\s+(?:ở|tại|trong)\s+)?`?gate_params(?:\.\w+)*`?\)"), ""),
    (re.compile(r"\s*[—–;,-]?\s*(?:đã )?\b(?:chốt|khai|ghi|nêu|xem)\s+(?:ở|tại|trong)\s+`?gate_params(?:\.\w+)*`?"), ""),
    (re.compile(r"\s*\(tools/[\w/]+\.py\)"), ""),
    (re.compile(r"\s*\*\(G\d+ — đã chốt\)\*"), ""),
    (re.compile(r"[Cc]hủ nhiệm chọn [^:\n]{0,80}nguyên văn «[^»\n]*»[^:\n]{0,40}:\s*"), ""),
    (re.compile(r"\s*\(mục \d+(?:\.\d+)*(?:(?:,| và) \d+(?:\.\d+)*)*(?: đề cương| sổ tiến độ| sổ quyết định)?\)"), ""),
    # 22/12/2026 (L37, đọc trọn bản thảo diễn tập BTM). «G1–G5» cũng là phân độ eGFR của KDIGO ⇒ chỉ gỡ khi đi liền động
    # từ/cụm của quy trình (chốt, khoá, tính, thống nhất với…), không gỡ «(G3)» hay «ở G3a» đứng riêng
    (re.compile(r";\s*[^;.\n]{0,60}\bnhư gate_params(?:\.\w+)*"), ""),
    (re.compile(r"\s*\(xem G\d+_[A-Z_]+(?:\.md)?\)"), ""),
    (re.compile(r"\s*\(chi tiết xem (?:Bảng S1 — )?G3 checkpoint\)"), ""),
    (re.compile(r"\b((?:đã )?(?:chốt|khoá|khóa|duyệt))\s+(?:ở|tại)\s+(?:cổng\s+)?G(?:10|\d)\b(?!\s?[–-]\s?G?\d)"), r"\1"),
    (re.compile(r"\b((?:[Kk]hoá|[Kk]hóa|[Cc]hốt) SAP)\s+(?:ở|tại)\s+(?:cổng\s+)?G4\b"), r"\1"),
    (re.compile(r"\b([Cc]ỡ mẫu) (?:đã )?tính ở G3\b"), r"\1 đã tính"),
    (re.compile(r"\bthống nhất với G3\b"), "thống nhất với cách tính cỡ mẫu"),
    (re.compile(r"\((thiết kế theo độ chính xác), G3\)"), r"(\1)"),
    (re.compile(r"\(G4, (khoá|khóa) (\d{4}-\d{2}-\d{2})\)"), r"(\1 \2)"),
    (re.compile(r"\(G1, xem (§\d+[a-z]?)\)"), r"(xem \1)"),
    (re.compile(r",?\s*đo bằng trường [a-z][a-z0-9]*(?:_[a-z0-9]+)+"), ""),
    (re.compile(r",\s*tệp `[\w.-]+`(?:,\s*dòng `\w+`)?"), ""),
    # 22/12/2026 (đọc bản thảo diễn tập C1a): ghi chú làm việc của chủ nhiệm trong lời khai G0/G1 — việc còn treo, việc PI
    # sẽ ghi, dấu đính chính, mã điểm quyết định, số mục và số bảng của đề cương
    (re.compile(r"(?:(?<=\. )|^)Còn treo:.*?\.(?=\s+[A-ZÀ-ỸĐ]|\s*$)\s*", re.M), ""),
    (re.compile(r";\s*PI ghi (?:[^.;\n]|\.(?=\d))*"), ""),
    (re.compile(r"\s*\((?:\d{4}-\d{2}-\d{2}, )?xem G\d+_[A-Z_]+(?:\.md)?\)"), ""),
    (re.compile(r"\s*[—,]?\s*§\d+ G\d+_[A-Z_]+(?:\.md)?"), ""),
    (re.compile(r"(?:Đính|đính) chính \d{4}-\d{2}-\d{2}:\s*"), "Trong nước, "),
    (re.compile(r"Phát biểu tính mới đã hạ đúng mức:\s*"), "Tính mới của nghiên cứu: "),
    (re.compile(r"\b[Tt]heo đề cương §\d+(?:\.\d+)*(?:[–,-]\s?\d+(?:\.\d+)*)*:\s*"), ""),
    (re.compile(r"\s*[—–-]\s*quyết định (?:của )?PI \d{1,2}/\d{1,2}/\d{4}(?:, DP-G\d+-\d+)?(?: phương án \(\w+\))?"), ""),
    (re.compile(r";?\s*DP-G\d+-\d+(?:/DP-G\d+-\d+)*(?: phương án \(\w+\))?"), ""),
    (re.compile(r"\s*\(SAP AMENDMENT(?: \([^()\n]*\))?\)"), ""),
    (re.compile(r"\s*\(PHẦN \d+\)"), ""),
    (re.compile(r"`?tools/[\w/]+\.py`?,\s*"), ""),
    (re.compile(r"\b((?:mô hình|phân tích) chính) §\d+[a-z]?(?=[).,;])"), r"\1"),
    (re.compile(r"\s*\(đề cương (?:§|mục |Phụ lục )?[A-Z]?\.?\d+(?:\.\d+)*(?:, (?:§|Bảng |Mục tiêu |kịch bản \()?\d+(?:\.\d+)*\)?)*\)"),
     ""),
    (re.compile(r";\s*(?:Bảng|mục|§)\s?\d+(?:\.\d+)* đề cương(?=\))"), ""),
    (re.compile(r"\s*(?:[—,;]|\b(?:ở|theo|đúng))\s*(?:đúng )?(?:mục|§) ?\d+(?:\.\d+)+ đề cương"), ""),
    (re.compile(r"\s*(?:ở|theo) đề cương \d+(?:\.\d+)+(?=[:),;. ])"), ""),
    (re.compile(r",\s*mục \d+(?:\.\d+)+(?=\))"), ""),
    (re.compile(r"\s*[^.\n]{0,60}đã tra một phần qua [^.\n]{0,40}\."), ""),
    (re.compile(r"\bdry-run F\d+–F\d+"), "chạy thử quy trình"),
    (re.compile(r"\bdry-run\b"), "buổi chạy thử"),
)


#: từ viết hoa cả chữ để nhấn mạnh trong lời khai («KHÔNG tính», «CÓ SẴN», «THẤP») — bài báo viết thường. Chỉ nhận từ có
#: nguyên âm mang dấu (chữ viết tắt tiếng Việt không có: BHYT, HIS, KTC, ĐTĐ, ĐLC) và các từ không dấu hay gặp
_NHAN_MANH_RE = re.compile(r"(?<![\w-])(?=[A-ZÀ-ỸĐ]{2})(?:[A-ZĐ]*[ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ][A-ZÀ-ỸĐ]*"
                           r"|CAO|LUÔN|SAU|CHUNG|TRONG|CHO|KHI|QUA|HAY|THEO|NHAU|NGAY|XA|ĐO|SAI|" + CTB.VE_KHONG_DAU
                           + r")(?![\w-])")


def _khoang_o_can(van: str) -> list:
    """[(đầu, cuối)] của các ô «[CẦN …]»/«[CẦN KẾT QUẢ THẬT …]», kể cả ô nhiều dòng và ô có ngoặc vuông lồng bên trong."""
    ra, i = [], van.find("[CẦN")
    while i >= 0:
        sau, j = 0, i
        while j < len(van):
            sau += {"[": 1, "]": -1}.get(van[j], 0)
            j += 1
            if sau == 0:
                break
        ra.append((i, j))
        i = van.find("[CẦN", j)
    return ra


def ha_chu_nhan_manh_g7(van: str) -> str:
    """Chữ hoa nhấn mạnh trong văn xuôi ⇒ chữ thường; đầu câu giữ hoa chữ cái đầu. Không đụng tiêu đề, bảng, ô «[CẦN…]»,
    đoạn trong backtick, dòng chỉ dẫn, danh mục tài liệu và cụm từ năm chữ hoa liền nhau (tên văn bản)."""
    bo = _khoang_o_can(van) + [m.span() for m in re.finditer(
        r"`[^`\n]*`|(?:[A-ZÀ-ỸĐ]{2,} ){4,}[A-ZÀ-ỸĐ]{2,}|^[ \t]*(?:[|#!>]|```)[^\n]*", van, re.M)]
    if m := re.search(r"^## TÀI LIỆU THAM KHẢO.*?(?=^## |\Z)", van, re.M | re.S):
        bo.append(m.span())

    def _ha(m: Any) -> str:
        if any(a <= m.start() < b for a, b in bo):
            return m.group(0)
        if not m[0].isascii() and CTB.giu_hoa_viet_tat(van, m.start(), m[0]):
            return m.group(0)
        truoc = van[:m.start()].rstrip(" *«“\"(")
        w = m.group(0).lower()
        return CTB.hoa_dau(w) if not truoc or truoc[-1] in ".!?\n" else w

    return _NHAN_MANH_RE.sub(_ha, van)


#: mốc thời gian trong lời khai: 2027-03 · 2027-03-15 · 15/03/2027 · 3/2027 · «tháng 3 năm 2027» · năm đứng lẻ
_MOC_THOI_GIAN = re.compile(r"(?<![\d/.,])(?:(?P<n1>20\d\d)-(?P<t1>0[1-9]|1[0-2])(?:-[0-3]\d)?"
                            r"|(?:[0-3]?\d/)?(?P<t2>0?[1-9]|1[0-2])(?:/|\s+năm\s+)(?P<n2>20\d\d)|(?P<n3>20\d\d))(?![\d/])")
_NOI_KE_HOACH = re.compile(r"dự kiến|chỉ bắt đầu sau|\bsẽ\b", re.I)
#: vế nói về dữ liệu ĐÃ CÓ (cửa sổ hồ sơ hồi cứu, đợt thu thập gốc): khoảng thời gian của dữ liệu, không phải của việc thu thập
_NOI_DU_LIEU_CO_SAN = re.compile(r"dữ liệu|hồ sơ|bệnh án|thu thập gốc|sổ đăng ký", re.I)
_DONG_TU_THU_THAP = {"RETROSPECTIVE_SECONDARY_DATA": "Trích số liệu", "NOT_APPLICABLE": "Thực hiện nghiên cứu"}


def _thang_cuoi_g7(ve: str) -> tuple[int, int]:
    """(năm, tháng) muộn nhất nêu trong một vế; năm đứng lẻ tính là tháng 1; không có mốc ⇒ (0, 0)."""
    return max(((int(m["n1"] or m["n2"] or m["n3"]), int(m["t1"] or m["t2"] or 1)) for m in _MOC_THOI_GIAN.finditer(ve)),
               default=(0, 0))


def thoi_gian_that_g7(out_dir: Path) -> tuple[Optional[dict], str]:
    """Ngày thu thập THẬT chủ nhiệm khai ở `gate_params.G5.thoi_gian_thu_thap`: ({"tu", "den"[, "tuyen_den"]} kiểu ngày, "")
    hoặc (None, lý do). `tuyen_den` (tuỳ chọn) là ngày tuyển người cuối cùng."""
    gp = _doc_meta_g7(Path(out_dir)).get("gate_params")
    g5 = gp.get("G5") if isinstance(gp, dict) and isinstance(gp.get("G5"), dict) else {}
    khai = g5.get("thoi_gian_thu_thap")
    if not isinstance(khai, dict) or not khai:
        return None, "chưa khai"
    try:
        moc = {k: datetime.strptime(str(khai.get(k)), "%Y-%m-%d").date()
               for k in ("tu", "den", *(("tuyen_den",) if khai.get("tuyen_den") else ()))}
    except ValueError:
        return None, "ngày phải ghi YYYY-MM-DD"
    if not moc["tu"] <= moc.get("tuyen_den", moc["den"]) <= moc["den"]:
        return None, "ngày kết thúc trước ngày bắt đầu"
    return moc, ""


def cau_thoi_gian_g7(out_dir: Path) -> Optional[str]:
    """Câu thời gian của bản thảo khi đã có kết quả G6, hoặc None = lời đề cương dùng được nguyên văn.

    22/12/2026: bản thảo diễn tập in «Dự kiến từ tháng 12/2026 đến tháng 12/2028» — kế hoạch viết như việc đã làm (STROBE
    2007 mục 5 đòi ngày thật). 24/12/2026: chỉ dò chữ «dự kiến» thì khoảng trơn «2027-03 đến 2028-03» vẫn lọt ở mọi bài giả
    lập, dù dữ liệu đã khoá từ trước ngày bắt đầu; ngày thật đã khai cũng bị bỏ qua. Nay: đã khai ngày thật ⇒ luôn dùng; chưa
    khai mà lời đề cương nói dự kiến hoặc nêu mốc muộn hơn tháng khoá dữ liệu ⇒ ô chờ nêu đúng khoá. Vế nói về dữ liệu có sẵn
    (cửa sổ hồ sơ hồi cứu) được giữ và đứng trước."""
    out_dir = Path(out_dir)
    if not (out_dir / "G6_analysis_summary.json").exists():
        return None
    meta = _doc_meta_g7(out_dir)
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g1, g2 = (gp.get(g) if isinstance(gp.get(g), dict) else {} for g in ("G1", "G2"))
    ve = [c.strip() for c in re.split(r"(?<=[.])\s+(?=[A-ZÀ-ỸĐ])|;\s+",
                                      str(meta.get("study_period") or g1.get("study_period") or "")) if c.strip()]
    co_san = [c for c in ve if _NOI_DU_LIEU_CO_SAN.search(c) and not _NOI_KE_HOACH.search(c)]
    moc, _ = thoi_gian_that_g7(out_dir)
    if moc is None:
        try:
            khoa = datetime.strptime(str(G7Q._read_json(out_dir / "DATA_LOCK_manifest.json").get("lock_date")), "%Y-%m-%d")
        except ValueError:
            khoa = datetime.now()
        chua = [c for c in ve if _NOI_KE_HOACH.search(c) or _thang_cuoi_g7(c) > (khoa.year, khoa.month)]
        if not chua:
            return None
        co_san, giu = [c for c in co_san if c not in chua], [c for c in ve if c not in chua and c not in co_san]
        that = ("[CẦN — thời gian thu thập THỰC TẾ, từ ngày đến ngày: khai gate_params.G5.thoi_gian_thu_thap; đề cương mới chỉ "
                "ghi thời gian dự kiến]")
    else:
        giu = [c for c in ve if c not in co_san and not _NOI_KE_HOACH.search(c) and _thang_cuoi_g7(c) == (0, 0)]
        dong_tu = _DONG_TU_THU_THAP.get(str(g2.get("recruitment_mode") or "").upper(),
                                        "Trích số liệu" if co_san else "Thu thập số liệu")
        that = (f"{dong_tu} từ ngày {moc['tu']:%d/%m/%Y} đến ngày {moc['den']:%d/%m/%Y}"
                + (f", tuyển người tham gia đến ngày {moc['tuyen_den']:%d/%m/%Y}" if "tuyen_den" in moc else "") + ".")
    if co_san:
        that = "; ".join([*(c.rstrip(".") for c in co_san), that if that.startswith("[") else _ha_dau(that)])
    return " ".join([that, *giu])


def thoi_gian_thu_thap_g7(van: str, out_dir: Path) -> str:
    """Thay lời thời gian của đề cương còn nằm trong bản thảo bằng câu của `cau_thoi_gian_g7` (22/12/2026). Lời đề cương quá
    ngắn («2027») không thay theo chữ: sẽ sửa nhầm năm của tài liệu tham khảo; ô thời gian đã lấy câu đúng ngay từ nguồn
    (`lap_o_da_chot_g7`)."""
    moi = cau_thoi_gian_g7(out_dir)
    if moi is None:
        return van
    meta = _doc_meta_g7(Path(out_dir))
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    ke_hoach = str(meta.get("study_period") or (gp.get("G1") or {}).get("study_period") or "").strip()
    # câu mới có thể mang nguyên một vế của lời cũ (cửa sổ dữ liệu) ⇒ che câu đã đặt để không thay chồng
    giu = {f"\x00{i}\x00": x for i, x in enumerate(dict.fromkeys((moi, moi.rstrip("."), _ha_dau(moi), _ha_dau(moi).rstrip("."))))}
    for dau, x in giu.items():
        van = van.replace(x, dau)

    def _dat(m: "re.Match[str]") -> str:
        """Câu mới theo chỗ đứng: sau đó còn dấu câu hay còn vế thì không mang dấu chấm riêng; đứng giữa câu thì hạ chữ đầu."""
        truoc, sau = m.string[:m.start()].rstrip(" "), m.string[m.end():]
        cau = moi if not sau.strip() or (sau[0].isspace() and not sau.lstrip()[:1].islower()) else moi.rstrip(".")
        return cau if not truoc or truoc[-1] in ".:*(\n" else _ha_dau(cau)

    for cu in dict.fromkeys((ke_hoach, ke_hoach.rstrip("."), _gop_mot_dong(ke_hoach), _gop_mot_dong(ke_hoach).rstrip("."))):
        if len(cu) >= 12:
            van = re.sub(re.escape(cu), _dat, van)
    for dau, x in giu.items():
        van = van.replace(dau, x)
    return van.replace(":* Thu thập số liệu từ ngày", ":* Từ ngày")


def bo_dau_vet_noi_bo_g7(van: str) -> str:
    """Bỏ dấu vết nội bộ khỏi bản thảo (22/12/2026, L29) — chỉ bỏ phần trỏ sổ/khoá máy, giữ nguyên nội dung khoa học. Phần
    còn sót bị `g8_quality_gate.manuscript_residues` báo «chưa soạn» (G7-AUTO-05). Số bảng của đề cương còn lại trong câu
    văn thì ghi rõ là của đề cương (27/12/2026)."""
    for mau, thay in _DAU_VET_NOI_BO:
        van = mau.sub(thay, van)
    # khối Kết quả mang tên biến ở dòng tiêu đề/bảng (cổng đối chiếu theo mã) — đã gọn ở `gan_ten_bien`
    return "\n".join(d if d.startswith(("|", "**`", "!", "#")) else
                     QDSK.NHAC_BANG_DE_CUONG.sub(QDSK.ghi_cua_de_cuong, bo_ngoac_ten_may_g7(d))
                     for d in van.split("\n"))


#: «…luận văn..», «…chẩn đoán.; MT2», «…làm UACR).).» — nối lời khai đã có dấu chấm vào khung câu (22/12/2026, L38)
_DAU_CAU_NOI = (
    (re.compile(r"(?<![.\w/])(v\.v)\.{2}(?!\.)"), r"\1."),
    (re.compile(r"(?<=[^\s./\\])(?<!v\.v)\.\.(?![./\w])"), "."),
    (re.compile(r"(?<!\bal)(?<!v\.v)(?<!\bcs)\.(?=[;,](?:\s|$))"), ""),
    (re.compile(r"(?<!\bal)(?<!v\.v)(?<!\bcs)\.\)(?=\.(?:\s|$)|\)\.)"), ")"),
)


def gop_canh_bao_lap_g7(van: str) -> str:
    """Ô «[CẦN THỐNG KÊ VIÊN — …]» đứng riêng một dòng và GIỐNG HỆT nhau chỉ giữ lần đầu, kèm số lần áp dụng (22/12/2026,
    L42: bản thảo C1a in cùng một cảnh báo số cụm dưới 20 bảng — thống kê viên phải trả lời 20 lần một câu)."""
    dong = van.split("\n")
    dem: dict[str, int] = {}
    for d in dong:
        if d.startswith("[CẦN THỐNG KÊ VIÊN — ") and d.rstrip().endswith("]"):
            dem[d.rstrip()] = dem.get(d.rstrip(), 0) + 1
    ra: list[str] = []
    da_in: set = set()
    for d in dong:
        k = d.rstrip()
        if dem.get(k, 0) > 1:
            if k in da_in:
                continue
            da_in.add(k)
            d = f"{k[:-1]} — áp dụng cho mọi ước lượng phía sau có cùng cảnh báo này]  "
        ra.append(d)
    return "\n".join(ra)


def don_dau_cau_g7(van: str) -> str:
    """Dọn dấu câu trùng do nối lời khai vào khung câu; bỏ câu lặp nguyên văn trong cùng một đoạn văn xuôi. Không đụng dòng bảng,
    khối mã, chỉ dẫn, danh mục tài liệu tham khảo và đoạn trong backtick."""
    def _doan(d: str) -> str:
        phan = re.split(r"(`[^`]*`|https?://\S+)", d)
        for i in range(0, len(phan), 2):
            for mau, thay in _DAU_CAU_NOI:
                phan[i] = mau.sub(thay, phan[i])
        d = re.sub(r"(?<=`)\)\.\.(?!\.)", ").", "".join(phan))
        d = re.sub(r"(?<=\]\. )[a-zà-ỹđ](?=[a-zà-ỹ])", lambda m: m.group(0).upper(), d)  # câu mở sau số trích
        cau = re.split(r"(?<=[.!?]) (?=[A-ZÀ-ỸĐ*(])", d)
        co: set = set()
        giu = []
        for c in cau:
            k = c.strip()
            if len(k) >= 40 and k in co:
                continue
            co.add(k)
            giu.append(c)
        return " ".join(giu) + ("  " if d.endswith("  ") and giu and not giu[-1].endswith("  ") else "")

    ra, trong_ma, tltk = [], False, False
    for d in van.split("\n"):
        if d.startswith("```"):
            trong_ma = not trong_ma
        if d.startswith("## "):
            tltk = d.startswith("## TÀI LIỆU THAM KHẢO")
        ra.append(d if trong_ma or tltk or not d.strip() or d.lstrip().startswith(("|", "#", "!", ">")) else _doan(d))
    return "\n".join(ra)


def tltk_da_xac_minh_g7(out_dir: Path, study: str) -> dict[str, str]:
    """{PMID: dòng Vancouver} đã xác minh của đề tài: biên nhận metadata A12, rồi danh mục của đề cương nộp hội đồng (thắng
    khi trùng — đã qua kiểm định dạng, rút bài, nội dung). Tệp vắng/hỏng ⇒ bỏ nguồn đó."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    ra: dict[str, str] = {}
    try:
        import run_g10_assemble as G10  # noqa: PLC0415

        md = json.loads((Path(out_dir) / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8")).get("metadata") or {}
        ra.update({str(k): d for k, v in md.items() if (d := G10._vancouver(str(k), v))})
    except (OSError, ValueError, AttributeError, ImportError):
        pass
    try:
        tach = DMT.tach_tltk((Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        tach = None
    for d in (tach[0].values() if tach else ()):
        m = re.search(r"\bPMID:?\s*(\d{6,9})", d)
        if m:
            ra[m.group(1)] = d.strip()
    return ra


_DONG_TLTK_RE = re.compile(r"\[(\d+)\]\s+(.*)")


def bo_sung_tltk_g7(van: str, out_dir: Path, study: str) -> tuple[str, list[str]]:
    """Danh mục tài liệu tham khảo của bản thảo từ nguồn đã xác minh (22/12/2026, L39: bản thảo diễn tập in «[Tác giả] et
    al.» cả 10 mục và 11 PMID trích trong thân không có trong danh mục, dù đề cương nộp đã có đủ dòng Vancouver).

    Dòng `[n] …PMID:x…` có bản đã xác minh ⇒ thay trọn dòng (giữ số). PMID trích trong thân mà danh mục chưa có ⇒ thêm vào
    cuối. Trả (văn bản, PMID trích mà chưa có nguồn xác minh — người viết phải tự điền)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    co = tltk_da_xac_minh_g7(out_dir, study)
    dong = van.split("\n")
    dau = next((i for i, d in enumerate(dong) if d.startswith("## TÀI LIỆU THAM KHẢO")), None)
    if dau is None:
        return van, []
    cuoi = next((j for j in range(dau + 1, len(dong)) if dong[j].startswith(("## ", "---"))), len(dong))
    da_co: set = set()
    so_cuoi, vi_tri = 0, dau + 1
    for i in range(dau + 1, cuoi):
        m = _DONG_TLTK_RE.match(dong[i])
        if not m:
            continue
        so_cuoi, vi_tri = max(so_cuoi, int(m.group(1))), i + 1
        ma = DMT.pmid_cua_van_ban(m.group(2))
        da_co.update(ma)
        if len(ma) == 1 and ma[0] in co:
            dong[i] = f"[{m.group(1)}] {co[ma[0]]}"
    than = "\n".join(d for d in dong[:dau])
    thieu = [p for p in dict.fromkeys(x for m in DMT._PMID.finditer(than) for x in re.findall(r"\d{6,9}", m.group(1)))
             if p not in da_co]
    them = [p for p in thieu if p in co]
    dong[vi_tri:vi_tri] = [f"[{so_cuoi + k}] {co[p]}" for k, p in enumerate(them, 1)]
    return _doi_so_trich_de_cuong_g7("\n".join(dong), out_dir, study), [p for p in thieu if p not in co]


_TRICH_DE_CUONG_RE = re.compile(r"\s*\[ĐC:([\d,–\s-]+)\]")


def _doi_so_trich_de_cuong_g7(van: str, out_dir: Path, study: str) -> str:
    """`[ĐC:n]` (số trích của đề cương nộp, do `_cau_de_cuong_g7` đặt) ⇒ số `[m]` của danh mục bản thảo; tài liệu chưa có
    trong danh mục thì thêm cuối. Số không có dòng ở đề cương ⇒ bỏ dấu (không đặt trích dẫn trỏ vào chỗ trống)."""
    import danh_muc_trich_dan as DMT  # noqa: PLC0415

    if "[ĐC:" not in van:
        return van
    try:
        tach = DMT.tach_tltk((Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        tach = None
    nguon = tach[0] if tach else {}
    dong = van.split("\n")
    dau = next((i for i, d in enumerate(dong) if d.startswith("## TÀI LIỆU THAM KHẢO")), None)
    if dau is None:
        return _TRICH_DE_CUONG_RE.sub("", van)
    cuoi = next((j for j in range(dau + 1, len(dong)) if dong[j].startswith(("## ", "---"))), len(dong))
    so: dict[str, int] = {}
    vi_tri = dau + 1
    for i in range(dau + 1, cuoi):
        if m := _DONG_TLTK_RE.match(dong[i]):
            vi_tri = i + 1
            for k in (*DMT.pmid_cua_van_ban(m.group(2)), _gop_mot_dong(m.group(2)).strip()):
                so.setdefault(k, int(m.group(1)))
    them: list = []

    def _doi(m: Any) -> str:
        ds: set = set()
        for x in re.split(r"\s*,\s*", m.group(1).strip()):
            a, _, b = re.sub(r"\s*[–-]\s*", "-", x).partition("-")
            for n in range(int(a), int(b or a) + 1) if a.isdigit() and (b or a).isdigit() else ():
                d = _gop_mot_dong(nguon.get(n) or "").strip()
                if not d:
                    continue
                khoa = (DMT.pmid_cua_van_ban(d) or [d])[0]
                if khoa not in so:
                    so[khoa] = max(so.values(), default=0) + 1
                    them.append(f"[{so[khoa]}] {d}")
                ds.add(so[khoa])
        return f" [{', '.join(map(str, sorted(ds)))}]" if ds else ""

    than = [d if "[ĐC:" not in d else _TRICH_DE_CUONG_RE.sub(_doi, d) for d in dong]
    than[vi_tri:vi_tri] = them
    return "\n".join(than)


def _dong_phoi_nhiem_g7(pn: list, ma_tk: str) -> str:
    """Dòng phơi nhiễm hoặc can thiệp lấy từ ma trận biến số; hai hàng của cùng một biến chỉ in một lần. 27/12/2026: «nhóm
    nhận tin nhắn SMS (nguồn: danh sách ngẫu nhiên)» là lời của bảng biến số; bài thử nghiệm nói người tham gia được xếp
    nhóm theo đâu."""
    noi = ", xếp theo {}" if ma_tk == "rct" else " (nguồn: {})"
    return "\n".join(dict.fromkeys(
        f"- `{r.get('bien')}` — {r.get('khai_niem')}{noi.format(r.get('cong_cu'))}" for r in pn))


def lap_o_da_chot_g7(van: str, out_dir: Path, study: str) -> tuple[str, list[str]]:
    """Thay ô «[CẦN …]» hỏi lại điều ĐÃ CHỐT bằng chính quyết định đó; ô chưa có quyết định giữ nguyên.

    16/11/2026 (giả lập trọn vòng đề tài thuần tập — bác sĩ: «Hãy hoàn thiện vấn đề giả lập»): 14 ô bản thảo hỏi lại G1
    (mục tiêu, cơ sở, thời gian, tiêu chí nhận/loại, phơi nhiễm, kết cục chính/phụ, định nghĩa biến cố) và SAP (phương
    pháp chính §4, dữ liệu thiếu §6, phần mềm §10), cộng G2 (đăng ký) và G0 (giả thuyết). Nguồn chung với G10:
    `tools/quyet_dinh_da_chot.py`. Văn bản nộp tạp chí KHÔNG mang nhãn nguồn — nguồn ghi ở checkpoint
    (`o_lay_tu_quyet_dinh_da_chot`). Trả (văn bản mới, danh sách ô đã lấp)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g0, g1, g2 = (gp.get(g) if isinstance(gp.get(g), dict) else {} for g in ("G0", "G1", "G2"))
    import hop_dong_sap as HD  # noqa: PLC0415

    hd = _hop_dong_sap(Path(out_dir), study)  # SAP đã khoá — qua hợp đồng máy đọc, không dò chữ SAP
    mt = QD.ma_tran(Path(out_dir), study)

    def ds(v: Any) -> str:
        if isinstance(v, (list, tuple)):
            return "; ".join(str(x).strip() for x in v if QD.co_noi_dung(x))
        return str(v).strip() if QD.co_noi_dung(v) else ""

    po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), dict) else {}
    muc_tieu = _ghep_muc_tieu(g1.get("objectives"))
    co_so = ds(g1.get("setting"))
    thoi_gian = cau_thoi_gian_g7(Path(out_dir)) or ds(g1.get("study_period"))
    phoi = ds(g1.get("intervention_or_exposure")) or "; ".join(
        f"{r.get('khai_niem')} (`{r.get('bien')}`)" for r in mt if r.get("vai_tro") == "phoi_nhiem")
    # 27/12/2026: «Không can thiệp. Biến giải thích: …» — bước rút gọn Tóm tắt chỉ giữ vế đầu, bài thành «Phơi nhiễm: Không
    # can thiệp»; loại nghiên cứu đã nêu ở dòng Thiết kế nên chỉ giữ vế nêu yếu tố
    phoi = re.sub(r"^Không (?:có )?can thiệp[.;]\s+(?=\S)", "", phoi)
    kc_sap = HD.nhan(hd, 2, "Kết cục chính")
    # 23/11/2026: G1 đã khai danh sách kết cục phụ (kể cả rỗng = không có) là quyết định đã chốt — không lùi về dòng
    # «Kết cục phụ 1/2» của SAP (SAP định tính từng mang ô chờ ở đó ⇒ bản thảo chép «chưa có thông tin»)
    kc_phu = ds(g1.get("secondary_outcomes")) if isinstance(g1.get("secondary_outcomes"), list) else "; ".join(
        v for v in (HD.nhan(hd, 2, "Kết cục phụ 1"), HD.nhan(hd, 2, "Kết cục phụ 2")) if v)
    dinh_nghia = ds(po.get("measure"))
    bien_kc = next((r.get("bien") for r in mt if r.get("vai_tro") == "ket_cuc_chinh"), None)
    pn = [r for r in mt if r.get("vai_tro") == "phoi_nhiem"]
    ma_tk = GC.resolve_design_code(Path(out_dir))[0]
    dong_phoi = _dong_phoi_nhiem_g7(pn, ma_tk)
    if len(pn) == 1 and phoi and ma_tk in ("cohort", "case_control", "cross_sectional"):
        # 27/12/2026 (STROBE 6a, 7, 16b): bài chỉ in tên phơi nhiễm, không in định nghĩa đã chốt ở G1 («≥ 12 tháng, ≥ 80%
        # số ngày có thuốc») và không nói so với ai
        if _ha_dau(phoi).casefold() != str(pn[0].get("khai_niem") or "").strip().casefold():
            dong_phoi = (f"- `{pn[0].get('bien')}` — {pn[0].get('khai_niem')}; định nghĩa: {_ha_dau(phoi).rstrip('. ')}; "
                         f"nguồn: {_ha_dau(str(pn[0].get('cong_cu') or ''))}")
        if so_voi := _gia_tri_chot(g1.get("comparator")):
            dong_phoi += f"\n- Nhóm so sánh: {_ha_dau(so_voi)}"
    if not dong_phoi and phoi:  # 16/11/2026: ma trận không có dòng phơi nhiễm (mô tả/dự báo/định tính) ⇒ dùng G1 đã chốt
        dong_phoi = f"- {phoi}"
    dong_kc = (f"- `{bien_kc}` — {ds(po.get('name'))}; định nghĩa: {dinh_nghia}; thời điểm: {ds(po.get('timepoint'))}"
               if bien_kc and ds(po.get("name")) else "")
    gia_thuyet = ds(g0.get("hypothesis_h1"))
    dang_ky = ""
    if g2.get("registration_required") is False:
        dang_ky = "Không đăng ký — không bắt buộc với nghiên cứu này (đã chốt ở hồ sơ đạo đức)"
    elif QD.co_noi_dung(g2.get("registration_id")):
        dang_ky = f"{g2.get('registration_registry') or ''} {g2['registration_id']}".strip()
    cap = [
        ("tieu_de", "[CẦN — tiêu đề ngắn gọn ≤ 120 ký tự, chứa thiết kế + dân số + kết cục chính]",
         ds(meta.get("title"))),
        # 23/11/2026: bối cảnh/gánh nặng vấn đề PI đã chốt ở G1 (background_problem) — ô từng rơi vào quy tắc giả lập khớp
        # đuôi nhãn «… Việt Nam» và bị điền «2» ở mọi bản thảo
        ("boi_canh", "[CẦN bổ sung: dịch tễ học/tỷ lệ mắc/gánh nặng kinh tế tại Việt Nam]",
         ds(g1.get("background_problem")).rstrip(". ")),
        ("muc_tieu", "[CẦN — câu hỏi PICO chính một câu]", muc_tieu),
        ("co_so", "[CẦN — đơn vị/bệnh viện, tỉnh/thành, thời gian nghiên cứu]",
         "; ".join(x for x in (co_so, _ha_dau(thoi_gian) if co_so else thoi_gian) if x)),
        ("tieu_chi_nhan", "[CẦN tiêu chí nhận: …]",
         f"tiêu chí nhận: {ds(g1.get('inclusion_criteria'))}" if ds(g1.get("inclusion_criteria")) else ""),
        ("tieu_chi_loai", "[CẦN tiêu chí loại: …]",
         f"tiêu chí loại: {ds(g1.get('exclusion_criteria'))}" if ds(g1.get("exclusion_criteria")) else ""),
        ("phoi_nhiem", "[CẦN — từ PICO I: tên/liều/thời gian can thiệp hoặc phơi nhiễm]", phoi),
        # tên cột dữ liệu trong câu kết cục của SAP không phải nội dung của Tóm tắt
        ("ket_cuc_chinh", "[CẦN — từ SAP §2, tiêu định nghĩa rõ]",
         re.sub(r",?\s*\(?biến\s+`[^`\n]+`\)?", "", kc_sap or "") or ds(po.get("name"))),
        ("cau_hoi", "[CẦN câu hỏi PICO chính]", _ha_dau(muc_tieu).rstrip(". ") if muc_tieu else ""),
        ("gia_thuyet", "[CẦN nêu chiều hướng kỳ vọng của mối liên quan/hiệu quả]", gia_thuyet),
        ("tieu_chi_nhan_pp", "[CẦN liệt kê cụ thể theo PICO P và SAP §1]", ds(g1.get("inclusion_criteria"))),
        ("tieu_chi_loai_pp", "*Tiêu chí loại:* [CẦN]",
         f"*Tiêu chí loại:* {ds(g1.get('exclusion_criteria'))}" if ds(g1.get("exclusion_criteria")) else ""),
        ("co_so_pp", "[CẦN — tên bệnh viện/phòng khám, tuyến, địa bàn]", co_so),
        ("thoi_gian", "[CẦN — từ tháng/năm đến tháng/năm]", thoi_gian),
        ("phoi_nhiem_bien", "[CẦN mô tả chi tiết từ PICO I — chưa tìm thấy biến form 'Exposure' trong REDCap "
                            "dictionary G5]", dong_phoi),
        ("ket_cuc_bien", "[CẦN — từ SAP §2: tên biến, cách đo, đơn vị, thời điểm đo (REDCap dictionary G5 chưa gắn "
                         "Section Header 'Kết cục chính' cho biến nào)]", dong_kc),
        # 27/12/2026: định nghĩa có nhiều câu và nhiều dấu chấm phẩy bên trong; nối bằng «; » thì không thấy kết cục nào
        # bắt đầu ở đâu
        ("ket_cuc_phu", "[CẦN — liệt kê từ SAP §2]",
         "\n".join(f"- {str(x).strip()}" for x in g1["secondary_outcomes"] if QD.co_noi_dung(x))
         if kc_phu and isinstance(g1.get("secondary_outcomes"), list) and len(g1["secondary_outcomes"]) > 1
         and re.search(r": .*[;.] ", kc_phu) else kc_phu),
        ("dinh_nghia_bien_co", "[CẦN — ICD-10 hoặc tiêu chí lâm sàng cụ thể cho từng biến cố trên]", dinh_nghia),
        ("phan_mem", "[CẦN — R/Stata/SPSS phiên bản]", HD.nhan(hd, 10, "Phần mềm")),
        ("du_lieu_thieu", "[CẦN — multiple imputation m=20 hoặc complete case]", HD.nhan(hd, 6, "Chiến lược")),
        ("dang_ky", "[CẦN SỐ ĐĂNG KÝ CLINICALTRIALS.GOV/PROSPERO]", dang_ky),
    ]
    da: list[str] = []
    for ten, o, gia_tri in cap:
        if gia_tri and o in van:
            van = van.replace(o, gia_tri)
            da.append(ten)
    if dong_kc and dong_kc in van:
        # 25/12/2026: dòng kết cục chính đã ghi «định nghĩa: …» thì dòng «Định nghĩa biến cố» chỉ chép lại nguyên câu đó
        # (55 trên 59 bài giả lập), kể cả ở bài mà kết cục là một số đo chứ không phải biến cố
        van = re.sub(r"(?m)^\*Định nghĩa biến cố:\* " + re.escape(dinh_nghia) + r"[ \t.]*\n?", "", van)
    if phoi and re.match(r"không áp dụng\b", phoi, re.IGNORECASE):
        # 25/12/2026: nghiên cứu mô tả không có phơi nhiễm ⇒ Tóm tắt bỏ dòng này; lý do đã nêu ở Phương pháp §3
        van = re.sub(r"(?m)^\*\*(?:Intervention/Exposure|Intervention|Exposure):\*\* " + re.escape(phoi) + r"[ \t]*\n\n?", "",
                     van)
    if "Kết cục phụ: [CẦN]" in van and kc_phu:
        van = van.replace("Kết cục phụ: [CẦN]", f"Kết cục phụ: {kc_phu}")
        da.append("ket_cuc_phu_tom_tat")
    pp = HD.nhan(hd, 4, "Phương pháp")
    if pp:
        # 25/12/2026: SAP ghi tắt «hồi quy Poisson … → RR»; trong câu văn của bài báo thì viết thành chữ
        pp = re.sub(r"\s*→\s*(?=(?:OR|RR|HR|PR|MD|IRR|SHR)\b)", ", ước lượng ", pp)
        van, n = re.subn(r"\[CẦN — từ SAP §4;[^\]]*\]", pp, van)
        if n:
            da.append("phuong_phap_chinh")
    return van, da



def _tach_ly_do_bien(ds: str) -> str:
    """Danh sách biến của SAP §5 với phần lý do thành câu riêng (25/12/2026). Dấu gạch đổi thành dấu phẩy làm «lý do lâm
    sàng/DAG cho từng biến» đọc như một biến nữa của mô hình ở 24 bài giả lập."""
    return re.sub(r"\s*[,;.—–-]\s*lý do (?:lâm sàng(?:\s*/\s*DAG)?|chọn)(?: cho từng biến)?\s*:\s*", ". Lý do chọn: ", ds,
                  count=1, flags=re.IGNORECASE)


def _cong_thuc_g3_sach(f: str) -> str:
    """Mô tả công thức G3 dùng được trong bản thảo (16/11/2026, giả lập 15 kịch bản): `formula_used` của G3 mang lời dặn
    người chạy lệnh «[CẦN — --p0 ở đây là …, dùng --effect-type HR …]» và tên kỹ thuật «Two-proportion (rct, …)» — chép
    nguyên vào mục cỡ mẫu của bản thảo. Bỏ lời dặn, dịch tên công thức; công thức chỉ là lời dặn ⇒ giữ nguyên để cổng
    còn thấy chỗ thiếu."""
    import co_mau_bien_the as CMBT  # noqa: PLC0415 — bộ dịch tên công thức dùng chung với khối dán đề cương của G3

    s = CMBT.cong_thuc_viet(re.sub(r"\s*\[CẦN[^\]]*\]\.?", "", str(f or "")))
    # 22/12/2026 (L27): «Cỡ mẫu được tính theo Cỡ mẫu ước lượng …, p=0.50, sai số cho phép d=0.05» ⇒ «công thức ước lượng …,
    # p = 0,50, … d = 0,05» (số kiểu Việt, không lặp chữ)
    s = re.sub(r"\b([pd]|alpha)\s*=\s*(\d+)[.,](\d+)", r"\1 = \2,\3", s)
    return s.strip() or str(f or "")


def khong_bu_that_lac_g3(out_dir: Path) -> bool:
    """G3 đã chốt tỷ lệ bù thất lạc BẰNG 0 và nêu lý do (`gate_params.G3.dropout` + `dropout_source`) — 0 không nêu lý do
    thì vẫn là ô phải hỏi (có thể chưa ai quyết định)."""
    g3 = (_doc_meta_g7(Path(out_dir)).get("gate_params") or {}).get("G3")
    g3 = g3 if isinstance(g3, dict) else {}
    v = g3.get("dropout")
    nguon = str(g3.get("dropout_source") or "")
    # 24/12/2026 (bài sinh thái, báo cáo ca, ngẫu nhiên Mendel): «Không áp dụng — số liệu gộp theo khu vực …» là lý do đã
    # chốt, nhưng `_gia_tri_chot` coi mọi câu «Không áp dụng» là trống ⇒ bài in «bù thất lạc chưa có thông tin»
    ly = re.match(r"\s*không áp dụng\s*[—–:-]\s*(\S.{9,})", unicodedata.normalize("NFC", nguon), re.I | re.S)
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0 and "[CẦN" not in nguon.upper() and bool(
        ly or _gia_tri_chot(nguon))


def boi_so_bu_g3(out_dir: Path) -> int:
    """Bội số người mà G3 làm tròn N sau bù (số nhóm, số người của một bộ ghép); chưa có checkpoint ⇒ 1."""
    import co_mau_bien_the as CMBT  # noqa: PLC0415

    return CMBT.boi_so(CMBT.chia_cua_checkpoint(_doc_json_g7(Path(out_dir) / "G3_checkpoint.json")))


def ty_le_bu_g3(out_dir: Path) -> Optional[float]:
    """Tỷ lệ bù thất lạc đã chốt ở G3 (`gate_params.G3.dropout`), None khi chưa khai hoặc bằng 0."""
    g3 = (_doc_meta_g7(Path(out_dir)).get("gate_params") or {}).get("G3")
    v = g3.get("dropout") if isinstance(g3, dict) else None
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v < 1 else None


def chu_bu_that_lac_g7(n_total: int, n_adjusted: int, ty_le: Optional[float], boi: int = 1) -> str:
    """Tỷ lệ bù in ra bài. Tính ngược từ N đã làm tròn lên cho 11% khi G3 khai 10% (31 người ⇒ 35) ⇒ in tỷ lệ G3 khai khi
    N sau bù đúng là kết quả của tỷ lệ đó (chênh tối đa 2 người do làm tròn theo nhóm); không khớp ⇒ tỷ lệ tính ngược.
    `boi` = bội số người khi làm tròn lên (bộ ghép 1:5 làm tròn tới 6 người: 156 bù 5% ⇒ 168, tính ngược ra 7%)."""
    if ty_le and abs(n_total / (1 - ty_le) - n_adjusted) <= max(2.0, float(boi), 0.01 * n_adjusted):
        return f"{ty_le * 100:.1f}".rstrip("0").rstrip(".").replace(".", ",") + "%"
    return f"{int((n_adjusted - n_total) / n_adjusted * 100 + 0.5)}%"


def don_vi_diem_g3(g3: Any) -> bool:
    """G3 tính cỡ mẫu bằng bộ tính của biến thể đếm ĐIỂM THỜI GIAN (ITS — `bien_the_co_mau.don_vi`), không đếm người."""
    bt = g3.get("bien_the_co_mau") if isinstance(g3, dict) else None
    return isinstance(bt, dict) and bt.get("don_vi") == "diem_thoi_gian"


def don_vi_tuyen_chon_g7(g3: Any) -> tuple[Optional[str], str]:
    """(đơn vị đếm, nhãn nhánh) của §1 Tuyển chọn (05/12/2026): ITS đếm ĐIỂM THỜI GIAN và nhánh của sổ là GIAI ĐOẠN
    trước/sau mốc can thiệp (`ve_bieu_do.NHANH_ITS`); thiết kế khác đếm người (mặc định của `khoi_tuyen_chon_g7`) theo
    nhóm."""
    return ("điểm thời gian", "giai đoạn") if don_vi_diem_g3(g3) else (None, "nhóm")


def don_vi_n_g7(don_vi_diem: bool) -> str:
    """Đơn vị của N kế hoạch trong bản thảo (05/12/2026 — ITS in «Cần 40 người tham gia» cho 40 điểm thời gian)."""
    return "điểm thời gian" if don_vi_diem else "người tham gia"


def don_vi_co_mau_g7(out_dir: Path, g3: Any) -> str:
    """Đơn vị của N kế hoạch theo loại nghiên cứu (24/12/2026 — bài sinh thái in «Cần 287 người tham gia» cho 287 khu
    vực, bài ngẫu nhiên Mendel in «Cỡ mẫu kế hoạch: 42.420» cạnh 97 SNP mà không nói 42.420 là người của GWAS nào)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return BTTK.ban_thao_g7(_doc_meta_g7(Path(out_dir)), "don_vi_co_mau") or don_vi_n_g7(don_vi_diem_g3(g3))


def don_vi_dem_g7(out_dir: Path) -> str:
    """Đơn vị đếm của cả bài, một nguồn cho bản nộp (24/12/2026): «khu vực», «SNP», «điểm thời gian» hoặc «người»."""
    g3 = _doc_json_g7(Path(out_dir) / "G3_checkpoint.json")
    return _don_vi_luong_g7(Path(out_dir), don_vi_tuyen_chon_g7(g3)[0]) or "người"


#: G3 đã chốt tỷ lệ bù thất lạc = 0 (22/12/2026, L27 — ô «[CẦN — tỷ lệ bù thất lạc từ G3]» hỏi lại điều đã chốt)
KHONG_BU_THAT_LAC = "không bù thất lạc"


#: bộ tính của biến thể đã nêu lực ĐẠT ĐƯỢC của cỡ mẫu chọn («lực 82,5%»)
_LUC_DAT_DUOC = re.compile(r"\blực (?:đạt(?: được)? )?\d{2}(?:[.,]\d+)?\s?%")


#: cỡ mẫu theo độ chính xác hoặc theo số thành viên cần giữ lại: bộ tính đã nói «thay cho lực mẫu», «không tính theo lực»
#: mà câu sau vẫn in «α = 0,05 (hai phía), lực mẫu (power) 80%» (24/12/2026 — bài chuỗi ca, bài Delphi)
_KHONG_THEO_LUC = re.compile(r"không (?:tính )?theo lực|thay cho lực", re.IGNORECASE)


def ket_cuc_co_mau_g7(out_dir: Path) -> str:
    """Vế « cho kết cục chính (…)» của câu cỡ mẫu (26/12/2026 — CONSORT 2025, bản giải thích, mục 16a: nêu kết cục làm
    căn cứ tính cỡ mẫu). Tên lấy từ `gate_params.G3.powered_for_outcome` (tiêu chí G3-HUMAN-04), bỏ phần trong ngoặc vì
    mục Kết cục đã nêu đủ; khác tên kết cục chính ở G1 thì không gọi là kết cục chính; chưa khai ⇒ rỗng."""
    gp = _doc_meta_g7(Path(out_dir)).get("gate_params") or {}
    g1, g3 = (gp.get(k) if isinstance(gp.get(k), dict) else {} for k in ("G1", "G3"))
    ten = _gia_tri_chot(g3.get("powered_for_outcome")) if isinstance(g3.get("powered_for_outcome"), str) else ""
    po = g1.get("primary_outcome")
    chinh = _gia_tri_chot(po.get("name") if isinstance(po, dict) else po)
    gon = re.sub(r"\s*\([^()]*\)", "", ten).strip()
    return f" cho kết cục{' chính' if ten.casefold() == chinh.casefold() else ''} ({_ha_dau(gon)})" if gon else ""


def nhom_co_mau_g7(g3: dict, n_adjusted: int, design_code: str) -> str:
    """Số người từng nhóm của N kế hoạch, theo cách chia ghi ở checkpoint G3."""
    import co_mau_bien_the as CMBT  # noqa: PLC0415

    return CMBT.cau_tung_nhom(CMBT.chia_cua_checkpoint({"design_code": design_code, **g3}), n_adjusted, design_code)


def _da_neu_tung_nhom(nhom: str, cong_thuc: str) -> bool:
    """Lời công thức đã nêu đúng số người từng nhóm này (N không bù mất theo dõi nên trùng N của bộ tính)."""
    return all(re.search(rf"(?<![\d.,]){re.escape(x)} (?:người )?(?:mỗi|ca\b|chứng\b|ở\b|thuộc\b|điều trị\b)", cong_thuc)
               for x in re.findall(r"\d[\d.]*", nhom))


def chi_tiet_co_mau_g7(n_adjusted: int, dropout_display: Optional[str], alpha_txt: str, power: Optional[float],
                       don_vi_diem: bool = False, cong_thuc: str = "", don_vi: str = "", nhom: str = "") -> str:
    """Chi tiết N của câu cỡ mẫu §5. 05/12/2026 (lượt trọn vòng 5): ITS đếm điểm thời gian của chuỗi tổng hợp — câu cũ
    in «N = 40 (bao gồm bù thất lạc [CẦN — tỷ lệ bù thất lạc từ G3])» (ô rơi về «chưa có thông tin») trong khi G3 đã
    chốt «không bù bỏ cuộc». 24/12/2026: `cong_thuc` đã nêu lực đạt được thì lực ở đây ghi rõ là mức đặt trước — bài bậc
    thang in «lực 82,5%» rồi «lực mẫu (power) 80%» trong cùng một đoạn, người đọc không biết số nào đúng. 25/12/2026:
    `don_vi` đứng ngay sau N («N = 298 người bệnh (bao gồm…)»), thay câu «Cần 298 người bệnh» lặp lại N ở cuối đoạn.
    26/12/2026: `nhom` là số người từng nhóm của N này (`co_mau_bien_the.cau_tung_nhom`), đứng đầu ngoặc."""
    if n_adjusted <= 0:
        return "N = [CẦN — từ G3]"
    nhom = f"{nhom}; " if nhom and not _da_neu_tung_nhom(nhom, cong_thuc or "") else ""
    bu = (("điểm thời gian" if "đơn vị là điểm của chuỗi tổng hợp" in (cong_thuc or "") else
           "điểm thời gian (không bù bỏ cuộc — đơn vị là điểm của chuỗi tổng hợp)") if don_vi_diem
          else f"({nhom}{KHONG_BU_THAT_LAC})" if dropout_display == KHONG_BU_THAT_LAC
          else f"({nhom}bao gồm bù thất lạc {dropout_display})")
    if don_vi and not don_vi_diem:
        bu = f"{don_vi} {bu}"
    if _KHONG_THEO_LUC.search(cong_thuc or ""):
        return f"N = {n_viet(n_adjusted)} {bu}"
    dat = "đặt trước " if _LUC_DAT_DUOC.search(cong_thuc or "") else ""
    return f"N = {n_viet(n_adjusted)} {bu}, {alpha_txt}" + ("" if power is None else
                                                            f", lực mẫu (power) {dat}{int(round(power * 100))}%")


#: bộ tính đã nêu hiệu cần phát hiện của kết cục liên tục («phát hiện hiệu số 5 mmHg», «thay đổi mức 10 điểm phần trăm»)
_HIEU_DA_NEU = re.compile(r"phát hiện (?:hiệu số|hiệu độ dốc|thay đổi (?:mức|độ dốc|trung bình)) [−-]?(\d+(?:,\d+)?)")


#: nhãn của hiệu quả trong bài không kém hơn (mã NI_PROPORTION, p_test của G3)
NHAN_KY_VONG_CAN_THIEP = "tỷ lệ kỳ vọng ở nhóm can thiệp"


def hieu_qua_co_mau_g7(nhan: str, gia_tri: Any, nguon: Any, cong_thuc: str) -> str:
    """Vế «với <hiệu quả> = <số> (theo <nguồn>)» của đoạn cỡ mẫu. 25/12/2026 (đọc đoạn này ở 59 bài thử): câu công thức đã
    nêu «RR = 1,46» mà vế này nêu lại «RR = 1,4583» — hai cách làm tròn của một số; nguồn «PMID … (Zhou 2016,
    Osteoporos Int)» đổi sang số trích dẫn thành hai ngoặc lồng nhau, tên bài đã có ở danh mục tham khảo."""
    nguon = str(nguon or "").strip()
    co_ma = nguon.upper().startswith(("PMID", "DOI"))
    if co_ma:
        nguon = re.sub(r"^((?:PMID|DOI)\s*:?\s*\S+)\s*\([^()]*\)\s*$", r"\1", nguon, flags=re.IGNORECASE)
    # 26/12/2026: «phát hiện hiệu số 5 mmHg … với hiệu số trung bình (MD) = 5,0» — một con số nêu hai lần, lần sau mất
    # đơn vị; bài chuỗi thời gian còn gọi thay đổi mức là «hiệu số trung bình»
    hieu = _HIEU_DA_NEU.search(str(cong_thuc or "")) if str(nhan).strip().upper() == "MD" else None
    try:
        if hieu and float(hieu[1].replace(",", ".")) == abs(float(gia_tri)):
            return f"với hiệu cần phát hiện lấy theo {nguon if co_ma else _ha_dau(nguon)}"
    except (TypeError, ValueError):
        pass
    # «OR có điều kiện (cặp lệch p10/p01)=4,30» của bộ tính ghép cặp cũng là đã nêu; bài không kém hơn nêu «tỷ lệ kỳ
    # vọng 0,60 ở nhóm can thiệp» rồi từng in thêm «với tỷ lệ kỳ vọng ở nhóm can thiệp = 0,6»
    ky_vong = str(nhan) == NHAN_KY_VONG_CAN_THIEP
    m = re.search(r"tỷ lệ kỳ vọng (\d+(?:[.,](\d+))?) ở nhóm can thiệp" if ky_vong else
                  rf"(?<!\w){re.escape(str(nhan))}(?: có điều kiện \([^()]*\))?(?:\s*=\s*| )(\d+(?:[.,](\d+))?)",
                  str(cong_thuc or ""))  # bộ tính biến thể viết «phát hiện HR 1,33», không có dấu bằng
    try:
        da_neu = bool(m) and round(float(gia_tri), len(m[2] or "")) == float(m[1].replace(",", "."))
    except (TypeError, ValueError):
        da_neu = False
    if da_neu and co_ma:
        return f"với {'' if ky_vong else 'giá trị '}{nhan} lấy theo {nguon}"
    return f"với {nhan} = {so_viet(gia_tri)} " + (f"(theo {nguon})" if co_ma else f"({_ha_dau(nguon)})")


#: câu đứng riêng trong lời công thức của G3: hiệu chỉnh, làm tròn, số cần phân tích, đối chiếu công thức khác
_CAU_RIENG_CO_MAU = re.compile(r"\.\s+(?:Đã áp|Làm tròn|N phân tích được|Tổng \d|Công thức (?:của mã|gốc))|"
                               r", tương ứng [\d.]+ người$")


def _cau_co_so_gia_dinh(nhan: str, nguon: Any, kem_giai_thich: bool = False) -> str:
    """Một câu nói cơ sở của một giả định; ô chờ, «Không áp dụng», «Không phải …» ⇒ rỗng. Nguồn là một bài báo thì chỉ
    dẫn bài; `kem_giai_thich` in thêm lời người khai giải thích số lấy từ bài ấy ra sao, dùng khi công thức không nêu
    con số."""
    ng = _gia_tri_chot(nguon) if isinstance(nguon, str) else ""
    ng = re.sub(r"\s*;\s*dùng cho bộ\b.*$", "", ng, flags=re.S)  # lời dặn cho bộ tính, không phải nội dung bài
    if not ng or ng.lower().startswith("không phải"):
        return ""
    ma = re.match(r"(?:PMID|DOI)\s*:?\s*[^\s;,]+", ng, re.IGNORECASE)
    if ma:
        giai = ng[ma.end():].partition(" — ")[2].strip().rstrip(".") if kem_giai_thich else ""
        return f" {nhan} lấy theo {ma[0]}{f': {_ha_dau(giai)}' if giai else ''}."
    gia_dinh = re.match(r"giả định\s*:?\s+", ng, re.IGNORECASE)
    than, _, them = (ng[gia_dinh.end():] if gia_dinh else ng).partition(" — ")
    them = f"; {them}" if them and than.endswith(")") else f" ({them})" if them else ""
    return (f" {nhan} là giả định: " if gia_dinh else f" {nhan}: ") + _ha_dau(than) + them + "."


def _so_gia_dinh_co_mau_g7(gia_tri: Any, nguon: Any) -> str:
    """« (44%)» khi lời nguồn chưa nêu con số. 27/12/2026: công thức Schoenfeld in số biến cố rồi số người, tỷ lệ biến
    cố nối hai số ấy lại không có ở đâu trong bài (CONSORT 2025 mục 16a: mọi giả định của phép tính)."""
    if not _la_so(gia_tri) or not 0 < float(gia_tri) < 1:
        return ""
    so = QDSK.viet_so(round(float(gia_tri) * 100, 1), 0 if round(float(gia_tri) * 100, 6).is_integer() else 1) + "%"
    return "" if so in re.sub(r"(?<=\d)\.(?=\d)", ",", str(nguon or "")) else f" ({so})"


#: bộ tính biến thể mà p0 vẫn là tỷ lệ kết cục ở nhóm chứng, nhóm không phơi nhiễm (nơi khác p0 mang nghĩa riêng)
_BIEN_THE_CO_P0_NHOM_CHUNG = frozenset({"propensity_weighting", "target_trial_emulation", "pharmacoepi_rwd",
                                        "stepped_wedge"})


def co_so_gia_dinh_co_mau_g7(out_dir: Path, g3: dict, design_code: str) -> str:
    """Cơ sở của những giả định khác hiệu quả trong phép tính cỡ mẫu (26/12/2026). Đọc bài thử như phản biện: bài nêu 8%
    kết cục ở nhóm không phơi nhiễm và 35% người phơi nhiễm mà không nói lấy ở đâu, trong khi G3 đã chốt nguồn từng số
    (STROBE 10, CONSORT 2025 mục 16a: nêu giả định kèm cơ sở; phân bổ không bằng nhau phải nêu lý do)."""
    import co_mau_bien_the as CMBT  # noqa: PLC0415

    gp = (_doc_meta_g7(Path(out_dir)).get("gate_params") or {}).get("G3")
    gp, loai = gp if isinstance(gp, dict) else {}, str(g3.get("effect_type") or "").upper()
    nhom, nhom_0 = CMBT.ten_hai_nhom(design_code)
    tu = (g3.get("ghep_ca_the") or {}).get("tu_doi_chung") or {}  # ca bắt chéo: chứng là thời gian khác của chính ca đó
    nhom_0 = f"các {tu['chung']}" if tu.get("chung") else nhom_0
    ma_bt = (g3.get("bien_the_co_mau") or {}).get("ma")
    chia = CMBT.chia_cua_checkpoint({"design_code": design_code, **g3})
    ty_le = CMBT.ty_le_nhom_dau(chia) is not None and chia["kieu"] == "lech" and not ma_bt
    return "".join(_cau_co_so_gia_dinh(nhan, gp.get(khoa), khoa == "p_event_source") for khoa, dung, nhan in (
        ("p0_source", loai in ("RR", "OR", "ARR%", "NI_PROPORTION") and (
            not ma_bt or ma_bt in _BIEN_THE_CO_P0_NHOM_CHUNG),
         f"Tỷ lệ {'phơi nhiễm' if design_code == 'case_control' else 'kết cục'} ở {nhom_0}"),
        ("p_event_source", loai == "HR", "Tỷ lệ biến cố trong thời gian theo dõi" + _so_gia_dinh_co_mau_g7(
            gp.get("p_event"), gp.get("p_event_source"))),
        ("sd_source", loai == "MD", "Độ lệch chuẩn dùng trong phép tính"),
        ("ty_le_nhom_source", ty_le, "Lý do phân bổ hai nhóm không bằng nhau" if chia.get("phan_bo") else
         f"Tỷ lệ người thuộc {nhom}")) if dung)


def cau_co_mau_g7(cong_thuc: Any, chi_tiet: str, hieu_qua: str, ket_cuc: str = "", co_so: str = "") -> str:
    """Câu mở đoạn cỡ mẫu §5. 25/12/2026 (đọc đoạn này ở 59 bài thử): lời công thức của G3 có khi đã hết câu («… ở nhóm
    chứng. Đã áp hiệu chỉnh liên tục Fleiss (…)») mà bản thảo nối tiếp bằng dấu phẩy «, N = 218…» — câu què ở 11 bài.
    Lời công thức có câu đứng riêng thì N mở câu mới. `ket_cuc`: vế của `ket_cuc_co_mau_g7`; `co_so`: các câu của
    `co_so_gia_dinh_co_mau_g7`."""
    ct = bo_cham_cuoi_g7(cong_thuc)
    noi = ". Cỡ mẫu chốt: " if _CAU_RIENG_CO_MAU.search(ct) else ", "
    return f"Cỡ mẫu được tính{ket_cuc} theo {ct}{noi}{chi_tiet}, {hieu_qua}.{co_so}  "


# Câu mô tả cỡ mẫu đã chốt cho thiết kế không dùng công thức lực (G3 ghi confirmed_n, formula_used là lời hướng dẫn)
_N_THEO_THIET_KE = {
    "sr_ma": "cỡ thông tin cần thiết (required information size): tổng số người tham gia tối thiểu của các nghiên cứu "
             "được gộp",
    "qualitative": "số người tham gia dự kiến; dừng phỏng vấn khi đạt bão hoà dữ liệu theo tiêu chí đã chốt ở G1",
    "prediction": "cỡ mẫu phát triển mô hình theo Riley 2020 (BMJ, PMID 32188600; pmsampsize)",
}


def tham_so_co_mau_g7(design_code: str, phuong_phap: Any, cong_thuc: Any) -> str:
    """Câu tham số của cỡ mẫu không tính theo lực (24/12/2026 — TRIPOD+AI 2024 mục 10 đòi chi tiết phép tính; bài dự báo
    chỉ in «N = 900 … theo Riley 2020», người đọc không tính lại được). Dự báo: phần sau dấu «:» của
    `gate_params.G3.confirmed_n_method`, vắng ⇒ ô chờ; tổng quan gộp: tham số của bộ tính RIS trong checkpoint G3."""
    if design_code == "sr_ma":
        m = re.search(r"\):\s*([^⇒]+?)\s*⇒\s*RIS", str(cong_thuc or ""))
        return f" Tham số: {m[1]}." if m else ""
    if design_code != "prediction":
        return ""
    chu = _gia_tri_chot(phuong_phap).strip().rstrip(".")
    if not chu:
        return " [CẦN — tham số của phép tính cỡ mẫu: số tham số dự báo, tỷ lệ biến cố, R² giả định, hệ số co rút]"
    m = re.match(r"(?:[^:(]|\([^)]*\))*:\s*(.+)$", chu, re.DOTALL)
    chu = re.sub(r";\s*chốt [\d. ]+$", "", m[1] if m else chu)  # N chốt đã in ngay trước
    return f" Tham số: {re.sub(r' *⇒ *', ', cho ', chu)}."


#: câu «N phân tích được» của `run_g3_auto` (bộ tính biến thể)
_N_PHAN_TICH_G3 = re.compile(r"\s*N phân tích được ([\d.]+) người \(trước bù bỏ cuộc\)\.")


def gon_n_phan_tich_g7(cong_thuc: str, n_adjusted: int) -> str:
    """Câu N của G3 trong lời mô tả cỡ mẫu (24/12/2026): không bù thất lạc thì N phân tích trùng N kế hoạch in ngay sau ⇒ bỏ
    (bài từng nêu một con số bốn lần trong một đoạn); có bù ⇒ nói bằng lời của bài báo."""
    def _doi(m: "re.Match[str]") -> str:
        return ("" if m[1].replace(".", "") == str(int(n_adjusted or 0)) else
                f" Số người cần có dữ liệu để phân tích: {m[1]}.")

    return _N_PHAN_TICH_G3.sub(_doi, str(cong_thuc or ""))


def bo_cham_cuoi_g7(t: Any) -> str:
    """Bỏ MỘT dấu chấm cuối của mệnh đề sắp được nối tiếp bằng «,»/«:» (05/12/2026 — kịch bản trọn vòng ITS: mô tả bộ
    tính của biến thể kết thúc bằng câu đầy đủ ⇒ bản thảo in «…KHÔNG dùng cho thiết kế này., N = 40…»). Giữ «...»."""
    t = str(t or "").rstrip()
    return t[:-1] if t.endswith(".") and not t.endswith("..") else t


def diem_manh_tu_du_kien_g7(*, n_adjusted: int, formula_used: str, sample_size_detail: str, effect_text: str,
                            g3_n_chot: Optional[int], design_code: str, bias_controls: Optional[list],
                            tom_tat_g6: Optional[dict], sap_tom_tat: Optional[dict],
                            diem_manh_g6: str = "", khong_tinh_co_mau: bool = False, don_vi: str = "người") -> list[str]:
    """Bàn luận §4 Điểm mạnh (2)–(4) dựng từ DỮ KIỆN ĐÃ CHỐT, không câu khen chung (23/11/2026 — giả lập: câu (2) mang
    ô «[CẦN bổ sung: tính đại diện quần thể…]» và nhánh không tính cỡ mẫu theo lực chỉ có ô chờ dù G3 đã chốt N; ô rơi
    về «chưa có thông tin» trong bản thảo):
      (2) cỡ mẫu — tính trước theo lực (G3: công thức, N, α, lực, tham số có nguồn) hoặc N chốt ở G3 cho thiết kế không
          tính theo lực; chưa có G3 ⇒ ô chờ;
      (3) biện pháp kiểm soát từng nguồn sai lệch đã chốt ở thiết kế (`gate_params.G1.bias_controls`); chưa chốt sổ ⇒
          ô chờ cho tác giả;
      (4) độ đầy đủ dữ liệu đo trên tập dữ liệu phân tích (G6 `missing_data`) và cách xử lý dữ liệu thiếu theo SAP —
          câu KHÔNG nói «dữ liệu/kế hoạch đã khoá» (khẳng định trần mà G7-AUTO-06 chặn khi G5/G4 chưa đạt); G6
          chưa có số ⇒ không in (không phải điểm mạnh khi chưa đo).
    Tính đại diện của quần thể là NHẬN ĐỊNH sau khi có dữ liệu — không phải dữ kiện đã chốt, không để ô chờ ở đây."""
    nguoi_gop = (((tom_tat_g6 or {}).get("dac_thu") or {}).get("tong") or {}).get("nguoi") if design_code == "sr_ma" \
        else None
    if khong_tinh_co_mau and design_code != "sr_ma":
        hai = ""  # 24/12/2026: báo cáo ca từng kể «cỡ mẫu được tính trước (N = 1)» làm điểm mạnh
    elif n_adjusted > 0:
        # 23/12/2026: câu cũ chép lại nguyên đoạn công thức của Phương pháp §5 (có bài dài hơn 150 từ)
        hai = (f"*(2)* Cỡ mẫu được tính trước khi thu thập dữ liệu (N = {_n_nghin(n_adjusted)}, cách tính ở mục Cỡ mẫu) — "
               "không phải cỡ mẫu tiện lợi.  ")
    elif design_code == "sr_ma" and g3_n_chot and isinstance(nguoi_gop, int):
        # tổng quan: đạt cỡ thông tin cần thiết mới là điểm mạnh; chưa đạt thì Kết quả §1 đã nói, không kể ở đây
        hai = (f"*(2)* Tổng số người tham gia của các nghiên cứu được gộp ({n_viet(nguoi_gop)}) đạt cỡ thông tin cần "
               f"thiết tính trước ({n_viet(g3_n_chot)}).  " if nguoi_gop >= g3_n_chot else "")
    elif g3_n_chot:
        hai = (f"*(2)* Cỡ mẫu chốt trước khi thu thập dữ liệu (G3): N = {n_viet(g3_n_chot)} người — "
               f"{_N_THEO_THIET_KE.get(design_code, 'xem G3')}.  ")
    elif design_code == "sr_ma":  # tổng quan không gộp không có cỡ mẫu: hỏi điểm mạnh của quy trình tổng quan
        hai = ("*(2)* [CẦN — điểm mạnh khác của quy trình tổng quan, vd số nguồn đã tìm, sàng lọc và trích xuất do hai "
               "người độc lập]  ")
    else:
        hai = "*(2)* [CẦN thêm điểm mạnh: cỡ mẫu đủ theo tính toán G3; tính đại diện; kiểm soát confounders...]  "
    bien_phap = []
    for x in bias_controls or []:
        if not isinstance(x, dict):
            continue
        sl, bp = _gia_tri_chot(x.get("sai_lech")).rstrip(". "), _gia_tri_chot(x.get("bien_phap")).rstrip(". ")
        if sl and bp:
            # «nguồn: biện pháp» — dấu «;» trong lời khai biện pháp đổi thành «,» để «;» chỉ còn tách các nguồn
            bien_phap.append(f"{_ha_chu_dau(sl.split(':')[0].strip())}: {_ha_chu_dau(bp).replace(';', ',')}")
    ba = (f"*(3)* Mỗi nguồn sai lệch tiềm ẩn xác định ở thiết kế có biện pháp kiểm soát định trước (G1, xem §6b) — "
          f"{'; '.join(bien_phap)}.  " if bien_phap else
          f"*(3)* {diem_manh_g6}  " if diem_manh_g6 else
          "*(3)* [CẦN — điểm mạnh khác, vd kiểm soát nhiễu/thiết kế thu thập dữ liệu]  ")
    ra = [hai, ba] if hai else [ba.replace("*(3)*", "*(2)*", 1)]
    md = _thieu_du_lieu_g6(tom_tat_g6)
    if md:
        xu_ly = (sap_tom_tat or {}).get("du_lieu_thieu") if md["n_complete_cases"] < md["n_total"] else None
        if xu_ly and _cau_khong_gan(tom_tat_g6, md, sap_tom_tat):  # lượt chính không gán: không khoe điều không làm
            xu_ly = None
        pct = (f" ({hien_so_g6(_so_g6(md['pct_complete']))}%)" if isinstance(md.get("pct_complete"), (int, float))
               else "")  # 23/11/2026: số G6 in theo quy ước tiếng Việt (chốt «điền sai kiểu»)
        dv = _mot_dong(_tu_doi_chung_g6(tom_tat_g6).get("dong") or don_vi)  # ca bắt chéo: đếm cửa sổ, không đếm người
        ra.append(f"*({len(ra) + 2})* Độ đầy đủ dữ liệu đo trên tập dữ liệu phân tích: {_so_g6(md['n_complete_cases'])}/"
                  f"{_so_g6(md['n_total'])} {dv}{pct} đủ dữ liệu mọi biến của phân tích chính (G6)"
                  + (f"; dữ liệu thiếu xử lý theo SAP: {xu_ly}" if xu_ly else "")
                  + f". {NHAN_DOI_CHIEU_G6}  ")
    return ra


def n_viet(x: Any) -> str:
    """Số NGUYÊN (cỡ mẫu, số người) theo K11: từ 5 chữ số nhóm nghìn bằng dấu chấm («25462» ⇒ «25.462»); không phải số
    nguyên ⇒ chuỗi nguyên văn (23/11/2026 — bảng GRADE/tóm tắt tổng quan từng in «79845»)."""
    return QDSK.viet_so(x) if isinstance(x, int) and not isinstance(x, bool) else str(x)


def so_bien_co_g6(tt: Any) -> Optional[int]:
    """Số biến cố của phân tích sống còn CHÍNH trong tóm tắt G6: sau gán đa trị là cả mẫu, cạnh tranh là biến cố quan
    tâm, ca–thuần tập là số ca, còn lại là mô hình Cox; không phải phân tích sống còn ⇒ None."""
    tt = tt if isinstance(tt, dict) else {}
    mi, dem = tt.get("multiple_imputation"), ((tt.get("dac_thu") or {}).get("dem") or {}).get("tong")
    if isinstance(mi, dict) and mi.get("model") == "cox_mi":
        return mi.get("n_events")
    khoa = {"canh_tranh": "quan_tam", "ca_thuan_tap": "ca"}.get(str(tt.get("loai_dac_thu")))
    if khoa and isinstance(dem, dict):
        return dem.get(khoa)
    sv = tt.get("survival")
    return sv.get("n_events") if isinstance(sv, dict) else None


def _bien_co_so_ke_hoach_g7(cong_thuc: Any, tt: Any) -> str:
    """Câu số biến cố quan sát so với số biến cố mà phép tính cỡ mẫu cần (24/12/2026): lực của phân tích sống còn do số
    BIẾN CỐ quyết định; bài cần 387 biến cố, có 300 mà không nói. Vắng một trong hai số ⇒ ""."""
    m = re.search(r"=\s*(\d+)\s+biến cố|khoảng\s+([\d.]+)\s+biến cố quan tâm|dự kiến\s+([\d.]+)\s+ca trong thuần tập",
                  str(cong_thuc or ""))
    co = so_bien_co_g6(tt)
    if not m or not isinstance(co, int):
        return ""
    can = int(next(x for x in m.groups() if x).replace(".", ""))
    return (f" Phân tích chính có {n_viet(co)} biến cố, " + (
        f"đạt số biến cố phép tính cỡ mẫu cần ({n_viet(can)})." if co >= can else
        f"ít hơn {n_viet(can)} biến cố mà phép tính cỡ mẫu cần, nên lực thống kê thấp hơn dự kiến."))


def cau_lech_so_phan_bo_g7(out_dir: Path, study: str, n: Any) -> str:
    """Vì sao số người được phân bổ khác cỡ mẫu kế hoạch; bằng nhau, hoặc không phân bổ từng người ⇒ "".

    26/12/2026 (đọc các thử nghiệm giả lập như phản biện): bài giai thừa phân bổ 736 người, cỡ mẫu đã duyệt 676, mà không
    câu nào nói vì sao. CONSORT 2025, bản giải thích mục 16a (PMID 40228832): số thực tế khác số dự định thì phải giải
    thích. Tuyển vượt số Hội đồng Đạo đức đã duyệt còn là thay đổi đề cương, nên lý do do người làm khai."""
    pb = so_phan_bo_ngau_nhien_g7(Path(out_dir), study)
    if not pb or isinstance(n, bool) or not isinstance(n, int) or n <= 0 or pb["tong"] == n:
        return ""
    hon = pb["tong"] - n
    khai = _gia_tri_chot(((_doc_meta_g7(Path(out_dir)).get("gate_params") or {}).get("G7") or {}).get(
        "sample_size_deviation_statement"))
    ly_do = f"vì {_ha_dau(re.sub(r'^[Vv]ì ', '', khai))}." if khai else _o_can(
        f"lý do số người được phân bổ ({n_viet(pb['tong'])}) khác cỡ mẫu kế hoạch ({n_viet(n)}); tuyển vượt số đã duyệt "
        "thì nêu cả chấp thuận thay đổi của Hội đồng Đạo đức — tác giả khai ở "
        "`gate_params.G7.sample_size_deviation_statement`")
    return f" Số người được phân bổ {'nhiều' if hon > 0 else 'ít'} hơn cỡ mẫu kế hoạch {n_viet(abs(hon))} người {ly_do}"


def _dong_co_mau_ke_hoach(n: Any, design_code: str, nguoi_gop: Any = None, don_vi: str = "người tham gia",
                          bien_co: str = "") -> str:
    """Dòng cỡ mẫu kế hoạch ở Kết quả §1. Tổng quan gộp: G3 chốt CỠ THÔNG TIN CẦN THIẾT tính bằng NGƯỜI, đặt cạnh số
    nghiên cứu thì phải ghi đơn vị; có tổng số người của phân tích gộp ⇒ nói đạt hay chưa đạt."""
    if design_code != "sr_ma":
        dv = "" if don_vi == "người tham gia" else f" {don_vi}"
        return f"Cỡ mẫu kế hoạch (G3): N = {n_viet(n)}{dv}.{bien_co}  "
    dat = (f"; phân tích gộp có {n_viet(nguoi_gop)} người, {'đạt' if nguoi_gop >= n else 'chưa đạt'}"
           if isinstance(nguoi_gop, int) and isinstance(n, int) else "")
    return f"Cỡ thông tin cần thiết (G3): {n_viet(n)} người tham gia{dat}.  "


def so_viet(x: Any) -> str:
    """Số thập phân theo quy ước tiếng Việt (dấu phẩy): 0.025 ⇒ «0,025»; không phải số ⇒ chuỗi nguyên văn."""
    return str(x).replace(".", ",") if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)


#: khung giả thuyết G3/SAP §12 ⇒ tên tiếng Việt in cạnh α (vượt trội là mặc định — không in)
_KHUNG_GIA_THUYET_VI = {"non_inferiority": "không kém hơn", "equivalence": "tương đương"}


def alpha_theo_sap_g7(sap_tom_tat: Optional[dict], alpha: Any, hypothesis_type: str = "") -> tuple:
    """(α, «một phía»/«hai phía», khung giả thuyết tiếng Việt hoặc "") — SAP §12 đã khoá («Alpha (one-sided): 0.025»,
    «Loại giả thuyết: non_inferiority») là nguồn; SAP vắng ⇒ α của G3 và cùng quy tắc số phía G3/G4 dùng (không kém hơn
    ⇒ một phía, còn lại ⇒ hai phía) (23/11/2026)."""
    sap = sap_tom_tat or {}
    a = sap.get("alpha") if isinstance(sap.get("alpha"), (int, float)) else alpha
    loai = str(sap.get("loai_gia_thuyet") or hypothesis_type or "").strip()
    phia = sap.get("alpha_phia") or ("một phía" if loai == "non_inferiority" else "hai phía")
    return a, phia, _KHUNG_GIA_THUYET_VI.get(loai, "")


#: thiết kế có CAN THIỆP do nhóm nghiên cứu thực hiện (TIDieR «ai thực hiện» áp dụng)
THIET_KE_CO_CAN_THIEP = ("rct",)


def _ten_ket_cuc_phu_tom_tat(ten: str) -> str:
    """Tên một kết cục phụ ở Tóm tắt: bỏ số thứ tự, trích dẫn và phần định nghĩa sau dấu hai chấm (định nghĩa đủ nằm ở
    Phương pháp §4). 27/12/2026 (diễn tập): Tóm tắt chép nguyên bốn định nghĩa, dài hơn cả phần còn lại cộng lại."""
    t = re.sub(r"^(?:Kết cục )?[Pp]hụ \d+[a-z]?\s*(?:—|–|:)\s*", "", ten.strip())
    t = re.sub(r"\s*\((?:PMID|DOI|doi)\b[^()]*\)", "", t)
    dau = t.split(": ", 1)[0].strip()
    return (dau if len(dau.split()) >= 3 else t).rstrip(" .;")


def khung_theo_thiet_ke_g7(design_code: str, ket_cuc_phu_g1: Optional[list],
                           sap_tom_tat: Optional[dict]) -> dict:
    """Các dòng của bản thảo phụ thuộc THIẾT KẾ và dữ kiện G1 (23/11/2026 — giả lập: định tính in «Kết cục phụ:», «Phân
    tích độ nhạy», «Dữ liệu thiếu: multiple imputation», «α … 95%CI»; mọi thiết kế không can thiệp in ô «ai thực hiện
    can thiệp» — ô rơi về «chưa có thông tin» hoặc «6»). Trả:
      co_can_thiep    — chỉ thiết kế có can thiệp (THIET_KE_CO_CAN_THIEP) hỏi ai thực hiện can thiệp;
      co_ket_cuc_phu  — G1 chốt kết cục phụ (danh sách không rỗng) hoặc chưa khai (None ⇒ giữ ô như cũ); G1 chốt
                        KHÔNG có ([]) ⇒ không dòng/ô kết cục phụ nào;
      tom_tat_ket_cuc / muc_ket_cuc / muc_phan_tich — hàm dựng dòng Tóm tắt «Outcomes», Phương pháp §4 và §6:
        định tính (COREQ/SRQR) ⇒ «hiện tượng/câu hỏi nghiên cứu trọng tâm», câu hỏi/chủ đề phụ chỉ khi G1 khai, §6
        «Phân tích dữ liệu định tính» với độ tin cậy (trustworthiness — SAP §9) và bão hoà dữ liệu (SAP §6), không có
        α/KTC 95%; thiết kế khác ⇒ như cũ (bỏ kết cục phụ khi G1 chốt không có);
      dong_phu_bo — câu ở phần Kết quả cho kết cục phụ SAP §2 khai không phân tích (23/12/2026)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    sap = sap_tom_tat or {}
    dinh_tinh = design_code == "qualitative"
    phu = [str(x).strip() for x in (ket_cuc_phu_g1 or []) if str(x).strip()]
    co_phu = bool(phu) or ket_cuc_phu_g1 is None
    # 23/12/2026 (đọc như phản biện): bản thảo liệt kê kết cục phụ ở Tóm tắt và Phương pháp mà Kết quả im lặng, trong khi
    # SAP đã ghi không phân tích kèm lý do. Tóm tắt chỉ nêu kết cục có phân tích; Phương pháp và Kết quả nói rõ lý do.
    phu_bo = [] if dinh_tinh else list(sap.get("phu_khong_phan_tich") or [])
    ten_bo = {HD.ten_ket_cuc_gon(t) for t, _ in phu_bo}
    phu_lam = [x for x in phu if HD.ten_ket_cuc_gon(x) not in ten_bo]
    cau_bo = [f"{t} — định trước trong đề cương nhưng không được phân tích trong nghiên cứu này: {HD._ha_chu_dau(vi)}."
              for t, vi in phu_bo]

    def tom_tat_ket_cuc(chinh: str, phu_crf: str) -> list[str]:
        if dinh_tinh:
            return [f"**Phenomenon of interest:** Hiện tượng/câu hỏi nghiên cứu trọng tâm: {chinh}"
                    + (f"; câu hỏi/chủ đề nghiên cứu phụ: {'; '.join(phu)}" if phu else "") + "  "]
        if not co_phu or (phu and not phu_lam and phu_crf.strip() == "[CẦN]"):
            return [f"**Outcomes:** Kết cục chính: {chinh}  "]
        ten = "; ".join(map(_ten_ket_cuc_phu_tom_tat, phu_lam))
        return [f"**Outcomes:** Kết cục chính: {chinh};  ",
                f"Kết cục phụ: {ten if phu and phu_crf.strip() == '[CẦN]' else phu_crf}  "]

    def muc_ket_cuc(nhan: str, khoi_chinh: str, khoi_phu: str) -> list[str]:
        # 24/12/2026: kết cục phụ SAP khai không phân tích chỉ có MỘT câu nói rõ lý do, không nằm trong danh sách kết cục phụ
        tren = [d for d in str(khoi_phu or "").split("\n")
                if not any(HD.ten_ket_cuc_gon(t) and HD.ten_ket_cuc_gon(t) in HD.ten_ket_cuc_gon(d) for t, _ in phu_bo)]
        khoi_phu = "\n".join(tren)
        # 24/12/2026 (đọc bài thuần tập sống còn): khối còn là ô «[CẦN — liệt kê từ SAP §2]» thì bộ lọc trên không có gì để
        # bỏ, tới lúc điền ô thì kết cục không phân tích hiện lại lần hai ⇒ G1 đã khai danh sách thì chép ngay phần có phân tích
        if phu and phu_bo and khoi_phu.strip().startswith("[CẦN"):
            khoi_phu = "\n".join(f"- {x}" for x in phu_lam)
        co_phu_in = co_phu and bool(khoi_phu.strip())
        if dinh_tinh:
            return (["**§4 Hiện tượng và câu hỏi nghiên cứu:**  ",
                     f"*Hiện tượng/câu hỏi nghiên cứu trọng tâm {nhan}:*  ", khoi_chinh, "  "]
                    + (["*Câu hỏi/chủ đề nghiên cứu phụ (G1):*  ", *[f"- {x}" for x in phu], "  "] if phu else []))
        return (["**§4 Kết cục nghiên cứu:**  ", f"*Kết cục chính {nhan}:*  ", khoi_chinh, "  "]
                + ([f"*Kết cục phụ {nhan}:*  ", khoi_phu, "  "] if co_phu_in else [])
                + ([*(f"{c}  " for c in cau_bo), ""] if cau_bo else [])
                # 24/12/2026: bài chẩn đoán nêu bệnh đích, chuẩn tham chiếu và ngưỡng ở §3c; hỏi lại ở §4 thì ô nhận nhầm
                # định nghĩa của kết cục chính («Định nghĩa bệnh đích: Diện tích dưới đường cong ROC…»)
                + ([] if design_code == "diagnostic" else [
                   "*Định nghĩa biến cố:* [CẦN — ICD-10 hoặc tiêu chí lâm sàng cụ thể cho từng biến cố trên]  "]))

    def muc_phan_tich(sap_lock_text: str, method_line: str, cau_them: str, nguong_alpha: str,
                      khong_kiem_dinh: str = "") -> list[str]:
        chay = sap.get("phan_mem_da_chay")
        phan_mem = ((chay if not dinh_tinh else None)
                    or bo_kiem_cheo_du_kien(sap.get("phan_mem")) or "[CẦN — R/Stata/SPSS phiên bản]")
        if dinh_tinh:  # 24/12/2026: bản thảo từng chép «phần định lượng nếu kế hoạch có (vd …)» của khuôn SAP
            phan_mem = (re.sub(r"\s*;\s*phần định lượng nếu kế hoạch có\b.*$", "", phan_mem, flags=re.DOTALL)
                        + (f"; bảng mô tả người tham gia và độ thống nhất mã hoá tính bằng {chay}" if chay else ""))
        if dinh_tinh:
            return ["**§6 Phân tích dữ liệu định tính:**  ",
                    f"Phân tích theo {sap_lock_text}. Phần mềm: {phan_mem}. "
                    + method_line.replace("Phương pháp phân tích kết cục chính:", "Phương pháp phân tích:")
                    + f"Độ tin cậy (trustworthiness): {sap.get('tin_cay') or '[CẦN — từ SAP §9]'}. "
                    f"Bão hoà dữ liệu: {sap.get('bao_hoa') or '[CẦN — tiêu chí bão hoà từ SAP §6]'}.  "]
        # 06/12/2026 (CONSORT 2025 mục 21d — trọn vòng rct_do_lap): phân tích độ nhạy chép từ SAP ĐÃ KHOÁ trước khi có dữ
        # liệu ⇒ là phân tích ĐỊNH TRƯỚC — nói rõ (trước đây chữ «định trước» chỉ có nhờ câu mô hình đa biến; đề tài
        # không có mô hình đa biến — đo lặp RCT — thì bản thảo không phân biệt định trước/hậu kiểm)
        dn = sap.get("do_nhay")
        cau_dn = (f"Phân tích độ nhạy định trước trong SAP đã khoá: {dn}. "
                  if dn and sap_lock_text.startswith("kế hoạch phân tích thống kê (SAP) đã khoá")
                  else f"Phân tích độ nhạy: {dn or '[CẦN — từ SAP]'}. ")
        cau_dn += sap.get("phan_nhom") or ""
        # 08/12/2026 (việc 3, K18 TREND 2004 mục 10): quần thể và đơn vị phân tích đã khoá ở SAP §1 (chỉ khi câu SAP nêu
        # đơn vị phân tích — `hop_dong_sap.tom_tat_g7`)
        qt = sap.get("quan_the")
        cau_qt = f"Quần thể và đơn vị phân tích (SAP §1): {_ha_chu_dau(qt)}. " if qt else ""
        # 25/12/2026 (CONSORT 2025 mục 21b): ai được đưa vào phân tích chính và ở nhóm nào — SAP §4 đã khoá, bản thảo
        # không nói mà bảng kiểm vẫn «đạt» nhờ chữ «theo đề cương» của danh sách độ nhạy
        qc = sap.get("quan_the_chinh") if design_code == "rct" else None
        cau_qt += f"Quần thể phân tích chính: {_ha_chu_dau(qc)}. " if qc else ""
        # KTC chính khác 95% (thiết kế Simon: 90% hai phía) ⇒ câu cố định «mọi ước lượng kèm 95%CI» sai sự thật — chép
        # cách trình bày đã khoá ở SAP §4
        tb = sap.get("trinh_bay")
        cau_ci = (f"trình bày ước lượng theo SAP §4: {tb}" if tb and re.search(r"(?:KTC|CI)\s*(?!95)\d{2}\s*%", tb)
                  else "mọi ước lượng kèm 95%CI")
        return ["**§6 Phân tích thống kê:**  ",
                f"Phân tích theo {sap_lock_text}. Phần mềm: {phan_mem}. Mã phân tích do {CONG_CU_AI} viết và chạy theo "
                "kế hoạch này. " + cau_qt + method_line
                + (sap.get("thay_mo_hinh") or "") + cau_dn
                + f"Dữ liệu thiếu: {sap.get('du_lieu_thieu') or '[CẦN — multiple imputation m=20 hoặc complete case]'}. "
                + (f"{khong_kiem_dinh}.  " if khong_kiem_dinh else
                   cau_them + f"Ngưỡng ý nghĩa thống kê: {nguong_alpha}; {cau_ci}.  ")]

    return {"co_can_thiep": design_code in THIET_KE_CO_CAN_THIEP, "co_ket_cuc_phu": co_phu and not dinh_tinh or bool(phu),
            # định tính: không có dòng can thiệp/phơi nhiễm (G1 «không áp dụng»), §3 Kết quả là chủ đề, §5 là kiểm tra độ
            # tin cậy (trustworthiness — SAP §9), không có «Bảng 2 … 03_analysis.R» của phân tích định lượng
            "co_dong_can_thiep": not dinh_tinh,
            "nhan_ket_qua_chinh": ("**§3 Chủ đề rút ra từ phân tích dữ liệu định tính:**  " if dinh_tinh
                                   else "**§3 Kết cục chính — Bảng 2:**  "),
            "dong_bang_2": [] if dinh_tinh else ["*(Xem file Table2.docx — từ G6 03_analysis.R)*"],
            "s3_khung": (["[CẦN KẾT QUẢ THẬT — chủ đề, mô tả từng chủ đề và trích lời minh hoạ sau phân tích chủ đề]  "]
                         if dinh_tinh else []),
            "nhan_do_nhay": ("**§5 Kiểm tra độ tin cậy (trustworthiness):**  " if dinh_tinh
                             else "**§5 Phân tích nhạy cảm:**  "),
            "co_phu_phan_tich": bool(phu_lam) or not phu,
            "dong_phu_bo": ([f"Kết cục phụ không được phân tích: {'; '.join(f'{t} ({vi})' for t, vi in phu_bo)}.  "]
                            if phu_bo else []),
            "tom_tat_ket_cuc": tom_tat_ket_cuc, "muc_ket_cuc": muc_ket_cuc, "muc_phan_tich": muc_phan_tich}


def _hop_dong_sap(out_dir: Path, study: str) -> Optional[dict]:
    """Hợp đồng SAP máy đọc HỢP LỆ (G4_SAP_CONTRACT_<mã>.json — `hop_dong_sap`); thiếu/cũ/lệch ⇒ None (chốt G7-AUTO-05/06/08
    báo lỗi hợp đồng và chặn). G7 không tự dò chữ SAP (23/11/2026, bác sĩ duyệt «hợp đồng SAP máy đọc»)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    return HD.doc_hop_le(Path(out_dir), study)


#: phương pháp thay mô hình khi biến cố hiếm (mã của G6) ⇒ vế câu ở phần Phương pháp
_CAU_BIEN_CO_HIEM_G7 = {
    "firth": ("hồi quy logistic có phạt Firth, với khoảng tin cậy 95% theo hợp lý phạt hồ sơ và giá trị p theo kiểm định tỷ số "
              "hợp lý phạt"),
    "firth_dk": ("hồi quy logistic có điều kiện có phạt Firth theo bộ ghép, với khoảng tin cậy 95% theo hợp lý phạt hồ sơ và "
                 "giá trị p theo kiểm định tỷ số hợp lý phạt"),
    "firth_bootstrap_cum": ("hồi quy logistic có phạt Firth, với khoảng tin cậy 95% và giá trị p lấy từ bootstrap lấy mẫu lại "
                            "cả cụm"),
    "mo_ta_chinh_xac": ("số biến cố của từng nhóm, kèm khoảng tin cậy 95% chính xác Clopper–Pearson và giá trị p chính xác "
                        "Fisher"),
}
_VAI_BIEN_CO_HIEM_G7 = {"chinh": "phân tích kết cục chính", "phu": "kết cục phụ", "nhom_con": "phân nhóm",
                        "do_nhay": "phân tích độ nhạy", "mo_ta": "phân tích mô tả"}


def cau_bien_co_hiem_g7(out_dir: Path) -> str:
    """Câu Phương pháp nói mô hình nào đã được thay vì quá ít biến cố, thay bằng gì, ở phân tích nào (STROBE 12a, CONSORT 2025
    mục 21a). 25/12/2026 (đọc bài ghép cặp như phản biện): kết quả chính là hồi quy có phạt Firth mà phần Phương pháp chỉ
    nói hồi quy có điều kiện thường. Tác hại của thử nghiệm chỉ mô tả ở bản nộp nên không tính. Không thay mô hình nào ⇒ ""."""
    dung: dict[str, list[str]] = {}
    for x in _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6).get("phan_tich") or []:
        gate = str(x.get("gate") or "") if isinstance(x, dict) else ""
        if not _GATE_PHAN_TICH_G6.fullmatch(gate) or x.get("trang_thai") != "DA_CHAY" or _la_ton_hai(x):
            continue
        kq = _doc_json_g7(Path(out_dir) / f"{gate}_analysis_summary.json").get("bien_co_hiem") or {}
        ma = kq.get("phuong_phap")
        if ma in _CAU_BIEN_CO_HIEM_G7 and not kq.get("error"):  # chạy lỗi thì chưa dùng
            dung.setdefault(ma, []).append(_VAI_BIEN_CO_HIEM_G7.get(str(x.get("vai")), "phân tích khác"))
    return "".join(f"Khi nhóm ít hơn của kết cục có dưới 10 người cho mỗi tham số của mô hình, kế hoạch phân tích định trước thay mô "
                   f"hình đó bằng {_CAU_BIEN_CO_HIEM_G7[ma]}; cách này được dùng cho {_noi_va(list(dict.fromkeys(vai)))}. "
                   for ma, vai in dung.items())


def _sap_tom_tat(out_dir: Path, study: str) -> dict:
    """Điều đã KHOÁ ở SAP mà bản thảo cần — đọc từ HỢP ĐỒNG SAP (`hop_dong_sap.tom_tat_g7`): §9 độ nhạy (hoặc độ tin
    cậy của SAP định tính), §10 phần mềm, §6 dữ liệu thiếu/bão hoà, §12 α/số phía/loại giả thuyết, §3/§5 biến, §4 phương
    pháp và hiệu chỉnh cụm, §5 mô hình gộp, §13/§15 của RCT. Hợp đồng không hợp lệ ⇒ {} (các ô giữ nguyên chờ, cổng chặn
    với lỗi hợp đồng)."""
    import hop_dong_sap as HD  # noqa: PLC0415
    import so_sanh_phan_nhom as SPN  # noqa: PLC0415

    hd = _hop_dong_sap(out_dir, study)
    ra = HD.tom_tat_g7(hd)
    # 23/12/2026 (STROBE 12b, CONSORT 2025 mục 21d): phân nhóm định trước và phép so sánh giữa các phân nhóm (SAP §7).
    # Chỉ mục G6 ghi KHONG_CO_PHAN_NHOM ⇒ phân nhóm chỉ mô tả (tỷ lệ, chẩn đoán…), không viết là có kiểm định tương tác
    kh = (G7Q._read_json(Path(out_dir) / TEP_SAP_KET_QUA_G6) or {}).get("phan_nhom")
    cau = SPN.cau_phuong_phap(hd, (kh or {}).get("trang_thai") != "KHONG_CO_PHAN_NHOM",
                              _co_phan_nhom_gop(out_dir)) if hd else ""
    pm = phan_mem_da_chay_g7(out_dir) if hd else ""
    if hd and (thay := cau_bien_co_hiem_g7(out_dir)):
        ra["thay_mo_hinh"] = thay
    if hd and (ng := HD.chu_dai_nguong(HD.hua_du_bao(hd)["nguong"])):
        ra["dai_nguong"] = ng  # 24/12/2026 (TRIPOD+AI mục 12e): dải ngưỡng của đường cong quyết định
    return ra | ({"phan_nhom": cau} if cau else {}) | ({"phan_mem_da_chay": pm} if pm else {})


def bo_kiem_cheo_du_kien(cau: Any) -> str:
    """Câu phần mềm của SAP khi lùi về nó (G6 chưa ghi phiên bản thực chạy), bỏ vế KẾ HOẠCH chạy lại độc lập hay kiểm
    chéo: phần Phương pháp viết việc đã làm, mà tệp kiểm chéo chưa có thì chưa khai được. 24/12/2026: bài tổng quan gộp
    chép «R ≥ 4.3 (metafor) chạy lại độc lập … để kiểm tra chéo trước khi báo cáo»."""
    ve = [v.strip() for v in str(cau or "").split(";")]
    return "; ".join(v for v in ve if v and not G7Q._KHAI_KIEM_CHEO.search(v))


def _phan_mem_gan_g7(out_dir: Path, phan_tich: Any) -> str:
    """Vế gán đa trị của câu phần mềm (29/12/2026): SAP định gán theo loại biến thì lượt gán chính chạy bằng gói mice
    của R. Đọc tóm tắt của mọi phân tích đã chạy trong chỉ mục, vì phép gán có khi chỉ nằm ở phân tích phụ. Không có ⇒
    chuỗi rỗng."""
    for x in phan_tich if isinstance(phan_tich, list) else []:
        gate = str(x.get("gate") or "") if isinstance(x, dict) and x.get("trang_thai") == "DA_CHAY" else ""
        if not _GATE_PHAN_TICH_G6.fullmatch(gate):
            continue
        mi = _doc_json_g7(out_dir / f"{gate}_analysis_summary.json").get("multiple_imputation")
        gan = (mi.get("gan_bang") if isinstance(mi, dict) else None) or {}
        if gan.get("mice"):
            mice, r = (_mot_dong(gan.get(k), 20) for k in ("mice", "r"))
            return (f"; gán đa trị chạy bằng gói mice {mice} của R {r}, mỗi lần gán khớp lại mô hình trên một mẫu "
                    "bootstrap mới")
    return ""


def phan_mem_da_chay_g7(out_dir: Path) -> str:
    """Phần mềm và phiên bản THỰC chạy ở G6: Python và gói thống kê từ chỉ mục SAP, R và SPSS từ lượt kiểm chéo KHỚP của
    phân tích chính (24/12/2026: bản thảo từng chép câu kế hoạch của SAP «R ≥ 4.3 … khi SAP có»). Chỉ mục chưa ghi phiên
    bản ⇒ chuỗi rỗng, giữ câu của SAP."""
    d = Path(out_dir)
    chi_muc = _doc_json_g7(d / TEP_SAP_KET_QUA_G6)
    pm = chi_muc.get("phan_mem")
    if not (isinstance(pm, dict) and pm.get("python")):
        return ""
    tt = _doc_json_g7(d / "G6_analysis_summary.json")
    song_con = "kaplan_meier" in tt  # lifelines chỉ dùng cho phân tích sống còn
    # STREGA 2009 mục 12a, STROBE-MR 2021 mục 9a: phần mềm, phiên bản VÀ thiết lập đã dùng
    bo_may = {"di_truyen": "mo_hinh_lien_quan_di_truyen", "mr": "mo_hinh_mr"}.get(str(tt.get("loai_dac_thu")))
    thiet_lap = importlib.import_module(bo_may).cau_thiet_lap(tt.get("dac_thu") or {}) if bo_may else ""
    goi = ", ".join(f"{k} {v}" for k, v in (pm.get("goi") or {}).items() if k != "lifelines" or song_con)
    cheo = _doc_json_g7(d / "G6_kiem_cheo.json").get("phan_mem") or {}
    ten = []
    for khoa, tep, truong in (("r", "G6_r_ket_qua.json", "r_phien_ban"), ("spss", "G6_spss_ket_qua.json", "spss_phien_ban")):
        ban = re.search(r"\d+(?:\.\d+)+", str(_doc_json_g7(d / tep).get(truong) or ""))
        if (cheo.get(khoa) or {}).get("trang_thai") == "KHOP" and ban:
            ten.append(f"{'R' if khoa == 'r' else 'IBM SPSS Statistics'} {ban[0]}")
    return (f"Python {pm['python']}" + (f" ({goi})" if goi else "")
            + (f"; {thiet_lap}" if thiet_lap else "") + _phan_mem_gan_g7(d, chi_muc.get("phan_tich"))
            + (f"; ước lượng của phân tích chính được tính lại độc lập bằng {' và '.join(ten)} và cho kết quả khớp" if ten else ""))


_KHUNG_SO_SANH = {"superiority": "vượt trội", "non_inferiority": "không kém", "non-inferiority": "không kém",
                  "equivalence": "tương đương",
                  # 15/12/2026 (thí điểm/khả thi — CONSORT 2025 mục 9): ước lượng theo độ chính xác, không kiểm định
                  "descriptive_precision": "thăm dò ước lượng (exploratory), không kiểm định giả thuyết so sánh giữa nhóm"}


def _g1_g2_g7(out_dir: Path) -> tuple[dict, dict]:
    try:
        gp = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params") or {})
    except (OSError, ValueError, AttributeError):
        return {}, {}
    return (gp.get("G1") or {}), (gp.get("G2") or {})


#: chú thích máy trong giá trị đã chốt: «(G0 treatment/superiority)» của G1, «(SPIRIT 15d)» của đặc tả PI khai ở G10
_CHU_THICH_MAY_RE = re.compile(r"\s*\((?:G\d+\b[^)]*|SPIRIT(?: 2025)?\s+(?:mục\s+)?\d+[a-z]?)\)")


def _gia_tri_chot(v: Any) -> str:
    """Giá trị đã chốt dùng được trong văn bản: gộp khoảng trắng, bỏ chú thích máy «(G0 …)», «(SPIRIT 15d)»; còn [CẦN]
    hoặc «Không áp dụng» ⇒ chuỗi rỗng (bỏ dòng). Danh sách nối bằng «; » (bỏ tiền tố mã «khac:»)."""
    if isinstance(v, (list, tuple)):
        v = "; ".join(re.sub(r"^[a-z_]+:", "", str(x)).strip() for x in v if str(x).strip())
    v = _CHU_THICH_MAY_RE.sub("", re.sub(r"\s+", " ", str(v or ""))).strip().rstrip(".")
    return "" if (not v or "[CẦN" in v.upper() or v.lower().startswith("không áp dụng")) else v


#: hướng thời gian suy từ loại tuyển mẫu G2 (STROBE 4, STARD 5)
_HUONG_THEO_TUYEN_MAU = {"PROSPECTIVE_NEW_PARTICIPANTS": "thu thập tiến cứu trên người tham gia mới",
                         "RETROSPECTIVE_SECONDARY_DATA": "hồi cứu trên dữ liệu có sẵn"}


def _khoi_doi_tuong_g7(out_dir: Path) -> list[str]:
    """Dòng bổ sung cho §2 Đối tượng (22/11/2026, K18 — STROBE 4, 6a, 6b, 8; STARD 5, 9; CROSS 6b): cách tuyển chọn,
    định nghĩa ca, nguồn chứng và tiêu chí ghép, cách thu thập số liệu, hướng thời gian — chép nguyên chữ G1/G2 đã chốt."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    g1, g2 = _g1_g2_g7(out_dir)
    dong = []
    tu = BTTK.tu_doi_chung(_doc_meta_g7(out_dir))  # ca bắt chéo: đối chứng là thời gian khác của chính người bệnh
    for khoa, nhan in (("recruitment_strategy", "Cách tuyển chọn"), ("case_definition", "Định nghĩa ca"),
                       ("control_source", "Thời gian đối chứng" if tu else "Nguồn nhóm chứng và ghép cặp"),
                       ("data_collection_method", "Cách thu thập số liệu")):
        if _gia_tri_chot(g1.get(khoa)):
            dong.append(f"*{nhan}:* {_gia_tri_chot(g1.get(khoa))}.  ")
    huong = _HUONG_THEO_TUYEN_MAU.get(str(g2.get("recruitment_mode") or "").strip())
    if huong:
        dong.append(f"*Hướng thời gian:* {huong}.  ")
    # 05/12/2026 (lượt trọn vòng 5, K18 STROBE 6a): cách theo dõi của biến thể (ITS: theo dõi chuỗi theo khoảng đo)
    theo_doi = BTTK.ban_thao_g7(_doc_meta_g7(out_dir), "theo_doi")
    if not theo_doi and GC.resolve_design_code(Path(out_dir))[0] == "cohort":
        # 27/12/2026: thuần tập không có biến thể thì lịch theo dõi đã chốt ở G1 không được in (STROBE 6a)
        theo_doi = _gia_tri_chot(g1.get("follow_up_schedule"))
    if theo_doi:
        dong.append(f"*Cách theo dõi:* {_ha_dau(theo_doi)}.  ")
    gioi = _gioi_tinh_g7(out_dir).get("doi_tuong")
    return [*dong, f"*Giới tính của người tham gia:* {gioi}  "] if gioi else dong


def _gioi_tinh_g7(out_dir: Path) -> dict:
    """Đoạn về giới tính của phần Giới thiệu và phần Đối tượng (26/12/2026, SAGER 2016 B1.1, B1.5, B1.6) từ lời khai G1 và
    SAP §7 đã khoá (`gioi_tinh_sager.dong_ban_thao`); đề tài không phân nhóm nam, nữ và không khai ⇒ {}."""
    import gioi_tinh_sager as GTS  # noqa: PLC0415
    import hop_dong_sap as HD  # noqa: PLC0415

    out_dir = Path(out_dir)
    return GTS.dong_ban_thao(_doc_meta_g7(out_dir), HD.dong(_hop_dong_sap(out_dir, out_dir.name), 7), _o_can)


#: 24/12/2026: nghiên cứu chẩn đoán và mô hình dự báo không có «can thiệp/phơi nhiễm» — (nhãn Tóm tắt, tiêu đề §3)
_NHAN_PHOI_NHIEM = {"diagnostic": ("Index test", "Xét nghiệm đánh giá"), "prediction": ("Predictors", "Yếu tố dự báo")}
#: biến thể chạy trên mã quan sát mà yếu tố nghiên cứu là một can thiệp hoặc một chương trình
_BIEN_THE_CAN_THIEP = frozenset({"before_after", "interrupted_time_series", "quality_improvement", "implementation",
                                 "quasi_experimental", "single_arm"})
#: biến thể không có can thiệp lẫn phơi nhiễm theo nghĩa thường, hoặc có thể là một trong hai ⇒ giữ nhãn chung
_BIEN_THE_NHAN_CHUNG = frozenset({"case_series", "case_report", "consensus_delphi", "method_agreement"})


def nhan_phoi_nhiem_g7(design_code: str, bien_the: str = "") -> tuple[str, str]:
    """(nhãn ở Tóm tắt, tên mục §3 Phương pháp) đúng loại nghiên cứu. 25/12/2026: bài thử nghiệm ngẫu nhiên ghi «Can
    thiệp/phơi nhiễm», bài bệnh–chứng ghi «Phơi nhiễm/Can thiệp»; người đọc phải tự đoán đề tài là loại nào."""
    if design_code in _NHAN_PHOI_NHIEM:
        return _NHAN_PHOI_NHIEM[design_code]
    if design_code in ("rct", "non_randomized") or bien_the in _BIEN_THE_CAN_THIEP:
        return "Intervention", "Can thiệp"
    if design_code in ("cohort", "case_control", "cross_sectional") and bien_the not in _BIEN_THE_NHAN_CHUNG:
        return "Exposure", "Phơi nhiễm"
    return "Intervention/Exposure", "Phơi nhiễm/Can thiệp"


def _khoi_chan_doan_du_bao_g7(out_dir: Path, design_code: str) -> list[str]:
    """Khối riêng của nghiên cứu chẩn đoán (STARD 2015 mục 10–13) và mô hình dự báo (TRIPOD+AI 2024 mục 5–9) — 22/11/2026,
    K18: bản thảo chỉ in «`fib4` — Chỉ số FIB-4 (nguồn: Xét nghiệm máu)» dù G1 đã chốt xét nghiệm đánh giá, chuẩn tham
    chiếu (kể cả làm mù người đọc), bệnh đích; dự báo đã chốt yếu tố dự báo và khung thời gian dự báo."""
    g1, _g2 = _g1_g2_g7(out_dir)
    if design_code == "diagnostic":
        cap = (("intervention_or_exposure", "Xét nghiệm đánh giá"), ("reference_standard", "Chuẩn tham chiếu"),
               ("target_condition", "Bệnh đích"))
        tieu_de = "**§3c Xét nghiệm đánh giá và chuẩn tham chiếu (STARD 2015 mục 10–13):**  "
    elif design_code == "prediction":
        cap = (("candidate_predictors", "Yếu tố dự báo ứng viên"),
               ("predictor_selection", "Cách chọn yếu tố vào mô hình"),  # 24/12/2026: TRIPOD+AI 2024 mục 9a
               ("prediction_horizon", "Khung thời gian dự báo"))
        tieu_de = "**§3c Yếu tố dự báo và khung thời gian dự báo (TRIPOD+AI 2024 mục 8–9):**  "
    else:
        return []
    dong = [f"*{nhan}:* {_gia_tri_chot(g1.get(k))}.  " for k, nhan in cap if _gia_tri_chot(g1.get(k))]
    if design_code == "diagnostic" and not _gia_tri_chot(g1.get("target_condition")):
        dong.append("*Bệnh đích:* [CẦN — bệnh hoặc tình trạng mà chuẩn tham chiếu xác định]  ")
    return [tieu_de, *dong, ""] if dong else []


#: trường của khối thử nghiệm mà PI khai ở study_meta (G1 không có) → các khoá đọc theo thứ tự
_KHAI_PI_RCT = {"blinding_how": ("blinding_how",),
                "allocation_access_control": ("allocation_access_control", "allocation_access")}


def _khoi_rct_g7(out_dir: Path, sap: Optional[dict], hypothesis_type: str) -> list[str]:
    """Khối phương pháp riêng của thử nghiệm ngẫu nhiên (22/11/2026, K18 — CONSORT 2025 mục 9, 13, 15, 16b, 17–20).

    Đo trên bản thảo RCT giả lập: §2–§6 dựng theo khuôn quan sát, KHÔNG có loại thử nghiệm/tỷ lệ phân bổ/khung so sánh,
    mô tả nhóm chứng, cách tạo trình tự, giấu phân bổ, làm mù, định nghĩa tổn hại hay phân tích giữa kỳ — dù G1 đã chốt
    `design_rationale`, `comparator`, `randomisation`, `allocation_concealment`, `blinding`… và SAP §13, §15 đã khoá. Mỗi
    dòng chép NGUYÊN chữ trường đã chốt; trường vắng/còn [CẦN]/«Không áp dụng» ⇒ bỏ dòng (K18 sẽ báo thiếu đúng mục)."""
    g1, _g2 = _g1_g2_g7(out_dir)
    sap = sap or {}
    o = _gia_tri_chot  # bỏ chú thích máy «(G0 treatment/superiority)» — văn bản người đọc không mang dấu vết

    khung = _KHUNG_SO_SANH.get(str(hypothesis_type or "").strip().lower(), "")
    dong = []
    if o(g1.get("design_rationale")) or khung:
        dong.append("*Thiết kế thử nghiệm:* " + "; ".join(x for x in (o(g1.get("design_rationale")),
                                                                     f"khung so sánh {khung}" if khung else "") if x)
                    + ".  ")
    if o(g1.get("intervention_or_exposure")):
        dong.append(f"*Nhóm can thiệp:* {o(g1.get('intervention_or_exposure'))}"
                    + (f"; {_ha_dau(o(g1.get('intervention_dose_adherence')))}"
                       if o(g1.get("intervention_dose_adherence")) else "") + ".  ")
    meta = _doc_meta_g7(out_dir)
    for khoa, nhan in (("comparator", "Nhóm chứng"), ("randomisation", "Tạo trình tự ngẫu nhiên"),
                       ("allocation_concealment", "Giấu phân bổ"),
                       # 25/12/2026 (CONSORT 2025 mục 17a, 19): ai tạo và giữ trình tự. PI khai ở study_meta, đề cương
                       # nộp đã in; bản thảo thiếu dòng này mà bảng kiểm vẫn «đạt» nhờ chữ «người không tham gia» của câu
                       # giấu phân bổ
                       ("allocation_access_control", "Kiểm soát tiếp cận trình tự"), ("blinding", "Làm mù"),
                       # 22/11/2026 (CONSORT 2025 mục 20b): cách làm mù và độ tương tự của can thiệp — G1 không có
                       # trường này; PI khai `blinding_how` ở study_meta (cùng khoá research_study_spec đọc cho G10)
                       ("blinding_how", "Cách làm mù và độ tương tự của can thiệp"),
                       ("follow_up_schedule", "Lịch đánh giá"),
                       ("stopping_rescue_rules", "Tiêu chí ngừng can thiệp cho từng người tham gia")):
        gt = o(g1.get(khoa)) or (_khai_pi_g7(meta, *_KHAI_PI_RCT[khoa]) if khoa in _KHAI_PI_RCT else "")
        if gt:
            dong.append(f"*{nhan}:* {gt}.  ")
    if o(sap.get("ton_hai")):
        dong.append(f"*Tổn hại:* {o(sap.get('ton_hai'))}"
                    + (f"; cách đánh giá: {_ha_dau(o(sap.get('danh_gia_ton_hai')))}" if o(sap.get("danh_gia_ton_hai"))
                       else "") + ".  ")
    if o(sap.get("giua_ky")) or o(sap.get("quy_tac_dung")):
        dong.append("*Phân tích giữa kỳ và quy tắc dừng:* " + "; ".join(
            x for x in (f"có phân tích giữa kỳ: {_ha_dau(o(sap.get('giua_ky')))}" if o(sap.get("giua_ky")) else "",
                        f"quy tắc dừng: {_ha_dau(o(sap.get('quy_tac_dung')))}" if o(sap.get("quy_tac_dung")) else "")
            if x) + ".  ")
    if o(sap.get("tuan_thu")):
        dong.append(f"*Theo dõi tuân thủ:* {o(sap.get('tuan_thu'))}.  ")
    if not dong:
        return []
    return ["**§3b Thiết kế thử nghiệm, can thiệp, ngẫu nhiên hoá và làm mù "
            "(CONSORT 2025 mục 9, 13, 15, 16b, 17–20):**  ", *dong, ""]


#: biến định danh nghiên cứu của bảng trích xuất — không phải «data item» (PRISMA 10b)
_BIEN_DINH_DANH_TQ = re.compile(r"^(study|record|trial)_id$", re.IGNORECASE)


def _nhan_sap_tq(hd: Optional[dict], so: int) -> list[tuple[str, str]]:
    """Các gạch «- **Nhãn:** giá trị» đã điền của SAP §so — từ HỢP ĐỒNG SAP (bỏ chú thích «điền sẵn…», ô [CẦN],
    «Không áp dụng»)."""
    import hop_dong_sap as HD  # noqa: PLC0415
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    ra = []
    for nhan, gia_tri in HD.cac_nhan(hd, so):
        v = _gia_tri_chot(QD.GHI_CHU_DIEN_SAN_RE.sub("", gia_tri))
        if v and QD.co_noi_dung(v):
            ra.append((nhan, v))
    return ra


def _du_kien_tong_quan_g7(out_dir: Path, study: str) -> dict:
    """Dữ kiện ĐÃ CHỐT của tổng quan hệ thống dùng cho §3d và tóm tắt: nguồn/ngày tìm, chiến lược tìm, chọn nghiên cứu
    (G1); tổng hợp định lượng §5, phân nhóm §7, trình bày §3/§11 (SAP); tài trợ (G7 khi PI đã khai)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    g1, _g2 = _g1_g2_g7(out_dir)
    hd = _hop_dong_sap(Path(out_dir), study)
    try:
        g7 = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params")
              or {}).get("G7") or {}
    except (OSError, ValueError, AttributeError):
        g7 = {}
    # 25/12/2026: câu «Trình bày» ở §4 của SAP (cách biểu diễn kết quả từng nghiên cứu, PRISMA 2020 mục 13c) chưa từng
    # tới bản thảo, còn §3 đưa sang cả dòng liệt kê tên biến mà máy điền từ ma trận mục tiêu–biến
    cau4 = next((v for n, v in _nhan_sap_tq(hd, 4) if n.lower().startswith("trình bày")), "")
    for cu, moi in (("95%CI", "KTC 95%"), (" + ", " kèm "), ("p-value", "giá trị p")):
        cau4 = cau4.replace(cu, moi)
    trinh_bay = [cau4.rstrip(". "), *(
        re.sub(r",?\s*(PRISMA|CONSORT|STROBE) \d{4}$", "", x).strip().rstrip(".") for x in HD.gach(hd, 3)
        if not re.match(r"\*\*Biến (?:mô tả|tổn hại)", x))]
    bang = [re.sub(r"\s*\((PRISMA|CONSORT|STROBE)[^)]*\)", "", re.sub(r"^Bảng\s+[\w.]+,\s*", "", t)).strip()
            for t in HD.bang(hd) if not re.match(r"Bảng\s+MT\d", t)]
    return {
        "nguon": _gia_tri_chot(g1.get("information_sources")), "ngay_tim": _gia_tri_chot(g1.get("search_last_date")),
        "chien_luoc": _gia_tri_chot(g1.get("search_strategy")),
        "chon_nc": _gia_tri_chot(g1.get("study_selection_process")),
        "tong_hop": _nhan_sap_tq(hd, 5), "phan_nhom": _nhan_sap_tq(hd, 7),
        "trinh_bay": [x for x in trinh_bay if x] + [f"bảng {_ha_dau(t)}" for t in bang if t],
        "tai_tro": _gia_tri_chot(g7.get("funding_declared")) if isinstance(g7, dict) else "",
    }


def _khoi_rob_me_g7(out_dir: Path) -> list[str]:
    """PRISMA 2020 mục 21 (15/12/2026): nguy cơ sai lệch do thiếu bằng chứng cho TỪNG phép gộp — chép đúng phán xét
    nhóm tổng quan đã khai ở `gate_params.G6.rob_me` (ROB-ME, cổng G6-AUTO-18), không thêm lời. Không áp dụng (tổng
    quan phạm vi/ô/gộp mạng lưới, không gộp định lượng) ⇒ []. Áp dụng mà chưa khai đủ ⇒ một ô [CẦN…] (G6 đã chặn)."""
    meta = _doc_meta_g7(Path(out_dir))
    if not ROBME.ap_dung(meta, "sr_ma"):
        return []
    dong = ROBME.dong_ban_thao(meta)
    if not dong:
        return ["[CẦN NHÓM TỔNG QUAN — phán xét nguy cơ sai lệch do thiếu bằng chứng cho từng phép gộp "
                "(gate_params.G6.rob_me, G6-AUTO-18)]  ", ""]
    return ["**Nguy cơ sai lệch do thiếu bằng chứng (PRISMA 2020 mục 21):**  ", *[f"{d}  " for d in dong], ""]


def _khoi_tong_quan_g7(out_dir: Path, study: str, redcap_vars: Optional[list]) -> list[str]:
    """Khối phương pháp riêng của tổng quan hệ thống/phân tích gộp (22/11/2026, K18 — PRISMA 2020 mục 5–15).

    Đo trên bản thảo tổng quan giả lập (ZZCANARY-TONG-QUAN-GOP): §2–§6 dựng theo khuôn nghiên cứu gốc nên KHÔNG có nguồn
    thông tin và ngày tìm cuối (PRISMA 6), chiến lược tìm (7), quy trình sàng lọc theo giai đoạn (8), biến trích xuất
    (10b), cách lập bảng (13c), khảo sát không đồng nhất và cách nhóm nghiên cứu (5, 13e), đánh giá mức chắc chắn (15) —
    dù G1 đã chốt `information_sources`, `search_last_date`, `search_strategy`, `study_selection_process` và SAP §3, §5,
    §7, §11 đã khoá. Mỗi dòng chép NGUYÊN chữ dữ kiện đã chốt; trường vắng/còn [CẦN]/«Không áp dụng» ⇒ bỏ dòng (K18 báo
    thiếu đúng mục). Không có câu mẫu và không thêm ô [CẦN] mới."""
    dk = _du_kien_tong_quan_g7(out_dir, study)
    dong = []
    if dk["nguon"]:
        dong.append(f"*Nguồn thông tin:* {dk['nguon']}" + (f"; tìm lần cuối ngày {dk['ngay_tim']}" if dk["ngay_tim"]
                                                            else "") + ".  ")
    if dk["chien_luoc"]:
        dong.append(f"*Chiến lược tìm:* {dk['chien_luoc']}.  ")
    if dk["chon_nc"]:
        dong.append(f"*Chọn nghiên cứu:* {dk['chon_nc']}.  ")
    # trường `calc` máy tính từ trường khác, không phải số liệu trích từ bài gốc
    bien = [str(v.get("label") or "").strip() for v in (redcap_vars or [])
            if not _BIEN_DINH_DANH_TQ.match(str(v.get("variable") or "")) and str(v.get("label") or "").strip()
            and str(v.get("type") or "").strip().lower() != "calc"]
    if bien:
        dong.append(f"*Biến trích xuất từ mỗi nghiên cứu (từ điển dữ liệu):* {'; '.join(bien)}.  ")
    dong += [f"*{nhan}:* {gia_tri}.  " for nhan, gia_tri in dk["tong_hop"] + dk["phan_nhom"]]
    if dk["trinh_bay"]:
        dong.append(f"*Trình bày kết quả:* {'; '.join(_ha_dau(x) for x in dk['trinh_bay'])}.  ")
    if not dong:
        return []
    meta = _doc_meta_g7(out_dir)
    if ROBME.ap_dung(meta, "sr_ma") and ROBME.dong_ban_thao(meta):
        # 25/12/2026: phần Kết quả có phán xét ROB-ME cho từng phép gộp mà Phương pháp không nói đã dùng công cụ nào
        dong.append("*Nguy cơ sai lệch do thiếu bằng chứng:* đánh giá bằng công cụ ROB-ME 2023 cho từng phép gộp, xét cả "
                    "kết quả đã biết là vắng và nghiên cứu có thể không được công bố.  ")
    # mỗi dữ kiện một đoạn: yếu tố «cùng đoạn» của K18 (PRISMA 8, 11 — số người + độc lập + công cụ/giai đoạn) không
    # được ghép chữ của hai dòng khác nhau (22/11/2026: «RoB 2» của dòng biến trích xuất + «Hai người … độc lập» của dòng
    # chọn nghiên cứu từng làm mục 11 «đạt» khi chưa ai chốt người đánh giá nguy cơ sai lệch)
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    nhan = ("PRISMA-ScR mục 6–14" if BTTK.khong_gop_dinh_luong(_doc_meta_g7(out_dir)) else "PRISMA 2020 mục 5–15")
    return [f"**§3d Nguồn tìm, chọn nghiên cứu, trích xuất và tổng hợp ({nhan}):**  ",
            *[x for d in dong for x in (d, "")]]


def _tom_tat_tong_quan_g7(out_dir: Path, study: str) -> list[str]:
    """Dòng tóm tắt riêng của tổng quan (PRISMA 2020 for Abstracts A4, A6, A11) từ dữ kiện đã chốt; trường vắng ⇒ bỏ
    dòng. Đánh giá nguy cơ sai lệch (A5 — đặc tả PI), số nghiên cứu/người tham gia (A7 — tóm tắt G6), ô hạn chế (A9 —
    tác giả viết): `khoi_chuan_bao_cao_g7` (22/11/2026, chiều)."""
    dk = _du_kien_tong_quan_g7(out_dir, study)
    mo_hinh = next((v for n, v in dk["tong_hop"] if re.match(r"Mô hình", n, re.IGNORECASE)), "")
    thuoc_do = next((v for n, v in dk["tong_hop"] if re.match(r"Thước đo", n, re.IGNORECASE)), "")
    dong = []
    if dk["nguon"]:
        dong += [f"**Information sources:** {dk['nguon']}" + (f"; tìm lần cuối ngày {dk['ngay_tim']}" if dk["ngay_tim"]
                                                               else "") + ".  ", ""]
    phan = [y for y in (thuoc_do, mo_hinh) if y]
    if phan:
        dong += ["**Synthesis methods:** " + "; ".join([phan[0]] + [_ha_dau(y) for y in phan[1:]]) + ".  ", ""]
    if dk["tai_tro"]:
        dong += [f"**Funding:** {dk['tai_tro']}.  ", ""]
    return dong


#: lý do miễn đồng thuận suy từ loại tuyển mẫu đã khai ở G2 (`approve_gate --g2-recruitment-mode`)
_LY_DO_MIEN_THEO_TUYEN_MAU = {
    "RETROSPECTIVE_SECONDARY_DATA": "nghiên cứu hồi cứu trên dữ liệu thứ cấp có sẵn, không tiếp xúc người tham gia",
}


def _ly_do_mien_g7(out_dir: Path) -> Optional[str]:
    """Lý do của quyết định miễn đồng thuận cho §7 (22/11/2026, K18 — TT43/2024 Điều 7 khoản 1 điểm b): bản thảo cũ chỉ
    viết «Hội đồng Đạo đức chấp thuận MIỄN lấy phiếu đồng thuận» mà không nêu vì sao. Lấy từ `gate_params.G2.
    recruitment_mode` đã chốt; loại khác ⇒ None (không bịa lý do)."""
    try:
        gp = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params") or {})
    except (OSError, ValueError, AttributeError):
        return None
    # 10/12/2026 (YC-06, ngẫu nhiên Mendel — K18 TT43-Đ7.1b): biến thể khai lý do miễn riêng (thống kê tóm tắt công khai,
    # không liên hệ ai) ⇒ cùng lý do đề cương nộp đã in (`sinh_de_cuong_nop_hoi_dong.don_mien_dong_thuan`)
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ly_bt = BTTK.tra(_doc_meta_g7(out_dir)).get("ly_do_mien_dong_thuan")
    if ly_bt:
        return _ha_dau(str(ly_bt)).rstrip(".")
    return _LY_DO_MIEN_THEO_TUYEN_MAU.get(str((gp.get("G2") or {}).get("recruitment_mode") or "").strip())


#: trang bản ghi của nơi đăng ký mà đường dẫn suy được chắc chắn từ mã số; nơi khác chờ tác giả khai
_TRANG_DANG_KY = ((re.compile(r"\bNCT\d{8}\b", re.IGNORECASE), "https://clinicaltrials.gov/study/"),
                  (re.compile(r"\bISRCTN\d{8}\b", re.IGNORECASE), "https://www.isrctn.com/"))


def _dang_ky_da_ky_g7(out_dir: Path, ma: str) -> dict:
    """Khối đăng ký người ký khai lúc duyệt G2 (phụ lục kiểm toán của gói đạo đức), chỉ khi nói về CHÍNH mã `ma`."""
    import g2_quality_gate as G2Q  # noqa: PLC0415

    try:
        ky = G2Q.extract_attestation((Path(out_dir) / f"G2_A3_ETHICS_PACKAGE_{Path(out_dir).name}.md").read_text(
            encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return {}
    dk = ky.get("registration") if isinstance(ky.get("registration"), dict) else {}
    so = str(dk.get("registration_id") or "").strip()
    return dk if so and so.casefold() in ma.casefold() else {}


def _dang_ky_g7(out_dir: Path, registration: str) -> str:
    """Câu đăng ký đủ cơ quan, mã số, đường dẫn và ngày (CONSORT 2025 mục 2). Mã còn ô [CẦN] hoặc «Không …» ⇒ giữ nguyên.

    25/12/2026: nơi và ngày đăng ký lấy từ khối người ký khai lúc duyệt G2 trước, rồi mới tới `gate_params.G2` của
    study_meta. Trước đó chỉ đọc study_meta, nên ngày bác sĩ khai bằng `approve_gate.py --g2-registration-date` không
    tới được bản thảo nào. Thử nghiệm đăng ký ở nơi máy không suy được đường dẫn ⇒ ô chờ tác giả."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import gate_contract as GC  # noqa: PLC0415

    reg = str(registration or "").strip()
    if not reg or reg.startswith("[CẦN") or reg.lower().startswith("không"):
        return reg
    meta = _doc_meta_g7(out_dir)
    g2, ky = (meta.get("gate_params") or {}).get("G2") or {}, _dang_ky_da_ky_g7(out_dir, reg)
    noi = str(ky.get("registry") or g2.get("registration_registry") or "").strip()
    ngay = str(ky.get("registration_date") or g2.get("registration_date") or "").strip()
    trang = next((goc + m[0].upper() for mau, goc in _TRANG_DANG_KY if (m := mau.search(reg))),
                 str(g2.get("registration_url") or "").strip())
    if not trang and BTTK.phan_loai_de_tai(meta, GC.resolve_design_code(Path(out_dir), default="")[0])[0] is True:
        trang = _o_can("đường dẫn tới bản ghi đăng ký, khai ở gate_params.G2.registration_url")
    if noi and noi.lower() not in reg.lower():
        reg = f"{noi} {reg}"
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", ngay)
    ngay = "/".join(reversed(m.groups())) if m else ngay
    return (reg + (f", {trang}" if trang and trang not in reg else "")
            + (f" (đăng ký ngày {ngay})" if ngay and ngay not in reg else ""))


def _nguon_tham_so_g3(out_dir: Path, effect_type: str) -> Optional[str]:
    """Nguồn của tham số hiệu ứng đã chốt ở G3 (`gate_params.G3.<…>_source`) cho câu cỡ mẫu §5.

    22/11/2026 (K18, STROBE 10/CONSORT 16a): bản thảo cũ in «với OR = 1.84 (từ y văn)» — khẳng định có nguồn mà không dẫn
    nguồn, trong khi G3 đã chốt «PMID: 23137151 (Castellsague 2012, Drug Saf) — …»; với cắt ngang, «PREVALENCE = 0.5 (từ y
    văn)» còn sai bản chất: G3 ghi «Giả định p = 0,5 cho cỡ mẫu lớn nhất khi chưa có ước tính tại cơ sở». Lấy phần trước
    « — » (định danh + tác giả, năm, tạp chí) hoặc nguyên câu giả định; không có ⇒ None (câu cỡ mẫu giữ ô [CẦN])."""
    try:
        gp = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params") or {})
        g3 = gp.get("G3") or {}
    except (OSError, ValueError, AttributeError):
        return None
    tt = str(effect_type or "").upper()
    khoa = ("prevalence_source", "effect_source") if tt in ("PREVALENCE", "P", "PROPORTION") else (
        "effect_source", "margin_source", "prevalence_source")
    for k in khoa:
        v = re.sub(r"\s+", " ", str(g3.get(k) or "")).strip()
        if v and "[CẦN" not in v.upper() and not v.lower().startswith("không áp dụng"):
            return v.split(" — ")[0].strip() if v.upper().startswith(("PMID", "DOI")) else v
    return None


def _hon_hop_g7(out_dir: Path) -> Optional[str]:
    """Câu mô tả thiết kế HỖN HỢP cho Phương pháp §1 (17/11/2026): mô hình (Creswell & Plano Clark), cấu phần định tính,
    thời điểm và cách tích hợp; chuẩn báo cáo GRAMMS + COREQ kèm PMID (đã tra PubMed 17/11/2026) để A12 kiểm rút bài
    trước khi đề cương nộp dẫn hai chuẩn này. Đề tài không khai `gate_params.G1.mixed_methods` ⇒ None."""
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not HH.khoi(meta):
        return None
    mt, dt, th = HH.mo_ta(meta), HH.dinh_tinh(meta), HH.tich_hop(meta)

    def _c(x: Any) -> str:
        return _ha_chu_dau(str(x or "").strip().rstrip("."))

    cau = f"Thiết kế hỗn hợp định lượng – định tính theo mô hình {mt['ten']}: {mt['mo_ta']}; {mt['uu_tien']}."
    if dt.get("central_phenomenon"):
        cau += (f" Cấu phần định tính tìm hiểu {_c(dt.get('central_phenomenon'))} bằng "
                f"{_c(dt.get('data_collection_method'))}; phân tích {_c(dt.get('phan_tich'))}.")
    if th.get("cach"):
        cau += f" Tích hợp: {_c(th.get('thoi_diem'))}; {_c(th.get('cach'))}."
    return cau + (" Báo cáo theo GRAMMS (O'Cathain 2008, PMID 18416914) và COREQ cho cấu phần định tính "
                  "(Tong 2007, PMID 17872937).")


def _boi_canh_vn(out_dir: Path) -> Optional[str]:
    """Lý do cần nghiên cứu tại bối cảnh này = biện minh tính mới PI đã chốt ở G0 (novelty_justification)."""
    try:
        g0 = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params") or {}
              ).get("G0") or {}
    except (OSError, ValueError, AttributeError):
        return None
    v = str(g0.get("novelty_justification") or "").strip()
    v = re.sub(r"\s*\((?:GIẢ LẬP|giả lập)[^)]*\)", "", v)
    return v if v and "[CẦN" not in v.upper() else None


#: vế nêu khoảng trống mở bằng một trong các từ này; so ý lặp thì bỏ chúng và các từ nối không mang nghĩa riêng
_TU_MO_KHOANG_TRONG = re.compile(r"^(?:tuy nhiên,?\s+|nhưng\s+)?(?:hiện\s+)?(?:còn\s+)?(?:chưa có|chưa biết|thiếu)\b", re.I)
_TU_KHONG_NGHIA = frozenset("chưa có thiếu còn hiện tại ở trên cho với của về và trong những các nào này".split())


def _bo_ve_khoang_trong_lap(boi_canh: str, khoang_trong: str) -> str:
    """Bỏ khỏi câu bối cảnh vế «chưa có …» nói lại đúng khoảng trống vừa nêu ở câu ngay trước (24/12/2026).

    Khoảng trống lấy từ G1, bối cảnh lấy từ biện minh tính mới ở G0; hai chỗ thường cùng kết bằng một ý nên bài in «thiếu
    thuần tập trên người cao tuổi ngoại trú Việt Nam. … ; chưa có thuần tập trên người cao tuổi ngoại trú Việt Nam».
    Chỉ bỏ vế mà MỌI từ mang nghĩa đã có ở câu trước; vế thêm dù một thông tin thì giữ nguyên."""
    def tu(x: str) -> set:
        return {t for t in re.findall(r"[^\W_]+", str(x).lower()) if t not in _TU_KHONG_NGHIA}
    da_noi = tu(khoang_trong)
    ve = re.split(r";\s+", str(boi_canh or "").strip().rstrip("."))
    con = [v for v in ve if not (_TU_MO_KHOANG_TRONG.match(v.strip()) and tu(v) <= da_noi)]
    return "; ".join(con)


def _ha_dau(x: str) -> str:
    """Hạ chữ hoa đầu câu khi ghép vào giữa câu, giữ từ viết tắt và tên riêng («RoB 2», «PubMed», «McNemar»: 11/12/2026,
    lượt trọn vòng NMA in «roB 2 hai người độc lập» ở bảng kiểm soát sai lệch). 25/12/2026: gọi hàm chung."""
    return _ha_chu_dau(x)


#: tên người, tên kỹ thuật trong tên thiết kế — giữ chữ hoa khi hạ chữ thường cả cụm (24/12/2026: bài ngẫu nhiên Mendel
#: và bài Delphi in «nghiên cứu ngẫu nhiên mendel», «kỹ thuật delphi»)
_TEN_RIENG_THIET_KE = ("Mendel", "Delphi", "Bland–Altman", "N-of-1", "PLS-SEM", "GWAS", "GRADE")


def ha_chu_ten_thiet_ke_g7(ten: str) -> str:
    """Tên thiết kế viết thường để đứng giữa câu, giữ nguyên tên riêng và chữ viết tắt."""
    ra = str(ten or "").lower()
    for rieng in _TEN_RIENG_THIET_KE:
        ra = re.sub(rf"(?<!\w){re.escape(rieng.lower())}(?!\w)", rieng, ra)
    return ra


#: tên thiết kế tự nó đã là một loại nghiên cứu; thêm chữ «nghiên cứu» đằng trước là thừa
_TEN_DA_LA_LOAI_RE = re.compile(r"\s*(?:thử nghiệm|tổng quan|phân tích gộp|báo cáo ca)\b", re.I)


def loai_nghien_cuu_g7(ten: str) -> str:
    """Cụm đứng sau «Đây là …» ở mục Loại nghiên cứu (25/12/2026): «nghiên cứu đoàn hệ», «thử nghiệm ngẫu nhiên đối
    chứng». Bài từng in «Đây là nghiên cứu thử nghiệm…», «Đây là nghiên cứu tổng quan…» ở 20 trên 59 bài giả lập."""
    return ("" if _TEN_DA_LA_LOAI_RE.match(ten) else "nghiên cứu ") + ten.strip()


def _ha_dau_giua_cau(x: str) -> str:
    """`_ha_dau` cho cụm đứng giữa câu, giữ nguyên tên riêng nhiều chữ («Việt Nam», «Tuyên ngôn Helsinki» giữ khi chữ thứ
    hai cũng viết hoa) (23/12/2026 — bản thảo in «Tuy nhiên, Thiếu…», «sử dụng thiết kế Thử nghiệm…»)."""
    x = str(x or "").strip()
    tu = x.split(maxsplit=2)
    # chữ thứ hai là từ viết tắt («Thiếu RCT tại Việt Nam…») thì chữ đầu vẫn là từ thường
    return x if len(tu) > 1 and tu[1][:1].isupper() and not tu[1].isupper() else _ha_dau(x)


def _ghep_muc_tieu(v: Any) -> str:
    """Các mục tiêu đã chốt ở G1 thành một câu: từ mục tiêu thứ hai hạ chữ hoa đầu, bỏ dấu chấm thừa trước «;»
    (24/12/2026: bài hai mục tiêu in «nhằm xác định tỷ lệ…; Xác định một số yếu tố…»)."""
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    if not isinstance(v, (list, tuple)):
        return str(v).strip() if QD.co_noi_dung(v) else ""
    ds = [str(x).strip() for x in v if QD.co_noi_dung(x)]
    ds = [x if i == len(ds) - 1 else x.rstrip(". ") for i, x in enumerate(ds)]
    return "; ".join(ds[:1] + [_ha_dau_giua_cau(x) for x in ds[1:]])


_CHU_HOA_GIUA_CAU_RE = re.compile(r"(?<=giả thuyết rằng )(?=[A-ZÀ-ỸĐ])[^\n]+|(?<=\bTuy nhiên, )(?=[A-ZÀ-ỸĐ])[^\n]+")


def ha_hoa_giua_cau_g7(van: str) -> str:
    """Chữ hoa giữa câu do ghép lời khai vào khung câu, kể cả lời người viết điền sau lúc sinh khung."""
    return _CHU_HOA_GIUA_CAU_RE.sub(lambda m: _ha_dau_giua_cau(m[0]) + m[0][len(m[0].rstrip()):], van)


#: «Hạn chế của bằng chứng được đưa vào: …» (tổng quan, PRISMA 2020 mục 23b–23c) cũng mở phần hạn chế, giữ cả nhãn
_HAN_CHE_RE = re.compile(r"(?:^|(?<=[.;]\s)|(?<=\n))\*{0,2}Hạn chế(?P<cua> (?:của|về) [^:.;\n]{1,80})?\*{0,2}\s*:\*{0,2}\s*")
_DIEM_MANH_RE = re.compile(r"^\*{0,2}Điểm mạnh\*{0,2}\s*:\*{0,2}\s*")


def ban_luan_tu_dien_giai_g7(out_dir: Path, study: str) -> dict:
    """Bốn đoạn Bàn luận từ bản diễn giải G6.5 `G6_DIEN_GIAI_<mã>.md` — cùng tệp mà cổng G6 chấm: phát hiện chính (mục 2),
    đối chiếu y văn (mục 3), điểm mạnh và hạn chế (mục 4, tách hai phần), hàm ý (mục 5).

    23/12/2026 (đọc như phản biện): bản thảo hỏi lại từng đoạn đã viết ở G6.5, nên phần Đối chiếu có ba câu «Đối chiếu
    chi tiết ở đoạn so sánh…» rỗng và Hạn chế mở đầu bằng «Điểm mạnh:». Mục còn ô [CẦN…] hoặc vắng ⇒ không trả (khung
    giữ ô chờ như cũ)."""
    import dien_giai_ket_qua as DG  # noqa: PLC0415

    try:
        van = (Path(out_dir) / DG.TEN_TEP.format(study=study)).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    ra: dict = {}

    def _lay(k: int) -> str:
        m = DG._muc(van, DG.MUC[k])[len(DG.MUC[k]):]
        dong = [re.sub(r"^#+\s+(.*)$", r"*\1*", d) for d in m.splitlines()
                if d.strip() != "---" and not re.fullmatch(r"[*_ ]*Cần bác sĩ kiểm chứng\.?[*_ ]*", d.strip())]
        m = "\n".join(dong).strip()
        return "" if "[CẦN" in m else m

    ra["phat_hien"], ra["doi_chieu"], ra["ham_y"] = _lay(1), _lay(2), _lay(4)
    muc_4 = _lay(3)
    m = _HAN_CHE_RE.search(muc_4)
    if m:
        ra["diem_manh"], ra["han_che"] = (CTB.hoa_dau(x) for x in (
            _DIEM_MANH_RE.sub("", muc_4[:m.start()].strip()),
            (f"Hạn chế{m['cua']}: " if m["cua"] else "") + muc_4[m.end():].strip()))
    return {k: v for k, v in ra.items() if v}


def so_nguoi_tom_tat_g7(out_dir: Path, study: str, design_code: str, kq6: Optional[dict], don_vi: Optional[str]) -> str:
    """Số người cho dòng «Đối tượng» của Tóm tắt sau khi có kết quả: số phân bổ ngẫu nhiên từ sổ sàng lọc đã kiểm, số đưa
    vào phân tích từ G6. 23/12/2026: dòng này từng ghi «N kế hoạch = 708» dù nghiên cứu đã phân bổ 769 và phân tích 708."""
    n = (kq6 or {}).get("n_total_txt")
    if not (kq6 or {}).get("da_dung") or not re.fullmatch(r"\d[\d.]*", str(n or "")):
        return ""
    tu = _tu_doi_chung_g6((kq6 or {}).get("tom_tat_g6"))
    if tu:  # 24/12/2026: «894 người được phân tích» cho 298 người bệnh, mỗi người ba cửa sổ
        return f"{n_viet(tu['n_nguoi'])} {tu['nguoi']} ({n_viet(tu['n_dong'])} {tu['dong']}) được phân tích"
    phan_bo = so_phan_bo_ngau_nhien_g7(out_dir, study) if design_code == "rct" else {}
    dv = _don_vi_luong_g7(out_dir, don_vi) or "người"
    if design_code == "sr_ma":  # 23/12/2026: n của G6 là số nguồn hoặc nghiên cứu, từng in «42 người được phân tích»
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        dv = "nguồn bằng chứng" if BTTK.khong_gop_dinh_luong(_doc_meta_g7(out_dir)) else "nghiên cứu"
    n = n_viet(int(str(n).replace(".", "")))
    return (f"{n_viet(phan_bo['tong'])} người được phân bổ ngẫu nhiên, " if phan_bo else "") + f"{n} {dv} được phân tích"


def so_phan_bo_ngau_nhien_g7(out_dir: Path, study: str) -> dict:
    """{«tong»: số người được phân bổ ngẫu nhiên, «nhanh»: [số từng nhánh]} theo sổ sàng lọc; {} khi không có sổ dùng được,
    số đã che, hoặc biến thể không ngẫu nhiên hoá TỪNG NGƯỜI (cụm, bậc thang: câu phân bổ khác khuôn)."""
    k = doc_so_do_luong_g7(out_dir, study)
    if not k or _cau_phan_bo_luong_g7(out_dir) != "được phân bổ ngẫu nhiên":
        return {}
    chung = [b for b in k["nhanh"].get("", []) if b["loai"] == "chinh"]
    nhanh = [next((b["n"] for b in ds if b["loai"] == "chinh"), None) for t, ds in k["nhanh"].items() if t]
    if not chung or not nhanh or not all(type(x) is int for x in [chung[-1]["n"], *nhanh]):
        return {}
    return {"tong": chung[-1]["n"], "nhanh": nhanh} if sum(nhanh) == chung[-1]["n"] else {}


# ── 22/11/2026 (K18, CONSORT 2025 mục 3, 4, 8, 10, 21a, 23a, 24b) ─────────────────────────────────────────────────────
# Đo đầu–cuối trên 3 bản thảo RCT giả lập (ghép #403 + #405 + nhánh «G7 đọc sổ sàng lọc»): còn thiếu nơi truy cập đề
# cương/SAP, chia sẻ dữ liệu cá nhân và mã thống kê, sự tham gia của người bệnh/công chúng, thay đổi so với đề cương,
# phương pháp cho kết cục chính và tác hại, mốc ngày tuyển–theo dõi, chăm sóc đồng thời. Mỗi dòng dưới đây chép NGUYÊN
# chữ một dữ kiện đã chốt (G1, G2, SAP, phiếu G9, khai báo tác giả G7, đặc tả PI khai ở study_meta); trường vắng, còn
# [CẦN] hoặc «Không áp dụng» ⇒ không in (K18 báo thiếu đúng mục).
# 22/11/2026 (chiều — K18 theo 5 thiết kế, luật liêm chính của điều phối): mục mà CHUẨN CỦA THIẾT KẾ đòi (CONSORT 3/8/10,
# STARD 29, TRIPOD+AI 18c/19, PRISMA 24b/24c…) nhưng hồ sơ chưa có lời khai ⇒ ô «[CẦN — …]» nói rõ thiếu gì, thay vì im
# lặng; ô đó nằm cùng mệnh đề với nhãn nên K18 vẫn báo thiếu (trung thực). Nhãn ô không trùng nhãn quyết định đã chốt
# (`gia_lap_tron_vong.gia_tri_da_chot`) và không lặp lại giữa các ô — giả lập không đếm «hỏi lại»/«hỏi lặp».

#: Khoá study_meta mà bộ sinh đọc qua `_khai_pi_g7` (đặc tả PI khai: cách làm mù 20b, sự tham gia của người
#: bệnh/công chúng 8, chăm sóc đồng thời 24b) và khoá `gate_params.G7` đọc từ khai báo tác giả (chia sẻ dữ liệu 4, tài
#: trợ của tổng quan). 22/11/2026: bộ giả lập trọn vòng cho vai khai các khoá này TRƯỚC lượt sinh G7
#: (`gia_lap_tron_vong._khai_truoc_ban_thao`) — thêm chỗ đọc mới thì thêm khoá vào đây (test giữ đồng bộ).
#: 22/11/2026 (chiều, `khoi_chuan_bao_cao_g7`): đặc tả PI cho dữ liệu thường quy (RECORD 6.2, 12.1), chẩn đoán (STARD 3,
#: 11, 12a, 12b, 21a), mô hình dự báo (TRIPOD+AI 3b, 3c, 6c, 8c, 15, 27a, 27b), tổng quan (PRISMA 7, 11); tác giả khai nơi
#: truy cập đề cương (CONSORT 3, STARD 29, TRIPOD+AI 18c, PRISMA 24b) và thay đổi so với đề cương (CONSORT 10, PRISMA
#: 24c). Tên khoá riêng của bản thảo — không trùng khoá `research_study_spec` dựng đề cương G10.
KHOA_DAC_TA_BAN_THAO = ("blinding_how", "ppi_plan", "concomitant_care_policy", "concomitant_care",
                        "routine_code_validation", "routine_database_access",
                        "index_test_role", "reference_standard_rationale", "index_threshold_rationale",
                        "reference_threshold_rationale", "disease_severity_variable", "alternative_diagnosis_variable",
                        "model_intended_use", "health_inequalities", "model_treatment_handling",
                        "outcome_assessment_blinding", "model_output_threshold", "model_input_handling",
                        "model_user_interaction", "search_strings_full", "rob_assessment_process",
                        # 24/12/2026: biện pháp kiểm soát sai lệch khai thành câu; tính công bằng của mô hình (TRIPOD+AI 14)
                        "bias_controls", "model_fairness_approach",
                        # 06/12/2026 (TREND 2004 mục 2): khung lý thuyết của can thiệp — điều đề cương định từ đầu
                        "theoretical_framework", "conceptual_framework", "theoretical_framework_not_applicable",
                        # 25/12/2026 (CONSORT 2025 mục 17a): ai tạo và ai giữ trình tự ngẫu nhiên — §3b đọc khoá này,
                        # trước đó chỉ khai ở G10, tức sau khi bản thảo đã viết xong
                        "allocation_access_control", "allocation_access")
KHOA_TAC_GIA_BAN_THAO = ("data_sharing_statement", "funding_declared", "protocol_access_statement",
                         "protocol_changes_statement", "grade_certainty", "grade_rationale",
                         # 05/12/2026 (CONSORT-SW 14a): ngày thật của các bước và sai lệch so với lịch — chỉ nhóm thực
                         # hiện biết; đề cương chỉ có lịch dự kiến (G1 study_schema_timeline)
                         "step_schedule_actual",
                         # 06/12/2026 (TREND 2004 mục 19): biến cố bất lợi đã ghi nhận — tác giả tổng hợp từ sổ biến cố
                         # sau khi triển khai; đề cương chỉ có kế hoạch an toàn
                         "adverse_events_actual",
                         # 06/12/2026 (CHEERS 2022 mục 25): khác biệt mà sự tham gia của người bệnh/cộng đồng/bên liên
                         # quan tạo ra cho cách tiếp cận hay phát hiện — chỉ nhóm thực hiện biết sau khi làm; SAP §16 chỉ
                         # có kế hoạch tham gia (mục 21)
                         "patient_involvement_effect",
                         # 06/12/2026 (COREQ 2007 mục 32): chủ đề phụ và trường hợp khác biệt nhóm phân tích định tính
                         # ghi nhận — nhận định phân tích của nhóm, máy không xếp chủ đề nào là «phụ»
                         "minor_themes_diverse_cases",
                         # 24/12/2026 (COREQ 2007 mục 22): bão hoà đạt ở cuộc phỏng vấn thứ mấy — nhóm mã hoá ghi khi làm
                         "saturation_result",
                         # 24/12/2026 (SRQR 2014 mục S16, COREQ 2007 mục 31): {tên chủ đề: nội dung} — chủ đề nói gì, khác
                         # nhau ra sao giữa người tham gia; đọc bài thấy chủ đề chỉ có tên và số đếm
                         "theme_descriptions",
                         # 07/12/2026 (GRRAS 2011 mục 11, 12): số người đo THỰC TẾ, đặc điểm của họ và số lần đo đã
                         # thực hiện — chỉ nhóm thực hiện biết, theo nhật ký đo; đề cương chỉ có số đã định (khối biến
                         # thể G1 `nguoi_do_lap_lai`)
                         "measurement_conduct_actual",
                         # 15/12/2026 (CONSORT Pilot 2016 mục 14b): lý do thí điểm kết thúc (đủ thời gian theo dõi,
                         # đủ số người) hoặc bị dừng — chỉ nhóm thực hiện biết khi kết thúc; đề cương chỉ có lịch dự kiến
                         "trial_end_statement",
                         # 26/12/2026 (CONSORT 2025 mục 16a): vì sao số người được phân bổ khác cỡ mẫu kế hoạch
                         "sample_size_deviation_statement",
                         # 26/12/2026 (SAGER 2016 B1.7c): {tên nhóm: {"nam": n, "nu": n}} người mất theo dõi hoặc ngừng
                         # tham gia — sổ dòng người không tách giới tính
                         "withdrawals_by_sex",
                         # 10/12/2026 (PRIOR 2022 mục 18a): mức chất lượng AMSTAR 2 (hoặc ROBIS) của TỪNG tổng quan
                         # đưa vào — phán đoán của hai người đánh giá sau khi đọc tổng quan; đề cương chỉ có công cụ
                         "review_quality_ratings",
                         # 16/12/2026 (SQUIRE 2.0 mục 13c, 13d, 13e, 14a — biến thể kế thừa): {khoá: lời} cho các mục
                         # chỉ có ở bài báo mà sổ biến thể khai ở `bao_cao_tac_gia` — điều nhóm thực hiện quan sát được
                         # sau triển khai (bối cảnh tương tác, hệ quả ngoài ý muốn đã ghi nhận…), máy không viết thay
                         "bien_the_bao_cao")
#: 22/11/2026 (PRISMA 2020 mục 22): mức chắc chắn GRADE của kết cục chính — PHÁN ĐOÁN của nhóm tác giả (5 lĩnh vực), khai ở
#: `gate_params.G7.grade_certainty` (một trong bốn mức) + `grade_rationale` (lý do theo từng lĩnh vực); máy KHÔNG xếp
MUC_GRADE = ("cao", "trung bình", "thấp", "rất thấp")

#: thiết kế mà chuẩn báo cáo đòi nêu nơi truy cập đề cương (CONSORT 2025 mục 3, STARD 2015 mục 29, TRIPOD+AI mục 18c,
#: PRISMA 2020 mục 24b), thay đổi so với đề cương (CONSORT 10, PRISMA 24c), sự tham gia của người bệnh (CONSORT 8,
#: TRIPOD+AI 19) — vắng lời khai ⇒ ô [CẦN]; thiết kế khác chỉ in khi đã khai
_CAN_TRUY_CAP_DE_CUONG = frozenset({"rct", "diagnostic", "prediction", "sr_ma"})
_CAN_THAY_DOI_DE_CUONG = frozenset({"rct", "sr_ma"})
_CAN_PPI = frozenset({"rct", "prediction"})


def _o_can(viec: str) -> str:
    """Ô chờ điền nói rõ THIẾU GÌ (luật liêm chính: không bịa câu thay dữ kiện vắng)."""
    return f"[CẦN — {viec}]"


#: đuôi «: <thiết kế>» của chủ đề G0 («…: thử nghiệm ngẫu nhiên bắt chéo») — 11/12/2026 (YC-06): kịch bản kế thừa nền
#: G0 giữ chủ đề của nền nên câu Background của loạt N-of-1 từng viết «…: thử nghiệm ngẫu nhiên bắt chéo là vấn đề lâm
#: sàng quan trọng» (thiết kế không phải vấn đề lâm sàng, lại là thiết kế của đề tài khác)
_DUOI_THIET_KE_CHU_DE_RE = re.compile(r"\s*:\s*(thử nghiệm|nghiên cứu|tổng quan|phân tích|loạt|chuỗi|khảo sát)[^:]*$",
                                      re.IGNORECASE)


def _chu_de_lam_sang_g7(topic: Any) -> str:
    """Chủ đề lâm sàng của câu Background: bỏ đuôi «: <thiết kế>» nếu có; bỏ xong rỗng ⇒ giữ nguyên chủ đề."""
    t = str(topic or "")
    return _DUOI_THIET_KE_CHU_DE_RE.sub("", t).strip() or t


def _ten_bang1_bien_the_g7(out_dir: Path) -> Optional[str]:
    """Tên Bảng 1 riêng của biến thể (`ban_thao_g7.tieu_de_bang1` của sổ biến thể — 11/12/2026, YC-06: loạt N-of-1 không
    có nhóm, CONSORT 2025 mục 25 theo CENT 2015 đòi bảng nền của người tham gia cả loạt); None ⇒ tên chung."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return BTTK.ban_thao_g7(_doc_meta_g7(out_dir), "tieu_de_bang1")


def _cau_bien_the_g7(out_dir: Path, khoa: str) -> Optional[str]:
    """Câu bản thảo của biến thể theo khoá của `bien_the_thiet_ke.ban_thao_g7`; None khi không khai."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return BTTK.ban_thao_g7(_doc_meta_g7(out_dir), khoa)


def _doc_meta_g7(out_dir: Path) -> dict:
    try:
        meta = json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return meta if isinstance(meta, dict) else {}


def _khai_pi_g7(meta: dict, *khoa: str) -> str:
    """Giá trị PI đã khai ở study_meta (khoá phẳng, hoặc dưới `design_specific` — cùng hai chỗ `research_study_spec` đọc
    cho đề cương G10) — qua `_gia_tri_chot`."""
    ds = meta.get("design_specific") if isinstance(meta.get("design_specific"), dict) else {}
    for k in khoa:
        for nguon in (meta, ds):
            gt = _gia_tri_chot(nguon.get(k))
            if gt:
                return gt
    return ""


def _chia_se_g9(out_dir: Path) -> dict:
    """`data_availability` của phiếu sẵn sàng công bố G9 — chỉ khi tác giả đã chốt tuyên bố (`statement_final`)."""
    try:
        d = json.loads((Path(out_dir) / "G9_PUBLICATION_READINESS.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    da = d.get("data_availability") if isinstance(d, dict) else None
    return da if isinstance(da, dict) and da.get("statement_final") is True else {}


#: quyết định chia sẻ dữ liệu cá nhân của phiếu G9 (mã ⇒ lời); mã lạ ⇒ không in
_QUYET_DINH_CHIA_SE = {"OPEN": "Dữ liệu cá nhân được chia sẻ công khai",
                       "CONTROLLED_ACCESS": "Dữ liệu cá nhân được chia sẻ có kiểm soát",
                       "NOT_SHARED_WITH_JUSTIFICATION": "Không chia sẻ dữ liệu cá nhân"}
_TAI_LIEU_DE_CUONG_RE = re.compile(r"đề cương|protocol|kế hoạch phân tích|\bSAP\b|statistical analysis plan",
                                   re.IGNORECASE)


def _noi_cau(phan: list) -> str:
    """Nối các vế (bỏ trùng, không phân biệt hoa thường) thành một câu; vế sau viết thường chữ đầu."""
    ra: list = []
    for x in phan:
        if x and x.lower() not in {y.lower() for y in ra}:
            ra.append(x)
    return "; ".join([ra[0], *(_ha_dau(x) for x in ra[1:])]) + "." if ra else ""


def _chia_se_du_lieu_g7(out_dir: Path) -> str:
    """Tuyên bố chia sẻ dữ liệu (CONSORT 2025 mục 4; ICMJE): quyết định + chi tiết của phiếu G9 đã chốt và tuyên bố tác
    giả khai ở G7 (`gate_params.G7.data_sharing_statement`). Chưa có gì ⇒ chuỗi rỗng (mục «Tính có sẵn dữ liệu» giữ câu
    cũ)."""
    da = _chia_se_g9(out_dir)
    g7 = ((_doc_meta_g7(out_dir).get("gate_params") or {}).get("G7") or {})
    def o(khoa: str, nhan: str = "") -> str:
        gt = _gia_tri_chot(da.get(khoa))
        return f"{nhan}: {_ha_dau(gt)}" if gt and nhan else gt

    phan = [_QUYET_DINH_CHIA_SE.get(str(da.get("decision") or "").strip().upper(), ""), o("what_data"),
            o("related_documents", "tài liệu kèm"), o("available_from", "thời điểm"),
            o("availability_duration", "thời hạn"), o("access_criteria"), o("access_mechanism", "cách truy cập"),
            _gia_tri_chot(g7.get("data_sharing_statement") if isinstance(g7, dict) else "")]
    return _noi_cau(phan)


def _protocol_url_g2(out_dir: Path, study: str) -> str:
    """Đường dẫn đề cương đã khai trong bản đăng ký G2 (WHO TRDS — mục «Summary Results» `protocol_url`)."""
    try:
        r = json.loads((Path(out_dir) / f"G2_REGISTRATION_DRAFT_{study}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    for muc in (r.get("items") if isinstance(r, dict) and isinstance(r.get("items"), list) else []):
        gt = muc.get("value") if isinstance(muc, dict) else None
        if isinstance(gt, dict) and _gia_tri_chot(gt.get("protocol_url")):
            return _gia_tri_chot(gt.get("protocol_url"))
    return ""


def _truy_cap_de_cuong_g7(out_dir: Path, study: str) -> str:
    """Nơi truy cập đề cương và SAP (CONSORT 2025 mục 3): `protocol_url` của bản đăng ký G2 + tài liệu đề cương/SAP mà
    phiếu G9 liệt kê ở `related_documents` (kèm cơ chế truy cập phiếu khai). Không có ⇒ chuỗi rỗng."""
    da = _chia_se_g9(out_dir)
    url = _protocol_url_g2(out_dir, study)
    tl = [str(x).strip() for x in (da.get("related_documents") or []) if _TAI_LIEU_DE_CUONG_RE.search(str(x))]
    cach = _gia_tri_chot(da.get("access_mechanism"))
    phan = [f"Đề cương truy cập tại {url}" if url else "",
            ("; ".join(tl) + (f" — cách truy cập: {_ha_dau(cach)}" if cach else "")) if tl else ""]
    return _noi_cau(phan)


def _thay_doi_sau_khoa_g7(out_dir: Path, study: str) -> list[str]:
    """Thay đổi đã ghi vào SAP sau khi khoá (CONSORT 2025 mục 10) — từ HỢP ĐỒNG SAP (`thay_doi_sau_khoa`: dòng bảng PHẦN
    4): mỗi dòng có mô tả ⇒ «ngày: mô tả (loại)». Dòng khuôn «(chưa có)» KHÔNG được hiểu là «không có thay đổi» — chưa
    ai khai ⇒ không in (K18 báo thiếu mục 10)."""
    import hop_dong_sap as HD  # noqa: PLC0415

    ra = []
    for o in HD.truong(_hop_dong_sap(out_dir, study), "thay_doi_sau_khoa") or []:
        o = [str(x).strip() for x in o]
        if len(o) < 3 or set(o[1]) <= {"-", ":", " "} or o[0].lower() in ("ngày", "(chưa có)"):
            continue
        mo_ta = _gia_tri_chot(o[1])
        if mo_ta:
            ra.append(f"{o[0]}: {mo_ta}" + (f" ({_ha_dau(_gia_tri_chot(o[2]))})" if _gia_tri_chot(o[2]) else ""))
    return ra


def cau_bo_ket_cuc_phu_g7(sap: Optional[dict], design_code: str) -> str:
    """Kết cục phụ đã nêu trong đề cương mà SAP khai không phân tích LÀ một thay đổi so với đề cương (CONSORT 2025 mục 10,
    PRISMA 24c). 25/12/2026: 30 trong 59 bài giả lập vừa ghi «không có thay đổi nào so với đề cương» vừa ghi kết cục phụ
    không phân tích ở mục khác. Nghiên cứu định tính không có kết cục phụ kiểu này."""
    bo = [] if design_code == "qualitative" else [t for t, _ in (sap or {}).get("phu_khong_phan_tich") or []]
    if not bo:
        return ""
    return (f"Không phân tích {len(bo)} kết cục phụ đã nêu trong đề cương ({'; '.join(bo)}), theo kế hoạch phân tích đã "
            "khoá; lý do ở mục Kết cục nghiên cứu. ")


def khoi_consort_bo_sung_g7(out_dir: Path, study: str, design_code: str) -> dict:
    """Các dòng CONSORT 2025 còn thiếu sau K18, theo chỗ đặt trong bản thảo:
    - `phuong_phap`: §6 — phân tích tác hại (SAP §15, RCT) và thay đổi sau khi khoá SAP (mục 10, 21a);
    - `khai_bao`: mục KHAI BÁO — nơi truy cập đề cương/SAP, sự tham gia của người bệnh/công chúng (mục 3, 8);
    - `chia_se`: câu «Tính có sẵn dữ liệu» từ lời khai (mục 4) — rỗng ⇒ giữ câu cũ;
    - `ket_qua`: cuối chương Kết quả, RCT — mốc ngày tuyển–theo dõi theo đề cương, chăm sóc đồng thời (mục 23a, 24b).

    22/11/2026 (chiều): dùng cho MỌI thiết kế — nơi truy cập đề cương (CONSORT 3, STARD 29, TRIPOD+AI 18c, PRISMA 24b)
    gồm thêm lời khai tác giả `gate_params.G7.protocol_access_statement` và bản đăng ký tổng quan (PROSPERO); thay đổi
    so với đề cương (CONSORT 10, PRISMA 24c) từ `gate_params.G7.protocol_changes_statement` — lời khai «không có thay đổi»
    mà SAP lại ghi thay đổi sau khi khoá ⇒ ô [CẦN] (không in lời mâu thuẫn). Thiết kế mà chuẩn đòi mục đó
    (`_CAN_TRUY_CAP_DE_CUONG`, `_CAN_THAY_DOI_DE_CUONG`, `_CAN_PPI`) mà chưa có lời khai ⇒ ô [CẦN] nói rõ thiếu gì."""
    meta = _doc_meta_g7(out_dir)
    g1 = ((meta.get("gate_params") or {}).get("G1") or {})
    g2 = ((meta.get("gate_params") or {}).get("G2") or {})
    g7 = ((meta.get("gate_params") or {}).get("G7") or {})
    g7 = g7 if isinstance(g7, dict) else {}
    sap = _sap_tom_tat(out_dir, study)
    rct = design_code == "rct"
    pp: list[str] = []
    if rct and sap.get("phan_tich_ton_hai"):
        pp.append(f"*Phân tích tác hại:* {sap['phan_tich_ton_hai']}.  ")
    thay = _thay_doi_sau_khoa_g7(out_dir, study)
    if thay:
        pp.append(f"*Thay đổi so với kế hoạch phân tích sau khi khoá:* {'; '.join(thay)}.  ")
    lech_itt = lech_quan_the_itt_g7(out_dir, study, design_code)
    if lech_itt:
        pp.append("*Quần thể phân tích so với kế hoạch đã khoá:* kế hoạch chốt phân tích mọi người đã phân bổ ngẫu nhiên (ý "
                  f"định điều trị); {cau_lech_itt_g7(lech_itt)} chính.  ")
    khai_td = _gia_tri_chot(g7.get("protocol_changes_statement"))
    bo_phu = cau_bo_ket_cuc_phu_g7(sap, design_code)
    nhan_td = "*Thay đổi so với đề cương sau khi bắt đầu nghiên cứu:* " + bo_phu
    khong_doi = bool(khai_td and re.match(r"không\b", khai_td, re.IGNORECASE))
    if khai_td and not ((thay or lech_itt) and khong_doi):
        khai = "Ngoài điểm này, " + _ha_chu_dau(khai_td) if bo_phu and khong_doi else khai_td
        pp.append(f"{nhan_td}{khai}.  ")
    elif khai_td and not thay:
        pp.append(nhan_td + _o_can("lời khai «không có thay đổi» mâu thuẫn với số người phân tích ít hơn số người đã phân bổ "
                                   "trong khi kế hoạch chốt ý định điều trị; đưa đủ người đã phân bổ vào phân tích chính "
                                   "(gán đa trị khi thiếu kết cục) hoặc khai lại thay đổi này kèm lý do") + "  ")
    elif khai_td:
        pp.append(nhan_td + _o_can("lời khai «không có thay đổi» mâu thuẫn với bảng thay đổi sau khi khoá của kế hoạch "
                                   "phân tích; khai lại thay đổi so với đề cương kèm lý do") + "  ")
    elif design_code in _CAN_THAY_DOI_DE_CUONG:
        pp.append(nhan_td + _o_can("thay đổi quan trọng so với đề cương sau khi bắt đầu (kết cục, phân tích, tiêu "
                                   "chí chọn) kèm lý do, hoặc nêu không có thay đổi") + "  ")
    kb: list[str] = []
    phan_dc = []
    # mã đăng ký đã ký ở G2 (`G2_checkpoint.g2_registration`, như dòng «Registration» của tóm tắt) hoặc PI khai ở
    # gate_params.G2 — tổng quan: bản ghi PROSPERO là nơi công bố đề cương (PRISMA 2020 mục 24b)
    ma_dk = _gia_tri_chot(_doc_json_g7(Path(out_dir) / "G2_checkpoint.json").get("g2_registration")) \
        or _gia_tri_chot(g2.get("registration_id"))
    if design_code == "sr_ma" and g2.get("registration_required") is not False and ma_dk \
            and not ma_dk.lower().startswith("không"):
        phan_dc.append(f"Đề cương tổng quan đã đăng ký tại {_dang_ky_g7(out_dir, ma_dk)}")
    de_cuong = _truy_cap_de_cuong_g7(out_dir, study).rstrip(".")
    if de_cuong:
        phan_dc.append(de_cuong)
    if _gia_tri_chot(g7.get("protocol_access_statement")):
        phan_dc.append(_gia_tri_chot(g7.get("protocol_access_statement")))
    if phan_dc:
        kb += ["**Đề cương và kế hoạch phân tích thống kê:**  ", f"{_noi_cau(phan_dc)}  ", ""]
    elif design_code in _CAN_TRUY_CAP_DE_CUONG:
        kb += ["**Đề cương và kế hoạch phân tích thống kê:**  ",
               _o_can("nơi và cách truy cập đề cương, kế hoạch phân tích thống kê (đường dẫn, phụ lục hoặc cung cấp "
                      "theo yêu cầu)") + "  ", ""]
    ppi = _khai_pi_g7(meta, "ppi_plan")
    if ppi:
        kb += ["**Sự tham gia của người bệnh và công chúng:**  ", f"{ppi}.  ", ""]
    elif design_code in _CAN_PPI:
        kb += ["**Sự tham gia của người bệnh và công chúng:**  ",
               _o_can("người bệnh hoặc công chúng có tham gia thiết kế, thực hiện, phổ biến nghiên cứu không và tham "
                      "gia thế nào, hoặc nêu không có") + "  ", ""]
    kq: list[str] = []
    if rct:
        lich = _ha_dau(_gia_tri_chot(g1.get("follow_up_schedule")))
        moc, _ = thoi_gian_that_g7(out_dir)
        if moc:  # CONSORT 2025 mục 23a: ngày THẬT của kỳ tuyển và kỳ theo dõi
            thoi_gian = (f"tuyển người tham gia từ ngày {moc['tu']:%d/%m/%Y}"
                         + (f" đến ngày {moc['tuyen_den']:%d/%m/%Y}" if "tuyen_den" in moc else "")
                         + f", theo dõi đến ngày {moc['den']:%d/%m/%Y}" + (f"; lịch đánh giá: {lich}" if lich else ""))
            kq.append(f"*Thời gian tuyển chọn và theo dõi:* {thoi_gian}.  ")
        elif cau_thoi_gian_g7(out_dir) is not None:  # đã có kết quả mà mới chỉ có kế hoạch
            thoi_gian = "chờ khai"
            kq.append(_dong_khai("Thời gian tuyển chọn và theo dõi", "",
                                 "ngày tuyển người đầu tiên, ngày tuyển người cuối, ngày theo dõi cuối THỰC TẾ: khai "
                                 "gate_params.G5.thoi_gian_thu_thap (tu, tuyen_den, den); đề cương mới chỉ ghi dự kiến"))
        else:
            thoi_gian = "; ".join(x for x in (
                _gia_tri_chot(g1.get("study_period")),
                f"ngày tuyển người tham gia đầu tiên: {_gia_tri_chot(g2.get('first_enrolment_date'))}"
                if _gia_tri_chot(g2.get("first_enrolment_date")) else "",
                f"lịch đánh giá: {lich}" if lich else "") if x)
            if thoi_gian:
                kq.append(f"*Thời gian tuyển chọn và theo dõi theo đề cương:* {thoi_gian}.  ")
        dong_thoi = _khai_pi_g7(meta, "concomitant_care_policy", "concomitant_care")
        if dong_thoi:
            kq.append(f"*Chăm sóc đồng thời theo quy định của đề cương:* {dong_thoi}.  ")
        # tiêu đề chỉ gọi tên phần CÓ dòng — giả lập đầu–cuối 22/11: tiêu đề cố định «… và chăm sóc đồng thời» làm
        # CONSORT 24b đạt giả khi chỉ có dòng thời gian (đặc tả chăm sóc đồng thời PI khai sau G7). Không đánh số:
        # chương Kết quả đã có «§6 Hình kết quả» khi G6 tự sinh hình. Tên phần không lặp cụm «chăm sóc đồng thời» của
        # dòng nội dung (giả lập trọn vòng sau khi PI khai trước G7, 22/11): K18 lấy lần khớp ĐẦU TIÊN ⇒ dòng tiêu đề
        # thành bằng chứng 24b thay cho dòng chép đặc tả
        ten = " và ".join(x for x in ("Thời gian nghiên cứu" if thoi_gian else "",
                                       "chăm sóc theo đề cương" if dong_thoi else "") if x)
        if kq:
            kq = ["", f"**{CTB.hoa_dau(ten)}:**  ", *kq, ""]
        thuc_te = _can_thiep_thuc_te_g7(out_dir, study)
        kq += ([] if kq or not thuc_te else [""]) + thuc_te
        # 15/12/2026 (CONSORT Pilot 2016 mục 14b — đo trên bản thảo giả lập rct_thi_diem): thí điểm phải nêu vì sao kết
        # thúc hoặc bị dừng (CONSORT 2025 mục 23b chỉ đòi khi dừng sớm). Lời khai tác giả
        # `gate_params.G7.trial_end_statement`; vắng ⇒ ô [CẦN] ở thí điểm, RCT khác chỉ in khi đã khai
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        ket_thuc = _gia_tri_chot(g7.get("trial_end_statement"))
        if ket_thuc or str(BTTK.khoi(meta).get("ma") or "") == "pilot_feasibility":
            kq += ["", _dong_khai("Lý do thử nghiệm kết thúc", ket_thuc,
                                  "thử nghiệm kết thúc theo kế hoạch (đủ thời gian theo dõi, đủ số người) hay bị dừng "
                                  "sớm, kèm lý do — tác giả khai ở `gate_params.G7.trial_end_statement`"), ""]
    return {"phuong_phap": pp, "khai_bao": kb, "chia_se": _chia_se_du_lieu_g7(out_dir), "ket_qua": kq}


def _can_thiep_da_che_g7(out_dir: Path, study: str, nhanh: dict) -> list:
    """Câu thay cho «a/b người thực tế nhận can thiệp» khi quy tắc ô nhỏ của SAP đã gộp hoặc che hộp đó ở ít nhất một nhánh
    (23/12/2026): chỉ còn nhánh đủ người thì in số của nhánh ấy sẽ để lộ nhánh kia; không che ⇒ []."""
    def hop(ds: list) -> dict:
        return {b["buoc"]: b["n"] for b in ds if b["buoc"].casefold().startswith(("nhận can thiệp", "nhận điều kiện"))}

    goc = ((_so_do_luong_goc_g7(out_dir, study) or {}).get("nhanh") or {})
    cap = [(hop(goc[t]), hop(nhanh.get(t) or [])) for t in goc if t]
    if not cap or not all(a for a, _ in cap) or all(a == b for a, b in cap):
        return []
    k = mat_na_g7(out_dir, study)["quy_tac"]["nguong"]
    return ["**Can thiệp như đã thực hiện:**  ",
            "*Can thiệp và nhóm chứng như đã triển khai:* số người thực tế nhận can thiệp theo phân bổ không nêu riêng, vì có nhóm "
            f"dưới {k} người không nhận can thiệp theo phân bổ (quy tắc công bố của kế hoạch phân tích); sơ đồ luồng trình bày "
            "số đã gộp.  ", ""]


def _can_thiep_thuc_te_g7(out_dir: Path, study: str) -> list:
    """CONSORT 2025 mục 24a — can thiệp và nhóm chứng NHƯ THỰC TẾ đã nhận (22/11/2026, giả lập biến thể kinh tế y tế).
    Đo trên các bản thảo RCT giả lập: mục này «đạt» chỉ nhờ câu tình cờ «… tuân thủ tự khai) chưa phân tích ở đợt này»
    của kết cục phụ — tức một câu nói tuân thủ CHƯA được phân tích; kịch bản không có câu đó thì thiếu. Chép từ sổ sàng
    lọc đã kiểm số học (`doc_so_do_luong_g7`): mỗi nhánh, số người thực tế nhận can thiệp theo phân bổ trên số được phân
    bổ. Sổ chưa dùng được hoặc thiếu hộp «Nhận can thiệp theo phân bổ» ⇒ không in (chương Kết quả đã giữ ô chờ số của
    sổ ở §1; K18 báo thiếu 24a — trung thực, không thêm ô trùng). Tiêu đề không mang từ khoá của mục."""
    nhanh = ((doc_so_do_luong_g7(out_dir, study) or {}).get("nhanh") or {})
    che = _can_thiep_da_che_g7(out_dir, study, nhanh)
    if che:
        return che
    # 05/12/2026 (chip K18 biến thể): nhánh của sổ biến thể không phải NHÓM — bắt chéo là trình tự (mỗi giai đoạn một hộp
    # «Nhận can thiệp theo phân bổ ở giai đoạn k»), bậc thang là điều kiện (hộp «Nhận điều kiện theo lịch đã phân bổ»).
    # Trước ngày này: bắt chéo in «… người ở NHÓM can thiệp trước» (chỉ giai đoạn 1) — câu đó làm CONSORT 2025 22a/25 «theo
    # nhóm» đạt giả; bậc thang không có hộp «nhận can thiệp» ⇒ khối không in và 24a đạt nhờ câu «không lọc theo tuân thủ»
    # của mẫu số mục 16.
    nn = _nhan_nhanh_luong_g7(out_dir)
    phan: list = []
    for t in [x for x in nhanh if x]:
        chinh = [b for b in nhanh[t] if b["loai"] == "chinh"]
        # 15/12/2026 (thí điểm/khả thi — `ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["thi_diem"]`): hộp «Nhận can thiệp theo
        # phân bổ» là «ghi_nhan» (người không nhận vẫn ở mẫu số chỉ số khả thi, không ra khỏi luồng) — vẫn là số nhận
        # can thiệp thực tế của CONSORT 2025 24a / CONSORT Pilot 13a
        nhan = [b for b in nhanh[t] if b["loai"] in ("chinh", "ghi_nhan")
                and b["buoc"].casefold().startswith(("nhận can thiệp", "nhận điều kiện"))]
        if not chinh or not nhan or nhan[0] is chinh[0]:
            phan = []
            break
        gd = [re.search(r"giai đoạn \d+", b["buoc"]) for b in nhan]
        if len(nhan) > 1 and all(gd):
            phan.append(f"{nn} {_ha_chu_dau(t)}: " + ", ".join(f"{b['n']}/{chinh[0]['n']} người ở {g.group(0)}"
                                                                for b, g in zip(nhan, gd)))
        else:
            phan.append(f"{nhan[0]['n']}/{chinh[0]['n']} người ở {nn} {_ha_chu_dau(t)}")
    if len(phan) < 2:
        return []
    dieu_kien = all(b["buoc"].casefold().startswith("nhận điều kiện") for t in nhanh if t for b in nhanh[t]
                    if b["loai"] in ("chinh", "ghi_nhan")
                    and b["buoc"].casefold().startswith(("nhận can thiệp", "nhận điều kiện")))
    ten = "*Can thiệp và nhóm chứng như đã triển khai:* " if nn == "nhóm" else f"*Can thiệp theo từng {nn} như đã triển khai:* "
    return ["**Can thiệp như đã thực hiện:**  ", ten + (_noi_va(phan) if nn == "nhóm" else "; ".join(phan))
            + (" thực tế nhận đúng điều kiện theo lịch đã phân bổ" if dieu_kien else " thực tế nhận đúng can thiệp theo phân bổ")
            + " (sổ sàng lọc).  ", ""]


# ── 22/11/2026 (chiều) — K18 bản thảo theo 5 thiết kế ─────────────────────────────────────────────────────────────────
# Đo trên gói giả lập trọn vòng (8 kịch bản, mã trước bản vá): thuần tập dữ liệu thường quy thiếu RECORD 1.1, 6.2, 7.1,
# 12.1, 12.2, 19.1; chẩn đoán thiếu STARD 3, 11, 12a, 12b, 21a, 21b; mô hình dự báo thiếu TRIPOD+AI 3b, 3c, 6c, 7, 8c, 15,
# 22, 27a, 27b; tổng quan thiếu PRISMA 2 (A5, A7, A9), 7, 11, 16a, 16b, 17. Mỗi dòng dưới đây chép dữ kiện CÓ THẬT của hồ
# sơ (G1, G2, đặc tả PI ở study_meta, báo cáo làm sạch G5, quy trình dữ liệu đã chốt, tóm tắt G6 hợp lệ, bảng trích xuất);
# vắng ⇒ ô [CẦN — …] nói rõ thiếu gì. Số kết quả chỉ lấy từ tóm tắt G6 đã kiểm hợp lệ (`doc_tom_tat_g6_hop_le`), kèm nhãn
# đối chiếu như mọi dòng số khác của chương Kết quả.

#: thao tác/luật của kế hoạch làm sạch G5 (`DATA_CLEANING_plan.json`) ⇒ lời
_LAM_SACH_AN_TOAN = {"standardize_missing_token": "chuẩn hoá mã giá trị thiếu",
                     "trim_or_collapse_whitespace": "chuẩn hoá khoảng trắng"}
_LAM_SACH_CAM = {"no_row_drop_without_protocol": "không xoá dòng khi đề cương chưa quy định",
                 "no_imputation": "không gán giá trị ở bước làm sạch",
                 "no_range_fix_without_source_verification": "không sửa giá trị ngoài khoảng khi chưa đối chiếu nguồn",
                 "no_category_recode_without_query_resolution": "không mã hoá lại nhóm khi truy vấn chưa giải quyết"}
#: cột định danh bài báo trong bảng trích xuất cấp nghiên cứu của tổng quan (PRISMA 2020 mục 17)
_COT_TRICH_DAN_TQ = re.compile(r"^(pmid|doi|ref|reference|citation|trich_dan|tai_lieu)$", re.IGNORECASE)
_TEP_TRICH_XUAT_TQ = "06_phan_tich_R/study_level_extraction.csv"
#: 22/11/2026 (PRISMA 2020 mục 16b): danh sách báo cáo đọc toàn văn bị loại do nhóm sàng lọc lập — cột `bao_cao`,
#: `trich_dan` (PMID/DOI…), `nhom_ly_do` (đúng một nhóm lý do của hộp «Báo cáo bị loại» trong sổ sàng lọc), `ly_do`
TEP_LOAI_TOAN_VAN_TQ = "06_phan_tich_R/full_text_excluded_reports.csv"


def _doc_json_g7(p: Path) -> dict:
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _quy_trinh_du_lieu_g7(out_dir: Path) -> dict:
    """Quy trình dữ liệu đã chốt (`_quy-trinh-du-lieu.csv`, mỗi dòng một quyết định: muc → gia_tri)."""
    p = Path(out_dir) / "_quy-trinh-du-lieu.csv"
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            return {str(r.get("muc") or "").strip(): _gia_tri_chot(r.get("gia_tri")) for r in csv.DictReader(f)}
    except (OSError, csv.Error):
        return {}


def _lam_sach_g7(out_dir: Path) -> str:
    """Câu làm sạch dữ liệu (RECORD 12.2, TRIPOD+AI 7) chép từ báo cáo làm sạch G5 (`DATA_CLEANING_report.json`, chỉ
    khi đã sẵn sàng khoá), kế hoạch làm sạch nó trỏ tới và mục kiểm chứng chất lượng thu thập của quy trình đã chốt.
    Không có nguồn nào ⇒ chuỗi rỗng."""
    out_dir = Path(out_dir)
    r = _doc_json_g7(out_dir / "DATA_CLEANING_report.json")
    phan: list[str] = []
    if r.get("ready_for_lock") is True:
        ke_hoach = _doc_json_g7(out_dir / str(r["plan"])) if r.get("plan") else {}
        if isinstance(r.get("row_count"), int) and isinstance(r.get("column_count"), int):
            phan.append(f"bộ dữ liệu {r['row_count']} dòng × {r['column_count']} biến được làm sạch theo kế hoạch làm "
                        "sạch đã lưu" + (", đối chiếu từ điển dữ liệu" if r.get("dictionary_loaded") is True else ""))
        if isinstance(ke_hoach.get("required_columns"), list) and ke_hoach["required_columns"]:
            phan.append(f"kiểm tra đủ {len(ke_hoach['required_columns'])} biến bắt buộc")
        phan += [_LAM_SACH_AN_TOAN[x] for x in ke_hoach.get("safe_actions") or [] if x in _LAM_SACH_AN_TOAN]
        phan += [_LAM_SACH_CAM[x] for x in ke_hoach.get("forbidden_actions") or [] if x in _LAM_SACH_CAM]
        if isinstance(r.get("open_query_count"), int):
            phan.append(f"truy vấn dữ liệu còn mở khi khoá: {r['open_query_count']}")
        if (r.get("pii_scan") or {}).get("passed") is True:
            phan.append("quét thông tin định danh đạt")
    kc = _quy_trinh_du_lieu_g7(out_dir).get("kiem_chung")
    if kc:
        phan.append(f"kiểm chứng chất lượng thu thập: {_ha_dau(kc)}")
    if not phan:
        return ""
    return _noi_cau([CTB.hoa_dau(phan[0]), *phan[1:]])


def _dong_khai(nhan: str, gia_tri: str, viec: str) -> str:
    """«*Nhãn:* giá trị.» khi có lời khai; vắng ⇒ «*Nhãn:* [CẦN — việc]» (ô cùng mệnh đề với nhãn — K18 báo thiếu)."""
    return f"*{nhan}:* {gia_tri}.  " if gia_tri else f"*{nhan}:* {_o_can(viec)}  "


#: lý do loại trong sổ sàng lọc thuộc nhóm «chất lượng/sẵn có của dữ liệu» (RECORD 2015 mục 13.1)
_LY_DO_LOC_DU_LIEU = re.compile(r"thiếu (dữ liệu|kết quả|hồ sơ|thông tin)|không (đủ|có) (dữ liệu|kết quả|hồ sơ)|"
                                r"chất lượng|không ghép|không liên kết", re.IGNORECASE)


def _loc_du_lieu_record_g7(out_dir: Path, study: str) -> list:
    """RECORD 2015 mục 13.1 (22/11/2026 — giả lập thuần tập sống còn và thuần tập thiếu dữ liệu): mô tả chọn quần thể
    gồm lọc theo chất lượng và sẵn có của dữ liệu. Chép hai nguồn có thật: (1) hộp loại của sổ sàng lọc đã kiểm số học
    (`doc_so_do_luong_g7`) có lý do thuộc nhóm thiếu/chất lượng dữ liệu (`_LY_DO_LOC_DU_LIEU`) — kể cả lý do bằng 0;
    (2) bảng dữ liệu thiếu của tóm tắt G6 hợp lệ (số hồ sơ đủ mọi biến, biến có giá trị thiếu, cách G6 xử lý: gán đa
    trị hay phân tích ca đầy đủ). Không nguồn nào ⇒ ô [CẦN]. Trước đây bản thảo thuần tập gốc «đạt» mục này chỉ nhờ câu
    trả lời độ nhạy tình cờ chứa «không có dữ liệu thiếu»; hai biến thể không có câu đó thì thiếu."""
    nhan = "*Lọc hồ sơ theo chất lượng và sẵn có của dữ liệu:* "
    phan: list = []
    k = doc_so_do_luong_g7(out_dir, study)
    for buoc in ((k or {}).get("nhanh") or {}).values():
        for b in buoc:
            for ly in b.get("ly_do") or [] if b.get("loai") == "loai" else []:
                if _LY_DO_LOC_DU_LIEU.search(str(ly.get("ly_do") or "")):
                    phan.append(f"{'không hồ sơ nào' if ly['n'] == 0 else ('có' if ly['n'] is None else str(ly['n'])) + ' hồ sơ'} "
                                "bị loại vì "
                                f"{_ha_chu_dau(str(ly['ly_do']))} (sổ sàng lọc, hộp «{b['buoc']}»)")
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else {}
    md = _thieu_du_lieu_g6(tt) or {}
    co_g6 = bool(md)
    if co_g6:
        cau = (f"{md['n_complete_cases']}/{md['n_total']} hồ sơ đưa vào phân tích đủ dữ liệu mọi biến của phân tích "
               "chính")
        thieu = {str(b): v.get("n_missing") for b, v in (md.get("variables_with_missing") or {}).items()
                 if isinstance(v, dict) and isinstance(v.get("n_missing"), int) and v["n_missing"] > 0}
        if thieu:
            mi = tt.get("multiple_imputation") if isinstance(tt.get("multiple_imputation"), dict) else {}
            ds = _noi_va([f"`{b}` ({n})" for b, n in thieu.items()])
            cau += (f"; hồ sơ thiếu dữ liệu ở {ds} được giữ lại và gán đa trị (m = {mi['n_imputations']}, G6)"
                    if isinstance(mi.get("n_imputations"), int) and mi["n_imputations"] > 0 else
                    f"; hồ sơ thiếu dữ liệu ở {ds} không vào mô hình chính (phân tích ca đầy đủ, G6)")
        phan.append(cau)
    elif mau := _mau_so_tung_ty_le_g6(tt):
        co_g6 = True
        phan.append("số hồ sơ có dữ liệu của từng chỉ số: "
                    + "; ".join(f"`{c}` {_so_g6(n)}/{_so_g6(tt['n_total'])}" for c, n in mau))
    elif tt.get("loai_dac_thu") in _LOAI_KE_THIEU and isinstance(tt.get("n_loai_thieu"), int):
        # 24/12/2026: phân tích đặc thù (ca–thuần tập, chuỗi ca tự đối chứng…) không có bảng `missing_data` nên mục này
        # để ô trống dù tóm tắt G6 đã đếm đủ
        co_g6, n = True, tt["n_loai_thieu"]
        tb = tt.get("thieu_theo_bien") if isinstance(tt.get("thieu_theo_bien"), dict) else {}
        ds = [f"`{b}` ({v})" for b, v in tb.items() if v]
        phan.append("không hồ sơ nào thiếu dữ liệu ở các biến của phân tích chính" if n == 0 else
                    f"{n} hồ sơ không vào phân tích chính vì thiếu dữ liệu" + (f" ở {_noi_va(ds)}" if ds else "")
                    + " (phân tích ca đầy đủ, G6)")
    # nhãn đối chiếu ở CUỐI dòng khi có số chép từ G6 (tác giả đối chiếu xong thì gỡ — như mọi dòng số G6 khác)
    dong = (nhan + _noi_cau([CTB.hoa_dau(phan[0]), *phan[1:]])
            + (f" {NHAN_DOI_CHIEU_G6}" if co_g6 else "") + "  " if phan else
            nhan + _o_can("số hồ sơ bị loại vì thiếu dữ liệu hoặc chất lượng dữ liệu kém (sổ sàng lọc) và số hồ sơ đủ "
                          "dữ liệu mọi biến của phân tích chính") + "  ")
    return ["", "**Chọn quần thể nghiên cứu từ dữ liệu thường quy (RECORD 2015 mục 13.1):**  ", dong, ""]


def _sai_lech_chot_g7(meta: dict, g1: dict) -> str:
    """RECORD 2015 mục 19.1 + STROBE 2007 mục 19 (22/11/2026 — giả lập thuần tập hồi cứu): các sai lệch tiềm ẩn KÈM CHIỀU
    tác động mà nhóm nghiên cứu đã xác định và chốt ở thiết kế (`gate_params.G1.bias_controls`, mỗi mục `sai_lech` ·
    `bien_phap` · `chieu`; vắng thì khoá phẳng `bias_controls` của study_meta). Trước đây bản thảo chỉ in câu «dữ liệu
    không thu thập cho câu hỏi này» và bảng sai lệch khuôn chung của thiết kế, bỏ lời khai đã chốt — phần Bàn luận thiếu
    hệ quả riêng của dữ liệu thường quy (phân loại sai do mã hoá, nhiễu chưa đo) và chiều tác động. Chép nguyên chữ,
    chỉ mục có cả tên sai lệch và chiều; không mục nào ⇒ chuỗi rỗng (không câu mẫu)."""
    ds = g1.get("bias_controls") if isinstance(g1.get("bias_controls"), list) else meta.get("bias_controls")
    phan = []
    for x in ds if isinstance(ds, list) else []:
        if not isinstance(x, dict):
            continue
        sl, ch = _gia_tri_chot(x.get("sai_lech")).rstrip(". "), _gia_tri_chot(x.get("chieu")).rstrip(". ")
        if sl and ch:
            phan.append(CTB.hoa_dau(f"{sl} — {_ha_dau(ch)}".replace(" ⇒ ", ", do đó ")))
    # 27/12/2026: mỗi mục một câu; nối bằng «; » thì lẫn với dấu chấm phẩy trong từng mục, người đọc không biết đâu là
    # nguồn sai lệch kế tiếp
    return ". ".join(phan)


def _nguon_gon_g7(nguon: str, dai: int = 360) -> str:
    """Nguồn dữ liệu cho dòng Tóm tắt (22/12/2026: Tóm tắt BTM từng chép trọn đoạn quy trình trích dài hơn 1.500 ký tự).
    Vượt `dai` ⇒ câu đầu, còn dài ⇒ cắt ở « — »; chi tiết đã có ở Phương pháp."""
    if len(nguon) <= dai:
        return nguon
    cau = re.split(r"(?<=[.])\s+(?=[A-ZÀ-ỸĐ])", nguon)[0].rstrip(".")
    return cau if len(cau) <= dai else cau.split(" — ")[0].rstrip(" ,;:")


_NGUON_CO_SAN_RE = re.compile(r"nguồn CÓ SẴN[^:;.]{0,40}:\s*([^;]+)", re.I)


def _bien_the_neu_nguon_o_tom_tat(meta: dict) -> bool:
    """Biến thể đã in dòng «Nguồn dữ liệu» ở Tóm tắt (`muc_tai_tom_tat`) và đề cương có lời khai cho mục đó. 24/12/2026
    (đọc bài mô phỏng thử nghiệm đích): Tóm tắt có hai dòng «Nguồn dữ liệu», một từ khối RECORD, một từ biến thể."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    bt = BTTK.BIEN_THE.get(BTTK.ma_bien_the(meta) or "") or {}
    return "nguon_du_lieu" in bt.get("muc_tai_tom_tat", ()) and bool(_gia_tri_chot(BTTK.khoi(meta).get("nguon_du_lieu")))


#: mục đích ban đầu của nguồn dữ liệu có sẵn, đọc từ lời khai nguồn ở G1 (26/12/2026: bản cũ in «chăm sóc người bệnh»
#: cho mọi nguồn, kể cả dữ liệu thanh toán bảo hiểm hoặc sổ đăng ký bệnh); không nhận ra thì không nêu
_MUC_DICH_NGUON = ((re.compile(r"bệnh án|đơn (?:thuốc|cấp)|khám chữa bệnh|xét nghiệm|\bHIS\b|\bEMR\b|\bEHR\b", re.I),
                    "chăm sóc người bệnh"),
                   (re.compile(r"bảo hiểm|thanh toán|\bBHYT\b", re.I), "thanh toán chi phí khám chữa bệnh"),
                   (re.compile(r"sổ đăng ký|đăng bộ|\bregistry\b", re.I), "theo dõi bệnh ở sổ đăng ký"))


def _khoi_record_g7(out_dir: Path, meta: dict, g1: dict, g2: dict, study: str = "") -> dict:
    """RECORD 2015 (dữ liệu thường quy) — 1.1 nguồn dữ liệu ở tóm tắt, 7.1 định nghĩa vận hành (G1), 6.2 kiểm định
    mã/thuật toán và 12.1 quyền truy cập cơ sở dữ liệu (đặc tả PI), 12.2 làm sạch (G5), 13.1 lọc theo chất lượng và
    sẵn có của dữ liệu (sổ sàng lọc + G6 — `_loc_du_lieu_record_g7`), 19.1 dữ liệu không thu thập cho câu hỏi nghiên cứu
    (suy từ thiết kế hồi cứu trên dữ liệu thứ cấp đã chốt ở G2)."""
    nguon = _gia_tri_chot(g1.get("data_collection_method"))
    tom_tat = [] if _bien_the_neu_nguon_o_tom_tat(meta) else [
        ("**Data source:** " + (f"{_nguon_gon_g7(nguon)}." if nguon else
                                _o_can("loại dữ liệu thường quy và tên cơ sở dữ liệu nguồn"))) + "  ", ""]
    po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), dict) else {}
    phoi = _gia_tri_chot(g1.get("intervention_or_exposure"))
    dn = ([f"phơi nhiễm được xác định theo: {_ha_dau(phoi)}"] if phoi and not phoi.lower().startswith("không") else []) \
        + ([f"kết cục chính được xác định theo: {_ha_dau(_gia_tri_chot(po.get('measure')))}"]
           if _gia_tri_chot(po.get("measure")) else [])
    dong = [f"*Định nghĩa vận hành từ dữ liệu thường quy:* {'; '.join(dn)}.  " if dn else
            "*Định nghĩa vận hành từ dữ liệu thường quy:* " + _o_can("mã và quy tắc phân loại phơi nhiễm, kết cục, "
                                                                    "biến nhiễu lấy từ dữ liệu thường quy") + "  ",
            _dong_khai("Kiểm định mã và thuật toán chọn quần thể", _khai_pi_g7(meta, "routine_code_validation"),
                       "nghiên cứu kiểm định mã/thuật toán đã dùng, hoặc cách nhóm tự kiểm định (vd đối chiếu mẫu hồ "
                       "sơ)"),
            _dong_khai("Quyền truy cập cơ sở dữ liệu của nhóm nghiên cứu", _khai_pi_g7(meta, "routine_database_access"),
                       "mức độ nhóm nghiên cứu được truy cập cơ sở dữ liệu nguồn dùng để tạo quần thể"),
            _dong_khai("Làm sạch dữ liệu", _lam_sach_g7(out_dir).rstrip("."),
                       "phương pháp làm sạch dữ liệu (báo cáo làm sạch chưa có hoặc chưa sẵn sàng khoá)")]
    if str(g2.get("recruitment_mode") or "").strip() == "RETROSPECTIVE_SECONDARY_DATA":
        trong_ngoac = f" ({_ha_dau(nguon)})" if nguon and len(nguon) <= 360 else " (mô tả ở phần Phương pháp)" if nguon else ""
        md = " và ".join(x for mau, x in _MUC_DICH_NGUON if mau.search(nguon))
        bl = [f"*Dữ liệu thường quy:* dữ liệu trích từ nguồn có sẵn{trong_ngoac}, "
              + (f"vốn được ghi nhận cho mục đích {md}, " if md else "") + "không thu thập cho câu hỏi nghiên cứu này.  "]
        sai_lech = _sai_lech_chot_g7(meta, g1)
        if sai_lech:
            bl.append(f"*Sai lệch tiềm ẩn đã xác định ở thiết kế và chiều tác động có thể có:* {sai_lech}.  ")
    elif (co_san := _NGUON_CO_SAN_RE.search(nguon)) and (sai_lech := _sai_lech_chot_g7(meta, g1)):
        # 22/12/2026: khảo sát thu mới CÓ dùng thêm nguồn có sẵn (C1a: mốc thời gian chờ từ HIS) — cả nguồn lẫn sai lệch đã
        # chốt ở G1, trước đây vẫn hỏi lại tác giả và người trả lời điền nhầm
        phan = re.sub(r"\s*\([^()]*\)", "", co_san.group(1)).strip(" .")
        bl = [f"*Dữ liệu thường quy:* một phần số liệu lấy từ nguồn có sẵn ({_ha_dau(phan)}), vốn được ghi nhận cho hoạt động "
              "khám chữa bệnh, không thu thập cho câu hỏi nghiên cứu này.  ",
              f"*Sai lệch tiềm ẩn đã xác định ở thiết kế và chiều tác động có thể có:* {sai_lech}.  "]
    else:
        bl = ["*Dữ liệu thường quy:* " + _o_can("hệ quả của việc dùng dữ liệu không thu thập cho câu hỏi nghiên cứu "
                                                "(phân loại sai, nhiễu không đo, dữ liệu thiếu)") + "  "]
    return {"tom_tat": tom_tat, "phuong_phap": ["**§6a Dữ liệu thường quy (RECORD 2015):**  ",
                                                *[x for d in dong for x in (d, "")]],
            "ket_qua": _loc_du_lieu_record_g7(out_dir, study or Path(out_dir).name), "ban_luan_han_che": bl}


#: nhãn bản thảo của các dòng SAP §16 (run_g4_auto.KINH_TE_O). Ba mục CHEERS 2022 13, 18, 19 dùng nhãn KHÔNG mang từ
#: khoá K18 của mục — lời khai trong SAP phải tự nói nội dung (nhãn mang từ khoá làm mục đạt dù lời khai lạc đề).
_NHAN_KINH_TE_G7 = {"perspective": "Quan điểm phân tích (perspective)",
                    "outcome_valuation": "Cách quy đổi kết cục hiệu quả",
                    "heterogeneity": "Khác biệt kết quả kinh tế giữa các nhóm người bệnh",
                    "distributional_effects": "Tác động theo đối tượng hưởng lợi",
                    "patient_involvement": "Sự tham gia của người bệnh vào phân tích kinh tế"}


def _sap_muc_16_g7(out_dir: Path, study: str) -> Optional[dict]:
    """Các dòng «- **Nhãn:** giá trị» của mục §16 ĐÁNH GIÁ KINH TẾ Y TẾ — từ HỢP ĐỒNG SAP; SAP không có §16 ⇒ None."""
    import hop_dong_sap as HD  # noqa: PLC0415

    hd = _hop_dong_sap(out_dir, study)
    if not HD.co_muc(hd, 16):
        return None
    return {nhan: re.sub(r"`([^`]*)`", r"\1", re.sub(r"\s*\*\([^)]*\)\*", "", gt)).strip().rstrip(".")
            for nhan, gt in HD.cac_nhan(hd, 16) if gt.strip()}


def _sap_bia_thuan_g7(sap: Optional[dict]) -> bool:
    """SAP §16 khai «Loại phân tích» là BIA thuần (không kèm CEA/CUA/CBA) — cùng định nghĩa với khuôn §16 của G4."""
    if not sap:
        return False
    import run_g4_auto as G4A  # noqa: PLC0415

    return G4A.la_bia_thuan({"loai_phan_tich": sap.get("Loại phân tích", "")})


def _khoi_bia_g7(sap: dict) -> list:
    """Phương pháp phân tích TÁC ĐỘNG NGÂN SÁCH (08/12/2026 — chip BIA): SAP §16 khuôn BIA (ISPOR BIA GPP II, PMID
    24438712) ⇒ chép NGUYÊN chữ các dòng đã khai (quy mô quần thể, cơ cấu điều trị hiện tại/dự kiến, khung thời gian,
    chi phí, chiết khấu, kịch bản, kiểm định mô hình); dòng còn ô [CẦN…] ⇒ ô [CẦN] nói rõ thiếu gì. Không in nhãn CHEERS:
    luật hệ thống (G1-T8) báo cáo BIA theo ISPOR BIA GPP II."""
    import run_g4_auto as G4A  # noqa: PLC0415

    dong = ["**Phân tích tác động ngân sách (ISPOR BIA GPP II):**  ",
            "*Kế hoạch phân tích:* định trước ở mục §16 của kế hoạch phân tích thống kê (SAP); nơi truy cập như kế "
            "hoạch phân tích thống kê (mục Khai báo).  ", ""]
    for _khoa, nhan_sap, goi_y in G4A.KINH_TE_O_BIA:
        gt = sap.get(nhan_sap, "")
        dong += [_dong_khai(nhan_sap, "" if "[CẦN" in gt.upper() else gt,
                            f"{_ha_chu_dau(nhan_sap)}: {goi_y} — khai ở SAP §16"), ""]
    for nhan in ("Nguồn tham số", "Phân tích chính", "Bất định"):
        if sap.get(nhan) and "[CẦN" not in sap[nhan].upper():
            dong += [f"*{nhan}:* {sap[nhan]}.  ", ""]
    return dong


def _khoi_kinh_te_g7(out_dir: Path, study: str) -> list:
    """Phương pháp đánh giá kinh tế y tế (CHEERS 2022 mục 4, 7–15, 17–21) — 22/11/2026, giả lập biến thể kinh tế y tế:
    SAP đã khoá §16 (góc nhìn, so sánh, khung thời gian, chiết khấu, tiền tệ/năm giá, hạng mục chi phí, đơn vị hiệu quả,
    WTP…) nhưng bản thảo không có dòng nào về phần kinh tế ⇒ K18 báo thiếu CHEERS 4, 8, 10, 13, 18, 19. Chép NGUYÊN chữ
    SAP §16; dòng SAP còn ô [CẦN…] hoặc vắng (SAP cũ chưa có mục) ⇒ ô [CẦN] nói rõ thiếu gì. SAP không có §16 ⇒ []."""
    sap = _sap_muc_16_g7(out_dir, study)
    if sap is None:
        return []
    import run_g4_auto as G4A  # noqa: PLC0415 — nhãn dòng SAP §16 là hợp đồng của bộ sinh G4

    if _sap_bia_thuan_g7(sap):
        return _khoi_bia_g7(sap)
    dong = ["**Đánh giá kinh tế y tế (CHEERS 2022):**  ",
            "*Kế hoạch phân tích kinh tế:* định trước ở mục §16 của kế hoạch phân tích thống kê (SAP); nơi truy cập như "
            "kế hoạch phân tích thống kê (mục Khai báo).  ", ""]
    for khoa, nhan_sap, goi_y in G4A.KINH_TE_O:
        gt = sap.get(nhan_sap, "")
        dong += [_dong_khai(_NHAN_KINH_TE_G7.get(khoa, nhan_sap), "" if "[CẦN" in gt.upper() else gt,
                            f"{_ha_chu_dau(nhan_sap)}: {goi_y} — khai ở SAP §16"), ""]
    for nhan in ("Phân tích chính", "Bất định"):
        if sap.get(nhan) and "[CẦN" not in sap[nhan].upper():
            dong += [f"*{nhan}:* {sap[nhan]}.  ", ""]
    return dong


def _dong_g6_da_kiem(out_dir: Path, vai: str, chon: Callable[[dict], bool], dung: Callable[[dict], str]
                     ) -> Optional[str]:
    """MỘT dòng dựng từ MỘT tóm tắt G6 (`dung(tóm tắt)`) đi qua ĐÚNG đường kiểm của `dung_ket_cuc_phu_g6` (dữ liệu đã
    khoá, sha256 trùng, đặc tả SAP khớp, mọi số có nguyên văn trong tóm tắt — `kiem_so_trich_g6`) — 06/12/2026, dòng
    tóm tắt (CHEERS 2022 mục 2, TRIPOD+AI T7†) chép số mà không đi đường riêng. Trả dòng đã đổi quy ước số tiếng Việt;
    không phân tích nào khớp `chon` hoặc không đạt kiểm ⇒ None."""
    bat: list = []

    def _khoi(tt: dict, _ten: str, _gate: str) -> list:
        d = dung(tt)
        if d:
            bat.append(d)
        return [d] if d else []

    ra = dung_ket_cuc_phu_g6(out_dir, vai=vai, chon=chon, khoi_fn=_khoi) or []
    return next((hien_so_g6(d) for d in bat if hien_so_g6(d) in ra), None)


def _cau_kinh_te_g6(tt: dict) -> str:
    """Câu kết quả kinh tế cho tóm tắt (CHEERS 2022 mục 2) từ tóm tắt G6 loại «kinh_te»: chi phí và hiệu quả gia tăng
    kèm KTC, ICER và góc phần tư, phân tích bất định bằng bootstrap (lợi ích ròng gia tăng tại ngưỡng WTP, CEAC tại đúng
    ngưỡng đó). Số theo cách trình bày của G6 (`_tien_g6`, `_ty_g6` — như `_khoi_kinh_te_g6`). Không phải loại kinh tế
    hay thiếu ΔC/ΔE ⇒ ""."""
    kq = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
    if tt.get("loai_dac_thu") != "kinh_te" or not all(isinstance(kq.get(k), (int, float)) for k in ("delta_c",
                                                                                                    "delta_e")):
        return ""

    def _ci(k: str, f: Callable[[Any], str]) -> str:
        ci = kq.get(k)
        return f" (KTC 95% {f(ci[0])} đến {f(ci[1])})" if isinstance(ci, (list, tuple)) and len(ci) == 2 else ""

    bs = kq.get("bootstrap") if isinstance(kq.get("bootstrap"), dict) else {}
    icer = (f"ICER {_tien_g6(kq['icer'])}" if isinstance(kq.get("icer"), (int, float))
            and not isinstance(kq.get("icer"), bool) else "ICER không tính được")
    goc = f" (góc phần tư {_mot_dong(kq['goc_phan_tu'], 60).split(' (')[0]})" if kq.get("goc_phan_tu") else ""
    cau = (f"{_DAU_CAU_KINH_TE}: chi phí gia tăng ΔC {_tien_g6(kq['delta_c'])}"
           f"{_ci('ci_95_delta_c', _tien_g6)}, hiệu quả gia tăng ΔE {_ty_g6(kq['delta_e'])}"
           f"{_ci('ci_95_delta_e', _ty_g6)}, {icer}{goc}")
    if bs.get("so_lap") and isinstance(kq.get("nmb_tai_wtp"), (int, float)):
        wtp = kq.get("nguong_wtp")
        ceac = next((c for c in kq.get("ceac") or [] if isinstance(c, dict) and c.get("wtp") == wtp
                     and isinstance(c.get("ty_le_chi_phi_hieu_qua"), (int, float))), None)
        cau += (f"; phân tích bất định bằng bootstrap {_so_g6(bs['so_lap'])} lần lặp: lợi ích ròng gia tăng tại ngưỡng "
                f"sẵn lòng chi trả (WTP) {_tien_g6(wtp)} là {_tien_g6(kq['nmb_tai_wtp'])}{_ci('ci_95_nmb', _tien_g6)}"
                + (f", đường cong chấp nhận chi phí–hiệu quả (CEAC) {_ty_g6(ceac['ty_le_chi_phi_hieu_qua'])} tại "
                   "ngưỡng này" if ceac else ""))
    return cau + f". {NHAN_DOI_CHIEU_G6}"


def _tien_te_g7(out_dir: Path, study: str) -> str:
    """Đơn vị tiền tệ và năm giá đã khai ở SAP §16 («VND, giá năm 2026»); chưa khai ⇒ ""."""
    gt = (_sap_muc_16_g7(out_dir, study) or {}).get("Đơn vị tiền tệ và năm giá", "")
    return "" if "[CẦN" in gt.upper() else gt.strip()


_TEN_BANG_KINH_TE = "phân tích chi phí–hiệu quả — giá trị, bất định và nguồn"
_DAU_CAU_KINH_TE = "Phân tích chi phí–hiệu quả đi kèm thử nghiệm"


def _ghi_tien_te_g7(dong: list, out_dir: Path, study: str) -> list:
    """Bảng và câu tóm tắt kinh tế nêu đơn vị tiền tệ kèm năm giá (CHEERS 2022 mục 15). 24/12/2026: tóm tắt in «ΔC
    649.953», người đọc không biết là đồng hay đô la, giá năm nào. Ghi SAU khi mọi số đã đối chiếu với tóm tắt G6 vì
    năm giá đến từ SAP, không phải từ G6."""
    can = [i for i, d in enumerate(dong) if _TEN_BANG_KINH_TE in d or _DAU_CAU_KINH_TE + ":" in d]
    tien = _tien_te_g7(out_dir, study) if can else ""
    if not tien:
        return dong
    ra = list(dong)
    for i in can:
        for cu in (_TEN_BANG_KINH_TE, _DAU_CAU_KINH_TE):
            ra[i] = ra[i].replace(cu, f"{cu} (số tiền tính bằng {tien})", 1)
    return ra


def _tom_tat_kinh_te_g7(out_dir: Path, study: str) -> list:
    """Dòng «Economic evaluation» của tóm tắt (CHEERS 2022 mục 2: tóm tắt nêu kết quả và phân tích thay thế) — 06/12/2026,
    trọn vòng biến thể kinh tế y tế: G6 đã tính ICER/NMB/bootstrap/CEAC nhưng tóm tắt không có dòng kinh tế nào ⇒ K18
    báo thiếu «phân tích thay thế». Chép từ tóm tắt G6 loại «kinh_te» qua đường kiểm chung (`_dong_g6_da_kiem`); G6 chưa
    chạy hay không đạt kiểm ⇒ ô [CẦN KẾT QUẢ THẬT] nói rõ thiếu gì. SAP không có §16 ⇒ []."""
    sap = _sap_muc_16_g7(out_dir, study)
    if sap is None:
        return []
    if _sap_bia_thuan_g7(sap):  # 08/12/2026: BIA không có kết quả G6 (G6 «kinh_te» từ chối BIA) — số từ lệnh bia
        return ["**Budget impact:** [CẦN KẾT QUẢ THẬT — ngân sách hai kịch bản và tác động ngân sách ΔB theo từng năm, "
                "kèm phân tích kịch bản/độ nhạy, từ `health_econ_calc.py bia` với tham số SAP §16]  ", ""]
    for vai in ("phu", "chinh"):
        d = _dong_g6_da_kiem(out_dir, vai, lambda pt: (pt.get("tham_so") or {}).get("loai_dac_thu") == "kinh_te",
                             _cau_kinh_te_g6)
        if d:
            return _ghi_tien_te_g7([f"**Economic evaluation:** {d}  ", ""], out_dir, study)
    return ["**Economic evaluation:** [CẦN KẾT QUẢ THẬT — chi phí và hiệu quả gia tăng kèm KTC, ICER, phân tích bất "
            "định (bootstrap, CEAC) từ phân tích kinh tế G6 theo SAP §16]  ", ""]


def _cheers_25_g7(out_dir: Path, study: str, meta: dict) -> list:
    """CHEERS 2022 mục 25 (06/12/2026): khác biệt mà sự tham gia của người bệnh, cộng đồng hay bên liên quan tạo ra cho
    cách tiếp cận hoặc phát hiện — kể cả khi không có. Chép lời khai tác giả `gate_params.G7.patient_involvement_effect`
    (nhóm thực hiện biết sau khi làm); vắng ⇒ ô [CẦN] kèm điều SAP §16 đã định (mục 21) để tác giả đối chiếu. SAP không có
    §16 ⇒ []."""
    sap = _sap_muc_16_g7(out_dir, study)
    if sap is None:
        return []
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    ke_hoach = next((gt for nhan, gt in sap.items() if "CHEERS 2022 mục 21" in nhan and "[CẦN" not in gt.upper()), "")
    viec = ("khác biệt mà sự tham gia của người bệnh, cộng đồng hay bên liên quan tạo ra cho cách tiếp cận hoặc phát "
            "hiện, hoặc nêu không có" + (f"; SAP §16 đã định: {_trong_o(ke_hoach, 160)}" if ke_hoach else ""))
    return [_dong_khai("Sự tham gia của người bệnh và cộng đồng — khác biệt tạo ra cho nghiên cứu (CHEERS 2022 "
                       "mục 25)",
                       _gia_tri_chot(g7.get("patient_involvement_effect")).rstrip("."), viec), ""]


#: 06/12/2026 (TRIPOD+AI T7†): loại mô hình mà G6 ước lượng cho phân tích «du_bao» — HỢP ĐỒNG của công cụ
#: (`phan_tich_thiet_ke_dac_thu.du_bao` luôn dùng `statsmodels.Logit`; bản R `glm(family = binomial())`)
MO_HINH_DU_BAO_G6 = "hồi quy logistic"


def _cau_mo_hinh_du_bao_g6(tt: dict) -> str:
    """Câu xây dựng mô hình cho tóm tắt (TRIPOD+AI for Abstracts T7†: loại mô hình, các bước xây dựng, cách kiểm định nội)
    từ tóm tắt G6 loại «du_bao» CÓ bootstrap: yếu tố dự báo định trước của đặc tả, số người và số biến cố, số lần lặp
    bootstrap hiệu chỉnh lạc quan. Không đúng loại hay không có bootstrap ⇒ ""."""
    dt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
    dac_ta = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    bs = dt.get("bootstrap") if isinstance(dt.get("bootstrap"), dict) else {}
    cv = [str(c) for c in dac_ta.get("covariates") or [] if re.fullmatch(r"\w+", str(c))]
    if tt.get("loai_dac_thu") != "du_bao" or not (cv and bs.get("B") and isinstance(dt.get("n"), int)):
        return ""
    bien_co = f" có {_so_g6(dt['n_bien_co'])} biến cố" if isinstance(dt.get("n_bien_co"), int) else ""
    return (f"Mô hình {MO_HINH_DU_BAO_G6} với các yếu tố dự báo định trước {', '.join(f'`{c}`' for c in cv)}, ước "
            f"lượng trên {_so_g6(dt['n'])} người{bien_co}; kiểm định nội bằng bootstrap {_so_g6(bs['B'])} lần lặp để "
            f"hiệu chỉnh lạc quan. {NHAN_DOI_CHIEU_G6}")


def _tom_tat_mo_hinh_du_bao_g7(out_dir: Path) -> list:
    """Dòng «Model development» của tóm tắt mô hình dự báo (TRIPOD+AI 2024 mục 2 — T7†) — 06/12/2026, trọn vòng mô hình dự
    báo: tóm tắt có hiệu năng sau hiệu chỉnh lạc quan nhưng không nêu loại mô hình ⇒ K18 báo thiếu T7†. Chép từ phân tích
    G6 «du_bao» có bootstrap (vai chính hoặc độ nhạy) qua đường kiểm chung; không có ⇒ ô [CẦN] nói rõ thiếu gì."""
    for vai in ("chinh", "do_nhay"):
        d = _dong_g6_da_kiem(out_dir, vai, lambda pt: (pt.get("tham_so") or {}).get("loai_dac_thu") == "du_bao"
                             and bool((pt.get("tham_so") or {}).get("bootstrap")), _cau_mo_hinh_du_bao_g6)
        if d:
            return [f"**Model development:** {d}  ", ""]
    return ["**Model development:** [CẦN KẾT QUẢ THẬT — loại mô hình, yếu tố dự báo và cách kiểm định nội (bootstrap "
            "hay kiểm chéo, số lần lặp) từ phân tích G6 theo SAP]  ", ""]


def _doc_du_lieu_khoa_g7(out_dir: Path) -> list:
    """Hàng của bộ dữ liệu ĐÃ KHOÁ (đường dẫn + sha256 của DATA_LOCK_manifest); sha lệch hay không đọc được ⇒ []."""
    import hashlib  # noqa: PLC0415

    try:
        mf = json.loads((Path(out_dir) / "DATA_LOCK_manifest.json").read_text(encoding="utf-8"))
        p = Path(out_dir) / str(mf.get("locked_dataset_path") or "")
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != str(mf.get("sha256") or "").lower():
            return []
        with p.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except (OSError, ValueError, csv.Error, TypeError):
        return []


def trinh_tu_bac_thang(hang: list, cot_cum: str, cot_nhom: str, ung_vien: list) -> dict:
    """Trình tự chuyển của thử nghiệm cụm BẬC THANG đọc từ dữ liệu (04/12/2026 — kịch bản trọn vòng bậc thang: bản thảo
    ghi «24 cụm vào nhóm chưa triển khai và 24 cụm vào nhóm đã triển khai», vì mỗi cụm có số liệu ở CẢ HAI điều kiện;
    CONSORT-SW 13a đếm cụm theo TRÌNH TỰ).

    Cột giai đoạn là cột ứng viên (hiệp biến của đặc tả phân tích) mang chữ ký bậc thang: giá trị số, ≥ 3 mức; trong
    mỗi cụm, mỗi giai đoạn chỉ một điều kiện; mọi cụm cùng điều kiện chứng ở giai đoạn đầu, rồi chuyển ĐÚNG MỘT LẦN sang
    cùng một điều kiện can thiệp và giữ tới hết. Trả {cot_giai_doan, nhom_chung, nhom_can_thiep, so_trinh_tu,
    cum_theo_trinh_tu: {giai đoạn chuyển: số cụm}} khi đúng MỘT cột thoả; không cột nào hay nhiều cột ⇒ {}."""
    tim = []
    for cot in ung_vien:
        if not hang or cot not in hang[0] or cot_cum not in hang[0] or cot_nhom not in hang[0]:
            continue
        o: dict = {}
        hong = False
        for r in hang:
            c, g, t = (str(r.get(k) or "").strip() for k in (cot_cum, cot_nhom, cot))
            if not (c and g and t):
                continue
            try:
                v = float(t.replace(",", "."))
            except ValueError:
                hong = True
                break
            if o.setdefault(c, {}).setdefault(v, g) != g:  # một cụm-giai đoạn mang hai điều kiện
                hong = True
                break
        if hong or len(o) < 2 or len({v for d in o.values() for v in d}) < 3:
            continue
        dau = {d[min(d)] for d in o.values()}
        if len(dau) != 1:
            continue
        chung = dau.pop()
        chuyen: dict = {}
        sau: set = set()
        for c, d in o.items():
            ky = sorted(d)
            day = [d[v] for v in ky]
            khac = [i for i, g in enumerate(day) if g != chung]
            if not khac:  # cụm không bao giờ chuyển
                hong = True
                break
            # Từ lúc chuyển tới hết, mọi cụm chỉ được mang MỘT điều kiện chung (≠ chứng): quay lại chứng (bắt chéo) hay
            # chuyển sang mức can thiệp khác ⇒ `sau` có ≥ 2 phần tử ⇒ không phải bậc thang (chốt ở dòng ngay dưới vòng).
            sau.update(day[khac[0]:])
            chuyen[c] = ky[khac[0]]
        if hong or len(sau) != 1:
            continue
        dem: dict = {}
        for v in chuyen.values():
            dem[v] = dem.get(v, 0) + 1
        tim.append({"cot_giai_doan": cot, "nhom_chung": chung, "nhom_can_thiep": sau.pop(), "so_trinh_tu": len(dem),
                    "cum_theo_trinh_tu": dict(sorted(dem.items()))})
    return tim[0] if len(tim) == 1 else {}


def _cum_theo_nhom_g7(out_dir: Path, cot_cum: str, cot_nhom: str) -> dict:
    """{mã nhóm: số cụm khác nhau} đếm trên bộ dữ liệu ĐÃ KHOÁ (đường dẫn + sha256 của DATA_LOCK_manifest; sha lệch,
    thiếu cột hay không đọc được ⇒ {}). Chỉ đếm, không tính thống kê — tóm tắt G6 (`icc_cluster`) chỉ ghi tổng số cụm."""
    hang = _doc_du_lieu_khoa_g7(out_dir)
    if not hang or cot_cum not in hang[0] or cot_nhom not in hang[0]:
        return {}
    cum: dict = {}
    for r in hang:
        g, c = str(r.get(cot_nhom) or "").strip(), str(r.get(cot_cum) or "").strip()
        if g and c:
            cum.setdefault(g, set()).add(c)
    return {g: len(v) for g, v in cum.items()}


def _khoi_mo_rong_consort_g7(out_dir: Path, study: str, meta: dict, g1: dict, g3: dict,
                             redcap_vars: Optional[list]) -> dict:
    """Phần mở rộng CONSORT 2010 cho thử nghiệm theo cụm (Campbell 2012, PMID 22951546) và không kém hơn (Piaggio 2012,
    PMID 23268518) — 22/11/2026 (K18 bản thảo áp hai phần mở rộng; giả lập: thử nghiệm cụm thiếu 1b, 2b, 3a, 4a, 5, 6a,
    7a, 10c, 12a, 13a, 13b, 15, 17a; không kém hơn thiếu 2a, 2b, 4a, 5, 6a). Chép dữ kiện đã chốt: G1 (`cluster_definition`
    — mức cụm/cá nhân của can thiệp, mục tiêu, kết cục; `cluster_eligibility`; `cluster_consent`; `ni_rationale`;
    `ni_constancy`), G3 (ICC + nguồn + bất định, số cụm, cỡ cụm; `margin_justification`), SAP §4 (cách tính cấu trúc
    cụm), tóm tắt G6 hợp lệ (`icc_cluster`: số cụm, cỡ cụm, ICC ước tính), sổ sàng lọc (mất theo dõi mức cá nhân) và
    số cụm mỗi nhóm đếm trên dữ liệu đã khoá. Trường vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu). Không phải thử
    nghiệm cụm/không kém hơn ⇒ mọi khoá rỗng."""
    ra: dict = {k: [] for k in ("tom_tat", "phuong_phap_3", "phuong_phap", "ket_qua")}
    khai = lambda k: _gia_tri_chot(g1.get(k)) or _khai_pi_g7(meta, k)  # noqa: E731
    cum = g3.get("icc") is not None and g3.get("cluster_size") is not None
    ni = str(g3.get("hypothesis_type") or "").strip() in ("non_inferiority", "equivalence")
    if ni:
        ra["phuong_phap_3"] += [
            _dong_khai("Lý do chọn thiết kế không kém hơn", khai("ni_rationale"),
                       "lý do dùng thiết kế không kém hơn/tương đương (lợi thế của can thiệp mới)"), "",
            _dong_khai("Tương đồng với thử nghiệm đã xác lập hiệu quả của nhóm chứng", khai("ni_constancy"),
                       "quần thể, điều trị nhóm chứng và kết cục so với thử nghiệm đã xác lập hiệu quả; kết cục nào "
                       "kiểm định không kém hơn"), ""]
        ra["phuong_phap"] += [_dong_khai("Lý do chọn biên không kém hơn", _gia_tri_chot(g3.get("margin_justification")),
                                         "biên Δ được chọn thế nào (hiệu ứng đã xác lập, phần hiệu ứng giữ lại)"), ""]
    if not cum:
        return ra
    tc = g1.get("cluster_eligibility")
    tc = "; ".join(_gia_tri_chot(x).rstrip(".") for x in tc if _gia_tri_chot(x)) if isinstance(tc, list) else \
        _gia_tri_chot(tc)
    # 11/12/2026 (YC-06): Phương pháp tự nêu đơn vị phân bổ — K18 nhận phần mở rộng cụm ở Phương pháp + Tóm tắt; trước
    # đây chỉ đuôi «: thử nghiệm ngẫu nhiên theo cụm» của chủ đề trong câu Background kích hoạt (đuôi thiết kế nay bỏ
    # khỏi câu đó — `_chu_de_lam_sang_g7`). Dữ kiện: G3 tính cỡ mẫu theo cụm (ICC + cỡ cụm), không suy từ tên đề tài.
    ra["phuong_phap_3"] += [
        "*Đơn vị phân bổ ngẫu nhiên:* cụm — thử nghiệm ngẫu nhiên theo cụm (cỡ mẫu G3 tính theo cụm).  ", "",
        _dong_khai("Định nghĩa cụm và mức áp dụng", khai("cluster_definition"),
                   "cụm là gì; can thiệp, mục tiêu và kết cục ở mức cụm hay mức cá nhân"), "",
        _dong_khai("Tiêu chuẩn chọn cụm", tc, "tiêu chuẩn chọn cụm (phòng khám/cơ sở) vào nghiên cứu"), "",
        _dong_khai("Đồng ý tham gia ở mức cụm và mức cá nhân", khai("cluster_consent"),
                   "xin đồng ý từ đại diện cụm và/hoặc từng người, trước hay sau khi phân bổ cụm"), ""]
    nguon_icc = _gia_tri_chot(g3.get("icc_source"))
    deu = g3.get("equal_cluster_sizes")
    # 23/11/2026: tham số G3 in kiểu Việt («ICC = 0,05») — chốt «điền sai kiểu» Q4
    co = (f"ICC = {so_viet(g3['icc'])}" + (f" theo {nguon_icc.rstrip('.')}" if nguon_icc else "")
          + (f"; {g3['n_clusters']} cụm" if isinstance(g3.get("n_clusters"), int) else "")
          + f", {so_viet(g3['cluster_size'])} người mỗi cụm"
          + ("; cỡ cụm đều" if deu is True else "; cỡ cụm không đều" if deu is False else ""))
    sap = _sap_tom_tat(out_dir, study)
    ra["phuong_phap"] += [
        _dong_khai("Hệ số tương quan nội cụm dùng tính cỡ mẫu", co if nguon_icc else "",
                   "ICC giả định kèm nguồn và khoảng bất định, số cụm, cỡ cụm đều hay không đều"), "",
        _dong_khai("Cách tính cấu trúc cụm trong phân tích (SAP §4)", sap.get("hieu_chinh_cum", ""),
                   "cách tính cấu trúc cụm trong phân tích chính (mô hình hiệu ứng hỗn hợp, GEE, sai số chuẩn theo "
                   "cụm) — khai ở SAP §4"), ""]
    # ── kết quả: tóm tắt G6 hợp lệ + dữ liệu đã khoá + sổ sàng lọc ──
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else {}
    ic = tt.get("icc_cluster") if isinstance(tt.get("icc_cluster"), dict) else {}
    nhom = str(((tt.get("dac_ta_phan_tich") or {}) if isinstance(tt.get("dac_ta_phan_tich"), dict) else {})
               .get("group") or "")
    if not (isinstance(ic.get("so_cum"), int) and ic.get("cot_cum") and nhom):
        return ra
    N = NHAN_DOI_CHIEU_G6
    nhan = nhan_nhom_bang1(tt, redcap_vars)
    n_nhom = ((tt.get("table1") or {}).get("n_per_group") or {}) if isinstance(tt.get("table1"), dict) else {}
    dem = _cum_theo_nhom_g7(out_dir, str(ic["cot_cum"]), nhom)
    ten = lambda g: f"nhóm {_ha_chu_dau(nhan[g])}" if g in nhan else f"nhóm `{g}`"  # noqa: E731
    so_cum_nhom = {g: dem.get(_ma_nhom(g)) or dem.get(str(g)) for g in n_nhom}
    theo_nhom = [f"{so_cum_nhom[g]} cụm vào {ten(g)} ({n} người)" for g, n in n_nhom.items() if so_cum_nhom[g]]
    # 04/12/2026 (kịch bản trọn vòng bậc thang): cụm có số liệu ở NHIỀU nhóm — bậc thang: mỗi phòng khám qua cả hai điều
    # kiện — thì «X cụm vào nhóm Y» sai nghĩa phân bổ ⇒ đếm theo TRÌNH TỰ chuyển đọc từ dữ liệu đã khoá (CONSORT-SW 13a);
    # không nhận ra trình tự ⇒ ô [CẦN], không in câu theo nhóm. Hiệu ứng thiết kế 1 + (m − 1)·ICC giả định cụm lồng trong
    # nhánh ⇒ không in cho thiết kế này.
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    cum_nhieu_nhom = str(BTTK.khoi(meta).get("ma") or "") == "stepped_wedge" or sum(dem.values()) > ic["so_cum"]
    trinh_tu: dict = {}
    if cum_nhieu_nhom:
        dac_ta = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
        trinh_tu = trinh_tu_bac_thang(_doc_du_lieu_khoa_g7(out_dir), str(ic["cot_cum"]), nhom,
                                      [str(x) for x in dac_ta.get("covariates") or [] if str(x) != nhom])
        if sum((trinh_tu.get("cum_theo_trinh_tu") or {}).values()) != ic["so_cum"]:
            trinh_tu = {}
    ky = lambda v: str(int(v)) if float(v).is_integer() else so_viet(v)  # noqa: E731
    theo_trinh_tu = [f"{n} cụm chuyển ở giai đoạn {ky(v)}" for v, n in (trinh_tu.get("cum_theo_trinh_tu") or {}).items()]
    kq = []
    if cum_nhieu_nhom and trinh_tu:
        dk = [(f"điều kiện {_ha_chu_dau(nhan[g])}" if g in nhan else f"điều kiện `{g}`") + f" ({n} người)"
              for g, n in n_nhom.items()]
        kq.append(f"*Số cụm theo trình tự:* {ic['so_cum']} cụm được phân bổ ngẫu nhiên vào {trinh_tu['so_trinh_tu']} "
                  f"trình tự chuyển ({_noi_va(theo_trinh_tu)}) và đưa vào phân tích kết cục chính; mỗi cụm đóng góp số "
                  f"liệu cho cả hai điều kiện — {_noi_va(dk)}; n = {_so_g6(ic.get('n'))} {N}  ")
    elif cum_nhieu_nhom:
        kq.append(_dong_khai("Số cụm theo trình tự", "", "số cụm được phân bổ vào mỗi trình tự chuyển và đưa vào phân "
                             "tích kết cục chính (không nhận ra trình tự chuyển từ dữ liệu đã khoá)"))
    elif theo_nhom and len(theo_nhom) == len(n_nhom) and sum(dem.values()) == ic["so_cum"]:
        kq.append(f"*Số cụm theo nhóm:* {_noi_va(theo_nhom)} được phân bổ và đưa vào phân tích kết cục chính; tổng "
                  f"{ic['so_cum']} cụm, n = {_so_g6(ic.get('n'))} {N}  ")
    ke_hoach = g3.get("n_clusters") if isinstance(g3.get("n_clusters"), int) else None
    # câu mất mức cụm không viết «<số> cụm» trước tên nhóm (không làm bằng chứng giả cho «số cụm theo nhóm» — 13a)
    mat_cum = (("không cụm nào rút khỏi nghiên cứu" if ke_hoach == ic["so_cum"] else
                f"số cụm theo kế hoạch không có trong dữ liệu phân tích: {ke_hoach - ic['so_cum']}")
               + f" (số cụm phân tích/theo kế hoạch đã chốt ở G3: {ic['so_cum']}/{ke_hoach})") \
        if ke_hoach is not None and ke_hoach >= ic["so_cum"] else ""
    mat_nguoi = []
    nn = _nhan_nhanh_luong_g7(out_dir)  # 05/12/2026: bậc thang — nhánh của sổ là ĐIỀU KIỆN, không phải nhóm
    for t, buoc in ((doc_so_do_luong_g7(out_dir, study) or {}).get("nhanh") or {}).items():
        b = next((x for x in buoc if t and x["loai"] in ("loai", "ghi_nhan")
                  and x["buoc"].casefold().startswith("mất theo dõi")), None)
        if b is not None:
            mat_nguoi.append(f"{b['n']} người ở {nn} {_ha_chu_dau(t)}")
    if mat_cum and mat_nguoi:
        kq.append(f"*Mất và loại ở mức cụm và mức cá nhân:* {mat_cum}; mức cá nhân: {_noi_va(mat_nguoi)} mất theo dõi "
                  "hoặc ngừng can thiệp (sổ sàng lọc, lý do ở sơ đồ luồng)  ")
    if all(isinstance(ic.get(k), (int, float)) for k in ("co_cum_trung_binh", "co_cum_min", "co_cum_max")):
        kq.append(f"*Đặc điểm nền ở mức cụm:* cỡ cụm trung bình {_so_g6(ic['co_cum_trung_binh'])} người (nhỏ nhất "
                  f"{_so_g6(ic['co_cum_min'])}, lớn nhất {_so_g6(ic['co_cum_max'])}) {N}  ")
    if isinstance(ic.get("icc"), (int, float)):
        kq.append(f"*Hệ số tương quan nội cụm ước tính cho kết cục chính:* ICC = {_so_g6(ic['icc'])}"
                  + (f"; hiệu ứng thiết kế {_so_g6(ic['hieu_ung_thiet_ke'])}"
                     if isinstance(ic.get("hieu_ung_thiet_ke"), (int, float)) and not cum_nhieu_nhom else "")
                  + f" (G6, `G6_icc_cluster.txt`) {N}  ")
    if kq:
        ra["ket_qua"] += ["", "**Cụm và người tham gia (CONSORT mở rộng cho thử nghiệm cụm):**  ",
                          *[x for d in hien_so_g6(kq) for x in (d, "")]]
        if trinh_tu:
            ra["tom_tat"] += [f"**Clusters:** {ic['so_cum']} cụm được phân bổ ngẫu nhiên vào {trinh_tu['so_trinh_tu']} "
                              f"trình tự chuyển ({_noi_va(theo_trinh_tu)}); mỗi cụm đóng góp số liệu cho cả hai điều "
                              f"kiện {N}  ", ""]
        elif theo_nhom and len(theo_nhom) == len(n_nhom) and not cum_nhieu_nhom:
            ra["tom_tat"] += [f"**Clusters:** {ic['so_cum']} cụm được phân bổ ngẫu nhiên theo cụm ({_noi_va(theo_nhom)}) "
                              f"{N}  ", ""]
    return ra


def _nhan_bien_g7(redcap_vars: Optional[list], bien: str) -> str:
    return next((str(v.get("label") or "").strip() for v in redcap_vars or []
                 if str(v.get("variable") or "") == bien and str(v.get("label") or "").strip()), "")


def _phan_bo_muc_do_benh_g7(out_dir: Path, meta: dict, redcap_vars: Optional[list]) -> str:
    """STARD 2015 mục 21a: phân bố mức độ bệnh ở người CÓ bệnh đích — giá trị G6 đã tính (Bảng 1 theo nhóm chuẩn tham
    chiếu) của biến đo mức độ bệnh PI đã khai (`disease_severity_variable`); nhóm có bệnh = nhóm có số người trùng
    `n_co_benh` của phân tích AUC. Thiếu khai báo, G6 chưa hợp lệ hay không tìm được dòng/nhóm ⇒ ô [CẦN]."""
    nhan = "*Phân bố mức độ bệnh ở người có bệnh đích"
    bien = _khai_pi_g7(meta, "disease_severity_variable")
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") else None
    if bien and re.fullmatch(r"\w+", bien) and isinstance(tt, dict):
        t1 = tt.get("table1") if isinstance(tt.get("table1"), dict) else {}
        dac_thu = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        auc = dac_thu.get("auc") if isinstance(dac_thu.get("auc"), dict) else {}
        n_benh = auc.get("n_co_benh")
        nhom = [g for g, n in (t1.get("n_per_group") or {}).items() if isinstance(n_benh, int) and n == n_benh]
        dong = next((r for r in t1.get("rows") or [] if isinstance(r, dict) and r.get("variable") == bien), None)
        gt = (dong.get("gia_tri") or {}).get(nhom[0]) if dong and len(nhom) == 1 else None
        if gt not in (None, ""):
            ten = _nhan_bien_g7(redcap_vars, bien)
            dang = "trung vị [khoảng tứ phân vị] " if re.fullmatch(r"[-\d.,]+ \[[^\]]+\]", str(gt).strip()) else ""
            return hien_so_g6(f"{nhan} ({ten or f'`{bien}`'}):* {dang}{_o_bang1(gt)} (n = {n_benh}) "
                              f"{NHAN_DOI_CHIEU_G6}  ")  # 23/11/2026: số G6 theo quy ước tiếng Việt
    return f"{nhan}:* " + _o_can("phân bố mức độ bệnh ở người có bệnh đích: khai biến đo mức độ bệnh và chạy phân tích "
                                 "trên dữ liệu đã khoá") + "  "


def _le_he_so(beta: float) -> int:
    """Số chữ số lẻ khi in hệ số β của mô hình dự báo: bốn chữ số có nghĩa, ít nhất ba và nhiều nhất chín chữ số lẻ —
    người đọc phải tính lại được nguy cơ cá nhân (TRIPOD+AI mục 22), β của biến thang lớn không được làm tròn thành 0."""
    if not beta or not math.isfinite(beta):
        return 3
    return min(9, max(3, 3 - math.floor(math.log10(abs(beta)))))


def _he_so_mo_hinh_g7(out_dir: Path) -> str:
    """TRIPOD+AI mục 22: công bố đầy đủ mô hình — hệ số β của MỌI số hạng (kể cả hằng số) G6 đã ước lượng trên dữ liệu
    đã khoá (`dac_thu.he_so` của tóm tắt G6 hợp lệ, loại «du_bao»); không có ⇒ ô [CẦN]."""
    nhan = "*Hệ số hồi quy đầy đủ của mô hình (β):* "
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") else {}
    he_so = ((tt.get("dac_thu") or {}).get("he_so") if isinstance(tt, dict) and isinstance(tt.get("dac_thu"), dict)
             else None)
    if isinstance(he_so, list) and he_so and all(isinstance(h, dict) and isinstance(h.get("beta"), (int, float))
                                                  for h in he_so):
        phan = [f"{'hằng số' if str(h.get('bien')).strip('() ') == 'hằng số' else '`' + str(h.get('bien')) + '`'} "
                f"= {_le_g6(h['beta'], _le_he_so(h['beta']))}" for h in he_so]
        return hien_so_g6(nhan + "; ".join(phan) + f" {NHAN_DOI_CHIEU_G6}  ")  # 23/11/2026: số G6 kiểu Việt
    return nhan + _o_can("hệ số của mọi số hạng trong mô hình cuối (kể cả hằng số) từ phân tích trên dữ liệu đã "
                         "khoá") + "  "


def _trich_dan_nc_tong_quan_g7(out_dir: Path, nguon: bool = False) -> str:
    """PRISMA 2020 mục 17: trích dẫn từng nghiên cứu được đưa vào — chỉ khi bảng trích xuất cấp nghiên cứu có cột định
    danh bài báo (PMID/DOI/tài liệu) điền đủ mọi dòng; không có ⇒ ô [CẦN] (mã nghiên cứu nội bộ không phải trích dẫn).

    25/12/2026: `nguon` = tổng quan không gộp (tổng quan phạm vi), không có bảng trích xuất vì bảng lập bản đồ chính là bộ
    dữ liệu đã khoá, mỗi dòng một nguồn ĐƯỢC ĐƯA VÀO ⇒ đọc trích dẫn ở đó. Số trần ở cột PMID, DOI được thêm tên loại mã."""
    ten = "nguồn" if nguon else "nghiên cứu"
    nhan = f"*Trích dẫn từng {ten} được đưa vào:* "
    p = Path(out_dir) / _TEP_TRICH_XUAT_TQ
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            dong = list(csv.DictReader(f))
    except (OSError, csv.Error):
        dong = []
    if nguon and not dong:
        dong = _doc_du_lieu_khoa_g7(out_dir)
    cot = next((c for c in (dong[0].keys() if dong else []) if c and _COT_TRICH_DAN_TQ.match(c.strip())), None)
    ma = next((c for c in (dong[0].keys() if dong else []) if c and c.strip().lower() in ("study", "study_id")), None)
    if cot and all(str(r.get(cot) or "").strip() for r in dong):
        loai = {"pmid": "PMID", "doi": "DOI"}.get(cot.strip().lower(), "")

        def _td(r: dict) -> str:
            v = str(r[cot]).strip()
            return v if not loai or loai in v.upper() else f"{loai} {v}"

        return nhan + "; ".join((f"{str(r.get(ma)).strip()} " if ma else "") + f"({_td(r)})" for r in dong) + ".  "
    return nhan + _o_can(f"trích dẫn (PMID/DOI) của từng {ten} đưa vào; "
                         + ("bảng lập bản đồ đã khoá" if nguon else "bảng trích xuất cấp nghiên cứu")
                         + " chưa có cột định danh bài báo") + "  "


def _chan_doan_khac_g7(out_dir: Path, meta: dict, redcap_vars: Optional[list]) -> str:
    """STARD 2015 mục 21b: phân bố chẩn đoán khác ở người KHÔNG có bệnh đích — giá trị G6 đã tính (Bảng 1 theo nhóm chuẩn
    tham chiếu) của biến PI đã khai (`alternative_diagnosis_variable`); nhóm không bệnh = nhóm có số người trùng
    `n_khong_benh` của phân tích AUC. Thiếu khai báo, G6 chưa hợp lệ, không tìm được dòng/nhóm, hay ô của nhóm không có
    quan sát ⇒ ô [CẦN] (không dựng số)."""
    nhan = "*Chẩn đoán khác ở người không có bệnh đích"
    bien = _khai_pi_g7(meta, "alternative_diagnosis_variable")
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") else None
    if bien and re.fullmatch(r"\w+", bien) and isinstance(tt, dict):
        t1 = tt.get("table1") if isinstance(tt.get("table1"), dict) else {}
        dac_thu = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
        auc = dac_thu.get("auc") if isinstance(dac_thu.get("auc"), dict) else {}
        n_khong = auc.get("n_khong_benh")
        nhom = [g for g, n in (t1.get("n_per_group") or {}).items() if isinstance(n_khong, int) and n == n_khong]
        dong = next((r for r in t1.get("rows") or [] if isinstance(r, dict) and r.get("variable") == bien), None)
        gt = (dong.get("gia_tri") or {}).get(nhom[0]) if dong and len(nhom) == 1 else None
        if gt not in (None, "") and not str(gt).startswith("N/A"):
            ten = _nhan_bien_g7(redcap_vars, bien)
            gt = re.sub(r"(\d)\((?=\d)", r"\1 (", _mot_dong(gt))  # «27(75%)» của tóm tắt G6
            return hien_so_g6(f"{nhan} ({ten or f'`{bien}`'}):* {gt} (n = {n_khong}) "
                              f"{NHAN_DOI_CHIEU_G6}  ")
    return f"{nhan}:* " + _o_can("phân bố chẩn đoán thay thế ở người không có bệnh đích: khai biến ghi chẩn đoán khác và "
                                 "chạy phân tích trên dữ liệu đã khoá") + "  "


def _bao_cao_loai_tong_quan_g7(out_dir: Path) -> str:
    """PRISMA 2020 mục 16b: trích dẫn các báo cáo có vẻ đạt tiêu chí nhưng bị loại ở bước toàn văn, kèm lý do — chỉ khi
    danh sách của nhóm sàng lọc (`TEP_LOAI_TOAN_VAN_TQ`) có trích dẫn và lý do ở MỌI dòng, và nhóm lý do của từng dòng là
    một lý do có SỐ ĐẾM ≥ số báo cáo trích của nhóm đó trong hộp «Báo cáo bị loại» của sổ sàng lọc (số không khớp sổ ⇒
    không in). Không có ⇒ ô [CẦN]."""
    nhan = "*Trích dẫn các báo cáo bị loại ở bước đánh giá toàn văn:* "
    o = _o_can("trích dẫn (PMID/DOI) từng báo cáo bị loại kèm lý do; sổ sàng lọc chỉ ghi số đếm") + "  "
    try:
        with (Path(out_dir) / TEP_LOAI_TOAN_VAN_TQ).open(encoding="utf-8-sig", newline="") as f:
            ds = [{k: str(v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    except (OSError, csv.Error):
        ds = []
    if not ds or not all(r.get("bao_cao") and r.get("trich_dan") and r.get("ly_do") and r.get("nhom_ly_do")
                         for r in ds):
        return nhan + o
    dem: dict = {}
    for p_luong in sorted(Path(out_dir).glob("SO_DO_LUONG_*.csv")):
        try:
            with p_luong.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    # 25/12/2026: hộp của tổng quan phạm vi tên «Nguồn bị loại» ⇒ danh sách có đủ vẫn bị coi là lệch sổ
                    if str(r.get("buoc") or "").strip().casefold() in ("báo cáo bị loại", "nguồn bị loại"):
                        for muc in str(r.get("ly_do") or "").split(";"):
                            ten, _, so = muc.partition(":")
                            if so.strip().isdigit():
                                dem[ten.strip().casefold()] = int(so)
        except (OSError, csv.Error):
            continue
        break
    can: dict = {}
    for r in ds:
        can[r["nhom_ly_do"].casefold()] = can.get(r["nhom_ly_do"].casefold(), 0) + 1
    if any(dem.get(k, 0) < v for k, v in can.items()):
        return nhan + _o_can("danh sách báo cáo bị loại không khớp số đếm theo lý do của sổ sàng lọc") + "  "
    return nhan + "; ".join(f"{r['bao_cao']} ({r['trich_dan']}) bị loại vì {_ha_chu_dau(r['nhom_ly_do'])}: "
                            f"{r['ly_do'].rstrip('.')}" for r in ds) + ".  "


def _muc_grade_da_khai(g7: dict) -> tuple:
    """(mức, lý do) GRADE nhóm tác giả đã khai ở `gate_params.G7`; mức ngoài bốn mức chuẩn hoặc thiếu lý do ⇒ ("", "")."""
    muc = _gia_tri_chot(g7.get("grade_certainty")).casefold()
    ly_do = _gia_tri_chot(g7.get("grade_rationale"))
    return (muc, ly_do) if muc in MUC_GRADE and ly_do else ("", "")


def _muc_chac_chan_tong_quan_g7(g7: dict, ten_ket_cuc: str, meta: Optional[dict] = None) -> list:
    """PRISMA 2020 mục 22: mức chắc chắn của bằng chứng cho kết cục chính — chép nguyên lời khai GRADE của nhóm tác giả
    (`_muc_grade_da_khai`); chưa khai ⇒ ô [CẦN] (máy không xếp mức).

    Biến thể gộp mạng lưới (11/12/2026, YC-06 — `meta` khai `network_meta_analysis`): độ tin cậy của kết quả mạng
    lưới chấm bằng CINeMA (Nikolakopoulou 2020, PMID 32243458) theo SÁU miền cho TỪNG so sánh, cùng bốn mức cao/trung bình/thấp/rất thấp; mức ghi ở
    `grade_certainty` là của so sánh chính, lý do nêu mọi so sánh. Nhãn GRADE năm lĩnh vực của gộp cặp đôi sai thiết kế."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    cinema = BTTK.ma_bien_the(meta) == "network_meta_analysis"
    muc, ly_do = _muc_grade_da_khai(g7)
    kc = _mot_dong(ten_ket_cuc or "kết cục chính", 120)
    if muc:
        # «độ tin cậy của chứng cứ» CÙNG dòng với mức: K18 PRISMA 2020 mục 22 đòi hai yếu tố cùng đoạn (lượt trọn vòng 5:
        # «độ tin cậy của so sánh chính» không phải cụm «độ tin cậy của chứng cứ» ⇒ mục 22 thiếu)
        dong = (f"*Kết cục chính «{kc}»:* độ tin cậy của chứng cứ cho so sánh chính: {muc} — {ly_do.rstrip('.')}.  "
                if cinema else
                f"*Kết cục chính «{kc}»:* mức chắc chắn {muc} — {ly_do.rstrip('.')}.  ")
    elif cinema:
        dong = (f"*Kết cục chính «{kc}»:* " + _o_can("độ tin cậy CINeMA do nhóm tác giả chấm cho từng so sánh theo sáu "
                                                    "miền (sai lệch trong nghiên cứu, sai lệch báo cáo, tính gián tiếp, "
                                                    "độ không chính xác, không đồng nhất, không nhất quán) kèm lý do")
                + "  ")
    else:
        dong = (f"*Kết cục chính «{kc}»:* " + _o_can("mức chắc chắn GRADE do nhóm tác giả xếp theo năm lĩnh vực (nguy cơ "
                                                    "sai lệch, không nhất quán, gián tiếp, thiếu chính xác, sai lệch "
                                                    "công bố) kèm lý do") + "  ")
    tieu_de = ("**Độ tin cậy của chứng cứ theo CINeMA (PRISMA 2020 mục 22; PRISMA-NMA 2015):**  " if cinema else
               "**Mức chắc chắn của bằng chứng theo GRADE (PRISMA 2020 mục 22):**  ")
    return [tieu_de, dong, ""]


#: 22/11/2026 (COREQ 2007, SRQR 2014): kết quả của cấu phần định tính trong đề tài HỖN HỢP — nhóm định tính ghi sau
#: khi phân tích chủ đề (thư mục `cau_phan_dinh_tinh/`: tệp kết quả + bản gỡ băng đã khử định danh). Đề tài định tính
#: thuần lấy cùng các dữ kiện từ sổ tuyển chọn, tóm tắt G6, dữ liệu đã khoá và thư mục `transcripts/` của G5.
TEP_KET_QUA_DINH_TINH_HH = "cau_phan_dinh_tinh/KET_QUA_DINH_TINH.json"
THU_MUC_BAN_GO_BANG_HH = "cau_phan_dinh_tinh/ban_go_bang"
TEP_TRICH_LOI_HH = "cau_phan_dinh_tinh/TRICH_LOI.csv"
_CO_BAN_DINH_TINH_G7 = (("central_phenomenon", "Hiện tượng trung tâm"), ("qualitative_approach", "Cách tiếp cận"),
                        ("chon_mau", "Chọn người tham gia"), ("co_mau_du_kien", "Cỡ mẫu dự kiến"),
                        ("data_collection_method", "Phương pháp thu thập"),
                        ("saturation_criterion", "Tiêu chí bão hoà"), ("phan_tich", "Phân tích dữ liệu định tính"))


def _phu_luc_de_cuong_g7(cau: str) -> str:
    """Lời khai ở G1 dẫn «Phụ lục C» của ĐỀ CƯƠNG; chép sang bài báo mà không nói rõ thì người đọc tìm một phụ lục bài
    không có (24/12/2026)."""
    return QDSK.NHAC_PHU_LUC.sub(QDSK.ghi_cua_de_cuong, cau)


def _phu_luc_phuong_phap_g7(van: str) -> str:
    """Mục Phương pháp chép lời khai G1 từ nhiều chỗ (biểu mẫu trích dữ liệu, cách đo kết cục, quy trình phỏng vấn…); mọi
    phụ lục nhắc ở đó là của ĐỀ CƯƠNG. Tổng quan phạm vi từng in «ở Phụ lục D» mà bài không có phụ lục đó."""
    dau, cuoi = van.find("\n## II. PHƯƠNG PHÁP"), van.find("\n## III. KẾT QUẢ")
    return van if not 0 <= dau < cuoi else van[:dau] + _phu_luc_de_cuong_g7(van[dau:cuoi]) + van[cuoi:]


#: (nhãn dòng của khối bắt chéo, tên mục Phương pháp nói cùng việc, mục CONSORT crossover 2019)
_DONG_BAT_CHEO_G7 = (("Cỡ mẫu của thiết kế bắt chéo", "Cỡ mẫu", "7a"),
                     ("Phân tích của thiết kế bắt chéo", "Phân tích thống kê", "12a"))


#: hai câu số người theo trình tự × giai đoạn của khối bắt chéo, và đoạn kể từng bước theo trình tự ở mục Tuyển chọn
_LUONG_BAT_CHEO_G7 = re.compile(r"^Số người (?:theo từng|không nhận can thiệp, mất theo dõi hoặc ngừng theo từng) trình tự và "
                                r"giai đoạn[^\n]*: [^\n]*\d[^\n]*\n", re.M)
_LUONG_TUNG_TRINH_TU_G7 = re.compile(r"^\*Trình tự [^*\n]+:\* Được phân bổ [^\n]*\n", re.M)


def _bo_dong_bat_cheo_lap_g7(van: str) -> str:
    """Bỏ dòng cỡ mẫu, dòng phân tích riêng của khối bắt chéo khi mục Phương pháp ngay trên đã nói đủ. 26/12/2026 (đọc
    bài `rct_bat_cheo` như phản biện): từ khi G3, SAP §4 dùng phép tính và mô hình trong người, hai dòng này kể lại
    nguyên công thức Julious và mô hình Hills–Armitage của đoạn ngay trước. «Nói đủ» = đạt mọi yếu tố K17 của mục
    7a/12a và có đủ PMID của dòng; dòng còn ô [CẦN], hay mục chưa nói đủ ⇒ giữ nguyên.

    Số người theo trình tự × giai đoạn cũng chỉ kể một lần: hai câu của khối bắt chéo (CONSORT crossover 2019 mục 13a,
    13b) thay hai đoạn liệt kê từng bước ở mục Tuyển chọn, vốn nói đúng những con số đó."""
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    het = "|".join(re.escape(n) for n, _m, _k in _DONG_BAT_CHEO_G7)
    for nhan, muc, ma in _DONG_BAT_CHEO_G7:
        dong = re.search(rf"^\*{re.escape(nhan)}:\*[^\n]*\n\n?", van, re.M)
        doan = re.search(rf"^\*\*§\d+\w* {re.escape(muc)}:\*\*(.*?)(?=^\*\*§|^\*(?:{het}):\*|\Z)", van, re.M | re.S)
        if not (dong and doan) or "[CẦN" in dong[0]:
            continue
        if (all(re.search(y.mau, doan[1], re.IGNORECASE) for y in TC._CONSORT_CROSSOVER[ma][3])
                and set(re.findall(r"\b\d{6,9}\b", dong[0])) <= set(re.findall(r"\b\d{6,9}\b", doan[1]))):
            van = van[:dong.start()] + van[dong.end():]
    hai, tung = _LUONG_BAT_CHEO_G7.findall(van), _LUONG_TUNG_TRINH_TU_G7.findall(van)
    if len(hai) == 2 and len(tung) == 2 and "[CẦN" not in "".join(hai):
        vi = van.index(tung[0])
        for d in (*hai, *tung):
            van = van.replace(d, "", 1)
        van = van[:vi] + "".join(hai) + van[vi:]
    return van


def _trich_loi_g7(tep: Path, thu_muc_ban: Path, chu_de: list) -> dict:
    """{"trich": …, "thieu_trich": [chủ đề]} hoặc {"loi_trich": lý do} — trích lời minh hoạ do NHÓM MÃ HOÁ chọn
    (`bang_chung_dinh_tinh.doc_trich_loi`: khớp nguyên văn bản gỡ băng đã khử định danh), mỗi chủ đề ít nhất một lời
    (COREQ 2007 mục 29). 24/12/2026: bản cũ tự lấy câu trả lời đầu tiên của người tham gia, rồi chỉ in lời của hai chủ đề
    phổ biến nhất — hai chủ đề còn lại không có dữ liệu nào chống đỡ."""
    import bang_chung_dinh_tinh as BCD  # noqa: PLC0415

    kq = BCD.doc_trich_loi(tep, thu_muc_ban)
    la = [cd for _l, _m, cd in kq["dong"] if cd not in {c for c, _n in chu_de}]
    loi = [*kq["loi"], *(f"chủ đề «{c}» không có trong kết quả phân tích" for c in dict.fromkeys(la))]
    if loi:
        return {"loi_trich": "; ".join(loi[:4])}
    ra = [next(x for x in kq["dong"] if x[2] == c) for c, _n in chu_de if any(x[2] == c for x in kq["dong"])]
    co = {x[2] for x in ra}
    return {"trich": ra, "thieu_trich": [c for c, _n in chu_de if c not in co]} if ra else {}


def _so_luong_dinh_tinh(out_dir: Path) -> dict:
    """{so_moi, khong_tham_gia: [(lý do, n)], so_phong_van} từ sổ tuyển chọn `SO_DO_LUONG_*.csv` của đề tài định tính
    (hộp chính đầu = được mời, hộp chính cuối = được phỏng vấn, hộp loại = không tham gia kèm lý do có số)."""
    for p_luong in sorted(Path(out_dir).glob("SO_DO_LUONG_*.csv")):
        try:
            with p_luong.open(encoding="utf-8", newline="") as f:
                dong = list(csv.DictReader(f))
        except (OSError, csv.Error):
            return {}
        chinh = [r for r in dong if r.get("loai") == "chinh" and str(r.get("n") or "").strip().isdigit()]
        if len(chinh) < 2:
            return {}
        ly: list = []
        for r in dong:
            if r.get("loai") != "loai":
                continue
            for muc in str(r.get("ly_do") or "").split(";"):
                ten, _, so = muc.partition(":")
                if ten.strip() and so.strip().isdigit():
                    ly.append((ten.strip(), int(so)))
        return {"so_moi": int(chinh[0]["n"]), "khong_tham_gia": ly, "so_phong_van": int(chinh[-1]["n"])}
    return {}


def _ket_qua_dinh_tinh_de_tai(out_dir: Path) -> dict:
    """Đề tài định tính thuần: số tuyển chọn (sổ), chủ đề và số bản gỡ băng (tóm tắt G6 hợp lệ, loại «dinh_tinh»),
    trích lời minh hoạ nhóm mã hoá đã chọn (`G6_TRICH_LOI_<mã>.csv`, khớp nguyên văn bản gỡ băng ở `transcripts/`). Thiếu
    một nguồn ⇒ phần đó vắng (bộ dựng in ô [CẦN])."""
    import bang_chung_dinh_tinh as BCD  # noqa: PLC0415

    out_dir = Path(out_dir)
    ra: dict = dict(_so_luong_dinh_tinh(out_dir))
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") else None
    dt = (tt.get("dac_thu") if isinstance(tt, dict) and tt.get("loai_dac_thu") == "dinh_tinh" else None) or {}
    chu_de = [(str(c.get("chu_de")), int(c.get("n"))) for c in dt.get("chu_de") or []
              if isinstance(c, dict) and c.get("chu_de") and isinstance(c.get("n"), int)]
    if chu_de and isinstance(dt.get("n_ban_go_bang"), int):
        ra["chu_de"], ra["tong_ban"] = sorted(chu_de, key=lambda x: -x[1]), dt["n_ban_go_bang"]
        ra["dac_diem"] = f"{dt['n_ban_go_bang']} người được phỏng vấn; đặc điểm chi tiết trình bày ở Bảng 1"
    if ra.get("chu_de"):
        ra |= _trich_loi_g7(BCD.tep_cua(out_dir, out_dir.name, "trich_loi"), out_dir / "transcripts", ra["chu_de"])
    return ra


def _ket_qua_dinh_tinh_hon_hop(out_dir: Path) -> dict:
    """Đề tài hỗn hợp: tệp kết quả của nhóm định tính (`TEP_KET_QUA_DINH_TINH_HH`) + trích lời nhóm đã chọn
    (`TEP_TRICH_LOI_HH`, khớp nguyên văn bản gỡ băng ở `THU_MUC_BAN_GO_BANG_HH`). Không có tệp ⇒ {}."""
    out_dir = Path(out_dir)
    try:
        kq = json.loads((out_dir / TEP_KET_QUA_DINH_TINH_HH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(kq, dict):
        return {}
    ra: dict = {}
    if all(isinstance(kq.get(k), int) for k in ("so_moi", "so_phong_van")):
        ra.update(so_moi=kq["so_moi"], so_phong_van=kq["so_phong_van"],
                  khong_tham_gia=[(str(k), int(v)) for k, v in (kq.get("khong_tham_gia") or {}).items()
                                  if isinstance(v, int)])
    if _gia_tri_chot(kq.get("dac_diem")):
        ra["dac_diem"] = _gia_tri_chot(kq.get("dac_diem"))
    cd = [c for c in kq.get("chu_de") or [] if isinstance(c, dict) and c.get("ten") and isinstance(c.get("so_ban"), int)]
    if cd and isinstance(kq.get("tong_ban"), int):
        cd = sorted(cd, key=lambda c: -c["so_ban"])
        ra["chu_de"], ra["tong_ban"] = [(str(c["ten"]), c["so_ban"]) for c in cd], kq["tong_ban"]
        # GRAMMS 2008 mục 6: nhóm kết quả định lượng của người kể chủ đề (khoá `nhom`) — đủ cho MỌI chủ đề mới dùng
        if all(_gia_tri_chot(c.get("nhom")) for c in cd):
            theo_nhom: dict = {}
            for c in cd:
                theo_nhom.setdefault(_gia_tri_chot(c["nhom"]), []).append((str(c["ten"]), c["so_ban"]))
            ra["theo_nhom"] = theo_nhom
        ra |= _trich_loi_g7(out_dir / TEP_TRICH_LOI_HH, out_dir / THU_MUC_BAN_GO_BANG_HH, ra["chu_de"])
    ra["bang_tich_hop"] = [x for x in kq.get("bang_tich_hop") or [] if isinstance(x, dict)]
    return ra


def _gia_tri_g6(x: Any) -> tuple[set[int], set[float]]:
    """Mọi số đếm và mọi trị số trong tóm tắt G6; nhóm có n và số biến cố thì nhận thêm phần bù (người KHÔNG đạt), tỷ lệ
    0–1 nhận thêm dạng phần trăm — hai phép đổi người viết hay dùng khi trình bày cùng một kết quả."""
    dem: set[int] = set()
    tri: set[float] = set()
    if isinstance(x, dict):
        n, e = x.get("n"), x.get("events")
        if isinstance(n, int) and isinstance(e, int) and 0 <= e <= n and n:
            dem.add(n - e)
            tri |= {100 * e / n, 100 * (n - e) / n}
        con = list(x.values())
    elif isinstance(x, (list, tuple)):
        con = list(x)
    else:
        con = []
        if isinstance(x, int) and not isinstance(x, bool):
            dem.add(abs(x))
        elif isinstance(x, float) and math.isfinite(x):
            tri |= {abs(x), *([100 * abs(x)] if abs(x) <= 1 else [])}
    for c in con:
        d, t = _gia_tri_g6(c)
        dem |= d
        tri |= t
    return dem, tri


_SO_MOC_THOI_GIAN = re.compile(r"\b(?:tháng|tuần|ngày|năm|giờ|mục tiêu)(?: thứ)? \d+|\b\d+ (?:tháng|tuần|ngày|năm|giờ)\b|"
                               r"\bKTC \d+%|\d+/\d+ mmHg", re.IGNORECASE)


def so_ngoai_g6(out_dir: Path, chu: str) -> list[str]:
    """Các số trong ô «kết quả định lượng» của bảng tích hợp KHÔNG khớp kết quả G6 nào ở đúng số chữ số lẻ đã viết. Ô do
    nhóm tích hợp viết tay nên phải đối chiếu lại; mốc thời gian, mức tin cậy và ngưỡng huyết áp không phải kết quả."""
    dem, tri = _gia_tri_g6([_doc_json_g7(p) for p in sorted(Path(out_dir).glob("G6_*analysis_summary.json"))])
    van, sai = _SO_MOC_THOI_GIAN.sub(" ", chu or ""), []
    for m in re.finditer(r"\d{1,3}(?:\.\d{3})+(?![\d,])|\d+(?:,\d+)?", van):
        s = m[0]
        le = len(s.split(",")[1]) if "," in s else 0
        v = float(s.replace(".", "").replace(",", "."))
        pt = van[m.end():m.end() + 1] == "%"
        if not le and not pt:
            if int(v) not in dem:
                sai.append(s)
        elif not any(abs(t - v) <= 0.5 * 10 ** -le + 1e-9 for t in tri | {float(d) for d in dem}):
            sai.append(s)
    return sai


def bang_tich_hop_g7(out_dir: Path, meta: dict, kq: dict) -> list[str]:
    """Bảng tích hợp (joint display) đã hứa ở SAP §17 và khung bảng của đề cương: mỗi nội dung G1 khai
    (`hon_hop.chu_de_tich_hop`) một dòng. Nhóm tích hợp ghi ô định lượng, tên chủ đề và nhận định vào khoá
    `bang_tich_hop` của tệp kết quả định tính ([{noi_dung, dinh_luong, chu_de: [tên], nhan_dinh}]); máy đếm số bản gỡ băng
    của chủ đề và đối chiếu số ở ô định lượng với G6. Thiếu hoặc không khớp ⇒ ô [CẦN], không dựng thay.
    24/12/2026: bài hỗn hợp nói «trình bày bằng bảng tích hợp» ở Phương pháp mà cả bài không có bảng nào."""
    khoa = lambda t: re.sub(r"\s+", " ", str(t or "")).strip().rstrip(".").casefold()  # noqa: E731
    da_ghi = {khoa(x.get("noi_dung")): x for x in kq.get("bang_tich_hop") or []}
    ban = dict(kq.get("chu_de") or [])
    o = lambda t: re.sub(r"\s*\n\s*", " ", str(t)).replace("|", "/").strip()  # noqa: E731
    dong = []
    for r in HH.chu_de_tich_hop(meta):
        x = da_ghi.get(khoa(r["chu_de"])) or {}
        dl = _gia_tri_chot(x.get("dinh_luong"))
        lech = so_ngoai_g6(out_dir, dl) if dl else []
        o_dl = dl.rstrip(".") if dl and not lech else _o_can(
            f"đối chiếu lại số {', '.join(lech)}: không có trong kết quả G6" if lech else
            "kết quả định lượng của nội dung này: " + (_ha_dau(r["dinh_luong"]) or "theo SAP §17"))
        cd = [c for c in x.get("chu_de") or [] if c in ban]
        o_dt = "; ".join(f"«{c}» ({ban[c]}/{kq.get('tong_ban')} bản gỡ băng)" for c in cd) if cd and \
            len(cd) == len(x["chu_de"]) else _o_can("chủ đề định tính ứng với nội dung này: "
                                                    + (_ha_dau(r["dinh_tinh"]) or "theo SAP §17"))
        nd = _gia_tri_chot(x.get("nhan_dinh"))
        o_nd = nd.rstrip(".") if any(khoa(nd).startswith(t) for t in HH.NHAN_DINH_TICH_HOP) else _o_can(
            "nhận định hội tụ, bổ sung hoặc bất đồng, kèm lý do")
        dong.append(f"| {o(r['chu_de'])} | {o(o_dl)} | {o(o_dt)} | {o(o_nd)} |")
    return ["**Tích hợp kết quả định lượng và định tính:**  ", "",
            "*Bảng tích hợp kết quả định lượng và định tính*", "",
            "| Nội dung tích hợp | Kết quả định lượng | Kết quả định tính | Nhận định tích hợp |", "|---|---|---|---|",
            *dong, ""]


def _tuyen_chon_dinh_tinh_da_che_g7(out_dir: Path, kq: dict) -> str:
    """Câu «người được mời và người không tham gia» khi quy tắc ô nhỏ của SAP phải gộp hoặc che (23/12/2026); không phải ⇒ "".
    Đề tài định tính thuần: đọc hộp đầu, hộp loại, hộp cuối của sổ ĐÃ che (`doc_so_do_luong_g7`) để khớp §1; đề tài hỗn hợp:
    số của tệp kết quả định tính, che bằng cùng phép."""
    out_dir = Path(out_dir)
    qt = mat_na_g7(out_dir, out_dir.name)["quy_tac"]
    if qt["trang_thai"] != CON.CO:
        return ""
    so = (doc_so_do_luong_g7(out_dir, out_dir.name) or {}).get("nhanh") or {}
    ds = so.get("") or []
    if not (len(so) == 1 and len(ds) >= 3 and _so_luong_dinh_tinh(out_dir)):
        ly = [{"ly_do": t, "n": n} for t, n in kq["khong_tham_gia"]]
        goc = {"": [{"buoc": "Được mời", "n": kq["so_moi"], "loai": "chinh", "ly_do": []},
                    {"buoc": "Không tham gia", "n": sum(d["n"] for d in ly), "loai": "loai", "ly_do": ly},
                    {"buoc": "Được phỏng vấn", "n": kq["so_phong_van"], "loai": "chinh", "ly_do": []}]}
        mn = CON.che_luong(goc, qt["nguong"])
        ds = CON.luong_viet_van(mn["nhanh"])[""] if mn["nhat_ky"] else []
    if not ds or not any(isinstance(x["n"], CON.SoChe) or x["n"] is None or x.get("ly_do") == CON.LY_DO_KHAC
                         for b in ds for x in (b, *(b.get("ly_do") or []))):
        return ""
    chinh, loai = [b for b in ds if b["loai"] == "chinh"], [b for b in ds if b["loai"] == "loai"]
    return (f"*Người được mời và người không tham gia:* {n_viet(chinh[0]['n'])} người được mời; "
            + "; ".join(f"{n_viet(b['n'])} người không tham gia{_ly_do_hop_g7(b)}" for b in loai)
            + f"; {n_viet(chinh[-1]['n'])} người được phỏng vấn.  ")


def _tom_tat_hon_hop_g7(meta: dict, kq: dict, da_che: bool) -> str:
    """Dòng Tóm tắt của cấu phần định tính (24/12/2026: Tóm tắt bài hỗn hợp chỉ kể thử nghiệm, người đọc không biết bài có
    phỏng vấn). Số người chỉ in khi câu Kết quả cũng in (không bị quy tắc ô nhỏ che)."""
    tn = kq.get("theo_nhom") or {}
    than = "; ".join(f"{_ha_chu_dau(nh)} nêu " + _noi_va([f"«{c}»" for c, _n in ds]) for nh, ds in tn.items()) or (
        "chủ đề chính: " + _noi_va([f"«{c}»" for c, _n in kq["chu_de"]]) if kq.get("chu_de") else
        _o_can("một câu kết quả của cấu phần định tính"))
    so = f"{kq['so_phong_van']} người được phỏng vấn; " if "so_phong_van" in kq and not da_che else ""
    ten = HH.THIET_KE.get(str(HH.khoi(meta).get("thiet_ke") or ""), ("",))[0].split(" (")[0]
    return (f"**Cấu phần định tính:** Thiết kế hỗn hợp{' ' + ten if ten else ''}, báo cáo theo GRAMMS và COREQ; {so}"
            f"{than}.  ")


def khoi_dinh_tinh_g7(out_dir: Path, meta: dict, nguon: dict) -> dict:
    """COREQ 2007 và SRQR 2014 cho bản thảo đề tài định tính và cấu phần định tính của đề tài hỗn hợp (22/11/2026):
    `gioi_thieu` — câu hỏi nghiên cứu (G1); `phuong_phap_3` — quy trình định tính chủ nhiệm đã chốt (`nguon`: G1 hoặc
    `mixed_methods.cau_phan_dinh_tinh`, khoá ở `hon_hop.KHOA_QUY_TRINH_DINH_TINH`); `ket_qua` — người được mời, người
    không tham gia kèm lý do, đặc điểm người tham gia, chủ đề và trích lời minh hoạ nguyên văn từ bản gỡ băng đã khử định
    danh. Đề tài hỗn hợp thêm GRAMMS 2008: `ban_luan_han_che` — hạn chế do kết hợp (mục 5, `tich_hop.han_che` chủ
    nhiệm khai ở G1); `ban_luan_ap_dung` — hiểu biết thu được nhờ tích hợp (mục 6), dựng từ chủ đề định tính theo nhóm
    kết quả định lượng trong tệp kết quả. Mọi dòng chép dữ kiện có thật; vắng ⇒ ô [CẦN] nói rõ thiếu gì (luật liêm
    chính, không dựng)."""
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}
    ra: dict = {"tom_tat": [], "gioi_thieu": [], "phuong_phap_3": [], "ket_qua": [], "ban_luan_han_che": [],
                "ban_luan_ap_dung": []}
    cau_hoi = _gia_tri_chot(g1.get("research_question"))
    ra["gioi_thieu"].append(f"*Câu hỏi nghiên cứu:* {cau_hoi}  " if cau_hoi.endswith("?") else
                            _dong_khai("Câu hỏi nghiên cứu", cau_hoi, "câu hỏi nghiên cứu đã chốt ở G1"))
    # 24/12/2026: đề tài định tính thuần đã có tiêu đề «Quy trình nghiên cứu định tính» ngay phía trên
    pp = ["**Quy trình thu thập và phân tích dữ liệu định tính:**  "] if HH.khoi(meta) else []
    pp += [_dong_khai(nhan, _gia_tri_chot(nguon.get(k)), nhan.lower()) for k, nhan in _CO_BAN_DINH_TINH_G7
           if _gia_tri_chot(nguon.get(k))]
    pp += [_dong_khai(nhan, _gia_tri_chot(nguon.get(k)), viec) for k, nhan, viec, _c in HH.KHOA_QUY_TRINH_DINH_TINH]
    ra["phuong_phap_3"] += pp + [""]
    kq = _ket_qua_dinh_tinh_hon_hop(out_dir) if HH.khoi(meta) else _ket_qua_dinh_tinh_de_tai(out_dir)
    dong = ["**Người tham gia, chủ đề và trích lời minh hoạ (định tính):**  "]
    che = _tuyen_chon_dinh_tinh_da_che_g7(out_dir, kq) if "so_moi" in kq else ""
    if che:
        dong.append(che)
    elif "so_moi" in kq:
        ly = kq["khong_tham_gia"]
        k = sum(n for _l, n in ly)
        dong.append(f"*Người được mời và người không tham gia:* {kq['so_moi']} người được mời; {k} người từ chối hoặc "
                    "không tham gia, lý do: " + (_noi_va([f"{_ha_chu_dau(ld)} ({n})" for ld, n in ly]) if ly else
                                                "không có") + f"; {kq['so_phong_van']} người được phỏng vấn.  ")
    else:
        dong.append("*Người được mời và người không tham gia:* " + _o_can("số người được mời, số người từ chối hoặc "
                                                                          "không tham gia kèm lý do (sổ tuyển chọn)")
                    + "  ")
    dong.append(f"*Đặc điểm người tham gia:* {kq['dac_diem']}.  " if kq.get("dac_diem") else
                "*Đặc điểm người tham gia:* " + _o_can("số người được phỏng vấn và đặc điểm chính") + "  ")
    if kq.get("chu_de"):
        dong.append("*Chủ đề chính:* " + "; ".join(f"«{c}» ({n}/{kq['tong_ban']} bản gỡ băng)" for c, n in kq["chu_de"])
                    + ".  ")
    else:
        dong.append("*Chủ đề chính:* " + _o_can("các chủ đề rút ra từ phân tích và số bản gỡ băng có chủ đề") + "  ")
    # 24/12/2026: diễn giải nội dung chủ đề là việc của nhóm phân tích — máy chép lời khai, chủ đề nào chưa có thì in ô
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    mo_ta = g7.get("theme_descriptions") if isinstance(g7.get("theme_descriptions"), dict) else {}
    if kq.get("chu_de"):
        dong += ["*Nội dung từng chủ đề:*  "] + [
            f"- «{c}»: " + (_gia_tri_chot(mo_ta.get(c)).rstrip(".") + "." if _gia_tri_chot(mo_ta.get(c)) else
                            _o_can(f"hai đến bốn câu diễn giải chủ đề «{c}»: người tham gia nói gì, vì sao, ai nói khác "
                                   "(gate_params.G7.theme_descriptions)")) + "  " for c, _n in kq["chu_de"]] + [""]
    if kq.get("trich"):
        dong.append("*Trích lời minh hoạ (mã người tham gia):* " + "; ".join(
            f"«{loi.rstrip('.')}» ({ma}, chủ đề «{c}»)" for loi, ma, c in kq["trich"]) + "."
            + (" " + _o_can("trích lời nguyên văn cho chủ đề " + ", ".join(f"«{c}»" for c in kq["thieu_trich"]))
               if kq.get("thieu_trich") else "") + "  ")
    else:
        dong.append("*Trích lời minh hoạ (mã người tham gia):* " + _o_can(
            "trích lời nguyên văn từ bản gỡ băng đã khử định danh cho các chủ đề chính, do nhóm mã hoá chọn (tệp "
            + (TEP_TRICH_LOI_HH if HH.khoi(meta) else "G6_TRICH_LOI, khuôn: `bang_chung_dinh_tinh.py mau`") + ")"
            + (f": {kq['loi_trich']}" if kq.get("loi_trich") else "")) + "  ")
    # 06/12/2026 (COREQ 2007 mục 32): chủ đề phụ/trường hợp khác biệt là NHẬN ĐỊNH của nhóm phân tích — chép lời khai
    # `gate_params.G7.minor_themes_diverse_cases`; máy không tự xếp chủ đề ít gặp thành «phụ»
    dong.append(_dong_khai("Chủ đề phụ và trường hợp khác biệt", _gia_tri_chot(g7.get("minor_themes_diverse_cases"))
                           .rstrip("."), "chủ đề phụ hoặc trường hợp khác biệt nhóm phân tích ghi nhận (kèm số bản gỡ "
                           "băng), hoặc nêu không có"))
    # 24/12/2026 (COREQ 2007 mục 22): Phương pháp nêu tiêu chí dừng, Kết quả phải nói đạt ở đâu
    dong.append(_dong_khai("Bão hoà dữ liệu trong thực tế", _gia_tri_chot(g7.get("saturation_result")).rstrip("."),
                           "bão hoà đạt ở cuộc phỏng vấn thứ mấy theo tiêu chí đã chốt, hoặc nêu chưa đạt"))
    ra["ket_qua"] += dong + [""]
    if HH.khoi(meta):
        ra["ket_qua"] += bang_tich_hop_g7(out_dir, meta, kq)
        ra["tom_tat"] += [_tom_tat_hon_hop_g7(meta, kq, bool(che)), ""]
        # 22/11/2026 (GRAMMS 2008 mục 5, 6). Nhãn KHÔNG mang từ khoá của mục: ô [CẦN] cùng mệnh đề ⇒ K18 báo thiếu
        hc = _gia_tri_chot(HH.tich_hop(meta).get("han_che"))
        ra["ban_luan_han_che"].append(f"{CTB.hoa_dau(hc)}.  " if hc else "*Ảnh hưởng qua lại giữa hai cấu phần:* "
                                      + _o_can("hạn chế của một cấu phần phát sinh do có mặt cấu phần kia (chủ nhiệm "
                                               "khai ở gate_params.G1.mixed_methods.tich_hop.han_che)") + "  ")
        tn = kq.get("theo_nhom") or {}
        ra["ban_luan_ap_dung"].append(
            "Tích hợp kết quả hai cấu phần giúp giải thích kết quả định lượng theo nhóm: " + "; ".join(
                f"{_ha_chu_dau(nh)} nêu " + _noi_va([f"«{c}» ({n}/{kq['tong_ban']} bản gỡ băng)" for c, n in ds])
                for nh, ds in tn.items()) + ".  " if tn else
            "*Đối chiếu kết quả hai cấu phần:* " + _o_can("hiểu biết thu được nhờ tích hợp — chủ đề định tính theo "
                                                          "nhóm kết quả định lượng của người được phỏng vấn (khoá "
                                                          "`nhom` của từng chủ đề trong tệp kết quả định tính)") + "  ")
    return ra


def _hop_luong_bat_cheo_g7(hop: list) -> Optional[dict]:
    """Các hộp của MỘT nhánh sổ sàng lọc theo mẫu bắt chéo (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["crossover"]`) — nhận
    theo vị trí trong chuỗi: hộp chính = phân bổ, nhận ở giai đoạn 1, nhận ở giai đoạn 2, phân tích; hộp loại = không
    nhận ở giai đoạn 1, mất/ngừng trong giai đoạn 1 (kể cả rửa thải), mất/ngừng trong giai đoạn 2. Sổ không theo mẫu đó
    (sổ song song: không có hộp theo giai đoạn) ⇒ None."""
    chinh = [b for b in hop if b["loai"] == "chinh"]
    loai = [b for b in hop if b["loai"] == "loai"]
    if len(chinh) != 4 or len(loai) != 3:
        return None
    if "giai đoạn 1" not in chinh[1]["buoc"].casefold() or "giai đoạn 2" not in chinh[2]["buoc"].casefold():
        return None
    return {"phan_bo": chinh[0], "nhan_1": chinh[1], "nhan_2": chinh[2], "phan_tich": chinh[3],
            "khong_nhan_1": loai[0], "mat_1": loai[1], "mat_2": loai[2]}


def _viet_hoa_dau_g7(t: str) -> str:
    return CTB.hoa_dau(t)


def _so_nguoi_hop_g7(b: dict) -> str:
    return f"{b['n']} người" if b["n"] else "không có người nào"


def _ly_do_hop_g7(b: dict) -> str:
    """« (lý do: mất liên lạc 1 và rút đồng ý 1)» — lý do có số của một hộp loại (bỏ lý do 0); không có ⇒ ""."""
    ly = [_ha_chu_dau(d["ly_do"]) + ("" if d["n"] is None else f" {d['n']}") for d in b.get("ly_do") or []
          if d["n"] is None or d["n"] > 0]
    return f" (lý do: {_noi_va(ly)})" if ly and b["n"] else ""


_KHONG_NHAN = re.compile(r"\s*không nhận\b", re.IGNORECASE)


def cau_tuan_thu_mau_so_g7(luong: Optional[dict]) -> str:
    """Vế cuối của câu mẫu số thử nghiệm bậc thang và bắt chéo. 24/12/2026 (đọc bài bậc thang): bài viết «không lọc theo
    tuân thủ» trong khi sơ đồ luồng cùng mục trừ 41 người không nhận điều kiện được phân bổ khỏi tập phân tích. Sổ có
    người như vậy ⇒ nêu họ không ở trong phân tích; sổ không có hoặc chưa có ⇒ giữ câu cũ."""
    hop = [b for ds in ((luong or {}).get("nhanh") or {}).values() for b in ds
           if b["loai"] == "loai" and _KHONG_NHAN.match(str(b["buoc"])) and b["n"]]
    if not hop:
        return ", không lọc theo tuân thủ"
    ten = {_ha_chu_dau(str(b["buoc"]).strip()) for b in hop}
    ten_chung = ten.pop() if len(ten) == 1 else "không nhận can thiệp theo phân bổ"
    if all(type(b["n"]) is int for b in hop):
        return f"; {n_viet(sum(b['n'] for b in hop))} người {ten_chung} không có trong phân tích này"
    return f"; những người {ten_chung} không có trong phân tích này"


def _khoi_bat_cheo_g7(out_dir: Path, study: str, meta: dict, g1: dict, redcap_vars: Optional[list]) -> dict:
    """Thử nghiệm ngẫu nhiên bắt chéo — phần mở rộng CONSORT crossover 2019 (Dwan 2019, PMID 31366597). 05/12/2026
    (chip «K18 bản thảo áp chuẩn của biến thể»): kịch bản rct_bat_cheo thiếu 1b, 3a, 5, 7a, 12a, 13a, 13b, 15, 16, 17a
    — bản thảo chỉ có khuôn RCT song song (số theo NHÓM, không theo trình tự và giai đoạn). Chép dữ kiện đã chốt: khối
    biến thể G1 (`bien_the_thiet_ke`: trình tự, giai đoạn, rửa thải, mang sang, mô hình, cỡ mẫu), cách làm mù G1, sổ
    sàng lọc theo mẫu bắt chéo và tóm tắt G6 hợp lệ (`bat_cheo_theo_giai_doan`, hệ số của biến trình tự trong mô hình
    chính). Dữ kiện vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu). Không phải bắt chéo ⇒ mọi khoá rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("tom_tat", "phuong_phap_3", "phuong_phap", "ket_qua")}
    bt = BTTK.khoi(meta)
    if str(bt.get("ma") or "") != "crossover":
        return ra
    c = lambda k: _gia_tri_chot(bt.get(k))  # noqa: E731
    cm = bt.get("co_mau") if isinstance(bt.get("co_mau"), dict) else {}
    lam_mu = _gia_tri_chot(g1.get("blinding"))
    trinh_tu = (f"mỗi người tham gia nhận lần lượt cả hai can thiệp, mỗi can thiệp trong một giai đoạn, theo trình tự "
                f"được phân bổ ngẫu nhiên — {_ha_dau(c('trinh_tu'))}") if c("trinh_tu") else ""
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else {}
    nhan = nhan_nhom_bang1(tt, redcap_vars)
    # 26/12/2026: sơ đồ luồng gọi «can thiệp trước», bảng gọi «Tối trước (tối → sáng)» mà bài không nói là một
    hai_ten = (f"; trình tự can thiệp trước là {_ha_chu_dau(nhan['1'])}, trình tự chứng trước là {_ha_chu_dau(nhan['0'])}"
               if trinh_tu and nhan.get("0") and nhan.get("1") else "")
    gd = "; ".join(_ha_dau(x) for x in (c("giai_doan"), c("rua_thai")) if x)
    ra["phuong_phap_3"] += [
        "Báo cáo theo phần mở rộng CONSORT cho thử nghiệm bắt chéo (CONSORT crossover 2019; Dwan 2019, PMID 31366597) "
        "— bảng kiểm ở Phụ lục.  ", "",
        _dong_khai("Trình tự can thiệp", trinh_tu + hai_ten, "các trình tự can thiệp và tỷ lệ phân bổ người tham gia "
                                                             "vào trình tự (khối biến thể G1)"), "",
        _dong_khai("Giai đoạn và rửa thải", gd, "số và độ dài giai đoạn, thời gian rửa thải (khối biến thể G1)"), "",
        _dong_khai("Hiệu ứng mang sang", _ha_dau(c("mang_sang")), "cách xem xét hiệu ứng mang sang (khối biến thể "
                                                                  "G1)"), ""]
    # không hạ chữ đầu: phương pháp cỡ mẫu thường mở đầu bằng tên tác giả («Julious 2004 — …»)
    co_mau = "; ".join(x for x in (_gia_tri_chot(cm.get("phuong_phap")), _gia_tri_chot(cm.get("ket_qua"))) if x)
    if co_mau and _gia_tri_chot(cm.get("nguon")):
        co_mau += f"; nguồn tham số: {_gia_tri_chot(cm.get('nguon'))}"
    # câu đầu của mô hình (phần sau là kế hoạch báo cáo của đề cương — bản thảo báo cáo thật ở chương Kết quả)
    mo_hinh = re.split(r"(?<=[^\d\s])\.\s+", c("mo_hinh"), maxsplit=1)[0] if c("mo_hinh") else ""
    ra["phuong_phap"] += [
        _dong_khai("Cỡ mẫu của thiết kế bắt chéo", co_mau, "cách tính cỡ mẫu có tính biến thiên trong người (khối "
                                                           "biến thể G1)"), "",
        _dong_khai("Phân tích của thiết kế bắt chéo", _ha_dau(mo_hinh), "mô hình phân tích dựa trên so sánh trong "
                                                                        "người, có tính hiệu ứng giai đoạn"), ""]
    # ── tóm tắt (mục 1b — Bảng 2 của Dwan 2019) và kết quả (13a, 13b, 15, 16, 17a)
    k = doc_so_do_luong_g7(out_dir, study)
    nhanh = {t: _hop_luong_bat_cheo_g7(v) for t, v in ((k or {}).get("nhanh") or {}).items() if t}
    goc = next((b for b in reversed(((k or {}).get("nhanh") or {}).get("", [])) if b["loai"] == "chinh"), None)
    luong = goc is not None and len(nhanh) == 2 and all(nhanh.values())
    ten = lambda t: f"trình tự {_ha_chu_dau(t)}"  # noqa: E731
    ra["tom_tat"] += [_dong_khai("Crossover design", "; ".join(x for x in (
        f"thử nghiệm ngẫu nhiên bắt chéo — {_ha_dau(c('giai_doan'))}" if c("giai_doan") else "", trinh_tu,
        f"làm mù: {_ha_dau(lam_mu)}" if lam_mu else "") if x) if trinh_tu and c("giai_doan") and lam_mu else "",
        "thiết kế bắt chéo, số giai đoạn, can thiệp cho mọi người tham gia, cách phân bổ vào trình tự và làm mù")
                      .replace("*Crossover design:*", "**Crossover design:**"), ""]
    if luong:
        ra["tom_tat"] += [
            f"**Numbers randomised and analysed:** {goc['n']} người được phân bổ ngẫu nhiên ("
            + ", ".join(f"{v['phan_bo']['n']} người vào {ten(t)}" for t, v in nhanh.items()) + f"); "
            f"{sum(v['phan_tich']['n'] for v in nhanh.values())} người được phân tích ("
            + ", ".join(f"{v['phan_tich']['n']} người ở {ten(t)}" for t, v in nhanh.items()) + ").  ", ""]
    else:
        ra["tom_tat"] += ["**Numbers randomised and analysed:** " + _o_can(
            "số người được phân bổ ngẫu nhiên vào từng trình tự và số được phân tích (sổ sàng lọc theo mẫu bắt chéo, "
            "đủ số và khớp số học)") + "  ", ""]
    ra["ket_qua"] += ["**Thử nghiệm bắt chéo (CONSORT crossover 2019):**  "]
    if luong:
        ra["ket_qua"] += [
            "Số người theo từng trình tự và giai đoạn: " + "; ".join(
                f"{ten(t)} — {v['phan_bo']['n']} người được phân bổ, {v['nhan_1']['n']} người nhận can thiệp theo "
                f"phân bổ ở giai đoạn 1, {v['nhan_2']['n']} người nhận can thiệp theo phân bổ ở giai đoạn 2, "
                f"{v['phan_tich']['n']} người được phân tích kết cục chính" for t, v in nhanh.items()) + ".  ",
            "Số người không nhận can thiệp, mất theo dõi hoặc ngừng theo từng trình tự và giai đoạn, kèm lý do: "
            + " ".join(
                f"{_viet_hoa_dau_g7(ten(t))} — giai đoạn 1: {_so_nguoi_hop_g7(v['khong_nhan_1'])} không nhận can thiệp "
                f"theo phân bổ{_ly_do_hop_g7(v['khong_nhan_1'])}, {_so_nguoi_hop_g7(v['mat_1'])} mất theo dõi hoặc "
                f"ngừng trong giai đoạn 1 hoặc thời gian rửa thải{_ly_do_hop_g7(v['mat_1'])}; giai đoạn 2: "
                f"{_so_nguoi_hop_g7(v['mat_2'])} mất theo dõi hoặc ngừng{_ly_do_hop_g7(v['mat_2'])}."
                for t, v in nhanh.items()) + "  "]
    else:
        ra["ket_qua"] += [_dong_khai("Số người theo từng trình tự và giai đoạn", "", "số được phân bổ, nhận can thiệp ở "
                                     "từng giai đoạn, mất theo dõi kèm lý do và được phân tích — sổ sàng lọc theo mẫu "
                                     "bắt chéo (`ve_bieu_do.py mau-so-do-luong --bien-the crossover`), đủ số và khớp "
                                     "số học")]
    # 26/12/2026: câu cũ trỏ tới «Bảng 2b», số mà bản gửi tạp chí đánh lại nên bài trỏ tới bảng không có
    ra["ket_qua"] += ["Đặc điểm nền nhân khẩu và lâm sàng theo trình tự ở Bảng 1 là giá trị đo trước giai đoạn 1.  "]
    bc = tt.get("bat_cheo_theo_giai_doan") if isinstance(tt.get("bat_cheo_theo_giai_doan"), dict) else {}
    dac_ta = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    nhom = str(dac_ta.get("group") or "")
    mv = tt.get("multivariate") if isinstance(tt.get("multivariate"), dict) else {}
    hs = next((r for r in mv.get("results") or [] if isinstance(r, dict) and r.get("variable") == nhom), None)
    ten_ma = lambda g: nhan.get(g) or f"`{g}`"  # noqa: E731 — có tên thì không kèm mã: bản sạch đổi mã thành tên lần nữa
    N = NHAN_DOI_CHIEU_G6
    if hs and isinstance(mv.get("n"), int) and isinstance(hs.get("CI_95"), list) and len(hs["CI_95"]) == 2:
        theo = bc.get("trinh_tu") if isinstance(bc.get("trinh_tu"), dict) else {}
        ra["ket_qua"] += [hien_so_g6(
            f"Mẫu số của từng phân tích: phân tích chính gồm {_so_g6(mv['n'])} người"
            + (" (" + ", ".join(f"{_so_g6(v.get('n'))} người ở trình tự {_ha_chu_dau(ten_ma(g))}"
                                for g, v in theo.items()) + ")"
               if theo else "")
            + (f", theo trình tự đã phân bổ ban đầu (biến `{nhom}`){cau_tuan_thu_mau_so_g7(k)}"
               if not dac_ta.get("loc") else f", lọc theo `{_mot_dong(dac_ta.get('loc'))}`")
            + f". {N}  "),
            hien_so_g6(f"Ước lượng hiệu can thiệp từ so sánh trong người — hệ số của `{nhom}` trong mô hình chính "
                       f"theo SAP (G6): β = {_so_g6(hs.get('beta'))} (KTC 95% {_so_g6(hs['CI_95'][0])} đến "
                       f"{_so_g6(hs['CI_95'][1])}), n = {_so_g6(mv['n'])}. {N}  ")]
    else:
        ra["ket_qua"] += [_dong_khai("Ước lượng từ so sánh trong người", "", "hệ số của biến trình tự trong mô hình "
                                     "chính kèm KTC 95% và số người phân tích (tóm tắt G6 hợp lệ)")]
    theo = bc.get("trinh_tu") if isinstance(bc.get("trinh_tu"), dict) else {}
    cot = bc.get("cot_giai_doan") if isinstance(bc.get("cot_giai_doan"), list) else []
    if theo and len(cot) == 2:
        def _o(x: Any) -> str:
            x = x if isinstance(x, dict) else {}
            return f"n = {_so_g6(x.get('n'))}; {_so_g6(x.get('mean'))} (SD {_so_g6(x.get('sd'))})"
        ra["ket_qua"] += [
            "", f"*Bảng 2b. Kết cục chính theo trình tự × giai đoạn — kết quả của từng can thiệp ở từng giai đoạn "
                f"(G6; n = {_so_g6(bc.get('n'))}; trung bình (SD) của `{cot[0]}` và `{cot[1]}`)* {N}  ", "",
            "| Trình tự | Giai đoạn 1 | Giai đoạn 2 |", "|---|---|---|",
            *hien_so_g6([f"| {ten_ma(g)} | {_o(v.get('giai_doan_1'))} | {_o(v.get('giai_doan_2'))} |"
                         for g, v in theo.items()]), ""]
    else:
        ra["ket_qua"] += [_dong_khai("Kết cục chính theo trình tự × giai đoạn", "", "trung bình (SD) kết cục chính "
                                     "của từng trình tự ở từng giai đoạn (tóm tắt G6 `bat_cheo_theo_giai_doan`)")]
    return ra



def _hop_luong_n1_g7(hop: list) -> Optional[dict]:
    """Các hộp của sổ sàng lọc theo mẫu loạt N-of-1 (`ve_bieu_do.MAU_SO_DO_LUONG_BIEN_THE["n_of_1"]`) — nhận theo VỊ
    TRÍ trong trục: hộp chính = đánh giá, ghi danh, bắt đầu chu kỳ đầu tiên, hoàn thành chu kỳ đầu tiên, hoàn thành mọi
    chu kỳ, phân tích; hộp loại = loại trừ, không bắt đầu, ngừng trong chu kỳ đầu tiên, ngừng ở các chu kỳ sau, loại khỏi
    phân tích. Sổ không theo mẫu đó ⇒ None (chương Kết quả giữ ô [CẦN])."""
    chinh = [b for b in hop if b["loai"] == "chinh"]
    loai = [b for b in hop if b["loai"] == "loai"]
    if len(chinh) != 6 or len(loai) != 5:
        return None
    if not ("chu kỳ đầu tiên" in chinh[2]["buoc"].casefold() and "chu kỳ đầu tiên" in loai[2]["buoc"].casefold()
            and "chu kỳ sau" in loai[3]["buoc"].casefold()):
        return None
    return {"ghi_danh": chinh[1], "bat_dau": chinh[2], "xong_ck1": chinh[3], "xong_het": chinh[4],
            "phan_tich": chinh[5], "ngung_1": loai[2], "ngung_sau": loai[3], "loai_pt": loai[4]}


def _quan_the_loc_n1_g7(out_dir: Path, redcap_vars: Optional[list]) -> list:
    """Quần thể lọc của các phân tích độ nhạy SAP dạng «<biến> == 1» (vd tuân thủ đề cương ở mọi giai đoạn) — số người
    của lượt đó (chỉ mục chạy trọn SAP) cạnh nhãn biến của từ điển G5. Chép, không suy: thiếu chỉ mục/đặc tả ⇒ []."""
    ct = _doc_json_g7(Path(out_dir) / TEP_SAP_KET_QUA_G6)
    dt = _doc_json_g7(Path(out_dir) / str((ct.get("dac_ta") or {}).get("tep") or "G6_DAC_TA_SAP.json"))
    loc_theo_id = {str(a.get("id")): str((a.get("tham_so") or {}).get("loc") or "")
                   for a in dt.get("phan_tich") or [] if isinstance(a, dict)}
    ra = []
    for a in ct.get("phan_tich") or []:
        if not (isinstance(a, dict) and a.get("vai") == "do_nhay" and a.get("trang_thai") == "DA_CHAY"):
            continue
        m = re.fullmatch(r"\s*(\w+)\s*==\s*1\s*", loc_theo_id.get(str(a.get("id")), ""))
        n = (a.get("uoc_luong") or {}).get("n_total") if isinstance(a.get("uoc_luong"), dict) else None
        if m and isinstance(n, int) and not isinstance(n, bool):
            nhan = _nhan_bien_g7(redcap_vars, m.group(1))
            ra.append((a["id"], m.group(1), nhan, n))
    return ra


def _khoi_n_cua_1_g7(out_dir: Path, study: str, meta: dict, g1: dict, redcap_vars: Optional[list]) -> dict:
    """Loạt thử nghiệm N-of-1 — CENT 2015 (Vohra 2015, PMID 25976398; bảng kiểm CC BY 4.0). 11/12/2026 (YC-06, lượt trọn
    vòng 7): bản thảo chỉ có khuôn RCT song song ⇒ K18 thiếu CENT 3a, 6a.2, 12a–12c, 13a.1, 13c, 14b, 16, 17a.1, 18 và
    CONSORT 17b, 22a, 24a, 28. Chép dữ kiện đã chốt: khối biến thể G1 (`bien_the_thiet_ke`: số chu kỳ, thứ tự ngẫu nhiên,
    rửa thải/mang sang, kết cục đo lặp, mô hình), kiểu ngẫu nhiên hoá (`randomization_type`), sổ sàng lọc theo mẫu loạt
    N-of-1 (hộp ngừng tách theo chu kỳ xảy ra), tóm tắt G6 hợp lệ họ «n_cua_1» (số chu kỳ từng người, thiếu theo biến
    chu kỳ, thành phần phương sai) và chỉ mục chạy trọn SAP (quần thể lọc của lượt độ nhạy). Dữ kiện vắng ⇒ ô [CẦN] cùng
    dòng nhãn (K18 vẫn báo thiếu). Không phải N-of-1 ⇒ mọi khoá rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("phuong_phap_3", "phuong_phap", "ket_qua")}
    bt = BTTK.khoi(meta)
    if str(bt.get("ma") or "") != "n_of_1":
        return ra
    c = lambda k: _gia_tri_chot(bt.get(k))  # noqa: E731
    kieu = _gia_tri_chot(meta.get("randomization_type"))
    # câu phương pháp của mô hình (phần «Kế hoạch báo cáo» của đề cương thuộc chương Kết quả — báo cáo thật ở dưới)
    mo_hinh = re.split(r"\s*Kế hoạch báo cáo\s*:", c("mo_hinh"), maxsplit=1)[0].strip().rstrip(".")
    ra["phuong_phap_3"] += [
        "Báo cáo theo phần mở rộng CONSORT cho thử nghiệm N-of-1 (CENT 2015; Vohra 2015, PMID 25976398) — bảng kiểm ở "
        "Phụ lục.  ", "",
        _dong_khai("Chu kỳ và giai đoạn của loạt thử nghiệm N-of-1", _ha_dau(c("so_chu_ky")),
                   "số chu kỳ, độ dài mỗi giai đoạn và thiết kế có cá thể hoá cho từng người không (khối biến thể G1)"),
        "",
        _dong_khai("Rửa thải và hiệu ứng mang sang", _ha_dau(c("rua_thai")),
                   "thời gian rửa thải hoặc cách xử lý hiệu ứng mang sang (khối biến thể G1)"), "",
        # lượt trọn vòng 8: `randomization_type` là đặc tả PI có thể chỉ khai ở G10 (sau bản thảo) ⇒ dòng lấy khối
        # biến thể G1 và nối kiểu ngẫu nhiên hoá khi đã khai; K18 (CONSORT 17b) chấm có nêu kiểu/ràng buộc hay không
        _dong_khai("Thứ tự can thiệp và kiểu ngẫu nhiên hoá",
                   "; ".join(_ha_dau(x) for x in (c("thu_tu_ngau_nhien"), kieu) if x),
                   "cách ngẫu nhiên hoá thứ tự trong chu kỳ, kiểu ngẫu nhiên hoá và ràng buộc (theo cặp, khối, phân "
                   "tầng)"), "",
        _dong_khai("Kết cục đo lặp và công cụ đo", _ha_dau(c("ket_cuc_lap")),
                   "công cụ đo kết cục, tính chất đo lường (kiểm định, độ tin cậy) và tần suất đo (khối biến thể G1)"),
        ""]
    ra["phuong_phap"] += [
        _dong_khai("So sánh can thiệp và tổng hợp loạt thử nghiệm N-of-1", (
            "kết cục chính được so sánh giữa hai can thiệp trong từng người bằng hiệu B − A của từng chu kỳ (ước lượng "
            "từng người), rồi tổng hợp định lượng các thử nghiệm N-of-1 của loạt thành hiệu trung bình quần thể; biến "
            "thiên của hiệu giữa các người tham gia được đánh giá bằng độ lệch chuẩn tương tác điều trị × người ψ "
            "(Senn 2019, PMID 28882093)") if mo_hinh else "",
            "cách so sánh can thiệp cho kết cục, cách tổng hợp các thử nghiệm và đánh giá khác biệt giữa người"), "",
        _dong_khai("Mang sang, hiệu ứng giai đoạn và tương quan trong người", _ha_dau(mo_hinh),
                   "cách xử lý hiệu ứng mang sang, hiệu ứng giai đoạn và tương quan giữa các lần đo trong cùng một "
                   "người (khối biến thể G1)"), ""]
    # ── kết quả: sổ sàng lọc (CENT 13a.1, 13a.2, 13c, 14b) + tóm tắt G6 (16, 17a.1, 18) + chỉ mục SAP (CONSORT 24a)
    k = doc_so_do_luong_g7(out_dir, study)
    h = _hop_luong_n1_g7(((k or {}).get("nhanh") or {}).get("", []))
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else {}
    dt = tt.get("dac_thu") if tt.get("loai_dac_thu") == "n_cua_1" and isinstance(tt.get("dac_thu"), dict) else {}
    N = NHAN_DOI_CHIEU_G6
    ra["ket_qua"] += ["**Loạt thử nghiệm N-of-1 (CENT 2015):**  "]
    if h:
        ra["ket_qua"] += [
            f"{h['ghi_danh']['n']} người được ghi danh vào loạt thử nghiệm N-of-1 và được phân bổ ngẫu nhiên thứ tự can "
            f"thiệp trong từng chu kỳ; {h['bat_dau']['n']} người nhận can thiệp (bắt đầu chu kỳ đầu tiên); "
            f"{h['phan_tich']['n']} người được phân tích kết cục chính.  ",
            "Khác so với kế hoạch chu kỳ, kèm lý do: "
            f"{_so_nguoi_hop_g7(h['ngung_1'])} ngừng trong chu kỳ đầu tiên{_ly_do_hop_g7(h['ngung_1'])}; "
            f"{_so_nguoi_hop_g7(h['ngung_sau'])} ngừng ở các chu kỳ sau{_ly_do_hop_g7(h['ngung_sau'])}; "
            f"{_so_nguoi_hop_g7(h['loai_pt'])} hoàn thành mọi chu kỳ nhưng thiếu kết cục ở ít nhất một chu kỳ"
            f"{_ly_do_hop_g7(h['loai_pt'])}.  ",
            "Người mất theo dõi hoặc rút sau phân bổ, kèm lý do và chu kỳ xảy ra: tại chu kỳ đầu tiên "
            f"{_so_nguoi_hop_g7(h['ngung_1'])}{_ly_do_hop_g7(h['ngung_1'])}; tại các chu kỳ sau "
            f"{_so_nguoi_hop_g7(h['ngung_sau'])}{_ly_do_hop_g7(h['ngung_sau'])}.  ",
            "Dừng sớm thử nghiệm N-of-1 của từng người (ngừng trước chu kỳ cuối), kèm lý do: "
            f"{n_viet(h['ngung_1']['n'] + h['ngung_sau']['n'])} người — {h['ngung_1']['n']} người ở chu kỳ đầu tiên và "
            f"{h['ngung_sau']['n']} người ở các chu kỳ sau, lý do như dòng trên.  "]
    else:
        ra["ket_qua"] += [_dong_khai("Số người và chu kỳ của loạt", "", "số người được ghi danh, nhận can thiệp, ngừng "
                                     "theo chu kỳ xảy ra kèm lý do và được phân tích — sổ sàng lọc theo mẫu loạt N-of-1 "
                                     "(`ve_bieu_do.py mau-so-do-luong --bien-the n_of_1`), đủ số và khớp số học")]
    tung = [t for t in dt.get("tung_nguoi") or [] if isinstance(t, dict) and isinstance(t.get("k"), int)]
    cot = [str(x) for x in dt.get("cot_chu_ky") or []]
    if tung and cot:
        pb = dt.get("phan_bo_so_chu_ky") if isinstance(dt.get("phan_bo_so_chu_ky"), dict) else {}
        so_gd = sum(t["k"] for t in tung)
        thieu = tt.get("thieu_theo_bien") if isinstance(tt.get("thieu_theo_bien"), dict) else {}
        thieu_ck = [(j, thieu[c_]) for j, c_ in enumerate(cot, 1) if isinstance(thieu.get(c_), int) and thieu[c_] > 0]
        ra["ket_qua"] += [
            "Số và trình tự giai đoạn đã hoàn thành của người được phân tích: " + "; ".join(
                f"{v} người có kết cục ở {kk} chu kỳ ({2 * int(kk)} giai đoạn)" for kk, v in pb.items()
                if str(kk).isdigit()) + f" trong {len(cot)} chu kỳ đã định; mỗi chu kỳ gồm hai giai đoạn theo thứ tự "
            "được phân bổ ngẫu nhiên cho chu kỳ đó (G6).  ",
            *([("Loại khỏi phân tích vì thiếu kết cục, theo chu kỳ xảy ra: " + "; ".join(
                f"thiếu tại chu kỳ {j} ở {v} người" for j, v in thieu_ck)
                + " (đếm theo biến trước khi loại, G6; lý do ở sổ sàng lọc).  ")] if thieu_ck else []),
            f"Số giai đoạn được phân tích theo từng điều kiện: {so_gd} giai đoạn của mỗi điều kiện (A và B) ở "
            f"{len(tung)} người; số thử nghiệm N-of-1 được gộp vào ước lượng quần thể: {len(tung)} (G6).  ",
            "Kết quả từng chu kỳ (hiệu B − A theo chu kỳ) và kết quả từng người trình bày ở bảng của §3 Kết cục chính "
            "và biểu đồ rừng của G6.  "]
        ps = dt.get("phuong_sai") if isinstance(dt.get("phuong_sai"), dict) else {}
        if ps.get("tuong_quan_trong_nguoi") is not None:
            ra["ket_qua"] += [hien_so_g6(
                "Kết quả về tương quan trong cùng một người, hiệu ứng của chu kỳ và mang sang: tương quan giữa hiệu của "
                f"hai chu kỳ trong cùng một người = {_so_g6(ps.get('tuong_quan_trong_nguoi'))}; độ lệch chuẩn trong "
                f"người σ = {_so_g6(ps.get('sigma'))}, độ lệch chuẩn tương tác ψ = {_so_g6(ps.get('psi'))}; hiệu ứng "
                "của chu kỳ xem ở hiệu theo từng chu kỳ (mô tả); hiệu ứng mang sang và hiệu ứng giai đoạn xử lý theo "
                f"thiết kế như ở Phương pháp, không ước lượng riêng {N}  ")]
        else:
            ra["ket_qua"] += [_dong_khai("Tương quan trong người và hiệu ứng của chu kỳ", "", "tương quan giữa hai "
                                         "chu kỳ trong cùng một người (tóm tắt G6 `phuong_sai.tuong_quan_trong_nguoi`)")]
    else:
        ra["ket_qua"] += [_dong_khai("Số giai đoạn và thử nghiệm được phân tích", "", "số giai đoạn phân tích theo "
                                     "từng điều kiện và số thử nghiệm được gộp (tóm tắt G6 hợp lệ họ «n_cua_1»)")]
    for _ma, bien, nhan, n in _quan_the_loc_n1_g7(out_dir, redcap_vars):
        # 24/12/2026: câu cũ in mã phân tích và nói điều kiện hai lần trong bản nộp
        ra["ket_qua"] += [f"Phân tích độ nhạy định trước chỉ gồm người đạt điều kiện «{_ha_dau(nhan or bien)}»: {n} người.  "]
    return ra


#: khoá ước lượng của một hàng kết quả mô hình G6 → tên thước đo in trong bản thảo (theo thứ tự ưu tiên)
_KHOA_UOC_LUONG_HANG_G6 = (("PR_adj", "PR"), ("RR_adj", "RR"), ("OR_adj", "OR"), ("HR_adj", "HR"),
                           ("beta", "hiệu số trung bình"),
                           ("PR", "PR"), ("RR", "RR"), ("OR", "OR"), ("HR", "HR"))


def _uoc_luong_hang_g6(r: Any, mh: Any = None) -> str:
    """«PR 0.9477 (KTC 95% 0.8158–1.101)» của MỘT hàng kết quả mô hình G6 (số chép nguyên văn — `hien_so_g6` đổi kiểu
    Việt ở dòng gọi); thiếu ước lượng hay KTC ⇒ "". `mh`: khối mô hình của hàng, cho biết tỷ số tên RR hay PR."""
    from dien_giai_ket_qua import ten_ty_so  # noqa: PLC0415

    r = r if isinstance(r, dict) else {}
    ci = r.get("CI_95")
    if not (isinstance(ci, list) and len(ci) == 2
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in ci)):
        return ""
    for k, ten in _KHOA_UOC_LUONG_HANG_G6:
        if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool):
            ten = ten_ty_so(mh) if ten == "PR" else ten
            return f"{ten} {_so_g6(r[k])} (KTC 95% {_so_g6(ci[0])}{' đến ' if k == 'beta' else '–'}{_so_g6(ci[1])})"
    return ""


def _khoi_bac_thang_g7(out_dir: Path, study: str, meta: dict, g1: dict, redcap_vars: Optional[list]) -> dict:
    """Thử nghiệm ngẫu nhiên theo cụm bậc thang — phần mở rộng CONSORT-SW 2018 (Hemming 2018, PMID 30413417). 05/12/2026
    (chip «K18 bản thảo áp chuẩn của biến thể»): kịch bản rct_buoc_thang còn thiếu 1b, 3a, 4a, 13a, 14a, 16, 17a sau khi
    khối cụm (`_khoi_mo_rong_consort_g7`) đã in định nghĩa cụm, tiêu chuẩn chọn cụm, đồng ý, ICC và số cụm theo trình
    tự. Chép dữ kiện đã chốt: khối biến thể G1 (tham số cỡ mẫu → sơ đồ thiết kế, kiểu lấy mẫu, phân bổ thứ tự chuyển),
    tiêu chí nhận/loại, tiêu chuẩn chọn cụm, điều kiện chứng và cách làm mù G1, lời khai tác giả
    `gate_params.G7.step_schedule_actual` (ngày THẬT của các bước và sai lệch so với lịch — đề cương chỉ có lịch dự
    kiến), quần thể phân tích chính SAP §4, tóm tắt G6 hợp lệ (mô hình chính, ICC/số cụm, hệ số các mức giai đoạn) và
    cột giai đoạn nhận từ dữ liệu đã khoá (`trinh_tu_bac_thang`). Dữ kiện vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo
    thiếu). Không phải bậc thang ⇒ mọi khoá rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import hop_dong_sap as HD  # noqa: PLC0415
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    ra: dict = {k: [] for k in ("tom_tat", "phuong_phap_3", "phuong_phap", "ket_qua")}
    bt = BTTK.khoi(meta)
    if str(bt.get("ma") or "") != "stepped_wedge":
        return ra
    c = lambda k: _gia_tri_chot(bt.get(k))  # noqa: E731
    cm = bt.get("co_mau") if isinstance(bt.get("co_mau"), dict) else {}
    ts = cm.get("tham_so") if isinstance(cm.get("tham_so"), dict) else {}
    # sơ đồ của THIẾT KẾ đã chốt (Phương pháp — 3a); số cụm thật theo trình tự ở Kết quả (13a, khối cụm)
    so_do = SDC.so_do_bac_thang(ts.get("so_cum"), ts.get("so_buoc"), nhan=None)
    if so_do:
        # câu dẫn văn xuôi: tiêu đề in đậm của bảng không đánh số là TÊN MỤC với K18 (`la_tieu_de_nhan_manh`) — nội
        # dung riêng của nó trống nên không là bằng chứng «sơ đồ thiết kế» (đo trên bản sao ZZ 05/12/2026)
        cum, buoc = int(ts["so_cum"]), int(ts["so_buoc"])
        so_do = ["", f"Thiết kế gồm {cum} cụm phân vào {buoc} trình tự chuyển qua {buoc + 1} giai đoạn: mọi cụm khởi "
                     "đầu ở điều kiện chứng, mỗi trình tự chuyển sang can thiệp ở đầu một giai đoạn và giữ tới hết "
                     "nghiên cứu — sơ đồ thiết kế dưới đây ghi điều kiện của từng trình tự ở mỗi giai đoạn.", *so_do]
    nhan, loai = _gia_tri_chot(g1.get("inclusion_criteria")), _gia_tri_chot(g1.get("exclusion_criteria"))
    ra["phuong_phap_3"] += [
        "Báo cáo theo phần mở rộng CONSORT cho thử nghiệm ngẫu nhiên theo cụm bậc thang (CONSORT-SW 2018; Hemming 2018, "
        "PMID 30413417) — bảng kiểm ở Phụ lục.  ",
        *(so_do or ["", _dong_khai("Sơ đồ thiết kế bậc thang", "", "số cụm và số bước của thiết kế (`co_mau.tham_so` "
                                   "của khối biến thể G1) để dựng sơ đồ điều kiện của từng trình tự ở mỗi giai đoạn"),
                    ""]),
        _dong_khai("Tiêu chuẩn chọn người tham gia trong mỗi cụm",
                   f"tiêu chí nhận — {_ha_dau(nhan)}; tiêu chí loại — {_ha_dau(loai)}" if nhan and loai else "",
                   "tiêu chí nhận và tiêu chí loại người tham gia trong các cụm (G1)"), ""]
    # ── kết quả: 14a (lời khai tác giả), 16 (mẫu số), 17a (hiệu ứng thời gian) ──
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    ra["ket_qua"] += [
        "", "**Thử nghiệm bậc thang (CONSORT-SW 2018):**  ",
        _dong_khai("Tiến độ triển khai thực tế", _gia_tri_chot(g7.get("step_schedule_actual")),
                   "ngày bắt đầu từng bước, ngày mỗi cụm thực sự bắt đầu can thiệp và sai lệch so với lịch dự kiến kèm "
                   "lý do — tác giả khai ở `gate_params.G7.step_schedule_actual`"), ""]
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") and isinstance(g6.get("tom_tat"), dict) else {}
    dac_ta = tt.get("dac_ta_phan_tich") if isinstance(tt.get("dac_ta_phan_tich"), dict) else {}
    ic = tt.get("icc_cluster") if isinstance(tt.get("icc_cluster"), dict) else {}
    nhom = str(dac_ta.get("group") or "")
    chinh = _phan_tich_chinh_g6(tt, _dac_ta_chinh_g6(out_dir), _sap_tom_tat(out_dir, study)) if tt else None
    mh = tt.get(chinh) if chinh in ("poisson_pr", "multivariate") and isinstance(tt.get(chinh), dict) else {}
    n_mh = mh.get("n") if isinstance(mh.get("n"), int) and not isinstance(mh.get("n"), bool) else None
    # số cụm của icc_cluster chỉ là số cụm của PHÂN TÍCH CHÍNH khi cùng số quan sát
    so_cum = ic.get("so_cum") if isinstance(ic.get("so_cum"), int) and n_mh and ic.get("n") == n_mh else None
    qt = HD.nhan_tho(_hop_dong_sap(out_dir, study), 4, "Quần thể phân tích CHÍNH")
    itt = bool(re.match(r"\s*(ITT|ý định điều trị)\b", qt or "", re.IGNORECASE)) and not dac_ta.get("loc")
    N = NHAN_DOI_CHIEU_G6
    if so_cum and itt:
        ra["ket_qua"] += [hien_so_g6(
            f"*Mẫu số của từng phân tích:* số quan sát và số cụm đưa vào phân tích chính: {_so_g6(n_mh)} quan sát ở "
            f"{_so_g6(so_cum)} cụm, theo quần thể ITT của SAP §4 — mỗi người mang điều kiện theo lịch đã phân bổ của "
            f"cụm ở giai đoạn vào nghiên cứu{cau_tuan_thu_mau_so_g7(doc_so_do_luong_g7(out_dir, study))}. {N}  "), ""]
    else:
        ra["ket_qua"] += [_dong_khai("Mẫu số của từng phân tích", "", "số quan sát và số cụm của phân tích chính (tóm "
                                     "tắt G6 hợp lệ) và phân tích theo lịch đã phân bổ (quần thể ITT ở SAP §4, không "
                                     "lọc)"), ""]
    hang_khoa = _doc_du_lieu_khoa_g7(out_dir) if ic.get("cot_cum") and nhom else []
    trinh_tu = trinh_tu_bac_thang(hang_khoa, str(ic.get("cot_cum") or ""), nhom,
                                  [str(x) for x in dac_ta.get("covariates") or [] if str(x) != nhom]) if hang_khoa else {}
    cot = str(trinh_tu.get("cot_giai_doan") or "")
    pl = dac_ta.get("hiep_bien_phan_loai") if isinstance(dac_ta.get("hiep_bien_phan_loai"), dict) else {}
    hb = pl.get(cot) if isinstance(pl.get(cot), dict) else {}
    muc, ten = [str(x) for x in hb.get("muc") or []], [str(x) for x in hb.get("ten") or []]
    hang = {str(r.get("variable")): r for r in mh.get("results") or [] if isinstance(r, dict)}
    uoc = [(m, _uoc_luong_hang_g6(hang.get(t), mh)) for m, t in zip(muc, ten)]
    if n_mh and muc and len(muc) == len(ten) and all(u for _, u in uoc):
        # n ở CUỐI câu: dấu chấm phân nghìn không được chen giữa «hiệu ứng thời gian» và KTC (K18 đọc theo câu)
        ra["ket_qua"] += [hien_so_g6(
            f"*Ước lượng theo giai đoạn trong mô hình chính:* hiệu ứng thời gian ước lượng — mỗi giai đoạn so với giai "
            f"đoạn {_mot_dong(hb.get('tham_chieu'))} (biến `{cot}`), cùng mô hình với ước lượng hiệu can thiệp: "
            + "; ".join(f"giai đoạn {m} {u}" for m, u in uoc) + f" (n = {_so_g6(n_mh)}). {N}  "), ""]
    else:
        ra["ket_qua"] += [_dong_khai("Ước lượng theo giai đoạn trong mô hình chính", "", "hệ số của từng mức giai đoạn "
                                     "(hiệu ứng thời gian) trong mô hình chính kèm KTC 95% — tóm tắt G6 hợp lệ, cột giai "
                                     "đoạn nhận ra từ dữ liệu đã khoá"), ""]
    # ── tóm tắt (bảng kiểm tóm tắt của Hemming 2018) ──
    lam_mu, tc_cum = _gia_tri_chot(g1.get("blinding")), _gia_tri_chot(g1.get("cluster_eligibility"))
    chung = _gia_tri_chot(g1.get("comparator"))
    lay_mau = c("kieu_lay_mau").split(";", 1)[0].strip()
    phan = [f"thử nghiệm ngẫu nhiên theo cụm bậc thang — {int(ts['so_cum'])} cụm, {int(ts['so_buoc'])} trình tự chuyển, "
            f"{int(ts['so_buoc']) + 1} giai đoạn" if so_do else "", _ha_dau(lay_mau),
            f"tiêu chuẩn chọn cụm: {_ha_dau(tc_cum)}" if tc_cum else "",
            f"điều kiện chứng: {_ha_dau(chung)}" if chung else "",
            f"các cụm được phân bổ ngẫu nhiên vào trình tự chuyển — {_ha_dau(c('ngau_nhien_thu_tu'))}"
            if c("ngau_nhien_thu_tu") else "", f"làm mù: {_ha_dau(lam_mu)}" if lam_mu else ""]
    ra["tom_tat"] += [_dong_khai("Stepped-wedge design", "; ".join(phan) if all(phan) else "",
                                 "thiết kế bậc thang (số cụm, số trình tự, số giai đoạn), cắt ngang hay đoàn hệ, tiêu "
                                 "chuẩn chọn cụm, điều kiện chứng, cách phân bổ cụm vào trình tự và làm mù")
                      .replace("*Stepped-wedge design:*", "**Stepped-wedge design:**"), ""]
    n_nhom = ((tt.get("table1") or {}).get("n_per_group") or {}) if isinstance(tt.get("table1"), dict) else {}
    ten_nhom = nhan_nhom_bang1(tt, redcap_vars)
    if so_cum and n_nhom and all(isinstance(v, int) for v in n_nhom.values()) and sum(n_nhom.values()) == n_mh:
        dk = ", ".join(f"{_so_g6(n)} ở điều kiện " + (_ha_chu_dau(ten_nhom[g]) if g in ten_nhom else f"`{g}`")
                       for g, n in n_nhom.items())
        ra["tom_tat"] += [hien_so_g6(f"**Numbers analysed:** {_so_g6(n_mh)} quan sát ở {_so_g6(so_cum)} cụm được đưa "
                                     f"vào phân tích kết cục chính ({dk}). {N}  "), ""]
    else:
        ra["tom_tat"] += ["**Numbers analysed:** " + _o_can("số quan sát và số cụm được đưa vào phân tích kết cục chính "
                                                           "theo điều kiện (tóm tắt G6 hợp lệ)") + "  ", ""]
    return ra


#: tên vai của phân tích trong đặc tả SAP G6 (`chay_sap_g6`) khi kể ở TREND 2004 mục 18
_VAI_PHAN_TICH_TREND = {"chinh": "phân tích chính", "phu": "phân tích kết cục phụ", "do_nhay": "phân tích độ nhạy",
                        "nhom_con": "phân tích phân nhóm"}


def _khoi_trend_g7(out_dir: Path, study: str, meta: dict, g1: dict, design_code: str) -> dict:
    """TREND 2004 (Des Jarlais 2004, PMID 14998794) cho biến thể thiết kế can thiệp không ngẫu nhiên mà sổ biến thể khai
    chuẩn này (trước–sau không nhóm chứng…). 06/12/2026 (CI #534 — K18 cộng chuẩn của biến thể cho bản thảo): bản thảo
    trước–sau thiếu TREND 2, 4, 6, 8, 9, 16, 18, 19 dù đề cương nộp đạt đủ — bộ sinh G7 chưa chép các dữ kiện đó.

    Chép ĐÚNG nguồn mà bộ sinh đề cương nộp dùng: khung lý thuyết của đặc tả PI (mục 2, `research_study_spec.theory`),
    điều kiện so sánh và các yếu tố can thiệp G1 (mục 4 — `khoi_can_thiep_truoc_sau`), câu phân bổ của sổ biến thể
    (mục 8, `bien_the_thiet_ke.de_cuong_nop`), làm mù G1 (mục 9), bảo đảm chất lượng đo G1 (mục 6); quần thể phân tích
    SAP §4 (mục 16), vai từng phân tích trong đặc tả SAP G6 cùng SAP §7/§8 (mục 18), lời khai tác giả về biến cố bất
    lợi tổng hợp từ sổ biến cố (`gate_params.G7.adverse_events_actual`, mục 19 — đề cương chỉ có kế hoạch an toàn).
    Dữ kiện vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu). Biến thể không khai TREND ⇒ mọi khoá rỗng. Mục 5 (mục
    tiêu cụ thể, giả thuyết) đã có ở §3 Giới thiệu — K18 chấm bằng tiêu chí bài báo (`tieu_chi_ban_thao._GHI_DE`).

    06/12/2026 (TREND 1, 20, 22 — ba mục «chỉ áp khi viết bài báo» trước đó K18 không đo): tóm tắt thêm dòng phân bổ
    chép câu phân bổ của sổ biến thể (mục 1 — «how units were allocated to interventions»); cuối §6 Bàn luận thêm ba
    ô DIỄN GIẢI luôn để trống cho tác giả viết (mục 20: đối chiếu giả thuyết định trước, sai lệch, độ chính xác, đa phân
    tích; thành công, rào cản và mức trung thành khi triển khai; mục 22: đặt kết quả trong chứng cứ và lý thuyết hiện
    hành) — nhận định của nhóm tác giả, máy không viết thay. Nhãn ô cố ý không chứa chữ «giả thuyết»: chữ đó là nhãn
    trường đã chốt của G0, ô đối chiếu là nội dung mới."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import hop_dong_sap as HD  # noqa: PLC0415

    ra: dict = {k: [] for k in ("tom_tat", "gioi_thieu", "phuong_phap_3", "phuong_phap", "ket_qua",
                                "ban_luan_ap_dung")}
    bt = str(BTTK.khoi(meta).get("ma") or "")
    nguon = dict(chuan_bien_the_ban_thao(design_code, bt)).get("TREND 2004")
    if nguon is None:
        return ra
    khai = lambda k: _gia_tri_chot(g1.get(k) or meta.get(k))  # noqa: E731 — cùng thứ tự `sinh_de_cuong_nop._khai`
    # 24/12/2026: can thiệp có nhóm chứng không ngẫu nhiên không có câu cấu trúc trong sổ biến thể — cơ chế phân nhóm
    # là lời chủ nhiệm khai ở G1 (`bien_the_thiet_ke.phan_nhom`, cùng nguồn với đề cương nộp). Trước đó ô chờ bị điền
    # nơi nghiên cứu ở Tóm tắt và «không áp dụng» ở Phương pháp, trong khi TREND mục 1 và 8 đòi đúng thông tin này.
    bt_khai = BTTK.khoi(meta)
    phan_bo = _gia_tri_chot(BTTK.de_cuong_nop(meta, "phan_bo") or bt_khai.get("phan_nhom"))
    giam_lech = _gia_tri_chot(bt_khai.get("hieu_chinh")) if bt_khai.get("phan_nhom") else ""
    # ── mục 1: cách phân bổ đơn vị vào điều kiện can thiệp, trong tóm tắt ──
    ra["tom_tat"] += [_dong_khai("Allocation", phan_bo.split(";")[0].strip(), "đơn vị và cách phân bổ vào điều kiện can thiệp (sổ biến thể "
                                                        "thiết kế)").replace("*Allocation:*", "**Allocation:**"), ""]
    # ── mục 2: lý thuyết nền (Giới thiệu, văn xuôi — không nhãn nghiêng) ──
    ly_thuyet = _khai_pi_g7(meta, "theoretical_framework", "conceptual_framework",
                            "theoretical_framework_not_applicable")
    ra["gioi_thieu"].append(_dong_khai("Khung lý thuyết của can thiệp", ly_thuyet,
                                       "khung lý thuyết làm nền cho can thiệp, hoặc nêu không dựa trên khung lý thuyết "
                                       "kèm lý do").replace("*", ""))
    # ── mục 4, 8, 9: điều kiện so sánh, yếu tố can thiệp, phân bổ, làm mù (Phương pháp §3) ──
    ra["phuong_phap_3"] += [
        "Báo cáo theo thêm TREND 2004 — chuẩn báo cáo của thiết kế can thiệp không ngẫu nhiên"
        + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", "",
        _dong_khai("Điều kiện so sánh", khai("comparator"), "điều kiện so sánh của thiết kế (G1 `comparator`)"),
        _dong_khai("Đơn vị và cách phân bổ", phan_bo,
                   "đơn vị phân bổ, cách phân bổ và biện pháp giảm sai lệch do không ngẫu nhiên hoá"),
        *([_dong_khai("Biện pháp giảm sai lệch do không phân bổ ngẫu nhiên", giam_lech, "")] if giam_lech else []),
        *(_dong_khai(nhan, khai(k), viec) for nhan, k, viec in (
            ("Người thực hiện can thiệp", "intervention_provider", "ai thực hiện can thiệp (G1)"),
            ("Cách và đơn vị chuyển tải", "intervention_delivery", "cách và đơn vị chuyển tải can thiệp (G1)"),
            ("Nơi chuyển tải", "intervention_setting", "nơi chuyển tải can thiệp (G1)"),
            ("Liều lượng, thời lượng và hoạt động tăng tuân thủ", "intervention_dose_adherence",
             "liều lượng, thời lượng can thiệp và hoạt động tăng tuân thủ (G1)"),
            ("Làm mù", "blinding", "ai được làm mù và cách làm mù, hoặc nêu không làm mù kèm lý do (G1)"))), ""]
    # ── mục 6: độ giá trị của công cụ và nâng chất lượng đo (Phương pháp, sau §6) ──
    ra["phuong_phap"] += [_dong_khai("Bảo đảm chất lượng đo lường", khai("critical_to_quality"),
                                     "công cụ đo kết cục, độ giá trị hoặc độ tin cậy đã kiểm định và biện pháp nâng "
                                     "chất lượng đo (G1 `critical_to_quality`)"), ""]
    # ── mục 16: quần thể phân tích (SAP §4) ──
    hd = _hop_dong_sap(out_dir, study)
    qt = _gia_tri_chot(HD.nhan_tho(hd, 4, "Quần thể") or HD.nhan_tho(hd, 4, "Quần thể phân tích CHÍNH"))
    ra["ket_qua"] += ["", "**Báo cáo theo TREND 2004 — phân tích và an toàn:**  ",
                      _dong_khai("Quần thể phân tích", f"quần thể phân tích chính theo SAP §4 — {_ha_dau(qt)}" if qt
                                 else "", "quần thể phân tích chính và mẫu số của từng phân tích (SAP §4)")]
    # ── mục 18: phân tích định trước và thăm dò (đặc tả SAP G6 + SAP §7, §8) ──
    try:
        import chay_sap_g6 as CSG  # noqa: PLC0415

        dac_ta = CSG.doc_dac_ta(out_dir)
        kiem_dt = CSG.kiem_dac_ta(out_dir, dac_ta)
    except Exception:  # noqa: BLE001 — chưa có/không đọc được đặc tả ⇒ ô chờ
        dac_ta, kiem_dt = None, None
    pts = [pt for pt in ((dac_ta or {}).get("phan_tich") or []) if isinstance(pt, dict) and pt.get("id")]
    dinh_truoc = ""
    if pts and (kiem_dt or {}).get("sap_khop") is not False:
        dem: dict = {}
        for pt in pts:
            ten = ("phân tích tác hại" if _la_ton_hai(pt) else
                   _VAI_PHAN_TICH_TREND.get(str(pt.get("vai") or ""), "phân tích khác"))
            dem[ten] = dem.get(ten, 0) + 1
        dc = _gia_tri_chot(HD.nhan_tho(hd, 8, "Điều chỉnh"))
        nn = _gia_tri_chot(HD.nhan_tho(hd, 7, "Nhóm nhỏ tiền định"))
        dinh_truoc = ("mọi ước lượng trình bày đến từ phân tích định trước trong đặc tả của kế hoạch phân tích thống kê "
                      "đã khoá (G6_DAC_TA_SAP.json): " + ", ".join(f"{n} {t}" for t, n in dem.items())
                      + (f"; về so sánh bội (SAP §8): {_ha_dau(dc)}" if dc else "")
                      + (f"; về phân nhóm (SAP §7): {_ha_dau(nn)}" if nn else ""))
    ra["ket_qua"].append(_dong_khai("Phân tích định trước và thăm dò", dinh_truoc,
                                    "phân tích nào định trước trong SAP, phân tích nào là thăm dò (đặc tả SAP G6 "
                                    "khớp SAP đã khoá)"))
    # ── mục 19: biến cố bất lợi (lời khai tác giả, tổng hợp từ sổ biến cố) ──
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    bat_loi = _gia_tri_chot(g7.get("adverse_events_actual"))
    ra["ket_qua"] += [_dong_khai("Biến cố bất lợi và tác dụng ngoài ý muốn", bat_loi,
                                 "biến cố bất lợi và tác dụng ngoài ý muốn quan trọng ghi nhận trong thời gian nghiên "
                                 "cứu theo kế hoạch an toàn của đề cương — tác giả tổng hợp từ sổ biến cố, khai ở "
                                 "`gate_params.G7.adverse_events_actual`"), ""]
    # ── mục 20, 22: diễn giải — nhận định của nhóm tác giả, máy để ô trống ──
    ra["ban_luan_ap_dung"] += [
        "", "**Diễn giải theo TREND 2004 (mục 20, 22):**  ",
        _dong_khai("Diễn giải xét kỳ vọng định trước, sai lệch và độ chính xác", "",
                   "kết quả so với giả thuyết định trước, xét nguồn sai lệch tiềm ẩn, độ chính xác của phép đo, số "
                   "phép phân tích và các hạn chế khác"),
        _dong_khai("Thành công, rào cản và mức trung thành khi triển khai", "",
                   "can thiệp được triển khai đúng thiết kế tới đâu, điều giúp và điều cản việc triển khai"),
        _dong_khai("Kết quả trong bối cảnh chứng cứ và lý thuyết hiện hành", "",
                   "diễn giải chung của kết quả so với chứng cứ hiện có và với khung lý thuyết (hoặc logic chương "
                   "trình) của can thiệp")]
    return ra


def _khoi_grras_g7(meta: dict, design_code: str) -> dict:
    """GRRAS 2011 (Kottner 2011, PMID 21130355) cho biến thể đồng thuận hai phương pháp đo — 07/12/2026, gộp chuỗi M2–M5
    với nền: từ #534, K18 áp chuẩn riêng của biến thể cho bản thảo. Bản thảo trọn vòng `cross_sectional_dong_thuan` thiếu
    GRRAS 2, 11, 12 dù đề cương nộp đạt đủ, vì bộ sinh G7 chưa chép các dữ kiện đó.

    Chép đúng nguồn đã chốt, không suy diễn:
    - mục 2 (Phương pháp): tên và mô tả từng phương pháp đo trong CÙNG một dòng — khối biến thể G1 `phuong_phap_thu`,
      `phuong_phap_so_sanh` (PI khai, đề cương nộp dùng cùng nguồn);
    - mục 11, 12 (Kết quả): số người đo THỰC TẾ, đặc điểm của họ (tập huấn, kinh nghiệm) và số lần đo đã thực hiện —
      lời khai tác giả theo nhật ký đo (`gate_params.G7.measurement_conduct_actual`). Không chép số đã định
      `nguoi_do_lap_lai` vào Kết quả: số đã định không phải số đã thực hiện.
    Dữ kiện vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu). Nhãn dòng Kết quả cố ý không chứa «người đo», «lần đo»,
    «phép đo» để bằng chứng mục 11, 12 nằm trọn trong lời khai. Biến thể không khai GRRAS ⇒ mọi khoá rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("phuong_phap_3", "ket_qua")}
    bt = BTTK.khoi(meta)
    nguon = dict(chuan_bien_the_ban_thao(design_code, str(bt.get("ma") or ""))).get("GRRAS 2011")
    if nguon is None:
        return ra
    c = lambda k: _gia_tri_chot(bt.get(k)).rstrip(".")  # noqa: E731
    ra["phuong_phap_3"] += [
        "Báo cáo theo thêm GRRAS 2011 — chuẩn báo cáo nghiên cứu độ tin cậy và đồng thuận"
        + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", "",
        _dong_khai("Phương pháp đo cần đánh giá", c("phuong_phap_thu"),
                   "thiết bị hoặc kỹ thuật, người đo và quy trình đo của phương pháp cần đánh giá (khối biến thể G1 "
                   "`phuong_phap_thu`)"),
        _dong_khai("Phương pháp so sánh", c("phuong_phap_so_sanh"),
                   "thiết bị, chuẩn hoá hoặc hiệu chuẩn và người đo của phương pháp so sánh (khối biến thể G1 "
                   "`phuong_phap_so_sanh`)"), ""]
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    ra["ket_qua"] += ["", _dong_khai("Triển khai đo thực tế", _gia_tri_chot(g7.get("measurement_conduct_actual"))
                                     .rstrip("."),
                                     "số người đo của từng phương pháp, đặc điểm của họ (tập huấn, kinh nghiệm) và số "
                                     "lần đo đã thực hiện trên mỗi người tham gia, theo nhật ký đo — tác giả khai ở "
                                     "`gate_params.G7.measurement_conduct_actual`"), ""]
    return ra


def so_hinh_g7(dong: Any, ten: str) -> Optional[int]:
    """Số thứ tự của hình có tên mở bằng `ten` trong khối hình đã dựng; không có ⇒ None."""
    for d in dong or []:
        m = re.match(r"\*\*Hình (\d+)\. (.+)\*\*$", str(d).strip())
        if m and m[2].casefold().startswith(ten.casefold()):
            return int(m[1])
    return None


def _dong_so_do_thiet_ke_g7(dong: str, so_hinh: Optional[int]) -> str:
    """Dòng «Sơ đồ thiết kế» của mục Phương pháp dẫn đúng số hình có thật; chưa có hình ⇒ ô chờ nêu việc phải làm.

    24/12/2026 (đọc bài dược dịch tễ): câu viết sẵn «hình 2 là sơ đồ thiết kế» trong khi Hình 2 là sơ đồ luồng, và bài
    không có sơ đồ thiết kế nào. RECORD-PE 4.b đòi hình, không đòi câu nhắc tới hình."""
    than = dong.rstrip()
    than = than[:-1] if than.endswith(".") else than
    if so_hinh:
        return f"{than} (Hình {so_hinh}).  "
    can = _o_can("hình sơ đồ thiết kế theo trục thời gian (RECORD-PE 4.b): khai mốc ở "
                 "`gate_params.G1.bien_the_thiet_ke.moc_so_do_thiet_ke` rồi chạy lại G6")
    return f"{than}. {can}  "


def _khoi_bien_the_ke_thua_g7(meta: dict, design_code: str, out_dir: Optional[Path] = None) -> dict:
    """Biến thể KẾ THỪA bộ máy của biến thể gốc (`bien_the_thiet_ke._ke_thua` — 16/12/2026, cải tiến chất lượng SQUIRE
    2.0 ← chuỗi thời gian ngắt quãng). Lượt trọn vòng `cohort_cai_tien_chat_luong` 1: bản thảo chỉ có khuôn của bộ máy
    gốc ⇒ K18 báo SQUIRE 5, 10a, 10b, 13c, 13e, 14a thiếu dù G1 đã khai đủ khối biến thể.

    Giới thiệu: mục sổ khai `muc_tai_tong_quan` (khung lý thuyết, lý do kỳ vọng can thiệp có hiệu quả — cùng nơi đề
    cương nộp in ở Tổng quan). Phương pháp (§3e riêng thiết kế): chuẩn báo cáo riêng của biến thể và mọi mục RIÊNG
    (`bien_the_thiet_ke.muc_rieng`, không chép lại mục của bộ máy gốc — khuôn gốc đã có), nhãn bỏ phần lời dặn; mục
    vắng ⇒ ô [CẦN]. Kết quả/Bàn luận: lời khai tác giả `gate_params.G7.bien_the_bao_cao[khoá]` theo `bao_cao_tac_gia`
    của sổ (điều chỉ nhóm thực hiện biết sau triển khai); vắng ⇒ ô [CẦN] cùng dòng nhãn — K18 vẫn báo thiếu. Tóm tắt:
    mục sổ khai `muc_tai_tom_tat` (StaRI 2017 mục 2 — chiến lược triển khai) thêm một dòng nhãn đậm. Biến thể không kế
    thừa ⇒ mọi khoá rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("tom_tat", "gioi_thieu", "phuong_phap_3", "ket_qua", "ban_luan_ap_dung")}
    ma = BTTK.ma_bien_the(meta)
    rieng = BTTK.muc_rieng(ma)
    if not rieng:
        return ra
    bt = BTTK.BIEN_THE[ma]
    k = BTTK.khoi(meta)
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
    # Giới thiệu: khung lý thuyết (`muc_tai_tong_quan`) và mục tiêu riêng của thiết kế đứng cạnh câu hỏi nghiên cứu
    # (`muc_tai_cau_hoi` — StaRI 2017 mục 5 tách mục tiêu triển khai khỏi mục tiêu về can thiệp)
    tai_gt = set(bt.get("muc_tai_tong_quan", ())) | set(bt.get("muc_tai_cau_hoi", ()))

    def _dong(khoa: str, nhan: str) -> list:
        ten = _nhan_muc_bien_the(nhan)
        return [_dong_khai(ten, _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."), ten.lower() + " (khối biến thể G1)"),
                ""]

    for khoa, nhan in rieng:
        if khoa in tai_gt:
            ra["gioi_thieu"] += [x.replace("*", "") for x in _dong(khoa, nhan)]
    # Tóm tắt (`muc_tai_tom_tat` — StaRI 2017 mục 2: chiến lược triển khai cạnh can thiệp): dòng nhãn đậm như các dòng
    # khác của tóm tắt có cấu trúc; mục vẫn in ở Phương pháp
    tai_tt = set(bt.get("muc_tai_tom_tat", ()))
    for khoa, nhan in rieng:
        if khoa in tai_tt:
            ra["tom_tat"] += [_dong(khoa, nhan)[0].replace("*", "**", 2), ""]
    ra["phuong_phap_3"] += [f"**§3e Phương pháp riêng của thiết kế — {bt['ten']}:**  ", ""]
    for ten, nguon in chuan_bien_the_ban_thao(design_code, ma):
        ra["phuong_phap_3"] += [f"Báo cáo theo thêm {ten} — chuẩn báo cáo riêng của thiết kế"
                                + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", ""]
    for khoa, nhan in rieng:
        if khoa not in tai_gt:
            d = _dong(khoa, nhan)
            if khoa == "so_do_thiet_ke":
                d[0] = _dong_so_do_thiet_ke_g7(d[0], so_hinh_g7(dung_hinh_g6(out_dir) if out_dir else [],
                                                                "sơ đồ thiết kế"))
            ra["phuong_phap_3"] += d
    loi = g7.get("bien_the_bao_cao") if isinstance(g7.get("bien_the_bao_cao"), dict) else {}
    for khoa, nhan, chuong in bt.get("bao_cao_tac_gia", ()):
        ten = _nhan_muc_bien_the(nhan)
        khai = _ha_dau(_gia_tri_chot(loi.get(khoa))).rstrip(".")
        if khai and khoa in bt.get("bao_cao_can_so", ()) and not re.search(TB.SO_DEM_KET_QUA_BT, khai, re.IGNORECASE):
            khai += ". " + _o_can("số người hoặc tỷ lệ theo từng nhóm cho mục này; câu không kèm số thì người đọc không "
                                  "kiểm lại được")
        ra[chuong] += [_dong_khai(ten, khai,
                                  f"{ten.lower()} — lời khai tác giả (gate_params.G7.bien_the_bao_cao.{khoa})"), ""]
    return ra


def _nhan_muc_bien_the(nhan: str) -> str:
    """Tên mục của sổ biến thể bỏ phần lời dặn PI («(vd …)», «: chi tiết», «, kèm nguồn») — cùng cách đề cương nộp."""
    return re.sub(r",?\s*kèm nguồn$", "", nhan.split(":")[0].split("(")[0]).strip()


def _ly_do_kcm_g7(out_dir: Path) -> Optional[str]:
    """Lý do biến thể KHÔNG tính cỡ mẫu (`bien_the_thiet_ke.ly_do_khong_co_mau` — một nguồn với G3/G4; 11/12/2026, YC-06):
    bản thảo tổng quan phạm vi từng in «§5 Cỡ mẫu: [CẦN CỠ MẪU TỪ G3…]» và «Cỡ mẫu kế hoạch (G3): N = 0»."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    meta = _doc_meta_g7(out_dir)
    return BTTK.ly_do_khong_co_mau(meta) or BTTK.ban_thao_g7(meta, "ly_do_khong_co_mau")


def _cau_gia_thuyet_g7(out_dir: Path) -> Optional[str]:
    """Biến thể mô tả không kiểm định (có lý do không tính cỡ mẫu) ⇒ nói thẳng không đặt giả thuyết thống kê — câu
    «Chúng tôi giả thuyết rằng …» từng nhận lời «Không áp dụng» thành câu sai ngữ pháp (11/12/2026, YC-06)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    meta = _doc_meta_g7(out_dir)
    if GC.resolve_design_code(Path(out_dir))[0] == "qualitative":
        # 24/12/2026: bài định tính từng in «ước lượng các chỉ số theo độ chính xác định trước, không kiểm định …»
        return "Nghiên cứu định tính tìm hiểu trải nghiệm và ý nghĩa, không đặt giả thuyết thống kê."
    if BTTK.ban_thao_g7(meta, "cau_gia_thuyet"):
        return BTTK.ban_thao_g7(meta, "cau_gia_thuyet")
    if not BTTK.ly_do_khong_co_mau(meta):
        # 22/12/2026 (L40): đề tài ước lượng tỷ lệ theo độ chính xác, G0 không có giả thuyết và mục tiêu/SAP nói thẳng không
        # kiểm định — khung «Chúng tôi giả thuyết rằng …» cũng sai với loại này (BTM)
        gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
        g0, g1 = (gp.get(k) if isinstance(gp.get(k), dict) else {} for k in ("G0", "G1"))
        hd = _hop_dong_sap(Path(out_dir), Path(out_dir).name)
        chu = json.dumps([g1.get("objectives"), (hd or {}).get("noi_dung")], ensure_ascii=False)
        if not (_gia_tri_chot(g0.get("hypothesis_h0")) or _gia_tri_chot(g0.get("hypothesis_h1"))) and re.search(
                r"không kiểm định giả thuyết", unicodedata.normalize("NFC", chu), re.IGNORECASE):
            return "Nghiên cứu ước lượng các chỉ số theo độ chính xác định trước, không kiểm định giả thuyết định trước."
        # 24/12/2026 (đọc bài dự báo): H0/H1 ghi «Không áp dụng — …» từng thành «Chúng tôi giả thuyết rằng không áp dụng …»
        if any(re.match(r"\s*không áp dụng", unicodedata.normalize("NFC", str(g0.get(k) or "")), re.IGNORECASE)
               for k in ("hypothesis_h1", "hypothesis_h0")):
            du_bao = str(g1.get("design") or meta.get("design_code") or "").strip().lower().startswith("prediction")
            return ("Nghiên cứu phát triển mô hình dự báo, không kiểm định giả thuyết định trước." if du_bao else
                    "Nghiên cứu không đặt giả thuyết thống kê định trước.")
        return None
    ten = str(BTTK.tra(meta).get("ten") or "thiết kế mô tả")
    return f"{CTB.hoa_dau(ten)} là thiết kế mô tả nên không đặt giả thuyết thống kê."


def _khoi_bao_cao_ca_g7(meta: dict) -> dict:
    """Báo cáo ca lâm sàng — CARE 2013 (Gagnier 2013, PMID 24228906). 16/12/2026 (loại 3/23 của «Phạm vi mọi loại
    nghiên cứu»): khuôn bài báo của mã chuỗi cắt ngang không có chỗ cho phần trình bày ca (thông tin người bệnh, khám,
    dòng thời gian, chẩn đoán, can thiệp, theo dõi) nên K18 báo CARE 4–10a, 12, 13 thiếu dù G1 đã khai đủ khối biến thể.

    Gợi ý tiêu đề: CARE 1–2 (chữ «báo cáo ca» + hiện tượng quan tâm nhất; 2–5 từ khoá) — tiêu đề là lời tác giả. Tóm tắt
    (CARE 3a): dòng «Điều ca này bổ sung» chép lý do báo cáo của G1. Giới thiệu (CARE 4): lý do báo cáo kèm y văn. Phương
    pháp (§3e): chuẩn CARE và đồng ý công bố của người bệnh (CARE 13). Kết quả — Trình bày ca (CARE 5–10a): mỗi mục sổ
    `muc_tai_trinh_bay_ca` PI đã khai, nhãn bỏ phần lời dặn; số đo theo mốc ở bảng dòng thời gian của G6. Kết quả/Bàn
    luận: lời khai tác giả `gate_params.G7.bien_the_bao_cao` theo `bao_cao_tac_gia` của sổ (quan điểm người bệnh đã chia
    sẻ — CARE 12; bài học chính — CARE 11d). Mục vắng ⇒ ô [CẦN] cùng dòng nhãn (K18 vẫn báo thiếu); biến thể khác ⇒
    rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("goi_y_tieu_de", "tom_tat", "gioi_thieu", "phuong_phap_3", "ket_qua",
                                "ban_luan_ap_dung")}
    ma = BTTK.ma_bien_the(meta)
    if ma != "case_report":
        return ra
    bt = BTTK.BIEN_THE[ma]
    k = BTTK.khoi(meta) or {}
    nhan = dict(bt.get("muc", ()))
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}

    def _dong(khoa: str) -> list:
        ten = _nhan_muc_bien_the(nhan[khoa])
        return [_dong_khai(ten, _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."), ten.lower() + " (khối biến thể G1)"),
                ""]

    ra["goi_y_tieu_de"].append("> *(báo cáo ca — CARE 2013 mục 1: tiêu đề có chữ «báo cáo ca» và hiện tượng quan tâm "
                               "nhất; mục 2: 2–5 từ khoá nêu các yếu tố then chốt của ca)*  ")
    ly_do = _ha_dau(_gia_tri_chot(k.get("ly_do_bao_cao"))).rstrip(".")
    ra["tom_tat"] += [f"**Điều ca này bổ sung:** {ly_do}.  " if ly_do else
                      "**Điều ca này bổ sung:** " + _o_can("ca này bổ sung điều gì cho y văn (CARE 2013 mục 3a)")
                      + "  ", ""]
    for khoa in bt.get("muc_tai_tong_quan", ()):
        ra["gioi_thieu"] += [x.replace("*", "") for x in _dong(khoa)]
    ra["phuong_phap_3"] += [f"**§3e Phương pháp riêng của thiết kế — {bt['ten']}:**  ", ""]
    for chuan, nguon in chuan_bien_the_ban_thao("cross_sectional", ma):
        ra["phuong_phap_3"] += [f"Báo cáo theo {chuan} — chuẩn báo cáo riêng của thiết kế"
                                + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", ""]
    for khoa in bt.get("muc_tai_dao_duc", ()):
        ra["phuong_phap_3"] += _dong(khoa)
    ra["ket_qua"] += ["**Trình bày ca (CARE 2013 mục 5–10):**  ", ""]
    for khoa in bt.get("muc_tai_trinh_bay_ca", ()):
        ra["ket_qua"] += _dong(khoa)
    loi = g7.get("bien_the_bao_cao") if isinstance(g7.get("bien_the_bao_cao"), dict) else {}
    for khoa, nhan_tg, chuong in bt.get("bao_cao_tac_gia", ()):
        ten = _nhan_muc_bien_the(nhan_tg)
        gia_tri = _ha_dau(_gia_tri_chot(loi.get(khoa))).rstrip(".")
        ra[chuong] += [_dong_khai(ten, gia_tri,
                                  f"{ten.lower()} — lời khai tác giả (gate_params.G7.bien_the_bao_cao.{khoa})"), ""]
    return ra


def _khoi_delphi_g7(meta: dict) -> dict:
    """Đồng thuận chuyên gia Delphi — ACCORD 2024 (Gattrell 2024, PMID 38261576). 16/12/2026 (loại 4/23 của «Phạm vi
    mọi loại nghiên cứu»): khuôn bài báo của mã chuỗi cắt ngang không có chỗ cho các mục phương pháp đồng thuận (ban
    điều hành, chọn và mời thành viên, xây dựng mục, định nghĩa đồng thuận, phản hồi giữa vòng, ẩn danh…) nên K18 báo
    ACCORD M1–M21 thiếu dù G1 đã khai đủ khối biến thể.

    Gợi ý tiêu đề: ACCORD T1 (tên phương pháp đồng thuận) — tiêu đề là lời tác giả. Giới thiệu (ACCORD I1, I2): mục sổ
    `muc_tai_tong_quan` và `muc_tai_cau_hoi`. Phương pháp (§3e): chuẩn ACCORD và MỌI mục còn lại của sổ, nhãn bỏ phần lời
    dặn PI; mục vắng ⇒ ô [CẦN]. Kết quả/Bàn luận: lời khai tác giả `gate_params.G7.bien_the_bao_cao` theo
    `bao_cao_tac_gia` của sổ (R1 thời gian thực hiện, R2 sai khác đề cương, R5 mục sửa/bỏ, D2 đối chiếu y văn). Biến thể
    khác ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {k: [] for k in ("goi_y_tieu_de", "gioi_thieu", "phuong_phap_3", "ket_qua", "ban_luan_ap_dung")}
    ma = BTTK.ma_bien_the(meta)
    if ma != "consensus_delphi":
        return ra
    bt = BTTK.BIEN_THE[ma]
    k = BTTK.khoi(meta) or {}
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}

    def _dong(khoa: str, nhan: str) -> list:
        ten = _nhan_muc_bien_the(nhan)
        return [_dong_khai(ten, _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."), ten.lower() + " (khối biến thể G1)"),
                ""]

    ra["goi_y_tieu_de"].append("> *(nghiên cứu đồng thuận — ACCORD 2024 mục T1: tiêu đề nêu đây là nghiên cứu đồng "
                               "thuận và tên phương pháp, vd «Delphi cải biên»)*  ")
    tai_gt = {*bt.get("muc_tai_tong_quan", ()), *bt.get("muc_tai_cau_hoi", ())}
    for khoa, nhan in bt.get("muc", ()):
        if khoa in tai_gt:
            ra["gioi_thieu"] += [x.replace("*", "") for x in _dong(khoa, nhan)]
    ra["phuong_phap_3"] += [f"**§3e Phương pháp riêng của thiết kế — {bt['ten']}:**  ", ""]
    for chuan, nguon in chuan_bien_the_ban_thao("cross_sectional", ma):
        ra["phuong_phap_3"] += [f"Báo cáo theo {chuan} — chuẩn báo cáo riêng của thiết kế"
                                + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", ""]
    for khoa, nhan in bt.get("muc", ()):
        if khoa not in tai_gt:
            ra["phuong_phap_3"] += _dong(khoa, nhan)
    loi = g7.get("bien_the_bao_cao") if isinstance(g7.get("bien_the_bao_cao"), dict) else {}
    for khoa, nhan_tg, chuong in bt.get("bao_cao_tac_gia", ()):
        ten = _nhan_muc_bien_the(nhan_tg)
        gia_tri = _ha_dau(_gia_tri_chot(loi.get(khoa))).rstrip(".")
        ra[chuong] += [_dong_khai(ten, gia_tri,
                                  f"{ten.lower()} — lời khai tác giả (gate_params.G7.bien_the_bao_cao.{khoa})"), ""]
    return ra


def _khoi_mr_g7(out_dir: Path, meta: dict) -> dict:
    """Ngẫu nhiên Mendel hai mẫu — 10/12/2026, trọn vòng `cat_ngang_mr` (YC-06): bản thảo thiếu STROBE-MR 2021 mục 3,
    4d, 5, 10d, 16b dù G1 đã khai đủ khối biến thể — khuôn của mã chuỗi cắt ngang không có chỗ cho ba giả định biến
    công cụ, nguồn hai mẫu và cách đánh giá phơi nhiễm.

    Giới thiệu: một câu nêu ngẫu nhiên Mendel chỉ ước tính nhân quả dưới ba giả định (đặc tính của thiết kế — STROBE-MR
    3). Phương pháp: mỗi mục sổ biến thể PI đã khai (`gate_params.G1.bien_the_thiet_ke`, cùng nguồn đề cương nộp in ở
    4.x; nhãn bỏ phần lời dặn) và câu đánh giá phơi nhiễm/kết cục chép khái niệm + công cụ đo của ma trận mục tiêu–biến
    (STROBE-MR 4d). Kết quả: nguồn hai mẫu (quần thể, tổ tiên, chồng lấn — STROBE-MR 10d) chép lời khai G1. Bàn luận:
    câu diễn giải nhân quả có điều kiện (STROBE-MR 16b). Mục vắng ⇒ ô [CẦN]; biến thể khác ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

    ra: dict = {"gioi_thieu": [], "phuong_phap_3": [], "ket_qua": [], "ban_luan_han_che": []}
    ma = BTTK.ma_bien_the(meta)
    if ma != "mendelian_randomization":
        return ra
    bt = BTTK.BIEN_THE[ma]
    k = BTTK.khoi(meta) or {}
    ra["gioi_thieu"] += ["Ngẫu nhiên Mendel chỉ ước tính hiệu ứng nhân quả dưới ba giả định biến công cụ (liên quan, "
                         "độc lập, loại trừ — xem Phương pháp); giả định bị vi phạm thì ước lượng lệch.  ", ""]
    ra["phuong_phap_3"] += [f"**§3e Phương pháp riêng của thiết kế — {bt['ten']}:**  ", ""]
    for chuan, nguon in chuan_bien_the_ban_thao("cross_sectional", ma):
        ra["phuong_phap_3"] += [f"Báo cáo theo thêm {chuan} — chuẩn báo cáo riêng của thiết kế"
                                + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", ""]
    for khoa, nhan in bt.get("muc", ()):
        ten_muc = _nhan_muc_bien_the(nhan)
        ra["phuong_phap_3"] += [_dong_khai(ten_muc, _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."),
                                           ten_muc.lower() + " (khối biến thể G1)"), ""]
    dong, _loi = MT.doc_ma_tran(Path(out_dir))

    def _kn(vai: str) -> str:
        r = next((r for r in dong or [] if r.get("vai_tro") == vai and str(r.get("khai_niem") or "").strip()), None)
        if not r:
            return ""
        cc = str(r.get("cong_cu") or "").strip()
        return f"{_ha_dau(str(r['khai_niem']).strip())} (`{r.get('bien')}`" + (f"; {cc}" if cc else "") + ")"

    x_, y_ = _kn("phoi_nhiem"), _kn("ket_cuc_chinh")
    ra["phuong_phap_3"] += [_dong_khai("Đánh giá phơi nhiễm và kết cục",
                                       f"phơi nhiễm là {x_}; kết cục là {y_}" if x_ and y_ else "",
                                       "khái niệm và cách đo của phơi nhiễm, kết cục (ma trận mục tiêu–biến)"), ""]
    # Bảo vệ dữ liệu cá nhân (K18 Việt Nam DLCN — Luật 91/2025/QH15): bộ máy G6 của biến thể chỉ nhận cột β/SE theo
    # SNP (`mo_hinh_mr`), tức thống kê tóm tắt — nêu đúng điều đó thay cho câu mã hoá/khử định danh của dữ liệu cá nhân
    ra["phuong_phap_3"] += ["*Bảo vệ dữ liệu cá nhân:* bộ dữ liệu phân tích chỉ gồm thống kê tóm tắt theo SNP (β và sai "
                            "số chuẩn) của hai GWAS, đã khử định danh, không có dữ liệu ở mức cá nhân.  ", ""]
    ra["ket_qua"] += [_dong_khai("Hai mẫu GWAS — quần thể, tổ tiên, chồng lấn mẫu",
                                 _ha_dau(_gia_tri_chot(k.get("nguon_du_lieu"))).rstrip("."),
                                 "nguồn dữ liệu của hai mẫu (khối biến thể G1)"), ""]
    ra["ban_luan_han_che"] += ["Diễn giải nhân quả thận trọng: ước lượng chỉ là hiệu ứng nhân quả khi ba giả định biến "
                               "công cụ thoả; các giả định này không kiểm định trực tiếp được, nên MR-Egger và trung vị "
                               "có trọng số được đặt cạnh IVW.  ", ""]
    return ra


def _khoi_giai_thua_g7(meta: dict) -> dict:
    """Thử nghiệm ngẫu nhiên giai thừa 2 × 2 — 17/12/2026 (loại 13/23, trọn vòng `rct_giai_thua`): bản thảo thiếu phần
    mở rộng CONSORT giai thừa 2023 (Kahan 2023, PMID 38051324) — khuôn RCT hai nhánh không nói lý do chọn thiết kế
    giai thừa (mục 2a), giả định về tương tác khi tính cỡ mẫu (7a), cách phân tích «at the margins» và xử lý tương tác
    (12a), cũng không bàn giới hạn diễn giải khi có tương tác (20).

    Phương pháp: chép NGUYÊN VĂN các mục G1 đã khoá (`gate_params.G1.bien_the_thiet_ke`: lý do giai thừa, giả định
    tương tác, đích ước lượng, ngẫu nhiên hoá) — không tự viết lại thiết kế. Bàn luận: giới hạn diễn giải hiệu ứng
    chính khi có tương tác (Montgomery 2003, PMID 14633287). Biến thể khác ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {"phuong_phap_3": [], "ban_luan_han_che": []}
    if BTTK.ma_bien_the(meta) != "factorial_rct":
        return ra
    k = BTTK.khoi(meta)
    for khoa, nhan in (("ly_do_giai_thua", "Lý do chọn thiết kế giai thừa (CONSORT giai thừa 2023 mục 2a)"),
                       ("yeu_to_muc", "Hai yếu tố và các mức"),
                       ("ngau_nhien_giai_thua", "Ngẫu nhiên hoá vào bốn nhóm điều trị (mục 8–10)"),
                       ("so_sanh_chinh", "Các so sánh chính"),
                       ("gia_dinh_tuong_tac", "Giả định về tương tác khi thiết kế và tính cỡ mẫu (mục 7a)"),
                       ("dich_uoc_luong", "Đích ước lượng và cách phân tích (mục 12a)")):
        v = k.get(khoa)
        if isinstance(v, str) and v.strip():
            ra["phuong_phap_3"] += [f"*{nhan}:* {_loi_van(v)}  ", ""]
    ra["ban_luan_han_che"] += [
        "Giới hạn của thiết kế giai thừa: hiệu ứng chính của mỗi yếu tố là hiệu ứng TRUNG BÌNH qua hai mức của yếu tố "
        "kia theo đúng tỷ lệ phân bổ của nghiên cứu; nếu thực hành chỉ dùng một yếu tố đơn lẻ và hai yếu tố có tương "
        "tác thì hiệu ứng chính không trùng với hiệu ứng khi dùng riêng (Montgomery 2003). Cỡ mẫu tính cho hiệu ứng "
        "chính nên không đủ lực để phát hiện tương tác cùng cỡ, và KTC rộng của số hạng tương tác không chứng minh "
        "hai yếu tố độc lập; hiệu ứng trong từng tầng được báo để người đọc tự đánh giá.  ", ""]
    return ra


def _khoi_di_truyen_g7(meta: dict, out_dir: Optional[Path] = None, da_viet: str = "") -> dict:
    """Nghiên cứu liên quan di truyền — 17/12/2026 (loại 12/23, trọn vòng `benh_chung_di_truyen`): bản thảo thiếu phần
    bổ sung STREGA 2009 ở Phương pháp (mục 8b chất lượng định kiểu gen, 12f cân bằng Hardy–Weinberg, 12g không suy
    luận kiểu gen) và K18 Việt Nam DLCN cho dữ liệu di truyền — khuôn bệnh–chứng viết cho phơi nhiễm hỏi bằng phỏng
    vấn, không nói gì về xét nghiệm gen.

    Phương pháp chép NGUYÊN VĂN các mục G1 đã khoá; bảo vệ dữ liệu di truyền chép từ quy trình dữ liệu đã chốt. 26/12/2026:
    bản cũ in sẵn «5% số mẫu chạy lặp mù», «không trả kết quả di truyền cho từng cá nhân», «ca và chứng đã ghép theo dân
    tộc» cho mọi đề tài, kể cả đề tài không làm các việc đó. Bàn luận: giới hạn của liên quan một biến thể (mất cân bằng
    liên kết, phân tầng quần thể còn sót — Price 2006, PMID 16862161) và chiều của sai lệch, viết có điều kiện; tác giả
    đã bàn chiều của lỗi định kiểu gen (`da_viet`, lời Hạn chế) thì không thêm câu thứ hai. Biến thể khác ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {"phuong_phap_3": [], "ban_luan_han_che": [], "ket_qua": []}
    if BTTK.ma_bien_the(meta) != "genetic_association":
        return ra
    # 17/12/2026 (STREGA 2009 Bảng 1 — K18 chặn): chép NGUYÊN VĂN các mục G1 đã khoá thay vì tự viết lại thiết kế —
    # mục 3 (báo cáo đầu tiên hay nhân rộng), 8b (nguồn DNA, nền tảng, nơi làm, tỷ lệ lỗi/gọi được, lô), 12i (nhiều
    # so sánh), 12j (quan hệ họ hàng)
    k = BTTK.khoi(meta)
    for khoa, nhan in (("bao_cao_dau_hay_nhan_rong", "Báo cáo đầu tiên hay nhân rộng (STREGA 2009 mục 3)"),
                       ("dinh_kieu_gen", "Phương pháp định kiểu gen (STREGA 2009 mục 8b)"),
                       ("hardy_weinberg", "Cân bằng Hardy–Weinberg (STREGA 2009 mục 12f)"),
                       ("suy_luan_kieu_gen", "Suy luận kiểu gen và đơn bội (STREGA 2009 mục 12g)"),
                       ("nhieu_so_sanh", "Nhiều so sánh và dương tính giả (STREGA 2009 mục 12i)"),
                       ("quan_he_ho_hang", "Quan hệ họ hàng giữa các đối tượng (STREGA 2009 mục 12j)")):
        v = k.get(khoa)
        if isinstance(v, str) and v.strip():
            ra["phuong_phap_3"] += [f"*{nhan}:* {_loi_van(v)}  ", ""]
    # mục 16d (kết quả hiệu chỉnh nhiều so sánh): chỉ nêu khi G1 đã khai cách xử lý (mục 12i) — không tự bịa
    if isinstance(k.get("nhieu_so_sanh"), str) and k["nhieu_so_sanh"].strip():
        ra["ket_qua"].append(
            "Xử lý nhiều so sánh (STREGA 2009 mục 16d): theo kế hoạch đã nêu ở Phương pháp (mục 12i), kết quả của mọi "
            "mô hình di truyền đã chạy — cộng tính, trội, lặn và kiểu gen hai bậc tự do — được báo "
            "cáo ở phần Kết cục chính, kể cả mô hình không có ý nghĩa thống kê.  ")
    qt = _quy_trinh_du_lieu_g7(out_dir) if out_dir else {}
    bao_ve = [str(qt.get(x) or "").strip(" .") for x in ("an_danh", "huy_bang_noi")]
    ra["phuong_phap_3"] += [_dong_khai("Bảo vệ dữ liệu di truyền, là dữ liệu cá nhân nhạy cảm",
                                       _ha_dau(". ".join(x for x in bao_ve if x)),
                                       "cách mã hoá, người giữ bảng nối mã và hạn huỷ (quy trình dữ liệu đã chốt)"), ""]
    ra["ban_luan_han_che"] += [
        "Diễn giải thận trọng: liên quan của một biến thể không nói về cơ chế nhân quả ở mức phân tử — biến thể được "
        "báo có thể chỉ là chỉ điểm của một biến thể gây bệnh ở gần do mất cân bằng liên kết, và phân tầng quần thể "
        "còn sót có thể sinh liên quan giả (Price 2006).  "]
    if not re.search(r"định kiểu gen[^.]*(?:về phía|theo cả hai (?:chiều|hướng))", da_viet):
        ra["ban_luan_han_che"].append(
            "Chiều của sai lệch: lỗi định kiểu gen xảy ra như nhau ở hai nhóm thì kéo ước lượng về phía giá trị không, "
            "còn lỗi khác nhau giữa hai nhóm có thể lệch theo cả hai chiều; nếu tần số alen của nhóm chứng cao hơn quần "
            "thể sinh ra ca thì tỷ số chênh bị ước lượng thấp.  ")
    ra["ban_luan_han_che"].append("")
    return ra


def _khoi_sinh_thai_g7(meta: dict) -> dict:
    """Nghiên cứu sinh thái — 17/12/2026 (loại 11/23, trọn vòng `cross_sectional_sinh_thai`): bản thảo thiếu K18 Việt
    Nam DLCN và STROBE 2007 mục 20 (giới hạn suy nhân quả) — khuôn cắt ngang viết cho dữ liệu cá thể (mã hoá, khử định
    danh người tham gia) và giới hạn «cùng thời điểm» của khảo sát cắt ngang.

    Phương pháp: câu bảo vệ dữ liệu cá nhân đúng với thiết kế — đơn vị phân tích là khu vực, bộ máy G6
    (`mo_hinh_sinh_thai`) chỉ nhận số liệu gộp mỗi khu vực một dòng, nên dữ liệu là ẩn danh theo cấu trúc (Luật
    91/2025/QH15). Bàn luận: giới hạn suy nhân quả của dữ liệu gộp (Greenland & Robins 1994, PMID 8178788). Biến thể
    khác ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ra: dict = {"phuong_phap_3": [], "ban_luan_han_che": []}
    if BTTK.ma_bien_the(meta) != "ecological":
        return ra
    # 26/12/2026: không in sẵn «nhóm nghiên cứu không truy cập dữ liệu cá nhân» — nhóm có thể tự gộp từ hồ sơ; điều chắc
    # chắn là bộ dữ liệu phân tích chỉ có số gộp
    ra["phuong_phap_3"] += ["*Bảo vệ dữ liệu cá nhân:* bộ dữ liệu phân tích chỉ gồm số liệu gộp theo khu vực (số ca, dân "
                            "số theo tuổi–giới, mức phơi nhiễm của khu vực), đã ẩn danh, không gắn với người nào.  ", ""]
    ra["ban_luan_han_che"] += ["Diễn giải thận trọng: dữ liệu gộp theo khu vực không cho suy luận nhân quả — liên quan "
                               "giữa khu vực có thể do nhiễu cấp khu vực còn sót, và trình tự thời gian giữa phơi nhiễm "
                               "và kết cục, nếu có, chỉ đúng ở mức khu vực, không ở từng người "
                               "(Greenland & Robins 1994).  ", ""]
    return ra


def _khoi_tong_quan_bien_the_g7(out_dir: Path, meta: dict, g7: dict) -> dict:
    """Biến thể của chuỗi tổng quan hệ thống (tổng quan ô…) — 10/12/2026, trọn vòng `sr_ma_tong_quan_o` (YC-06): bản
    thảo tổng quan ô thiếu PRIOR 2022 mục 5a, 5b, 8b, 9b, 9c, 11b, 13, 14, 17, 18a, 18b dù G1 đã khai đủ khối biến thể —
    G7 chưa chép khối đó (các biến thể RCT/thuần tập có khối riêng: bắt chéo, bậc thang, TREND…).

    Phương pháp (§3 riêng thiết kế): mỗi mục sổ biến thể PI đã khai ở `gate_params.G1.bien_the_thiet_ke` (cùng nguồn
    đề cương nộp in ở 4.x), nhãn bỏ phần lời dặn; mục vắng ⇒ ô [CẦN]. Kèm dòng chuẩn báo cáo riêng của biến thể.
    Kết quả: chồng lấn nghiên cứu gốc chép từ tóm tắt G6 hợp lệ (`dac_thu.chong_lan` — CCA, Pieper 2014) và phân bố
    nguy cơ sai lệch của nghiên cứu gốc đếm từ cột RoB của bảng đặc điểm từng nghiên cứu G6 (`hinh_g6.TIEN_TO_ROB`);
    tổng quan ô thêm mức chất lượng của TỪNG tổng quan — lời khai tác giả `gate_params.G7.review_quality_ratings`
    (phán đoán của người đánh giá AMSTAR 2/ROBIS, máy không chấm thay). Biến thể không thuộc chuỗi tổng quan ⇒ rỗng."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415
    import hinh_g6 as HG6  # noqa: PLC0415

    ra: dict = {"phuong_phap_3": [], "ket_qua": [], "gioi_thieu": []}
    ma = BTTK.ma_bien_the(meta)
    bt = BTTK.BIEN_THE.get(ma) or {}
    if "sr_ma" not in bt.get("ma_chuoi", ()):
        return ra
    k = BTTK.khoi(meta)
    chuan = chuan_bien_the_ban_thao("sr_ma", ma)
    # 11/12/2026 (YC-06, PRISMA-ScR mục 4): câu hỏi theo khung PCC nêu ở mục tiêu (Giới thiệu), không chỉ ở Phương pháp
    # 11/12/2026 (YC-06, PRISMA-NMA mục 3 — lượt trọn vòng 5): lý do PHẢI dùng thiết kế này (vd vì sao cần gộp mạng
    # lưới) nêu ở Giới thiệu — chép nguyên lời khai `G1.design_rationale` khi biến thể khai cờ
    if bt.get("ly_do_thiet_ke_tai_gioi_thieu"):
        g1_bt = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
        ra["gioi_thieu"] += [_dong_khai("Lý do chọn thiết kế", _gia_tri_chot(g1_bt.get("design_rationale")).rstrip("."),
                                        "lý do cần " + str(bt.get("ten") or "thiết kế này") + " (G1.design_rationale)")
                             .replace("*", ""), ""]
    for khoa, nhan in bt.get("muc", ()):
        if khoa in bt.get("muc_tai_cau_hoi", ()):
            ra["gioi_thieu"] += [_dong_khai(_nhan_muc_bien_the(nhan), _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."),
                                            _nhan_muc_bien_the(nhan).lower() + " (khối biến thể G1)").replace("*", ""),
                                 ""]
    ra["phuong_phap_3"] += [f"**§3e Phương pháp riêng của thiết kế — {bt['ten']}:**  ", ""]
    for ten, nguon in chuan:
        ra["phuong_phap_3"] += [f"Báo cáo theo thêm {ten} — chuẩn báo cáo riêng của thiết kế"
                                + (f" ({nguon})" if nguon else "") + " — bảng kiểm ở Phụ lục.  ", ""]
    for khoa, nhan in bt.get("muc", ()):
        ten_muc = _nhan_muc_bien_the(nhan)
        ra["phuong_phap_3"] += [_dong_khai(ten_muc, _ha_dau(_gia_tri_chot(k.get(khoa))).rstrip("."),
                                           ten_muc.lower() + " (khối biến thể G1)"), ""]
    g6 = doc_tom_tat_g6_hop_le(out_dir)
    tt = g6.get("tom_tat") if g6.get("hop_le") else None
    tt = tt if isinstance(tt, dict) else {}
    dt = tt.get("dac_thu") if isinstance(tt.get("dac_thu"), dict) else {}
    cl = dt.get("chong_lan") if isinstance(dt.get("chong_lan"), dict) else {}
    bd = tt.get("bang_dac_diem_nghien_cuu") if isinstance(tt.get("bang_dac_diem_nghien_cuu"), dict) else {}
    nhan_cot = {str(c.get("bien")): str(c.get("nhan") or c.get("bien")) for c in bd.get("cot") or []
                if isinstance(c, dict)}
    dong: list = []
    if isinstance(cl.get("cca_pct"), (int, float)):
        theo = "; ".join(f"{nhan_cot.get(str(x.get('cot')), str(x.get('cot')))}: {x.get('so_nghien_cuu')}"
                         for x in cl.get("theo_tong_quan") or [] if isinstance(x, dict))
        dong += [f"*Mức độ chồng lấn nghiên cứu gốc giữa các tổng quan:* {cl.get('so_tong_quan')} tổng quan chứa "
                 f"{cl.get('so_nghien_cuu_goc')} nghiên cứu gốc duy nhất với {cl.get('tong_luot_dua_vao')} lượt đưa "
                 f"vào; CCA = {so_viet(round(float(cl['cca_pct']), 1))}% (mức «{cl.get('muc')}» — {cl.get('nguon')})"
                 + (f"; số nghiên cứu gốc theo từng tổng quan — {theo}" if theo else "")
                 + f"; ma trận trích dẫn là các cột «có trong» của bảng đặc điểm từng nghiên cứu. {NHAN_DOI_CHIEU_G6}  ",
                 ""]
    cot_rob = [b for b in nhan_cot if b.lower().startswith(HG6.TIEN_TO_ROB)]
    if cot_rob:
        dem: dict = {}
        for d in bd.get("dong") or []:
            v = ((d or {}).get("gia_tri") or {}).get(cot_rob[0]) if isinstance(d, dict) else None
            if v not in (None, ""):
                dem[str(v)] = dem.get(str(v), 0) + 1
        if dem:
            c0 = cot_rob[0].lower()
            cong_cu = "QUADAS" if c0.startswith("quadas") else ("RoB 2" if c0.startswith("rob2") else cot_rob[0])
            dong += [f"*Bảng nguy cơ sai lệch của các nghiên cứu gốc ({cong_cu}):* "
                     + "; ".join(f"{m} {n}" for m, n in dem.items())
                     + f" trên {sum(dem.values())} nghiên cứu gốc (cột «{nhan_cot[cot_rob[0]]}» của bảng đặc điểm "
                     f"từng nghiên cứu). {NHAN_DOI_CHIEU_G6}  ", ""]
    if ma == "umbrella_review":
        dong += [_dong_khai("Bảng đánh giá chất lượng (AMSTAR 2 hoặc ROBIS) của từng tổng quan",
                            _gia_tri_chot(g7.get("review_quality_ratings")).rstrip("."),
                            "mức chất lượng AMSTAR 2/ROBIS của từng tổng quan đưa vào, do người đánh giá khai "
                            "(gate_params.G7.review_quality_ratings)"), ""]
    if BTTK.khong_gop_dinh_luong(meta):
        dong += _ket_qua_ban_do_g7(bd, nhan_cot)
    if dong:
        ra["ket_qua"] += ["**Kết quả riêng của thiết kế (" + ", ".join(t for t, _n in chuan) + "):**  ", *dong]
    return ra


def _ket_qua_ban_do_g7(bd: dict, nhan_cot: dict) -> list:
    """Kết quả riêng của tổng quan phạm vi (11/12/2026, YC-06 — PRISMA-ScR 2018, Tricco 2018, PMID 30178033): mục 17
    (số nguồn qua từng bước kèm lý do loại — chỉ chỗ đã báo cáo), mục 21 (kết quả lập bản đồ theo câu hỏi và mục tiêu)
    và mục 27 (nguồn tài trợ của các nguồn đưa vào — ĐẾM từ cột tài trợ của bảng đặc điểm từng nguồn G6, như phân bố
    nguy cơ sai lệch ở trên; không có cột ⇒ ô [CẦN], máy không suy)."""
    ra = ["*Số nguồn qua từng bước:* số nguồn được sàng lọc, đánh giá đủ điều kiện và đưa vào ở từng bước, kèm lý do "
          "loại ở mỗi bước, báo cáo ở phần Tuyển chọn và sơ đồ luồng.  ", "",
          "*Kết quả lập bản đồ theo câu hỏi và mục tiêu của tổng quan:* mục tiêu chính ở phần Kết cục chính (bản đồ chứng "
          "cứ, bảng chéo, ô không có nguồn là khoảng trống chứng cứ), các mục tiêu còn lại ở phần Kết cục phụ. Mỗi bảng "
          "ứng với một mục tiêu và câu hỏi đã nêu ở phần Giới thiệu.  ", ""]
    cot = next((b for b, n in nhan_cot.items() if re.search(r"tài trợ|kinh phí|funding", n, re.I)), None)
    dem: dict = {}
    for d in (bd.get("dong") or []) if cot else []:
        v = ((d or {}).get("gia_tri") or {}).get(cot) if isinstance(d, dict) else None
        if v not in (None, ""):
            dem[str(v)] = dem.get(str(v), 0) + 1
    if dem:
        ra += ["*Nguồn tài trợ của các nguồn bằng chứng được đưa vào:* "
               + "; ".join(f"{m} {n}" for m, n in dem.items())
               + f" trên {sum(dem.values())} nguồn (cột «{nhan_cot[cot]}» của bảng đặc điểm từng nguồn). "
               f"{NHAN_DOI_CHIEU_G6}  ", ""]
    else:
        ra += ["*Nguồn tài trợ của các nguồn bằng chứng được đưa vào:* "
               + _o_can("nguồn tài trợ của từng nguồn đưa vào (PRISMA-ScR mục 27) — biểu mẫu lập bản đồ chưa có biến "
                        "tài trợ") + "  ", ""]
    return ra


def _muc_de_cuong_g7(van: str, mau: str) -> list:
    """Các dòng của mục ĐẦU TIÊN có tiêu đề khớp `mau` trong đề cương nộp (tới tiêu đề kế tiếp bất kỳ cấp); không có ⇒ []."""
    dong = van.split("\n")
    dau = next((i for i, d in enumerate(dong) if re.match(r"#{1,6}\s", d) and re.search(mau, d, re.I)), None)
    if dau is None:
        return []
    cuoi = next((j for j in range(dau + 1, len(dong)) if re.match(r"#{1,6}\s", dong[j])), len(dong))
    return [d.strip() for d in dong[dau + 1:cuoi] if d.strip()]


#: con trỏ chỉ có nghĩa trong đề cương: phụ lục, số mục, số bảng, bước của pha phát triển
_CON_TRO_DE_CUONG = (
    (re.compile(r"\s*\((?:[^()]*\b)?(?:Phụ lục [A-Z]|mục \d+\.|Bảng \d+\.|toàn văn ở|bước \d)[^()]*\)"), ""),
    (re.compile(r"\s*(?:ở|tại|theo) (?:mục \d+(?:\.\d+)+|Phụ lục [A-Z]\d?|Bảng \d+(?:\.\d+)*)"), ""),
)


def _cau_de_cuong_g7(van: str, so_cau: int = 0) -> str:
    """Văn xuôi đề cương đưa vào bản thảo: bỏ chữ đậm và con trỏ nội bộ, giữ `so_cau` câu đầu (0 = tất cả); số trích
    `[n]` của đề cương thành dấu `[ĐC:n]` để `bo_sung_tltk_g7` đổi sang số của danh mục bản thảo."""
    van = van.replace("**", "")
    for mau, thay in _CON_TRO_DE_CUONG:
        van = mau.sub(thay, van)
    if so_cau:
        van = " ".join(re.split(r"(?<=[.])\s+(?=[A-ZÀ-ỸĐ])", van.strip())[:so_cau])
    return re.sub(r"\[(\d{1,3}(?:\s*[,–-]\s*\d{1,3})*)\]", r"[ĐC:\1]", van).strip()


_MUC_NHAN_DAM = re.compile(r"(?:[-*]|\d+\.)\s+\*\*(.+?)\*\*\s*(.*)")


def _muc_co_nhan_g7(dong: list, so_cau: int, them: str = "") -> list:
    """Gạch đầu dòng/danh sách số có nhãn đậm ⇒ «nhãn: `so_cau` câu đầu», cộng câu đầu tiên khớp `them` ở phần sau."""
    ra = []
    for d in dong:
        m = _MUC_NHAN_DAM.match(d)
        if m:
            nhan, sau = m.group(1).strip().rstrip(":."), m.group(2).strip().lstrip(":").strip()
            con = _cau_de_cuong_g7(f"{nhan}: {sau}" if sau else nhan, 0 if not sau else so_cau).rstrip(". ")
            nua = [c for c in re.split(r"(?<=[.])\s+(?=[A-ZÀ-ỸĐ])", sau)[so_cau:] if re.search(them, c)] if them else []
            ra.append(con + (f". {_cau_de_cuong_g7(nua[0]).rstrip('. ')}" if nua else ""))
    return ra


def _co_mau_do_luong_g7(out_dir: Path) -> str:
    """Câu cỡ mẫu cho phân tích đặc tính đo lường (COSMIN 2021 mục GM5) — số người THẬT của EFA, CFA và Cronbach ở G6."""
    ra = []
    for p in sorted(Path(out_dir).glob("G6_*_analysis_summary.json")):
        g6 = _doc_json_g7(p)
        nt = g6.get("nhan_to") if isinstance(g6.get("nhan_to"), dict) else {}
        efa, cfa = ((nt.get(k) or {}).get("n") for k in ("efa", "cfa"))
        so_cau = len(nt.get("cau") or [])
        if so_cau and type(efa) is int and type(cfa) is int:
            ra.append(f"phân tích nhân tố khám phá trên {n_viet(efa)} người và phân tích nhân tố khẳng định trên {n_viet(cfa)} "
                      f"người, với {so_cau} câu ({so_viet(round(min(efa, cfa) / so_cau, 1))} người cho mỗi câu ở nửa mẫu nhỏ hơn)")
        thang = (g6.get("bo_sung") or {}).get("thang") if isinstance(g6.get("bo_sung"), dict) else None
        n = [x["n_dung"] for x in thang.values() if isinstance(x, dict) and _la_so(x.get("alpha"))
             and type(x.get("n_dung")) is int] if isinstance(thang, dict) else []
        if n:
            ra.append("hệ số Cronbach alpha tính trên số người có đủ câu trả lời của từng thang "
                      + (f"(từ {n_viet(min(n))} đến {n_viet(max(n))} người)" if min(n) < max(n) else f"({n_viet(n[0])} người)"))
    return f"*Cỡ mẫu cho phân tích đặc tính đo lường:* {'; '.join(ra)}.  " if ra else ""


def _cau_xay_dung_mo_hinh_g7(out_dir: Path, study: str) -> str:
    """Câu dựng mô hình và kiểm giả định (CROSS 2021 mục 13b; STROBE 2007 mục 12a) — biến từ đặc tả phân tích chính đã chạy,
    cách chọn biến từ hợp đồng SAP; thiếu một trong hai ⇒ rỗng."""
    g6 = _doc_json_g7(Path(out_dir) / "G6_analysis_summary.json")
    dt = g6.get("dac_ta_phan_tich") if isinstance(g6.get("dac_ta_phan_tich"), dict) else {}
    hd = (_hop_dong_sap(out_dir, study) or {}).get("noi_dung") or {}
    bien = [str(b) for b in dt.get("covariates") or []]
    if not bien or not hd:
        return ""
    nhan = nhan_bien_g7(out_dir, study)
    ten = [re.sub(r"^Câu \d+[a-z]?\.\s*", "", _ten_bien_doc_duoc(b, nhan) or f"`{b}`").rstrip("?") for b in bien]
    sap5 = "\n".join(str(x) for x in ((hd.get("muc") or {}).get("5") or {}).get("dong") or [])
    cach = "chọn trước" + (" theo sơ đồ nhân quả (DAG)" if re.search(r"\bDAG\b|sơ đồ nhân quả", sap5) else "")
    khong_p = re.search(r"không (?:chọn|sàng lọc)[^.\n]{0,30}\bp\b[^.\n]{0,12}đơn biến", sap5, re.I)
    cau = (f"*Xây dựng mô hình:* biến hiệu chỉnh được {cach} và đưa vào mô hình chính cùng lúc"
           + (", không chọn theo giá trị p của phân tích đơn biến" if khong_p else "")
           + f", gồm: {'; '.join(_ha_chu_dau(x) for x in ten)}.")
    tt = g6.get("ordinal") if isinstance(g6.get("ordinal"), dict) else {}
    gd = _gop_mot_dong((hd.get("gia_dinh") or {}).get("nguyen_van") or "").strip(" .")
    if isinstance((tt.get("brant") or {}).get("tong"), dict):
        cau += " Giả định tỷ lệ chênh tỷ lệ được kiểm bằng kiểm định Brant và bằng tỷ số chênh theo từng ngưỡng của kết cục."
        if isinstance(tt.get("or_tung_nguong"), dict):
            cau += (" Kết quả kiểm định này không quyết định mô hình: kiểm định chính luôn là tỷ số chênh chung, và tỷ số "
                    "chênh theo từng ngưỡng luôn được trình bày kèm.")
    elif gd:
        cau += f" Giả định và độ phù hợp của mô hình được kiểm theo kế hoạch phân tích đã khoá: {_ha_dau(gd)}."
    return cau + "  "


def _khoi_bo_cau_hoi_g7(out_dir: Path, study: str) -> dict:
    """Bộ câu hỏi của khảo sát (22/12/2026, diễn tập C1a) — CROSS 2021 mục 5a, 5b, 5d, 13b; COSMIN 2021 mục GM5, CV2.

    Đề cương nộp hội đồng đã mô tả đủ (cấu trúc phiếu, pha phát triển, cách tính điểm, đánh giá đặc tính đo lường) mà bản
    thảo không có dòng nào. Chép câu của đề cương, số người lấy từ G6; mục nào đề cương không có thì bỏ, K18 báo thiếu."""
    try:
        dc = (Path(out_dir) / f"DE_CUONG_NOP_HOI_DONG_{study}.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        dc = ""
    ra: list = []
    cong_cu = _muc_de_cuong_g7(dc, r"\bBộ câu hỏi\s*$|Công cụ thu thập (?:số liệu|dữ liệu)\s*$")
    if not cong_cu:  # mục cha chỉ có mục con ⇒ thử lại đúng mục con
        cong_cu = _muc_de_cuong_g7(dc, r"\bBộ câu hỏi\s*$")
    if cong_cu:
        phan = []
        for d in cong_cu:
            m = _MUC_NHAN_DAM.match(d) if d.startswith(("- ", "* ")) else None
            if m:
                ngoac = re.match(r"\s*(\([^()]*\))", m.group(2))
                phan.append(_cau_de_cuong_g7(m.group(1).rstrip(":.") + (f" {ngoac.group(1)}" if ngoac else "")))
        mo = next((d for d in cong_cu if not d.startswith(("- ", "* ", "|")) and not re.match(r"\d+\.", d)), "")
        toan_van = re.search(r"^#{1,3}\s+PHỤ LỤC [A-Z]\d?\W+[^\n]*(?:PHIẾU KHẢO SÁT|BỘ CÂU HỎI)", dc, re.M | re.I)
        ra.append(f"*Bộ câu hỏi:* {_cau_de_cuong_g7(mo).rstrip(':. ')}" + (f": {'; '.join(phan)}" if phan else "") + "."
                  + (" Toàn văn bộ câu hỏi được cung cấp ở tài liệu bổ sung." if toan_van else "") + "  ")
        buoc = _muc_co_nhan_g7([d for d in cong_cu if re.match(r"\d+\.", d)], 1)
        bao_quat = [c for d in cong_cu for c in re.split(r"(?<=[.])\s+(?=[A-ZÀ-ỸĐ])", d) if re.search(r"\bbao quát\b", c)]
        if buoc:
            ra.append(f"*Phát triển và kiểm định trước khi thu thập mẫu chính:* {'; '.join(_ha_chu_dau(x) for x in buoc)}."
                      + (f" {_cau_de_cuong_g7(bao_quat[0])}" if bao_quat else "") + "  ")
    for tieu_de, mau, so_cau, them in (
            ("Cách tính điểm", r"Cách tính điểm", 1, ""),
            ("Đánh giá đặc tính đo lường trong mẫu nghiên cứu", r"Đánh giá đặc tính đo lường", 2, r"\b(?:CFI|RMSEA)\b")):
        muc = _muc_co_nhan_g7(_muc_de_cuong_g7(dc, mau), so_cau, them)
        if muc:
            ra.append(f"*{tieu_de}:* {'; '.join(_ha_chu_dau(x) for x in muc)}.  ")
    ra += [x for x in (_co_mau_do_luong_g7(out_dir), _cau_xay_dung_mo_hinh_g7(out_dir, study)) if x]
    return {"phuong_phap_3": ["**§3b Bộ câu hỏi và đặc tính đo lường:**  ", *[x for d in ra for x in (d, "")]] if ra else []}


def ban_luan_theo_gioi_g7(out_dir: Path, da_viet: str) -> list[str]:
    """Câu Bàn luận về phạm vi áp dụng theo giới tính (26/12/2026, SAGER 2016 B1.8), suy từ điều G6 đã làm với nam và nữ.
    Tác giả đã bàn (`da_viet` khớp chính tiêu chí K18 của mục) ⇒ []; riêng khi không so sánh được thì tác giả phải bàn
    đúng việc đó. Câu chỉ nhắc giới tính như biến hiệu chỉnh («nhiễu tồn dư do tuổi, giới») không phải lời bàn."""
    import doc_gioi_tinh as DGT  # noqa: PLC0415
    import gioi_tinh_sager as GTS  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    tg = _theo_gioi_g7(out_dir)
    da_ban = TCB.SG_KHONG_PHAN_TICH if tg.get("cach") == "khong_so" else TCB.SG_Y_NGHIA
    if not tg or re.search(da_ban, DGT.che_vai_khac(da_viet), re.IGNORECASE | re.MULTILINE):
        return []
    return ["", GTS.cau_ap_dung({**tg, "ly_do": _ha_chu_dau(_loi_van(tg.get("ly_do")))}) + "  ", ""]


def _mat_theo_doi_tu_sap_g7(out_dir: Path, study: str, meta: dict, g1: dict) -> str:
    """Câu xử lý mất theo dõi của thuần tập (STROBE 12d), cùng nguồn với đề cương nộp (`SDC.xu_ly_mat_theo_doi`): bài
    thuần tập từng không nói gì dù đề cương đã chốt (27/12/2026). Chưa chốt ⇒ chuỗi rỗng, bộ chấm chuẩn vẫn báo thiếu."""
    from types import SimpleNamespace  # noqa: PLC0415

    import hop_dong_sap as HD  # noqa: PLC0415
    import quyet_dinh_da_chot as QD  # noqa: PLC0415
    import sinh_de_cuong_nop_hoi_dong as SDC  # noqa: PLC0415

    sap = Path(out_dir) / HD.ten_sap(study)
    dong = SDC.xu_ly_mat_theo_doi(SimpleNamespace(
        thiet_ke="cohort", sap_text=sap.read_text(encoding="utf-8") if sap.is_file() else "", g1=g1,
        ma_tran=QD.ma_tran(Path(out_dir), study), meta=meta))
    cau = re.sub(r"^- Xử lý mất theo dõi:\s*", "", dong[0]).rstrip(" .") if dong else ""
    return "" if SDC.CHAM in cau else cau.replace("theo kế hoạch ở trên", "theo kế hoạch phân tích")


def khoi_chuan_bao_cao_g7(out_dir: Path, study: str, design_code: str, redcap_vars: Optional[list] = None,
                          reporting_extensions: Optional[list] = None) -> dict:
    """Dòng bản thảo cho các mục chuẩn báo cáo theo thiết kế mà K18 còn báo thiếu (22/11/2026, chiều), theo chỗ đặt:
    `tom_tat` (sau dòng tóm tắt), `gioi_thieu` (cuối §3 Mục tiêu), `phuong_phap_3` (sau khối §3 riêng thiết kế),
    `phuong_phap` (sau §6), `ket_qua` (cuối chương Kết quả), `ban_luan_han_che` (cuối §5 Hạn chế), `ban_luan_ap_dung`
    (cuối §6 Ý nghĩa). Thiết kế/chuẩn không liên quan ⇒ mọi khoá rỗng."""
    out_dir = Path(out_dir)
    meta = _doc_meta_g7(out_dir)
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g1, g2 = (gp.get(g) if isinstance(gp.get(g), dict) else {} for g in ("G1", "G2"))
    ra: dict = {k: [] for k in ("goi_y_tieu_de", "tom_tat", "gioi_thieu", "phuong_phap_3", "phuong_phap", "ket_qua",
                                "ban_luan_han_che", "ban_luan_ap_dung")}
    if any(str(x).strip().upper() == "RECORD" for x in reporting_extensions or []):
        for k, v in _khoi_record_g7(out_dir, meta, g1, g2, study).items():
            ra[k] += v
    if any(str(x).strip().upper() == "CROSS" for x in reporting_extensions or []):
        for k, v in _khoi_bo_cau_hoi_g7(out_dir, study).items():
            ra[k] += v
    # 22/11/2026: cấu phần đánh giá kinh tế (SAP §16 — chỉ có khi G1 khai economic_evaluation), mọi thiết kế
    ra["phuong_phap"] += _khoi_kinh_te_g7(out_dir, study)
    # 06/12/2026 (CHEERS 2022 mục 1, 2, 25): tiêu đề nêu đánh giá kinh tế, tóm tắt có kết quả kinh tế + phân tích bất
    # định, Kết quả nêu khác biệt do sự tham gia của người bệnh/cộng đồng
    sap16 = _sap_muc_16_g7(out_dir, study)
    if sap16 is not None:
        bia = _sap_bia_thuan_g7(sap16)  # 08/12/2026: BIA thuần — gợi ý tiêu đề riêng, không gắn mục CHEERS (G1-T8)
        ra["goi_y_tieu_de"].append("> *(có phân tích tác động ngân sách — gợi ý: tiêu đề nêu «phân tích tác động ngân "
                                   "sách» và can thiệp được đánh giá)*  " if bia else
                                   "> *(có đánh giá kinh tế — CHEERS 2022 mục 1: tiêu đề nêu «phân tích chi phí–hiệu "
                                   "quả» (hay chi phí–thoả dụng) và các can thiệp được so sánh)*  ")
        ra["tom_tat"] += _tom_tat_kinh_te_g7(out_dir, study)
        if not bia:
            ra["ket_qua"] += _cheers_25_g7(out_dir, study, meta)
    # 06/12/2026 (SRQR 2014 S1, «identifying the study as qualitative … is recommended»): đề tài hỗn hợp — tiêu đề nên
    # nêu cấu phần định tính hoặc phương pháp thu thập; tiêu đề là lời tác giả, G7 chỉ gợi ý
    if HH.khoi(meta):
        ra["goi_y_tieu_de"].append("> *(thiết kế hỗn hợp — SRQR 2014 S1: tiêu đề nên nêu cấu phần định tính hoặc cách "
                                   "tiếp cận, phương pháp thu thập, vd «kèm phỏng vấn sâu»)*  ")
    # 24/12/2026: mọi thiết kế có phân tích thăm dò mang p — Hạn chế phải nói nhiều phép so sánh chưa hiệu chỉnh
    da_ban = ban_luan_tu_dien_giai_g7(out_dir, study) or {}
    ra["ban_luan_han_che"] += han_che_da_so_sanh_g7(out_dir, da_ban.get("han_che"))
    # 25/12/2026 (đọc bài chuỗi ca tự đối chứng): đoạn Điểm mạnh ghi «phơi nhiễm phụ thuộc biến cố được kiểm bằng cửa sổ
    # trước phơi nhiễm» nên máy tưởng tác giả đã bàn, và Hạn chế im lặng dù phép kiểm bác bỏ giả định (p = 0,012)
    da_viet = " ".join(str(da_ban[k]) for k in ("phat_hien", "han_che", "ham_y") if da_ban.get(k))
    ra["ban_luan_han_che"] += (
        han_che_do_nhay_g7(out_dir, study, da_viet) + han_che_gia_dinh_g7(out_dir, da_viet)
        + han_che_phan_nhom_g7(out_dir, da_viet))
    if design_code not in ("rct", "sr_ma", "qualitative"):
        ra["ban_luan_han_che"] += han_che_thieu_ket_cuc_g7(out_dir, study, da_ban.get("han_che"))
        g6_hl = doc_tom_tat_g6_hop_le(Path(out_dir))
        ra["ban_luan_han_che"] += han_che_theo_doi_ngan_g7(
            g6_hl["tom_tat"] if g6_hl.get("hop_le") else None, g1, nhan_bien_g7(out_dir, study), da_viet)
    if design_code == "rct":  # phần mở rộng CONSORT cho thử nghiệm cụm / không kém hơn
        ra["ban_luan_han_che"] += han_che_lech_itt_g7(out_dir, study)
        ra["ban_luan_han_che"] += han_che_hao_hut_g7(out_dir, study, da_ban.get("han_che"))
        g3 = gp.get("G3") if isinstance(gp.get("G3"), dict) else {}
        for k, v in _khoi_mo_rong_consort_g7(out_dir, study, meta, g1, g3, redcap_vars).items():
            ra[k] += v
        # 05/12/2026: phần mở rộng CONSORT cho thử nghiệm bắt chéo (Dwan 2019) — khối biến thể G1 «crossover»
        for k, v in _khoi_bat_cheo_g7(out_dir, study, meta, g1, redcap_vars).items():
            ra[k] += v
        # 11/12/2026 (YC-06): phần mở rộng CONSORT cho thử nghiệm N-of-1 (CENT 2015) — khối biến thể «n_of_1»
        for k, v in _khoi_n_cua_1_g7(out_dir, study, meta, g1, redcap_vars).items():
            ra[k] += v
        # 05/12/2026: phần mở rộng CONSORT cho thử nghiệm cụm bậc thang (Hemming 2018) — khối biến thể «stepped_wedge»
        for k, v in _khoi_bac_thang_g7(out_dir, study, meta, g1, redcap_vars).items():
            ra[k] += v
    pi = lambda k: _khai_pi_g7(meta, k)  # noqa: E731 — gọn cho bảng khai báo dưới
    if design_code == "diagnostic":
        ra["gioi_thieu"].append(_dong_khai("Vai trò dự kiến của xét nghiệm đánh giá trong lộ trình chẩn đoán",
                                           pi("index_test_role"), "vai trò dự kiến của xét nghiệm (sàng lọc, phân "
                                           "loại ban đầu, thay thế hay bổ sung) và mục đích sử dụng").replace("*", ""))
        ra["phuong_phap_3"] += [x for d in (
            _dong_khai("Lý do chọn chuẩn tham chiếu", pi("reference_standard_rationale"),
                       "vì sao chọn chuẩn tham chiếu này khi có lựa chọn khác"),
            _dong_khai("Ngưỡng dương tính của xét nghiệm đánh giá và lý do chọn", pi("index_threshold_rationale"),
                       "ngưỡng dương tính, định trước hay thăm dò, và lý do chọn ngưỡng"),
            _dong_khai("Ngưỡng của chuẩn tham chiếu và lý do chọn", pi("reference_threshold_rationale"),
                       "ngưỡng hoặc cách phân loại của chuẩn tham chiếu và lý do chọn"),
            # 24/12/2026 (STARD 2015 mục 13a, 13b): cùng khoá G1 mà đề cương nộp in — bản thảo trước đây không chép
            _dong_khai("Che giấu kết quả giữa xét nghiệm đánh giá và chuẩn tham chiếu", _gia_tri_chot(g1.get("blinding")),
                       "người đọc xét nghiệm đánh giá có biết kết quả chuẩn tham chiếu không và ngược lại"))
            for x in (d, "")]
        # tiêu đề KHÔNG mang từ khoá của mục (K18 đọc dòng đậm như đoạn văn — «… chẩn đoán khác …» ở tiêu đề từng làm
        # 21b «đạt» khi dòng nội dung còn là ô chờ điền)
        ra["ket_qua"] += ["**Đặc điểm bệnh theo chuẩn tham chiếu (STARD 2015 mục 21):**  ",
                          _phan_bo_muc_do_benh_g7(out_dir, meta, redcap_vars),
                          _chan_doan_khac_g7(out_dir, meta, redcap_vars), ""]
    elif design_code == "prediction":
        ra["gioi_thieu"].append(_dong_khai("Bất bình đẳng sức khoẻ đã biết giữa các nhóm dân số",
                                           pi("health_inequalities"), "khác biệt sức khoẻ đã biết giữa các nhóm dân "
                                           "số liên quan kết cục dự báo, hoặc nêu chưa có dữ liệu").replace("*", ""))
        ls = _lam_sach_g7(out_dir).rstrip(".")
        ra["phuong_phap_3"] += [x for d in (
            _dong_khai("Mục đích sử dụng mô hình và người dùng dự kiến", pi("model_intended_use"),
                       "mục đích sử dụng mô hình trong lộ trình chăm sóc, thời điểm áp dụng và người dùng dự kiến"),
            _dong_khai("Điều trị của người tham gia và cách xử lý khi xây dựng mô hình", pi("model_treatment_handling"),
                       "điều trị người tham gia nhận và cách xử lý điều trị khi xây dựng, đánh giá mô hình"),
            _dong_khai("Người xác định kết cục và giá trị yếu tố dự báo", pi("outcome_assessment_blinding"),
                       "người xác định kết cục có biết giá trị yếu tố dự báo không, hoặc nêu không áp dụng che giấu"),
            _dong_khai("Đầu ra của mô hình và ngưỡng phân loại", pi("model_output_threshold"),
                       "đầu ra của mô hình (xác suất hay phân loại) và lý do chọn ngưỡng, hoặc nêu không đặt ngưỡng"),
            # 24/12/2026 (TRIPOD+AI mục 14): cùng khoá đề cương nộp in
            _dong_khai("Tính công bằng của mô hình", pi("model_fairness_approach"),
                       "cách xem xét tính công bằng của mô hình giữa các nhóm dân số và lý do, hoặc nêu chưa đánh giá "
                       "kèm lý do"),
            _dong_khai("Tiền xử lý và kiểm tra chất lượng dữ liệu", ls,
                       "tiền xử lý và kiểm tra chất lượng dữ liệu (báo cáo làm sạch chưa có hoặc chưa sẵn sàng "
                       "khoá)")) for x in (d, "")]
        ra["ket_qua"] += ["**Mô hình cuối (TRIPOD+AI mục 22):**  ", _he_so_mo_hinh_g7(out_dir), ""]
        ra["tom_tat"] += _tom_tat_mo_hinh_du_bao_g7(out_dir)  # 06/12/2026: TRIPOD+AI for Abstracts T7†
        ra["ban_luan_ap_dung"] += [
            _dong_khai("Dữ liệu đầu vào khi áp dụng mô hình", pi("model_input_handling"),
                       "cách xử lý giá trị đầu vào thiếu hoặc kém chất lượng khi dùng mô hình trong thực hành"),
            _dong_khai("Thao tác của người dùng với dữ liệu đầu vào", pi("model_user_interaction"),
                       "người dùng có phải nhập hay xử lý dữ liệu đầu vào không và cần kỹ năng gì")]
        ra["ban_luan_ap_dung"] += ["", *cong_bang_du_bao_g7(out_dir)]
    elif design_code == "sr_ma":
        rob = pi("rob_assessment_process")
        g6 = doc_tom_tat_g6_hop_le(out_dir)
        dt = ((g6.get("tom_tat") or {}).get("dac_thu") if g6.get("hop_le") else None) or {}
        k, nguoi = dt.get("k") if isinstance(dt, dict) else None, ((dt.get("tong") or {}).get("nguoi")
                                                                    if isinstance(dt, dict) else None)
        # 11/12/2026 (YC-06, lượt trọn vòng 5 — PRISMA 2020 for Abstracts A7): gộp mạng lưới ghi số thử nghiệm ở
        # `n_nghien_cuu` và tổng người ở `n_nguoi` (khi bảng trích xuất có số người từng nhánh)
        if isinstance(dt, dict) and k is None and nguoi is None:
            k, nguoi = dt.get("n_nghien_cuu"), dt.get("n_nguoi")
        ra["tom_tat"] += [("**Risk of bias:** " + (f"{rob}." if rob else _o_can("công cụ và cách đánh giá nguy cơ "
                                                                                 "sai lệch của từng nghiên cứu"))) + "  ",
                          ""]
        if isinstance(k, int) and isinstance(nguoi, int):
            ra["tom_tat"] += [f"**Included studies:** {k} nghiên cứu, {n_viet(nguoi)} người tham gia. "
                              f"{NHAN_DOI_CHIEU_G6}  ",
                              ""]
        ra["tom_tat"] += ["**Limitations:** " + _o_can("hạn chế chính của bằng chứng được đưa vào") + "  ", ""]
        ra["phuong_phap_3"] += [x for d in (
            _dong_khai("Câu lệnh tìm đầy đủ", pi("search_strings_full"),
                       "câu lệnh tìm đầy đủ cho từng cơ sở dữ liệu và sổ đăng ký, kể cả bộ lọc và giới hạn"),
            _dong_khai("Đánh giá nguy cơ sai lệch của từng nghiên cứu", rob,
                       "công cụ, số người đánh giá và có đánh giá độc lập không")) for x in (d, "")]
        g7 = gp.get("G7") if isinstance(gp.get("G7"), dict) else {}
        po = g1.get("primary_outcome") if isinstance(g1.get("primary_outcome"), dict) else {}
        # 11/12/2026 (YC-06): tổng quan phạm vi không ước lượng hiệu ứng ⇒ không có mức chắc chắn GRADE để chấm
        # (PRISMA-ScR bỏ mục 22 của PRISMA 2020 — Tricco 2018, PMID 30178033); ô GRADE từng bị điền chữ không liên quan
        import bien_the_thiet_ke as BTTK  # noqa: PLC0415

        khong_gop = BTTK.khong_gop_dinh_luong(meta)
        ra["ket_qua"] += [("**Nguồn bằng chứng đưa vào và báo cáo không đạt tiêu chí (PRISMA-ScR mục 17):**  " if khong_gop
                           else "**Nghiên cứu đưa vào tổng hợp và báo cáo không đạt tiêu chí (PRISMA 2020 mục 16b, "
                                "17):**  "),
                          _trich_dan_nc_tong_quan_g7(out_dir, khong_gop), _bao_cao_loai_tong_quan_g7(out_dir), "",
                          *([] if khong_gop else _muc_chac_chan_tong_quan_g7(
                              g7, _gia_tri_chot(po.get("name")), meta))]
        # 10/12/2026 (YC-06, PRIOR 2022): biến thể của chuỗi tổng quan — khối phương pháp và kết quả riêng
        for k_, v_ in _khoi_tong_quan_bien_the_g7(out_dir, meta, g7).items():
            ra[k_] += v_
    # 06/12/2026 (CI #534): TREND 2004 của biến thể can thiệp không ngẫu nhiên (trước–sau…) — mọi mã chuỗi
    for k, v in _khoi_trend_g7(out_dir, study, meta, g1, design_code).items():
        ra[k] += v
    # 16/12/2026: biến thể KẾ THỪA bộ máy (cải tiến chất lượng ← ITS…) — mục riêng và lời khai bài báo của sổ biến thể
    for k, v in _khoi_bien_the_ke_thua_g7(meta, design_code, out_dir).items():
        ra[k] += v
    # 07/12/2026: GRRAS 2011 của biến thể đồng thuận hai phương pháp đo (mục 2, 11, 12)
    for k, v in _khoi_grras_g7(meta, design_code).items():
        ra[k] += v
    # 10/12/2026 (YC-06): STROBE-MR 2021 của biến thể ngẫu nhiên Mendel (mục 3, 4d, 5, 10d, 16b)
    for k, v in _khoi_mr_g7(out_dir, meta).items():
        ra[k] += v
    # 17/12/2026 (loại 11/23): nghiên cứu sinh thái — K18 Việt Nam DLCN, STROBE 2007 mục 20 (giới hạn nhân quả)
    for k, v in _khoi_sinh_thai_g7(meta).items():
        ra[k] += v
    # 17/12/2026 (loại 13/23): thử nghiệm giai thừa 2 × 2 — CONSORT giai thừa 2023 mục 2a, 7a, 12a, 20
    for k, v in _khoi_giai_thua_g7(meta).items():
        ra[k] += v
    # 17/12/2026 (loại 12/23): liên quan di truyền — STREGA 2009 mục 8b, 12f, 12g + K18 Việt Nam DLCN
    for k, v in _khoi_di_truyen_g7(meta, out_dir, da_ban.get("han_che") or "").items():
        ra[k] += v
    # 16/12/2026 (loại 3/23): CARE 2013 của biến thể báo cáo ca (mục 3a, 4, 5–10, 12, 11d, 13)
    for k, v in _khoi_bao_cao_ca_g7(meta).items():
        ra[k] += v
    # 16/12/2026 (loại 4/23): ACCORD 2024 của biến thể đồng thuận Delphi (mục I1, I2, M1–M21, R1, R2, R5, D2, O1)
    for k, v in _khoi_delphi_g7(meta).items():
        ra[k] += v
    # 22/11/2026 (COREQ 2007, SRQR 2014): đề tài định tính hoặc đề tài hỗn hợp có cấu phần định tính
    nguon_dt = HH.nguon_dinh_tinh(meta)
    if nguon_dt:
        for k, v in khoi_dinh_tinh_g7(out_dir, meta, nguon_dt).items():
            ra[k] += v
    # 26/12/2026 (SAGER 2016): dự kiến khác biệt ở Giới thiệu, phạm vi áp dụng theo giới tính ở Bàn luận. Dòng trống đứng
    # trước: gộp vào đoạn mục tiêu thì K18 đọc «mối liên quan… giữa nam và nữ» thành mục tiêu của đề tài
    gioi = _gioi_tinh_g7(out_dir).get("gioi_thieu")
    ra["gioi_thieu"] += ["", f"Khác biệt theo giới tính: {gioi}  "] if gioi else []
    ra["ban_luan_ap_dung"] += ban_luan_theo_gioi_g7(out_dir, " ".join(str(v) for v in da_ban.values()))
    # 05/12/2026 (lượt trọn vòng 5, K18 STROBE 12d): xử lý mất theo dõi của biến thể (ITS: không có cá thể để mất theo
    # dõi — đơn vị phân tích là điểm thời gian)
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    mat = BTTK.ban_thao_g7(meta, "mat_theo_doi") or (
        _mat_theo_doi_tu_sap_g7(out_dir, study, meta, g1) if design_code == "cohort" else "")
    if mat:
        ra["phuong_phap"] += [f"*Xử lý mất theo dõi:* {_ha_dau(mat)}.  ", ""]
    # 06/12/2026 (M7, trọn vòng `cohort_quasi`, K18 STROBE 14c): kết cục đo ở MỘT mốc cố định ⇒ thời gian theo dõi là
    # mốc đó, như nhau ở hai nhóm (không có người-năm). Lịch đánh giá chép nguyên lời G1 đã chốt; không tự viết số.
    tg = BTTK.ban_thao_g7(meta, "thoi_gian_theo_doi")
    if tg:
        lich = _gia_tri_chot(g1.get("follow_up_schedule"))
        ra["ket_qua"] += [f"*Thời gian theo dõi:* {_ha_dau(tg)}"
                          + (f"; lịch đánh giá theo đề cương: {_ha_dau(lich)}" if lich else "") + ".  ", ""]
    return ra


def generate_manuscript(
    study: str,
    topic: str,
    n_sr: int,
    n_rct: int,
    n_guideline: int,
    research_gaps: list[str],
    pmids: list[str],
    pmid_meta: dict,
    design_code: str,
    design_primary: str,
    reporting_std: str,
    irb_number: str,
    icf_version: str,
    registration: str,
    n_total: int,
    n_adjusted: int,
    alpha: float,
    power: float,
    effect_val: Optional[float],
    effect_type: str,
    formula_used: str,
    g4_status: str,
    g4_lock_date: Optional[str],
    target_journal: str,
    word_limit: int,
    run_date: str,
    table1_shell: str = "[CẦN KẾT QUẢ THẬT]",
    crf_blocks: Optional[dict] = None,
    bias_controls: Optional[list] = None,
    bien_phap_sai_lech: str = "",
    outcome_ordinal: bool = False,
    khoi_consort: Optional[dict] = None,  # 22/11/2026: CONSORT 3/4/8/10/21a/23a/24b (`khoi_consort_bo_sung_g7`)
    mien_dong_thuan: bool = False,
    ket_qua_g6: Optional[dict] = None,
    ket_cuc_phu_g1: Optional[list] = None,  # 23/11/2026: G1.secondary_outcomes đã chốt (None = chưa khai; [] = không có)
    hypothesis_type: str = "",  # 23/11/2026: khung giả thuyết G3 (dự phòng khi SAP §12 không khai số phía của α)
    g3_n_chot: Optional[int] = None,  # 16/11/2026: N PI đã chốt ở G3 (thiết kế không tính theo lực),
    g3_tham_so: str = "",  # 24/12/2026: câu tham số của cỡ mẫu không theo lực (`tham_so_co_mau_g7`)
    ket_cuc_co_mau: str = "",  # 26/12/2026: kết cục làm căn cứ tính cỡ mẫu (`ket_cuc_co_mau_g7`)
    nhom_co_mau: str = "",  # 26/12/2026: số người từng nhóm của N (`co_mau_bien_the.cau_tung_nhom`)
    co_so_co_mau: str = "",  # 26/12/2026: cơ sở của p0, tỷ lệ biến cố, độ lệch chuẩn… (`co_so_gia_dinh_co_mau_g7`)
    sap_tom_tat: Optional[dict] = None,
    nguon_effect: Optional[str] = None,  # 22/11/2026: nguồn tham số hiệu ứng G3 (`_nguon_tham_so_g3`)
    ly_do_mien: Optional[str] = None,  # 22/11/2026: lý do miễn đồng thuận (`_ly_do_mien_g7`)
    khoi_rct: Optional[list] = None,  # 22/11/2026: khối CONSORT phương pháp (`_khoi_rct_g7`)
    khoi_doi_tuong: Optional[list] = None,  # 22/11/2026: dòng §2 từ G1/G2 (`_khoi_doi_tuong_g7`)
    khoi_chan_doan_du_bao: Optional[list] = None,  # 22/11/2026: STARD/TRIPOD (`_khoi_chan_doan_du_bao_g7`)
    khoi_rob_me: Optional[list] = None,  # 15/12/2026: PRISMA 2020 mục 21 — ROB-ME (`_khoi_rob_me_g7`)
    ket_cuc_consort: str = "",  # 15/12/2026: CONSORT 2025 mục 14 — `ket_cuc_consort.dong_ban_thao`
    khoi_tong_quan: Optional[list] = None,  # 22/11/2026: PRISMA 2020 mục 5–15 (`_khoi_tong_quan_g7`)
    tom_tat_tong_quan: Optional[list] = None,  # 22/11/2026: PRISMA 2020 for Abstracts A4/A6/A11 (`_tom_tat_tong_quan_g7`)
    khoi_tuyen_chon: Optional[list] = None,  # 22/11/2026: §1 Tuyển chọn từ sổ sàng lọc đã kiểm (`khoi_tuyen_chon_g7`)
    cau_lech_phan_bo: Optional[Callable[[Any], str]] = None,  # 26/12/2026: `cau_lech_so_phan_bo_g7` theo N kế hoạch
    boi_canh_vn: Optional[str] = None,
    ban_luan: Optional[dict] = None,  # 23/12/2026: Bàn luận từ bản diễn giải G6.5 (`ban_luan_tu_dien_giai_g7`)
    so_nguoi_tham_gia: str = "",  # 23/12/2026: số người thật cho Tóm tắt (`so_nguoi_tom_tat_g7`)
    chuan_kem: str = "",  # 23/12/2026: phần mở rộng của chuẩn báo cáo (`chuan_kem_g7`)
    hon_hop_cau: Optional[str] = None,
    khoi_chuan: Optional[dict] = None,  # 22/11/2026 chiều: RECORD/STARD/TRIPOD+AI/PRISMA theo thiết kế (`khoi_chuan_bao_cao_g7`)
    khong_bu_that_lac: bool = False,  # 22/12/2026: G3 chốt dropout = 0 kèm nguồn (`khong_bu_that_lac_g3`)
    don_vi_diem: bool = False,  # 05/12/2026: G3 đếm điểm thời gian của chuỗi (ITS — `don_vi_diem_g3`)
    ly_do_khong_co_mau: Optional[str] = None,  # 11/12/2026: biến thể không tính cỡ mẫu (tổng quan phạm vi — sổ biến thể)
    ten_bang1: Optional[str] = None,  # 11/12/2026 (YC-06): tên Bảng 1 riêng của biến thể (loạt N-of-1 — không có nhóm)
    thay_bang1: Optional[str] = None,  # 24/12/2026: câu thay Bảng 1 khi đơn vị phân tích không phải người, hoặc một ca
    khong_kiem_dinh: Optional[str] = None,  # 24/12/2026: báo cáo ca — câu thay ngưỡng α và KTC ở Phân tích thống kê
    irb_kem: str = "",  # 25/12/2026: ngày phê duyệt và tên hội đồng (`quyet_dinh_da_chot.phe_duyet_kem`)
    don_vi_co_mau: Optional[str] = None,  # 24/12/2026: đơn vị của N kế hoạch (`don_vi_co_mau_g7`)
    don_vi_dem: str = "người",  # 24/12/2026: đơn vị đếm của bài (`don_vi_dem_g7`)
    ty_le_bu: Optional[float] = None,  # 24/12/2026: tỷ lệ bù thất lạc G3 đã khai (`ty_le_bu_g3`)
    boi_so_bu: int = 1,  # 24/12/2026: N sau bù làm tròn tới bội này (`boi_so_bu_g3`)
    cau_gia_thuyet: Optional[str] = None,  # 11/12/2026: thiết kế mô tả không đặt giả thuyết thống kê (sổ biến thể)
    nhom_bai: Optional[dict[str, set[str]]] = None,  # 24/12/2026: nhóm bài của lượt tìm G0 (`nhom_bai_g0`)
    bien_the: str = "",  # 25/12/2026: mã biến thể thiết kế (`bien_the_g7`) — nhãn can thiệp hay phơi nhiễm
) -> str:
    """
    Sinh toàn bộ bản thảo IMRAD skeleton A8.

    VÁ 04/10/2026 (soát từng cổng G7-03/G7-04): main() đưa vào irb_number/g4_status/g4_lock_date ĐÃ THEO NGUỒN THẨM
    QUYỀN (chữ ký sổ cái + hợp đồng chất lượng G2/G4) — không còn từ trường phẳng/cũ của checkpoint; `mien_dong_thuan`
    = IRB duyệt MIỄN phiếu đồng thuận (g2_icf_waiver_approved) ⇒ không in câu «mọi người tham gia ký phiếu».
    Phần Results và Conclusions chỉ có placeholder [CẦN KẾT QUẢ THẬT] — TRỪ khi `ket_qua_g6` (dung_ket_qua_tu_g6,
    N16 15/11/2026) có `da_dung`: khi đó mục Kết quả là NHÁP chép nguyên văn số của tóm tắt G6 hợp lệ, mỗi dòng số
    mang nhãn đối chiếu; phần G6 không có vẫn là ô [CẦN…]. Không có/không hợp lệ ⇒ khung y như cũ.

    outcome_ordinal (thêm 2026-09-01): SAP đã khoá khai mô hình thứ bậc
    (main() tính qua gate_contract.sap_declares_ordinal — CÙNG thẩm quyền với
    nhánh sinh script proportional odds của G6) → gợi ý phương pháp trong
    Methods phải nói "logistic thứ tự (cOR)" thay vì rơi về câu trung tính,
    nếu không hai cổng kể hai chuyện khác nhau về cùng một SAP.
    """
    crf_blocks = crf_blocks or {}
    # SỬA: has_crf = bool(crf_blocks) sai — build_exposure_outcome_blocks()
    # trả về dict KHÔNG RỖNG (với n_exposure_vars=0/n_outcome_vars=0 và các
    # block vẫn là placeholder [CẦN...]) bất cứ khi nào REDCap dictionary đọc
    # được nhưng KHÔNG có dòng nào gắn form Exposure/Outcomes — chỉ trả về {}
    # khi dictionary hoàn toàn thiếu/không đọc được. bool(crf_blocks) khi đó
    # vẫn True dù 0 biến thật, khiến label "đã định nghĩa từ REDCap dictionary"
    # hiển thị cạnh nội dung [CẦN] trống — tự mâu thuẫn. Phát hiện bởi agent
    # kiểm định độc lập. Sửa: xét ĐỘC LẬP cho từng phần theo đúng số biến.
    has_exposure = bool(crf_blocks.get("n_exposure_vars", 0))
    has_outcome  = bool(crf_blocks.get("n_outcome_vars", 0))
    exposure_block = crf_blocks.get(
        "exposure_block",
        "[CẦN mô tả chi tiết từ PICO I: tên can thiệp/phơi nhiễm, liều/mức độ, "
        "thời gian, ai thực hiện, kiểm soát chất lượng — chưa có REDCap dictionary "
        "từ G5; chạy `run_g5_auto.py` trước để tự điền mục này]",
    )
    outcome_primary_block = crf_blocks.get(
        "outcome_primary_block",
        "[CẦN — từ SAP §2: tên biến, cách đo, đơn vị, thời điểm đo — chưa có REDCap "
        "dictionary từ G5]",
    )
    outcome_secondary_block = crf_blocks.get(
        "outcome_secondary_block",
        "[CẦN — liệt kê từ SAP §2 — chưa có REDCap dictionary từ G5]",
    )
    exposure_label = (
        "*Biến CRF đã định nghĩa (từ REDCap dictionary G5):*  " if has_exposure
        else "*Mô tả:*  " if design_code in _NHAN_PHOI_NHIEM else
        f"*Mô tả {nhan_phoi_nhiem_g7(design_code, bien_the)[1].lower()}:*  "
    )
    outcome_label = (
        "(biến CRF từ G5)" if has_outcome else "(SAP §2)"
    )
    exposure_compact = crf_blocks.get(
        "exposure_compact", "[CẦN — từ PICO I: tên/liều/thời gian can thiệp hoặc phơi nhiễm]"
    )
    outcome_primary_compact = crf_blocks.get(
        "outcome_primary_compact", "[CẦN — từ SAP §2, tiêu định nghĩa rõ]"
    )
    outcome_secondary_compact = crf_blocks.get("outcome_secondary_compact", "[CẦN]")

    # ── Chuẩn bị tài liệu tham khảo từ PMIDs ──
    ref_lines: list[str] = []
    pmids_used = pmids[:10]  # Dùng tối đa 10 PMIDs làm seed
    for i, pmid in enumerate(pmids_used, 1):
        meta = pmid_meta.get(str(pmid), {})
        title   = meta.get("title", "")[:90] + ("..." if len(meta.get("title","")) > 90 else "")
        year    = meta.get("year") or "[Năm]"
        journal = meta.get("journal") or "[Tạp chí]"
        if title:
            # Vancouver format với metadata thật từ G0
            ref_lines.append(
                f"[{i}] {meta.get('authors') or '[Tác giả] et al'}. {title} "
                f"{journal}. {year}; "
                f"PMID:{pmid}  *(Kiểm chứng tác giả/volume/trang toàn văn trước khi nộp)*"
            )
        else:
            ref_lines.append(
                f"[{i}] [CẦN — PMID:{pmid} — điền tác giả/tiêu đề/tạp chí/năm/trang]"
            )

    # PMIDs chưa có metadata thêm placeholder
    if not pmids_used:
        for i in range(1, 6):
            ref_lines.append(f"[{i}] [CẦN PMID/DOI thật từ tổng quan y văn G0]")

    ref_block = "\n".join(ref_lines)

    # ── Chuẩn bị snippet cho Introduction §1 ──
    cite_intro_1, cite_intro_2 = trich_dan_gioi_thieu_g7(
        pmids_used, nhom_bai, {"sr_ma": n_sr, "rct": n_rct, "guideline": n_guideline},
        quan_sat=design_code not in ("rct", "sr_ma"))
    gaps_text    = research_gaps[0] if research_gaps else "[CẦN mô tả khoảng trống từ G0 research_gaps]"

    # ── Chuẩn bị snippet cho Methods §5 ──
    # SỬA: khi n_adjusted<=n_total (trạng thái hợp lệ — vd G3 chưa áp dụng
    # điều chỉnh dropout, hoặc bằng nhau theo thiết kế), code cũ ÂM THẦM thay
    # bằng số "20" cứng như thể đó là tỷ lệ bù thất lạc THẬT đã tính, không
    # có cờ [CẦN] nào — bác sĩ đọc Methods có thể tưởng 20% là số thật từ G3.
    if n_adjusted > 0 and n_adjusted > n_total > 0:
        dropout_display = chu_bu_that_lac_g7(n_total, n_adjusted, ty_le_bu, boi_so_bu)
    elif n_adjusted > 0 and khong_bu_that_lac:  # 22/12/2026 (L27): G3 đã chốt tỷ lệ bù bằng 0 kèm lý do
        dropout_display = KHONG_BU_THAT_LAC
    elif n_adjusted > 0:
        dropout_display = "[CẦN — tỷ lệ bù thất lạc từ G3]"
    else:
        dropout_display = None
    # 23/11/2026: α, số phía và khung giả thuyết lấy từ SAP §12 (dự phòng G3) — bản cũ luôn in «alpha = 0.025
    # (two-sided)» kể cả khi SAP khoá kiểm định MỘT phía (không kém hơn), số viết dấu chấm thập phân
    _a, _phia, _khung_gt = alpha_theo_sap_g7(sap_tom_tat, alpha, hypothesis_type)
    # α nêu riêng ngay sau công thức (đúng số phía, số kiểu Việt) ⇒ bỏ «alpha=0.05» trong chuỗi công thức của G3 để câu
    # không nêu α hai lần, một lần dấu chấm thập phân
    formula_used = gon_n_phan_tich_g7(re.sub(r",?\s*\balpha\s*=\s*\d+(?:[.,]\d+)?", "", formula_used or ""), n_adjusted)
    nguong_alpha = f"α = {so_viet(_a)} ({_phia}" + (f", khung {_khung_gt}" if _khung_gt else "") + ")"
    do_chinh_xac = "theo độ chính xác" in str(formula_used or "")  # không có kiểm định nên không có lực thống kê
    sample_size_detail = chi_tiet_co_mau_g7(n_adjusted, dropout_display, f"α = {so_viet(_a)} ({_phia})",
                                            None if do_chinh_xac else power, don_vi_diem, formula_used,
                                            don_vi_co_mau or don_vi_n_g7(don_vi_diem), nhom_co_mau)

    # 23/11/2026 (chốt «điền sai kiểu» Q4): tham số G3 in dấu phẩy thập phân («RR = 0,7»)
    # 23/11/2026 (PLS-SEM): mã nội bộ «PLS_PATH = 0.2» không vào bản thảo ⇒ tên đại lượng + số kiểu Việt hai chữ số
    # MÃ đại lượng (effect_type) chỉ để TRA — gợi ý phương pháp §6 bên dưới tra theo mã; chữ IN RA là nhan_effect. CI
    # 22/12/2026: ghi đè mã bằng nhãn Việt ngay tại đây làm bảng tra trượt, bản thảo mất câu «KTC 95% (Wilson)»
    nhan_effect = effect_type
    if str(effect_type).upper() == "PLS_PATH" and isinstance(effect_val, (int, float)) and not isinstance(effect_val,
                                                                                                         bool):
        nhan_effect, effect_val = "hệ số đường dẫn nhỏ nhất |β_min|", QDSK.viet_so(abs(float(effect_val)), 2)
    if str(effect_type).upper() in ("PREVALENCE", "P", "PROPORTION"):
        effect_type = "PREVALENCE"
        nhan_effect = "tỷ lệ ước tính"  # 22/12/2026 (L27): bản thảo từng in «với PREVALENCE = 0,5» — mọi thiết kế
    if str(effect_type).upper() in ("NI_PROPORTION", "P_TEST"):
        nhan_effect = NHAN_KY_VONG_CAN_THIEP  # 24/12/2026: bài không kém hơn in «với NI_PROPORTION = 0,6»
    if str(effect_type).upper() == "HR" and re.search(r"\bSHR\b|dưới phân phối|Fine\s*[–-]\s*Gray", str(formula_used)):
        nhan_effect = "SHR"  # 24/12/2026: công thức Latouche nói «phát hiện SHR 1,33» rồi câu sau nói «với HR = 1,33»
    effect_text = (
        hieu_qua_co_mau_g7(nhan_effect, effect_val, nguon_effect, formula_used) if (effect_val and nguon_effect)
        else f"với {nhan_effect} = {so_viet(effect_val)} [CẦN — nguồn tham số (PMID/DOI hoặc lý do giả định) đã chốt ở G3]"
        if effect_val else "[CẦN EFFECT SIZE — từ y văn/pilot data]"
    )
    # tên thiết kế viết thường phần tiếng Việt, giữ nguyên ngoặc tiếng Anh: «bệnh-chứng (Case-control)»
    _tk_viet, _ngoac, _tk_anh = re.sub(r"^\s*nghiên cứu\s+", "", design_primary, flags=re.IGNORECASE).partition(" (")
    _ten_thiet_ke = ha_chu_ten_thiet_ke_g7(_tk_viet) + _ngoac + _tk_anh
    # 22/11/2026 (K18, STROBE 7/11/16a): biến định lượng và biến của mô hình đa biến lấy nguyên chữ SAP §3/§5 đã khoá
    _sap = sap_tom_tat or {}
    _cau_bien_luong = ""
    if _sap.get("bien_lien_tuc"):
        _cau_bien_luong = (f"Biến định lượng trình bày bằng {_ha_dau(_sap['bien_lien_tuc'])}"
                           + (f"; giả định mô hình: {_ha_dau(_sap['gia_dinh_mo_hinh'])}"
                              if _sap.get("gia_dinh_mo_hinh") else "") + ". ")
    _cau_da_bien = (f"Mô hình đa biến gồm các biến định trước: {_tach_ly_do_bien(_sap['bien_da_bien'])}. "
                    if _sap.get("bien_da_bien") and design_code in ("cohort", "case_control", "cross_sectional", "rct",
                                                                     "prediction", "non_randomized") else "")
    if design_code == "prediction" and _sap.get("dai_nguong"):
        _cau_da_bien += f"Lợi ích ròng tính tại các ngưỡng xác suất {_sap['dai_nguong']}, định trước trong SAP. "
    sap_lock_text = (
        # 24/12/2026: đề tài định tính không có «kế hoạch phân tích thống kê»
        (f"kế hoạch phân tích đã khoá, ký ngày {g4_lock_date}" if design_code == "qualitative" else
         f"kế hoạch phân tích thống kê (SAP) đã khoá, ký ngày {g4_lock_date}")
        if g4_lock_date and g4_status == "LOCKED"
        else "SAP [CẦN NGÀY KÝ G4 — SAP chưa khoá thật (chữ ký sổ cái + PASS_G4_SAP_LOCKED)]"
    )

    # THÊM 2026-07-06: gợi ý phương pháp thống kê §6 ĐỘNG theo effect_type (đã
    # biết tại thời điểm G7 chạy) thay vì luôn gợi ý cứng "Cox regression/
    # logistic" — với effect_type=MD (kết cục liên tục) mà gợi ý Cox/logistic
    # là sai hướng, dễ khiến bác sĩ đọc lướt chọn nhầm. Vẫn giữ trong [CẦN]
    # (không tự điền chắc) vì nguồn chính thức là SAP §4 do bác sĩ khóa.
    _method_hint = {
        "MD": "t-test/ANCOVA/hồi quy tuyến tính (kết cục liên tục)",
        "HR": "Cox proportional hazards regression (kết cục thời gian-đến-biến cố)",
        "OR": "logistic regression (kết cục nhị phân)",
        # VÁ 04/10/2026 (điều phối G6↔G7): khớp đúng mô hình mà G6 sinh cho RR/ARR% (G6-04) — Poisson sai số robust
        # (Zou 2004, PMID 15033648) và hiệu nguy cơ — không còn gợi ý chung chung lệch script phân tích.
        "RR": "hồi quy Poisson sai số robust (Zou 2004) hoặc log-binomial — RR + KTC 95% (kết cục nhị phân)",
        "ARR%": "hiệu nguy cơ (risk difference) + KTC 95% (Newcombe) — kết cục nhị phân",
        "AUC": "phân tích ROC/AUC (độ chính xác chẩn đoán)",
        # THÊM 2026-09-01: PREVALENCE (cắt ngang tính cỡ mẫu theo độ chính
        # xác — Lwanga & Lemeshow) trước đây rơi về câu trung tính, tức đề
        # tài thật đầu tiên đi hết G0-G4 (C1a) không nhận được gợi ý nào.
        "PREVALENCE": "ước lượng tỷ lệ hiện hành + KTC 95% (Wilson); "
                      "mô hình liên hệ theo SAP §4",
    }.get(effect_type, "phương pháp thống kê phù hợp thiết kế")
    # THÊM 2026-09-01: SAP khai mô hình THỨ BẬC → gợi ý phải khớp script mà
    # G6 thật sự sinh (proportional odds), không rơi về câu theo effect_type —
    # effect_type là estimand TÍNH CỠ MẪU (G3), không phải mô hình phân tích.
    if outcome_ordinal:
        _method_hint = ("hồi quy logistic THỨ TỰ / proportional odds — cOR + KTC 95%, "
                        "SE robust theo cụm; kiểm Brant TRƯỚC khi diễn giải cOR "
                        "(SAP §4 đã khai mô hình thứ bậc; script: G6 03_analysis.R)")
    # Dòng "Phương pháp chính" của Methods §6: khi SAP khai mô hình thứ bậc,
    # khung câu "theo effect_type=… gợi ý" gây nhiễu — effect_type là estimand
    # TÍNH CỠ MẪU (G3), không phải mô hình phân tích — nên đổi vế dẫn cho đúng
    # nguồn thẩm quyền. Tính TRƯỚC thành biến vì phần tử Methods bên dưới là
    # chuỗi ghép liền nhiều literal (chèn biểu thức có ngoặc vào giữa sẽ phá
    # cú pháp ghép).
    # 22/11/2026 (K18, CONSORT 2025 mục 21a): nhãn nói rõ đây là phương pháp cho KẾT CỤC CHÍNH (SAP §4 «Phân tích
    # chính») — nhãn cũ «Phương pháp chính» không cho người đọc biết phương pháp áp cho kết cục nào.
    _method_line = (
        "Phương pháp phân tích kết cục chính: [CẦN — từ SAP §4; SAP đã khai mô hình thứ bậc → gợi ý: "
        f"{_method_hint}]. "
        if outcome_ordinal else
        f"Phương pháp phân tích kết cục chính: [CẦN — từ SAP §4; theo đại lượng cỡ mẫu «{nhan_effect}» gợi ý: {_method_hint}]. ")
    _kc = khoi_consort or {}
    _kt = khoi_chuan or {}
    _tt_truoc, _tt_sau, _tt_cuoi = chia_tom_tat_g7([*(tom_tat_tong_quan or []), *(_kt.get("tom_tat") or [])])
    # 23/11/2026 (giả lập định tính): dòng định lượng in máy móc cho thiết kế không hợp — «Kết cục phụ» khi G1 chốt
    # KHÔNG có (định tính không có kết cục phụ định lượng), ô «ai thực hiện can thiệp» cho thiết kế không có can thiệp,
    # «Dữ liệu thiếu: multiple imputation», «α … 95%CI» cho định tính, «N kế hoạch = 0» — ô chờ rơi về «chưa có thông
    # tin». Quyết bằng THIẾT KẾ và dữ kiện G1.
    khung_dt = khung_theo_thiet_ke_g7(design_code, ket_cuc_phu_g1, sap_tom_tat)
    bl = ban_luan or {}

    # ── Chuẩn bị snippet cho Discussion §2 (đối chiếu y văn) ──
    lit_compare_lines = []
    for i in bai_doi_chieu_g7(pmids_used, nhom_bai, design_code not in ("rct", "sr_ma")):
        pmid = pmids_used[i - 1]
        meta = pmid_meta.get(str(pmid), {})
        # 05/12/2026: khoá «year» có mặt nhưng rỗng (None) ⇒ `.get(k, mặc định)` trả None ⇒ «năm None».
        year = meta.get("year") or "[CẦN năm xuất bản — tra PubMed]"
        lit_compare_lines.append(
            f"So với [{i}] (PMID:{pmid}, năm {year}): "
            f"[CẦN phân tích so sánh khi có kết quả thật — phù hợp hay khác biệt và lý do]"
        )
    if not lit_compare_lines:
        lit_compare_lines.append("[CẦN đối chiếu với y văn từ G0 sau khi có kết quả thật]")
    lit_compare_block = "  \n".join(lit_compare_lines)

    # ── Chuẩn bị flowchart placeholder theo design ──
    if design_code == "rct":
        flow_label = "CONSORT flow diagram"
    elif design_code in ("cohort", "cross_sectional", "case_control"):
        flow_label = "STROBE flow diagram"
    elif design_code == "diagnostic":
        flow_label = "STARD flow diagram"
    elif design_code == "sr_ma":
        flow_label = "PRISMA flow diagram"
    elif design_code == "prediction":
        # Vá 2026-07-17 (round 5): "prediction" trước đây rơi vào nhánh else nên
        # bị gán nhầm "PRISMA flow diagram" — sai hoàn toàn (đây không phải SR/MA).
        # TRIPOD+AI mục 20a yêu cầu sơ đồ luồng người tham gia riêng.
        flow_label = "TRIPOD+AI flow diagram (mục 20a)"
    elif design_code == "qualitative":
        # THÊM 2026-07-19 (audit vòng 3, D1 — NGHIÊM TRỌNG): trước bản vá này
        # rơi vào else → gán nhầm "PRISMA flow diagram" (sai hoàn toàn — định
        # tính không phải SR/MA, không có luồng sàng lọc bài báo). SRQR KHÔNG
        # bắt buộc 1 sơ đồ dòng chảy chuẩn hóa như CONSORT/STROBE/PRISMA/
        # TRIPOD+AI — mô tả tuyển chọn thường ở dạng tường thuật (mục 8 SRQR).
        flow_label = "Mô tả tuyển chọn tường thuật (SRQR mục 8 — không bắt buộc sơ đồ dòng chảy chuẩn hóa)"
    else:
        flow_label = "PRISMA flow diagram"

    # ── Chuẩn bị tên tạp chí ──
    journal_line = (
        f"**Tạp chí mục tiêu:** {target_journal}  "
        if target_journal
        else "**Tạp chí mục tiêu:** [CẦN — xác định trước khi định dạng]  "
    )
    author_guide = (
        f"Định dạng theo hướng dẫn tác giả: {target_journal} (xem author instructions)."
        if target_journal
        else "[CẦN — điều chỉnh định dạng khi đã chọn tạp chí]"
    )

    # ── Mục III. Kết quả ──
    # N16 (15/11/2026): tóm tắt G6 hợp lệ ⇒ NHÁP chép NGUYÊN VĂN số G6 (dung_ket_qua_tu_g6 đã tự kiểm từng số), mỗi
    # dòng số kèm nhãn đối chiếu; không có ⇒ khung trống y như cũ. Dòng chỉ dẫn mang cụm «KẾT QUẢ THẬT» để bộ quét ô
    # mẫu dùng chung G7/G8 (G8Q._G7_TEMPLATE_PATTERNS) bắt nếu tác giả quên gỡ.
    kq6 = ket_qua_g6 if (ket_qua_g6 or {}).get("da_dung") else None
    # 17/11/2026: thiết kế không tính cỡ mẫu theo lực (định tính, tổng quan–gộp, dự báo) có n_adjusted = 0 — dùng N PI
    # đã chốt ở G3 (confirmed_n); trước đây bản thảo định tính in «Cỡ mẫu kế hoạch (G3): N = 0».
    n_ke_hoach = n_adjusted or g3_n_chot or n_adjusted
    # 24/12/2026: loại không có bảng đặc điểm người tham gia (SNP, một người bệnh) từng in khung Bảng 1 hai nhóm toàn ô
    # trống; G6 có bảng thật thì vẫn in bảng
    bo_bang1 = bool(thay_bang1 and kq6 and not kq6.get("bien_bang1") and not kq6.get("k_nghien_cuu"))
    if kq6:
        results_lines: list[str] = [
            "## III. KẾT QUẢ  *(ước tính: ~700 từ | nháp chép số từ G6 — CHỜ ĐỐI CHIẾU, CẦN KẾT QUẢ THẬT)*",
            "",
            f"> 🟠 **NHÁP KẾT QUẢ THẬT từ G6** — số chép NGUYÊN VĂN từ `{kq6['nguon']}` (tóm tắt G6 mang dấu sha256 "
            "trùng `DATA_LOCK_manifest.json`, hoặc tự ghi thời điểm sinh sau `locked_at`).  ",
            "> Máy KHÔNG tính lại: mọi số đã đối chiếu nguyên văn với tóm tắt G6 trước khi in theo quy ước số tiếng Việt (dấu "
            "phẩy thập phân, tỷ lệ in phần trăm); KẾT QUẢ THẬT chỉ được coi là chốt sau khi bác sĩ đối chiếu.  ",
            "> Mỗi dòng số mang nhãn «CẦN KẾT QUẢ THẬT — đối chiếu G6»: so với bảng G6 (`G6_table*.txt`) rồi xoá nhãn; "
            "xong toàn mục mới đặt `results_final=true` trong study_meta.json.  ",
            "> Phần G6 không có (" + ("" if khoi_tuyen_chon else "sàng lọc, ")
            + "kết cục phụ; giá trị từng biến Bảng 1 khi tóm tắt G6 chưa mang) vẫn là ô "
            "trống — KHÔNG điền số ước tính/giả định (KẾT QUẢ THẬT).  ",
            # không chữ số trong dòng chỉ dẫn: «§1 … sàng lọc» từng khớp mẫu «số người từng giai đoạn» của K18 (bằng
            # chứng giả cho STROBE 13a) — bằng chứng phải là câu tuyển chọn thật bên dưới
            *(["> Số ở mục Tuyển chọn chép từ sổ sàng lọc (sơ đồ luồng) — đã đủ số và khớp cộng trừ từng bước.  "]
              if khoi_tuyen_chon else []),
            "",
            f"**§1 Tuyển chọn — {flow_label}:**  ",
            # 22/11/2026: sổ sàng lọc đủ số + khớp số học ⇒ câu STROBE 13a–b / CONSORT 22a–b; không ⇒ ô chờ như cũ
            *(khoi_tuyen_chon or ["[CẦN KẾT QUẢ THẬT] Sàng lọc: N = ___; Đủ tiêu chí: N = ___.  "]),
            *kq6["s1"],
            *([] if ly_do_khong_co_mau else [_dong_co_mau_ke_hoach(
                n_ke_hoach, design_code, kq6.get("nguoi_gop"), don_vi_co_mau or "người tham gia",
                (cau_lech_phan_bo(n_ke_hoach) if cau_lech_phan_bo else "")
                + _bien_co_so_ke_hoach_g7(formula_used, kq6.get("tom_tat_g6")))]),
            *([] if khoi_tuyen_chon else ["*Lý do loại trừ chính:* [CẦN KẾT QUẢ THẬT — liệt kê số/lý do]  "]),
            f"*(Xem {flow_label} — sinh từ kết quả thật)*",
            "",
            *(["**§2 Đặc điểm các nguồn bằng chứng — Bảng 1:**  ",
               f"*Bảng 1. Đặc điểm của từng nguồn bằng chứng được đưa vào tổng quan (n = {kq6['k_nghien_cuu']} nguồn — "
               "G6)*  "]
              if kq6.get("don_vi_nguon") else
              ["**§2 Đặc điểm các nghiên cứu — Bảng 1:**  ",
               f"*Bảng 1. Đặc điểm các nghiên cứu được đưa vào tổng hợp (k = {kq6['k_nghien_cuu']} — G6)*  "]
              if kq6.get("k_nghien_cuu") else
              # 05/12/2026 (ITS): đơn vị của Bảng 1 là điểm thời gian của chuỗi, chia theo giai đoạn
              ["**§2 Đặc điểm của chuỗi — Bảng 1:**  ",
               f"*Bảng 1. Đặc điểm của chuỗi theo giai đoạn (N = {kq6['n_total_txt']} điểm thời gian — G6)*  "]
              if don_vi_diem else
              ["**§2 Đặc điểm nền:**  ", f"{thay_bang1}.  "] if bo_bang1 else
              ["**§2 Đặc điểm nền — Bảng 1:**  ",
               f"*Bảng 1. {ten_bang1 or 'Đặc điểm nền người tham gia'} (N = {kq6.get('n_bang1_txt') or kq6['n_total_txt']} — G6)*  "]),
            *([] if bo_bang1 else [*kq6["s2"], "", table1_shell]),
            "",
            *([*kq6["tuyen_chon_sap"], ""] if kq6.get("tuyen_chon_sap") else []),
            *_dong_tuong_dong_g7(_sap),
            khung_dt["nhan_ket_qua_chinh"],
            *(kq6["s3"] or ["[CẦN KẾT QUẢ THẬT — tóm tắt G6 không có ước lượng kết cục chính]  ", "",
                            *khung_dt["dong_bang_2"]]),
            "",
            *([*kq6["mo_ta"], ""] if kq6.get("mo_ta") else []),
            *([*kq6["phan_nhom"], ""] if kq6.get("phan_nhom") else []),
            *(kq6.get("tom_tat_phat_hien") or []),
            *(khoi_rob_me or []),
            *(["**§4 Kết cục phụ — Bảng 3:**  ",
               *(kq6.get("s4") or (["[CẦN KẾT QUẢ THẬT — tóm tắt G6 không chứa kết cục phụ; phân tích theo SAP "
                                    "§2/§8]  "] if khung_dt["co_phu_phan_tich"] else [])),
               *khung_dt["dong_phu_bo"],
               # 27/12/2026: số đã nằm trong bài thì dòng trỏ sang tệp Word của G6 là chữ thừa phản biện sẽ hỏi
               *(["*(Xem file Table3.docx — từ G6)*"] if not kq6.get("s4") and khung_dt["co_phu_phan_tich"] else []),
               ""] if khung_dt["co_ket_cuc_phu"] or kq6.get("s4") else []),
            *(kq6.get("da_so_sanh") or []),
            *(_khoi_ton_hai_ket_qua(kq6.get("ton_hai")) if design_code == "rct" else
              ["**§4b Tác hại theo nhóm:**  ", *kq6["ton_hai"], ""] if kq6.get("ton_hai") else []),
            khung_dt["nhan_do_nhay"],
            *(kq6["s5"] or ["[CẦN KẾT QUẢ THẬT — từ SAP sensitivity analysis (G4)]  ", ""]),
            *(kq6.get("hinh") or []),
            *(_kt.get("ket_qua") or []),
            *(_kc.get("ket_qua") or []),
            "---",
            "",
        ]
    else:
        results_lines = [
            "## III. KẾT QUẢ  *(ước tính: ~700 từ | Tự điền: ~5% — CẦN KẾT QUẢ THẬT)*",
            "",
            "> ⚠️ **TOÀN BỘ phần này yêu cầu KẾT QUẢ THẬT từ phân tích G6.**  ",
            "> Điền sau khi: G5 (DB closed) + G6 (R scripts chạy trên dữ liệu thật) hoàn tất.  ",
            "> Không được điền số liệu ước tính/giả định.  ",
            "",
            f"**§1 Tuyển chọn — {flow_label}:**  ",
            *([*khoi_tuyen_chon, *([] if ly_do_khong_co_mau else [_dong_co_mau_ke_hoach(
                n_ke_hoach, design_code, don_vi=don_vi_co_mau or "người tham gia")])] if khoi_tuyen_chon else [
                f"[CẦN KẾT QUẢ THẬT] Sàng lọc: N = ___; Đủ tiêu chí: N = ___; "
                f"Phân tích cuối: N = {n_viet(n_ke_hoach)} (kế hoạch).  ",
                "*Lý do loại trừ chính:* [CẦN KẾT QUẢ THẬT — liệt kê số/lý do]  "]),
            f"*(Xem {flow_label} — sinh từ kết quả thật)*",
            "",
            *(["**§2 Đặc điểm của chuỗi — Bảng 1:**  ",
               "*Bảng 1. Đặc điểm của chuỗi theo giai đoạn (N = [CẦN KẾT QUẢ THẬT] điểm thời gian)*  "]
              if don_vi_diem else
              ["**§2 Đặc điểm nền — Bảng 1:**  ",
               f"*Bảng 1. {ten_bang1 or 'Đặc điểm nền người tham gia'} (N = [CẦN KẾT QUẢ THẬT])*  "]),
            table1_shell,
            "",
            *_dong_tuong_dong_g7(_sap),
            khung_dt["nhan_ket_qua_chinh"],
            *(khung_dt["s3_khung"] or [
                "[CẦN KẾT QUẢ THẬT — điền sau khi chạy 03_analysis.R từ G6]  ",
                f"*[{nhan_effect if effect_val else 'Ước lượng hiệu quả'}] = ___ "
                "(95%CI: ___–___), p = ___ [CẦN KẾT QUẢ THẬT]*  "]),
            *khung_dt["dong_bang_2"],
            "",
            *(["**§4 Kết cục phụ — Bảng 3:**  ",
               *(["[CẦN KẾT QUẢ THẬT]  "] if khung_dt["co_phu_phan_tich"] else []),
               *khung_dt["dong_phu_bo"], "*(Xem file Table3.docx — từ G6)*", ""]
              if khung_dt["co_ket_cuc_phu"] else []),
            *(_khoi_ton_hai_ket_qua(None) if design_code == "rct" else []),
            khung_dt["nhan_do_nhay"],
            # 23/11/2026: đặc tả G6 đã liệt kê phân tích độ nhạy SAP cam kết ⇒ mỗi mục một dòng chờ kết quả thật
            *((ket_qua_g6 or {}).get("do_nhay_khung") or [
                "[CẦN KẾT QUẢ THẬT — từ SAP sensitivity analysis (G4)]  ",
                "*(Ví dụ: complete case vs MI; subgroup theo giới tính/tuổi...)*",
                ""]),
            *(_kt.get("ket_qua") or []),
            *(_kc.get("ket_qua") or []),
            "---",
            "",
        ]

    # ────────────────────────────────────────────────────────────────────────
    # BUILD MANUSCRIPT
    # ────────────────────────────────────────────────────────────────────────
    lines: list[str] = [
        "# A8 — BẢN THẢO IMRAD SKELETON (DRAFT — CHỜ KẾT QUẢ THẬT)",
        "",
        f"**Mã đề tài:** {study}  ",
        f"**Ngày sinh:** {run_date}  ",
        f"**Thiết kế:** {design_primary}  ",
        f"**Chuẩn báo cáo:** {reporting_std}  ",
        journal_line,
        f"**Giới hạn từ:** {word_limit} từ  ",
        "",
        "> ⚠️ **DRAFT — BẢN NHÁP TỰ ĐỘNG:**  ",
        ("> • Phần **Results** là NHÁP chép nguyên văn số từ G6 (mỗi dòng số mang nhãn đối chiếu); phần G6 không có "
         "và **Conclusions** là placeholder `[CẦN KẾT QUẢ THẬT]`.  " if kq6 else
         "> • Phần **Results** và **Conclusions** chứa TOÀN BỘ placeholder `[CẦN KẾT QUẢ THẬT]`.  "),
        *(["> • Dòng **Results** của Tóm tắt có câu kết cục chính. Muốn nêu thêm kết cục phụ hoặc mô hình thì lấy theo thứ "
           "tự của SAP, không chọn theo giá trị p, và chép đúng số ở mục Kết quả.  "]
          if NHAN_DOI_CHIEU_G6 in ket_qua_tom_tat_g7(kq6, bien_the) else []),
        "> • **KHÔNG điền số liệu giả** vào bất kỳ ô `[CẦN KẾT QUẢ THẬT]` nào.  ",
        "> • Các ô `[CẦN]` khác (tiêu đề, tác giả, cơ sở…) cần bác sĩ điền thông tin thực.  ",
        "> • PMIDs từ G0 dùng làm seed TLTK — **kiểm chứng tác giả/năm/trang toàn văn** trước khi nộp.  ",
        "> • Cần bác sĩ kiểm chứng toàn bộ nội dung trước khi nộp tạp chí.  ",
        "",
        "---",
        "",
        # ─── TIÊU ĐỀ ───
        "## TIÊU ĐỀ  *(ước tính: 0 từ — điền thủ công)*",
        "",
        f"> Gợi ý cấu trúc: [{design_primary}] của [{topic}]:  ",
        "> [kết cục chính] — [cơ sở/quần thể], [thời gian]  ",
        "> *(≤ 120 ký tự; phải chứa: thiết kế + quần thể + kết cục)*",
        *(_kt.get("goi_y_tieu_de") or []),
        "",
        "[CẦN — tiêu đề ngắn gọn ≤ 120 ký tự, chứa thiết kế + dân số + kết cục chính]",
        "",
        "---",
        "",
        # ─── TÁC GIẢ ───
        "## TÁC GIẢ  *(điền thủ công)*",
        "",
        "[CẦN — Họ Tên¹², Họ Tên², …]  ",
        "¹[CẦN Đơn vị/Bộ môn, Bệnh viện, Thành phố, Quốc gia]  ",
        "²[CẦN Đơn vị thứ 2 nếu có]  ",
        "**Tác giả liên lạc:** [CẦN Họ Tên, Email, ORCID]  ",
        "",
        f"{author_guide}",
        "",
        "---",
        "",
        # ─── TÓM TẮT CÓ CẤU TRÚC ───
        "## TÓM TẮT CÓ CẤU TRÚC  *(ước tính: ~200 từ khi hoàn chỉnh)*",
        "",
        "> **Lưu ý:** Mục Results và Conclusions trong tóm tắt **chỉ điền sau khi có kết quả thật.**",
        "",
        # 23/12/2026: bỏ câu khuôn «… là vấn đề lâm sàng quan trọng» — phản biện coi là câu không có thông tin
        f"**Background:** "
        # 24/12/2026: Tóm tắt không dẫn tài liệu (`ban_nop_g7._bo_trich_dan_tom_tat`); câu này dẫn đủ ở Giới thiệu
        f"{cau_so_nguon_g7(n_sr, n_rct, chu_de=_chu_de_lam_sang_g7(topic), design_code=design_code)}. "
        f"Tuy nhiên, {_ha_dau_giua_cau(gaps_text)}.  ",
        "",
        "**Objective:** [CẦN — câu hỏi PICO chính một câu]  ",
        "",
        f"**Design:** {design_primary}. Báo cáo theo chuẩn {reporting_std}{chuan_kem}.  ",
        "",
        "**Setting:** [CẦN — đơn vị/bệnh viện, tỉnh/thành, thời gian nghiên cứu]  ",
        "",
        "**Participants:** " + (f"{so_nguoi_tham_gia}; " if so_nguoi_tham_gia
                                else f"N kế hoạch = {n_viet(n_ke_hoach)}; " if n_ke_hoach else "")
        + "[CẦN tiêu chí nhận: …]; [CẦN tiêu chí loại: …]  ",
        "",
        *([f"**{nhan_phoi_nhiem_g7(design_code, bien_the)[0]}:** {exposure_compact}  ", ""]
          if khung_dt["co_dong_can_thiep"] else []),
        *khung_dt["tom_tat_ket_cuc"](outcome_primary_compact, outcome_secondary_compact),
        "",
        *_tt_truoc,
        f"**Results:** {ket_qua_tom_tat_g7(kq6, bien_the)}  ",
        "",
        *(dong_tac_hai_tom_tat_g7((kq6 or {}).get("ton_hai")) if design_code == "rct" else []),
        # 24/12/2026: dòng cấu phần định tính là KẾT QUẢ của phỏng vấn nên đứng sau Results, trước Conclusions
        *_tt_sau,
        "**Conclusions:** [CẦN KẾT QUẢ THẬT]  ",
        "",
        *_tt_cuoi,
        f"**Registration:** {registration}  ",
        "",
        # SỬA 16/11/2026 (giả lập trọn vòng): bản cũ ghép 5 chữ đầu của chủ đề thành «từ khoá» («Sử · dụng · thuốc ·
        # ức · chế») — rác mà người phản biện mô phỏng đã chỉ ra; từ khoá MeSH là việc của tác giả.
        "**Keywords:** [CẦN 3–5 MeSH terms chính thức]",
        "",
        "---",
        "",
        # ─── I. INTRODUCTION ───
        "## I. GIỚI THIỆU  *(ước tính: ~350 từ | Tự điền: ~70%)*",
        "",
        "**§1 Bối cảnh và gánh nặng bệnh:**  ",
        "[CẦN bổ sung: dịch tễ học/tỷ lệ mắc/gánh nặng kinh tế tại Việt Nam]. "
        f"{cau_so_nguon_g7(n_sr, n_rct, n_guideline, chu_de=_chu_de_lam_sang_g7(topic), design_code=design_code)}"
        # số đếm là số bản ghi mang nhãn loại xuất bản của PubMed, gồm cả phân tích thứ cấp của thử nghiệm
        f"{' (đếm theo phân loại xuất bản của PubMed)' if n_sr + n_rct + n_guideline > 0 else ''}{cite_intro_1}.  ",
        "",
        "**§2 Khoảng trống nghiên cứu:**  ",
        f"{cau_khoang_trong_g7(gaps_text, n_sr + n_rct + n_guideline, cite_intro_2)}. "
        + ((f"{_bc}.  " if (_bc := _bo_ve_khoang_trong_lap(boi_canh_vn, gaps_text)) else "  ") if boi_canh_vn else
           "[CẦN bổ sung: lý do cụ thể vì sao cần nghiên cứu thêm tại bối cảnh này "
           "(quần thể Việt Nam, hệ thống y tế, gene/lối sống đặc thù…)].  "),
        "",
        "**§3 Mục tiêu và giả thuyết:**  ",
        f"Nghiên cứu này sử dụng thiết kế {_ha_dau_giua_cau(design_primary)} nhằm [CẦN câu hỏi PICO chính]. " + (
            cau_gia_thuyet or "Chúng tôi giả thuyết rằng [CẦN nêu chiều hướng kỳ vọng của mối liên quan/hiệu quả].")
        + "  ",
        # 22/11/2026 (CONSORT 2025 mục 7: mục tiêu cụ thể về CẢ lợi ích và tác hại): thử nghiệm có tổn hại định trước ở
        # SAP §15 (`_sap_tom_tat` → «ton_hai») ⇒ nêu mục tiêu mô tả tác hại; SAP chưa định nghĩa ⇒ không nói. Định nghĩa
        # tổn hại (kèm ngưỡng huyết áp ghi «≥ 180/110 mmHg») đã in nguyên chữ SAP ở Phương pháp §3b — Đặt vấn đề chỉ nêu
        # mục tiêu, không lặp định nghĩa.
        # 22/11/2026 (giả lập biến thể — thử nghiệm không kém hơn): câu này từng nằm TRONG thân khối «§3» không nhãn ⇒
        # bộ dựng báo cáo tổng hợp (`bao_cao_tong_hop._bo_sung_gioi_thieu`) coi là phần đề cương đã phủ và bỏ, báo cáo
        # nghiệm thu mất mục tiêu tác hại (CONSORT 7) dù bản thảo có. Dòng mang nhãn «Nhãn: nội dung» — cùng quy ước
        # với các dòng chuẩn báo cáo của `khoi_chuan_bao_cao_g7` (không dấu *, vì «*Nhãn:*» không khớp mẫu nhãn).
        *(["Mục tiêu về tác hại: nghiên cứu đồng thời mô tả tác hại (biến cố bất lợi) ở từng nhóm theo định nghĩa định "
           "trước trong kế hoạch phân tích.  "] if design_code == "rct" and (sap_tom_tat or {}).get("ton_hai") else []),
        *(_kt.get("gioi_thieu") or []),
        "",
        "---",
        "",
        # ─── II. METHODS ───
        "## II. PHƯƠNG PHÁP  *(ước tính: ~700 từ | Tự điền: ~75%)*",
        "",
        "**§1 Loại nghiên cứu và chuẩn báo cáo:**  ",
        # 22/11/2026: design_primary đã mở bằng «Nghiên cứu …» — câu cũ in «Đây là nghiên cứu Nghiên cứu Đoàn hệ…»
        f"Đây là {loai_nghien_cuu_g7(_ten_thiet_ke)}, báo cáo theo chuẩn {reporting_std}{chuan_kem} "
        f"(xem Phụ lục — Checklist {reporting_std}).  ",
        *([hon_hop_cau + "  "] if hon_hop_cau else []),
        "",
        "**§2 Đối tượng nghiên cứu:**  ",
        "*Tiêu chí nhận:* [CẦN liệt kê cụ thể theo PICO P và SAP §1]  ",
        "*Tiêu chí loại:* [CẦN]  ",
        "*Cơ sở nghiên cứu:* [CẦN — tên bệnh viện/phòng khám, tuyến, địa bàn]  ",
        "*Thời gian thu thập:* [CẦN — từ tháng/năm đến tháng/năm]  ",
        *(khoi_doi_tuong or []),
        "",
        *([f"**§3 {nhan_phoi_nhiem_g7(design_code, bien_the)[1]}:**  ",
           exposure_label, exposure_block, "  "] if khung_dt["co_dong_can_thiep"]
          else ["**§3 Quy trình nghiên cứu định tính:**  "]),
        # 23/11/2026: chỉ thiết kế CÓ can thiệp mới hỏi ai thực hiện can thiệp
        *(["[CẦN bổ sung: ai thực hiện can thiệp, kiểm soát chất lượng/tuân thủ — "
           "không có trong REDCap dictionary]  "] if khung_dt["co_can_thiep"] else []),
        "",
        *(khoi_rct or []),
        *(khoi_chan_doan_du_bao or []),
        *(khoi_tong_quan or []),
        *(_kt.get("phuong_phap_3") or []),
        # 15/12/2026 (CONSORT-Outcomes 2022 ⇒ CONSORT 2025 mục 14): thử nghiệm nêu chỉ số phân tích + cách tổng hợp
        # của kết cục chính đã chốt ở G1 (`ket_cuc_consort`), ngay dưới dòng biến kết cục chính
        *khung_dt["muc_ket_cuc"](outcome_label, outcome_primary_block + (
            f"\n*Kết cục chính định trước — {ket_cuc_consort}.*" if ket_cuc_consort else ""), outcome_secondary_block),
        "",
        "**§5 Cỡ mẫu:**  ",
        # ★ VÁ 2026-07-28 — KHẲNG ĐỊNH TRẦN VỀ VIỆC CHƯA LÀM.
        # Câu cũ luôn mở đầu bằng "Cỡ mẫu được tính theo <công thức>" và kết bằng
        # "Cần {n_adjusted} người tham gia" — cả hai ở thể ĐÃ HOÀN THÀNH. Chạy thử
        # thật (đề tài chỉ có G0, không có G3): bản thảo in "Cỡ mẫu được tính theo
        # phương pháp thống kê phù hợp … Cần 0 người tham gia" — vừa khẳng định một
        # việc chưa làm, vừa in ra con số 0 như thể đó là kết quả tính toán.
        (
            f"Không tính cỡ mẫu: {_ha_dau(ly_do_khong_co_mau.split('—', 1)[-1].strip())}.  " if ly_do_khong_co_mau
            else cau_co_mau_g7(formula_used, sample_size_detail, effect_text, ket_cuc_co_mau, co_so_co_mau)
            if (formula_used and n_adjusted)
            # 16/11/2026: thiết kế KHÔNG tính N theo lực (tổng quan–gộp, định tính, dự báo) có N PI đã chốt ở G3.
            # 22/11/2026: N kèm ĐƠN VỊ «người» — K18 (TRIPOD+AI 10 «cỡ mẫu cuối cùng») đòi số kèm đơn vị; trước đó mục
            # chỉ «đạt» nhờ chữ «§2 Đối tượng» của dòng tên mục (K18 nay không nhận tên mục làm bằng chứng).
            else (f"Cỡ mẫu đã chốt ở G3: N = {n_viet(g3_n_chot)} người — "
                  f"{_N_THEO_THIET_KE.get(design_code, 'xem G3')} (chi tiết xem G3 checkpoint).{g3_tham_so}  ")
            if g3_n_chot
            else "[CẦN CỠ MẪU TỪ G3 — chưa có kết quả tính cỡ mẫu cho đề tài này. "
                 "KHÔNG viết 'cỡ mẫu được tính theo…' khi G3 chưa chạy; chạy "
                 "`python tools/run_g3_auto.py --study <mã>` rồi sinh lại bản thảo.]  "
        ),
        "",
        *khung_dt["muc_phan_tich"](sap_lock_text, _method_line, _cau_bien_luong + _cau_da_bien, nguong_alpha,
                                   khong_kiem_dinh or ""),
        *(_kc.get("phuong_phap") or []),
        "",
        *(_kt.get("phuong_phap") or []),
        *muc_sai_lech_g7(bias_controls, design_code, bien_phap_sai_lech),
        "**§7 Đạo đức và đăng ký:**  ",
        # ★ VÁ 2026-07-28 — ĐÂY LÀ ĐOẠN NGUY HIỂM NHẤT CỦA BẢN THẢO.
        # Câu cũ khẳng định TRẦN ba việc: "Nghiên cứu ĐƯỢC Hội đồng Đạo đức phê
        # duyệt", "Mọi người tham gia KÝ Phiếu đồng thuận", "THỰC HIỆN theo Tuyên
        # ngôn Helsinki". Chỉ SỐ IRB là [CẦN]; ba khẳng định kia đứng trần. Chạy thử
        # thật trên đề tài chưa từng nộp Hội đồng Đạo đức (không có G2 checkpoint):
        # bản thảo vẫn in nguyên ba câu đó. Nếu bác sĩ về sau chỉ điền số IRB vào ô
        # [CẦN] mà không đọc lại cả đoạn, bản thảo gửi tạp chí sẽ khẳng định đã làm
        # những việc chưa hề làm — đúng loại sai phạm liêm chính bị rút bài.
        # Nay: có bằng chứng G2 thật thì viết thể khẳng định; không có thì nói thẳng
        # là CHƯA, và không mượn danh Helsinki.
        (
            f"Nghiên cứu được Hội đồng Đạo đức phê duyệt (số: {irb_number}{irb_kem}"
            + ("" if mien_dong_thuan else f"; ICF phiên bản: {icf_version}") + "). "
            f"Đăng ký nghiên cứu: {registration}. "
            # VÁ 04/10/2026 (G7-04): IRB duyệt MIỄN đồng thuận ⇒ nói đúng điều đó; chưa có phiên bản ICF đã duyệt ⇒ ô
            # [CẦN] thay cho câu khẳng định; Helsinki theo hằng dùng chung (bản 2024, như G2/G10).
            + ("Hội đồng Đạo đức chấp thuận MIỄN lấy phiếu đồng thuận cho nghiên cứu này"
               + (f" vì {ly_do_mien}" if ly_do_mien else "") + ". " if mien_dong_thuan
               else "Mọi người tham gia ký Phiếu đồng thuận tự nguyện trước khi tham gia. "
               if not str(icf_version).startswith("[CẦN")
               else "[CẦN PHIÊN BẢN ICF ĐÃ DUYỆT — chưa được viết 'người tham gia đã ký phiếu đồng thuận'] ")
            + f"Thực hiện theo {S.TUYEN_NGON_HELSINKI} và TT43/2024/TT-BYT.  "
            if not str(irb_number).startswith("[CẦN")
            else "[CẦN — CHƯA CÓ PHÊ DUYỆT ĐẠO ĐỨC THẬT. Đề tài này chưa có "
                 "G2_checkpoint.json với số IRB. KHÔNG được viết 'nghiên cứu được Hội "
                 "đồng Đạo đức phê duyệt', 'mọi người tham gia đã ký ICF' hay 'thực hiện "
                 "theo Helsinki' trước khi việc đó xảy ra thật. Sau khi có quyết định "
                 "phê duyệt: điền số IRB, phiên bản ICF đã duyệt, số đăng ký nghiên cứu, "
                 "rồi sinh lại bản thảo.]  "
        ),
        "",
        "---",
        "",
        # ─── III. RESULTS ─── (khung trống, hoặc NHÁP chép từ G6 hợp lệ — N16; dựng ở results_lines phía trên)
        *results_lines,
        # ─── IV. DISCUSSION ───
        "## IV. BÀN LUẬN  *(ước tính: ~800 từ | Tự điền: ~30%)*",
        "",
        "**§1 Tóm tắt phát hiện chính:**  ",
        *([bl["phat_hien"] + "  ", *((kq6 or {}).get("cau_ket_cuc_phu") or [])] if bl.get("phat_hien") else [
            "[CẦN KẾT QUẢ THẬT — điền sau khi có Section III hoàn chỉnh]  ",
            "*(Bắt đầu bằng: 'Trong nghiên cứu [loại thiết kế] gồm N=[kết quả thật] người tham gia...')*"]),
        "",
        "**§2 Đối chiếu với y văn (Literature context):**  ",
        (bl.get("doi_chieu") or lit_compare_block) + "  ",
        "",
        "**§3 Giải thích cơ chế (Mechanistic interpretation):**  ",
        "[CẦN — giải thích sinh học/lâm sàng cho phát hiện sau khi có kết quả thật; cơ chế lấy từ y văn thì ghi "
        "«(PMID …)» ngay trong câu]  ",
        "",
        "**§4 Điểm mạnh (Strengths):**  ",
        # SỬA 2026-07-31 (audit tautology vòng 2, G7-AUTO-06): câu này TỪNG
        # khẳng định "SAP khóa trước khi xem dữ liệu" VÔ ĐIỀU KIỆN, không
        # branching theo g4_status/g4_lock_date — giống câu (2) ngay dưới đã
        # branching đúng theo n_adjusted. Một đề tài G4 còn PENDING (chưa
        # khóa SAP) vẫn tự nhận đã kiểm soát sai lệch này.
        (
            f"*(1)* Thiết kế {_ha_dau_giua_cau(design_primary)} với "
            f"{'kế hoạch phân tích' if design_code == 'qualitative' else 'SAP'} khoá trước khi xem dữ liệu "
            f"(G4, khoá {g4_lock_date}) giảm sai lệch do chọn phép phân tích sau khi thấy số liệu.  "
            if g4_status == "LOCKED" and g4_lock_date
            else f"*(1)* [CẦN — SAP CHƯA khóa (G4 hiện {g4_status}); KHÔNG viết "
                 "\"SAP khóa trước khi xem dữ liệu\" cho tới khi G4 thật sự LOCKED. "
                 f"Thiết kế {design_primary} vẫn là điểm mạnh dự kiến sau khi SAP khóa.]  "
        ),
        *diem_manh_tu_du_kien_g7(
            n_adjusted=n_adjusted, formula_used=formula_used, sample_size_detail=sample_size_detail,
            effect_text=effect_text, g3_n_chot=g3_n_chot, design_code=design_code, bias_controls=bias_controls,
            tom_tat_g6=(kq6 or {}).get("tom_tat_g6"), sap_tom_tat=sap_tom_tat, diem_manh_g6=bl.get("diem_manh"),
            khong_tinh_co_mau=bool(ly_do_khong_co_mau), don_vi=don_vi_dem),
        "",
        "**§5 Hạn chế (Limitations):**  ",
        *([bl["han_che"] + "  "] if bl.get("han_che") else [
            "[CẦN — liệt kê hạn chế cụ thể của thiết kế và thực hiện nghiên cứu này.  ",
            f"Ví dụ với {design_primary}: "
            + ("thiếu ngẫu nhiên hóa có thể có confounding chưa đo được; " if "cohort" in design_code else "")
            + ("cỡ mẫu có thể không đủ cho subgroup nhỏ; " if n_adjusted < 500 else "")
            # 27/12/2026: nghiên cứu cắt ngang không theo dõi ai nên không có mất theo dõi
            + ("phơi nhiễm và kết cục đo cùng lúc nên không nói được cái nào có trước; một cơ sở nên khó suy rộng...]  "
               if design_code == "cross_sectional" else
               "LTFU có thể không ngẫu nhiên; dữ liệu tự báo cáo có recall bias...]  ")]),
        *(_kt.get("ban_luan_han_che") or []),
        "",
        "**§6 Ý nghĩa lâm sàng và chính sách (Implications):**  ",
        (bl.get("ham_y") or "[CẦN — tác động với thực hành lâm sàng + khuyến cáo + hướng nghiên cứu tiếp theo; câu dẫn "
         "hướng dẫn hay nghiên cứu khác thì ghi «(PMID …)» ngay trong câu]") + "  ",
        *(_kt.get("ban_luan_ap_dung") or []),
        "",
        "---",
        "",
        # ─── V. CONCLUSION ───
        "## V. KẾT LUẬN  *(ước tính: ~80 từ | Tự điền: 0% — CẦN KẾT QUẢ THẬT)*",
        "",
        "[CẦN KẾT QUẢ THẬT — 2–3 câu tóm tắt:  ",
        "*(1) Phát hiện chính (kết quả thật)"
        + ("; đề tài hỗn hợp: thêm câu trả lời mục tiêu của cấu phần định tính"
           if any("Cấu phần định tính:" in x for x in _kt.get("tom_tat") or []) else "")
        + ";  ",
        "*(2) Ý nghĩa lâm sàng + đối tượng áp dụng;  ",
        "*(3) Khuyến nghị/hướng nghiên cứu tiếp]  ",
        "",
        "---",
        "",
        # ─── LỜI CẢM ƠN ───
        "## LỜI CẢM ƠN",
        "",
        f"[CẦN — tài trợ (tên tổ chức, mã số đề tài nếu có); "
        f"IRB: {irb_number}; hỗ trợ kỹ thuật/thống kê; "
        "bệnh nhân tham gia; nhân viên y tế hỗ trợ thu thập dữ liệu]  ",
        "*(Không liệt kê AI là tác giả. Dùng AI khi viết bài thì nêu ở mục này, ICMJE mục II.A.3)*",
        "",
        "---",
        "",
        # ─── KHAI BÁO ───
        "## KHAI BÁO",
        "",
        "**Xung đột lợi ích (COI):**  ",
        "[CẦN — xem Tài liệu 8 G2; điền theo ICMJE form đầy đủ cho từng tác giả]  ",
        "",
        "**Tài trợ:**  ",
        "[CẦN — tên tổ chức, mã số, vai trò nhà tài trợ trong nghiên cứu]  ",
        "",
        "**Công cụ AI:**  ",
        # 24/12/2026: gọi đúng tên «trí tuệ nhân tạo» (G8-AUTO-06 và tạp chí tìm theo tên này) và bỏ mã cổng nội bộ.
        f"Các tác giả dùng {CONG_CU_AI} để hỗ trợ {VIEC_CUA_AI}. "
        "Mọi nội dung khoa học được tác giả kiểm chứng độc lập. "
        "Công cụ này không được liệt kê là tác giả (ICMJE, bản cập nhật tháng 1/2026, Mục V).  ",
        "",
        "**Đóng góp tác giả (CRediT):**  ",
        "[CẦN — Conceptualization: ...; Methodology: ...; Data collection: ...; "
        "Analysis: ...; Writing-Original draft: ...; Review/Editing: ...; "
        "Supervision: ...; Funding acquisition: ...]  ",
        "",
        *(_kc.get("khai_bao") or []),
        "**Tính có sẵn dữ liệu:**  ",
        # SỬA 2026-07-31 (audit tautology vòng 2, G7-AUTO-06): câu này TỪNG in
        # cứng "đã được IRB phê duyệt" VÔ ĐIỀU KIỆN, không branching theo
        # irb_number như khối Methods §7 đã vá 2026-07-28 — một đề tài CHƯA
        # có phê duyệt đạo đức thật vẫn khẳng định đã có, đúng loại sai phạm
        # liêm chính bị rút bài nếu bác sĩ không đọc lại kỹ trước khi nộp.
        # 22/11/2026 (K18, CONSORT 2025 mục 4): tác giả đã khai (phiếu G9 đã chốt / tuyên bố G7) ⇒ in đúng lời khai, kể
        # cả khi quyết định là KHÔNG chia sẻ — câu cũ bên dưới khẳng định «có thể cung cấp theo yêu cầu» bất kể lời khai.
        # 22/11/2026 (chiều — luật liêm chính: không câu khẳng định chung chung): chưa có lời khai ⇒ ô [CẦN] nói rõ thiếu
        # gì, thay câu «có thể cung cấp theo yêu cầu hợp lý…» mà không ai khai (CONSORT 4, TRIPOD+AI 18e/18f).
        (
            f"{_kc['chia_se']}  "
            if _kc.get("chia_se")
            else _o_can("tuyên bố chia sẻ dữ liệu: dữ liệu cá nhân đã khử định danh, mã phân tích, nơi và cách truy "
                        "cập, hoặc lý do không chia sẻ") + "  "
            if not str(irb_number).startswith("[CẦN")
            else "[CẦN — CHƯA có phê duyệt đạo đức thật; KHÔNG viết \"đã được IRB "
                 "phê duyệt\" cho tới khi có G2 thật. Sau khi có quyết định phê "
                 "duyệt: điền lại câu tính có sẵn dữ liệu theo đúng điều kiện IRB "
                 "đã duyệt.]  "
        ),
        "",
        "---",
        "",
        # ─── TÀI LIỆU THAM KHẢO ───
        "## TÀI LIỆU THAM KHẢO (Vancouver format)",
        "",
        "> ⚠️ **Kiểm chứng bắt buộc trước khi nộp:**  ",
        "> • Xác minh tác giả/volume/số/trang toàn văn cho mỗi PMID  ",
        "> • Dùng agent `kiem-chung-trich-dan` hoặc PubMed trực tiếp  ",
        "> • Định dạng Vancouver đầy đủ (theo hướng dẫn tác giả tạp chí)  ",
        "",
        ref_block,
        "",
        "*(Danh sách PMID seed từ G0 — cần bổ sung thêm sau khi viết bàn luận và giới thiệu đầy đủ)*",
        "",
        "---",
    ]

    lines = [_bo_dong_bat_cheo_lap_g7("\n".join(lines))]
    return _phu_luc_phuong_phap_g7("\n".join(lines))


# ════════════════════════════════════════════════════════════════════════════
# 5. SINH CHECKLIST BÁO CÁO
# ════════════════════════════════════════════════════════════════════════════

#: 22/11/2026 (chiều — điều phối: «bảng kiểm tự đánh ☑ mà không kiểm»): chuẩn chính của phụ lục bảng kiểm G7 ⇔ tên chuẩn
#: của K18 (`tieu_chi_ban_thao`). Dấu ☑ CHỈ đặt khi K18 chấm mục đó «dat» trên CHÍNH bản thảo; mục khác ghi đúng trạng
#: thái (chưa báo cáo · không áp dụng · chưa đo được) và KHÔNG mang ô [CẦN] — bước «tác giả điền ô» của giả lập từng điền
#: «☑ đã báo cáo trong bản thảo» vào mọi ô ☐ [CẦN] của bảng kiểm (vd STROBE 16a của cắt ngang mô tả dù bản thảo ghi
#: «chưa phân tích ở đợt này»).
CHUAN_K18_BANG_KIEM = {"rct": "CONSORT 2025", "cross_sectional": "STROBE 2007", "cohort": "STROBE 2007",
                       "case_control": "STROBE 2007", "diagnostic": "STARD 2015", "prediction": "TRIPOD+AI 2024",
                       "sr_ma": "PRISMA 2020", "qualitative": "SRQR 2014"}


def chuan_bai_bao_bien_the_g7(design_code: str, bien_the: Optional[str]) -> str:
    """Chuẩn bài báo của biến thể THAY chuẩn chính của mã chuỗi (11/12/2026, YC-06): tổng quan phạm vi báo cáo theo
    PRISMA-ScR 2018, không theo PRISMA 2020 — cùng bảng thay K18 dùng (`tieu_chi_ban_thao.THAY_BAI_BAO_BOI_BIEN_THE`).
    "" khi không có biến thể hoặc biến thể chỉ CỘNG chuẩn (bảng kiểm mở rộng như cũ)."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    goc = CHUAN_K18_BANG_KIEM.get(design_code, "")
    for ten, _n in chuan_bien_the_ban_thao(design_code, bien_the):
        if goc and goc in TCB.THAY_BAI_BAO_BOI_BIEN_THE.get(ten, ()):
            return ten
    return ""


def bang_kiem_chinh_g7(design_code: str, bien_the: Optional[str], items: list, reporting_std: str,
                       std_total: int) -> tuple:
    """(chuẩn K18, mục, nhãn, tổng) của khối bảng kiểm CHÍNH: biến thể thay chuẩn ⇒ mục của chuẩn biến thể theo K18
    (`danh_sach_muc_ban_thao`) — bản thảo tổng quan phạm vi từng kèm bảng kiểm PRISMA 2020 «chưa đo được» toàn bộ."""
    thay = chuan_bai_bao_bien_the_g7(design_code, bien_the)
    if not thay:
        return CHUAN_K18_BANG_KIEM.get(design_code, ""), items, reporting_std, std_total
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    muc = [(m.ma, m.chu_de or m.tieu_chi, False) for m in TCB.danh_sach_muc_ban_thao(thay, design_code, bien_the) or []]
    return thay, muc, thay, len(muc)


DAU_DAT_K18 = "☑ đã báo cáo"
_DAU_THIEU_K18 = "☐ chưa báo cáo"
_DAU_KAD_K18 = "— không áp dụng"
_DAU_CHUA_DO_K18 = "☐ chưa đo được"


def _theo_cum_g7(out_dir: Path) -> bool:
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    return bool(BTTK.ngau_nhien_theo_cum(_doc_meta_g7(out_dir)))


def chuan_kem_g7(out_dir: Path, chuan_chinh: str = "") -> str:
    """« và phần mở rộng … cho thử nghiệm theo cụm» đứng sau tên chuẩn báo cáo (23/12/2026: bản thảo thử nghiệm cụm chỉ
    khai CONSORT 2025 trong khi đã viết theo phần mở rộng cho cụm); không có chuẩn kèm ⇒ chuỗi rỗng.
    24/12/2026 (đọc bài liên quan di truyền, bài không kém hơn): Tóm tắt và Phương pháp chỉ khai chuẩn gốc trong khi bài
    viết theo STREGA, hoặc theo phần mở rộng cho thử nghiệm không kém hơn ⇒ kèm chuẩn riêng của biến thể (trừ chuẩn đã là
    `chuan_chinh` và SPENT, chuẩn của đề cương) và phần mở rộng CONSORT khi giả thuyết so với biên."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ten = [BTTK.RCT_THEO_CUM["chuan_kem"]] if _theo_cum_g7(out_dir) else []
    if str(_doc_json_g7(Path(out_dir) / "G3_checkpoint.json").get("hypothesis_type") or "") in _KHUNG_GIA_THUYET_VI:
        ten.append("phần mở rộng CONSORT 2012 cho thử nghiệm không kém hơn và tương đương")
    ten += [c[0] for c in (BTTK.BIEN_THE.get(bien_the_g7(out_dir)) or {}).get("chuan_bao_cao") or ()
            if c[0] != chuan_chinh and not c[0].startswith("SPENT")]
    return ("" if not ten else " và " + ten[0] if len(ten) == 1 else ", " + _noi_va(ten))


def chuan_kem_dinh_tinh_g7(meta: dict) -> str:
    """« và COREQ 2007» cho đề tài định tính có phỏng vấn hoặc nhóm tiêu điểm (24/12/2026): COREQ chỉ dành cho hai cách
    thu thập đó; SRQR là chuẩn chung. Bản cũ in nguyên chữ của bảng chọn «COREQ (phỏng vấn/focus group) hoặc SRQR»."""
    cach = _gia_tri_chot(((meta.get("gate_params") or {}).get("G1") or {}).get("data_collection_method")).casefold()
    return " và COREQ 2007" if re.search(r"phỏng vấn|nhóm tiêu điểm|thảo luận nhóm|focus group|interview", cach) else ""


def ten_thiet_ke_g7(design_primary: str, bien_the: Optional[str], theo_cum: bool = False) -> str:
    """Tên thiết kế in trong bản thảo (§1 Loại nghiên cứu, Điểm mạnh) — 06/12/2026 (M7, trọn vòng `cohort_quasi`): mã
    chuỗi của biến thể chỉ là KHUÔN phân tích (can thiệp có nhóm chứng không ngẫu nhiên chạy trên khuôn thuần tập), nên
    bản thảo từng tự gọi nghiên cứu bán thực nghiệm là «đoàn hệ (Cohort)» — sai tên thiết kế (STROBE 4, TREND 1).
    Biến thể có tên trong sổ `bien_the_thiet_ke.BIEN_THE` ⇒ dùng tên đó (viết hoa chữ đầu); không có ⇒ giữ tên G1.
    Biến thể chỉ là phép phân tích (`ten_ghep`: đo lặp, nguy cơ cạnh tranh) ⇒ tên G1 rồi tới cụm đó (25/12/2026: bài
    thuần tập có nguy cơ cạnh tranh không nêu mình là thuần tập, bài ngẫu nhiên đo lặp không nêu mình là ngẫu nhiên).
    `theo_cum` (23/12/2026): thử nghiệm ngẫu nhiên theo cụm phải tự gọi đúng tên (CONSORT cụm mục 1a, 1b)."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    if theo_cum:
        return BTTK.RCT_THEO_CUM["ten"]
    muc = BTTK.BIEN_THE.get(str(bien_the or "").strip()) or {}
    if muc.get("ten_ghep") and str(design_primary or "").strip():
        return f"{str(design_primary).strip()}, {muc['ten_ghep']}"
    ten = str(muc.get("ten") or "").strip()
    return CTB.hoa_dau(ten) if ten else design_primary


def bien_the_g7(out_dir: Path) -> str:
    """Mã biến thể thiết kế của đề tài (`gate_params.G1.bien_the_thiet_ke.ma`; "" khi không khai) — 05/12/2026: K18 trên
    bản thảo cộng chuẩn báo cáo riêng của biến thể (CONSORT crossover 2019, CONSORT-SW 2018…)."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415

    return KCM.bien_the_tu_meta(_doc_meta_g7(out_dir))


def che_o_nho_g7(md: str, out_dir: Path, study: str) -> tuple[str, str]:
    """Bản công bố của bản thảo theo quy tắc ô nhỏ của SAP (23/12/2026): (bản thảo, dòng báo màn hình). Ghi nhật ký
    `G7_CHE_O_NHO_<mã>.json` — ô nào bị gộp, che, vì câu nào của SAP; không ghi số thật (số đủ ở tệp kết quả G6). SAP không
    ghi quy tắc ⇒ trả nguyên văn, không ghi tệp (tệp của lượt trước thì ghi lại trạng thái)."""
    import hop_dong_sap as HD  # noqa: PLC0415 — tên tệp SAP chỉ khai ở hợp đồng SAP

    mn = mat_na_g7(out_dir, study)
    qt, p = mn["quy_tac"], Path(out_dir) / CON.TEP_NHAT_KY.format(study=study)
    ghi = {"study": study, "trang_thai": qt["trang_thai"], "nguong": qt["nguong"], "phan_con_lai": qt["phan_con_lai"],
           "cau_sap": qt["cau"], "ly_do": qt["ly_do"], "nguon_sap": HD.ten_sap(study),
           **({"nguong_khac": qt["nguong_khac"]} if qt.get("nguong_khac") else {})}
    bao = f"Quy tắc công bố ô nhỏ của SAP: chưa đọc được ngưỡng — {qt['ly_do']}"
    if qt["trang_thai"] == CON.CO:
        luong = mn["luong"]["nhat_ky"] if mn["luong"] else []
        o_luong = [o for ds in (mn["luong"]["nhanh"] if luong else {}).values() for b in ds for o in (b, *b["ly_do"])]
        md, nk = CON.che_ban_thao(md, qt["nguong"], mn["dap_ung"], qt["gop"], qt["bo_tong"],
                                  da_che_san=any(o.get("che") for o in o_luong) or bool((mn["dap_ung"] or {}).get("che")),
                                  con_lai=qt["phan_con_lai"])
        bd = G7Q._read_json(Path(out_dir) / "G6_bieu_do.json")
        hinh = [x for x in (bd.get("hinh") or []) if isinstance(x, dict) and x.get("trang_thai") == "DA_VE" and x.get("tep")]
        ghi.update(bang_va_cau=nk, luong_nguoi_tham_gia=luong, hinh=hinh_cong_bo_g7(out_dir, hinh, ve=False)[2])
        bao = f"Quy tắc công bố ô nhỏ của SAP (dưới {qt['nguong']} người): {len(nk) + len(luong)} chỗ gộp hoặc che — {p.name}"
    elif qt["trang_thai"] == CON.KHONG_CO:
        bao = ""
        if not p.is_file():
            return md, bao
    p.write_text(json.dumps(ghi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return md, bao


def ket_qua_k18_g7(md: str, design_code: str, bien_the: Optional[str] = None) -> dict:
    """{chuẩn: {mã: KetQua}} của K18 trên bản thảo (`doi_chieu_ban_thao`, chế độ tự nhận: còn ô [CẦN…] ⇒ nháp — mục
    Kết quả/Bàn luận «chưa đo»). Chỉ chấm THÂN bài: cắt từ phụ lục bảng kiểm trở đi (ô/ghi chú của chính phụ lục không
    được làm bản nộp thành «bản nháp»). K18 lỗi ⇒ {} (mọi dòng ghi «chưa đo được», không bao giờ ☑). `bien_the`: mã biến
    thể thiết kế (`bien_the_g7`) — chuẩn riêng của biến thể được chấm cùng."""
    try:
        import the_le_tap_chi as TL  # noqa: PLC0415
        import tieu_chi_ban_thao as TCB  # noqa: PLC0415

        # ô chờ của phần riêng bản gửi đi (tên bài, tóm tắt tiếng Anh…) không làm bài đã có số liệu thành bản nháp
        kq = TCB.doi_chieu_ban_thao(TCB.than_bai(TL.O_CHO.sub("", md)), design_code, bien_the=bien_the)
    except Exception:  # noqa: BLE001 — bảng kiểm không được chặn việc sinh bản thảo; vắng K18 ⇒ không đánh dấu đạt
        return {}
    ra: dict = {}
    for r in kq.get("ket_qua") or []:
        ra.setdefault(r.chuan, {})[r.ma] = r
    return ra


def _k18_cua_muc(ds: Optional[dict], ma: str, chuan: str = "") -> list:
    """Mục K18 ứng với mã bảng kiểm G7: trùng mã; SRQR «n» ⇔ «Sn»; mã gộp «6» ⇔ mọi mục con «6a», «6b»…; mã của phần mở
    rộng không kém hơn «2a-NI» ⇔ «2a» (25/12/2026)."""
    ds = ds or {}
    ma = re.sub(r"-NI$", "", ma)
    if ma in ds:
        return [ds[ma]]
    if chuan.startswith("SRQR") and f"S{ma}" in ds:
        return [ds[f"S{ma}"]]
    return [v for k, v in ds.items() if re.fullmatch(re.escape(ma) + r"[a-z]", k)]


def _ghi_chu_bang_kiem(t: str) -> str:
    """Ghi chú một ô bảng kiểm: một dòng, không «|» và không ngoặc vuông (ghi chú K18 chứa «[CẦN…]» từng làm bộ quét ô
    và chế độ nộp của K18 coi chính phụ lục là ô chờ điền), tối đa 600 ký tự, cắt ở ranh giới từ (25/12/2026: mô tả
    mục của chuẩn giai thừa từng cụt giữa chữ ở ký tự 160)."""
    t = re.sub(r"\s+", " ", str(t or "")).replace("|", "/").replace("[", "(").replace("]", ")").strip()
    return t if len(t) <= 600 else t[:597].rsplit(" ", 1)[0] + " (…)"


def o_trang_thai_k18(ds_kq: list) -> tuple[str, str]:
    """(dấu, ghi chú) cho một dòng bảng kiểm từ các KetQua K18 của mục đó."""
    if not ds_kq:
        return _DAU_CHUA_DO_K18, "K18 chưa có tiêu chí tự động cho mục này — đối chiếu tay"
    tt = {r.trang_thai for r in ds_kq}
    if tt <= {"khong_ap_dung"}:
        return _DAU_KAD_K18, _ghi_chu_bang_kiem(ds_kq[0].ly_do or "K18: không áp dụng")
    if tt <= {"dat", "khong_ap_dung"}:
        noi = "; ".join(dict.fromkeys(r.noi_bao_cao for r in ds_kq if r.noi_bao_cao))
        return DAU_DAT_K18, _ghi_chu_bang_kiem(noi) or "K18: đạt trên bản thảo này"
    if tt & {"thieu", "canh_bao"}:
        thieu = "; ".join(x for r in ds_kq for x in r.thieu) or "chưa đủ yếu tố"
        return _DAU_THIEU_K18, _ghi_chu_bang_kiem("K18 thiếu: " + thieu)
    return _DAU_CHUA_DO_K18, _ghi_chu_bang_kiem(next((r.ly_do for r in ds_kq if r.ly_do), "") or "K18 chưa đo được")


def _render_checklist_block(items: list, reporting_std: str, std_total_items: int,
                            k18: Optional[dict] = None, chuan_k18: str = "") -> tuple[str, int, int]:
    """Sinh 1 khối bảng checklist (header+rows+footer) cho MỘT chuẩn báo cáo.
    Trả về (markdown, số dòng ☑, row_total) — tách từ generate_checklist()
    2026-07-23 (vòng 11) để dùng lại cho checklist phụ trợ specialist_modules
    (vd CHEERS 2022 đi kèm CONSORT/STROBE khi có cấu phần kinh tế y tế).

    22/11/2026 (chiều): trạng thái từng dòng lấy từ K18 trên chính bản thảo (`k18` = {mã: KetQua} của `chuan_k18`);
    không có K18 cho chuẩn này ⇒ mọi dòng «chưa đo được». Cờ `auto` của CHECKLIST_ITEMS KHÔNG còn quyết định dấu ☑
    (cờ tĩnh không biết bản thảo đã viết gì)."""
    header = (
        f"\n## PHỤ LỤC — CHECKLIST {reporting_std} "
        f"({std_total_items} mục tổng | trạng thái do K18 chấm trên bản thảo)\n\n"
        "| Mục | Nội dung yêu cầu | Trạng thái (K18) | Nơi báo cáo, ghi chú |\n"
        "|-----|------------------|:------------:|--------|\n"
    )
    dem = {DAU_DAT_K18: 0, _DAU_THIEU_K18: 0, _DAU_KAD_K18: 0, _DAU_CHUA_DO_K18: 0}
    rows = []
    for item_id, desc, _auto in items:
        status, note = o_trang_thai_k18(_k18_cua_muc(k18, str(item_id), chuan_k18))
        dem[status] += 1
        rows.append(f"| {item_id} | {desc} | {status} | {note} |")

    # SỬA (vòng 5, 2026-07-17): std_total_items là TỔNG MỤC CHÍNH THỨC của chuẩn
    # (vd "27 mục PRISMA 2020") — dùng đúng cho header. Nhưng bảng thực tế có
    # NHIỀU DÒNG HƠN vì mục con chữ cái (10a/10b, 13a-13f...) được liệt kê thành
    # dòng riêng — dùng std_total_items làm mẫu số ở đây đếm sai số dòng thật
    # trong bảng vừa in (phát hiện: sai lệch ở CẢ 6 thiết kế đang có, vd rct khai
    # 30 mục nhưng bảng có 42 dòng). Đổi mẫu số về len(items) — đúng số dòng bảng.
    row_total = len(items)
    footer = (
        f"\n**Tổng kết:** {dem[DAU_DAT_K18]}/{row_total} dòng checklist đã báo cáo theo K18; "
        f"{dem[_DAU_THIEU_K18]} chưa báo cáo; {dem[_DAU_KAD_K18]} không áp dụng; "
        f"{dem[_DAU_CHUA_DO_K18]} chưa đo được.  \n"
        "\n*Bảng kiểm chấm lại tự động khi gỡ khung bản nộp (`go_khung_ban_thao_g7.py`); đối chiếu với tác giả chính "
        "trước khi nộp.*\n"
    )
    return header + "\n".join(rows) + "\n" + footer, dem[DAU_DAT_K18], row_total


# Phần mở rộng CONSORT 2010 cho thử nghiệm không kém hơn và tương đương (Piaggio 2012, doi:10.1001/jama.2012.87802):
# bản thảo có giả thuyết này phải kèm thêm 12 mục, xem `bang_kiem_bao_cao.CONSORT_NI_EXTENSION_ITEMS`.
CONSORT_NI_EXTENSION_ITEMS = BKC.CONSORT_NI_EXTENSION_ITEMS
#: khối bảng kiểm mà tiêu đề không mang tên chuẩn của K18 ⇒ tên chuẩn K18. 25/12/2026: khối không kém hơn không nối với
#: K18 nên cả 11 dòng in «chưa đo được», trong khi K18 có tiêu chí cho phần mở rộng này từ 22/11/2026.
_TEN_KHOI_SANG_K18 = (("Non-inferiority/Equivalence Extension", "CONSORT NI 2012"),)
#: nhóm mục K18 không phải một chuẩn báo cáo có bảng kiểm gốc ⇒ không in thành khối gửi tạp chí
KHONG_IN_KHOI = frozenset({"Việt Nam"})


def chuan_cua_khoi_g7(tieu_de: str, ten_k18: Iterable[str]) -> str:
    """Tên chuẩn K18 của một khối «## PHỤ LỤC — CHECKLIST …»; "" khi không có chuẩn nào ứng với tiêu đề."""
    return (next((c for dau, c in _TEN_KHOI_SANG_K18 if dau in tieu_de), "")
            or next((t for t in ten_k18 if t in tieu_de), ""))


def _khoi_mo_rong_g7(chuan: str, loi: str, nguon: str, ds: Optional[dict]) -> str:
    """Một khối «Bảng kiểm mở rộng bắt buộc» — cùng tiêu đề để `cap_nhat_bang_kiem_k18` chấm lại khi gỡ khung."""
    than = "\n".join(_dong_bang_kiem_mo_rong(chuan, ds)) + "\n"
    return (
        "\n---\n"
        f"\n### 📋 Bảng kiểm mở rộng bắt buộc: {chuan}\n"
        f"\n> {loi} — trạng thái từng mục do K18 chấm trên bản thảo; đối chiếu thêm BẢNG KIỂM GỐC của {chuan}; KHÔNG "
        "thay checklist chính ở trên.\n"
        f"> Nguồn: {nguon or '[CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC — chưa có trích dẫn đã kiểm cho chuẩn này]'}\n"
        f"\n| Mục bảng kiểm {chuan} (theo bảng kiểm gốc) | Ghi chú K18 | Trạng thái |\n"
        "|---|---|---|\n"
        + than
    )


#: 25/12/2026: tên đọc của chuẩn ở bài gửi đi và bảng kiểm gửi kèm. Tên trong máy («CONSORT Cluster 2012») không phải tên
#: mà tạp chí hay nhóm tác giả chuẩn dùng; chuẩn không có ở đây giữ tên gốc (STROBE 2007, SQUIRE 2.0, CENT 2015…).
TEN_DOC_CHUAN = {ten: f"phần mở rộng CONSORT 2010 cho {cho}" for ten, cho in (
    ("CONSORT Cluster 2012", "thử nghiệm theo cụm"),
    ("CONSORT NI 2012", "thử nghiệm không kém hơn và tương đương"),
    ("CONSORT-SW 2018", "thử nghiệm bậc thang theo cụm"),
    ("CONSORT crossover 2019", "thử nghiệm bắt chéo"),
    ("CONSORT factorial 2023", "thử nghiệm giai thừa"),
    ("CONSORT Pilot 2016", "thử nghiệm thí điểm và tính khả thi"))}


def ten_doc_chuan_g7(chuan: str) -> str:
    """Tên chuẩn viết trong bài gửi tạp chí."""
    return TEN_DOC_CHUAN.get(chuan, chuan)


def nguon_chuan_g7(chuan: str) -> str:
    """Trích dẫn đã kiểm của một chuẩn báo cáo; "" khi sổ chưa có."""
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    return KCM.NGUON_CHUAN.get(chuan) or TC.NGUON_CHUAN_THEM.get(chuan) or TCB.NGUON_CHUAN_BAN_THAO.get(chuan, "")


def chuan_ban_gui_g7(k18: dict, design_code: str, bien_the: Optional[str] = None) -> list:
    """Các chuẩn báo cáo áp cho bài theo thứ tự in: chuẩn chính của thiết kế trước, rồi các chuẩn áp thêm."""
    chinh = chuan_bai_bao_bien_the_g7(design_code, bien_the) or CHUAN_K18_BANG_KIEM.get(design_code, "")
    ten = [c for c in k18 if c not in KHONG_IN_KHOI]
    return [c for c in ten if c == chinh] + [c for c in ten if c != chinh]


def chuan_khai_chua_cham_g7(out_dir: Path, k18: dict, design_code: str, bien_the: Optional[str] = None) -> list:
    """Chuẩn mở rộng đề tài đã khai ở G1 (`reporting_extensions`) mà K18 không chấm trên bài: chưa có tiêu chí."""
    g1 = (_doc_json_g7(Path(out_dir) / "G1_checkpoint.json").get("design") or {}).get("reporting_extensions") or []
    co = {**dict.fromkeys(k18, {"": None}), **dict.fromkeys(chuan_bi_thay_g7(design_code, bien_the), {"": None})}
    return [str(c) for c in g1 if not _k18_chuan_mo_rong(str(c), co)]


def _o_noi_bao_cao(r: Any) -> str:
    """Ô cuối của bảng kiểm gửi tạp chí: nơi báo cáo, lý do không áp dụng, hoặc phần còn thiếu — viết cho biên tập
    viên, không có chữ của bộ chấm."""
    if r.trang_thai == "dat":
        return r.noi_bao_cao or "Đã báo cáo"
    if r.trang_thai == "khong_ap_dung":
        khi = re.sub(r"^văn bản không có điều kiện: (?:khi )?", "", r.ly_do or "")
        return f"Không áp dụng (mục dành cho trường hợp: {khi})" if khi else "Không áp dụng"
    if r.trang_thai == "canh_bao":
        return "Không báo cáo (chuẩn ghi mục này là khuyến nghị)"
    if r.trang_thai == "thieu":
        return "CHƯA BÁO CÁO: " + ("; ".join(r.thieu) or "chưa đủ yếu tố")
    return "Tác giả đối chiếu mục này"


#: phần của trích dẫn chuẩn chỉ để người trong hệ đối chiếu: PMID, bản giải thích đi kèm, ghi chú đính chính
_GHI_CHU_NGUON_RE = re.compile(r"\s*\(PMID[^()]*\)|; (?:E&E|Publisher Correction)\b.*$")


def bang_kiem_ban_gui_g7(k18: dict, design_code: str, bien_the: Optional[str] = None, cap: str = "###") -> str:
    """Bảng kiểm của bản gửi tạp chí: mỗi chuẩn đúng một bảng, dựng thẳng từ K18 chấm trên chính bản đó (25/12/2026).

    Vì sao không sửa lại phụ lục của bản làm việc: vá từng dòng làm 27/59 bài giả lập in hai lần một chuẩn (tiêu đề khối
    đã đổi chữ nên bộ vá tưởng còn thiếu). Bảng kiểm gốc của CONSORT, STROBE, PRISMA có ba cột: mục, nội dung, nơi báo
    cáo ⇒ bảng ở đây cũng vậy. Chuẩn đề tài đã khai mà K18 chưa có tiêu chí (tập mục rỗng, `chuan_khai_chua_cham_g7`) ⇒
    một dòng nói rõ tác giả điền bảng kiểm gốc ở tệp riêng."""
    ra: list = []
    for chuan in chuan_ban_gui_g7(k18, design_code, bien_the):
        ds, nguon = k18[chuan], _GHI_CHU_NGUON_RE.sub("", nguon_chuan_g7(chuan))
        ra += [f"{cap} {CTB.hoa_dau(ten_doc_chuan_g7(chuan))}", ""] + ([f"Nguồn: {nguon}.", ""] if nguon else [])
        if not ds:
            ra += ["Bảng kiểm của chuẩn này do tác giả điền theo bản gốc, gửi ở tệp riêng.", ""]
            continue
        ra += ["| Mục | Nội dung yêu cầu | Nơi báo cáo trong bài |", "|---|---|---|"]
        ra += [f"| {ma} | {_ghi_chu_bang_kiem(r.tieu_chi)} | {_ghi_chu_bang_kiem(_o_noi_bao_cao(r))} |"
               for ma, r in ds.items()]
        ad = [r for r in ds.values() if r.trang_thai != "khong_ap_dung"]
        dat, kad = sum(r.trang_thai == "dat" for r in ad), len(ds) - len(ad)
        ra += ["", f"Đã báo cáo {dat}/{len(ad)} mục áp dụng" + (f"; {kad} mục không áp dụng" if kad else "") + ".", ""]
    return "\n".join(ra)


def khoi_bang_kiem_con_thieu(k18: Optional[dict], phu_luc: str, chuan_chinh: str = "") -> str:
    """Khối bảng kiểm cho mọi chuẩn K18 ĐÃ CHẤM trên bài mà phụ lục chưa in (25/12/2026, đo 59 bài giả lập: bài theo cụm
    không có bảng CONSORT cho cụm, bài kèm phân tích chi phí không có CHEERS, bài định tính không có COREQ, bài hỗn hợp
    thiếu cả GRAMMS, SRQR, COREQ — cổng G7 có chấm nhưng người đọc bài không thấy bảng kiểm). `chuan_chinh`: chuẩn của
    khối ĐẦU phụ lục, vì tiêu đề khối đó có khi không mang tên K18 («STROBE + RECORD», «TRIPOD+AI»)."""
    ten = [c for c in (k18 or {}) if c not in KHONG_IN_KHOI]
    da_in = {chuan_chinh}
    for d in phu_luc.split("\n"):
        if d.startswith("## PHỤ LỤC — CHECKLIST"):
            da_in.add(chuan_cua_khoi_g7(d, ten))
        elif d.startswith("### 📋 Bảng kiểm mở rộng bắt buộc:"):
            ngan = d.split(":", 1)[1].strip()
            da_in |= {c for c in ten if _k18_chuan_mo_rong(ngan, {c: {"": None}})}
    ra = ""
    for c in ten:
        if c not in da_in:
            ra += _khoi_mo_rong_g7(c, "Chuẩn báo cáo áp thêm cho bài theo nội dung phần Phương pháp",
                                   nguon_chuan_g7(c), k18[c])
    return ra


def chuan_bi_thay_g7(design_code: str, bien_the: Optional[str]) -> set:
    """Chuẩn mà chuẩn riêng của biến thể thay hẳn (TARGET 2025 thay STROBE, RECORD): K18 không chấm nên không in khối."""
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415

    return {x for ten, _n in chuan_bien_the_ban_thao(design_code, bien_the)
            for x in TCB.THAY_BAI_BAO_BOI_BIEN_THE.get(ten, ())}


def generate_checklist(
    design_code: str,
    reporting_std: str,
    std_total_items: int,
    irb_number: str,
    registration: str,
    n_adjusted: int,
    alpha: float,
    power: float,
    specialist_modules: Optional[list] = None,
    hypothesis_type: str = "superiority",
    margin: Optional[float] = None,
    reporting_extensions: Optional[list] = None,
    md: Optional[str] = None,
    k18: Optional[dict] = None,
    bien_the: Optional[str] = None,
) -> str:
    """
    Sinh bảng checklist đầy đủ theo chuẩn báo cáo chính của design_code.

    22/11/2026 (chiều): `md` = thân bản thảo ⇒ trạng thái từng dòng (kể cả khối chuẩn mở rộng RECORD/CROSS…) do K18
    chấm trên chính văn bản đó (`ket_qua_k18_g7`); vắng `md` ⇒ mọi dòng «chưa đo được» — không bao giờ ☑ suông.

    THÊM 15/11/2026 (giai đoạn 9 «Báo cáo & công bố»): chuẩn báo cáo CỦA ĐỀ TÀI (G1 `reporting_extensions`, vd STROBE +
    CROSS cho khảo sát, STROBE + RECORD cho dữ liệu thường quy) từng bị bỏ — bảng kiểm chỉ có «STROBE 2007, 22 mục».
    Nay mỗi chuẩn mở rộng có khối «Bảng kiểm mở rộng bắt buộc» dẫn nguồn bảng kiểm gốc (skill_standards.
    NGUON_CHUAN_MO_RONG — trích dẫn đã kiểm); không chép nguyên văn mục.

    THÊM 2026-07-23 (vòng lặp kiểm tra-hoàn thiện vòng 11, dimension
    g6_g7_depth_and_artifact_map): khi run_g1_auto.py::detect_specialist_modules()
    phát hiện 'economic' như MODULE CỘNG THÊM (đề tài chính không phải thuần kinh
    tế y tế, vd RCT có nhánh phân tích chi phí-hiệu quả lồng bên trong), checklist
    CHÍNH (CONSORT/STROBE/...) không tự động bao gồm CHEERS — trước đây
    specialist_modules bị G1 GHI vào checkpoint nhưng KHÔNG BAO GIỜ được G7/G8 ĐỌC
    lại, nên kinh-te-y-te.md/dieu-phoi-nghien-cuu.md hứa "G7 báo cáo CHEERS" mà
    không có gì thật thực hiện lời hứa đó. Nay khi 'economic' có trong
    specialist_modules VÀ design_code chính KHÔNG PHẢI 'economic' (tránh sinh
    trùng 2 lần CHEERS nếu physician đã PIN design_code='economic' trực tiếp),
    nối THÊM khối CHEERS 2022 riêng sau checklist chính.

    THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 17, phát hiện HIGH):
    cùng khuôn — khi design_code=='rct' VÀ hypothesis_type là non_inferiority/
    equivalence (ghi ở G3_checkpoint.json bởi run_g3_auto.py, vòng 15), nối
    THÊM phụ lục CONSORT-NI/Equivalence (Piaggio 2012, xem CONSORT_NI_
    EXTENSION_ITEMS) — checklist CONSORT chuẩn KHÔNG tự đủ cho thiết kế này.
    """
    k18 = k18 if k18 is not None else (ket_qua_k18_g7(md, design_code, bien_the) if md else {})
    chuan_chinh, items, reporting_std, std_total_items = bang_kiem_chinh_g7(
        design_code, bien_the, _checklist_cho_thiet_ke(design_code)[2], reporting_std, std_total_items)
    block, _auto, _total = _render_checklist_block(items, reporting_std, std_total_items, k18.get(chuan_chinh),
                                                   chuan_chinh)

    specialist_modules = specialist_modules or []
    if "economic" in specialist_modules and design_code != "economic":
        econ_std, econ_total = REPORTING_CHECKLISTS["economic"]
        econ_items = CHECKLIST_ITEMS["economic"]
        econ_block, _econ_auto, _econ_total = _render_checklist_block(econ_items, econ_std, econ_total,
                                                                      k18.get(econ_std), econ_std)
        block += (
            "\n---\n"
            "\n> ℹ️ Đề tài có cấu phần **kinh tế y tế** cộng thêm (specialist_modules "
            "phát hiện ở G1) — checklist CHEERS 2022 dưới đây báo cáo RIÊNG cho "
            "cấu phần đó, KHÔNG thay thế checklist chính ở trên.\n"
        )
        block += econ_block

    if design_code == "rct" and hypothesis_type in ("non_inferiority", "equivalence"):
        ni_block, _ni_auto, _ni_total = _render_checklist_block(
            CONSORT_NI_EXTENSION_ITEMS,
            "CONSORT Non-inferiority/Equivalence Extension (Piaggio 2012, JAMA;308(24):2594-2604)",
            len(CONSORT_NI_EXTENSION_ITEMS), k18.get("CONSORT NI 2012"), "CONSORT NI 2012",
        )
        # 24/11/2026 (giả lập rct_ni, G7-AUTO-09): biên in theo quy ước số tiếng Việt («Δ=0,1»), không float thô
        margin_note = (f"margin Δ={QDSK.viet_so(margin)}" if margin is not None
                       else "margin [CẦN BÁC SĨ/THỐNG KÊ VIÊN CUNG CẤP]")
        block += (
            "\n---\n"
            f"\n> ⚠️ Đề tài thiết kế **{hypothesis_type.upper()}** ({margin_note}, từ G3_checkpoint.json) "
            "— CONSORT chuẩn KHÔNG đủ, PHẢI báo cáo thêm phụ lục Piaggio 2012 dưới đây "
            "(doi:10.1001/jama.2012.87802). KHÔNG thay thế checklist CONSORT chính ở trên.\n"
        )
        block += ni_block

    # 25/12/2026: chuẩn khai ở G1 mà chuẩn của biến thể đã thay (RECORD khi bài theo TARGET 2025) ⇒ không in khối: bản
    # thảo từng kèm một bảng RECORD chỉ có dòng «chưa đo được»
    thay = dict.fromkeys(chuan_bi_thay_g7(design_code, bien_the), {"": None})
    mo_rong = [c for c in reporting_extensions or [] if not _k18_chuan_mo_rong(str(c), thay)]
    block += khoi_bang_kiem_mo_rong(mo_rong, k18)
    block += khoi_bang_kiem_bien_the(design_code, bien_the, k18, [*mo_rong, chuan_chinh])
    return block + khoi_bang_kiem_con_thieu(k18, block, chuan_chinh)


def chuan_bien_the_ban_thao(design_code: str, bien_the: Optional[str]) -> list:
    """[(tên chuẩn K18 trên bản thảo, nguồn)] — chuẩn báo cáo riêng của biến thể thiết kế (`K.chuan_cua_bien_the`), chuẩn
    đề cương đổi sang chuẩn bài báo như K18 (`TCB.CHUAN_BAN_THAO`), bỏ trùng."""
    if not str(bien_the or "").strip():
        return []
    import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: PLC0415
    import tieu_chi_ban_thao as TCB  # noqa: PLC0415
    import tieu_chi_chuan_de_cuong as TC  # noqa: PLC0415

    ra: list = []
    for ten, _ly in KCM.chuan_cua_bien_the(S.canonical_design_code(design_code) or design_code, bien_the):
        ten = TCB.CHUAN_BAN_THAO.get(ten, ten)
        if ten not in (t for t, _n in ra):
            ra.append((ten, TC.NGUON_CHUAN_THEM.get(ten, "")))
    return ra


def khoi_bang_kiem_bien_the(design_code: str, bien_the: Optional[str], k18: Optional[dict] = None,
                            da_co: Optional[list] = None) -> str:
    """Khối bảng kiểm cho chuẩn báo cáo RIÊNG của biến thể thiết kế (05/12/2026 — chip «Cho K18 bản thảo áp chuẩn của
    biến thể thiết kế»): bản thảo bắt chéo phải kèm bảng kiểm CONSORT crossover 2019, bậc thang kèm CONSORT-SW 2018 —
    trước đó phụ lục chỉ có CONSORT 2025. Cùng tiêu đề «Bảng kiểm mở rộng bắt buộc» để `cap_nhat_bang_kiem_k18` chấm lại
    khi gỡ khung; chuẩn chưa có tiêu chí ⇒ một dòng «chưa đo được». Chuẩn đã có trong `reporting_extensions` ⇒ bỏ."""
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    ten_bt = (BTTK.BIEN_THE.get(str(bien_the or "").strip()) or {}).get("ten") or str(bien_the or "")
    co = {str(c).strip().casefold() for c in da_co or []}
    ra = ""
    for chuan, nguon in chuan_bien_the_ban_thao(design_code, bien_the):
        if chuan.casefold() in co:
            continue
        ra += _khoi_mo_rong_g7(chuan, f"Chuẩn báo cáo RIÊNG của biến thể thiết kế «{ten_bt}» (G1 `bien_the_thiet_ke`)",
                               nguon, _k18_chuan_mo_rong(chuan, k18))
    return ra


def _k18_chuan_mo_rong(chuan: str, k18: Optional[dict]) -> Optional[dict]:
    """{mã: KetQua} của chuẩn mở rộng trong kết quả K18 (tên K18 mang năm: «RECORD» ⇔ «RECORD 2015»)."""
    return next((v for ten, v in (k18 or {}).items()
                 if re.fullmatch(re.escape(chuan.strip()) + r"(\s+\d{4})?", ten, re.IGNORECASE)), None)


def _dong_bang_kiem_mo_rong(chuan: str, ds: Optional[dict]) -> list:
    """Các dòng bảng của khối chuẩn mở rộng: mỗi mục K18 một dòng «| mã — tiêu chí | ghi chú | trạng thái |»."""
    if not ds:
        return [f"| {chuan}: K18 chưa có tiêu chí tự động | đối chiếu tay theo bảng kiểm gốc | {_DAU_CHUA_DO_K18} |"]
    ra = []
    for ma, r in sorted(ds.items(), key=lambda kv: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", kv[0])]):
        dau, ghi = o_trang_thai_k18([r])
        ra.append(f"| {ma} — {_ghi_chu_bang_kiem(r.tieu_chi)} | {ghi} | {dau} |")
    return ra


_DONG_BANG_KIEM_RE = re.compile(r"^\|\s*(?P<ma>[^|]+?)\s*\|(?P<mo_ta>.*)\|\s*(?P<dau>(?:☑|☐|—)[^|]*?)\s*\|"
                                r"\s*(?P<ghi>[^|]*?)\s*\|\s*$")
_TONG_KET_BANG_KIEM_RE = re.compile(r"^\*\*Tổng kết:\*\*\s*\d+/\d+ dòng checklist")


def cap_nhat_bang_kiem_k18(md: str, design_code: str, bien_the: Optional[str] = None) -> tuple[str, int]:
    """Chấm LẠI phụ lục bảng kiểm của một bản thảo đã có theo K18 trên chính văn bản đó (22/11/2026, chiều) — chạy khi
    tác giả đã điền ô và gỡ khung (`go_khung_ban_thao_g7.py`), vì trạng thái lúc sinh khung chỉ là của bản nháp. Viết
    lại cột trạng thái/ghi chú từng dòng của khối chính (cả dòng cũ «☑ Auto», «☐ [CẦN]», «☑ đã báo cáo trong bản thảo»),
    dòng tổng kết, và thân bảng các khối chuẩn mở rộng. K18 tự xoá trắng phụ lục bảng kiểm khi chấm nên trạng thái cũ
    không ảnh hưởng kết quả. Trả (văn bản mới, số dòng đã đổi). `bien_the`: xem `ket_qua_k18_g7` (khối chuẩn của biến
    thể mang cùng tiêu đề khối mở rộng nên được chấm lại cùng lượt)."""
    k18 = ket_qua_k18_g7(md, design_code, bien_the)
    chuan_chinh = chuan_bai_bao_bien_the_g7(design_code, bien_the) or CHUAN_K18_BANG_KIEM.get(design_code, "")
    ra: list = []
    doi = 0
    khoi: Optional[tuple] = None
    da_gap_chinh = False
    dem: dict = {}
    dong = md.split("\n")
    i = 0
    while i < len(dong):
        d = dong[i]
        if d.startswith("## "):
            khoi = None
            if d.startswith("## PHỤ LỤC — CHECKLIST"):
                ten = chuan_chinh if not da_gap_chinh else chuan_cua_khoi_g7(d, k18)
                khoi, da_gap_chinh, dem = ("chinh", ten), True, {}
        elif d.startswith("### 📋 Bảng kiểm mở rộng bắt buộc:"):
            khoi = ("mo_rong", d.split(":", 1)[1].strip())
        if khoi and khoi[0] == "chinh":
            m = _DONG_BANG_KIEM_RE.match(d)
            if m:
                dau, ghi = o_trang_thai_k18(_k18_cua_muc(k18.get(khoi[1]), m.group("ma"), khoi[1]))
                dem[dau] = dem.get(dau, 0) + 1
                moi = f"| {m.group('ma')} |{m.group('mo_ta')}| {dau} | {ghi} |"
                doi += moi != d
                ra.append(moi)
                i += 1
                continue
            if _TONG_KET_BANG_KIEM_RE.match(d) and dem:
                moi = (f"**Tổng kết:** {dem.get(DAU_DAT_K18, 0)}/{sum(dem.values())} dòng checklist đã báo cáo theo "
                       f"K18; {dem.get(_DAU_THIEU_K18, 0)} chưa báo cáo; {dem.get(_DAU_KAD_K18, 0)} không áp dụng; "
                       f"{dem.get(_DAU_CHUA_DO_K18, 0)} chưa đo được.  ")
                doi += moi != d
                ra.append(moi)
                i += 1
                continue
            if d.startswith("**Còn ") and "cần bác sĩ điền" in d:  # dòng tổng kết của khuôn cũ
                doi += 1
                i += 1
                continue
        if khoi and khoi[0] == "mo_rong" and re.match(r"^\|-+\|-+\|-+\|\s*$", d):
            ra.append(d)
            j = i + 1
            while j < len(dong) and dong[j].lstrip().startswith("|"):
                j += 1
            moi_dong = _dong_bang_kiem_mo_rong(khoi[1], _k18_chuan_mo_rong(khoi[1], k18))
            doi += moi_dong != dong[i + 1:j]
            ra += moi_dong
            i = j
            continue
        ra.append(d)
        i += 1
    moi = "\n".join(ra)
    them = khoi_bang_kiem_con_thieu(k18, moi, chuan_chinh) if da_gap_chinh else ""
    if them:  # đặt trước dòng kết của bản thảo («---», «Cần bác sĩ kiểm chứng.»), sau khối bảng kiểm cuối
        m = re.search(r"\n+---\n+(?:\*\[BẢN NHÁP TỰ ĐỘNG[^\n]*|Cần bác sĩ kiểm chứng\.?)\s*$", moi)
        vi = m.start() if m else len(moi.rstrip("\n"))
        moi, doi = moi[:vi] + "\n" + them.rstrip("\n") + moi[vi:], doi + them.count("\n| ")
    return moi, doi


def khoi_bang_kiem_mo_rong(reporting_extensions: list, k18: Optional[dict] = None) -> str:
    """Khối «Bảng kiểm mở rộng bắt buộc» cho từng chuẩn mở rộng của đề tài (giai đoạn 9, 15/11/2026).

    22/11/2026 (chiều): chuẩn có tiêu chí K18 (vd RECORD 2015) ⇒ mỗi mục một dòng, trạng thái K18 chấm trên bản thảo
    (`k18` = {chuẩn: {mã: KetQua}}; tên chuẩn K18 mang năm, «RECORD» ⇔ «RECORD 2015»). Chuẩn chưa có tiêu chí ⇒ một dòng
    «chưa đo được», không ô [CẦN] (giả lập từng điền «chưa có thông tin» vào ô đó)."""
    import skill_standards as _S  # noqa: PLC0415

    ra = ""
    for chuan in reporting_extensions:
        nguon = _S.NGUON_CHUAN_MO_RONG.get(str(chuan).upper())
        ra += _khoi_mo_rong_g7(str(chuan), "Chuẩn báo cáo CỦA ĐỀ TÀI (G1 `reporting_extensions`)", nguon or "",
                               _k18_chuan_mo_rong(str(chuan), k18))
    return ra


# ════════════════════════════════════════════════════════════════════════════
# 6. ƯỚC TÍNH SỐ TỪ TỪNG PHẦN
# ════════════════════════════════════════════════════════════════════════════

SECTION_WORD_TARGETS = {
    "Title":        (10,   20),
    "Authors":      (30,   80),
    "Abstract":     (200, 250),
    "Introduction": (300, 400),
    "Methods":      (600, 800),
    "Results":      (600, 800),
    "Discussion":   (700, 900),
    "Conclusion":   (50,  100),
    "References":   (150, 300),
}


def word_count_table(word_limit: int) -> str:
    """Tạo bảng ước tính số từ theo section."""
    lines = [
        "\n## BẢNG ƯỚC TÍNH SỐ TỪ THEO PHẦN\n",
        "| Phần | Mục tiêu (từ) | Tự điền | [CẦN KẾT QUẢ THẬT] | Ghi chú |",
        "|------|:-------------:|:-------:|:-------------------:|---------|",
    ]
    total_min, total_max = 0, 0
    section_info = [
        ("Tiêu đề", "Title",        False, "Bác sĩ điền"),
        ("Tác giả", "Authors",      False, "Bác sĩ điền"),
        ("Tóm tắt", "Abstract",     True,  "~70% tự điền; Results/Conclusions cần kết quả thật"),
        ("I. Giới thiệu", "Introduction", True, "~70% tự điền từ G0 evidence"),
        ("II. Phương pháp", "Methods",   True,  "~75% tự điền từ G1-G4"),
        ("III. Kết quả", "Results",     False, "100% cần kết quả thật từ G6"),
        ("IV. Bàn luận", "Discussion",  True,  "~30% tự điền (y văn G0); còn lại cần kết quả thật"),
        ("V. Kết luận", "Conclusion",   False, "100% cần kết quả thật"),
        ("TLTK", "References",          True,  "PMIDs seed từ G0 — cần bổ sung đầy đủ"),
    ]
    for display_name, key, auto_filled, note in section_info:
        lo, hi = SECTION_WORD_TARGETS.get(key, (0, 0))
        total_min += lo
        total_max += hi
        auto_mark = "☑" if auto_filled else "☐"
        need_mark = "☐" if auto_filled else "☑"
        lines.append(
            f"| {display_name} | {lo}–{hi} | {auto_mark} | {need_mark} | {note} |"
        )
    lines.append(
        f"| **TỔNG** | **{total_min}–{total_max}** | | | "
        f"Giới hạn tạp chí: {word_limit} từ |"
    )
    return "\n".join(lines) + "\n"


# ════════════════════════════════════════════════════════════════════════════
# 7. XUẤT DOCX
# ════════════════════════════════════════════════════════════════════════════

def export_docx_g7(artifact_md: str, study: str, out_dir: Path,
                   target_journal: str = "") -> Optional[Path]:
    """
    Xuất bản thảo ra Word (.docx) — vá 2026-07-15 (Ngày 5 lộ trình 7 ngày). Trước
    đây hàm này TỰ VIẾT một bộ render markdown->docx RIÊNG: bảng markdown bị hiển
    thị như KHỐI CHỮ MONOSPACE (không phải bảng Word thật), và --target-journal
    chỉ chèn TÊN tạp chí dạng chữ vào nội dung — không đổi font/lề/cách dòng thật,
    mọi bản thảo ra CÙNG MỘT định dạng "luận văn VN" bất kể nộp tạp chí nào.

    Nay dùng lại `md2docx_vn.markdown_to_docx()` — CÙNG cỗ máy render bảng Word
    thật đã dùng cho G10 (assembler) và gen_research_docx.py (test_research_docx_
    formatting.py khoá hình thức: font tiếng Việt + `<w:tblLayout type="fixed">` +
    tô header + padding ô + số trang) — cộng hồ sơ định dạng thật theo
    --target-journal (`resolve_journal_profile()`, xem md2docx_vn.py — hồ sơ VÍ DỤ,
    bác sĩ PHẢI đối chiếu lại hướng dẫn tác giả hiện hành trước khi nộp).

    Phân biệt màu [CẦN KẾT QUẢ THẬT] (đỏ đậm) vs [CẦN...] khác (cam) mà bản cũ tự
    làm riêng nay chuyển vào md2docx_vn.py (dùng chung, không mất tính năng).
    """
    try:
        import md2docx_vn as M2D
    except ImportError:
        print("  ⚠ python-docx chưa cài — bỏ qua xuất DOCX")
        print("    Cài: pip install python-docx")
        return None

    journal_profile = M2D.resolve_journal_profile(target_journal)
    if target_journal and not journal_profile:
        known = ", ".join(p["label"] for p in M2D.JOURNAL_PROFILES.values())
        print(f"  ℹ️  Chưa có hồ sơ định dạng riêng cho \"{target_journal}\" — dùng mặc định.")
        print(f"     Hồ sơ đã biết: {known}")
    elif journal_profile:
        print(f"  ℹ️  Định dạng theo hồ sơ: {journal_profile['label']}")
        print(f"     {journal_profile['source_note']}")

    title_page = {
        "doc_type": "BẢN THẢO IMRAD SKELETON",
        "title": f"Đề tài: {study}",
        "meta_lines": [
            f"[BẢN NHÁP TỰ ĐỘNG — G7] | {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "**KHÔNG điền kết quả giả vào ô [CẦN KẾT QUẢ THẬT]. "
            "Cần bác sĩ kiểm chứng toàn bộ nội dung trước khi nộp.**",
        ],
    }

    try:
        import ban_nop_g7 as BN  # noqa: PLC0415 — import lười (mô-đun đó gọi lại bộ sinh này)

        docx_path = out_dir / f"G7_A8_MANUSCRIPT_{study}.docx"
        luu = BN.giu_ban_sua_tay(docx_path)
        if luu:
            print(f"  ↩ Tệp Word cũ có chữ khác lúc máy dựng, hoặc không rõ — giữ lại ở {luu.name}")
        M2D.markdown_to_docx(artifact_md, docx_path, title_page=title_page,
                             journal_profile=journal_profile)
        BN.dong_dau(docx_path)
        return docx_path
    except Exception as e:
        print(f"  ⚠ Lỗi khi xuất DOCX: {e}")
        return None


# ════════════════════════════════════════════════════════════════════════════
# 8. CHECKPOINT G7
# ════════════════════════════════════════════════════════════════════════════

def write_checkpoint(
    study: str,
    out_dir: Path,
    run_date: str,
    design_code: str,
    reporting_std: str,
    target_journal: str,
    word_limit: int,
    pmids_used: list[str],
    n_adjusted: int,
    guardrail_status: str,
    guardrail_errors: list[str],
    md_path: Path,
    docx_path: Optional[Path],
    checklist_auto: int,
    checklist_total: int,
    crf_blocks: Optional[dict] = None,
    design_drift_warning: Optional[str] = None,
    ket_qua_g6: Optional[dict] = None,
    o_cho_co_du_kien_khi_sinh: Optional[list] = None,
) -> Path:
    """Ghi G7_checkpoint.json với đầy đủ metadata. `ket_qua_g6` (N16): kết quả dung_ket_qua_tu_g6 — ghi nguồn hoặc lý
    do không dựng nháp Kết quả. `o_cho_co_du_kien_khi_sinh` (23/11/2026): ô chờ của BẢN VỪA SINH ở chỗ đã có dữ kiện
    đã chốt (g7_quality_gate.o_cho_co_du_kien) — cổng G7 vẫn chặn khi người điền đã lấp ô đó sau này."""
    crf_blocks = crf_blocks or {}
    ket_qua_g6 = ket_qua_g6 or {}
    # SỬA: cùng lỗi has_crf=bool(crf_blocks) như trong generate_manuscript() —
    # xét độc lập theo số biến thật của TỪNG phần (§3 exposure, §4 outcome).
    has_exposure = bool(crf_blocks.get("n_exposure_vars", 0))
    has_outcome  = bool(crf_blocks.get("n_outcome_vars", 0))
    sections_auto_filled = [
        "Abstract: Background/Objective/Design/Setting/Participants/Registration",
        "I. Introduction §1 (bối cảnh + số SR/RCT)",
        "I. Introduction §2 (khoảng trống từ G0 research_gaps)",
        "I. Introduction §3 (mục tiêu + thiết kế từ G1)",
        "II. Methods §1 (thiết kế + chuẩn báo cáo từ G1)",
        "II. Methods §5 (cỡ mẫu từ G3)",
        "II. Methods §6b (kiểm soát sai lệch — từ G1 bias_controls)",
        "II. Methods §7 (đạo đức + đăng ký từ G2)",
        "IV. Discussion §2 (đối chiếu y văn — PMID seed từ G0)",
        "IV. Discussion §4 (điểm mạnh — từ G1+G4)",
        "Khai báo AI + tính có sẵn dữ liệu",
        "TLTK seed (PMIDs từ G0)",
    ]
    sections_need_results = [
        "Abstract: Results + Conclusions",
        "Tiêu đề + Tác giả",
        "II. Methods §2 (tiêu chí + cơ sở + thời gian)",
        "II. Methods §6 (phần mềm + SAP chi tiết)",
        "III. Results §1 (STROBE/CONSORT flowchart thật)",
        "III. Results §2 (Table 1 — đặc điểm nền thật)",
        "III. Results §3 (Table 2 — kết cục chính thật)",
        "III. Results §4 (Table 3 — kết cục phụ thật)",
        "III. Results §5 (sensitivity analysis thật)",
        "IV. Discussion §1 (tóm tắt phát hiện chính)",
        "IV. Discussion §3 (cơ chế)",
        "IV. Discussion §5 (hạn chế cụ thể)",
        "IV. Discussion §6 (ý nghĩa lâm sàng)",
        "V. Kết luận",
        "Lời cảm ơn",
    ]
    # SỬA: §3/§4 giờ tự điền TÊN BIẾN thật từ REDCap dictionary (G5) khi có —
    # xét ĐỘC LẬP theo từng phần: dictionary CÓ THỂ có biến exposure nhưng
    # không có biến outcome (hoặc ngược lại) — không dùng chung 1 cờ has_crf.
    if has_exposure:
        sections_auto_filled.append(
            f"II. Methods §3 (phơi nhiễm/can thiệp — {crf_blocks.get('n_exposure_vars', 0)} "
            "biến thật từ REDCap dictionary G5; ai thực hiện/kiểm soát chất lượng vẫn [CẦN])"
        )
    else:
        sections_need_results.append("II. Methods §3 (phơi nhiễm/can thiệp chi tiết)")
    if has_outcome:
        sections_auto_filled.append(
            f"II. Methods §4 (kết cục — {crf_blocks.get('n_outcome_vars', 0)} biến thật từ "
            "REDCap dictionary G5; định nghĩa biến cố ICD-10 vẫn [CẦN])"
        )
    else:
        sections_need_results.append("II. Methods §4 (kết cục chính + phụ)")
    if ket_qua_g6.get("da_dung"):
        sections_auto_filled.append(
            f"III. Results — NHÁP chép nguyên văn số từ {ket_qua_g6.get('nguon')} (N16); mỗi dòng số chờ bác sĩ "
            "đối chiếu + xoá nhãn; sàng lọc/giá trị từng biến Bảng 1/kết cục phụ vẫn [CẦN]"
        )
        sections_auto_filled.append(
            "Lưu ý G7-AUTO-03: vế «N phân tích có trong Tóm tắt/Kết quả» nay khớp THEO CẤU TẠO (máy chép N của G6 vào "
            "nháp) — không còn là bằng chứng tác giả tự đưa đúng N vào phần mình viết; chốt thật là bác sĩ đối chiếu, "
            "gỡ nhãn rồi mới đặt results_final"
        )
    cp = {
        "gate":       "G7",
        "study":      study,
        "run_date":   run_date,
        "gate_status": "DRAFT — CHỜ KẾT QUẢ THẬT (G5+G6 hoàn tất)",
        "sections_auto_filled":  sections_auto_filled,
        "sections_need_results": sections_need_results,
        "design_code":         design_code,
        "design_drift_warning": design_drift_warning,
        "reporting_standard":  reporting_std,
        "target_journal":      target_journal or "[CẦN]",
        "word_limit":          word_limit,
        "word_estimate":       {
            "current_skeleton": 2000,
            "when_complete":    "3200–4500",
            "note": "Ước tính; phụ thuộc kết quả thật và yêu cầu tạp chí",
        },
        "pmids_used_as_seed":  pmids_used,
        "n_pmids":             len(pmids_used),
        "n_planned":           n_adjusted,
        "o_cho_co_du_kien_khi_sinh": list(o_cho_co_du_kien_khi_sinh or []),
        "ket_qua_g6": {
            "da_dung_nhap": bool(ket_qua_g6.get("da_dung")),
            "nguon": ket_qua_g6.get("nguon"),
            "ly_do": ket_qua_g6.get("ly_do"),
        },
        "checklist": {
            "standard":     reporting_std,
            "items_total":  checklist_total,
            "items_auto":   checklist_auto,
            "items_needed": checklist_total - checklist_auto,
        },
        "guardrail": {
            "status": guardrail_status,
            "errors": guardrail_errors,
        },
        "artifacts": {
            "A8_markdown": str(md_path),
            "A8_docx":     str(docx_path) if docx_path else None,
        },
        "pending_doctor_actions": [
            "Điền Tiêu đề (≤ 120 ký tự) và Tác giả (tên/đơn vị/ORCID)",
            "Điền Methods §2: tiêu chí nhận/loại, cơ sở, thời gian",
            (
                "Xác nhận Methods §3: danh sách biến phơi nhiễm/can thiệp tự điền từ CRF (G5) "
                "đã đúng + bổ sung ai thực hiện/kiểm soát chất lượng"
                if has_exposure else
                "Điền Methods §3: mô tả can thiệp/phơi nhiễm đầy đủ"
            ),
            (
                "Xác nhận Methods §4: danh sách biến kết cục tự điền từ CRF (G5) đã đúng "
                "chính/phụ + bổ sung định nghĩa biến cố ICD-10"
                if has_outcome else
                "Điền Methods §4: định nghĩa kết cục chính + phụ"
            ),
            "Sau G5+G6: điền toàn bộ Section III (kết quả thật)",
            "Sau G5+G6: điền Discussion §1, §3, §5, §6 và Kết luận",
            "Kiểm chứng toàn bộ PMIDs/TLTK trước khi nộp",
            "Điền Lời cảm ơn + COI + CRediT đầy đủ",
        ],
        "next_gate":    "G8 — Peer Review / Journal Submission",
        "note":         "G7 KHÔNG thay thế việc bác sĩ viết bản thảo thật; chỉ là skeleton và seed.",
        "disclaimer":   "Cần bác sĩ kiểm chứng. KHÔNG nộp tạp chí trước khi điền kết quả thật.",
    }
    cp_path = out_dir / "G7_checkpoint.json"
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return cp_path


# ════════════════════════════════════════════════════════════════════════════
# 9. MAIN
# ════════════════════════════════════════════════════════════════════════════

def _ngay_khoa_sap(study: str, g4: dict) -> Optional[str]:
    """Ngày ký SAP (YYYY-MM-DD) cho câu «SAP đã khoá, ký ngày …» — CHỈ gọi khi G4 đã khoá THẬT.

    VÁ 04/10/2026 (soát từng cổng G7-03): `g4_lock_date` chỉ được ghi khi bộ chấm G4 chạy lại SAU lúc ký (ghi từ
    timestamp sổ cái); SAP vừa ký mà chưa ai chấm lại G4 thì trường còn trống ⇒ bản thảo in «SAP chưa khoá thật» cho
    một SAP đã khoá. Vắng ⇒ đọc thẳng bản ghi CÓ THẨM QUYỀN mới nhất của sổ cái (cùng hàm ledger_approved dùng)."""
    ngay = str(g4.get("g4_lock_date") or "")
    if not ngay:
        try:
            records = json.loads((BASE / "exports" / study / "approval_ledger.json").read_text(encoding="utf-8"))
            ban_ghi = GC._latest_authoritative_record(records, "G4", study, BASE)
        except (OSError, UnicodeDecodeError, ValueError):
            ban_ghi = None
        ngay = str((ban_ghi or {}).get("timestamp_utc") or "")
    return ngay[:10] or None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="G7 Auto — Sinh bản thảo IMRAD skeleton từ checkpoints G0-G6"
    )
    parser.add_argument("--study",          required=True,
                        help="Mã đề tài (phải khớp với --study ở G0-G6)")
    parser.add_argument("--target-journal", default="",
                        help="Tên tạp chí mục tiêu (tuỳ chọn). Khớp đúng tên (không phân biệt "
                             "hoa/thường/dấu) với hồ sơ định dạng DOCX thật (font/lề/cách dòng) — "
                             "vá 2026-07-15, xem md2docx_vn.JOURNAL_PROFILES. Hiện có: \"BMJ Open\", "
                             "\"Tạp chí Y học Việt Nam\", \"Tạp chí Y Dược Thực hành 175\". Tên khác → vẫn chèn vào nội dung, dùng "
                             "định dạng mặc định (chuẩn luận văn VN).")
    parser.add_argument("--word-limit",     type=int, default=3500,
                        help="Giới hạn từ tạp chí yêu cầu (mặc định: 3500)")
    args = parser.parse_args()

    # 2026-07-11: vá path traversal, khớp chuẩn sanitize đã dùng ở G0-G5.
    study      = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))
    run_date   = datetime.now().strftime("%Y-%m-%d")
    out_dir    = BASE / "exports" / study
    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out_dir, "G7")
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out_dir, "G7")
    out_dir.mkdir(parents=True, exist_ok=True)

    import the_le_tap_chi as TL  # noqa: PLC0415 — bản gửi đi viết theo thể lệ của tạp chí đích (25/12/2026)

    args.target_journal = TL.ghim_tap_chi(out_dir, "G7", args.target_journal)

    print(f"\n{'='*68}")
    print("  G7 AUTO — BẢN THẢO IMRAD SKELETON")
    print(f"  Đề tài: {study}  |  Ngày: {run_date}")
    print(f"{'='*68}\n")

    # ── Bước 1: Đọc tất cả checkpoints ──
    print("📂 Bước 1/8: Đọc checkpoints G0-G6...")
    g0 = load_cp(out_dir / "G0_checkpoint.json")
    g1 = load_cp(out_dir / "G1_checkpoint.json")
    g2 = load_cp(out_dir / "G2_checkpoint.json")
    g3 = load_cp(out_dir / "G3_checkpoint.json")
    g4 = load_cp(out_dir / "G4_checkpoint.json")
    # G5/G6 chưa có KẾT QUẢ THẬT để điền, nhưng G5 REDCap dictionary cho biết
    # TÊN BIẾN thật → dùng để sinh khung Bảng 1 (thay vì placeholder chung chung)
    redcap_csv  = out_dir / f"G5_REDCap_dictionary_{study}.csv"
    redcap_vars, ly_do_tu_dien = doc_tu_dien_redcap(redcap_csv)
    # N16 (15/11/2026): tóm tắt G6 HỢP LỆ (đúng dataset khoá) ⇒ nháp Kết quả chép nguyên văn số G6; không ⇒ khung trống.
    # 23/11/2026: phân tích CHÍNH theo SAP (đặc tả G6 vai «chinh» + chữ SAP đã khoá) quyết định ước lượng nào đứng ở §3
    ket_qua_g6 = dung_ket_qua_tu_g6({**doc_tom_tat_g6_hop_le(out_dir),
                                     "gan_o_phan_tich_khac": _gan_o_phan_tich_khac(out_dir)}, tu_dien=redcap_vars,
                                    chi_phoi_nhiem=chi_trinh_bay_phoi_nhiem_g7(out_dir, study),
                                    dac_ta_chinh=_dac_ta_chinh_g6(out_dir), sap=_sap_tom_tat(out_dir, study))
    if ket_qua_g6.get("da_dung"):
        # kết cục phụ của chay_sap_g6 (giả lập lần 3) và (22/11/2026) tác hại theo nhóm SAP §15 — tên nhóm gắn SAU tự kiểm
        ket_qua_g6["s4"] = _ghi_tien_te_g7(gan_ten_nhom(dung_ket_cuc_phu_g6(out_dir), ket_qua_g6.get("nhan_nhom")) or [],
                                           out_dir, study) or None
        if ket_qua_g6.get("s3"):
            ket_qua_g6["s3"] = _ghi_tien_te_g7(neu_ten_ket_cuc_g7(ket_qua_g6["s3"], ket_qua_g6.get("tom_tat_g6"),
                                                                  nhan_bien_g7(out_dir, study)), out_dir, study)
        ket_qua_g6["da_so_sanh"] = khoi_da_so_sanh_g7(out_dir)   # 08/12/2026: p hiệu chỉnh SAP §8 (G6 phương án b)
        ket_qua_g6["ton_hai"] = gan_ten_nhom(dung_ket_cuc_phu_g6(out_dir, ton_hai=True),
                                             ket_qua_g6.get("nhan_nhom")) or None
        if GC.resolve_design_code(out_dir)[0] == "rct":
            ket_qua_g6["cau_ket_cuc_phu"] = cau_ket_cuc_phu_g7(
                out_dir, " ".join(str(v) for v in (ban_luan_tu_dien_giai_g7(out_dir, study) or {}).values()),
                ket_qua_g6.get("nhan_nhom"))
        # 27/12/2026: bảng tuyến tính và bảng gán đa trị của lượt chính in β, OR mà không nói cho mỗi bao nhiêu phút
        nhan_dv = nhan_bien_g7(out_dir, study)
        for khoa in ("s5", "s5_phu"):
            ket_qua_g6[khoa] = kem_don_vi_hang_g7(ket_qua_g6.get(khoa), ket_qua_g6.get("tom_tat_g6"), nhan_dv)
        # 23/11/2026: §5 ĐỦ mọi phân tích độ nhạy SAP cam kết (đặc tả G6 vai «do_nhay»), mỗi mục một khối số G6; mục
        # chưa có kết quả ⇒ ô chờ. Không có đặc tả lẫn chỉ mục ⇒ giữ §5 của lượt chính như cũ.
        do_nhay = dung_do_nhay_g6(out_dir, _sap_tom_tat(out_dir, study),
                                  dinh_tinh=GC.resolve_design_code(out_dir)[0] == "qualitative")
        if do_nhay is not None:
            ket_qua_g6["s5"] = gan_ten_nhom([*(ket_qua_g6.get("s5_phu") or []), *do_nhay], ket_qua_g6.get("nhan_nhom"))
        ket_qua_g6["hinh"] = dung_hinh_g6(out_dir)          # hình G6 tự sinh cùng lượt chạy SAP (21/11/2026)
        # 22/11/2026 (PRISMA 2020 mục 20c, 22): phân nhóm tiền định + khung tóm tắt phát hiện GRADE của phân tích gộp
        ket_qua_g6["phan_nhom"] = dung_phan_nhom_g6(out_dir)
        ket_qua_g6["mo_ta"] = dung_mo_ta_g6(out_dir)        # §3a (22/12/2026, L30)
        ket_qua_g6["tuyen_chon_sap"] = dung_mo_ta_g6(out_dir, tuyen_chon=True)
        nhan_bien = nhan_bien_g7(out_dir, study)            # nhãn biến SAU mọi bước tự kiểm số (L25)
        nhan_bien = {**nhan_bien, **nhan_muc_delphi_g7(ket_qua_g6.get("tom_tat_g6"), nhan_bien)}
        t1_nguoi = ((ket_qua_g6.get("tom_tat_g6") or {}).get("theo_benh") or {}).get("dac_diem_nguoi") or {}
        bang1 = {str(r.get("variable")): (r.get("muc_dem"), r.get("n_thieu"))
                 for r in [*((bang1_in_g7(ket_qua_g6.get("tom_tat_g6"))[0] or {}).get("rows") or []),
                           *(t1_nguoi.get("rows") or [])] if isinstance(r, dict)}
        for khoa in ("s3", "bang_chinh"):
            ket_qua_g6[khoa] = kem_don_vi_hang_g7(ket_qua_g6.get(khoa), ket_qua_g6.get("tom_tat_g6"), nhan_bien)
        ket_qua_g6["ty_le_chinh"] = ty_le_ket_cuc_chinh_g7(out_dir, ket_qua_g6.get("tom_tat_g6"))
        co_nguoi = _muc_co_nguoi_g7(ket_qua_g6.get("tom_tat_g6"))
        for khoa in ("s1", "s2", "s3", "s4", "s5", "phan_nhom", "mo_ta", "tuyen_chon_sap", "ton_hai", "bang_chinh",
                     "ty_le_chinh", "hai_nhom_song_con"):
            ket_qua_g6[khoa] = gan_ten_bien(ket_qua_g6.get(khoa), nhan_bien, bang1 if khoa == "s2" else None, co_nguoi)
        if ket_qua_g6.get("s5"):
            ket_qua_g6["s5"] = [*cau_doi_chieu_do_nhay_g7(out_dir, study, nhan_bien), *ket_qua_g6["s5"]]
        ket_qua_g6["hinh"] = gon_chu_thich_hinh_g7(ket_qua_g6.get("hinh") or [], nhan_bien)
        g1_gp = _g1_g2_g7(out_dir)[0]
        po_g1 = (g1_gp.get("primary_outcome") if isinstance(g1_gp, dict) else None) or {}
        g7_khai = ((_doc_meta_g7(out_dir).get("gate_params") or {}).get("G7") or {})
        ket_qua_g6["tom_tat_phat_hien"] = khoi_tom_tat_phat_hien_g6(
            ket_qua_g6, _gia_tri_chot(po_g1.get("name")) if isinstance(po_g1, dict) else "",
            _muc_grade_da_khai(g7_khai if isinstance(g7_khai, dict) else {})[0])
    else:
        ket_qua_g6["do_nhay_khung"] = khoi_do_nhay_khung(out_dir)
    if ket_qua_g6.get("da_dung") and ket_qua_g6.get("don_vi_nguon"):
        table1_shell = ("*Bảng 1: một dòng mỗi nguồn bằng chứng được đưa vào tổng quan (PRISMA-ScR mục 18) — đặc điểm đã "
                        "lập bản đồ của từng nguồn, mã nguồn ở cột đầu để đối chiếu với trích dẫn của nguồn đó ở mục "
                        "«Trích dẫn từng nguồn được đưa vào»; giá trị chép từ dữ liệu đã khoá qua G6, mã lựa chọn "
                        "đổi sang nhãn từ điển G5.*")
    elif ket_qua_g6.get("da_dung") and ket_qua_g6.get("k_nghien_cuu"):
        table1_shell = ("*Bảng 1: một dòng mỗi nghiên cứu được đưa vào tổng hợp (PRISMA 2020 mục 17); giá trị chép từ dữ "
                        "liệu đã khoá qua G6, mã lựa chọn đổi sang nhãn từ điển G5; số biến cố từng nhánh ở bảng kết quả "
                        "từng nghiên cứu (§3).*")
    elif ket_qua_g6.get("da_dung") and ket_qua_g6.get("bien_bang1"):
        table1_shell = chu_giai_bang1_de_tai_g7(ket_qua_g6, redcap_vars, nhan_bien,   # bảng đã chép từ G6 ở nháp §2
                                                GC.resolve_design_code(out_dir)[0] or "")
    else:
        table1_shell = build_table1_shell(
            redcap_vars, ly_do_vang=ly_do_tu_dien,
            n_theo_nhom=ket_qua_g6.get("n_theo_nhom") if ket_qua_g6.get("da_dung") else None)
    crf_blocks = build_exposure_outcome_blocks(redcap_vars)
    if redcap_vars:
        print(f"  → G5 REDCap: {len(redcap_vars)} biến đọc được từ {redcap_csv.name}")
    else:
        print(f"  → G5 REDCap: 0 biến — {ly_do_tu_dien}")
    if ket_qua_g6.get("da_dung"):
        print(f"  → G6: nháp mục Kết quả chép nguyên văn từ {ket_qua_g6['nguon']} (N = {ket_qua_g6['n_total_txt']}) "
              "— bác sĩ đối chiếu từng dòng rồi xoá nhãn")
    else:
        print(f"  → G6: chưa dựng nháp Kết quả — {ket_qua_g6.get('ly_do')}")
    if crf_blocks:
        print(f"  → Methods §3/§4 tự điền: {crf_blocks['n_exposure_vars']} biến phơi nhiễm, "
              f"{crf_blocks['n_outcome_vars']} biến kết cục")

    # Đọc G0 pubmed raw để lấy metadata bài báo
    pubmed_raw  = load_pubmed_raw(out_dir / "G0_pubmed_raw.json")
    pmid_meta   = build_pmid_meta(pubmed_raw)

    # ── Bước 2: Trích xuất dữ liệu từ checkpoints ──
    print("🔍 Bước 2/8: Trích xuất dữ liệu...")

    # Từ G0
    # SỬA: .get("pubmed_results", {}) không dùng default {} khi key tồn tại
    # với giá trị null — bọc "or {}" để tránh crash pub_results.get(...) sau đó.
    topic         = g0.get("topic") or study
    pub_results   = g0.get("pubmed_results") or {}
    n_sr          = pub_results.get("n_sr", 0)
    n_rct         = pub_results.get("n_rct", 0)
    n_guideline   = pub_results.get("n_guideline", 0)
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    # 16/11/2026: khoảng trống PI đã viết ở G1 đứng đầu, thay ô chờ điền của G0 (tổng quan/định tính từng bị hỏi lại)
    research_gaps = QD.khoang_trong_cho_van_ban(QD._json(out_dir / "study_meta.json"), g0.get("research_gaps") or [])
    # Lấy PMIDs từ pubmed_raw (toàn bộ các loại)
    pmids: list[str] = []
    for cat_articles in pubmed_raw.values():
        if isinstance(cat_articles, list):
            for art in cat_articles:
                pid = str(art.get("pmid", "")).strip()
                if pid and pid not in pmids:
                    pmids.append(pid)
    pmids = uu_tien_theo_sang_loc_g0(out_dir, study, pmids)
    # 22/12/2026 (L39): bài đề cương nộp đã trích và đã xác minh đứng trước; giữ thứ tự trong từng nhóm
    da_xac_minh = tltk_da_xac_minh_g7(out_dir, study)
    pmids = [p for p in pmids if p in da_xac_minh] + [p for p in pmids if p not in da_xac_minh]

    # Từ G1
    # SỬA: .get("design", {}) không dùng default {} khi key tồn tại với giá
    # trị null — bọc "or {}" để tránh crash design_info.get(...) ngay dưới.
    design_info   = g1.get("design") or {}
    # ★ VÁ 2026-07-28 (soi độc lập): dòng cũ CHỈ đọc G1, bỏ qua G2 — trong khi
    # gate_contract.py::resolve_design_code() đã có SẴN từ 2026-07-27 để đóng
    # đúng lỗi này (G2 nhận `--design rct` tường minh, G1 suy nhầm "cohort" —
    # G3/G4/G6 dùng resolve_design_code nên đúng, G7 thì không). Tái hiện được
    # thật: bản thảo nộp tạp chí tự khai "Chuẩn báo cáo: STROBE 2007" và đính
    # kèm phụ lục 22-mục STROBE cho một đề tài đã được xác nhận là RCT ở G2 —
    # thiếu toàn bộ mục CONSORT bắt buộc (ngẫu nhiên hóa, che giấu phân bổ, làm
    # mù, sơ đồ CONSORT). Docstring của resolve_design_code từng khẳng định SAI
    # "G5/G7/G9 vốn đã đọc cả hai checkpoint nên không dính" — đã đính chính.
    design_code, design_drift_warning = GC.resolve_design_code(out_dir)
    if design_drift_warning:
        print(f"  {design_drift_warning}")
    design_primary = design_info.get("primary") or g1.get("design_primary") or "Cohort tiến cứu"
    design_primary = ten_thiet_ke_g7(design_primary, bien_the_g7(out_dir), _theo_cum_g7(out_dir))
    # STROBE mục 9 (Bias) — bảng kiểm soát sai lệch đã tính sẵn ở G1 (BIAS_CONTROLS theo
    # design_code), nay đọc lại từ checkpoint thay vì luôn để trống [CẦN].
    # 23/11/2026: sổ sai lệch ĐÃ CHỐT của đề tài (G1.bias_controls) thắng khuôn chung theo thiết kế
    bias_controls = bang_sai_lech_chot_g7(out_dir) or design_info.get("bias_controls") or []
    # ★ VÁ 2026-07-28 — HAI NGUỒN SỰ THẬT KHÔNG ĐỐI CHIẾU NHAU.
    # Trước đây reporting_std lấy THẲNG từ trường G1 tự ghi — dựa trên design_code
    # CŨ của G1 (trước khi resolve_design_code() sửa lại theo G2). Hệ quả tái hiện
    # được: design_code sửa đúng thành "rct", nhưng reporting_std vẫn là "STROBE
    # 2007" của G1 cũ — bản thảo tự khai "Chuẩn báo cáo: STROBE 2007" NGAY TRÊN
    # TRANG ĐẦU trong khi phụ lục checklist (dùng REPORTING_CHECKLISTS[design_code]
    # đúng) lại in 30 mục CONSORT dưới tiêu đề "STROBE 2007" — hai chuẩn trộn vào
    # nhau trong CÙNG một bản thảo. Chỉ khi KHÔNG có cảnh báo lệch mới tin trường
    # G1 tự ghi (giữ đường cũ cho các trường hợp G1/G2 khớp nhau).
    if design_drift_warning:
        reporting_std = _checklist_cho_thiet_ke(design_code)[0]
    else:
        reporting_std = (
            design_info.get("reporting_standard")
            or g1.get("reporting_standard")
            or "STROBE 2007"
        )
        # Chuẩn hóa reporting_std (một số checkpoint lưu "STROBE", không phải "STROBE 2007")
        if reporting_std and " " not in reporting_std:
            year_map = {"STROBE": "2007", "CONSORT": "2025", "STARD": "2015", "PRISMA": "2020"}
            for k, yr in year_map.items():
                if reporting_std.upper().startswith(k):
                    reporting_std = f"{k} {yr}"
                    break
    # 11/12/2026 (YC-06): biến thể có chuẩn bài báo THAY chuẩn của mã chuỗi (tổng quan phạm vi ⇒ PRISMA-ScR 2018) —
    # câu «báo cáo theo chuẩn …» của Phương pháp §1 và bảng kiểm chính cùng một chuẩn với K18
    reporting_std = chuan_bai_bao_bien_the_g7(design_code, bien_the_g7(out_dir)) or reporting_std
    if design_code == "qualitative":  # 24/12/2026: bảng kiểm kèm bài là 21 mục SRQR; COREQ đi kèm khi có phỏng vấn
        reporting_std = "SRQR 2014"

    # Từ G2 — VÁ 04/10/2026 (soát từng cổng, G7-03): «đã được IRB phê duyệt» chỉ khi chữ ký sổ cái G2 khớp gói đạo
    # đức hiện tại VÀ hợp đồng chất lượng G2 đạt (bản cũ tin g2_irb_number — trường có thể còn sót sau khi G2 tụt).
    # Một nguồn duy nhất cho «G2 đã duyệt» (g7_quality_gate.g2_da_duyet — cùng hợp đồng G5/G6/G10).
    g2_da_duyet, _g2_ly_do = G7Q.g2_da_duyet(study, out_dir, repo_root=BASE)
    irb_number  = (g2.get("g2_irb_number") if g2_da_duyet else None) or "[CẦN SỐ IRB THẬT]"
    icf_version = g2.get("g2_icf_version") or "[CẦN PHIÊN BẢN ICF ĐÃ DUYỆT]"
    registration = _dang_ky_g7(out_dir, g2.get("g2_registration") or "[CẦN SỐ ĐĂNG KÝ CLINICALTRIALS.GOV/PROSPERO]")

    # Từ G3
    # SỬA: .get(key, default) không dùng default khi key tồn tại với giá trị
    # null — bọc "or" để tránh crash khi n_total/n_adjusted/power dùng trong
    # so sánh số/arithmetic (vd int(power*100), n_adjusted>0) ngay sau.
    n_total    = g3.get("n_total") or 0
    n_adjusted = g3.get("n_adjusted") or n_total
    alpha      = g3.get("alpha") or 0.05
    power      = g3.get("power") or 0.80
    effect_val  = g3.get("effect_val")
    effect_type = g3.get("effect_type") or "HR"
    formula_used = _cong_thuc_g3_sach(g3.get("formula_used") or "")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 17, phát hiện HIGH):
    # đọc lại hypothesis_type/margin đã ghim ở G3 (vòng 15) để nối phụ lục
    # CONSORT-NI/Equivalence (Piaggio 2012) vào checklist khi cần.
    hypothesis_type = g3.get("hypothesis_type") or "superiority"
    margin = g3.get("margin")

    # Từ G4 — VÁ 04/10/2026 (G7-03): «SAP đã khoá» chỉ khi G4 chấm trực tiếp PASS_G4_SAP_LOCKED (gồm chữ ký); bản cũ
    # in «ký ngày X (G4=LOCKED)» từ g4_lock_date của checkpoint — trường run_g4_auto/approve_gate không ghi theo khoá thật.
    sap_khoa     = bool(GC.g4_quality_contract_satisfied(study, repo_root=BASE))
    g4_status    = "LOCKED" if sap_khoa else str(g4.get("g4_status") or "PENDING")
    g4_lock_date = _ngay_khoa_sap(study, g4) if sap_khoa else None

    print(f"  → G0: topic='{topic[:50]}', {n_sr} SR, {n_rct} RCT, {len(pmids)} PMIDs")
    print(f"  → G1: design_code={design_code}, std={reporting_std}")
    print(f"  → G2: IRB={irb_number}, registration={registration}")
    print(f"  → G3: N={n_adjusted}, alpha={alpha}, power={int(power*100)}%")
    print(f"  → G4: {g4_status}")

    # ── Bước 3: Chuẩn bị reporting checklist ──
    print(f"\n📋 Bước 3/8: Chuẩn bị checklist {reporting_std}...")
    std_name, std_total, items_list = _checklist_cho_thiet_ke(design_code)
    # VÁ 04/10/2026 (G7-11): đếm từ CHÍNH khối phụ lục (_render_checklist_block). 22/11/2026 (chiều): số dòng ☑ chỉ
    # biết SAU khi có bản thảo (K18 chấm ở Bước 5) — ở đây chỉ in số dòng.
    print(f"  → {len(items_list)} dòng checklist (chuẩn {std_name} có {std_total} mục chính thức); trạng thái do K18 "
          "chấm sau khi sinh bản thảo")

    # ── Bước 4: Sinh manuscript ──
    print(f"\n✍️  Bước 4/8: Sinh bản thảo IMRAD ({design_code} / {reporting_std})...")
    manuscript = generate_manuscript(
        study=study,
        topic=topic,
        n_sr=n_sr,
        n_rct=n_rct,
        n_guideline=n_guideline,
        research_gaps=research_gaps,
        pmids=pmids,
        nhom_bai=nhom_bai_g0(pubmed_raw),
        bien_the=bien_the_g7(out_dir),
        pmid_meta=pmid_meta,
        design_code=design_code,
        design_primary=design_primary,
        reporting_std=reporting_std,
        chuan_kem=chuan_kem_dinh_tinh_g7(_doc_meta_g7(out_dir)) if design_code == "qualitative"
        else chuan_kem_g7(out_dir, reporting_std),
        irb_number=irb_number,
        irb_kem=QD.phe_duyet_kem(out_dir),
        icf_version=icf_version,
        registration=registration,
        n_total=n_total,
        n_adjusted=n_adjusted,
        alpha=alpha,
        power=power,
        effect_val=effect_val,
        effect_type=effect_type,
        formula_used=formula_used,
        sap_tom_tat=_sap_tom_tat(out_dir, study),
        nguon_effect=_nguon_tham_so_g3(out_dir, effect_type),
        khong_bu_that_lac=khong_bu_that_lac_g3(out_dir),
        ly_do_mien=_ly_do_mien_g7(out_dir),
        ly_do_khong_co_mau=_ly_do_kcm_g7(out_dir),
        cau_gia_thuyet=_cau_gia_thuyet_g7(out_dir),
        khoi_rct=(_khoi_rct_g7(out_dir, _sap_tom_tat(out_dir, study), hypothesis_type) if design_code == "rct" else None),
        khoi_doi_tuong=_khoi_doi_tuong_g7(out_dir),
        khoi_chan_doan_du_bao=_khoi_chan_doan_du_bao_g7(out_dir, design_code),
        khoi_rob_me=(_khoi_rob_me_g7(out_dir) if design_code == "sr_ma" else None),
        khoi_tong_quan=(_khoi_tong_quan_g7(out_dir, study, redcap_vars) if design_code == "sr_ma" else None),
        tom_tat_tong_quan=(_tom_tat_tong_quan_g7(out_dir, study) if design_code == "sr_ma" else None),
        # 06/12/2026 (gộp #531 + K18 biến thể): đơn vị đếm và nhãn mặc định theo ITS (`don_vi_tuyen_chon_g7`); nhãn
        # nhánh và câu phân bổ khai trong sổ biến thể thắng nhãn mặc định
        # 17/12/2026 (loại 13/23): thử nghiệm giai thừa thêm khối số theo TỪNG SO SÁNH CHÍNH (CONSORT giai thừa 2023
        # mục 13a, 13b, 16) — sổ không đủ bốn nhóm điều trị ⇒ khối rỗng
        khoi_tuyen_chon=tuyen_chon_kem_dap_ung_g7(
            (lambda k: khoi_tuyen_chon_g7(k, design_code, _don_vi_luong_g7(out_dir, don_vi_tuyen_chon_g7(g3)[0]),
                                          _nhan_nhanh_luong_g7(out_dir, don_vi_tuyen_chon_g7(g3)[1]),
                                          _cau_phan_bo_luong_g7(out_dir))
             + khoi_so_sanh_chinh_giai_thua_g7(k) + khoi_dinh_kieu_gen_g7(k)
             + khoi_lech_itt_g7(out_dir, study, design_code)
             + khoi_rut_lui_theo_gioi_g7(out_dir, study, design_code,
                                         _nhan_nhanh_luong_g7(out_dir, don_vi_tuyen_chon_g7(g3)[1]))
             + _cau_cuoi_luong_g7(out_dir, k))(doc_so_do_luong_g7(out_dir, study)),
            out_dir),
        cau_lech_phan_bo=((lambda n: cau_lech_so_phan_bo_g7(out_dir, study, n)) if design_code == "rct" else None),
        boi_canh_vn=_boi_canh_vn(out_dir),
        ban_luan=ban_luan_tu_dien_giai_g7(out_dir, study) if ket_qua_g6.get("da_dung") else None,
        so_nguoi_tham_gia=so_nguoi_tom_tat_g7(out_dir, study, design_code, ket_qua_g6, don_vi_tuyen_chon_g7(g3)[0]),
        hon_hop_cau=_hon_hop_g7(out_dir),
        g3_n_chot=g3.get("confirmed_n"),
        g3_tham_so=tham_so_co_mau_g7(design_code, ((_doc_meta_g7(out_dir).get("gate_params") or {}).get("G3") or {}).get(
            "confirmed_n_method"), g3.get("formula_used")),
        ket_cuc_co_mau=ket_cuc_co_mau_g7(out_dir),
        nhom_co_mau=nhom_co_mau_g7(g3, n_adjusted, design_code),
        co_so_co_mau=co_so_gia_dinh_co_mau_g7(out_dir, g3, design_code),
        ket_cuc_phu_g1=(lambda v: v if isinstance(v, list) else None)(_g1_g2_g7(out_dir)[0].get("secondary_outcomes")),
        hypothesis_type=hypothesis_type,
        g4_status=g4_status,
        g4_lock_date=g4_lock_date,
        target_journal=args.target_journal,
        word_limit=args.word_limit,
        run_date=run_date,
        table1_shell=table1_shell,
        crf_blocks=crf_blocks,
        bias_controls=bias_controls,
        bien_phap_sai_lech=_khai_pi_g7(_doc_meta_g7(out_dir), "bias_controls"),
        ket_cuc_consort=KCC.dong_ban_thao(_doc_meta_g7(out_dir), design_code),
        # THÊM 2026-09-01: cùng thẩm quyền SAP với nhánh proportional odds
        # của G6 — hai cổng phải kể MỘT chuyện về mô hình phân tích chính.
        outcome_ordinal=(design_code == "cross_sectional"
                         and GC.sap_declares_ordinal(out_dir, study)),
        mien_dong_thuan=g2_da_duyet and g2.get("g2_icf_waiver_approved") is True,
        ket_qua_g6=ket_qua_g6,
        khoi_consort=khoi_consort_bo_sung_g7(out_dir, study, design_code),
        don_vi_diem=don_vi_diem_g3(g3),
        ten_bang1=_ten_bang1_bien_the_g7(out_dir),
        thay_bang1=_cau_bien_the_g7(out_dir, "thay_bang1"),
        khong_kiem_dinh=_cau_bien_the_g7(out_dir, "khong_kiem_dinh"),
        don_vi_co_mau=don_vi_co_mau_g7(out_dir, g3),
        don_vi_dem=don_vi_dem_g7(out_dir),
        ty_le_bu=ty_le_bu_g3(out_dir),
        boi_so_bu=boi_so_bu_g3(out_dir),
        khoi_chuan=khoi_chuan_bao_cao_g7(out_dir, study, design_code, redcap_vars,
                                         (g1.get("design") or {}).get("reporting_extensions") or []),
    )

    # SỬA 16/11/2026: ô hỏi lại điều ĐÃ CHỐT (mục tiêu, cơ sở, tiêu chí, phơi nhiễm, kết cục, phần mềm SAP §10…) lấy
    # thẳng từ quyết định đã chốt thay vì để tác giả gõ lại.
    manuscript, da_lap_g7 = lap_o_da_chot_g7(manuscript, out_dir, study)
    manuscript = thoi_gian_thu_thap_g7(manuscript, out_dir)
    manuscript = ha_chu_nhan_manh_g7(bo_dau_vet_noi_bo_g7(manuscript))
    manuscript = gop_canh_bao_lap_g7(ha_hoa_giua_cau_g7(don_dau_cau_g7(manuscript)))
    manuscript, pmid_chua_co_g7 = bo_sung_tltk_g7(manuscript, out_dir, study)
    # 23/12/2026: quy tắc công bố «ô có dưới k người» của SAP — che SAU mọi bước sửa chữ, TRƯỚC bảng kiểm K18 và Word
    manuscript, dong_che = che_o_nho_g7(manuscript, out_dir, study)
    if dong_che:
        print(f"  → {dong_che}")
    if pmid_chua_co_g7:
        print(f"  ⚠ PMID trích trong thân chưa có trong danh mục đã xác minh: {', '.join(pmid_chua_co_g7)}")
    if da_lap_g7:
        print(f"  → Lấy từ quyết định đã chốt (không hỏi lại): {', '.join(da_lap_g7)}")

    # ── Bước 5: Bảng số từ + checklist ──
    # 22/11/2026 (chiều): trạng thái bảng kiểm do K18 chấm trên CHÍNH bản thảo vừa sinh (không còn ☑ theo cờ tĩnh);
    # số «tự điền» trên checkpoint = số dòng ☑ của khối chính phụ lục.
    print("  → Sinh bảng số từ và checklist (K18 chấm trạng thái từng mục)...")
    word_table   = word_count_table(args.word_limit)
    _bien_the_k18 = bien_the_g7(out_dir)
    k18_ban_thao = ket_qua_k18_g7(manuscript, design_code, _bien_the_k18)
    _chuan_k18, _muc_bk, _nhan_bk, _tong_bk = bang_kiem_chinh_g7(design_code, _bien_the_k18, items_list, reporting_std,
                                                                std_total)
    _khoi, auto_count, so_dong_checklist = _render_checklist_block(_muc_bk, _nhan_bk, _tong_bk,
                                                                   k18_ban_thao.get(_chuan_k18), _chuan_k18)
    checklist_md = generate_checklist(
        design_code=design_code,
        reporting_std=reporting_std,
        std_total_items=std_total,
        irb_number=irb_number,
        registration=registration,
        n_adjusted=n_adjusted,
        alpha=alpha,
        power=power,
        specialist_modules=g1.get("specialist_modules") or [],
        hypothesis_type=hypothesis_type,
        margin=margin,
        reporting_extensions=(g1.get("design") or {}).get("reporting_extensions") or [],
        md=manuscript,
        k18=k18_ban_thao,
        bien_the=_bien_the_k18,
    )

    # Ghép toàn bộ artifact
    artifact = tach_cau_khoi_bang(manuscript + "\n" + word_table + "\n" + checklist_md + (
        "\n---\n"
        "\n*[BẢN NHÁP TỰ ĐỘNG — DRAFT G7] "
        "Cần bác sĩ kiểm chứng và điền kết quả thật trước khi nộp tạp chí.*\n"
    ))

    # ── Bước 6: Lưu Markdown ──
    print("\n💾 Bước 5/8: Lưu A8 Markdown...")
    md_path = out_dir / f"G7_A8_MANUSCRIPT_{study}.md"
    # ★ VÁ 2026-07-28 — MẤT CÔNG VIẾT TAY. Chạy lại G7 GHI ĐÈ thẳng bản thảo. Ở G0
    # điều đó chỉ mất một khung PICO; ở đây nó xoá TOÀN BỘ phần bác sĩ đã viết —
    # Results, Discussion, Kết luận — tức nhiều ngày công. Và người ta có lý do
    # chính đáng để chạy lại (thêm --target-journal, sau khi G3/G5 có dữ liệu mới).
    # Nay luôn giữ một bản sao trước khi đè, và NÓI RÕ trên màn hình.
    if md_path.exists():
        try:
            _old = md_path.read_text(encoding="utf-8")
            _bak = out_dir / (f"G7_A8_MANUSCRIPT_{study}"
                              f".bak-{datetime.now():%Y%m%d-%H%M%S}.md")
            _bak.write_text(_old, encoding="utf-8", newline="\n")
            _n_written = len(re.findall(r"\[CẦN", _old))
            print(f"  ↩ Đã sao lưu bản thảo cũ: {_bak.name} "
                  f"(bản cũ còn {_n_written} ô [CẦN…])")
            print("     Nếu bạn ĐÃ VIẾT TAY vào bản cũ, phần đó nằm trong file .bak — "
                  "bản mới là KHUNG sinh lại, không chứa nội dung bạn viết.")
        except OSError as _e:
            print(f"  ⚠ Không sao lưu được bản thảo cũ ({_e}) — vẫn tiếp tục ghi đè")
    md_path.write_text(artifact, encoding="utf-8", newline="\n")
    print(f"  → {md_path} ({len(artifact)//1000}KB, ~{len(artifact.split())} từ)")

    # ── Bước 7: Guardrail ──
    print("\n🛡️  Bước 6/8: Kiểm guardrail R1-R7...")
    g7_errors, g7_warnings = guardrail_g7(artifact)
    for w in g7_warnings:
        print(f"  {w}")
    for e in g7_errors:
        print(f"  {e}")
    guardrail_status = "✅ PASS" if not g7_errors else f"⚠ {len(g7_errors)} LỖI"
    print(f"  → Guardrail: {guardrail_status}")

    # ── Bước 8: DOCX ──
    print("\n📄 Bước 7/8: Xuất DOCX...")
    docx_path = export_docx_g7(artifact, study, out_dir, target_journal=args.target_journal)
    if docx_path:
        print(f"  → {docx_path}")
    else:
        print("  → Bỏ qua DOCX (python-docx chưa cài)")

    # ── Bước 9: Checkpoint ──
    print("\n💾 Bước 8/8: Ghi G7_checkpoint.json...")
    cp_path = write_checkpoint(
        study=study,
        out_dir=out_dir,
        run_date=run_date,
        design_code=design_code,
        reporting_std=reporting_std,
        target_journal=args.target_journal,
        word_limit=args.word_limit,
        pmids_used=pmids[:10],
        n_adjusted=n_adjusted,
        guardrail_status=guardrail_status,
        guardrail_errors=g7_errors,
        md_path=md_path,
        docx_path=docx_path,
        checklist_auto=auto_count,
        checklist_total=so_dong_checklist,
        crf_blocks=crf_blocks,
        design_drift_warning=design_drift_warning,
        ket_qua_g6=ket_qua_g6,
        o_cho_co_du_kien_khi_sinh=G7Q.o_cho_co_du_kien(out_dir, study, artifact, design_code=design_code),
    )
    print(f"  → {cp_path}")

    # ── HỢP ĐỒNG CHẤT LƯỢNG G7 (mới 2026-07-28) ──────────────────────────────
    # Trước bản này G7 in "✅ G7 HOÀN THÀNH" + thoát mã 0 vô điều kiện. Chạy thử
    # thật trên đề tài chỉ có G0 (và G0 còn BLOCKED, thoát mã 2), không hề có
    # G1–G6: G7 vẫn sinh trọn bản thảo 3.547 từ, guardrail "✅ PASS", thoát 0.
    # Tức tuyên bố hoàn thành một BẢN THẢO GỬI TẠP CHÍ cho đề tài chưa có câu hỏi,
    # chưa có thiết kế, chưa qua Hội đồng Đạo đức, chưa có dữ liệu.
    # g7_quality_gate đọc bản thảo TỪ ĐĨA nên cũng phản ánh phần bác sĩ viết tay.
    quality = G7Q.evaluate_study(study, out_dir)
    G7Q.write_quality_report(study, out_dir, quality)
    try:
        _cp = json.loads(cp_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        _cp = {}
    _cp["o_lay_tu_quyet_dinh_da_chot"] = da_lap_g7  # ô bản thảo lấy từ quyết định đã chốt (nguồn: quyet_dinh_da_chot)
    _cp["quality_gate"] = {
        "status": quality["status"],
        "contract_version": quality.get("contract_version"),
        "automated_checks_passed": quality.get("automated_checks_passed"),
        "human_confirmation_complete": quality.get("human_confirmation_complete"),
        "placeholder_counts": quality.get("placeholder_counts", {}),
        "unsupported_claims": quality.get("unsupported_claims", []),
        "pending_actions": quality.get("pending_actions", []),
    }
    # gate_status nói THẬT thay vì hằng số cứng "DRAFT — CHỜ KẾT QUẢ THẬT".
    _cp["gate_status"] = {
        G7Q.STATUS_CONFIRMED: "PASS — bản thảo đã được tác giả chốt, sẵn sàng G8",
        G7Q.STATUS_BLOCKED: "BLOCKED — thiếu tiền đề hoặc còn lỗi liêm chính",
    }.get(quality["status"], "DRAFT — CHỜ KẾT QUẢ THẬT + tác giả chốt (gate_params.G7)")
    if quality.get("needs_input"):
        _cp["needs_input"] = quality["needs_input"]
    cp_path.write_text(json.dumps(_cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    # ── Tóm tắt ──
    n_can_total   = len(re.findall(r'\[CẦN', artifact))
    n_can_result  = len(re.findall(r'\[CẦN KẾT QUẢ THẬT', artifact))
    n_can_fill    = n_can_total - n_can_result

    print(f"\n{'='*68}")
    if quality["status"] == G7Q.STATUS_CONFIRMED:
        print(f"  ✅ G7 — BẢN THẢO ĐÃ ĐƯỢC TÁC GIẢ CHỐT — {study}")
    elif quality["status"] == G7Q.STATUS_BLOCKED:
        print(f"  🚧 G7 CHƯA ĐẠT KIỂM TỰ ĐỘNG — {study}")
    else:
        print(f"  🟡 G7 ĐÃ DỰNG KHUNG BẢN THẢO — CHƯA SẴN SÀNG NỘP — {study}")
    print(f"{'='*68}")
    print(f"\n  📁 Thư mục: {out_dir}/")
    print(f"  📝 A8 Markdown: {md_path.name}  (~{len(artifact.split())} từ)")
    if docx_path:
        print(f"  📄 A8 DOCX:     {docx_path.name}")
    print(f"  💾 Checkpoint:  {cp_path.name}")
    print("\n  THỐNG KÊ BẢN THẢO:")
    print(f"  • PMIDs seed từ G0:   {min(10, len(pmids))} PMID")
    print(f"  • Mục checklist tự điền: {auto_count}/{so_dong_checklist}")
    print(f"  • Ô [CẦN KẾT QUẢ THẬT]:  {n_can_result}")
    print(f"  • Ô [CẦN] khác:       {n_can_fill}")
    print(f"  • Guardrail:          {guardrail_status}")
    print(f"  • G7 quality:         {quality['status']}")
    if quality.get("unsupported_claims"):
        print("\n  ⚠️  BẢN THẢO KHẲNG ĐỊNH VIỆC CHƯA CÓ BẰNG CHỨNG:")
        for c in quality["unsupported_claims"]:
            print(f"     • {c}")
    if quality.get("pending_actions"):
        print("\n  VIỆC CÒN LẠI TRƯỚC KHI BẢN THẢO SẴN SÀNG (G8):")
        for i, action in enumerate(quality["pending_actions"], 1):
            print(f"  {i}. {action}")
        print("\n  Chấm lại bất cứ lúc nào (không sinh lại bản thảo, không đè bản đã sửa):")
        print(f"     python tools/g7_quality_gate.py --study {study}")
    else:
        print(f"\n  Bước kế: G8 — bình duyệt độc lập cho đề tài {study}.")
    if not args.target_journal:
        print(f"\n  Chọn tạp chí mục tiêu → chạy lại: python tools/run_g7_auto.py "
              f"--study {study} --target-journal \"Tên tạp chí\"")
    print("\n  ⚠️  KHÔNG nộp tạp chí khi còn ô [CẦN KẾT QUẢ THẬT].")
    print("  Cần bác sĩ kiểm chứng toàn bộ nội dung trước khi nộp.")
    print(f"\n{'='*68}\n")

    # Mã thoát rời nghĩa theo gate_contract:
    #   3 = guardrail liêm chính lỗi, HOẶC kiểm tự động của G7 chưa sạch (thiếu
    #       thiết kế G1, artifact khuyết, hoặc bản thảo khẳng định việc chưa làm)
    #   2 = DỪNG chờ input đời thực (chưa có kết quả thật / tác giả chưa chốt)
    #   0 = bản thảo đã được tác giả chốt
    # ★ VÁ 2026-07-28: trước đây chỉ có nhánh mã 3 cho guardrail; mọi trường hợp
    # còn lại đều thoát 0 kèm banner "HOÀN THÀNH", kể cả bản thảo rỗng ruột.
    if g7_errors or quality["status"] == G7Q.STATUS_BLOCKED:
        raise SystemExit(GC.EXIT_GUARDRAIL_FAIL)
    if quality["status"] != G7Q.STATUS_CONFIRMED:
        raise SystemExit(GC.EXIT_BLOCKED)


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    main()
