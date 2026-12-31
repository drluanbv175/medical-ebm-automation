#!/usr/bin/env python3
"""Thể lệ của tạp chí đích, áp lên BẢN GỬI ĐI của bài.

Vì sao (25/12/2026): `kiem_ban_thao_tap_chi.py` đo được thể lệ từ 19/11/2026 nhưng không khâu nào LÀM bài theo thể lệ,
và nó đọc bản làm việc chứ không đọc bản gửi đi. Đo 59 bản gửi đi giả lập theo thể lệ Tạp chí Y Dược Thực hành 175: tóm
tắt 267–804 từ (thể lệ 250) ở 59/59 bài, 9–16 nhãn thay cho bốn phần, trích dẫn gộp «[2–4]» ở 59/59, tên bài trên 30 từ
ở 28/59, không bài nào có tên bài và tóm tắt tiếng Anh.

Cách làm:
  • Tóm tắt: máy chỉ BỎ mảnh theo thứ tự ưu tiên và xếp lại dưới bốn phần, KHÔNG viết lại câu nào. Mảnh nào bỏ đi làm
    mất một mục chuẩn báo cáo (K18) của phần Tóm tắt thì giữ. Còn dài thì nói còn dài.
  • Phần cần người viết (tên bài gọn, tóm tắt tự viết, tên bài và tóm tắt tiếng Anh, từ khoá tiếng Việt) lấy ở
    `study_meta.json → gate_params.G7.ban_nop`; thiếu thì bản gửi đi mang ô «[CẦN — …]» nêu đúng khoá phải điền.
  • Trích dẫn, đề mục, danh mục tài liệu, học hàm học vị: đổi cách trình bày, không đổi nội dung.
  • Chữ viết tắt: giải nghĩa ở lần nhắc đầu và dưới bảng, với mọi tạp chí (`viet_tat_ban_nop.py`).
Tạp chí chưa đọc thể lệ: chỉ rút gọn Tóm tắt về mức chung, giữ nhãn cũ, và giải nghĩa chữ viết tắt.

Dùng:
  python3 tools/the_le_tap_chi.py --study <mã>          # tạp chí đích, tóm tắt sau khi rút, chỗ còn thiếu
  python3 tools/the_le_tap_chi.py --study <mã> --mau    # khuôn `ban_nop` để điền vào study_meta.json
Mã thoát: 0 bản gửi đi đúng thể lệ đo được · 1 còn chỗ phải sửa · 2 không đo được. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
BASE = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import bang_hinh_ban_nop as BH  # noqa: E402
import cap_trich_dan as CTD  # noqa: E402
import md2docx_vn as M2D  # noqa: E402
import quet_dien_sai_kieu as QDS  # noqa: E402
import quyet_dinh_da_chot as QD  # noqa: E402
import viet_tat_ban_nop as VT  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

#: Giới hạn và cách trình bày theo khoá hồ sơ định dạng của `md2docx_vn` (một nguồn tên tạp chí cho định dạng lẫn thể
#: lệ). `loai_bai` ghi đè cho loại bài mà thể lệ quy định riêng. Chỉ khai tạp chí đã ĐỌC thể lệ.
GIOI_HAN: Dict[str, Dict[str, Any]] = {
    "tap_chi_y_duoc_thuc_hanh_175": {
        "nguon": "Thể lệ viết bài, Tạp chí Y Dược Thực hành 175 — jpmp175.vn/yduocthuchanh175/guideline-for-"
                 "contributors, đọc 19/11/2026 (bài nghiên cứu gốc)",
        "so_tu": 5000, "so_trang": 10, "tltk": 20, "bang": 5, "hinh": 5, "tom_tat": 250, "tu_khoa": 6,
        "tieu_de": 30, "phan_cach_tu_khoa": ",",
        "khong_trich_dan_o": ("KẾT QUẢ", "KẾT LUẬN", "KHUYẾN NGHỊ", "KIẾN NGHỊ"),
        "tac_gia": 10, "bon_phan": True, "song_ngu": True, "tieu_de_hoa": True, "trich_tung_so": True,
        "bo_sung_rieng": True, "bo_hoc_vi": True, "danh_muc_nam_truoc": True, "giai_nghia_viet_tat": True,
        "loai_bai": {
            "ca_lam_sang": {"so_tu": 3000, "tltk": 10, "hinh": 4, "tac_gia": 3},
            # «không cấu trúc, 250 từ»; ≤ 8 bảng và hình; chức danh, học vị ghi ở chú thích trang đầu
            # Kết quả của tổng quan phải dẫn các nghiên cứu được đưa vào nên không áp luật cấm trích dẫn ở phần đó
            "tong_quan": {"so_tu": 7500, "so_trang": 15, "tltk": 100, "bang": 8, "hinh": 8, "bon_phan": False,
                          "mot_doan": True, "khong_trich_dan_o": ("KẾT LUẬN", "KHUYẾN NGHỊ", "KIẾN NGHỊ")},
        },
    },
}
HAN_THE_LE = 90  # ngày; quá hạn thì người mở lại trang thể lệ trước khi nộp
#: trần Tóm tắt khi chưa đọc thể lệ của tạp chí đích — mức chung của hệ, không phải số của tạp chí nào
TOM_TAT_CHUNG = 350
TEN_LOAI = {"nghien_cuu_goc": "nghiên cứu gốc", "ca_lam_sang": "ca lâm sàng", "tong_quan": "tổng quan"}
KHOA_BAN_NOP = "gate_params.G7.ban_nop"
#: bốn phần của tóm tắt: (khoá, nhãn tiếng Việt, nhãn tiếng Anh)
BON_PHAN: Tuple[Tuple[str, str, str], ...] = (
    ("dat_van_de", "Đặt vấn đề", "Background"), ("phuong_phap", "Phương pháp", "Methods"),
    ("ket_qua", "Kết quả", "Results"), ("ket_luan", "Kết luận", "Conclusions"))
_CHU_VIET = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]")


# ───────────────────────────── đề tài và tạp chí ─────────────────────────────
def _g7(out_dir: Path) -> Dict[str, Any]:
    return QD._gp(QD._json(Path(out_dir) / "study_meta.json"), "G7")


def _cua_cong(out_dir: Path, cong: str) -> str:
    x = QD._gp(QD._json(Path(out_dir) / "study_meta.json"), cong).get("target_journal")
    return str(x).strip() if QD.co_noi_dung(x) else ""


def cac_tap_chi(out_dir: Path) -> Dict[str, str]:
    """{cổng: tạp chí đích đã khai ở study_meta.json}; khâu sau đứng trước (gửi lại tạp chí khác thì đổi ở G9)."""
    return {g: x for g in ("G9", "G7", "G8") for x in [_cua_cong(out_dir, g)] if x}


def tap_chi_dich(out_dir: Path) -> str:
    return next(iter(cac_tap_chi(out_dir).values()), "")


def khoa_tap_chi(ten: Any) -> str:
    """Khoá để so hai tên tạp chí: hồ sơ định dạng khi nhận ra, không thì tên viết thường, gọn khoảng trắng."""
    return (M2D.resolve_journal_profile(str(ten or "")) or {}).get("key") or " ".join(str(ten or "").casefold().split())


def ghim_tap_chi(out_dir: Path, cong: str, khai: str) -> str:
    """Tạp chí đích cho lượt chạy của `cong`. Khai ở dòng lệnh thì ghi vào study_meta.json, kể cả khi đã ghim tên khác
    (như G9 từ 05/10/2026): bản gửi đi đọc tên ở đó, chỉ đổi cho riêng lượt chạy thì bài và tệp Word theo hai tạp chí.
    Không khai thì dùng tên đã ghim."""
    import gate_contract as GC  # noqa: PLC0415

    cu = _cua_cong(out_dir, cong)
    khai = str(khai or "").strip()
    if not khai or khai == cu:
        if cu:
            print(f"  → Tạp chí đích đã khai ở study_meta.json: {cu}")
        return cu
    meta = GC.ensure_study_meta(out_dir)
    meta["gate_params"].setdefault(cong, {})["target_journal"] = khai
    (Path(out_dir) / "study_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8", newline="\n")
    print(f"  → Ghi tạp chí đích của {cong} vào study_meta.json: {khai}" + (f" (thay «{cu}»)" if cu else ""))
    return khai


def loai_bai(thiet_ke: str, bien_the: str = "") -> str:
    """Loại bài theo cách chia của tạp chí: báo cáo ca, tổng quan, còn lại là nghiên cứu gốc."""
    if "case_report" in (thiet_ke, bien_the):
        return "ca_lam_sang"
    return "tong_quan" if str(thiet_ke).startswith("sr_ma") else "nghien_cuu_goc"


def gioi_han(tap_chi: str, loai: str = "nghien_cuu_goc") -> Optional[Dict[str, Any]]:
    """Thể lệ của tạp chí cho một loại bài; None khi tạp chí chưa đọc thể lệ."""
    goc = GIOI_HAN.get((M2D.resolve_journal_profile(tap_chi) or {}).get("key", ""))
    if goc is None:
        return None
    return {**{k: v for k, v in goc.items() if k != "loai_bai"}, **goc.get("loai_bai", {}).get(loai, {}), "loai": loai}


def ngay_doc(tap_chi: str) -> Optional[dt.date]:
    """Ngày hệ đọc thể lệ của tạp chí, chép trong `nguon`."""
    m = re.search(r"đọc (\d\d?)/(\d\d?)/(\d{4})", str((gioi_han(tap_chi) or {}).get("nguon")))
    return dt.date(int(m[3]), int(m[2]), int(m[1])) if m else None


def qua_han(tap_chi: str, nay: Optional[dt.date] = None) -> bool:
    """Thể lệ đọc đã quá lâu, hoặc không rõ ngày đọc: số đo vẫn dùng để sửa bài, nhưng chưa được coi là đạt."""
    luc = ngay_doc(tap_chi)
    return luc is None or not 0 <= ((nay or dt.date.today()) - luc).days <= HAN_THE_LE


def cua_de_tai(out_dir: Path, tap_chi: str = "") -> Optional[Dict[str, Any]]:
    """Thể lệ áp cho bài của đề tài: tạp chí đích đã khai, loại bài theo thiết kế."""
    tap_chi = tap_chi or tap_chi_dich(out_dir)
    if gioi_han(tap_chi) is None:
        return None
    return gioi_han(tap_chi, str(ban_nop(out_dir).get("loai_bai") or "") or loai_bai(*_thiet_ke(out_dir)))


def _thiet_ke(out_dir: Path) -> Tuple[str, str]:
    import gate_contract as GC  # noqa: PLC0415
    import run_g7_auto as G7  # noqa: PLC0415

    return GC.resolve_design_code(Path(out_dir), default="")[0] or "", G7.bien_the_g7(Path(out_dir))


def ban_nop(out_dir: Path) -> Dict[str, Any]:
    """Phần người viết điền cho bản gửi đi: ten_bai, tom_tat, tu_khoa, ten_bai_en, tom_tat_en, tu_khoa_en; `viet_tat`
    {chữ viết tắt: nghĩa} cho chữ chuyên ngành; `loai_bai` (nghien_cuu_goc · ca_lam_sang · tong_quan) khi tác giả gửi
    theo loại khác với thiết kế."""
    bn = _g7(out_dir).get("ban_nop")
    return {k: v for k, v in bn.items() if QD.co_noi_dung(v)} if isinstance(bn, Mapping) else {}


# ───────────────────────────── đếm ─────────────────────────────
def dem_tu(text: str) -> int:
    """Đếm từ gần với Word: bỏ ký hiệu Markdown và dòng kẻ bảng, mỗi cụm cách nhau bằng khoảng trắng là một từ."""
    dong = [d for d in text.splitlines() if not re.match(r"^\s*\|?\s*:?-{3,}", d)]
    sach = re.sub(r"[#*|`>]", " ", "\n".join(dong))
    return len([w for w in sach.split() if re.search(r"\w", w)])


def _dem_chat(text: str) -> int:
    """Như Word: dấu đứng riêng («≥», «–») cũng là một từ. Dùng khi rút gọn để Word không đếm ra nhiều hơn giới hạn."""
    return len(re.sub(r"\*\*|^#+ ", "", text, flags=re.M).split())


# ───────────────────────────── tách Tóm tắt thành mảnh ─────────────────────────────
@dataclass(frozen=True)
class Manh:
    """Một mảnh của Tóm tắt: bỏ được mà câu còn lại vẫn đọc được."""

    phan: str       # khoá trong BON_PHAN
    nhan: str       # nhãn của đoạn gốc
    cau: int        # số thứ tự câu trong đoạn gốc
    chu: str
    noi: str = ""   # dấu nối với mảnh đứng trước trong cùng câu
    bo: str = ""    # loại mảnh trong THU_TU_BO; "" = không bỏ


#: Loại mảnh bỏ được, theo thứ tự bỏ: phần lặp và chi tiết trước. Câu kết quả chính, tác hại và mục tiêu không bao giờ
#: bỏ — tóm tắt còn dài thì người viết sửa.
THU_TU_BO = (
    "ket_cuc_phu",
    "lap",            # điều đã nói hoặc đã đủ ở thân bài: ngày trích số liệu, đường dẫn và ngày của số đăng ký
    "tieu_chi_loai",
    "tieu_chi_nhan",  # tiêu chí nhận ngoài tiêu chí nêu bệnh và tiêu chí tuổi
    "chu_dan",        # chữ dẫn «tiêu chí nhận:», «Thiết kế:»
    "cach_do",
    "chi_tiet",       # phần sau dấu chấm phẩy của đoạn phương pháp
    "cau_sau",        # câu thứ hai trở đi của Đặt vấn đề, Kết luận, Hạn chế
    "thoi_diem",
    "tuoi",
    "doan_phu",       # cả đoạn phương pháp hoặc kết quả phụ mà mục chuẩn báo cáo không đòi
    "ngay_thu_thap",
    "boi_canh",       # câu bối cảnh của Đặt vấn đề; mục tiêu luôn giữ
    "ket_qua_sau",    # câu thứ hai trở đi của Kết quả, trừ ước lượng chính đứng sau câu tỷ lệ hoặc câu từng nhóm
)


_KHOI_TOM_TAT = re.compile(r"^## TÓM TẮT[^\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
_NHAN_DONG = re.compile(r"^\*\*([^*]+?):?\*\*:?\s*(.*)$")
_CAU_DEM_LUOT_TIM = re.compile(r"^Lượt tìm tài liệu của nghiên cứu này ghi nhận .*?\. Tuy nhiên, (.+)$", re.S)
_CAU_CHUAN_BC = re.compile(r"\s*Báo cáo theo chuẩn [^\n]*$")
_CHUAN_TRONG_CAU = re.compile(r", báo cáo theo [^;.]*")
_TIEU_CHI_TUOI = re.compile(r"(?:người )?(?:(?:từ )?(?:đủ )?\d+ tuổi|tuổi\b|\D{0,12}≥ \d+ tuổi)", re.I)
#: tiêu chí mở bằng danh từ chỉ người là câu định nghĩa quần thể («Người mắc hen từ đủ 18 tuổi khám tại …»)
_TIEU_CHI_NGUOI = re.compile(r"(?:người|bệnh nhân|trẻ|phụ nữ|sản phụ|thai phụ|nam giới|nữ giới|hộ gia đình)\b", re.I)
_NGOAC_ANH = re.compile(r" \([A-Za-z][A-Za-z /–-]*\)")
_DUOI_DANG_KY = re.compile(r",\s*https?://\S+|\s*\(đăng ký ngày [^)]*\)")
#: chữ dẫn đứng trước nội dung của một mảnh: phần sau nó nằm giữa câu nên hạ chữ đầu
_SAU_DAN = re.compile(r"^((?:Kết cục chính|Kết cục phụ|thời điểm|tiêu chí nhận|tiêu chí loại|Hiện tượng/câu hỏi nghiên "
                      r"cứu trọng tâm):|đo bằng) (?=\S)")
_CO_KTC = re.compile(r"\b(?:KTC|CI)\b|khoảng tin cậy")
_TACH_CAU = re.compile(r"(?<=[.!?])\s+(?=[^\W\d_a-z])")
#: nhãn của đoạn gốc → phần của tóm tắt bốn phần; nhãn lạ đứng trước «Kết quả» là phương pháp, đứng sau là kết quả
_PHAN_CUA_NHAN = {
    "Đặt vấn đề": "dat_van_de", "Mục tiêu": "dat_van_de", "Điều ca này bổ sung": "dat_van_de",
    "Nguồn dữ liệu": "phuong_phap", "Nguy cơ sai lệch": "phuong_phap", "Xây dựng mô hình": "phuong_phap",
    "Cách phân bổ": "phuong_phap", "Thiết kế bắt chéo": "phuong_phap", "Thiết kế bậc thang": "phuong_phap",
    "Chiến lược triển khai": "phuong_phap", "Cụm": "phuong_phap",
    # 26/12/2026: các dòng này nay đứng trước «Kết quả» trong Tóm tắt của bộ sinh, nhưng là số của phần kết quả
    "Nghiên cứu được đưa vào": "ket_qua", "Số người được phân bổ và được phân tích": "ket_qua",
    "Số người được phân tích": "ket_qua",
    "Kết luận": "ket_luan", "Hạn chế": "ket_luan", "Đăng ký": "ket_luan", "Tài trợ": "ket_luan"}
#: nhãn nêu lại ở đầu câu trong tóm tắt bốn phần (nhãn khác: câu tự đủ nghĩa)
_DAN = {"Mục tiêu": "Mục tiêu: ", "Đối tượng": "Đối tượng: ", "Can thiệp": "Can thiệp: ", "Phơi nhiễm": "Phơi nhiễm: ",
        "Can thiệp/phơi nhiễm": "Can thiệp/phơi nhiễm: ", "Xét nghiệm đánh giá": "Xét nghiệm đánh giá: ",
        "Yếu tố dự báo": "Yếu tố dự báo: ", "Nguồn dữ liệu": "Nguồn dữ liệu: ", "Nguồn thông tin": "Nguồn thông tin: ",
        "Phương pháp tổng hợp": "Phương pháp tổng hợp: ", "Nguy cơ sai lệch": "Nguy cơ sai lệch: ",
        "Cách phân bổ": "Cách phân bổ: ", "Chiến lược triển khai": "Chiến lược triển khai: ", "Hạn chế": "Hạn chế: ",
        "Đăng ký": "Đăng ký: ", "Đánh giá kinh tế": "Đánh giá kinh tế: ", "Cấu phần định tính": "Cấu phần định tính: "}
#: thứ tự của nhãn trong một phần; nhãn không nêu giữ thứ tự gốc, đứng giữa hai nhóm
_NHAN_CAN_THIEP = ("Can thiệp", "Phơi nhiễm", "Can thiệp/phơi nhiễm", "Xét nghiệm đánh giá")
#: nhãn mà mảnh đầu luôn giữ; nhãn khác chỉ giữ khi mục K18 của Tóm tắt đòi
_NHAN_CHINH = (*_NHAN_CAN_THIEP, "Kết quả", "Kết luận", "Hạn chế", "Điều ca này bổ sung")
_THIET_KE_RIENG = ("Thiết kế bắt chéo", "Thiết kế bậc thang")
_DAU_PHAN = (*_THIET_KE_RIENG, "Nghiên cứu được đưa vào", "Số người được phân bổ và được phân tích",
             "Số người được phân tích")
_CUOI_PHAN = ("Hạn chế", "Đăng ký", "Tài trợ")


def _tach_ngoai(chu: str, dau: str) -> List[str]:
    """Tách theo `dau` ở ngoài ngoặc đơn, ngoặc vuông và «…»."""
    ra, sau, cap = [""], 0, {"(": 1, "[": 1, "«": 1, ")": -1, "]": -1, "»": -1}
    for i, c in enumerate(chu):
        sau = max(0, sau + cap.get(c, 0))
        if not sau and chu.startswith(dau, i) and not (i and chu.startswith(dau, i - 1)):
            ra.append("")
        ra[-1] += c
    return [ra[0]] + [x[len(dau):] for x in ra[1:]]


def _cac_cau(chu: str) -> List[str]:
    ra: List[str] = []
    for c in _TACH_CAU.split(chu.strip()):
        if ra and (ra[-1].count("(") > ra[-1].count(")") or ra[-1].count("«") > ra[-1].count("»")):
            ra[-1] += " " + c
        elif c:
            ra.append(c)
    return ra


def _ha_sau_dan(chu: str) -> str:
    """«Kết cục chính: Tỷ lệ …» ⇒ «Kết cục chính: tỷ lệ …»; danh sách sau dấu chấm phẩy cũng vậy."""
    m = _SAU_DAN.match(chu)
    return m[0] + "; ".join(map(QD.ha_chu_dau, _tach_ngoai(chu[m.end():], "; "))) if m else chu


def _tu(chu: str) -> set:
    return {x for x in re.findall(r"[^\W\d_]{2,}", chu.casefold())}


def _gan(chu: str, moc: str) -> float:
    """Tỷ lệ cụm hai chữ của `chu` có trong `moc` (tên bài, mục tiêu)."""
    a, b = (re.findall(r"\w+", x.casefold()) for x in (chu, moc))
    cap = set(zip(a, a[1:]))
    return len(cap & set(zip(b, b[1:]))) / len(cap) if cap else 0.0


def _tach_ngoac_cuoi(chu: str) -> Tuple[str, str]:
    """(thân, cụm trong ngoặc dài đứng cuối) — «24 cụm vào 4 trình tự (6 cụm ở giai đoạn 1, …)» bỏ được cụm sau."""
    if not chu.endswith(")"):
        return chu, ""
    sau = 0
    for i in range(len(chu) - 1, -1, -1):
        sau += {")": 1, "(": -1}.get(chu[i], 0)
        if not sau:
            return (chu[:i].rstrip(), chu[i:]) if i and len(chu) - i > 40 else (chu, "")
    return chu, ""


def _manh_doi_tuong(phan: str, chu: str, ket_qua: str, ten_bai: str, da_neu: str) -> List[Manh]:
    """«218 người được phân bổ ngẫu nhiên, 218 người được phân tích; tiêu chí nhận: A; B; C; tiêu chí loại: D; E.»

    Giữ tiêu chí nhận gần tên bài nhất mà đoạn khác chưa nêu (`da_neu`: can thiệp, kết cục), tức bệnh của quần thể
    nghiên cứu, và tiêu chí đầu tiên khi nó định nghĩa quần thể (27/12/2026: dòng Đối tượng chỉ còn «đã uống đủ thuốc»,
    không nói ai); số người chỉ bỏ khi phần Kết quả đã nêu lại đúng số đó."""
    m = re.match(r"^(?:(?P<so>.*?); )?tiêu chí nhận: (?P<nhan>.*?)(?:; tiêu chí loại: (?P<loai>.*?))?\.?$", chu, re.S)
    if not m:
        return []
    ra: List[Manh] = []
    for x in filter(None, _tach_ngoai(m["so"] or "", ", ")):
        n = re.match(r"([\d.]+) [^\d,;]*?được (phân tích|phân bổ ngẫu nhiên)$", x)
        lap = n and re.search(rf"(?<![\d.,]){re.escape(n[1])}(?![\d.,]*\d)"
                              + ("" if n[2] == "phân tích" else r"[^.;]{0,40}phân bổ ngẫu nhiên"), ket_qua)
        ra.append(Manh(phan, "Đối tượng", 0, x, ", " if ra else "", "lap" if lap else ""))
    nhan = _tach_ngoai(m["nhan"], "; ")
    tuoi = [bool(_TIEU_CHI_TUOI.match(x)) for x in nhan]
    chinh = max(range(len(nhan)), key=lambda i: (not tuoi[i], _gan(nhan[i], da_neu) < 0.6, _gan(nhan[i], ten_bai), -i))
    giu = {chinh, 0 if _TIEU_CHI_NGUOI.match(nhan[0]) and not tuoi[0] else chinh}
    ra.append(Manh(phan, "Đối tượng", 0, "tiêu chí nhận:", "; " if ra else "", "chu_dan"))
    for i, x in enumerate(nhan):
        ra.append(Manh(phan, "Đối tượng", 0, QD.ha_chu_dau(x), "; ",
                       "" if i in giu else "tuoi" if tuoi[i] else "tieu_chi_nhan"))
    if m["loai"]:
        ra.append(Manh(phan, "Đối tượng", 0, _ha_sau_dan(f"tiêu chí loại: {m['loai']}"), "; ", "tieu_chi_loai"))
    return ra


def _manh_ket_cuc(phan: str, chu: str) -> List[Manh]:
    """«Kết cục chính: X; đo bằng Y; thời điểm: Z.» — tên kết cục giữ, cách đo và thời điểm bỏ được."""
    ra: List[Manh] = []
    for x in _tach_ngoai(chu.rstrip(" .;"), "; "):
        bo = "cach_do" if x.startswith("đo bằng ") else "thoi_diem" if x.startswith("thời điểm: ") else ""
        ra.append(Manh(phan, "Kết cục", 0, _ha_sau_dan(x), "; " if ra else "", bo))
    return ra


def _manh_noi_chon(phan: str, chu: str, tong_quan: bool) -> List[Manh]:
    """«Phòng khám …; thu thập số liệu từ ngày A đến ngày B, tuyển người tham gia đến ngày C.»"""
    ra: List[Manh] = []
    chu = re.sub(r"từ ngày (\d\d?/\d\d?/\d{4}) đến ngày (?=\d)", r"từ \1 đến ", chu.rstrip(" ."))
    for j, x in enumerate(_tach_ngoai(chu, "; ")):
        for k, y in enumerate(_tach_ngoai(x, ", tuyển ")):
            # ngày trích số liệu là việc của người làm, không phải thời gian nghiên cứu
            bo = "lap" if k or tong_quan or (j and x.startswith("trích số liệu")) else "ngay_thu_thap" if j else ""
            ra.append(Manh(phan, "Địa điểm và thời gian", 0, f"tuyển {y}" if k else y,
                           ", " if k else "; " if j else "", bo))
    return ra


def _manh_dinh_tinh(phan: str, nhan: str, chu: str, ket_luan: str) -> List[Manh]:
    """«Thiết kế hỗn hợp …, báo cáo theo GRAMMS và COREQ; 17 người được phỏng vấn; người đạt … nêu …; người không đạt …»
    — tên thiết kế, số người và kết quả mà câu kết luận dựa vào luôn giữ, kết quả khác bỏ sau cùng. Tên chuẩn báo cáo để
    ở phần Phương pháp."""
    ds = _tach_ngoai(_CHUAN_TRONG_CAU.sub("", chu).rstrip(" ."), "; ")
    kq = [x for x in ds if not re.match(r"Thiết kế hỗn hợp\b|\S+ người được phỏng vấn$", x)]
    chinh = max(kq, key=lambda x: _gan(x, ket_luan), default="")
    return [Manh(phan, nhan, 0, x, "; " if i else "", "ket_qua_sau" if x in kq and x != chinh else "")
            for i, x in enumerate(ds)]


def _manh_chung(phan: str, nhan: str, chu: str, muc_tieu: str) -> List[Manh]:
    """Đoạn khác: câu đầu giữ, các mảnh sau dấu chấm phẩy và các câu sau bỏ được. Nguồn thông tin của tổng quan là một
    khối: bớt tên cơ sở dữ liệu là nói sai phạm vi tìm. Câu chỉ nhắc lại mục tiêu bỏ được sớm."""
    if nhan in ("Nguồn thông tin", "Mục tiêu", "Tài trợ"):
        return [Manh(phan, nhan, 0, chu.rstrip(" ."))]
    if nhan == "Đăng ký":
        phu = _DUOI_DANG_KY.findall(chu.rstrip(" ."))
        return [Manh(phan, nhan, 0, _DUOI_DANG_KY.sub("", chu.rstrip(" .")), "",
                     "lap" if chu.startswith("Không đăng ký") else ""),
                *(Manh(phan, nhan, 0, x.lstrip(", "), ", " if x[0] == "," else " ", "lap") for x in phu)]
    ra: List[Manh] = []
    cac_cau = _cac_cau(chu)
    # câu đầu là tỷ lệ của kết cục chính (đề tài vừa mô tả vừa phân tích) hoặc kết quả của từng nhóm (chưa có khoảng tin
    # cậy) thì ước lượng của mô hình chính đứng câu thứ hai: cả hai là kết quả chính (27/12/2026: rút xuống 350 từ thì
    # câu của mô hình chính bị bỏ, Tóm tắt chỉ còn tỷ lệ)
    nen = bool(cac_cau) and (cac_cau[0].startswith("Tỷ lệ ") or not _CO_KTC.search(cac_cau[0]))
    chinh = 2 if nen and len(cac_cau) > 1 and _CO_KTC.search(cac_cau[1]) else 1
    for i, cau in enumerate(cac_cau):
        for j, x in enumerate(_tach_ngoai(cau.rstrip(". "), "; ")):
            dau = not i and not j
            if nhan == "Đặt vấn đề" and dau:
                bo = "boi_canh"
            elif nhan == "Tác hại" or (dau and nhan in _NHAN_CHINH) or re.match(r"yếu tố [A-Z]\b", x, re.I):
                bo = ""  # tác hại không bỏ; thử nghiệm giai thừa phải nêu đủ các yếu tố
            elif nhan == "Kết quả":
                bo = "ket_qua_sau" if i >= chinh else ""
            elif dau or nhan in _NHAN_CAN_THIEP:
                bo = "doan_phu"
            else:
                bo = "chi_tiet" if phan == "phuong_phap" else "cau_sau"
            if phan == "phuong_phap" and dau and _gan(re.sub(r"^[^:]*: ", "", x), muc_tieu) >= 0.8:
                bo = "lap"
            than, ngoac = _tach_ngoac_cuoi(_ha_sau_dan(x))
            ra.append(Manh(phan, nhan, i, than, "; " if j else "", bo))
            if ngoac:
                ra.append(Manh(phan, nhan, i, ngoac, " ", bo if nhan in ("Kết quả", "Tác hại") else "chi_tiet"))
    return ra


def _doan_nhan(tom_tat: str) -> List[Tuple[str, str]]:
    """[(nhãn, chữ)] của các đoạn «**Nhãn:** …»; dòng không nhãn nối vào đoạn trước, trừ «Kết cục phụ: …»."""
    ra: List[Tuple[str, str]] = []
    for d in (x.strip() for x in tom_tat.split("\n")):
        m = _NHAN_DONG.match(d)
        if m:  # «Phơi nhiễm: BMI …» dưới nhãn «Phơi nhiễm»: chữ dẫn lặp lại nhãn thì bỏ
            ra.append((m[1].strip(), re.sub(rf"(?i)^{re.escape(m[1].strip())}: ", "", m[2].strip())))
        elif d.startswith("Kết cục phụ"):
            ra.append(("Kết cục phụ", d))
        elif d and d != "---" and ra:
            ra[-1] = (ra[-1][0], f"{ra[-1][1]} {d}".strip())
    return [(n, c) for n, c in ra if c and not n.casefold().startswith("từ kho")]


def tach_manh(tom_tat: str, ten_bai: str = "", loai: str = "") -> List[Manh]:
    """Tóm tắt của bộ sinh → các mảnh theo thứ tự gốc. Bỏ sẵn: câu đếm lượt tìm tài liệu, câu nêu chuẩn báo cáo, tên
    thiết kế bằng tiếng Anh trong ngoặc. Báo cáo ca: phần phương pháp bỏ trước, vì tóm tắt của một ca là triệu chứng,
    chẩn đoán, điều trị và kết cục (CARE 3a–3c)."""
    doan = _doan_nhan(tom_tat)
    ten_doan = [n for n, _c in doan]
    het_pp = ten_doan.index("Kết quả") if "Kết quả" in ten_doan else len(doan)
    phan_cua = [_PHAN_CUA_NHAN.get(n) or ("phuong_phap" if i < het_pp or n.startswith("Hệ thống y tế") else "ket_qua")
                for i, n in enumerate(ten_doan)]
    ket_qua = " ".join(c for (_n, c), p in zip(doan, phan_cua) if p == "ket_qua")
    muc_tieu = " ".join(c for n, c in doan if n == "Mục tiêu")
    da_neu = " ".join(c for n, c in doan if n == "Kết cục" or n in _NHAN_CAN_THIEP)
    co_thiet_ke_rieng = any(n in _THIET_KE_RIENG for n in ten_doan)
    ra: List[Manh] = []
    for (nhan, chu), phan in zip(doan, phan_cua):
        if nhan == "Đối tượng":
            rieng = _manh_doi_tuong(phan, chu, ket_qua, ten_bai, da_neu)
        elif nhan == "Kết cục":
            rieng = _manh_ket_cuc(phan, chu)
        elif nhan == "Địa điểm và thời gian":
            rieng = _manh_noi_chon(phan, chu, loai == "tong_quan")
        elif nhan == "Kết cục phụ":
            rieng = [Manh(phan, nhan, 0, _ha_sau_dan(chu.rstrip(" .;")), "", "ket_cuc_phu")]
        elif nhan == "Cấu phần định tính":
            rieng = _manh_dinh_tinh(phan, nhan, chu, " ".join(c for n, c in doan if n == "Kết luận"))
        elif nhan == "Thiết kế":
            chu = _NGOAC_ANH.sub("", _CAU_CHUAN_BC.sub("", chu)).rstrip(" .")
            rieng = [Manh(phan, nhan, 0, "Thiết kế:", "", "lap" if co_thiet_ke_rieng else "chu_dan"),
                     Manh(phan, nhan, 0, QD.ha_chu_dau(chu), " ", "lap" if co_thiet_ke_rieng else "")]
        else:
            m = _CAU_DEM_LUOT_TIM.match(chu) if nhan == "Đặt vấn đề" else None
            chu = m[1][:1].upper() + m[1][1:] if m else chu
            rieng = []
        ra += rieng or _manh_chung(phan, nhan, chu, muc_tieu)
    if "Cấu phần định tính" in ten_doan:
        # bài hỗn hợp: câu kết luận trả lời cấu phần định tính không bỏ (26/12/2026, bản gửi đi mất câu này ở Tóm tắt)
        i = next((i for i, m in enumerate(ra) if m.nhan == "Kết luận" and QDS.NHAC_DINH_TINH.search(m.chu)), None)
        ra = [replace(m, bo="") if j == i else m for j, m in enumerate(ra)]
    return [replace(m, bo="lap") if loai == "ca_lam_sang" and m.phan == "phuong_phap" else m for m in ra]


# ───────────────────────────── ghép lại và rút gọn ─────────────────────────────
def _cau_cua(ds: Sequence[Manh], dan: bool) -> str:
    """Một câu từ các mảnh còn lại của nó."""
    if ds[0].chu == "tiêu chí nhận:" and len(ds) > 1:  # đứng ngay sau nhãn «Đối tượng» thì chữ dẫn này thừa
        ds = ds[1:]
    chu = ""
    for m in ds if dan else [x for x in ds if x.chu != f"{x.nhan}:"]:
        noi = "" if not chu else " " if chu[-1] == ":" else m.noi
        chu += noi + (QD.ha_chu_dau(m.chu) if chu else m.chu)
    dau = _DAN.get(ds[0].nhan, "") if dan and not ds[0].cau else ""
    chu = dau + QD.ha_chu_dau(chu) if dau else chu[:1].upper() + chu[1:]
    return chu.rstrip(" .;") + "."


def ghep(ds: Sequence[Manh], kieu: str) -> str:
    """Chữ của tóm tắt. `kieu`: «bon_phan» · «mot_doan» (tóm tắt không cấu trúc) · «nhan_cu» (giữ nhãn của bộ sinh)."""
    khoi: Dict[Tuple[str, str], List[str]] = {}
    for (phan, nhan, cau) in dict.fromkeys((m.phan, m.nhan, m.cau) for m in ds):
        khoi.setdefault((phan, nhan), []).append(
            _cau_cua([m for m in ds if (m.phan, m.nhan, m.cau) == (phan, nhan, cau)], kieu != "nhan_cu"))
    if kieu == "nhan_cu":
        ra = [(f"**{n}:** " if n != "Kết cục phụ" else "") + " ".join(c) for (_p, n), c in khoi.items()]
        # «**Kết cục:** Kết cục chính: xuất huyết …» ⇒ «**Kết cục chính:** Xuất huyết …»; «eGFR …» giữ chữ thường
        ra = [re.sub(r"^\*\*Kết cục:\*\* Kết cục chính: (\w)(?=(\w?))",
                     lambda m: f"**Kết cục chính:** {m[1] if m[2].isupper() else m[1].upper()}", x) for x in ra]
        # mảnh «74 người được phân tích» đã bỏ vì câu Kết quả nói rồi thì nhãn không hứa số đó nữa (26/12/2026)
        ra = [x if x.count("được phân tích") > 1 else x.replace("**Số người được phân bổ và được phân tích:**",
                                                                "**Số người được phân bổ:**") for x in ra]
        return "\n\n".join(ra)  # mỗi nhãn một đoạn: xuống dòng mềm thì cả tóm tắt thành một đoạn «Mục tiêu»
    thu_tu = sorted(khoi, key=lambda k: -1 if k[1] in _DAU_PHAN else 1 if k[1] in _CUOI_PHAN else 0)
    phan_chu = [(ten, " ".join(c for k in thu_tu if k[0] == p for c in khoi[k])) for p, ten, _en in BON_PHAN]
    if kieu == "mot_doan":
        return " ".join(c if ten == "Đặt vấn đề" else f"{ten}: {c}" for ten, c in phan_chu if c)
    return "\n\n".join(f"**{ten}:** {c}" for ten, c in phan_chu if c)


def thieu_k18(sach: str, thiet_ke: str, bien_the: str) -> Callable[[str], FrozenSet[Any]]:
    """Hàm nhận chữ Tóm tắt, trả các yếu tố còn thiếu của những mục chuẩn báo cáo (K18) đọc ở phần Tóm tắt, khi phần
    ấy của `sach` thay bằng chữ đó."""
    import kiem_chuan_de_cuong_theo_muc as K  # noqa: PLC0415
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    m = _KHOI_TOM_TAT.search(sach)
    if not thiet_ke or not m:
        return lambda _tt: frozenset()
    tu_khoa = "\n".join(d for d in m[1].split("\n") if re.match(r"\*\*Từ kho[áa]", d))
    bt = TB.tach_ban_thao(sach)
    muc = [x for c, _ly in TB.chuan_ap_dung_ban_thao(thiet_ke, sach, bt, bien_the)
           for x in TB.danh_sach_muc_ban_thao(c, thiet_ke, bien_the) or [] if "tom_tat" in x.phan]

    @lru_cache(maxsize=256)
    def cham(tt: str) -> FrozenSet[Any]:
        b = TB.tach_ban_thao(f"{sach[:m.start(1)]}{tt}\n\n{tu_khoa}\n\n{sach[m.end(1):]}")
        return frozenset((x.chuan, x.ma, t) for x in muc
                         for t in K.cham_muc(x, b.md_sach, b.cac_phan, khoi_fn=b.khoi).thieu)

    return cham


def rut_gon(tom_tat: str, tran: int, kieu: str, thieu: Callable[[str], FrozenSet[Any]], ten_bai: str = "",
            loai: str = "", cuoi: Callable[[str], str] = str) -> Tuple[str, List[str]]:
    """(tóm tắt không quá `tran` từ khi được, các mảnh đã bỏ). Bỏ theo `THU_TU_BO`, cùng loại thì bỏ từ cuối lên; bỏ
    mảnh nào mà `thieu` (yếu tố chuẩn báo cáo còn thiếu) có thêm phần tử thì trả mảnh ấy lại. `cuoi`: bước làm thêm trên
    chữ đã ghép (giải nghĩa chữ viết tắt), tính vào số từ."""
    ds = tach_manh(tom_tat, ten_bai, loai)
    if not ds:
        return tom_tat, []
    # mục mất ngay lúc ghép (chữ bỏ sẵn) thì cổng G7 báo; không cộng vào đây thì mọi mảnh đều bị trả lại
    san, da_bo = thieu(tom_tat) | thieu(ghep(ds, kieu)), []
    for m in sorted((x for x in ds if x.bo), key=lambda x: (THU_TU_BO.index(x.bo), -ds.index(x))):
        if _dem_chat(cuoi(ghep(ds, kieu))) <= tran:
            break
        con = [x for x in ds if x is not m]
        if thieu(ghep(con, kieu)) <= san:
            ds, da_bo = con, [*da_bo, m.chu]
    return cuoi(ghep(ds, kieu)), da_bo


# ───────────────────────────── cách trình bày riêng của tạp chí ─────────────────────────────
_GIU_NGUYEN_CHU = re.compile(r"[a-z][A-Z]|[A-Z][a-z]+\d|[α-ω]")
_HOC_VI = re.compile(r"(?<!\w)(?:GS|PGS|TSKH|TS|ThS|BSNT|(?:BS|DS)?CK\s?(?:II|I|1|2)|BSCK|DSCK|BS|DS|CN|KTV|ĐD|Dr|Prof|"
                     r"MD|MSc|PhD)\b\.?[\s,]*")
#: tên chương của bộ sinh → tên chương trong thể lệ có đánh số Ả Rập
_CHUONG_SO = (("I. GIỚI THIỆU", "1. ĐẶT VẤN ĐỀ"), ("II. PHƯƠNG PHÁP", "2. ĐỐI TƯỢNG VÀ PHƯƠNG PHÁP NGHIÊN CỨU"),
              ("III. KẾT QUẢ", "3. KẾT QUẢ"), ("IV. BÀN LUẬN", "4. BÀN LUẬN"), ("V. KẾT LUẬN", "5. KẾT LUẬN"),
              ("TÓM TẮT CÓ CẤU TRÚC", "TÓM TẮT"))
_NAM_TAP = re.compile(r"[.?!] (?P<tc>[^.?!]+)\. (?P<nam>(?:19|20)\d{2})(?: [A-Z][a-z]{2}[^;:.]*)?"
                      r"(?:;(?P<tap>[^:(.]*)(?:\((?P<so>[^)]*)\))?(?::(?P<trang>.+?))?)?\.(?= doi:| PMID:|$)")


def chu_hoa(chu: str) -> str:
    """Tên bài in hoa, giữ ký hiệu mà đổi chữ là đổi nghĩa («eGFR», «HbA1c», «NT-proBNP», «β»)."""
    return re.sub(r"\S+", lambda m: m[0] if _GIU_NGUYEN_CHU.search(m[0]) else m[0].upper(), chu)


def tach_trich_dan(van: str) -> str:
    """«[2–4]», «[4, 5]» ⇒ «[2],[3],[4]», «[4],[5]»; khoảng giá trị «6,90 [6,50–7,10]» và danh mục giữ nguyên."""
    def dong(d: str) -> str:
        if re.match(r"^\[\d+\] ", d):
            return d
        ra, sau = [], 0
        for m in CTD.tim_dau_trich(CTD._DAU, d):
            ra += [d[sau:m.start()], ",".join(f"[{n}]" for n in CTD.mo_rong_dau(m[1]))]
            sau = m.end()
        return "".join([*ra, d[sau:]])

    return "\n".join(map(dong, van.split("\n")))


def bo_trich_dan_cam(sach: str, cam: Sequence[str]) -> str:
    """Thể lệ không đặt trích dẫn ở Kết quả, Kết luận: nguồn đã dẫn ở phần khác của bài chính thì bỏ số ở các phần đó.
    Nguồn chỉ dẫn ở đó giữ số, để phép đo báo người viết."""
    import ban_nop_g7 as B  # noqa: PLC0415 — nạp trễ, hai mô-đun gọi nhau

    chinh = phan_chinh(sach)
    khoi = re.split(r"(?m)^(?=## )", chinh)

    def ten(k: str) -> str:
        return re.sub(r"^## (?:[IVX\d]+\.\s*)?", "", k.split("\n", 1)[0]).strip().upper()

    khac = {n for k in khoi if not ten(k).startswith((*cam, "TÀI LIỆU THAM KHẢO"))
            for m in CTD.tim_dau_trich(CTD._DAU, k) for n in CTD.mo_rong_dau(m[1])}

    def bo(k: str) -> str:
        ra, sau = [], 0
        for m in CTD.tim_dau_trich(CTD._DAU, k):
            con = [n for n in CTD.mo_rong_dau(m[1]) if n not in khac]
            ra += [k[sau:m.start()] if con else k[sau:m.start()].rstrip(" "), "".join(f"[{n}]" for n in con)]
            sau = m.end()
        return "".join([*ra, k[sau:]])

    moi = "".join(bo(k) if ten(k).startswith(tuple(cam)) else k for k in khoi) + sach[len(chinh):]
    return B._gop_trich_dan(B._danh_so_lai(moi, ten_nam=False)[0]) if moi != sach else sach


def tai_lieu_nam_truoc(dong: str) -> str:
    """Dòng danh mục Vancouver ⇒ «[n] A, B, C et al. (năm). Tên bài. *Tạp chí*, tập(số), trang. doi:…». Trên ba tác giả
    ghi ba người đầu. Dòng không đọc được đủ phần (văn bản pháp quy, sách) giữ nguyên."""
    m = re.match(r"^(\[\d+\]) (.+?)\. (.+)$", dong)
    n = _NAM_TAP.search(m[3]) if m else None
    if not n:
        return dong
    ten = m[3][:n.start() + 1]
    nguoi = [x.strip() for x in m[2].split(";")[0].split(",") if x.strip()]
    them = nguoi[-1] == "et al" or len(nguoi) > 3
    nguoi = [x for x in nguoi if x != "et al"][:3]
    tg = ", ".join(nguoi) + ((" và cộng sự" if _CHU_VIET.search(ten) else " et al.") if them else "")
    tap = (n["tap"] or "").strip() + (f"({n['so']})" if n["so"] else "")
    # «784-792.e9; quiz e13-4» lấy khoảng trang của bài; «/j/ijb.2016…» là đường dẫn của bản ghi, không phải trang
    trang = "" if "/" in (n["trang"] or "") else (n["trang"] or "").split(";")[0].strip().replace("-", "–")
    noi = ", ".join(x for x in (f"*{n['tc'].strip()}*", tap, trang) if x)
    doi = re.search(r"\bdoi:\s*(10\.\S+?)\.?(?=\s|$)", dong, re.I)
    pmid = re.search(r"PMID:\s*\d+", dong)
    cuoi = f" doi:{doi[1]}." if doi else f" {pmid[0]}." if pmid else ""
    return f"{m[1]} {tg} ({n['nam']}). {ten} {noi}.{cuoi}"


_SO_MU = re.compile(r"[¹²³⁰⁴-⁹, ]+$")


def bo_hoc_vi(khoi: str) -> str:
    """Khối tác giả không học hàm, học vị, vai trò; tác giả liên hệ có dấu (*)."""
    khoi = "\n".join(_HOC_VI.sub("", d) if d.startswith("**Tác giả") or " · " in d or not i else d
                     for i, d in enumerate(khoi.strip("\n").split("\n")))
    lien_he = re.search(r"^\*\*Tác giả liên (?:lạc|hệ):\*\*\s*([^—\n]+?)\s*(?:—|$)", khoi, re.M)
    dong = khoi.split("\n")
    ten = [re.sub(r"\s*\([^()]*\)\s*$", "", x.strip()) for x in dong[0].rstrip().split(" · ")]
    if lien_he:  # tên ở khối tác giả mang số mũ của đơn vị công tác, tên ở dòng liên hệ thì không
        ten = [f"{x}(*)" if _SO_MU.sub("", x) == _SO_MU.sub("", lien_he[1]) else x for x in ten]
    return "\n".join([", ".join(ten) + "  ", *dong[1:]])


def loi_don_vi_tac_gia(sach: str) -> List[str]:
    """Từ hai đơn vị công tác trở lên: tên nào cũng mang số của đơn vị mình, số nào ở tên cũng có dòng đơn vị."""
    import ban_nop_g7 as BN  # noqa: PLC0415

    m = BN.KHOI_TAC_GIA.search(sach)
    dong = [d.strip() for d in m[2].split("\n") if d.strip()] if m else []
    so = [d[0] for d in dong if re.match(rf"[{BN.SO_DON_VI}]", d)]
    if len(so) < 2:
        return []
    ten = [x.strip() for x in re.split(r" · |, ", dong[0]) if x.strip()]
    thieu = [_SO_MU.sub("", x) for x in ten if not re.search(rf"[{BN.SO_DON_VI}]", x)]
    la = sorted({s for x in ten for s in re.findall(rf"[{BN.SO_DON_VI}]", x)} - set(so))
    return ([f"tác giả chưa mang số của đơn vị công tác: {', '.join(thieu)}"] if thieu else []) + (
        [f"số {', '.join(la)} ở tên tác giả không có dòng đơn vị"] if la else [])


def tac_gia_lien_he(sach: str) -> str:
    """«Tác giả liên hệ» ở mọi chỗ trong bài, như thể lệ viết; dòng đóng góp tác giả không ghi học vị."""
    sach = re.sub(r"\b([Tt])ác giả liên lạc\b", r"\1ác giả liên hệ", sach)
    return re.sub(r"(?m)^(\*\*Đóng góp tác giả \(CRediT\):\*\*[ \t]*\n)(.+)$",
                  lambda m: m[1] + "; ".join(_HOC_VI.sub("", x) if ":" in x else x for x in m[2].split("; ")), sach)


# ───────────────────────────── chuyển chi tiết sang phần bổ sung ─────────────────────────────
PP_BO_SUNG, KQ_BO_SUNG = "## PHƯƠNG PHÁP BỔ SUNG", "## KẾT QUẢ BỔ SUNG"
_DAU_BO_SUNG = re.compile(rf"^(?={PP_BO_SUNG}|{KQ_BO_SUNG}|## PHỤ LỤC)", re.M)
#: bảng sang phần bổ sung khi bài có quá số bảng cho phép, theo thứ tự chuyển; bảng của phân tích chính không có ở đây
_BANG_PHU = tuple(re.compile(x) for x in (
    r"ca đầy đủ|\(phân tích độ nhạy\)", r"\bthô\b", r"\btheo nguyên nhân: ", r"theo từng chu kỳ"))
#: đoạn Phương pháp sang phần bổ sung khi bài quá số từ, theo thứ tự chuyển: (khối, nhãn đoạn; None = cả khối)
_DOAN_PHU: Tuple[Tuple[str, Optional[str]], ...] = (
    (r"Kiểm soát sai lệch", None), (r"Dữ liệu thường quy", None),
    (r"Thiết kế thử nghiệm, can thiệp", r"Kiểm soát tiếp cận trình tự|Cách làm mù và độ tương tự|Lịch đánh giá|"
                                        r"Tiêu chí ngừng|Theo dõi tuân thủ|Phân tích giữa kỳ"),
    (r"Phân tích thống kê", r"Biến định lượng trình bày|Lý do chọn|Ước lượng giữa các phân nhóm"),
    (r"Phương pháp riêng của thiết kế|Quy trình thu thập và phân tích|Quy trình nghiên cứu", r"."),
    (r"Thiết kế thử nghiệm, can thiệp", r"."),
)


#: đoạn của thiết kế thử nghiệm luôn ở lại phần chính
_DOAN_GIU = re.compile(r"\*?(?:Thiết kế thử nghiệm|Nhóm can thiệp|Nhóm chứng|Tạo trình tự|Giấu phân bổ|Làm mù|Tổn hại)"
                       r"\b")
_CHI_TIET_O_BO_SUNG = "Chi tiết khác của mục này ở phần Phương pháp bổ sung.  "


def phan_chinh(sach: str) -> str:
    """Phần tính vào giới hạn của tạp chí: tới hết Tài liệu tham khảo; phần bổ sung và bảng kiểm là tệp riêng."""
    return _DAU_BO_SUNG.split(sach, maxsplit=1)[0]


def _them_bo_sung(sach: str, de_muc: str, doan: str) -> str:
    """Thêm `doan` vào đầu phần bổ sung `de_muc`; chưa có thì mở trước Kết quả bổ sung và phụ lục."""
    if f"\n{de_muc}\n" in sach:
        return sach.replace(f"\n{de_muc}\n", f"\n{de_muc}\n\n{doan.strip()}\n", 1)
    m = _DAU_BO_SUNG.search(sach)
    vi = m.start() if m else len(sach)
    return f"{sach[:vi].rstrip()}\n\n{de_muc}\n\n{doan.strip()}\n\n---\n\n{sach[vi:]}".rstrip() + "\n"


def _them_cuoi_bo_sung(sach: str, doan: str) -> str:
    """Thêm `doan` vào cuối phần Kết quả bổ sung đã có."""
    vi = sach.index(f"\n{KQ_BO_SUNG}\n")
    het = sach.find("\n## ", vi + 1)
    het = len(sach) if het < 0 else het
    than = re.sub(r"\n---$", "", sach[vi:het].rstrip()).rstrip()
    return f"{sach[:vi]}{than}\n\n{doan}\n\n---\n{sach[het:]}"


#: câu dẫn cả dãy bảng, hình của phần bổ sung (`BH.cau_dan`); bảng vừa dời còn mang số của phần chính nên không khớp
_DAN_CA_DAY = re.compile(r"phần Kết quả bổ sung \((?:Bảng|Hình) S\d")
_MOT_BANG = re.compile(r"^\*Bảng (?P<so>\d+)\. (?P<ten>.+?)\*[ ]*\n\n(?:\|.*\n)+"
                       r"(?:\n(?:\*(?:Hàng «|Số ở mỗi hàng|Giá trị p: |«—»: )[^\n]*\n)+)?", re.M)


def _chuyen_bang(sach: str, tran: int) -> str:
    """Bảng phụ quá số cho phép sang Kết quả bổ sung; câu dẫn ở lại và chỉ tới phần đó. Bảng được dẫn sau câu dẫn cả dãy
    bảng bổ sung thì đứng cuối phần ấy, để số bảng theo thứ tự người đọc gặp. Đánh số lại mọi bảng."""
    def bang() -> List["re.Match[str]"]:
        return list(_MOT_BANG.finditer(phan_chinh(sach)))

    dau, cuoi = {}, {}  # type: Dict[int, str], Dict[int, Tuple[str, str]]
    while len(bang()) > tran:
        m = next((x for mau in _BANG_PHU for x in reversed(bang()) if mau.search(x["ten"])), None)
        if m is None:
            break
        truoc, sau = sach[:m.start()].rstrip("\n"), sach[m.end():].lstrip("\n")
        if _DAN_CA_DAY.search(truoc):
            cuoi[int(m["so"])] = re.findall(r"^\*\*[^*`\n]+:\*\*(?=[ \t]*$)", truoc, re.M)[-1], m[0].strip("\n")
        else:
            dau[int(m["so"])] = m[0].strip("\n")
        o_dau = f"ở phần Kết quả bổ sung (Bảng {m['so']})"
        moi = re.sub(rf"\bở Bảng {m['so']}(?=\.[ \t]*\Z)", o_dau, truoc)
        if moi == truoc and f"Bảng {m['so']}" not in BH.nhac_ngoai_ten(phan_chinh(f"{truoc}\n\n{sau}")):
            moi = f"{truoc}\n\n{BH.doan_dau(m['ten'])} trình bày {o_dau}.  "
        sach = f"{moi}\n\n{sau}"
    if not dau and not cuoi:
        return sach
    if dau:
        sach = _them_bo_sung(sach, KQ_BO_SUNG, "\n\n".join(dau[i] for i in sorted(dau)))
    khoi = ""
    for i in sorted(cuoi):
        sach = _them_cuoi_bo_sung(sach, (f"{cuoi[i][0]}  \n\n" if cuoi[i][0] != khoi else "") + cuoi[i][1])
        khoi = cuoi[i][0]
    chinh = len(phan_chinh(sach))
    ten = re.findall(r"^\*Bảng (S?\d+)\. ", sach[:chinh], re.M), re.findall(r"^\*Bảng (S?\d+)\. ", sach[chinh:], re.M)
    moi = {**{x: str(i) for i, x in enumerate(ten[0], 1)}, **{x: f"S{i}" for i, x in enumerate(ten[1], 1)}}
    return re.sub(r"\bBảng (S?\d+)(?=[.\s,;:)])", lambda m: f"Bảng {moi.get(m[1], m[1])}", sach)


def _chuyen_doan(sach: str, tran: int) -> str:
    """Đoạn chi tiết của Phương pháp sang Phương pháp bổ sung cho tới khi phần chính còn không quá `tran` từ."""
    m = re.search(r"^## (?:[IVX]+\. |\d\. )?(?:ĐỐI TƯỢNG VÀ )?PHƯƠNG PHÁP[^\n]*\n", sach, re.M)
    het = sach.find("\n## ", m.end()) if m else -1
    if not m or het < 0:
        return sach
    goc = re.split(r"(?m)^(?=\*\*[^*\n]+:\*\*)", sach[m.end():het])
    ten = [re.match(r"\*\*([^*\n]+):\*\*[ \t]*\n?", k) for k in goc]
    khoi, phu = list(goc), {}  # type: List[str], Dict[int, List[str]]

    def ghep_lai() -> str:
        ra = f"{sach[:m.end()]}{''.join(khoi)}{sach[het:]}"
        doan = "\n\n".join(f"**{ten[i][1]}:**  \n" + "\n\n".join(sorted(phu[i], key=goc[i].index)) for i in sorted(phu))
        return _them_bo_sung(ra, PP_BO_SUNG, doan) if phu else ra

    for mau, nhan in _DOAN_PHU:
        for i in range(len(goc)):
            if not ten[i] or not re.match(mau, ten[i][1]):
                continue
            dau, than = goc[i][:ten[i].end()], goc[i][ten[i].end():].strip("\n")
            if nhan is None:
                don_vi = [than]
            elif ten[i][1] == "Phân tích thống kê":
                don_vi = [c for d in than.split("\n") for c in _cac_cau(d) if re.match(nhan, c)]
            else:
                # bảng, hình và đoạn dẫn tới chúng ở lại: dời riêng dòng tên thì bảng trong bài mất tên
                don_vi = [d for d in than.split("\n") if re.match(rf"\*?(?:{nhan})", d) and ":" in d[:120]
                          and not _DOAN_GIU.match(d) and not BH.duoc_nhac(d)]
            for x in reversed([x for x in don_vi if x not in phu.get(i, ())]):
                if dem_tu(phan_chinh(ghep_lai())) <= tran:
                    return ghep_lai()
                phu.setdefault(i, []).append(x)
                con = than
                for y in phu[i]:
                    con = con.replace(y, "", 1)
                con = re.sub(r"\n{3,}", "\n\n", re.sub(r"(?<=\S)[ ]{2,}(?=\S)", " ", con)).strip("\n")
                khoi[i] = f"{dau}{con}\n\n{_CHI_TIET_O_BO_SUNG}\n\n" if con.strip() else (
                    f"**{ten[i][1]}:** Trình bày ở phần Phương pháp bổ sung.  \n\n")
    return ghep_lai()


def _thieu_ca_bai(sach: str, thiet_ke: str, bien_the: str) -> FrozenSet[Any]:
    import tieu_chi_ban_thao as TB  # noqa: PLC0415

    if not thiet_ke:
        return frozenset()
    return frozenset((k.chuan, k.ma, t) for k in TB.doi_chieu_ban_thao(sach, thiet_ke, True, bien_the)["ket_qua"]
                     for t in k.thieu)


def chuyen_bo_sung(sach: str, gh: Mapping[str, Any], thiet_ke: str = "", bien_the: str = "") -> str:
    """Tạp chí nhận phần bổ sung ở tệp riêng: bảng phụ và đoạn chi tiết vượt giới hạn sang phần bổ sung, không bỏ chữ
    nào. Làm mất một mục chuẩn báo cáo thì giữ nguyên bài."""
    if not gh.get("bo_sung_rieng"):
        return sach
    import ban_nop_g7 as B  # noqa: PLC0415 — nạp trễ, hai mô-đun gọi nhau

    moi = _chuyen_bang(sach, gh["bang"])
    if dem_tu(phan_chinh(moi)) > gh["so_tu"]:
        moi = _chuyen_doan(moi, gh["so_tu"])
    if moi == sach:
        return sach
    moi = B._gop_trich_dan(B._danh_so_lai(moi)[0])
    return moi if _thieu_ca_bai(moi, thiet_ke, bien_the) <= _thieu_ca_bai(sach, thiet_ke, bien_the) else sach


# ───────────────────────────── phần người viết điền ─────────────────────────────
def _cho(viec: str, khoa: str) -> str:
    return f"[CẦN — {viec}: điền {KHOA_BAN_NOP}.{khoa}]"


#: ô chờ mà mô-đun này đặt vào bản gửi đi
O_CHO = re.compile(rf"\[CẦN — [^\]\n]*{re.escape(KHOA_BAN_NOP)}\.\w+\]")


def _bon_phan_khai(v: Any, en: bool) -> str:
    """Tóm tắt người viết khai: {dat_van_de, phuong_phap, ket_qua, ket_luan}, hoặc một đoạn chữ."""
    if not isinstance(v, Mapping):
        return str(v).strip()
    return "\n\n".join(f"**{b if en else a}:** {str(v[k]).strip()}" for k, a, b in BON_PHAN if QD.co_noi_dung(v.get(k)))


def _ds_tu_khoa(v: Any) -> List[str]:
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip().rstrip(".") for x in str(v or "").split(";" if ";" in str(v or "") else ",") if x.strip(" .")]


def tu_khoa_xuoi(mesh: str) -> str:
    """Thuật ngữ MeSH đảo ⇒ thứ tự thường: «Diabetes Mellitus, Type 2» ⇒ «Type 2 Diabetes Mellitus». Tạp chí ngăn từ
    khoá bằng dấu phẩy thì «Fractures, Bone» đọc thành hai từ khoá."""
    return " ".join(reversed(mesh.split(", ")))


def _tom_tat_ban_gui(sach: str, gh: Optional[Mapping[str, Any]], bn: Mapping[str, Any], thiet_ke: str,
                     bien_the: str) -> str:
    m = _KHOI_TOM_TAT.search(sach)
    if not m:
        return sach
    dong_tk = next((d for d in m[1].split("\n") if re.match(r"\*\*Từ kho[áa]", d)), "")
    td = VT.tu_dien(sach, bn.get("viet_tat"))
    if QD.co_noi_dung(bn.get("tom_tat")):
        tt = VT.giai_nghia(_bon_phan_khai(bn["tom_tat"], en=False), td)
    else:
        kieu = "nhan_cu" if gh is None else "mot_doan" if gh.get("mot_doan") else "bon_phan"
        tt, _bo = rut_gon(m[1], gh["tom_tat"] if gh else TOM_TAT_CHUNG, kieu, thieu_k18(sach, thiet_ke, bien_the),
                          _ten_bai(sach), loai_bai(thiet_ke, bien_the), lambda chu: VT.giai_nghia(chu, td))
    khoi = f"## TÓM TẮT\n\n{tt}\n\n"
    if gh and gh.get("song_ngu"):
        mesh = [tu_khoa_xuoi(x) for x in _ds_tu_khoa(re.sub(r"^\*\*[^*]*\*\*\s*", "", dong_tk))]
        vi, en = _ds_tu_khoa(bn.get("tu_khoa")), _ds_tu_khoa(bn.get("tu_khoa_en")) or mesh
        phay = gh["phan_cach_tu_khoa"] + " "
        khoi += "**Từ khoá:** " + (phay.join(vi[:gh["tu_khoa"]]) + "." if vi else
                                   _cho(f"từ khoá tiếng Việt, tối đa {gh['tu_khoa']}", "tu_khoa")) + "\n\n"
        khoi += "## ABSTRACT\n\n" + (
            VT.giai_nghia(_bon_phan_khai(bn["tom_tat_en"], en=True), VT.NGHIA_ANH)
            if QD.co_noi_dung(bn.get("tom_tat_en")) else
            _cho(f"tóm tắt tiếng Anh, tối đa {gh['tom_tat']} từ, cùng số liệu với bản tiếng Việt", "tom_tat_en"))
        khoi += "\n\n**Keywords:** " + (phay.join(en[:gh["tu_khoa"]]) + "." if en else
                                        _cho(f"từ khoá tiếng Anh, tối đa {gh['tu_khoa']}", "tu_khoa_en")) + "\n\n"
    elif dong_tk:
        khoi += dong_tk.rstrip() + "\n\n"
    ke = "---\n\n" if re.search(r"^---\s*$", m[1], re.M) else ""
    return sach[:m.start()] + khoi + ke + sach[m.end():]


def _ten_bai(sach: str) -> str:
    return next((d[2:].strip() for d in sach.split("\n") if d.startswith("# ")), "")


def nguon_ngoai_ban_thao(out_dir: Path) -> str:
    """Phần làm nên bản gửi đi mà không nằm ở bản thảo .md: tạp chí đích (khi đã đọc thể lệ) và phần người viết điền.
    "" khi không có gì, để dấu của tệp Word dựng trước 25/12/2026 vẫn khớp."""
    ho_so = (M2D.resolve_journal_profile(tap_chi_dich(out_dir)) or {}).get("key", "")
    bn = ban_nop(out_dir)
    return json.dumps([ho_so, bn], ensure_ascii=False, sort_keys=True) if ho_so in GIOI_HAN or bn else ""


def tach_tep(sach: str, out_dir: Path) -> Tuple[str, str]:
    """(bài, phần bổ sung) thành hai tệp khi thể lệ đòi; không thì (cả bài, ""). Bảng kiểm chuẩn báo cáo đã có tệp nộp
    riêng nên không lặp lại ở đây."""
    gh = cua_de_tai(out_dir)
    if not (gh and gh.get("bo_sung_rieng")):
        return sach, ""
    chinh = phan_chinh(sach)
    phu = re.split(r"^(?=## PHỤ LỤC)", sach[len(chinh):], maxsplit=1, flags=re.M)[0].strip()
    dau = f"# PHẦN BỔ SUNG\n\n**Bài:** {_ten_bai(sach)}\n\n"
    return re.sub(r"\n---\s*$", "\n", chinh.rstrip()) + "\n", dau + re.sub(r"\n---\s*$", "", phu) + "\n" if phu else ""


def _giai_nghia_than_bai(sach: str, khai: Any) -> str:
    """Chữ viết tắt của thân bài (từ Giới thiệu tới Kết luận): giải nghĩa ở lần nhắc đầu, chú giải dưới từng bảng; bảng
    của phần bổ sung chú giải chung một dòng."""
    dau = re.search(r"^## (?:I|1)\. ", sach, re.M)
    if not dau:
        return sach
    chinh, td = phan_chinh(sach), VT.tu_dien(sach, khai)
    m = re.search(r"^## (?:LỜI CẢM ƠN|KHAI BÁO|TÀI LIỆU THAM KHẢO)", chinh, re.M)
    het = m.start() if m else len(chinh)
    than, phu = VT.chu_giai_bang(VT.giai_nghia(chinh[dau.start():het], td), sach[len(chinh):], td)
    return chinh[:dau.start()] + than + chinh[het:] + phu


def ap_dung(sach: str, out_dir: Path) -> str:
    """Bản gửi đi viết theo thể lệ của tạp chí đích; tạp chí chưa đọc thể lệ thì chỉ gọn phần Tóm tắt và giải nghĩa chữ
    viết tắt."""
    gh, bn = cua_de_tai(out_dir), ban_nop(out_dir)
    sach = _tom_tat_ban_gui(sach, gh, bn, *_thiet_ke(out_dir))
    cu = _ten_bai(sach)
    ten = str(bn.get("ten_bai") or cu).strip()
    if gh is None:
        sach = _giai_nghia_than_bai(sach, bn.get("viet_tat"))
        return sach.replace(f"# {cu}\n", f"# {ten}\n", 1) if cu else sach
    dau = f"# {chu_hoa(ten) if gh.get('tieu_de_hoa') else ten}\n"
    if gh.get("song_ngu"):
        en = str(bn.get("ten_bai_en") or "").strip()
        dau += "\n" + (f"**{chu_hoa(en)}**" if en else
                       _cho(f"tên bài tiếng Anh, tối đa {gh['tieu_de']} từ", "ten_bai_en")) + "\n"
    sach = sach.replace(f"# {cu}\n", dau, 1) if cu else sach
    if gh.get("bo_hoc_vi"):
        sach = re.sub(r"(?ms)^(## TÁC GIẢ[^\n]*\n)(.*?)(?=^---\s*$|^## )", lambda m: f"{m[1]}\n{bo_hoc_vi(m[2])}\n\n",
                      sach, count=1)
        sach = tac_gia_lien_he(sach)
    # nghĩa của chữ viết tắt thêm vào sau cùng, vì đoạn có lần nhắc đầu có thể sang phần bổ sung; chừa sẵn số từ đó
    them = dem_tu(phan_chinh(_giai_nghia_than_bai(sach, bn.get("viet_tat")))) - dem_tu(phan_chinh(sach))
    sach = chuyen_bo_sung(sach, {**gh, "so_tu": gh["so_tu"] - them}, *_thiet_ke(out_dir))
    sach = _giai_nghia_than_bai(sach, bn.get("viet_tat"))
    sach = bo_trich_dan_cam(sach, gh.get("khong_trich_dan_o") or ())
    goc_bai = gh["loai"] == "nghien_cuu_goc"
    for a, b in _CHUONG_SO:
        b = b if goc_bai or "PHƯƠNG PHÁP" not in b else "2. PHƯƠNG PHÁP"
        sach = re.sub(rf"^## {re.escape(a)}(?=\s*$)", f"## {b}", sach, flags=re.M)
    if gh.get("trich_tung_so"):
        sach = tach_trich_dan(sach)
    if gh.get("bo_sung_rieng"):
        sach = sach.replace(" — bảng kiểm ở Phụ lục", " — bảng kiểm gửi ở tệp riêng")
    if gh.get("danh_muc_nam_truoc"):
        sach = "\n".join(tai_lieu_nam_truoc(d) if re.match(r"^\[\d+\] ", d) else d for d in sach.split("\n"))
    return sach


# ───────────────────────────── đo bản gửi đi của đề tài ─────────────────────────────
def loi_ban_gui(out_dir: Path, study: str) -> List[str]:
    """Chỗ bản gửi đi chưa đúng thể lệ của tạp chí đích, và phần riêng của bản gửi đi mà người viết chưa điền. Bản thảo
    còn ô chờ thì chưa có bản gửi đi ⇒ []. Tạp chí nào cũng xét: bảng, hình không được nhắc trong bài và câu tự khai
    chưa đọc toàn văn. Tạp chí chưa đọc thể lệ: chỉ so thêm số của Tóm tắt với thân bài."""
    import ban_nop_g7 as BN  # noqa: PLC0415
    import hoi_dong_cong as HD  # noqa: PLC0415
    import kiem_ban_thao_tap_chi as KB  # noqa: PLC0415
    import thu_gui_tap_chi as TG  # noqa: PLC0415

    md = Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md"
    van = md.read_text(encoding="utf-8") if md.is_file() else ""
    if not van.strip() or "[CẦN" in van:
        return []
    sach = BN.ban_gui_di(out_dir, study)
    gh, khai = cua_de_tai(out_dir), cac_tap_chi(out_dir)
    ra = []
    if len(set(map(khoa_tap_chi, khai.values()))) > 1:
        ra.append("tạp chí đích khai khác nhau (" + "; ".join(f"{g} «{x}»" for g, x in khai.items()) + "), bản gửi đi "
                  f"đang theo «{tap_chi_dich(out_dir)}»: sửa gate_params.<cổng>.target_journal cho giống nhau")
    thieu = list(dict.fromkeys(re.search(r"(\w+)\]$", x)[1] for x in O_CHO.findall(sach)))
    if thieu:
        ra.append(f"chưa điền {KHOA_BAN_NOP}: {', '.join(thieu)}")
    if TG.ngon_ngu(tap_chi_dich(out_dir)) == "en":
        anh = BN.tep_ban_tieng_anh(out_dir, study)
        ra += HD._kiem_hieu_dinh(out_dir, study) if anh.is_file() else [
            f"tạp chí đích nhận bài tiếng Anh mà chưa có {anh.name}: agent hieu-dinh-song-ngu dịch từ chữ in bằng "
            f"python3 tools/ban_nop_g7.py --study {study} --md"]
    chua = BN.nguon_chua_doc(sach)
    if chua:
        ra.append(f"bài tự khai chưa đọc toàn văn nguồn đem đối chiếu ({len(chua)} chỗ): đọc nguồn rồi bỏ câu đó, hoặc "
                  f"bỏ nguồn — «{chua[0][:120]}»")
    ra += loi_don_vi_tac_gia(sach) + BH.loi_bang_hinh(sach)
    la = CTD.ten_nam_thieu_nguon(sach)
    if la:
        ra.append(f"nêu nguồn mà danh mục tài liệu tham khảo không có: {', '.join(la[:6])} — ghi kèm PMID để A12 xác "
                  "minh và đưa vào danh mục, hoặc bỏ nguồn đó")
    la = viet_tat_chua_ro(sach, khai=ban_nop(out_dir).get("viet_tat"))
    if la and gh and gh.get("giai_nghia_viet_tat"):
        ra.append(f"chữ viết tắt chưa giải nghĩa: {', '.join(la[:12])} — điền {KHOA_BAN_NOP}.viet_tat "
                  '({"ABC": "nghĩa"}; tên riêng không cần giải nghĩa thì ghi "-")')
    return ra + (KB.do_the_le(sach, gh)["vi_pham"] if gh else KB.loi_so_tom_tat(sach))


def viet_tat_chua_ro(sach: str, khai: Any = None) -> List[str]:
    """Chữ viết tắt trong Tóm tắt và thân bài mà cả từ điển của hệ lẫn bài đều chưa giải nghĩa."""
    chinh = phan_chinh(sach)
    m = _KHOI_TOM_TAT.search(chinh)
    dau = re.search(r"^## (?:I|1)\. ", chinh, re.M)
    het = re.search(r"^## (?:LỜI CẢM ƠN|KHAI BÁO|TÀI LIỆU THAM KHẢO)", chinh, re.M)
    than = chinh[dau.start():het.start() if het else len(chinh)] if dau else ""
    tt = re.sub(r"(?m)^\*\*Từ kho[áa][^\n]*$", "", m[1]) if m else ""
    return VT.chua_giai_nghia(f"{tt}\n{than}", VT.tu_dien(sach, khai))


def mau_ban_nop(out_dir: Path, study: str) -> Dict[str, Any]:
    """Khuôn `gate_params.G7.ban_nop`: phần đã điền giữ nguyên, phần máy dựng được điền sẵn, phần còn lại để trống."""
    import ban_nop_g7 as BN  # noqa: PLC0415

    van = (Path(out_dir) / f"G7_A8_MANUSCRIPT_{study}.md").read_text(encoding="utf-8")
    sach = O_CHO.sub("", BN.ban_sach(van, Path(out_dir), study)[0])
    khoi = {m[1]: m[2] for m in re.finditer(r"^## (TÓM TẮT|ABSTRACT)[^\n]*\n(.*?)(?=^## |\Z)", sach, re.M | re.S)}

    def phan(chu: str, en: bool) -> Dict[str, str]:
        co = dict(re.findall(r"^\*\*([^*:]+):\*\*[ ]*(.*)$", chu, re.M))
        return {k: co.get(b if en else a, "") for k, a, b in BON_PHAN}

    tk = re.search(r"^\*\*Keywords:\*\* (.+)$", khoi.get("ABSTRACT", ""), re.M)
    return {"ten_bai": _ten_bai(sach), "tom_tat": phan(khoi.get("TÓM TẮT", ""), False), "tu_khoa": [],
            "ten_bai_en": "", "tom_tat_en": phan(khoi.get("ABSTRACT", ""), True),
            "tu_khoa_en": _ds_tu_khoa(tk[1]) if tk else [],
            "viet_tat": dict.fromkeys(viet_tat_chua_ro(sach), ""), **ban_nop(out_dir)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bản gửi đi của đề tài theo thể lệ tạp chí đích — chỉ đọc.")
    ap.add_argument("--study", required=True)
    ap.add_argument("--mau", action="store_true", help=f"in khuôn {KHOA_BAN_NOP} để điền vào study_meta.json")
    a = ap.parse_args(argv)
    out_dir = BASE / "exports" / a.study
    md = out_dir / f"G7_A8_MANUSCRIPT_{a.study}.md"
    if not md.is_file():
        print(f"✗ Không thấy bản thảo của {a.study}")
        return 2
    if a.mau:
        print(json.dumps(mau_ban_nop(out_dir, a.study), ensure_ascii=False, indent=2))
        return 0
    if "[CẦN" in md.read_text(encoding="utf-8"):
        print("⚪ Bản thảo còn ô chờ nên chưa có bản gửi đi để đo.")
        return 2
    gh, tap_chi = cua_de_tai(out_dir), tap_chi_dich(out_dir)
    if gh:
        print(f"Tạp chí đích: {tap_chi} — loại bài {TEN_LOAI.get(gh['loai'], gh['loai'])}. {gh['nguon']}")
    else:
        print(f"⚪ {f'Chưa đọc thể lệ của «{tap_chi}»' if tap_chi else 'Chưa khai tạp chí đích'}: chỉ rút gọn Tóm tắt "
              f"về {TOM_TAT_CHUNG} từ và so số của Tóm tắt với thân bài.")
    loi = loi_ban_gui(out_dir, a.study)
    for x in loi:
        print(f"  ✗ {x}")
    import ban_nop_g7 as BN  # noqa: PLC0415

    la = viet_tat_chua_ro(BN.ban_gui_di(out_dir, a.study), ban_nop(out_dir).get("viet_tat"))
    if la and not any(x.startswith("chữ viết tắt") for x in loi):
        print(f"  ⚪ Chữ viết tắt chưa thấy giải nghĩa: {', '.join(la[:20])} (khai ở {KHOA_BAN_NOP}.viet_tat).")
    if any(x.startswith(("chưa điền", "chữ viết tắt")) for x in loi):
        print(f"  Khuôn để điền: python3 tools/the_le_tap_chi.py --study {a.study} --mau")
    cu = bool(gh) and qua_han(tap_chi)
    print("Còn chỗ phải sửa." if loi else
          f"Khớp bản thể lệ hệ đã đọc, nhưng bản đó đã quá {HAN_THE_LE} ngày: mở trang thể lệ xem có đổi không."
          if cu else "Đạt mọi giới hạn máy đo được; số trang đo bằng Word trước khi nộp.")
    print("Cần bác sĩ kiểm chứng.")
    return 1 if loi else 0


if __name__ == "__main__":
    raise SystemExit(main())
