# -*- coding: utf-8 -*-
"""Engine «Bản đồ chứng cứ» (Evidence Mapping) — ma trận can thiệp/phơi nhiễm × kết cục × thiết kế — 08/12/2026.

Vì sao có tệp này
-----------------
Sổ yêu cầu YC-17 (bác sĩ liệt kê «Evidence Mapping»). Trước đây bảng tổng hợp bằng chứng G0-T3 chỉ có PMID × thiết kế
× mức liên quan và số hit theo nhánh tìm — chưa có ma trận can thiệp/phơi nhiễm × kết cục × thiết kế, chưa có bản đồ
khoảng trống.

Căn cứ (tra PubMed ngày 08/12/2026, đã kiểm rút bài)
---------------------------------------------------
- Snilstveit B, Vojtkova M, Bhavsar A, Stevenson J, Gaarder M. Evidence & Gap Maps: a tool for promoting evidence
  informed policy and strategic research agendas. J Clin Epidemiol. 2016;79:120-9. PMID 27387966,
  doi:10.1016/j.jclinepi.2016.05.015 — bản đồ dựng quanh một KHUNG các loại can thiệp × kết cục; khoảng trống là ô ít
  hoặc không có chứng cứ.
- White H, Albers B, Gaarder M, et al. Guidance for producing a Campbell evidence and gap map. Campbell Syst Rev.
  2020;16(4):e1125. PMID 37016607, doi:10.1002/cl2.1125 — bản đồ theo nguyên tắc của tổng quan hệ thống: PICOS, tìm
  TOÀN DIỆN, sàng lọc theo tiêu chí tường minh, MÃ HOÁ có hệ thống.
- Miake-Lye IM, Hempel S, Shanman R, Shekelle PG. What is an evidence map? Syst Rev. 2016;5:28. PMID 26864942,
  doi:10.1186/s13643-016-0204-x — bản đồ chứng cứ: tìm có hệ thống một lĩnh vực để nhận diện khoảng trống, trình bày
  dạng bảng/hình dễ dùng.

Engine làm gì (và không làm gì)
-------------------------------
- TRỤC do người khai: `khung_ban_do` trong tệp T3 (agent `tong-quan-y-van` đề xuất, PI duyệt) hoặc tệp `--khung`. Máy
  KHÔNG tự đặt trục — không có khung ⇒ CHUA_KHAI_TRUC, chỉ in phân bố thiết kế × mức liên quan.
- Xếp bản ghi vào ô: mã hoá TƯỜNG MINH của agent trên bản ghi (`can_thiep`, `ket_cuc`) được ưu tiên; không có thì khớp
  từ khoá của khung trên tiêu đề + tóm tắt (nhãn `cach_xep`). Mã lạ được báo, không lặng lẽ bỏ. Bản ghi không khớp đủ
  hai trục nằm ở `chua_xep` kèm lý do — không rơi mất.
- Thiết kế chuẩn hoá từ `thiet_ke_that` bằng luật; không xếp được ⇒ CHUA_RO (không đoán).
- Ô trống = «không thấy trong TẬP TÌM G0», KHÔNG phải «không có chứng cứ»: tập G0 không phải tìm toàn diện (White 2020).
- Không chấm chất lượng hay độ chắc chắn (GRADE) — bản đồ chỉ mô tả có gì, ở đâu. Không phải cổng chặn. Cần bác sĩ kiểm
  chứng.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

GOC = Path(__file__).resolve().parents[1]

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PHIEN_BAN = "2026.1"
CAN_CU = [
    "Snilstveit B, et al. J Clin Epidemiol. 2016;79:120-9. PMID 27387966. doi:10.1016/j.jclinepi.2016.05.015",
    "White H, et al. Campbell Syst Rev. 2020;16(4):e1125. PMID 37016607. doi:10.1002/cl2.1125",
    "Miake-Lye IM, et al. Syst Rev. 2016;5:28. PMID 26864942. doi:10.1186/s13643-016-0204-x",
]
PHAM_VI = ("tập tìm G0 sau sàng lọc — KHÔNG phải tìm toàn diện; ô trống nghĩa là «không thấy trong tập tìm», không "
           "phải «không có chứng cứ» (White 2020: bản đồ chuẩn đòi tìm toàn diện)")

# Kết luận
CHUA_KHAI_TRUC = "CHUA_KHAI_TRUC"
CO_KHOANG_TRONG = "CO_KHOANG_TRONG"
MOI_O_CO_TRUC_TIEP = "MOI_O_CO_TRUC_TIEP"

# Trạng thái ô
TRONG_TAP_TIM = "TRONG_TAP_TIM"        # 0 bản ghi trong tập tìm — KHÔNG có nghĩa «không có chứng cứ»
CHI_GIAN_TIEP = "CHI_GIAN_TIEP"        # có bản ghi nhưng không bản ghi nào liên quan trực tiếp
CO_TRUC_TIEP = "CO_TRUC_TIEP"

# Thiết kế — thuật ngữ thiết kế XUẤT HIỆN SỚM NHẤT trong mô tả thắng («Cắt ngang trên số liệu nền cohort» là cắt
# ngang); trùng vị trí thì theo thứ tự luật («Tổng quan hệ thống» trước «tổng quan»); không khớp ⇒ CHUA_RO
THIET_KE = (
    ("SR_MA", "tổng quan hệ thống / phân tích gộp",
     re.compile(r"tổng\s+quan\s+hệ\s+thống|phân\s+tích\s+gộp|systematic\s+review|meta-?analy", re.I)),
    ("TONG_QUAN_KHAC", "tổng quan khác (phạm vi, tường thuật)",
     re.compile(r"scoping|tổng\s+quan|narrative\s+review", re.I)),
    ("HON_HOP", "phương pháp hỗn hợp", re.compile(r"phương\s+pháp\s+hỗn\s+hợp|mixed[\s-]+methods?", re.I)),
    ("HUONG_DAN", "hướng dẫn / đồng thuận",
     re.compile(r"hướng\s+dẫn|guideline|khuyến\s+cáo|đồng\s+thuận|consensus|standards?\s+of\s+care", re.I)),
    ("RCT", "thử nghiệm ngẫu nhiên",
     re.compile(r"thử\s+nghiệm\s+(?:lâm\s+sàng\s+)?ngẫu\s+nhiên|ngẫu\s+nhiên\s+(?:có\s+)?đối\s+chứng|ngẫu\s+nhiên\s+"
                r"cụm|randomi[sz]ed|\bRCT\b", re.I)),
    ("CAN_THIEP_KHONG_NN", "can thiệp không ngẫu nhiên",
     re.compile(r"trước\s*[-–—]\s*sau|before\s*[-–—]\s*after|bán\s+thực\s+nghiệm|quasi|chuỗi\s+thời\s+gian|"
                r"interrupted\s+time|non-?randomi[sz]ed|can\s+thiệp\s+không\s+ngẫu\s+nhiên", re.I)),
    ("DOAN_HE", "đoàn hệ", re.compile(r"đoàn\s+hệ|thuần\s+tập|cohort|longitudinal", re.I)),
    ("BENH_CHUNG", "bệnh–chứng", re.compile(r"bệnh\s*[-–—]?\s*chứng|case[\s-]+control", re.I)),
    ("CAT_NGANG", "cắt ngang / khảo sát",
     re.compile(r"cắt\s+ngang|cross[\s-]+sectional|khảo\s+sát|survey", re.I)),
    ("DINH_TINH", "định tính", re.compile(r"định\s+tính|qualitative|phỏng\s+vấn\s+sâu|nhóm\s+tiêu\s+điểm|focus\s+group",
                                          re.I)),
    ("Y_KIEN_HOI_NGHI", "xã luận / bình luận / hội nghị",
     re.compile(r"xã\s+luận|editorial|bình\s+luận|commentary|hội\s+nghị|conference", re.I)),
)
CHUA_RO = "CHUA_RO"
_NHAN_THIET_KE = {ma: nhan for ma, nhan, _ in THIET_KE} | {CHUA_RO: "chưa rõ thiết kế"}
LIEN_QUAN_TRUC_TIEP = "truc_tiep"
LIEN_QUAN_KHONG = "khong"
_NHOM_BAN_GHI = ("sang_loc", "nguon_bo_sung", "sang_loc_khong_loc")


def _nfc(x: Any) -> str:
    return unicodedata.normalize("NFC", str(x or "")).strip()


def phan_loai_thiet_ke(mo_ta: Any) -> str:
    """Mã thiết kế chuẩn hoá từ mô tả tự do `thiet_ke_that` — thuật ngữ thiết kế đứng sớm nhất thắng; không khớp luật
    nào ⇒ CHUA_RO (không đoán)."""
    t = _nfc(mo_ta)
    tot: Optional[Tuple[int, int, str]] = None
    for thu_tu, (ma, _nhan, rx) in enumerate(THIET_KE):
        m = rx.search(t)
        if m and (tot is None or (m.start(), thu_tu) < tot[:2]):
            tot = (m.start(), thu_tu, ma)
    return tot[2] if tot else CHUA_RO


def _ma_ban_ghi(bg: Dict[str, Any]) -> str:
    for k in ("pmid", "doi", "ma"):
        v = _nfc(bg.get(k))
        if v:
            return f"{'PMID ' if k == 'pmid' else ''}{v}"
    return ""


def ban_ghi_dua_vao(t3: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Bản ghi có liên quan (trực tiếp/gián tiếp) từ mọi nhóm của T3, khử trùng theo mã; bỏ lien_quan «khong».
    Trả (bản ghi, ghi chú)."""
    ra: List[Dict[str, Any]] = []
    da: Dict[str, Dict[str, Any]] = {}
    ghi: List[str] = []
    for nhom in _NHOM_BAN_GHI:
        for bg in t3.get(nhom) or []:
            if not isinstance(bg, dict):
                continue
            if _nfc(bg.get("lien_quan")) == LIEN_QUAN_KHONG:
                continue
            ma = _ma_ban_ghi(bg)
            if not ma:
                ghi.append(f"{nhom}: bản ghi không có PMID/DOI — bỏ qua")
                continue
            if ma in da:
                cu = da[ma]
                for k, v in bg.items():   # bổ sung trường thiếu, không ghi đè
                    cu.setdefault(k, v)
                continue
            moi = dict(bg, _ma=ma, _nhom=nhom)
            da[ma] = moi
            ra.append(moi)
    return ra, ghi


