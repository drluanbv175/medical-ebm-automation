#!/usr/bin/env python3
"""Kiểm TỔNG QUAN TÀI LIỆU G0 bằng Claude API — G0-T3 (tổng hợp bằng chứng) · G0-T4 (khoảng trống). THÍ ĐIỂM 18/11/2026.

VÌ SAO: bác sĩ 18/11/2026 chọn thí điểm API ở hai khâu giá trị cao nhất — «A12 (câu khẳng định có khớp bài gốc
không) và tổng quan tài liệu G0-T3/T4. Sau đó phù hợp thì hãy xây dựng vào hệ thống nghiên cứu». G0-T3/T4 hiện chỉ
có kiểm CẤU TRÚC (`g0_tong_hop.kiem_tong_hop`/`kiem_khoang_trong`): máy không biết bảng sàng lọc ghi đúng thiết kế /
mức liên quan / tóm tắt so với bài gốc không, đoạn tổng hợp có nói đúng điều bài nói không, và phát biểu khoảng trống
có bị chính các bài «liên quan trực tiếp» trả lời rồi không — phần đó trước nay chỉ đánh giá chéo bằng agent (mỗi lần
hội đồng nhiều agent phải hỏi bác sĩ).

BA PHẦN (mỗi phần một kiểu lượt gọi; lời dặn dùng chung cache):
  A. Bảng sàng lọc (`sang_loc` + `nguon_bo_sung` + `sang_loc_khong_loc`): từng bài ↔ tiêu đề + abstract: thiết kế ·
     mức liên quan với PICO ĐÃ CHỐT (`study_meta → gate_params.G0`) · tóm tắt.
  B. Đoạn `tong_hop` + `muc_bang_chung_sau_sang_loc`: mỗi câu dẫn PMID/DOI ↔ abstract — dùng NGUYÊN lời dặn + máy kiểm
     lại của `kiem_noi_dung_trich_dan` (A12, đã sửa theo nhãn bác sĩ 18/11).
  C. Khoảng trống (`G0_KHOANG_TRONG`): phát biểu + loại + mức tính mới ↔ các bài agent xếp «liên quan trực tiếp».
MÁY KIỂM LẠI câu trả lời: mọi «trích» phải có NGUYÊN VĂN trong abstract của đúng bài (phần C: hoặc trong phát biểu
khoảng trống); định danh nêu ra phải thuộc danh sách được giao; số trong tóm tắt của agent phải có trong abstract.
Không khớp ⇒ «máy không xác minh được căn cứ» — không bao giờ coi lời model là đúng khi chưa kiểm được.

TOÀN VĂN (14/12/2026, CAPA-20261214-01): tóm tắt [7] của C1a viết «đo thời gian chờ khám», còn toàn văn mục 2.5 ghi thời
gian chờ «được trích xuất trên hệ thống bệnh án điện tử» — chấm theo abstract thì ô sai được phán «trung_thuc» và lỗi
lan xuống G1 và đề cương. Nay bài nào có tệp toàn văn trong kho của đề tài (`toan_van_oa/PMID-<pmid>_*.xml`,
`toan_van_tltk/PMID-<pmid>*.pdf` hoặc `toan_van_tltk/DOI-<doi>.pdf`) thì cả ba phần gửi kèm ĐOẠN PHƯƠNG PHÁP trích từ
toàn văn (từ đề mục Methods/Đối tượng và phương pháp tới đề mục Kết quả, tối đa `TOI_DA_PHUONG_PHAP` ký tự); thiết kế,
cách đo biến số, cỡ mẫu chấm theo toàn văn; «trích» được phép lấy từ đoạn đó và máy kiểm nguyên văn trên cả đoạn đó.
Tệp không khớp tiêu đề bài (nghi gắn nhầm) hoặc không tìm được đề mục phương pháp ⇒ KHÔNG dùng, ghi lý do vào báo cáo;
mỗi mục phần A ghi `doi_chieu` = «toan_van» hay «abstract» — báo cáo không bao giờ ngầm coi abstract là toàn văn.

Ranh giới: TƯ VẤN, chỉ cảnh báo — không sửa tệp G0, không ghi gate_params, không mở/chặn cổng. CHẠY KHÔ mặc định (in
số lượt gọi + ước chi phí); `--goi-api` mới lấy abstract + gọi API (tính phí, đi qua trần chi phí tháng của
`api_claude_nc`) + ghi báo cáo `exports/<mã>/kiem_may_api/G0_KIEM_TONG_QUAN_<mã>.{md,json}`. Độ đúng đo bằng nhãn bác
sĩ qua `duyet_kiem_may_api.py` (loại báo cáo «G0»). Cần bác sĩ kiểm chứng.

Mã thoát: 0 không có gì cần xem · 1 có mục cần agent phân xử · 2 không kiểm được (thiếu tệp/khoá/abstract/API) ·
3 tham số sai.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tools"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import api_claude_nc as API  # noqa: E402
import g0_tong_hop as GTH  # noqa: E402
import kiem_noi_dung_trich_dan as KND  # noqa: E402
import kiem_trich_dan_toan_van as KTV  # noqa: E402

NGUON = "kiem_tong_quan_g0_api"
SO_BAI_MOI_LO = 8
TOI_DA_PHUONG_PHAP = 4000  # ký tự đoạn phương pháp mỗi bài (~1.500 token tiếng Việt)
TOKEN_DOAN_PHUONG_PHAP = 1500
TEN_BAO_CAO = "G0_KIEM_TONG_QUAN_{s}"
NHOM_BAI = ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc")
MUC_A = {
    "thiet_ke": ("dung", "sai", "khong_du_thong_tin"),
    "lien_quan": ("hop_ly", "khong_hop_ly", "khong_du_thong_tin"),
    "tom_tat": ("trung_thuc", "sai_lech", "khong_du_thong_tin"),
}
MUC_A_DAT = {"dung", "hop_ly", "trung_thuc", "khong_du_thong_tin"}
LOAI_C = ("da_tra_loi", "novelty_khong_khop", "tuyet_doi_hoa", "loai_khong_khop")
LOAI_C_TRICH_BAI = ("da_tra_loi", "novelty_khong_khop")
TEN = {"thiet_ke": "thiết kế", "lien_quan": "mức liên quan", "tom_tat": "tóm tắt",
       "da_tra_loi": "khoảng trống đã có bài trả lời",
       "novelty_khong_khop": "mức tính mới không khớp bằng chứng", "tuyet_doi_hoa": "phát biểu tuyệt đối hoá",
       "loai_khong_khop": "loại khoảng trống không khớp phát biểu"}

HE_THONG_A = (
    "Bạn là người chấm chéo nhiệm vụ G0-T3 (tổng hợp bằng chứng) của một đề cương nghiên cứu y khoa. Với MỖI bài được "
    "giao, chỉ dựa trên TIÊU ĐỀ + LOẠI XUẤT BẢN + ABSTRACT và — khi có — ĐOẠN PHƯƠNG PHÁP TỪ TOÀN VĂN được cung cấp, "
    "cùng PICO đã chốt (không dùng trí nhớ về bài báo), chấm ba trường mà agent đã ghi trong bảng sàng lọc. Bài có "
    "đoạn toàn văn: thiết kế, CÁCH ĐO biến số (đo trực tiếp hay trích từ hồ sơ/phần mềm), cỡ mẫu và quần thể chấm THEO "
    "TOÀN VĂN — abstract nói khác toàn văn thì toàn văn thắng:\n"
    "- thiet_ke: dung (thiết kế agent ghi khớp abstract) · sai (abstract cho thấy thiết kế khác, vd ghi «thử nghiệm "
    "ngẫu nhiên» mà là cắt ngang) · khong_du_thong_tin;\n"
    "- lien_quan: agent xếp truc_tiep / gian_tiep / khong so với PICO. hop_ly · khong_hop_ly (ghi trong ly_do mức nên "
    "là gì) · khong_du_thong_tin. Chấm ĐÚNG theo THANG bác sĩ đã chốt (không dùng định nghĩa khác):\n"
    + GTH.thang_lien_quan() + "\n"
    "- tom_tat: trung_thuc · sai_lech (số liệu, chiều hiệu ứng hoặc quần thể khác abstract) · khong_du_thong_tin. Phần "
    "nhận xét của agent về mức liên quan («khác bối cảnh», «chạm trục…») không phải tóm tắt — không chấm.\n"
    "Luật: mức sai / khong_hop_ly / sai_lech phải kèm «trich» là cụm NGUYÊN VĂN ≤ 25 từ chép đúng từng chữ từ tiêu đề, "
    "abstract hoặc đoạn toàn văn của CHÍNH bài đó, và ly_do ≤ 30 từ tiếng Việt; mức khác để trich rỗng. Không chắc thì "
    "khong_du_thong_tin — KHÔNG đoán. Trả DUY NHẤT một đối tượng JSON: "
    '{"ket_qua":[{"id":"B001","thiet_ke":{"muc":"dung","trich":"","ly_do":""},'
    '"lien_quan":{"muc":"hop_ly","trich":"","ly_do":""},"tom_tat":{"muc":"trung_thuc","trich":"","ly_do":""}}]}'
    " — đủ mọi id được giao, không thêm id lạ."
)

HE_THONG_C = (
    "Bạn là người chấm chéo nhiệm vụ G0-T4 (khoảng trống nghiên cứu) của một đề cương y khoa. Được cho: PICO đã chốt; "
    "PHÁT BIỂU KHOẢNG TRỐNG, loại khoảng trống, mức tính mới và ý nghĩa mà agent đề xuất; các bài agent xếp «liên quan "
    "trực tiếp» (tiêu đề + loại xuất bản + abstract, kèm đoạn phương pháp từ toàn văn khi có — cách đo/thiết kế theo "
    "toàn văn). Chỉ dựa trên văn bản được cho, tìm vấn đề CÓ CĂN CỨ:\n"
    "- da_tra_loi: một bài được cho đã trả lời ĐÚNG câu hỏi PICO trong CÙNG quần thể và bối cảnh mà phát biểu nói "
    "«chưa có» (cùng chủ đề nhưng khác nước/bối cảnh/kết cục thì KHÔNG tính);\n"
    "- novelty_khong_khop: mức tính mới khai không khớp bằng chứng (vd «mới hoàn toàn» trong khi có bài cùng câu "
    "hỏi);\n"
    "- tuyet_doi_hoa: phát biểu khẳng định tuyệt đối («chưa từng», «lần đầu tiên») vượt phạm vi tìm đã khai;\n"
    "- loai_khong_khop: loại khoảng trống khai không khớp nội dung phát biểu.\n"
    "Luật: da_tra_loi / novelty_khong_khop ghi «dinh_danh» đúng như danh sách (vd «PMID 12345678» hoặc «doi:10.x/y») "
    "và «trich» NGUYÊN VĂN ≤ 25 từ từ abstract hoặc đoạn toàn văn của CHÍNH bài đó; tuyet_doi_hoa / "
    "loai_khong_khop để dinh_danh rỗng và "
    "trích NGUYÊN VĂN từ phát biểu/ý nghĩa. ly_do ≤ 40 từ tiếng Việt. Không có vấn đề có căn cứ thì trả danh sách "
    'rỗng — KHÔNG bịa vấn đề cho có. Trả DUY NHẤT JSON: {"van_de":[{"loai":"da_tra_loi","dinh_danh":"PMID 1",'
    '"trich":"…","ly_do":"…"}]}'
)


# ── đọc đầu vào ───────────────────────────────────────────────────────────────────────────────────────────────────

def _van_tay_ung_vien(study: str, gate: str, goc: Path) -> Dict[str, Any]:
    """QĐ-5 (bác sĩ duyệt 21/12/2026 «Duyệt B — hai pha, không chờ (Khuyến nghị)»): dấu vân tay nội dung khoá của khâu
    lúc chạy lượt kiểm — chuẩn khoá chỉ DAT khi dấu này bằng dấu của bản ứng viên (`duyet_kiem_may_api`)."""
    import duyet_kiem_may_api as DKM  # noqa: PLC0415

    return DKM.van_tay_ung_vien(study, gate, goc)

def pico_da_chot(out_dir: Path) -> str:
    """PICO đã chốt (study_meta → gate_params.G0) dạng văn bản ngắn cho lời nhắn. Thiếu ⇒ chuỗi rỗng."""
    try:
        g0 = (json.loads((Path(out_dir) / "study_meta.json").read_text(encoding="utf-8")).get("gate_params") or {}
              ).get("G0") or {}
    except (OSError, ValueError):
        return ""
    nhan = (("population", "Quần thể (P)"), ("intervention", "Can thiệp/phơi nhiễm (I/E)"),
            ("comparison", "So sánh (C)"), ("primary_outcome", "Kết cục chính (O)"),
            ("primary_outcome_measure", "Cách đo kết cục chính"), ("question_type", "Loại câu hỏi"))
    ra = [f"- {t}: {str(g0[k])[:500]}" for k, t in nhan if str(g0.get(k) or "").strip()]
    # 18/11/2026 (thí điểm BTM): thiếu danh sách kết cục PHỤ thì máy chấm hạ bài đo kết cục phụ (kê ACEi/ARB, SGLT2i;
    # BTM chưa ghi chẩn đoán) xuống «không liên quan» — bác sĩ chốt: đo đúng một kết cục đã chốt là trực tiếp.
    kc = g0.get("outcomes")
    if isinstance(kc, list) and kc:
        ra.append("- Mọi kết cục đã chốt (chính + phụ):\n" + "\n".join(f"  · {str(x)[:300]}" for x in kc))
    return "\n".join(ra)


def bai_cua_g0(th: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Mọi bài của bảng sàng lọc G0-T3, mỗi bài một mã B001… (theo thứ tự nhóm rồi thứ tự trong nhóm)."""
    ra: List[Dict[str, Any]] = []
    for nhom in NHOM_BAI:
        for b in th.get(nhom) or []:
            if not isinstance(b, dict):
                continue
            pm = str(b.get("pmid") or "").strip()
            doi = str(b.get("doi") or "").strip().lower()
            if not (re.fullmatch(r"\d{6,9}", pm) or doi.startswith("10.")):
                continue
            ra.append({"id": f"B{len(ra) + 1:03d}", "nhom": nhom, "pmid": pm or None, "doi": doi or None,
                       "thiet_ke_that": str(b.get("thiet_ke_that") or ""), "lien_quan": str(b.get("lien_quan") or ""),
                       "tom_tat": str(b.get("tom_tat") or ""), "ly_do": str(b.get("ly_do") or "")})
    return ra


