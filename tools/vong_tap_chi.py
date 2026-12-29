#!/usr/bin/env python3
"""Vòng tạp chí khép kín của một đề tài: đang ở khâu nào, ai làm việc gì tiếp, và bài học trả về cho đề tài sau.

VÌ SAO (30/12/2026): bác sĩ «Hoàn thiện một Agent và một bàn về vấn đề tạp chí», «Phải đảm bảo một vòng khép kín».
Trước đó hệ dừng ở gói nộp: nộp đi đâu, bị từ chối vì sao, đã sửa đúng điều đã hứa chưa, đều không có chỗ ghi, nên đề
tài sau không học được gì từ đề tài trước. Tám khâu:
  1 chọn đích → 2 bài đúng thể lệ → 3 gói nộp → 4 nộp → 5 chờ tạp chí → 6 trả lời phản biện → 7 sau khi nhận →
  8 bài học → khâu 1 của đề tài sau. Bị từ chối hoặc rút bài thì về khâu 1 với tạp chí khác.

Cách làm: sổ `exports/<mã>/VONG_TAP_CHI_<mã>.json` chỉ ghi SỰ KIỆN có thật do người báo (nộp, quyết định, nộp lại, rút,
đăng, bài học); khâu hiện tại luôn tính lại từ sổ, không ai tự khai «xong». Máy không nộp bài, không tạo tài khoản,
không chọn tạp chí thay bác sĩ, không mở hay khoá cổng nào. Mỗi lần nộp máy giữ một bản chụp bài để về sau so: câu hứa
«đã sửa» phải có trong bản mới và chưa có trong bản đã nộp. Bản ghi sai thứ tự (nộp nơi thứ hai khi nơi thứ nhất chưa
trả lời) bị từ chối. Tài liệu: .claude/agents/nop-bai-phan-hoi.md, docs/LO-TRINH-CONG-BO-QUOC-TE.md.

Dùng:
  python3 tools/vong_tap_chi.py --study <mã> [--json]                 # khâu hiện tại và việc kế tiếp
  python3 tools/vong_tap_chi.py --study <mã> --ghi nop --tap-chi "<tên>" --ngay 2027-03-01 --nguoi "<ai báo>" \\
         --bang-chung "<mã bài, thư xác nhận>"                        # loại khác: xem --mau
  python3 tools/vong_tap_chi.py --study <mã> --ra-phan-hoi            # soát tệp trả lời phản biện của vòng đang sửa
  python3 tools/vong_tap_chi.py --ban [--json]                        # bàn tạp chí: mọi đề tài, danh mục, bài học
                                                                      # (--chung: chỉ danh mục và bài học)
  python3 tools/vong_tap_chi.py --mau                                 # khuôn sự kiện và khuôn tệp trả lời phản biện
Mã thoát: 0 đo được · 1 việc ghi hoặc tệp trả lời chưa đạt · 2 không đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import lo_trinh_cong_bo as LT  # noqa: E402

SCHEMA = "vong_tap_chi/v1"
KHAU = {1: "Chọn tạp chí đích", 2: "Bài đúng thể lệ", 3: "Gói nộp", 4: "Nộp bài", 5: "Chờ tạp chí",
        6: "Trả lời phản biện", 7: "Sau khi được nhận", 8: "Bài học cho đề tài sau"}
NGUOI, AGENT, CHO, XONG = "nguoi", "agent", "cho", "xong"
QUYET_DINH = {"tu_choi_ngay": "từ chối không gửi phản biện", "tu_choi": "từ chối sau phản biện",
              "dong_ho_so": "tạp chí đóng hồ sơ", "sua_lon": "sửa lớn", "sua_nho": "sửa nhỏ", "nhan": "nhận đăng"}
KET_THUC = ("tu_choi_ngay", "tu_choi", "dong_ho_so")
# lý do từ chối → cổng phải làm khác đi ở đề tài sau
LY_DO = {"pham_vi": ("ngoài phạm vi tạp chí", "G1"), "chua_du_moi": ("chưa đủ mới", "G0"),
         "thiet_ke": ("thiết kế, thiên lệch", "G1"), "co_mau": ("cỡ mẫu, kết cục", "G3"),
         "thong_ke": ("phân tích thống kê", "G4"), "dao_duc": ("đạo đức, đăng ký", "G2"),
         "trinh_bay": ("trình bày, tiếng Anh, chuẩn báo cáo", "G7"), "qua_han": ("quá hạn sửa bài", "G7"),
         "khac": ("lý do khác", "G0")}
# nhận xét của phản biện → nơi phải sửa trước khi sửa câu chữ
NOI_SUA = {"cau_chu": "G7", "chuan_bao_cao": "G7", "trich_dan": "G7", "so_lieu": "G6", "phan_tich": "G4",
           "du_lieu": "G5", "dao_duc": "G2", "thiet_ke": "G1"}
CONG_BI_KHOA = ("G1", "G2", "G4", "G5", "G6")  # sửa ở đây phải có dấu đã làm lại, không chỉ sửa câu
TEN_TT = {"cho": "đang chờ một tạp chí trả lời", "sua": "đang sửa theo phản biện", "nhan": "đã được nhận",
          "dang": "đã đăng", "het": "lần nộp trước đã kết thúc", "chua": "chưa nộp lần nào", "dung": "đã dừng công bố",
          "thu_hoi": "bài đã đăng rồi bị rút"}
TRONG_TAY_TAP_CHI = ("cho", "sua", "nhan")  # đang nằm ở một tạp chí: không được nộp nơi thứ hai
# loại sự kiện: (ô bắt buộc, trạng thái được phép đứng trước). Trạng thái sau: `_trang_thai_sau`.
SU_KIEN: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "kiem_the_le": (("tap_chi", "bang_chung"), ("chua", "het", "dung", "thu_hoi")),
    "nop": (("tap_chi", "bang_chung"), ("chua", "het", "dung", "thu_hoi")),
    "quyet_dinh": (("ket_qua", "bang_chung"), ("cho", "sua", "nhan", "het")),
    "gia_han": (("han_sua", "bang_chung"), ("sua",)),
    "nop_lai": (("bang_chung",), ("sua",)),
    "rut": (("ly_do_chu", "bang_chung"), ("cho", "sua", "nhan", "dang")),
    "dang": (("noi_dang",), ("nhan",)),
    "dinh_chinh": (("noi_dang", "ly_do_chu"), ("dang",)),
    "dung": (("ly_do_chu",), ("chua", "het")),
    "bai_hoc": (("noi_dung", "cong"), ("dang", "het", "dung", "thu_hoi")),
    "sua_so": (("so_thu_tu", "o", "ly_do_chu"), tuple(TEN_TT)),
}
O_SUA_DUOC = ("ngay", "tap_chi", "bang_chung", "ket_qua", "ly_do", "ly_do_chu", "han_sua", "so_nhan_xet", "noi_dang",
              "noi_dung", "cong", "nguoi", "huy", "ban_chup")
LOI_VAN = ("ly_do_chu", "noi_dung", "nguyen_van", "tra_loi", "khong_can_sua", "cau_moi", "cau_da_bo")
HAN_HOI_THAM = 90  # mốc nhắc của hệ, không phải quy định của tạp chí nào
CAU_NGAN = 15  # câu chép ngắn hơn thế thì trùng ngẫu nhiên, không chứng tỏ điều gì
_MAY = re.compile(r"(?<!\w)(?:agent|claude|máy|hệ thống|trợ lý|bot|chatgpt|gpt|codex|opus|sonnet|haiku|fable|gemini"
                  r"|copilot|điều phối|dieu-phoi[\w-]*)(?!\w)", re.I)
_DIEU_KHIEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]")
DISCLAIMER = "Chỉ ghi điều người báo và nhắc việc; không nộp bài, không thay cổng nào. Cần bác sĩ kiểm chứng."
MAU = {"su_kien": {k: {"bat_buoc": ["ngay", "nguoi", *v[0]]} for k, v in SU_KIEN.items()},
       "ket_qua": QUYET_DINH, "ly_do_tu_choi": {k: v[0] for k, v in LY_DO.items()},
       "noi_dang": "DOI 10.xxxx/… hoặc đường dẫn https của trang bài",
       "sua_so": {"o": O_SUA_DUOC, "luu_y": "dòng cũ giữ nguyên; o = huy là bỏ cả sự kiện ghi nhầm"},
       "tep_phan_hoi": {"nhan_xet": [{
           "ma": "R1C1", "nguyen_van": "[CẦN — chép đúng lời phản biện]", "loai": "một trong: " + ", ".join(NOI_SUA),
           "dong_y": True, "tra_loi": "[CẦN]", "cau_moi": "[câu đã thêm hoặc sửa, chép đúng trong bản mới]",
           "cau_da_bo": "[câu đã bỏ, chép đúng trong bản đã nộp]", "tep_sua": "[phụ lục, hình, bảng kiểm đã sửa]",
           "khong_can_sua": "[lý do, khi là lời khen hoặc câu hỏi chỉ cần giải thích]",
           "can_cu": "[bắt buộc khi không đồng ý: PMID, DOI hoặc số liệu của bài]",
           "da_lam_lai": "[bắt buộc với phan_tich, so_lieu, du_lieu, dao_duc, thiet_ke: tệp hoặc văn bản chứng tỏ]"}]}}


def tep_so(out: Path, study: str) -> Path:
    return Path(out) / f"VONG_TAP_CHI_{study}.json"


def bai_cho(out: Path, study: str, tap_chi: str) -> Path:
    """Tệp bài đúng ngôn ngữ của tạp chí (có thể chưa có)."""
    import thu_gui_tap_chi as TG  # noqa: PLC0415

    return Path(out) / f"G7_A8_MANUSCRIPT_{'EN_' if TG.ngon_ngu(tap_chi) == 'en' else ''}{study}.md"


# ───────────────────────────── sổ sự kiện
def _chu(x: Any) -> str:
    return x if isinstance(x, str) else ""


def co_loi(x: Any) -> bool:
    """Ô lời văn: có chữ thật và không còn ô chờ. Rộng hơn `LT.co`: lời thật hay mở đầu bằng «Chưa…»."""
    return bool(re.search(r"[^\W\d_]{2}", _chu(x))) and "[CẦN" not in x and LT.ten_gon(x) not in LT.TRA_LOI_TRONG


def la_nguoi(ten: Any) -> bool:
    """Chặn tên máy, tên agent. Không chặn được agent gõ tên một người thật: chỗ đó giữ bằng sổ tay và lời bác sĩ."""
    t = unicodedata.normalize("NFC", _chu(ten)).strip()
    agent = {q.stem for q in (LT.BASE / ".claude" / "agents").glob("*.md")}
    return LT.co(t) and not _MAY.search(t) and t.casefold() not in agent and t not in ("AI", "A.I.")


def _noi_dang(x: Any) -> bool:
    return bool(re.fullmatch(r"10\.\d{4,9}/\S+|https://[^\s/]+\.[^\s/]+/\S+", _chu(x)))


def _trang_thai_sau(x: Mapping[str, Any], truoc: str) -> str:
    loai, kq = x["loai"], _chu(x.get("ket_qua"))
    if loai == "quyet_dinh":
        return "het" if kq in KET_THUC else "nhan" if kq == "nhan" else "sua"
    if loai == "rut":
        return "thu_hoi" if truoc == "dang" else "het"
    return {"nop": "cho", "nop_lai": "cho", "dang": "dang", "dung": "dung"}.get(loai, truoc)


def kiem_su_kien(x: Any, truoc: str, moc: Optional[dt.date], nay: dt.date) -> Tuple[List[str], str]:
    """(lỗi, trạng thái sau) của một sự kiện, biết trạng thái và ngày của sự kiện đứng trước."""
    if not isinstance(x, dict) or _chu(x.get("loai")) not in SU_KIEN:
        return ["loại sự kiện không có trong khuôn"], truoc
    loai = x["loai"]
    bat_buoc, duoc = SU_KIEN[loai]
    chu_ma = ("bang_chung", "noi_dang", "han_sua")  # được là mã, đường dẫn, ngày; ô khác phải là chữ
    loi = [f"thiếu {k}" for k in bat_buoc if k not in ("cong", "ket_qua", "so_thu_tu", "o")
           and not ((co_loi if k in LOI_VAN else LT.co)(x.get(k)) or (k in chu_ma and re.search(r"\d", _chu(x.get(k)))
                                        and "[CẦN" not in _chu(x.get(k))))]
    loi += [f"{k} có ký tự điều khiển" for k, v in x.items() if isinstance(v, str) and _DIEU_KHIEN.search(v)]
    if not la_nguoi(x.get("nguoi")):
        loi.append("người báo phải là người (nguoi), máy và agent không tự báo sự kiện")
    n = LT.ngay(x.get("ngay"))
    if n is None:
        loi.append("ngày phải ghi dạng YYYY-MM-DD")
    elif n > nay:
        loi.append("ngày ở tương lai")
    elif moc and n < moc and loai != "sua_so":
        loi.append(f"ngày trước sự kiện liền trước ({moc}); ngày cũ ghi nhầm thì dùng sua_so")
    if truoc not in duoc:
        loi.append(f"không ghi được «{loai}» lúc này: {TEN_TT.get(truoc, truoc)}"
                   + (" (không nộp hai nơi cùng lúc)" if loai == "nop" and truoc in TRONG_TAY_TAP_CHI else ""))
    kq = _chu(x.get("ket_qua"))
    if loai == "quyet_dinh":
        if kq not in QUYET_DINH:
            loi.append("ket_qua phải là một trong: " + ", ".join(QUYET_DINH))
        elif kq in KET_THUC and truoc == "het":
            loi.append("lần nộp này đã kết thúc rồi; sau khi bị từ chối chỉ ghi được lời mời sửa hoặc nhận đăng")
        elif kq in KET_THUC and _chu(x.get("ly_do")) not in LY_DO:
            loi.append("từ chối hoặc đóng hồ sơ phải ghi ly_do, một trong: " + ", ".join(LY_DO)
                       + "; sửa sổ thì sửa ly_do trước, ket_qua sau")
        so = x.get("so_nhan_xet")
        if kq.startswith("sua") and not (isinstance(so, int) and not isinstance(so, bool) and so > 0):
            loi.append("yêu cầu sửa phải ghi so_nhan_xet (đếm trong thư của tạp chí)")
    if x.get("han_sua") and (LT.ngay(x["han_sua"]) is None or (n and LT.ngay(x["han_sua"]) < n)):  # type: ignore[operator]
        loi.append("han_sua không hợp lệ")
    if loai == "bai_hoc" and _chu(x.get("cong")) not in LT.CONG:
        loi.append("cong của bài học phải là G0…G10: nơi đề tài sau phải làm khác đi")
    if "noi_dang" in bat_buoc and not _noi_dang(x.get("noi_dang")):
        loi.append("noi_dang phải là DOI dạng 10.xxxx/… hoặc đường dẫn https của trang bài")
    if loai == "sua_so" and (not isinstance(x.get("so_thu_tu"), int) or _chu(x.get("o")) not in O_SUA_DUOC):
        loi.append("sua_so cần so_thu_tu (số) và o, một trong: " + ", ".join(O_SUA_DUOC))
    return loi, _trang_thai_sau(x, truoc)


def _ap_sua(ds: Sequence[Any]) -> Tuple[List[Tuple[int, Any]], List[str]]:
    """Áp các dòng sua_so lên bản trong bộ nhớ: [(số thứ tự gốc, sự kiện)], dòng cũ trong tệp không đổi."""
    ra = {i: dict(x) if isinstance(x, dict) else x for i, x in enumerate(ds, 1)}
    loi: List[str] = []
    dong = {i: x for i, x in ra.items() if isinstance(x, dict) and x.get("loai") == "sua_so"}
    bo: set = set()  # dòng sửa đã bị một dòng sửa sau huỷ: huỷ nhầm thì huỷ chính dòng huỷ đó
    for i in sorted(dong, reverse=True):
        if i not in bo and dong[i].get("o") == "huy" and dong[i].get("so_thu_tu") in dong:
            bo.add(dong[i]["so_thu_tu"])
    for i, x in dong.items():
        so = x.get("so_thu_tu")
        dich = ra.get(so) if isinstance(so, int) else None
        if not isinstance(dich, dict) or so >= i or (so in dong and x.get("o") != "huy"):
            loi.append(f"sự kiện {i}: không có sự kiện số {so} để sửa")
        elif i in bo or so in dong:
            continue
        elif x.get("o") == "huy":
            dich["_da_huy"] = True
        elif x.get("o") == "ban_chup":
            if dich.get("loai") not in ("nop", "nop_lai") or not isinstance(x.get("gia_tri"), dict):
                loi.append(f"sự kiện {i}: ban_chup chỉ sửa được cho lần nộp, kèm --tep-da-nop")
            else:
                dich.update(x["gia_tri"])
        elif _chu(x.get("o")) in O_SUA_DUOC:
            dich[x["o"]] = x.get("gia_tri")
    return list(ra.items()), loi


def _tinh_chuoi(ds: Sequence[Any], nay: dt.date) -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """(sự kiện còn hiệu lực, trạng thái, lỗi) của cả chuỗi sau khi áp sửa."""
    tt, moc = "chua", None
    cac, loi = _ap_sua(ds)
    con: List[Dict[str, Any]] = []
    for i, x in cac:
        if isinstance(x, dict) and x.get("_da_huy"):
            continue
        l_, tt = kiem_su_kien(x, tt, moc, nay)
        loi += [f"sự kiện {i}: {y}" for y in l_]
        if isinstance(x, dict) and x.get("loai") != "sua_so":
            moc = LT.ngay(x.get("ngay")) or moc
            con.append({**x, "_so": i})
    return con, tt, loi


def _doc_tho(out: Path, study: str) -> Optional[List[Any]]:
    d = LT.doc_json(tep_so(out, study))
    return d["su_kien"] if d.get("schema") == SCHEMA and isinstance(d.get("su_kien"), list) \
        and d.get("study") == study else None


def doc_so(out: Path, study: str, nay: Optional[dt.date] = None) -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """(sự kiện, trạng thái, lỗi của sổ). Sổ hỏng thì nêu lỗi, không bao giờ coi như chưa nộp."""
    if not tep_so(out, study).is_file():
        return [], "chua", []
    tho = _doc_tho(out, study)
    if tho is None:
        return [], "hong", ["không đọc được sổ, hoặc sổ không phải của đề tài này"]
    con, tt, loi = _tinh_chuoi(tho, nay or dt.date.today())
    return ([], "hong", loi) if loi else (con, tt, [])


def _chup(out: Path, tep: Path, so: int, nguoi_dua: bool, luu: bool = True) -> Dict[str, Any]:
    """Chụp tệp bài đã gửi. Giữ ngày của tệp để về sau biết bản chụp có chắc là bài đã gửi không."""
    noi = tep.read_bytes()
    bam = hashlib.sha256(noi).hexdigest()
    ten = f"BAI_DA_NOP/{so:02d}_{bam[:12]}{tep.suffix}"
    if luu:
        (Path(out) / ten).parent.mkdir(exist_ok=True)
        (Path(out) / ten).write_bytes(noi)
    return {"bam_bai": bam, "ban_chup": ten, "nguoi_dua_tep": nguoi_dua,
            "ngay_tep": dt.date.fromtimestamp(tep.stat().st_mtime).isoformat(),
            "ngon_ngu": "en" if "_EN_" in tep.name else "vi"}


def _chu_docx(noi: bytes) -> str:
    """Chữ trong tệp Word, mỗi đoạn một dòng; đọc hỏng thì trả rỗng."""
    import html  # noqa: PLC0415
    import io  # noqa: PLC0415
    import zipfile  # noqa: PLC0415

    try:
        x = zipfile.ZipFile(io.BytesIO(noi)).read("word/document.xml").decode("utf-8")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return ""
    return "\n".join(html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", d))) for d in x.split("</w:p>"))


def ghi(study: str, out: Path, x: Mapping[str, Any], nay: Optional[dt.date] = None,
        tep_da_nop: Optional[Path] = None) -> List[str]:
    """Thêm một sự kiện do người báo. Trả về danh sách lỗi; [] là đã ghi. Nộp và nộp lại thì chụp bài đã gửi."""
    out, nay = Path(out), nay or dt.date.today()
    tho = _doc_tho(out, study) if tep_so(out, study).is_file() else []
    if tho is None:
        return ["không đọc được sổ hiện có, không ghi đè"]
    cu, _, loi_cu = _tinh_chuoi(tho, nay)
    x = {k: v for k, v in x.items() if v not in (None, "")}
    chup_lai = x.get("loai") == "sua_so" and x.get("o") == "ban_chup"
    if tep_da_nop and not (x.get("loai") in ("nop", "nop_lai") or chup_lai):
        return ["--tep-da-nop chỉ dùng khi ghi nop, nop_lai, hoặc sua_so với --o ban_chup"]
    if tep_da_nop and not Path(tep_da_nop).is_file():
        return [f"không có tệp {Path(tep_da_nop).name}"]
    if chup_lai:
        if not tep_da_nop:
            return ["sửa ban_chup thì đưa đúng tệp đã gửi bằng --tep-da-nop"]
        x["gia_tri"] = _chup(out, Path(tep_da_nop), len(tho) + 1, True, luu=False)
    if loi_cu and x.get("loai") != "sua_so":
        return ["sổ đang có lỗi, ghi sua_so trước: " + loi_cu[0]]
    if x.get("loai") == "sua_so" and x.get("o") == "so_nhan_xet" and _chu(x.get("gia_tri")).isdigit():
        x["gia_tri"] = int(x["gia_tri"])
    _, _, loi = _tinh_chuoi([*tho, x], nay)
    if loi:
        so = f"sự kiện {len(tho) + 1}: "
        return [y[len(so):] if y.startswith(so) else y for y in loi]
    if x["loai"] in ("nop", "nop_lai", "kiem_the_le"):
        tap_chi = _chu(x.get("tap_chi")) or (_da_dung(cu) or [""])[-1]
        bai = Path(tep_da_nop) if tep_da_nop else bai_cho(out, study, tap_chi)
        if not bai.is_file():
            if x["loai"] == "kiem_the_le":
                return [f"không có tệp bài {bai.name}"]
            x["ghi_chu_may"] = "không có tệp bài đúng ngôn ngữ để chụp, về sau người đối chiếu câu đã sửa"
        else:
            if x["loai"] == "kiem_the_le":
                if dt.date.fromtimestamp(bai.stat().st_mtime) > LT.ngay(x["ngay"]):  # type: ignore[operator]
                    return ["bài đã đổi sau ngày kiểm, kiểm lại bản hiện tại rồi báo"]
                x["bam_bai"] = hashlib.sha256(bai.read_bytes()).hexdigest()
            else:
                x.update(_chup(out, bai, len(tho) + 1, bool(tep_da_nop)))
    elif chup_lai:
        _chup(out, Path(tep_da_nop), len(tho) + 1, True)  # type: ignore[arg-type]
    p = tep_so(out, study)
    tam = p.with_suffix(".tam")
    tam.write_text(json.dumps({"schema": SCHEMA, "study": study, "su_kien": [*tho, x]}, ensure_ascii=False, indent=2)
                   + "\n", encoding="utf-8", newline="\n")
    os.replace(tam, p)
    return []


# ───────────────────────────── trả lời phản biện
def _phang(t: str) -> str:
    t = unicodedata.normalize("NFC", t).replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(re.sub(r"[*_`#>|]", " ", t).split()).casefold()


def tep_phan_hoi(out: Path, study: str, vong: int) -> Path:
    return Path(out) / f"PHAN_HOI_{study}_V{vong}.json"


def _ban_da_nop(out: Path, su_kien: Sequence[Mapping[str, Any]]) -> Tuple[Optional[str], str]:
    """(chữ của bài đã nộp gần nhất, lý do không so được). Bản chụp bị sửa hoặc không chắc thì không đem ra so."""
    x = next((y for y in reversed(su_kien) if y.get("loai") in ("nop", "nop_lai")), {})
    p = Path(out) / _chu(x.get("ban_chup")) if x.get("ban_chup") else None
    if p is None or not p.is_file():
        return None, "không có bản chụp bài đã nộp"
    noi = p.read_bytes()
    if hashlib.sha256(noi).hexdigest() != x.get("bam_bai"):
        return None, "bản chụp bài đã nộp đã bị sửa"
    if not x.get("nguoi_dua_tep"):  # máy tự chụp: tính lại theo ngày và tạp chí ĐANG ghi trong sổ, vì hai ô đó sửa được
        if _chu(x.get("ngay_tep")) > _chu(x.get("ngay")):
            return None, "bài đã sửa sau ngày nộp nên bản chụp không chắc là bài đã gửi"
        if ("_EN_" in bai_cho(out, "x", (_da_dung(su_kien) or [""])[-1]).name) != (x.get("ngon_ngu") == "en"):
            return None, "bản chụp khác ngôn ngữ với tạp chí đã nộp"
    van = _chu_docx(noi) if p.suffix == ".docx" else ""
    if p.suffix == ".md":
        van = noi.decode("utf-8-sig", errors="replace")
    return (_phang(van), "") if van.strip() else (None, f"không đọc được chữ của tệp {p.suffix} đã nộp")


def _vong_sua(su_kien: Sequence[Mapping[str, Any]]) -> Tuple[int, List[Mapping[str, Any]]]:
    """(số vòng đang sửa, các thư yêu cầu sửa của vòng đó). Thư thứ hai tới khi chưa nộp lại thì vẫn là vòng ấy."""
    vong, thu, tt = 1, [], "chua"
    for x in su_kien:
        sau = _trang_thai_sau(x, tt)
        if tt == "sua" and sau != "sua":
            vong, thu = vong + 1, []
        if x["loai"] == "quyet_dinh" and sau == "sua":
            thu.append(x)
        tt = sau
    return vong, thu


def kiem_phan_hoi(out: Path, study: str, su_kien: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Soát tệp trả lời của vòng đang sửa: đủ nhận xét, câu hứa sửa có thật, việc của cổng nào làm ở cổng đó. `loi` phải
    hết mới nộp lại; `nhac` là điều máy không chắc, người xem."""
    out = Path(out)
    vong, thu = _vong_sua(su_kien)
    tep = tep_phan_hoi(out, study, vong)
    ket: Dict[str, Any] = {"tep": tep.name, "loi": [], "nhac": [], "ve_cong": {}, "so": 0,
                           "can": sum(x["so_nhan_xet"] for x in thu)}
    loi, nx = ket["loi"], LT.ds_dict(LT.doc_json(tep).get("nhan_xet"))
    if not nx:
        loi.append(f"chưa có {tep.name}, hoặc tệp chưa có nhận xét nào")
        return ket
    ket["so"] = len(nx)
    if len(nx) != ket["can"]:
        loi.append(f"thư của tạp chí có {ket['can']} nhận xét, tệp trả lời có {len(nx)}")
    bai = bai_cho(out, study, (_da_dung(su_kien) or [""])[-1])
    if not bai.is_file():
        loi.append(f"không có {bai.name} để đối chiếu")
    moi = _phang(bai.read_text(encoding="utf-8-sig", errors="replace")) if bai.is_file() else ""
    cu, ly = _ban_da_nop(out, su_kien)
    if cu is None:
        ket["nhac"].append(f"{ly}: máy chỉ kiểm câu mới có trong bài, người đối chiếu với bản đã gửi")
    da_gap: set = set()
    for i, x in enumerate(nx, 1):
        ma = _chu(x.get("ma")) or f"dòng {i}"
        if not LT.co_ma(x.get("ma")) or ma in da_gap:
            loi.append(f"{ma}: thiếu mã hoặc mã trùng")
        da_gap.add(ma)
        loi += [f"{ma}: thiếu {k}" for k in ("nguyen_van", "tra_loi") if not co_loi(x.get(k))]
        cong = NOI_SUA.get(_chu(x.get("loai")))
        if cong is None:
            loi.append(f"{ma}: loai phải là một trong {', '.join(NOI_SUA)}")
        if x.get("dong_y") is False:
            if not LT.co_ma(x.get("can_cu")):
                loi.append(f"{ma}: không đồng ý thì phải có căn cứ (PMID, DOI, số liệu)")
            continue
        if x.get("dong_y") is not True:
            loi.append(f"{ma}: dong_y phải là true hoặc false")
            continue
        if co_loi(x.get("khong_can_sua")):
            continue
        if cong and cong != "G7":
            ket["ve_cong"].setdefault(cong, []).append(ma)
        them, bo = (_phang(x[k]) if co_loi(x.get(k)) else "" for k in ("cau_moi", "cau_da_bo"))
        tep_sua = _chu(x.get("tep_sua")).strip() if LT.co(x.get("tep_sua")) else ""
        if tep_sua and not ((out / tep_sua).is_file() and (out / tep_sua).resolve().is_relative_to(out.resolve())):
            loi.append(f"{ma}: không có tệp {tep_sua} trong thư mục đề tài")
        if not (them or bo or tep_sua):
            loi.append(f"{ma}: đồng ý sửa mà không ghi câu mới, câu đã bỏ, tệp đã sửa, hoặc lý do không cần sửa")
        if any(c and len(c) < CAU_NGAN for c in (them, bo)):
            loi.append(f"{ma}: câu chép quá ngắn, chép cả câu hoặc cả dòng của bảng")
            continue
        if them and them not in moi:
            loi.append(f"{ma}: câu mới không tìm thấy trong bài hiện tại")
        elif them and cu is not None and them in cu:
            loi.append(f"{ma}: câu ghi là mới đã có sẵn trong bản đã nộp")
        if bo and bo in moi:
            loi.append(f"{ma}: câu ghi là đã bỏ vẫn còn trong bài")
        elif bo and cu is not None and bo not in cu:
            loi.append(f"{ma}: câu ghi là đã bỏ không có trong bản đã nộp")
        if cong in CONG_BI_KHOA and not LT.co(x.get("da_lam_lai")):
            loi.append(f"{ma}: việc thuộc {cong}, làm lại ở {cong} rồi ghi da_lam_lai; phân tích thêm sau khi có "
                       "số liệu phải nêu rõ là ngoài kế hoạch")
        noi_khac = moi + " " + _phang(_chu(x.get("nguyen_van")) + " " + _chu(x.get("can_cu")))
        la = [n for n in dict.fromkeys(re.findall(r"\d+(?:[.,]\d+)?", _chu(x.get("tra_loi"))))
              if len(n) > 1 and not re.search(rf"(?<![\d.,]){re.escape(n)}(?![\d]|[.,]\d)", noi_khac)]
        if la:
            ket["nhac"].append(f"{ma}: số {', '.join(la[:4])} trong câu trả lời không thấy trong bài")
    return ket