def _chuan_truc(truc: Any, ten: str, loi: List[str]) -> List[Dict[str, Any]]:
    ra: List[Dict[str, Any]] = []
    for i, m in enumerate(truc if isinstance(truc, list) else []):
        if not isinstance(m, dict) or not _nfc(m.get("ma")):
            loi.append(f"{ten}[{i}] thiếu «ma»")
            continue
        tk = [_nfc(x) for x in (m.get("tu_khoa") or []) if _nfc(x)]
        ra.append({"ma": _nfc(m["ma"]), "nhan": _nfc(m.get("nhan")) or _nfc(m["ma"]), "tu_khoa": tk})
    return ra


def doc_khung(khung: Any) -> Tuple[Optional[Dict[str, List[Dict[str, Any]]]], List[str]]:
    """Khung {truc_can_thiep: [{ma, nhan, tu_khoa}], truc_ket_cuc: [...]}; thiếu một trục ⇒ None."""
    loi: List[str] = []
    if not isinstance(khung, dict):
        return None, loi
    i = _chuan_truc(khung.get("truc_can_thiep"), "truc_can_thiep", loi)
    o = _chuan_truc(khung.get("truc_ket_cuc"), "truc_ket_cuc", loi)
    if not i or not o:
        loi.append("khung thiếu trục can thiệp/phơi nhiễm hoặc trục kết cục")
        return None, loi
    return {"I": i, "O": o}, loi


