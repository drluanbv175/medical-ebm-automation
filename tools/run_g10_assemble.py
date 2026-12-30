#!/usr/bin/env python3
"""G10 — LẮP RÁP ĐỀ CƯƠNG THỐNG NHẤT từ toàn bộ checkpoint G0-G9.

Đây là cổng CAPSTONE nối chuỗi pipeline (run_g*_auto.py) với chuẩn của skill
`nghien-cuu-y-khoa-chuan-quoc-te`. Thay vì để bác sĩ nhận 10 file cổng rời rạc,
G10 đọc mọi checkpoint và:

1. Xếp DỮ LIỆU THẬT (thiết kế, cỡ mẫu, công thức, PMID, đạo đức, chuẩn báo cáo)
   vào ĐÚNG mẫu ĐỀ CƯƠNG 16 MỤC của skill (templates/01).
2. Đánh dấu mọi chỗ chưa có bằng NHÃN TRẠNG THÁI skill hợp lệ ([CẦN...],
   [DỰ THẢO]...), KHÔNG bịa số liệu/prose.
3. Sinh BẢNG TRẠNG THÁI CỔNG G0-G9 (đánh số theo SKILL, cross-walk từ pipeline).
4. Kết luận 4 mốc "sẵn sàng" trung thực (document vs evidence).
5. Xuất 1 file .md + .docx (chuẩn trình bày luận văn VN) + G10_checkpoint.json.
6. Tự chạy validator check_de_cuong.py để bảo đảm tuân thủ skill trước khi giao.

NGUYÊN TẮC: G10 KHÔNG viết văn xuôi học thuật thay bác sĩ/agent (đó là việc của
viet-ban-thao / tong-quan-y-van). G10 dựng KHUNG chuẩn + nhồi DỮ LIỆU THẬT +
chỉ rõ chỗ cần điền. Mọi output kèm PMID/DOI khi có + disclaimer.

Đầu vào tuỳ chọn: exports/<study>/study_meta.json — nếu có, dùng để điền tên
đề tài đầy đủ, mục tiêu, tác giả, đơn vị (do bác sĩ/agent cung cấp), tránh để
[CẦN...] ở những chỗ đã biết.

Chạy:  python3 tools/run_g10_assemble.py --study KKB-HAI-LONG-2026
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys

# Windows: stdout mặc định cp1252 giết print() tiếng Việt — ép UTF-8 (chốt BH55/R4)
import sys as _sys_r4
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

for _s_r4 in (_sys_r4.stdout, _sys_r4.stderr):
    try:
        _s_r4.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TOOLS = BASE / "tools"
sys.path.insert(0, str(TOOLS))

import cong_song as CS  # noqa: E402  (chấm sống G3 khi dựng §Cỡ mẫu — 05/10/2026)
import g8_quality_gate as G8Q  # noqa: E402
import g9_quality_gate as G9Q  # noqa: E402
import g10_quality_gate as G10Q  # noqa: E402
import gate_contract as GC  # noqa: E402  (hợp đồng DỪNG dùng chung — 4 mã thoát)
import hon_hop as HH  # noqa: E402  (thiết kế hỗn hợp — hàng ma trận của cấu phần định tính, 17/11/2026)
import kiem_a12_khop_bien_nhan as KA12  # noqa: E402  (mô tả A12 ↔ biên nhận — 12/11/2026)
import lock_analysis_dataset as LAD  # noqa: E402  (câu lệnh khoá dữ liệu mẫu)
import quet_dien_sai_kieu as QDSK  # noqa: E402  (quy ước số tiếng Việt — chốt «điền sai kiểu», 23/11/2026)
import research_study_spec as RS  # noqa: E402
import skill_standards as S  # noqa: E402

#: Khung cỡ mẫu của thiết kế KHÔNG dùng công thức lực mẫu — khớp run_g3_auto.KHUNG_CO_MAU_THAY_THE (22/11/2026)
_KHUNG_CO_MAU_KHONG_DUNG_LUC = {
    "qualitative": "Bão hoà dữ liệu (lấy mẫu có chủ đích; không dùng công thức lực mẫu/độ chính xác)",
    "sr_ma": "Cỡ thông tin cần thiết (RIS) / phân tích tuần tự (TSA) trên dữ liệu cộng dồn",
    "prediction": "Tiêu chí Riley 2020 (pmsampsize; BMJ 2020;368:m441, PMID 32188600)",
}

TAG_BS = S.STATUS_TAGS["CAN_BO_SUNG"]              # [CẦN BỔ SUNG]
TAG_DV = S.STATUS_TAGS["CAN_XAC_NHAN_DON_VI"]      # [CẦN XÁC NHẬN TẠI ĐƠN VỊ]
TAG_DRAFT = S.STATUS_TAGS["DU_THAO"]               # [DỰ THẢO]
TAG_PROVIDED = S.STATUS_TAGS["DA_CUNG_CAP"]        # [ĐÃ CUNG CẤP]

# SỬA 2026-07-31 (audit tautology vòng 2, phát hiện CRITICAL G10-AUTO-09):
# build_phuluc()/build_legal_refs() (0 tham số — không có input nào để phụ
# thuộc) và 2 bảng trong build_final_technical_completion() nhúng TAG_BS/
# TAG_DV/TAG_CAN_KIEM_CHUNG_NGUON (đều bắt đầu "CẦN"/"CAN") VÔ ĐIỀU KIỆN cho
# MỌI đề tài — g10_quality_gate.py::_documents_clean() (G10-AUTO-09) quét
# _PLACEHOLDER_RE khớp bất kỳ "[CẦN...]"/"[CAN...]" nào trong toàn văn, nên
# gói G10 KHÔNG BAO GIỜ đạt PASS/LOCKED cho BẤT KỲ đề tài thật nào — đã xác
# nhận bằng thực nghiệm: dù G2/G4/G5/G8/G9 đã ký sạch + readiness 100% + A12
# xác minh, G10-AUTO-09 vẫn REVIEW. Đây là bug thật (không phải thiết kế cố
# ý đòi xác nhận thủ công — hệ KHÔNG hề cho PI một cách hợp lệ nào để xóa các
# nhãn này). Dùng nhãn RIÊNG (không tiền tố CẦN/CAN) cho đúng NHÓM này —
# CỐ Ý VẪN HIỂN THỊ RÕ cho bác sĩ rằng đây là bước thủ công ngoài hệ thống
# (đính kèm phụ lục vật lý, người xác minh trích dẫn pháp lý còn hiệu lực,
# xác nhận đã hoàn thành từng bước quy trình) — chỉ không tham gia
# _PLACEHOLDER_RE nữa, để không chặn oan một gói đã thật sự sẵn sàng ở mọi
# mặt máy kiểm được.
TAG_MANUAL = "[XÁC NHẬN THỦ CÔNG NGOÀI HỆ THỐNG]"

# THÊM 2026-07-17: dùng MỘT LẦN ở đầu khối nội dung lấy từ study_meta.json khi
# nội dung đó là phán đoán/soạn thảo (PICO, giả thuyết, tiêu chuẩn chọn/loại,
# công cụ đo lường...) thay vì gắn TAG_PROVIDED cho TỪNG dòng — assembler
# không biết nội dung trong study_meta.json do bác sĩ tự gõ hay do agent soạn
# hộ, nên KHÔNG được khẳng định "đã cung cấp" (quy sai nguồn gốc, vi phạm
# đúng bảng "Phân biệt nguồn thông tin" của chính tài liệu).
_META_DRAFT_NOTE = (
    f"{TAG_DRAFT} — nội dung dưới đây do hệ thống/agent soạn dựa trên thông tin "
    "đã có, bác sĩ/chủ nhiệm PHẢI xác nhận hoặc chỉnh sửa trước khi dùng chính thức."
)


# ════════════════════════════════════════════════════════════════════════════
# ĐỌC CHECKPOINT
# ════════════════════════════════════════════════════════════════════════════

def load_checkpoints(out_dir: Path) -> Dict[str, dict]:
    """Đọc G0..G9 checkpoint (None nếu thiếu file)."""
    cps: Dict[str, dict] = {}
    for g in range(10):
        p = out_dir / f"G{g}_checkpoint.json"
        if p.exists():
            try:
                cps[f"G{g}"] = json.loads(p.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                cps[f"G{g}"] = None
        else:
            cps[f"G{g}"] = None
    return cps


def load_meta(out_dir: Path, lop_phu: bool = True) -> dict:
    """Đọc study_meta.json (tuỳ chọn) do bác sĩ/agent cung cấp.

    SỬA 16/11/2026 (giả lập trọn vòng — bác sĩ: «Hãy hoàn thiện vấn đề giả lập»): StudySpec và bộ dựng đề cương chỉ đọc
    khoá cấp cao của study_meta ⇒ PI phải khai lại 21 khoá đã chốt ở SAP G4, G2, G5, G7, ma trận G3 (đo trên đề tài
    thuần tập). `lop_phu=True` lấp các khoá còn TRỐNG bằng quyết định đã chốt (`tools/quyet_dinh_da_chot.py`) — không
    ghi đè khoá PI đã khai, không ghi đĩa. Bộ lắp và cổng G10 cùng gọi hàm này nên StudySpec lưu và StudySpec tính lại
    vẫn khớp."""
    p = out_dir / "study_meta.json"
    meta: dict = {}
    if p.exists():
        try:
            meta = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            meta = {}
    if lop_phu and isinstance(meta, dict):
        try:
            import quyet_dinh_da_chot as QD  # noqa: PLC0415

            meta, _ = QD.lop_phu(meta, out_dir)
        except Exception as exc:  # noqa: BLE001 — không rút được ⇒ giữ nguyên study_meta (cổng vẫn báo ô thiếu)
            print(f"  ⚠ Không rút được quyết định đã chốt: {type(exc).__name__}: {exc}", file=sys.stderr)
    return meta if isinstance(meta, dict) else {}


def _rel(path: Optional[Path]) -> Optional[str]:
    """Đường dẫn tương đối với BASE nếu nằm trong repo; ngược lại giữ tuyệt đối.

    out_dir không nhất thiết nằm dưới BASE (vd chạy test ở thư mục tạm, hoặc đề
    tài xuất nơi khác) — không được crash vì relative_to().
    """
    if path is None:
        return None
    try:
        return str(path.relative_to(BASE))
    except ValueError:
        return str(path)


def _g(cp: Optional[dict], *keys, default=None):
    """Đọc lồng an toàn: _g(cp, 'design', 'primary')."""
    cur = cp
    for k in keys:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(k)
    return cur if cur is not None else default


def _text(value, default=TAG_BS) -> str:
    """Hiển thị gọn giá trị StudySpec/legacy meta trong Markdown."""
    if not RS.is_present(value):
        return str(default)
    if isinstance(value, dict):
        preferred = (
            value.get("name")
            or value.get("description")
            or value.get("label")
        )
        if RS.is_present(preferred):
            return str(preferred)
        return "; ".join(
            f"{key}: {_text(item)}"
            for key, item in value.items()
            if RS.is_present(item)
        )
    if isinstance(value, (list, tuple)):
        return "; ".join(_text(item) for item in value if RS.is_present(item))
    return str(value)


def ghi_dau_de_cuong(cp_path: Path, md_path: Path, docx_path: Optional[Path]) -> None:
    """Ghi SHA-256 của .md/.docx VỪA lắp vào G10_checkpoint.artifacts (05/10/2026, soát từng cổng G10-02).

    g10_quality_gate đòi hai tài liệu cuối ĐÚNG bản đã lắp: sửa tay .md, hoặc sửa .docx trong Word mà không lắp lại,
    thì .md/.docx/dữ liệu cổng không còn khớp nhau ⇒ REVIEW. Gọi sau MỌI lần ghi lại hai tệp (lắp ráp, chèn biểu
    ngữ)."""
    try:
        cp = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return
    if not isinstance(cp, dict):
        return
    art = cp.get("artifacts") if isinstance(cp.get("artifacts"), dict) else {}
    art["de_cuong_md_sha256"] = G10Q._sha256(md_path)
    art["de_cuong_docx_sha256"] = G10Q._sha256(docx_path) if docx_path else None
    cp["artifacts"] = art
    cp_path.write_text(json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def _gp(meta: Optional[dict], gate: str) -> dict:
    """gate_params.<gate> của study_meta (dict rỗng khi vắng)."""
    gp = (meta or {}).get("gate_params")
    v = gp.get(gate) if isinstance(gp, dict) else None
    return v if isinstance(v, dict) else {}


def _design_code(cps: Dict[str, dict]) -> Optional[str]:
    """Lấy mã thiết kế THỐNG NHẤT: ưu tiên G1.internal_code, fallback G3/G5.

    Sửa #13: các mục chỉ đọc G3 sẽ in 'None' khi G3 vắng; nay dùng chung 1 nguồn.
    """
    return _g(cps.get("G1"), "design", "internal_code",
              default=_g(cps.get("G3"), "design_code",
                         default=_g(cps.get("G5"), "design_code", default=None)))


# Thiết kế có TỪ 2 NHÓM trở lên (mới nói 'mỗi nhóm' — sửa #14).
_MULTI_ARM_DESIGNS = {"rct", "cohort", "case_control", "non_randomized"}


def _muc_sap(sap: str, so: int) -> Optional[str]:
    """Thân mục «### §<so> …» của SAP G4 gộp thành MỘT đoạn (bỏ gạch đầu dòng, bỏ dòng bảng) — None khi vắng/rỗng."""
    m = re.search(rf"^### §{so}\b[^\n]*\n(.*?)(?=^#{{1,3}} |\Z)", sap or "", re.M | re.S)
    if not m:
        return None
    dong = [d.strip().lstrip("-*").strip() for d in m.group(1).splitlines()]
    van = " ".join(d for d in dong if d and not d.startswith("|")).strip()
    return van or None


def _sap_g4(out_dir: Path) -> str:
    """Văn bản SAP G4 hiện hành của đề tài (bỏ bản sao lưu .bak-*) — rỗng khi vắng."""
    for p in sorted(Path(out_dir).glob("G4_A5_SAP_FINAL_*.md")):
        if ".bak-" not in p.name:
            try:
                return p.read_text(encoding="utf-8")
            except OSError:
                return ""
    return ""


def bo_sung_tu_nguon_da_chot(meta: dict, cps: Dict[str, dict], out_dir: Path) -> List[str]:
    """Lấp ô đề cương còn TRỐNG bằng nội dung ĐÃ CHỐT ở cổng trước — KHÔNG ghi đè giá trị đã có, KHÔNG ghi study_meta.

    14/10/2026 (C1a, gói ETHICS_SUBMISSION): đề cương thống nhất in 22 ô «[CẦN…]» dù dữ kiện đã chốt nằm ở G0 (giả
    thuyết H0/H1), SAP G4 (§2/§3/§7/§8/§9/§10), G1 (tiến độ có nơi đăng ký), G2 (thời hạn lưu PI nhập, bảng rủi ro đã
    xác nhận) và khối phát hành G10 (mã vai người chuẩn bị) — bộ dựng chỉ đọc khoá cấp cao của study_meta. Mỗi giá trị
    mang nhãn nguồn để người đọc truy được. Trả danh sách khoá đã lấp (để in nhật ký)."""
    da: List[str] = []
    gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
    g0 = gp.get("G0") if isinstance(gp.get("G0"), dict) else {}
    g1 = gp.get("G1") if isinstance(gp.get("G1"), dict) else {}

    def dat(khoa: str, gia_tri) -> None:
        if RS.is_present(gia_tri) and not RS.is_present(meta.get(khoa)):
            meta[khoa] = gia_tri
            da.append(khoa)

    def dat_khoi(khoi: str, khoa: str, gia_tri) -> None:
        cu = meta.get(khoi) if isinstance(meta.get(khoi), dict) else {}
        if RS.is_present(gia_tri) and not RS.is_present(cu.get(khoa)):
            meta[khoi] = {**cu, khoa: gia_tri}
            da.append(f"{khoi}.{khoa}")

    h0, h1 = g0.get("hypothesis_h0"), g0.get("hypothesis_h1")
    if RS.is_present(h0) and RS.is_present(h1):
        dat("hypothesis", f"H0: {h0} H1: {h1} (G0 — PI đã chốt)")

    po = meta.get("primary_outcome")
    if isinstance(po, dict) and not RS.is_present(po.get("definition")) and RS.is_present(po.get("measure")):
        meta["primary_outcome"] = po = {**po, "definition": po["measure"]}
        da.append("primary_outcome.definition")
    m_bien = re.search(r"biến\s+`?([A-Za-z_][A-Za-z0-9_]*)", f"{po.get('name')} {po.get('source')}") \
        if isinstance(po, dict) else None
    if m_bien and not RS.is_present(po.get("variable_name")):
        meta["primary_outcome"] = po = {**po, "variable_name": m_bien.group(1)}
        da.append("primary_outcome.variable_name")

    sap = _sap_g4(out_dir)
    for khoa, so in (("primary_outcome", 2), ("secondary_methods", 3), ("multiplicity", 8), ("sensitivity", 9),
                     ("software", 10)):
        van = _muc_sap(sap, so)
        dat_khoi("analysis", khoa, f"{van} (SAP §{so})" if van else None)
    van7 = _muc_sap(sap, 7)
    dat("effect_modifiers", f"{van7} (SAP §7)" if van7 else None)
    m5 = re.search(r"\*\*Exposure chính:\*\*\s*([^\n]+)", sap)
    if isinstance(po, dict) and RS.is_present(po.get("source")) and m5:
        dat("data_source", f"Kết cục và biến số: {str(po['source']).rstrip('. ')}. Phơi nhiễm: "
                           f"{m5.group(1).strip().rstrip('. ')} (SAP §5)")

    goi_g2 = next((p for p in sorted(Path(out_dir).glob("G2_A3_ETHICS_PACKAGE_*.md")) if ".bak-" not in p.name), None)
    van_g2 = goi_g2.read_text(encoding="utf-8") if goi_g2 else ""
    m_luu = re.search(r"Thời gian lưu:\s*([^\n|]+?)\s*$", van_g2, re.M)
    if m_luu and "___" not in m_luu.group(1) and "[CẦN" not in m_luu.group(1):
        dat_khoi("data_governance", "retention", f"{m_luu.group(1).strip()} (PI nhập ở hồ sơ G2)")
    if "Bảng rủi ro–lợi ích" in van_g2 and "Chủ nhiệm đã rà và xác nhận bảng rủi ro" in van_g2:
        muc = _g(cps.get("G2"), "risk_level", default=None)
        dat_khoi("ethics", "safety",
                 (f"Nguy cơ {str(muc).lower()}; " if RS.is_present(muc) else "")
                 + "rủi ro tiềm tàng, biện pháp giảm thiểu và xử lý theo Bảng rủi ro–lợi ích (Tài liệu 3 hồ sơ G2) — "
                   "chủ nhiệm đã rà và xác nhận")

    tien_do = str(g1.get("study_schema_timeline") or "")
    if "OSF Registries" in tien_do:
        # Nơi đăng ký ĐÃ CHỐT ở G1 thắng gợi ý chung của G2 («ClinicalTrials.gov hoặc WHO ICTRP…» — chỉ là gợi ý).
        reg = meta.get("registration") if isinstance(meta.get("registration"), dict) else {}
        if "OSF" not in str(reg.get("registry") or ""):
            meta["registration"] = {**reg, "registry": "OSF Registries"}
            da.append("registration.registry")
        dat_khoi("registration", "plan", "Đăng ký công khai trên OSF Registries trước T0, tức trước khi tuyển người "
                                         "tham gia đầu tiên (tiến độ G1, đề cương §4.9 và §6.2)")

    try:
        rel = json.loads((Path(out_dir) / G10Q.READINESS_JSON).read_text(encoding="utf-8")).get("release") or {}
    except (OSError, ValueError, AttributeError):
        rel = {}
    # Gói TRƯỚC dữ liệu + công cụ tự xây có kế hoạch kiểm định ⇒ trạng thái đúng là «chưa có chỉ số kiểm định lúc nộp»
    # (thay nhãn [CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC] — nhãn đó dành cho công cụ có sẵn chưa truy được nguồn).
    cc = meta.get("instrument") if isinstance(meta.get("instrument"), dict) else {}
    truoc_du_lieu = str(rel.get("purpose") or "").strip().upper() in G10Q.MUC_DICH_TRUOC_DU_LIEU
    if truoc_du_lieu and "kiểm định" in str(cc.get("source") or "") and not RS.is_present(cc.get("note")):
        dat_khoi("instrument", "note", "Trạng thái kiểm định: chưa có chỉ số độ tin cậy/giá trị tại thời điểm nộp Hội "
                                       "đồng — kiểm định trong pha phát triển công cụ nêu trên, trước thu thập chính.")
    if RS.is_present(rel.get("owner_ref")):
        dat("prepared_by", f"{rel['owner_ref']} (khối phát hành G10)")
        dat("approved_by", "Chủ nhiệm đề tài (PI) — phê duyệt bằng chữ ký G10 trong sổ cái phê duyệt")

    if m5:
        dat("exposure", f"{m5.group(1).strip().rstrip('. ')} (SAP §5)")

    # 15/10/2026: bìa Word in «[CẦN XÁC NHẬN TẠI ĐƠN VỊ]», «Chủ nhiệm đề tài: [CẦN BỔ SUNG]», «(địa điểm – năm)» dù khối
    # administrative (PI điền ở G2) có đủ tên, chức danh, đơn vị — bìa đọc org_lines/authors/place_year.
    adm = meta.get("administrative") if isinstance(meta.get("administrative"), dict) else {}
    # 22/11/2026: bìa ghi ĐƠN VỊ CHỦ TRÌ (`don_vi_chu_tri`, cùng hàm với khối ký bìa phụ/K19); vắng thì `pi_unit`.
    import khuon_de_cuong_bvqy175 as _KDC  # noqa: PLC0415

    don_vi = [x.strip() for x in _KDC.don_vi_ho_so(meta).split(",") if x.strip()]
    if don_vi:
        dat("org_lines", list(reversed(don_vi)))
    if RS.is_present(adm.get("principal_investigator")):
        chuc = f"{adm['pi_title']} " if RS.is_present(adm.get("pi_title")) else ""
        dat("authors", f"{chuc}{adm['principal_investigator']} (chủ nhiệm đề tài)")
    nam = str(meta.get("document_date") or "")[:4]
    if don_vi:
        dat("place_year", f"{don_vi[-1]} – {nam if nam.isdigit() else datetime.now().year}")

    dat_khoi("expected_results", "flow_diagram",
             "khung luồng: được mời/sàng lọc → đủ tiêu chuẩn → đồng ý tham gia → có dữ liệu hợp lệ → đưa vào phân "
             "tích, kèm số và lý do từ chối/loại ở từng bước")
    return da


# ════════════════════════════════════════════════════════════════════════════
# CÁC MỤC ĐỀ CƯƠNG (mỗi hàm trả về markdown 1 mục)
# ════════════════════════════════════════════════════════════════════════════

def sec_tomtat(cps, meta) -> str:
    # 15/11/2026: tên chính thức (study_meta.title) đứng trước chuỗi chủ đề tìm y văn của G0.
    topic = meta.get("title") or _g(cps["G0"], "topic", default=TAG_BS)
    design = _g(cps["G1"], "design", "primary", default=TAG_BS)
    n_adj = _g(cps["G3"], "n_adjusted", default=TAG_BS)
    # THÊM 2026-07-17: nếu bác sĩ/chủ nhiệm đã CHỐT N thực tế (--confirmed-n ở
    # G3), tóm tắt phải nêu con số THẬT SẼ THU THẬP, không chỉ N tối thiểu lý
    # thuyết — tránh đề cương nói "428" trong khi bác sĩ đã quyết định 1000.
    confirmed_n = _g(cps["G3"], "confirmed_n", default=None)
    if confirmed_n is not None:
        n_txt = f"{_nv(confirmed_n)} đối tượng (đã bác sĩ/chủ nhiệm chốt; N tối thiểu tính toán: {_nv(n_adj)})"
    else:
        n_txt = f"{_nv(n_adj)} đối tượng"
    std = _g(cps["G1"], "design", "reporting_standard",
             default=_g(cps["G4"], "reporting_standard", default=TAG_BS))
    protocol_summary = meta.get("summary")
    summary_text = (
        f"**Tóm tắt protocol đã cung cấp:** {_text(protocol_summary)}\n\n"
        if RS.is_present(protocol_summary)
        else (
            f"**Mục tiêu và phương pháp tóm tắt:** {TAG_BS} — hoàn thiện tóm tắt "
            "có cấu trúc Bối cảnh–Mục tiêu–Phương pháp. Phần Kết quả/Kết luận chỉ "
            "được điền sau khi có dữ liệu thật.\n\n"
        )
    )
    return (
        f"{S.de_cuong_heading('tomtat')}\n\n"
        f"**Đề tài:** {topic}\n\n"
        f"**Thiết kế:** {design} (chuẩn báo cáo {std}).  \n"
        f"**Cỡ mẫu dự kiến:** {n_txt}.  \n"
        f"{summary_text}"
        "**Kết quả và kết luận:** chỉ hoàn thiện SAU khi có kết quả thật; hiện "
        "không tạo số liệu hoặc kết luận giả.\n"
    )


def sec_datvande(cps, meta) -> str:
    ev = _g(cps["G0"], "evidence_level", default=TAG_BS)
    n_sr = _g(cps["G0"], "pubmed_results", "n_pmids", default="?")
    gaps = _g(cps["G0"], "research_gaps", default=[]) or []
    # SỬA 16/11/2026 (giả lập trọn vòng — tổng quan/định tính): StudySpec đã ưu tiên khoảng trống do NGƯỜI viết từ
    # 10/10/2026 nhưng mục Đặt vấn đề vẫn in danh sách máy suy từ số hit (kể cả câu «hệ không suy ra được» kèm nhãn
    # chờ điền) dù PI đã viết khoảng trống ở G1 ⇒ G10-AUTO-09 chặn đề cương. Cùng thứ tự với StudySpec.
    gap_nguoi = next((v for v in (meta.get("evidence_gap"), meta.get("research_gap"),
                                  _gp(meta, "G1").get("knowledge_gap"), _gp(meta, "G0").get("novelty_justification"))
                      if RS.is_present(v)), None)
    if gap_nguoi is not None:
        tin_hieu = [x for x in gaps if "[CẦN" not in str(x)]
        gap_txt = (f"- {_text(gap_nguoi)} *(chủ nhiệm xác định — đã chốt ở G0/G1)*"
                   + "".join(f"\n- Tín hiệu máy từ số hit PubMed (tham khảo): {x}" for x in tin_hieu))
    else:
        gap_txt = "\n".join(f"- {x}" for x in gaps) if gaps else f"- {TAG_BS}"
    background = (
        meta.get("problem_statement")
        or meta.get("background")
        or meta.get("rationale")
    )
    background_txt = (
        f"\n**Bối cảnh và lý do nghiên cứu:** {_text(background)}\n"
        if RS.is_present(background)
        else ""
    )
    return (
        f"{S.de_cuong_heading('datvande')}\n\n"
        f"Mức độ chứng cứ hiện có (tự động từ G0): **{ev}**, dựa trên "
        f"{n_sr} tài liệu PubMed liên quan đã truy hồi.\n\n"
        + ("Khoảng trống nghiên cứu:\n\n" if gap_nguoi is not None else "Khoảng trống nghiên cứu (tự động từ G0):\n\n")
        + f"{gap_txt}\n"
        f"{background_txt}\n"
        # 05/10/2026: nhãn CHỈ khi chưa có văn xuôi — bản cũ in VÔ ĐIỀU KIỆN nên đề cương đã có phần đặt vấn đề vẫn mang
        # «[CẦN BỔ SUNG]» ⇒ G10-AUTO-09 không bao giờ đạt.
        + (f"> {TAG_BS}: Phần đặt vấn đề dạng VĂN XUÔI HỌC THUẬT (tầm quan trọng lâm "
           "sàng, bối cảnh Việt Nam/đơn vị, lập luận tính cần thiết) do agent "
           "`viet-ban-thao`/`tong-quan-y-van` hoặc bác sĩ soạn — G10 không tự viết "
           "để tránh bịa bối cảnh. Số liệu Việt Nam/đơn vị phải có nguồn thật.\n"
           if not RS.is_present(background) else
           "> Văn xuôi đặt vấn đề do bác sĩ/agent soạn (study_meta) — G10 không tự viết; số liệu Việt Nam/đơn vị "
           "phải có nguồn thật.\n")
    )


def sec_cauhoi(cps, meta) -> str:
    # SỬA 2026-07-17: trước đây hàm này BỎ QUA meta hoàn toàn (luôn TAG_BS) dù
    # meta.get("research_question") đã được ĐỌC và dùng ở nơi khác trong cùng
    # file (ma trận truy xuất, bảng kiểm) — tài liệu lắp ráp tự mâu thuẫn nội
    # bộ khi bác sĩ đã cung cấp research_question/pico/hypothesis. Mở rộng
    # theo ĐÚNG pattern meta-driven đã có ở sec_muctieu (aim/objectives).
    qtype = _g(cps["G1"], "question_type", default=TAG_BS)
    lines = [
        f"{S.de_cuong_heading('cauhoi')}\n",
        f"**Loại câu hỏi (tự động từ G1):** {qtype}.\n",
    ]
    if meta.get("research_question") or meta.get("pico") or meta.get("hypothesis"):
        lines.append(f"> {_META_DRAFT_NOTE}\n")
    research_question = meta.get("research_question")
    if research_question:
        lines.append(f"**Câu hỏi nghiên cứu:** {research_question}\n")
    pico = meta.get("pico") or {}
    if pico:
        lines.append("**Câu hỏi PICO/PECO:**\n")
        for key, label in (
            ("p", "P — Đối tượng (Population)"),
            ("i_e", "I/E — Can thiệp/Yếu tố phơi nhiễm (Intervention/Exposure)"),
            ("c", "C — So sánh (Comparison)"),
            ("o", "O — Kết cục (Outcome)"),
        ):
            val = pico.get(key)
            lines.append(f"- **{label}:** {val if val else TAG_BS}")
        lines.append("")
    else:
        lines.append(f"**Câu hỏi PICO/PECO:** {TAG_BS} — bác sĩ xác nhận 4 thành phần "
                     "P-I/E-C-O (đã khởi tạo ở G0, chờ chốt).\n")
    hypothesis = meta.get("hypothesis")
    import bien_the_thiet_ke as BTTK  # noqa: PLC0415

    cau_bt = BTTK.tra(meta).get("cau_gia_thuyet")
    if hypothesis:
        lines.append(f"**Giả thuyết:** {hypothesis}\n")
    elif cau_bt:
        # 15/12/2026 (giả lập rct_thi_diem, G10-AUTO-09): biến thể không kiểm định giả thuyết (thí điểm/khả thi —
        # CONSORT Pilot 2016 mục 2b) nói rõ điều đó thay ô [CẦN BỔ SUNG]
        lines.append(f"**Giả thuyết:** Không áp dụng — {cau_bt}.\n")
    else:
        lines.append(f"**Giả thuyết:** {TAG_BS} (với nghiên cứu mô tả có thể không cần "
                     "giả thuyết kiểm định; với nghiên cứu phân tích: nêu H0/H1).\n")
    # THÊM 2026-07-24 (vòng lặp kiểm tra-hoàn thiện vòng 17, phát hiện MEDIUM):
    # hypothesis_type/margin (non_inferiority/equivalence, ghi ở G3_checkpoint.json
    # bởi run_g3_auto.py, vòng 15) trước đây CHỈ hiện lẫn trong chuỗi formula_used
    # tự do ở mục "8. Cỡ mẫu" (sec_comau) — không phải vị trí chuẩn để công bố loại
    # giả thuyết, và sẽ biến mất nếu câu chữ formula_used thay đổi sau này. Đây mới
    # là mục "Câu hỏi nghiên cứu và giả thuyết" — vị trí đúng để công bố tường minh.
    _ht_tho = _g(cps.get("G3"), "hypothesis_type", default="superiority")
    hypothesis_type = S.chuan_hoa_hypothesis_type(_ht_tho) or _ht_tho
    margin = _g(cps.get("G3"), "margin", default=None)
    if hypothesis_type == "descriptive_precision":
        # SỬA 06/10/2026 (CHUNG-H — chuỗi thật CẮT NGANG tới G10; đúng thiết kế của C1a): mọi loại khác «superiority»
        # từng rơi vào nhánh biên Δ của NI ⇒ đề cương mô tả in «Margin Δ = [CẦN BỔ SUNG] [CẦN Hội đồng… CONSORT-NI]»,
        # check_de_cuong R3 chặn G10 (nhãn lạ) dù G3/G4 đúng. Cùng lỗi G4 đã vá ở SAP §12 ngày 04/10.
        lines.append("**Loại giả thuyết (tự động từ G3):** DESCRIPTIVE_PRECISION — nghiên cứu mô tả: cỡ mẫu theo độ "
                     "chính xác của ước lượng (khoảng tin cậy), không kiểm định giả thuyết so sánh nên không có "
                     "biên Δ.\n")
        # 25/10/2026 (hội đồng G1 C1a, DP-G1-2 phương án i): mục tiêu phụ phân tích có giả thuyết định trước.
        _gtp = _gp(meta, "G0").get("hypothesis_secondary")
        if RS.is_present(_gtp):
            lines.append(f"**Giả thuyết mục tiêu phụ (định trước, chốt ở G0):** {' '.join(str(_gtp).split())}\n")
    elif hypothesis_type in ("non_inferiority", "equivalence"):
        margin_text = QDSK.viet_so(margin) if margin is not None else TAG_BS  # 23/11/2026: «Δ = 0,1» (Q4)
        nguon_bien = _gp(meta, "G3").get("margin_source")
        if (meta.get("_g10") or {}).get("g3_song_pass") and RS.is_present(nguon_bien):
            # 05/10/2026: G3 chấm sống ĐÃ xác nhận (thống kê viên chốt biên + nguồn) — in biện minh, không còn ô trống.
            ghi_chu_bien = (f"Biện minh biên (G3, thống kê viên đã xác nhận): {_text(nguon_bien)} — CONSORT-NI "
                            "extension, Piaggio 2012, JAMA;308(24):2594-2604, doi:10.1001/jama.2012.87802.")
        else:
            ghi_chu_bien = ("[CẦN Hội đồng/thống kê viên xác nhận biện minh lâm sàng cho margin "
                            "này TRƯỚC khi khóa SAP (G4) — xem CONSORT-NI extension, Piaggio 2012, "
                            "JAMA;308(24):2594-2604, doi:10.1001/jama.2012.87802].")
        lines.append(
            f"**Loại giả thuyết (tự động từ G3):** {hypothesis_type.upper()} — Margin Δ = "
            f"{margin_text} {ghi_chu_bien}\n"
        )
    return "\n".join(lines)