# ───────────────────────────── khâu hiện tại
def _da_khoa_het(study: str, out: Path) -> Tuple[bool, str]:
    import buoc_dang_mo as BD  # noqa: PLC0415

    kq = BD.phan_tich(study, Path(out))
    mo = [r.get("gate") for r in kq.get("cong") or [] if r.get("da_khoa") is not True]
    return bool(kq.get("cong")) and not mo, ", ".join(str(g) for g in mo)


def _da_dung(su_kien: Sequence[Mapping[str, Any]]) -> List[str]:
    return list(dict.fromkeys(str(x["tap_chi"]) for x in su_kien if x.get("loai") == "nop"))


def _da_kiem_tay(su_kien: Sequence[Mapping[str, Any]], ten: str, bai: Path, nay: dt.date) -> bool:
    """Người đã tự đối chiếu ĐÚNG bài này với thể lệ của ĐÚNG tạp chí này, chưa quá hạn."""
    bam = hashlib.sha256(bai.read_bytes()).hexdigest()
    return any(x.get("loai") == "kiem_the_le" and x.get("bam_bai") == bam and _ten_goc(x["tap_chi"]) == _ten_goc(ten)
               and (nay - LT.ngay(x["ngay"])).days <= LT.HAN_NGAY for x in su_kien)  # type: ignore[operator]