def dinh_danh(b: Dict[str, Any]) -> str:
    return f"PMID {b['pmid']}" if b.get("pmid") else f"doi:{b.get('doi')}"


def lay_abstract_bai(bai: Sequence[Dict[str, Any]], lay=None, lay_doi=None) -> Tuple[Dict[str, Dict], Dict[str, str]]:
    """({dinh_danh: bản ghi có abstract}, {dinh_danh: lý do không dùng được}) — PubMed theo PMID, Europe PMC/Crossref
    cho bài chỉ có DOI (dùng chung đường lấy của A12). `lay`/`lay_doi` tiêm được cho kiểm thử."""
    if lay is None:
        from app.sources.pubmed import PubMedClient  # noqa: PLC0415

        lay = PubMedClient().fetch_abstracts
    pmids = sorted({b["pmid"] for b in bai if b.get("pmid")})
    ban: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(pmids), 100):
        ban.update(lay(pmids[i:i + 100]) or {})
    dung: Dict[str, Dict] = {}
    ly_do: Dict[str, str] = {}
    for b in bai:
        if not b.get("pmid"):
            continue
        r = ban.get(b["pmid"]) or {}
        if r.get("status") != "resolved" or not str(r.get("abstract") or "").strip():
            ly_do[dinh_danh(b)] = f"{r.get('status', 'không có')} — {r.get('reason', 'không có abstract')}".strip(" —")
        else:
            dung[dinh_danh(b)] = r
    chi_doi = sorted({b["doi"] for b in bai if not b.get("pmid") and b.get("doi")})
    if chi_doi:
        bd = (lay_doi or KND.lay_abstract_theo_doi)(chi_doi) or {}
        for d in chi_doi:
            r = bd.get(d) or {}
            if r.get("status") != "resolved" or not str(r.get("abstract") or "").strip():
                ly_do[f"doi:{d}"] = f"{r.get('status', 'không có')} — {r.get('reason', '')}".strip(" —")
            else:
                dung[f"doi:{d}"] = r
    return dung, ly_do


