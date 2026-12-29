#!/usr/bin/env python3
"""lan_quyet_dinh.py — CHỐT LAN QUYẾT ĐỊNH (LH-03, 20/12/2026): quyết định của chủ nhiệm áp cho MỌI đề tài phải tới mọi
khâu của mọi đề tài thật TRƯỚC khi khâu đó được khoá.

★ VÌ SAO TỒN TẠI: BTM G3 mở khoá 19/12/2026 02:30Z (CAPA-20261219-01, cơ chế LH-03 «thay đổi không kéo theo đủ khâu bị
ảnh hưởng»): quyết định 23/11 «bệnh viện chưa có REDCap» không tới bảng bộ biến G3 («nhập vào một dự án REDCap riêng»),
quyết định 19/12 «phương án B» không tới sổ rủi ro G1 («nhà phương pháp/thống kê — cả hai khác chủ nhiệm»). Nguyên nhân
gốc (5 tại sao của CAPA): quyết định được ghi THEO ĐỀ TÀI, mỗi lượt sửa bắt đầu từ đề tài đang được hỏi, không có sổ
quyết định toàn hệ máy đọc được và không có phép quét câu trái quyết định. Biện pháp LH-03 cũ (capa.py tac-dong) chỉ
tính khâu bị ảnh hưởng SAU khi đã có CAPA — không chặn được khoá mang câu trái quyết định.

CÁCH LÀM:
  · `config/quyet_dinh_moi_de_tai.json` — sổ quyết định (schema `quyet_dinh_moi_de_tai/v1`): mã, ngày, nội dung, căn cứ
    (nguyên văn + tham chiếu commit/PR/CAPA), mẫu câu TRÁI quyết định (`cau_trai`) và mẫu MIỄN (`mien`, xét trong cửa
    sổ ±CUA_SO ký tự quanh câu khớp). Agent không tự đặt quyết định — chỉ chép quyết định bác sĩ đã nói, qua PR.
  · Máy quét NỘI DUNG KHOÁ của khâu — đúng tập `so_khoa.tep_noi_dung` (tệp GN_*) + `study_meta.gate_params.GN` — sau khi
    bỏ phần trích trong «…»/“…” (trích lời cũ để giải thích là hợp lệ).

Luật Q1: nội dung khoá không có câu khớp `cau_trai` của quyết định nào (trừ câu có mẫu miễn trong cửa sổ) ⇒ đạt;
  có ⇒ 🔴. Tệp mang ngày YYYYMMDD trong tên SỚM HƠN ngày quyết định là tài liệu lịch sử (đề xuất cũ giữ để truy vết)
  ⇒ chỉ ghi chú.
  Sổ đọc không được hoặc mẫu hỏng ⇒ ⚪ — «chưa đo được» không bao giờ là «khớp».

Nối vào đường khoá: `chuan_khoa.danh_gia` gộp kết quả vào trục NHẤT QUÁN của khâu (câu trái ⇒ CHUA_DAT, sổ hỏng ⇒
CHUA_DO) ⇒ `so_khoa.py chup` từ chối khoá khâu còn câu trái quyết định.

Chế độ:
  kiem     --study <mã> [--gate GN] [--ban-luu vN] [--json]   mã thoát 0 đạt · 1 có câu trái · 2 chưa đo
  tac-dong [--qd <mã>] [--json]                             MỌI đề tài thật × MỌI khâu (nội dung sống) + phần hồ sơ
                                                              ngoài gate_params của study_meta — danh sách phải lan tới
`--ban-luu vN` quét bản lưu bất biến `qms/luu_tru/GN/vN/` (chứng minh chốt bắt lỗi lịch sử).

Chỉ đọc; không gọi mạng. Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import qms_chung as Q  # noqa: E402

SCHEMA = "quyet_dinh_moi_de_tai/v1"
TEP_SO = REPO / "config" / "quyet_dinh_moi_de_tai.json"
CUA_SO = 120  # ký tự mỗi phía quanh câu khớp để xét mẫu miễn
TRICH = re.compile(r"«[^«»]{0,600}»|“[^“”]{0,600}”")
#: Phủ định đứng NGAY TRƯỚC cụm khớp («không có nhà thống kê độc lập với chủ nhiệm»): câu nói đúng điều đã quyết. Không
#: nới cửa sổ miễn vì ±120 ký tự với tới câu bên cạnh. «Chưa có …» vẫn báo: còn chờ một người thì chưa theo quyết định.
PHU_DINH_TRUOC = re.compile(
    r"\b(?:không|chẳng)\s+(?:còn\s+|hề\s+)?"
    r"(?:(?:có|cần(?:\s+(?:có|tới|đến))?|(?:bắt\s+buộc\s+)?phải\s+có|đòi(?:\s+hỏi)?|yêu\s+cầu|thuê|mời|nhờ|bố\s+trí|"
    r"dùng|sử\s+dụng|nhập\s+vào|lưu\s+(?:vào|trên)|đưa\s+vào)\s+)?"
    r"(?:(?:một|thêm|riêng|người|ai|vị|làm)\s+){0,3}$", re.I)
#: Phủ định mà vế sau vẫn đòi («không có … thì chưa khoá được», «không có … nên phải mời thêm») là câu TRÁI quyết định.
VAN_DOI_SAU = re.compile(r"\bthì\b|\b(?:phải|cần|sẽ|nên)\s+(?:\w+\s+){0,2}(?:mời|thuê|nhờ|tìm|bổ\s+sung|bố\s+trí|có)\b",
                         re.I)
NGAY_TEN = re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)")
DAT, KHONG_DAT, CHUA_DO = "DAT", "KHONG_DAT", "CHUA_DO"
MA_THOAT = {DAT: 0, KHONG_DAT: 1, CHUA_DO: 2}


# ── sổ quyết định ─────────────────────────────────────────────────────────────────────────────────────────────────
def doc_so(p: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Đọc + kiểm sổ; trả danh sách quyết định đã biên dịch mẫu. Sổ sai dạng ⇒ ValueError (người gọi coi là ⚪)."""
    p = Path(p or TEP_SO)
    so = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(so, dict) or so.get("schema") != SCHEMA:
        raise ValueError(f"{p.name}: schema phải là {SCHEMA}")
    ra: List[Dict[str, Any]] = []
    for i, qd in enumerate(so.get("quyet_dinh") or []):
        ma = str((qd or {}).get("ma") or "").strip()
        try:
            ngay = dt.date.fromisoformat(str(qd.get("ngay")))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"quyết định [{i}] {ma or '?'}: ngày không đọc được") from exc
        if not ma or not Q.co_noi_dung(qd.get("noi_dung")):
            raise ValueError(f"quyết định [{i}]: thiếu mã hoặc nội dung")
        can_cu = [c for c in (qd.get("can_cu") or []) if isinstance(c, dict) and Q.co_noi_dung(c.get("trich"))
                  and Q.co_noi_dung(c.get("ref"))]
        if not can_cu:
            raise ValueError(f"{ma}: thiếu căn cứ (nguyên văn + tham chiếu) — agent không tự đặt quyết định")
        cau = [str(x) for x in (qd.get("cau_trai") or []) if str(x).strip()]
        if not cau:
            raise ValueError(f"{ma}: thiếu mẫu câu trái quyết định")
        try:
            trai = [re.compile(x, re.I) for x in cau]
            mien = [re.compile(str(x), re.I) for x in (qd.get("mien") or []) if str(x).strip()]
        except re.error as exc:
            raise ValueError(f"{ma}: mẫu hỏng — {exc}") from exc
        ra.append({"ma": ma, "ngay": ngay, "noi_dung": str(qd["noi_dung"]), "trai": trai, "mien": mien})
    if not ra:
        raise ValueError(f"{p.name}: sổ không có quyết định nào")
    return ra