def _khop(tu_khoa: str, van_ban: str) -> bool:
    """Khớp nguyên từ, không phân biệt hoa thường (vd «ACE» không khớp «place»)."""
    return re.search(r"(?<!\w)" + re.escape(tu_khoa) + r"(?!\w)", van_ban, re.I) is not None


def _xep_truc(bg: Dict[str, Any], truc: List[Dict[str, Any]], khoa_ma: str, van_ban: str,
              loi: List[str]) -> Tuple[List[str], str]:
    """(mã ô của trục, cách xếp). Mã hoá tường minh của agent thắng từ khoá; mã lạ ⇒ báo lỗi."""
    hop_le = {m["ma"] for m in truc}
    tuong_minh = bg.get(khoa_ma)
    if tuong_minh:
        ma = [_nfc(x) for x in (tuong_minh if isinstance(tuong_minh, list) else [tuong_minh]) if _nfc(x)]
        la = [x for x in ma if x not in hop_le]
        if la:
            loi.append(f"{bg['_ma']}: mã {khoa_ma} không có trong khung: {', '.join(la)}")
        return [x for x in ma if x in hop_le], "ma_hoa_tuong_minh"
    return [m["ma"] for m in truc if any(_khop(t, van_ban) for t in m["tu_khoa"])], "tu_khoa"