# ── toàn văn trong kho của đề tài (CAPA-20261214-01) ──────────────────────────────────────────────────────────────
_SO_DE_MUC = r"^[ \t]*(?:[IVX]+\.|\d+(?:\.\d+)*\.?)?[ \t]*"
_DE_MUC_PP = re.compile(
    _SO_DE_MUC + r"(?:(?:materials?|patients?|subjects?|participants?|research\s+design)\s+and\s+methods|methods?|"
    r"methodology|material(?:es)?\s+y\s+m[ée]todos|m[ée]todos?|mat[ée]riels?\s+et\s+m[ée]thodes|m[ée]thodes|"
    r"đối\s+tượng\s+và\s+phương\s+pháp(?:\s+nghiên\s+cứu)?|phương\s+pháp\s+nghiên\s+cứu)[ \t]*$",
    re.I | re.M)
_DE_MUC_KQ = re.compile(_SO_DE_MUC + r"(?:results?|resultados|r[ée]sultats|kết\s+quả(?:\s+nghiên\s+cứu)?)[ \t]*$",
                        re.I | re.M)


#: Thư mục kho toàn văn của đề tài chứa PDF đặt theo DOI — `toan_van_trong_nuoc/` là kho bài tạp chí trong nước (15/12/
#: 2026: phân xử lượt API đo được BTM mục 44–46 «máy sai» vì công cụ không quét thư mục này).
THU_MUC_PDF = ("toan_van_tltk", "toan_van_trong_nuoc")


def tep_toan_van(out_dir: Path, pmid: Optional[str], doi: Optional[str]) -> List[Path]:
    """Mọi tệp toàn văn ỨNG VIÊN của bài trong kho đề tài, theo thứ tự ưu tiên: PMC XML → PDF đặt tay theo PMID → theo
    DOI (bản Unpaywall hậu tố «_UPW» trước, rồi bản thường) ở `THU_MUC_PDF`. Không trùng tệp. CHƯA xét điều khoản gửi
    API — `chia_dieu_khoan` mới quyết định tệp nào được gửi."""
    ung: List[Path] = []
    if pmid:
        ung += sorted((out_dir / "toan_van_oa").glob(f"PMID-{pmid}_*.xml"))
        ung += sorted((out_dir / "toan_van_tltk").glob(f"PMID-{pmid}*.pdf"))
    if doi:
        goc = _goc_doi(doi)
        for thu_muc in THU_MUC_PDF:
            ung += [out_dir / thu_muc / f"{goc}_UPW.pdf", out_dir / thu_muc / f"{goc}.pdf"]
    return [p for p in dict.fromkeys(ung) if p.is_file()]


def _goc_doi(doi: str) -> str:
    return f"DOI-{doi.strip().lower().replace('/', '_')}"


def chia_dieu_khoan(ung: Sequence[Path], doi: Optional[str]) -> Tuple[List[Path], List[str]]:
    """(tệp ĐƯỢC gửi Claude API, lý do từng tệp KHÔNG được gửi) theo `KTV.duoc_gui_api` — lời duyệt của bác sĩ
    15/12/2026 «Duyệt a,b và c»: chỉ gửi bản có giấy phép mở hoặc bài tạp chí trong nước; bản thuê bao (uỷ quyền NXB
    chỉ cho đọc qua Chrome) chỉ ghi «có trong kho, không gửi» để agent phân xử biết máy chỉ đọc abstract."""
    duoc: List[Path] = []
    khong: List[str] = []
    for p in ung:
        ok, ly_do = KTV.duoc_gui_api(p, doi)
        if ok:
            duoc.append(p)
        else:
            khong.append(KTV.ly_do_khong_gui(p, ly_do))
    return duoc, khong


def doan_phuong_phap(van: str) -> str:
    """Từ đề mục phương pháp ĐỨNG RIÊNG MỘT DÒNG (không bắt nhãn «Methods:» của abstract có cấu trúc) tới đề mục kết
    quả, tối đa `TOI_DA_PHUONG_PHAP` ký tự. Không thấy đề mục ⇒ chuỗi rỗng (không đoán đoạn nào là phương pháp)."""
    m = _DE_MUC_PP.search(van)
    if not m:
        return ""
    doan = van[m.start():m.start() + TOI_DA_PHUONG_PHAP]
    k = _DE_MUC_KQ.search(doan, m.end() - m.start())
    return (doan[:k.start()] if k else doan).strip()


def _doc_toan_van(p: Path) -> str:
    try:
        van = KTV.van_pmc_xml(p) if p.suffix.lower() == ".xml" else KTV.van_pdf(p.read_bytes())
    except Exception:  # XML hỏng / PDF không đọc được — không dùng, không đoán
        return ""
    return unicodedata.normalize("NFKC", van or "")


def nap_toan_van(out_dir: Path, bai: Sequence[Dict[str, Any]], tai_lieu: Dict[str, Dict]) -> Dict[str, str]:
    """Thay bản ghi của bài có tệp toàn văn dùng được bằng bản SAO có thêm `toan_van_doan` + `toan_van_nguon` (không
    sửa đối tượng của bên gọi — bản ghi abstract có thể dùng chung); trả {định danh: lý do} cho bài CÓ tệp mà không
    dùng được (ít chữ, nghi gắn nhầm bài, không thấy đề mục phương pháp)."""
    doi_cua = {dinh_danh(b): b.get("doi") for b in bai if b.get("pmid") or b.get("doi")}
    khong_dung: Dict[str, str] = {}
    for dd, r in list(tai_lieu.items()):
        pmid = dd[5:] if dd.startswith("PMID ") else None
        doi = dd[4:] if dd.startswith("doi:") else doi_cua.get(dd)
        ung = tep_toan_van(out_dir, pmid, doi)
        if pmid and not doi:
            # bản ghi G0 chỉ có PMID ⇒ DOI của chính bài từ PubMed (15/12/2026: BTM mục 28, 41, 44–46 «máy sai» vì
            # toàn văn có trong kho mà không được ghép)
            doi = str(r.get("doi") or "").strip() or None
            ung += [x for x in tep_toan_van(out_dir, None, doi) if x not in ung]
        ung, ghi = chia_dieu_khoan(ung, doi)
        for p in ung:
            van = _doc_toan_van(p)
            if len(van) < KTV.CHU_TOI_THIEU:
                ghi.append(f"{p.name}: không có lớp chữ")
                continue
            tu = KTV._tu_dai(str(r.get("title") or ""))
            ty_le = len(tu & KTV._tu_dai(van[:6000])) / len(tu) if tu else 0.0
            if ty_le < KTV.NGUONG_TIEU_DE:
                ghi.append(f"{p.name}: phần đầu chỉ khớp {ty_le:.0%} từ của tiêu đề — nghi gắn nhầm bài")
                continue
            doan = doan_phuong_phap(van)
            if not doan:
                ghi.append(f"{p.name}: không tìm thấy đề mục phương pháp")
                continue
            tai_lieu[dd] = {**r, "toan_van_doan": doan, "toan_van_nguon": p.name}
            break
        else:
            if ghi:
                khong_dung[dd] = "; ".join(ghi)
    return khong_dung