# ── quét văn bản ──────────────────────────────────────────────────────────────────────────────────────────────────
def bo_trich(van: str) -> str:
    """Thay phần trích trong «…»/“…” bằng khoảng trắng cùng độ dài (giữ vị trí cho cửa sổ miễn)."""
    return TRICH.sub(lambda m: " " * len(m.group(0)), van or "")


def la_cau_phu_dinh(sach: str, dau: int, cuoi: int) -> bool:
    """True khi cụm [dau, cuoi) bị phủ định ngay trước nó và phần còn lại của câu không quay sang đòi có."""
    truoc = re.split(r"[.;|\n]", sach[max(0, dau - 80): dau])[-1]
    sau = re.split(r"[.;|\n]", sach[cuoi: cuoi + CUA_SO])[0]
    return bool(PHU_DINH_TRUOC.search(truoc)) and not VAN_DOI_SAU.search(sau)


def quet_van(van: str, so: Sequence[Dict[str, Any]]) -> List[Tuple[str, str]]:
    """[(mã quyết định, đoạn câu trái)] — mỗi đoạn trái một lần dù nhiều mẫu cùng khớp."""
    sach = bo_trich(van)
    ra: List[Tuple[str, str]] = []
    for qd in so:
        vung: List[Tuple[int, int]] = []
        # «không nhập liệu vào REDCap» khớp hai mẫu lồng nhau: cụm ngoài bị phủ định thì cụm trong cũng vậy
        phu_dinh = [(m.start(), m.end()) for mau in qd["trai"] for m in mau.finditer(sach)
                    if la_cau_phu_dinh(sach, m.start(), m.end())]
        for mau in qd["trai"]:
            for m in mau.finditer(sach):
                if any(a <= m.start() < b for a, b in vung + phu_dinh):
                    continue
                cua = sach[max(0, m.start() - CUA_SO): m.end() + CUA_SO]
                if any(x.search(cua) for x in qd["mien"]):
                    continue
                vung.append((m.start(), m.end()))
                doan = re.sub(r"\s+", " ", sach[max(0, m.start() - 50): m.end() + 50]).strip()
                ra.append((qd["ma"], doan))
    return ra


