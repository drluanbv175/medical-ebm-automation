#!/usr/bin/env python3
"""PRISMA tự động: tìm nhiều CSDL, loại trùng, sàng lọc theo sổ, rồi tự điền số PRISMA 2020 và vẽ sơ đồ luồng.

VÌ SAO (10/12/2026, YC-17 «PRISMA Agent»): trước đây hệ chỉ VẼ sơ đồ PRISMA từ số do người gõ tay
(`bieu_do_bao_cao.ve_so_do_luong`) — số gõ tay là chỗ hay lệch nhất của một tổng quan hệ thống (trùng lặp đếm hai lần,
tổng sàng lọc không khớp số loại). Công cụ này đi trọn luồng:

  1. TÌM: đọc tệp xuất từ từng CSDL (RIS · PubMed MEDLINE/.nbib · CSV) — cách làm chuẩn của tổng quan hệ thống; hoặc
     tra sống PubMed/Europe PMC qua connector của hệ (`tim`). Nguồn đang ở chế độ GIẢ LẬP ⇒ từ chối (số PRISMA không
     bao giờ dựng trên bản ghi giả). Số bản ghi tải về ít hơn số hit ⇒ ghi «bị cắt» và trạng thái CHƯA ĐẠT.
  2. LOẠI TRÙNG: gom cụm theo DOI chuẩn hoá, PMID, và tiêu đề chuẩn hoá + năm (bỏ dấu, chữ thường, chỉ chữ-số).
  3. SÀNG LỌC: máy KHÔNG tự chọn/loại bài — người sàng lọc ghi quyết định vào sổ CSV
     (`ma, giai_doan, quyet_dinh, ly_do[, nghien_cuu]`); máy kiểm sổ đủ và nhất quán, xuất mẫu cho bản ghi còn thiếu.
  4. ĐIỀN SỐ: đếm đúng các hộp PRISMA 2020 (Page MJ et al. BMJ 2021;372:n71, PMID 33782057), dựng bảng dòng cho
     `bieu_do_bao_cao`, kiểm số học bằng chính `kiem_so_hoc_luong`, vẽ sơ đồ khi được yêu cầu. Nhật ký tìm kiếm theo
     PRISMA-S (Rethlefsen ML et al. J Med Libr Assoc 2021;109(2):174-200, PMID 34285662).

Giai đoạn trong sổ: `truoc_sang_loc` (loại trước sàng lọc: công cụ tự động/lý do khác) · `sang_loc` (tiêu đề–tóm tắt:
chon|loai) · `lay_toan_van` (khong_lay_duoc khi không lấy được toàn văn) · `toan_van` (chon|loai, loại PHẢI có lý do).

Giới hạn: không đọc toàn văn, không chấm nguy cơ sai lệch; tra sống chỉ có PubMed và Europe PMC (CSDL khác dùng tệp
xuất); số «nghiên cứu» = số giá trị `nghien_cuu` khác nhau (trống ⇒ mỗi báo cáo một nghiên cứu). Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

#: Giai đoạn sổ sàng lọc và quyết định hợp lệ của từng giai đoạn.
GIAI_DOAN = {
    "truoc_sang_loc": ("loai",),
    "sang_loc": ("chon", "loai"),
    "lay_toan_van": ("lay_duoc", "khong_lay_duoc"),
    "toan_van": ("chon", "loai"),
}
COT_SO = ("ma", "giai_doan", "quyet_dinh", "ly_do", "nghien_cuu")
TEP_DUY_NHAT = "_prisma_ban_ghi_duy_nhat.csv"
TEP_CAN_SANG_LOC = "_prisma_can_sang_loc.csv"
TEP_DONG = "_prisma_dong.csv"
TEP_KQ = "_prisma_ket_qua.json"
CHUAN = "PRISMA 2020 (Page MJ et al. BMJ 2021;372:n71, PMID 33782057)"
DISCLAIMER = "Cần bác sĩ kiểm chứng."
#: Điểm cuối tìm của Europe PMC — dùng để đọc `hitCount` (số bài khớp thật) khi connector không có count_hits.
EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


class LoiPrisma(ValueError):
    """Đầu vào không dùng được (tệp hỏng, nguồn giả lập, sổ sai khuôn) — dừng và nói rõ, không đoán."""


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 1. CHUẨN HOÁ ĐỊNH DANH
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def chuan_doi(s: Optional[str]) -> Optional[str]:
    """DOI về dạng so sánh được: chữ thường, bỏ tiền tố URL/«doi:», bỏ dấu câu cuối. Không phải DOI ⇒ None."""
    if not s:
        return None
    t = s.strip().lower()
    t = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", t)
    t = t.rstrip(".;, ")
    return t if re.match(r"^10\.\d{4,9}/\S+$", t) else None


def chuan_pmid(s: Optional[str]) -> Optional[str]:
    t = (s or "").strip()
    return t if re.fullmatch(r"\d{1,9}", t) else None


def chuan_tieu_de(s: Optional[str]) -> str:
    """Tiêu đề so sánh được: bỏ dấu, chữ thường, chỉ giữ chữ-số và một khoảng trắng."""
    t = unicodedata.normalize("NFKD", s or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t)).strip()


def _nam(s: Optional[str]) -> str:
    m = re.search(r"(19|20)\d{2}", s or "")
    return m.group(0) if m else ""


def _ban_ghi(nguon: str, tieu_de: str = "", nam: str = "", doi: str = "", pmid: str = "") -> Dict[str, Any]:
    return {"nguon": nguon, "tieu_de": (tieu_de or "").strip(), "nam": _nam(nam), "doi": chuan_doi(doi),
            "pmid": chuan_pmid(pmid)}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2. ĐỌC TỆP XUẤT CỦA CSDL
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def doc_ris(van_ban: str, nguon: str) -> List[Dict[str, Any]]:
    """RIS: mỗi bản ghi mở bằng `TY  -`, đóng bằng `ER  -`. Lấy TI/T1, PY/Y1/DA, DO, AN/PMID (khi là số)."""
    ra: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, str]] = None
    for dong in van_ban.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  -\s?(.*)$", dong)
        if not m:
            continue
        the, gt = m.group(1), m.group(2).strip()
        if the == "TY":
            cur = {}
        elif the == "ER":
            if cur is not None:
                ra.append(_ban_ghi(nguon, cur.get("TI", ""), cur.get("PY", ""), cur.get("DO", ""), cur.get("AN", "")))
            cur = None
        elif cur is not None:
            khoa = {"T1": "TI", "Y1": "PY", "DA": "PY"}.get(the, the)
            if khoa in ("TI", "PY", "DO", "AN") and khoa not in cur:
                cur[khoa] = gt
    if cur is not None:
        raise LoiPrisma(f"RIS của «{nguon}» có bản ghi không đóng bằng «ER  -» — tệp bị cắt?")
    return ra


def doc_medline(van_ban: str, nguon: str) -> List[Dict[str, Any]]:
    """Định dạng MEDLINE của PubMed (.nbib/.txt): bản ghi mở bằng `PMID-`; TI có thể xuống dòng (6 dấu cách)."""
    ra: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, str]] = None
    the_cuoi = ""
    for dong in van_ban.splitlines():
        m = re.match(r"^([A-Z]{2,4})\s*-\s(.*)$", dong)
        if m:
            the, gt = m.group(1), m.group(2).strip()
            if the == "PMID":
                if cur is not None:
                    ra.append(_ban_ghi(nguon, cur.get("TI", ""), cur.get("DP", ""), cur.get("DOI", ""),
                                       cur.get("PMID", "")))
                cur = {"PMID": gt}
            elif cur is not None:
                if the in ("TI", "DP") and the not in cur:
                    cur[the] = gt
                elif the in ("AID", "LID") and gt.endswith("[doi]") and "DOI" not in cur:
                    cur["DOI"] = gt[: -len("[doi]")].strip()
            the_cuoi = the
        elif dong.startswith("      ") and cur is not None and the_cuoi == "TI":
            cur["TI"] = cur.get("TI", "") + " " + dong.strip()
    if cur is not None:
        ra.append(_ban_ghi(nguon, cur.get("TI", ""), cur.get("DP", ""), cur.get("DOI", ""), cur.get("PMID", "")))
    return ra


def doc_csv(van_ban: str, nguon: str) -> List[Dict[str, Any]]:
    """CSV có tiêu đề cột; nhận title/tieu_de, year/nam, doi, pmid (không phân biệt hoa thường)."""
    doc = csv.DictReader(io.StringIO(van_ban))
    cot = {c.lower().strip(): c for c in (doc.fieldnames or [])}

    def lay(r: Dict[str, str], *ten: str) -> str:
        for t in ten:
            if t in cot:
                return r.get(cot[t]) or ""
        return ""

    if not any(t in cot for t in ("title", "tieu_de")):
        raise LoiPrisma(f"CSV của «{nguon}» thiếu cột title/tieu_de")
    return [_ban_ghi(nguon, lay(r, "title", "tieu_de"), lay(r, "year", "nam", "publication year"),
                     lay(r, "doi"), lay(r, "pmid", "pubmed id")) for r in doc]


def doc_tep(tep: Path, nguon: str) -> List[Dict[str, Any]]:
    try:
        van_ban = Path(tep).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise LoiPrisma(f"không đọc được tệp «{tep}» của «{nguon}»: {exc}") from exc
    duoi = Path(tep).suffix.lower()
    if duoi == ".csv":
        return doc_csv(van_ban, nguon)
    if re.search(r"^TY  -", van_ban, re.M):
        return doc_ris(van_ban, nguon)
    if re.search(r"^PMID-", van_ban, re.M):
        return doc_medline(van_ban, nguon)
    raise LoiPrisma(f"không nhận ra định dạng tệp «{tep}» (chỉ nhận RIS, MEDLINE/.nbib, CSV)")


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3. TRA SỐNG (PubMed · Europe PMC) — từ chối nguồn giả lập
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _may_khach_that(ten: str):  # pragma: no cover — cần mạng/cấu hình thật
    goc = Path(__file__).resolve().parents[1]
    if str(goc) not in sys.path:
        sys.path.insert(0, str(goc))
    if ten == "pubmed":
        from app.sources.pubmed import PubMedClient  # noqa: PLC0415

        return PubMedClient()
    if ten == "europepmc":
        from app.sources.europepmc import EuropePMCClient  # noqa: PLC0415

        return EuropePMCClient()
    raise LoiPrisma(f"chưa có connector tra sống cho «{ten}» — dùng tệp xuất của CSDL đó")


def _so_nguyen(x: Any) -> Optional[int]:
    """Số nguyên không âm hoặc None — không bao giờ đoán 0 từ giá trị hỏng."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        n = int(str(x).strip())
    except (TypeError, ValueError):
        return None
    return n if n >= 0 else None


