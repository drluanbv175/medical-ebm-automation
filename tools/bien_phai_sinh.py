#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bien_phai_sinh.py — BIẾN PHÁI SINH của đề tài: công thức máy đọc được → tính tất định → cùng công thức ở SPSS và R.

Vì sao có tệp này (14/11/2026, soát chuỗi SPSS/R theo yêu cầu bác sĩ): `exports/<mã>/_bien-phai-sinh.csv` đặc tả biến
phái sinh bằng VĂN XUÔI (C1a 12 biến: điểm lĩnh vực A–F, PhieuHopLe…; BTM 23 biến, gồm KẾT CỤC CHÍNH `xn_du`) nhưng
KHÔNG công cụ nào đọc tệp đó, các biến không có trong từ điển G5, và đường nhập Excel/SPSS bỏ qua trường calc ⇒ phân
tích G6 chặn hoặc phải tính tay. Bác sĩ chọn «F1 Biến phái sinh tự động».

Hợp đồng
  • Cột MỚI của `_bien-phai-sinh.csv` (cột cũ giữ nguyên):
      cong_thuc     công thức (ngôn ngữ dưới đây) · bắt đầu bằng «@» = biến tính ở mô-đun khác (vd `@g6_trong_so_survey`
                    cho tầng hậu phân tầng) — công cụ này không tính;
      lap_k         «1-6» ⇒ biến lặp theo chỉ số k: tên `egfr_k` sinh egfr_1…egfr_6, công thức dùng `{k}`;
                    «1-<nhóm lặp>» (vd «1-creat») ⇒ cận trên = số ô của nhóm lặp khai ở `_nhom-lap.csv`;
      nhan_gia_tri  nhãn mã như REDCap «1, G1 | 2, G2»;
      nguoi_duyet   «<VAI>:<tham chiếu>:<YYYY-MM-DD>:<dấu công thức 12 hex>» — DO THỐNG KÊ VIÊN/PI GHI. Dấu công thức
                    (lệnh `kiem` in ra) gắn lần duyệt với ĐÚNG công thức đó: sửa công thức sau khi duyệt ⇒ hết hiệu lực.
                    Agent KHÔNG BAO GIỜ ghi cột này.
  • Phân tích chính (run_stats_analysis.py) tính biến phái sinh CẦN DÙNG ngay sau khi xác thực dữ liệu khoá — dữ liệu
    khoá không đổi, kết quả tái lập được. Biến cần dùng (kể cả biến nó phụ thuộc) chưa duyệt / duyệt hết hiệu lực ⇒
    DỪNG (đề tài study_kind=synthetic_test: chỉ cảnh báo).
  • Cùng một cây công thức sinh mã SPSS (COMPUTE/DO IF) và R (base R) để hai phần mềm tự tính lại ĐỘC LẬP; lệnh
    `doi-chieu` so từng ô Python ↔ R ↔ SPSS.
  • NHÓM KẾT QUẢ LẶP — dạng dài (12/12/2026, CAPA-20261212-01 đề tài BTM, bác sĩ chọn QĐ-2 phương án (a) «ghi MỌI kết
    quả»): `exports/<mã>/_nhom-lap.csv` cột `nhom,form,truong_ngay,so_o,truong_dem,ghi_chu`. Mỗi nhóm là MỘT form
    lặp (repeating instrument) của REDCap; mọi trường của form bắt đầu bằng «<nhóm>_» (vd creat_ngay, creat_gt).
    Bộ máy coi nhóm như họ cột rộng ẢO «<nhóm>_<k>_<phần còn lại>» với k = 1…so_o (creat_1_gt … creat_24_gt), xếp
    theo NGÀY tăng dần — công thức viết `ho("creat_{k}_gt", 1, "creat")` và `lap_k` «1-creat» để cận trên luôn là
    số ô của nhóm. Dấu công thức tính trên VĂN BẢN GỐC ⇒ nâng so_o không làm hết hiệu lực lần duyệt (công thức vẫn
    là «mọi kết quả của nhóm»). Lệnh `xoay` chuyển bản xuất REDCap dạng dài sang dạng rộng đó, CHẶN (không ghi gì)
    khi: số kết quả > so_o, kết quả thiếu/sai ngày, số dòng ≠ trường đếm, form lặp không khai, dòng gốc trùng/thiếu,
    dòng lặp mang giá trị trường gốc (hay ngược lại).
  • Chốt «MẤT KẾT QUẢ» (phòng ngừa CAPA-20261212-01): hàm nhận danh sách cột (gt_moi_nhat, co_hai_lan, co_it_nhat,
    dem…) hay biến lặp `lap_k` số cố định đọc một họ ô CỐ ĐỊNH «<họ>_<k>_…» mà từ điển cho trường đếm «so_lan_<họ>»
    vượt số ô (hoặc không đặt trần), hay đọc nhóm lặp mà không phủ tới so_o ⇒ LỖI công thức: kết quả ngoài số ô
    không bao giờ vào công thức (cặp bất thường cách ≥ 90 ngày có thể nằm ngoài ô ⇒ phân loại sai).

Ngôn ngữ công thức — tập con của biểu thức Python, chỉ hàm trong danh sách:
  số, tên cột, + - * / ** , so sánh == != < <= > >= (cho 1/0, thiếu nếu một vế thiếu), and / or / not (logic ba trị
  Kleene: 0 and thiếu = 0; 1 or thiếu = 1), danh sách [a1, a2] (cột) hoặc [7, 8] (số).
    thieu()                            hằng «thiếu» (vd nhánh còn lại của neu)
    neu(dk, a, b)                      dk ≠ 0 ⇒ a, = 0 ⇒ b, thiếu ⇒ thiếu
    bo_ma(x, [998])                    giá trị thuộc danh sách ⇒ thiếu
    la_thieu(x)                        1 nếu thiếu, 0 nếu không (không bao giờ thiếu)
    can_bac_hai(x)                     căn bậc hai; x âm hoặc thiếu ⇒ thiếu (REDCap sqrt — vd FIB-4; 16/11/2026)
    trong(x, [1, 2, 3])                1/0; thiếu nếu x thiếu
    nhom(x, [40, 60], [1, 2, 3])       x < 40 ⇒ 1 · 40 ≤ x < 60 ⇒ 2 · x ≥ 60 ⇒ 3
    tb_hop_le(ds, hop_le=[1, 5], khong_ap_dung=[7], ty_le_toi_thieu=0.8)
                                       trung bình mục HỢP LỆ trong số mục ÁP DỤNG (mã khong_ap_dung loại khỏi cả tử lẫn
                                       mẫu; trống/ngoài hop_le/mã khác = thiếu); thiếu khi hợp lệ/áp dụng < ngưỡng
    dem(ds, [9], ke_ca_trong=True)     số mục mang mã (± số mục trống)
    dem_co_gt(ds)                      số mục không thiếu
    tat_ca(ds, [9], ke_ca_trong=True)  1 nếu MỌI mục mang mã (± trống)
    co_it_nhat(ds, ">=", 30)           1 nếu có ít nhất một mục thoả (mục thiếu bỏ qua), ngược lại 0
    gt_moi_nhat(ds_gia_tri, ds_ngay, trung_ngay="nho_nhat")
                                       giá trị ở ngày muộn nhất; hai kết quả trùng ngày ⇒ lấy trị NHỎ hơn ("nho_nhat")
                                       hoặc LỚN hơn ("lon_nhat") theo SAP; không khai trung_ngay ⇒ chỉ số k lớn hơn, tức
                                       phụ thuộc thứ tự nhập (23/12/2026)
    co_hai_lan(ds_gia_tri, ds_ngay, "<", 60, cach_ngay=90)
                                       1 nếu có HAI mục thoả điều kiện cách nhau ≥ cach_ngay ngày, ngược lại 0
    ckd_epi_2021(scr_mg_dl, tuoi, la_nu)   eGFR CKD-EPI 2021 không hệ số chủng tộc (Inker 2021, PMID 34554658)
    ho("creat_{k}_gt", 1, 6)           danh sách cột creat_1_gt … creat_6_gt
    ho("creat_{k}_gt", 1, "creat")     danh sách cột của NHÓM LẶP creat: creat_1_gt … creat_<so_o>_gt
    ngay("2026-07-01")                 hằng ngày
  «Thiếu» = ô trống, chữ (mã thiếu dạng chữ BTR/KDD/KGHS…) hoặc ngày không hợp lệ. Mã SỐ (7/8/9, 998) GIỮ NGUYÊN là số
  — công thức phải xử lý tường minh (bo_ma, tb_hop_le…), không đoán. Cột ngày (Text Validation date_*) tính bằng SỐ
  NGÀY kể từ 01/01/1970 ở cả ba phần mềm.

Lệnh
  kiem      --study <mã> [--json]                 công thức hợp lệ? dấu công thức, trạng thái duyệt, thứ tự phụ thuộc
  tinh      --study <mã> --data <csv> --ra <thư mục NGOÀI repo> [--chi a,b]   tính thử (vd dữ liệu giả lập)
  cu-phap   --study <mã> --dang spss|r [--ra <tệp>]                      mã SPSS/R để đọc/chạy tay
  doi-chieu --study <mã> --data <csv> [--khong-spss] [--khong-r]          Python ↔ R ↔ SPSS từng ô
  soan-tu-calc --study <mã> [--ghi]          trường calc REDCap ⇒ công thức NHÁP (chưa duyệt; không dịch ⇒ không ghi)
  xoay      --study <mã> --vao <csv REDCap dạng dài> --ra <csv rộng NGOÀI repo>   nhóm lặp dạng dài ⇒ cột rộng
Mã thoát: 0 đạt · 1 lỗi công thức/lệch/dữ liệu vi phạm · 2 không đo được (thiếu tệp, thiếu SPSS/R) · 3 từ chối (tham
số, thư mục ra trong repo). Cần bác sĩ kiểm chứng.
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

BASE = Path(__file__).resolve().parents[1]
TEP_DAC_TA = "_bien-phai-sinh.csv"
TEP_BO_BIEN = "_bo-bien-rieng.csv"
TEP_NHOM_LAP = "_nhom-lap.csv"  # 12/12/2026 — nhóm kết quả lặp (dạng dài), xem docstring
TOI_DA_O_NHOM = 999
NHOM_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
PHIEN_BAN = "1.0.0"
NGAY_GOC = date(1970, 1, 1)
MA_CHU_BAT_DAU = -9991  # PHẢI trùng cau_noi_spss.MA_CHU_BAT_DAU (mã số thay mã thiếu chữ trong .sav) — có test giữ
SAI_SO_TY_LE = 1e-9
PHEP_SS = {"==", "!=", "<", "<=", ">", ">="}
CAN_KIEM = "Cần bác sĩ kiểm chứng."


class LoiCongThuc(ValueError):
    """Công thức không hợp lệ (cú pháp, hàm lạ, cột không có, vòng phụ thuộc…)."""


class TuChoi(RuntimeError):
    """Từ chối chạy (tham số sai, thư mục ra trong repo, biến chưa duyệt…)."""


class KhongDoDuoc(RuntimeError):
    """Thiếu tệp/phần mềm để đo — KHÔNG phải «đạt»."""


# ─────────────────────────────── đặc tả ───────────────────────────────

# Hàm: tham số vị trí theo KIỂU ("bt" biểu thức · "ds" danh sách cột · "so_ds" danh sách số · "so" số · "phep" phép so
# sánh dạng chuỗi) + tham số tên (kiểu, mặc định; mặc định None = bắt buộc nếu ghi «bat_buoc»).
HAM: dict[str, dict] = {
    "thieu": {"vt": [], "kw": {}},
    "neu": {"vt": ["bt", "bt", "bt"], "kw": {}},
    "bo_ma": {"vt": ["bt", "so_ds"], "kw": {}},
    "la_thieu": {"vt": ["bt"], "kw": {}},
    "can_bac_hai": {"vt": ["bt"], "kw": {}},
    "trong": {"vt": ["bt", "so_ds"], "kw": {}},
    "nhom": {"vt": ["bt", "so_ds", "so_ds"], "kw": {}},
    "tb_hop_le": {
        "vt": ["ds"],
        "kw": {"hop_le": ("so_ds", None), "khong_ap_dung": ("so_ds", []), "ty_le_toi_thieu": ("so", 0.0)},
    },
    "dem": {"vt": ["ds", "so_ds"], "kw": {"ke_ca_trong": ("bool", False)}},
    "dem_co_gt": {"vt": ["ds"], "kw": {}},
    "tat_ca": {"vt": ["ds", "so_ds"], "kw": {"ke_ca_trong": ("bool", False)}},
    "co_it_nhat": {"vt": ["ds", "phep", "so"], "kw": {}},
    "gt_moi_nhat": {"vt": ["ds", "ds"], "kw": {"trung_ngay": ("trung_ngay", None)}},
    "co_hai_lan": {"vt": ["ds", "ds", "phep", "so"], "kw": {"cach_ngay": ("so", 90.0)}},
    "ckd_epi_2021": {"vt": ["bt", "bt", "bt"], "kw": {}},
}
TRUNG_NGAY = {"nho_nhat": "<", "lon_nhat": ">"}  # hai kết quả cùng ngày: kết quả nào thay kết quả đang giữ
PHEP_SO = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "**"}
PHEP_SS_AST = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
TEN_COT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


@dataclass
class BienPS:
    """Một biến phái sinh ĐÃ KHAI TRIỂN (biến lặp k đã thành từng biến)."""

    ten: str
    nhan: str
    kieu: str
    cong_thuc: str  # công thức đã thay {k}
    goc: str  # tên khai ở tệp (vd egfr_k)
    cong_thuc_goc: str
    lap_k: str
    dau: str  # dấu công thức của DÒNG khai (một dấu cho cả họ k)
    nguoi_duyet: str
    nhan_gia_tri: dict[str, str]
    dong: int
    ngoai_tang: bool = False
    cay: dict | None = None
    phu_thuoc: list[str] = field(default_factory=list)
    nguon: list[str] = field(default_factory=list)


def chuan_cong_thuc(s: str) -> str:
    return " ".join((s or "").split())


def dau_cong_thuc(ten: str, cong_thuc: str, lap_k: str) -> str:
    """Dấu 12 hex gắn lần duyệt với ĐÚNG (tên, công thức, lặp k) — đổi một ký tự công thức ⇒ dấu khác."""
    goi = json.dumps([ten.strip(), chuan_cong_thuc(cong_thuc), (lap_k or "").strip()], ensure_ascii=False)
    return hashlib.sha256(goi.encode("utf-8")).hexdigest()[:12]


def trang_thai_duyet(nguoi_duyet: str, dau: str) -> str:
    """CHUA_DUYET · DA_DUYET · HET_HIEU_LUC (dấu khác công thức hiện tại) · SAI_DANG."""
    s = (nguoi_duyet or "").strip()
    if not s:
        return "CHUA_DUYET"
    p = [x.strip() for x in s.split(":")]
    if len(p) != 4 or not all(p) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", p[2]) or "[CẦN" in s.upper():
        return "SAI_DANG"
    if not re.fullmatch(r"[0-9a-f]{12}", p[3]):
        return "SAI_DANG"
    return "DA_DUYET" if p[3] == dau else "HET_HIEU_LUC"


def doc_nhan_gia_tri(s: str) -> dict[str, str]:
    kq: dict[str, str] = {}
    for phan in (s or "").split("|"):
        if not phan.strip():
            continue
        if "," not in phan:
            raise LoiCongThuc(f"nhãn giá trị «{phan.strip()}» phải dạng «mã, nhãn»")
        ma, nhan = phan.split(",", 1)
        kq[ma.strip()] = nhan.strip()
    return kq


@dataclass(frozen=True)
class NhomLap:
    """Một nhóm kết quả LẶP (form lặp REDCap) khai ở `_nhom-lap.csv` — 12/12/2026."""

    nhom: str
    form: str
    truong_ngay: str
    so_o: int
    truong_dem: str = ""


def doc_nhom_lap(study_dir: Path) -> dict[str, NhomLap]:
    """Đọc `_nhom-lap.csv` ⇒ {nhóm: NhomLap}. Tệp vắng ⇒ {} (đề tài không có nhóm lặp). Khai sai ⇒ LoiCongThuc."""
    p = Path(study_dir) / TEP_NHOM_LAP
    if not p.exists():
        return {}
    with open(p, encoding="utf-8-sig", newline="") as f:
        hang = list(csv.DictReader(f))
    ra: dict[str, NhomLap] = {}
    form_da: set[str] = set()
    for i, r in enumerate(hang, start=2):
        nhom = (r.get("nhom") or "").strip()
        if not nhom:
            continue
        noi = f"{TEP_NHOM_LAP} dòng {i}"
        if not NHOM_RE.match(nhom):
            raise LoiCongThuc(f"{noi}: tên nhóm «{nhom}» chỉ gồm chữ/số, bắt đầu bằng chữ, KHÔNG có «_»")
        if nhom in ra:
            raise LoiCongThuc(f"{noi}: nhóm «{nhom}» khai hai lần")
        form = (r.get("form") or "").strip()
        if not form or form in form_da:
            raise LoiCongThuc(f"{noi}: form «{form}» trống hoặc đã thuộc nhóm khác (mỗi form lặp đúng một nhóm)")
        tn = (r.get("truong_ngay") or "").strip()
        if not tn.startswith(nhom + "_") or not TEN_COT_RE.match(tn):
            raise LoiCongThuc(f"{noi}: truong_ngay «{tn}» phải là trường của form, bắt đầu bằng «{nhom}_»")
        so = (r.get("so_o") or "").strip()
        if not re.fullmatch(r"\d+", so) or not 1 <= int(so) <= TOI_DA_O_NHOM:
            raise LoiCongThuc(f"{noi}: so_o «{so}» phải là số nguyên 1…{TOI_DA_O_NHOM}")
        dem = (r.get("truong_dem") or "").strip()
        if dem and (not TEN_COT_RE.match(dem) or dem.startswith(nhom + "_")):
            raise LoiCongThuc(f"{noi}: truong_dem «{dem}» phải là trường KHÔNG lặp (ở form gốc)")
        form_da.add(form)
        ra[nhom] = NhomLap(nhom=nhom, form=form, truong_ngay=tn, so_o=int(so), truong_dem=dem)
    return ra


def ten_rong(nhom: str, k: int, truong_dai: str) -> str:
    """Tên cột rộng ảo của trường dạng dài: creat_gt, k=3 ⇒ creat_3_gt (checkbox giữ đuôi ___mã)."""
    return f"{nhom}_{k}_{truong_dai[len(nhom) + 1:]}"


def doi_nhanh_o_lap(bieu_thuc: str, nhom: str, k: int, truong: set[str]) -> str:
    """Branching Logic của trường form lặp viết cho ô thứ k: trường CÙNG form ⇒ tên cột rộng ảo; tên khác giữ."""
    return re.sub(r"\[([A-Za-z][A-Za-z0-9_]*)(?=[\](])",
                  lambda m: "[" + (ten_rong(nhom, k, m.group(1)) if m.group(1) in truong else m.group(1)), bieu_thuc)


def _khoang_k(lap_k: str, nhom_lap: dict[str, NhomLap] | None = None) -> list[int]:
    m = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+|[A-Za-z][A-Za-z0-9]*)\s*", lap_k or "")
    if not m:
        raise LoiCongThuc(f"lap_k «{lap_k}» phải dạng «1-6» hoặc «1-<nhóm lặp>»")
    tu, can = int(m.group(1)), m.group(2)
    if can.isdigit():
        den = int(can)
    else:
        nl = (nhom_lap or {}).get(can)
        if nl is None:
            raise LoiCongThuc(f"lap_k «{lap_k}»: «{can}» không phải nhóm lặp khai ở {TEP_NHOM_LAP}")
        den = nl.so_o
    if tu > den:
        raise LoiCongThuc(f"lap_k «{lap_k}» phải dạng «1-6» (cận dưới ≤ cận trên)")
    return list(range(tu, den + 1))