def ngay_trong_ten(ten: str) -> Optional[dt.date]:
    for m in NGAY_TEN.finditer(ten):
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
    return None


def _van_tep(p: Path) -> str:
    raw = Path(p).read_text(encoding="utf-8", errors="replace")
    if Path(p).suffix.lower() == ".json":
        try:  # chuẩn hoá \uXXXX của JSON ghi ensure_ascii=True
            return json.dumps(json.loads(raw), ensure_ascii=False, indent=1)
        except ValueError:
            return raw
    return raw


# ── nội dung khoá của một khâu ───────────────────────────────────────────────────────────────────────────────────
def noi_dung(out_dir: Path, gate: str, ban_luu: Optional[str] = None) -> List[Tuple[str, str]]:
    """[(nhãn, văn bản)] của nội dung khoá khâu `gate`: tệp GN_* (đúng `so_khoa.tep_noi_dung`) + gate_params.GN; với
    `ban_luu` thì đọc bản lưu bất biến `qms/luu_tru/GN/vN/`."""
    import so_khoa as K  # noqa: PLC0415 — nạp muộn: so_khoa ↔ chuan_khoa

    out_dir = Path(out_dir)
    if ban_luu:
        thu_muc = K.thu_muc_ban_luu(out_dir / Q.THU_MUC_QMS, gate, int(str(ban_luu).lstrip("vV")))
        if not thu_muc.is_dir():
            raise ValueError(f"không có bản lưu {gate}/{ban_luu}")
        tep = K.tep_noi_dung(thu_muc, gate)
        gp_p = thu_muc / K.TEP_GATE_PARAMS
        gp = Q.doc_json(gp_p) if gp_p.is_file() else None
    else:
        tep = K.tep_noi_dung(out_dir, gate)
        try:
            meta = Q.doc_json(out_dir / "study_meta.json")
        except (OSError, ValueError):
            meta = {}
        gp = ((meta or {}).get("gate_params") or {}).get(gate)
    ra = [(p.name, _van_tep(p)) for p in tep]
    if gp is not None:
        ra.append((f"gate_params.{gate}", json.dumps(gp, ensure_ascii=False, indent=1)))
    return ra


def quet_khau(study: str, gate: str, out_dir: Path, *, so: Optional[Sequence[Dict[str, Any]]] = None,
              ban_luu: Optional[str] = None) -> Dict[str, Any]:
    """{"trai": [...], "lich_su": [...]} — `trai` chặn khoá; `lich_su` là câu trái trong tài liệu có ngày trong tên sớm
    hơn ngày quyết định (chỉ ghi chú)."""
    so = list(so) if so is not None else doc_so()
    trai: List[str] = []
    lich_su: List[str] = []
    for nhan, van in noi_dung(out_dir, gate, ban_luu):
        ngay = ngay_trong_ten(nhan)
        for ma, doan in quet_van(van, so):
            qd = next(x for x in so if x["ma"] == ma)
            dong = f"{ma} · {gate}/{nhan}: «{doan[:200]}»"
            (lich_su if ngay is not None and ngay < qd["ngay"] else trai).append(dong)
    return {"study": study, "gate": gate, "ban_luu": ban_luu, "trai": trai, "lich_su": lich_su,
            "ket": KHONG_DAT if trai else DAT}


def muc_chan(study: str, gate: str, out_dir: Path, toi_da: int = 8) -> Tuple[List[str], List[str]]:
    """Cho `chuan_khoa`: (câu trái — chặn khoá, ghi chú lịch sử). Sổ hỏng ⇒ ném lỗi (chuan_khoa coi là ⚪)."""
    kq = quet_khau(study, gate, out_dir)
    trai = kq["trai"][:toi_da] + ([f"(+{len(kq['trai']) - toi_da} câu trái nữa)"] if len(kq["trai"]) > toi_da else [])
    return ([f"{x} — trái quyết định áp mọi đề tài (config/quyet_dinh_moi_de_tai.json); sửa tại nguồn rồi mới khoá"
             for x in trai], kq["lich_su"][:toi_da])