def dem_hit(kh: Any, ten: str, truy_van: str) -> Optional[int]:
    """Số bài khớp THẬT của ĐÚNG truy vấn đã tải — cùng điều kiện với lệnh tải (không thêm bộ lọc loại bài).

    Chạy thật 10/12/2026 lộ lỗi: PubMedClient.count_hits mặc định cộng bộ lọc loại bài (SR/MA…) nên báo «hit 1»
    trong khi lệnh tải không lọc lấy về 28 bản ghi ⇒ «bị cắt» luôn sai. Europe PMC không có count_hits ⇒ đọc
    `hitCount` của chính điểm cuối tìm. Không đếm được ⇒ None (chưa biết), KHÔNG suy ra 0.
    """
    if hasattr(kh, "count_hits"):
        try:
            try:
                return _so_nguyen(kh.count_hits(truy_van, pubtype_filter=None))
            except TypeError:  # connector không nhận pubtype_filter ⇒ vốn không lọc loại bài
                return _so_nguyen(kh.count_hits(truy_van))
        except Exception:  # noqa: BLE001 — không đếm được hit ⇒ None, không đoán
            return None
    if ten == "europepmc" and hasattr(kh, "http"):
        try:
            data = kh.http.get_json(EPMC_SEARCH, params={"query": truy_van, "format": "json", "pageSize": 1,
                                                         "resultType": "idlist"})
        except Exception:  # noqa: BLE001
            return None
        return _so_nguyen((data or {}).get("hitCount") if isinstance(data, dict) else None)
    return None