_HO_CAN_NHOM_RE = re.compile(
    r"""(\bho\(\s*("[^"]*"|'[^']*')\s*,\s*\d+\s*,\s*)(?:"([A-Za-z][A-Za-z0-9]*)"|'([A-Za-z][A-Za-z0-9]*)')(\s*\))"""
)


def _thay_can_nhom(cong_thuc: str, nhom_lap: dict[str, NhomLap]) -> str:
    """ho("creat_{k}_gt", 1, "creat") ⇒ ho("creat_{k}_gt", 1, <so_o>). Mẫu có thể là họ biến phái sinh lặp theo cùng
    nhóm (vd ho("egfr_{k}", 1, "creat") với egfr_k lap_k «1-creat») để hai danh sách luôn dài bằng nhau. Tên không
    phải nhóm ⇒ giữ nguyên để _ds_cot báo lỗi rõ cho đúng biến."""

    def doi(m: re.Match) -> str:
        nl = nhom_lap.get(m.group(3) or m.group(4))
        return m.group(0) if nl is None else f"{m.group(1)}{nl.so_o}{m.group(5)}"

    return _HO_CAN_NHOM_RE.sub(doi, cong_thuc) if nhom_lap else cong_thuc


def _ten_k(ten: str, k: int) -> str:
    phan = ten.split("_")
    if "k" not in phan:
        raise LoiCongThuc(f"biến lặp «{ten}» phải có đoạn «_k» trong tên (vd egfr_k)")
    return "_".join(str(k) if p == "k" else p for p in phan)


def _thay_k_ngoai_chuoi(cong_thuc: str, k: int) -> str:
    """Thay {k} ở NGOÀI chuỗi (chuỗi trong ho("…{k}…") giữ nguyên để ho tự khai triển)."""
    phan = re.split(r"(\"[^\"]*\"|'[^']*')", cong_thuc)
    return "".join(p if p[:1] in "\"'" else p.replace("{k}", str(k)) for p in phan)


def doc_dac_ta(study_dir: Path) -> list[BienPS]:
    """Đọc `_bien-phai-sinh.csv` ⇒ danh sách biến đã khai triển. Tệp vắng ⇒ []."""
    p = study_dir / TEP_DAC_TA
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        hang = list(csv.DictReader(f))
    nhom_lap = doc_nhom_lap(study_dir)
    ra: list[BienPS] = []
    for i, r in enumerate(hang, start=2):
        ten = (r.get("ten_bien") or "").strip()
        if not ten:
            continue
        ct = (r.get("cong_thuc") or "").strip()
        lk = (r.get("lap_k") or "").strip()
        dau = dau_cong_thuc(ten, ct, lk)
        try:
            ngt = doc_nhan_gia_tri(r.get("nhan_gia_tri") or "")
        except LoiCongThuc as e:
            raise LoiCongThuc(f"dòng {i} ({ten}): {e}") from e
        chung = dict(
            nhan=(r.get("nhan") or "").strip(),
            kieu=(r.get("kieu") or "").strip(),
            goc=ten,
            cong_thuc_goc=ct,
            lap_k=lk,
            dau=dau,
            nguoi_duyet=(r.get("nguoi_duyet") or "").strip(),
            nhan_gia_tri=ngt,
            dong=i,
            ngoai_tang=ct.startswith("@"),
        )
        ct_so = _thay_can_nhom(ct, nhom_lap)
        if lk and not ct.startswith("@"):
            try:
                ks = _khoang_k(lk, nhom_lap)
            except LoiCongThuc as e:
                raise LoiCongThuc(f"dòng {i} ({ten}): {e}") from e
            for k in ks:
                ra.append(BienPS(ten=_ten_k(ten, k), cong_thuc=_thay_k_ngoai_chuoi(ct_so, k), **chung))
        else:
            ra.append(BienPS(ten=ten, cong_thuc=ct_so, **chung))
    ten_ds = [b.ten for b in ra]
    trung = sorted({t for t in ten_ds if ten_ds.count(t) > 1})
    if trung:
        raise LoiCongThuc("tên biến phái sinh trùng: " + ", ".join(trung))
    return ra


# ─────────────────────────────── phân tích cú pháp ───────────────────────────────


def _so_hang(n: ast.AST, ngu_canh: str) -> float:
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return float(n.value)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
        return -_so_hang(n.operand, ngu_canh)
    raise LoiCongThuc(f"{ngu_canh}: cần một SỐ")


def _ngay_hang(n: ast.Call) -> float:
    a0 = n.args[0] if len(n.args) == 1 else None
    if a0 is None or n.keywords or not isinstance(a0, ast.Constant) or not isinstance(a0.value, str):
        raise LoiCongThuc('ngay(...) cần đúng một chuỗi «YYYY-MM-DD»')
    try:
        d = datetime.strptime(a0.value, "%Y-%m-%d").date()
    except ValueError as e:
        raise LoiCongThuc(f"ngay(\"{a0.value}\") không phải ngày YYYY-MM-DD hợp lệ") from e
    return float((d - NGAY_GOC).days)


def _ds_cot(n: ast.AST) -> list[str]:
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "ho":
        if len(n.args) != 3 or n.keywords:
            raise LoiCongThuc('ho("mau_{k}", tu, den) cần đúng 3 tham số')
        mau = n.args[0]
        if not (isinstance(mau, ast.Constant) and isinstance(mau.value, str) and "{k}" in mau.value):
            raise LoiCongThuc('ho(...): tham số đầu là chuỗi có «{k}»')
        a2 = n.args[2]
        if isinstance(a2, ast.Constant) and isinstance(a2.value, str):
            raise LoiCongThuc(
                f'ho(...): cận «{a2.value}» không phải nhóm lặp khai ở {TEP_NHOM_LAP} '
                f'(vd ho("creat_{{k}}_gt", 1, "creat") khi đã khai nhóm creat)'
            )
        tu, den = int(_so_hang(n.args[1], "ho")), int(_so_hang(a2, "ho"))
        if tu > den:
            raise LoiCongThuc("ho(...): tu > den")
        ds = [mau.value.replace("{k}", str(k)) for k in range(tu, den + 1)]
    elif isinstance(n, ast.List):
        ds = []
        for x in n.elts:
            if not isinstance(x, ast.Name):
                raise LoiCongThuc("danh sách cột chỉ chứa TÊN cột, vd [a1, a2]")
            ds.append(x.id)
    else:
        raise LoiCongThuc("cần danh sách cột: [a1, a2] hoặc ho(\"x_{k}\", 1, 6)")
    if not ds:
        raise LoiCongThuc("danh sách cột rỗng")
    for t in ds:
        if not TEN_COT_RE.match(t):
            raise LoiCongThuc(f"tên cột «{t}» không hợp lệ")
    return ds


def _ds_so(n: ast.AST, ngu_canh: str) -> list[float]:
    if not isinstance(n, ast.List):
        raise LoiCongThuc(f"{ngu_canh}: cần danh sách số, vd [7, 8]")
    return [_so_hang(x, ngu_canh) for x in n.elts]


def _tham_so(kieu: str, n: ast.AST, ten_ham: str) -> object:
    if kieu == "bt":
        return _cay(n)
    if kieu == "ds":
        return _ds_cot(n)
    if kieu == "so_ds":
        return _ds_so(n, ten_ham)
    if kieu == "so":
        return _so_hang(n, ten_ham)
    if kieu == "phep":
        if not (isinstance(n, ast.Constant) and n.value in PHEP_SS):
            raise LoiCongThuc(f'{ten_ham}: phép so sánh phải là một trong {sorted(PHEP_SS)} (dạng chuỗi, vd "<")')
        return n.value
    if kieu == "trung_ngay":
        if not (isinstance(n, ast.Constant) and n.value in TRUNG_NGAY):
            raise LoiCongThuc(f'{ten_ham}: trung_ngay phải là một trong {sorted(TRUNG_NGAY)} (dạng chuỗi)')
        return n.value
    if kieu == "bool":
        if isinstance(n, ast.Constant) and isinstance(n.value, bool):
            return n.value
        v = _so_hang(n, ten_ham)
        if v not in (0.0, 1.0):
            raise LoiCongThuc(f"{ten_ham}: giá trị đúng/sai là True/False hoặc 1/0")
        return bool(v)
    raise AssertionError(kieu)


def _cay(n: ast.AST) -> dict:
    """AST Python ⇒ cây trung gian (chỉ tập con cho phép)."""
    if isinstance(n, ast.Constant):
        if isinstance(n.value, bool) or not isinstance(n.value, (int, float)):
            raise LoiCongThuc(f"hằng «{n.value!r}» không dùng được ở đây (chuỗi chỉ trong ngay/ho/phép so sánh)")
        return {"t": "so", "v": float(n.value)}
    if isinstance(n, ast.Name):
        if not TEN_COT_RE.match(n.id):
            raise LoiCongThuc(f"tên cột «{n.id}» không hợp lệ")
        return {"t": "cot", "ten": n.id}
    if isinstance(n, ast.BinOp) and type(n.op) in PHEP_SO:
        return {"t": "op", "op": PHEP_SO[type(n.op)], "a": _cay(n.left), "b": _cay(n.right)}
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
        return {"t": "am", "a": _cay(n.operand)}
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.UAdd):
        return _cay(n.operand)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
        return {"t": "khong", "a": _cay(n.operand)}
    if isinstance(n, ast.BoolOp):
        return {"t": "va" if isinstance(n.op, ast.And) else "hoac", "ds": [_cay(x) for x in n.values]}
    if isinstance(n, ast.Compare):
        if len(n.ops) != 1 or type(n.ops[0]) not in PHEP_SS_AST:
            raise LoiCongThuc("so sánh chỉ một phép mỗi lần (viết a < b and b < c thay cho a < b < c)")
        return {"t": "ss", "op": PHEP_SS_AST[type(n.ops[0])], "a": _cay(n.left), "b": _cay(n.comparators[0])}
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
        ten = n.func.id
        if ten == "ngay":
            return {"t": "so", "v": _ngay_hang(n)}
        if ten == "ho":
            raise LoiCongThuc("ho(...) chỉ dùng làm danh sách cột trong một hàm (vd dem_co_gt(ho(\"x_{k}\", 1, 6)))")
        if ten not in HAM:
            raise LoiCongThuc(f"hàm «{ten}» không có trong danh sách cho phép: {', '.join(sorted(HAM))}")
        dt = HAM[ten]
        if len(n.args) != len(dt["vt"]):
            raise LoiCongThuc(f"{ten}(...) cần {len(dt['vt'])} tham số vị trí, nhận {len(n.args)}")
        doi = [_tham_so(k, a, ten) for k, a in zip(dt["vt"], n.args)]
        kw: dict[str, object] = {}
        for k in n.keywords:
            if k.arg not in dt["kw"]:
                raise LoiCongThuc(f"{ten}(...) không có tham số tên «{k.arg}»")
            kw[k.arg] = _tham_so(dt["kw"][k.arg][0], k.value, ten)
        for k, (_kieu, md) in dt["kw"].items():
            kw.setdefault(k, md)
        _kiem_ham(ten, doi, kw)
        return {"t": "ham", "ten": ten, "a": doi, "kw": kw}
    raise LoiCongThuc(f"cấu trúc «{ast.dump(n)[:60]}…» không được phép trong công thức")


def _kiem_ham(ten: str, doi: list, kw: dict) -> None:
    if ten == "nhom":
        cat, nhan = doi[1], doi[2]
        if not cat or any(b <= a for a, b in zip(cat, cat[1:])):
            raise LoiCongThuc("nhom(...): mốc cắt phải tăng dần nghiêm ngặt và không rỗng")
        if len(nhan) != len(cat) + 1:
            raise LoiCongThuc(f"nhom(...): {len(cat)} mốc cắt cần {len(cat) + 1} mã nhóm, nhận {len(nhan)}")
    if ten in ("bo_ma", "trong", "dem", "tat_ca") and not doi[1]:
        raise LoiCongThuc(f"{ten}(...): danh sách mã rỗng")
    if ten == "tb_hop_le":
        hl = kw.get("hop_le")
        if hl is not None and (len(hl) != 2 or hl[0] > hl[1]):
            raise LoiCongThuc("tb_hop_le: hop_le=[thấp, cao]")
        if not 0.0 <= float(kw["ty_le_toi_thieu"]) <= 1.0:
            raise LoiCongThuc("tb_hop_le: ty_le_toi_thieu trong [0, 1]")
    if ten in ("gt_moi_nhat", "co_hai_lan") and len(doi[0]) != len(doi[1]):
        raise LoiCongThuc(f"{ten}(...): danh sách giá trị và danh sách ngày phải dài bằng nhau")
    if ten == "co_hai_lan" and float(kw["cach_ngay"]) < 0:
        raise LoiCongThuc("co_hai_lan: cach_ngay ≥ 0")


def phan_tich(cong_thuc: str) -> dict:
    s = chuan_cong_thuc(cong_thuc)
    if not s:
        raise LoiCongThuc("công thức rỗng")
    if "{k}" in re.sub(r"\"[^\"]*\"|'[^']*'", "", s):
        raise LoiCongThuc("công thức còn «{k}» ngoài ho(...) mà dòng khai không có lap_k")
    try:
        cay = ast.parse(s, mode="eval").body
    except SyntaxError as e:
        raise LoiCongThuc(f"lỗi cú pháp: {e.msg}") from e
    return _cay(cay)


def cot_cua_cay(cay: dict) -> list[str]:
    """Mọi tên cột cây tham chiếu (giữ thứ tự xuất hiện, không trùng)."""
    ra: list[str] = []

    def di(n):
        if isinstance(n, dict):
            if n.get("t") == "cot":
                ra.append(n["ten"])
            for k in ("a", "b"):
                if isinstance(n.get(k), dict):
                    di(n[k])
            for x in n.get("ds", []) if n.get("t") in ("va", "hoac") else []:
                di(x)
            if n.get("t") == "ham":
                dt = HAM[n["ten"]]
                for kieu, x in zip(dt["vt"], n["a"]):
                    if kieu == "bt":
                        di(x)
                    elif kieu == "ds":
                        ra.extend(x)

    di(cay)
    return list(dict.fromkeys(ra))


# ─────────────────────────────── danh mục cột nguồn ───────────────────────────────


@dataclass
class DanhMuc:
    """Cột nguồn có trong dữ liệu + cột nào là NGÀY."""

    cot: set[str]
    ngay: set[str]
    calc: set[str] = field(default_factory=set)
    nguon: str = ""
    # 15/11/2026 (soan-tu-calc): biểu thức «Choices, Calculations» và nhãn của từng trường calc, theo thứ tự từ điển.
    calc_bt: dict[str, str] = field(default_factory=dict)
    calc_nhan: dict[str, str] = field(default_factory=dict)
    #: 22/11/2026 (gán đa trị theo nhánh): «Branching Logic (Show field only if...)» của từng cột — trường CHỈ ÁP cho
    #: nhóm con thoả điều kiện (vd hba1c_gt chỉ khi [co_hba1c] = '1'); cột con checkbox thừa hưởng nhánh của trường gốc.
    nhanh: dict[str, str] = field(default_factory=dict)
    #: 12/12/2026 (nhóm lặp dạng dài): «Text Validation Max» từng cột (số) · nhóm lặp đã khai · cột DẠNG DÀI của từng
    #: nhóm (thứ tự từ điển, checkbox đã thành <trường>___<mã>) · trường khoá bản ghi (trường đầu của từ điển).
    toi_da: dict[str, float] = field(default_factory=dict)
    nhom_lap: dict[str, NhomLap] = field(default_factory=dict)
    cot_dai: dict[str, list[str]] = field(default_factory=dict)
    khoa: str = ""