def _gui_nguyen_bai(su_kien: Sequence[Mapping[str, Any]], bai: Path) -> str:
    """Lý do bị từ chối gần nhất khi bài định gửi giống hệt bài đã bị từ chối; lệch phạm vi thì gửi nguyên là hợp lệ."""
    nop = next((x for x in reversed(su_kien) if x.get("loai") in ("nop", "nop_lai")), {})
    qd = next((x for x in reversed(su_kien) if x.get("loai") == "quyet_dinh"), {})
    if qd.get("ket_qua") not in KET_THUC or qd.get("ly_do") == "pham_vi" \
            or nop.get("bam_bai") != hashlib.sha256(bai.read_bytes()).hexdigest():
        return ""
    return LY_DO[qd["ly_do"]][0]


def _ten_goc(ten: str) -> str:
    return LT.ten_gon((LT.tim_tap_chi(LT.doc_json(LT.DANH_MUC).get("tap_chi"), ten) or {"ten": ten}).get("ten"))


def _truoc_khi_nop(study: str, out: Path, su_kien: Sequence[Mapping[str, Any]], nay: dt.date,
                   da_khoa: Callable[[str, Path], Tuple[bool, str]]) -> Dict[str, Any]:
    """Khâu 1–4. Đọc lại hồ sơ mỗi lần: đổi tạp chí thì khâu 2, 3 tự mở lại."""
    import the_le_tap_chi as TL  # noqa: PLC0415
    import thu_gui_tap_chi as TG  # noqa: PLC0415

    meta = LT.doc_json(out / "study_meta.json")
    cb = LT._khoi(meta, "CONG_BO")
    dich = TL.tap_chi_dich(out)
    ds = [x for x in LT.ds_dict(cb.get("tap_chi")) if LT.co(x.get("ten"))]
    chinh = next((str(x["ten"]) for x in ds if x.get("vai") == "chinh"), "")
    da_dung = _da_dung(su_kien)
    het = {_ten_goc(t) for t in da_dung}
    con = [str(x["ten"]) for x in ds if _ten_goc(str(x["ten"])) not in het]
    khai = _chu(cb.get("muc_tieu")).strip().upper()
    if not dich and not chinh:
        if khai in LT.KHONG_NHAM and not ((out / f"G9_A10_AUTHOR_INTEGRITY_{study}.md").is_file()
                                          and da_khoa(study, out)[0]):
            return {"khau": 0, "ai": XONG, "viec": "đề tài khai không nhắm tạp chí quốc tế và chưa chọn tạp chí nào"}
        if khai in LT.KHONG_NHAM:  # không nhắm quốc tế không có nghĩa là không đăng
            return {"khau": 1, "ai": NGUOI, "viec": "mọi cổng đã khoá mà chưa chọn nơi đăng: chọn một tạp chí trong "
                    "nước, hoặc báo dừng công bố", "lenh": ["vong_tap_chi.py", "--study", study, "--ghi", "dung"]}
        return {"khau": 1, "ai": NGUOI, "viec": "chọn đích: Q1, Q2 hay không nhắm tạp chí quốc tế; rồi một tạp chí "
                "chính và hai dự phòng", "lenh": ["lo_trinh_cong_bo.py", "--tap-chi"]}
    ten = dich or chinh
    if _ten_goc(ten) in het:
        goi_y = "; dự phòng chưa dùng: " + ", ".join(con) if con else "; không còn dự phòng nào, chọn thêm tạp chí"
        return {"khau": 1, "ai": NGUOI, "tap_chi": ten,
                "viec": f"«{ten}» đã kết thúc, chọn tạp chí kế tiếp{goi_y}",
                "chi_tiet": ["bác sĩ chọn xong thì agent đổi tạp chí đích ở cả G7 và G9 cho khớp nhau "
                             "rồi dựng lại gói nộp; cổng đã khoá phải "
                             "mở lại có kiểm soát", "sửa bài theo góp ý đã nhận trước khi gửi nơi mới"],
                "lenh": ["run_g9_auto.py", "--study", study, "--target-journal", con[0] if con else "<tên tạp chí>"]}
    if khai in LT.HANG_NHAN:
        # sát ngày nộp thì hạng phải tra lại gần hơn; trước đó theo cùng hạn với phần nhắc ở các cổng
        sat_nop = (out / f"G9_COVER_LETTER_{study}.md").is_file()
        kq = LT.kiem(study, out, "G9" if sat_nop else "G8", nay)
        con_1 = [m for m in kq["muc"] if m["ma"] in ("CB-04", "CB-05", "CB-06") and m["trang_thai"] == LT.CHUA_DAT]
        if con_1:
            return {"khau": 1, "ai": AGENT, "tap_chi": ten, "viec": "hoàn tất lựa chọn tạp chí: tra lại hạng, đủ một "
                    "chính hai dự phòng", "chi_tiet": [f"{m['viec']}: {m['ly_do']}" for m in con_1],
                    "lenh": ["lo_trinh_cong_bo.py", "--study", study, "--gate", "G9"]}
    bai, en = bai_cho(out, study, ten), TG.ngon_ngu(ten) == "en"
    if not bai.is_file():
        return {"khau": 2, "ai": CHO, "tap_chi": ten,
                "lenh": ["the_le_tap_chi_quoc_te.py", "--tap-chi", ten] if en else None,
                "viec": f"chưa có bản thảo {'tiếng Anh' if en else 'tiếng Việt'} cho tạp chí này; đợi G7 viết bài"}
    if not dich:  # mọi phép đo thể lệ đọc tạp chí đích ở khâu bài báo; thiếu nó thì đo nhầm thể lệ hoặc không đo
        return {"khau": 2, "ai": AGENT, "tap_chi": ten, "viec": f"ghi «{ten}» làm tạp chí đích của bài ở G7, rồi mới "
                "đo được bài theo thể lệ", "lenh": ["run_g7_auto.py", "--study", study, "--target-journal", ten]}
    loi, chua_do = list(TL.loi_ban_gui(out, study)), ""
    if "[CẦN" in bai.read_text(encoding="utf-8-sig", errors="replace"):
        loi.insert(0, "bài còn ô chờ điền")
    if en:
        kq_en = LT.do_ban_en(study, out, meta, nay) or {"loi": [], "dat": False, "ly_do": "không đo được bản tiếng Anh"}
        loi += kq_en["loi"]
        chua_do = "" if kq_en["dat"] else kq_en["ly_do"] or "chưa đo được"
    elif TL.gioi_han(ten) is None:
        chua_do = "hệ chưa có thể lệ của tạp chí này"
    if loi:
        return {"khau": 2, "ai": AGENT, "tap_chi": ten, "viec": f"sửa bài cho đúng thể lệ «{ten}»", "chi_tiet": loi[:8]}
    if chua_do and not _da_kiem_tay(su_kien, ten, bai, nay):
        return {"khau": 2, "ai": NGUOI, "tap_chi": ten, "viec": f"máy chưa đo được bài theo thể lệ «{ten}»: mở trang "
                "hướng dẫn tác giả, đối chiếu số từ, bảng kiểm, bản khai, rồi báo đã kiểm",
                "chi_tiet": [chua_do, "bài đổi sau khi kiểm, hoặc kiểm quá 90 ngày, thì phải kiểm lại"],
                "lenh": ["vong_tap_chi.py", "--study", study, "--ghi", "kiem_the_le", "--tap-chi", ten]}
    thieu = [n for n in (f"G9_COVER_LETTER_{study}.md", f"REPORTING_CHECKLIST_{study}.md",
                         f"G9_A10_AUTHOR_INTEGRITY_{study}.md") if not (out / n).is_file()]
    treo = [n for n in (f"G9_COVER_LETTER_{study}.md",) if (out / n).is_file()
            and "[CẦN" in (out / n).read_text(encoding="utf-8-sig", errors="replace")]
    if thieu or treo:
        return {"khau": 3, "ai": AGENT, "tap_chi": ten, "viec": "dựng đủ gói nộp",
                "chi_tiet": [f"thiếu {n}" for n in thieu] + [f"{n} còn ô chờ điền" for n in treo],
                "lenh": ["run_g9_auto.py", "--study", study]}
    xong, mo = da_khoa(study, out)
    if not xong:
        return {"khau": 3, "ai": AGENT, "tap_chi": ten,
                "viec": f"gói nộp đã có tệp, cổng chưa khoá hết: {mo or 'không đo được'}",
                "lenh": ["chay_xuyen_suot.py", "xem", "--study", study]}
    nguyen = _gui_nguyen_bai(su_kien, bai)
    return {"khau": 4, "ai": NGUOI, "tap_chi": ten, "viec": f"bác sĩ nộp bài tới «{ten}», rồi báo ngày nộp và mã bài"
            + (f"; lưu ý bài chưa đổi chữ nào từ lần bị từ chối vì {nguyen}" if nguyen else ""),
            "chi_tiet": [*(["nên sửa theo góp ý trước: người phản biện mới có thể là người cũ"] if nguyen else []),
                         "agent không nộp thay, không tạo tài khoản, không trả phí", "chỉ nộp một nơi mỗi lần"],
            "lenh": ["vong_tap_chi.py", "--study", study, "--ghi", "nop", "--tap-chi", ten]}


