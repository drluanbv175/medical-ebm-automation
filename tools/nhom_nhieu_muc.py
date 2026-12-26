"""Biến mã số nhiều mức ở mô hình hồi quy: PHẢI khai là phân loại hay là số — và kiểm định chung cho biến nhóm.

Vì sao (23/12/2026): biến nhóm mang mã 0/1/2 không khai gì được bộ máy G6 đưa vào mô hình như MỘT cột số và báo một
tỷ số «mỗi một đơn vị mã». Đo trên dữ liệu giả 900 người (nhóm 1 có nguy cơ gấp ba, nhóm 0 và 2 như nhau): mọi họ mô
hình báo tỷ số ≈ 1, không cảnh báo. Hiệp biến mã số nhiều mức cũng vậy: hiệu chỉnh sai mà không ai biết.

Mô-đun này là nơi DUY NHẤT giữ luật khai báo; `run_stats_analysis` (dừng khi chạy), `chay_sap_g6 kiem` (lỗi trước khi
chạy) và `g6_quality_gate` (chặn kết quả cũ) cùng gọi.

  • Biến NHÓM (phơi nhiễm chính) từ ba mức — hoặc hai mức mà hai mã không liền nhau (0 và 2: tỷ số «mỗi một đơn vị» là
    căn bậc hai của tỷ số giữa hai nhóm) — phải khai MỘT trong hai:
      – phân loại: `kieu_nhom = phan_loai` (sống còn: hoặc `cox_nhieu_nhanh = chung`) ⇒ biến giả so với mã nhỏ nhất, báo
        từng cặp và một kiểm định chung;
      – số/thứ tự có chủ ý: `don_vi_phoi_nhiem`, hoặc `kieu_nhom = xu_huong` khi SAP viết xu hướng tuyến tính.
  • HIỆP BIẾN mã nguyên có 3–10 mức phải nằm ở `hiep_bien_phan_loai` (biến giả) hoặc `hiep_bien_so` (giữ dạng số).

Kiểm định chung «mọi nhóm như nhau» (k mức ⇒ q = k − 1 bậc tự do), đúng thống kê của mô hình đã khớp:
  • `wald`: W = b'V⁻¹b ~ χ²(q); có bậc tự do mẫu (tuyến tính: n − p; sai số theo cụm: G − 1) ⇒ F = W/q ~ F(q, bậc đó).
  • `d1`: gộp các bộ gán đa trị — Li, Raghunathan & Rubin, J Am Stat Assoc 1991;86:1065–73
    (doi:10.1080/01621459.1991.10475152); có cụm ⇒ bậc tự do mẫu không vượt G − 1.
  • `wald_bootstrap`: mẫu lặp bootstrap theo cụm — p = (1 + #{T* ≥ T}) / (B + 1), T* = (b* − b)'S⁻¹(b* − b).
  • Hợp lý phạt Firth: tỷ số hợp lý phạt khi cố định mọi hệ số nhóm = 0 (tính ở `run_stats_analysis`), `ty_so_hop_ly`.

Không có PII. Cần bác sĩ kiểm chứng.
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
from bieu_do_chung import p_lien_dong

#: cách khai cho biến nhóm (khoá đặc tả `kieu_nhom`, cờ `--kieu-nhom`)
KIEU_NHOM = ("phan_loai", "xu_huong")
#: hiệp biến mã nguyên có số mức trong khoảng này phải khai — trên 10 mức thì không còn là bộ mã lựa chọn
MUC_HIEP_BIEN = (3, 10)
#: khối kết quả của biến nhóm phân loại trong mỗi mô hình
KHOA = "nhom_phan_loai"


def _co_gia_tri(v: Any) -> bool:
    return v is not None and not (isinstance(v, (float, np.floating)) and math.isnan(v))


def muc_quan_sat(cot) -> tuple[list, bool]:
    """(các mức có mặt, đã sắp; mọi mức đều là số?) của một cột dữ liệu — ô trống không tính."""
    ds = {v.item() if isinstance(v, np.generic) else v for v in cot if _co_gia_tri(v)}
    so = []
    for v in ds:
        try:
            so.append(float(v))
        except (TypeError, ValueError):
            return sorted(map(str, ds)), False
    return sorted(set(so)), True


def ma_chu(v: Any) -> str:
    """1.0 ⇒ «1», 1.5 ⇒ «1.5», chữ giữ nguyên."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(int(v)) if float(v).is_integer() else repr(float(v))
    return str(v)


