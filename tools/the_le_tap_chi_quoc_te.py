#!/usr/bin/env python3
"""Yêu cầu của từng tạp chí quốc tế (Q1, Q2) và phép đo bản thảo tiếng Anh theo yêu cầu đó.

VÌ SAO (29/12/2026): bác sĩ muốn làm với tạp chí Q1 như đã làm với Tạp chí Y Dược Thực hành 175: đọc thể lệ ở nguồn,
ghi thành số đo được, rồi chấm bài theo đúng số đó. `the_le_tap_chi.py` lo tạp chí trong nước và bản gửi đi tiếng Việt;
bài quốc tế viết bằng tiếng Anh, đề mục và bản khai khác hẳn, nên có bộ đo riêng. Tên khoá số giữ như `GIOI_HAN`.

Cách làm: CHỈ ĐỌC. Số lấy ở `config/the_le_tap_chi_quoc_te.json`, mỗi số kèm câu trích của trang chính thức.
  • Tạp chí chưa đọc được thể lệ, hoặc đọc quá 90 ngày: CHƯA ĐO, không bao giờ là đạt.
  • Trang không nêu một mục thì ghi «trang không nêu», không lấy số của tạp chí khác điền vào.
  • Mục chỉ là khuyến nghị thì nhắc, không tính là lỗi.
  • Mỗi số đo có mức chắc chắn và mức có thể. Mức chắc chắn vượt trần là lỗi; chỉ mức có thể vượt trần (tài liệu không
    đánh số, chương không nhận ra, bảng không chú thích) thì ghi là không đo chắc, kết luận CHƯA ĐO.
  • Việc máy không đo được (bảng kiểm, thư gửi, bản khai trong hệ thống) in thành danh sách người kiểm.
Dùng:
  python3 tools/the_le_tap_chi_quoc_te.py --danh-sach
  python3 tools/the_le_tap_chi_quoc_te.py --tap-chi "PLOS ONE" [--loai tong_quan]
  python3 tools/the_le_tap_chi_quoc_te.py --tap-chi "PLOS ONE" --ban-thao <bài tiếng Anh .md> [--json]
Mã thoát: 0 phần máy đo được đều đúng · 1 có chỗ sai · 2 chưa đo được · 3 tham số sai. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from lo_trinh_cong_bo import DANH_MUC, HAN_NGAY, THE_LE, doc_json, ds_dict, ngay, ten_gon, tim_tap_chi  # noqa: E402

DAT_PHAN_DO, CO_LOI, CHUA_DO = "DAT_PHAN_DO", "CO_LOI", "CHUA_DO"
LOAI = ("nghien_cuu_goc", "tong_quan")
NHAN = {"so_tu": "Thân bài (từ)", "tom_tat": "Tóm tắt (từ)", "tom_tat_min": "Tóm tắt tối thiểu (từ)",
        "tu_khoa": "Từ khoá", "tu_khoa_min": "Từ khoá tối thiểu",
        "tieu_de_tu": "Tên bài (từ)", "tieu_de_ky_tu": "Tên bài (ký tự)", "bang": "Bảng", "hinh": "Hình",
        "bang_hinh": "Bảng và hình", "tltk": "Tài liệu tham khảo"}
DISCLAIMER = "Chỉ đo phần máy đọc được. Cần bác sĩ kiểm chứng."
_DE_MUC = re.compile(r"(?m)^(#{1,6})[ \t]+(.+?)[ \t#]*$")
#: số thứ tự đứng đầu đề mục: «1.», «2.1», «IV.», «A.»
_SO_THU_TU = re.compile(r"^(?:\d+(?:\.\d+)*[.)]?|[IVX]+[.)]|[A-Z][.)])\s+")
#: chương lõi và phần sau bài, để tách thân bài khỏi phần không tính từ
_THAN = re.compile(r"^(?:introduction|background|(?:(?:materials?|patients|subjects|participants) (?:and|&) )?methods?|"
                   r"results?|discussion|conclusions?|results and discussion|discussion/conclusion)$")
#: từ đây trở đi không còn là thân bài; đề mục lạ đứng trước đó vẫn tính vào thân bài
_CUOI = re.compile(r"^(?:references|bibliography|literature cited|declarations?|statements and declarations|"
                   r"appendix.*|abbreviations?|acknowledgements|funding|competing interests|data availability|"
                   r"author contributions|ethics|tables?|figures?|(?:table|figure) (?:legends?|captions?)|"
                   r"supplement.*|additional files?|end-?matter)$")
_TLTK = re.compile(r"^(?:references|bibliography|literature cited)$")
_SO_BH = r"(\d+|[IVX]+)\b"
#: `[^\S\n]` là khoảng trắng trong dòng, gồm cả khoảng trắng cứng của Word; `\s` nuốt cả xuống dòng nên chậm theo bình
#: phương số dòng trống
_CHU_THICH = re.compile(r"(?i)^[^\S\n]*(?:(?:\*{1,2}|_|!\[|#{1,6})[^\S\n]*(?:table|figure|fig\.?)\s+(?:\d+|[IVX]+)\b|"
                        r"(?:table|figure|fig\.?)\s+(?:\d+|[IVX]+)\s*[.:|])")
_BANG_HINH = re.compile(r"(?im)^[^\S\n]*(?:\*{1,2}|_|!\[|#{1,6})?[^\S\n]*(table|figure|fig\.?)\s+" + _SO_BH)
#: một bảng: dòng kẻ «|---|», khung «+---+», dòng kẻ rời của Pandoc, hoặc thẻ HTML
_KE_BANG = re.compile(r"(?mi)^[^\S\n]*\|?[^\S\n]*:?-{3,}:?[^\S\n]*\|(?:[-|:]|[^\S\n])*$|^[^\S\n]*\+=[=+]*\+[^\S\n]*$|"
                      r"^[^\S\n]*-{3,}(?:[^\S\n]+-{3,})+[^\S\n]*$|<table\b")
_ANH = re.compile(r"!\[|<img\b", re.I)
_PHU = re.compile(r"^(?:supplement.*|appendi.*|additional files?)$")
#: nhãn phần trong tóm tắt: in đậm, hoặc đứng đầu dòng kèm dấu hai chấm
_NHAN_TT = re.compile(r"(?m)^[^\S\n]*(?:\*\*([^*:]+):?\*\*|([A-Z][A-Za-z() ]{2,40}):)")
#: một tài liệu đánh số: «1.», «[1]», «\\[1\\]», «**1.**», «[^1]:», «1 Smith»
_MUC_TLTK = re.compile(r"(?m)^[ \t]*(?:[-*+][ \t]+)?\**\\?\[?\^?\d{1,3}\\?\]?[.):]?\**:?[ \t]+\S")
_GACH = re.compile(r"(?m)^[ \t]*[-*+][ \t]+\S")
_TU_KHOA = re.compile(r"(?im)^[ \t]*(?:#{1,6}[ \t]*)?\**[ \t]*"
                      r"key[ \t]?words?[ \t]*\**[ \t]*:?[ \t]*\**[ \t]*:?[ \t]*(.*)$")
_TOM_TAT = ("abstract", "synopsis", "summary")
#: cách gọi tương đương của đề mục và bản khai
_TUONG_DUONG = (("methods", "method", "materials and methods", "material and methods", "patients and methods",
                 "subjects and methods", "participants and methods"),
                ("conclusion", "conclusions"), ("objective", "objectives", "objective(s)", "aim", "aims"),
                ("results", "result"), ("introduction", "background"),
                ("funding", "financial disclosure statement", "funding statement", "funding support", "study funding",
                 "support statement", "funding information (if applicable)", "declaration of sources of funding"),
                ("competing interests", "conflict of interest", "conflicts of interest", "conflict of interests",
                 "declaration of conflicting interest", "transparency declarations", "disclosures", "disclosure"),
                ("data availability", "data availability statement", "data accessibility"),
                ("author contributions", "authors contributions", "authors' contributions", "contributorship"),
                ("acknowledgements", "acknowledgments", "acknowledgement"),
                ("ethics", "ethics and consent (if applicable)", "ethics approval and informed consent",
                 "ethical considerations", "ethics and other permissions", "statement of ethics", "ethical disclosure",
                 "ethics approval"))


def _chuan(t: str) -> str:
    """Tên đề mục để so: bỏ số thứ tự và dấu nháy; các cách gọi tương đương quy về một tên."""
    x = _SO_THU_TU.sub("", t.strip().strip("*").strip()).rstrip(":").replace("’", "'").casefold()
    return next((n[0] for n in _TUONG_DUONG if x in n), x)


def dem_tu(chu: str) -> int:
    """Số từ, bỏ bảng, chú thích bảng và hình, chú thích HTML, ký hiệu Markdown."""
    chu = re.sub(r"(?is)<!--.*?-->|<table\b.*?</table>|<[^<>]*>", " ", chu)
    dong = [d for d in chu.splitlines() if not re.match(r"\s*[|+]", d) and not _CHU_THICH.match(d)]
    return len([w for w in re.sub(r"[#*`>]", " ", "\n".join(dong)).split() if re.search(r"\w", w)])


def chuan_md(md: str) -> str:
    """Đưa các cách viết đề mục khác về «## …»: BOM, CRLF, tên bài ở khối YAML, gạch dưới dòng, in đậm cả dòng."""
    md = md.lstrip("\ufeff").replace("\r\n", "\n")
    yaml = re.match(r"---\n(.*?)\n(?:---|\.\.\.)\n", md, re.S)
    if yaml:
        ten = re.search(r"(?m)^title:\s*[\"']?(.+?)[\"']?\s*$", yaml.group(1))
        md = (f"# {ten.group(1)}\n\n" if ten else "") + md[yaml.end():]
    md = re.sub(r"(?m)^(\S[^\n|]*)\n=+[ \t]*$", r"# \1", md)
    md = re.sub(r"(?m)^(\S[^\n|]*)\n-+[ \t]*$", r"## \1", md)
    md = re.sub(r"(?m)^(#{1,6} .*?)\s*\{[^{}\n]*\}[ \t]*$", r"\1", md)
    return re.sub(r"(?m)^\*\*([^*\n]+)\*\*[ \t]*$",
                  lambda m: f"## {m.group(1)}" if _la_chuong(_chuan(m.group(1))) else m.group(0), md)