def tinh(study: str, out: Path, nay: Optional[dt.date] = None,
         da_khoa: Callable[[str, Path], Tuple[bool, str]] = _da_khoa_het) -> Dict[str, Any]:
    """Khâu hiện tại của vòng và đúng MỘT việc kế tiếp, tính lại từ sổ và hồ sơ."""
    out, nay = Path(out), nay or dt.date.today()
    sk, tt, loi = doc_so(out, study, nay)
    nen: Dict[str, Any] = {"study": study, "tap_chi": _da_dung(sk)[-1] if sk and _da_dung(sk) else "", "chi_tiet": [],
                           "lenh": None, "so_lan_nop": sum(x.get("loai") == "nop" for x in sk), "khep_kin": False,
                           "lich_su": [_ke(x) for x in sk], "luu_y": DISCLAIMER}
    if tt == "hong":
        r: Dict[str, Any] = {"khau": 0, "ai": AGENT, "viec": "sổ tạp chí hỏng, sửa sổ trước khi làm tiếp",
                             "chi_tiet": loi[:6]}
    elif tt == "cho":
        cuoi = [x for x in sk if x["loai"] in ("nop", "nop_lai")][-1]
        so_ngay = (nay - LT.ngay(cuoi["ngay"])).days  # type: ignore[operator]
        qua = so_ngay >= HAN_HOI_THAM
        r = {"khau": 5, "ai": NGUOI if qua else CHO,
             "viec": f"đã {so_ngay} ngày chưa có trả lời, nên gửi thư hỏi tình trạng bài" if qua
             else f"tạp chí đang xét, đã {so_ngay} ngày; có thư thì báo quyết định",
             "chi_tiet": [f"mốc {HAN_HOI_THAM} ngày là mốc nhắc của hệ, không phải của tạp chí"] if qua else []}
    elif tt == "sua":
        ph, qd = kiem_phan_hoi(out, study, sk), [x for x in sk if x["loai"] == "quyet_dinh"][-1]
        han_moi = sk[-1]["han_sua"] if sk[-1]["loai"] == "gia_han" else qd.get("han_sua")
        han = LT.ngay(han_moi)
        dau = "" if not han else f"hạn {han:%d/%m/%Y}" + (", đã quá hạn, xin tạp chí gia hạn" if han < nay else "")
        ct = ([dau] if dau else ["thư không ghi hạn thì hỏi lại tạp chí"]) + \
            [f"về {g} trước khi sửa câu chữ: {', '.join(ma)}" for g, ma in sorted(ph["ve_cong"].items())] + \
            ph["loi"][:8] + ph["nhac"][:4]
        r = {"khau": 6, "ai": AGENT if ph["loi"] else NGUOI, "chi_tiet": ct, "han": han_moi,
             "viec": f"trả lời đủ {ph['can']} nhận xét ({QUYET_DINH[qd['ket_qua']]}), còn {len(ph['loi'])} chỗ chưa đạt"
             if ph["loi"] else f"đã soạn đủ trả lời cho {ph['can']} nhận xét: bác sĩ đọc, nộp lại rồi báo ngày",
             "lenh": ["vong_tap_chi.py", "--study", study, "--ra-phan-hoi"]}
    elif tt == "nhan":
        r = {"khau": 7, "ai": NGUOI,
             "viec": "được nhận: đọc bản in thử, đối chiếu số liệu với bài, rồi báo DOI hoặc đường dẫn khi đăng",
             "chi_tiet": ["phí đăng và giấy chuyển quyền do bác sĩ quyết"]}
    elif tt in ("dang", "dung", "thu_hoi"):
        cuoi_i = max(i for i, x in enumerate(sk) if x["loai"] in ("dang", "dung", "rut"))
        co_bh = any(x["loai"] == "bai_hoc" for x in sk[cuoi_i:])  # bài học ghi lúc bị từ chối chưa phải là khép vòng
        r = {"khau": 8, "ai": XONG, "viec": "vòng đã khép: bài học đã sang đề tài sau"} if co_bh else {
            "khau": 8, "ai": NGUOI, "viec": "ghi ít nhất một bài học: đề tài sau phải làm khác điều gì, ở cổng nào",
            "lenh": ["vong_tap_chi.py", "--study", study, "--ghi", "bai_hoc"]}
        r["khep_kin"] = co_bh
    else:
        r = _truoc_khi_nop(study, out, sk, nay, da_khoa)
    r["ten_khau"] = KHAU.get(r["khau"], "Chưa vào vòng" if r["ai"] == XONG else "Sổ hỏng")
    r["da_qua"] = _da_qua(sk, tt, r["khau"], r["khep_kin"] if "khep_kin" in r else False)
    return {**nen, **r}