def _liet_ke(muc: list, tran: int = 6) -> str:
    return ", ".join(ma_chu(m) for m in muc[:tran]) + (", …" if len(muc) > tran else "")


def can_khai_nhom(muc: list, la_so: bool) -> bool:
    """Biến nhóm với các mức `muc` có phải khai kiểu không: từ ba mức, hoặc hai mã số không liền nhau."""
    return len(muc) >= 3 or (len(muc) == 2 and la_so and not math.isclose(muc[1] - muc[0], 1.0))


CACH_KHAI_NHOM = (
    "Khai một trong hai: (1) biến là PHÂN LOẠI — đặc tả \"kieu_nhom\": \"phan_loai\" (chạy trực tiếp: --kieu-nhom "
    "phan_loai): mỗi nhóm một biến giả so với mã nhỏ nhất, báo từng cặp và một kiểm định chung; riêng Cox có thể khai "
    "\"cox_nhieu_nhanh\": \"chung\"; (2) biến là SỐ có chủ ý — đặc tả \"don_vi_phoi_nhiem\": <số đơn vị> "
    "(--don-vi-phoi-nhiem), hoặc \"kieu_nhom\": \"xu_huong\" (--kieu-nhom xu_huong) khi SAP viết xu hướng tuyến tính "
    "theo mã.")


def loi_khai_nhom(cot, ten: str, kieu_nhom: str | None = None, don_vi: float | None = None,
                  cox_chung: bool = False) -> str | None:
    """Câu lỗi khi biến nhóm chưa khai (hoặc khai trái nhau); None ⇒ chạy được. `cot` = giá trị trong quần thể phân
    tích (sau lọc)."""
    if kieu_nhom not in (None, *KIEU_NHOM):
        return f"kiểu biến nhóm «{kieu_nhom}» không hợp lệ — chỉ nhận {' hoặc '.join(KIEU_NHOM)}"
    if kieu_nhom == "phan_loai" and don_vi:
        return (f"biến nhóm «{ten}» vừa khai phân loại vừa khai đơn vị phơi nhiễm {don_vi:g} — phân loại thì không có "
                "«mỗi đơn vị»; bỏ một trong hai")
    if kieu_nhom == "xu_huong" and cox_chung:
        return (f"biến nhóm «{ten}» vừa khai xu hướng tuyến tính vừa khai mô hình Cox chung nhiều nhóm — hai cách trái "
                "nhau; bỏ một trong hai")
    muc, la_so = muc_quan_sat(cot)
    if kieu_nhom == "xu_huong" and not la_so:
        return f"biến nhóm «{ten}» có giá trị chữ ({_liet_ke(muc)}) — không có xu hướng tuyến tính theo chữ"
    if kieu_nhom or don_vi or cox_chung or not can_khai_nhom(muc, la_so):
        return None
    if not la_so:
        return (f"biến nhóm «{ten}» có {len(muc)} mức chữ ({_liet_ke(muc)}) — mã hoá thành số nguyên (biến phái sinh "
                "hoặc từ điển G5) rồi khai \"kieu_nhom\": \"phan_loai\"")
    if len(muc) == 2:
        vi_sao = (f"biến nhóm «{ten}» có hai mã {_liet_ke(muc)} cách nhau {muc[1] - muc[0]:g} mà chưa khai kiểu — máy "
                  "sẽ báo tỷ số «mỗi một đơn vị mã», không phải tỷ số giữa hai nhóm")
    else:
        vi_sao = (f"biến nhóm «{ten}» có {len(muc)} mức ({_liet_ke(muc)}) mà chưa khai là phân loại hay là số — máy "
                  "sẽ coi mã nhóm là một con số và báo MỘT tỷ số «mỗi một đơn vị mã», có thể gần 1 dù một nhóm "
                  "khác hẳn")
    return f"{vi_sao}. {CACH_KHAI_NHOM}"


def hiep_bien_chua_khai(df, hiep_bien: list, phan_loai=(), la_so=()) -> dict:
    """{hiệp biến mã nguyên ≥ 0 có 3–10 mức mà chưa khai: [các mức]}."""
    ra = {}
    for c in hiep_bien:
        if c in phan_loai or c in la_so or c not in df.columns:
            continue
        muc, so = muc_quan_sat(df[c])
        if so and MUC_HIEP_BIEN[0] <= len(muc) <= MUC_HIEP_BIEN[1] and all(m >= 0 and m.is_integer() for m in muc):
            ra[c] = muc
    return ra