def doc_danh_muc_tu_dien(study_dir: Path, study: str) -> DanhMuc:
    """Từ điển G5 (nếu có) hoặc `_bo-bien-rieng.csv`: tên cột dữ liệu (checkbox ⇒ <trường>___<mã>), cột ngày, calc."""
    p = study_dir / f"G5_REDCap_dictionary_{study}.csv"
    if not p.exists():
        p = study_dir / TEP_BO_BIEN
    if not p.exists():
        raise KhongDoDuoc(f"không thấy từ điển G5 hay {TEP_BO_BIEN} trong {study_dir}")
    with open(p, encoding="utf-8-sig", newline="") as f:
        hang = list(csv.DictReader(f))
    if not hang:
        raise KhongDoDuoc(f"{p.name} rỗng")
    k = list(hang[0])

    def tim(*mau: str) -> str:
        for c in k:
            if any(m.lower() in c.lower() for m in mau):
                return c
        raise KhongDoDuoc(f"{p.name} thiếu cột {mau[0]}")

    c_ten, c_loai = tim("Variable / Field Name", "Variable"), tim("Field Type")
    c_lc, c_kt = tim("Choices, Calculations", "Choices"), tim("Text Validation Type")
    c_nhan = next((c for c in k if "field label" in c.lower()), None)
    c_nhanh = next((c for c in k if "branching" in c.lower()), None)
    c_form = next((c for c in k if "form name" in c.lower()), None)
    c_max = next((c for c in k if "validation max" in c.lower()), None)
    nhom_lap = doc_nhom_lap(study_dir)
    if nhom_lap and c_form is None:
        raise KhongDoDuoc(f"{p.name} thiếu cột Form Name — không nhận ra trường của nhóm lặp ({TEP_NHOM_LAP})")
    form_nhom = {nl.form: nl for nl in nhom_lap.values()}

    def nhom_cua(r: dict) -> NhomLap | None:
        return form_nhom.get((r.get(c_form) or "").strip()) if c_form else None

    def so_toi_da(r: dict) -> float | None:
        try:
            v = float((r.get(c_max) or "").strip()) if c_max else None
        except ValueError:
            return None
        return v if v is not None and math.isfinite(v) else None

    # lượt 1 — trường dạng dài của từng nhóm lặp (để đổi tên trong nhánh) + kiểm khai báo nhóm khớp từ điển
    truong_nhom: dict[str, list[str]] = {n: [] for n in nhom_lap}
    loai_cua: dict[str, str] = {}
    tran_cua: dict[str, float | None] = {}
    for r in hang:
        ten, loai = r[c_ten].strip(), r[c_loai].strip().lower()
        if not ten or loai == "descriptive":
            continue
        loai_cua[ten] = (r.get(c_kt) or "").strip().lower()
        tran_cua[ten] = so_toi_da(r)
        nl = nhom_cua(r)
        if nl is None:
            m = re.match(r"^([A-Za-z][A-Za-z0-9]*)_\d+_", ten)
            if m and m.group(1) in nhom_lap:
                raise LoiCongThuc(
                    f"{p.name}: trường gốc «{ten}» trùng tên cột ảo của nhóm lặp «{m.group(1)}» — đổi tên"
                )
            continue
        if not ten.startswith(nl.nhom + "_"):
            raise LoiCongThuc(f"{p.name}: trường «{ten}» của form lặp «{nl.form}» phải bắt đầu bằng «{nl.nhom}_»")
        truong_nhom[nl.nhom].append(ten)
    for n, nl in nhom_lap.items():
        if not truong_nhom[n]:
            raise LoiCongThuc(
                f"{TEP_NHOM_LAP}: nhóm «{n}» khai form «{nl.form}» nhưng {p.name} không có trường nào thuộc form đó"
            )
        if nl.truong_ngay not in truong_nhom[n] or not loai_cua.get(nl.truong_ngay, "").startswith("date"):
            raise LoiCongThuc(
                f"{TEP_NHOM_LAP}: truong_ngay «{nl.truong_ngay}» phải là trường NGÀY (date_*) của form «{nl.form}»"
            )
        if nl.truong_dem and (nl.truong_dem not in loai_cua or nl.truong_dem in truong_nhom[n]):
            raise LoiCongThuc(
                f"{TEP_NHOM_LAP}: truong_dem «{nl.truong_dem}» phải là trường của form gốc trong {p.name}"
            )
        tran = tran_cua.get(nl.truong_dem) if nl.truong_dem else None
        if tran is not None and tran > nl.so_o:
            raise LoiCongThuc(
                f"{TEP_NHOM_LAP}: nhóm «{n}» có {nl.so_o} ô nhưng {p.name} cho {nl.truong_dem} tới {tran:g} — bản ghi "
                f"hợp lệ theo từ điển sẽ bị xoay chặn; nâng so_o ≥ {tran:g} hoặc hạ trần trường đếm"
            )

    nhanh: dict[str, str] = {}
    cot: set[str] = set()
    ngay: set[str] = set()
    calc: set[str] = set()
    calc_bt: dict[str, str] = {}
    calc_nhan: dict[str, str] = {}
    toi_da: dict[str, float] = {}
    cot_dai: dict[str, list[str]] = {n: [] for n in nhom_lap}
    for r in hang:
        ten, loai = r[c_ten].strip(), r[c_loai].strip().lower()
        if not ten or loai == "descriptive":
            continue
        if loai == "calc":
            calc.add(ten)
            calc_bt[ten] = (r.get(c_lc) or "").strip()
            calc_nhan[ten] = (r.get(c_nhan) or "").strip() if c_nhan else ""
            continue
        nl = nhom_cua(r)
        nh0 = " ".join((r.get(c_nhanh) or "").split()) if c_nhanh else ""
        td = so_toi_da(r)
        if loai == "checkbox":
            dai = [f"{ten}___{phan.split(',', 1)[0].strip()}" for phan in r[c_lc].split("|") if "," in phan]
        else:
            dai = [ten]
        if nl is not None:
            cot_dai[nl.nhom].extend(dai)
        # trường thường ⇒ chính nó; trường của nhóm lặp ⇒ cột rộng ảo k = 1…so_o
        for kk in range(1, nl.so_o + 1) if nl is not None else [0]:
            nh = doi_nhanh_o_lap(nh0, nl.nhom, kk, set(truong_nhom[nl.nhom])) if nl is not None and nh0 else nh0
            for c in dai:
                cr = ten_rong(nl.nhom, kk, c) if nl is not None else c
                cot.add(cr)
                if nh:
                    nhanh[cr] = nh
                if td is not None:
                    toi_da[cr] = td
                if loai != "checkbox" and r[c_kt].strip().lower().startswith("date"):
                    ngay.add(cr)
    khoa = next((r[c_ten].strip() for r in hang if r[c_ten].strip()), "")
    return DanhMuc(cot=cot, ngay=ngay, calc=calc, nguon=p.name, calc_bt=calc_bt, calc_nhan=calc_nhan, nhanh=nhanh,
                   toi_da=toi_da, nhom_lap=nhom_lap, cot_dai=cot_dai, khoa=khoa)  # fmt: skip


# ─────────────────────────────── kiểm toàn bộ đặc tả ───────────────────────────────


@dataclass
class KetQuaKiem:
    bien: list[BienPS]
    loi: dict[str, str]
    thu_tu: list[str]
    trang_thai: dict[str, str]


_HO_O_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_]*?)_(\d+)(?:_|$)")


def _cac_ham(n: object):
    """Mọi nút hàm trong cây (đệ quy, kể cả hàm lồng trong tham số biểu thức)."""
    if not isinstance(n, dict):
        return
    if n.get("t") == "ham":
        yield n
        for kieu, x in zip(HAM[n["ten"]]["vt"], n["a"]):
            if kieu == "bt":
                yield from _cac_ham(x)
        return
    for kk in ("a", "b"):
        yield from _cac_ham(n.get(kk))
    for x in n.get("ds", []) if n.get("t") in ("va", "hoac") else []:
        yield from _cac_ham(x)


def _ho_thieu_o(tien_to: str, n_o: int, dm: DanhMuc, ai: str, sua: str) -> str:
    """Một họ ô «<tiền tố>_1…_<n_o>» có phủ hết số kết quả từ điển cho phép không? Rỗng = phủ (hoặc không phán được
    vì từ điển không có trường đếm «so_lan_<tiền tố>»)."""
    nl = dm.nhom_lap.get(tien_to)
    if nl is not None:
        if n_o < nl.so_o:
            return f"mất kết quả: {ai} chỉ tới {tien_to}_{n_o} trong khi nhóm lặp «{tien_to}» có {nl.so_o} ô — {sua}"
        return ""
    dem = f"so_lan_{tien_to}"
    if dem not in dm.cot:
        return ""
    td = dm.toi_da.get(dem)
    if td is not None and td <= n_o:
        return ""
    tran = "không đặt trần" if td is None else f"tới {td:g}"
    return (
        f"mất kết quả: {ai} chỉ tới ô cố định {tien_to}_{n_o} nhưng từ điển cho {dem} {tran} — kết quả thứ "
        f"{n_o + 1} trở đi không bao giờ vào công thức; khai nhóm lặp «{tien_to}» ở {TEP_NHOM_LAP} (dạng dài) "
        f"hoặc đặt trần {dem} ≤ {n_o}"
    )


def mat_ket_qua_cua_cay(cay: dict | None, dm: DanhMuc, sua: str = "") -> str:
    """Đường (1) của chốt «mất kết quả» trên MỘT cây công thức: hàm nhận danh sách cột đọc họ ô ít hơn số ô nhóm lặp.
    Rỗng = không mất. Tách khỏi `_mat_ket_qua` 22/12/2026: chốt CAPA-20261212-01 chỉ áp cho `_bien-phai-sinh.csv`, nên
    biểu thức cùng dạng trong đặc tả G6 (`G6_DAC_TA_SAP.json`) giữ 6 ô creatinin sau khi bộ biến lên 100 ô mà không
    chốt nào đỏ. `sua`: gợi ý sửa của nơi gọi (đặc tả G6 chỉ nhận số ô, không nhận tên nhóm)."""
    for n in _cac_ham(cay):
        for kieu, ds in zip(HAM[n["ten"]]["vt"], n["a"]):
            if kieu != "ds":
                continue
            ho: dict[str, int] = {}
            for c in ds:
                m = _HO_O_RE.match(c)
                if m:
                    ho[m.group(1)] = max(ho.get(m.group(1), 0), int(m.group(2)))
            for tien_to, n_o in ho.items():
                loi = _ho_thieu_o(tien_to, n_o, dm, f"{n['ten']} đọc {tien_to}_1…",
                                  sua or f'viết ho("{tien_to}_{{k}}_…", 1, "{tien_to}")')  # fmt: skip
                if loi:
                    return loi
    return ""


def _mat_ket_qua(b: BienPS, ds_cot: list[str], dm: DanhMuc) -> str:
    """Chốt phòng ngừa CAPA-20261212-01 (12/12/2026): công thức đọc một họ ô CỐ ĐỊNH ít hơn số kết quả từ điển cho
    phép ⇒ kết quả ngoài ô không bao giờ vào công thức. Hai đường: (1) hàm nhận DANH SÁCH cột (gt_moi_nhat,
    co_hai_lan, co_it_nhat, dem…) đọc họ «<họ>_<k>_…»; (2) biến lặp `lap_k` số cố định sinh từ họ đó (vd egfr_k
    «1-6» tính từ creat_{k}_gt). Họ không có trường đếm so_lan_<họ> (vd câu hỏi q_1…q_10) ⇒ không phán."""
    loi = mat_ket_qua_cua_cay(b.cay, dm)
    if loi:
        return loi
    if b.lap_k:
        try:
            den = max(_khoang_k(b.lap_k, dm.nhom_lap))
        except LoiCongThuc:
            return ""
        for tien_to in dict.fromkeys(m.group(1) for c in ds_cot if (m := _HO_O_RE.match(c))):
            loi = _ho_thieu_o(tien_to, den, dm, f"biến lặp {b.goc} (lap_k «{b.lap_k}») sinh từ {tien_to}_1…",
                              f"dùng lap_k «1-{tien_to}»")  # fmt: skip
            if loi:
                return loi
    return ""


def kiem_dac_ta(bien: list[BienPS], dm: DanhMuc) -> KetQuaKiem:
    """Phân tích mọi công thức, kiểm cột nguồn, phụ thuộc, vòng; trả trạng thái từng biến."""
    loi: dict[str, str] = {}
    # tên trùng cột dữ liệu là LỖI của dòng phái sinh đó — mọi tham chiếu tên ấy hiểu là CỘT DỮ LIỆU (không phụ thuộc
    # vào dòng lỗi): một dòng khai sai không được kéo theo mọi công thức dùng đúng cột dữ liệu
    ten_ps = {b.ten for b in bien if b.ten not in dm.cot}
    for b in bien:
        if b.ten in dm.cot:
            loi[b.ten] = f"tên «{b.ten}» trùng một cột dữ liệu nhập — đổi tên biến phái sinh"
            continue
        if not TEN_COT_RE.match(b.ten) or len(b.ten.encode("utf-8")) > 64:
            loi[b.ten] = "tên biến phải bắt đầu bằng chữ, chỉ chữ/số/_ , ≤ 64 byte (SPSS)"
            continue
        if b.ngoai_tang or not b.cong_thuc.strip():
            continue
        try:
            b.cay = phan_tich(b.cong_thuc)
        except LoiCongThuc as e:
            loi[b.ten] = str(e)
            continue
        ds = cot_cua_cay(b.cay)
        thieu = [c for c in ds if c not in dm.cot and c not in ten_ps]
        if thieu:
            calc = [c for c in thieu if c in dm.calc]
            loi[b.ten] = (
                "cột không có trong dữ liệu nhập: "
                + ", ".join(thieu)
                + (
                    f" ({', '.join(calc)} là trường calc — nhập Excel/SPSS không tính calc; khai thành biến phái sinh)"
                    if calc
                    else ""
                )
            )
            continue
        mat = _mat_ket_qua(b, ds, dm)
        if mat:
            loi[b.ten] = mat
            continue
        b.phu_thuoc = [c for c in ds if c in ten_ps]
        b.nguon = [c for c in ds if c not in ten_ps]
    # phụ thuộc vào biến lỗi/chưa có công thức/ngoài tầng
    theo_ten = {b.ten: b for b in bien}
    thay_doi = True
    while thay_doi:
        thay_doi = False
        for b in bien:
            if b.ten in loi or b.cay is None:
                continue
            hong = [
                p
                for p in b.phu_thuoc
                if p in loi or theo_ten[p].cay is None
            ]
            if hong:
                loi[b.ten] = "phụ thuộc biến chưa tính được: " + ", ".join(hong)
                thay_doi = True
    # thứ tự topo + vòng
    thu_tu: list[str] = []
    trang: dict[str, int] = {}

    def tham(t: str, duong: list[str]) -> None:
        if trang.get(t) == 2:
            return
        if trang.get(t) == 1:
            vong = duong[duong.index(t) :] + [t]
            for x in vong:
                loi.setdefault(x, "vòng phụ thuộc: " + " → ".join(vong))
            return
        trang[t] = 1
        for p in theo_ten[t].phu_thuoc:
            tham(p, duong + [t])
        trang[t] = 2
        thu_tu.append(t)

    for b in bien:
        if b.cay is not None and b.ten not in loi:
            tham(b.ten, [])
    thu_tu = [t for t in thu_tu if t not in loi]
    tt: dict[str, str] = {}
    for b in bien:
        if b.ten in loi:
            tt[b.ten] = "LOI"
        elif b.ngoai_tang:
            tt[b.ten] = "NGOAI_TANG"
        elif not b.cong_thuc.strip():
            tt[b.ten] = "CHUA_CO_CONG_THUC"
        else:
            tt[b.ten] = trang_thai_duyet(b.nguoi_duyet, b.dau)
    return KetQuaKiem(bien=bien, loi=loi, thu_tu=thu_tu, trang_thai=tt)


def bao_dong(kq: KetQuaKiem, ten_can: list[str]) -> list[str]:
    """Bao đóng phụ thuộc của các biến cần (theo thứ tự tính)."""
    theo_ten = {b.ten: b for b in kq.bien}
    can: set[str] = set()

    def them(t: str) -> None:
        if t in can:
            return
        can.add(t)
        for p in theo_ten[t].phu_thuoc:
            them(p)

    for t in ten_can:
        if t in theo_ten:
            them(t)
    return [t for t in kq.thu_tu if t in can] + sorted(t for t in can if t not in kq.thu_tu)


# ─────────────────────────────── tính bằng Python ───────────────────────────────


def _np():
    import numpy as np  # noqa: PLC0415

    return np


def _pd():
    import pandas as pd  # noqa: PLC0415

    return pd


def cot_so(df, ten: str, la_ngay: bool):
    """Cột dữ liệu ⇒ số thực (NaN = thiếu). Ngày ISO ⇒ số ngày từ 01/01/1970; chữ/ngày hỏng ⇒ NaN."""
    pd = _pd()
    s = df[ten]
    if la_ngay:
        d = pd.to_datetime(s.astype("string").str.strip(), format="%Y-%m-%d", errors="coerce")
        return ((d - pd.Timestamp(NGAY_GOC)).dt.days).astype("float64")
    if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
        return s.astype("float64")
    return pd.to_numeric(s.astype("string").str.strip(), errors="coerce").astype("float64")


def _sach(x):
    np = _np()
    x = x.astype("float64")
    return x.where(np.isfinite(x))


def _dung(x):
    """Giá trị ⇒ logic 1/0/NaN (khác 0 là đúng)."""
    return (x != 0).astype("float64").where(x.notna())


def _ss(a, b, op: str):
    np = _np()
    f = {"==": np.equal, "!=": np.not_equal, "<": np.less, "<=": np.less_equal, ">": np.greater, ">=": np.greater_equal}
    return f[op](a, b).astype("float64").where(a.notna() & b.notna())


