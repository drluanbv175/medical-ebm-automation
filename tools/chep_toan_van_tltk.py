#!/usr/bin/env python3
"""Chép toàn văn TLTK của đề cương nộp từ EndNote vào thư mục đề tài `exports/<mã>/toan_van_tltk/` (03/12/2026).

VÌ SAO: ô ma trận 8 nguyên tắc DC-SO-LIEU-TOAN-VAN (`tam_nguyen_tac_de_cuong.do_so_lieu_toan_van`) CỐ Ý không đọc
EndNote. Phép đo phải tất định trên tệp của chính đề tài, vì thư viện EndNote đổi theo ngày còn thư mục đề tài là bằng
chứng đóng băng của bản khoá. Đo 03/12/2026 trên đề tài BTM:
  · đối chiếu kèm EndNote (`kiem_so_lieu_toan_van.py`): 0 vế có con số chưa thấy, 0 vế chưa đối chiếu được;
  · nhưng thư mục đề tài chỉ có 20 toàn văn.
Vì vậy ô vẫn ⚪ «chưa đo được». CAPA-20261203-01 (bước G0: kiểm toán khoá) không khép được bằng số đo trên tệp đề tài.
Biên nhận `TOAN_VAN_TLTK_<mã>.json` ghi «có toàn văn trong EndNote» nhưng không đưa tệp vào thư mục đề tài.

LÀM GÌ: với từng TLTK của đề cương nộp mà luật tìm tệp của phép đo (`kiem_so_lieu_toan_van.tep_va_van_toan_van`,
không EndNote) CHƯA thấy toàn văn:
  1. tra PDF đính kèm EndNote qua BẢN SAO `sdb.eni` (`NguonEndNote`, chỉ đọc; bỏ `*TomTatChungCu*` do hệ thống dựng);
  2. chỉ nhận TOÀN VĂN: ≥ `TRANG_TOI_THIEU` trang VÀ ≥ `CHU_TOI_THIEU` ký tự lớp chữ. PDF một trang hoặc gần như không
     có chữ (bản tóm tắt, ảnh quét) KHÔNG chép, báo «nghi chỉ là tóm tắt / không có lớp chữ»;
  3. KIỂM ĐỊNH DANH trước khi chép, vì bản ghi EndNote có thể mang nhầm PDF của bài khác. Đạt khi toàn văn chứa:
     · đúng DOI (bỏ khoảng trắng do ngắt dòng); hoặc
     · đúng PMID; hoặc
     · ≥ `TY_LE_CAP_TOI_THIEU` số CẶP từ liền nhau (bỏ dấu) của TIÊU ĐỀ TLTK, tối thiểu `SO_CAP_TOI_THIEU` cặp. Dùng
       cặp chứ không dùng từ lẻ, vì tiếng Việt đơn âm: «bệnh», «thận» có trong hầu hết mọi bài;
  4. chép thành `DOI-<doi, «/» thành «_»>.pdf` (có DOI) hoặc `PMID-<pmid>.pdf` (chỉ PMID). Tên theo định danh, KHÔNG
     theo số TLTK, vì đánh số đổi khi sinh lại đề cương. KHÔNG ghi đè tệp đã có. Băm SHA-256 nguồn = đích sau khi chép.
     Ghi biên nhận nối tiếp `toan_van_tltk/CHEP_TU_ENDNOTE.jsonl`, mỗi lần chép một dòng (kiểm soát thay đổi).
TLTK không có PMID/DOI (văn bản quy phạm, sách): không chép tự động, báo để chép tay thành `TLTK-<n>.pdf`.

`--ocr` (07/12/2026): PDF trong `toan_van_tltk/` và `toan_van_trong_nuoc/` là bản QUÉT không có lớp chữ (vd C1a
TLTK 2 — QĐ 56/QĐ-BYT, 22 trang ảnh) ⇒ phép đo số liệu mãi «chưa đối chiếu được». Chế độ này nhận dạng chữ bằng Vision
của macOS (`tools/ocr_pdf_vision.swift`, không cài thêm gì) và ghi TỆP KÈM `<pdf>.ocr.json` (schema `toan_van/ocr/v1`:
băm SHA-256 của PDF, công cụ, ngày, chữ từng trang). PDF gốc KHÔNG bị sửa; PDF đã có lớp chữ thì bỏ qua;
`kiem_so_lieu_toan_van` chỉ dùng tệp kèm khi băm trùng PDF hiện tại. Lớp chữ OCR là chữ MÁY nhận dạng (có thể sai
dấu) — không thay việc đọc ảnh trang khi đối chiếu «không thấy». Máy không phải macOS/không có `swift` ⇒ mã 2 «không
đo được», không bao giờ báo xong.

Ranh giới:
  · chạy khô mặc định, `--ap-dung` mới chép;
  · chỉ đọc EndNote (bản sao `sdb.eni`), không đụng thư viện thật;
  · không đổi đề cương, danh mục trích dẫn, biên nhận A12, sổ khoá; không ký, không đổi decision.
`exports/` nằm ngoài git (dữ liệu ở OneDrive), nên PDF chép vào KHÔNG vào repo. Cần bác sĩ kiểm chứng.

Mã thoát:
  · 0 — mọi TLTK có định danh đã có toàn văn trong thư mục đề tài, hoặc (chạy khô) đều chép được;
  · 1 — còn TLTK chưa có toàn văn mà không chép được (EndNote không có, nghi tóm tắt, định danh không khớp, tên không
    hợp lệ, tệp đích có sẵn nhưng không đọc được);
  · 2 — không đo được (không có đề cương, hoặc cần EndNote mà không đọc được thư viện);
  · 3 — tham số sai.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
if str(BASE / "tools") not in sys.path:
    sys.path.insert(0, str(BASE / "tools"))

import kiem_de_cuong_nop_hoi_dong as KDN  # noqa: E402
import kiem_so_lieu_toan_van as KSL  # noqa: E402
import so_mu as SM  # noqa: E402

THU_MUC = "toan_van_tltk"
BIEN_NHAN = "CHEP_TU_ENDNOTE.jsonl"
SCHEMA_DONG = "de_tai/chep_toan_van_tltk/v1"
TRANG_TOI_THIEU = 2      # PDF một trang ⇒ nghi bản tóm tắt
CHU_TOI_THIEU = 2000     # cùng ngưỡng `kiem_trich_dan_toan_van.CHU_TOI_THIEU`: ít chữ hơn ⇒ ảnh quét/hỏng
TY_LE_CAP_TOI_THIEU = 0.6  # tỉ lệ cặp từ liền nhau của tiêu đề TLTK phải có trong toàn văn
SO_CAP_TOI_THIEU = 3      # tiêu đề ít cặp từ hơn ⇒ không đủ căn cứ đối chiếu
_KY_TU_CAM = set('<>:"\\|?*')  # ký tự Windows cấm trong tên tệp (công cụ chạy cả Mac lẫn Windows)

# Trạng thái từng TLTK
DA_CO = "da_co"
SE_CHEP = "se_chep"
DA_CHEP = "da_chep"
KHONG_DINH_DANH = "khong_dinh_danh"
TEN_KHONG_HOP_LE = "ten_khong_hop_le"
DICH_KHONG_DOC_DUOC = "dich_co_san_khong_doc_duoc"
ENDNOTE_KHONG_CO = "endnote_khong_co"
NGHI_TOM_TAT = "nghi_tom_tat"
SAI_DINH_DANH = "khong_xac_minh_dinh_danh"
KHONG_DO = "khong_do_duoc"
CON_VIEC = (KHONG_DINH_DANH, TEN_KHONG_HOP_LE, DICH_KHONG_DOC_DUOC, ENDNOTE_KHONG_CO, NGHI_TOM_TAT, SAI_DINH_DANH)


def ten_tep_dich(khoa: Dict[str, Optional[str]]) -> Optional[str]:
    """Tên tệp theo ĐỊNH DANH (luật tìm tệp của phép đo); None khi không có PMID/DOI hoặc tên có ký tự cấm."""
    if khoa.get("doi"):
        ten = "DOI-" + str(khoa["doi"]).lower().replace("/", "_") + ".pdf"
    elif khoa.get("pmid"):
        ten = f"PMID-{khoa['pmid']}.pdf"
    else:
        return None
    return None if _KY_TU_CAM & set(ten) else ten


def chuan_hoa(van: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt (đ → d), gộp khoảng trắng — để so định danh không lệ thuộc cách PDF mã chữ."""
    van = unicodedata.normalize("NFKD", van.replace("­", "")).replace("đ", "d").replace("Đ", "D")
    van = "".join(c for c in van if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", van)


def tieu_de(noi_dung_tltk: str) -> str:
    """Tiêu đề của mục TLTK kiểu Vancouver («Tác giả. Tiêu đề. Tạp chí. Năm…»): đoạn DÀI NHẤT trong hai đoạn SAU đoạn
    tác giả. Không lấy «dài nhất trong ba đoạn đầu»: tiêu đề ngắn thua danh sách tác giả (đo 03/12/2026 trên BTM TLTK 23
    — Byrt 1993 «Bias, prevalence and kappa» ngắn hơn «Byrt T, Bishop J, Carlin JB» ⇒ đối chiếu tên tác giả, 0/5).
    Hai đoạn chứ không phải một vì tiêu đề ADA mở bằng số chương («… Committee. 11. Chronic Kidney Disease…»)."""
    s = re.sub(r"(?i)(doi|pmid):\s*\S+", " ", noi_dung_tltk)
    phan = [p.strip() for p in re.split(r"\.\s+", s) if p.strip()]
    if len(phan) < 2:
        return phan[0] if phan else ""
    return max(phan[1:3], key=len)


def cap_tu(van: str) -> set:
    """Các cặp từ LIỀN NHAU (sau chuẩn hoá). Cặp, không phải từ lẻ, vì tiếng Việt đơn âm: từ lẻ («benh», «than») có
    mặt trong hầu hết mọi bài, còn cặp («benh than», «than man») mới phân biệt được bài. Bỏ cặp toàn từ < 3 ký tự."""
    toks = re.findall(r"[a-z0-9]+", chuan_hoa(van))
    return {f"{a} {b}" for a, b in zip(toks, toks[1:]) if max(len(a), len(b)) >= 3}


def xac_minh_dinh_danh(van: str, khoa: Dict[str, Optional[str]], noi_dung_tltk: str) -> Tuple[bool, str]:
    """Toàn văn có đúng là tài liệu của mục TLTK không (DOI → PMID → tỉ lệ cặp từ của tiêu đề TLTK)."""
    vc = chuan_hoa(van)
    doi = str(khoa.get("doi") or "").lower()
    if doi and doi.replace(" ", "") in vc.replace(" ", ""):
        return True, f"DOI {doi} có trong toàn văn"
    pmid = khoa.get("pmid")
    if pmid and re.search(rf"(?<!\d){re.escape(str(pmid))}(?!\d)", vc):
        return True, f"PMID {pmid} có trong toàn văn"
    cap = cap_tu(tieu_de(noi_dung_tltk))
    if len(cap) < SO_CAP_TOI_THIEU:
        return False, f"tiêu đề TLTK chỉ có {len(cap)} cặp từ — không đủ để đối chiếu, DOI/PMID không có trong toàn văn"
    co = cap & cap_tu(van)
    if len(co) / len(cap) >= TY_LE_CAP_TOI_THIEU:
        return True, f"{len(co)}/{len(cap)} cặp từ của tiêu đề TLTK có trong toàn văn"
    return False, (f"chỉ {len(co)}/{len(cap)} cặp từ của tiêu đề TLTK có trong toàn văn (< {TY_LE_CAP_TOI_THIEU:.0%}), "
                   "DOI/PMID không có — có thể bản ghi EndNote mang nhầm PDF, hoặc lớp chữ PDF hỏng dấu")


def doc_pdf(p: Path) -> Tuple[int, str]:
    """(số trang, lớp chữ) của một PDF; (0, "") khi không đọc được. Tắt cảnh báo cấu trúc của pypdf (PDF nhà xuất bản
    hay có khoá trùng «Multiple definitions in dictionary» — vô hại, nhưng làm ngập đầu ra)."""
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    try:
        from pypdf import PdfReader  # noqa: PLC0415 — chỉ cần khi có PDF
    except ImportError:
        return 0, ""
    try:
        doc = PdfReader(str(p))
        return len(doc.pages), "\n".join(SM.chu_trang(t) for t in doc.pages)
    except Exception:  # noqa: BLE001 — PDF hỏng/mã hoá: coi như không đọc được
        return 0, ""


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def lap_ke_hoach(out_dir: Path, md: str, endnote: Any) -> List[Dict[str, Any]]:
    """Một dòng cho mỗi TLTK của đề cương: đã có / sẽ chép / lý do không chép. Không ghi gì."""
    _, muc = KDN._tach_tltk(md)
    ra: List[Dict[str, Any]] = []
    for so in sorted(muc):
        nd = muc[so]
        khoa = KSL._khoa_muc(nd, so)
        dong: Dict[str, Any] = {"so": so, "pmid": khoa.get("pmid"), "doi": khoa.get("doi")}
        tep, van = KSL.tep_va_van_toan_van(out_dir, khoa, None)
        if van.strip():
            ra.append({**dong, "trang_thai": DA_CO, "tep": tep.name if tep else None})
            continue
        if not (khoa.get("pmid") or khoa.get("doi")):
            ra.append({**dong, "trang_thai": KHONG_DINH_DANH,
                       "ly_do": f"không có PMID/DOI — chép tay toàn văn thành {THU_MUC}/TLTK-{so}.pdf"})
            continue
        ten = ten_tep_dich(khoa)
        if ten is None:
            ra.append({**dong, "trang_thai": TEN_KHONG_HOP_LE, "ly_do": "định danh có ký tự cấm trong tên tệp"})
            continue
        dich = out_dir / THU_MUC / ten
        if dich.exists():
            ra.append({**dong, "trang_thai": DICH_KHONG_DOC_DUOC, "tep": ten,
                       "ly_do": "tệp đích đã có nhưng không đọc được lớp chữ — không ghi đè, cần thay tay"})
            continue
        if endnote is None or getattr(endnote, "db", None) is None:
            ra.append({**dong, "trang_thai": KHONG_DO, "tep": ten, "ly_do": "không đọc được thư viện EndNote"})
            continue
        nguon = endnote.tim(khoa.get("pmid"), khoa.get("doi"))
        if nguon is None:
            ra.append({**dong, "trang_thai": ENDNOTE_KHONG_CO, "tep": ten,
                       "ly_do": "bản ghi EndNote không mang PDF toàn văn (hoặc chưa có bản ghi khớp PMID/DOI)"})
            continue
        so_trang, van_nguon = doc_pdf(nguon)
        if so_trang < TRANG_TOI_THIEU or len(van_nguon.strip()) < CHU_TOI_THIEU:
            ra.append({**dong, "trang_thai": NGHI_TOM_TAT, "tep": ten, "nguon": nguon.name,
                       "ly_do": f"PDF EndNote {so_trang} trang, {len(van_nguon.strip())} ký tự lớp chữ — nghi chỉ là "
                                "tóm tắt hoặc ảnh quét, không chép"})
            continue
        dat, ly = xac_minh_dinh_danh(van_nguon, khoa, nd)
        if not dat:
            ra.append({**dong, "trang_thai": SAI_DINH_DANH, "tep": ten, "nguon": nguon.name, "ly_do": ly})
            continue
        ra.append({**dong, "trang_thai": SE_CHEP, "tep": ten, "nguon": nguon.name, "_nguon_day_du": str(nguon),
                   "dinh_danh": ly, "so_trang": so_trang, "so_ky_tu": len(van_nguon.strip())})
    return ra


def ap_dung(ke_hoach: List[Dict[str, Any]], out_dir: Path, luc: Optional[str] = None) -> List[Dict[str, Any]]:
    """Chép các dòng SE_CHEP; trả kế hoạch đã cập nhật trạng thái. Không ghi đè; băm nguồn = đích mới nhận."""
    luc = luc or dt.datetime.now().isoformat(timespec="seconds")
    thu_muc = out_dir / THU_MUC
    ra: List[Dict[str, Any]] = []
    for d in ke_hoach:
        if d["trang_thai"] != SE_CHEP:
            ra.append(d)
            continue
        nguon, dich = Path(d["_nguon_day_du"]), thu_muc / d["tep"]
        if dich.exists():
            ra.append({**d, "trang_thai": DICH_KHONG_DOC_DUOC, "ly_do": "tệp đích vừa xuất hiện — không ghi đè"})
            continue
        thu_muc.mkdir(parents=True, exist_ok=True)
        bam = sha256(nguon)
        tam = dich.with_name(dich.name + ".dang-chep")
        shutil.copy2(nguon, tam)
        if sha256(tam) != bam:
            tam.unlink(missing_ok=True)
            ra.append({**d, "trang_thai": KHONG_DO, "ly_do": "băm bản chép lệch nguồn — đã huỷ bản chép"})
            continue
        tam.replace(dich)
        dong = {"schema": SCHEMA_DONG, "luc": luc, "so_tltk": d["so"], "pmid": d.get("pmid"), "doi": d.get("doi"),
                "tep": d["tep"], "nguon_endnote": d["nguon"], "sha256": bam, "dinh_danh": d["dinh_danh"],
                "so_trang": d["so_trang"], "so_ky_tu": d["so_ky_tu"]}
        with open(thu_muc / BIEN_NHAN, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(dong, ensure_ascii=False) + "\n")
        ra.append({**d, "trang_thai": DA_CHEP, "sha256": bam})
    return ra


# ── --ocr: lớp chữ máy cho bản quét không có lớp chữ (07/12/2026) ─────────────────────────────────────────────────
TEP_SWIFT_OCR = BASE / "tools" / "ocr_pdf_vision.swift"
CONG_CU_OCR = ("Apple Vision VNRecognizeTextRequest (accurate, vi-VT, không sửa theo từ điển) qua "
               "tools/ocr_pdf_vision.swift")
THU_MUC_OCR = (THU_MUC, "toan_van_trong_nuoc")
GIOI_HAN_OCR = ("lớp chữ do máy nhận dạng từ ảnh quét — có thể sai dấu/chữ; dùng để đối chiếu tự động, không thay văn "
                "bản gốc; «không thấy» trên bản quét phải đọc ảnh trang")


class KhongOcrDuoc(RuntimeError):
    """Máy này không chạy được OCR (không phải macOS hoặc không có `swift`) — không đo được, không phải lỗi tệp."""


def co_the_ocr() -> Optional[str]:
    """None nếu máy OCR được; ngược lại là lý do."""
    if sys.platform != "darwin":
        return f"OCR cần macOS (Vision) — máy này là {sys.platform}"
    if not shutil.which("swift"):
        return "OCR cần lệnh `swift` (Xcode Command Line Tools) — máy này không có"
    if not TEP_SWIFT_OCR.is_file():
        return f"thiếu {TEP_SWIFT_OCR.name}"
    return None


def chay_ocr_vision(pdf: Path, chay=subprocess.run) -> Dict[str, Any]:
    """OCR một PDF bằng Vision qua Swift ⇒ {"so_trang", "trang": [{trang, van}]}. Lỗi ⇒ ngoại lệ (không đoán)."""
    ly_do = co_the_ocr()
    if ly_do:
        raise KhongOcrDuoc(ly_do)
    kq = chay([shutil.which("swift") or "swift", str(TEP_SWIFT_OCR), str(pdf)], capture_output=True, text=True,
              encoding="utf-8", timeout=3600)
    if kq.returncode != 0:
        raise RuntimeError(f"swift mã {kq.returncode}: {(kq.stderr or '').strip()[:200]}")
    d = json.loads(kq.stdout)
    if not isinstance(d, dict) or not isinstance(d.get("trang"), list) or not isinstance(d.get("so_trang"), int):
        raise ValueError("đầu ra OCR sai khuôn")
    return d


def ocr_ban_quet(out_dir: Path, *, ap_dung: bool, ocr=None, luc: Optional[str] = None,
                 kiem_may=None) -> Dict[str, Any]:
    """Mọi PDF không lớp chữ trong thư mục toàn văn của đề tài: chạy khô ⇒ liệt kê; `ap_dung` ⇒ OCR + ghi tệp kèm.

    Bỏ qua: PDF có lớp chữ (`co_lop_chu`) · PDF đã có tệp kèm OCR còn hiệu lực — băm trùng (`da_co_ocr`)."""
    ocr = ocr or chay_ocr_vision
    kiem_may = kiem_may or co_the_ocr
    bc: Dict[str, Any] = {"co_lop_chu": [], "da_co_ocr": [], "can_ocr": [], "da_ocr": [], "loi": [],
                          "khong_chay_duoc": None}
    for ten in THU_MUC_OCR:
        for p in sorted((Path(out_dir) / ten).glob("*.pdf")):
            nhan = f"{ten}/{p.name}"
            if KSL._van_pdf(p).strip():
                bc["co_lop_chu"].append(nhan)
            elif KSL.van_ocr(p).strip():
                bc["da_co_ocr"].append(nhan)
            else:
                bc["can_ocr"].append(nhan)
    if bc["can_ocr"]:
        bc["khong_chay_duoc"] = kiem_may()
    if not ap_dung or not bc["can_ocr"] or bc["khong_chay_duoc"]:
        return bc
    for nhan in list(bc["can_ocr"]):
        p = Path(out_dir) / nhan
        try:
            d = ocr(p)
        except KhongOcrDuoc as e:
            bc["khong_chay_duoc"] = str(e)
            break
        except Exception as e:  # noqa: BLE001 — một tệp hỏng không giết lượt; báo đích danh
            bc["loi"].append(f"{nhan}: {type(e).__name__}: {str(e)[:160]}")
            continue
        trang = [{"trang": int(x.get("trang") or i + 1), "van": str(x.get("van") or "")}
                 for i, x in enumerate(d["trang"]) if isinstance(x, dict)]
        if not any(x["van"].strip() for x in trang):
            bc["loi"].append(f"{nhan}: OCR không nhận ra chữ nào — không ghi tệp kèm")
            continue
        noi_dung = {"schema": KSL.SCHEMA_OCR, "tep_pdf": p.name, "sha256_pdf": KSL.sha256_tep(p),
                    "cong_cu": CONG_CU_OCR,
                    "luc": luc or dt.datetime.now().isoformat(timespec="seconds"), "so_trang": d["so_trang"],
                    "gioi_han": GIOI_HAN_OCR, "trang": trang}
        dich = KSL.tep_ocr(p)
        tam = dich.with_name(dich.name + ".tam")
        tam.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        tam.replace(dich)
        bc["da_ocr"].append(nhan)
        bc["can_ocr"].remove(nhan)
    return bc


def ma_thoat_ocr(bc: Dict[str, Any], *, da_ap_dung: bool) -> int:
    """0 không còn bản quét thiếu lớp chữ (hoặc chạy khô trên máy OCR được) · 1 có tệp OCR lỗi · 2 máy không OCR
    được."""
    if bc["khong_chay_duoc"]:
        return 2
    if bc["loi"] or (da_ap_dung and bc["can_ocr"]):
        return 1
    return 0


def ma_thoat(ke_hoach: List[Dict[str, Any]], *, da_ap_dung: bool) -> int:
    tt = [d["trang_thai"] for d in ke_hoach]
    if KHONG_DO in tt:
        return 2
    if any(t in CON_VIEC for t in tt):
        return 1
    if not da_ap_dung or SE_CHEP not in tt:
        return 0
    return 1  # đã áp dụng mà còn dòng «sẽ chép» ⇒ không thể xảy ra, coi là còn việc


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Chép toàn văn TLTK từ EndNote vào exports/<mã>/toan_van_tltk/ "
                                             "(chạy khô mặc định).")
    ap.add_argument("--study", required=True)
    ap.add_argument("--goc", type=Path, default=BASE, help="thư mục chứa exports/ (mặc định: repo này)")
    ap.add_argument("--tep", help="tệp Markdown (mặc định: đề cương nộp Hội đồng của đề tài)")
    ap.add_argument("--ap-dung", action="store_true", help="chép thật (mặc định: chỉ in kế hoạch)")
    ap.add_argument("--ocr", action="store_true",
                    help="nhận dạng chữ (Vision, macOS) cho PDF bản quét không lớp chữ ⇒ tệp kèm <pdf>.ocr.json")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 3
    out_dir = Path(a.goc) / "exports" / a.study
    if a.ocr:
        if not out_dir.is_dir():
            print(f"⚪ không thấy thư mục đề tài {out_dir.as_posix()} — không đo được")
            return 2
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        bc = ocr_ban_quet(out_dir, ap_dung=a.ap_dung)
        ma = ma_thoat_ocr(bc, da_ap_dung=a.ap_dung)
        if a.json:
            print(json.dumps({"study": a.study, "ap_dung": a.ap_dung, "ma_thoat": ma, **bc}, ensure_ascii=False,
                             indent=1))
            return ma
        for x in bc["da_ocr"]:
            print(f"✓ OCR ⇒ {x}{KSL.DUOI_OCR}")
        for x in bc["can_ocr"]:
            print(f"→ cần OCR: {x}")
        for x in bc["loi"]:
            print(f"✗ {x}")
        if bc["khong_chay_duoc"]:
            print(f"⚪ {bc['khong_chay_duoc']} — không đo được")
        che_do = "ĐÃ GHI tệp kèm" if a.ap_dung else "CHẠY KHÔ (thêm --ap-dung để OCR)"
        print(f"\n{a.study}: OCR bản quét — có lớp chữ {len(bc['co_lop_chu'])} · đã có OCR {len(bc['da_co_ocr'])} · "
              f"vừa OCR {len(bc['da_ocr'])} · còn cần {len(bc['can_ocr'])} · lỗi {len(bc['loi'])}. {che_do}. "
              "Lớp chữ OCR là chữ máy nhận dạng. Cần bác sĩ kiểm chứng.")
        return ma
    tep = Path(a.tep) if a.tep else out_dir / KSL.TEN_MAC_DINH.format(study=a.study)
    if not tep.is_file():
        print(f"⚪ không thấy đề cương {tep.as_posix()} — không đo được")
        return 2
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # cả phép đo «đã có» (KSL._van_pdf) đọc PDF trước doc_pdf
    endnote = KSL.NguonEndNote()
    try:
        kh = lap_ke_hoach(out_dir, tep.read_text(encoding="utf-8"), endnote)
        if a.ap_dung:
            kh = ap_dung(kh, out_dir)
    finally:
        endnote.dong()
    ma = ma_thoat(kh, da_ap_dung=a.ap_dung)
    if a.json:
        print(json.dumps({"study": a.study, "ap_dung": a.ap_dung, "ma_thoat": ma,
                          "muc": [{k: v for k, v in d.items() if not k.startswith("_")} for d in kh]},
                         ensure_ascii=False, indent=1))
        return ma
    dem: Dict[str, int] = {}
    for d in kh:
        dem[d["trang_thai"]] = dem.get(d["trang_thai"], 0) + 1
        if d["trang_thai"] in (SE_CHEP, DA_CHEP):
            dau = "→" if d["trang_thai"] == SE_CHEP else "✓"
            print(f"{dau} TLTK {d['so']}: {d['nguon']} ⇒ {THU_MUC}/{d['tep']} ({d['dinh_danh']})")
        elif d["trang_thai"] != DA_CO:
            print(f"✗ TLTK {d['so']} [{d['trang_thai']}]: {d.get('ly_do', '')}")
    tong = " · ".join(f"{k} {v}" for k, v in sorted(dem.items()))
    che_do = "ĐÃ CHÉP" if a.ap_dung else "CHẠY KHÔ (thêm --ap-dung để chép)"
    print(f"\n{a.study}: {len(kh)} TLTK — {tong}. {che_do}. Cần bác sĩ kiểm chứng.")
    return ma


if __name__ == "__main__":
    sys.exit(main())
