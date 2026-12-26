#!/usr/bin/env python3
"""Sinh `tools/chuan_bien_the_items.py` — nguyên văn mục chuẩn báo cáo của BIẾN THỂ THIẾT KẾ mang giấy phép CC.

VÌ SAO (02/12/2026): lớp biến thể thiết kế (`bien_the_thiet_ke.py`, 01/12/2026) gắn mỗi biến thể với chuẩn báo cáo riêng
(CONSORT-SW 2018 cho thử nghiệm bậc thang, PRIOR 2022 cho tổng quan ô, STROBE-MR 2021 cho ngẫu nhiên hoá Mendel, CENT
2015, PRISMA-ScR 2018, PRISMA-NMA 2015), nhưng K17 chưa có tiêu chí từng mục cho các chuẩn đó ⇒ ⚪. Tệp này lấy NGUYÊN
VĂN mục bằng script (không gõ tay, không dịch) cho chuẩn có giấy phép Creative Commons NHẤT QUÁN.

KHÁC `sinh_chuan_bao_cao_items.py` Ở NGUỒN: máy này chặn mạng ra ngoài ở tầng nền (hook RUNTIME_FLOOR:egress, đo
02/12/2026) nên không tải được Europe PMC fullTextXML; nguồn là TOÀN VĂN PMC do NCBI phục vụ qua công cụ PubMed (MCP
`get_full_text_article`), lưu nguyên tệp JSON trả về (`mcp_<PMCID>.json`); bảng ở dạng chữ thuần, mỗi hàng một dòng, ô
cách bằng TAB. Giấy phép KHÔNG có trong JSON đó ⇒ đọc từ tệp kèm `giay_phep_mcp.json` (kết quả công cụ PubMed
`get_copyright_status`, lưu cùng thư mục). Bộ sinh XML cũ không sinh lại được trọn bộ trên máy này (XML PRISMA 2020
PMC8007028 không còn), nên hai bộ tách riêng; tệp dữ liệu cũ không đổi một byte.

Chuẩn đã chép (đối chiếu giấy phép 02/12/2026, công cụ PubMed `get_copyright_status`):
  - CONSORT-SW 2018 — Hemming K et al. BMJ 2018;363:k1614 (PMID 30413417; PMC6225589; DOI 10.1136/bmj.k1614), CC BY-NC
    4.0 (nguồn pmc); dòng bản quyền «Published by the BMJ Publishing Group Limited. For permission to use (where not
    already granted under a licence)…» — nhất quán với phi thương mại. Table 3 (40 dòng mục 1a–26).
  - PRIOR 2022 — Gates M et al. BMJ 2022;378:e070849 (PMID 35944924; PMC9361065; DOI 10.1136/bmj-2022-070849),
    «Re-use permitted under CC BY-NC. No commercial re-use.» (nguồn pubmed) — nhất quán. Table 2 (46 dòng mục 1–27).
  - CONSORT bắt chéo 2019 — Dwan K et al. BMJ 2019;366:l4378 (PMID 31366597; PMC6667942; DOI 10.1136/bmj.l4378), CC
    BY-NC 4.0 (nguồn pmc; đối chiếu 04/12/2026 cùng công cụ); dòng bản quyền như CONSORT-SW — nhất quán. Table 1 (37
    dòng). Bảng này ghi phần kèm dấu hai chấm («Introduction:»), chủ đề kèm dấu chú thích †/‡ (mục CONSORT đã sửa/giữ
    nguyên) và KHÔNG có hàng phần «Title and abstract» ⇒ bộ đọc bỏ «:», bỏ †‡ khỏi tên chủ đề, và lấy chủ đề «Title»/
    «Abstract» làm tên phần.
  - SAGER 2016 — Heidari S et al. Res Integr Peer Rev 2016;1:2 (PMID 29451543; PMC5793986; DOI
    10.1186/s41073-016-0007-6), CC BY 4.0, «© The Author(s) 2016» (nguồn pmc; đối chiếu 26/12/2026 cùng công cụ) — nhất
    quán. Phần mở rộng CÓ ĐIỀU KIỆN, không phải biến thể thiết kế, nhưng cùng kênh nguồn nên nằm chung bộ sinh. Bài
    gốc KHÔNG đánh số mục ⇒ mã do hệ đặt theo vị trí trong bảng: B1.<hàng> cho Bảng 1 (khuyến cáo theo chương của bài
    báo; ô nhiều câu tách a, b, c vì mỗi câu có điều kiện áp dụng riêng) và B2.<ý> cho Bảng 2 ở Phụ lục 2 (câu hỏi tự
    kiểm khi lập đề cương). `SAGER_2016_VI_TRI` ghi vị trí đọc được của từng mã. Bản đính chính 2024 (PMID 39707570,
    CC BY-NC-ND) đọc 26/12/2026: chỉ bổ sung báo cáo phản biện bị sót, không đổi mục nào ⇒ không chép.
KHÔNG chép (chỉ mã mục, chủ đề ngắn tiếng Anh, tiêu chí do hệ viết — ở `tieu_chi_chuan_de_cuong.py`):
  - STROBE-MR 2021: bài statement JAMA (PMID 34698778) không có bản PMC mở; bản E&E BMJ 2021;375:n2233 (PMID
    34702754; PMC8546498) có khối CC BY 4.0 nhưng dòng bản quyền ghi «No commercial re-use» — MÂU THUẪN ⇒ theo tiền lệ
    bản BMJ của PRISMA 2020 và CONSORT 2025 (docstring `sinh_chuan_bao_cao_items.py`) không dùng làm nguồn chép. Mã và
    chủ đề đã đối chiếu từng mục với Table 3 của chính bản E&E đó.
  - CENT 2015, PRISMA-ScR 2018, PRISMA-NMA 2015: bản quyền nhà xuất bản, không có bản PMC mở; chưa đọc được bảng gốc qua
    kênh được phép ⇒ K17 báo ⚪ (`CHUAN_CHUA_CO_NGUON` trong `tieu_chi_chuan_de_cuong.py`), không viết mục từ trí nhớ.

Lệnh:
    python3 tools/sinh_chuan_bien_the_items.py --thu-muc <thư mục chứa mcp_<PMCID>.json + giay_phep_mcp.json> [--ghi]
Chạy khô in số dòng và giấy phép; `--ghi` ghi đè `tools/chuan_bien_the_items.py` qua tệp tạm. Mỗi chuẩn kiểm: đúng
PMCID trong JSON, giấy phép Creative Commons, số dòng kỳ vọng — sai một điều thì KHÔNG ghi.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

DICH = Path(__file__).resolve().parent / "chuan_bien_the_items.py"
TEP_GIAY_PHEP = "giay_phep_mcp.json"

#: phần lớn của bảng checklist (hàng chỉ có ô đầu) — hàng nhóm khác (vd «Randomisation») KHÔNG đổi phần
PHAN_LON = ("Title and abstract", "Title", "Abstract", "Introduction", "Methods", "Results", "Discussion",
            "Other information")


#: khoá → (PMCID, PMID, DOI, tiền tố tiêu đề bảng trong toàn văn, số dòng kỳ vọng, tên biến dữ liệu, chú thích)
NGUON: Dict[str, Tuple[str, str, str, str, int, str, str]] = {
    "CONSORT_SW": ("PMC6225589", "30413417", "10.1136/bmj.k1614",
                   "Table 3 Checklist of information to include when reporting a stepped wedge "
                   "cluster randomised trial",
                   40, "CONSORT_SW_2018_ITEMS", "CONSORT-SW 2018 Table 3"),
    "PRIOR": ("PMC9361065", "35944924", "10.1136/bmj-2022-070849",
              "Table 2 PRIOR checklist", 46, "PRIOR_2022_ITEMS", "PRIOR 2022 Table 2"),
    "CONSORT_CROSSOVER": ("PMC6667942", "31366597", "10.1136/bmj.l4378",
                          "Table 1 CONSORT checklist of information to include when reporting randomised "
                          "crossover trials",
                          37, "CONSORT_CROSSOVER_2019_ITEMS", "CONSORT crossover 2019 Table 1"),
}

#: SAGER 2016 (26/12/2026): hai bảng, bố cục riêng ⇒ bộ đọc riêng (`doc_sager`). (khoá, PMCID, PMID, DOI, tiền tố tiêu
#: đề Bảng 1, tiền tố tiêu đề Bảng 2, số mục kỳ vọng của từng bảng, tên biến dữ liệu, chú thích)
SAGER_KHOA = "SAGER"
SAGER_NGUON = ("PMC5793986", "29451543", "10.1186/s41073-016-0007-6",
               "Table 1 Sex and Gender Equity in Research (SAGER) guidelines",
               "Table 2 Authors’ checklist for gender-sensitive reporting", (12, 12), "SAGER_2016_ITEMS",
               "SAGER 2016 Bảng 1 và Bảng 2 (Phụ lục 2)")
#: hàng nhóm của Bảng 1 SAGER chỉ dẫn sang các hàng theo chương — không phải mục
_SAGER_HANG_DAN = "Recommendations per section of the article"

#: dấu chú thích sau tên chủ đề (Dwan 2019: † mục CONSORT đã sửa, ‡ giữ nguyên) — không thuộc tên chủ đề
_DAU_CHU_THICH_CHU_DE = re.compile(r"[\u2020\u2021]+$")


def _sach(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def doc_toan_van(p: Path, pmcid: str) -> str:
    """Toàn văn của đúng bài `pmcid` trong JSON trả về của công cụ PubMed; sai bài/thiếu ⇒ ValueError."""
    d = json.loads(p.read_text(encoding="utf-8"))
    for a in d.get("articles") or []:
        if str((a.get("identifiers") or {}).get("pmcid") or "") == pmcid:
            t = a.get("full_text")
            if isinstance(t, str) and t.strip():
                return t
    raise ValueError(f"{p.name}: không có toàn văn của {pmcid}")


def tach_bang(toan_van: str, tieu_de: str) -> List[List[str]]:
    """Hàng (danh sách ô) của bảng có tiêu đề bắt đầu bằng `tieu_de`: từ hàng tiêu đề cột tới dòng trống đầu tiên."""
    i = toan_van.find(tieu_de)
    if i < 0:
        raise ValueError(f"không thấy bảng «{tieu_de[:60]}…»")
    dong = toan_van[i:].split("\n")
    hang: List[List[str]] = []
    bat_dau = False
    for d in dong[1:]:
        if not d.strip():
            if bat_dau:
                break
            continue
        if "\t" not in d:
            if bat_dau:
                break
            continue
        bat_dau = True
        hang.append([_sach(o) for o in d.split("\t")])
    if len(hang) < 2:
        raise ValueError(f"bảng «{tieu_de[:60]}…» không có hàng")
    return hang[1:]  # bỏ hàng tiêu đề cột


def muc_bang_4_cot(hang: List[List[str]]) -> List[Tuple[str, str, str, str]]:
    """[(mã, phần, chủ đề, nguyên văn)] từ bảng 4 cột «chủ đề · mã · mục · trang/vị trí» (CONSORT-SW, PRIOR).

    Hàng chỉ có ô đầu: là PHẦN nếu thuộc `PHAN_LON`, ngược lại là nhãn nhóm (vd «Randomisation») — bỏ. Ô chủ đề trống ⇒
    chủ đề của hàng trước (mục con), hoặc tên phần khi phần chưa có chủ đề (CONSORT-SW 1a/1b dưới «Title and abstract»).
    """
    ra: List[Tuple[str, str, str, str]] = []
    phan = chu_de = ""
    for o in hang:
        o = (o + ["", "", "", ""])[:4]
        if not o[1] and not o[2]:
            ten = o[0].rstrip(":").strip()  # Dwan 2019 ghi «Introduction:», «Methods:»…
            if ten in PHAN_LON:
                phan, chu_de = ten, ""
            continue
        if not o[1] or not o[2]:
            raise ValueError(f"hàng thiếu mã hoặc nội dung: {o!r}")
        if o[0]:
            chu_de = _DAU_CHU_THICH_CHU_DE.sub("", o[0]).strip()
        # bảng không có hàng phần «Title and abstract» (Dwan 2019: «Title†» 1a, «Abstract†» 1b) ⇒ chủ đề là tên phần
        phan_muc = phan or (chu_de if chu_de in PHAN_LON else "")
        ra.append((o[1], phan_muc, chu_de or phan_muc, o[2]))
    return ra


def hang_bang(toan_van: str, tieu_de: str) -> List[List[str]]:
    """Mọi hàng (danh sách ô) của bảng KHÔNG có hàng tiêu đề cột: từ dòng trống sau tiêu đề tới dòng trống kế tiếp.
    Gạch đầu dòng «•» của ô nhiều ý nằm ở dòng riêng, không có TAB đứng trước — vẫn là một hàng."""
    i = toan_van.find(tieu_de)
    if i < 0:
        raise ValueError(f"không thấy bảng «{tieu_de[:60]}…»")
    than = toan_van[i:].split("\n\n", 2)
    if len(than) < 2 or not than[1].strip():
        raise ValueError(f"bảng «{tieu_de[:60]}…» không có hàng")
    return [[_sach(o) for o in d.split("\t")] for d in than[1].split("\n") if d.strip()]


def tach_cau(o: str) -> List[str]:
    """Các câu của một ô (tách ở dấu chấm + chữ hoa) — mỗi câu của Bảng 1 SAGER có điều kiện áp dụng riêng."""
    return [c.strip() for c in re.split(r"(?<=\.)\s+(?=[A-Z])", o) if c.strip()]


def doc_sager(toan_van: str) -> Tuple[List[Tuple[str, str, str, str]], Dict[str, str]]:
    """([(mã, phần, chủ đề, nguyên văn)], {mã: vị trí trong bài}) từ hai bảng của Heidari 2016.

    Bảng 1: gạch đầu dòng dưới «General principles» là một mục mỗi gạch; hàng theo chương là một mục, ô nhiều câu tách
    a, b, c. Bảng 2: mỗi dấu ✓ là một ý dưới tên nhóm. Sai bố cục ⇒ ValueError (không đoán)."""
    _pmc, _pmid, _doi, td1, td2, ky_vong, _bien, _ct = SAGER_NGUON
    ra: List[Tuple[str, str, str, str]] = []
    vi_tri: Dict[str, str] = {}

    def them(ma: str, phan: str, chu_de: str, van: str, cho: str) -> None:
        ra.append((ma, phan, chu_de, van))
        vi_tri[ma] = f"SAGER {ma}: {cho}"

    so, phan = 0, ""
    for o in hang_bang(toan_van, td1):
        dau, noi_dung = o[0], (o[1] if len(o) > 1 else "")
        if dau.startswith("•"):
            if phan != "General principles":
                raise ValueError(f"gạch đầu dòng ngoài «General principles»: {dau[:60]!r}")
            so += 1
            them(f"B1.{so}", phan, phan, dau.lstrip("• ").strip(), f"Bảng 1, hàng «{phan}», gạch đầu dòng {so}")
        elif not noi_dung:
            if dau not in ("General principles", _SAGER_HANG_DAN):
                raise ValueError(f"hàng lạ của Bảng 1: {dau[:60]!r}")
            phan = dau
        else:
            if dau not in PHAN_LON:
                raise ValueError(f"Bảng 1 có chương lạ: {dau[:60]!r}")
            so += 1
            cau = tach_cau(noi_dung)
            for k, c in enumerate(cau):
                them(f"B1.{so}" + (chr(ord("a") + k) if len(cau) > 1 else ""), dau, dau, c,
                     f"Bảng 1, hàng «{dau}»" + (f", câu {k + 1}" if len(cau) > 1 else ""))
    if len(ra) != ky_vong[0]:
        raise ValueError(f"Bảng 1 có {len(ra)} mục, kỳ vọng {ky_vong[0]}")
    so, phan = 0, ""
    for o in hang_bang(toan_van, td2):
        noi_dung = o[1] if len(o) > 1 else ""
        if noi_dung.startswith("✓"):
            if not phan or o[0]:
                raise ValueError(f"ý của Bảng 2 không nằm dưới tên nhóm: {o!r}")
            so += 1
            them(f"B2.{so}", phan, phan, noi_dung.lstrip("✓ ").strip(), f"Bảng 2 (Phụ lục 2), nhóm «{phan}», ý {so}")
        elif o[0].startswith("Source:"):
            break
        elif o[0] and not noi_dung:
            phan = o[0].rstrip("✓ ").strip()
        else:
            raise ValueError(f"hàng lạ của Bảng 2: {o!r}")
    if len(ra) != sum(ky_vong):
        raise ValueError(f"Bảng 2 có {len(ra) - ky_vong[0]} ý, kỳ vọng {ky_vong[1]}")
    return ra, vi_tri


def doc_giay_phep(thu_muc: Path) -> Dict[str, str]:
    """{PMCID: chuỗi giấy phép} từ `giay_phep_mcp.json` (kết quả `get_copyright_status`)."""
    d = json.loads((thu_muc / TEP_GIAY_PHEP).read_text(encoding="utf-8"))
    ra: Dict[str, str] = {}
    for r in d.get("results") or []:
        lic = r.get("license") or {}
        cr = r.get("copyright") or {}
        ra[str(r.get("pmc_id") or "")] = " · ".join(
            x for x in (lic.get("type"), lic.get("url"), cr.get("statement"), f"nguồn {r.get('source')}") if x)
    return ra


def la_cc_nhat_quan(phep: str) -> bool:
    """Creative Commons VÀ không mâu thuẫn: khối CC BY (không NC) đi kèm «No commercial re-use» ⇒ mâu thuẫn ⇒ False."""
    if not re.search(r"\bCC BY\b|creativecommons\.org/licenses/|Creative Commons", phep):
        return False
    khong_tm = re.search(r"No commercial re-use", phep, re.IGNORECASE)
    co_nc = re.search(r"\bBY-NC\b|by-nc/", phep, re.IGNORECASE)
    return not (khong_tm and not co_nc)


def doc_tat_ca(thu_muc: Path) -> Tuple[Dict[str, list], Dict[str, str], Dict[str, str], List[str]]:
    """(dữ liệu theo khoá, giấy phép theo khoá, sha256 tệp nguồn theo khoá, lỗi). Khoá `SAGER_KHOA` mang cặp (mục, vị
    trí trong bài)."""
    du: Dict[str, list] = {}
    phep: Dict[str, str] = {}
    bam: Dict[str, str] = {}
    loi: List[str] = []
    try:
        gp = doc_giay_phep(thu_muc)
    except (OSError, ValueError) as e:
        return du, phep, bam, [f"thiếu/hỏng {TEP_GIAY_PHEP}: {type(e).__name__}"]
    for khoa, (pmc, _pmid, _doi, tieu_de, ky_vong, _bien, _cd) in NGUON.items():
        p = thu_muc / f"mcp_{pmc}.json"
        if not p.is_file():
            loi.append(f"{khoa}: thiếu {p.name}")
            continue
        phep[khoa] = gp.get(pmc, "")
        if not la_cc_nhat_quan(phep[khoa]):
            loi.append(f"{khoa}: giấy phép không phải Creative Commons nhất quán ({phep[khoa][:80]!r}) — không chép")
            continue
        try:
            du[khoa] = muc_bang_4_cot(tach_bang(doc_toan_van(p, pmc), tieu_de))
        except (OSError, ValueError) as e:
            loi.append(f"{khoa}: {e}")
            continue
        bam[khoa] = hashlib.sha256(p.read_bytes()).hexdigest()
        if len(du[khoa]) != ky_vong:
            loi.append(f"{khoa}: {len(du[khoa])} dòng, kỳ vọng {ky_vong} — bố cục nguồn có thể đã đổi")
    p = thu_muc / f"mcp_{SAGER_NGUON[0]}.json"
    phep[SAGER_KHOA] = gp.get(SAGER_NGUON[0], "")
    if not p.is_file():
        loi.append(f"{SAGER_KHOA}: thiếu {p.name}")
    elif not la_cc_nhat_quan(phep[SAGER_KHOA]):
        loi.append(f"{SAGER_KHOA}: giấy phép không phải Creative Commons nhất quán ({phep[SAGER_KHOA][:80]!r}) — không "
                   "chép")
    else:
        try:
            du[SAGER_KHOA] = list(doc_sager(doc_toan_van(p, SAGER_NGUON[0])))
            bam[SAGER_KHOA] = hashlib.sha256(p.read_bytes()).hexdigest()
        except (OSError, ValueError) as e:
            loi.append(f"{SAGER_KHOA}: {e}")
    return du, phep, bam, loi


def dung_mo_dun(du: Dict[str, list], phep: Dict[str, str], bam: Dict[str, str]) -> str:
    dong = [
        '"""Nguyên văn mục chuẩn báo cáo của biến thể thiết kế mang giấy phép Creative Commons nhất quán.',
        "",
        "SINH TỰ ĐỘNG bởi tools/sinh_chuan_bien_the_items.py — KHÔNG sửa tay. Nguồn: toàn văn PMC do NCBI phục vụ",
        "qua công cụ PubMed (get_full_text_article, 02/12/2026); giấy phép theo get_copyright_status. Chi tiết,",
        "chuẩn KHÔNG chép và lý do: docstring của bộ sinh.",
        '"""',
        "",
        "#: giấy phép theo chuẩn (chuỗi từ get_copyright_status)",
        f"GIAY_PHEP = {phep!r}",
        "#: chuẩn → (PMCID, PMID, DOI, sha256 tệp JSON nguồn)",
        "NGUON = " + repr({**{k: (NGUON[k][0], NGUON[k][1], NGUON[k][2], bam[k]) for k in NGUON},
                           SAGER_KHOA: (*SAGER_NGUON[:3], bam[SAGER_KHOA])}),
        "",
    ]
    for khoa, (_pmc, _pmid, _doi, _td, _kv, bien, chu_thich) in NGUON.items():
        dong += [f"# {chu_thich}: (mã, phần, chủ đề, nguyên văn)", f"{bien} = ("]
        dong += [f"    {tuple(x)!r}," for x in du[khoa]]
        dong += [")", ""]
    muc, vi_tri = du[SAGER_KHOA]
    bien, chu_thich = SAGER_NGUON[6], SAGER_NGUON[7]
    dong += [f"# {chu_thich}: (mã, phần, chủ đề, nguyên văn)", f"{bien} = ("]
    dong += [f"    {tuple(x)!r}," for x in muc]
    dong += [")", "", "#: vị trí trong bài của từng mã SAGER (bài gốc không đánh số mục)", "SAGER_2016_VI_TRI = {"]
    dong += [f"    {ma!r}: {cho!r}," for ma, cho in vi_tri.items()]
    dong += ["}", ""]
    dem = [f"len({NGUON[k][5]}) == {len(du[k])}" for k in NGUON]
    dem += [f"len({bien}) == {len(muc)}", f"[x[0] for x in {bien}] == list(SAGER_2016_VI_TRI)"]
    dong += ["assert (" + "\n        and ".join(dem) + ")", ""]
    return "\n".join(dong)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--thu-muc", type=Path, required=True, help="thư mục chứa mcp_<PMCID>.json và giay_phep_mcp.json")
    ap.add_argument("--ghi", action="store_true")
    a = ap.parse_args(argv)
    du, phep, bam, loi = doc_tat_ca(a.thu_muc)
    for k in NGUON:
        if k in du:
            print(f"{k}: {len(du[k])} dòng · giấy phép {phep.get(k, '')[:70]}")
    if SAGER_KHOA in du:
        print(f"{SAGER_KHOA}: {len(du[SAGER_KHOA][0])} mục · giấy phép {phep.get(SAGER_KHOA, '')[:70]}")
    if loi:
        print("KHÔNG ghi:\n  " + "\n  ".join(loi))
        return 1
    if a.ghi:
        tam = DICH.with_suffix(".py.tam")
        tam.write_text(dung_mo_dun(du, phep, bam), encoding="utf-8", newline="\n")
        os.replace(tam, DICH)
        print("đã ghi", DICH.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