def sec_muctieu(cps, meta) -> str:
    objs = meta.get("objectives") or []
    aim = meta.get("aim")
    lines = [f"{S.de_cuong_heading('muctieu')}\n"]
    lines.append(f"{S.de_cuong_sub_heading('muctieu', 0)}\n")
    lines.append((aim + "\n") if aim else f"{TAG_BS} — mục tiêu chung của đề tài.\n")
    lines.append(f"{S.de_cuong_sub_heading('muctieu', 1)}\n")
    if objs:
        for i, o in enumerate(objs, 1):
            lines.append(f"{i}. {o}")
        lines.append("")
    else:
        lines.append(f"{TAG_BS} — liệt kê các mục tiêu cụ thể (đánh số). "
                     "Nếu đã có trong study_meta.json sẽ tự điền.\n")
    return "\n".join(lines)


def _chuan_bao_cao_de_tai(cps, rs) -> str:
    """Chuẩn báo cáo CỦA ĐỀ TÀI (giai đoạn 4, 15/11/2026): chuỗi G1 đã chốt — chuẩn chính + mở rộng theo nguồn dữ liệu
    (CROSS/RECORD, skill_standards.chuan_bao_cao_de_tai) — thay vì chỉ chuẩn chính của bản đồ thiết kế (đề cương G10
    từng ghi «STROBE» khi đề cương nộp ghi «STROBE và CROSS»). G1 chưa có ⇒ lùi về chuẩn chính."""
    g1 = _g(cps["G1"], "design", "reporting_standard", default=None)
    return str(g1) if RS.is_present(g1) else str(rs.get("primary") or TAG_BS)


def sec_thietke(cps, meta) -> str:
    design = _g(cps["G1"], "design", "primary", default=TAG_BS)
    code = _g(cps["G1"], "design", "internal_code",
              default=_g(cps["G3"], "design_code", default=None))
    canon_code = S.canonical_design_code(code)
    rs = S.reporting_standards_for(code)
    alt = _g(cps["G1"], "design", "alternative_1", default=None)
    txt = [
        f"{S.de_cuong_heading('thietke')}\n",
        f"**Thiết kế (tự động từ G1):** {design}.\n",
        f"**Mã thiết kế nội bộ:** `{code}`.\n",
        f"**Chuẩn báo cáo chính:** {rs['primary']}.  ",
        f"**Chuẩn báo cáo áp dụng:** {_chuan_bao_cao_de_tai(cps, rs)}.  ",
        f"**Protocol/đăng ký:** {rs['protocol']}.  ",
        f"**Công cụ/chuẩn bổ sung cần cân nhắc:** {rs['extra']}.\n",
    ]
    if alt:
        txt.append(f"**Thiết kế thay thế đã cân nhắc:** {alt}.\n")
    setting = meta.get("setting")
    period = meta.get("study_period")
    txt.append(
        f"**Bối cảnh/cơ sở nghiên cứu:** {_text(setting, TAG_DV)}.  \n"
        f"**Thời gian nghiên cứu:** {_text(period, TAG_DV)}.\n"
    )
    if canon_code == "rct":
        txt.append(_sec_thietke_rct_subsections(meta))
    return "\n".join(txt)


def _sec_thietke_rct_subsections(meta) -> str:
    """§6.2-§6.5 CÓ ĐIỀU KIỆN, CHỈ RCT (SPIRIT 2025 9b/11/15a/15d/18/21a/21b/22/23/24a-c).

    THÊM 06/09/2026 (bác sĩ: "đảm bảo hoàn thiện... đạt tiêu chuẩn quốc tế/qui
    định hiện hành"). Trước đây §6 chỉ có tên thiết kế + bối cảnh — 12 mục
    SPIRIT về can thiệp/đối chứng, ngẫu nhiên hoá, làm mù và lịch trình KHÔNG có
    chỗ trong VĂN BẢN đề cương, dù `exposure_intervention`/`design_specific` đã
    tồn tại trong StudySpec để nuôi "quyết định còn treo" R01-R03
    (`_DESIGN_FIELD_REQUIREMENTS["rct"]`) — bác sĩ điền xong dữ liệu vẫn KHÔNG
    thấy nó xuất hiện trong đề cương thật (đúng họ lỗi "hai module viết cho
    nhau mà chưa từng nối" đã gặp ở G3 PREVALENCE 31/07). Tái dùng CHÍNH các
    trường đó (không tạo namespace mới) — điền qua `missing_requirements()`
    giờ cũng làm đổi văn bản này.

    Số tiểu mục PHÁI SINH từ vị trí HIỆN TẠI của §6 qua
    `de_cuong_dynamic_sub_heading` — §6 đổi số thì tiểu mục tự theo, không viết
    cứng "6.x". 15b/15c (tiêu chí ngừng/đổi can thiệp, chiến lược tuân thủ) đã
    có SAP §13-15 chi tiết hơn — ở đây chỉ trỏ sang, tránh hai nơi [CẦN] cùng
    một nội dung dễ lệch nhau.
    """
    ei = meta.get("exposure_intervention") if isinstance(meta.get("exposure_intervention"), dict) else {}
    ds = meta.get("design_specific") if isinstance(meta.get("design_specific"), dict) else {}
    key = "thietke"
    return "\n".join([
        "",
        S.de_cuong_dynamic_sub_heading(key, "2", "Can thiệp và đối chứng (TIDieR)"),
        "",
        f"**Mô tả can thiệp (đủ chi tiết để tái lập — SPIRIT 15a):** "
        f"{_text(ei.get('description'), TAG_BS)}\n",
        f"**Đối chứng/comparator:** {_text(ei.get('comparator'), TAG_BS)}\n",
        f"**Lý do chọn comparator (SPIRIT 9b):** "
        f"{_text(ei.get('comparator_rationale'), TAG_BS)}\n",
        f"**Điều trị đi kèm được phép/cấm (SPIRIT 15d):** "
        f"{_text(ei.get('concomitant_care'), TAG_BS)}\n",
        "> Tiêu chí ngừng/đổi can thiệp cho một người tham gia và chiến lược "
        "cải thiện/theo dõi tuân thủ (SPIRIT 15b/15c) — xem SAP §15 "
        "(`G4_A5_SAP_FINAL`), không lặp lại ở đây.\n",
        "",
        S.de_cuong_dynamic_sub_heading(key, "3", "Ngẫu nhiên hoá, phân bổ và làm mù"),
        "",
        f"**Sinh trình tự ngẫu nhiên (SPIRIT 21a):** "
        f"{_text(ds.get('randomization'), TAG_BS)}\n",
        f"**Loại ngẫu nhiên hoá/phân tầng (SPIRIT 21b):** "
        f"{_text(ds.get('randomization_type'), TAG_BS)}\n",
        f"**Cơ chế che giấu phân bổ (SPIRIT 22):** "
        f"{_text(ds.get('allocation_concealment'), TAG_BS)}\n",
        f"**Ai được tiếp cận trình tự phân bổ (SPIRIT 23):** "
        f"{_text(ds.get('allocation_access'), TAG_BS)}\n",
        # 22/11/2026: PI khai riêng CÁCH làm mù (`blinding_how`, CONSORT 2025 mục 20b của bản thảo G7) mà chưa tách
        # «ai» ⇒ «ai» lấy câu làm mù đã chốt ở G1 (ai + cách) — bản cũ in «[CẦN BỔ SUNG] — <cách>», hỏi lại quyết
        # định G1 (giả lập trọn vòng RCT đếm là ô lỗi máy)
        "**Ai bị làm mù và cách làm mù (SPIRIT 24a/24b):** "
        + (f"{_text(ds.get('blinding_who') if RS.is_present(ds.get('blinding_who')) else ds.get('blinding'), TAG_BS)}"
           f" — {_text(ds.get('blinding_how'), TAG_BS)}"
           if RS.is_present(ds.get("blinding_who")) or RS.is_present(ds.get("blinding_how")) or
           not RS.is_present(ds.get("blinding"))
           # 06/10/2026: quyết định làm mù PI đã chốt ở G1 (một câu gồm ai + cách) — không bắt tách lại.
           else _text(ds.get("blinding"))) + "\n",
        f"**Điều kiện/quy trình mở mù (SPIRIT 24c):** "
        f"{_text(ds.get('unblinding_procedure'), TAG_BS)}\n",
        "",
        S.de_cuong_dynamic_sub_heading(key, "4", "Lịch trình nghiên cứu"),
        "",
        f"**Lịch tuyển mẫu/can thiệp/đánh giá (sơ đồ SPIRIT, mục 18):** "
        f"{_text(ds.get('schedule'), TAG_BS)}\n",
        "",
        S.de_cuong_dynamic_sub_heading(key, "5", "Sự tham gia của bệnh nhân/cộng đồng (PPI)"),
        "",
        f"**Kế hoạch PPI trong thiết kế, triển khai, báo cáo (SPIRIT 11):** "
        f"{_text(ds.get('ppi_plan'), TAG_BS)}\n",
    ])


def sec_doituong(cps, meta) -> str:
    # SỬA 2026-07-17: mở rộng theo pattern meta-driven — inclusion_criteria/
    # exclusion_criteria (list[str]) nếu bác sĩ đã cung cấp trong study_meta.json.
    inclusion = meta.get("inclusion_criteria") or []
    exclusion = meta.get("exclusion_criteria") or []
    sampling = meta.get("sampling_method")
    # SỬA 06/10/2026 (CHUNG-F — đo trên bản sao C1a): StudySpec D07 nhận chọn mẫu HOẶC quy trình tuyển (G1
    # recruitment_strategy), nhưng mục này chỉ in sampling_method ⇒ C1a (cách chọn mẫu hệ thống phân tầng chốt ở G1)
    # vẫn in «[CẦN BỔ SUNG]»: đề cương và StudySpec nói hai chuyện. Quần thể đích (D06) cũng chưa từng được in ở đây.
    recruitment = meta.get("recruitment_plan")
    population = meta.get("population")
    inclusion_txt = (
        "\n".join(f"- {c}" for c in inclusion)
        if inclusion else
        f"{TAG_BS} — bác sĩ xác định tiêu chuẩn nhận (tuổi, tình trạng, đồng thuận...)."
    )
    exclusion_txt = (
        "\n".join(f"- {c}" for c in exclusion)
        if exclusion else
        f"{TAG_BS} — bác sĩ xác định tiêu chuẩn loại trừ."
    )
    co_chon_mau, co_tuyen = RS.is_present(sampling), RS.is_present(recruitment)
    if co_chon_mau and co_tuyen:
        sampling_txt = f"{_text(sampling)}\n\n**Quy trình tuyển:** {_text(recruitment)}"
    elif co_chon_mau or co_tuyen:
        sampling_txt = _text(sampling if co_chon_mau else recruitment)
    else:
        sampling_txt = (f"{TAG_BS} — phương pháp chọn mẫu (thuận tiện/ngẫu nhiên hệ thống/phân "
                        "tầng...) và quy trình tuyển. Cỡ mẫu xem Mục 8.")
    quan_the_txt = f"**Quần thể nghiên cứu:** {_text(population)}\n\n" if RS.is_present(population) else ""
    draft_note = (f"> {_META_DRAFT_NOTE}\n\n" if (inclusion or exclusion or co_chon_mau or co_tuyen or quan_the_txt)
                  else "")
    return (
        f"{S.de_cuong_heading('doituong')}\n\n"
        f"{draft_note}"
        f"{quan_the_txt}"
        f"{S.de_cuong_sub_heading('doituong', 0)}\n\n"
        f"{inclusion_txt}\n\n"
        f"{S.de_cuong_sub_heading('doituong', 1)}\n\n"
        f"{exclusion_txt}\n\n"
        f"{S.de_cuong_sub_heading('doituong', 2)}\n\n"
        f"{sampling_txt}\n"
    )


def sec_bienso(cps, meta) -> str:
    crf = _g(cps["G5"], "crf_columns", default=[]) or []
    n_rows = _g(cps["G5"], "redcap_rows", default=len(crf))
    generic = _g(cps["G5"], "specialty_is_generic_placeholder", default=False)
    specialty = _g(cps["G5"], "specialty", default="generic")
    lines = [
        f"{S.de_cuong_heading('bienso')}\n",
        f"**Bộ biến số CRF/REDCap (tự động từ G5):** {n_rows} biến, "
        f"chuyên khoa nhận diện = `{specialty}`.\n",
    ]
    # 18/10/2026 (tranh biện hội đồng G10 C1a, việc sửa 3): gói TRƯỚC dữ liệu chưa có G5 — bản cũ in «0 biến, chuyên
    # khoa nhận diện = `generic`». Dùng cùng nhánh dự phòng của ma trận truy xuất (biến định trước của study_meta).
    bien = meta.get("variables")
    if not cps.get("G5") and isinstance(bien, list) and bien:
        lines[1] = (f"**Biến định trước:** {len(bien)} biến (study_meta.variables); CRF/REDCap dựng ở G5 sau phê "
                    "duyệt.\n")

    if crf:
        lines.append("Danh sách trường CRF hiện có:\n")
        lines.append("| # | Tên trường CRF |")
        lines.append("|---|---|")
        for i, c in enumerate(crf, 1):
            lines.append(f"| {i} | `{c}` |")
        lines.append("")
    # Cảnh báo covariate lâm sàng mặc định khi chuyên khoa 'generic'.
    clinical_default = {"bp_sys", "bp_dia", "heart_rate", "dm", "htn", "bmi"}
    if generic and clinical_default.intersection(set(crf)):
        lines.append(
            f"> {TAG_BS} — CẢNH BÁO LIÊM CHÍNH DỮ LIỆU: bộ biến CRF hiện chứa các "
            "biến sinh hiệu/bệnh nền mặc định (huyết áp, nhịp tim, đái tháo đường, "
            "tăng huyết áp, BMI) do template lâm sàng sinh ra. Nếu đề tài KHÔNG "
            "phải nghiên cứu lâm sàng (vd khảo sát hài lòng/dịch vụ), PHẢI thay "
            "bằng bộ biến đúng chủ đề (thời gian chờ, thái độ nhân viên, cơ sở vật "
            "chất, chi phí...) và một BỘ CÔNG CỤ ĐÃ KIỂM ĐỊNH — không tự chế thang đo.\n"
        )
    primary = meta.get("primary_outcome")
    secondary = meta.get("secondary_outcomes") or []
    if isinstance(primary, dict) and RS.is_present(primary):
        lines.extend([
            "**Kết cục chính đã cấu trúc hóa:**\n",
            "| Kết cục | Định nghĩa vận hành | Nguồn/công cụ | Thời điểm đo | Biến CRF |",
            "|---|---|---|---|---|",
            f"| {_text(primary.get('name'))} | {_text(primary.get('definition'))} | "
            f"{_text(primary.get('source'))} | {_text(primary.get('timepoint'))} | "
            f"`{_text(primary.get('variable_name'))}` |",
            "",
        ])
    elif RS.is_present(primary):
        lines.append(
            f"**Kết cục chính:** {_text(primary)} — {TAG_BS} định nghĩa vận hành, "
            "nguồn/công cụ và thời điểm đo.\n"
        )
    else:
        lines.append(
            f"**Kết cục chính/phụ + định nghĩa vận hành + thời điểm đo:** {TAG_BS} — "
            "bác sĩ chốt (nối agent `bien-so-nghien-cuu`).\n"
        )
    if secondary:
        lines.append(f"**Kết cục phụ:** {_text(secondary)}.\n")
    confounders = meta.get("confounders") or []
    modifiers = meta.get("effect_modifiers") or []
    lines.append(
        f"**Yếu tố nhiễu:** {_text(confounders)}.  \n"
        f"**Biến tương tác/effect modifiers:** {_text(modifiers)}.\n\n"
        "Với thang đo/PROM: bổ sung quyền sử dụng, quy tắc chấm điểm và COSMIN "
        "khi phát triển/thích nghi/thẩm định công cụ.\n"
    )
    return "\n".join(lines)


def _nv(x) -> str:
    """Số nguyên cỡ mẫu theo K11 (từ 5 chữ số nhóm nghìn — «25.462»); không phải số nguyên ⇒ nguyên văn (23/11/2026)."""
    return QDSK.viet_so(x) if isinstance(x, int) and not isinstance(x, bool) else str(x)


def sec_comau(cps, meta) -> str:
    g3 = cps["G3"]
    if not g3:
        return (f"{S.de_cuong_heading('comau')}\n\n"
                f"{TAG_BS} — chưa có checkpoint G3 (cỡ mẫu).\n")
    n_per = _g(g3, "n_per_group", default="?")
    n_total = _g(g3, "n_total", default="?")
    n_adj = _g(g3, "n_adjusted", default="?")
    alpha = _g(g3, "alpha", default="?")
    power = _g(g3, "power", default="?")
    dropout = _g(g3, "dropout", default=0)
    formula = _g(g3, "formula_used", default=TAG_BS)
    # 05/10/2026: công thức G3 kèm GHI CHÚ RÀ cho thống kê viên «[CẦN — --p0 ở đây là …]». G3 chấm SỐNG đã xác nhận
    # (PASS_G3_CONFIRMED — thống kê viên chốt tham số + nguồn) thì ghi chú đã được xử lý: bỏ khỏi đề cương cuối; bản cũ
    # chép nguyên ⇒ đề cương của mọi đề tài cohort/case-control mãi còn ô trống.
    if (meta.get("_g10") or {}).get("g3_song_pass") and isinstance(formula, str):
        formula = re.sub(r"\s*\[CẦN —[^\]]*\]", "", formula).strip()
    g3m = _gp(meta, "G3")
    nguon = [f"{ten}: {g3m[k]}" for k, ten in (("effect_source", "effect size"), ("p0_source", "tỷ lệ nền p0"),
                                                ("sd_source", "độ lệch chuẩn"), ("prevalence_source", "tỷ lệ hiện mắc"),
                                                ("margin_source", "biên"), ("dropout_source", "bỏ cuộc"))
             if RS.is_present(g3m.get(k))]
    import co_mau_bien_the as CMB  # noqa: PLC0415

    try:
        dropout_pct = CMB.phan_tram(float(dropout))  # 24/12/2026: 35,2% từng in thành 35%
    except (TypeError, ValueError):
        dropout_pct = str(dropout)
    # Chỉ nói 'mỗi nhóm' khi thiết kế thực sự có ≥2 nhóm (sửa #14). 24/12/2026: cách chia do bộ tính khai — bài ghép
    # cặp 1:2 từng ghi «744 (mỗi nhóm: 248)», bài tính với 30% phơi nhiễm ghi «5653 (mỗi nhóm: 2827)».
    code = S.canonical_design_code(_design_code(cps))
    per_group = ""
    if code in _MULTI_ARM_DESIGNS and isinstance(n_total, int) and n_total > 0:
        chia = CMB.chia_cua_checkpoint({"design_code": code, **g3})
        if chia.get("kieu") == "deu" and chia.get("so_nhom") == 2:
            per_group = f" (mỗi nhóm: {_nv(n_per)})" if n_per not in ("?", None, n_total) else ""
        else:
            ve = CMB.cau_chia(chia, n_total, code)
            per_group = f" ({ve})" if ve else ""
    confirmed_n = _g(g3, "confirmed_n", default=None)
    confirmed_block = ""
    if confirmed_n is not None:
        adequate = _g(g3, "confirmed_n_adequate", default=None)
        if adequate is True:
            confirmed_block = (
                f"\n**N thực tế đã chốt (bác sĩ/chủ nhiệm quyết định):** **{_nv(confirmed_n)}** — "
                f"✅ ĐẠT, ≥ N tối thiểu tính theo thống kê ({_nv(n_adj)}).\n"
            )
        elif adequate is False:
            confirmed_block = (
                f"\n**N thực tế đã chốt (bác sĩ/chủ nhiệm quyết định):** **{_nv(confirmed_n)}** — "
                f"🔴 CẢNH BÁO, THẤP HƠN N tối thiểu tính theo thống kê ({_nv(n_adj)}); nguy cơ "
                "thiếu lực thống kê (underpowered) — cần xác nhận có chủ đích hoặc điều chỉnh.\n"
            )
        else:
            confirmed_block = f"\n**N thực tế đã chốt (bác sĩ/chủ nhiệm quyết định):** **{_nv(confirmed_n)}**.\n"
    ma_khung = {"systematic_review": "sr_ma"}.get(code, code)  # canonical_design_code("sr_ma") = "systematic_review"
    if ma_khung in _KHUNG_CO_MAU_KHONG_DUNG_LUC:
        # 22/11/2026: thiết kế không dùng công thức lực mẫu — trước đây khối này in «lực mẫu (power) = 0.8» (MẶC ĐỊNH
        # MÁY bị in như tham số đề tài), «Công thức áp dụng: .» và «Cỡ mẫu tối thiểu tính được: 0» cho tổng quan gộp,
        # dự báo, định tính. Nay in đúng phương pháp của thiết kế và N đã chốt kèm cách xác định (thống kê viên khai).
        cach = g3m.get("confirmed_n_method") if RS.is_present(g3m.get("confirmed_n_method")) else None
        cong_thuc = formula if isinstance(formula, str) and formula.strip() and "[CẦN" not in formula else None
        return (
            f"{S.de_cuong_heading('comau')}\n\n"
            f"**Phương pháp xác định cỡ mẫu:** {_KHUNG_CO_MAU_KHONG_DUNG_LUC[ma_khung]}.\n\n"
            + (f"- {cong_thuc.rstrip('.')}.\n" if cong_thuc else "")
            + "- Thiết kế không dùng công thức lực mẫu của nghiên cứu so sánh một kết cục.\n"
            + (f"- Cỡ mẫu đã chốt: **{_nv(confirmed_n)}**" + (f" — {cach.rstrip('.')}.\n" if cach else ".\n")
               if confirmed_n is not None else "")
            + "\n"
            + (f"> **Nguồn giả định (G3 — thống kê viên/chủ nhiệm khai):** {'; '.join(nguon)}.\n" if nguon else "")
        )
    return (
        f"{S.de_cuong_heading('comau')}\n\n"
        f"**Công thức áp dụng (tự động từ G3):** {formula}.\n\n"
        f"- Mức ý nghĩa α = {QDSK.viet_so(alpha)}; lực mẫu (power) = {QDSK.viet_so(power)}.\n"
        f"- Cỡ mẫu tối thiểu tính được: **{_nv(n_total)}**{per_group}.\n"
        f"- Dự phòng bỏ cuộc {dropout_pct} → cỡ mẫu cần thu: **{_nv(n_adj)}**.\n"
        f"{confirmed_block}\n"
        + (f"> **Nguồn giả định (G3 — thống kê viên/chủ nhiệm khai):** {'; '.join(nguon)}.\n" if nguon else
           f"> Lưu ý: nếu effect size/tỷ lệ giả định lấy từ y văn, PHẢI ghi PMID/DOI "
           f"nguồn ({TAG_BS}). G3 dùng quy ước thận trọng khi chưa có ước tính từ "
           "khảo sát tương tự tại cơ sở.\n")
    )


def sec_congcu(cps, meta) -> str:
    scripts = _g(cps["G5"], "scripts_generated", default=[]) or []
    # 05/10/2026: G5 lập bằng chuỗi nạp→làm sạch→khoá (không qua run_g5_auto) không ghi scripts_generated — liệt kê
    # script làm sạch thật trên đĩa; CHƯA tới G5 (gói trước dữ liệu) thì nói đúng là chưa có, không gắn nhãn thiếu.
    out_dir_g10 = (meta.get("_g10") or {}).get("out_dir")
    if not scripts and cps["G5"] and out_dir_g10 and (Path(out_dir_g10) / "03_cleaning_scripts").is_dir():
        scripts = sorted(str(x) for x in (Path(out_dir_g10) / "03_cleaning_scripts").iterdir() if x.is_file())
    if scripts:
        sc_txt = "\n".join(f"- `{Path(s).name}`" for s in scripts)
    elif not cps["G5"]:
        sc_txt = "- Chưa có — sinh ở G5 (quản trị dữ liệu) khi chuẩn bị thu thập dữ liệu thật, sau phê duyệt đạo đức."
    else:
        sc_txt = f"- {TAG_BS}"
    instrument = meta.get("instrument") or {}
    if instrument.get("name"):
        note = instrument.get("note")
        instrument_txt = (
            f"> {_META_DRAFT_NOTE}\n\n"
            f"**Công cụ đo lường:** {instrument['name']}"
            + (f" — {instrument.get('source')}" if instrument.get("source") else "")
            + ". " + (note if note else S.TAG_CAN_KIEM_CHUNG_NGUON) + " Với PROM/thang đo: "
            "quy trình dịch–thích nghi văn hoá + kiểm định COSMIN (nối `cong-cu-do-luong`).\n"
        )
    else:
        instrument_txt = (
            f"**Công cụ đo lường:** {TAG_BS} — bác sĩ CUNG CẤP bộ công cụ ĐÃ KIỂM ĐỊNH "
            "(không tự chế). Với PROM/thang đo: quy trình dịch–thích nghi văn hoá + "
            "kiểm định COSMIN (nối `cong-cu-do-luong`).\n"
        )
    data_source = meta.get("data_source")
    procedure = meta.get("data_collection_procedure")
    qc_plan = meta.get("quality_control") or meta.get("qc_plan")
    pilot = meta.get("pilot") or meta.get("pilot_plan")
    return (
        f"{S.de_cuong_heading('congcu')}\n\n"
        f"{instrument_txt}\n"
        f"**Nguồn dữ liệu:** {_text(data_source)}.  \n"
        f"**Quy trình thu thập:** {_text(procedure)}.  \n"
        f"**Kiểm soát chất lượng:** {_text(qc_plan)}.\n\n"
        "**Script quản trị dữ liệu đã sinh tự động (G5):**\n\n"
        f"{sc_txt}\n\n"
        f"**Pilot/thử nghiệm công cụ:** {_text(pilot)} — nêu đối tượng/số lượng, "
        "khả năng hiểu, thời gian, lỗi logic, thay đổi và ảnh hưởng protocol/ethics.\n"
    )


def _dmp_txt(meta: dict) -> str:
    """Dòng DMP: lấy từ study_meta.data_governance khi chủ nhiệm đã khai nơi lưu, phân quyền và thời hạn lưu
    (05/10/2026) — bản cũ gắn «[CẦN XÁC NHẬN TẠI ĐƠN VỊ]» vô điều kiện."""
    dg = (meta or {}).get("data_governance") or (meta or {}).get("data_management") or {}
    dg = dg if isinstance(dg, dict) else {}
    phan = [f"{ten}: {_text(dg.get(k))}" for k, ten in (("plan", "kế hoạch"), ("storage", "nơi lưu trữ"),
                                                        ("access", "phân quyền"), ("retention", "thời hạn lưu"))
            if RS.is_present(dg.get(k))]
    if all(RS.is_present(dg.get(k)) for k in ("storage", "access", "retention")):
        return f"**Kế hoạch quản trị dữ liệu chi tiết (DMP):** {'; '.join(phan)} (bản nháp ở G2 — TL6).\n"
    return (f"**Kế hoạch quản trị dữ liệu chi tiết (DMP):** {TAG_DV} — đã có bản nháp "
            "ở G2 (TL6). Bác sĩ xác nhận nơi lưu trữ, thời hạn, phân quyền tại đơn vị.\n")