def _trang_thai_o(ds: List[Dict[str, Any]]) -> str:
    if not ds:
        return TRONG_TAP_TIM
    if any(_nfc(b.get("lien_quan")) == LIEN_QUAN_TRUC_TIEP for b in ds):
        return CO_TRUC_TIEP
    return CHI_GIAN_TIEP


def _dem(gia_tri: Iterable[str]) -> Dict[str, int]:
    d: Dict[str, int] = {}
    for g in gia_tri:
        d[g] = d.get(g, 0) + 1
    return d


def lap_ban_do(t3: Dict[str, Any], khung: Any = None, tieu_de: Optional[Dict[str, str]] = None,
               study: str = "") -> Dict[str, Any]:
    """Bản đồ chứng cứ từ bảng tổng hợp T3. `khung` mặc định lấy `t3['khung_ban_do']`; `tieu_de` = {pmid: tiêu đề
    tiếng Anh} (từ G0_pubmed_raw.json) để khớp từ khoá."""
    ban_ghi, ghi = ban_ghi_dua_vao(t3 if isinstance(t3, dict) else {})
    for b in ban_ghi:
        b["_thiet_ke"] = phan_loai_thiet_ke(b.get("thiet_ke_that"))
    kq: Dict[str, Any] = {
        "engine": "ban_do_chung_cu", "phien_ban": PHIEN_BAN, "study": study, "pham_vi": PHAM_VI,
        "so_ban_ghi": len(ban_ghi), "ghi_chu": ghi, "can_cu": CAN_CU, "disclaimer": "Cần bác sĩ kiểm chứng.",
        "phan_bo_thiet_ke": _dem(b["_thiet_ke"] for b in ban_ghi),
        "phan_bo_lien_quan": _dem(_nfc(b.get("lien_quan")) or "chua_khai" for b in ban_ghi),
    }
    khung_dung = khung if khung is not None else (t3 or {}).get("khung_ban_do")
    truc, loi = doc_khung(khung_dung)
    if truc is None:
        return {**kq, "ket_luan": CHUA_KHAI_TRUC, "loi_khung": loi, "o": [], "khoang_trong": [], "chua_xep": [],
                "viec_can_lam": "agent tong-quan-y-van khai `khung_ban_do` (trục can thiệp/phơi nhiễm × trục kết cục, "
                                "mỗi mục có mã, nhãn, từ khoá) trong tệp T3 — máy không tự đặt trục"}
    tieu_de = tieu_de or {}
    loi_ma: List[str] = []
    chua_xep: List[Dict[str, str]] = []
    o_ban_ghi: Dict[Tuple[str, str], List[Dict[str, Any]]] = {(i["ma"], o["ma"]): [] for i in truc["I"]
                                                              for o in truc["O"]}
    xep_tm = 0
    for b in ban_ghi:
        vb = " ".join(_nfc(x) for x in (b.get("tieu_de"), tieu_de.get(_nfc(b.get("pmid"))), b.get("tom_tat")))
        ii, c1 = _xep_truc(b, truc["I"], "can_thiep", vb, loi_ma)
        oo, c2 = _xep_truc(b, truc["O"], "ket_cuc", vb, loi_ma)
        if not ii or not oo:
            thieu = " và ".join(x for x, co in (("can thiệp/phơi nhiễm", ii), ("kết cục", oo)) if not co)
            chua_xep.append({"ban_ghi": b["_ma"], "ly_do": f"không xếp được trục {thieu}"})
            continue
        xep_tm += c1 == "ma_hoa_tuong_minh" or c2 == "ma_hoa_tuong_minh"
        for i in ii:
            for o in oo:
                o_ban_ghi[(i, o)].append(b)
    nhan_i = {m["ma"]: m["nhan"] for m in truc["I"]}
    nhan_o = {m["ma"]: m["nhan"] for m in truc["O"]}
    o_ra: List[Dict[str, Any]] = []
    for (i, o), ds in o_ban_ghi.items():
        o_ra.append({"can_thiep": i, "ket_cuc": o, "nhan": f"{nhan_i[i]} × {nhan_o[o]}", "so_ban_ghi": len(ds),
                     "trang_thai": _trang_thai_o(ds), "ban_ghi": [b["_ma"] for b in ds],
                     "thiet_ke": _dem(b["_thiet_ke"] for b in ds),
                     "truc_tiep": sum(_nfc(b.get("lien_quan")) == LIEN_QUAN_TRUC_TIEP for b in ds)})
    khoang_trong = [{"o": f"{x['can_thiep']}×{x['ket_cuc']}", "nhan": x["nhan"], "trang_thai": x["trang_thai"]}
                    for x in o_ra if x["trang_thai"] != CO_TRUC_TIEP]
    return {**kq, "ket_luan": CO_KHOANG_TRONG if khoang_trong else MOI_O_CO_TRUC_TIEP, "loi_khung": loi + loi_ma,
            "truc": {"can_thiep": truc["I"], "ket_cuc": truc["O"]}, "o": o_ra, "khoang_trong": khoang_trong,
            "chua_xep": chua_xep, "so_xep_tuong_minh": int(xep_tm)}