def _phan_toan_van(r: Dict[str, Any]) -> str:
    return (f"\nĐoạn PHƯƠNG PHÁP từ TOÀN VĂN ({r['toan_van_nguon']}):\n{r['toan_van_doan']}"
            if r.get("toan_van_doan") else "")


def _nguon_doi_chieu(r: Dict[str, Any]) -> str:
    """Văn bản máy dùng để kiểm nguyên văn «trích» và số liệu: tiêu đề + abstract (+ đoạn toàn văn khi có)."""
    return f"{r.get('title', '')}\n{r.get('abstract', '')}\n{r.get('toan_van_doan', '')}"


# ── phần A: bảng sàng lọc ─────────────────────────────────────────────────────────────────────────────────────────
def _khoi_bai(b: Dict[str, Any], r: Dict[str, Any]) -> str:
    return (f"[{b['id']}] {dinh_danh(b)}\nTiêu đề: {r.get('title', '')}\n"
            f"Loại xuất bản: {', '.join(r.get('publication_types') or []) or 'không ghi'}\n"
            f"Abstract:\n{r.get('abstract', '')}{_phan_toan_van(r)}\n"
            f"— Agent ghi: thiết kế «{b['thiet_ke_that']}» · mức liên quan "
            f"«{b['lien_quan']}» · tóm tắt «{b['tom_tat']}»"
            + (f" · lý do «{b['ly_do']}»" if b.get("ly_do") else ""))


def loi_nhan_a(lo: Sequence[Dict[str, Any]], tai_lieu: Dict[str, Dict], pico: str) -> str:
    return ("PICO ĐÃ CHỐT:\n" + (pico or "(không có)") + "\n\nBÀI CẦN CHẤM:\n\n"
            + "\n\n---\n\n".join(_khoi_bai(b, tai_lieu[dinh_danh(b)]) for b in lo))


def kiem_tra_a(lo: Sequence[Dict[str, Any]], dl: Any, tai_lieu: Dict[str, Dict]) -> List[Dict[str, Any]]:
    """Máy kiểm lại câu trả lời phần A: đủ id, mức hợp lệ, trích nguyên văn, số trong tóm tắt agent có trong
    abstract."""
    theo = {str(m.get("id")): m for m in (dl.get("ket_qua") if isinstance(dl, dict) else None) or []
            if isinstance(m, dict)}
    ra: List[Dict[str, Any]] = []
    for b in lo:
        r = tai_lieu[dinh_danh(b)]
        nguon = _nguon_doi_chieu(r)
        m = theo.get(b["id"])
        for truong, hop_le in MUC_A.items():
            o = (m or {}).get(truong) if isinstance((m or {}).get(truong), dict) else None
            kq = {"id": b["id"], "dinh_danh": dinh_danh(b), "nhom": b["nhom"], "truong": truong, "co": [],
                  "doi_chieu": "toan_van" if r.get("toan_van_doan") else "abstract"}
            if o is None:
                ra.append({**kq, "muc": "khong_kiem_duoc", "ly_do": "máy không trả kết quả cho trường này"})
                continue
            muc = str(o.get("muc") or "")
            kq.update(muc=muc if muc in hop_le else "khong_kiem_duoc", trich=str(o.get("trich") or "")[:400],
                      ly_do=str(o.get("ly_do") or "")[:300])
            if muc not in hop_le:
                kq["ly_do"] = f"mức lạ «{muc}» — {kq['ly_do']}"
            elif muc not in MUC_A_DAT and not API.co_nguyen_van(kq["trich"], nguon):
                kq["co"].append("can_cu_khong_khop")
                kq["muc"] = "can_xem"
            if truong == "tom_tat" and kq["muc"] == "trung_thuc":
                thieu = [s for s in KND.so_lieu(bo_giay_phep(b["tom_tat"])) if not KND.so_co_trong(s, nguon)]
                if thieu:
                    kq["co"].append("so_khong_thay:" + ",".join(thieu))
            ra.append(kq)
    return ra


#: Ký hiệu giấy phép Creative Commons («CC BY 4.0», «CC BY-NC-ND 4.0», «CC0 1.0») — không phải số liệu của bài
#: (15/12/2026: C1a mục 27 «so_khong_thay:4.0» báo giả từ chú thích giấy phép trong ô tóm tắt).
_GIAY_PHEP = re.compile(r"\bCC(?:0|[\s-]*BY(?:[\s-]*(?:NC|SA|ND))*)[\s-]*\d+(?:\.\d+)?\b", re.I)


def bo_giay_phep(van: str) -> str:
    """Văn bản bỏ ký hiệu giấy phép Creative Commons (kèm số phiên bản) trước khi tách số liệu."""
    return _GIAY_PHEP.sub(" ", str(van or ""))


def can_xem_a(k: Dict[str, Any]) -> bool:
    return k["muc"] in ("sai", "khong_hop_ly", "sai_lech", "can_xem") or any(
        str(x).startswith("so_khong_thay") for x in k.get("co") or [])


# ── phần B: đoạn tổng hợp (lời dặn + máy kiểm của A12) ─────────────────────────────────────────────────────────────
_REF = re.compile(r"PMID[:\s]*(\d{6,9})|\bdoi:\s*(10\.\d{4,9}/[^\s;,)\]]+)", re.I)


#: Danh sách đồng trích dẫn sau MỘT nhãn «PMID a, b và c» (cùng quy tắc `danh_muc_trich_dan.dinh_danh`) — 15/12/2026:
#: `_REF` chỉ đánh số PMID đầu, các số sau dính vào chữ ⇒ phần của bài sau bị chấm bằng bài đầu (BTM mục 47).
_SO_PMID = r"\d{6,9}\b(?![.,]\d{1,5}\b)"
_DS_PMID = re.compile(rf"\bPMIDs?\s*:?\s*{_SO_PMID}(?:\s*(?:,|;|/|&|\bvà\b|\band\b)\s*(?:PMIDs?\s*:?\s*)?{_SO_PMID})+",
                      re.I)


def mo_rong_ds_pmid(van: str) -> str:
    """«PMID a, b và c» → «PMID a, PMID b và PMID c» (giữ nguyên dấu nối) để mỗi số được đánh số riêng."""
    return _DS_PMID.sub(lambda m: re.sub(r"(?:PMIDs?\s*:?\s*)?(\d{6,9})", r"PMID \1", m.group(0), flags=re.I), van)