def do_tac_dong(study: str, gate: str, out_dir: Path, ban_luu: str) -> Dict[str, Any]:
    """Phép đo của đợt chuẩn «lan quyết định» (DC-20261220-QD-LAN) cho `dot_chuan.py tac-dong`: quét NỘI DUNG ĐÃ KHOÁ
    (bản lưu bất biến `ban_luu`) tìm câu trái quyết định áp mọi đề tài. Sổ/bản lưu hỏng ⇒ CHUA_DO (không «đạt»)."""
    try:
        kq = quet_khau(study, gate, Path(out_dir), ban_luu=ban_luu)
    except (OSError, ValueError) as exc:
        return {"ket": CHUA_DO, "chi_tiet": [f"không đo được: {exc}"]}
    chi = [f"{len(kq['trai'])} câu trái · {len(kq['lich_su'])} câu lịch sử (tài liệu trước ngày quyết định)"]
    return {"ket": kq["ket"], "chi_tiet": chi + kq["trai"][:8]}


# ── danh sách tác động trên mọi đề tài ───────────────────────────────────────────────────────────────────────────
def _de_tai_that(exports: Path) -> List[str]:
    import so_khoa as K  # noqa: PLC0415

    return K._de_tai_that(exports)  # noqa: SLF001 — cùng định nghĩa «đề tài thật» với hieu_luc


def tac_dong(exports: Path, ma: Optional[str] = None) -> Dict[str, Any]:
    """Mọi đề tài thật × mọi khâu G0–G10 (nội dung sống) + phần hồ sơ ngoài gate_params của study_meta: nơi còn câu trái
    quyết định — danh sách khâu phải lan tới, tính bằng máy (không dựa trí nhớ người sửa)."""
    so = [x for x in doc_so() if ma is None or x["ma"] == ma]
    if not so:
        raise ValueError(f"không có quyết định {ma!r} trong sổ")
    hang: List[Dict[str, Any]] = []
    for st in _de_tai_that(Path(exports)):
        out = Path(exports) / st
        for gate in Q.CONG:
            kq = quet_khau(st, gate, out, so=so)
            if kq["trai"] or kq["lich_su"]:
                hang.append(kq)
        try:
            meta = dict(Q.doc_json(out / "study_meta.json") or {})
        except (OSError, ValueError):
            meta = {}
        meta.pop("gate_params", None)
        trai = [f"{m} · study_meta (ngoài gate_params): «{d[:200]}»"
                for m, d in quet_van(json.dumps(meta, ensure_ascii=False, indent=1), so)]
        if trai:
            hang.append({"study": st, "gate": "study_meta", "ban_luu": None, "trai": trai, "lich_su": [],
                         "ket": KHONG_DAT})
    ket = KHONG_DAT if any(h["trai"] for h in hang) else DAT
    return {"quyet_dinh": [x["ma"] for x in so], "ket": ket, "hang": hang}


# ── dòng lệnh ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _in(kq: Dict[str, Any]) -> str:
    bt = {DAT: "🟢", KHONG_DAT: "🔴", CHUA_DO: "⚪"}
    dong = [f"{bt[kq['ket']]} {kq['ket']}"]
    for h in kq.get("hang") or [kq]:
        for x in h["trai"]:
            dong.append(f"  🔴 {h['study']} {x}")
        for x in h["lich_su"]:
            dong.append(f"  · lịch sử (không chặn) {h['study']} {x}")
    return "\n".join(dong)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chốt lan quyết định áp mọi đề tài (LH-03)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("kiem")
    k.add_argument("--study", required=True)
    k.add_argument("--gate", choices=list(Q.CONG))
    k.add_argument("--ban-luu")
    k.add_argument("--json", action="store_true")
    t = sub.add_parser("tac-dong")
    t.add_argument("--qd")
    t.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    exports = REPO / "exports"
    try:
        if a.lenh == "kiem":
            if a.ban_luu and not a.gate:
                ap.error("--ban-luu cần --gate")
            out = exports / a.study
            hang = [quet_khau(a.study, g, out, ban_luu=a.ban_luu) for g in ([a.gate] if a.gate else Q.CONG)]
            kq = {"ket": KHONG_DAT if any(h["trai"] for h in hang) else DAT, "hang": hang}
        else:
            kq = tac_dong(exports, a.qd)
    except (OSError, ValueError) as exc:
        kq = {"ket": CHUA_DO, "loi": f"{type(exc).__name__}: {exc}", "hang": []}
    if getattr(a, "json", False):
        print(json.dumps(kq, ensure_ascii=False, indent=1, default=str))
    else:
        print(_in(kq) + (f"\n  ⚪ {kq['loi']}" if kq.get("loi") else ""))
    print("Cần bác sĩ kiểm chứng.", file=sys.stderr)
    return MA_THOAT[kq["ket"]]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