def _tieu_de_tu_raw(raw: Any) -> Dict[str, str]:
    """{pmid: tiêu đề} từ G0_pubmed_raw.json (mọi nhánh)."""
    ra: Dict[str, str] = {}
    for v in (raw.values() if isinstance(raw, dict) else []):
        for x in (v if isinstance(v, list) else []):
            if isinstance(x, dict) and _nfc(x.get("pmid")) and _nfc(x.get("title")):
                ra.setdefault(_nfc(x["pmid"]), _nfc(x["title"]))
    return ra


def lap_ban_do_de_tai(study: str, goc: Path = GOC, khung_tep: Optional[Path] = None) -> Dict[str, Any]:
    thu_muc = goc / "exports" / study
    t3 = json.loads((thu_muc / f"G0_TONG_HOP_BANG_CHUNG_{study}.json").read_text(encoding="utf-8"))
    pr = thu_muc / "G0_pubmed_raw.json"
    raw = json.loads(pr.read_text(encoding="utf-8")) if pr.is_file() else {}
    khung = json.loads(Path(khung_tep).read_text(encoding="utf-8")) if khung_tep else None
    return lap_ban_do(t3, khung, _tieu_de_tu_raw(raw), study)


_NHAN_O = {TRONG_TAP_TIM: "trống trong tập tìm", CHI_GIAN_TIEP: "chỉ gián tiếp", CO_TRUC_TIEP: "có trực tiếp"}