def tinh_cay(cay: dict, cot: dict, idx):
    """Tính một cây trên các cột đã chuẩn hoá (dict tên ⇒ Series float, cùng chỉ mục idx). Trả Series float."""
    np, pd = _np(), _pd()
    t = cay["t"]
    if t == "so":
        return pd.Series(cay["v"], index=idx, dtype="float64")
    if t == "cot":
        return cot[cay["ten"]]
    if t == "op":
        a, b = tinh_cay(cay["a"], cot, idx), tinh_cay(cay["b"], cot, idx)
        with np.errstate(all="ignore"):
            if cay["op"] == "+":
                r = a + b
            elif cay["op"] == "-":
                r = a - b
            elif cay["op"] == "*":
                r = a * b
            elif cay["op"] == "/":
                r = a / b.where(b != 0)
            else:
                r = a**b
        return _sach(r)
    if t == "am":
        return -tinh_cay(cay["a"], cot, idx)
    if t == "ss":
        return _ss(tinh_cay(cay["a"], cot, idx), tinh_cay(cay["b"], cot, idx), cay["op"])
    if t == "khong":
        d = _dung(tinh_cay(cay["a"], cot, idx))
        return (1.0 - d).where(d.notna())
    if t in ("va", "hoac"):
        ds = [_dung(tinh_cay(x, cot, idx)) for x in cay["ds"]]
        m = pd.concat(ds, axis=1)
        if t == "va":
            r = pd.Series(1.0, index=idx)
            r[m.isna().any(axis=1)] = np.nan
            r[(m == 0).any(axis=1)] = 0.0
        else:
            r = pd.Series(0.0, index=idx)
            r[m.isna().any(axis=1)] = np.nan
            r[(m == 1).any(axis=1)] = 1.0
        return r
    if t == "ham":
        return _ham_py(cay, cot, idx)
    raise AssertionError(t)


def _ma_tran(cot: dict, ds: list[str]):
    pd = _pd()
    return pd.concat([cot[c].rename(c) for c in ds], axis=1)


def _ham_py(cay: dict, cot: dict, idx):
    np, pd = _np(), _pd()
    ten, a, kw = cay["ten"], cay["a"], cay["kw"]
    if ten == "thieu":
        return pd.Series(np.nan, index=idx, dtype="float64")
    if ten == "neu":
        dk = _dung(tinh_cay(a[0], cot, idx))
        x, y = tinh_cay(a[1], cot, idx), tinh_cay(a[2], cot, idx)
        return pd.Series(np.where(dk == 1, x, y), index=idx, dtype="float64").where(dk.notna())
    if ten == "bo_ma":
        x = tinh_cay(a[0], cot, idx)
        return x.where(~x.isin(a[1]))
    if ten == "la_thieu":
        return tinh_cay(a[0], cot, idx).isna().astype("float64")
    if ten == "can_bac_hai":
        x = tinh_cay(a[0], cot, idx)
        return np.sqrt(x.where(x >= 0))
    if ten == "trong":
        x = tinh_cay(a[0], cot, idx)
        return x.isin(a[1]).astype("float64").where(x.notna())
    if ten == "nhom":
        x = tinh_cay(a[0], cot, idx)
        cat, nhan = a[1], a[2]
        r = pd.Series(np.nan, index=idx, dtype="float64")
        r[x < cat[0]] = nhan[0]
        for i in range(1, len(cat)):
            r[(x >= cat[i - 1]) & (x < cat[i])] = nhan[i]
        r[x >= cat[-1]] = nhan[-1]
        return r.where(x.notna())
    if ten == "tb_hop_le":
        m = _ma_tran(cot, a[0])
        kad = list(kw.get("khong_ap_dung") or [])
        ap = ~m.isin(kad) if kad else pd.DataFrame(True, index=m.index, columns=m.columns)
        hl = kw.get("hop_le")
        hop = m.notna() & ap & ((m >= hl[0]) & (m <= hl[1]) if hl else True)
        na, nv = ap.sum(axis=1).astype("float64"), hop.sum(axis=1).astype("float64")
        tong = m.where(hop).sum(axis=1, min_count=1)
        ty = float(kw["ty_le_toi_thieu"])
        ok = (na > 0) & (nv > 0) & (nv - ty * na >= -SAI_SO_TY_LE)
        return (tong / nv).where(ok)
    if ten in ("dem", "tat_ca"):
        m = _ma_tran(cot, a[0])
        dung = m.isin(a[1])
        if kw.get("ke_ca_trong"):
            dung = dung | m.isna()
        d = dung.sum(axis=1).astype("float64")
        return d if ten == "dem" else (d == len(a[0])).astype("float64")
    if ten == "dem_co_gt":
        return _ma_tran(cot, a[0]).notna().sum(axis=1).astype("float64")
    if ten == "co_it_nhat":
        m = _ma_tran(cot, a[0])
        f = {"==": m.eq, "!=": m.ne, "<": m.lt, "<=": m.le, ">": m.gt, ">=": m.ge}[a[1]]
        return (f(a[2]) & m.notna()).any(axis=1).astype("float64")
    if ten == "gt_moi_nhat":
        g, d = _ma_tran(cot, a[0]), _ma_tran(cot, a[1])
        r = pd.Series(np.nan, index=idx, dtype="float64")
        tot = pd.Series(np.nan, index=idx, dtype="float64")
        tn = kw.get("trung_ngay")
        for i in range(len(a[0])):
            gi, di = g.iloc[:, i], d.iloc[:, i]
            hon = {"nho_nhat": gi < r, "lon_nhat": gi > r}.get(tn, True)
            thay = (di > tot) | ((di == tot) & hon)
            chon = gi.notna() & di.notna() & (tot.isna() | thay)
            r[chon], tot[chon] = gi[chon], di[chon]
        return r
    if ten == "co_hai_lan":
        g, d = _ma_tran(cot, a[0]), _ma_tran(cot, a[1])
        f = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}[a[2]]
        # mảng numpy: hai DataFrame khác TÊN cột (egfr_k · creat_k_ngay) mà «&» thì pandas căn theo nhãn ⇒ toàn False
        gv, dv = g.to_numpy(dtype="float64"), d.to_numpy(dtype="float64")
        with np.errstate(invalid="ignore"):
            thoa = getattr(np, {"eq": "equal", "ne": "not_equal", "lt": "less", "le": "less_equal", "gt": "greater",
                                "ge": "greater_equal"}[f])(gv, a[3]) & ~np.isnan(gv) & ~np.isnan(dv)  # fmt: skip
        r = np.zeros(len(idx))
        k = len(a[0])
        for i in range(k):
            for j in range(i + 1, k):
                with np.errstate(invalid="ignore"):
                    ok = thoa[:, i] & thoa[:, j] & (np.abs(dv[:, i] - dv[:, j]) >= kw["cach_ngay"])
                r[ok] = 1.0
        return pd.Series(r, index=idx, dtype="float64")
    if ten == "ckd_epi_2021":
        scr, tuoi, nu = (tinh_cay(x, cot, idx) for x in a)
        nu1 = (nu != 0).astype("float64").where(nu.notna())
        kap = 0.9 - 0.2 * nu1
        alp = -0.302 + 0.061 * nu1
        hs = 1 + 0.012 * nu1
        q = scr / kap
        with np.errstate(all="ignore"):
            r = 142 * np.minimum(q, 1.0) ** alp * np.maximum(q, 1.0) ** (-1.2) * 0.9938**tuoi * hs
        return _sach(pd.Series(r, index=idx))
    raise AssertionError(ten)


def tinh_df(df, kq: KetQuaKiem, dm: DanhMuc, ten_can: list[str] | None = None):
    """Tính biến phái sinh (ten_can + phụ thuộc; None = mọi biến tính được) ⇒ DataFrame các cột mới (float)."""
    pd = _pd()
    theo_ten = {b.ten: b for b in kq.bien}
    ds = bao_dong(kq, ten_can) if ten_can is not None else list(kq.thu_tu)
    hong = [t for t in ds if kq.trang_thai.get(t) in ("LOI", "CHUA_CO_CONG_THUC", "NGOAI_TANG")]
    if hong:
        raise TuChoi("không tính được: " + "; ".join(f"{t} ({kq.trang_thai[t]}: {kq.loi.get(t, '')})" for t in hong))
    nguon = list(dict.fromkeys(c for t in ds for c in theo_ten[t].nguon))
    vang = [c for c in nguon if c not in df.columns]
    if vang:
        raise TuChoi("dữ liệu thiếu cột nguồn: " + ", ".join(vang))
    cot = {c: cot_so(df, c, c in dm.ngay) for c in nguon}
    ra = pd.DataFrame(index=df.index)
    for t in ds:
        v = tinh_cay(theo_ten[t].cay, cot, df.index)
        cot[t] = v
        ra[t] = v
    return ra


# ─────────────────────────────── sinh mã SPSS ───────────────────────────────


def so_spss(v: float) -> str:
    """Số in cho cú pháp (không dùng ký hiệu mũ)."""
    if float(v).is_integer():
        return str(int(v))
    s = format(v, ".15g")
    if "e" in s or "E" in s:
        s = f"{v:.20f}".rstrip("0").rstrip(".")
    return s


class SinhSpss:
    """Sinh lệnh SPSS. `ten_spss` = {cột CSV: (tên SPSS, là biến số trong .sav)}; cột ngày (chuỗi ISO) ⇒ số ngày."""

    TIEN_TO = "ebm_bps_"

    def __init__(self, ten_spss: dict[str, tuple[str, bool]], ngay: set[str], dang_co: set[str]):
        self.ten_spss = ten_spss
        self.ngay = ngay
        self.dang_co = {x.upper() for x in dang_co}
        self.dong: list[str] = []
        self.so_tam = 0
        self.tam: list[str] = []
        self.nguon: dict[str, str] = {}

    def _tam(self) -> str:
        while True:
            self.so_tam += 1
            t = f"{self.TIEN_TO}{self.so_tam}"
            if t.upper() not in self.dang_co:
                self.tam.append(t)
                return t

    def chuan_bi_nguon(self, cot: str) -> str:
        if cot in self.nguon:
            return self.nguon[cot]
        ten, la_so = self.ten_spss.get(cot, (cot, cot not in self.ngay))  # xuat-sav giữ ngày ISO dạng CHUỖI
        t = self._tam()
        if cot in self.ngay:
            doc = f"VALUE({ten})" if la_so else f"NUMBER({ten}, SDATE10)"
            self.dong.append(f"COMPUTE {t} = ({doc} - DATE.DMY(1,1,1970)) / 86400.")
        elif la_so:
            self.dong.append(f"COMPUTE {t} = VALUE({ten}).")
            self.dong.append(f"IF ({t} <= {MA_CHU_BAT_DAU}) {t} = $SYSMIS.")
        else:
            # F40.0: KHÔNG dùng F40.10 — định dạng nhập F hiểu chữ số thập phân ngầm («5» ⇒ 0,0000000005)
            self.dong.append(f"COMPUTE {t} = NUMBER(LTRIM(RTRIM({ten})), F40.0).")
        self.nguon[cot] = t
        return t

    def bt(self, n: dict, ps: set[str]) -> str:
        t = n["t"]
        if t == "so":
            return so_spss(n["v"]) if n["v"] >= 0 else f"({so_spss(n['v'])})"
        if t == "cot":
            return n["ten"] if n["ten"] in ps else self.chuan_bi_nguon(n["ten"])
        if t == "op":
            op = n["op"]
            return f"({self.bt(n['a'], ps)} {op} {self.bt(n['b'], ps)})"
        if t == "am":
            return f"(-{self.bt(n['a'], ps)})"
        if t == "ss":
            op = {"==": "=", "!=": "<>"}.get(n["op"], n["op"])
            return f"({self.bt(n['a'], ps)} {op} {self.bt(n['b'], ps)})"
        if t == "khong":
            return f"(NOT ({self.bt(n['a'], ps)} <> 0))"
        if t in ("va", "hoac"):
            noi = " AND " if t == "va" else " OR "
            return "(" + noi.join(f"({self.bt(x, ps)} <> 0)" for x in n["ds"]) + ")"
        if t == "ham":
            return self.ham(n, ps)
        raise AssertionError(t)

    def _ds(self, ds: list[str], ps: set[str]) -> list[str]:
        return [c if c in ps else self.chuan_bi_nguon(c) for c in ds]

    def ham(self, n: dict, ps: set[str]) -> str:
        ten, a, kw = n["ten"], n["a"], n["kw"]
        d = self.dong
        if ten == "thieu":
            return "$SYSMIS"
        if ten == "neu":
            dk, x, y = self.bt(a[0], ps), self.bt(a[1], ps), self.bt(a[2], ps)
            t = self._tam()
            d += [f"COMPUTE {t} = $SYSMIS.", f"DO IF ({dk} <> 0).", f"  COMPUTE {t} = {x}.", "ELSE.",
                  f"  COMPUTE {t} = {y}.", "END IF."]  # fmt: skip
            return t
        if ten == "bo_ma":
            x = self.bt(a[0], ps)
            t = self._tam()
            d += [f"COMPUTE {t} = {x}.", f"IF (ANY({t}, {', '.join(so_spss(v) for v in a[1])})) {t} = $SYSMIS."]
            return t
        if ten == "la_thieu":
            return f"SYSMIS({self.bt(a[0], ps)})"
        if ten == "can_bac_hai":  # âm ⇒ thiếu (không để SQRT của SPSS cảnh báo rồi trả SYSMIS ngầm)
            x = self.bt(a[0], ps)
            t = self._tam()
            d += [f"COMPUTE {t} = $SYSMIS.", f"IF ({x} >= 0) {t} = SQRT({x})."]
            return t
        if ten == "trong":
            return f"ANY({self.bt(a[0], ps)}, {', '.join(so_spss(v) for v in a[1])})"
        if ten == "nhom":
            x = self.bt(a[0], ps)
            cat, nhan = a[1], a[2]
            t = self._tam()
            d.append(f"COMPUTE {t} = $SYSMIS.")
            d.append(f"IF ({x} < {so_spss(cat[0])}) {t} = {so_spss(nhan[0])}.")
            for i in range(1, len(cat)):
                d.append(f"IF ({x} >= {so_spss(cat[i - 1])} AND {x} < {so_spss(cat[i])}) {t} = {so_spss(nhan[i])}.")
            d.append(f"IF ({x} >= {so_spss(cat[-1])}) {t} = {so_spss(nhan[-1])}.")
            return t
        if ten == "tb_hop_le":
            ds = self._ds(a[0], ps)
            na, nv, tong, t = self._tam(), self._tam(), self._tam(), self._tam()
            kad = list(kw.get("khong_ap_dung") or [])
            hl = kw.get("hop_le")
            d += [f"COMPUTE {na} = 0.", f"COMPUTE {nv} = 0.", f"COMPUTE {tong} = 0."]
            for c in ds:
                ap = f"(SYSMIS({c}) OR NOT ANY({c}, {', '.join(so_spss(v) for v in kad)}))" if kad else ""
                hop = f"NOT SYSMIS({c})"
                if kad:
                    hop += f" AND NOT ANY({c}, {', '.join(so_spss(v) for v in kad)})"
                if hl:
                    hop += f" AND {c} >= {so_spss(hl[0])} AND {c} <= {so_spss(hl[1])}"
                d.append(f"IF ({ap}) {na} = {na} + 1." if ap else f"COMPUTE {na} = {na} + 1.")
                d.append(f"DO IF ({hop}).")
                d.append(f"  COMPUTE {nv} = {nv} + 1.")
                d.append(f"  COMPUTE {tong} = {tong} + {c}.")
                d.append("END IF.")
            ty = so_spss(float(kw["ty_le_toi_thieu"]))
            d.append(f"COMPUTE {t} = $SYSMIS.")
            d.append(f"IF ({na} > 0 AND {nv} > 0 AND {nv} - {ty} * {na} >= -0.000000001) {t} = {tong} / {nv}.")
            return t
        if ten in ("dem", "tat_ca"):
            ds = self._ds(a[0], ps)
            t = self._tam()
            d.append(f"COMPUTE {t} = 0.")
            for c in ds:
                dk = f"ANY({c}, {', '.join(so_spss(v) for v in a[1])})"
                if kw.get("ke_ca_trong"):
                    dk = f"SYSMIS({c}) OR {dk}"
                d.append(f"IF ({dk}) {t} = {t} + 1.")
            return t if ten == "dem" else f"({t} = {len(ds)})"
        if ten == "dem_co_gt":
            ds = self._ds(a[0], ps)
            t = self._tam()
            d.append(f"COMPUTE {t} = 0.")
            d += [f"IF (NOT SYSMIS({c})) {t} = {t} + 1." for c in ds]
            return t
        if ten == "co_it_nhat":
            ds = self._ds(a[0], ps)
            op = {"==": "=", "!=": "<>"}.get(a[1], a[1])
            t = self._tam()
            d.append(f"COMPUTE {t} = 0.")
            d += [f"IF ({c} {op} {so_spss(a[2])}) {t} = 1." for c in ds]
            return t
        if ten == "gt_moi_nhat":
            g, ng = self._ds(a[0], ps), self._ds(a[1], ps)
            t, tot = self._tam(), self._tam()
            d += [f"COMPUTE {t} = $SYSMIS.", f"COMPUTE {tot} = $SYSMIS."]
            ss = TRUNG_NGAY.get(kw.get("trung_ngay") or "")
            for gi, di in zip(g, ng):
                thay = f"{di} >= {tot}" if ss is None else f"{di} > {tot} OR ({di} = {tot} AND {gi} {ss} {t})"
                d += [f"DO IF (NOT SYSMIS({gi}) AND NOT SYSMIS({di})).",
                      f"  DO IF (SYSMIS({tot}) OR {thay}).",
                      f"    COMPUTE {tot} = {di}.", f"    COMPUTE {t} = {gi}.", "  END IF.", "END IF."]  # fmt: skip
            return t
        if ten == "co_hai_lan":
            g, ng = self._ds(a[0], ps), self._ds(a[1], ps)
            op = {"==": "=", "!=": "<>"}.get(a[2], a[2])
            nguong, cach = so_spss(a[3]), so_spss(float(kw["cach_ngay"]))
            t = self._tam()
            d.append(f"COMPUTE {t} = 0.")
            for i in range(len(g)):
                for j in range(i + 1, len(g)):
                    d.append(
                        f"IF ({g[i]} {op} {nguong} AND {g[j]} {op} {nguong} AND ABS({ng[i]} - {ng[j]}) >= {cach}) "
                        f"{t} = 1."
                    )
            return t
        if ten == "ckd_epi_2021":
            scr, tuoi, nu = (self.bt(x, ps) for x in a)
            nu1, q, t = self._tam(), self._tam(), self._tam()
            d += [f"COMPUTE {nu1} = $SYSMIS.", f"IF (NOT SYSMIS({nu})) {nu1} = ({nu} <> 0).",
                  f"COMPUTE {q} = {scr} / (0.9 - 0.2 * {nu1}).", f"COMPUTE {t} = $SYSMIS.",
                  f"IF (NOT SYSMIS({q}) AND NOT SYSMIS({tuoi})) {t} = 142 * MIN.2({q}, 1) ** (-0.302 + 0.061 * {nu1})"
                  f" * MAX.2({q}, 1) ** (-1.2) * 0.9938 ** {tuoi} * (1 + 0.012 * {nu1})."]  # fmt: skip
            return t
        raise AssertionError(ten)