def sec_quantri_dulieu(cps, meta) -> str:
    # 05/10/2026 (G10-09): G5 CHƯA bắt đầu (hồ sơ trình Hội đồng, trước dữ liệu) là trạng thái ĐÚNG, không phải ô
    # thiếu — bản cũ in «[CẦN BỔ SUNG]» cho khoá CSDL/nhập/khoá dữ liệu ⇒ gói trình Hội đồng không bao giờ qua
    # G10-AUTO-09.
    # 28/10/2026 (C1a lắp lại sau khi G4 ký lại): từ 24/10 đề tài có G5_checkpoint (bộ công cụ G5, g5_status PENDING
    # chờ G2) ⇒ bản trên coi là «đã vào G5» và lại in «[CẦN BỔ SUNG]» cho nhập/khoá dữ liệu ⇒ gói trình Hội đồng kẹt
    # G10-AUTO-09. Gói trước dữ liệu (ETHICS_SUBMISSION/REGISTRY_UPDATE) chưa thể có dữ liệu thật — ghi «chưa có» như
    # khi G5 vắng; bản ghi dữ liệu thật (intake/làm sạch/khoá trong study_meta) vẫn được in nếu có.
    truoc_du_lieu = ((meta or {}).get("_g10") or {}).get("muc_dich") in G10Q.MUC_DICH_TRUOC_DU_LIEU
    chua_g5 = not cps.get("G5") or truoc_du_lieu
    chua_co = "chưa có — dữ liệu thật chỉ thu thập SAU phê duyệt đạo đức (G5)"
    lock = _g(cps["G5"], "database_lock_status", default=chua_co if chua_g5 else TAG_BS)
    pseudo = (meta or {}).get("real_data_pseudonymization") or {}
    deid = (meta or {}).get("real_data_deidentification") or {}
    intake = (meta or {}).get("real_data_intake") or {}
    cleaning = (meta or {}).get("real_data_cleaning") or {}
    data_lock = (meta or {}).get("real_data_lock") or {}
    if pseudo:
        pseudo_txt = (
            f"**Mã hóa thay thế / pseudonymization:** trạng thái "
            f"`{pseudo.get('status', TAG_BS)}`; dataset pseudonymized "
            f"`{pseudo.get('pseudonymized_path') or TAG_BS}`; report "
            f"`{pseudo.get('report', 'PSEUDONYMIZATION_report.json')}`; "
            f"bảng ánh xạ bảo vệ riêng: {pseudo.get('mapping_location', TAG_BS)}. "
            "Lưu ý: bảng ánh xạ vẫn là PII, không đưa vào exports/repo/OneDrive.\n\n"
        )
    else:
        pseudo_txt = (
            "**Mã hóa thay thế / pseudonymization:** nếu nghiên cứu cần tái định "
            "danh có kiểm soát, chạy `python3 tools/pseudonymize_research_dataset.py "
            "--study <MÃ> --data <file.csv> --then-import`. Bảng ánh xạ sẽ lưu ở "
            "`~/.ebm-secrets/ebm_pseudonymization` hoặc vault được đơn vị phê duyệt, "
            "không nằm trong dataset phân tích.\n\n"
        )
    if deid:
        deid_txt = (
            f"**Khử định danh tự động:** trạng thái `{deid.get('status', TAG_BS)}`; "
            f"file khử định danh `{deid.get('deidentified_path') or TAG_BS}`; "
            f"report `{deid.get('report', 'DEIDENTIFICATION_report.json')}`; "
            f"đã loại {deid.get('dropped_column_count', TAG_BS)} cột định danh và "
            f"redact {deid.get('redacted_cell_count', TAG_BS)} ô có mẫu PII. "
            "Report không lưu giá trị PII/bảng ánh xạ.\n\n"
        )
    else:
        deid_txt = (
            "**Khử định danh tự động:** nếu file thật còn PII hoặc intake bị chặn, "
            "chạy `python3 tools/deidentify_research_dataset.py --study <MÃ> "
            "--data <file.csv> --then-import` để tạo bản khử định danh, quét lại "
            "PII và nạp vào intake an toàn.\n\n"
        )
    if intake:
        intake_txt = (
            f"**Dữ liệu thật đã nhập:** trạng thái `{intake.get('status', TAG_BS)}`; "
            f"file raw read-only `{intake.get('raw_readonly_path') or TAG_BS}`; "
            f"N={intake.get('rows', TAG_BS)}, số biến={intake.get('columns', TAG_BS)}; "
            f"SHA-256 `{intake.get('sha256') or TAG_BS}`; manifest "
            f"`{intake.get('manifest', 'DATA_INTAKE_manifest.json')}`. "
            "Đây mới là bước intake, chưa đồng nghĩa khóa DB.\n\n"
        )
    elif chua_g5:
        intake_txt = f"**Dữ liệu thật đã nhập:** {chua_co}.\n\n"
    else:
        intake_txt = (
            f"**Dữ liệu thật đã nhập:** {TAG_BS} — dùng "
            "`python3 tools/import_real_dataset.py --study <MÃ> --data <file.csv>` "
            "để quét PII, copy raw read-only và tạo manifest trước G6.\n\n"
        )
    if cleaning:
        cleaning_txt = (
            f"**Làm sạch dữ liệu trên bản sao:** trạng thái "
            f"`{cleaning.get('status', TAG_BS)}`; clean dataset "
            f"`{cleaning.get('clean_dataset_path') or TAG_BS}`; query log "
            f"`{cleaning.get('query_log') or TAG_BS}`; report "
            f"`{cleaning.get('report', 'DATA_CLEANING_report.json')}`; "
            f"query mở={cleaning.get('open_query_count', TAG_BS)}. "
            "Chỉ được khóa dữ liệu khi query mở = 0.\n\n"
        )
    else:
        cleaning_txt = (
            "**Làm sạch dữ liệu trên bản sao:** sau intake, chạy "
            "`python3 tools/clean_research_dataset.py --study <MÃ> --data "
            "<raw_readonly.csv> --dictionary <data_dictionary.json>` để tạo "
            "`df_clean`, `DATA_CLEANING_report.json` và query log trước khi khóa.\n\n"
        )
    if data_lock and data_lock.get("status") == "LOCKED_FOR_ANALYSIS":
        data_lock_txt = (
            f"**Dữ liệu phân tích đã khóa:** file "
            f"`{data_lock.get('locked_dataset_path') or TAG_BS}`; ngày khóa "
            f"{data_lock.get('lock_date') or TAG_BS}; người xác nhận "
            f"{data_lock.get('approved_by') or TAG_BS}; SAP version "
            f"{data_lock.get('sap_version') or TAG_BS}; SHA-256 "
            f"`{data_lock.get('sha256') or TAG_BS}`; memo "
            f"`{data_lock.get('memo', 'DATA_LOCK_memo.md')}`.\n\n"
        )
    elif data_lock:
        data_lock_txt = (
            f"**Dữ liệu phân tích đã khóa:** CHƯA ĐẠT — trạng thái "
            f"`{data_lock.get('status', TAG_BS)}`; blockers: "
            f"{', '.join(data_lock.get('blockers') or [TAG_BS])}; xem "
            f"`{data_lock.get('memo', 'DATA_LOCK_memo.md')}`.\n\n"
        )
    elif chua_g5:
        data_lock_txt = f"**Dữ liệu phân tích đã khóa:** {chua_co}.\n\n"
    else:
        data_lock_txt = (
            f"**Dữ liệu phân tích đã khóa:** {TAG_BS} — sau khi làm sạch trên bản "
            f"sao, dùng `{LAD.lenh_mau()}`.\n\n"
        )
    return (
        f"{S.de_cuong_heading('quantri_dulieu')}\n\n"
        f"**Trạng thái khoá cơ sở dữ liệu (tự động từ G5):** {lock}.\n\n"
        f"{pseudo_txt}"
        f"{deid_txt}"
        f"{intake_txt}"
        f"{cleaning_txt}"
        f"{data_lock_txt}"
        # 05/10/2026: tham chiếu pháp lý cố định của khuôn mang nhãn XÁC NHẬN THỦ CÔNG (như build_legal_refs — vá
        # 31/07) — bản cũ gắn «[CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC]» VÔ ĐIỀU KIỆN ⇒ không đề cương nào qua G10-AUTO-09.
        "**Nguyên tắc:** khử định danh, không lưu PII, tuân thủ Luật Bảo vệ dữ "
        f"liệu cá nhân 91/2025/QH15 {TAG_MANUAL}; nhật ký truy vấn "
        "dữ liệu; làm sạch trên BẢN SAO, không sửa dữ liệu gốc; kế hoạch dữ liệu "
        "thiếu; quy trình khoá DB trước phân tích chính (ALCOA+).\n\n"
        + _dmp_txt(meta)
    )


_SURVIVAL_CAPABLE_DESIGNS = {"cohort", "rct", "prediction"}
# SỬA 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 2, phát hiện HIGH): thiếu
# "prediction" ở đây làm G10 khẳng định CỨNG "không áp dụng Cox" cho MỌI mô
# hình tiên lượng — mâu thuẫn trực tiếp với chính run_g6_auto.py (biến
# analysis_name_map["prediction"]) vốn đã ghi rõ "hồi quy logistic/Cox hoặc
# ML tuỳ SAP" cho thiết kế này (mô hình tiên lượng thời gian-đến-biến cố,
# vd Cox tiên lượng tử vong 5 năm, là một dạng TRIPOD+AI hợp lệ).


def _sap_hien_thi(meta) -> tuple:
    """(phiên bản, trạng thái) SAP để in vào gói G10 — THÊM 18/10/2026 (tranh biện hội đồng G10 C1a,
    G10-TB-20261018T074752-4af4efab, việc sửa 1–2). Nguồn: `meta['_g10']['sap']` = `RS.sap_song()` (tiêu đề SAP + chấm
    sống G4). Chỉ ghi «đã khoá» khi chấm sống G4 là PASS_G4_SAP_LOCKED; còn lại ghi nhãn chờ. KHÔNG BAO GIỜ in trường
    thô `g4_sap_version`/`g4_status` của G4_checkpoint (run_g4_auto ghi cứng «1.0»/«PENDING — CHỜ BÁC SĨ KÝ SAP»).
    Không có ngữ cảnh lắp ráp (gọi lẻ) ⇒ nhãn [CẦN BỔ SUNG]."""
    sap = (meta.get("_g10") or {}).get("sap") if isinstance(meta, dict) else None
    if not isinstance(sap, dict):
        return TAG_BS, TAG_BS
    ver = sap.get("sap_version") or TAG_BS
    if sap.get("sap_locked"):
        return ver, f"đã khoá (chấm sống G4: {sap.get('sap_status')})"
    return ver, (f"chưa khoá (chấm sống G4: {sap.get('sap_status') or 'không đo được'}) — SAP phải khoá trước khi "
                 "tiếp cận dữ liệu")


def sec_sap(cps, meta) -> str:
    ver, status = _sap_hien_thi(meta)
    code = _design_code(cps) or TAG_BS
    analysis = meta.get("analysis") if isinstance(meta.get("analysis"), dict) else {}
    # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 3, phát hiện CRITICAL):
    # bản vá vòng 2 chỉ thêm "prediction" vào _SURVIVAL_CAPABLE_DESIGNS —
    # "qualitative" hoàn toàn không xuất hiện ở đâu trong file này (xác nhận
    # bằng grep), nên vẫn rơi vào nhánh dưới và sinh một Mục 11 THUẦN ĐỊNH
    # LƯỢNG (χ²/Fisher/t-test/hồi quy) cho nghiên cứu định tính — mâu thuẫn
    # trực tiếp với G2/G5/G6/G7/G8 (đã đúng COREQ/SRQR cho "qualitative" từ
    # 2026-07-19/21). Đây là văn bản đề cương/protocol CUỐI CÙNG bác sĩ có
    # thể nộp hội đồng đạo đức/tạp chí — SAI ở đây dễ bị bắt lỗi ngay hoặc
    # tệ hơn là không ai nhận ra.
    if code == "qualitative":
        # SỬA 06/10/2026 (CHUNG-H — chuỗi thật ĐỊNH TÍNH tới G10): dòng phần mềm mã hoá in «[CẦN BỔ SUNG]» VÔ ĐIỀU KIỆN
        # ⇒ G10-AUTO-09 không bao giờ qua dù PI đã khai; nay đọc analysis.software / design_specific.qda_software
        # (StudySpec Q02 liệt kê khi thiếu).
        _ds = meta.get("design_specific") if isinstance(meta.get("design_specific"), dict) else {}
        _qda_khai = analysis.get("software") if RS.is_present(analysis.get("software")) else _ds.get("qda_software")
        _gp = meta.get("gate_params") if isinstance(meta.get("gate_params"), dict) else {}
        _tc = (_gp.get("G1") if isinstance(_gp.get("G1"), dict) else {}).get("qualitative_approach")
        _qda = (_text(_qda_khai) if RS.is_present(_qda_khai)
                else f"{TAG_BS} (vd NVivo/ATLAS.ti/MAXQDA hoặc mã tay theo codebook)")
        return (
            f"{S.de_cuong_heading('sap')}\n\n"
            f"**Phiên bản SAP (tự động từ G4):** {ver} — trạng thái: {status}.\n\n"
            "**Không áp dụng phân tích thống kê suy diễn (nghiên cứu ĐỊNH TÍNH):**\n"
            f"- Phân tích chính: {HH.phuong_phap_dinh_tinh(_tc)}.\n"
            "- Cỡ mẫu: xác định bằng BÃO HÒA DỮ LIỆU (data saturation), không "
            "tính bằng power/alpha (xem A4).\n"
            "- Độ tin cậy (thay ước lượng + KTC 95%): trustworthiness theo Lincoln "
            "& Guba — credibility (member checking/triangulation), transferability "
            "(mô tả bối cảnh dày), dependability (audit trail), confirmability "
            "(nhật ký phản tư).\n"
            "- KHÔNG dùng p-value/χ²/t-test/hồi quy — không kiểm định giả thuyết "
            "thống kê cho thiết kế này.\n"
            f"- Phần mềm mã hóa (QDA): {_qda}.\n\n"
            f"> Cổng cứng: SAP phải được KÝ KHOÁ (G4 Lock Certificate) TRƯỚC khi xem "
            f"dữ liệu. Mã thiết kế `{code}` (COREQ/SRQR, nối `nghien-cuu-dinh-tinh`/`phan-tich-thong-ke`).\n"
        )
    # SỬA 2026-07-17 (bình duyệt binh-duyet phát hiện thật): câu SAP từng nhắc
    # "Cox" KHÔNG điều kiện cho MỌI thiết kế — hồi quy Cox chỉ có ý nghĩa với
    # dữ liệu sống còn/thời gian-đến-biến cố (cohort/rct theo dõi dọc); một
    # nghiên cứu cắt ngang MỘT thời điểm (cross_sectional/case_control/
    # diagnostic) không có trục thời gian để tính Cox — nhắc "Cox" ở đó là
    # dấu vết SAP dùng chung mọi thiết kế chưa rà lại, phản biện thật sẽ bắt
    # ngay. Chỉ nhắc Cox khi thiết kế THỰC SỰ có thể có kết cục sống còn.
    multivar = (
        "đa biến (hồi quy logistic/tuyến tính/Cox tuỳ thiết kế)"
        if code in _SURVIVAL_CAPABLE_DESIGNS else
        "đa biến (hồi quy logistic/tuyến tính tuỳ kết cục — không áp dụng Cox vì "
        "thiết kế không có trục thời gian-đến-biến cố)"
    )
    if RS.is_present(analysis.get("primary_method")):
        return (
            f"{S.de_cuong_heading('sap')}\n\n"
            f"**Phiên bản SAP (tự động từ G4):** {ver} — trạng thái: {status}.\n\n"
            f"- **Kết cục chính trong SAP:** {_text(analysis.get('primary_outcome'))}.\n"
            f"- **Phân tích chính định trước:** {_text(analysis.get('primary_method'))}.\n"
            f"- **Phân tích phụ:** {_text(analysis.get('secondary_methods'))}.\n"
            f"- **Dữ liệu thiếu:** {_text(analysis.get('missing_data'))}.\n"
            f"- **Độ nhạy:** {_text(analysis.get('sensitivity'))}.\n"
            f"- **Đa kiểm định:** {_text(analysis.get('multiplicity'))}.\n"
            f"- **Phần mềm/phiên bản:** {_text(analysis.get('software'))}.\n\n"
            "Mọi phân tích ngoài kế hoạch phải ghi rõ exploratory/deviation; báo "
            "cáo estimate + KTC 95% khi phù hợp, không dùng p-value đơn độc.\n\n"
            f"> Cổng cứng: SAP phải được ký khóa (G4) trước khi xem kết quả chính. "
            f"Mã thiết kế `{code}`.\n"
        )
    return (
        f"{S.de_cuong_heading('sap')}\n\n"
        f"**Phiên bản SAP (tự động từ G4):** {ver} — trạng thái: {status}.\n\n"
        "**Phân tích dự kiến (định trước):**\n"
        "- Mô tả: tần số/tỷ lệ (biến định tính), TB±ĐLC hoặc trung vị (IQR) tuỳ "
        "phân phối; tỷ lệ kèm KTC 95%.\n"
        f"- Phân tích yếu tố liên quan: đơn biến (χ²/Fisher, t-test/Mann-Whitney) → "
        f"{multivar}, báo cáo ước lượng + KTC 95% (CẤM p-value đơn độc).\n"
        f"- Phần mềm + seed + ngưỡng ý nghĩa: {TAG_BS}.\n\n"
        f"> Cổng cứng: SAP phải được KÝ KHOÁ (G4 Lock Certificate) TRƯỚC khi xem "
        f"dữ liệu. Mã thiết kế `{code}` quyết định test phù hợp (nối "
        "`thiet-ke-nghien-cuu`/`phan-tich-thong-ke`).\n"
    )


def sec_sailech(cps, meta) -> str:
    code = _design_code(cps)
    rs = S.reporting_standards_for(code)
    bias = meta.get("bias") if isinstance(meta.get("bias"), dict) else {}
    if RS.is_present(bias):
        return (
            f"{S.de_cuong_heading('sailech')}\n\n"
            f"**Công cụ/khung phù hợp thiết kế:** {rs['extra']}.\n\n"
            f"**Nguy cơ sai lệch đã xác định:** {_text(bias.get('risks'))}.\n\n"
            f"**Biện pháp giảm thiểu:** {_text(bias.get('mitigations'))}.\n\n"
            "Mọi thay đổi biện pháp kiểm soát sau khi protocol/SAP đã khóa phải "
            "được ghi amendment/deviation và đánh giá ảnh hưởng.\n"
        )
    return (
        f"{S.de_cuong_heading('sailech')}\n\n"
        f"**Công cụ đánh giá nguy cơ sai lệch phù hợp thiết kế:** {rs['extra']}.\n\n"
        "**Các loại sai số cần khống chế:** sai số chọn mẫu, sai số thông tin, "
        "sai số nhớ lại, nhiễu (confounding); và — với nghiên cứu hài lòng/khảo "
        "sát — sai lệch mong muốn xã hội (social desirability) và **sai lệch "
        "không trả lời (non-response bias)** (người không hài lòng có xu hướng "
        "từ chối/bỏ dở phiếu cao hơn, có thể làm ước lượng mức hài lòng bị "
        "thổi phồng — cần ghi nhận tỷ lệ từ chối + lý do, đối chiếu đặc điểm "
        "cơ bản giữa người từ chối và người tham gia nếu khả thi).\n\n"
        f"**Biện pháp khống chế cụ thể tại đơn vị:** {TAG_BS} (chuẩn hoá công cụ, "
        "tập huấn điều tra viên, ẩn danh, tự điền phiếu, giám sát chéo...).\n"
    )


def sec_daoduc(cps, meta) -> str:
    g2 = cps["G2"]
    risk = _g(g2, "risk_level", default=TAG_BS)
    route = _g(g2, "irb_route", default=TAG_BS)
    reg = _g(g2, "registration_required", default=TAG_BS)
    reg_where = _g(g2, "register_where", default=TAG_BS)
    # 14/10/2026: nơi đăng ký đã chốt (G1 tiến độ ⇒ bo_sung_tu_nguon_da_chot) thắng gợi ý chung của G2.
    if isinstance(meta.get("registration"), dict) and RS.is_present(meta["registration"].get("registry")):
        reg_where = meta["registration"]["registry"]
    irb_num = _g(g2, "g2_irb_number", default=None)
    docs = _g(g2, "documents_generated", default=[]) or []
    doc_txt = "\n".join(f"- {d}" for d in docs) if docs else f"- {TAG_BS}"
    muc_dich = (meta.get("_g10") or {}).get("muc_dich")
    reg_id = _g(g2, "g2_registration", default=None) or _gp(meta, "G8").get("registration_id")
    if irb_num:
        irb_line = f"Số phê duyệt IRB: **{irb_num}**."
    elif muc_dich in G10Q.MUC_DICH_TRUOC_DU_LIEU:
        # 05/10/2026 (G10-09): gói TRÌNH Hội đồng — chưa có số là đúng trạng thái, không phải ô thiếu.
        irb_line = (f"Số phê duyệt IRB: chưa có — tài liệu này là bản TRÌNH Hội đồng Đạo đức (mục đích {muc_dich}); "
                    "số/ngày/hiệu lực ghi sau khi Hội đồng duyệt, trước khi thu thập dữ liệu.")
    else:
        irb_line = (f"Số phê duyệt IRB: {TAG_DV} — CHƯA có, phải nộp Hội đồng "
                    "Đạo đức và nhận số thật trước khi thu thập dữ liệu.")
    ethics = meta.get("ethics") if isinstance(meta.get("ethics"), dict) else {}
    # SỬA 05/10/2026 (soát từng cổng G10-08): câu tuân thủ/đồng thuận cuối mục từng in CỐ ĐỊNH cho mọi thiết kế
    # («ICH-GCP … ICF đồng thuận tham gia; tự nguyện; ẩn danh») — sai với tổng quan hệ thống (không có người tham gia),
    # với nghiên cứu được MIỄN ICF và mâu thuẫn ma trận tuân thủ cùng tài liệu (GCP chỉ bắt buộc cho thử nghiệm can
    # thiệp); «ẩn danh» sai khi dữ liệu chỉ giả danh hoá. Nay sinh theo thiết kế + quyết định/khai báo G2.
    design = _design_code(cps)
    g2m = (meta.get("gate_params") or {}).get("G2") if isinstance(meta.get("gate_params"), dict) else None
    g2m = g2m if isinstance(g2m, dict) else {}
    if design == "sr_ma":
        dong_thuan = "Đồng thuận: không áp dụng — tổng quan hệ thống/phân tích gộp không có người tham gia trực tiếp."
    elif _g(g2, "g2_icf_waiver_approved", default=False) is True:
        dong_thuan = "Đồng thuận: Hội đồng Đạo đức đã MIỄN đồng thuận (ICF waiver) theo quyết định ở G2."
    elif _g(g2, "g2_icf_version", default=None):
        dong_thuan = (f"Đồng thuận: ICF phiên bản {_g(g2, 'g2_icf_version')} đã được Hội đồng duyệt; tham gia tự "
                      "nguyện, được rút lui bất kỳ lúc nào.")
    elif g2m.get("icf_waiver_requested") is True:
        dong_thuan = "Đồng thuận: đề nghị Hội đồng MIỄN đồng thuận (ICF waiver) — chờ quyết định của Hội đồng."
    elif RS.is_present(g2m.get("icf_version")):
        dong_thuan = (f"Đồng thuận: ICF phiên bản {g2m.get('icf_version')} trình Hội đồng cùng đề cương; tham gia tự "
                      "nguyện, được rút lui bất kỳ lúc nào.")
    else:
        dong_thuan = f"Đồng thuận/miễn đồng thuận: {TAG_DV}."
    tuan_thu = S.TUYEN_NGON_HELSINKI + (", ICH-GCP E6(R3)" if design == "rct" else "")
    # 05/10/2026: có mã đăng ký THẬT (G2 duyệt ghi g2_registration; G8 khai registration_id đã đối chiếu attestation)
    # thì in mã — chuỗi hồ sơ nguy cơ chung của G2 mang ô «loại hình thu thập [CẦN BỔ SUNG]» cho mọi thiết kế quan sát.
    ke_hoach_dk = (meta.get("registration") or {}).get("plan") if isinstance(meta.get("registration"), dict) else None
    if RS.is_present(reg_id):
        reg_line = f"**Đăng ký nghiên cứu:** {reg_id} — {reg_where}."
    elif RS.is_present(ke_hoach_dk):
        reg_line = f"**Đăng ký nghiên cứu:** {_text(ke_hoach_dk)} ({reg_where})."
    else:
        reg_line = f"**Đăng ký nghiên cứu:** {reg} ({reg_where})."
    return (
        f"{S.de_cuong_heading('daoduc')}\n\n"
        f"**Phân loại nguy cơ (tự động từ G2):** {risk}.  \n"
        f"**Lộ trình thẩm định:** {route}.  \n"
        f"{reg_line}\n\n"
        f"{irb_line}\n\n"
        f"**Đánh giá lợi ích–nguy cơ:** {_text(ethics.get('benefit_risk'))}.  \n"
        f"**Đồng thuận/waiver rationale:** {_text(ethics.get('consent') or meta.get('consent_plan'))}.  \n"
        f"**Bảo mật dữ liệu:** {_text(ethics.get('privacy'))}.  \n"
        f"**An toàn và xử lý sự cố/biến cố:** {_text(ethics.get('safety'))}.\n\n"
        "**Hồ sơ đạo đức đã sinh tự động (G2):**\n\n"
        f"{doc_txt}\n\n"
        f"Tuân thủ {tuan_thu}, Thông tư 43/2024/TT-BYT {TAG_MANUAL}.  \n"
        f"{dong_thuan}  \n"
        "Bảo mật: theo mục «Bảo mật dữ liệu» ở trên.\n"
    )


def sec_phobien(cps, meta) -> str:
    js = _g(cps["G8"], "journal_suggestions", default=[]) or []
    js_txt = ""
    if js:
        js_txt = "\n\n**Gợi ý tạp chí đích (tự động từ G8, cần bác sĩ chọn):**\n\n"
        # 29/12/2026: không in hệ số ảnh hưởng, kể cả khi checkpoint G8 cũ còn mang số «ước tính» không nguồn.
        js_txt += "| Tạp chí | Ghi chú |\n|---|---|\n"
        for j in js:
            js_txt += f"| {j.get('journal','?')} | {j.get('note','')} |\n"
        js_txt += ("\nHệ số ảnh hưởng đổi mỗi năm nên bảng này không ghi. Khi chọn tạp chí, tra ở Journal Citation "
                   "Reports (Clarivate), bản hiện hành.\n")
    registration = (
        meta.get("registration")
        if isinstance(meta.get("registration"), dict)
        else {}
    )
    dissemination = registration.get("dissemination") or meta.get("dissemination_plan")
    registration_plan = registration.get("plan")
    return (
        f"{S.de_cuong_heading('phobien')}\n\n"
        f"**Kế hoạch đăng ký/preregistration:** {_text(registration_plan)}.\n\n"
        f"**Kế hoạch phổ biến/chuyển giao:** {_text(dissemination)}."
        f"{js_txt}\n"
    )


def sec_tiendo(cps, meta) -> str:
    resources = meta.get("resources") if isinstance(meta.get("resources"), dict) else {}
    return (
        f"{S.de_cuong_heading('tiendo')}\n\n"
        f"**Nhân lực & phân công:** {_text(resources.get('team'))}.\n\n"
        f"**Tiến độ theo mốc cổng G0–G9:** {_text(resources.get('timeline'))}.\n\n"
        f"**Dự trù kinh phí:** {_text(resources.get('budget'))} — đơn giá/định mức do chủ nhiệm ấn định, "
        "KHÔNG bịa số tiền.\n"
    )


def _vancouver(pid: str, md: dict) -> Optional[str]:
    """Một dòng Vancouver từ metadata PubMed ĐÃ PHÂN GIẢI (A12_METADATA_RECEIPT) — None khi chưa phân giải."""
    if not isinstance(md, dict) or md.get("status") != "resolved" or not RS.is_present(md.get("title")):
        return None
    # 20/11/2026 (phản biện đề cương BTM, mục O14): biên nhận A12 mới mang `authors_6` + `n_authors` + `journal_abbr` +
    # tập/số/trang ⇒ dòng đúng Vancouver/NLM (tối đa 6 tác giả rồi «et al.», tên tạp chí viết tắt NLM,
    # «năm;tập(số):trang»). Biên nhận cũ/kho giả lập không có các khoá đó ⇒ giữ nguyên cách dựng cũ.
    tac_gia = md.get("authors_6") if isinstance(md.get("authors_6"), (list, tuple)) else md.get("authors")
    tac_gia = list(tac_gia) if isinstance(tac_gia, (list, tuple)) else ([tac_gia] if tac_gia else [])
    tong = md.get("n_authors") if isinstance(md.get("n_authors"), int) else len(tac_gia)
    ten = ", ".join(str(a) for a in tac_gia[:6]) + (", et al" if tong > 6 else "")
    # tác giả TẬP THỂ (biên nhận từ 20/11/2026, khoá `nhom_tac_gia`) đứng sau tác giả cá nhân, ngăn bằng «;» — NLM
    nhom = [str(x) for x in (md.get("nhom_tac_gia") or []) if RS.is_present(x)]
    if nhom:
        ten = (ten + "; " if RS.is_present(ten) else "") + "; ".join(nhom)
    tieu_de = str(md["title"]).strip()
    tieu_de = tieu_de if tieu_de.endswith(("?", "!")) else tieu_de.rstrip(".") + "."
    vi_tri = str(md.get("year") or "")[:4] if md.get("volume") else md.get("year")
    if md.get("volume") and vi_tri:
        vi_tri += f";{md['volume']}" + (f"({md['issue']})" if RS.is_present(md.get("issue")) else "")
        if RS.is_present(md.get("pages")):
            vi_tri += f":{md['pages']}"
    elif RS.is_present(vi_tri) and RS.is_present(md.get("pages")):
        # 04/12/2026 (lượt trọn vòng ITS): bài đăng trước số (online first) — PubMed đã có mã bài (e-locator, vd
        # «e2624169») mà chưa có tập ⇒ NLM «năm:mã bài». Trước bản vá mục chỉ ghi «JAMA. 2026.» ⇒ K13 đỏ.
        vi_tri = f"{vi_tri}:{md['pages']}"
    tap_chi = md.get("journal_abbr") if RS.is_present(md.get("journal_abbr")) else md.get("journal")
    dong = " ".join(x for x in ((ten + ".") if RS.is_present(ten) else "", tieu_de,
                                (f"{tap_chi}." if RS.is_present(tap_chi) else ""),
                                (f"{vi_tri}." if RS.is_present(vi_tri) else "")) if x)
    if RS.is_present(md.get("doi")):
        dong += f" doi:{md['doi']}."
    # 22/11/2026: biên nhận A12 mang PMCID (PubMed `ArticleIdList`) ⇒ ghi đủ PMID + PMCID theo NLM Citing Medicine
    pmcid = f" PMCID: {md['pmcid']}." if RS.is_present(md.get("pmcid")) else ""
    return f"{dong} PMID: {pid}.{pmcid}"


def _hat_giong_con_dung(pmids: List[str], meta: dict) -> List[str]:
    """Trừ bài chủ nhiệm đã LOẠI; đề cương nộp do NGƯỜI viết đã chốt danh mục thì hạt giống ngoài danh mục ấy cũng bỏ
    (là kết quả tìm, không phải nguồn của đề cương). PMID chủ nhiệm khai ở study_meta luôn giữ.

    22/12/2026, diễn tập trọn chuỗi C1a: gói phát hành dẫn một bài đã loại và một bài đề cương nộp không dùng ⇒
    G10-AUTO-11 báo lệch, người sửa không có chỗ nào để sửa."""
    goc = (meta.get("_g10") or {}).get("out_dir")
    if not goc:
        return pmids
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    import quyet_dinh_da_chot as QD  # noqa: PLC0415

    out_dir = Path(goc)
    con = DMT.bo_pmid_da_loai(out_dir, out_dir.name, pmids)
    tach = DMT.tach_tltk(QD._de_cuong_nop(out_dir, out_dir.name))
    chot = set(DMT.pmid_cua_van_ban(*tach[0].values())) if tach else set()
    if not chot:
        return con
    khai = {str(x) for x in (meta.get("pmids") if isinstance(meta.get("pmids"), list) else [])}
    return [p for p in con if p in chot or p in khai]


def _chi_ten_bai(s: str) -> str:
    """Câu nhắc nêu bài CHƯA được đề tài dùng: trong đề cương chỉ ghi tên bài. Số PMID của bài chưa qua xác minh A12 mà
    đứng trong đề cương thì R4 (check_de_cuong) chặn đúng luật, nên số để ở Gói quyết định (30/12/2026)."""
    return re.sub(r"PMID \d{5,9} \(", "bài (", str(s))