def ra_markdown(kq: Dict[str, Any]) -> str:
    d = [f"# Bản đồ chứng cứ — {kq.get('study') or '(không tên)'}",
         f"- Engine `ban_do_chung_cu` {kq['phien_ban']} · {kq['so_ban_ghi']} bản ghi có liên quan",
         f"- Phạm vi: {kq['pham_vi']}", f"- Kết luận: **{kq['ket_luan']}**",
         "- Phân bố thiết kế: " + (", ".join(f"{_NHAN_THIET_KE.get(k, k)} {v}"
                                            for k, v in sorted(kq["phan_bo_thiet_ke"].items())) or "—")]
    if kq["ket_luan"] == CHUA_KHAI_TRUC:
        d.append(f"- Việc cần làm: {kq['viec_can_lam']}")
    else:
        o_ma = [m["ma"] for m in kq["truc"]["ket_cuc"]]
        d += ["", "| Can thiệp/phơi nhiễm \\ Kết cục | " + " | ".join(
            f"{m['ma']} {m['nhan']}" for m in kq["truc"]["ket_cuc"]) + " |",
              "|---|" + "---|" * len(o_ma)]
        theo_o = {(x["can_thiep"], x["ket_cuc"]): x for x in kq["o"]}
        for m in kq["truc"]["can_thiep"]:
            hang = []
            for ma in o_ma:
                x = theo_o[(m["ma"], ma)]
                tk = ", ".join(f"{_NHAN_THIET_KE.get(k, k)} {v}" for k, v in sorted(x["thiet_ke"].items()))
                hang.append(f"{x['so_ban_ghi']} ({x['truc_tiep']} trực tiếp) — {_NHAN_O[x['trang_thai']]}"
                            + (f"; {tk}" if tk else ""))
            d.append(f"| {m['ma']} {m['nhan']} | " + " | ".join(hang) + " |")
        kt = "; ".join(f"{x['o']} {x['nhan']} ({_NHAN_O[x['trang_thai']]})" for x in kq["khoang_trong"])
        d.append(f"- Khoảng trống trong tập tìm: {kt or 'không'}")
        if kq["chua_xep"]:
            d.append(f"- Chưa xếp được ({len(kq['chua_xep'])}): "
                     + "; ".join(f"{c['ban_ghi']} — {c['ly_do']}" for c in kq["chua_xep"]))
    if kq.get("loi_khung"):
        d.append("- Lỗi khung/mã: " + "; ".join(kq["loi_khung"]))
    d += ["", "Căn cứ: " + " · ".join(kq["can_cu"]), "", "Cần bác sĩ kiểm chứng."]
    return "\n".join(d)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bản đồ chứng cứ can thiệp/phơi nhiễm × kết cục × thiết kế từ T3 của G0.")
    ap.add_argument("--study", required=True, help="mã đề tài (thư mục exports/<mã>)")
    ap.add_argument("--goc", default=str(GOC), help="gốc repo y khoa (mặc định: repo chứa công cụ)")
    ap.add_argument("--khung", help="tệp JSON khung bản đồ (mặc định: khung_ban_do trong tệp T3)")
    ap.add_argument("--json", action="store_true", help="in JSON thay vì Markdown")
    a = ap.parse_args(argv)
    try:
        kq = lap_ban_do_de_tai(a.study, Path(a.goc), Path(a.khung) if a.khung else None)
    except (OSError, ValueError) as e:
        print(f"⛔ không đọc được hồ sơ đề tài {a.study}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(kq, ensure_ascii=False, indent=2) if a.json else ra_markdown(kq))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