def _la_chuong(t: str) -> bool:
    return t in _TOM_TAT or bool(_THAN.match(t) or _TLTK.match(t) or _CUOI.match(t))


def tach(md: str) -> Tuple[str, List[Tuple[int, str, str]]]:
    """(tên bài, [(cấp, đề mục, chữ đứng ngay dưới)]). Tên bài là đề mục đầu tiên không phải chương hay tóm tắt."""
    vt = [(m.end(), len(m.group(1)), m.group(2).strip(), m.start()) for m in _DE_MUC.finditer(md)]
    muc = [(c, t, md[kt:(vt[i + 1][3] if i + 1 < len(vt) else len(md))]) for i, (kt, c, t, _b) in enumerate(vt)]
    la_ten = bool(muc) and not _la_chuong(_chuan(muc[0][1]))
    return (muc[0][1].strip("* "), muc[1:]) if la_ten else ("", muc)


def _gom(muc: Sequence[Tuple[int, str, str]], nhan: Any) -> Optional[str]:
    """Chữ của chương đầu tiên mà `nhan` nhận, kể cả các đề mục con; None khi không có."""
    for i, (cap, ten, chu) in enumerate(muc):
        if nhan(_chuan(ten)):
            ra = [chu]
            for c, t, x in muc[i + 1:]:
                if c <= cap:
                    break
                ra += [f"**{t}:**", x]
            return "\n".join(ra)
    return None