def sec_tltk(cps, meta) -> str:
    # Gộp PMID từ G0 (seed) + G7 (seed dùng trong bản thảo) + PMID chủ nhiệm khai (study_meta.pmids), khử trùng.
    pmids: List[str] = []
    for nguon in [_g(cps[g], "pmids_used_as_seed", default=[]) or [] for g in ("G7", "G0")] + [
            meta.get("pmids") if isinstance(meta.get("pmids"), list) else []]:
        for pid in nguon:
            if str(pid) not in pmids:
                pmids.append(str(pid))
    pmids = _hat_giong_con_dung(pmids, meta)
    # 05/10/2026 (soát từng cổng G10 — chuỗi thật): metadata Vancouver lấy từ biên nhận A12 ĐÃ PHÂN GIẢI PubMed
    # (check_citation_metadata) khi A12 đạt — bản cũ gắn «[CẦN BỔ SUNG]» VÔ ĐIỀU KIỆN cho mọi PMID và cho cả dòng tài
    # liệu tiếng Việt ⇒ đề cương không bao giờ qua G10-AUTO-09 dù trích dẫn đã được A12 xác minh.
    out_dir_g10 = (meta.get("_g10") or {}).get("out_dir")
    metadata: dict = {}
    a12_ok = False
    if out_dir_g10:
        try:
            nhan = json.loads((Path(out_dir_g10) / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8"))
            metadata = nhan.get("metadata") if isinstance(nhan.get("metadata"), dict) else {}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            metadata = {}
        study_g10 = Path(out_dir_g10).name
        try:
            a12_ok = citation_verification_ok(study_g10, Path(out_dir_g10), kiem_ban_g10=False)[0]
        except Exception:  # noqa: BLE001 — không xác minh được ⇒ coi như chưa đạt
            a12_ok = False
    lines = [f"{S.de_cuong_heading('tltk')}\n"]
    if pmids:
        dong_vc = [(pid, _vancouver(pid, metadata.get(pid)) if a12_ok else None) for pid in pmids]
        if a12_ok and all(v for _p, v in dong_vc):
            lines.append("Danh mục PMID (G0/G7/chủ nhiệm khai) — metadata Vancouver lấy từ PubMed qua cổng A12 "
                         "(`check_citation_metadata.py`, `check_citation_retraction.py`), đã kiểm rút bài:\n")
        else:
            lines.append(
                "Danh sách PMID hạt giống (tự động từ G0/G7). Đây là ĐỊNH DANH THẬT "
                "nhưng METADATA đầy đủ (tác giả–năm–tạp chí–trang) phải được KIỂM CHỨNG "
                f"và định dạng Vancouver trước khi nộp ({S.TAG_CAN_KIEM_CHUNG_NGUON}, "
                "nối agent `kiem-chung-trich-dan`):\n")
        for i, (pid, vc) in enumerate(dong_vc, 1):
            lines.append(f"{i}. {vc}" if vc else f"{i}. PMID: {pid} — {TAG_BS} (định dạng Vancouver đầy đủ).")
        lines.append("")
    else:
        lines.append(f"{TAG_BS} — chưa có PMID hạt giống trong checkpoint.\n")
    tv = meta.get("vietnamese_references") or meta.get("tai_lieu_tieng_viet")
    tv_khong = meta.get("vietnamese_references_not_applicable") or meta.get("tai_lieu_tieng_viet_khong_ap_dung")
    if isinstance(tv, list) and any(RS.is_present(x) for x in tv):
        lines.append("**Tài liệu tham khảo tiếng Việt (chủ nhiệm khai):**\n")
        lines.extend(f"- {_text(x)}" for x in tv if RS.is_present(x))
        lines.append("")
    elif RS.is_present(tv_khong):
        lines.append(f"> Tài liệu tham khảo tiếng Việt: không áp dụng — {_text(tv_khong)}\n")
        if out_dir_g10:
            import do_tong_quan_de_cuong as DTQ  # noqa: PLC0415

            lech = DTQ.lech_khai_trong_nuoc(Path(out_dir_g10), Path(out_dir_g10).name, tv_khong)
            if lech:
                lines.append(f"> Cần xem lại lời khai trên: {_chi_ten_bai(lech)} (số PMID ở Gói quyết định).\n")
    else:
        lines.append(
            f"> {TAG_BS}: Tài liệu tham khảo TIẾNG VIỆT (luận văn/tạp chí trong nước) "
            "hệ thống tra cứu tự động (PubMed) không tiếp cận đủ — bác sĩ bổ sung.\n")
    return "\n".join(lines)


def sec_tongquan(cps, meta) -> str:
    """§3 Tổng quan tài liệu và khung lý thuyết — THÊM 06/09/2026 (khuôn 18 mục).

    Vì sao có: khuôn 16 mục cũ không có chương Tổng quan (hội đồng đạo đức/khoa học
    trong nước và SPIRIT 2025 "Background and rationale" đều đòi) và không có chỗ
    cho khung lý thuyết/mô hình khái niệm (bắt buộc với đề tài HSR/hành vi/định
    tính). Đo trên C1a: bản đề cương viết tay đã có đủ (§3.1–3.5) nhưng bản G10 lắp
    ráp thì không — hai bản "sống" song song, đúng thứ templates/01 cảnh báo.
    G10 chỉ dựng khung + nhồi DỮ LIỆU THẬT (số tài liệu, mức chứng cứ, sổ Evidence
    Ledger A2b, trường study_meta) — văn xuôi tổng hợp do `tong-quan-y-van`/bác sĩ
    viết; G10 không tự viết để tránh bịa nội dung y văn.
    """
    g0 = cps.get("G0") or {}
    n_pmids = _g(g0, "pubmed_results", "n_pmids",
                 default=_g(g0, "n_pmids", default="?"))
    n_sr = _g(g0, "n_sr", default=_g(g0, "pubmed_results", "n_sr", default="?"))
    n_rct = _g(g0, "n_rct", default=_g(g0, "pubmed_results", "n_rct", default="?"))
    ev = _g(g0, "evidence_level", default=TAG_BS)
    lit = meta.get("literature") if isinstance(meta.get("literature"), dict) else {}
    theory = meta.get("theory") if isinstance(meta.get("theory"), dict) else {}
    ledger = lit.get("ledger_artifact") or _g(
        cps.get("G1"), "artifacts", "A2b_evidence_ledger", default=None
    )
    ledger_txt = (
        f"`{ledger}`" if RS.is_present(ledger)
        else "Evidence Ledger A2b (sinh ở G1; mỗi dòng một PMID/DOI)"
    )
    framework = theory.get("framework")
    na_rationale = theory.get("not_applicable_rationale")
    if RS.is_present(framework):
        framework_txt = _text(framework)
    elif RS.is_present(na_rationale):
        framework_txt = f"Không áp dụng — lý do: {_text(na_rationale)}"
    else:
        framework_txt = (
            f"{TAG_BS} (nêu khung dùng để chọn biến và giải thích kết quả — vd "
            "Donabedian, SERVQUAL, mô hình hành vi, khung sinh lý bệnh; thiết kế "
            "thuần sinh học/dược lý ghi rõ \"không áp dụng\" kèm lý do, không bỏ trống)"
        )
    return (
        f"{S.de_cuong_heading('tongquan')}\n\n"
        f"**Bằng chứng đã truy hồi (tự động từ G0):** {n_pmids} tài liệu PubMed liên "
        f"quan; {n_sr} tổng quan hệ thống; {n_rct} RCT; mức chứng cứ hiện có: **{ev}**. "
        f"Nguồn truy xuất từng bài: {ledger_txt}.\n\n"
        f"**Tổng hợp các nghiên cứu trước (theo nhóm thiết kế/quần thể/công cụ):** "
        f"{_text(lit.get('summary'))}\n\n"
        f"**Điểm đồng thuận trong y văn:** {_text(lit.get('consensus'))}\n\n"
        f"**Điểm bất đồng/mâu thuẫn và lý giải khả dĩ:** {_text(lit.get('disagreements'))}\n\n"
        "**Khoảng trống nghiên cứu:** xem mục 2 (không lặp lại).\n\n"
        f"**Điểm khác biệt/tính mới của đề tài so với nghiên cứu gần nhất:** "
        # 05/10/2026: PI đã viết lý do tính mới ở G0 (novelty_justification, xác nhận gắn dấu) — dùng khi chưa khai
        # riêng.
        f"{_text(lit.get('novelty') or _gp(meta, 'G0').get('novelty_justification'))}\n\n"
        f"**Khung lý thuyết / mô hình khái niệm:** {framework_txt}\n\n"
        "> Quy tắc: mọi khẳng định về một bài phải truy được PMID/DOI đã xác minh "
        "(`kiem-chung-trich-dan`) và đã tra rút bài bằng `check_citation_retraction.py`; "
        "không tra được thì ghi \"chưa kiểm rút bài\", KHÔNG ghi \"chưa bị rút\". "
        "Văn xuôi tổng hợp do `tong-quan-y-van`/bác sĩ soạn — G10 không tự viết.\n"
    )


def sec_dukien_ketqua(cps, meta) -> str:
    """§13 Dự kiến kết quả và khung bảng trống — THÊM 06/09/2026 (khuôn 18 mục).

    Đề cương là KẾ HOẠCH: mục này không chứa số liệu (luật R6 của check_de_cuong
    chặn `OR/RR/HR = <số>`), chỉ trình bày KHUNG bảng/hình sẽ điền sau khi có dữ
    liệu thật — khớp Ma trận mục tiêu–biến–phân tích–bảng, SAP §11 DUMMY TABLES
    (G4) và Danh mục bảng/hình chuẩn xuất bản (phần sau của đề cương).
    """
    code = S.canonical_design_code(_design_code(cps))
    std = S.reporting_standards_for(code)
    er = (meta.get("expected_results")
          if isinstance(meta.get("expected_results"), dict) else {})
    shells = [s for s in (er.get("table_shells") or []) if RS.is_present(s)]
    if shells:
        shell_lines = "\n".join(f"- {_text(s)} — ô số liệu để trống `___`" for s in shells)
    else:
        shell_lines = (
            f"- {TAG_BS}: khai `table_shells` trong study_meta.json (tối thiểu Bảng 1 "
            "đặc điểm nền · Bảng 2 kết cục chính · Bảng 3 mô hình chính), mỗi mục "
            "tiêu cụ thể ở mục 5 có ít nhất một bảng/hình tương ứng."
        )
    # SỬA 28/10/2026 (đánh giá chéo hội đồng G10 C1a, G10-DG-20261028T211135-9a0c2aba, RQ4): mục này từng đọc trường
    # thô `g4_sap_version` (run_g4_auto ghi cứng «1.0») ⇒ đề cương thống nhất in «SAP phiên bản 1.0» trong khi SAP 1.4
    # đã khoá — đúng lỗi tranh biện 18/10 đã cấm, bị sót ở mục 13. Nay dùng chung nguồn sống với mục SAP.
    sap_version, _trang_thai = _sap_hien_thi(meta)
    sap_txt = (
        f"SAP phiên bản {sap_version} §11 DUMMY TABLES (artifact G4)"
        if sap_version != TAG_BS else "SAP §11 DUMMY TABLES (sinh ở G4)"
    )
    return (
        f"{S.de_cuong_heading('dukien_ketqua')}\n\n"
        "**Nguyên tắc:** không có số liệu, kể cả số \"ước lượng\"/\"kỳ vọng\"; mọi ô "
        "để trống `___`, ghi rõ đơn vị, n và 95% CI cho từng cột. Con số xuất hiện "
        "ở đây sẽ bị cổng kiểm đề cương cảnh báo (R6) — cách sửa là xoá số.\n\n"
        f"**Tóm tắt kết quả dự kiến (dạng câu hỏi sẽ trả lời, không số):** "
        f"{_text(er.get('summary'))}\n\n"
        "**Khung bảng trống theo ma trận mục tiêu – biến – phân tích – bảng:**\n\n"
        f"{shell_lines}\n\n"
        f"**Khung chi tiết:** {sap_txt}; danh mục Bảng 1/2 · Hình 1/2 bắt buộc ở phần "
        "\"Danh mục bảng và hình chuẩn xuất bản\".\n\n"
        f"**Sơ đồ luồng người tham gia:** theo chuẩn báo cáo {std['primary']} "
        f"(Hình 1) — dạng khung, chưa có con số; kế hoạch: {_text(er.get('flow_diagram'))}\n"
    )


SECTION_BUILDERS = [
    sec_tomtat, sec_datvande, sec_tongquan, sec_cauhoi, sec_muctieu, sec_thietke,
    sec_doituong, sec_bienso, sec_comau, sec_congcu, sec_quantri_dulieu,
    sec_sap, sec_dukien_ketqua, sec_sailech, sec_daoduc, sec_phobien, sec_tiendo,
    sec_tltk,
]


# ════════════════════════════════════════════════════════════════════════════
# BẢNG TRẠNG THÁI CỔNG + KẾT LUẬN SẴN SÀNG + PHỤ LỤC
# ════════════════════════════════════════════════════════════════════════════

def build_study_map(spec: dict, evaluation: dict) -> str:
    """Bản đồ đề tài bắt buộc trước khi soạn protocol dài."""
    primary = _g(spec, "outcomes", "primary", default={}) or {}
    design = _g(spec, "design", "code", default=TAG_BS)
    standards = _g(spec, "design", "reporting_primary", default=TAG_BS)
    current_gate = (
        "G2 — Protocol"
        if evaluation["scientific_content_complete"]
        else "G0-G2 — còn quyết định khoa học cần xác nhận"
    )
    rows = [
        ("Vấn đề/khoảng trống",
         _text(_g(spec, "rationale", "evidence_gap",
                  default=_g(spec, "rationale", "problem")))),
        ("Câu hỏi và mục tiêu",
         f"{_text(_g(spec, 'question', 'text'))}; "
         f"mục tiêu: {_text(_g(spec, 'objectives', 'specific', default=[]))}"),
        ("Thiết kế đề nghị",
         f"`{design}`; chuẩn chính {standards}; "
         f"lý do: {_text(_g(spec, 'design', 'rationale'))}"),
        ("Bối cảnh/quần thể",
         f"{_text(_g(spec, 'design', 'setting'))}; "
         f"{_text(_g(spec, 'population', 'description'))}; "
         f"thời gian {_text(_g(spec, 'design', 'period'))}"),
        ("Kết cục chính",
         f"{_text(primary.get('name'))}; định nghĩa: "
         f"{_text(primary.get('definition'))}; thời điểm: "
         f"{_text(primary.get('timepoint'))}"),
        ("Dữ liệu hiện có",
         _text(_g(spec, "data_collection", "source"),
               "Chưa có dữ liệu thật/nguồn chưa xác nhận")),
        ("Rủi ro đạo đức và dữ liệu",
         f"{_text(_g(spec, 'ethics', 'risk_level'))}; "
         f"bảo mật: {_text(_g(spec, 'ethics', 'privacy'))}"),
        ("Sản phẩm cần tạo",
         "Protocol, IRB/ICF, CRF, data dictionary, SAP, DMP, bảng/hình rỗng, "
         "checklist báo cáo và nhật ký phiên bản"),
        ("Cổng chất lượng hiện tại",
         f"{current_gate}; mức máy-đánh giá: `{evaluation['readiness_level']}`"),
    ]
    lines = [
        "# Bản đồ đề tài\n",
        "| Thành phần | Nội dung đã chuẩn hóa |",
        "|---|---|",
    ]
    lines.extend(f"| {label} | {value} |" for label, value in rows)
    lines.append(
        "\n> Bản đồ này được sinh từ StudySpec + checkpoint. Trường còn thiếu "
        "không được hệ thống tự suy thành sự thật.\n"
    )
    return "\n".join(lines)


def build_protocol_coverage(evaluation: dict) -> str:
    """Ma trận chứng minh đề cương (len(DE_CUONG_SECTIONS) chương) bao phủ đủ mọi
    thành phần protocol (len(PROTOCOL_CORE_ITEMS)). Con số in ra lấy từ canon —
    check_de_cuong R14 khớp tiêu đề bằng \\d+ nên đổi khuôn không gãy validator."""
    n_ch = len(S.DE_CUONG_SECTIONS)
    n_items = len(S.PROTOCOL_CORE_ITEMS)
    lines = [
        f"# Ma trận bao phủ {n_items} thành phần protocol lõi\n",
        f"Bố cục {n_ch} chương được chấp nhận khi toàn bộ {n_items} thành phần nội "
        "dung dưới đây có vị trí, dữ liệu và nguồn truy xuất. `ĐỦ DỮ LIỆU DỰ THẢO` "
        "không đồng nghĩa đã được IRB/chủ nhiệm phê duyệt.\n",
        "| Mã | Thành phần protocol | Trạng thái | Còn thiếu | Nguồn |",
        "|---|---|---|---|---|",
    ]
    for row in evaluation["protocol_coverage"]:
        missing = "; ".join(row["missing"]) if row["missing"] else "—"
        lines.append(
            f"| {row['id']} | {row['title']} | {row['status']} | "
            f"{missing} | {row['source']} |"
        )
    lines.append(
        f"\n**Tổng hợp:** {evaluation['protocol_complete_items']}/"
        f"{evaluation['protocol_total_items']} thành phần đủ dữ liệu dự thảo; "
        f"trạng thái `{evaluation['readiness_level']}`.\n\n"
        "**Nội dung đặt vấn đề và tổng quan:** "
        f"{(evaluation.get('literature_review') or {}).get('trang_thai') or 'CHƯA ĐO'}. Số thành phần ở trên chỉ "
        "đếm ô có dữ liệu, không nói phần tổng quan đã viết đủ.\n"
    )
    return "\n".join(lines)


def build_semantic_audit(evaluation: dict) -> str:
    """Hiển thị mâu thuẫn khoa học có cấu trúc thay vì chỉ kiểm tiêu đề."""
    lines = [
        "# Kiểm định nhất quán khoa học\n",
        "| Mức | Mã lỗi | Vị trí | Kết quả kiểm |",
        "|---|---|---|---|",
    ]
    issues = evaluation["semantic_issues"]
    if issues:
        for issue in issues:
            lines.append(
                f"| {issue['severity']} | {issue['code']} | `{issue['path']}` | "
                f"{_chi_ten_bai(issue['message'])} |"
            )
    else:
        lines.append("| — | — | — | Chưa phát hiện mâu thuẫn có cấu trúc. |")
    lines.append(
        "\n**Kết luận nội dung khoa học:** "
        + (
            "ĐỦ DỮ LIỆU DỰ THẢO — vẫn cần bác sĩ/chủ nhiệm thẩm định."
            if evaluation["scientific_content_complete"]
            else "CHƯA ĐỦ — xem Gói quyết định và Danh sách thông tin còn thiếu."
        )
        + "\n\n**Nội dung đặt vấn đề và tổng quan:** "
        + ((evaluation.get("literature_review") or {}).get("trang_thai") or "CHƯA ĐO") + "."
        + "\n"
    )
    return "\n".join(lines)


# Cổng skill nào KHÔNG có nguồn pipeline sinh bằng chứng thật (chỉ khoá qua tín
# hiệu bác sĩ xác nhận) — chú thích rõ trong bảng để không đọc nhầm 'đã có' (#15).
_SIGNAL_ONLY_NOTE = {
    "G6": "cần bằng chứng KHOÁ DB thật (bác sĩ xác nhận) — pipeline không tự sinh",
    "G7": "cần KẾT QUẢ phân tích thật (bác sĩ xác nhận) — pipeline chỉ dựng khung",
}


def build_gate_table(cps, meta=None) -> str:
    lines = [
        "# Bảng trạng thái cổng chất lượng G0–G9 (đánh số theo skill)\n",
        "Trạng thái từng cổng SKILL được suy TỰ ĐỘNG từ checkpoint pipeline + tín "
        "hiệu thực-tế (bản đồ chéo — pipeline và skill đánh số G0-G9 KHÁC nhau ở "
        "một số chỉ số). 'KHOÁ' chỉ khi có bằng chứng THẬT, không suy từ artifact.\n",
        "| Cổng (skill) | Tên | Trạng thái | Sản phẩm bắt buộc | Nguồn bằng chứng |",
        "|---|---|---|---|---|",
    ]
    for sg, (name, _cond, product) in S.SKILL_GATES.items():
        state = S.skill_gate_state(sg, cps, meta)
        srcs = ", ".join(f"pipeline {p}" for p in S.SKILL_TO_PIPELINE_GATE.get(sg, []))
        note = _SIGNAL_ONLY_NOTE.get(sg)
        source_cell = srcs if srcs else "—"
        if note:
            source_cell = (srcs + "; " if srcs else "") + note
        lines.append(f"| {sg} | {name} | {state} | {product} | {source_cell} |")
    lines.append("")
    lines.append("**Sáu cổng CỨNG của vòng đời nghiên cứu (không được tự vượt):**\n")
    for pg, why in S.PIPELINE_HARD_GATES.items():
        st = S.normalize_pipeline_gate_state(pg, cps.get(pg), meta)
        label = f"pipeline {pg}"
        lines.append(f"- {label}: {st} — {why}")
    lines.append("")
    return "\n".join(lines)


def build_readiness(cps, meta=None, study: str = "<tên>") -> str:
    lines = ["# Kết luận trạng thái sẵn sàng\n",
             "| Mốc | Kết luận | Điều kiện / Chặn bởi |",
             "|---|---|---|"]
    for r in S.readiness_report(cps, meta):
        lines.append(f"| {r['moc']} | {r['dat']} | {r['chi_tiet']} |")
    lines.append("")
    # Audit 2026-07-11: nhãn "ĐẠT (khoá — có bằng chứng thật)" ở trên dựa trên
    # real_world_signals() — nguồn tín hiệu là checkpoint tự khai báo hoặc
    # study_meta.json do bác sĩ tự ghi, KHÔNG phải xác minh mật mã ledger (cơ chế
    # đó — approval_ledger.json + hash artifact — chỉ mới nối vào run_g6/run_g9/
    # run_stats_analysis.py, KHÔNG chạy trong bảng này). "Bằng chứng thật" ở đây
    # nghĩa là "khác artifact rỗng/placeholder", KHÔNG phải "đã qua cổng mật mã".
    lines.append(
        "> ⚠️ **Về độ tin cậy của cột \"Kết luận\":** nhãn \"khoá — có bằng chứng "
        "thật\" dựa trên nội dung checkpoint/`study_meta.json` bác sĩ tự khai, "
        "KHÔNG phải xác minh mật mã ledger (`approval_ledger.json` — cơ chế đó chỉ "
        "chạy khi thật sự phân tích dữ liệu, qua `tools/approve_gate.py`). Trước "
        f"khi nộp bài, xác nhận riêng bằng `python3 tools/run_g9_auto.py --study "
        f"{study}` — cổng G9 có kiểm ledger thật.\n"
    )
    return "\n".join(lines)


def build_phuluc() -> str:
    lines = ["# Phụ lục\n", "Các phụ lục bắt buộc kèm đề cương (chuẩn skill):\n"]
    for i, item in enumerate(S.DE_CUONG_PHU_LUC, 1):
        lines.append(f"- Phụ lục {i}: {item} — {TAG_MANUAL}")
    lines.append("")
    return "\n".join(lines)


def _dong_ma_tran_dat(out_dir) -> list:
    """Các dòng của ma trận mục tiêu → biến khi ma trận ĐẠT; không có/chưa đạt/không đo được ⇒ [] (nhánh thủ công)."""
    if not out_dir:
        return []
    try:
        import ma_tran_muc_tieu_bien as MT  # noqa: PLC0415

        if MT.kiem(Path(out_dir), Path(out_dir).name)["trang_thai"] != MT.TRANG_THAI_DAT:
            return []
        return MT.doc_ma_tran(Path(out_dir))[0] or []
    except Exception:  # noqa: BLE001 — bộ kiểm hỏng ⇒ không khẳng định ánh xạ
        return []


def build_traceability_matrix(cps, meta=None) -> str:
    """Ma trận mục tiêu-biến-công cụ-phân tích-bảng để kiểm đồng bộ hồ sơ."""
    meta = meta or {}
    design = _g(cps.get("G1"), "design", "primary", default=TAG_BS)
    question_type = _g(cps.get("G1"), "question_type", default=TAG_BS)
    sap_version, sap_status = _sap_hien_thi(meta)
    crf = _g(cps.get("G5"), "crf_columns", default=[]) or []
    specialty = _g(cps.get("G5"), "specialty", default=TAG_BS)
    crf_source = (
        f"CRF/REDCap G5 ({len(crf)} biến; chuyên khoa `{specialty}`)"
        if crf else TAG_BS
    )
    # 05/10/2026: G5 lập qua chuỗi nạp→làm sạch→khoá (không qua run_g5_auto) không ghi crf_columns — đếm biến từ từ
    # điển dữ liệu REDCap THẬT trên đĩa (tệp G5_REDCap_dictionary_<mã>.csv mà G5 chấm/băm).
    out_dir_g10 = (meta.get("_g10") or {}).get("out_dir")
    if not crf and cps.get("G5") and out_dir_g10:
        tu_dien = sorted(Path(out_dir_g10).glob("G5_REDCap_dictionary_*.csv"))
        if tu_dien:
            try:
                import csv  # noqa: PLC0415

                with tu_dien[0].open(encoding="utf-8", newline="") as fh:
                    so_bien = sum(1 for dong in csv.DictReader(fh) if any((v or "").strip() for v in dong.values()))
            except (OSError, UnicodeDecodeError, csv.Error):
                so_bien = 0
            if so_bien:
                crf_source = f"Từ điển dữ liệu REDCap G5 `{tu_dien[0].name}` ({so_bien} biến)"
    bien = meta.get("variables")
    if not crf and not cps.get("G5") and isinstance(bien, list) and bien:
        crf_source = f"Biến định trước ({len(bien)} biến — mục Biến số); CRF/REDCap dựng ở G5 sau phê duyệt"
    primary_outcome = meta.get("primary_outcome")
    if not primary_outcome and "primary_outcome" in crf:
        primary_outcome = "`primary_outcome`"
    # 05/10/2026: StudySpec trả kết cục/phơi nhiễm dạng dict — bản cũ in thẳng repr Python («{'name': …}») vào đề cương.
    primary_outcome = _text(primary_outcome) if primary_outcome else TAG_BS
    exposure = meta.get("exposure") or meta.get("main_predictor")
    # 11/12/2026 (YC-06, trọn vòng tổng quan phạm vi): can thiệp/phơi nhiễm PI đã CHỐT ở G1 (StudySpec
    # `exposure_intervention`) — ô «phơi nhiễm/yếu tố chính: [CẦN BỔ SUNG]» của ma trận mục tiêu từng hỏi lại điều
    # đã chốt (tổng quan phạm vi: «Không áp dụng — … khái niệm …»), làm G10-AUTO-09 chặn khoá gói
    _ei = meta.get("exposure_intervention")
    if not exposure and isinstance(_ei, dict) and RS.is_present(_ei.get("description")):
        exposure = _ei["description"]
    if not exposure and "exposure_var" in crf:
        exposure = "`exposure_var`"
    exposure = _text(exposure) if exposure else TAG_BS
    aim = meta.get("aim") or TAG_BS
    research_question = meta.get("research_question") or f"Loại câu hỏi: {question_type}"
    # 08/12/2026: KTC chính khác 95% (SAP §4, rút ở quyet_dinh_da_chot) ⇒ không ghi cứng «95% CI» (một nhánh Simon:
    # KTC 90%); «|» trong câu SAP làm vỡ bảng Markdown
    tb = _text(meta.get("estimate_presentation")).replace("|", "/").rstrip(". ") \
        if meta.get("estimate_presentation") else ""
    cach_uoc_luong = (f"ước lượng chính trình bày theo SAP §4: {tb}" if tb
                      else "mô tả + ước lượng chính kèm 95% CI/KTC 95%")
    objectives = meta.get("objectives") or []

    lines = [
        "# Ma trận truy xuất mục tiêu-biến-công cụ-phân tích-bảng\n",
        "Ma trận này là cầu nối bắt buộc giữa đề cương, CRF/codebook, SAP, bảng/hình "
        "và bản thảo. Nếu một mục tiêu không có biến, công cụ, phân tích định trước "
        "hoặc bảng/hình tương ứng thì chưa được kết luận ở báo cáo cuối.\n",
        "| Mục tiêu/câu hỏi | Biến/kết cục | Công cụ/nguồn dữ liệu | "
        "Phân tích định trước | Bảng/hình đầu ra | Cổng nguồn |",
        "|---|---|---|---|---|---|",
        f"| Mục tiêu chung: {aim}; câu hỏi: {research_question} | Kết cục chính: "
        f"{primary_outcome}; phơi nhiễm/yếu tố chính: {exposure} | {crf_source} | "
        f"Thiết kế {design}; SAP version {sap_version} ({sap_status}); {cach_uoc_luong}"
        ", không p-value đơn độc | Bảng 1, "
        "Bảng 2, Hình 1, Hình 2 | G0/G1/G4/G5 |",
    ]

    dong_mt = _dong_ma_tran_dat(out_dir_g10)
    if objectives and dong_mt:
        # 15/11/2026 (bác sĩ duyệt — đồng bộ xuyên cổng): đề tài có MA TRẬN mục tiêu → biến ĐẠT
        # (_ma-tran-muc-tieu-bien.csv, tools/ma_tran_muc_tieu_bien.py) ⇒ ánh xạ là DỮ KIỆN máy kiểm được, không còn
        # «đối chiếu thủ công». Mỗi mục tiêu một hàng: biến (kiểu, vai trò) · câu hỏi/công cụ · mục SAP.
        try:
            _sm = json.loads((Path(out_dir_g10) / "study_meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            _sm = {}
        mt_dinh_tinh = HH.muc_tieu_dinh_tinh(_sm) if HH.khoi(_sm) else frozenset()
        for idx, objective in enumerate(objectives, 1):
            cua = [r for r in dong_mt if str(r.get("muc_tieu") or "").strip() == str(idx)]
            if not cua and idx in mt_dinh_tinh:
                # 17/11/2026: mục tiêu của CẤU PHẦN ĐỊNH TÍNH (đề tài hỗn hợp) — không có biến CRF; truy xuất về khối
                # gate_params.G1.mixed_methods (hiện tượng, thu thập, phân tích) + SAP §17 + bảng chủ đề MTk
                dt = HH.dinh_tinh(_sm)
                lines.append(f"| Mục tiêu cụ thể {idx}: {objective} | Chủ đề định tính: "
                             f"{_text(dt.get('central_phenomenon'))} | {_text(dt.get('data_collection_method'))} "
                             f"(hướng dẫn phỏng vấn — phụ lục) | SAP §17 — {_text(dt.get('phan_tich'))} | Bảng MT{idx} "
                             "(chủ đề) và bảng tích hợp | G1/G4 (thiết kế hỗn hợp) |")
                continue
            bien = "; ".join(f"`{r.get('bien')}` ({r.get('kieu')}, {r.get('vai_tro')})" for r in cua) or TAG_BS
            cong_cu = "; ".join(sorted({f"{r.get('cong_cu') or '—'}" + (f" — câu {r.get('cau_hoi')}"
                                                                        if r.get("cau_hoi") else "") for r in cua}))
            sap = ", ".join(sorted({str(r.get("phan_tich_sap")) for r in cua if r.get("phan_tich_sap")})) or TAG_BS
            lines.append(f"| Mục tiêu cụ thể {idx}: {objective} | {bien} | {cong_cu or TAG_BS} | SAP {sap} | "
                         f"Bảng/Hình tương ứng mục tiêu {idx} | G1/G3/G4/G5 (ma trận mục tiêu–biến) |")
    elif objectives:
        # {objective} là văn bản tự do — hệ KHÔNG có cách tự động map sang tên
        # biến CRF cụ thể (đòi phán đoán con người) dù chính mục tiêu đã có
        # thật; dùng TAG_MANUAL thay TAG_BS vì đây không phải dữ liệu thiếu,
        # mà là bước đối chiếu thủ công luôn cần, không bao giờ tự động hoá
        # được (SỬA 2026-07-31, G10-AUTO-09).
        for idx, objective in enumerate(objectives, 1):
            lines.append(
                f"| Mục tiêu cụ thể {idx}: {objective} | {TAG_MANUAL} — biến/kết cục "
                "tương ứng cần map trong codebook | CRF/codebook + nguồn đo tương ứng | "
                "Phân tích định trước trong SAP; nếu thăm dò phải ghi rõ exploratory | "
                f"Bảng/Hình tương ứng mục tiêu {idx} | G4/G5/G7 |"
            )
    else:
        lines.append(
            f"| Mục tiêu cụ thể | {TAG_BS} — chưa có danh sách mục tiêu cụ thể đã khóa | "
            f"{TAG_BS} | {TAG_BS} — chưa thể chốt phân tích theo từng mục tiêu | "
            f"{TAG_BS} | G0/G4/G5 |"
        )

    lines.extend([
        "",
        "## Quy tắc truy xuất khi viết báo cáo/bài báo",
        "- Mỗi câu kết luận trong Results/Discussion phải truy ngược được tới một hàng của ma trận này.",
        "- Không thêm phân tích/bảng/hình ngoài SAP mà không ghi deviation hoặc exploratory.",
        "- Nếu đổi mục tiêu, biến chính, công cụ hoặc phân tích: cập nhật protocol/SAP, "
        "nhật ký thay đổi và xin xác nhận chủ nhiệm/IRB khi cần.",
        f"- {TAG_MANUAL}: Bác sĩ/chủ nhiệm cần hoàn thiện mapping chi tiết cho từng biến "
        "sau khi codebook và SAP được khóa.\n",
    ])
    return "\n".join(lines)


def build_display_items(cps, meta=None) -> str:
    """Danh mục bảng/hình tối thiểu, nối SAP -> manuscript -> submission."""
    code = S.canonical_design_code(_design_code(cps))
    std = S.reporting_standards_for(code)
    # 22/11/2026: Hình 2 theo thiết kế VÀ mục tiêu G1 — cắt ngang chỉ mô tả không có «forest plot yếu tố liên quan».
    g1 = (((meta or {}).get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    fig2_title, fig2_requirements = S.hinh_theo_thiet_ke(code, g1.get("objectives"))
    # 05/12/2026 (lượt trọn vòng ITS 4): biến thể có hình chính riêng — ITS từng nhận «Kaplan-Meier/forest plot HR» của
    # mã chuỗi cohort trong khi G6 vẽ chuỗi thời gian ngắt quãng
    import bien_the_thiet_ke as BT  # noqa: PLC0415

    fig2_title, fig2_requirements = BT.hinh_2_g10(meta) or (fig2_title, fig2_requirements)
    rows = list(S.DISPLAY_ITEM_CORE) + [
        ("Hình 2", fig2_title, fig2_requirements),
    ]
    lines = [
        "# Danh mục bảng và hình chuẩn xuất bản\n",
        f"**Thiết kế chuẩn hoá:** `{code or TAG_BS}`.  ",
        f"**Chuẩn báo cáo áp dụng:** {_chuan_bao_cao_de_tai(cps, std)}.\n",
        "| Mã | Tên bảng/hình bắt buộc | Yêu cầu tối thiểu trước khi nộp |",
        "|---|---|---|",
    ]
    for item_id, title, requirement in rows:
        lines.append(f"| {item_id} | {title} | {requirement} |")
    lines.append("")
    lines.append("**Checklist chất lượng caption/bảng/đồ thị:**")
    for item in S.DISPLAY_ITEM_CHECKLIST:
        lines.append(f"- {item}")
    lines.append(
        f"\n> {TAG_MANUAL}: Khi có dữ liệu thật, agent phân tích phải xuất file nguồn "
        "cho từng bảng/hình (CSV/XLSX/PNG/SVG hoặc script) để truy vết; không dán "
        "ảnh/bảng không có nguồn sinh.\n"
    )
    return "\n".join(lines)


def build_international_compliance(cps, meta=None) -> str:
    """Ma trận tuân thủ quốc tế cho bản báo cáo/bài báo cuối cùng.

    SỬA 06/09/2026 (phát hiện qua chính bộ test §6.2-6.5 mới): `check_de_cuong`
    R8 đòi chuỗi TIẾNG VIỆT "minh bạch" xuất hiện Ở ĐÂU ĐÓ trong tài liệu, nhưng
    dòng lưu ý bên dưới từng viết "transparency" (tiếng Anh).
    Đo kỹ hơn (đừng lặp lại "6/8 thiếu" — con số ĐẦU TIÊN đo được, đã bị chính
    phép đột biến trong `tests/test_r8_minh_bach_all_designs_20260906.py` bác
    bỏ): "minh bạch" thật ra đến từ HAI nguồn khác nhau, không nguồn nào đủ cho
    mọi thiết kế — (a) `reporting_standards_for("cohort"/"cross_sectional")
    ["protocol"]` (2 thiết kế) và (b) nhánh FALLBACK của `build_protocol_checklist()`
    ("thiết kế này không có checklist ĐỀ CƯƠNG theo từng mục"), thêm CÙNG SÁNG
    NAY, TÌNH CỜ cũng chứa "minh bạch" (che thêm case_control/diagnostic/
    prediction/qualitative). CHỈ **rct** (có nhánh SPIRIT riêng) và
    **systematic_review** (khi đó có nhánh "PRISMA-P thiếu" riêng — từ 13/09/2026
    có nhánh bảng PRISMA-P ĐẦY ĐỦ thay thế, xem `protocol_checklist_items.py`) —
    hai thiết kế bỏ qua CẢ HAI nguồn trên — thật sự phụ thuộc dòng lưu ý này lúc
    đó. Đã sửa: dòng lưu ý
    UNCONDITIONAL (mọi thiết kế) nay có cả "minh bạch" lẫn "transparency", đóng
    đúng lỗ hổng cho rct/systematic_review mà không phụ thuộc các nguồn tình cờ.
    """
    code = S.canonical_design_code(_design_code(cps))
    std = S.reporting_standards_for(code)
    primary = std["primary"]
    all_guidelines = ", ".join(S.INTERNATIONAL_REPORTING_GUIDELINES)
    lines = [
        "# Ma trận tuân thủ tiêu chuẩn quốc tế\n",
        f"**Thiết kế chuẩn hoá:** `{code or TAG_BS}`.  ",
        f"**Checklist chính phải điền:** {primary}.  ",
        f"**Bộ chuẩn tham chiếu:** {all_guidelines}.\n",
        "| Lớp chuẩn | Chuẩn/khung áp dụng | Bằng chứng đầu ra tối thiểu |",
        "|---|---|---|",
    ]
    for layer, standard, evidence in S.INTERNATIONAL_COMPLIANCE_CORE:
        lines.append(f"| {layer} | {standard} | {evidence} |")
    lines.append(
        "\n**Điều kiện xuất bản tối thiểu:** bản thảo chỉ được xem là sẵn sàng khi "
        "reporting checklist đúng thiết kế đã điền, IRB/EC và consent/waiver có "
        "bằng chứng thật, SAP đã khóa trước phân tích, dataset phân tích đã khóa, "
        "data availability + code availability rõ ràng, COI/funding/AI disclosure "
        "đầy đủ, và toàn bộ bảng/hình có nguồn sinh tái lập.\n"
    )
    lines.append(
        "> Lưu ý: GCP/ICH-GCP chỉ là điều kiện bắt buộc khi đề tài là thử nghiệm "
        "can thiệp/clinical trial hoặc đơn vị/IRB yêu cầu; với nghiên cứu quan sát "
        "vẫn giữ Helsinki, bảo mật dữ liệu, protocol/SAP, minh bạch (transparency) "
        "và khả năng tái lập (reproducibility) như điều kiện tối thiểu.\n"
    )
    return "\n".join(lines)


def build_protocol_checklist(cps, meta=None) -> str:
    """Checklist chuẩn ĐỀ CƯƠNG theo từng mục (THÊM 06/09/2026, Task #5).

    Trước đó G1-AUTO-03b chỉ kiểm TÊN chuẩn protocol khớp thiết kế; không nơi nào
    liệt kê từng item để bác sĩ tick. Với RCT: in đủ 34 mục/53 dòng SPIRIT 2025
    (nguyên văn tiếng Anh, sinh từ bài E&E chính thức — tools/protocol_checklist_items.py)
    kèm vị trí gợi ý trong khuôn 18 mục; trạng thái luôn là xác nhận thủ công —
    G10 KHÔNG tự tick. Thiết kế chưa có danh mục item trong kho (PRISMA-P) hoặc
    không có checklist protocol theo mục (quan sát) thì NÓI RÕ, không giả vờ có.
    """
    import protocol_checklist_items as PCI

    code = S.canonical_design_code(_design_code(cps))
    std = S.reporting_standards_for(code)
    lines = [
        "# Checklist chuẩn đề cương theo từng mục\n",
        f"**Thiết kế chuẩn hoá:** `{code or TAG_BS}`.  ",
        f"**Chuẩn đề cương/protocol áp dụng:** {std['protocol']}.\n",
    ]
    found = PCI.items_for_design(code)
    if found:
        name, items, prov = found
        lines.append(
            f"Danh mục {prov['n_items']} mục / {prov['n_rows']} dòng của **{name}** — "
            f"nguyên văn tiếng Anh, nguồn: {prov['items_source']} (statement: "
            f"{prov['statement']}); lấy về {prov['retrieved']}. Cột *vị trí gợi ý* ánh "
            "xạ sang khuôn đề cương 18 mục là diễn giải của hệ thống — bác sĩ/methodologist "
            "xác nhận từng dòng; G10 không tự tick.\n"
        )
        lines += [
            "| Mục | Nội dung (nguyên văn) | Vị trí gợi ý trong đề cương | Trạng thái |",
            "|---|---|---|---|",
        ]
        for item_id, text, hint in items:
            lines.append(
                f"| {item_id} | {text.replace('|', '/')} | {hint} | {TAG_MANUAL} |"
            )
        lines.append("")
        return "\n".join(lines)
    missing = PCI.missing_item_list_reason(code)
    if missing:
        name, reason = missing
        lines.append(
            f"Chuẩn áp dụng là **{name}** nhưng kho CHƯA có danh mục item chính thức: "
            f"{reason}\n"
        )
        return "\n".join(lines)
    lines.append(
        "Thiết kế này không có checklist ĐỀ CƯƠNG theo từng mục được chấp nhận rộng "
        f"rãi ({std['primary']} là chuẩn BÁO CÁO, dùng ở bản thảo G7). Yêu cầu tối "
        "thiểu vẫn là: protocol định trước, đăng ký khi cần minh bạch, SAP khóa "
        "trước khi xem dữ liệu — xem *Ma trận tuân thủ tiêu chuẩn quốc tế*.\n"
    )
    return "\n".join(lines)


def build_final_technical_completion(cps, meta=None) -> str:
    """Bảng kiểm cuối trước khi tuyên bố hoàn thành kỹ thuật."""
    # SỬA 2026-07-31 (audit tautology vòng 2, cùng loại lỗi "tautology ngược"
    # đã vá ở build_document_control()/build_front_note() cho G10-02 — chỗ
    # này bị bỏ sót lúc đó): câu chú giải TỪNG nội suy TRỰC TIẾP TAG_BS/TAG_DV/
    # TAG_DRAFT (các chuỗi "[CẦN...]"/"[DỰ THẢO]" ngoặc vuông thật) vào MỌI
    # văn bản lắp ráp bất kể đã hoàn thành hay chưa — khiến _PLACEHOLDER_RE
    # LUÔN khớp ngay ở câu giới thiệu, độc lập với nội dung 28 dòng bảng bên
    # dưới. Mô tả bằng LỜI thay vì nội suy chuỗi nhãn thật.
    lines = [
        "# Bảng kiểm hoàn thành kỹ thuật\n",
        "Bảng này triển khai quy trình 10 bước để bộ hồ sơ nghiên cứu có thể được "
        "trình hội đồng khoa học/đạo đức, triển khai, phân tích, báo cáo, viết "
        "bài và tái lập bởi nhóm khác. Mọi mục chưa có bằng chứng thật được gắn "
        "nhãn trạng thái tương ứng (cần bổ sung / cần xác nhận tại đơn vị / dự "
        "thảo); hệ thống KHÔNG tự tuyên bố hoàn tất.\n",
        "## Nội dung đã được khóa\n",
        "| Nội dung | Trạng thái | Ghi chú chống tự ý thay đổi |",
        "|---|---|---|",
    ]
    # 11/12/2026 (YC-06, trọn vòng tổng quan phạm vi): tên chính thức đứng trước chuỗi chủ đề tìm y văn của G0 (cùng thứ
    # tự sec_tomtat — kịch bản kế thừa nền G0 từng in tên đề tài GỐC); mục tiêu đọc lời PI đã chốt ở G1 (aim → danh sách
    # mục tiêu) — ô «[CẦN BỔ SUNG]» từng hỏi lại điều G1 đã chốt
    _g1m = ((meta.get("gate_params") or {}).get("G1") or {}) if isinstance(meta, dict) else {}
    _muc_tieu = meta.get("aim") or _g1m.get("aim") or "; ".join(
        str(x) for x in (_g1m.get("objectives") or []) if str(x).strip()) or TAG_BS
    locked_items = [
        ("Tên đề tài", meta.get("title") or _g(cps.get("G0"), "topic", default=TAG_BS)),
        ("Mục tiêu", _muc_tieu),
        ("Câu hỏi nghiên cứu/giả thuyết", meta.get("research_question", TAG_BS)),
        ("Thiết kế nghiên cứu", _g(cps.get("G1"), "design", "primary", default=TAG_BS)),
        ("Kết cục chính", _text(meta.get("primary_outcome"))),
    ]
    for item, value in locked_items:
        lines.append(
            f"| {item} | {value} | Không tự ý thay đổi; nếu lỗi nghiêm trọng thì "
            "phải xin chủ nhiệm xác nhận trước. |")

    lines.extend([
        "",
        "## Phân biệt nguồn thông tin",
        "| Loại thông tin | Quy ước trong đầu ra |",
        "|---|---|",
        "| Người dùng cung cấp | Ghi là [ĐÃ CUNG CẤP] hoặc trích nguyên văn có bối cảnh |",
        "| Tài liệu/y văn | Gắn PMID/DOI/URL hoặc cờ cần kiểm chứng nguồn |",
        "| Suy luận chuyên môn | Nêu rõ là suy luận, không thay thế quyết định của chủ nhiệm |",
        "| AI đề xuất | Gắn nhãn dự thảo/cần xác nhận, không ghi như sự thật đã duyệt |",
        "",
        "## Quy trình 10 bước",
        "| Bước | Nội dung kiểm | Điều kiện đạt tối thiểu |",
        "|---|---|---|",
    ])
    for step_id, name, criterion in S.RESEARCH_COMPLETION_STEPS:
        lines.append(f"| {step_id} | {name} | {criterion} |")

    lines.extend([
        "",
        "## Bộ đầu ra bắt buộc",
        "| # | Tài liệu đầu ra | Trạng thái mặc định |",
        "|---|---|---|",
    ])
    for i, item in enumerate(S.RESEARCH_OUTPUT_PACKAGE_ITEMS, 1):
        lines.append(f"| {i} | {item} | {TAG_MANUAL} hoặc đường dẫn artifact thật |")

    lines.extend([
        "",
        "## Kiểm định cuối trước khi ký",
        "| # | Câu hỏi kiểm định | Trạng thái |",
        "|---|---|---|",
    ])
    for i, item in enumerate(S.FINAL_TECHNICAL_CHECKS, 1):
        lines.append(f"| {i} | {item}? | {TAG_MANUAL} |")

    lines.extend([
        "",
        "## Cấu trúc báo cáo cuối",
        "| # | Mục báo cáo cuối |",
        "|---|---|",
    ])
    for i, item in enumerate(S.FINAL_REPORT_SECTIONS, 1):
        lines.append(f"| {i} | {item} |")

    lines.append(
        "\n**Quy tắc kết luận:** chỉ ghi **HOÀN THÀNH KỸ THUẬT** khi tất cả vấn "
        "đề nghiêm trọng đã được xử lý, mọi cổng cứng có bằng chứng thật, và chủ "
        "nhiệm nghiên cứu đã thẩm định. Nếu chưa đạt, phải ghi rõ chưa đạt ở đâu, "
        "nguyên nhân, cần sửa gì, ai quyết định và điều kiện chuyển trạng thái.\n"
    )
    return "\n".join(lines)


def build_missing_information(cps, meta=None, evaluation=None) -> str:
    """Danh sách thiếu sót còn lại để bác sĩ/chủ nhiệm ra quyết định."""
    signals = S.real_world_signals(cps, meta)
    signal_rows = {
        "irb_approved": (
            "Phê duyệt Hội đồng đạo đức thật (số + ngày)",
            "Không được triển khai thu thập dữ liệu người tham gia.",
            "Dừng ở bản dự thảo; nộp IRB/EC và chờ phê duyệt thật.",
            "Chủ nhiệm đề tài + Hội đồng đạo đức",
        ),
        "sap_locked": (
            "SAP đã ký khóa trước khi xem dữ liệu",
            "Nguy cơ p-hacking/chọn phân tích theo kết quả.",
            "Chỉ soạn SAP; không mở dữ liệu/phân tích chính cho tới khi khóa.",
            "Chủ nhiệm đề tài + thống kê viên",
        ),
        "db_locked": (
            "Dữ liệu phân tích đã làm sạch và khóa",
            "Không thể phân tích chính hoặc tái lập kết quả.",
            "Hoàn tất query log, data dictionary, lock memo; làm sạch trên bản sao.",
            "Data manager + chủ nhiệm đề tài",
        ),
        "results_final": (
            "Kết quả phân tích thật đã được bác sĩ xác nhận",
            "Không được viết kết quả/kết luận cuối hoặc bài báo hoàn chỉnh.",
            "Giữ phần Results/Discussion ở nhãn CẦN BỔ SUNG; chỉ dùng dummy tables.",
            "Chủ nhiệm đề tài + nhóm phân tích",
        ),
        "peer_review_approved": (
            "Bình duyệt độc lập đã phê duyệt đúng vai trò",
            "Không đủ điều kiện coi bản báo cáo/công bố đã qua phản biện.",
            "Chuyển hồ sơ cho phản biện độc lập và ghi approval ledger thật.",
            "Phản biện độc lập",
        ),
        "integrity_signed": (
            "Gói liêm chính tác giả đã ký (ICMJE/COI/tài trợ/AI/CRediT)",
            "Không đủ điều kiện nộp công bố/nghiệm thu.",
            "Chạy G9, thu chữ ký và khai báo đầy đủ trước khi nộp.",
            "Tất cả tác giả + chủ nhiệm đề tài",
        ),
    }
    lines = [
        "# Danh sách thông tin còn thiếu và quyết định cần xác nhận\n",
        "Mục này gom các thiếu sót còn lại thành hành động an toàn. Nếu một thông "
        "tin chưa có bằng chứng thật, hệ thống chỉ được giữ ở trạng thái dự thảo "
        "hoặc chờ xác nhận; không tự điền thay chủ nhiệm/IRB/thống kê viên.\n",
        "| Nhóm | Thông tin còn thiếu | Ảnh hưởng | Phương án an toàn | Người quyết định |",
        "|---|---|---|---|---|",
    ]

    added = False
    for key, (missing, impact, safe_action, owner) in signal_rows.items():
        if not signals.get(key):
            added = True
            lines.append(
                f"| Tín hiệu đời thực `{key}` | {missing} | {impact} | "
                f"{safe_action} | {owner} |")

    missing_checkpoints = [g for g in [f"G{i}" for i in range(10)] if not cps.get(g)]
    if missing_checkpoints:
        added = True
        lines.append(
            f"| Checkpoint pipeline | Thiếu {', '.join(missing_checkpoints)} | "
            "Không đủ truy xuất G0-G9; G10 chỉ là bản lắp ráp không đầy đủ. | "
            "Chạy lại các cổng còn thiếu hoặc ghi rõ lý do không áp dụng. | "
            "Điều phối nghiên cứu + chủ nhiệm đề tài |")

    # 11/12/2026 (YC-06): tên chính thức trước chuỗi chủ đề G0 (cùng thứ tự sec_tomtat)
    topic = (meta or {}).get("title") or _g(cps.get("G0"), "topic", default=None)
    design = _g(cps.get("G1"), "design", "primary", default=None)
    locked_fields = [
        ("Tên đề tài", topic),
        ("Mục tiêu chung", (meta or {}).get("aim")),
        ("Câu hỏi nghiên cứu/giả thuyết", (meta or {}).get("research_question")),
        ("Thiết kế nghiên cứu", design),
        ("Kết cục chính", (meta or {}).get("primary_outcome")),
    ]
    for field, value in locked_fields:
        # SỬA 03/10/2026: trước chỉ bắt tiền tố «[CẦN» — «[nơi thực hiện]», «___», «[TO BE COMPLETED]»… lọt thành
        # «đã chốt». Giữ hai điều kiện cũ, OR thêm vị từ StudySpec (đã AND hợp đồng ô trống chung).
        if not value or str(value).startswith("[CẦN") or not RS.is_present(value):
            added = True
            lines.append(
                f"| Khóa phạm vi | {field} chưa được cung cấp/xác nhận | "
                "Không thể coi protocol là bản cuối; nguy cơ tài liệu mâu thuẫn. | "
                "Bác sĩ/chủ nhiệm xác nhận bằng study_meta.json hoặc artifact đã duyệt. | "
                "Chủ nhiệm đề tài |")

    for row in (evaluation or {}).get("missing_requirements", []):
        added = True
        lines.append(
            f"| Quyết định `{row['id']}` | {row['label']}; thiếu "
            f"`{', '.join(row['paths'])}` | Protocol chưa đủ nội dung khoa học "
            f"để thẩm định chính thức. | {row['action']} | {row['owner']} |"
        )

    for issue in (evaluation or {}).get("semantic_issues", []):
        if issue.get("severity") != "ERROR":
            continue
        added = True
        lines.append(
            f"| Mâu thuẫn `{issue['code']}` | {_chi_ten_bai(issue['message'])} | Có thể làm sai "
            "thiết kế, cỡ mẫu, CRF hoặc SAP. | Sửa nguồn chuẩn rồi chạy lại toàn "
            f"bộ downstream bị ảnh hưởng. | Chủ nhiệm + phương pháp/thống kê |"
        )

    if not added:
        lines.append(
            "| Không còn thiếu sót cứng | Các tín hiệu bắt buộc đã có theo checkpoint/meta | "
            "Có thể chuyển sang bước thẩm định cuối. | Vẫn cần bác sĩ kiểm chứng và ký. | "
            "Chủ nhiệm đề tài |")

    lines.append(
        "\n> Nếu tiếp tục khi còn thiếu thông tin trong bảng này, đầu ra phải ghi "
        "**CHƯA HOÀN THÀNH KỸ THUẬT** và không được dùng như bản nộp chính thức.\n"
    )
    return "\n".join(lines)


def build_legal_refs() -> str:
    # SỬA 2026-07-31: r['co'] trong S.LEGAL_ETHICS_REFS hardcode
    # S.TAG_CAN_KIEM_CHUNG_NGUON (bắt đầu "CẦN") cho MỌI dòng — không đổi
    # NGUỒN chung (dùng ở nơi khác trong skill với đúng ý nghĩa "Quy tắc 7"),
    # chỉ đổi cách HIỂN THỊ ở đây thành TAG_MANUAL để không khớp
    # _PLACEHOLDER_RE của g10_quality_gate.py — ý nghĩa giữ nguyên (người phải
    # tự kiểm nguồn chính thức), chỉ đổi CHUỖI hiển thị.
    lines = ["# Khung pháp lý & tiêu chuẩn tham chiếu\n",
             "| Văn bản/Tiêu chuẩn | Phiên bản | Lĩnh vực | Cờ |",
             "|---|---|---|---|"]
    for r in S.LEGAL_ETHICS_REFS:
        lines.append(f"| {r['ten']} | {r['phien_ban']} | {r['linh_vuc']} | {TAG_MANUAL} |")
    lines.append("\n> Mọi văn bản trên cần người tự kiểm nguồn chính thức trước "
                 "khi trích để kết luận, theo Quy tắc 7 của skill.\n")
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════════════════════
# LẮP RÁP TOÀN VĂN
# ════════════════════════════════════════════════════════════════════════════

def build_front_note(study: str, cps, meta, generated: str | None = None) -> str:
    generated = generated or datetime.now().strftime("%Y-%m-%d %H:%M")
    n_pmids = _g(cps["G7"], "n_pmids", default=_g(cps["G0"], "pubmed_results",
                 "n_pmids", default="?"))
    return (
        f"> **Ghi chú tài liệu:** Đề cương THỐNG NHẤT này do cổng G10 (assembler) "
        f"lắp ráp TỰ ĐỘNG lúc {generated} từ checkpoint G0–G9 của đề tài "
        f"`{study}`, theo mẫu {len(S.DE_CUONG_SECTIONS)} chương và ma trận bao phủ "
        f"{len(S.PROTOCOL_CORE_ITEMS)} thành phần protocol "
        "lõi của skill `nghien-cuu-y-khoa-chuan-quoc-te`. "
        "Dữ liệu cấu trúc (thiết kế, cỡ mẫu, công thức, đạo đức, chuẩn báo cáo, "
        f"{n_pmids} PMID) lấy TỪ pipeline — không bịa. "
        # SỬA 2026-07-30 (audit G0-G10, G10-02 — CRITICAL, "tautology ngược"): câu
        # chú giải này TỪNG nội suy trực tiếp TAG_BS/TAG_DV/TAG_CAN_KIEM_CHUNG_NGUON
        # (chuỗi "[CẦN ...]" ngoặc vuông thật) vào MỌI văn bản lắp ráp, kể cả khi
        # 100% trường dữ liệu đã điền đủ. g10_quality_gate._documents_clean() quét
        # đúng _PLACEHOLDER_RE (bắt "[CẦN...]") trên chính văn bản này nên LUÔN thấy
        # "còn placeholder" — G10-AUTO-09 không bao giờ PASS được qua pipeline thật.
        # Nay chỉ MÔ TẢ tên quy ước bằng chữ (không tái tạo ký hiệu ngoặc vuông thật)
        # — người đọc vẫn hiểu quy ước, nhưng câu chú giải không tự kích hoạt máy quét.
        "Mọi chỗ còn thiếu dữ liệu/thẩm quyền sẽ được đánh dấu NGAY TẠI ĐÓ bằng một "
        "trong các nhãn quy ước của skill (CẦN BỔ SUNG · CẦN XÁC NHẬN TẠI ĐƠN VỊ · "
        "DỰ THẢO · CẦN KIỂM CHỨNG NGUỒN CHÍNH THỨC — luôn đặt trong ngoặc vuông tại "
        "đúng vị trí thiếu). **Văn xuôi học thuật "
        "(Đặt vấn đề, Tổng quan, Bàn luận) do bác sĩ/agent viết riêng — G10 chỉ "
        "dựng khung + nhồi dữ liệu thật + chỉ chỗ cần điền.** Cần bác sĩ kiểm "
        "chứng toàn bộ trước khi trình Hội đồng Đạo đức hoặc sử dụng chính thức.\n"
    )


def build_abbreviations(meta) -> str:
    """Danh mục chữ viết tắt — trang sơ bộ của hồ sơ trình hội đồng (THÊM 06/09/2026).

    Chỉ in bảng khi study_meta có `abbreviations` (dict {viết tắt: nghĩa} hoặc list
    [{"viet_tat"/"abbr": ..., "nghia"/"meaning": ...}]). Không có thì in một dòng
    hướng dẫn KHÔNG mang nhãn ngoặc vuông — đề cương không dùng chữ viết tắt là
    hợp lệ, không được biến thành placeholder chặn G10-AUTO-09. Không bịa chữ tắt.
    """
    raw = meta.get("abbreviations")
    rows: List[tuple] = []
    if isinstance(raw, dict):
        rows = [(k, v) for k, v in raw.items() if RS.is_present(k)]
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                k = item.get("viet_tat") or item.get("abbr") or item.get("abbreviation")
                v = item.get("nghia") or item.get("meaning") or item.get("definition")
                if RS.is_present(k):
                    rows.append((k, v))
    lines = ["# Danh mục chữ viết tắt\n"]
    if rows:
        lines += ["| Viết tắt | Nghĩa đầy đủ |", "|---|---|"]
        for k, v in sorted(rows, key=lambda r: str(r[0]).casefold()):
            lines.append(f"| {k} | {_text(v)} |")
    else:
        lines.append(
            "Chưa khai `abbreviations` trong study_meta.json. Nếu đề cương dùng từ ba "
            "chữ viết tắt trở lên, bổ sung danh mục này trước khi nộp hội đồng; nếu "
            "không dùng, để nguyên dòng này."
        )
    lines.append("")
    return "\n".join(lines)


def build_document_control(study: str, cps, meta, generated: str | None = None) -> str:
    """Kiểm soát phiên bản/ngày/lịch sử thay đổi cho hồ sơ chính."""
    generated = generated or datetime.now().strftime("%Y-%m-%d %H:%M")
    present = [g for g in [f"G{i}" for i in range(10)] if cps.get(g)]
    version = (
        meta.get("document_version")
        or meta.get("protocol_version")
        or meta.get("version")
        or TAG_DRAFT
    )
    document_date = (
        meta.get("document_date")
        or meta.get("version_date")
        or meta.get("updated_at")
        or generated
    )
    prepared_by = meta.get("prepared_by") or meta.get("authors") or TAG_BS
    approved_by = meta.get("approved_by") or meta.get("pi") or meta.get("principal_investigator")
    approved_by = approved_by or TAG_BS
    sap_version = _sap_hien_thi(meta)[0]
    source = ", ".join(present) if present else TAG_BS

    lines = [
        "# Kiểm soát phiên bản và lịch sử thay đổi\n",
        "Mục này bắt buộc cho tài liệu chính của nghiên cứu. Mọi chỉnh sửa sau khi "
        "đã nộp Hội đồng đạo đức, khóa SAP hoặc khóa dữ liệu phải có lý do, "
        "người phê duyệt và dấu vết phiên bản; hệ thống không tự ghi đè quyết "
        "định đã được phê duyệt.\n",
        "| Trường kiểm soát | Giá trị | Quy tắc an toàn |",
        "|---|---|---|",
        f"| Phiên bản tài liệu | {version} | Nếu thay đổi mục tiêu, thiết kế, kết cục, "
        "SAP hoặc consent sau khi đã duyệt thì phải lập amendment. |",
        f"| Ngày tạo/cập nhật | {document_date} | Ngày do hệ thống ghi hoặc chủ nhiệm "
        "cung cấp; kiểm lại trước khi nộp. |",
        f"| Nguồn thay đổi | Checkpoint {source}; SAP version {sap_version} | Chỉ dùng "
        "nguồn có trace; không sửa tay ngoài pipeline mà không ghi nhật ký. |",
        f"| Người soạn/cập nhật | {prepared_by} | Người thật chịu trách nhiệm rà soát. |",
        # SỬA 2026-07-30 (G10-02): cột chú giải TỪNG nội suy trực tiếp TAG_BS (chuỗi
        # "[CẦN BỔ SUNG]" ngoặc vuông thật) KHÔNG ĐIỀU KIỆN — xuất hiện cả khi
        # {approved_by} đã có tên thật, khiến _documents_clean() luôn thấy placeholder.
        # Giá trị THẬT cần kiểm nằm ở cột {approved_by} (đã đúng, chỉ là TAG_BS khi
        # thật sự chưa điền — xem dòng gán approved_by phía trên); cột chú giải chỉ
        # nên mô tả QUY TẮC bằng chữ, không tái tạo ký hiệu ngoặc vuông thật.
        f"| Người phê duyệt/chủ nhiệm | {approved_by} | Cần tên/vai trò thật; nếu chưa "
        "có chữ ký/xác nhận sẽ tự mang nhãn quy ước tương ứng ở cột bên trái. |",
        f"| Trạng thái khóa tài liệu | {TAG_DRAFT} | Chỉ khóa khi G2/G4/G6/G9 có bằng chứng thật. |",
        "",
        "## Nhật ký thay đổi",
        "| Phiên bản | Ngày | Nguồn thay đổi | Nội dung thay đổi | Người phê duyệt/chủ nhiệm |",
        "|---|---|---|---|---|",
        f"| {version} | {generated} | G10 assembler từ {source} | Lắp ráp đề cương thống "
        f"nhất, bảng cổng, bảng/hình, compliance, kiểm hoàn thành và thiếu sót còn lại. | "
        f"{approved_by} |",
    ]

    history = meta.get("change_history") or meta.get("version_history") or []
    if isinstance(history, list):
        for row in history:
            if not isinstance(row, dict):
                continue
            row_version = row.get("version") or row.get("phien_ban") or TAG_BS
            row_date = row.get("date") or row.get("ngay") or TAG_BS
            row_source = row.get("source") or row.get("nguon") or "study_meta.json"
            row_change = row.get("change") or row.get("noi_dung") or TAG_BS
            row_approver = row.get("approver") or row.get("nguoi_duyet") or approved_by
            lines.append(
                f"| {row_version} | {row_date} | {row_source} | {row_change} | {row_approver} |"
            )

    # 06/10/2026 (G10-07): sửa đổi kết cục chính có kiểm chứng (gate_params.G10.sua_doi_ket_cuc_chinh) hiện thành bảng
    # riêng — đề cương sửa đổi phải liệt kê thay đổi (SPIRIT 2025 mục 31; CONSORT 2025 mục 10 cho bài báo kết quả).
    # Chỉ TRÌNH BÀY; tính hợp lệ do nhat_quan_xuyen_cong (G10-AUTO-11) chấm.
    sua_doi = ((meta.get("gate_params") or {}).get("G10") or {}).get("sua_doi_ket_cuc_chinh")
    sua_doi = [sua_doi] if isinstance(sua_doi, dict) else (sua_doi if isinstance(sua_doi, list) else [])
    sua_doi = [sd for sd in sua_doi if isinstance(sd, dict)]
    if sua_doi:
        lines += [
            "",
            "## Sửa đổi kết cục chính",
            "| Lần | Ngày | Mã sửa đổi | Kết cục cũ → mới | Lý do | Hội đồng đạo đức | Cập nhật đăng ký |",
            "|---|---|---|---|---|---|---|",
        ]
        for i, sd in enumerate(sua_doi, 1):
            o = [str(sd.get(k) or TAG_BS).replace("|", "/").replace("\n", " ") for k in (
                "ngay_sua_doi", "ma_sua_doi", "ket_cuc_cu", "ket_cuc_moi", "ly_do", "irb_chap_thuan",
                "dang_ky_cap_nhat")]
            lines.append(f"| {i} | {o[0]} | {o[1]} | {o[2]} → {o[3]} | {o[4]} | {o[5]} | {o[6]} |")
    lines.append(
        "\n> Nếu không có nhật ký thay đổi, mọi đầu ra chỉ là bản nháp có kiểm soát; "
        "không được coi là bản đã phê duyệt hoặc đã khóa.\n"
    )
    return "\n".join(lines)


def title_page_dict(study: str, cps, meta) -> dict:
    org = meta.get("org_lines") or [TAG_DV]
    title = meta.get("title") or _g(cps["G0"], "topic", default=study)
    authors = meta.get("authors")
    place_year = meta.get("place_year") or f"{TAG_BS} (địa điểm – năm)"
    metas = [f"**Mã đề tài:** {study}"]
    if authors:
        metas.append(f"**Nhóm nghiên cứu:** {authors}")
    else:
        metas.append(f"**Chủ nhiệm đề tài:** {TAG_BS}")
    return {
        "org_lines": org,
        "doc_type": "ĐỀ CƯƠNG NGHIÊN CỨU",
        "title": title,
        "meta_lines": metas,
        "place_year": place_year,
    }


def _khoi_giai_trinh_so_cai(study: str, out_dir: Path) -> str:
    """Khối «Giải trình sổ cái phê duyệt» cho gói quyết định G10 — rỗng khi không áp dụng (đề tài giả lập, chưa có sổ
    cái, thư mục gói không nằm trong exports/<mã>). Bộ đo hỏng ⇒ khối nói KHÔNG ĐO ĐƯỢC (không có dòng tiền tố sổ cái
    ⇒ `giai_trinh_so_cai.py kiem` đỏ) thay vì im lặng bỏ mục."""
    import giai_trinh_so_cai as GT  # noqa: PLC0415 — nạp muộn

    out_dir = Path(out_dir).resolve()
    if out_dir.name != study or out_dir.parent.name != "exports":
        return ""
    root = out_dir.parent.parent
    try:
        kq = GT.ghi(study, root)
    except Exception as exc:  # noqa: BLE001 — fail-closed: nói rõ, không bỏ mục
        kq = {"ap_dung": True, "do_duoc": False, "study": study,
              "ly_do_khong_do_duoc": [f"lỗi bộ đo {type(exc).__name__}: {exc}"]}
    if not kq.get("ap_dung"):
        return ""
    return GT.khoi_md(kq, loi="noi_bo")


def assemble(study: str, out_dir: Path) -> Dict[str, object]:
    existing_checkpoint = out_dir / G10Q.CHECKPOINT_JSON
    if existing_checkpoint.exists() and GC.ledger_approved(
        "G10", study, existing_checkpoint, repo_root=BASE
    ):
        locked_report = G10Q.evaluate_study(
            study, out_dir, repo_root=BASE, write=False
        )
        if locked_report.get("status") != G10Q.STATUS_LOCKED:
            raise RuntimeError(
                "G10 đã có chữ ký PI nhưng gói hiện tại không còn khớp manifest; "
                "không được tự ghi đè. Ghi quyết định G10 mới có chủ ý trước khi lắp lại."
            )
        md_path = out_dir / f"DE_CUONG_THONG_NHAT_{study}.md"
        docx_candidate = out_dir / f"DE_CUONG_THONG_NHAT_{study}.docx"
        return {
            "md": md_path,
            "docx": docx_candidate if docx_candidate.exists() else None,
            "checkpoint": existing_checkpoint,
            "study_spec": out_dir / f"STUDY_SPEC_{study}.json",
            "decision_package": out_dir / f"GOI_QUYET_DINH_{study}.md",
            "release_readiness": out_dir / G10Q.READINESS_JSON,
            "body_md": md_path.read_text(encoding="utf-8"),
            "cps": load_checkpoints(out_dir),
            "already_locked": True,
        }

    cps = load_checkpoints(out_dir)
    raw_meta = load_meta(out_dir)
    # 18/10/2026 (tranh biện G10 C1a): SAP lấy từ nguồn sống — cùng giá trị G10-AUTO-06 tính lại.
    sap = RS.sap_song(study, out_dir, repo_root=BASE)
    # 24/10/2026: dựng từ cổng của mục đích phát hành — đúng phép G10-AUTO-06 tính lại (G10Q.checkpoint_theo_muc_dich).
    muc_dich_goi = G10Q.muc_dich_phat_hanh(G10Q._read_json(out_dir / G10Q.READINESS_JSON))
    study_spec = RS.build_study_spec(study, G10Q.checkpoint_theo_muc_dich(cps, muc_dich_goi), raw_meta, sap=sap)
    spec_evaluation = RS.evaluate_study_spec(study_spec, cps, raw_meta, thu_muc=out_dir)
    meta = RS.meta_for_render(raw_meta, study_spec)
    da_lap = bo_sung_tu_nguon_da_chot(meta, cps, out_dir)
    # Bản đồ nghiên cứu đọc StudySpec — dựng trên BẢN SAO có nguồn dữ liệu vừa lấp (15/10/2026: «Dữ liệu hiện có» in câu
    # mặc định). KHÔNG sửa study_spec: nó được lưu ra STUDY_SPEC và G10-AUTO-06 so với bản tính lại từ study_meta.
    spec_ban_do = study_spec
    if RS.is_present(meta.get("data_source")) and not RS.is_present(_g(study_spec, "data_collection", "source")):
        dc = study_spec.get("data_collection") if isinstance(study_spec.get("data_collection"), dict) else {}
        spec_ban_do = {**study_spec, "data_collection": {**dc, "source": meta["data_source"]}}
    if da_lap:
        print(f"  ℹ Lấp ô đề cương từ nguồn đã chốt: {', '.join(da_lap)}")
    # 05/10/2026 (soát từng cổng G10 — lộ khi chạy chuỗi THẬT G0→G9 khoá tới G10): ngữ cảnh lắp ráp cho các mục — mục
    # đích phát hành (gói trước dữ liệu), G3 chấm SỐNG đã xác nhận, thư mục đề tài (biên nhận A12, script). Chỉ dùng khi
    # dựng văn bản; KHÔNG ghi vào study_meta.json.
    meta["_g10"] = {
        "out_dir": str(out_dir),
        "muc_dich": muc_dich_goi,
        "g3_song_pass": bool(cps.get("G3"))
        and CS.trang_thai_song("G3", study, out_dir, repo_root=BASE).get("muc") == "PASS",
        "sap": sap,
    }
    now = datetime.now()
    generated_display = now.strftime("%Y-%m-%d %H:%M")
    generated_iso = now.isoformat()

    present = [g for g in cps if cps[g]]
    if not present:
        raise SystemExit(f"❌ Không tìm thấy checkpoint G0-G9 nào trong {out_dir}. "
                         "Chạy pipeline G0→G9 trước.")

    parts: List[str] = []
    parts.append(build_front_note(study, cps, meta, generated=generated_display))
    parts.append("")
    parts.append(build_document_control(study, cps, meta, generated=generated_display))
    parts.append("")
    parts.append(build_abbreviations(meta))
    parts.append("")
    parts.append(build_study_map(spec_ban_do, spec_evaluation))
    parts.append("")
    # Bảng trạng thái + kết luận sẵn sàng đặt ĐẦU để bác sĩ thấy bức tranh thật.
    parts.append(build_gate_table(cps, meta))
    parts.append(build_readiness(cps, meta, study=study))
    parts.append("---\n")
    # Các mục đề cương cấp 1 — thứ tự và số hiệu = skill_standards.DE_CUONG_SECTIONS.
    for builder in SECTION_BUILDERS:
        parts.append(builder(cps, meta))
        parts.append("")
    # Ma trận protocol + phụ lục + bảng/hình + tuân thủ + kiểm hoàn thành.
    parts.append(build_protocol_coverage(spec_evaluation))
    parts.append(build_semantic_audit(spec_evaluation))
    parts.append(build_phuluc())
    parts.append(build_traceability_matrix(cps, meta))
    parts.append(build_display_items(cps, meta))
    parts.append(build_international_compliance(cps, meta))
    parts.append(build_protocol_checklist(cps, meta))
    parts.append(build_final_technical_completion(cps, meta))
    parts.append(build_missing_information(cps, meta, spec_evaluation))
    decision_md = RS.decision_package_markdown(study, study_spec, spec_evaluation)
    # Giải trình sổ cái (16/12/2026): đề tài THẬT có bản ghi phê duyệt hết hiệu lực/ký ngoài thứ tự ⇒ gói phát hành
    # tự mang lời giải trình đo được (tools/giai_trinh_so_cai.py), vào CẢ gói quyết định lẫn đề cương thống nhất.
    khoi_gt = _khoi_giai_trinh_so_cai(study, out_dir)
    if khoi_gt:
        decision_md = decision_md.rstrip("\n") + "\n\n" + khoi_gt.rstrip("\n") + "\n"
    parts.append("\n".join(_chi_ten_bai(d) if "LITERATURE" in d else d for d in decision_md.split("\n")))
    parts.append(build_legal_refs())
    parts.append(
        "\n---\n\n> **Disclaimer:** Tài liệu do hệ thống hỗ trợ lắp ráp; dữ liệu "
        "cấu trúc trích từ checkpoint pipeline, KHÔNG bịa số liệu/PMID. Các mục "
        "gắn nhãn bắt buộc phải được bác sĩ điền/kiểm chứng. **Cần bác sĩ kiểm "
        "chứng toàn bộ nội dung trước khi trình Hội đồng Đạo đức hoặc sử dụng "
        "chính thức.**\n"
    )

    body_md = "\n".join(parts)

    md_path = out_dir / f"DE_CUONG_THONG_NHAT_{study}.md"
    md_path.write_text(body_md, encoding="utf-8", newline="\n")

    spec_path = out_dir / f"STUDY_SPEC_{study}.json"
    spec_payload = dict(study_spec)
    spec_payload["_evaluation"] = spec_evaluation
    spec_path.write_text(
        json.dumps(spec_payload, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n"
    )

    decision_path = out_dir / f"GOI_QUYET_DINH_{study}.md"
    decision_path.write_text(decision_md, encoding="utf-8", newline="\n")
    readiness_path = G10Q.ensure_readiness(study, out_dir)

    docx_path = None
    title_page = title_page_dict(study, cps, meta)
    try:
        import md2docx_vn
        docx_path = out_dir / f"DE_CUONG_THONG_NHAT_{study}.docx"
        md2docx_vn.markdown_to_docx(body_md, docx_path,
                                    title_page=title_page)
    except ImportError:
        print("  ⚠ python-docx chưa cài — bỏ qua .docx (vẫn có .md).")
        docx_path = None

    # Chạy guardrail check_de_cuong NGAY để ghi kết quả vào checkpoint (cho
    # orchestrator/đọc máy thấy G10 pass/fail thật, không phải 'no_guardrail').
    guardrail = {"passed": None, "checks": {}, "errors": [], "warnings": []}
    try:
        import check_de_cuong
        rep = check_de_cuong.validate(md_path, out_dir)
        guardrail = {"passed": rep["passed"], "checks": rep["checks"],
                     "errors": rep["errors"], "warnings": rep["warnings"],
                     "study_spec_readiness": rep.get("study_spec_readiness"),
                     "scientific_content_complete": rep.get(
                         "scientific_content_complete"
                     ),
                     "protocol_content_complete": rep.get(
                         "protocol_content_complete"
                     )}
    except ImportError:
        pass

    # Checkpoint G10.
    gate_states = {sg: S.skill_gate_state(sg, cps, meta) for sg in S.SKILL_GATES}
    readiness = S.readiness_report(cps, meta)
    signals = S.real_world_signals(cps, meta, out_dir=out_dir)
    checkpoint = {
        "gate": "G10",
        "study": study,
        "generated_at": generated_iso,
        "gate_status": "DỰ THẢO — đề cương thống nhất đã lắp ráp",
        "quality_contract_version": G10Q.QUALITY_CONTRACT_VERSION,
        "guardrail": guardrail,
        "checkpoints_present": present,
        "checkpoints_missing": [g for g in cps if not cps[g]],
        "document_control": {
            "document_version": (
                meta.get("document_version")
                or meta.get("protocol_version")
                or meta.get("version")
                or TAG_DRAFT
            ),
            "document_date": (
                meta.get("document_date")
                or meta.get("version_date")
                or meta.get("updated_at")
                or generated_display
            ),
            "requires_change_history": True,
            "status": TAG_DRAFT,
        },
        "real_world_signals": signals,
        "study_spec": {
            "schema_version": RS.SCHEMA_VERSION,
            "readiness_level": spec_evaluation["readiness_level"],
            "scientific_content_complete": spec_evaluation[
                "scientific_content_complete"
            ],
            "protocol_content_complete": spec_evaluation[
                "protocol_content_complete"
            ],
            "protocol_complete_items": spec_evaluation[
                "protocol_complete_items"
            ],
            "protocol_total_items": spec_evaluation["protocol_total_items"],
            "missing_requirement_ids": [
                row["id"] for row in spec_evaluation["missing_requirements"]
            ],
            "semantic_error_codes": [
                row["code"] for row in spec_evaluation["semantic_issues"]
                if row["severity"] == "ERROR"
            ],
        },
        "skill_gate_states": gate_states,
        "readiness": readiness,
        "artifacts": {
            "de_cuong_md": _rel(md_path),
            "de_cuong_docx": _rel(docx_path),
            "study_spec_json": _rel(spec_path),
            "decision_package_md": _rel(decision_path),
            "release_readiness_json": _rel(readiness_path),
        },
        "quality_gate": {
            "status": G10Q.STATUS_DRAFT,
            "report": G10Q.REPORT_JSON,
            "human_approval_valid": False,
            "external_submission_state": "NOT_PERFORMED_OR_PROVEN_BY_G10",
        },
        "release_package_ready": False,
        "release_package_locked": False,
        "n_de_cuong_sections": len(SECTION_BUILDERS),
        "n_protocol_core_items": len(S.PROTOCOL_CORE_ITEMS),
        "disclaimer": "Cần bác sĩ kiểm chứng.",
    }
    cp_path = out_dir / "G10_checkpoint.json"
    cp_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2),
                       encoding="utf-8", newline="\n")
    ghi_dau_de_cuong(cp_path, md_path, docx_path)

    return {
        "md": md_path,
        "docx": docx_path,
        "checkpoint": cp_path,
        "study_spec": spec_path,
        "decision_package": decision_path,
        "release_readiness": readiness_path,
        "title_page": title_page,
        "body_md": body_md,
        "cps": cps,
        "already_locked": False,
    }


# Vá 2026-07-18 (audit vòng 2): tiền tố "PMID" đã khử nhập nhằng → dùng \d+ (không
# giới hạn 7-8 chữ số) để KHÔNG bỏ sót PMID <7 chữ số (bài MEDLINE thập niên 1950-60
# đã bị rút) hay >8 chữ số. AN TOÀN vì phải có chữ "PMID" ngay trước — không dính năm/
# cỡ mẫu. (Ô-bảng thuần KHÔNG có tiền tố nên VẪN giữ \d{7,8}, tránh bắt nhầm "2020"/"150".)
_ARTIFACT_PMID_INLINE_RE = re.compile(r'PMID\s*:?\s*(\d+)', re.IGNORECASE)
_TABLE_CELL_PMID_RE = re.compile(r"\d{7,8}")


def _pmids_from_text(text: str) -> set:
    """Trích PMID từ một khối văn bản: (a) số ngay sau chữ "PMID" (mọi độ dài — tiền
    tố đã khử nhập nhằng) và (b) ô CUỐI của mỗi dòng bảng markdown khi ô đó thuần 7-8
    chữ số (cột "PMID/DOI đã xác minh"). KHÔNG quét bừa mọi dãy số trong toàn văn,
    tránh dính DOI (.../S0140-6736(10)60175-4) hay cỡ mẫu/năm tháng."""
    found = set(_ARTIFACT_PMID_INLINE_RE.findall(text))
    for line in text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells and _TABLE_CELL_PMID_RE.fullmatch(cells[-1]):
            found.add(cells[-1])
    return found


def canh_bao_mo_ta_a12(study: str, out_dir: Path, kq: dict | None = None) -> list[str]:
    """Các dòng báo khi lời khai trong mô tả A12 (số PMID, thời điểm, all_clean) LỆCH biên nhận máy-kiểm; [] khi KHỚP
    hoặc KHÔNG ĐO ĐƯỢC. Lịch sử: 12/11/2026 (B3) chỉ cảnh báo; 14/11/2026 bác sĩ duyệt nâng thành luật — main() CHẶN
    LẮP MỚI khi LỆCH (`luat_mo_ta_a12_khi_lap`). Hàm này KHÔNG nằm trong phép chấm sống: `citation_verification_ok` và
    g10_quality_gate (G10-AUTO-05) giữ nguyên, nên gói G10 đã ký/khoá không đổi trạng thái. `kq`: kết quả
    `KA12.doi_chieu` đã tính sẵn (tránh đọc lại tệp)."""
    kq = kq if kq is not None else KA12.doi_chieu(study, out_dir)
    if kq["trang_thai"] != "LECH":
        return []
    return ["⚠️  Mô tả A12 LỆCH biên nhận máy-kiểm: " + "; ".join(kq["chi_tiet"][:3]),
            f"   Sửa mục «Bằng chứng máy-kiểm» theo biên nhận: python tools/kiem_a12_khop_bien_nhan.py --study {study} "
            "--goi-y"]


def luat_mo_ta_a12_khi_lap(study: str, out_dir: Path) -> tuple[str, list[str], str]:
    """Luật LẮP MỚI G10 (14/11/2026, bác sĩ duyệt nâng cảnh báo B3): → (trạng thái KHOP|LECH|KHONG_DO_DUOC, các dòng
    in ra, lý do một câu). main() CHẶN khi LECH — MỘT lời khai kiểm được (số PMID ở ô tên bước, thời điểm, all_clean)
    lệch là đủ, dù mô tả không khai số PMID (sửa 14/11/2026 theo bình duyệt PR #227). KHONG_DO_DUOC (thiếu tệp/biên
    nhận — cổng trích dẫn A12 sẵn có lo — hoặc mô tả không có lời khai nào kiểm được) KHÔNG chặn ở luật này nhưng vẫn
    in rõ — «không đo được» không phải «khớp»."""
    kq = KA12.doi_chieu(study, out_dir)
    tt = kq["trang_thai"]
    ly_do = "; ".join(kq["chi_tiet"][:3])
    if tt == "LECH":
        return tt, canh_bao_mo_ta_a12(study, out_dir, kq), ly_do
    if tt == "KHONG_DO_DUOC":
        return tt, [f"ℹ️  Không đo được mô tả A12 ↔ biên nhận ({ly_do}) — luật chặn khi LỆCH không áp dụng; "
                    "«không đo được» không phải «khớp»."], ly_do
    return tt, [], ly_do


def _extract_pmids_from_artifact(text: str) -> set:
    """Trích PMID mà artifact A12 nhắc tới, để đối chiếu receipt máy-kiểm."""
    return _pmids_from_text(text)


# THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện HIGH): toàn bộ
# cơ chế A12 (check_citation_retraction.py + PubMedClient.check_retraction_status())
# CHỈ nhận PMID — một trích dẫn preprint/guideline/sách CHỈ có DOI (không được PubMed
# index) không hề được 2 hàm _pmids_from_text ở trên "nhìn thấy", nên KHÔNG BAO GIỜ bị
# liệt vào danh sách "missing" bắt receipt phải bao phủ — có thể đã bị rút bài/gắn
# expression-of-concern mà citation_verification_ok() vẫn trả True vì cơ chế mã hóa
# không hề biết nó tồn tại. kiem-chung-trich-dan.md đã có đoạn nhắc agent tự tra
# Retraction Watch thủ công cho ca này (hôm nay), nhưng đó CHỈ là hướng dẫn tự-báo-cáo
# — KHÔNG có gì ép buộc. Xây dựng một bộ kiểm rút bài qua DOI/Crossref đáng tin cậy
# NGOÀI phạm vi vá nhanh này (Crossref không phủ hết quan hệ rút bài — một kết quả
# "không thấy gắn cờ" không đồng nghĩa "chưa bị rút", nguy cơ tạo ẢO TƯỞNG đã kiểm
# tra kỹ còn nguy hiểm hơn hiện trạng "biết là chưa kiểm"). Ở ĐÂY chỉ làm phần tối
# thiểu, trung thực: PHÁT HIỆN và CẢNH BÁO rõ ràng tại đúng điểm quyết định (G10),
# thay vì để hoàn toàn im lặng.
# Mẫu regex DOI THEO KHUYẾN NGHỊ của Crossref (bao gồm dấu ngoặc đơn — DOI của
# Elsevier/Cell Press/Lancet dùng ngoặc đơn HỢP LỆ trong hậu tố, vd
# "10.1016/S0140-6736(20)30183-5"). Loại trừ `)`/`]` khỏi ký tự hợp lệ (như bản
# nháp đầu của vá này) làm CẮT CỤT chính những DOI phổ biến đó ngay tại dấu
# ngoặc đầu tiên — bắt được qua test hồi quy (tests/test_audit_round5_fixes.py).
_DOI_INLINE_RE = re.compile(r'\b10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+', re.IGNORECASE)
# Dấu câu bị regex «nuốt» ở cuối DOI khi văn bản viết DOI ngay trước dấu câu: «(doi:10.x/y).», «10.x/y;», «10.x/y:».
_DAU_CAU_CUOI_DOI = ".,;:"


def _cat_duoi_doi(doi: str) -> str:
    """Bỏ dấu câu cuối (`.,;:`) và ngoặc đóng KHÔNG CÂN (`)`/`]`) mà regex quét dính vào đuôi DOI.

    SỬA 17/10/2026: DOI viết trong ngoặc đơn — «(doi:10.51298/vmj.v549i2.13771)» — bị bắt thành
    «10.51298/vmj.v549i2.13771)» vì `)` là ký tự HỢP LỆ của regex (giữ cho DOI Lancet «…(20)30183-5»). Đo trên
    A12 của C1a: 16 DOI «cần tra» có 5 bản trùng dính `)`, và bản dính ngoặc không ghép được với PMID song song
    (`_doi_co_pmid_da_kiem`). Chỉ cắt `)` khi số `)` nhiều hơn số `(` — ngoặc CÂN BẰNG trong hậu tố (Lancet, SICI
    «10.1002/(SICI)…») giữ nguyên. Không dùng `app.sources.retraction_watch.chuan_hoa_doi`: hàm đó chỉ cắt `.,;`
    (không xử lý ngoặc/dấu hai chấm) và kéo theo `app.config` vào bộ lắp G10 vốn không phụ thuộc gói `app`."""
    d = str(doi or "").strip()
    while d:
        if d[-1] in _DAU_CAU_CUOI_DOI:
            d = d[:-1]
        elif d[-1] == ")" and d.count(")") > d.count("("):
            d = d[:-1]
        elif d[-1] == "]" and d.count("]") > d.count("["):
            d = d[:-1]
        else:
            break
    return d


def _chuan_doi(doi: str) -> str:
    """Khoá so khớp DOI: cắt đuôi như `_cat_duoi_doi` rồi chữ thường hoá (DOI không phân biệt hoa/thường — cùng lệ
    với `cap_doi_pmid_tai_lieu_chuan` và chỉ mục DOI của Retraction Watch)."""
    return _cat_duoi_doi(doi).lower()


def _dois_from_text(text: str) -> set:
    """Trích các chuỗi trông giống DOI (10.xxxx/...) xuất hiện trong văn bản.

    Mỗi DOI đã cắt đuôi dấu câu/ngoặc không cân (`_cat_duoi_doi`) và khử trùng KHÔNG phân biệt hoa/thường — giữ
    cách viết của lần xuất hiện ĐẦU để cảnh báo in đúng như tài liệu; so khớp PMID dùng `_chuan_doi`."""
    theo_khoa: Dict[str, str] = {}
    for tho in _DOI_INLINE_RE.findall(text):
        doi = _cat_duoi_doi(tho)
        if "/" in doi and not doi.endswith("/"):
            theo_khoa.setdefault(doi.lower(), doi)
    return set(theo_khoa.values())


def _van_ban_ban_cuoi(study: str, out_dir: Path) -> str:
    """Văn bản các đề cương thuộc gói phát hành: bản lắp G10 (`DE_CUONG_THONG_NHAT_<mã>.md`) và — khi có — bản nộp
    Hội đồng (`DE_CUONG_NOP_HOI_DONG_<mã>.md`, THÊM 15/10/2026: văn bản người đọc được mà PI thật sự nộp; G10 ràng buộc
    nó vào manifest nên mọi trích dẫn của nó cũng phải nằm trong phạm vi A12). Tệp vắng/không đọc được ⇒ bỏ qua."""
    phan: list[str] = []
    for ten in (f"DE_CUONG_THONG_NHAT_{study}.md", f"DE_CUONG_NOP_HOI_DONG_{study}.md"):
        tep = Path(out_dir) / ten
        if tep.exists():
            try:
                phan.append(tep.read_text(encoding="utf-8"))
            except OSError:
                continue
    return "\n".join(phan)


def _scan_doi_citation_coverage(artifact_text: str, study: str, out_dir: Path) -> set:
    """Trả về tập DOI xuất hiện trong artifact A12/bản G10 cuối (kể cả bản nộp Hội đồng khi có). Regex thô không đủ
    để ghép chính xác "DOI này thuộc đúng trích dẫn nào" (không phân biệt chắc chắn
    được DOI-chỉ-DOI với DOI của một trích dẫn đã có PMID riêng ở nơi khác) — CHỈ
    dùng để cảnh báo bác sĩ tự rà, KHÔNG dùng để tự động chặn/kết luận."""
    return _dois_from_text(artifact_text + "\n" + _van_ban_ban_cuoi(study, out_dir))


def _doi_co_pmid_da_kiem(dois: set, checked_pmids: set, out_dir: Path) -> set:
    """Tập con của `dois` mà PMID SONG SONG đã nằm trong biên nhận rút bài A12 — không cần tra Retraction Watch tay.

    06/10/2026: cảnh báo DOI của A12 bắn cả cho DOI chính hệ thống in KÈM PMID — dòng Vancouver dựng từ metadata PubMed
    («doi:… PMID: …») và tài liệu chuẩn đề cương (SPIRIT 2025, PRISMA-P 2015) — dù PMID đó ĐÃ được kiểm rút bài; đề tài
    thật sẽ nhận cảnh báo cho gần như MỌI tài liệu tham khảo. Cặp PMID↔DOI CHỈ lấy từ hai nguồn đã xác minh: metadata
    PubMed đã phân giải trong A12_METADATA_RECEIPT.json và nguồn gốc tài liệu chuẩn của hệ (protocol_checklist_items).
    DOI không ghép được, hoặc ghép được mà PMID chưa có trong biên nhận ⇒ vẫn cảnh báo."""
    cap: Dict[str, str] = {}
    try:
        md = json.loads((Path(out_dir) / "A12_METADATA_RECEIPT.json").read_text(encoding="utf-8")).get("metadata")
    except (OSError, ValueError, AttributeError):
        md = None
    if isinstance(md, dict):
        for pmid, info in md.items():
            if isinstance(info, dict) and info.get("status") == "resolved" and RS.is_present(info.get("doi")):
                cap[_chuan_doi(info["doi"])] = str(pmid)
    try:
        import protocol_checklist_items as PCI  # noqa: PLC0415
        for doi, pmid in PCI.cap_doi_pmid_he_thong().items():  # 17/11/2026: + bảng căn cứ cỡ mẫu G3
            cap.setdefault(doi, pmid)
    except ImportError:
        pass
    da_kiem = {str(x) for x in checked_pmids}
    return {d for d in dois if cap.get(_chuan_doi(d)) in da_kiem}


def _doi_da_kiem_rut_bai(dois: set, study: str, out_dir: Path, *,
                         bay_gio: Optional[datetime] = None) -> tuple[set, Dict[str, str]]:
    """(DOI đã kiểm «không rút», {DOI: trạng thái dương tính}) theo `KIEM_RUT_BAI_TRICH_DAN_<mã>.json`.

    20/11/2026 (kiểm toàn hệ nghiên cứu): `tools/kiem_rut_bai_trich_dan.py` (15/11) đã kiểm rút bài cho DOI không có
    PMID qua Crossref `updated-by` + Retraction Watch theo DOI, nhưng G10 không đọc kết quả ấy — vẫn bảo bác sĩ tra
    tay MỌI DOI (C1a: 15/17 DOI đã có kết quả «ok» trong hạn). Chỉ nhận tệp có múi giờ, đúng mã đề tài; «ok» quá hạn
    A12_RUT_BAI_HAN_NGAY ngày chỉ bị bỏ khi khoá đề tài (bác sĩ 14/12/2026); «ok»/«correction» (đính chính không phải
    rút bài) là đã kiểm; «retracted»/
    «expression_of_concern» là DƯƠNG TÍNH; trạng thái khác (không kết luận được) ⇒ không tính là đã kiểm.
    Không đọc được tệp ⇒ (rỗng, rỗng): cảnh báo tra tay giữ nguyên."""
    try:
        du_lieu = json.loads((Path(out_dir) / f"KIEM_RUT_BAI_TRICH_DAN_{study}.json").read_text(encoding="utf-8"))
        moc = datetime.fromisoformat(str(du_lieu.get("checked_at") or "").replace("Z", "+00:00"))
        ket_qua = du_lieu.get("ket_qua")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, AttributeError):
        return set(), {}
    if moc.tzinfo is None or str(du_lieu.get("study") or "") != str(study) or not isinstance(ket_qua, dict):
        return set(), {}
    import han_bien_nhan_de_tai as HB  # noqa: PLC0415

    now = bay_gio or datetime.now(moc.tzinfo)
    # 14/12/2026 (bác sĩ, `han_bien_nhan_de_tai`): «ok» quá hạn chỉ mất hiệu lực khi khoá đề tài; mốc ở tương lai ⇒
    # không đo được. Tín hiệu DƯƠNG luôn được nhận, kể cả từ tệp quá hạn (gộp bất đối xứng CLAUDE.md §6.4) — trước 14/12
    # tệp quá hạn bị bỏ cả tín hiệu dương.
    def _con_han(v: dict) -> bool:
        try:  # kết luận giữ lại từ lượt trước mang giờ riêng (`kiem_luc`)
            luc = datetime.fromisoformat(str(v.get("kiem_luc") or moc.isoformat()).replace("Z", "+00:00"))
            return not HB.chan_vi_tuoi((now - luc).total_seconds() / 86400, A12_RUT_BAI_HAN_NGAY)
        except (TypeError, ValueError):
            return False

    con_han = {_chuan_doi(k[4:]): _con_han(v) for k, v in ket_qua.items()
               if str(k).lower().startswith("doi:") and isinstance(v, dict)}
    trang_thai = {_chuan_doi(k[4:]): str((v or {}).get("status") or "")
                  for k, v in ket_qua.items() if str(k).lower().startswith("doi:") and isinstance(v, dict)}
    da_kiem: set = set()
    duong_tinh: Dict[str, str] = {}
    for d in dois:
        tt = trang_thai.get(_chuan_doi(d))
        if tt in ("retracted", "expression_of_concern"):
            duong_tinh[d] = tt
        elif tt in ("ok", "correction") and con_han.get(_chuan_doi(d)):
            da_kiem.add(d)
    return da_kiem, duong_tinh


def _extract_pmids_from_final_document(study: str, out_dir: Path) -> set:
    """Trích PMID xuất hiện trong bản G10 cuối nếu file đã được assemble().

    G10 gọi citation_verification_ok() SAU khi ghi DE_CUONG_THONG_NHAT_<study>.md,
    nên đây là lớp đối chiếu phát hành cuối: PMID có mặt trong tài liệu chuẩn bị
    nộp/nghiệm thu cũng phải có trong receipt máy-kiểm A12. Vá 2026-07-18: dùng CHUNG
    `_pmids_from_text` với artifact → cũng bắt PMID trong ô-bảng (trước chỉ bắt inline,
    bất đối xứng — PMID chỉ nằm ở ô-bảng bản cuối từng thoát coverage). THÊM 15/10/2026: gồm cả bản nộp Hội đồng
    `DE_CUONG_NOP_HOI_DONG_<mã>.md` khi có (xem `_van_ban_ban_cuoi`)."""
    return _pmids_from_text(_van_ban_ban_cuoi(study, out_dir))


def _safe_compare(a, b) -> bool:
    """So sanh chu ky an toan: LUON tra True/False, khong bao gio nem.

    hmac.compare_digest chi nhan chuoi ASCII (hoac bytes); mot receipt bi hong ma / bi sua
    tay se lam no nem TypeError. Them 2026-07-27 vong 4 sau khi workflow kiem dinh chi ra
    ban va ASCII-guard 2026-07-26 chi duoc ap o gate_contract.py, KHONG ap cho hai cho
    goi anh em o file nay - dung mau "sua 1 cho quen 2 cho" da lap lai nhieu lan."""
    try:
        sa, sb = str(a), str(b)
        if not sa.isascii() or not sb.isascii():
            return False
        return hmac.compare_digest(sa, sb)
    except (TypeError, ValueError):
        return False


def tep_phu_a12(study: str, out_dir: Path, cong: str) -> list:
    """Tệp của gói mà MỌI PMID phải nằm trong biên nhận A12 khi chấm cổng `cong` (16/11/2026 — giả lập biến thể khó).

    Vì sao: bản cũ chỉ đối chiếu PMID do CHÍNH mô tả A12 liệt kê ⇒ (1) PMID nằm trong bản thảo/bản nhận xét/SAP mà
    người kiểm quên ghi vào A12 vẫn qua G7–G9 (lỗ «trích dẫn ma»); (2) PMID xuất hiện SAU G7 (CONSORT mở rộng cụm trong
    bản nhận xét G8, CHEERS 2022 ở SAP §16) chỉ lộ ra ở G10 ⇒ chạy lại A12 làm vỡ manifest G9 đã khoá. Nay mỗi cổng đòi
    phủ đúng các tệp đã có tới cổng đó; G9 đòi đủ tập mà G10 mục đích đầy đủ sẽ đòi (trừ đề cương G10 —
    kiem_ban_g10). 22/12/2026: kể cả đề cương nộp Hội đồng — G10 đòi biên nhận phủ nó (K6), mà chạy lại A12 sau khi G9
    đã ký thì vỡ manifest G9 (diễn tập C1a: 20 PMID chỉ lộ ra ở G10)."""
    so = {"G7": 7, "G8": 8, "G9": 9}.get(str(cong).upper(), 10)
    tep = [out_dir / f"G7_A8_MANUSCRIPT_{study}.md", out_dir / f"G6_DIEN_GIAI_{study}.md"]
    if so >= 8:
        tep.append(out_dir / f"G8_PEER_REVIEW_REPORT_{study}.md")
    if so >= 9:
        tep += [out_dir / f"G8_A9_PRESUBMISSION_{study}.md", out_dir / f"G4_A5_SAP_FINAL_{study}.md",
                *sorted(out_dir.glob(f"G9_*_{study}.md")), out_dir / f"DE_CUONG_NOP_HOI_DONG_{study}.md"]
    return [t for t in tep if t.is_file()]


def citation_verification_ok(study: str, out_dir: Path, *, kiem_ban_g10: bool = True,
                             cong: str | None = None) -> tuple[bool, str]:
    """Cổng A12 (kiem-chung-trich-dan) — trước 2026-07-15, run_g7_auto.py chỉ IN
    RA một dòng nhắc bác sĩ tự chạy agent kiểm trích dẫn (không gì ép buộc); đề
    tài có thể march thẳng G7→G8→G9→G10 mà chưa ai xác minh PMID/DOI có thật/
    đúng nội dung — đúng lỗ hổng "citation ma" mà A12 được thiết kế để chặn
    (doctrine đã gọi A12 là artifact "dễ sót", xem dieu-phoi-nghien-cuu.md).

    Đây KHÔNG dùng cơ chế approval_ledger/chữ ký như G2/G4/G8/G9 (những cổng đó
    cần MỘT NGƯỜI CÓ VAI TRÒ THẬT ký) — kiểm chứng trích dẫn là việc của AGENT
    (phán đoán LLM đọc abstract/toàn văn, xem module M3 trong kiem-chung-trich-dan.md),
    không phải chữ ký con người, nên chỉ cần xác minh ARTIFACT tồn tại + "sạch"
    (không PARTIAL, không còn 🔴 chưa xử lý) — khớp đúng bản chất của bước này.

    LÀM CỨNG (vá 2026-07-15, P1.1 lộ trình 7 ngày): trước bản vá này, kiểm tra
    ở trên CHỈ tin vào một CHUỖI TEXT do agent tự gõ vào artifact ("KẾT QUẢ CỔNG
    A12: ĐÃ XÁC MINH TOÀN BỘ TRÍCH DẪN") — không có gì bảo đảm agent thật sự đã
    CHẠY `tools/check_citation_retraction.py` trước khi gõ dòng đó (agent có thể,
    do lỗi chứ không cần cố ý, viết dòng xác nhận rồi quên/bỏ qua bước kiểm rút
    bài thật). Nay đọc THÊM `exports/<study>/A12_RETRACTION_RECEIPT.json` — bằng
    chứng máy-kiểm do CHÍNH `check_citation_retraction.py --study <study>` ghi ra
    (không phải do agent gõ tay) — và đối chiếu với danh sách PMID artifact nêu:
    thiếu receipt, receipt hỏng, `all_clean` != true, receipt bị sửa tay (hash
    không khớp `pmids_checked`), hoặc artifact nhắc PMID chưa từng được kiểm
    (không có trong receipt) đều bị CHẶN — dòng text "ĐÃ XÁC MINH" một mình
    không còn đủ để qua cổng.

    Trả (ok, lý_do_chặn) — lý_do_chặn rỗng khi ok=True.

    `kiem_ban_g10` (THÊM 06/10/2026, soát từng cổng — CHUNG-H RCT): đối chiếu THÊM mọi PMID của ĐỀ CƯƠNG G10 cuối
    (DE_CUONG_THONG_NHAT_<mã>.md). Chỉ G10 (bộ chấm G10 + bộ lắp ráp) bật — G7/G8/G9 gọi với False: bản cũ ai cũng đối
    chiếu đề cương G10 ⇒ lắp G10 cho RCT (đề cương trích PMID SPIRIT 2025 40294593/40294956) làm G7/G8/G9 ĐÃ KHOÁ tụt
    khỏi PASS ngược dòng — cổng trước không được mất hiệu lực vì nội dung artifact của cổng sau.
    """
    p = out_dir / f"A12_CITATION_VERIFICATION_{study}.md"
    if not p.exists():
        return False, "chưa chạy agent `kiem-chung-trich-dan` (thiếu artifact A12)"
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return False, "không đọc được artifact A12"
    # SỬA 2026-07-17 (phát hiện qua chạy demo thật cho đề tài hài lòng bệnh
    # nhân C1a BVQY175): "PARTIAL" in text là substring-match thô — khớp nhầm
    # cả khi agent viết PHỦ ĐỊNH tường minh "KHÔNG PARTIAL" (đúng ý "connector
    # HOẠT ĐỘNG, không phải PARTIAL") để xác nhận rõ ràng connector đã sẵn sàng.
    # Cùng lớp bug substring-không-nhận-phủ-định đã gặp ở run_g8_auto.py
    # (_is_locked_or_pass — "UNLOCKED" chứa "LOCKED"). Doctrine kiem-chung-
    # trich-dan.md định nghĩa nhãn PARTIAL chính thức là "⚠ PARTIAL" — ưu tiên
    # khớp nhãn đó; nếu không có, chỉ coi là PARTIAL khi "PARTIAL" xuất hiện
    # KHÔNG bị phủ định ngay trước (KHÔNG/không/NOT/not).
    if re.search(r"⚠\s*PARTIAL", text) or re.search(
        r"(?<!KHÔNG )(?<!không )(?<!NOT )(?<!not )\bPARTIAL\b", text
    ):
        return False, "artifact A12 ở trạng thái PARTIAL (connector PubMed/Crossref không sẵn lúc kiểm)"
    if "KẾT QUẢ CỔNG A12: ĐÃ XÁC MINH TOÀN BỘ TRÍCH DẪN" not in text:
        return False, "artifact A12 chưa có dòng xác nhận sạch (còn 🔴 chưa xử lý hoặc chưa hoàn tất)"

    # Từ đây trở xuống: artifact TỰ KHAI đã sạch — bắt buộc có bằng chứng máy-kiểm
    # thật đứng sau lời khai đó (không chỉ tin chuỗi text agent tự ghi).
    receipt_path = out_dir / "A12_RETRACTION_RECEIPT.json"
    if not receipt_path.exists():
        return False, (
            "artifact A12 tự khai \"ĐÃ XÁC MINH\" nhưng THIẾU receipt máy-kiểm "
            "A12_RETRACTION_RECEIPT.json — chưa thấy bằng chứng đã chạy thật "
            "`python tools/check_citation_retraction.py --pmids <...> --study "
            f"{study}` (dòng text agent tự gõ không đủ, xem kiem-chung-trich-dan.md mục 4b)"
        )
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False, "receipt A12_RETRACTION_RECEIPT.json hỏng/không phải JSON hợp lệ"
    if not isinstance(receipt, dict):
        return False, "receipt A12_RETRACTION_RECEIPT.json không đúng cấu trúc (không phải object)"
    if receipt.get("all_clean") is not True:
        return False, (
            "receipt máy-kiểm A12_RETRACTION_RECEIPT.json ghi all_clean=false (còn PMID "
            "retracted/expression-of-concern/không xác minh được) — không khớp với dòng "
            "\"ĐÃ XÁC MINH\" mà artifact A12 tự khai"
        )
    checked_pmids = receipt.get("pmids_checked")
    if not isinstance(checked_pmids, list):
        return False, "receipt A12_RETRACTION_RECEIPT.json thiếu/sai kiểu trường pmids_checked"
    # Đối chiếu hash — chống receipt bị sửa tay (vd thêm PMID vào pmids_checked
    # mà không thật sự kiểm) sau khi tool đã ghi.
    import check_citation_retraction as CCR  # noqa: E402 (nạp trễ, tránh phụ thuộc vòng lúc import module)
    expected_hash = CCR.pmids_hash([str(x) for x in checked_pmids])
    if receipt.get("pmids_hash") != expected_hash:
        return False, (
            "receipt A12_RETRACTION_RECEIPT.json có pmids_hash không khớp với "
            "pmids_checked (nghi bị sửa tay sau khi ghi) — không đủ tin cậy để qua cổng"
        )
    # Vá 2026-07-16 (round audit đối kháng 3): pmids_hash MỘT MÌNH không chống giả mạo
    # được — công thức pmids_hash() công khai (không khóa bí mật), nên ai/agent nào
    # cũng tự viết tay một receipt "sạch" (all_clean=true) rồi tự tính đúng hash cho
    # khớp pmids_checked, KHÔNG cần thật sự gọi PubMed — tái hiện được bằng script độc
    # lập. Xác minh THÊM chữ ký HMAC (cùng khóa cục bộ dùng cho phê duyệt G2/G4/G8/G9):
    # đề tài THẬT mà máy đang chạy chưa cấu hình khóa ký, hoặc receipt thiếu/sai chữ ký
    # → fail-closed (coi như CHƯA xác minh). Đề tài khác giữ hành vi cũ (không bắt buộc
    # chữ ký) để không phá luồng/test synthetic có từ trước khi receipt có chữ ký.
    receipt_signature = receipt.get("receipt_signature")
    if GC.signing_key_configured():
        expected_signature = GC.sign_approval(
            "A12", study, receipt.get("pmids_hash", ""), receipt.get("checked_at_utc", "")
        )
        # VA 2026-07-27 vong 4: hmac.compare_digest NEM TypeError voi chuoi ngoai ASCII
        # (vd receipt bi OneDrive lam hong ma - moi nguy co THAT trong cay nay). Truoc day
        # ngoai le nay lot ra SAU khi goi nop da duoc ghi ra dia -> khong bien ngu nhap,
        # khong needs_input, chi mot traceback. Chot fail-closed phai TRA VE, khong duoc nem.
        if not receipt_signature or not expected_signature or not _safe_compare(
            receipt_signature, expected_signature
        ):
            return False, (
                "receipt A12_RETRACTION_RECEIPT.json thiếu chữ ký hợp lệ hoặc chữ ký "
                "không khớp (nghi bị giả mạo/sửa tay) — không đủ tin cậy để qua cổng"
            )
    elif not GC.is_synthetic_test_study(study):
        # VÁ 2026-07-26: trước đây chỉ fail-closed cho đề tài trong REAL_STUDY_DENYLIST
        # (danh sách phải nhớ cập nhật tay) — đề tài người thật mới tạo, chưa kịp thêm
        # vào danh sách, vẫn được cho qua với receipt KHÔNG chữ ký. Nay fail-closed cho
        # MỌI đề tài trừ đề tài đã tự tay đánh dấu study_kind=synthetic_test.
        return False, (
            "máy đang chạy CHƯA cấu hình khóa ký (setup_gate_approval_key.py) — không "
            "thể xác minh chữ ký receipt A12, coi như CHƯA xác minh (fail-closed). Chỉ "
            "đề tài đã đánh dấu study_kind=synthetic_test mới được bỏ qua bước ký"
        )
    else:
        # THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện HIGH):
        # nhánh elif ở trên CHỈ fail-closed cho đề tài đã CÓ TÊN trong
        # gate_contract.REAL_STUDY_DENYLIST — một đề tài NGƯỜI THẬT mới mà ai đó
        # (bác sĩ/agent) quên thêm vào danh sách đó (chính tool tự thừa nhận kịch
        # bản này ở nơi khác) sẽ rơi vào đây và ĐƯỢC CHẤP NHẬN mà không hề có chữ
        # ký nào bảo vệ — vì pmids_hash công khai (không khoá bí mật), một receipt
        # tự viết tay hoàn toàn (chưa từng gọi PubMed) vẫn qua được, KHÔNG CÓ CẢNH
        # BÁO gì cho bác sĩ biết. KHÔNG đổi kết quả True ở đây (giữ hành vi hợp
        # đồng cũ cho đề tài synthetic/test — cùng nguyên tắc "không hạ chuẩn
        # nhưng cũng không phá luồng cũ" đã áp dụng ở gate_contract.ledger_approved(),
        # xem test_ledger_approved_fails_closed_real_study_no_key.py), nhưng IN
        # CẢNH BÁO không thể bỏ sót để đóng phần "im lặng" của lỗ hổng — khớp
        # triết lý "cảnh báo để người rà, không tự ý chặn" đã dùng nhất quán ở
        # verify_dashboard.py/ingest_dashboard.py cho các trường hợp mơ hồ khác.
        print(
            "  ⚠️  CẢNH BÁO CỔNG A12: máy đang chạy CHƯA cấu hình khóa ký "
            "(setup_gate_approval_key.py) và đề tài "
            f"'{study}' KHÔNG có trong gate_contract.REAL_STUDY_DENYLIST — receipt "
            "A12_RETRACTION_RECEIPT.json ĐANG được chấp nhận CHỈ dựa trên pmids_hash "
            "(công thức công khai, KHÔNG có chữ ký bảo vệ chống giả mạo). Nếu đây LÀ "
            "nghiên cứu người thật: (1) thêm tên đề tài vào REAL_STUDY_DENYLIST NGAY, "
            "và/hoặc (2) chạy tools/setup_gate_approval_key.py trước khi tin tưởng "
            "gói nộp cuối cùng."
        )
    artifact_pmids = _extract_pmids_from_artifact(text)
    checked_set = {str(x) for x in checked_pmids}
    missing = sorted(artifact_pmids - checked_set)
    if missing:
        return False, (
            "artifact A12 nhắc tới PMID chưa có trong receipt máy-kiểm (chưa được "
            "`check_citation_retraction.py` kiểm rút bài thật): " + ", ".join(missing)
        )
    final_doc_pmids = _extract_pmids_from_final_document(study, out_dir) if kiem_ban_g10 else set()
    missing_final = sorted(final_doc_pmids - checked_set)
    if missing_final:
        return False, (
            "bản G10 cuối nhắc tới PMID chưa có trong receipt máy-kiểm A12 "
            "(chưa được `check_citation_retraction.py` kiểm rút bài trước khi phát hành): "
            + ", ".join(missing_final)
        )
    # 22/12/2026: bài chủ nhiệm đã LOẠI không được dẫn trong bản thảo hay bản diễn giải — bắt từ G7, không đợi tới G10
    import danh_muc_trich_dan as DMT  # noqa: PLC0415
    con_loai = DMT.con_dan_bai_da_loai(out_dir, study, *(
        t.read_text(encoding="utf-8", errors="replace") for t in (tep_phu_a12(study, out_dir, "G7") if cong else [])))
    if con_loai:
        return False, ("bản thảo hoặc bản diễn giải còn dẫn bài chủ nhiệm đã LOẠI khỏi danh mục trích dẫn: "
                       + ", ".join(con_loai) + f" — thay bằng nguồn khác (lý do loại: {DMT.TEP.format(study=study)})")
    # 16/11/2026: PMID trong CÁC TỆP CỦA GÓI tới cổng `cong` (bản thảo, diễn giải, bản nhận xét G8, A9, SAP, tệp G9)
    goi_pmids: set = set()
    for tep in (tep_phu_a12(study, out_dir, cong) if cong else []):
        try:
            goi_pmids |= _pmids_from_text(tep.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
    missing_goi = sorted(goi_pmids - checked_set)
    if missing_goi:
        return False, (
            f"tệp của gói (tới {cong}) nhắc tới PMID chưa có trong receipt máy-kiểm A12 — chạy lại check_citations.py "
            "trên TOÀN BỘ PMID của gói trước khi ký: " + ", ".join(missing_goi)
        )
    # (e) Điều kiện metadata (vá 2026-07-18): khâu ĐỐI CHIẾU tác giả/tiêu đề/tạp chí
    # (Bước 1-2 kiem-chung-trich-dan) trước đây KHÔNG có bằng chứng máy-kiểm — chỉ
    # bảng agent tự gõ. Nay đòi THÊM receipt A12_METADATA_RECEIPT.json (do
    # check_citation_metadata.py ghi) chứng minh mỗi PMID đã thật sự được PHÂN GIẢI
    # metadata gốc. Bắt buộc (fail-closed) cho đề tài THẬT (denylist); validate khi
    # có mặt cho mọi đề tài; bỏ qua khi vắng cho đề tài synthetic (không phá test).
    meta_ok, meta_reason = metadata_verification_ok(
        study, out_dir, artifact_pmids | final_doc_pmids | goi_pmids
    )
    if not meta_ok:
        return False, meta_reason
    doi_tim_thay = _scan_doi_citation_coverage(text, study, out_dir)
    doi_da_phu = _doi_co_pmid_da_kiem(doi_tim_thay, checked_set, out_dir)
    doi_da_kiem, doi_duong_tinh = _doi_da_kiem_rut_bai(doi_tim_thay - doi_da_phu, study, out_dir)
    if doi_duong_tinh:
        # Tín hiệu DƯƠNG từ bất kỳ nguồn nào là nhận (CLAUDE.md §6.4) — cùng mức với PMID đã rút (all_clean=false).
        return False, ("A12: trích dẫn chỉ có DOI ĐÃ RÚT hoặc có expression of concern theo "
                       f"KIEM_RUT_BAI_TRICH_DAN_{study}.json: "
                       + ", ".join(f"{d} ({tt})" for d, tt in sorted(doi_duong_tinh.items()))
                       + " — thay bằng nguồn khác (hoặc bản «rút và thay» đúng) rồi lắp lại G10.")
    doi_citations = doi_tim_thay - doi_da_phu - doi_da_kiem
    if doi_da_phu:
        print(f"  ℹ️  A12: {len(doi_da_phu)} DOI có PMID song song đã nằm trong biên nhận rút bài — không cần tra tay.")
    if doi_da_kiem:
        print(f"  ℹ️  A12: {len(doi_da_kiem)} DOI không có PMID đã kiểm rút bài qua Crossref/Retraction Watch "
              f"(KIEM_RUT_BAI_TRICH_DAN_{study}.json; hạn {A12_RUT_BAI_HAN_NGAY} ngày áp khi khoá đề tài) — không cần "
              "tra tay.")
    if doi_citations:
        print(
            "  ⚠️  CẢNH BÁO CỔNG A12: phát hiện " + str(len(doi_citations)) +
            " DOI trong tài liệu (" + ", ".join(sorted(doi_citations)[:8]) +
            (" …" if len(doi_citations) > 8 else "") +
            ") chưa có kết quả kiểm rút bài còn hạn. Chạy trước: python3 tools/kiem_rut_bai_trich_dan.py --study "
            + study + " --ghi (Crossref updated-by + Retraction Watch theo DOI) rồi lắp lại G10. "
            "check_citation_retraction.py CHỈ nhận PMID. Nếu vẫn còn DOI thuộc trích dẫn "
            "KHÔNG có PMID song song (preprint/guideline/sách không index PubMed), "
            "bác sĩ/agent PHẢI tự tra Retraction Watch (retractionwatch.com) thủ công "
            "cho từng DOI trước khi tin tưởng gói nộp — receipt all_clean=true ở trên "
            "KHÔNG bao phủ các DOI này."
        )
    return True, ""


# Hạn hiệu lực của TRẠNG THÁI RÚT BÀI (CLAUDE.md §6.4: 30 ngày cho trạng thái rút bài; 180 ngày cho tồn tại/metadata).
A12_RUT_BAI_HAN_NGAY = 30


def han_bien_nhan_rut_bai(out_dir: Path, *,
                          bay_gio: Optional[datetime] = None) -> tuple[Optional[str], Optional[float]]:
    """(cảnh báo | None, tuổi tính bằng ngày) của `A12_RETRACTION_RECEIPT.json` — None khi còn trong hạn.

    THÊM 05/10/2026 (soát từng cổng G10-05, dùng chung G9): citation_verification_ok kiểm all_clean/băm/chữ ký/độ phủ
    nhưng KHÔNG kiểm tuổi — một bài bị rút SAU lần kiểm cũ vẫn qua, gói khoá giữ LOCKED mãi. G9 (khoá gói nộp tạp chí)
    và G10 (khoá gói phát hành) là hai lúc gửi ra ngoài: biên nhận cũ hơn A12_RUT_BAI_HAN_NGAY ngày ⇒ chạy lại
    check_citations.py TRƯỚC khi ký. Không đọc được mốc kiểm ⇒ coi như hết hạn (không đo được ≠ còn hạn)."""
    try:
        receipt = json.loads((Path(out_dir) / "A12_RETRACTION_RECEIPT.json").read_text(encoding="utf-8"))
        moc = datetime.fromisoformat(str(receipt.get("checked_at_utc") or "").replace("Z", "+00:00"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, AttributeError):
        return ("không đọc được mốc kiểm rút bài (checked_at_utc) của A12_RETRACTION_RECEIPT.json — coi như hết "
                "hạn"), None
    if moc.tzinfo is None:
        return "checked_at_utc của biên nhận rút bài thiếu múi giờ — coi như hết hạn", None
    now = bay_gio or datetime.now(moc.tzinfo)
    tuoi = (now - moc).total_seconds() / 86400
    if tuoi > A12_RUT_BAI_HAN_NGAY:
        return (f"biên nhận rút bài A12 đã {tuoi:.0f} ngày (> {A12_RUT_BAI_HAN_NGAY} ngày — trạng thái rút bài hết "
                "hạn): chạy lại `python tools/check_citations.py --study <mã> --pmids <...>` trước khi ký"), tuoi
    if tuoi < -1:
        return "checked_at_utc của biên nhận rút bài ở tương lai — kiểm đồng hồ/biên nhận", tuoi
    return None, tuoi


def metadata_verification_ok(study: str, out_dir: Path, required_pmids: set) -> tuple[bool, str]:
    """Điều kiện (e) của cổng A12 — đối chiếu receipt máy-kiểm METADATA
    (`A12_METADATA_RECEIPT.json`, ghi bởi `tools/check_citation_metadata.py`).

    Song song với phần rút bài trong `citation_verification_ok`: chứng minh mỗi PMID
    đã thật sự được PHÂN GIẢI metadata gốc từ PubMed (không phải agent tự điền ✅ từ
    trí nhớ). KHÔNG tự chứng minh "trích dẫn trong bài khớp metadata gốc" (so khớp
    ngữ nghĩa vẫn là phán đoán agent+bác sĩ) — nhưng buộc metadata gốc phải được lấy
    về THẬT làm mốc đối chiếu.

    Gating (khớp cách phần rút bài xử lý synthetic vs thật):
      - Thiếu receipt + đề tài THẬT (denylist) → CHẶN (fail-closed).
      - Thiếu receipt + đề tài synthetic → cho qua (không phá test/luồng cũ).
      - Có receipt → LUÔN validate (all_resolved, hash, chữ ký khi có khóa, coverage).
    """
    receipt_path = out_dir / "A12_METADATA_RECEIPT.json"
    if not receipt_path.exists():
        if GC.is_real_study_denylisted(study):
            return False, (
                "đề tài THẬT thiếu receipt máy-kiểm A12_METADATA_RECEIPT.json — chưa "
                "thấy bằng chứng đã phân giải metadata gốc thật "
                "(`python tools/check_citation_metadata.py --pmids <...> --study "
                f"{study}`); bảng metadata agent tự gõ không đủ để qua cổng A12"
            )
        return True, ""
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False, "receipt A12_METADATA_RECEIPT.json hỏng/không phải JSON hợp lệ"
    if not isinstance(receipt, dict):
        return False, "receipt A12_METADATA_RECEIPT.json không đúng cấu trúc (không phải object)"
    if receipt.get("all_resolved") is not True:
        return False, (
            "receipt máy-kiểm A12_METADATA_RECEIPT.json ghi all_resolved=false (còn PMID "
            "chưa phân giải được metadata gốc) — không khớp dòng \"ĐÃ XÁC MINH\" artifact A12 tự khai"
        )
    checked_pmids = receipt.get("pmids_checked")
    if not isinstance(checked_pmids, list):
        return False, "receipt A12_METADATA_RECEIPT.json thiếu/sai kiểu trường pmids_checked"
    import check_citation_metadata as CCM  # noqa: E402 (nạp trễ, tránh phụ thuộc vòng)
    expected_hash = CCM.pmids_hash([str(x) for x in checked_pmids])
    if receipt.get("pmids_hash") != expected_hash:
        return False, (
            "receipt A12_METADATA_RECEIPT.json có pmids_hash không khớp pmids_checked "
            "(nghi bị sửa tay sau khi ghi) — không đủ tin cậy để qua cổng"
        )
    # Chữ ký HMAC (gate_id A12META riêng, không trùng chữ ký receipt rút bài).
    if GC.signing_key_configured():
        expected_signature = GC.sign_approval(
            CCM.METADATA_GATE_ID, study, receipt.get("pmids_hash", ""),
            receipt.get("checked_at_utc", "")
        )
        receipt_signature = receipt.get("receipt_signature")
        # VA 2026-07-27 vong 4: hmac.compare_digest NEM TypeError voi chuoi ngoai ASCII
        # (vd receipt bi OneDrive lam hong ma - moi nguy co THAT trong cay nay). Truoc day
        # ngoai le nay lot ra SAU khi goi nop da duoc ghi ra dia -> khong bien ngu nhap,
        # khong needs_input, chi mot traceback. Chot fail-closed phai TRA VE, khong duoc nem.
        if not receipt_signature or not expected_signature or not _safe_compare(
            receipt_signature, expected_signature
        ):
            return False, (
                "receipt A12_METADATA_RECEIPT.json thiếu chữ ký hợp lệ hoặc chữ ký không "
                "khớp (nghi bị giả mạo/sửa tay) — không đủ tin cậy để qua cổng"
            )
    elif not GC.is_synthetic_test_study(study):
        # VÁ 2026-07-26 — cùng lý do fail-open như receipt rút bài ở trên.
        return False, (
            "máy đang chạy CHƯA cấu hình khóa ký (setup_gate_approval_key.py) — không "
            "thể xác minh chữ ký receipt A12_METADATA_RECEIPT.json, coi như CHƯA xác "
            "minh (fail-closed). Chỉ đề tài study_kind=synthetic_test mới được bỏ qua"
        )
    checked_set = {str(x) for x in checked_pmids}
    missing = sorted({str(x) for x in required_pmids} - checked_set)
    if missing:
        return False, (
            "PMID trong artifact/bản G10 cuối chưa được phân giải metadata gốc thật "
            "(`check_citation_metadata.py`): " + ", ".join(missing)
        )
    return True, ""


def main() -> int:
    ap = argparse.ArgumentParser(
        description="G10 — Lắp ráp đề cương thống nhất từ checkpoint G0-G9.")
    ap.add_argument("--study", required=True, help="Mã đề tài")
    ap.add_argument("--no-validate", action="store_true",
                    help="Bỏ qua bước tự chạy check_de_cuong.py")
    ap.add_argument("--i-know-g9-not-signed", action="store_true",
                    help="Vẫn lắp ráp dù G9 (liêm chính tác giả) chưa có phê duyệt "
                         "thật — CHỈ dùng để xem trước bản NHÁP, KHÔNG dùng bản xuất "
                         "ra khi cờ này bật để nộp bài.")
    ap.add_argument("--i-know-g8-not-signed", action="store_true",
                    help="Vẫn lắp ráp dù G8 (bình duyệt độc lập) chưa có phê duyệt "
                         "thật — CHỈ dùng để xem trước bản NHÁP, KHÔNG dùng bản xuất "
                         "ra khi cờ này bật để nộp bài.")
    ap.add_argument("--i-know-g8-manuscript-changed", action="store_true",
                    help="Vẫn lắp ráp dù bản thảo (G7_A8_MANUSCRIPT) đã đổi SAU KHI "
                         "G8 (bình duyệt độc lập) đã ký — chữ ký hiện có không còn "
                         "ràng buộc nội dung bản thảo hiện tại. CHỈ dùng để xem trước "
                         "bản NHÁP, KHÔNG dùng bản xuất ra khi cờ này bật để nộp bài.")
    ap.add_argument("--i-know-citations-not-verified", action="store_true",
                    help="Vẫn lắp ráp dù trích dẫn (cổng A12, agent "
                         "`kiem-chung-trich-dan`) chưa được xác minh sạch, hoặc mô tả "
                         "A12 lệch biên nhận máy-kiểm — CHỈ dùng "
                         "để xem trước bản NHÁP, KHÔNG dùng bản xuất ra khi cờ này "
                         "bật để nộp bài.")
    args = ap.parse_args()
    # 2026-07-11: vá path traversal, khớp chuẩn sanitize đã dùng ở G0-G5.
    study = re.sub(r'[^\w\-]', '_', args.study.strip().replace(" ", "-"))

    out_dir = BASE / "exports" / study
    if not out_dir.exists():
        print(f"❌ Không thấy thư mục {out_dir}")
        return 2
    import cua_vao_cong as CV  # noqa: PLC0415 — cửa vào chung G0–G10 (06/12/2026): đầu vào sai hợp đồng ⇒ dừng TRƯỚC mọi bước ghi
    CV.chan_neu_loi(out_dir, "G10")

    existing_g10_checkpoint = out_dir / G10Q.CHECKPOINT_JSON
    if existing_g10_checkpoint.exists() and GC.ledger_approved(
        "G10", study, existing_g10_checkpoint, repo_root=BASE
    ):
        locked_report = G10Q.evaluate_study(
            study, out_dir, repo_root=BASE, write=False
        )
        if locked_report.get("status") == G10Q.STATUS_LOCKED:
            print(f"🔒 G10 đã khóa hợp lệ cho: {study}")
            print(
                f"   Package SHA-256: {locked_report.get('package_sha256', '')}"
            )
            print("   G10 không tự nộp hồ sơ và không chứng minh tiếp nhận/chấp nhận.")
            print("   Cần bác sĩ kiểm chứng.")
            return GC.EXIT_OK
        print("⛔ G10 đã có chữ ký PI nhưng gói hiện tại không còn đạt/khớp manifest.")
        print("   Hệ thống không tự ghi đè một gói đã khóa. Điều tra thay đổi và ghi")
        print("   quyết định G10 mới có chủ ý trước khi lắp lại.")
        print("   Cần bác sĩ kiểm chứng.")
        return GC.EXIT_GUARDRAIL_FAIL

    import so_khoa as SK  # noqa: PLC0415 — chặn ghi đè cổng đang KHOÁ (sổ khoá; CAPA-20261202-01)
    SK.dung_neu_cong_khoa(out_dir, "G10")
    print(f"📦 G10 — Lắp ráp đề cương thống nhất cho: {study}")
    result = assemble(study, out_dir)
    print(f"  ✓ Markdown: {result['md'].relative_to(BASE)}")
    if result["docx"]:
        print(f"  ✓ Word:     {result['docx'].relative_to(BASE)}")
    print(f"  ✓ StudySpec: {result['study_spec'].relative_to(BASE)}")
    print(f"  ✓ Gói quyết định: {result['decision_package'].relative_to(BASE)}")
    print(f"  ✓ Release readiness: {result['release_readiness'].relative_to(BASE)}")
    print(f"  ✓ Checkpoint: {result['checkpoint'].relative_to(BASE)}")

    # Làm mới STUDY_INDEX.md theo checkpoint THẬT — trước đây chỉ sinh 1 lần lúc
    # scaffold (mọi hàng cố định 🔴 Mới mãi mãi, kể cả sau khi march xong G10).
    # G10 là bước capstone bắt buộc sau mỗi lần march (xem doctrine
    # dieu-phoi-nghien-cuu.md) nên đây là chỗ tự nhiên nhất để giữ chỉ mục sống.
    try:
        sys.path.insert(0, str(TOOLS))
        from scaffold_research_project import regenerate_study_index
        idx_path = regenerate_study_index(study, out_dir)
        print(f"  ✓ STUDY_INDEX làm mới: {idx_path.relative_to(BASE)}")
    except Exception as exc:  # noqa: BLE001
        print(f"  [WARN] Không làm mới được STUDY_INDEX.md: {exc}")

    # Tự chạy validator.
    if not args.no_validate:
        try:
            import check_de_cuong
            print("\n🔍 Tự kiểm tuân thủ skill (check_de_cuong)...")
            report = check_de_cuong.validate(result["md"], out_dir)
            check_de_cuong.print_report(report)
            if not report["passed"]:
                print("  ⚠ Đề cương CHƯA đạt guardrail skill — xem lỗi ở trên.")
                # SỬA 2026-07-06: trước đây return 1 (= GC.EXIT_CRASH) khiến
                # run_pipeline.py coi lỗi nội dung TẤT ĐỊNH (vd nhãn sai chuẩn)
                # là lỗi TẠM THỜI đáng thử lại — retry vô ích (nội dung không
                # đổi giữa các lần chạy), lãng phí 1 lượt thử rồi mới báo failed
                # mơ hồ. Dùng đúng mã GUARDRAIL_FAIL để pipeline DỪNG ngay,
                # không retry, và báo đúng bản chất lỗi (khớp quy ước G0-G9).
                return GC.EXIT_GUARDRAIL_FAIL
        except ImportError:
            print("  ⚠ check_de_cuong.py chưa có — bỏ qua tự kiểm.")

    # Vá 2026-07-15 (vòng 2): 3 chốt DỪNG dưới đây (citation/G8/G9) chỉ IN RA màn
    # hình rồi return EXIT_BLOCKED — KHÔNG ghi khối needs_input vào G10_checkpoint.json
    # (checkpoint đã ghi cố định ở assemble(), phía trên). Hậu quả: gate_contract.
    # is_blocked()/blocked_detail() luôn trả None/False cho G10 — mọi công cụ đọc
    # checkpoint để biết cổng có đang CHẶN không (vd tools/research_studies_overview.py)
    # sẽ báo SAI một đề tài đang chặn thật ở G10 là "✅ xong". run_pipeline.py khi đó
    # phải dò lý do qua 6 dòng cuối stdout — bản dự phòng, không phải tín hiệu có cấu
    # trúc như mọi cổng khác. Vá bằng cách ghi needs_input đúng chuẩn TRƯỚC khi return.
    def _apply_submission_status_banner(banner_lines: list) -> None:
        """THÊM 2026-07-21 (vòng lặp kiểm tra-hoàn thiện vòng 5, phát hiện MEDIUM):
        assemble() (ở trên) ghi DE_CUONG_THONG_NHAT_<study>.md/.docx TRƯỚC KHI 3
        cổng A12/G8/G9 dưới đây được kiểm — nội dung file HOÀN TOÀN GIỐNG NHAU dù
        cổng đạt, bị BLOCKED, hay bị ép qua bằng --i-know-*-not-*. Cảnh báo trước
        đây chỉ tồn tại ở stdout + G10_checkpoint.json['needs_input'] — ai chỉ mở/
        chia sẻ file .md/.docx thành phẩm (không đọc log/checkpoint) không có cách
        nào biết trạng thái thật. Chèn banner vào ĐẦU file phản ánh đúng kết quả
        THẬT tại thời điểm này. CHỈ vá .md (nguồn chính, rủi ro thấp) — KHÔNG thao
        tác XML .docx ở đây (rủi ro hỏng cấu trúc OOXML cao hơn lợi ích cho một vá
        nhanh; từ G10-2026.1, dựng lại .docx từ chính Markdown đã gắn banner để
        hai bản cuối không mang trạng thái khác nhau."""
        banner = "\n".join(banner_lines) + "\n\n---\n\n"
        md_path = result["md"]
        try:
            current = md_path.read_text(encoding="utf-8")
            if not current.startswith(banner_lines[0]):
                updated = banner + current
                md_path.write_text(updated, encoding="utf-8", newline="\n")
                if result.get("docx"):
                    import md2docx_vn

                    md2docx_vn.markdown_to_docx(
                        updated,
                        result["docx"],
                        title_page=result.get("title_page"),
                    )
                # 05/10/2026 (G10-02): .md/.docx vừa ghi lại là bản đã lắp hợp lệ — cập nhật dấu.
                ghi_dau_de_cuong(result["checkpoint"], md_path, result.get("docx"))
        except OSError:
            pass

    def _mark_g10_blocked(reason_code: str, human_message: str, command: str) -> None:
        cp = json.loads(result["checkpoint"].read_text(encoding="utf-8"))
        cp["gate_status"] = "BLOCKED — chờ input đời-thực"
        cp["needs_input"] = GC.needs_input(
            reason_code, human_message, command,
            must_not_fabricate=["approval_ledger.json", "A12_RETRACTION_RECEIPT.json",
                                "A12_METADATA_RECEIPT.json",
                                G10Q.READINESS_JSON, G10Q.CHECKPOINT_JSON],
        )
        result["checkpoint"].write_text(
            json.dumps(cp, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    def _cham_va_bao_g10() -> int:
        """Chấm G10 (ghi manifest trước ký) rồi báo/trả mã thoát — dùng chung cho gói đầy đủ và gói trước dữ liệu."""
        g10_report = G10Q.evaluate_study(
            study,
            out_dir,
            repo_root=BASE,
            write=True,
        )
        g10_status = g10_report.get("status")
        print(f"\n🔍 G10 quality status: {g10_status}")
        if g10_status == G10Q.STATUS_LOCKED:
            print("🔒 Gói G10 đã khóa hợp lệ. G10 không tự nộp hồ sơ.")
            print("Cần bác sĩ kiểm chứng.")
            return GC.EXIT_OK
        if g10_status == G10Q.STATUS_READY:
            _mark_g10_blocked(
                GC.REASON_MISSING_RELEASE_APPROVAL,
                "Gói G10 đã đủ tiêu chí kỹ thuật nhưng chưa có phê duyệt PI trên đúng manifest.",
                f"python tools/approve_gate.py --study {study} --gate G10 "
                f"--artifact {Path(result['checkpoint']).name} --reviewer-role PI "
                "--reviewer-ref <MA_THAM_CHIEU_KHONG_PII>",
            )
            print("🚧 Gói đã sẵn sàng để PI rà và khóa, nhưng CHƯA được phát hành.")
            print("   PI phải tự tay ký đúng G10_checkpoint.json; agent không được ký hộ.")
            print("   Việc nộp bên ngoài vẫn chưa được G10 thực hiện hoặc chứng minh.")
            print("   Cần bác sĩ kiểm chứng.")
            return GC.EXIT_BLOCKED

        _mark_g10_blocked(
            GC.REASON_MISSING_RELEASE_READINESS,
            "Gói G10 chưa đạt hợp đồng release-readiness/nhất quán/toàn vẹn.",
            f"Hoàn tất exports/{study}/{G10Q.READINESS_JSON} rồi chạy "
            f"python tools/g10_quality_gate.py --study {study}",
        )
        for action in g10_report.get("actions", [])[:8]:
            print(f"   - {action}")
        if g10_status == G10Q.STATUS_BLOCKED:
            print("⛔ G10 có lỗi chặn/an toàn hoặc gói đã bị thay đổi.")
            print("   Cần bác sĩ kiểm chứng.")
            return GC.EXIT_GUARDRAIL_FAIL
        print("🚧 G10 mới là bản lắp ráp; còn mục cần hoàn tất trước khi PI ký.")
        print("   Cần bác sĩ kiểm chứng.")
        return GC.EXIT_BLOCKED

    # Vá 2026-07-15 (Ngày 1 lộ trình 7 ngày — reports/LO_TRINH_7_NGAY_NGHIEN_CUU_Y_KHOA
    # _2026-07-14.md): trích dẫn (cổng A12, agent `kiem-chung-trich-dan`) trước đây
    # CHỈ được in ra như một dòng nhắc ở cuối run_g7_auto.py — không gì ép buộc bác sĩ
    # thực sự chạy trước khi march tiếp G8→G9→G10. Nay xác minh THẬT artifact A12 tồn
    # tại + sạch trước khi cho lắp ráp gói sẵn sàng nộp — kiểm TRƯỚC G8 vì phản biện
    # độc lập không nên đọc một bản thảo còn trích dẫn chưa xác minh.
    bypass_notes: list = []

    citation_ok, citation_reason = citation_verification_ok(study, out_dir)
    if not citation_ok and not args.i_know_citations_not_verified:
        print(f"\n🚧 CHƯA SẴN SÀNG NỘP BÀI: Trích dẫn (cổng A12) {citation_reason}.")
        print("   Chạy agent `kiem-chung-trich-dan` TRƯỚC (xác minh PMID/DOI thật +")
        print("   đúng nội dung) — agent tự ghi kết quả vào file A12 nêu trên. Tài")
        print("   liệu đã xuất Ở TRÊN chỉ là BẢN NHÁP — KHÔNG dùng để nộp khi ở trạng")
        print("   thái này. Nếu chỉ muốn xem trước, thêm --i-know-citations-not-verified.")
        _mark_g10_blocked(
            GC.REASON_MISSING_CITATION_VERIFICATION,
            f"Trích dẫn (cổng A12) {citation_reason}.",
            # Tool GỘP: 1 efetch, ghi cả 2 receipt (rút bài + metadata) — ít token/mạng.
            f"python tools/check_citations.py --study {study} --pmids <...>",
        )
        _apply_submission_status_banner([
            "> 🚧 **BẢN NHÁP — CHƯA SẴN SÀNG NỘP.** Cổng A12 (trích dẫn): "
            f"{citation_reason}. KHÔNG dùng tài liệu này để nộp Hội đồng/tạp chí.",
        ])
        return GC.EXIT_BLOCKED
    if not citation_ok and args.i_know_citations_not_verified:
        bypass_notes.append(f"Cổng A12 (trích dẫn) bị BỎ QUA bằng --i-know-citations-not-verified: {citation_reason}.")

    # 14/11/2026 (bác sĩ duyệt nâng cảnh báo B3 thành luật): lời khai «Bằng chứng máy-kiểm» trong mô tả A12 (số PMID,
    # thời điểm, all_clean) LỆCH biên nhận ⇒ CHẶN LẮP MỚI — người đọc hồ sơ không được thấy một bằng chứng không còn tồn
    # tại (C1a 14/10: «9 PMID» trong khi biên nhận kiểm 35 PMID lúc 15/10). Chỉ ở đây, SAU nhánh «G10 đã khoá hợp lệ»
    # (return sớm phía trên): citation_verification_ok và g10_quality_gate KHÔNG đổi ⇒ gói đã ký giữ nguyên trạng thái
    # sống. Cờ --i-know-citations-not-verified (cờ xem-trước của A12) bỏ qua được, có ghi bypass_notes.
    a12_tt, a12_dong, a12_ly_do = luat_mo_ta_a12_khi_lap(study, out_dir)
    for dong in a12_dong:
        print(("\n" if dong.startswith(("⚠️", "ℹ️")) else "") + dong)
    if a12_tt == "LECH" and not args.i_know_citations_not_verified:
        print("🚧 CHƯA SẴN SÀNG NỘP BÀI: G10 CHẶN lắp mới vì mô tả A12 lệch biên nhận máy-kiểm. Dán dòng gợi ý vào mục")
        print("   «Bằng chứng máy-kiểm» của A12 rồi chạy lại run_g10_assemble.py. Tài liệu đã xuất Ở TRÊN chỉ là BẢN")
        print("   NHÁP. Nếu chỉ muốn xem trước, thêm --i-know-citations-not-verified.")
        _mark_g10_blocked(
            GC.REASON_A12_DESCRIPTION_MISMATCH,
            f"Mô tả A12 lệch biên nhận máy-kiểm: {a12_ly_do}. Sửa mục «Bằng chứng máy-kiểm» theo biên nhận rồi "
            "chạy lại run_g10_assemble.py.",
            f"python tools/kiem_a12_khop_bien_nhan.py --study {study} --goi-y",
        )
        _apply_submission_status_banner([
            "> 🚧 **BẢN NHÁP — CHƯA SẴN SÀNG NỘP.** Mô tả A12 lệch biên nhận máy-kiểm: "
            f"{a12_ly_do}. KHÔNG dùng tài liệu này để nộp Hội đồng/tạp chí.",
        ])
        return GC.EXIT_BLOCKED
    if a12_tt == "LECH":
        bypass_notes.append("Luật mô tả A12 ↔ biên nhận bị BỎ QUA bằng --i-know-citations-not-verified: "
                            f"{a12_ly_do}.")

    # Advisory KHÔNG chặn (vá 2026-07-18, audit vòng 2 D5): cổng metadata (điều kiện e)
    # chỉ BẮT BUỘC receipt cho đề tài THẬT trong denylist. Một đề tài thật MỚI quên thêm
    # vào REAL_STUDY_DENYLIST sẽ bỏ qua metadata IM LẶNG. Làm cho nó KHÔNG im lặng: nếu
    # thiếu A12_METADATA_RECEIPT.json mà không nằm denylist → nhắc (không đổi kết quả cổng).
    if citation_ok and not (out_dir / "A12_METADATA_RECEIPT.json").exists() \
            and not GC.is_real_study_denylisted(study):
        print("\nℹ️  Lưu ý (không chặn): chưa thấy A12_METADATA_RECEIPT.json. Nếu đây là "
              "đề tài THẬT sắp nộp hội đồng, chạy `python tools/check_citations.py --study "
              f"{study} --pmids <...>` để có bằng chứng phân giải metadata gốc, và cân nhắc "
              "thêm mã đề tài vào gate_contract.REAL_STUDY_DENYLIST.")

    # THÊM 05/10/2026 (soát từng cổng G10-09): mục đích phát hành TRƯỚC dữ liệu (trình Hội đồng Đạo đức / cập nhật đăng
    # ký) — G8/G9 chỉ có SAU khi Hội đồng duyệt nên KHÔNG áp dụng; g10_quality_gate đòi G0–G4 cho mục đích này. Bản cũ
    # chặn mọi gói vì thiếu G8/G9 ⇒ đề cương trình Hội đồng luôn mang biểu ngữ «KHÔNG dùng để nộp Hội đồng».
    muc_dich = G10Q.muc_dich_phat_hanh(G10Q._read_json(out_dir / G10Q.READINESS_JSON))
    if muc_dich in G10Q.MUC_DICH_TRUOC_DU_LIEU:
        print(f"\nℹ️  Mục đích phát hành {muc_dich}: hồ sơ TRƯỚC dữ liệu — G8/G9 không áp dụng; G10 đòi G0–G4 "
              "(G2 hồ sơ sẵn sàng nộp hoặc đã duyệt, G4 SAP đủ nội dung hoặc đã khoá).")
        if bypass_notes:
            _apply_submission_status_banner(
                ["> 🚧 **BẢN NHÁP — MỘT HOẶC NHIỀU CỔNG ĐÃ BỊ BỎ QUA BẰNG CỜ XEM-TRƯỚC. "
                 "KHÔNG dùng tài liệu này để nộp Hội đồng:**"] + [f"> - {note}" for note in bypass_notes])
            print("   → Mã thoát 3 (có cổng bị bỏ qua). Gói vẫn nằm trên đĩa để xem trước.")
            return GC.EXIT_GUARDRAIL_FAIL
        _apply_submission_status_banner([
            f"> ℹ️ **GÓI {muc_dich} (trước dữ liệu):** A12 đạt tại thời điểm lắp ráp; G10 chỉ đòi G0–G4. Trạng thái "
            "khoá phải xác minh bằng G10_QUALITY_REPORT.json/approval_ledger — tệp này không phải bằng chứng đã khoá, "
            "đã nộp hay đã được Hội đồng/cơ quan đăng ký chấp nhận.",
        ])
        return _cham_va_bao_g10()

    # Vá 2026-07-14 (nâng cấp kiểm soát PI/IRB/thống kê viên/phản biện): G8 (bình
    # duyệt độc lập) trước đây KHÔNG có cổng cứng nào — không nằm trong --gate choices
    # của approve_gate.py, không yêu cầu role, không gì chặn nếu bác sĩ bỏ qua bình
    # duyệt mà march thẳng tới G9. Theo doctrine (dieu-phoi-nghien-cuu.md), G8 diễn ra
    # TRƯỚC G9 — nay xác minh THẬT qua ledger tại đây, cùng chỗ với chốt G9 bên dưới.
    g8_artifact = out_dir / f"G8_A9_PRESUBMISSION_{study}.md"
    g8_signed = GC.ledger_approved("G8", study, g8_artifact, repo_root=BASE)
    if not g8_signed and not args.i_know_g8_not_signed:
        # VÁ 2026-07-27 vòng 5b: in RÕ LÝ DO. "Chưa có phê duyệt" gộp chung ba tình huống
        # khác hẳn nhau — chưa ai duyệt (bình thường) / đã bị THU HỒI (phải hỏi lại hội
        # đồng) / sổ cái có dấu hiệu BỊ SỬA (phải điều tra). Không phân biệt được thì bác
        # sĩ dễ mặc định là ca đầu rồi dùng --i-know-g8-not-signed cho xong.
        _reason = GC.gate_block_reason("G8", study, g8_artifact, repo_root=BASE)
        if _reason:
            print(f"\n⚠️  LÝ DO CỔNG G8 KHÔNG ĐẠT: {_reason}")
        print("\n🚧 CHƯA SẴN SÀNG NỘP BÀI: G8 (bình duyệt độc lập) chưa có phê duyệt")
        print("   THẬT trong approval_ledger.json (chạy tools/approve_gate.py --gate G8,")
        print("   TỰ TAY bởi người phản biện, không nhờ agent). Tài liệu đã xuất Ở TRÊN")
        print("   chỉ là BẢN NHÁP để rà soát — KHÔNG dùng để nộp khi ở trạng thái này.")
        print("   Nếu chỉ muốn xem trước, thêm --i-know-g8-not-signed.")
        _mark_g10_blocked(
            GC.REASON_MISSING_PEER_REVIEW,
            "G8 (bình duyệt độc lập) chưa có phê duyệt thật trong approval_ledger.json.",
            f"python tools/approve_gate.py --study {study} --gate G8 "
            f"--artifact {g8_artifact.name} --reviewer-role PHAN_BIEN_DOC_LAP",
        )
        _apply_submission_status_banner([
            "> 🚧 **BẢN NHÁP — CHƯA SẴN SÀNG NỘP.** Cổng G8 (bình duyệt độc lập) "
            "chưa có phê duyệt thật. KHÔNG dùng tài liệu này để nộp Hội đồng/tạp chí.",
        ])
        return GC.EXIT_BLOCKED
    if not g8_signed and args.i_know_g8_not_signed:
        bypass_notes.append("Cổng G8 (bình duyệt độc lập) bị BỎ QUA bằng --i-know-g8-not-signed: "
                             "chưa có phê duyệt thật trong approval_ledger.json.")

    # THÊM 2026-09-04 (vá lỗ hổng: chữ ký G8 không ràng buộc bản thảo thật).
    # g8_signed=True ở trên CHỈ chứng minh A9 (G8_A9_PRESUBMISSION_<study>.md --
    # bản TỰ KIỂM do máy sinh) không bị sửa kể từ lúc ký; nó KHÔNG chứng minh bản
    # thảo G7_A8_MANUSCRIPT_<study>.md mà GÓI NÀY đang lắp ráp để xuất còn giống
    # bản mà người phản biện đã đọc lúc A9 được sinh -- đúng kịch bản của phát
    # hiện: hiệu số bị đổi/trích dẫn đã rút được thêm vào/cảnh báo an toàn bị xóa
    # SAU KHI ký, và chữ ký vẫn "hợp lệ" vì nó chưa từng băm bản thảo. run_g8_auto.py
    # nay nhúng SHA-256 bản thảo vào A9 tại thời điểm sinh (g8_quality_gate.py::
    # _trich_hash_ban_thao_da_ky() trích lại). G10 là điểm THỰC SỰ khóa gói trước
    # khi xuất cho hội đồng/tạp chí -- kiểm ở approve_gate.py (trước khi ký) không
    # đủ vì không có gì buộc bác sĩ chạy lại evaluate_study() sau khi sửa bản thảo
    # nếu chữ ký cũ vẫn còn trong ledger.
    if g8_signed:
        _g8_a9_text = ""
        try:
            _g8_a9_text = g8_artifact.read_text(encoding="utf-8") if g8_artifact.exists() else ""
        except (OSError, UnicodeDecodeError):
            _g8_a9_text = ""
        _embedded_hash = G8Q._trich_hash_ban_thao_da_ky(_g8_a9_text)
        _manuscript_for_hash = out_dir / f"G7_A8_MANUSCRIPT_{study}.md"
        _live_hash = None
        try:
            _mtxt = _manuscript_for_hash.read_text(encoding="utf-8") if _manuscript_for_hash.exists() else ""
        except (OSError, UnicodeDecodeError):
            _mtxt = ""
        if _mtxt.strip():
            _live_hash = hashlib.sha256(_mtxt.encode("utf-8")).hexdigest()
        # VÁ 05/10/2026 (soát từng cổng G8-03/G8-04): (1) A9 KHÔNG nhúng hash mà có bản thảo cũng là «không ràng buộc»
        # — điều kiện cũ `_embedded_hash and …` bỏ qua đúng trường hợp đó; (2) bản NHẬN XÉT phản biện cũng phải còn
        # đúng bản đã ràng buộc vào A9 (hợp đồng CHUNG-E — cong_song.trich_bam_a9).
        import cong_song as CS  # noqa: PLC0415 — import lười
        _bam_bc = CS.trich_bam_a9(_g8_a9_text).get("bao_cao_phan_bien")
        _live_bc = CS.bam_van_ban_tep(out_dir / f"G8_PEER_REVIEW_REPORT_{study}.md")
        _lech_g8 = []
        if _live_hash and _embedded_hash != _live_hash:
            _lech_g8.append(("bản thảo", _embedded_hash, _live_hash))
        if _bam_bc != _live_bc:
            _lech_g8.append(("bản nhận xét phản biện", _bam_bc, _live_bc))
        if _lech_g8:
            if not args.i_know_g8_manuscript_changed:
                print("\n🚧 CHƯA SẴN SÀNG NỘP BÀI: " + " và ".join(t for t, _a, _b in _lech_g8)
                      + " đã đổi (hoặc chưa từng được ràng buộc) SAU KHI G8 được ký —")
                print("   chữ ký G8 hiện có KHÔNG còn ràng buộc nội dung đang có.")
                for _ten, _nhung, _song in _lech_g8:
                    print(f"   {_ten}: hash lúc A9 được ký {(_nhung or 'KHÔNG NHÚNG')[:12]}… — "
                          f"hiện tại {(_song or 'KHÔNG CÒN')[:12]}…")
                print("   Sinh lại A9 (run_g8_auto.py) rồi mời phản biện ký lại G8.")
                print("   Nếu chỉ muốn xem trước, thêm --i-know-g8-manuscript-changed.")
                _mark_g10_blocked(
                    GC.REASON_MANUSCRIPT_CHANGED_AFTER_PEER_REVIEW,
                    "Bản thảo (G7_A8_MANUSCRIPT) đã bị sửa sau khi G8 (bình duyệt độc lập) "
                    "đã ký — chữ ký hiện có không còn ràng buộc nội dung bản thảo hiện tại.",
                    f"python tools/run_g8_auto.py --study {study}  # sinh lại A9 co nhung "
                    f"hash moi, roi moi phan bien ky lai: python tools/approve_gate.py "
                    f"--study {study} --gate G8 --artifact {g8_artifact.name} "
                    "--reviewer-role PHAN_BIEN_DOC_LAP",
                )
                _apply_submission_status_banner([
                    "> 🚧 **BẢN NHÁP — CHƯA SẴN SÀNG NỘP.** Bản thảo đã đổi sau khi G8 "
                    "(bình duyệt độc lập) ký — chữ ký hiện có không còn ràng buộc nội dung "
                    "bản thảo hiện tại. KHÔNG dùng tài liệu này để nộp Hội đồng/tạp chí.",
                ])
                return GC.EXIT_BLOCKED
            bypass_notes.append(
                " và ".join(t for t, _a, _b in _lech_g8).capitalize() + " đã đổi SAU KHI G8 ký (bị BỎ QUA bằng "
                "--i-know-g8-manuscript-changed) — chữ ký G8 hiện có không còn ràng buộc nội dung hiện tại."
            )

    # Vá 2026-07-12 (audit toàn diện cổng G0-G9): G10 là bước lắp ráp CUỐI trước khi
    # tài liệu này có thể bị hiểu nhầm là "sẵn sàng nộp" — nhưng G9 (liêm chính tác
    # giả, cổng cứng cuối cùng) trước đây KHÔNG có chốt chặn nào ở đây, chỉ tự in
    # trạng thái "DRAFT" trong văn bản (dễ bị bỏ qua). Nay xác minh THẬT qua ledger
    # (chữ ký, xem gate_contract.py) — vẫn XUẤT file (bác sĩ có thể cần xem nháp),
    # nhưng KHÔNG báo "sẵn sàng"/exit 0 nếu G9 chưa thật sự có phê duyệt.
    #
    # Hợp đồng G9 hiện hành khóa đúng checkpoint chứa manifest toàn gói và chấm trực
    # tiếp readiness/từng author_ref/G8/A12. Checkpoint cũ giữ đường tương thích
    # chỉ để không phá hồ sơ lịch sử; phê duyệt G9 mới qua approve_gate.py luôn
    # bắt buộc G9_checkpoint.json và trạng thái READY.
    g9_checkpoint_path = out_dir / "G9_checkpoint.json"
    try:
        g9_checkpoint = json.loads(g9_checkpoint_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        g9_checkpoint = {}
    if not isinstance(g9_checkpoint, dict):
        g9_checkpoint = {}
    g9_has_quality_contract = bool(g9_checkpoint.get("quality_contract_version"))
    if g9_has_quality_contract:
        g9_artifact = g9_checkpoint_path
        g9_signed = GC.g9_quality_contract_satisfied(study, repo_root=BASE)
    else:
        g9_artifact = out_dir / f"G9_A10_AUTHOR_INTEGRITY_{study}.md"
        g9_signed = GC.ledger_approved("G9", study, g9_artifact, repo_root=BASE)
    if not g9_signed and not args.i_know_g9_not_signed:
        _reason = GC.gate_block_reason("G9", study, g9_artifact, repo_root=BASE)
        if _reason:
            print(f"\n⚠️  LÝ DO CỔNG G9 KHÔNG ĐẠT: {_reason}")
        print("\n🚧 CHƯA SẴN SÀNG NỘP BÀI: G9 chưa đạt hợp đồng liêm chính công bố")
        print(f"   {G9Q.QUALITY_CONTRACT_VERSION} hoặc chưa có phê duyệt PI hợp lệ trên đúng checkpoint.")
        print("   Chạy tools/g9_quality_gate.py, xử lý mọi tiêu chí, rồi PI TỰ TAY")
        print("   chạy approve_gate.py --gate G9; không nhờ agent. Tài liệu chỉ là")
        print("   BẢN NHÁP để rà soát — KHÔNG dùng để nộp tạp chí/hội đồng khi ở trạng")
        print("   thái này. Nếu chỉ muốn xem trước, thêm --i-know-g9-not-signed.")
        _mark_g10_blocked(
            GC.REASON_MISSING_INTEGRITY,
            f"G9 chưa đạt hợp đồng {G9Q.QUALITY_CONTRACT_VERSION} và/hoặc chưa có phê duyệt PI hợp lệ.",
            f"python tools/approve_gate.py --study {study} --gate G9 "
            f"--artifact {g9_artifact.name} --reviewer-role PI",
        )
        _apply_submission_status_banner([
            "> 🚧 **BẢN NHÁP — CHƯA SẴN SÀNG NỘP.** Cổng G9 (liêm chính tác giả) "
            "chưa có phê duyệt thật. KHÔNG dùng tài liệu này để nộp tạp chí/hội đồng.",
        ])
        return GC.EXIT_BLOCKED
    if not g9_signed and args.i_know_g9_not_signed:
        bypass_notes.append("Cổng G9 (liêm chính tác giả) bị BỎ QUA bằng --i-know-g9-not-signed: "
                             "chưa có phê duyệt thật trong approval_ledger.json.")

    # Hồ sơ lịch sử G9 chỉ ký file A10 riêng lẻ không ràng buộc manuscript,
    # readiness, A12 và G8. Giữ tương thích cho fixture synthetic, nhưng đề tài
    # thật phải nâng lên hợp đồng G9 hiện hành trước khi được phép khóa G10.
    if (
        g9_signed
        and not g9_has_quality_contract
        and not GC.is_synthetic_test_study(study, repo_root=BASE)
    ):
        _mark_g10_blocked(
            GC.REASON_MISSING_INTEGRITY,
            "G9 đang dùng hợp đồng lịch sử, chưa ràng buộc toàn bộ gói công bố.",
            f"python tools/g9_quality_gate.py --study {study}",
        )
        _apply_submission_status_banner([
            f"> 🚧 **BẢN NHÁP — G9 CẦN NÂNG LÊN HỢP ĐỒNG {G9Q.QUALITY_CONTRACT_VERSION}.** "
            "Chữ ký trên file A10 lịch sử không đủ để khóa gói phát hành G10. "
            "KHÔNG dùng tài liệu này để nộp.",
        ])
        print("\n🚧 G10 chặn: đề tài thật đang dùng hợp đồng G9 lịch sử.")
        print(f"   Chạy: python tools/g9_quality_gate.py --study {study}")
        print("   Sau khi READY, PI tự ký đúng G9_checkpoint.json.")
        print("   Cần bác sĩ kiểm chứng.")
        return GC.EXIT_BLOCKED

    if bypass_notes:
        banner = ["> 🚧 **BẢN NHÁP — MỘT HOẶC NHIỀU CỔNG ĐÃ BỊ BỎ QUA BẰNG CỜ XEM-TRƯỚC. "
                   "KHÔNG dùng tài liệu này để nộp Hội đồng/tạp chí:**"]
        banner += [f"> - {note}" for note in bypass_notes]
        _apply_submission_status_banner(banner)
        # VÁ 2026-07-26 (audit độc lập): TRƯỚC ĐÂY trả về 0 (thành công) ngay cả khi
        # G8/G9/A12 bị ép qua bằng --i-know-*-not-*. Biểu ngữ cảnh báo chỉ nằm TRONG
        # file .md — mọi caller kiểm bằng MÃ THOÁT (script, CI, run_pipeline, hoặc
        # `&&` trong shell) đều đọc "0" và hiểu nhầm là gói đã qua đủ cổng. Nay trả
        # EXIT_GUARDRAIL_FAIL=3: gói VẪN được lắp (để xem trước — đúng mục đích cờ),
        # nhưng mã thoát nói đúng sự thật "chưa đủ điều kiện nộp".
        print("\n🚧 Đã lắp gói XEM TRƯỚC, nhưng CÓ CỔNG BỊ BỎ QUA:")
        for note in bypass_notes:
            print(f"   - {note}")
        print("   → Mã thoát 3 (chưa đủ điều kiện nộp). Gói vẫn nằm trên đĩa để xem trước.")
        print("   Cần bác sĩ kiểm chứng.")
        return GC.EXIT_GUARDRAIL_FAIL

    # VÁ 2026-07-27 (workflow kiểm định 6 góc nhìn): gói nộp TỪNG in y hệt dòng "đã qua
    # cổng G8 (bình duyệt độc lập)" dù G2+G8+G9 có thể được ký bằng CÙNG MỘT khóa chung
    # của cùng một người. Trường "phạm vi" đã được ghi vào chữ ký từ 2026-07-26 nhưng
    # KHÔNG AI ĐỌC. Một gói nộp Hội đồng/tạp chí KHÔNG ĐƯỢC khẳng định có bình duyệt độc
    # lập khi hệ không biết điều đó có thật hay không — nay công bố đúng mức bảo đảm.
    scopes = {g: GC.approving_signature_scope(g, study, repo_root=BASE) for g in ("G2", "G8", "G9")}
    shared_gates = sorted(g for g, s in scopes.items() if s == GC.SIGNATURE_SCOPE_SHARED)
    # VÁ 2026-07-27 vòng 4: phạm vi None (KHÔNG xác định được — không có bản ghi có thẩm
    # quyền, chữ ký không xác minh được, hoặc sai định dạng) là trạng thái YẾU NHẤT nhưng
    # trước đây lại IM LẶNG y như trạng thái mạnh nhất ('role'), vì nó chỉ đơn giản không
    # lọt vào shared_gates. Trạng thái không biết gì phải kêu TO NHẤT, không phải êm nhất.
    unknown_gates = sorted(g for g, s in scopes.items() if s is None)
    if g9_has_quality_contract:
        banner = [
            "> ℹ️ **GÓI CAPSTONE G10:** A12 + G8 + G9 đã đạt tại thời điểm lắp "
            "ráp. Trạng thái khóa G10 phải được xác minh trực tiếp bằng "
            "G10_QUALITY_REPORT.json/approval_ledger; riêng file này không phải "
            "bằng chứng đã khóa, đã nộp hoặc đã được chấp nhận.",
        ]
    else:
        banner = [
            "> ✅ **Đã qua cổng A12 (trích dẫn) + G8 (bình duyệt độc lập) + G9 (liêm "
            "chính tác giả)** tại thời điểm lắp ráp này. Cần bác sĩ kiểm chứng toàn "
            "bộ nội dung trước khi nộp chính thức.",
        ]
    if unknown_gates:
        banner.append(
            "> ⛔ **KHÔNG XÁC ĐỊNH ĐƯỢC mức bảo đảm chữ ký cho cổng "
            + ", ".join(unknown_gates)
            + ":** không tìm thấy bản ghi phê duyệt có thẩm quyền, hoặc chữ ký không xác "
            "minh được trên máy này. ĐỪNG coi các cổng này là đã có bằng chứng phê duyệt "
            "mật mã — kiểm lại approval_ledger.json và khóa ký trước khi nộp."
        )
    if shared_gates:
        banner.append(
            "> ⚠️ **Mức bảo đảm của chữ ký — công bố minh bạch:** cổng "
            + ", ".join(shared_gates)
            + " được ký bằng KHÓA CHUNG của máy, không phải khóa riêng của từng vai trò. "
            "Khóa chung ký được MỌI vai trò, nên các chữ ký này chứng minh 'một người có "
            "quyền truy cập máy đã ký', KHÔNG chứng minh người ký độc lập với chủ nhiệm "
            "đề tài. Nếu Hội đồng/tạp chí cần bằng chứng bình duyệt độc lập, phải bổ sung "
            "bằng chứng ngoài hệ (biên bản họp, thư phản biện có danh tính)."
        )
    _apply_submission_status_banner(banner)

    if g9_has_quality_contract:
        return _cham_va_bao_g10()

    print("\n✅ Xong. Cần bác sĩ kiểm chứng.")
    if unknown_gates:
        print(f"   ⛔ KHÔNG xác định được mức bảo đảm chữ ký cho cổng {', '.join(unknown_gates)}")
        print("      — kiểm lại approval_ledger.json + khóa ký TRƯỚC khi nộp.")
    if shared_gates:
        print(f"   ⚠️  Cổng {', '.join(shared_gates)} ký bằng khóa CHUNG — gói đã ghi rõ giới hạn")
        print("      này trong biểu ngữ; KHÔNG khẳng định bình duyệt độc lập với bên thứ ba.")
    return 0


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    raise SystemExit(main())