def tim(truy_van: str, nguon: Sequence[str], toi_da: int = 500,
        may_khach: Optional[Callable[[str], Any]] = None) -> Dict[str, Any]:
    """Tra sống từng nguồn; trả bản ghi + nhật ký PRISMA-S (nguồn, truy vấn, ngày, số hit, số đã tải, bị cắt)."""
    may_khach = may_khach or _may_khach_that
    ban_ghi: List[Dict[str, Any]] = []
    nhat_ky: List[Dict[str, Any]] = []
    for ten in nguon:
        kh = may_khach(ten)
        if getattr(kh, "use_mock", False):
            raise LoiPrisma(f"nguồn «{ten}» đang ở chế độ GIẢ LẬP — số PRISMA không dựng trên bản ghi giả")
        so_hit = dem_hit(kh, ten, truy_van)
        try:
            kq = kh.search(truy_van, max_results=toi_da, pubtype_filter=None)
        except TypeError:
            kq = kh.search(truy_van, max_results=toi_da)
        bg = [_ban_ghi(ten, getattr(r, "title", ""), getattr(r, "publication_date", "") or "",
                       getattr(r, "doi", "") or "", getattr(r, "pmid", "") or "") for r in kq]
        ban_ghi.extend(bg)
        nhat_ky.append({"nguon": ten, "truy_van": truy_van, "ngay": date.today().isoformat(), "so_hit": so_hit,
                        "da_tai": len(bg), "bi_cat": None if so_hit is None else len(bg) < so_hit})
    return {"ban_ghi": ban_ghi, "nhat_ky": nhat_ky}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4. LOẠI TRÙNG
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _khoa_td(b: Dict[str, Any]) -> Optional[str]:
    t = chuan_tieu_de(b["tieu_de"])
    if len(t) < 12:  # tiêu đề quá ngắn không đủ phân biệt ⇒ không dùng để gộp
        return None
    return "td:" + hashlib.sha1(f"{t}|{b['nam']}".encode()).hexdigest()[:12]