def _dem_tltk(chu: str) -> Tuple[int, int]:
    """(số chắc chắn, số có thể). Danh mục đánh số thì hai số bằng nhau; không đánh số thì chỉ ước theo dòng."""
    so = len(_MUC_TLTK.findall(chu))
    dong = [d for d in chu.splitlines() if re.search(r"\w", d) and not re.match(r"\*\*[^*]+:\*\*$", d.strip())]
    doan = [x for x in re.split(r"\n\s*\n", chu) if re.search(r"\w", x)]
    gach = len(_GACH.findall(chu))
    return so, so if so and so >= max(gach, len(doan) // 2) else max(so, gach, len(dong))


def _tu_khoa(md: str) -> Optional[int]:
    kw = _TU_KHOA.search(md)
    if not kw:
        return None
    dong = [kw.group(1), *md[kw.end():].split("\n#", 1)[0].splitlines()]
    dau = next((i for i, d in enumerate(dong) if re.search(r"\w", d)), None)
    if dau is None:
        return None
    if _GACH.match(dong[dau]):
        return len(_GACH.findall("\n".join(dong[dau:]).split("\n\n", 1)[0]))
    return len([x for x in re.split(r"[;,·•|]", dong[dau].strip("* .")) if re.search(r"\w", x)]) or None


def do_bai(md: str) -> Dict[str, Any]:
    """Các số đo của bản thảo tiếng Anh. Mỗi khoá là mức chắc chắn (None khi không thấy phần đó trong bài); `cao` giữ
    mức có thể ở những khoá không đo chắc."""
    md = chuan_md(md)
    ten, muc = tach(md)
    ten_muc = [_chuan(t) for _c, t, _x in muc]
    cao: Dict[str, float] = {}
    tom_tat = _gom(muc, lambda t: t in _TOM_TAT)
    tom = _TU_KHOA.sub("", tom_tat) if tom_tat is not None else None
    so_tom = dem_tu(tom) if tom is not None else None
    if so_tom == 0:
        cao["tom_tat"] = float("inf")  # có đề mục tóm tắt mà không thấy chữ: phần nằm ở đề mục cùng cấp
    tltk = _gom(muc, lambda t: bool(_TLTK.match(t)))
    so_tltk = None
    if tltk is not None:
        so_tltk, cao["tltk"] = _dem_tltk(tltk)

    than, trong = 0, False
    chuong = [c for (c, _t, _x), t in zip(muc, ten_muc) if _THAN.match(t)]
    cap = min(chuong, default=0)
    for (c, t, x), t2 in zip(muc, ten_muc):
        if cap and c <= cap:
            trong = bool(_THAN.match(t2)) or (trong and not _CUOI.match(t2))
        if trong:
            than += dem_tu(x) + (dem_tu(t) if c > cap else 0)
    loi_chuong = {"introduction", "methods", "results", "discussion"} & (
        set(ten_muc) | ({"results", "discussion"} if "results and discussion" in ten_muc else set()))
    if len(loi_chuong) < 3:
        cao["so_tu"] = max(than, dem_tu(_DE_MUC.sub("", md)) - (so_tom or 0) - (dem_tu(tltk) if tltk else 0))

    # bảng, hình: chỉ đếm phần chính, không đếm tài liệu bổ sung
    phu = next((m.start() for m in _DE_MUC.finditer(md) if _PHU.match(_chuan(m.group(2)))), len(md))
    chinh = md[:phu]
    dem = {loai: len({n.upper() for k, n in _BANG_HINH.findall(chinh) if k.lower().startswith(dau)})
           for loai, dau in (("bang", "tab"), ("hinh", "fig"))}
    cao["bang"] = max(dem["bang"], len(_KE_BANG.findall(chinh)))
    cao["hinh"] = max(dem["hinh"], len(_ANH.findall(chinh)))
    for k in ("bang", "hinh"):
        dem[k] = dem[k] or int(cao[k])
    cao["bang_hinh"] = cao["bang"] + cao["hinh"]
    return {"tieu_de": ten, "tieu_de_tu": dem_tu(ten) if ten else None, "tieu_de_ky_tu": len(ten) if ten else None,
            "tom_tat": so_tom, "tu_khoa": _tu_khoa(md), "so_tu": than if than or "so_tu" in cao else None, **dem,
            "bang_hinh": dem["bang"] + dem["hinh"], "tltk": so_tltk, "tltk_tu": dem_tu(tltk) if tltk else 0,
            "de_muc": ten_muc, "tom_tat_nhan": [_chuan(a or b) for a, b in _NHAN_TT.findall(tom or "")],
            "o_trong": len(re.findall(r"\[(?:CẦN|TODO|TBD|XX+)[^\]]*\]", md)), "cao": cao}


def gioi_han(ho_so: Mapping[str, Any], loai: str = "nghien_cuu_goc") -> Dict[str, Any]:
    """Giới hạn cho một loại bài. Tổng quan dùng số riêng của nó; số của bài gốc chỉ dùng khi trang nói áp cả hai."""
    goc = dict(ho_so.get("nghien_cuu_goc") or {})
    if loai == "nghien_cuu_goc":
        return goc
    rieng = dict(ho_so.get("tong_quan") or {})
    ra = {**goc, **rieng} if ho_so.get("tong_quan_theo_goc") else rieng
    return {k: v for k, v in ra.items() if k in rieng or f"tong_quan.{k}" not in (ho_so.get("khong_gioi_han") or [])}


def do_theo(ho_so: Optional[Mapping[str, Any]], md: str, loai: str = "nghien_cuu_goc",
            hom_nay: Optional[dt.date] = None) -> Dict[str, Any]:
    ket: Dict[str, Any] = {"loai": loai, "loi": [], "nhac": [], "khong_neu": [], "nguoi_kiem": [], "so_do": {},
                           "luu_y": DISCLAIMER}
    if not ho_so:
        return {**ket, "ket_luan": CHUA_DO, "ly_do": "tạp chí chưa có trong hồ sơ thể lệ"}
    ket["tap_chi"] = ho_so.get("ten")
    if ho_so.get("trang_thai") not in ("DA_DOC", "DOC_MOT_PHAN"):
        return {**ket, "ket_luan": CHUA_DO, "ly_do": ho_so.get("ly_do") or "chưa đọc được thể lệ ở trang chính thức"}
    n = ngay(ho_so.get("ngay_doc"))
    if n is None or not 0 <= ((hom_nay or dt.date.today()) - n).days <= HAN_NGAY:
        return {**ket, "ket_luan": CHUA_DO, "ly_do": f"thể lệ đọc quá {HAN_NGAY} ngày hoặc không rõ ngày, đọc lại"}
    gh, so = gioi_han(ho_so, loai), do_bai(md)
    ket["so_do"], loi, nhac = so, ket["loi"], ket["nhac"]
    ket["nguoi_kiem"] = list(ho_so.get("nguoi_kiem") or [])
    mem = set(ho_so.get("khuyen_nghi") or [])
    khong_gh = {x.split(".")[-1] for x in ho_so.get("khong_gioi_han") or []
                if x.startswith("tong_quan.") == (loai == "tong_quan")}
    ngo: List[str] = []
    for k, nhan in NHAN.items():
        if k.endswith("_min"):
            co_min = so[k[:-4]]
            if gh.get(k) and k[:-4] not in so["cao"] and (co_min or 0) < gh[k]:
                loi.append(f"{nhan}: {co_min or 0}, cần ít nhất {gh[k]}")
            continue
        tran, co = gh.get(k), so.get(k)
        if tran is None:
            if k not in khong_gh:
                ket["khong_neu"].append(nhan)
            continue
        if co is None:
            loi.append(f"{nhan}: không tìm thấy trong bài") if k != "tu_khoa" else nhac.append(f"{nhan}: bài chưa có")
            continue
        cong = so["tltk_tu"] if k == "so_tu" and ho_so.get("so_tu_ca_tltk") else 0
        co, tren = co + cong, so["cao"].get(k, co) + cong
        muc_do = "khuyến nghị" if k in mem else "tối đa"
        if co > tran:
            (nhac if k in mem else loi).append(f"{nhan}: {co}, {muc_do} {tran}")
        elif tren > tran:
            chu_tren = "chưa đếm được" if tren == float("inf") else f"có thể tới {tren}"
            (nhac if k in mem else ngo).append(f"{nhan}: không đo chắc, {chu_tren}, {muc_do} {tran}")
    tuy_chon = {_chuan(x) for x in ho_so.get("tuy_chon") or []}
    for k, noi, ten in (("de_muc", so["de_muc"], "Thiếu đề mục"),
                        ("tom_tat_phan", so["tom_tat_nhan"], "Tóm tắt thiếu phần")):
        co_muc = set(noi) | ({"results", "discussion"} if "results and discussion" in noi else set()) | tuy_chon
        thieu = [x for x in gh.get(k) or [] if not {_chuan(y) for y in x.split("/")} & co_muc]
        if thieu:
            (nhac if k in mem else loi).append(f"{ten}: {', '.join(thieu)}")
    thieu = [x for x in ho_so.get("tuyen_bo") or [] if _chuan(x) not in so["de_muc"]]
    if thieu:
        nhac.append("Chưa thấy đề mục bản khai: " + ", ".join(thieu) + " (có nơi khai trong hệ thống nộp bài)")
    if so["o_trong"]:
        loi.append(f"Còn {so['o_trong']} ô chờ điền")
    if loi:
        ket["nhac"] = nhac + ngo
        return {**ket, "ket_luan": CO_LOI}
    if ngo:
        ket["nhac"] = nhac + ngo
        return {**ket, "ket_luan": CHUA_DO, "ly_do": "có mục không đo chắc, người xem lại"}
    if ho_so["trang_thai"] == "DOC_MOT_PHAN" or not any(gh.get(k) for k in ("so_tu", "tom_tat", "tltk", "bang_hinh")):
        return {**ket, "ket_luan": CHUA_DO, "ly_do": "thể lệ mới đọc một phần, hoặc không có số nào cho loại bài này"}
    return {**ket, "ket_luan": DAT_PHAN_DO}


def in_ho_so(ho_so: Mapping[str, Any], loai: str = "nghien_cuu_goc") -> str:
    if ho_so.get("trang_thai") == "CHUA_DOC_DUOC":
        return "\n".join([f"⚪ {ho_so['ten']}: chưa đọc được thể lệ. {ho_so.get('ly_do', '')}",
                          f"  Trang cần mở tay: {ho_so.get('nguon')}", DISCLAIMER])
    gh, trich = gioi_han(ho_so, loai), ho_so.get("trich") or {}
    dong = [f"{ho_so['ten']} — đọc {ho_so['ngay_doc']}, {ho_so['trang_thai']}", f"  Nguồn: {ho_so['nguon']}"]
    for k, nhan in NHAN.items():
        if gh.get(k):
            cau = trich.get(k if loai == "nghien_cuu_goc" else f"tong_quan.{k}") or trich.get(k, "")
            dong.append(f"  {nhan}: {gh[k]}" + (" (khuyến nghị)" if k in (ho_so.get("khuyen_nghi") or []) else "")
                        + f" — “{cau}”")
    khong = [NHAN[k] for k in NHAN if not gh.get(k) and not k.endswith("_min")]
    if khong:
        dong.append("  Trang không nêu hoặc không giới hạn: " + ", ".join(khong))
    for k, nhan in (("tom_tat_phan", "Phần của tóm tắt"), ("de_muc", "Đề mục")):
        if gh.get(k):
            dong.append(f"  {nhan}: {', '.join(gh[k])}")
    dong.append("  Bản khai: " + (", ".join(ho_so.get("tuyen_bo") or []) or "trang không nêu"))
    dong += ["  Người kiểm:", *(f"    - {x}" for x in ho_so.get("nguoi_kiem") or [])]
    if ho_so.get("ghi_chu"):
        dong.append(f"  Ghi chú: {ho_so['ghi_chu']}")
    return "\n".join([*dong, DISCLAIMER])


def in_ket_qua(kq: Mapping[str, Any]) -> str:
    dau = {DAT_PHAN_DO: "🟢 phần máy đo được đều đúng", CO_LOI: "🔴 có chỗ phải sửa", CHUA_DO: "⚪ chưa đo được"}
    dong = [f"{kq.get('tap_chi', '?')}: {dau[kq['ket_luan']]}" + (f" ({kq['ly_do']})" if kq.get("ly_do") else "")]
    dong += [f"  🔴 {x}" for x in kq["loi"]] + [f"  🟡 {x}" for x in kq["nhac"]]
    if kq["khong_neu"]:
        dong.append("  — Trang không nêu: " + ", ".join(kq["khong_neu"]))
    if kq["nguoi_kiem"]:
        dong += [f"  Còn {len(kq['nguoi_kiem'])} việc người kiểm:", *(f"    - {x}" for x in kq["nguoi_kiem"])]
    return "\n".join([*dong, kq["luu_y"]])


def main(argv: Optional[Sequence[str]] = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description="Thể lệ tạp chí quốc tế và phép đo bản thảo tiếng Anh (chỉ đọc).")
    ap.add_argument("--danh-sach", action="store_true")
    ap.add_argument("--tap-chi", default="")
    ap.add_argument("--loai", default=LOAI[0], choices=LOAI)
    ap.add_argument("--ban-thao", type=Path)
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    ds = ds_dict(doc_json(THE_LE).get("tap_chi"))
    if not ds:
        print("không đọc được hồ sơ thể lệ", file=sys.stderr)
        return 2
    hang = {ten_gon(x.get("ten")): x.get("hang") for x in ds_dict(doc_json(DANH_MUC).get("tap_chi"))}
    if a.danh_sach:
        for x in ds:
            print(f"  {hang.get(ten_gon(x['ten']), '?')} | {x['ten']} | {x['trang_thai']} | {x.get('ly_do', '')}")
        print(DISCLAIMER)
        return 0
    if not a.tap_chi:
        print("cần --danh-sach hoặc --tap-chi", file=sys.stderr)
        return 3
    dm = tim_tap_chi(doc_json(DANH_MUC).get("tap_chi"), a.tap_chi) or {"ten": a.tap_chi}
    ho_so = tim_tap_chi(ds, dm.get("ten"))
    if a.ban_thao is None:
        if not ho_so:
            print("tạp chí chưa có trong hồ sơ thể lệ", file=sys.stderr)
            return 2
        print(json.dumps(ho_so, ensure_ascii=False, indent=2) if a.json else in_ho_so(ho_so, a.loai))
        return 2 if ho_so["trang_thai"] == "CHUA_DOC_DUOC" else 0
    try:
        md = a.ban_thao.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        print(f"không đọc được bản thảo: {a.ban_thao}", file=sys.stderr)
        return 3
    kq = do_theo(ho_so, md, a.loai)
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else in_ket_qua(kq))
    return {DAT_PHAN_DO: 0, CO_LOI: 1, CHUA_DO: 2}[kq["ket_luan"]]


if __name__ == "__main__":
    sys.exit(main())