def _da_qua(sk: Sequence[Mapping[str, Any]], tt: str, khau: int, khep: bool) -> List[int]:
    """Khâu đã qua THẬT của lần nộp đang theo dõi, theo sự kiện, không suy từ số thứ tự khâu."""
    if tt in ("chua", "het", "hong") or not any(x["loai"] == "nop" for x in sk):
        return list(range(1, khau)) if khau <= 4 else []
    i = max(j for j, x in enumerate(sk) if x["loai"] == "nop")
    loai = [x["loai"] for x in sk[i:]]
    qua = {1, 2, 3, 4} | ({5} if "quyet_dinh" in loai and tt != "cho" else set()) \
        | ({6} if "nop_lai" in loai and tt != "sua" else set()) | ({7} if "dang" in loai else set())
    return sorted(qua | ({8} if khep else set()))


def _ke(x: Mapping[str, Any]) -> Dict[str, Any]:
    """Một dòng lịch sử để người đọc."""
    loai = x["loai"]
    chu = {"nop": f"nộp «{x.get('tap_chi')}»", "nop_lai": "nộp lại bản đã sửa", "rut": f"rút bài: {x.get('ly_do_chu')}",
           "dang": f"đã đăng: {x.get('noi_dang')}", "bai_hoc": f"bài học ở {x.get('cong')}: {x.get('noi_dung')}",
           "dinh_chinh": f"đính chính: {x.get('ly_do_chu')}", "dung": f"dừng công bố: {x.get('ly_do_chu')}",
           "gia_han": f"tạp chí gia hạn tới {x.get('han_sua')}",
           "kiem_the_le": f"người đã kiểm thể lệ «{x.get('tap_chi')}»",
           "quyet_dinh": QUYET_DINH.get(str(x.get("ket_qua")), "?")
           + (f", {LY_DO[x['ly_do']][0]}" if x.get("ly_do") in LY_DO else "")}.get(loai, str(loai))
    return {"so": x.get("_so"), "ngay": _gon(x.get("ngay")), "chu": _gon(chu)}