def _bi_danh(b: Dict[str, Any]) -> List[str]:
    ra = []
    if b["doi"]:
        ra.append("doi:" + b["doi"])
    if b["pmid"]:
        ra.append("pmid:" + b["pmid"])
    td = _khoa_td(b)
    if td:
        ra.append(td)
    return ra


def loai_trung(ban_ghi: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Gom cụm bản ghi chung bất kỳ bí danh nào (DOI · PMID · tiêu đề+năm). Bản ghi không có bí danh nào là duy nhất."""
    cha = list(range(len(ban_ghi)))

    def goc(i: int) -> int:
        while cha[i] != i:
            cha[i] = cha[cha[i]]
            i = cha[i]
        return i

    gap: Dict[str, int] = {}
    for i, b in enumerate(ban_ghi):
        for k in _bi_danh(b):
            if k in gap:
                a, c = goc(gap[k]), goc(i)
                if a != c:
                    cha[c] = a
            else:
                gap[k] = i
    cum: Dict[int, List[int]] = {}
    for i in range(len(ban_ghi)):
        cum.setdefault(goc(i), []).append(i)
    duy_nhat: List[Dict[str, Any]] = []
    for so, cac in enumerate(sorted(cum.values(), key=lambda x: x[0]), start=1):
        bg = [ban_ghi[i] for i in cac]
        dai = max(bg, key=lambda b: (bool(b["doi"]), bool(b["pmid"]), len(b["tieu_de"])))
        bi_danh = sorted({k for b in bg for k in _bi_danh(b)})
        ma = next((k for k in bi_danh if k.startswith("doi:")), None) or next(
            (k for k in bi_danh if k.startswith("pmid:")), None) or (bi_danh[0] if bi_danh else f"bg:{so:05d}")
        duy_nhat.append({"ma": ma, "bi_danh": bi_danh or [ma], "tieu_de": dai["tieu_de"], "nam": dai["nam"],
                         "doi": dai["doi"] or "", "pmid": dai["pmid"] or "",
                         "nguon": sorted({b["nguon"] for b in bg}), "so_ban_sao": len(bg)})
    return {"duy_nhat": duy_nhat, "trung": len(ban_ghi) - len(duy_nhat)}


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 5. SỔ SÀNG LỌC → SỐ PRISMA 2020
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def doc_so_sang_loc(tep: Path) -> List[Dict[str, str]]:
    try:
        van_ban = Path(tep).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise LoiPrisma(f"không đọc được sổ sàng lọc «{tep}»: {exc}") from exc
    doc = csv.DictReader(io.StringIO(van_ban))
    thieu = [c for c in ("ma", "giai_doan", "quyet_dinh") if c not in (doc.fieldnames or [])]
    if thieu:
        raise LoiPrisma(f"sổ sàng lọc thiếu cột {', '.join(thieu)}")
    return [{c: (r.get(c) or "").strip() for c in COT_SO} for r in doc]


def _sach(s: str) -> str:
    """Lý do đưa vào hộp sơ đồ: bỏ ký tự phân tách của `bieu_do_bao_cao._ly_do` (: = ;)."""
    return re.sub(r"\s+", " ", re.sub(r"[:=;]", ",", s)).strip(" ,") or "không ghi lý do"


def _dem_ly_do(ds: Iterable[str]) -> List[Tuple[str, int]]:
    dem: Dict[str, int] = {}
    for x in ds:
        dem[_sach(x)] = dem.get(_sach(x), 0) + 1
    return sorted(dem.items(), key=lambda kv: (-kv[1], kv[0]))


def tinh_so_prisma(ban_ghi: Sequence[Dict[str, Any]], so: Sequence[Dict[str, str]],
                   nhat_ky: Sequence[Dict[str, Any]] = ()) -> Dict[str, Any]:
    """Đếm hộp PRISMA 2020 từ bản ghi đã nhập + sổ quyết định; kiểm sổ đủ/nhất quán. Không bao giờ tự quyết bài."""
    lt = loai_trung(ban_ghi)
    duy_nhat = lt["duy_nhat"]
    bi_danh = {k: d["ma"] for d in duy_nhat for k in d["bi_danh"]}
    loi: List[str] = []
    qd: Dict[str, Dict[str, Dict[str, str]]] = {g: {} for g in GIAI_DOAN}
    for i, r in enumerate(so, start=2):
        g, q = r["giai_doan"], r["quyet_dinh"]
        if g not in GIAI_DOAN:
            loi.append(f"dòng {i}: giai_doan «{g}» không hợp lệ ({' | '.join(GIAI_DOAN)})")
            continue
        if q not in GIAI_DOAN[g]:
            loi.append(f"dòng {i}: quyết định «{q}» không hợp lệ ở «{g}» ({' | '.join(GIAI_DOAN[g])})")
            continue
        ma = bi_danh.get(r["ma"])
        if ma is None:
            loi.append(f"dòng {i}: mã «{r['ma']}» không có trong bản ghi đã nhập")
            continue
        cu = qd[g].get(ma)
        if cu is not None and cu["quyet_dinh"] != q:
            loi.append(f"dòng {i}: «{ma}» có hai quyết định trái nhau ở «{g}»")
            continue
        if g == "toan_van" and q == "loai" and not r["ly_do"]:
            loi.append(f"dòng {i}: «{ma}» loại ở toàn văn nhưng không ghi lý do (PRISMA 2020 mục 16a)")
        if g == "truoc_sang_loc" and not r["ly_do"]:
            loi.append(f"dòng {i}: «{ma}» loại trước sàng lọc nhưng không ghi lý do (công cụ tự động/lý do khác)")
        qd[g][ma] = r

    tat_ca = [d["ma"] for d in duy_nhat]
    loai_truoc = [m for m in tat_ca if m in qd["truoc_sang_loc"]]
    sang_loc = [m for m in tat_ca if m not in qd["truoc_sang_loc"]]
    thieu_sl = [m for m in sang_loc if m not in qd["sang_loc"]]
    loai_sl = [m for m in sang_loc if qd["sang_loc"].get(m, {}).get("quyet_dinh") == "loai"]
    tim_tv = [m for m in sang_loc if qd["sang_loc"].get(m, {}).get("quyet_dinh") == "chon"]
    khong_lay = [m for m in tim_tv if qd["lay_toan_van"].get(m, {}).get("quyet_dinh") == "khong_lay_duoc"]
    danh_gia = [m for m in tim_tv if m not in khong_lay]
    thieu_tv = [m for m in danh_gia if m not in qd["toan_van"]]
    loai_tv = [m for m in danh_gia if qd["toan_van"].get(m, {}).get("quyet_dinh") == "loai"]
    dua_vao = [m for m in danh_gia if qd["toan_van"].get(m, {}).get("quyet_dinh") == "chon"]
    for g, sau in (("sang_loc", set(loai_truoc)), ("lay_toan_van", set(loai_sl) | set(loai_truoc)),
                   ("toan_van", set(loai_sl) | set(loai_truoc) | set(khong_lay))):
        for m in qd[g]:
            if m in sau:
                loi.append(f"«{m}» đã ra khỏi luồng ở bước trước nhưng còn quyết định ở «{g}»")
    nghien_cuu = {qd["toan_van"][m]["nghien_cuu"] or m for m in dua_vao}

    theo_nguon: Dict[str, int] = {}
    for b in ban_ghi:
        theo_nguon[b["nguon"]] = theo_nguon.get(b["nguon"], 0) + 1
    so_hop = {
        "dinh_danh_theo_nguon": theo_nguon, "dinh_danh": len(ban_ghi), "trung": lt["trung"],
        "loai_truoc_sang_loc": _dem_ly_do(qd["truoc_sang_loc"][m]["ly_do"] for m in loai_truoc),
        "sang_loc": len(sang_loc), "loai_sang_loc": len(loai_sl), "tim_toan_van": len(tim_tv),
        "khong_lay_duoc": len(khong_lay), "danh_gia_toan_van": len(danh_gia),
        "loai_toan_van": _dem_ly_do(qd["toan_van"][m]["ly_do"] for m in loai_tv),
        "bao_cao_dua_vao": len(dua_vao), "nghien_cuu_dua_vao": len(nghien_cuu),
    }
    bi_cat = [n["nguon"] for n in nhat_ky if n.get("bi_cat")]
    # Nhật ký có khoá bi_cat = None: không đếm được số hit ⇒ chưa chứng minh đã tải trọn — không phải «không bị cắt».
    chua_ro_cat = [n["nguon"] for n in nhat_ky if "bi_cat" in n and n["bi_cat"] is None]
    con_thieu = {"sang_loc": thieu_sl, "toan_van": thieu_tv}
    if loi:
        trang_thai = "LOI_SO"
    elif bi_cat or chua_ro_cat or thieu_sl or thieu_tv or not ban_ghi:
        trang_thai = "CHUA_DAT"
    else:
        trang_thai = "DAT"
    return {"trang_thai": trang_thai, "so_hop": so_hop, "loi": loi, "con_thieu": con_thieu, "bi_cat": bi_cat,
            "chua_ro_cat": chua_ro_cat,
            "nhat_ky_tim": list(nhat_ky), "duy_nhat": duy_nhat, "chuan": CHUAN, "luu_y": DISCLAIMER}


def dong_luong(so_hop: Dict[str, Any]) -> List[Dict[str, str]]:
    """Bảng dòng cho `bieu_do_bao_cao` (cột buoc · n · loai · ly_do) theo đúng thứ tự hộp PRISMA 2020."""
    nguon = "; ".join(f"{k} {v}" for k, v in sorted(so_hop["dinh_danh_theo_nguon"].items()))
    truoc = [("Trùng lặp", so_hop["trung"])] + list(so_hop["loai_truoc_sang_loc"])
    n_truoc = sum(n for _, n in truoc)

    def ld(ds: Sequence[Tuple[str, int]]) -> str:
        return "; ".join(f"{t}: {n}" for t, n in ds if n)

    return [
        {"buoc": f"Bản ghi xác định từ CSDL ({nguon.replace(';', ',')})", "n": str(so_hop["dinh_danh"]),
         "loai": "chinh", "ly_do": ""},
        {"buoc": "Bản ghi loại trước sàng lọc", "n": str(n_truoc), "loai": "loai", "ly_do": ld(truoc)},
        {"buoc": "Bản ghi được sàng lọc", "n": str(so_hop["sang_loc"]), "loai": "chinh", "ly_do": ""},
        {"buoc": "Bản ghi bị loại (tiêu đề–tóm tắt)", "n": str(so_hop["loai_sang_loc"]), "loai": "loai",
         "ly_do": ""},
        {"buoc": "Báo cáo cần tìm toàn văn", "n": str(so_hop["tim_toan_van"]), "loai": "chinh", "ly_do": ""},
        {"buoc": "Báo cáo không lấy được toàn văn", "n": str(so_hop["khong_lay_duoc"]), "loai": "loai", "ly_do": ""},
        {"buoc": "Báo cáo được đánh giá đủ điều kiện", "n": str(so_hop["danh_gia_toan_van"]), "loai": "chinh",
         "ly_do": ""},
        {"buoc": "Báo cáo bị loại (toàn văn)", "n": str(sum(n for _, n in so_hop["loai_toan_van"])),
         "loai": "loai", "ly_do": ld(so_hop["loai_toan_van"])},
        {"buoc": f"Đưa vào tổng quan: {so_hop['nghien_cuu_dua_vao']} nghiên cứu", "n": str(so_hop["bao_cao_dua_vao"]),
         "loai": "chinh", "ly_do": ""},
    ]


def kiem_so_hoc(dong: Sequence[Dict[str, str]]) -> List[str]:
    import bieu_do_bao_cao as BBC  # noqa: PLC0415 — dùng CHÍNH bộ kiểm số học của sơ đồ luồng

    return BBC.kiem_so_hoc_luong(dong)["loi"]


def ap_so_hoc(kq: Dict[str, Any]) -> Dict[str, Any]:
    """Kiểm số học sơ đồ CHỈ khi luồng đã trọn (mọi bản ghi/báo cáo có quyết định).

    Chạy thật 10/12/2026: 513 bản ghi chưa sàng lọc bị bộ kiểm số học đọc thành «Báo cáo cần tìm toàn văn n = 0 nhưng
    513 − 0 = 513» ⇒ LOI_SO — luồng DỞ bị báo là SAI SỐ. Luồng chưa trọn ⇒ «chưa kiểm» (không phải đạt), trạng thái giữ
    CHUA_DAT; lỗi quyết định thật vẫn do `tinh_so_prisma` bắt (LOI_SO từ `loi`).
    """
    luong_do = bool(kq["con_thieu"]["sang_loc"] or kq["con_thieu"]["toan_van"])
    if luong_do:
        kq["loi_so_hoc"] = []
        kq["so_hoc"] = "CHUA_KIEM"
        return kq
    kq["loi_so_hoc"] = kiem_so_hoc(dong_luong(kq["so_hop"]))
    kq["so_hoc"] = "LOI" if kq["loi_so_hoc"] else "DAT"
    if kq["loi_so_hoc"]:
        kq["trang_thai"] = "LOI_SO"
    return kq


# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 6. GHI TỆP + CLI
# ════════════════════════════════════════════════════════════════════════════════════════════════════════════════
def _ghi_csv(tep: Path, cot: Sequence[str], dong: Iterable[Dict[str, Any]]) -> None:
    with open(tep, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cot), extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in dong:
            w.writerow(r)


def ghi_ket_qua(kq: Dict[str, Any], ra: Path, ve: Optional[Path] = None) -> Dict[str, str]:
    ra.mkdir(parents=True, exist_ok=True)
    cot_bg = ("ma", "tieu_de", "nam", "doi", "pmid", "nguon", "so_ban_sao")
    bang = [{**d, "nguon": "; ".join(d["nguon"])} for d in kq["duy_nhat"]]
    _ghi_csv(ra / TEP_DUY_NHAT, cot_bg, bang)
    thieu = set(kq["con_thieu"]["sang_loc"]) | set(kq["con_thieu"]["toan_van"])
    mau = [{**d, "giai_doan": "sang_loc" if d["ma"] in kq["con_thieu"]["sang_loc"] else "toan_van",
            "quyet_dinh": "", "ly_do": ""} for d in bang if d["ma"] in thieu]
    _ghi_csv(ra / TEP_CAN_SANG_LOC, ("ma", "giai_doan", "quyet_dinh", "ly_do", "tieu_de", "nam", "doi", "pmid"), mau)
    dong = dong_luong(kq["so_hop"])
    _ghi_csv(ra / TEP_DONG, ("buoc", "n", "loai", "ly_do"), dong)
    ten = {"duy_nhat": str(ra / TEP_DUY_NHAT), "can_sang_loc": str(ra / TEP_CAN_SANG_LOC), "dong": str(ra / TEP_DONG)}
    if ve is not None and kq["trang_thai"] == "DAT":
        import bieu_do_bao_cao as BBC  # noqa: PLC0415

        BBC.ve_so_do_luong(dong, ve, chuan=CHUAN)
        ten["so_do"] = str(ve)
    (ra / TEP_KQ).write_text(json.dumps({k: v for k, v in kq.items() if k != "duy_nhat"}, ensure_ascii=False,
                                        indent=2) + "\n", encoding="utf-8", newline="\n")
    ten["ket_qua"] = str(ra / TEP_KQ)
    return ten


def in_bao_cao(kq: Dict[str, Any]) -> str:
    s = kq["so_hop"]
    dau = {"DAT": "🟢", "CHUA_DAT": "🟡", "LOI_SO": "🔴"}[kq["trang_thai"]]
    dong = [f"{dau} PRISMA tự động: {kq['trang_thai']} — {s['dinh_danh']} bản ghi từ "
            f"{len(s['dinh_danh_theo_nguon'])} nguồn · trùng {s['trung']} · sàng lọc {s['sang_loc']} · "
            f"đánh giá toàn văn {s['danh_gia_toan_van']} · đưa vào {s['nghien_cuu_dua_vao']} nghiên cứu "
            f"({s['bao_cao_dua_vao']} báo cáo)"]
    for x in kq["loi"]:
        dong.append(f"  🔴 {x}")
    if kq["con_thieu"]["sang_loc"] or kq["con_thieu"]["toan_van"]:
        dong.append(f"  🟡 còn {len(kq['con_thieu']['sang_loc'])} bản ghi chưa sàng lọc, "
                    f"{len(kq['con_thieu']['toan_van'])} báo cáo chưa có quyết định toàn văn — "
                    f"mẫu ở {TEP_CAN_SANG_LOC}")
    for n in kq["bi_cat"]:
        dong.append(f"  🟡 nguồn «{n}» bị cắt (đã tải < số hit) — xuất trọn từ CSDL hoặc tăng --toi-da")
    for n in kq.get("chua_ro_cat", []):
        dong.append(f"  🟡 nguồn «{n}» không đếm được số hit — chưa chứng minh đã tải trọn; xuất trọn từ CSDL")
    if kq.get("so_hoc") == "CHUA_KIEM":
        dong.append("  ⚪ số học sơ đồ: chưa kiểm — luồng còn bản ghi chưa có quyết định (không phải đạt)")
    for x in kq.get("loi_so_hoc", []):
        dong.append(f"  🔴 số học sơ đồ: {x}")
    dong.append(f"Chuẩn: {kq['chuan']}. {DISCLAIMER}")
    return "\n".join(dong)


def _cap(s: str) -> Tuple[str, Path]:
    if "=" not in s:
        raise LoiPrisma(f"--nguon phải dạng TEN=TEP (gặp «{s}»)")
    ten, tep = s.split("=", 1)
    return ten.strip(), Path(tep.strip())


def main(argv: Optional[Sequence[str]] = None, may_khach: Optional[Callable[[str], Any]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="PRISMA 2020 tự động: nhập nhiều CSDL → loại trùng → sổ sàng lọc → số.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    th = sub.add_parser("tong-hop", help="đọc tệp xuất CSDL + sổ sàng lọc, điền số PRISMA")
    th.add_argument("--nguon", action="append", default=[], metavar="TEN=TEP")
    th.add_argument("--so-sang-loc", type=Path)
    th.add_argument("--nhat-ky-tim", type=Path, help="JSON nhật ký PRISMA-S do lệnh «tim» ghi")
    th.add_argument("--ra", type=Path)
    th.add_argument("--ve", type=Path, help="vẽ sơ đồ (PNG/PDF/SVG) khi trạng thái ĐẠT")
    th.add_argument("--json", action="store_true")
    tm = sub.add_parser("tim", help="tra sống PubMed/Europe PMC, ghi CSV từng nguồn + nhật ký PRISMA-S")
    tm.add_argument("--truy-van", required=True)
    tm.add_argument("--csdl", default="pubmed", help="danh sách cách nhau dấu phẩy: pubmed,europepmc")
    tm.add_argument("--toi-da", type=int, default=500)
    tm.add_argument("--ra", type=Path, required=True)
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 3 if exc.code else 0
    try:
        if a.lenh == "tim":
            kq = tim(a.truy_van, [x.strip() for x in a.csdl.split(",") if x.strip()], a.toi_da, may_khach)
            a.ra.mkdir(parents=True, exist_ok=True)
            for ten in {b["nguon"] for b in kq["ban_ghi"]} | {n["nguon"] for n in kq["nhat_ky"]}:
                _ghi_csv(a.ra / f"{ten}.csv", ("title", "year", "doi", "pmid"),
                         ({"title": b["tieu_de"], "year": b["nam"], "doi": b["doi"] or "", "pmid": b["pmid"] or ""}
                          for b in kq["ban_ghi"] if b["nguon"] == ten))
            (a.ra / "nhat_ky_tim.json").write_text(json.dumps(kq["nhat_ky"], ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8", newline="\n")
            for n in kq["nhat_ky"]:
                cat = {True: " — BỊ CẮT", None: " — CHƯA BIẾT có bị cắt (không đếm được hit)"}.get(n["bi_cat"], "")
                print(f"{n['nguon']}: {n['da_tai']} bản ghi (hit {n['so_hit']}){cat}")
            print(DISCLAIMER)
            return 1 if any(n["bi_cat"] is not False for n in kq["nhat_ky"]) else 0
        if not a.nguon:
            print("cần ít nhất một --nguon TEN=TEP", file=sys.stderr)
            return 3
        ban_ghi: List[Dict[str, Any]] = []
        for s in a.nguon:
            ten, tep = _cap(s)
            ban_ghi.extend(doc_tep(tep, ten))
        so = doc_so_sang_loc(a.so_sang_loc) if a.so_sang_loc else []
        nhat_ky = json.loads(a.nhat_ky_tim.read_text(encoding="utf-8")) if a.nhat_ky_tim else []
    except LoiPrisma as exc:
        print(f"🔴 {exc}", file=sys.stderr)
        return 2
    kq = tinh_so_prisma(ban_ghi, so, nhat_ky)
    ap_so_hoc(kq)
    if a.ra:
        kq["tep"] = ghi_ket_qua(kq, a.ra, a.ve)
    if a.json:
        print(json.dumps({k: v for k, v in kq.items() if k != "duy_nhat"}, ensure_ascii=False, indent=2))
    else:
        print(in_bao_cao(kq))
    return 0 if kq["trang_thai"] == "DAT" else 1


if __name__ == "__main__":
    sys.exit(main())