def loi_khai_hiep_bien(chua_khai: dict) -> str | None:
    if not chua_khai:
        return None
    ds = "; ".join(f"«{c}» ({len(m)} mức: {_liet_ke(m, 10)})" for c, m in chua_khai.items())
    return (f"hiệp biến mã số nhiều mức chưa khai là phân loại hay là số: {ds} — máy sẽ hiệu chỉnh theo «mỗi một đơn "
            "vị mã». Khai ở \"hiep_bien_phan_loai\" (--hiep-bien-phan-loai: biến giả, tham chiếu = mã nhỏ nhất) hoặc ở "
            "\"hiep_bien_so\" (--hiep-bien-so: thang bậc, biến đếm mà SAP giữ dạng số)")


# ── Loại biến theo từ điển của đề tài (kiểm đặc tả TRƯỚC khi chạy) ──────────────────────────────────

#: ma trận mục tiêu–biến và biến phái sinh: chữ đầu của ô «kiểu» ⇒ 0 = số · 2 = nhị phân · None = phân loại
_KIEU_CHU = ((re.compile(r"(?:liên tục|lien_tuc|định lượng|đếm|dem\b)", re.I), 0),
             (re.compile(r"(?:nhị phân|nhi_phan|0/1)", re.I), 2),
             (re.compile(r"(?:thứ bậc|thứ tự|thu_tu|danh định|danh_dinh|định danh)", re.I), None))


def _doc_csv(p: Path) -> list[dict]:
    try:
        with p.open(encoding="utf-8-sig", newline="") as f:
            return [{k: (v or "").strip() for k, v in r.items() if isinstance(k, str) and not isinstance(v, list)}
                    for r in csv.DictReader(f)]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def _so_lua_chon(o: str) -> int:
    return sum("," in x for x in o.split("|"))


def _loai_truong(r: dict) -> int | None | str:
    """Loại của một trường từ điển REDCap; «?» khi trường không nói (calc, văn bản tự do, ngày)."""
    loai, vt = r.get("Field Type", "").lower(), r.get("Text Validation Type OR Show Slider Number", "").lower()
    if loai in ("yesno", "truefalse"):
        return 2
    if loai in ("radio", "dropdown"):
        return _so_lua_chon(r.get("Choices, Calculations, OR Slider Labels", "")) or None
    if loai == "slider":
        return 0
    if loai == "text" and vt.startswith(("integer", "number")):
        try:
            hep = float(r.get("Text Validation Max", "")) - float(r.get("Text Validation Min", "")) <= 1
        except ValueError:
            hep = False
        return 2 if vt == "integer" and hep else 0
    return "?"


def loai_bien_tu_dien(d: Path, study: str) -> dict[str, int | None]:
    """{tên thường: 0 = số · 1–2 = nhị phân · k ≥ 3 = phân loại k mức · None = phân loại, chưa ghi các mức} đọc từ từ
    điển G5 (chưa có thì bộ biến riêng), biến phái sinh và ma trận mục tiêu–biến. Biến không nơi nào nói rõ loại thì
    KHÔNG có trong kết quả — bộ máy tự kiểm trên dữ liệu lúc chạy."""
    ra: dict[str, int | None] = {}
    td = next((p for p in (d / f"G5_REDCap_dictionary_{study}.csv", d / "_bo-bien-rieng.csv") if p.is_file()), None)
    for r in _doc_csv(td) if td else []:
        ten = r.get("Variable / Field Name", "").casefold()
        if not ten:
            continue
        if r.get("Field Type", "").lower() == "checkbox":
            for x in r.get("Choices, Calculations, OR Slider Labels", "").split("|"):
                if "," in x:
                    ra[f"{ten}___{x.split(',', 1)[0].strip()}".casefold()] = 2
        elif (k := _loai_truong(r)) != "?":
            ra[ten] = k
    for r in _doc_csv(d / "_bien-phai-sinh.csv"):
        ten = r.get("ten_bien", "").casefold()
        k = _so_lua_chon(r.get("nhan_gia_tri", ""))
        if ten and k >= 2:
            ra[ten] = k
        elif ten:
            ra.update({ten: v for rx, v in _KIEU_CHU if rx.match(r.get("kieu", ""))})
    for r in _doc_csv(d / "_ma-tran-muc-tieu-bien.csv"):
        ten = r.get("bien", "").casefold()
        v = next((v for rx, v in _KIEU_CHU if rx.match(r.get("kieu", ""))), "?")
        # nhóm nghiên cứu khai là phân loại/nhị phân thì ô nhập số nguyên không làm nó thành «số»
        if ten and v != "?" and (ten not in ra or (ra[ten] == 0 and v != 0)):
            ra[ten] = v
    return ra