def _chu_thich_spss(cong_thuc: str) -> str:
    """Công thức trong dòng chú thích SPSS: bỏ nháy (nháy lẻ làm hỏng phân tích cú pháp), tối đa 180 ký tự."""
    return re.sub(r"[\"']", "", chuan_cong_thuc(cong_thuc))[:180]


def cu_phap_spss(
    kq: KetQuaKiem,
    ten_can: list[str] | None,
    *,
    ten_spss: dict[str, tuple[str, bool]] | None = None,
    ngay: set[str] | None = None,
    dang_co: set[str] | None = None,
    nhan: bool = True,
) -> tuple[str, list[str]]:
    """Khối lệnh SPSS tính biến phái sinh (ten_can + phụ thuộc). Trả (cú pháp, danh sách biến tạo ra)."""
    theo_ten = {b.ten: b for b in kq.bien}
    ds = bao_dong(kq, ten_can) if ten_can is not None else list(kq.thu_tu)
    s = SinhSpss(ten_spss or {}, ngay or set(), (dang_co or set()) | set(ds))
    da: set[str] = set()
    for t in ds:
        b = theo_ten[t]
        s.dong.append(f"* {t} = {_chu_thich_spss(b.cong_thuc)}.")
        bt = s.bt(b.cay, da)
        s.dong.append(f"COMPUTE {t} = {bt}.")
        da.add(t)
    dong = [f"* Biến phái sinh — sinh từ {TEP_DAC_TA} bởi tools/bien_phai_sinh.py {PHIEN_BAN}. {CAN_KIEM}"]
    dong += s.dong
    dong.append("EXECUTE.")
    if s.tam:
        dong.append("DELETE VARIABLES " + " ".join(s.tam) + ".")
    if nhan:
        for t in ds:
            b = theo_ten[t]
            if b.nhan:
                dong.append(f"VARIABLE LABELS {t} '{b.nhan[:250].replace(chr(39), chr(39) * 2)}'.")
            if b.nhan_gia_tri:
                cap = " ".join(f"{k} '{v.replace(chr(39), chr(39) * 2)}'" for k, v in b.nhan_gia_tri.items())
                dong.append(f"VALUE LABELS {t} {cap}.")
    return "\n".join(dong) + "\n", ds


# ─────────────────────────────── sinh mã R ───────────────────────────────

R_HAM = r"""
.bps_so <- function(x) suppressWarnings(as.numeric(trimws(as.character(x))))
.bps_ngay <- function(x) { x <- trimws(as.character(x)); ok <- !is.na(x) & grepl("^[0-9]{4}-[0-9]{2}-[0-9]{2}$", x)
  r <- rep(NA_real_, length(x)); r[ok] <- as.numeric(as.Date(x[ok], format = "%Y-%m-%d")); r }
.bps_sach <- function(x) { x <- as.numeric(x); x[!is.finite(x)] <- NA_real_; x }
.bps_dung <- function(x) ifelse(is.na(x), NA, x != 0)
.bps_chia <- function(a, b) { r <- a / b; z <- rep_len(b, length(r)); r[!is.na(z) & z == 0] <- NA_real_
  .bps_sach(r) }  # KHÔNG dùng ifelse: kết quả dài bằng điều kiện ⇒ mẫu số hằng làm cả cột thành một giá trị
.bps_ss <- function(a, b, op) { r <- switch(op, "==" = a == b, "!=" = a != b, "<" = a < b, "<=" = a <= b,
  ">" = a > b, ">=" = a >= b); as.numeric(r) }
.bps_neu <- function(dk, a, b) { d <- .bps_dung(dk); r <- ifelse(d, a, b); as.numeric(r) }
.bps_nhom <- function(x, cat, nhan) { r <- rep(NA_real_, length(x)); ok <- !is.na(x)
  r[ok] <- nhan[findInterval(x[ok], cat) + 1]; r }
.bps_tb <- function(ds, lo, hi, kad, ty) { m <- do.call(cbind, ds)
  ap <- if (length(kad)) !(m %in% kad) else rep(TRUE, length(m)); dim(ap) <- dim(m)
  hop <- !is.na(m) & ap; if (!is.null(lo)) hop <- hop & !is.na(m) & m >= lo & m <= hi; hop[is.na(hop)] <- FALSE
  na <- rowSums(ap); nv <- rowSums(hop); tong <- rowSums(ifelse(hop, m, 0))
  r <- ifelse(na > 0 & nv > 0 & (nv - ty * na) >= -1e-9, tong / nv, NA_real_); as.numeric(r) }
.bps_dem <- function(ds, ma, trong) Reduce(`+`, lapply(ds, function(v) as.numeric((!is.na(v) & v %in% ma) |
  (trong & is.na(v)))))
.bps_co_gt <- function(ds) Reduce(`+`, lapply(ds, function(v) as.numeric(!is.na(v))))
.bps_it_nhat <- function(ds, op, ng) { r <- rep(0, length(ds[[1]])); for (v in ds) { o <- .bps_ss(v, ng, op)
  r[!is.na(o) & o == 1] <- 1 }; r }
.bps_moi_nhat <- function(g, d, tn = "") { r <- rep(NA_real_, length(g[[1]])); tot <- rep(NA_real_, length(g[[1]]))
  for (i in seq_along(g)) { hon <- switch(tn, nho_nhat = g[[i]] < r, lon_nhat = g[[i]] > r, rep(TRUE, length(r)))
    chon <- !is.na(g[[i]]) & !is.na(d[[i]]) & (is.na(tot) | d[[i]] > tot | (d[[i]] == tot & hon))
    r[chon] <- g[[i]][chon]; tot[chon] <- d[[i]][chon] }; r }
.bps_hai_lan <- function(g, d, op, ng, cach) { r <- rep(0, length(g[[1]])); k <- length(g)
  if (k >= 2) for (i in 1:(k - 1)) for (j in (i + 1):k) { oi <- .bps_ss(g[[i]], ng, op); oj <- .bps_ss(g[[j]], ng, op)
    ok <- !is.na(oi) & oi == 1 & !is.na(oj) & oj == 1 & !is.na(d[[i]]) & !is.na(d[[j]]) & abs(d[[i]] - d[[j]]) >= cach
    r[ok] <- 1 }; r }
.bps_ckd <- function(scr, tuoi, nu) { nu1 <- ifelse(is.na(nu), NA_real_, as.numeric(nu != 0))
  q <- scr / (0.9 - 0.2 * nu1)
  .bps_sach(142 * pmin(q, 1)^(-0.302 + 0.061 * nu1) * pmax(q, 1)^(-1.2) * 0.9938^tuoi * (1 + 0.012 * nu1)) }
"""


def _so_r(v: float) -> str:
    return repr(float(v)) if not float(v).is_integer() else f"{int(v)}"


def _vec_r(vs) -> str:
    return "c(" + ", ".join(_so_r(v) for v in vs) + ")"


class SinhR:
    def __init__(self, ngay: set[str], bien_d: str = "d"):
        self.ngay = ngay
        self.d = bien_d
        self.nguon: dict[str, str] = {}
        self.chuan_bi: list[str] = []

    def cot(self, c: str, ps: set[str]) -> str:
        if c in ps:
            return f"{self.d}[[{json.dumps(c)}]]"
        if c not in self.nguon:
            ham = ".bps_ngay" if c in self.ngay else ".bps_so"
            self.nguon[c] = f".n[[{json.dumps(c)}]]"
            self.chuan_bi.append(f".n[[{json.dumps(c)}]] <- {ham}({self.d}[[{json.dumps(c)}]])")
        return self.nguon[c]

    def ds(self, ds: list[str], ps: set[str]) -> str:
        return "list(" + ", ".join(self.cot(c, ps) for c in ds) + ")"

    def bt(self, n: dict, ps: set[str]) -> str:
        t = n["t"]
        if t == "so":
            return _so_r(n["v"])
        if t == "cot":
            return self.cot(n["ten"], ps)
        if t == "op":
            a, b = self.bt(n["a"], ps), self.bt(n["b"], ps)
            if n["op"] == "/":
                return f".bps_chia({a}, {b})"
            return f".bps_sach(({a}) {'^' if n['op'] == '**' else n['op']} ({b}))"
        if t == "am":
            return f"(-({self.bt(n['a'], ps)}))"
        if t == "ss":
            return f".bps_ss({self.bt(n['a'], ps)}, {self.bt(n['b'], ps)}, {json.dumps(n['op'])})"
        if t == "khong":
            return f"as.numeric(!.bps_dung({self.bt(n['a'], ps)}))"
        if t in ("va", "hoac"):
            noi = " & " if t == "va" else " | "
            return "as.numeric(" + noi.join(f".bps_dung({self.bt(x, ps)})" for x in n["ds"]) + ")"
        if t == "ham":
            ten, a, kw = n["ten"], n["a"], n["kw"]
            if ten == "thieu":
                return "NA_real_"
            if ten == "neu":
                return f".bps_neu({self.bt(a[0], ps)}, {self.bt(a[1], ps)}, {self.bt(a[2], ps)})"
            if ten == "bo_ma":
                x = self.bt(a[0], ps)
                return f"(function(x) {{ x[!is.na(x) & x %in% {_vec_r(a[1])}] <- NA_real_; x }})({x})"
            if ten == "la_thieu":
                return f"as.numeric(is.na({self.bt(a[0], ps)}))"
            if ten == "can_bac_hai":
                return f"(function(x) {{ x[!is.na(x) & x < 0] <- NA_real_; sqrt(x) }})({self.bt(a[0], ps)})"
            if ten == "trong":
                x = self.bt(a[0], ps)
                return f"(function(x) ifelse(is.na(x), NA_real_, as.numeric(x %in% {_vec_r(a[1])})))({x})"
            if ten == "nhom":
                return f".bps_nhom({self.bt(a[0], ps)}, {_vec_r(a[1])}, {_vec_r(a[2])})"
            if ten == "tb_hop_le":
                hl = kw.get("hop_le")
                lo, hi = (_so_r(hl[0]), _so_r(hl[1])) if hl else ("NULL", "NULL")
                kad = _vec_r(kw.get("khong_ap_dung") or []) if kw.get("khong_ap_dung") else "numeric(0)"
                return f".bps_tb({self.ds(a[0], ps)}, {lo}, {hi}, {kad}, {_so_r(float(kw['ty_le_toi_thieu']))})"
            if ten in ("dem", "tat_ca"):
                tr = "TRUE" if kw.get("ke_ca_trong") else "FALSE"
                e = f".bps_dem({self.ds(a[0], ps)}, {_vec_r(a[1])}, {tr})"
                return e if ten == "dem" else f"as.numeric({e} == {len(a[0])})"
            if ten == "dem_co_gt":
                return f".bps_co_gt({self.ds(a[0], ps)})"
            if ten == "co_it_nhat":
                return f".bps_it_nhat({self.ds(a[0], ps)}, {json.dumps(a[1])}, {_so_r(a[2])})"
            if ten == "gt_moi_nhat":
                tn = f", {json.dumps(kw['trung_ngay'])}" if kw.get("trung_ngay") else ""
                return f".bps_moi_nhat({self.ds(a[0], ps)}, {self.ds(a[1], ps)}{tn})"
            if ten == "co_hai_lan":
                return (f".bps_hai_lan({self.ds(a[0], ps)}, {self.ds(a[1], ps)}, {json.dumps(a[2])}, {_so_r(a[3])}, "
                        f"{_so_r(float(kw['cach_ngay']))})")  # fmt: skip
            if ten == "ckd_epi_2021":
                return f".bps_ckd({self.bt(a[0], ps)}, {self.bt(a[1], ps)}, {self.bt(a[2], ps)})"
        raise AssertionError(n)


def ma_r(
    kq: KetQuaKiem, ten_can: list[str] | None, *, ngay: set[str] | None = None, bien_d: str = "d"
) -> tuple[str, list[str]]:
    """Mã R (base R) tính biến phái sinh vào data.frame `d` (cột đọc dạng chữ). Trả (mã, danh sách biến)."""
    theo_ten = {b.ten: b for b in kq.bien}
    ds = bao_dong(kq, ten_can) if ten_can is not None else list(kq.thu_tu)
    s = SinhR(ngay or set(), bien_d)
    than: list[str] = []
    da: set[str] = set()
    for t in ds:
        bt = s.bt(theo_ten[t].cay, da)
        than.append(f"# {t} = {chuan_cong_thuc(theo_ten[t].cong_thuc)[:180]}")
        than.append(f"{bien_d}[[{json.dumps(t)}]] <- as.numeric({bt})")
        da.add(t)
    dong = [f"# Biến phái sinh — sinh từ {TEP_DAC_TA} bởi tools/bien_phai_sinh.py {PHIEN_BAN}. {CAN_KIEM}"]
    dong += [R_HAM.strip(), ".n <- list()", *s.chuan_bi, *than]
    return "\n".join(dong) + "\n", ds


# ─────────────────────────────── dùng trong phân tích chính ───────────────────────────────