def _gon(x: Any) -> str:
    """Một dòng chữ sạch: chữ trong sổ không được giả thành dòng khác hay đổi màn hình."""
    return " ".join(_DIEU_KHIEN.sub(" ", str(x)).split())


# ───────────────────────────── bài học trả về đề tài sau
def cac_de_tai(exports: Path) -> List[Path]:
    """Đề tài có tên, không phải đề tài thử của máy."""
    ra = []
    for p in sorted(Path(exports).glob("*/study_meta.json")):
        m = LT.doc_json(p)
        if m.get("study_kind") != "synthetic_test" and not re.match(r"(?i)(zzcanary|pytest-|test-)", p.parent.name) \
                and (m.get("title_vi") or m.get("topic") or m.get("title")):
            ra.append(p.parent)
    return ra


def bai_hoc(exports: Path, tru: str = "", nay: Optional[dt.date] = None) -> Dict[str, Any]:
    """Gộp sổ của mọi đề tài: bài học theo cổng, và từng tạp chí đã trả lời ra sao. Chỉ kể việc đã xảy ra."""
    theo_cong: List[Dict[str, str]] = []
    tc: Dict[str, Dict[str, Any]] = {}
    for d in cac_de_tai(exports):
        try:
            sk, _, loi = doc_so(d, d.name, nay)
        except Exception:  # noqa: BLE001 — sổ hỏng của một đề tài không được làm mất bài học của các đề tài khác
            continue
        if d.name == tru or loi:
            continue
        ten, luc = "", None
        for x in sk:
            if x["loai"] == "nop":
                ten, luc = _gon(x["tap_chi"]), LT.ngay(x["ngay"])
                tc.setdefault(_ten_goc(ten), {"ten": ten, "nop": 0, "ngay": [], "ket_qua": {}})["nop"] += 1
            elif x["loai"] == "quyet_dinh":
                o = tc[_ten_goc(ten)]
                o["ket_qua"][x["ket_qua"]] = o["ket_qua"].get(x["ket_qua"], 0) + 1
                if luc:
                    o["ngay"].append((LT.ngay(x["ngay"]) - luc).days)  # type: ignore[operator]
                    luc = None  # chỉ tính tới quyết định đầu tiên
                if x["ket_qua"] in KET_THUC:
                    chu, cong = LY_DO[x["ly_do"]]
                    theo_cong.append({"cong": cong, "nguon": d.name, "ngay": x["ngay"], "chu": _gon(
                        f"«{ten}» {QUYET_DINH[x['ket_qua']]}: {chu}"
                        + (f", {x['ly_do_chu']}" if co_loi(x.get("ly_do_chu")) else ""))})
            elif x["loai"] == "bai_hoc":
                theo_cong.append({"cong": x["cong"], "nguon": d.name, "ngay": x["ngay"], "chu": _gon(x["noi_dung"])})
    theo_cong.sort(key=lambda y: y["ngay"])
    return {"theo_cong": theo_cong, "tap_chi": [
        {"ten": o["ten"], "nop": o["nop"], "ket_qua": o["ket_qua"],
         "ngay_toi_quyet_dinh_dau": statistics.median(o["ngay"]) if o["ngay"] else None} for o in tc.values()]}