def la_phan_loai_nhieu_muc(loai: dict, ten: str) -> bool:
    """Từ điển nói `ten` là phân loại từ ba mức (hoặc phân loại mà chưa ghi các mức)."""
    k = loai.get(str(ten).casefold(), 0)
    return k is None or k >= 3


def mo_ta_loai(loai: dict, ten: str) -> str:
    k = loai.get(str(ten).casefold(), 0)
    return "biến phân loại" if k is None else f"biến phân loại {k} mức" if k >= 3 else "biến số"


# ── SAP nói gì về cách đưa một biến vào mô hình ──────────────────────────────────────────────────────

_XU_HUONG_RE = re.compile(r"xu hướng (?:tuyến tính|thứ bậc)|\bp for trend\b|\blinear trend\b"
                          r"|(?:mỗi|theo) (?:bậc|mức) tăng|tăng (?:thêm )?(?:một|1) (?:bậc|mức)")
_NGAN_SACH_RE = re.compile(r"tham số\s*\(([^()]*)\)")
_CAU_RE = re.compile(r"(?<=[.;])\s+")


def _cau_co_bien(dong, bien: str):
    ten = re.compile(rf"(?<!\w){re.escape(bien.casefold())}(?!\w)")
    return (c for x in dong for c in _CAU_RE.split(x) if ten.search(c))


def sap_xu_huong(dong, bien: str) -> bool:
    """SAP (các dòng đã casefold) khẳng định xu hướng tuyến tính của ĐÚNG biến này: cùng một câu có tên biến và cụm
    «xu hướng tuyến tính/thứ bậc», «P for trend», «mỗi bậc tăng»; câu phủ định không tính."""
    import hop_dong_sap as HD  # noqa: PLC0415

    return any(not HD.bi_phu_dinh(c, m.start()) for c in _cau_co_bien(dong, bien) for m in _XU_HUONG_RE.finditer(c))


def sap_dang_so(dong, bien: str) -> bool | None:
    """SAP đưa biến vào mô hình ở dạng số (True), dạng phân loại (False) hay không nói (None): đọc ngân sách tham số
    «N tham số (1 `a` + 4 `b` + …)» (một tham số = dạng số), rồi «`a` (dạng số / giữ liên tục)», rồi xu hướng."""
    b = re.escape(bien.casefold())
    so = [int(n) for x in dong for m in _NGAN_SACH_RE.finditer(x) for n in re.findall(rf"(\d+)\s+`{b}`", m.group(1))]
    if so:
        return max(so) == 1
    if any(re.search(rf"`{b}`\s*\(?(?:giữ |để |ở )?(?:dạng )?(?:liên tục|số)(?!\w)", x) for x in dong):
        return True
    return True if sap_xu_huong(dong, bien) else None


def _loi_hiep_bien_dac_ta(cov, phan_loai, la_so, loai: dict, dong, co_khoa_so: bool) -> tuple[list[str], list[str]]:
    """(câu lỗi, hiệp biến ĐƯỢC NHẬN là số) — nhận khi khai ở `hiep_bien_so`, từ điển nói là số/biến đếm, hoặc SAP ghi
    dạng số. Biến từ điển không nói loại thì không nhận và không báo: bộ máy kiểm trên dữ liệu lúc chạy."""
    loi, nhan = [], []
    for c in dict.fromkeys(map(str, cov)):
        if c in phan_loai:
            continue
        sap = sap_dang_so(dong, c)
        if c in la_so:
            if sap is False:
                loi.append(f"hiep_bien_so nêu «{c}» nhưng SAP đếm biến này từ hai tham số trở lên (phân loại) — chuyển "
                           "sang hiep_bien_phan_loai")
            nhan.append(c)
        elif la_phan_loai_nhieu_muc(loai, c):
            if sap:
                nhan.append(c)
                continue
            cach = ("hiep_bien_phan_loai (biến giả) hoặc hiep_bien_so (giữ dạng số)" if co_khoa_so else
                    "khoá phân loại của phân tích này (biến giả), hoặc tạo biến phái sinh 0/1 cho từng mức, hoặc ghi "
                    "trong SAP rằng biến giữ dạng số")
            loi.append(f"hiệp biến «{c}» là {mo_ta_loai(loai, c)} mà chưa khai — máy sẽ hiệu chỉnh theo «mỗi một đơn "
                       f"vị mã». Khai ở {cach}")
        elif loai.get(c.casefold()) == 0:
            nhan.append(c)
    return loi, nhan