def doan_tong_hop(th: Dict[str, Any]) -> Tuple[str, Dict[str, int]]:
    """(văn bản đoạn tổng hợp + câu mức bằng chứng đã đổi «PMID n»/«doi:…» thành dấu [k] kiểu A12, {định danh: k}).

    Chuỗi định danh liền nhau («PMID a; PMID b») gộp thành MỘT nhóm «[1, 2]» — để A12 xét cả câu đứng trước nhóm
    (tách rời thì nhóm sau chỉ còn dấu «;» làm đoạn khẳng định)."""
    so: Dict[str, int] = {}
    van = "\n\n".join(x for x in (GTH.muc_sau_sang_loc(th), str(th.get("tong_hop") or "").strip()) if x)

    def _token(m: re.Match) -> str:
        dd = f"PMID {m.group(1)}" if m.group(1) else f"doi:{m.group(2).rstrip('.').lower()}"
        so.setdefault(dd, len(so) + 1)
        return f"⟦{so[dd]}⟧"

    van = _REF.sub(_token, mo_rong_ds_pmid(van))
    van = re.sub(r"⟦\d+⟧(?:\s*[;,]\s*⟦\d+⟧)*",
                 lambda m: "[" + ", ".join(re.findall(r"⟦(\d+)⟧", m.group(0))) + "]", van)
    return van, so


#: Phần chữ giữa ranh giới mệnh đề (hoặc dấu [n] dẫn trước) và một dấu [n] mà CHỈ có dấu câu, ngoặc, gạch nối hay liên
#: từ ⇒ dấu đó có thể MỞ ĐẦU mệnh đề của nó («[n] — mệnh đề», «…: [n] và [m] chuyển …», «…, và [n] ở …»).
_NOI_DAU_DAN = re.compile(r"^[\s\[\](),:;—–-]*(?:(?:và|hoặc|and|or)[\s\[\](),:;—–-]*)*$", re.I)


def _ranh_gioi(s: str, den: int, yeu: bool = False) -> int:
    """Vị trí ngay sau ranh giới mệnh đề ngoài ngoặc gần nhất trước `den` (không có ⇒ 0). Mạnh: «;» «:» «—» « – »;
    `yeu` thêm «, » (dấu phẩy có khoảng trắng sau — phẩy thập phân «84,6» không tính)."""
    muc, dau = 0, 0
    for i, ch in enumerate(s[:den]):
        if ch in "([":
            muc += 1
        elif ch in ")]":
            muc = max(0, muc - 1)
        elif muc == 0 and (ch in ";:—" or (ch == "–" and s[i - 1:i] == " " and s[i + 1:i + 2] == " ")
                           or (yeu and ch == "," and s[i + 1:i + 2] == " ")):
            dau = i + 1
    return dau


def _cham_phay(s: str, tu: int) -> int:
    """Vị trí dấu «;» ngoài ngoặc đầu tiên từ `tu` (không có ⇒ hết câu)."""
    muc = 0
    for i in range(tu, len(s)):
        ch = s[i]
        if ch in "([":
            muc += 1
        elif ch in ")]":
            muc = max(0, muc - 1)
        elif ch == ";" and muc == 0:
            return i
    return len(s)


def cat_doan_dau_dan(ds: Sequence[Any]) -> List[Any]:
    """Sửa «đoạn khẳng định» cho dấu [n] ĐỨNG ĐẦU mệnh đề của nó (15/12/2026).

    `tach_cau_khang_dinh` (A12) gán cho mỗi dấu phần chữ đứng TRƯỚC nó — đúng kiểu văn bản «mệnh đề [n]». Đoạn bổ sung
    CAPA của `tong_hop` G0 lại viết «PMID n — mệnh đề; PMID m — mệnh đề»: máy chấm mệnh đề của [m] bằng bài [n] và
    để [n] không có khẳng định nào — phân xử 14/12/2026 đo được ở BTM mục 55–58 (mục 56 thành «khong_ho_tro» giả);
    C1a có cùng dạng («[9] ở người bệnh tim mạch…, và [10] ở người bệnh HIV»).

    Dấu DẪN khi: (a) từ ranh giới mạnh («;» «:» «—») tới dấu chỉ có dấu câu/liên từ và dấu không nằm trong ngoặc tròn
    (sau dấu không phải «)» — trích dẫn trong ngoặc luôn thuộc phần chữ trước nó); (b) từ dấu phẩy ngoài ngoặc gần
    nhất tới dấu chỉ có liên từ và sau dấu là CHỮ; hoặc (c) nối liền sau một dấu dẫn, chỉ cách bằng liên từ («[n] và
    [m] …»). Đoạn của nhóm dẫn = phần chữ SAU nhóm tới «;» kế tiếp hoặc tới đầu đoạn của nhóm dẫn sau, viết lại dạng
    «mệnh đề [n]» để kiểm số liệu (`phan_cua_tai_lieu`) đọc đúng phần của bài; phần sau nhóm không có chữ/số ⇒ giữ
    nguyên. Dấu theo sau mệnh đề giữ nguyên («([8] và [1] ngược với [9])» không đổi); số dấu không khớp số câu thì
    không đổi gì (không đoán)."""
    ra = list(ds)
    i = 0
    while i < len(ra):
        j = i
        while j < len(ra) and ra[j].cau == ra[i].cau and ra[j].vi_tri == ra[i].vi_tri:
            j += 1
        s = ra[i].cau
        dau = [m for m in KND._DAU.finditer(s) if KND.mo_rong_dau(m.group(1))]
        if len(dau) == j - i and len(dau) > 1:
            moc: List[Optional[int]] = [None] * len(dau)  # đầu đoạn của dấu dẫn; None = dấu theo sau mệnh đề
            for k, m in enumerate(dau):
                sau = s[m.end():].lstrip(" ]")[:1]
                if k and moc[k - 1] is not None and _NOI_DAU_DAN.match(s[dau[k - 1].end():m.start()]):
                    moc[k] = moc[k - 1]
                    continue
                bd = _ranh_gioi(s, m.start())
                if _NOI_DAU_DAN.match(s[bd:m.start()]) and sau != ")":
                    moc[k] = bd
                    continue
                bp = _ranh_gioi(s, m.start(), yeu=True)
                if bp > bd and _NOI_DAU_DAN.match(s[bp:m.start()]) and sau.isalpha():
                    moc[k] = bp
            for k, m in enumerate(dau):
                if moc[k] is None:
                    continue
                cuoi = k
                while cuoi + 1 < len(dau) and moc[cuoi + 1] == moc[k]:
                    cuoi += 1
                het = _cham_phay(s, dau[cuoi].end())
                sau_nhom = [moc[x] for x in range(cuoi + 1, len(dau)) if moc[x] is not None and moc[x] != moc[k]]
                if sau_nhom:
                    het = min(het, sau_nhom[0])
                noi = s[dau[cuoi].end():het].lstrip(" ]—–-:,").rstrip(" ;,")
                if any(ch.isalnum() for ch in noi):
                    ra[i + k] = replace(ra[i + k], doan=f"{noi} [{m.group(1)}]")
        i = j
    return ra