def la_de_tai_gia_lap(study_dir: Path) -> bool:
    try:
        m = json.loads((study_dir / "study_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(m, dict) and m.get("study_kind") == "synthetic_test"


def doan_cot_ngay(df) -> set[str]:
    """Không có từ điển: cột mà MỌI ô có giá trị đều dạng YYYY-MM-DD (và có ít nhất một ô) là cột ngày."""
    ra: set[str] = set()
    for c in df.columns:
        v = df[c].dropna().astype(str).str.strip()
        v = v[v != ""]
        if len(v) and v.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
            ra.add(c)
    return ra


# ─────────────────────────────── gán đa trị theo nhánh (22/11/2026) ───────────────────────────────
_REF_NHANH_RE = re.compile(r"\[([A-Za-z0-9_]+)(?:\(([A-Za-z0-9_-]+)\))?\]")


def cot_cua_nhanh(bt: str) -> list[str]:
    """Cột dữ liệu mà một Branching Logic REDCap tham chiếu («[x(2)]» ⇒ «x___2»)."""
    return list(dict.fromkeys(f"{a}___{b}" if b else a for a, b in _REF_NHANH_RE.findall(bt or "")))


@dataclass
class KeHoachGanThuDong:
    """Gán đa trị THỤ ĐỘNG cho biến phái sinh có cột nguồn chỉ áp cho NHÓM CON (Branching Logic REDCap).

    Vì sao (22/11/2026, đo ở đề tài BTM): `hba1c_3muc` = neu(co_hba1c == 0, 3, neu(hba1c_gt < 7, 1, 2)) thiếu khi
    co_hba1c = 1 mà hba1c_gt trống; gán trực tiếp biến phái sinh (pmm rút mã từ MỌI người) có thể gán mức 3 «không làm
    HbA1c» cho người ĐÃ làm. Đúng là: gán cột NGUỒN; cột nguồn có nhánh («[co_hba1c] = '1'») chỉ giữ giá trị gán trong
    đúng nhóm con thoả nhánh; rồi TÍNH LẠI biến phái sinh từ công thức đã duyệt. Nhánh lấy từ chính từ điển REDCap của
    đề tài (cột «Branching Logic»), không viết cứng tên biến."""

    nguon_cua: dict[str, list[str]]  # biến phái sinh được hỏi → cột dữ liệu nguồn (qua mọi tầng phụ thuộc)
    nhanh: dict[str, str]  # cột nguồn → Branching Logic
    kq: KetQuaKiem
    dm: DanhMuc

    def tinh_lai(self, df, ten: list[str]):
        """Tính lại các biến phái sinh `ten` (kèm phụ thuộc) trên `df` ⇒ DataFrame cột mới."""
        return tinh_df(df, self.kq, self.dm, ten)


def ke_hoach_gan_thu_dong(study_dir: Path, study: str, ten: list[str], cot_du_lieu) -> KeHoachGanThuDong | None:
    """Kế hoạch gán thụ động cho những biến trong `ten` là biến phái sinh có ít nhất một cột nguồn mang Branching
    Logic. None khi đề tài không có đặc tả biến phái sinh hoặc không biến nào như vậy. Không đọc được từ điển ⇒
    `KhongDoDuoc` (người gọi báo lý do, không đoán nhánh)."""
    if not (study_dir / TEP_DAC_TA).exists():
        return None
    bien = doc_dac_ta(study_dir)
    theo_ten = {b.ten: b for b in bien}
    ps = [t for t in dict.fromkeys(ten) if t in theo_ten]
    if not ps:
        return None
    dm = doc_danh_muc_tu_dien(study_dir, study)
    # cột dữ liệu lúc gọi đã gồm biến phái sinh vừa tính — không coi chúng là cột nhập (kiem_dac_ta sẽ báo trùng tên)
    dm.cot |= {c for c in cot_du_lieu if c not in theo_ten}
    kq = kiem_dac_ta(bien, dm)
    nguon_cua = {t: list(dict.fromkeys(c for x in bao_dong(kq, [t]) for c in theo_ten[x].nguon)) for t in ps}
    nhanh = {c: dm.nhanh[c] for ds in nguon_cua.values() for c in ds if dm.nhanh.get(c)}
    nguon_cua = {t: ds for t, ds in nguon_cua.items() if any(c in nhanh for c in ds)}
    if not nguon_cua:
        return None
    return KeHoachGanThuDong(nguon_cua=nguon_cua, nhanh=nhanh, kq=kq, dm=dm)


def ap_dung_cho_phan_tich(df, study_dir: Path, study: str, ten_can: list[str]):
    """Gọi từ run_stats_analysis.py SAU khi đã xác thực dữ liệu khoá. Biến cần mà dữ liệu không có nhưng có trong
    `_bien-phai-sinh.csv` ⇒ tính (kèm phụ thuộc) và thêm cột. Trả (df, thông tin cho G6_analysis_summary) — thông tin
    None khi không có biến phái sinh nào được dùng. Biến dùng tới chưa duyệt/duyệt hết hiệu lực ⇒ TuChoi (giả lập: cảnh
    báo)."""
    can = [t for t in dict.fromkeys(x for x in ten_can if x) if t not in df.columns]
    if not can or not (study_dir / TEP_DAC_TA).exists():
        return df, None
    bien = doc_dac_ta(study_dir)
    theo_ten = {b.ten: b for b in bien}
    can = [t for t in can if t in theo_ten]
    if not can:
        return df, None
    try:
        dm = doc_danh_muc_tu_dien(study_dir, study)
        dm.cot |= set(df.columns)
    except KhongDoDuoc:
        dm = DanhMuc(cot=set(df.columns), ngay=doan_cot_ngay(df), nguon="cột dữ liệu (không có từ điển — ngày ĐOÁN)")
    kq = kiem_dac_ta(bien, dm)
    ds = bao_dong(kq, can)
    gia_lap = la_de_tai_gia_lap(study_dir)
    chua = [t for t in ds if kq.trang_thai.get(t) != "DA_DUYET"]
    if [t for t in ds if kq.trang_thai.get(t) in ("LOI", "CHUA_CO_CONG_THUC", "NGOAI_TANG")]:
        tinh_df(df, kq, dm, can)  # ném TuChoi kèm lý do cụ thể
    canh_bao: list[str] = []
    # 15/11/2026 (bác sĩ: biến phải đồng bộ đề cương): biến phái sinh dùng tới phải có trong đề cương/bộ biến đã duyệt.
    try:
        import doi_chieu_bien_de_cuong as DCB  # noqa: PLC0415 — nạp trễ (DCB nạp lại module này)

        ngoai, khong_do = DCB.bien_phai_sinh_ngoai_de_cuong(study_dir, study, {theo_ten[t].goc for t in ds})
    except Exception as e:  # noqa: BLE001
        ngoai, khong_do = [], f"đối chiếu lỗi: {type(e).__name__}: {e}"[:200]
        if not gia_lap:
            raise TuChoi(
                "không đối chiếu được biến phái sinh với đề cương (" + khong_do + ") — không phân tích khi "
                "chưa biết biến có đúng đề cương không"
            ) from e
    if ngoai:
        ly_do_dc = ", ".join(ngoai)
        if not gia_lap:
            raise TuChoi(
                "biến phái sinh dùng trong phân tích NGOÀI đề cương/bộ biến đã duyệt (" + ly_do_dc + ") — bổ "
                "sung vào đề cương/bộ biến (chủ nhiệm duyệt) rồi mới phân tích; chi tiết: `python "
                "tools/doi_chieu_bien_de_cuong.py --study " + study + "`"
            )
        canh_bao.append("ĐỀ TÀI GIẢ LẬP — biến phái sinh ngoài đề cương: " + ly_do_dc)
    if chua:
        ly_do = "; ".join(f"{t}: {kq.trang_thai[t]}" for t in chua)
        if not gia_lap:
            raise TuChoi(
                "biến phái sinh dùng trong phân tích chưa được THỐNG KÊ VIÊN/PI duyệt công thức (" + ly_do + ") — "
                "chạy `python tools/bien_phai_sinh.py kiem --study " + study + "`, người duyệt ghi cột nguoi_duyet "
                "kèm dấu công thức"
            )
        canh_bao.append("ĐỀ TÀI GIẢ LẬP — dùng công thức CHƯA DUYỆT: " + ly_do)
    if khong_do and not ngoai:
        canh_bao.append("chưa đối chiếu được biến phái sinh với đề cương: " + khong_do)
    moi = tinh_df(df, kq, dm, can)
    df2 = df.copy()
    for c in moi.columns:
        df2[c] = moi[c]
    p = study_dir / TEP_DAC_TA
    info = {
        "tep": TEP_DAC_TA,
        "sha256_tep": hashlib.sha256(p.read_bytes()).hexdigest(),
        "phien_ban_bo_may": PHIEN_BAN,
        "danh_muc": dm.nguon,
        "bien": {
            t: {
                "cong_thuc": chuan_cong_thuc(theo_ten[t].cong_thuc),
                "dau": theo_ten[t].dau,
                "duyet": kq.trang_thai[t],
                "nguoi_duyet": theo_ten[t].nguoi_duyet,
                "so_co_gia_tri": int(moi[t].notna().sum()),
            }
            for t in ds
        },
        "cot_ngay": sorted({c for t in ds for c in theo_ten[t].nguon if c in dm.ngay}),
        "canh_bao": canh_bao,
    }
    return df2, info


def khoi_cho_cau_noi(
    study_dir: Path,
    tom: dict,
    dang: str,
    csv_khoa: Path,
    *,
    ten_spss: dict[str, tuple[str, bool]] | None = None,
    dang_co: set[str] | None = None,
    bien_d: str = "D",
) -> tuple[str, list[str], dict[str, list[str] | None]]:
    """Cầu nối SPSS/R: khối mã tính lại ĐỘC LẬP đúng các biến phái sinh lượt Python đã dùng (khoá `bien_phai_sinh` của
    G6_analysis_summary.json), trên CÙNG danh sách cột ngày. Trả (mã, danh sách biến, mức giá trị từng biến — để cầu nối
    nhận diện nhị phân/liên tục như với biến trong .sav). Lượt Python không dùng biến phái sinh ⇒ ("", [], {}).
    Công thức hiện tại khác DẤU đã dùng ở lượt Python ⇒ TuChoi (chạy lại phân tích chính trước)."""
    info = (tom or {}).get("bien_phai_sinh") or {}
    da_dung = info.get("bien") or {}
    ds = list(da_dung)
    if not ds:
        return "", [], {}
    bien = doc_dac_ta(study_dir)
    theo_ten = {b.ten: b for b in bien}
    lech = [t for t in ds if t not in theo_ten or theo_ten[t].dau != (da_dung[t] or {}).get("dau")]
    if lech:
        raise TuChoi(
            "công thức biến phái sinh đã ĐỔI sau lượt phân tích Python (" + ", ".join(lech) + ") — chạy lại "
            "run_stats_analysis.py rồi mới kiểm chéo"
        )
    df = _doc_csv_chu(csv_khoa)
    # 28/12/2026: thiếu khai báo nhóm lặp thì luật «mất kết quả» coi `uacr_1…uacr_60` là họ ô cố định rồi từ chối mọi
    # biến đọc cả nhóm; lượt Python đọc từ điển nên không vướng
    dm = DanhMuc(cot=set(df.columns), ngay=set(info.get("cot_ngay") or []), nguon="cột dữ liệu khoá + cột ngày đã dùng",
                 nhom_lap=doc_nhom_lap(study_dir))
    kq = kiem_dac_ta(bien, dm)
    moi = tinh_df(df, kq, dm, ds)  # ném TuChoi nếu công thức không còn tính được
    if dang == "spss":
        ma, _ = cu_phap_spss(kq, ds, ten_spss=ten_spss, ngay=dm.ngay, dang_co=dang_co)
    elif dang == "r":
        ma, _ = ma_r(kq, ds, ngay=dm.ngay, bien_d=bien_d)
    else:
        raise ValueError(dang)
    muc: dict[str, list[str] | None] = {}
    for t in ds:
        v = sorted(set(moi[t].dropna().tolist()))
        muc[t] = [format(x, "g") for x in v] if len(v) <= 20 else None
    return ma, ds, muc


def ma_r_tinh_lai(study_dir: Path, csv_khoa: Path, ten: list[str], cot_ngay: list[str] | None = None,
                  bien_d: str = "di") -> str:
    """(22/11/2026) Mã R tính lại các biến phái sinh `ten` (kèm phụ thuộc) vào data.frame `bien_d` — cho khối gán đa
    trị theo nhánh của cầu nối R: mỗi bộ gán tính lại biến phái sinh từ cột nguồn đã gán, cùng công thức đã duyệt."""
    bien = doc_dac_ta(study_dir)
    df = _doc_csv_chu(csv_khoa)
    dm = DanhMuc(cot=set(df.columns), ngay=set(cot_ngay or []), nguon="cột dữ liệu khoá + cột ngày đã dùng",
                 nhom_lap=doc_nhom_lap(study_dir))
    kq = kiem_dac_ta(bien, dm)
    hong = [t for t in bao_dong(kq, ten) if kq.trang_thai.get(t) in ("LOI", "CHUA_CO_CONG_THUC", "NGOAI_TANG")]
    if hong:
        raise TuChoi("không sinh được mã R tính lại: " + ", ".join(f"{t} ({kq.trang_thai[t]})" for t in hong))
    ma, _ = ma_r(kq, ten, ngay=dm.ngay, bien_d=bien_d)
    return ma


# ─────────────────────────────── lọc quần thể phân tích (F3) ───────────────────────────────

TEN_LOC = "ebm_loc"


def loc_python(df, study_dir: Path, study: str, bieu_thuc: str):
    """F3 (14/11/2026): quần thể phân tích theo SAP (vd «PhieuHopLe == 1», «vao_truoc_0107 == 1») — biểu thức viết
    bằng CHÍNH ngôn ngữ công thức, giữ ca có giá trị = 1 (thiếu ⇒ loại, như SELECT IF của SPSS). Gọi SAU khi đã tính
    biến phái sinh mà biểu thức dùng. Trả (mặt nạ, danh sách cột ngày đã dùng — cầu nối dùng đúng danh sách này)."""
    cay = phan_tich(bieu_thuc)
    cot = cot_cua_cay(cay)
    vang = [c for c in cot if c not in df.columns]
    if vang:
        raise TuChoi("biểu thức lọc dùng cột không có trong dữ liệu (kể cả biến phái sinh): " + ", ".join(vang))
    try:
        ngay = doc_danh_muc_tu_dien(study_dir, study).ngay
    except KhongDoDuoc:
        ngay = doan_cot_ngay(df)
    v = tinh_cay(cay, {c: cot_so(df, c, c in ngay) for c in cot}, df.index)
    return (v == 1), sorted(c for c in cot if c in ngay)


def khoi_loc_cau_noi(
    tom: dict, dang: str, *, ten_spss: dict[str, tuple[str, bool]] | None = None, dang_co: set[str] | None = None,
    bien_d: str = "D",
) -> str:
    """Khối lọc quần thể cho cầu nối (chèn SAU khối biến phái sinh, TRƯỚC biến giả): cùng biểu thức + cùng cột ngày
    với lượt Python (khoá dac_ta_phan_tich.loc / loc_cot_ngay). Không lọc ⇒ chuỗi rỗng."""
    dt = (tom or {}).get("dac_ta_phan_tich") or {}
    bt = dt.get("loc")
    if not bt:
        return ""
    cay = phan_tich(bt)
    ngay = set(dt.get("loc_cot_ngay") or [])
    ps = set(((tom or {}).get("bien_phai_sinh") or {}).get("bien") or {})  # biến phái sinh đã tính ở khối trước
    if dang == "spss":
        s = SinhSpss(ten_spss or {}, ngay, (dang_co or set()) | {TEN_LOC})
        e = s.bt(cay, ps)
        dong = [f"* Lọc quần thể phân tích (SAP): {_chu_thich_spss(bt)}.", *s.dong, f"COMPUTE {TEN_LOC} = {e}.",
                f"SELECT IF ({TEN_LOC} = 1).", "EXECUTE."]  # fmt: skip
        dong.append("DELETE VARIABLES " + " ".join([*s.tam, TEN_LOC]) + ".")
        return "\n".join(dong) + "\n"
    if dang == "r":
        s = SinhR(ngay, bien_d)
        e = s.bt(cay, ps)
        return "\n".join([f"# ── Lọc quần thể phân tích (SAP): {chuan_cong_thuc(bt)} ──", R_HAM.strip(), ".n <- list()",
                          *s.chuan_bi, f".loc <- as.numeric({e})",
                          f"{bien_d} <- {bien_d}[!is.na(.loc) & .loc == 1, , drop = FALSE]"]) + "\n"  # fmt: skip
    raise ValueError(dang)


# ─────────────────────────────── dòng lệnh ───────────────────────────────


# ─────────────────────────────── soạn nháp từ trường calc REDCap ───────────────────────────────
# 15/11/2026 (bác sĩ: «hoàn thiện hệ thống nghiên cứu, không chỉ riêng 2 đề tài»): V6 của doi_chieu_bien_de_cuong chỉ
# PHÁT HIỆN trường calc thiếu công thức (nhập Excel/SPSS không tính calc ⇒ cột trống) — đề tài nào cũng phải viết tay
# (BTM: bmi, du_tieu_chuan). Lệnh `soan-tu-calc` dịch biểu thức REDCap sang ngôn ngữ công thức của tệp này và GHI NHÁP:
#   • KHÔNG ghi `nguoi_duyet` (thống kê viên/PI duyệt bằng `duyet`; chưa duyệt ⇒ phân tích dừng như mọi biến khác);
#   • trường KHÔNG dịch được ⇒ KHÔNG ghi dòng nào (một dòng cùng tên mà công thức trống sẽ làm V6 xanh giả);
#   • giữ ngữ nghĩa REDCap ở so sánh `=`/`<>` với hằng: ô trống ⇒ «khác» (REDCap so chuỗi rỗng), không phải «thiếu»;
#   • `round(x, n)` của REDCap là làm tròn HIỂN THỊ ⇒ bỏ, ghi chú để người duyệt quyết.

_CHU_THICH_ROUND = ("bỏ round(…) của REDCap (làm tròn hiển thị) — phân tích dùng giá trị chưa làm tròn; thống kê "
                    "viên giữ hay bỏ khi duyệt")
_CHU_THICH_TRONG = ("so sánh =/<> giữ ngữ nghĩa REDCap: ô trống ⇒ «khác» (neu(la_thieu(x), …)), không phải thiếu")


class _DichCalc(ast.NodeTransformer):
    """Biến cây biểu thức REDCap (đã thay cú pháp) thành cây của ngôn ngữ công thức."""

    def __init__(self) -> None:
        self.ghi: list[str] = []

    def _ghi(self, s: str) -> None:
        if s not in self.ghi:
            self.ghi.append(s)

    def visit_Constant(self, n: ast.Constant) -> ast.AST:
        if isinstance(n.value, str):
            s = n.value.strip()
            if re.fullmatch(r"-?\d+(\.\d+)?", s):
                return ast.copy_location(ast.Constant(float(s) if "." in s else int(s)), n)
            raise LoiCongThuc(f"so sánh với chuỗi «{n.value}» — ngôn ngữ công thức chỉ so số")
        return n

    def visit_Call(self, n: ast.Call) -> ast.AST:
        ten = n.func.id if isinstance(n.func, ast.Name) else None
        if ten == "round" and 1 <= len(n.args) <= 2 and not n.keywords:
            self._ghi(_CHU_THICH_ROUND)
            return self.visit(n.args[0])
        if ten == "sqrt" and len(n.args) == 1 and not n.keywords:  # 16/11/2026: FIB-4 = tuổi·AST/(tiểu cầu·√ALT)
            return ast.copy_location(ast.Call(func=ast.Name("can_bac_hai", ast.Load()), args=[self.visit(n.args[0])],
                                              keywords=[]), n)
        if ten != "neu":
            raise LoiCongThuc(f"hàm REDCap «{ten or '?'}» chưa có trong ngôn ngữ công thức")
        self.generic_visit(n)
        return n

    def visit_Compare(self, n: ast.Compare) -> ast.AST:
        self.generic_visit(n)
        if len(n.ops) == 1 and isinstance(n.ops[0], (ast.Eq, ast.NotEq)):
            ve = [n.left, n.comparators[0]]
            ten = [x for x in ve if isinstance(x, ast.Name)]
            hang = [x for x in ve if isinstance(x, ast.Constant)]
            if len(ten) == 1 and len(hang) == 1:
                self._ghi(_CHU_THICH_TRONG)
                khi_trong = ast.Constant(0 if isinstance(n.ops[0], ast.Eq) else 1)
                return ast.copy_location(ast.Call(
                    func=ast.Name("neu", ast.Load()),
                    args=[ast.Call(func=ast.Name("la_thieu", ast.Load()), args=[ast.Name(ten[0].id, ast.Load())],
                                   keywords=[]), khi_trong, n],
                    keywords=[]), n)
        return n


def dich_calc_redcap(bt: str) -> tuple[str | None, list[str]]:
    """Biểu thức calc REDCap ⇒ (công thức hoặc None, ghi chú/lý do). Công thức trả về đã qua `phan_tich` (hợp lệ)."""
    s = (bt or "").strip()
    if not s:
        return None, ["biểu thức calc trống trong từ điển"]
    if re.search(r"\]\s*\[", s):
        return None, ["tham chiếu kiểu [sự kiện][biến] (dự án dọc) — máy chưa dịch, viết tay"]
    s = re.sub(r"\[([A-Za-z][A-Za-z0-9_]*)\(([A-Za-z0-9_-]+)\)\]", r"\1___\2", s)  # checkbox [x(2)] ⇒ x___2
    s = re.sub(r"\[([A-Za-z][A-Za-z0-9_]*)\]", r"\1", s)
    if "[" in s or "]" in s:
        return None, ["còn tham chiếu [...] không dịch được (smart variable/sự kiện) — viết tay"]
    s = s.replace("<>", "!=")
    s = re.sub(r"(?<![<>!=])=(?!=)", "==", s)
    s = s.replace("^", "**")
    s = re.sub(r"\b(and|or|not)\b", lambda m: m.group(1).lower(), s, flags=re.I)
    s = re.sub(r"\bif\s*\(", "neu(", s, flags=re.I)
    try:
        cay = ast.parse(s, mode="eval")
    except SyntaxError as e:
        return None, [f"cú pháp không dịch được ({e.msg})"]
    dich = _DichCalc()
    try:
        moi = ast.fix_missing_locations(dich.visit(cay))
        ct = ast.unparse(moi.body)
        phan_tich(ct)
    except LoiCongThuc as e:
        return None, [str(e)]
    return ct, dich.ghi


#: Cột chuẩn khi `_bien-phai-sinh.csv` chưa có (đúng thứ tự của các tệp đề tài hiện có).
COT_DAC_TA_CHUAN = ["ten_bien", "nhan", "kieu", "dinh_nghia", "bien_nguon", "quy_tac_ma_thieu", "dung_o", "nguon",
                    "cong_thuc", "lap_k", "nhan_gia_tri", "nguoi_duyet"]


def soan_tu_calc(d: Path, study: str) -> list[dict]:
    """Mọi trường calc của từ điển ⇒ [{ten, bt, cong_thuc|None, ghi[], da_co}] theo thứ tự từ điển."""
    dm = doc_danh_muc_tu_dien(d, study)
    da_co = {b.goc.lower() for b in doc_dac_ta(d)} if (d / TEP_DAC_TA).exists() else set()
    ra = []
    for ten, bt in dm.calc_bt.items():
        ct, ghi = (None, []) if ten.lower() in da_co else dich_calc_redcap(bt)
        ra.append({"ten": ten, "nhan": dm.calc_nhan.get(ten, ""), "bt": bt, "cong_thuc": ct, "ghi": ghi,
                   "da_co": ten.lower() in da_co})
    return ra


def lenh_soan_tu_calc(args) -> int:
    d = _study_dir(args.study)
    kq = soan_tu_calc(d, args.study)
    if not kq:
        print("✓ Từ điển không có trường calc — không cần soạn.")
        return 0
    moi = [r for r in kq if not r["da_co"] and r["cong_thuc"]]
    khong_dich = [r for r in kq if not r["da_co"] and not r["cong_thuc"]]
    for r in kq:
        if r["da_co"]:
            print(f"  · {r['ten']}: đã có trong {TEP_DAC_TA} — giữ nguyên")
        elif r["cong_thuc"]:
            print(f"  ✓ {r['ten']}: {r['cong_thuc']}")
            for g in r["ghi"]:
                print(f"      ↳ {g}")
        else:
            print(f"  ✗ {r['ten']}: KHÔNG dịch được — {'; '.join(r['ghi'])} · REDCap: {r['bt']}")
    if moi and args.ghi:
        p = d / TEP_DAC_TA
        if p.exists():
            with open(p, encoding="utf-8-sig", newline="") as f:
                rd = csv.DictReader(f)
                cot = list(rd.fieldnames or [])
                cu = list(rd)
            bak = p.with_name(f"{p.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
            bak.write_bytes(p.read_bytes())
        else:
            cot, cu, bak = list(COT_DAC_TA_CHUAN), [], None
        for c in COT_DAC_TA_CHUAN:
            if c not in cot:
                cot.append(c)
        hom_nay = date.today().isoformat()
        for r in moi:
            cu.append({
                "ten_bien": r["ten"], "nhan": r["nhan"], "kieu": "",
                "dinh_nghia": f"REDCap calc: {r['bt']}" + (f" — {'; '.join(r['ghi'])}" if r["ghi"] else ""),
                "bien_nguon": " ".join(cot_cua_cay(phan_tich(r["cong_thuc"]))),
                "quy_tac_ma_thieu": "", "dung_o": "",
                "nguon": f"REDCap calc — máy dịch {hom_nay}, CHỜ thống kê viên/PI duyệt",
                "cong_thuc": r["cong_thuc"], "lap_k": "", "nhan_gia_tri": "", "nguoi_duyet": "",
            })
        with open(p, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, cot, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(cu)
        print(f"✓ Đã ghi NHÁP {len(moi)} biến vào {p.name}" + (f" (sao lưu {bak.name})" if bak else "")
              + f" — chưa duyệt: python tools/bien_phai_sinh.py duyet --study {args.study} --vai … --tham-chieu …")
    elif moi:
        print(f"Chạy khô — thêm --ghi để ghi nháp {len(moi)} biến (KHÔNG ghi người duyệt).")
    if khong_dich:
        print(f"⚠ {len(khong_dich)} trường calc phải viết công thức tay (V6 vẫn LỆCH tới khi có): "
              + ", ".join(r["ten"] for r in khong_dich))
    print(CAN_KIEM)
    return 1 if khong_dich else 0


def _study_dir(study: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", study or ""):
        raise TuChoi(f"mã đề tài không hợp lệ: {study!r}")
    d = BASE / "exports" / study
    if not d.is_dir():
        raise TuChoi(f"không có thư mục đề tài exports/{study}")
    return d


def _nap(study: str) -> tuple[Path, list[BienPS], DanhMuc, KetQuaKiem]:
    d = _study_dir(study)
    if not (d / TEP_DAC_TA).exists():
        raise KhongDoDuoc(f"đề tài chưa có {TEP_DAC_TA}")
    bien = doc_dac_ta(d)
    dm = doc_danh_muc_tu_dien(d, study)
    return d, bien, dm, kiem_dac_ta(bien, dm)


def lenh_kiem(args) -> int:
    d, bien, dm, kq = _nap(args.study)
    dong: dict[str, dict] = {}
    for b in bien:
        g = dong.setdefault(b.goc, {"ten": b.goc, "lap_k": b.lap_k, "dau": b.dau, "dong": b.dong,
                                    "trang_thai": set(), "loi": []})  # fmt: skip
        g["trang_thai"].add(kq.trang_thai[b.ten])
        if b.ten in kq.loi:
            g["loi"].append(f"{b.ten}: {kq.loi[b.ten]}")
    dem: dict[str, int] = {}
    for b in bien:
        dem[kq.trang_thai[b.ten]] = dem.get(kq.trang_thai[b.ten], 0) + 1
    if args.json:
        print(json.dumps({"study": args.study, "danh_muc": dm.nguon, "dem": dem, "thu_tu": kq.thu_tu,
                          "bien": [{**v, "trang_thai": sorted(v["trang_thai"])} for v in dong.values()]},
                         ensure_ascii=False, indent=1))  # fmt: skip
    else:
        print(f"Biến phái sinh — {args.study} (danh mục cột: {dm.nguon})")
        for v in dong.values():
            tt = "/".join(sorted(v["trang_thai"]))
            print(f"  {v['ten']:24} {tt:20} dấu {v['dau']}" + (f"  lặp k={v['lap_k']}" if v["lap_k"] else ""))
            for loi in v["loi"][:3]:
                print(f"      ✗ {loi}")
        print("Tổng: " + ", ".join(f"{k} {n}" for k, n in sorted(dem.items())))
        print("Người duyệt ghi cột nguoi_duyet: «<VAI>:<tham chiếu>:<YYYY-MM-DD>:<dấu>» (agent không ghi). " + CAN_KIEM)
    return 1 if kq.loi else 0


VAI_DUYET = ("PI", "THONG_KE_VIEN")


def lenh_duyet(args) -> int:
    """GHI DUYỆT công thức — lệnh của THỐNG KÊ VIÊN/PI (15/11/2026).

    Bác sĩ: «C1a 10 biến, BTM 16 biến đã đồng bộ thì chốt cho tôi». Hợp đồng giữ nguyên «agent KHÔNG BAO GIỜ ghi cột
    nguoi_duyet», nên lệnh này để NGƯỜI DUYỆT tự chạy thay vì sửa tay từng ô: ghi «<VAI>:<tham chiếu>:<hôm nay>:<dấu
    công thức hiện tại>» cho biến được chọn (mặc định mọi biến tự tính; biến «@mô-đun khác» bỏ qua). Chạy khô mặc định
    — `--ap-dung` mới ghi; còn công thức lỗi ⇒ từ chối toàn bộ (không duyệt công thức chưa chạy được); sao lưu tệp
    trước khi ghi. Sửa công thức sau đó ⇒ dấu đổi ⇒ HET_HIEU_LUC (`kiem`)."""
    import csv as _csv  # noqa: PLC0415
    from datetime import date as _date  # noqa: PLC0415

    vai = (args.vai or "").strip().upper()
    ref = (args.tham_chieu or "").strip()
    if vai not in VAI_DUYET:
        raise TuChoi(f"--vai phải là một trong {', '.join(VAI_DUYET)}")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{1,40}", ref):
        raise TuChoi("--tham-chieu là mã người duyệt (chữ, số, «.», «_», «-»; không dấu «:») — vd TKV-C1A-01, "
                     "PI-C1A-01")
    d, bien, dm, kq = _nap(args.study)
    if kq.loi:
        print("✗ Còn công thức lỗi — không duyệt (sửa công thức rồi chạy lại):")
        for t, loi in list(kq.loi.items())[:10]:
            print(f"    {t}: {loi}")
        return 1
    p = d / TEP_DAC_TA
    tho = p.read_bytes()
    bom = tho.startswith(b"\xef\xbb\xbf")
    dong = list(_csv.DictReader(tho.decode("utf-8-sig").splitlines()))
    cot = list(dong[0].keys()) if dong else []
    if "nguoi_duyet" not in cot:
        cot.append("nguoi_duyet")
    chon = {x.strip() for x in (args.bien or "").split(",") if x.strip()}
    biet = {r.get("ten_bien", "").strip() for r in dong}
    if chon - biet:
        raise TuChoi(f"không có biến: {', '.join(sorted(chon - biet))}")
    hom_nay = _date.today().isoformat()
    ghi: list[tuple[str, str, str]] = []
    giu: list[tuple[str, str]] = []
    for r in dong:
        ten = (r.get("ten_bien") or "").strip()
        ct = (r.get("cong_thuc") or "").strip()
        if not ten or not ct or ct.startswith("@") or (chon and ten not in chon):
            continue
        dau = dau_cong_thuc(ten, ct, r.get("lap_k") or "")
        cu = (r.get("nguoi_duyet") or "").strip()
        # 15/11/2026: đã chốt, CÒN hiệu lực (dấu = công thức hiện tại) và CÙNG người chốt ⇒ giữ nguyên — không đóng lại
        # ngày, không báo «sẽ ghi» (bác sĩ chạy khô lại tệp đã chốt mà vẫn thấy «sẽ ghi duyệt 33 biến», dễ hiểu nhầm là
        # chưa chốt), không sinh bản sao lưu thừa. Người chốt KHÁC (vd PI rồi thống kê viên) vẫn ghi đè, có báo «thay».
        p_cu = [x.strip() for x in cu.split(":")]
        if trang_thai_duyet(cu, dau) == "DA_DUYET" and p_cu[:2] == [vai, ref]:
            giu.append((ten, cu))
            continue
        moi = f"{vai}:{ref}:{hom_nay}:{dau}"
        ghi.append((ten, cu, moi))
        r["nguoi_duyet"] = moi
    print(f"{'GHI DUYỆT' if args.ap_dung else 'CHẠY KHÔ — sẽ ghi duyệt'} {len(ghi)} biến phái sinh — {args.study} "
          f"({vai}:{ref}:{hom_nay})" + (f"; {len(giu)} biến đã chốt sẵn bởi {vai}:{ref}, còn hiệu lực — giữ nguyên"
                                       if giu else ""))
    for ten, cu, moi in ghi:
        print(f"  {ten:24} {moi}" + (f"   (thay «{cu}»)" if cu and cu != moi else ""))
    if not ghi:
        print("Không có gì mới để ghi — mọi công thức được chọn đã chốt và còn hiệu lực. " + CAN_KIEM)
        return 0
    if not args.ap_dung:
        print("Thêm --ap-dung để ghi. Lệnh dành cho THỐNG KÊ VIÊN/PI tự chạy — agent không chạy. " + CAN_KIEM)
        return 0
    from datetime import datetime as _dt  # noqa: PLC0415

    sao = p.with_name(p.name + f".bak-{_dt.now().strftime('%Y%m%d-%H%M%S')}")
    sao.write_bytes(tho)
    import io  # noqa: PLC0415

    buf = io.StringIO()
    w = _csv.DictWriter(buf, fieldnames=cot, lineterminator="\n")
    w.writeheader()
    for r in dong:
        w.writerow({c: r.get(c, "") for c in cot})
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + buf.getvalue().encode("utf-8"))
    _, _, _, kq2 = _nap(args.study)
    da = sum(1 for t, v in kq2.trang_thai.items() if v == "DA_DUYET")
    print(f"✓ Đã ghi; sao lưu {sao.name}. Đo lại: {da} biến (kể cả bản lặp k) DA_DUYET. " + CAN_KIEM)
    return 0


def _trong_repo(p: Path) -> bool:
    try:
        p.resolve().relative_to(BASE.resolve())
        return True
    except ValueError:
        return False


def _doc_csv_chu(p: Path):
    pd = _pd()
    return pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")


def lenh_tinh(args) -> int:
    d, bien, dm, kq = _nap(args.study)
    data = Path(args.data).expanduser()
    if not data.exists():
        raise KhongDoDuoc(f"không thấy {data}")
    ra = Path(args.ra).expanduser()
    if _trong_repo(ra):
        raise TuChoi("thư mục ra phải NGOÀI repo (dữ liệu chưa qua cổng tiếp nhận không vào cây git)")
    ra.mkdir(parents=True, exist_ok=True)
    df = _doc_csv_chu(data)
    can = [x.strip() for x in args.chi.split(",") if x.strip()] if args.chi else None
    moi = tinh_df(df, kq, dm, can)
    out = df.copy()
    for c in moi.columns:
        out[c] = moi[c]
    tep = ra / f"{data.stem}_phai_sinh.csv"
    out.to_csv(tep, index=False, encoding="utf-8")
    tom = {c: {"co_gia_tri": int(moi[c].notna().sum()), "thieu": int(moi[c].isna().sum()),
               "duyet": kq.trang_thai[c]} for c in moi.columns}  # fmt: skip
    (ra / f"{data.stem}_phai_sinh_bao_cao.json").write_text(
        json.dumps({"study": args.study, "nguon": str(data), "bien": tom, "phien_ban": PHIEN_BAN}, ensure_ascii=False,
                   indent=1), encoding="utf-8", newline="\n")  # fmt: skip
    print(f"✓ {len(moi.columns)} biến phái sinh · {len(df)} ca ⇒ {tep}")
    chua = [c for c in moi.columns if kq.trang_thai[c] != "DA_DUYET"]
    if chua:
        print(f"  ⚠ {len(chua)} biến CHƯA DUYỆT công thức — chỉ dùng thử, không dùng cho phân tích chính")
    print(CAN_KIEM)
    return 0


def xoay_dai_sang_rong(df, dm: DanhMuc):
    """Bản xuất REDCap DẠNG DÀI (dòng gốc + dòng form lặp) ⇒ (bảng rộng | None, vi phạm, tóm tắt) — 12/12/2026.

    Mỗi nhóm lặp thành cột rộng «<nhóm>_<k>_<phần còn lại>», k = 1…so_o, xếp theo NGÀY tăng dần (trùng ngày ⇒ theo
    lần lặp REDCap). Giá trị chép NGUYÊN chuỗi (không đổi kiểu, không sửa). Có vi phạm ⇒ bảng None (không cắt bớt,
    không đoán): số kết quả > so_o · thiếu/sai ngày · trường đếm ≠ số dòng · form lặp không khai · dòng gốc trùng/
    thiếu · lần lặp trùng/không phải số · dòng lặp mang giá trị trường gốc hay ngược lại · tệp thiếu cột của nhóm."""
    pd = _pd()
    if not dm.nhom_lap:
        raise KhongDoDuoc(f"đề tài chưa khai nhóm lặp ({TEP_NHOM_LAP})")
    thieu = [c for c in (dm.khoa, "redcap_repeat_instrument", "redcap_repeat_instance") if c not in df.columns]
    if thieu:
        raise KhongDoDuoc("tệp vào không phải bản xuất REDCap dạng dài: thiếu cột " + ", ".join(thieu))
    df = df.fillna("").astype(str)
    if "redcap_event_name" in df.columns and df["redcap_event_name"].str.strip().nunique() > 1:
        raise KhongDoDuoc("dự án REDCap nhiều sự kiện (dọc) — lệnh xoay chưa hỗ trợ")
    vp: list[str] = []
    form_nhom = {nl.form: nl for nl in dm.nhom_lap.values()}
    inst = df["redcap_repeat_instrument"].str.strip()
    cot_lap = {c for ds in dm.cot_dai.values() for c in ds}
    he_thong = {dm.khoa} | {f"{f}_complete" for f in form_nhom}
    cot_goc = [c for c in df.columns if c not in cot_lap and c not in he_thong and not c.startswith("redcap_")]
    goc, lap = df[inst == ""], df[inst != ""]
    khoa_goc = [x.strip() for x in goc[dm.khoa]]
    dem_khoa: dict[str, int] = {}
    for x in khoa_goc:
        dem_khoa[x] = dem_khoa.get(x, 0) + 1
    if "" in dem_khoa:
        vp.append(f"{dem_khoa['']} dòng gốc thiếu mã bản ghi «{dm.khoa}»")
    vp += [f"{x}: dòng gốc xuất hiện {n} lần" for x, n in sorted(dem_khoa.items()) if x and n > 1]
    for f in sorted(set(inst[inst != ""]) - set(form_nhom)):
        vp.append(f"form lặp «{f}» không khai ở {TEP_NHOM_LAP} ({int((inst == f).sum())} dòng)")
    for c in sorted(cot_lap & set(df.columns)):
        n = int((goc[c].str.strip() != "").sum())
        if n:
            vp.append(f"dòng gốc mang giá trị trường lặp «{c}» ({n} dòng)")
    for c in cot_goc:
        n = int((lap[c].str.strip() != "").sum())
        if n:
            vp.append(f"dòng lặp mang giá trị trường gốc «{c}» ({n} dòng)")
    tom: dict = {"ban_ghi": len(khoa_goc), "nhom": {}}
    them: dict[str, list[str]] = {}
    for nhom, nl in dm.nhom_lap.items():
        cot_n = dm.cot_dai.get(nhom, [])
        thieu_c = [c for c in cot_n if c not in df.columns]
        if thieu_c:
            vp.append(f"nhóm «{nhom}»: tệp vào thiếu cột {', '.join(thieu_c)}")
            continue
        d = df[inst == nl.form]
        theo_bg: dict[str, list[tuple]] = {}
        da: set[tuple[str, int]] = set()
        for _, r in d.iterrows():
            bg, ins = r[dm.khoa].strip(), r["redcap_repeat_instance"].strip()
            if bg not in dem_khoa:
                vp.append(f"{bg or '(trống)'}: dòng form lặp «{nl.form}» không có dòng gốc")
                continue
            if not re.fullmatch(r"\d+(\.0+)?", ins):
                vp.append(f"{bg}: {nl.form} lần lặp «{ins}» không phải số")
                continue
            i_ins = int(float(ins))
            if (bg, i_ins) in da:
                vp.append(f"{bg}: {nl.form} lần lặp {i_ins} xuất hiện hai lần")
                continue
            da.add((bg, i_ins))
            nd = r[nl.truong_ngay].strip()
            try:
                ngay_d = datetime.strptime(nd, "%Y-%m-%d").date()
            except ValueError:
                ly = "thiếu ngày" if not nd else "ngày «" + nd + "» không đọc được (cần YYYY-MM-DD)"
                vp.append(f"{bg}: {nl.form} lần lặp {i_ins} {ly}")
                continue
            theo_bg.setdefault(bg, []).append((ngay_d, i_ins, [r[c] for c in cot_n]))
        for bg, ds in sorted(theo_bg.items()):
            if len(ds) > nl.so_o:
                vp.append(f"{bg}: {len(ds)} kết quả nhóm «{nhom}» vượt {nl.so_o} ô — nâng so_o ở {TEP_NHOM_LAP} "
                          "(máy không cắt bớt)")  # fmt: skip
        if nl.truong_dem:
            if nl.truong_dem not in goc.columns:
                vp.append(f"nhóm «{nhom}»: tệp vào thiếu trường đếm {nl.truong_dem}")
            else:
                for bg, v in zip(khoa_goc, goc[nl.truong_dem].str.strip()):
                    n_thuc = len(theo_bg.get(bg, []))
                    if v == "":
                        if n_thuc:
                            vp.append(f"{bg}: {nl.truong_dem} trống nhưng có {n_thuc} kết quả nhóm «{nhom}»")
                    elif not re.fullmatch(r"\d+(\.0+)?", v):
                        vp.append(f"{bg}: {nl.truong_dem} «{v}» không đọc được thành số")
                    elif int(float(v)) != n_thuc:
                        vp.append(f"{bg}: {nl.truong_dem} = {int(float(v))} nhưng có {n_thuc} kết quả nhóm «{nhom}»")
        sap = {bg: sorted(ds, key=lambda x: (x[0], x[1])) for bg, ds in theo_bg.items()}
        for kk in range(1, nl.so_o + 1):
            for j, c in enumerate(cot_n):
                them[ten_rong(nhom, kk, c)] = [
                    sap[bg][kk - 1][2][j] if len(sap.get(bg, [])) >= kk else "" for bg in khoa_goc
                ]
        tom["nhom"][nhom] = {"form": nl.form, "so_o": nl.so_o, "dong": int(len(d)), "ban_ghi_co_ket_qua": len(theo_bg),
                             "nhieu_nhat": max((len(x) for x in theo_bg.values()), default=0)}  # fmt: skip
    if vp:
        return None, vp, tom
    rong = goc[[dm.khoa] + cot_goc].reset_index(drop=True)
    return pd.concat([rong, pd.DataFrame(them)], axis=1), vp, tom


def lenh_xoay(args) -> int:
    d = _study_dir(args.study)
    dm = doc_danh_muc_tu_dien(d, args.study)
    vao = Path(args.vao).expanduser()
    if not vao.is_file():
        raise KhongDoDuoc(f"không thấy {vao}")
    ra = Path(args.ra).expanduser()
    if ra.suffix.lower() != ".csv":
        raise TuChoi("--ra phải là tệp .csv")
    if _trong_repo(ra):
        raise TuChoi("tệp ra phải NGOÀI repo (dữ liệu chưa qua cổng tiếp nhận không vào cây git)")
    rong, vp, tom = xoay_dai_sang_rong(_doc_csv_chu(vao), dm)
    ra.parent.mkdir(parents=True, exist_ok=True)
    bao_cao = ra.with_name(ra.stem + "_xoay_bao_cao.json")
    bao_cao.write_text(json.dumps({"study": args.study, "nguon": vao.name, "dat": not vp, "vi_pham": vp,
                                   "tom_tat": tom, "phien_ban": PHIEN_BAN}, ensure_ascii=False, indent=1),
                       encoding="utf-8", newline="\n")  # fmt: skip
    if vp:
        print(f"✗ {len(vp)} vi phạm — KHÔNG ghi bảng rộng (đủ danh sách: {bao_cao.as_posix()})")
        for x in vp[:12]:
            print(f"   • {x}")
        if ra.exists():
            print(f"   ⚠ {ra.as_posix()} là bản của lượt TRƯỚC — không dùng")
        print(CAN_KIEM)
        return 1
    rong.to_csv(ra, index=False, encoding="utf-8")
    nhom = ", ".join(
        f"{n} {v['dong']} dòng/≤{v['nhieu_nhat']} mỗi bản ghi/{v['so_o']} ô" for n, v in tom["nhom"].items()
    )
    print(f"✓ {tom['ban_ghi']} bản ghi · {nhom} ⇒ {ra.as_posix()}")
    print(CAN_KIEM)
    return 0


def lenh_cu_phap(args) -> int:
    d, bien, dm, kq = _nap(args.study)
    can = [x.strip() for x in args.chi.split(",") if x.strip()] if args.chi else None
    if args.dang == "spss":
        ma, _ = cu_phap_spss(kq, can, ngay=dm.ngay)
    else:
        ma, _ = ma_r(kq, can, ngay=dm.ngay)
    if args.ra:
        Path(args.ra).write_text(ma, encoding="utf-8", newline="\n")
        print(f"✓ {args.ra}")
    else:
        print(ma)
    return 1 if kq.loi else 0


# ── đối chiếu Python ↔ R ↔ SPSS ──


def _khop(a: float, b: float) -> bool:
    if math.isnan(a) and math.isnan(b):
        return True
    if math.isnan(a) or math.isnan(b):
        return False
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def so_tung_o(py, khac, ten: str) -> dict:
    """So cột Python với cột của phần mềm khác (cùng thứ tự ca). Trả {so_o, so_lech, vi_du}."""
    lech = []
    for i, (a, b) in enumerate(zip(py.tolist(), khac.tolist())):
        a = float("nan") if a is None else float(a)
        b = float("nan") if b is None else float(b)
        if not _khop(a, b):
            lech.append({"ca": i + 1, "python": None if math.isnan(a) else a, ten: None if math.isnan(b) else b})
    return {"so_o": len(py), "so_lech": len(lech), "vi_du": lech[:5]}


def chay_r(kq: KetQuaKiem, ds: list[str], data: Path, dm: DanhMuc, thu_muc: Path) -> "object":
    """Chạy mã R sinh ra trên CSV (đọc mọi cột dạng chữ) ⇒ DataFrame các cột phái sinh."""
    rs = _tim_rscript()
    ma, _ = ma_r(kq, ds, ngay=dm.ngay)
    ra = thu_muc / "r_ra.csv"
    script = thu_muc / "bps.R"
    script.write_text(
        f'd <- read.csv({json.dumps(str(data))}, colClasses = "character", na.strings = "", check.names = FALSE, '
        'fileEncoding = "UTF-8-BOM")\n'
        + ma
        + f"o <- d[, {_vec_chu_r(ds)}, drop = FALSE]\n"
        + f'write.csv(format(o, digits = 17), {json.dumps(str(ra))}, row.names = FALSE, na = "")\n',
        encoding="utf-8",
        newline="\n",
    )
    k = subprocess.run([rs, "--vanilla", str(script)], capture_output=True, text=True, timeout=600,
                       stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    if k.returncode != 0:
        raise RuntimeError("R lỗi: " + (k.stderr or k.stdout)[-800:])
    pd = _pd()
    o = pd.read_csv(ra, dtype=str, keep_default_na=False, na_values=["", "NA"])
    return o.apply(lambda c: pd.to_numeric(c.str.strip(), errors="coerce"))


def _vec_chu_r(ds: list[str]) -> str:
    return "c(" + ", ".join(json.dumps(x) for x in ds) + ")"


def _tim_rscript() -> str:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import cau_noi_r  # noqa: PLC0415

        return str(cau_noi_r.tim_r())
    except Exception as e:  # noqa: BLE001 — mọi lỗi tìm R ⇒ không đo được
        raise KhongDoDuoc(f"không tìm thấy Rscript ({e})") from e


def chay_spss_doi_chieu(kq: KetQuaKiem, ds: list[str], data: Path, study_dir: Path, study: str, thu_muc: Path):
    """Dựng .sav tạm từ CSV bằng ĐÚNG kế hoạch biến của cầu nối SPSS, chạy mã SPSS sinh ra ⇒ DataFrame phái sinh."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import cau_noi_spss as S  # noqa: PLC0415

    try:
        py = S.tim_spss()
    except Exception as e:  # noqa: BLE001
        raise KhongDoDuoc(str(e)) from e
    td_p = study_dir / f"G5_REDCap_dictionary_{study}.csv"
    if not td_p.exists():
        td_p = study_dir / TEP_BO_BIEN
    mt_p = study_dir / "_ma-thieu-theo-bien.csv"
    td, mt = S.them_cot_rong(S.doc_tu_dien(td_p), td_p), S.doc_ma_thieu(mt_p if mt_p.exists() else None)
    tieu_de, tk, _n = S.quet_csv(data)
    ke, _cb, _dx = S.ke_hoach_bien(tieu_de, tk, td, mt)
    data_tam = thu_muc / "du_lieu.csv"
    data_tam.write_bytes(data.read_bytes())  # đường dẫn NGẮN: SPSS lỗi khi đường dẫn tệp dài (~255 byte)
    data = data_tam
    sav = thu_muc / "tam.sav"
    nhan_bien = S.cu_phap_nhan_bien(data, sav, ke, ghi_chu=["đối chiếu biến phái sinh — tệp tạm"])
    ten_spss = {b["cot"]: (b["ten"], bool(b["so"])) for b in ke if not b["bo"]}
    dm = doc_danh_muc_tu_dien(study_dir, study)
    ma, _ = cu_phap_spss(kq, ds, ten_spss=ten_spss, ngay=dm.ngay, dang_co={b["ten"] for b in ke}, nhan=False)
    ra = thu_muc / "spss_ra.csv"
    sps = thu_muc / "bps.sps"
    sps.write_text(
        S.ngat_dong_dai(
            nhan_bien
            + f"\nGET FILE={S.dd_spss(sav)}.\n"
            + ma
            + f"FORMATS {' '.join(ds)} (F40.16).\nSET DECIMAL=DOT.\n"
            + f"SAVE TRANSLATE OUTFILE={S.dd_spss(ra)} /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /CELLS=VALUES /REPLACE "
            f"/KEEP={' '.join(ds)}.\n"),
        encoding="utf-8",
        newline="\n",
    )
    ma_t, out, err = S.chay_spss(py, ["--cu-phap", str(sps)], thu_muc=thu_muc, thoi_han=1200)
    if ma_t != 0 or not ra.exists():
        raise RuntimeError("SPSS lỗi: " + (err or out)[-1200:])
    pd = _pd()
    o = pd.read_csv(ra, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")
    o.columns = [c.strip() for c in o.columns]
    theo_hoa = {c.upper(): c for c in o.columns}
    o = o[[theo_hoa[t.upper()] for t in ds]]
    o.columns = ds
    return o.apply(lambda c: pd.to_numeric(c.str.strip().str.replace(",", ".", regex=False), errors="coerce"))


def _spss_vung_ngan(kq: KetQuaKiem, ds: list[str], data: Path, study_dir: Path, study: str):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import cau_noi_spss as S  # noqa: PLC0415

    with S.vung_tam() as tam:
        return chay_spss_doi_chieu(kq, ds, data, study_dir, study, Path(tam))


def lenh_doi_chieu(args) -> int:
    d, bien, dm, kq = _nap(args.study)
    data = Path(args.data).expanduser().resolve()
    if not data.exists():
        raise KhongDoDuoc(f"không thấy {data}")
    can = [x.strip() for x in args.chi.split(",") if x.strip()] if args.chi else None
    df = _doc_csv_chu(data)
    py = tinh_df(df, kq, dm, can)
    ds = list(py.columns)
    bao: dict[str, dict] = {"python": {"so_bien": len(ds), "so_ca": len(df)}}
    ma = 0
    with tempfile.TemporaryDirectory(prefix="ebm-bps-") as tam:
        tam_p = Path(tam)
        viec = [
            ("r", not args.khong_r, lambda: chay_r(kq, ds, data, dm, tam_p)),
            ("spss", not args.khong_spss, lambda: _spss_vung_ngan(kq, ds, data, d, args.study)),
        ]
        for ten, bat, ham in viec:
            if not bat:
                bao[ten] = {"trang_thai": "BO_QUA"}
                continue
            try:
                kq_k = ham()
            except KhongDoDuoc as e:
                bao[ten] = {"trang_thai": "KHONG_DO_DUOC", "ly_do": str(e)}
                ma = max(ma, 2)
                continue
            except (RuntimeError, OSError, subprocess.TimeoutExpired, KeyError) as e:
                bao[ten] = {"trang_thai": "LOI", "ly_do": str(e)[-1500:]}
                ma = 1
                continue
            theo = {c: so_tung_o(py[c], kq_k[c], ten) for c in ds}
            so_lech = sum(v["so_lech"] for v in theo.values())
            bao[ten] = {"trang_thai": "KHOP" if not so_lech else "LECH", "so_lech": so_lech,
                        "bien": {c: v for c, v in theo.items() if v["so_lech"]}}  # fmt: skip
            if so_lech:
                ma = 1
    print(json.dumps({"study": args.study, "du_lieu": data.name, "bien": ds, "ket_qua": bao}, ensure_ascii=False,
                     indent=1))  # fmt: skip
    # 28/12/2026: câu kết luận chỉ kể phần mềm đã chạy; bỏ cả hai thì chưa đối chiếu gì, không phải khớp
    khop = [nhan for nhan, k in (("R", "r"), ("SPSS", "spss")) if bao[k]["trang_thai"] == "KHOP"]
    bo = [nhan for nhan, k in (("R", "r"), ("SPSS", "spss")) if bao[k]["trang_thai"] == "BO_QUA"]
    if ma == 0 and not khop:
        print(f"⚪ Chưa đối chiếu với phần mềm nào (bỏ qua {' và '.join(bo)}). {CAN_KIEM}")
        return ma
    print((f"✓ {' = '.join(['Python', *khop])} từng ô" + (f"; {bo[0]} không chạy" if bo else "") if ma == 0 else
           "✗ Có lệch / không đo được — xem trên") + f". {CAN_KIEM}")
    return ma


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Biến phái sinh: kiểm công thức, tính, sinh mã SPSS/R, đối chiếu.")
    sp = ap.add_subparsers(dest="lenh", required=True)
    k = sp.add_parser("kiem")
    k.add_argument("--study", required=True)
    k.add_argument("--json", action="store_true")
    t = sp.add_parser("tinh")
    t.add_argument("--study", required=True)
    t.add_argument("--data", required=True)
    t.add_argument("--ra", required=True)
    t.add_argument("--chi", default="")
    c = sp.add_parser("cu-phap")
    c.add_argument("--study", required=True)
    c.add_argument("--dang", choices=["spss", "r"], required=True)
    c.add_argument("--ra", default="")
    c.add_argument("--chi", default="")
    dy = sp.add_parser("duyet", help="THỐNG KÊ VIÊN/PI ghi duyệt công thức (chạy khô mặc định)")
    dy.add_argument("--study", required=True)
    dy.add_argument("--vai", required=True, help="PI hoặc THONG_KE_VIEN")
    dy.add_argument("--tham-chieu", required=True, help="mã người duyệt, vd TKV-C1A-01")
    dy.add_argument("--bien", default="", help="danh sách tên biến, cách nhau dấu phẩy (mặc định: mọi biến tự tính)")
    dy.add_argument("--ap-dung", action="store_true")
    sc = sp.add_parser("soan-tu-calc", help="dịch trường calc REDCap thành công thức NHÁP (chạy khô mặc định)")
    sc.add_argument("--study", required=True)
    sc.add_argument("--ghi", action="store_true", help="ghi nháp vào _bien-phai-sinh.csv (không ghi người duyệt)")
    dc = sp.add_parser("doi-chieu")
    dc.add_argument("--study", required=True)
    dc.add_argument("--data", required=True)
    dc.add_argument("--chi", default="")
    dc.add_argument("--khong-spss", action="store_true")
    dc.add_argument("--khong-r", action="store_true")
    xo = sp.add_parser("xoay", help="nhóm lặp: bản xuất REDCap dạng dài ⇒ cột rộng (tệp ra NGOÀI repo)")
    xo.add_argument("--study", required=True)
    xo.add_argument("--vao", required=True, help="CSV REDCap dạng dài (có redcap_repeat_instrument/instance)")
    xo.add_argument("--ra", required=True, help="tệp .csv rộng NGOÀI repo")
    args = ap.parse_args(argv)
    try:
        return {"kiem": lenh_kiem, "tinh": lenh_tinh, "cu-phap": lenh_cu_phap, "doi-chieu": lenh_doi_chieu,
                "duyet": lenh_duyet, "soan-tu-calc": lenh_soan_tu_calc, "xoay": lenh_xoay}[args.lenh](
            args
        )
    except LoiCongThuc as e:
        print(f"✗ Công thức: {e}", file=sys.stderr)
        return 1
    except KhongDoDuoc as e:
        print(f"⚪ Không đo được: {e}", file=sys.stderr)
        return 2
    except TuChoi as e:
        print(f"✗ Từ chối: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    import moi_truong_venv as _MV  # bảo đảm Python đủ thư viện: thiếu ⇒ chạy lại bằng ~/.ebm-venv (18/11/2026)
    _MV.dam_bao_moi_truong(__file__)
    sys.exit(main())