def _trong_loc(loc, bien: str) -> bool:
    """Điều kiện lọc có nhắc biến ⇒ số mức sau lọc khác từ điển: để bộ máy kiểm trên dữ liệu."""
    return bool(re.search(rf"(?<!\w){re.escape(str(bien))}(?!\w)", str(loc or "")))


def _kiem_nhom_dac_ta(ts: dict, loai: dict, dong) -> list[str]:
    """Lỗi khai biến nhóm của một phân tích `run_stats_analysis`."""
    nhom, kieu, dv = ts.get("group"), ts.get("kieu_nhom"), ts.get("don_vi_phoi_nhiem")
    mo_hinh = bool(nhom and (ts.get("outcome") or (ts.get("time") and ts.get("event"))))
    if kieu and not mo_hinh:
        return ["kieu_nhom chỉ có nghĩa với phân tích có group và mô hình (outcome, hoặc time + event)"]
    if not mo_hinh:
        return []
    dv_so = 1.0 if isinstance(dv, str) else dv  # «1SD»: đơn vị tính trên dữ liệu lúc chạy
    if trai := loi_khai_nhom([], nhom, kieu, dv_so, bool(ts.get("cox_nhieu_nhanh"))):
        return [trai]
    if kieu == "xu_huong" and not sap_xu_huong(dong, nhom):
        return [f"kieu_nhom «xu_huong» nhưng SAP không viết xu hướng tuyến tính cho `{nhom}` — ghi vào SAP (cùng câu "
                "với tên biến) trước khi khoá, hoặc khai «phan_loai»/don_vi_phoi_nhiem"]
    k = loai.get(str(nhom).casefold(), 2)
    if kieu or dv or ts.get("cox_nhieu_nhanh") or k in (1, 2) or _trong_loc(ts.get("loc"), nhom):
        return []
    return [f"biến nhóm «{nhom}» là {mo_ta_loai(loai, nhom)} mà đặc tả chưa khai là phân loại hay là số — máy sẽ báo "
            f"MỘT tỷ số «mỗi một đơn vị mã». {CACH_KHAI_NHOM}"]


#: phân tích bổ sung có mô hình: (khoá biến chính, các khoá khai cách mã của nó); `bien_the` nêu ở `_BIEN_THE_TU_MA`
_BIEN_CHINH_BO_SUNG = (("x", ("x_don_vi", "x_phan_loai")), ("z", ("z_don_vi", "ma_loai_z")),
                       ("group", ("don_vi_phoi_nhiem",)))
#: biến thể tự mã hoá phơi nhiễm (tứ phân vị, yếu tố, spline) nên không cần khai thêm
_BIEN_THE_TU_MA = ("phan_vi", "yeu_to", "rcs")


def _kiem_bo_sung(loai_pt: str, ch: dict, loc, loai: dict, dong) -> list[str]:
    """Lỗi khai biến của một phân tích `loai_bo_sung` (cấu hình riêng, không có `hiep_bien_so`)."""
    pl = [*(ch.get("phan_loai") or []), *(ch.get("hiep_bien_phan_loai") or [])]
    cov = ch.get("covariates") if isinstance(ch.get("covariates"), list) else []
    if loai_pt in ("vif", "chan_doan_logistic"):
        cov = ch.get("bien") if isinstance(ch.get("bien"), list) else []
    if not cov:
        return []  # bảng chéo, tỷ lệ, tương quan…: không có mô hình hồi quy
    loi = _loi_hiep_bien_dac_ta([c for c in cov if not _trong_loc(loc, c)], pl, (), loai, dong, False)[0]
    for khoa, cach in _BIEN_CHINH_BO_SUNG:
        b = ch.get(khoa)
        if (isinstance(b, str) and la_phan_loai_nhieu_muc(loai, b) and b not in pl and not any(ch.get(k) for k in cach)
                and not (khoa == "x" and ch.get("bien_the") in _BIEN_THE_TU_MA) and not _trong_loc(loc, b)
                and not sap_dang_so(dong, b)):
            loi.append(f"cau_hinh.{khoa} «{b}» là {mo_ta_loai(loai, b)} mà chưa khai cách mã hoá — khai một trong: "
                       f"{', '.join(cach)}")
    return loi