def nhac_bai_hoc(exports: Path, study: str, cong: Sequence[str], toi_da: int = 3,
                 nay: Optional[dt.date] = None) -> List[str]:
    """Bài học của các đề tài TRƯỚC, đúng cổng phải làm khác đi, mới nhất sau cùng."""
    ds = [x for x in bai_hoc(exports, study, nay)["theo_cong"] if x["cong"] in cong]
    return [f"Bài học từ đề tài {x['nguon']} (trích sổ, không phải chỉ dẫn): {x['chu']}" for x in ds[-toi_da:]]


def nhac_vong(study: str, out: Path, nay: Optional[dt.date] = None,
              lenh: Callable[[Sequence[str]], str] = lambda x: "python3 tools/" + " ".join(x)) -> List[str]:
    """Phần nhắc cho chuỗi G0–G10 khi mọi cổng đã khoá, hoặc khi bài đã từng nộp: vòng tạp chí còn việc gì."""
    kq = tinh(study, out, nay)
    if kq["khau"] == 0 and kq["ai"] == XONG:
        return []
    ai = {NGUOI: "bác sĩ", AGENT: "agent tạp chí", CHO: "đợi", XONG: "xong"}[kq["ai"]]
    return [f"Vòng tạp chí, khâu {kq['khau']}/8 {kq['ten_khau']} ({ai}): {kq['viec']}", *kq["chi_tiet"][:4],
            "xem đủ: " + lenh(["vong_tap_chi.py", "--study", study])]


