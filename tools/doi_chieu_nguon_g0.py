#!/usr/bin/env python3
"""doi_chieu_nguon_g0.py — CHỐT NỘI DUNG G0: đối chiếu bảng sàng lọc G0 với bản ghi nguồn có câu neo (16/12/2026).

★ VÌ SAO TỒN TẠI: hai đề tài thật mở khoá G0/G1 nhiều lần chỉ vì NỘI DUNG bảng sàng lọc G0 sai so với nguồn mà chuẩn
khoá không đo (đo 16/12/2026 bằng `so_khoa.py tan-suat`: 15/25 lần mở cổng thuộc nhóm «lỗi nội dung lọt khoá»).
CAPA-20261214-01 và CAPA-20261214-02 của C1a và BTM liệt kê đúng bốn kiểu lỗi: CÁCH ĐO sai (C1a [7] ghi «đo thời gian
chờ trực tiếp, không từ mốc HIS» trong khi toàn văn trích từ bệnh án điện tử), CỠ MẪU sai (C1a PMID 36613075 n=100,
toàn văn 300), MẪU SỐ/cặp số sai (BTM PMID 41345917 «30 nghiên cứu, hơn 29 triệu người» — 29.008.890 người là của 6
đoàn hệ được gộp), và MỨC LIÊN QUAN lệch thang bác sĩ chốt 18/11 + nguyên tắc 21/11 (30 ô qua hai đề tài). Gốc chung:
ô bảng soạn từ TÓM TẮT, nhãn phán theo ấn tượng, không có bước đối chiếu có cấu trúc với nguồn trước khi khoá.

CÁCH LÀM — tách «sự kiện của nguồn» khỏi «nhãn của bảng»:
  · `exports/<mã>/nguon_g0/BAN_GHI_NGUON_G0_<mã>.json` — mỗi nguồn trong bảng G0 một BẢN GHI có trường cố định
    (thực nghiệm? · đối tượng đo · khái niệm đo so với kết cục đã chốt · quần thể · cách đo · cỡ mẫu · cặp số) và
    CÂU NEO NGUYÊN VĂN từ toàn văn (hoặc tóm tắt PubMed đã lưu) cho trường quyết định. Agent G0-T3 (`tong-quan-y-van`)
    lập bản ghi khi đọc bài; tên tệp KHÔNG mang tiền tố «G0_» nên lập/sửa bản ghi không đổi dấu khoá G0.
  · Máy (tệp này) KHÔNG phán lại nội dung khoa học: nó (1) kiểm câu neo có thật trong nguồn (chuẩn hoá NFC, bỏ dấu câu
    và khoảng trắng), (2) SUY nhãn mức liên quan TẤT ĐỊNH từ trường bản ghi theo đúng thang `g0_tong_hop`
    (`DINH_NGHIA_LIEN_QUAN` 18/11 + `NGUYEN_TAC_AP_DUNG` 21/11) rồi so với nhãn trong bảng, (3) so khẳng định cách đo,
    «n = …» và cặp «k nghiên cứu … N người» trong ô bảng với trường bản ghi.

Luật (mỗi lệch là 🔴; thiếu căn cứ để so là ⚪ — «chưa đo được» không bao giờ là «khớp»):
  N1 nhãn `lien_quan` của ô = nhãn suy từ bản ghi;
  N2 khẳng định cách đo trong ô (ngoài phần trích trong «…»/“…”) tương thích `cach_do` của bản ghi;
  N3a mọi «n = X» trong ô bằng `co_mau.tong` hoặc một cỡ mẫu nhóm đã khai trong `co_mau.nhom`;
  N3b mọi cặp «k nghiên cứu/đoàn hệ … N người» trong ô trùng một cặp trong `cap_so` (N lệch ≤ 5 %);
  N4 trường quyết định nhãn và trường mà N2/N3 dùng phải có ≥ 1 câu neo ĐÃ TÌM THẤY nguyên văn; nguồn có toàn văn được
     phép đọc trong kho đề tài (PMC XML, bản Unpaywall, kho/tạp chí trong nước) ⇒ phải có ≥ 1 câu neo từ toàn văn;
  N5 (20/12/2026, CAPA-20261216-01 lần mở 13:15Z) nhãn suy ra «trực tiếp» nhờ quần thể cùng/rộng có số riêng ⇒ trường
     `quan_the` phải có ≥ 1 câu neo ĐÃ TÌM THẤY là câu TIÊU CHUẨN CHỌN/LOẠI TRỪ (hoặc tiêu chí đủ điều kiện, giới hạn
     tuổi) — câu mục tiêu, thiết kế hay kết quả không cho biết quần thể có bị thu hẹp không; nguồn có toàn văn được phép
     đọc ⇒ câu đó phải lấy từ toàn văn. Ngoại lệ duy nhất: văn nguồn không có câu tiêu chuẩn nào (máy tự quét) ⇒ câu
     mô tả mẫu là đủ. Thiếu ⇒ ⚪ (thước đo chưa đủ để nói «trực tiếp» — khoá G0 bị từ chối), kèm câu gợi ý từ nguồn;
  phủ: MỌI nguồn của `sang_loc` · `nguon_bo_sung` · `sang_loc_khong_loc` phải có bản ghi.

Nối vào đường khoá: `chuan_khoa.danh_gia` gộp kết quả vào trục trích dẫn của khâu G0 (lệch ⇒ CHUA_DAT, chưa đo ⇒
CHUA_DO) ⇒ `so_khoa.py chup` từ chối khoá G0 khi nội dung lệch nguồn. Không có tệp `G0_TONG_HOP_BANG_CHUNG` ⇒ không áp
dụng (tiêu chí G0 của bộ chấm tự đòi tệp đó).

Chế độ:
  kiem       --study <mã> [--ban-luu vN | --tep <đường dẫn>] [--json]   đối chiếu; mã thoát 0 đạt · 1 lệch · 2 chưa đo
  khung      --study <mã>                                               khung bản ghi trống cho nguồn chưa có bản ghi
  lay-tom-tat --study <mã> [--ghi]                                      lấy tóm tắt PubMed (miễn phí) để kiểm câu neo
                                                                        nguồn «tom_tat»; chạy thử mặc định
`--ban-luu vN` đọc bảng của bản lưu bất biến `qms/luu_tru/G0/vN/` (chứng minh chốt bắt lỗi lịch sử).

Mô-đun thuần ở phần đối chiếu: không gọi mạng, không ghi tệp (trừ `lay-tom-tat --ghi`). Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (OSError, ValueError):  # luồng không đổi mã hoá được (ống đã đóng…) — giữ nguyên
        pass

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))

import g0_tong_hop as GT  # noqa: E402
import so_mu as SM  # noqa: E402

SCHEMA_SO = "g0/ban_ghi_nguon/v1"
SCHEMA_TOM_TAT = "g0/tom_tat_nguon/v1"
THU_MUC = "nguon_g0"
NHOM_BANG = ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc")

#: Khái niệm nguồn đo, SO VỚI kết cục/khái niệm đã chốt của đề tài (thang 18/11 + nguyên tắc 21/11).
KHAI_NIEM = {
    "chinh": "đo đúng kết cục chính đã chốt",
    "phu": "đo đúng một kết cục phụ đã chốt",
    "khai_niem_chinh": "đo/bàn đúng khái niệm chính của câu hỏi",
    "hep_hon": "đo HẸP HƠN kết cục đã chốt (một khâu, một phần, một nhóm câu)",
    "khac_thao_tac": "KHÁC CÁCH thao tác hoá kết cục đã chốt (một lần đo thay vì xác nhận ≥ 3 tháng, mẫu số khác…)",
    "gan": "khái niệm GẦN, không phải kết cục nào đã chốt",
    "khoang_trong": "bàn đúng khoảng trống chăm sóc (nguồn không thực nghiệm)",
    "khac": "KHÁC khái niệm chính của câu hỏi",
}
#: Quần thể nguồn so với quần thể đề tài (khác nước/khác bối cảnh vẫn là «cung» — thang 18/11).
QUAN_THE = {
    "cung": "cùng quần thể bệnh (khác nước/khác bối cảnh vẫn tính là cùng)",
    "rong_co_so_rieng": "quần thể RỘNG HƠN có số liệu riêng/so sánh cho nhóm của đề tài",
    "rong_khong_so_rieng": "quần thể RỘNG HƠN, không có số liệu riêng cho nhóm của đề tài",
    "con": "QUẦN THỂ CON khác quần thể đề tài (bệnh viện chuyên khoa, nhóm bệnh riêng, loại người đã có bệnh…)",
}
DOI_TUONG = {"nguoi_benh": "người bệnh / hồ sơ người bệnh",
             "nhan_vien": "nhân viên y tế (nhận thức, thái độ, tự báo cáo)",
             "khac": "khác (không đo trên người — văn bản, chính sách…)"}
CACH_DO = {"phong_van": "phỏng vấn", "tu_bao_cao": "tự báo cáo / tự điền",
           "trich_ho_so": "trích hồ sơ, bệnh án điện tử, HIS", "do_truc_tiep": "đo trực tiếp / bấm giờ / quan sát",
           "xet_nghiem": "xét nghiệm", "khong_ap_dung": "không áp dụng"}
TRUONG_NEO = ("thuc_nghiem", "doi_tuong_do", "khai_niem", "quan_the", "cach_do", "co_mau", "cap_so")
NGUON_NEO = ("toan_van", "tom_tat")
LECH_N_TOI_DA = 0.05
#: N5 — dấu hiệu câu TIÊU CHUẨN CHỌN/LOẠI TRỪ (tiếng Việt + tiếng Anh). Hẹp có chủ ý: «lựa chọn ngẫu nhiên», «đối tượng
#: nghiên cứu», «tiêu chuẩn KDIGO», «criteria for measuring…», «signed the informed consent», «physicians were
#: recruited» hay «aged between 30 and 39» (câu kết quả) KHÔNG khớp — câu thiết kế/mục tiêu/kết quả thường có các cụm
#: đó, đúng kiểu lỗi vmj.v540i1.10302.
TIEU_CHUAN_CHON = re.compile(
    r"tiêu\s+(?:chuẩn|chí)\s+(?:chọn|lựa\s+chọn|loại\s+trừ|nhận|đưa\s+vào|lấy\s+mẫu)|loại\s+trừ|đủ\s+điều\s+kiện|"
    r"đồng\s+ý\s+tham\s+gia|(?:từ|đủ|≥|>=)\s*\d+\s*tuổi|\d+\s*tuổi\s+trở\s+lên|"
    r"inclusion|exclusion|eligib|(?:were|was|are)\s+(?:included|excluded|enrolled)|(?:included|excluded)\s+if\b|"
    r"selection\s+criteria|criteria\s+for\s+(?:inclusion|exclusion|selection)|"
    r"\bage[ds]?\s*(?:≥|>=|>|of\s+at\s+least|over|above)\s*\d+|\baged\s+\d+\s*(?:years?\s+)?(?:and|or)\s+(?:above|older|over)|"
    r"(?:at\s+least|older\s+than)\s+\d+\s+years|consent(?:ed)?\s+to\s+participate",
    re.I)
#: N5 — câu dài quá ngưỡng này (thường là cả đoạn PDF dính liền) không dùng làm gợi ý.
CAU_TOI_DA = 600

KHOP, LECH, CHUA_DO = "khop", "lech", "chua_do"
DAT, KHONG_DAT, CHUA_DO_KET = "DAT", "KHONG_DAT", "CHUA_DO"
MA_THOAT = {DAT: 0, KHONG_DAT: 1, CHUA_DO_KET: 2}


# ── đường dẫn ─────────────────────────────────────────────────────────────────────────────────────────────────────
def tep_so(out_dir: Path, study: str) -> Path:
    return Path(out_dir) / THU_MUC / f"BAN_GHI_NGUON_G0_{study}.json"


def tep_tom_tat(out_dir: Path, study: str) -> Path:
    return Path(out_dir) / THU_MUC / f"TOM_TAT_NGUON_G0_{study}.json"


def tep_bang(out_dir: Path, study: str, ban_luu: Optional[str] = None) -> Path:
    ten = GT.TEP_TONG_HOP.format(study=study)
    if ban_luu:
        if not re.fullmatch(r"v\d+", ban_luu):
            raise ValueError(f"bản lưu phải dạng vN, nhận {ban_luu!r}")
        return Path(out_dir) / "qms" / "luu_tru" / "G0" / ban_luu / ten
    return Path(out_dir) / ten


# ── chuẩn hoá chữ ─────────────────────────────────────────────────────────────────────────────────────────────────
def chuan_hoa(s: str) -> str:
    """NFKC → NFC → casefold, bỏ mọi ký tự không phải chữ/số: chịu được xuống dòng, gạch nối, dấu câu khác nhau của
    PDF/XML mà vẫn đòi đúng từng chữ."""
    s = unicodedata.normalize("NFC", unicodedata.normalize("NFKC", s or "")).casefold()
    return re.sub(r"[\W_]+", "", s)


_TRICH = re.compile(r"«[^»]*»|“[^”]*”|\"[^\"]*\"")


def bo_trich(s: str) -> str:
    """Bỏ phần TRÍCH (trong «…», “…”, "…"): câu trích lại lời bài/bản cũ không phải khẳng định của ô bảng."""
    return _TRICH.sub(" ", s or "")


def doc_so_nguyen(s: str) -> Optional[int]:
    """«1.236» · «1,236» · «29.008.890» · «300» ⇒ số nguyên; số thập phân («76,0») ⇒ None."""
    s = s.strip().rstrip(".,")
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):
        return int(re.sub(r"[.,]", "", s))
    if re.fullmatch(r"\d+", s):
        return int(s)
    return None


# ── thang mức liên quan (MỘT nguồn: g0_tong_hop) ──────────────────────────────────────────────────────────────────
def suy_lien_quan(rec: Dict[str, Any]) -> Tuple[str, str, Tuple[str, ...]]:
    """(nhãn, căn cứ trong thang, các trường QUYẾT ĐỊNH nhãn) — thứ tự luật theo `GT.NGUYEN_TAC_AP_DUNG`:
    khảo sát nhân viên y tế ⇒ khong; khác khái niệm ⇒ khong (kể cả cùng quần thể); nguồn không thực nghiệm bàn đúng
    khái niệm/khoảng trống ⇒ gian_tiep; đo hẹp hơn/khác cách thao tác hoá/khái niệm gần ⇒ gian_tiep; đúng kết cục hay
    khái niệm chính: cùng quần thể hoặc quần thể rộng hơn CÓ số riêng ⇒ truc_tiep, quần thể con hoặc rộng hơn không
    có số riêng ⇒ gian_tiep."""
    if rec.get("doi_tuong_do") == "nhan_vien":
        return "khong", "21/11 (4): khảo sát nhân viên y tế, không đo kết cục ở người bệnh", ("doi_tuong_do",)
    k = rec.get("khai_niem")
    if k == "khac":
        return "khong", "18/11: khác khái niệm chính của câu hỏi, kể cả khi cùng quần thể", ("khai_niem",)
    if rec.get("thuc_nghiem") is False:
        return ("gian_tiep", "21/11 (3): nguồn không thực nghiệm bàn đúng khoảng trống/khái niệm chính",
                ("thuc_nghiem", "khai_niem"))
    if k in ("hep_hon", "khac_thao_tac", "gan", "khoang_trong"):
        return ("gian_tiep", "21/11 (2) + 18/11: đo hẹp hơn, khác cách thao tác hoá hoặc khái niệm gần",
                ("khai_niem",))
    q = rec.get("quan_the")
    if q in ("cung", "rong_co_so_rieng"):
        return ("truc_tiep", "18/11 + 21/11 (1): đúng kết cục/khái niệm đã chốt, cùng quần thể hoặc quần thể rộng hơn "
                "có số riêng", ("khai_niem", "quan_the"))
    return ("gian_tiep", "18/11: quần thể con / 21/11 (1): quần thể rộng hơn không có số riêng",
            ("khai_niem", "quan_the"))


def kiem_ban_ghi(khoa: str, rec: Any) -> List[str]:
    """Lỗi LƯỢC ĐỒ của một bản ghi (rỗng = hợp lệ). Bản ghi sai lược đồ ⇒ ⚪ của nguồn đó, không đoán."""
    if not isinstance(rec, dict):
        return [f"{khoa}: bản ghi không phải đối tượng JSON"]
    loi: List[str] = []
    if not isinstance(rec.get("thuc_nghiem"), bool):
        loi.append("thiếu/ sai «thuc_nghiem» (true/false)")
    for truong, mien in (("doi_tuong_do", DOI_TUONG), ("khai_niem", KHAI_NIEM), ("quan_the", QUAN_THE)):
        if rec.get(truong) not in mien:
            loi.append(f"«{truong}» = {rec.get(truong)!r} ngoài miền {sorted(mien)}")
    cd = rec.get("cach_do", [])
    if not isinstance(cd, list) or any(x not in CACH_DO for x in cd):
        loi.append(f"«cach_do» phải là danh sách trong {sorted(CACH_DO)}")
    cm = rec.get("co_mau")
    if cm is not None and not (isinstance(cm, dict) and isinstance(cm.get("tong"), int)
                               and isinstance(cm.get("nhom", {}), dict)
                               and all(isinstance(v, int) for v in (cm.get("nhom") or {}).values())):
        loi.append("«co_mau» phải dạng {\"tong\": số nguyên, \"nhom\": {tên: số nguyên}}")
    cs = rec.get("cap_so", [])
    if not isinstance(cs, list) or any(not (isinstance(c, dict) and isinstance(c.get("k"), int)
                                            and isinstance(c.get("n"), int)) for c in cs):
        loi.append("«cap_so» phải là danh sách {\"k\": số nghiên cứu, \"n\": số người}")
    neo = rec.get("neo")
    if not isinstance(neo, list) or not neo:
        loi.append("thiếu «neo» (ít nhất một câu neo nguyên văn)")
    else:
        for i, x in enumerate(neo):
            if not (isinstance(x, dict) and x.get("nguon") in NGUON_NEO and isinstance(x.get("trich"), str)
                    and len(chuan_hoa(x["trich"])) >= 12 and isinstance(x.get("ung_ho"), list)
                    and x["ung_ho"] and all(t in TRUONG_NEO for t in x["ung_ho"])):
                loi.append(f"neo[{i}] sai lược đồ (nguon ∈ {NGUON_NEO}, trich ≥ 12 ký tự chữ/số, ung_ho ⊂ "
                           f"{TRUONG_NEO})")
    if not str(rec.get("ghi_chu") or "").strip():
        loi.append("thiếu «ghi_chu» (lý do xếp khái niệm/quần thể theo thang)")
    return [f"{khoa}: {x}" for x in loi]


# ── đọc sổ ────────────────────────────────────────────────────────────────────────────────────────────────────────
def doc_json(p: Path) -> Any:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def doc_so(p: Path, study: str) -> Dict[str, Any]:
    d = doc_json(p)
    if not isinstance(d, dict) or d.get("schema") != SCHEMA_SO or d.get("study") != study \
            or not isinstance(d.get("ban_ghi"), dict):
        raise ValueError(f"{p.name}: sai lược đồ (schema {SCHEMA_SO}, study {study}, ban_ghi là đối tượng)")
    return d


def doc_tom_tat(p: Path) -> Dict[str, str]:
    """{định danh: tiêu đề + tóm tắt} từ bản lưu tóm tắt PubMed; dấu băm từng mục phải khớp (sửa tay ⇒ ValueError)."""
    if not p.exists():
        return {}
    d = doc_json(p)
    if not isinstance(d, dict) or d.get("schema") != SCHEMA_TOM_TAT or not isinstance(d.get("ban"), dict):
        raise ValueError(f"{p.name}: sai lược đồ {SCHEMA_TOM_TAT}")
    out: Dict[str, str] = {}
    for k, v in d["ban"].items():
        van = van_tom_tat(v)
        if hashlib.sha256(van.encode("utf-8")).hexdigest() != v.get("sha256"):
            raise ValueError(f"{p.name}: mục «{k}» không khớp dấu băm (tóm tắt bị sửa tay?)")
        out[k] = van
    return out


def van_tom_tat(v: Dict[str, Any]) -> str:
    """Văn bản đối chiếu câu neo «tom_tat»: tiêu đề + tóm tắt + loại xuất bản PubMed (căn cứ «nguồn không thực nghiệm»
    của tổng quan tường thuật/hướng dẫn khi tóm tắt không tự nói)."""
    lx = "; ".join(str(x) for x in (v.get("publication_types") or []))
    return f"{v.get('title', '')}\n{v.get('abstract', '')}\nPublication types: {lx}"


def dinh_danh(row: Dict[str, Any]) -> Optional[str]:
    if row.get("pmid"):
        return f"PMID {str(row['pmid']).strip()}"
    if row.get("doi"):
        return f"doi:{str(row['doi']).strip().lower()}"
    return None


def cac_hang(bang: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    return [(nhom, r) for nhom in NHOM_BANG for r in (bang.get(nhom) or []) if isinstance(r, dict)]


# ── toàn văn trong kho đề tài ─────────────────────────────────────────────────────────────────────────────────────
# Chốt nội dung G0 nằm trong chuỗi cổng (`chuan_khoa.nguon_that`) ⇒ KHÔNG nạp `kiem_tong_quan_g0_api` /
# `kiem_trich_dan_toan_van` (cả hai kéo `api_claude_nc` → thư viện `anthropic`, ngoài THU_VIEN_CHUOI_CONG). Ba hàm dưới
# là bản ĐỌC NGOẠI TUYẾN cùng quy ước kho của hai mô-đun đó; test tương đương ghim chúng khớp nhau
# (`tests/test_doi_chieu_nguon_g0_20261216.py::test_tro_giup_toan_van_khop_mo_dun_api`).
THU_MUC_PDF = ("toan_van_tltk", "toan_van_trong_nuoc")
TEP_TAP_CHI_TRONG_NUOC = REPO / "config" / "tap_chi_trong_nuoc_doi.json"


def _tep_toan_van(out_dir: Path, khoa: str) -> List[Path]:
    """Tệp toàn văn ứng viên trong kho đề tài — cùng thứ tự ưu tiên `kiem_tong_quan_g0_api.tep_toan_van`."""
    pmid = khoa[5:] if khoa.startswith("PMID ") else None
    doi = khoa[4:] if khoa.startswith("doi:") else None
    ung: List[Path] = []
    if pmid:
        ung += sorted((out_dir / "toan_van_oa").glob(f"PMID-{pmid}_*.xml"))
        ung += sorted((out_dir / "toan_van_tltk").glob(f"PMID-{pmid}*.pdf"))
        # 16/12/2026 (BTM PMID 41358900): `chep_toan_van_tltk.py` chép PDF của EndNote theo DOI (`DOI-<doi>.pdf`) dù bài
        # có PMID — khoá PMID không thấy tệp đó nên câu neo toàn văn bị báo «kho không có tệp». Nối PMID ↔ tệp qua biên
        # nhận chép (đã kiểm định danh DOI/PMID trong toàn văn trước khi chép); băm lệch biên nhận ⇒ không nhận tệp.
        ung += _tep_theo_bien_nhan(out_dir, pmid)
    if doi:
        goc = f"DOI-{doi.strip().lower().replace('/', '_')}"
        for thu_muc in THU_MUC_PDF:
            ung += [out_dir / thu_muc / f"{goc}_UPW.pdf", out_dir / thu_muc / f"{goc}.pdf"]
    return [p for p in dict.fromkeys(ung) if p.is_file()]


def _tep_theo_bien_nhan(out_dir: Path, pmid: str) -> List[Path]:
    """Tệp toàn văn của PMID theo biên nhận `toan_van_tltk/CHEP_TU_ENDNOTE.jsonl` — chỉ nhận tệp còn đúng SHA-256 đã
    ghi lúc chép (tệp bị thay/sửa sau đó không được tính là toàn văn của bài)."""
    bn = Path(out_dir) / "toan_van_tltk" / "CHEP_TU_ENDNOTE.jsonl"
    try:
        dong = bn.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    ra: List[Path] = []
    for d in dong:
        try:
            r = json.loads(d)
        except ValueError:
            continue
        if not isinstance(r, dict) or str(r.get("pmid") or "") != pmid or not isinstance(r.get("tep"), str):
            continue
        tep = bn.parent / Path(r["tep"]).name
        try:
            bam = hashlib.sha256(tep.read_bytes()).hexdigest()
        except OSError:
            continue
        if bam == r.get("sha256"):
            ra.append(tep)
    return ra


def _tien_to_doi(doi: Optional[str]) -> Optional[str]:
    m = re.match(r"(10\.\d{4,9})[/_]", str(doi or "").strip().lower())
    return m.group(1) if m else None


def _tien_to_trong_nuoc() -> Dict[str, Dict[str, str]]:
    try:
        d = json.loads(TEP_TAP_CHI_TRONG_NUOC.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): v for k, v in (d.get("tien_to") or {}).items() if isinstance(v, dict)}


def duoc_doc_ngoai_tuyen(p: Path, doi: Optional[str]) -> bool:
    """Tệp toàn văn được phép đọc theo lời duyệt điều khoản (`kiem_trich_dan_toan_van.duoc_gui_api`) — CHỈ các nhánh
    xác định được không cần mạng (PMC XML, Unpaywall, kho/tạp chí trong nước). Bản DOI khác cần tra Crossref ⇒ không đòi
    câu neo toàn văn (không bao giờ đòi điều không kiểm được ngoại tuyến)."""
    if p.suffix.lower() == ".xml" and p.parent.name == "toan_van_oa":
        return True
    if p.stem.endswith("_UPW") or p.parent.name == "toan_van_trong_nuoc":
        return True
    tt = _tien_to_doi(doi) or (_tien_to_doi(p.name[4:]) if p.name.startswith("DOI-") else None)
    return bool(tt and _tien_to_trong_nuoc().get(tt))


def _van_pmc_xml(p: Path) -> str:
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    goc = ET.parse(p).getroot()
    mu = SM.chu_thich_mu(goc)      # kiểu trích dẫn của cả bài, tính một lần
    dong: List[str] = []
    for the in goc.iter():
        if the.tag.rsplit("}", 1)[-1] in ("article-title", "title", "p", "td", "th", "caption"):
            s = " ".join(SM.chu_xml(the, mu).split())
            if s and (not dong or dong[-1] != s):
                dong.append(s)
    return "\n".join(dong)


def _doc_van(p: Path) -> str:
    """Chữ của tệp toàn văn (NFKC, giữ số mũ và số chú thích) — cùng cách `kiem_tong_quan_g0_api._doc_toan_van`;
    hỏng/không đọc được ⇒ rỗng."""
    try:
        if p.suffix.lower() == ".xml":
            van = _van_pmc_xml(p)
        else:
            if str(REPO) not in sys.path:
                sys.path.insert(0, str(REPO))
            logging.getLogger("pypdf").setLevel(logging.ERROR)  # PDF NXB hay có khoá trùng — cảnh báo vô hại
            try:
                from app.sources.guideline_fulltext_common import trich_van_ban_tu_pdf  # noqa: PLC0415
            except Exception:  # thiếu pypdf/engine — không đọc được, không đoán
                return ""
            van = trich_van_ban_tu_pdf(p.read_bytes(), None) or ""
    except Exception:  # XML hỏng / PDF không đọc được — không dùng, không đoán
        return ""
    return SM.nfkc_giu_mu(van)


# ── khẳng định trong ô bảng ───────────────────────────────────────────────────────────────────────────────────────
#: (mã khẳng định, mẫu) — khớp trên văn bản ô SAU KHI bỏ phần trích. Mẫu hẹp có chủ ý: «phỏng vấn trực tiếp» KHÔNG là
#: khẳng định «đo trực tiếp».
KHANG_DINH_CACH_DO = (
    ("do_truc_tiep", re.compile(r"\bđo\s+(?:thời\s+gian\s+(?:chờ\s+)?(?:khám\s+)?)?trực\s+tiếp\b|\bbấm\s+giờ\b",
                                re.I)),
    ("khong_trich_ho_so", re.compile(r"\bkhông\s+(?:lấy\s+|trích\s+)?từ\s+(?:mốc\s+)?HIS\b", re.I)),
    ("trich_ho_so", re.compile(r"\btrích(?:\s+xuất)?\s+(?:từ\s+)?(?:hệ\s+thống\s+)?(?:hồ\s+sơ|bệnh\s+án|HIS)\b",
                               re.I)),
    # «tự khai» đứng một mình mơ hồ («mà bài tự khai» = lời của chính bài báo, không phải cách đo) ⇒ chỉ nhận khi chủ
    # ngữ là người được đo hoặc dạng «tự khai báo» (16/12/2026, dương tính giả BTM PMID 39487060).
    ("tu_bao_cao", re.compile(r"\btự\s+(?:báo\s+cáo|khai\s+báo|điền)\b|\b(?:người\s+bệnh|bệnh\s+nhân|đối\s+tượng|"
                              r"người\s+tham\s+gia|người\s+trả\s+lời)\s+tự\s+khai\b", re.I)),
)
_N_BANG = re.compile(r"\bn\s*=\s*(\d[\d.,]*)", re.I)
_CAP = re.compile(r"(\d[\d.,]*)\s+(?:nghiên\s+cứu|đoàn\s+hệ|thử\s+nghiệm)\b[^.;]{0,40}?"
                  r"(\d[\d.,]*)\s*(triệu|nghìn|ngàn)?\s+(?:người|bệnh\s+nhân|người\s+tham\s+gia)\b", re.I)


def van_o(row: Dict[str, Any]) -> str:
    return "\n".join(str(row.get(t) or "") for t in ("thiet_ke_that", "tom_tat", "ly_do"))


def khang_dinh_cach_do(van: str) -> List[str]:
    v = bo_trich(van)
    return [ma for ma, mau in KHANG_DINH_CACH_DO if mau.search(v)]


def so_n(van: str) -> List[int]:
    out: List[int] = []
    for m in _N_BANG.finditer(bo_trich(van)):
        x = doc_so_nguyen(m.group(1))
        if x is not None:
            out.append(x)
    return out


def cap_so_o(van: str) -> List[Tuple[int, float, str]]:
    """Cặp (k, N, đoạn) «k nghiên cứu/đoàn hệ … N người» trong một mệnh đề (không vượt «.» hay «;»)."""
    out: List[Tuple[int, float, str]] = []
    for m in _CAP.finditer(bo_trich(van)):
        k = doc_so_nguyen(m.group(1))
        so = m.group(2).strip().rstrip(".,")
        don_vi = (m.group(3) or "").lower()
        if k is None:
            continue
        if don_vi:
            try:
                n = float(so.replace(".", "").replace(",", ".")) * (1e6 if don_vi == "triệu" else 1e3)
            except ValueError:
                continue
        else:
            x = doc_so_nguyen(so)
            if x is None:
                continue
            n = float(x)
        out.append((k, n, m.group(0)))
    return out


# ── đối chiếu một nguồn ───────────────────────────────────────────────────────────────────────────────────────────
def kiem_neo(rec: Dict[str, Any], khoa: str, out_dir: Path, tom_tat: Dict[str, str],
             doc_van: Optional[Callable[[Path], str]] = None,
             tim_tep: Optional[Callable[[Path, str], List[Path]]] = None,
             chi_tiet: Optional[Dict[str, Any]] = None) -> Tuple[set, List[str], bool]:
    """(trường có câu neo đã tìm thấy, ghi chú ⚪, có câu neo toàn văn đã tìm thấy?). Bộ đọc/tìm tệp phân giải LÚC GỌI
    (không gắn cứng lúc định nghĩa hàm) để kiểm thử thay được. `chi_tiet` (nếu có) nhận thêm `neo_thay` (các câu neo đã
    tìm thấy) và `phai_tv` (kho có toàn văn được phép đọc) — dùng cho luật N5."""
    doc_van = doc_van or _doc_van
    tim_tep = tim_tep or _tep_toan_van
    tep = tim_tep(out_dir, khoa)
    van_tho = [doc_van(p) for p in tep]
    van_tv = [chuan_hoa(v) for v in van_tho]
    van_tt = chuan_hoa(tom_tat.get(khoa, ""))
    da_neo: set = set()
    chua: List[str] = []
    co_tv = False
    neo_thay: List[Dict[str, Any]] = []
    for i, x in enumerate(rec.get("neo") or []):
        q = chuan_hoa(x["trich"])
        if x["nguon"] == "toan_van":
            if not van_tv:
                chua.append(f"neo[{i}] ghi nguồn toàn văn nhưng kho đề tài không có tệp toàn văn của {khoa}")
                continue
            thay = any(q in v for v in van_tv)
        else:
            if not van_tt:
                chua.append(f"neo[{i}] ghi nguồn tóm tắt nhưng chưa lưu tóm tắt của {khoa} "
                            "(doi_chieu_nguon_g0.py lay-tom-tat --ghi)")
                continue
            thay = q in van_tt
        if thay:
            da_neo.update(x["ung_ho"])
            co_tv = co_tv or x["nguon"] == "toan_van"
            neo_thay.append(x)
        else:
            chua.append(f"neo[{i}] KHÔNG tìm thấy nguyên văn trong {x['nguon']} của {khoa}: «{x['trich'][:80]}»")
    doi = khoa[4:] if khoa.startswith("doi:") else None
    phai_tv = any(duoc_doc_ngoai_tuyen(p, doi) for p in tep)
    if phai_tv and not co_tv:
        chua.append(f"kho đề tài có toàn văn được phép đọc của {khoa} mà bản ghi chưa có câu neo toàn văn nào tìm thấy "
                    "(tom_tat ghi theo mục phương pháp toàn văn — CAPA-20261214-01)")
    if chi_tiet is not None:
        chi_tiet.update(neo_thay=neo_thay, phai_tv=phai_tv,
                        van_nguon=van_tho if van_tho else [tom_tat.get(khoa, "")])
    return da_neo, chua, co_tv


def cau_tieu_chuan(van: str) -> List[str]:
    """Các câu của một văn bản nguồn khớp `TIEU_CHUAN_CHON` (gộp khoảng trắng trước — PDF ngắt dòng giữa câu)."""
    gon = re.sub(r"\s+", " ", van or "")
    # «… were eligible.¹² Patients …»: số chú thích đứng giữa hai câu
    cau = re.split(r"(?=\s)(?:(?<=;)|" + SM.SAU_CAU + r")\s+", gon)
    return [c.strip() for c in cau if TIEU_CHUAN_CHON.search(c) and 12 <= len(c.strip()) <= CAU_TOI_DA]


def kiem_n5(neo_thay: Sequence[Dict[str, Any]], phai_tv: bool, van_nguon: Sequence[str] = ()) -> Optional[str]:
    """Luật N5 — None = đạt; chuỗi = lý do ⚪. Chỉ gọi khi nhãn suy ra «trực tiếp» dựa vào `quan_the`.

    Đạt khi (a) có câu neo ĐÃ TÌM THẤY ủng hộ `quan_the` là câu tiêu chuẩn chọn/loại trừ (`TIEU_CHUAN_CHON`), lấy từ
    toàn văn khi kho có toàn văn được phép đọc; hoặc (b) văn nguồn (`van_nguon`) KHÔNG có câu tiêu chuẩn nào — bài
    không nêu tiêu chuẩn thì câu mô tả mẫu là căn cứ tốt nhất hiện có. Còn lại ⚪, kèm tối đa 3 câu tiêu chuẩn máy thấy
    trong nguồn để lập lại bản ghi. Câu mục tiêu/thiết kế không đủ: nó không nói quần thể có bị thu hẹp (vd chỉ người
    có chỉ định cận lâm sàng) hay không."""
    qt = [x for x in neo_thay if "quan_the" in (x.get("ung_ho") or [])]
    hop = [x for x in qt if TIEU_CHUAN_CHON.search(str(x.get("trich") or ""))
           and (not phai_tv or x.get("nguon") == "toan_van")]
    if hop:
        return None
    tc = [c for v in van_nguon for c in cau_tieu_chuan(v)]
    if qt and not tc:
        return None
    noi = "từ toàn văn " if phai_tv else ""
    goi_y = "; ".join(f"«{c[:160]}»" for c in tc[:3]) or "(nguồn chưa có câu neo quần thể nào)"
    return (f"nhãn «truc_tiep» dựa vào quần thể nhưng chưa có câu neo {noi}là TIÊU CHUẨN CHỌN/LOẠI TRỪ cho «quan_the» "
            f"({len(qt)} câu neo quần thể hiện có là câu mục tiêu/thiết kế/kết quả) — trích nguyên văn tiêu chuẩn chọn "
            f"hoặc loại trừ rồi xếp lại quần thể (CAPA-20261216-01, lần mở 16/12 13:15Z); nguồn có: {goi_y}")


def doi_chieu_hang(row: Dict[str, Any], nhom: str, rec: Optional[Dict[str, Any]], out_dir: Path,
                   tom_tat: Dict[str, str], *, n5: bool = True, **kw: Any) -> Dict[str, Any]:
    """`n5=False` chỉ dùng cho phép đo của đợt chuẩn ĐÃ DUYỆT trước N5 (DC-20261216-G0-NOI-DUNG): phép đo một đợt
    phải đo đúng luật của đợt đó, luật N5 có đợt riêng (DC-20261220-G0-N5). Chuẩn khoá luôn áp N5."""
    khoa = dinh_danh(row) or "?"
    kq: Dict[str, Any] = {"khoa": khoa, "nhom": nhom, "lien_quan": row.get("lien_quan"), "lech": [], "chua_do": []}
    if rec is None:
        kq["chua_do"].append(f"{khoa} ({nhom}): chưa có bản ghi nguồn — lập bản ghi có câu neo trước khi khoá G0")
        kq["ket"] = CHUA_DO
        return kq
    loi = kiem_ban_ghi(khoa, rec)
    if loi:
        kq["chua_do"] += loi
        kq["ket"] = CHUA_DO
        return kq
    ct: Dict[str, Any] = {}
    da_neo, chua_neo, _ = kiem_neo(rec, khoa, out_dir, tom_tat, chi_tiet=ct, **kw)
    kq["chua_do"] += chua_neo
    nhan, can_cu, quyet = suy_lien_quan(rec)
    kq["nhan_suy"] = nhan
    thieu = [t for t in quyet if t not in da_neo]
    if thieu:
        kq["chua_do"].append(f"{khoa}: trường quyết định nhãn chưa có câu neo tìm thấy: {', '.join(thieu)}")
    elif row.get("lien_quan") != nhan:
        kq["lech"].append(f"N1 {khoa} ({nhom}): bảng ghi lien_quan={row.get('lien_quan')!r} nhưng bản ghi nguồn suy ra "
                          f"«{nhan}» — {can_cu}; {str(rec.get('ghi_chu'))[:200]}")
    if n5 and not thieu and nhan == "truc_tiep" and "quan_the" in quyet:
        loi_n5 = kiem_n5(ct.get("neo_thay") or [], bool(ct.get("phai_tv")), ct.get("van_nguon") or ())
        if loi_n5:
            kq["chua_do"].append(f"N5 {khoa} ({nhom}): {loi_n5}")
    van = van_o(row)
    kd = khang_dinh_cach_do(van)
    if kd:
        cd = set(rec.get("cach_do") or [])
        if "cach_do" not in da_neo:
            kq["chua_do"].append(f"{khoa}: ô bảng khẳng định cách đo ({', '.join(kd)}) mà bản ghi chưa có câu neo cho "
                                 "«cach_do»")
        else:
            for ma in kd:
                phu_dinh = ma == "khong_trich_ho_so"
                sai = ("trich_ho_so" in cd) if phu_dinh else (ma not in cd)
                if sai:
                    kq["lech"].append(f"N2 {khoa} ({nhom}): ô bảng khẳng định cách đo «{ma}» nhưng nguồn ghi "
                                      f"cach_do={sorted(cd)}")
    ns = so_n(van)
    if ns:
        cm = rec.get("co_mau")
        if not cm or "co_mau" not in da_neo:
            kq["chua_do"].append(f"{khoa}: ô bảng ghi n = {ns} mà bản ghi chưa có «co_mau» có câu neo")
        else:
            hop = {cm["tong"], *(cm.get("nhom") or {}).values()}
            for x in ns:
                if x not in hop:
                    kq["lech"].append(f"N3a {khoa} ({nhom}): ô bảng ghi n = {x} nhưng cỡ mẫu nguồn là {cm['tong']}"
                                      + (f" (nhóm {cm['nhom']})" if cm.get("nhom") else ""))
    cps = cap_so_o(van)
    if cps:
        cs = rec.get("cap_so") or []
        if not cs or "cap_so" not in da_neo:
            kq["chua_do"].append(f"{khoa}: ô bảng ghi cặp «k nghiên cứu … N người» mà bản ghi chưa có «cap_so» có câu "
                                 "neo")
        else:
            for k, n, doan in cps:
                if not any(c["k"] == k and abs(c["n"] - n) <= LECH_N_TOI_DA * c["n"] for c in cs):
                    kq["lech"].append(f"N3b {khoa} ({nhom}): ô bảng ghép «{doan.strip()}» nhưng nguồn chỉ có cặp "
                                      f"{[(c['k'], c['n']) for c in cs]}")
    kq["ket"] = LECH if kq["lech"] else CHUA_DO if kq["chua_do"] else KHOP
    return kq


def doi_chieu(study: str, out_dir: Path, *, ban_luu: Optional[str] = None, tep: Optional[Path] = None,
              so: Optional[Path] = None, **kw: Any) -> Dict[str, Any]:
    """Đối chiếu MỌI nguồn của bảng G0 (bản sống, bản lưu `ban_luu`, hoặc tệp `tep`) với sổ bản ghi nguồn."""
    out_dir = Path(out_dir)
    p_bang = Path(tep) if tep else tep_bang(out_dir, study, ban_luu)
    nguon_bang = f"bản lưu {ban_luu}" if ban_luu else (str(tep) if tep else "bản sống")
    kq: Dict[str, Any] = {"study": study, "bang": nguon_bang, "hang": [], "loi": []}
    try:
        bang = doc_json(p_bang)
    except (OSError, ValueError) as exc:
        kq.update(ket=CHUA_DO_KET, loi=[f"không đọc được bảng G0 {p_bang.name}: {exc}"])
        return kq
    p_so = Path(so) if so else tep_so(out_dir, study)
    ban_ghi: Dict[str, Any] = {}
    if p_so.exists():
        try:
            ban_ghi = doc_so(p_so, study)["ban_ghi"]
        except (OSError, ValueError) as exc:
            kq["loi"].append(f"sổ bản ghi nguồn: {exc}")
    else:
        kq["loi"].append(f"chưa có sổ bản ghi nguồn {p_so.name}")
    try:
        tt = doc_tom_tat(tep_tom_tat(p_so.parent.parent, study) if so else tep_tom_tat(out_dir, study))
    except (OSError, ValueError) as exc:
        tt = {}
        kq["loi"].append(f"bản lưu tóm tắt: {exc}")
    for nhom, row in cac_hang(bang):
        khoa = dinh_danh(row)
        if khoa is None:
            kq["hang"].append({"khoa": "?", "nhom": nhom, "ket": CHUA_DO, "lech": [],
                               "chua_do": [f"hàng {nhom} không có PMID/DOI"]})
            continue
        kq["hang"].append(doi_chieu_hang(row, nhom, ban_ghi.get(khoa), out_dir, tt, **kw))
    lech = [h for h in kq["hang"] if h["ket"] == LECH]
    chua = [h for h in kq["hang"] if h["ket"] == CHUA_DO]
    kq["so_hang"] = len(kq["hang"])
    kq["so_ban_ghi"] = sum(1 for h in kq["hang"] if h["khoa"] in ban_ghi)
    kq["so_lech"] = len(lech)
    kq["so_chua_do"] = len(chua)
    kq["ket"] = KHONG_DAT if lech else CHUA_DO_KET if (chua or kq["loi"]) else DAT
    return kq


# ── nối vào chuẩn khoá ────────────────────────────────────────────────────────────────────────────────────────────
def muc_chan(study: str, gate: str, out_dir: Path, toi_da: int = 8) -> Tuple[List[str], List[str]]:
    """(lệch ⇒ 🔴, chưa đo ⇒ ⚪) cho `chuan_khoa`. Chỉ khâu G0; không có bảng G0 ⇒ không áp dụng."""
    if gate != "G0" or not tep_bang(Path(out_dir), study).exists():
        return [], []
    kq = doi_chieu(study, Path(out_dir))
    chan = [x for h in kq["hang"] for x in h["lech"]]
    chua = list(kq["loi"]) + [x for h in kq["hang"] for x in h["chua_do"]]

    def _gon(ds: List[str], loai: str) -> List[str]:
        if len(ds) <= toi_da:
            return ds
        return ds[:toi_da] + [f"… và {len(ds) - toi_da} mục {loai} nữa (doi_chieu_nguon_g0.py kiem --study {study})"]

    return _gon(chan, "lệch"), _gon(chua, "chưa đo")


def do_tac_dong(study: str, gate: str, out_dir: Path, ban_luu: str) -> Dict[str, Any]:
    """Phép đo của đợt chuẩn «nội dung G0» cho `dot_chuan.py tac-dong`: đối chiếu NỘI DUNG ĐÃ KHOÁ (bản lưu bất biến
    `ban_luu`) với sổ bản ghi nguồn. Trả {ket: DAT · KHONG_DAT · CHUA_DO, chi_tiet}. Chỉ đọc."""
    if gate != "G0":
        return {"ket": CHUA_DO_KET, "chi_tiet": [f"đợt nội dung G0 không có phép đo cho {gate}"]}
    kq = doi_chieu(study, Path(out_dir), ban_luu=ban_luu, n5=False)
    chi = [f"{kq.get('so_hang', 0)} nguồn · {kq.get('so_ban_ghi', 0)} có bản ghi · {kq.get('so_lech', 0)} lệch · "
           f"{kq.get('so_chua_do', 0)} chưa đo"] + list(kq["loi"])
    chi += [x for h in kq["hang"] for x in h["lech"]][:8]
    return {"ket": kq["ket"], "chi_tiet": chi}


def do_tac_dong_n5(study: str, gate: str, out_dir: Path, ban_luu: str) -> Dict[str, Any]:
    """Phép đo của đợt chuẩn N5 (DC-20261220-G0-N5) cho `dot_chuan.py tac-dong`: mỗi nguồn «trực tiếp» của bảng G0
    ĐÃ KHOÁ phải có câu neo quần thể là câu tiêu chuẩn chọn/loại trừ. N5 không bao giờ ra KHONG_DAT (thiếu câu neo là
    việc lập lại bản ghi nguồn — nằm ngoài nội dung khoá, không phá khoá) ⇒ chỉ DAT hoặc CHUA_DO. Hàng «trực tiếp» mà N5
    chưa chấm được (chưa có bản ghi / chưa đủ câu neo) cũng là CHUA_DO — không bao giờ xanh giả. Chỉ đọc."""
    if gate != "G0":
        return {"ket": CHUA_DO_KET, "chi_tiet": [f"đợt N5 không có phép đo cho {gate}"]}
    kq = doi_chieu(study, Path(out_dir), ban_luu=ban_luu)
    if not kq["hang"]:
        return {"ket": CHUA_DO_KET, "chi_tiet": list(kq["loi"]) or ["bảng G0 không có nguồn nào"]}
    thieu_n5: List[str] = []
    chua_cham: List[str] = []
    for h in kq["hang"]:
        if "truc_tiep" not in (h.get("lien_quan"), h.get("nhan_suy")):
            continue
        n5 = [x for x in h["chua_do"] if x.startswith("N5 ")]
        if n5:
            thieu_n5 += n5
        elif h["chua_do"]:
            chua_cham.append(f"{h['khoa']} ({h['nhom']}): N5 chưa chấm được — {h['chua_do'][0][:160]}")
    chi = [f"{len(thieu_n5)} nguồn trực tiếp thiếu câu neo tiêu chuẩn · {len(chua_cham)} chưa chấm được"]
    chi += (thieu_n5 + chua_cham)[:8] + list(kq["loi"])
    return {"ket": CHUA_DO_KET if (thieu_n5 or chua_cham or kq["loi"]) else DAT, "chi_tiet": chi}


# ── khung bản ghi và tóm tắt PubMed ───────────────────────────────────────────────────────────────────────────────
def khung(study: str, out_dir: Path) -> Dict[str, Any]:
    kq = doi_chieu(study, out_dir)
    co = set()
    p = tep_so(out_dir, study)
    if p.exists():
        co = set(doc_so(p, study)["ban_ghi"])
    bang = doc_json(tep_bang(out_dir, study))
    out: Dict[str, Any] = {}
    for nhom, row in cac_hang(bang):
        k = dinh_danh(row)
        if k and k not in co:
            # Chỉ nhóm + tiêu đề: bản ghi phải lập MÙ với nhãn/ô bảng, nếu không phép đối chiếu tự khớp vô nghĩa.
            out[k] = {"_hang": {"nhom": nhom, "tieu_de": str(row.get("tieu_de") or "")[:200]},
                      "thuc_nghiem": None, "doi_tuong_do": None, "khai_niem": None, "quan_the": None, "cach_do": [],
                      "co_mau": None, "cap_so": [], "neo": [], "ghi_chu": ""}
    return {"study": study, "thieu": len(out), "ket_doi_chieu": kq["ket"], "khung": out}


def lay_tom_tat(study: str, out_dir: Path, *, ghi: bool = False, lay: Optional[Callable] = None) -> Dict[str, Any]:
    """Lấy tiêu đề + tóm tắt PubMed (E-utilities, miễn phí) cho mọi PMID có bản ghi dùng câu neo «tom_tat»; lưu kèm dấu
    băm để lượt đối chiếu ngoại tuyến phát hiện sửa tay. Chạy thử mặc định."""
    so = doc_so(tep_so(out_dir, study), study)["ban_ghi"]
    can = sorted(k[5:] for k, r in so.items() if k.startswith("PMID ")
                 and any(isinstance(x, dict) and x.get("nguon") == "tom_tat" for x in (r.get("neo") or [])))
    kq: Dict[str, Any] = {"study": study, "can_lay": len(can), "da_ghi": False, "loi": []}
    if not ghi or not can:
        return kq
    if lay is None:
        sys.path.insert(0, str(REPO))
        from app.sources.pubmed import PubMedClient  # noqa: PLC0415

        lay = PubMedClient().fetch_abstracts
    p = tep_tom_tat(out_dir, study)
    cu = doc_json(p) if p.exists() else {"schema": SCHEMA_TOM_TAT, "study": study, "ban": {}}
    for i in range(0, len(can), 100):
        ban = lay(can[i:i + 100]) or {}
        for pm in can[i:i + 100]:
            r = ban.get(pm) or {}
            # Bài không có tóm tắt (xã luận, thư) vẫn lưu tiêu đề + loại bài của PubMed: câu neo «tom_tat» khi đó chỉ
            # neo được tiêu đề/loại bài. Không tiêu đề lẫn tóm tắt ⇒ không có gì để neo ⇒ báo lỗi, không ghi.
            co_noi_dung = str(r.get("abstract") or "").strip() or str(r.get("title") or "").strip()
            if r.get("status") != "resolved" or not co_noi_dung:
                kq["loi"].append(f"PMID {pm}: {r.get('status', 'không có')} — {r.get('reason', 'không có tóm tắt')}")
                continue
            muc = {"title": str(r.get("title") or ""), "abstract": str(r.get("abstract") or ""),
                   "publication_types": [str(x) for x in (r.get("publication_types") or [])],
                   "nguon": "PubMed E-utilities efetch",
                   "luc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
            muc["sha256"] = hashlib.sha256(van_tom_tat(muc).encode("utf-8")).hexdigest()
            cu["ban"][f"PMID {pm}"] = muc
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    kq["da_ghi"] = True
    return kq


# ── in ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def in_kq(kq: Dict[str, Any], chi_tiet: bool = True) -> str:
    nhan = {DAT: "🟢 KHỚP NGUỒN", KHONG_DAT: "🔴 LỆCH NGUỒN", CHUA_DO_KET: "⚪ CHƯA ĐO ĐỦ"}[kq["ket"]]
    dong = [f"{nhan} — bảng G0 {kq['study']} ({kq['bang']}): {kq.get('so_hang', 0)} nguồn · "
            f"{kq.get('so_ban_ghi', 0)} có bản ghi · {kq.get('so_lech', 0)} lệch · {kq.get('so_chua_do', 0)} chưa đo"]
    dong += [f"  ⚪ {x}" for x in kq.get("loi") or []]
    for h in kq.get("hang") or []:
        if h["ket"] == LECH:
            dong += [f"  🔴 {x}" for x in h["lech"]]
    if chi_tiet:
        for h in kq.get("hang") or []:
            if h["ket"] == CHUA_DO:
                dong += [f"  ⚪ {x}" for x in h["chua_do"]]
    return "\n".join(dong)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="lenh", required=True)
    for ten in ("kiem", "khung", "lay-tom-tat"):
        s = sub.add_parser(ten)
        s.add_argument("--study", required=True)
        s.add_argument("--exports", default=str(REPO / "exports"), help="thư mục exports (mặc định của repo)")
        s.add_argument("--so", help="đường dẫn sổ bản ghi nguồn (mặc định exports/<mã>/nguon_g0/…)")
        if ten == "kiem":
            s.add_argument("--ban-luu", help="đối chiếu bảng của bản lưu bất biến qms/luu_tru/G0/vN")
            s.add_argument("--tep", help="đối chiếu một tệp bảng G0 bất kỳ")
            s.add_argument("--json", action="store_true")
            s.add_argument("--gon", action="store_true", help="chỉ in mục lệch")
        if ten == "lay-tom-tat":
            s.add_argument("--ghi", action="store_true", help="gọi PubMed và ghi bản lưu tóm tắt (mặc định chạy thử)")
    a = p.parse_args(argv)
    out_dir = Path(a.exports) / a.study
    if a.lenh == "kiem":
        kq = doi_chieu(a.study, out_dir, ban_luu=a.ban_luu, tep=Path(a.tep) if a.tep else None,
                       so=Path(a.so) if a.so else None)
        print(json.dumps(kq, ensure_ascii=False, indent=1) if a.json else in_kq(kq, not a.gon))
        return MA_THOAT[kq["ket"]]
    if a.lenh == "khung":
        print(json.dumps(khung(a.study, out_dir), ensure_ascii=False, indent=1))
        return 0
    kq = lay_tom_tat(a.study, out_dir, ghi=a.ghi)
    print(json.dumps(kq, ensure_ascii=False, indent=1))
    return 2 if kq["loi"] else 0


if __name__ == "__main__":
    sys.exit(main())