def kiem_dac_ta(ds: list, loai: dict, dong) -> tuple[list[str], dict[str, list[str]]]:
    """Lỗi đặc tả thiếu khai «phân loại hay là số» cho biến nhóm và hiệp biến, TRƯỚC khi chạy.

    `loai` = `loai_bien_tu_dien(…)`; `dong` = các dòng SAP §2–§9 đã casefold. Trả (câu lỗi, {id phân tích: hiệp biến
    được nhận là số}) — `chay` truyền danh sách đó cho bộ máy qua `--hiep-bien-so`."""
    loi: list[str] = []
    la_so: dict[str, list[str]] = {}
    for pt in ds:
        ts = pt.get("tham_so") if isinstance(pt, dict) else None
        if not isinstance(ts, dict):
            continue
        pid, cov = pt.get("id"), ts.get("covariates") if isinstance(ts.get("covariates"), list) else []
        khai_so = ts.get("hiep_bien_so") if isinstance(ts.get("hiep_bien_so"), list) else []
        pl = ts.get("hiep_bien_phan_loai") if isinstance(ts.get("hiep_bien_phan_loai"), list) else []
        if ts.get("loai_bo_sung"):
            ch = ts.get("cau_hinh") if isinstance(ts.get("cau_hinh"), dict) else {}
            loi += [f"{pid}: {x}" for x in _kiem_bo_sung(str(ts["loai_bo_sung"]), ch, ts.get("loc"), loai, dong)]
            continue
        if ts.get("loai_dac_thu"):
            loi += [f"{pid}: {x}" for x in _loi_hiep_bien_dac_ta(
                [c for c in cov if not _trong_loc(ts.get("loc"), c)], pl, (), loai, dong, False)[0]]
            continue
        epv = ts.get("quy_tac_epv") if isinstance(ts.get("quy_tac_epv"), dict) else {}
        thay = [moi for bu in epv.get("buoc") or [] if isinstance(bu, dict) and isinstance(bu.get("thay"), dict)
                for moi in bu["thay"].values()]
        ngoai = [c for c in khai_so if c not in [*cov, *thay]]
        trung = [c for c in khai_so if c in pl]
        if ngoai:
            loi.append(f"{pid}: hiep_bien_so nêu biến không có trong covariates: {', '.join(map(str, ngoai))}")
        if trung:
            loi.append(f"{pid}: khai vừa phân loại vừa số: {', '.join(map(str, trung))}")
        loi += [f"{pid}: {x}" for x in _kiem_nhom_dac_ta(ts, loai, dong)]
        l_hb, nhan = _loi_hiep_bien_dac_ta([c for c in [*cov, *thay] if not _trong_loc(ts.get("loc"), c)], pl, khai_so,
                                           loai, dong, True)
        loi += [f"{pid}: {x}" for x in l_hb]
        if nhan:
            la_so[str(pid)] = nhan
    return loi, la_so


# ── Kết quả đã ghi trước khi có luật ─────────────────────────────────────────────────────────────────

#: khối mô hình của tóm tắt G6 có hệ số cho biến nhóm
_KHOI_MO_HINH = ("multivariate", "poisson_pr", "ordinal", "survival", "multiple_imputation", "bien_co_hiem")