def chay_b(th: Dict[str, Any], tai_lieu_dd: Dict[str, Dict], *, model: str, client: Any = None
           ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    van, so = doan_tong_hop(th)
    cau = cat_doan_dau_dan(KND.tach_cau_khang_dinh(van))
    theo_so = {k: dd for dd, k in so.items()}
    # A12 kiểm nguyên văn trên trường «abstract» ⇒ đoạn toàn văn nối vào đó, có nhãn nguồn (CAPA-20261214-01)
    tai_lieu = {k: {**tai_lieu_dd[dd], "pmid": dd[5:] if dd.startswith("PMID ") else None,
                    "doi": dd[4:] if dd.startswith("doi:") else None,
                    "abstract": str(tai_lieu_dd[dd].get("abstract") or "") + _phan_toan_van(tai_lieu_dd[dd])}
                for k, dd in theo_so.items() if dd in tai_lieu_dd}
    if not cau or not tai_lieu:
        return [asdict(c) for c in cau], [], {"so_lo": 0, "token_vao": 0, "token_ra": 0, "lo_loi": 0, "loi": []}
    ket, tk = KND.chay(cau, tai_lieu, model=model, client=client)
    for c in cau:  # cặp không có abstract ⇒ «không kiểm được» như A12
        ket += [KND.KetQua(c.id, n, "khong_kiem_duoc", f"không có abstract dùng được cho {theo_so.get(n)}")
                for n in c.so if n not in tai_lieu]
    ket.sort(key=lambda k: (k.id, k.so))
    return [asdict(c) for c in cau], [{**asdict(k), "dinh_danh": theo_so.get(k.so)} for k in ket], tk


# ── phần C: khoảng trống ──────────────────────────────────────────────────────────────────────────────────────────
def van_ban_khoang_trong(kt: Dict[str, Any]) -> str:
    nv = kt.get("muc_novelty") if isinstance(kt.get("muc_novelty"), dict) else {}
    return (f"PHÁT BIỂU KHOẢNG TRỐNG: {kt.get('phat_bieu_khoang_trong', '')}\n"
            f"LOẠI KHOẢNG TRỐNG: {', '.join(str(x) for x in kt.get('loai_khoang_trong') or [])}\n"
            f"MỨC TÍNH MỚI: {nv.get('muc', '')}\nÝ NGHĨA: {nv.get('y_nghia', '')}")


def loi_nhan_c(kt: Dict[str, Any], truc_tiep: Sequence[Dict[str, Any]], tai_lieu: Dict[str, Dict], pico: str) -> str:
    khoi = [f"{dinh_danh(b)}\nTiêu đề: {tai_lieu[dinh_danh(b)].get('title', '')}\nLoại xuất bản: "
            f"{', '.join(tai_lieu[dinh_danh(b)].get('publication_types') or []) or 'không ghi'}\nAbstract:\n"
            f"{tai_lieu[dinh_danh(b)].get('abstract', '')}{_phan_toan_van(tai_lieu[dinh_danh(b)])}" for b in truc_tiep]
    return ("PICO ĐÃ CHỐT:\n" + (pico or "(không có)") + "\n\n" + van_ban_khoang_trong(kt)
            + "\n\nCÁC BÀI AGENT XẾP «LIÊN QUAN TRỰC TIẾP»:\n\n" + ("\n\n---\n\n".join(khoi) or "(không có)"))


def kiem_tra_c(dl: Any, kt: Dict[str, Any], truc_tiep: Sequence[Dict[str, Any]], tai_lieu: Dict[str, Dict]
               ) -> List[Dict[str, Any]]:
    duoc_giao = {dinh_danh(b).lower(): dinh_danh(b) for b in truc_tiep}
    phat_bieu = van_ban_khoang_trong(kt)
    ra: List[Dict[str, Any]] = []
    for i, v in enumerate((dl.get("van_de") if isinstance(dl, dict) else None) or [], 1):
        if not isinstance(v, dict):
            continue
        loai = str(v.get("loai") or "")
        k = {"id": f"K{i:02d}", "loai": loai if loai in LOAI_C else "khong_kiem_duoc",
             "dinh_danh": str(v.get("dinh_danh") or "").strip(), "trich": str(v.get("trich") or "")[:400],
             "ly_do": str(v.get("ly_do") or "")[:400], "co": []}
        if loai not in LOAI_C:
            k["ly_do"] = f"loại lạ «{loai}» — {k['ly_do']}"
        elif loai in LOAI_C_TRICH_BAI:
            dd = duoc_giao.get(re.sub(r"\s+", " ", k["dinh_danh"]).lower().replace("doi: ", "doi:"))
            if not dd:
                k["co"].append("dinh_danh_khong_duoc_giao")
            else:
                k["dinh_danh"] = dd
                r = tai_lieu.get(dd) or {}
                if not API.co_nguyen_van(k["trich"], _nguon_doi_chieu(r)):
                    k["co"].append("can_cu_khong_khop")
        elif not API.co_nguyen_van(k["trich"], phat_bieu):
            k["co"].append("can_cu_khong_khop")
        k["muc"] = "can_xem" if k["co"] else ("van_de" if loai in LOAI_C else "khong_kiem_duoc")
        ra.append(k)
    return ra


# ── chạy ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _goi_json(noi_dung: str, he_thong: str, model: str, client: Any, tk: Dict[str, Any]) -> Any:
    for lan in range(KND.SO_LAN_THU_JSON_HONG):
        kq = API.goi(noi_dung, he_thong=he_thong, model=model, effort=API.EFFORT_KIEM,
                     max_tokens=API.MAX_TOKENS_KIEM, client=client, cache_he_thong=True, nguon=NGUON)
        for t in ("token_vao", "token_ra", "token_cache_ghi", "token_cache_doc"):
            tk[t] = tk.get(t, 0) + getattr(kq, t)
        try:
            return API.doc_json(kq.van_ban)
        except API.KetQuaHong:
            if lan + 1 >= KND.SO_LAN_THU_JSON_HONG:
                raise
            tk["lo_thu_lai"] = tk.get("lo_thu_lai", 0) + 1
    return None  # pragma: no cover


def chay(th: Dict[str, Any], kt: Optional[Dict[str, Any]], tai_lieu: Dict[str, Dict], pico: str, *, model: str,
         client: Any = None, lo: int = SO_BAI_MOI_LO) -> Dict[str, Any]:
    """Ba phần A/B/C. Lô hỏng ⇒ mục của lô «không kiểm được» (không đoán); thiếu khoá / chạm trần ⇒ dừng cả lượt."""
    bai = bai_cua_g0(th)
    co_ab = [b for b in bai if dinh_danh(b) in tai_lieu]
    tk: Dict[str, Any] = {"so_lo": 0, "lo_loi": 0, "lo_loi_api": 0, "loi": []}
    ket_a: List[Dict[str, Any]] = [
        {"id": b["id"], "dinh_danh": dinh_danh(b), "nhom": b["nhom"], "truong": "*", "muc": "khong_kiem_duoc",
         "ly_do": "không có abstract dùng được", "co": []} for b in bai if dinh_danh(b) not in tai_lieu]
    for nhom in API.chia_lo(co_ab, lo):
        tk["so_lo"] += 1
        try:
            ket_a += kiem_tra_a(nhom, _goi_json(loi_nhan_a(nhom, tai_lieu, pico), HE_THONG_A, model, client, tk),
                                tai_lieu)
        except (API.ThieuKhoa, API.HetNganSach):
            raise
        except API.LoiApi as exc:
            tk["lo_loi"] += 1
            tk["lo_loi_api"] += 0 if isinstance(exc, API.KetQuaHong) else 1
            tk["loi"].append(str(exc)[:200])
            ket_a += [{"id": b["id"], "dinh_danh": dinh_danh(b), "nhom": b["nhom"], "truong": "*",
                       "muc": "khong_kiem_duoc", "ly_do": f"lô gọi API lỗi: {str(exc)[:120]}", "co": []} for b in nhom]
    cau_b, ket_b, tk_b = chay_b(th, tai_lieu, model=model, client=client)
    for t in ("so_lo", "lo_loi", "token_vao", "token_ra", "token_cache_ghi", "token_cache_doc"):
        tk[t] = tk.get(t, 0) + tk_b.get(t, 0)
    tk["loi"] += tk_b.get("loi") or []
    ket_c: List[Dict[str, Any]] = []
    if kt:
        truc_tiep = [b for b in co_ab if b["lien_quan"] == "truc_tiep" and b["nhom"] != "sang_loc_khong_loc"]
        tk["so_lo"] += 1
        try:
            ket_c = kiem_tra_c(_goi_json(loi_nhan_c(kt, truc_tiep, tai_lieu, pico), HE_THONG_C, model, client, tk),
                               kt, truc_tiep, tai_lieu)
        except (API.ThieuKhoa, API.HetNganSach):
            raise
        except API.LoiApi as exc:
            tk["lo_loi"] += 1
            tk["loi"].append(str(exc)[:200])
            ket_c = [{"id": "K00", "loai": "khong_kiem_duoc", "muc": "khong_kiem_duoc", "dinh_danh": "", "trich": "",
                      "ly_do": f"lượt gọi API lỗi: {str(exc)[:120]}", "co": []}]
    return {"a": sorted(ket_a, key=lambda k: (k["id"], k["truong"])), "cau_b": cau_b, "b": ket_b, "c": ket_c,
            "thong_ke": tk}


def can_xem_b(k: Dict[str, Any]) -> bool:
    return k.get("muc") in ("khong_ho_tro", "ho_tro_mot_phan", "can_xem") or any(
        str(x).startswith("so_khong_thay") for x in k.get("co") or [])


def so_can_xem(kq: Dict[str, Any]) -> int:
    return (sum(1 for k in kq["a"] if can_xem_a(k)) + sum(1 for k in kq["b"] if can_xem_b(k))
            + sum(1 for k in kq["c"] if k.get("muc") in ("van_de", "can_xem")))


# ── báo cáo ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _o(s: Any) -> str:
    """Ô bảng báo cáo — hàm dùng chung `API.o_bang` (không «|», không «**» lẻ)."""
    return API.o_bang(s or "")


def bao_cao_md(study: str, kq: Dict[str, Any], model: str, luc: str, ly_do_tl: Dict[str, str],
               toan_van: Optional[Dict[str, str]] = None, tv_khong_dung: Optional[Dict[str, str]] = None) -> str:
    tk = kq["thong_ke"]
    a_xem = [k for k in kq["a"] if can_xem_a(k)]
    b_xem = [k for k in kq["b"] if can_xem_b(k)]
    c_xem = [k for k in kq["c"] if k.get("muc") in ("van_de", "can_xem")]
    cau = {c["id"]: c for c in kq["cau_b"]}
    d = [f"# Kiểm tổng quan tài liệu G0 bằng máy — {study}", "",
         f"- Lúc {luc} · model `{model}` · {tk.get('so_lo', 0)} lượt gọi ({tk.get('lo_loi', 0)} lỗi) · "
         f"{API.in_chi_phi(tk.get('token_vao', 0), tk.get('token_ra', 0), model)}",
         f"- A. bảng sàng lọc: {len({k['id'] for k in kq['a']})} bài · cần xem {len(a_xem)} trường",
         f"- B. đoạn tổng hợp: {len(kq['cau_b'])} đoạn dẫn nguồn · cần xem {len(b_xem)} cặp",
         f"- C. khoảng trống: {len(c_xem)} vấn đề", "",
         "So với TIÊU ĐỀ + ABSTRACT (PubMed; bài chỉ có mã DOI thì lấy qua Europe PMC/Crossref)"
         + (f", kèm ĐOẠN PHƯƠNG PHÁP TOÀN VĂN cho {len(toan_van)} bài có tệp trong kho đề tài (mục «Đối chiếu toàn "
            "văn»); bài còn lại CHỈ so với abstract." if toan_van else
            " — KHÔNG bài nào có đoạn toàn văn dùng được trong kho đề tài: mọi phán quyết chỉ so với abstract.")
         + " Mọi «trích» đã được máy đối chiếu nguyên văn; không khớp thì xếp «máy không xác minh được căn cứ».", "",
         "## A. Bảng sàng lọc G0-T3 — cần agent phân xử", "",
         "| Mã | Bài | Nhóm | Trường | Máy phán | Lý do / cờ | Căn cứ trong abstract |",
         "|---|---|---|---|---|---|---|"]
    d += [f"| {k['id']} | {_o(k['dinh_danh'])} | {k['nhom']} | {TEN.get(k['truong'], k['truong'])} | {k['muc']} | "
          f"{_o(k.get('ly_do'))}{(' — ' + ', '.join(k['co'])) if k.get('co') else ''} | {_o(k.get('trich'))} |"
          for k in a_xem] or ["| — | — | — | — | Không có trường nào cần xem theo máy | — | — |"]
    d += ["", "## B. Đoạn tổng hợp G0-T3 — cần agent phân xử", "",
          "| Mã | Đoạn | Tài liệu | Mức | Lý do / cờ | Căn cứ |", "|---|---|---|---|---|---|"]
    d += [f"| {k['id']} | {_o((cau.get(k['id']) or {}).get('doan'))[:300]} | {_o(k.get('dinh_danh'))} | "
          f"{KND.TEN_MUC.get(k['muc'], k['muc'])} | {_o(k.get('ly_do'))}"
          f"{(' — ' + ', '.join(k['co'])) if k.get('co') else ''} | {_o(k.get('trich'))} |" for k in b_xem] or [
        "| — | Không có đoạn nào cần xem theo máy | — | — | — | — |"]
    d += ["", "## C. Khoảng trống G0-T4", "", "| Mã | Vấn đề | Bài | Lý do / cờ | Căn cứ |", "|---|---|---|---|---|"]
    d += [f"| {k['id']} | {TEN.get(k['loai'], k['loai'])} | {_o(k.get('dinh_danh')) or '—'} | {_o(k.get('ly_do'))}"
          f"{(' — ' + ', '.join(k['co'])) if k.get('co') else ''} | {_o(k.get('trich'))} |" for k in c_xem] or [
        "| — | Máy không thấy vấn đề có căn cứ | — | — | — |"]
    kkd = [k for k in kq["a"] + kq["b"] + kq["c"] if k.get("muc") == "khong_kiem_duoc"]
    d += ["", "## Không kiểm được", ""] + ([f"- {k.get('id')} {k.get('dinh_danh') or ''}: {k.get('ly_do')}"
                                              for k in kkd] or ["- Không có."])
    d += ["", "## Đối chiếu toàn văn", ""] + ([f"- {k}: đoạn phương pháp từ {v}" for k, v in sorted((toan_van or {})
                                                                                                    .items())]
                                                 or ["- Không bài nào có đoạn toàn văn dùng được."])
    d += [f"- {k}: CÓ tệp nhưng không dùng — {v}" for k, v in sorted((tv_khong_dung or {}).items())]
    d += ["", "## Bài không dùng được abstract", ""] + ([f"- {k}: {v}" for k, v in sorted(ly_do_tl.items())]
                                                        or ["- Không có."])
    if tk.get("loi"):
        d += ["", "## Lỗi lượt gọi", ""] + [f"- {x}" for x in tk["loi"]]
    d += ["", API.DISCLAIMER, ""]
    return "\n".join(d)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_text(encoding="utf-8").encode("utf-8")).hexdigest()  # cùng cách duyet_kiem_may_api


