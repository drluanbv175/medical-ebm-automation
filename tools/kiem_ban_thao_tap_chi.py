#!/usr/bin/env python3
"""Kiểm bản thảo gửi tạp chí theo thể lệ — đo bằng máy, lặp lại được.

Vì sao (19/11/2026): gói nộp Tạp chí Y Dược Thực hành 175 của đề tài BTM do agent soạn có bảng kiểm đếm tay; số trang
ghi «chưa đo được bằng máy». Đo bằng Word thật thì bản thảo 15 trang trong khi thể lệ cho tối đa 10 trang kể cả tài liệu
tham khảo. Cùng lượt rà còn lộ: từ khoá phân cách bằng dấu chấm phẩy (thể lệ: dấu phẩy), nhãn «BẢN NHÁP AI» và ghi chú
cho tác giả nằm ngay trong bản thảo (bác sĩ 17/11/2026: văn bản người đọc không mang dấu vết máy).

Dùng:
    python3 tools/kiem_ban_thao_tap_chi.py <bản thảo .md> --tap-chi "Tạp chí Y Dược Thực hành 175"
        [--docx <bản .docx>] [--dem-trang] [--nop] [--json]

Đo: tổng số từ, tiêu đề, tóm tắt tiếng Việt và tiếng Anh, từ khoá (số lượng, dấu phân cách), số tài liệu tham khảo,
số bảng, số hình, kiểu trích dẫn gộp «[4, 5]», trích dẫn đặt ở Kết quả/Kết luận/Khuyến nghị, dấu vết soạn thảo/máy
(luật K8 dùng chung với đề cương nộp Hội đồng), ô «[CẦN…]» còn chờ điền, điền sai kiểu (K22 — chốt chung
`quet_dien_sai_kieu.py`).
Số trang chỉ đo khi có `--dem-trang` + `--docx` trên macOS có Microsoft Word; không đo được thì ghi «chưa đo» — KHÔNG
BAO GIỜ tính là đạt.

`--nop`: bản sắp nộp — ô «[CẦN…]» còn lại tính là vi phạm (khi chưa có số liệu thì bỏ cờ này).

K18 (22/11/2026, bác sĩ: mọi khâu tới «Viết báo cáo & công bố kết quả» phải đạt TỪNG MỤC chuẩn quốc tế và Việt Nam, cho
mọi thiết kế; không đạt thì loại bỏ): đối chiếu bản thảo với từng mục chuẩn báo cáo theo thiết kế (STROBE/RECORD/CROSS,
CONSORT 2025, STARD, TRIPOD+AI…, chuẩn Việt Nam) bằng `kiem_chuan_de_cuong_theo_muc.doi_chieu(che_do="ban_thao")` —
chi tiết ở `tieu_chi_ban_thao.py`. Mục thiếu ⇒ vi phạm. Bản thảo CHƯA CÓ SỐ LIỆU (còn ô [CẦN…], không `--nop`): chỉ chấm
mục phương pháp và cấu trúc; mục kết quả/bàn luận báo «chưa đo được» (ghi chú) — KHÔNG BAO GIỜ là đạt. BÀI BÁO GIAO THỨC
(tên tệp/tiêu đề có «giao thức», hoặc `--giao-thuc`) dùng tiêu chí ĐỀ CƯƠNG của K17, theo chương IMRAD. Thiết kế lấy
từ `study_meta.json` (gate_params.G1.design) ở thư mục đề tài chứa bản thảo, hoặc `--thiet-ke`; không xác định được ⇒
ghi chú «chưa đo», riêng `--nop` là vi phạm.

Mã thoát: 0 mọi giới hạn đo được đều đạt · 1 có vi phạm · 2 không đọc được tệp hoặc tạp chí chưa khai giới hạn.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import uuid
from pathlib import Path
from typing import Dict, List, Optional

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import cap_trich_dan as CTD  # noqa: E402
import kiem_chuan_de_cuong_theo_muc as KCM  # noqa: E402
import kiem_de_cuong_nop_hoi_dong as K  # noqa: E402
import the_le_tap_chi as TL  # noqa: E402
import tieu_chi_ban_thao as TCB  # noqa: E402
from the_le_tap_chi import GIOI_HAN, dem_tu  # noqa: E402, F401 — một nguồn thể lệ cho khâu làm và khâu đo

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

_CAN_RE = re.compile(r"\[CẦN[^\]]*\]")
#: tóm tắt tiếng Anh: dấu chấm thập phân là đúng
TOM_TAT_ANH = re.compile(r"^#{1,2} ABSTRACT[^\n]*\n(?:(?!#{1,2} )[^\n]*\n?)*", re.M)
_DE_MUC_RE = re.compile(r"(?m)^(#{1,6})\s+(.+?)\s*$")
_TRICH_GOP_RE = re.compile(r"\[\d+\s*(?:[,;–-]\s*\d+)+\]")
_TRICH_RE = re.compile(r"\[\d+(?:,\s*\d+)?\]")
#: một mục của danh mục TLTK: «[1] …» (Vancouver ngoặc vuông), «1. …» (danh sách đánh số), «- [V1] …» (văn bản pháp quy)
_MUC_TLTK_RE = re.compile(r"(?m)^[ \t]*(?:[-*][ \t]+)?(?:\[[A-Za-zĐđ]{0,3}\d+\]|\d+\.)[ \t]")
_TLTK_DE_MUC_RE = re.compile(r"(?m)^#{1,6}\s+(?:\d+\.\s*)?(?:TÀI LIỆU THAM KHẢO|REFERENCES)\b")


def _cap_chuong(md: str) -> int:
    """Cấp đề mục của CHƯƠNG (TÓM TẮT, ĐẶT VẤN ĐỀ, … TÀI LIỆU THAM KHẢO), xác định đúng như K18
    (`tieu_chi_ban_thao.tach_ban_thao`): cấp có nhiều chương IMRAD lõi khác nhau nhất. 0 = không nhận ra chương nào.

    Vì sao (22/11/2026): bản cũ của `_muc` chỉ tách đề mục `##`; bài báo giao thức C1a dùng `#` cho chương
    («# TÓM TẮT», «# 1. ĐẶT VẤN ĐỀ», «# TÀI LIỆU THAM KHẢO») nên bị báo «Thiếu mục TÓM TẮT/ABSTRACT» và đếm TLTK = 0."""
    return TCB.tach_ban_thao(md, nghiem=False).cap_chuong


def _muc(md: str) -> Dict[str, str]:
    """Tách văn bản theo đề mục cấp CHƯƠNG (`_cap_chuong`; không nhận ra chương ⇒ `##` như trước) — khoá là đề mục viết
    hoa, bỏ số thứ tự đầu. Một chương kéo tới đề mục kế tiếp cùng cấp hoặc cấp trên."""
    cap = _cap_chuong(md) or 2
    ra: Dict[str, str] = {}
    vi_tri = [(m.start(), m.end(), len(m.group(1)), m.group(2)) for m in _DE_MUC_RE.finditer(md)]
    for i, (_bd, kt, c, ten) in enumerate(vi_tri):
        if c != cap:
            continue
        ket = next((v[0] for v in vi_tri[i + 1:] if v[2] <= cap), len(md))
        khoa = re.sub(r"^\d+\.\s*", "", ten).strip().upper()
        ra[khoa] = md[kt:ket]
    return ra


def _tieu_de(md: str) -> str:
    """Tên bài: đề mục đầu tiên đứng TRƯỚC chương đầu tiên mà khác cấp chương (bài báo giao thức C1a: «# GIAO THỨC
    NGHIÊN CỨU» là nhãn loại bài ở cấp chương, tên bài là «## Đánh giá … giao thức nghiên cứu cắt ngang có phân
    tích»). Không nhận ra chương ⇒ đề mục `#` đầu tiên như trước."""
    cap = _cap_chuong(md)
    de_muc = [(len(m.group(1)), m.group(2)) for m in _DE_MUC_RE.finditer(md)]
    if not cap:
        return next((t for c, t in de_muc if c == 1), "")
    truoc: List[tuple] = []
    for c, ten in de_muc:
        if c == cap and TCB.khoa_imrad(ten):
            break
        truoc.append((c, ten))
    return next((t for c, t in truoc if c != cap), truoc[0][1] if truoc else "")


def _tom_tat(phan: str) -> str:
    return "\n".join(d for d in phan.splitlines()
                     if not re.match(r"\s*\*\*(?:Từ khoá|Từ khóa|Keywords?)\s*:", d, re.IGNORECASE))


def _tu_khoa(phan: str) -> Optional[str]:
    m = re.search(r"(?m)^\s*\*\*(?:Từ khoá|Từ khóa|Keywords?)\s*:\*\*\s*(.+)$", phan, re.IGNORECASE)
    return m.group(1).strip().rstrip(".") if m else None


#: nhãn được nhận cho bốn phần của tóm tắt, theo thứ tự
_NHAN_BON_PHAN = {
    "TÓM TẮT": (r"Đặt vấn đề|Giới thiệu|Mở đầu|Mục tiêu", r"(?:Đối tượng và )?[Pp]hương pháp", r"Kết quả", r"Kết luận"),
    "ABSTRACT": (r"Background|Introduction|Objectives?|Aims?",
                 r"(?:Subjects and |Materials and |Patients and )?[Mm]ethods?", r"Results?", r"Conclusions?")}
_NGAY = re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{1,2}/\d{4}\b|\btháng \d{1,2}\b|\b(?:\d{1,2} )?(?:January|February|"
                   r"March|April|May|June|July|August|September|October|November|December)(?: \d{1,2}\b,?)?(?: \d{4})?|"
                   r"\b(?:19|20)\d{2}\b")


def so_trong_tom_tat(chu: str, tieng_viet: bool) -> set:
    """Các con số của một bản tóm tắt, cùng dạng cho hai ngôn ngữ («6.008» và «6,008» là 6008; «48,6» là 48.6). Bỏ ngày
    tháng, mã đăng ký và số đếm dưới 10 (bản tiếng Anh viết bằng chữ)."""
    chu = _NGAY.sub(" ", chu)
    nghin, thap_phan = (".", ",") if tieng_viet else (",", ".")
    ra = set()
    for x in re.findall(r"(?<![\w.,-])[−-]?\d[\d.,]*", chu):
        x = x.strip(".,").lstrip("−-")
        if re.fullmatch(rf"\d{{1,3}}(?:{re.escape(nghin)}\d{{3}})+(?:{re.escape(thap_phan)}\d+)?", x):
            x = x.replace(nghin, "")
        x = x.replace(thap_phan, ".")
        if "." in x or len(x) > 1:
            ra.add(x)
    return ra


def _so_sanh_song_ngu(vi: str, en: str, than: str) -> List[str]:
    """Hai bản tóm tắt phải cùng số liệu, và mọi số phải có trong thân bài."""
    a, b, c = so_trong_tom_tat(vi, True), so_trong_tom_tat(en, False), so_trong_tom_tat(than, True)
    ra = [f"{ten}: {', '.join(sorted(ds)[:8])}" for ten, ds in (
        ("Số chỉ có ở tóm tắt tiếng Việt", a - b if en else set()),
        ("Số chỉ có ở tóm tắt tiếng Anh", b - a if vi else set()),
        ("Số ở tóm tắt mà thân bài không có", (a | b) - c if than else set())) if ds]
    if TL._CHU_VIET.search(en):
        ra.append("ABSTRACT còn chữ tiếng Việt")
    return ra


def _than_ngoai_tom_tat(muc: Dict[str, str]) -> str:
    return "\n".join(v for k, v in muc.items() if not k.startswith(("TÓM TẮT", "ABSTRACT", "TÀI LIỆU THAM KHẢO",
                                                                    "REFERENCES")))


def loi_so_tom_tat(md: str) -> List[str]:
    """Số ở Tóm tắt mà thân bài không có — đo được với mọi tạp chí."""
    muc = _muc(md)
    tt = _CAN_RE.sub("", _tom_tat(next((v for k, v in muc.items() if k.startswith("TÓM TẮT")), "")))
    return _so_sanh_song_ngu(tt.strip("- \n"), "", _than_ngoai_tom_tat(muc))


def do_the_le(md: str, gh: Dict) -> Dict:
    """Đo bài theo thể lệ: {"so_do", "vi_pham"}. Phần bổ sung và bảng kiểm gửi ở tệp riêng không tính vào giới hạn."""
    if gh.get("bo_sung_rieng"):
        md = TL.phan_chinh(md)
    muc = _muc(md)
    muc = {"TÓM TẮT" if k == "TÓM TẮT CÓ CẤU TRÚC" else k: v for k, v in muc.items()}
    vi_pham: List[str] = []
    so: Dict[str, object] = {}

    tieu_de = _tieu_de(md)
    so["tieu_de"] = dem_tu(tieu_de)
    if so["tieu_de"] > gh["tieu_de"]:
        vi_pham.append(f"Tiêu đề {so['tieu_de']} từ > {gh['tieu_de']}")
    if tieu_de and tieu_de != TL.chu_hoa(tieu_de):
        vi_pham.append("Tiêu đề chưa in hoa")

    tom_tat = {}
    for khoa, nhan in (("TÓM TẮT", "tom_tat_vi"), ("ABSTRACT", "tom_tat_en")):
        phan = muc.get(khoa)
        if phan is None:
            vi_pham.append(f"Thiếu mục {khoa}")
            continue
        chu = _tom_tat(phan)
        tom_tat[khoa] = _CAN_RE.sub("", chu)
        so[nhan] = dem_tu(_CAN_RE.sub("X", chu))
        if so[nhan] > gh["tom_tat"]:
            vi_pham.append(f"{khoa} {so[nhan]} từ > {gh['tom_tat']}")
        nhan_co = re.findall(r"(?m)^\*\*([^*:]+):\*\*", chu)
        if gh.get("bon_phan") and nhan_co and not (len(nhan_co) == 4 and all(
                re.match(mau, x) for mau, x in zip(_NHAN_BON_PHAN[khoa], nhan_co))):
            vi_pham.append(f"{khoa} có {len(nhan_co)} phần ({', '.join(nhan_co[:5])}) — thể lệ: bốn phần")
        tk = _tu_khoa(phan)
        if tk is None:
            vi_pham.append(f"{khoa}: thiếu dòng từ khoá")
            continue
        if gh["phan_cach_tu_khoa"] == "," and ";" in tk:
            vi_pham.append(f"{khoa}: từ khoá phân cách bằng dấu chấm phẩy — thể lệ yêu cầu dấu phẩy")
        n_tk = len([x for x in re.split(r"[;,]", _CAN_RE.sub("", tk)) if x.strip()])
        so[nhan + "_tu_khoa"] = n_tk
        if n_tk > gh["tu_khoa"]:
            vi_pham.append(f"{khoa}: {n_tk} từ khoá > {gh['tu_khoa']}")
    vi_pham += _so_sanh_song_ngu(*(tom_tat.get(k, "").strip("- \n") for k in ("TÓM TẮT", "ABSTRACT")),
                                 _than_ngoai_tom_tat(muc))

    tltk = next((v for k, v in muc.items() if k.startswith("TÀI LIỆU THAM KHẢO") or k == "REFERENCES"), "")
    so["tltk"] = len(_MUC_TLTK_RE.findall(tltk))
    if so["tltk"] > gh["tltk"]:
        vi_pham.append(f"{so['tltk']} tài liệu tham khảo > {gh['tltk']}")
    so["bang"] = len(set(re.findall(r"(?m)^\*{1,2}Bảng\s+(\d+)\.", md)))
    so["hinh"] = len(set(re.findall(r"(?m)^(?:\*\*|!\[)((?:Hình|Biểu đồ)\s+\d+)\.", md)))
    for khoa in ("bang", "hinh"):
        if so[khoa] > gh[khoa]:
            vi_pham.append(f"{so[khoa]} {'bảng' if khoa == 'bang' else 'hình'} > {gh[khoa]}")

    chinh = _TLTK_DE_MUC_RE.split(md, maxsplit=1)[0]
    gop = sorted({m[0] for m in CTD.tim_dau_trich(_TRICH_GOP_RE, chinh)})
    if gop:
        vi_pham.append(f"Trích dẫn gộp trong một ngoặc ({', '.join(gop[:5])}) — thể lệ: mỗi số một ngoặc «[4],[5]»")
    for khoa, phan in muc.items():
        if any(khoa.startswith(c) for c in gh["khong_trich_dan_o"]):
            co = [m[0] for m in CTD.tim_dau_trich(_TRICH_RE, _CAN_RE.sub("", phan))]
            if co:
                vi_pham.append(f"Có trích dẫn ở mục {khoa} ({', '.join(co[:3])}) — thể lệ không đặt trích dẫn ở đây")
    so["so_tu"] = dem_tu(md)
    if so["so_tu"] > gh["so_tu"]:
        dai = sorted(((dem_tu(v), k) for k, v in muc.items()), reverse=True)[:2]
        vi_pham.append(f"Tổng {so['so_tu']} từ > {gh['so_tu']} (ước theo Markdown; đo lại bằng Word); dài nhất: "
                       + ", ".join(f"{k.capitalize()} {n} từ" for n, k in dai))
    return {"so_do": so, "vi_pham": vi_pham}


def do_ban_thao(md: str, gh: Dict, giao_thuc: bool = False) -> Dict:
    """Đo mọi chỉ số đọc được từ Markdown; trả dict có danh sách vi phạm và ghi chú."""
    kq = do_the_le(md, gh)
    so, vi_pham, ghi_chu = kq["so_do"], kq["vi_pham"], []

    khong_o = _CAN_RE.sub("", md)
    k8 = K.loi_k8(khong_o)
    if k8:
        vi_pham.extend(k8)
    # K10 (bác sĩ 20/11/2026): số liệu ở đặt vấn đề/bàn luận phải tự mang trích dẫn — ô [CẦN…] chờ kết quả thật đã bỏ.
    # Bài đã có kết quả thì số liệu của chính bài không cần trích dẫn (26/12/2026); bài báo giao thức chưa có kết quả.
    bai_bao = not giao_thuc and TCB.co_so_lieu_tu_dong(md)
    vi_pham.extend(K.loi_k10(khong_o, bai_bao))
    # K11 (bác sĩ 20/11/2026): chuẩn trình bày tiếng Việt — số, ngày, ngoặc kép, chữ viết tắt… như đề cương nộp.
    vi_pham.extend(K.loi_k11(khong_o))
    # K15 (21/11/2026): khẳng định mơ hồ không nguồn ở đặt vấn đề/bàn luận (K16 phạm vi tìm chạy ở `kiem`).
    vi_pham.extend(K.loi_k15(khong_o, bai_bao))
    # K22 (23/11/2026): điền sai kiểu — chốt chung với đề cương nộp (số đứng lẻ, mã số ở ô hỏi người, số chưa làm tròn,
    # dấu chấm thập phân, ký hiệu nội bộ)
    vi_pham.extend(K.loi_k22(TOM_TAT_ANH.sub("", khong_o)))
    so["o_can"] = len(_CAN_RE.findall(md))
    if so["o_can"]:
        ghi_chu.append(f"Còn {so['o_can']} ô [CẦN…] chờ điền")
    return {"so_do": so, "vi_pham": vi_pham, "ghi_chu": ghi_chu}


_GIAO_THUC_RE = re.compile(r"giao[-_ ]?th[uứ]c|study[-_ ]?protocol|protocol[-_ ]?(article|paper)", re.IGNORECASE)


def la_bai_giao_thuc(md_path: Path, md: str) -> bool:
    """Bài báo GIAO THỨC (công bố đề cương trước khi có số liệu): tên tệp hoặc đề mục trong 40 dòng đầu nói «giao thức
    nghiên cứu»/«study protocol» (vd `Bai-bao-giao-thuc_Hai-long-C1a_BVQY175.md`)."""
    if _GIAO_THUC_RE.search(unicodedata.normalize("NFC", md_path.name)):
        return True
    dau = "\n".join(unicodedata.normalize("NFC", md).splitlines()[:40])
    return bool(re.search(r"(?m)^#{1,3}\s+.*(giao thức nghiên cứu|study protocol)", dau, re.IGNORECASE))


def thiet_ke_cua(md_path: Path) -> str:
    """Mã thiết kế G1 của đề tài chứa bản thảo: tìm `study_meta.json` ở thư mục bản thảo và tối đa 3 thư mục cha
    (`exports/<mã>/tap_chi/<tạp chí>/BAN_THAO_….md`)."""
    for d in [md_path.parent, *list(md_path.parent.parents)[:3]]:
        p = d / "study_meta.json"
        if p.is_file():
            try:
                meta = json.loads(p.read_text(encoding="utf-8"))
                return str(((meta.get("gate_params") or {}).get("G1") or {}).get("design") or "").strip()
            except (OSError, ValueError, AttributeError):
                return ""
    return ""


def bien_the_cua(md_path: Path) -> str:
    """Mã biến thể thiết kế của đề tài chứa bản thảo (`gate_params.G1.bien_the_thiet_ke.ma`; "" khi không khai) — cùng
    cách tìm `study_meta.json` với `thiet_ke_cua` (05/12/2026: K18 cộng chuẩn báo cáo riêng của biến thể)."""
    for d in [md_path.parent, *list(md_path.parent.parents)[:3]]:
        p = d / "study_meta.json"
        if p.is_file():
            try:
                return KCM.bien_the_tu_meta(json.loads(p.read_text(encoding="utf-8")))
            except (OSError, ValueError, AttributeError):
                return ""
    return ""


def k18(md: str, thiet_ke: str, nop: bool = False, giao_thuc: bool = False, bien_the: Optional[str] = None) -> Dict:
    """K18 — chuẩn báo cáo theo mục. {'vi_pham', 'ghi_chu', 'tom_tat': {chuẩn: {trạng thái: số}}, 'co_so_lieu'}.
    `bien_the`: mã biến thể thiết kế — chuẩn riêng của biến thể chấm như chuẩn cơ sở (`K.chuan_ap_dung`).
    08/12/2026 (G7-AUTO-04 chấm K18 chế độ nộp): thêm `chuan_co_so_chua_do` (chuẩn CƠ SỞ của thiết kế/biến thể chưa có
    tiêu chí — cùng luật `KCM.chuan_co_so_chua_do` với bộ phán giả lập: «không đo được» không bao giờ là đạt) và
    `chuan_dieu_kien_chua_do` (chuẩn có điều kiện chưa đo — ⚪, không chặn)."""
    ra: Dict = {"vi_pham": [], "ghi_chu": [], "tom_tat": {}, "co_so_lieu": None,
                "chuan_co_so_chua_do": [], "chuan_dieu_kien_chua_do": []}
    if not KCM.S.canonical_design_code(thiet_ke or ""):
        thong_bao = ("K18: không xác định được thiết kế (gate_params.G1.design của đề tài hoặc --thiet-ke) — chưa đối "
                     "chiếu chuẩn báo cáo theo mục, KHÔNG tính là đạt")
        (ra["vi_pham"] if nop else ra["ghi_chu"]).append(thong_bao)
        return ra
    if giao_thuc:
        kq = KCM.doi_chieu(md, thiet_ke, che_do="giao_thuc", co_so_lieu=nop, bien_the=bien_the)
        nhan = "K18 (bài báo giao thức · tiêu chí K17)"
    else:
        kq = KCM.doi_chieu(md, thiet_ke, che_do="ban_thao", co_so_lieu=True if nop else None, bien_the=bien_the)
        nhan = "K18"
    ra["co_so_lieu"] = kq.get("co_so_lieu")
    ra["vi_pham"] += [f"{nhan} cấu trúc: {x}" for x in kq.get("cau_truc") or []]
    chua_do: List[str] = []
    for r in kq["ket_qua"]:
        ra["tom_tat"].setdefault(r.chuan, {}).setdefault(r.trang_thai, 0)
        ra["tom_tat"][r.chuan][r.trang_thai] += 1
        if r.trang_thai == "thieu":
            ra["vi_pham"].append(f"{nhan} {r.chuan} mục {r.ma} ({r.chu_de}) thiếu: {'; '.join(r.thieu)} — {r.tieu_chi}")
        elif r.trang_thai == "canh_bao":
            ra["ghi_chu"].append(f"{nhan} {r.chuan} mục {r.ma} ({r.chu_de}) — cảnh báo, không chặn ({r.ly_do}): "
                                 f"{'; '.join(r.thieu)}")
        elif r.trang_thai == "chua_do":
            chua_do.append(f"{r.chuan} {r.ma}")
    if chua_do:
        ra["ghi_chu"].append(f"{nhan}: {len(chua_do)} mục CHƯA ĐO ĐƯỢC — không tính là đạt "
                             + ("(bản thảo chưa có số liệu: phần kết quả/bàn luận, dữ kiện chờ điền; đo lại bằng --nop "
                                "khi đã điền) " if not kq.get("co_so_lieu") else "")
                             + f"[{', '.join(chua_do)}]")
    for c, ly in kq.get("chua_do") or []:
        ra["ghi_chu"].append(f"{nhan}: {c} — {ly}")
    co_so = KCM.chuan_co_so_chua_do(kq)
    ra["chuan_co_so_chua_do"] = sorted(co_so)
    ra["chuan_dieu_kien_chua_do"] = sorted({c for c, _ly in kq.get("chua_do") or []} - co_so)
    return ra


def dem_trang_word(docx: Path) -> Optional[Dict[str, int]]:
    """Số trang + số từ do Microsoft Word dàn trang thật. Không có Word/macOS hoặc lỗi ⇒ None (chưa đo)."""
    if sys.platform != "darwin" or not Path("/Applications/Microsoft Word.app").exists() or not shutil.which(
            "osascript"):
        return None
    hop = Path.home() / "Library/Containers/com.microsoft.Word/Data/Documents/ebm-do-trang"
    try:
        hop.mkdir(parents=True, exist_ok=True)
        tam = hop / f"do-{uuid.uuid4().hex}.docx"
        shutil.copyfile(docx, tam)
    except OSError:
        return None
    lenh = (f'tell application "Microsoft Word"\nopen (POSIX file "{tam}")\nset d to active document\n'
            'set p to (compute statistics d statistic statistic pages)\n'
            'set w to (compute statistics d statistic statistic words)\nclose d saving no\n'
            'return (p as string) & " " & (w as string)\nend tell')
    try:
        kq = subprocess.run(["osascript", "-e", lenh], capture_output=True, text=True, timeout=180)
        so = [int(x) for x in kq.stdout.split()]
        return {"trang": so[0], "tu_word": so[1]} if kq.returncode == 0 and len(so) == 2 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    finally:
        tam.unlink(missing_ok=True)


def kiem(md_path: Path, tap_chi: str, docx: Optional[Path] = None, dem_trang: bool = False,
         nop: bool = False, thiet_ke: Optional[str] = None, giao_thuc: Optional[bool] = None) -> Dict:
    gh = TL.gioi_han(tap_chi)
    if gh is None:
        return {"ma": 2, "loi": f"Tạp chí «{tap_chi}» chưa khai giới hạn trong GIOI_HAN"}
    try:
        md = md_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return {"ma": 2, "loi": f"Không đọc được {md_path}: {e}"}
    # 25/12/2026: bản thảo của hệ là bản làm việc; tạp chí nhận bản gửi đi, nên đo bản đó
    if md_path.name == f"G7_A8_MANUSCRIPT_{md_path.parent.name}.md" and (md_path.parent / "study_meta.json").is_file():
        import ban_nop_g7 as BN  # noqa: PLC0415

        gh = TL.cua_de_tai(md_path.parent, tap_chi) or gh
        md = TCB.than_bai(BN.ban_sach(md, md_path.parent, md_path.parent.name)[0])
    gt = la_bai_giao_thuc(md_path, md) if giao_thuc is None else giao_thuc
    kq = do_ban_thao(md, gh, gt)
    # K16 (21/11/2026): phạm vi tìm nêu trong bản thảo phải khớp nhật ký PRISMA-S của đề tài (cùng thư mục).
    kq["vi_pham"].extend(K.loi_k16(md_path.parent, md))
    # K18 (22/11/2026): chuẩn báo cáo theo từng mục, theo thiết kế
    tk = thiet_ke if thiet_ke else thiet_ke_cua(md_path)
    bt = bien_the_cua(md_path)
    k = k18(md, tk, nop=nop, giao_thuc=gt, bien_the=bt)
    kq["vi_pham"].extend(k["vi_pham"])
    kq["ghi_chu"].extend(k["ghi_chu"])
    kq["k18"] = {"thiet_ke": tk, "bien_the": bt, "giao_thuc": gt, "tom_tat": k["tom_tat"],
                 "co_so_lieu": k["co_so_lieu"]}
    kq["nguon_gioi_han"] = gh["nguon"]
    trang = dem_trang_word(docx) if (dem_trang and docx) else None
    kq["so_do"]["trang"] = trang["trang"] if trang else None
    kq["so_do"]["tu_word"] = trang["tu_word"] if trang else None
    if trang is None:
        kq["ghi_chu"].append(f"Số trang: chưa đo (giới hạn {gh['so_trang']} trang) — cần --docx --dem-trang trên máy "
                             "có Microsoft Word")
    else:
        if trang["trang"] > gh["so_trang"]:
            kq["vi_pham"].append(f"{trang['trang']} trang > {gh['so_trang']} (Word dàn trang thật)")
        if trang["tu_word"] > gh["so_tu"]:
            kq["vi_pham"].append(f"Word đếm {trang['tu_word']} từ > {gh['so_tu']}")
    if nop and kq["so_do"]["o_can"]:
        kq["vi_pham"].append(f"Bản nộp còn {kq['so_do']['o_can']} ô [CẦN…]")
    kq["ma"] = 1 if kq["vi_pham"] else 0
    return kq


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm bản thảo gửi tạp chí theo thể lệ (đo bằng máy).")
    ap.add_argument("ban_thao", type=Path)
    ap.add_argument("--tap-chi", required=True)
    ap.add_argument("--docx", type=Path)
    ap.add_argument("--dem-trang", action="store_true", help="Đếm trang bằng Microsoft Word (macOS)")
    ap.add_argument("--nop", action="store_true", help="Bản sắp nộp: ô [CẦN…] còn lại là vi phạm")
    ap.add_argument("--thiet-ke", help="K18: mã thiết kế (mặc định: gate_params.G1.design của đề tài)")
    ap.add_argument("--giao-thuc", action="store_true", default=None,
                    help="K18: bài báo giao thức — tiêu chí đề cương (mặc định: tự nhận theo tên tệp/tiêu đề)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    kq = kiem(a.ban_thao, a.tap_chi, a.docx, a.dem_trang, a.nop, a.thiet_ke, a.giao_thuc)
    if a.json:
        print(json.dumps(kq, ensure_ascii=False, indent=2))
        return kq["ma"]
    if kq["ma"] == 2:
        print(f"⚪ {kq['loi']}")
        return 2
    s = kq["so_do"]
    print(f"Bản thảo: {a.ban_thao.name} — giới hạn theo {kq['nguon_gioi_han']}")
    print(f"  Từ (ước Markdown): {s['so_tu']} · Word: {s['tu_word'] if s['tu_word'] is not None else 'chưa đo'}")
    print(f"  Trang (Word): {s['trang'] if s['trang'] is not None else 'chưa đo'}")
    print(f"  Tiêu đề: {s['tieu_de']} từ · Tóm tắt: {s.get('tom_tat_vi', '—')} / {s.get('tom_tat_en', '—')} từ")
    print(f"  TLTK: {s['tltk']} · Bảng: {s['bang']} · Hình: {s['hinh']} · Ô [CẦN…]: {s['o_can']}")
    k = kq.get("k18") or {}
    if k.get("tom_tat"):
        loai = "bài báo giao thức (tiêu chí đề cương)" if k.get("giao_thuc") else "bản thảo"
        print(f"  K18 chuẩn theo mục — {loai}, thiết kế {k.get('thiet_ke')}:")
        for c, dem in k["tom_tat"].items():
            print(f"    {c}: " + " · ".join(f"{t} {n}" for t, n in sorted(dem.items())))
    for x in kq["vi_pham"]:
        print(f"  ✗ {x}")
    for x in kq["ghi_chu"]:
        print(f"  · {x}")
    print("ĐẠT mọi giới hạn đo được." if kq["ma"] == 0 else "CÒN VI PHẠM.")
    return kq["ma"]


if __name__ == "__main__":
    sys.exit(main())
