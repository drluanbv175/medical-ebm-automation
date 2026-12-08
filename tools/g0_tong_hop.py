#!/usr/bin/env python3
"""g0_tong_hop.py — phần ĐỌC BÀI của G0 do agent soạn, tách khỏi bộ sinh A1 (10/10/2026).

★ VÌ SAO TỒN TẠI: hai biên bản đánh giá chéo của hội đồng cổng G0 (C1a, 07/10/2026 — G0-DG-…-0b213597 cho G0-T3,
G0-DG-…-79f9a227 cho G0-T4) trả về sửa vì A1 chỉ là SỐ HIT + TIÊU ĐỀ: không sàng lọc mức liên quan (5/12 bài lạc đề
vẫn được gọi «nền quan sát»), không bảng guideline/văn bản quy phạm, khẳng định phủ định không ghi phạm vi, không có
nháp lý do FINER. Máy KHÔNG đọc bài được — đó là việc của agent nhiệm vụ. Nhưng nếu agent viết thẳng vào A1 thì lần
chạy lại G0 xoá sạch công đọc. Nên công đọc nằm ở HAI TỆP DỮ LIỆU riêng (mỗi agent một tệp, đúng chủ nhiệm vụ),
bộ sinh A1 chỉ TRÌNH BÀY:

  · `G0_TONG_HOP_BANG_CHUNG_<mã>.json` — G0-T3 `tong-quan-y-van`: sàng lọc TỪNG PMID của nền G0 (thiết kế thật · liên
    quan trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung (kèm cách tìm — PRISMA-S), đoạn tóm lược dẫn PMID, kiểm
    rút bài.
  · `G0_KHOANG_TRONG_<mã>.json` — G0-T4 `khoang-trong-nghien-cuu`: bảng guideline/văn bản quy phạm (kể cả văn bản
    trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, trạng thái
    từng nguồn tra, nháp lý do FINER (F và E BẮT BUỘC để PI quyết — máy/agent không tự đánh giá khả thi/đạo đức).

Cả hai là ĐỀ XUẤT: nơi chốt vẫn là `study_meta.json → gate_params.G0` do PI ghi. Mô-đun thuần — không gọi mạng, không
ghi tệp; `kiem_*` trả danh sách lỗi CẤU TRÚC (rỗng = đạt), đúng/sai nội dung khoa học do đánh giá chéo bảo đảm.
Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

TEP_TONG_HOP = "G0_TONG_HOP_BANG_CHUNG_{study}.json"
TEP_KHOANG_TRONG = "G0_KHOANG_TRONG_{study}.json"
SCHEMA_TONG_HOP = "g0/tong_hop_bang_chung/v1"
#: 08/12/2026 (bác sĩ duyệt phương án (b) của gói đánh giá G0, phần (i)): T4 bản v2 thêm đặc trưng khoảng trống theo
#: PICOS + bối cảnh, LÝ DO khoảng trống theo khung Robinson 2011 và tổng quan hệ thống làm nền (Lund 2016). Tệp v1 vẫn
#: ĐỌC được nhưng không đạt kiểm — phải soạn lại theo v2 (phiên bản G0 đã khoá trước ngày hiệu lực: xem
#: `g0_quality_gate.TIEU_CHI_CHUAN_MOI`).
SCHEMA_KHOANG_TRONG = "g0/khoang_trong/v2"
SCHEMA_KHOANG_TRONG_CU = ("g0/khoang_trong/v1",)
#: 08/12/2026 (M2 của gói đánh giá cổng G0): NHÁP câu hỏi của agent `cau-hoi-nghien-cuu` — 2–3 phương án để PI CHỌN và
#: sửa rồi TỰ ghi `gate_params.G0`. Tệp TUỲ CHỌN: vắng ⇒ A1 và kiểm máy y như trước (đề tài cũ/đã khoá không đổi).
#: Máy/agent KHÔNG ghi `gate_params`, KHÔNG đánh dấu phương án «đã chọn» — câu hỏi là quyết định của PI (phân vai).
TEP_NHAP_CAU_HOI = "G0_NHAP_CAU_HOI_{study}.json"
SCHEMA_NHAP_CAU_HOI = "g0/nhap_cau_hoi/v1"
NHAN_MAY_DE_XUAT = "máy đề xuất"
#: Số phương án: ≥ 2 để PI có lựa chọn thật (một phương án duy nhất = máy chọn thay, neo quyết định); ≤ 3 để đọc được.
SO_PHUONG_AN = (2, 3)
#: Khoá gốc thể hiện LỰA CHỌN của PI — máy không được ghi (lựa chọn chỉ sống ở `gate_params.G0` do PI ghi).
_KHOA_LUA_CHON_PI = ("da_chon", "pi_chon", "pi_da_chon", "da_chot", "lua_chon_pi")

LIEN_QUAN = ("truc_tiep", "gian_tiep", "khong")
NHAN_LIEN_QUAN = {"truc_tiep": "trực tiếp", "gian_tiep": "gián tiếp", "khong": "không liên quan"}
#: 18/11/2026 — THANG «mức liên quan» bác sĩ chốt qua 5 câu hỏi (thí điểm kiểm G0 bằng Claude API cho thấy 46/70 phát
#: hiện là bất đồng ĐỊNH NGHĨA giữa agent G0-T3 và máy chấm vì hệ chưa có định nghĩa; câu 5 — bài đo đúng một kết cục
#: PHỤ đã chốt — là trực tiếp). MỘT nguồn cho agent `tong-quan-y-van` và máy chấm `kiem_tong_quan_g0_api` — không tự
#: nới/siết.
DINH_NGHIA_LIEN_QUAN = {
    "truc_tiep": ("cùng quần thể bệnh VÀ đo đúng MỘT kết cục ĐÃ CHỐT của đề tài — kết cục chính HOẶC kết cục phụ "
                  "(ghi rõ kết cục nào) — hoặc đúng khái niệm chính của câu hỏi; KHÁC NƯỚC hay khác bối cảnh VẪN là "
                  "trực tiếp — ghi rõ bối cảnh (khoảng trống trong nước do G0-T4 nêu riêng)"),
    "gian_tiep": ("đúng khái niệm chính nhưng ở QUẦN THỂ CON khác quần thể đề tài (vd người bệnh HIV điều trị ART, "
                  "bệnh viện chuyên khoa so với ngoại trú chung), HOẶC cùng bối cảnh nhưng đo khái niệm GẦN mà không "
                  "phải kết cục nào đã chốt (vd chất lượng dịch vụ SERVPERF thay vì mức hài lòng chung; chỉ đo thời "
                  "gian chờ)"),
    "khong": ("khác khái niệm chính của câu hỏi, KỂ CẢ khi cùng quần thể (vd ngưng thở khi ngủ hay bệnh động mạch "
              "ngoại biên ở người ĐTĐ típ 2 trong đề tài chăm sóc thận; tư vấn dược từ xa trong đề tài hài lòng khám "
              "bệnh)"),
}


#: 21/11/2026 — NGUYÊN TẮC ÁP DỤNG thang (không thêm mức, không đổi ba định nghĩa của bác sĩ): phân xử 99 phát hiện máy
#: C1a/BTM gặp bốn tình huống thang chưa nói rõ; agent và máy chấm từng xếp khác nhau. Bác sĩ cho «tiếp tục cho đúng
#: chuẩn và sự tin cậy cao nhất» sau khi được đề xuất ghi thành luật chung.
NGUYEN_TAC_AP_DUNG = (
    "quần thể RỘNG HƠN có chứa quần thể đề tài (vd nội trú + ngoại trú; chăm sóc ban đầu nói chung): trực tiếp nếu bài "
    "báo cáo số liệu RIÊNG (hoặc so sánh) cho nhóm của đề tài trên kết cục đã chốt; không có số riêng ⇒ gián tiếp",
    "đo HẸP HƠN hay KHÁC CÁCH thao tác hoá kết cục đã chốt (vd chỉ đo UACR khi kết cục chính là cả UACR lẫn creatinin; "
    "một lần đo albumin niệu khi kết cục phụ là bệnh thận mạn theo KDIGO ≥ 3 tháng; tỷ lệ phác đồ thay vì tỷ lệ người "
    "đủ chỉ định) ⇒ gián tiếp",
    "nguồn không thực nghiệm (hướng dẫn, đồng thuận, tổng quan tường thuật, đề cương thử nghiệm) bàn đúng khoảng trống "
    "chăm sóc hay khái niệm chính của đề tài ⇒ gián tiếp (bối cảnh); bàn khái niệm khác ⇒ không",
    "khảo sát nhân viên y tế (nhận thức, thái độ) không đo kết cục nào ở người bệnh ⇒ không",
)


def thang_lien_quan() -> str:
    """Thang mức liên quan dạng văn bản (cho lời dặn agent/máy chấm) + nguyên tắc áp dụng (21/11/2026)."""
    muc = "\n".join(f"- {k} ({NHAN_LIEN_QUAN[k]}): {v};" for k, v in DINH_NGHIA_LIEN_QUAN.items())
    return muc + "\nNguyên tắc áp dụng:\n" + "\n".join(f"  · {x};" for x in NGUYEN_TAC_AP_DUNG)
LOAI_KHOANG_TRONG = ("bang_chung", "quan_the", "boi_canh", "phuong_phap", "cong_cu_do", "ket_cuc", "cap_nhat")
#: Robinson KA, Saldanha IJ, McKoy NA. J Clin Epidemiol 2011;64(12):1325-30 (PMID 21937195,
#: doi:10.1016/j.jclinepi.2011.06.009): khoảng trống được ĐẶC TRƯNG bằng các phần tử PICOS (kèm bối cảnh) và nêu
#: LÝ DO nó tồn tại theo bốn nhóm.
DAC_TRUNG_PICOS = ("quan_the", "can_thiep_phoi_nhiem", "so_sanh", "ket_cuc", "thiet_ke", "boi_canh")
LY_DO_KHOANG_TRONG = {
    "thieu_hoac_khong_chinh_xac": "thông tin thiếu hoặc không chính xác (insufficient or imprecise information)",
    "sai_lech": "thông tin bị sai lệch (biased information)",
    "khong_nhat_quan": "không nhất quán hoặc chưa rõ có nhất quán (inconsistency or unknown consistency)",
    "khong_dung_thong_tin": "không đúng thông tin cần (not the right information)",
}
MUC_NOVELTY = ("moi_hoan_toan", "mo_rong_boi_canh", "nhan_rong_co_kiem_chung", "cap_nhat", "trung_lap")
TRANG_THAI_NGUON = ("day_du", "partial", "chua_tra", "khong_ap_dung")
NGUON_BAT_BUOC = ("pubmed", "clinicaltrials_gov", "who_ictrp")
FINER_KHOA = ("finer_feasible", "finer_interesting", "finer_novel", "finer_ethical", "finer_relevant")
# F và E: agent KHÔNG tự đánh giá (g0_quality_gate G0-HUMAN-05) — nháp chỉ được nêu rủi ro để PI quyết.
FINER_CHI_PI = ("finer_feasible", "finer_ethical")
TIEN_TO_PI = "CẦN PI QUYẾT"

_PMID = re.compile(r"^\d{6,9}$")
_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_PMID_TRONG_VAN = re.compile(r"PMID[:\s]*(\d{6,9})", re.I)
# Khẳng định tuyệt đối mà không chiến lược tìm nào chứng minh được (đề cương C1a §3.5 tự hạ mức đúng vì lý do này).
# Đúng mẫu «hình dạng ngày» của guardrail R2 trong run_g0_auto (nghi ngày sinh ⇒ A1 bị CHẶN): tệp agent viết ngày ISO.
_NGAY_DD_MM = re.compile(r"\b\d{2}[/-]\d{2}[/-](19|20)\d{2}\b")
_TUYET_DOI = re.compile(r"chưa từng|lần đầu tiên|chưa có (?:bất kỳ |một )?nghiên cứu nào|chưa ai nghiên cứu|"
                        r"\bfirst (?:ever|study)\b|\bno (?:previous|prior) stud", re.I)


def _chuoi(v: Any) -> str:
    return v.strip() if isinstance(v, str) else ""


def _ngay_hop_le(v: Any) -> bool:
    try:
        d = date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return False
    return d <= date.today()


def ma_da_kiem_rut_bai(rb: Any) -> Tuple[List[str], List[str]]:
    """(PMID, DOI) mà công cụ ĐÃ kiểm rút bài theo danh sách CÓ CẤU TRÚC `rut_bai.pmid_da_kiem` / `doi_da_kiem`.

    19/11/2026 (bác sĩ duyệt): bộ đối chiếu xuyên cổng trước đây đọc CÂU VĂN tự do của `rut_bai` và coi mọi dãy 7–8
    chữ số là «PMID đã kiểm» — câu «PMID x chưa kiểm được» cũng thành đã kiểm (báo xanh giả về an toàn). Nay chỉ tin
    danh sách mã; câu văn chỉ để người đọc. Mục không phải chuỗi đúng dạng bị bỏ (bộ kiểm báo lỗi riêng)."""
    if not isinstance(rb, dict):
        return [], []
    pm = rb.get("pmid_da_kiem") if isinstance(rb.get("pmid_da_kiem"), list) else []
    do = rb.get("doi_da_kiem") if isinstance(rb.get("doi_da_kiem"), list) else []
    return ([x.strip() for x in pm if isinstance(x, str) and _PMID.match(x.strip())],
            [x.strip() for x in do if isinstance(x, str) and _DOI.match(x.strip())])


def _kiem_ma_da_kiem(rb: Dict[str, Any], nhan: str, loi: List[str]) -> None:
    """`pmid_da_kiem` BẮT BUỘC (danh sách mã, rỗng nếu chưa kiểm mã nào); `doi_da_kiem` tuỳ chọn — đúng dạng, không
    trùng."""
    for khoa, mau, bat_buoc, dang in (("pmid_da_kiem", _PMID, True, "6–9 chữ số"),
                                      ("doi_da_kiem", _DOI, False, "10.xxxx/…")):
        if khoa not in rb and not bat_buoc:
            continue
        ds = rb.get(khoa)
        if not isinstance(ds, list):
            loi.append(f"{nhan}: «rut_bai.{khoa}» cần DANH SÁCH mã mà công cụ đã kiểm rút bài (rỗng nếu chưa kiểm mã "
                       "nào) — bộ đối chiếu xuyên cổng chỉ tin danh sách này, không đọc câu văn của «ket_qua»")
            continue
        sai = [str(x) for x in ds if not (isinstance(x, str) and mau.match(x.strip()))]
        if sai:
            loi.append(f"{nhan}: «rut_bai.{khoa}» có mục sai dạng ({dang}): {', '.join(sai[:5])}")
        tr = sorted({x for x in ds if isinstance(x, str) and ds.count(x) > 1})
        if tr:
            loi.append(f"{nhan}: «rut_bai.{khoa}» trùng mã: {', '.join(tr[:5])}")


def doc(out_dir: Path, mau: str, study: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """(dữ liệu, lỗi đọc). Tệp vắng ⇒ (None, None) — vắng không phải lỗi CẤU TRÚC (bảng trách nhiệm báo «thiếu đầu
    ra» riêng); tệp có mà hỏng ⇒ (None, «lỗi»)."""
    p = Path(out_dir) / mau.format(study=study)
    if not p.is_file():
        return None, None
    try:
        du_lieu = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"{p.name}: không đọc được ({type(exc).__name__})"
    if not isinstance(du_lieu, dict):
        return None, f"{p.name}: gốc phải là object JSON"
    return du_lieu, None


def ma_danh_muc_bo_sung(du_lieu: Any) -> List[str]:
    """Danh mục đọc BỔ SUNG đã chuẩn hoá (11/10/2026): «pmid:<n>» / «doi:<chữ thường>», bỏ trùng, sắp xếp.

    Đây là phần danh mục PI đọc ngoài tập PMID PubMed của G0. Checkpoint ghi lại danh mục này lúc dựng A1 và dấu vân
    tay G0 băm nó ⇒ danh mục đổi thì xác nhận cũ của PI hết hiệu lực (C1a 11/10: PI chốt tính mới trên bản nháp bỏ
    sót 5 DOI trong nước mà hội đồng đã giao, mọi thước đo vẫn xanh)."""
    ra = set()
    for bai in (du_lieu or {}).get("nguon_bo_sung") or [] if isinstance(du_lieu, dict) else []:
        if not isinstance(bai, dict):
            continue
        pmid, doi = _chuoi(str(bai.get("pmid") or "")), _chuoi(bai.get("doi")).lower()
        if _PMID.match(pmid):
            ra.add(f"pmid:{pmid}")
        elif _DOI.match(doi):
            ra.add(f"doi:{doi}")
    return sorted(ra)


def doc_danh_muc_bo_sung(out_dir: Path, study: str) -> Tuple[Optional[List[str]], Optional[str]]:
    """(danh mục, lỗi). Tệp tổng hợp vắng ⇒ ([], None) — chưa có danh mục bổ sung là hợp lệ; tệp hỏng ⇒ (None, lỗi)
    — «không đọc được» KHÔNG phải «không có gì»."""
    du_lieu, loi = doc(out_dir, TEP_TONG_HOP, study)
    if loi:
        return None, loi
    return ma_danh_muc_bo_sung(du_lieu), None


def _quet_pii(nhan: str, du_lieu: Any, loi: List[str]) -> None:
    van = json.dumps(du_lieu, ensure_ascii=False)
    m = _NGAY_DD_MM.search(van)
    if m:
        loi.append(f"{nhan}: ngày «{m.group(0)}» dạng dd/mm/yyyy — viết ISO YYYY-MM-DD (guardrail R2 của G0 coi "
                   "dd/mm/yyyy là nghi ngày sinh và CHẶN A1)")
    try:
        import clinical_checkpoint as CC  # noqa: PLC0415 — bộ mẫu PII dùng chung của hệ
    except ImportError:  # pragma: no cover - lưới an toàn khi chạy rời
        return
    for ten, mau in CC._PII_PATTERNS:
        if mau.search(van):
            loi.append(f"{nhan}: có mẫu định danh ({ten}) — tệp tổng hợp KHÔNG được chứa PII")


def _kiem_dau(du_lieu: Dict[str, Any], schema: str, nhan: str, loi: List[str]) -> None:
    if du_lieu.get("schema") != schema:
        loi.append(f"{nhan}: «schema» phải là «{schema}»")
    if not _chuoi(du_lieu.get("nguoi_soan")):
        loi.append(f"{nhan}: thiếu «nguoi_soan» (agent soạn)")
    if not _ngay_hop_le(du_lieu.get("ngay_soan")):
        loi.append(f"{nhan}: «ngay_soan» phải là ngày ISO YYYY-MM-DD, không ở tương lai")


def _ma_sang_khong_loc(du_lieu: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """PMID → bản ghi của `sang_loc_khong_loc` (bài nhánh KHÔNG lọc đã sàng là lạc đề)."""
    ra: Dict[str, Dict[str, Any]] = {}
    for bai in du_lieu.get("sang_loc_khong_loc") or [] if isinstance(du_lieu.get("sang_loc_khong_loc"), list) else []:
        if isinstance(bai, dict):
            ra[_chuoi(str(bai.get("pmid") or ""))] = bai
    return ra


def _kiem_khong_loc(du_lieu: Dict[str, Any], khong_loc: Dict[str, Any], da_doc: set, nhan: str,
                    loi: List[str]) -> None:
    """17/10/2026 (hội đồng G0 C1a, G0-DG-20261017T100649-43a39c66 RQ5): nhánh KHÔNG lọc thiết kế của lượt tìm G0
    (`G0_pubmed_raw.json → search_provenance.nhanh.khong_loc`) phải được SÀNG ĐỦ — mỗi PMID bộ lọc đã loại nằm ở
    `sang_loc`, `nguon_bo_sung` (bài liên quan) hoặc `sang_loc_khong_loc` (đã sàng, lạc đề — khoá riêng, KHÔNG vào
    dấu vân tay G0 nên bài lạc đề không buộc PI chốt lại). Nhánh vượt trần (số hit > số lấy về) ⇒ phải lấy nốt và ghi
    `khong_loc_vuot_tran`. Trước đây kiểm máy trả [] trong khi 13 PMID chưa ai sàng (có một bài liên quan trực tiếp)."""
    bo_loai = [str(x) for x in khong_loc.get("pmid_bo_loc_da_loai") or []]
    sang = _ma_sang_khong_loc(du_lieu)
    for pmid, bai in sang.items():
        if not _PMID.match(pmid):
            loi.append(f"{nhan}: sang_loc_khong_loc PMID «{pmid}» sai dạng")
            continue
        if bai.get("lien_quan") != "khong" or not _chuoi(bai.get("ly_do")):
            loi.append(f"{nhan}: sang_loc_khong_loc PMID {pmid} chỉ dành cho bài lạc đề — cần lien_quan «khong» + "
                       "«ly_do»; bài liên quan đưa vào «nguon_bo_sung»")
    chua = [p for p in bo_loai if p not in da_doc and p not in sang]
    if chua:
        loi.append(f"{nhan}: nhánh KHÔNG lọc của truy vấn G0 còn {len(chua)}/{len(bo_loai)} PMID bộ lọc đã loại "
                   f"chưa sàng (vd {', '.join(chua[:5])}) — xếp vào «nguon_bo_sung» (liên quan) hoặc "
                   "«sang_loc_khong_loc» (lạc đề, kèm lý do)")
    so_hit, lay_ve = khong_loc.get("so_hit_that"), khong_loc.get("so_bai_lay_ve")
    if isinstance(so_hit, int) and isinstance(lay_ve, int) and so_hit > lay_ve:
        vt = du_lieu.get("khong_loc_vuot_tran")
        ds = [str(x) for x in (vt or {}).get("pmid") or []] if isinstance(vt, dict) else []
        if not isinstance(vt, dict) or not _ngay_hop_le(vt.get("ngay")) or len(ds) < so_hit - lay_ve:
            loi.append(f"{nhan}: nhánh KHÔNG lọc có {so_hit} hit nhưng chỉ lấy về {lay_ve} — lấy nốt "
                       f"{so_hit - lay_ve} bản ghi rồi ghi «khong_loc_vuot_tran» {{ngay ISO, pmid[], cach}}")
        else:
            thieu_vt = [p for p in ds if p not in da_doc and p not in sang]
            if thieu_vt:
                loi.append(f"{nhan}: khong_loc_vuot_tran còn {len(thieu_vt)} PMID chưa sàng (vd "
                           f"{', '.join(thieu_vt[:5])})")


def muc_sau_sang_loc(du_lieu: Any) -> str:
    """Câu mức bằng chứng SAU sàng lọc do agent G0-T3 viết (rỗng nếu chưa có)."""
    return _chuoi((du_lieu or {}).get("muc_bang_chung_sau_sang_loc")) if isinstance(du_lieu, dict) else ""


def kiem_tong_hop(du_lieu: Any, all_pmids: Iterable[Any], khong_loc: Optional[Dict[str, Any]] = None) -> List[str]:
    """G0-T3 — lỗi cấu trúc của `G0_TONG_HOP_BANG_CHUNG_<mã>.json` (rỗng = đạt). `khong_loc` = nhánh KHÔNG lọc của
    `G0_pubmed_raw.json` (có thì đòi sàng đủ — xem `_kiem_khong_loc`)."""
    nhan = "tổng hợp G0-T3"
    if not isinstance(du_lieu, dict):
        return [f"{nhan}: không phải object JSON"]
    loi: List[str] = []
    _kiem_dau(du_lieu, SCHEMA_TONG_HOP, nhan, loi)
    nen = {str(p) for p in all_pmids or []}
    sang_loc = du_lieu.get("sang_loc")
    da_loc: Dict[str, str] = {}
    if not isinstance(sang_loc, list) or not sang_loc:
        loi.append(f"{nhan}: «sang_loc» phải là danh sách ≥ 1 bài")
        sang_loc = []
    for i, bai in enumerate(sang_loc, 1):
        if not isinstance(bai, dict):
            loi.append(f"{nhan}: sang_loc[{i}] không phải object")
            continue
        pmid = _chuoi(str(bai.get("pmid") or ""))
        if not _PMID.match(pmid):
            loi.append(f"{nhan}: sang_loc[{i}] PMID «{pmid}» sai dạng")
            continue
        if pmid in da_loc:
            loi.append(f"{nhan}: PMID {pmid} sàng lọc hai lần")
        if nen and pmid not in nen:
            loi.append(f"{nhan}: PMID {pmid} không thuộc nền G0 (G0_checkpoint) — bài tìm thêm đưa vào «nguon_bo_sung»")
        lq = bai.get("lien_quan")
        if lq not in LIEN_QUAN:
            loi.append(f"{nhan}: PMID {pmid} «lien_quan» phải ∈ {', '.join(LIEN_QUAN)}")
        for k in ("thiet_ke_that", "tom_tat"):
            if not _chuoi(bai.get(k)):
                loi.append(f"{nhan}: PMID {pmid} thiếu «{k}»")
        if lq == "khong" and not _chuoi(bai.get("ly_do")):
            loi.append(f"{nhan}: PMID {pmid} xếp «không liên quan» phải có «ly_do»")
        da_loc[pmid] = lq if isinstance(lq, str) else ""
    thieu = sorted(nen - set(da_loc))
    if thieu:
        loi.append(f"{nhan}: chưa sàng lọc {len(thieu)}/{len(nen)} PMID của nền G0 (vd {', '.join(thieu[:5])}) — "
                   "phải đọc ĐỦ, không chỉ bài đứng đầu")
    truc_tiep = {p for p, lq in da_loc.items() if lq == "truc_tiep"}
    bo_sung = du_lieu.get("nguon_bo_sung", [])
    if not isinstance(bo_sung, list):
        loi.append(f"{nhan}: «nguon_bo_sung» phải là danh sách (rỗng được)")
        bo_sung = []
    for i, bai in enumerate(bo_sung, 1):
        if not isinstance(bai, dict):
            loi.append(f"{nhan}: nguon_bo_sung[{i}] không phải object")
            continue
        pmid = _chuoi(str(bai.get("pmid") or ""))
        doi = _chuoi(bai.get("doi"))
        if not (_PMID.match(pmid) or _DOI.match(doi)):
            loi.append(f"{nhan}: nguon_bo_sung[{i}] cần PMID hoặc DOI hợp lệ")
        if pmid and pmid in nen:
            loi.append(f"{nhan}: nguon_bo_sung[{i}] PMID {pmid} đã thuộc nền G0 — sàng lọc ở «sang_loc»")
        if bai.get("lien_quan") not in LIEN_QUAN:
            loi.append(f"{nhan}: nguon_bo_sung[{i}] «lien_quan» phải ∈ {', '.join(LIEN_QUAN)}")
        for k in ("tieu_de", "thiet_ke_that", "tom_tat", "cach_tim"):
            if not _chuoi(bai.get(k)):
                loi.append(f"{nhan}: nguon_bo_sung[{i}] thiếu «{k}»"
                           + (" (CSDL · truy vấn · ngày — PRISMA-S)" if k == "cach_tim" else ""))
        if bai.get("lien_quan") == "truc_tiep" and _PMID.match(pmid):
            truc_tiep.add(pmid)
    if isinstance(khong_loc, dict) and khong_loc:
        da_doc = set(da_loc) | {_chuoi(str(b.get("pmid") or "")) for b in bo_sung if isinstance(b, dict)}
        _kiem_khong_loc(du_lieu, khong_loc, da_doc, nhan, loi)
    # 17/10/2026 (hội đồng G0 C1a, RQ2): mức bằng chứng trong A1 suy từ SỐ HIT của bộ lọc — một SR/RCT lạc đề vẫn làm
    # nó thành «TRUNG BÌNH — có 1 SR/MA». Agent phải nêu mức bằng chứng SAU sàng lọc để PI không đọc nhầm.
    if not muc_sau_sang_loc(du_lieu):
        loi.append(f"{nhan}: thiếu «muc_bang_chung_sau_sang_loc» — một câu nêu mức bằng chứng SAU sàng lọc (thiết kế "
                   "của các bài liên quan, dẫn PMID), khác mức theo số hit của bộ lọc")
    tong = _chuoi(du_lieu.get("tong_hop"))
    if not tong:
        loi.append(f"{nhan}: thiếu «tong_hop» (đoạn tóm lược bằng chứng)")
    elif not set(_PMID_TRONG_VAN.findall(tong)) & truc_tiep:
        loi.append(f"{nhan}: «tong_hop» phải dẫn ≥ 1 PMID của bài liên quan TRỰC TIẾP")
    rb = du_lieu.get("rut_bai")
    if not isinstance(rb, dict) or not _ngay_hop_le(rb.get("ngay")) or not _chuoi(rb.get("cong_cu")) \
            or not _chuoi(rb.get("ket_qua")):
        loi.append(f"{nhan}: «rut_bai» cần {{ngay ISO, cong_cu, ket_qua, pmid_da_kiem[]}} — không kiểm được thì ghi "
                   "«chưa kiểm», TUYỆT ĐỐI không ghi «chưa bị rút»")
    if isinstance(rb, dict):
        _kiem_ma_da_kiem(rb, nhan, loi)
    _quet_pii(nhan, du_lieu, loi)
    return loi


def pmid_da_sang(du_lieu_t3: Any) -> List[str]:
    """PMID đã được sàng ở T3: bảng sàng lọc nền G0 + nguồn bổ sung (đúng dạng, bỏ trùng, sắp xếp)."""
    if not isinstance(du_lieu_t3, dict):
        return []
    ra = set()
    for khoa in ("sang_loc", "nguon_bo_sung"):
        ds = du_lieu_t3.get(khoa)
        for bai in ds if isinstance(ds, list) else []:
            pm = _chuoi(str(bai.get("pmid") or "")) if isinstance(bai, dict) else ""
            if _PMID.match(pm):
                ra.add(pm)
    return sorted(ra)


def _kiem_ly_do_robinson(du_lieu: Dict[str, Any], nhan: str, loi: List[str],
                         pmid_t3: Optional[Iterable[Any]]) -> None:
    """Ba khối của T4 v2 (08/12/2026): đặc trưng PICOS · lý do Robinson · tổng quan hệ thống làm nền."""
    dt = du_lieu.get("dac_trung_picos")
    if not isinstance(dt, dict) or not dt:
        loi.append(f"{nhan}: «dac_trung_picos» cần object nêu khoảng trống nằm ở phần tử nào ⊆ "
                   f"{', '.join(DAC_TRUNG_PICOS)} (Robinson 2011 — PICOS kèm bối cảnh)")
    else:
        la = sorted(k for k in dt if k not in DAC_TRUNG_PICOS)
        if la:
            loi.append(f"{nhan}: «dac_trung_picos» có khoá lạ {', '.join(la)} — chỉ dùng {', '.join(DAC_TRUNG_PICOS)}")
        rong = sorted(k for k in dt if k in DAC_TRUNG_PICOS and not _chuoi(dt.get(k)))
        if rong:
            loi.append(f"{nhan}: «dac_trung_picos» có phần tử không có nội dung: {', '.join(rong)}")
    ld = du_lieu.get("ly_do_khoang_trong")
    if not isinstance(ld, list) or not ld:
        loi.append(f"{nhan}: «ly_do_khoang_trong» cần danh sách ≥ 1 {{ly_do, giai_thich}} với ly_do ∈ "
                   f"{', '.join(LY_DO_KHOANG_TRONG)} (bốn nhóm lý do của Robinson 2011, PMID 21937195)")
        ld = []
    da_co: List[str] = []
    for i, m in enumerate(ld, 1):
        if not isinstance(m, dict):
            loi.append(f"{nhan}: ly_do_khoang_trong[{i}] không phải object")
            continue
        if m.get("ly_do") not in LY_DO_KHOANG_TRONG:
            loi.append(f"{nhan}: ly_do_khoang_trong[{i}].ly_do phải ∈ {', '.join(LY_DO_KHOANG_TRONG)}")
        elif m["ly_do"] in da_co:
            loi.append(f"{nhan}: ly_do_khoang_trong — «{m['ly_do']}» khai hai lần")
        else:
            da_co.append(m["ly_do"])
        if not _chuoi(m.get("giai_thich")):
            loi.append(f"{nhan}: ly_do_khoang_trong[{i}] thiếu «giai_thich» (vì sao bằng chứng hiện có chưa đủ ở điểm "
                       "này)")
    tq = du_lieu.get("tong_quan_lam_nen")
    pm = tq.get("pmid") if isinstance(tq, dict) else None
    kc = _chuoi(tq.get("khong_co")) if isinstance(tq, dict) else ""
    if not isinstance(tq, dict) or (pm is None) == (not kc):
        loi.append(f"{nhan}: «tong_quan_lam_nen» cần ĐÚNG MỘT trong hai: {{pmid: [PMID tổng quan hệ thống đã đọc]}} "
                   "hoặc {khong_co: «phạm vi đã tra mà không thấy tổng quan hệ thống»} — câu hỏi mới phải dựa trên "
                   "tổng quan hiện có (Lund 2016, PMID 27797786)")
    elif pm is not None:
        ds = pm if isinstance(pm, list) else []
        sai = [str(x) for x in ds if not (isinstance(x, str) and _PMID.match(x.strip()))]
        if not ds or sai:
            loi.append(f"{nhan}: «tong_quan_lam_nen.pmid» cần danh sách ≥ 1 PMID đúng dạng"
                       + (f" (sai: {', '.join(sai[:5])})" if sai else ""))
        elif pmid_t3 is not None:
            ngoai = sorted({x.strip() for x in ds} - {str(x) for x in pmid_t3})
            if ngoai:
                loi.append(f"{nhan}: tổng quan làm nền PMID {', '.join(ngoai[:5])} chưa được sàng ở T3 "
                           "(G0_TONG_HOP_BANG_CHUNG) — đọc và ghi vào «sang_loc»/«nguon_bo_sung» trước")


def doc_khong_loc(out_dir: Path) -> Optional[Dict[str, Any]]:
    """Nhánh KHÔNG lọc của `G0_pubmed_raw.json` (None nếu vắng/hỏng) — dùng chung cho bộ chấm G0 và hội đồng."""
    try:
        raw = json.loads((Path(out_dir) / "G0_pubmed_raw.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    nhanh = (raw.get("search_provenance") or {}).get("nhanh") if isinstance(raw, dict) else None
    if not isinstance(nhanh, dict):
        return None
    return nhanh.get("khong_loc") or None


def kiem_t3_t4(out_dir: Path, study: str, all_pmids: Iterable[Any]) -> Tuple[List[str], List[str]]:
    """(lỗi T3, lỗi T4) cho G0-AUTO-09 — tệp VẮNG là lỗi (khác bảng trách nhiệm của hội đồng, nơi vắng là «thiếu đầu
    ra» báo riêng): cổng không được PASS khi chưa ai đọc bài và chưa ai phân tích khoảng trống."""
    t3, loi3 = doc(out_dir, TEP_TONG_HOP, study)
    t4, loi4 = doc(out_dir, TEP_KHOANG_TRONG, study)
    l3 = [loi3] if loi3 else ([f"thiếu {TEP_TONG_HOP.format(study=study)} (G0-T3 — agent tong-quan-y-van)"]
                              if t3 is None else kiem_tong_hop(t3, all_pmids, doc_khong_loc(out_dir)))
    l4 = [loi4] if loi4 else ([f"thiếu {TEP_KHOANG_TRONG.format(study=study)} (G0-T4 — agent khoang-trong-nghien-cuu)"]
                              if t4 is None else kiem_khoang_trong(t4, pmid_da_sang(t3) if t3 is not None else None))
    return l3, l4


def kiem_khoang_trong(du_lieu: Any, pmid_t3: Optional[Iterable[Any]] = None) -> List[str]:
    """G0-T4 — lỗi cấu trúc của `G0_KHOANG_TRONG_<mã>.json` (rỗng = đạt).

    `pmid_t3` = tập PMID đã sàng ở T3 (sàng lọc + nguồn bổ sung, `pmid_da_sang`); có thì mọi tổng quan hệ thống
    làm nền khai ở T4 phải nằm trong tập đó (đã được đọc), không phải PMID nhớ."""
    nhan = "khoảng trống G0-T4"
    if not isinstance(du_lieu, dict):
        return [f"{nhan}: không phải object JSON"]
    loi: List[str] = []
    if du_lieu.get("schema") in SCHEMA_KHOANG_TRONG_CU:
        loi.append(f"{nhan}: tệp theo chuẩn cũ «{du_lieu.get('schema')}» — soạn lại theo «{SCHEMA_KHOANG_TRONG}»: "
                   "thêm «dac_trung_picos», «ly_do_khoang_trong» (khung Robinson 2011, PMID 21937195) và "
                   "«tong_quan_lam_nen» (Lund 2016, PMID 27797786)")
    _kiem_dau(du_lieu, SCHEMA_KHOANG_TRONG, nhan, loi)
    _kiem_ly_do_robinson(du_lieu, nhan, loi, pmid_t3)
    gl = du_lieu.get("guideline_lien_quan")
    if not isinstance(gl, list) or not gl:
        loi.append(f"{nhan}: «guideline_lien_quan» cần ≥ 1 dòng (kể cả văn bản quy phạm trong nước không lập chỉ "
                   "mục PubMed); thật sự không có thì một dòng nói rõ đã rà nguồn nào")
        gl = []
    for i, d in enumerate(gl, 1):
        if not isinstance(d, dict):
            loi.append(f"{nhan}: guideline_lien_quan[{i}] không phải object")
            continue
        for k in ("ten", "nguon", "noi_dung"):
            if not _chuoi(d.get(k)):
                loi.append(f"{nhan}: guideline_lien_quan[{i}] thiếu «{k}»")
    pb = _chuoi(du_lieu.get("phat_bieu_khoang_trong"))
    if not pb:
        loi.append(f"{nhan}: thiếu «phat_bieu_khoang_trong» (1–2 câu)")
    elif len(pb) > 700:
        loi.append(f"{nhan}: «phat_bieu_khoang_trong» dài {len(pb)} ký tự — tối đa 700 (1–2 câu)")
    for tr in (pb, json.dumps(du_lieu.get("muc_novelty"), ensure_ascii=False)):
        m = _TUYET_DOI.search(tr or "")
        if m:
            loi.append(f"{nhan}: khẳng định tuyệt đối «{m.group(0)}» — không chiến lược tìm nào chứng minh được; "
                       "hạ về đúng phạm vi đã tra")
    loai = du_lieu.get("loai_khoang_trong")
    if not isinstance(loai, list) or not loai or any(x not in LOAI_KHOANG_TRONG for x in loai):
        loi.append(f"{nhan}: «loai_khoang_trong» là danh sách ≥ 1 ⊆ {', '.join(LOAI_KHOANG_TRONG)}")
    nv = du_lieu.get("muc_novelty")
    if not isinstance(nv, dict) or nv.get("muc") not in MUC_NOVELTY or not _chuoi(nv.get("y_nghia")):
        loi.append(f"{nhan}: «muc_novelty» cần {{muc ∈ {', '.join(MUC_NOVELTY)}, y_nghia}}")
    tt = du_lieu.get("trang_thai_nguon")
    if not isinstance(tt, dict):
        loi.append(f"{nhan}: thiếu «trang_thai_nguon»")
        tt = {}
    for k in NGUON_BAT_BUOC:
        if tt.get(k) not in TRANG_THAI_NGUON:
            loi.append(f"{nhan}: trang_thai_nguon.{k} phải ∈ {', '.join(TRANG_THAI_NGUON)}")
    finer = du_lieu.get("nhap_finer")
    if not isinstance(finer, dict):
        loi.append(f"{nhan}: thiếu «nhap_finer» (5 khoá finer_*)")
        finer = {}
    for k in FINER_KHOA:
        v = finer.get(k)
        if not _chuoi(v):
            loi.append(f"{nhan}: nhap_finer.{k} phải là câu có lý do (không phải cờ đúng/sai)")
        elif k in FINER_CHI_PI and not _chuoi(v).upper().startswith(TIEN_TO_PI):
            loi.append(f"{nhan}: nhap_finer.{k} phải mở đầu «{TIEN_TO_PI} —» rồi nêu rủi ro cụ thể — agent KHÔNG tự "
                       "đánh giá khả thi/đạo đức (G0-HUMAN-05)")
    _quet_pii(nhan, du_lieu, loi)
    return loi


# ════════════════════════════════════════════════════════════════════════════
# Trình bày trong A1 — tệp vắng ⇒ nhãn [CẦN …] chỉ đúng agent và đúng tệp
# ════════════════════════════════════════════════════════════════════════════

def _o(v: Any) -> str:
    """Ô bảng Markdown: một dòng, không «|»."""
    return re.sub(r"\s+", " ", str(v if v is not None else "")).replace("|", "/").strip() or "—"


def khoi_tong_hop(out_dir: Optional[Path], study: str, all_pmids: Iterable[Any],
                  khong_loc: Optional[Dict[str, Any]] = None) -> str:
    ten = TEP_TONG_HOP.format(study=study)
    du_lieu, loi_doc = doc(out_dir, TEP_TONG_HOP, study) if out_dir else (None, None)
    if du_lieu is None:
        return (f"> [CẦN `tong-quan-y-van` LẬP `{ten}`] — sàng lọc mức liên quan ĐỦ mọi PMID dưới đây (thiết kế "
                "thật · trực tiếp/gián tiếp/không · tóm tắt), nguồn bổ sung kèm cách tìm, tóm lược có PMID, kiểm rút "
                "bài. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`." + (f"\n> ⚠ {loi_doc}" if loi_doc else "") + "\n")
    loi = kiem_tong_hop(du_lieu, all_pmids, khong_loc)
    thu_tu = {k: i for i, k in enumerate(LIEN_QUAN)}
    dong = ["| PMID | Thiết kế thật | Liên quan | Tóm tắt | Ghi chú |", "|---|---|---|---|---|"]
    for bai in sorted((b for b in du_lieu.get("sang_loc") or [] if isinstance(b, dict)),
                      key=lambda b: (thu_tu.get(b.get("lien_quan"), 9), str(b.get("pmid")))):
        dong.append(f"| {_o(bai.get('pmid'))} | {_o(bai.get('thiet_ke_that'))} | "
                    f"{_o(NHAN_LIEN_QUAN.get(bai.get('lien_quan'), bai.get('lien_quan')))} | "
                    f"{_o(bai.get('tom_tat'))} | "
                    f"{_o(bai.get('ly_do'))} |")
    ra = [f"Nguồn: `{ten}` — soạn bởi `{_o(du_lieu.get('nguoi_soan'))}` ngày {_o(du_lieu.get('ngay_soan'))} "
          f"({_o(du_lieu.get('cach_doc') or 'đọc tiêu đề + tóm tắt PubMed')}). **ĐỀ XUẤT — PI duyệt.**", "",
          *dong, ""]
    bo_sung = [b for b in du_lieu.get("nguon_bo_sung") or [] if isinstance(b, dict)]
    if bo_sung:
        # 17/10/2026 (hội đồng G0 C1a, RQ8): PI phải biết trước — đổi danh mục này làm đổi dấu vân tay G0.
        ra += ["**Nguồn bổ sung ngoài truy vấn G0** (kèm cách tìm — PRISMA-S):", "",
               "> Thêm/bớt nguồn bổ sung làm đổi dấu vân tay G0 ⇒ xác nhận G0 cũ hết hiệu lực, PI chốt lại "
               "(G0-HUMAN-07). Bài lạc đề của nhánh KHÔNG lọc nằm ở khoá riêng, không đổi dấu.", "",
               "| PMID/DOI | Tiêu đề | Thiết kế thật | Liên quan | Tóm tắt | Cách tìm |", "|---|---|---|---|---|---|"]
        for b in bo_sung:
            ra.append(f"| {_o(b.get('pmid') or b.get('doi'))} | {_o(b.get('tieu_de'))} | "
                      f"{_o(b.get('thiet_ke_that'))} | "
                      f"{_o(NHAN_LIEN_QUAN.get(b.get('lien_quan'), b.get('lien_quan')))} | {_o(b.get('tom_tat'))} | "
                      f"{_o(b.get('cach_tim'))} |")
        ra.append("")
    sang_kl = _ma_sang_khong_loc(du_lieu)
    if sang_kl:
        ra += [f"**Nhánh KHÔNG lọc của truy vấn G0 — đã sàng, lạc đề ({len(sang_kl)}):** "
               + "; ".join(f"PMID {p} ({_o(b.get('ly_do'))})" for p, b in sorted(sang_kl.items())), ""]
    vt = du_lieu.get("khong_loc_vuot_tran")
    if isinstance(vt, dict) and vt.get("pmid"):
        ra += [f"**Bản ghi vượt trần của nhánh KHÔNG lọc** (lấy nốt {_o(vt.get('ngay'))}, {_o(vt.get('cach'))}): "
               + ", ".join(str(x) for x in vt.get("pmid") or []), ""]
    ra += [f"**Mức bằng chứng SAU sàng lọc:** {_o(muc_sau_sang_loc(du_lieu) or '[CẦN tong-quan-y-van NÊU]')}", "",
           f"**Tóm lược:** {_o(du_lieu.get('tong_hop'))}", ""]
    rb = du_lieu.get("rut_bai") if isinstance(du_lieu.get("rut_bai"), dict) else {}
    ra.append(f"**Kiểm rút bài:** {_o(rb.get('ket_qua') or 'chưa kiểm')} "
              f"(ngày {_o(rb.get('ngay'))}; công cụ {_o(rb.get('cong_cu'))})")
    if loi:
        ra += ["", "> ⚠ Tệp tổng hợp còn lỗi cấu trúc — sửa rồi dựng lại A1:"] + [f"> - {x}" for x in loi]
    return "\n".join(ra) + "\n"


def khoi_khoang_trong(out_dir: Optional[Path], study: str) -> str:
    ten = TEP_KHOANG_TRONG.format(study=study)
    du_lieu, loi_doc = doc(out_dir, TEP_KHOANG_TRONG, study) if out_dir else (None, None)
    if du_lieu is None:
        return (f"> [CẦN `khoang-trong-nghien-cuu` LẬP `{ten}`] — bảng guideline/văn bản quy phạm (kể cả văn bản "
                "trong nước không lập chỉ mục PubMed), phát biểu khoảng trống 1–2 câu + loại, mức tính mới + ý nghĩa, "
                "trạng thái từng nguồn tra, nháp lý do FINER. Khuôn và bộ kiểm: `tools/g0_tong_hop.py`."
                + (f"\n> ⚠ {loi_doc}" if loi_doc else "") + "\n")
    t3, _ = doc(out_dir, TEP_TONG_HOP, study) if out_dir else (None, None)
    loi = kiem_khoang_trong(du_lieu, pmid_da_sang(t3) if t3 is not None else None)
    ra = [f"Nguồn: `{ten}` — soạn bởi `{_o(du_lieu.get('nguoi_soan'))}` ngày {_o(du_lieu.get('ngay_soan'))}. "
          "**ĐỀ XUẤT — PI duyệt; nơi chốt là `gate_params.G0.novelty_justification`.**", "",
          "**Guideline / văn bản quy phạm liên quan:**", "",
          "| Văn bản / guideline | Năm | Nguồn | Nội dung liên quan | Mức/phân hạng theo nguồn |",
          "|---|---|---|---|---|"]
    for d in du_lieu.get("guideline_lien_quan") or []:
        if isinstance(d, dict):
            ra.append(f"| {_o(d.get('ten'))} | {_o(d.get('nam'))} | {_o(d.get('nguon'))} | {_o(d.get('noi_dung'))} | "
                      f"{_o(d.get('muc') or 'nguồn không phân hạng')} |")
    nv = du_lieu.get("muc_novelty") if isinstance(du_lieu.get("muc_novelty"), dict) else {}
    tt = du_lieu.get("trang_thai_nguon") if isinstance(du_lieu.get("trang_thai_nguon"), dict) else {}
    ra += ["", f"**Phát biểu khoảng trống:** {_o(du_lieu.get('phat_bieu_khoang_trong'))}", "",
           f"**Loại khoảng trống:** {', '.join(_o(x) for x in du_lieu.get('loai_khoang_trong') or []) or '—'}", "",
           f"**Mức tính mới:** {_o(nv.get('muc'))} — {_o(nv.get('y_nghia'))}", "",
           "**Trạng thái nguồn đã tra:** " + " · ".join(f"{k}={_o(v)}" for k, v in tt.items())]
    # 08/12/2026 (T4 v2): đặc trưng PICOS + lý do Robinson + tổng quan làm nền — PI đọc ĐÚNG lý do của khoảng trống.
    dt = du_lieu.get("dac_trung_picos") if isinstance(du_lieu.get("dac_trung_picos"), dict) else {}
    if dt:
        ra += ["", "**Khoảng trống nằm ở (PICOS + bối cảnh — Robinson 2011):** "
               + " · ".join(f"{k}: {_o(v)}" for k, v in dt.items())]
    ld = [m for m in du_lieu.get("ly_do_khoang_trong") or [] if isinstance(m, dict)] \
        if isinstance(du_lieu.get("ly_do_khoang_trong"), list) else []
    if ld:
        ra += ["", "**Lý do khoảng trống (bốn nhóm của Robinson 2011, PMID 21937195):**", ""]
        ra += [f"- {_o(LY_DO_KHOANG_TRONG.get(m.get('ly_do'), m.get('ly_do')))}: {_o(m.get('giai_thich'))}"
               for m in ld]
    tq = du_lieu.get("tong_quan_lam_nen") if isinstance(du_lieu.get("tong_quan_lam_nen"), dict) else {}
    if tq:
        ra += ["", "**Tổng quan hệ thống làm nền (Lund 2016, PMID 27797786):** "
               + (", ".join(f"PMID {_o(x)}" for x in tq.get("pmid") or []) if tq.get("pmid")
                  else f"không thấy — {_o(tq.get('khong_co'))}")]
    if _chuoi(du_lieu.get("ghi_chu_trang_thai_nguon")):
        ra += ["", f"**Ghi chú nguồn:** {_o(du_lieu.get('ghi_chu_trang_thai_nguon'))}"]
    if loi:
        ra += ["", "> ⚠ Tệp khoảng trống còn lỗi cấu trúc — sửa rồi dựng lại A1:"] + [f"> - {x}" for x in loi]
    return "\n".join(ra) + "\n"


def khoi_nhap_finer(out_dir: Optional[Path], study: str) -> str:
    du_lieu, _ = doc(out_dir, TEP_KHOANG_TRONG, study) if out_dir else (None, None)
    finer = (du_lieu or {}).get("nhap_finer") if isinstance((du_lieu or {}).get("nhap_finer"), dict) else None
    if not finer:
        return ("> Nháp lý do FINER: [CẦN `khoang-trong-nghien-cuu` soạn trong "
                f"`{TEP_KHOANG_TRONG.format(study=study)}`"
                " → nhap_finer] — I/N/R rút từ bằng chứng; F/E chỉ nêu rủi ro để PI quyết.\n")
    ra = ["**Nháp lý do FINER (đề xuất của `khoang-trong-nghien-cuu` — PI đọc, sửa rồi TỰ ghi vào "
          "`gate_params.G0.finer_*`, mỗi khoá một câu «ĐẠT — <lý do>»):**", ""]
    for k in FINER_KHOA:
        ra.append(f"- `{k}`: {_o(finer.get(k))}")
    return "\n".join(ra) + "\n"


# ════════════════════════════════════════════════════════════════════════════
# M2 (08/12/2026) — nháp câu hỏi của máy: `G0_NHAP_CAU_HOI_<mã>.json` (agent `cau-hoi-nghien-cuu`, nhiệm vụ G0-T1)
# ════════════════════════════════════════════════════════════════════════════

def kiem_nhap_cau_hoi(du_lieu: Any, pmid_t3: Optional[Iterable[Any]] = None) -> List[str]:
    """G0-T1 — lỗi cấu trúc của nháp câu hỏi (rỗng = đạt).

    Mỗi phương án đủ thành phần CỦA KHUNG (cùng bảng `g0_quality_gate.KHUNG_CAU_HOI` mà G0-HUMAN-01 chấm), loại câu
    hỏi thuộc bảng dùng chung, khung hợp loại (PCC/SPIDER không dùng cho câu hỏi có so sánh — cùng luật G0-HUMAN-01),
    MỘT kết cục chính (khung PICO/PECO), giả thuyết H0/H1 khi loại câu hỏi có so sánh, điểm yếu nêu rõ (giảm neo vào
    phương án đầu), căn cứ PMID — có T3 thì phải là bài ĐÃ sàng ở T3 (`pmid_da_sang`), không phải PMID nhớ."""
    import g0_quality_gate as G0Q  # noqa: PLC0415 — import lười: g0_quality_gate import mô-đun này ở cấp mô-đun
    import skill_standards as S  # noqa: PLC0415

    nhan = "nháp câu hỏi G0-T1"
    if not isinstance(du_lieu, dict):
        return [f"{nhan}: không phải object JSON"]
    loi: List[str] = []
    _kiem_dau(du_lieu, SCHEMA_NHAP_CAU_HOI, nhan, loi)
    if NHAN_MAY_DE_XUAT not in _chuoi(du_lieu.get("nhan")).lower():
        loi.append(f"{nhan}: «nhan» phải ghi rõ «{NHAN_MAY_DE_XUAT}» — người đọc phân biệt được nháp của máy với "
                   "câu hỏi PI đã chốt")
    co_chon = [k for k in _KHOA_LUA_CHON_PI if k in du_lieu]
    if co_chon:
        loi.append(f"{nhan}: có khoá «{', '.join(co_chon)}» — máy KHÔNG ghi lựa chọn của PI; PI chọn rồi TỰ ghi "
                   "gate_params.G0 (G0-HUMAN-07)")
    khung = _chuoi(str(du_lieu.get("khung_cau_hoi") or G0Q.KHUNG_MAC_DINH)).lower()
    truong = G0Q.KHUNG_CAU_HOI.get(khung)
    if not truong:
        loi.append(f"{nhan}: «khung_cau_hoi» «{khung}» không thuộc {', '.join(G0Q.KHUNG_CAU_HOI)}")
        truong = ()
    ds = du_lieu.get("phuong_an")
    if not isinstance(ds, list) or not SO_PHUONG_AN[0] <= len(ds) <= SO_PHUONG_AN[1]:
        loi.append(f"{nhan}: «phuong_an» cần {SO_PHUONG_AN[0]}–{SO_PHUONG_AN[1]} phương án — một phương án là máy "
                   "chọn thay PI")
        ds = ds if isinstance(ds, list) else []
    tap_t3 = {str(x).strip() for x in pmid_t3} if pmid_t3 is not None else None
    da_thay: Dict[str, str] = {}
    ma_hop_le: List[str] = []
    for i, pa in enumerate(ds, 1):
        if not isinstance(pa, dict):
            loi.append(f"{nhan}: phuong_an[{i}] không phải object")
            continue
        ma = _chuoi(str(pa.get("ma") or ""))
        ten = f"phuong_an[{i}]" + (f" «{ma}»" if ma else "")
        if not ma:
            loi.append(f"{nhan}: {ten} thiếu «ma»")
        elif ma in ma_hop_le:
            loi.append(f"{nhan}: {ten} trùng mã với phương án trước")
        else:
            ma_hop_le.append(ma)
        tp = pa.get("thanh_phan") if isinstance(pa.get("thanh_phan"), dict) else {}
        thieu = [k for k, _ in truong if not _chuoi(tp.get(k))]
        if thieu:
            loi.append(f"{nhan}: {ten} thiếu thành phần khung {khung.upper()}: {', '.join(thieu)}")
        qt = S.chuan_hoa_question_type(pa.get("question_type"))
        if qt not in G0Q._QUESTION_TYPES_CHAP_NHAN:
            loi.append(f"{nhan}: {ten} «question_type» «{_chuoi(str(pa.get('question_type') or ''))}» không thuộc "
                       f"{', '.join(sorted(G0Q._QUESTION_TYPES_CHAP_NHAN))}")
        elif khung in G0Q._KHUNG_KHONG_SO_SANH and qt in G0Q._QUESTION_TYPES_CO_GIA_THUYET:
            loi.append(f"{nhan}: {ten} khung {khung.upper()} không có thành phần so sánh/kết cục — không hợp loại câu "
                       f"hỏi «{qt}» (dùng PICO/PECO; cùng luật G0-HUMAN-01)")
        if khung in ("pico", "peco") and not _chuoi(pa.get("ket_cuc_chinh")):
            loi.append(f"{nhan}: {ten} «ket_cuc_chinh» phải là MỘT kết cục (một chuỗi), không phải danh sách")
        if qt in G0Q._QUESTION_TYPES_CO_GIA_THUYET:
            gt = pa.get("gia_thuyet") if isinstance(pa.get("gia_thuyet"), dict) else {}
            if not (_chuoi(gt.get("h0")) and _chuoi(gt.get("h1"))):
                loi.append(f"{nhan}: {ten} loại «{qt}» có so sánh ⇒ cần «gia_thuyet» {{h0, h1}}")
        if not _chuoi(pa.get("diem_yeu")):
            loi.append(f"{nhan}: {ten} thiếu «diem_yeu» — mỗi phương án nêu điểm yếu để PI cân nhắc, không neo vào "
                       "phương án đầu")
        m = _TUYET_DOI.search(_chuoi(pa.get("diem_manh")))
        if m:
            loi.append(f"{nhan}: {ten} khẳng định tuyệt đối «{m.group(0)}» ở «diem_manh» — hạ về đúng phạm vi đã tra")
        pm = pa.get("pmid")
        pm = [_chuoi(str(x)) for x in pm] if isinstance(pm, list) else []
        if not pm or any(not _PMID.match(x) for x in pm):
            loi.append(f"{nhan}: {ten} «pmid» cần ≥ 1 PMID đúng dạng làm căn cứ")
        elif tap_t3 is not None:
            ngoai_t3 = [x for x in pm if x not in tap_t3]
            if ngoai_t3:
                loi.append(f"{nhan}: {ten} PMID {', '.join(ngoai_t3)} chưa được sàng ở T3 (G0_TONG_HOP_BANG_CHUNG) — "
                           "căn cứ phải là bài đã đọc, không phải PMID nhớ")
        khoa = json.dumps({"tp": {k: _chuoi(tp.get(k)).lower() for k, _ in truong}, "qt": qt}, ensure_ascii=False,
                          sort_keys=True)
        if any(_chuoi(tp.get(k)) for k, _ in truong):
            if khoa in da_thay:
                loi.append(f"{nhan}: {ten} trùng nội dung với phương án «{da_thay[khoa]}» — phương án phải khác nhau")
            else:
                da_thay[khoa] = ma or str(i)
    kn = du_lieu.get("khuyen_nghi")
    if kn is not None:
        if not isinstance(kn, dict) or _chuoi(str(kn.get("ma") or "")) not in ma_hop_le or not _chuoi(kn.get("ly_do")):
            loi.append(f"{nhan}: «khuyen_nghi» (tuỳ chọn) cần {{ma ∈ mã phương án, ly_do}} — khuyến nghị không phải "
                       "lựa chọn; PI vẫn chọn")
    _quet_pii(nhan, du_lieu, loi)
    return loi


def khoi_nhap_cau_hoi(out_dir: Optional[Path], study: str, da_chot: bool = False) -> str:
    """Khối A1 trình bày nháp câu hỏi. Tệp vắng ⇒ "" (A1 y như trước — tệp tuỳ chọn); PI đã chốt G0 ⇒ một dòng ghi
    nháp chỉ còn là lịch sử (câu hỏi đã chốt hiển thị ở khối chỉ đọc)."""
    du_lieu, loi_doc = doc(out_dir, TEP_NHAP_CAU_HOI, study) if out_dir else (None, None)
    ten = TEP_NHAP_CAU_HOI.format(study=study)
    if du_lieu is None:
        return f"> ⚠ {loi_doc}\n\n" if loi_doc else ""
    if da_chot:
        return (f"> Nháp câu hỏi của máy (`{ten}`) chỉ còn là lịch sử — PI ĐÃ chốt câu hỏi ở "
                "`gate_params.G0` (khối chỉ đọc bên dưới).\n\n")
    t3, _ = doc(out_dir, TEP_TONG_HOP, study) if out_dir else (None, None)
    loi = kiem_nhap_cau_hoi(du_lieu, pmid_da_sang(t3) if t3 is not None else None)
    khung = _chuoi(str(du_lieu.get("khung_cau_hoi") or "pico")).lower()
    ra = [f"### Nháp câu hỏi — **{NHAN_MAY_DE_XUAT.upper()}** (`{ten}`, soạn bởi `{_o(du_lieu.get('nguoi_soan'))}` "
          f"ngày {_o(du_lieu.get('ngay_soan'))})", "",
          "> Đây KHÔNG phải câu hỏi đã chốt. PI đọc, chọn hoặc sửa một phương án rồi TỰ ghi "
          "`study_meta.json → gate_params.G0` (G0-HUMAN-01…07). Máy không ghi `gate_params`.", "",
          f"Khung: **{_o(khung.upper())}**", ""]
    for pa in du_lieu.get("phuong_an") or []:
        if not isinstance(pa, dict):
            continue
        tp = pa.get("thanh_phan") if isinstance(pa.get("thanh_phan"), dict) else {}
        gt = pa.get("gia_thuyet") if isinstance(pa.get("gia_thuyet"), dict) else {}
        ra += [f"**Phương án {_o(pa.get('ma'))}** — loại câu hỏi `{_o(pa.get('question_type'))}`", ""]
        ra += [f"- {_o(k)}: {_o(v)}" for k, v in tp.items()]
        if _chuoi(pa.get("ket_cuc_chinh")):
            ra.append(f"- Kết cục chính (một): {_o(pa.get('ket_cuc_chinh'))}")
        if gt:
            ra.append(f"- H0: {_o(gt.get('h0'))} · H1: {_o(gt.get('h1'))}")
        ra += [f"- Điểm mạnh: {_o(pa.get('diem_manh'))}", f"- Điểm yếu: {_o(pa.get('diem_yeu'))}",
               "- Căn cứ: " + (", ".join(f"PMID {_o(x)}" for x in pa.get("pmid") or []) or "—"), ""]
    kn = du_lieu.get("khuyen_nghi") if isinstance(du_lieu.get("khuyen_nghi"), dict) else None
    if kn:
        ra += [f"**Khuyến nghị của máy (không phải lựa chọn):** phương án {_o(kn.get('ma'))} — {_o(kn.get('ly_do'))}",
               ""]
    if loi:
        ra += ["> ⚠ Nháp câu hỏi còn lỗi cấu trúc — sửa rồi dựng lại A1:"] + [f"> - {x}" for x in loi] + [""]
    return "\n".join(ra) + "\n"