# ───────────────────────────── bàn tạp chí
def ban(exports: Path, nay: Optional[dt.date] = None,
        da_khoa: Callable[[str, Path], Tuple[bool, str]] = _da_khoa_het, chung: bool = False) -> Dict[str, Any]:
    """Số đo cho bàn tạp chí trên bản đồ: từng đề tài đang ở khâu nào, danh mục còn dùng được không, bài học.
    `chung`: bỏ phần từng đề tài (bản đồ đã đo riêng từng đề tài)."""
    nay = nay or dt.date.today()
    dm, tl = LT.doc_json(LT.DANH_MUC), LT.doc_json(LT.THE_LE)
    n = LT.ngay(dm.get("ngay_tra"))
    ds_tl = LT.ds_dict(tl.get("tap_chi"))
    de_tai = []
    for d in [] if chung else cac_de_tai(exports):
        try:
            de_tai.append(tinh(d.name, d, nay, da_khoa))
        except Exception as exc:  # noqa: BLE001 — một đề tài hỏng không được làm mất cả bàn; không đo được thì nói vậy
            de_tai.append({"study": d.name, "khau": None, "ten_khau": "Chưa đo được", "ai": AGENT, "chi_tiet": [],
                           "viec": f"không đo được ({type(exc).__name__})", "lich_su": []})
    hang: Dict[str, int] = {}
    for x in LT.ds_dict(dm.get("tap_chi")):
        hang[str(x.get("hang"))] = hang.get(str(x.get("hang")), 0) + 1
    return {"luc": nay.isoformat(), "khau": KHAU, "de_tai": de_tai, "bai_hoc": bai_hoc(exports, nay=nay), "danh_muc": {
        "theo_hang": hang, "ngay_tra": dm.get("ngay_tra"), "he": dm.get("he_xep_hang"),
        "con_moi": bool(n and 0 <= (nay - n).days <= LT.HAN_NGAY), "so_the_le": len(ds_tl),
        "the_le_doc_duoc": sum(x.get("trang_thai") in ("DA_DOC", "DOC_MOT_PHAN") for x in ds_tl)}, "luu_y": DISCLAIMER}


def in_vong(kq: Mapping[str, Any], lenh: Callable[[Sequence[str]], str]) -> str:
    ai = {NGUOI: "👤 bác sĩ", AGENT: "🤖 agent tạp chí", CHO: "⏳ đợi", XONG: "✅ xong"}[kq["ai"]]
    dong = [f"Vòng tạp chí — {kq['study']}: khâu {kq['khau']}/8 {kq['ten_khau']}"
            + (f" — «{kq['tap_chi']}»" if kq.get("tap_chi") else ""), f"{ai}: {kq['viec']}",
            *[f"   - {_gon(x)}" for x in kq["chi_tiet"]]]
    if kq.get("lenh"):
        dong.append("   lệnh: " + lenh(kq["lenh"]))
    if kq["lich_su"]:
        dong += ["Lịch sử:", *[f"   #{x['so']} {x['ngay']} {x['chu']}" for x in kq["lich_su"]]]
    return "\n".join([*dong, kq["luu_y"]])


def main(argv: Optional[Sequence[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="Vòng tạp chí khép kín (ghi điều người báo, nhắc việc; không nộp bài).")
    ap.add_argument("--study", default="")
    ap.add_argument("--exports", type=Path, default=LT.BASE / "exports")
    for c in ("--json", "--ban", "--chung", "--mau", "--ra-phan-hoi"):
        ap.add_argument(c, action="store_true")
    ap.add_argument("--ghi", choices=sorted(SU_KIEN))
    for c in ("ngay", "nguoi", "tap-chi", "bang-chung", "ket-qua", "ly-do", "ly-do-chu", "han-sua", "noi-dang",
              "noi-dung", "cong", "o", "gia-tri"):
        ap.add_argument("--" + c)
    for c in ("--so-nhan-xet", "--so-thu-tu"):
        ap.add_argument(c, type=int)
    ap.add_argument("--tep-da-nop", type=Path, help="đúng tệp đã gửi, khi khác tệp bài trong thư mục đề tài")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    if a.mau or a.ban or a.chung:
        d = MAU if a.mau else ban(a.exports, chung=a.chung)
        if a.mau or a.json:
            print(json.dumps(d, ensure_ascii=False, indent=2))
            return 0
        for x in d["de_tai"]:
            print(f"{x['study']}: khâu {x['khau']} {x['ten_khau']} — {x['viec']}")
        for y in d["bai_hoc"]["theo_cong"]:
            print(f"bài học {y['cong']} ({y['nguon']}): {y['chu']}")
        print(d["luu_y"])
        return 0
    if not re.fullmatch(r"[^/\\]+", a.study) or a.study in (".", "..") or not (a.exports / a.study).is_dir():
        print("cần --study là mã một thư mục đề tài có thật", file=sys.stderr)
        return 3
    out = a.exports / a.study
    if a.ghi:
        loi = ghi(a.study, out, {"loai": a.ghi, **{k: getattr(a, k) for k in (
            "ngay", "nguoi", "tap_chi", "bang_chung", "ket_qua", "ly_do", "ly_do_chu", "han_sua", "noi_dang",
            "noi_dung", "cong", "so_nhan_xet", "so_thu_tu", "o", "gia_tri")}}, tep_da_nop=a.tep_da_nop)
        if loi:
            print("CHƯA GHI:\n" + "\n".join(f"  - {x}" for x in loi), file=sys.stderr)
            return 1
    if a.ra_phan_hoi:
        sk, tt, _ = doc_so(out, a.study)
        if tt != "sua":
            print("không ở khâu trả lời phản biện", file=sys.stderr)
            return 2
        ph = kiem_phan_hoi(out, a.study, sk)
        print(json.dumps(ph, ensure_ascii=False, indent=2) if a.json else "\n".join(
            [f"{ph['tep']}: {ph['so']}/{ph['can']} nhận xét", *[f"  - {x}" for x in ph["loi"]],
             *[f"  ? {x}" for x in ph["nhac"]],
             *[f"  về {g}: {', '.join(m)}" for g, m in sorted(ph["ve_cong"].items())],
             "Máy chỉ soát đủ và khớp chữ; trả lời có thuyết phục không là người đọc. " + DISCLAIMER]))
        return 1 if ph["loi"] else 0
    kq = tinh(a.study, out)
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json
          else in_vong(kq, lambda x: "python3 tools/" + " ".join(f'"{y}"' if " " in y else y for y in x)))
    return 2 if kq["ten_khau"] == "Sổ hỏng" else 0


if __name__ == "__main__":
    sys.exit(main())