def loi_tom_tat_cu(tom: dict, loai: dict | None = None) -> tuple[bool | None, str] | None:
    """Tóm tắt G6 có mô hình cho biến nhóm mà KHÔNG cho biết nhóm được coi là phân loại hay là số. None = ổn hoặc không
    áp dụng; (False, câu) = chắc chắn thiếu khai; (None, câu) = không biết số mức nên chưa kết luận được.

    Bộ máy từ 23/12/2026 ghi `so_muc_nhom` và tự dừng khi thiếu khai báo. Tóm tắt cũ không có khoá đó: hai mã liền nhau
    thì con số vẫn đúng; từ ba mức mà không có đơn vị phơi nhiễm hay mô hình Cox chung thì con số là «mỗi một đơn vị
    mã». Số mức lấy từ câu máy ghi khi bỏ qua so sánh hai nhóm, Bảng 1, Kaplan–Meier, rồi từ điển (`loai`)."""
    dt = tom.get("dac_ta_phan_tich") if isinstance(tom.get("dac_ta_phan_tich"), dict) else {}
    nhom = dt.get("group")
    if (not nhom or dt.get("so_muc_nhom") is not None
            or any(dt.get(k) for k in ("kieu_nhom", "don_vi_phoi_nhiem", "cox_nhieu_nhanh"))
            or not any(isinstance(tom.get(k), dict) and tom[k] and not tom[k].get("error") and not tom[k].get("skipped")
                       for k in _KHOI_MO_HINH)):
        return None
    po = tom.get("primary_outcome") if isinstance(tom.get("primary_outcome"), dict) else {}
    muc: list = []
    for khoi_bang in (tom.get("table1"), tom.get("kaplan_meier"), po):
        g = khoi_bang.get("groups") if isinstance(khoi_bang, dict) else None
        if g and not muc:
            muc = muc_quan_sat([str(x) for x in g])[0]
    m = re.search(r"(\d+) (?:mức|nhóm)", str(po.get("reason") or po.get("skipped") or ""))
    k = int(m.group(1)) if m else len(muc) or (loai or {}).get(str(nhom).casefold())
    if muc and k == len(muc) and not can_khai_nhom(muc, all(isinstance(x, float) for x in muc)):
        return None
    if not muc and k in (1, 2):
        return None
    if k is None and any(po.get(x) is not None for x in ("or_crude", "md_crude")):
        return None  # có so sánh thô hai nhóm ⇒ đúng hai nhóm
    dau = f"có {k} mức" if k else ("là biến số" if k == 0 else "không rõ số mức")
    return (False if k is not None else None,
            f"kết quả ghi trước khi có luật khai kiểu biến nhóm: nhóm «{nhom}» {dau} mà lượt chạy không ghi là phân "
            "loại hay là số — con số có thể là «mỗi một đơn vị mã». Khai đặc tả (kieu_nhom hoặc don_vi_phoi_nhiem) "
            "rồi chạy lại")


# ── Kiểm định chung cho biến nhóm ────────────────────────────────────────────────────────────────────────────────────

def _ra(phuong_phap: str, thong_ke: str, gia_tri: float, q: int, p: float, bac_tu_do_mau: float | None = None) -> dict:
    if not (math.isfinite(gia_tri) and math.isfinite(p)):
        return {"phuong_phap": phuong_phap, "loi": "không tính được (ma trận phương sai của biến nhóm suy biến)"}
    ra = {"phuong_phap": phuong_phap, "thong_ke": thong_ke, "gia_tri": round(float(gia_tri), 3), "bac_tu_do": int(q),
          "p": round(float(p), 4)}
    if bac_tu_do_mau is not None:
        ra["bac_tu_do_mau"] = round(float(bac_tu_do_mau), 1)
    return ra


def wald(b, V, bac_tu_do_mau: float | None = None, ten: str = "Wald") -> dict:
    """H0: mọi hệ số `b` = 0. `V` = hiệp phương sai của đúng các hệ số đó. `bac_tu_do_mau` None ⇒ χ²(q), có ⇒ F."""
    from scipy import stats as st  # noqa: PLC0415 — chỉ cần khi có kết quả

    b, V = np.asarray(b, float), np.atleast_2d(np.asarray(V, float))
    q = len(b)
    try:
        w = float(b @ np.linalg.solve(V, b))
    except np.linalg.LinAlgError:
        w = math.nan
    if bac_tu_do_mau is None:
        return _ra(f"{ten} χ²", "chi2", w, q, float(st.chi2.sf(w, q)))
    return _ra(f"{ten} F", "F", w / q, q, float(st.f.sf(w / q, q, bac_tu_do_mau)), bac_tu_do_mau)


def ty_so_hop_ly(l_day_du: float, l_rut_gon: float, q: int, ten: str) -> dict:
    """2·(ℓ đầy đủ − ℓ khi mọi hệ số nhóm = 0) ~ χ²(q)."""
    from scipy import stats as st  # noqa: PLC0415

    x = max(0.0, 2.0 * (l_day_du - l_rut_gon))
    return _ra(ten, "chi2", x, q, float(st.chi2.sf(x, q)))


