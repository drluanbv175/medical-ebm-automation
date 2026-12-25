#!/usr/bin/env python3
"""Danh mục item của chuẩn ĐỀ CƯƠNG theo thiết kế — nguồn chính thức, sinh tự động.

SPIRIT 2025 (34 mục / 53 dòng kể cả mục con): nguyên văn tiếng Anh lấy từ TIÊU ĐỀ MỤC
của bài Explanation & Elaboration chính thức (các tiêu đề này lặp lại đúng nội dung
checklist), trích bằng script từ toàn văn PMC — KHÔNG gõ tay, không dịch để tránh lệch
nghĩa. Cột "vị trí gợi ý" ánh xạ sang khuôn đề cương 18 mục là DIỄN GIẢI của hệ thống,
bác sĩ/methodologist xác nhận khi điền checklist.

PRISMA-P 2015 (17 mục / 26 dòng): thêm 13/09/2026 — bảng checklist (Table 3) của bài
statement lấy nguyên văn được từ trang PMC (PMC4320440), khác phiên 06/09/2026 khi bảng
bị rụng lúc tải toàn văn; prisma-statement.org/equator-network.org vẫn không truy cập
được nhưng không còn cần thiết vì PMC đã đủ. Nguyên văn tiếng Anh, không dịch, cùng
nguyên tắc SPIRIT 2025. Cột "vị trí gợi ý" cho PRISMA-P ánh xạ sang khuôn đề cương 18 mục
DÙNG CHUNG cho mọi thiết kế (không có khuôn riêng cho tổng quan hệ thống) — với PRISMA-P,
"tiêu chuẩn chọn/loại" ở §7 là tiêu chuẩn cho NGHIÊN CỨU được đưa vào tổng quan, không
phải bệnh nhân; đây là DIỄN GIẢI của hệ thống, bác sĩ/methodologist xác nhận từng dòng.

MÃ THIẾT KẾ: mọi tra cứu đi qua skill_standards.canonical_design_code() — pipeline phát
bí danh ('sr_ma', 'rct_parallel'…) còn khoá ở đây là key CANON ('systematic_review', 'rct').
Bản đầu 06/09/2026 khoá theo bí danh 'sr_ma' nên nhánh PRISMA-P không bao giờ chạy tới
(G10 đã chuẩn hoá mã trước khi gọi) — đúng họ lỗi «hai module viết cho nhau mà chưa từng
nối» của G3 PREVALENCE 31/07; test hồi quy khoá cả hai dạng mã.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Optional, Tuple

import skill_standards as S

SPIRIT_2025_PROVENANCE = {
    "standard": "SPIRIT 2025",
    "statement": "Chan AW et al. SPIRIT 2025 statement: updated guideline for protocols of "
                 "randomized trials. JAMA 2025;334(5):435-443. doi:10.1001/jama.2025.4486 "
                 "(PMID 40294593); đồng công bố BMJ/Lancet/Nat Med/PLOS Med.",
    "items_source": "SPIRIT 2025 explanation and elaboration. BMJ 2025. "
                    "doi:10.1136/bmj-2024-081660 (PMID 40294956; PMC12128891)",
    "retrieved": "2026-09-06 qua PubMed/PMC E-utilities",
    "n_items": 34,
    "n_rows": 53,
    "wording": "nguyên văn tiếng Anh từ tiêu đề mục của bài E&E; không dịch",
}

# (mã mục, nguyên văn tiếng Anh, vị trí gợi ý trong khuôn đề cương 18 mục)
SPIRIT_2025_ITEMS: Tuple[Tuple[str, str, str], ...] = (
    ("1a", "Title stating the trial design, population, and interventions, with identification as a protocol", "Thông tin kiểm soát · §1"),
    ("1b", "Structured summary of trial design and methods, including items from the World Health Organization Trial Registration Data Set", "§1 Tóm tắt (kèm WHO TRDS)"),
    ("2", "Version date and identifier", "Thông tin kiểm soát"),
    ("3a", "Names, affiliations, and roles of protocol contributors", "Thông tin kiểm soát · §17"),
    ("3b", "Name and contact information for the trial sponsor", "§17"),
    ("3c", "Role of trial sponsor and funders in design, conduct, analysis, and reporting of trial; including any authority over these activities", "§17 · §16 (COI)"),
    ("3d", "Composition, roles, and responsibilities of the coordinating site, steering committee, endpoint adjudication committee, data management team, and other individuals or groups overseeing the trial, if applicable", "§17"),
    ("4", "Name of trial registry, identifying number (with URL), and date of registration. If not yet registered, name of intended registry", "§16 (đăng ký) · §15"),
    ("5", "Where the trial protocol and statistical analysis plan can be accessed", "§12 · §16"),
    ("6", "Where and how the individual deidentified participant data (including data dictionary), statistical code, and any other materials will be accessible", "§11 · §16"),
    ("7a", "Sources of funding and other support (eg, supply of drugs)", "§17"),
    ("7b", "Financial and other conflicts of interest for principal investigators and steering committee members", "§15 · §16"),
    ("8", "Plans to communicate trial results to participants, healthcare professionals, the public, and other relevant groups (eg, reporting in trial registry, plain language summary, publication)", "§16"),
    ("9a", "Scientific background and rationale, including summary of relevant studies (published and unpublished) examining benefits and harms for each intervention", "§2 · §3"),
    ("9b", "Explanation for choice of comparator", "§3 · §6.2"),
    ("10", "Specific objectives related to benefits and harms", "§5"),
    ("11", "Details of, or plans for, patient or public involvement in the design, conduct, and reporting of the trial", "§6.5 (PPI)"),
    ("12", "Description of trial design including type of trial (eg, parallel group, crossover), allocation ratio, and framework (eg, superiority, equivalence, non-inferiority, exploratory)", "§6.1"),
    ("13", "Settings (eg, community, hospital) and locations (eg, countries, sites) where the trial will be conducted", "§6.1"),
    ("14a", "Eligibility criteria for participants", "§7.1 · §7.2"),
    ("14b", "If applicable, eligibility criteria for sites and for individuals who will deliver the interventions (eg, surgeons, physiotherapists)", "§7"),
    ("15a", "Intervention and comparator with sufficient details to allow replication including how, when, and by whom they will be administered. If relevant, where additional materials describing the intervention and comparator (eg, intervention manual) can be accessed", "§6.2 (mô tả theo TIDieR)"),
    ("15b", "Criteria for discontinuing or modifying allocated intervention/comparator for a trial participant (eg, drug dose change in response to harms, participant request, or improving/worsening disease)", "§6.2 (tham chiếu) · SAP §15"),
    ("15c", "Strategies to improve adherence to intervention/comparator protocols, if applicable, and any procedures for monitoring adherence (eg, drug tablet return, sessions attended)", "§6.2 (tham chiếu) · SAP §15"),
    ("15d", "Concomitant care that is permitted or prohibited during the trial", "§6.2"),
    ("16", "Primary and secondary outcomes, including the specific measurement variable (eg, systolic blood pressure), analysis metric (eg, change from baseline, final value, time to event), method of aggregation (eg, median, proportion), and time point for each outcome", "§8"),
    ("17", "How harms are defined and will be assessed (eg, systematically, non-systematically)", "§8 · §15"),
    ("18", "Time schedule of enrolment, interventions (including any run-ins and washouts), assessments, and visits for participants. A schematic diagram is highly recommended (see)", "§6.4 · §10 (sơ đồ lịch SPIRIT)"),
    ("19", "How sample size was determined, including all assumptions supporting the sample size calculation", "§9"),
    ("20", "Strategies for achieving adequate participant enrolment to reach target sample size", "§7.3"),
    ("21a", "Who will generate the random allocation sequence and the method used", "§6.3"),
    ("21b", "Type of randomisation (simple or restricted) and details of any factors for stratification. To reduce predictability of a random sequence, other details of any planned restriction (eg, blocking) should be provided in a separate document that is unavailable to those who enrol participants or assign interventions", "§6.3"),
    ("22", "Mechanism used to implement the random allocation sequence (eg, central computer/telephone; sequentially numbered, opaque, sealed containers), describing any steps to conceal the sequence until interventions are assigned", "§6.3"),
    ("23", "Whether the personnel who will enrol and those who will assign participants to the interventions will have access to the random allocation sequence", "§6.3"),
    ("24a", "Who will be blinded after assignment to interventions (eg, participants, care providers, outcome assessors, data analysts)", "§6.3 · §14"),
    ("24b", "If blinded, how blinding will be achieved and description of the similarity of interventions", "§6.3 · §14"),
    ("24c", "If blinded, circumstances under which unblinding is permissible, and procedure for revealing a participant’s allocated intervention during the trial", "§6.3 · §15"),
    ("25a", "Plans for assessment and collection of trial data, including any related processes to promote data quality (eg, duplicate measurements, training of assessors) and a description of trial instruments (eg, questionnaires, laboratory tests) along with their reliability and validity, if known. Reference to where data collection forms can be accessed, if not in the protocol", "§10"),
    ("25b", "Plans to promote participant retention and complete follow-up, including list of any outcome data to be collected for participants who discontinue or deviate from intervention protocols", "§7.3 · §10"),
    ("26", "Plans for data entry, coding, security, and storage, including any related processes to promote data quality (eg, double data entry; range checks for data values). Reference to where details of data management procedures can be accessed, if not in the protocol", "§11"),
    ("27a", "Statistical methods used to compare groups for primary and secondary outcomes, including harms", "§12"),
    ("27b", "Definition of who will be included in each analysis (eg, all randomised participants), and in which group", "§12"),
    ("27c", "How missing data will be handled in the analysis", "§12"),
    ("27d", "Methods for any additional analyses (eg, subgroup and sensitivity analyses)", "§12"),
    ("28a", "Composition of data monitoring committee (DMC); summary of its role and reporting structure; statement of whether it is independent from the sponsor and funder; conflicts of interest and reference to where further details about its charter can be found, if not in the protocol. Alternatively, an explanation of why a DMC is not needed", "§15 · §17"),
    ("28b", "Explanation of any interim analyses and stopping guidelines, including who will have access to these interim results and make the final decision to terminate the trial", "§12"),
    ("29", "Frequency and procedures for monitoring trial conduct. If there is no monitoring, give explanation", "§11 · §15"),
    ("30", "Plans for seeking research ethics committee/institutional review board approval", "§15"),
    ("31", "Plans for communicating important protocol modifications to relevant parties", "Thông tin kiểm soát · §15"),
    ("32a", "Who will obtain informed consent or assent from potential trial participants or authorised proxies, and how", "§15"),
    ("32b", "Additional consent provisions for collection and use of participant data and biological specimens in ancillary studies, if applicable", "§15"),
    ("33", "How personal information about potential and enrolled participants will be collected, shared, and maintained in order to protect confidentiality before, during, and after the trial", "§11 · §15"),
    ("34", "Provisions, if any, for ancillary and post-trial care, and for compensation to those who suffer harm from trial participation", "§15"),
)

assert len(SPIRIT_2025_ITEMS) == 53 and len({i for i, _, _ in SPIRIT_2025_ITEMS}) == 53

PRISMA_P_2015_PROVENANCE = {
    "standard": "PRISMA-P 2015",
    "statement": "Moher D, Shamseer L, Clarke M, Ghersi D, Liberati A, Petticrew M, Shekelle P, "
                 "Stewart LA. Preferred reporting items for systematic review and meta-analysis "
                 "protocols (PRISMA-P) 2015 statement. Systematic Reviews. 2015;4:1. "
                 "doi:10.1186/2046-4053-4-1 (PMID 25554246).",
    "items_source": "Table 3 của chính bài statement trên, đọc trực tiếp trang PMC "
                    "(PMID 25554246; PMC4320440).",
    "retrieved": "2026-09-13 qua WebFetch trên trang PMC",
    "n_items": 17,
    "n_rows": 26,
    "wording": "nguyên văn tiếng Anh từ Table 3 của bài statement; không dịch",
}

# (mã mục, nguyên văn tiếng Anh, vị trí gợi ý trong khuôn đề cương 18 mục)
PRISMA_P_2015_ITEMS: Tuple[Tuple[str, str, str], ...] = (
    ("1a", "Identify the report as a protocol of a systematic review", "Thông tin kiểm soát · §1"),
    ("1b", "If the protocol is for an update of a previous systematic review, identify as such", "Thông tin kiểm soát"),
    ("2", "If registered, provide the name of the registry (e.g., PROSPERO) and registration number", "Thông tin kiểm soát · §15 (đăng ký PROSPERO)"),
    ("3a", "Provide name, institutional affiliation, and e-mail address of all protocol authors; provide physical mailing address of corresponding author", "Thông tin kiểm soát · §17"),
    ("3b", "Describe contributions of protocol authors and identify the guarantor of the review", "§17"),
    ("4", "If the protocol represents an amendment of a previously completed or published protocol, identify as such and list changes; otherwise, state plan for documenting important protocol amendments", "Thông tin kiểm soát"),
    ("5a", "Indicate sources of financial or other support for the review", "§17"),
    ("5b", "Provide name for the review funder and/or sponsor", "§17"),
    ("5c", "Describe roles of funder(s), sponsor(s), and/or institution(s), if any, in developing the protocol", "§17"),
    ("6", "Describe the rationale for the review in the context of what is already known", "§2 · §3"),
    ("7", "Provide an explicit statement of the question(s) the review will address with reference to participants, interventions, comparators, and outcomes (PICO)", "§4 · §5"),
    ("8", "Specify the study characteristics (e.g., PICO, study design, setting, time frame) and report characteristics (e.g., years considered, language, publication status) to be used as criteria for eligibility for the review", "§7 (tiêu chuẩn cho NGHIÊN CỨU đưa vào)"),
    ("9", "Describe all intended information sources (e.g., electronic databases, contact with study authors, trial registers, or other grey literature sources) with planned dates of coverage", "§10"),
    ("10", "Present draft of search strategy to be used for at least one electronic database, including planned limits, such that it could be repeated", "§10"),
    ("11a", "Describe the mechanism(s) that will be used to manage records and data throughout the review", "§11"),
    ("11b", "State the process that will be used for selecting studies (e.g., two independent reviewers) through each phase of the review (i.e., screening, eligibility, and inclusion in meta-analysis)", "§10 · §14"),
    ("11c", "Describe planned method of extracting data from reports (e.g., piloting forms, done independently, in duplicate), any processes for obtaining and confirming data from investigators", "§10"),
    ("12", "List and define all variables for which data will be sought (e.g., PICO items, funding sources), any pre-planned data assumptions and simplifications", "§8"),
    ("13", "List and define all outcomes for which data will be sought, including prioritization of main and additional outcomes, with rationale", "§8"),
    ("14", "Describe anticipated methods for assessing risk of bias of individual studies, including whether this will be done at the outcome or study level, or both; state how this information will be used in data synthesis", "§14"),
    ("15a", "Describe criteria under which study data will be quantitatively synthesized", "§12"),
    ("15b", "If data are appropriate for quantitative synthesis, describe planned summary measures, methods of handling data, and methods of combining data from studies, including any planned exploration of consistency (e.g., I², Kendall's tau)", "§12"),
    ("15c", "Describe any proposed additional analyses (e.g., sensitivity or subgroup analyses, meta-regression)", "§12"),
    ("15d", "If quantitative synthesis is not appropriate, describe the type of summary planned", "§12"),
    ("16", "Specify any planned assessment of meta-bias(es) (e.g., publication bias across studies, selective reporting within studies)", "§14"),
    ("17", "Describe how the strength of the body of evidence will be assessed (e.g., GRADE)", "§12 · §13"),
)

assert len(PRISMA_P_2015_ITEMS) == 26 and len({i for i, _, _ in PRISMA_P_2015_ITEMS}) == 26

_PROTOCOL_CHECKLIST_BY_DESIGN = {
    "rct": ("SPIRIT 2025", SPIRIT_2025_ITEMS, SPIRIT_2025_PROVENANCE),
    "systematic_review": ("PRISMA-P 2015", PRISMA_P_2015_ITEMS, PRISMA_P_2015_PROVENANCE),
}

_NO_ITEM_LIST_REASON: dict = {}

# Mọi key phải là mã CANON — khoá theo bí danh là lỗi đã mắc (xem docstring module)
assert all(S.canonical_design_code(k) == k for k in _PROTOCOL_CHECKLIST_BY_DESIGN)
assert all(S.canonical_design_code(k) == k for k in _NO_ITEM_LIST_REASON)


def pmid_tai_lieu_chuan(design_code: str | None = None) -> frozenset:
    """PMID của bài CHUẨN ĐỀ CƯƠNG mà chính hệ thống chèn vào đề cương (SPIRIT 2025, PRISMA-P 2015 — nguồn đã xác minh
    ghi ở *_PROVENANCE). Bộ kiểm đề cương (check_de_cuong R4) dùng tập này để KHÔNG gắn «nghi bịa» cho trích dẫn do hệ
    chèn (06/10/2026 — chuỗi thật SR/MA tới G10 bị chặn «nghi bịa: 25554246»). Không miễn kiểm rút bài: G10-AUTO-05
    vẫn đòi A12 phủ các PMID này trước khi phát hành.

    `design_code` (16/11/2026): chỉ PMID chuẩn đề cương mà G10 SẼ chèn cho thiết kế đó (RCT ⇒ SPIRIT 2025, tổng quan ⇒
    PRISMA-P 2015; thiết kế khác ⇒ rỗng). Người kiểm trích dẫn đưa tập này vào A12 NGAY ở G7 — kiểm muộn ở G10 thì
    ghi lại biên nhận A12 làm vỡ manifest G9 đã khoá (giả lập trọn vòng: tổng quan bị chặn G10 vì PMID 25554246)."""
    tap = set()
    if design_code is not None:
        muc = _PROTOCOL_CHECKLIST_BY_DESIGN.get(S.canonical_design_code(design_code))
        nguon_chon = (muc[2],) if muc else ()
    else:
        nguon_chon = (SPIRIT_2025_PROVENANCE, PRISMA_P_2015_PROVENANCE)
    for nguon in nguon_chon:
        for gia_tri in nguon.values():
            if isinstance(gia_tri, str):
                tap.update(re.findall(r"PMID (\d{6,9})", gia_tri))
    return frozenset(tap)


def cap_doi_pmid_tai_lieu_chuan() -> dict:
    """{DOI (chữ thường) → PMID} của bài CHUẨN ĐỀ CƯƠNG mà hệ thống chèn — cặp ĐÃ XÁC MINH ghi ở *_PROVENANCE
    («doi:… (PMID …)»). 06/10/2026: A12 (run_g10_assemble) dùng để nhận ra DOI in KÈM PMID đã kiểm rút bài, không bắt
    bác sĩ tra Retraction Watch tay cho chính tài liệu chuẩn của hệ."""
    cap = {}
    for nguon in (SPIRIT_2025_PROVENANCE, PRISMA_P_2015_PROVENANCE):
        for gia_tri in nguon.values():
            if isinstance(gia_tri, str):
                for doi, pmid in re.findall(r"doi:(\S+?)\s*\(PMID (\d{6,9})", gia_tri):
                    cap[doi.rstrip(".,;").lower()] = pmid
    return cap


def cap_doi_pmid_he_thong() -> dict:
    """{DOI → PMID} của MỌI tài liệu chuẩn/phương pháp hệ chèn vào văn bản cổng: cặp chuẩn đề cương
    (`cap_doi_pmid_tai_lieu_chuan`) + cặp của bảng căn cứ cỡ mẫu G3 (g3_quality_gate.STANDARDS_BASIS — Piaggio 2012, van
    Smeden 2016, Ogundimu 2016, Riley 2020…; đối chiếu PubMed 17/11/2026).

    Thêm 17/11/2026: hệ chèn các DOI của bảng G3 vào đề cương lắp G10 / bản thảo G7 nhiều chỗ KHÔNG kèm PMID ⇒ TLTK đề
    cương nộp không nhận ra là nguồn, trục trich_dan_tong_quan báo «dẫn nguồn chưa có trong TLTK». Tách hàm riêng để
    `cap_doi_pmid_tai_lieu_chuan` giữ bất biến «⊆ pmid_tai_lieu_chuan()» mà check_de_cuong R4 dựa vào."""
    cap = dict(cap_doi_pmid_tai_lieu_chuan())
    try:
        import g3_quality_gate as G3Q  # noqa: PLC0415 — nạp trễ: g3_quality_gate kéo theo cổng/độ tươi
    except ImportError:
        return cap
    for muc in getattr(G3Q, "STANDARDS_BASIS", ()) or ():
        doi, pmid = str(muc.get("doi") or "").strip(), str(muc.get("pmid") or "").strip()
        if doi and re.fullmatch(r"\d{6,9}", pmid):
            cap.setdefault(doi.rstrip(".,;").lower(), pmid)
    return cap


#: 24/12/2026 — mô-đun của hệ CHỈ dẫn tài liệu phương pháp và chuẩn báo cáo (đối chiếu tên cả 234 bài với PubMed: không
#: bài nào là bằng chứng lâm sàng). Mô-đun có dẫn bài lâm sàng (thang điểm, dữ liệu đối chứng, bản thảo mẫu) không vào đây.
MO_DUN_PHUONG_PHAP = (
    "bien_the_thiet_ke", "co_mau_bien_the", "phan_tich_thiet_ke_dac_thu", "g1_design_blocks", "g1_quality_gate",
    "g3_quality_gate", "g4_quality_gate", "run_g1_auto", "run_g2_auto", "run_g3_auto", "run_g4_auto",
    "dinh_nghia_thay_the", "protocol_checklist_items", "chuan_bao_cao_items", "hon_hop", "du_bao_sai_lech",
    "g4_bo_sung_muc_19", "tieu_chi_chuan_de_cuong", "kiem_chuan_de_cuong_theo_muc", "gia_dinh_mo_hinh", "pls_sem",
    "goi_y_thiet_ke", "skill_standards", "tieu_chi_ban_thao")


@lru_cache(maxsize=1)
def pmid_phuong_phap_cua_he() -> frozenset:
    """PMID của mọi tài liệu PHƯƠNG PHÁP và chuẩn báo cáo mà hệ dẫn (24/12/2026), đọc thẳng từ mã nguồn của
    `MO_DUN_PHUONG_PHAP` và các mô-đun mô hình (`mo_hinh_*.py`) nên thêm nguồn mới không phải sửa danh sách.

    Vì sao: bảng bằng chứng của đề cương nộp chỉ loại các bài ở `cap_doi_pmid_he_thong` (bảng căn cứ G3); 57 đề cương
    giả lập vẫn xếp Hiemstra 2019, Gamble 2017, ROBINS-I, Seaman 2015… vào bảng «tài liệu liên quan đến đề tài» với loại
    «Nghiên cứu quan sát» hay «Thử nghiệm ngẫu nhiên»."""
    thu_muc = Path(__file__).resolve().parent
    tap = set()
    for tep in [thu_muc / f"{ten}.py" for ten in MO_DUN_PHUONG_PHAP] + sorted(thu_muc.glob("mo_hinh_*.py")):
        if tep.is_file():
            tap.update(a or b for a, b in _RE_PMID_TRONG_MA.findall(tep.read_text(encoding="utf-8")))
    return frozenset(tap)


_RE_PMID_TRONG_MA = re.compile(r"PMID[:\s]*(\d{6,9})|[\"'](\d{7,8})[\"']")


def items_for_design(design_code: Optional[str]):
    """(tên chuẩn, tuple item, provenance) cho thiết kế có checklist protocol theo mục; None nếu không.

    Nhận cả mã canon lẫn bí danh pipeline ('rct_parallel', 'RCT'…). Thiết kế quan sát
    (cohort/case-control/cross-sectional) KHÔNG có checklist protocol theo mục được chấp nhận
    rộng rãi (STROBE là chuẩn BÁO CÁO) — trả None là sự thật, không phải thiếu sót."""
    return _PROTOCOL_CHECKLIST_BY_DESIGN.get(S.canonical_design_code(design_code) or "")


def missing_item_list_reason(design_code: Optional[str]):
    """(tên chuẩn, lý do) khi thiết kế CÓ chuẩn protocol nhưng kho CHƯA có danh mục item.

    Sau khi thêm PRISMA-P 2015 (13/09/2026), `_NO_ITEM_LIST_REASON` hiện RỖNG — cả hai
    thiết kế có chuẩn protocol theo mục (RCT/SPIRIT, tổng quan hệ thống/PRISMA-P) đều đã
    có danh mục. Hàm và bảng tra vẫn giữ nguyên cơ chế cho thiết kế TƯƠNG LAI có chuẩn
    protocol nhưng kho chưa kịp lấy danh mục — không xoá, tránh phải viết lại khi cần."""
    return _NO_ITEM_LIST_REASON.get(S.canonical_design_code(design_code) or "")