def main(argv: Optional[Sequence[str]] = None, client: Any = None, lay=None, lay_doi=None, goc: Path = REPO) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--study", required=True)
    ap.add_argument("--goi-api", action="store_true", help="lấy abstract + GỌI Claude API (tính phí) + ghi báo cáo")
    ap.add_argument("--model", default=None)
    ap.add_argument("--lo", type=int, default=SO_BAI_MOI_LO, help="số bài mỗi lượt gọi (phần A)")
    ap.add_argument("--ra", help="thư mục ghi báo cáo (mặc định exports/<mã>/kiem_may_api/)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.study):
        print("❌ --study chỉ nhận chữ/số/._-")
        return 3
    out = goc / "exports" / a.study
    th, loi_th = GTH.doc(out, GTH.TEP_TONG_HOP, a.study)
    kt, loi_kt = GTH.doc(out, GTH.TEP_KHOANG_TRONG, a.study)
    if loi_th or not th:
        print(f"⚪ Không kiểm được: {loi_th or GTH.TEP_TONG_HOP.format(study=a.study) + ' chưa có'} (G0-T3).")
        return 2
    try:
        model = API.chon_model(a.model)
    except API.LoiApi as exc:
        print(f"❌ {exc}")
        return 3
    pico = pico_da_chot(out)
    bai = bai_cua_g0(th)
    van_b, so_b = doan_tong_hop(th)
    if not a.goi_api:
        so_lo = len(API.chia_lo(bai, a.lo)) + len(API.chia_lo(KND.tach_cau_khang_dinh(van_b), KND.SO_CAU_MOI_LO)) \
            + (1 if kt else 0)
        vao = (len(API.chia_lo(bai, a.lo)) * (API.uoc_token(HE_THONG_A) + API.uoc_token(pico))
               + len(bai) * (KND.TOKEN_MOI_ABSTRACT + 120) + len(so_b) * KND.TOKEN_MOI_ABSTRACT
               + (API.uoc_token(HE_THONG_C) + KND.TOKEN_MOI_ABSTRACT * sum(1 for b in bai if b["lien_quan"] ==
                                                                            "truc_tiep") if kt else 0))
        co_tv = sum(1 for b in bai if tep_toan_van(out, b.get("pmid"), b.get("doi")))
        vao += co_tv * TOKEN_DOAN_PHUONG_PHAP * 2  # phần A + phần B/C
        ra_tok = API.uoc_token_ra(len(bai) * 3 * 60 + len(so_b) * 90 + (600 if kt else 0), so_lo)
        kh = {"study": a.study, "so_bai": len(bai), "theo_nhom": {n: sum(1 for b in bai if b["nhom"] == n)
                                                                 for n in NHOM_BAI},
              "so_dinh_danh_doan_tong_hop": len(so_b), "co_khoang_trong": bool(kt), "loi_khoang_trong": loi_kt,
              "pico": bool(pico), "so_bai_co_tep_toan_van": co_tv, "so_luot_goi": so_lo,
              "model": model, "effort": API.EFFORT_KIEM, "uoc_tinh": API.in_chi_phi(vao, ra_tok, model),
              "uoc_usd": API.uoc_chi_phi(vao, ra_tok, model)}
        if a.json:
            print(json.dumps(kh, ensure_ascii=False, indent=1))
        else:
            print(f"CHẠY KHÔ — {a.study}: {len(bai)} bài bảng sàng lọc ({kh['theo_nhom']}), {len(so_b)} định danh "
                  f"trong đoạn tổng hợp, khoảng trống: {'có' if kt else 'chưa có tệp'}; PICO đã chốt: "
                  f"{'có' if pico else 'KHÔNG'}; {co_tv}/{len(bai)} bài có tệp toàn văn trong kho đề tài (gửi kèm "
                  "đoạn phương pháp).")
            print(f"Sẽ gọi {so_lo} lượt · ước {kh['uoc_tinh']}. Gọi thật: thêm --goi-api (tính phí).")
        return 0
    try:
        tai_lieu, ly_do_tl = lay_abstract_bai(bai, lay, lay_doi)
        # đoạn tổng hợp có thể dẫn bài ngoài bảng sàng lọc — lấy thêm abstract cho đủ
        them = [{"id": "", "pmid": dd[5:], "doi": None} if dd.startswith("PMID ") else
                {"id": "", "pmid": None, "doi": dd[4:]} for dd in so_b if dd not in tai_lieu and dd not in ly_do_tl]
        if them:
            t2, l2 = lay_abstract_bai(them, lay, lay_doi)
            tai_lieu.update(t2)
            ly_do_tl.update(l2)
    except Exception as exc:  # mạng/NCBI — không kết luận gì
        print(f"⚪ Không lấy được abstract: {type(exc).__name__}: {exc}")
        return 2
    if not tai_lieu:
        print("⚪ Không bài nào có abstract dùng được — KHÔNG kiểm được (không phải «đúng hết»).")
        return 2
    tv_khong_dung = nap_toan_van(out, bai, tai_lieu)
    toan_van = {dd: r["toan_van_nguon"] for dd, r in tai_lieu.items() if r.get("toan_van_doan")}
    try:
        kq = chay(th, kt, tai_lieu, pico, model=model, client=client, lo=a.lo)
    except API.ThieuKhoa as exc:
        print(f"⚪ {exc}")
        API.ghi_nhat_ky_api("skipped", str(exc), 0, NGUON)
        return 2
    except API.HetNganSach as exc:
        print(f"⛔ {exc}")
        return 2
    luc = dt.datetime.now().isoformat(timespec="seconds")
    ra_dir = Path(a.ra) if a.ra else out / "kiem_may_api"
    ra_dir.mkdir(parents=True, exist_ok=True)
    ten = TEN_BAO_CAO.format(s=a.study)
    (ra_dir / f"{ten}.md").write_text(bao_cao_md(a.study, kq, model, luc, ly_do_tl, toan_van, tv_khong_dung),
                                          encoding="utf-8", newline="\n")
    p_th = out / GTH.TEP_TONG_HOP.format(study=a.study)
    p_kt = out / GTH.TEP_KHOANG_TRONG.format(study=a.study)
    (ra_dir / f"{ten}.json").write_text(json.dumps({
        "schema": "kiem_tong_quan_g0/v1", "study": a.study, "tep": p_th.name, "tep_sha256": _sha(p_th),
        "tep_phu": {p_kt.name: _sha(p_kt)} if kt else {}, "luc": luc, "model": model,
        "dau_van_tay_ung_vien": _van_tay_ung_vien(a.study, "G0", goc),  # QĐ-5 khoá hai pha
        "loi_dan_sha256": hashlib.sha256((HE_THONG_A + HE_THONG_C + KND.HE_THONG).encode("utf-8")).hexdigest()[:12],
        "pico": pico, "thong_ke": {k: v for k, v in kq["thong_ke"].items() if k != "loi"},
        "loi": kq["thong_ke"].get("loi", []), "a": kq["a"], "cau_b": kq["cau_b"], "b": kq["b"], "c": kq["c"],
        "bai_khong_dung": ly_do_tl, "toan_van": toan_van, "toan_van_khong_dung": tv_khong_dung,
        "luu_y": API.DISCLAIMER}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    tk = kq["thong_ke"]
    API.ghi_nhat_ky_api("error" if tk["so_lo"] and tk.get("lo_loi_api", 0) == tk["so_lo"] else "ok",
                        "; ".join(tk.get("loi", []))[:200], len(kq["a"]) + len(kq["b"]) + len(kq["c"]), NGUON)
    xem = so_can_xem(kq)
    print(f"{'🟠' if xem else '🟢'} {xem} mục cần agent phân xử · báo cáo {ra_dir / (ten + '.md')}")
    if tk["so_lo"] and tk["lo_loi"] == tk["so_lo"]:
        return 2
    return 1 if xem else 0


if __name__ == "__main__":
    sys.exit(main())