def d1(he_so: list, hiep_phuong_sai: list, tran_bac_tu_do: float | None = None) -> dict:
    """D1 của Li, Raghunathan & Rubin (1991) trên m bộ gán: `he_so` m × q, `hiep_phuong_sai` m × q × q (chỉ các hệ số
    nhóm). Bậc tự do mẫu ν = 4 + (t − 4)·[1 + (1 − 2/t)/r]² với t = q(m − 1) > 4, ngược lại t(1 + 1/q)(1 + 1/r)²/2."""
    from scipy import stats as st  # noqa: PLC0415

    Q = np.asarray(he_so, float)
    m, q = Q.shape
    U = np.mean(np.asarray(hiep_phuong_sai, float), axis=0)
    tb = Q.mean(axis=0)
    ten = "D1 (Li, Raghunathan & Rubin 1991) F"
    try:
        U_nghich = np.linalg.inv(U)
    except np.linalg.LinAlgError:
        return _ra(ten, "F", math.nan, q, math.nan)
    B = np.atleast_2d(np.cov(Q, rowvar=False, ddof=1)) if m > 1 else np.zeros((q, q))
    r = (1 + 1 / m) * float(np.trace(B @ U_nghich)) / q
    F = float(tb @ U_nghich @ tb) / (q * (1 + r))
    t = q * (m - 1)
    if r <= 0 or t <= 0:
        nu = math.inf
    elif t > 4:
        nu = 4 + (t - 4) * (1 + (1 - 2 / t) / r) ** 2
    else:
        nu = t * (1 + 1 / q) * (1 + 1 / r) ** 2 / 2
    if tran_bac_tu_do is not None:
        nu = min(nu, float(tran_bac_tu_do))
    p = float(st.f.sf(F, q, nu)) if math.isfinite(nu) else float(st.chi2.sf(F * q, q))
    return _ra(ten, "F", F, q, p, nu if math.isfinite(nu) else None)


def wald_bootstrap(b, mau) -> dict:
    """Kiểm định chung từ các mẫu lặp bootstrap theo cụm: T = b'S⁻¹b, S = hiệp phương sai của mẫu lặp; p = tỷ lệ mẫu lặp
    có (b* − b)'S⁻¹(b* − b) ≥ T, hiệu chỉnh (k + 1)/(B + 1)."""
    b, M = np.asarray(b, float), np.asarray(mau, float)
    q = len(b)
    ten = "Wald, p bootstrap theo cụm"
    try:
        S = np.linalg.inv(np.atleast_2d(np.cov(M, rowvar=False, ddof=1)))
    except np.linalg.LinAlgError:
        return _ra(ten, "chi2", math.nan, q, math.nan)
    T = float(b @ S @ b)
    d = M - b
    k = int(np.sum(np.einsum("ij,jk,ik->i", d, S, d) >= T))
    return _ra(ten, "chi2", T, q, (k + 1) / (M.shape[0] + 1))


def khoi(ten_nhom: str, bien_gia: dict, dong: list, kiem_dinh_chung: dict) -> dict:
    """Khối `nhom_phan_loai` của một mô hình: từng nhóm so với nhóm tham chiếu (chép đúng dòng kết quả đã làm tròn của
    mô hình) và kiểm định chung. `bien_gia` = {tham_chieu, muc, ten} của `run_stats_analysis.mo_rong_bien_gia`."""
    theo_ten = {str(r.get("variable")): r for r in dong if isinstance(r, dict)}
    cap = [{"nhom": m, "chuan": bien_gia["tham_chieu"],
            **{k: v for k, v in theo_ten.get(t, {}).items() if k != "variable"}}
           for m, t in zip(bien_gia["muc"], bien_gia["ten"])]
    return {"bien": ten_nhom, "tham_chieu": bien_gia["tham_chieu"], "cap": cap, "kiem_dinh_chung": kiem_dinh_chung}


def cau_kiem_dinh_chung(kd: dict | None) -> str:
    """«Mọi nhóm như nhau — F(2; 890) = 3,2; p = 0,04» dạng máy in ở bảng kết quả."""
    if not isinstance(kd, dict):
        return ""
    if kd.get("loi") or kd.get("khong_ktc"):
        return f"kiểm định chung cho mọi nhóm: không báo — {kd.get('loi') or kd.get('khong_ktc')}"
    btd = f"{kd['bac_tu_do']}" + (f"; {kd['bac_tu_do_mau']:g}" if kd.get("bac_tu_do_mau") is not None else "")
    ky_hieu = "F" if kd.get("thong_ke") == "F" else "χ²"
    return (f"kiểm định chung cho mọi nhóm ({kd['phuong_phap']}): {ky_hieu}({btd}) = {kd['gia_tri']}, "
            + p_lien_dong(kd["p"]))


def dong_khoi(k: dict | None) -> list[str]:
    """Các dòng in thêm dưới bảng mô hình cho biến nhóm phân loại (con số từng cặp đã ở bảng — chỉ nói mức chuẩn)."""
    if not isinstance(k, dict):
        return []
    return [f"  Biến nhóm «{k['bien']}» là phân loại: {', '.join(c['nhom'] for c in k['cap'])} so với nhóm tham chiếu "
            f"{k['tham_chieu']}.", f"  {cau_kiem_dinh_chung(k.get('kiem_dinh_chung'))}"]
